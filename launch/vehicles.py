"""Reference rates for the vehicle behind a closure with no listing (unlisted.py), private: never published.

For each row of the snapshot's `unlisted` list, the past orbital launches in the History list from the row's site
(the site's name, or a pad within payloads.SITE_NM of the site's pad) form the reference class, ranked by vehicle. It
is narrowed as payloads.py narrows a payload class, and every step is kept with its own count:

1. inclination: the past launches whose GCAT inclination lies within payloads.INC_TOL of the inclination the row's
   farthest area beyond payloads.NEAR_PAD_NM implies (the bearing from the pad, corrected by incbias);
2. closure signature: of those, the past launches with a notice area within payloads.SIG_NM of one of the row's areas
   beyond payloads.NEAR_PAD_NM.

Each step counts the vehicles, each with a 95% Clopper-Pearson range. The forecast (`mix`, vehicles-0.2, 23 Dec 2026) is
one set of rates from all of them. The site's launches count exp(-age / payloads.TAU_YEARS) each, with OTHER_W of a
launch kept for a vehicle new to the site. At China's inland and coastal sites (NARROW) the launches of each narrower
step are added to those rates, which stand for K_INC and K_SIG launches: the fewer launches a step has, the nearer the
rates stay to the wider step's. Elsewhere narrowing gained nothing and is not used.

Back-test (docs/validation/vehicle-rates.md; each launch read from earlier ones alone; the four settings fixed on
launches before 2023): on the launches since, mean Brier 0.566 against 0.630 for the narrowest step's plain counts
(vehicles-0.1) and 0.675 for the site alone. The rates are near what happened where they are 30% or more, too high
under that, and far too high at Xichang, so they stay private.

What the counts cannot show: a closure with no listing may be no launch at all (a test, a cancelled or a missile
closure); a new vehicle at a site has no history; launches of one vehicle come in campaigns, so the ranges are too
narrow. These are counts of what flew before, not a forecast of what flies next.

Scoring (`score`): each run appends the forecast's rates to an append-only ledger, once per change. When a
launch in the History list has flown from the row's site inside the row's window (an hour before it opens to its
end), the last forecast made before that launch is scored once: whether the top vehicle was right, and the
multi-class Brier score. A row no launch flies in is never scored (it says nothing of the vehicle). Never pruned.
"""
from __future__ import annotations

import math
from collections import Counter
from datetime import datetime, timedelta

from . import baserates, history, incbias, notam, payloads

METHOD = "vehicles-0.2"
BEFORE_H = 1
NARROW = ("China inland", "China coastal")   # regions (baserates.region) where the narrower steps count
OTHER_W = 0.5     # launches' weight kept for a vehicle that never flew from the site
K_INC = 4.0       # launches the site's rates stand for against the inclination step's own
K_SIG = 0.5       # and the inclination step's rates against the closure signature step's


def _dt(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
    except (ValueError, AttributeError):
        return None


def site_pad(site: str, past: list[dict]):
    """The row's pad: the most common [lon, lat] (rounded) of past launches from the site, else None."""
    pads = Counter(tuple(round(x, 3) for x in r["pad"][:2]) for r in past if r.get("site") == site and r.get("pad"))
    return list(pads.most_common(1)[0][0]) if pads else None


def mix(site: list[tuple], narrower: list[list[tuple]], region: str, other_w: float = OTHER_W,
        ks: tuple = (K_INC, K_SIG), tau: float | None = payloads.TAU_YEARS) -> tuple[dict[str, float], float]:
    """({vehicle: rate}, the rate of a vehicle new to the site) from past launches as (vehicle, age in years) pairs: the
    site's, then the inclination step's and the signature step's, as far as there are any. They sum to 1."""
    def weights(pool):
        w: dict[str, float] = {}
        for v, age in pool:
            w[v] = w.get(v, 0.0) + (math.exp(-age / tau) if tau else 1.0)
        return w
    w = weights(site)
    tot = sum(w.values()) + other_w
    if not tot:
        return {}, 1.0
    p, other = {k: v / tot for k, v in w.items()}, other_w / tot
    for pool, k in zip(narrower if region in NARROW else [], ks):
        if pool:
            w = weights(pool)
            tot = sum(w.values()) + k
            p, other = {v: (w.get(v, 0.0) + k * x) / tot for v, x in p.items()}, k * other / tot
    return p, other


def brier(probs: dict, other: float, actual: str) -> float:
    """The multi-class Brier score, a vehicle new to the site being one class of its own."""
    return sum((p - (k == actual)) ** 2 for k, p in probs.items()) + (other - (actual not in probs)) ** 2


def _step(name: str, recs: list[dict], basis: str) -> dict:
    n = len(recs)
    return {"step": name, "basis": basis, "n": n, "used": n >= payloads.MIN_N,
            "vehicles": payloads._rate_rows(Counter(r.get("vehicle") or "?" for r in recs), n) if n else [],
            "last": [{"time": r["time"][:10], "id": r["id"], "vehicle": r.get("vehicle"), "inc": r.get("inc")}
                     for r in recs[-payloads.LAST_N:]][::-1]}


def rates_for(row: dict, records: list[dict], areas_by_key: dict, charted: dict, bias) -> dict:
    t0 = _dt(row.get("start"))
    past = payloads._past(records, t0)
    pad = site_pad(row.get("site"), past)
    me = {"site": row.get("site"), "pad": pad}
    site = [r for r in past if r.get("site") == row.get("site") or (pad and payloads._same_site(r, me))]
    steps = [_step("site", site, f"orbital launches from {row.get('site')} (or a pad within {payloads.SITE_NM} NM) "
                                 "in the History list")]
    rings = [a["ring"] for n in row.get("notices") or [] for a in areas_by_key.get(n["key"], [])
             if a.get("ring") and len(a["ring"]) >= 3]
    far = []
    if pad:
        for ring in rings:
            la, lo = notam.centroid(ring)
            d = notam.haversine_nm(pad[1], pad[0], la, lo)
            if d > payloads.NEAR_PAD_NM and (la, lo) not in [c for _, c in far]:
                far.append((d, (la, lo)))
    implied, narrower = None, []
    if far:
        d, c = max(far)
        az = history.bearing(pad[1], pad[0], c[0], c[1])
        inc, k = incbias.implied(pad[1], pad[0], az, bias)
        implied = {"inc": inc, "distance_nm": round(d), "basis": incbias.basis(k)}
        near = [r for r in site if r.get("inc") is not None and abs(r["inc"] - inc) <= payloads.INC_TOL]
        steps.append(_step("inclination", near, f"of those, GCAT inclination within {payloads.INC_TOL:g} degrees of "
                                                f"{inc:g} (implied by the farthest area, {round(d)} NM out)"))
        narrower.append(near)
        if len(near) >= payloads.MIN_N:
            tc = [c for _, c in far]
            sig = [r for r in near if payloads._near_any(payloads.centres(r, charted), tc)]
            narrower.append(sig)
            steps.append(_step("closure signature", sig, f"of those, a past notice area within {payloads.SIG_NM} NM "
                                                         f"of one of this row's {len(tc)} areas beyond "
                                                         f"{payloads.NEAR_PAD_NM} NM"))
    region = baserates.region(site[-1].get("actor"), row.get("site")) if site else None
    pairs = [[(r.get("vehicle") or "?", (t0 - _dt(r["time"])).total_seconds() / payloads.YEAR_S) for r in pool]
             for pool in [site, *narrower]] if t0 else [[]]
    probs, other = mix(pairs[0], pairs[1:], region)
    # The narrowest step that had launches to add: what the forecast rests on.
    last = max((i for i, pool in enumerate(pairs) if pool and (i == 0 or region in NARROW)), default=None)
    return {"row": row["id"], "site": row.get("site"), "start": row.get("start"), "end": row.get("end"),
            "notices": [n["key"] for n in row.get("notices") or []], "implied_inclination": implied,
            "steps": steps, "region": region, "forecast_step": steps[last]["step"] if last is not None else None,
            "forecast": {"other": round(other, 4), "vehicles": [{"class": k, "rate": round(v, 4)} for k, v in sorted(
                probs.items(), key=lambda kv: (-kv[1], kv[0]))]} if probs else None}


def build(snap: dict, records: list[dict], charted: dict, bias) -> list[dict]:
    by_key: dict = {}
    for a in snap.get("areas") or []:
        by_key.setdefault(a.get("key") or a.get("id"), []).append(a)
    return [rates_for(r, records, by_key, charted, bias) for r in sorted(snap.get("unlisted") or [],
                                                                         key=lambda r: r.get("start") or "")]


def forecast_entry(res: dict, at: str) -> dict | None:
    s = next((x for x in res["steps"] if x["step"] == res["forecast_step"]), None)
    f = res.get("forecast")
    if not s or not f:
        return None
    return {"kind": "forecast", "at": at, "method": METHOD, "row": res["row"], "site": res["site"],
            "window": [res["start"], res["end"]], "step": s["step"], "n": s["n"],
            "probs": {x["class"]: x["rate"] for x in f["vehicles"]}, "other": f["other"],
            "top": f["vehicles"][0]["class"]}


def score(ledger: list[dict], results: list[dict], records: list[dict], at: str) -> list[dict]:
    """New ledger lines: a forecast for each row whose rates changed since its last forecast, and an outcome for each
    forecast row a launch from its site has flown in, scored once."""
    new, last = [], {}
    for e in ledger:
        if e.get("kind") == "forecast":
            last[e["row"]] = e
    for res in results:
        f = forecast_entry(res, at)
        if not f:
            continue
        prev = last.get(f["row"])
        if not prev or (prev["probs"], prev["step"], prev["n"], prev["window"]) != (f["probs"], f["step"], f["n"],
                                                                                   f["window"]):
            new.append(f)
            last[f["row"]] = f
    scored = {e["row"] for e in ledger if e.get("kind") == "outcome"}
    launched = [r for r in records if r.get("status") == "launched" and r.get("vehicle") and _dt(r.get("time"))]
    forecasts = [e for e in ledger + new if e.get("kind") == "forecast"]
    for row in sorted({e["row"] for e in forecasts} - scored):
        mine = [e for e in forecasts if e["row"] == row]
        w = mine[-1]["window"]
        s, e_ = _dt(w[0]), _dt(w[1])
        flew = [r for r in launched if r.get("site") == mine[-1]["site"]
                and s - timedelta(hours=BEFORE_H) <= _dt(r["time"]) <= e_]
        if not flew:
            continue
        r = min(flew, key=lambda x: x["time"])
        before = [x for x in mine if _dt(x["at"]) < _dt(r["time"])]
        if not before:
            continue
        f = max(before, key=lambda x: x["at"])
        actual = r["vehicle"]
        new.append({"kind": "outcome", "at": at, "method": f["method"], "row": row, "launch": r.get("id"),
                    "time": r.get("time"), "actual": actual, "forecast_at": f["at"], "top": f["top"],
                    "top_right": f["top"] == actual, "p_actual": f["probs"].get(actual, 0.0),
                    "brier": round(brier(f["probs"], f.get("other", 0.0), actual), 4)})
        scored.add(row)
    return new
