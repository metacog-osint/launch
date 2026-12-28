"""Back-test of a payload call from the orbit plane: do the launches already in the plane a launch reached name its series?

Reads stored copies only and makes no request: the site's data/launches.json, Orbit's data/sats.json and
history/timing.json. Prints the tables of docs/validation/plane.md as Markdown.

    python tools/backtest_plane.py --launches DIR/launches.json --sats DIR/sats.json

For each flown orbital launch since 2016 with a known series and a payload still in Orbit's active catalog in a low
orbit, the plane is the payload's own (its inclination, and its node carried back to liftoff by nodetime.node_at). That
is the best a live reading could do: a live plane row reads the node from the window and the site's timing figures,
with errors this test leaves out. The plane's occupants are the earlier launches with a satellite in the catalog within
nodetime.NEIGHBOUR_INC of the inclination and within the node half-width of the node, counted once per launch under
repeats.flew(). Two half-widths: the plane row's own tolerance (nodetime.NEIGHBOUR_MIN), and that plus half the site's
interquartile range of opening-to-liftoff (what a live plane row spans; sites with timing figures only).

A call names the top series where it holds SHARE or more of the occupants and has a name of its own. A region would
qualify only where calls on launches before FIT_END were right at least twice as often as wrong (5 or more right), as
for the base-rate and near-repeat calls; launches from FIT_END test it.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import baserates, nodetime as N, repeats  # noqa: E402

FIT_END = "2023-01-01"
SINCE = "2016-01-01"
SHARE = 0.6
LISTED = {"Starlink", "OneWeb", "Amazon Leo (Kuiper)", "Qianfan", "Guowang (SatNet)"}   # listings name these


def occupants(recs: list[dict], sats: dict) -> tuple[dict, dict]:
    ix = {f: i for i, f in enumerate(sats["fields"])}
    by_tag = {r["gcat"]: r for r in recs if r.get("gcat") and r.get("kind") == "Orbital" and r.get("status") == "launched"}
    els: dict[str, list[dict]] = defaultdict(list)
    for s in sats["rows"]:
        tag = str(s[ix["cospar"]] or "")[:8]
        if s[ix["cls"]] == "leo" and tag in by_tag:
            try:
                els[tag].append({"epoch": s[ix["epoch"]], "n": float(s[ix["n"]]), "e": float(s[ix["e"]] or 0),
                                 "i": float(s[ix["i"]]), "raan": float(s[ix["raan"]]), "cospar": s[ix["cospar"]]})
            except (TypeError, ValueError):
                continue
    return by_tag, els


def cases(by_tag: dict, els: dict, timing: dict, live: bool) -> list[dict]:
    flown = {t: repeats.flew(r) for t, r in by_tag.items()}
    out = []
    for tag, r in sorted(by_tag.items(), key=lambda kv: kv[1]["time"]):
        if r["time"] < SINCE or r.get("outcome") != "success" or not els.get(tag) or not flown[tag]:
            continue
        half = N.NEIGHBOUR_MIN / N.MIN_PER_DEG
        if live:
            f = timing.get(r.get("site") or "")
            if not f:
                continue
            half += (f["q3_min"] - f["q1_min"]) / 2 / N.MIN_PER_DEG
        t = N._dt(r["time"])
        el = min(els[tag], key=lambda x: x["cospar"])
        node = N.node_at(el, t)
        by: Counter = Counter()
        for tg, xs in els.items():
            if tg == tag or by_tag[tg]["time"] >= r["time"] or not flown[tg]:
                continue
            if any(abs(x["i"] - el["i"]) <= N.NEIGHBOUR_INC and abs(N._wrap(N.node_at(x, t) - node)) <= half for x in xs):
                by[flown[tg]] += 1
        tot = sum(by.values())
        top, k = by.most_common(1)[0] if by else (None, 0)
        out.append({"time": r["time"], "region": baserates.region(r.get("actor"), r.get("site")), "actual": flown[tag],
                    "top": top, "n": tot, "share": k / tot if tot else 0.0})
    return out


def table(head, body) -> None:
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for row in body:
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def report(rows: list[dict], title: str) -> None:
    print(f"### {title}\n")
    body = []
    for reg in sorted({x["region"] for x in rows}):
        line = [reg]
        for fit in (True, False):
            rs = [x for x in rows if x["region"] == reg and (x["time"] < FIT_END) == fit]
            occ = [x for x in rs if x["n"]]
            made = [x for x in occ if x["share"] >= SHARE and baserates.named(x["top"])]
            unl = [x for x in made if x["actual"] not in LISTED]
            right = sum(x["top"] == x["actual"] for x in made)
            uright = sum(x["top"] == x["actual"] for x in unl)
            line += [len(rs), len(occ), f"{right} / {len(made) - right}", f"{uright} / {len(unl) - uright}"]
        body.append(line)
    table(["region"] + [f"{p} {c}" for p in ("before 2023", "since 2023")
                        for c in ("launches", "with occupants", "calls right / wrong", "unlisted series right / wrong")],
          body)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--launches", required=True)
    ap.add_argument("--sats", required=True)
    args = ap.parse_args()
    recs = json.loads(Path(args.launches).read_text(encoding="utf-8"))["records"]
    sats = json.loads(Path(args.sats).read_text(encoding="utf-8"))
    timing = json.loads((ROOT / "history" / "timing.json").read_text(encoding="utf-8")).get("sites") or {}
    by_tag, els = occupants(recs, sats)
    print(f"Orbit's catalog read {sats.get('read_at')}; {len(els)} flown launches with a satellite in it.\n")
    report(cases(by_tag, els, timing, live=False), "The payload's own plane, the plane row's tolerance")
    report(cases(by_tag, els, timing, live=True), "The same, widened by the site's liftoff spread (sites with timing figures)")


if __name__ == "__main__":
    main()
