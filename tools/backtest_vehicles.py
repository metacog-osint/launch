"""Back-test of the vehicle rates for a closure with no listing (launch/vehicles.py mix), each flown launch read from the
launches before it.

Reads stored copies only, makes no request: the site's data/launches.json and history/history.json. Prints the tables of
docs/validation/vehicle-rates.md as Markdown.

    python tools/backtest_vehicles.py --launches DIR/launches.json [--grid]

The four settings (vehicles.OTHER_W, K_INC, K_SIG and the recency weight on the narrower steps) are chosen on launches
before FIT_END alone (--grid prints the search, coarse steps); every other table is on launches from FIT_END. The inclination
correction (launch/incbias.py) is rebuilt for each launch from the launches before it. Four sets of rates are compared:
  mixed          vehicles.mix, as the forecast makes it
  site           the same, the narrower steps left out
  site, counts   the site's launches counted alike, no share kept for a new vehicle
  narrowest      the plain counts of the narrowest step with payloads.MIN_N launches (vehicles-0.1)
The Brier score counts a vehicle new to the site as one class of its own (vehicles.brier).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import backtest as T  # noqa: E402
from backtest_baserates import BANDS, FIT_END, boot, pct, table  # noqa: E402
from launch import baserates, history, incbias, payloads as P, vehicles as V  # noqa: E402

GRID_OTHER = (0.0, 0.1, 0.25, 0.5, 1.0, 2.0)
GRID_K = (0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0)
MODELS = ("mixed", "site", "site, counts", "narrowest")


def cases(recs: list[dict], charted: dict) -> list[dict]:
    past = P._past(recs, None)
    cc = T._centres_cache(past, charted)
    bias = sorted((r["time"], s) for r in recs if r.get("status") == "launched" and (s := incbias.sample(r)))
    rows = []
    for r in past:
        if len(r.get("pad") or []) < 2 or not cc[r["id"]]:
            continue
        site = [p for p in past if p["time"] < r["time"] and P._same_site(p, r)]
        if not site:
            continue
        far, inc = T._far(r["pad"], cc[r["id"]]), None
        if far:
            c = max(far, key=lambda x: x[0])[1]
            inc, _ = incbias.implied(r["pad"][1], r["pad"][0], history.bearing(r["pad"][1], r["pad"][0], c[0], c[1]),
                                     [s for t, s in bias if t < r["time"]])
        pools = [pool for _, pool in T._steps(site, inc, [c for _, c in far], cc, "vehicle")]
        at = P._dt(r["time"])
        rows.append({"id": r["id"], "time": r["time"], "site": r.get("site"), "actual": r.get("vehicle") or "?",
                     "region": baserates.region(r.get("actor"), r.get("site")), "aware": T.vehicle_aware(r),
                     "pools": [[(p.get("vehicle") or "?", (at - P._dt(p["time"])).total_seconds() / P.YEAR_S) for p in pool]
                               for pool in pools]})
    return rows


def rates(x: dict, model: str) -> tuple[dict, float]:
    pools = x["pools"]
    if model == "mixed":
        return V.mix(pools[0], pools[1:], x["region"])
    if model == "site":
        return V.mix(pools[0], [], x["region"])
    if model == "narrowest":
        pools = [p for p in pools if len(p) >= P.MIN_N][-1:] or pools
    return V.mix(pools[0], [], x["region"], other_w=0.0, tau=None)


def mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs)


def grid(rows: list[dict]) -> None:
    print(f"Search on the {len(rows)} launches before {FIT_END}: mean Brier, lower is better\n")
    got = sorted((mean(V.brier(*V.mix(x["pools"][0], [], "", o), x["actual"]) for x in rows), o) for o in GRID_OTHER)
    table(["share kept for a new vehicle", "mean Brier, site"], [(o, f"{b:.4f}") for b, o in got])
    cn = [x for x in rows if x["region"] in V.NARROW]
    got = []
    # The narrower steps' own recency weight: V.mix takes one tau for all steps, so ages are zeroed for "alike".
    for alike, a, b in product((False, True), GRID_K, GRID_K):
        f = (lambda p: [(v, 0.0) for v, _ in p]) if alike else (lambda p: p)
        got.append((mean(V.brier(*V.mix(x["pools"][0], [f(p) for p in x["pools"][1:]], x["region"], V.OTHER_W, (a, b)),
                                 x["actual"]) for x in cn), "alike" if alike else "recent count more", a, b))
    print(f"China inland and coastal, {len(cn)} launches, the ten best:\n")
    table(["narrower steps' launches", "K_INC", "K_SIG", "mean Brier"], [(t, a, b, f"{s:.4f}") for s, t, a, b in sorted(got)[:10]])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--launches", required=True, type=Path)
    ap.add_argument("--grid", action="store_true")
    a = ap.parse_args()
    doc = json.loads(a.launches.read_text(encoding="utf-8"))
    charted = P.charted_index(json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8")))
    rows = cases(doc["records"], charted)
    test = [x for x in rows if x["time"] >= FIT_END]
    print(f"launches.json generated {doc.get('generated_at')}; {len(rows)} launches with notice areas and an earlier launch from "
          f"the site, {len(test)} of them since {FIT_END[:4]}.\n")
    if a.grid:
        grid([x for x in rows if x["time"] < FIT_END])
    for x in test:
        x["m"] = {}
        for m in MODELS:
            p, o = rates(x, m)
            top = min(p, key=lambda k: (-p[k], k))
            x["m"][m] = {"p": p[top], "right": top == x["actual"], "brier": V.brier(p, o, x["actual"]), "new": o}
    cn = [x for x in test if x["region"] in V.NARROW]
    groups = [("all", test), ("China inland and coastal", cn)]
    groups += [(k, [x for x in test if x["region"] == k]) for k in sorted({x["region"] for x in test})]
    groups += [("all, no vehicle-aware join", [x for x in test if not x["aware"]]),
               ("China inland and coastal, no vehicle-aware join", [x for x in cn if not x["aware"]])]
    gain = lambda x, m: x["m"][m]["brier"] - x["m"]["mixed"]["brier"]   # noqa: E731
    print("### Brier score and the vehicle named first, the same launches\n")
    table(["launches", "n", *(f"Brier, {m}" for m in MODELS), *(f"first right, {m}" for m in ("mixed", "site", "narrowest")),
           "gain on site", "95% range", "gain on narrowest", "95% range"],
          [(k, len(g), *(f"{mean(x['m'][m]['brier'] for x in g):.3f}" for m in MODELS),
            *(pct(sum(x["m"][m]["right"] for x in g), len(g)) for m in ("mixed", "site", "narrowest")),
            *(c for m in ("site", "narrowest") for c in (f"{mean(gain(x, m) for x in g):+.3f}",
                                                         "{:+.3f} to {:+.3f}".format(*boot(g, lambda x: gain(x, m))))))
           for k, g in groups if len(g) >= 10])
    print("### Claimed against what happened, the vehicle named first\n")
    body = []
    for name, g in groups[:2]:
        for lo, hi in BANDS:
            line = [name, f"{lo:.0%} to {min(hi, 1):.0%}"]
            for m in ("mixed", "narrowest"):
                b = [x["m"][m] for x in g if lo <= x["m"][m]["p"] < hi]
                line += [len(b), f"{100 * mean(y['p'] for y in b):.0f}%", f"{100 * mean(y['right'] for y in b):.0f}%"] if b else [0, "", ""]
            body.append(line)
    table(["launches", "rate given", "mixed: n", "claimed", "right", "narrowest: n", "claimed", "right"], body)
    for f in ("site", "region"):
        by = defaultdict(list)
        for x in test:
            by[x[f]].append(x["m"]["mixed"])
        table([f, "n", "claimed", "right"], [(k, len(v), f"{100 * mean(y['p'] for y in v):.0f}%", f"{100 * mean(y['right'] for y in v):.0f}%")
                                             for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])) if len(v) >= 10])
    new = sum(x["actual"] not in {v for v, _ in x["pools"][0]} for x in test)
    print(f"A vehicle new to the site flew in {new} of {len(test)}; the rates kept for one add up to "
          f"{sum(x['m']['mixed']['new'] for x in test):.1f}.")


if __name__ == "__main__":
    main()
