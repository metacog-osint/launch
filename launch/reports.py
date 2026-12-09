"""A log of public reports that name or point at a launch: news headlines and forum thread titles, each graded by
the kind of source it is, kept for good in data/reports.json.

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

Standard-library Python only.
"""
from __future__ import annotations

import hashlib

DATASET = "reports"
LOG_URL = "https://launch.theintelligence.company/data/reports.json"
ABOUT = ("Public reports that name or point at a launch, as Launch read them: news headlines (Spaceflight News API, "
         "links only) and NASASpaceflight forum thread titles (from NotamForChina's list). Graded by source type: "
         "A operator or agency release, B news outlet, C forum or social post. A report is not a confirmation and "
         "sets no match, vehicle or join. Forum titles are marked retro: they have no first-seen time.")
GRADES = {"A": "operator or agency release", "B": "news outlet", "C": "forum or social post"}
# Spaceflight News API `news_site` names that are a launch operator or a space agency (grade A). Compared lowercased.
OPERATORS = frozenset(s.lower() for s in (
    "NASA", "ESA", "JAXA", "ISRO", "Roscosmos", "CNSA", "SpaceX", "Blue Origin", "United Launch Alliance", "ULA",
    "Rocket Lab", "Arianespace", "Firefly Aerospace", "Northrop Grumman", "Relativity Space", "ABL Space Systems",
    "Virgin Galactic", "Virgin Orbit", "Boeing"))
FORUM_PUBLISHER = "NASASpaceflight forum (from NotamForChina's list)"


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
                    "launch_hint": {"ll2": sorted(set(a.get("launches") or []))}})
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


def log(docs: list, fresh: list[dict], at: str) -> dict:
    """The union of earlier logs (the published copy, the release copy) and this run's reports, one per id. The
    earliest `first_seen_utc` stands; a report's Launch Library 2 ids are the union of every copy's; for the other
    fields the newer copy wins (copies taken oldest first by `generated_at`, then this run's)."""
    out: dict[str, dict] = {}
    docs = sorted((d for d in docs if d), key=lambda d: str(d.get("generated_at") or ""))

    def add(r: dict) -> None:
        old = out.get(r["id"])
        if old:
            hint = {**(old.get("launch_hint") or {}), **(r.get("launch_hint") or {})}
            if "ll2" in hint:
                hint["ll2"] = sorted(set((old.get("launch_hint") or {}).get("ll2") or [])
                                     | set((r.get("launch_hint") or {}).get("ll2") or []))
            r = {**old, **r, "first_seen_utc": _earliest(old.get("first_seen_utc"), r.get("first_seen_utc")),
                 "launch_hint": hint}
        out[r["id"]] = r

    for d in docs:
        for r in d.get("reports") or []:
            if isinstance(r, dict) and r.get("id"):
                add(r)
    for r in fresh:
        add(r)
    reports = sorted(out.values(), key=lambda r: (r.get("first_seen_utc") or "", r.get("published_utc") or "",
                                                  r["id"]))
    return {"program": "launch", "dataset": DATASET, "about": ABOUT, "grades": GRADES, "generated_at": at,
            "n": len(reports), "by_grade": {g: sum(1 for r in reports if r.get("grade") == g) for g in GRADES},
            "reports": reports}
