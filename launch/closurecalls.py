"""Launch's own call on a closure with no listed launch, in words, for the Live card and the feed (launch-1.89).

Two calls carry a probability: that no launch flies from the site in the closure's windows, and the vehicle if one does.
Both are read from the prediction record (data/predictions.json `closures`, launch/predictions.py), so what a reader
sees is the reading that is kept and scored, and it stands once the first window has opened. The likelihood term and
the confidence are never in one sentence.

Standard library only; no request.
"""
from __future__ import annotations

from datetime import timedelta

from . import predictions, repeats

ADVERB = {"Almost certain": "almost certainly", "Very likely": "very likely", "Likely": "likely"}
SCORED = "Each call is scored when the windows pass."


def current(doc: dict | None, now: str) -> list[dict]:
    """The recorded closures that have a chance of no launch and a window not ended yet, the one read last first."""
    at = predictions._dt(now)
    rows = [e for e in (doc or {}).get("closures") or [] if (e.get("readings") or {}).get("no_launch") and e.get("windows")
            and predictions._dt(e["windows"][-1][1]) > at]
    return sorted(rows, key=lambda e: (e["read_at"], e["id"]), reverse=True)


def pairs(snap: dict, doc: dict | None) -> list[tuple[dict, dict]]:
    """(row, entry) for each closure with no listed launch still on the list that nothing has flown in, with its entry in
    the prediction record. An entry goes to one row."""
    out, left = [], current(doc, snap["generated_at"])
    for u in snap.get("unlisted") or []:
        keys = {n["key"] for n in u.get("notices") or [] if n.get("key") and not n.get("downrange")}
        e = None if u.get("flown") else next((e for e in left if keys & set(e.get("notices") or [])), None)
        if e:
            left.remove(e)
            out.append((u, e))
    return out


def _pct(p: float) -> str:
    return f"{round(100 * p)}%"


def no_launch(x: dict) -> str:
    """The chance that nothing flies, where it comes from and how far to trust it."""
    pct, term = _pct(x["p"]), repeats.term_for(x["p"])["term"].lower()
    long = " with windows over 6 hours that fit their site's past launches" if x.get("windows") == "long" else ""
    y, m, d = predictions.NO_LAUNCH_SINCE.split("-")
    since = f"{int(d)} {predictions.MONTHS[int(m) - 1]} {y}"
    return (f"no launch is {term} from this closure ({pct} chance). The {pct} is how often closure notices like this one "
            f"held no launch: {x['right']} of {x['cases']} notices near launch sites{long} since {since}. Confidence is "
            f"{x['confidence']}, because the rate says nothing of this closure's own areas.")


def vehicle(x: dict) -> str:
    """The vehicle if a launch flies."""
    term = repeats.term_for(x["p"])["term"]
    chance = f"({_pct(x['p'])} chance)"
    return (f"If a launch flies, its vehicle is {ADVERB[term]} {x['value']} {chance}." if term in ADVERB
            else f"If a launch flies, that its vehicle is {x['value']} is {term.lower()} {chance}.")


def text(e: dict) -> str:
    """An entry's calls as the Live card gives them."""
    n, v = e["readings"]["no_launch"], e["readings"].get("vehicle") or {}
    if not n.get("made"):
        return f"Launch makes no call on whether a launch flies: {n.get('why') or 'not known'}."
    return " ".join(["Launch's call: " + no_launch(n)] + ([vehicle(v)] if v.get("made") else []) + [SCORED])


def attach(snap: dict, doc: dict | None) -> None:
    """`launch_call` on each row that has a recorded call."""
    for u, e in pairs(snap, doc):
        u["launch_call"] = text(e)


def resolve_by(e: dict) -> str:
    """When the calls are settled at the latest: NO_LAUNCH_DAYS after the last window closes."""
    return predictions._iso(predictions._dt(e["windows"][-1][1]) + timedelta(days=predictions.NO_LAUNCH_DAYS))
