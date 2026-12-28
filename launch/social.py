"""Posts and pages about a launch, turned into report records (launch/reports.py, schema `reports/2`).

Run by hand for one launch or a span of days, except the FAA operations plans, which `collect` also reads on each
run (`faa_tie()`, `faa_advance()`: a plan line tied to a scheduled launch by site and window). Each
reader returns records for `python tools/launch.py reports add`, and each record is a link, a time, a grade and
the facts taken from the source in Launch's words. No post text is kept.

1. Dating a post from its id, with no request to the platform. X and Weibo ids and Bluesky record keys are made
   from the time of posting, so a link found anywhere (a forum post, an article, Launch Library 2's own update
   notes) dates the post it points at: `post_time(url)`. The time is the platform's own (`time_basis` "source");
   it says nothing of a later edit, which only the page shows. A Mastodon id is not read: a server numbers a post
   when it stores it, which for a post from another server is later than the posting (measured 13 h on one).

2. The FAA Air Traffic Control System Command Center's operations plan advisories. The plan is reissued several
   times a day and its PLANNED LAUNCH/REENTRY block lists each launch that touches US-managed airspace with a
   primary and a backup window. One record for each change of a launch's line, dated by the advisory's send time:
   the first listing, a new primary (a slip or an advance), a new backup. A backup window is the next attempt
   already on paper, so the day a slip is announced its new time has usually been in the plan for a day or more:
   the record keeps it as `extract.backup_utc`. Grade A, a US Government work. The plan is traffic management
   planning, not a launch commitment: a record reads "the plan lists".

3. Bluesky author feeds of the watchers in history/watchers.json, read through Bluesky's public AppView
   (`public.api.bsky.app`, `app.bsky.feed.getAuthorFeed`, no account). The reader only finds the post a person
   picked and dates it; the person writes the claim and the one-line description in Launch's words (a picks file,
   `bluesky_records()`). A pick whose post is not in the feed is refused, and so is a description that repeats 40 or
   more characters of the post. The post text is read for that check only and never written. Bluesky's rate-limit
   page (its docs source, read 11 Dec 2026) gives no number for the public AppView, only that its limits are
   generous, and a response carries no rate-limit headers: the reader asks once every 2 seconds, at most
   `BSKY_PAGES` pages an account, and keeps each answer so a page is asked for once a day.

4. Two operators' own pages: SpaceX's upcoming-launch list (mission, site, date and a local time; it carries no
   time of its own change, so a record is dated by the read, `time_basis` "capture") and Rocket Lab's news list
   (headline, day and link).

5. Three agency and operator news lists: the China Aerospace Science and Technology Corporation's group news
   (CASC, spacechina.com), the China National Space Administration's news (CNSA, cnsa.gov.cn) and the Indian Space
   Research Organisation's press releases (ISRO, isro.gov.in). Each list gives a headline, a link and a day, the
   day being the publisher's own calendar day (Beijing or India time), not a UTC day. CASC's list prints month and
   day only: the year is taken from the day of the read, stepping back a year where the list crosses a new year.
   ISRO's copyright policy lets its material be reproduced with the source acknowledged, so an ISRO record keeps
   the headline. CASC's legal statement asks for written permission before its text is used, and CNSA's pages
   state its copyright with no licence, so for those two a record keeps the link and the day and describes the item
   in Launch's words (`title_kind` "ours"): the headline is read to find the tied launch and is never written.
   All three publish after a launch far more often than before one, so most records are outcomes.

Which launch a record belongs to is given by the person running the reader (`--tie "NROL-132=<Launch Library 2
id>"`): a name in the source is matched as written, and a line that matches no tie is left out. A report never
sets a match, a vehicle or a join.

Standard-library Python only.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urljoin, urlsplit

FAA_BASE = "https://www.fly.faa.gov"
FAA_LIST = (FAA_BASE + "/adv/adv_list?whichAdvisories=ATCSCC&advisoryCategory=NotAll&date={day}&_airflow=on"
            "&_ctop=on&_gStop=on&_gDelay=on&_route=on&other=true&_other=on")
FAA_PUBLISHER = "FAA Air Traffic Control System Command Center"
SPACEX_UPCOMING = "https://content.spacex.com/api/spacex-website/launches-page-tiles/upcoming"
SPACEX_PAGE = "https://www.spacex.com/launches/{slug}"
ROCKETLAB_NEWS = "https://rocketlabcorp.com/updates/"
ROCKETLAB_BASE = "https://rocketlabcorp.com"
CASC_NEWS = "https://www.spacechina.com/n25/n2014789/n2014804/index.html"
CNSA_NEWS = "https://www.cnsa.gov.cn/n6758823/n6758838/index.html"
ISRO_PRESS = "https://www.isro.gov.in/Press.html"
# publisher, author kind, language, whether a record may carry the source's own headline, the source's short name
AGENCIES = {
    "casc": ("China Aerospace Science and Technology Corporation", "operator", "zh", False, "CASC"),
    "cnsa": ("China National Space Administration", "agency", "zh", False, "CNSA"),
    "isro": ("Indian Space Research Organisation", "agency", "en", True, "ISRO"),
}
_OUTCOME = re.compile(r"成功发射|发射成功|圆满成功|发射任务|失利|失败|successful|accomplished|launches|launched|"
                      r"anomaly|fail|could not be", re.I)
_FAILED = re.compile(r"失利|失败|anomaly|fail|could not be|unsuccessful", re.I)
_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
FMT = "%Y-%m-%dT%H:%M:%SZ"
X_EPOCH_MS = 1288834974657          # X (Twitter) snowflake ids count milliseconds from 4 Nov 2010
WEIBO_EPOCH_S = 515483463           # Weibo post ids count seconds from this offset
TID = "234567abcdefghijklmnopqrstuvwxyz"   # Bluesky record keys: base32-sortable, 53 bits of microseconds first
BSKY_API = "https://public.api.bsky.app/xrpc/"
BSKY_FEED = BSKY_API + "app.bsky.feed.getAuthorFeed?actor={actor}&limit=100&filter=posts_and_author_threads"
BSKY_PAGES = 10                     # at most 1,000 posts an account a read
BSKY_SKEW_S = 3600                  # a post whose own time is over an hour before Bluesky indexed it is refused
QUOTE_RUN = 40                      # a description may not repeat this many characters of the post
_WINDOW = re.compile(r"(\d\d)/(\d\d)/(\d\d)\s+(\d{4})Z\s*-\s*(\d{4})Z")


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime(FMT)


def x_time(post_id: int | str) -> str:
    return _iso(datetime.fromtimestamp(((int(post_id) >> 22) + X_EPOCH_MS) / 1000, timezone.utc))


def weibo_time(post_id: int | str) -> str:
    return _iso(datetime.fromtimestamp((int(post_id) >> 22) + WEIBO_EPOCH_S, timezone.utc))


def bluesky_time(rkey: str) -> str | None:
    """The time in a Bluesky record key. The poster's app sets it, so it is the poster's clock, not the network's."""
    if len(rkey) != 13 or any(c not in TID for c in rkey):
        return None
    n = 0
    for c in rkey:
        n = n * 32 + TID.index(c)
    return _iso(datetime.fromtimestamp((n >> 10) / 1e6, timezone.utc))


def post_time(url: str) -> dict | None:
    """{"platform", "id", "posted_utc"} for a post link whose id carries its time, else None. X and Weibo ids are
    read only above 10**15: older ids are plain counters."""
    parts = urlsplit(url.strip())
    host, path = parts.netloc.lower().removeprefix("www.").removeprefix("mobile."), parts.path
    if host in ("x.com", "twitter.com"):
        m = re.search(r"/status(?:es)?/(\d+)", path)
        if m and int(m.group(1)) > 10 ** 15:
            return {"platform": "x", "id": f"x:{m.group(1)}", "posted_utc": x_time(m.group(1))}
    elif host in ("weibo.com", "m.weibo.cn", "weibo.cn"):
        m = re.search(r"/(?:detail|status)/(\d+)", path) or re.search(r"/\d+/(\d{16,})$", path)
        if m and int(m.group(1)) > 10 ** 15:
            return {"platform": "weibo", "id": f"weibo:{m.group(1)}", "posted_utc": weibo_time(m.group(1))}
    elif host == "bsky.app":
        m = re.search(r"/profile/([^/]+)/post/([a-z2-7]{13})$", path)
        if m and (t := bluesky_time(m.group(2))):
            return {"platform": "bluesky", "id": f"bsky:{m.group(1)}/{m.group(2)}", "posted_utc": t}
    return None


def x_link(post_id: int | str) -> str:
    """A link to an X post that carries no account name."""
    return f"https://x.com/i/status/{int(post_id)}"


def _text(body: bytes | str) -> str:
    t = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    t = re.sub(r"(?i)<br\s*/?>", "\n", t)
    return html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")


def _cells(row: str) -> list[str]:
    return [" ".join(_text(c).split()) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)]


def faa_plan_list(body: bytes | str) -> list[dict]:
    """The operations plans on one day's advisory list: number, send time (UTC) and link, oldest first."""
    t = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S | re.I):
        cells, link = _cells(row), re.search(r'href="?([^" >]+)', row)
        if len(cells) < 5 or not link or not cells[3].upper().startswith("OPERATIONS PLAN"):
            continue
        try:
            sent = datetime.strptime(cells[4], "%m/%d/%y %H:%M").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        out.append({"advn": cells[0], "sent_utc": _iso(sent), "url": FAA_BASE + html.unescape(link.group(1))})
    return sorted(out, key=lambda p: (p["sent_utc"], p["advn"]))


def _window(s: str) -> dict | None:
    m = _WINDOW.search(s)
    if not m:
        return None
    mo, d, y, a, b = m.groups()
    try:
        start = datetime(2000 + int(y), int(mo), int(d), int(a[:2]), int(a[2:]), tzinfo=timezone.utc)
        end = start.replace(hour=int(b[:2]), minute=int(b[2:]))
    except ValueError:
        return None
    if end <= start:
        end += timedelta(days=1)
    return {"open_utc": _iso(start), "close_utc": _iso(end)}


def faa_launches(body: bytes | str) -> list[dict]:
    """The PLANNED LAUNCH/REENTRY block of one operations plan: [{"name", "line", "primary", "backups"}]. The block
    is line-based (a name line, PRIMARY and BACKUP lines, a blank line between launches) and ends at the next
    heading. A window that does not parse is kept in `line` and left out of `primary` or `backups`."""
    m = re.search(r"(?:PLANNED LAUNCH(?:\s*/\s*REENTRY)?|LAUNCH\s*/\s*REENTRY)\s*:?[ \t]*\r?\n(.*?)(?:\n[ \t\r]*\n[A-Z][A-Z0-9 /()]+:|\Z)",
                  _text(body), re.S)
    out = []
    for block in re.split(r"\n[ \t\r]*\n", m.group(1)) if m else []:
        lines = [" ".join(x.split()) for x in block.splitlines() if x.strip()]
        if not lines or not any(x.startswith("PRIMARY") for x in lines) or lines[0].startswith(("PRIMARY", "BACKUP")):
            continue
        out.append({"name": lines[0], "line": " ".join(lines),
                    "primary": next((w for x in lines if x.startswith("PRIMARY") and (w := _window(x))), None),
                    "backups": [w for x in lines if x.startswith("BACKUP") for w in [_window(x)] if w]})
    return out


def _tied(name: str, ties: dict[str, str]) -> str | None:
    up = name.upper()
    return next((i for k, i in ties.items() if k.upper() in up), None)


def _when(w: dict | None) -> str:
    if not w:
        return "not given"
    a, b = datetime.strptime(w["open_utc"], FMT), datetime.strptime(w["close_utc"], FMT)
    return f"{a.day} {a.strftime('%b')} {a.strftime('%H%M')}Z-{b.strftime('%H%M')}Z"


def faa_records(plans: list[dict], ties: dict[str, str], last: dict | None = None,
                tie: str = "named") -> list[dict]:
    """Report records from operations plans (each {"advn", "sent_utc", "url", "launches": faa_launches()}), oldest
    first: for every tied launch, one record each time its primary or backup windows differ from the plan before.
    `last` ({ll2 id: (primary, backups)}) carries that state between calls and is updated in place."""
    out, last = [], {} if last is None else last
    for p in sorted(plans, key=lambda p: (p["sent_utc"], p["advn"])):
        for l in p.get("launches") or []:
            ll2 = _tied(l["name"], ties)
            if not ll2:
                continue
            state = (l["primary"], l["backups"])
            prev = last.get(ll2)
            if prev == state:
                continue
            last[ll2] = state
            net, old = (l["primary"] or {}).get("open_utc"), ((prev or (None,))[0] or {}).get("open_utc")
            claim = "slip" if prev and net and old and net != old else "announcement"
            what = "now lists" if claim == "slip" else "lists" if not prev else "changes the backup for"
            extract = {k: v for k, v in (("net_utc", net), ("net_precision", "minute" if net else None),
                                         ("prev_net_utc", old if claim == "slip" else None),
                                         ("window_end_utc", (l["primary"] or {}).get("close_utc")),
                                         ("backup_utc", l["backups"][0]["open_utc"] if l["backups"] else None),
                                         ("reason", "not stated" if claim == "slip" else None),
                                         ("reason_kind", "not_stated" if claim == "slip" else None)) if v}
            day = p["sent_utc"][:10].replace("-", "")
            slug = re.sub(r"[^a-z0-9]+", "-", l["name"].split(",")[0].lower()).strip("-")
            out.append({"id": f"faa-plan:{day}-{p['advn']}:{slug}", "kind": "release", "platform": "web",
                        "publisher": FAA_PUBLISHER, "author_kind": "agency", "url": p["url"],
                        "title": (f"FAA operations plan {what} {l['name']}: primary {_when(l['primary'])}, backup "
                                  f"{_when(l['backups'][0]) if l['backups'] else 'none'}")[:200],
                        "title_kind": "ours", "claim": claim, "extract": extract, "posted_utc": p["sent_utc"],
                        "posted_precision": "minute", "time_basis": "source", "lang": "en",
                        "launch_hint": {"ll2": [ll2], "tie": tie}, "via": "feed"})
    return out


# The scheduled lane (collect): a plan line is tied to a scheduled launch by its site and its windows, never by name.
# (site words on the plan line, site words in the Launch Library 2 location)
FAA_SITES = ((("VANDENBERG",), ("vandenberg",)),
             (("CAPE CANAVERAL", "KENNEDY", "CCSFS", "KSC"), ("cape canaveral", "kennedy")),
             (("WALLOPS", "MID-ATLANTIC REGIONAL"), ("wallops",)),
             (("STARBASE", "BOCA CHICA"), ("starbase", "boca chica")),
             (("MOJAVE",), ("mojave",)))
FAA_SLACK = timedelta(minutes=5)   # a scheduled time this far outside a plan window still counts as inside it
FAA_TIE_DAYS = 21                  # a name not listed for this long loses its tie: names can come round again
FAA_KEEP_DAYS = 30                 # records stay in the lane this long; the report log keeps them for good
FAA_SEEN = 400                     # plan ids remembered


def _faa_site(text: str) -> tuple | None:
    up = text.upper()
    return next((s for s in FAA_SITES if any(w in up for w in s[0])), None)


def faa_tie(launches: list[dict], schedule: list[dict]) -> dict[str, str]:
    """{plan launch name: Launch Library 2 id} for the launches of one plan. A name is tied when exactly one
    scheduled launch at its site, timed to the hour or better, has its time inside the primary or a backup window,
    and no other line of the plan fits that launch. Reentry lines are never tied."""
    fits = {}
    for l in launches:
        head, _, place = l["name"].partition(",")
        site = _faa_site(place)
        if not site or "REENTRY" in head.upper():
            continue
        windows = [w for w in [l.get("primary"), *(l.get("backups") or [])] if w]
        hit = []
        for r in schedule:
            net = _utc_s(r.get("net"))
            where = str(r.get("location") or "").lower()
            if not net or str(r.get("net_precision")).lower() not in ("second", "minute", "hour") or \
                    not any(w in where for w in site[1]):
                continue
            if any(_utc_s(w["open_utc"]) - FAA_SLACK <= net <= _utc_s(w["close_utc"]) + FAA_SLACK for w in windows):
                hit.append(r["id"])
        if len(hit) == 1:
            fits[l["name"]] = hit[0]
    taken = list(fits.values())
    return {name: i for name, i in fits.items() if taken.count(i) == 1}


def faa_advance(state: dict | None, plans: list[dict], schedule: list[dict], read_at: str) -> dict:
    """The lane's kept state after reading `plans` (ones not seen before): {"seen": [plan ids], "ties": {name:
    {"ll2", "at"}}, "last": {ll2: [primary, backups]}, "records": [report records, first_seen_utc this read]}.
    A tie made once holds while the name stays listed, so a slip the schedule does not show yet is still recorded."""
    state = state or {}
    now = _utc_s(read_at)
    seen = list(state.get("seen") or [])
    ties = dict(state.get("ties") or {})
    last = {k: (v[0], v[1]) for k, v in (state.get("last") or {}).items()}
    records = list(state.get("records") or [])
    for p in sorted(plans, key=lambda p: (p["sent_utc"], p["advn"])):
        sent = _utc_s(p["sent_utc"])
        ties = {n: t for n, t in ties.items() if (sent - _utc_s(t["at"])).days < FAA_TIE_DAYS}
        fresh = faa_tie(p["launches"], schedule)
        held = {t["ll2"] for t in ties.values()}
        for l in p["launches"]:
            name = l["name"]
            if name in ties:
                ties[name] = {**ties[name], "at": p["sent_utc"]}
            elif name in fresh and fresh[name] not in held:
                ties[name] = {"ll2": fresh[name], "at": p["sent_utc"]}
        for l in p["launches"]:
            if l["name"] in ties:
                for r in faa_records([{**p, "launches": [l]}], {l["name"]: ties[l["name"]]["ll2"]}, last, "inferred"):
                    records.append({**r, "first_seen_utc": read_at})
        seen.append(f"{p['sent_utc'][:10]}/{p['advn']}")
    records = [r for r in records if (now - _utc_s(r["posted_utc"])).days < FAA_KEEP_DAYS]
    return {"seen": seen[-FAA_SEEN:], "ties": ties, "last": {k: list(v) for k, v in last.items()},
            "records": records}


def faa_past(plans: list[dict], launches: list[dict]) -> tuple[list[dict], dict]:
    """(records, counts) for operations plans of the past, tied to launches already flown. A plan name's listings
    less than FAA_TIE_DAYS apart are one listing. The whole listing is tied when its lines fit exactly one launch
    (`faa_tie()`), so the windows the plan gave before a slip are kept too; a listing that fits none or two is left
    out. `counts` is {"listings", "tied"}."""
    plans = sorted(plans, key=lambda p: (p["sent_utc"], p["advn"]))
    listings, current = [], {}
    for p in plans:
        sent = _utc_s(p["sent_utc"])
        fits = faa_tie(p["launches"], launches)
        for l in p["launches"]:
            name = l["name"]
            g = current.get(name)
            if not g or (sent - g["at"]).days >= FAA_TIE_DAYS:
                g = current[name] = {"name": name, "ids": set(), "plans": [], "at": sent}
                listings.append(g)
            g["at"] = sent
            g["plans"].append({**p, "launches": [l]})
            if name in fits:
                g["ids"].add(fits[name])
    records, tied = [], 0
    for g in listings:
        if "REENTRY" in g["name"].partition(",")[0].upper() or len(g["ids"]) != 1:
            continue
        tied += 1
        records += faa_records(g["plans"], {g["name"]: next(iter(g["ids"]))}, None, "inferred")
    seen: dict[str, int] = {}
    for r in records:   # two lines of one plan can share a first part ("SPACEX STARLINK" at two sites)
        n = seen[r["id"]] = seen.get(r["id"], 0) + 1
        if n > 1:
            r["id"] = f"{r['id']}-{n}"
    return records, {"listings": len(listings), "tied": tied}


def spacex_upcoming(body: bytes | str) -> list[dict]:
    """SpaceX's upcoming-launch list: [{"title", "slug", "site", "date", "time"}]. The list gives a date and a time
    with no zone; against Launch Library 2 they are local time at the launch site, so they are kept as listed and
    never turned into UTC here."""
    doc = json.loads(body)
    out = []
    for x in doc if isinstance(doc, list) else []:
        if not isinstance(x, dict) or not x.get("title") or not re.fullmatch(r"\d{4}-\d\d-\d\d", str(x.get("launchDate"))):
            continue
        t = str(x.get("launchTime") or "")
        out.append({"title": " ".join(str(x["title"]).split()), "slug": str(x.get("link") or ""),
                    "site": " ".join(str(x.get("launchSite") or "").split()) or None, "date": x["launchDate"],
                    "time": t[:5] if re.fullmatch(r"\d\d:\d\d(:\d\d)?", t) else None})
    return out


def spacex_records(rows: list[dict], ties: dict[str, str], read_at: str) -> list[dict]:
    """One record per tied mission and listed time. The list has no time of its own change: the record is dated by
    this read (`time_basis` "capture"), and a later read that finds a new time adds a new record. The listed time is
    local and stays in the title; `extract` carries only the day."""
    out = []
    for r in rows:
        ll2 = _tied(r["title"], ties)
        if not ll2:
            continue
        slug = r["slug"].strip("/").split("/")[-1]
        url = SPACEX_PAGE.format(slug=slug) if re.fullmatch(r"[a-z0-9-]+", slug) else "https://www.spacex.com/launches"
        key = hashlib.sha256(f"{url}|{r['date']}|{r['time']}".encode()).hexdigest()[:16]
        when = r["date"] + (f" {r['time']} local time at the launch site" if r["time"] else "")
        out.append({"id": f"web:{key}", "kind": "release", "platform": "web", "publisher": "SpaceX",
                    "author_kind": "operator", "url": url,
                    "title": f"SpaceX's launch list gives {r['title']}{', ' + r['site'] if r['site'] else ''}: {when}"[:200],
                    "title_kind": "ours", "claim": "announcement",
                    "extract": {"net_utc": f"{r['date']}T00:00:00Z", "net_precision": "day"},
                    "time_basis": "capture", "captured_utc": read_at, "first_seen_utc": read_at, "lang": "en",
                    "launch_hint": {"ll2": [ll2], "tie": "named"}, "via": "api"})
    return out


def rocketlab_news(body: bytes | str) -> list[dict]:
    """Rocket Lab's news list: [{"date", "title", "url"}], in the page's order."""
    t = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    out, seen = [], set()
    for href, inner in re.findall(r'<a[^>]+href="(/updates/[^"#?]+)"[^>]*>(.*?)</a>', t, re.S):
        text = " ".join(_text(inner).split())
        m = re.match(r"([A-Z][a-z]+ \d{1,2}, \d{4})\s+(.*?)(?:\s+Read more)?$", text)
        if not m or href in seen:
            continue
        try:
            day = datetime.strptime(m.group(1), "%B %d, %Y").strftime("%Y-%m-%d")
        except ValueError:
            continue
        seen.add(href)
        out.append({"date": day, "title": m.group(2)[:200], "url": ROCKETLAB_BASE + href})
    return out


def rocketlab_records(items: list[dict], ties: dict[str, str]) -> list[dict]:
    """One record per news item whose headline names a tied launch. The page gives a day, not a time."""
    out = []
    for it in items:
        ll2 = _tied(it["title"], ties)
        if not ll2:
            continue
        low = it["title"].lower()
        claim = "outcome" if re.search(r"mission success|successfully|anomaly|fail", low) else "announcement"
        out.append({"id": "web:" + hashlib.sha256(it["url"].encode()).hexdigest()[:16], "kind": "release",
                    "platform": "web", "publisher": "Rocket Lab", "author_kind": "operator", "url": it["url"],
                    "title": it["title"], "title_kind": "source", "claim": claim,
                    "posted_utc": f"{it['date']}T00:00:00Z", "posted_precision": "day", "time_basis": "source",
                    "lang": "en", "launch_hint": {"ll2": [ll2], "tie": "named"}, "via": "feed"})
    return out


def casc_news(body: bytes | str, read_at: str) -> list[dict]:
    """CASC's group news list: [{"date", "title", "url"}], newest first as the page has it. The page prints
    month and day only. The newest item takes the latest year that puts its day no more than two days after the
    read (`read_at`, UTC; Beijing's day runs ahead of UTC), and the year steps back where the next item down the
    list is more than a month later in the calendar than the one above it."""
    t = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    read = datetime.strptime(read_at[:10], "%Y-%m-%d")
    out, year, prev = [], read.year + 1, None
    for href, inner, md in re.findall(r'<li>\s*<a[^>]+href="([^"]+/content\.html)"[^>]*>(.*?)</a>\s*'
                                      r'<span>\s*(\d\d-\d\d)\s*</span>', t, re.S):
        month, dom = int(md[:2]), int(md[3:])
        try:
            day = datetime(year, month, dom)
            while day > (read + timedelta(days=2) if prev is None else prev + timedelta(days=31)):
                year -= 1
                day = datetime(year, month, dom)
        except ValueError:
            continue
        prev = day
        title = " ".join(_text(inner).split())
        if title:
            out.append({"date": day.strftime("%Y-%m-%d"), "title": title[:200], "url": urljoin(CASC_NEWS, href)})
    return out


def cnsa_news(body: bytes | str) -> list[dict]:
    """CNSA's news list: [{"date", "title", "url"}], in the page's order. Each item carries its full date."""
    t = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    out, seen = [], set()
    for li in re.findall(r'<li class="cont_list_li[^"]*">(.*?)</li>', t, re.S):
        a = re.search(r'<a[^>]+href="([^"]+/content\.html)"[^>]*title="([^"]*)"', li)
        d = re.search(r'ejlist_cont_tit_rq">\s*(\d{4}-\d\d-\d\d)\s*<', li)
        if not a or not d or a.group(1) in seen:
            continue
        try:
            datetime.strptime(d.group(1), "%Y-%m-%d")
        except ValueError:
            continue
        seen.add(a.group(1))
        title = " ".join(html.unescape(a.group(2)).split())
        if title:
            out.append({"date": d.group(1), "title": title[:200], "url": urljoin(CNSA_NEWS, a.group(1))})
    return out


def _isro_day(s: str) -> str | None:
    """"August 12, 2026", "Mar 26, 2023", "Nov, 23, 2022", "Feb,14,2022" -> "2026-08-12"; else None."""
    parts = [p for p in re.split(r"[,\s]+", s.strip()) if p]
    if len(parts) != 3 or parts[0][:3].lower() not in _MONTHS:
        return None
    try:
        return datetime(int(parts[2]), _MONTHS.index(parts[0][:3].lower()) + 1, int(parts[1])).strftime("%Y-%m-%d")
    except ValueError:
        return None


def isro_press(body: bytes | str) -> list[dict]:
    """ISRO's press release table, every year's tab: [{"date", "title", "url"}], in the page's order. A row whose
    date does not parse is left out, not guessed."""
    t = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    out, seen = [], set()
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 3:
            continue
        a = re.search(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', cells[1], re.S)
        day = _isro_day(" ".join(_text(cells[2]).split()))
        if not a or not day:
            continue
        url = urljoin(ISRO_PRESS, a.group(1).strip())
        title = " ".join(_text(a.group(2)).split())
        if title and url not in seen:
            seen.add(url)
            out.append({"date": day, "title": title[:200], "url": url})
    return out


def agency_records(source: str, items: list[dict], ties: dict[str, str]) -> list[dict]:
    """One record per list item whose headline names a tied launch (`source`: a key of AGENCIES). The day is the
    publisher's own calendar day. Where the source's terms do not allow its text to be reused the title is
    Launch's own line, built from the tie's name and the kind of item, and the headline is not kept."""
    publisher, author_kind, lang, keep_headline, short = AGENCIES[source]
    out = []
    for it in items:
        name = next((k for k in ties if k.upper() in it["title"].upper()), None)
        if not name:
            continue
        outcome = bool(_OUTCOME.search(it["title"]))
        if keep_headline:
            title, title_kind = it["title"], "source"
        else:
            what = ("reports a launch failure" if _FAILED.search(it["title"]) else "reports the launch") \
                if outcome else "carries a news item"
            title, title_kind = f"{short} {what}: {name} (news list, dated {it['date']} local)", "ours"
        out.append({"id": "web:" + hashlib.sha256(it["url"].encode()).hexdigest()[:16], "kind": "release",
                    "platform": "web", "publisher": publisher, "author_kind": author_kind, "url": it["url"],
                    "title": title, "title_kind": title_kind, "claim": "outcome" if outcome else "announcement",
                    "posted_utc": f"{it['date']}T00:00:00Z", "posted_precision": "day", "time_basis": "source",
                    "lang": lang, "launch_hint": {"ll2": [ties[name]], "tie": "named"}, "via": "feed"})
    return out


def parse_ties(pairs: list[str]) -> dict[str, str]:
    """["NROL-132=<ll2 id>", ...] -> {"NROL-132": "<ll2 id>"}."""
    out = {}
    for p in pairs or []:
        name, _, ll2 = p.partition("=")
        if not name.strip() or not ll2.strip():
            raise ValueError(f"a tie is NAME=LL2ID, got {p!r}")
        out[name.strip()] = ll2.strip()
    return out


def bluesky_link(did: str, rkey: str) -> str:
    """A link to a Bluesky post by the account's DID, so it still works if the account changes its handle."""
    return f"https://bsky.app/profile/{did}/post/{rkey}"


def _utc_s(t: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(str(t).replace("Z", "+00:00")).astimezone(timezone.utc).replace(microsecond=0)
    except ValueError:
        return None


def bluesky_feed(body: bytes | str) -> tuple[list[dict], str | None]:
    """One page of an author feed -> ([{"did", "rkey", "uri", "created_utc", "indexed_utc", "repost", "reply",
    "lang", "text"}], next cursor). `text` is for the checks in `bluesky_records()` only."""
    doc = json.loads(body)
    rows = []
    for it in doc.get("feed") or []:
        p = it.get("post") or {}
        rec, uri = p.get("record") or {}, str(p.get("uri") or "")
        m = re.fullmatch(r"at://(did:[a-z]+:[A-Za-z0-9._:-]+)/app\.bsky\.feed\.post/([a-z2-7]{13})", uri)
        if not m:
            continue
        created, indexed = _utc_s(rec.get("createdAt")), _utc_s(p.get("indexedAt"))
        rows.append({"did": m.group(1), "rkey": m.group(2), "uri": uri,
                     "created_utc": _iso(created) if created else None, "indexed_utc": _iso(indexed) if indexed else None,
                     "repost": str((it.get("reason") or {}).get("$type", "")).endswith("reasonRepost"),
                     "reply": bool(rec.get("reply")), "lang": ((rec.get("langs") or [None])[0]),
                     "text": str(rec.get("text") or "")})
    return rows, doc.get("cursor") or None


def _squash(s: str) -> str:
    return " ".join(str(s).lower().split())


def repeats_post(title: str, text: str, run: int = QUOTE_RUN) -> bool:
    """True when the description repeats `run` or more characters of the post (case and spacing ignored)."""
    t, x = _squash(title), _squash(text)
    return len(t) >= run and any(t[i:i + run] in x for i in range(len(t) - run + 1))


def bluesky_records(rows: list[dict], picks: list[dict], accounts: dict) -> list[dict]:
    """`reports/2` records for picked posts. `accounts` {key: {"did", "publisher", "author_kind", "watcher"?}};
    each pick {"acct", "rkey", "ll2", "claim", "title", "extract"?, "check"?, "lang"?}; `lang` is the
    post's own language tag unless the pick gives one (the tag is set by the poster's app and can be wrong). The post time is the post's own (`createdAt`,
    second), or Bluesky's index time when that is earlier. Raises ValueError naming every pick that is not the
    account's own post in `rows`, whose description repeats the post, or whose two times are over an hour apart."""
    own = {(r["did"], r["rkey"]): r for r in rows if not r["repost"]}
    out, bad = [], []
    for n, p in enumerate(picks):
        a = accounts.get(p.get("acct")) or {}
        row = own.get((a.get("did"), p.get("rkey")))
        who = f"pick {n} ({p.get('acct')}/{p.get('rkey')})"
        if not a:
            bad.append(f"{who}: account not in the picks file")
            continue
        if not row:
            bad.append(f"{who}: not the account's own post in the feed read")
            continue
        if repeats_post(p.get("title") or "", row["text"]):
            bad.append(f"{who}: the description repeats {QUOTE_RUN} or more characters of the post")
            continue
        times = [t for t in (row["created_utc"], row["indexed_utc"]) if t]
        if not times:
            bad.append(f"{who}: the post has no time")
            continue
        if len(times) == 2 and abs((datetime.strptime(times[1], FMT) - datetime.strptime(times[0], FMT))
                                   .total_seconds()) > BSKY_SKEW_S:
            bad.append(f"{who}: the post's own time and Bluesky's index time are over an hour apart")
            continue
        rec = {"id": f"bsky:{row['did']}/{row['rkey']}", "kind": "social", "platform": "bluesky",
               "publisher": a["publisher"], "author_kind": a["author_kind"], "url": bluesky_link(row["did"], row["rkey"]),
               "title": p["title"], "title_kind": "ours", "claim": p["claim"], "extract": p.get("extract") or None,
               "posted_utc": min(times), "posted_precision": "second", "time_basis": "source",
               "lang": p.get("lang") or row["lang"], "launch_hint": {"ll2": [p["ll2"]], "tie": "named"}, "check": p.get("check"),
               "via": "api"}
        if a.get("watcher"):
            rec["watcher"] = a["watcher"]
        out.append({k: v for k, v in rec.items() if v is not None})
    if bad:
        raise ValueError("picks refused:\n  " + "\n  ".join(bad))
    return out
