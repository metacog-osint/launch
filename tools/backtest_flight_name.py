"""What reading a vehicle's name without its version, and its flight number, changes in the ties (live.vehicle_pattern,
live.flight_pattern): "STARSHIP FLT-16" for a listing named "Starship V3 | ... (Starship Flight 16)".
docs/validation/flight-name.md. Stored copies only; no request.

    python tools/backtest_flight_name.py --release DIR     every stored FAA NMS notice against the launches flown since
        DIR holds the release `ledger` copies nms-closures.json and ll2-ledger.json
    python tools/backtest_flight_name.py --runs DIR        stored runs (DIR/STAMP/snapshot.json) as each was listed
    python tools/backtest_flight_name.py --texts DIR       stored texts that number a flight against the launches flown

Each part matches with the readings off and on, and prints every pair that moves, to be read by hand."""
from __future__ import annotations

import argparse
import contextlib
import json
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

from launch import live, nms, noticename, predictions, timing, unlisted, unlistedpath  # noqa: E402

import backtest_far_text as far  # noqa: E402
import backtest_named as stored  # noqa: E402

NUMBERED = re.compile(r"\b([A-Z][A-Z0-9 -]{3,20}?)[\s'\"(-]*(?:FLIGHT|FLT)[\s'\"-]*(\d{1,3})\b")


@contextlib.contextmanager
def names(on: bool):
    """The readings as they are, or as they were: a version of one letter only, no flight number, no "STLK"."""
    keep = live.VERSION, live.flight_number, live.designators
    if not on:
        live.VERSION, live.flight_number = re.compile("[A-Z]"), lambda u: None
        live.designators = lambda u: [re.compile(p.pattern.replace("|STLK", "")) for p in keep[2](u)]
    try:
        yield
    finally:
        live.VERSION, live.flight_number, live.designators = keep


def matched(on: bool, ups, areas, g, recent=()) -> list[dict]:
    with names(on):
        return live.match(ups, areas, g[0], list(recent), g[1], g[2].get("samples"), g[2].get("area_samples"))


def pairs(rows) -> dict:
    return {(r["launch"], r["area"], r["area_i"]): r for r in rows}


def tied(r: dict | None) -> str | None:
    """How a row holds its launch: its level, else the name; None for a coincidence of time."""
    return None if r is None else r["level"] if r["level"] != "time" else r.get("named_by")


def moves(old: dict, new: dict) -> list[tuple]:
    return [(k, tied(old.get(k)), tied(new.get(k))) for k in sorted(set(old) | set(new), key=str)
            if tied(old.get(k)) != tied(new.get(k))]


def release(d: Path) -> None:
    g, areas = far.ground(), nms.stored_areas(far._load(d / "nms-closures.json"))
    first = min(w["start"] for x in areas for w in x["windows"])[:10]
    ups = [{k: x.get(k) for k in ("id", "name", "lat", "lon", "net", "net_precision", "vehicle", "mission")}
           for x in far._load(d / "ll2-ledger.json")["launches"]
           if (x.get("status") or "") in far.FLEW and (x.get("net") or "") >= first and x.get("lat") is not None]
    with ProcessPoolExecutor(2) as ex:
        old, new = map(pairs, ex.map(matched, (False, True), *zip(*[(ups, areas, g)] * 2)))
    lab = {u["id"]: u["name"] for u in ups}
    print(f"{len(areas)} areas, {len(ups)} flown launches; tied {sum(map(bool, map(tied, old.values())))} -> "
          f"{sum(map(bool, map(tied, new.values())))}")
    for k, a, b in moves(old, new):
        r = new.get(k) or old[k]
        print(f"{a} -> {b} | {r['net'][:16]} {lab[k[0]]} | {k[1]} | {r['window'][0][5:16]}-{r['window'][1][11:16]} | "
              f"{r['distance_nm']} NM {r['azimuth']} | {far.words(areas[k[2]], 90)}")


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
    snap, g = far._load(p / "snapshot.json"), far.ground()
    now = datetime.fromisoformat(snap["generated_at"].replace("Z", "+00:00"))
    areas = (list((snap.get("cordon") or {}).get("areas") or []) + live.tfr_areas(snap.get("tfr") or [], {})
             + nms.areas(snap.get("nms") or {}, {t["id"] for t in snap.get("tfr") or []}, g[4]))
    ups = far._tool().ll2_upcoming(snap)
    places, out = unlisted.places(g[3], g[4]), {"at": snap["generated_at"], "names": {u["id"]: u.get("name") for u in ups}}
    for on in (False, True):
        mine = [dict(a) for a in areas]
        rows = matched(on, ups, mine, g, (snap.get("orbit") or {}).get("launches") or [])
        with names(on):
            named = live.disposal_named(mine, ups)
        timing.settle(mine, rows, ups, g[4])
        un = unlisted.closures(mine, (snap.get("schedule") or {}).get("records") or [], places, now, matches=rows,
                               long_fit=unlisted.place_fit(g[0], g[1]))
        unlistedpath.downrange(un, mine, rows, g[1], now, named)
        live.disposal(mine, rows, un, live.disposal_sites(g[3]), named)
        by = defaultdict(list)
        for r in rows:
            by[r["launch"]].append(r)
        calls = {i: predictions._liftoff(ms, mine, None) for i, ms in by.items()}
        out[on] = {"ties": {k[:2]: (tied(r), r["net"], r["window"], r["distance_nm"], far.words(mine[k[2]], 90))
                            for k, r in pairs(rows).items() if tied(r)},
                   "liftoff": {(i, c.get("value"), c.get("area")) for i, c in calls.items() if c.get("made")},
                   "rows": {(u["id"], n["key"]) for u in un for n in u["notices"]},
                   "disposal": {(a.get("key") or a.get("id"), a["disposal"]["by"], a["disposal"].get("launch"))
                                for a in mine if a.get("disposal")}}
    return out


def runs(d: Path) -> None:
    ps = sorted(p for p in d.iterdir() if (p / "snapshot.json").exists())
    with ProcessPoolExecutor(far.WORKERS) as ex:
        res = list(ex.map(_run, ps))
    print(f"{len(res)} stored runs, {res[0]['at']} to {res[-1]['at']}")
    seen: dict = defaultdict(list)
    for r in res:
        a, b = r[False]["ties"], r[True]["ties"]
        for k in set(a) | set(b):
            x, y = (a.get(k) or [None])[0], (b.get(k) or [None])[0]
            if x != y:
                seen[(k, x, y)].append((r["at"], r["names"].get(k[0]), b.get(k) or a[k]))
    for (k, x, y), v in sorted(seen.items(), key=lambda t: (t[1][0][0], str(t[0]))):
        t = v[0][2]
        print(f"{x} -> {y} | {v[0][1]} | {k[1]} | {t[3]} NM | NET {t[1][5:16]} window {t[2][0][5:16]} | {len(v)} runs, "
              f"{v[0][0][5:16]} to {v[-1][0][5:16]} | {t[4]}")
    for what in ("liftoff", "rows", "disposal"):
        for sign, a, b in (("-", False, True), ("+", True, False)):
            c = Counter(k for r in res for k in r[a][what] - r[b][what])
            for k, n in sorted(c.items(), key=str):
                print(f"{sign} {what} {n} runs: {k}")


def texts(d: Path) -> None:
    """Notices whose text numbers a flight of a vehicle, against the flown launches with a flight number in their name."""
    ups = [x for x in far._load(d / "ll2-ledger.json")["launches"]
           if (x.get("status") or "") in far.FLEW and live.flight_number(x) is not None]
    seen, c = set(), Counter()
    for src, doc in [("nms", far._load(d / "nms-closures.json"))] + [(k, far._load(far.HIST / f)) for k, f in
                                                                    stored.HISTORY.items()]:
        for n in stored.notices(doc):
            t, k = n["text"], n.get("number") or n.get("notam") or n.get("id")
            if (k, t[:60]) in seen or not re.search(r"(?i)\b(?:FLIGHT|FLT)[\s'-]*\d{1,3}\b", t):
                continue
            seen.add((k, t[:60]))
            hit = [u for u in ups if (live.named_in(u, t) or ("", ""))[1] == "flight"]
            c["no flown launch has the flight it numbers" if not hit else f"{len(hit)} launch"] += 1
            inside = [u for u in hit if any(s - timedelta(hours=1) <= live._dt(u["net"]) <= e for s, e in stored.windows(n))]
            if hit:
                c["its time in a window" if inside else "its time in none"] += 1
            print(src, k, "|", "; ".join(f"{u['name']} {u['net'][:16]}{'' if u in inside else ' (not in a window)'}" for u in hit)
                  or "-", "|", " ".join(m.group(0) for m in NUMBERED.finditer(t.upper()))[:80])
    print(f"{len(seen)} notices: {dict(c)}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    for x in ("release", "runs", "texts"):
        ap.add_argument(f"--{x}", type=Path)
    a = ap.parse_args(argv)
    for x, f in (("release", release), ("runs", runs), ("texts", texts)):
        if getattr(a, x):
            f(getattr(a, x))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
