"""The History tab's launch list: Launch's charted notices, GCAT's launch record and Launch Library 2's schedule, joined.

  ledger   every launch GCAT lists since LEDGER_SINCE: orbital, suborbital (sounding rockets, crewed flights,
           atmospheric tests) and military missiles, tests and combat use alike (programs.GCAT_KIND), and missile
           tests alone since MISSILES_SINCE. Backfilled
           from GCAT's own tables (`python tools/launch.py backfill`), then kept current on every run from the 30
           days of GCAT launches in Orbit's snapshot (orbital only: Orbit publishes no others, so suborbital
           launches join when the backfill is run again), so an orbital launch joins the history without anyone
           touching it. A launch Launch Library 2
           reports as flown (status Success, Failure or Partial Failure) joins as "provisional" until GCAT lists it.
           Closure areas a scheduled launch coincided with in time and place are kept with it.
  index    one record per launch or notice for the page: each charted event, joined to its GCAT launch when
           one matches in time and place; each GCAT launch that is not charted; each scheduled launch. Each
           record carries its vehicle, site, programmes, mission type and orbit as read in programs.py, and an
           estimated flight path with the basis of its azimuth.

Flight paths. Every path is estimated one way (the lines on the charted map are an analyst's guesses, not flight
paths, so none is taken as one). Best basis first: the launch's ascent areas (ascent.py says which of its closure
areas those are), the path running through them in order of distance and on at the orbit's heading, checked
against the record's own inclination (CROSS_DEG), turning onto its heading at the farthest area when the line is
more than TURN_DEG off it; else the path a launch from the same site to the same
inclination took through its own areas (borrow_paths()); else the payloads' inclination (GCAT) or the orbit's usual
one (sun-synchronous, a space station), with the direction (north- or south-going) from the pad's closure history;
GTO, GEO and deep-space launches go east (a deep-space payload's inclination is its final orbit's, so it sets
nothing; not from a site in P.NO_EAST, which takes P.DEEP_SPACE_AZ); else the pad's most-used corridor. A scheduled
launch none of these but the corridor serves takes a path from flown history (flown_fallback()): its vehicle's last
launch from the pad, else the corridor, else the bearing flown most from the pad, else the nearest site's; with none of
them it says why (`path_why`). cos i = cos(latitude) x sin(az) holds for a launch without a dog-leg. An estimated path is great circles, not a ground track. A suborbital launch or a missile has no
orbit to infer an azimuth from: its path is the bearing to its farthest closure area (drawn to that area, at any
distance), else none.
"""
from __future__ import annotations

import bisect
import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from statistics import median

from . import ascent as A
from . import asat as ASAT
from . import cones, gcat, history, incbias, notam, overfly, pads, seawarn, stages
from . import nfc as NFC
from . import programs as P
from .live import LONG_WINDOW_MAX_H, WINDOW_MAX_H, coarse as live_coarse, time_match, track_fit as live_track_fit

LEDGER_SINCE = "2012-01-01"
MISSILES_SINCE = "2009-01-01"      # missile tests go back further: the notices read for them do
DEFAULT_PATH_NM = 1500
AREA_NM = 2500        # closure areas farther than this from the pad do not set an azimuth
TURN_DEG = 5          # a straight path through its areas this far off its own inclination's heading at the farthest
                      # area turns onto that heading there (Plesetsk to 64.8 deg: a drop zone at 92 deg, then ~68)
CROSS_DEG = 55        # an areas' bearing this far from both azimuths the record's own inclination allows gives way;
                      # nearer, it is a dog-leg (PSLV 39 deg, Jiuquan and Yellow Sea sun-synchronous 21-50, the Cape's
                      # polar corridor 36) and stands
# A record listed in an orbit class (P.CLASS_INC) whose programme's last CLASS_RUN[0] to CLASS_RUN[1] launches to
# inclinations in CLASS_BAND agree within CLASS_SPREAD_DEG aims at the latest of them in place of the class's typical
# value (class_inc()). OneWeb flies 86.5-87.9 deg and Qianfan 89, both listed as polar: aimed at 97.6 deg, OneWeb L21
# (7 Dec 2026) ended 9.6 deg off. Back-test on flown launches listed by LL2 as SSO or polar since 2024:
# docs/validation/class-inclination.md.
CLASS_RUN = (3, 5)
CLASS_SPREAD_DEG = 2.0
CLASS_BAND = (80.0, 105.0)
MIN_AREA_NM = 50      # closure areas nearer the pad than this (a TFR round the pad) set no azimuth
COARSE_MIN_NM = 150   # ... or than this from a coarse site point (a sea launch's platform is up to ~100 NM from it)
SPREAD_DEG = 15       # areas within this of each other's bearing are one group (one ascent track)
HIGH_ORBITS = ("GTO / GEO", "Deep space / lunar")   # classes whose payloads' inclination is not the launch's
SITE_NM = 60          # a pad belongs to the nearest GCAT site within this distance
MATCH_HOURS = 3       # A charted event and a GCAT launch are one launch within this many hours ...
MATCH_NM = 200        # ... and this far apart (pad to GCAT site), or of the same country
NOPAD_HOURS = 72      # a charted event with no pad: a GCAT launch of its vehicle this long after its window
NOPAD_EARLY_HOURS = 3  # ... or this long before it opens
REGION_RE = re.compile(r"\?$|\bVarious\b|\bMobile\b|(?<!On-)\bSea\b|\bOcean\b|launch location|Launch Area|Barentsovo",
                       re.I)  # a GCAT site that is a region, not a pad ("Mobile launchers in Iran?")
# Launch Library 2's statuses for a launch that has lifted off. "In Flight" and "Deployed" (Payload Deployed) come
# before the final Success: Starship Flight 16 read "Deployed" for hours after its launch on 21 Dec 2026.
LL2_FLOWN = {"Success", "Failure", "Partial Failure", "In Flight", "Deployed"}


def _dt(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dash(v: str | None) -> str:
    v = (v or "").strip()
    return "" if v in ("-", "?") else v


# ---------- the ledger ----------

def _owner_labels(names: dict, recs: list[dict]) -> dict[str, str]:
    """The names of the owner codes the records carry; codes that share a name show their code after it."""
    used = {c for r in recs for o in (r.get("payloads") or {}).get("owners") or [] for c in gcat.owner_codes(o)}
    out = {c: names[c] for c in sorted(used) if c in names}
    shared = Counter(out.values())
    return {c: f"{n} ({c})" if shared[n] > 1 else n for c, n in out.items()}


def _inc_of(payloads: list[dict]) -> float | None:
    """Median inclination of the payloads that have one (GCAT writes 0.00 before an object has elements)."""
    incs = sorted(p["inc"] for p in payloads if p.get("inc") is not None)
    return round(incs[len(incs) // 2], 2) if incs else None


def _payload_summary(pls: list[dict]) -> dict:
    names = []
    for p in pls:
        n = p.get("name") or ""
        if n and n not in names:
            names.append(n)
    return {"count": len(pls), "names": names[:6], "more": max(0, len(names) - 6),
            "owners": sorted({p.get("owner") for p in pls if p.get("owner")}),
            "states": sorted({p.get("state") for p in pls if p.get("state")}),
            "op_orbits": sorted({p.get("op_orbit") for p in pls if p.get("op_orbit") and p.get("op_orbit") != "-"})}


def _gcat_record(tag, when, vehicle_raw, flight, mission, agency, country, outcome, kind, category, site_code,
                 site, pad_name, payloads, inc, now, **extra) -> dict:
    return {**extra, "id": "gcat:" + tag, "source": "gcat", "tag": tag, "time": when.get("time"), "date": when.get("date"),
            "time_uncertain": bool(when.get("uncertain")), "vehicle_raw": vehicle_raw, "flight": flight,
            "mission": mission, "agency": agency, "country": country, "outcome": outcome, "kind": kind,
            "category": category, "site_code": site_code, "site": site, "pad_name": pad_name,
            "payloads": _payload_summary(payloads), "inc": inc, "updated": now}


def from_gcat_tables(launch_rows: list[dict], sat_rows: list[dict], sites: dict, orgs: dict, now: str,
                     since: str = LEDGER_SINCE, missiles_since: str | None = None) -> list[dict]:
    """The backfill: GCAT launch.tsv rows of every kind in programs.GCAT_KIND (orbital, deep space, near-orbital,
    suborbital, crewed suborbital, atmospheric, missile, lofted missile) dated since `since`, and missile tests
    (not combat use) since `missiles_since` when that is earlier, with each launch's
    payloads from the object catalogs (satcat, satcat100k). The launching country is the first launch agency's
    state (GCAT orgs.tsv), else the site's. A site GCAT gives with a "?" is read as that site and marked uncertain;
    a suborbital launch keeps its apogee and range (km, GCAT) and has no inclination; an orbital one its orbit
    reached, `orbit_km` [perigee, apogee] (km, GCAT), when GCAT gives both."""
    pls: dict[str, list] = {}
    for o in sat_rows:
        if (o.get("Type") or "")[:1] != "P":
            continue
        inc = None
        try:
            i, per = float(o.get("Inc") or "x"), float(o.get("Perigee") or "0")
            inc = i if (i > 0 or per > 0) else None
        except ValueError:
            pass
        pls.setdefault(o.get("Launch_Tag", ""), []).append(
            {"name": o.get("Name", ""), "owner": o.get("Owner", ""), "state": o.get("State", ""),
             "op_orbit": o.get("OpOrbit", ""), "inc": inc, "jcat": o.get("JCAT", "")})
    out = []
    for r in launch_rows:
        code = r.get("LaunchCode", "")
        if not code or code[0] not in P.GCAT_KIND:
            continue
        kind = P.GCAT_KIND[code[0]]
        orbital = kind in P.ORBITAL_KINDS
        when = gcat.vague_date(r.get("Launch_Date", ""))
        test = P.launch_kind(kind, r.get("Category")) in (P.MISSILE, P.LOFTED)
        if not when["date"] or when["date"] < (min(since, missiles_since or since) if test else since):
            continue
        tag = r.get("Launch_Tag", "")
        p = sorted(pls.get(tag, []), key=lambda x: x["jcat"])
        inc = _inc_of(p)
        if not orbital:
            inc = None  # a payload's or a lofted test's inclination says nothing about a suborbital launch
        elif inc is None:
            try:
                inc = float(r.get("Inc") or "x")
            except ValueError:
                inc = None
        raw_site = r.get("Launch_Site", "")
        site_code = raw_site.rstrip("?")
        site = sites.get(site_code)
        variant = _dash(r.get("Variant"))
        extra = {}
        if raw_site.endswith("?"):
            extra["site_uncertain"] = True
        if orbital:
            try:
                extra["orbit_km"] = [float(r.get("Perigee") or "x"), float(r.get("Apogee") or "x")]
            except ValueError:
                pass
        if not orbital:
            for col, key in (("Apogee", "apogee_km"), ("Range", "range_km")):
                try:
                    extra[key] = float(r.get(col) or "x")
                except ValueError:
                    pass
        out.append(_gcat_record(
            tag, when, (r.get("LV_Type", "") + (" " + variant if variant else "")).strip(), _dash(r.get("Flight")),
            _dash(r.get("Mission")), r.get("Agency", ""),
            gcat.agency_country(r.get("Agency", ""), orgs) or (site or {}).get("country"),
            {"S": "success", "F": "failure", "U": "unknown", "E": "pad explosion"}.get(code[1:2], code[1:]),
            kind, r.get("Category", ""), site_code, site, _dash(r.get("Launch_Pad")), p, inc, now, **extra))
    return out


def from_orbit(launches: list[dict], now: str) -> list[dict]:
    """GCAT launches as Orbit publishes them (the last 30 days, with their payloads)."""
    out = []
    for g in launches or []:
        if not g.get("launch_tag") or not g.get("date"):
            continue
        pls = g.get("payloads") or []
        launchers = g.get("launchers") or []
        country = (launchers[0].get("country") if launchers else None) or (g.get("site") or {}).get("country")
        veh = (g.get("vehicle") or "") + (" " + g["variant"] if g.get("variant") else "")
        out.append(_gcat_record(
            g["launch_tag"], {"date": g.get("date"), "time": g.get("time"), "uncertain": g.get("time_uncertain")},
            veh.strip(), g.get("flight") or "", g.get("mission") or "", g.get("agency") or "", country,
            g.get("outcome"), g.get("kind") or "orbital", g.get("category") or "", g.get("site_code") or "",
            g.get("site"), g.get("pad") or "", pls, _inc_of(pls), now))
    return out


def _ll2_record(u: dict, now: str, provisional: bool) -> dict:
    return {"id": "ll2:" + u["id"], "source": "ll2", "provisional": provisional, "ll2": u["id"],
            "time": u.get("net"), "net_precision": u.get("net_precision"), "status": u.get("status"),
            "name": u.get("name"), "vehicle_raw": u.get("vehicle"), "mission": u.get("mission"),
            "mission_type": u.get("mission_type"), "orbit": u.get("orbit"), "provider": u.get("provider"),
            "country": (u.get("provider_countries") or [None])[0] or u.get("pad_country"),
            "pad_name": u.get("pad"), "location": u.get("location"), "lat": u.get("lat"), "lon": u.get("lon"),
            "ll2_url": u.get("ll2_url"), "updated": now}


def flown_from_ll2(upcoming: list[dict], now: str) -> list[dict]:
    """Scheduled launches Launch Library 2 marks as flown: provisional records until GCAT lists the launch."""
    return [_ll2_record(u, now, True) for u in upcoming or []
            if u.get("id") and u.get("status") in LL2_FLOWN and u.get("net")]


def closures_from_matches(matches: list[dict], areas: list[dict], now: str) -> list[dict]:
    """Closure areas a scheduled launch coincided with in time and place (or grouped), or in time with the notice's
    text naming its mission (live.named_in, `named_by` "mission"), kept with that launch. A notice
    with several areas stores each ring the match names (`area_i`). The first ring keeps the id older records have,
    `launch|area`; a later ring is `launch|area#<ring tag>`, since a run's area index is not stable between runs.
    `windows`: every window of the notice short enough to hold a launch (live.WINDOW_MAX_H; LONG_WINDOW_MAX_H for a
    match on a long window, which carries `long_window`), with the matched one, so
    a launch that flies on a reserve day the notice lists still finds its window (NAVAREA XII 836, 847 and 857 of
    Nov-Dec 2026 each flew in a later window of the warning)."""
    by_key: dict = {}
    for i, a in enumerate(areas):
        by_key.setdefault(a.get("key") or a.get("id"), []).append(i)
    out = []
    for m in matches or []:
        if m.get("level") not in ("time and place", "grouped") and m.get("named_by") != "mission":
            continue
        rings = by_key.get(m.get("area"))
        if not rings:
            continue
        i = m.get("area_i") if m.get("area_i") in rings else rings[0]
        a = areas[i]
        if not a.get("ring"):
            continue
        cid = f"{m['launch']}|{m['area']}" + ("" if i == rings[0] else f"#{_ring_tag(a['ring'])}")
        wins = [m["window"]] if m.get("window") else []
        max_h = LONG_WINDOW_MAX_H if m.get("long_window") else WINDOW_MAX_H
        for w in a.get("windows") or []:
            s, e = _dt(w.get("start")), _dt(w.get("end"))
            if s and e and e - s <= timedelta(hours=max_h):
                pair = [w["start"], w["end"]]
                if pair not in wins:
                    wins.append(pair)
        out.append({"id": cid, "ll2": m["launch"], "area": m["area"],
                    "source": m.get("area_source"), "level": m["level"], "window": m.get("window"),
                    **({"windows": sorted(wins)} if len(wins) > 1 else {}),
                    **({"named": m["named"]} if m.get("named_by") == "mission" else {}),
                    **({"long_window": True} if m.get("long_window") else {}),
                    "ring": a["ring"], "azimuth": m.get("azimuth"), "distance_nm": m.get("distance_nm"),
                    "recorded": now})
    return out


def _ring_tag(ring: list) -> str:
    """A short name for one ring that is the same in every run."""
    pts = [[round(x, 4) for x in p[:2]] for p in ring or []]
    return hashlib.sha256(json.dumps(pts, separators=(",", ":")).encode()).hexdigest()[:8]


def _closure_windows(c: dict) -> list:
    """Every window recorded for a stored closure."""
    return c.get("windows") or ([c["window"]] if c.get("window") else [])


def _keep_closure(store: dict, key, c: dict) -> None:
    """The first reading of a closure stands and a later reading adds any window it lacks, so a launch that slips into
    another window of the same notice still finds that window."""
    old = store.get(key)
    if old is None:
        store[key] = c
        return
    seen = _closure_windows(old)
    more = [w for w in _closure_windows(c) if w not in seen]
    if more:
        store[key] = {**old, "windows": sorted(seen + more)}


def closures_holding(cl: list[dict], time: str | None, precision: str | None = None) -> list[dict]:
    """The stored closures that are still this launch's: a window holds its time by live.match()'s rule, and `window`
    is set to that one. The rest stay in the ledger and are left off the record (a slipped launch's old closures).
    A time known only to the day takes a window within 24 h of it. A listing known only to the week or coarser
    (live.coarse()) has a placeholder for a date, and keeps only the closures whose notice names its mission. With no time
    or an unreadable window, nothing can be tested and the closure stays."""
    if live_coarse(precision):
        return [c for c in cl if c.get("named")]
    t = _dt(time)
    if not t or (precision not in LIVE_NET_PRECISE and precision != "Day"):
        return list(cl)
    out = []
    for c in cl:
        wins = _closure_windows(c)
        spans = [(w, _dt(w[0]), _dt(w[1])) for w in wins if len(w) >= 2]
        if not wins or len(spans) < len(wins) or any(s is None or e is None for _, s, e in spans):
            out.append(c)
            continue
        if precision == "Day":
            hit = next((w for w, s, e in spans if s - timedelta(hours=24) <= t <= e + timedelta(hours=24)), None)
        else:
            max_h = LONG_WINDOW_MAX_H if c.get("long_window") else WINDOW_MAX_H
            hit = next((w for w, s, e in spans if time_match(t, [(s, e)], max_h)), None)
        if hit:
            out.append({**c, "window": hit})
    return out


def merge(*ledgers: dict | None) -> dict:
    """Union of ledgers by record id; where both hold a record the later `updated` wins. Nothing is dropped. A site
    keeps the first ledger's reading (the committed backfill, from GCAT's sites table with Launch's current names and
    region flags); a later ledger adds sites it lacks and fields its reading lacks."""
    launches, closures, sites, since, missiles = {}, {}, {}, LEDGER_SINCE, None
    for lg in ledgers:
        if not lg:
            continue
        since = min(since, lg.get("since") or since)
        missiles = min((x for x in (missiles, lg.get("missiles_since")) if x), default=None)
        for code, st in (lg.get("sites") or {}).items():
            sites[code] = {**st, **sites[code]} if code in sites else st
        for r in lg.get("launches") or []:
            old = launches.get(r["id"])
            if old is None:
                launches[r["id"]] = r
                continue
            new, base = (r, old) if (r.get("updated") or "") >= (old.get("updated") or "") else (old, r)
            # The newer reading wins field by field; a field it lacks (Orbit's copy has no inclination) is kept.
            launches[r["id"]] = {**base, **{k: v for k, v in new.items() if v not in (None, "", [], {})}}
        for c in lg.get("closures") or []:
            _keep_closure(closures, c["id"], c)
    rows = sorted(launches.values(), key=lambda r: (r.get("time") or r.get("date") or "", r["id"]))
    return {"version": 1, "since": since, **({"missiles_since": missiles} if missiles else {}), "launches": rows, "closures": sorted(closures.values(), key=lambda c: c["id"]),
            "sites": dict(sorted(sites.items()))}


# ---------- sites ----------

def apply_site_fixes(launches: list[dict], sites: dict, fixes: list[dict] | None) -> tuple[list[dict], dict]:
    """history/site_fixes.json: a GCAT launch whose site the launching state's own report contradicts takes the
    reported site. A fix applies only while GCAT still gives the site it names; otherwise it is listed as stale.
    Returns the launches (fixed ones copied, never changed in place) and {"applied": [...], "stale": [...]}."""
    by_tag = {f["tag"]: f for f in fixes or []}
    done: dict = {"applied": [], "stale": []}
    out = []
    for g in launches:
        f = by_tag.get(g.get("tag")) if g.get("source") == "gcat" else None
        if f is None:
            out.append(g)
            continue
        to = sites.get(f["site_code"])
        if g.get("site_code") != f["gcat_site_code"] or not to:
            done["stale"].append(f["tag"])
            out.append(g)
            continue
        was = (sites.get(g.get("site_code") or "") or {}).get("name") or (g.get("site") or {}).get("name")
        out.append(dict(g, site_code=f["site_code"], pad_name="",
                        site={k: to.get(k) for k in ("lat", "lon", "country")} | {"name": to.get("gcat_name") or to["name"]},
                        site_fix={"gcat_site": was, "gcat_pad": f.get("gcat_pad") or g.get("pad_name") or None,
                                  "publisher": f["source"]["publisher"], "url": f["source"]["url"],
                                  "date": f["source"].get("date")}))
        done["applied"].append(f["tag"])
    return out, done


def site_table(gcat_sites: dict, used_codes) -> dict:
    """GCAT sites that launches use, keyed by code: {name (Launch's), gcat_name, lat, lon, country}."""
    out = {}
    for code in sorted(set(used_codes)):
        s = gcat_sites.get(code)
        if s and s.get("lat") is not None:
            out[code] = {"name": P.site_name(s.get("name")) or code, "gcat_name": s.get("full_name") or s.get("name"),
                         "lat": s["lat"], "lon": s["lon"], "country": s.get("country")}
            if REGION_RE.search(s.get("full_name") or ""):
                out[code]["region"] = True
    return out


def nearest_site(lat: float, lon: float, sites: dict, within_nm: float = SITE_NM, place: str | None = None) -> str | None:
    """The nearest site within `within_nm`. GCAT's site positions are coarse, so where a place name is given
    (Launch Library 2's "Cape Canaveral SFS, FL, USA") a site within range that it names wins."""
    near = []
    for s in sites.values():
        d = notam.haversine_nm(lat, lon, s["lat"], s["lon"])
        if d <= within_nm:
            near.append((d, s["name"]))
    if place:
        pl = place.lower()
        named = []
        for d, name in near:
            hits = [a for a in [name.split(" (")[0].lower()] + P.SITE_ALIASES.get(name, []) if a in pl]
            if hits:
                named.append((-max(len(a) for a in hits), d, name))  # the most specific name wins
        if named:
            return min(named)[2]
    return min(near)[1] if near else None


# ---------- azimuths and paths ----------

GROUND_KM = 400                      # orbit height for the heading over the ground (site_src/track.js MODEL, LEO)
_MU, _R_KM, _W_E = 398600.4418, 6371.0088, 7.2921159e-5   # km^3/s^2, km, rad/s (as track.js)


def ground_heading(lat: float, az: float, km: float = GROUND_KM) -> float:
    """The heading over the ground of an orbit `km` up whose heading in space is `az` at latitude `lat`: the
    ground's own eastward speed there is taken off. The inverse of track.js spaceHeading(). From Taiyuan's stage-2
    area (14.8 N) an orbit of 97.5 deg heads 187.8 in space and 191.3 over the ground."""
    v = math.sqrt(_MU / (_R_KM + km))
    e = _W_E * (_R_KM + km) * math.cos(math.radians(lat))
    b = math.radians(az)
    return math.degrees(math.atan2(v * math.sin(b) - e, v * math.cos(b))) % 360


def branches(lat: float, inc: float) -> tuple[list[float], bool]:
    """The two headings over the ground (degrees from north) that reach inclination `inc` from latitude `lat`, and
    whether the inclination is reachable directly (inc >= |lat| for prograde). Unreachable: due east (or west).
    cos i = cos(lat) sin(az) gives the heading in space; a path is drawn over a turning Earth, so each is turned
    into the heading over the ground (ground_heading(), as the onward track in track.js reads it back)."""
    c = math.cos(math.radians(inc)) / max(1e-9, math.cos(math.radians(lat)))
    if c > 1:
        return [90.0], False
    if c < -1:
        return [270.0], False
    a = math.degrees(math.asin(c))
    return sorted({round(ground_heading(lat, a % 360), 1), round(ground_heading(lat, (180 - a) % 360), 1)}), True


def _adiff(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def _band_support(az: float, bands: list[dict]) -> float:
    return sum(b["events"] * math.exp(-(_adiff(az, (b["from"] + b["to"]) / 2) / 10) ** 2) for b in bands or [])


ASSUMED = "north-going assumed (no closure history to choose by)"


def choose(options: list[float], bands: list[dict], site: str | None, polar: bool = False) -> tuple[float, str]:
    """Pick the azimuth the pad's closure history supports; else, for a polar or sun-synchronous orbit, the
    site's usual direction; else north-going (assumed, and said so)."""
    if len(options) == 1:
        return options[0], "the only direction"
    scored = sorted(((_band_support(o, bands), o) for o in options), reverse=True)
    if scored[0][0] >= 0.5 and scored[0][0] > scored[1][0] * 1.5:
        return scored[0][1], "direction from the site's closure history"
    want, why = P.SITE_DIRECTION.get(site or ""), "as launches from this site go"
    if not want and polar:
        want, why = P.POLAR_DIRECTION.get(site or ""), "as polar launches from this site go"
    if want in ("N", "S"):
        pick = min(options, key=lambda o: _adiff(o, 0 if want == "N" else 180))
        return pick, ("south" if want == "S" else "north") + "-going, " + why
    return min(options, key=lambda o: _adiff(o, 0)), ASSUMED


def site_bands(corridors: list[dict], sites: dict) -> dict[str, list[dict]]:
    """Closure-history azimuth bands from patterns.json, summed per launch site."""
    out: dict[str, dict] = {}
    for c in corridors or []:
        name = nearest_site(c["pad"][1], c["pad"][0], sites)
        if not name:
            continue
        acc = out.setdefault(name, {})
        for b in c["bands"]:
            x = acc.setdefault(b["from"], {"from": b["from"], "to": b["to"], "events": 0,
                                           "downrange_nm": list(b["downrange_nm"])})
            x["events"] += b["events"]
            x["downrange_nm"] = [min(x["downrange_nm"][0], b["downrange_nm"][0]),
                                 max(x["downrange_nm"][1], b["downrange_nm"][1])]
    return {k: sorted(v.values(), key=lambda b: b["from"]) for k, v in out.items()}


def farthest_nm(pad, areas: list[dict] | None) -> int | None:
    """Distance from the pad to the record's farthest closure area (its centroid), NM; None without both."""
    d = [a["downrange_nm"] for a in (areas or []) if a.get("downrange_nm") is not None]
    return round(max(d)) if pad and d else None


def orient_paths(e: dict, sites: dict) -> dict:
    """A charted event with its lines running from the pad outward. The lines are an analyst's guesses, not flight
    paths, and are never drawn; but the import takes the first point of the first line as the event's pad, and some
    were drawn from the far end back to the pad: a line whose last point is a launch site (within SITE_NM) and whose
    first is not is turned round, and a pad at no site becomes the first line's start that is. The pad sets where a
    charted event joins by place and a notice set's distances. Lines starting at no site (air and sea launches,
    drop-zone legs) are left as drawn."""
    paths = e.get("paths") or []
    if not paths or not sites:
        return e
    at_site = lambda q: nearest_site(q[1], q[0], sites) is not None
    out = [list(reversed(ln)) if (not at_site(ln[0]) and at_site(ln[-1])) else ln for ln in paths]
    pad = e.get("pad") if (e.get("pad") and at_site(e["pad"])) else next((ln[0] for ln in out if at_site(ln[0])), e.get("pad"))
    if out == paths and pad == e.get("pad"):
        return e
    return dict(e, paths=out, pad=pad)


def charted_pads(events: list[dict], sites: dict, reviewed: list[dict] | None = None) -> int:
    """Each charted event's pad set to the launch site its line touches, in place, and its areas' azimuth, distance and
    implied inclination taken from there: the import reads them from the line's first point, which for 44 events was
    the far end or a later leg's start (LM-8A, 4 Aug 2026: 871 NM off, azimuth 325.3 for 143). In order: the pad a
    review gives (`reviewed`, history/chart_reviews.json `pads`, by charted name), the end of its line at a site
    (orient_paths()), else the one site pad of the events charted for the same state at the same time. A line that none
    of them places keeps its first point (an air or sea launch). The lines stay as drawn. Returns how many pads moved."""
    given = {r["label"]: r["pad"] for r in reviewed or []}
    at_site = lambda p: nearest_site(p[1], p[0], sites) is not None  # noqa: E731
    timed = lambda e: e.get("kind") in ("launch", "unknown") and e.get("time") and e.get("time_basis") == "time"  # noqa: E731
    pads = {id(e): given.get(e.get("label")) or orient_paths(e, sites).get("pad") for e in events}
    same: dict[tuple, dict] = {}
    for e in events:
        p = pads[id(e)]
        if timed(e) and p and at_site(p):
            same.setdefault((e["time"], e.get("actor")), {}).setdefault(nearest_site(p[1], p[0], sites), p)
    moved = 0
    for e in events:
        p = pads[id(e)]
        if p and timed(e) and not at_site(p):
            near = same.get((e["time"], e.get("actor"))) or {}
            p = next(iter(near.values())) if len(near) == 1 else p
        if not p or p == e.get("pad"):
            continue
        e["pad"], moved = p, moved + 1
        for a in e.get("areas") or []:
            if a.get("centroid"):
                lo, la = a["centroid"]
                a["azimuth"] = round(history.bearing(p[1], p[0], la, lo), 1)
                a["downrange_nm"] = round(notam.haversine_nm(p[1], p[0], la, lo), 1)
                a["inclination_est"] = history.inclination(p[1], a["azimuth"])
    return moved


def coarse_site(r: dict) -> bool:
    """A record whose GCAT site is a coarse point: a region, a sea launch, an air launch (GCAT gives the airfield)."""
    return r.get("pad_basis") in ("region", "chart") or "(sea launch)" in (r.get("site") or "") or P.air_launch(r.get("vehicle"))


def main_area(near: list[dict]) -> dict:
    """The area that sets an azimuth: the farthest of the largest group of areas within SPREAD_DEG of one bearing (a
    tie goes to the group reaching farther). A launch's ascent areas lie along one track; a notice joined by its
    window alone (Joey0609's, an archived NGA warning) can be another event's and bear anywhere (LM-3B ChinaSat-6E,
    9 Nov 2023: four areas at 98-99 deg, an NGA warning at 237)."""
    def group(x):
        return [y for y in near if _adiff(x["azimuth"], y["azimuth"]) <= SPREAD_DEG]
    best = max(near, key=lambda x: (len(group(x)), max(y["downrange_nm"] for y in group(x))))
    return max(group(best), key=lambda y: y["downrange_nm"])


BORROW_INC_DEG = 1.0   # a path from the inclination alone takes the path of a launch from the same site within this


def borrow_paths(recs: list[dict], world=None) -> int:
    """A path set by the inclination alone (no closure areas, or its own set aside) takes the path of the launch
    from the same site to the same inclination (within BORROW_INC_DEG, the same direction) whose own closure areas
    (two or more) set its path, nearest in time, drawn to at least DEFAULT_PATH_NM: that site's practice, dog-legs included, rather than the textbook azimuth
    (Starlink at 53 deg from Vandenberg runs south-east along the coast, not across Baja). Pops the internal keys.
    Returns how many paths were borrowed."""
    donors: dict[str, list[dict]] = {}
    for r in recs:
        p = r.get("path")
        if (p and p.get("_by") == "areas" and p.get("_n", 0) >= 2 and r.get("status") == "launched" and p.get("_inc")
                and r.get("site")):
            donors.setdefault(r["site"], []).append(r)
    n = 0
    for r in recs:
        p = r.get("path")
        if not (p and p.get("_by") == "inc" and p.get("_inc") and r.get("site") and r.get("pad")):
            continue
        cands = []
        for d in donors.get(r["site"], []):
            dp = d["path"]
            if d is r or abs(dp["_inc"] - p["_inc"]) > BORROW_INC_DEG or not d.get("pad"):
                continue
            first = (history.bearing(d["pad"][1], d["pad"][0], dp["via"][0][1], dp["via"][0][0])
                     if dp.get("via") else dp["az"])
            if _adiff(first, p["az"]) > 60 or notam.haversine_nm(r["pad"][1], r["pad"][0], d["pad"][1], d["pad"][0]) > 30:
                continue
            h = _hours_apart(r.get("time"), d.get("time"))
            cands.append((h if h is not None else 1e9, d))
        if not cands:
            continue
        d = min(cands, key=lambda c: c[0])[1]
        dp = d["path"]
        i = p["basis"].find("; its closure areas")
        why = p["basis"][i + 2:] if i >= 0 else ""
        own = "its own closure areas set aside" if why else "no closure areas of its own"
        r["path"] = {k: v for k, v in dp.items() if k in ("kind", "az", "nm", "via")}
        r["path"]["nm"] = max(dp["nm"], DEFAULT_PATH_NM)
        r["path"]["basis"] = (f"the path of the {d.get('vehicle') or 'launch'} of {(d.get('time') or '')[:10]} "
                              f"({d['id']}) from this site to {dp['_inc']:g}°, set by its closure areas ({own})"
                              + (f": {why}" if why else ""))
        r["path"]["borrowed"] = d["id"]
        if world is not None:
            over = overfly.overflight(world, r)
            if over is not None:
                r["over"] = over
            else:
                r.pop("over", None)
        n += 1
    for r in recs:
        for k in ("_by", "_inc", "_n"):
            (r.get("path") or {}).pop(k, None)
    return n


def kept_first_az(pad, pts: list[list[float]]) -> float:
    """The bearing from the pad to the nearest ascent point."""
    return round(history.bearing(pad[1], pad[0], pts[0][1], pts[0][0]), 1)


def class_hist(items) -> dict[str, list[tuple[str, float]]]:
    """Programme -> [(time, inclination)] in time order, from (programmes, time, inclination) of flown orbital
    launches, kept only for inclinations in CLASS_BAND (a constellation's polar shells, not its others)."""
    out: dict[str, list] = {}
    for progs, t, inc in items:
        if t and inc and CLASS_BAND[0] <= inc <= CLASS_BAND[1]:
            for p in progs or []:
                out.setdefault(p, []).append((t, inc))
    for v in out.values():
        v.sort()
    return out


def class_inc(hist: dict, progs, before: str | None) -> tuple[float, str] | None:
    """(inclination, what it is) for a record listed in an orbit class with no inclination of its own: the latest of
    its programme's last CLASS_RUN launches before `before`, when at least CLASS_RUN[0] of them agree within
    CLASS_SPREAD_DEG (class_hist()). None when no programme's do."""
    for p in progs or []:
        prior = [x for x in hist.get(p, []) if x[0] < (before or "9999")][-CLASS_RUN[1]:]
        if len(prior) >= CLASS_RUN[0] and max(i for _, i in prior) - min(i for _, i in prior) <= CLASS_SPREAD_DEG:
            return prior[-1][1], (f"inclination {prior[-1][1]:g}° (the last {len(prior)} {p} launches to a polar "
                                  f"orbit agree within {CLASS_SPREAD_DEG:g}°, GCAT; the listing gives only the orbit "
                                  "class)")
    return None


def _target_inc(inc, inc_note, orbit_code, orbit, cls=None) -> tuple[float | None, str | None, bool]:
    """The inclination a path is aimed at, what it is, and whether it is the record's own (its payloads', its
    station's or its orbit class's, or for a class its programme's agreeing recent launches' (`cls`, class_inc());
    not one borrowed from an earlier launch)."""
    if inc is not None and inc > 0:
        return inc, inc_note or f"payload inclination {inc:g}° (GCAT)", inc_note is None
    if orbit_code in P.STATION_INC:
        return P.STATION_INC[orbit_code], f"space station inclination {P.STATION_INC[orbit_code]:g}°", True
    if orbit in P.CLASS_INC and cls:
        return cls[0], cls[1], True
    if orbit in P.CLASS_INC:
        return P.CLASS_INC[orbit], f"sun-synchronous inclination, about {P.CLASS_INC[orbit]:g}°", True
    return None, None, False


def _assumed_off(inc, off: float) -> str:
    """What a path's basis adds when the inclination it turns onto is assumed (no payload inclination is known) and
    lies more than TURN_DEG off the line of the launch's own closure areas."""
    if inc is not None and inc > 0:
        return ""
    return (f"; no payload inclination is known, and the areas' own line lies {off:.0f}° off the orbit assumed, so "
            "the heading beyond the areas is unclear")


def _going_north(pad, az: float, inc: float, site: str | None) -> bool | None:
    """Whether a launch leaving the pad on bearing `az` is on the north-going branch of an orbit of inclination `inc`:
    the branch whose azimuth from the pad is nearer, or, when the two are within 10 deg of each other, the way the
    site's launches go (P.SITE_DIRECTION). None when the inclination has one branch from there."""
    opts, direct = branches(pad[1], inc)
    if not direct or len(opts) < 2:
        return None
    d = [_adiff(o, az) for o in opts]
    way = P.SITE_DIRECTION.get(site or "")
    if abs(d[0] - d[1]) < 10 and way:
        return way == "N"
    return math.cos(math.radians(opts[0] if d[0] <= d[1] else opts[1])) > 0


def infer_path(pad, site: str | None, bands: list[dict], *, areas=None, inc=None, inc_note=None,
               orbit_code=None, orbit=None, suborbital=False, coarse=False, time=None, others=None,
               used: list | None = None, orbit_km=None, cls_inc=None) -> dict | None:
    """{kind, az, nm, basis} for a record, or None; kind is always "estimated". `areas`: [{azimuth, downrange_nm}],
    optionally with centroid, tie, notice, windows and schedule (`ascent.select()`). A path through its closure
    areas that bends (`ascent.bends()`) has `via` ([[lon, lat]], the ascent areas in order of distance) and runs on
    from the last of them on `az`, `nm` in all; so does an estimated south-going path from a site in
    P.POLAR_CORRIDOR (its turn point). `time`: the launch time (UTC), for the areas' windows; None for a launch known
    only to the day. `inc_note` says where an inclination came from when it is not the record's own payloads. A
    suborbital launch (`suborbital`) takes the bearing to its farthest closure area at any distance (its impact or
    recovery area), drawn to that area, and nothing else: no orbit sets its azimuth and the site's corridors are its
    orbital ones. The areas' overall bearing is checked against the record's own inclination: when it is more than
    CROSS_DEG from both azimuths that inclination allows, the areas give way (Shenzhou-20 from Jiuquan: 162 deg to an
    area, ~97 for the station). `coarse`: the pad is a coarse site point (a region, a sea launch), so nearer areas
    than COARSE_MIN_NM count for nothing. `others`: a list that gains the areas set aside as another event's
    (ascent.select()). `used`: a list that gains the areas a path was drawn through (live_paths()). An internal `_by`
    key ("areas", "inc", ...) is popped by build_index, and so are `_pts` (the area points within AREA_NM, for
    analog_far()) and `_aside` on a path through areas. `orbit_km`: GCAT's [perigee, apogee] for the launch, for the
    later-pass test (ascent.Orbit). `cls_inc`: class_inc() for a record listed in an orbit class. An area may carry
    `onward_inc` (live_paths(): the inclination its bearing gives, corrected on the site's past launches): when the record has no inclination of its own, a path that bends
    runs on from its farthest area on that inclination's heading there, in place of the last leg's."""
    if not pad:
        return None
    ar = [x for x in (areas or []) if x.get("azimuth") is not None and x.get("downrange_nm")]
    if suborbital:
        if not ar:
            return None
        far = max(ar, key=lambda x: x["downrange_nm"])
        if used is not None:
            used.append(far)
        return {"kind": "estimated", "az": far["azimuth"], "nm": round(far["downrange_nm"]),
                "basis": "bearing from the pad to its farthest closure area, drawn to it (a suborbital flight)"}
    target, what, own = _target_inc(inc, inc_note, orbit_code, orbit, cls_inc)
    lo_nm = COARSE_MIN_NM if coarse else MIN_AREA_NM
    near = [x for x in ar if lo_nm <= x["downrange_nm"] <= AREA_NM]
    beyond = [x for x in ar if x["downrange_nm"] > AREA_NM]
    opts, direct = branches(pad[1], target) if target is not None else (None, False)
    kept, aside = A.select(pad, near, beyond, time=time, inc=target, own=own, area_nm=AREA_NM, spread=SPREAD_DEG,
                           branch_az=opts if (own and direct) else None, others=others, orbit_km=orbit_km)
    set_aside = "; set aside: " + ", ".join(f"{n} {A.WHY[k]}" for k, n in aside.items()) if aside else ""
    gave_way = None
    if kept:
        far = max(kept, key=lambda x: x["downrange_nm"])
        az = far["azimuth"]
        if own and direct and min(_adiff(o, az) for o in opts) > CROSS_DEG:
            gave_way = (f"; its closure areas' bearing ({az:g}°) is {min(_adiff(o, az) for o in opts):.0f}° off both "
                        "azimuths that inclination allows: more than a dog-leg, so taken as areas off the ascent track")
        else:
            if used is not None:
                used.extend(kept)
            pts, off_line = A.route(pad, A.points(pad, kept))
            n_areas = len(kept)
            read_pts = A.route(pad, A.points(pad, [x for x in kept if x["downrange_nm"] <= AREA_NM]))[0]
            if off_line:
                set_aside += (f"; {off_line} area point{'' if off_line == 1 else 's'} not drawn through (the path "
                              f"would turn more than {A.MAX_TURN_DEG}° there: areas side by side, not a dog-leg)")
            if A.bends(pad, pts) and A.zigzag(pad, pts):
                set_aside += (f"; {len(pts) - 1} nearer area points drawn as one line to the farthest (they lie "
                              f"both sides of it, more than {A.ZIGZAG_NM} NM each: drop zones side by side, not a "
                              "dog-leg)")
                pts = pts[-1:]
            if A.bends(pad, pts):
                done = A.legs_nm(pad, pts)
                tail = max(100.0, 0.15 * far["downrange_nm"])
                leg = A.final_bearing(([pad] + pts)[-2], pts[-1])
                head, how = leg, "the last leg's heading"
                est = far.get("onward_inc") if target is None else None
                if own and target is not None:
                    t_opts, t_direct = branches(pts[-1][1], target)
                    best = min(t_opts, key=lambda o: _adiff(o, leg))
                    if t_direct and _adiff(best, leg) <= 45:
                        head, how = best, f"the heading of {what} there"
                        if _adiff(best, leg) > TURN_DEG:
                            how += _assumed_off(inc, _adiff(best, leg))
                elif est is not None:
                    # No inclination of the record's own (an upcoming launch with an unlisted payload): the farthest
                    # area's own reading sets the heading. Taiyuan, 11 Dec 2026: the last leg arrived on 181 deg,
                    # the stage-2 area's reading of 97.5 deg gives 188 there, the turn back west.
                    t_opts, t_direct = branches(pts[-1][1], est)
                    best = min(t_opts, key=lambda o: _adiff(o, leg))
                    if t_direct and _adiff(best, leg) <= 45:
                        head, how = best, (f"the heading there of the inclination that area's bearing gives, about "
                                           f"{est:g}° (corrected on past launches from the site; no payload "
                                           "inclination is known)")
                if _adiff(head, kept_first_az(pad, pts)) > A.REVERSE_DEG:
                    head, how = leg, "the last leg's heading"   # the onward heading never turns the line back
                dists = sorted(round(x["downrange_nm"]) for x in kept)
                return {"kind": "estimated", "az": round(head, 1), "nm": round(done + tail), "via": pts, "_by": "areas",
                        "_n": n_areas, "_pts": read_pts, "_aside": set_aside,
                        "basis": f"through its closure areas in order of distance ({n_areas} area"
                                 f"{'' if n_areas == 1 else 's'}, {dists[0]:,}-{dists[-1]:,} NM out; the bearing from the pad "
                                 f"goes from {kept_first_az(pad, pts):g}° to {az:g}°, so the path bends: a dog-leg), "
                                 f"then on {how}"
                                 + set_aside}
            many = len({round(x["azimuth"]) for x in kept}) > 1
            # A straight line is drawn to the farthest area point (the centre of the farthest areas grouped as one,
            # ascent.points()), the point the bend test measured against, not to the single farthest area: on
            # 4 Aug 2022 (LM-4B, Taiyuan) six far areas group at 184.2 deg, the farthest lies at 182.7, and a line on
            # 182.7 passed 35 NM from the near areas the test had found within 25 NM of the line.
            line_az = round(history.bearing(pad[1], pad[0], pts[-1][1], pts[-1][0]), 1) if pts else az
            basis = ("bearing from the pad to its farthest closure area"
                     + ("s' centre" if _adiff(line_az, az) >= 0.05 else "")
                     + (f" ({n_areas} areas on one line)" if many else ""))
            if own and target is not None and pts:
                leg = A.final_bearing(pad, pts[-1])
                t_opts, t_direct = branches(pts[-1][1], target)
                best = min(t_opts, key=lambda o: _adiff(o, leg))
                north = _going_north(pad, history.bearing(pad[1], pad[0], pts[-1][1], pts[-1][0]), target, site)
                if north is not None and len(t_opts) == 2:
                    # the launch stays on the branch it left the pad on (north- or south-going on its orbit)
                    best = next((o for o in t_opts if (math.cos(math.radians(o)) > 0) == north), best)
                if t_direct and TURN_DEG < _adiff(best, leg) <= 45:
                    return {"kind": "estimated", "az": round(best, 1),
                            "nm": round(A.legs_nm(pad, pts[-1:]) + max(100.0, 0.15 * far["downrange_nm"])),
                            "via": pts[-1:], "_by": "areas", "_n": n_areas, "_pts": read_pts, "_aside": set_aside,
                            "basis": basis + f", then on the heading of {what} there ({_adiff(best, leg):.0f}° off the "
                                             "areas' line: a dog-leg)" + _assumed_off(inc, _adiff(best, leg))
                                     + set_aside}
            return {"kind": "estimated", "az": line_az, "nm": round(max(200, far["downrange_nm"] * 1.15)),
                    "basis": basis + set_aside, "_by": "areas", "_n": n_areas, "_pts": read_pts, "_aside": set_aside}
    elif aside:
        gave_way = "; its closure areas set aside: " + ", ".join(f"{n} {A.WHY[k]}" for k, n in aside.items())
    if gave_way and own and direct:
        if kept:
            best = min(opts, key=lambda o: _adiff(o, max(kept, key=lambda x: x["downrange_nm"])["azimuth"]))
            return {"kind": "estimated", "az": best, "nm": DEFAULT_PATH_NM, "_by": "inc",
                    "basis": f"{what} from the pad's latitude, the azimuth nearer its closure areas" + gave_way + set_aside}
    note_aside = gave_way or ""
    if target is not None:
        opts, direct = branches(pad[1], target)
        az, how = choose(opts, bands, site, polar=target >= 80)
        note = "" if direct else "; not reachable directly from this latitude, so due east (a dog-leg or plane change follows)"
        turn = P.POLAR_CORRIDOR.get(site or "")
        if turn and direct and _adiff(az, 180) <= 45:
            t_opts, _ = branches(turn[1], target)
            t_az = min(t_opts, key=lambda o: _adiff(o, az))
            return {"kind": "estimated", "az": t_az, "nm": DEFAULT_PATH_NM, "via": [list(turn)], "_by": "inc",
                    "basis": f"{what} from the turn point's latitude; {how}; {P.CORRIDOR_NOTE}{note_aside}"}
        return {"kind": "estimated", "az": az, "nm": DEFAULT_PATH_NM, "_by": "inc",
                "basis": f"{what} from the pad's latitude; {how}{note}{note_aside}"}
    if orbit == "GTO / GEO" or (orbit == "Deep space / lunar" and site not in P.NO_EAST):
        bound = "geostationary-bound" if orbit == "GTO / GEO" else "bound for deep space or the Moon"
        near = [b for b in bands or [] if _adiff((b["from"] + b["to"]) / 2, 90) <= 30 and b["events"] >= 2]
        if near:
            b = max(near, key=lambda b: b["events"])
            return {"kind": "estimated", "az": b["from"] + 2.5, "nm": DEFAULT_PATH_NM,
                    "basis": f"{bound}: the site's most-used easterly corridor ({b['events']} events)"}
        return {"kind": "estimated", "az": 90.0, "nm": DEFAULT_PATH_NM, "basis": f"{bound}: due east"}
    if orbit == "Deep space / lunar" and site in P.DEEP_SPACE_AZ:
        az, why = P.DEEP_SPACE_AZ[site]
        return {"kind": "estimated", "az": az, "nm": DEFAULT_PATH_NM,
                "basis": f"bound for deep space or the Moon from a site that launches nothing east: {why}"}
    good = [b for b in bands or [] if b["events"] >= 3]
    if good:
        b = max(good, key=lambda b: b["events"])
        return {"kind": "estimated", "az": b["from"] + 2.5, "nm": DEFAULT_PATH_NM, "fallback": "corridor",
                "basis": f"the site's most-used corridor ({b['events']} charted events)"}
    return None


# ---------- a pad's flown corridor ----------
# The bearings launches from a pad have flown, read from their own closure areas: a path estimate that leaves the pad
# well off all of them is not a plausible ascent. Starbase, 18 Dec 2026: Starship Flight 16's estimate took the
# north-going branch of 30.5 deg (72.5 deg, "assumed"), so its live areas at 104-116 deg were set aside as off that
# bearing, and a Mexican notice 1,121 NM out on 285.6 deg, the ship's return corridor, drew the path west over
# Mexico, although every launch from there had flown 96-100 deg.

CORRIDOR_MIN = 3        # launches whose own closure areas set their path, from within FALLBACK_PAD_NM, before a pad's
                        # corridor is read
CORRIDOR_DEG = 20       # a branch within this of a bearing flown from the pad is the one flown
CORRIDOR_ASIDE_DEG = 60  # an area farther than this from every bearing flown from the pad is set aside: a pad's corridor
                         # can be thin (CHORUS's own area at Cape Canaveral's SLC-40 lay 42 deg off its four), and
                         # Flight 16's stray area lay 169 deg off (docs/validation/plausible-paths.md)
CORRIDOR_ARC_DEG = 5    # bearings within this of each other are one arc in the words
CORRIDOR_INC_DEG = 5.0  # launches to within this of an inclination flew the branch a launch to it takes (back-test:
                        # docs/validation/plausible-paths.md; 2 deg found too few, a pad's corridor alone chose wrong)


def flown_bearings(recs: list[dict]) -> list[dict]:
    """[{pad, time, id, az: [bearings]}] for each flown launch whose path was read from its own closure areas (the
    path's area points within AREA_NM, `path._pts`): the bearing from its pad to each point. A borrowed path, one from
    the inclination alone and one from history carry no area points and count for nothing."""
    out = []
    for d in recs:
        p = d.get("path") or {}
        if d.get("status") == "launched" and d.get("pad") and d.get("time") and p.get("_pts") and not coarse_site(d):
            pad = d["pad"]
            out.append({"pad": pad, "time": d["time"], "id": d["id"], "inc": d.get("inc"),
                        "az": [history.bearing(pad[1], pad[0], y, x) for x, y in p["_pts"]]})
    return out


def pad_corridor(pad, before: str | None, flown: list[dict], skip: str | None = None, inc: float | None = None,
                 least: int = CORRIDOR_MIN) -> dict | None:
    """{bearings, n, words} flown from within FALLBACK_PAD_NM of `pad` by launches before `before` (`skip`: a record
    id left out; `inc`: only those to within CORRIDOR_INC_DEG of it), or None with fewer than `least` of them.
    `words`: the arcs, as "96-100°, 117°"."""
    if not pad:
        return None
    near = [f for f in flown if f["id"] != skip and (before is None or f["time"] < before)
            and (inc is None or (f.get("inc") is not None and abs(f["inc"] - inc) <= CORRIDOR_INC_DEG))
            and notam.haversine_nm(pad[1], pad[0], f["pad"][1], f["pad"][0]) <= FALLBACK_PAD_NM]
    if len(near) < least:
        return None
    az = sorted({round(a % 360, 1) for f in near for a in f["az"]})
    arcs = [[az[0], az[0]]]
    for a in az[1:]:
        if a - arcs[-1][1] <= CORRIDOR_ARC_DEG:
            arcs[-1][1] = a
        else:
            arcs.append([a, a])
    if len(arcs) > 1 and arcs[0][0] + 360 - arcs[-1][1] <= CORRIDOR_ARC_DEG:
        arcs[0][0] = arcs.pop()[0]
    words = ", ".join(f"{lo:.0f}°" if round(lo) == round(hi) else f"{lo:.0f}-{hi:.0f}°" for lo, hi in arcs)
    return {"bearings": az, "n": len(near), "words": words}


def corridor_off(cor: dict | None, az: float) -> float:
    """How far bearing `az` lies from the nearest bearing flown in the corridor `cor` (0 without one)."""
    return min(_adiff(az, b) for b in cor["bearings"]) if cor else 0.0


def corridor_words(cor: dict) -> str:
    return f"{cor['words']}, from {cor['n']} launches read from their own closure areas"


def flown_branch(pad, inc: float, before: str | None, flown: list[dict], skip: str | None = None):
    """(the azimuth of the two `inc` allows from the pad that launches from it have flown, why), or None: the one
    nearer the bearings of launches from the pad to within CORRIDOR_INC_DEG of `inc` (one is enough), when it lies
    within CORRIDOR_DEG of them. A pad's corridor alone decides nothing: Cape Canaveral's SLC-40 has flown both
    ways, and its four launches read from their own areas (87-151 deg) took Cygnus NG-25 (51.66 deg, flown at 46)
    south-east."""
    opts, direct = branches(pad[1], inc)
    if not direct or len(opts) < 2:
        return None
    same = pad_corridor(pad, before, flown, skip=skip, inc=inc, least=1)
    if same:
        best = min(opts, key=lambda o: corridor_off(same, o))
        if corridor_off(same, best) <= CORRIDOR_DEG:
            return best, (f"the branch launches from this pad to within {CORRIDOR_INC_DEG:g}° of that inclination "
                          f"have flown ({same['words']}, from {same['n']} launch{'' if same['n'] == 1 else 'es'} read "
                          "from their own closure areas)")
    return None


def corridor_branches(recs: list[dict], world=None, flown: list[dict] | None = None) -> int:
    """A path from an inclination alone whose branch was assumed (choose(): no closure history to choose by) takes
    the branch launches from its pad have flown (flown_branch(), launches before it), and says so. Runs before
    borrow_paths(), on paths still carrying `_by` and `_inc`. Returns how many changed branch."""
    flown = flown_bearings(recs) if flown is None else flown
    n = 0
    for r in recs:
        p = r.get("path") or {}
        if p.get("_by") != "inc" or not p.get("_inc") or p.get("via") or not r.get("pad") or ASSUMED not in p.get("basis", ""):
            continue
        got = flown_branch(r["pad"], p["_inc"], r.get("time"), flown, skip=r["id"])
        if not got:
            continue
        best, why = got
        n += _adiff(best, p["az"]) > 0.05
        p["az"] = best
        p["basis"] = p["basis"].replace(ASSUMED, why)
        if world is not None:
            over = overfly.overflight(world, r)
            if over is not None:
                r["over"] = over
            else:
                r.pop("over", None)
    return n


# ---------- Live tab: scheduled launches through their coinciding closure areas ----------
# A scheduled launch's NET falling in an area's window (live.match) is a coincidence, and one window can hold launches
# on different continents: on 21 Nov 2026 NAVAREA XII 811/26, off Vandenberg, also "matched" an Ariane 6 at Kourou,
# 4,000 NM away. So a time-only match counts only on the bearing the launch was already expected to take.

LIVE_TIME_DEG = SPREAD_DEG      # a time-only match this near the launch's expected first bearing can set its path
# A NET known only to the day or coarser ties nothing by its time. A day listing ties the areas live.match() placed
# for it by the day-listing rule (rows with `day_listing`: the window opens on the NET's UTC day and the place fits).
LIVE_NET_PRECISE = {None, "Second", "Minute", "Hour"}


ANALOG_NM = 10        # an earlier launch is an analog when one of its area points lies this near the farthest live point
ANALOG_LAST = 3       # the latest analogs set the far point (their median); one is enough
ANALOG_SITE_NM = 30   # ... from a pad this near the launch's


def analog_far(pad, pts: list[list[float]], before: str | None, donors: list[dict]):
    """Where earlier launches with the same near areas had their farthest area: ([lon, lat], the launches), or None.
    A scheduled launch's far notice can come days after the near ones (Taiyuan, 11 Dec 2026: China's notices on
    7 Dec, the stage-2 area in Vietnam's FIR on 9 Dec), and the line through the near areas alone misses it. `pts`:
    the live path's area points in order of distance. `donors`: flown orbital records in time order whose path runs
    through two or more area points (`path._pts`). An analog was launched before `before` from within
    ANALOG_SITE_NM of the pad, has a point (not its last) within ANALOG_NM of the last of `pts` (launch-1.75; before,
    of every one of them), and its last point lies farther out than the live path's by more than the width areas are
    clustered at. The point is the median longitude and latitude of the last points of the latest ANALOG_LAST
    analogs."""
    if not pts:
        return None
    reach = notam.haversine_nm(pad[1], pad[0], pts[-1][1], pts[-1][0])
    hits = []
    for d in donors:
        dp, dpad = d["path"]["_pts"], d["pad"]
        if (before and d["time"] >= before) or notam.haversine_nm(pad[1], pad[0], dpad[1], dpad[0]) > ANALOG_SITE_NM:
            continue
        if notam.haversine_nm(dpad[1], dpad[0], dp[-1][1], dp[-1][0]) - reach <= max(A.CLUSTER_NM, A.CLUSTER_FRAC * reach):
            continue
        if min(notam.haversine_nm(pts[-1][1], pts[-1][0], q[1], q[0]) for q in dp[:-1]) <= ANALOG_NM:
            hits.append(d)
    hits = hits[-ANALOG_LAST:]
    if not hits:
        return None
    ends = [h["path"]["_pts"][-1] for h in hits]
    lon0 = ends[0][0]
    lon = median(lon0 + ((e[0] - lon0 + 540) % 360 - 180) for e in ends)   # the same turn of the globe as the first
    return [round((lon + 540) % 360 - 180, 3), round(median(e[1] for e in ends), 3)], hits


def _analog_path(pad, p: dict, used: list[dict], found) -> dict:
    """The live path `p` with the analogs' far point added (analog_far()), or with a note that there is none."""
    aside = p.get("_aside") or ""
    if not found:
        p["basis"] += (f"; no earlier launch from this site had an area within {ANALOG_NM} NM of the farthest of these "
                       "and one farther out, so nothing is added beyond them")
        return p
    pf, hits = found
    via = list(p.get("via") or p["_pts"][-1:]) + [pf]
    far_nm = notam.haversine_nm(pad[1], pad[0], pf[1], pf[0])
    dists = sorted(round(x["downrange_nm"]) for x in used)
    out = f"{dists[0]:,}-{dists[-1]:,}" if dists[0] != dists[-1] else f"{dists[0]:,}"
    names = ", ".join(f"{h.get('vehicle') or 'launch'} of {h['time'][:10]} ({h['id']})" for h in hits)
    if len(hits) == 1:
        whose = (f"the farthest closure area of an earlier launch from this site with an area within {ANALOG_NM} NM "
                 f"of the farthest of these ({names})")
    else:
        whose = (f"the median point of the farthest closure areas of the last {len(hits)} earlier launches from this "
                 f"site with an area within {ANALOG_NM} NM of the farthest of these ({names})")
    return {"kind": "estimated", "az": round(A.final_bearing(via[-2], pf), 1),
            "nm": round(A.legs_nm(pad, via) + max(100.0, 0.15 * far_nm)), "via": via,
            "analog": {"point": pf, "launches": [h["id"] for h in hits]},
            "basis": f"through its closure areas ({len(used)} area{'' if len(used) == 1 else 's'}, {out} NM out), then "
                     f"toward {whose}, {far_nm:,.0f} NM out: none of this launch's own areas lies that far out (an "
                     "estimate from past launches, not a notice), then on that leg's heading" + aside}


def _expected_az(r: dict) -> float | None:
    """The first bearing of the record's estimate before any live area is read."""
    p, pad = r.get("path"), r.get("pad")
    if not p or not pad:
        return None
    if p.get("via"):
        return history.bearing(pad[1], pad[0], p["via"][0][1], p["via"][0][0])
    return p.get("az")


# What a live area set aside before the path is read says on the card (the row's `why`) and in the path's basis. A
# notice's own word "reentry" sets nothing aside: Mexico's notices call a launch's stage drop zones on the ascent line
# "DANGEROUS AREA FOR REENTRY OF ROCKET LAUNCH" (B5979/26 MMFR, Starship Flight 16, 151 and 518 NM out on 115 and
# 110 deg), as they do a booster's landing area off Baja (B5691/26 MMFR, "REENTRY OF ROCKET SPACEX 15-21 STAGE 1").
ASIDE = {"corridor": "outside the pad's flown corridor"}


def _cand(a: dict, m: dict, row: dict, la: float, lo: float, az: float, nm: float) -> dict:
    """A live area as an infer_path() area. Its inclination reading sets an onward heading only where past launches
    corrected it (inclination_n) or a ground track gave it: the bearing's plain reading is the great circle's own."""
    read = m.get("inclination_est") if (m.get("inclination_n") or m.get("track")) else None
    return {"ring": a["ring"], "centroid": [round(lo, 4), round(la, 4)], "azimuth": round(az, 1),
            "downrange_nm": round(nm, 1), "tie": A.TIE_WINDOW, "notice": m.get("area"), "onward_inc": read, "_m": m,
            "windows": [[w["start"], w["end"]] for w in a.get("windows") or [] if w.get("start") and w.get("end")],
            "_row": row}


# A launch with nothing of its own to give a heading takes one from its time-only areas when several of them lie on one line
# from the pad (launch-1.68, docs/validation/line-areas.md). Vega-C IRIDE 1, 23 Dec 2026: four areas at 244 and 996 NM on
# 50 and 44 deg, and the path drawn was the last Vega C's, 16.6 deg. A bearing taken from an earlier launch to the same
# inclination is not given up for a line: the areas of another launch in the same window lie on one too (Starship Flight
# 16's, from Vandenberg, on 18 Dec 2026).

LINE_MIN = 2            # areas on one line, at distances of their own, that give a first bearing ...
LINE_GAP_NM = 100       # ... each this much farther out than the last
LINE_FAR_NM = 500       # ... the farthest at least this far: a first drop area alone can lie well off the orbit's bearing


def no_bearing(r: dict) -> bool:
    """Whether nothing gives the record a first bearing: no estimate, only the site's usual corridor, or the
    north-going one of two branches because nothing chose between them (ASSUMED)."""
    p = r.get("path") or {}
    return not p or p.get("fallback") == "corridor" or ASSUMED in (p.get("basis") or "")


def line_areas(pts: list[tuple]) -> list[tuple]:
    """Of `pts` ((bearing, NM, ...) of a launch's time-only areas), the largest group within LIVE_TIME_DEG of one of
    their bearings that holds LINE_MIN areas at least LINE_GAP_NM apart in distance and reaches LINE_FAR_NM, nearest
    first; of two the same size the one that reaches farther; else []."""
    best: list = []
    for az, *_ in pts:
        g = sorted((x for x in pts if _adiff(x[0], az) <= LIVE_TIME_DEG), key=lambda x: x[1])
        steps, last = 0, None
        for x in g:
            if last is None or x[1] - last >= LINE_GAP_NM:
                steps, last = steps + 1, x[1]
        if steps >= LINE_MIN and g[-1][1] >= LINE_FAR_NM and (not best or (len(g), g[-1][1]) > (len(best), best[-1][1])):
            best = g
    return best


def _time_only(r: dict, ms: list[dict], areas: list[dict], held: dict[int, set], cor: dict | None) -> list[tuple]:
    """(bearing, NM) of the areas a launch's time alone ties, MIN_AREA_NM to AREA_NM from its pad and inside the
    pad's flown corridor, that name no other launch or vehicle and that no other scheduled launch holds (`held`)."""
    pad, out = r["pad"], []
    for m in ms:
        i = m.get("area_i")
        a = areas[i] if isinstance(i, int) and 0 <= i < len(areas) else None
        if not a or not a.get("ring") or m.get("level") != "time" or m.get("names_other") or held.get(i, set()) - {r["ll2"]}:
            continue
        la, lo = notam.centroid(a["ring"])
        az, nm = history.bearing(pad[1], pad[0], la, lo), notam.haversine_nm(pad[1], pad[0], la, lo)
        if MIN_AREA_NM <= nm <= AREA_NM and corridor_off(cor, az) <= CORRIDOR_ASIDE_DEG:
            out.append((az, nm))
    return out


def live_paths(recs: list[dict], matches: list[dict], areas: list[dict], bands_by_site: dict, world=None) -> int:
    """Each upcoming record with live.match() rows gains `live.closures`: every coinciding area with its role, `path`
    (the estimate runs through it), `pad` (nearer the pad than MIN_AREA_NM) or `coincidence` (with `why`). When any
    area sets a path, it replaces the record's estimate, so History and Live draw one line. Without one, the record
    keeps its estimate and the Live tab draws no line. Roles describe geometry: none says an area is for the launch.
    A path that bends runs on from its farthest area on the heading of that area's own inclination reading
    (`inclination_est`, where `inclination_n` past launches corrected it or a ground track gave it) when the launch
    has no inclination of its own; else on the last leg's heading. An orbital launch's path through its areas then
    runs on toward where earlier launches with the same near areas had their farthest area (analog_far()), when
    there are any; the basis says which launches, or that there are none. The launch gains `live.inclination`, one
    reading from its path's areas (launch_reading()), and, with no inclination of its own, `path.inc_est` (that
    reading, else the farthest area's) for the onward track (site_src/track.js). Each closure row gains `stage`, the
    likely role of an area at its distance and bearing (stages.role()), where the vehicle's past launches from the
    site support one. Flown paths through areas keep `pts`, the area points they were read from.
    A launch with nothing to give it a first bearing (no_bearing()) takes the bearing of the farthest of its time-only
    areas that lie on one line from the pad (line_areas()), and the basis says so.
    A launch listed only to the day has no time of day to test an area's window against: only the areas live.match()
    placed for it (`day_listing` rows) count, the path is read from them without the window test, and the basis
    says so.
    Returns how many paths run through live areas. Pops the paths' internal keys."""
    by: dict[str, list[dict]] = {}
    donors = sorted((d for d in recs if d.get("status") == "launched" and d.get("kind") == P.ORBITAL and d.get("pad")
                     and d.get("time") and len((d.get("path") or {}).get("_pts") or []) >= 2), key=lambda d: d["time"])
    for m in matches or []:
        by.setdefault(m.get("launch"), []).append(m)
    zones = stages.zones(recs, key=_veh_key)
    flown = flown_bearings(recs)
    cls_hist = class_hist((d.get("programmes"), d.get("time"), d.get("inc")) for d in recs
                          if d.get("status") == "launched" and d.get("kind") == P.ORBITAL)
    held: dict[int, set] = {}     # the areas a scheduled launch holds by place or by its mission's name
    for m in matches or []:
        if m.get("level") != "time" or m.get("named_by") == "mission":
            held.setdefault(m.get("area_i"), set()).add(m.get("launch"))
    n = 0
    for r in recs:
        if r.get("status") != "upcoming" or not r.get("pad") or r.get("ll2") not in by:
            continue
        pad = r["pad"]
        expected = _expected_az(r)
        precise = r.get("net_precision") in LIVE_NET_PRECISE
        sub = r.get("kind") not in (P.ORBITAL, P.NOT_KNOWN)
        # Orbital launches only (the corridor is read from them), from a pad that is not a coarse point.
        cor = None if sub or coarse_site(r) else pad_corridor(pad, r.get("time"), flown)
        line = line_areas(_time_only(r, by[r["ll2"]], areas, held, cor)) if precise and not sub and no_bearing(r) else []
        if line:
            expected = line[-1][0]
        rows, cands, aside = [], [], {}
        for m in by[r["ll2"]]:
            i = m.get("area_i")
            a = areas[i] if isinstance(i, int) and 0 <= i < len(areas) else None
            if not a or not a.get("ring"):
                continue
            la, lo = notam.centroid(a["ring"])
            az, nm = history.bearing(pad[1], pad[0], la, lo), notam.haversine_nm(pad[1], pad[0], la, lo)
            row = {"i": i, "area": m.get("area"), "source": m.get("area_source"), "level": m.get("level"),
                   "window": m.get("window"), "azimuth": round(az, 1), "nm": round(nm), "role": "coincidence",
                   **({"named": m["named"]} if m.get("named") else {})}
            stage = stages.role(zones, r.get("site"), r.get("vehicle"), nm, az, key=_veh_key)
            if stage:
                row["stage"] = stage
            rows.append(row)
            if not precise and not m.get("day_listing"):
                row["why"] = "the launch's time is known only to the day or coarser"
            elif nm < MIN_AREA_NM:
                row["role"] = "pad"
            elif nm > AREA_NM:
                row["why"] = f"{nm:,.0f} NM from the pad, farther than an ascent's closure areas are read"
            elif m.get("level") == "time" and m.get("named_by") != "mission" and expected is None:
                row["why"] = (("the notice names the vehicle" if m.get("named") else "the time fits")
                              + ", and nothing listed for the launch gives an expected bearing to test the place against")
            elif m.get("level") == "time" and m.get("named_by") != "mission" and _adiff(az, expected) > LIVE_TIME_DEG:
                row["why"] = f"{'the notice names the vehicle' if m.get('named') else 'the time fits'}, but it lies {_adiff(az, expected):.0f}\u00b0 off {'the line of the other areas that fit it' if line else "the launch's expected bearing"}"
            # An area near the launch's own expected bearing stays, whatever the corridor: a pad's corridor can be
            # thin (Cape Canaveral's SLC-40 had four launches read from their own areas, 88-152 deg, and Cygnus
            # NG-25's areas lay on 46 deg, the station's heading).
            elif corridor_off(cor, az) > CORRIDOR_ASIDE_DEG and (expected is None or _adiff(az, expected) > LIVE_TIME_DEG):
                row["why"] = (f"set aside: {ASIDE['corridor']} ({corridor_words(cor)}): {corridor_off(cor, az):.0f}\u00b0 "
                              "off the nearest")
                aside["corridor"] = aside.get("corridor", 0) + 1
            else:
                cands.append(_cand(a, m, row, la, lo, az, nm))
        if not rows:
            continue
        used: list[dict] = []
        cls = (class_inc(cls_hist, r.get("programmes"), r.get("time"))
               if not sub and r.get("orbit") in P.CLASS_INC else None)
        p = infer_path(pad, r.get("site"), bands_by_site.get(r.get("site") or "", []), areas=cands,
                       orbit=None if sub else r.get("orbit"), suborbital=sub,
                       time=r.get("time") if precise else None, used=used, cls_inc=cls) if cands else None
        if p and used:
            for c in used:
                c["_row"]["role"] = "path"
            if aside:
                p["basis"] += "; set aside: " + ", ".join(f"{k} {ASIDE[x]}" for x, k in aside.items())
            if not sub and p.get("_pts"):
                p = _analog_path(pad, p, used, analog_far(pad, p["_pts"], r.get("time"), donors))
            one = None if sub else launch_reading(pad, used)
            if one:
                r.setdefault("live", {})["inclination"] = one
            if line and any(c["_m"].get("level") == "time" and c["_m"].get("named_by") != "mission" for c in used):
                p["basis"] += ("; nothing listed for the launch gives a heading, and these areas count because their "
                               "windows hold its time and they lie on one line from the pad")
            if not precise:
                p["basis"] += ("; the listing gives only the day, so these areas count because their windows open "
                               "that UTC day and the place fits, not by a time of day")
            reads = [c for c in used if c.get("onward_inc") is not None]
            if not sub and r.get("inc") is None and (one or reads):
                # the onward track (track.js) eases to this, not to what the drawn heading alone gives
                p["inc_est"] = one["inc"] if one else max(reads, key=lambda c: c["downrange_nm"])["onward_inc"]
            r["path"] = p
            if world is not None:
                over = overfly.overflight(world, r)
                if over is not None:
                    r["over"] = over
                else:
                    r.pop("over", None)
            n += 1
        for c in cands:
            if c["_row"]["role"] == "coincidence":
                c["_row"]["why"] = "the time and place fit, but it is off the line of this launch's other areas"
        r["live"] = {**(r.get("live") or {}), "closures": sorted(rows, key=lambda x: (x["nm"], x["i"]))}
    for r in recs:
        p = r.get("path") or {}
        if p.get("_pts"):
            # the area points the path was read from, for the inclination calibration (incbias.area_samples)
            p["pts"] = [[round(x, 3), round(y, 3)] for x, y in p["_pts"]]
        for k in [k for k in p if k.startswith("_")]:
            p.pop(k)
    return n


def launch_reading(pad, used: list[dict]) -> dict | None:
    """One inclination reading for a scheduled launch from the corrected readings of the live areas its path runs
    through (incbias.combine()): {inc, lo, hi, areas, basis}, or None when no area's reading was corrected."""
    reads = []
    for c in used:
        m = c.get("_m") or {}
        if not m.get("inclination_n") or m.get("inclination_est") is None:
            continue
        offs = [(history.bearing(pad[1], pad[0], y, x) - c["azimuth"] + 180) % 360 - 180 for x, y in c.get("ring") or []]
        reads.append({"inc": m["inclination_est"], "n": m["inclination_n"],
                      "sd": m.get("inclination_sd") or incbias.SD_UNCORRECTED, "nm": c["downrange_nm"],
                      "az": c["azimuth"], "half": (max(offs) - min(offs)) / 2 if offs else 0.0})
    one = incbias.combine(pad[1], reads)
    if not one:
        return None
    held = "held GCAT's inclination for 85% of past launches read this way"
    if one["areas"] == 1:
        one["basis"] = ("the corrected reading of the one closure area on its path; the range, "
                        f"{incbias.RANGE_Z:g} times that reading's spread (its past errors and the area's width), {held}")
    else:
        one["basis"] = (f"the corrected readings of the {one['areas']} closure areas on its path, weighted by distance "
                        "squared over each reading's spread (its past errors and the area's width); the range, "
                        f"{incbias.RANGE_Z:g} times the tightest area's spread, {held}")
    return one


# ---------- a path from flown history ----------
# A scheduled launch with no closure area on its path, and nothing listed that gives a heading, takes one from what has
# flown. Each is a weak estimate and says so (`path.fallback`, and the basis); the back-test is
# docs/validation/flown-fallback.md (tools/backtest_fallback.py).

FALLBACK_PAD_NM = 30     # launches from this near count as flown from the same pad
NEARBY_NM = 1000         # a pad nothing has flown from takes the nearest site's practice within this, the same country's
SSO_INC = (96.0, 100.0)  # a flight to this inclination is read as sun-synchronous, whatever class GCAT gives it
NO_LOW_ORBIT = ("GTO / GEO", "Deep space / lunar")   # these go east whatever the site usually does: no guide to another orbit
WEAK = "a weak estimate from past flights, read from no closure area of this launch"


def flown_donors(recs: list[dict]) -> list[dict]:
    """The flown launches a path can be taken from, in time order: to orbit, not bound for GTO or deep space, with a
    pad and a path of their own (its closure areas' or its inclination's, not one taken from history)."""
    return sorted((d for d in recs if d.get("status") == "launched" and d.get("kind") == P.ORBITAL and d.get("pad")
                   and d.get("time") and d.get("orbit") not in NO_LOW_ORBIT and (d.get("path") or {}).get("az") is not None
                   and not d["path"].get("fallback")), key=lambda d: d["time"])


def _pad_nm(a: dict, b: dict) -> float:
    return notam.haversine_nm(a["pad"][1], a["pad"][0], b["pad"][1], b["pad"][0])


def _flight(d: dict) -> str:
    return f"the {d.get('vehicle') or 'launch'} of {d['time'][:10]} ({d['id']})"


def _sun_sync(d: dict) -> bool:
    return d.get("orbit") in P.CLASS_INC or SSO_INC[0] <= (d.get("inc") or 0) <= SSO_INC[1]


def _usual(flown: list[dict]) -> tuple[dict, int]:
    """(the latest launch of the largest group of `flown` that left within SPREAD_DEG of one first bearing, the size
    of the group). Of two groups the same size, the one with the later launch."""
    az = [_expected_az(d) for d in flown]
    size = [sum(_adiff(a, b) <= SPREAD_DEG for b in az) for a in az]
    i = max(range(len(flown)), key=lambda k: (size[k], k))
    return flown[max(k for k, b in enumerate(az) if _adiff(az[i], b) <= SPREAD_DEG)], size[i]


def flown_fallback(r: dict, donors: list[dict], corridor: dict | None = None) -> tuple[dict | None, str | None]:
    """(path, None) for the record `r` from launches flown before it, or (None, why there is none). In order:
      vehicle   the path of the same vehicle's most recent launch from within FALLBACK_PAD_NM of the pad;
      corridor  the site's most-used corridor of charted closures (`corridor`, infer_path()'s), where there is one;
      site      the most common first bearing flown from there (SPREAD_DEG either side), drawn as the latest launch on it;
      nearby    for a pad nothing has flown from: that bearing at the nearest site the same country has flown from,
                within NEARBY_NM, as one straight line from this pad.
    `path.fallback` names which; `path.borrowed` is the launch the line is taken from. `donors`: flown_donors().
    A listing that names an orbit and not a sun-synchronous one is taken at its word: earlier sun-synchronous flights
    (_sun_sync()) are left out, and come back only when nothing is found without them."""
    if not r.get("pad"):
        return None, "no pad position is listed"
    before = [d for d in donors if d["time"] < (r.get("time") or "9999") and d is not r]
    if r.get("orbit") and r["orbit"] != P.NOT_KNOWN:
        other = [d for d in before if not _sun_sync(d)]
        if len(other) < len(before):
            p, why = _from_flown(r, other, corridor, "; sun-synchronous flights left out, since the listing gives another orbit")
            if p:
                return p, why
    return _from_flown(r, before, corridor)


def _from_flown(r: dict, before: list[dict], corridor: dict | None, note: str = "") -> tuple[dict | None, str | None]:
    """flown_fallback() from the launches `before` alone; `note` goes into the basis of a path taken from one."""
    here = [d for d in before if _pad_nm(d, r) <= FALLBACK_PAD_NM]
    veh = r.get("vehicle")
    same = [d for d in here if veh and veh != P.NOT_KNOWN and d.get("vehicle") == veh]

    def line(d: dict, kind: str, basis: str, straight: bool = False) -> tuple[dict, None]:
        p = ({"kind": "estimated", "az": round(_expected_az(d), 1), "nm": DEFAULT_PATH_NM} if straight else
             {**{k: v for k, v in d["path"].items() if k in ("kind", "az", "nm", "via")},
              "nm": max(d["path"]["nm"], DEFAULT_PATH_NM)})
        return {**p, "basis": f"{basis}{note}: {WEAK}", "fallback": kind, "borrowed": d["id"]}, None

    def share(flown: list[dict], d: dict) -> str:
        n = sum(_adiff(_expected_az(x), _expected_az(d)) <= SPREAD_DEG for x in flown)
        return f"{n} of {len(flown)}"

    if same:
        d = same[-1]
        return line(d, "vehicle", f"the path of the last {veh} launch from this pad, {_flight(d)}; "
                    + (f"{share(same, d)} {veh} launches from here left within {SPREAD_DEG}° of that bearing"
                       if len(same) > 1 else "its only one from here"))
    if corridor:
        return {**corridor, "basis": f"{corridor['basis']}: {WEAK}"}, None
    if here:
        d, n = _usual(here)
        return line(d, "site", (f"the most common bearing flown from this pad ({n} of {len(here)} launches to orbit since "
                                f"{LEDGER_SINCE[:4]} left within {SPREAD_DEG}° of it), drawn as {_flight(d)}"
                                if len(here) > 1 else f"the path of the only launch to orbit flown from this pad, {_flight(d)}")
                    + f"; no {veh if veh and veh != P.NOT_KNOWN else 'launch of its vehicle'} has flown from it")
    home = [d for d in before if r.get("actor") and d.get("actor") == r["actor"] and _pad_nm(d, r) <= NEARBY_NM]
    if home:
        near = min(home, key=lambda d: _pad_nm(d, r))
        there = [d for d in home if _pad_nm(d, near) <= FALLBACK_PAD_NM]
        d, n = _usual(there)
        return line(d, "nearby", f"nothing has flown to orbit from this pad: the most common bearing from the nearest site "
                    f"the same country has flown from, {near.get('site') or 'unnamed'}, {_pad_nm(near, r):,.0f} NM away ({n} of "
                    f"{len(there)} launches, the latest {_flight(d)})", straight=True)
    return None, ("no closure area lies on its path, the listing gives no orbit that sets a heading, and nothing has flown to "
                  f"orbit from this pad or from a site of the same country within {NEARBY_NM:,} NM")


def _loose_areas(r: dict) -> str:
    """What the basis says of closure areas that fit the launch's time, near enough to be its own, and that the path
    does not run through: a path from past flights must not read as if they were not there."""
    rows = [c for c in (r.get("live") or {}).get("closures") or []
            if c.get("role") == "coincidence" and MIN_AREA_NM <= c["nm"] <= DEFAULT_PATH_NM] \
        if r.get("net_precision") in LIVE_NET_PRECISE else []
    if not rows:
        return ""
    c = next((c for c in rows if c.get("named")), rows[0])
    where = f". {c['area']}, {c['nm']:,} NM from the pad on {c['azimuth']:g}°, "
    if c.get("named"):
        return (where + "names the vehicle and fits the launch's time, and the path does not run through it: a first drop "
                "area can lie off the orbit's bearing. The launch may fly nearer that bearing")
    return (where + "fits the launch's time, and nothing ties it to the launch by place, so the path does not run through it. "
            "If it is this launch's, the path is wrong")


def fill_paths(recs: list[dict], world=None) -> dict[str, int]:
    """Every scheduled launch, and every one flown that GCAT does not list yet, ends with a path or with `path_why`,
    the reason it has none. Runs after live_paths(), so a path from history never ties a closure area to a launch. A
    path through closure areas or from an orbit is left alone; the site's charted corridor gives way to the vehicle's
    own last flight (flown_fallback()). Returns the paths from history by kind, and the launches left without one."""
    donors, n = flown_donors(recs), Counter()
    for r in recs:
        if r.get("status") != "upcoming" and not r.get("provisional"):
            continue
        p = r.get("path")
        if p and p.get("fallback") != "corridor":
            continue
        if r.get("kind") not in (P.ORBITAL, P.NOT_KNOWN):
            r["path_why"] = ("no pad position is listed" if not r.get("pad") else "a suborbital flight's path is drawn only "
                             "towards its closure areas, and this one has none")
            n["none"] += 1
            continue
        p, why = flown_fallback(r, donors, p)
        if not p:
            r["path_why"] = why
            n["none"] += 1
            continue
        p["basis"] += _loose_areas(r)
        r["path"] = p
        n[p["fallback"]] += 1
        if world is not None:
            over = overfly.overflight(world, r)
            if over is not None:
                r["over"] = over
            else:
                r.pop("over", None)
    return dict(n)


# ---------- NotamForChina ----------
# history/nfc.json (nfc.py): Chinese launches 2012-2026 with the NOTAMs that closed their drop zones, from the sheet
# (FIR, number, window) and the drop-zone maps (the charted area). Each launch joins its GCAT record by the tag nfc.py
# gave it; a launch with none joins one here (same vehicle within NFC_HOURS at any Chinese site, else within
# NFC_SLIP_HOURS at the same site, as a map named by the planned time would); the rest stand as records of their own.

NFC_HOURS = 3
NFC_SLIP_HOURS = 72
NFC_AGREE_NM = 5      # a charted area within this of the charted area for the same NOTAM agrees with it
NFC_LICENCE_FILE = "data/NOTAMFORCHINA-LICENSE.txt"   # the site's copy of history/NOTAMFORCHINA-LICENSE.txt
NFC_SITE_CODE = {"Jiuquan": "JQ", "Xichang": "XSC", "Taiyuan": "TYSC", "Wenchang": "WEN", "Hainan commercial": "HCSLS"}


def _veh_key(v: str | None) -> str:
    """A vehicle name for comparing: GCAT lists LM-11S as LM-11 and Zhuque-2E as Zhuque-2."""
    return re.sub(r"(?<=\d)[SE]$", "", v or P.NOT_KNOWN)


def _other_vehicle(a: str | None, b: str | None) -> bool:
    """True when both vehicles are read and neither name starts with the other ("Pegasus" is "Pegasus XL"); a charted
    name starting "Unknown" is not read."""
    if not a or not b or P.NOT_KNOWN in (a, b) or a.upper().startswith("UNKNOWN"):
        return False
    x, y = _veh_key(a).upper(), _veh_key(b).upper()
    return not (x.startswith(y) or y.startswith(x))


def same_vehicle(a: str | None, b: str | None) -> bool | None:
    """True or False when both names are read; None when either is not known ("LM-6A or 4B" is not read)."""
    if not a or not b or P.NOT_KNOWN in (a, b) or " OR " in a.upper() or " OR " in b.upper():
        return None
    return _veh_key(a) == _veh_key(b)


def nfc_vehicle(x: dict) -> str:
    """Launch's name for a NotamForChina launch's vehicle, read again from the Chinese name (nfc.json written before
    nfc.vehicle read 长征二号F has LM-2 for it)."""
    raw = NFC.vehicle(x.get("vehicle_zh")) or x.get("vehicle")
    return P.vehicle(raw) if raw else P.NOT_KNOWN


def ring_gap_nm(a: list, b: list) -> float:
    """The farthest any corner of either ring lies from the nearest corner of the other, NM."""
    return round(max(history._ring_distance_nm(a, b), history._ring_distance_nm(b, a)), 1)


def fold_windows(notices: list[dict]) -> list[dict]:
    """A launch's notices with each sheet row (FIR, window; a number from late 2023) folded into the area charted for
    it on the map, where that FIR has exactly one charted area and one sheet row (older maps name the FIR only, and
    one area may span two FIRs, "ZHWH/ZPKM"). Anything less certain stays a notice of its own."""
    out = [dict(n) for n in notices if n.get("ring")]
    rows = [n for n in notices if not n.get("ring")]
    charted: dict[str, list[int]] = {}
    for i, n in enumerate(out):
        for f in (n.get("fir") or "").split("/"):
            if f:
                charted.setdefault(f, []).append(i)
    per_fir: dict[str, int] = {}
    for n in rows:
        per_fir[n.get("fir") or ""] = per_fir.get(n.get("fir") or "", 0) + 1
    rest = []
    for n in rows:
        hits = charted.get(n.get("fir") or "", [])
        c = out[hits[0]] if len(hits) == 1 and per_fir[n.get("fir") or ""] == 1 else None
        if c is None or (c.get("number") and n.get("number") and c["number"] != n["number"]):
            rest.append(dict(n))
            continue
        c["number"] = c.get("number") or n.get("number")
        if n.get("start"):
            c["start"] = min(x for x in (c.get("start"), n["start"]) if x)
            c["end"] = max(x for x in (c.get("end"), n.get("end")) if x) if (c.get("end") or n.get("end")) else None
        c["folded"] = True
    return out + rest


def nfc_notices(launches: list[dict], chart_events: list[dict]) -> list[dict]:
    """One list of notices for a record from its NotamForChina launches (a launch can be in it twice: three map files
    for one flight), each notice once. A notice that is charted under the same NOTAM number stays here
    only as a check (`chart`, and `gap_nm` from the charted area), without a ring to draw unless none is charted."""
    chart_idx: dict[str, dict] = {}
    for num, firs in chart_notice_keys(chart_events):
        chart_idx.setdefault(num, {}).setdefault(firs, set()).add(num)
    chart_rings: dict[str, list] = {}
    for e in chart_events:
        for a in e.get("areas") or []:
            if a.get("notam") and a.get("ring"):
                chart_rings.setdefault(a["notam"], []).append(a["ring"])
    out, by_key = [], {}
    for x in launches:
        for n in fold_windows(x.get("notices") or []):
            key = ((n["number"], n.get("fir")) if n.get("number") else
                   (n.get("fir"), n.get("label"), tuple((n.get("ring") or [[None]])[0]), n.get("start")))
            if key in by_key:
                old = by_key[key]
                for k in ("ring", "start", "end", "fir", "label"):
                    if not old.get(k) and n.get(k):
                        old[k] = n[k]
                continue
            rec = {k: n.get(k) for k in ("fir", "number", "label", "start", "end", "ring")}
            if n.get("folded"):
                rec["folded"] = True
            by_key[key] = rec
            out.append(rec)
    for n in out:
        if n["number"] and _key_hits((n["number"], _firs(n.get("fir"))), chart_idx):
            n["chart"] = True
            if n["ring"] and chart_rings.get(n["number"]):
                n["gap_nm"] = min(ring_gap_nm(n["ring"], t) for t in chart_rings[n["number"]])
                n["ring"] = None
        if not n["ring"]:
            n.pop("ring")
    return out


def _firs(*vals) -> frozenset:
    return frozenset(f for v in vals for f in re.split(r"[/\s,]+", v or "") if f)


def chart_notice_keys(evs: list[dict]) -> set[tuple]:
    """(number, FIRs) of every numbered notice on the charted events (the Q-line's FIR and the A) locations)."""
    return {(n["number"], _firs((n.get("q") or {}).get("fir"), *(n.get("locations") or [])))
            for e in evs for n in e.get("notams") or [] if n.get("number")}


def nfc_notice_keys(x: dict) -> set[tuple]:
    return {(n["number"], _firs(n.get("fir"))) for n in x.get("notices") or [] if n.get("number")}


def _key_hits(k: tuple, idx: dict[str, dict]) -> set:
    """What `idx` ({number: {FIRs: values}}) holds under the same number and a shared FIR. A number is unique only
    within a FIR's series, so it matches across FIRs only where one side names none."""
    out = set()
    for firs, vals in (idx.get(k[0]) or {}).items():
        if not firs or not k[1] or firs & k[1]:
            out |= vals
    return out


def _nfc_join(doc: dict | None, gcat_recs: list[dict], g_info: dict) -> tuple[dict, list, dict]:
    """{GCAT tag: [NotamForChina launches]}, the launches that join none, and counts. A launch with no time has no
    place in a list by time and is left out (counted)."""
    counts = {"launches": 0, "undated": 0, "by_tag": 0, "tag_refused": 0, "by_vehicle": 0, "by_slip": 0}
    if not doc:
        return {}, [], counts
    cn = [g for g in gcat_recs if g.get("country") == "CN" or (g.get("site") or {}).get("country") == "CN"]
    by_tag = {g["tag"]: g for g in gcat_recs}
    joined: dict[str, list] = {}
    pending = []
    for x in doc.get("launches") or []:
        counts["launches"] += 1
        if not x.get("time"):
            counts["undated"] += 1
            continue
        x = {**x, "veh": nfc_vehicle(x)}
        g = by_tag.get(x.get("gcat") or "")
        if g and same_vehicle(x["veh"], g_info[g["id"]]["vehicle"]) is False:
            counts["tag_refused"] += 1  # two of the sheet's blocks a few minutes apart, one with another vehicle
            g = None
        if g:
            counts["by_tag"] += 1
            joined.setdefault(g["tag"], []).append({**x, "join": {"by": "tag"}})
        else:
            pending.append(x)
    loose = []
    for x in pending:
        best = None
        codes = NFC.GCAT_SITES.get(x.get("site") or "", set())
        for g in cn:
            h = _hours_apart(x["time"], g_info[g["id"]]["time"])
            if h is None or not same_vehicle(x["veh"], g_info[g["id"]]["vehicle"]):
                continue
            if h <= NFC_HOURS:
                cand = (0, h, g)
            elif h <= NFC_SLIP_HOURS and g.get("site_code") in codes and g["tag"] not in joined:
                cand = (1, h, g)
            else:
                continue
            if best is None or cand[:2] < best[:2]:
                best = cand
        if best:
            slip, h, g = best
            counts["by_slip" if slip else "by_vehicle"] += 1
            joined.setdefault(g["tag"], []).append({**x, "join": {"by": "slip" if slip else "vehicle", "hours": round(h, 1)}})
        else:
            loose.append(x)
    return joined, loose, counts


# ---------- Joey0609/notams ----------
# history/joey.json (joey.py): launch-related NOTAMs, mostly China's and its downrange FIRs', Dec 2020 onward, with
# their text and areas. Each notice goes to one record:
#   1. by NOTAM: a notice that the charted notices or NotamForChina hold (same number and a shared FIR; a number is
#      unique only within a FIR's series) goes to the record that holds it;
#   2. by window and place: else to the GCAT launch whose time lies inside the notice's window, within JOEY_TOL_HOURS
#      either side, whose country is the notice's (the state its text names, else the issuing FIR's state when GCAT
#      lists launches by that state; else any), and whose pad lies within JOEY_NM of the notice's area. Of several,
#      the nearest pad, then the nearest in time; a window over JOEY_LONG_HOURS (a launch period weeks long) joins
#      only when one launch qualifies. A notice with no area joins only when one launch qualifies. When several
#      launches qualify, those whose vehicle has the closure signature come first (`signature_joins`: a notice area
#      within JOEY_SIG_NM of one of the notice's areas, on a notice NotamForChina lists for, or a first window pass
#      joins to, an earlier launch of that vehicle); with none, all stay (9 Dec 2026; back-test part B, 700 notices:
#      right 612 -> 617, wrong 15 -> 10).
#      One no launch joins goes to the one flight, missile or sounding rocket, GCAT dates that day with no time, when
#      the flight's own state issued it (day_join(), marked `day_only`).
#   3. else it joins nothing and is counted (`joey_unjoined`); no record is made for it.
# On a record the charted text comes first: a Joey notice that is also charted is a check under it (`chart`, and
# `gap_nm` from the charted area) and its area is not drawn. NotamForChina's notice that Joey also holds becomes the
# check (`joey`, `gap_nm`) and Joey's area is drawn, since Joey's comes with the notice's text.

JOEY_TOL_HOURS = 2     # replaced notices for a slip of an hour or two stay with the launch
JOEY_NM = 5000         # Jiuquan to the Australian FIR's drop zones for Chinese launches is 4,300-4,900 NM
JOEY_LONG_HOURS = 7 * 24
JOEY_SIG_NM = 60       # payloads.SIG_NM: a past notice area this near one of the notice's areas is the same place
SEA_LICENCE_FILE = "data/RU-NAVWARN-LICENSE.txt"       # the site's copy of history/RU-NAVWARN-LICENSE.txt
JOEY_LICENCE_FILE = "data/JOEY-NOTAMS-LICENSE.txt"   # the site's copy of history/JOEY-NOTAMS-LICENSE.txt


def joey_firs(n: dict) -> frozenset:
    return _firs(n.get("fir") if n.get("fir") != "ZXXX" else None, *(n.get("locations") or []))


def joey_actor(n: dict, launching: set) -> str | None:
    """The state a notice is for: the one its text names, else the issuing FIR's state if it launches."""
    if n.get("named_states"):
        return n["named_states"][0]
    return n.get("issuing_state") if n.get("issuing_state") in launching else None


def _ring_centres(n: dict) -> list[tuple[float, float]]:
    return [notam.centroid(r) for r in n.get("rings") or [] if len(r) >= 3]


def signature_index(notices: list[dict], tags: dict, g_info: dict) -> dict:
    """{vehicle: [(launch time, [area centres])]} by time, from the notices `tags` ({number: {FIRs: {GCAT tag}}},
    NotamForChina's list) puts on exactly one GCAT launch: the places each vehicle's past notices closed."""
    by_tag = {gid.split(":", 1)[1]: gi for gid, gi in g_info.items() if gid.startswith("gcat:")}
    idx: dict = {}
    for n in notices:
        cs = _ring_centres(n)
        hits = _key_hits((n.get("number"), joey_firs(n)), tags) if cs and n.get("number") else set()
        gi = by_tag.get(next(iter(hits))) if len(hits) == 1 else None
        if gi and gi.get("vehicle") and gi.get("time"):
            idx.setdefault(gi["vehicle"], []).append((gi["time"], cs))
    for v in idx.values():
        v.sort(key=lambda x: x[0])
    return idx


def signature_joins(notices: list[dict], gcat_recs: list[dict], g_info: dict, launching: set, listed: dict,
                    own_state_sub: bool = False) -> list:
    """joey_window_join for each notice, in two passes: the first without the signature; its joins of the notices
    `listed` does not hold, with the listed ones, give signature_index; the second pass reads it."""
    first = [joey_window_join(n, gcat_recs, g_info, launching, own_state_sub=own_state_sub) for n in notices]
    tags = {k: {f: set(v) for f, v in d.items()} for k, d in listed.items()}
    for n, (tag, _) in zip(notices, first):
        if tag and n.get("number") and not _key_hits((n["number"], joey_firs(n)), listed):
            tags.setdefault(n["number"], {}).setdefault(joey_firs(n), set()).add(tag)
    sig = signature_index(notices, tags, g_info)
    return [joey_window_join(n, gcat_recs, g_info, launching, sig, own_state_sub=own_state_sub) for n in notices]


def _has_signature(past: list | None, before: str, centres: list) -> bool:
    for t, cs in past or []:
        if t >= before:
            return False
        if any(notam.haversine_nm(a[0], a[1], b[0], b[1]) <= JOEY_SIG_NM for a in cs for b in centres):
            return True
    return False


def joey_window_join(n: dict, gcat_recs: list[dict], g_info: dict, launching: set, sig: dict | None = None,
                     own_state_sub: bool = False):
    """(GCAT tag, join) for a notice by window and place (rule 2 above), or (None, reason). `sig`
    (signature_index): of several launches in the window, those whose vehicle has the closure signature come first.
    `own_state_sub`: a launch that is not orbital qualifies only when the notice's issuing state (its FIR's) is the
    launch's own, whether or not that state launches to orbit; a state the text names does not count. With it, a
    schedule that reads (notam.schedule_windows) is kept to as well: the launch must fall within JOEY_TOL_HOURS of one of the
    notice's own openings, not only between its first and last."""
    start, end = _dt(n.get("start")), _dt(n.get("end"))
    if not (start and end):
        return None, "no window"
    tol = timedelta(hours=JOEY_TOL_HOURS)
    lo, hi = start - tol, end + tol
    opens = notam.schedule_windows(n.get("schedule"), n["start"], n["end"]) if own_state_sub and n.get("schedule") else None
    opens = [(_dt(a) - tol, _dt(b) + tol) for a, b in opens or []]
    actor = joey_actor(n, launching)
    own = n.get("issuing_state") if own_state_sub else None
    centres = _ring_centres(n)
    cands = []
    for g in gcat_recs:
        gi = g_info[g["id"]]
        t = _dt(gi["time"])
        if not t or not (lo <= t <= hi) or not g.get("time"):
            continue
        if opens and not any(a <= t <= b for a, b in opens):
            continue
        if actor and g.get("country") != actor:
            continue
        if own_state_sub and gi.get("kind", P.ORBITAL) != P.ORBITAL and (not own or g.get("country") != own):
            continue
        d = None
        if centres and gi["pad"]:
            d = min(notam.haversine_nm(la, lo_, gi["pad"][1], gi["pad"][0]) for la, lo_ in centres)
            if d > JOEY_NM:
                continue
        cands.append((d if d is not None else 0, abs((t - start).total_seconds()) / 3600, g, d))
    if not cands:
        return None, "no launch in the window"
    long = (end - start).total_seconds() / 3600 > JOEY_LONG_HOURS
    if len(cands) > 1 and (long or not centres):
        return None, "several launches in the window"
    n_cands, signed = len(cands), False
    if len(cands) > 1 and sig:
        keep = [c for c in cands if _has_signature(sig.get(g_info[c[2]["id"]].get("vehicle")), n["start"], centres)]
        if keep and len(keep) < len(cands):
            cands, signed = keep, True
    best = min(cands, key=lambda c: (c[0], c[1]))
    t = _dt(g_info[best[2]["id"]]["time"])
    return best[2]["tag"], {"by": "window", "nm": None if best[3] is None else round(best[3]),
                            "after_start_h": round((t - start).total_seconds() / 3600, 2),
                            "candidates": n_cands, **({"signature": True} if signed else {})}


DAY_JOIN_H = 24        # a notice open longer than this says too little of a flight GCAT dates only to the day
DAY_JOIN_REACH = 1.25  # ... and its nearest area lies no farther out than this times the range GCAT gives the flight


def day_join(n: dict, noticed: list[dict], g_info: dict):
    """(GCAT tag, join) for a notice no timed launch joined (joey_window_join) and a flight GCAT gives a date and no time,
    or (None, reason). The notice has an area, is open DAY_JOIN_H or less, opens on that UTC date, and was issued by the
    flight's own state; the pad lies within JOEY_NM of the area and, where GCAT gives a range, within DAY_JOIN_REACH times
    it. The flight must be the only one of that state the notice could be for: a second flight that day, or a timed one
    in the window within JOEY_NM, joins nothing. `noticed`: the GCAT launches announced by notices (none fired in combat)."""
    start, end = _dt(n.get("start")), _dt(n.get("end"))
    centres, state = _ring_centres(n), n.get("issuing_state")
    if not (start and end and centres and state) or not timedelta(0) < end - start <= timedelta(hours=DAY_JOIN_H):
        return None, "no launch in the window"
    tol, cands = timedelta(hours=JOEY_TOL_HOURS), []
    for g in noticed:
        gi = g_info[g["id"]]
        if g.get("country") != state or not gi["pad"]:
            continue
        t = _dt(gi["time"])
        if not t or not (start - tol <= t <= end + tol if g.get("time") else t.date() == start.date()):
            continue
        d = min(notam.haversine_nm(la, lo, gi["pad"][1], gi["pad"][0]) for la, lo in centres)
        if d <= min(JOEY_NM, DAY_JOIN_REACH * g["range_km"] / 1.852 if g.get("range_km") else JOEY_NM):
            cands.append((d, g))
    if len(cands) != 1 or cands[0][1].get("time"):
        return None, "several launches in the window" if len(cands) > 1 else "no launch in the window"
    d, g = cands[0]
    return g["tag"], {"by": "window", "nm": round(d), "candidates": 1, "day_only": True}


def far_join(n: dict, gcat_recs: list[dict], g_info: dict):
    """(GCAT tag, join) for a notice whose areas all lie beyond JOEY_NM of the pads its window holds, or (None, reason).
    A far debris area (a stage falling south of Tasmania for a launch from Plesetsk) is too far for the window join's
    distance limit. It joins the one timed orbital launch, of a state the notice's text names, whose time its window
    holds (JOEY_TOL_HOURS either side, its own openings where its schedule reads), whose pad lies beyond JOEY_NM of
    every area, and whose ground track at GCAT's inclination (either branch, live.track_fit) passes within
    live.TRACK_NM of an area's edge in the first revolution, at a time the area's window allows. A notice that names
    no state, or that two such launches fit, joins nothing. Marked `by` "track", with the track's `inc`, `t_min`, `nm`."""
    start, end = _dt(n.get("start")), _dt(n.get("end"))
    named, rings = set(n.get("named_states") or []), [r for r in n.get("rings") or [] if len(r) >= 3]
    if not (start and end and named and rings):
        return None, "no launch in the window"
    tol = timedelta(hours=JOEY_TOL_HOURS)
    opens = notam.schedule_windows(n.get("schedule"), n["start"], n["end"]) if n.get("schedule") else None
    windows = [(_dt(a), _dt(b)) for a, b in opens] if opens else [(start, end)]
    centres = _ring_centres(n)
    fits = []
    for g in gcat_recs:
        gi = g_info[g["id"]]
        t = _dt(gi["time"])
        if (not t or not g.get("time") or not g.get("inc") or g.get("country") not in named or not gi["pad"]
                or gi.get("kind", P.ORBITAL) != P.ORBITAL or not any(a - tol <= t <= b + tol for a, b in windows)):
            continue
        d = min(notam.haversine_nm(la, lo, gi["pad"][1], gi["pad"][0]) for la, lo in centres)
        if d <= JOEY_NM:
            continue
        lat, lon = gi["pad"][1], gi["pad"][0]
        hits = [f for north in (True, False) for r in rings
                if (f := live_track_fit(lat, lon, t, [(g["inc"], north)], r, windows))]
        if hits:
            best = min(hits, key=lambda f: f["nm"])
            fits.append((g, d, best, t))
    if len(fits) != 1:
        return None, "several launches in the window" if fits else "no launch in the window"
    g, d, f, t = fits[0]
    return g["tag"], {"by": "track", "nm": round(d), "after_start_h": round((t - start).total_seconds() / 3600, 2),
                      "candidates": 1, "track": {k: f[k] for k in ("inc", "north", "t_min", "nm")}}


def joey_notices(xs: list[dict], chart_events: list[dict]) -> list[dict]:
    """A record's Joey notices for the page, each once; one that is charted is a check (`chart`, `gap_nm`)."""
    chart_idx: dict[str, dict] = {}
    for num, firs in chart_notice_keys(chart_events):
        chart_idx.setdefault(num, {}).setdefault(firs, set()).add(num)
    chart_rings: dict[str, list] = {}
    for e in chart_events:
        for a in e.get("areas") or []:
            if a.get("notam") and a.get("ring"):
                chart_rings.setdefault(a["notam"], []).append(a["ring"])
    out, seen = [], set()
    for n in xs:
        if n["id"] in seen:
            continue
        seen.add(n["id"])
        rec = {k: n.get(k) for k in ("id", "number", "part", "fir", "locations", "q_code", "start", "end", "schedule",
                                     "lower", "upper", "issuing_state", "named_states", "created", "text", "rings")}
        rec["join"] = n.get("join")
        if _key_hits((n["number"], joey_firs(n)), chart_idx):
            rec["chart"] = True
            if rec["rings"] and chart_rings.get(n["number"]):
                rec["gap_nm"] = min(ring_gap_nm(a, t) for a in rec["rings"] for t in chart_rings[n["number"]])
            rec["rings"] = []
            rec.pop("text")  # the charted copy carries it
        if not rec["rings"]:
            rec.pop("rings")
        out.append(rec)
    return out


def joey_over_nfc(nfc_nn: list[dict], joey_nn: list[dict]) -> int:
    """NotamForChina's notices that a Joey notice on the same record also holds become a check under it."""
    idx: dict[str, dict] = {}
    for j in joey_nn:
        if not j.get("chart"):
            idx.setdefault(j["number"], {}).setdefault(joey_firs(j), []).append(j)
    n_over = 0
    for x in nfc_nn:
        if not x.get("number") or x.get("chart"):
            continue
        hits = [j for firs, js in (idx.get(x["number"]) or {}).items()
                if not firs or not _firs(x.get("fir")) or firs & _firs(x.get("fir")) for j in js]
        if not hits:
            continue
        x["joey"] = True
        n_over += 1
        rings = [r for j in hits for r in j.get("rings") or []]
        if x.get("ring") and rings:
            x["gap_nm"] = min(ring_gap_nm(x["ring"], r) for r in rings)
            x.pop("ring")
    return n_over


# ---------- NOTAM texts quoted on forums ----------
# history/nsf_notams.json (NASASpaceflight) and nk_notams.json (Novosti Kosmonavtiki), one list (nsfnotams.merge): notices
# members of the forums quoted in full, read from the Internet Archive's copies of their pages, 2012 on; the only source here of Russia's and Kazakhstan's launch and missile notices before
# 16 Nov 2026. A cancellation and a window over FORUM_MAX_DAYS are left out (as joey.launch_related). Each notice goes
# to one record:
#   1. by NOTAM: a notice the charted notices, Joey0609/notams or NotamForChina hold (same number, a shared FIR) goes
#      to the record that holds it. Under a charted or a Joey0609 copy it is a check (`held`), its text and area not
#      shown again; NotamForChina's copy of it becomes the check, since the forum's carries the text;
#   2. by window and place, as Joey0609's (joey_window_join, with the closure signature), but to any GCAT launch
#      announced by notices: orbital, suborbital and missile tests (a missile fired in combat, none). A suborbital
#      launch or missile qualifies only for a notice its own state issued (`own_state_sub`): without that, an orbital
#      launch's downrange notice (another state's FIR, often naming the launching state), its launch slipped past the
#      window, went to any sounding rocket or missile within JOEY_NM in it (18 Dec 2026: 22 of 24 such joins wrong,
#      and 6 of 8 when a state the text names counted). A notice none joins goes to a flight GCAT gives a date and
#      no time (day_join()); one whose areas lie beyond JOEY_NM goes to the one launch of a state its text names
#      whose ground track passes the area in the window (far_join(), launch-1.80);
#   3. else it joins nothing and is counted (`unjoined`, by year and reason).

# A flown launch's path (launch-1.85): the sea warnings and forum-quoted notices joined to it that Russia issued are
# areas of its path, beside its other notices' (SEA_FORUM_AREAS with RU_ONLY); other states' are drawn and listed only.
# Leave-one-out on the History list (docs/validation/sea-forum-paths.md): with Russia's, 48 of 62 paths end within 5
# degrees of the flown heading, against 24 without; with every state's, 584 of 982 against 668. The other switches are
# tools/backtest_sea_paths.py's and stay as set here in every build: OWN_INC off estimates a flown launch's path
# without its own inclination, SEA_ONLY and FORUM_ONLY take one source's areas alone.
SEA_FORUM_AREAS = True
RU_ONLY = True
OWN_INC = True
SEA_ONLY = FORUM_ONLY = False

FORUM_MAX_DAYS = 62    # joey.MAX_DAYS: longer than this is not one launch's notice
FORUM_NO_FIR_DAYS = 14  # a quote with no FIR joins a record by its number alone only this near the launch's date


def forum_kept(n: dict) -> str | None:
    """None when a forum notice can join a launch, else why not."""
    if n.get("type") == "cancel":
        return "cancellation"
    h = _hours_apart(n.get("start"), n.get("end"))
    if h is not None and h > FORUM_MAX_DAYS * 24:
        return f"window over {FORUM_MAX_DAYS} days"
    return None


def forum_targets(doc: dict | None, gcat_recs: list[dict], g_info: dict, launching: set, listed: dict,
                  held: dict[str, tuple[dict, str]]) -> tuple[dict, dict]:
    """{target ("chart:<id>", "gcat:<tag>", "nfc:<id>"): [forum notices with `join`]} and counts. `listed`: the
    NOTAM index signature_joins reads ({number: {FIRs: {GCAT tag}}}); `held`: {"chart"|"joey"|"nfc": ({number:
    {FIRs: {target}}}, ...)} in that order of rank."""
    counts = {"notices": 0, "left_out": {}, "by_notam": {}, "by_window": 0, "window_several": 0,
              "window_by_kind": {}, "unjoined": 0, "unjoined_by_year": {}, "unjoined_why": {}}
    out: dict[str, list] = {}
    if not doc:
        return out, counts
    xs = []
    for n in doc.get("notices") or []:
        counts["notices"] += 1
        why = forum_kept(n)
        if why:
            counts["left_out"][why] = counts["left_out"].get(why, 0) + 1
        else:
            xs.append(n)
    wins = signature_joins(xs, gcat_recs, g_info, launching, listed, own_state_sub=True)
    wins = [w if w[0] or w[1] != "no launch in the window" else day_join(n, gcat_recs, g_info) for n, w in zip(xs, wins)]
    wins = [w if w[0] or w[1] != "no launch in the window" else far_join(n, gcat_recs, g_info) for n, w in zip(xs, wins)]
    kind_of = {g["tag"]: g_info[g["id"]].get("kind") for g in gcat_recs}
    time_of = {"gcat:" + g["tag"]: _dt(g_info[g["id"]].get("time")) for g in gcat_recs}

    def near(n, target):      # a quote that names no FIR shares its number with other states' notices: the launch's date decides
        t, a, b = time_of.get(target), _dt(n.get("start")), _dt(n.get("end"))
        days = timedelta(days=FORUM_NO_FIR_DAYS)
        return bool(joey_firs(n)) or not (t and a and b) or a - days <= t <= b + days

    for n, (tag, j) in zip(xs, wins):
        key = (n["number"], joey_firs(n))
        for via, idx in held.items():
            hits = {t for t in _key_hits(key, idx) if near(n, t)}
            if hits:
                out.setdefault(sorted(hits)[0], []).append({**n, "join": {"by": "notam"}, "held_by": via})
                counts["by_notam"][via] = counts["by_notam"].get(via, 0) + 1
                break
        else:
            if tag:
                out.setdefault("gcat:" + tag, []).append({**n, "join": j})
                counts["by_window"] += 1
                counts["by_track"] = counts.get("by_track", 0) + (j["by"] == "track")
                counts["window_several"] += j["candidates"] > 1
                k = kind_of.get(tag) or P.NOT_KNOWN
                counts["window_by_kind"][k] = counts["window_by_kind"].get(k, 0) + 1
                continue
            counts["unjoined"] += 1
            y = (n.get("start") or "????")[:4]
            counts["unjoined_by_year"][y] = counts["unjoined_by_year"].get(y, 0) + 1
            counts["unjoined_why"][j] = counts["unjoined_why"].get(j, 0) + 1
    return out, counts


def forum_notices(xs: list[dict]) -> list[dict]:
    """A record's forum notices for the page, each once: the notice's fields, text and areas, and where it was quoted.
    One the charted notices or Joey0609 hold (`held`) keeps its number, FIRs, window and link only."""
    out, seen = [], set()
    for n in xs:
        if n["id"] in seen:
            continue
        seen.add(n["id"])
        rec = {k: n.get(k) for k in ("id", "number", "fir", "locations", "q_code", "start", "end", "schedule", "lower",
                                     "upper", "issuing_state", "state_basis", "named_states", "text", "rings", "ring_basis")}
        q = n.get("quoted") or {}
        rec["quoted"] = {k: q[k] for k in ("forum", "url", "archived", "posted_utc", "thread_title") if q.get(k)}
        rec["join"] = n.get("join")
        if n.get("held_by") in ("chart", "joey"):
            rec["held"] = n["held_by"]
            for k in ("text", "rings", "ring_basis", "lower", "upper", "schedule"):
                rec.pop(k)
        out.append({k: v for k, v in rec.items() if v not in (None, [], "")})
    return out


def forum_over_nfc(nfc_nn: list[dict], forum_nn: list[dict]) -> int:
    """NotamForChina's notices that a forum notice with text on the same record also holds become a check (`forum`)."""
    idx: dict[str, dict] = {}
    for f in forum_nn:
        if not f.get("held"):
            idx.setdefault(f["number"], {}).setdefault(joey_firs(f), []).append(f)
    n_over = 0
    for x in nfc_nn:
        if not x.get("number") or x.get("chart") or x.get("joey"):
            continue
        hits = [f for firs, fs in (idx.get(x["number"]) or {}).items()
                if not firs or not _firs(x.get("fir")) or firs & _firs(x.get("fir")) for f in fs]
        if not hits:
            continue
        x["forum"] = True
        n_over += 1
        rings = [r for f in hits for r in f.get("rings") or []]
        if x.get("ring") and rings:
            x["gap_nm"] = min(ring_gap_nm(x["ring"], r) for r in rings)
            x.pop("ring")
    return n_over


# ---------- Internet Archive copies (FAA space-operations TFRs, NGA warnings) ----------
# history/wayback.json (wayback.py). Each notice goes to at most one GCAT launch; none makes a record of its own.
#   FAA TFR: a window of at most WB_TFR_MAX_DAYS (a standing months-long area is not one launch's) holding the launch
#   time, WB_TOL_HOURS either side, with the launch's pad within WB_TFR_NM of one of the TFR's areas; nearest in time.
#   A TFR with no area read joins nothing.
#   NGA warning: one of its windows holding the launch time, WB_TOL_HOURS either side, with the pad within JOEY_NM of
#   one of its areas; nearest pad. A warning whose windows span more than WB_LONG_HOURS joins only when one launch
#   qualifies. A charted text naming the same warning ("HYDROPAC 1234/23") marks it `chart`.

WB_TOL_HOURS = 2
WB_TFR_NM = 100
WB_TFR_MAX_DAYS = 7
WB_LONG_HOURS = 7 * 24


def _centre_of(coords: list) -> tuple[float, float] | None:
    return notam.centroid(coords) if len(coords) >= 3 else ((coords[0][1], coords[0][0]) if coords else None)


def _timed(gcat_recs: list[dict], g_info: dict) -> tuple[list, list]:
    """GCAT launches with a time, sorted by it, and their times (for bisect)."""
    rows = sorted(((_dt(g_info[g["id"]]["time"]), g) for g in gcat_recs if g.get("time") and _dt(g_info[g["id"]]["time"])),
                  key=lambda x: x[0])
    return [t for t, _ in rows], [g for _, g in rows]


def _in_windows(timed: tuple[list, list], windows: list[tuple]) -> list[dict]:
    """The launches whose time lies in any window, WB_TOL_HOURS either side, each once."""
    times, recs = timed
    out, seen = [], set()
    for s, e in windows:
        lo = bisect.bisect_left(times, s - timedelta(hours=WB_TOL_HOURS))
        hi = bisect.bisect_right(times, e + timedelta(hours=WB_TOL_HOURS))
        for g in recs[lo:hi]:
            if g["id"] not in seen:
                seen.add(g["id"])
                out.append(g)
    return out


def wayback_join(windows: list[tuple], centres: list, max_nm: float, timed: tuple[list, list], g_info: dict,
                 by_time: bool):
    """(GCAT tag, join) or (None, reason). windows: [(start, end) datetimes]; centres: [(lat, lon)]."""
    if not windows:
        return None, "no window"
    if not centres:
        return None, "no area"
    cands = []
    for g in _in_windows(timed, windows):
        gi = g_info[g["id"]]
        t = _dt(gi["time"])
        if not gi["pad"]:
            continue
        w = next(((s, e) for s, e in windows if s - timedelta(hours=WB_TOL_HOURS) <= t <= e + timedelta(hours=WB_TOL_HOURS)), None)
        if not w:
            continue
        d = min(notam.haversine_nm(la, lo, gi["pad"][1], gi["pad"][0]) for la, lo in centres)
        if d > max_nm:
            continue
        cands.append((abs((t - w[0]).total_seconds()) / 3600, d, g, t - w[0]))
    if not cands:
        return None, "no launch in the window"
    span = (max(e for _, e in windows) - min(s for s, _ in windows)).total_seconds() / 3600
    if len(cands) > 1 and span > WB_LONG_HOURS:
        return None, "several launches in the window"
    best = min(cands, key=lambda c: (c[0], c[1]) if by_time else (c[1], c[0]))
    return best[2]["tag"], {"by": "window", "nm": round(best[1]), "after_start_h": round(best[3].total_seconds() / 3600, 2),
                            "candidates": len(cands)}


def wayback_targets(doc: dict | None, gcat_recs: list[dict], g_info: dict, chart_texts: str) -> tuple[dict, dict]:
    """{GCAT tag: [notices for the page]} and counts."""
    counts = {"tfrs": 0, "tfr_joined": 0, "nga": 0, "nga_joined": 0, "nga_chart": 0,
              "unjoined_why": {}, "joined_by_year": {}, "unjoined_by_year": {}}
    out: dict[str, list] = {}
    if not doc:
        return out, counts

    def tally(kind, when, tag, why):
        y = (when or "????")[:4]
        k = "joined_by_year" if tag else "unjoined_by_year"
        counts[k].setdefault(kind, {})
        counts[k][kind][y] = counts[k][kind].get(y, 0) + 1
        if not tag:
            counts["unjoined_why"][f"{kind}: {why}"] = counts["unjoined_why"].get(f"{kind}: {why}", 0) + 1

    timed = _timed(gcat_recs, g_info)
    # NGA warnings join by the nearest pad within JOEY_NM, too loose to tell a missile or a sounding rocket from an
    # orbital launch in the same window: they join orbital launches only. A TFR (WB_TFR_NM, nearest in time) joins any.
    timed_orbital = _timed([g for g in gcat_recs if g_info[g["id"]].get("kind", P.ORBITAL) == P.ORBITAL], g_info)
    for t in doc.get("tfrs") or []:
        counts["tfrs"] += 1
        s, e = _dt(t.get("start")), _dt(t.get("end"))
        windows = [(s, e)] if s and e and (e - s) <= timedelta(days=WB_TFR_MAX_DAYS) else []
        centres = [c for a in t.get("areas") or [] if (c := _centre_of(a["ring"]))]
        tag, j = wayback_join(windows, centres, WB_TFR_NM, timed, g_info, by_time=True)
        if s and e and not windows:
            tag, j = None, f"window over {WB_TFR_MAX_DAYS} days"
        tally("tfr", t.get("start") or t.get("list_date"), tag, j)
        if tag:
            counts["tfr_joined"] += 1
            out.setdefault(tag, []).append({"kind": "faa-tfr", "id": t["id"], "number": t.get("number"),
                                            "start": t.get("start"), "end": t.get("end"), "location": t.get("location"),
                                            "reason": t.get("reason"), "rings": [a["ring"] for a in t.get("areas") or []],
                                            "source": t.get("source"), "join": j})
    for w in doc.get("nga") or []:
        counts["nga"] += 1
        windows = [(_dt(x["start"]), _dt(x["end"])) for x in w.get("windows") or [] if _dt(x["start"]) and _dt(x["end"])]
        centres = [c for a in w.get("areas") or [] if (c := _centre_of(a["coords"]))]
        tag, j = wayback_join(windows, centres, JOEY_NM, timed_orbital, g_info, by_time=False)
        tally("nga", w.get("issued"), tag, j)
        if tag:
            counts["nga_joined"] += 1
            rec = {"kind": "nga", "id": w["id"], "issued": w.get("issued"), "hazard": w.get("hazard"),
                   "windows": w.get("windows"), "rings": [a["coords"] for a in w.get("areas") or [] if len(a["coords"]) >= 3],
                   "text": w.get("text"), "source": w.get("source"), "join": j}
            if w["id"] in chart_texts:
                rec["chart"] = True
                rec["rings"] = []
                rec.pop("text")
                counts["nga_chart"] += 1
            out.setdefault(tag, []).append(rec)
    return out, counts


# ---------- the index ----------

def _hours_apart(a: str | None, b: str | None) -> float | None:
    x, y = _dt(a), _dt(b)
    return abs((x - y).total_seconds()) / 3600 if x and y else None


def chart_window(e: dict) -> tuple[datetime, datetime] | None:
    """A charted event's window from its name: the time to the end day ("21-30 Apr", to the day's end) or the end time
    ("0900-1700", the next day when it is earlier); a single time is a window of no length."""
    t = _dt(e.get("time"))
    if not t or e.get("time_basis") in (None, "none"):
        return None
    hhmm = e.get("window_end_hhmm")
    hh, mm = (int(hhmm[:2]), int(hhmm[2:])) if hhmm and len(hhmm) == 4 and hhmm.isdigit() else (None, None)
    if hh is not None and (hh > 23 or mm > 59):
        hh = mm = None
    end = t
    if e.get("day_end"):
        y, m = t.year, t.month
        if e["day_end"] < t.day:
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        try:
            end = t.replace(year=y, month=m, day=e["day_end"], hour=23 if hh is None else hh, minute=59 if hh is None else mm)
        except ValueError:
            return t, t
    elif hh is not None:
        end = t.replace(hour=hh, minute=mm)
        if end < t:
            end += timedelta(days=1)
    return t, max(t, end)


def _site_reps(points: list[tuple[str, list[float]]]) -> dict[str, list[float]]:
    """Each site's representative pad: the median of the pads seen there (the charted notices, then Launch Library 2)."""
    by: dict[str, list] = {}
    for name, p in points:
        if name and p:
            by.setdefault(name, []).append(p)
    out = {}
    for name, ps in by.items():
        lons = sorted(p[0] for p in ps)
        lats = sorted(p[1] for p in ps)
        out[name] = [round(lons[len(lons) // 2], 4), round(lats[len(lats) // 2], 4)]
    return out


def chart_events(hist: dict) -> list[dict]:
    """The charted events with one record per id: the source holds a few events twice under names that differ only in
    case or spacing ("Arktika-M n°2" and "N°2"); their shapes are joined."""
    out, by = [], {}
    for e in hist.get("events") or []:
        if e["id"] not in by:
            by[e["id"]] = dict(e, areas=list(e.get("areas") or []), paths=list(e.get("paths") or []), copies=1)
            out.append(by[e["id"]])
            continue
        x = by[e["id"]]
        x["areas"] += e.get("areas") or []
        x["paths"] += e.get("paths") or []
        x["pad"] = x.get("pad") or e.get("pad")
        x["copies"] += 1
    return out


def _place(u: dict) -> str:
    """Launch Library 2's pad and location text, for naming the site ("Commercial LC-1" is Hainan commercial)."""
    return f"{u.get('pad') or u.get('pad_name') or ''} {u.get('location') or ''}"


def _closure_list(cl: list[dict]) -> list[dict]:
    return [{"ring": c["ring"], "area": c["area"], "level": c["level"], "window": c.get("window")} for c in cl]


def _closure_areas(pad, cl: list[dict]) -> list[dict]:
    """Stored closures as infer_path() areas, measured from the record's pad and tied by their window."""
    out = []
    for c in cl:
        la, lo = notam.centroid(c["ring"])
        out.append({"ring": c["ring"], "centroid": [round(lo, 4), round(la, 4)], "tie": A.TIE_WINDOW,
                    "notice": c["area"], "windows": [c["window"]] if c.get("window") else []})
    return _bear(pad, out)


def _bear(pad, areas: list[dict]) -> list[dict]:
    """Bearing and distance from the record's pad to each area that has a centroid. Always from the record's pad: a
    charted area carries the bearing the import took from the event's first point, which is stale when the pad was
    moved (`orient_paths`, or GCAT's pad for a pad at no site): the LM-6A of 13 Jan 2026 read its Taiyuan drop zone
    as 11 NM away at 74 deg, from a line start inside it, instead of 190 NM at 255 deg."""
    if not pad:
        return areas
    return [a if not a.get("centroid") else
            {**a, "azimuth": round(history.bearing(pad[1], pad[0], a["centroid"][1], a["centroid"][0]), 1),
             "downrange_nm": round(notam.haversine_nm(pad[1], pad[0], a["centroid"][1], a["centroid"][0]), 1)}
            for a in areas]


def _new_closure_areas(pad, cl: list[dict], listed: list[dict], time: str | None) -> list[dict]:
    """_closure_areas() less those another source already has at that place (within NFC_AGREE_NM) in a window that
    holds the launch: one notice from two sources is one area. An area there whose window misses the launch is
    another event's and does not count."""
    t = _dt(time)
    known = [a["centroid"] for a in listed if a.get("centroid") and A.time_holds(a, t)]
    return [a for a in _closure_areas(pad, cl)
            if not any(notam.haversine_nm(a["centroid"][1], a["centroid"][0], c[1], c[0]) <= NFC_AGREE_NM for c in known)]


# ---------- NASASpaceflight forum threads (nsf.py: NotamForChina's link list; the forum is never read) ----------
# A thread whose title gives a date joins a Chinese launch (record actor CN, launched): with a UTC time, the nearest
# launch within NSF_HOURS of it whose vehicle does not differ (LM-11H is LM-11); without one, the only launch that
# day (UTC, a day either side for the title's local date) of that vehicle that also shares a payload word with the
# title (an untimed title often carries a planned date that slipped: "Zhongxing-26 - CZ-7A - January 9, 2023" is not
# Shijian-23 on CZ-7A that night). A thread already linked from the launch's charted notices is not repeated.
# Undated threads (rumours, plans, general discussion) join nothing.
NSF_HOURS = 3
_NSF_GENERIC = {"and", "others", "other", "launch", "sat", "sats", "satellite", "satellites", "the", "with", "test",
                "long", "march", "maiden", "flight", "live", "failure", "mission", "net", "rideshare"}


def _words(*texts) -> set:
    return {w for t in texts for w in re.findall(r"[a-z]{3,}", (t or "").lower())} - _NSF_GENERIC


def _payload_words(r: dict) -> set:
    return _words(r.get("payload"), r.get("label"), *((r.get("payloads") or {}).get("names") or []))


def nsf_join(recs: list[dict], doc: dict | None, chart_topics: dict[str, set]) -> dict:
    if not doc:
        return {}
    cn = [(r, _dt(r["time"])) for r in recs if r.get("actor") == "CN" and r.get("status") == "launched" and r.get("time")]
    cn = [(r, t) for r, t in cn if t]
    counts = {"links": len(doc.get("links") or []), "dated": 0, "joined": 0, "already_charted": 0}
    for x in doc.get("links") or []:
        if not x.get("date"):
            continue
        counts["dated"] += 1
        day = datetime.fromisoformat(x["date"]).replace(tzinfo=timezone.utc)
        best = None
        if x.get("time"):
            at = day + timedelta(hours=int(x["time"][:2]), minutes=int(x["time"][3:]))
            c = [(abs((t - at).total_seconds()) / 3600, r) for r, t in cn
                 if not _other_vehicle(x.get("vehicle"), P.vehicle(r.get("vehicle")))]
            c = sorted((h, r["id"], r) for h, r in c if h <= NSF_HOURS)
            best = c[0][2] if c else None
        elif x.get("vehicle"):
            words = _words(re.split(r"\s+-\s+|,", x["title"])[0])
            c = [r for r, t in cn if abs((t.date() - day.date()).days) <= 1 and r.get("vehicle")
                 and not _other_vehicle(x["vehicle"], P.vehicle(r.get("vehicle"))) and words & _payload_words(r)]
            same_day = [r for r in c if _dt(r["time"]).date() == day.date()]
            best = same_day[0] if len(same_day) == 1 else c[0] if len(c) == 1 else None
        if not best:
            continue
        if x["topic"] in chart_topics.get(best["id"], set()):
            counts["already_charted"] += 1
            continue
        best.setdefault("forum", []).append({"url": x["url"], "title": x["title"]})
        counts["joined"] += 1
    counts["records"] = sum(1 for r in recs if r.get("forum"))
    return counts


def build_index(hist: dict, ledger: dict, upcoming: list[dict], corridors: list[dict], now: str,
                nfc_doc: dict | None = None, joey_doc: dict | None = None, wayback_doc: dict | None = None,
                world: "overfly.World | None" = None, nsf_doc: dict | None = None, forum_doc: dict | None = None,
                site_fixes: list[dict] | None = None, published: list[dict] | None = None,
                live: dict | None = None, owner_names: dict | None = None,
                pad_points: list[dict] | None = None, pad_fixes: list[dict] | None = None,
                sea_doc: dict | None = None, asat_doc: dict | None = None) -> dict:
    """The History tab's list (data/launches.json). `world` (overfly.World): when given, each record with a flight
    path gets `over`, the countries its ground track crosses (overfly.py). `site_fixes`: history/site_fixes.json's
    list (apply_site_fixes()). `published`: history/published_notices.json's list, closure areas no other source
    carries, each checked against a published copy of its notice and given to its GCAT launch by tag
    (`published_notices`; their areas are the launch's own, `ascent.TIE_NOTAM`). `live`: {matches, areas} of this
    run's snapshot, for the scheduled launches' paths through their live closure areas (live_paths()). `forum_doc`:
    history/nsf_notams.json, the NOTAM texts quoted on the NASASpaceflight forum (forum_targets()). `sea_doc`:
    history/sea_warnings.json, sea and coastal warnings (seawarn.targets(), seawarn.sets()).
    `asat_doc`: history/asat_tests.json (asat.attach(): the listed ASAT tests, and records of their own for the older
    ones, out["asat"])."""
    pub_by: dict[str, list] = {}
    for x in published or []:
        pub_by.setdefault(x["tag"], []).append(x)
    sites = ledger.get("sites") or {}
    nowdt = _dt(now)
    events = [orient_paths(e, sites) for e in chart_events(hist)]
    all_copies: dict[str, list] = {}
    for e in hist.get("events") or []:
        all_copies.setdefault(e["id"], []).append(e)
    bands_by_site = site_bands(corridors, sites)
    stored: dict = {}   # one per ring: a ring stored under both id forms, should a notice's order change, is one area
    for c in ledger.get("closures") or []:
        _keep_closure(stored, (c["ll2"], c["area"], _ring_tag(c.get("ring"))), c)
    closures_by_ll2: dict[str, list] = {}
    for c in stored.values():
        closures_by_ll2.setdefault(c["ll2"], []).append(c)
    gcat, fixed = apply_site_fixes([r for r in ledger.get("launches") or [] if r.get("source") == "gcat"], sites,
                                   site_fixes)
    flown = [r for r in ledger.get("launches") or [] if r.get("source") == "ll2"]
    ll2_all = [u for u in upcoming or [] if u.get("id")]

    chart_site = {e["id"]: nearest_site(e["pad"][1], e["pad"][0], sites) for e in events if e.get("pad")}
    reps = _site_reps([(chart_site.get(e["id"]), e.get("pad")) for e in events] +
                      [(nearest_site(u["lat"], u["lon"], sites, place=_place(u)), [u["lon"], u["lat"]])
                       for u in ll2_all if u.get("lat") is not None])

    def g_site(g: dict) -> str | None:
        return (sites.get(g.get("site_code") or "") or {}).get("name") or P.site_name((g.get("site") or {}).get("name"))

    def g_pad(g: dict):
        name = g_site(g)
        if name in reps:
            return reps[name]
        s = g.get("site") or sites.get(g.get("site_code") or "")
        return [s["lon"], s["lat"]] if s and s.get("lat") is not None else None

    g_info = {}
    for g in gcat:
        progs, mtype = P.programmes(g.get("flight"), g.get("mission"), *g["payloads"]["names"],
                                    owners=g["payloads"].get("owners"))
        kind = P.launch_kind(g.get("kind"), g.get("category"))
        g_info[g["id"]] = {"site": g_site(g), "pad": g_pad(g), "progs": progs, "kind": kind,
                           "mtype": mtype if kind == P.ORBITAL else P.kind_mtype(kind, mtype, g.get("category")),
                           "vehicle": P.vehicle(g.get("vehicle_raw")),
                           "time": g.get("time") or (g["date"] + "T12:00:00Z")}

    # Charted events <-> GCAT launches. Pass 1: within MATCH_HOURS (a day when either has no time), near in place or
    # of the same country; a same-country launch farther than MATCH_NM only when the vehicles do not differ
    # (`_other_vehicle`; an ICBM charted at Wenchang joined Jiuquan's Lijian-1 before). Pass 2, for the rest: within
    # 72 hours, near in place and of the same vehicle or programme (a charted name often carries the scheduled time: a day early, or before a slip). A missile fired in combat
    # joins no charted event; any other suborbital launch joins in pass 1 only when near in place (a country's
    # missile firings are too many for "same country" to tell them apart). A charted event whose pad is at no
    # launch site (its path drawn from a point downrange, as Starship Flight 6 of 19 Nov 2024 from 219 NM out in
    # the Gulf) has no place to measure from: in pass 1 the same vehicle or programme stands in for "near", and the
    # record takes GCAT's pad. A sea or air launch that joins as before keeps its charted point.
    def candidates(e, second: bool):
        e_progs = set(P.programmes(e.get("payload"), e.get("label"))[0])
        e_veh = P.vehicle(e.get("vehicle"))
        no_site = bool(e.get("pad")) and chart_site.get(e["id"]) is None
        for g in gcat:
            gi = g_info[g["id"]]
            if gi["kind"] == P.COMBAT_LAUNCH:
                continue
            h = _hours_apart(e["time"], gi["time"])
            if h is None:
                continue
            sub = gi["kind"] != P.ORBITAL
            d = notam.haversine_nm(e["pad"][1], e["pad"][0], gi["pad"][1], gi["pad"][0]) if (e.get("pad") and gi["pad"]) else None
            same = (e_veh != P.NOT_KNOWN and e_veh == gi["vehicle"]) or bool(e_progs & set(gi["progs"]))
            if not second:
                tol = MATCH_HOURS if (e["time_basis"] == "time" and g.get("time")) else 30
                country = bool(not sub and e.get("actor") and e["actor"] == g.get("country"))
                near = (d is not None and d <= MATCH_NM) or (country and (d is None or same or not _other_vehicle(e_veh, gi["vehicle"])))
                by_vehicle = not near and no_site and same
                if h > tol or not (near or by_vehicle):
                    continue
            elif h > 72 or d is None or d > MATCH_NM or not same:
                continue
            info = {"hours": round(h, 1), "nm": None if d is None else round(d), "same": same, "pass": 2 if second else 1}
            if not second and by_vehicle:
                info["pad_at_no_site"] = True
            yield h + (0 if same else 1.5) + (d or 0) / 400, g["id"], info

    # The charted map is a notice source: its events never make a launch of their own. Each takes its best GCAT
    # launch, and several placemarks of one launch (one per notice, say) all join it. First within 3 h and near in
    # place (pass 1). Then by NOTAM (pass 0): an event holding a notice (same number, a shared FIR) that NotamForChina
    # lists for one GCAT launch joins it (the charted name or NotamForChina's sheet is a year or a month out now and
    # then, and the charted vehicle is a guess made before the launch); else one that Joey0609/notams' window join
    # puts on one GCAT launch, unless the vehicles differ. Then within 72 h, near and of the same vehicle (pass 2),
    # then by time and vehicle when the event has no pad (pass 4). An event no launch joins is a notice set.
    nfc_by_tag, nfc_loose, nfc_counts = _nfc_join(nfc_doc, gcat, g_info)
    chart_keys = {e["id"]: chart_notice_keys(all_copies.get(e["id"], [e])) for e in events}
    launching = {g.get("country") for g in gcat if g.get("country") and g_info[g["id"]]["kind"] == P.ORBITAL}
    # A missile fired in combat is announced by no notice: the archived TFRs and warnings join only the other GCAT
    # launches. Joey's notices are launch NOTAMs joined by window and a pad within JOEY_NM, too loose to tell a
    # missile or a sounding rocket from an orbital launch in the same window: by window they join orbital launches.
    gcat_noticed = [g for g in gcat if g_info[g["id"]]["kind"] != P.COMBAT_LAUNCH]
    gcat_orbital = [g for g in gcat if g_info[g["id"]]["kind"] == P.ORBITAL]
    joey_list = (joey_doc or {}).get("notices") or []
    nfc_tags: dict[str, dict] = {}
    for tag, xs in nfc_by_tag.items():
        for x in xs:
            for k in nfc_notice_keys(x):
                nfc_tags.setdefault(k[0], {}).setdefault(k[1], set()).add(tag)
    joey_win = signature_joins(joey_list, gcat_orbital, g_info, launching, nfc_tags)
    joey_win = [w if w[0] or w[1] != "no launch in the window" else day_join(n, gcat_noticed, g_info)
                for n, w in zip(joey_list, joey_win)]
    joey_tags: dict[str, dict] = {}
    for n, (tag, _) in zip(joey_list, joey_win):
        if tag:
            joey_tags.setdefault(n["number"], {}).setdefault(joey_firs(n), set()).add(tag)
    chart_to_g, join = {}, {}
    # A reviewed join (history/chart_reviews.json, history.review()) comes before every pass.
    for e in events:
        tag = (e.get("review") or {}).get("join")
        if tag and "gcat:" + tag in g_info:
            h = _hours_apart(e.get("time"), g_info["gcat:" + tag]["time"])
            chart_to_g[e["id"]] = "gcat:" + tag
            join[e["id"]] = {"hours": None if h is None else round(h, 1), "nm": None, "pass": "review", "by": "review",
                             "same": True, "note": e["review"].get("note")}
    usable = [e for e in events if e["kind"] in ("launch", "upcoming") and e.get("time") and e["time_basis"] != "none"]

    def by_place(second: bool):
        for e in usable:
            if e["id"] in chart_to_g:
                continue
            best = min(candidates(e, second), default=None, key=lambda c: c[0])
            if best:
                chart_to_g[e["id"]], join[e["id"]] = best[1], best[2]

    by_place(False)
    by_notam_counts = {"nfc": 0, "joey": 0, "vehicle_refused": 0, "several": 0}
    for e in events:
        if e["id"] in chart_to_g or not chart_keys[e["id"]]:
            continue
        hits, via = set(), None
        for via, idx in (("nfc", nfc_tags), ("joey", joey_tags)):
            hits = {t for k in chart_keys[e["id"]] for t in _key_hits(k, idx)}
            if hits:
                break
        if len(hits) != 1:
            by_notam_counts["several"] += len(hits) > 1
            continue
        gid = "gcat:" + next(iter(hits))
        sv = same_vehicle(P.vehicle(e.get("vehicle")), g_info[gid]["vehicle"])
        if sv is False and via == "joey":
            by_notam_counts["vehicle_refused"] += 1
            continue
        h = _hours_apart(e.get("time"), g_info[gid]["time"])
        chart_to_g[e["id"]] = gid
        join[e["id"]] = {"hours": None if h is None else round(h, 1), "nm": None, "pass": 0, "by": "notam", "via": via,
                         "same": bool(sv)}
        by_notam_counts[via] += 1
    nfc_counts["chart_by_notam"] = by_notam_counts["nfc"]
    by_place(True)
    gby = {g["id"]: g for g in gcat}

    # Pass 4: a charted event with no pad (no line was charted for it, and the pad is a line's first point) has no
    # place for passes 1-3 to measure from. It joins the GCAT launch of the same vehicle (else, where neither vehicle
    # differs, the same programme) and the same country, nearest in time, from NOPAD_EARLY_HOURS before its window
    # opens to NOPAD_HOURS after it closes (a charted name often carries a planned time a launch slipped from; a
    # launch before the window's notices is not theirs). A return or reentry joins nothing.
    nopad = 0
    for e in events:
        if e["id"] in chart_to_g or e.get("pad") or e["kind"] not in ("launch", "upcoming", "unknown"):
            continue
        win = chart_window(e)
        e_veh = P.vehicle(e.get("vehicle"))
        e_progs, e_mtype = P.programmes(e.get("payload"), e.get("label"))
        if not win or e_mtype == P.REENTRY or e.get("cancelled"):
            continue
        best = None
        for g in gcat:
            gi = g_info[g["id"]]
            t = _dt(gi["time"])
            if gi["kind"] == P.COMBAT_LAUNCH or not t or (e.get("actor") and g.get("country") and e["actor"] != g["country"]):
                continue
            sv = same_vehicle(e_veh, gi["vehicle"])
            if not (sv or (sv is None and set(e_progs) & set(gi["progs"]))):
                continue
            lo, hi = win
            h = (lo - t).total_seconds() / 3600 if t < lo else (t - hi).total_seconds() / 3600 if t > hi else 0.0
            if (t < lo and h > NOPAD_EARLY_HOURS) or (t > hi and h > NOPAD_HOURS):
                continue
            if best is None or h < best[0]:
                best = (h, g["id"], bool(sv))
        if best:
            chart_to_g[e["id"]] = best[1]
            join[e["id"]] = {"hours": round(best[0], 1), "nm": None, "pass": 4, "same": True, "no_pad": True,
                             "by": "vehicle" if best[2] else "programme"}
            nopad += 1
    g_to_chart: dict[str, list] = {}
    for e in events:
        if e["id"] in chart_to_g:
            g_to_chart.setdefault(chart_to_g[e["id"]], []).append(e)

    chart_by_key: dict[str, dict] = {}
    for eid, ks in chart_keys.items():
        for k in ks:
            chart_by_key.setdefault(k[0], {}).setdefault(k[1], set()).add(eid)
    # A NotamForChina launch that joined no GCAT launch joins the charted event holding one of its notices (its
    # notices go to the record that event's launch makes, or to the event's notice set). Else, before ledger_since
    # (where GCAT's list here does not reach), one unjoined charted event within NFC_HOURS, not of another vehicle,
    # at the same site when the vehicle is not read. Else a record of its own.
    nfc_by_chart: dict[str, list] = {}
    chart_free = [e for e in usable if e["id"] not in chart_to_g and (e.get("actor") or "CN") == "CN"]
    left, by_notam = [], 0
    for x in nfc_loose:
        hits = {eid for k in nfc_notice_keys(x) for eid in _key_hits(k, chart_by_key)}
        if len(hits) == 1:
            nfc_by_chart.setdefault(hits.pop(), []).append({**x, "join": {"by": "notam"}})
            by_notam += 1
            continue
        best = None
        if x["time"][:10] < (ledger.get("since") or LEDGER_SINCE):
            for e in chart_free:
                h = _hours_apart(x["time"], e["time"])
                sv = same_vehicle(x["veh"], P.vehicle(e.get("vehicle")))
                if h is None or h > NFC_HOURS or sv is False:
                    continue
                if sv is None and chart_site.get(e["id"]) != (sites.get(NFC_SITE_CODE.get(x.get("site") or "", "")) or {}).get("name"):
                    continue
                if best is None or h < best[0]:
                    best = (h, e)
        if best:
            nfc_by_chart.setdefault(best[1]["id"], []).append({**x, "join": {"by": "chart", "hours": round(best[0], 1)}})
        else:
            left.append(x)
    nfc_counts["by_notam"] = by_notam
    nfc_counts["by_chart"] = len(nfc_loose) - len(left) - by_notam
    nfc_loose = left

    # Joey0609/notams (see the Joey section above): each notice to a target, "chart:<event id>", "gcat:<tag>" or
    # "nfc:<NotamForChina launch id>", which the record loops below collect.
    nfc_key_target: dict[str, dict] = {}
    for tag, xs in nfc_by_tag.items():
        for x in xs:
            for k in nfc_notice_keys(x):
                nfc_key_target.setdefault(k[0], {}).setdefault(k[1], set()).add("gcat:" + tag)
    for eid, xs in nfc_by_chart.items():
        for x in xs:
            for k in nfc_notice_keys(x):
                nfc_key_target.setdefault(k[0], {}).setdefault(k[1], set()).add("chart:" + eid)
    for x in nfc_loose:
        for k in nfc_notice_keys(x):
            nfc_key_target.setdefault(k[0], {}).setdefault(k[1], set()).add("nfc:" + x["id"])
    joey_by: dict[str, list] = {}
    joey_counts = {"notices": 0, "by_notam_chart": 0, "by_notam_nfc": 0, "by_window": 0, "window_several": 0,
                   "unjoined": 0, "unjoined_by_year": {}, "unjoined_why": {}}
    for n, (tag, j) in zip(joey_list, joey_win):
        joey_counts["notices"] += 1
        key = (n["number"], joey_firs(n))
        hits = {"chart:" + eid for eid in _key_hits(key, chart_by_key)}
        how = "by_notam_chart"
        if not hits:
            hits, how = _key_hits(key, nfc_key_target), "by_notam_nfc"
        if hits:
            joey_by.setdefault(sorted(hits)[0], []).append({**n, "join": {"by": "notam"}})
            joey_counts[how] += 1
            continue
        if tag:
            joey_by.setdefault("gcat:" + tag, []).append({**n, "join": j})
            joey_counts["by_window"] += 1
            joey_counts["window_several"] += j["candidates"] > 1
            continue
        joey_counts["unjoined"] += 1
        y = (n.get("start") or "????")[:4]
        joey_counts["unjoined_by_year"][y] = joey_counts["unjoined_by_year"].get(y, 0) + 1
        joey_counts["unjoined_why"][j] = joey_counts["unjoined_why"].get(j, 0) + 1

    # Internet Archive copies (see that section above): FAA space-operations TFRs and NGA warnings, by GCAT tag.
    chart_texts = " ".join(t for e in hist.get("events") or [] for t in e.get("texts") or [])
    wb_by, wb_counts = wayback_targets(wayback_doc, gcat_noticed, g_info, chart_texts)

    # Sea and coastal warnings (seawarn.py); one the charted texts or the archive copies show already is left out.
    sea_held = {n["id"] for xs in wb_by.values() for n in xs} | {
        w["id"] for w in (sea_doc or {}).get("warnings") or [] if w["id"] in chart_texts}
    sea_by, sea_rest, sea_counts = seawarn.targets(sea_doc, [
        {"tag": g["tag"], "time": _dt(g["time"] or g["date"] + "T00:00:00Z"), "day": not g.get("time"),
         "orbital": g_info[g["id"]].get("kind", P.ORBITAL) == P.ORBITAL, "country": g.get("country"),
         "pad": g_info[g["id"]]["pad"]}
        for g in gcat_noticed if (g.get("time") or re.fullmatch(r"\d{4}-\d\d-\d\d", g.get("date") or ""))
        and g_info[g["id"]].get("kind") != P.COMBAT_LAUNCH], sea_held)

    # NOTAM texts quoted on the NASASpaceflight forum (see that section above), by target like Joey0609's.
    joey_key_target: dict[str, dict] = {}
    for t, ns in joey_by.items():
        for n in ns:
            joey_key_target.setdefault(n["number"], {}).setdefault(joey_firs(n), set()).add(t)
    listed = {k: {f: set(v) for f, v in d.items()} for k, d in nfc_tags.items()}
    for k, d in joey_tags.items():
        for f, v in d.items():
            listed.setdefault(k, {}).setdefault(f, set()).update(v)
    forum_by, forum_counts = forum_targets(
        forum_doc, gcat_noticed, g_info, launching, listed,
        {"chart": {k: {f: {"chart:" + e for e in v} for f, v in d.items()} for k, d in chart_by_key.items()},
         "joey": joey_key_target, "nfc": nfc_key_target})

    # The inclination of the last launch of the same programme (else the same vehicle, when its recent launches
    # agree) from the same site: for a launch whose own payloads have none yet, and for scheduled launches.
    # A geostationary or deep-space launch's inclination is its payload's final orbit's, so a launch listed to another
    # orbit borrows none of those (`high`): on 29 Dec 2026 the H3 of 10 Jan 2027, listed to LEO with a reconnaissance
    # payload, was drawn due east on Kirameki 3's 0.04 deg, where IGS R-8 before it flew to 97.3 deg.
    inc_hist: dict[tuple, list] = {}
    for g in gcat:
        gi = g_info[g["id"]]
        if g.get("inc") and gi["site"] and gi["kind"] == P.ORBITAL:
            x = (gi["time"], g["inc"], P.orbit_class(g.get("category")) in HIGH_ORBITS)
            for p in gi["progs"]:
                inc_hist.setdefault(("p", gi["site"], p), []).append(x)
            inc_hist.setdefault(("v", gi["site"], gi["vehicle"]), []).append(x)
    cls_hist = class_hist((g_info[g["id"]]["progs"], g_info[g["id"]]["time"], g.get("inc")) for g in gcat
                          if g_info[g["id"]]["kind"] == P.ORBITAL)

    def borrowed_inc(site, progs, veh, before, high=True):
        low = "" if high else " to neither a geostationary nor a deep-space orbit"
        def earlier(*key):
            return [x[:2] for x in inc_hist.get(key, []) if x[0] < before and (high or not x[2])]
        for p in progs or []:
            prior = sorted(x for s in (site, P.SITE_SIBLINGS.get(site)) for x in earlier("p", s, p))
            if prior:
                t, inc = prior[-1]
                return inc, f"inclination {inc:g}° of the last {p} launch from {site}{low} ({t[:10]}, GCAT)"
        prior = sorted(earlier("v", site, veh))[-5:]
        if len(prior) >= 3 and max(i for _, i in prior) - min(i for _, i in prior) <= 3:
            inc = prior[-1][1]
            return inc, f"inclination {inc:g}° of the last {len(prior)} {veh} launches from {site}{low}, which agree (GCAT)"
        return None, None

    def ll2_link(time: str | None, pad) -> dict | None:
        best = None
        for u in ll2_all + [{**f, "id": f["ll2"], "net": f["time"]} for f in flown]:
            h = _hours_apart(time, u.get("net"))
            if h is None or h > MATCH_HOURS or u.get("lat") is None or not pad:
                continue
            if notam.haversine_nm(pad[1], pad[0], u["lat"], u["lon"]) > MATCH_NM:
                continue
            if best is None or h < best[0]:
                best = (h, u)
        return best[1] if best else None

    recs, used_ll2 = [], set()

    def gcat_extra(r: dict, g: dict):
        """What GCAT says of a launch: a suborbital one's category, apogee and range, an orbital one's orbit
        reached, and a site given with a "?"."""
        if r["kind"] != P.ORBITAL:
            r["gcat_category"] = _dash(g.get("category")) or None
            for k in ("apogee_km", "range_km"):
                if g.get(k) is not None:
                    r[k] = g[k]
        elif g.get("orbit_km"):
            r["orbit_km"] = g["orbit_km"]
        if g.get("site_uncertain"):
            r["site_uncertain"] = True
        if g.get("site_fix"):
            r["site_fix"] = g["site_fix"]

    def ll2_kind(u: dict) -> str:
        """A Launch Library 2 launch's kind: suborbital by its orbit, crewed by its mission type."""
        if P.orbit_class(None, u.get("orbit")) == "Suborbital":
            return P.CREWED_SUB if u.get("mission_type") in ("Tourism", "Human Exploration") else P.SUBORBITAL
        return P.ORBITAL

    def add_nfc(r: dict, xs: list[dict], evs: list[dict]) -> list[dict]:
        """NotamForChina's notices on the record; returns its charted areas to draw (for the path estimate)."""
        if not xs:
            return []
        nn = nfc_notices(xs, evs)
        r["nfc"] = [x["id"] for x in xs]
        r["nfc_join"] = xs[0].get("join")
        r["nfc_notices"] = nn
        r["sources"].append("nfc")
        out = []
        for n in nn:
            if n.get("ring"):
                la, lo = notam.centroid(n["ring"])
                out.append({"ring": n["ring"], "centroid": [round(lo, 4), round(la, 4)], "tie": A.TIE_NOTAM,
                            "notice": "nfc:" + (n.get("number") or str(len(out))),
                            "windows": [[n.get("start"), n.get("end")]] if n.get("start") and n.get("end") else []})
        return out

    def add_wayback(r: dict, tag: str | None) -> list[dict]:
        """The archive copies' notices on the record; returns their areas (for the path estimate)."""
        xs = wb_by.get(tag or "", [])
        if not xs:
            return []
        r["archive_notices"] = [{k: v for k, v in x.items() if not (k == "rings" and not v)} for x in xs]
        r["sources"].append("wayback")
        out = []
        for x in xs:
            ws = ([[w["start"], w["end"]] for w in x.get("windows") or []] if x.get("windows")
                  else [[x.get("start"), x.get("end")]] if x.get("start") and x.get("end") else [])
            for ring in x.get("rings") or []:
                la, lo = notam.centroid(ring)
                out.append({"ring": ring, "centroid": [round(lo, 4), round(la, 4)], "tie": A.TIE_WINDOW,
                            "notice": f"{x['kind']}:{x['id']}", "windows": ws})
        return out

    def add_published(r: dict, tag: str | None) -> list[dict]:
        """history/published_notices.json's notices for the launch; returns their areas (for the path estimate)."""
        xs = pub_by.get(tag or "", [])
        if not xs:
            return []
        r["published_notices"] = [{k: x[k] for k in ("kind", "issuer", "number", "stage", "hazard", "windows", "schedule",
                                                     "note", "ring", "source", "reviewed") if x.get(k)} for x in xs]
        r["sources"].append("published")
        out = []
        for x in xs:
            la, lo = notam.centroid(x["ring"])
            out.append({"ring": x["ring"], "centroid": [round(lo, 4), round(la, 4)], "tie": A.TIE_NOTAM,
                        "notice": "published:" + x["number"], "windows": x.get("windows") or [],
                        "schedule": x.get("schedule")})
        return out

    def add_joey(r: dict, targets: list[str], evs: list[dict]) -> list[dict]:
        """Joey0609/notams' notices on the record; returns its areas to draw (for the path estimate)."""
        xs = [n for t in targets for n in joey_by.get(t, [])]
        if not xs:
            return []
        jn = joey_notices(xs, evs)
        r["joey_notices"] = jn
        r["sources"].append("joey")
        joey_over_nfc(r.get("nfc_notices") or [], jn)
        out = []
        for n in jn:
            for ring in n.get("rings") or []:
                la, lo = notam.centroid(ring)
                out.append({"ring": ring, "centroid": [round(lo, 4), round(la, 4)],
                            "tie": A.TIE_NOTAM if (n.get("join") or {}).get("by") == "notam" else A.TIE_WINDOW,
                            "notice": "joey:" + n["id"], "windows": [[n.get("start"), n.get("end")]],
                            "schedule": n.get("schedule")})
        return out

    def add_forum(r: dict, targets: list[str]) -> list[dict]:
        """The forum's quoted notices on the record, drawn and listed. Returns the areas the path estimate reads (see
        SEA_FORUM_AREAS): the notices Russia issued (a notice the charted ones or Joey0609 hold is there already). Not
        read by timing.py or payloads.py."""
        xs = [n for t in targets for n in forum_by.get(t, [])]
        if not xs:
            return []
        fn = forum_notices(xs)
        r["forum_notices"] = fn
        r["sources"].append("forum")
        forum_over_nfc(r.get("nfc_notices") or [], fn)
        out = []
        for n in fn if SEA_FORUM_AREAS and not SEA_ONLY else []:
            for ring in n.get("rings") or [] if not RU_ONLY or n.get("issuing_state") == "RU" else []:
                la, lo = notam.centroid(ring)
                out.append({"ring": ring, "centroid": [round(lo, 4), round(la, 4)],
                            "tie": A.TIE_NOTAM if (n.get("join") or {}).get("by") == "notam" else A.TIE_WINDOW,
                            "notice": "forum:" + n["id"], "windows": [[n.get("start"), n.get("end")]],
                            "schedule": n.get("schedule")})
        return out

    def add_sea(r: dict, tag: str) -> list[dict]:
        """Sea and coastal warnings on the record, drawn and listed. Returns the areas the path estimate reads (see
        SEA_FORUM_AREAS): those of the warnings Russia issued, tied by window and place."""
        ws = sea_by.get(tag) or []
        if not ws:
            return []
        r["sea_notices"] = [seawarn.for_page(w) for w in ws]
        r["sources"].append("sea")
        out = []
        for w in ws if SEA_FORUM_AREAS and not FORUM_ONLY else []:
            for a in w.get("areas") or [] if not RU_ONLY or w.get("issuing_state") == "RU" else []:
                if a.get("ring"):
                    la, lo = notam.centroid(a["ring"])
                elif a.get("point"):
                    lo, la = a["point"][0], a["point"][1]
                else:
                    continue
                out.append({**({"ring": a["ring"]} if a.get("ring") else {}), "centroid": [round(lo, 4), round(la, 4)],
                            "tie": A.TIE_WINDOW, "notice": "sea:" + w["id"], "windows": w["windows"]})
        return out

    def finish(r: dict, *, areas=None, orbit_code=None, path=True):
        if (r["mtype"] == P.MTYPES[-1] and P.payload_unknown(r.get("payload"))
                and all(P.payload_unknown(n) for n in (r.get("payloads") or {}).get("names") or [])):
            r["mtype"] = P.NO_PAYLOAD  # nothing to read, as opposed to a name the table does not know
        site, inc, note = r.get("site"), r.get("inc"), None
        r.setdefault("kind", P.NOT_KNOWN)
        if not path:  # a notice set: no launch to draw
            far = farthest_nm(r.get("pad"), areas)
            if far is not None:
                r["far_nm"] = far
            recs.append(r)
            return
        sub = r["kind"] not in (P.ORBITAL, P.NOT_KNOWN)
        if sub:
            r["orbit"] = "Suborbital"
            path = infer_path(r.get("pad"), site, [], areas=areas, suborbital=True)
            if path:
                r["path"] = path
            recs.append(r)
            return
        if r.get("orbit") in HIGH_ORBITS:
            inc = None  # a payload's inclination there is its final orbit's, not the launch's
        known_class = (r.get("orbit") in P.CLASS_INC or r.get("orbit") in ("GTO / GEO", "Deep space / lunar")
                       or orbit_code in P.STATION_INC)
        if not OWN_INC and r["status"] == "launched" and r.get("gcat"):
            inc = None  # the back-test's leave-one-out: the launch's own inclination is what it is scored against
        if not inc and r["status"] != "notice" and not known_class:
            inc, note = borrowed_inc(site, r.get("programmes"), r.get("vehicle"), r.get("time") or "9999",
                                     high=(r.get("orbit") or P.NOT_KNOWN) == P.NOT_KNOWN)
        cls = (class_inc(cls_hist, r.get("programmes"), r.get("time") or "9999")
               if not inc and r.get("orbit") in P.CLASS_INC else None)
        others: list[dict] = []
        path = infer_path(r.get("pad"), site, bands_by_site.get(site or "", []), areas=areas, inc=inc,
                          inc_note=note, orbit_code=orbit_code, orbit=r.get("orbit"),
                          coarse=coarse_site(r) and r.get("pad_basis") != "chart",
                          time=r.get("time") if r.get("time_basis") == "time" else None, others=others,
                          orbit_km=r.get("orbit_km"), cls_inc=cls)
        if path:
            path["_inc"] = _target_inc(inc, note, orbit_code, r.get("orbit"), cls)[0]
            r["path"] = path
            if world is not None:
                over = overfly.overflight(world, r)
                if over is not None:
                    r["over"] = over
        # Not an area set aside as another event's (its window does not hold the launch, or joined by window alone
        # off the launch's bearing); a later pass, a far splashdown and a TFR round the pad still count.
        far = farthest_nm(r.get("pad"), [a for a in areas or [] if not any(a is x for x in others)])
        if far is not None:
            r["far_nm"] = far
        recs.append(r)

    def attach_ll2(r: dict, link: dict | None):
        if not link:
            return []
        used_ll2.add(link["id"])
        r["ll2"], r["ll2_url"] = link["id"], link.get("ll2_url")
        r["sources"].append("ll2")
        if r["mtype"] == P.MTYPES[-1] and link.get("mission_type") in P.LL2_MTYPE:
            r["mtype"] = P.LL2_MTYPE[link["mission_type"]]
        if r.get("orbit") == P.NOT_KNOWN:
            r["orbit"] = P.orbit_class(None, link.get("orbit"))
        if r.get("kind") == P.NOT_KNOWN:
            r["kind"] = ll2_kind(link)
        cl = closures_holding(closures_by_ll2.get(link["id"], []), r.get("time"))
        if cl:
            r["closures"] = _closure_list(cl)
        return cl

    def chart_parts(grp: list[dict]) -> tuple[list, list]:
        """(areas, every copy of each event) of the charted events in `grp`."""
        return ([dict(a, tie=A.TIE_NOTAM, notice="chart:" + (a.get("notam") or f"{m['id']}#{i}"))
                 for m in grp for i, a in enumerate(m.get("areas") or [])],
                [c for m in grp for c in all_copies.get(m["id"], [m])])

    def attach_chart(r: dict, grp: list[dict]):
        """The charted events joined to a launch record: their ids (the page reads their notices, areas and texts from
        data/history.json), names, how they joined and the time in the charted name."""
        e = max(grp, key=lambda x: (len(x.get("areas") or []), bool(x.get("pad")), -grp.index(x)))
        # GCAT's point for a region, a sea launch or an air launch is coarse (Yangjiang, the Yellow Sea, Kwajalein for
        # a Pegasus): the charted launch point stands when it is within MATCH_NM of GCAT's point, or, for a region, lies
        # nearer the charted areas than GCAT's point does (Gravity-1 of 11 Jan 2024, charted off Haiyang beside its
        # areas, GCAT's Yangjiang point 1,000 NM away). Farther out it is a charted line's far end, drawn back to the pad
        # (the Ceres-1S of 29 May 2024, 488 NM out, its areas round GCAT's Yellow Sea point), and GCAT's point stands.
        if coarse_site(r):
            cents = [a["centroid"] for m in grp for a in (m.get("areas") or []) if a.get("centroid")]
            to_area = lambda q: min((notam.haversine_nm(q[1], q[0], c[1], c[0]) for c in cents), default=None) if q else None
            pt = next((m["pad"] for m in [e] + grp if m.get("pad")), None)
            dc, dg = to_area(pt), to_area(r.get("pad"))
            close = pt and r.get("pad") and notam.haversine_nm(pt[1], pt[0], r["pad"][1], r["pad"][0]) <= MATCH_NM
            region = r.get("pad_basis") == "region" and dc is not None and (dg is None or dc < dg)
            if pt and (close or region):
                r["pad"], r["pad_basis"] = pt, "chart"
        r["chart"] = [m["id"] for m in grp]
        r["chart_labels"] = [m["label"] for m in grp]
        # A reviewed note on a charted event stays beside its name (history/chart_reviews.json): the card says what
        # was charted and that the review found it unsupported.
        reviews = [{"label": m["label"], **{k: m["review"][k] for k in ("status", "note", "sources", "reviewed")
                                            if m["review"].get(k)}} for m in grp if m.get("review")]
        if reviews:
            r["chart_reviews"] = reviews
        r["sources"].append("chart")
        r["areas"] = sum(len(m.get("areas") or []) for m in grp)
        if join.get(e["id"]):
            r["join"] = join[e["id"]]
        if len(grp) > 1:
            r["chart_joins"] = [join.get(m["id"]) for m in grp]  # in the order of `chart`
        if r["mtype"] in (P.MTYPES[-1], P.NO_PAYLOAD) and r.get("kind") == P.ORBITAL:
            progs, mtype = P.programmes(*[x for m in grp for x in (m.get("payload"), m.get("label"), m.get("extra"))])
            progs = [p for p in progs if not (p == P.ASAT_NAMED and any(history.unsupported(m) for m in grp))]
            if mtype not in (P.MTYPES[-1], P.NO_PAYLOAD):  # GCAT's names classify nothing; the charted name does
                r["programmes"], r["mtype"], r["mtype_from"] = progs, mtype, "chart"
        h = _hours_apart(e.get("time"), r.get("time"))
        if h is not None and h > 1:
            r["chart_time"] = e.get("time")

    # A charted event no launch joins: a notice set, not a launch. Its name, vehicle and payload are the charted
    # ones; it has no flight path, and the page lists it under "Notices with no identified launch".
    notice_sets = 0
    for e in events:
        if e["id"] in chart_to_g:
            continue
        progs, mtype = P.programmes(e.get("payload"), e.get("label"), e.get("extra"))
        if history.unsupported(e):  # a name that says ASAT, reviewed and found unsupported: not "named, unconfirmed"
            progs = [p for p in progs if p != P.ASAT_NAMED]
        future = bool(nowdt and _dt(e.get("time")) and _dt(e["time"]) > nowdt)
        r = {"id": e["id"], "status": "notice", "notice_set": "later" if future else "none", "time": e.get("time"),
             "time_basis": e.get("time_basis"), "actor": e.get("actor"), "label": e.get("label"),
             "vehicle": P.vehicle(e.get("vehicle")), "payload": e.get("payload"), "programmes": progs, "mtype": mtype,
             "pad": e.get("pad"), "site": chart_site.get(e["id"]), "orbit": P.NOT_KNOWN, "kind": P.NOT_KNOWN,
             "cancelled": e.get("cancelled"), "sources": [], "areas": 0}
        attach_chart(r, [e])
        del r["chart_labels"]
        areas, copies = chart_parts([e])
        extra = add_nfc(r, nfc_by_chart.get(e["id"], []), copies)
        extra += add_joey(r, ["chart:" + e["id"]], copies)
        add_forum(r, ["chart:" + e["id"]])
        finish(r, areas=_bear(r.get("pad"), areas + extra), path=False)
        notice_sets += 1
    sea_sets = seawarn.sets(sea_rest)
    for ws in sea_sets:
        w = ws[0]
        la, lo = seawarn.centres(w)[0]
        where = next((x["region"] for x in ws if x.get("region")), None)
        finish({"id": "sea:" + w["id"].replace(" ", "-"), "status": "notice", "notice_set": "sea", "time": w["windows"][0][0],
                "time_basis": "notice window", "actor": w.get("issuing_state"),
                "label": " · ".join(x for x in (w["hazard"].capitalize(), where) if x), "vehicle": P.NOT_KNOWN, "payload": None,
                "programmes": [], "mtype": P.MTYPES[-1], "pad": [round(lo, 4), round(la, 4)], "pad_basis": "area", "site": None,
                "orbit": P.NOT_KNOWN, "kind": P.NOT_KNOWN, "cancelled": False, "sources": ["sea"], "areas": 0,
                "sea_notices": [seawarn.for_page(x) for x in ws]}, path=False)

    for g in gcat:
        gi = g_info[g["id"]]
        r = {"id": g["id"], "status": "launched", "time": g.get("time") or (g["date"] + "T00:00:00Z"),
             "time_basis": "time" if g.get("time") else "date", "actor": g.get("country"),
             "label": " · ".join(x for x in (g.get("vehicle_raw"), g.get("flight") or g.get("mission")) if x),
             "vehicle": gi["vehicle"], "gcat_vehicle": g.get("vehicle_raw"), "payload": g.get("mission") or g.get("flight"),
             "flight": g.get("flight"), "programmes": gi["progs"], "mtype": gi["mtype"], "pad": gi["pad"],
             "pad_basis": "region" if (sites.get(g.get("site_code") or "") or {}).get("region") else "site",
             "site": gi["site"], "orbit": P.orbit_class(g.get("category")), "kind": gi["kind"],
             "outcome": g.get("outcome"), "inc": g.get("inc"), "payloads": g.get("payloads"), "sources": ["gcat"],
             "gcat": g["tag"], "areas": 0, **({"time_uncertain": True} if g.get("time_uncertain") else {})}
        gcat_extra(r, g)
        code, unsure = pads.clean(g.get("pad_name"))
        if code:  # the pad GCAT names; pads.assign() fills the rest and lists the pads
            r["pad_code"], r["pad_from"] = code, "gcat"
            if unsure:
                r["pad_uncertain"] = True
        link = ll2_link(g.get("time"), gi["pad"]) if g.get("time") else None
        cl = attach_ll2(r, link)
        if link and link.get("lat") is not None:
            r["pad"], r["pad_basis"] = [link["lon"], link["lat"]], "ll2"
        if link and (link.get("pad") or link.get("pad_name")):
            r["pad_name"] = link.get("pad") or link.get("pad_name")  # Launch Library 2's own name for the pad
        grp = g_to_chart.get(g["id"], [])
        areas, copies = chart_parts(grp)
        if grp:
            attach_chart(r, grp)
        extra = add_nfc(r, nfc_by_tag.get(g["tag"], []) + [x for m in grp for x in nfc_by_chart.get(m["id"], [])], copies)
        extra += add_joey(r, ["gcat:" + g["tag"]] + ["chart:" + m["id"] for m in grp], copies)
        extra += add_forum(r, ["gcat:" + g["tag"]] + ["chart:" + m["id"] for m in grp])
        extra += add_sea(r, g["tag"])
        extra += add_wayback(r, g["tag"])
        extra += add_published(r, g["tag"])
        listed = _bear(r["pad"], areas + extra)
        finish(r, areas=_new_closure_areas(r["pad"], cl, listed, r.get("time")) + listed,
               orbit_code=P.gcat_orbit_code(g.get("category")))

    # NotamForChina's launches that joined nothing. Before ledger_since GCAT's list here does not reach, so the
    # launch stands on NotamForChina's word; from then on GCAT lists every orbital launch, so one it does not list
    # is a set of notices with no identified launch (a scrub, a slip past NFC_SLIP_HOURS, or a sheet entry made
    # ahead of a launch).
    since = ledger.get("since") or LEDGER_SINCE
    for x in nfc_loose:
        s = sites.get(NFC_SITE_CODE.get(x.get("site") or "", ""))
        name = s["name"] if s else None
        pad = reps.get(name) or ([s["lon"], s["lat"]] if s else None)
        status = "notice" if x["time"][:10] >= since else "launched"
        where = name or ("a sea launch" if x.get("site") == "sea" else "a site not named")
        r = {"id": x["id"], "status": status, "time": x["time"], "time_basis": "time", "actor": "CN",
             "label": f"{x['veh'] if x['veh'] != P.NOT_KNOWN else 'Launch'} from {where}", "vehicle": x["veh"],
             "payload": None, "programmes": [], "mtype": P.MTYPES[-1], "pad": pad, "pad_basis": "site", "site": name,
             "orbit": P.NOT_KNOWN, "kind": P.NOT_KNOWN if status == "notice" else P.ORBITAL, "sources": [], "areas": 0}
        if status == "notice":
            r["nfc_unmatched"] = True
        extra = add_nfc(r, [x], [])
        extra += add_joey(r, ["nfc:" + x["id"]], [])
        add_forum(r, ["nfc:" + x["id"]])
        finish(r, areas=_bear(pad, extra))

    def ll2_rec(u: dict, status: str, provisional: bool):
        pad = [u["lon"], u["lat"]] if u.get("lat") is not None else None
        site = nearest_site(u["lat"], u["lon"], sites, place=_place(u)) if pad else None
        progs, mtype = P.programmes(u.get("mission"), u.get("name"))
        if mtype == P.MTYPES[-1] and u.get("mission_type") in P.LL2_MTYPE:
            mtype = P.LL2_MTYPE[u["mission_type"]]
        r = {"id": "ll2:" + u["id"], "status": status, "time": u.get("net"), "time_basis": "net",
             "net_precision": u.get("net_precision"),
             "actor": (u.get("provider_countries") or [None])[0] or u.get("country") or u.get("pad_country"),
             "label": u.get("name"), "vehicle": P.vehicle(u.get("vehicle") or u.get("vehicle_raw")),
             "ll2_vehicle": u.get("vehicle") or u.get("vehicle_raw"), "payload": u.get("mission"), "programmes": progs,
             "mtype": mtype, "pad": pad, "pad_name": u.get("pad") or u.get("pad_name"),
             "site": site or (u.get("location") or "").split(",")[0] or None, "orbit": P.orbit_class(None, u.get("orbit")),
             "ll2_status": u.get("status"), "provider": u.get("provider"), "kind": ll2_kind(u), "sources": ["ll2"], "ll2": u["id"],
             "ll2_url": u.get("ll2_url"), "areas": 0}
        if provisional:
            r["provisional"] = True
        cl = closures_holding(closures_by_ll2.get(u["id"], []), u.get("net"), u.get("net_precision"))
        if cl:
            r["closures"] = _closure_list(cl)
        if status == "upcoming" and nowdt and _dt(u.get("net")) and _dt(u["net"]) < nowdt:
            r["net_passed"] = True
        return r, cl

    for f in flown:
        if f["ll2"] in used_ll2:
            continue
        used_ll2.add(f["ll2"])
        r, cl = ll2_rec({**f, "id": f["ll2"], "net": f["time"]}, "launched", True)
        finish(r, areas=_closure_areas(r.get("pad"), cl))
    for u in ll2_all:
        if u["id"] in used_ll2 or u.get("status") in LL2_FLOWN:
            continue
        r, cl = ll2_rec(u, "upcoming", False)
        finish(r, areas=cl)

    corridor_branches(recs, world)
    borrow_paths(recs, world)
    live_n = live_paths(recs, (live or {}).get("matches") or [], (live or {}).get("areas") or [], bands_by_site, world)
    from_history = fill_paths(recs, world)
    cone_n = cones.attach(recs, cones.load())
    recs.sort(key=lambda r: (r.get("time") or "0000", r["id"]))
    kinds = {k: sum(1 for r in recs if r.get("kind") == k) for k in P.KINDS}
    gcat_kinds = {k: sum(1 for gi in g_info.values() if gi["kind"] == k) for k in P.KINDS if k != P.NOT_KNOWN}
    counts = {"chart": len(events), "gcat": len(gcat), "gcat_kinds": gcat_kinds, "kinds": kinds,
              "chart_joined": len(chart_to_g), "chart_by_notam": by_notam_counts, "chart_no_pad": nopad,
              "chart_notice_sets": notice_sets, "gcat_joined": len(g_to_chart),
              "provisional": sum(1 for r in recs if r.get("provisional")),
              "upcoming": sum(1 for r in recs if r["status"] == "upcoming"),
              "paths": {"estimated": sum(1 for r in recs if r.get("path")), "live": live_n,
                        "from_history": from_history, "cones": cone_n}}
    if nfc_doc:
        nn = [n for r in recs for n in r.get("nfc_notices") or []]
        counts["nfc"] = {**nfc_counts, "own_records": len(nfc_loose),
                         "own_launched": sum(1 for x in nfc_loose if x["time"][:10] < since),
                         "records": sum(1 for r in recs if r.get("nfc")), "notices": len(nn),
                         "charted": sum(1 for n in nn if n.get("ring")), "chart_held": sum(1 for n in nn if n.get("chart")),
                         "chart_disagree": sum(1 for n in nn if (n.get("gap_nm") or 0) > NFC_AGREE_NM),
                         "folded": sum(1 for n in nn if n.get("folded"))}
    if joey_doc:
        jn = [n for r in recs for n in r.get("joey_notices") or []]
        counts["joey"] = {**joey_counts, "records": sum(1 for r in recs if r.get("joey_notices")),
                          "on_records": len(jn), "drawn": sum(1 for n in jn if n.get("rings")),
                          "chart_held": sum(1 for n in jn if n.get("chart")),
                          "chart_disagree": sum(1 for n in jn if (n.get("gap_nm") or 0) > NFC_AGREE_NM),
                          "nfc_held": sum(1 for r in recs for x in r.get("nfc_notices") or [] if x.get("joey"))}
    if wayback_doc:
        counts["wayback"] = {**wb_counts, "records": sum(1 for r in recs if r.get("archive_notices"))}
    if forum_doc:
        fn = [n for r in recs for n in r.get("forum_notices") or []]
        counts["forum"] = {**forum_counts, "records": sum(1 for r in recs if r.get("forum_notices")),
                           "on_records": len(fn), "drawn": sum(1 for n in fn if n.get("rings")),
                           "held": sum(1 for n in fn if n.get("held")),
                           "nfc_held": sum(1 for r in recs for x in r.get("nfc_notices") or [] if x.get("forum"))}
    if sea_doc:
        counts["sea"] = {**sea_counts, "records": sum(1 for r in recs if r.get("sea_notices") and r["status"] != "notice"),
                         "sets": len(sea_sets), "in_sets": sum(map(len, sea_sets))}
    if nsf_doc:
        topics = {r["id"]: {m.group(1) for eid in r.get("chart") or [] for e in all_copies.get(eid, [])
                            for u in e.get("links") or [] for m in [re.search(r"[?&;]topic=(\d+)", u)] if m}
                  for r in recs if r.get("chart")}
        counts["nsf"] = nsf_join(recs, nsf_doc, topics)
    padded = pads.assign(recs, pad_points, pad_fixes, unknown_vehicle=P.NOT_KNOWN,
                         rule_kinds=(P.ORBITAL, P.SUBORBITAL, P.CREWED_SUB, P.ATMOS))
    counts["pads"] = padded["counts"]
    used_sites = {r["site"] for r in recs if r.get("site")}
    site_list, seen = [], set()
    for s in sites.values():
        if s["name"] in used_sites and s["name"] not in seen:
            seen.add(s["name"])
            p = reps.get(s["name"]) or [s["lon"], s["lat"]]
            site_list.append({"name": s["name"], "lon": p[0], "lat": p[1], "country": s.get("country")}
                             | ({"region": True} if s.get("region") else {}))
    for r in recs:  # Launch Library 2 sites GCAT does not list
        if r.get("site") and r["site"] not in seen and r.get("pad") and "ll2" in r["sources"]:
            seen.add(r["site"])
            site_list.append({"name": r["site"], "lon": r["pad"][0], "lat": r["pad"][1], "country": r.get("actor")})
    asat_block = ASAT.attach(recs, asat_doc)
    out = {"generated_at": now, "ledger_since": ledger.get("since"), "missiles_since": ledger.get("missiles_since"), "counts": counts, "sites": site_list,
           "mtypes": P.MTYPES, "orbits": P.ORBITS, "kinds": P.KINDS, "kind_notes": P.KIND_NOTES,
           "programme_notes": P.NOTES, "default_path_nm": DEFAULT_PATH_NM,
           "records": recs}
    if asat_block:
        out["asat"] = asat_block
    if owner_names:
        out["owners"] = _owner_labels(owner_names, recs)
    if site_fixes:
        out["site_fixes"] = fixed
    out["pads"] = padded["pads"]
    if pad_fixes:
        out["pad_fixes"] = padded["fixes"]
    if nfc_doc:
        out["nfc"] = {k: nfc_doc.get(k) for k in ("source", "commit", "licence", "attribution")}
        out["nfc"].update(licence_file=NFC_LICENCE_FILE, agree_nm=NFC_AGREE_NM)
    if joey_doc:
        out["joey"] = {k: joey_doc.get(k) for k in ("source", "commit", "licence", "attribution", "rule")}
        out["joey"].update(licence_file=JOEY_LICENCE_FILE, agree_nm=NFC_AGREE_NM, tol_hours=JOEY_TOL_HOURS,
                           nm=JOEY_NM)
    if forum_doc:
        out["forum"] = {"source": forum_doc.get("source"), "host": forum_doc.get("host"), "note": forum_doc.get("note"),
                        "generated_at": forum_doc.get("generated_at"), "tol_hours": JOEY_TOL_HOURS, "nm": JOEY_NM,
                        "max_days": FORUM_MAX_DAYS}
    if wayback_doc:
        out["wayback"] = {"source": wayback_doc.get("source"), "rule": wayback_doc.get("rule"),
                          "tol_hours": WB_TOL_HOURS, "tfr_nm": WB_TFR_NM, "tfr_max_days": WB_TFR_MAX_DAYS}
    return out
