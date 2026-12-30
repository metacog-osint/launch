"""The prediction record and its scores: what Launch said of each listed launch before it flew, against what flew.

Capture (`capture`): each build reads, for every scheduled launch, the numbers the run shows for it, one reading a key
(KEYS): expected liftoff, notice tie, inclination, node, path, vehicle, payload series, stage roles. A reading is
`made` or not; a run with no number for a key records that and why (nocall.py: `state`, `why`), never a guess.

Freeze (`update`): the record (data/predictions.json) keeps each launch's last reading before liftoff. A run at or
after the listed time records nothing, and once a launch is seen to have flown its readings are frozen: no later run
changes them, and nothing is filled in from after liftoff. `predicted_at` is the last run that gave the reading,
`since` the first run that gave the same one, `prev` the different reading before it. When a listing's time was
coarse and the last run turns out to be after liftoff, the reading falls back to `since`, then to `prev`, then to not
made. `recovered` marks a reading taken later from a stored copy of an earlier run (history/predictions-recovered.json;
each copy was written before the liftoff it is used for).

Closures with no listed launch (`capture_closures`, launch-1.19): each row of the snapshot's `unlisted` list
(unlisted.py) is read the same way for the vehicle (repeats.call_vehicle): the call, or why none is made. A row with
precedent (unlistedpath.py, launch-1.56) also freezes its estimate's inclination (median and range), azimuth and payload
series call, scored apart from the listed launches' (`closure_estimates`, launch-1.65). Far areas joined downrange are listed apart
(`downrange`) and give no window. An
entry keeps its id (`closure:<notice key>`) while any of its notices stays in a row. It holds the windows still ahead
at the reading and freezes when the first of them opens, as it stood at the last run before; a notice in a frozen
entry is not read again for a later window. An entry whose closure leaves the list first, because a launch was
listed or the notice was withdrawn, keeps its last reading and freezes at the same time.

Score (`score`): data/scores.json, rebuilt each build from the frozen record with no request. What flew comes, in the
order it arrives, from Launch Library 2 (time, vehicle, payload), GCAT through Orbit (inclination) and the first
catalogued element set (data/node-sets.json: node, and the inclination until GCAT gives one). Verdicts: hit, miss,
open (a call was made and what flew is not known yet) not made (its row says why in `state` and `why`) and,
for a heading, no heading (the orbit flown never reaches the latitude: counted apart). A frozen
closure is scored by the launch that flew inside one of its windows from within LISTED_NM of its site, whatever
its kind; that launch's own row then shows the closure's call. Two more verdicts are for closures alone and are in no count of calls: "no launch", where nothing
Launch reads flew by NO_LAUNCH_DAYS days after the last window closed (one listed later is scored then), and
"duplicate", where another closure read later is the launch's.

The call on such a closure (CLOSURE_CALLS, launch-1.83): each entry also freezes its site (recorded, not scored),
its expected liftoff and day (unlisted.py `expect`), and the chance that nothing flies (NO_LAUNCH_RATES, a base rate),
scored in each closure's `calls` and in `closure_calls`. Every reading with a probability carries its ICD 203 term
(`likelihood`), apart from its confidence; an inclination range carries the count it rests on (`launches`).

Causes (misscause.py, from 15 Dec 2026): each miss carries the cause whose rule holds first, with the inputs that decided
it, worked out at each build from the frozen reading and what flew; a cause seen on two current misses of one key is
listed in `repeats`. Neither changes a reading or a hit rule.

Reviews (untied.py, launch-1.24): a launch that flew with no notice tied to it, or that no schedule listed
beforehand, is reviewed after liftoff for what was missed; the review is kept in the record (`reviews`) and its cause
is put on the launch's notice-tie row in scores.json. It is not a reading and changes none.

Hit rules, fixed 14 Dec 2026 before the first score was computed:

    liftoff       the liftoff lies in the band given (window opening plus the middle half of past launches' times in
                  their windows), the band's ends taken outward to the whole minute. A band of the middle half should
                  hold about half of launches; a share far from that either way says the band is wrong.
    notice_tie    the liftoff lies inside a window of a notice tied to the launch. Tied: by time and place, grouped, or
                  by name. An area that only shares the hours (level "time") is not a call.
    inclination   the flown inclination lies in the range given (meant to hold 85% of launches).
    node_time     the flown orbit's node at liftoff lies in the band given or within NODE_TOL_MIN minutes of it, the
                  tolerance the plane row uses to count satellites in the plane. Error from the band's middle.
    path          the path's heading at its end is within PATH_DEG degrees of the heading over the ground that the flown
                  inclination gives there.
    payload_series   the series named flew (repeats.py, launch-1.18): the launch's own series, a heading such as
                  "Rideshare" being none. The row carries the probability given (`p`) and, once scored, its Brier
                  score, the square of p less 1 for a hit or less 0 for a miss.
    vehicle       the vehicle named flew. A call is made only for a closure with no listed launch (launch-1.19), with
                  its probability and Brier score as for the payload series. For a listed launch Launch shows the
                  listing's, so its verdict is "not made"; the row keeps what was listed and what flew.
    stage_roles   recorded, not scored: no source Launch reads says where a stage fell. Always open.

The estimate of a closure with no listed launch (ESTIMATES), rules fixed 23 Dec 2026 before any was compared:

    inclination   the flown inclination lies in the earlier launches' range or within EST_INC_DEG of it.
    azimuth       the bearing from the pad is within PATH_DEG of the heading over the ground that the flown inclination
                  gives at the flown pad.
    payload_series   as above.
    A suborbital launch in the window has no orbit: the first two are then "no orbit", in no count of calls.

Standard library only; no request.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from statistics import median

from . import catalog, history, misscause, nocall, notam, payloads, repeats, timing, untied
from . import nodetime as nt
from .repeats import term_for

SCHEMA = "launch-predictions/1"
SCORES_SCHEMA = "launch-scores/1"
PATH, SCORES_PATH = "data/predictions.json", "data/scores.json"
NODE_TOL_MIN = nt.NEIGHBOUR_MIN
PATH_DEG = 5.0
UNLISTED_H = 3   # a stored copy this near a liftoff that does not list the launch shows it was not listed
FINE = ("Second", "Minute", "Hour")   # a listed time this precise has passed once the clock is past it
TIED = ("time and place", "grouped")
NOT_KNOWN = "not known"
LISTED_NM = timing.LISTED_NM   # a launch this near a closure's site is that site's, as in unlisted.py
NO_LAUNCH_DAYS = 7   # time for Launch Library 2 and GCAT to list what flew

# key: label, unit of the error, the hit rule in one sentence, the share of launches the rule should hold (None where
# the method states none) and the method version that last changed the predictor.
KEYS = {
    "liftoff": ("Expected liftoff", "min", "Liftoff inside the band given: the window's opening plus the middle half of "
                "past launches' times in their windows, to the whole minute.", 0.5, "launch-1.5"),
    "notice_tie": ("Notice tied to the launch", "min", "Liftoff inside a window of a notice tied to the launch by time "
                   "and place, by group or by name.", None, "launch-1.76"),
    "inclination": ("Inclination", "deg", "Flown inclination inside the range given.", 0.85, "launch-1.12"),
    "node_time": ("Orbit plane (node)", "min", f"Flown orbit's node at liftoff inside the band given, or within "
                  f"{NODE_TOL_MIN:g} minutes of it.", None, "launch-1.20"),
    "path": ("Flight path", "deg", f"Path's heading at its end within {PATH_DEG:g} degrees of the heading the flown "
             "inclination gives there.", None, "launch-1.90"),
    "vehicle": ("Vehicle", None, "The vehicle named flew. The call is made for a closure with no listed launch, from "
                "closure areas earlier launches used, and for a listed launch from those areas or, where none was used "
                "before, from areas at the same distances from the pad as earlier launches'; it can differ from the "
                "listing's. Where no call is made Launch shows the listing's.", None, "launch-1.61"),
    "payload_series": ("Payload series", None, "The payload series named flew. The call is made from closure areas "
                       "earlier launches used, or areas overlapping them, or, where they give none, from public claims "
                       "posted before lift-off, or else from the vehicle and site's base rates.", None, "launch-1.87"),
    "stage_roles": ("Stage roles of the areas", None, "Not scored: no source Launch reads says where a stage fell.",
                    None, "launch-1.12"),
}
CHANGED = {k: v[4] for k, v in KEYS.items()}
EST_INC_DEG = 1.0   # two launches this near in inclination count as one orbit (live.py, launch-1.50)
# The chance that nothing flies in a closure with no listed launch (launch-1.83): of closure notices near a site whose
# windows had all ended, how many held no launch from that site (docs/validation/long-windows.md, run 25 Dec 2026 on the
# NMS ledger, 19 Oct to 24 Dec 2026, every site with 10 or more orbital launches since 2016). Short: every window 6 h or
# less; long: windows to 24 h whose areas fit the site in place. (no launch, notices, measured)
NO_LAUNCH_RATES = {"short": (135, 185, "2026-12-25"), "long": (13, 16, "2026-12-25")}
NO_LAUNCH_SINCE = "2026-10-19"   # the ledger's first day, for the words (closurecalls.py)
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WHY_NO_LAUNCH = ("it is a base rate over closure notices near launch sites, counted one notice at a time, and says "
                 "nothing of this closure's own areas")
# Calls on a closure with no listed launch besides the estimate (launch-1.83), as ESTIMATES. The site is recorded and
# not scored: a closure is scored by a launch from its own site, so the site cannot miss.
CLOSURE_CALLS = {
    "liftoff": ("Expected liftoff", "min", "Liftoff inside the band given: the first window's opening plus the middle half "
                "of the site's past launches' times in their windows, to the whole minute.", "launch-1.83"),
    "no_launch": ("No launch", None, "Scored on whether a launch flew from the site in one of the closure's windows: "
                  "Brier score of the chance given that none did; a hit when the likelier side came true.", "launch-1.83"),
}
DERIVED = ("likelihood", "launches")   # worked out from the rest of a reading: a change in them alone is no new reading
# The estimate frozen with a closure's vehicle call (launch-1.56), as KEYS without the share.
ESTIMATES = {
    "inclination": ("Inclination", "deg", f"Flown inclination inside the range of the earlier launches' or within "
                    f"{EST_INC_DEG:g} degree of it.", "launch-1.56"),
    "azimuth": ("Azimuth from the pad", "deg", f"Bearing within {PATH_DEG:g} degrees of the heading the flown inclination "
                "gives at the pad.", "launch-1.56"),
    "payload_series": ("Payload series", None, "The payload series named flew.", "launch-1.56"),
}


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


# ---------- capture ----------

def _tied(m: dict) -> bool:
    """By place, group or name; not a reentry area tied by name alone (`named_return`), whose window may be the return
    from an earlier day's attempt."""
    return m.get("level") in TIED or bool(m.get("named_by")) and not m.get("named_return")


def _out_yet(r: dict, ms: list[dict]) -> bool:
    """Whether a notice that may be the launch's is out: one tied to it, or one for its hours within nodetime.NOTICE_NM of
    its pad. Farther off, one that only shares the hours is another launch's, or none's. With no pad there is no telling,
    so True."""
    return not r.get("pad") or any(_tied(m) or (m.get("distance_nm") or 0) <= nt.NOTICE_NM for m in ms)


def _liftoff(ms: list[dict], areas: list[dict], plane: dict | None) -> dict:
    if plane:
        lo, hi = plane["liftoff_band"]
        return {"made": True, "value": plane["liftoff_median"], "lo": lo, "hi": hi, "area": plane.get("area"),
                "launches": (plane.get("timing") or {}).get("launches")}
    for m in sorted((m for m in ms if _tied(m)), key=lambda m: m.get("distance_nm") or 0):
        i = m.get("area_i")
        x = areas[i].get("expect") if isinstance(i, int) and 0 <= i < len(areas) else None
        t = _dt((m.get("window") or [None])[0])
        if x and t:
            at = [_iso(t + timedelta(minutes=x[k])) for k in ("median_min", "q1_min", "q3_min")]
            return {"made": True, "value": at[0], "lo": at[1], "hi": at[2], "area": m.get("area"),
                    "launches": x.get("launches")}
    if not any(_tied(m) for m in ms):
        return nocall.none(nocall.UNKNOWN, "no notice is tied to it")
    return nocall.none(nocall.UNKNOWN, "the site's past launches give no usual time in its notices' windows")


def _notice_tie(ms: list[dict], areas: list[dict] | None = None) -> dict:
    """`read_in_part`: the tied notices whose times this run read only in part (the area's `read_faults`,
    notam.schedule_faults), from 15 Dec 2026; a miss of the launch then names that cause (misscause.py)."""
    tied = [m for m in ms if _tied(m)]
    if not tied:
        if not ms:
            return nocall.none(nocall.UNKNOWN, "no closure matches its listed time")
        return {**nocall.none(nocall.UNKNOWN, "closures share its hours, but none fits it by place"),
                "time_only": len({m.get("area") for m in ms})}
    by = [f"named ({m['named_by']})" for m in tied if m.get("named_by")]
    level = next((x for x in TIED if any(m.get("level") == x for m in tied)), None) or by[0]
    wins = sorted({tuple(m["window"]) for m in tied if m.get("window")})
    part = sorted({m["area"] for m in tied if m.get("area") and _read_faults(areas, m)})
    return {"made": True, "value": level, "areas": sorted({m["area"] for m in tied if m.get("area")}),
            "windows": [list(w) for w in wins], **({"named": True} if by else {}),
            **({"read_in_part": part} if part else {})}


def _read_faults(areas: list[dict] | None, m: dict) -> bool:
    i = m.get("area_i")
    return isinstance(i, int) and 0 <= i < len(areas or []) and bool(areas[i].get("read_faults"))


def _path(r: dict) -> dict:
    p = r.get("path") or {}
    if r.get("orbit") == "Suborbital" or nocall.suborbital(r.get("kind")) and (p.get("az") is None or not p.get("nm")):
        return nocall.none(nocall.NO_USE, nocall.NO_ORBIT)
    if not r.get("pad"):
        return nocall.none(nocall.UNKNOWN, nocall.NO_PAD)
    if p.get("az") is None or not p.get("nm"):
        return nocall.none(nocall.UNKNOWN, r.get("path_why") or "neither its closure areas nor its orbit give a heading")
    return {"made": True, **end_heading(r["pad"], p), "az": p["az"], "nm": p["nm"], "basis": p.get("basis"),
            "far_nm": max((c["nm"] for c in (r.get("live") or {}).get("closures") or [] if c.get("role") == "path"),
                          default=None),
            "through_areas": any(c.get("role") == "path" for c in (r.get("live") or {}).get("closures") or []),
            **({"fallback": p["fallback"]} if p.get("fallback") else {})}


def end_heading(pad: list, p: dict) -> dict:
    """The drawn path's heading over the ground at its last turn, or at its far end when it is one great circle:
    {value, at [lon, lat]}."""
    if p.get("via"):
        return {"value": round(p["az"], 1), "at": p["via"][-1]}
    la, lo = notam.destination(pad[1], pad[0], p["az"], p["nm"])
    return {"value": round((history.bearing(la, lo, pad[1], pad[0]) + 180) % 360, 1), "at": [round(lo, 3), round(la, 3)]}


def _no_plane(r: dict, unread: dict | None) -> dict:
    """Why a launch has no plane row: nodetime.unread()'s reason (`unread`, the launch's)."""
    if nocall.suborbital(r.get("kind")):
        return nocall.none(nocall.NO_USE, nocall.NO_ORBIT)
    if not r.get("pad"):
        return nocall.none(nocall.UNKNOWN, nocall.NO_PAD)
    if not unread:
        return nocall.none(nocall.UNKNOWN, "the orbit plane was not worked out in this run")
    return nocall.none(unread["state"], unread["why"])


def _no_inclination(r: dict, live_rows: list[dict]) -> dict:
    if nocall.suborbital(r.get("kind")):
        return nocall.none(nocall.NO_USE, nocall.NO_ORBIT)
    if not r.get("pad"):
        return nocall.none(nocall.UNKNOWN, nocall.NO_PAD)
    return nocall.none(nocall.UNKNOWN, "no past launches like it to correct the reading of its closure areas by"
                       if any(c.get("role") == "path" for c in live_rows) else "no closure area lies on its path")


def _node(plane: dict | None, r: dict, unread: dict | None) -> dict:
    if not plane or not plane.get("node_band"):
        return _no_plane(r, unread)
    lo, hi = plane["node_band"]
    mid = (lo + nt._wrap(hi - lo) / 2) % 360
    return {"made": True, "value": round(mid, 2), "lo": lo, "hi": hi, "branch": plane.get("branch"),
            **({"local": plane["node_local"], "kind": plane.get("node_kind")} if plane.get("node_local") else {}),
            "key": {k: (plane.get("calibration") or {}).get(k) for k in ("site", "vehicle", "corridor", "count")}}


def _awaits(x: dict, out_yet: bool) -> dict:
    """A reading with no figure for want of a notice, when none is out yet: that, as the reason."""
    if out_yet or x.get("made") or x.get("state") != nocall.UNKNOWN:
        return x
    return {**x, **nocall.none(nocall.WAITING, nocall.NO_NOTICE)}


def readings(r: dict, ms: list[dict], areas: list[dict], plane: dict | None, unread: dict | None = None) -> dict:
    """One reading a key for the scheduled launch `r` (a History list record), from the run's match rows for it, the
    run's areas (match rows name them by `area_i`) and its plane row, or the reason it has none (`unread`,
    nodetime.unread)."""
    live_rows = (r.get("live") or {}).get("closures") or []
    inc = (r.get("live") or {}).get("inclination")
    stage = [{"area": c.get("area"), "nm": c.get("nm"), "role": c["stage"]["role"]} for c in live_rows if c.get("stage")]
    out_yet = _out_yet(r, ms)
    veh, pay = r.get("vehicle"), (r.get("programmes") or [None])[0]
    vcall = (r.get("call") or {}).get("vehicle") or {}   # repeats.listed_vehicle (launch-1.61)
    return {
        "liftoff": _awaits(_liftoff(ms, areas, plane), out_yet),
        "notice_tie": _awaits(_notice_tie(ms, areas), out_yet),
        "inclination": ({"made": True, "value": inc["inc"], "lo": inc["lo"], "hi": inc["hi"], "areas": inc.get("areas"),
                         **({"launches": inc["launches"]} if inc.get("launches") else {})}
                        if inc else _awaits(_no_inclination(r, live_rows), out_yet)),
        "node_time": _node(plane, r, unread),
        "path": _path(r),
        "vehicle": {**(vcall if vcall.get("made") else nocall.none(nocall.SCHEDULE, nocall.LISTED) if veh else
                       nocall.none(nocall.UNKNOWN, "the schedule names no vehicle")), "listed": veh},
        "payload_series": {**((r.get("call") or {}).get("payload_series") or nocall.none(nocall.UNKNOWN)), "listed": pay},
        "stage_roles": {"made": True, "value": stage} if stage else _awaits(nocall.none(
            nocall.UNKNOWN, "past launches of this vehicle do not settle which stage its areas are for"
            if any(c.get("role") == "path" for c in live_rows) else "no closure area lies on its path"), out_yet),
    }


def capture(records: list[dict], snap: dict) -> list[dict]:
    """This run's readings for every scheduled launch whose listed time has not passed at the run."""
    at = snap["generated_at"]
    now = _dt(at)
    method = snap.get("method_version")
    by: dict[str, list[dict]] = {}
    for m in snap.get("matches") or []:
        by.setdefault(m.get("launch"), []).append(m)
    planes = {p.get("launch"): p for p in snap.get("planes") or []}
    out = []
    for r in records or []:
        lid, net = r.get("ll2"), _dt(r.get("time"))
        if r.get("status") != "upcoming" or not lid:
            continue
        if net and net <= now and r.get("net_precision") in FINE:
            continue
        rd = readings(r, by.get(lid) or [], snap.get("areas") or [], planes.get(lid),
                      (snap.get("planes_unread") or {}).get(lid))
        out.append({"id": "ll2:" + lid, "label": r.get("label"), "site": r.get("site"), "pad": r.get("pad"),
                    "kind": r.get("kind"), "net": r.get("time"), "net_precision": r.get("net_precision"),
                    "read_at": at, "readings": {k: worded({**v, "predicted_at": at, "since": at, "method": method})
                                                for k, v in rd.items()}})
    return out


def worded(x: dict) -> dict:
    """A reading that gives a probability (`p`) with its ICD 203 likelihood term beside it (tic_doctrine.likelihood),
    kept apart from its `confidence`, as Vis and Blackout give them."""
    if x.get("made") and isinstance(x.get("p"), (int, float)):
        return {**x, "likelihood": term_for(x["p"])["term"]}
    return x


def no_launch(u: dict) -> dict:
    """The chance that nothing flies from the row's site in any of its windows: NO_LAUNCH_RATES for its kind of window,
    with the range of that count (Clopper-Pearson, as the payload rates)."""
    if not u.get("site"):
        return nocall.none(nocall.UNCLEAR, "the closure's site is unclear")
    kind = "long" if u.get("long") else "short"
    k, n, when = NO_LAUNCH_RATES[kind]
    lo, hi = payloads.clopper_pearson(k, n)
    return worded({"made": True, "value": "no launch", "p": round(k / n, 2), "lo": round(lo, 2), "hi": round(hi, 2),
                   "right": k, "cases": n, "windows": kind, "measured": when, "confidence": "low",
                   "why_confidence": WHY_NO_LAUNCH, "inputs": ["base rate"]})


def closure_liftoff(u: dict) -> dict:
    """The row's expected liftoff (unlisted.py `expect`: its site's usual time in a window, from its first short window's
    opening) with the band of the middle half and the day, or why there is none."""
    x = u.get("expect") or {}
    at = _dt(x.get("at"))
    if not u.get("site"):
        return nocall.none(nocall.UNCLEAR, "the closure's site is unclear")
    if not at or x.get("median_min") is None:
        return nocall.none(nocall.UNKNOWN, "the site's past launches give no usual time in windows this long"
                           if u.get("long") else "the site's past launches give no usual time in its windows")
    s = at - timedelta(minutes=x["median_min"])
    return {"made": True, "value": _iso(at), "lo": _iso(s + timedelta(minutes=x["q1_min"])),
            "hi": _iso(s + timedelta(minutes=x["q3_min"])), "day": _iso(at)[:10], "launches": x.get("launches")}


def capture_closures(snap: dict, sites: dict) -> list[dict]:
    """This run's vehicle reading for every closure with no listed launch (`snap["unlisted"]`, once
    repeats.attach_unlisted has run) that has a window not open yet. `sites`: launch/timing.py's, for the pad."""
    at = snap["generated_at"]
    now = _dt(at)
    out = []
    for u in snap.get("unlisted") or []:
        # Far areas joined downrange (unlistedpath.downrange) are the launch's debris, not its window: left out here.
        keys = [n["key"] for n in u.get("notices") or [] if n.get("key") and not n.get("downrange")]
        far = sorted(n["key"] for n in u.get("notices") or [] if n.get("key") and n.get("downrange"))
        wins = set()
        # A row kept on long windows (unlisted.py `long`) counts windows up to LONG_WINDOW_H, as the row does.
        most = timedelta(hours=timing.LONG_WINDOW_H if u.get("long") else timing.MAX_WINDOW_H)
        for a in snap.get("areas") or []:
            if (a.get("key") or a.get("id")) in keys:
                for w in a.get("windows") or []:
                    s, e = _dt(w.get("start")), _dt(w.get("end"))
                    if s and e and now < s < e and e - s <= most:
                        wins.add((_iso(s), _iso(e)))
        if not wins:
            continue
        wins = sorted(wins)
        call = (u.get("call") or {}).get("vehicle") or nocall.none(nocall.UNKNOWN)
        stamp = {"predicted_at": at, "since": at, "method": snap.get("method_version")}
        readings = {"vehicle": worded({**call, **stamp})}
        # Launch's call on the closure as a whole (launch-1.83): its site, when, and the chance nothing flies.
        readings["site"] = ({"made": True, "value": u["site"], **({"nm": u["nm"]} if u.get("nm") is not None else {}),
                             **({"basis": "fits the site's history in place"} if u.get("long") else {}), **stamp}
                            if u.get("site") else {**(u.get("site_call") or nocall.none(nocall.UNCLEAR)), **stamp})
        readings["liftoff"] = {**closure_liftoff(u), **stamp}
        readings["no_launch"] = {**no_launch(u), **stamp}
        # The estimate of a row with precedent (unlistedpath.attach, launch-1.56): frozen with the call, scored later.
        est = u.get("estimate") or {}
        inc = est.get("inclination")
        if inc or est:
            readings["inclination"] = ({"made": True, "value": inc["inc"], "lo": inc["lo"], "hi": inc["hi"],
                                        **({"launches": inc["n"]} if inc.get("n") else {}), **stamp}
                                       if inc else {**nocall.none(nocall.UNKNOWN, "earlier launches on these areas have "
                                                                  "no inclination in GCAT"), **stamp})
            if (u.get("call") or {}).get("payload_series"):
                readings["payload_series"] = worded({**u["call"]["payload_series"], **stamp})
            if est.get("azimuth") is not None:
                readings["azimuth"] = {"made": True, "value": est["azimuth"], **stamp}
        out.append({"id": "closure:" + keys[0], "site": u.get("site"),
                    "pad": u.get("pad") or (sites.get(u.get("site")) or {}).get("pad"),
                    "notices": sorted(keys), **({"downrange": far} if far else {}),
                    "windows": [list(w) for w in wins], "opens": wins[0][0], "read_at": at, "readings": readings})
    return out


# ---------- freeze ----------

_STAMP = ("predicted_at", "since", "method", "prev", "recovered")


def _same(a: dict, b: dict) -> bool:
    skip = _STAMP + DERIVED
    return {k: v for k, v in a.items() if k not in skip} == {k: v for k, v in b.items() if k not in skip}


def _renew(old: dict | None, new: dict) -> dict:
    """The reading after a later run: the same one stands longer, a different one takes its place and keeps it."""
    if not old:
        return new
    if _same(old, new):
        return {**{k: v for k, v in old.items() if k not in DERIVED}, **{k: new[k] for k in DERIVED if k in new},
                "predicted_at": new["predicted_at"]}
    return {**new, "prev": {k: v for k, v in old.items() if k != "prev"}}


def _before(x: dict, liftoff: datetime) -> dict:
    """The reading as it stood before `liftoff`."""
    if _dt(x["predicted_at"]) < liftoff:
        return x
    if _dt(x["since"]) < liftoff:
        return {**x, "predicted_at": x["since"]}
    if x.get("prev"):
        return _before(x["prev"], liftoff)
    return {"made": False, "predicted_at": None, "since": None, "method": x.get("method"),
            "note": "first read after liftoff"}


def merge(*copies: dict | None, key: str = "launches") -> dict[str, dict]:
    """Every launch (or closure: `key`) in every copy of the record: a frozen entry stands over one that is not, the first copy's over
    later ones, and of two not frozen the one read last."""
    by: dict[str, dict] = {}
    for doc in copies:
        for e in (doc or {}).get(key) or []:
            o = by.get(e["id"])
            if o is None or (e.get("frozen") and not o.get("frozen")) or (
                    bool(e.get("frozen")) == bool(o.get("frozen")) is False and e["read_at"] > o["read_at"]):
                by[e["id"]] = e
    return by


def flown_times(records: list[dict], ledger_rows: list[dict] | None = None) -> dict[str, dict]:
    """{ll2 id: {time, source, record, gcat}} of the launches seen to have flown: Launch Library 2's time where it is
    given to the minute (`ledger_rows`: the launch ledger, which keeps that row after GCAT lists the launch), else the
    record's. `coarse` marks a time known less closely than that."""
    ll2 = {x["ll2"]: x for x in ledger_rows or [] if x.get("source") == "ll2" and x.get("ll2")}
    out = {}
    for r in records or []:
        lid = r.get("ll2")
        if r.get("status") != "launched" or not lid or not _dt(r.get("time")):
            continue
        x = ll2.get(lid)
        if x and _dt(x.get("time")) and x.get("net_precision") in ("Second", "Minute"):
            t, src, coarse = x["time"], "Launch Library 2", False
        else:
            src = "GCAT" if "gcat" in (r.get("sources") or []) else "Launch Library 2"
            t = r["time"]
            coarse = bool(r.get("time_uncertain")) or (src != "GCAT" and r.get("net_precision") not in ("Second", "Minute"))
        out[lid] = {"time": t, "source": src, "record": r["id"], **({"coarse": True} if coarse else {})}
    return out


def _closures(copies: list[dict | None], fresh: list[dict], now: str) -> list[dict]:
    """The record's closures: the copies', those whose first window has opened frozen, and this run's readings. A row
    that shares a notice with an entry is that entry."""
    by = merge(*copies, key="closures")

    def freeze(e: dict) -> dict:
        if e.get("frozen") or _dt(e["opens"]) > _dt(now):
            return e
        return {**e, "frozen": now, "readings": {k: {a: b for a, b in v.items() if a != "prev"}
                                                 for k, v in e["readings"].items()}}
    by = {k: freeze(e) for k, e in by.items()}
    for e in fresh:
        same = [o for _, o in sorted(by.items()) if set(o["notices"]) & set(e["notices"])]
        if any(o.get("frozen") or o["read_at"] >= e["read_at"] for o in same):
            continue
        o = same[0] if same else {"id": e["id"], "notices": [], "readings": {}}
        by[o["id"]] = {**e, "id": o["id"], "notices": sorted(set(o["notices"]) | set(e["notices"])),
                       "readings": {k: _renew(o["readings"].get(k), v) for k, v in e["readings"].items()}}
    return sorted(by.values(), key=lambda e: (e["opens"], e["id"]))


def update(copies: list[dict | None], fresh: list[dict], flown: dict[str, dict], now: str,
           fresh_closures: list[dict] | None = None) -> dict:
    """The record: the copies' launches (`merge`), this run's readings for those not frozen, and those seen to have
    flown frozen as they stood before liftoff; the closures with no listed launch beside them (`_closures`). Nothing
    is dropped."""
    by = merge(*copies)
    for e in fresh:
        o = by.get(e["id"])
        if e["id"][4:] in flown or (o and (o.get("frozen") or o["read_at"] >= e["read_at"])):
            continue
        rd = (o or {}).get("readings") or {}
        by[e["id"]] = {**e, "readings": {k: _renew(rd.get(k), v) for k, v in e["readings"].items()}}
    for k, e in by.items():
        f = flown.get(k[4:])
        if not f or e.get("frozen"):
            continue
        t = _dt(f["time"])
        by[k] = {**e, "frozen": now, "liftoff": f["time"],
                 "readings": {q: {a: b for a, b in _before(v, t).items() if a != "prev"}
                              for q, v in e["readings"].items()}}
    began = min((c["began"] for c in copies if c and c.get("began")), default=now)
    rows = sorted(by.values(), key=lambda e: (e.get("liftoff") or e.get("net") or "", e["id"]))
    return {"schema": SCHEMA, "generated_at": now, "began": began, "n": len(rows),
            "note": "What Launch said of each listed launch, kept as it stood at the last run before liftoff and not "
                    "changed after. Readings from a later look at a stored copy are marked recovered. `closures`: "
                    "what it said of each closure with no listed launch, kept as it stood before its window opened.",
            "launches": rows, "closures": _closures(copies, fresh_closures or [], now),
            "reviews": sorted(untied.merge(*copies).values(), key=lambda r: (r["liftoff"], r["id"]))}


def review_untied(doc: dict, records: list[dict], ledger_rows: list[dict] | None, first_sets: dict | None,
                  areas: list[dict], nms_doc: dict | None, dropped: list[dict] | None, corridors: list[dict],
                  flown_sites: list[dict], now: str, method: str | None = None, store: dict | None = None,
                  reports_doc: dict | None = None) -> dict:
    """`doc` (the record) with its `reviews` brought up to date (untied.py): each flown launch whose notice-tie
    reading gave nothing, and each orbital launch since the record began that no schedule listed beforehand, reviewed
    while untied.due. `areas`: the run's areas; `nms_doc`: data/nms-closures.json; `dropped`: data/nms-dropped.json's
    notices, None when not there. `store` (data/upcoming-store.json) and `reports_doc` (data/reports.json) give a
    launch with no reading its `heard` (untied.heard)."""
    flown = flown_times(records, ledger_rows)
    recs = {r["ll2"]: r for r in records or [] if r.get("ll2") and r.get("status") == "launched"}
    old = {r["id"]: r for r in doc.get("reviews") or []}
    todo = []
    for e in doc.get("launches") or []:
        tie = (e.get("readings") or {}).get("notice_tie") or {}
        if e.get("frozen") and not tie.get("made"):
            todo.append((e["id"], e.get("net"), e.get("net_precision"), e.get("pad")))
    have = {e["id"] for e in doc.get("launches") or []}
    for lid, f in flown.items():
        r = recs.get(lid) or {}
        if "ll2:" + lid not in have and f["time"] >= (doc.get("began") or now) and r.get("kind") == catalog.P.ORBITAL:
            todo.append(("ll2:" + lid, None, None, r.get("pad")))
    for rid, net, prec, pad in todo:
        lid = rid[4:]
        f, r = flown.get(lid), recs.get(lid) or {}
        if not f or not untied.due(f["time"], now, old.get(rid)):
            continue
        t = _dt(f["time"])
        inc = (actuals(r, f, (first_sets or {}).get(lid)).get("inclination") or (None,))[0]
        ars = [*areas, *untied.ledger_areas(nms_doc, t - timedelta(days=8), t + timedelta(days=1))]
        new = untied.review({"id": rid, "label": r.get("label"), "time": f["time"], "pad": r.get("pad") or pad,
                             "inc": inc, "net": net, "net_precision": prec, "coarse": f.get("coarse"),
                             "over": r.get("over"), "before_record": f["time"] < (doc.get("began") or ""),
                             "heard": untied.heard(store, reports_doc, lid, f["time"]) if net is None else None},
                            ars, dropped, corridors, flown_sites, now, method, records)
        old[rid] = untied.keep(old.get(rid), new)
    return {**doc, "reviews": sorted((v for v in old.values() if v), key=lambda r: (r["liftoff"], r["id"]))}


# ---------- score ----------

def _off_band(t: datetime, lo: datetime, hi: datetime) -> float:
    """Minutes outside [lo, hi], 0 inside."""
    return max((lo - t).total_seconds() / 60, (t - hi).total_seconds() / 60, 0.0)


def _minute(t: datetime, up: bool) -> datetime:
    f = t.replace(second=0, microsecond=0)
    return f + timedelta(minutes=1) if up and f != t else f


def _verdict(ok: bool) -> str:
    return "hit" if ok else "miss"


def actuals(rec: dict | None, flown: dict | None, first: dict | None) -> dict:
    """What flew: {time, inclination, node, branch, vehicle, payload_series}, each with its source, None until known."""
    rec, el = rec or {}, (first or {}).get("elements") or None
    out = {"time": None if not flown or flown.get("coarse") else (flown["time"], flown["source"])}
    if rec.get("inc") is not None:
        out["inclination"] = (rec["inc"], "GCAT")
    elif el:
        out["inclination"] = (round(el["i"], 3), "first element set")
    t = _dt((flown or {}).get("time"))
    if el and t and not flown.get("coarse"):
        out["node"] = (round(nt.node_at(el, t), 3), "first element set")
    if el and rec.get("pad") and t:
        s = nt.sample({"time": flown["time"], "pad": rec["pad"], "vehicle": rec.get("vehicle")}, el)
        out["branch"] = s and s["branch"]
    src = "GCAT" if "gcat" in (rec.get("sources") or []) else "Launch Library 2"
    # Before GCAT lists the launch, a payload with no series of its own may only be one the schedule has not named.
    series = repeats.flew(rec) if src == "GCAT" else repeats.series_of(rec)
    for k, v in (("vehicle", rec.get("vehicle")), ("payload_series", series)):
        out[k] = (v, src) if v else None
    return out


def flown_orbit(act: dict) -> dict:
    """The orbit that flew, for the map's flown track (site_src/flown.js): {inc, inc_source, node (the plane's right
    ascension at liftoff, degrees, from the first element set), branch (north or south over the pad)}, each only when
    known; {} until the inclination is."""
    if not act.get("inclination"):
        return {}
    out = {"inc": act["inclination"][0], "inc_source": act["inclination"][1]}
    if act.get("node"):
        out["node"] = act["node"][0]
    if act.get("branch"):
        out["branch"] = act["branch"]
    return out


def _flown_heading(inc: float, lat: float, predicted: float, branch: str | None) -> float | None:
    """The heading over the ground an orbit of `inc` has at `lat`: on the branch the element set shows, else the one
    nearer the predicted heading. None where the orbit stays more than EST_INC_DEG short of `lat`: it has no heading
    there. Within that, `lat` is where the orbit turns, and its heading is due east or west."""
    opts, reached = catalog.branches(lat, inc)
    if not reached and abs(lat) - min(inc, 180 - inc) > EST_INC_DEG:
        return None
    if branch and len(opts) == 2:
        return min(opts, key=lambda a: abs(nt._wrap(a - (0 if branch == "north" else 180))))
    return min(opts, key=lambda a: abs(nt._wrap(a - predicted)))


def _no_heading(row: dict, inc: float, lat: float, where: str) -> None:
    """A heading with nothing to score it against: neither a hit nor a miss, counted apart (`no_heading`)."""
    row.update({"verdict": "no heading", "why": f"the orbit flown ({inc:.1f}°) never reaches the latitude of {where} "
                                                f"({abs(lat):.1f}° {'N' if lat >= 0 else 'S'}), so it has no heading there"})


def _local(x: dict, act: dict, *nodes: float) -> str:
    """Node angles as local mean solar time at the launch's liftoff: "LTDN 10:30"."""
    t = _dt(act["time"][0])
    return f"{x['kind']} " + "-".join(nt.hhmm(nt.local_time_h(n, t, x.get("branch") != "north")) for n in nodes)


def score_row(key: str, x: dict, act: dict, entry: dict | None = None) -> dict:
    """One reading against what flew: the row of data/scores.json. One that gave no figure carries its plain `state` and
    `why` (nocall.state_of; `entry`: the launch's in the record)."""
    row = {"key": key, "predicted": None, "predicted_at": x.get("predicted_at"), "method": x.get("method"),
           "actual": None, "actual_source": None, "error": None, "verdict": "not made"}
    if x.get("recovered"):
        row["recovered"] = x["recovered"]
    if not x.get("made"):
        row["state"], why = nocall.state_of(key, x, entry)
        if why:
            row["why"] = why
    seen = {"liftoff": "time", "notice_tie": "time", "node_time": "node", "path": "inclination"}.get(key, key)
    got = act.get(seen)
    if key in ("vehicle", "payload_series"):
        row.update({"listed": x.get("listed"), "actual": got and got[0], "actual_source": got and got[1]})
        if not x.get("made"):
            return row
        row.update({"predicted": x["value"], "p": x["p"], "likelihood": term_for(x["p"])["term"],
                    "shared_by": x.get("shared_by"), "verdict": "open"})
        if key == "vehicle" and x.get("listed"):   # a listed launch's call (launch-1.61): the same as the listing's?
            row["agrees"] = x["value"] == x["listed"]
        if got:
            ok = got[0] == x["value"]
            row.update({"verdict": _verdict(ok), "brier": round((x["p"] - ok) ** 2, 3)})
        return row
    if got and key != "path" and key != "node_time":
        row.update({"actual": got[0], "actual_source": got[1]})
    if not x.get("made"):
        return row
    row.update({"predicted": x["value"], "verdict": "open"})
    if x.get("lo") is not None:
        row["range"] = [x["lo"], x["hi"]]
    if key == "stage_roles":
        row["predicted"] = "; ".join(f"{a['area']}: {a['role']}" for a in x["value"])
        return row
    if key == "node_time":
        row["predicted_text"] = f"node {x['value']:g} deg"
        if x.get("local") and act.get("time"):   # both texts in mean solar time, whatever the run showed
            row["predicted_text"] = _local(x, act, x["lo"], x["hi"])
    if key == "path":
        row["through_areas"] = x.get("through_areas")
        # The line as it was read, for the map to draw under the flown track (site_src/flown.js): the pad, the
        # heading and length, and its last turn or far end (`at`). Earlier turns are not kept in the record.
        if (entry or {}).get("pad") and x.get("az") is not None and x.get("nm") and x.get("at"):
            row["line"] = {"pad": entry["pad"], "az": x["az"], "nm": x["nm"], "at": x["at"]}
        if x.get("fallback"):
            row["fallback"] = x["fallback"]   # taken from flown history (catalog.fill_paths), a weak estimate
    if not got:
        return row
    if key == "liftoff":
        t, lo, hi = _dt(got[0]), _minute(_dt(x["lo"]), False), _minute(_dt(x["hi"]), True)
        row.update({"error": round((t - _dt(x["value"])).total_seconds() / 60, 1), "verdict": _verdict(lo <= t <= hi)})
    elif key == "notice_tie":
        off = min((_off_band(_dt(got[0]), _dt(a), _dt(b)) for a, b in x.get("windows") or []), default=None)
        if off is not None:
            row.update({"error": round(off, 1), "verdict": _verdict(off == 0)})
    elif key == "inclination":
        row.update({"error": round(got[0] - x["value"], 2), "verdict": _verdict(x["lo"] <= got[0] <= x["hi"])})
    elif key == "node_time":
        half = abs(nt._wrap(x["hi"] - x["lo"])) / 2 * nt.MIN_PER_DEG
        err = nt._wrap(got[0] - x["value"]) * nt.MIN_PER_DEG
        row.update({"actual": got[0], "actual_source": got[1], "error": round(err, 1),
                    "verdict": _verdict(abs(err) <= half + NODE_TOL_MIN)})
        if x.get("local"):
            row["actual_text"] = _local(x, act, got[0])
    elif key == "path":
        head = _flown_heading(got[0], x["at"][1], x["value"], act.get("branch"))
        if head is None:
            _no_heading(row, got[0], x["at"][1], "the path's end")
            return row
        err = nt._wrap(x["value"] - head)
        row.update({"actual": round(head, 1), "actual_source": got[1], "error": round(-err, 1),
                    "verdict": _verdict(abs(err) <= PATH_DEG)})
    return row


def flew_in(e: dict, records: list[dict], flown: dict[str, dict]) -> tuple[dict | None, bool]:
    """(the launch that flew inside a window of the closure entry `e` from within LISTED_NM of its site, whether one
    flew there that day whose time is not known well enough to say). Of several: one to orbit first, then one whose
    kept notices include one of the entry's, then the nearest pad."""
    wins = [(_dt(a), _dt(b)) for a, b in e["windows"]]
    first, last = _iso(wins[0][0] - timedelta(days=1)), _iso(max(b for _, b in wins) + timedelta(days=1))
    found, unsure = [], False
    for r in records or []:
        if r.get("status") != "launched" or r.get("kind") == "Combat launch" or not r.get("pad") or not e.get("pad") \
                or not first <= (r.get("time") or "") <= last:
            continue
        nm = notam.haversine_nm(r["pad"][1], r["pad"][0], e["pad"][1], e["pad"][0])
        if nm > LISTED_NM:
            continue
        f = flown.get(r.get("ll2")) or {"time": r["time"], "coarse": r.get("time_basis") == "date" or r.get("time_uncertain")}
        t = _dt(f["time"])
        if f.get("coarse"):
            unsure = unsure or any(a.date() <= t.date() <= b.date() for a, b in wins)
        elif any(a <= t <= b for a, b in wins):
            kept = {c.get("area") for c in r.get("closures") or []}
            found.append(((r.get("kind") != catalog.P.ORBITAL, not kept & set(e["notices"]), nm, r["id"]), r, f["time"]))
    if not found:
        return None, unsure
    _, r, t = min(found, key=lambda x: x[0])
    return {"record": r["id"], "label": r.get("label"), "time": t, "rec": r}, False


def score_estimate(e: dict, rec: dict, time: str | None, first: dict | None) -> list[dict]:
    """The rows of a frozen closure's estimate (ESTIMATES) against the launch that flew in its window (`rec`, {} until
    one is known; `first`: its first element set). [] for a closure read before launch-1.56 or with no precedent."""
    act = actuals(rec, {"time": time, "source": None} if time else None, first)
    no_orbit = bool(rec) and nocall.suborbital(rec.get("kind"))
    rows = []
    for k in ESTIMATES:
        x = e["readings"].get(k)
        if not x:
            continue
        if k == "payload_series":
            row = score_row(k, x, act)
        else:
            got = None if no_orbit else act.get("inclination")
            row = {"key": k, "predicted": x.get("value"), "predicted_at": x.get("predicted_at"), "method": x.get("method"),
                   "actual": None, "actual_source": None, "error": None, "verdict": "open" if x.get("made") else "not made"}
            if x.get("lo") is not None:
                row["range"] = [x["lo"], x["hi"]]
            if not x.get("made"):
                row["state"], row["why"] = x.get("state"), x.get("why")
            elif no_orbit:
                row["verdict"] = "no orbit"
            elif got and k == "inclination":
                row.update({"actual": got[0], "actual_source": got[1], "error": round(got[0] - x["value"], 2),
                            "verdict": _verdict(x["lo"] - EST_INC_DEG <= got[0] <= x["hi"] + EST_INC_DEG)})
            elif got and rec.get("pad"):
                head = _flown_heading(got[0], rec["pad"][1], x["value"], act.get("branch"))
                if head is None:
                    _no_heading(row, got[0], rec["pad"][1], "the pad")
                else:
                    err = nt._wrap(head - x["value"])
                    row.update({"actual": round(head, 1), "actual_source": got[1], "error": round(err, 1),
                                "verdict": _verdict(abs(err) <= PATH_DEG)})
        rows.append(row)
    return misscause.attach(rows, e, rec, {k: v[3] for k, v in ESTIMATES.items()})


def estimate_totals(closures: list[dict]) -> list[dict]:
    """data/scores.json `closure_estimates`: each figure's counts over the scored closures. `n` holds hits, misses and
    open; `no_launch`, `duplicate`, `no_orbit`, `no_heading` and `not_made` are apart."""
    out = []
    for k, (label, unit, rule, changed) in ESTIMATES.items():
        rows = [w for c in closures for w in c.get("estimate") or [] if w["key"] == k]
        count = lambda v: sum(1 for w in rows if w["verdict"] == v)
        med, p90 = _stats([w["error"] for w in rows if w["verdict"] in ("hit", "miss") and w["error"] is not None])
        chance = [w for w in rows if w.get("brier") is not None]
        out.append({"key": k, "label": label, "unit": unit, "hit_rule": rule, "n": count("hit") + count("miss") + count("open"),
                    "hits": count("hit"), "misses": count("miss"), "open": count("open"), "no_launch": count("no launch"),
                    "duplicate": count("duplicate"), "no_orbit": count("no orbit"), "not_made": count("not made"),
                    **({"no_heading": count("no heading")} if k == "azimuth" else {}), "median_abs_err": med, "p90_abs_err": p90,
                    **({"brier": round(sum(w["brier"] for w in chance) / len(chance), 3),
                        "expected_rate": round(sum(w["p"] for w in chance) / len(chance), 2)} if chance else {}),
                    "last_changed": changed, "doc": "doctrine/predictions.md#closure-estimates"})
    return out


def score_calls(e: dict, hit: dict | None, outcome: str | None, unsure: bool) -> list[dict]:
    """The rows of a frozen closure's CLOSURE_CALLS against what flew (launch-1.83). `outcome`: "no launch", "launch"
    (one flew in a window, its own closure or a duplicate's) or None while open. [] for a closure read before
    launch-1.83."""
    rows = []
    for k in CLOSURE_CALLS:
        x = e["readings"].get(k)
        if not x:
            continue
        if k == "liftoff":
            t = (hit or {}).get("time")
            row = score_row(k, x, {"time": (t, "Launch Library 2")} if t and outcome == "launch" else {})
            if outcome == "no launch" and row["verdict"] == "open":   # nothing flew: counted apart, never a miss
                row["verdict"] = "no launch"
        else:
            row = {"key": k, "predicted": x.get("value") if x.get("made") else None, "predicted_at": x.get("predicted_at"),
                   "method": x.get("method"), "actual": None, "actual_source": None, "error": None,
                   "verdict": "open" if x.get("made") else "not made"}
            if not x.get("made"):
                row["state"], row["why"] = x.get("state"), x.get("why")
            else:
                row.update({"p": x["p"], "likelihood": term_for(x["p"])["term"], "range": [x["lo"], x["hi"]]})
                if outcome and not unsure:
                    none = outcome == "no launch"
                    row.update({"actual": outcome, "verdict": _verdict((x["p"] >= 0.5) == none),
                                "brier": round((x["p"] - none) ** 2, 3)})
        rows.append(row)
    return rows


def call_totals(closures: list[dict]) -> list[dict]:
    """data/scores.json `closure_calls`: each of CLOSURE_CALLS's counts over the scored closures, as estimate_totals."""
    out = []
    for k, (label, unit, rule, changed) in CLOSURE_CALLS.items():
        rows = [w for c in closures for w in c.get("calls") or [] if w["key"] == k]
        count = lambda v: sum(1 for w in rows if w["verdict"] == v)
        med, p90 = _stats([w["error"] for w in rows if w["verdict"] in ("hit", "miss") and w["error"] is not None])
        chance = [w for w in rows if w.get("brier") is not None]
        out.append({"key": k, "label": label, "unit": unit, "hit_rule": rule,
                    "n": count("hit") + count("miss") + count("open"), "hits": count("hit"), "misses": count("miss"),
                    "open": count("open"), "not_made": count("not made"), "median_abs_err": med, "p90_abs_err": p90,
                    **({"brier": round(sum(w["brier"] for w in chance) / len(chance), 3),
                        "expected_rate": round(sum(w["p"] for w in chance) / len(chance), 2)} if chance else {}),
                    "last_changed": changed, "doc": "doctrine/predictions.md#closure-calls"})
    return out


def score_closures(store: dict, records: list[dict], flown: dict[str, dict], now: str,
                   first_sets: dict | None = None) -> list[dict]:
    """The frozen closures against what flew in their windows, newest first (data/scores.json `closures`). A launch
    scores one closure, the one read last before it. `estimate`: the rows of its other frozen figures, where it has any."""
    out, taken = [], {}
    for e in sorted((c for c in store.get("closures") or [] if c.get("frozen")), key=lambda c: (c["read_at"], c["id"]),
                    reverse=True):
        hit, unsure = flew_in(e, records, flown)
        r = (hit or {}).get("rec") or {}
        row = score_row("vehicle", e["readings"]["vehicle"], {"vehicle": actuals(r, None, None).get("vehicle")})
        misscause.attach([row], e, r, CHANGED)
        est = score_estimate(e, r, (hit or {}).get("time"), (first_sets or {}).get(r.get("ll2")))
        apart = None
        if hit and hit["record"] in taken:
            apart = "duplicate"
            row.update({"verdict": "duplicate", "scored_as": taken[hit["record"]]})
            row.pop("brier", None)
            row.pop("cause", None)
        elif hit:
            taken[hit["record"]] = e["id"]
        elif not unsure and _dt(e["windows"][-1][1]) + timedelta(days=NO_LAUNCH_DAYS) <= _dt(now):
            row["verdict"] = apart = "no launch"
        for w in est if apart else ():
            if w["verdict"] != "not made":
                w["verdict"] = apart
                w.pop("brier", None)
                w.pop("cause", None)
        calls = score_calls(e, hit, "launch" if hit else apart, unsure)
        out.append({"id": e["id"], "site": e.get("site"), "notices": e["notices"], "windows": e["windows"],
                    "record": hit and hit["record"], "label": (hit or {}).get("label") or (f"Closure near {e['site']}" if e.get("site")
                                                           else "Closure, site unclear"),
                    "time": hit["time"] if hit else e["opens"], "rows": [row], **({"estimate": est} if est else {}),
                    **({"calls": calls} if calls else {}),
                    **_who((hit or {}).get("rec") or {})})
    return sorted(out, key=lambda c: (c["time"], c["id"]), reverse=True)


def _stats(errs: list[float]) -> tuple[float | None, float | None]:
    e = sorted(abs(x) for x in errs)
    return (round(median(e), 2), round(e[min(len(e) - 1, int(0.9 * len(e)))], 2)) if e else (None, None)


def _who(r: dict) -> dict:
    """The launching state's code (GCAT's, the record's `actor`) and the vehicle that flew, where the record has them."""
    return {k: v for k, v in (("country", r.get("actor")), ("vehicle", r.get("vehicle")))
            if v and v != catalog.P.NOT_KNOWN}


def _split(made: list[tuple[dict, dict]], field: str) -> list[dict]:
    """One key's scored calls grouped by the launch's `field` (site, country or vehicle), largest group first: count,
    hits, median error and, where the calls carry a probability, the mean Brier score."""
    groups: dict[str, list] = {}
    for x, w in made:
        groups.setdefault(x.get(field) or NOT_KNOWN, []).append(w)
    out = []
    for g, ws in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0] == NOT_KNOWN, kv[0])):
        b = [w["brier"] for w in ws if w.get("brier") is not None]
        out.append({field: g, "n": len(ws), "hits": sum(1 for w in ws if w["verdict"] == "hit"),
                    "median_abs_err": _stats([w["error"] for w in ws if w["error"] is not None])[0],
                    **({"brier": round(sum(b) / len(b), 3)} if b else {})})
    return out


def score(store: dict, records: list[dict], ledger_rows: list[dict] | None, first_sets: dict | None,
          method: str, now: str) -> dict:
    """data/scores.json: every flown launch of the record, newest first, its frozen closures (`score_closures`), and each
    key's totals. `first_sets`: first
    element set by LL2 id (estset.first_sets_by_launch). A launch that flew since the record began and was never read
    beforehand is listed with nothing made and `listed_before` false: there was no listing to say anything of."""
    flown = flown_times(records, ledger_rows)
    recs = {r["ll2"]: r for r in records or [] if r.get("ll2") and r.get("status") == "launched"}
    launches = []
    for e in store.get("launches") or []:
        lid = e["id"][4:]
        if not e.get("frozen"):
            continue
        f = flown.get(lid) or {"time": e.get("liftoff"), "source": "Launch Library 2", "coarse": True}
        r = recs.get(lid) or {}
        act = actuals(r, f, (first_sets or {}).get(lid))
        launches.append({"id": e["id"], "record": r.get("id") or e["id"], "label": r.get("label") or e.get("label"),
                         "time": f["time"], "site": r.get("site") or e.get("site"), **_who(r),
                         "listed_before": not e.get("unlisted"),
                         **({"flown": fo} if (fo := flown_orbit(act)) else {}),
                         "rows": misscause.attach([score_row(k, e["readings"][k], act, e) for k in KEYS
                                                   if k in e["readings"]], e, r, CHANGED)})
    have = {x["id"] for x in launches}
    for lid, f in flown.items():
        r = recs[lid]
        if "ll2:" + lid in have or f["time"] < (store.get("began") or now) or r.get("kind") != catalog.P.ORBITAL:
            continue
        act = actuals(r, f, (first_sets or {}).get(lid))
        launches.append({"id": "ll2:" + lid, "record": r["id"], "label": r.get("label"), "time": f["time"],
                         "site": r.get("site"), **_who(r), "listed_before": False,
                         "rows": [score_row(k, {"made": False}, act, {"unlisted": True}) for k in KEYS]})
    revs = {r["id"]: r for r in store.get("reviews") or []}
    for x in launches:
        rv, w = revs.get(x["id"]), next((w for w in x["rows"] if w["key"] == "notice_tie"), None)
        if rv and w and w["verdict"] == "not made":
            w["cause"] = {"id": rv["cause"], "inputs": rv["inputs"], "review": rv["reviewed_at"],
                          "current": misscause.current(w.get("method"), CHANGED["notice_tie"])}
    launches.sort(key=lambda x: x["time"] or "", reverse=True)
    closures = score_closures(store, records, flown, now, first_sets)
    # A launch that flew in a closure's window carries that closure's call as its vehicle row. The rest are counted
    # on their own: those scored by a launch not in the list, and open calls. A closure nothing flew in is in no count.
    by_rec = {c["record"]: c for c in closures if c["record"] and c["rows"][0]["verdict"] != "duplicate"}
    for x in launches:
        c = by_rec.pop(x["record"], None)
        if c:
            x["rows"] = [{**c["rows"][0], "listed": w.get("listed"), "closure": c["id"]} if w["key"] == "vehicle" else w
                         for w in x["rows"]]
    apart = [c for c in closures if c["id"] in {v["id"] for v in by_rec.values()}
             or (not c["record"] and c["rows"][0]["verdict"] == "open")]
    idle = sum(1 for c in closures if c["rows"][0]["verdict"] == "no launch")
    preds = []
    for k, (label, unit, rule, rate, changed) in KEYS.items():
        rows = [(x, w) for x in sorted([*launches, *apart], key=lambda x: x["time"] or "", reverse=True)
                for w in x["rows"] if w["key"] == k]
        made = [(x, w) for x, w in rows if w["verdict"] not in ("not made", "no heading")]
        count = lambda v, xs: sum(1 for _, w in xs if w["verdict"] == v)
        errs = lambda xs: [w["error"] for _, w in xs if w["error"] is not None]
        med, p90 = _stats(errs(made))
        chance = [w for _, w in made if w.get("brier") is not None]   # a key whose calls carry a probability
        if chance:
            rate = round(sum(w["p"] for w in chance) / len(chance), 2)
        preds.append({
            "key": k, "label": label, "unit": unit, "hit_rule": rule, "n": len(made), "hits": count("hit", made),
            "misses": count("miss", made), "open": count("open", made), "not_made": count("not made", rows),
            **({"no_heading": count("no heading", rows)} if k == "path" else {}),
            "states": {s: n for s in nocall.WORDS if (n := sum(1 for _, w in rows if w["verdict"] == "not made"
                                                               and w["state"] == s))},
            **({"no_launch": idle} if k == "vehicle" and idle else {}),
            "expected_rate": rate, "median_abs_err": med, "p90_abs_err": p90,
            **({"causes": c} if (c := misscause.counts([w for _, w in made])) else {}),
            **({"untied": u} if (u := misscause.counts([w for _, w in rows if w["verdict"] == "not made"])) else {}),
            **({"brier": round(sum(w["brier"] for w in chance) / len(chance), 3)} if chance else {}),
            "newest": ({j: made[0][0][j] for j in ("id", "label", "time")} if made else None),
            "last_changed": changed, "doc": f"doctrine/predictions.md#{k.replace('_', '-')}",
            **{f"by_{f}": _split(made, f) for f in ("site", "country", "vehicle")}})
    return {"schema": SCORES_SCHEMA, "generated_at": now, "method": method, "record_began": store.get("began"),
            "predictions": preds, "causes": misscause.table(), "repeats": misscause.repeats([*launches, *apart], store, now),
            "closure_estimates": estimate_totals(closures), "closure_calls": call_totals(closures),
            "launches": launches, "closures": closures}


# ---------- recovery ----------

def recover(copies: list[tuple[str, list[dict], dict]], closures: list[dict], flown: dict[str, dict],
            since: str, now: str) -> dict:
    """The record for launches that flew before it began, from stored copies of earlier runs. `copies`: (name,
    launches.json records, snapshot.json) per run. Each flown launch takes its readings from the last copy read before
    its liftoff that lists it; one that the last copy of the UNLISTED_H hours before its liftoff does not list was not
    listed (`unlisted`), and nothing was said of it. Where no copy covers it, its tied closures in the launch ledger (`closures`, each with the time
    it was first `recorded`) give the notice tie alone; the other keys are left out, since nothing says whether a call
    was made."""
    runs = sorted((snap["generated_at"], name, {e["id"]: e for e in capture(recs, snap)}) for name, recs, snap in copies)
    out = []
    for lid, f in sorted(flown.items(), key=lambda kv: kv[1]["time"]):
        if f["time"] < since:
            continue
        before = [(at, n, es) for at, n, es in runs if at < f["time"]]
        hit = next(((n, es["ll2:" + lid]) for at, n, es in reversed(before) if "ll2:" + lid in es), None)
        if not hit and before and _dt(f["time"]) - _dt(before[-1][0]) <= timedelta(hours=UNLISTED_H):
            at = before[-1][0]
            out.append({"id": "ll2:" + lid, "label": None, "site": None, "pad": None, "kind": None, "net": None,
                        "net_precision": None, "read_at": at, "unlisted": True, "frozen": now, "liftoff": f["time"],
                        "readings": {k: {"made": False, "predicted_at": None, "since": None, "method": None,
                                         "recovered": f"stored copy of the run of {at}: not listed"} for k in KEYS}})
            continue
        if hit:
            e = hit[1]
            src = f"stored copy of the run of {e['read_at']}"
            rd = {k: {**v, "recovered": src} for k, v in e["readings"].items()}
        else:
            mine = [c for c in closures or [] if c.get("ll2") == lid and (c.get("recorded") or "9") < f["time"]]
            if not mine:
                continue
            at = max(c["recorded"] for c in mine)
            tie = _notice_tie([{**c, "named_by": "mission" if c.get("named") else None} for c in mine])
            e = {"id": "ll2:" + lid, "label": None, "site": None, "pad": None, "kind": None, "net": None,
                 "net_precision": None, "read_at": at}
            rd = {"notice_tie": {**tie, "predicted_at": at, "since": min(c["recorded"] for c in mine), "method": None,
                                 "recovered": "launch ledger's tied closures"}}
        out.append({**e, "readings": rd, "frozen": now, "liftoff": f["time"]})
    return {"schema": SCHEMA, "generated_at": now, "n": len(out), "launches": out}


BACKFILL_LISTED = "the schedule's listing (upcoming store); no closure tied in the launch ledger"
BACKFILL_UNLISTED = "no schedule listing before liftoff (upcoming store); no closure tied in the launch ledger"


def listing_at(rec: dict | None, t: datetime) -> dict | None:
    """The Launch Library 2 listing the upcoming store (launch/schedule.py) held for a launch at `t`: {fields, since,
    read_at}. Its fields as they stood then are rebuilt from the store's change history (each change keeps the old and
    the new value); `since` is the first listing and `read_at` the last change read before `t`, else the first listing.
    None when the store had no listing before `t`."""
    b = (((rec or {}).get("by_source") or {}).get("ll2")) or {}
    first = _dt(b.get("first_seen"))
    if not first or first >= t:
        return None
    fields, seen = dict(b.get("fields") or {}), [first]
    for ch in sorted((rec or {}).get("changes") or [], key=lambda c: c.get("at") or "", reverse=True):
        at = _dt(ch.get("at"))
        if ch.get("source") != "ll2" or not at:
            continue
        if at >= t:
            for k, v in (ch.get("fields") or {}).items():
                if isinstance(v, list) and len(v) == 2:
                    fields[k] = v[0]
        else:
            seen.append(at)
    return {"fields": fields, "since": _iso(first), "read_at": _iso(max(seen))}


def backfill(doc: dict, store: dict | None, closures: list[dict], flown: dict[str, dict], records: list[dict],
             until: str, now: str) -> list[dict]:
    """Entries for the orbital launches that flew before the record began (`until`) and after the upcoming store began,
    with no entry in `doc` (history/predictions-recovered.json) and no closure tied to them in the launch ledger
    (`closures`): the launches whose notice tie gave nothing and that no stored copy of a run read. Each carries the
    notice tie alone, not made, so the review of a launch with no notice tied (untied.py) runs on it: with the listing
    the store held at liftoff (`listing_at`) when there was one, else `unlisted`. The other keys are left out, since no
    stored copy says what was read."""
    have = {e["id"] for e in doc.get("launches") or []}
    recs = {r["ll2"]: r for r in records or [] if r.get("ll2") and r.get("status") == "launched"}
    by = {(r.get("refs") or {}).get("ll2"): r for r in (store or {}).get("records") or []}
    began = min((b["first_seen"] for r in by.values() for b in [((r.get("by_source") or {}).get("ll2") or {})]
                 if b.get("first_seen")), default=None)
    out = []
    for lid, f in sorted(flown.items(), key=lambda kv: kv[1]["time"]):
        r = recs.get(lid) or {}
        if (not began or not began <= f["time"] < until or "ll2:" + lid in have
                or r.get("kind") != catalog.P.ORBITAL):
            continue
        if any(c.get("ll2") == lid and (c.get("recorded") or "9") < f["time"] for c in closures or []):
            continue
        ls = listing_at(by.get(lid), _dt(f["time"]))
        fl = (ls or {}).get("fields") or {}
        e = {"id": "ll2:" + lid, "label": r.get("label"), "site": r.get("site"), "pad": r.get("pad"),
             "kind": r.get("kind"), "net": fl.get("net"), "net_precision": fl.get("net_precision"),
             "read_at": (ls or {}).get("read_at")}
        if not ls:
            e["unlisted"] = True
        tie = {"made": False, "predicted_at": e["read_at"], "since": (ls or {}).get("since"), "method": None,
               "recovered": BACKFILL_LISTED if ls else BACKFILL_UNLISTED}
        out.append({**e, "readings": {"notice_tie": tie}, "frozen": now, "liftoff": f["time"]})
    return out
