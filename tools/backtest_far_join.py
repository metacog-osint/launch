"""Back-test of catalog.far_join(): forum-quoted notices whose areas lie beyond JOEY_NM of the pads their window holds.

Replays the History build on the history files (tools/launch.py index_from) and reads what forum_targets() was given.
For each notice that names a state, has an area, and that no other join took, it lists the timed orbital launches
whose time its window holds and whose pad lies beyond JOEY_NM, and asks whether the ground track of each launch's
inclination passes the area (live.track_fit, either branch). Launches of the state the notice names are the join;
launches of any other state are the control, the rate at which a track fits by chance.

    python tools/backtest_far_join.py [--json OUT]
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import catalog as C, live, notam, programs as P  # noqa: E402


def replay(root: Path) -> tuple:
    spec = importlib.util.spec_from_file_location("launch_tool", root / "tools" / "launch.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    seen: dict = {}
    orig = C.forum_targets

    def wrap(*a, **k):
        seen["args"] = a
        seen["result"] = orig(*a, **k)
        return seen["result"]

    C.forum_targets = wrap
    try:
        ledger = json.loads((root / "history" / "ledger.json").read_text(encoding="utf-8"))
        tool.index_from(root, {"generated_at": "2026-12-25T00:00:00Z"}, ledger)
    finally:
        C.forum_targets = orig
    return seen["args"], seen["result"]


def pairs(doc: dict, gcat: list[dict], g_info: dict, taken: set) -> list[dict]:
    tol = timedelta(hours=C.JOEY_TOL_HOURS)
    out = []
    for n in doc.get("notices") or []:
        if C.forum_kept(n) or n["id"] in taken or not n.get("named_states"):
            continue
        s, e, rings = C._dt(n.get("start")), C._dt(n.get("end")), [r for r in n.get("rings") or [] if len(r) >= 3]
        if not (s and e and rings):
            continue
        opens = notam.schedule_windows(n.get("schedule"), n["start"], n["end"]) if n.get("schedule") else None
        wins = [(C._dt(a), C._dt(b)) for a, b in opens] if opens else [(s, e)]
        cs = C._ring_centres(n)
        for g in gcat:
            gi = g_info[g["id"]]
            t = C._dt(gi["time"])
            if (not t or not g.get("time") or not g.get("inc") or not gi["pad"] or gi.get("kind") != P.ORBITAL
                    or not any(a - tol <= t <= b + tol for a, b in wins)):
                continue
            d = min(notam.haversine_nm(la, lo, gi["pad"][1], gi["pad"][0]) for la, lo in cs)
            if d <= C.JOEY_NM:
                continue
            fit = any(live.track_fit(gi["pad"][1], gi["pad"][0], t, [(g["inc"], north)], r, wins)
                      for north in (True, False) for r in rings)
            out.append({"id": n["id"], "tag": g["tag"], "same": g.get("country") in n["named_states"], "fit": fit,
                        "nm": round(d)})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    args = ap.parse_args()
    (doc, gcat, g_info, *_), (by, counts) = replay(ROOT)
    joined = {(t, n["id"]) for t, ns in by.items() for n in ns if (n.get("join") or {}).get("by") == "track"}
    taken = {n["id"] for ns in by.values() for n in ns if (n.get("join") or {}).get("by") != "track"}
    ps = pairs(doc or {}, gcat, g_info, taken)
    same = [p for p in ps if p["same"]]
    other = [p for p in ps if not p["same"]]
    rate = sum(p["fit"] for p in other) / max(len(other), 1)
    cands = defaultdict(int)
    for p in same:
        cands[p["id"]] += 1
    chance = sum((cands[i] - 1) * rate for _, i in joined)
    out = {"notices": counts["notices"], "by_track": counts.get("by_track", 0), "unjoined": counts["unjoined"],
           "same_state_pairs": len(same), "same_state_fits": sum(p["fit"] for p in same),
           "other_state_pairs": len(other), "other_state_fits": sum(p["fit"] for p in other),
           "chance_rate": round(rate, 3), "expected_by_chance": round(chance, 1),
           "joins": sorted(f"{i} -> {t}" for t, i in joined)}
    print(json.dumps({k: v for k, v in out.items() if k != "joins"}, indent=1))
    if args.json:
        Path(args.json).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
