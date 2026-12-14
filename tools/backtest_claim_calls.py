"""Does a forum thread title improve the payload-series call the repeat areas make? (launch/claims.py, launch/repeats.py)

Reads stored copies only, makes no request. Prints the second half of docs/validation/claims.md as Markdown.

    python tools/backtest_claim_calls.py --launches DIR/launches.json [--nsf FILE] [--nk FILE]

Walk-forward: each flown launch is read from the launches flown before it alone, and its claim is the one that stood a
given number of days before its own lift-off. A call names one series and gives it a probability. The repeat-area call's
is its class's rate so far, the claim's the rate so far of claims as firm as it, both (right + 1) / (made + 2); Starlink's
are left out of the claims' rate, since nobody needs telling. Rules compared:
- repeat areas alone;
- claim first: the claim where one names a series, else the repeat-area call;
- claim only where the repeat areas make no call.
Right is strict here: the series named is the launch's own (repeats.flew()), as data/scores.json scores it. Brier: the
squared error of the probability given to "the series named flies"; no call is scored at the base rate's own call. The
split by what a claim rested on (backtest_claims.RESTED) scores every series instead (`miss`).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(ROOT / "tools"))

import backtest_claims as B  # noqa: E402
from launch import catalog, claims, repeats  # noqa: E402

LEADS = (0, 1, 3, 7)
GENERIC = "Kosmos (Russian military)"     # a name every Russian military satellite gets: right, and says little


def series_claim(case: dict | None, days: float, exact: bool = False) -> dict | None:
    """{said, firm, right} of the claim that stood `days` ahead, None where it names no series."""
    x = B.claim_at(case, "payload", days, exact=exact) if case else None
    if not x or x["none"] or not x["row"]["payload"]["series"] or not repeats.flew(case["launch"]):
        return None
    said = x["row"]["payload"]["series"][0]
    return {"said": said, "firm": x["firm"], "right": said == repeats.flew(case["launch"]), "title": x["row"]["title"]}


def rows_of(recs, charted, past, by_case, days, exact=False) -> list[dict]:
    """One row for each flown orbital launch whose payload is known: its repeat-area call, its claim and its base rate,
    each with the probability the launches before it gave."""
    rep = {x["id"]: x["series"] for x in repeats.called(repeats.cases(recs, charted), "series")}
    seen: dict[str, list] = defaultdict(list)
    rate = lambda k: (sum(seen[k]) + 1) / (len(seen[k]) + 2)      # noqa: E731
    out = []
    for r in sorted(past, key=lambda r: r["time"]):
        flew = repeats.flew(r)
        if not flew:
            continue
        a, c = rep.get(r["id"]), series_claim(by_case.get(r["id"]), days, exact)
        if not a and not c:
            continue
        shares = B.base(r, past)["series"]
        t = B.top(shares)
        row = {"rec": r, "base": (t, shares.get(t, 0.0), t == flew), "area": None, "claim": None, "shares": shares}
        if a:
            g = "area " + repeats.group(a["shared_by"])
            row["area"] = (a["said"], rate(g), a["right"])
            row["_a"] = g
        if c:
            row["claim"] = (c["said"], rate(c["firm"]), c["right"])
            row["firm"], row["title"], row["rests"] = c["firm"], c["title"], B.rests(by_case[r["id"]])
            row["late"] = B.named_late(by_case[r["id"]])
            own = "claim " + (row["rests"] or "other")
            row["own"] = (c["said"], rate(own), c["right"])
        out.append(row)
        if a:
            seen[g].append(a["right"])
        if c and flew != "Starlink":
            seen[c["firm"]].append(c["right"])
            seen[own].append(c["right"])
    return out


def claim_first(x):
    return x["claim"] or x["area"] or x["base"]


def area_first(x):
    return x["area"] or x["claim"] or x["base"]


def area_only(x):
    return x["area"] or x["base"]


def spread(call: tuple | None, shares: dict) -> dict:
    """{series: probability}: the call's on the series it names, the rest over the others as the base rate has them."""
    if not call:
        return shares
    others = {k: v for k, v in shares.items() if k != call[0]}
    z = sum(others.values())
    return {call[0]: call[1], **{k: (1 - call[1]) * v / z for k, v in others.items()}}


def miss(call: tuple | None, x: dict) -> float:
    """Brier over every series the launch could carry (0 best, 2 worst): unlike the one above, a wrong call made at low
    odds is not let off."""
    p, flew = spread(call, x["shares"]), repeats.flew(x["rec"])
    return sum((v - (k == flew)) ** 2 for k, v in p.items()) + (0 if flew in p else 1)


def split(label, xs) -> tuple:
    """The base rate or repeat-area call against the claim, the claim at the rate so far of claims resting on the same."""
    if not xs:
        return (label, 0, "", "", "", "", "")
    old = [x["area"] or x["base"] for x in xs]
    hits = [x["own"][2] - o[2] for x, o in zip(xs, old)]
    was, now = [miss(x["area"], x) for x in xs], [miss(x["own"], x) for x in xs]
    keys = [B.cluster(x["rec"]) for x in xs]
    rng = lambda v, s, d: f"{s * sum(v) / len(v):+.{d}f} ({' to '.join(f'{s * z:+.{d}f}' for z in B.boot(list(zip(keys, v))))})" if len(v) >= 10 else "too few"  # noqa: E731
    return (label, len(xs), B.pct(sum(o[2] for o in old), len(xs)), B.pct(sum(x["own"][2] for x in xs), len(xs)), rng(hits, 100, 0),
            f"{sum(was) / len(xs):.2f} / {sum(now) / len(xs):.2f}", rng([a - b for a, b in zip(was, now)], 1, 2))


def compare(label, xs, new, old=area_only) -> tuple:
    if not xs:
        return (label, 0, "", "", "", "", "")
    sq = lambda f, x: (f(x)[1] - f(x)[2]) ** 2          # noqa: E731
    k, kb = sum(new(x)[2] for x in xs), sum(old(x)[2] for x in xs)
    gains = [sq(old, x) - sq(new, x) for x in xs]
    hits = [new(x)[2] - old(x)[2] for x in xs]
    keys = [B.cluster(x["rec"]) for x in xs]
    rng = lambda v, s, d: f"{s * sum(v) / len(v):+.{d}f} ({' to '.join(f'{s * z:+.{d}f}' for z in B.boot(list(zip(keys, v))))})" if len(v) >= 10 else "too few"  # noqa: E731
    mean = lambda f: f"{sum(sq(f, x) for x in xs) / len(xs):.3f}"           # noqa: E731
    return (label, len(xs), B.pct(kb, len(xs)), B.pct(k, len(xs)), rng(hits, 100, 0), f"{mean(old)} / {mean(new)}", rng(gains, 1, 3))


HEAD = ["launches", "n", "repeat areas right", "with claims right", "gain, points (95% range)", "Brier without / with", "Brier gain (95% range)"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--launches", required=True, type=Path)
    ap.add_argument("--nsf", type=Path, default=ROOT / "history" / "nsf_wayback.json")
    ap.add_argument("--nk", type=Path, default=ROOT / "history" / "forums_nk.json")
    a = ap.parse_args(argv)
    cs, past, doc = B.load(a)
    recs = doc["records"]
    by_case = {c["launch"]["id"]: c for c in cs if c["threads"]}
    charted = {e["id"]: e for e in catalog.chart_events(json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8")))}
    sl = lambda x: repeats.flew(x["rec"]) == "Starlink"       # noqa: E731
    cn = lambda x: x["rec"].get("actor") == "CN"              # noqa: E731
    gen = lambda x: bool(x["claim"]) and x["claim"][0] == GENERIC    # noqa: E731
    data = {d: rows_of(recs, charted, past, by_case, d) for d in LEADS}
    print("### Where the repeat areas make a call\n")
    body = []
    for d in LEADS:
        xs = [x for x in data[d] if x["area"]]
        both = [x for x in xs if x["claim"]]
        body += [compare(f"{B.when(d)}: every repeat-area call", xs, claim_first), compare(f"{B.when(d)}: those with a claim too", both, claim_first)]
    ex = [x for x in rows_of(recs, charted, past, by_case, 1, exact=True) if x["area"] and x["claim"]]
    body.append(compare("1 d, titles with a sure time only", ex, claim_first))
    B.table(HEAD, body)
    both = [x for x in data[1] if x["area"] and x["claim"]]
    ag, dis = [x for x in both if x["area"][0] == x["claim"][0]], [x for x in both if x["area"][0] != x["claim"][0]]
    print(f"One day ahead the two name the same series on {len(ag)} launches, right on {sum(x['claim'][2] for x in ag)}; different ones on {len(dis)}, "
          f"where the claim was right on {sum(x['claim'][2] for x in dis)} and the repeat areas on {sum(x['area'][2] for x in dis)}.\n")
    B.table(["launch", "site", "repeat areas said", "claim said", "flew"],
            [(x["rec"]["time"][:10], x["rec"].get("site"), x["area"][0], f"{x['claim'][0]} ({x['firm']})", repeats.flew(x["rec"])) for x in dis])
    print("### Where the repeat areas make no call: the claim against the base rate\n")
    body = []
    for d in LEADS:
        xs = [x for x in data[d] if x["claim"] and not x["area"]]
        body.append(compare(f"{B.when(d)}: all but Starlink", [x for x in xs if not sl(x)], claim_first))
        body.append(compare(f"{B.when(d)}: China", [x for x in xs if cn(x)], claim_first))
    body.append(compare("1 d: all but Starlink and unnamed Kosmos", [x for x in data[1] if x["claim"] and not x["area"] and not sl(x) and not gen(x)], claim_first))
    B.table([h.replace("repeat areas right", "base rate right") for h in HEAD], body)
    print("### China, by what the claim rested on, one day ahead\n")
    kinds = [*((h, lambda x, h=h: x["rests"] == h) for h in B.RESTED),
             ("reported or worked out", lambda x: x["rests"] in ("reported", "worked out")),
             ("named after a title that said unknown", lambda x: x["rests"] and x["late"]),
             ("marked as a guess", lambda x: x["firm"] == claims.GUESSED),
             ("a military launch, however claimed", lambda x: x["rec"].get("mtype") == "Military / intelligence"),
             ("a military launch, reported or worked out", lambda x: x["rec"].get("mtype") == "Military / intelligence" and x["rests"] in ("reported", "worked out"))]
    for t, g, base in (("no repeat-area call", lambda x: not x["area"], "base rate right"), ("a repeat-area call", lambda x: x["area"], "repeat areas right")):
        xs = [x for x in data[1] if x["claim"] and cn(x) and g(x)]
        B.table([f"{t}; the claim was", "n", base, "claim right", HEAD[4], "Brier over every series, without / with", HEAD[6]],
                [split(k, [x for x in xs if w(x)]) for k, w in [("all", lambda x: True), *kinds]])
    body = []
    for k, w in kinds:
        xs = [x for x in data[1] if x["claim"] and cn(x) and w(x)]
        n = sum(x["claim"][2] for x in xs)
        lo, hi = repeats.payloads.clopper_pearson(n, len(xs)) if xs else (0, 1)
        body.append((k, B.pct(n, len(xs)), f"{100 * lo:.0f} to {100 * hi:.0f}%"))
    B.table(["series claims, one day ahead, China", "right", "95% range"], body)
    print("### How many launches get a call, 2023 on\n")
    body = []
    for t, g in (("all but Starlink", lambda r: repeats.flew(r) != "Starlink"), ("China", lambda r: r.get("actor") == "CN")):
        n = sum(1 for r in past if r["time"] >= "2023" and g(r))
        xs = [x for x in data[1] if x["rec"]["time"] >= "2023" and g(x["rec"])]
        body.append((t, n, B.pct(sum(bool(x["area"]) for x in xs), n), B.pct(sum(bool(x["claim"]) for x in xs), n), B.pct(len(xs), n)))
    B.table(["launches", "flown", "repeat-area call", "a series claimed a day ahead", "either"], body)
    print("### Rates a claim would carry (Starlink left out)\n")
    body = []
    for d in LEADS:
        for f in (claims.STATED, claims.GUESSED):
            for t, g in (("all", lambda x: True), ("China", cn)):
                xs = [x for x in data[d] if x["claim"] and x["firm"] == f and not sl(x) and g(x)]
                k = sum(x["claim"][2] for x in xs)
                lo, hi = repeats.payloads.clopper_pearson(k, len(xs)) if xs else (0, 1)
                body.append((B.when(d), f, t, B.pct(k, len(xs)), f"{100 * lo:.0f} to {100 * hi:.0f}%"))
    B.table(["days before", "firmness", "launches", "right", "95% range"], body)
    print("Series claims that stood a day ahead and missed:\n")
    B.table(["launch", "site", "said", "firmness", "flew"], [(x["rec"]["time"][:10], x["rec"].get("site"), x["claim"][0], x["firm"],
            f"{repeats.flew(x['rec'])} ({(x['rec'].get('label') or '').split(' · ')[-1]})") for x in data[1] if x["claim"] and not x["claim"][2]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
