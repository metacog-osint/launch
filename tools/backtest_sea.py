"""How many sea and coastal warnings join a launch (launch/seawarn.py targets()), against the same warnings with their
windows moved by 7 to 42 days either way, so that every match is chance. Reads committed files only, makes no request.
Launch times, sites and kinds are GCAT's (history/ledger.json).

    python tools/backtest_sea.py
"""
from __future__ import annotations

import collections
import json
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import programs as P, seawarn as S  # noqa: E402

DAYS = [d for d in range(-42, 43, 7) if d]


def launches() -> list[dict]:
    out = []
    for g in json.loads((ROOT / "history" / "ledger.json").read_text(encoding="utf-8"))["launches"]:
        kind, s = P.launch_kind(g.get("kind"), g.get("category")), g.get("site") or {}
        if g.get("time") and s.get("lat") is not None and kind != P.COMBAT_LAUNCH:
            out.append({"tag": g["tag"], "time": S._dt(g["time"]), "orbital": kind == P.ORBITAL,
                        "country": g.get("country"), "pad": [s["lon"], s["lat"]]})
    return out


def joins(doc: dict, xs: list[dict], days: int) -> collections.Counter:
    """{(what the warning names, orbital or not): warnings joined} with every window moved by `days`."""
    move = lambda t: S._iso(S._dt(t) + timedelta(days=days))
    moved = {"warnings": [{**w, "windows": [[move(a), move(b)] for a, b in w["windows"]]} for w in doc["warnings"]]}
    by, _, _ = S.targets(moved, xs)
    orbital = {x["tag"]: x["orbital"] for x in xs}
    return collections.Counter((w["hazard"], "orbital" if orbital[t] else "missile or suborbital") for t, ws in by.items() for w in ws)


def main() -> int:
    doc, xs = json.loads((ROOT / "history" / "sea_warnings.json").read_text(encoding="utf-8")), launches()
    real, chance = joins(doc, xs, 0), collections.Counter()
    for d in DAYS:
        chance += joins(doc, xs, d)
    print("| Warning names | Launch | Joined | Joined by chance |\n|---|---|---|---|")
    for k in sorted(real | chance):
        print(f"| {k[0]} | {k[1]} | {real[k]} | {chance[k] / len(DAYS):.1f} |")
    print(f"| all | | {real.total()} | {chance.total() / len(DAYS):.1f} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
