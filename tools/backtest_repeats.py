"""Back-test of the repeat-area calls (launch/repeats.py): each flown launch read from the launches before it alone.

Reads stored copies only, makes no request: the site's data/launches.json (the History list, with each launch's
notices) and history/history.json. Prints the tables of docs/validation/repeat-areas.md as Markdown.

    python tools/backtest_repeats.py --launches DIR/launches.json

Base rate, on the same launches: the series (or vehicle) the same site, and for the series the same vehicle, flew most
often before; for the series each earlier launch counts exp(-age / 3 years), as payloads.py weights them. Brier: the
squared error of the probability given to "the series named flies", the call's probability taken from the calls before
that launch alone ((right + 1) / (made + 2), by how many earlier launches shared the area), the base rate's being the
share it gives the same series. The bootstrap draws whole site-years, since launches of one series come in campaigns.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import catalog, payloads, repeats  # noqa: E402


def pct(rows, f) -> str:
    n, k = len(rows), sum(1 for r in rows if f(r))
    return f"{k}/{n} ({round(100 * k / n)}%)" if n else "0/0"


def table(head, body) -> None:
    print("| " + " | ".join(head) + " |\n|" + "---|" * len(head))
    for row in body:
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def base(rows, past) -> None:
    """Adds base_series {series: share} and base_vehicle (the commonest) to each row."""
    by = {r["id"]: r for r in past}
    for x in rows:
        r = by[x["id"]]
        prior = [p for p in past if p["time"] < r["time"] and payloads._same_site(p, r)]
        veh = Counter(p.get("vehicle") for p in prior)
        x["base_vehicle"] = min(veh, key=lambda k: (-veh[k], k)) if veh else None
        w = Counter()
        for p in prior:
            if p.get("vehicle") == r.get("vehicle") and repeats.flew(p):
                w[repeats.flew(p)] += payloads.weight(p, payloads._dt(r["time"]), payloads.TAU_YEARS)
        x["base_series"] = {k: v / sum(w.values()) for k, v in w.items()}


def base_right(x, key) -> bool:
    if key == "vehicle":
        return x["base_vehicle"] == x["vehicle_flown"]
    b = x["base_series"]
    return bool(b) and max(b, key=b.get) == x["series_flown"]


def walk(rows) -> None:
    """Adds `p`, the probability the calls before this launch gave its kind of call."""
    seen: dict[str, list] = defaultdict(list)
    for x in sorted(rows, key=lambda x: x["time"]):
        g = seen[repeats.group(x["series"]["shared_by"])]
        x["p"] = (sum(g) + 1) / (len(g) + 2)
        g.append(x["series"]["right"])


def brier(rows):
    out = [((x["p"] - x["series"]["right"]) ** 2, (x["base_series"].get(x["series"]["said"], 0.0) - x["series"]["right"]) ** 2)
           for x in rows]
    return sum(a for a, _ in out) / len(out), sum(b for _, b in out) / len(out), [b - a for a, b in out]


def boot(rows, gains, draws=2000):
    by = defaultdict(list)
    for x, g in zip(rows, gains):
        by[(x["site"], x["time"][:4])].append(g)
    ks, rnd, out = sorted(by, key=str), random.Random(1), []
    for _ in range(draws):
        pick = [g for k in rnd.choices(ks, k=len(ks)) for g in by[k]]
        out.append(sum(pick) / len(pick))
    out.sort()
    return len(ks), out[int(0.025 * draws)], out[int(0.975 * draws)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--launches", required=True, type=Path)
    a = ap.parse_args(argv)
    doc = json.loads(a.launches.read_text(encoding="utf-8"))
    recs = doc["records"]
    charted = {e["id"]: e for e in catalog.chart_events(json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8")))}
    past = [r for r in payloads._past(recs, None) if r.get("pad")]
    flown = repeats.index(recs, charted)
    rows = repeats.cases(recs, charted)
    base(rows, past)
    print(f"launches.json generated {doc.get('generated_at')}; {len(past)} flown orbital launches, {len(flown)} with an "
          f"area over {repeats.NEAR_PAD_NM} NM from the pad, {len(rows)} on an area an earlier launch used.\n")
    for key, title in (("series", "Payload series"), ("vehicle", "Vehicle")):
        print(f"### {title}\n")
        have = [x for x in rows if x.get(key)]
        agree = [x for x in have if x[key]["agree"]]
        call = repeats.called(rows, key)
        right = lambda x: x[key]["right"]          # noqa: E731
        b = lambda x: base_right(x, key)           # noqa: E731
        g = lambda x: repeats.group(x[key]["shared_by"])   # noqa: E731
        body = [("all that can be read", have), ("earlier launches disagree", [x for x in have if not x[key]["agree"]])]
        if key == "series":
            body.append(("agree on a heading, not a series", [x for x in agree if not x[key]["named"]]))
        body += [("**call made**", call)] + [(f"call, {n} earlier launch{s}", [x for x in call if g(x) == n])
                                             for n, s in (("1", ""), ("2+", "es"))]
        body += [(f"call, {t}", [x for x in call if lo <= x[key]["shared_by"] <= hi])
                 for t, lo, hi in (("exactly 2", 2, 2), ("3 to 5", 3, 5), ("6 or more", 6, 999))]
        body += [(f"call, {t}", [x for x in call if lo <= x["time"] < hi])
                 for t, lo, hi in (("2012 to 2022", "0", "2023"), ("2023 to 2026", "2023", "9"))]
        table(["launches", "repeat area right", "base rate right"], [(t, pct(xs, right), pct(xs, b)) for t, xs in body])
        for what in ("country", "site"):
            names = sorted({x[what] or "?" for x in call}, key=lambda s: (-sum(1 for x in call if (x[what] or "?") == s), s))
            table([what, "calls", "right, 1 earlier launch", "right, 2 or more", "base rate right"],
                  [(s, len(xs), pct([x for x in xs if g(x) == "1"], right), pct([x for x in xs if g(x) == "2+"], right), pct(xs, b))
                   for s in names for xs in [[x for x in call if (x[what] or "?") == s]]])
    call = repeats.called(rows, "series")
    walk(call)
    print("### Brier score of the series named\n")
    body = []
    for t, xs in (("all calls", call), ("2012 to 2022", [x for x in call if x["time"] < "2023"]),
                  ("2023 to 2026", [x for x in call if x["time"] >= "2023"])):
        m, bb, gains = brier(xs)
        n, lo, hi = boot(xs, gains)
        body.append((t, len(xs), f"{m:.3f}", f"{bb:.3f}", f"{sum(gains) / len(gains):+.3f}", f"{lo:+.3f} to {hi:+.3f} ({n})"))
    table(["", "n", "call", "base rate", "gain", "95% range of the gain (site-years)"], body)
    print("### Tolerance\n")
    body = []
    for tol in (0.5, 1.0, 2.0, 3.0, 5.0, 10.0):
        rs = repeats.cases(recs, charted, tol)
        s, v = repeats.called(rs, "series"), repeats.called(rs, "vehicle")
        body.append((f"{tol:g} NM", pct(s, lambda x: x["series"]["right"]),
                     pct([x for x in s if x["series"]["shared_by"] == 1], lambda x: x["series"]["right"]),
                     pct([x for x in s if x["series"]["shared_by"] > 1], lambda x: x["series"]["right"]),
                     pct(v, lambda x: x["vehicle"]["right"])))
    table(["corners within", "series calls right", "1 earlier launch", "2 or more", "vehicle calls right"], body)
    signed = {r["id"] for r, _ in flown if any((n.get("join") or {}).get("signature") for k in payloads.NOTICE_KEYS for n in r.get(k) or [])}
    print(f"Calls on launches with a notice joined by its closure signature: {sum(x['id'] in signed for x in call)}.\n")
    print("Series calls that missed:\n")
    table(["launch", "site", "vehicle", "call", "earlier launches", "flew"],
          [(x["time"][:10], x["site"], x["vehicle_flown"], x["series"]["said"], x["series"]["shared_by"],
            f"{x['series_flown']} ({(x['label'] or '').split(' · ')[-1]})") for x in call if not x["series"]["right"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
