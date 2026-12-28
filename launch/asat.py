"""Anti-satellite (ASAT) tests on the History tab: the reviewed list history/asat_tests.json, one row a GCAT launch.

Each row names the test's system (Nudol, IS, SC-19, Program 437 ...), its trajectory (direct ascent or co-orbital), its
target (or none), whether the target was hit, whether the test left catalogued debris (Secure World Foundation's
count from the public catalogue), the testing state, a grade and its sources.

Grades (doctrine/method.md):
- confirmed: the testing state acknowledged the test or the programme it belonged to, or the target was hit and the
  test left catalogued debris;
- reported: known only from other governments' statements, analysts' lists (SWF, McDowell, GCAT) or the press.

attach(): a History record whose GCAT tag is listed gains `asat` (the row, for the page) and the programmes of its
system and grade (GRADES), and loses NAMED (a name that merely says ASAT). A listed test with no record in this build
(GCAT's list here reaches back to catalog.MISSILES_SINCE; most tests are older) becomes a record of its own, built from
the GCAT fields the row carries, id "asat:<tag>". Those records are returned apart (launches.json `asat.records`) and
the page adds them to its list, so nothing else that reads the records (feeds, scores, base rates) sees them.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import programs as P

FILE = "history/asat_tests.json"
GRADES = {"confirmed": P.ASAT_CONFIRMED, "reported": P.ASAT_REPORTED}
NAMED = P.ASAT_NAMED
TRAJECTORIES = ("direct ascent", "co-orbital")
SOURCE_LABEL = "ASAT test list (reviewed)"
_TAG = re.compile(r"^\d{4}-[A-Z]?\d+$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def load(root: Path) -> dict | None:
    p = Path(root) / FILE
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def problems(doc: dict | None) -> list[str]:
    """Every problem in the list. Empty means it may be published."""
    if not doc:
        return []
    out, seen = [], set()
    srcs = doc.get("sources") or {}
    for k, s in srcs.items():
        if not (s.get("publisher") and s.get("title") and str(s.get("url") or "").startswith("https://")):
            out.append(f"source {k}: publisher, title and an https url are needed")
    for r in doc.get("tests") or []:
        tag = r.get("tag") or "?"
        if not _TAG.match(tag):
            out.append(f"{tag}: not a GCAT launch tag")
        if tag in seen:
            out.append(f"{tag}: listed twice")
        seen.add(tag)
        if not r.get("system"):
            out.append(f"{tag}: no system")
        if r.get("trajectory") not in TRAJECTORIES:
            out.append(f"{tag}: trajectory must be one of {TRAJECTORIES}")
        if r.get("grade") not in GRADES:
            out.append(f"{tag}: grade must be one of {tuple(GRADES)}")
        if r.get("grade") == "confirmed" and not r.get("basis"):
            out.append(f"{tag}: a confirmed test says on what basis")
        if r.get("debris") not in ("yes", "no"):
            out.append(f"{tag}: debris must be yes or no")
        if (r.get("debris") == "yes") != bool(r.get("debris_pieces")):
            out.append(f"{tag}: debris yes goes with a count of pieces, and only then")
        if r.get("hit") not in (None, "yes", "no"):
            out.append(f"{tag}: hit must be yes, no or null")
        t = r.get("target")
        if t is not None and not (isinstance(t, dict) and t.get("name")):
            out.append(f"{tag}: a target needs a name (or null for none)")
        if not r.get("sources") or any(s not in srcs for s in r["sources"]):
            out.append(f"{tag}: every source must be one of the file's sources")
        la = r.get("launch") or {}
        if not _DATE.match(la.get("date") or "") or la.get("lon") is None or la.get("lat") is None or not la.get("country"):
            out.append(f"{tag}: launch needs date, country, lon and lat")
    return out


def target_text(t: dict | None) -> str:
    if not t:
        return "None"
    return t["name"] + (f" ({t['cospar']})" if t.get("cospar") else "")


def fact(row: dict) -> dict:
    """What the page shows of a test: the row less its launch fields."""
    return {k: v for k, v in row.items() if k not in ("launch", "tag")}


def _progs(progs: list[str], row: dict) -> list[str]:
    keep = [p for p in progs or [] if p != NAMED and p not in GRADES.values()]
    return keep + [p for p in (row["system"], GRADES[row["grade"]]) if p not in keep]


def own_record(row: dict) -> dict:
    """A test GCAT's list in this build does not reach: its record from the row's GCAT fields."""
    la = row["launch"]
    kind = P.launch_kind(la.get("kind"), la.get("category"))
    co = row["trajectory"] == "co-orbital"
    r = {"id": "asat:" + row["tag"], "status": "launched",
         "time": la.get("time") or la["date"] + "T00:00:00Z", "time_basis": "time" if la.get("time") else "date",
         "actor": la["country"],
         "label": " · ".join(x for x in (la.get("vehicle_raw"), la.get("flight") or la.get("mission")) if x),
         "vehicle": P.vehicle(la.get("vehicle_raw")), "gcat_vehicle": la.get("vehicle_raw"),
         "payload": la.get("mission") or la.get("flight"), "flight": la.get("flight"),
         "programmes": _progs([], row), "mtype": P.MIL if co else P.MSL,
         "pad": [la["lon"], la["lat"]], "pad_basis": "site", "site": la.get("site"),
         "orbit": P.orbit_class(la.get("category")) if kind == P.ORBITAL else "Suborbital", "kind": kind,
         "outcome": la.get("outcome"), "sources": ["gcat", "asat"], "gcat": row["tag"], "areas": 0,
         "asat": fact(row)}
    if la.get("date_uncertain"):
        r["time_uncertain"] = True
    if la.get("site_uncertain"):
        r["site_uncertain"] = True
    return r


def attach(records: list[dict], doc: dict | None) -> dict | None:
    """Mark the listed tests on `records` (in place); returns launches.json's `asat` block: the tests with no record
    here as records of their own, the sources and what the list leaves out, or None with no list."""
    if not doc:
        return None
    rows = {r["tag"]: r for r in doc.get("tests") or []}
    done = set()
    for rec in records:
        row = rows.get(rec.get("gcat") or "")
        if not row or rec.get("status") == "notice":
            continue
        rec["asat"] = fact(row)
        rec["programmes"] = _progs(rec.get("programmes"), row)
        if "asat" not in rec["sources"]:
            rec["sources"].append("asat")
        done.add(row["tag"])
    own = [own_record(r) for tag, r in rows.items() if tag not in done]
    own.sort(key=lambda r: (r["time"], r["id"]))
    return {"note": doc.get("note"), "reviewed": doc.get("reviewed"), "sources": doc.get("sources") or {},
            "left_out": doc.get("left_out") or [], "on_records": len(done), "records": own}
