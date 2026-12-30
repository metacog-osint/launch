"""A change log for each launch: its dated events, oldest first, built from Launch's own kept stores. No request.

Reads what `collect` already keeps for good:
  the upcoming store (launch/schedule.py)  each source's first and last listing, every field a source changed with
                                           the time Launch saw the change, and the joins between sources' records
  the LL2 ledger (launch/ll2ledger.py)     the launch as flown, and the fields changed after flight
  the launch ledger's closures             the closure areas Launch tied to a launch, and when it first did
  the NMS closure ledger (launch/nms.py)   each NOTAM's issue time, issuing state, the notice it replaces, its span
  the report log (launch/reports.py)       public reports that name the launch, graded by the kind of source
  the run's live areas                     the issue time of an NGA warning still in force (not kept once it expires)

One entry per launch: a scheduled launch a source lists or listed, a closure with no listed launch, and every launch
the LL2 ledger shows flown since the stores began (SINCE in the output), listed beforehand or not.

Events (`kind`), each with `at` (the event's own time, UTC) and, where it differs, `seen` (when Launch read it):
  listed     a source first listed the launch; source `closure` is Launch's own record of a closure with no listing
  delisted   a source stopped listing it more than DELIST_H before its scheduled time (`at` is the last listing seen)
  joined     two sources' records were found to be one launch
  net        the scheduled time moved: `from`, `to`, `shift_h` (later is positive), `sources`
  status     the listing's status changed: `from`, `to`
  detail     other listed fields changed (`fields`: name, vehicle, mission, pad, orbit, window): old and new. A name
             the listing took between the store's last reading and the LL2 ledger's first (after the flight, when the
             schedule no longer carries the launch) is one too, with `at_basis` "LL2 last updated": `at` is then the
             latest it can have changed (`after_flight()`)
  notice     a closure notice tied to the launch: `number`, `source`, issuing state and FIR, the notice it `replaces`,
             its span, and its `areas` with distance and bearing from the pad. `at` is the issue time where a store
             has it (`at_basis` "issued"); else the time Launch first tied the notice to the launch ("first tied").
             `tied` is that time in either case. `order` ranks the launch's areas outward from the pad (1 nearest,
             `of` the number of ranks), leaving out the pad's own hazard area. Areas at about one distance share a
             rank (`bands()`: within CLUSTER_NM, or CLUSTER_FRAC of the distance, as the flight paths group them),
             so a notice reissued for the same area keeps its rank. The log does not say which stage an area is for.
  report     a public report names the launch: `grade` (A operator or agency, B news outlet, C forum or social post),
             publisher, title and link. `at` is its publication time, `seen` when Launch first read it. A private
             individual's post carries `unconfirmed: true` and no link (launch/reports.py).
  flown      Launch Library 2 shows it launched: `status`

Events other modules hand in (`extra`, below; this module checks them and does not need editing for them):
  update            a dated update Launch Library 2 lists on the launch (its `updates`): `comment` (LL2's words),
                    `link` (`info_url`), `by` (LL2's `created_by`, a role or bot name, never a private person's name).
                    `at` is LL2's `created_on`. Shown beside a move of the scheduled time within REPORT_NEAR_H; never
                    as its cause unless the comment says so.
  notice-cancelled  a closure notice was cancelled: `number` (the cancelled notice, as in `notice`), `by` (the
                    cancelling NOTAM's number, when there is one), `source`, `fir`. `at` is the cancelling notice's
                    issue time (`at_basis` "issued") or when Launch first saw the cancellation ("first seen").
  notice-expired    a notice left the active set before its stated end: `number`, `source`, `end` (its stated end),
                    `at` the first run it was missing from (`at_basis` "first missing"), `last_seen` the last run that
                    had it.
  notice            a closure notice read from an archive or another source (a backfill: `retro`), in the shape
                    above: `number`, `source`, `at_basis`, and as known `issuing_state`, `fir`, `span`, `link`
                    (its archived copy). Dropped when the stores already tie a notice of that number to the launch.
  report            a dated public report, as above. Reports in the report log (launch/reports.py, with
                    `launch_hint.ll2` and `published_utc`) arrive by themselves; one whose source gives no post time
                    (`time_basis` capture) stands at its earliest capture with `at_basis` "capture", an upper bound
                    on when it was posted. Each carries its `claim` (slip, scrub, notice, announcement, cancellation,
                    outcome) and `extracted` ({"notices": [...], "new_net", "new_net_precision", "reason"}) where the
                    record has them, and `retro` when it was read from an archive. A record tied to its launch by a
                    GCAT tag alone is placed through `gcat_ll2()`. A lane that does not write to the
                    report log hands them in here with `grade`, `publisher`, `title`, `url`, and optionally
                    `extracted` ({"notam": ..., "new_net": ..., "reason": ...}, facts in our own words, no post text).
Every handed-in event may carry `retro: true` (read after the fact from an archive or a backfill, not as it
happened), `seen` and `basis`; each keeps its document's `source` as `lane`. A handed-in document is {"source": "<module or lane>", "events": [...]}, and each event
names its launch by `ll2` (a Launch Library 2 id) or `launch` (an entry id here, such as "upcoming:closure:<key>").
`build_site` reads every `data/changelog-events/*.json` (written by a run) and `history/changelog-events/*.json`
(committed backfill). An event of a kind not in EXTRA_KINDS, or without `at`, is counted in `rejected` and dropped.
A handed-in event for a launch with no entry yet gets one: from the LL2 ledger when it lists the launch, else named
by the event's `name`.

Pre-launch watch (`watch`, on each entry; `watch()`): what changed in the WATCH_DAYS before the launch time (the
flown time once it has flown, else the scheduled time as it stands), each item with `flag` and `at`:
  notice-replaced    a tied notice replaced an earlier one: `number`, `replaces`, and `areas_changed` (true when the
                     two notices' areas differ by more than SHAPE_NM in distance or SHAPE_DEG in bearing; None when
                     the replaced notice is not in the log)
  notice-cancelled   a tied notice was cancelled: `number`, `by`
  notice-expired     a tied notice left the active set before its stated end: `number`, `end`
  net-outside        the launch time lies outside every tied notice's span (BEFORE_H early counting): `net`, `spans`
  day-disagrees      as net-outside, and no notice's span touches the launch time's UTC day either (a listing dated
                     only to a day is checked by its day alone)
The last two are read against the notices standing at the launch time (tied by then, not cancelled), and `at` is the
last move of the scheduled time, when there was one. Observations of the stores only: a flag says the listing and its
notices changed or disagree, not which one is right.

Stages: a `notice` area carries `stage` ({role, zone, of, basis}, launch/stages.py) when the closure has one:
`with_stages()` gives it from the vehicle's recurring zones on that corridor from the site. A role is likely, never a
finding; an area with no role names no stage. The rank outward from the pad (`order`, `of`) stands beside it.

`unplaced` (recent file only) holds the private individuals' claims that name no listed launch, as `report` events of
no launch: the log never ties one to a closure or a launch its post did not name.

`summary` counts the moves and gives the lead times; `review` lists what a person should look at: a launch that flew
with no listing or no notice beforehand, slips, a delisting, a failure. The reasons for a slip are not in any store
Launch keeps: a report dated near the move is the nearest thing, and the log puts them side by side.

A log is a record of what Launch read and when. It does not say why anything happened.

Standard-library Python only.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from launch.ascent import CLUSTER_FRAC, CLUSTER_NM
from launch.reports import UNCONFIRMED

DATASET = "changelog"
PATH = "data/changelog.json"            # launches not yet flown, and flown since the stores began
OLDER_PATH = "data/changelog-older.json"  # launches flown before that (backfills), read by History on demand
SCHEMA = "launch-changelog/1"
ABOUT = ("Each launch's dated events as Launch read them: listings, moves of the scheduled time, status changes, "
         "closure notices with their issue times, public reports, and the launch itself. Built from Launch's kept "
         "stores; it covers launches from the day those stores began. `seen` is when Launch read an event; a time "
         "Launch did not see is not guessed.")
FLOWN = {"Success", "Failure", "Partial Failure"}
FAILED = {"Failure", "Partial Failure"}
DELIST_H = 6          # a source that drops a launch this long before its scheduled time delisted it
NEAR_PAD_NM = 30      # the pad's own hazard area: not ranked among the downrange areas
SLIP_H = 1.0          # a move of the scheduled time this large is counted as a slip (or an advance)
REPORT_NEAR_H = 24   # a report or update this close to a move is shown beside it, never as its cause
WATCH_DAYS = 7        # the pre-launch watch reads the events this long before the launch time
BEFORE_H = 1          # a launch time this early before a notice's span still counts as held (live.BEFORE_H)
SHAPE_NM = 25         # a replacing notice's area this far from every replaced area has moved
SHAPE_DEG = 5         # ... or this far round in bearing
DAY_PRECISION = {"Day"}  # live.DAY_PRECISION: a listing known only to its UTC day
EXTRA_KINDS = ("update", "notice", "notice-cancelled", "notice-expired", "report")
QUIET = ("status_name", "orbit_name", "net_precision", "provider_type", "provider_countries", "lat", "lon")


def _dt(s) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def _iso(d: datetime | None) -> str | None:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ") if d else None


def _norm(s) -> str | None:
    return _iso(_dt(s))


def _hours(a, b) -> float | None:
    x, y = _dt(a), _dt(b)
    return round((y - x).total_seconds() / 3600, 1) if x and y else None


def notice_number(area: str | None) -> str:
    """A stored closure's notice: its area id without the ring part ("Q3691/26 ULLL area 2" -> "Q3691/26 ULLL")."""
    return (area or "").split(" area ")[0].split("#")[0].strip()


def change_events(changes: list[dict] | None, source: str | None = None) -> list[dict]:
    """One store change (`fields`: {name: [old, new]}) as net, status and detail events."""
    out = []
    for c in changes or []:
        f, at, src = c.get("fields") or {}, _norm(c.get("at")), c.get("source") or source
        if not at:
            continue
        net = f.get("net")
        if net and len(net) == 2 and net[0] != net[1]:
            ev = {"at": at, "kind": "net", "from": net[0], "to": net[1], "shift_h": _hours(net[0], net[1]),
                  "sources": [src] if src else []}
            if f.get("net_precision") and len(f["net_precision"]) == 2:
                ev["precision"] = f["net_precision"]
            out.append(ev)
        st = f.get("status")
        if st and len(st) == 2 and st[0] != st[1]:
            out.append({"at": at, "kind": "status", "from": st[0], "to": st[1], "sources": [src] if src else []})
        rest = {k: v for k, v in f.items() if k not in ("net", "status", *QUIET) and isinstance(v, list)
                and len(v) == 2 and v[0] != v[1] and not (net and k in ("window_start", "window_end"))}
        if rest:
            out.append({"at": at, "kind": "detail", "fields": rest, "sources": [src] if src else []})
    return out


AFTER_FLIGHT = ("name", "vehicle", "mission", "mission_type", "orbit", "pad")


def after_flight(rec: dict | None, row: dict | None, changes: list[dict] | None) -> list[dict]:
    """What Launch Library 2 changed on a launch between the upcoming store's last reading of it and the LL2 ledger's
    first: the schedule drops a launch once it has flown, and the ledger's first row already carries the new name, so
    neither store logs the change. `at` is LL2's own last update of that row, the latest the change can have been made
    (the ledger's first logged change bounds it too); with no such time after the store's reading, the ledger's."""
    b = ((rec or {}).get("by_source") or {}).get("ll2") or {}
    held = b.get("fields") or {}
    if not held or not row:
        return []
    first, logged = dict(row), sorted(changes or [], key=lambda c: c.get("at") or "")
    for c in reversed(logged):
        first.update({k: v[0] for k, v in (c.get("fields") or {}).items() if isinstance(v, list) and len(v) == 2})
    fields = {k: [held[k], first[k]] for k in AFTER_FLIGHT if held.get(k) and first.get(k) and held[k] != first[k]}
    last, seen = _norm(b.get("last_seen")), _norm(row.get("read_at"))
    ends = [t for t in (_norm(row.get("last_updated")), _norm(logged[0].get("at")) if logged else None) if t]
    at, basis = (min(ends), "LL2 last updated") if ends and (not last or min(ends) > last) else (seen, "LL2 ledger read")
    if not fields or not at:
        return []
    return [{"at": at, "kind": "detail", "fields": fields, "sources": ["ll2"], "at_basis": basis}]


def _merge_same(events: list[dict]) -> list[dict]:
    """Joined sources each log the same move: one event, the earliest reading, with every source that showed it."""
    seen: dict = {}
    out = []
    for e in sorted(events, key=lambda e: e.get("at") or ""):
        if e["kind"] in ("net", "status"):
            key = (e["kind"], e.get("from"), e.get("to"))
        elif e["kind"] == "detail":
            key = ("detail", repr(sorted((k, tuple(map(str, v))) for k, v in e["fields"].items())))
        else:
            out.append(e)
            continue
        if key in seen:
            for s in e.get("sources") or []:
                if s not in seen[key]["sources"]:
                    seen[key]["sources"].append(s)
            continue
        seen[key] = e
        out.append(e)
    return out


def listing_events(rec: dict) -> list[dict]:
    out = []
    net = _dt(rec.get("net"))
    for src, b in sorted((rec.get("by_source") or {}).items()):
        if b.get("first_seen"):
            ev = {"at": _norm(b["first_seen"]), "kind": "listed", "source": src}
            if src == "closure":
                ev["notices"] = list(b.get("notices") or [])
            out.append(ev)
        last = _dt(b.get("last_seen"))
        if src != "closure" and b.get("listed") is False and last and net and last < net - timedelta(hours=DELIST_H):
            out.append({"at": _iso(last), "kind": "delisted", "source": src})
    for j in rec.get("joins") or []:
        if j.get("at"):
            out.append({"at": _norm(j["at"]), "kind": "joined", "record": j.get("joined"), "basis": j.get("basis")})
    return out


def bands(distances) -> dict:
    """{distance: rank outward from the pad, 1 nearest} for the distances beyond NEAR_PAD_NM. A distance within
    CLUSTER_NM (or CLUSTER_FRAC of it) of its band's nearest joins that band."""
    out, rank, start = {}, 0, None
    for d in sorted({d for d in distances if isinstance(d, (int, float)) and d > NEAR_PAD_NM}):
        if start is None or d - start > max(CLUSTER_NM, CLUSTER_FRAC * start):
            rank, start = rank + 1, d
        out[d] = rank
    return out


def notice_events(closures: list[dict], nms_by: dict, live_issued: dict) -> list[dict]:
    """The launch's stored closures, one event a notice. `nms_by`: NMS ledger notices by "number fir" and by number;
    `live_issued`: issue times of live areas by their key (NGA warnings)."""
    order = bands(c.get("distance_nm") for c in closures)
    of = max(order.values(), default=0)
    by: dict = {}
    for c in closures:
        by.setdefault(notice_number(c.get("area")), []).append(c)
    out = []
    for num, cs in sorted(by.items()):
        n = nms_by.get(num) or nms_by.get(num.split(" ")[0]) or {}
        tied = min((x for x in (_norm(c.get("recorded")) for c in cs) if x), default=None)
        issued = _norm(n.get("issued")) or _norm(live_issued.get(num))
        wins = sorted(tuple(w) for c in cs for w in (c.get("windows") or ([c["window"]] if c.get("window") else []))
                      if len(w) >= 2)
        ev = {"at": issued or tied, "at_basis": "issued" if issued else "first tied", "kind": "notice", "number": num,
              "source": cs[0].get("source"), "tied": tied, "level": cs[0].get("level"),
              "areas": sorted(({"area": c.get("area"), "distance_nm": c.get("distance_nm"), "azimuth": c.get("azimuth"),
                                **({"order": order[c["distance_nm"]], "of": of} if c.get("distance_nm") in order else {}),
                                **({"stage": c["stage"]} if c.get("stage") else {})}
                               for c in {(c.get("area"), c.get("distance_nm")): c for c in cs}.values()),
                              key=lambda a: (a.get("distance_nm") or 0, a["area"] or ""))}
        if n:
            ev.update({k: n.get(k) for k in ("issuing_state", "fir", "type") if n.get(k)})
            if n.get("refers_to"):
                ev["replaces"] = n["refers_to"]
            if n.get("first_seen"):
                ev["seen"] = _norm(n["first_seen"])
            if n.get("start") and n.get("end"):
                ev["span"] = [_norm(n["start"]), _norm(n["end"])]
        if "span" not in ev and wins:
            ev["span"] = [wins[0][0], wins[-1][1]]
        if len({w for w in wins}) > 1:
            ev["windows"] = len({w for w in wins})
        if ev["at"]:
            out.append(ev)
    return out


REASON_WORDS = {"weather": "weather", "vehicle": "the vehicle", "payload": "the payload", "ground": "ground systems",
                "range": "the range", "recovery": "recovery", "regulatory": "a regulatory hold", "other": "another cause"}


def _extracted(r: dict) -> dict:
    """The facts a report-log record carries (`extract`, launch/reports.py) in the shape the log shows: the notice
    numbers it gives, the new time with its precision, and the stated reason (its own words of ours, else its class)."""
    ex = r.get("extract") or {}
    out = {}
    if ex.get("notices"):
        out["notices"] = list(ex["notices"])
    if ex.get("net_utc"):
        out["new_net"] = _norm(ex["net_utc"]) or ex["net_utc"]
        if ex.get("net_precision"):
            out["new_net_precision"] = ex["net_precision"]
    if ex.get("backup_utc"):
        out["backup"] = _norm(ex["backup_utc"]) or ex["backup_utc"]
    reason = ex.get("reason") or REASON_WORDS.get(ex.get("reason_kind"))
    if reason:
        out["reason"] = reason
    return out


def gcat_ll2(retro_doc: dict | None, records: list[dict] | None = None) -> dict:
    """GCAT launch tag -> LL2 id, from the committed backfill (launch/retro.py, each launch's `record`) and the
    History list's joined records. It lets a report tied to a launch by its GCAT tag alone (an archived forum
    thread, launch/forums.py) stand in that launch's log; a tie already made elsewhere, never a new join."""
    out = {}
    for x in (retro_doc or {}).get("launches") or []:
        if x.get("ll2") and str(x.get("record") or "").startswith("gcat:"):
            out[x["record"][5:]] = x["ll2"]
    for r in records or []:
        if isinstance(r.get("ll2"), str) and str(r.get("id") or "").startswith("gcat:"):
            out[r["id"][5:]] = r["ll2"]
    return out


def report_events(reports: list[dict]) -> list[dict]:
    out = []
    for r in reports:
        at = _norm(r.get("published_utc"))
        bound = None
        if not at and r.get("time_basis") == "capture":
            # the source gives no post time: the earliest capture or read that shows the claim is an upper bound
            bound = min((t for t in (_norm(r.get("captured_utc")), _norm(r.get("first_seen_utc"))) if t), default=None)
        at = at or bound or _norm(r.get("first_seen_utc"))
        if not at:
            continue   # a retro forum title has no time: it cannot be placed in a log
        ev = {"at": at, "kind": "report", "grade": r.get("grade"), "publisher": r.get("publisher"),
              "title": r.get("title"), "url": r.get("url")}
        if bound:
            ev["at_basis"] = "capture"   # posted no later than `at`; never counted as a first report
        if r.get("first_seen_utc"):
            ev["seen"] = _norm(r["first_seen_utc"])
        if r.get("claim") and r["claim"] != "other":
            ev["claim"] = r["claim"]
        ex = _extracted(r)
        if ex:
            ev["extracted"] = ex
        if r.get("via") == "archive" and r.get("retro"):
            ev["retro"] = True
        if r.get("watcher"):
            ev["watcher"] = r["watcher"]   # a row of history/watchers.json; shown beside the grade, never raises it
        if (r.get("check") or {}).get("state") == UNCONFIRMED:
            ev["unconfirmed"] = True
        out.append(ev)
    return out


def with_stages(closures: list[dict], launch_of, role) -> list[dict]:
    """Copies of the ledger's closures, each with `stage` where `role(site, vehicle, nm, azimuth)` gives one for its
    launch (`launch_of(ll2 id)` -> {site, vehicle} or None). A closure that already has a stage keeps it."""
    out = []
    for c in closures or []:
        r = launch_of(c.get("ll2")) if not c.get("stage") else None
        st = None
        if r and isinstance(c.get("distance_nm"), (int, float)) and isinstance(c.get("azimuth"), (int, float)):
            st = role(r.get("site"), r.get("vehicle"), c["distance_nm"], c["azimuth"])
        out.append({**c, "stage": st} if st else c)
    return out


def extra_events(docs: list[dict] | None) -> tuple[dict, int]:
    """Handed-in events (see the module docstring) by launch: ({("ll2"|"launch", id): [events]}, rejected count)."""
    by: dict = {}
    bad = 0
    for d in docs or []:
        for e in (d or {}).get("events") or []:
            at = _norm(e.get("at"))
            key = ("ll2", e["ll2"]) if e.get("ll2") else ("launch", e["launch"]) if e.get("launch") else None
            if not at or e.get("kind") not in EXTRA_KINDS or not key:
                bad += 1
                continue
            ev = {k: v for k, v in e.items() if k not in ("ll2", "launch")}
            ev["at"] = at
            if ev.get("seen"):
                ev["seen"] = _norm(ev["seen"])
            ev.setdefault("lane", d.get("source"))
            by.setdefault(key, []).append(ev)
    return by, bad


def _notice_key(number: str | None) -> str:
    """A notice number as two sources may both write it: the NOTAM or warning number alone ("A1538/26 NTTT" and
    "A1538/26" -> "A1538/26"; "HYDROPAC 4053/23" -> "HYDROPAC 4053/23"), else the whole id."""
    n = (number or "").strip().upper()
    m = re.match(r"([A-Z]\d{1,5}/\d{2})\b", n)
    return m.group(1) if m else n


def new_notices(events: list[dict], handed: list[dict]) -> list[dict]:
    """Handed-in events, less a `notice` whose number the stores (or an earlier handed-in notice) already hold."""
    have = {_notice_key(e.get("number")) for e in events if e["kind"] == "notice"}
    out = []
    for e in sorted(handed, key=lambda e: e["at"]):
        if e["kind"] == "notice":
            k = _notice_key(e.get("number"))
            if not k or k in have:
                continue
            have.add(k)
        out.append(e)
    return out


def near_moves(events: list[dict]) -> None:
    """Give each report and update the moves of the scheduled time within REPORT_NEAR_H of it (`near`: the moves'
    times). Side by side only: a log never says a report is why a launch moved."""
    moves = [e for e in events if e["kind"] == "net" and abs(e.get("shift_h") or 0) >= SLIP_H]
    for e in events:
        if e["kind"] in ("report", "update"):
            near = [m["at"] for m in moves if abs(_hours(m["at"], e["at"]) or 1e9) <= REPORT_NEAR_H]
            if near:
                e["near"] = near


def summarize(events: list[dict], net: str | None, flown: dict | None) -> tuple[dict, list[str]]:
    """Counts and lead times, and what a person should review. Lead times run to the launch time when it has flown,
    else to the scheduled time as it stands."""
    ref = (flown or {}).get("net") or net
    listed = [e for e in events if e["kind"] == "listed" and e.get("source") != "closure"]
    notices = [e for e in events if e["kind"] == "notice"]
    moves = [e for e in events if e["kind"] == "net" and abs(e.get("shift_h") or 0) >= SLIP_H]
    first_listed = min((e["at"] for e in listed), default=None)
    first_notice = min((e["at"] for e in notices), default=None)
    first_tied = min((e["tied"] for e in notices if e.get("tied")), default=None)
    s = {"first_listed": first_listed, "first_notice": first_notice, "first_tied": first_tied,
         "lead_listed_h": _hours(first_listed, ref), "lead_notice_h": _hours(first_notice, ref),
         "lead_tied_h": _hours(first_tied, ref),
         "net_moves": len(moves), "slips": sum(1 for e in moves if e["shift_h"] > 0),
         "advances": sum(1 for e in moves if e["shift_h"] < 0),
         "net_shift_h": round(sum(e["shift_h"] for e in moves), 1) if moves else 0,
         "status_changes": sum(1 for e in events if e["kind"] == "status"),
         "notices": len(notices), "reports": sum(1 for e in events if e["kind"] == "report")}
    review = []
    if flown:
        t = flown.get("net")
        if not first_listed or (t and first_listed > t):
            review.append("flew with no listing read beforehand")
        if not notices:
            review.append("flew with no closure notice tied to it")
        elif t and first_tied and first_tied > t:
            review.append("its notices were tied to it only after it flew")
        if flown.get("status") in FAILED:
            review.append(f"Launch Library 2 status: {flown.get('status_name') or flown['status']}")
    if s["slips"]:
        review.append(f"slipped {s['slips']} time{'s' if s['slips'] != 1 else ''}, {s['net_shift_h']:+g} h in all")
    if any(e["kind"] == "delisted" for e in events):
        review.append("a source stopped listing it before its scheduled time")
    return s, review


def _shape(e: dict) -> list[tuple[float, float]]:
    return [(a["distance_nm"], a["azimuth"]) for a in e.get("areas") or []
            if a.get("distance_nm") is not None and a.get("azimuth") is not None]


def _moved(a: list, b: list) -> bool:
    """Whether two notices' areas differ: a different count, or an area with no match in the other within SHAPE_NM
    and SHAPE_DEG."""
    def near(x, y):
        return abs(x[0] - y[0]) <= SHAPE_NM and abs((x[1] - y[1] + 180) % 360 - 180) <= SHAPE_DEG
    return len(a) != len(b) or any(not any(near(x, y) for y in b) for x in a) or any(not any(near(y, x) for x in a) for y in b)


def watch(events: list[dict], net: str | None, precision: str | None, flown: dict | None) -> list[dict]:
    """The pre-launch watch (see the module's docstring): flags from the events in the WATCH_DAYS before the launch
    time, oldest first."""
    ref = _dt((flown or {}).get("net") or net)
    if not ref:
        return []
    lo = ref - timedelta(days=WATCH_DAYS)
    def inside(e):
        t = _dt(e.get("at"))
        return t is not None and lo <= t <= ref
    notices = [e for e in events if e["kind"] == "notice"]
    by_num = {notice_number(e["number"]).split(" ")[0]: e for e in notices}
    out = []
    for e in events:
        if not inside(e):
            continue
        if e["kind"] == "notice" and e.get("replaces"):
            old = by_num.get(str(e["replaces"]).split(" ")[0])
            out.append({"flag": "notice-replaced", "at": e["at"], "number": e["number"], "replaces": e["replaces"],
                        "areas_changed": _moved(_shape(e), _shape(old)) if old else None})
        elif e["kind"] == "notice-cancelled":
            out.append({"flag": "notice-cancelled", "at": e["at"], "number": e.get("number"), "by": e.get("by")})
        elif e["kind"] == "notice-expired":
            out.append({"flag": "notice-expired", "at": e["at"], "number": e.get("number"), "end": e.get("end")})
    gone = {notice_number(e.get("number")).split(" ")[0] for e in events
            if e["kind"] == "notice-cancelled" and (_dt(e.get("at")) or ref) <= ref}
    spans = [(_dt(e["span"][0]), _dt(e["span"][1])) for e in notices
             if e.get("span") and (_dt(e.get("tied") or e.get("at")) or ref) <= ref
             and notice_number(e["number"]).split(" ")[0] not in gone]
    spans = sorted((a, b) for a, b in spans if a and b)
    if spans:
        day = ref.date()
        on_day = any(a.date() <= day <= b.date() for a, b in spans)
        held = on_day if precision in DAY_PRECISION else any(
            a - timedelta(hours=BEFORE_H) <= ref <= b for a, b in spans)
        if not held:
            moves = [e["at"] for e in events if e["kind"] == "net" and _dt(e.get("at")) and _dt(e["at"]) <= ref]
            out.append({"flag": "net-outside" if on_day else "day-disagrees", "at": max(moves, default=_iso(ref)),
                        "net": _iso(ref), "spans": [[_iso(a), _iso(b)] for a, b in spans[:5]]})
    return sorted(out, key=lambda x: (x["at"] or "", x["flag"]))


def build(store: dict | None, ll2_ledger: dict | None, ledger: dict | None, nms_doc: dict | None,
          reports_doc: dict | None, areas: list[dict] | None, now: str, extra: list[dict] | None = None,
          tags: dict | None = None) -> dict:
    """`tags`: GCAT launch tag -> LL2 id (`gcat_ll2()`), for reports whose launch hint has the tag and no LL2 id."""
    store, ll2_ledger, ledger = store or {}, ll2_ledger or {}, ledger or {}
    handed, rejected = extra_events(extra)
    nms_by: dict = {}
    for n in (nms_doc or {}).get("notices") or []:
        if n.get("number"):
            nms_by.setdefault(n["number"], n)
            nms_by[f"{n['number']} {n.get('fir') or ''}".strip()] = n
    live_issued = {}
    for a in areas or []:
        issued = [b.get("issued") for b in a.get("broadcasts") or [] if b.get("issued")]
        if issued and (a.get("key") or a.get("id")):
            live_issued[notice_number(a.get("key") or a.get("id"))] = min(issued)
    closures: dict = {}
    for c in ledger.get("closures") or []:
        closures.setdefault(c.get("ll2"), []).append(c)
    reports: dict = {}
    unplaced = []
    for r in (reports_doc or {}).get("reports") or []:
        hint = r.get("launch_hint") or {}
        ids = hint.get("ll2") or [i for i in [(tags or {}).get(hint.get("gcat"))] if i]
        for i in ids:
            reports.setdefault(i, []).append(r)
        if not ids and (r.get("check") or {}).get("state") == UNCONFIRMED:
            unplaced.append(r)
    after: dict = {}
    for c in ll2_ledger.get("changes") or []:
        after.setdefault(c.get("id"), []).append(c)
    ll2_by = {x["id"]: x for x in ll2_ledger.get("launches") or [] if x.get("id")}
    flown_by = {i: x for i, x in ll2_by.items() if x.get("status") in FLOWN}
    records = store.get("records") or []
    since = min((r["first_seen"] for r in records if r.get("first_seen")), default=None)
    out, done = [], set()

    def entry(key, rec, ll2_id):
        flown = flown_by.get(ll2_id)
        events = listing_events(rec) if rec else []
        events += change_events((rec or {}).get("changes"))
        events += change_events(after.get(ll2_id), "ll2")
        events += after_flight(rec, ll2_by.get(ll2_id), after.get(ll2_id))
        events += notice_events(closures.get(ll2_id) or [], nms_by, live_issued)
        events += report_events(reports.get(ll2_id) or [])
        events += new_notices(events, handed.pop(("launch", key), []) + (handed.pop(("ll2", ll2_id), []) if ll2_id else []))
        if flown:
            events.append({"at": _norm(flown["net"]), "kind": "flown", "status": flown.get("status"),
                           "status_name": flown.get("status_name")})
        events = sorted(_merge_same(events), key=lambda e: (e.get("at") or "", e["kind"]))
        near_moves(events)
        src = flown or rec or ll2_by.get(ll2_id) or {"name": next((e["name"] for e in events if e.get("name")), None)}
        base = flown or ll2_by.get(ll2_id) or {}
        net = (rec or {}).get("net") or base.get("net")
        summary, review = summarize(events, net, flown)
        prec = (rec or base).get("net_precision")
        return {"id": key, **({"ll2": ll2_id} if ll2_id else {}), "name": src.get("name"), "net": net,
                "net_precision": (rec or base).get("net_precision"),
                "status": (flown or rec or base).get("status"), "location": src.get("location"),
                "flown": bool(flown), "summary": summary, "review": review,
                "watch": watch(events, net, prec, flown), "events": events}

    for rec in records:
        ll2_id = (rec.get("refs") or {}).get("ll2")
        if ll2_id:
            done.add(ll2_id)
        out.append(entry(rec["id"], rec, ll2_id))
    for i, x in sorted(flown_by.items(), key=lambda kv: kv[1].get("net") or ""):
        if i not in done and since and (x.get("net") or "") >= since:
            out.append(entry(f"ll2:{i}", None, i))
            done.add(i)
    # Handed-in events for launches with no entry yet (a backfill before the stores began, or a closure record gone).
    for kind, i in sorted(k for k in handed if handed.get(k)):
        if kind == "ll2" and i not in done:
            out.append(entry(f"ll2:{i}", None, i))
        elif kind == "launch":
            out.append(entry(i, None, None))
    out.sort(key=lambda e: (e.get("net") or "", e["id"]))
    return {"program": "launch", "dataset": DATASET, "schema": SCHEMA, "about": ABOUT, "generated_at": now,
            "since": since, "rejected": rejected, **_counts(out),
            "unplaced": sorted(report_events(unplaced), key=lambda e: (e["at"], e["title"] or "")), "launches": out}


def _counts(entries: list[dict]) -> dict:
    flags: dict = {}
    for e in entries:
        for r in e["review"]:
            k = r.split(" time")[0] if r.startswith("slipped") else r.split(":")[0]
            k = "slipped" if k.startswith("slipped") else k
            flags[k] = flags.get(k, 0) + 1
    return {"n": len(entries), "flown": sum(1 for e in entries if e["flown"]), "review_counts": flags}


def split(doc: dict) -> tuple[dict, dict]:
    """(recent, older): the log in two files. `recent` (PATH) holds every launch not yet flown and every launch flown
    since the stores began (`since`), which the Live cards and most History records read; `older` (OLDER_PATH) holds
    launches flown before that, known only from handed-in backfills, which a History record reads on demand. Each
    names the other."""
    since = doc.get("since") or ""
    old = [e for e in doc["launches"] if e["flown"] and since and (e.get("net") or "") < since]
    ids = {e["id"] for e in old}
    new = [e for e in doc["launches"] if e["id"] not in ids]
    head = {k: v for k, v in doc.items() if k not in ("launches", "n", "flown", "review_counts")}
    return ({**head, **_counts(new), "older": OLDER_PATH, "launches": new},
            {**{k: v for k, v in head.items() if k != "unplaced"}, **_counts(old), "part": "older", "recent": PATH, "launches": old})
