"""Back-test of the inclination a launch listed in an orbit class is aimed at (catalog.class_inc()), walk-forward on
flown launches.

    python tools/backtest_class_inc.py LAUNCHES.json LL2_LEDGER.json [--out RESULT.json]

LAUNCHES.json: a stored copy of data/launches.json. LL2_LEDGER.json: the `ledger` release's ll2-ledger.json (every
LL2 listing since 2024, with its `orbit`). Each flown orbital launch with a GCAT inclination is joined to the LL2
listing with its id, else the one listed within an hour of its launch time. Those LL2 listed as SSO or polar (PO),
the class P.CLASS_INC aims at 97.6 deg, are the cases. Each is read with only the launches flown before it: the
inclination class_inc() gives from its programmes, else 97.6. Right means within 2 deg of GCAT's inclination.

Rows: `class` (97.6 alone), `rule` (class_inc() as shipped: CLASS_BAND, CLASS_RUN, CLASS_SPREAD_DEG), and two
variants for comparison, `any_band` (no band: a programme's other shells count) and `same_site` (only launches from
the same site count).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from launch import catalog as C  # noqa: E402
from launch import programs as P  # noqa: E402

RIGHT_DEG = 2.0
CLASS = P.CLASS_INC["SSO / polar"]


def _ts(t: str) -> float:
    return datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()


def cases(launches: dict, ledger: dict) -> tuple[list[dict], list[dict]]:
    """(flown orbital launches with an inclination, in time order; those LL2 listed as SSO or polar)."""
    ll2 = {u["id"]: u for u in ledger.get("launches") or [] if u.get("id")}
    by_t = sorted((_ts(u["net"]), u) for u in ll2.values() if u.get("net"))
    flown = sorted((r for r in launches.get("records") or [] if r.get("status") == "launched"
                    and r.get("kind") == P.ORBITAL and r.get("inc") and r.get("time")), key=lambda r: r["time"])

    def listing(r):
        if r.get("ll2") in ll2:
            return ll2[r["ll2"]]
        t, best = _ts(r["time"]), None
        for x, u in by_t:
            if abs(x - t) <= 3600 and (best is None or abs(x - t) < best[0]):
                best = (abs(x - t), u)
        return best[1] if best else None

    out = []
    for r in flown:
        u = listing(r)
        if u and u.get("orbit") in ("SSO", "PO"):
            out.append({**r, "_listed": u.get("orbit"), "_ll2": u.get("id")})
    return flown, out


def score(flown: list[dict], tests: list[dict], band=None, same_site=False) -> dict:
    """The rule on each case, with only launches flown before it."""
    old = C.CLASS_BAND
    if band is not None:
        C.CLASS_BAND = band
    try:
        rows = []
        for r in tests:
            pool = [d for d in flown if not same_site or d.get("site") == r.get("site")]
            got = C.class_inc(C.class_hist((d.get("programmes"), d["time"], d["inc"]) for d in pool),
                              r.get("programmes"), r["time"])
            inc = got[0] if got else CLASS
            rows.append({"id": r["id"], "label": r.get("label"), "time": r["time"], "site": r.get("site"),
                         "programmes": r.get("programmes"), "listed": r["_listed"], "flown_inc": r["inc"],
                         "aimed": inc, "fired": bool(got), "right": abs(inc - r["inc"]) <= RIGHT_DEG,
                         "class_right": abs(CLASS - r["inc"]) <= RIGHT_DEG})
    finally:
        C.CLASS_BAND = old
    n = len(rows)
    return {"n": n, "right": sum(x["right"] for x in rows), "class_right": sum(x["class_right"] for x in rows),
            "fired": sum(x["fired"] for x in rows),
            "gained": [x for x in rows if x["right"] and not x["class_right"]],
            "lost": [x for x in rows if x["class_right"] and not x["right"]],
            "median_err": round(median(abs(x["aimed"] - x["flown_inc"]) for x in rows), 2) if rows else None,
            "class_median_err": round(median(abs(CLASS - x["flown_inc"]) for x in rows), 2) if rows else None,
            "rows": rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("launches")
    ap.add_argument("ledger")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    flown, tests = cases(json.loads(Path(a.launches).read_text(encoding="utf-8")),
                         json.loads(Path(a.ledger).read_text(encoding="utf-8")))
    res = {"rule": score(flown, tests), "any_band": score(flown, tests, band=(0.0, 180.0)),
           "same_site": score(flown, tests, same_site=True)}
    for k, v in res.items():
        print(f"{k}: right {v['right']} of {v['n']} (97.6 alone: {v['class_right']}); fired {v['fired']}; "
              f"gained {len(v['gained'])}, lost {len(v['lost'])}; median error {v['median_err']} "
              f"(97.6 alone: {v['class_median_err']})")
        by: dict[str, list[int]] = {}
        for x in v["gained"] + v["lost"]:
            p = (x["programmes"] or ["(none)"])[0]
            by.setdefault(p, [0, 0])[0 if x in v["gained"] else 1] += 1
        for p, (g, l) in sorted(by.items(), key=lambda kv: -sum(kv[1])):
            print(f"    {p}: gained {g}, lost {l}")
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
