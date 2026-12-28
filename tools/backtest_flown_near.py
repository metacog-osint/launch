"""What counting flown orbits within a degree (live.FLOWN_NEAR) changes against half-degree bins, on stored notices
(docs/validation/flown-near.md). Every stored FAA NMS notice is matched to the launches Launch Library 2 lists as flown,
as though they were the schedule, once with each count. Stored copies only; no request.

    python tools/backtest_flown_near.py --release DIR    # DIR holds nms-closures.json and ll2-ledger.json

Each pair the new count places and the old did not is read against the launch's own flown orbit (GCAT, the launch
within 1 h and 30 NM): "on its orbit" where the area lies within live.AZ_TOL of a launch azimuth of that inclination,
"off its orbit" otherwise, "no GCAT orbit" where GCAT has none. An area placed with another launch too is marked."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import live, nms, notam  # noqa: E402


def binned(flown, lat, lon, within_nm=live.SITE_NM, min_n=live.MIN_FLOWN, near=None):
    """The count before launch-1.50: half-degree bins, `min_n` in one bin."""
    n: dict[float, int] = {}
    for f in flown or []:
        if f.get("inc") is not None and f.get("lat") is not None and notam.haversine_nm(
                lat, lon, f["lat"], f["lon"]) <= within_nm:
            k = round(f["inc"] * 2) / 2
            n[k] = n.get(k, 0) + 1
    return sorted(k for k, c in n.items() if c >= min_n)


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def placed(ups, areas, corridors, flown, bias, count) -> dict:
    keep = live.flown_inclinations
    live.flown_inclinations = count
    try:
        rows = live.match(ups, areas, corridors, [], flown, bias)
    finally:
        live.flown_inclinations = keep
    return {(r["launch"], r["area"]): r for r in rows if r["level"] != "time"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--release", required=True, type=Path)
    a = ap.parse_args(argv)
    nms_doc = _load(a.release / "nms-closures.json")
    ll2 = _load(a.release / "ll2-ledger.json")
    hist = ROOT / "history"
    corridors = _load(hist / "patterns.json")["corridors"]
    ledger = [x for x in _load(hist / "ledger.json")["launches"]
              if x.get("kind") == "orbital" and x.get("inc") is not None and (x.get("site") or {}).get("lat") is not None]
    flown = [{"lat": x["site"]["lat"], "lon": x["site"]["lon"], "inc": x["inc"]} for x in ledger]
    bias = _load(hist / "inc_bias.json")["samples"]
    latest = {}
    for n in nms_doc.get("notices") or []:
        if n.get("type") == "cancel":
            continue
        k = (n.get("number"), n.get("fir"))
        if k not in latest or (n.get("last_updated") or "") > (latest[k].get("last_updated") or ""):
            latest[k] = n
    areas = nms.areas({"notices": list(latest.values())})
    for x in areas:
        x["key"] = x["id"]
    ups = [{"id": x["id"], "name": x.get("name"), "lat": x.get("lat"), "lon": x.get("lon"), "net": x["net"],
            "net_precision": x.get("net_precision"), "vehicle": x.get("vehicle"), "mission": x.get("mission")}
           for x in ll2.get("launches") or []
           if (x.get("status") or "") in ("Success", "Failure", "Partial Failure") and x.get("net") and x.get("lat") is not None]
    old = placed(ups, areas, corridors, flown, bias, binned)
    new = placed(ups, areas, corridors, flown, bias, live.flown_inclinations)
    byid = {u["id"]: u for u in ups}

    def gcat_inc(u):
        t = _dt(u["net"])
        for g in ledger:
            if g.get("time") and abs(_dt(g["time"]) - t) <= timedelta(hours=1) and notam.haversine_nm(
                    u["lat"], u["lon"], g["site"]["lat"], g["site"]["lon"]) <= 30:
                return g["inc"]
        return None

    def judge(k, r):
        u = byid[k[0]]
        inc = gcat_inc(u)
        if inc is None:
            return "no GCAT orbit"
        on = any(live._az_off(r["azimuth"], x) <= live.AZ_TOL for x in live.launch_azimuths(u["lat"], inc))
        return "on its orbit" if on else "off its orbit"

    gained = sorted(set(new) - set(old), key=lambda k: (byid[k[0]]["net"], k[1]))
    lost = sorted(set(old) - set(new))
    by_area_new = Counter(k[1] for k in new)
    verdicts = Counter()
    print(f"notices {len(latest)}, areas {len(areas)}, flown launches {len(ups)}")
    print(f"placed pairs: before {len(old)}, after {len(new)}; gained {len(gained)}, lost {len(lost)}")
    for k in gained:
        r = new[k]
        v = judge(k, r)
        verdicts[v] += 1
        other = " (area placed with another launch too)" if by_area_new[k[1]] > 1 else ""
        print(f"+ {byid[k[0]]['net'][:16]} {byid[k[0]]['name']} | {k[1]} | {r['azimuth']} deg, {r['distance_nm']} NM | {v}{other}")
    for k in lost:
        print(f"- {byid[k[0]]['net'][:16]} {byid[k[0]]['name']} | {k[1]}")
    print("gained by verdict:", dict(verdicts))
    print("launches gaining a placed area:", len({k[0] for k in gained} - {k[0] for k in old}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
