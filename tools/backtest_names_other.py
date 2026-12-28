"""What the "names another launch" guard (live.names_other, launch-1.51) changes, on stored notices
(docs/validation/names-other.md). Every stored FAA NMS notice is matched to the launches Launch Library 2 lists as flown,
as though they were the schedule, once with the guard and once without. Stored copies only; no request.

    python tools/backtest_names_other.py --release DIR    # DIR holds nms-closures.json and ll2-ledger.json

Each pair the guard takes out (placed, or named by the vehicle, without it; time only with it) is printed with the
launch the notice names, so it can be read against the text: "right" where the named launch is a different one flown in
the notice's windows, which the notice was for."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import live, nms  # noqa: E402


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def tied(ups, areas, corridors, flown, bias, guard: bool) -> dict:
    keep = live.names_other
    if not guard:
        live.names_other = lambda u, named: None
    try:
        rows = live.match(ups, areas, corridors, [], flown, bias)
    finally:
        live.names_other = keep
    return {(r["launch"], r["area"]): r for r in rows if r["level"] != "time" or r.get("named")}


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
    old = tied(ups, areas, corridors, flown, bias, False)
    new = tied(ups, areas, corridors, flown, bias, True)
    byid = {u["id"]: u for u in ups}
    text = {x["id"]: x.get("text") or "" for x in areas}
    wins = {x["id"]: live._windows_of(x) for x in areas}
    pats = [(u["id"], live.designators(u)) for u in ups]
    lost = sorted(set(old) - set(new), key=lambda k: (byid[k[0]]["net"], k[1]))
    gained = sorted(set(new) - set(old))
    print(f"notices {len(latest)}, areas {len(areas)}, flown launches {len(ups)}")
    print(f"tied pairs (placed or named): without the guard {len(old)}, with it {len(new)}; "
          f"taken out {len(lost)}, gained {len(gained)}")
    verdicts = {"right": 0, "read by hand": 0}
    for k in lost:
        up = text[k[1]].upper()
        owners = [lid for lid, ps in pats if lid != k[0] and any(p.search(up) for p in ps)]
        flew_in = [lid for lid in owners if any(s - (live.timedelta(hours=live.BEFORE_H)) <= live._dt(byid[lid]["net"]) <= e
                                                 for s, e in wins[k[1]])]
        v = "right" if flew_in else "read by hand"
        verdicts[v] += 1
        r = old[k]
        print(f"- {byid[k[0]]['net'][:16]} {byid[k[0]]['name']} | {k[1]} | was {r['level']}"
              f"{', named ' + r['named'] if r.get('named') else ''} | names {[byid[x]['name'] for x in owners]}"
              f"{' (flew in its window)' if flew_in else ''} | {v}")
        print("    " + re.sub(r"\s+", " ", text[k[1]])[:200])
    for k in gained:
        print(f"+ {byid[k[0]]['name']} | {k[1]}")
    print("taken out by verdict:", verdicts)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
