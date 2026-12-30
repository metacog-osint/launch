"""Back-test of the path from flown history (launch/catalog.py flown_fallback()), from stored copies only.

    python tools/backtest_fallback.py LAUNCHES.json [--since 2016]

LAUNCHES.json is a stored copy of https://launch.theintelligence.company/data/launches.json. Each flown launch to orbit
is read as if it were listed today with nothing that gives a heading, and takes its path from the launches flown before
it alone. The launches counted are the ones a listing could leave so: not bound for GTO, deep space, a station or a
sun-synchronous orbit, and with no earlier launch of the same programme, nor five of the same vehicle that agree, to
lend an inclination (build_index's borrowed_inc()). Before: the site's most-used charted corridor, or no path.

Measured two ways. `end`: the path's heading at its end against the heading over the ground the flown inclination gives
there, the rule data/scores.json scores paths by (5 degrees; the nearer of the north- and south-going headings).
`pad`: the first bearing from the pad against the launch's own path's, which tells north from south.

What it cannot show: GCAT's orbit class stands in for what a listing said at the time, and a listing often says less;
the corridors are today's, so a launch's own closure can be among them (this favours the corridor); and an earlier
launch's path can have been read with a later one's areas (catalog.borrow_paths()), which moves it little.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from launch import catalog as C  # noqa: E402
from launch import predictions as PR  # noqa: E402
from launch import programs as P  # noqa: E402


def lends_inclination(r: dict, before: list[dict]) -> bool:
    """Whether an earlier launch would lend this one an inclination (build_index's borrowed_inc(), on the records)."""
    sites = {r.get("site"), P.SITE_SIBLINGS.get(r.get("site"))} - {None}
    if any(x.get("site") in sites and x.get("inc") and set(x.get("programmes") or []) & set(r.get("programmes") or [])
           for x in before):
        return True
    incs = [x["inc"] for x in before if x.get("site") == r.get("site") and x.get("vehicle") == r.get("vehicle") and x.get("inc")][-5:]
    return len(incs) >= 3 and max(incs) - min(incs) <= 3


def errors(r: dict, p: dict) -> tuple[float, float]:
    """(end, pad) errors of the path `p` for the flown launch `r`, in degrees. A path that ends beyond the latitudes the
    orbit reaches has no flown heading there: its end counts as a miss (180)."""
    end = PR.end_heading(r["pad"], p)
    flew = PR._flown_heading(r["inc"], end["at"][1], end["value"], None)
    return 180.0 if flew is None else C._adiff(end["value"], flew), C._adiff(C._expected_az({"pad": r["pad"], "path": p}), C._expected_az(r))


def rows(records: list[dict], bands: dict, since: str) -> list[dict]:
    flown = sorted((r for r in records if r["status"] == "launched" and r["kind"] == P.ORBITAL and r.get("pad") and r.get("time")),
                   key=lambda r: r["time"])
    donors, out = C.flown_donors(flown), []
    for i, r in enumerate(flown):
        if r["time"] < since or not r.get("inc") or not r.get("path") or r["path"].get("fallback") \
                or r.get("orbit") in (*C.NO_LOW_ORBIT, *P.CLASS_INC, "Space station") or lends_inclination(r, flown[:i]):
            continue
        old = C.infer_path(r["pad"], r.get("site"), bands.get(r.get("site") or "", []))
        new, why = C.flown_fallback(r, donors, old)
        both = [x for x in [old] if x]
        out.append({"id": r["id"], "site": r.get("site"), "vehicle": r.get("vehicle"), "inc": r["inc"],
                    "kind": new["fallback"] if new else "none", "from": (new or {}).get("borrowed"),
                    "before": errors(r, both[0]) if both else None, "after": errors(r, new) if new else None})
    return out


def line(name: str, errs: list) -> str:
    made = [e for e in errs if e]
    if not made:
        return f"| {name} | 0 of {len(errs)} | | | | |"
    end, pad = [e[0] for e in made], [e[1] for e in made]
    return (f"| {name} | {len(made)} of {len(errs)} | {sum(e <= PR.PATH_DEG for e in end)} ({sum(e <= PR.PATH_DEG for e in end) / len(made):.0%}) "
            f"| {median(end):.1f} | {median(pad):.1f} | {sum(e <= C.SPREAD_DEG for e in pad)} ({sum(e <= C.SPREAD_DEG for e in pad) / len(made):.0%}) |")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("launches", type=Path)
    ap.add_argument("--since", default="2016")
    ap.add_argument("--rows", action="store_true", help="print each launch")
    a = ap.parse_args(argv)
    doc = json.loads(a.launches.read_text(encoding="utf-8"))
    pat = json.loads((ROOT / "history" / "patterns.json").read_text(encoding="utf-8"))
    sites = json.loads((ROOT / "history" / "ledger.json").read_text(encoding="utf-8"))["sites"]
    got = rows(doc["records"], C.site_bands(pat["corridors"], sites), a.since)
    print(f"{len(got)} launches since {a.since}, from the copy generated {doc['generated_at']}\n")
    print("| | Path given | End within 5° | Median end error | Median pad error | Pad within 15° |\n|---|---|---|---|---|---|")
    print(line("Before: corridor or none", [x["before"] for x in got]))
    print(line("After", [x["after"] for x in got]))
    both = [x for x in got if x["before"] and x["after"]]
    print(line("Before, where both give one", [x["before"] for x in both]))
    print(line("After, where both give one", [x["after"] for x in both]))
    for k in ("vehicle", "corridor", "site", "nearby", "none"):
        ks = [x for x in got if x["kind"] == k]
        if ks:
            print(line(f"After: {k}", [x["after"] for x in ks]))
    print("\nMedian pad error by site, before and after, where both give one:")
    for s, n in Counter(x["site"] for x in both).most_common():
        xs = [x for x in both if x["site"] == s]
        print(f"  {s}: n={n}, {median(x['before'][1] for x in xs):.1f} -> {median(x['after'][1] for x in xs):.1f}")
    if a.rows:
        for x in got:
            print(json.dumps(x, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
