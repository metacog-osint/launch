"""Posts and pages about a launch, turned into report records (launch/reports.py, schema `reports/2`).

Run by hand for one launch or a span of days; nothing here is on a schedule and `collect` calls none of it. Each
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

3. Two operators' own pages: SpaceX's upcoming-launch list (mission, site, date and a local time; it carries no
   time of its own change, so a record is dated by the read, `time_basis` "capture") and Rocket Lab's news list
   (headline, day and link).

4. One account's own posts on Bluesky, picked by hand. The public API (`public.api.bsky.app`, read with no
   account; its robots.txt allows crawling the public parts of the API) gives an account's latest 100 posts in one
   request. A person reads them and writes a picks file: for each post worth a record its record key, the Launch
   Library 2 id of the launch it is about, the claim type, one line in Launch's own words and the facts taken
   from it. `bluesky_records()` adds what the feed gives (the post's time, a link by the account's permanent id,
   the language) and refuses the whole file when a pick is not in the feed read, is a repost of another account,
   or has a title that repeats 40 or more consecutive characters of the post. The post's text is read only for
   that check and never reaches a record. The time is the earlier of the time the poster's app wrote into the
   post and the time the network indexed it. Bluesky posts cannot be edited, so the basis is "source".

Which launch a record belongs to is given by the person running the reader (`--tie "NROL-132=<Launch Library 2
id>"`, or `ll2` in a pick): a name in the source is matched as written, and a line that matches no tie is left
out. A report never sets a match, a vehicle or a join.

Standard-library Python only.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlsplit

FAA_BASE = "https://www.fly.faa.gov"
FAA_LIST = (FAA_BASE + "/adv/adv_list?whichAdvisories=ATCSCC&advisoryCategory=NotAll&date={day}&_airflow=on"
            "&_ctop=on&_gStop=on&_gDelay=on&_route=on&other=true&_other=on")
FAA_PUBLISHER = "FAA Air Traffic Control System Command Center"
SPACEX_UPCOMING = "https://content.spacex.com/api/spacex-website/launches-page-tiles/upcoming"
SPACEX_PAGE = "https://www.spacex.com/launches/{slug}"
ROCKETLAB_NEWS = "https://rocketlabcorp.com/updates/"
ROCKETLAB_BASE = "https://rocketlabcorp.com"
BSKY_FEED = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
BSKY_QUERY = "?actor={actor}&limit=100&filter=posts_and_author_threads"   # own posts and own threads, no replies
BSKY_POST = "https://bsky.app/profile/{did}/post/{rkey}"
BSKY_RUN = 40   # a title sharing this many consecutive characters with a post is the post's wording, not Launch's
FMT = "%Y-%m-%dT%H:%M:%SZ"
X_EPOCH_MS = 1288834974657          # X (Twitter) snowflake ids count milliseconds from 4 Nov 2010
WEIBO_EPOCH_S = 515483463           # Weibo post ids count seconds from this offset
TID = "234567abcdefghijklmnopqrstuvwxyz"   # Bluesky record keys: base32-sortable, 53 bits of microseconds first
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
    m = re.search(r"PLANNED LAUNCH\s*/\s*REENTRY\s*:?[ \t]*\r?\n(.*?)(?:\n[ \t\r]*\n[A-Z][A-Z0-9 /()]+:|\Z)",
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


def faa_records(plans: list[dict], ties: dict[str, str]) -> list[dict]:
    """Report records from operations plans (each {"advn", "sent_utc", "url", "launches": faa_launches()}), oldest
    first: for every tied launch, one record each time its primary or backup windows differ from the plan before."""
    out, last = [], {}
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
                        "launch_hint": {"ll2": [ll2], "tie": "named"}, "via": "feed"})
    return out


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


def bluesky_feed_url(actor: str, cursor: str | None = None) -> str:
    """One page (100 posts, newest first) of an account's own posts. `actor` is a DID or a handle."""
    return (BSKY_FEED + BSKY_QUERY.format(actor=quote(actor.strip(), safe=":."))
            + (f"&cursor={quote(cursor, safe='')}" if cursor else ""))


def bluesky_link(did: str, rkey: str) -> str:
    """A link to a Bluesky post by the account's permanent id: it carries no handle and survives a change of one."""
    return BSKY_POST.format(did=did, rkey=rkey)


def _stamp(s) -> datetime | None:
    try:
        dt = datetime.fromisoformat(str(s).strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def bluesky_cursor(body: bytes | str) -> str | None:
    """Where the next (older) page of an author feed starts, or None on the last page."""
    doc = json.loads(body)
    cur = doc.get("cursor") if isinstance(doc, dict) else None
    return cur if isinstance(cur, str) and cur else None


def bluesky_feed(body: bytes | str) -> list[dict]:
    """The posts of one author-feed page: [{"did", "rkey", "posted_utc", "repost", "reply", "lang", "text"}], in the
    feed's order. `did` is the post's own author, so on a repost it is another account's. `posted_utc` is the
    earlier of the record's `createdAt` (the poster's clock) and the post's `indexedAt` (the network's), None when
    neither parses. `text` is carried for `bluesky_records()`'s wording check only."""
    doc = json.loads(body)
    out = []
    for item in (doc.get("feed") if isinstance(doc, dict) else None) or []:
        post = item.get("post") if isinstance(item, dict) else None
        m = re.fullmatch(r"at://(did:[a-z]+:[A-Za-z0-9._:%-]+)/app\.bsky\.feed\.post/([a-z2-7]{13})",
                         str(post.get("uri")) if isinstance(post, dict) else "")
        if not m:
            continue
        rec = post["record"] if isinstance(post.get("record"), dict) else {}
        times = [t for t in (_stamp(rec.get("createdAt")), _stamp(post.get("indexedAt"))) if t]
        reason, langs = item.get("reason"), rec.get("langs")
        out.append({"did": m.group(1), "rkey": m.group(2), "posted_utc": _iso(min(times)) if times else None,
                    "repost": isinstance(reason, dict) and str(reason.get("$type")).endswith("reasonRepost"),
                    "reply": isinstance(rec.get("reply"), dict),
                    "lang": langs[0] if isinstance(langs, list) and langs and isinstance(langs[0], str) else None,
                    "text": str(rec.get("text") or "")})
    return out


def _repeats(title: str, text: str, n: int = BSKY_RUN) -> bool:
    a, b = " ".join(title.lower().split()), " ".join(text.lower().split())
    return any(a[i:i + n] in b for i in range(len(a) - n + 1))


def bluesky_records(rows: list[dict], picks: list[dict], publisher: str, author_kind: str) -> list[dict]:
    """Report records for the hand-picked posts of one account. `rows` are `bluesky_feed()` rows; a pick is
    {"rkey", "ll2", "claim", "title", "extract"} and may carry a `check`. The feed gives the time, the link and the
    language; the pick gives everything said about the post, in Launch's words. Raises ValueError naming every
    refused pick (not in the feed, a repost, no time, no launch, a title that repeats the post), so nothing is
    written from a file with one bad pick. A private member's posts are not read this way: the id and the link
    name the account."""
    if author_kind == "member":
        raise ValueError("a private member's account is not read by this reader")
    own = {}
    for r in rows:
        if not r["repost"]:
            own.setdefault(r["rkey"], r)
    seen, out, bad = {r["rkey"] for r in rows}, [], []
    for p in picks:
        rkey, title = str(p.get("rkey") or ""), " ".join(str(p.get("title") or "").split())
        row = own.get(rkey)
        if row is None:
            bad.append(f"{rkey or '?'}: " + ("a repost, not the account's own post" if rkey in seen
                                              else "not in the feed read"))
        elif not row["posted_utc"]:
            bad.append(f"{rkey}: the feed gives the post no time")
        elif not isinstance(p.get("ll2"), str) or not p["ll2"].strip():
            bad.append(f"{rkey}: no Launch Library 2 id (ll2)")
        elif not title or _repeats(title, row["text"]):
            bad.append(f"{rkey}: " + (f"the title repeats {BSKY_RUN} or more characters of the post; write it in "
                                      "Launch's words" if title else "no title"))
        else:
            rec = {"id": f"bsky:{row['did']}/{rkey}", "kind": "social", "platform": "bluesky", "publisher": publisher,
                   "author_kind": author_kind, "url": bluesky_link(row["did"], rkey), "title": title,
                   "title_kind": "ours", "claim": p.get("claim"), "extract": p.get("extract") or None,
                   "posted_utc": row["posted_utc"], "posted_precision": "second", "time_basis": "source",
                   "lang": row["lang"], "launch_hint": {"ll2": [p["ll2"].strip()], "tie": "named"},
                   "check": p.get("check") or None, "via": "api"}
            out.append({k: v for k, v in rec.items() if v is not None})
    if bad:
        raise ValueError("picks refused:\n  " + "\n  ".join(bad))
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
