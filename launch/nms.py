"""FAA NOTAMs (NMS-API) through Cordon: the `nms` live lane.

Cordon is the suite's one NMS reader (decided 18 Nov 2026): it holds the only keys, makes the one bulk pull a day the
FAA allows and the deltas, and publishes subset files of the active set at
https://cordon.theintelligence.company/data/notams/ (index.json; Cordon's cordon/nms.py). Launch reads its
`launch-areas` subset (restricted, danger and prohibited areas, warnings and "other" notices reaching FL100, not
permanent, open at most 62 days) and applies its own rules here (keep()). The `gnss` subset is published by Cordon itself (data/gnss-notams/).
Launch makes no FAA request and holds no NMS keys. From 16 to 19 Nov 2026 Launch read NMS itself; that client
moved to Cordon.

Nothing is lost (decided 18 Nov 2026: storage keeps everything; live views may filter): the live state drops a closure
a day after it ends, but every closure notice Launch ever kept stays in the ledger (ledger(): data/nms-closures.json,
published at LEDGER_URL), each version once. Cordon keeps every raw NMS feature for good (its release archive).

The FAA's terms allow redistribution but not calling it FAA data; the FAQ asks that NMS not be presented as the
authoritative source for non-US NOTAMs. SOURCE_NOTE says both on the page.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import joey, notam, timing

CORDON_NOTAMS = "https://cordon.theintelligence.company/data/notams/"   # Cordon's index.json and subsets
SUBSET = "launch-areas"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
EMAIL_NOTE = "[email address removed]"
SOURCE_NOTE = ("NOTAMs read through the FAA NOTAM Management Service API (NMS-API). Not FAA data as published "
               "by Launch, and not the authoritative source for NOTAMs issued outside the United States.")

# Launch's rules for keeping a NOTAM (after joey.launch_related, the rules used for Joey0609/notams):
NOT_LAUNCH = re.compile(r"MODEL ROCKET|GENERAL AVIATION|AEROBATIC|LASER|FIREWORK|BALLOON|GUN F|MORTAR|FLARE|"
                        r"PARACHUT|ARTILLERY|SMALL ARMS|\bUAS\b|\bUAV\b|DRONE|DETONAT|DISPLAY|AERODROME CLOSED")
AREA_SUBJECTS = ("R", "W")      # Q-code subject first letter: restricted/danger/prohibited areas, warnings
WORD_SUBJECTS = ("R", "W", "X")  # ... and "other": a notice with launch words but a Q-code of another subject
                                 # (aerodrome lighting, procedures) is not a closure
FIR_SUBJECT = "AF"               # ... and a flight information region notice (QAF..), only when its text bounds an
                                 # area: Vietnam files China's downrange drop zones in the Ho Chi Minh FIR this way
                                 # (A4861/26 VVHM, QAFXX, 11 Dec 2026). Route closures (QAN.., QAR..) bound no area.
MIN_UPPER_FL = 100               # a launch closure reaches at least FL100 (Q-line upper limit)
# notam.LAUNCH_WORDS, with "STAGE" only where it names a rocket's stage (aerodrome works have stages too).
WORDS = re.compile(notam.LAUNCH_WORDS.pattern.replace(
    "|STAGE|", r"|\b(?:ROCKET|BOOSTER|FIRST|SECOND|THIRD|UPPER|1ST|2ND|3RD) STAGES?\b|\bSTAGES? (?:FALL|IMPACT|DEBRIS|DROP|SPLASH)|"))
assert WORDS.pattern != notam.LAUNCH_WORDS.pattern, "STAGE was not narrowed"
UNL_MAX_HOURS = joey.CN_MAX_HOURS
LEDGER_URL = "https://launch.theintelligence.company/data/nms-closures.json"
LEDGER_ABOUT = ("Every NMS closure notice Launch has kept (nms.keep), ended ones included, and every route notice (a "
                "notice closing or changing air routes for a space launch, bounding no area: kept 'route', no rings; "
                "nms.route_notice), and every notice that says a missile was launched (kept 'report', no rings; "
                "nms.launch_report), kept for good: one record "
                "per version (number, FIR, lastUpdated), with when Launch first and last saw it in Cordon's active "
                "set (first_seen, last_seen), and marks, nothing removed: cancelled_by and cancel_issued (a "
                "cancellation of the notice: Cordon's NMS archive, 19 Nov to 10 Dec 2026), replaced_by, and "
                "first_missing (the first read whose active set lacked it before its stated end). Email addresses in the text are replaced by '" + EMAIL_NOTE + "'. The "
                "live areas are in snapshot.json; every raw NMS feature is in Cordon's archive "
                "(its release assets nms-archive-YYYY-MM; Cordon's notams index.json, field archive, links them).")
# Kept, and left off the live view: notices whose text says what they are, and it is not a space launch (decided 22
# Nov 2026, from the live list of that day). They stay in the ledger (storage keeps everything); they are not live
# areas and match no launch. First that applies, each with its reason; then, unless the text has SPACE words, the rest.
OFF_LIVE_ALWAYS = [
    ("amateur rocketry", re.compile(r"ROCKETRY|TRIPOLI|HIGH[- ]POWER ROCKET|AMATEUR ROCKET")),
    ("no longer in force", re.compile(r"NO LONGER IN FORCE|(?:WAS|HAS BEEN|IS) COMPLETED")),
    ("aerodrome notice", re.compile(r"AEROSPACE GROUND EQUIPMENT|QUIET HOURS")),
]
# A ceiling the text states, from the surface, under 10,000 ft (M1205/26 RKRR, "SFC TO 5,000 AGL", 24 Nov 2026):
# nms.keep drops tops under FL100 from the NOTAM's own field, which that notice leaves empty.
LOW_CEILING = re.compile(r"\bSFC\s*(?:TO|-)\s*(\d{1,2},?\d{3}|\d{3})\s*(?:FT)?\s*(?:AGL|AMSL|MSL)\b")
SPACE = re.compile(r"\bSPACE\b|\bSPACE ?(?:DEBRIS|LAUNCH|VEHICLE|CRAFT|OPS|OPERATIONS|FLIGHT|FLT)|SATELLITE|\bORBIT|"
                   r"LAUNCH VEHICLE|ROCKET LAUNCH|AEROSPACE (?:FLIGHT|ACT)|RE-?ENTRY|SPLASH ?DOWN|DEBRIS")
OFF_LIVE = [
    ("missile firing", re.compile(r"MISSILE")),
    ("airdrop or airlift", re.compile(r"AIR ?DROP|AIRLIFT|OFF-?LOAD|\bDZ\b|DROP ZONE")),
    ("military exercise", re.compile(r"\bMIL(?:ITARY)? (?:ACT|ACTIVITY|ACTIVITIES|EXER|EXERCISE|FLYING|TRAINING|OPS)\b|"
                                     r"\bEXER(?:CISE)?\b")),
    # Added 24 Nov 2026 from that day's live list (M1055/26 RJJJ, N4141/26 YBBB).
    ("explosives demolition", re.compile(r"\bEOD\b|DEMOLITION|EXPLOSIVE ORDNANCE")),
    ("navaid flight inspection", re.compile(r"(?:FLT|FLIGHT) (?:INSP|INSPECTION|CHECK)|\bNAVAID\b")),
    # Added 5 Dec 2026 from that day's live list (M1399/26 RJJJ, a landing zone on a taxiway at RJTY).
    ("aerodrome notice", re.compile(r"\bTAXIWAY\b|\bTWY\b|LANDING ZONE")),
    # Added 9 Dec 2026 from the unplaced areas of the back-test's NMS replay (docs/validation/backtest.md, A2):
    # Y0872/26 UHMM and R2075/26 RJJJ (ash clouds), A2752/26 and A2794/26 VHHK (traffic routing round flying
    # activities), M0279/26 HAAA (equipment test), A3037/26 EHAA and M0176/26 HAAA (a light show, a race), A0214/26
    # VDPF (aerial survey).
    ("volcanic activity", re.compile(r"VOLCAN")),
    ("air traffic routing", re.compile(r"\bFLYING ACTIVIT|AIRSPACE CAPACITY MANAGEMENT")),
    ("aerodrome notice", re.compile(r"EQUIPMENT TEST")),
    ("public event", re.compile(r"LIGHT ?SHOW|FIREWORK|\bRACE\b|\bAIR ?SHOW")),
    ("aerial survey", re.compile(r"AERIAL (?:SURVEY|PHOTO)")),
]
# A prohibited area with no launch, rocket or space word (D3693/26 RKRR, 24 Nov 2026): launch closures are
# danger or restricted areas, or closed airspace.
PROHIBITED = re.compile(r"PROHIBITED AREA")


def off_live(text: str | None) -> str | None:
    """Why a kept notice is left off the live view (OFF_LIVE_ALWAYS, then OFF_LIVE without SPACE words), or None."""
    t = (text or "").upper()
    for why, rx in OFF_LIVE_ALWAYS:
        if rx.search(t):
            return why
    m = LOW_CEILING.search(t)
    low = bool(m and int(m.group(1).replace(",", "")) < 10000)
    if SPACE.search(t):
        return "ceiling under 10,000 ft" if low else None
    for why, rx in OFF_LIVE:
        if rx.search(t):
            return why
    if low:
        return "ceiling under 10,000 ft"
    if PROHIBITED.search(t) and not WORDS.search(t):
        return "prohibited area"
    return None


RECUR_NM = 25                   # an area centred this close to a past launch closure area is "recurring"
RECUR_MAX_DAYS = 7

# ---------- missile test areas (history/test_areas.json) ----------

# China closes the air over its Xinjiang test ranges in pieces that the other rules miss: a column closed only below a
# height ("AT 9,800M AND BELOW", A6563/26 ZWUQ) or only above one ("AT 11,300M AND ABOVE", A6594/26 ZWUQ), and danger
# areas open in two periods of 2 h 18 min across 15.6 h (A6549/26 ZXXX). Measured on Cordon's NMS archive, 1-18 Dec
# 2026: of 55 area notices in China's FIRs, 8 such pieces were dropped, all over the Taklamakan Desert and Lop Nur.
TEST_AREAS = "history/test_areas.json"
TEST_MAX_HOURS = 24             # test-area: the whole window, or ...
TEST_MAX_PERIOD_HOURS = 3       # ... every period of a D) schedule, within joey.CN_MAX_DAYS
# A surface-to-unlimited area in any test area, open a few hours a day over several days, is how a firing window is
# filed outside China: "AERIAL ACT INPR" off Odisha (A2461/26 VECF, 23-24 Dec, 0330-0730), Anheung's corridors over the
# Yellow Sea (E5503/26 RKRR), "TEST(FIRING) WILL TAKE PLACE" off Sinop (A5857/26 LTAA). unl-area stops at periods of 2 h
# over 4 days. The ranges that close almost daily do so for 6 h or more at a time (Kapustin Yar 10 h, Chizha 6 to 12 h).
TEST_WINDOW_HOURS = 4           # test-window: every period of the D) schedule, and ...
TEST_WINDOW_DAYS = 7            # ... the whole window
_TEST_CACHE: dict[str, list[dict]] = {}


def test_areas(root: Path | None = None) -> list[dict]:
    """The missile test areas of history/test_areas.json (read once a run)."""
    p = (root or Path(__file__).resolve().parent.parent) / TEST_AREAS
    key = str(p)
    if key not in _TEST_CACHE:
        _TEST_CACHE[key] = json.loads(p.read_text(encoding="utf-8")).get("areas") or [] if p.exists() else []
    return _TEST_CACHE[key]


def _inside(lat: float, lon: float, ring: list) -> bool:
    """Ray casting on [lon, lat] points (no test area crosses the antimeridian)."""
    hit = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > lat) != (y2 > lat) and lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def in_test_area(lat: float, lon: float, a: dict) -> bool:
    """Is a point inside a test area's outline, or within its radius?"""
    if a.get("ring"):
        return _inside(lat, lon, a["ring"])
    return bool(a.get("centre")) and (notam.haversine_nm(lat, lon, a["centre"][1], a["centre"][0])
                                      <= a.get("radius_km", 0) / 1.852)


def test_area(rings: list, areas: list[dict] | None = None) -> dict | None:
    """The first test area holding the centre of one of the rings, as {id, name, state[, host, orbital_site]}, or
    None."""
    areas = test_areas() if areas is None else areas
    for r in rings or []:
        if not r or len(r) < 3:
            continue
        la, lo = notam.centroid(r)
        for a in areas:
            if in_test_area(la, lo, a):
                return {k: a[k] for k in ("id", "name", "state", "host", "orbital_site") if k in a}
    return None


PAIR_MAX_DAYS = 7   # test-pair: each closure open at most this long


def pair_candidate(n: dict, rings: list) -> dict | None:
    """A parsed notice keep() did not keep that may form a test pair: an area or warning (Q-code R.. or W..) from the
    surface to unlimited, open at most PAIR_MAX_DAYS, centred in a test area with pairs_with. -> that test area."""
    code = ((n.get("q") or {}).get("code") or "")
    span = _span_h(n)
    if n.get("type") == "cancel" or code[1:2] not in AREA_SUBJECTS or not rings or not _unl(n) \
            or span is None or span > PAIR_MAX_DAYS * 24 or NOT_LAUNCH.search(n.get("e_text") or ""):
        return None
    t = test_area(rings, [a for a in test_areas() if a.get("pairs_with")])
    return t


def companion_candidate(n: dict, rings: list) -> bool:
    """A notice keep() passed over that may be kept as a companion (companions()): an area (Q-code subject R.. or W..)
    bounded in its text, from the surface to unlimited, open at most RECUR_MAX_DAYS, with no NOT_LAUNCH words."""
    if n.get("type") == "cancel" or n.get("permanent") or not rings or not n.get("start") or not n.get("end"):
        return False
    span = _span_h(n)
    code = (n.get("q") or {}).get("code") or ""
    return (span is not None and span <= RECUR_MAX_DAYS * 24 and code[1:2] in AREA_SUBJECTS and _unl(n)
            and not NOT_LAUNCH.search(n.get("e_text") or ""))


def _sig(n: dict) -> tuple:
    return (n.get("issuing_state"), n.get("start"), n.get("end"), " ".join((n.get("schedule") or "").split()))


def companions(cands: list[tuple[dict, dict]], kept: list[dict]) -> list[tuple[dict, list[str]]]:
    """Companion areas (launch-1.56): each candidate (feature, parsed notice; companion_candidate()) that one state
    issued with the same B), C) and D) as a notice kept by another rule. A state files the areas of one launch as
    separate notices with one schedule, and the far ones lie near nothing in Launch's history: Russia's E1093/26 USTV
    (Western Siberia, 907 NM east of Plesetsk) beside Q4578/26 and Q4579/26 ULLL, 22-27 Dec 2026, daily 2100-0900. On
    Cordon's set of 22 Dec 2026 this kept E1093/26 alone. Four more had the schedule of a kept notice, Kourou's pad
    danger areas for Ariane 6 VA272 and Vega VV31, but name the area (SO-D1) without bounding it, and a Q-line circle
    is not kept by this rule. -> (feature, the kept notices it goes with)."""
    by: dict[tuple, list[str]] = {}
    for k in kept:
        if k.get("start") and k.get("issuing_state"):
            by.setdefault(_sig(k), []).append(f"{k.get('number')} {k.get('fir') or ''}".strip())
    return [(f, sorted(by[_sig(n)])) for f, n in cands if n.get("issuing_state") and _sig(n) in by]


def pair_tests(cands: list[tuple[dict, dict]]) -> list[tuple[dict, dict]]:
    """Test pairs among the candidates, each (feature, notice): two closures in paired test areas (pairs_with) whose
    windows overlap. Measured on Cordon's NMS archive, 19 Nov to 18 Dec 2026: one pair, N1723/26 UWWW (Dombarovsky)
    and Y0951/26 UHMM (Kura), 8 Dec 00Z to 10 Dec 23:59Z. -> (feature, pair) for every closure in a pair, `pair`
    naming the other areas and notices."""
    pairs = {a["id"]: set(a.get("pairs_with") or []) for a in test_areas()}
    out = []
    for f, n in cands:
        mine = n["test_area"]["id"]
        hits = [m for g, m in cands if m is not n and m["test_area"]["id"] in pairs.get(mine, ())
                and m["start"] < n["end"] and n["start"] < m["end"]]
        if hits:
            out.append((f, {"areas": sorted({mine} | {m["test_area"]["id"] for m in hits}),
                            "with": sorted(f"{m['number']} {m.get('fir') or ''}".strip() for m in hits)}))
    return out


def settle_tests(areas: list[dict], matches: list[dict]) -> None:
    """At a test area that is also an orbital launch site (orbital_site), a closure a listed launch fits in time and
    place is that launch's: its test_area gains `listed` (the launch's name) and the page sets the label aside."""
    fit = {m.get("area"): m.get("launch_name") for m in matches or [] if m.get("level") == "time and place"}
    for a in areas or []:
        t = a.get("test_area")
        if t and t.get("orbital_site") and a.get("id") in fit:
            t["listed"] = fit[a["id"]] or "a listed launch"


class Waiting(Exception):
    """No keys in the environment: the lane waits."""


# ---------- Cordon's files ----------

def features(j) -> list[dict]:
    """The GeoJSON features of a response, a classification file or a FeatureCollection."""
    if isinstance(j, list):
        return j
    g = j.get("data", {}).get("geojson") if isinstance(j.get("data"), dict) else None
    if g is None:
        g = j
    return g if isinstance(g, list) else g.get("features") or []


def iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dt(s: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
    except ValueError:
        return None


# ---------- one NOTAM ----------

def icao_text(f: dict) -> str | None:
    core = (f.get("properties") or {}).get("coreNOTAMData") or {}
    for t in core.get("notamTranslation") or []:
        if t.get("type") == "ICAO" and t.get("formattedText"):
            return t["formattedText"]
    return None


def past_areas(root: Path) -> list[tuple[float, float]]:
    """Centres of the closure areas in Launch's history (charted, NotamForChina, Joey0609/notams)."""
    out = []

    def add(ring):
        if ring and len(ring) >= 3:
            out.append(notam.centroid(ring))

    def read(name):
        p = root / "history" / name
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    for e in read("history.json").get("events") or []:
        for a in e.get("areas") or []:
            add(a.get("ring"))
    for la in read("nfc.json").get("launches") or []:
        for n in la.get("notices") or []:
            add(n.get("ring"))
    for n in read("joey.json").get("notices") or []:
        for r in n.get("rings") or []:
            add(r)
    return out


def _span_h(n: dict) -> float | None:
    return joey._hours(n.get("start"), n.get("end"))


HEIGHT = re.compile(r"^\s*(?:FL\s*(\d{2,3})|(\d+(?:\.\d+)?)\s*(FT|M)\b)")


def height_ft(s: str | None) -> float | None:
    """F) or G) text -> feet (UNL is infinite), or None when it does not read."""
    s = (s or "").upper()
    if s.startswith("UNL"):
        return float("inf")
    if s.startswith(("SFC", "GND")):
        return 0.0
    m = HEIGHT.match(s)
    if not m:
        return None
    if m.group(1):
        return int(m.group(1)) * 100.0
    return float(m.group(2)) * (3.2808 if m.group(3) == "M" else 1)


def _surface(n: dict) -> bool:
    lo = height_ft(n.get("lower"))
    return lo == 0.0 if lo is not None else (n.get("q") or {}).get("lower_fl") == 0


def _unl(n: dict) -> bool:
    up = height_ft(n.get("upper"))
    unl = up == float("inf") if up is not None else (n.get("q") or {}).get("upper_fl") == 999
    return unl and _surface(n)


def keep(n: dict, rings: list, past: list[tuple[float, float]], tests: list[dict] | None = None) -> str | None:
    """Why a parsed NOTAM is kept, or None. Not kept: a cancellation, a permanent notice, a window over
    joey.MAX_DAYS, or text in NOT_LAUNCH (model rockets, gun, mortar and flare firing, lasers, fireworks,
    balloons, drones, general aviation, aerobatics). Kept, first that applies:
      (every rule: the G) upper limit, and the Q-line's when there is one, reaching at least MIN_UPPER_FL)
      words             WORDS (notam.LAUNCH_WORDS, "stage" narrowed) in the E) text, and a Q-code, if any, of an
                        area, a warning or "other" (a WM Q-code alone is not enough here: worldwide it is mostly
                        gun and mortar firing), or of a flight information region (FIR_SUBJECT) when the text
                        bounds an area (`rings`);
      cn-area           joey.launch_related's rule for China's SFC-UNL danger areas;
      unl-area          any state: a restricted, danger or prohibited area or a warning (Q-code R.. or W..) from
                        the surface to unlimited, open at most UNL_MAX_HOURS, or at most joey.CN_MAX_DAYS in
                        periods of at most joey.CN_MAX_PERIOD_HOURS (the "-UNL" search, everywhere);
      test-area         the same kind of area, at any heights, centred in a missile test area marked any_heights
                        (test_areas(): history/test_areas.json, `tests` when given), open at most TEST_MAX_HOURS, or at most
                        joey.CN_MAX_DAYS in periods of at most TEST_MAX_PERIOD_HOURS;
      test-window       a restricted, danger or prohibited area or a warning from the surface to unlimited, centred in
                        any missile test area, open at most TEST_WINDOW_DAYS in periods of at most TEST_WINDOW_HOURS;
      recurring-area    the same kind of area from the surface, open at most RECUR_MAX_DAYS, centred within RECUR_NM of a closure
                        area in Launch's history (charted, NotamForChina, Joey0609/notams).
    Two more are given over the whole set by apply(): test-pair (pair_tests()) and companion (companions())."""
    if n.get("type") == "cancel" or n.get("permanent"):
        return None
    span = _span_h(n)
    if span is None or span > joey.MAX_DAYS * 24 or NOT_LAUNCH.search(n.get("e_text") or ""):
        return None
    q = n.get("q") or {}
    code = q.get("code") or ""
    up = height_ft(n.get("upper"))
    if (up is not None and up < MIN_UPPER_FL * 100) or (q and q.get("upper_fl", 999) < MIN_UPPER_FL):
        return None
    if WORDS.search(n.get("e_text") or "") and (not code or code[1:2] in WORD_SUBJECTS
                                                or (code[1:3] == FIR_SUBJECT and rings)):
        return "words"
    if joey.launch_related({**n, "launch_related": False}):
        return "cn-area"
    if code[1:2] not in AREA_SUBJECTS:
        return None
    if _unl(n):
        if span <= UNL_MAX_HOURS:
            return "unl-area"
        per = joey._periods(n.get("schedule"))
        if per and span <= joey.CN_MAX_DAYS * 24 and max(per) <= joey.CN_MAX_PERIOD_HOURS:
            return "unl-area"
    if rings and test_area(rings, [a for a in (test_areas() if tests is None else tests) if a.get("any_heights")]):
        per = joey._periods(n.get("schedule"))
        if span <= TEST_MAX_HOURS or (per and span <= joey.CN_MAX_DAYS * 24 and max(per) <= TEST_MAX_PERIOD_HOURS):
            return "test-area"
    if rings and _unl(n) and span <= TEST_WINDOW_DAYS * 24:
        per = joey._periods(n.get("schedule"))
        if per and max(per) <= TEST_WINDOW_HOURS and test_area(rings, test_areas() if tests is None else tests):
            return "test-window"
    if span <= RECUR_MAX_DAYS * 24 and rings and past and _surface(n):
        for r in rings:
            la, lo = notam.centroid(r)
            if any(abs(la - pa) < 0.5 and notam.haversine_nm(la, lo, pa, po) <= RECUR_NM for pa, po in past):
                return "recurring-area"
    return None


def notice(f: dict, past: list[tuple[float, float]], force: str | None = None) -> dict | None:
    """One NMS feature -> Launch's record of the notice, or None when it is not kept (`force`: the rule that keeps
    it, given by a pass over the whole set such as pair_tests)."""
    raw = icao_text(f)
    if not raw:
        return None
    try:
        n = notam.parse(raw)
    except notam.ParseError:
        return None
    rings = [s["ring"] for s in n["shapes"] if s["kind"] in ("polygon", "circle")
             and not (s.get("derived") or "").startswith("Q-line")]
    basis = "text" if rings else None
    why = force or keep(n, rings, past)
    if not why:
        return None
    if not rings:
        rings = [s["ring"] for s in n["shapes"] if s["kind"] == "circle"]
        basis = "Q-line circle (approximate)" if rings else None
    core = (f.get("properties") or {}).get("coreNOTAMData") or {}
    meta = core.get("notam") or {}
    q = n.get("q") or {}
    return {"id": meta.get("id"), "number": n.get("number") or meta.get("number"), "type": n.get("type"),
            "refers_to": n.get("refers_to"), "classification": meta.get("classification"),
            "fir": q.get("fir"), "locations": n.get("locations") or [], "q_code": q.get("code"),
            "start": n.get("start"), "end": n.get("end"), "schedule": n.get("schedule"),
            "lower": n.get("lower"), "upper": (n.get("upper") or "").split("\n")[0].strip() or None,
            "issuing_state": n.get("issuing_state"), "named_states": n.get("named_states") or [],
            "kept": why, "rings": [[[round(x, 5), round(y, 5)] for x, y in r] for r in rings], "ring_basis": basis,
            "issued": meta.get("issued"), "last_updated": meta.get("lastUpdated"), "text": n.get("e_text") or "",
            "off_live": off_live(n.get("e_text"))} | ({"test_area": ta} if (ta := test_area(rings)) else {})


# ---------- route notices: launch-caused, bounding no area (ideas#1019) ----------

# A notice that closes or changes air routes, procedures or an aerodrome and names a space launch as the cause, with no
# area in its text: "RNAV RTE CLSD WI MANILA FIR: M754 (GUKUM - LULBU) ... DUE SPECIAL OPS (AEROSPACE FLT ACT)"
# (B6557/26 RPHI), "RTE RNAV UZ5 SEGMENTS MEBNU/EGBIR ... CLSD DUE TO ROCKET FRAGMENTS" (N0105/26 SBAO), "ALTN RTE ARE
# ESTABLISHED DUE TO AN AEROSPACE FLIGHT ACTIVITY" (Q2901/26 RJJJ). It says a launch is expected and roughly where its
# debris falls, but it is never an area: no shape is drawn and it matches no launch as an area does. Measured on
# Cordon's NMS archive, 19 Nov to 10 Dec 2026: 18 such notices (Manila, Recife and Atlantico, Fukuoka FIRs), none of
# which keep() kept. "ROCKET FIRING" (FRNG) is not a cause here: it is artillery (VVHN, Nov and Dec 2026).
ROUTE_CAUSE = re.compile(
    r"AEROSPACE (?:FLT|FLIGHT) ACT|ROCKET (?:FRAGMENT|DEBRIS|LAUNCH|STAGE|BOOSTER)|"
    r"SPACE ?(?:LAUNCH|DEBRIS|VEHICLE|CRAFT|FLIGHT|FLT|OPERATIONS|OPS)\b|LAUNCH VEHICLE|RE-?ENTRY|SPLASH ?DOWN|"
    r"UNBURNED DEBRIS|FALLING (?:DEBRIS|OBJECTS|PARTS)|DEBRIS RETURN|\b(?:ROCKET|BOOSTER|FIRST|SECOND|UPPER|1ST|2ND) STAGE")
ROUTE_WORDS = re.compile(r"\bRTE\b|\bROUTES?\b|\bAWY\b|AIRWAY|\bATS\b|\bSID\b|\bSTAR\b|PROCEDURE|\bAD\b|AERODROME|"
                         r"\bAIRPORT\b|HLDG|HOLDING")
ROUTE_SUBJECTS = ("A", "P", "F")   # Q-code subject: ATS routes and airspace organisation, procedures, aerodrome
ROUTE_CLOSED = re.compile(r"\bCLSD\b|CLOSED|NOT AVBL|NOT AVAILABLE|DO NOT USE|UNAVAILABLE|SUSPENDED|\bU/S\b")
ROUTE_CHANGED = re.compile(r"CHANGED|\bALTN\b|ALTERNATE|RE-?ROUT|SHALL BE OPERATED|FLT PLANNED RTE|FLIGHT PLANNED")
# An ATS route designator: an optional U, K or S prefix, a letter, 1-3 digits ("M754", "UZ5", "UL540", "V75", "Q14").
ROUTE_NAME = re.compile(r"(?<![A-Z0-9/])(?:[UKS])?[ABGHJLMNPQRTVWYZ]\d{1,3}(?![0-9/A-Z])")


def route_names(text: str | None) -> list[str]:
    """The ATS route designators a text names, in order, once each."""
    out: list[str] = []
    for m in ROUTE_NAME.finditer((text or "").upper()):
        if m.group(0) not in out:
            out.append(m.group(0))
    return out


def route_notice(n: dict, rings: list) -> str | None:
    """A parsed NOTAM -> its route-notice kind ("route closure", "route change", "route notice") or None: not a
    cancellation or permanent, open at most joey.MAX_DAYS, no area in its text (`rings` empty), no NOT_LAUNCH words, a
    space-launch cause (ROUTE_CAUSE) in its E) text, and routes, procedures or an aerodrome as its subject (a Q-code
    subject in ROUTE_SUBJECTS, or ROUTE_WORDS in the text when it has no Q-code or another). Closure first: a notice
    that closes some routes and gives others is a closure."""
    if n.get("type") == "cancel" or n.get("permanent") or rings:
        return None
    span = _span_h(n)
    t = (n.get("e_text") or "").upper()
    if span is None or span > joey.MAX_DAYS * 24 or NOT_LAUNCH.search(t) or not ROUTE_CAUSE.search(t):
        return None
    code = (n.get("q") or {}).get("code") or ""
    if code[1:2] in AREA_SUBJECTS:
        return None
    if code[1:2] not in ROUTE_SUBJECTS and not ROUTE_WORDS.search(t):
        return None
    if ROUTE_CLOSED.search(t):
        return "route closure"
    if ROUTE_CHANGED.search(t):
        return "route change"
    return "route notice"


def route_record(f: dict) -> dict | None:
    """One NMS feature -> Launch's record of a route notice (no rings; `q_centre` [lon, lat] and `q_radius_nm` from
    the Q-line, the notice's only place), or None."""
    raw = icao_text(f)
    if not raw:
        return None
    try:
        n = notam.parse(raw)
    except notam.ParseError:
        return None
    rings = [s["ring"] for s in n["shapes"] if s["kind"] in ("polygon", "circle")
             and not (s.get("derived") or "").startswith("Q-line")]
    kind = route_notice(n, rings)
    if not kind:
        return None
    return _bare(f, n) | {"kept": "route", "route_kind": kind, "routes": route_names(n.get("e_text"))}


def _bare(f: dict, n: dict) -> dict:
    """The ledger's record of a notice with no area of its own: no rings, the Q-line's circle as its only place."""
    meta = ((f.get("properties") or {}).get("coreNOTAMData") or {}).get("notam") or {}
    q = n.get("q") or {}
    return {"id": meta.get("id"), "number": n.get("number") or meta.get("number"), "type": n.get("type"),
            "refers_to": n.get("refers_to"), "classification": meta.get("classification"), "fir": q.get("fir"),
            "locations": n.get("locations") or [], "q_code": q.get("code"), "start": n.get("start"),
            "end": n.get("end"), "schedule": n.get("schedule"), "lower": n.get("lower"),
            "upper": (n.get("upper") or "").split("\n")[0].strip() or None, "issuing_state": n.get("issuing_state"),
            "named_states": n.get("named_states") or [], "rings": [], "q_centre": q.get("centre"),
            "q_radius_nm": q.get("radius_nm"), "issued": meta.get("issued"), "last_updated": meta.get("lastUpdated"),
            "text": n.get("e_text") or ""}


# A notice filed after a launch, by a neighbour's air traffic authority: "MISSILE LAUNCHED FROM NORTH KOREA" (Incheon),
# "OBJECT POTENTIALLY BALLISTIC MISSILE POSSIBLY LAUNCHED FROM NORTH KOREA" (Fukuoka). launch/reported.py.
REPORT_WORDS = re.compile(r"\bMISSILES?\s+(?:POSSIBLY\s+|HAS\s+BEEN\s+|WAS\s+)?LAUNCHED\s+FROM\s+(?:THE\s+)?"
                          r"(?:NORTH\s+KOREA|DPRK)\b")
REPORT_MAX_H = 48


def launch_report(n: dict) -> str | None:
    """The state a parsed NOTAM says a missile was launched from, or None. Not a cancellation; open at most
    REPORT_MAX_H: a standing warning of an expected launch is not a report of one."""
    span = _span_h(n)
    if n.get("type") == "cancel" or span is None or span > REPORT_MAX_H:
        return None
    return "KP" if REPORT_WORDS.search((n.get("e_text") or "").upper()) else None


def reports_from_set(feats: list[dict]) -> list[dict]:
    """The launch reports in Cordon's launch-areas subset, once per number and FIR: kept "report", `reported_state`."""
    out: dict[str, dict] = {}
    for f in feats:
        raw = icao_text(f)
        try:
            n = notam.parse(raw) if raw else None
        except notam.ParseError:
            n = None
        state = launch_report(n) if n else None
        if state:
            r = _bare(f, n) | {"kept": "report", "reported_state": state}
            out[_route_key(r)] = r
    return sorted(out.values(), key=lambda r: (r.get("issued") or "", r.get("number") or ""))


def _route_key(r: dict) -> str:
    """Number and FIR, a US centre's three-letter FIR read with its K ("ZJX" and "KZJX" are one notice's twins)."""
    fir = r.get("fir") or ((r.get("locations") or [""])[0])
    return f"{r.get('number')}|{'K' + fir if len(fir) == 3 and fir.startswith('Z') else fir}"


def routes_from_set(feats: list[dict], now: datetime) -> list[dict]:
    """Route notices in Cordon's launch-areas subset (its rule passes them by their launch words), ended over a day
    ago left out, once per number and FIR (the latest version; a US centre's twins once)."""
    out: dict[str, dict] = {}
    cut = now - timedelta(days=1)
    for f in feats:
        r = route_record(f)
        if r and (_dt(r.get("end")) or now) >= cut:
            k = _route_key(r)
            if k not in out or (r.get("last_updated") or "") >= (out[k].get("last_updated") or ""):
                out[k] = r
    return sorted(out.values(), key=lambda r: (r.get("start") or "", r.get("number") or ""))


def route_ties(routes: list[dict], records: list[dict], now: datetime) -> list[dict]:
    """Each route notice with the scheduled launch it may be for (`for`: id, name, net, evidence), by the window and
    place rule of filinglag.tie (its window holds the launch time within 2 h, the pad within 5,000 NM of the Q-line
    centre, nearest), over the schedule's records, a closure with no listing included. None when no record fits.
    Evidence beside a launch, never a match: the notice bounds no area."""
    from . import filinglag   # here: filinglag reads this module's off_live
    launches = [{**r, "key": r.get("id")} for r in records
                if r.get("net") and r.get("lat") is not None and r.get("lon") is not None]
    launching = {filinglag._country(r) for r in launches if filinglag._country(r)}
    out = []
    for n in routes:
        hit = filinglag.tie(n, launches, launching)
        out.append({**n, "for": {"id": hit.get("id"), "name": hit.get("name"), "net": hit.get("net"),
                                 "net_precision": hit.get("net_precision"), "evidence": hit.get("evidence") or []}
                    if hit else None})
    return out


# ---------- dropped: launch-worded notices keep() and route_notice() leave out (ideas#1011) ----------

DROPPED_FILE = "nms-dropped.json"   # data/, written each run, never published: the private archive's state lane keeps it


def drop_reason(n: dict, rings: list) -> str:
    """Why a parsed notice that neither keep() nor route_notice() takes was left out, in keep()'s order."""
    if n.get("type") == "cancel":
        return "cancellation"
    if n.get("permanent"):
        return "permanent"
    span = _span_h(n)
    if span is None:
        return "no end time"
    if span > joey.MAX_DAYS * 24:
        return f"window over {joey.MAX_DAYS} days"
    m = NOT_LAUNCH.search(n.get("e_text") or "")
    if m:
        return f"not-launch words ({m.group(0).strip()})"
    q = n.get("q") or {}
    up = height_ft(n.get("upper"))
    if (up is not None and up < MIN_UPPER_FL * 100) or (q and q.get("upper_fl", 999) < MIN_UPPER_FL):
        return f"top under FL{MIN_UPPER_FL}"
    if not WORDS.search(n.get("e_text") or ""):
        return "only Cordon's wider words (stage, missile)"
    code = q.get("code") or ""
    if code[1:3] == FIR_SUBJECT:
        return "FIR notice, no area in its text"
    return f"Q-code subject {code[1:3] or 'none'}" + (" (area in its text)" if rings else " (no area)")


def dropped(feats: list[dict], now: datetime) -> dict:
    """The notices of Cordon's launch-areas subset (launch-worded by Cordon's rule) that this lane does not keep, as
    an area or a route notice, each with drop_reason() and its text: a private list for review, written to
    data/DROPPED_FILE and never to the site or the snapshot. Ended over a day ago left out; once per number and
    FIR (the latest version)."""
    out: dict[str, dict] = {}
    cut = now - timedelta(days=1)
    for f in feats:
        raw = icao_text(f)
        if not raw:
            continue
        try:
            n = notam.parse(raw)
        except notam.ParseError:
            continue
        rings = [s["ring"] for s in n["shapes"] if s["kind"] in ("polygon", "circle")
                 and not (s.get("derived") or "").startswith("Q-line")]
        if keep(n, rings, []) or route_notice(n, rings) or launch_report(n) or (_dt(n.get("end")) or now) < cut:
            continue
        meta = ((f.get("properties") or {}).get("coreNOTAMData") or {}).get("notam") or {}
        q = n.get("q") or {}
        rec = {"number": n.get("number") or meta.get("number"), "fir": q.get("fir"), "type": n.get("type"),
               "refers_to": n.get("refers_to"), "q_code": q.get("code"), "start": n.get("start"), "end": n.get("end"),
               "lower": n.get("lower"), "upper": (n.get("upper") or "").split("\n")[0].strip() or None,
               "issuing_state": n.get("issuing_state"), "issued": meta.get("issued"),
               "last_updated": meta.get("lastUpdated"), "area_in_text": bool(rings), "reason": drop_reason(n, rings),
               "text": n.get("e_text") or ""}
        k = f"{rec['number']}|{rec['fir'] or ''}"
        if k not in out or (rec["last_updated"] or "") >= (out[k]["last_updated"] or ""):
            out[k] = rec
    notices = sorted(out.values(), key=lambda r: (r["reason"], r.get("start") or "", r.get("number") or ""))
    by: dict[str, int] = {}
    for r in notices:
        by[r["reason"]] = by.get(r["reason"], 0) + 1
    return {"program": "launch", "dataset": "nms-dropped", "private": True, "generated_at": iso(now),
            "about": "Launch-worded NMS notices (Cordon's launch-areas subset) that nms.keep and nms.route_notice "
                     "leave out, with the reason. Not published.",
            "source_note": SOURCE_NOTE, "n": len(notices), "by_reason": dict(sorted(by.items(), key=lambda x: -x[1])),
            "notices": notices}


# ---------- the store ----------

def _key(n: dict) -> str:
    return f"{n.get('number')}|{n.get('fir') or ''}"


def apply(store: dict, feats: list[dict], past, now: datetime, replace_all: bool = False) -> dict:
    """Bulk (replace_all) or delta features -> the kept notices, keyed by number and FIR. A replacing or
    cancelling NOTAM removes the one it refers to; a notice ended over a day ago is dropped."""
    out = {} if replace_all else dict(store)
    counts = {"features": len(feats), "kept_new": 0, "removed": 0}
    cands: list[tuple[dict, dict]] = []   # pair_candidate()s, paired after the loop
    comps: list[tuple[dict, dict]] = []   # companion_candidate()s, matched to the kept notices after the loop
    for f in feats:
        raw = icao_text(f)
        try:
            n = notam.parse(raw) if raw else None
        except notam.ParseError:
            n = None
        if n and n.get("refers_to"):
            ref = f"{n['refers_to']}|{(n.get('q') or {}).get('fir') or ''}"
            if out.pop(ref, None) is not None:
                counts["removed"] += 1
        k = notice(f, past)
        if k:
            out[_key(k)] = k
            counts["kept_new"] += 1
        elif n:
            rings = [s["ring"] for s in n["shapes"] if s["kind"] in ("polygon", "circle")
                     and not (s.get("derived") or "").startswith("Q-line")]
            t = pair_candidate(n, rings)
            if t and n.get("start") and n.get("end"):
                cands.append((f, {**n, "fir": (n.get("q") or {}).get("fir"), "test_area": t}))
            elif companion_candidate(n, rings):
                comps.append((f, n))
    for f, pair in pair_tests(cands):
        k = notice(f, past, force="test-pair")
        if k:
            out[_key(k)] = k | {"pair": pair}
            counts["kept_new"] += 1
    for f, with_ in companions(comps, list(out.values())):
        k = notice(f, past, force="companion")
        if k and _key(k) not in out:
            out[_key(k)] = k | {"companion": with_}
            counts["kept_new"] += 1
    cut = now - timedelta(days=1)
    for key in [k for k, v in out.items() if (_dt(v.get("end")) or now) < cut]:
        del out[key]
        counts["removed"] += 1
    counts["kept"] = len(out)
    return {"notices": out, "counts": counts}


def from_set(feats: list[dict], index: dict, past, now: datetime) -> dict:
    """Cordon's launch-areas subset (the active set at its last pull) -> the lane's state for the snapshot."""
    res = apply({}, feats, past, now, replace_all=True)
    notices = sorted(res["notices"].values(), key=lambda n: (n.get("start") or "", n.get("number") or ""))
    kinds: dict[str, int] = {}
    off: dict[str, int] = {}
    for n in notices:
        kinds[n["kept"]] = kinds.get(n["kept"], 0) + 1
        if n.get("off_live"):
            off[n["off_live"]] = off.get(n["off_live"], 0) + 1
    routes = routes_from_set(feats, now)
    cancels = cancels_from_set(feats)
    reports = reports_from_set(feats)
    return {"env": index.get("env"), "mode": "cordon", "via": CORDON_NOTAMS, "bulk_at": index.get("bulk_at"),
            "pulled_to": index.get("pulled_to"), "cordon_status": index.get("lane_status"), "requests": 0,
            "counts": {**res["counts"], "kept_by_rule": kinds, "off_live": off, "routes": len(routes), "reports": len(reports),
                       "cancels": len(cancels)},
            "source_note": SOURCE_NOTE, "notices": notices, "routes": routes, "cancels": cancels,
            "reports": reports}


def cancels_from_set(feats: list[dict]) -> list[dict]:
    """The cancellations (NOTAMC) in Cordon's launch-areas subset, as CANCELS_FILE's rows (number, refers_to, fir,
    issued) with `basis` CANCELS_LIVE. Cordon holds a cancellation there for 7 days once it removes a notice the
    subset passed (from 17 Dec 2026). The notice it cancels is read from its text, else from Cordon's `cancels`
    mark; the FIR is NMS's affectedFir. A row without number, notice or FIR is left out; once per number and FIR."""
    out: dict[str, dict] = {}
    for f in feats:
        meta = ((f.get("properties") or {}).get("coreNOTAMData") or {}).get("notam") or {}
        if meta.get("type") != "C":
            continue
        ref = None
        raw = icao_text(f)
        try:
            ref = notam.parse(raw).get("refers_to") if raw else None
        except notam.ParseError:
            pass
        ref = ref or (str((f.get("properties") or {}).get("cancels") or "").split("|")[0] or None)
        row = {"number": meta.get("number"), "refers_to": ref, "fir": meta.get("affectedFir"),
               "issued": _z(meta.get("issued")) or None, "basis": CANCELS_LIVE}
        if row["number"] and row["refers_to"] and row["fir"]:
            out[_nf(row["number"], row["fir"])] = row
    return sorted(out.values(), key=lambda r: (r["issued"] or "", r["number"]))


def areas(state: dict, tfr_ids: set[str] | None = None, sites: dict | None = None) -> list[dict]:
    """Kept notices as areas for live.match. An FDC notice the tfr lane already holds is left to it. One whose text
    says it is not a launch carries `off_live` (its reason): live.match skips it and the page hides it until the
    viewer turns such notices on. Windows come from the D) schedule where it reads (notam.schedule_windows), else
    B) to C); what of the times was not read in full is `read_faults` (notam.schedule_faults). With history/timing.json's sites, an area near a pad carries `expect`
    (timing.expect). `text` is for live.match and is not written to the snapshot's areas."""
    out = []
    for n in state.get("notices") or []:
        num = (n.get("number") or "")
        off = off_live(n.get("text"))   # read again: a lane carried from an earlier run has no off_live field
        if tfr_ids and n.get("classification") == "FDC" and any(num.endswith(t) for t in tfr_ids):
            continue
        if not (n.get("start") and n.get("end")):
            continue
        # The D) schedule as dated windows (a notice of several days with short daily windows), else B) to C).
        read = notam.schedule_windows(n.get("schedule"), n["start"], n["end"])
        wins = read or [(n["start"], n["end"])]
        faults = notam.schedule_faults(n.get("schedule"), n["start"], n["end"], read)
        for i, ring in enumerate(n.get("rings") or []):
            out.append({"source": "faa-nms", "id": f"{num} {n.get('fir') or ''}".strip()
                        + (f" area {i + 1}" if len(n["rings"]) > 1 else ""),
                        "label": (n.get("text") or "").split("\n")[0][:120], "ring": ring, "kept": n["kept"],
                        "windows": [{"start": a, "end": b} for a, b in wins], "ring_basis": n.get("ring_basis"),
                        "span": {"start": n["start"], "end": n["end"]}, "issued": n.get("issued"),
                        "expect": timing.expect(ring, wins[0][0], wins[0][1], sites or {}), "text": n.get("text") or ""}
                       | ({"off_live": off} if off else {})
                       | ({"read_faults": faults} if faults else {})
                       | ({"state": n["issuing_state"]} if n.get("issuing_state") else {})
                       | ({"test_area": n["test_area"]} if n.get("test_area") else {})
                       | ({"pair": n["pair"]} if n.get("pair") else {}))
    return out


def stored_areas(led: dict | None) -> list[dict]:
    """The closure ledger's notices as areas with their texts, the latest version of each, cancellations left out."""
    latest: dict[tuple, dict] = {}
    for n in (led or {}).get("notices") or []:
        k = (n.get("number"), n.get("fir"))
        if n.get("type") != "cancel" and (k not in latest or (n.get("last_updated") or "") > (latest[k].get("last_updated") or "")):
            latest[k] = n
    return [{**x, "key": x["id"]} for x in areas({"notices": list(latest.values())})]


# ---------- the ledger: every closure notice ever kept ----------

def ledger_key(n: dict) -> str:
    """Number, FIR and lastUpdated: one record per version ("2026-11-19T17:59:00.000Z" and "...00Z" are one time)."""
    lu = (n.get("last_updated") or "").replace(".000Z", "Z")
    return f"{n.get('number')}|{n.get('fir') or ''}|{lu}"


def ledger(docs: list, fresh: list[dict], at: str) -> dict:
    """The union of earlier ledgers (the cache's, the published copy, the release copy) and this run's kept notices.
    Where two copies hold one notice version, the newer copy's fields win: the ledgers are taken oldest first by
    `generated_at` (a copy without one counts as oldest; equal times keep the order given), then this run's. So an older copy (an archived or
    cached one older than the release) never reverts what a later run derived; `first_seen` and `last_seen` are the
    earliest and latest of all copies."""
    out: dict[str, dict] = {}
    docs = sorted((d for d in docs if d), key=lambda d: str(d.get("generated_at") or ""))

    def add(e: dict) -> None:
        k = e.get("ledger_key") or ledger_key(e)
        old = out.get(k)
        if old:
            e = {**old, **e, "first_seen": min(old.get("first_seen") or at, e.get("first_seen") or at),
                 "last_seen": max(old.get("last_seen") or "", e.get("last_seen") or "")}
        out[k] = {**e, "ledger_key": k}

    for d in docs:
        for e in (d or {}).get("notices") or []:
            if isinstance(e, dict) and e.get("number"):
                add(e)
    for n in fresh:
        add({**n, "text": EMAIL.sub(EMAIL_NOTE, n.get("text") or ""), "first_seen": at, "last_seen": at})
    notices = sorted(out.values(), key=lambda e: (e.get("start") or "", e.get("number") or "", e["ledger_key"]))
    return {"program": "launch", "dataset": "nms-closures", "source": "FAA NMS-API via Cordon",
            "source_note": SOURCE_NOTE, "about": LEDGER_ABOUT, "generated_at": at, "n": len(notices),
            "notices": notices}


# ---------- cancelled, replaced and early-gone notices: the ledger's marks and the change log's events (ideas#1023) ----

CANCELS_FILE = "history/nms_cancels.json"   # cancellations from Cordon's NMS archive, 19 Nov to 10 Dec 2026
CANCELS_ARCHIVE = "Cordon's NMS archive"     # basis of CANCELS_FILE's rows (read after the fact)
CANCELS_LIVE = "Cordon's launch-areas subset"   # basis of the live lane's rows (cancels_from_set)
EVENTS_FILE = "nms-notices.json"            # data/changelog-events/: notice-cancelled and notice-expired events
LEFT_MAX_SHARE = 0.5   # a read that would mark more than this share of the notices in force as gone marks none


def _nf(number, fir) -> str:
    """Number and FIR as one key, a US centre's three-letter FIR read with its K (as _route_key)."""
    fir = fir or ""
    return f"{number}|{'K' + fir if len(fir) == 3 and fir.startswith('Z') else fir}"


def _z(s: str | None) -> str:
    return (s or "").replace(".000Z", "Z")


def mark_left(led: dict, fresh: list[dict] | None, at: str, ref: str | None = None,
              cancels: list[dict] | None = None) -> dict:
    """Marks on the ledger's records (every version of a number and FIR alike); nothing is removed.
      cancelled_by, cancel_issued   a cancellation (NOTAMC) that names the notice and its FIR (both present), issued
                                    at or after the notice: from `cancels` (CANCELS_FILE's rows, and the live
                                    lane's from Cordon's launch-areas subset); the earliest wins. `cancel_basis`:
                                    the row's `basis` (CANCELS_ARCHIVE when it has none).
      replaced_by                   a later ledger record of the same FIR replaces it (its `refers_to`).
      first_missing                 the first read (`at`) whose active set lacked the notice while its stated end was
                                    still to come (later than `ref`, the time the set was taken, Cordon's
                                    `pulled_to`); `last_seen` is the last read that had it. Only for a read that
                                    succeeded (`fresh` given, not empty), and none at all when the read would mark
                                    more than LEFT_MAX_SHARE of the notices in force: a short read is not a
                                    cancellation. Cleared if the notice is seen again.
    Returns counts."""
    recs = led.get("notices") or []
    groups: dict[str, list[dict]] = {}
    for r in recs:
        if r.get("number"):
            groups.setdefault(_nf(r["number"], r.get("fir")), []).append(r)
    counts = {"cancelled": 0, "replaced": 0, "first_missing": 0}
    issued = {k: min((_z(r.get("issued")) for r in g if r.get("issued")), default="") for k, g in groups.items()}
    for c in cancels or []:
        k = _nf(c.get("refers_to"), c.get("fir"))
        if not (c.get("fir") and c.get("refers_to")) or k not in groups or _z(c.get("issued")) < issued[k]:
            continue
        for r in groups[k]:
            if not r.get("cancel_issued") or _z(c.get("issued")) < r["cancel_issued"]:
                r.update({"cancelled_by": c.get("number"), "cancel_issued": _z(c.get("issued")),
                          "cancel_basis": c.get("basis") or CANCELS_ARCHIVE})
    for r in recs:
        k = _nf(r.get("refers_to"), r.get("fir"))
        if r.get("refers_to") and r.get("fir") and k in groups and k != _nf(r.get("number"), r.get("fir")):
            for o in groups[k]:
                o["replaced_by"] = r["number"]
    if fresh:
        seen = {_nf(n.get("number"), n.get("fir")) for n in fresh if n.get("number")}
        ref = _z(ref) or at
        gone, in_force = [], 0
        for k, g in groups.items():
            if k in seen:
                for r in g:
                    r.pop("first_missing", None)
                continue
            end = max((_z(r.get("end")) for r in g), default="")
            last = max((_z(r.get("last_seen")) for r in g), default="")
            if end > ref and last and last < at:
                in_force += 1
                if not any(r.get("first_missing") for r in g):
                    gone.append(g)
        in_force += len({k for k in seen if k in groups})
        if gone and len(gone) > LEFT_MAX_SHARE * in_force:
            counts["first_missing_skipped"] = len(gone)
        else:
            for g in gone:
                for r in g:
                    r["first_missing"] = at
    for g in groups.values():
        counts["cancelled"] += any(r.get("cancelled_by") for r in g)
        counts["replaced"] += any(r.get("replaced_by") for r in g)
        counts["first_missing"] += any(r.get("first_missing") for r in g)
    return counts


def left_events(led: dict | None, launch_ledger: dict | None) -> dict:
    """The change log's handed-in events (launch/changelog.py: notice-cancelled, notice-expired) for the notices
    the launch ledger ties to a launch (its closures, by notice number and FIR). A cancelled notice is
    notice-cancelled (at its cancellation's issue time); one gone before its end, neither cancelled nor replaced, is
    notice-expired (at the first read that lacked it). A replaced notice gives neither: the replacing notice's own
    event says what it replaces."""
    ties: dict[str, set] = {}
    for c in (launch_ledger or {}).get("closures") or []:
        if c.get("source") == "faa-nms" and c.get("ll2") and c.get("area"):
            num = c["area"].split(" area ")[0].strip()
            ties.setdefault(num, set()).add(c["ll2"])
    latest: dict[str, dict] = {}
    for r in (led or {}).get("notices") or []:
        k = f"{r.get('number')} {r.get('fir') or ''}".strip()
        if k not in latest or _z(r.get("last_updated")) >= _z(latest[k].get("last_updated")):
            latest[k] = r
    events = []
    for k, r in sorted(latest.items()):
        if k not in ties:
            continue
        base = {"number": k, "source": "faa-nms", "fir": r.get("fir")}
        if r.get("cancelled_by"):
            basis = r.get("cancel_basis") or CANCELS_ARCHIVE
            ev = {**base, "kind": "notice-cancelled", "at": r["cancel_issued"], "at_basis": "issued",
                  "by": f"{r['cancelled_by']} {r.get('fir') or ''}".strip(), "basis": basis} \
                | ({"retro": True} if basis == CANCELS_ARCHIVE else {})
        elif r.get("first_missing") and not r.get("replaced_by"):
            ev = {**base, "kind": "notice-expired", "at": r["first_missing"], "at_basis": "first missing",
                  "end": _z(r.get("end")), "last_seen": _z(r.get("last_seen"))}
        else:
            continue
        events += [{**ev, "ll2": i} for i in sorted(ties[k])]
    return {"source": "nms", "events": events}
