"""Faults Launch finds in its own reading, for the suite watchdog: data/faults.json, schema `launch-faults/1`.

    {"schema": "launch-faults/1", "program": "launch", "generated_at": UTC, "about": str,
     "faults": [{"id", "kind", "program", "opened", "deadline", "subject", "detail", "link"}]}

- `id` is stable from run to run for one fault, so a reader can tell a fault it has seen from a new one.
- `kind`: `partial-read`, a live notice's times read only in part (notam.schedule_faults: the periods read do not
  reach its B) or C), so a period may be lost); `schedule-unread`, a live notice whose D) schedule does not read (its
  whole B) to C) is shown); `repeat-miss`, one cause on two or more scored misses of one prediction by the method as
  it stands (data/scores.json `repeats`, misscause.py), id `miss:<prediction>:<cause>`, the launches named in
  `detail` (scores.json keeps them as fixtures). More kinds may be added; a reader passes over a kind it does not
  know as a plain fault.
- `opened`: when the fault came to be: a notice's issue time (its text is fixed, so the fault is as old as it); for a
  repeat miss, the liftoff of the second miss, when the cause was first seen twice.
- `deadline`: when the fault starts to matter: a notice's B), the first moment its area may be closed; for a repeat
  miss, the listed time of the next launch whose figure the cause could touch (or the opening of the next closure, for
  the vehicle), else the run's time. A deadline in the past means it matters now.
- `subject`: what it is about (a notice number and FIR); `detail`: what is wrong, in words; `link`: where to look.

A fault here never stops a run or a deploy: it is data for the watchdog (COP's watch.yml), which files it on the queue.
Only notices still in force are listed, and not those whose text says they are not for a launch (`off_live`). A
repeat miss is listed while its misses are current; it goes when the method changes.
"""
from __future__ import annotations

import re

SCHEMA = "launch-faults/1"
PATH = "data/faults.json"
SITE = "https://launch.theintelligence.company"
AREA_PART = re.compile(r" area \d+$")


def _kind(faults: list[dict]) -> str:
    return "schedule-unread" if any(f.get("part") == "D)" for f in faults) else "partial-read"


def repeat_misses(repeats: list[dict] | None, generated: str) -> list[dict]:
    """data/scores.json `repeats` (misscause.repeats) as `repeat-miss` faults."""
    out = []
    for r in repeats or []:
        names = ", ".join(f"{x.get('label') or x['id']} ({(x.get('time') or '')[:10]})" for x in r["fixtures"])
        nxt = r.get("next") or {}
        out.append({"id": r["id"], "kind": "repeat-miss", "program": "launch", "opened": r.get("since"),
                    "deadline": nxt.get("time") or generated, "subject": f"{r['key']}: {r['cause']}",
                    "detail": f"{r['n']} scored misses of the {r['key'].replace('_', ' ')} prediction, by the method "
                              f"as it stands, have one cause, {r['label'].lower()}: {r['rule']} Launches: {names}."
                              + (f" Next it could touch: {nxt.get('label') or nxt.get('id')}." if nxt else ""),
                    "link": f"{SITE}/#method?{r['key']}"})
    return out


def collect(areas: list[dict], generated: str, repeats: list[dict] | None = None) -> dict:
    """The faults in this run's live areas (nms.areas: `read_faults`), one per notice (a notice of several rings is
    one), and the causes seen on two scored misses (`repeats`, data/scores.json), soonest deadline first."""
    seen: dict[str, dict] = {}
    for a in areas or []:
        rf = a.get("read_faults")
        span = a.get("span") or {}
        if not rf or a.get("off_live") or (span.get("end") or "") <= generated:
            continue
        subject = AREA_PART.sub("", a.get("key") or a.get("id") or "")
        if not subject or subject in seen:
            continue
        kind = _kind(rf)
        seen[subject] = {"id": f"read:{subject}", "kind": kind, "program": "launch",
                         "opened": a.get("issued") or span.get("start"), "deadline": span.get("start"),
                         "subject": subject,
                         "detail": f"{subject}'s times were not read in full: " + "; ".join(f["why"] for f in rf) + ".",
                         "link": f"{SITE}/#live"}
    faults = sorted([*seen.values(), *repeat_misses(repeats, generated)], key=lambda f: (f["deadline"] or "", f["id"]))
    return {"schema": SCHEMA, "program": "launch", "generated_at": generated,
            "about": "Faults Launch finds in its own reading of live notices and in its scored misses, for the "
                     "suite watchdog. Not a statement about any launch.", "faults": faults}
