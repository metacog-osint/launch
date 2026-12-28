"""Back-test of the date-only notice join (launch/catalog.py day_join()): a notice no timed launch joined and a flight
GCAT gives a date and no time.

    python tools/backtest_day_join.py [--weeks 12]

Reads history/ledger.json, history/nsf_notams.json, history/nk_notams.json and history/joey.json. Lists every join, and
counts what chance would join: the same notices with their windows moved by whole weeks, 1 to `--weeks` either way,
which keeps the hours of the day and the day of the week. The pad is GCAT's site point. A flight fired in combat is left out, as in the index.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from launch import catalog as C  # noqa: E402


def load(name: str) -> dict:
    return json.loads((ROOT / "history" / name).read_text(encoding="utf-8"))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--weeks", type=int, default=12)
    weeks = ap.parse_args(argv).weeks
    noticed, info = [], {}
    for g in load("ledger.json")["launches"]:
        s = g.get("site") or {}
        if g.get("source") != "gcat" or g.get("category") == "Weapon" or s.get("lat") is None:
            continue
        noticed.append(g)
        info[g["id"]] = {"time": g.get("time") or f"{g['date']}T00:00:00Z", "pad": [s["lon"], s["lat"]]}
    by_state: dict[str, list] = {}
    for g in noticed:
        by_state.setdefault(g.get("country"), []).append(g)
    notices = {}
    for name in ("nsf_notams.json", "nk_notams.json", "joey.json"):
        for n in load(name)["notices"]:
            if not C.forum_kept(n):
                notices.setdefault((n.get("number"), n.get("start"), str(n.get("rings"))), n)
    print(f"{len(notices)} notices, {sum(1 for g in noticed if not g.get('time'))} flights with a date and no time")

    def joins(days: int) -> list:
        out, move = [], timedelta(days=days)
        for n in notices.values():
            a, b = C._dt(n.get("start")), C._dt(n.get("end"))
            if not (a and b) or not n.get("issuing_state"):
                continue
            tag, j = C.day_join({**n, "start": C._iso(a + move), "end": C._iso(b + move)}, by_state.get(n["issuing_state"], []), info)
            if tag:
                out.append((n, tag, j))
        return out

    flights = {g["tag"]: g for g in noticed}
    for n, tag, j in joins(0):
        g = flights[tag]
        reach = f"GCAT range {g['range_km'] / 1.852:,.0f} NM" if g.get("range_km") else "no range"
        print(f"  {n['id']}, {n['start']} to {n['end']}: {tag} {g['vehicle_raw']}, {g['site']['name']}, {j['nm']:,} NM ({reach})")
    moved = [len(joins(7 * k * s)) for k in range(1, weeks + 1) for s in (1, -1)]
    print(f"windows moved by 1 to {weeks} weeks either way: {sum(moved)} joins in {len(moved)} runs, "
          f"{sum(moved) / len(moved):.2f} a run, most {max(moved)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
