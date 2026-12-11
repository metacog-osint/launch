"""SeeSat-L, the satellite observers' mailing list (satobs.org/seesat), read from archive.org copies only.

The list archive is Hypermail: one index page a month (`/seesat/Oct-2021/index.html`) lists every message with its
subject and its time in UTC; each message is a page (`/seesat/Oct-2021/0123.html`) with a Date header in UTC.
Observers post launch tracks, closure notices (NOTAMs, NAVAREA and HYDROPAC warnings) and the launches and missile
tests those notices point to, often before the launch.

What this reader keeps: each message's link, subject (the list's own title for it), time, and the facts its own
lines carry (quoted lines of earlier messages, starting with ">", are dropped): notice numbers, stated dates, slip
or scrub words, links. Sender names and addresses are never kept, and no message text leaves the page.

`wanted(subject)` picks the messages worth reading from a month index: launches, warnings and missile tests, not
observation reports. `records()` turns read messages into report records (`reports/2`); the facts file
`history/forums_seesat.json` and its join are written once the archived messages are read.

Standard-library Python only.
"""
from __future__ import annotations

import html
import re
from datetime import datetime, timezone

from launch import forum_nk as nk

PREFIX = "seesat"
RUN = "seesat-wayback"
PUBLISHER = "SeeSat-L mailing list"
HOST = "http://www.satobs.org/seesat"
UTC = timezone.utc

I_ROW = re.compile(r'<li><a href="(\d{4}\.html)"[^>]*>(.*?)</a>&nbsp;<a name="msg\d+"[^>]*>.*?</a>&nbsp;<em>\(([^<)]*)\)'
                   r'</em>', re.S)
M_DATE = re.compile(r'<span id="date"><dfn>Date</dfn>:\s*([^<]+)</span>')
M_SUBJ = re.compile(r'<h1>(.*?)</h1>', re.S)
M_BODY = re.compile(r'<!-- body="start" -->(.*?)<!-- body="end" -->', re.S)
T_HM = re.compile(r"\w{3} (\w{3}) (\d{1,2}) (\d{4}) - (\d{1,2}):(\d{2}):(\d{2}) UTC")
_MON = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}

WANT = re.compile(r"(?i)\b(NOTAMs?|NAVAREA|HYDRO(?:PAC|LANT|ARC)|nav ?warn\w*|navigational warning|warning area|"
                  r"launch\w*|missile|ICBM|SLBM|IRBM|FOBS|test fir\w*|drop zone|hazard area|"
                  r"Plesetsk|Baikonur|Vostochn\w*|Kapustin|Jiuquan|Taiyuan|Xichang|Wenchang|Hainan|Sohae|Semnan|"
                  r"Shahroud|Sriharikota|Tanegashima|Uchinoura|Naro|Long March|CZ-\d|Kuaizhou|Ceres|Zhuque|Kinetica|"
                  r"Soyuz|Angara|Proton|Rokot|PSLV|GSLV|LVM3|SSLV|H-?IIA|H3|Epsilon|Nuri|Simorgh|Qaem|Safir|"
                  r"Chollima|Unha|Hwasong|Bulava|Yars|Sarmat|Agni|Shaheen|Ghauri|JL-\d|DF-\d+)\b")
NOT_WANTED = re.compile(r"(?i)\.OBS\b|\bOBS\b|^\s*(?:re:\s*)?\d{4}[A-Z]{3}\d{1,2}")


def wanted(subject: str) -> bool:
    s = html.unescape(subject or "")
    return bool(WANT.search(s)) and not NOT_WANTED.search(s)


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


def parse_message(page: str, month: str, file: str) -> dict | None:
    """One message page: link, subject, UTC time, and what its own lines carry. None when it is not a message."""
    body = M_BODY.search(page)
    date = M_DATE.search(page)
    if not body or not date:
        return None
    at = list_time(html.unescape(date.group(1)))
    subj = M_SUBJ.search(page)
    own = own_lines(body.group(1))
    links = [u for u in nk._links(body.group(1)) if not nk.SOCIAL.search(u.split("/")[2] if u.count("/") >= 2 else "")]
    c = nk.carries(own, at)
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


SOURCE_NOTE = ("SeeSat-L list messages from archive.org copies of the list archive at satobs.org. Times are the "
               "archive's own message times in UTC. Senders are not named; no message text is kept.")
