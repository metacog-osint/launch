"""An estimated element set for a scheduled launch: a search orbit, built from the closure notices and stated
assumptions, as hobbyist observers publish before launches whose orbit is not public. Labelled Estimate everywhere:
no object has been tracked at these elements, it is not a prediction of where a payload is, and it is withdrawn once a
catalogued element set exists.

Built from a `nodetime.plane` row: the inclination from the bearing of the farthest matched area, the node at the
median liftoff time, and the median mean altitude of past launches from the same site in the same inclination band
(GCAT's perigee and apogee). Assumed: a circular orbit, the epoch at the median liftoff time, and the
object at the pad's own place in the plane at that epoch (its argument of latitude), so the set gives the plane and the
period, not where along the orbit an object is. Scored after the launch against the first catalogued set kept in
data/node-sets.json: inclination, node at liftoff (minutes) and mean altitude (km). Standard library only.
"""
from __future__ import annotations

import math
from datetime import datetime, timezone
from statistics import median

from . import nodetime as nt

MIN_ALT = 5   # past launches in the key with a GCAT orbit before an altitude is taken from them
LABEL = "Estimate"


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def mean_motion(alt_km: float) -> float:
    a = nt.RE + alt_km
    return 86400.0 / (2 * math.pi * math.sqrt(a ** 3 / nt.MU))


def band(corridor: str) -> str:
    return corridor.split()[0]


def altitude_table(records: list[dict]) -> dict:
    """{"site|band": {km, lo, hi, launches}}: median mean altitude of GCAT's flown orbital launches with a perigee
    and apogee, by Launch's site and inclination band (sun-synchronous as one, else to 5 degrees), from MIN_ALT."""
    by: dict[str, list[float]] = {}
    for r in records:
        okm, inc = r.get("orbit_km"), r.get("inc")
        if r.get("kind") != "Orbital" or r.get("outcome") != "success" or not okm or len(okm) != 2 or inc is None:
            continue
        by.setdefault(f"{r.get('site')}|{band(nt.corridor(inc, True))}", []).append(sum(okm) / 2)
    out = {}
    for k, alts in sorted(by.items()):
        if len(alts) >= MIN_ALT:
            alts.sort()
            out[k] = {"km": round(median(alts)), "lo": round(alts[len(alts) // 4]),
                      "hi": round(alts[3 * len(alts) // 4]), "launches": len(alts)}
    return out


def _tle_num(x: float, width: int, dec: int) -> str:
    return f"{x:{width}.{dec}f}"


def _checksum(line: str) -> int:
    return sum(int(c) if c.isdigit() else (1 if c == "-" else 0) for c in line) % 10


def tle(epoch: datetime, inc: float, raan: float, n: float, ma: float) -> list[str]:
    """Two lines in the NORAD format, catalog number 99999 and no international designator, as estimates carry."""
    doy = (epoch - datetime(epoch.year, 1, 1, tzinfo=timezone.utc)).total_seconds() / 86400 + 1
    l1 = f"1 99999U          {epoch.year % 100:02d}{doy:012.8f}  .00000000  00000-0  00000-0 0  999"
    l2 = (f"2 99999 {_tle_num(inc, 8, 4)} {_tle_num(raan % 360, 8, 4)} 0000000 {_tle_num(0.0, 8, 4)} "
          f"{_tle_num(ma % 360, 8, 4)} {n:11.8f}    0")
    return [l1 + str(_checksum(l1)), l2 + str(_checksum(l2))]


def estimate(p: dict, u: dict, altitudes: dict) -> dict | None:
    """The estimated set for plane row `p` (nodetime.planes) of scheduled launch `u` ({lat, lon}); `altitudes`:
    altitude_table's, kept in history/node_cal.json."""
    alt = altitudes.get(f"{p['calibration']['site']}|{band(p['corridor'])}")
    if not alt:
        return None
    t = _dt(p["liftoff_median"])
    inc = p["inclination"]
    raan = (p["node_band"][0] + nt._wrap(p["node_band"][1] - p["node_band"][0]) / 2) % 360
    s = math.sin(math.radians(u["lat"])) / math.sin(math.radians(inc))
    uarg = math.degrees(math.asin(max(-1.0, min(1.0, s))))
    if p["branch"] == "south":
        uarg = 180 - uarg
    n = mean_motion(alt["km"])
    return {"label": LABEL, "launch": p["launch"], "launch_name": p.get("launch_name"),
            "epoch": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "inclination": round(inc, 2), "raan": round(raan, 2),
            "eccentricity": 0.0, "mean_motion": round(n, 6), "altitude_km": alt["km"],
            "arg_latitude": round(uarg % 360, 1), "tle": tle(t, inc, raan, n, uarg),
            "inputs": {"inclination": f"bearing of closure area {p.get('bearing_area')}",
                       "liftoff": f"opening of closure area {p.get('area')} and {p['timing']['launches']} past launches'"
                                  f" times in their windows (median {p['timing']['median_min']} min)",
                       "node": f"offset measured on {p['calibration']['count']} past launches",
                       "altitude": f"median of {alt['launches']} past launches from the site in this inclination band "
                                   f"({alt['lo']}-{alt['hi']} km)"},
            "assumptions": ["circular orbit", "epoch at the median liftoff time",
                            "object at the pad's place in the plane at the epoch: the set gives the plane and the "
                            "period, not where along the orbit an object is"]}


def score(est: dict, first: dict) -> dict:
    """An estimate against the launch's first catalogued set ({epoch, n, e, i, raan}): inclination (deg), node at the
    estimate's epoch (minutes) and mean altitude (km)."""
    t = _dt(est["epoch"])
    node = nt.node_at(first, t)
    a = (nt.MU / (first["n"] * 2 * math.pi / 86400) ** 2) ** (1 / 3) - nt.RE
    return {"inclination_deg": round(est["inclination"] - first["i"], 2),
            "node_min": round(nt._wrap(est["raan"] - node) * nt.MIN_PER_DEG, 1),
            "altitude_km": round(est["altitude_km"] - a)}


def ledger(copies: list[dict | None], fresh: list[dict], first_sets: dict, now: str) -> dict:
    """Every estimate ever made, kept for good (the first made for a launch stands; later runs' are not kept), each
    scored once its launch has a first set (`first_sets`: launch id or GCAT tag to the set) and marked withdrawn."""
    by: dict[str, dict] = {}
    for doc in [c for c in copies if c]:
        for e in doc.get("estimates") or []:
            by.setdefault(e["launch"], e)
    for e in fresh:
        by.setdefault(e["launch"], {**e, "made_at": now})
    for k, e in by.items():
        f = first_sets.get(k) or (first_sets.get(e.get("gcat")) if e.get("gcat") else None)
        if f and "score" not in e:
            e["score"] = score(e, f["elements"])
            e["withdrawn"] = f"a catalogued element set exists ({f['object'].get('cospar')}, {f['elements']['epoch']})"
    ests = sorted(by.values(), key=lambda e: e["epoch"])
    return {"label": LABEL, "generated_at": now, "n": len(ests), "estimates": ests}
