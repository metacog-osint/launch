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
  actual       what flew (the score row's `actual`); None while that is not known.
  ll2_right_at the first time Launch Library 2 carried what flew: its first listing where that already named it, else
               the change-log `detail` event that changed the fact to it (`vehicle`; for the payload series, the first
               change of the `mission` name after the listing, since the series is read from it). None where it never
               did within the change log.

Counting rules, written before any figure was read:
  1. Only rows where Launch made a call count. "agree": the call is what was listed. "differ": it is not, or nothing was
     listed ("listed: none").
  2. Where they differ and what flew is known: "Launch right" (the call flew), "listing right" (the listed fact flew),
     "neither". Still to be known: "open".
  3. Lead, in hours: `ll2_right_at` less Launch's `since`, for a call that flew. Positive when Launch said it first.
     Within leadtime.SAME_RUN_H either way it is "same run". A right call Launch Library 2 never matched in the change
     log is "listing never", with no figure.
  4. Every count is shown with its n, 0 included, never as a rate when n is 0.
Standard library only.
"""
from __future__ import annotations

import re
import statistics
from datetime import datetime, timezone

from .leadtime import SAME_RUN_H

FACTS = {"vehicle": "vehicle", "payload_series": "mission"}   # fact -> the change-log detail field that changes it
LABELS = {"vehicle": "Vehicle", "payload_series": "Payload series"}
CLASSES = ("agree", "Launch right", "listing right", "neither", "open")
LEADS = ("ahead", "behind", "same run", "listing never")
ABOUT = ("Launch's own vehicle and payload series calls against what Launch Library 2 listed: agreed or differed, who "
         "was right where they differed, and the hours by which Launch's call came before Launch Library 2 first carried "
         "what flew (positive when Launch was first). The flight path is not compared: the listing gives no path.")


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


def ll2_right_at(entry: dict | None, fact: str, listed, actual) -> tuple[str | None, str | None]:
    """When Launch Library 2 first carried what flew, and on what basis (the module docstring)."""
    if not entry or actual is None:
        return None, None
    evs = sorted(entry.get("events") or [], key=lambda e: e.get("at") or "")
    first = next((e["at"] for e in evs if e.get("kind") == "listed" and e.get("source") == "ll2"), None)
    field = FACTS[fact]
    changes = [(e["at"], e["fields"][field]) for e in evs
               if e.get("kind") == "detail" and "ll2" in (e.get("sources") or ["ll2"]) and field in (e.get("fields") or {})]
    if fact == "vehicle":
        start = changes[0][1][0] if changes else listed
        if first and norm(start) == norm(actual):
            return first, "first listing"
        hit = next((at for at, (_, new) in changes if norm(new) == norm(actual)), None)
        return (hit, "corrected") if hit else (None, None)
    if first and listed is not None and norm(listed) == norm(actual):
        return first, "first listing"
    late = next((at for at, _ in changes if not first or at >= first), None)
    return (late, "mission name changed") if late else (None, None)


def row(x: dict, w: dict, since_at: str | None, entry: dict | None) -> dict:
    fact = w["key"]
    call, listed, actual = w.get("predicted"), w.get("listed"), w.get("actual")
    out = {"id": x["id"], "label": x.get("label"), "time": x.get("time"), "fact": fact, "launch": call,
           "since": since_at, "listed": listed, "actual": actual}
    if w.get("closure"):
        out["closure"] = w["closure"]
    if listed is not None and norm(call) == norm(listed):
        out["class"] = "agree"
    elif actual is None:
        out["class"] = "open"
    elif norm(call) == norm(actual):
        out["class"] = "Launch right"
    elif listed is not None and norm(listed) == norm(actual):
        out["class"] = "listing right"
    else:
        out["class"] = "neither"
    if listed is None:
        out["listed_none"] = True
    at, basis = ll2_right_at(entry, fact, listed, actual)
    out["ll2_right_at"], out["ll2_basis"] = at, basis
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
        differ = [r for r in rs if r["class"] != "agree"]
        out[fact] = {"label": LABELS[fact], "n": len(rs), **c, "differ": len(differ),
                     "listed_none": sum(1 for r in differ if r.get("listed_none")),
                     **{k: sum(r.get("lead") == k for r in rs) for k in LEADS},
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
            "not_compared": {"path": "Launch Library 2 gives an orbit name, not a flight path."}, "rows": rows}
