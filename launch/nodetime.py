"""The plane a launch window points at: the orbit's node from liftoff time and pad, calibrated on element sets.

An orbit's plane has two angles: the inclination, which Launch reads from a closure bearing (`incbias.py`), and the
right ascension of the ascending node (RAAN), which liftoff time sets. At liftoff the pad sits in the plane, so with
the pad's latitude, the inclination and whether the vehicle heads north or south (the branch), spherical geometry
gives the node from the pad's right ascension (Greenwich sidereal angle plus longitude). What the closure areas do
not show (the time to orbit, a yaw or dog-leg in the upper stages) leaves an offset between that geometric node and
the node of the orbit the payload reached. The offset is measured here, per site, vehicle and corridor, from element
sets of payloads already in orbit:

    sample      one flown launch: GCAT's liftoff time and pad, one payload's element set from Orbit (CelesTrak's GP data,
                the 18th Space Defense Squadron's), its RAAN carried back to liftoff by the J2 node rate, and the
                offset, in minutes of Earth rotation (4 min a degree), between that node and the geometric one.
    calibrate   per key (site, vehicle, corridor): count, median offset and spread, from MIN_SAMPLES samples. A site's
                vehicles are pooled for a corridor, but a family whose offset stands more than APART_MIN from the
                others' is left out of the pool, and the pool serves only the families it was measured on
                (launch-1.17; docs/validation/node.md).
    beyond      an orbit that turns back short of the pad's latitude (142 degrees from Taiyuan reaches 38.0, the pad is at
                38.9) has no plane through the pad. Its offset is measured from the plane whose turning point lies on
                the pad's meridian instead, so it is the node less the sidereal angle less a constant of the pad. Such
                a key is one vehicle family's alone, from BEYOND_MIN samples, with a band of BEYOND_HALF_MIN either
                side, the back-test's width.
    backtest    each sample predicted from the others' median (leave one out): the error in minutes.
    plane       for a scheduled launch with a matched window: the liftoff band that `timing.py`'s figures give from the
                window's opening, the node band it implies (as the local time of the descending or ascending node
                for a sun-synchronous orbit), and the active satellites now in that plane, counted by series.

A set taken long after liftoff carries the RAAN back over many days, and a satellite that changed its orbit since (an
orbit raise, say) carries it back wrongly. MAX_SPAN_D bounds both. Beyond reach, where launches are few, a sample may
span up to WITNESS_SPAN_D where a rocket body of the same launch, carried back on its own, gives the same plane within
WITNESS_DEG. The node rate holds the second-order terms, without which a year's carry at 142 degrees is 2.6 degrees
out. Orbit's `paths` lane keeps each new payload's first set (`first_sets`), so samples from now on are taken a day or
two after liftoff.

A launch with no plane row gets the reason from `unread`.

All of it is an observation about the plane: it names no payload. Standard library only.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone
from statistics import median

from .nocall import NO_NOTICE, UNCLEAR, UNKNOWN, WAITING

ORBIT_SATS = "https://orbit.theintelligence.company/data/sats.json"   # Orbit's active satellites (CelesTrak GP)
ORBIT_STAGES = "https://orbit.theintelligence.company/data/sats-rd.json"   # its rocket bodies and debris (Space-Track)
MU = 398600.4418          # km^3/s^2
RE = 6378.137             # km
J2 = 1.08262668e-3
J4 = -1.61962159e-6
MIN_PER_DEG = 4.0         # minutes of Earth rotation (and of node local time) per degree of right ascension
MIN_SAMPLES = 5           # a key's offset is used from this many samples
MAX_SPAN_D = 120          # days from liftoff to the element set's epoch a sample may span
SSO_INC = (95.0, 102.0)   # inclinations read as sun-synchronous for the node's local time
NEIGHBOUR_INC = 1.0       # degrees of inclination from the plane's for a satellite to count as in it
NEIGHBOUR_MIN = 5.0       # minutes of node (1.25 degrees) beyond the node band for the same
TOP_SERIES = 12            # series listed by name; the rest are counted together
FAR_SPREAD_MIN = 6.0      # a key whose offsets spread (interquartile) wider than this is not used
WITNESS_SPAN_D = 365      # the same beyond reach, where a rocket body of the launch confirms the plane
WITNESS_DEG = 2.0         # degrees of node between the payload's plane and the rocket body's at liftoff
BEYOND_MIN = 4            # samples for a key beyond the orbit's reach: one more than its back-test predicts from
BEYOND_HALF_MIN = 5.0     # minutes either side of its median offset (docs/validation/node.md)
BEYOND = "beyond reach"
APART_MIN = 6.0           # a family whose median offset is this far from the other families' is not pooled with them


def _dt(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _wrap(deg: float) -> float:
    """An angle in (-180, 180]."""
    x = (deg + 180.0) % 360.0 - 180.0
    return 180.0 if x == -180.0 else x


def _jd(t: datetime) -> float:
    return t.timestamp() / 86400.0 + 2440587.5


def gmst_deg(t: datetime) -> float:
    """Greenwich mean sidereal angle (IAU 1982), degrees."""
    d = _jd(t) - 2451545.0
    c = d / 36525.0
    return (280.46061837 + 360.98564736629 * d + 0.000387933 * c * c - c ** 3 / 38710000.0) % 360.0


def mean_sun_deg(t: datetime) -> float:
    """The mean Sun's right ascension: the Sun's mean longitude (Astronomical Almanac, low precision). Mean solar time
    is reckoned from it, and published node local times are mean solar times. The Sun's apparent right ascension,
    used to launch-1.16, differs from it by the equation of time: up to about 16 minutes, 7 on 11 December."""
    return (280.460 + 0.9856474 * (_jd(t) - 2451545.0)) % 360.0


def node_rate_deg_day(n_rev_day: float, e: float, inc: float) -> float:
    """Secular drift of the RAAN, degrees a day, from an element set's mean motion (revolutions a day), eccentricity and
    inclination: the J2, J2 squared and J4 terms SGP4 uses, with its mean motion (Kozai's) turned to Brouwer's. J2
    alone, used to launch-1.18, is 0.14 degrees in 100 days out near 98 degrees and 0.74 near 142."""
    k2, k4 = J2 / 2, -3 * J4 / 8                       # lengths in Earth radii, time in minutes
    ke = 60.0 * math.sqrt(MU / RE ** 3)
    c = math.cos(math.radians(inc))
    b2 = 1 - e * e
    nk = n_rev_day * 2 * math.pi / 1440.0
    a1 = (ke / nk) ** (2 / 3)
    k = 1.5 * k2 * (3 * c * c - 1) / b2 ** 1.5
    d1 = k / a1 ** 2
    a0 = a1 * (1 - d1 * (1 / 3 + d1 * (1 + 134 / 81 * d1)))
    d0 = k / a0 ** 2
    n, a = nk / (1 + d0), a0 / (1 - d0)
    p2 = 1 / (a * b2) ** 2
    t = 3 * k2 * p2 * n
    rate = -t * c + (0.5 * t * k2 * p2 * (4 - 19 * c * c) + 2.5 * k4 * p2 * p2 * n * (3 - 7 * c * c)) * c
    return math.degrees(rate) * 1440.0


def descending(azimuth: float) -> bool:
    """A vehicle heading south of east-west at the pad is on the descending half of its orbit."""
    return math.cos(math.radians(azimuth)) < 0


def geom_node(lat: float, lon: float, inc: float, t: datetime, desc: bool) -> float | None:
    """RAAN, degrees, of the plane through the pad at `t` with inclination `inc`, the pad on the descending half when
    `desc`. None when the pad's latitude is beyond the inclination's reach."""
    if not reaches(lat, inc):
        return None
    s = math.sin(math.radians(lat)) / math.sin(math.radians(inc))
    u = math.asin(s)                       # argument of latitude, ascending half
    if desc:
        u = math.pi - u
    du = math.degrees(math.atan2(math.cos(math.radians(inc)) * math.sin(u), math.cos(u)))  # pad's RA less the node's
    return (gmst_deg(t) + lon - du) % 360.0


def reaches(lat: float, inc: float) -> bool:
    """Whether an orbit of inclination `inc` passes over latitude `lat`."""
    return abs(math.sin(math.radians(lat))) <= abs(math.sin(math.radians(inc)))


def pad_node(lat: float, lon: float, inc: float, t: datetime, desc: bool) -> float:
    """The node offsets are measured from: `geom_node`'s, or, for a pad beyond the orbit's reach, that of the plane whose
    turning point (its farthest north or south) lies on the pad's meridian at `t`, whichever way the vehicle heads."""
    g = geom_node(lat, lon, inc, t, desc)
    if g is not None:
        return g
    du = math.copysign(90.0, lat) * (1 if inc <= 90 else -1)      # the turning point's RA less the node's
    return (gmst_deg(t) + lon - du) % 360.0


def node_at(el: dict, t: datetime) -> float:
    """An element set's RAAN carried from its epoch to `t` by the node rate."""
    days = (t - _dt(el["epoch"])).total_seconds() / 86400.0
    return (el["raan"] + node_rate_deg_day(el["n"], el.get("e") or 0.0, el["i"]) * days) % 360.0


def sso(inc: float | None) -> bool:
    return inc is not None and SSO_INC[0] <= inc <= SSO_INC[1]


def local_time_h(raan: float, t: datetime, desc: bool = True) -> float:
    """Local mean solar time, hours, of the plane's descending node (or ascending, `desc` False) at `t`."""
    ltan = (12.0 + (raan - mean_sun_deg(t)) / 15.0) % 24.0
    return (ltan + 12.0) % 24.0 if desc else ltan


def hhmm(h: float) -> str:
    m = int(round(h * 60)) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def corridor(inc: float, desc: bool, lat: float | None = None) -> str:
    """The key's corridor: the inclination to the nearest 5 degrees (sun-synchronous as one), and the branch; for a pad
    latitude `lat` beyond the orbit's reach, BEYOND in place of the branch."""
    band = "SSO" if sso(inc) else f"{int(5 * round(inc / 5))}"
    if lat is not None and not reaches(lat, inc):
        return f"{band} {BEYOND}"
    return f"{band} {'south' if desc else 'north'}"


# Vehicles are keyed by family: the Long March 4B and 4C share a third stage and a corridor. GCAT, Launch's History
# list and Launch Library 2 spell them differently ("Chang Zheng 4B", "LM-4B", "Long March 4B").
_LM = re.compile(r"^(?:LM|CZ|Long March|Chang Zheng)[\s-]*(\d+)([A-Z]?)", re.I)
_FAMILY_JOIN = {"4": "LM-4"}


def family(vehicle: str | None) -> str:
    v = (vehicle or "").strip()
    m = _LM.match(v)
    if m:
        return _FAMILY_JOIN.get(m.group(1)) or f"LM-{m.group(1)}{m.group(2).upper()}"
    if v.lower().startswith("falcon 9"):
        return "Falcon 9"
    return v or "?"


def witness(t: datetime, el: dict, bodies: list[dict]) -> float | None:
    """Degrees between the node at `t` of the launch's nearest rocket body (elements with `ndot`, the sets' half rate of
    change of the mean motion) and the payload's. A stage decays, so its rate is taken at its mean motion halfway."""
    obs, out = node_at(el, t), []
    for b in bodies or []:
        days = (_dt(b["epoch"]) - t).total_seconds() / 86400.0
        if days < 0 or abs(b["i"] - el["i"]) > NEIGHBOUR_INC:
            continue
        n = b["n"] - (b.get("ndot") or 0.0) * days
        if n > 0:
            out.append(_wrap(b["raan"] - node_rate_deg_day(n, b.get("e") or 0.0, b["i"]) * days - obs))
    return min(out, key=abs, default=None)


def sample(rec: dict, el: dict, bodies: list[dict] | None = None) -> dict | None:
    """One calibration sample from a flown History record (GCAT's: `time` to the minute, `pad`, `site`, `vehicle`)
    and one payload's element set ({epoch, n, e, i, raan}); `bodies`: the launch's rocket bodies' sets. None when the
    time is not to the minute, or the set spans more than MAX_SPAN_D (beyond the orbit's reach WITNESS_SPAN_D, where
    a body confirms the plane). Beyond reach the sample has no branch."""
    t = _dt(rec.get("time"))
    pad = rec.get("pad")
    if not t or not pad or (rec.get("time_basis") or "time") != "time" or rec.get("time_uncertain"):
        return None
    ep = _dt(el.get("epoch"))
    if not ep:
        return None
    span = (ep - t).total_seconds() / 86400.0
    lon, lat = pad[0], pad[1]
    near = reaches(lat, el["i"])
    if span < 0 or span > (MAX_SPAN_D if near else WITNESS_SPAN_D):
        return None
    seen = witness(t, el, bodies) if span > MAX_SPAN_D else None
    if span > MAX_SPAN_D and (seen is None or abs(seen) > WITNESS_DEG):
        return None
    obs = node_at(el, t)
    desc, off = min(((d, _wrap(obs - pad_node(lat, lon, el["i"], t, d))) for d in (False, True)),
                    key=lambda x: abs(x[1]))
    out = {"launch": rec.get("gcat") or rec.get("id"), "time": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "site": rec.get("site"), "vehicle": family(rec.get("vehicle")), "pad": [round(lon, 4), round(lat, 4)],
           "inc": round(el["i"], 3), "branch": ("south" if desc else "north") if near else None,
           "corridor": corridor(el["i"], desc, lat),
           "set_epoch": el["epoch"], "span_d": round(span, 2), "node": round(obs, 3),
           "offset_min": round(off * MIN_PER_DEG, 2),
           **({"witness_deg": round(seen, 2)} if seen is not None else {})}
    if sso(el["i"]) and near:
        out["node_local"] = hhmm(local_time_h(obs, t, desc))
        out["node_kind"] = "LTDN" if desc else "LTAN"
    return out


def _quart(xs: list[float]) -> tuple[float, float]:
    s = sorted(xs)
    if len(s) < 4:
        return s[0], s[-1]
    k = len(s) / 4
    return s[int(k)], s[min(len(s) - 1, int(3 * k))]


def keys(s: dict) -> list[tuple]:
    """Most specific first: site, vehicle and corridor; then site and corridor (not beyond reach: the offset there is
    the vehicle's own turn, and no two families have flown one such corridor to compare)."""
    own = [(s["site"], s["vehicle"], s["corridor"])]
    return own if s["corridor"].endswith(BEYOND) else own + [(s["site"], "*", s["corridor"])]


def pool(xs: list[dict]) -> tuple[list[dict], dict]:
    """The samples of one site and corridor that belong together, and the families set apart ({family: median offset}):
    while a family no larger than the rest together has its median more than APART_MIN from theirs, the farthest such
    family is taken out."""
    apart: dict[str, float] = {}
    while True:
        far = []
        for f in {x["vehicle"] for x in xs}:
            own = [x["offset_min"] for x in xs if x["vehicle"] == f]
            rest = [x["offset_min"] for x in xs if x["vehicle"] != f]
            if rest and len(own) <= len(rest) and abs(median(own) - median(rest)) > APART_MIN:
                far.append((abs(median(own) - median(rest)), f, round(median(own), 2)))
        if not far:
            return xs, dict(sorted(apart.items()))
        _, f, m = max(far)
        apart[f] = m
        xs = [x for x in xs if x["vehicle"] != f]


def calibrate(samples: list[dict], min_n: int = MIN_SAMPLES) -> dict:
    """{"site|vehicle|corridor": {count, offset_min (median), q1_min, q3_min, mad_min, spans}} for keys with
    `min_n` samples (one fewer beyond reach, where the band is the wider of the quartiles and BEYOND_HALF_MIN either
    side of the median). "*" for the vehicle pools a site's corridor: the row names the `families` in the pool and those
    set `apart` (each one's median offset)."""
    groups: dict[tuple, list[dict]] = {}
    for s in samples:
        for k in keys(s):
            groups.setdefault(k, []).append(s)
    out = {}
    for k, xs in groups.items():
        xs, apart = pool(xs) if k[1] == "*" else (xs, {})
        beyond = k[2].endswith(BEYOND)
        if len(xs) < min_n - (MIN_SAMPLES - BEYOND_MIN if beyond else 0):
            continue
        offs = [x["offset_min"] for x in xs]
        m = median(offs)
        q1, q3 = _quart(offs)
        usable = (q3 - q1) <= FAR_SPREAD_MIN
        if beyond:
            q1, q3 = min(q1, m - BEYOND_HALF_MIN), max(q3, m + BEYOND_HALF_MIN)
        out["|".join(k)] = {"site": k[0], "vehicle": k[1], "corridor": k[2], "count": len(xs),
                            "offset_min": round(m, 2), "q1_min": round(q1, 2), "q3_min": round(q3, 2),
                            "mad_min": round(median(abs(o - m) for o in offs), 2),
                            "median_span_d": round(median(x["span_d"] for x in xs), 1),
                            "usable": usable,
                            **({"families": sorted({x["vehicle"] for x in xs})} if k[1] == "*" else {}),
                            **({"apart": apart} if apart else {})}
    return dict(sorted(out.items(), key=lambda kv: (-kv[1]["count"], kv[0])))


def lookup(table: dict, site: str, vehicle: str | None, corr: str) -> dict | None:
    """The most specific usable key for a launch. The pooled key serves only a family it holds a sample of: of the six
    samples predicted from a pool without their family, two were 7 and 11 minutes out (docs/validation/node.md)."""
    fam = family(vehicle)
    for k in ((site, fam, corr), (site, "*", corr)):
        row = table.get("|".join(k))
        if row and row["usable"] and (k[1] != "*" or fam in row["families"]):
            return row
    return None


def backtest(samples: list[dict], timing_sites: dict | None = None) -> dict:
    """Leave one out: each sample's node predicted from its liftoff time and the others' median offset for its key.
    Returns per-sample rows and, per site and corridor, the count and median and 90th-percentile absolute error."""
    rows = []
    for i, s in enumerate(samples):
        others = [x for x in samples[:i] + samples[i + 1:] if x["site"] == s["site"] and x["corridor"] == s["corridor"]]
        cal = calibrate(others, MIN_SAMPLES - 1)
        row = lookup(cal, s["site"], s["vehicle"], s["corridor"])
        if not row:
            continue
        err = s["offset_min"] - row["offset_min"]
        out = {"launch": s["launch"], "site": s["site"], "vehicle": s["vehicle"], "corridor": s["corridor"],
               "key_n": row["count"], "error_min": round(err, 2)}
        if s.get("open_min") is not None and timing_sites and timing_sites.get(s["site"]):
            # The whole chain: liftoff read from the window's opening and the site's median offset, not GCAT's time.
            # (The site's median includes this launch: one of many, and a median.)
            out["chain_error_min"] = round(err + s["open_min"] - timing_sites[s["site"]]["median_min"], 2)
        rows.append(out)
    def stats(errs: list[float]) -> dict:
        e = sorted(abs(x) for x in errs)
        return {"count": len(e), "median_abs_min": round(median(e), 2),
                "p90_abs_min": round(e[min(len(e) - 1, int(0.9 * len(e)))], 2)}

    by: dict[tuple, list[dict]] = {}
    for r in rows:
        by.setdefault((r["site"], r["corridor"]), []).append(r)
    summary = {}
    for (site, corr), rs in sorted(by.items()):
        summary[f"{site}|{corr}"] = {**stats([r["error_min"] for r in rs]), "site": site, "corridor": corr}
        chain = [r["chain_error_min"] for r in rs if "chain_error_min" in r]
        if chain:
            summary[f"{site}|{corr}"]["chain"] = stats(chain)
    return {"rows": rows, "by_site": summary}


SERIES = re.compile(r"[\s\-]*(\(.*\)|\[.*\]|OBJECT [A-Z]+|\d.*)$")


def series(name: str) -> str:
    """A satellite's series from its catalog name: the name up to its first number ("YAOGAN-40 01" to YAOGAN)."""
    if re.match(r"^\d{4}-\d{3}", (name or "").strip()):
        return "(no name yet)"
    s = re.sub(r"\s*\(.*?\)|\s*\[.*?\]", "", name or "").strip()
    m = re.match(r"^(.*?)[\s\-_]*\d", s)
    s = (m.group(1) if m else s).strip(" -_") or (name or "?")
    return s.upper()


def neighbours(sats: list[list], fields: list[str], inc: float, node_lo: float, node_hi: float, t: datetime,
               inc_tol: float = NEIGHBOUR_INC, node_tol_min: float = NEIGHBOUR_MIN) -> dict:
    """Active satellites (Orbit's /data/sats.json rows) whose inclination is within `inc_tol` of `inc` and whose node,
    carried to `t`, lies within `node_tol_min` minutes of the band [node_lo, node_hi] (degrees). Counted by series,
    with the median and quartiles of their mean altitudes (km) from their mean motion."""
    ix = {f: i for i, f in enumerate(fields)}
    tol = node_tol_min / MIN_PER_DEG
    mid = (node_lo + _wrap(node_hi - node_lo) / 2) % 360
    half = abs(_wrap(node_hi - node_lo)) / 2 + tol
    count = 0
    by: dict[str, int] = {}
    alts: list[float] = []
    for r in sats:
        try:
            i = float(r[ix["i"]])
            if abs(i - inc) > inc_tol or r[ix["cls"]] != "leo":
                continue
            el = {"epoch": r[ix["epoch"]], "n": float(r[ix["n"]]), "e": float(r[ix["e"]]), "i": i,
                  "raan": float(r[ix["raan"]])}
            if abs(_wrap(node_at(el, t) - mid)) > half:
                continue
        except (TypeError, ValueError, KeyError):
            continue
        count += 1
        name = series(str(r[ix["name"]]))
        by[name] = by.get(name, 0) + 1
        if el["n"] > 0:
            alts.append((MU / (el["n"] * 2 * math.pi / 86400) ** 2) ** (1 / 3) - RE)
    ranked = sorted(by.items(), key=lambda kv: (-kv[1], kv[0]))
    out = {"count": count, "series": len(ranked), "by_series": dict(ranked[:TOP_SERIES]),
           "other": sum(v for _, v in ranked[TOP_SERIES:])}
    if alts:
        alts.sort()
        out["altitude"] = {"km": round(median(alts)), "lo": round(alts[len(alts) // 4]),
                           "hi": round(alts[3 * len(alts) // 4]), "n": len(alts)}
    return out


def plane(u: dict, m: dict, timing: dict | None, table: dict, sats: dict | None, now: datetime | None = None
          ) -> dict | None:
    """For a scheduled launch `u` ({lat, lon, site, vehicle}) with a matched window `m` (live.match row: `window`,
    `azimuth`, `inclination_est`): the liftoff band from the window's opening and the site's timing figures (median,
    quartiles; `timing.by_site`), the node band it implies with the calibrated offset, and the active satellites in
    that plane. None where the site lacks timing figures or a usable calibration key, or the bearing gives no
    inclination."""
    inc = m.get("inclination_est")
    if inc is None or m.get("azimuth") is None or not timing or u.get("lat") is None:
        return None
    open_t = _dt((m.get("window") or [None])[0])
    if not open_t:
        return None
    desc = descending(m["azimuth"])
    corr = corridor(inc, desc, u["lat"])
    row = lookup(table, timing.get("site_name") or u.get("site") or "", u.get("vehicle"), corr)
    if not row:
        return None
    t_lo = open_t + timedelta(minutes=timing["q1_min"])
    t_hi = open_t + timedelta(minutes=timing["q3_min"])
    t_mid = open_t + timedelta(minutes=timing["median_min"])
    nodes = []
    for t, off in ((t_lo, row["q1_min"]), (t_hi, row["q3_min"])):
        nodes.append((pad_node(u["lat"], u["lon"], inc, t, desc) + off / MIN_PER_DEG) % 360)
    out = {"liftoff_band": [t_lo.strftime("%Y-%m-%dT%H:%M:%SZ"), t_hi.strftime("%Y-%m-%dT%H:%M:%SZ")],
           "liftoff_median": t_mid.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "inclination": inc, "branch": "south" if desc else "north", "corridor": corr,
           "node_band": [round(nodes[0], 2), round(nodes[1], 2)],
           "calibration": {k: row[k] for k in ("site", "vehicle", "corridor", "count", "offset_min", "q1_min",
                                               "q3_min")} | {"family": family(u.get("vehicle"))},
           "timing": {k: timing[k] for k in ("launches", "median_min", "q1_min", "q3_min")}}
    if sso(inc):
        lt = [local_time_h(n, t, desc) for n, t in zip(nodes, (t_lo, t_hi))]
        out["node_kind"] = "LTDN" if desc else "LTAN"
        out["node_local"] = [hhmm(lt[0]), hhmm(lt[1])]
    if sats and sats.get("rows"):
        nb = neighbours(sats["rows"], sats["fields"], inc, nodes[0], nodes[1], t_mid)
        out["neighbours"] = {**nb, "inc_tol": NEIGHBOUR_INC, "node_tol_min": NEIGHBOUR_MIN,
                             "sats_read": sats.get("read_at")}
    return out


# ---------- the stores: first sets as launches fly, and the backfill ----------

BACKFILL_SKIP = {"starlink", "kuiper", "guowang", "qianfan", "oneweb"}   # raise their orbits after insertion
SITE_NM = 30         # a pad this near a site's counts as that site's
TIMING_NM = 100      # timing.LISTED_NM: a scheduled launch this near a site with timing figures takes them
NOTICE_NM = 1500     # live.PLACE_NM: a notice this near a pad, for a launch's hours, may be the launch's
STORE_SCHEMA = "launch-node-sets/1"


def _nm(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
    return math.degrees(math.acos(max(-1.0, min(1.0, c)))) * 60.0


def read_sets(snapshot: dict) -> list[dict]:
    """From Orbit's published snapshot: each recent launch's earliest element set among its payloads (the `paths`
    lane, CelesTrak's last-30-days group), with GCAT's liftoff time, vehicle and site as Orbit gives them."""
    launches = {x.get("launch_tag"): x for x in snapshot.get("launches") or []}
    out = []
    for tag, objs in ((snapshot.get("payload_sets") or {}).get("by_launch") or {}).items():
        l = launches.get(tag)
        if not l or not l.get("time") or l.get("outcome") not in (None, "success"):
            continue
        objs = [o for o in objs if (o.get("elements") or {}).get("epoch")]
        if not objs:
            continue
        o = min(objs, key=lambda x: (not x.get("gcat_payload"), x["elements"]["epoch"], x.get("cospar") or ""))
        site = l.get("site") or {}
        out.append({"launch": tag, "time": l["time"], "time_uncertain": bool(l.get("time_uncertain")),
                    "vehicle": l.get("vehicle"), "site_code": l.get("site_code"), "pad_code": l.get("pad"),
                    "site_name": site.get("name"), "site_lat": site.get("lat"), "site_lon": site.get("lon"),
                    "object": {k: o.get(k) for k in ("norad", "name", "cospar")},
                    "elements": {k: o["elements"][k] for k in ("epoch", "n", "e", "i", "raan")},
                    "read_at": snapshot.get("generated_at")})
    return out


def merge_sets(copies: list[dict | None], fresh: list[dict], now: str) -> dict:
    """The store (data/node-sets.json): every launch's earliest set from every copy and this run's, kept for good."""
    by: dict[str, dict] = {}
    for doc in [c for c in copies if c] + [{"sets": fresh}]:
        for s in doc.get("sets") or []:
            k = s.get("launch")
            if not k or not (s.get("elements") or {}).get("epoch"):
                continue
            if k not in by or s["elements"]["epoch"] < by[k]["elements"]["epoch"]:
                by[k] = s
    sets = sorted(by.values(), key=lambda s: s["launch"])
    return {"schema": STORE_SCHEMA, "generated_at": now, "n": len(sets), "sets": sets}


def _place(s: dict, pads: list[dict], sites: dict[str, list[float]]) -> tuple[str | None, list[float] | None]:
    """A stored set's site name (Launch's, from the nearest known site within SITE_NM) and pad ([lon, lat]: GCAT's
    launch point with that code near the site, else the site's own)."""
    lat, lon = s.get("site_lat"), s.get("site_lon")
    if lat is None or lon is None:
        return None, None
    pad = None
    near = [p for p in pads or [] if p.get("code") == s.get("pad_code") and _nm(lat, lon, p["lat"], p["lon"]) <= SITE_NM]
    if near:
        p = min(near, key=lambda p: _nm(lat, lon, p["lat"], p["lon"]))
        pad = [p["lon"], p["lat"]]
    at = pad or [lon, lat]
    best = min(((n, _nm(at[1], at[0], xy[1], xy[0])) for n, xy in sites.items()), key=lambda x: x[1], default=None)
    name = best[0] if best and best[1] <= SITE_NM else s.get("site_name")
    return name, pad or (sites.get(name) if name in sites else [lon, lat])


def store_samples(store: dict | None, pads: list[dict], sites: dict[str, list[float]]) -> list[dict]:
    """Samples from the first-set store."""
    out = []
    for s in (store or {}).get("sets") or []:
        name, pad = _place(s, pads, sites)
        if not name:
            continue
        rec = {"gcat": s["launch"], "time": s["time"], "time_uncertain": s.get("time_uncertain"), "pad": pad,
               "site": name, "vehicle": s.get("vehicle")}
        x = sample(rec, s["elements"])
        if x:
            out.append({**x, "basis": "first set"})
    return out


def backfill(records: list[dict], sats: dict, timing_offset=None, stages: dict | None = None) -> list[dict]:
    """Samples from Launch's History list (GCAT's flown orbital launches) and Orbit's active satellites today
    (/data/sats.json): each launch's first-listed payload in a low orbit, its set carried back to liftoff, where the
    span is one `sample` takes and the satellite is not of a constellation that raises its orbit after insertion.
    `stages`: Orbit's rocket bodies and debris (/data/sats-rd.json), whose rocket bodies confirm the longer spans.
    `timing_offset`: timing.offset, for the whole-chain back-test (minutes from the window's opening)."""
    ix = {f: i for i, f in enumerate(sats["fields"])}
    recs = {r["gcat"]: r for r in records if r.get("gcat") and r.get("kind") == "Orbital"
            and r.get("outcome") == "success" and r.get("pad")}
    best: dict[str, list] = {}
    for r in sats["rows"]:
        tag = str(r[ix["cospar"]] or "")[:8]
        if tag in recs and r[ix["cls"]] == "leo" and (r[ix["con"]] or "") not in BACKFILL_SKIP:
            if tag not in best or r[ix["cospar"]] < best[tag][ix["cospar"]]:
                best[tag] = r
    bodies: dict[str, list[dict]] = {}
    jx = {f: i for i, f in enumerate((stages or {}).get("fields") or [])}
    for r in (stages or {}).get("rows") or []:
        if r[jx["type"]] == "R" and r[jx["cls"]] == "leo":
            bodies.setdefault(str(r[jx["cospar"]] or "")[:8], []).append(
                {k: r[jx[k]] for k in ("epoch", "n", "e", "i", "raan", "ndot")})
    out = []
    for tag, r in sorted(best.items()):
        el = {k: r[ix[k]] for k in ("epoch", "n", "e", "i", "raan")}
        x = sample(recs[tag], el, bodies.get(tag))
        if not x:
            continue
        x["basis"] = "active set carried back"
        if timing_offset:
            o = timing_offset(recs[tag])
            if o:
                x["open_min"] = o["open_min"]
        out.append(x)
    return out


def combine(baseline: list[dict], fresh: list[dict]) -> list[dict]:
    """A launch's first set wins over its carried-back active set."""
    by = {s["launch"]: s for s in baseline}
    for s in fresh:
        old = by.get(s["launch"])
        if old and old.get("open_min") is not None:
            s = {**s, "open_min": old["open_min"]}
        by[s["launch"]] = s
    return sorted(by.values(), key=lambda s: s["time"])


def _placed(matches: list[dict], ups: dict[str, dict]) -> dict[str, list[dict]]:
    """The place-matched windows of each scheduled launch."""
    by: dict[str, list[dict]] = {}
    for m in matches or []:
        if m.get("level") == "time and place" and m.get("launch") in ups:
            by.setdefault(m["launch"], []).append(m)
    return by


def _basis(u: dict, ms: list[dict], timing_sites: dict) -> tuple[dict, dict, str] | str:
    """What a launch's plane is read from: (the window nearest the pad, the farthest area with an inclination, the site
    with timing figures), or why there is nothing to read."""
    if not ms:
        return NO_NOTICE
    if u.get("lat") is None or u.get("lon") is None:
        return "the launch pad is not known"
    far = [m for m in ms if (m.get("distance_nm") or 0) > 30 and m.get("inclination_est") is not None]
    if not far:
        return ("the only notice published so far covers the pad, not the path beyond it"
                if all((m.get("distance_nm") or 0) <= 30 for m in ms)
                else "no closure area away from the pad shows the orbit's inclination")
    site = min(((n, _nm(u["lat"], u["lon"], f["pad"][1], f["pad"][0])) for n, f in (timing_sites or {}).items()),
               key=lambda x: x[1], default=None)
    if not site or site[1] > TIMING_NM:
        return "too few past launches from this site with a closure window on record to time the liftoff"
    return min(ms, key=lambda m: m.get("distance_nm") or 0), max(far, key=lambda m: m["distance_nm"]), site[0]


def unread(matches: list[dict], upcoming: list[dict], timing_sites: dict, table: dict, samples: list[dict],
           rows: list[dict]) -> dict[str, dict]:
    """Why each scheduled launch without a row in `rows` (planes') has none: {launch id: {why, state}}. `state`:
        waiting   no notice for it is out yet, or only one at the pad: usual this long before a launch, not a fault
        unclear   there is evidence and it does not settle the plane: a notice for the launch's hours within NOTICE_NM of
                  the pad that is not tied to the launch, or past launches like it that disagree
        unknown   the evidence is missing or too thin for any other reason."""
    ups = {u.get("id"): u for u in upcoming or []}
    by, have, out = _placed(matches, ups), {r["launch"] for r in rows}, {}
    for lid, u in ups.items():
        if lid in have:
            continue
        ms = by.get(lid) or []
        b, state = _basis(u, ms, timing_sites), UNKNOWN
        if isinstance(b, str):
            why = b
            loose = [m for m in matches or [] if m.get("launch") == lid and (m.get("distance_nm") or 0) <= NOTICE_NM]
            if not ms and loose:
                m = min(loose, key=lambda m: m.get("distance_nm") or 0)
                named = min((x for x in loose if x.get("named")), key=lambda x: x.get("distance_nm") or 0, default=None)
                if named:
                    why = (f"the notice that names this launch's {'mission' if named.get('named_by') == 'mission' else 'vehicle'} "
                           f"({named.get('area')}) lies off the directions launches from the site take, so no orbit is read from it")
                else:
                    why = (f"a notice for the same hours covers an area {m.get('distance_nm') or 0:,.0f} NM from the pad "
                           f"({m.get('area')}), but it is not tied to this launch")
                state = UNCLEAR
            elif why == NO_NOTICE or all((m.get("distance_nm") or 0) <= 30 for m in ms):
                state = WAITING
        elif not _dt((b[0].get("window") or [None])[0]) or b[1].get("azimuth") is None:
            why = "the closure notice gives no opening time or bearing to read"
        else:
            _, far, site = b
            fam = family(u.get("vehicle"))
            corr = corridor(far["inclination_est"], descending(far["azimuth"]), u["lat"])
            n = sum(1 for s in samples or [] if (s["site"], s["vehicle"], s["corridor"]) == (site, fam, corr))
            need = BEYOND_MIN if corr.endswith(BEYOND) else MIN_SAMPLES
            own, shared = table.get(f"{site}|{fam}|{corr}"), table.get(f"{site}|*|{corr}")
            if own or (shared and not shared["usable"] and fam in shared["families"]):
                state = UNCLEAR
                why = (f"the {(own or shared)['count']} past launches like this one reached planes too far apart to "
                       f"give one")
            else:
                why = f"too few past launches like this one with a known orbit ({n}; {need} needed)"
        out[lid] = {"why": why, "state": state}
    return out


def planes(matches: list[dict], upcoming: list[dict], timing_sites: dict, table: dict, sats: dict | None,
           tested: dict | None = None, samples: list[dict] | None = None) -> list[dict]:
    """One row per scheduled launch with a place-matched window (live.match level "time and place"): the window
    nearest the pad (its first-stage closure, as timing.py measures) and the bearing of the farthest such area beyond
    30 NM (its inclination, as payloads.py reads it). Only where the site has timing figures and a usable
    calibration key. `tested`: the back-test's by_site, carried onto each row. `samples`: to count those of the
    launch's own vehicle family where the key pools the site's vehicles."""
    ups = {u.get("id"): u for u in upcoming or []}
    out = []
    for lid, ms in _placed(matches, ups).items():
        u = ups[lid]
        b = _basis(u, ms, timing_sites)
        if isinstance(b, str):
            continue
        near, far_m, site = b
        tim = {**timing_sites[site], "site_name": site}
        row = {"window": near["window"], "azimuth": far_m["azimuth"], "inclination_est": far_m["inclination_est"]}
        p = plane({**u, "site": site}, row, tim, table, sats)
        if not p:
            continue
        key = f"{site}|{p['corridor']}"
        p["calibration"]["family_samples"] = sum(1 for s in samples or [] if s["site"] == site
                                                 and s["corridor"] == p["corridor"]
                                                 and s["vehicle"] == p["calibration"]["family"])
        out.append({"launch": lid, "launch_name": u.get("name"), "net": u.get("net"), "site": site,
                    "area": near.get("area"), "area_i": near.get("area_i"), "bearing_area": far_m.get("area"),
                    **p, **({"backtest": (tested or {}).get(key)} if (tested or {}).get(key) else {})})
    return sorted(out, key=lambda r: r.get("net") or "")
