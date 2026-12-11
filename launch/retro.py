"""The change log's backfill: dated events for launches flown before Launch's stores began (19 Nov 2026), read after
the fact and marked `retro`. Built by hand (`python tools/launch.py retro`); the result, history/changelog_retro.json,
is committed. No request of its own.

What it reads, and what each gives (measured 10 Dec 2026 over the 888 launches Launch Library 2 lists from 1 Jan 2024
to 18 Nov 2026; `coverage` in the output holds the counts of the last build):
  LL2's launch records (the `previous` list in detailed mode, 100 a page; the pages are read beforehand and kept
  outside the repo)      every dated update note (launch/ll2updates.py): an update before launch for 99%, one that
                         cites notices ("per NOTAMs", navigational warnings) for about half
  the History list (data/launches.json), joined to LL2's launch by time (within MATCH_MIN; the nearer pad when two
  qualify), for its notices' issue times:
    Joey0609/notams      a NOTAM's `created` time, where its month file gives one (2026 only)
    Wayback copies       an archived FAA TFR's issue date (history/wayback.json), an NGA warning's
    charted notices      the date-time group heading a navigational warning's text (`DDHHMMZ MON YY` above its number)
    NotamForChina        no issue time: its notices carry their windows only
A notice heard of from more than one source is one event, at the earliest issue time. Notice events stop at UNTIL:
from then on the stores keep each notice with the time Launch read it (launch/changelog.py). Update events cover every
launch in the pages read; launch/ll2updates.events() puts one copy of each beside the live stores' own.

Events, in launch/changelog.py's shape, each `retro: true`:
  update   {"at", "kind": "update", "source": "ll2", "id", "comment", "link" or "via"}
  notice   {"at", "at_basis": "issued", "kind": "notice", "number", "source", "fir"?, "issuing_state"?, "span"?,
            "link"?}

`notices_file()` writes the notice events to history/changelog-events/retro-notices.json, which launch/changelog.py
reads; the update events reach it through data/changelog-events/ll2-updates.json (launch/ll2updates.handed_in()).

A retro event was read after the fact: it has no time Launch first saw it, and none is guessed.

Standard-library Python only.
"""
from __future__ import annotations

import bisect
import math
import re
from datetime import datetime, timedelta, timezone

from . import ll2updates

SCHEMA = "launch-changelog-retro/1"
DATASET = "changelog-retro"
UNTIL = "2026-11-19T00:00:00Z"   # the stores began; notices after this are the stores' own
MATCH_MIN = 30                   # an LL2 launch and a History record this close in time are one launch
ABOUT = ("Dated events for launches flown before Launch's stores began, read after the fact (retro): Launch Library "
         "2's update notes for each launch, and the issue times of the closure notices tied to it that a source "
         "dates. A retro event has no time Launch first saw it.")
CREDITS = {"ll2": "Launch data: Launch Library 2, The Space Devs (thespacedevs.com)",
           "joey": "Joey0609/notams (MIT)",
           "wayback": "Internet Archive copies of FAA TFR pages and NGA warnings (US Government works)",
           "chart": "Launch's charted notices (public navigational warnings)"}
MONTHS = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
DTG_HEAD = re.compile(r"\b(\d{2})(\d{2})(\d{2})Z\s+(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s+(\d{2}|\d{4})"
                      r"[ \t]*\r?\n\s*((?:NAVAREA\s+[IVXL]+|HYDROPAC|HYDROLANT|HYDROARC)\s+\d+/\d+)")


def _dt(s) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def _iso(d: datetime | None) -> str | None:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else None


def _nm(a, b) -> float:
    (lon1, lat1), (lon2, lat2) = a, b
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * 3440.065 * math.asin(min(1.0, math.sqrt(h)))


def dtg_headers(text: str) -> list[tuple[str, str]]:
    """(warning number, issue time) for each date-time group that heads a navigational warning in a text."""
    out = []
    for m in DTG_HEAD.finditer(text or ""):
        day, hh, mm, mon, yy, num = m.groups()
        year = int(yy) + (2000 if len(yy) == 2 else 0)
        try:
            at = datetime(year, MONTHS[mon], int(day), int(hh), int(mm), tzinfo=timezone.utc)
        except ValueError:
            continue
        out.append((" ".join(num.split()), _iso(at)))
    return out


def ll2_launches(raw_rows: list[dict]) -> list[dict]:
    """Raw LL2 launch records (detailed mode) as {"ll2", "name", "net", "pad": [lon, lat] or None, "updates"}."""
    out = {}
    for r in raw_rows or []:
        if not isinstance(r, dict) or not r.get("id") or not r.get("net"):
            continue
        pad = r.get("pad") or {}
        try:
            xy = [float(pad["longitude"]), float(pad["latitude"])]
        except (KeyError, TypeError, ValueError):
            xy = None
        out[r["id"]] = {"ll2": r["id"], "name": r.get("name") or "", "net": r["net"], "pad": xy,
                        "updates": ll2updates.from_raw(r)}
    return sorted(out.values(), key=lambda x: (x["net"], x["ll2"]))


def match(launches: list[dict], records: list[dict]) -> dict:
    """LL2 id -> the History record of the same launch: within MATCH_MIN of its time, the nearer pad when two
    qualify (else the nearer time). A record already naming the LL2 id wins."""
    timed = sorted((r for r in records or [] if _dt(r.get("time")) and r.get("status") != "notice"),
                   key=lambda r: r["time"])
    times = [_dt(r["time"]) for r in timed]
    named = {r["ll2"]: r for r in records or [] if isinstance(r.get("ll2"), str)}
    out = {}
    for x in launches:
        if x["ll2"] in named:
            out[x["ll2"]] = named[x["ll2"]]
            continue
        t = _dt(x["net"])
        i = bisect.bisect_left(times, t - timedelta(minutes=MATCH_MIN))
        cand = [timed[j] for j in range(i, len(timed)) if times[j] <= t + timedelta(minutes=MATCH_MIN)]
        if not cand:
            continue
        if len(cand) > 1 and x.get("pad"):
            placed = [r for r in cand if isinstance(r.get("pad"), list) and len(r["pad"]) == 2]
            if placed:
                cand = sorted(placed, key=lambda r: _nm(x["pad"], r["pad"]))
                out[x["ll2"]] = cand[0]
                continue
        out[x["ll2"]] = min(cand, key=lambda r: abs(_dt(r["time"]) - t))
    return out


def notice_events(rec: dict, tfr_issued: dict, chart_texts: dict) -> list[dict]:
    """The record's notices that a source dates, one event per notice number at its earliest issue time."""
    found = []
    for n in rec.get("joey_notices") or []:
        if n.get("created") and n.get("number"):
            ev = {"at": n["created"], "number": n["number"], "source": "joey",
                  **{k: n[k] for k in ("fir", "issuing_state") if n.get(k)}}
            if n.get("start") and n.get("end"):
                ev["span"] = [n["start"], n["end"]]
            found.append(ev)
    for n in rec.get("archive_notices") or []:
        issued = n.get("issued") or (tfr_issued.get(n.get("id")) if n.get("kind") == "faa-tfr" else None)
        if not issued:
            continue
        num = n.get("number") or n.get("id")
        ev = {"at": issued, "number": num, "source": "wayback"}
        if n.get("kind") == "faa-tfr":
            ev["issuing_state"] = "US"
            if n.get("start") and n.get("end"):
                ev["span"] = [n["start"], n["end"]]
        if n.get("source"):
            ev["link"] = n["source"]
        found.append(ev)
    for h in rec.get("chart") or []:
        for text in chart_texts.get(h) or []:
            for num, at in dtg_headers(text):
                found.append({"at": at, "number": num, "source": "chart"})
    best: dict = {}
    for ev in found:
        at = _iso(_dt(ev["at"]))
        if not at:
            continue
        ev = {**ev, "at": at}
        k = " ".join(str(ev["number"]).split()).upper()
        if k not in best or at < best[k]["at"]:
            best[k] = ev
    return [{"at": e["at"], "at_basis": "issued", "kind": "notice", "retro": True,
             **{k: v for k, v in e.items() if k != "at"}} for e in sorted(best.values(), key=lambda e: e["at"])]


def build(raw_rows: list[dict], records: list[dict], tfr_issued: dict | None, chart_events: list[dict] | None,
          read_at: str | None, now: str, until: str = UNTIL) -> dict:
    """The backfill document. raw_rows: LL2 detailed launch records; records: the History list's records;
    tfr_issued: archived TFR id -> issue time (history/wayback.json); chart_events: history/history.json events."""
    launches = ll2_launches(raw_rows)
    joined = match(launches, records)
    texts = {e["id"]: e.get("texts") or [] for e in chart_events or [] if e.get("id")}
    out, cov = [], {"launches": 0, "before_until": 0, "matched": 0, "ll2_update": 0, "ll2_update_before_launch": 0,
                    "ll2_update_citing_notices": 0, "notice_issue_time": 0,
                    "by_source": {s: 0 for s in ("joey", "wayback", "chart", "nfc")}}
    cites = re.compile(r"notam|navarea|hydropac|hydrolant|hydroarc|navwarn|nav warn|warning|closure|tfr", re.I)
    for x in launches:
        rec = joined.get(x["ll2"])
        before = x["net"] < until
        events = [{"at": u["at"], "kind": "update", "source": "ll2", "id": u["id"], "comment": u["comment"],
                   **{k: u[k] for k in ("link", "via") if u.get(k)}, "retro": True} for u in x["updates"]]
        notices = notice_events(rec, tfr_issued or {}, texts) if rec and before else []
        events += notices
        cov["launches"] += 1
        if before:
            cov["before_until"] += 1
            cov["matched"] += bool(rec)
            pre = [u for u in x["updates"] if u["at"] < x["net"]]
            cov["ll2_update"] += bool(x["updates"])
            cov["ll2_update_before_launch"] += bool(pre)
            cov["ll2_update_citing_notices"] += any(cites.search(u["comment"]) for u in pre)
            cov["notice_issue_time"] += bool(notices)
            for s in ("joey", "wayback", "chart"):
                cov["by_source"][s] += any(e["source"] == s for e in notices)
        if not events:
            continue
        out.append({"ll2": x["ll2"], "name": x["name"], "net": x["net"],
                    **({"record": rec["id"]} if rec else {}),
                    "events": sorted(events, key=lambda e: (e["at"], e["kind"], str(e.get("id") or e.get("number"))))})
    n = cov["before_until"] or 1
    cov["share"] = {k: round(cov[k] / n, 3) for k in ("matched", "ll2_update_before_launch",
                                                       "ll2_update_citing_notices", "notice_issue_time")}
    cov["share_by_source"] = {k: round(v / n, 3) for k, v in cov["by_source"].items()}
    return {"program": "launch", "dataset": DATASET, "schema": SCHEMA, "about": ABOUT, "generated_at": now,
            "ll2_read_at": read_at, "until": until, "credits": CREDITS, "coverage": cov,
            "n": len(out), "launches": out}


def notices_file(doc: dict) -> dict:
    """The backfill's notice events as a change-log events file (history/changelog-events/retro-notices.json),
    each naming its launch by `ll2`. The update events go through launch/ll2updates.handed_in() instead."""
    events = [{**e, "ll2": x["ll2"]} for x in doc.get("launches") or [] for e in x.get("events") or []
              if e.get("kind") == "notice"]
    return {"source": "retro-notices", "generated_at": doc.get("generated_at"), "until": doc.get("until"),
            "credits": {k: v for k, v in CREDITS.items() if k != "ll2"}, "n": len(events), "events": events}


def by_ll2(doc: dict | None) -> dict:
    """The backfill's launches by LL2 id, for launch/changelog.py."""
    return {x["ll2"]: x for x in (doc or {}).get("launches") or [] if x.get("ll2")}
