"""An estimated launch for a closure with no listed launch (launch-1.56): far areas under its ground track, then a
pad, a path, an inclination and the calls, where earlier launches used the closure's own areas.

Downrange areas (`downrange()`, at collect): a closure row of unlisted.closures() names its site where its areas fit
one launch from there. A state far downrange files its own notice for the debris of the same launch, often days ahead
and with the same daily hours (Australia's E4713/26 YMMM and New Zealand's B6170/26 NZZO, south of Tasmania, with
Russia's Q4578/26 and Q4579/26 ULLL east of Plesetsk, 22-27 Dec 2026; the Tundra launch of 2021 used the same area).
Such an area is near no site, so the row had left it out. One on the ascent line joins as an ascent area: within
live.PLACE_NM of the pad and live.TRACK_AZ_TOL of the bearing to the row's farthest area, beyond it, its windows
covering at least COVER of one of the row's (Russia's E1093/26 USTV, 904 NM out at 1.4 deg off, with the same dates and
hours; the notice's `ascent`; its windows count and the path goes through it). Any other joins the row where it lies under the ground track of an
orbit the row's areas give, within live.TRACK_NM of its edge, 10 to 110 minutes after liftoff, and where its own
windows cover at least COVER of one of the row's windows moved on by that pass time (live.TRACK_SLACK either side),
opening no more than EARLY_H before the row's first. On 22 Dec 2026 the cover rule kept India's A2461/26 VECF (a
4-hour area off Odisha, in a missile test range) out of the Plesetsk row, and the early rule kept HYDROPAC 3737/26
(space debris south of Tahiti, open since 21 Dec) out of a Jiuquan row of 23 Dec. The orbits are live.track_orbits() of the
bearing to the row's farthest area beyond NEAR_PAD_NM: the inclinations GCAT shows flown from the site whose launch
azimuth is within live.TRACK_AZ_TOL of that bearing, else the bearing's own reading and 1.5 and 3 degrees either
side. Areas already tied to a listed launch, marked not a launch, or in a row of their own stay where they are.

The estimate (`attach()`, at build): only for a row whose areas earlier launches used (repeats.attach_unlisted's
`repeats`): the precedent. With none, Launch has nothing to place the launch on and draws nothing.
- pad: the one most of those launches flew from (GCAT, within repeats.SITE_NM of each other), else the site's.
- inclination: the median of theirs, with their range; the path's heading comes from it.
- path: catalog.infer_path() through the row's areas from that pad, on that inclination, with the rules of a listed
  launch's live path: the pad's flown corridor (areas more than catalog.CORRIDOR_ASIDE_DEG off every bearing flown
  from it are set aside, launch-1.54), no turning back (ascent.route()), and the far point of earlier launches with
  the same near areas (catalog.analog_far()).
- azimuth: the path's first bearing from the pad.
- calls: the vehicle as repeats.attach_unlisted made it; the payload series by repeats.call_series() for that vehicle
  where the vehicle call is made, else none, and why.
- flown: a GCAT launch from within unlisted.LISTED_NM of the pad inside one of the row's windows. The row then says
  which, and the Live map stops drawing its path and card. (Launch Library 2's flown launches already take the
  closure off the rows at collect, unlisted.py.)

None of this says a launch is coming: a closure is also issued for tests and other activity, and some are cancelled.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta
from statistics import median

from . import catalog, cones, history, live, notam, nocall, noticename, repeats, unlisted

NEAR_PAD_NM = unlisted.NEAR_PAD_NM
INC_NOTE = "the median inclination of the earlier launches that used these areas (GCAT)"


def _dt(s) -> datetime | None:
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
    except (AttributeError, ValueError):
        return None


def _wins(a: dict, most_h: float | None = None) -> list[tuple[datetime, datetime]]:
    out = []
    for w in a.get("windows") or []:
        s, e = _dt((w or {}).get("start")), _dt((w or {}).get("end"))
        if s and e and e > s and (most_h is None or (e - s) <= timedelta(hours=most_h)):
            out.append((s, e))
    return sorted(out)


def _key(a: dict) -> str | None:
    return a.get("key") or a.get("id")


def row_windows(row: dict, areas: list[dict]) -> list[tuple[datetime, datetime]]:
    """The windows of a row's site notices, up to the length the row counts (unlisted.LONG_WINDOW_H for a long row)."""
    keys = {n["key"] for n in row.get("notices") or [] if not n.get("downrange")}
    most = unlisted.LONG_WINDOW_H if row.get("long") else unlisted.MAX_WINDOW_H
    return sorted({w for a in areas if _key(a) in keys for w in _wins(a, most)})


def track_pass(lat: float, lon: float, orbits: list[tuple[float, bool]], ring: list) -> list[dict]:
    """Every pass, by orbit, of a ground track from the pad within live.TRACK_NM of the area's edge in
    live.TRACK_MIN minutes after liftoff: [{inc, north, t_min, nm}], nearest pass of each orbit."""
    la, lo = notam.centroid(ring)
    radius = min(300.0, max((notam.haversine_nm(la, lo, p[1], p[0]) for p in ring), default=0.0))
    out = []
    for inc, north in orbits:
        best = None
        for t, tla, tlo in live.ground_track(lat, lon, inc, north, *live.TRACK_MIN):
            d = notam.haversine_nm(la, lo, tla, tlo)
            if d <= live.TRACK_NM + radius and (best is None or d < best["nm"]):
                best = {"inc": round(inc, 1), "north": north, "t_min": round(t, 1), "nm": round(max(0.0, d - radius))}
        if best:
            out.append(best)
    return out


COVER = 0.5         # share of a launch window, moved on by the pass time, that the far area's windows must cover
EARLY_H = 24        # a far area whose first window opens more than this before the row's first is another event's


def _cover(p: dict, launch: list[tuple[datetime, datetime]], area: list[tuple[datetime, datetime]]) -> float:
    """The largest share of one launch window, moved on by the pass time, that the area's windows cover (with
    live.TRACK_SLACK either side). A far area filed for the same launch carries the same daily hours, or hours that
    cover the pass from most of the window: an area open a few hours inside a 12-hour window is another activity."""
    t = timedelta(minutes=p["t_min"])
    before, after = timedelta(minutes=live.TRACK_SLACK[1]), timedelta(minutes=live.TRACK_SLACK[0])
    best = 0.0
    for ls, le in launch:
        s, e = ls + t, le + t
        got = sum(max(0.0, (min(e, ae + after) - max(s, as_ - before)).total_seconds()) for as_, ae in area)
        best = max(best, min(1.0, got / max(1.0, (e - s).total_seconds())))
    return best


def _timed(p: dict, launch: list[tuple[datetime, datetime]], area: list[tuple[datetime, datetime]]) -> bool:
    """The area's windows cover at least COVER of a launch window moved on by the pass time."""
    return bool(launch and area) and _cover(p, launch, area) >= COVER


def orbits_of(row: dict, areas: list[dict], flown: list[dict]) -> tuple[list[tuple[float, bool]], dict] | None:
    """The orbits the row's areas give (live.track_orbits of the bearing to its farthest site area beyond
    NEAR_PAD_NM), and that area as {key, azimuth, nm}; None where the row has no such area."""
    pad = row.get("pad")
    if not pad:
        return None
    keys = {n["key"] for n in row.get("notices") or [] if not n.get("downrange")}
    far = None
    for a in areas:
        if _key(a) not in keys or len(a.get("ring") or []) < 3:
            continue
        la, lo = notam.centroid(a["ring"])
        nm = notam.haversine_nm(pad[1], pad[0], la, lo)
        if nm > NEAR_PAD_NM and (far is None or nm > far["nm"]):
            far = {"key": _key(a), "azimuth": round(history.bearing(pad[1], pad[0], la, lo), 1), "nm": round(nm)}
    if not far:
        return None
    incs = live.flown_inclinations(flown, pad[1], pad[0])
    return live.track_orbits(pad[1], far["azimuth"], incs), far


def downrange(rows: list[dict], areas: list[dict], matches: list[dict] | None, flown: list[dict],
              now: datetime, named: dict | None = None) -> int:
    """Far areas under a row's ground track or on its ascent line join the row (module docstring), in place. A joined
    notice carries `downrange` {inc, north, t_min, nm, from} or `ascent` {ascent, off_deg, along_nm, from}; the row's
    `downrange` lists both, each with its key. An area joins one row,
    the one whose pass lies nearest it. One whose notice, or its twin, names a vehicle is that launch's and joins none
    (noticename.texts), nor does one beyond live.PLACE_NM whose words say it is no launch's debris area
    (noticename.not_downrange), nor one that names a listed launch (`named`: live.disposal_named()'s, by area index).
    Returns how many joined."""
    held = {n["key"] for r in rows for n in r.get("notices") or []}
    placed = {m.get("area") for m in matches or [] if m.get("level") != "time" or m.get("named")}
    plans = []
    for r in rows:
        if not r.get("site"):
            continue
        got = orbits_of(r, areas, flown)
        wins = row_windows(r, areas)
        if got and wins:
            plans.append((r, got[0], got[1], wins))
    if not plans:
        return 0
    best: dict[str, tuple] = {}
    said = noticename.texts(areas)
    for i, a in enumerate(areas):
        k = _key(a)
        if i in (named or {}) or set(noticename.vehicles(said[i][0])) - noticename.MAKERS:
            continue
        if not k or k in held or k in placed or a.get("off_live") or len(a.get("ring") or []) < 3:
            continue
        allw = _wins(a, unlisted.LONG_WINDOW_H)
        aw = [(s, e) for s, e in allw if e > now]
        if not aw:
            continue
        la, lo = notam.centroid(a["ring"])
        for r, orbits, far, wins in plans:
            if allw[0][0] < wins[0][0] - timedelta(hours=EARLY_H):
                continue   # open well before the row: another event's
            if notam.haversine_nm(r["pad"][1], r["pad"][0], la, lo) <= far["nm"]:
                continue   # nearer the pad than the row's own farthest area: not downrange of it
            d_nm = notam.haversine_nm(r["pad"][1], r["pad"][0], la, lo)
            off = abs((history.bearing(r["pad"][1], r["pad"][0], la, lo) - far["azimuth"] + 180) % 360 - 180)
            if d_nm <= live.PLACE_NM and off <= live.TRACK_AZ_TOL:
                p = {"ascent": True, "t_min": 0, "nm": round(d_nm), "off_deg": round(off, 1)}
                if _timed(p, wins, aw) and k not in best:
                    best[k] = (r, {**p, "nm": 0, "along_nm": round(d_nm), "from": far["key"]}, a)
                continue
            if d_nm > live.PLACE_NM and noticename.not_downrange(a, said[i][0]):
                continue   # its words say it is no launch's debris area
            for p in track_pass(r["pad"][1], r["pad"][0], orbits, a["ring"]):
                if _timed(p, wins, aw) and (k not in best or p["nm"] < best[k][1]["nm"]):
                    best[k] = (r, {**p, "from": far["key"]}, a)
    for k, (r, p, a) in best.items():
        # An area on the ascent line is one of the launch's own (`ascent`: its windows count, its path goes through it);
        # one under the ground track is its debris far downrange (`downrange`: neither).
        r["notices"].append({"key": k, "source": a.get("source"), ("ascent" if p.get("ascent") else "downrange"): p})
        r.setdefault("downrange", []).append({"key": k, **p})
    return len(best)


# ---------- the estimate (build) ----------

def _pts(d: dict) -> list | None:
    p = d.get("path") or {}
    return p.get("_pts") or p.get("pts")


def flown_bearings(records: list[dict]) -> list[dict]:
    """catalog.flown_bearings() on records whose path points were already kept as `pts` (after live_paths())."""
    return catalog.flown_bearings([{**d, "path": {**(d.get("path") or {}), "_pts": _pts(d)}} for d in records
                                   if d.get("status") == "launched" and _pts(d)])


def _pad_of(prec: list[dict], site_pad) -> tuple[list, str]:
    pads = [tuple(round(x, 3) for x in d["pad"]) for d in prec if d.get("pad")]
    if not pads:
        return site_pad, "the site's"
    top, n = Counter(pads).most_common(1)[0]
    return [top[0], top[1]], f"the pad {n} of the {len(prec)} earlier launches on these areas flew from"


def _cands(row: dict, areas: list[dict], pad) -> list[dict]:
    keys = {n["key"] for n in row.get("notices") or [] if not n.get("downrange")}
    out = []
    for a in areas:
        if _key(a) not in keys or len(a.get("ring") or []) < 3:
            continue
        la, lo = notam.centroid(a["ring"])
        out.append({"ring": a["ring"], "centroid": [round(lo, 4), round(la, 4)],
                    "azimuth": round(history.bearing(pad[1], pad[0], la, lo), 1),
                    "downrange_nm": round(notam.haversine_nm(pad[1], pad[0], la, lo), 1), "tie": "window",
                    "notice": _key(a), "onward_inc": None,
                    "windows": [[w["start"], w["end"]] for w in a.get("windows") or [] if w.get("start") and w.get("end")]})
    return out


def _payload(row: dict, prec: list[dict], cal: dict | None) -> dict:
    v = (row.get("call") or {}).get("vehicle") or {}
    if v.get("made"):
        return repeats.call_series(prec, v["value"], (cal or {}).get("payload_series"))
    names = [repeats.flew(d) for d in prec if repeats.flew(d)]
    if len(set(names)) > 1:
        return nocall.none(nocall.UNCLEAR, "no vehicle call, and earlier launches on these areas flew different "
                                           "series: " + repeats._mix(names))
    return nocall.none(nocall.UNKNOWN, "no vehicle call, and the payload call is calibrated on launches of a known "
                                       "vehicle" + (f" (earlier launches on these areas all flew {names[0]})" if names else ""))


def flown_in(row: dict, records: list[dict], areas: list[dict]) -> dict | None:
    """A GCAT launch from within unlisted.LISTED_NM of the row's pad inside one of its windows (an hour's lead, as
    unlisted.BEFORE_H), or None."""
    pad, wins = row.get("pad"), row_windows(row, areas)
    if not pad or not wins:
        return None
    for d in records:
        t = _dt(d.get("time"))
        if (d.get("status") == "launched" and t and d.get("pad") and "gcat" in (d.get("sources") or [])
                and notam.haversine_nm(pad[1], pad[0], d["pad"][1], d["pad"][0]) <= unlisted.LISTED_NM
                and any(s - timedelta(hours=unlisted.BEFORE_H) <= t <= e for s, e in wins)):
            return {"id": d["id"], "time": d["time"], "label": d.get("label"), "vehicle": d.get("vehicle")}
    return None


def attach(rows: list[dict], records: list[dict], areas: list[dict], bands_by_site: dict, cal: dict | None,
           world=None) -> int:
    """Each row with precedent (`repeats`) gains `estimate` {pad, pad_basis, actor, inclination, path, azimuth, through, over, precedent} and
    `call.payload_series`; a row a GCAT launch has flown in gains `flown`. Returns how many have a path."""
    by_id = {d["id"]: d for d in records}
    flown, donors = None, None
    cone_table = cones.load()
    n = 0
    for u in rows:
        f = flown_in(u, records, areas)
        if f:
            u["flown"] = f
        if not u.get("site") or not u.get("repeats") or not u.get("pad"):
            continue
        ids = list(dict.fromkeys(x["id"] for rp in u["repeats"] for x in rp["launches"]))
        prec = [by_id[i] for i in ids if i in by_id]
        if not prec:
            continue
        u.setdefault("call", {})["payload_series"] = _payload(u, prec, cal)
        pad, pad_basis = _pad_of(prec, u["pad"])
        incs = sorted(d["inc"] for d in prec if d.get("inc") is not None)
        inc = round(median(incs), 2) if incs else None
        actor = Counter(d["actor"] for d in prec if d.get("actor")).most_common(1)
        est = {"pad": pad, "pad_basis": pad_basis, "precedent": ids, **({"actor": actor[0][0]} if actor else {}),
               "inclination": ({"inc": inc, "lo": incs[0], "hi": incs[-1], "n": len(incs), "basis": INC_NOTE}
                               if inc is not None else None)}
        u["estimate"] = est
        flown = flown_bearings(records) if flown is None else flown
        cor = catalog.pad_corridor(pad, None, flown)
        cands, aside = [], 0
        for c in _cands(u, areas, pad):
            if c["downrange_nm"] >= catalog.MIN_AREA_NM and catalog.corridor_off(cor, c["azimuth"]) > catalog.CORRIDOR_ASIDE_DEG:
                aside += 1
                continue
            cands.append(c)
        used: list[dict] = []
        p = catalog.infer_path(pad, u["site"], bands_by_site.get(u["site"], []), areas=cands, inc=inc,
                               inc_note=INC_NOTE if inc is not None else None, used=used) if cands else None
        if not p:
            continue
        if aside:
            p["basis"] += (f"; set aside: {aside} {catalog.ASIDE['corridor']} ({catalog.corridor_words(cor)})")
        pts = p.get("_pts")
        if pts:
            if donors is None:
                donors = sorted((d for d in records if d.get("status") == "launched" and d.get("kind") == catalog.P.ORBITAL
                                 and d.get("pad") and d.get("time") and len(_pts(d) or []) >= 2), key=lambda d: d["time"])
                donors = [{**d, "path": {**d["path"], "_pts": _pts(d)}} for d in donors]
            p = catalog._analog_path(pad, p, used, catalog.analog_far(pad, pts, u["start"], donors))
            p["pts"] = [[round(x, 3), round(y, 3)] for x, y in pts]
        for k in [k for k in p if k.startswith("_")]:
            p.pop(k)
        first = p["via"][0] if p.get("via") else None
        est["azimuth"] = round(history.bearing(pad[1], pad[0], first[1], first[0]), 1) if first else p["az"]
        c = cones.cone("unlisted", cone_table)
        if c:
            p["cone"] = c
        est["path"] = p
        est["through"] = [c["notice"] for c in used]
        if world is not None:
            from . import overfly
            over = overfly.overflight(world, {"pad": pad, "path": p})
            if over is not None:
                est["over"] = over
        n += 1
    return n
