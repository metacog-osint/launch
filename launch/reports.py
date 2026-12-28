"""A log of public reports that name or point at a launch: news headlines and forum thread titles, each graded by
the kind of source it is, kept for good in data/reports.json. The site publishes it in parts, one file a year with
data/reports.json holding the recent years and listing the parts (split()); the release copy is whole.

Two inputs, both already read by other steps, so this log makes no request of its own:
- the Spaceflight News API articles the `news` lane read this run (launch/news.py): headline, outlet, publication
  time and link, tied to the scheduled launches' Launch Library 2 ids. `first_seen_utc` is the run's read time, and
  the union keeps the earliest, so it records when Launch first saw the report.
- the NASASpaceflight forum thread titles in NotamForChina's link list (history/nsf_links.json, launch/nsf.py). That
  list is pinned at one commit, so a thread has no time Launch first saw it: these are marked `retro` and carry no
  `first_seen_utc`. They must never be scored for lead time.

Grade, from the kind of source and never from what the report says:
- A: the launch operator's or agency's own release (the outlet is an operator or agency);
- B: an established news outlet (any other outlet the Spaceflight News API lists);
- C: a forum or social post.

A report is a report: it never sets a match level, a vehicle or a join, and nothing in the live picture or the
History list reads this file. `launch_hint` holds what the report itself gives (Launch Library 2 ids, or the date,
time and vehicle a thread title gives) for later scoring.

A third input (schema `reports/2`): the record files in history/reports/, one file per research run or source,
written by `python tools/launch.py reports add FILE --name NAME`. Their records are posts and pages a person or a
hand-run reader found for a launch (an operator's or agency's page or feed item, a post on a social platform, an
archived forum post) and carry what the report claims and how it is dated:
- `claim`: announcement, speculation, notice (a closure notice posted or pointed at), slip, scrub, cancellation,
  outcome or other, with the facts taken from it in `extract` (a new date, a stated reason in Launch's words, notice
  numbers). One claim a record.
- `platform` and `author_kind`. The grade follows the author, whatever the platform: an operator, agency or
  office-holder is A, an outlet or its reporter B, a named analyst or a private member C.
- `posted_utc` with `time_basis`: `source` is the platform's own post time on a post with no edit mark; `edit` the
  time of an edit the page shows; `capture` means the source gives no usable time and `captured_utc` (the earliest
  archive capture or page read that shows the claim) is only an upper bound; `none` is undated. Lead time is scored
  on `source` and `edit` only. `published_utc` repeats `posted_utc` for older readers.
- `first_seen_utc` stays what it was: when Launch itself read the report live. A record gathered after the fact has
  none and is `retro`.
- `check`: unchecked, confirmed or contradicted, and by what. An unverified claim is kept and shown attributed.
- `watcher`: the key of a row in history/watchers.json, the register of known launch watchers (an analyst, reporter,
  outlet or long-standing pen name, with the accounts it posts from and its measured record). The change log shows
  "known watcher" beside the grade. The mark says who posted and how that account has done; it never changes the
  grade, and like every report it never sets a match.
The files are public, so a record holds only the fields in FIELDS: no post text, and no name, handle or profile link
of a private person (`author_kind` member: the publisher is the community, and a link that carries the handle is
left out). `title` is the source's own headline or thread title, else one line in Launch's words (`title_kind`).

A private individual's post on a social platform (`unconfirmed_form()`) is kept in a shorter form: the time it was
posted, to the minute; the platform; one line in Launch's words; the launch it concerns; and `check` state
`unconfirmed`. It carries no link and no id from the platform, because either opens the post and so names its author,
and no handle. Its id is the run's name and a number. A forum thread is not such a post, and every other author kind
keeps its link.

Standard-library Python only.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

DATASET = "reports"
LOG_URL = "https://launch.theintelligence.company/data/reports.json"
ABOUT = ("Public reports that name or point at a launch, as Launch read them: news headlines (Spaceflight News API, "
         "links only) and NASASpaceflight forum thread titles (from NotamForChina's list). Graded by source type: "
         "A operator or agency release, B news outlet, C forum or social post. A report is not a confirmation and "
         "sets no match, vehicle or join. Forum titles are marked retro: they have no first-seen time. Records with "
         "a `claim` are posts and pages found for a launch by hand or by a hand-run reader: `time_basis` says how "
         "each is dated (`source` the platform's own time, `edit` an edit's, `capture` only a no-later-than bound, "
         "`none` undated), and `check` whether the claim was later confirmed. A private individual's post is kept as "
         "its time, its platform and one line in Launch's words, marked `unconfirmed`, with no link and no name. No "
         "post text is kept.")
SCHEMA = "reports/2"
RECORDS_DIR = "history/reports"   # one file per research run or source, written by `reports add`
KINDS = ("news", "forum", "social", "release")
PLATFORMS = ("x", "bluesky", "mastodon", "telegram", "weibo", "wechat", "reddit", "youtube", "forum", "web", "snapi")
GRADE_OF = {"operator": "A", "agency": "A", "official": "A", "outlet": "B", "reporter": "B", "analyst": "C",
            "member": "C"}
CLAIMS = ("announcement", "speculation", "notice", "slip", "scrub", "cancellation", "outcome", "other")
TIME_BASES = ("source", "edit", "capture", "none")
SCORED_BASES = ("source", "edit")   # the only time bases a lead time may be measured on
PRECISIONS = ("second", "minute", "hour", "day")
NET_PRECISIONS = PRECISIONS + ("month", "quarter", "year")
REASON_KINDS = ("weather", "vehicle", "payload", "ground", "range", "recovery", "regulatory", "not_stated", "other")
TITLE_KINDS = ("source", "ours")
TIES = ("named", "thread", "inferred")
UNCONFIRMED = "unconfirmed"          # the one check state of a private individual's post, and of nothing else
CHECKS = ("unchecked", "confirmed", "contradicted", UNCONFIRMED)
VIA = ("feed", "api", "archive", "browser", "search", "relay")
EXTRACT_KEYS = ("net_utc", "net_precision", "prev_net_utc", "window_end_utc", "backup_utc", "reason", "reason_kind",
                "notices", "outcome")
HINT_KEYS = ("ll2", "ll2_seen", "gcat", "date", "time", "vehicle", "site", "payload", "tie")
FIELDS = ("id", "kind", "platform", "publisher", "author_kind", "grade", "url", "archive_url", "title", "title_kind",
          "claim", "extract", "posted_utc", "posted_precision", "time_basis", "captured_utc", "first_seen_utc",
          "published_utc", "retro", "lang", "launch_hint", "check", "run", "via", "watcher")
WATCHERS_FILE = "history/watchers.json"   # the register a record's `watcher` names
TITLE_MAX, REASON_MAX = 200, 120
# Links that carry an account's handle: never kept for a private member's post.
_HANDLE_LINK = re.compile(r"(?i)^https?://(?:(?:www\.|mobile\.)?(?:x|twitter)\.com/(?!i/)[^/]+/status/"
                          r"|bsky\.app/profile/|[^/]+/@[^/]+/|(?:www\.)?reddit\.com/u(?:ser)?/|(?:m\.)?weibo\.c(?:n|om)/u/)")
# A private individual's post: what its record may hold, the platforms it can come from and the publisher each gives.
SOCIAL_PUBLISHER = {"x": "X", "bluesky": "Bluesky", "mastodon": "Mastodon", "telegram": "Telegram", "weibo": "Weibo",
                    "wechat": "WeChat", "reddit": "Reddit", "youtube": "YouTube"}
UNCONFIRMED_FIELDS = frozenset((
    "id", "kind", "platform", "publisher", "author_kind", "grade", "title", "title_kind", "claim", "posted_utc",
    "posted_precision", "time_basis", "first_seen_utc", "published_utc", "retro", "launch_hint", "check", "run"))
EARLIER_RUN, FORM_SINCE = "social-2026-12-10", "2026-12-10"   # filed before this form: more fields, but no link or id
_LL2_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
_PLATFORM_ID = re.compile(r"\d{9,}|did:", re.I)   # a post or account number; never in a date, a time or a NOTAM
_HANDLE = re.compile(r"(?<![\w.])@\w|\bu/\w")
_LINK = re.compile(r"(?i)://|\bwww\.|\b(?:x|twitter|t|bsky|weibo|reddit|youtube|youtu|redd)\.(?:com|co|cn|app|social|be|it)\b")
_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
GRADES = {"A": "operator or agency release", "B": "news outlet", "C": "forum or social post"}
# Spaceflight News API `news_site` names that are a launch operator or a space agency (grade A). Compared lowercased.
OPERATORS = frozenset(s.lower() for s in (
    "NASA", "ESA", "JAXA", "ISRO", "Roscosmos", "CNSA", "SpaceX", "Blue Origin", "United Launch Alliance", "ULA",
    "Rocket Lab", "Arianespace", "Firefly Aerospace", "Northrop Grumman", "Relativity Space", "ABL Space Systems",
    "Virgin Galactic", "Virgin Orbit", "Boeing"))
FORUM_PUBLISHER = "NASASpaceflight forum (from NotamForChina's list)"
# The published log in parts (split()): data/reports.json and one file a year under data/reports/.
INDEX_PATH = "data/reports.json"
PART_PATH = "data/reports/{year}.json"
RECENT_YEARS = 3
UNDATED = "undated"
_YEAR = re.compile(r"^(?:19|20)\d\d(?:-|$)")
PARTS_ABOUT = ("This file holds the records of the years from `recent_since` on. Every record is also in its year's "
               "file, listed in `parts`: the launch's year where the record gives one, else the year of the record's "
               "own earliest time, else undated. Read every part for the whole log (`n_all` records).")


def grade(publisher: str | None, kind: str) -> str:
    if kind == "forum":
        return "C"
    return "A" if (publisher or "").strip().lower() in OPERATORS else "B"


def _id(prefix: str, key: str) -> str:
    return f"{prefix}:{hashlib.sha256(key.encode('utf-8')).hexdigest()[:16]}"


def from_news(news: dict, seen_at: str) -> list[dict]:
    """One report per article of a news lane read (launch/news.py parse())."""
    out = []
    for a in (news or {}).get("articles") or []:
        if not isinstance(a, dict) or not a.get("url") or not a.get("title"):
            continue
        pub = a.get("site") or None
        out.append({"id": _id("snapi", a["url"]), "kind": "news", "publisher": pub, "url": a["url"],
                    "title": a["title"], "first_seen_utc": seen_at, "published_utc": a.get("published_at"),
                    "grade": grade(pub, "news"), "retro": False,
                    "launch_hint": {"ll2": sorted(set(a.get("launches") or [])),
                                    "ll2_seen": {i: seen_at for i in sorted(set(a.get("launches") or []))}}})
    return out


def from_nsf(doc: dict | None) -> list[dict]:
    """One retro report per titled thread in history/nsf_links.json (launch/nsf.py build())."""
    out = []
    for t in (doc or {}).get("links") or []:
        if not isinstance(t, dict) or not t.get("topic") or not t.get("title"):
            continue
        out.append({"id": f"nsf:{t['topic']}", "kind": "forum", "publisher": FORUM_PUBLISHER, "url": t.get("url"),
                    "title": t["title"], "first_seen_utc": None, "published_utc": None, "grade": "C", "retro": True,
                    "launch_hint": {k: t.get(k) for k in ("date", "time", "vehicle")}})
    return out


def _earliest(a, b):
    xs = [x for x in (a, b) if x]
    return min(xs) if xs else None


def _tie_times(r: dict) -> dict:
    """Each Launch Library 2 id a report names, with the time Launch first saw the report carry it. A copy written
    before per-id times (or a record with no `ll2_seen`) gives None for its ids: the tie is on the report, but when
    it was first read there is not known to that precision."""
    hint = r.get("launch_hint") or {}
    seen = hint.get("ll2_seen") if isinstance(hint.get("ll2_seen"), dict) else {}
    return {i: seen.get(i) for i in hint.get("ll2") or []}


def _merge_ties(old: dict, new: dict) -> dict:
    """The union of two copies' ties, the earliest time per id. An id one copy lists with no time stays unknown: a
    later copy's time for it is only when it was read again, not when the tie began."""
    out = {}
    for i in sorted(set(old) | set(new)):
        times = [d[i] for d in (old, new) if i in d]
        out[i] = None if (None in times) else min(times)
    return out


def log(docs: list, fresh: list[dict], at: str) -> dict:
    """The union of earlier logs (the published copy, the release copy) and this run's reports, one per id. The
    earliest `first_seen_utc` stands; a report's Launch Library 2 ids are the union of every copy's; for the other
    fields the newer copy wins (copies taken oldest first by `generated_at`, then this run's). A copy's record that
    opens a private individual's post is left out: such a post is kept without its link and the platform's id."""
    out: dict[str, dict] = {}
    docs = sorted((d for d in docs if d), key=lambda d: str(d.get("generated_at") or ""))

    def add(r: dict) -> None:
        old = out.get(r["id"])
        if old:
            hint = {**(old.get("launch_hint") or {}), **(r.get("launch_hint") or {})}
            if "ll2" in hint:
                ties = _merge_ties(_tie_times(old), _tie_times(r))
                hint["ll2"] = sorted(ties)
                hint["ll2_seen"] = ties
            r = {**old, **r, "first_seen_utc": _earliest(old.get("first_seen_utc"), r.get("first_seen_utc")),
                 "launch_hint": hint}
            if not unconfirmed_form(r):
                # The first title and publication time stay; a changed one is kept beside them.
                r["first_title"] = old.get("first_title") or old.get("title")
                r["first_published_utc"] = old.get("first_published_utc") or old.get("published_utc")
        elif "ll2" in (r.get("launch_hint") or {}) and not isinstance((r["launch_hint"]).get("ll2_seen"), dict):
            r = {**r, "launch_hint": {**r["launch_hint"], "ll2_seen": _tie_times(r)}}
        out[r["id"]] = r

    for d in docs:
        for r in d.get("reports") or []:
            if isinstance(r, dict) and r.get("id") and not opens_private_post(r):
                add(r)
    for r in fresh:
        add(r)
    reports = sorted(out.values(), key=lambda r: (r.get("first_seen_utc") or "", r.get("published_utc") or "",
                                                  r["id"]))
    return {"program": "launch", "dataset": DATASET, "schema": SCHEMA, "about": ABOUT, "grades": GRADES,
            "generated_at": at,
            "n": len(reports), "by_grade": {g: sum(1 for r in reports if r.get("grade") == g) for g in GRADES},
            "reports": reports}


def year_of(r: dict) -> str:
    """The year whose part of the published log holds a record: the launch's year where the record gives one (its
    `launch_hint` date, else its GCAT tag), else the year of its own earliest time, else "undated"."""
    hint = r.get("launch_hint") if isinstance(r.get("launch_hint"), dict) else {}
    for v in (hint.get("date"), hint.get("gcat"), r.get("posted_utc"), r.get("published_utc"),
              r.get("first_seen_utc"), r.get("captured_utc")):
        if isinstance(v, str) and _YEAR.match(v):
            return v[:4]
    return UNDATED


def _head(at: str | None) -> dict:
    return {"program": "launch", "dataset": DATASET, "schema": SCHEMA, "about": ABOUT, "grades": GRADES,
            "generated_at": at}


def _counts(rows: list[dict]) -> dict:
    return {"n": len(rows), "by_grade": {g: sum(1 for r in rows if r.get("grade") == g) for g in GRADES}}


def split(doc: dict, recent_years: int = RECENT_YEARS) -> dict[str, dict]:
    """The published form of the whole log `doc`: {site path: document}. Cloudflare Pages takes at most 25 MiB a
    file, so every year's records go to data/reports/<year>.json (PART_PATH; records with no year to undated.json),
    and data/reports.json (INDEX_PATH, the log's address since it began) keeps its form and holds the records of the
    last `recent_years` years by the log's own date, with `parts` listing every year's file. A record is in its
    year's part even when data/reports.json holds it too. Every id of `doc` is in exactly one part."""
    at = doc.get("generated_at")
    rows = [r for r in doc.get("reports") or [] if isinstance(r, dict)]
    by_year: dict[str, list[dict]] = {}
    for r in rows:
        by_year.setdefault(year_of(r), []).append(r)
    since = str(int((at or "0000")[:4]) - recent_years + 1) if (at or "")[:4].isdigit() else "0000"
    parts = {PART_PATH.format(year=y): {**_head(at), "year": y, "index": INDEX_PATH, **_counts(rs), "reports": rs}
             for y, rs in sorted(by_year.items())}
    recent = [r for r in rows if year_of(r) != UNDATED and year_of(r) >= since]
    index = {**_head(at), **_counts(recent), "recent_since": since,
             "n_all": len(rows), "by_grade_all": _counts(rows)["by_grade"],
             "parts_about": PARTS_ABOUT,
             "parts": [{"path": p, "year": d["year"], "n": d["n"]} for p, d in parts.items()],
             "reports": recent}
    got = [r["id"] for d in parts.values() for r in d["reports"]]
    if sorted(got) != sorted(r["id"] for r in rows):
        raise ValueError("report log split: the parts do not hold each record exactly once")
    return {INDEX_PATH: index, **parts}


def part_paths(index: dict | None) -> list[str]:
    """The year files a published data/reports.json lists (none for a copy from before the split)."""
    return [p["path"] for p in (index or {}).get("parts") or [] if isinstance(p, dict) and p.get("path")]


def joined(index: dict, parts: list[dict]) -> dict:
    """The whole log from a published data/reports.json and the year files it lists: the records of every part and
    of the index, one per id, in the log's order."""
    seen: dict[str, dict] = {}
    for d in [*parts, index]:
        for r in (d or {}).get("reports") or []:
            if isinstance(r, dict) and r.get("id"):
                seen.setdefault(r["id"], r)
    rows = sorted(seen.values(), key=lambda r: (r.get("first_seen_utc") or "", r.get("published_utc") or "", r["id"]))
    return {**_head(index.get("generated_at")), **_counts(rows), "reports": rows}


def unconfirmed_form(r: dict) -> bool:
    """Whether a record is a private individual's post on a social platform, which is kept in the short form."""
    return (r.get("author_kind") == "member" and (r.get("kind") == "social" or r.get("platform") in SOCIAL_PUBLISHER)
            and not (r.get("run") == EARLIER_RUN and str(r.get("posted_utc") or "~") < FORM_SINCE))


def opens_private_post(r: dict) -> bool:
    """Whether a record of a private individual's social post holds what opens it: a link, or the platform's own id."""
    return (r.get("author_kind") == "member" and (r.get("kind") == "social" or r.get("platform") in SOCIAL_PUBLISHER)
            and bool(r.get("url") or r.get("archive_url") or _PLATFORM_ID.search(str(r.get("id") or ""))))


def _unconfirmed_problems(r: dict) -> list[str]:
    """What keeps a private individual's post out of the log: anything that opens the post or names its author."""
    out = []
    extra = sorted(k for k in set(r) - UNCONFIRMED_FIELDS if r[k] is not None)
    if extra:
        out.append(f"a private individual's post carries no {', '.join(extra)}")
    if not re.fullmatch(r"[a-z]+-\d{4}-\d{2}-\d{2}:\d{2}", str(r.get("id") or "")):
        out.append("the id of a private individual's post is the run's name and a number (name-YYYY-MM-DD:NN)")
    elif r.get("run") and str(r["id"]).rsplit(":", 1)[0] != r["run"]:
        out.append("the id of a private individual's post starts with its run's name")
    if r.get("publisher") != SOCIAL_PUBLISHER.get(r.get("platform")):
        out.append("the publisher of a private individual's post is the platform's name")
    if r.get("title_kind") != "ours":
        out.append("the title of a private individual's post is in Launch's words (title_kind ours)")
    hint = r.get("launch_hint") if isinstance(r.get("launch_hint"), dict) else {}
    text = json.dumps({**r, "launch_hint": {k: v for k, v in hint.items() if k != "ll2"}}, ensure_ascii=False)
    for rx, what in ((_LINK, "a link"), (_PLATFORM_ID, "an id from the platform"), (_HANDLE, "a handle")):
        if rx.search(text):
            out.append(f"a private individual's post carries {what}")
    if any(not _LL2_ID.fullmatch(str(i)) for i in hint.get("ll2") or []):
        out.append("launch_hint.ll2 is not a Launch Library 2 id")
    if r.get("time_basis") != "source" or r.get("posted_precision") == "second" \
            or not str(r.get("posted_utc") or "").endswith(":00Z"):
        out.append("a private individual's post is dated by its own time, to the minute and no finer")
    if r.get("check") != {"state": UNCONFIRMED}:
        out.append("a private individual's post is marked unconfirmed, and nothing else")
    return out


def _problems(r: dict) -> list[str]:
    """What is wrong with one `reports/2` record, as short lines. Empty means it may go in a record file."""
    out = []
    extra = sorted(set(r) - set(FIELDS))
    if extra:
        out.append(f"fields not in the schema: {', '.join(extra)}")
    for k in ("id", "kind", "platform", "publisher", "author_kind", "title", "title_kind", "claim", "time_basis"):
        if not r.get(k) or not isinstance(r[k], str):
            out.append(f"{k} is missing")
    for k, allowed in (("kind", KINDS), ("platform", PLATFORMS), ("author_kind", tuple(GRADE_OF)), ("claim", CLAIMS),
                       ("time_basis", TIME_BASES), ("title_kind", TITLE_KINDS), ("posted_precision", PRECISIONS),
                       ("via", VIA)):
        if r.get(k) is not None and r[k] not in allowed:
            out.append(f"{k} {r[k]!r} is not one of {', '.join(allowed)}")
    if r.get("author_kind") in GRADE_OF and r.get("grade") not in (None, GRADE_OF[r["author_kind"]]):
        out.append(f"grade {r.get('grade')!r} does not follow author_kind {r['author_kind']!r}")
    if len(str(r.get("title") or "")) > TITLE_MAX:
        out.append(f"title is over {TITLE_MAX} characters")
    for k in ("posted_utc", "captured_utc", "first_seen_utc", "published_utc"):
        if r.get(k) is not None and not _UTC.match(str(r[k])):
            out.append(f"{k} is not YYYY-MM-DDTHH:MM:SSZ")
    basis = r.get("time_basis")
    if basis in SCORED_BASES and not r.get("posted_utc"):
        out.append(f"time_basis {basis} needs posted_utc")
    if basis in ("capture", "none") and r.get("posted_utc"):
        out.append(f"time_basis {basis} carries no posted_utc")
    if basis == "capture" and not (r.get("captured_utc") or r.get("first_seen_utc")):
        out.append("time_basis capture needs captured_utc or first_seen_utc")
    for k in ("url", "archive_url"):
        if r.get(k) is not None and not re.match(r"^https?://[^\s]+$", str(r[k])):
            out.append(f"{k} is not an http(s) link")
    if r.get("author_kind") == "member" and r.get("url") and _HANDLE_LINK.match(r["url"]):
        out.append("url carries a private member's handle: use a handle-free form or leave it out")
    ex = r.get("extract")
    if ex is not None:
        if not isinstance(ex, dict) or set(ex) - set(EXTRACT_KEYS):
            out.append(f"extract holds only {', '.join(EXTRACT_KEYS)}")
        else:
            if ex.get("net_precision") is not None and ex["net_precision"] not in NET_PRECISIONS:
                out.append("extract.net_precision is not a known precision")
            if ex.get("reason_kind") is not None and ex["reason_kind"] not in REASON_KINDS:
                out.append("extract.reason_kind is not a known kind")
            if len(str(ex.get("reason") or "")) > REASON_MAX:
                out.append(f"extract.reason is over {REASON_MAX} characters")
            if ex.get("notices") is not None and not (isinstance(ex["notices"], list)
                                                      and all(isinstance(n, str) for n in ex["notices"])):
                out.append("extract.notices is a list of notice numbers")
    if r.get("watcher") is not None and not re.fullmatch(r"[a-z0-9-]{1,40}", str(r["watcher"])):
        out.append("watcher is a register key: lower-case letters, digits and hyphens")
    if r.get("watcher") is not None and r.get("author_kind") == "member":
        out.append("a private member is never a known watcher")
    hint = r.get("launch_hint")
    if not isinstance(hint, dict) or not hint or set(hint) - set(HINT_KEYS):
        out.append(f"launch_hint is an object holding some of {', '.join(HINT_KEYS)}")
    else:
        if "ll2" in hint and not (isinstance(hint["ll2"], list) and all(isinstance(i, str) for i in hint["ll2"])):
            out.append("launch_hint.ll2 is a list of Launch Library 2 ids")
        if hint.get("tie") is not None and hint["tie"] not in TIES:
            out.append("launch_hint.tie is not one of " + ", ".join(TIES))
    chk = r.get("check")
    if chk is not None and (not isinstance(chk, dict) or chk.get("state") not in CHECKS
                            or set(chk) - {"state", "by", "at"}):
        out.append("check is {state: unchecked|confirmed|contradicted, by, at}")
    if unconfirmed_form(r):
        out += _unconfirmed_problems(r)
    else:
        if opens_private_post(r):
            out.append("a private individual's post carries a link or an id from the platform")
        if isinstance(chk, dict) and chk.get("state") == UNCONFIRMED:
            out.append("check unconfirmed is only for a private individual's post")
    return out


def normalize(r: dict, run: str | None = None) -> dict:
    """A record as it is kept: the grade from the author kind, `published_utc` equal to `posted_utc`, `retro` from
    `first_seen_utc`, `check` unchecked unless given (unconfirmed for a private individual's post), the run's name, and
    the fields in schema order."""
    r = dict(r)
    if r.get("author_kind") in GRADE_OF:
        r["grade"] = GRADE_OF[r["author_kind"]]
    r.setdefault("posted_utc", None)
    r["published_utc"] = r["posted_utc"]
    r.setdefault("first_seen_utc", None)
    r["retro"] = not r["first_seen_utc"]
    if run and not r.get("run"):
        r["run"] = run
    r.setdefault("check", {"state": UNCONFIRMED if unconfirmed_form(r) else "unchecked"})
    return {k: r[k] for k in FIELDS if k in r}


def check_records(records: list) -> list[str]:
    """Every problem in a list of records, each line led by the record's id (or its place in the list)."""
    out, seen = [], set()
    for n, r in enumerate(records):
        if not isinstance(r, dict):
            out.append(f"#{n}: not an object")
            continue
        who = r.get("id") or f"#{n}"
        if r.get("id") in seen:
            out.append(f"{who}: id used twice")
        seen.add(r.get("id"))
        out += [f"{who}: {p}" for p in _problems(r)]
    return out


def add(old: dict | None, incoming: list[dict], name: str, at: str, source_note: str | None = None) -> dict:
    """The record file `name` after a research run's records are added: one record per id, the incoming copy winning,
    except that an earlier `first_seen_utc` stands. Raises ValueError listing every problem; nothing is written by
    the caller then."""
    fresh = [normalize(r, name) for r in incoming if isinstance(r, dict)]
    problems = check_records(incoming if len(fresh) != len(incoming) else fresh)
    if problems:
        raise ValueError("records refused:\n  " + "\n  ".join(problems))
    by_id = {r["id"]: r for r in (old or {}).get("reports") or [] if isinstance(r, dict) and r.get("id")}
    for r in fresh:
        prev = by_id.get(r["id"])
        if prev:
            r = {**r, "first_seen_utc": _earliest(prev.get("first_seen_utc"), r.get("first_seen_utc"))}
            r["retro"] = not r["first_seen_utc"]
        by_id[r["id"]] = r
    rows = sorted(by_id.values(), key=lambda r: (r.get("posted_utc") or r.get("captured_utc") or "", r["id"]))
    return {"schema": SCHEMA, "run": name, "generated_at": at,
            "source_note": source_note or (old or {}).get("source_note"), "n": len(rows), "reports": rows}


def from_files(folder: Path) -> tuple[list[dict], list[str]]:
    """(records, problems) of every record file in history/reports/. A record with a problem, and a file that does
    not parse, is left out and named, so one bad record never takes a run's reports with it."""
    records, problems = [], []
    for f in sorted(Path(folder).glob("*.json")) if Path(folder).is_dir() else []:
        try:
            rows = json.loads(f.read_text(encoding="utf-8")).get("reports") or []
        except (ValueError, AttributeError) as exc:
            problems.append(f"{f.name}: {type(exc).__name__}")
            continue
        for r in rows:
            bad = _problems(r) if isinstance(r, dict) else ["not an object"]
            if bad:
                problems.append(f"{f.name}: {(r.get('id') if isinstance(r, dict) else None) or '?'}: {bad[0]}")
            else:
                records.append(normalize(r, f.stem))
    return records, problems


def watcher_problems(records: list[dict], register: dict | None) -> list[str]:
    """Records whose `watcher` is not a row of the register, or whose publisher or account is not that row's: the
    publisher must be the row's name, and a Bluesky or X record must come from an account the row lists."""
    rows = (register or {}).get("watchers") or {}
    out = []
    for r in records:
        key = r.get("watcher") if isinstance(r, dict) else None
        if key is None:
            continue
        w = rows.get(key)
        if not isinstance(w, dict):
            out.append(f"{r.get('id')}: watcher {key!r} is not in {WATCHERS_FILE}")
            continue
        if r.get("publisher") != w.get("name"):
            out.append(f"{r.get('id')}: publisher is not the register's name for {key!r}")
        acct = (w.get("accounts") or {}).get(r.get("platform")) or {}
        rid = str(r.get("id") or "")
        if r.get("platform") == "bluesky" and not (acct.get("did") and rid.startswith(f"bsky:{acct['did']}/")):
            out.append(f"{r.get('id')}: not from the Bluesky account the register lists for {key!r}")
        if r.get("platform") == "x" and not acct.get("verified"):
            out.append(f"{r.get('id')}: the register lists no checked X account for {key!r}")
    return out
