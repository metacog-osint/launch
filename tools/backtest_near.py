"""Back-test of the near-repeat payload call (launch/repeats.py near(), call_near()): each flown launch read from the
launches before it alone.

Reads stored copies only, makes no request: the site's data/launches.json and history/history.json. Prints the tables
of docs/validation/near-repeat.md as Markdown.

    python tools/backtest_near.py --launches DIR/launches.json

Launches read: flown launches on which no earlier launch of their vehicle with a known payload used the same area
(repeats.same()), and one used an area overlapping one of theirs (intersection over union, launch/overlap.py). The
share NEAR_IOU is chosen on launches before FIT_END alone: the lowest of THRESHOLDS whose calls there, counted against
what the base-rate call (launch/baserates.py) would have said on the same launch, were right at least twice as often as
wrong. Every table after the choice splits launches before FIT_END from those since, which the choice never saw.

Gained: a call on a launch where base rates make none. Replacing: a call where base rates would have made one; it
fixes the launch if it is right and base rates were wrong, and breaks it the other way round. Brier: the squared error
of the probability that the series named flies, the near call's being (right + 1) / (made + 2) over the near calls
before that launch, the base rate's being the share baserates.rates() gives that series.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import baserates, catalog, payloads, repeats  # noqa: E402

FIT_END = "2023-01-01"
THRESHOLDS = (0.95, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2)
FLOOR = 0.05
BANDS = ((0.9, 1.01), (0.8, 0.9), (0.7, 0.8), (0.5, 0.7), (0.3, 0.5), (0.05, 0.3))


def pct(k, n) -> str:
    return f"{k}/{n} ({round(100 * k / n)}%)" if n else "0/0"


def table(head, body) -> None:
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for row in body:
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def pools(recs, charted) -> list[dict]:
    """Each launch read: its earlier same-vehicle launches on overlapping areas with their IoU, and its base-rate call."""
    flown = repeats.index(recs, charted)
    past = [r for r in payloads._past(recs, None) if repeats.flew(r)]
    out = []
    for r, rs in flown:
        actual = repeats.flew(r)
        if not actual:
            continue
        if any(d.get("vehicle") == r.get("vehicle") and repeats.flew(d) for d, _ in repeats.earlier(r["pad"], rs, r["time"], flown)):
            continue
        pool = [(d, max(w.values())) for d, w in repeats.near(r["pad"], rs, r["time"], flown, FLOOR)
                if d.get("vehicle") == r.get("vehicle") and repeats.flew(d)]
        if not pool:
            continue
        where = baserates.region(r.get("actor"), r.get("site"))
        res = baserates.rates(r, [p for p in past if p["time"] < r["time"]], payloads._dt(r["time"]))
        bc = baserates.call(res, where)
        dist = {x["series"]: x["p"] for x in (res or {}).get("ranked") or []}
        out.append({"id": r["id"], "time": r["time"], "site": r.get("site"), "region": where, "vehicle": r.get("vehicle"),
                    "actual": actual, "pool": pool, "base": bc, "dist": dist, "other": (res or {}).get("other", 1.0)})
    return out


def calls(rows, t) -> list[dict]:
    """The near calls at share `t`: those launches whose earlier launches at `t` or more agree on a named series."""
    out = []
    for x in rows:
        ds = [(d, v) for d, v in x["pool"] if v >= t]
        names = Counter(repeats.flew(d) for d, _ in ds)
        if len(names) != 1:
            continue
        said = next(iter(names))
        if not any(repeats.series_of(d) == said for d, _ in ds):
            continue
        b = x["base"]
        out.append({**x, "said": said, "right": said == x["actual"], "iou": max(v for _, v in ds), "n": len(ds),
                    "base_made": bool(b.get("made")), "base_right": bool(b.get("made")) and b["value"] == x["actual"]})
    return out


def tally(cs) -> dict:
    gained = [x for x in cs if not x["base_made"]]
    repl = [x for x in cs if x["base_made"]]
    g_r = sum(x["right"] for x in gained)
    fix = sum(1 for x in repl if x["right"] and not x["base_right"])
    brk = sum(1 for x in repl if not x["right"] and x["base_right"])
    return {"n": len(cs), "k": sum(x["right"] for x in cs), "g_r": g_r, "g_w": len(gained) - g_r, "fix": fix, "brk": brk,
            "plus": g_r + fix, "minus": len(gained) - g_r + brk}


def row(label, cs):
    t = tally(cs)
    return (label, pct(t["k"], t["n"]), f"{t['g_r']} / {t['g_w']}", f"{t['fix']} / {t['brk']}", f"{t['plus']} / {t['minus']}")


HEAD = ["", "near calls right", "gained: right / wrong", "replacing base rates: fixes / breaks", "net: right / wrong"]


def brier(cs):
    """Mean Brier of the near call and of base rates on the same launches, the near call's p from earlier calls alone."""
    cs = sorted(cs, key=lambda x: x["time"])
    k = n = 0
    a = b = 0.0
    for x in cs:
        p = (k + 1) / (n + 2)
        y = 1.0 if x["right"] else 0.0
        a += (p - y) ** 2
        b += (x["dist"].get(x["said"], 0.0) - y) ** 2
        k += x["right"]
        n += 1
    return (a / len(cs), b / len(cs)) if cs else (None, None)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--launches", required=True, type=Path)
    a = ap.parse_args(argv)
    doc = json.loads(a.launches.read_text(encoding="utf-8"))
    recs = doc["records"]
    charted = {e["id"]: e for e in catalog.chart_events(json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8")))}
    rows = pools(recs, charted)
    print(f"launches.json generated {doc.get('generated_at')}; {len(rows)} flown launches with no earlier launch of their "
          f"vehicle on the same area and one on an area overlapping it by {FLOOR:g} or more (IoU).\n")
    fit = [x for x in rows if x["time"] < FIT_END]
    test = [x for x in rows if x["time"] >= FIT_END]

    print(f"### Choosing the share, launches before {FIT_END[:4]}\n")
    chosen = None
    body = []
    for t in THRESHOLDS:
        tl = tally(calls(fit, t))
        ok = tl["plus"] >= 5 and tl["plus"] >= 2 * tl["minus"]
        body.append((f"{t:g}",) + row("", calls(fit, t))[1:] + ("yes" if ok else "no",))
        if ok:
            chosen = t
    table(["IoU at least"] + HEAD[1:] + ["right twice as often as wrong"], body)
    print(f"Chosen: {chosen} (repeats.NEAR_IOU is {repeats.NEAR_IOU}).\n")
    t = repeats.NEAR_IOU

    print(f"### Held out: launches since {FIT_END[:4]}, at IoU {t:g} or more\n")
    table(HEAD, [row("all", calls(test, t))]
          + [row(f"IoU at least {u:g}", calls(test, u)) for u in THRESHOLDS if u != t])

    print("### By region, at the chosen share\n")
    cs_all = calls(rows, t)
    body = []
    for reg in sorted({x["region"] for x in cs_all}, key=lambda s: (-sum(1 for x in cs_all if x["region"] == s), s)):
        for lab, xs in ((f"{reg}, before {FIT_END[:4]}", [x for x in cs_all if x["region"] == reg and x["time"] < FIT_END]),
                        (f"{reg}, since", [x for x in cs_all if x["region"] == reg and x["time"] >= FIT_END])):
            body.append(row(lab, xs))
    table(HEAD, body)

    made = [x for x in cs_all if x["region"] not in repeats.NEAR_EXCLUDE]
    print(f"### As made: at the chosen share, no call in {', '.join(sorted(repeats.NEAR_EXCLUDE)) or 'no region left out'}\n")
    table(HEAD, [row(f"before {FIT_END[:4]}", [x for x in made if x["time"] < FIT_END]),
                 row("since", [x for x in made if x["time"] >= FIT_END]), row("all", made)])

    print("### By overlap band (agreeing earlier launches, best IoU)\n")
    low = calls(rows, FLOOR)
    table(["best IoU", "calls right", "before " + FIT_END[:4], "since"],
          [(f"{lo:g} to {min(hi, 1):g}", pct(sum(x['right'] for x in xs), len(xs)),
            pct(sum(x['right'] for x in xs if x['time'] < FIT_END), sum(1 for x in xs if x['time'] < FIT_END)),
            pct(sum(x['right'] for x in xs if x['time'] >= FIT_END), sum(1 for x in xs if x['time'] >= FIT_END)))
           for lo, hi in BANDS for xs in [[x for x in low if lo <= x["iou"] < hi]]])

    print("### By how many earlier launches, at the chosen share\n")
    table(["earlier launches", "calls right"], [(lab, pct(sum(x['right'] for x in xs), len(xs)))
          for lab, xs in (("1", [x for x in cs_all if x["n"] == 1]), ("2 or more", [x for x in cs_all if x["n"] > 1]))])

    print("### Brier score of the series named, at the chosen share\n")
    body = []
    for lab, xs in (("all", cs_all), (f"before {FIT_END[:4]}", [x for x in cs_all if x["time"] < FIT_END]),
                    ("since", [x for x in cs_all if x["time"] >= FIT_END])):
        m, bb = brier(xs)
        if m is not None:
            body.append((lab, len(xs), f"{m:.3f}", f"{bb:.3f}", f"{bb - m:+.3f}"))
    table(["", "n", "near call", "base rates", "gain"], body)

    print("Near calls that missed, at the chosen share:\n")
    table(["launch", "site", "vehicle", "call", "IoU", "earlier launches", "flew", "base rates"],
          [(x["time"][:10], x["site"], x["vehicle"], x["said"], f"{x['iou']:.2f}", x["n"], x["actual"],
            (x["base"]["value"] if x["base_made"] else "no call"))
           for x in sorted(cs_all, key=lambda z: z["time"]) if not x["right"]])
    return 0


if __name__ == "__main__":
    sys.exit(main())
