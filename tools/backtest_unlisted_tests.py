"""Back-test of the test-area rule of launch/unlisted.py (tests_only): of the notices Launch holds that carry a missile
test area's label and lie near a launch site, how many had a launch to orbit from that site in a window.

    python tools/backtest_unlisted_tests.py [NMS_CLOSURES_JSON]

Notices as tools/backtest_tests.py reads them, with a window of 6 h or less (unlisted.MAX_WINDOW_H), against the nearest
site within timing.NEAR_NM. Prints, for each area: fits the site in place or not, flew or not. Standard library only; no
request.
"""
from __future__ import annotations

import sys
from collections import Counter, defaultdict
from datetime import timedelta
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).resolve().parent)]

import backtest_tests as B  # noqa: E402
from launch import nms, notam, unlisted  # noqa: E402


def run(closures_file=None) -> dict[str, Counter]:
    led = B.read("ledger.json")["launches"]
    orbital = [x for x in led if x.get("kind") == "orbital" and (x.get("site") or {}).get("lat") is not None]
    sites = unlisted.places(led, B.read("timing.json")["sites"])
    fit = unlisted.place_fit(B.read("patterns.json")["corridors"],
                             [{"lat": x["site"]["lat"], "lon": x["site"]["lon"], "inc": x["inc"]} for x in orbital
                              if x.get("inc") is not None])
    flown = [(B.dt(x["time"]), x["site"]) for x in orbital if x.get("time") and not x.get("time_uncertain")]
    out: dict[str, Counter] = defaultdict(Counter)
    for n in B.notices(closures_file):
        t = nms.test_area(n["rings"])
        wins = [w for w in n["wins"] if w[1] - w[0] <= timedelta(hours=unlisted.MAX_WINDOW_H)]
        if not t or not wins:
            continue
        near = [(*x, r) for r in n["rings"] if r and len(r) >= 3 and (x := unlisted._nearest(r, sites))]
        if not near:
            out[t["id"]]["no site near"] += 1
            continue
        _, site, ring = min(near, key=lambda x: x[0])
        pad = sites[site]["pad"]
        flew = any(notam.haversine_nm(s["lat"], s["lon"], pad[1], pad[0]) <= unlisted.LISTED_NM
                   and any(a - timedelta(hours=unlisted.BEFORE_H) <= at <= b for a, b in wins) for at, s in flown)
        out[t["id"]][("fits" if fit(ring, pad) else "does not fit") + (", flew" if flew else ", none flew")] += 1
    return out


if __name__ == "__main__":
    for k, v in sorted(run(sys.argv[1] if len(sys.argv) > 1 else None).items()):
        print(k, dict(v))
