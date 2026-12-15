"""How widely one launch's closure areas spread in bearing from its pad: the basis of unlisted.SPAN_DEG.

Reads NotamForChina's launches (history/nfc.json) with a site in history/timing.json, keeps each launch's notice areas
(rings of 3 or more points no wider than 300 NM, so FIR boundaries are left out), and measures the bearing from the
site's pad to each area's centre for the areas farther than unlisted.NEAR_PAD_NM. Prints the spread (the smallest arc
holding every bearing, unlisted.span()) by quantile and the widest launches, and how many launches have an area past
timing.NEAR_NM, which a test of distance alone would read as no launch from that site. Writes nothing.

    python tools/backtest_together.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import notam, timing, unlisted  # noqa: E402

WIDE_NM = 300   # a ring this wide from its centre is a FIR boundary or a whole region, not one area


def main() -> int:
    sites = json.loads((ROOT / "history" / "timing.json").read_text(encoding="utf-8"))["sites"]
    launches = json.loads((ROOT / "history" / "nfc.json").read_text(encoding="utf-8"))["launches"]
    spans, widest, far, seen = [], [], 0, 0
    for lch in launches:
        s = sites.get(lch.get("site"))
        if not s or not lch.get("time"):
            continue
        pad = s["pad"]
        bs, ds = [], []
        for n in lch.get("notices") or []:
            r = n.get("ring")
            if not r or len(r) < 3:
                continue
            la, lo = notam.centroid(r)
            if max(notam.haversine_nm(la, lo, y, x) for x, y in r) > WIDE_NM:
                continue
            d = notam.haversine_nm(pad[1], pad[0], la, lo)
            ds.append(d)
            if d > unlisted.NEAR_PAD_NM:
                bs.append(notam._bearing(pad[1], pad[0], la, lo))
        if ds:
            seen += 1
            far += max(ds) > timing.NEAR_NM
        if len(bs) >= 2:
            sp = unlisted.span(bs)
            spans.append(sp)
            widest.append((round(sp, 1), lch["site"], lch["time"], lch.get("vehicle")))
    spans.sort()
    print(f"launches with two or more areas past {unlisted.NEAR_PAD_NM} NM: {len(spans)}")
    for q in (0.5, 0.9, 0.95, 0.99):
        print(f"  spread at {q:.0%}: {spans[min(len(spans) - 1, int(q * len(spans)))]:.1f} deg")
    print(f"  widest: {spans[-1]:.1f} deg; over {unlisted.SPAN_DEG} deg: {sum(x > unlisted.SPAN_DEG for x in spans)}")
    print(f"launches with an area past {timing.NEAR_NM} NM of the pad: {far} of {seen}")
    for w in sorted(widest, reverse=True)[:5]:
        print("  ", *w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
