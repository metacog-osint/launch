"""Back-test of the vehicle call for a listed launch (launch/repeats.py call_vehicle() on the launch's own closure
areas): can closure areas tell one vehicle of a family from its sibling?

Reads stored copies only, makes no request: the site's data/launches.json and history/history.json. Prints the tables
of docs/validation/vehicle-call.md as Markdown.

    python tools/backtest_vehicle.py --launches DIR/launches.json

Each flown launch with a closure area away from its pad is read twice. Leave-one-out: from every other launch from
its site, before or after (the rule's ceiling, since a live call has only the past). Earlier only: from the launches
before it alone, as a live call is made. The rule is repeats.call_vehicle()'s: every launch that used one of its areas
(repeats.same()) flew one vehicle, and that vehicle is named. "Mixed": the launches on its areas flew different
vehicles, so no call. "No area shared": no other launch used any of its areas.

Near areas: where no area is shared, the launches whose area overlaps one of its areas by repeats.NEAR_IOU or more
(intersection over union) are read the same way, to see whether they could stand in. They are counted apart.

Drop distances (repeats.by_drops(), call_drop()): for a launch no earlier launch shares an area with, the earlier
launches from its site whose closure areas within repeats.DROP_MAX_NM of the pad lie at the same distances as its own.
The tolerance is chosen on launches before FIT_END alone: the smallest of TOLERANCES whose calls there were right at
least twice as often as wrong. Launches since FIT_END never saw the choice.

Families (FAMILIES): vehicles close enough that a schedule may list one for the other. A wrong call is "in family"
when the vehicle named and the vehicle flown are in one family.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import catalog, notam, repeats  # noqa: E402

FIT_END = "2023-01-01"
TOLERANCES = (3, 5, 10, 15, 20)

FAMILIES = {
    "Kuaizhou": ("Kuaizhou-1A", "Kuaizhou-11"),
    "Soyuz-2": ("Soyuz-2.1a", "Soyuz-2.1b", "Soyuz-2.1v"),
}


def family(vehicle: str | None) -> str | None:
    if not vehicle:
        return None
    for name, members in FAMILIES.items():
        if vehicle in members:
            return name
    return "Long March" if vehicle.startswith("LM-") else None


def pct(k, n) -> str:
    return f"{k}/{n} ({round(100 * k / n)}%)" if n else "0/0"


def table(head, body) -> None:
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for row in body:
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def others(r, rs, flown, loo: bool, near: bool):
    """The vehicles of the launches from r's site that share (or, `near`, overlap) one of its areas."""
    out = []
    for d, ds in flown:
        if d is r or (not loo and d["time"] >= r["time"]):
            continue
        if notam.haversine_nm(r["pad"][1], r["pad"][0], d["pad"][1], d["pad"][0]) > repeats.SITE_NM:
            continue
        hit = any(repeats.same(a, b) for a in rs for b in ds)
        if near:
            hit = not hit and any(repeats.overlap.iou(a, b) >= repeats.NEAR_IOU for a in rs for b in ds)
        if hit:
            out.append(d.get("vehicle") or "?")
    return out


def read(r, rs, flown, loo: bool) -> dict:
    names = others(r, rs, flown, loo, False)
    how = "same"
    if not names:
        names, how = others(r, rs, flown, loo, True), "near"
    if not names:
        return {"state": "none"}
    if len(set(names)) > 1:
        return {"state": "mixed", "how": how, "mix": Counter(names)}
    return {"state": "called", "how": how, "said": names[0], "right": names[0] == r.get("vehicle"), "n": len(names)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--launches", required=True)
    a = ap.parse_args()
    src = json.loads(Path(a.launches).read_text(encoding="utf-8"))
    hist = json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8"))
    flown = repeats.index(src["records"], {e["id"]: e for e in catalog.chart_events(hist)})
    print(f"Launches read: {len(flown)} flown orbital launches with a closure area away from the pad "
          f"({flown[0][0]['time'][:10]} to {flown[-1][0]['time'][:10]}); list of {src.get('generated_at')}.\n")
    rows = [(r, read(r, rs, flown, True), read(r, rs, flown, False)) for r, rs in flown]

    def tally(sel, which, how):
        xs = [x[which] for x in rows if sel(x[0])]
        called = [x for x in xs if x["state"] == "called" and x["how"] == how]
        return (len(xs), len(called), sum(x["right"] for x in called),
                sum(1 for x in xs if x["state"] == "mixed" and x["how"] == how), sum(1 for x in xs if x["state"] == "none"))

    for title, which in (("Leave-one-out (every other launch from the site)", 1), ("Earlier launches only (as a live call)", 2)):
        print(f"## {title}\n")
        body = []
        groups = [("All vehicles", lambda r: True)]
        for fam in ("Kuaizhou", "Soyuz-2", "Long March"):
            groups.append((fam + ", all", lambda r, fam=fam: family(r.get("vehicle")) == fam))
        for fam, members in FAMILIES.items():
            for v in members:
                for site in sorted({r.get("site") or "?" for r, _ in flown if r.get("vehicle") == v}):
                    groups.append((f"{v}, {site}", lambda r, v=v, site=site: r.get("vehicle") == v and (r.get("site") or "?") == site))
        for site in sorted({r.get("site") or "?" for r, _ in flown if family(r.get("vehicle")) == "Long March"}):
            groups.append((f"Long March, {site}", lambda r, site=site: family(r.get("vehicle")) == "Long March" and (r.get("site") or "?") == site))
        for name, sel in groups:
            n, c, k, mixed, none = tally(sel, which, "same")
            _, nc, nk, nmixed, _ = tally(sel, which, "near")
            body.append((name, n, c, pct(k, c), mixed, pct(nk, nc), nmixed, none))
        table(("Launches", "Read", "Called, same area", "Right", "Mixed, same area", "Near areas only: right", "Near: mixed", "No area shared or near"), body)

    print("## Wrong calls (earlier launches only, same area)\n")
    wrong = [(r, x) for r, _, x in rows if x["state"] == "called" and x["how"] == "same" and not x["right"]]
    infam = sum(1 for r, x in wrong if family(r.get("vehicle")) and family(r.get("vehicle")) == family(x["said"]))
    print(f"{len(wrong)} wrong; {infam} named a vehicle of the flown vehicle's own family.\n")
    table(("Launch", "Site", "Flew", "Called", "Earlier launches on its areas"),
          [(r["time"][:10], r.get("site"), r.get("vehicle"), x["said"], x["n"]) for r, x in wrong[-40:]])

    print("## Families: what the launches on a launch's areas flew (earlier only, same area)\n")
    for fam in ("Kuaizhou", "Soyuz-2"):
        body = []
        for r, _, x in rows:
            if family(r.get("vehicle")) != fam:
                continue
            got = (x["said"] + f" x{x['n']}" if x["state"] == "called" else
                   ", ".join(f"{k} x{n}" for k, n in x["mix"].most_common()) if x["state"] == "mixed" else "none")
            body.append((r["time"][:10], r.get("site"), r.get("vehicle"), x.get("how", ""), got,
                         "right" if x.get("right") else "wrong" if x["state"] == "called" else "no call"))
        print(f"### {fam}\n")
        table(("Launch", "Site", "Flew", "Areas", "Earlier launches on them", "Call"), body)

    print("## Drop distances, where no earlier launch shares an area (earlier launches only)\n")
    body, chosen = [], None
    for tol in TOLERANCES:
        cs = repeats.cases_drop(src["records"], {}, tol, flown)
        made = [c for c in cs if c["vehicle"]["agree"]]
        fit = [c for c in made if c["time"] < FIT_END]
        test = [c for c in made if c["time"] >= FIT_END]
        k = lambda xs: sum(c["vehicle"]["right"] for c in xs)  # noqa: E731
        if chosen is None and fit and k(fit) >= 2 * (len(fit) - k(fit)):
            chosen = tol
        body.append((f"{tol} NM", len(cs), len(cs) - len(made), pct(k(fit), len(fit)), pct(k(test), len(test)), pct(k(made), len(made))))
    table(("Tolerance", "Launches with a match", "Mixed (no call)", f"Right, before {FIT_END[:4]}", f"Right, {FIT_END[:4]} on", "Right, all"), body)
    print(f"Chosen: {chosen} NM (repeats.DROP_TOL_NM is {repeats.DROP_TOL_NM:g}).\n")
    cs = repeats.cases_drop(src["records"], {}, repeats.DROP_TOL_NM, flown)
    body = []
    for fam in ("Kuaizhou", "Soyuz-2", "Long March", None):
        xs = [c for c in cs if family(c["vehicle_flown"]) == fam]
        made = [c for c in xs if c["vehicle"]["agree"]]
        body.append((fam or "Every other vehicle", len(xs), len(xs) - len(made), pct(sum(c["vehicle"]["right"] for c in made), len(made))))
    table(("Family", "Launches with a match", "Mixed (no call)", "Right"), body)
    print("Family launches read by drop distances:\n")
    table(("Launch", "Site", "Flew", "Earlier launches at the same distances", "Call"),
          [(c["time"][:10], c["site"], c["vehicle_flown"], f"{c['vehicle']['said']} x{c['vehicle']['shared_by']}" if c["vehicle"]["agree"] else "different vehicles",
            "right" if c["vehicle"]["agree"] and c["vehicle"]["right"] else "wrong" if c["vehicle"]["agree"] else "no call")
           for c in cs if family(c["vehicle_flown"]) in FAMILIES])
    wrong = [c for c in cs if c["vehicle"]["agree"] and not c["vehicle"]["right"]]
    print(f"Wrong calls by drop distances: {len(wrong)}.\n")
    table(("Launch", "Site", "Flew", "Called"), [(c["time"][:10], c["site"], c["vehicle_flown"], c["vehicle"]["said"]) for c in wrong])

    print("## By how many earlier launches shared the area (earlier only, same area)\n")
    by = defaultdict(list)
    for r, _, x in rows:
        if x["state"] == "called" and x["how"] == "same":
            by[repeats.group(x["n"])].append(x["right"])
    table(("Earlier launches", "Called", "Right"), [(g, len(v), pct(sum(v), len(v))) for g, v in sorted(by.items())])
    return 0


if __name__ == "__main__":
    sys.exit(main())
