"""How often a notice that names a launch's vehicle belongs to the one launch of that vehicle in its windows
(live.only_one, docs/validation/named.md). Every stored notice text that names a vehicle is read against the launches
that flew, as though they were the schedule, whatever the notice's place. Stored copies only; no request.

    python tools/backtest_named.py --launches launches.json --nms nms-closures.json

Prints one line a notice: the launch it ties, why none, and the pad's distance from its first area. Whether a tie is the
right launch is for a reader: the text often carries the flight's own number."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import live, notam  # noqa: E402

HISTORY = {"Joey0609": "joey.json", "charted": "history.json", "archived": "wayback.json",
           "published": "published_notices.json"}


def notices(o):
    """Every stored notice with a text in a JSON document, wherever it sits."""
    if isinstance(o, dict):
        if isinstance(o.get("text"), str) and len(o["text"]) > 30:
            yield o
        for v in o.values():
            yield from notices(v)
    elif isinstance(o, list):
        for v in o:
            yield from notices(v)


def windows(n: dict) -> list:
    """A notice's windows: its schedule's, else its whole span."""
    start, end = n.get("start") or n.get("from"), n.get("end") or n.get("to")
    if n.get("windows"):
        ws = [(w["start"], w["end"]) for w in n["windows"]]
    elif start and end:
        ws = notam.schedule_windows(n.get("schedule"), start, end) or [(start, end)]
    else:
        ws = []
    return [(live._dt(s), live._dt(e)) for s, e in ws]


def listed(records: list[dict]) -> list[dict]:
    """The flown launches with a time to the minute, as schedule rows. GCAT's short names are spelled as notices do."""
    return [{"id": r["gcat"], "vehicle": re.sub(r"^LM-", "Long March ", r["vehicle"]), "net": r["time"],
             "lat": r["pad"][1], "lon": r["pad"][0], "site": r.get("site")}
            for r in records if r.get("status") == "launched" and r.get("pad") and r.get("gcat") and r.get("vehicle")
            and (r.get("time_basis") or "time") == "time" and len(r.get("time") or "") >= 16]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--launches", required=True)
    ap.add_argument("--nms", required=True)
    a = ap.parse_args()
    read = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))
    ups, seen, counts = listed(read(a.launches)["records"]), set(), Counter()
    vehicles = {u["vehicle"] for u in ups}
    docs = [("NMS", read(a.nms))] + [(k, read(ROOT / "history" / f)) for k, f in HISTORY.items()]
    for source, doc in docs:
        for n in notices(doc):
            nid, text = n.get("number") or n.get("notam") or n.get("id"), n["text"]
            if (nid, text[:60]) in seen:
                continue
            seen.add((nid, text[:60]))
            hit = {v for v in vehicles if live.named_in({"vehicle": v}, text)}
            named = [u for u in ups if u["vehicle"] in hit]
            if not named:
                continue
            ws = windows(n)
            inside = [u for u in named if any(s <= live._dt(u["net"]) <= e for s, e in ws)]
            tied = [u for u in inside if live.only_one(u, named, text, ws)]
            why = ("tied" if tied else "no window read" if not ws else "no such launch in its windows" if not inside
                   else "several launches fit" if len(inside) > 1 else f"window over {live.WINDOW_MAX_H} h")
            counts[why] += 1
            ring = n.get("ring") or (n.get("rings") or [None])[0]
            for u in tied or inside[:3] or [None]:
                far = ""
                if u and ring:
                    la, lo = notam.centroid(ring)
                    far = f"{notam.haversine_nm(u['lat'], u['lon'], la, lo):,.0f} NM"
                print(source, nid, why, *((u["id"], u["site"], u["vehicle"], u["net"], far) if u else ()), "|",
                      " ".join(text.split())[:230])
            for u in tied:
                counts[("launch", u["id"])] += 1
    print({k: v for k, v in counts.items() if isinstance(k, str)},
          "launches tied:", sum(1 for k in counts if isinstance(k, tuple)))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
