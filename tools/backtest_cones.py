"""Widths of the Live map's uncertainty cones (launch/cones.py), from stored copies only.

    python tools/backtest_cones.py LAUNCHES.json SCORES.json [--since 2016] [--write]

LAUNCHES.json and SCORES.json are stored copies of https://launch.theintelligence.company/data/launches.json and
data/scores.json. --write saves history/path_cones.json; without it the table is printed only.

One error a kind of estimate (cones.KINDS), in degrees:
  areas     the scored paths through closure areas (scores.json, key "path", `through_areas`): the path's heading at its
            end against the heading the flown inclination gives there, the rule the scores use. Live readings only:
            history's own paths were drawn with the flown inclination, so they cannot test this.
  orbit     each flown launch to orbit since --since with a GCAT inclination and a path its closure areas drew (AREA_BASES),
            read from that inclination alone with no closure area (catalog.infer_path()): its first bearing from the
            pad against that path's.
  vehicle, corridor, site, nearby
            the back-test of the path from flown history (tools/backtest_fallback.py rows()): first bearing from the
            pad against the launch's own path's, by the kind of fallback it took.
The first bearing tells a north-going path from a south-going one, and the cone is drawn from the pad, so it is the
measure wherever history can give it.

What it cannot show: the orbit test takes the flown inclination as the one listed, which favours it; a listing can name
the wrong orbit or none. The areas row rests on the live readings scored so far, a few weeks of them.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from launch import catalog as C  # noqa: E402
from launch import cones as K  # noqa: E402
from launch import programs as P  # noqa: E402

_spec = importlib.util.spec_from_file_location("backtest_fallback", ROOT / "tools" / "backtest_fallback.py")
BF = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(BF)


def scored(scores: dict) -> dict[str, list[float]]:
    """Scored path errors by kind: through areas, else from the orbit, else the fallback's kind."""
    out: dict[str, list[float]] = {}
    for launch in scores.get("launches") or []:
        for row in launch.get("rows") or []:
            if row.get("key") != "path" or row.get("error") is None:
                continue
            k = row.get("fallback") or ("areas" if row.get("through_areas") else "orbit")
            out.setdefault(k, []).append(abs(row["error"]))
    return out


# A flown launch's own path is a fair reference only when its closure areas drew it: one drawn from its inclination
# alone is the test's own answer.
AREA_BASES = ("through its closure areas", "bearing from the pad to its farthest closure area")


def from_orbit(records: list[dict], bands: dict, since: str) -> list[float]:
    out = []
    for r in records:
        if r.get("status") != "launched" or r.get("kind") != P.ORBITAL or not r.get("pad") or not r.get("inc") \
                or (r.get("time") or "") < since or not (r.get("path") or {}).get("az") or r["path"].get("fallback") \
                or not (r["path"].get("basis") or "").startswith(AREA_BASES):
            continue
        p = C.infer_path(r["pad"], r.get("site"), bands.get(r.get("site") or "", []), inc=r["inc"], orbit=r.get("orbit"))
        if p and p.get("az") is not None:
            out.append(C._adiff(C._expected_az({"pad": r["pad"], "path": p}), C._expected_az(r)))
    return out


def measure(launches: dict, scores: dict, since: str) -> tuple[dict[str, list[float]], dict[str, list[float]]]:
    """(errors used for the widths by kind, the scored errors by kind for the check)."""
    pat = json.loads((ROOT / "history" / "patterns.json").read_text(encoding="utf-8"))
    sites = json.loads((ROOT / "history" / "ledger.json").read_text(encoding="utf-8"))["sites"]
    bands = C.site_bands(pat["corridors"], sites)
    live = scored(scores)
    errs: dict[str, list[float]] = {"areas": live.get("areas", []), "orbit": from_orbit(launches["records"], bands, since)}
    for x in BF.rows(launches["records"], bands, since):
        if x["after"]:
            errs.setdefault(x["kind"], []).append(x["after"][1])
    return errs, live


def table(launches: dict, scores: dict, since: str) -> dict:
    errs, live = measure(launches, scores, since)
    return {
        "rule": (f"Half-angle of each kind's cone: the error {K.QUANTILE:.0%} of back-tested estimates of that kind fell "
                 f"within, rounded up, {K.MIN_DEG} to {K.MAX_DEG} degrees; a kind with fewer than {K.MIN_N} takes the "
                 "widest measured. tools/backtest_cones.py, docs/validation/cones.md."),
        "inputs": {"launches": launches.get("generated_at"), "scores": scores.get("generated_at"), "since": since},
        "kinds": K.widths(errs),
        "median": {k: round(median(v), 1) for k, v in errs.items() if v},
        "scored": {k: {"n": len(v), "median": round(median(v), 1), "within_cone": None} for k, v in live.items() if v},
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("launches", type=Path)
    ap.add_argument("scores", type=Path)
    ap.add_argument("--since", default="2016")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    launches = json.loads(a.launches.read_text(encoding="utf-8"))
    scores = json.loads(a.scores.read_text(encoding="utf-8"))
    t = table(launches, scores, a.since)
    errs, live = measure(launches, scores, a.since)
    for k, v in live.items():
        t["scored"][k]["within_cone"] = sum(x <= t["kinds"][k]["deg"] for x in v) if k in t["kinds"] else None
    print(f"launches {t['inputs']['launches']}, scores {t['inputs']['scores']}, since {a.since}\n")
    print("| Kind | n | Median error | Cone half-angle | Measured |\n|---|---|---|---|---|")
    for k in K.KINDS:
        w = t["kinds"][k]
        print(f"| {k} | {w['n']} | {t['median'].get(k, '')} | {w['deg']} | {'yes' if w['measured'] else 'no: widest'} |")
    print("\nScored live readings, within the cone:")
    for k, v in t["scored"].items():
        print(f"  {k}: {v['within_cone']} of {v['n']} (median {v['median']})")
    if a.write:
        (ROOT / "history" / "path_cones.json").write_text(json.dumps(t, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("\nwrote history/path_cones.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
