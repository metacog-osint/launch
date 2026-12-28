"""What the "names another vehicle" rule (launch/noticename.py, launch-1.66) changes, on stored notices
(docs/validation/names-vehicle.md). Stored copies only; no request.

    python tools/backtest_names_vehicle.py --release DIR
        DIR holds the release `ledger` copies nms-closures.json, ll2-ledger.json, upcoming-store.json, launch-ledger.json

Part 1: every stored FAA NMS notice matched to the launches Launch Library 2 lists as flown, as though they were the
schedule, with the rule and without it. Part 2: every closure stored with a launch (the launch ledger's `closures`),
read against the rule. Each pair taken out is printed with the notice's words, to be read by hand."""
from __future__ import annotations

import argparse
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import live, nms, noticename  # noqa: E402


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def tied(ups, areas, corridors, flown, bias, rule: bool) -> dict:
    keep = noticename.other_vehicle, noticename.TWIN_HOPS
    if not rule:
        noticename.other_vehicle, noticename.TWIN_HOPS = (lambda v, t: None), 0
    try:
        rows = live.match(ups, areas, corridors, [], flown, bias)
    finally:
        noticename.other_vehicle, noticename.TWIN_HOPS = keep
    return {(r["launch"], r["area"], r["area_i"]): r for r in rows if r["level"] != "time" or r.get("named")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--release", required=True, type=Path)
    a = ap.parse_args(argv)
    ll2 = _load(a.release / "ll2-ledger.json")["launches"]
    hist = ROOT / "history"
    corridors = _load(hist / "patterns.json")["corridors"]
    ledger = [x for x in _load(hist / "ledger.json")["launches"]
              if x.get("kind") == "orbital" and x.get("inc") is not None and (x.get("site") or {}).get("lat") is not None]
    flown = [{"lat": x["site"]["lat"], "lon": x["site"]["lon"], "inc": x["inc"]} for x in ledger]
    bias = _load(hist / "inc_bias.json")["samples"]
    areas = nms.stored_areas(_load(a.release / "nms-closures.json"))
    text = {x["id"]: re.sub(r"\s+", " ", x.get("text") or "") for x in areas}
    ups = [{k: x.get(k) for k in ("id", "name", "lat", "lon", "net", "net_precision", "vehicle", "mission")} for x in ll2
           if (x.get("status") or "") in ("Success", "Failure", "Partial Failure") and x.get("net") and x.get("lat") is not None]
    first = min(w["start"] for x in areas for w in x["windows"])[:10]
    ups = [u for u in ups if u["net"] >= first]   # a launch before every stored window can tie to none
    byid = {u["id"]: u for u in ups}
    with ProcessPoolExecutor(2) as ex:
        old, new = ex.map(tied, *zip(*[(ups, areas, corridors, flown, bias, r) for r in (False, True)]))
    out = sorted(set(old) - set(new), key=lambda k: (byid[k[0]]["net"], k[1]))
    print(f"1. notices' areas {len(areas)}, flown launches {len(ups)}; tied pairs without the rule {len(old)}, with it "
          f"{len(new)}: taken out {len(out)}, gained {len(set(new) - set(old))}")
    said = noticename.texts(areas)
    for k in out:
        r, s = old[k], said[k[2]]
        print(f"- {byid[k[0]]['net'][:16]} {byid[k[0]]['name']} | {k[1]} | was {r['level']}"
              f"{', named ' + r['named'] if r.get('named') else ''}{' | by its twin ' + s[1] if s[1] else ''}")
        print("    " + (s[0] and re.sub(r"\s+", " ", s[0]) or text[k[1]])[:170])
    for k in sorted(set(new) - set(old)):
        r = new[k]
        print(f"+ {byid[k[0]]['net'][:16]} {byid[k[0]]['name']} | {k[1]} | now {r['level']}"
              f"{', named ' + r['named'] if r.get('named') else ''} | {r['place_basis'][:160]}")
        print("    " + text[k[1]][:170])
    store = _load(a.release / "upcoming-store.json")
    names = [{"id": x["id"], "name": x.get("name"), "mission": x.get("mission"), "vehicle": x.get("vehicle")} for x in ll2]
    for r in store.get("records") or []:
        f = ((r.get("by_source") or {}).get("ll2") or {}).get("fields") or {}
        i = (r.get("refs") or {}).get("ll2")
        if i and i not in {n["id"] for n in names}:
            names.append({"id": i, "name": f.get("name"), "mission": f.get("mission"), "vehicle": f.get("vehicle")})
    cl = _load(a.release / "launch-ledger.json")["closures"]
    bad = noticename.misnamed(cl, areas, names, live.designators)
    nm = {n["id"]: n["name"] for n in names}
    print(f"\n2. closures stored with a launch {len(cl)} on {len({c['ll2'] for c in cl})} launches; named for another {len(bad)}")
    for c in cl:
        if c["id"] in bad:
            print(f"- {nm.get(c['ll2'])} | {c['area']} | {c['level']} {(c.get('window') or [''])[0][:16]} | names {bad[c['id']]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
