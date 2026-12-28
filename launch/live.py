"""Live lanes and launch matching.

  tfr     FAA temporary flight restrictions (tfr.faa.gov, no key): the list, the shapes from the FAA's own map
          service, and each SPACE OPERATIONS TFR's XML for its altitudes. Only space operations are kept.
  orbit   Orbit's published snapshot (orbit.theintelligence.company/data/snapshot.json, one request): GCAT's
          launches of the last 30 days, which Launch reads rather than fetching GCAT a second time. Scheduled
          launches come from Launch's own schedule lane (launch/schedule.py); Orbit no longer publishes them.
  cordon  Cordon's published feed (cordon.theintelligence.company/data/feed.geojson, one request): NGA's
          navigational warnings in its `launch` category, with the windows, hazard and cancels Cordon parses
          (method cordon-feed-1.1). Cordon is the suite's one NGA reader (decided 17 Nov 2026); Launch takes the
          warnings with a launch, debris or reentry hazard and leaves the missile firings. Orbit's own copy of
          them is no longer used.
  nms     FAA NOTAM Management Service NOTAMs through Cordon (launch/nms.py): Cordon holds the keys and pulls
          them (decided 18 Nov 2026); Launch reads its launch-areas subset and keeps closures by its own rules.

Matching, three levels, each named on the page:
  time            a scheduled launch's NET falls in an area's window of WINDOW_MAX_H (six) hours or less, or up to
                  an hour before it opens (Orbit's rule, method orbit-2.2, rule 5, with four hours; widened on 22 Nov
                  2026: Ariane 6 VA271's own NOTAMs and NAVAREA IV warning ran 4.9 to 5.7 hours and matched nothing).
  time and place  the same, and the area lies in an azimuth band where the charted history has closures from that
                  pad, or (no history for the pad) within PLACE_NM of it.
  grouped         after the launch: GCAT dates a launch from that site inside the window of an area that had
                  matched on time and place. History events are grouped as charted.
A longer window, up to LONG_WINDOW_MAX_H (24) hours, counts only where the area also fits in place within PLACE_NM
of the pad by the pad's own history (its charted bands, an orbit flown from the site, or the pad's own hazard area;
nearness alone at a pad with no history does not count), or, farther out, lies under the launch's ground track; the
row carries `long_window` (10 Dec 2026: the
areas for an Angara-1.2 launch from Plesetsk ran 0600 to 2100 UTC daily and matched nothing; Plesetsk's military
launches are usually noticed that way). Alone, a window that long holds too many launches to say anything, so there
is no time-only row for one.
A listing whose NET is known only to the day (LL2 precision "Day", DAY_PRECISION) has no time of day to test: it
takes, by the same long-window rule, any window up to LONG_WINDOW_MAX_H that opens on its NET's UTC day, and nothing
by the short rule (its NET's midnight would match whatever window happened to hold it). The place must fit near the
pad, or the area lie under the ground track timed from the opening of the launch's own farthest placed window that
day (the earliest its own notices allow), since the listing gives no time of day.
A listing known only to the week, the month or coarser (coarse()) carries a placeholder date, and a window that holds the
placeholder says nothing: it takes only a notice whose text names its mission.
None of these says an area is for a launch; each says which coincidence holds.

Named, beside the level: the notice's text has the launch's mission designator (a word of letters and digits in
LL2's mission name, hyphens ignored: NROL-136, VA271 if LL2 had it, LE-04), `named_by` "mission"; the vehicle's
name with the listing's own flight number after it (STARSHIP FLT-16), `named_by` "flight", wherever the area lies
(launch-1.76; one tied by its vehicle's or flight's name alone that names a reentry carries `named_return`: it may be the
return from an earlier day's attempt, so its window says nothing of the liftoff); or the
vehicle's name (ARIANE 6 for an Ariane 64), `named_by` "vehicle", in an area that also fits in place, or, where the
place does not fit, when only one listed launch of that vehicle falls in the notice's windows (only_one(), launch-1.21:
the drop areas off Kourou lie well off the bearing of a sun-synchronous orbit, since the vehicle turns after liftoff).
Such a row stays at the level "time": the name says whose notice it is, and nothing read from where an area lies (the
inclination, the path, the orbit plane) uses it. A mission
designator also lets a window up to NAMED_MAX_DAYS match, since a debris area that names its launch often stays
open for the backup days (Tahiti's A1508/26 for NROL-136, five days). Still a coincidence of words: it is shown as
such. An area whose text names another listed launch (designators(), names_other(), launch-1.51) and not this one
stays at "time" for this one, and no ground track lifts it: Tahiti's NROL-136 areas had placed for a Long March 6A.
A window over LONG_WINDOW_MAX_H, up to NAMED_MAX_DAYS, that opened at most OPENING_H before NET (opening_match,
launch-1.52) counts by the long-window rule, with the place: Russia's five-day Q2994/26 and Q2996/26 opened 6.5 h
before Rassvet-3 flew from Plesetsk.
"""
from __future__ import annotations

import json
import math
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from . import history, incbias, notam, noticename

TFR_LIST = "https://tfr.faa.gov/tfrapi/exportTfrList"
TFR_SHAPES = ("https://tfr.faa.gov/geoserver/TFR/ows?service=WFS&version=1.1.0&request=GetFeature"
              "&typeName=TFR:V_TFR_LOC&outputFormat=application/json")
TFR_XML = "https://tfr.faa.gov/download/detail_{a}_{b}.xml"
TFR_PAGE = "https://tfr.faa.gov/tfr3/?page=detail_{a}_{b}"
ORBIT_SNAPSHOT = "https://orbit.theintelligence.company/data/snapshot.json"
CORDON_FEED = "https://cordon.theintelligence.company/data/feed.geojson"
NGA_PAGE = "https://msi.nga.mil/NavWarnings"
NGA_SERIES = {"4": ("navarea-iv", "NAVAREA IV"), "12": ("navarea-xii", "NAVAREA XII"), "A": ("hydrolant", "HYDROLANT"),
              "P": ("hydropac", "HYDROPAC"), "C": ("hydroarc", "HYDROARC")}
WINDOW_MAX_H = 6
LONG_WINDOW_MAX_H = 24   # a window up to a day long counts only with the place (or the ground track)
DAY_PRECISION = {"Day"}  # a NET known only to its UTC day: any window opening that day, by the long-window rule
FINE_PRECISION = {None, "Second", "Minute", "Hour"}   # a NET with a time of day to test against a window
DAY_PARTS = ("Morning", "Afternoon", "Night")   # a NET known to a part of its day
NO_HISTORY = "(no history for this pad)"
NAMED_MAX_DAYS = 7
OPENING_H = 12         # hours after a several-day window opens that a launch in it may tie with the place (opening_match)
BEFORE_H = 1
PLACE_NM = 1500
NEAR_PAD_NM = 30       # an area this near the pad is the pad's own hazard area: place, whatever the bands say
MIN_BAND_EVENTS = 10   # a pad with fewer charted events has bands too thin to rule an area out (most US pads)
AZ_TOL = 5             # degrees either side of a launch azimuth for an inclination flown from the site
MIN_FLOWN = 5          # launches GCAT shows within FLOWN_NEAR of an inclination before it counts as the site's
FLOWN_NEAR = 1.0       # degrees: orbits this close count together (ten Vandenberg launches at 80 to 81.5 deg)
SITE_NM = 30           # a GCAT launch this near the pad counts as flown from its site
# Ground track (track_fit): a far area that fails the place test fits when it lies under the launch's own ground track
# at the time the track passes, on the orbit its nearer matched areas imply (an upper stage's disposal area, say).
EARTH_RATE = 7.2921159e-5   # rad/s
ORBIT_MIN = 90.0            # a low orbit's period; a few per cent either way moves the track tens of NM, not hundreds
TRACK_NM = 150              # from the track to the area's edge
TRACK_MIN = (10, 110)       # minutes after NET the track is followed: the first revolution, past the ascent
TRACK_SLACK = (15, 25)      # minutes before and after the track's pass that the area's window may still open or close
TRACK_STEP_S = 15
TRACK_AZ_TOL = 10           # a flown orbit whose launch azimuth is this near the bearing of the launch's farthest area
# The pad's flown corridor (launch-1.55): an area within PLACE_NM of the pad that the ground track alone ties must lie
# within CORRIDOR_DEG of a bearing flown from it, the launch azimuths of the inclinations GCAT shows flown from the site
# (flown_inclinations) or its charted bands. A low orbit's track comes back near the pad after most of a revolution:
# Starship Flight 16's 35-degree track passed a Falcon 9 booster's area off Baja 1,121 NM west of Starbase about
# 90 minutes after NET (B5691/26 MMFR, 18 Dec 2026), 170 degrees off the 85-96 degrees flown from there.
CORRIDOR_DEG = 60


def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _parse_dt(s) -> datetime | None:
    try:
        t = _dt(s) if isinstance(s, str) and s else None
    except ValueError:
        return None
    return t.replace(tzinfo=timezone.utc) if t and not t.tzinfo else t


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------- FAA TFRs ----------

class TfrFormatChanged(ValueError):
    """The FAA's TFR list or map service no longer has the fields Launch reads: no reading, not zero TFRs."""


def tfr_space_ops(list_body: bytes, shapes_body: bytes, unshaped: list | None = None) -> list[dict]:
    """Active SPACE OPERATIONS TFRs from the FAA list, joined to their shapes. A shape whose NOTAM is not in the
    active list is dropped (the map service keeps some old shapes: 5/6914 of May 2025 was there on 13 Nov 2026).
    A space-operations TFR the list has but the map service has no shape for is not dropped unseen: it goes into
    `unshaped` (when given) with `rings` empty, for the page to count and name.
    Raises TfrFormatChanged when no row of the list has `notam_id` or `type`, when no shape has `NOTAM_KEY`, or when
    no shape joins any TFR on a non-empty list: a renamed field would otherwise read as "lane ok, 0 TFRs"."""
    lst = json.loads(list_body)
    shapes = json.loads(shapes_body).get("features", [])
    if not isinstance(lst, list):
        raise TfrFormatChanged("the FAA TFR list is not a list")
    lst = [x for x in lst if isinstance(x, dict)]
    for k in ("notam_id", "type"):
        if lst and not any(x.get(k) for x in lst):
            raise TfrFormatChanged(f"no row of the FAA TFR list has {k}")
    keys = [((f.get("properties") or {}).get("NOTAM_KEY") or "").split("-")[0] for f in shapes]
    if shapes and not any(keys):
        raise TfrFormatChanged("the FAA TFR map service's features lack NOTAM_KEY")
    listed = {x.get("notam_id") for x in lst} - {None, ""}
    if lst and shapes and not listed.intersection(keys):
        raise TfrFormatChanged(f"none of the map service's {len(shapes)} shapes joins any of the list's {len(lst)} TFRs")
    want = {x["notam_id"]: x for x in lst if x.get("notam_id") and (x.get("type") or "").upper() == "SPACE OPERATIONS"}
    row = lambda nid: {"id": nid, "facility": want[nid].get("facility"), "state": want[nid].get("state"),
                       "description": want[nid].get("description"), "created": want[nid].get("creation_date"), "rings": []}
    out = {}
    for f, nid in zip(shapes, keys):
        if nid not in want or not f.get("geometry"):
            continue
        g = f["geometry"]
        rings = [g["coordinates"][0]] if g["type"] == "Polygon" else [poly[0] for poly in g["coordinates"]]
        out.setdefault(nid, row(nid))["rings"] += rings
    if unshaped is not None:
        unshaped += [{**row(nid), "no_shape": True} for nid in want if nid not in out]
    return list(out.values())


# "EFFECTIVE 2611151701 UTC (1201 LOCAL 11/15/26) UNTIL 2611151850 UTC" in the NOTAM text, and the
# "2611151701-2611151850" range that ends it.
UTC_RANGE = re.compile(r"(\d{10})\s*UTC\b[^.]*?\bUNTIL\s+(\d{10})\s*UTC\b")
TAIL_RANGE = re.compile(r"\b(\d{10})-(\d{10})\s*$")


def _stamp(s: str) -> datetime | None:
    try:
        return datetime.strptime(s, "%y%m%d%H%M").replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def tfr_windows(text: str | None, pairs: list[tuple[str | None, str | None]]) -> tuple[list[dict], str | None]:
    """A TFR's windows in UTC and where they came from. The NOTAM text says UTC outright, so it comes first. The XML's
    dateEffective / dateExpire are UTC too, although codeTimeZone names a local zone (the zone the FAA's page shows):
    FDC 6/7113 on 15 Nov 2026 gave 17:01 to 18:50 with codeTimeZone EST, and its text read "EFFECTIVE 2611151701 UTC
    (1201 LOCAL 11/15/26) UNTIL 2611151850 UTC". Cordon reads them the same way (cordon/tfr.py)."""
    text = (text or "").strip()
    found = [(_stamp(a), _stamp(b)) for a, b in UTC_RANGE.findall(text)]
    if not found:
        m = TAIL_RANGE.search(text)
        found = [(_stamp(m.group(1)), _stamp(m.group(2)))] if m else []
    basis = "notam-text"
    if not any(s and e for s, e in found):
        found = []
        for a, b in pairs:
            try:
                found.append((_dt(a + "Z"), _dt(b + "Z")) if a and b else (None, None))
            except ValueError:
                continue
        basis = "xml-dates"
    out = []
    for s, e in found:
        w = {"start": _iso(s), "end": _iso(e)} if s and e and e > s else None
        if w and w not in out:
            out.append(w)
    return sorted(out, key=lambda w: w["start"]), (basis if out else None)


# The FAA issues amateur high-power rocketry TFRs under 14 CFR 91.143 too, in the same SPACE OPERATIONS class: FDC 6/8694
# (Boise, 21 Nov 2026) names Tripoli Idaho Rocketry as its point of contact. The operator's words in the text mark them.
AMATEUR_ROCKETRY = re.compile(r"\b(?:ROCKETRY|TRIPOLI|ROCKET (?:CLUB|SOCIETY))\b", re.I)
AMATEUR_LABEL = "amateur/high-power rocketry (FAA 91.143)"


def tfr_activity(text: str | None) -> str | None:
    """The label for a TFR whose text names an amateur rocketry operator, else None. The TFR is kept either way."""
    return AMATEUR_LABEL if AMATEUR_ROCKETRY.search(text or "") else None


def tfr_detail(body: bytes) -> dict:
    """Altitudes and the schedule from a TFR's XNOTAM XML. `windows` are UTC (see tfr_windows); `effective`,
    `expires` and `time_zone` are kept as the XML writes them. `activity` is tfr_activity's label; the text itself,
    which carries contact telephone numbers, is not kept."""
    root = ET.fromstring(body)
    def first(tag):
        el = root.find(".//" + tag)
        return el.text.strip() if el is not None and el.text else None
    def texts(tag):
        return [(el.text or "").strip() or None for el in root.iter(tag)]
    windows, basis = tfr_windows(first("txtDescrTraditional"), list(zip(texts("dateEffective"), texts("dateExpire"))))
    areas = []
    for a in root.iter("aseTFRArea"):
        areas.append({"name": (a.findtext("txtName") or "").strip() or None,
                      "upper": f"{a.findtext('valDistVerUpper')} {a.findtext('uomDistVerUpper')} {a.findtext('codeDistVerUpper')}",
                      "lower": f"{a.findtext('valDistVerLower')} {a.findtext('uomDistVerLower')} {a.findtext('codeDistVerLower')}"})
    return {"issued_utc": (first("dateIssued") or "") + "Z" if first("dateIssued") else None,
            "effective": first("dateEffective"), "expires": first("dateExpire"), "time_zone": first("codeTimeZone"),
            "windows": windows, "window_basis": basis, "local_name": first("txtLocalName"), "areas": areas,
            "activity": tfr_activity(first("txtDescrTraditional"))}


# ---------- Orbit ----------

def orbit_read(body: bytes) -> dict:
    """Orbit's GCAT launches (Orbit keeps 30 days): enough of each for matching and for the history ledger. Orbit
    publishes no schedule; scheduled launches are Launch's own (launch/schedule.py)."""
    s = json.loads(body)
    launches = [{k: l.get(k) for k in ("launch_tag", "date", "time", "time_uncertain", "vehicle", "variant", "site_code",
                                       "site", "pad", "flight", "mission", "agency", "launchers", "category", "kind",
                                       "outcome", "payloads_cataloged")}
                | {"payloads": [{k: p.get(k) for k in ("name", "state", "owner", "op_orbit", "inc", "jcat") if k in p}
                                for p in l.get("payloads") or []]}
                for l in s.get("launches") or []]
    return {"generated_at": s.get("generated_at"), "launches": launches}


# ---------- Cordon ----------

def _nga_names(cordon_id: str) -> tuple[str, str] | None:
    """'cordon:navwarn:4-1081-2026' -> ('navarea-iv-1081-26', 'NAVAREA IV 1081/26'): the key Orbit used, so match
    ids stay the same across the switch, and NGA's own way of writing the number."""
    m = re.match(r"cordon:navwarn:([A-Z0-9]+)-(\d+)-(\d{4})$", cordon_id or "")
    if not m or m.group(1) not in NGA_SERIES:
        return None
    slug, name = NGA_SERIES[m.group(1)]
    yy = m.group(3)[2:]
    return f"{slug}-{m.group(2)}-{yy}", f"{name} {m.group(2)}/{yy}"


AREA_LETTER = re.compile(r"(?m)^\s*([A-Z])\.\s+")


def _rings(geom: dict | None) -> list[list[list[float]]]:
    if not geom:
        return []
    if geom.get("type") == "Polygon":
        return [geom["coordinates"][0]]
    if geom.get("type") == "MultiPolygon":
        return [p[0] for p in geom["coordinates"]]
    return []


# Cordon's health states for its NGA reader in which it withholds the warnings (cordon/feed.py): Launch reads
# those as no reading. "failing" still serves the held set, so it is read.
NGA_UNREAD = ("stale", "never")


def cordon_read(body: bytes) -> dict:
    """NGA launch, debris and reentry warnings from Cordon's feed, as areas for matching. A warning whose
    `measures.hazard` is null (a missile firing, which Cordon also files under `launch`) is left out."""
    doc = json.loads(body)
    nga = (doc.get("health") or {}).get("nga-navwarnings") or {}
    areas, skipped = [], 0
    for f in doc.get("features") or []:
        p = f.get("properties") or {}
        m = p.get("measures") or {}
        if not p.get("id", "").startswith("cordon:navwarn:") or m.get("category") != "launch":
            continue
        names = _nga_names(p["id"])
        if not m.get("hazard") or not names:
            skipped += 1
            continue
        key, number = names
        broadcasts = [{"id": number, "issuer": "nga", "issued": p.get("data_as_of"), "url": NGA_PAGE,
                       "cordon_id": p["id"]}]
        for r in m.get("rebroadcasts") or []:
            rn = _nga_names(r.get("id") or "")
            broadcasts.append({"id": rn[1] if rn else r.get("number"), "issuer": "nga", "issued": r.get("issued"),
                               "url": NGA_PAGE, "cordon_id": r.get("id")})
        rings = _rings(f.get("geometry"))
        labels = [a.get("label") or "" for a in m.get("area_windows") or []]
        if len(labels) != len(rings):  # lettered areas without windows of their own: the letters from the text
            labels = AREA_LETTER.findall(m.get("text") or "")
        if len(labels) != len(rings):
            labels = [""] * len(rings)
        regions = [x.upper() for x in (m.get("sea"), m.get("place")) if x]
        for ring, label in zip(rings, labels):
            ring = [list(c[:2]) for c in ring]
            if len(ring) < 3:
                continue
            if ring[0] != ring[-1]:
                ring.append(list(ring[0]))
            areas.append({"source": "cordon-navwarn", "key": key, "label": label, "hazard": m.get("hazard"),
                          "regions": regions, "ring": notam.unwrap(ring), "windows": m.get("windows") or [],
                          "window_mode": m.get("window_mode"), "expires": p.get("valid_until"),
                          "cancels": m.get("cancels") or [], "broadcasts": broadcasts, "cordon_id": p["id"],
                          "text": m.get("text") or ""})   # for named_in; not written to the snapshot
    return {"generated_at": doc.get("generated_at"), "nga_state": nga.get("state"),
            "missile_firings_left_out": skipped, "areas": areas}


# ---------- Matching ----------

def _windows_of(area: dict) -> list[tuple[datetime, datetime]]:
    out = []
    for w in area.get("windows") or []:
        try:
            out.append((_dt(w["start"]), _dt(w["end"])))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def time_match(net: datetime, windows, max_h: float = WINDOW_MAX_H) -> tuple[datetime, datetime] | None:
    for s, e in windows:
        if e - s <= timedelta(hours=max_h) and s - timedelta(hours=BEFORE_H) <= net <= e:
            return s, e
    return None


def opening_match(net: datetime, windows, within_h: float | None = None,
                  max_days: float = NAMED_MAX_DAYS) -> tuple[datetime, datetime] | None:
    """A window over LONG_WINDOW_MAX_H, up to `max_days`, that opened at most `within_h` (OPENING_H) before `net`
    (or up to BEFORE_H after it): a several-day notice that opens for the launch and stays open for the backup days."""
    within_h = OPENING_H if within_h is None else within_h
    if within_h <= 0:
        return None
    for s, e in sorted(windows):
        if (timedelta(hours=LONG_WINDOW_MAX_H) < e - s <= timedelta(days=max_days)
                and s - timedelta(hours=BEFORE_H) <= net <= s + timedelta(hours=within_h)):
            return s, e
    return None


def day_match(net: datetime, windows, max_h: float = LONG_WINDOW_MAX_H) -> tuple[datetime, datetime] | None:
    """The first window up to `max_h` long that opens on `net`'s UTC day (a NET known only to the day)."""
    for s, e in sorted(windows):
        if e - s <= timedelta(hours=max_h) and s.astimezone(timezone.utc).date() == net.astimezone(timezone.utc).date():
            return s, e
    return None


# ---------- a notice that names the launch ----------

def _joined(s: str) -> str:
    """Upper case, hyphens inside a designator dropped: "NROL-136" and "NROL136" read the same."""
    return re.sub(r"(?<=[A-Z0-9])-(?=[A-Z0-9])", "", (s or "").upper())


def mission_words(u: dict) -> list[str]:
    """The launch's designators: words of LL2's mission name (and the name after "|") with letters and digits,
    four characters or more once joined. "Amazon Leo (LE-04)" -> ["LE04"]; "Starlink Group 31-2" -> [] (no letter)."""
    name = u.get("name") or ""
    src = " ".join([u.get("mission") or "", name.split("|", 1)[1] if "|" in name else ""])
    out = []
    for w in re.findall(r"[A-Z0-9]+", _joined(src)):
        if len(w) >= 4 and re.search(r"[A-Z]", w) and re.search(r"\d", w) and w not in out:
            out.append(w)
    return out


VERSION = re.compile(r"[A-Z]|VC?\d+[A-Z]?")   # a vehicle's last word that notices leave out: Vega-C, Starship V3, Vulcan VC4S


def vehicle_pattern(v: str | None) -> re.Pattern | None:
    """The vehicle's name as a notice writes it: its words up to the first number, and that number's first digit
    ("Ariane 64 Block 2" -> ARIANE 6, "Falcon 9 Block 5" -> FALCON 9, "Long March 2C" -> LONG MARCH 2C), at least
    four letters. None when there is nothing to read."""
    parts, words = [], re.split(r"[\s-]+", (v or "").upper().strip())
    for w in words:
        if not w or w == "BLOCK":
            break
        if w[0].isdigit():   # "2C" and "1A" whole; "64" and "2.1B/FREGAT" by the first digit
            parts.append(w if re.fullmatch(r"\d+[A-Z]+", w) else w[0])
            break
        parts.append(w)
        if re.search(r"\d", w):
            break
    if sum(c.isalpha() for c in "".join(parts)) < 4:
        return None
    if len(parts) > 1 and VERSION.fullmatch(parts[-1]) and len("".join(parts[:-1])) >= 4:
        # A version is often left out ("ROCKET VEGA(VV31)" for a Vega-C, "STARSHIP FLT-16" for a Starship V3): the name
        # counts without it, unless another version follows.
        base = r"[\s-]*".join(re.escape(x) for x in parts[:-1])
        return re.compile(rf"\b{base}(?:[\s-]*{parts[-1]}\b|\b(?![\s-]*(?:[A-Z]|[IVX]+|\d+|VC?\d+[A-Z]?)\b))")
    tail = "" if parts[-1].isdigit() and len(parts[-1]) == 1 else r"\b"
    return re.compile(r"\b" + r"[\s-]*".join(re.escape(x) for x in parts) + tail)


FLIGHT_NO = re.compile(r"(?i)\bflight(?:\s+test)?\s*#?(\d{1,3})\b")


def flight_number(u: dict) -> int | None:
    """The vehicle's flight number in the launch's name ("Starlink Group 31-3 (Starship Flight 16)" -> 16)."""
    m = FLIGHT_NO.search(u.get("mission") or "") or FLIGHT_NO.search(u.get("name") or "")
    return int(m.group(1)) if m else None


def flight_pattern(v: str | None, n: int | None = None) -> re.Pattern | None:
    """How a notice writes flight `n` of a vehicle, the number straight after its name ("STARSHIP FLT-16", "STARSHIP
    'FLT- 8'", "STARSHIP FLIGHT 16"); any flight, its number as the one group, without `n`."""
    p = vehicle_pattern(v)
    return re.compile(p.pattern + r"""[\s'"().,-]*(?:INTEGRATED\s+|TEST\s+)?(?:FLIGHT(?:\s+TEST)?|FLT)[\s'"#.-]*"""
                      r"(?:N[OR]\.?\s*)?0*" + (str(n) if n is not None else r"(\d{1,3})") + r"\b") if p else None


def other_flight(u: dict, text: str | None) -> str | None:
    """The words naming another flight of the launch's vehicle, when the listing gives its own flight number and the
    text numbers only others. A notice held open for a flight's backup days outlives its launch on the schedule."""
    n, p = flight_number(u), flight_pattern(u.get("vehicle"))
    found = {int(m.group(1)): m.group(0) for m in p.finditer(text.upper())} if text and p and n is not None else {}
    return next(iter(found.values())) if found and n not in found else None


def named_in(u: dict, text: str | None) -> tuple[str, str] | None:
    """(the words as the text writes them, "mission") when the text has a mission designator, (words, "flight") when it
    has the vehicle's name and this launch's flight number, (words, "vehicle") when it has the vehicle's name, else
    None."""
    if not text:
        return None
    up = text.upper()
    for w in mission_words(u):
        m = re.search(r"\b" + "-?".join(re.escape(c) for c in w) + r"\b", up)
        if m:
            return m.group(0), "mission"
    n = flight_number(u)
    pat = flight_pattern(u.get("vehicle"), n) if n is not None else None
    m = pat.search(up) if pat else None
    if m:
        return m.group(0), "flight"
    pat = vehicle_pattern(u.get("vehicle"))
    m = pat.search(up) if pat else None
    return (m.group(0), "vehicle") if m else None


def designators(u: dict) -> list[re.Pattern]:
    """How a notice names `u` alone: its mission designators (mission_words), its vehicle's flight number
    (flight_pattern), and a group number of its name ("Starlink Group 15-21") where the text writes it after SPACEX,
    STARLINK, STLK or GROUP ("SPACEX 15-21 STAGE 1")."""
    pats = [re.compile(r"\b" + "-?".join(re.escape(c) for c in w) + r"\b") for w in mission_words(u)]
    n = flight_number(u)
    if n is not None and flight_pattern(u.get("vehicle"), n):
        pats.append(flight_pattern(u.get("vehicle"), n))
    for g in re.findall(r"(?i)\bGROUP\s+(\d{1,2}-\d{1,2})\b", " ".join([u.get("mission") or "", u.get("name") or ""])):
        p = re.compile(rf"\b(?:SPACEX|STARLINK|STLK|GROUP)[\s(]+{re.escape(g)}\b")
        if p.pattern not in (x.pattern for x in pats):
            pats.append(p)
    return pats


def names_other(u: dict, named: dict[str, str]) -> str | None:
    """The words naming another listed launch, when a notice's text names one (`named`: launch id -> the words, from
    designators()) and not `u` itself. Such an area is that launch's: its place is not read for `u` (launch-1.51: the
    Starlink 15-21 booster's landing area off Baja, B5691/26, lay under Starship Flight 16's ground track)."""
    if not named or u.get("id") in named:
        return None
    return next(iter(named.values()))


def coarse(precision: str | None) -> bool:
    """Whether a NET of this precision is known only to the week, the month or coarser, so its date is a placeholder."""
    return precision not in FINE_PRECISION and precision not in DAY_PRECISION and not precision.startswith(DAY_PARTS)


def only_one(u: dict, upcoming: list[dict], text: str | None, windows: list[tuple[datetime, datetime]]) -> bool:
    """Whether `u` is the one listed launch that a notice naming its vehicle can be for: its NET, known to the hour or
    better, lies inside a window of WINDOW_MAX_H or less, and no other listed launch of a vehicle the text names falls in
    any window of the notice (one known only to the day or the month: on the day, or in the month, of a window)."""
    if u.get("net_precision") not in FINE_PRECISION:
        return False
    net = _dt(u["net"])
    if not any(s <= net <= e and e - s <= timedelta(hours=WINDOW_MAX_H) for s, e in windows):
        return False
    return not any(_falls_in(x, windows) for x in upcoming
                   if x is not u and x.get("net") and named_in({"vehicle": x.get("vehicle")}, text) is not None)


def only_from(u: dict, upcoming: list[dict], place: tuple[str, float, float] | None,
              windows: list[tuple[datetime, datetime]]) -> bool:
    """Whether `u` is the one listed launch that a notice naming its launch place (noticename.launch_place) can be for:
    its pad is within SITE_NM of the place, its NET, known to the hour or better, lies inside a window of WINDOW_MAX_H
    or less, and no other listed launch from there falls in any window of the notice (one known only to the day or
    coarser: on the day, or in the month, of a window)."""
    def there(x: dict) -> bool:
        return x.get("lat") is not None and notam.haversine_nm(x["lat"], x["lon"], place[1], place[2]) <= SITE_NM
    if not place or not there(u) or u.get("net_precision") not in FINE_PRECISION:
        return False
    net = _dt(u["net"])
    if not any(s <= net <= e and e - s <= timedelta(hours=WINDOW_MAX_H) for s, e in windows):
        return False
    return not any(_falls_in(x, windows) for x in upcoming if x is not u and x.get("net") and there(x))


def _falls_in(x: dict, windows: list[tuple[datetime, datetime]]) -> bool:
    """Whether a listing falls in any of the windows, or, known only to the day or coarser, on a window's day or in its
    month."""
    t, p = _dt(x["net"]), x.get("net_precision")
    if p in FINE_PRECISION:
        return any(s <= t <= e for s, e in windows)
    fmt = "%Y%m%d" if p in DAY_PRECISION else "%Y%m"
    return any(t.strftime(fmt) in (s.strftime(fmt), e.strftime(fmt)) for s, e in windows)


def corridor_of(corridors: list[dict], lat: float, lon: float, within_nm: float = 15) -> dict | None:
    best = None
    for c in corridors:
        d = notam.haversine_nm(lat, lon, c["pad"][1], c["pad"][0])
        if d <= within_nm and (best is None or d < best[0]):
            best = (d, c)
    return best[1] if best else None


def corridor_bands(corridors: list[dict], lat: float, lon: float, within_nm: float = 15) -> list[dict] | None:
    c = corridor_of(corridors, lat, lon, within_nm)
    return c["bands"] if c else None


def flown_inclinations(flown: list[dict] | None, lat: float, lon: float, within_nm: float = SITE_NM,
                       min_n: int = MIN_FLOWN, near: float = FLOWN_NEAR) -> list[float]:
    """Inclinations (to 0.5 degree) flown from within `within_nm` of the pad, each where GCAT shows at least `min_n`
    launches within `near` degrees of it, so a one-off orbit does not open its azimuth (24 Nov 2026: about 80 of 360
    degrees pass at Vandenberg and the Cape). Orbits a little apart count together: in half-degree bins, ten launches
    at 80 to 81.5 degrees from Vandenberg had counted as none (docs/validation/flown-near.md)."""
    incs = [f["inc"] for f in flown or [] if f.get("inc") is not None and f.get("lat") is not None
            and notam.haversine_nm(lat, lon, f["lat"], f["lon"]) <= within_nm]
    keys = sorted({round(i * 2) / 2 for i in incs})
    return [k for k in keys if sum(1 for i in incs if abs(i - k) <= near + 1e-9) >= min_n]


def launch_azimuths(lat: float, inc: float) -> list[float]:
    """The two launch azimuths for inclination `inc` from latitude `lat` (spherical earth, cos i = cos(lat) sin(az)).
    An inclination below the latitude cannot be flown directly: due east (or west, retrograde) is the nearest."""
    s = math.cos(math.radians(inc)) / math.cos(math.radians(lat))
    if abs(s) >= 1:
        return [90.0] if s > 0 else [270.0]
    b = math.degrees(math.asin(s))
    return [b % 360, (180 - b) % 360]


def _az_off(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def ground_track(lat: float, lon: float, inc: float, north: bool, t0_min: float, t1_min: float,
                 step_s: int = TRACK_STEP_S, period_min: float = ORBIT_MIN) -> list[tuple[float, float, float]]:
    """(minutes, lat, lon) of a circular orbit of `inc` that starts at the pad at NET, heading north or south, over a
    rotating earth. Spherical, no ascent: the track runs ahead of the vehicle by a few minutes, which TRACK_SLACK covers."""
    i, phi = math.radians(inc), math.radians(lat)
    si = math.sin(i)
    if si < 1e-6:
        return []
    u0 = math.asin(max(-1.0, min(1.0, math.sin(phi) / si)))
    if not north:
        u0 = math.pi - u0
    rel0 = math.atan2(math.cos(i) * math.sin(u0), math.cos(u0))
    n = 2 * math.pi / (period_min * 60)
    out, t = [], t0_min * 60
    while t <= t1_min * 60:
        u = u0 + n * t
        la = math.degrees(math.asin(si * math.sin(u)))
        lo = lon + math.degrees(math.atan2(math.cos(i) * math.sin(u), math.cos(u)) - rel0 - EARTH_RATE * t)
        out.append((t / 60, la, (lo + 180) % 360 - 180))
        t += step_s
    return out


def track_orbits(lat: float, bearing: float, incs: list[float],
                 implied: float | None = None) -> list[tuple[float, bool]]:
    """Orbits (inclination, heading north) that fit a launch whose farthest matched area lies on `bearing`: the
    flown inclinations whose launch azimuth is within TRACK_AZ_TOL of it, else `implied` (the area's
    inclination_est, incbias.implied; the bearing's plain reading when not given) and 1.5 and 3 degrees either side."""
    north = bearing >= 270 or bearing < 90
    fits = [(i, north) for i in incs
            if any(_az_off(bearing, x) <= TRACK_AZ_TOL and ((x >= 270 or x < 90) == north) for x in launch_azimuths(lat, i))]
    if fits:
        return fits
    i0 = history.inclination(lat, bearing) if implied is None else implied
    return [(i0 + d, north) for d in (-3, -1.5, 0, 1.5, 3) if 0 < i0 + d < 180]


def track_fit(lat: float, lon: float, net: datetime, orbits: list[tuple[float, bool]], ring: list,
              windows: list[tuple[datetime, datetime]]) -> dict | None:
    """The first pass of any of `orbits`' ground tracks within TRACK_NM of the area's edge, at a time its window
    allows (TRACK_SLACK either side), or None."""
    la, lo = notam.centroid(ring)
    radius = min(300.0, max((notam.haversine_nm(la, lo, p[1], p[0]) for p in ring), default=0.0))
    best = None
    for inc, north in orbits:
        for t, tla, tlo in ground_track(lat, lon, inc, north, *TRACK_MIN):
            d = notam.haversine_nm(la, lo, tla, tlo)
            if d > TRACK_NM + radius:
                continue
            at = net + timedelta(minutes=t)
            if any(s - timedelta(minutes=TRACK_SLACK[1]) <= at <= e + timedelta(minutes=TRACK_SLACK[0]) for s, e in windows):
                if best is None or d < best["nm"]:
                    best = {"inc": round(inc, 1), "north": north, "t_min": round(t), "nm": round(max(0.0, d - radius))}
    return best


def corridor_off(corridor: dict | None, incs: list[float], lat: float, az: float) -> float | None:
    """Degrees from bearing `az` to the nearest bearing flown from the pad: a launch azimuth (either branch) of an
    inclination flown from the site, or a charted band's azimuths. None where the pad has neither."""
    offs = [_az_off(az, x) for i in incs for x in launch_azimuths(lat, i)]
    for b in (corridor or {}).get("bands") or []:
        offs.append(0.0 if b["from"] <= az % 360 < b["to"] else min(_az_off(az, b["from"]), _az_off(az, b["to"])))
    return min(offs) if offs else None


def place_test(corridor: dict | None, incs: list[float], lat: float, az: float, dist: float) -> tuple[bool, str]:
    """Whether an area fits a launch from this pad in place, and why. A pad's charted bands (patterns.json) rule an
    area out only when they rest on MIN_BAND_EVENTS events or more; below that, an area on the azimuth (+-AZ_TOL) of
    an inclination GCAT shows flown from the site, within PLACE_NM, fits too. An area within NEAR_PAD_NM always fits.
    A pad with no bands and no GCAT launches keeps the plain PLACE_NM rule."""
    if dist <= NEAR_PAD_NM:
        return True, f"within {NEAR_PAD_NM} NM of the pad"
    bands = corridor["bands"] if corridor else None
    if bands:
        # Inside a band's azimuths (+-5 degrees) and its downrange distances (x0.5 - 50 NM to x1.25 + 100 NM).
        if any(b["from"] - 5 <= az < b["to"] + 5
               and b["downrange_nm"][0] * 0.5 - 50 <= dist <= b["downrange_nm"][1] * 1.25 + 100 for b in bands):
            return True, "azimuth band and downrange distance seen in the history for this pad"
    events = (corridor or {}).get("events")
    rich = bool(bands) and (events is None or events >= MIN_BAND_EVENTS)
    if rich or (bands and not incs):
        return False, "outside the azimuth bands and distances in the history for this pad"
    if not incs:
        if dist <= PLACE_NM:
            return True, f"within {PLACE_NM} NM of the pad {NO_HISTORY}"
        return False, f"over {PLACE_NM} NM from the pad"
    thin = f"the pad's charted history is thin ({events or 0} events)"
    if dist > PLACE_NM:
        return False, f"over {PLACE_NM} NM from the pad; {thin}"
    fits = [i for i in incs if any(_az_off(az, x) <= AZ_TOL for x in launch_azimuths(lat, i))]
    if fits:
        best = min(fits, key=lambda i: min(_az_off(az, x) for x in launch_azimuths(lat, i)))
        return True, (f"on the azimuth of a {best:g}-degree orbit flown from this site (GCAT), within {PLACE_NM} NM; "
                      f"{thin}")
    return False, f"off the azimuths of the orbits flown from this site (GCAT); {thin}"


def match(upcoming: list[dict], areas: list[dict], corridors: list[dict], recent: list[dict],
          flown: list[dict] | None = None, bias: list[list] | None = None,
          area_bias: list[list] | None = None) -> list[dict]:
    """`flown`: GCAT launches as {lat, lon, inc} (history/ledger.json), read where a pad's charted bands are thin.
    `bias`: incbias samples (history/inc_bias.json), which correct each area's implied inclination; a row's
    `inclination_n` is how many past launches corrected it (0: the bearing's plain reading stands) and
    `inclination_sd` the spread of their errors. `area_bias`: incbias.area_samples, for areas nearer than
    incbias.LIKE_NM (a like distance)."""
    rows = []
    pats = [(x.get("id"), designators(x)) for x in upcoming]
    named_cache: dict[int, dict[str, str]] = {}
    # Each area's text, or its twin's where its own names no vehicle and no listed launch (noticename.texts).
    said = noticename.texts(areas, lambda t: any(p.search(t.upper()) for _, ps in pats for p in ps))

    def named_by_text(i: int) -> dict[str, str]:
        if i not in named_cache:
            up, found = said[i][0].upper(), {}
            if up:
                for lid, ps in pats:
                    for p in ps:
                        m = p.search(up)
                        if m:
                            found[lid] = m.group(0)
                            break
            named_cache[i] = found
        return named_cache[i]

    for u in upcoming:
        if u.get("lat") is None or not u.get("net"):
            continue
        net = _dt(u["net"])
        day = u.get("net_precision") in DAY_PRECISION
        vague = coarse(u.get("net_precision"))
        corridor = corridor_of(corridors, u["lat"], u["lon"])
        incs = flown_inclinations(flown, u["lat"], u["lon"])
        mine: list[dict] = []
        for i, a in enumerate(areas):
            if a.get("off_live"):   # a NOTAM whose text says it is not a launch (nms.off_live): shown on request only
                continue
            wins = _windows_of(a)
            hit = None if day else time_match(net, wins)
            name = named_in(u, a.get("text"))
            if vague and not (name and name[1] == "mission"):
                continue
            if not hit and name and name[1] == "mission":
                # A notice naming the mission counts over its whole B) to C) span, not only its D) windows.
                span = a.get("span") or {}
                whole = [(_dt(span["start"]), _dt(span["end"]))] if span.get("start") and span.get("end") else []
                hit = time_match(net, wins + whole, NAMED_MAX_DAYS * 24)
            long = by_place = False
            if not hit:
                # A window over WINDOW_MAX_H: kept only if the place (or, in on_track, the ground track) also fits.
                # A NET known only to the day: any window up to a day long that opens on that UTC day, the same way.
                hit = day_match(net, wins) if day else time_match(net, wins, LONG_WINDOW_MAX_H)
                if not hit and not day:
                    hit = opening_match(net, wins)
                long = bool(hit)
            if not hit:
                continue
            la, lo = notam.centroid(a["ring"])
            az = history.bearing(u["lat"], u["lon"], la, lo)
            dist = notam.haversine_nm(u["lat"], u["lon"], la, lo)
            rd = incbias.reading(u["lat"], u["lon"], az, bias, dist, area_bias)
            inc_est, inc_n = rd["inc"], rd["n"]
            place, place_basis = place_test(corridor, incs, u["lat"], az, dist)
            by_mission = bool(name and name[1] == "mission")
            other = None if by_mission else names_other(u, named_by_text(i))
            other_veh = None if by_mission or other else noticename.other_vehicle(u.get("vehicle"), said[i][0])
            other_flt = None if by_mission or other or other_veh else other_flight(u, said[i][0])
            if other or other_veh or other_flt:
                place, name = False, None
                twin = said[i][1]
                who = f"{twin}, with the same window over the same area," if twin else "the notice"
                what = f"another listed launch ({other})" if other else \
                    f"another vehicle ({other_veh})" if other_veh else f"another flight ({other_flt})"
                other = other or other_veh or other_flt
                place_basis = f"{who} names {what}, so its place is not read for this one"
            elif not place and not long:
                at = noticename.launch_place(a.get("text"))
                if at and only_from(u, upcoming, at, wins):
                    place = by_place = True
                    place_basis = (f"the notice says the launch is from this launch's place ({at[0]}), and it is the one "
                                   f"listed launch from there in the notice's windows")
            if long:
                hours = (hit[1] - hit[0]).total_seconds() / 3600
                if place and NO_HISTORY in place_basis:
                    # Nearness alone, at a pad with no history, is too little beside a window this long.
                    place = False
                elif place and dist > PLACE_NM:
                    # Far downrange a pad's bands are wide and a long window holds many launches: only the launch's
                    # own ground track (on_track) places such an area.
                    place = False
                    place_basis = (f"over {PLACE_NM} NM from the pad on a window of {hours:g} h: it counts only "
                                   f"under the launch's ground track")
                elif day:
                    place_basis += (f"; the listing gives only the day and the window opens that UTC day ({round(hours, 1):g} h), "
                                    f"so it counts only because the place fits")
                else:
                    place_basis += f"; the window runs {round(hours, 1):g} h, so it counts only because the place fits"
                    if hours > LONG_WINDOW_MAX_H:
                        opened = (net - hit[0]).total_seconds() / 3600
                        place_basis += (f" and it opened {round(opened, 1):g} h before NET (a notice held open for the "
                                        f"backup days)")
            level = "time and place" if place else "time"
            if name and name[1] == "vehicle" and not place and not only_one(u, upcoming, a.get("text"), wins):
                name = None   # many launches share a vehicle: its name alone counts only where one listed launch fits
            grouped = None
            if place:
                for g in recent:
                    site = g.get("site") or {}
                    if g.get("time") and site.get("lat") is not None:
                        t = _dt(g["time"])
                        if hit[0] - timedelta(hours=BEFORE_H) <= t <= hit[1] and notam.haversine_nm(
                                site["lat"], site["lon"], u["lat"], u["lon"]) <= 30:
                            grouped = {"launch_tag": g["launch_tag"], "time": g["time"], "vehicle": g["vehicle"]}
                            level = "grouped"
            mine.append({"launch": u["id"], "launch_name": u["name"], "net": u["net"], "area": a.get("key") or a.get("id"),
                         "area_i": i, "area_source": a.get("source"), "window": [_iso(hit[0]), _iso(hit[1])], "level": level,
                         "azimuth": round(az, 1), "distance_nm": round(dist), "place_basis": place_basis,
                         "inclination_est": inc_est, "inclination_n": inc_n, "inclination_sd": rd["sd"],
                         "inclination_basis": incbias.basis(inc_n, rd["like"]), "grouped_with": grouped,
                         "named": name[0] if name else None, "named_by": name[1] if name else None, "track": None,
                         **({"named_place": at[0]} if by_place else {}),
                         **({"named_return": True} if name and name[1] != "mission" and not place and names_reentry(a) else {}),
                         **({"long_window": True} if long else {}), **({"day_listing": True} if long and day else {}),
                         **({"names_other": other} if other else {})})
        rows += [r for r in on_track(u, net, mine, areas, incs, day, corridor, [t for t, _ in said])
                 if not (r.get("long_window") and r["level"] == "time")]
    return rows


def on_track(u: dict, net: datetime, mine: list[dict], areas: list[dict], incs: list[float],
             day: bool = False, corridor: dict | None = None, texts: list[str] | None = None) -> list[dict]:
    """A launch's time-only rows whose area lies under its ground track (track_fit) become time and place, with
    `track` {inc, north, t_min, nm}. The orbit comes from the launch's own farthest place-matched area beyond
    NEAR_PAD_NM; a launch without one has no direction, so its time-only rows stay as they are. `day`: the NET is
    known only to the day, so the track is timed from the opening of that area's matched window. An area within
    PLACE_NM of the pad more than CORRIDOR_DEG off every bearing flown from it (corridor_off) stays time only, with
    `track_aside`: the track has come round the earth, and the area is not on this launch's ascent. One beyond PLACE_NM
    whose words say it is no launch's debris area (noticename.not_downrange) stays time only too. `texts`: each area's
    text, its twin's where its own names nothing."""
    placed = [r for r in mine if r["level"] != "time" and r["distance_nm"] > NEAR_PAD_NM]
    if not placed:
        return mine
    # An area tied only because its notice names the launch place (`named_place`) is a hazard area whose middle may lie
    # well off the heading: it gives the orbit only where no other area does.
    far = max([r for r in placed if not r.get("named_place")] or placed, key=lambda r: r["distance_nm"])
    if day:
        net = _dt(far["window"][0])
    orbits = track_orbits(u["lat"], far["azimuth"], incs, far.get("inclination_est"))
    for r in mine:
        if r["level"] != "time" or r.get("names_other"):
            continue
        fit = track_fit(u["lat"], u["lon"], net, orbits, areas[r["area_i"]]["ring"], _windows_of(areas[r["area_i"]]))
        off = None if r["distance_nm"] > PLACE_NM else corridor_off(corridor, incs, u["lat"], r["azimuth"])
        if fit and off is not None and off > CORRIDOR_DEG:
            r["track_aside"] = round(off)
            r["place_basis"] += (f"; the ground track of a {fit['inc']:g}-degree orbit passes it about {fit['t_min']} min "
                                 f"after NET, but it lies {off:.0f} degrees off every bearing flown from this pad, within "
                                 f"{PLACE_NM:,} NM of it: the track has come round the earth, so it is not placed")
            continue
        why = noticename.not_downrange(areas[r["area_i"]], texts[r["area_i"]] if texts else None) \
            if fit and r["distance_nm"] > PLACE_NM else None
        if why:
            r["place_basis"] += (f"; the ground track of a {fit['inc']:g}-degree orbit passes it about {fit['t_min']} min "
                                 f"after NET, but {why}, so it is not placed")
            continue
        if fit:
            r["level"], r["track"] = "time and place", fit
            # The bearing to an area thousands of miles downrange says nothing of the orbit (NG-25's South Pacific
            # areas read 134.6 against a 51.5-degree track, 25 Nov 2026): the track's own inclination stands.
            r["inclination_est"], r["inclination_basis"] = fit["inc"], "the ground track that passes over the area"
            r["inclination_n"] = None
            after = "its window opens" if day else "NET"
            r["place_basis"] = (f"under the ground track of a {fit['inc']:g}-degree orbit (from this launch's area "
                                f"{far['area']}) about {fit['t_min']} min after {after}, {fit['nm']} NM off the area")
            if r.get("day_listing"):
                r["place_basis"] += "; the listing gives only the day, so it counts only because the track fits"
            elif r.get("long_window"):
                r["place_basis"] += "; the window runs over 6 h, so it counts only because the track fits"
    return mine


def tfr_areas(tfrs: list[dict], details: dict) -> list[dict]:
    """TFRs as areas for matching, with the UTC windows read from each TFR's XML (tfr_detail). A TFR whose XML
    was not read has no window and is shown but not time-matched."""
    out = []
    for t in tfrs:
        d = t.get("detail") or details.get(t["id"]) or {}
        for i, ring in enumerate(t["rings"]):
            out.append({"source": "faa-tfr", "id": f"FDC {t['id']}", "label": t.get("description"), "ring": ring,
                        "windows": list(d.get("windows") or []), "detail": d or None})
    return out


# A closure whose own words name a reentry (launch-1.46): "REENTRY", "RE-ENTRY" or "RE ENTRY" in the notice's text,
# its label or its hazard. A returning stage, a spacecraft coming home and falling debris all count. NGA's "SPACE DEBRIS"
# warnings mostly do not say whether the debris is a stage falling during a launch or something reentering, so one is a
# reentry only when its text says so. The Live map's "Reentry" filter reads the area's `reentry` flag.
REENTRY = re.compile(r"\bRE-?\s?ENTRY\b", re.I)


def names_reentry(area: dict) -> bool:
    """Does the area's notice name a reentry (REENTRY)?"""
    return any(isinstance(area.get(k), str) and REENTRY.search(area[k]) for k in ("text", "label", "hazard"))


# A closure whose own words say space debris or falling debris (launch-1.53): "SPACE DEBRIS" (NGA's hazard and some
# NOTAMs), "UNBURNED DEBRIS", "DEBRIS RETURN" (New Zealand's Rocket Lab areas), a space return with debris, or "DEBRIS"
# and "FALL" in one sentence ("DEBRIS FM THIS LAUNCH WILL FALL WI ...", "EST
# FALL AREA OF UNBURNED DEBRIS", "DEBRIS FALLING AREA"). Such a notice covers a stage falling during a launch and
# something reentering alike, and mostly does not say which. A "DEBRIS RESPONSE AREA" is left out: it is held in case
# a vehicle breaks up, not an area where debris is expected. The Live map's "Reentry and space debris" filter takes a
# closure that names a reentry (`reentry`) or, failing that, debris (`debris`), and keeps the two apart.
DEBRIS = re.compile(r"\bSPACE\s+DEBRIS\b|\bUNBURNED\s+DEBRIS\b|\bDEBRIS\s+RETURN\b"
                    r"|\bSPACE\s+(?:RTN|RETURN)\b[^.]{0,40}?\bDEBRIS\b"
                    r"|\bDEBRIS\b(?!\s+RESPONSE)[^.]{0,60}?\bFALL|\bFALL\w*[^.]{0,40}?\bDEBRIS\b(?!\s+RESPONSE)", re.I)


def names_debris(area: dict) -> bool:
    """Does the area's notice say space debris or falling debris (DEBRIS)?"""
    return any(isinstance(area.get(k), str) and DEBRIS.search(area[k]) for k in ("text", "label", "hazard"))


# Upper-stage disposal (launch-1.57): an area of a launch's that lies beyond the ascent's first pass. Kept apart, under
# the Live map's "Reentry and space debris" filter, from a notice whose text says reentry or debris (most say only
# "rocket launching"). Four ways (disposal()), each naming no launch beyond what matching already tied:
#   downrange  a far area joined to a closure with no listed launch under its ground track (unlistedpath.downrange);
#   tied       an area matched to a scheduled launch (placed() or named) at least DISPOSAL_MIN_NM from its pad, whose
#              ground-track pass is more than ASCENT_MIN after NET, or whose window opens DISPOSAL_LATE_MIN or more
#              after NET, or, with no pass read, beyond DISPOSAL_FAR_NM (no ascent area of a launch to orbit seen
#              that far but on the first pass);
#   named      an area whose notice names one listed launch or its vehicle, that far out and opening that late
#              (disposal_named(): R0245/26, "VEGA-C VV31", opening 169 minutes after its NET);
#   far        an area tied to nothing, DISPOSAL_SITE_NM or more from every site GCAT shows a launch from since
#              DISPOSAL_SITES_SINCE, with windows of DISPOSAL_WINDOW_H or less (HYDROPAC 3682/26, a strip in the Indian
#              Ocean 2,186 NM from the nearest site, open 76 minutes a day). A second stage's drop zone that far out on
#              the first pass of a launch nobody lists would be classed here too.
# A rule that also named the launch from a window opening some hours after a listed NET under one of its orbit's
# later passes was tried on the snapshot of 22 Dec 2026 and left out: over a few hours of track, every flown
# inclination and both directions, it fitted most far areas to some launch (docs/validation/disposal.md).
DISPOSAL_MIN_NM = 1000      # ascent.LATER_MIN_NM: nearer, an area is the ascent's
DISPOSAL_FAR_NM = 2500      # catalog's live-path area limit
DISPOSAL_LATE_MIN = 30      # an ascent area is open at liftoff; a stage disposed of on orbit comes an hour or more after
ASCENT_MIN = 20             # ascent.FIRST_MIN: the first pass's ascent areas lie within ~15 min of flight
DISPOSAL_SITE_NM = 2000
DISPOSAL_SITES_SINCE = "2016"
DISPOSAL_WINDOW_H = 6
DISPOSAL_NAMED_H = 6        # hours after NET a notice naming the launch or its vehicle may open and be its disposal area


def _disposal_tied(m: dict) -> dict | None:
    nm = m.get("distance_nm")
    if nm is None or nm < DISPOSAL_MIN_NM or not (placed(m) or m.get("named_by")):
        return None
    net, win = _parse_dt(m.get("net")), m.get("window") or [None]
    opens = _parse_dt(win[0])
    after = round((opens - net).total_seconds() / 60) if net and opens else None
    t = (m.get("track") or {}).get("t_min")
    if not ((t is not None and t > ASCENT_MIN) or (after is not None and after >= DISPOSAL_LATE_MIN)
            or (t is None and nm > DISPOSAL_FAR_NM)):
        return None
    return {"by": "tied", "launch": m.get("launch"), "name": m.get("launch_name"), "nm": round(nm),
            **({"t_min": t} if t is not None else {}), **({"after_min": after} if after is not None else {})}


def disposal_sites(ledger_rows: list[dict]) -> list[tuple[float, float]]:
    """The sites (lat, lon, to 0.1 degree) GCAT shows a launch of any kind from since DISPOSAL_SITES_SINCE."""
    return sorted({(round(x["site"]["lat"], 1), round(x["site"]["lon"], 1)) for x in ledger_rows or []
                   if (x.get("site") or {}).get("lat") is not None and (x.get("time") or "") >= DISPOSAL_SITES_SINCE})


def _far_from(a: dict, sites: list[tuple[float, float]]) -> int | None:
    ring = a.get("ring") or []
    wins = [(_parse_dt(w.get("start")), _parse_dt(w.get("end"))) for w in a.get("windows") or []]
    if len(ring) < 3 or not sites or not wins or any(not s or not e or e - s > timedelta(hours=DISPOSAL_WINDOW_H)
                                                     for s, e in wins):
        return None
    la, lo = notam.centroid(ring)
    nm = min(notam.haversine_nm(la, lo, s[0], s[1]) for s in sites)
    return round(nm) if nm >= DISPOSAL_SITE_NM else None


def disposal_named(areas: list[dict], upcoming: list[dict]) -> dict[int, dict]:
    """{area index: {by "named", ...}} of the areas (with their texts) whose notice, or its twin (noticename.texts,
    `via`), names one listed launch's mission or its vehicle, at least DISPOSAL_MIN_NM from its pad, with a window
    opening DISPOSAL_LATE_MIN to DISPOSAL_NAMED_H after its NET. A vehicle's name counts only where one listed launch
    fits, launches known only to the day or the month included; a maker's name (SPACEX) never does."""
    listed = [(u, _dt(u["net"]), designators(u)) for u in upcoming if u.get("net") and u.get("lat") is not None]
    said = noticename.texts(areas, lambda t: any(p.search(t.upper()) for _, _, ps in listed for p in ps))
    out = {}
    for i, a in enumerate(areas):
        text, via = said[i]
        wins = sorted(_windows_of(a))
        fams = set(noticename.vehicles(text)) - noticename.MAKERS
        if a.get("off_live") or not text or not wins or not a.get("ring"):
            continue
        by_name = [x for x in listed if any(p.search(text.upper()) for p in x[2])]
        same = by_name or [x for x in listed if fams and x[0].get("vehicle")
                           and not noticename.other_vehicle(x[0]["vehicle"], text) and not other_flight(x[0], text)]
        la, lo = notam.centroid(a["ring"])
        hits, loose = [], 0
        for u, net, _ in same:
            if u.get("net_precision") not in FINE_PRECISION:
                loose += any(s.strftime("%Y%m") == net.strftime("%Y%m") for s, _ in wins)
                continue
            after = next(((s - net).total_seconds() / 60 for s, _ in wins
                          if timedelta(minutes=DISPOSAL_LATE_MIN) <= s - net <= timedelta(hours=DISPOSAL_NAMED_H)), None)
            nm = notam.haversine_nm(u["lat"], u["lon"], la, lo)
            if after is not None and nm >= DISPOSAL_MIN_NM:
                hits.append({"by": "named", "launch": u["id"], "name": u.get("name"), "nm": round(nm),
                             "after_min": round(after), **({"via": via} if via else {})})
        if len(hits) == 1 and not loose:
            out[i] = hits[0]
    return out


def disposal(areas: list[dict], matches: list[dict] | None, rows: list[dict] | None,
             sites: list[tuple[float, float]] | None, named: dict[int, dict] | None = None) -> int:
    """Marks each area of an upper stage's disposal (the rules above) with `disposal` {by, ...}, in place. `rows`:
    unlisted.closures' rows after unlistedpath.downrange; `sites`: disposal_sites(); `named`: disposal_named().
    Returns how many."""
    far, in_row = {}, set()
    for u in rows or []:
        for n in u.get("notices") or []:
            if n.get("downrange"):
                far[n["key"]] = {"by": "downrange", "row": u.get("id"), "site": u.get("site"), **n["downrange"]}
            else:
                in_row.add(n["key"])
    tied: dict[int, dict] = {}
    held = set()   # placed or named on a launch: that launch's to explain (a time-only match says nothing of place)
    for m in matches or []:
        i = m.get("area_i")
        if i is None:
            continue
        if placed(m) or m.get("named_by"):
            held.add(i)
        d = _disposal_tied(m)
        if d and (i not in tied or d["nm"] > tied[i]["nm"]):
            tied[i] = d
    n = 0
    for i, a in enumerate(areas):
        a.pop("disposal", None)
        key = a.get("key") or a.get("id")
        if a.get("off_live"):
            continue
        d = far.get(key) or tied.get(i) or (named or {}).get(i)
        if d is None and i not in held and key not in in_row:
            nm = _far_from(a, sites or [])
            d = {"by": "far", "site_nm": nm} if nm is not None else None
        if d:
            a["disposal"] = d
            n += 1
    return n


# The levels at which a match ties a closure to a launch for the ledger (catalog.closures_from_matches): time and
# place, grouped, or the notice naming the mission.
def placed(m: dict) -> bool:
    return m.get("level") in ("time and place", "grouped") or m.get("named_by") == "mission"


# Launch Library 2's statuses for a flight still under way: lifted off, but the mission (a returning stage or ship)
# not over. Starship Flight 16 read "Deployed" on 21 Dec 2026 with its ship's return areas open for the next day.
STILL_FLYING = {"In Flight", "Deployed"}


def mark_flown(areas: list[dict], closures: list[dict], records: list[dict], matches: list[dict],
               now: str | None = None) -> int:
    """A live area that was tied to a launch while it was scheduled (the launch ledger's `closures`, written from
    placed matches each run) and whose launch has flown (a History record with status "launched": GCAT, or Launch
    Library 2's flown statuses, catalog.LL2_FLOWN) gains `flown`, [{ll2, id, name, time}], soonest first, even when the
    notice's windows or backup days are still open. Left alone:
      - an area a scheduled launch still places (`matches`), so a notice shared with a launch still to fly stays with
        it; a launch that scrubbed is still scheduled, so its notice stays too;
      - while Launch Library 2 lists the flight as still under way (STILL_FLYING), an area whose notice says reentry or
        space debris and has a window ending after `now`: the vehicle's own return may still be to come.
    Nothing is removed: the Live map hides these by default (standing "Flown, notice still open"). Returns how many
    areas were marked."""
    flew = {r["ll2"]: r for r in records or [] if r.get("status") == "launched" and r.get("ll2") and r.get("time")}
    still = {m.get("area") for m in matches or [] if placed(m)}
    by_area: dict[str, dict[str, dict]] = {}
    for c in closures or []:
        r = flew.get(c.get("ll2"))
        if r and c.get("area"):
            by_area.setdefault(c["area"], {})[r["ll2"]] = r

    def returning(a: dict) -> bool:
        ahead = any((w.get("end") or "") > now for w in a.get("windows") or []) if now else True
        return ahead and bool(a.get("reentry") or a.get("debris") or names_reentry(a) or names_debris(a))

    n = 0
    for a in areas or []:
        a.pop("flown", None)
        k = a.get("key") or a.get("id")
        if k not in by_area or k in still:
            continue
        rs = [r for r in by_area[k].values() if not (r.get("ll2_status") in STILL_FLYING and returning(a))]
        if rs:
            a["flown"] = sorted(({"ll2": r["ll2"], "id": r.get("id"), "time": r["time"],
                                  "name": r.get("label") or r.get("name") or r.get("payload")} for r in rs),
                                key=lambda x: x["time"])
            n += 1
    return n


TFR_ID = re.compile(r"^(\d)/(\d{4})$")


def tfr_xml_url(nid: str) -> str | None:
    m = TFR_ID.match(nid)
    return TFR_XML.format(a=m.group(1), b=m.group(2)) if m else None
