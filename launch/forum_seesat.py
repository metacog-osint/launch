"""SeeSat-L, the satellite observers' mailing list (satobs.org/seesat), read from archive.org copies only.

The list archive is Hypermail: one index page a month (`/seesat/Oct-2021/index.html`) lists every message with its
subject and its time in UTC; each message is a page (`/seesat/Oct-2021/0123.html`) with a Date header in UTC.
Observers post launch tracks, closure notices (NOTAMs, NAVAREA and HYDROPAC warnings) and the launches and missile
tests those notices point to, often before the launch.

What this reader keeps: each message's link, subject (the list's own title for it), time, and the facts its own
lines carry (quoted lines of earlier messages, starting with ">", are dropped): notice numbers, stated dates, slip
or scrub words, links. Sender names and addresses are never kept, and no message text leaves the page.

`wanted(subject)` picks the messages worth reading from a month index: launches, warnings and missile tests, not
observation reports; `warned(subject)` the narrower set read for warning texts alone (`fetch --warnings-only`, for
the years before 2020). `records()` turns read messages into report records (`reports/2`). `fetch()` reads month
indexes and wanted messages from the Internet Archive, one request every PAUSE seconds, and writes them to the raw
folder (fetch_log.tsv, pages/, wanted.json) that `held()` and `seawarn_messages()` read. With `live`, a message the
Archive holds no copy of is read from the list's own public archive, at most one request every LIVE_PAUSE seconds
(the site's crawl delay); its row says so, and `held()` (the report records) reads archived copies only.

`seawarn_messages()` gives launch/seawarn.py the held messages' own lines, so that the warnings members pasted are
read like the forum quotes: a message that shows a warning only as an image (a link to an image host, no warning
text) is kept as a linked stub with no text.

Times. A message's time is the sender's Date header as Hypermail converts it to UTC (the `isosent` comment on the
message page, the same time the month index shows). The page's "Received on ... UTC" line is the list server's
local clock with a wrong label: on the 569 messages read on 21 Dec 2026 it sits a whole number of hours (5 to 8)
behind the sent time, within 5 minutes, for 554, and matches it for 9; so the sent time is used, and a sender's
clock is right to minutes on 563 of 569.

Warnings. Observers paste NGA and other coordinators' navigational warnings whole. `warnings()` reads from each one
its number, the issue time on the line above it ("240250Z MAR 26"), its time windows and its area corners; only the
number, issue time and windows are published. `join_launch()` ties a warning to the launch it was issued for:
the launch (any kind in the ledger) that falls in a window, 2 hours either side, with its pad within 300 NM of an
area corner, nearest first (`area`); else the only such launch within 1,500 NM (`window`). A NOTAM number is looked
up in Launch's own notice files for its window and area, then joined the same way. A reply joins the launch of the
message it answers (same subject, within 10 days: `thread`). Nothing else is joined, so a message that only names
a site or a vehicle stays unjoined.

`python -m launch.forum_seesat build --raw DIR` writes `history/forums_seesat.json` and the records file for
`reports add`.

Standard-library Python only.
"""
from __future__ import annotations

import argparse
import gzip
import html
import json
import re
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path

from launch import forum_nk as nk
from launch import ngawarn
from launch.notam import haversine_nm

PREFIX = "seesat"
RUN = "seesat-wayback"
PUBLISHER = "SeeSat-L mailing list"
HOST = "http://www.satobs.org/seesat"
UTC = timezone.utc

I_ROW = re.compile(r'<li><a href="(\d{4}\.html)"[^>]*>(.*?)</a>&nbsp;<a name="msg\d+"[^>]*>.*?</a>&nbsp;<em>\(([^<)]*)\)'
                   r'</em>', re.S)
M_DATE = re.compile(r'<span id="date"><dfn>Date</dfn>:\s*([^<]+)</span>')
M_SENT = re.compile(r'<!-- isosent="(\d{14})" -->')
M_SUBJ = re.compile(r'<h1>(.*?)</h1>', re.S)
M_BODY = re.compile(r'<!-- body="start" -->(.*?)<!-- body="end" -->', re.S)
T_HM = re.compile(r"\w{3} (\w{3}) (\d{1,2}) (\d{4}) - (\d{1,2}):(\d{2}):(\d{2}) UTC")
_MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}

WANT = re.compile(r"(?i)\b(NOTAMs?|NAVAREA|HYDRO(?:PAC|LANT|ARC)|nav ?warn\w*|navigational warning|warning area|"
                  r"launch\w*|missile|ICBM|SLBM|IRBM|FOBS|test fir\w*|drop zone|hazard area|"
                  r"Plesetsk|Baikonur|Vostochn\w*|Kapustin|Jiuquan|Taiyuan|Xichang|Wenchang|Hainan|Sohae|Semnan|"
                  r"Shahroud|Sriharikota|Tanegashima|Uchinoura|Naro|Long March|CZ-\d|Kuaizhou|Ceres|Zhuque|Kinetica|"
                  r"Soyuz|Angara|Proton|Rokot|PSLV|GSLV|LVM3|SSLV|H-?IIA|H3|Epsilon|Nuri|Simorgh|Qaem|Safir|"
                  r"Chollima|Unha|Hwasong|Bulava|Yars|Sarmat|Agni|Shaheen|Ghauri|JL-\d|DF-\d+|"
                  r"Laptev|Barents|Kara Sea|White Sea|Nudol\w*|ASAT|anti-?satellite|warnings?)\b")
WARNED = re.compile(r"(?i)\b(NOTAMs?|NAVAREA|HYDRO(?:PAC|LANT|ARC)|nav ?warn\w*|navigational warning|warnings?|"
                    r"closure|danger area|Laptev|Barents|Kara Sea|White Sea|Nudol\w*|ASAT|anti-?satellite|Plesetsk|"
                    r"Kapustin|Kura|missile|ICBM|SLBM)\b")
NOT_WANTED = re.compile(r"(?i)\.OBS\b|\bOBS\b|^\s*(?:re:\s*)?\d{4}[A-Z]{3}\d{1,2}")


def wanted(subject: str) -> bool:
    s = html.unescape(subject or "")
    return bool(WANT.search(s)) and not NOT_WANTED.search(s)


def warned(subject: str) -> bool:
    """A subject that names a warning, a warning area or a missile test (a narrower `wanted`)."""
    s = html.unescape(subject or "")
    return bool(WARNED.search(s)) and not NOT_WANTED.search(s)


def list_time(s: str) -> datetime | None:
    """'Fri Oct 01 2021 - 08:50:33 UTC' -> UTC datetime."""
    m = T_HM.search(s or "")
    if not m or m.group(1) not in _MON:
        return None
    mo, d, y, hh, mi, ss = _MON[m.group(1)], *map(int, m.group(2, 3, 4, 5, 6))
    return datetime(y, mo, d, hh, mi, ss, tzinfo=UTC)


def month_url(month: str) -> str:
    """'Oct-2021' -> the month's index page."""
    return f"{HOST}/{month}/index.html"


def months(since: str = "2020-01", until: str = "2026-12") -> list[str]:
    y, m = map(int, since.split("-"))
    y2, m2 = map(int, until.split("-"))
    out = []
    while (y, m) <= (y2, m2):
        out.append(f"{list(_MON)[m - 1]}-{y}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def parse_index(page: str, month: str) -> list[dict]:
    """Every message a month index lists: file, link, subject and UTC time. Sender names are not read."""
    out = []
    for f, subj, when in I_ROW.findall(page):
        out.append({"month": month, "file": f, "url": f"{HOST}/{month}/{f}", "subject": nk._text(subj),
                    "posted_utc": nk.iso(list_time(when))})
    return out


def own_lines(body: str) -> str:
    """A message's own lines: quoted lines (">") and the sign-off after a '-- ' line dropped."""
    text = nk._text(body)
    keep = []
    for line in text.splitlines():
        if line.strip() == "--":
            break
        if not line.lstrip().startswith(">"):
            keep.append(line)
    return "\n".join(keep)


W_SLIP = re.compile(r"(?i)\b(postpon\w+|delay(?:ed|s)?|slip(?:ped|s)?|pushed back|new launch date|rescheduled)\b")
W_SCRUB = re.compile(r"(?i)\b(scrub\w*|abort(?:ed)?|stood down|stand down)\b")
W_CANCEL = re.compile(r"(?i)\b(launch (?:is |was |has been )?cancel+ed|cancel+ed launch)\b")
W_HEAD = re.compile(r"(?m)^[ \t]*(?:(\d{6})Z ([A-Z]{3}) (\d{2})[ \t]*\n[ \t]*)?"
                    r"(NAVAREA [IVX]{1,5}|HYDROPAC|HYDROLANT|HYDROARC) (\d{1,4}/\d{2})\b")
W_DMS = re.compile(r"(\d{1,2})-(\d{2})-(\d{2})\s?([NS])[,\s]+(\d{1,3})-(\d{2})-(\d{2})\s?([EW])")
W_MAX = 5000            # characters read after a warning's number
PAD_NM = 300            # an area corner this near the pad: the warning's own launch area
FAR_NM = 1500           # a downrange area with no corner at the pad; wider ties were wrong on 3 of 6 read
EDGE = timedelta(hours=2)


def _points(text: str) -> list[list[float]]:
    """Area corners as [lon, lat]: degrees and decimal minutes (ngawarn), or degrees, minutes and seconds."""
    pts = [[round(x, 4), round(y, 4)] for x, y in ngawarn.parse_coords(text)]
    for m in W_DMS.finditer(text):
        la = int(m.group(1)) + int(m.group(2)) / 60 + int(m.group(3)) / 3600
        lo = int(m.group(5)) + int(m.group(6)) / 60 + int(m.group(7)) / 3600
        pts.append([round(-lo if m.group(8) == "W" else lo, 4), round(-la if m.group(4) == "S" else la, 4)])
    return pts


def warnings(own: str, posted: datetime) -> list[dict]:
    """Navigational warnings pasted in a message's own lines: number, the issue time printed above it (when it
    is), the windows its text gives and its area corners (`points`, used for the join, never published)."""
    out, seen = [], set()
    heads = list(W_HEAD.finditer(own))
    for i, h in enumerate(heads):
        number = f"{h.group(4)} {h.group(5)}"
        if number in seen:
            continue
        seen.add(number)
        text = own[h.end(): heads[i + 1].start() if i + 1 < len(heads) else h.end() + W_MAX][:W_MAX]
        issued = None
        if h.group(1):
            try:
                issued = datetime.strptime(h.group(1) + h.group(2) + h.group(3), "%d%H%M%b%y").replace(tzinfo=UTC)
            except ValueError:
                issued = None
        wins, _mode = ngawarn.parse_windows(text, issued or posted)
        w = {"number": number}
        if issued:
            w["issued_utc"] = nk.iso(issued)
        if wins:
            w["windows"] = [[x["start"], x["end"]] for x in wins][:12]
        pts = _points(text)
        if pts:
            w["points"] = pts
        out.append(w)
    return out


def join_launch(windows: list, points: list, launches: list[dict]) -> tuple[dict | None, str | None]:
    """The launch a notice's windows and area corners point at, and how (`area` or `window`); see the module text."""
    if not windows or not points:
        return None, None
    spans = [(nk._t(a) - EDGE, nk._t(b) + EDGE) for a, b in windows]
    c = []
    for x in launches:
        site = x.get("site") or {}
        if not x.get("time") or site.get("lat") is None:
            continue
        t = nk._t(x["time"])
        if any(a <= t <= b for a, b in spans):
            c.append((min(haversine_nm(site["lat"], site["lon"], la, lo) for lo, la in points), x))
    near = sorted(((d, x) for d, x in c if d <= PAD_NM), key=lambda dx: (dx[0], dx[1]["time"]))
    if near:
        return near[0][1], "area"
    far = [x for d, x in c if d <= FAR_NM]
    if len(far) == 1:
        return far[0], "window"
    return None, None


def parse_message(page: str, month: str, file: str) -> dict | None:
    """One message page: link, subject, UTC time, and what its own lines carry. None when it is not a message."""
    body = M_BODY.search(page)
    date = M_DATE.search(page)
    sent = M_SENT.search(page)
    if not body or not (date or sent):
        return None
    at = nk.ts_utc(sent.group(1)) if sent else list_time(html.unescape(date.group(1)))
    subj = M_SUBJ.search(page)
    own = own_lines(body.group(1))
    links = [u for u in nk._links(body.group(1)) if not nk.SOCIAL.search(u.split("/")[2] if u.count("/") >= 2 else "")]
    c = nk.carries(own, at)
    c.pop("reason_kind", None)   # the reason classes are Russian words; not read here
    words = [k for k, rx in (("slip", W_SLIP), ("scrub", W_SCRUB), ("cancellation", W_CANCEL)) if rx.search(own)]
    if words:
        c["words"] = sorted(set(c.get("words", [])) | set(words))
    ws = warnings(own, at) if at else []
    if ws:
        c["warnings"] = ws
    out = {"month": month, "file": file, "url": f"{HOST}/{month}/{file}",
           "subject": nk._text(subj.group(1)) if subj else None, "posted_utc": nk.iso(at)}
    if c:
        out["carries"] = c
    if links:
        out["link_hosts"] = sorted({re.sub(r"^www\.", "", u.split("/")[2].lower()) for u in links})
    return out


def records(msgs: list[dict], captured: dict[str, str]) -> list[dict]:
    """Report records (reports/2), one per message that carries notice numbers. `captured` maps a message URL to
    the archive timestamp of the copy read."""
    out = []
    for m in msgs:
        ns = (m.get("carries") or {}).get("notices")
        if not ns or not m.get("posted_utc"):
            continue
        ts = captured.get(m["url"])
        hint = {"tie": "inferred"}
        ds = (m.get("carries") or {}).get("dates") or []
        if len(ds) == 1:
            hint["date"] = ds[0]
        r = {"id": f"{PREFIX}:{m['month']}.{m['file'][:-5]}", "kind": "forum", "platform": "forum",
             "publisher": PUBLISHER, "author_kind": "member", "grade": "C", "url": m["url"],
             "archive_url": f"https://web.archive.org/web/{ts}/{m['url']}" if ts else None,
             "title": (m.get("subject") or "SeeSat-L message")[:200], "title_kind": "source", "claim": "notice",
             "extract": {"notices": ns[:12]}, "posted_utc": m["posted_utc"], "posted_precision": "second",
             "time_basis": "source", "captured_utc": nk.iso(nk.ts_utc(ts)) if ts else None, "first_seen_utc": None,
             "published_utc": m["posted_utc"], "retro": True, "lang": "en", "launch_hint": hint,
             "check": {"state": "unchecked"}, "run": RUN, "via": "archive"}
        out.append({k: v for k, v in r.items() if v is not None})
    return out


# ---- build ----------------------------------------------------------------------------------------------------
THREAD_DAYS = 10
FROM_SUBJECT = re.compile(r"(?i)^\s*(?:(?:re|fwd?|aw)\s*:\s*)*from\s+[A-Z]")
_RE = re.compile(r"(?i)^\s*(?:(?:re|fwd?|aw)\s*:\s*)+")


def notam_windows(numbers: list[str], posted: datetime, own: dict[str, list]) -> tuple[list, list]:
    """Windows and area corners of the NOTAMs a message names, from Launch's own notice files: a notice of that
    number that starts from 2 days before the message to 30 days after it."""
    wins, pts = [], []
    for num in numbers:
        for start, end, rings in own.get(num, []):
            if start and end and timedelta(days=-2) <= nk._t(start) - posted <= timedelta(days=30):
                wins.append([start, end])
                pts += [p for r in rings or [] for p in r]
    return wins, pts


def own_notices(paths: list[Path]) -> dict[str, list]:
    """NOTAM number -> [(start, end, rings)] from history/joey.json, nsf_notams.json and nk_notams.json."""
    out: dict[str, list] = {}
    for p in paths:
        if not p.exists():
            continue
        for n in json.loads(p.read_text(encoding="utf-8")).get("notices", []):
            if n.get("number") and n.get("start"):
                out.setdefault(n["number"], []).append((n["start"][:19] + "Z", (n.get("end") or "")[:19] + "Z"
                                                        if n.get("end") else None, n.get("rings")))
    return out


def nga_issued(path: Path) -> dict[str, str]:
    """Warning number -> issue time in Launch's own archive of NGA warnings (history/wayback.json)."""
    if not path.exists():
        return {}
    return {n["id"]: n["issued"] for n in json.loads(path.read_text(encoding="utf-8")).get("nga", [])
            if n.get("id") and n.get("issued")}


def held(raw: Path) -> list[tuple[dict, str, str]]:
    """(parsed message, capture timestamp, served URL) for every wanted message with a cached copy in `raw`."""
    log = {}
    for line in (raw / "fetch_log.tsv").read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        if len(f) >= 7 and f[1] == "200":
            log[f[5]] = (f[3], f[6])
    out = []
    for w in json.loads((raw / "wanted.json").read_text(encoding="utf-8")):
        e = log.get(w["url"])
        p = raw / "pages" / (e[0] + ".gz") if e else None
        if not p or not p.exists():
            continue
        m = parse_message(gzip.decompress(p.read_bytes()).decode("latin-1"), w["month"], w["file"])
        ts = re.search(r"/web/(\d{14})", e[1])
        if m and m.get("posted_utc") and ts:
            out.append((m, ts.group(1), e[1]))
    return out


def build(msgs: list[tuple[dict, str, str]], launches: list[dict], own: dict[str, list] | None = None,
          issued: dict[str, str] | None = None, wanted_n: int | None = None, since: str = "2020-01-01",
          until: str | None = None) -> dict:
    """forums_seesat.json: one row per archived message (facts and the launch join) and the numbers."""
    own, issued = own or {}, issued or {}
    rows = []
    for m, ts, _served in sorted(msgs, key=lambda x: x[0]["posted_utc"]):
        c = m.get("carries") or {}
        posted = nk._t(m["posted_utc"])
        g = how = None
        for w in c.get("warnings", []):
            g, how = join_launch(w.get("windows") or [], w.get("points") or [], launches)
            if g:
                break
        notams = [n for n in c.get("notices", []) if nk.N_NOTAM.fullmatch(n)]
        if not g and notams:
            g, how = join_launch(*notam_windows(notams, posted, own), launches)
        row = {"id": f"{PREFIX}:{m['month']}.{m['file'][:-5]}", "url": m["url"],
               "archive_url": f"https://web.archive.org/web/{ts}/{m['url']}", "captured_utc": nk.iso(nk.ts_utc(ts)),
               "subject": m.get("subject"), "posted_utc": m["posted_utc"],
               "warnings": [{k: v for k, v in w.items() if k != "points"} for w in c.get("warnings", [])],
               "notices": c.get("notices", []), "words": c.get("words", []), "link_hosts": m.get("link_hosts", []),
               "gcat": g["tag"] if g else None, "join": how, "launch_utc": g.get("time") if g else None}
        rows.append(row)
    last: dict[str, dict] = {}            # a reply takes the launch of the message it answers
    for r in rows:
        key = _RE.sub("", r["subject"] or "").strip().lower()
        if not key:
            continue
        p = last.get(key)
        if r["gcat"]:
            last[key] = r
        elif p and nk._t(r["posted_utc"]) - nk._t(p["posted_utc"]) <= timedelta(days=THREAD_DAYS):
            r["gcat"], r["join"], r["launch_utc"] = p["gcat"], "thread", p["launch_utc"]
    return {"source": PUBLISHER, "host": HOST, "run": RUN, "list_zone": "UTC (the sender's Date header)",
            "messages": rows, "numbers": numbers(rows, launches, issued, wanted_n, since, until)}


def numbers(rows, launches, issued, wanted_n, since, until) -> dict:
    """Coverage of launches since `since` by kind and state, and lead times: first joined message before launch,
    and a message against the issue time of the warning it pastes (printed in the message, and in Launch's own
    archive of NGA warnings where the number is held there)."""
    by_tag = {x["tag"]: x for x in launches}
    span = [x for x in launches if x.get("date", "") >= since and (until is None or x["date"] <= until)]
    joined: dict[str, list] = {}
    for r in rows:
        if r["gcat"] in by_tag:
            joined.setdefault(r["gcat"], []).append(r)
    non_us = nk._non_us_orbital(launches, since, until)
    missiles = [x for x in span if x.get("kind") in ("missile", "lofted missile")]
    us = [x for x in span if x.get("kind") in ("orbital", "deep space") and x.get("country") == "US"]
    by_country: dict = {}
    for x in span:
        if x["tag"] in joined:
            k = f"{x.get('country') or '?'} {'missile' if 'missile' in (x.get('kind') or '') else x.get('kind')}"
            by_country[k] = by_country.get(k, 0) + 1
    lead, after_own, after_held = [], [], []
    for tag, rs in joined.items():
        L = nk._t(by_tag[tag]["time"])
        pre = [(L - nk._t(r["posted_utc"])).total_seconds() / 3600 for r in rs if nk._t(r["posted_utc"]) <= L]
        if pre:
            lead.append(max(pre))
    seen, with_time, held_n = set(), 0, 0
    for r in rows:
        for w in r["warnings"]:
            if w["number"] in seen:
                continue
            seen.add(w["number"])
            if w.get("issued_utc"):
                with_time += 1
                after_own.append((nk._t(r["posted_utc"]) - nk._t(w["issued_utc"])).total_seconds() / 3600)
            if w["number"] in issued:
                held_n += 1
                after_held.append((nk._t(r["posted_utc"]) - nk._t(issued[w["number"]][:19] + "Z")).total_seconds()
                                  / 3600)
    notams = {n for r in rows for n in r["notices"] if nk.N_NOTAM.fullmatch(n)}
    return {
        "since": since, "until": until, "messages_wanted": wanted_n, "messages_read": len(rows),
        "messages_with_notice_numbers": sum(1 for r in rows if r["notices"]),
        "messages_with_slip_or_scrub_words": sum(1 for r in rows if r["words"]),
        "warnings_pasted": len(seen), "warnings_with_issue_time": with_time, "notam_numbers": len(notams),
        "messages_joined": sum(1 for r in rows if r["gcat"]),
        "joined_by": {k: sum(1 for r in rows if r["join"] == k) for k in ("area", "window", "thread")},
        "launches_joined": len(joined), "launches_joined_by_state_and_kind": dict(sorted(by_country.items())),
        "non_us_orbital_launches": len(non_us),
        "non_us_orbital_with_message": sum(1 for x in non_us if x["tag"] in joined),
        "us_orbital_launches": len(us), "us_orbital_with_message": sum(1 for x in us if x["tag"] in joined),
        "missile_tests": len(missiles), "missile_tests_with_message": sum(1 for x in missiles if x["tag"] in joined),
        "first_message_hours_before_launch_median": nk._med(lead), "lead_n": len(lead),
        "message_hours_after_printed_issue_time_median": nk._med(after_own), "printed_issue_n": len(after_own),
        "warnings_also_in_launch_nga_archive": held_n,
        "message_hours_after_archived_issue_time_median": nk._med(after_held),
    }


# ---- fetch ------------------------------------------------------------------------------------------------------
WAYBACK = "https://web.archive.org/web/20270101000000id_/{url}"     # the latest capture before this date
PAUSE = 2.0
LIVE_PAUSE = 100.0      # satobs.org's robots.txt crawl delay


def _get(url: str) -> tuple[int, str, bytes]:
    """(status, served URL, body) of an archive request; 404 and other HTTP errors give their status and no body."""
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "launch-history/1 (archived pages)"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            return r.status, r.geturl(), body
    except urllib.error.HTTPError as e:
        return e.code, "", b""


class Raw:
    """The raw folder: fetch_log.tsv (fetched at, status, bytes, page key, asked-for time, URL, served URL), pages/<key>.gz
    and wanted.json."""

    def __init__(self, raw: Path):
        self.raw = Path(raw)
        (self.raw / "pages").mkdir(parents=True, exist_ok=True)
        self.log: dict[str, list[str]] = {}
        p = self.raw / "fetch_log.tsv"
        for line in (p.read_text(encoding="utf-8").splitlines() if p.exists() else []):
            f = line.split("\t")
            if len(f) >= 6 and (f[5] not in self.log or f[1] == "200" or self.log[f[5]][1] not in ("200", "404")):
                self.log[f[5]] = f

    def page(self, url: str) -> str | None:
        f = self.log.get(url)
        p = self.raw / "pages" / f"{f[3]}.gz" if f and f[1] == "200" else None
        return gzip.decompress(p.read_bytes()).decode("latin-1") if p and p.exists() else None

    def add(self, url: str, status: int, served: str, body: bytes, asked: str = "20270101000000") -> None:
        import hashlib
        key = hashlib.sha256((asked + url).encode("utf-8")).hexdigest()[:24]
        if status == 200:
            (self.raw / "pages" / f"{key}.gz").write_bytes(gzip.compress(body))
        f = [nk.iso(datetime.now(UTC)), str(status), str(len(body)), key, asked, url, served]
        self.log[url] = f
        with (self.raw / "fetch_log.tsv").open("a", encoding="utf-8", newline="\n") as fh:
            fh.write("\t".join(f) + "\n")


def fetch(raw: Path, month_list: list[str], warnings_only: bool = False, budget: int | None = None, getter=_get,
          pause: float = PAUSE, sleep=None, log=print, live: bool = False) -> dict:
    """Month indexes and the wanted messages of `month_list` not yet held, from the Internet Archive. A page the
    Archive answered 404 for is not asked for there again; with `live`, it is read once from the list itself."""
    import time
    sleep = sleep or time.sleep
    r = Raw(raw)
    wp = r.raw / "wanted.json"
    want = json.loads(wp.read_text(encoding="utf-8")) if wp.exists() else []
    have = {w["url"] for w in want}
    pick = warned if warnings_only else wanted
    n = {"asked": 0, "indexes": 0, "new_wanted": 0, "messages": 0, "live": 0}

    def ask(url: str) -> str | None:
        if budget is not None and n["asked"] >= budget:
            return None
        f = r.log.get(url)
        on_list = live and f is not None and f[1] == "404" and f[4] != "live"
        if f is not None and f[1] in ("200", "404") and not on_list:
            return r.page(url)
        if n["asked"]:
            sleep(LIVE_PAUSE if on_list else pause)
        n["asked"] += 1
        st, served, body = getter(url.replace("http://", "https://", 1) if on_list else WAYBACK.format(url=url))
        r.add(url, st, served, body, "live" if on_list else "20270101000000")
        n["live"] += on_list and st == 200
        return body.decode("latin-1") if st == 200 else None

    for month in month_list:
        url = month_url(month)
        page = r.page(url) or ask(url)
        if page is None:
            continue
        n["indexes"] += 1
        for m in parse_index(page, month):
            if m["url"] not in have and pick(m["subject"]):
                want.append(m)
                have.add(m["url"])
                n["new_wanted"] += 1
    wp.write_text(json.dumps(want, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for m in want:
        if m["month"] in month_list and r.page(m["url"]) is None:
            if ask(m["url"]) is not None:
                n["messages"] += 1
            elif budget is not None and n["asked"] >= budget:
                break
    log(f"SeeSat-L fetch: {n}")
    return n


IMAGE_HOST = re.compile(r"(?i)postimg|imgur|imgbb|ibb\.co|flickr|photobucket|\.(?:jpe?g|png|gif)(?:$|\?)")


def seawarn_messages(raw: Path) -> list[dict]:
    """The held wanted messages for launch/seawarn.py: {url, archived, posted_utc, subject, text (own lines),
    image_links}. A message whose subject opens with who it is from, or whose lines trip the privacy check, is left
    out (as in `main`)."""
    from launch import privacy
    terms = privacy.private_terms()
    r = Raw(raw)
    wp = r.raw / "wanted.json"
    out = []
    for w in json.loads(wp.read_text(encoding="utf-8")) if wp.exists() else []:
        page = r.page(w["url"])
        f = r.log.get(w["url"])
        ts = re.search(r"/web/(\d{14})", f[6]) if f and len(f) > 6 else None
        body = M_BODY.search(page or "")
        if not page or not body or not (ts or f[4] == "live"):
            continue
        m = parse_message(page, w["month"], w["file"])
        if not m or not m.get("posted_utc") or FROM_SUBJECT.match(m.get("subject") or ""):
            continue
        own = own_lines(body.group(1))
        if privacy.hits(own + " " + (m.get("subject") or ""), terms):
            continue
        links = [u for u in nk._links(body.group(1)) if IMAGE_HOST.search(u)]
        out.append({"url": m["url"], "archived": f"https://web.archive.org/web/{ts.group(1)}/{m['url']}" if ts else None,
                    "read_live_utc": f[0] if not ts else None,
                    "posted_utc": m["posted_utc"], "subject": m.get("subject"), "text": own, "image_links": links})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["build", "fetch"])
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--since", default="2020-01", help="fetch: first month, YYYY-MM")
    ap.add_argument("--until", default=datetime.now(UTC).strftime("%Y-%m"), help="fetch: last month, YYYY-MM")
    ap.add_argument("--warnings-only", action="store_true", help="fetch: only messages whose subject names a warning")
    ap.add_argument("--budget", type=int, help="fetch: stop after this many requests")
    ap.add_argument("--live", action="store_true", help="fetch: read a message the Archive lacks from the list itself")
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        fetch(a.raw, months(a.since, a.until), a.warnings_only, a.budget, live=a.live)
        return 0
    h = a.root / "history"
    launches = json.loads((h / "ledger.json").read_text(encoding="utf-8"))["launches"]
    msgs = held(a.raw)
    # A message whose facts trip the privacy check, or whose subject opens with who it is from, stays private:
    # counted, not published.
    from launch import privacy
    terms = privacy.private_terms()
    kept = [x for x in msgs if not privacy.hits(json.dumps(x[0], ensure_ascii=False), terms)
            and not FROM_SUBJECT.match(x[0].get("subject") or "")]
    wanted_n = len(json.loads((a.raw / "wanted.json").read_text(encoding="utf-8")))
    doc = build(kept, launches, own_notices([h / "joey.json", h / "nsf_notams.json", h / "nk_notams.json"]),
                nga_issued(h / "wayback.json"), wanted_n, until=datetime.now(UTC).strftime("%Y-%m-%d"))
    doc["numbers"]["messages_held_by_privacy_check"] = len(msgs) - len(kept)
    (h / "forums_seesat.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    by_url = {r["url"]: r for r in doc["messages"]}
    recs = records([m for m, _, _ in kept], {m["url"]: ts for m, ts, _ in kept})
    for r in recs:                        # the join is a hint for a reader, never a match (reports.py)
        g = by_url[r["url"]]
        if g["gcat"]:
            r["launch_hint"] = {"tie": "inferred", "gcat": g["gcat"]}
    out = a.raw / "seesat-records.json"   # then: python tools/launch.py reports add FILE --name seesat-wayback
    out.write_text(json.dumps({"source_note": SOURCE_NOTE, "reports": recs}, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(json.dumps(doc["numbers"], ensure_ascii=False, indent=1))
    print(f"{len(kept)} messages, {len(recs)} records -> {out}")
    return 0


SOURCE_NOTE = ("SeeSat-L list messages from archive.org copies of the list archive at satobs.org. Times are the "
               "senders' own message times, in UTC. Senders are not named; no message text is kept.")

if __name__ == "__main__":
    raise SystemExit(main())
