"""What forum thread titles said a launch would carry, and on which vehicle, before it flew.

A claim is read from a launch thread's title as it stood on a given day (history/nsf_wayback.json from launch/forums.py,
history/forums_nk.json from launch/forum_nk.py). A title names a payload, a vehicle, a site and a date, and its members
rewrite it as they learn more: "? - CZ-4B/CZ-4C? - Taiyuan" becomes "Ziyuan-3 04 - CZ-4B - Taiyuan". Payload and
vehicle are read and scored apart.

Time. Only a title shown to have stood before lift-off counts (`timeline`). A reply keeps the subject the thread had
when it was written, so a title is dated by the first reply that shows it. Two ways that fails, and what is done:
- The first post always shows the thread's present title, and a report record on a notice or a slip post carries the
  present title too. Neither is read here: data/reports.json is not the source, the title histories are.
- A moderator can rewrite the subject of every reply at once, so a thread's first title may be a later one. It counts
  only when something proves it stood before lift-off: a different title shown after it and still before lift-off
  (`proof` "followed"), an archive copy made before lift-off ("captured"), a launch day it gives that turned out wrong
  ("other day"), or a window or "about" where someone who knew the lift-off would give its minute ("window"). Else it
  is left out. Its time is that of its first reply, which may be too early; EXACT marks the titles whose time is sure.
- A single reply can show a later title than its time, its post edited or two threads joined (`_written_later`).

Firmness: "stated"; "guessed" when the name carries a question mark or stands beside an alternative; "none" when the
title says the payload or the vehicle is not known. Several vehicles joined by "/" or "or" are one claim with several
answers.

What it names. Vehicles by programs.vehicle(), payloads by programs.PROGRAMMES, the same tables the History list reads
GCAT with, after Russian names are put into Latin letters (`latin`). A payload no programme covers keeps the words of
the title as its name.

A claim is a report of grade C. It never ties a notice to a launch and never changes a match. No member is named.
Standard library only; no request.
"""
from __future__ import annotations

import html
import re
from datetime import datetime, timedelta, timezone

from . import forum_nk, forums, payloads, repeats
from . import programs as P

NSF, NK = "nsf", "nk"
FORUMS = {NSF: "NASASpaceflight forum", NK: "Novosti Kosmonavtiki forum"}
STATED, GUESSED, NONE = "stated", "guessed", "none"

# ---------- Russian names into Latin letters ----------
_LOOKALIKE = str.maketrans("АВЕКМНОРСТХаеорсхЕ", "ABEKMHOPCTXaeopcxE")
_LATIN = [(re.compile(p, re.I), v) for p, v in (   # longest or most particular first
    (r"союз[аы]?[\s-]*2[.\-]?\s*1\s*а", "Soyuz-2.1a"), (r"союз[аы]?[\s-]*2[.\-]?\s*1\s*б", "Soyuz-2.1b"),
    (r"союз[аы]?[\s-]*2[.\-]?\s*1\s*в", "Soyuz-2.1v"), (r"союз[\s-]*5", "Soyuz-5"), (r"союз[\s-]*мс", "Soyuz MS"),
    (r"союз[аы]?[\s-]*2", "Soyuz-2"), (r"союз[\s-]*фг", "Soyuz-FG"), (r"союз[\s-]*ст[\s-]*[аa]", "Soyuz-ST-A"),
    (r"союз[\s-]*ст[\s-]*[бb]", "Soyuz-ST-B"), (r"союз", "Soyuz"), (r"зенит", "Zenit"), (r"гонец", "Gonets"), (r"барс", "Bars"),
    (r"ангара[\s-]*1[.,]2", "Angara-1.2"), (r"ангара[\s-]*[аa]5", "Angara-A5"), (r"протон", "Proton"), (r"рокот", "Rokot"),
    (r"куайчжоу", "Kuaizhou"), (r"лицзянь", "Lijian"), (r"церера[\s-]*1\s*[мm]", "Ceres-1S"), (r"церера", "Ceres"),
    (r"чжуцюэ", "Zhuque"), (r"тяньлун", "Tianlong"), (r"чхоллима", "Chollima"), (r"чанчжэн", "Changzheng"),
    (r"сим[оу]рг", "Simorgh"), (r"касед|гасед", "Qased"), (r"ша[вл]м?[иа][тн]", "Shavit"),
    (r"прогресс", "Progress"), (r"метеор", "Meteor"), (r"глонасс", "GLONASS"), (r"рассвет", "Rassvet"),
    (r"бюро", "Bureau"), (r"кондор", "Kondor"), (r"обзор", "Obzor"), (r"ресурс", "Resurs"), (r"электро", "Elektro"),
    (r"арктика", "Arktika"), (r"ионосфера", "Ionosfera"), (r"космос[аыов]*", "Kosmos"), (r"можаец", "Mozhaets"),
    (r"лотос", "Lotos"), (r"марафон", "Marathon"), (r"луч(?=[\s-]*5)", "Luch"), (r"экспресс", "Ekspress"),
    (r"а[йи]ст", "Aist"), (r"белинтерсат", "Belintersat"), (r"ломоносов", "Lomonosov"), (r"тяньтун", "Tiantong"), (r"цилу", "Qilu"), (r"бион", "Bion"),
    (r"яогань", "Yaogan"), (r"шицзянь", "Shijian"), (r"шиянь", "Shiyan"), (r"гаофэнь", "Gaofen"),
    (r"гаоцзин", "Gaojing"), (r"сывэй", "Siwei"), (r"цзилинь", "Jilin"), (r"цзили", "Jili"), (r"тяньчжоу", "Tianzhou"),
    (r"шэньчжоу", "Shenzhou"), (r"бэйдоу", "Beidou"), (r"тяньлянь", "Tianlian"), (r"тяньхуэй", "Tianhui"),
    (r"тяньму", "Tianmu"), (r"тяньци", "Tianqi"), (r"тяньпин", "Tianping"), (r"тяньсин", "Tianxing"),
    (r"тяньи", "Tianyi"), (r"тяньянь", "Tianyan"), (r"юньхай", "Yunhai"), (r"юньяо", "Yunyao"), (r"фэнъюнь", "Fengyun"),
    (r"хайян", "Haiyang"), (r"хайшао", "Haishao"), (r"чжунсин", "Zhongxing"), (r"чжанхэн", "Zhangheng"),
    (r"цзыюань", "Ziyuan"), (r"луди таньцэ", "Ludi Tance"), (r"гован", "Guowang"), (r"цяньфань", "Qianfan"),
    (r"хунту", "Hongtu"), (r"хунху", "Honghu"), (r"цинчжоу", "Qingzhou"), (r"диэр", "Dier"), (r"тайцзин", "Taijing"),
    (r"чжихуэй тяньван", "Zhihui Tianwang"), (r"гуанчуань", "Guangchuan"), (r"чутянь", "Chutian"),
    (r"цянькунь", "Qiankun"), (r"синшидай", "Xingshidai"), (r"синчи", "Xingchi"), (r"аомэнь кэсюэ", "Aomen kexue"),
    (r"лоцзя", "Luojia"), (r"ухань", "Wuhan"), (r"цзуаньши", "Zuanshi"), (r"сянган син", "Xianggang xing"),
    (r"аэрджилия", "Aerjiliya"), (r"айцзи", "MisrSat"), (r"маллигён", "Malligyong"), (r"офек", "Ofek"),
    (r"нур(?=[\s-]*\d)", "Noor"), (r"чамран", "Chamran"), (r"фахр", "Fakhr"),
    (r"чанчуньск\w*", "Jilin-1"), (r"тестировани\w* (?:технологи\w* )?(?:интернет|интет)\w*", "WHJSW"),
)]


def latin(text: str | None) -> str:
    """A title's names in Latin letters; what is not in the table stays as it is."""
    t = re.sub(r"\s+", " ", html.unescape(text or "").replace("？", "?")).strip()
    # A Cyrillic letter inside a Latin designator: "CZ-2С", "CZ-4В", "Vega-С", "х6".
    t = re.sub(r"(?<![А-Яа-яЁё])(?:[A-Z][A-Za-z]*-?\d*[A-Z]?/?-?)[АВСЕ](?![А-Яа-яЁё])", lambda m: m.group(0).translate(_LOOKALIKE), t)
    for rx, v in _LATIN:
        t = rx.sub(v, t)
    return t


# ---------- a title's parts ----------
_OUTCOME = re.compile(r"(?i)^\s*(?:(?:FAI?L+I?URE|SUCCESS(?:FUL)?|SCRUB(?:BED)?|LIVE|PARTIAL \w+|(?:DEORBIT )?ANOMALY)\s*:\s*|LIVE\s+(?=[A-Z]))+")
_NOTE = re.compile(r"(?i)^\s*\((?:отмена|перенос)\w*\)\s*")    # "(put off)", before the title proper
_AFTER = re.compile(r"(?i)\b(?:FAI?L+I?URE|FAILED|SUCCESS(?:FUL)?|ANOMALY)\b|авари[яи]|неудач|успех|успешн")
_VEH_START = re.compile(r"(?i)(?:SPACEX |ULA |ORBITAL(?: ATK)? |ARIANESPACE |INDIAN |JAXA |ROCKET LAB )?(?:F9|FH|FALCON|ELECTRON|ARIANE|ATLAS|VULCAN|DELTA|VEGA|LVM3|GSLV|PSLV|SSLV|KSLV|H3|H-?II|"
                        r"SOYUZ|PROTON|ANGARA|NEW GLENN|MINOTAUR|ANTARES|ALPHA|STARSHIP|FIREFLY|SPECTRUM|HANBIT|KAIROS|NURI|LONG MARCH|CZ-?\d)")
_SITE = re.compile(r"(?i)^(?:CCS?FS|VSFB|KSC|SLC|LC-|LC\b|Florida|Starbase|Tanegashima|SLP|Jiuquan|JSLC|Xichang|XSLC|Taiyuan|TSLC|"
                   r"Wenchang|WSLC|Hainan|HCSLS|Yellow Sea|YS\b|South China Sea|Plesetsk|GIK|Bai?ykonur|Vostochn\w*|Semnan|"
                   r"Alc[aâ]ntara|Sohae|Kourou|\? ?$)")
_MON = r"(?:jan|feb|mar|apr|apir|may|jun|jul|aug|sep|spt|oct|nov|dec)[a-z]*\.?"
_WHEN = re.compile(rf"(?i)\b(?:NET\b|TBD\b|ASAP\b|Q[1-4]\b|FY\d\d|early\b|late\b|mid\b)|\b\d{{1,2}}(?:\s*[-/]\s*\d{{1,2}})?[\s-]+{_MON}|"
                   rf"\b{_MON}\s*[?(]*\s*(?:\d|\?|-)|\b20[12]\d\b|\d{{1,2}}:\d\d|^\s*\d{{1,2}}\s*$|^UTC")


def split(title: str, forum: str) -> tuple[str, str]:
    """(payload words, vehicle words) of a thread's title, "" for a part it does not give."""
    t = _NOTE.sub("", _OUTCOME.sub("", latin(title)))
    if forum == NK:
        r = forum_nk.read_title(t)
        parts = [r.get("payload") or "", r.get("vehicle") or ""]
        if not names_vehicle(parts[1]) and names_vehicle(r.get("site") or ""):
            parts[1] = r["site"].split(" – ")[0] if names_vehicle(r["site"].split(" – ")[0]) else r["site"]    # the site written first
    else:
        t = t.replace("–", "-")
        sep = r"\s+:\s+|(?<=\w):\s+|\s+:(?=\S)" if re.search(r"\s:|:\s", t) and _VEH_START.match(t) else r"\s+-+\s*|(?<=[a-z\d])- |,\s(?=CZ-|[A-Z]{4}$|[A-Z]{4},)"
        parts = [p.strip() for p in re.split(sep, t) if p.strip()]
        if len(parts) == 1:
            parts = [p.strip() for p in re.split(r"\s{2,}", html.unescape(title)) if p.strip()]
        parts = parts[:1] + [p for p in parts[1:] if not _WHEN.search(p) or re.search(r"(?i)\b(?:Launch \d|NROL|VA\d|Starlink|Kosmos)", p)]
        if _VEH_START.match(parts[0]) and not re.match(r"(?i)soyuz MS", parts[0]):
            rest = [p for p in parts[1:] if not _SITE.match(p) and not re.match(r"(?i)^SLC|^VV\d+$|^C\d+$|^\(?Flight \d+\)?$", p)]
            parts = [rest[0] if rest else "", parts[0]]
        else:
            parts = [parts[0], parts[1] if len(parts) > 1 else ""]
    if not names_vehicle(parts[1]) and names_vehicle(parts[0]) and re.match(r"(?i)kosmos|soyuz", parts[0]):
        parts = [re.split(r"[-–]", parts[0])[0], parts[0]]    # "Космос- Союз-2 - Плесецк"
    return parts[0].strip(" ,;:"), parts[1].strip(" ,;:")


# ---------- the vehicle ----------
_NO_VEH = re.compile(r"(?i)^\W*$|неизв|новая рн|тв[её]рд|носитель|\bTBD\b|\bunknown\b")
_STARTS = re.compile(r"(?<![A-Za-z\d])[A-Za-z]")
FAMILY = {"Soyuz-2": ("Soyuz-2.1a", "Soyuz-2.1b", "Soyuz-2.1v"), "Epsilon": ("Epsilon 2PBS", "Epsilon PBS", "Epsilon 2CLPS"),
          "Astra Rocket 3": ("Astra Rocket 3.0", "Astra Rocket 3.1", "Astra Rocket 3.2", "Astra Rocket 3.3"),
          "Zenit": ("Zenit-3SLBF", "Zenit-2SB", "Zenit-3SL"), "OS-M": ("OS-M1",)}
SAME_VEHICLE = {"LM-11H": "LM-11", "LM-11HS": "LM-11", "LM-2F/G": "LM-2F", "HANBIT-NANO L": "Hanbit-Nano"}
_MORE = [(re.compile(p, re.I), v) for p, v in (
    (r"(?:GSX|Gushenxing)[\s-]*1\s*[SH]", "Ceres-1S"), (r"(?:GSX|Gushenxing)[\s-]*1", "Ceres-1"),
    (r"(?:GSX|Gushenxing)[\s-]*2", "Ceres-2"), (r"LJ[\s-]*1", "Lijian-1"), (r"LJ[\s-]*2", "Lijian-2"),
    (r"JL[\s-]*3(?!\d)", "Jielong-3"), (r"CZ[\s-]*44B", "LM-4B"), (r"CZ[\s-]*22C", "LM-2C"), (r"GSLV[\s-]*Mk\.?\s*(?:III|3)", "LVM3"), (r"H-?2B", "H-IIB"), (r"F9\b", "Falcon 9"), (r"FH\b", "Falcon Heavy"), (r"Soyuz-2\.1v", "Soyuz-2.1v"),
    (r"Soyuz-2(?![.\-\d])", "Soyuz-2"), (r"Soyuz-FG", "Soyuz-FG"),
    (r"Soyuz-ST-A", "Soyuz-ST-A Fregat"), (r"Soyuz-ST-B", "Soyuz-ST-B Fregat"), (r"LauncherOne", "LauncherOne"), (r"Rocket 3|Astra\b(?=.*LV)", "Astra Rocket 3"),
    (r"Zenit", "Zenit"), (r"Epsilon", "Epsilon"), (r"OS-M\b", "OS-M"), (r"Firefly Alpha", "Alpha"), (r"KSLV", "Nuri"), (r"Hanbit", "Hanbit-Nano"), (r"Pegasus", "Pegasus XL"),
    (r"Zhihang-1", "Zhihang-1"), (r"Vega-C", "Vega C"), (r"LVM3", "LVM3"), (r"Zuljanah", "Zoljanah"), (r"Antares", "Antares"), (r"Ghaem", "Qaem-100"),
    (r"Gravity", "Gravity-1"), (r"Shavit|Salman", "Shavit"), (r"Rokot", "Rokot"), (r"Simorgh", "Simorgh"), (r"Qased", "Qased"))]


def _one_vehicle(seg: str) -> str | None:
    for rx, v in _MORE:
        if rx.match(seg):
            return v
    for rx, out in P._V:
        m = rx.match(seg.upper())
        if m:
            return out(m) if callable(out) else out
    return None


def names_vehicle(text: str) -> list[str]:
    """The vehicles a title's words name, each once, in order."""
    out: list[str] = []
    text = re.sub(r"(CZ-\d[A-Z]?)/(\d[A-Z]?)\b", r"\1/CZ-\2", text)
    text = re.sub(r"(Kuaizhou-1A)/(11)\b", r"\1/Kuaizhou-\2", text)
    for m in _STARTS.finditer(text):
        v = _one_vehicle(text[m.start():])
        v = SAME_VEHICLE.get(v, v)
        if v and v not in out:
            out.append(v)
    return out


def vehicle_claim(words: str) -> dict:
    """{names, firm}: the vehicles named and how firmly. "Y?" is an unknown serial, not a doubt about the vehicle."""
    names = names_vehicle(words)
    if not names or _NO_VEH.search(words) and not names:
        return {"names": [], "firm": NONE}
    doubt = re.search(r"\?", re.sub(r"(?i)\(?\b[HF]?Y\s?-?\?\)?|/\?", "", words))
    return {"names": names, "firm": GUESSED if doubt or len(names) > 1 else STATED}


def vehicle_right(names: list[str], flown: str | None) -> bool:
    f = SAME_VEHICLE.get(flown, flown)
    return any(f == n or f in FAMILY.get(n, ()) for n in names)


# ---------- the payload ----------
_COUNT = r"(?:\d+\s*[xх×]?|[xх×]\s*\d+|пять|группа(?: связных)?|несколько)"
_NAMELESS = re.compile(
    r"(?i)^(?:[\W_]*$|unknown (?:SC|payload|sat\w*)$|неиз\w*\.?\s*(?:м?ка|пн|.*)?\W*(?:[xх]\s*\d+)?$|TBA$|TBD$|unk\w*$|\(?г[вм]м.*$|имитатор пн$|sats?\b.*$|satellites?$|"
    rf"{_COUNT}\s*(?:sats?|satellites|ка|мка|спутник\w*)\W*$|(?:ка|мка|спутники?)\s*(?:[xх×]?\s*\d+)?\W*$|GTO-1$|payload$|"
    r"экспериментальный аппарат|xxx|китайская космическая станция|ничего не известно|хрен знает.*|а кто это.*|запуски.*|ежегодник.*|зоопарк.*|первый пуск.*|экспериментальный носитель|"
    r"первый испытательный.*|5x satellites|updates$|rocket lab launch schedule|северная корея.*)")
_QUOTED = re.compile(r"[\"“”«][^\"“”»]{2,40}[\"“”»]\s*:?\s*")
_GENERIC = {"sats", "sat", "and", "the", "others", "other", "with", "group", "jishu", "shiyan", "weixing", "digui", "jigui",
            "xingwang", "commercial", "rideshare", "cubesats", "попутчики", "попутчиков", "группа", "еще", "gto-1", "launch",
            "flight", "updates", "discussion", "project", "satellite", "prototype", "quick", "response", "constellation", "спутник"}


def payload_claim(words: str) -> dict:
    """{firm, name, series, programmes}: what the title says the launch carries. `series`: the programmes named that are
    a series of their own; `programmes`: those and the headings; `name`: the words as given, "" when nothing is named."""
    w = _OUTCOME.sub("", words).strip()
    bare = _QUOTED.sub("", w).strip(" ,:")
    if bare and not tokens(bare) and re.match(r"(?i)с попутчик|& others|and others", bare):
        bare = w    # the quoted name is the payload, not the flight's nickname
    if _NAMELESS.match(bare):
        return {"firm": NONE, "name": "", "series": [], "programmes": []}
    # "x18", "(x5)" and "х 6" are counts; read_title's own words around a series stay.
    progs = P.programmes(re.sub(r"(?i)\bAS-?0\d", "", bare))[0]
    progs = _more_programmes(bare, progs)
    if not progs and names_vehicle(bare) and _one_vehicle(re.sub(r"^\W+", "", bare)):
        return {"firm": NONE, "name": "", "series": [], "programmes": []}    # a maiden flight's thread names the rocket
    doubt = re.search(r"\?", re.sub(r"(?i)\([^()]*\bк[аa]\?\)|№\s*\?|x\?|G0\?", "", bare))
    return {"firm": GUESSED if doubt else STATED, "name": bare, "series": [p for p in progs if p not in repeats.HEADINGS],
            "programmes": progs}


_EXTRA = [(re.compile(p, re.I), v) for p, v in (   # spellings only the forums use
    (r"\bTJS?W\b|\bTongxin Jishu", "TJS"), (r"\bWHJS\b|\bWH Jishu|\bXW Jishu|\bG60\b.*\bQianfan|\bXingwang|\bWHJSW", "Guowang (SatNet)"),
    (r"\bYaohan", "Yaogan"), (r"\bWHGW", "Satellite internet (GEO)"), (r"high-orbit (?:internet|satellite)|internet high-orbit", "Satellite internet (GEO)"),
    (r"\bGaojing", "SuperView"), (r"\bKechongfu", "Reusable spacecraft (CSSHQ)"),
    (r"\bTianwang-0", "Zhihui Tianwang"), (r"\bSoyuz MS", "Soyuz MS"), (r"\bJili\b|\bGeely", "Chinese commercial"),
    (r"\bHongtu", "Chinese commercial"), (r"\bKosmos", "Kosmos (Russian military)"), (r"\bKuiper|\bAmazon Leo", "Amazon Leo (Kuiper)"),
    (r"\bBureau 1440|\bRassvet", "Rassvet"), (r"\bEscaPADE", "Science (other)"), (r"\bStarpool|\bXingchi", "Chinese commercial"),
    (r"\bDEAR-\d|\bDier", "Chinese technology"), (r"Китайский", "Reusable spacecraft (CSSHQ)"))]


def _more_programmes(text: str, progs: list[str]) -> list[str]:
    out = list(progs)
    for rx, v in _EXTRA:
        if rx.search(text) and v not in out:
            out.append(v)
    if "Qianfan" in out and "Guowang (SatNet)" in out and not re.search(r"(?i)guowang|xingwang|WHJS", text):
        out.remove("Guowang (SatNet)")    # "digui" (low orbit) is in both constellations' names
    if "TJS" in out and "Shiyan" in out and not re.search(r"(?i)(?<!jishu )shiyan[\s-]?\d", text):
        out.remove("Shiyan")
    return out


def tokens(text: str | None) -> set[str]:
    """The words of a name that can tell it from another: three letters or more, or letters with a number."""
    t = latin(text).lower()
    t = re.sub(r"(?<=[a-z])[\s-](?=\d)", "-", t)
    return {w for w in re.findall(r"[a-zа-яё]+(?:-?\d+[a-z]?)?", t) if (len(w) > 3 or re.search(r"\d", w) and len(w) > 2)
            and w not in _GENERIC}


def truth_words(rec: dict) -> str:
    p = rec.get("payloads") or {}
    return " ; ".join(str(x) for x in [rec.get("flight"), rec.get("payload"), *(p.get("names") or [])] if x)


def payload_right(claim: dict, rec: dict) -> bool | None:
    """Did the launch carry what was claimed? A series claim: one of the launch's programmes is the series. Another
    name: a word of it stands in the launch's own names. None when GCAT does not say what flew or the claim names
    neither (those are settled by hand, tools/backtest_claims.py)."""
    if not payloads.known(rec):
        return None
    if claim["series"]:
        return bool(set(claim["series"]) & set(rec.get("programmes") or []))
    return True if tokens(claim["name"]) & tokens(truth_words(rec)) else None


# ---------- time ----------
def _t(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def _stated_day(title: str, forum: str) -> str | None:
    if forum == NK:
        r = forum_nk.read_title(title)
        return r["net_utc"][:10] if r.get("net_precision") in ("minute", "second") else r.get("date")
    return forums.read_title(title)["date"]


_WINDOW = re.compile(r"(?i)\bмежду\b|\bпосле\b|\bоколо\b|~\s?\d{1,2}:|\bNET\b|\bTBD\b|\b(?:early|late|mid) 20")


def timeline(titles: list[dict], liftoff: str, forum: str) -> list[dict]:
    """The titles that stood before lift-off, oldest first: [{title, at, proof}]. `titles`: {title, at (the first reply
    that shows it, None when only a copy of the page does), captured}, oldest first. `at` in the answer is the time of
    that first reply, or of the copy; exact for "dated" and "captured" (EXACT), else the earliest it can have been."""
    t0 = _t(liftoff)
    xs = [x for x in titles if x.get("title")]
    out = []
    for i, x in enumerate(xs):
        if _AFTER.search(x["title"]) and not re.match(r"(?i)\s*SCRUB", x["title"]):
            continue      # it tells how the launch went, or an attempt before it: not a claim to score
        shown, copy = _t(x.get("at")), _t(x.get("captured"))
        if shown is None:
            if copy and copy < t0:
                out.append({"title": x["title"], "at": copy, "proof": "captured"})
            continue
        if shown >= t0 or _written_later(xs, i, t0, forum):
            continue
        if copy and copy < t0:
            out.append({"title": x["title"], "at": shown, "proof": "captured"})
            continue
        if any(y.get("at") and _t(y["at"]) < shown for y in xs[:i]):
            out.append({"title": x["title"], "at": shown, "proof": "dated"})
            continue
        nxt = next((_t(y["at"]) for y in xs[i + 1:] if y.get("at") and y["title"] != x["title"]), None)
        day = _stated_day(x["title"], forum)
        if nxt and nxt < t0:
            out.append({"title": x["title"], "at": shown, "proof": "followed"})
        elif day and abs((datetime.fromisoformat(day + "T12:00:00+00:00") - t0)) > timedelta(hours=36):
            out.append({"title": x["title"], "at": shown, "proof": "other day"})
        elif _WINDOW.search(x["title"]):
            out.append({"title": x["title"], "at": shown, "proof": "window"})
    return out


EXACT = ("dated", "captured")


def _minute(title: str, forum: str) -> str | None:
    """The UTC minute a title states ("2025-11-19T04:01"), None for a window or a day."""
    if _WINDOW.search(title):
        return None
    if forum == NK:
        r = forum_nk.read_title(title)
        return r["net_utc"][:16] if r.get("net_precision") in ("minute", "second") else None
    r = forums.read_title(title)
    return f"{r['date']}T{r['time']}" if r["date"] and r["time"] else None


def _written_later(xs: list[dict], i: int, t0: datetime, forum: str) -> bool:
    """A reply before lift-off can show a title written after it, where its author edited the post or two threads were
    joined. Two signs: the same title comes back after lift-off with another between, or it gives the very minute of
    lift-off a day or more ahead while a later title, still before lift-off, gives another time."""
    x, shown = xs[i], _t(xs[i]["at"])
    later = [y for y in xs[i + 1:] if y.get("at")]
    back = next((k for k, y in enumerate(later) if y["title"] == x["title"] and _t(y["at"]) >= t0), None)
    if back is not None and any(y["title"] != x["title"] for y in later[:back]):
        return True
    said = _minute(x["title"], forum)
    if not said or t0 - shown < timedelta(days=1) or abs(_t(said + ":00Z") - t0) > timedelta(minutes=1):
        return False
    return any(_t(y["at"]) < t0 and _minute(y["title"], forum) != said for y in later)


def threads(nsf: dict | None, nk: dict | None, records: list[dict]) -> list[dict]:
    """The launch threads of both forums tied to a flown launch: {forum, thread, url, launch, titles}."""
    by_id = {r["id"]: r for r in records}
    by_gcat = {r["gcat"]: r for r in records if r.get("gcat")}
    out = []
    for t in (nsf or {}).get("threads") or []:
        j = t.get("joins")
        r = by_id.get(j["id"]) if j else None
        if r and r.get("status") == "launched":
            out.append({"forum": NSF, "thread": t["thread"], "url": t["url"], "launch": r, "titles": [
                {"title": x["title"], "at": x["from_utc"] if x["basis"] == "source" else None, "captured": x["captured_utc"]}
                for x in t["titles"]]})
    for t in (nk or {}).get("threads") or []:
        r = by_gcat.get(t.get("gcat"))
        if r and r.get("status") == "launched":
            # A thread whose replies show one title does not date it: a rename can be shown on every reply
            # (forum_nk.SUBJECTS_FROM). Only the archived copy can then show that the title stood before lift-off.
            one = len({x["title"] for x in t["titles"]}) < 2
            out.append({"forum": NK, "thread": t["topic"], "url": t["url"], "launch": r, "titles": [
                {"title": x["title"], "at": None if one else x["first_reply_utc"], "captured": t["captured_utc"]}
                for x in t["titles"]]})
    return out


def read(thread: dict) -> list[dict]:
    """A thread's claims: one row per title that stood before lift-off, with its two claims."""
    rec, rows = thread["launch"], []
    for x in timeline(thread["titles"], rec["time"], thread["forum"]):
        pay, veh = split(x["title"], thread["forum"])
        lead = (_t(rec["time"]) - x["at"]).total_seconds() / 86400
        rows.append({"forum": thread["forum"], "thread": thread["thread"], "url": thread["url"], "launch": rec["id"], "title": x["title"],
                     "proof": x["proof"], "exact": x["proof"] in EXACT, "lead": lead, "vehicle": vehicle_claim(veh), "payload": payload_claim(pay)})
    return rows


def standing(rows: list[dict], days: float = 0.0) -> dict | None:
    """The title that stood `days` before lift-off: the last of a thread's rows at least that old."""
    ok = [r for r in rows if r["lead"] >= days]
    return min(ok, key=lambda r: r["lead"]) if ok else None
