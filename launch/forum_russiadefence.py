"""The Russia Defence Forum (russiadefence.net), read from archive.org copies only.

The forum runs on Forumotion. Its "Strategic Rocket and Space Forces" subforum holds long news threads, one per
programme (Angara, Sarmat, the Strategic Rocket Forces, military satellites, the space programme by year), 25 posts
to a page (`/t153-slug`, then `/t153p25-slug`, `/t153p50-slug`). Members mostly pass on news of a launch or a
missile test after it has happened; a few posts paste a closure notice.

What this reader keeps: each post's link, its thread's title, its time, and the facts its own words carry (posts it
quotes from other members are dropped): notice numbers, navigational warnings with their printed issue times, slip
or scrub words with the reason class and the dates stated, and the hosts it links to. Member names are never kept,
and no post text leaves the page.

Times. A page prints post times in the forum's clock as the archive's crawler saw it, and one line gives that
clock's own reading ("Current date/time is Tue May 28, 2024 3:48 am"). The clock's offset from UTC on the capture is
that reading less the capture's time, to the nearest half hour. A page with no such line is not read. The forum
prints each post in the clock's daylight-saving state on the post's own date, not the capture's: the same April post
reads the same on a copy taken in January (clock UTC+1) and one taken in May (UTC+2). So where the capture's offset
and date fit a zone that keeps European or North American summer time (`DST_BASES`), a post takes that zone's
offset on its own date (`post_offset`); any other clock is applied as read. The archive does not say which zone the
crawler was shown, so a post's time can be an hour out where a clock fits both a summer-time zone and a fixed one
(UTC+3 in summer, UTC-3 in summer, UTC in winter).

Joins (`join_post`). A pasted warning or a NOTAM held in Launch's own notice files joins as on SeeSat-L
(`forum_seesat.join_launch`: `area` or `window`). Otherwise a post joins a launch it names (`named`): its own words
hold, in one sentence, a launch word and the launch's vehicle family or one of its payload names, and it was posted
from 3 days before the launch to 3 days after it (a launch with no time of day: its date, at 12:00 UTC); the
nearest such launch. A family that flies often (another launch of it within 30 days: Soyuz, Falcon) does not single
out a launch by its name alone, so there the family word joins only a post made from the launch to 2 days after it;
a payload or flight name joins over the whole 3 days either side. Nothing else is joined.

`python -m launch.forum_russiadefence build --raw DIR` writes `history/forums_russiadefence.json` and the records
file for `reports add`.

Standard-library Python only.
"""
from __future__ import annotations

import argparse
import gzip
import html
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from launch import forum_nk as nk
from launch import forum_seesat as seesat
from launch import forums

PREFIX = "russiadefence"
RUN = "russiadefence-wayback"
PUBLISHER = "Russia Defence Forum"
HOST = "https://www.russiadefence.net"
UTC = timezone.utc
PER_PAGE = 25

P_POST = re.compile(r'<div id="p(\d+)" class="post\b')
P_AUTHOR = re.compile(r'<p class="author">(.*?)</p>', re.S)
P_ENTRY = re.compile(r'<div class="post-entry">(.*?)<div class="post-footer', re.S)
P_SIG = re.compile(r'<div class="signature_div".*', re.S)
P_TITLE = re.compile(r"<title>(.*?)</title>", re.S)
P_NOW = re.compile(r"Current date/time is\s+([^<]+)")
P_URL = re.compile(r"russiadefence\.net(?::80)?/t(\d+)(?:p(\d+))?-([^?#\s]*)")
T_POST = re.compile(r"(?:\w{3}\s+)?([A-Za-z]{3})\s+(\d{1,2}),\s+(\d{4}),?\s+(\d{1,2}):(\d{2})\s*([AaPp][Mm])?\s*$")
T_REL = re.compile(r"(Today|Yesterday)\s+at\s+(\d{1,2}):(\d{2})\s*([AaPp][Mm])?\s*$", re.I)
_MON = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
_Q_OPEN = re.compile(r"(?is)<blockquote\b[^>]*>\s*(?:<div>\s*)?<cite>(?:(?!</cite>).)*?wrote:(?:(?!</cite>).)*?</cite>")
_BQ = re.compile(r"(?i)<(/?)blockquote\b[^>]*>")


def _hour(h: str, ampm: str | None) -> int:
    n = int(h)
    if ampm:
        n = n % 12 + (12 if ampm.lower() == "pm" else 0)
    return n


def clock_time(text: str, now: datetime | None = None) -> datetime | None:
    """A time as a page prints it, naive, in the forum's clock: 'Mon Jul 19, 2010 3:47 am', or 'Today at 3:47 am'
    and 'Yesterday at 11:02 pm' against the page's own clock reading."""
    t = html.unescape(re.sub(r"<[^>]+>", " ", text or "")).replace("\xa0", " ").strip()
    try:
        m = T_POST.search(t)
        if m and m.group(1).lower() in _MON:
            return datetime(int(m.group(3)), _MON[m.group(1).lower()], int(m.group(2)), _hour(m.group(4), m.group(6)),
                            int(m.group(5)))
        m = T_REL.search(t)
        if m and now:
            day = now.date() - timedelta(days=1 if m.group(1).lower() == "yesterday" else 0)
            return datetime(day.year, day.month, day.day, _hour(m.group(2), m.group(4)), int(m.group(3)))
    except ValueError:
        return None
    return None


def clock_offset(page: str, ts: str) -> tuple[timedelta | None, datetime | None]:
    """The forum clock's offset from UTC on this capture, to the half hour, and the clock's own reading."""
    m = P_NOW.search(page)
    now = clock_time(m.group(1)) if m else None
    if not now:
        return None, None
    hours = (now.replace(tzinfo=UTC) - nk.ts_utc(ts)).total_seconds() / 3600
    half = round(hours * 2) / 2
    if abs(hours - half) > 0.2 or abs(half) > 14:
        return None, now
    return timedelta(hours=half), now


def own_html(body: str) -> str:
    """A post's body without its signature and without the other members' posts it quotes (a quote headed
    'name wrote:'). A quote with no member named stays: that is how notices and outside material are pasted."""
    body = P_SIG.sub("", body)
    while True:
        m = _Q_OPEN.search(body)
        if not m:
            break
        depth, end = 1, None
        for b in _BQ.finditer(body, m.end()):
            depth += -1 if b.group(1) else 1
            if depth == 0:
                end = b.end()
                break
        body = body[:m.start()] + " " + (body[end:] if end else "")
    return body


_HREF = re.compile(r'(?i)href="(https?://[^"]+)"')
_URL = re.compile(r"https?://[^\s<>\"']+")


def link_hosts(own: str) -> list[str]:
    """Hosts a post's own part links to, in a link or as a bare address; social hosts and the forum's own left out."""
    urls = _HREF.findall(own) + _URL.findall(re.sub(r"<[^>]+>", " ", own))
    hosts = {re.sub(r"^www\.", "", u.split("/")[2].lower()) for u in urls if u.count("/") >= 2}
    return sorted(h for h in hosts if h and not nk.SOCIAL.search(h) and "russiadefence.net" not in h)


def _nth_sunday(year: int, month: int, n: int) -> int:
    """Day of the month of the nth Sunday (n = -1: the last)."""
    if n > 0:
        first = datetime(year, month, 1)
        return 1 + (6 - first.weekday()) % 7 + 7 * (n - 1)
    last = (datetime(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1))
    return last.day - (last.weekday() + 1) % 7


def eu_summer(at: datetime) -> bool:
    """European summer time at this UTC time: the last Sunday of March, 01:00 UTC, to the last Sunday of October."""
    a = datetime(at.year, 3, _nth_sunday(at.year, 3, -1), 1)
    b = datetime(at.year, 10, _nth_sunday(at.year, 10, -1), 1)
    return a <= at.replace(tzinfo=None) < b


def na_summer(at: datetime, base: float) -> bool:
    """North American daylight time at this UTC time in the zone whose standard offset is `base` hours: the second
    Sunday of March, 02:00 standard time, to the first Sunday of November, 02:00 daylight time (the rule since 2007;
    before it, the first Sunday of April to the last Sunday of October)."""
    y = at.year
    if y >= 2007:
        a, b = datetime(y, 3, _nth_sunday(y, 3, 2), 2), datetime(y, 11, _nth_sunday(y, 11, 1), 1)
    else:
        a, b = datetime(y, 4, _nth_sunday(y, 4, 1), 2), datetime(y, 10, _nth_sunday(y, 10, -1), 1)
    local = at.replace(tzinfo=None) + timedelta(hours=base)
    return a <= local < b


# standard-time offsets (hours) of the zones read as keeping summer time, and the rule each follows
DST_BASES = {0.0: "eu", 1.0: "eu", 2.0: "eu", -4.0: "na", -5.0: "na", -6.0: "na", -7.0: "na", -8.0: "na"}


def _summer(rule: str, at: datetime, base: float) -> bool:
    return eu_summer(at) if rule == "eu" else na_summer(at, base)


def clock_zone(off: timedelta, captured: datetime) -> tuple[float, str] | None:
    """(standard offset in hours, rule) of the summer-time zone this capture's clock fits, else None: the offset less
    the hour of summer time in force at the capture must be one of `DST_BASES`. A clock at UTC is read as UTC."""
    hours = off.total_seconds() / 3600
    for base, rule in DST_BASES.items():
        if hours and _summer(rule, captured, base) == (hours == base + 1) and hours in (base, base + 1):
            return base, rule
    return None


def post_offset(off: timedelta, captured: datetime, naive: datetime) -> timedelta:
    """The clock's offset from UTC for a post printed as `naive`: the zone's own offset on the post's date where the
    capture's clock fits a summer-time zone, else the capture's offset."""
    zone = clock_zone(off, captured)
    if not zone:
        return off
    base, rule = zone
    summer = timedelta(hours=base + 1)
    return summer if _summer(rule, naive - summer, base) else timedelta(hours=base)


def parse_thread(page: str, ts: str, url: str) -> dict | None:
    """One thread page: thread id, page offset, title, the clock offset, and each post's id, UTC time and what its
    own words carry. None when the page is not a thread page or its clock cannot be read."""
    u = P_URL.search(url)
    marks = list(P_POST.finditer(page))
    off, now = clock_offset(page, ts)
    if not u or not marks or off is None:
        return None
    title = P_TITLE.search(page)
    thread, start, slug = u.group(1), int(u.group(2) or 0), u.group(3)
    posts = []
    captured = nk.ts_utc(ts)
    for i, mk in enumerate(marks):
        chunk = page[mk.start(): marks[i + 1].start() if i + 1 < len(marks) else len(page)]
        a, e = P_AUTHOR.search(chunk), P_ENTRY.search(chunk)
        naive = clock_time(a.group(1), now) if a else None
        if not naive or not e:
            continue
        at = (naive - post_offset(off, captured, naive)).replace(tzinfo=UTC)
        mine = own_html(e.group(1))
        own = nk._text(mine)
        c = forums.carries(own, at)
        ws = seesat.warnings(own, at)
        if ws:
            c["warnings"] = ws
        links = link_hosts(mine)
        p = {"post": mk.group(1), "posted_utc": nk.iso(at), "names": named_words(own)}
        if c:
            p["carries"] = c
        if links:
            p["link_hosts"] = links
        posts.append(p)
    path = f"/t{thread}{'p%d' % start if start else ''}-{slug}"
    return {"thread": thread, "start": start, "url": HOST + path, "title": re.sub(r"\s+-\s+Page \d+$", "", nk._text(title.group(1))) if title else None,
            "clock_hours": off.total_seconds() / 3600, "posts": posts}


# ---- the launch a post names ------------------------------------------------------------------------------------
W_LAUNCH = re.compile(r"(?i)\b(launched|lift(?:ed|s)?[- ]?off|blast(?:ed|s)? off|test[- ]fir(?:ed|es|ing)|"
                      r"test[- ]launch(?:ed)?|launch (?:of|from|was|is|took|has|on|at)\b|"
                      r"(?:successful(?:ly)?|today'?s|rescheduled|scheduled|planned|postponed|delayed) launch|"
                      r"placed in(?:to)? orbit)\b")
_SENT = re.compile(r"(?<=[.!?])\s+|\n+")
W_NAME = re.compile(r"[A-Za-z][A-Za-z]{3,}(?:[- ]?\d+[A-Za-z0-9.]*)*")
NAMED_DAYS = 3
BUSY_DAYS = 30      # another launch of the family this near: the family word alone does not single out a launch
BUSY_AFTER_DAYS = 2
ALIASES = {"rs-24": "yars", "rs-28": "sarmat", "rs-12m": "topol", "ss-27": "topol", "ss-29": "yars", "ss-x-30": "sarmat",
           "ss-x-29": "sarmat", "rsm-56": "bulava", "r-30": "bulava", "rsm-54": "sineva", "r-29rmu": "sineva",
           "pl-19": "nudol", "a-235": "nudol", "14ts033": "nudol", "53t6": "53t6", "sm-3": "sm-3"}
GENERIC = {"kosmos", "cosmos", "satellite", "rocket", "missile", "booster", "unknown", "test", "mission", "block"}


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def named_words(own: str) -> list[str]:
    """The name-like words, normalised, of the sentences of a post's own text that speak of a launch as an event
    ('launched', 'lifted off', 'test-fired', 'launch of'; 'launch vehicle' alone does not count): the words a
    launch's vehicle family or payload names are looked for in. Never published."""
    out = set()
    for sent in _SENT.split(own):
        if W_LAUNCH.search(sent):
            out |= {_norm(m.group(0)) for m in W_NAME.finditer(sent)}
            low = sent.lower()
            out |= {v for k, v in ALIASES.items() if k in low}
    return sorted(w for w in out if len(w) >= 4)


def launch_names(x: dict) -> tuple[set, set]:
    """(family words, exact names) a post may name a launch by: the vehicle's first word (and its whole name), and
    the flight and payload names that carry a number ('Kosmos-2575'); bare generic words never."""
    fam, exact = set(), set()
    v = (x.get("vehicle_raw") or x.get("vehicle") or "").strip()
    first = re.match(r"[A-Za-z]{4,}", v)
    if first and first.group(0).lower() not in GENERIC:
        fam.add(first.group(0).lower())
    if len(_norm(v)) >= 4:
        fam.add(_norm(v))
    for n in [x.get("flight")] + list((x.get("payloads") or {}).get("names") or []):
        n = _norm(re.sub(r"\?", "", n or ""))
        if len(n) >= 6 and re.search(r"\d", n) and re.match(r"[a-z]{3,}", n):
            exact.add(n)
            if n.startswith("kosmos"):
                exact.add("cosmos" + n[6:])
    return fam, exact


def _launch_time(x: dict) -> datetime | None:
    if x.get("time"):
        return nk._t(x["time"])
    if x.get("date"):
        return datetime.strptime(x["date"] + " 12", "%Y-%m-%d %H").replace(tzinfo=UTC)
    return None


def index_launches(launches: list[dict]) -> list[tuple]:
    out = []
    for x in launches:
        t = _launch_time(x)
        if t and x.get("kind") != "combat":
            fam, exact = launch_names(x)
            if fam or exact:
                out.append((t, fam, exact, x))
    out.sort(key=lambda r: r[0])
    return out


def join_named(names: list[str], posted: datetime, index: list[tuple]) -> dict | None:
    """The nearest launch within NAMED_DAYS of the post that one of its name words names: a payload or flight name
    first, else the vehicle family. A family with another launch within BUSY_DAYS joins by its name alone only a
    post made from the launch to BUSY_AFTER_DAYS after it."""
    if not names:
        return None
    have = set(names)
    span, busy = timedelta(days=NAMED_DAYS), timedelta(days=BUSY_DAYS)
    near = []
    for t, fam, exact, x in index:
        if abs(t - posted) > span or not ((exact & have) or (fam & have)):
            continue
        if not exact & have:
            hit = fam & have
            often = any(x2 is not x and abs(t2 - t) <= busy and f2 & hit for t2, f2, _, x2 in index)
            if often and not timedelta(0) <= posted - t <= timedelta(days=BUSY_AFTER_DAYS):
                continue
        near.append((abs((t - posted).total_seconds()), bool(exact & have), x))
    if not near:
        return None
    near.sort(key=lambda r: (not r[1], r[0]))
    return near[0][2]


def join_post(p: dict, launches: list[dict], index: list[tuple], own: dict[str, list]) -> tuple[dict | None, str | None]:
    c = p.get("carries") or {}
    posted = nk._t(p["posted_utc"])
    for w in c.get("warnings", []):
        g, how = seesat.join_launch(w.get("windows") or [], w.get("points") or [], launches)
        if g:
            return g, how
    notams = [n for n in c.get("notices", []) if nk.N_NOTAM.fullmatch(n)]
    if notams:
        g, how = seesat.join_launch(*seesat.notam_windows(notams, posted, own), launches)
        if g:
            return g, how
    g = join_named(p.get("names") or [], posted, index)
    return (g, "named") if g else (None, None)


# ---- build ----------------------------------------------------------------------------------------------------
def held(raw: Path) -> list[tuple[dict, str]]:
    """(parsed thread page, capture timestamp) for every cached thread page in `raw`, the newest capture of each."""
    best: dict[tuple, tuple] = {}
    for line in (raw / "fetch_log.tsv").read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        u = P_URL.search(f[5]) if len(f) >= 7 else None
        ts = re.search(r"/web/(\d{14})", f[6]) if u else None
        if not u or f[1] != "200" or not ts or not (raw / "pages" / (f[3] + ".gz")).exists():
            continue
        key = (u.group(1), int(u.group(2) or 0))
        if key not in best or ts.group(1) > best[key][0]:
            best[key] = (ts.group(1), f[3], f[5])
    out = []
    for key in sorted(best, key=lambda k: (int(k[0]), k[1])):
        ts, name, url = best[key]
        page = gzip.decompress((raw / "pages" / (name + ".gz")).read_bytes()).decode("utf-8", "replace")
        d = parse_thread(page, ts, url)
        if d:
            out.append((d, ts))
    return out


def build(pages: list[tuple[dict, str]], launches: list[dict], own: dict[str, list] | None = None,
          issued: dict[str, str] | None = None, since: str = "2020-01-01", until: str | None = None) -> dict:
    """forums_russiadefence.json: one row per post since `since` that carries a fact or names a launch, the threads
    read, and the numbers."""
    own, issued = own or {}, issued or {}
    index = index_launches(launches)
    rows, threads, seen, read = [], {}, set(), 0
    for d, ts in pages:
        t = threads.setdefault(d["thread"], {"thread": d["thread"], "title": d["title"], "url": None, "pages": 0,
                                             "posts": 0})
        t["pages"] += 1
        if d["start"] == 0 or not t["url"]:
            t["url"] = re.sub(r"/t(\d+)p\d+-", r"/t\1-", d["url"])
        for p in d["posts"]:
            if p["post"] in seen or p["posted_utc"][:10] < since:
                continue
            seen.add(p["post"])
            read += 1
            t["posts"] += 1
            c = p.get("carries") or {}
            g, how = join_post(p, launches, index, own)
            if not c and not g:
                continue
            words = [k for k in ("slip", "scrub") if c.get(k)]
            rows.append({
                "id": f"{PREFIX}:t{d['thread']}.{p['post']}", "url": f"{d['url']}#{p['post']}",
                "archive_url": f"https://web.archive.org/web/{ts}/{d['url']}#{p['post']}",
                "captured_utc": nk.iso(nk.ts_utc(ts)), "thread": d["thread"], "thread_title": d["title"],
                "posted_utc": p["posted_utc"],
                "warnings": [{k: v for k, v in w.items() if k != "points"} for w in c.get("warnings", [])],
                "notices": c.get("notices", []), "words": words,
                "reason_kind": c.get("reason_kind") if words else None, "dates": c.get("dates", []) if words else [],
                "link_hosts": p.get("link_hosts", []), "gcat": g["tag"] if g else None, "join": how,
                "launch_utc": (g.get("time") or g.get("date")) if g else None})
    rows.sort(key=lambda r: (r["posted_utc"], r["id"]))
    return {"source": PUBLISHER, "host": HOST, "run": RUN,
            "clock": "each page's own clock reading against its capture time; summer time by the post's own date", "threads": list(threads.values()),
            "posts": rows, "numbers": numbers(rows, launches, issued, read, len(pages), since, until)}


def numbers(rows, launches, issued, read, pages_n, since, until) -> dict:
    """Coverage of launches since `since` and when the first joined post came against the launch."""
    by_tag = {x["tag"]: x for x in launches}
    span = [x for x in launches if x.get("date", "") >= since and (until is None or x["date"] <= until)]
    joined: dict[str, list] = {}
    for r in rows:
        if r["gcat"] in by_tag:
            joined.setdefault(r["gcat"], []).append(r)
    non_us = nk._non_us_orbital(launches, since, until)
    ru = [x for x in non_us if x.get("country") == "RU"]
    missiles = [x for x in span if x.get("kind") in ("missile", "lofted missile")]
    ru_m = [x for x in missiles if x.get("country") == "RU"]
    by_country: dict = {}
    for x in span:
        if x["tag"] in joined:
            k = f"{x.get('country') or '?'} {'missile' if 'missile' in (x.get('kind') or '') else x.get('kind')}"
            by_country[k] = by_country.get(k, 0) + 1
    first, before = [], 0
    for tag, rs in joined.items():
        L = by_tag[tag]
        if not L.get("time"):
            continue
        h = min((nk._t(r["posted_utc"]) - nk._t(L["time"])).total_seconds() / 3600 for r in rs)
        first.append(h)
        before += h < 0
    seen_w, after_own, held_n = set(), [], 0
    for r in rows:
        for w in r["warnings"]:
            if w["number"] in seen_w:
                continue
            seen_w.add(w["number"])
            held_n += w["number"] in issued
            if w.get("issued_utc"):
                after_own.append((nk._t(r["posted_utc"]) - nk._t(w["issued_utc"])).total_seconds() / 3600)
    return {
        "since": since, "until": until, "pages_read": pages_n, "posts_read": read, "posts_kept": len(rows),
        "posts_with_notice_numbers": sum(1 for r in rows if r["notices"]),
        "posts_with_slip_or_scrub_words": sum(1 for r in rows if r["words"]),
        "warnings_pasted": len(seen_w), "warnings_also_in_launch_nga_archive": held_n,
        "post_hours_after_printed_issue_time_median": nk._med(after_own), "printed_issue_n": len(after_own),
        "posts_joined": sum(1 for r in rows if r["gcat"]),
        "joined_by": {k: sum(1 for r in rows if r["join"] == k) for k in ("area", "window", "named")},
        "launches_joined": len(joined), "launches_joined_by_state_and_kind": dict(sorted(by_country.items())),
        "non_us_orbital_launches": len(non_us),
        "non_us_orbital_with_post": sum(1 for x in non_us if x["tag"] in joined),
        "russian_orbital_launches": len(ru), "russian_orbital_with_post": sum(1 for x in ru if x["tag"] in joined),
        "missile_tests": len(missiles), "missile_tests_with_post": sum(1 for x in missiles if x["tag"] in joined),
        "russian_missile_tests": len(ru_m), "russian_missile_tests_with_post": sum(1 for x in ru_m if x["tag"] in joined),
        "first_post_hours_after_launch_median": nk._med(first), "timed_launches_joined": len(first),
        "launches_with_a_post_before_launch": before,
    }


def records(doc: dict) -> list[dict]:
    """Report records (reports/2), one per kept post that carries notice numbers."""
    out = []
    for r in doc["posts"]:
        if not r["notices"]:
            continue
        hint = {"tie": "inferred"}
        if r["gcat"]:
            hint["gcat"] = r["gcat"]
        elif len(r["dates"]) == 1:
            hint["date"] = r["dates"][0]
        out.append({"id": r["id"], "kind": "forum", "platform": "forum", "publisher": PUBLISHER,
                    "author_kind": "member", "grade": "C", "url": r["url"], "archive_url": r["archive_url"],
                    "title": (r["thread_title"] or "Russia Defence Forum post")[:200], "title_kind": "source",
                    "claim": "notice", "extract": {"notices": r["notices"][:12]}, "posted_utc": r["posted_utc"],
                    "posted_precision": "minute", "time_basis": "source", "captured_utc": r["captured_utc"],
                    "published_utc": r["posted_utc"], "retro": True, "lang": "en", "launch_hint": hint,
                    "check": {"state": "unchecked"}, "run": RUN, "via": "archive"})
    return out


SOURCE_NOTE = ("Russia Defence Forum posts from archive.org copies of the forum's Strategic Rocket and Space Forces "
               "threads. Times are the forum's own post times, set to UTC from each page's clock. Members are not "
               "named; no post text is kept.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    a = ap.parse_args(argv)
    h = a.root / "history"
    launches = json.loads((h / "ledger.json").read_text(encoding="utf-8"))["launches"]
    doc = build(held(a.raw), launches,
                seesat.own_notices([h / "joey.json", h / "nsf_notams.json", h / "nk_notams.json"]),
                seesat.nga_issued(h / "wayback.json"), until=datetime.now(UTC).strftime("%Y-%m-%d"))
    from launch import privacy
    terms = privacy.private_terms()
    kept = [r for r in doc["posts"] if not privacy.hits(json.dumps(r, ensure_ascii=False), terms)]
    doc["numbers"]["posts_held_by_privacy_check"] = len(doc["posts"]) - len(kept)
    doc["posts"] = kept
    (h / "forums_russiadefence.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    recs = records(doc)
    out = a.raw / "russiadefence-records.json"   # then: python tools/launch.py reports add FILE --name russiadefence-wayback
    out.write_text(json.dumps({"source_note": SOURCE_NOTE, "reports": recs}, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(json.dumps(doc["numbers"], ensure_ascii=False, indent=1))
    print(f"{len(kept)} posts, {len(recs)} records -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
