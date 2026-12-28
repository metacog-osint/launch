"""Whose launch a notice says it is for, read from its text: the vehicle it names, and the listed launch it names.

A notice that names a vehicle is never tied to a launch of another vehicle (launch-1.66, docs/validation/names-vehicle.md).
Two readings:

  vehicles()   the vehicles a text names, as families ("VEGA-C VV31" -> Vega, "CZ-2F" -> LM-2F, "SPACEX" -> SpaceX, a
               maker that stands for any of its vehicles). A word that is also a waypoint, a military area or a part of
               another word (DELTA, ALPHA, ERIS) counts only with the rest of the vehicle's name beside it.
  texts()      each area's text for this test. An area whose own text names no vehicle and no listed launch takes the
               text of its twin: a notice that does name one, with a window that opens and closes within TWIN_MIN of one
               of the area's and TWIN_SHARE or more of the smaller of the two areas inside the other. NGA's HYDROPAC
               3753/26 says only "rocket launching"; its area A holds Chile's R0245/26 ("SPACE ROCKET LAUNCH VEGA-C
               VV31") and has the same 12:33 to 13:49Z window.

A twin's text only ever says that an area is NOT a launch's. It never ties an area to the launch it names.

Two more readings of the same text (docs/validation/far-text.md, docs/validation/named-place.md):

  not_downrange()  why a far area is not a launch's debris area by its own words: they name no space activity (a test
                   range's closure), or they warn of a reentry nobody controls.
  launch_place()   the launch place a text names ("SPACE LAUNCH FROM BOCA CHICA") and where it is.

Standard library only; no request.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

from . import history, notam, overlap

TWIN_MIN = 5         # minutes a twin's window may open or close either side of the area's
TWIN_SHARE = 0.5     # of the smaller area, inside the other
TWIN_SAME = 0.95     # intersection over union at which two areas are one
TWIN_HOPS = 2        # a twin of a twin counts (one state's part of an area, the whole area, another state's part), no more

# (family, the words in a notice's text, the vehicle names it covers: Launch Library 2's, GCAT's or Launch's own).
_FAMILIES = [(f, re.compile(t), re.compile(v)) for f, t, v in (
    ("Vega", r"\bVEGA(?:[\s-]*(?:C|E))?\b", r"^VEGA"),
    ("Ariane", r"\bARIANE(?:[\s-]*\d+)?\b", r"^ARIANE"),
    ("Falcon", r"\bFALCON(?:[\s-]*(?:9|HEAVY))?\b", r"^FALCON"),
    ("Starship", r"\bSTARSHIP\b", r"^(?:STARSHIP|SUPER HEAVY)"),
    ("New Glenn", r"\bNEW[\s-]?GLENN\b", r"^NEW GLENN"),
    ("New Shepard", r"\bNEW[\s-]?SHEPARD\b", r"^NEW SHEPARD"),
    ("Vulcan", r"\bVULCAN\b", r"^VULCAN"),
    ("Atlas V", r"\bATLAS[\s-]*(?:V|5)\b", r"^ATLAS"),
    ("Electron", r"\bELECTRON\b(?=.*\bLAUNCH)|\bROCKET[\s-]*ELECTRON\b", r"^(?:ELECTRON|HASTE)"),
    ("Alpha", r"\bFIREFLY[\s-]*ALPHA\b", r"^(?:FIREFLY )?ALPHA"),
    ("Minotaur", r"\bMINOTAUR\b", r"^MINOTAUR"),
    ("PSLV", r"\bPSLV\b", r"^PSLV"),
    ("SSLV", r"\bSSLV\b", r"^SSLV"),
    ("LVM3", r"\bLVM[\s-]*3\b|\bGSLV[\s-]*MK[\s-]*(?:III|3)\b", r"^(?:LVM|LAUNCH VEHICLE MARK|GSLV MK\.? ?(?:III|3))"),
    ("GSLV", r"\bGSLV\b(?![\s-]*MK[\s-]*(?:III|3))", r"^GSLV(?! MK\.? ?(?:III|3))"),
    ("H3", r"\bH-?3\b(?=\s*(?:\(|F\d|ROCKET|LAUNCH))|\bROCKET\s+H-?3\b", r"^H-?3"),
    ("H-II", r"\bH-?(?:IIA|IIB|2A|2B)\b", r"^H-?(?:II|2)"),
    ("Epsilon", r"\bEPSILON\b", r"^EPSILON"),
    ("Kairos", r"\bKAIROS\b", r"^(?:KAIROS|KII-BASED)"),
    ("Nuri", r"\bNURI\b|\bKSLV\b", r"^(?:NURI|KSLV)"),
    ("Soyuz", r"\bSOYUZ\b", r"^SOYUZ"),
    ("Proton", r"\bPROTON(?:-M)?\b", r"^PROTON"),
    ("Angara", r"\bANGARA\b", r"^ANGARA"),
    ("Spectrum", r"\bISAR\b.{0,40}\bSPECTRUM\b|\bSPECTRUM\s+(?:ROCKET|LAUNCH)\b", r"^SPECTRUM"),
    ("Hanbit", r"\bHANBIT\b", r"^HANBIT"),
    ("Kuaizhou", r"\bKUAIZHOU\b", r"^(?:KZ|KUAIZHOU)"),
    ("Ceres", r"\bCERES[\s-]*\d", r"^CERES"),
    # A maker, for any of its vehicles; read only where the text names no vehicle.
    ("SpaceX", r"\bSPACE[\s-]?X\b", r"^(?:FALCON|STARSHIP|SUPER HEAVY)"),
    ("Rocket Lab", r"\bROCKET[\s-]?LAB\b", r"^(?:ELECTRON|HASTE|NEUTRON)"),
)]
MAKERS = {"SpaceX", "Rocket Lab"}
_LM_TEXT = re.compile(r"\b(?:LONG[\s-]?MARCH|CHANG[\s-]?ZHENG|CZ|LM)[\s-]*(\d{1,2}[A-Z]?)\b")
_LM_NAME = re.compile(r"^(?:LONG ?MARCH|CHANG ?ZHENG|CZ|LM)[\s-]*(\d{1,2}[A-Z]?)")


def vehicles(text: str | None) -> dict[str, str]:
    """{family: the words as the text writes them}; a maker only where no vehicle is named."""
    up = re.sub(r"\s+", " ", (text or "").upper())
    if not up:
        return {}
    out = {}
    for f, rx, _ in _FAMILIES:
        m = rx.search(up)
        if m:
            out[f] = m.group(0)
    for m in _LM_TEXT.finditer(up):
        out.setdefault("LM-" + m.group(1), m.group(0))
    named = {f: w for f, w in out.items() if f not in MAKERS}
    return named or out


# What a notice for a launch, its debris or a reentry says at least one of. "STAGE" alone is left out (works have stages).
ACTIVITY = re.compile(r"SPACE|ROCKET|LAUNCH|SATELLITE|\bORBIT|RE-?\s?ENTRY|SPLASH ?DOWN|DEBRIS|MISSILE|FALLING (?:OBJECTS|PARTS)"
                      r"|\b(?:BOOSTER|FIRST|SECOND|THIRD|UPPER|1ST|2ND|3RD) STAGE")
_AIRSPACE = re.compile(r"\bAIR ?SPACES?\b")   # says nothing of space
# A warning that something may come down uncontrolled, filed over a whole region from the tracking services' forecasts
# (C1096/26 EPWW and A1407/26 LCCC, both pointing to EU SST): no launch's planned debris area.
UNCONTROLLED = re.compile(r"\bEU ?SST\b|\bUNCONTROLLED\b")


def not_downrange(area: dict, text: str | None = None) -> str | None:
    """Why an area far from every pad is not a launch's debris or disposal area, from its words (`text`: its own or its
    twin's, noticename.texts), or None. Only a NOTAM's text is read: an NGA warning says its hazard and an FAA flight
    restriction its class. Many states' notices for their own drop zones say nothing of what they are for (China,
    Russia), so callers ask this only of areas beyond live.PLACE_NM."""
    up = (text if text is not None else area.get("text") or "").upper()
    if not up.strip() or area.get("hazard") or area.get("source") in ("cordon-navwarn", "faa-tfr"):
        return None
    if UNCONTROLLED.search(up):
        return "its notice warns of a reentry nobody controls"
    if ACTIVITY.search(_AIRSPACE.sub(" ", up)) or vehicles(up):
        return None
    return "its notice names no space activity"


# (the place as notices write it, lat, lon of its orbital pads). Only places read in stored notices after "LAUNCH ... FROM".
_PLACES = [(re.compile(r"\b(?:LAUN?CH\w*|LANUCH|ROCKET)\b[^.]{0,80}?(?:\b(?:FROM|FM)|\bSITE\s*:)\s+(?:THE\s+)?(" + p + ")"), la, lo)
           for p, la, lo in (
    (r"BOCA CHICA|STARBASE", 25.997, -97.157),
    (r"SHAR\b|SRIHARIKOTA|SATISH DHAWAN", 13.726, 80.230),
    (r"NARO SPACE CENT(?:ER|RE)", 34.432, 127.535),
    (r"FRENCH GUIANA|CENTRE SPATIAL GUYANAIS|KOUROU", 5.236, -52.769),
)]


def launch_place(text: str | None) -> tuple[str, float, float] | None:
    """(the place as the text writes it, lat, lon) when it says a launch is from one of the _PLACES, else None."""
    up = re.sub(r"\s+", " ", (text or "").upper())
    for rx, la, lo in _PLACES:
        m = rx.search(up)
        if m:
            return m.group(1), la, lo
    return None


def _is(family: str, vehicle: str) -> bool:
    if family.startswith("LM-"):
        m = _LM_NAME.match(vehicle)
        a, b = family[3:], m.group(1) if m else ""
        return bool(m) and (a == b or a.rstrip("ABCDEF") == b or b.rstrip("ABCDEF") == a)   # "CZ-2" may be a 2C
    return next(bool(v.match(vehicle)) for f, _, v in _FAMILIES if f == family)


def other_vehicle(vehicle: str | None, text: str | None) -> str | None:
    """The words naming a vehicle, when the text names one or more and none is this launch's. None where the launch's
    own vehicle is not known, or the text names none."""
    v = re.sub(r"\s+", " ", (vehicle or "").upper()).strip()
    if not v or v.startswith(("UNKNOWN", "NOT KNOWN", "TBD", "?")):
        return None
    named = vehicles(text)
    if not named or any(_is(f, v) for f in named):
        return None
    return next(iter(named.values()))


def _dt(s) -> datetime | None:
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
    except (ValueError, AttributeError):
        return None


def spans(area: dict) -> list[tuple[datetime, datetime]]:
    """An area's windows, from a live area's {start, end} or a stored closure's [start, end]."""
    out = []
    for w in area.get("windows") or ([area["window"]] if area.get("window") else []):
        s, e = (_dt(w.get("start")), _dt(w.get("end"))) if isinstance(w, dict) else (_dt(w[0]), _dt(w[1]))
        if s and e:
            out.append((s, e))
    return out


def same_window(a: list, b: list) -> bool:
    d = timedelta(minutes=TWIN_MIN)
    return any(abs(s - t) <= d and abs(e - f) <= d for s, e in a for t, f in b)


def _one_end(a: list, b: list) -> bool:
    d = timedelta(minutes=TWIN_MIN)
    return any(abs(s - t) <= d or abs(e - f) <= d for s, e in a for t, f in b)


def _curved(ring: list, step_nm: float = 120) -> list:
    """The ring with points added along the great circle of each edge longer than `step_nm`."""
    out = []
    for p, q in zip(ring, ring[1:] + ring[:1]):
        out.append(p[:2])
        d = notam.haversine_nm(p[1], p[0], q[1], q[0])
        n = int(d // step_nm)
        if not n:
            continue
        az = history.bearing(p[1], p[0], q[1], q[0])
        for k in range(1, n + 1):
            la, lo = notam.destination(p[1], p[0], az, k * d / (n + 1))
            out.append([lo, la])
    return out


def share(a: list, b: list) -> float:
    """How much of the smaller of two rings lies inside the other, 0 to 1: the larger of the readings with straight and
    with great-circle edges, since a notice does not say which it means and a strip 1,800 NM long differs by 150 NM."""
    if len(a or []) < 3 or len(b or []) < 3:
        return 0.0
    return max(_share(a, b), _share(_curved(a), _curved(b)))


def _share(a: list, b: list) -> float:
    pa, pb = overlap._plane(a, b)
    x, y = abs(overlap.area(pa)), abs(overlap.area(pb))
    v = overlap.iou(a, b)
    return v * (x + y) / (1 + v) / min(x, y) if min(x, y) > 0 else 0.0


def is_twin(ring: list, spans_: list, other: list, other_spans: list) -> bool:
    """The same window over mostly the same ground, or the same area with a window that opens or closes with it (one
    warning gives a span that another splits: HYDROPAC 3743/26, 10:43 to 13:49Z, reissued as 3753/26, 10:43 to 11:59Z
    and 12:33 to 13:49Z)."""
    if same_window(spans_, other_spans):
        return share(ring, other) >= TWIN_SHARE
    return _one_end(spans_, other_spans) and overlap.iou(ring, other) >= TWIN_SAME


def texts(areas: list[dict], names=None) -> list[tuple[str, str | None]]:
    """[(text, the notice it came from, None for the area's own)] of each area, a twin's text where its own names no
    vehicle and no launch. `names`: text -> whether it names a launch by its mission (live.match passes the listed
    launches' designators)."""
    def says(t: str) -> bool:
        return bool(t) and (bool(vehicles(t)) or bool(names and names(t)))
    out = [(a.get("text") or "", None) for a in areas]
    known = {i for i, (t, _) in enumerate(out) if says(t)}
    if not known or not TWIN_HOPS:
        return out
    sp = [spans(a) if a.get("ring") else [] for a in areas]
    by_hour: dict[int, set] = {}   # the hour a window opens or closes -> its areas: only those can be twins
    for i, w in enumerate(sp):
        for t in {x for pair in w for x in pair}:
            by_hour.setdefault(int(t.timestamp() // 3600), set()).add(i)
    frontier = set(known)
    for _ in range(TWIN_HOPS):
        found = {}
        for i, a in enumerate(areas):
            if i in known or not sp[i]:
                continue
            near = {j for t in {x for w in sp[i] for x in w} for h in (-1, 0, 1)
                    for j in by_hour.get(int(t.timestamp() // 3600) + h, ())}
            for j in sorted(near & frontier):
                if is_twin(a["ring"], sp[i], areas[j]["ring"], sp[j]):
                    found[i] = (out[j][0], out[j][1] or areas[j].get("key") or areas[j].get("id") or areas[j].get("area"))
                    break
        for i, x in found.items():
            out[i] = x
        known |= set(found)
        frontier = set(found)
        if not frontier:
            break
    return out


def misnamed(closures: list[dict], notices: list[dict], launches: list[dict], designators) -> dict[str, str]:
    """{closure id: the words} of the stored closures (catalog.closures_from_matches) whose notice, or its twin, names
    another vehicle or another launch than the one they are stored with. `notices`: areas with texts (nms.areas of the
    closure ledger); `launches`: Launch Library 2's, listed and flown, {id, name, mission, vehicle}; `designators`:
    live.designators. A closure tied by the launch's own mission name (`named`) stands."""
    by_id = {x["id"]: x for x in launches if x.get("id")}
    pats = [(i, designators(x)) for i, x in by_id.items()]
    seen: dict[str, dict[str, str]] = {}

    def owners(t: str) -> dict[str, str]:
        if t not in seen:
            up, seen[t] = t.upper(), {}
            for i, ps in pats:
                m = next((m for m in (p.search(up) for p in ps) if m), None)
                if m:
                    seen[t][i] = m.group(0)
        return seen[t]

    known = {a.get("key") or a.get("id") for a in notices}
    rows = [c for c in closures or [] if not c.get("named")]
    pool = list(notices) + [c for c in rows if c.get("area") not in known]
    said = texts(pool, lambda t: bool(owners(t)))
    by_area: dict[str, tuple] = {}
    for a, t in zip(notices, said):
        by_area.setdefault(a.get("key") or a.get("id"), t)
    loose = {c["id"]: t for c, t in zip(pool[len(notices):], said[len(notices):])}
    out = {}
    for c in rows:
        t = by_area.get(c.get("area")) or loose.get(c["id"])
        u = by_id.get(c.get("ll2"))
        if not t or not t[0] or not u:
            continue
        own = owners(t[0])
        words = next(iter(own.values())) if own and c["ll2"] not in own else \
            None if own else other_vehicle(u.get("vehicle"), t[0])
        if words:
            out[c["id"]] = words
    return out
