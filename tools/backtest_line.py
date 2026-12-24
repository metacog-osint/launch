"""Back-test of a first bearing read from time-only closure areas on one line (launch/catalog.py line_areas()).

    python tools/backtest_line.py LAUNCHES.json [--since 2020-01-01]

LAUNCHES.json: a stored copy of data/launches.json. Each launch to orbit flown since then with a time, an inclination
from GCAT and a path read from its own areas is read as if nothing were listed for it but its time and pad: the
areas are those of every notice on any record with a window of 6 hours or less that holds its time (an hour before it
opens counts), whoever's they are. Where they hold a line, the path through it is set against the path
catalog.flown_fallback() takes from launches flown before, both measured as data/scores.json scores a path: the
heading at the path's end against the heading the flown inclination gives there.

What it cannot show: the notices held are mostly China's, and few windows hold two launches' areas. What another
launch's areas do to the rule is read from stored runs (tools/backtest_paths.py).
"""
from __future__ import annotations

import argparse
import bisect
import json
import sys
from datetime import timedelta
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import backtest_paths as BP  # noqa: E402
from launch import catalog as C  # noqa: E402
from launch import history, notam  # noqa: E402

WINDOW, BEFORE = timedelta(hours=6), timedelta(hours=1)
FIELDS = ("nfc_notices", "joey_notices", "forum_notices", "closures")


def pool(recs: list[dict]) -> list[tuple]:
    """[(start, end, lat, lon, {record ids})] of every area whose notice is open WINDOW or less, each once."""
    out: dict = {}
    for r in recs:
        for n in (n for f in FIELDS for n in r.get(f) or []):
            wins = n.get("windows") or ([n["window"]] if n.get("window") else [[n.get("start"), n.get("end")]])
            for s, e in ((w["start"], w["end"]) if isinstance(w, dict) else w for w in wins):
                a, b = C._dt(s), C._dt(e)
                if not (a and b) or not timedelta(0) < b - a <= WINDOW:
                    continue
                for ring in n.get("rings") or ([n["ring"]] if n.get("ring") else []):
                    if len(ring) > 3:
                        la, lo = notam.centroid(ring)
                        out.setdefault((a, b, round(la, 1), round(lo, 1)), set()).add(r["id"])
    return sorted(((*k, ids) for k, ids in out.items()), key=lambda x: x[:4])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("launches", type=Path)
    ap.add_argument("--since", default="2020-01-01")
    a = ap.parse_args(argv)
    recs = json.loads(a.launches.read_text(encoding="utf-8"))["records"]
    for r in recs:
        if (r.get("path") or {}).get("pts"):
            r["path"]["_pts"] = r["path"]["pts"]
    areas = pool(recs)
    starts = [x[0] for x in areas]
    flown = C.flown_bearings(recs)
    own = {f["id"]: f["az"] for f in flown}
    donors = C.flown_donors(recs)
    n = others = 0
    rows = []
    for r in recs:
        if (r["id"] not in own or r.get("kind") != "Orbital" or r.get("time_basis") == "date" or not r.get("inc")
                or r["time"] < a.since):
            continue
        t, pad = C._dt(r["time"]), r["pad"]
        cor = C.pad_corridor(pad, r["time"], flown)
        pts, foreign = [], False
        for s, e, la, lo, ids in areas[bisect.bisect_left(starts, t - WINDOW):bisect.bisect_right(starts, t + BEFORE)]:
            az, nm = history.bearing(pad[1], pad[0], la, lo), notam.haversine_nm(pad[1], pad[0], la, lo)
            if s - BEFORE <= t <= e and C.MIN_AREA_NM <= nm <= C.AREA_NM and C.corridor_off(cor, az) <= C.CORRIDOR_ASIDE_DEG:
                pts.append((az, nm, la, lo))
                foreign |= r["id"] not in ids
        if not pts:
            continue
        n += 1
        others += foreign
        g = C.line_areas(pts)
        if not g:
            continue
        p = C.infer_path(pad, r.get("site"), [], areas=[{"azimuth": round(x[0], 1), "downrange_nm": round(x[1], 1),
                                                         "centroid": [x[3], x[2]], "tie": C.A.TIE_WINDOW} for x in g])
        past, _ = C.flown_fallback({**r, "path": None}, [d for d in donors if d["id"] != r["id"]])
        rows.append((r, min(C._adiff(g[-1][0], x) for x in own[r["id"]]),
                     *(BP._errors({"inc": r["inc"]}, pad, q)[0] if q else None for q in (p, past))))
    print(f"{n} launches with an area open at their time, {others} of them with another launch's; {len(rows)} hold a line, "
          f"{sum(x[1] <= C.LIVE_TIME_DEG for x in rows)} within {C.LIVE_TIME_DEG:g} degrees of the launch's own first bearing")
    print("\n| Launches | n | Path | End within 5 deg | Median end error |\n|---|---|---|---|---|")
    for name, keep in (("all", lambda r: True), ("not bound for GTO or deep space", lambda r: r.get("orbit") not in C.NO_LOW_ORBIT)):
        some = [x for x in rows if keep(x[0]) and x[2] is not None and x[3] is not None]
        for what, i in (("the line", 2), ("from launches flown before", 3)):
            v = [x[i] for x in some]
            print(f"| {name} | {len(v)} | {what} | {sum(e <= 5 for e in v)} | {median(v):.1f} |")
        print(f"  the line nearer in {sum(x[2] < x[3] for x in some)} of {len(some)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
