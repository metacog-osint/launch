"""Back-test of the missile test area label (launch/testareas.py): since 2022, how many of GCAT's missile test and
suborbital flights had a labelled closure open at their time, and how many labelled closures had no such flight.

    python tools/backtest_tests.py [NMS_CLOSURES_JSON] [--json]

Closures: every notice Launch holds with an area of its own (the map's charted notices, Joey0609/notams, the NASASpaceflight
forum's quoted NOTAMs, archived FAA TFRs and NGA warnings, and the kept NMS notices when that file is given), one per
number and place. Each is labelled as the live lane does it: the centre of one of its areas lies in a test area. Left
out: one open more than STANDING_DAYS days, and at an `orbital_site` area one whose window (2 h either side) holds an
orbital launch from a site there. A flight has a closure when one labelled with the area it flew from or into is open
at its time (2 h either side), or on its UTC day when GCAT gives no sure time. Flights: history/ledger.json's missile and
suborbital ones (combat left out), up to the ledger's last one, with `Dest` from history/missile_flights.json.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import nms, notam, testareas as T  # noqa: E402
from launch import programs as P  # noqa: E402

SINCE = "2022-01-01"
SLACK = timedelta(hours=2)


def read(name):
    p = ROOT / "history" / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def dt(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc) if s else None
    except ValueError:
        return None


def notices(closures_file=None):
    def row(src, number, fir, rings, wins):
        return {"src": src, "key": f"{number} {fir or ''}".strip(), "rings": [r for r in rings if r and len(r) > 2],
                "wins": [(a, b) for a, b in ((dt(x), dt(y)) for x, y in wins) if a and b and b > a]}
    out = []
    for e in read("history.json").get("events") or []:
        for n in e.get("notams") or []:
            out.append(row("chart", n.get("number"), (n.get("locations") or [None])[0],
                           [a.get("ring") for a in e.get("areas") or []], [(n.get("start"), n.get("end"))]))
    for src, f in (("joey", "joey.json"), ("forum", "nsf_notams.json")):
        for n in read(f).get("notices") or []:
            if n.get("type") != "cancel":
                w = notam.schedule_windows(n.get("schedule"), n["start"], n["end"]) if n.get("start") and n.get("end") else None
                out.append(row(src, n.get("number"), n.get("fir"), n.get("rings") or [], w or [(n.get("start"), n.get("end"))]))
    w = read("wayback.json")
    for t in w.get("tfrs") or []:
        out.append(row("faa-tfr", t["id"], None, [a.get("ring") for a in t.get("areas") or []], [(t.get("start"), t.get("end"))]))
    for n in w.get("nga") or []:
        out.append(row("nga", n["id"], None, [a.get("coords") for a in n.get("areas") or []],
                       [(x["start"], x["end"]) for x in n.get("windows") or []]))
    if closures_file:
        for n in json.loads(Path(closures_file).read_text(encoding="utf-8"))["notices"]:
            if n.get("start") and n.get("end") and (n.get("off_live") or T.MISSILE_TEXT) == T.MISSILE_TEXT:
                w = notam.schedule_windows(n.get("schedule"), n["start"], n["end"])
                out.append(row("nms", n.get("number"), n.get("fir"), n.get("rings") or [], w or [(n["start"], n["end"])]))
    return out


def run(closures_file=None):
    areas = nms.test_areas()
    by = {a["id"]: a for a in areas}
    dest = {r[0]: r[6] for r in (T.load_flights(ROOT) or {}).get("flights") or []}
    flights, orbital = [], []
    for x in read("ledger.json")["launches"]:
        s = x.get("site") or {}
        if (x.get("date") or "") < SINCE or s.get("lat") is None or x.get("category") in P.COMBAT_CATEGORIES:
            continue
        home = T.home(s["lat"], s["lon"], areas)
        t = dt(x.get("time")) if not x.get("time_uncertain") else None
        span = (t - SLACK, t + SLACK) if t else (dt(x["date"] + "T00:00:00Z"), dt(x["date"] + "T23:59:59Z"))
        if x["kind"] in ("missile", "lofted missile", "suborbital"):
            at = {home} - {None} | {a["id"] for a in areas if x["kind"] != "suborbital" and T.into(dest.get(x["tag"], ""), a)}
            flights.append({"tag": x["tag"], "kind": "suborbital" if x["kind"] == "suborbital" else "missile", "at": at,
                            "span": span, "timed": bool(t)})
        elif home:
            orbital.append((home, span))
    last = max(f["span"][1] for f in flights)
    found, seen, standing, orbit = [], set(), 0, 0
    for n in notices(closures_file):
        t = nms.test_area(n["rings"])
        wins = [w for w in n["wins"] if dt(SINCE + "T00:00:00Z") <= w[0] <= last]
        if not t or not wins or (n["key"], t["id"], wins[0][0].date()) in seen:
            continue
        seen.add((n["key"], t["id"], wins[0][0].date()))
        if max(b for _, b in wins) - min(a for a, _ in wins) > timedelta(days=T.STANDING_DAYS):
            standing += 1
            continue
        if by[t["id"]].get("orbital_site") and any(h == t["id"] and s[0] <= b and a <= s[1] for h, s in orbital for a, b in wins):
            orbit += 1
            continue
        found.append({"key": n["key"], "src": n["src"], "area": t["id"], "wins": wins})

    def meet(f, c):
        return c["area"] in f["at"] and any(a <= f["span"][1] and f["span"][0] <= b for a, b in c["wins"])
    rows = {}
    for a in areas:
        fs = [f for f in flights if a["id"] in f["at"]]
        cs = [c for c in found if c["area"] == a["id"]]
        rows[a["id"]] = {"flights": len(fs), "with_closure": sum(any(meet(f, c) for c in cs) for f in fs),
                         "closures": len(cs), "no_flight": sum(not any(meet(f, c) for f in fs) for c in cs)}
    mis = {}
    for kind in ("missile", "suborbital"):
        fs = [f for f in flights if f["kind"] == kind]
        inside = [f for f in fs if f["at"]]
        mis[kind] = {"flights": len(fs), "in_an_area": len(inside), "timed": sum(f["timed"] for f in inside),
                     "with_closure": sum(any(meet(f, c) for c in found) for f in inside),
                     "tags": [f["tag"] for f in inside if any(meet(f, c) for c in found)]}
    src = {}
    for c in found:
        e = src.setdefault(c["src"], [0, 0])
        e[0] += 1
        e[1] += not any(meet(f, c) for f in flights)
    return {"since": SINCE, "to": last.date().isoformat(), "flights": mis, "closures": len(found),
            "closures_no_flight": sum(not any(meet(f, c) for f in flights) for c in found), "standing_left_out": standing,
            "orbital_left_out": orbit, "by_source": src, "areas": rows}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--json"]
    r = run(args[0] if args else None)
    if "--json" in sys.argv:
        print(json.dumps(r, indent=1))
    else:
        for k, v in r.items():
            if k != "areas":
                print(k, v)
        for k, v in r["areas"].items():
            print(f"| {k} | {v['flights']} | {v['with_closure']} | {v['closures']} | {v['no_flight']} |")
