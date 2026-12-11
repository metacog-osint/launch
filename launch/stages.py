"""Likely roles of a launch's closure areas (first stage, fairing or middle stage, upper stage), from the distances
at which the same vehicle's past launches from the same site had their areas.

A rocket drops its parts in the order they separate, and each falls farther out than the last: the first stage
(with any boosters) nearest, the fairing and any middle stage after it, an upper stage that does not reach orbit
farthest. So the distances a vehicle's areas recur at from one site, counted outward, say which part an area at that
distance most likely took. `zones()` takes the area points of past launches (`path.pts`, catalog.live_paths(): the
points a flown launch's path was read from), splits them by corridor (farthest-area bearings within FAMILY_DEG: one
vehicle may fly two corridors from a site, each with its own drop zones), groups each corridor's points by distance
(a gap of more than GAP_NM or GAP_FRAC of the distance starts a new group), and keeps a group as a recurring zone
when ZONE_SHARE of the corridor's launches (at least MIN_SEEN) had an area in it. `role()` names the zone an area falls in: the farthest of two or more, when it lies
UPPER_NM or more out, "upper stage" (a stage that falls short of orbit separates near orbital speed); the nearest,
when nearer than UPPER_NM, "first stage"; any other "fairing or middle stage". A corridor with one zone UPPER_NM or
more out gets no role (a first stage that flies far and an upper stage are not told apart). Fewer than MIN_LAUNCHES past launches on the
corridor, or an area in no recurring zone: no role.

NotamForChina labels a few of its charted areas by stage. Within each such launch, every area labelled first stage is
its nearest and every one labelled second or third stage its farthest. The fairing is never labelled there, so the
middle role is named for both. The check of role() against those labels is in docs/validation/stages.md. History,
not a forecast; a role never says an area is for a launch.
"""
from __future__ import annotations

from statistics import median

from . import history, notam

MIN_LAUNCHES = 3     # past launches of a vehicle from a site before its zones are read
ZONE_SHARE = 0.3     # a distance group seen in this share of those launches is a recurring zone
MIN_SEEN = 2         # ... and in at least this many
UPPER_NM = 700       # a farthest zone this far out is an upper stage's; nearer, it may be the fairing
FAMILY_DEG = 8       # a launch whose farthest area lies within this of a corridor's first launch is on it
GAP_NM = 30          # a gap of more than this (or GAP_FRAC of the distance) between area distances splits a zone
GAP_FRAC = 0.06
ROLES = ("first stage", "fairing or middle stage", "upper stage")


def _adiff(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def _gap(nm: float) -> float:
    return max(GAP_NM, GAP_FRAC * nm)


def _families(runs: list[list[tuple[float, float]]]) -> list[list[int]]:
    """Launch indexes grouped by corridor: each launch by the bearing of its farthest point, a corridor's launches
    within FAMILY_DEG of the bearing of its first (sorted by bearing)."""
    order = sorted(range(len(runs)), key=lambda i: max(runs[i])[1])
    fams: list[list[int]] = []
    for i in order:
        b = max(runs[i])[1]
        for f in fams:
            if _adiff(b, max(runs[f[0]])[1]) <= FAMILY_DEG:
                f.append(i)
                break
        else:
            fams.append([i])
    return fams


def zones(records: list[dict], key=lambda v: v) -> dict:
    """{(site, vehicle key): [{"launches": n, "bearing": deg, "zones": [{nm, lo, hi, seen}]}]}, one entry per
    corridor, from launched orbital records with area points on their path (`path.pts`, or `_pts` in the build)."""
    pts: dict[tuple, list] = {}
    pads: dict[tuple, list] = {}
    for r in records:
        p, pad = r.get("path") or {}, r.get("pad")
        if r.get("status") != "launched" or r.get("kind") != "Orbital" or not pad or not r.get("site"):
            continue
        ps = p.get("pts") or p.get("_pts")
        if not ps:
            continue
        k = (r["site"], key(r.get("vehicle")))
        pads.setdefault(k, pad)
        pts.setdefault(k, []).append([(notam.haversine_nm(pad[1], pad[0], y, x), history.bearing(pad[1], pad[0], y, x))
                                       for x, y in ps])
    out: dict = {}
    for k, allruns in pts.items():
        for fam in _families(allruns):
            runs = [allruns[i] for i in fam]
            if len(runs) < MIN_LAUNCHES:
                continue
            flat = sorted((d, i) for i, run in enumerate(runs) for d, _ in run)
            groups, cur = [], []
            for d, i in flat:
                if cur and d - cur[-1][0] > _gap(cur[-1][0]):
                    groups.append(cur)
                    cur = []
                cur.append((d, i))
            if cur:
                groups.append(cur)
            need = max(MIN_SEEN, ZONE_SHARE * len(runs))
            zs = [{"nm": round(median(d for d, _ in g)), "lo": round(g[0][0]), "hi": round(g[-1][0]),
                   "seen": len({i for _, i in g})} for g in groups if len({i for _, i in g}) >= need]
            if zs:
                out.setdefault(k, []).append({"launches": len(runs), "zones": zs,
                                              "bearing": round(median(max(r)[1] for r in runs), 1)})
    return out


def role(table: dict, site: str | None, vehicle: str | None, nm: float, bearing: float, key=lambda v: v) -> dict | None:
    """{role, zone, of, basis} for an area `nm` from the pad on `bearing` for a `vehicle` launch from `site`, or None."""
    fams = [f for f in table.get((site, key(vehicle))) or [] if _adiff(f["bearing"], bearing) <= FAMILY_DEG]
    if not site or not vehicle or not fams:
        return None
    z = min(fams, key=lambda f: _adiff(f["bearing"], bearing))
    zs = z["zones"]
    hit = [i for i, x in enumerate(zs) if x["lo"] - _gap(x["lo"]) <= nm <= x["hi"] + _gap(x["hi"])]
    if not hit:
        return None
    i = min(hit, key=lambda j: abs(zs[j]["nm"] - nm))
    if len(zs) >= 2 and i == len(zs) - 1 and zs[i]["nm"] >= UPPER_NM:
        name = ROLES[2]
    elif i == 0 and zs[0]["nm"] < UPPER_NM:
        name = ROLES[0]
    elif i == 0:
        return None     # one far zone alone: a first stage that flies far, or an upper stage; not told apart
    else:
        name = ROLES[1]
    dists = ", ".join(f"{x['nm']:,}" for x in zs)
    return {"role": name, "zone": i + 1, "of": len(zs),
            "basis": (f"zone {i + 1} of {len(zs)} counted outward: {z['launches']} {vehicle} launches from {site} on "
                      f"about {z['bearing']:g} degrees had areas at about {dists} NM ({zs[i]['seen']} at this one); "
                      "parts fall in the order they separate, the first stage nearest")}
