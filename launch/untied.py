"""Why a launch that flew had no notice tied to it: a review made after liftoff, with a named cause.

A launch whose notice-tie reading gave nothing (predictions.py `notice_tie` not made), or that no schedule listed before
it flew, is reviewed at each build from REVIEW_AFTER_H hours after liftoff until REVIEW_DAYS days after it, and the
review is kept in the prediction record (`reviews`). Nothing here changes a reading or a hit rule: the review sits
beside the frozen reading and names what was missed, if anything. It looks, in order:

  (a) a notice Launch kept (the run's areas, and every NMS notice in data/nms-closures.json) whose window held the
      liftoff and whose area fits the flight in place. Place is judged by what flew: an area within live.NEAR_PAD_NM
      of the pad, or on the launch azimuth of the flown inclination (AZ_TOL either way, within live.PLACE_NM), or under
      its ground track (live.track_fit). With no flown inclination yet, live.place_test with every inclination flown
      from the site LOOSE_N times (the live rule asks live.MIN_FLOWN). Then the rule that kept it from being tied, the first that holds (TIE_RULES): Launch first
      read the notice after liftoff; its text says it is not a launch (nms.off_live); the listed time lay outside its
      windows; the window is longer than live.LONG_WINDOW_MAX_H; the place rule (live.place_test, as live.match runs it)
      did not take the area; none of these. For a launch that flew before the prediction record began
      (`before_record`), none of these is "tie-rules-changed": the rules of today take the notice, so the ones in
      force when it flew did not, and the gap is already closed.
  (b) a notice the NMS lane left out (data/nms-dropped.json, nms.dropped: private, a day after it ends no longer in
      the file) whose window held the liftoff and whose area, read from its text, fits in place as in (a): the filter
      dropped it, and its reason (nms.drop_reason) is named.
  (c) none of these: no notice found in what Launch reads. The review cannot tell a notice published where Launch does
      not read (a source gap) from none published at all; its inputs say how many notices were read near the liftoff,
      and name where a notice would have been published (`carriers`): the FIRs and NGA warning areas that carried the
      notices tied to earlier launches from the same pad (within live.NEAR_PAD_NM), on the flown inclination (within
      CARRIER_INC_TOL) when it is known and CARRIER_MIN such launches exist, else on any. For each FIR it counts the
      notices from that FIR Launch read in force within CARRIER_DAY_H of liftoff: some read and none fitting points to
      no notice published; none read points to a source gap. NGA areas and FAA TFRs are not counted (`read_near` null),
      since the run keeps only the warnings in force now. The record's countries under the expected path (`over`)
      are named beside them. FIR boundaries are not used: ICAO's are not free to reuse.

A window over LONGEST_H hours is no fit: a notice standing for weeks lies on some orbit's line by chance. A review
made by an earlier VERSION of these rules is made again at the next build, whenever the launch flew; one made by the
same version is replaced only by one that finds as much (`keep`).

A launch with no reading in the record takes cause "never-listed" whatever is found: with no listing there was nothing
to tie a notice to. Its review still names any notice that fits, and says when the sources Launch reads first carried
the launch (`heard`): each schedule's first listing (the upcoming store, launch/schedule.py) and the first public report
naming it (the report log, launch/reports.py), each with its lead before liftoff. When a schedule listed it before
liftoff, the cause is "listed-not-read" instead: the listing was there, but no run froze a reading between the listing
and liftoff.

Standard library only; no request.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from . import history, live, nms, notam

VERSION = 5          # of the review's rules: raise it when they change, and every review is made again
REVIEW_AFTER_H = 1   # the flown time and the last notices have come in
REVIEW_DAYS = 3      # reviewed at each build until then; after it the review stands
AZ_TOL = 10.0        # degrees between an area's bearing and the flown orbit's launch azimuth
MAX_LIST = 5         # notices named in a review's inputs
LOOSE_N = 2          # with no flown inclination, an orbit flown this often from the site places an area
LONGEST_H = 7 * 24   # a window longer than this (a standing danger area) is no fit for one launch
CARRIER_INC_TOL = 5.0  # degrees: an earlier launch on this inclination counts as the same orbit
CARRIER_MIN = 3      # earlier launches on the same orbit needed before carriers are read from them alone
CARRIER_DAY_H = 12   # hours either side of liftoff in which a FIR's notices read are counted

# cause id: (label, the rule in one sentence, whether two current reviews with it open a fault)
CAUSES = {
    "tie-read-late": ("Notice read after liftoff", "A notice that fits the flight in place and time was first read "
                      "by Launch after liftoff.", True),
    "tie-off-live": ("Notice read as not a launch", "A notice that fits the flight in place and time was set aside "
                     "because its text reads as something other than a launch (nms.off_live).", True),
    "tie-listing-moved": ("Listed time outside the notice", "A notice that fits the flight in place and time was kept, "
                          "but the time the schedule listed at the last reading lay outside its windows.", True),
    "tie-window-long": ("Notice window too long", "A notice that fits the flight in place and time was kept, but its "
                        f"window runs longer than {live.LONG_WINDOW_MAX_H} h, the longest the tie rule takes.", True),
    "tie-place-rule": ("Place rule did not take it", "A notice that fits the flight in place and time was kept, but "
                       "the place rule (the pad's charted bands and the orbits flown from it) did not take its area.",
                       True),
    "tie-other": ("Kept notice, rule not found", "A notice that fits the flight in place and time was kept, and none "
                  "of the tie rules above explains why it was not tied.", True),
    "tie-rules-changed": ("Tie rules changed since", "A notice that fits the flight in place and time was kept, and "
                          "today's tie rules take it; the launch flew before the prediction record began, under "
                          "earlier rules that did not.", False),
    "filter-dropped": ("Notice dropped by the filter", "A notice that fits the flight in place and time was read but "
                       "left out by the NMS lane's filter (nms.keep), for the reason named.", True),
    "no-notice-found": ("No notice found", "No notice in what Launch reads fits the flight in place and time: either "
                        "one was published where Launch does not read, or none was.", False),
    "listed-not-read": ("Listed, no reading frozen", "A schedule Launch reads listed the launch before it flew, "
                        "but no run froze a reading of it between that listing and liftoff, so no notice could be "
                        "tied.", True),
    "never-listed": ("Never listed beforehand", "No schedule Launch reads listed the launch before it flew, so no "
                     "notice could be tied to it.", False),
}
TIE_RULES = ("tie-read-late", "tie-off-live", "tie-listing-moved", "tie-window-long", "tie-place-rule", "tie-other")
# "tie-rules-changed" is not one of them: it is what "tie-other" means for a launch that flew before the record began.
RANK = {c: i for i, c in enumerate(CAUSES)}   # a later review replaces a stored one only if it finds as much


def _dt(s) -> datetime | None:
    if not isinstance(s, str) or len(s) < 16:
        return None
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _wins(area: dict) -> list[tuple[datetime, datetime]]:
    out = []
    for w in area.get("windows") or []:
        s, e = _dt(w.get("start")), _dt(w.get("end"))
        if s and e:
            out.append((s, e))
    return out


def held(t: datetime, wins: list[tuple[datetime, datetime]]) -> tuple[datetime, datetime] | None:
    """The window that holds `t`, live.BEFORE_H early counting, as live.time_match reads one."""
    for s, e in sorted(wins):
        if s - timedelta(hours=live.BEFORE_H) <= t <= e:
            return s, e
    return None


def fits_place(pad: list, t: datetime, inc: float | None, ring: list, wins: list, corridor: dict | None,
               site_incs: list[float]) -> tuple[bool, str, float, float]:
    """(fits, why, bearing, distance NM) of an area for a launch from `pad` ([lon, lat]) at `t` on inclination `inc`."""
    lat, lon = pad[1], pad[0]
    la, lo = notam.centroid(ring)
    az, dist = history.bearing(lat, lon, la, lo), notam.haversine_nm(lat, lon, la, lo)
    if dist <= live.NEAR_PAD_NM:
        return True, f"within {live.NEAR_PAD_NM} NM of the pad", az, dist
    if inc is None:
        ok, why = live.place_test(corridor, site_incs, lat, az, dist)
        return ok, why + " (no flown inclination yet)", az, dist
    if dist <= live.PLACE_NM:
        off = min(live._az_off(az, x) for x in live.launch_azimuths(lat, inc))
        if off <= AZ_TOL:
            return True, f"{off:.1f} deg off the launch azimuth of the flown {inc:g}-deg orbit", az, dist
    fit = live.track_fit(lat, lon, t, [(inc, True), (inc, False)], ring, wins)
    if fit:
        return True, f"under the flown {inc:g}-deg orbit's ground track {fit['t_min']} min after liftoff", az, dist
    return False, "off the flown orbit's azimuth and ground track", az, dist


def tie_rule(c: dict, t: datetime, net: datetime | None, precision: str | None, corridor: dict | None,
             strict_incs: list[float], pad: list) -> tuple[str, dict]:
    """The rule (TIE_RULES) that kept the kept notice `c` from being tied, and what it compared; "never-listed" for
    a notice that passes them all when there was no listing (`net` None)."""
    if c.get("first_seen") and _dt(c["first_seen"]) and _dt(c["first_seen"]) > t:
        return "tie-read-late", {"first_read": c["first_seen"]}
    if c.get("off_live"):
        return "tie-off-live", {"read_as": c["off_live"]}
    wins = c["_wins"]
    if net is not None:
        day = precision in live.DAY_PRECISION
        hit = live.day_match(net, wins) if day else live.time_match(net, wins, live.LONG_WINDOW_MAX_H)
        if not hit:
            if held(net, wins):
                hit = held(net, wins)
            else:
                return "tie-listing-moved", {"listed": _iso(net), "precision": precision}
    else:
        hit = c["_held"]
    hours = (hit[1] - hit[0]).total_seconds() / 3600
    if hours > live.LONG_WINDOW_MAX_H:
        return "tie-window-long", {"window_h": round(hours, 1), "longest_h": live.LONG_WINDOW_MAX_H}
    ok, why = live.place_test(corridor, strict_incs, pad[1], c["azimuth"], c["distance_nm"])
    if ok and hours > live.WINDOW_MAX_H and (live.NO_HISTORY in why or c["distance_nm"] > live.PLACE_NM):
        ok, why = False, f"a {hours:g} h window counts only with a place the pad's history gives: {why}"
    if not ok:
        return "tie-place-rule", {"place_rule": why, "window_h": round(hours, 1)}
    # With no listing, a notice that passes every rule would have been tied had the launch been listed.
    return ("tie-other" if net is not None else "never-listed"), {"place_rule": why, "window_h": round(hours, 1)}


_NGA = re.compile(r"^(navarea[- ][ivx]+|hydropac|hydrolant|hydroarc)\b", re.I)


def carrier(nid: str | None, kind: str | None = None, fir: str | None = None) -> str | None:
    """Who published a notice: its FIR (ICAO code), an NGA warning area ("NAVAREA XII", "HYDROPAC"), "FAA TFR", or
    "FAA (US domestic)" for an NMS notice that names no FIR. None when the id says neither."""
    if fir:
        return fir.upper()
    if kind == "faa-tfr":
        return "FAA TFR"
    s = (nid or "").strip()
    m = _NGA.match(s)
    if m:
        return m.group(1).replace("-", " ").upper()
    parts = s.split()
    if not parts:
        return None
    if len(parts) >= 2 and re.fullmatch(r"[A-Z]{4}", parts[1]):
        return parts[1]
    if re.fullmatch(r"\d/\d{3,4}", parts[0]):
        return "FAA TFR"
    if re.fullmatch(r"[A-Z]\d{3,4}/\d\d", parts[0]):
        return "FAA (US domestic)"
    return None


def carriers_of(rec: dict) -> set[str]:
    """Who published the notices tied to one History record (catalog.py's joins and the live closures)."""
    out = {carrier(a.get("id"), fir=a.get("fir")) for a in rec.get("joey_notices") or []}
    out |= {carrier(None, fir=a.get("fir")) for a in rec.get("nfc_notices") or []}
    out |= {carrier(a.get("id"), kind=a.get("kind")) for a in rec.get("archive_notices") or []}
    out |= {carrier(a.get("area")) for a in rec.get("closures") or []}
    out.discard(None)
    return out


def _is_fir(c: str) -> bool:
    return bool(re.fullmatch(r"[A-Z]{4}", c)) or c == "FAA (US domestic)"


def carriers(records: list[dict], pad: list, t: datetime, inc: float | None, areas: list[dict]) -> dict:
    """Where a notice for a launch from `pad` at `t` would have been published (see (c) above): the carriers of the
    notices tied to earlier launches from the pad, most launches first, with what Launch read from each FIR."""
    near = []
    for r in records or []:
        rt = _dt(r.get("time"))
        if (r.get("status") != "launched" or not rt or rt >= t or not r.get("pad")
                or notam.haversine_nm(pad[1], pad[0], r["pad"][1], r["pad"][0]) > live.NEAR_PAD_NM):
            continue
        got = carriers_of(r)
        if got:
            near.append((r.get("inc"), got))
    same = [g for i, g in near if inc is not None and i is not None and abs(i - inc) <= CARRIER_INC_TOL]
    use = same if len(same) >= CARRIER_MIN else [g for _, g in near]
    n: dict[str, int] = {}
    for g in use:
        for c in g:
            n[c] = n.get(c, 0) + 1
    lo, hi = t - timedelta(hours=CARRIER_DAY_H), t + timedelta(hours=CARRIER_DAY_H)
    read: dict[str, set] = {}
    for a in areas:
        if a.get("source") != "faa-nms":
            continue
        c = carrier(a.get("key") or a.get("id"))
        if c and any(s <= hi and e >= lo for s, e in _wins(a)):
            read.setdefault(c, set()).add((a.get("key") or a.get("id") or "").split(" area ")[0])
    top = sorted(n.items(), key=lambda x: (-x[1], x[0]))[:MAX_LIST]
    return {"launches": len(use), "same_orbit": use is same and bool(same),
            "carriers": [{"carrier": c, "launches": k, "read_near": len(read.get(c, ())) if _is_fir(c) else None}
                         for c, k in top]}


def _lead(at, t: datetime) -> float | None:
    a = _dt(at)
    return round((t - a).total_seconds() / 3600, 1) if a else None


def heard(store: dict | None, reports_doc: dict | None, ll2_id: str | None, liftoff: str | None) -> dict | None:
    """When the sources Launch reads first carried a launch, each with `lead_h`, hours before liftoff (negative:
    after): `listings`, each schedule's first listing (the upcoming store's `by_source` `first_seen`), earliest first;
    `first_listed`, the earliest of them; `closure_row`, when Launch's own closure-with-no-listing row was joined to it
    (never a listing); `first_report` and `reports_before`, the earliest public report naming the launch (the report
    log's `launch_hint.ll2`) and how many came before liftoff. None with no launch id, no time or nothing found."""
    t = _dt(liftoff)
    if not ll2_id or not t:
        return None
    out: dict = {}
    rec = next((r for r in (store or {}).get("records") or [] if (r.get("refs") or {}).get("ll2") == ll2_id), None)
    lst = []
    for src, b in ((rec or {}).get("by_source") or {}).items():
        if not b.get("first_seen"):
            continue
        row = {"source": src, "at": _iso(_dt(b["first_seen"])), "lead_h": _lead(b["first_seen"], t)}
        if src == "closure":
            out["closure_row"] = {k: v for k, v in row.items() if k != "source"}
        else:
            lst.append(row)
    lst.sort(key=lambda r: r["at"])
    if lst:
        out["listings"], out["first_listed"] = lst, lst[0]
    reps = sorted(((_dt(r.get("published_utc")) or _dt(r.get("first_seen_utc")), r)
                   for r in (reports_doc or {}).get("reports") or []
                   if ll2_id in ((r.get("launch_hint") or {}).get("ll2") or [])), key=lambda x: x[0] or t)
    reps = [(a, r) for a, r in reps if a]
    if reps:
        a, r = reps[0]
        out["first_report"] = {k: v for k, v in {"publisher": r.get("publisher"), "grade": r.get("grade"),
                                                 "at": _iso(a), "lead_h": _lead(_iso(a), t)}.items() if v is not None}
        out["reports_before"] = sum(1 for a, _ in reps if a < t)
    return out or None


def _brief(c: dict) -> dict:
    return {k: v for k, v in {"notice": c["id"], "source": c.get("source"), "window": c.get("window"),
                              "azimuth": round(c["azimuth"], 1), "distance_nm": round(c["distance_nm"]),
                              "place": c["place"], "rule": c.get("rule"), **(c.get("rule_inputs") or {}),
                              "reason": c.get("reason")}.items() if v is not None}


def review(launch: dict, areas: list[dict], dropped: list[dict] | None, corridors: list[dict],
           flown_sites: list[dict], now: str, method: str | None = None,
           records: list[dict] | None = None) -> dict | None:
    """The review of one launch, or None with no pad or time. `launch`: {id, time (flown), pad [lon, lat], inc (flown,
    or None), net and net_precision (the last listing read before liftoff; None if never listed)}. `areas`: kept
    notices as live.match reads them, each with `first_seen` where known. `dropped`: nms.dropped's notices, or None
    when the file was not there to read. `flown_sites`: {lat, lon, inc} of past launches (as live.match's `flown`).
    `records`: History's records, read for `carriers` when nothing fits; `launch` may carry its record's `over`."""
    t, pad = _dt(launch.get("time")), launch.get("pad")
    if not t or not pad:
        return None
    lat, lon = pad[1], pad[0]
    inc = launch.get("inc")
    net = _dt(launch.get("net")) if launch.get("net") else None
    corridor = live.corridor_of(corridors, lat, lon)
    loose = live.flown_inclinations(flown_sites, lat, lon, min_n=LOOSE_N)
    strict = live.flown_inclinations(flown_sites, lat, lon)
    kept, near, seen = [], 0, set()
    for a in areas:
        aid = a.get("key") or a.get("id")
        wins = _wins(a)
        hit = held(t, wins)
        if not hit or hit[1] - hit[0] > timedelta(hours=LONGEST_H) or not a.get("ring") or aid in seen:
            continue
        seen.add(aid)
        ok, why, az, dist = fits_place(pad, t, inc, a["ring"], wins, corridor, loose)
        if dist <= live.PLACE_NM:
            near += 1
        if ok:
            kept.append({"id": aid, "source": a.get("source"), "window": [_iso(hit[0]), _iso(hit[1])],
                         "azimuth": az, "distance_nm": dist, "place": why, "first_seen": a.get("first_seen"),
                         "off_live": a.get("off_live"), "_wins": wins, "_held": hit})
    for c in kept:
        c["rule"], c["rule_inputs"] = tie_rule(c, t, net, launch.get("net_precision"), corridor, strict, pad)
    kept.sort(key=lambda c: (c["distance_nm"], RANK[c["rule"]]))
    out_drop = []
    for d in dropped or []:
        s, e = _dt(d.get("start")), _dt(d.get("end"))
        if not s or not e or e - s > timedelta(hours=LONGEST_H) or not held(t, [(s, e)]):
            continue
        rings = [x["ring"] for x in notam.shapes_from_text(d.get("text") or "")[0]
                 if x.get("kind") in ("polygon", "circle") and x.get("ring")]
        for ring in rings:
            ok, why, az, dist = fits_place(pad, t, inc, ring, [(s, e)], corridor, loose)
            if ok:
                out_drop.append({"id": f"{d.get('number')} {d.get('fir') or ''}".strip(), "source": "faa-nms",
                                 "window": [_iso(s), _iso(e)], "azimuth": az, "distance_nm": dist, "place": why,
                                 "reason": d.get("reason")})
                break
    out_drop.sort(key=lambda c: c["distance_nm"])
    checked = {"notices_in_time_within_nm": near, "within_nm": live.PLACE_NM, "dropped_read": dropped is not None,
               "flown_inclination": inc, **({"time_coarse": True} if launch.get("coarse") else {}),
               **({"before_record": True} if launch.get("before_record") else {})}
    hd = launch.get("heard") if net is None else None
    if net is None:
        cause = "listed-not-read" if ((hd or {}).get("first_listed") or {}).get("lead_h", 0) > 0 else "never-listed"
    elif kept:
        cause = kept[0]["rule"]
        if cause == "tie-other" and launch.get("before_record"):
            cause = "tie-rules-changed"
    elif out_drop:
        cause = "filter-dropped"
    else:
        cause = "no-notice-found"
    inputs = {**checked, **({"kept": [_brief(c) for c in kept[:MAX_LIST]]} if kept else {}),
              **({"dropped": [_brief(c) for c in out_drop[:MAX_LIST]]} if out_drop else {}),
              **({"heard": hd} if hd else {})}
    if not kept and not out_drop and records is not None:
        inputs["carriers"] = carriers(records, pad, t, inc, areas)
        over = sorted({o["cc"] for path in launch.get("over") or [] for o in path if o.get("cc")})
        if over:
            inputs["over"] = over
    return {"id": launch["id"], "label": launch.get("label"), "liftoff": _iso(t), "reviewed_at": now,
            "version": VERSION, "method": method, "cause": cause, "inputs": inputs}


def due(liftoff: str | None, now: str, old: dict | None) -> bool:
    """Whether a launch is reviewed at this build: from REVIEW_AFTER_H hours after liftoff to REVIEW_DAYS days after,
    and at any time when it has no review or one made by an earlier VERSION."""
    t, n = _dt(liftoff), _dt(now)
    if not t or not n or n < t + timedelta(hours=REVIEW_AFTER_H):
        return False
    return n <= t + timedelta(days=REVIEW_DAYS) or old is None or old.get("version") != VERSION


def keep(old: dict | None, new: dict | None) -> dict | None:
    """The review to keep: the new one unless the stored one, made by the same VERSION, found more (a notice
    the new one no longer reads, such as a dropped notice that has left nms-dropped.json)."""
    if not new:
        return old
    if old and old.get("version") == new.get("version") and RANK[old["cause"]] < RANK[new["cause"]]:
        return {**old, "checked_again": new["reviewed_at"]}
    return new


def merge(*copies: dict | None) -> dict[str, dict]:
    """Every review in every copy of the record, the latest made standing."""
    by: dict[str, dict] = {}
    for doc in copies:
        for r in (doc or {}).get("reviews") or []:
            o = by.get(r["id"])
            if o is None or (r.get("reviewed_at") or "") > (o.get("reviewed_at") or ""):
                by[r["id"]] = r
    return by


def ledger_areas(doc: dict | None, t0: datetime, t1: datetime) -> list[dict]:
    """The NMS ledger's notices (data/nms-closures.json) in force between `t0` and `t1`, as areas (nms.areas), each
    with the `first_seen` of the version it came from."""
    out = []
    for n in (doc or {}).get("notices") or []:
        s, e = _dt(n.get("start")), _dt(n.get("end"))
        if not s or not e or e < t0 or s > t1:
            continue
        for a in nms.areas({"notices": [n]}):
            out.append({**a, "first_seen": n.get("first_seen")})
    return out


def table() -> list[dict]:
    """The fixed list, for data/scores.json `causes`."""
    return [{"id": c, "label": lab, "rule": rule, "fault": fault, "keys": ["notice_tie"]}
            for c, (lab, rule, fault) in CAUSES.items()]
