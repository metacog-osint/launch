"""Back-test of a listed launch time against the window band, on the same launches (docs/validation/liftoff.md).

Reads stored copies only and makes no request: the site's data/launches.json, history/changelog_retro.json (Launch
Library 2's own update notes, Jan 2024 to Nov 2026), and the release's upcoming-store.json, ll2-ledger.json (what Launch
read from Launch Library 2 itself since 19 Nov 2026). Prints the tables as Markdown.

    python tools/backtest_liftoff.py --data DIR      # DIR holds launches.json, upcoming-store.json, ll2-ledger.json

For each flown launch and each number of hours ahead, the listed time is the one standing that long before liftoff:
  notes      the newest update note by then that gives a date and a clock time in UTC
  listings   the stored listing, its later changes undone, where its precision was Minute or Second
The band is the site's median and quartiles of opening-to-liftoff (launch/timing.py) over the launches before this one
alone (timing.MIN_LAUNCHES or more), from the opening of the window nearest the pad that held liftoff. That window is
picked knowing when the launch flew, which favours the band. "In window" keeps the launches whose listed time falls in
that window, the check a live reading can make.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median, quantiles

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import timing  # noqa: E402

HOURS = (0, 1, 2, 3, 6, 12, 24, 72)
FINE = {"Minute", "Second"}
CLOCK = re.compile(r"(\d{1,2}):(\d\d)(?::(\d\d))?\s*(?:Z\b|UTC|GMT)", re.I)
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
_M = "(" + "|".join(MONTHS) + ")"
DAY = re.compile(rf"\b{_M}[a-z]*\.? (\d{{1,2}})\b|\b(\d{{1,2}}) {_M}", re.I)
ABOUT = re.compile(r"target|now |launch|T-?0|NET|new|tweak|liftoff", re.I)
_dt = timing._dt


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def noted(comment: str, at: datetime) -> datetime | None:
    """The date and clock time an update note gives, in the year nearest the note."""
    c, d = CLOCK.search(comment), DAY.search(comment)
    if not c or not d or not ABOUT.search(comment):
        return None
    mo, day = MONTHS.index((d[1] or d[4]).lower()) + 1, int(d[2] or d[3])
    out = []
    for y in (at.year - 1, at.year, at.year + 1):
        try:
            out.append(datetime(y, mo, day, int(c[1]), int(c[2]), int(c[3] or 0), tzinfo=timezone.utc))
        except ValueError:
            continue
    return min(out, key=lambda z: abs(z - at)) if out else None


def note_times(retro: dict) -> dict[str, list]:
    """{GCAT record id: [(noted at, time given)]}, oldest first."""
    out = {}
    for x in retro["launches"]:
        got = []
        for e in x["events"]:
            t = noted(e.get("comment") or "", _dt(e["at"])) if e["kind"] == "update" else None
            if t:
                got.append((_dt(e["at"]), t))
        if got and x.get("record"):
            out[x["record"]] = sorted(got)
    return out


def standing(rec: dict, at: datetime) -> tuple[datetime, str] | None:
    """The stored listing's (time, precision) as Launch had read it by `at`: the later changes undone."""
    if _dt(rec["first_seen"]) > at:
        return None
    net, prec = rec.get("net"), rec.get("net_precision")
    for c in sorted(rec.get("changes") or [], key=lambda c: c["at"], reverse=True):
        if _dt(c["at"]) <= at:
            break
        if c.get("source") != "ll2":
            continue
        net = (c["fields"].get("net") or [net])[0]
        prec = (c["fields"].get("net_precision") or [prec])[0]
    return (_dt(net), prec) if net else None


def bands(recs: list[dict]) -> dict[str, dict]:
    """{record id: {open, end, and the walk-forward median, q1, q3 in minutes where the site has them}}."""
    by, out = defaultdict(list), {}
    for r in sorted((r for r in recs if r.get("status") == "launched" and r.get("kind") != "Combat launch"
                     and r.get("time")), key=lambda r: r["time"]):
        # Launches since the stores began carry their tied closures, not the archives' notices.
        own = [{"start": c["window"][0], "end": c["window"][1], "ring": c.get("ring")}
               for c in r.get("closures") or [] if c.get("level") != "time" and c.get("window")]
        o = timing.offset(r) or (timing.offset({**r, "archive_notices": own}) if own else None)
        if not o:
            continue
        past = by[r.get("site") or "?"]
        opened = _dt(r["time"]) - timedelta(minutes=o["open_min"])
        b = {"open": opened, "end": opened + timedelta(minutes=o["window_min"])}
        if len(past) >= timing.MIN_LAUNCHES:
            q = quantiles(sorted(past), n=4)
            b.update(med=median(past), q1=q[0], q3=q[2])
        out[r["id"]] = b
        past.append(o["open_min"])
    return out


def cases(recs: list[dict], notes: dict, store: dict, final: dict) -> tuple[list[dict], dict]:
    band = bands(recs)
    ups = {(u.get("refs") or {}).get("ll2"): u for u in store["records"]}
    rows, seen = [], defaultdict(int)
    for r in recs:
        if r.get("status") != "launched" or r.get("kind") != "Orbital" or not r.get("time"):
            continue
        t, b = _dt(r["time"]), band.get(r["id"])
        got = notes.get(r["id"])
        up = ups.get(r.get("ll2"))
        fin = final.get(r.get("ll2"))
        if up and fin:
            t = _dt(fin["net"])
        for h in HOURS:
            at = t - timedelta(hours=h)
            for src in ("notes", "listings"):
                if src == "notes":
                    L = [z for w, z in got or [] if w <= at][-1:]
                    prec = "note"
                else:
                    s = standing(up, at) if up and fin else None
                    if s:
                        seen[(h, s[1])] += 1
                    L, prec = ([s[0]], s[1]) if s else ([], None)
                    if prec not in FINE:
                        continue
                if not L:
                    continue
                row = {"id": r["id"], "src": src, "h": h, "site": r.get("site"), "vehicle": r.get("vehicle"),
                       "listed": (t - L[0]).total_seconds() / 60, "prec": prec}
                if b and "med" in b:
                    off = (t - b["open"]).total_seconds() / 60
                    row.update(band=off - b["med"], hit=in_band(off, b), width=b["q3"] - b["q1"],
                               inside=b["open"] <= L[0] <= b["end"])
                rows.append(row)
    return rows, seen


def in_band(off: float, b: dict) -> bool:
    """predictions' rule: inside the band, its ends taken outward to the whole minute."""
    return int(b["q1"] // 1) <= off <= -int(-b["q3"] // 1)


def table(head, body) -> None:
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for row in body:
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def line(xs: list[dict]) -> list:
    a, b = [abs(x["listed"]) for x in xs], [abs(x["band"]) for x in xs]
    near = lambda v, m: sum(e <= m for e in v)
    return [len(xs), f"{median(a):.1f}", f"{median(b):.1f}", near(a, 1), near(b, 1), near(a, 5), near(b, 5),
            near(a, 30), near(b, 30), sum(x["hit"] for x in xs),
            f"{sum(p < q - .5 for p, q in zip(a, b))} / {sum(q < p - .5 for p, q in zip(a, b))}"]


COLS = ["n", "listed: median off, min", "band", "listed within 1 min", "band", "listed within 5", "band",
        "listed within 30", "band", "band hits", "nearer: listed / band"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", required=True, type=Path)
    a = ap.parse_args()
    recs = load(a.data / "launches.json")["records"]
    final = {x["id"]: x for x in load(a.data / "ll2-ledger.json")["launches"]
             if x.get("status") in ("Success", "Failure", "Partial Failure")}
    rows, seen = cases(recs, note_times(load(ROOT / "history" / "changelog_retro.json")),
                       load(a.data / "upcoming-store.json"), final)
    for src in ("notes", "listings"):
        mine = [x for x in rows if x["src"] == src]
        print(f"### {src}\n\nEvery launch with a listed time, band or not:\n")
        body = []
        for h in HOURS:
            v = [abs(x["listed"]) for x in mine if x["h"] == h]
            if v:
                body.append([h, len(v), f"{median(v):.1f}", *(sum(e <= m for e in v) for m in (1, 5, 30)),
                             sum(e > 360 for e in v)])
        table(["hours ahead", "n", "median off, min", "within 1", "within 5", "within 30", "over 6 h off"], body)
        both = [x for x in mine if "band" in x]
        for name, keep in (("Beside the band", both), ("Beside the band, listed time in the window",
                                                       [x for x in both if x["inside"]])):
            print(f"{name}:\n")
            table(["hours ahead", *COLS], [[h, *line(g)] for h in HOURS if (g := [x for x in keep if x["h"] == h])])
            for f in ("site", "vehicle"):
                table([f, "hours ahead", *COLS], [[k, h, *line(g)] for k in sorted({x[f] or "?" for x in keep})
                      for h in HOURS if (g := [x for x in keep if x["h"] == h and (x[f] or "?") == k])])
    flown = {r["id"]: r for r in recs}
    alone = defaultdict(list)
    for i, b in bands(recs).items():
        if "med" in b:
            off = (_dt(flown[i]["time"]) - b["open"]).total_seconds() / 60
            alone[flown[i].get("site")].append((abs(off - b["med"]), in_band(off, b), b["q3"] - b["q1"]))
    print("### The band alone, every launch it can be tested on\n")
    table(["site", "n", "median off, min", "within 1", "within 5", "within 30", "band hits", "median width, min"],
          [[k, len(v), f"{median(x[0] for x in v):.1f}", *(sum(x[0] <= m for x in v) for m in (1, 5, 30)),
            sum(x[1] for x in v), f"{median(x[2] for x in v):.1f}"] for k, v in sorted(alone.items())])
    print("### The listed time alone, notes, by site and year\n")
    body = []
    for k in ("Cape Canaveral", "Kennedy (KSC)", "Vandenberg"):
        for y in ("2024", "2025", "2026"):
            for h in (1, 2, 3, 6):
                v = [abs(x["listed"]) for x in rows if x["src"] == "notes" and x["site"] == k and x["h"] == h
                     and flown[x["id"]]["time"][:4] == y]
                if v:
                    body.append([k, y, h, len(v), f"{median(v):.1f}", *(sum(e <= m for e in v) for m in (1, 5, 30))])
    table(["site", "year", "hours ahead", "n", "median off, min", "within 1", "within 5", "within 30"], body)
    print("Stored listings by precision and hours ahead:", {f"{h} h {p}": n for (h, p), n in sorted(
        seen.items(), key=lambda kv: (kv[0][0], str(kv[0][1])))})


if __name__ == "__main__":
    main()
