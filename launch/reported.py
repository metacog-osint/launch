"""Missile launches reported after the fact, for a state that announces none: North Korea.

North Korea publishes no closure for its missile tests, so a test area can never show one. Two official kinds of report
come after the launch, and this module keeps both:
- Notices. Japan's and South Korea's air traffic authorities file a NOTAM within minutes ("MISSILE LAUNCHED FROM NORTH
  KOREA"). Cordon's NMS subset holds them; nms.launch_report() reads them and the NMS ledger keeps them (`kept` "report",
  no rings), because Japan cancels its own within the hour.
- Reports. What Japan's Ministry of Defense and South Korea's Joint Chiefs of Staff then publish: launch times, heights
  and ranges. Entered by hand in history/reported_launches.json, each with its link, in Launch's words.

One event is one state's launches of one UTC day, `<state>-<YYYY-MM-DD>`, so an event keeps its id as reports come in. An
event's time is the first launch time a report gives, else the first notice's issue time, which is the latest the first
launch can have been (`time_basis`). Each is a report of a launch by the authority named. None is a warning or a
forecast, and GCAT's own record of the flight comes later, on the History tab.

Standard library only; no request.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

FILE = "history/reported_launches.json"
OUT = "data/reported_launches.json"
LIVE_DAYS = 30   # the Live tab's list
FEED_DAYS = 7    # as feed.FLOWN_DAYS
NOTE = "Reported by the authorities named, after the launch. Not a warning or a forecast."
_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
REPORT_FIELDS = {"by", "by_state", "via", "url", "published", "at_least", "count", "type", "from", "toward", "launches"}
LAUNCH_FIELDS = {"time", "apogee_km", "range_km", "range_over"}


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def _iso(s: str) -> str:
    return _dt(s).strftime("%Y-%m-%dT%H:%M:%SZ")


def check(doc: dict) -> list[str]:
    """Every problem in history/reported_launches.json. Empty means it may be published."""
    out, seen = [], set()
    for e in doc.get("events") or []:
        i = e.get("id") or "?"
        if not re.match(r"^[A-Z]{2}-\d{4}-\d{2}-\d{2}$", i) or i in seen:
            out.append(f"{i}: the id is not STATE-YYYY-MM-DD, or is used twice")
        seen.add(i)
        if not (e.get("reports") or e.get("notices")):
            out.append(f"{i}: neither a report nor a notice")
        for n in e.get("notices") or []:
            if not n.get("key") or not _UTC.match(str(n.get("issued"))) or n["issued"][:10] != i[3:]:
                out.append(f"{i}: a notice needs its key and an issue time on that day")
        for r in e.get("reports") or []:
            if set(r) - REPORT_FIELDS:
                out.append(f"{i}: fields not in the schema: {', '.join(sorted(set(r) - REPORT_FIELDS))}")
            if not r.get("by") or not re.match(r"^https://\S+$", str(r.get("url"))):
                out.append(f"{i}: a report needs who made it and an https link")
            for x in r.get("launches") or []:
                if set(x) - LAUNCH_FIELDS or not _UTC.match(str(x.get("time"))) or x["time"][:10] != i[3:]:
                    out.append(f"{i}: a launch needs a time on that day, and only the schema's fields")
    return out


def load(root: Path) -> dict:
    p = Path(root) / FILE
    doc = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"events": []}
    if bad := check(doc):
        raise ValueError(f"{FILE}: " + "; ".join(bad))
    return doc


def events(doc: dict, ledger: dict | None) -> list[dict]:
    """The file's events and the NMS ledger's `report` notices as one list, newest first, each with its time."""
    by: dict[str, dict] = {}
    for e in doc.get("events") or []:
        by[e["id"]] = {"id": e["id"], "state": e["id"][:2], "reports": list(e.get("reports") or []),
                       "notices": {n["key"]: dict(n) for n in e.get("notices") or []}}
    for n in (ledger or {}).get("notices") or []:
        if n.get("kept") != "report" or not (n.get("issued") and n.get("reported_state")):
            continue
        at = _iso(n["issued"])
        i = f"{n['reported_state']}-{at[:10]}"
        e = by.setdefault(i, {"id": i, "state": n["reported_state"], "reports": [], "notices": {}})
        key = f"{n.get('number')} {n.get('fir') or ''}".strip()
        e["notices"].setdefault(key, {"key": key, "issued": at, "state": n.get("issuing_state")})
    out = []
    for e in by.values():
        notices = sorted(e["notices"].values(), key=lambda n: (n["issued"], n["key"]))
        times = sorted(x["time"] for r in e["reports"] for x in r.get("launches") or [])
        out.append({**e, "notices": notices, "time": times[0] if times else notices[0]["issued"] if notices
                    else e["id"][3:] + "T00:00:00Z",
                    "time_basis": "report" if times else "notice" if notices else "day"})
    return sorted(out, key=lambda e: e["time"], reverse=True)


def recent(evs: list[dict], now: datetime, days: int) -> list[dict]:
    return [e for e in evs if timedelta(0) <= now - _dt(e["time"]) <= timedelta(days=days)]


def _hm(t: str) -> str:
    return t[11:16]


def report_text(r: dict) -> str:
    """One report as a sentence: "Japan's Ministry of Defense: at least 2 ballistic missiles from ...; 07:27 UTC, ..."."""
    n, kind = r.get("count"), r.get("type") or "missile"
    what = (f"{'at least ' if r.get('at_least') else ''}{n} {kind}{'s' if n != 1 else ''}" if n else f"several {kind}s")
    s = f"{r['by']}: {what}" + (f" from {r['from']}" if r.get("from") else "") + (
        f" toward {r['toward']}" if r.get("toward") else "")
    parts = []
    for x in r.get("launches") or []:
        bits = [f"about {_hm(x['time'])} UTC"]
        if x.get("apogee_km"):
            bits.append(f"height about {x['apogee_km']} km")
        if x.get("range_km"):
            bits.append(f"range {'over' if x.get('range_over') else 'about'} {x['range_km']} km")
        parts.append(", ".join(bits))
    return s + ("; " + "; ".join(parts) if parts else "") + (f" (as reported by {r['via']})" if r.get("via") else "") + "."


def rows(evs: list[dict]) -> list[dict]:
    """The events as the Live tab shows them: each report with its sentence."""
    return [{**e, "reports": [{**r, "text": report_text(r)} for r in e["reports"]]} for e in evs]


def published(doc: dict, evs: list[dict]) -> dict:
    """data/reported_launches.json: every event, the notices' included."""
    return {k: v for k, v in doc.items() if k != "events"} | {"note": NOTE, "n": len(evs), "events": rows(evs)}
