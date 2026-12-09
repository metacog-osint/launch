"""Atom feed of closures with no listed launch (launch/unlisted.py), for feed readers: site/data/closures.xml.

One entry per closure record in the schedule store (launch/schedule.py, source `closure`) first seen within
FEED_DAYS of the build, newest first, at most FEED_ENTRIES. An entry keeps its id for good and is updated, not
replaced, when its state changes:
  open     the closure is in the list and no schedule lists a launch from the site in its windows;
  listed   a schedule has since listed a launch in the window (the record was joined to it, unlisted.apply);
           a joined record in the snapshot's view shows the listing's window and place, not the closure's;
  closed   the closure left the list when its window closed, never joined to a listing;
  gone     the closure left the list before its window closed (withdrawn or changed, grouped under another closure
           record at the site, or placed with a listed launch by a match or as a reserve day), and stays so after
           the window has passed.
`updated` moves only on such a change or when the window moves, so a run in which nothing changed writes the same
file. Every entry says what the page says: this is a closure, not a confirmed launch.

The store is read where `collect` left it (data/upcoming-store.json). Without it the feed is built from the
snapshot's live schedule records, which hold only the open and listed entries.

Times are UTC and say so: a feed is read outside the page, where the reader's time-zone setting does not reach.

Standard-library Python only.
"""
from __future__ import annotations

import html
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from pathlib import Path

from . import unlisted

SITE = "https://launch.theintelligence.company"
PATH = "data/closures.xml"
TAG = "tag:launch.theintelligence.company,2026:closure"
TITLE = "Launch: closures with no listed launch"
SUBTITLE = ("Closure areas of six hours or less near a launch site, when no schedule Launch reads lists a launch from "
            "that site in their windows. A closure, not a confirmed launch: closures are also issued for tests and "
            "other activity, and some are cancelled.")
FEED_DAYS = 30
FEED_ENTRIES = 40
EMPTY_UPDATED = "2026-12-09T00:00:00Z"   # a feed with no entry yet: the day the feed was first published
LISTING_SOURCES = {"ll2": "Launch Library 2", "rll": "RocketLaunch.Live"}
CAVEAT = ("This is a closure, not a confirmed launch: closures are also issued for tests and other activity, and "
          "some are cancelled.")


def _dt(s) -> datetime | None:
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
    except (AttributeError, ValueError):
        return None


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _utc(s) -> str:
    """'7 Dec 2026 07:22 UTC' from a stored UTC time; the text itself when it is not a time."""
    d = _dt(s)
    return f"{d.day} {d.strftime('%b %Y %H:%M')} UTC" if d else str(s or "not given")


def _row(rec: dict) -> dict | None:
    """One closure record, from the store (by_source.closure) or from the public view (closure), as the feed's row.
    None for a record with no closure behind it."""
    bs = (rec.get("by_source") or {}).get(unlisted.SOURCE)
    pub = rec.get("closure")
    ref = (rec.get("refs") or {}).get(unlisted.SOURCE)
    if not ref or not (bs or pub):
        return None
    if bs:
        w = bs.get("fields") or {}
        first, listed, gone_at = bs.get("first_seen"), bool(bs.get("listed")), bs.get("unlisted_at")
        notices = bs.get("notices") or [ref]
        moved = [c.get("at") for c in rec.get("changes") or []
                 if c.get("source") == unlisted.SOURCE and "window_start" in (c.get("fields") or {})]
    else:
        w = rec
        first, listed, gone_at = rec.get("first_seen"), bool(pub.get("listed")), None
        notices, moved = pub.get("notices") or [ref], []
    joined = [s for s in rec.get("sources") or [] if s != unlisted.SOURCE]
    if not _dt(first):
        return None
    return {"ref": ref, "first": first, "listed": listed, "gone_at": gone_at, "notices": notices,
            "moved": sorted(m for m in moved if m), "site": w.get("location") or "a launch site",
            "start": w.get("window_start"), "end": w.get("window_end"), "joined": joined,
            "launch": rec.get("name") if joined else None, "net": rec.get("net") if joined else None}


def _state(r: dict, now: datetime) -> str:
    if r["joined"]:
        return "listed"
    if r["listed"]:
        return "open"
    end, left = _dt(r["end"]), _dt(r["gone_at"]) or now
    return "closed" if end and end <= left else "gone"


def _entry(r: dict, now: datetime) -> dict:
    state, site = _state(r, now), r["site"]
    window = f"{_utc(r['start'])} to {_utc(r['end'])}"
    notices = ", ".join(r["notices"])
    lines = [f"A closure near {site} is notified for {window} (notice {notices}). When Launch first read it, on "
             f"{_utc(r['first'])}, no schedule it reads listed a launch from that site in the closure's windows."]
    if r["moved"]:
        lines.append(f"The window has moved since ({len(r['moved'])} "
                     f"{'time' if len(r['moved']) == 1 else 'times'}); the window above is the latest.")
    if state == "listed":
        who = " and ".join(LISTING_SOURCES.get(s, s) for s in r["joined"])
        lines.append(f"Since then: {who} listed a launch in this window: {r['launch'] or 'not named'}, scheduled "
                     f"for {_utc(r['net'])}. A scheduled time is the provider's or the press's.")
    elif state == "closed":
        lines.append("Since then: the window has closed, and no schedule Launch reads listed a launch in it.")
    elif state == "gone":
        lines.append("Since then: the closure has left this list before its window closed. The notice was withdrawn "
                     "or changed, was grouped with another closure at the site, or was placed with a listed launch.")
    lines.append(CAVEAT)
    updated = max([t for t in [r["first"], *r["moved"], r["gone_at"] if state != "open" else None] if _dt(t)],
                  key=_dt)
    label = {"open": "", "listed": " (since listed)", "closed": " (window closed)", "gone": " (no longer listed here)"}
    return {"id": f"{TAG}:{r['ref'].replace(' ', '-')}",
            "title": f"Closure with no listed launch near {site}, {_utc(r['start'])}{label[state]}",
            "published": _iso(_dt(r["first"])), "updated": _iso(_dt(updated)), "state": state, "lines": lines}


def entries(records: list[dict], generated_at: str) -> list[dict]:
    """The feed's entries, newest first, from store records or the snapshot's public schedule records."""
    now = _dt(generated_at) or datetime.now(timezone.utc)
    since = now - timedelta(days=FEED_DAYS)
    rows = [r for r in (_row(rec) for rec in records or []) if r and _dt(r["first"]) >= since]
    out = [_entry(r, now) for r in rows]
    out.sort(key=lambda e: (e["published"], e["id"]), reverse=True)
    return out[:FEED_ENTRIES]


def feed(records: list[dict], generated_at: str) -> str:
    """The Atom document (RFC 4287) for `records`, as text."""
    def x(v) -> str:
        return html.escape(str(v), quote=False)
    es = entries(records, generated_at)
    updated = max((e["updated"] for e in es), default=EMPTY_UPDATED)
    body = []
    for e in es:
        content = "".join(f"<p>{x(line)}</p>" for line in e["lines"])
        body.append(
            "  <entry>\n"
            f"    <id>{x(e['id'])}</id>\n"
            f"    <title>{x(e['title'])}</title>\n"
            f'    <link rel="alternate" type="text/html" href="{SITE}/#live"/>\n'
            f"    <published>{e['published']}</published>\n    <updated>{e['updated']}</updated>\n"
            f'    <category term="{e["state"]}"/>\n'
            f"    <summary>{x(' '.join(e['lines']))}</summary>\n"
            f'    <content type="html">{x(content)}</content>\n'
            "  </entry>\n")
    return ('<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">\n'
            f"  <id>{TAG}</id>\n  <title>{x(TITLE)}</title>\n  <subtitle>{x(SUBTITLE)}</subtitle>\n"
            f'  <link rel="self" type="application/atom+xml" href="{SITE}/{PATH}"/>\n'
            f'  <link rel="alternate" type="text/html" href="{SITE}/#live"/>\n'
            f"  <updated>{updated}</updated>\n  <author><name>Launch, The Intelligence Company</name></author>\n"
            + "".join(body) + "</feed>\n")


NS = "{http://www.w3.org/2005/Atom}"


def problems(path: Path) -> list[str]:
    """What a feed reader would trip on in the built file: missing, not well-formed, or an element RFC 4287 requires
    absent (feed: id, title, updated, an author; entry: id, title, updated), a repeated entry id."""
    name = f"site/{PATH}"
    if not path.exists():
        return [f"{name} is missing: run build first"]
    try:
        root = ET.fromstring(path.read_text(encoding="utf-8"))
    except ET.ParseError as exc:
        return [f"{name}: not well-formed XML: {exc}"]
    if root.tag != NS + "feed":
        return [f"{name}: the root element is not an Atom feed"]
    errs = [f"{name}: the feed has no {k}" for k in ("id", "title", "updated") if not (root.findtext(NS + k) or "").strip()]
    if root.find(f"{NS}author/{NS}name") is None:
        errs.append(f"{name}: the feed has no author")
    seen: set[str] = set()
    for i, e in enumerate(root.findall(NS + "entry"), 1):
        eid = (e.findtext(NS + "id") or "").strip()
        errs += [f"{name}: entry {i} has no {k}" for k in ("id", "title", "updated")
                 if not (e.findtext(NS + k) or "").strip()]
        for k in ("published", "updated"):
            if e.findtext(NS + k) and not _dt(e.findtext(NS + k)):
                errs.append(f"{name}: entry {i} has a {k} that is not a time")
        if eid in seen:
            errs.append(f"{name}: entry id {eid} is repeated")
        seen.add(eid)
    return errs
