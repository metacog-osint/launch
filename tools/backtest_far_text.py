"""What two readings of a notice's own words change in the ties (launch/noticename.py): a far area whose words name no
space activity, or a reentry nobody controls, is not placed by the ground track (not_downrange), and a notice that names
its launch place ties to the one listed launch from there (launch_place). docs/validation/far-text.md, named-place.md.
Stored copies only; no request.

    python tools/backtest_far_text.py --release DIR        every stored FAA NMS notice against the launches flown since
        DIR holds the release `ledger` copies nms-closures.json and ll2-ledger.json
    python tools/backtest_far_text.py --runs DIR           stored runs (DIR/STAMP/snapshot.json) as each was listed
    python tools/backtest_far_text.py --joey               Joey0609's notices against GCAT's orbital launches
    python tools/backtest_far_text.py --places             forum notices naming a launch place against GCAT's launches

Each part matches with the rule off and on, and prints every pair that moves, to be read by hand."""
from __future__ import annotations

import argparse
import functools
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import live, nms, notam, noticename, unlisted, unlistedpath  # noqa: E402

HIST = ROOT / "history"
FLEW = ("Success", "Failure", "Partial Failure")
WORKERS = 6


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


@functools.lru_cache(None)
def ground() -> tuple:
    """(corridors, flown, bias, ledger rows, timing sites), as the collect run passes them to live.match."""
    led = _load(HIST / "ledger.json")["launches"]
    flown = [{"lat": x["site"]["lat"], "lon": x["site"]["lon"], "inc": x["inc"]} for x in led
             if x.get("kind") == "orbital" and x.get("inc") is not None and (x.get("site") or {}).get("lat") is not None]
    return (_load(HIST / "patterns.json")["corridors"], flown, _load(HIST / "inc_bias.json"), led,
            _load(HIST / "timing.json")["sites"])


def matched(on: bool, ups, areas, g, recent=()) -> list[dict]:
    keep = noticename.not_downrange, noticename.launch_place
    if not on:
        noticename.not_downrange, noticename.launch_place = (lambda a, t=None: None), (lambda t: None)
    try:
        return live.match(ups, areas, g[0], list(recent), g[1], g[2].get("samples"), g[2].get("area_samples"))
    finally:
        noticename.not_downrange, noticename.launch_place = keep


def ties(rows) -> dict:
    return {(r["launch"], r["area"], r["area_i"]): r for r in rows if r["level"] != "time" or r.get("named")}


def words(a: dict, n: int = 150) -> str:
    return re.sub(r"\s+", " ", a.get("text") or "")[:n]


def show(old: dict, new: dict, areas, names) -> None:
    for sign, a, b in (("-", old, new), ("+", new, old)):
        for k in sorted(set(a) - set(b), key=lambda k: (a[k]["net"], k[1])):
            r = a[k]
            print(f"{sign} {r['net'][:16]} {names.get(k[0])} | {k[1]} | {r['distance_nm']} NM | {r['place_basis'][:110]}")
            print("    " + words(areas[k[2]]))
    same = [k for k in old if k in new and old[k]["place_basis"] != new[k]["place_basis"]]
    print(f"tied both ways for another reason: {len(same)}")
    for k in same:
        print(f"  {names.get(k[0])} | {k[1]} | {old[k]['place_basis'][:90]} -> {new[k]['place_basis'][:90]}")


def release(d: Path) -> None:
    g = ground()
    areas = nms.stored_areas(_load(d / "nms-closures.json"))
    first = min(w["start"] for x in areas for w in x["windows"])[:10]
    ups = [{k: x.get(k) for k in ("id", "name", "lat", "lon", "net", "net_precision", "vehicle", "mission")}
           for x in _load(d / "ll2-ledger.json")["launches"]
           if (x.get("status") or "") in FLEW and (x.get("net") or "") >= first and x.get("lat") is not None]
    with ProcessPoolExecutor(2) as ex:
        old, new = map(ties, ex.map(matched, (False, True), *zip(*[(ups, areas, g)] * 2)))
    far = [r for r in old.values() if r.get("track") and r["distance_nm"] > live.PLACE_NM]
    print(f"{len(areas)} areas, {len(ups)} flown launches; tied pairs {len(old)} -> {len(new)}; "
          f"placed by the ground track beyond {live.PLACE_NM} NM before: {len(far)}")
    show(old, new, areas, {u["id"]: u["name"] for u in ups})


@functools.lru_cache(None)
def _tool():
    """tools/launch.py, whose name is the package's."""
    sys.path.insert(0, str(ROOT / "tools"))
    import backtest_paths
    return backtest_paths._launch_tool()


def _run(p: Path) -> dict:
    twin, seen = noticename.is_twin, {}   # the same areas are compared several times a run

    def once(ring, sp, other, osp):
        k = id(ring), tuple(sp), id(other), tuple(osp)
        if k not in seen:
            seen[k] = twin(ring, sp, other, osp)
        return seen[k]
    noticename.is_twin = once
    try:
        return _run_one(p)
    finally:
        noticename.is_twin = twin


def _run_one(p: Path) -> dict:
    tool = _tool()
    snap, g = _load(p / "snapshot.json"), ground()
    now = datetime.fromisoformat(snap["generated_at"].replace("Z", "+00:00"))
    areas = (list((snap.get("cordon") or {}).get("areas") or []) + live.tfr_areas(snap.get("tfr") or [], {})
             + nms.areas(snap.get("nms") or {}, {t["id"] for t in snap.get("tfr") or []}, g[4]))
    ups = tool.ll2_upcoming(snap)
    out = {"at": snap["generated_at"], "names": {u["id"]: u.get("name") for u in ups}}
    places = unlisted.places(g[3], g[4])
    named = live.disposal_named(areas, ups)
    keep = noticename.not_downrange
    for lab, on in (("old", False), ("new", True)):
        rows = matched(on, ups, areas, g, (snap.get("orbit") or {}).get("launches") or [])
        un = unlisted.closures(areas, (snap.get("schedule") or {}).get("records") or [], places, now, matches=rows,
                               long_fit=unlisted.place_fit(g[0], g[1]))
        noticename.not_downrange = keep if on else (lambda a, t=None: None)
        try:
            unlistedpath.downrange(un, areas, rows, g[1], now, named)
        finally:
            noticename.not_downrange = keep
        marks = [dict(a) for a in areas]
        live.disposal(marks, rows, un, live.disposal_sites(g[3]), named)
        out[lab] = {"ties": {k[:2]: {"net": r["net"], "nm": r["distance_nm"], "basis": r["place_basis"],
                                     "words": words(areas[k[2]])} for k, r in ties(rows).items()},
                    "rows": {(u["id"], n["key"]) for u in un for n in u["notices"]},
                    "disposal": {(a.get("key") or a.get("id"), a["disposal"]["by"]) for a in marks if a.get("disposal")}}
    return out


def runs(d: Path) -> None:
    ps = sorted(p for p in d.iterdir() if (p / "snapshot.json").exists())
    with ProcessPoolExecutor(WORKERS) as ex:
        res = list(ex.map(_run, ps))
    print(f"{len(res)} stored runs, {res[0]['at']} to {res[-1]['at']}")
    for sign, a, b in (("-", "old", "new"), ("+", "new", "old")):
        seen: dict = defaultdict(list)
        for r in res:
            for k in set(r[a]["ties"]) - set(r[b]["ties"]):
                seen[k].append((r["at"], r["names"].get(k[0]), r[a]["ties"][k]))
        for k, v in sorted(seen.items(), key=lambda x: x[1][0][0]):
            print(f"{sign} {v[0][1]} | {k[1]} | {v[0][2]['nm']} NM | {len(v)} runs, {v[0][0]} to {v[-1][0]}\n"
                  f"    {v[0][2]['basis'][:120]}\n    {v[0][2]['words']}")
        for what in ("rows", "disposal"):
            c = Counter(k for r in res for k in r[a][what] - r[b][what])
            print(f"{sign} {what}: {dict(c)}")


def _joey(q: tuple) -> tuple[dict, dict, dict, list]:
    g = ground()
    ups = [{"id": x["id"], "name": f"{x['vehicle_raw']} {x['flight']}", "lat": x["site"]["lat"], "lon": x["site"]["lon"],
            "net": x["time"], "net_precision": "Minute", "vehicle": x["vehicle_raw"], "mission": x["mission"]}
           for x in g[3] if x.get("kind") == "orbital" and q[0] <= (x.get("time") or "")[:7] < q[1]
           and (x.get("site") or {}).get("lat") is not None]
    areas = [a for a in nms.areas({"notices": [n for n in _load(HIST / "joey.json")["notices"] if n.get("type") != "cancel"]})
             if any(w["start"][:7] <= q[1] and w["end"][:7] >= q[0] for w in a["windows"])]
    old, new = (ties(matched(on, ups, areas, g)) for on in (False, True))
    return old, new, {u["id"]: u["name"] for u in ups}, areas


def joey() -> None:
    q = ["2020-12", "2022-01", "2022-10", "2023-07", "2024-03", "2024-10", "2025-04", "2025-10", "2026-04", "2027-01"]
    with ProcessPoolExecutor(WORKERS) as ex:
        res = list(ex.map(_joey, zip(q, q[1:])))
    far = [r for old, *_ in res for r in old.values() if r.get("track") and r["distance_nm"] > live.PLACE_NM]
    print(f"tied pairs {sum(len(x[0]) for x in res)} -> {sum(len(x[1]) for x in res)}; placed by the ground track beyond "
          f"{live.PLACE_NM} NM before: {len(far)}")
    for old, new, names, areas in res:
        if set(old) != set(new):
            show(old, new, areas, names)


def places() -> None:
    """Notices whose text names a launch place, with a window of WINDOW_MAX_H or less, against GCAT's launches of every
    kind from there: how many fall in the notice's windows, and whether the vehicle the text names is the one flown."""
    led = [x for x in _load(HIST / "ledger.json")["launches"] if x.get("time") and (x.get("site") or {}).get("lat") is not None]
    seen, c, odd = set(), Counter(), []
    for src in ("nsf_notams", "nk_notams", "joey"):
        for n in _load(HIST / f"{src}.json")["notices"]:
            at, k = noticename.launch_place(n.get("text")), (n.get("number"), (n.get("start") or "")[:10])
            if not at or k in seen or n.get("type") == "cancel" or not n.get("start") or not n.get("end"):
                continue
            seen.add(k)
            wins = [(live._dt(s), live._dt(e)) for s, e in
                    notam.schedule_windows(n.get("schedule"), n["start"], n["end"]) or [(n["start"], n["end"])]]
            wins = [(s, e) for s, e in wins if e - s <= timedelta(hours=live.WINDOW_MAX_H)]
            if not wins:
                c["only windows over 6 h"] += 1
                continue
            hits = [x for x in led if any(s <= live._dt(x["time"]) <= e for s, e in wins)
                    and notam.haversine_nm(x["site"]["lat"], x["site"]["lon"], at[1], at[2]) <= live.SITE_NM]
            if len(hits) != 1:
                c[f"{len(hits)} launches in its windows"] += 1
                continue
            said = noticename.vehicles(n.get("text"))
            other = noticename.other_vehicle(hits[0].get("vehicle") or hits[0]["vehicle_raw"], n.get("text"))
            c["one launch, " + ("another vehicle" if other else "the vehicle named" if said else "no vehicle read")] += 1
            if other:
                odd.append((n["number"], hits[0]["time"], hits[0]["vehicle_raw"], words(n)))
    print(f"{len(seen)} notices naming a launch place: {dict(c)}")
    for x in odd:
        print("  ", *x)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--release", type=Path)
    ap.add_argument("--runs", type=Path)
    ap.add_argument("--joey", action="store_true")
    ap.add_argument("--places", action="store_true")
    a = ap.parse_args(argv)
    if a.release:
        release(a.release)
    if a.runs:
        runs(a.runs)
    if a.joey:
        joey()
    if a.places:
        places()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
