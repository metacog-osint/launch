"""The payload call from public claims: what people said a scheduled launch would carry, read before lift-off.

Only where the repeat areas make no call (launch/repeats.py). There a claim on file names the series, at the rate
claims resting on the same thing were right on past launches (docs/validation/claims.md, Chinese launches, each read
from the replies made up to then):
- "reported": passed on by other watchers or an outlet, not announced: 108 of 125 series claims (86%, range 79 to 92%).
- "worked out": a member's reasoning from drop zones, the orbit or an earlier launch, or any claim with a question
  mark: 31 of 39 (79%, range 64 to 91%).
An announced payload is the schedule's business, and a claim that does not say what it rests on has no rate of its
own: neither makes a call, and both stay on file. Where the repeat areas make a call, a claim changes nothing: on past
launches it added nothing there.

The rates come from forum thread titles. A claim from another kind of source (Bluesky, an outlet, a post read by hand)
has no record of its own yet, so every call says so and its confidence is low.

Claims are read from history/claims_live.json, a reviewed file a person fills: one row a claim, with the launch id,
the series, what it rested on, how firm it was, when it was posted, the kind of source and the link. No handle or name
of a private person, and no post text. Echoes are one claim: a person files the origin, not each repost. Where the
claims on file name different series, no call is made. A claim never ties a notice to a launch and never changes a
report's grade.

Standard library only; no request.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import nocall, repeats
from . import programs as P

INPUT = "public claims"
REPORTED, WORKED_OUT, ANNOUNCED, NOT_STATED = "reported", "worked out", "announced", "not stated"
RESTED_ON = (REPORTED, WORKED_OUT, ANNOUNCED, NOT_STATED)
STATED, GUESSED = "stated", "guessed"
SOURCE_KINDS = ("watcher", "member", "outlet", "agency", "operator")
# docs/validation/claims.md: right / cases, rate, 95% range.
RATES = {REPORTED: {"k": 108, "n": 125, "rate": 0.86, "lo": 0.79, "hi": 0.92},
         WORKED_OUT: {"k": 31, "n": 39, "rate": 0.79, "lo": 0.64, "hi": 0.91}}
CONFIDENCE = "low"
WHY_CONFIDENCE = ("the rate comes from forum thread titles, and claims from other kinds of source have no record of "
                  "their own yet")
FIELDS = ("launch", "series", "rested_on", "firmness", "posted_utc", "source_kind", "link")


def named_series() -> set[str]:
    """Every series a claim may name: programmes with a name of their own, as repeats.series_of() reads them."""
    return {name for _, name, _, _ in P.PROGRAMMES if name not in repeats.HEADINGS}


def check(doc: dict) -> list[str]:
    """What is wrong with a claims file, [] if nothing."""
    out, names = [], named_series()
    for i, c in enumerate(doc.get("claims") or []):
        miss = [f for f in FIELDS if f not in c]
        if miss:
            out.append(f"claim {i}: missing {', '.join(miss)}")
            continue
        if c["series"] not in names:
            out.append(f"claim {i}: {c['series']!r} is not a series with a name of its own (launch/programs.py)")
        if c["rested_on"] not in RESTED_ON:
            out.append(f"claim {i}: rested_on {c['rested_on']!r}")
        if c["firmness"] not in (STATED, GUESSED):
            out.append(f"claim {i}: firmness {c['firmness']!r}")
        if c["source_kind"] not in SOURCE_KINDS:
            out.append(f"claim {i}: source_kind {c['source_kind']!r}")
        if not str(c["posted_utc"]).endswith("Z"):
            out.append(f"claim {i}: posted_utc must be UTC, ending Z")
    return out


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    doc = json.loads(path.read_text(encoding="utf-8"))
    bad = check(doc)
    if bad:
        raise ValueError(f"{path.name}: " + "; ".join(bad))
    return doc.get("claims") or []


def kind(c: dict) -> str | None:
    """Which rate a claim carries: REPORTED, WORKED_OUT, or None where it makes no call."""
    if c["rested_on"] in (ANNOUNCED, NOT_STATED):
        return None
    if c["firmness"] == GUESSED or c["rested_on"] == WORKED_OUT:
        return WORKED_OUT
    return REPORTED


def call(claims: list[dict], before: str | None) -> dict | None:
    """The call from the claims on one launch posted before `before` (its lift-off), None where none makes one."""
    use = [c for c in claims if kind(c) and (not before or c["posted_utc"] < before)]
    if not use:
        return None
    series = {c["series"] for c in use}
    if len(series) > 1:
        return nocall.none(nocall.UNCLEAR, "public claims name different series: " + ", ".join(sorted(series)))
    best = max((kind(c) for c in use), key=lambda k: RATES[k]["rate"])
    r = RATES[best]
    return {"made": True, "value": series.pop(), "p": r["rate"], "lo": r["lo"], "hi": r["hi"], "right": r["k"],
            "cases": r["n"], "confidence": CONFIDENCE, "why_confidence": WHY_CONFIDENCE, "inputs": [INPUT],
            "rested_on": best, "claims": [{k: c[k] for k in ("rested_on", "firmness", "posted_utc", "source_kind", "link")}
                                          for c in sorted(use, key=lambda c: c["posted_utc"])]}


def attach(records: list[dict], claims: list[dict]) -> int:
    """Each upcoming launch whose payload call repeats.attach() did not make, and that has a claim on file, gains the
    claims' call in its place. Returns how many calls were made."""
    by: dict[str, list[dict]] = {}
    for c in claims:
        by.setdefault(c["launch"], []).append(c)
    done = 0
    for r in records:
        if r.get("status") != "upcoming" or r["id"] not in by:
            continue
        have = (r.get("call") or {}).get("payload_series") or {}
        if have.get("made") or have.get("why") == nocall.NO_ORBIT:
            continue
        c = call(by[r["id"]], r.get("time"))
        if c is None:
            continue
        r.setdefault("call", {})["payload_series"] = c
        done += c["made"]
    return done


SHOWN = ("series", "rested_on", "firmness", "posted_utc", "source_kind", "link")


def show(records: list[dict], claims: list[dict]) -> int:
    """Every launch with a claim on file gains `public_claims`: each claim posted before its lift-off, oldest first,
    whatever made the call and whether or not a claim made it. Announced and unsourced claims and claims that name
    different series are all listed: the card shows them beside Launch's own call, marked unconfirmed. Returns how
    many launches gained a list."""
    by: dict[str, list[dict]] = {}
    for c in claims:
        by.setdefault(c["launch"], []).append(c)
    done = 0
    for r in records:
        use = [c for c in by.get(r["id"], []) if not r.get("time") or c["posted_utc"] < r["time"]]
        if not use:
            continue
        r["public_claims"] = [{k: c[k] for k in SHOWN} for c in sorted(use, key=lambda c: c["posted_utc"])]
        done += 1
    return done


def words(c: dict) -> str:
    """A claims call as sentences, the same as site_src/livecard.js payloadCall()."""
    pct = f"{round(100 * c['p'])}%"
    n = len(c["claims"])
    what = "reported by others" if c["rested_on"] == REPORTED else "worked out or guessed"
    return (f"Payload series {c['value']} is {repeats.term_for(c['p'])['term'].lower()} ({pct} chance), from "
            f"{n} unconfirmed public claim{'s' if n != 1 else ''} posted before lift-off; no closure area gives a call. "
            f"The {pct} is how often a claim {what} was right on past launches: {c['right']} of {c['cases']}. "
            f"Confidence: {c['confidence']}, because {c['why_confidence']}.")
