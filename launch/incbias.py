"""The inclination a live launch's closure areas imply, calibrated on the site's own history.

history.inclination() reads an inclination from the bearing between the pad and an area's centre (cos i =
cos(lat) sin(az)): no Earth rotation, no dog-leg, no curve of the track. Against GCAT that runs off by a few degrees,
and by a different amount at each site and on each bearing: the bearing to Xichang's areas for its 35-degree
LM-2C and LM-2D launches reads about 31.5, Jiuquan's sun-synchronous launches about 3 high, Taiyuan's about right.
A fit of the rotating-earth ground track (live.ground_track) through the areas did no better overall (measured on
24 Nov 2026 over 450 low-orbit launches in the History list with areas and a GCAT inclination: median error -0.5,
mean absolute 4.7 degrees, against +1.7 and 4.6 for the bearing; better at Jiuquan, worse at Taiyuan, Mahia and
Vandenberg, no help at Xichang): real ascents do not fly a circular orbit from liftoff.

So the bearing's reading is corrected by its own error on past launches: of the launches from the same site
(within SITE_NM) whose farthest closure area lay within AZ_WIN of this bearing, the K nearest in bearing, MIN_N or
more of them, give the median of (reading - GCAT inclination), and that is taken off. Measured leave-one-out on the
519 samples: median error +1.9 -> 0.0, mean absolute 3.5 -> 1.8 degrees, 449 corrected (all within 5 degrees, not
the nearest 5: 2.2). Fewer than MIN_N: the bearing's reading stands, and the basis says so.

The samples (`samples()`, from the built History list) are low-orbit launches only (LEO, sun-synchronous or polar,
space station): a GTO or deep-space payload's inclination is its final orbit's, not the launch's. The bearing is
the published path's own (catalog.infer_path): to its farthest closure area, or to the last point of a dog-leg
drawn through its areas; a path set by the inclination itself is not a sample. History, not a forecast; an area
is never said to be for a launch.

Like with like (launch-1.12, 10 Dec 2026). Those samples are read from farthest areas, and a near area read against
them runs far looser (leave-one-out over 875 area points of 511 launches: mean absolute error 1.97 degrees at the
farthest area, 3.54 at nearer ones, 4.83 under 300 NM). An area nearer than LIKE_NM is now corrected on past launches'
area points at a like distance (`area_samples()`: every area point a path was read from, `path.pts`, within LIKE_RATIO
of its distance), else as before: nearer areas 3.54 -> 3.15, under 300 NM 4.83 -> 4.07, farthest 1.97 -> 1.93. Areas
from LIKE_NM out keep the farthest samples (like with like read worse there).

One reading per launch (`combine()`): the area readings on the launch's path, weighted by distance squared (the
leverage a far area has on the bearing) over each reading's own variance: the spread of the past errors that
corrected it and the area's width as seen from the pad, turned into degrees of inclination. Only corrected readings
count. Leave-one-out on the 441 launches with one: mean absolute error 0.97 degrees against 1.06 for the farthest
area read as before; with the farthest area point left out, as before the far notice arrives, 1.21 against 1.71 on
253. The range is the reading plus or minus RANGE_Z times the tightest area's spread: GCAT's inclination fell inside
it for 85% of those launches (88% with the farthest point left out); median width 2.4 degrees.
"""
from __future__ import annotations

from statistics import median

from . import history, notam

AZ_WIN = 5.0         # degrees either side of the live bearing that a past launch's bearing may lie
K = 5                # the past launches nearest in bearing that set the correction
MIN_N = 3            # past launches on that bearing before the reading is corrected
SITE_NM = 30         # a past launch's pad this near the live pad counts as the same site
LIKE_NM = 600        # an area nearer than this is corrected on past area points at a like distance
LIKE_RATIO = 0.75    # ... from LIKE_RATIO to 1 / LIKE_RATIO times its distance
SD_FLOOR = 0.5       # degrees: the least spread a corrected reading is given
SD_UNCORRECTED = 4.0  # degrees: the spread given a reading no past launch corrected
RANGE_Z = 1.25       # the combined reading's range: this many times the tightest area's spread (85% leave-one-out)
ORBITS = ("LEO", "SSO / polar", "Space station")
AREA_BASES = ("bearing from the pad to its farthest closure area", "through its closure areas")


def _adiff(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def sample(rec: dict) -> list | None:
    """[lon, lat, bearing, GCAT inclination] for a launched low-orbit record whose path runs through its own
    closure areas, else None."""
    p, pad, inc = rec.get("path") or {}, rec.get("pad"), rec.get("inc")
    if rec.get("kind") != "Orbital" or rec.get("orbit") not in ORBITS or not pad or not inc or inc <= 0:
        return None
    basis = p.get("basis") or ""
    if not basis.startswith(AREA_BASES) or "suborbital" in basis:
        return None
    via = p.get("via")
    if via:
        az = history.bearing(pad[1], pad[0], via[-1][1], via[-1][0])
    elif basis.startswith(AREA_BASES[0]) and p.get("az") is not None and ", then on" not in basis:
        az = p["az"]
    else:
        return None
    return [round(pad[0], 4), round(pad[1], 4), round(az, 1), round(inc, 2)]


def samples(records: list[dict]) -> list[list]:
    return sorted(s for s in (sample(r) for r in records) if s)


def area_samples(records: list[dict]) -> list[list]:
    """[lon, lat, bearing, GCAT inclination, distance NM] for every area point a launched low-orbit record's path was
    read from (`path.pts`, catalog.live_paths()), the farthest included."""
    out = []
    for r in records:
        p, pad, inc = r.get("path") or {}, r.get("pad"), r.get("inc")
        if (r.get("status") != "launched" or r.get("kind") != "Orbital" or r.get("orbit") not in ORBITS or not pad
                or not inc or inc <= 0 or not (p.get("basis") or "").startswith(AREA_BASES)):
            continue
        for lon, lat in p.get("pts") or []:
            out.append([round(pad[0], 4), round(pad[1], 4), round(history.bearing(pad[1], pad[0], lat, lon), 1),
                        round(inc, 2), round(notam.haversine_nm(pad[1], pad[0], lat, lon))])
    return sorted(out)


def _errors(lat: float, lon: float, az: float, rows) -> list[float]:
    near = sorted((_adiff(az, s[2]), s) for s in rows or []
                  if _adiff(az, s[2]) <= AZ_WIN and notam.haversine_nm(lat, lon, s[1], s[0]) <= SITE_NM)
    return [history.inclination(s[1], s[2]) - s[3] for _, s in near[:K]]


def reading(lat: float, lon: float, az: float, table: list[list] | None, nm: float | None = None,
            areas: list[list] | None = None) -> dict:
    """{inc, n, sd, like}: the bearing's reading less the median error of the n past launches on that bearing from
    this site (n = 0 when fewer than MIN_N, and the reading stands); `sd` the spread of those errors (1.4826 x their
    median absolute deviation, at least SD_FLOOR; SD_UNCORRECTED when none). An area nearer than LIKE_NM (`nm`) is
    corrected on `areas` (area_samples()) at a like distance when MIN_N of them are on its bearing (`like`)."""
    raw = history.inclination(lat, az)
    errs, like = [], False
    if nm is not None and nm < LIKE_NM and areas:
        errs = _errors(lat, lon, az, [s for s in areas if LIKE_RATIO <= s[4] / max(nm, 1.0) <= 1 / LIKE_RATIO])
        like = len(errs) >= MIN_N
    if not like:
        errs = _errors(lat, lon, az, table)
    if len(errs) < MIN_N:
        return {"inc": raw, "n": 0, "sd": SD_UNCORRECTED, "like": False}
    m = median(errs)
    sd = max(SD_FLOOR, 1.4826 * median(abs(e - m) for e in errs))
    return {"inc": round(min(180.0, max(0.0, raw - m)), 1), "n": len(errs), "sd": round(sd, 2), "like": like}


def implied(lat: float, lon: float, az: float, table: list[list] | None, nm: float | None = None,
            areas: list[list] | None = None) -> tuple[float, int]:
    """(inclination, n): reading()'s value and how many past launches corrected it."""
    r = reading(lat, lon, az, table, nm, areas)
    return r["inc"], r["n"]


def width(lat: float, az: float, half_deg: float | None) -> float:
    """Degrees of inclination an area `half_deg` either side of bearing `az` spans, half of it."""
    if not half_deg:
        return 0.0
    return abs(history.inclination(lat, az + half_deg) - history.inclination(lat, az - half_deg)) / 2


def combine(lat: float, reads: list[dict]) -> dict | None:
    """One reading for a launch from its areas' readings ([{inc, sd, nm, az, half}], half: the area's half-width in
    degrees of bearing from the pad): weighted by nm^2 / variance (sd and the area's width), with a range of RANGE_Z
    times the tightest area's spread, and the count of past launches behind that area's reading (`launches`). Only
    corrected readings count; None when there is none."""
    rs = [r for r in reads if r.get("n")]
    if not rs:
        return None
    var = [r["sd"] ** 2 + width(lat, r["az"], r.get("half")) ** 2 for r in rs]
    w = [r["nm"] ** 2 / v for r, v in zip(rs, var)]
    inc = sum(wi * r["inc"] for wi, r in zip(w, rs)) / sum(w)
    half = RANGE_Z * min(v ** 0.5 for v in var)
    # `launches`: how many past launches corrected the tightest area's reading, the one the range is drawn from.
    tight = min(range(len(rs)), key=lambda i: var[i])
    return {"inc": round(inc, 1), "lo": round(max(0.0, inc - half), 1), "hi": round(min(180.0, inc + half), 1),
            "areas": len(rs), "launches": rs[tight]["n"]}


def basis(n: int, like: bool = False) -> str:
    if not n:
        return ("the bearing from the pad to the area (too few past launches from this site on that bearing to "
                "correct it)")
    if like:
        return (f"the bearing from the pad to the area, corrected by the median error of the {n} past launches from "
                f"this site with an area at a like distance nearest that bearing (within {AZ_WIN:g} degrees; GCAT "
                "inclinations)")
    return (f"the bearing from the pad to the area, corrected by the median error of the {n} past launches from this "
            f"site nearest that bearing (within {AZ_WIN:g} degrees; GCAT inclinations)")

