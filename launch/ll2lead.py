"""Launch's own calls against Launch Library 2's listing, fact by fact: for each scored launch, whether Launch's vehicle
and payload series calls agreed with what Launch Library 2 listed, who was right where they differed, and how many hours
Launch's call came before Launch Library 2 first carried what flew. From data/scores.json, the change log
(launch/changelog.py) and data/predictions.json, so no request. It goes in data/scores.json as `lead_over_ll2`.

Facts: `vehicle` and `payload_series` (doctrine/predictions.md). The flight path has no Launch Library 2 side: the
listing gives an orbit name, not a path, so it is not compared.

Per launch and fact (a row):
  launch       Launch's call (`predicted`) and `since`, the first run that said it (data/predictions.json; for a closure's
               call, the closure's reading). None where Launch made no call.
  listed       what Launch Library 2 listed when the reading was frozen (the score row's `listed`); None where it listed
               no launch or no such fact.
  noted        the payload series a dated update note of Launch Library 2's named before Launch's reading was frozen,
               where the listing itself named none: `series`, `at` (the note's own time), `hedged`. Absent otherwise.
  actual       what flew (the score row's `actual`); None while that is not known.
  ll2_right_at the first time Launch Library 2 carried what flew, and `ll2_basis`, how: the listing (its first listing
               where that already named it, else the change-log `detail` event that changed the vehicle or the mission
               name to it, after the flight included), or a dated update note that named the payload series, whichever
               came first. None where it never did within the change log.
  ll2_listed_at  the same for the listing alone.

Counting rules. 1 to 4 were written before any figure was read (launch-1.64); 5 and 6 are a correction made after
(launch-1.91, CORRECTIONS), because the first rules left out Launch Library 2's update notes:
  1. Only rows where Launch made a call count. "agree": the call is what was listed. "differ": it is not, or nothing was
     listed ("listed: none").
  2. Where they differ and what flew is known: "Launch right" (the call flew), "listing right" (the listed fact flew),
     "neither". Still to be known: "open".
  3. Lead, in hours: `ll2_right_at` less Launch's `since`, for a call that flew. Positive when Launch said it first.
     Within leadtime.SAME_RUN_H either way it is "same run". A right call Launch Library 2 never matched in the change
     log is "listing never", with no figure.
  4. Every count is shown with its n, 0 included, never as a rate when n is 0.
  5. An update note that names a payload series counts from its own time, hedged ("probably", "uncertain") or not. The
     basis says which. A series is read from a note or a mission name by launch/programs.py, as it is from a listing.
  6. Where the listing names no series and a note posted before the reading was frozen does, the note stands for the
     listing: a call that names the same series is in a class of its own, "same as a note", and does not differ.
Notes are read for the payload series alone, because a listing always names a vehicle.
Standard library only.
"""
from __future__ import annotations

import re
import statistics
from datetime import datetime, timezone

from . import programs
from .leadtime import SAME_RUN_H
from .repeats import HEADINGS

FACTS = {"vehicle": "vehicle", "payload_series": "mission"}   # fact -> the change-log detail field that changes it
LABELS = {"vehicle": "Vehicle", "payload_series": "Payload series"}
NOTED = "same as a note"
CLASSES = ("agree", NOTED, "Launch right", "listing right", "neither", "open")
BASES = ("first listing", "corrected", "mission name changed", "note", "hedged note")   # ll2_basis
LEADS = ("ahead", "behind", "same run", "listing never")
HEDGE = re.compile(r"\b(probabl|likel|possibl|uncertain|presum|suspect|perhaps|maybe|may be|could be|unconfirmed|believed|"
                   r"speculat|tbc\b)|\?(?!\w)|to be confirmed", re.I)
ABOUT = ("Launch's own vehicle and payload series calls against what Launch Library 2 listed or said in a dated update "
         "note: agreed or differed, who was right where they differed, and the hours by which Launch's call came before "
         "Launch Library 2 first carried what flew (positive when Launch was first). The flight path is not compared: "
         "the listing gives no path.")
# What was published before a rule changed, kept as it stood.
CORRECTIONS = [{
    "date": "2026-12-30", "method": "launch-1.91", "fact": "payload_series",
    "was": {"rule": "Only the listing's own fields counted: its first listing, or the first change of its mission name.",
            "method": "launch-1.64 to launch-1.90", "n": 2, "differ": 2, "Launch right": 2, "ahead": 1, "listing never": 1,
            "measured": 1, "median_h": 95.95},
    "why": "Launch Library 2's dated update notes had named the Yaogan series as probable before Launch's first call for "
           "both launches: 14 Dec 2026 07:36 UTC against 18:49 UTC for the Long March 6A launch of 18 Dec, and 17 Dec "
           "19:06 UTC against 21 Dec 18:32 UTC for the Long March 4B launch of 26 Dec. The change log also lacked the "
           "name the listing took after the second flight. The new rule was written after these figures were seen.",
}]


def _dt(t: str | None) -> datetime | None:
    if not t:
        return None
    return datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(timezone.utc)


def _hours(a: datetime, b: datetime) -> float:
    return round((a - b).total_seconds() / 3600, 2)


def norm(v) -> str:
    """A name compared without case, spaces or dashes: "Kuaizhou-1A" and "Kuaizhou 1A" are one vehicle."""
    return re.sub(r"[^0-9a-z]", "", str(v or "").lower())


def _since_index(pred_doc: dict | None) -> dict:
    """(entry id, fact) -> the reading's `since` (first run that said it), for made calls only."""
    out = {}
    for grp in ("launches", "closures"):
        for e in (pred_doc or {}).get(grp) or []:
            for fact in FACTS:
                x = (e.get("readings") or {}).get(fact) or {}
                if x.get("made"):
                    out[(e.get("id"), fact)] = x.get("since") or x.get("predicted_at")
    return out


def _log_index(cl_doc: dict | None) -> dict:
    """LL2 id -> its change-log entry."""
    return {e["ll2"]: e for e in (cl_doc or {}).get("launches") or [] if e.get("ll2")}


def series_named(text) -> list[str]:
    """The payload series a mission name or a note names; a heading ("Rideshare") is none. A note is prose, so the text is
    broken at its lower-case words: "with Yaogan series" names Yaogan, while "Aerjiliya Yaogan-3A", a customer's
    satellite, stays whole and names none."""
    parts = [t for t in re.split(r"(?<![\w-])[a-z]+(?![\w-])", str(text or "")) if t.strip()]
    return [p for p in programs.programmes(*parts)[0] if p not in HEADINGS]


def _names(fact: str, text, actual) -> bool:
    """True when a listed vehicle or mission name, or a series, is what flew."""
    if text is None or actual is None:
        return False
    if norm(text) == norm(actual):
        return True
    if fact == "vehicle":
        return norm(programs.vehicle(str(text))) == norm(programs.vehicle(str(actual)))
    return actual in series_named(text)


def _events(entry: dict | None) -> list[dict]:
    return sorted((entry or {}).get("events") or [], key=lambda e: e.get("at") or "")


def notes(entry: dict | None) -> list[dict]:
    """Launch Library 2's update notes that name one payload series, oldest first: {series, at, hedged}. A note that names
    several is left out, since it does not say which one the launch carries."""
    out = []
    for e in _events(entry):
        if e.get("kind") != "update" or e.get("source") != "ll2" or not e.get("at"):
            continue
        named = series_named(e.get("comment"))
        if len(named) == 1:
            out.append({"series": named[0], "at": e["at"], "hedged": bool(HEDGE.search(e["comment"]))})
    return out


def ll2_listed_at(entry: dict | None, fact: str, listed, actual) -> tuple[str | None, str | None]:
    """When Launch Library 2's listing itself first carried what flew, and on what basis."""
    if not entry or actual is None:
        return None, None
    evs = _events(entry)
    first = next((e["at"] for e in evs if e.get("kind") == "listed" and e.get("source") == "ll2"), None)
    field = FACTS[fact]
    changes = [(e["at"], e["fields"][field]) for e in evs
               if e.get("kind") == "detail" and "ll2" in (e.get("sources") or ["ll2"]) and field in (e.get("fields") or {})]
    if first and _names(fact, changes[0][1][0] if changes else listed, actual):
        return first, "first listing"
    hit = next((at for at, (_, new) in changes if _names(fact, new, actual)), None)
    return (hit, "corrected" if fact == "vehicle" else "mission name changed") if hit else (None, None)


def ll2_right_at(entry: dict | None, fact: str, listed, actual) -> tuple[str | None, str | None]:
    """When Launch Library 2 first carried what flew, in its listing or a note, and on what basis (the module docstring)."""
    at, basis = ll2_listed_at(entry, fact, listed, actual)
    if fact == "payload_series" and actual is not None:
        n = next((n for n in notes(entry) if norm(n["series"]) == norm(actual)), None)
        if n and (at is None or n["at"] < at):
            return n["at"], "hedged note" if n["hedged"] else "note"
    return at, basis


def row(x: dict, w: dict, since_at: str | None, entry: dict | None) -> dict:
    fact = w["key"]
    call, listed, actual = w.get("predicted"), w.get("listed"), w.get("actual")
    out = {"id": x["id"], "label": x.get("label"), "time": x.get("time"), "fact": fact, "launch": call,
           "since": since_at, "listed": listed, "actual": actual}
    if w.get("closure"):
        out["closure"] = w["closure"]
    said = listed
    if fact == "payload_series" and listed is None:
        cut = w.get("predicted_at") or x.get("time") or ""
        noted = next((n for n in reversed(notes(entry)) if n["at"] <= cut), None)   # the last one before the freeze
        if noted:
            out["noted"], said = noted, noted["series"]
    if listed is not None and norm(call) == norm(listed):
        out["class"] = "agree"
    elif listed is None and said is not None and norm(call) == norm(said):
        out["class"] = NOTED
    elif actual is None:
        out["class"] = "open"
    elif norm(call) == norm(actual):
        out["class"] = "Launch right"
    elif said is not None and norm(said) == norm(actual):
        out["class"] = "listing right"
    else:
        out["class"] = "neither"
    if listed is None:
        out["listed_none"] = True
    at, basis = ll2_right_at(entry, fact, listed, actual)
    out["ll2_right_at"], out["ll2_basis"] = at, basis
    out["ll2_listed_at"] = ll2_listed_at(entry, fact, listed, actual)[0]
    if actual is not None and norm(call) == norm(actual) and since_at:
        if at:
            h = _hours(_dt(at), _dt(since_at))
            out["lead_h"] = h
            out["lead"] = "same run" if abs(h) <= SAME_RUN_H else "ahead" if h > 0 else "behind"
        else:
            out["lead"] = "listing never"
    return out


def summary(rows: list[dict]) -> dict:
    out = {}
    for fact in FACTS:
        rs = [r for r in rows if r["fact"] == fact]
        c = {k: sum(r["class"] == k for r in rs) for k in CLASSES}
        leads = sorted(r["lead_h"] for r in rs if "lead_h" in r)
        differ = [r for r in rs if r["class"] not in ("agree", NOTED)]
        out[fact] = {"label": LABELS[fact], "n": len(rs), **c, "differ": len(differ),
                     "listed_none": sum(1 for r in differ if r.get("listed_none")),
                     **{k: sum(r.get("lead") == k for r in rs) for k in LEADS},
                     "leads_by": {b: sum(r["ll2_basis"] == b for r in rs if "lead_h" in r) for b in BASES},
                     "measured": len(leads), "median_h": round(statistics.median(leads), 2) if leads else None,
                     "min_h": leads[0] if leads else None, "max_h": leads[-1] if leads else None}
    return out


def build(scores: dict | None, cl_doc: dict | None, pred_doc: dict | None) -> dict | None:
    """`lead_over_ll2` for data/scores.json, from its launches (with the closure calls they carry) and the full log."""
    if not scores:
        return None
    since, log = _since_index(pred_doc), _log_index(cl_doc)
    rows = []
    for x in scores.get("launches") or []:
        lid = x["id"][4:] if x["id"].startswith("ll2:") else None
        for w in x.get("rows") or []:
            if w.get("key") not in FACTS or w.get("verdict") == "not made" or w.get("predicted") is None:
                continue
            src = (w.get("closure"), w["key"]) if w.get("closure") else (x["id"], w["key"])
            rows.append(row(x, w, since.get(src), log.get(lid)))
    rows.sort(key=lambda r: (r["time"] or "", r["fact"]), reverse=True)
    return {"about": ABOUT, "rules": "launch/ll2lead.py", "same_run_h": SAME_RUN_H, "facts": summary(rows),
            "corrections": CORRECTIONS, "not_compared": {"path": "Launch Library 2 gives an orbit name, not a flight path."}, "rows": rows}
