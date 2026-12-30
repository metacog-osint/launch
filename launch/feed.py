"""Launch's contract-v2 feed (tic-feed/2, GeoJSON). Observations, and Launch's own calls as items of kind forecast
(_call_item, launch-1.89), which are always tier routine. Observations are tier routine except one rule: a space operations
TFR the FAA issued within NEW_HOURS is an anomaly against the TFRs in force NEW_HOURS earlier (the rule Cordon used
for these TFRs before it left them to Launch, 14 Nov 2026). Items:
  - each FAA SPACE OPERATIONS TFR in the active list (its polygon);
  - each scheduled launch that coincides with a closure area in time and place, or that GCAT has since dated
    inside the area's window ("grouped"), drawn as the area. Time-only coincidences stay on the page: across
    oceans they are mostly chance (Orbit found one on 13 Nov 2026);
  - each upcoming-launch record in Launch's multi-source schedule (launch/schedule.py `active()`, Ascent move step 3,
    25 Nov 2026), id `launch:upcoming:<record id>` with spaces as hyphens: `launch:upcoming:ll2:<LL2 id>` for a listed
    launch and `launch:upcoming:closure:<notice key>` for a closure with no listing (marked by `measures.evidence`).
    The record keeps its id when a later source joins it, so the item does too. A scheduled time is the provider's
    or press's; a closure record's time is the closure window's opening, not a launch time. A closure's item says which
    earlier launches used its areas and the vehicle they point to, or a plain word and the reason
    (repeats.py, nocall.py).
  - each of Launch's calls on a closure with no listing (closurecalls.py): that no launch flies, and the vehicle if one
    does, ids `launch:call:no-launch:<notice key>` and `launch:call:vehicle:<notice key>`, kind `forecast`, with the
    probability, its likelihood term, a separate confidence and the rule that settles it, as recorded and scored;
  - each launch flown in the last FLOWN_DAYS days (launch-1.4), from Launch's own History record (data/launches.json:
    GCAT's launch list joined with Launch Library 2 and the closure areas kept with the launch), at the pad. Id
    `launch:flown:ll2:<LL2 id>` when Launch Library 2 holds the launch, else `launch:flown:gcat:<GCAT tag>`, so the
    item keeps its id when GCAT lists a launch first seen as provisional (Launch Library 2 reports it flown, GCAT
    has not listed it yet; `measures.provisional`). Launch vehicles only (FLOWN_KINDS): missile tests and combat
    launches are on the History tab, not in the feed;
  - each NOTAM closure in a missile test area (launch-1.39, launch/testareas.py), id `launch:test-area:<number>-<FIR>`,
    drawn as its areas, with what GCAT lists as flown there before. Where the closure lies, never that a test will
    occur;
  - each day's missile launches that Japan or South Korea reported after the fact (launch-1.43, launch/reported.py), for
    7 days, id `launch:reported:<state>-<day>`.
NGA navigational-warning areas are not repeated here; they are in Cordon's feed, which Launch reads them from.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))
from tic_doctrine import CONTRACT, __version__ as KIT_VERSION, geo, likelihood  # noqa: E402

from . import closurecalls, predictions, repeats, reported, testareas  # noqa: E402

SITE = "https://launch.theintelligence.company"
METHOD = "launch-1.91"
LANGUAGE_KEY = "https://github.com/metacog-osint/tic-doctrine/blob/main/docs/language-key.md"
NEW_HOURS = 72  # a space operations TFR issued within this long is new, and new is tier anomaly
FLOWN_DAYS = 7  # a flown launch stays in the feed this long after its launch time
FLOWN_KINDS = ("Orbital", "Suborbital rocket", "Crewed suborbital")  # launch/programs.py KINDS: launch vehicles

SRC_TFR = {"id": "faa-tfr", "publisher": "US Federal Aviation Administration", "title": "Temporary Flight Restrictions",
           "url": "https://tfr.faa.gov/", "licence": "US Government work", "grade": "A1",
           "independence_group": "faa", "source_type": "official"}
SRC_NMS = {"id": "faa-nms", "publisher": "NOTAMs read through the FAA NOTAM Management Service API",
           "title": "NOTAMs (NMS-API); not FAA data as published here, and not authoritative for non-US NOTAMs",
           "url": "https://www.faa.gov/about/initiatives/notam", "licence": "Redistribution allowed (FAA NMS-API terms of service)",
           "grade": "A2", "independence_group": "faa", "source_type": "official"}
SRC_ORBIT = {"id": "orbit-snapshot", "publisher": "Orbit, The Intelligence Company",
             "title": "GCAT launches (Orbit's published snapshot)",
             "url": "https://orbit.theintelligence.company", "licence": "Each item keeps its source's terms",
             "grade": "B2", "independence_group": "orbit", "source_type": "aggregator"}
SRC_LL2 = {"id": "ll2-thespacedevs", "publisher": "The Space Devs (Launch Library 2)",
           "title": "Launch Library 2: upcoming launches", "url": "https://thespacedevs.com/llapi",
           "licence": "Free access stated by The Space Devs; no data licence stated (read 16 Nov 2026)", "grade": "B2",
           "independence_group": "thespacedevs", "source_type": "aggregator"}
SRC_RLL = {"id": "rocketlaunch-live", "publisher": "RocketLaunch.Live",
           "title": "RocketLaunch.Live: the next five launches (free tier). Data by RocketLaunch.Live",
           "url": "https://www.rocketlaunch.live", "licence": "No licence stated; credit asked: \"Data by "
           "RocketLaunch.Live\" (API page read 21 Nov 2026)", "grade": "B3",
           "independence_group": "rocketlaunch-live", "source_type": "aggregator"}
LISTING_SOURCES = {"ll2": "Launch Library 2", "rll": "RocketLaunch.Live"}
SRC_GCAT = {"id": "gcat-mcdowell", "publisher": "Jonathan McDowell (GCAT)",
            "title": "General Catalog of Artificial Space Objects: launch list (recent orbital launches read through "
                     "Orbit's published snapshot)",
            "url": "https://planet4589.org/space/gcat/",
            "licence": "CC BY 4.0. Data from GCAT (J. McDowell, planet4589.org/space/gcat)", "grade": "A2",
            "independence_group": "gcat", "source_type": "registry"}
SRC_CORDON = {"id": "cordon-feed", "publisher": "Cordon, The Intelligence Company",
              "title": "NGA navigational warnings (launch category), windows and hazard as parsed by Cordon",
              "url": "https://cordon.theintelligence.company", "licence": "NGA: US public domain",
              "grade": "A1", "independence_group": "nga", "source_type": "aggregator"}


def _dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _base(generated: str, valid_hours: int = 48) -> dict:
    return {
        "contract": CONTRACT, "program": "launch", "kind": "observation", "tier": "routine", "status": "actual",
        "msg_type": "new", "human_review": "none", "us_person_data": "organizations", "status_class": "reported",
        "product_category": "current", "published_at": generated,
        "valid_until": _iso(_dt(generated) + timedelta(hours=valid_hours)),
        "pmesii_pt": ["military", "infrastructure"], "ascope": ["areas", "capabilities"], "ie_aspect": ["physical"],
        "ncf": ["provide_satellite_access"], "method_version": METHOD,
    }


def _geom(rings: list) -> dict:
    if len(rings) == 1:
        return {"type": "Polygon", "coordinates": [rings[0]]}
    return {"type": "MultiPolygon", "coordinates": [[r] for r in rings]}


def _countries(*codes) -> list[str]:
    return sorted({c for c in codes if c and geo.name(c)})


def _subject(item_id: str) -> str:
    """The item's id as a subject: the contract allows no spaces, and a NOTAM's area key has one."""
    return item_id.replace(" ", "-")


def _window_times(windows: list) -> dict:
    """event_start and event_end: the first window's start to the last window's end, as the notice states them."""
    starts = sorted(_iso(_dt(w["start"])) for w in windows or [] if w.get("start"))
    ends = sorted(_iso(_dt(w["end"])) for w in windows or [] if w.get("end"))
    if not starts:
        return {}
    return {"event_start": starts[0], **({"event_end": ends[-1]} if ends and ends[-1] >= starts[0] else {})}


def _tfr_item(t: dict, generated: str, accessed: str) -> dict:
    d = t.get("detail") or {}
    alt = "; ".join(f"{a.get('name') or 'area'}: {a['lower']} to {a['upper']}" for a in d.get("areas") or [])
    issued = d.get("issued_utc")
    is_new = bool(issued and _dt(issued) >= _dt(generated) - timedelta(hours=NEW_HOURS))
    activity = d.get("activity")
    issued_at = _iso(_dt(issued)) if issued else None
    times = _window_times(d.get("windows")) or ({"event_start": issued_at} if issued_at else {})
    props = {
        **_base(generated),
        "tier": "anomaly" if is_new else "routine",
        "id": f"launch:tfr:{t['id']}",
        "subject_id": _subject(f"launch:tfr:{t['id']}"),
        **times,
        **({"last_change": "new", "last_change_at": min(issued_at, generated)} if issued_at else {"last_change": "none"}),
        "title": (f"FAA space operations TFR FDC {t['id']}" + (f", {activity}" if activity else "")
                  + f": {t.get('description') or ''}").strip(),
        "summary": (f"The FAA lists FDC {t['id']} (space operations, {t.get('facility')}, {t.get('state')}), created "
                    f"{t.get('created')}: {t.get('description')}."
                    + (f" Limits: {alt}." if alt else "")
                    + (" In force " + "; ".join(f"{w['start']} to {w['end']}" for w in d["windows"][:3])
                       + (f" and {len(d['windows']) - 3} more windows" if len(d["windows"]) > 3 else "") + " (UTC)."
                       if d.get("windows") else "")
                    + (" The notice names an amateur rocketry group as its contact: high-power hobby rocketry, not an "
                       "orbital launch closure." if activity else "")
                    + " Not for navigation."),
        "data_as_of": min(accessed, generated),  # a read after the build stamp is dated to it, never past published_at
        "countries": ["US"],
        "requirement_ids": ["LA-PIR-1"],
        "coverage_fraction": 1.0,
        "precision_class": "area",
        "visual": {"type": "map", "url": f"{SITE}/#live"},
        "sources": [{**SRC_TFR, "url": t.get("page") or SRC_TFR["url"], "accessed_at": accessed}],
        "measures": {"notam_id": t["id"], "new": is_new, **({"issued": issued} if issued else {}),
                     **({"activity": activity} if activity else {})},
    }
    if is_new:
        hours = max((_dt(generated) - _dt(issued)).total_seconds() / 3600, 0)
        props["signal"] = {"name": "hours_since_faa_issued", "value": round(hours, 1), "unit": "hours", "tail": "low"}
        props["baseline_ref"] = {"id": "faa-space-ops-tfrs-in-force", "type": "rolling", "version": "1",
                                 "window": f"the space operations TFRs the FAA listed {NEW_HOURS} hours earlier"}
    return {"type": "Feature", "geometry": _geom(t["rings"]), "properties": props}


def _match_item(m: dict, area: dict, generated: str, accessed: str, cordon_at: str | None = None,
                rings: list | None = None, parts: list[str] | None = None) -> dict:
    """One feed item per launch and notice. A notice with lettered areas (NAVAREA XII 836/26 A, B and C) is one item:
    `rings` are all its matched areas and `parts` their letters; `m` is the best-rated part's match."""
    end = _dt(m["window"][1])
    lvl = m["level"]
    what = ("GCAT has since dated launch " + m["grouped_with"]["launch_tag"] + f" ({m['grouped_with']['vehicle']}) "
            "from that site inside the window") if lvl == "grouped" else m["place_basis"]
    props = {
        **_base(generated),
        "id": f"launch:match:{m['launch']}:{m['area']}",
        "subject_id": _subject(f"launch:match:{m['launch']}:{m['area']}"),
        "event_start": _iso(_dt(m["window"][0])),
        "event_end": _iso(end),
        "last_change": "none",   # a coincidence has no source date, and Launch keeps no log of its feed items
        "title": f"Closure area {m['area']}{_parts(parts)} coincides ({lvl}) with scheduled launch {m['launch_name']}",
        "summary": (f"{m['launch_name']} is scheduled for {m['net'][:16].replace('T', ' ')} UTC (Launch Library 2). "
                    f"Closure area {m['area']} ({area.get('source')}) has a window "
                    f"{m['window'][0][11:16]}-{m['window'][1][11:16]} UTC on {m['window'][0][:10]} and lies "
                    f"{m['distance_nm']} NM from the pad on azimuth {m['azimuth']} degrees (implied inclination about "
                    f"{m['inclination_est']} degrees): {what}. A coincidence, not a finding that the area is for "
                    "this launch."),
        "data_as_of": min(accessed, generated),  # a read after the build stamp is dated to it, never past published_at
        "valid_until": _iso(max(end + timedelta(hours=6), _dt(generated) + timedelta(hours=6))),
        "countries": _countries(*(area.get("countries") or [])),
        "requirement_ids": ["LA-PIR-2"],
        "coverage_fraction": 1.0,
        "precision_class": "area",
        "visual": {"type": "map", "url": f"{SITE}/#live"},
        "sources": [{**SRC_LL2, "accessed_at": accessed}]
                   + ([{**SRC_CORDON, "accessed_at": cordon_at or accessed}]
                      if area.get("source") == "cordon-navwarn" else [])
                   + ([{**SRC_NMS, "accessed_at": accessed}] if area.get("source") == "faa-nms" else []),
    }
    if parts and len(parts) > 1:
        props["measures"] = {"parts": parts}
    return {"type": "Feature", "geometry": _geom(rings or [area["ring"]]), "properties": props}


# Launch Library 2's NET precision words as the contract's event_time_precision (Orbit's map, plus the parts of a day,
# where the day is known and the time is not). Second and Minute need none; a closure window's times are exact.
NET_PRECISION = {"Hour": "hour", "Day": "day", "Week": "day", "Month": "month", "Quarter": "month", "Year": "month",
                 "Fiscal Year": "month"}
DAY_PARTS = ("Morning", "Afternoon", "Night")


def _precision(word: str | None) -> str | None:
    word = word or ""
    return NET_PRECISION.get(word) or ("day" if word.startswith(DAY_PARTS) else None)


def _floor(iso: str, precision: str | None) -> str:
    """A time at the start of its period, as the contract's event_time_precision reads it."""
    return {"month": f"{iso[:7]}-01T00:00:00Z", "day": f"{iso[:10]}T00:00:00Z",
            "hour": f"{iso[:13]}:00:00Z"}.get(precision or "", iso)


def _areas_used(reps: list[dict]) -> list[dict]:
    return [{"area": x["area"], "launches": x["n"], "newest": [d["id"] for d in x["launches"][:3]]} for x in reps]


def _upcoming_item(r: dict, generated: str, read_at: str, notice_src: dict, reads: dict | None = None,
                   rec: dict | None = None, rows: dict | None = None) -> dict | None:
    """One record of Launch's upcoming-launch store as a feed item, or None when it has no time. `rec`: the launch's
    History record, for its repeated closure areas and the payload call they give (repeats.py). `rows`: the closures
    with no listing (unlisted.py) by notice key, for the same of a closure, whose call is the vehicle."""
    try:
        net = _iso(_dt(r["net"]))
        end = _iso(_dt(r.get("window_end") or r["net"]))
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    # The sources that list it now (schedule.listed_by); a copy without the field falls back to every source held.
    now_listing = r["listed_by"] if "listed_by" in r else list(r.get("refs") or {})
    listing = [s for s in LISTING_SOURCES if s in now_listing]
    closure = not listing and "closure" in (r.get("sources") or [])
    precision = None if closure else _precision(r.get("net_precision"))
    start, stop = _floor(net, precision), _floor(end, precision)
    when = net[:16].replace("T", " ")
    item_id = _subject(f"launch:{r['id']}")
    lat, lon = r.get("lat"), r.get("lon")
    again = repeats.words(rec) if rec and not closure else ""
    # Every scheduled launch carries its payload call, or why none is made, whether or not it has words.
    pcall = ((rec.get("call") or {}).get("payload_series") or None) if rec and not closure else None
    row = None
    if closure:
        cl = r.get("closure") or {}
        notices = cl.get("notices") or list((r.get("refs") or {}).values())
        srcs = []
        for k in notices:
            # The notice's own lane (launch/unlisted.py rows); NOTAM keys not found there are read through NMS.
            src = SRC_CORDON if notice_src.get(k) == "cordon-navwarn" else SRC_NMS
            if src not in srcs:
                srcs.append(src)
        maybe = cl.get("maybe_listed") or []
        row = next((rows[k] for k in notices if k in (rows or {})), None)
        call = repeats.words_unlisted(row) if row else ""
        geom = cl.get("geometry") or []
        if r.get("location"):
            title = f"Closure with no listed launch near {r.get('location')}: window opens {when} UTC"
            where = (f"Closure notice {', '.join(notices)} has a window {when}-{end[11:16]} UTC near "
                     f"{r.get('location')}, a site with launch history, and no schedule Launch reads lists a launch "
                     "from that site in it."
                     + (f" The window runs over 6 hours, so it is shown only because the area fits the site's history "
                        f"in place ({cl['long']})." if cl.get("long") else ""))
        else:   # unlisted.py: its areas fit no one launch site, so it names none and gives no expected time
            title = f"Closure with no listed launch, site unclear: window opens {when} UTC"
            where = (f"Closure notices {', '.join(notices)} have a window {when}-{end[11:16]} UTC and were issued "
                     "together. Their areas do not all fit a launch from one site"
                     + (": " + "; ".join(f"{g['key']} lies {g['nm']} NM from {g['from']} on a bearing of "
                                         f"{g['bearing']} degrees" for g in geom) if geom else "")
                     + ". No schedule Launch reads lists a launch from "
                     + (" or ".join(dict.fromkeys(g["from"] for g in geom)) or "a site near them") + " in it.")
        summary = (where
                   + (f" The site's own history puts a launch in such a window at about "
                      f"{cl['expect_at'][11:16]} UTC." if cl.get("expect_at") else "")
                   + (f" {len(maybe)} listed launch" + ("es are" if len(maybe) != 1 else " is")
                      + " dated only to a day or month, so not placed in the window." if maybe else "")
                   + (f" {call}" if call else "")
                   + (f" An area of it also lies in a listed missile test area: {row['test_area']['name']}."
                      if row and row.get("test_area") else "")
                   + " Closures are also issued for tests and other activity, and some are cancelled: this says a "
                   "closure exists and no launch is listed for it, not that a launch is coming."
                   + (" Launch's own calls on it are separate items of kind forecast." if row and row.get("launch_call")
                      else ""))
        sources = [{**x, "accessed_at": read_at} for x in srcs]
    else:
        mission_bits = [b for b in (r.get("mission_type"), r.get("orbit_name")) if b and b != "Unknown"]
        status = r.get("status_name") or r.get("status")
        names = " and ".join(LISTING_SOURCES[s] for s in listing) or "A schedule"
        where = ", ".join(x for x in (r.get("pad"), r.get("location")) if x) or "a pad not given"
        title = f"Scheduled launch: {r.get('name')}" + (f" ({r.get('status')})" if r.get("status") else "") + f", {when} UTC"
        summary = (f"{names} list{'s' if len(listing) == 1 else ''} {r.get('name')} for {when} UTC ("
                   + (f"status {status}; " if status else "")
                   + f"NET precision {r.get('net_precision') or 'not given'}) from {where}."
                   + (f" Provider {r.get('provider')}." if r.get("provider") else "")
                   + (f" Mission: {', '.join(mission_bits)}." if mission_bits else "")
                   + (" Data by RocketLaunch.Live." if "rll" in listing else "")
                   + " A scheduled time is the provider's or press's, not Launch's, and often moves."
                   + (f" {again}" if again else ""))
        links, reads = r.get("links") or {}, reads or {}
        sources = []
        for s, src in (("ll2", SRC_LL2), ("rll", SRC_RLL)):
            if s in listing:
                sources.append({**src, "url": links.get(s) or src["url"], "accessed_at": reads.get(s) or read_at})
    point = lat is not None and lon is not None
    props = {
        **_base(generated),
        "id": item_id,
        "subject_id": item_id,
        "event_start": start,
        **({"event_end": stop} if stop > start else {}),
        **({"event_time_precision": precision} if precision else {}),
        # The record is new when Launch first read it; its time changes are counted in measures.net_changes.
        "last_change": "new",
        "last_change_at": min(r.get("first_seen") or generated, generated),
        "title": title,
        "summary": summary,
        "data_as_of": min(read_at, generated),
        "valid_until": _iso(max(_dt(end) + timedelta(hours=6), _dt(generated) + timedelta(hours=6))),
        "countries": _countries(r.get("pad_country"), *(r.get("provider_countries") or []),
                                geo.country_at(lat, lon) if point else None),
        "requirement_ids": ["LA-PIR-3"],
        "coverage_fraction": 1.0,
        "precision_class": "point" if point else "none",
        # A pad on land has no sea area; a sea platform's is the sea it lies in (coarse sea outlines put coastal
        # pads such as Mahia at sea, so land is tested first).
        **({"place_basis": "location",
            "sea_areas": [] if geo.country_at(lat, lon) else [x for x in [geo.sea_at(lat, lon)] if x]}
           if point else {}),
        "visual": {"type": "table", "url": f"{SITE}/#live"},
        "sources": sources,
        "measures": {"record_id": r["id"], "evidence": r.get("evidence") or [],
                     "schedule_sources": r.get("sources") or [],
                     **({"aliases": r["aliases"]} if r.get("aliases") else {}),
                     **({"net_changes": r["net_changes"]} if r.get("net_changes") else {}),
                     # A launch with no repeated area can still have words: its base-rate call or alternatives.
                     **({k: v for k, v in (("repeat_areas", _areas_used((rec.get("live") or {}).get("repeats") or [])),
                                           ("near_areas", [{**u, "iou": x["iou"]} for x in (rec.get("live") or {}).get("near") or []
                                                           for u in _areas_used([x])])) if v}
                        if again else {}),
                     **({"payload_call": pcall} if pcall else {}),
                     **({"repeat_areas": _areas_used(row["repeats"])} if row and row.get("repeats") else {}),
                     **({"vehicle_call": row["call"]["vehicle"]} if row and row.get("call") else {})},
    }
    _space_weather(props, None if closure else rec, "forecast", "swx_forecast")
    geom = {"type": "Point", "coordinates": [lon, lat]} if point else None
    return {"type": "Feature", "geometry": geom, "properties": props}


def _space_weather(props: dict, rec: dict | None, kind: str, key: str | None = None) -> None:
    """Add a record's space weather line (launch/swx.py) to an item: the sentence to the summary and the figures
    to `measures`, under `key` or, for the measured line, beside the item's own (Orbit's names for the Kp at
    launch). The Kp source is credited in the sentence and the feed's attribution, not in `sources`: it says
    nothing about the launch, so it is no second source for it (Orbit's rule for the same figure)."""
    line = (rec or {}).get("swx") or {}
    if line.get("kind") != kind or not line.get("text"):
        return
    figures = {k: v for k, v in line.items() if k not in ("kind", "text")}
    props["summary"] += " " + line["text"]
    if key:
        props["measures"][key] = figures
    else:
        props["measures"].update(figures)


def _call_item(what: str, u: dict, e: dict, areas: list[dict], generated: str, reads: dict) -> dict | None:
    """One of Launch's calls on a closure with no listed launch as a forecast: `what` is "no_launch" or "vehicle", `u` the
    closure's row, `e` its entry in the prediction record. None where Launch gave no figure."""
    x = e["readings"].get(what) or {}
    if not x.get("made"):
        return None
    key, site = e["id"].split(":", 1)[1], e.get("site") or u.get("site")
    opens, ends, by = e["windows"][0][0], e["windows"][-1][1], closurecalls.resolve_by(e)
    near = f"from within {predictions.LISTED_NM:g} NM of {site} inside one of the closure's windows"
    if what == "no_launch":
        words = closurecalls.no_launch(x)
        title = f"Launch's call: no launch from the closure near {site} ({key})"
        basis = "The rate says nothing of this closure's own areas."
        rule = f"True if no launch flew {near} by {predictions.NO_LAUNCH_DAYS} days after the last one closed. Scored by Brier score."
        other = {"hypothesis": f"A launch flies {near}.",
                 "tell_apart": "Launch Library 2 or GCAT lists a launch from there at a time inside a window."}
    else:
        words = closurecalls.vehicle(x) + repeats._odds(x)[1]
        title = f"Launch's call: the vehicle, if a launch flies from the closure near {site} ({key}), is {x['value']}"
        basis = (x.get("why_confidence") or repeats.WHY_CONFIDENCE[x["confidence"]]).rstrip(".")
        basis = basis[0].upper() + basis[1:] + "."
        rule = f"True if the launch that flew {near} used {x['value']}. Not scored if none flew. Scored by Brier score."
        other = {"hypothesis": f"A launch flies {near} on another vehicle.",
                 "tell_apart": "Launch Library 2 or GCAT names another vehicle for that launch."}
    words = words[0].upper() + words[1:]
    before, item_id = x.get("prev") or {}, _subject(f"launch:call:{what.replace('_', '-')}:{key}")
    prior = before.get("p") if before.get("made") else None
    moved = likelihood.change(prior, x["p"])
    if moved == "unchanged" and (prior != x["p"] or before.get("value") != x["value"]):
        moved = "changed"
    keys = set(e.get("notices") or [])
    own = [a for a in areas if (a.get("key") or a.get("id")) in keys and len(a.get("ring") or []) >= 4]
    srcs = [SRC_CORDON if any(a.get("source") == "cordon-navwarn" for a in own) else None,
            SRC_NMS if any(a.get("source") == "faa-nms" for a in own) else None,
            SRC_TFR if any(a.get("source") == "faa-tfr" for a in own) else None, SRC_GCAT]
    pad = e.get("pad")
    since = min(_iso(_dt(x.get("since") or generated)), generated)
    props = {
        **_base(generated),
        "kind": "forecast", "status_class": "assessed", "product_category": "estimative",
        "id": item_id, "subject_id": item_id,
        "event_start": opens, "event_end": ends,
        "last_change": moved, "last_change_at": since,
        "title": title,
        "summary": f"{words} The closure's windows run from {opens[:16].replace('T', ' ')} to "
                   f"{ends[:16].replace('T', ' ')} UTC, and no schedule Launch reads lists a launch in them. A call is a "
                   "forecast and is never an alert.",
        **likelihood.fields(x["p"]),
        "confidence": x["confidence"], "confidence_basis": basis,
        "alternatives": [other],
        "change_from_prior": moved,
        **({"change_reason": "The reading was worked out again from the notices and past launches at a later run."}
           if moved not in ("new", "unchanged") else {}),
        "resolution": {"rule": rule, "source": "Launch Library 2 and GCAT", "resolve_by": by},
        "data_as_of": min(_iso(_dt(x["predicted_at"])), generated),
        "valid_until": by,
        "countries": _countries(geo.country_at(pad[1], pad[0]) if pad else None),
        "requirement_ids": ["LA-PIR-3"],
        "coverage_fraction": 1.0,
        "precision_class": "area" if own else "none",
        "visual": {"type": "map", "url": f"{SITE}/#live"},
        "sources": [{**s, "accessed_at": reads[s["id"]]} for s in srcs if s],
        "measures": {"record_id": e["id"], "notices": sorted(keys), "call": x["value"], "range": [x["lo"], x["hi"]],
                     "right": x["right"], "cases": x["cases"], "method": x.get("method"), "since": since,
                     "fixed": bool(e.get("frozen"))},
    }
    return {"type": "Feature", "geometry": _geom([a["ring"] for a in own]) if own else None, "properties": props}


def _flown_item(r: dict, generated: str, gcat_at: str, ll2_at: str) -> dict | None:
    """One launch flown in the last FLOWN_DAYS days, from its History record (catalog.build_index), or None when it
    is out of range, not a launch vehicle's, or has no time."""
    try:
        t = _iso(_dt(r["time"]))
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    now = _dt(generated)
    if r.get("status") != "launched" or r.get("kind") not in FLOWN_KINDS or not (
            now - timedelta(days=FLOWN_DAYS) <= _dt(t) <= now):
        return None
    tag, ll2_id, prov = r.get("gcat"), r.get("ll2"), bool(r.get("provisional"))
    if not tag and not ll2_id:
        return None
    item_id = _subject(f"launch:flown:ll2:{ll2_id}" if ll2_id else f"launch:flown:gcat:{tag}")
    # GCAT's date-only or uncertain time (Orbit floors these the same way); a provisional record's LL2 NET precision.
    precision = (("day" if r.get("time_basis") == "date" or r.get("time_uncertain") else None) if not prov
                 else _precision(r.get("net_precision")))
    start = _floor(t, precision)
    unsure = precision == "day" and r.get("time_uncertain") and r.get("time_basis") != "date" and not prov
    when = t[:16].replace("T", " ") + " UTC (GCAT marks the time uncertain)" if unsure else {
        "day": t[:10] + " (time not known)", "month": t[:7] + " (day not known)"}.get(
        precision or "", t[:16].replace("T", " ") + " UTC")
    vehicle = r.get("gcat_vehicle") or r.get("vehicle") or "A launch vehicle"
    what = r.get("flight") or r.get("payload") or (r.get("label") or "").split(" | ")[-1] or "a launch"
    site = r.get("site") or "a site not named"
    pad = r.get("pad")
    point = isinstance(pad, list) and len(pad) == 2 and all(isinstance(x, (int, float)) for x in pad)
    lon, lat = (pad if point else (None, None))
    outcome = (r.get("ll2_status") or "").lower() if prov else (r.get("outcome") or "")
    pls = r.get("payloads") or {}
    pl_text = ""
    if pls.get("count"):
        names = ", ".join(pls.get("names") or [])
        more = pls["count"] - len(pls.get("names") or [])
        pl_text = f" GCAT lists {pls['count']} payload{'s' if pls['count'] != 1 else ''}" + (
            f": {names}" + (f" and {more} more" if more > 0 else "") if names else "") + "."
    closures = r.get("closures") or []
    areas = sorted({c.get("area") for c in closures if c.get("area")})
    cl_text = (f" Launch kept {len(areas)} closure area{'s' if len(areas) != 1 else ''} with it ({', '.join(areas[:6])}"
               + (f" and {len(areas) - 6} more" if len(areas) > 6 else "") + "), each a coincidence in time and place "
               "or a notice that names it, not a statement by the issuer." if areas else "")
    prov_text = (f" Launch Library 2 reports it flown ({r.get('ll2_status') or 'status not given'}); GCAT has not "
                 "listed it yet, so the record is provisional and its details may change." if prov else "")
    title = (f"Launch: {vehicle}, {what}, from {site}"
             + ("" if outcome in ("success", "") else f" ({outcome})") + (" (provisional)" if prov else ""))
    summary = (f"{vehicle} launched {what} from {site}"
               + (f" pad {r.get('pad_name') or r['pad_code']}" if r.get("pad_name") or r.get("pad_code") else "") + f" on {when}"
               + (f"; GCAT launch {tag}" if tag else "") + f"; kind {r.get('kind')}"
               + (f", orbit {r['orbit']}" if r.get("orbit") and r["orbit"] != "Not known" else "")
               + (f", outcome {outcome}" if outcome else "") + "." + pl_text + prov_text + cl_text
               + (" The pad's position is the site's, not the pad's own." if r.get("pad_basis") in ("site", "region")
                  else ""))
    sources = ([{**SRC_GCAT, "accessed_at": gcat_at}] if tag else []) + (
        [{**SRC_LL2, "url": r.get("ll2_url") or SRC_LL2["url"], "accessed_at": ll2_at}] if ll2_id else [])
    props = {
        **_base(generated),
        "id": item_id,
        "subject_id": item_id,
        "event_start": start,
        **({"event_time_precision": precision} if precision else {}),
        "last_change": "new",
        "last_change_at": min(t, generated),
        "title": title,
        "summary": summary,
        "data_as_of": min(gcat_at if tag else ll2_at, generated),
        "valid_until": _iso(max(_dt(t) + timedelta(days=FLOWN_DAYS), now + timedelta(hours=6))),
        "countries": _countries(r.get("actor"), *(pls.get("states") or []), geo.country_at(lat, lon) if point else None),
        "requirement_ids": ["LA-PIR-4"],
        "coverage_fraction": 1.0,
        "precision_class": ("point" if r.get("pad_basis") in ("ll2", "chart") else "approximate") if point else "none",
        **({"place_basis": "location",
            "sea_areas": [] if geo.country_at(lat, lon) else [x for x in [geo.sea_at(lat, lon)] if x]}
           if point else {}),
        "visual": {"type": "table", "url": f"{SITE}/#history?sel={quote(r['id'], safe='')}"},
        "sources": sources,
        "measures": {"record_id": r["id"], "provisional": prov, "kind": r.get("kind"),
                     **({"gcat_tag": tag} if tag else {}), **({"ll2_id": ll2_id} if ll2_id else {}),
                     **({"outcome": outcome} if outcome else {}), **({"orbit": r["orbit"]} if r.get("orbit") else {}),
                     "payloads": pls.get("count") or 0, "closure_areas": areas},
    }
    _space_weather(props, r, "measured")
    geom = {"type": "Point", "coordinates": [lon, lat]} if point else None
    return {"type": "Feature", "geometry": geom, "properties": props}


def _test_item(c: dict, generated: str, read_at: str, gcat_at: str | None, listed: list[dict]) -> dict:
    """One NOTAM closure in a missile test area (snapshot `tests.closures`, launch/testareas.py)."""
    item_id = _subject(f"launch:test-area:{c['key']}")
    nation = geo.name(c["state"]) or c["state"]
    host = f", in {geo.name(c['host']) or c['host']}" if c.get("host") else ""
    wins, times = c["windows"], _window_times(c["windows"])
    show = [f"{w['start'][:16].replace('T', ' ')} to "
            + (w["end"][11:16] if w["end"][:10] == w["start"][:10] else w["end"][:16].replace("T", " ")) for w in wins[:3]]
    more = f" and {len(wins) - 3} more windows" if len(wins) > 3 else ""
    limits = f", {c['lower']} to {c['upper']}" if c.get("lower") and c.get("upper") else ""
    p = c.get("precedent")
    pair = c.get("pair") or {}
    issued = _iso(_dt(c["issued"])) if c.get("issued") else None
    props = {
        **_base(generated),
        "id": item_id,
        "subject_id": item_id,
        **times,
        **({"last_change": "new", "last_change_at": min(issued, generated)} if issued else {"last_change": "none"}),
        "title": f"Closure in a missile test area: {c['name']}, {nation}{host} ({c['key']})",
        "summary": (f"NOTAM {c['key']} closes an area whose centre lies in a listed missile test area: {c['name']} "
                    f"({nation}{host}){limits}. Open " + "; ".join(show) + more + " UTC."
                    + (" Its text says missile firing." if c.get("missile_text") else "")
                    + (f" It is in force from {c['start'][:10]} to {c['end'][:10]}, so its dates say little about any "
                       "one event." if c.get("standing") else "")
                    + (f" It closes over the same time as {', '.join(pair['with'])}, in a test area paired with this "
                       "one." if pair.get("with") else "")
                    + (f" GCAT lists {p['text']}." if p else "")
                    + f" {testareas.NOT_A_FORECAST} Not for navigation."),
        "data_as_of": min(read_at, generated),
        "valid_until": _iso(max(_dt(times["event_end"]), _dt(generated) + timedelta(hours=6))),
        "countries": _countries(c["state"], c.get("host"), c.get("issuer")),
        "requirement_ids": ["LA-PIR-5"],
        "coverage_fraction": 1.0,
        "precision_class": "area",
        "ncf": ["transport_by_air"],
        "visual": {"type": "map", "url": f"{SITE}/#live"},
        "sources": [{**SRC_NMS, "accessed_at": read_at}]
                   + ([{**SRC_GCAT, "accessed_at": min(gcat_at, generated)}] if p and gcat_at else []),
        "measures": {"notam_id": c["key"], "test_area": c["area"], "nation": c["state"], "standing": c["standing"],
                     "missile_text": bool(c.get("missile_text")), "windows": len(wins),
                     **({"paired_with": pair["with"]} if pair.get("with") else {}),
                     **({"flights_since": p["since"], "flights": p["n"], "flights_from": p["from"],
                         "flights_into": p["into"]} if p else {})},
    }
    return {"type": "Feature", "geometry": _geom([listed[i]["ring"] for i in c["area_i"]]), "properties": props}


def _reported_item(e: dict, generated: str, read_at: str) -> dict | None:
    """One day's missile launches reported after the fact (snapshot `reported.events`, launch/reported.py)."""
    if e["time_basis"] == "day":
        return None
    item_id = _subject(f"launch:reported:{e['id']}")
    nation = geo.name(e["state"]) or e["state"]
    at = e["time"][:16].replace("T", " ")
    keys = [n["key"] for n in e["notices"]]
    who = list(dict.fromkeys([r["by"] for r in e["reports"]]))
    issuers = sorted({n.get("state") for n in e["notices"]} - {None})
    said = [n["issued"] for n in e["notices"]] or [e["time"]]
    n_text = (f"NOTAM{'s' if len(keys) > 1 else ''} {', '.join(keys)} from "
              f"{' and '.join(geo.name(s) or s for s in issuers) or 'a neighbouring state'} "
              f"{'say' if len(keys) > 1 else 'says'} a missile was launched from {nation}, the first issued "
              f"{said[0][:16].replace('T', ' ')} UTC." if keys else "")
    srcs = [{"id": "jp-mod" if r.get("by_state") == "JP" else "rok-jcs", "publisher": r.get("via") or r["by"],
             "title": f"{r['by']} on the launches of {e['id'][3:]}", "url": r["url"],
             "licence": "No data licence; facts and a link only", "grade": "B2" if r.get("via") else "A2",
             "independence_group": "jp-mod" if r.get("by_state") == "JP" else "rok-jcs",
             "source_type": "press" if r.get("via") else "official", "accessed_at": min(read_at, generated)}
            for r in e["reports"]]
    props = {
        **_base(generated),
        "id": item_id,
        "subject_id": item_id,
        "event_start": e["time"],
        "last_change": "new",
        "last_change_at": min(said[0], generated),
        "title": f"Missile launch reported: {nation}, {at} UTC"
                 + (" (time the first notice was issued)" if e["time_basis"] == "notice" else ""),
        "summary": " ".join(x for x in [*(reported.report_text(r) for r in e["reports"]), n_text,
                                        f"{nation} announces no closure for its missile tests." if e["state"] == "KP" else "",
                                        reported.NOTE] if x),
        "data_as_of": min(read_at, generated),
        "valid_until": _iso(max(_dt(e["time"]) + timedelta(days=reported.FEED_DAYS), _dt(generated) + timedelta(hours=6))),
        "countries": _countries(e["state"], *issuers, *(r.get("by_state") for r in e["reports"])),
        "requirement_ids": ["LA-PIR-5"],
        "coverage_fraction": 1.0,
        "precision_class": "country",
        "ncf": ["transport_by_air"],
        "visual": {"type": "table", "url": f"{SITE}/#live"},
        "sources": srcs + ([{**SRC_NMS, "accessed_at": min(read_at, generated)}] if keys else []),
        "measures": {"state": e["state"], "time_basis": e["time_basis"], "notices": keys, "reported_by": who},
    }
    return {"type": "Feature", "geometry": None, "properties": props}


def _parts(parts: list[str] | None) -> str:
    return f" (areas {', '.join(parts)})" if parts and len(parts) > 1 else ""


LEVEL_RANK = {"grouped": 0, "time and place": 1, "time": 2}


# The lanes that read a source (tools/launch.py LANES); the others in snapshot lanes are Launch's own ledgers.
SOURCE_LANES = ("tfr", "orbit", "cordon", "nms", "schedule", "news", "rll", "swx", "faa_plan")


def feed_health(lanes: dict, generated: str) -> dict:
    """The feed header's health member (contract revision 2.1 F6, required at 2.2): one entry per source lane, from
    the collect step's lane record. A lane read this run is "up" (it answered; Launch does not judge each source's
    data age here), a failed read is "failing" with its error and the time of its last good read, and a lane not
    read yet is "never". A lane carried from the run before (collect --only) keeps that run's read time."""
    out = {}
    for lane in SOURCE_LANES:
        e = lanes.get(lane)
        if not isinstance(e, dict) or not e:
            continue
        status, last_ok = e.get("status"), e.get("fetched_at")
        if status == "ok":
            entry = {"state": "up", "checked_at": last_ok or generated, "last_ok": last_ok}
            if e.get("from_previous"):
                entry["detail"] = "not read this run; the last good copy is used"
        elif status == "failed":
            entry = {"state": "failing", "checked_at": e.get("failed_at") or generated, "last_ok": last_ok,
                     "last_error": str(e.get("error") or "failed")}
        else:
            entry = {"state": "failing" if last_ok else "never", "checked_at": generated, "last_ok": last_ok}
            if e.get("note"):
                entry["detail"] = str(e["note"])
        out[lane] = entry
    return out


def build_feed(snap: dict, launches: list[dict] | None = None, record: dict | None = None) -> dict:
    """The feed from the run's snapshot and, for the flown-launch items, the History list's records
    (catalog.build_index; tools/launch.py build_site passes them). `record`: the prediction record
    (data/predictions.json), for Launch's calls on closures with no listed launch."""
    generated = snap["generated_at"]
    lanes = snap.get("lanes") or {}
    tfr_at = (lanes.get("tfr") or {}).get("fetched_at") or generated
    # Match items cite Launch Library 2 as Launch read it (Ascent step 4, ideas#69), not Orbit's copy.
    sch_at = ((snap.get("schedule") or {}).get("read_at") or (lanes.get("schedule") or {}).get("fetched_at")
              or generated)
    cor_at = (lanes.get("cordon") or {}).get("fetched_at") or generated
    features = [_tfr_item(t, generated, tfr_at) for t in snap.get("tfr") or []]
    listed = snap.get("areas") or []
    areas = {(a.get("key") or a.get("id")): a for a in listed}
    now = _dt(generated)
    # One item per launch and notice: a notice's lettered areas each match on their own (the ledger keeps every ring),
    # but they share the item id, so the feed folds them (24 Nov 2026: 19 items held 14 ids).
    groups: dict[tuple, list[dict]] = {}
    for m in snap.get("matches") or []:
        if m["level"] in ("time and place", "grouped") and _dt(m["window"][1]) >= now - timedelta(hours=24):
            groups.setdefault((m["launch"], m["area"]), []).append(m)
    for ms in groups.values():
        ms.sort(key=lambda m: (LEVEL_RANK.get(m["level"], 3), m["distance_nm"]))
        best = ms[0]
        own = [listed[m["area_i"]] for m in ms if isinstance(m.get("area_i"), int) and m["area_i"] < len(listed)]
        a = (listed[best["area_i"]] if isinstance(best.get("area_i"), int) and best["area_i"] < len(listed)
             else areas.get(best["area"]))
        if a:
            parts = [x.get("label") or "" for x in own]
            features.append(_match_item(best, a, generated, sch_at, cor_at, rings=[x["ring"] for x in own] or None,
                                        parts=sorted(parts) if all(parts) else None))
    sch = snap.get("schedule") or {}
    read_at = sch.get("read_at") or (lanes.get("schedule") or {}).get("fetched_at") or generated
    notice_src = {n["key"]: n.get("source") for u in snap.get("unlisted") or [] for n in u.get("notices") or []
                  if n.get("key")}
    rows = {n["key"]: u for u in snap.get("unlisted") or [] for n in u.get("notices") or [] if n.get("key")}
    by_ll2 = {x["ll2"]: x for x in launches or [] if x.get("status") == "upcoming" and x.get("ll2")}
    for r in sch.get("records") or []:
        item = _upcoming_item(r, generated, read_at, notice_src, sch.get("reads"),
                              by_ll2.get((r.get("refs") or {}).get("ll2")), rows)
        if item:
            features.append(item)
    tests = snap.get("tests") or {}
    nms_at = (lanes.get("nms") or {}).get("fetched_at") or generated
    features.extend(x for e in reported.recent((snap.get("reported") or {}).get("events") or [], _dt(generated),
                                               reported.FEED_DAYS) if (x := _reported_item(e, generated, nms_at)))
    features.extend(_test_item(c, generated, nms_at, tests.get("gcat_at"), listed) for c in tests.get("closures") or [])
    gcat_at = (lanes.get("orbit") or {}).get("fetched_at") or generated
    reads = {"cordon-feed": cor_at, "faa-nms": nms_at, "faa-tfr": tfr_at, "gcat-mcdowell": gcat_at}
    features.extend(x for u, e in closurecalls.pairs(snap, record) for what in ("no_launch", "vehicle")
                    if (x := _call_item(what, u, e, listed, generated, reads)))
    # A provisional record comes from the schedule lane's read (catalog.flown_from_ll2), so it is dated to that read.
    flown = [x for x in (_flown_item(r, generated, gcat_at, read_at) for r in launches or []) if x]
    flown.sort(key=lambda f: f["properties"]["event_start"], reverse=True)
    features.extend(flown)
    return {
        "type": "FeatureCollection", "contract": CONTRACT, "contract_rev": "2.2", "kit": KIT_VERSION,
        "program": "launch", "generated_at": generated,
        "method_version": METHOD,
        "licence": "FAA TFRs and NGA warnings: US Government works. NOTAMs read through the FAA NOTAM Management "
                   "Service API: redistribution allowed under its terms of service. Orbit's items keep their sources' "
                   "terms (GCAT CC BY 4.0). Launch Library 2 (The Space Devs): free access, "
                   "no data licence stated. RocketLaunch.Live: no licence stated; Data by RocketLaunch.Live. "
                   "Space weather levels and forecasts: NOAA Space Weather Prediction Center, US Government work.",
        "attribution": "Launch, The Intelligence Company. FAA TFRs; NOTAMs read through the FAA NOTAM Management "
                       "Service API via Cordon (not FAA data, and not authoritative for notices issued outside the "
                       "United States); NGA navigational warnings via Cordon; Launch Library 2 "
                       "(The Space Devs); Data by RocketLaunch.Live; GCAT (J. McDowell), recent launches read through Orbit; "
                       "space weather: NOAA Space Weather Prediction Center, read from Noisefloor",
        "language_key": LANGUAGE_KEY, "health": feed_health(lanes, generated), "features": features,
    }
