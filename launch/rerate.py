"""Rebuilding the repeat-area rates (history/repeat_cal.json) from the launches flown since they were last set, with
the before and after numbers kept (history/rerate_log.json, append-only).

A rate is how often a call of one class was right on past launches, each read from the launches before it alone
(`repeats.calibrate`). Classes: the payload series and the vehicle after one earlier launch on the area or two and
more, the payload series from near repeats, and the vehicle from drop distances. A rebuild re-reads every class on all
launches flown so far, the scored ones among them, because a scored launch joins the history once GCAT lists it.

Whether a rebuild ships is decided on stored launches, not on the scores alone. The scores hold too few outcomes for
a test of their own for a long time (the payload ledger had one in December 2026), so they are reported beside the
back-test as a check. The back-test (`backtest`): over the BACKTEST_YEARS before the read, each call is scored twice,
with the rate fixed at the start of that span and with the rate rebuilt at the start of each REFIT_MONTHS block from
the calls before it. A rebuild ships unless rebuilding scores clearly worse than keeping the rates fixed: the
paired difference in Brier score, call by call, has a 95% range (BOOT resamples) wholly above zero. A difference
inside the noise does not stop it, since both are the same rule read on more launches. When it is stopped, the stored
rates stay and the log says why.

Offline. `tools/launch.py rerate` runs it.
"""
from __future__ import annotations

import random
from collections import defaultdict
from datetime import datetime, timezone

from . import repeats as R

BACKTEST_YEARS = 2
REFIT_MONTHS = 1
BOOT = 2000
SEED = 1024
CLASSES = (("payload_series", "series", True), ("vehicle", "vehicle", True),
           ("near_series", "series", False), ("vehicle_drop", "vehicle", False))
LEDGER_KEYS = ("payload_series", "vehicle")


def calls(records: list[dict], charted: dict) -> list[dict]:
    """Every call the rates rest on: {cls, group, id, time, right}, oldest first. The same calls as
    `repeats.calibrate` counts, near-repeat calls in NEAR_EXCLUDE regions left out as there."""
    from .baserates import region
    flown = R.index(records, charted)
    src = {"payload_series": R.cases(records, charted), "near_series": None, "vehicle_drop": None}
    src["vehicle"] = src["payload_series"]
    src["near_series"] = [x for x in R.cases_near(records, charted, flown=flown)
                          if region(x["country"], x["site"]) not in R.NEAR_EXCLUDE]
    src["vehicle_drop"] = R.cases_drop(records, charted, flown=flown)
    out = []
    for cls, key, grouped in CLASSES:
        for r in R.called(src[cls], key):
            out.append({"cls": cls, "group": R.group(r[key]["shared_by"]) if grouped else "all", "id": r["id"],
                        "time": r["time"], "right": bool(r[key]["right"])})
    return sorted(out, key=lambda c: (c["time"], c["cls"], c["id"]))


def _month(t: str) -> tuple[int, int]:
    return int(t[:4]), int(t[5:7])


def _origin(t: str, start: str, months: int) -> str:
    """The start of the `months`-month block from `start` that holds `t`."""
    (y, m), (sy, sm) = _month(t), _month(start)
    k = ((y - sy) * 12 + (m - sm)) // months
    oy, om = divmod(sy * 12 + sm - 1 + k * months, 12)
    return f"{oy:04d}-{om + 1:02d}-01"


def _brier(pairs: list[tuple[float, bool]]) -> float | None:
    return round(sum((p - ok) ** 2 for p, ok in pairs) / len(pairs), 4) if pairs else None


def backtest_start(read: str, years: int = BACKTEST_YEARS) -> str:
    y, m = _month(read)
    return f"{y - years:04d}-{m:02d}-01"


def backtest(cs: list[dict], start: str, months: int = REFIT_MONTHS) -> dict:
    """Calls from `start` on, each scored with its class's rate fixed from the calls before `start` and with the rate
    rebuilt from the calls before its block's start. A class with no call before `start` is left out (no fixed rate)."""
    by = defaultdict(list)
    for c in cs:
        by[(c["cls"], c["group"])].append(c)
    rows, fixed_all, refit_all, diffs = [], [], [], []
    for (cls, grp), xs in sorted(by.items()):
        before = [c["right"] for c in xs if c["time"] < start]
        test = [c for c in xs if c["time"] >= start]
        if not before or not test:
            continue
        fixed = sum(before) / len(before)
        fx, rf = [], []
        for c in test:
            o = _origin(c["time"], start, months)
            past = [z["right"] for z in xs if z["time"] < o]
            fx.append((fixed, c["right"]))
            rf.append((sum(past) / len(past), c["right"]))
        fixed_all += fx
        refit_all += rf
        diffs += [(r - ok) ** 2 - (f - ok) ** 2 for (f, ok), (r, _) in zip(fx, rf)]
        rows.append({"cls": cls, "group": grp, "before": len(before), "n": len(test), "fixed_rate": round(fixed, 3),
                     "fixed": _brier(fx), "refit": _brier(rf)})
    return {"start": start, "refit_months": months, "n": len(fixed_all), "fixed": _brier(fixed_all),
            "refit": _brier(refit_all), "diff": paired(diffs), "by_class": rows}


def paired(diffs: list[float], boot: int = BOOT, seed: int = SEED) -> dict:
    """Mean of rebuilt minus fixed Brier, call by call, and its 95% range by resampling the calls."""
    if not diffs:
        return {"mean": None, "lo": None, "hi": None}
    rnd, n = random.Random(seed), len(diffs)
    means = sorted(sum(diffs[rnd.randrange(n)] for _ in range(n)) / n for _ in range(boot))
    return {"mean": round(sum(diffs) / n, 4), "lo": round(means[int(0.025 * boot)], 4),
            "hi": round(means[int(0.975 * boot) - 1], 4)}


def rates(cal: dict | None) -> dict[str, dict]:
    """{"<class> <group>": {k, n, rate}} of a repeat_cal.json document."""
    out = {}
    for cls, _, grouped in CLASSES:
        part = (cal or {}).get(cls) or {}
        for g, v in sorted(((part.get("groups") or {}) if grouped else {"all": part.get("all")}).items()):
            if v:
                out[f"{cls} {g}"] = {"k": v["k"], "n": v["n"], "rate": v["rate"]}
    return out


def since(cs: list[dict], cal: dict | None, read: str | None) -> dict:
    """The calls on launches flown after the stored rates were read, scored with the stored rates: the only calls
    those rates did not see."""
    old = rates(cal)
    pairs = [(old[f"{c['cls']} {c['group']}"]["rate"], c["right"]) for c in cs
             if read and c["time"] > read and old.get(f"{c['cls']} {c['group']}")]
    return {"after": read, "n": len(pairs), "right": sum(ok for _, ok in pairs), "brier": _brier(pairs)}


def ledger(scores: dict | None) -> dict:
    """Launch's own scored calls with a probability (data/scores.json), by key: a check beside the back-test."""
    out = {}
    for key in LEDGER_KEYS:
        pairs = []
        for e in [*((scores or {}).get("launches") or []), *((scores or {}).get("closures") or [])]:
            for w in e.get("rows") or []:
                if w.get("key") == key and w.get("brier") is not None and w.get("verdict") in ("hit", "miss"):
                    pairs.append((w["brier"], w["verdict"] == "hit"))
        out[key] = {"n": len(pairs), "hits": sum(ok for _, ok in pairs),
                    "brier": round(sum(b for b, _ in pairs) / len(pairs), 4) if pairs else None}
    return out


def decide(bt: dict) -> tuple[bool, str]:
    if not bt["n"]:
        return False, "no call in the back-test span"
    d = bt["diff"]
    said = (f"Brier {bt['refit']} rebuilt against {bt['fixed']} fixed on {bt['n']} calls, difference {d['mean']:+.4f} "
            f"(95% range {d['lo']:+.4f} to {d['hi']:+.4f})")
    if d["lo"] > 0:
        return False, "rebuilding scored clearly worse than fixed rates: " + said
    return True, "rebuilding scored not clearly worse than fixed rates: " + said


def run(old: dict | None, new: dict, cs: list[dict], scores: dict | None, read: str, now: str | None = None) -> dict:
    """One log entry: the rates before and after, what changed, the stored rates on calls they did not see, the
    back-test, the scored ledger and whether the rebuild ships."""
    bt = backtest(cs, backtest_start(read))
    ship, why = decide(bt)
    before, after = rates(old), rates(new)
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    return {"run_at": now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "launches_read": read,
            "before_read": (old or {}).get("launches_read"), "before": before, "after": after, "changed": changed,
            "since": since(cs, old, (old or {}).get("launches_read")), "backtest": bt, "ledger": ledger(scores),
            "shipped": ship and bool(changed), "why": why if changed else "no rate changed"}


def append(log: dict | None, entry: dict) -> dict:
    """The log with `entry` added; earlier entries are never changed."""
    runs = list((log or {}).get("runs") or [])
    return {"rule": " ".join(__doc__.split()), "runs": [*runs, entry]}
