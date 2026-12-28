"""Repeat areas: which earlier launches flew with a closure area a live notice closes again, and what that says of the
payload series and the vehicle.

The same area (`same()`): every corner of each ring lies within TOL_NM of a corner of the other. Notices give corners
to a minute of arc, which is 1 NM, so TOL_NM is one unit of rounding. Areas within NEAR_PAD_NM of the pad are left out
(a closure round a pad repeats for everything that flies there), and the earlier launch's pad lies within SITE_NM of
this one's. An earlier launch's areas are every ring its History record carries (payloads.NOTICE_KEYS) and those of
its charted notices.

The call (`call_series`, `call_vehicle`): made only when every earlier launch on the area agrees, and it names what
they flew. Its probability is how often such a call was right on past launches, each read from the launches before it
alone (`calibrate`, history/repeat_cal.json), by how many earlier launches shared the area: one, or two and more.
- Payload series: the earlier launches of the listed vehicle. They must all have flown one series that has a name of
  its own (`series_of()`): "Communications (other)" or "Rideshare" is a heading, not a series, and gets no call.
- Vehicle: only for a closure no schedule lists a launch for (`attach_unlisted`, launch-1.19). All earlier launches
  to orbit on the area, whatever flew. Its pad is not known, so the site's own (launch/timing.py) stands in. The
  probability is of the vehicle if a launch flies, not of a launch.
Where they disagree no call is made: on past launches the commonest of several series flew again about one time in
four (docs/validation/repeat-areas.md). An area no earlier launch used gets none either. The words a reader is given
instead are nocall.py's.

Near repeats (`near`, `call_near`, launch-1.47): where no earlier launch of the listed vehicle with a known payload
used the same area, earlier launches whose area overlaps a live one by NEAR_IOU or more (intersection over union,
launch/overlap.py) stand in, by the same rule: all of them flew one series with a name of its own. Its probability is
how often such a call was right on past launches, read the same way (calibrate()'s "near_series"). NEAR_IOU was set on
launches before 2023 alone, as the lowest share whose calls were right at least twice as often as wrong there;
docs/validation/near-repeat.md has the back-test, by overlap band and by region.

The vehicle of a listed launch (`listed_vehicle`, launch-1.61): a scheduled launch gets a vehicle call of its own
beside the listing's, so the two can differ. Where earlier launches used its areas, call_vehicle()'s rule: all of them
flew one vehicle. Where none did, stage drop distances stand in (`by_drops`, `call_drop`): the earlier launches from
the site whose closure areas within DROP_MAX_NM of the pad lie at the same distances from it as this launch's, each
area of one within DROP_TOL_NM of an area of the other, whatever the bearing. A stage falls about as far downrange
whichever way the launch heads, so the distances are the vehicle's more than the orbit's. All of them must have flown
one vehicle. Its probability is how often such a call was right on past launches with no shared area, each read from
the launches before it (calibrate()'s "vehicle_drop"). DROP_TOL_NM was set on launches before 2023 alone, as the
smallest tolerance whose calls were right at least twice as often as wrong there; docs/validation/vehicle-call.md has
the back-test, by vehicle family and site. The probability is of naming the vehicle that flew; how often Launch is
right when it differs from the listing is a separate question the scores answer as such calls are made.

What it cannot show: the same area can serve another payload on the same corridor, and that is how it misses. Launches
of one series come in campaigns, so the counts are not independent draws and the ranges are too narrow. The count is
over all sites: most sites have too few repeated areas for a rate of their own. A repeated area does not show that a
notice is for a launch.

Standard library only; no request.
"""
from __future__ import annotations

import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "doctrine" / "kit" / "python"))
from tic_doctrine.likelihood import term_for  # noqa: E402

from . import nocall, notam, overlap, payloads  # noqa: E402
from . import programs as P  # noqa: E402
from .nodetime import NOTICE_NM  # noqa: E402

TOL_NM = 1.0
NEAR_PAD_NM = payloads.NEAR_PAD_NM
SITE_NM = 30
TIED = ("time and place", "grouped")
MIN_CASES = 20       # a class with fewer past cases than this gives no probability, so no call
INPUT = "repeat areas"   # named in each call's `inputs`, so a score can be read by what the call rested on
NEAR_IOU = 0.7      # docs/validation/near-repeat.md
NEAR_INPUT = "near-repeat areas"
NEAR_EXCLUDE = frozenset({"China coastal"})   # regions (baserates.region) where near-repeat calls added more wrong calls than right
WHY_NEAR = "the areas overlap earlier launches' areas but are not the same, and such calls are right less often"
CONFIDENCE = {"1": "low", "2+": "moderate"}   # one earlier launch is one example, whatever the rate
WHY_CONFIDENCE = {"low": "it rests on a single earlier launch", "moderate": "two or more earlier launches agree"}
# Programmes (programs.PROGRAMMES) that gather unrelated payloads under a state, a customer or a kind of mission.
HEADINGS = frozenset({
    "Reentry or landing", "Rideshare", "Test flight", "Missile test", P.ASAT_NAMED, P.ASAT_CONFIRMED,
    P.ASAT_REPORTED, "Hypersonic test (HASTE)",
    "Chinese commercial", "Chinese technology", "Chinese science", "Russian Earth observation", "Russian communications",
    "Russian science", "Other military", "NRO / US national security", "US Space Force", "Crewed (US)",
    "Station cargo (US, Japan)", "Weather (other)", "Earth observation (other)", "Communications (other)",
    "Science (other)", "Technology (other)", P.PLA_OWNED})


def series_of(rec: dict) -> str | None:
    """The launch's payload series: its first programme with a name of its own, None where it has none."""
    return next((p for p in rec.get("programmes") or [] if p not in HEADINGS), None)


def flew(rec: dict) -> str | None:
    """What a launch carried, for a count or a score: its series, else the heading it stands under, None where its
    payload is not known."""
    return series_of(rec) or (payloads.series(rec) if payloads.known(rec) else None)


# ---------- the same area ----------

def _corners(ring: list) -> list[tuple[float, float]]:
    return [(p[0], p[1]) for p in (ring[:-1] if len(ring) > 1 and ring[0] == ring[-1] else ring)]


def _gap(a: list, b: list, stop: float) -> float:
    """The farthest any corner of either ring lies from the nearest corner of the other, NM; inf once past `stop`."""
    worst = 0.0
    for one, two in ((a, b), (b, a)):
        for x, y in one:
            k = math.cos(math.radians(y))
            d = min(60 * math.hypot(y - v, ((x - u + 540) % 360 - 180) * k) for u, v in two)
            if d > stop:
                return math.inf
            worst = max(worst, d)
    return worst


def same(a: list, b: list, tol: float = TOL_NM) -> bool:
    # A hair over a minute of arc passes: 107.55 and 107.56667 degrees differ by one minute and a rounding error.
    return _gap(_corners(a), _corners(b), tol + 0.05) <= tol + 0.05


def rings(rec: dict, charted: dict) -> list[list]:
    """Every closure area a History record carries farther than NEAR_PAD_NM from its pad, its charted notices' too."""
    out = [r for key in payloads.NOTICE_KEYS for n in rec.get(key) or [] for r in payloads._rings(n)]
    for hid in rec.get("chart") or []:
        out += [a["ring"] for a in (charted.get(hid) or {}).get("areas") or [] if a.get("ring")]
    return [r for r in out if r and len(r) >= 3 and _far(rec.get("pad"), r)]


def _far(pad, ring: list) -> bool:
    if not pad:
        return False
    la, lo = notam.centroid(ring)
    return notam.haversine_nm(pad[1], pad[0], la, lo) > NEAR_PAD_NM


def index(records: list[dict], charted: dict) -> list[tuple[dict, list[list]]]:
    """The flown orbital launches that carry an area away from their pad, in time order, with those areas."""
    out = []
    for r in payloads._past(records, None):
        rs = rings(r, charted) if r.get("pad") else []
        if rs:
            out.append((r, rs))
    return out


def earlier(pad, areas: list[list], before: str, flown: list[tuple[dict, list[list]]], tol: float = TOL_NM) -> list[tuple]:
    """[(launch, [which of `areas` it used])] of the launches flown before `before` from within SITE_NM of `pad`."""
    out = []
    for r, rs in flown:
        if r["time"] >= before:
            break
        if notam.haversine_nm(pad[1], pad[0], r["pad"][1], r["pad"][0]) > SITE_NM:
            continue
        hit = [i for i, a in enumerate(areas) if any(same(a, b, tol) for b in rs)]
        if hit:
            out.append((r, hit))
    return out


def near(pad, areas: list[list], before: str, flown: list[tuple[dict, list[list]]], t: float = NEAR_IOU) -> list[tuple]:
    """[(launch, {which of `areas` it overlaps: IoU})] of the launches flown before `before` from within SITE_NM of
    `pad` whose areas overlap one of `areas` by `t` or more (overlap.iou) and repeat none of them (same())."""
    out = []
    for r, rs in flown:
        if r["time"] >= before:
            break
        if notam.haversine_nm(pad[1], pad[0], r["pad"][1], r["pad"][0]) > SITE_NM:
            continue
        if any(same(a, b) for a in areas for b in rs):
            continue
        best = {}
        for i, a in enumerate(areas):
            v = max(overlap.iou(a, b) for b in rs)
            if v >= t:
                best[i] = v
        if best:
            out.append((r, best))
    return out


# ---------- the calls ----------

NOT_USED = "no earlier launch used this area"

def group(n: int) -> str:
    return "1" if n == 1 else "2+"


def _call(value: str, donors: list[dict], cal: dict | None) -> dict:
    g = group(len(donors))
    c = ((cal or {}).get("groups") or {}).get(g) or {}
    if (c.get("n") or 0) < MIN_CASES:
        return nocall.none(nocall.UNKNOWN, "too few past cases to give a probability")
    return {"made": True, "value": value, "p": c["rate"], "lo": c["lo"], "hi": c["hi"], "right": c["k"], "cases": c["n"],
            "shared_by": len(donors), "confidence": CONFIDENCE[g], "inputs": [INPUT]}


def _mix(names: list[str]) -> str:
    return ", ".join(f"{k} {n}" for k, n in sorted(Counter(names).items(), key=lambda kv: (-kv[1], kv[0])))


def call_series(donors: list[dict], vehicle: str | None, cal: dict | None) -> dict:
    """The payload series of a launch of `vehicle` on an area `donors` used. `cal`: calibrate()'s "payload_series"."""
    if not donors:
        return nocall.none(nocall.UNKNOWN, NOT_USED)
    mine = [d for d in donors if d.get("vehicle") == vehicle and flew(d)]
    if not mine:
        return nocall.none(nocall.UNKNOWN, "no earlier launch of this vehicle with a known payload used this area")
    names = [flew(d) for d in mine]
    if len(set(names)) > 1:
        return nocall.none(nocall.UNCLEAR, "earlier launches on this area flew different series: " + _mix(names))
    if not series_of(mine[0]):
        return nocall.none(nocall.UNKNOWN, f"earlier launches on this area flew no series with a name of its own ({names[0]})")
    return _call(names[0], mine, cal)


def call_near(hits: list[tuple], vehicle: str | None, cal: dict | None, where: str | None = None) -> dict | None:
    """The payload series from near() `hits`, by call_series()'s rule, or why none is made; None where no earlier launch
    of `vehicle` with a known payload is among them. `cal`: calibrate()'s "near_series". `where`: the site's region
    (baserates.region), none made in NEAR_EXCLUDE."""
    mine = [(d, max(w.values())) for d, w in hits if d.get("vehicle") == vehicle and flew(d)]
    if not mine:
        return None
    names = [flew(d) for d, _ in mine]
    if len(set(names)) > 1:
        return nocall.none(nocall.UNCLEAR, "earlier launches on areas overlapping this one flew different series: "
                           + _mix(names))
    if not series_of(mine[0][0]):
        return nocall.none(nocall.UNKNOWN, "earlier launches on areas overlapping this one flew no series with a name "
                                           f"of its own ({names[0]})")
    if where in NEAR_EXCLUDE:
        return nocall.none(nocall.UNKNOWN, f"areas overlapping earlier launches' make no call at sites in this region "
                                           f"({where}): tested on past launches, such calls were wrong too often")
    c = (cal or {}).get("all") or {}
    if (c.get("n") or 0) < MIN_CASES:
        return nocall.none(nocall.UNKNOWN, "too few past cases to give a probability")
    return {"made": True, "value": names[0], "p": c["rate"], "lo": c["lo"], "hi": c["hi"], "right": c["k"],
            "cases": c["n"], "shared_by": len(mine), "iou": round(max(v for _, v in mine), 2), "confidence": "low",
            "why_confidence": WHY_NEAR, "inputs": [NEAR_INPUT]}


def call_vehicle(donors: list[dict], cal: dict | None) -> dict:
    """The vehicle behind an area `donors` used. `cal`: calibrate()'s "vehicle"."""
    if not donors:
        return nocall.none(nocall.UNKNOWN, NOT_USED)
    names = [d.get("vehicle") or "?" for d in donors]
    if len(set(names)) > 1:
        return nocall.none(nocall.UNCLEAR, "earlier launches on this area flew different vehicles: " + _mix(names))
    return _call(names[0], donors, cal)


# ---------- stage drop distances (launch-1.61) ----------

DROP_MAX_NM = 1500   # farther areas are an upper stage's or follow the orbit, not a stage dropped during the climb
DROP_TOL_NM = 10     # docs/validation/vehicle-call.md
DROP_INPUT = "drop distances"
WHY_DROP = ("it rests on how far the areas lie from the pad, not on the same areas, and such calls are right less "
            "often")
NO_PRECEDENT = ("no earlier launch from this site used these areas or had closure areas at the same distances from "
                "the pad")


def drops(pad, rings: list[list]) -> list[float]:
    """How far each of `rings` lies from `pad` (centroid, NM), nearest first: those beyond NEAR_PAD_NM and within
    DROP_MAX_NM."""
    out = set()
    for ring in rings:
        la, lo = notam.centroid(ring)
        d = notam.haversine_nm(pad[1], pad[0], la, lo)
        if NEAR_PAD_NM < d <= DROP_MAX_NM:
            out.add(round(d, 1))
    return sorted(out)


def alike(a: list[float], b: list[float], tol: float = DROP_TOL_NM) -> bool:
    """Two launches' drop distances match: each distance of one lies within `tol` of a distance of the other."""
    return bool(a) and bool(b) and all(any(abs(x - y) <= tol for y in b) for x in a) \
        and all(any(abs(x - y) <= tol for x in a) for y in b)


def by_drops(pad, areas: list[list], before: str, flown: list[tuple[dict, list[list]]],
             tol: float = DROP_TOL_NM) -> list[dict]:
    """The launches flown before `before` from within SITE_NM of `pad` whose drop distances match those of `areas`."""
    mine = drops(pad, areas)
    out = []
    if not mine:
        return out
    for r, rs in flown:
        if r["time"] >= before:
            break
        if notam.haversine_nm(pad[1], pad[0], r["pad"][1], r["pad"][0]) > SITE_NM:
            continue
        if alike(mine, drops(r["pad"], rs), tol):
            out.append(r)
    return out


def call_drop(donors: list[dict], cal: dict | None) -> dict | None:
    """The vehicle from by_drops() `donors`, or why none is made; None where there are none. `cal`: calibrate()'s
    "vehicle_drop"."""
    if not donors:
        return None
    names = [d.get("vehicle") or "?" for d in donors]
    if len(set(names)) > 1:
        return nocall.none(nocall.UNCLEAR, "earlier launches with closure areas at the same distances from the pad "
                                           "flew different vehicles: " + _mix(names))
    c = (cal or {}).get("all") or {}
    if (c.get("n") or 0) < MIN_CASES:
        return nocall.none(nocall.UNKNOWN, "too few past cases to give a probability")
    return {"made": True, "value": names[0], "p": c["rate"], "lo": c["lo"], "hi": c["hi"], "right": c["k"],
            "cases": c["n"], "shared_by": len(donors), "tol_nm": DROP_TOL_NM, "confidence": "low",
            "why_confidence": WHY_DROP, "inputs": [DROP_INPUT]}


def listed_vehicle(rec: dict, rings: list[list], hits: list[tuple], flown: list[tuple[dict, list[list]]],
                   cal: dict | None) -> dict:
    """The vehicle call for the scheduled launch `rec` from its tied areas `rings`: by the earlier launches that used
    them (`hits`, earlier()'s), else by drop distances. `listed` is the schedule's vehicle; a call made says whether
    it `agrees` with it. `cal`: calibrate()'s whole result."""
    donors = [d for d, _ in hits]
    if donors:
        call = call_vehicle(donors, (cal or {}).get("vehicle"))
    else:
        call = call_drop(by_drops(rec["pad"], rings, rec.get("time") or "9999", flown), (cal or {}).get("vehicle_drop"))
        if call is None:
            call = nocall.none(nocall.UNKNOWN, NO_PRECEDENT)
    call["listed"] = rec.get("vehicle")
    if call["made"] and rec.get("vehicle"):
        call["agrees"] = call["value"] == rec["vehicle"]
    return call


def cases_drop(records: list[dict], charted: dict, tol: float = DROP_TOL_NM, flown: list | None = None) -> list[dict]:
    """One row for each flown launch no earlier launch shares an area with and by_drops() finds earlier launches for:
    {said, right, shared_by, agree} under `vehicle`, as cases() gives them."""
    flown = index(records, charted) if flown is None else flown
    out = []
    for r, rs in flown:
        if not r.get("vehicle") or earlier(r["pad"], rs, r["time"], flown):
            continue
        cnt = Counter(d.get("vehicle") or "?" for d in by_drops(r["pad"], rs, r["time"], flown, tol))
        if not cnt:
            continue
        top = min(cnt, key=lambda k: (-cnt[k], k))
        out.append({"id": r["id"], "time": r["time"], "site": r.get("site"), "country": r.get("actor"),
                    "label": r.get("label"), "vehicle_flown": r["vehicle"],
                    "vehicle": {"said": top, "right": top == r["vehicle"], "shared_by": sum(cnt.values()),
                                "agree": len(cnt) == 1, "named": True}})
    return out


# ---------- calibration: each past launch read from the launches before it ----------

def cases(records: list[dict], charted: dict, tol: float = TOL_NM) -> list[dict]:
    """One row for each flown launch with an area an earlier launch used: what each call would have said and what
    flew. `series` and `vehicle`: {said, right, shared_by, agree}, None where nothing could be read."""
    flown = index(records, charted)
    out = []
    for r, rs in flown:
        donors = [d for d, _ in earlier(r["pad"], rs, r["time"], flown, tol)]
        if not donors:
            continue
        row = {"id": r["id"], "time": r["time"], "site": r.get("site"), "country": r.get("actor"), "label": r.get("label"),
               "vehicle_flown": r.get("vehicle"), "series_flown": flew(r)}
        for key, pool, name in (("vehicle", donors, lambda d: d.get("vehicle") or "?"),
                                ("series", [d for d in donors if d.get("vehicle") == r.get("vehicle") and flew(d)], flew)):
            actual = row[key + "_flown"]
            cnt = Counter(name(d) for d in pool)
            if not cnt or not actual:
                row[key] = None
                continue
            top = min(cnt, key=lambda k: (-cnt[k], k))
            row[key] = {"said": top, "right": top == actual, "shared_by": len(pool), "agree": len(cnt) == 1,
                        "named": key == "vehicle" or any(top == series_of(d) for d in pool)}
        out.append(row)
    return out


def cases_near(records: list[dict], charted: dict, t: float = NEAR_IOU, flown: list | None = None) -> list[dict]:
    """One row for each flown launch on which no earlier launch of its vehicle with a known payload used the same area,
    and one did use an area overlapping it by `t` or more: what call_near() would have said and what flew. `series`:
    {said, right, shared_by, agree, named, iou}."""
    flown = index(records, charted) if flown is None else flown
    out = []
    for r, rs in flown:
        actual = flew(r)
        if not actual:
            continue
        exact = [d for d, _ in earlier(r["pad"], rs, r["time"], flown) if d.get("vehicle") == r.get("vehicle") and flew(d)]
        if exact:
            continue
        pool = [(d, max(w.values())) for d, w in near(r["pad"], rs, r["time"], flown, t) if d.get("vehicle") == r.get("vehicle") and flew(d)]
        if not pool:
            continue
        cnt = Counter(flew(d) for d, _ in pool)
        top = min(cnt, key=lambda k: (-cnt[k], k))
        out.append({"id": r["id"], "time": r["time"], "site": r.get("site"), "country": r.get("actor"),
                    "label": r.get("label"), "vehicle_flown": r.get("vehicle"), "series_flown": actual,
                    "series": {"said": top, "right": top == actual, "shared_by": len(pool), "agree": len(cnt) == 1,
                               "named": any(top == series_of(d) for d, _ in pool), "iou": max(v for _, v in pool)}})
    return out


def called(rows: list[dict], key: str) -> list[dict]:
    return [r for r in rows if r.get(key) and r[key]["agree"] and r[key]["named"]]


def _rate(rows: list[dict], key: str) -> dict:
    n, k = len(rows), sum(1 for r in rows if r[key]["right"])
    lo, hi = payloads.clopper_pearson(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 2) if n else None, "lo": round(lo, 2), "hi": round(hi, 2)}


def calibrate(records: list[dict], charted: dict) -> dict:
    """history/repeat_cal.json: how often each call was right on past launches, by how many earlier launches shared
    the area."""
    rows = cases(records, charted)
    out = {}
    for name, key in (("payload_series", "series"), ("vehicle", "vehicle")):
        by = defaultdict(list)
        for r in called(rows, key):
            by[group(r[key]["shared_by"])].append(r)
        out[name] = {"groups": {g: _rate(by[g], key) for g in sorted(by)}, "all": _rate(called(rows, key), key)}
    from .baserates import region
    near_rows = [x for x in called(cases_near(records, charted), "series")
                 if region(x["country"], x["site"]) not in NEAR_EXCLUDE]
    out["near_series"] = {"iou": NEAR_IOU, "all": _rate(near_rows, "series")}
    out["vehicle_drop"] = {"tol_nm": DROP_TOL_NM, "max_nm": DROP_MAX_NM,
                           "all": _rate(called(cases_drop(records, charted), "vehicle"), "vehicle")}
    return out


# ---------- scheduled launches ----------

LIST_N = 12     # the newest earlier launches listed for an area; `n` counts them all


def _brief(r: dict) -> dict:
    return {"id": r["id"], "time": r["time"], "vehicle": r.get("vehicle"), "series": flew(r),
            "payload": r.get("flight") or r.get("payload"), "inc": r.get("inc")}


def _repeats(hits: list[tuple], names: list[str]) -> list[dict]:
    """[{area, n, launches}] of earlier()'s `hits`, `names` being the areas' names: newest launch first."""
    by: dict[str, dict] = {}
    for d, which in hits:
        for name in {names[i] for i in which}:
            by.setdefault(name, {})[d["id"]] = d
    return [{"area": name, "n": len(ds), "launches": [_brief(d) for d in list(ds.values())[::-1][:LIST_N]]}
            for name, ds in sorted(by.items())]


NO_AREA = "no closure area away from its pad is tied to it"


def attach(records: list[dict], charted: dict, areas: list[dict], cal: dict | None) -> int:
    """Each upcoming orbital launch gains `call.payload_series` (call_series(), or why none is made), `call.vehicle`
    where an area is tied to it (listed_vehicle()) and, where an area
    tied to it repeats an earlier launch's, `live.repeats`: [{area, n, launches}], newest launch first. Tied: on the
    launch's path, or matched in time and place (TIED); an area that only shares the hours says nothing of it. Any
    other upcoming launch (a suborbital one, or one with no pad) gets no call, and the reason.
    Returns how many launches have a repeated area."""
    flown, done = None, 0
    for r in records:
        if r.get("status") != "upcoming":
            continue
        if r.get("kind") != P.ORBITAL or not r.get("pad"):
            r["call"] = {"payload_series": (
                nocall.none(nocall.NO_USE, nocall.NO_ORBIT) if nocall.suborbital(r.get("kind")) else
                nocall.none(nocall.UNKNOWN, nocall.NO_PAD if not r.get("pad") else "the kind of launch is not known"))}
            continue
        flown = index(records, charted) if flown is None else flown
        tied = []
        for c in (r.get("live") or {}).get("closures") or []:
            a = areas[c["i"]] if isinstance(c.get("i"), int) and 0 <= c["i"] < len(areas) else None
            if a and a.get("ring") and _far(r["pad"], a["ring"]) and (c.get("role") == "path" or c.get("level") in TIED):
                tied.append((c.get("area"), a["ring"]))
        if not tied:
            rows = (r.get("live") or {}).get("closures") or []
            out_yet = any(c.get("level") in TIED or (c.get("nm") or 0) <= NOTICE_NM for c in rows)
            r["call"] = {"payload_series": nocall.none(nocall.UNKNOWN, NO_AREA) if out_yet else
                         nocall.none(nocall.WAITING, nocall.NO_NOTICE)}
            continue
        hits = earlier(r["pad"], [ring for _, ring in tied], r.get("time") or "9999", flown)
        call = call_series([d for d, _ in hits], r.get("vehicle"), (cal or {}).get("payload_series"))
        reps = _repeats(hits, [name for name, _ in tied])
        if call["made"]:
            call["areas"] = [x["area"] for x in reps]
        elif not any(d.get("vehicle") == r.get("vehicle") and flew(d) for d, _ in hits):
            close = near(r["pad"], [ring for _, ring in tied], r.get("time") or "9999", flown)
            from .baserates import region
            got = call_near(close, r.get("vehicle"), (cal or {}).get("near_series"), region(r.get("actor"), r.get("site")))
            if got is not None:
                call = got
                nears = _nears(close, [name for name, _ in tied], r.get("vehicle"))
                if call["made"]:
                    call["areas"] = [x["area"] for x in nears]
                r.setdefault("live", {})["near"] = nears
        r["call"] = {"payload_series": call,
                     "vehicle": listed_vehicle(r, [ring for _, ring in tied], hits, flown, cal)}
        if reps:
            r.setdefault("live", {})["repeats"] = reps
            done += 1
    return done


def _nears(close: list[tuple], names: list[str], vehicle: str | None) -> list[dict]:
    """[{area, iou, n, launches}] of near()'s hits of `vehicle`, `names` being the areas' names: newest launch first."""
    by: dict[str, dict] = {}
    for d, which in close:
        if d.get("vehicle") != vehicle or not flew(d):
            continue
        for i, v in which.items():
            x = by.setdefault(names[i], {"iou": 0.0, "ds": {}})
            x["ds"][d["id"]] = d
            x["iou"] = max(x["iou"], v)
    return [{"area": name, "iou": round(x["iou"], 2), "n": len(x["ds"]),
             "launches": [_brief(d) for d in list(x["ds"].values())[::-1][:LIST_N]]} for name, x in sorted(by.items())]


# Listing types that do not name what flies: a test flight, a military launch named by its mission, no payload at all.
UNNAMED = frozenset({payloads.UNKNOWN, "Test flight", "Military / intelligence", "Not classified",
                     "Missile / suborbital test", "Reentry / landing"})
LISTED = "the schedule names the payload, so Launch makes no call of its own"


def listed_payload(rec: dict) -> str | None:
    """What the launch schedule says an upcoming launch carries, where it names it: the series it gives (series_of()),
    else its payload's name. None for a listing that names none (UNNAMED). A listing's own question mark is kept."""
    name = series_of(rec)
    if not name and rec.get("mtype") not in UNNAMED and (rec.get("payload") or "").strip():
        name = rec["payload"].strip()
    if name and "?" in (rec.get("payload") or "") and "?" not in name:
        name += " (with a question mark in the listing)"
    return name


def attach_listed(records: list[dict]) -> int:
    """Each upcoming launch with no payload call made whose listing names the payload (listed_payload()) says so: state
    "schedule" and `listed`, in place of "no earlier launch used this area" or "waiting". A call made stands, and so
    does "does not apply". Run after repeats.attach() and claimcall.attach(). Returns how many were changed."""
    done = 0
    for r in records:
        if r.get("status") != "upcoming":
            continue
        c = (r.get("call") or {}).get("payload_series") or {}
        if c.get("made") or c.get("state") == nocall.NO_USE:
            continue
        name = listed_payload(r)
        if name:
            r.setdefault("call", {})["payload_series"] = {**nocall.none(nocall.SCHEDULE, LISTED), "listed": name}
            done += 1
    return done


# ---------- closures with no listed launch ----------

def attach_unlisted(rows: list[dict], records: list[dict], charted: dict, areas: list[dict], sites: dict,
                    cal: dict | None) -> int:
    """Each row of unlisted.closures() gains `call.vehicle` (call_vehicle(), or why none is made) and, where an area of
    its notices repeats an earlier launch's, `repeats` as attach() gives them. `sites`: launch/timing.py's, for the
    site's pad. Returns how many rows have a repeated area."""
    flown, done = None, 0
    for u in rows:
        if not u.get("site"):   # its areas fit no one launch site (unlisted.py): no vehicle call
            u["call"] = {"vehicle": nocall.none(nocall.UNCLEAR, "the closure's site is unclear")}
            continue
        pad = u.get("pad") or (sites.get(u["site"]) or {}).get("pad")
        keys = {n["key"] for n in u["notices"]}
        mine = [a for a in areas if (a.get("key") or a.get("id")) in keys and a.get("ring") and _far(pad, a["ring"])]
        if not mine:
            u["call"] = {"vehicle": nocall.none(
                nocall.UNKNOWN, f"no area of the closure lies more than {NEAR_PAD_NM:g} NM from the site's pad")}
            continue
        flown = index(records, charted) if flown is None else flown
        hits = earlier(pad, [a["ring"] for a in mine], u["start"], flown)
        call = call_vehicle([d for d, _ in hits], (cal or {}).get("vehicle"))
        reps = _repeats(hits, [a.get("key") or a.get("id") for a in mine])
        if call["made"]:
            call["areas"] = [x["area"] for x in reps]
        u["call"] = {"vehicle": call}
        if reps:
            u["repeats"] = reps
            done += 1
    return done


def _said(reps: list[dict], whose: str) -> str:
    """The repeated areas and the launches that used them, as a sentence. `whose`: "Its closure area"."""
    ds = {d["id"]: d for x in reps for d in x["launches"]}
    n = max(len(ds), *(x["n"] for x in reps))
    new = sorted(ds.values(), key=lambda d: d["time"], reverse=True)
    named_ = "; ".join(f"{d['vehicle']} on {d['time'][:10]} ({d['payload'] or d['series'] or 'payload not known'})" for d in new[:3])
    many = len(reps) > 1
    return (f"{whose}{'s' if many else ''} {', '.join(x['area'] for x in reps)} repeat{'' if many else 's'} "
            f"{'areas' if many else 'the area'} of {n} earlier launch{'es' if n != 1 else ''} from this site: {named_}"
            + (f"; and {n - 3} more" if n > 3 else "") + ".")


def _odds(c: dict) -> tuple[str, str]:
    """A call's likelihood in words with its number, and the sentences that say where the number comes from and how
    far to trust it (confidence in a sentence of its own). site_src/livecard.js says the same."""
    pct = f"{round(100 * c['p'])}%"
    return (f"{c['value']} is {term_for(c['p'])['term'].lower()} ({pct} chance)",
            f" The {pct} is how often this rule was right when tested on past launches: {c['right']} of {c['cases']}. "
            f"Confidence: {c['confidence']}, because {c.get('why_confidence') or WHY_CONFIDENCE[c['confidence']]}.")


def _said_near(nears: list[dict]) -> str:
    """The areas that overlap earlier launches' areas, and those launches, as a sentence."""
    ds = {d["id"]: d for x in nears for d in x["launches"]}
    n = max(len(ds), *(x["n"] for x in nears))
    new = sorted(ds.values(), key=lambda d: d["time"], reverse=True)
    named_ = "; ".join(f"{d['vehicle']} on {d['time'][:10]} ({d['payload'] or d['series'] or 'payload not known'})" for d in new[:3])
    many = len(nears) > 1
    best = max(x["iou"] for x in nears)
    return (f"No earlier launch of this vehicle used the same area, but its closure area{'s' if many else ''} "
            f"{', '.join(x['area'] for x in nears)} overlap{'' if many else 's'} the area of {n} earlier launch"
            f"{'es' if n != 1 else ''} of it from this site by up to {round(100 * best)}% (intersection over union): "
            + named_ + (f"; and {n - 3} more" if n > 3 else "") + ".")


def words(r: dict) -> str:
    """The launch's repeated areas and its call as sentences, "" where no area repeats."""
    reps = (r.get("live") or {}).get("repeats") or []
    c = (r.get("call") or {}).get("payload_series") or {}
    from . import baserates
    alt = baserates.alternatives(c)
    if c.get("made") and baserates.INPUT in (c.get("inputs") or []):   # from base rates (launch/baserates.py)
        return " ".join(x for x in ((_said(reps, "Its closure area") if reps else ""), baserates.words(c), alt) if x)
    if NEAR_INPUT in (c.get("inputs") or []) or (not c.get("made") and not reps and (r.get("live") or {}).get("near")):
        nears = (r.get("live") or {}).get("near") or []
        out = _said_near(nears) if nears else ""
        if c.get("made"):
            call, basis = _odds(c)
            out += f" From that alone, payload series {call}.{basis}"
        elif c.get("why"):
            out += " " + nocall.say("Payload series", c)
        return " ".join(x for x in (out.strip(), alt) if x)
    if c.get("made") and INPUT not in (c.get("inputs") or []):   # from public claims (launch/claimcall.py)
        from . import claimcall
        return " ".join(x for x in ((_said(reps, "Its closure area") if reps else ""), claimcall.words(c), alt) if x)
    if not reps:
        return alt
    out = _said(reps, "Its closure area")
    if c.get("made"):
        call, basis = _odds(c)
        out += f" From that alone, payload series {call}.{basis}"
    elif c.get("why"):
        out += " " + nocall.say("Payload series", c)
    return out + (" " + alt if alt else "")


def words_unlisted(u: dict) -> str:
    """A closure row's repeated areas and its vehicle call as sentences, "" where the row carries no call."""
    c = (u.get("call") or {}).get("vehicle")
    if not c:
        return ""
    out = _said(u["repeats"], "Closure area") + " " if u.get("repeats") else ""
    if c.get("made"):
        call, basis = _odds(c)
        return out + f"From that alone, if a launch flies, vehicle {call}.{basis}"
    return out + nocall.say("Vehicle", c)
