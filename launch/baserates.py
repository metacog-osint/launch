"""Base rates for the payload series of a scheduled launch when nothing else gives a call.

For a launch whose listing names no payload, and for which neither repeated closure areas (repeats.py) nor public
claims (claimcall.py) give a call, the series that launches of the same vehicle from the same site flew before, each
launch counted exp(-age / TAU_YEARS) as payloads.py counts them, are pulled toward the vehicle's rates from any site,
and those toward a share kept for a series that has not flown on the vehicle at all:

    p_vehicle(s) = w_vehicle(s) / (W_vehicle + A)            other_vehicle = A / (W_vehicle + A)
    p(s) = (w_site(s) + M * p_vehicle(s)) / (W_site + M)    other = M * other_vehicle / (W_site + M)

w is a series' summed weight, W the class's. A and M were chosen on flown launches before 2023 alone (the lowest mean
Brier among the settings whose every probability band of 30 or more launches was within 10 points of what flew), then
tested on the 1,069 launches since, which the choice never saw (docs/validation/base-rates.md). Plain shares said 99%
where 69% came true; these say 94% where 91% did.

Every upcoming launch with an earlier known launch of its vehicle gets `ranked`: the top RANKED series with these
probabilities and the rest as "other", beside whatever call it has, so a call shows its alternatives. A call is made
from base rates only where nothing else made one, the top series has a name of its own (not a heading such as
"Chinese commercial"), and its probability reaches the site's region's threshold in REGION_P. A region is listed only
where calls made at that threshold on launches before 2023 were right at least twice as often as wrong (5 or more
calls); `TESTED` is how such calls did on the launches since 2023, and is the record a call quotes. Elsewhere the list
is shown with no call.

What the rates cannot show: launches of one series come in batches planned together; a new series has no history;
and the vehicle and site in the schedule may change. Standard library only; no request.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone

from . import nocall, payloads, repeats
from . import programs as P

METHOD = "baserates-0.1"
TAU_YEARS = payloads.TAU_YEARS
A = 2.0          # pseudo-weight of a series new to the vehicle
M = 1.0          # pseudo-weight of the vehicle's rates from any site
RANKED = 3
OTHER = "other"
INPUT = "base rates"
# Region: the lowest threshold whose calls on launches before 2023 were right at least twice as often as wrong.
REGION_P = {"China coastal": 0.6, "China inland": 0.7, "Russia": 0.5}
# How calls at that threshold did on launches since 2023, where no repeat-area call was made: (right, made).
TESTED = {"China coastal": (14, 15), "China inland": (4, 7), "Russia": (25, 39)}
CONFIDENCE = "low"
WHY_CONFIDENCE = "it rests on what the vehicle flew from the site before, and launches of one series come in batches"
CN_SEA = ("sea", "yellow", "haiyang", "yangjiang", "rizhao", "east china")
CN_COAST = ("wenchang", "hainan")


def region(country: str | None, site: str | None) -> str:
    """China inland, coastal and sea; Russia; North Korea; Iran; US; other (as tools/backtest.py reads them)."""
    s = (site or "").lower()
    if country == "CN":
        if any(w in s for w in CN_SEA):
            return "China sea"
        if any(w in s for w in CN_COAST):
            return "China coastal"
        return "China inland"
    return {"RU": "Russia", "SU": "Russia", "KP": "North Korea", "IR": "Iran", "US": "US"}.get(country or "", "other")


def _weights(recs: list[dict], at: datetime | None) -> Counter:
    w = Counter()
    for r in recs:
        s = repeats.flew(r)
        if s:
            w[s] += payloads.weight(r, at, TAU_YEARS)
    return w


def rates(up: dict, prior: list[dict], at: datetime | None, a: float = A, m: float = M, shrink: bool = True) -> dict | None:
    """{ranked: [{series, p}], other, n_site, n_vehicle} for a launch of up's vehicle from up's site; `prior` are
    earlier launches (only those of up's vehicle with a known payload are read). None where the vehicle has none, or,
    with shrink False (the plain shares payloads.py forecasts from), none from the site."""
    veh = [r for r in prior if r.get("vehicle") == up.get("vehicle") and repeats.flew(r)]
    site = [r for r in veh if payloads._same_site(r, up)]
    if not veh or (not shrink and not site):
        return None
    wv, ws = _weights(veh, at), _weights(site, at)
    Wv, Ws = sum(wv.values()), sum(ws.values())
    if not shrink:
        p, other = {k: v / Ws for k, v in ws.items()}, 0.0
    elif not site or Ws + m <= 0:      # nothing from the site: the vehicle's rates alone
        p, other = {k: v / (Wv + a) for k, v in wv.items()}, a / (Wv + a)
    else:
        pv = {k: v / (Wv + a) for k, v in wv.items()}
        p = {k: (ws.get(k, 0.0) + m * pv.get(k, 0.0)) / (Ws + m) for k in set(wv) | set(ws)}
        other = m * (a / (Wv + a)) / (Ws + m)
    ranked = sorted(p.items(), key=lambda kv: (-kv[1], kv[0]))
    head = [{"series": k, "p": round(v, 3)} for k, v in ranked[:RANKED]]
    rest = other + sum(v for _, v in ranked[RANKED:])
    return {"ranked": head, "other": round(rest, 3), "n_site": len(site), "n_vehicle": len(veh)}


def named(series: str) -> bool:
    return series not in repeats.HEADINGS and series not in (payloads.UNKNOWN, "Not classified")


def call(res: dict | None, where: str, threshold: float | None = None) -> dict:
    """The call a rates() result supports at a site in region `where`, or why none is made. `threshold` overrides
    REGION_P (the back-test)."""
    t = threshold if threshold is not None else REGION_P.get(where)
    if not res or not res["ranked"]:
        return nocall.none(nocall.UNKNOWN, "no earlier launch of this vehicle with a known payload")
    top = res["ranked"][0]
    if t is None:
        return nocall.none(nocall.UNKNOWN, f"base rates make no call at sites in this region ({where}): tested on past "
                                           "launches, such calls were not right often enough")
    if not named(top["series"]):
        return nocall.none(nocall.UNKNOWN, f"the commonest payload for this vehicle and site is a heading, not a series "
                                           f"({top['series']})")
    if top["p"] < t:
        return nocall.none(nocall.UNCLEAR, f"no series has {t:.0%} or more from this vehicle and site's earlier launches")
    out = {"made": True, "value": top["series"], "p": top["p"], "inputs": [INPUT], "region": where,
           "confidence": CONFIDENCE, "why_confidence": WHY_CONFIDENCE,
           "n_site": res["n_site"], "n_vehicle": res["n_vehicle"]}
    if where in TESTED:
        k, n = TESTED[where]
        lo, hi = payloads.clopper_pearson(k, n)
        out.update({"right": k, "cases": n, "lo": round(lo, 2), "hi": round(hi, 2)})
    return out


def attach(records: list[dict]) -> int:
    """Each upcoming orbital launch with a pad gains `ranked` and `other` on its payload call (its alternatives), and,
    where no call was made, the base-rate call. A launch whose listing names its payload or its kind (with no call made), or with no orbit, is left as it is. Run after repeats.attach(),
    claimcall.attach() and repeats.attach_listed(). Returns how many calls were made."""
    past = [r for r in payloads._past(records, None) if repeats.flew(r)]
    done = 0
    for r in records:
        if r.get("status") != "upcoming" or r.get("kind") != P.ORBITAL or not r.get("pad"):
            continue
        have = (r.get("call") or {}).get("payload_series") or {}
        if have.get("state") in (nocall.NO_USE, nocall.SCHEDULE):   # the listing names it, or no orbit
            continue
        if not have.get("made") and r.get("mtype") not in (None, "", payloads.UNKNOWN):
            continue                    # the listing gives the kind of payload (a named military mission, say)
        at = payloads._dt(r.get("time")) or datetime.now(timezone.utc)
        res = rates(r, [p for p in past if p["time"] < (r.get("time") or "9999")], at)
        if not res:
            continue
        alt = {"ranked": res["ranked"], "other": res["other"]}
        if have.get("made"):
            r["call"]["payload_series"] = {**have, **alt}
            continue
        c = call(res, region(r.get("actor"), r.get("site")))
        if c["made"]:
            r.setdefault("call", {})["payload_series"] = {**c, **alt}
            done += 1
        else:
            r.setdefault("call", {})["payload_series"] = {**have, **alt, "base_rates": c.get("why")}
    return done


def alternatives(c: dict) -> str:
    """"Next: Yaogan 22%, Shiyan 9%; other 14%." from a call's `ranked`, its own value left out; "" where none."""
    rest = [x for x in c.get("ranked") or [] if x["series"] != c.get("value")]
    if not rest and not c.get("other"):
        return ""
    parts = ", ".join(f"{x['series']} {round(100 * x['p'])}%" for x in rest)
    lead = "Next most likely from base rates" if c.get("made") else "Base rates for this vehicle and site"
    return f"{lead}: {parts}{'; ' if parts else ''}other {round(100 * (c.get('other') or 0))}%."


def words(c: dict) -> str:
    """A base-rate call as sentences, the same as site_src/livecard.js payloadCall()."""
    pct = f"{round(100 * c['p'])}%"
    src = (f"what the vehicle's {c['n_site']} earlier launches from this site carried" if c.get("n_site") else
           f"what the vehicle's {c.get('n_vehicle')} earlier launches carried (none from this site)")
    out = (f"Payload series {c['value']} is {repeats.term_for(c['p'])['term'].lower()} ({pct} chance), from base rates: "
           f"{src}, recent ones counting more; no closure area or public claim gives a call.")
    if c.get("cases"):
        out += (f" Tested on launches since 2023, such calls at sites in this region ({c['region']}) were right "
                f"{c['right']} of {c['cases']}.")
    return out + f" Confidence: {c['confidence']}, because {c['why_confidence']}."
