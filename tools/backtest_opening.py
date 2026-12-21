"""What tying a several-day window that opens shortly before the launch (live.opening_match, live.OPENING_H) changes,
on stored notices (docs/validation/opening.md). Every stored FAA NMS notice is matched to the launches Launch Library 2
lists as flown, as though they were the schedule, with OPENING_H at 0 (off) and at each value given. Stored copies
only; no request.

    python tools/backtest_opening.py --release DIR [--hours 6 12 24]   # DIR holds nms-closures.json and ll2-ledger.json

Each pair gained is read against the launch's own flown orbit (GCAT, the launch within 1 h and 30 NM): "on its orbit"
where the area lies within live.AZ_TOL of a launch azimuth of that inclination, or within live.NEAR_PAD_NM of the pad,
"off its orbit" otherwise, "no GCAT orbit" where GCAT has none. An area tied to another launch too is marked."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import live, nms, notam  # noqa: E402


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def placed(ups, areas, corridors, flown, bias, hours: float) -> dict:
    keep = live.OPENING_H
    live.OPENING_H = hours
    try:
        rows = live.match(ups, areas, corridors, [], flown, bias)
    finally:
        live.OPENING_H = keep
    return {(r["launch"], r["area"]): r for r in rows if r["level"] != "time"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--release", required=True, type=Path)
    ap.add_argument("--hours", type=float, nargs="+", default=[6, 12, 24])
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
    text = {x["id"]: x.get("text") or "" for x in areas}
    ups = [{"id": x["id"], "name": x.get("name"), "lat": x.get("lat"), "lon": x.get("lon"), "net": x["net"],
            "net_precision": x.get("net_precision"), "vehicle": x.get("vehicle"), "mission": x.get("mission")}
           for x in ll2.get("launches") or []
           if (x.get("status") or "") in ("Success", "Failure", "Partial Failure") and x.get("net") and x.get("lat") is not None]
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
        if r["distance_nm"] <= live.NEAR_PAD_NM:
            return "on its orbit"
        inc = gcat_inc(u)
        if inc is None:
            return "no GCAT orbit"
        on = any(live._az_off(r["azimuth"], x) <= live.AZ_TOL for x in live.launch_azimuths(u["lat"], inc))
        return "on its orbit" if on else "off its orbit"

    base = placed(ups, areas, corridors, flown, bias, 0)
    print(f"notices {len(latest)}, areas {len(areas)}, flown launches {len(ups)}; placed pairs with the rule off {len(base)}")
    for h in a.hours:
        new = placed(ups, areas, corridors, flown, bias, h)
        gained = sorted(set(new) - set(base), key=lambda k: (byid[k[0]]["net"], k[1]))
        lost = sorted(set(base) - set(new))
        by_area = Counter(k[1] for k in new)
        verdicts = Counter()
        print(f"\n== OPENING_H {h:g}: placed {len(new)}; gained {len(gained)}, lost {len(lost)}")
        for k in gained:
            r = new[k]
            v = judge(k, r)
            verdicts[v] += 1
            other = " (area tied to another launch too)" if by_area[k[1]] > 1 else ""
            print(f"+ {byid[k[0]]['net'][:16]} {byid[k[0]]['name']} | {k[1]} | window {r['window'][0][:16]}-{r['window'][1][:16]}"
                  f" | {r['azimuth']} deg, {r['distance_nm']} NM | {v}{other}")
            print("    " + re.sub(r"\s+", " ", text.get(k[1], ""))[:160])
        for k in lost:
            print(f"- {byid[k[0]]['name']} | {k[1]}")
        print("gained by verdict:", dict(verdicts), "| launches gaining their first placed area:",
              len({k[0] for k in gained} - {k[0] for k in base}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
