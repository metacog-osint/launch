"""Back-test: can anything Launch reads before liftoff tell Soyuz-2.1a, 2.1b and 2.1v apart at Plesetsk?

The live vehicle call (launch/repeats.py: shared areas, then drop distances) is compared with a rule on more inputs:
the orbit's inclination, time of day, window length, pad and payload series. Reads stored copies only, makes no
request: the site's data/launches.json and history/history.json. Prints docs/validation/soyuz-plesetsk.md's tables.

    python tools/backtest_soyuz.py --launches DIR/launches.json

The rule for a set of inputs: the other Soyuz-2 launches from Plesetsk alike in every input of the set are read, and
where MIN_ALIKE or more all flew one variant it is named. "Leave one out" reads every other launch; "earlier only" the
ones before it, as a live call would. Alike:

    inclination   within INC_DEG of the flown inclination (GCAT). A live call has only a reading from the areas, so a
                  set with it is a ceiling. "read" is that reading instead (launch/incbias.py, corrected on the other
                  launches allowed), against the others' flown inclinations, within its own range.
    hour          the opening of the window holding the liftoff, else the liftoff, within HOUR_H of the other's
                  liftoff-hour figure made the same way, round the clock.
    window        window lengths within WIN_H of each other (launches with a stored window only).
    pad           the same pad (GCAT). Notices do not name it, so a set with it is a ceiling.
    series        the same payload series or heading. Known before liftoff only where a schedule names the payload.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import catalog, history, incbias, notam, repeats  # noqa: E402

SITE, FAMILY, FIT_END = "Plesetsk", ("Soyuz-2.1a", "Soyuz-2.1b", "Soyuz-2.1v"), "2023-01-01"
INC_DEG, HOUR_H, WIN_H, FAR_NM, MIN_ALIKE = 0.5, 2.0, 0.5, 2500, 2
INPUTS = ("inclination", "hour", "window", "pad", "series")


def _dt(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def window(rec: dict, charted: dict) -> tuple | None:
    """The shortest stored window that holds the liftoff, an hour early counting, up to a day long."""
    t, found = _dt(rec["time"]), []
    notes = [n for k in ("sea_notices", "notices", "joey_notices", "forum_notices") for n in rec.get(k) or []]
    notes += [a for h in rec.get("chart") or [] for a in [charted.get(h) or {}, *((charted.get(h) or {}).get("areas") or [])]]
    for n in notes:
        wins = [(w.get("start"), w.get("end")) if isinstance(w, dict) else w for w in n.get("windows") or []]
        for a, b in [*wins, (n.get("start"), n.get("end"))]:
            a, b = _dt(a), _dt(b)
            if a and b and a.tzinfo and b.tzinfo and (a - t).total_seconds() <= 3600 and t <= b and 0 < (b - a).total_seconds() <= 86400:
                found.append((b - a, a, b))
    return min(found)[1:] if found else None


def read_inc(rec: dict, rings: list | None, table: list, areas: list) -> dict | None:
    """Launch's own inclination reading of the launch from its areas within FAR_NM: {inc, lo, hi}, or None."""
    pad, reads = rec["pad"], []
    for r in rings or []:
        la, lo = notam.centroid(r)
        nm, az = notam.haversine_nm(pad[1], pad[0], la, lo), history.bearing(pad[1], pad[0], la, lo)
        if nm > FAR_NM:
            continue
        offs = [(history.bearing(pad[1], pad[0], y, x) - az + 180) % 360 - 180 for x, y in r]
        reads.append({**incbias.reading(pad[1], pad[0], az, table, nm, areas), "nm": nm, "az": az,
                      "half": (max(offs) - min(offs)) / 2})
    return incbias.combine(pad[1], reads)


def alike(a: dict, b: dict, keys, inc_deg: float = INC_DEG) -> bool:
    for k in keys:
        x, y = a.get(k), b.get("inclination" if k == "read" else k)
        if k == "read" and x and y is not None:
            if not x["lo"] <= y <= x["hi"]:
                return False
            continue
        if x is None or y is None:
            return False
        if k == "inclination" and abs(x - y) > inc_deg:
            return False
        if k == "hour" and abs((x - y + 12) % 24 - 12) > HOUR_H:
            return False
        if k == "window" and abs(x - y) > WIN_H:
            return False
        if k in ("pad", "series") and x != y:
            return False
    return True


def pct(k, n) -> str:
    return f"{k}/{n} ({round(100 * k / n)}%)" if n else "0/0"


def table(head, body) -> None:
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for row in body:
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def call(x: dict, xs: list[dict], keys, loo: bool, inc_deg: float = INC_DEG) -> str | None:
    x = {**x, "read": x["read_loo"]} if loo else x
    pool = [y["vehicle"] for y in xs if y is not x and y["id"] != x["id"] and (loo or y["time"] < x["time"]) and alike(x, y, keys, inc_deg)]
    return pool[0] if len(pool) >= MIN_ALIKE and len(set(pool)) == 1 else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--launches", required=True)
    a = ap.parse_args()
    src = json.loads(Path(a.launches).read_text(encoding="utf-8"))
    charted = {e["id"]: e for e in catalog.chart_events(json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8")))}
    flown = repeats.index(src["records"], charted)
    rings = {r["id"]: rs for r, rs in flown}
    here = [r for r in src["records"] if r.get("status") == "launched" and r.get("site") == SITE]
    tables = lambda keep: (incbias.samples([d for d in here if keep(d)]), incbias.area_samples([d for d in here if keep(d)]))  # noqa: E731
    xs = []
    for r in src["records"]:
        if r.get("status") != "launched" or r.get("site") != SITE or r.get("vehicle") not in FAMILY or r.get("kind") != "Orbital":
            continue
        t, w = _dt(r["time"]), window(r, charted)
        at = w[0] if w else t
        xs.append({"id": r["id"], "time": r["time"], "vehicle": r["vehicle"], "inclination": r.get("inc"),
                   "hour": at.hour + at.minute / 60, "window": (w[1] - w[0]).total_seconds() / 3600 if w else None,
                   "pad": r.get("pad_code"), "series": tuple(r.get("programmes") or []) or None,
                   "read": read_inc(r, rings.get(r["id"]), *tables(lambda d: d["time"] < r["time"])),
                   "read_loo": read_inc(r, rings.get(r["id"]), *tables(lambda d: d["id"] != r["id"])), "rings": rings.get(r["id"]), "rec": r})
    xs.sort(key=lambda x: x["time"])
    n = Counter(x["vehicle"] for x in xs)
    tied = [x for x in xs if x["rings"]]
    print(f"Launch list of {src.get('generated_at')}: {len(xs)} Soyuz-2 launches from {SITE} ({xs[0]['time'][:10]} to {xs[-1]['time'][:10]}).\n")
    table(("Variant", "Launches", "With a closure area", "With a stored window", "Since " + FIT_END[:4], "Since, with an area"),
          [(v, n[v], sum(x["vehicle"] == v for x in tied), sum(x["vehicle"] == v and x["window"] is not None for x in xs),
            sum(x["vehicle"] == v and x["time"] >= FIT_END for x in xs), sum(x["vehicle"] == v and x["time"] >= FIT_END for x in tied)) for v in FAMILY])

    def current(x):
        rec = x["rec"]
        d = [y for y, _ in repeats.earlier(rec["pad"], x["rings"], x["time"], flown)] or repeats.by_drops(rec["pad"], x["rings"], x["time"], flown)
        names = {y.get("vehicle") for y in d}
        return names.pop() if len(names) == 1 else None

    top = lambda x: (Counter(y["vehicle"] for y in xs if y["time"] < x["time"]).most_common(1) or [(None, 0)])[0][0]  # noqa: E731

    def line(name, f, pool):
        out = [name]
        for sel in (lambda x: True, lambda x: x["time"] < FIT_END, lambda x: x["time"] >= FIT_END):
            got = [(f(x), x) for x in pool if sel(x)]
            made = [(c, x) for c, x in got if c]
            out.append(f"{pct(sum(c == x['vehicle'] for c, x in made), len(made))} of {len(got)}")
        same = [(c, x) for x in pool if x["time"] >= FIT_END and (c := f(x)) and x["vehicle"] != "Soyuz-2.1b"]
        return (*out, f"{sum(c == x['vehicle'] for c, x in same)} right, {sum(c != x['vehicle'] for c, x in same)} wrong")

    head = ("Rule", "Right of called, of launches read", "Before " + FIT_END[:4], "Since " + FIT_END[:4], "Since, 2.1a and 2.1v flown")
    sets = [c for k in range(1, len(INPUTS) + 1) for c in combinations(INPUTS, k)]
    for title, loo in (("Earlier launches only, as a live call", False), ("Leave one out", True)):
        for what, pool in (("every launch", xs), ("launches with a closure area", tied)):
            print(f"## {title}: {what}\n")
            body = [line("the variant flown most (baseline)", top, pool)] if not loo else []
            if pool is tied and not loo:
                body.append(line("current call: shared areas, then drop distances", current, pool))
            ks = sets + ([("read", *c) for k in range(5) for c in combinations(INPUTS[1:], k)] if pool is tied else [])
            silent = [c for c in ks if not any(call(x, xs, c, loo) for x in pool)]
            body += [line(" + ".join(c), lambda x, c=c: call(x, xs, c, loo), pool) for c in ks if c not in silent]
            for d in (1.0, 2.0) if not loo else ():
                body.append(line(f"inclination + hour, the inclination known to {d:g} deg", lambda x, d=d: call(x, xs, ("inclination", "hour"), loo, d), pool))
            table(head, body)
            print(f"{len(silent)} of the {len(ks)} sets of inputs made no call and are left out.\n")
    print("## Each launch with a closure area\n")
    table(("Launch", "Flew", "Inclination", "Read from areas", "Hour (UTC)", "Window, h", "Pad", "Current call", "inclination + hour", "read + hour"),
          [(x["time"][:10], x["vehicle"][6:], x["inclination"], f"{x['read']['inc']} ({x['read']['lo']}-{x['read']['hi']})" if x["read"] else "none", f"{x['hour']:.1f}", "" if x["window"] is None else round(x["window"], 1),
            x["pad"], (current(x) or "none")[-4:], (call(x, xs, ("inclination", "hour"), False) or "none")[-4:],
            (call(x, xs, ("read", "hour"), False) or "none")[-4:]) for x in tied])
    return 0


if __name__ == "__main__":
    sys.exit(main())
