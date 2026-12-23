"""Watch a launch site: one Atom feed per site of the new closures that touch it (site/data/watch/<slug>.xml), and an
index of the feeds (data/watch/index.json), so a reader can follow one site in a feed reader. The page has no server
and no accounts: every feed is built with the site, and a custom area is watched in the browser
(site_src/watch.js), from the same published notices.

A closure touches a site when one of its areas comes within WATCH_NM of the site's point (the site's point in
History's site list), or holds it. The closures are:
  - every FAA NMS-API notice Launch keeps (data/nms-closures.json, nms.py) with an area, first seen by Launch within
    FEED_DAYS of the build, ended and cancelled ones included (an entry says so); a notice Launch hides from the Live
    map as not a launch (`off_live`) is listed too, with its reason, since a watcher of a site wants every closure on it;
  - Cordon's NGA navigational warnings in the live snapshot (snapshot areas, source cordon-navwarn), dated by the
    warning's broadcast; a warning drawn as several areas is one entry.
One entry per notice version, newest first, at most FEED_ENTRIES. An entry's id never changes; `updated` moves only
when the notice is cancelled, so a run in which nothing changed writes the same file.

Distance: the shortest great-circle distance from the site to the area's outline, each edge measured on a flat
projection centred on the site (close enough within a few hundred nautical miles, where it matters).

A closure near a site is not a launch from it: closures are also issued for tests, missile firings and other
activity, and some are cancelled. Times are UTC and say so. Standard-library Python only.
"""
from __future__ import annotations

import html
import json
import math
import re
import unicodedata
from datetime import datetime, timedelta, timezone

from . import nms

SITE = "https://launch.theintelligence.company"
DIR = "data/watch"
INDEX = f"{DIR}/index.json"
TAG = "tag:launch.theintelligence.company,2026:watch"
WATCH_NM = 100
FEED_DAYS = 30
FEED_ENTRIES = 50
EMPTY_UPDATED = "2026-12-23T00:00:00Z"   # a feed with no entry yet: the day the watch feeds were first published
NM_KM = 1.852
EARTH_NM = 6371.0088 / NM_KM
CAVEAT = ("A closure near a site is not a launch from it: closures are also issued for tests, missile firings and "
          "other activity, and some are cancelled.")
NGA_NOTE = "NGA navigational warning, read through Cordon (US Government work)."


def _dt(s) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")) if s else None
    except ValueError:
        return None


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _utc(s) -> str:
    d = _dt(s)
    return f"{d.day} {d.strftime('%b %Y %H:%M')} UTC" if d else "not given"


def slug(name: str) -> str:
    """A file name for a site: 'Alcântara' -> 'alcantara', 'Cape Canaveral SFS' -> 'cape-canaveral-sfs'."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "site"


def _hav_nm(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_NM * math.asin(min(1.0, math.sqrt(a)))


def _xy(lat0, lon0, lon, lat):
    """[lon, lat] on a flat projection centred on (lat0, lon0), in nautical miles."""
    dl = (lon - lon0 + 540) % 360 - 180
    return dl * 60 * math.cos(math.radians(lat0)), (lat - lat0) * 60


def _inside(x, y, pts) -> bool:
    c = False
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def ring_nm(lat: float, lon: float, ring: list) -> float | None:
    """Nautical miles from (lat, lon) to the area `ring` ([[lon, lat], ...]): 0 inside it. None for no area."""
    pts = [(float(p[0]), float(p[1])) for p in ring or [] if p and len(p) >= 2]
    if len(pts) < 3:
        return None
    if min(_hav_nm(lat, lon, la, lo) for lo, la in pts) > 3 * WATCH_NM + 600:
        return min(_hav_nm(lat, lon, la, lo) for lo, la in pts)   # far off: the nearest corner is enough
    xy = [_xy(lat, lon, lo, la) for lo, la in pts]
    if _inside(0.0, 0.0, xy):
        return 0.0
    best = math.inf
    for (x1, y1), (x2, y2) in zip(xy, xy[1:] + xy[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, -(x1 * dx + y1 * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(x1 + t * dx, y1 + t * dy))
    return best


def closures(nms_doc: dict | None, snap: dict | None) -> list[dict]:
    """Every closure the feeds draw on, as {key, label, rings, first, start, end, ...}."""
    out = []
    for n in (nms_doc or {}).get("notices") or []:
        if not n.get("rings") or not _dt(n.get("first_seen")):
            continue
        out.append({"key": n.get("ledger_key") or n.get("id"), "kind": "nms", "label": f"NOTAM {n.get('number')}",
                    "fir": n.get("fir"), "rings": n["rings"], "first": n["first_seen"], "start": n.get("start"),
                    "end": n.get("end"), "lower": n.get("lower"), "upper": n.get("upper"),
                    "state": n.get("issuing_state"), "off_live": n.get("off_live"),
                    "cancelled": n.get("cancel_issued") if n.get("cancelled_by") else None,
                    "cancelled_by": n.get("cancelled_by"), "text": n.get("text") or ""})
    for a in (snap or {}).get("areas") or []:
        if not str(a.get("source") or "").startswith("cordon") or not a.get("ring"):
            continue
        b = (a.get("broadcasts") or [{}])[0]
        if not _dt(b.get("issued")):
            continue
        key = a.get("cordon_id") or a.get("key")
        same = next((c for c in out if c["kind"] == "nga" and c["key"] == key), None)
        if same:   # one warning drawn as several areas: one entry, every area
            same["rings"].append(a["ring"])
            continue
        out.append({"key": key, "kind": "nga", "label": b.get("id") or a.get("key"),
                    "rings": [a["ring"]], "first": b["issued"], "start": None, "end": a.get("expires"),
                    "hazard": a.get("hazard"), "regions": a.get("regions") or [], "url": b.get("url")})
    for c in out:
        c["boxes"] = [(min(float(q[1]) for q in r), max(float(q[1]) for q in r)) for r in c["rings"]]
    return out


def _near_lat(lat: float, box) -> bool:
    """Cheap first test: the site's latitude within WATCH_NM of the area's latitude span."""
    pad = WATCH_NM / 60 + 0.1
    return box[0] - pad <= lat <= box[1] + pad


def _entry(site: dict, c: dict, nm: float) -> dict:
    where = "over the site" if nm < 0.5 else f"{round(nm)} NM from the site at its nearest"
    if c["kind"] == "nms":
        lines = [f"{c['label']} ({c.get('fir') or 'FIR not given'}), first read by Launch on {_utc(c['first'])}: "
                 f"a closure area {where}, {_utc(c['start'])} to {_utc(c['end'])}, "
                 f"{c.get('lower') or '?'} to {c.get('upper') or '?'}."]
        if c.get("off_live"):
            lines.append(f"Launch does not show it as a launch closure on its Live map: {c['off_live']}.")
        if c.get("cancelled"):
            lines.append(f"Cancelled by {c['cancelled_by']} on {_utc(c['cancelled'])}.")
        if c.get("text"):
            lines.append("Notice text: " + " ".join(c["text"].split())[:600])
        lines.append(nms.SOURCE_NOTE)
    else:
        lines = [f"{c['label']}, broadcast {_utc(c['first'])}: a {c.get('hazard') or 'hazard'} area {where}"
                 + (f", in force until {_utc(c['end'])}" if c.get("end") else "") + ".", NGA_NOTE]
    lines.append(CAVEAT)
    upd = max([d for d in (_dt(c["first"]), _dt(c.get("cancelled"))) if d])
    return {"id": f"{TAG}:{slug(site['name'])}:{re.sub(r'[^A-Za-z0-9/._:-]+', '-', str(c['key']))}",
            "title": f"{c['label']} near {site['name']}, {where}" + (" (cancelled)" if c.get("cancelled") else ""),
            "published": _iso(_dt(c["first"])), "updated": _iso(upd), "kind": c["kind"], "lines": lines,
            "link": c.get("url") if c["kind"] == "nga" else f"{SITE}/#live", "nm": round(nm)}


def entries(site: dict, rows: list[dict], generated_at: str) -> list[dict]:
    """The entries of one site's feed, newest first."""
    since = (_dt(generated_at) or datetime.now(timezone.utc)) - timedelta(days=FEED_DAYS)
    out = []
    for c in rows:
        if _dt(c["first"]) < since:
            continue
        d = [x for x in (ring_nm(site["lat"], site["lon"], r) for r, box in zip(c["rings"], c["boxes"])
                         if _near_lat(site["lat"], box)) if x is not None]
        if d and min(d) <= WATCH_NM:
            out.append(_entry(site, c, min(d)))
    out.sort(key=lambda e: (e["published"], e["id"]), reverse=True)
    return out[:FEED_ENTRIES]


def feed(site: dict, es: list[dict]) -> str:
    def x(v) -> str:
        return html.escape(str(v), quote=False)
    s = slug(site["name"])
    updated = max((e["updated"] for e in es), default=EMPTY_UPDATED)
    sub = f"Closure areas within {WATCH_NM} NM of {site['name']}, as Launch reads them. {CAVEAT}"
    body = "".join(
        "  <entry>\n"
        f"    <id>{x(e['id'])}</id>\n    <title>{x(e['title'])}</title>\n"
        f'    <link rel="alternate" type="text/html" href="{html.escape(e["link"])}"/>\n'
        f"    <published>{e['published']}</published>\n    <updated>{e['updated']}</updated>\n"
        f'    <category term="{e["kind"]}"/>\n'
        f"    <summary>{x(' '.join(e['lines']))}</summary>\n"
        f'    <content type="html">{x("".join(f"<p>{x(t)}</p>" for t in e["lines"]))}</content>\n'
        "  </entry>\n" for e in es)
    return ('<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">\n'
            f"  <id>{TAG}:{s}</id>\n  <title>{x('Launch: closures near ' + site['name'])}</title>\n"
            f"  <subtitle>{x(sub)}</subtitle>\n"
            f'  <link rel="self" type="application/atom+xml" href="{SITE}/{DIR}/{s}.xml"/>\n'
            f'  <link rel="alternate" type="text/html" href="{SITE}/#live"/>\n'
            f"  <updated>{updated}</updated>\n  <author><name>Launch, The Intelligence Company</name></author>\n"
            + body + "</feed>\n")


def files(sites: list[dict], nms_doc: dict | None, snap: dict | None, generated_at: str) -> dict[str, str]:
    """Every site's feed and the index, as {path: text}."""
    rows = closures(nms_doc, snap)
    out, idx, seen = {}, [], set()
    for site in sorted(sites or [], key=lambda s: s.get("name") or ""):
        if not site.get("name") or site.get("lat") is None or site.get("lon") is None:
            continue
        s = slug(site["name"])
        if s in seen:
            continue
        seen.add(s)
        es = entries(site, rows, generated_at)
        out[f"{DIR}/{s}.xml"] = feed(site, es)
        idx.append({"name": site["name"], "slug": s, "lat": site["lat"], "lon": site["lon"],
                    "country": site.get("country"), "feed": f"{DIR}/{s}.xml", "n": len(es),
                    "latest": es[0]["published"] if es else None})
    out[INDEX] = json.dumps({"generated_at": generated_at, "watch_nm": WATCH_NM, "feed_days": FEED_DAYS,
                             "about": __doc__.split("\n\n")[0].replace("\n", " "), "caveat": CAVEAT, "sites": idx},
                            ensure_ascii=False, separators=(",", ":"))
    return out


def problems(site_dir) -> list[str]:
    """The built feeds as a reader would meet them: the index present, every feed it names present and valid Atom
    (atom.problems' checks)."""
    from pathlib import Path
    from . import atom
    root = Path(site_dir)
    ip = root / INDEX
    if not ip.exists():
        return [f"site/{INDEX} is missing: run build first"]
    try:
        idx = json.loads(ip.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [f"site/{INDEX}: not JSON: {exc}"]
    errs = []
    for r in idx.get("sites") or []:
        errs += [e.replace(f"site/{atom.PATH}", f"site/{r['feed']}") for e in atom.problems(root / r["feed"])]
    return errs
