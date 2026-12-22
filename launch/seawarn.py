"""Sea and coastal warnings that name rocket launching, missile firing or falling rocket parts, read from two places:

  * the weekly Notices to Mariners of the Russian Defence Ministry's Department of Navigation and Oceanography, in
    Russian and English (NAVAREA, NAVIP and PRIP warnings; Internet Archive copies of structure.mil.ru's PDFs, as text);
  * warnings that members of two forums quoted in their posts (NGA's HYDROARC, HYDROPAC and HYDROLANT, NAVAREA
    warnings, PRIP, NAVTEX coastal warnings; Internet Archive copies, the pages nsfnotams.py reads).

One record a warning: series and number, what it names (`hazard`, HAZARDS), windows (UTC), areas, text, where it was read.
A warning's days and times are read only in the forms windows() lists; when the text's cancel time does not fit the
windows read (CANCEL_FIT_H), the windows are dropped (`window_basis` says so) and it joins nothing.
targets() gives a warning its GCAT launch by window and place (the limits above it), sets() the rest records of their own.
Times: both languages give the same clock for the same warning (NAVAREA XX 158/24), so the Russian ones are UTC too; the
"MSK" line under some is when it was filed. Text only: no guess at a launch."""
from __future__ import annotations

import bisect
import re
from datetime import date, datetime, timedelta, timezone

from launch import forums, notam, nsfnotams, public

SCHEMA = "sea_warnings/1"
TEXT_MAX = 3000
BLOCK_MAX = 3500          # characters looked at after a warning's header
CANCEL_FIT_H = 30         # the cancel time lies from 1 h before to this many hours after the last window's end
MAX_DAYS = 100            # a window list longer than this is a standing notice: its windows are not listed
SOURCE_NOTE = ("Warnings read by a script: from the weekly Notices to Mariners of the Russian Defence Ministry's Department "
               "of Navigation and Oceanography (archived copies; CC BY 4.0), and from copies that forum members quoted in "
               "their posts (archived pages). Samples, not a complete record.")
LAUNCH, PARTS, FIRING, MIXED = ("rocket launching", "falling rocket parts or space debris", "missile firing",
                                "missile and gunnery firing")
HAZARDS = (LAUNCH, PARTS, FIRING, MIXED)

_EN = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
_RU = {"ЯНВ": 1, "ФЕВ": 2, "МАР": 3, "АПР": 4, "МАЙ": 5, "МАЯ": 5, "ИЮН": 6, "ИЮЛ": 7, "АВГ": 8, "СЕН": 9, "ОКТ": 10,
       "НОЯ": 11, "ДЕК": 12}
MONTH = {**{m: i for i, m in enumerate(_EN, 1)}, **_RU}
ROMAN = ("", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI",
         "XVII", "XVIII", "XIX", "XX", "XXI")
STATIONS = {"МУРМАНСК": "MURMANSK", "АРХАНГЕЛЬСК": "ARKHANGELSK", "ПЕТРОПАВЛОВСК": "PETROPAVLOVSK",
            "ВЛАДИВОСТОК": "VLADIVOSTOK", "НОВОРОССИЙСК": "NOVOROSSIYSK", "АСТРАХАНЬ": "ASTRAKHAN",
            "КАЛИНИНГРАД": "KALININGRAD", "ЗАПАД": "WEST", "ВОСТОК": "EAST", "САНКТ-ПЕТЕРБУРГ": "ST PETERSBURG",
            "МАГАДАН": "MAGADAN", "САХАЛИН": "SAKHALIN"}
RU_AREAS = {"XIII", "XX", "XXI"}     # the NAVAREAs Russia coordinates
# The sea a warning's first lines name, in English (a warning that names none of these has no `region`).
REGIONS = (("НОВАЯ ЗЕМЛЯ", "Barents Sea, off Novaya Zemlya"), ("БАРЕНЦЕВО И БЕЛОЕ", "Barents and White Seas"),
           ("BARENTS SEA AND WHITE", "Barents and White Seas"), ("CHYOSHSKAYA", "Barents Sea, Chyosha Bay"),
           ("ПРОЛИВ ПОМОРСКИЙ", "Pechora Sea, Pomorsky Strait"), ("ЧЕШСКАЯ", "Barents Sea, Chyosha Bay"),
           ("РЫБАЧИЙ", "Barents Sea, off Rybachy"), ("RYBACHIY", "Barents Sea, off Rybachy"),
           ("ВАРАНГЕР", "Varangerfjord"), ("БАРЕНЦЕВО", "Barents Sea"), ("BARENTS SEA", "Barents Sea"),
           ("БЕЛОГО МОРЯ", "White Sea"), ("БЕЛОЕ МОРЕ", "White Sea"), ("WHITE SEA", "White Sea"), ("ПЕЧОРСК", "Pechora Sea"),
           ("КАРСКОЕ", "Kara Sea"), ("KARA SEA", "Kara Sea"), ("ЛАПТЕВЫХ", "Laptev Sea"), ("LAPTEV", "Laptev Sea"),
           ("ВОСТОЧНО-СИБИРСК", "East Siberian Sea"), ("EAST SIBERIAN", "East Siberian Sea"), ("ЧУКОТСК", "Chukchi Sea"),
           ("БЕРИНГОВ", "Bering Sea"), ("BERING", "Bering Sea"), ("ОХОТСК", "Sea of Okhotsk"), ("OKHOTSK", "Sea of Okhotsk"),
           ("КАМЧАТК", "off Kamchatka"), ("KAMCHATKA", "off Kamchatka"), ("КУРИЛ", "Kuril Islands"), ("KURIL", "Kuril Islands"),
           ("ЗАЛИВ ПЕТРА", "Sea of Japan, Peter the Great Gulf"), ("ЯПОНСКОЕ", "Sea of Japan"), ("SEA OF JAPAN", "Sea of Japan"),
           ("БАЛТИЙСК", "Baltic Sea"), ("ЧЕРНОЕ МОРЕ", "Black Sea"), ("КАСПИЙСК", "Caspian Sea"), ("КРЫМ", "Black Sea, off Crimea"),
           ("ВОСТОЧНО-КИТАЙСК", "East China Sea"), ("ЮЖНО-КИТАЙСК", "South China Sea"), ("SOUTH CHINA SEA", "South China Sea"),
           ("ЖЕЛТОЕ МОРЕ", "Yellow Sea"), ("ФИЛИППИНСК", "Philippine Sea"), ("PHILIPPINE SEA", "Philippine Sea"),
           ("БЕНГАЛЬСК", "Bay of Bengal"), ("BAY OF BENGAL", "Bay of Bengal"), ("АРАВИЙСК", "Arabian Sea"),
           ("ARABIAN SEA", "Arabian Sea"), ("ИНДИЙСК", "Indian Ocean"), ("INDIAN OCEAN", "Indian Ocean"), ("ИНДИЯ", "India"),
           ("ГАВАЙ", "Hawaii"), ("НОРВЕЖСК", "Norwegian Sea"), ("NORWEGIAN SEA", "Norwegian Sea"),
           ("ГРЕНЛАНДСК", "Greenland Sea"), ("СЕВЕРНОГО МОРЯ", "North Sea"), ("СЕВЕРНОЕ МОРЕ", "North Sea"),
           ("БИСКАЙСК", "Bay of Biscay"), ("ЭГЕЙСК", "Aegean Sea"), ("ГРЕЦИЯ", "Greece"), ("СРЕДИЗЕМН", "Mediterranean Sea"),
           ("ТИХОГО ОКЕАНА", "Pacific Ocean"), ("PACIFIC", "Pacific Ocean"), ("АТЛАНТИЧЕСК", "Atlantic Ocean"),
           ("ATLANTIC", "Atlantic Ocean"), ("ЛЕДОВИТ", "Arctic Ocean"), ("ARCTIC", "Arctic Ocean"))

# ---------- headers ----------
_NO = r"(\d{1,4}) ?/ ?(?:20)?(\d\d)\b"
H_RU = re.compile(r"\b(НАВАРЕА|НАВИП) (\d{3}) " + _NO)
H_PRIP = re.compile(r"\bПРИП (" + "|".join(STATIONS) + r") (\d{1,4})(?:/(\d\d))?\b")
H_NAV = re.compile(r"\bNAVAREA ([IVX]{1,5}) (?:WARNING )?(?:NR\.? ?)?" + _NO)
H_HYDRO = re.compile(r"\b(HYDROARC|HYDROPAC|HYDROLANT) " + _NO)
H_COAST = re.compile(r"\bCOASTAL WARNING ([A-Z][A-Z-]{3,}) (\d{1,4})(?:/(\d\d))?\b")
CITED = re.compile(r"(?:AUTHORITY:?|CANCEL|ОТМ|ИДЕНТИЧ\w*|ОТМЕН\w*|\bAND|\bИ|,) *$", re.I)   # mentioned, not a header

# ---------- what a warning names ----------
Z_PARTS = re.compile(r"ПАДЕНИ\w+ (?:ЭЛЕМЕНТ|СТУПЕН|ФРАГМЕНТ|ЧАСТЕЙ|КОСМИЧ|ОБЛОМК|РАКЕТ)|КОСМИЧ\w+ МУСОР|SPACE DEBRIS|"
                     r"RE-?ENTRY|FALLING (?:ROCKET|DEBRIS|STAGE)|ROCKET (?:DEBRIS|PARTS|STAGE|ELEMENTS)")
Z_LAUNCH = re.compile(r"ПУСК\w* (?:\w+ )?РАКЕТ|РАКЕТНЫЕ ПУСКИ|ROCKETS? LAUNCH|LAUNCH\w* (?:OF )?(?:SPACE |CARRIER )?ROCKET|"
                      r"MISSILE LAUNCH|SPACE (?:VEHICLE|CRAFT)|SPACECRAFT|^\s*ROCKETS\.?\s*$", re.M)
Z_MISSILE = re.compile(r"СТРЕЛЬБ\w* РАКЕТН|РАКЕТНЫЕ(?: И АРТИЛЛЕРИЙСКИЕ)? СТРЕЛЬБ|РАКЕТНЫЕ И АРТИЛЛЕРИЙСКИЕ|MISSILE|"
                       r"ROCKET (?:FIRING|EXERCISE)")
Z_GUNS = re.compile(r"АРТИЛЛЕР|GUNNERY|ARTILLERY|БОМБОМЕТ|BOMBING|ТОРПЕД|TORPEDO")
Z_OPS = re.compile(r"HAZARDOUS OPERATIONS")


def hazard(text: str, launch_thread: bool = False) -> str | None:
    """What a warning names (HAZARDS), or None. `launch_thread`: NGA's bare "hazardous operations", quoted in a thread
    about launches, is read as rocket launching."""
    t = re.sub(r"[ \t]+", " ", text.upper())
    if Z_PARTS.search(t):
        return PARTS
    if Z_LAUNCH.search(t):
        return LAUNCH
    if Z_MISSILE.search(t):
        return MIXED if Z_GUNS.search(t) else FIRING
    return LAUNCH if launch_thread and Z_OPS.search(t) else None


# ---------- areas ----------
_HALF = r"(\d{%s})[-°](\d{1,2}(?:[.,]\d+)?)(?:[-'](\d{1,2}(?:[.,]\d+)?)\"?)?['\"]? ?"
_LATLON = re.compile(_HALF % "1,2" + r"([NSСCЮ])[ ,\n]{0,4}" + _HALF % "1,3" + r"([EWВBЗ])(?![A-ZА-Я])")
COAST = re.compile(r"БЕРЕГ|COAST ?LINE|COASTAL LINE|SHORE")
LABEL = re.compile(r"(?:(?<=\s)|^)(?:AREA:? )?([A-HА-Е])[.:)] ?(?=\s|\d)")
CIRCLE = re.compile(r"(?:WITHIN|РАДИУС\w*|RADIUS(?: OF)?) (\d{1,3}(?:[.,]\d)?|[A-Z]+) ?(?:NAUTICAL )?(?:MILES?|МИЛ\w*|NM)"
                    r"(?: OF| ЦЕНТРОМ| CENTRE?D?(?: ON| AT)?| FROM| RADIUS| ОТ)? ?$")
WORDS = {**{w: i for i, w in enumerate("ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE TEN ELEVEN TWELVE".split())},
         "FIFTEEN": 15, "TWENTY": 20, "THIRTY": 30}


def _deg(d, m, s, neg: bool) -> float | None:
    d, m, s = (float((x or "0").replace(",", ".")) for x in (d, m, s))
    if m >= 60 or s >= 60:
        return None
    v = d + m / 60 + s / 3600
    return -v if neg else v


def points(text: str) -> list[tuple[int, int, list[float]]]:
    """(start, end, [lon, lat]) of every position in the text."""
    out = []
    for m in _LATLON.finditer(text):
        la, lo = _deg(m[1], m[2], m[3], m[4] in "SЮ"), _deg(m[5], m[6], m[7], m[8] in "WЗ")
        if la is not None and lo is not None and abs(la) <= 90 and abs(lo) <= 180:
            out.append((m.start(), m.end(), [round(lo, 5), round(la, 5)]))
    return out


_SPAN = r"(\d{%s})-(\d{2})([%s]) ?(?:-|TO|THRU)? ?(\d{%s})-(\d{2})([%s])"
SPANS = re.compile(r"(?:BETWEEN )?" + _SPAN % ("1,2", "NS", "1,2", "NS") + r",? AND (?:BETWEEN )?"
                   + _SPAN % ("1,3", "EW", "1,3", "EW"))


def spans(text: str) -> tuple[int, list[list[float]]] | None:
    """The box a warning gives as a latitude span and a longitude span ("30-30S 50-00S AND 130-00W 160-00W"): (where
    it starts, ring), or None."""
    m = SPANS.search(text)
    if not m:
        return None
    la0, la1 = _deg(m[1], m[2], None, m[3] == "S"), _deg(m[4], m[5], None, m[6] == "S")
    lo0, lo1 = _deg(m[7], m[8], None, m[9] == "W"), _deg(m[10], m[11], None, m[12] == "W")
    if None in (la0, la1, lo0, lo1) or la0 == la1 or lo0 == lo1 or max(abs(la0), abs(la1)) > 90 \
            or max(abs(lo0), abs(lo1)) > 180:
        return None
    return m.start(), _unwrap([[round(lo, 5), round(la, 5)] for lo, la in ((lo0, la0), (lo1, la0), (lo1, la1), (lo0, la1))])


def _unwrap(pts: list[list[float]]) -> list[list[float]]:
    out: list[list[float]] = []
    for lo, la in pts:
        while out and lo - out[-1][0] > 180:
            lo -= 360
        while out and out[-1][0] - lo > 180:
            lo += 360
        out.append([round(lo, 5), la])
    return out


def areas(text: str) -> list[dict]:
    """The areas in a warning's paragraph: {label, ring} (a closed shape), or {label, point} for a lone position; `coast`
    when the text runs a side along the coast (drawn straight here); `head`: the area's own words before its positions."""
    marks = list(LABEL.finditer(text))
    cuts = [(0, "")] + [(m.end(), m[1]) for m in marks]
    out = []
    for i, (at, label) in enumerate(cuts):
        part = text[at:marks[i].start() if i < len(marks) else len(text)]
        ps = points(part)
        if not ps:
            box = spans(part)
            if box:
                out.append({"label": label, "head": part[:box[0]], "ring": box[1]})
            continue
        pts = [p for _, _, p in ps]
        head = part[:ps[0][0]]
        a: dict = {"label": label, "head": head}
        c = CIRCLE.search(re.sub(r"\s+", " ", head))
        nm = c and (WORDS.get(c[1]) if c[1].isalpha() else float(c[1].replace(",", ".")))
        if nm and len(pts) == 1:
            a["ring"] = _unwrap([[round(lo, 4), round(la, 4)] for la, lo in
                                 (notam.destination(pts[0][1], pts[0][0], az, nm) for az in range(0, 360, 15))])
            a["circle_nm"] = nm
        elif len(pts) >= 3:
            a["ring"] = _unwrap(pts[:-1] if len(pts) > 3 and pts[0] == pts[-1] else pts)
            if COAST.search(part):
                a["coast"] = True
        else:
            a["point"] = pts[0]
        out.append(a)
    return out


# ---------- windows ----------
_TOK = re.compile(
    r"(?P<d6>(?<![\d.-])\d{6}(?![\d.-]))|(?P<d4>(?<![\d.-])\d{4}(?![\d.]))"
    r"|(?P<dur>\b(?:FOR|ТЕЧЕНИЕ) (?P<h>\d{1,2}) (?:HOURS?|ЧАС\w*)(?: (?P<m>\d{1,2}) МИН\w*)?)"
    r"|(?P<d2>(?<![\d-])\d{1,2}(?![\d]))"
    r"|(?P<to>\b(?:TO|THRU|THROUGH|UNTIL|ПО|ДО)(?=\b|\d)|(?<=\d) ?- ?(?=\d))"
    r"|(?P<mon>\b(?:" + "|".join(MONTH) + r")[А-ЯA-Z]{0,6}\b)"
    r"|(?P<exc>\bEXCEPT\b|\bКРОМЕ\b)|(?P<sun>\bSUNDAYS?\b|\bВОСКРЕСЕН\w*)")


def _tokens(text: str) -> list[tuple[str, object]]:
    out = []
    for m in _TOK.finditer(re.sub(r"\s+", " ", text)):
        k = next(x for x in ("d6", "d4", "dur", "d2", "to", "mon", "exc", "sun") if m[x] is not None)
        out.append((k, MONTH[m[k][:3]] if k == "mon" else int(m["h"]) * 60 + int(m["m"] or 0) if k == "dur" else m[k]))
    return out


def _hm(v: str) -> int | None:
    h, m = int(v[:2]), int(v[2:])
    return h * 60 + m if (h < 24 and m < 60) or (h == 24 and m == 0) else None


def _year(month: int, day: int, yy: int, near: date | None) -> int | None:
    """The warning's own year, or the next one, whichever puts the date nearest `near` (when the warning was published);
    with no `near`, its own year."""
    best = None
    for y in (2000 + yy, 2001 + yy) if near else (2000 + yy,):
        try:
            gap = abs((date(y, month, day) - near).days) if near else 0
            date(y, month, day)
        except ValueError:
            continue
        if best is None or gap < best[0]:
            best = (gap, y)
    return best[1] if best else None


def windows(text: str, yy: int, near: date | None = None) -> list[tuple[datetime, datetime]]:
    """The windows a warning's words give, in UTC. Forms read: "292100 MAR TO 042100 APR"; "2300 07 DEC TO 0600 08 DEC";
    days with a time of day, either way round ("0300 TO 1900 UTC DAILY 16 TO 19 SEP", "15 TO 16 MAY 1345 TO 1445"), as
    many groups as it names; "FOR 12 HOURS FROM 2000 UTC 20 TO 25 SEP"; days without a time (whole days). Days after
    "except", and Sundays when excepted, are left out. [] when the words do not read."""
    toks = _tokens(text)
    if len(toks) > 1 and toks[-2][0] == "mon" and toks[-1][0] == "d2" and int(toks[-1][1]) in (yy, yy + 1):
        toks.pop()            # "18 DEC THRU 17 JAN 19": the year
    kinds = [k for k, _ in toks]
    n = len(toks)
    if "mon" not in kinds:
        return []
    # a month for every day number: the next month named after it, else the last one before it
    mons: list = [None] * n
    nxt = None
    for i in range(n - 1, -1, -1):
        nxt = toks[i][1] if kinds[i] == "mon" else nxt
        mons[i] = nxt
    last = None
    for i in range(n):
        last = toks[i][1] if kinds[i] == "mon" else last
        mons[i] = mons[i] or last

    def at(day: int, month: int, mins: int | None) -> datetime | None:
        y = _year(month, day, yy, near)
        return datetime(y, month, day, tzinfo=timezone.utc) + timedelta(minutes=mins) if y and mins is not None else None

    def span(d0, m0, t0, d1, m1, t1):
        """(start, end) of a window that names both its days, or None; one over the turn of the year ends in the next."""
        s, e = at(d0, m0, t0), at(d1, m1, t1)
        if s and e and e < s and m1 < m0:
            e = e.replace(year=s.year + 1)
        return (s, e) if s and e and e > s and (e - s).days <= MAX_DAYS else None

    before = lambda month: (month - 2) % 12 + 1
    out: list[tuple[datetime, datetime]] = []
    seg: list[tuple[str, list]] = []      # ("D", [day]) and ("T", [(from, to)]) in the order written
    drop: set = set()
    dur, exc, i = None, False, 0

    def add(kind, xs):
        if seg and seg[-1][0] == kind:
            seg[-1][1].extend(xs)
        else:
            seg.append((kind, list(xs)))

    while i < n:
        k, v = toks[i]
        step = 1
        if k == "exc":
            exc = True
        elif k == "sun":
            if exc:
                drop.add("sun")
            exc = False
        elif k == "dur":
            dur = v
        elif k == "d6":
            own = i + 1 < n and kinds[i + 1] == "mon"
            j = i + 1 + own
            if not (j + 1 < n and kinds[j] == "to" and kinds[j + 1] == "d6"):
                return []
            b = toks[j + 1][1]
            d0, d1, m1 = int(v[:2]), int(b[:2]), mons[j + 1]
            w = span(d0, toks[i + 1][1] if own else (m1 if d0 <= d1 else before(m1)), _hm(v[2:]), d1, m1, _hm(b[2:]))
            if not w:
                return []
            out.append(w)
            step = j + 2 - i
        elif k == "d4":
            h0 = _hm(v)
            if h0 is None:
                return []
            if kinds[i + 1:i + 6] == ["d2", "mon", "to", "d4", "d2"]:       # 2300 07 DEC TO 0600 08 DEC
                w = span(int(toks[i + 1][1]), toks[i + 2][1], h0, int(toks[i + 5][1]), mons[i + 5], _hm(toks[i + 4][1]))
                if not w:
                    return []
                out.append(w)
                step = 6 + (i + 6 < n and kinds[i + 6] == "mon")
            elif kinds[i + 1:i + 3] == ["to", "d4"]:
                h1 = _hm(toks[i + 2][1])
                if h1 is None:
                    return []
                add("T", [(h0, h1 if h1 > h0 else h1 + 1440)])
                step = 3
            else:
                add("T", [(h0, None)])
        elif k == "d2":
            own = i + 1 < n and kinds[i + 1] == "mon"
            d0, m0, j = int(v), mons[i], i + 1 + own
            if kinds[j:j + 2] == ["to", "d2"]:
                d1, m1 = int(toks[j + 1][1]), mons[j + 1]
                w = span(d0, m0 if own else (m1 if d0 <= d1 else before(m1)), 0, d1, m1, 1440)
                if not w:
                    return []
                days = [w[0] + timedelta(days=x) for x in range((w[1] - w[0]).days)]
                step = j + 2 - i
            else:
                day = at(d0, m0, 0)
                if not day:
                    return []
                days, step = [day], j - i
            if exc:
                drop |= set(days)
                exc = False
            else:
                add("D", days)
        i += step
    if seg and seg[0][0] == "T":
        if len(seg) % 2:
            return []
        pairs = [(seg[x + 1][1], seg[x][1]) for x in range(0, len(seg), 2)]
    else:
        pairs = [(seg[x][1], seg[x + 1][1] if x + 1 < len(seg) else [(0, 1440)]) for x in range(0, len(seg), 2)]
    if out and all(t == [(0, 1440)] for _, t in pairs):
        pairs = []            # a stray day number beside full day-and-time windows
    for days, times in pairs:
        for d in days:
            if d in drop or ("sun" in drop and d.weekday() == 6):
                continue
            for h0, h1 in times:
                h1 = h1 if h1 is not None else (h0 + dur if dur else None)
                if h1 is None:
                    return []
                out.append((d + timedelta(minutes=h0), d + timedelta(minutes=h1)))
    return sorted(set(out)) if len(out) <= 4 * MAX_DAYS else []


CANCEL = re.compile(r"(?:CANCEL THIS (?:MSG|MESSAGE|WARNING)|ОТМ(?:ЕНИТЬ)? ЭТОТ НР) (\d{2})(\d{4})Z?(?: ?UTC)? ([A-ZА-Я]{3,})")
STOP = re.compile(r"(?:^|\s)\d{1,2}\. ?(?:CANCEL|ОТМ)|\bCANCEL THIS|\bОТМ ЭТОТ")
AREA_WORD = re.compile(r"\bРАЙОН|\bIN (?:THE )?(?:AREAS?|SECTOR)\b|\bAREAS? (?:BOUND|DANGER)|\bWITHIN\b|\bBOUND(?:ED)? BY\b|"
                       r"\bNAVIGATION PROHIB|\bПЛАВАНИЕ\b|\bРАДИУС|\bDANGEROUS|\bОПАСНО")


def cancel_time(text: str, yy: int, near: date | None) -> datetime | None:
    m = CANCEL.search(re.sub(r"\s+", " ", text))
    if not m:
        return None
    mo, mins = MONTH.get(m[3][:3]), _hm(m[2])
    y = _year(mo, int(m[1]), yy, near) if mo and mins is not None else None
    return datetime(y, mo, int(m[1]), tzinfo=timezone.utc) + timedelta(minutes=mins) if y else None


def read(text: str, yy: int, near: date | None = None, launch_thread: bool = False) -> dict | None:
    """One warning's text (after its header) -> {hazard, windows, window_basis, areas, cancel}; None when it names no
    rocket, missile or falling parts."""
    hz = hazard(text, launch_thread)
    if not hz:
        return None
    body = text.upper()
    stop = STOP.search(body)
    para = body[:stop.start()] if stop else body
    one = re.search(r"(?:^|\s)1\. ?(?=\D)", para)
    para = para[one.end():] if one else para
    ars = areas(para)
    first = points(para)
    head = para[:first[0][0]] if first else para
    mark = LABEL.search(head)
    head = head[:mark.start()] if mark else head
    cut = AREA_WORD.search(head)
    when = head[:cut.start()] if cut else head
    wins = windows(when, yy, near) or (windows(head, yy, near) if cut else [])
    own = False
    for a in ars:
        h = a.pop("head")
        c = AREA_WORD.search(h)
        h = h[:c.start()] if c else h
        if a["label"] and re.search(r"(?<!\d)\d{4}(?:\d\d)?(?!\d)", h):      # this area's own time of day
            w = windows(h, yy, near) or windows(when + " " + h, yy, near)
            if w:
                a["windows"], own = w, True
    if own and all(b - a == timedelta(days=1) for a, b in wins):
        wins = sorted({w for a in ars for w in a.get("windows") or []})
    basis = "text" if wins else "not read"
    end = cancel_time(body, yy, near)
    if wins and end:      # daily windows over midnight: the last day named is the one the last window ends on
        late = end + timedelta(hours=1)
        kept = [w for w in wins if w[1] <= late]
        if kept and len(kept) < len(wins) and wins[-1][0].date() < wins[-1][1].date() and wins[-1][0] - kept[-1][0] <= timedelta(days=1):
            wins = kept
            for a in ars:
                if a.get("windows"):
                    a["windows"] = [w for w in a["windows"] if w[1] <= late]
    if wins and end and not timedelta(hours=-1) <= end - max(b for _, b in wins) <= timedelta(hours=CANCEL_FIT_H):
        wins, basis = [], "not read: the windows read do not fit the cancel time"
        for a in ars:
            a.pop("windows", None)
    return {"hazard": hz, "windows": wins, "window_basis": basis, "areas": ars, "cancel": end}


# ---------- finding warnings ----------

def ident(m: re.Match, yy: int) -> tuple[str, str, str | None]:
    """(id, series, issuing state) for a header match. The Russian form's three digits are the area and its sub-area:
    200 168/15 is NAVAREA XX 168/15. A coastal station's warnings go by the station's English name."""
    if m.re is H_RU:
        num = int(m[2][:2])
        area = ROMAN[num] if 0 < num < len(ROMAN) else None
        if m[1] == "НАВИП" or not area:
            return f"NAVIP {m[2]} {int(m[3])}/{m[4]}", "NAVIP", None
        return f"NAVAREA {area} {int(m[3])}/{m[4]}", "NAVAREA " + area, "RU" if area in RU_AREAS else None
    if m.re is H_NAV:
        return f"NAVAREA {m[1]} {int(m[2])}/{m[3]}", "NAVAREA " + m[1], "RU" if m[1] in RU_AREAS else None
    if m.re is H_HYDRO:
        return f"{m[1]} {int(m[2])}/{m[3]}", m[1], None
    name = STATIONS[m[1]] if m.re is H_PRIP else m[1]
    return (f"COASTAL WARNING {name} {int(m[2])}/{yy:02d}", "COASTAL WARNING " + name,
            "RU" if name in STATIONS.values() else None)


def headers(text: str) -> list[re.Match]:
    """Every warning header in a text, in order; a number the text only mentions (cancels, cites) is left out."""
    return sorted((m for rx in (H_RU, H_PRIP, H_NAV, H_HYDRO, H_COAST) for m in rx.finditer(text)
                   if not CITED.search(text[max(0, m.start() - 14):m.start()])), key=lambda m: m.start())


def region(text: str) -> str | None:
    """The sea a warning's lines before its first paragraph name, in English (REGIONS)."""
    top = re.split(r"(?:^|\s)1\. ?(?=\D)", re.sub(r"\s+", " ", text.upper()), maxsplit=1)[0][:200]
    return next((name for word, name in REGIONS if word in top), None)


def _iso(d: datetime) -> str:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def record(m: re.Match, body: str, yy: int, near: date | None, launch_thread: bool) -> dict | None:
    got = read(body, yy, near, launch_thread)
    if not got:
        return None
    rid, series, state = ident(m, yy)
    pair = lambda ws: [[_iso(a), _iso(b)] for a, b in ws]
    ars = [{k: (pair(v) if k == "windows" else v) for k, v in a.items() if v not in ("", None)} for a in got["areas"]]
    text = "\n".join(ln.strip() for ln in (m.group(0) + body).splitlines()
                     if ln.strip() and not public.SOURCE_LINE.search(ln))
    return {"id": rid, "series": series, "issuing_state": state, "hazard": got["hazard"],
            "region": region(body), "windows": pair(got["windows"]),
            "window_basis": got["window_basis"], "areas": ars, "cancel": _iso(got["cancel"]) if got["cancel"] else None,
            "text": text[:TEXT_MAX] + (" [cut]" if len(text) > TEXT_MAX else "")}


# ---------- the Russian weekly issues ----------
ISSUE = re.compile(r"(?:bulll?|engv)_(\d\d)(\d\d)")
DAILY = re.compile(r"nav13_(\d{4})-(\d\d)-(\d\d)")
PROMULGATED = re.compile(r"PROMULGATED\s+FROM\s+(\d\d)\.(\d\d)\.(\d{4})")
PAGE_NO = re.compile(r"\n\s*\d{1,3}\s*(?=\n)")
BODY_END = re.compile(r"(?m)^\s*(?:РЕГИОН [А-Я]|РАЙОН \d\d\s*$|НАВАРЕА\s*$|НАВИП\s*$|ПРИП\s*$|NAVAREA [IVX]+\s*$|"
                      r"NAVAREA WARNINGS|2\d{3} ?- ?\d)")
EN_BARE = re.compile(r"(?m)^\s*NAVAREA (\d{1,3})\s*$")
EN_AREA = re.compile(r"(?m)^\s*NAVAREA (XIII|XXI|XX)\s*$")


def issue_date(name: str, text: str) -> date | None:
    """When an issue was published: the dates it prints, else the year and week in its file name."""
    m = DAILY.match(name)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = PROMULGATED.search(text)
    if m:
        return date(int(m[3]), int(m[2]), int(m[1]))
    m = ISSUE.match(name)
    return date(2000 + int(m[1]), 1, 1) + timedelta(weeks=int(m[2]) - 1) if m and 1 <= int(m[2]) <= 53 else None


def full_numbers(text: str, yy: int) -> str:
    """The 2015 English issues number a warning "NAVAREA 143" under a "NAVAREA XX" heading: written out in full."""
    heads = [(m.start(), m[1]) for m in EN_AREA.finditer(text)]

    def sub(m):
        area = next((a for at, a in reversed(heads) if at < m.start()), None)
        return f"\nNAVAREA {area} {m[1]}/{yy:02d}" if area else m.group(0)
    return EN_BARE.sub(sub, text)


def issue_warnings(name: str, text: str) -> list[dict]:
    """The warnings in one issue's text that name rockets, missiles or falling parts."""
    when = issue_date(name, text)
    if not when:
        return []
    t = PAGE_NO.sub("\n", text.replace("\f", "\n"))
    t = full_numbers(re.sub(r"[ \t]+", " ", t), when.year % 100)
    hs = [m for m in headers(t) if not t[t.rfind("\n", 0, m.start()) + 1:m.start()].strip()]     # a header starts its line
    out = []
    for i, m in enumerate(hs):
        body = t[m.end():min(hs[i + 1].start() if i + 1 < len(hs) else len(t), m.end() + BLOCK_MAX)]
        stop = BODY_END.search(body)
        body = body[:stop.start()] if stop else body
        body = re.split(r"\n[^\n]*Перечни номеров", body)[0]        # the next section's heading
        last = m.groups()[-1]
        r = record(m, body, int(last) if last else when.year % 100, when, False)
        if r:
            out.append({**r, "issue": {"name": name, "date": when.isoformat()}})
    return out


# ---------- forum pages ----------
QUOTE_ENDS = (re.compile(nsfnotams.END_BOX), re.compile(r"\bNNNN\b|\bНННН\b"), re.compile(r"\b[A-Z]\d{4}/\d\d\b|\bNOTAM"),
              nsfnotams.GAP, re.compile(r"(?i)\bAuthority:"))
SENT = re.compile(r"\b(\d\d)\d{4}Z ([A-Z]{3}) (20\d\d)\b")     # the date-time group a warning was sent with: 170937Z JUN 2016


def sent(body: str) -> date | None:
    """The day a quoted warning was sent, from its own date-time group (NGA's form), or None."""
    for m in SENT.finditer(body):
        mo = MONTH.get(m[2])
        try:
            return date(int(m[3]), mo, int(m[1])) if mo else None
        except ValueError:
            return None
    return None


CANCEL_LINE = re.compile(r"(?:CANCEL\s+THIS|ОТМ\w*\s+ЭТОТ)[^\n]*(?:\n\s*\d{6}[^\n]*)?", re.I)


def page_warnings(page: str, posted: dict) -> list[tuple[str | None, dict]]:
    """(post id, warning) for each warning quoted on a thread page. What a member typed after the warning's cancel line,
    or, with none, from the first line of prose, is not part of it."""
    spans = nsfnotams.post_spans(page)
    out = []
    for i, (post, at) in enumerate(spans or [(None, 0)]):
        t = re.sub(r"[ \t]+", " ", nsfnotams.plain(page[at:spans[i + 1][1] if i + 1 < len(spans) else len(page)]))
        hs = headers(t)
        when = posted.get(post)
        for j, m in enumerate(hs):
            body = t[m.end():min(hs[j + 1].start() if j + 1 < len(hs) else len(t), m.end() + BLOCK_MAX)]
            for rx in QUOTE_ENDS:
                c = rx.search(body)
                body = body[:c.start()] if c else body
            c = CANCEL_LINE.search(body) or nsfnotams.PROSE.search(body)
            if c:
                body = body[:c.end() if c.re is CANCEL_LINE else c.start()]
            last = m.groups()[-1]
            if not last and not when:
                continue       # no year anywhere
            near = sent(body) or (when.date() if when else None)   # a warning quoted a year on dates to its own year
            r = record(m, body, int(last) if last else when.year % 100, near, True)
            if r and (r["windows"] or r["areas"]):
                out.append((post, r))
    return out


# ---------- both together ----------

def _rank(r: dict) -> tuple:
    return (bool(r["windows"]), sum("ring" in a for a in r["areas"]), "issue" in r, not re.search("[А-Я]{3}", r["text"]))


def _keep(got: dict, r: dict) -> None:
    """Add a warning to `got`, or one more copy of one it holds: the copy that reads best stands (windows, then areas,
    then the published issue, then English); the earliest issue and the earliest quote are kept beside it."""
    old = got.get(r["id"])
    if not old:
        got[r["id"]] = {**r, "copies": 1}
        return
    best = dict(r if _rank(r) > _rank(old) else old)
    for k, by in (("issue", "date"), ("quoted", "posted_utc")):
        both = [x[k] for x in (old, r) if x.get(k)]
        if both:
            best[k] = min(both, key=lambda v: v.get(by) or "~")
    got[r["id"]] = {**best, "copies": old["copies"] + 1}


def build(issues: list[tuple[str, str, str]], forum_archives: list[tuple], world=None,
          at: datetime | str | None = None) -> dict:
    """`issues`: (file name, text, archived copy's address); `forum_archives`: (forums.Source, its raw folders). One record
    a warning. `world`: for nsfnotams.near_state, the state of an NGA warning whose every area lies nearest Russia."""
    got: dict[str, dict] = {}
    counts = {"issues": 0, "issue_warnings": 0, "forum_pages": 0, "forum_warnings": 0}
    for name, text, url in issues:
        counts["issues"] += 1
        for r in issue_warnings(name, text):
            counts["issue_warnings"] += 1
            r["issue"]["archived"] = url
            _keep(got, r)
    for src, archs in forum_archives:
        for arch in archs:
            for ts, key, served, g in arch.pages():
                k = src.engine.kind(key)
                body = arch.read(g) if k and k[0] == "thread" else None
                if body is None:
                    continue
                page = forums.decode(body)
                counts["forum_pages"] += 1
                if not re.search("NAVAREA|HYDRO|COASTAL|ПРИП|НАВАРЕА", page):
                    continue
                parsed = src.engine.parse_thread(page, src.shown(served)) or {}
                if parsed.get("thread") and parsed["thread"] != k[1]:
                    continue   # the archive served another thread's page
                times = {p["post"]: src.utc(p["time"]) for p in parsed.get("posts") or []}
                for post, r in page_warnings(page, times):
                    counts["forum_warnings"] += 1
                    r["quoted"] = {"forum": src.label, "thread": k[1], "post": post,
                                   "posted_utc": forums.iso(times.get(post)) if post else None,
                                   "url": (src.engine.post_url(src.host, k[1], post) if post
                                           else src.engine.thread_url(src.host, k[1])),
                                   "archived": forums.SHOW.format(ts=served, url=forums.surt_url(key)),
                                   "thread_title": parsed.get("title")}
                    _keep(got, r)
    for r in got.values():
        rings = [a["ring"] for a in r["areas"] if a.get("ring")]
        if (world and not r["issuing_state"] and r["series"].startswith("HYDRO") and rings
                and {nsfnotams.near_state(world, x) for x in rings} == {"RU"}):
            r["issuing_state"], r["state_basis"] = "RU", "nearest land to every area"
    xs = sorted(got.values(), key=lambda r: ((r["windows"] or [["~"]])[0][0], r["id"]))
    counts.update(warnings=len(xs), by_hazard={h: sum(r["hazard"] == h for r in xs) for h in HAZARDS},
                  no_window=sum(not r["windows"] for r in xs), no_area=sum(not r["areas"] for r in xs))
    return {"schema": SCHEMA, "generated_at": at if isinstance(at, str) else forums.iso(at or datetime.now(timezone.utc)), "note": SOURCE_NOTE,
            "licence": "Russian Defence Ministry material: CC BY 4.0 (RU-NAVWARN-LICENSE.txt)", "counts": counts,
            "warnings": xs}


# ---------- a warning's launch ----------
# A Russian warning joins the nearest GCAT launch (not one fired in combat) whose time lies in one of its windows, TOL_H
# either side; any other joins by its first window alone, with no allowance (joining()). Either needs the pad or launch area near enough one of the areas. The limits come from a control: the same warnings with
# their windows moved by 7 to 42 days, so that every match is chance (docs/validation/sea-warnings.md).
#   Rocket launching and falling parts: within NEAR_NM, windows of at most LONG_H in all (OTHER_H for a launch that is
#     not orbital). Farther, only for a Russian warning of at most SHORT_H in all: to SHORT_ORBITAL_NM for an orbital
#     launch, SHORT_OTHER_NM for another.
#   A Russian warning joins Russian launches only. A launch that is not orbital joins a warning whose issuing state is its
#     own, or, when the state is not known, one within PAD_NM.
#   Missile firing: Russian missile and suborbital launches only, within PAD_NM, windows of at most FIRING_H in all.
#   Missile and gunnery firing: nothing. Its matches are no more than chance gives.
TOL_H = 2
NEAR_NM, PAD_NM = 1200, 300
SHORT_ORBITAL_NM, SHORT_OTHER_NM = 5000, 2000
LONG_H, OTHER_H, SHORT_H, FIRING_H = 48, 24, 6, 48


def _dt(s: str) -> datetime:
    return datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)


def centres(w: dict) -> list[tuple[float, float]]:
    """(lat, lon) of each of a warning's areas."""
    return [notam.centroid(a["ring"]) if a.get("ring") else (a["point"][1], a["point"][0])
            for a in w.get("areas") or [] if a.get("ring") or a.get("point")]


def joining(w: dict) -> list[list[str]]:
    """The windows a launch may join by: all of a Russian warning's, the first of any other's. The later ones are
    alternates, and at a busy range another launch often flies in them."""
    return w["windows"] if w.get("issuing_state") == "RU" else w["windows"][:1]


def hours(w: dict) -> float:
    return sum((_dt(b) - _dt(a)).total_seconds() for a, b in joining(w)) / 3600


def reach(w: dict, orbital: bool, country: str | None) -> float:
    """How far from one of the warning's areas a launch of this kind and state may stand, in NM; 0 when it cannot join."""
    ru, h = w.get("issuing_state") == "RU", hours(w)
    if w["hazard"] == MIXED or (ru and country != "RU"):
        return 0
    if w["hazard"] == FIRING:
        return PAD_NM if ru and not orbital and h <= FIRING_H else 0
    if h > (LONG_H if orbital else OTHER_H):
        return 0
    if ru and h <= SHORT_H:
        return SHORT_ORBITAL_NM if orbital else SHORT_OTHER_NM
    return NEAR_NM if orbital or ru else PAD_NM


def targets(doc: dict | None, launches: list[dict], skip: set[str] = frozenset()) -> tuple[dict, list[dict], dict]:
    """({GCAT tag: [warnings, each with its `join`]}, the warnings no launch flew in any window of, counts; `later`: those a launch
    flew near only in a later window, which is no join). `launches`: {tag, time (a
    datetime), orbital, country, pad [lon, lat]}, those fired in combat left out; `skip`: ids another source shows."""
    counts = {"warnings": 0, "held": 0, "joined": 0, "by_hazard": {}, "no_window": 0, "later": 0}
    out: dict[str, list] = {}
    rest = []
    xs = sorted((x for x in launches if x.get("time") and x.get("pad")), key=lambda x: x["time"])
    times = [x["time"] for x in xs]
    for w in (doc or {}).get("warnings") or []:
        counts["warnings"] += 1
        if w["id"] in skip:
            counts["held"] += 1
            continue
        if not w["windows"]:
            counts["no_window"] += 1
            continue
        cs, best, n, later = centres(w), None, set(), False
        tol, use = timedelta(hours=TOL_H if w.get("issuing_state") == "RU" else 0), joining(w)
        for i, (a, b) in enumerate(w["windows"]):
            a, b = _dt(a), _dt(b)
            for x in xs[bisect.bisect_left(times, a - tol):bisect.bisect_right(times, b + tol)]:
                far = reach(w, x["orbital"], x["country"])
                d = min((notam.haversine_nm(la, lo, x["pad"][1], x["pad"][0]) for la, lo in cs), default=None)
                if not far or d is None or d > far:
                    continue
                if i >= len(use):
                    later = True
                    continue
                n.add(x["tag"])
                rank = (d, abs((x["time"] - a).total_seconds()))
                if best is None or rank < best[0]:
                    best = (rank, x, a)
        if not best:
            if later:
                counts["later"] += 1
            else:
                rest.append(w)
            continue
        (d, _), x, a = best
        counts["joined"] += 1
        counts["by_hazard"][w["hazard"]] = counts["by_hazard"].get(w["hazard"], 0) + 1
        out.setdefault(x["tag"], []).append({**w, "join": {
            "by": "window", "nm": round(d), "after_start_h": round((x["time"] - a).total_seconds() / 3600, 2), "candidates": len(n)}})
    return out, rest, counts


SET_NM = {LAUNCH: 1200, PARTS: 1200, FIRING: 300}     # warnings with the same windows this near each other are one set


def sets(rest: list[dict]) -> list[list[dict]]:
    """The warnings with an area that no launch joins and that get a record of their own: rocket launching and falling parts, and Russian
    missile firing; those with the same windows, issuer and near areas together (a NAVAREA warning and the coastal station's)."""
    out: list[list[dict]] = []
    by: dict[tuple, list] = {}
    for w in rest:
        if w["hazard"] not in SET_NM or (w["hazard"] == FIRING and w.get("issuing_state") != "RU"):
            continue
        key = (w["hazard"], w.get("issuing_state"), tuple(map(tuple, w["windows"])))
        mine = centres(w)
        if not mine:
            continue
        for g in by.get(key, []):
            if any(notam.haversine_nm(*p, *q) <= SET_NM[w["hazard"]] for p in mine for x in g for q in centres(x)):
                g.append(w)
                break
        else:
            g = [w]
            by.setdefault(key, []).append(g)
            out.append(g)
    return out


LIST_MAX = 12          # windows listed on the page; more are summed up


def for_page(w: dict) -> dict:
    """A warning as a History record carries it."""
    r = {k: w.get(k) for k in ("id", "series", "issuing_state", "state_basis", "hazard", "region", "text", "join")}
    ws = w["windows"]
    r["start"], r["end"], r["n_windows"] = ws[0][0], max(b for _, b in ws), len(ws)
    if 1 < len(ws) <= LIST_MAX:
        r["windows"] = ws
    r["rings"] = [a["ring"] for a in w["areas"] if a.get("ring")]
    r["coast"] = any(a.get("coast") for a in w["areas"]) or None
    if w.get("issue"):
        r["issue"] = w["issue"]
    if w.get("quoted"):
        r["quoted"] = {k: v for k, v in w["quoted"].items() if k in ("forum", "url", "archived", "posted_utc", "thread_title") and v}
    return {k: v for k, v in r.items() if v not in (None, [], "")}
