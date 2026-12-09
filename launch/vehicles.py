"""Reference rates for the vehicle behind a closure with no listing (unlisted.py), private: never published.

For each row of the snapshot's `unlisted` list, the past orbital launches in the History list from the row's site
(the site's name, or a pad within payloads.SITE_NM of the site's pad) form the reference class, ranked by vehicle. It
is narrowed as payloads.py narrows a payload class, and every step is kept with its own count:

1. inclination: the past launches whose GCAT inclination lies within payloads.INC_TOL of the inclination the row's
   farthest area beyond payloads.NEAR_PAD_NM implies (the bearing from the pad, corrected by incbias);
2. closure signature: of those, the past launches with a notice area within payloads.SIG_NM of one of the row's areas
   beyond payloads.NEAR_PAD_NM.

A step with fewer than payloads.MIN_N launches is kept but not used. Each class counts the vehicles, each with a 95%
Clopper-Pearson range. Back-test (docs/validation/backtest.md, part C, leave one out, 852 launches): the site alone
names the vehicle first 42% and within the first three 66%; the narrowest used step 54% and 79%.

What the counts cannot show: a closure with no listing may be no launch at all (a test, a cancelled or a missile
closure); a new vehicle at a site has no history; launches of one vehicle come in campaigns, so the ranges are too
narrow. These are counts of what flew before, not a forecast of what flies next.

Scoring (`score`): each run appends the narrowest used step's rates to an append-only ledger, once per change. When a
launch in the History list has flown from the row's site inside the row's window (an hour before it opens to its
end), the last forecast made before that launch is scored once: whether the top vehicle was right, and the
multi-class Brier score. A row no launch flies in is never scored (it says nothing of the vehicle). Never pruned.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta

from . import history, incbias, notam, payloads

METHOD = "vehicles-0.1"
BEFORE_H = 1


def _dt(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
    except (ValueError, AttributeError):
        return None


def site_pad(site: str, past: list[dict]):
    """The row's pad: the most common [lon, lat] (rounded) of past launches from the site, else None."""
    pads = Counter(tuple(round(x, 3) for x in r["pad"][:2]) for r in past if r.get("site") == site and r.get("pad"))
    return list(pads.most_common(1)[0][0]) if pads else None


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
    implied = None
    if far:
        d, c = max(far)
        az = history.bearing(pad[1], pad[0], c[0], c[1])
        inc, k = incbias.implied(pad[1], pad[0], az, bias)
        implied = {"inc": inc, "distance_nm": round(d), "basis": incbias.basis(k)}
        near = [r for r in site if r.get("inc") is not None and abs(r["inc"] - inc) <= payloads.INC_TOL]
        steps.append(_step("inclination", near, f"of those, GCAT inclination within {payloads.INC_TOL:g} degrees of "
                                                f"{inc:g} (implied by the farthest area, {round(d)} NM out)"))
        if len(near) >= payloads.MIN_N:
            tc = [c for _, c in far]
            sig = [r for r in near if payloads._near_any(payloads.centres(r, charted), tc)]
            steps.append(_step("closure signature", sig, f"of those, a past notice area within {payloads.SIG_NM} NM "
                                                         f"of one of this row's {len(tc)} areas beyond "
                                                         f"{payloads.NEAR_PAD_NM} NM"))
    used = [s for s in steps if s["used"]]
    return {"row": row["id"], "site": row.get("site"), "start": row.get("start"), "end": row.get("end"),
            "notices": [n["key"] for n in row.get("notices") or []], "implied_inclination": implied,
            "steps": steps, "forecast_step": used[-1]["step"] if used else None}


def build(snap: dict, records: list[dict], charted: dict, bias) -> list[dict]:
    by_key: dict = {}
    for a in snap.get("areas") or []:
        by_key.setdefault(a.get("key") or a.get("id"), []).append(a)
    return [rates_for(r, records, by_key, charted, bias) for r in sorted(snap.get("unlisted") or [],
                                                                         key=lambda r: r.get("start") or "")]


def forecast_entry(res: dict, at: str) -> dict | None:
    s = next((x for x in res["steps"] if x["step"] == res["forecast_step"]), None)
    if not s or not s["vehicles"]:
        return None
    return {"kind": "forecast", "at": at, "method": METHOD, "row": res["row"], "site": res["site"],
            "window": [res["start"], res["end"]], "step": s["step"], "n": s["n"],
            "probs": {x["class"]: x["rate"] for x in s["vehicles"]}, "top": s["vehicles"][0]["class"]}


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
                    "brier": payloads.brier(f["probs"], actual)})
        scored.add(row)
    return new
