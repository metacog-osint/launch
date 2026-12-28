"""How far one launch's closure areas lie off the headings flown from its site: the basis of unlisted.HEADING_DEG.

Part A reads NotamForChina's launches (history/nfc.json) from the sites unlisted.places() names, and measures, for each
area past unlisted.NEAR_PAD_NM (rings of 3 or more points no wider than 300 NM), the angle from its bearing to the
nearest heading flown from the site (unlisted.headings() on history/ledger.json), with the launch itself left out, and
again with only the launches before it. Part B replays unlisted.closures() on every notice the site has kept, every
12 h with no schedule at all, so a flown launch's own closures are rows too, with and without the heading test: which
rows lose their site, and whether a launch flew from the named site in their windows. Makes no request, writes nothing.

    python tools/backtest_site_heading.py [--nms DIR/nms-closures.json --launches DIR/launches.json]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import nms, notam, unlisted  # noqa: E402

WIDE_NM = 300   # as backtest_together.py: a ring this wide is a FIR boundary or a whole region


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def _flown(rows: list[dict]) -> list[dict]:
    return [{"lat": x["site"]["lat"], "lon": x["site"]["lon"], "inc": x["inc"], "time": x.get("time")} for x in rows
            if x.get("kind") == "orbital" and x.get("inc") is not None and (x.get("site") or {}).get("lat") is not None]


def part_a(places: dict, flown: list[dict]) -> None:
    offs = {"left out": [], "earlier only": []}
    none = 0
    for lch in _load(ROOT / "history" / "nfc.json")["launches"]:
        s, t = places.get(lch.get("site")), unlisted._dt(lch.get("time"))
        if not s or not t or unlisted.SEA_LAUNCH in lch["site"].lower():
            continue
        lat, lon = s["pad"][1], s["pad"][0]
        rings = [n["ring"] for n in lch.get("notices") or [] if len(n.get("ring") or []) >= 3]
        rings = [r for r in rings if max(notam.haversine_nm(*notam.centroid(r), y, x) for x, y in r) <= WIDE_NM]
        bs = [g["bearing"] for g in unlisted.geometry(lch["site"], [("", r) for r in rings], places)
              if g["nm"] > unlisted.NEAR_PAD_NM]
        if not bs:
            continue
        here = [(f, unlisted._dt(f["time"])) for f in flown
                if f["time"] and notam.haversine_nm(lat, lon, f["lat"], f["lon"]) <= unlisted.LISTED_NM]
        for mode, pool in (("left out", [f for f, ft in here if abs(ft - t) > timedelta(hours=1)]),
                           ("earlier only", [f for f, ft in here if ft < t - timedelta(hours=1)])):
            az = unlisted.headings(pool, {lch["site"]: s}).get(lch["site"])
            if not az:
                none += 1
                continue
            offs[mode].append((round(max(unlisted.heading_off(b, az) for b in bs), 1), lch["site"], lch["time"][:10],
                               lch.get("vehicle")))
    for mode, v in offs.items():
        v.sort(reverse=True)
        x = sorted(o[0] for o in v)
        print(f"A, {mode}: {len(x)} launches; 50% {x[len(x) // 2]}, 95% {x[int(.95 * len(x))]}, 99% "
              f"{x[int(.99 * len(x))]}, most {x[-1]} deg; over {unlisted.HEADING_DEG}: "
              f"{sum(o > unlisted.HEADING_DEG for o in x)}; widest {v[:4]}")
    print(f"A, launches with no earlier launch from the site: {none}")


def part_b(places: dict, flown: list[dict], corridors: list[dict], nms_doc: dict, launches: list[dict]) -> None:
    areas = [a for a in nms.stored_areas(nms_doc) if a.get("issued") and a.get("windows")]
    ring = {a["key"]: a["ring"] for a in areas}
    wins = {a["key"]: unlisted._windows(a) for a in areas}
    issued = {a["key"]: unlisted._dt(a["issued"]) for a in areas}
    fit, head = unlisted.place_fit(corridors, flown), unlisted.headings(flown, places)
    flew = [(unlisted._dt(r["time"]), r) for r in launches
            if r.get("status") == "launched" and r.get("pad") and r.get("time")]
    rows: dict[tuple, tuple] = {}
    t, end = min(issued.values()), unlisted._dt(nms_doc["generated_at"])
    while t < end:
        cur = [a for a in areas if issued[a["key"]] <= t and any(e > t for _, e in wins[a["key"]])]
        old = unlisted.closures(cur, [], places, t, long_fit=fit)
        new = {u["id"]: u for u in unlisted.closures(cur, [], places, t, long_fit=fit, site_headings=head)}
        for u in old:
            rows[(u["site"], tuple(sorted(n["key"] for n in u["notices"])))] = (u, new[u["id"]])
        t += timedelta(hours=12)
    named = [(k, u, n) for k, (u, n) in rows.items() if u["site"]]

    def launch_of(site, keys):
        pad = places[site]["pad"]
        return next((r["label"] for ft, r in flew
                     if notam.haversine_nm(pad[1], pad[0], r["pad"][1], r["pad"][0]) <= unlisted.LISTED_NM
                     and any(s - timedelta(hours=unlisted.BEFORE_H) <= ft <= e for key in keys for s, e in wins[key])), None)
    kept = [(k, launch_of(*k)) for k, _, n in named if n["site"]]
    lost = [(k, launch_of(*k), n) for k, _, n in named if not n["site"]]
    print(f"B, rows naming a site: {len(named)}; still named {len(kept)} ({sum(bool(f) for _, f in kept)} with a launch "
          f"from it in a window), now unclear {len(lost)} ({sum(bool(f) for _, f, _ in lost)} with one)")
    for (site, keys), f, n in lost:
        geo = unlisted.geometry(site, [(k, ring[k]) for k in keys], places)
        print(f"   {n['start'][:16]} {site}: {[(g['key'], g['bearing'], g['nm']) for g in geo]} flew: {f}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nms", type=Path)
    ap.add_argument("--launches", type=Path)
    a = ap.parse_args()
    h = ROOT / "history"
    rows = _load(h / "ledger.json")["launches"]
    places, flown = unlisted.places(rows, _load(h / "timing.json")["sites"]), _flown(rows)
    part_a(places, flown)
    if a.nms and a.launches:
        part_b(places, flown, _load(h / "patterns.json")["corridors"], _load(a.nms), _load(a.launches)["records"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
