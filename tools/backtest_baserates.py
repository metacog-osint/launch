"""Back-test of the base-rate payload call (launch/baserates.py): each flown launch read from the launches before it.

Reads stored copies only, makes no request: the site's data/launches.json and history/history.json. Prints the tables
of docs/validation/base-rates.md as Markdown.

    python tools/backtest_baserates.py --launches DIR/launches.json [--grid]

The settings (baserates.A, baserates.M) are chosen on launches before FIT_END alone (--grid prints the search); every
table below the search is on launches from FIT_END, which the choice never saw. Truth is repeats.flew(), the series
the scores read. A call is counted gained where the repeat-area call (repeats.cases) made none for that launch.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import baserates, payloads, repeats  # noqa: E402

FIT_END = "2023-01-01"
GRID_A = (0.25, 0.5, 1.0, 2.0, 4.0)
GRID_M = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0)
THRESHOLDS = (0.5, 0.6, 0.7, 0.8)
BANDS = ((0.0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01))


def pct(k, n) -> str:
    return f"{k}/{n} ({round(100 * k / n)}%)" if n else "0/0"


def table(head, body) -> None:
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for row in body:
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def boot(rows, f, draws=2000, seed=7):
    """95% range of mean f(row) over a site-by-year cluster bootstrap."""
    by = defaultdict(list)
    for r in rows:
        by[(r["site"], r["time"][:4])].append(r)
    keys = list(by)
    rnd, out = random.Random(seed), []
    for _ in range(draws):
        pick = [x for _ in keys for x in by[rnd.choice(keys)]]
        out.append(sum(f(x) for x in pick) / len(pick))
    out.sort()
    return round(out[int(0.025 * draws)], 3), round(out[int(0.975 * draws)], 3)


def cases(past: list[dict], a: float, m: float) -> list[dict]:
    rows = []
    for r in past:
        actual = repeats.flew(r)
        if not actual:
            continue
        prior = [p for p in past if p["time"] < r["time"] and p.get("vehicle") == r.get("vehicle")]
        res = baserates.rates(r, prior, payloads._dt(r["time"]), a, m)
        if not res:
            continue
        raw = baserates.rates(r, prior, payloads._dt(r["time"]), shrink=False)
        rows.append({"id": r["id"], "time": r["time"], "site": r.get("site"), "region": baserates.region(r.get("actor"), r.get("site")),
                     "actual": actual, "res": res, "raw": raw})
    return rows


def score(res: dict | None, actual: str) -> dict:
    if not res:
        return {"brier": None, "top1": False, "p_top": None}
    probs = {x["series"]: x["p"] for x in res["ranked"]}
    probs[baserates.OTHER] = res["other"]
    b = sum((p - (k == actual)) ** 2 for k, p in probs.items()) + (0 if actual in probs else 1)
    top = res["ranked"][0]
    return {"brier": b, "top1": top["series"] == actual, "p_top": top["p"], "top": top["series"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--launches", required=True)
    ap.add_argument("--grid", action="store_true")
    args = ap.parse_args()
    doc = json.loads(Path(args.launches).read_text(encoding="utf-8"))
    recs = doc["records"]
    hist = json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8"))
    charted = payloads.charted_index(hist)
    past = [r for r in payloads._past(recs, None) if repeats.flew(r)]

    if args.grid:
        print(f"Search on launches before {FIT_END}: mean Brier (lower is better)\n")
        body = []
        for a in GRID_A:
            for m in GRID_M:
                rows = [x for x in cases(past, a, m) if x["time"] < FIT_END]
                body.append([a, m, len(rows), round(sum(score(x["res"], x["actual"])["brier"] for x in rows) / len(rows), 4)])
        table(["a (new series)", "m (vehicle prior)", "n", "mean Brier"], sorted(body, key=lambda b: b[3])[:10])

    allrows = cases(past, baserates.A, baserates.M)
    rep = {c["id"]: c for c in repeats.cases(recs, charted)}

    def repeat_made(x):
        c = (rep.get(x["id"]) or {}).get("series")
        return bool(c and c["agree"] and c["named"])

    for x in allrows:
        x["new"] = score(x["res"], x["actual"])
    print("### Calls gained (no repeat-area call), right / wrong, by threshold and period\n")
    body = []
    for reg in sorted({x["region"] for x in allrows}):
        line = [reg]
        for period in ("fit", "held out"):
            rs = [x for x in allrows if x["region"] == reg and (x["time"] < FIT_END) == (period == "fit")
                  and not repeat_made(x)]
            for t in THRESHOLDS:
                g = [x for x in rs if x["new"]["p_top"] is not None and x["new"]["p_top"] >= t and baserates.named(x["new"]["top"])]
                line.append(f"{sum(x['new']['top1'] for x in g)} / {sum(not x['new']['top1'] for x in g)}")
        body.append(line)
    table(["region"] + [f"{p} {t:.0%}" for p in ("fit", "held out") for t in THRESHOLDS], body)
    rows = [x for x in allrows if x["time"] >= FIT_END]
    for x in rows:
        x["new"], x["old"] = score(x["res"], x["actual"]), score(x["raw"], x["actual"])
    have = [x for x in rows if x["old"]["brier"] is not None]
    print(f"## Held-out launches from {FIT_END}\n")
    print(f"{len(rows)} flown launches with a known series and an earlier known launch of the same vehicle; "
          f"{len(have)} of them also with one from the same site (the step payloads.py forecasts from).\n")
    body = []
    for reg in ["all"] + sorted({x["region"] for x in have}):
        rs = have if reg == "all" else [x for x in have if x["region"] == reg]
        if len(rs) < 10:
            continue
        g = [x["old"]["brier"] - x["new"]["brier"] for x in rs]
        lo, hi = boot(rs, lambda x: x["old"]["brier"] - x["new"]["brier"])
        body.append([reg, len(rs), pct(sum(x["old"]["top1"] for x in rs), len(rs)), pct(sum(x["new"]["top1"] for x in rs), len(rs)),
                     round(sum(x["old"]["brier"] for x in rs) / len(rs), 3), round(sum(x["new"]["brier"] for x in rs) / len(rs), 3),
                     f"{sum(g) / len(g):+.3f} ({lo:+.3f} to {hi:+.3f})"])
    table(["region", "n", "top 1, raw shares", "top 1, calibrated", "Brier raw", "Brier calibrated", "gain (95% range)"], body)

    print("### Calibration of the top series' probability, held out\n")
    body = []
    for name, key in (("raw shares", "old"), ("calibrated", "new")):
        for lo, hi in BANDS:
            rs = [x for x in have if x[key]["p_top"] is not None and lo <= x[key]["p_top"] < hi]
            if rs:
                said = sum(x[key]["p_top"] for x in rs) / len(rs)
                body.append([name, f"{lo:.1f}-{min(hi, 1):.1f}", len(rs), f"{100 * said:.0f}%",
                             f"{100 * sum(x[key]['top1'] for x in rs) / len(rs):.0f}%"])
    table(["rates", "band", "n", "said (mean)", "right"], body)

    # Calls: the calibrated top series named, at or above CALL_P, where it is a series with a name of its own.
    print("### Calls at each region's threshold (baserates.REGION_P), held out\n")
    body = []
    for reg in ["all"] + sorted({x["region"] for x in rows}):
        rs = rows if reg == "all" else [x for x in rows if x["region"] == reg]
        made = [x for x in rs if baserates.call(x["res"], x["region"])["made"]]
        gained = [x for x in made if not repeat_made(x)]
        if not rs:
            continue
        body.append([reg, len(rs), len(made), pct(sum(x["new"]["top1"] for x in made), len(made)),
                     len(gained), sum(x["new"]["top1"] for x in gained), sum(not x["new"]["top1"] for x in gained),
                     f"{100 * sum(x['new']['p_top'] for x in made) / len(made):.0f}%" if made else "-"])
    table(["region", "launches", "calls", "right", "gained (no repeat call)", "gained right", "gained wrong", "said (mean)"], body)


if __name__ == "__main__":
    main()
