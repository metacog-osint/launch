"""Back-test of closures with no listing on long windows: how often a launch flew in a closure window of 6 to 24 h,
against the same share for windows of 6 h or less (the ones launch/unlisted.py already shows).

Reads stored copies only, makes no request: the site's data/nms-closures.json (every NMS closure notice Launch has
kept), data/launches.json (the History list) and history/timing.json, patterns.json, ledger.json, history.json.

    python tools/backtest_long.py --nms DIR/nms-closures.json --launches DIR/launches.json

A case is one notice (number and FIR) with a ring near a site (timing.NEAR_NM of its pad, the nearest), not marked
off_live, whose windows all ended at least a day before the History list was made. It is short when every window is
MAX_WINDOW_H or less, long when its longest is over that and at most LONG_H. A long case qualifies by place when an
area fits the site's history by the place rule live.match uses on long windows (live.place_test with history, within
live.PLACE_NM), and by repeat when an area away from the pad repeats an earlier launch's area (repeats.earlier). A
case "flew" when a launch in the History list (any kind but combat) left from within timing.LISTED_NM of the site
inside one of its windows (an hour before the opening allowed, as unlisted.BEFORE_H).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import catalog, history, live, nms, notam, repeats, timing, unlisted  # noqa: E402

LONG_H = 24


def _dt(s):
    return unlisted._dt(s)


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def nearest_site(ring, sites):
    la, lo = notam.centroid(ring)
    best = None
    for name, f in sites.items():
        d = notam.haversine_nm(la, lo, f["pad"][1], f["pad"][0])
        if d <= timing.NEAR_NM and (best is None or d < best[0]):
            best = (d, name)
    return best[1] if best else None


def wide_sites(recs, since="2016", min_n=10) -> dict:
    """Every site with min_n or more flown orbital launches since `since` in the History list, at its median pad."""
    from statistics import median
    pads = defaultdict(list)
    for r in recs:
        if r.get("kind") == "Orbital" and r.get("pad") and r.get("site") and (r.get("time") or "") >= since:
            pads[r["site"]].append(r["pad"])
    return {s: {"pad": [median(p[0] for p in ps), median(p[1] for p in ps)], "launches": len(ps)}
            for s, ps in pads.items() if len(ps) >= min_n}


def cases(notices, recs, sites, corridors, flown_inc, index, until):
    """One case per notice (number|FIR): site, class, place and repeat tests, and the launches that flew in it."""
    areas = nms.areas({"notices": notices}, None, {})
    by: dict[str, list] = defaultdict(list)
    for a in areas:
        if a.get("off_live") or len(a.get("ring") or []) < 3:
            continue
        by[a["id"].split(" area ")[0]].append(a)
    launches = [r for r in recs if r.get("kind") != "Combat launch" and r.get("pad") and _dt(r.get("time"))
                and len(r.get("time") or "") >= 16]
    out = []
    for key, ars in by.items():
        wins = unlisted._windows(ars[0])
        if not wins or wins[-1][1] > until:
            continue
        longest = max(e - s for s, e in wins)
        if longest > timedelta(hours=LONG_H):
            continue
        site = None
        for a in ars:
            site = site or nearest_site(a["ring"], sites)
        if not site:
            continue
        pad = sites[site]["pad"]
        cls = "short" if longest <= timedelta(hours=timing.MAX_WINDOW_H) else "long"
        corridor = live.corridor_of(corridors, pad[1], pad[0])
        incs = live.flown_inclinations(flown_inc, pad[1], pad[0])
        place = False
        for a in ars:
            la, lo = notam.centroid(a["ring"])
            az = history.bearing(pad[1], pad[0], la, lo)
            dist = notam.haversine_nm(pad[1], pad[0], la, lo)
            ok, why = live.place_test(corridor, incs, pad[1], az, dist)
            if ok and live.NO_HISTORY not in why and dist <= live.PLACE_NM:
                place = True
        far = [a["ring"] for a in ars if repeats._far(pad, a["ring"])]
        rep = bool(far) and bool(repeats.earlier(pad, far, unlisted._iso(wins[0][0]), index))
        flew = sorted({r.get("name") or r["id"] for r in launches
                       if notam.haversine_nm(r["pad"][1], r["pad"][0], pad[1], pad[0]) <= timing.LISTED_NM
                       and any(s - timedelta(hours=unlisted.BEFORE_H) <= _dt(r["time"]) <= e for s, e in wins)})
        out.append({"key": key, "site": site, "class": cls, "hours": round(longest.total_seconds() / 3600, 1),
                    "windows": len(wins), "place": place, "repeat": rep, "flew": flew,
                    "opens": unlisted._iso(wins[0][0]), "state": ars[0].get("state")})
    return sorted(out, key=lambda c: c["opens"])


def pct(rows) -> str:
    n, k = len(rows), sum(1 for r in rows if r["flew"])
    return f"{k}/{n} ({round(100 * k / n)}%)" if n else "0/0"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--nms", type=Path, required=True)
    ap.add_argument("--launches", type=Path, required=True)
    ap.add_argument("--joey", type=Path, help="history/joey.json: read its notices instead of the NMS ledger's")
    ap.add_argument("--wide", action="store_true", help="every site with 10 or more orbital launches since 2016, "
                    "not only those with timing figures")
    ap.add_argument("--list", action="store_true", help="list every long case")
    a = ap.parse_args()
    nd, ld = _load(a.joey or a.nms), _load(a.launches)
    recs = ld.get("launches") or ld.get("records") or []
    made = _dt(ld.get("generated_at"))
    sites = _load(ROOT / "history" / "timing.json")["sites"]
    if a.wide:
        sites = wide_sites(recs)
        print("sites:", ", ".join(f"{k} {v['launches']}" for k, v in sorted(sites.items())))
    corridors = _load(ROOT / "history" / "patterns.json")["corridors"]
    led = _load(ROOT / "history" / "ledger.json").get("launches") or []
    flown_inc = [{"lat": x["site"]["lat"], "lon": x["site"]["lon"], "inc": x["inc"]} for x in led
                 if x.get("kind") == "orbital" and x.get("inc") is not None and (x.get("site") or {}).get("lat") is not None]
    charted = {e["id"]: e for e in catalog.chart_events(_load(ROOT / "history" / "history.json"))}
    index = repeats.index(recs, charted)
    cs = cases(nd["notices"], recs, sites, corridors, flown_inc, index, made - timedelta(days=1))
    print(f"{(a.joey or a.nms).name} generated {nd.get('generated_at')}, {len(nd['notices'])} notice versions; launches.json "
          f"generated {ld.get('generated_at')}; cases end before {unlisted._iso(made - timedelta(days=1))}\n")
    short = [c for c in cs if c["class"] == "short"]
    long_ = [c for c in cs if c["class"] == "long"]
    rows = [("Short (6 h or less), shown today", short),
            ("Long (over 6 h, to 24 h), all", long_),
            ("Long, place fits the site's history", [c for c in long_ if c["place"]]),
            ("Long, repeats an earlier launch's area", [c for c in long_ if c["repeat"]]),
            ("Long, place or repeat", [c for c in long_ if c["place"] or c["repeat"]]),
            ("Long, neither", [c for c in long_ if not (c["place"] or c["repeat"])])]
    print("| Notices near a site | A launch flew in a window |\n|---|---|")
    for t, r in rows:
        print(f"| {t} | {pct(r)} |")
    print()
    by_site = defaultdict(list)
    for c in long_:
        if c["place"] or c["repeat"]:
            by_site[c["site"]].append(c)
    print("| Long, place or repeat, by site | Flew |\n|---|---|")
    for s in sorted(by_site):
        print(f"| {s} | {pct(by_site[s])} |")
    print()
    if a.list:
        for c in long_:
            print(json.dumps(c))


if __name__ == "__main__":
    main()
