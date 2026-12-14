"""Where Launch gives no figure of its own, what a reader is told: one plain word and, where it is known, the reason.

    waiting          no notice for the launch was out when it was read: usual until a few days before liftoff, not a fault
    unknown          nothing to go on: no closure tied, no earlier launch on the area, too few past launches
    unclear          the evidence conflicts: earlier launches on the area flew different vehicles or series
    schedule         the listing gives it, so Launch makes no call of its own
    does not apply   a suborbital flight has no orbit to read
    not yet          the launch flew before Launch made that kind of call

In the data such a reading keeps `made` false, and its row in the scores the verdict "not made"; `state` (a key of
WORDS) and `why` stand beside it. None of them is a hit or a miss. A reading stored before launch-1.19 carried no
`state`: state_of() works it out from what the record holds, and gives no reason the record does not.

site_src/nocall.js holds the same words for the page. Standard library only; no request.
"""
from __future__ import annotations

from . import programs as P

WAITING, UNKNOWN, UNCLEAR, SCHEDULE, NO_USE, NOT_YET = ("waiting", "unknown", "unclear", "schedule", "does not apply",
                                                        "not yet")
WORDS = {WAITING: "No notice found", UNKNOWN: "Unknown", UNCLEAR: "Unclear", SCHEDULE: "From the schedule", NO_USE: "Doesn't apply",
         NOT_YET: "Not predicted yet"}

NO_NOTICE = "no published NOTAMs or navigation warnings found for this launch yet"
NO_ORBIT = "a suborbital flight has no orbit to read"
NO_PAD = "its pad is not known"
LISTED = "the schedule names the vehicle, so Launch makes no call of its own"
NEVER_LISTED = "no source Launch reads listed it before it flew"

ORBIT_KEYS = ("inclination", "node_time", "path", "payload_series")   # read from launches to orbit alone
# The method version that first made each call, and its date; a key not here was read from the first version on.
_DEC10, _DEC14 = ("launch-1.11", "10 Dec 2026"), ("launch-1.18", "14 Dec 2026")
BEGAN = {"inclination": _DEC10, "node_time": _DEC10, "stage_roles": _DEC10, "payload_series": _DEC14}


def none(state: str, why: str | None = None) -> dict:
    """A reading with no figure."""
    assert state in WORDS, state
    return {"made": False, "state": state, **({"why": why} if why else {})}


def suborbital(kind: str | None) -> bool:
    return bool(kind) and kind not in (P.ORBITAL, P.NOT_KNOWN)


def say(what: str, c: dict) -> str:
    """"Vehicle unknown: no earlier launch used this area." for a sentence of running text. Waiting for a notice is the
    reason alone, as a sentence of its own."""
    if c.get("state") == WAITING and c.get("why"):
        return c["why"][0].upper() + c["why"][1:] + "."
    word = WORDS.get(c.get("state"), WORDS[UNKNOWN]).lower()
    return f"{what} {word}" + (f": {c['why']}" if c.get("why") else "") + "."


def _version(m: str | None) -> tuple:
    try:
        return tuple(int(x) for x in (m or "").split("-")[1].split("."))
    except (IndexError, ValueError):
        return ()


def state_of(key: str, x: dict, entry: dict | None = None) -> tuple[str, str | None]:
    """(state, reason or None) of the reading `x` of `key` that gave no figure. `entry`: the launch's in the prediction
    record, for its `kind` and whether it was never listed (`unlisted`). What the reading says itself comes first."""
    entry, why = entry or {}, x.get("why") or x.get("note")
    if x.get("state") in WORDS:
        return x["state"], why
    if entry.get("unlisted"):
        return UNKNOWN, why or NEVER_LISTED
    if key == "vehicle" and x.get("listed") and not why:
        return SCHEDULE, LISTED
    if key in ORBIT_KEYS and suborbital(entry.get("kind")):
        return NO_USE, NO_ORBIT
    if why:
        return (UNCLEAR if " flew different " in why else UNKNOWN), why
    v = _version(x.get("method"))
    if v and key in BEGAN and v < _version(BEGAN[key][0]):
        return NOT_YET, "Launch first made this call on {1} ({0})".format(*BEGAN[key])
    return UNKNOWN, None
