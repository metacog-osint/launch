"""How far ahead of the community Launch shows a launch: its lead over the NASASpaceflight forum, known watchers and
Launch Library 2, per event, from the change log Launch already builds (launch/changelog.py). No request.

Times kept per event (row), each from Launch's own stores:
  issued   the earliest issue time of a closure notice on the event: the log's `notice` events with `at_basis`
           "issued", and the NMS ledger's `issued` (data/nms-closures.json) for the notices a closure listing names
  read     when Launch first read one of those notices (`seen` on a notice event, else the NMS ledger's `first_seen`)
  shown    Launch's first public showing: the first time it listed the event as a closure with no listed launch
           (`listed` from source "closure"), or tied a notice to the launch (`tied`), whichever came first. Each run
           publishes what it reads, so the run's time is the showing's time.
  named    when Launch first named the vehicle for a closure with no listed launch: the earliest vehicle call made
           (`made` true) in data/predictions.json `closures` whose notices are the event's. A listed launch's
           vehicle comes from its schedule, not from Launch, so it has none.
  forum    the first NASASpaceflight forum post on the launch held in an archived copy (the report log's forum
           records, `retro`), with its basis: "source" (the post's own time) or "capture" (it existed no later than
           the earliest capture). The live forum site is never read. Beside it, `forum_cited`: the earliest Launch
           Library 2 update note that links a forum post (it existed no later than that note).
  watchers the first public post by a known watcher: a grade C report that is not the forum (analysts and
           trackers, and private members' posts kept unconfirmed), at the post's time
  ll2      when Launch first read the launch listed on Launch Library 2 (`listed` from source "ll2")

Counting rules, written before any figure was read:
  1. A closure flagged counts as first notice; naming the vehicle is scored apart (basis "named", from `named`).
  2. Closures where nothing flew count: each is a flag with no launch behind it, so the share ahead falls when
     Launch flags everything. A row is "nothing flew" when it never flew and its time passed more than PASSED_H ago.
  3. A launch the community had first counts as behind; a launch that flew with no showing by Launch is missed.
  4. A forum first post is known only from an archived copy. With none, the row is open, never ahead. A bound that
     puts the post at or before Launch's showing (a capture, or a Launch Library 2 note citing the post) makes the
     row behind; a bound after it leaves the row open.
  5. Launch's showing and the source's time within SAME_RUN_H of each other are "same run": Launch reads its sources
     in one run, so neither came first. It counts in the share's denominator, not as ahead.
  6. A watcher post or a Launch Library 2 listing that never came is "none": the source said nothing, which is not a
     measured lead, so it is left out of the share and the lead figures.
Lead is the community's time less Launch's showing, in hours: positive when Launch showed it first. Rows that are
still to fly ("pending") are listed and not counted. Share ahead = ahead / (ahead + behind + same run + missed + nothing flew).

The record begins when Launch's stores do (the log's `since`); launches flown before that are backfills Launch never
watched live and are left out. Standard library only.
"""
from __future__ import annotations

import statistics
from datetime import datetime, timedelta, timezone

PATH = "data/leadtime.json"
SCHEMA = "launch-leadtime/1"
PASSED_H = 24          # a closure or listing this long past its time with no launch is "nothing flew"
SAME_RUN_H = 0.25      # within this of each other, Launch and the source were read in the same run: neither was first
FORUM = "NASASpaceflight forum"
FORUM_HOST = "forum.nasaspaceflight.com"
SOURCES = ("forum", "watchers", "ll2")
COUNTED = ("ahead", "behind", "same run", "missed", "nothing flew")


def _dt(t: str | None) -> datetime | None:
    if not t:
        return None
    return datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(timezone.utc)


def _iso(d: datetime | None) -> str | None:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else None


def _first(times) -> datetime | None:
    ds = [d for d in (_dt(t) for t in times) if d]
    return min(ds) if ds else None


def _hours(a: datetime, b: datetime) -> float:
    return round((a - b).total_seconds() / 3600, 2)


def _nms_index(nms_doc: dict | None) -> dict:
    """NMS ledger by "<number> <FIR>", as the change log names notices."""
    out = {}
    for n in (nms_doc or {}).get("notices") or []:
        if n.get("number") and n.get("fir"):
            out.setdefault(f"{n['number']} {n['fir']}", []).append(n)
    return out


def _named_index(pred_doc: dict | None) -> dict:
    """Notice number -> earliest time a vehicle call was made for a closure carrying it."""
    out = {}
    for c in (pred_doc or {}).get("closures") or []:
        v = ((c.get("readings") or {}).get("vehicle")) or {}
        at = _dt(v.get("predicted_at")) if v.get("made") else None
        if not at:
            continue
        for num in c.get("notices") or []:
            if num not in out or at < out[num]:
                out[num] = at
    return out


def times(entry: dict, nms: dict, named: dict) -> dict:
    """The kept times of one change-log entry (the module docstring)."""
    evs = entry.get("events") or []
    nums = set()
    issued, read, shown, forum, cited, watch, ll2 = [], [], [], [], [], [], []
    for ev in evs:
        k = ev.get("kind")
        if k == "notice" and not ev.get("retro"):
            nums.add(ev.get("number"))
            if ev.get("at_basis") == "issued":
                issued.append(ev.get("at"))
            read.append(ev.get("seen"))
            shown.append(ev.get("tied"))
        elif k == "listed" and ev.get("source") == "closure":
            nums.update(ev.get("notices") or [])
            shown.append(ev.get("at"))
        elif k == "listed" and ev.get("source") == "ll2":
            ll2.append(ev.get("at"))
        elif k == "update" and FORUM_HOST in (ev.get("link") or ""):
            cited.append(ev.get("at"))
        elif k == "report" and ev.get("publisher") == FORUM:
            forum.append((ev.get("at"), ev.get("at_basis") or "source"))
        elif k == "report" and ev.get("grade") == "C":
            watch.append(ev.get("at"))
    for num in nums:
        for n in nms.get(num) or []:
            issued.append(n.get("issued"))
            read.append(n.get("first_seen"))
    fs = sorted((d, b) for d, b in ((_dt(t), b) for t, b in forum) if d)
    src = [d for d, b in fs if b != "capture"]
    cap = [d for d, b in fs if b == "capture"]
    nm = [named[n] for n in nums if n in named]
    return {"issued": _first(issued), "read": _first(read), "shown": _first(shown), "named": min(nm) if nm else None,
            "forum": min(src) if src else None, "forum_capture": min(cap) if cap else None,
            "forum_cited": _first(cited), "watchers": _first(watch), "ll2": _first(ll2)}


def outcome(entry: dict, now: datetime) -> str:
    if entry.get("flown"):
        return "flew"
    t = _dt(entry.get("net"))
    return "nothing flew" if t and t < now - timedelta(hours=PASSED_H) else "pending"


def _status(h: float) -> str:
    return "same run" if abs(h) <= SAME_RUN_H else "ahead" if h > 0 else "behind"


def judge(source: str, t: dict, at: datetime | None, out: str) -> dict:
    """One source against Launch's showing `at` (shown or named): status, lead in hours where measured, and a bound."""
    if out == "pending":
        return {"status": "pending"}
    if out == "nothing flew":
        return {"status": "nothing flew"} if at else {"status": "not counted"}
    if not at:
        return {"status": "missed"}
    if source == "forum":
        if t["forum"]:
            h = _hours(t["forum"], at)
            return {"status": _status(h), "lead_h": h}
        bounds = [d for d in (t["forum_capture"], t["forum_cited"]) if d]
        if bounds and min(bounds) <= at:
            return {"status": "behind", "at_most_h": _hours(min(bounds), at),
                    "basis": "capture" if min(bounds) == t["forum_capture"] else "cited by Launch Library 2"}
        return {"status": "open"}
    c = t[source]
    if not c:
        return {"status": "none"}
    h = _hours(c, at)
    return {"status": _status(h), "lead_h": h}


def summary(rows: list, basis: str) -> dict:
    out = {}
    for s in SOURCES:
        js = [r[basis][s] for r in rows if basis in r]
        n = {k: sum(j["status"] == k for j in js) for k in (*COUNTED, "open", "none", "pending")}
        leads = sorted(j["lead_h"] for j in js if "lead_h" in j)
        den = sum(n[k] for k in COUNTED)
        out[s] = {**n, "n": den, "measured": len(leads),
                  "median_h": round(statistics.median(leads), 2) if leads else None,
                  "min_h": leads[0] if leads else None, "max_h": leads[-1] if leads else None,
                  "share_ahead": round(n["ahead"] / den, 3) if den else None}
    return out


def build(log: dict | None, nms_doc: dict | None = None, pred_doc: dict | None = None, now: str | None = None) -> dict | None:
    """The lead-time document from the full change log (before changelog.split)."""
    if not log:
        return None
    since = log.get("since") or ""
    now_d = _dt(now or log.get("generated_at")) or datetime.now(timezone.utc)
    nms, named = _nms_index(nms_doc), _named_index(pred_doc)
    rows = []
    for e in log.get("launches") or []:
        if since and (e.get("net") or "") < since:
            continue
        t = times(e, nms, named)
        out = outcome(e, now_d)
        if out == "nothing flew" and not t["shown"]:
            continue
        if not (t["shown"] or out == "flew"):
            continue
        row = {"id": e["id"], "name": e.get("name"), "net": e.get("net"), "outcome": out,
               "closure": e["id"].startswith("upcoming:closure:"),
               **{k: _iso(v) for k, v in t.items()},
               "flag": {s: judge(s, t, t["shown"], out) for s in SOURCES}}
        if t["named"]:
            row["named_lead"] = {s: judge(s, t, t["named"], out) for s in SOURCES}
        rows.append(row)
    rows.sort(key=lambda r: r["net"] or "", reverse=True)
    named_rows = [{"named": r["named_lead"]} for r in rows if "named_lead" in r]
    return {"program": "launch", "dataset": "leadtime", "schema": SCHEMA, "generated_at": _iso(now_d), "since": since or None,
            "about": "How far ahead of the NASASpaceflight forum, known watchers and Launch Library 2 Launch first showed "
                     "each launch or closure. Lead is the community's first time less Launch's, in hours: positive "
                     "when Launch was first. Forum times come from archived copies only; with none the row is open.",
            "rules": "launch/leadtime.py",
            "flag": summary(rows, "flag"), "named": summary(named_rows, "named"),
            "open_rows": sum(r["flag"]["forum"]["status"] == "open" for r in rows),
            "n": len(rows), "rows": rows}
