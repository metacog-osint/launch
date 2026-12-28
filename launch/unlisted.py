"""Closure with no listing: a live closure near a launch site, with no listed launch from that site in its windows.

An area qualifies when it has a window of MAX_WINDOW_H or less ahead, inside the schedule's horizon, and
`timing.expect` finds a site with launch-timing history within its NEAR_NM. A notice is judged whole: if a listed launch
from within LISTED_NM of that site falls in any of its windows, the other windows are that launch's reserve days and
the notice is left out. The same holds for a launch that has flown (`flown`: Launch Library 2's flown launches, which
its upcoming read drops about a day after launch): a notice with a window in which a launch flew from within LISTED_NM
of the site is that launch's, and its later windows are reserve days. A separate notice for a reserve day is left out
too: when every window of it overlaps (RESERVE_OVERLAP) a window of a notice already placed on a listed launch at the
same site, such as a later day of a NAVAREA warning that lists the launch's reserve days. A listing dated only to a day or a month cannot be placed in a window, so it is named beside
the closure (`maybe_listed`) and the closure stays. Areas at one site opening within GROUP_H are one row.

Notices issued together (`together()`: one issuing state, issued within ISSUED_MIN of each other, every window of each
overlapping a window of the other) are one row too, an area no site lies near included: a state often files the areas
of one activity as separate notices in the same few minutes, some far from any site. A row names its site only where
every area fits a launch from it (`fits()`): the areas farther than NEAR_PAD_NM from its pad lie within SPAN_DEG of
bearing of one another. One launch's areas run downrange along its heading (NotamForChina's 239 launches from
Jiuquan, Xichang, Taiyuan and Wenchang with two or more such areas, 2012-2026: 43 degrees at most, 7.5 for 95 in 100;
measured 15 Dec 2026, tools/backtest_together.py). Each of those areas also lies within HEADING_DEG of a heading a
launch to orbit from the site has flown (`headings()`: the launch azimuths of the inclinations GCAT shows from within
LISTED_NM, one launch enough). One heading is not enough by itself: A6679/26 (ZLHW) lies on bearing 238 from Jiuquan,
where the nearest heading flown is 193. Left out one at a time, no launch of NotamForChina's 386 from the timed Chinese
sites had an area more than 12 degrees off (docs/validation/site-heading.md, tools/backtest_site_heading.py). A
missile's heading is not in GCAT, so a missile test on a heading no orbital launch flies reads unclear too. A sea
launch's position moves, so its site has no headings and only the spread is tested.
Where several named sites fit, the one nearest an area is named.
Where none fits, the row's `site` is None, `site_call` says why in nocall's words ("unclear"), `geometry` gives each
area's bearing and distance from each site its areas are near, and there is no `expect`: a site's timing says nothing
about a closure that is not shown to be that site's.

Long windows (launch-1.20): an area with no window of MAX_WINDOW_H or less ahead, but windows up to LONG_WINDOW_H, is
kept only where it fits a site's history in place (`long_fit`: the place rule live.match uses on long windows, live.
place_test with the pad's history and within live.PLACE_NM), at the nearest site within NEAR_NM. The sites for this are
`places()`: those with timing figures, and every other site with PLACE_MIN orbital launches since PLACE_SINCE in GCAT
(Plesetsk, whose closures run 9 to 16 h a day over several days, has no timing figures). Such an entry carries `long`
(the place basis) and no `expect`: its site's timing says nothing of a window this long. Back-test (NMS ledger, 19 Oct
to 15 Dec 2026, tools/backtest_long.py, docs/validation/long-windows.md): long notices that fit the site in place
flew 3 of 16 times, short ones near a site 28 of 89.

Missile test areas (launch-1.41): a closure labelled in an area of history/test_areas.json is on the Live tab's test
list, so it is left out here unless a launch to orbit explains it as well (`tests_only()`). At an `orbital_site` area it
stays. At an `any_heights` area (the Chinese ranges) it goes, and so does a notice issued together with it. Elsewhere it
goes where the area does not fit the nearest site in place (`long_fit`). A row that stays carries `test_area`. Measured
on every notice held, windows of 6 h or less near a launch site (docs/validation/test-areas.md).

This says a closure exists and the schedule shows no launch for it. It does not say a launch is coming: closures are
also issued for tests and other activity, and some are cancelled. With no schedule read there is no row at all,
because an empty schedule would make every closure look unlisted.

Schedule records (Ascent move step 1b, 25 Nov 2026): each row is also a record in the multi-source upcoming store
(`launch/schedule.py`), source `closure`, evidence "closure with no listing", id `upcoming:closure:<notice key>`. The
record keeps the key it was first made under while any of its notices stays in a row, so a regrouped row keeps its
record. When a source lists an exactly dated launch from within LISTED_NM of the site inside the record's window
(the same test that removes a closure from the rows), the two records are joined with `schedule.join()`: the one seen
first keeps its id. A closure record never counts as a listing here.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import nms, nocall, notam, payloads, schedule, timing

MAX_WINDOW_H = timing.MAX_WINDOW_H
LONG_WINDOW_H = timing.LONG_WINDOW_H   # a longer window is kept only where the area fits the site in place
PLACE_SINCE = "2016"   # places(): sites with PLACE_MIN orbital launches since this year (GCAT)
PLACE_MIN = 10
LISTED_NM = timing.LISTED_NM   # a listed launch this near the site counts as that site's
BEFORE_H = 1         # as the live match: a launch up to an hour before the window opens still counts
GROUP_H = 2
RESERVE_OVERLAP = 0.5   # share of an area's window that a placed notice's window must cover to call it a reserve day
HORIZON_DAYS = 14    # schedule.HORIZON_DAYS: past it, the schedule cannot show that nothing is listed
EXACT = ("second", "minute", "hour")
SOURCE = "closure"   # the schedule store's source name for these rows
EVIDENCE = "closure with no listing"
ISSUED_MIN = 30      # notices from one state issued this close together, windows overlapping, are one row
SPAN_DEG = 90        # one launch's areas past NEAR_PAD_NM lie within this much bearing of one another (43 at most, seen)
HEADING_DEG = 25     # ... and within this much of a heading flown from the site (12 at most, left out one at a time)
SEA_LAUNCH = "sea launch"   # a site name with this has no fixed pad, so no headings
NEAR_PAD_NM = payloads.NEAR_PAD_NM   # nearer the pad than this: a pad closure, at any bearing
PRECISION = "closure window"   # net is the window's opening, not a launch time


def _dt(s) -> datetime | None:
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
    except (AttributeError, ValueError):
        return None


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _windows(area: dict) -> list[tuple[datetime, datetime]]:
    out = []
    for w in area.get("windows") or []:
        s, e = _dt((w or {}).get("start")), _dt((w or {}).get("end"))
        if s and e and e > s:
            out.append((s, e))
    return sorted(out)


def _exact(rec: dict) -> bool:
    p = (rec.get("net_precision") or "").lower()
    return any(x in p for x in EXACT)


def _in_window(rec: dict, s: datetime, e: datetime) -> bool:
    a, b = _dt(rec.get("window_start")) or _dt(rec.get("net")), _dt(rec.get("window_end")) or _dt(rec.get("net"))
    return bool(a and b and a <= e and b >= s - timedelta(hours=BEFORE_H))


def _may_be(rec: dict, s: datetime) -> bool:
    """A listing dated only roughly: the same day (a day either side), or the same month for anything coarser."""
    net = _dt(rec.get("net"))
    if not net:
        return False
    if "day" in (rec.get("net_precision") or "").lower():
        return abs(net - s) <= timedelta(days=1, hours=12)
    return (net.year, net.month) == (s.year, s.month)


def _listing(rec: dict) -> bool:
    """A schedule record that a source other than this module lists in its latest read. A record joined to a listing
    that has since gone reads as a closure with no listing again. Public records carry `listed_by`; store records
    their per-source `listed`; a bare row (tests, older copies) counts as listed unless its evidence says otherwise."""
    if "listed_by" in rec:
        return any(s != SOURCE for s in rec["listed_by"] or [])
    if rec.get("by_source"):
        return any(s != SOURCE for s in schedule.listed_by(rec))
    return "listed" in (rec.get("evidence") or ["listed"])


def places(ledger_rows: list[dict], tim: dict) -> dict:
    """The sites a closure is read against: `tim` (launch/timing.py's, with timing figures), and every other site with
    PLACE_MIN or more orbital launches since PLACE_SINCE in GCAT (history/ledger.json rows), at the median of its
    launches' site positions, unless it lies within LISTED_NM of a site in `tim` (one range's pads). `tim` wins."""
    from statistics import median
    pos: dict[str, list] = {}
    for r in ledger_rows or []:
        s = r.get("site") or {}
        if (r.get("kind") == "orbital" and s.get("name") and s.get("lat") is not None and s.get("lon") is not None
                and (r.get("time") or "") >= PLACE_SINCE):
            pos.setdefault(s["name"], []).append((s["lon"], s["lat"]))
    out = {}
    for name, ps in sorted(pos.items()):
        if len(ps) < PLACE_MIN or name in (tim or {}):
            continue
        pad = [round(median(p[0] for p in ps), 3), round(median(p[1] for p in ps), 3)]
        if any(notam.haversine_nm(pad[1], pad[0], f["pad"][1], f["pad"][0]) <= LISTED_NM for f in (tim or {}).values()):
            continue
        out[name] = {"pad": pad, "launches": len(ps), "from": "gcat"}
    return {**out, **(tim or {})}


def place_fit(corridors: list[dict], flown: list[dict]):
    """long_fit for closures(): (ring, pad) -> the place basis when the area fits a launch from the pad by the place
    rule live.match uses on long windows (live.place_test with the pad's history, within live.PLACE_NM), else None."""
    from . import history, live

    def fit(ring: list, pad: list) -> str | None:
        if len(ring or []) < 3:
            return None
        la, lo = notam.centroid(ring)
        dist = notam.haversine_nm(pad[1], pad[0], la, lo)
        ok, why = live.place_test(live.corridor_of(corridors, pad[1], pad[0]),
                                  live.flown_inclinations(flown, pad[1], pad[0]), pad[1],
                                  history.bearing(pad[1], pad[0], la, lo), dist)
        return why if ok and live.NO_HISTORY not in why and dist <= live.PLACE_NM else None
    return fit


def headings(flown: list[dict], sites: dict) -> dict[str, list[float]]:
    """By site: the launch azimuths of every inclination GCAT shows flown from within LISTED_NM of its pad (`flown`:
    {lat, lon, inc}), both branches, one launch enough. A site with none, or whose launches are at sea, is left out."""
    from . import live
    out = {}
    for name, f in sites.items():
        if SEA_LAUNCH in name.lower():
            continue
        lat, lon = f["pad"][1], f["pad"][0]
        incs = live.flown_inclinations(flown, lat, lon, within_nm=LISTED_NM, min_n=1)
        az = sorted({a for i in incs for a in live.launch_azimuths(lat, i)})
        if az:
            out[name] = az
    return out


def heading_off(bearing: float, flown: list[float] | None) -> float:
    """Degrees from `bearing` to the nearest of a site's flown headings; 0 where it has none to test against."""
    return min((abs((bearing - a + 180) % 360 - 180) for a in flown or []), default=0.0)


def _nearest(ring: list, sites: dict) -> tuple[float, str] | None:
    """(distance NM, name) of the site whose pad lies nearest the area's centre, within timing.NEAR_NM, or None."""
    la, lo = notam.centroid(ring)
    best = None
    for name, f in sites.items():
        d = notam.haversine_nm(la, lo, f["pad"][1], f["pad"][0])
        if d <= timing.NEAR_NM and (best is None or d < best[0]):
            best = (d, name)
    return best


def _reserve_windows(areas: list[dict], placed: set, sites: dict) -> dict[str, list[tuple[datetime, datetime]]]:
    """By site: every window of the areas already placed on a listed launch (`placed`) that lie near that site. A
    notice placed on a launch often lists its reserve days as later windows (a NAVAREA warning: day one, then each
    following day), while the FAA issues a separate TFR for each reserve day."""
    out: dict[str, list] = {}
    for a in areas:
        if (a.get("key") or a.get("id")) not in placed:
            continue
        ws = [(s, e) for s, e in _windows(a) if e - s <= timedelta(hours=MAX_WINDOW_H)]
        x = timing.expect(a.get("ring") or [], _iso(ws[0][0]), _iso(ws[0][1]), sites) if ws else None
        if x:
            out.setdefault(x["site"], []).extend(ws)
    return out


def _reserve_day(short: list[tuple[datetime, datetime]], reserve: list[tuple[datetime, datetime]]) -> bool:
    """Every window of an area overlaps, for at least RESERVE_OVERLAP of its length, a window of a notice placed on a
    listed launch at the same site: the area is that launch's reserve day (27 Nov 2026: NG-25's NAVAREA IV warning
    listed 30 Nov and 1 Dec windows ending at the same minute as the Cape's separate TFRs for those days)."""
    def covered(s, e):
        return any((min(e, re) - max(s, rs)) >= (e - s) * RESERVE_OVERLAP for rs, re in reserve)
    return bool(short and reserve) and all(covered(s, e) for s, e in short)


def _overlap(xs: list[tuple[datetime, datetime]], ys: list[tuple[datetime, datetime]]) -> bool:
    return all(any(s < ye and ys_ < e for ys_, ye in ys) for s, e in xs)


def together(a: dict, b: dict) -> bool:
    """Two candidate areas (closures()'s entries: `issued`, `state`, `short` windows) issued together: one issuing state,
    issued within ISSUED_MIN of each other, and every window of each overlapping a window of the other."""
    ia, ib = _dt(a.get("issued")), _dt(b.get("issued"))
    if not (ia and ib and a.get("state") and a.get("state") == b.get("state")):
        return False
    if abs(ia - ib) > timedelta(minutes=ISSUED_MIN):
        return False
    return bool(a["short"] and b["short"]) and _overlap(a["short"], b["short"]) and _overlap(b["short"], a["short"])


def tests_only(a: dict, pad: list | None, long_fit=None) -> bool:
    """Is a closure in a missile test area the range's alone, with no launch to orbit to explain it? `pad`: the nearest
    launch site's, None when no site is near (then only the any_heights areas say so)."""
    t = a.get("test_area") or {}
    if not t or t.get("orbital_site"):
        return False
    if _any_heights(t):
        return True
    return bool(pad and long_fit) and not long_fit(a.get("ring") or [], pad)


def _any_heights(t: dict) -> bool:
    return any(x.get("id") == t.get("id") and x.get("any_heights") for x in nms.test_areas())


def span(bearings: list[float]) -> float:
    """The smallest arc of bearing, in degrees, that holds every one of `bearings`."""
    b = sorted(x % 360 for x in bearings)
    if len(b) < 2:
        return 0.0
    gaps = [y - x for x, y in zip(b, b[1:])] + [b[0] + 360 - b[-1]]
    return 360 - max(gaps)


def geometry(site: str, rings: list[tuple[str, list]], sites: dict) -> list[dict]:
    """Each area's bearing (degrees true, from the pad to the area's centre) and distance (NM) from `site`'s pad."""
    pad = sites[site]["pad"]
    out = []
    for key, ring in rings:
        la, lo = notam.centroid(ring)
        out.append({"from": site, "key": key, "bearing": round(notam._bearing(pad[1], pad[0], la, lo)) % 360,
                    "nm": round(notam.haversine_nm(pad[1], pad[0], la, lo))})
    return out


def fits(site: str, rings: list[tuple[str, list]], sites: dict, flown: dict[str, list[float]] | None = None) -> bool:
    """Every area fits one launch from `site`: those farther than NEAR_PAD_NM from its pad lie within SPAN_DEG of
    bearing of one another, and each within HEADING_DEG of a heading flown from it (`flown`: headings())."""
    bs = [g["bearing"] for g in geometry(site, rings, sites) if g["nm"] > NEAR_PAD_NM]
    return span(bs) <= SPAN_DEG and all(heading_off(b, (flown or {}).get(site)) <= HEADING_DEG for b in bs)


def _site_of(members: list[dict], sites: dict, flown: dict | None = None) -> tuple[str | None, list[dict]]:
    """(the site a row's areas all fit, else None; with None, each area's bearing and distance from each site named)."""
    rings = [(m["key"], m["ring"]) for m in members]
    named = sorted({m["site"] for m in members if m.get("site")} & set(sites))
    near = {s: min(g["nm"] for g in geometry(s, rings, sites)) for s in named}
    ok = sorted((near[s], s) for s in named if fits(s, rings, sites, flown))
    if ok:
        return ok[0][1], []
    return None, [g for s in named for g in geometry(s, rings, sites)]


def unclear_why(geo: list[dict], flown: dict[str, list[float]] | None = None) -> str:
    """The reason a row names no site, in geometry alone: for each site near an area, the bearings too far apart for one
    launch, else the bearing farthest off every heading flown from it."""
    apart, off = [], []
    for s in dict.fromkeys(g["from"] for g in geo):
        bs = [g["bearing"] for g in geo if g["from"] == s and g["nm"] > NEAR_PAD_NM]
        if span(bs) > SPAN_DEG:
            apart.append(f"from {s} they lie on bearings {round(span(bs))} degrees apart")
        elif bs:
            b = max(bs, key=lambda b: heading_off(b, (flown or {}).get(s)))
            off.append(f"bearing {b} from {s} is {round(heading_off(b, (flown or {}).get(s)))} degrees off the nearest "
                       "heading a launch to orbit has flown from there (GCAT)")
    parts = []
    if apart:
        parts.append("its areas do not all fit a launch from one site: " + "; ".join(apart)
                     + f" (one launch's areas lie within {SPAN_DEG} degrees)")
    return "; ".join(parts + off)


def closures(areas: list[dict], records: list[dict], sites: dict, now: datetime,
             schedule_ok: bool = True, matches: list[dict] | None = None,
             flown: list[dict] | None = None, long_fit=None, site_headings: dict | None = None) -> list[dict]:
    """`matches` are live.match's rows: an area that already coincides in time and place with a listed launch from
    any site (a downrange area, say, nearer another site), or whose text names a listed launch, is that launch's to
    explain, so it is left out. An area marked `off_live` (its text says it is not a launch) is left out too.
    `long_fit` (place_fit()): with it, an area whose windows ahead are all over MAX_WINDOW_H, up to LONG_WINDOW_H, is
    kept where it fits the nearest site in place; without it, such an area is left out as before. `site_headings`
    (headings()): with it, a row names a site only where its areas lie on headings flown from there."""
    if not schedule_ok or not sites:
        return []
    records = [r for r in records if _listing(r)]
    until = now + timedelta(days=HORIZON_DAYS)
    placed = {m.get("area") for m in matches or [] if m.get("level") != "time" or m.get("named")}
    reserve = _reserve_windows(areas, placed, sites)
    found, loose, tested = [], [], []   # tested: closures of the any_heights test areas, left out with their own
    for a in areas:
        if (a.get("detail") or {}).get("activity"):  # amateur rocketry, named in the TFR's text
            continue
        if a.get("off_live"):  # a NOTAM whose text says it is not a launch (nms.off_live): never a launch's closure
            continue
        if (a.get("key") or a.get("id")) in placed:
            continue
        ahead = [(s, e) for s, e in _windows(a) if e > now and s <= until]
        short = [(s, e) for s, e in ahead if e - s <= timedelta(hours=MAX_WINDOW_H)]
        long_basis, near_nm = None, None
        if short:
            x = timing.expect(a.get("ring") or [], _iso(short[0][0]), _iso(short[0][1]), sites)
            site = x["site"] if x else None
        else:
            # Long windows only: kept where the area fits the nearest site in place (the windows the row counts are
            # then those up to LONG_WINDOW_H; `short` keeps its name for together()).
            short = [(s, e) for s, e in ahead if e - s <= timedelta(hours=LONG_WINDOW_H)]
            near = _nearest(a.get("ring") or [], sites) if short and long_fit and len(a.get("ring") or []) >= 3 else None
            long_basis = long_fit(a["ring"], sites[near[1]]["pad"]) if near else None
            if not long_basis:
                continue
            x, site, near_nm = None, near[1], round(near[0])
        base = {"key": a.get("key") or a.get("id"), "source": a.get("source"), "start": short[0][0],
                "end": short[0][1], "more": len(short) - 1, "short": short, "ring": a.get("ring") or [],
                "issued": a.get("issued"), "state": a.get("state"), "test_area": a.get("test_area")}
        if tests_only(a, sites[site]["pad"] if site else None, long_fit):
            if _any_heights(a["test_area"]):
                tested.append(base)
            continue
        if not site:   # near no site: in a row only with a notice issued together with it
            if len(base["ring"]) >= 3:
                loose.append({**base, "site": None, "expect": None, "maybe": []})
            continue
        if _reserve_day(short, reserve.get(site) or []):
            continue
        pad = sites[site]["pad"]
        near = [r for r in records if r.get("lat") is not None and r.get("lon") is not None
                and notam.haversine_nm(r["lat"], r["lon"], pad[1], pad[0]) <= LISTED_NM]
        if any(_exact(r) and _in_window(r, s, e) for r in near for s, e in ahead):
            continue
        flew = [r for r in flown or [] if r.get("lat") is not None and r.get("lon") is not None
                and notam.haversine_nm(r["lat"], r["lon"], pad[1], pad[0]) <= LISTED_NM]
        if any(_exact(r) and _in_window(r, s, e) for r in flew for s, e in _windows(a)):
            continue
        maybe = sorted({r.get("name") or "" for r in near if not _exact(r) and _may_be(r, short[0][0])} - {""})
        found.append({**base, "site": site, "expect": x, "maybe": maybe, "long": long_basis,
                      "nm": x["nm"] if x else near_nm})
    if tested:
        found, loose = ([f for f in fs if not any(together(f, t) for t in tested)] for fs in (found, loose))
    # Groups: areas at one site opening within GROUP_H, as before; then groups joined by notices issued together.
    groups: list[list[dict]] = []
    for f in sorted(found, key=lambda f: (f["site"], f["start"], f["key"] or "")):
        g = groups[-1] if groups and groups[-1][0]["site"] == f["site"] else None
        if g is None or f["start"] - g[0]["start"] > timedelta(hours=GROUP_H):
            groups.append([f])
        else:
            g.append(f)
    for f in sorted(loose, key=lambda f: (f["start"], f["key"] or "")):
        groups.append([f])
    merged = True
    while merged:
        merged = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if any(together(a, b) for a in groups[i] for b in groups[j]):
                    groups[i].extend(groups.pop(j))
                    merged = True
                    break
            if merged:
                break
    rows: list[dict] = []
    for g in groups:
        if not any(m.get("site") for m in g):   # no area near a site: not a closure near a launch site
            continue
        g = sorted(g, key=lambda m: (m["start"], m["key"] or ""))
        site, geo = _site_of(g, sites, site_headings)
        first = next((m for m in g if m.get("site") == site), g[0]) if site else g[0]
        row = {"id": f"unlisted:{first['key']}", "evidence": "closure with no listing", "site": site,
               "start": _iso(min(m["start"] for m in g)), "end": _iso(max(m["end"] for m in g)),
               "more_windows": max(m["more"] for m in g), "notices": [],
               "expect": first["expect"] if site else None,
               "maybe_listed": sorted({x for m in g for x in m["maybe"]})}
        if site:
            row["pad"] = sites[site]["pad"]
            row["nm"] = first.get("nm")
            if first.get("long"):   # a window over MAX_WINDOW_H, kept because the area fits the site in place
                row["long"] = first["long"]
        ta = next((m["test_area"] for m in g if m.get("test_area")), None)
        if ta:
            row["test_area"] = ta
        if not site:
            row["site_call"] = nocall.none(nocall.UNCLEAR, unclear_why(geo, site_headings))
            row["geometry"] = geo
        for m in ([first] if site else []) + g:
            if m["key"] not in [n["key"] for n in row["notices"]]:
                row["notices"].append({"key": m["key"], "source": m["source"]})
        rows.append(row)
    return sorted(rows, key=lambda r: (r["start"], r["site"] or ""))


def settle(areas: list[dict], rows: list[dict]) -> int:
    """Drop an area's `expect` where its row names another site or none: the nearest site's timing then says nothing
    of when its closure opens for a launch. Returns how many were dropped."""
    site = {n["key"]: r.get("site") for r in rows for n in r.get("notices") or [] if n.get("key")}
    n = 0
    for a in areas:
        k = a.get("key") or a.get("id")
        if k in site and a.get("expect") and a["expect"].get("site") != site[k]:
            a["expect"] = None
            n += 1
    return n


# ---------- schedule records (Ascent move step 1b) ----------

def record_rows(rows: list[dict], sites: dict, store: dict) -> list[dict]:
    """Closure rows as the schedule store's source rows. A row whose notices a closure record already holds keeps that
    record's id; otherwise its first notice's key is the id."""
    held: dict[str, str] = {}
    for r in store.get("records") or []:
        ref = (r.get("refs") or {}).get(SOURCE)
        for k in ((r.get("by_source") or {}).get(SOURCE) or {}).get("notices") or []:
            if ref:
                held.setdefault(k, ref)
    out, used = [], set()
    for u in rows:
        keys = [n["key"] for n in u.get("notices") or [] if n.get("key")]
        if not keys:
            continue
        ref = next((held[k] for k in keys if k in held and held[k] not in used), None)
        if ref is None:
            ref = next((k for k in keys if k not in used), None)
        if ref is None:
            continue
        used.add(ref)
        site = u.get("site")
        pad = u.get("pad") or (sites.get(site) or {}).get("pad") or [None, None]
        name = f"Closure with no listed launch near {site}" if site else "Closure with no listed launch, site unclear"
        out.append({"id": ref, "name": name, "net": u["start"],
                    "net_precision": PRECISION, "window_start": u["start"], "window_end": u["end"],
                    "location": site, "lat": pad[1], "lon": pad[0], "notices": keys,
                    "maybe_listed": u.get("maybe_listed") or [], "expect_at": (u.get("expect") or {}).get("at"),
                    "geometry": u.get("geometry") or [], **({"long": u["long"]} if u.get("long") else {})})
    return out


def _candidates(store: dict, rec: dict) -> list[dict]:
    w = (rec.get("by_source") or {}).get(SOURCE, {}).get("fields") or {}
    s, e = _dt(w.get("window_start")), _dt(w.get("window_end"))
    if not (s and e) or w.get("lat") is None or w.get("lon") is None:
        return []
    out = []
    for r in store.get("records") or []:
        if r is rec or SOURCE in (r.get("refs") or {}) or not _listing(r):
            continue
        if not any(b.get("listed") for b in (r.get("by_source") or {}).values()):
            continue
        if r.get("lat") is None or r.get("lon") is None or not _exact(r) or not _in_window(r, s, e):
            continue
        if notam.haversine_nm(r["lat"], r["lon"], w["lat"], w["lon"]) <= LISTED_NM:
            out.append(r)
    return sorted(out, key=lambda r: (abs((_dt(r.get("net")) - s).total_seconds()), r["id"]))


def apply(store: dict, rows: list[dict], sites: dict, read_at: str) -> dict:
    """This run's closure rows into the schedule store, in place (call only when the rows were judged against a
    schedule read: an empty list then marks every closure record no longer listed). Then each closure-only record
    with a listed launch in its window is joined to it. Returns the ingest report plus `joined`."""
    src = record_rows(rows, sites, store)
    rep = schedule.ingest(store, SOURCE, src, read_at, evidence=EVIDENCE)
    by_ref = {r["id"]: r for r in src}
    for rec in store["records"]:
        ref = (rec.get("refs") or {}).get(SOURCE)
        bs = (rec.get("by_source") or {}).get(SOURCE)
        if ref in by_ref and bs is not None and bs.get("last_seen") == read_at:
            row = by_ref[ref]
            bs["notices"] = sorted(set(bs.get("notices") or []) | set(row["notices"]))
            bs["maybe_listed"] = row["maybe_listed"]
            bs["expect_at"] = row["expect_at"]
            if row.get("long"):
                bs["long"] = row["long"]
            else:
                bs.pop("long", None)
            if row["geometry"]:
                bs["geometry"] = row["geometry"]
            else:
                bs.pop("geometry", None)
    joined = []
    for rec in list(store["records"]):
        if set(rec.get("sources") or []) != {SOURCE} or rec not in store["records"]:
            continue
        cands = _candidates(store, rec)
        if cands:
            kept = schedule.join(store, rec["id"], cands[0]["id"], read_at, "listed launch in the closure window")
            joined.append({"kept": kept["id"], "closure": rec["id"], "listed": cands[0]["id"]})
    rep["joined"] = joined
    return rep
