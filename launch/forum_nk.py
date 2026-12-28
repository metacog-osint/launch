"""The Novosti Kosmonavtiki forum (forum.novosti-kosmonavtiki.ru), read from archive.org copies only.

The forum keeps one thread per launch, worldwide, listed in a yearly index thread ("Запуски 2026 года"). A thread's
title reads "payload – vehicle – site pad – DD.MM.YYYY HH:MM ZONE" and is rewritten as the date moves. Before a
launch, members often paste the closure notices (NOTAMs, NAVAREA and ПРИП coastal warnings) in full.

What this reader keeps, per thread, from page 1 of the latest archived copy (SMF 2.1 pages):
- the title, read into payload, vehicle, site, date, time and zone;
- each post's id and forum time (and the time of an edit the page shows), converted to UTC;
- the title as it stood at each reply: SMF shows every reply under the subject the thread had when it was written, so
  a run of replies under one title dates that title (no later than its first reply), and a change of date in the
  title is a slip. This holds only for replies written from `SUBJECTS_FROM` on (older replies all show the thread's
  final title), and only in a thread whose replies show two titles or more: some renames are applied to every
  reply, and a thread showing one title throughout cannot be told from one renamed that way;
- the notice numbers each post's own words carry (quotes of earlier posts removed), the dates it states, its links,
  and whether it uses a slip, scrub or cancellation word, with the reason class those words point at.
Post text, member names and avatars are never kept: only the facts above leave the page.

Board time: Moscow, UTC+3 (the forum's default zone, which an archive crawler sees as a guest; checked against the
clock on 10 Dec 2026). "Сегодня" and "Вчера" times are read against the capture's date in Moscow time.

`build(pages, launches, captured)` turns parsed threads into `history/forums_nk.json` (facts, the join to GCAT, and
the coverage and lead-time numbers) and the report records for `history/reports/nk-wayback.json` (schema
`reports/2`). A report never sets a join: the join lives in forums_nk.json only.

Standard-library Python only. Usage (raw captures live outside the repo):
    python -m launch.forum_nk build --raw DIR [--nms nms-closures.json]   # history/forums_nk.json, DIR/nk-records.json
    python tools/launch.py reports add DIR/nk-records.json --name nk-wayback
"""
from __future__ import annotations

import argparse
import functools
import gzip
import html
import json
import re
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import forums

SOURCE = "novosti-kosmonavtiki"
PREFIX = "nk"
RUN = "nk-wayback"
PUBLISHER = "Novosti Kosmonavtiki forum"
HOST = "https://forum.novosti-kosmonavtiki.ru"
BOARD_OFFSET = timedelta(hours=3)   # Moscow
MSK = timezone(BOARD_OFFSET)
UTC = timezone.utc
# Replies written before this time do not keep the title of their day: each shows the thread's final title (a reply
# of 2006 under a title giving a 2020 launch time to the second). Measured on 1,163 archived threads, 21 Dec 2026:
# of 1,597 title changes seen between replies, 1,589 fall on or after this reply, the first of the unbroken run;
# the 8 earlier ones are single odd replies. So a reply's subject dates a title only from here on, and a first
# post edited before it gives its thread's title no time either.
# A thread whose replies all show one title is not dated by them: where the replies show a change of title, a time
# given to the minute first appears a median 3 days before it (318 titles, 97 in 100 within 58 days); where they
# show one title only, a median 53 days before (34 titles, 10 of them over 120 days), which is a later rename shown
# on every reply, not a launch time known months ahead.
SUBJECTS_FROM = "2020-06-10T19:12:13Z"

# ---- notices, dates and words ---------------------------------------------------------------------------------
# An ICAO NOTAM number: a series letter (Latin, or the Cyrillic letters Russian domestic NOTAMs use), four digits,
# a two-digit year. Then navigational warnings: NAVAREA / НАВАРЕА with the area, the Russian coastal ПРИП and КОРОТ
# warnings with the station, HYDROPAC, HYDROARC, HYDROLANT.
N_NOTAM = re.compile(r"(?<![A-Za-zА-Яа-яЁё0-9/])([A-ZА-ЯЁ]\d{4}/\d{2})(?![\d/])")
N_NAV = re.compile(r"(?i)\b(NAVAREA|НАВАРЕА)\s+([IVX]{1,5}|\d{1,3})\s*[-–]?\s*(\d{1,4}/\d{2,4})(?![\d/])")
N_PRIP = re.compile(r"(?i)\b(ПРИП|КОРОТ|PRIP)\s+([А-ЯЁA-Z][А-ЯЁA-Z\-]{2,20})\s+(\d{1,4}/\d{2,4})(?![\d/])")
N_HYDRO = re.compile(r"(?i)\b(HYDROLANT|HYDROPAC|HYDROARC)\s+(\d{1,4}/\d{2,4})(?![\d/])")

_NOT = r"(?<!не )(?<!не)"
W_SLIP = re.compile(_NOT + r"(перен[её]с[её]?н|перенесли|перенос(?:ит|ят|ится|а|у)?\b|отлож(?:ен|или|ат|ить)|"
                    r"сдвину(?:т|ли|лся)|сдвиг\w*|задерж\w*|delay(?:ed)?|postpon\w*|slip(?:ped|s)?\b|推迟|延期)",
                    re.I)
W_SCRUB = re.compile(_NOT + r"(отбой|прекращ\w* (?:подготовк\w*|пуска|старта)|автоматическ\w* (?:отмен|прекращ)\w*|"
                     r"аварийн\w* (?:отмен|прекращ)\w*|сход\w* с (?:циклограмм|автомат)\w*|scrub\w*|abort\w*)", re.I)
W_CANCEL = re.compile(_NOT + r"(пуск\w* отмен[её]н|отменили пуск|отмена пуска|cancel+ed)", re.I)
REASONS = (   # the first class whose words a slip, scrub or cancellation post uses
    ("weather", re.compile(r"(погод|метео|ветр|ветер|гроз|облачн|туман|шторм|тайфун|weather|wind)", re.I)),
    ("ground", re.compile(r"(наземн\w* оборуд|стартов\w* комплекс|стартов\w* оборуд|заправ|кабель-мачт|"
                          r"ground equipment)", re.I)),
    ("payload", re.compile(r"(по (?:КА|спутнику|аппарату)|готовност\w* (?:КА|спутник|аппарат)|полезн\w* нагрузк)",
                           re.I)),
    ("vehicle", re.compile(r"(замечани|неисправн|нештатн|техническ|двигател|датчик|клапан|утечк|ступен|"
                           r"телеметр|engine|valve|leak|sensor)", re.I)),
    ("range", re.compile(r"(трасс\w* полёт|трасс\w* полет|районы? падения|поля падения)", re.I)),
    ("regulatory", re.compile(r"(госкомисси|разрешени|лиценз)", re.I)),
)
_MONTHS = {"январ": 1, "феврал": 2, "март": 3, "апрел": 4, "ма": 5, "июн": 6, "июл": 7, "август": 8, "сентябр": 9,
           "октябр": 10, "ноябр": 11, "декабр": 12}
D_NUM = re.compile(r"(?<![\d.])(\d{1,2})\.(\d{2})(?:\.(\d{4}|\d{2}))?(?![\d.])")
D_WORD = re.compile(r"(?i)(?<!\d)(\d{1,2})\s+(январ[яь]|феврал[яь]|марта?|апрел[яь]|ма[яй]|июн[яь]|июл[яь]|"
                    r"августа?|сентябр[яь]|октябр[яь]|ноябр[яь]|декабр[яь])(?:\s+(\d{4}))?")


def notices(text: str) -> list[str]:
    """Notice numbers in a text, as written (spacing normalised), each once, in order."""
    found = [(m.start(), m.group(1)) for m in N_NOTAM.finditer(text)]
    found += [(m.start(), f"{m.group(1).upper()} {m.group(2).upper()} {m.group(3)}") for m in N_NAV.finditer(text)]
    found += [(m.start(), f"{m.group(1).upper()} {m.group(2).upper()} {m.group(3)}") for m in N_PRIP.finditer(text)]
    found += [(m.start(), f"{m.group(1).upper()} {m.group(2)}") for m in N_HYDRO.finditer(text)]
    out: list[str] = []
    for _, n in sorted(found):
        if n not in out:
            out.append(n)
    return out


def _month_no(word: str) -> int:
    w = word.lower()
    for stem, n in sorted(_MONTHS.items(), key=lambda kv: -len(kv[0])):
        if w.startswith(stem):
            return n
    raise KeyError(word)


def stated_dates(text: str, near: datetime) -> list[str]:
    """Calendar dates a text states (DD.MM[.YYYY] or "15 сентября [2026]"), as YYYY-MM-DD, each once, in order.
    A date with no year takes the year that puts it nearest `near`; only dates within a year of `near` are kept."""
    found = []
    for m in D_NUM.finditer(text):
        found.append((m.start(), int(m.group(1)), int(m.group(2)), m.group(3)))
    for m in D_WORD.finditer(text):
        try:
            found.append((m.start(), int(m.group(1)), _month_no(m.group(2)), m.group(3)))
        except KeyError:
            continue
    out: list[str] = []
    for _, d, mo, y in sorted(found):
        cands = []
        years = [int(y) + (2000 if len(y) == 2 else 0)] if y else [near.year - 1, near.year, near.year + 1]
        for yy in years:
            try:
                cands.append(datetime(yy, mo, d, tzinfo=UTC))
            except ValueError:
                continue
        if not cands:
            continue
        dt = min(cands, key=lambda c: abs((c - near).total_seconds()))
        if abs((dt - near).days) > 366:
            continue
        s = dt.strftime("%Y-%m-%d")
        if s not in out:
            out.append(s)
    return out


def carries(text: str, at: datetime | None = None) -> dict:
    """What a post's own words carry: notice numbers; slip, scrub or cancellation words with the reason class they
    point at and the dates the post states. Empty when none. The text itself is never returned."""
    out: dict = {}
    ns = notices(text)
    if ns:
        out["notices"] = ns
    flags = [k for k, rx in (("slip", W_SLIP), ("scrub", W_SCRUB), ("cancellation", W_CANCEL)) if rx.search(text)]
    if flags:
        out["words"] = flags
        out["reason_kind"] = next((k for k, rx in REASONS if rx.search(text)), "not_stated")
        if at is not None:
            ds = stated_dates(text, at)
            if ds:
                out["dates"] = ds[:4]
    return out


# ---- times ----------------------------------------------------------------------------------------------------
T_FULL = re.compile(r"(\d{2})\.(\d{2})\.(\d{4}),?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?")
T_REL = re.compile(r"(?i)(Сегодня|Вчера|Today|Yesterday)\D{0,6}(\d{1,2}):(\d{2})(?::(\d{2}))?")


def board_time(s: str, captured: datetime | None = None) -> datetime | None:
    """A forum time as shown ("19.06.2025 17:34:21", "Сегодня в 10:05:00") to UTC. Relative days need `captured`."""
    s = html.unescape(s or "")
    m = T_FULL.search(s)
    if m:
        d, mo, y, h, mi, sec = m.groups()
        try:
            local = datetime(int(y), int(mo), int(d), int(h), int(mi), int(sec or 0), tzinfo=MSK)
        except ValueError:
            return None
        return local.astimezone(UTC)
    m = T_REL.search(s)
    if m and captured is not None:
        day = captured.astimezone(MSK).date()
        if m.group(1).lower() in ("вчера", "yesterday"):
            day -= timedelta(days=1)
        local = datetime(day.year, day.month, day.day, int(m.group(2)), int(m.group(3)), int(m.group(4) or 0),
                         tzinfo=MSK)
        return local.astimezone(UTC)
    return None


def iso(t: datetime | None) -> str | None:
    return t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


def ts_utc(ts: str) -> datetime:
    return datetime.strptime(ts[:14], "%Y%m%d%H%M%S").replace(tzinfo=UTC)


# ---- titles ---------------------------------------------------------------------------------------------------
ZONES = {"UTC": 0, "UT": 0, "GMT": 0, "ВСВ": 0, "Z": 0, "ДМВ": 3, "МСК": 3, "MSK": 3, "МОСК": 3, "ПЕК": 8, "BJT": 8,
         "JST": 9, "ЯПОН": 9, "IST": 5.5, "KST": 9}
T_DATE = re.compile(r"(\d{1,2}|[xхXХ?]{1,2})\.(\d{1,2})\.(\d{4})(?:\s*(?:г\.?)?\s*,?\s*[~≈]?\s*(?:около\s+)?(\d{1,2})[:.]"
                    r"(\d{2})(?:[:.](\d{2}))?(?:\s*([A-Za-zА-Яа-яЁё]{1,6}))?)?")
T_MONTH = re.compile(r"(?i)\b(январ\w*|феврал\w*|март\w*|апрел\w*|ма[йя]\w*|июн\w*|июл\w*|август\w*|сентябр\w*|"
                     r"октябр\w*|ноябр\w*|декабр\w*)\s+(\d{4})")
T_DAYWORD = re.compile(r"(?i)(?<!\d)(\d{1,2})(?:\s*[-–]\s*\d{1,2})?\s+(январ\w*|феврал\w*|март\w*|апрел\w*|ма[йя]\w*|июн\w*|"
                       r"июл\w*|август\w*|сентябр\w*|октябр\w*|ноябр\w*|декабр\w*)\s+(\d{4})")
T_WHEN = re.compile(r"(?i)(\d{1,2}|[xхXХ?]{1,2})\.(\d{1,2}|\?\?)\.?\s*(\d{4})|^\s*(?:\?+\.)*\d{4}\s*$|^\s*\?+\.\d{4}|"
                    r"^\s*(?:весна|лето|осень|зима|начало|конец|середина|NET|I+\s*кв|\d\s*кв)\b|" + T_MONTH.pattern[4:])
DASH = re.compile(r"\s*(?:\s[–—-]{1,2}\s*|\s*[–—]{1,2}\s|\s--\s?|--)\s*")


def read_title(title: str) -> dict:
    """A launch thread's title read into parts: payload, vehicle, site (as written), the date (YYYY-MM-DD, local to
    the zone named), the time and zone when given, and `net_utc` with its precision (`month` for a title that names
    only the month). Unknown parts are absent. A title with a range of dates is read at its last date."""
    t = html.unescape(title or "").strip()
    out: dict = {}
    parts = [p.strip() for p in DASH.split(t) if p.strip()]
    first_when = next((i for i, p in enumerate(parts) if i > 0 and T_WHEN.search(p)), len(parts))
    head = parts[:first_when]
    if head:
        out["payload"] = head[0]
    if len(head) >= 2:
        out["vehicle"] = head[1]
    if len(head) >= 3:
        out["site"] = " – ".join(head[2:])
    when = " – ".join(parts[first_when:])
    m = None
    for m in T_DATE.finditer(when):
        pass   # the last date in the title is the launch date
    if not m:
        dw = None
        for dw in T_DAYWORD.finditer(when):
            pass
        if dw:
            try:
                day = datetime(int(dw.group(3)), _month_no(dw.group(2)), int(dw.group(1)))
            except (KeyError, ValueError):
                day = None
            if day:
                out["date"] = day.strftime("%Y-%m-%d")
                out["net_utc"] = out["date"] + "T00:00:00Z"
                out["net_precision"] = "day"
                return out
        mm = None
        for mm in T_MONTH.finditer(when):
            pass
        if mm:
            try:
                mo = _month_no(mm.group(1))
            except KeyError:
                return out
            out["month"] = f"{int(mm.group(2)):04d}-{mo:02d}"
            out["net_utc"] = out["month"] + "-01T00:00:00Z"
            out["net_precision"] = "month"
        return out
    d, mo, y, hh, mi, ss, zone = m.groups()
    try:
        if d.isdigit():
            day = datetime(int(y), int(mo), int(d))
            out["date"] = day.strftime("%Y-%m-%d")
        else:
            out["month"] = f"{int(y):04d}-{int(mo):02d}"
            out["net_precision"] = "month"
            out["net_utc"] = f"{int(y):04d}-{int(mo):02d}-01T00:00:00Z"
            return out
    except ValueError:
        return out
    off = ZONES.get((zone or "").upper())
    if hh is not None and off is not None:
        try:
            local = datetime(int(y), int(mo), int(d), int(hh), int(mi), int(ss or 0))
        except ValueError:
            local = None
        if local is not None:
            out["time"] = f"{int(hh):02d}:{int(mi):02d}" + (f":{int(ss):02d}" if ss else "")
            out["zone"] = zone.upper()
            u = local - timedelta(hours=off)
            out["net_utc"] = u.strftime("%Y-%m-%dT%H:%M:%SZ")
            out["net_precision"] = "second" if ss else "minute"
            return out
    if hh is not None and zone is None:
        out["time"] = f"{int(hh):02d}:{int(mi):02d}"   # zone not named: the date stands, the time is not converted
    out["net_utc"] = f"{out['date']}T00:00:00Z"
    out["net_precision"] = "day"
    return out


# ---- pages ----------------------------------------------------------------------------------------------------
P_POST = re.compile(r'<div class="windowbg[^"]*" id="msg(\d+)">(.*?)(?=<div class="windowbg[^"]*" id="msg\d+">|'
                    r'<div class="pagesection|\Z)', re.S)
P_SUBJECT = re.compile(r'id="subject_\d+"[^>]*>\s*<a[^>]*>(.*?)</a>', re.S)
P_TIME = re.compile(r'<div class="postinfo">.*?<a[^>]*class="smalltext"[^>]*>(.*?)</a>', re.S)
P_EDIT = re.compile(r'id="modified_\d+"[^>]*>(.*?)</span>\s*</div>', re.S)
P_BODY = re.compile(r'<div class="inner"[^>]*id="msg_\d+"[^>]*>(.*?)</div>\s*</div><!-- \.post -->', re.S)
P_TOP = re.compile(r'id="top_subject"[^>]*>(.*?)</span>', re.S)
P_TOPIC = re.compile(r"[?&;]topic=(\d+)")
P_PAGES = re.compile(r'class="nav_page"[^>]*>(\d+)</a>')
P_HREF = re.compile(r'<a\b[^>]*href="([^"]+)"', re.I)
P_QUOTE = re.compile(r'<blockquote\b[^>]*>(?:(?!<blockquote\b).)*?</blockquote>', re.S)


def _text(fragment: str) -> str:
    s = re.sub(r"<br\s*/?>", "\n", fragment or "", flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"[ \t]+", " ", html.unescape(s)).strip()


def _own(body: str) -> str:
    """A post's own words: quotes of earlier forum posts removed (a quote whose citation links a forum message);
    quotes of an agency or outlet release are kept, since the member posted them."""
    prev = None
    while prev != body:
        prev = body
        body = P_QUOTE.sub(lambda m: "" if re.search(r"<cite>.*?(?:msg=|topic=)\d+", m.group(0), re.S) else
                           m.group(0).replace("<blockquote", "<bq").replace("</blockquote>", "</bq>"), body)
    return body


def _links(body: str) -> list[str]:
    """External links a post gives (not the forum's own pages, images or member profiles), each once."""
    out: list[str] = []
    for u in P_HREF.findall(body):
        u = html.unescape(u)
        if "novosti-kosmonavtiki.ru" in u or not u.startswith("http") or re.search(r"\.(jpe?g|png|gif|webp)$", u, re.I):
            continue
        if u not in out:
            out.append(u)
    return out[:10]


def parse_thread(page: str, captured: datetime | None = None) -> dict | None:
    """One archived thread page: topic, title, page count, and each post's facts. None when it is not a thread."""
    top = P_TOP.search(page)
    posts = []
    for m in P_POST.finditer(page):
        msg, chunk = m.group(1), m.group(2)
        sub = P_SUBJECT.search(chunk)
        tm = P_TIME.search(chunk)
        ed = P_EDIT.search(chunk)
        body = P_BODY.search(chunk)
        b = _own(body.group(1)) if body else ""
        posted = board_time(_text(tm.group(1)), captured) if tm else None
        edited = board_time(_text(ed.group(1)), captured) if ed and re.search(r"\d", _text(ed.group(1))) else None
        own = _text(b)
        p = {"msg": msg, "posted_utc": iso(posted), "edited_utc": iso(edited),
             "subject": re.sub(r"^Re:\s*", "", _text(sub.group(1))) if sub else None}
        c = carries(own, posted)
        if c:
            p["carries"] = c
        ln = _links(b)
        if ln:
            p["links"] = ln
        posts.append(p)
    if not top and not posts:
        return None
    topic = None
    for u in P_HREF.findall(page[:40000]):
        mt = P_TOPIC.search(html.unescape(u))
        if mt:
            topic = mt.group(1)
            break
    pages = [int(x) for x in P_PAGES.findall(page)]
    return {"topic": topic, "title": _text(top.group(1)) if top else (posts[0]["subject"] if posts else None),
            "pages": max(pages + [1]), "posts": posts}


def title_history(posts: list[dict]) -> list[dict]:
    """The thread's titles in the order replies show them, each with the first reply that shows it. The first post
    shows the current title (edited in place), so it is left out; one reply showing an older title between two runs
    of the newer one (A, B, A, B) is dropped as a moved or odd post. Replies written before `SUBJECTS_FROM` show the
    final title whatever stood then, so they are left out too."""
    seq = [(p["subject"], p["msg"], p["posted_utc"]) for p in posts[1:]
           if p.get("subject") and p.get("posted_utc") and p["posted_utc"] >= SUBJECTS_FROM]
    runs: list[list] = []
    for s, msg, at in seq:
        if runs and runs[-1][0] == s:
            runs[-1][3] += 1
        else:
            runs.append([s, msg, at, 1])
    keep: list[dict] = []
    for i, r in enumerate(runs):
        older = {k["title"] for k in keep[:-1]}
        if r[3] == 1 and r[0] in older and i + 1 < len(runs) and keep and runs[i + 1][0] == keep[-1]["title"]:
            continue   # one reply showing an older title between two runs of the newer one
        if keep and keep[-1]["title"] == r[0]:
            continue
        keep.append({"title": r[0], "msg": r[1], "first_utc": r[2]})
    return keep


# ---- join to GCAT ---------------------------------------------------------------------------------------------
SITES = (("байконур", "GIK-5"), ("плесецк", "GIK-1"), ("восточн", "VOST"), ("цзюцюань", "JQ"), ("сичан", "XSC"),
         ("тайюань", "TYSC"), ("вэньчан", "WEN"), ("хайнан", "HCSLS"), ("жёлт", "HHAI"), ("желт", "HHAI"),
         ("янцзян", "YJ"), ("восточно-китай", "ECS"), ("куру", "CSG"), ("шрихарикот", "SHAR"),
         ("танэгасим", "TNSC"), ("танегасим", "TNSC"), ("утиноур", "USC"), ("кии", "KII"), ("семнан", "SEM"),
         ("шахруд", "SHAHR"), ("наро", "NARO"), ("сохэ", "SOHAE"), ("тонхэ", "SOHAE"), ("пальмахим", "PALB"),
         ("андёй", "AND"), ("андей", "AND"), ("чеджу", "JEJU"), ("алкантар", "ALCA"), ("махиа", "MAHIA"),
         ("ясный", "YASNY"), ("домбаров", "YASNY"), ("капустин", "GTsP-4"), ("морской старт", "SEA"),
         ("andøya", "AND"), ("andoya", "AND"), ("kourou", "CSG"), ("shahroud", "SHAHR"), ("semnan", "SEM"))
SAME_SITE = {"WEN": {"WEN", "HCSLS"}, "HCSLS": {"WEN", "HCSLS"}, "SHAR": {"SHAR", "SDSC"}, "SDSC": {"SHAR", "SDSC"},
             "HHAI": {"HHAI", "YJ", "ECS"}, "YJ": {"HHAI", "YJ"}, "ECS": {"HHAI", "ECS"},
             "SEA": {"HHAI", "YJ", "ECS"}}


def site_code(site: str | None) -> str | None:
    s = (site or "").lower()
    for stem, code in SITES:
        if stem in s:
            return code
    return None


@functools.lru_cache(maxsize=None)
def _t(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def join(t: dict, launches: list[dict]) -> tuple[dict | None, str | None]:
    """The GCAT launch a read title names, and how: `timed` (within 3 h of the title's UTC time, at the same site
    when the title names one), `dated` (the only launch from that site on the title's date, or the day before for a
    zone east of UTC). None when nothing or more than one launch fits."""
    code = site_code(t.get("site")) or site_code(t.get("vehicle"))
    ok = SAME_SITE.get(code, {code}) if code else None
    if t.get("net_utc") and t.get("net_precision") in ("minute", "second"):
        at = _t(t["net_utc"])
        c = [x for x in launches if x.get("time") and abs((_t(x["time"]) - at).total_seconds()) <= 3 * 3600
             and (ok is None or x.get("site_code") in ok)]
        if len(c) > 1:
            c = [min(c, key=lambda x: abs((_t(x["time"]) - at).total_seconds()))]
        if len(c) == 1:
            return c[0], "timed"
    if t.get("date") and ok:
        d = datetime.strptime(t["date"], "%Y-%m-%d")
        days = {t["date"], (d - timedelta(days=1)).strftime("%Y-%m-%d")}
        c = [x for x in launches if x.get("date") in days and x.get("site_code") in ok]
        if len(c) == 1:
            return c[0], "dated"
    return None, None


# ---- build ----------------------------------------------------------------------------------------------------
def thread_url(topic: str) -> str:
    return f"{HOST}/index.php?topic={topic}.0"


def post_url(topic: str, msg: str) -> str:
    return f"{HOST}/index.php?topic={topic}.msg{msg}#msg{msg}"


def _hint(t: dict) -> dict:
    h = {k: t[k] for k in ("vehicle", "site", "payload") if t.get(k)}
    if t.get("net_utc") and t.get("net_precision") in ("minute", "second", "day"):
        h["date"] = t["net_utc"][:10] if t.get("net_precision") != "day" else t["date"]
        if t.get("net_precision") in ("minute", "second"):
            h["time"] = t["net_utc"][11:16]
    h["tie"] = "thread"
    return h


def _record(rid, url, archive_url, title, claim, posted, basis, captured, hint, extract=None) -> dict:
    r = {"id": rid, "kind": "forum", "platform": "forum", "publisher": PUBLISHER, "author_kind": "member",
         "grade": "C", "url": url, "archive_url": archive_url, "title": title[:200], "title_kind": "source",
         "claim": claim, "posted_utc": posted, "posted_precision": "second" if posted else None,
         "time_basis": basis, "captured_utc": captured, "first_seen_utc": None, "published_utc": posted,
         "retro": True, "lang": "ru", "launch_hint": hint, "check": {"state": "unchecked"}, "run": RUN,
         "via": "archive"}
    if extract:
        r["extract"] = extract
    return {k: v for k, v in r.items() if v is not None}


def _end(t: dict) -> datetime:
    """The latest moment a read title's date can mean: the time itself, or the end of its day or month."""
    at = _t(t["net_utc"])
    if t["net_precision"] == "day":
        return at + timedelta(days=1)
    if t["net_precision"] == "month":
        return (at.replace(day=28) + timedelta(days=4)).replace(day=1)
    return at


def _rank(precision: str | None) -> int:
    return {"month": 1, "day": 2, "minute": 3, "second": 3}.get(precision or "", 0)


def thread_records(th: dict, ts: str, served: str) -> list[dict]:
    """Report records (schema reports/2) from one parsed thread: one per distinct dated title (an announcement for
    the first or a more exact date, a slip when the date moves; a title whose date had already passed when it was
    first shown is a correction after the fact and makes none) and one per post that carries notice numbers."""
    topic = th["topic"]
    captured = iso(ts_utc(ts))
    archive = f"https://web.archive.org/web/{ts}/{thread_url(topic)}"
    out = []
    hist = title_history(th["posts"])
    if len(hist) < 2:
        hist = []   # one title on every reply: the replies do not date it (see SUBJECTS_FROM)
    cur = th.get("title")
    first = th["posts"][0] if th["posts"] else {}
    if cur and (not hist or hist[-1]["title"] != cur):
        if (first.get("edited_utc") and first["edited_utc"] >= SUBJECTS_FROM
                and (not hist or first["edited_utc"] >= hist[-1]["first_utc"])):
            hist.append({"title": cur, "msg": first["msg"], "first_utc": first["edited_utc"], "basis": "edit"})
        else:
            hist.append({"title": cur, "msg": None, "first_utc": None, "basis": "capture"})
    prev = None
    for h in hist:
        t = read_title(h["title"])
        if not t.get("net_utc"):
            continue
        shown = h["first_utc"] or captured
        if shown and _end(t) < _t(shown):
            continue   # a date already past when the title showed it: a correction after the fact, not a plan
        coarse = 7 if "month" in (t["net_precision"], prev and prev["net_precision"]) else 10
        if prev is None:
            claim, ex = "announcement", {"net_utc": t["net_utc"], "net_precision": t["net_precision"]}
        elif t["net_utc"][:coarse] != prev["net_utc"][:coarse] or (
                t["net_precision"] in ("minute", "second") and prev["net_precision"] in ("minute", "second")
                and abs((_t(t["net_utc"]) - _t(prev["net_utc"])).total_seconds()) >= 600):
            claim = "slip"
            ex = {"net_utc": t["net_utc"], "net_precision": t["net_precision"], "prev_net_utc": prev["net_utc"],
                  "reason": "not stated", "reason_kind": "not_stated"}
        elif _rank(t["net_precision"]) > _rank(prev["net_precision"]):   # the same date, said more exactly
            claim, ex = "announcement", {"net_utc": t["net_utc"], "net_precision": t["net_precision"]}
        else:
            prev = t
            continue
        prev = t
        key = h["msg"] or ts
        out.append(_record(f"{PREFIX}:{topic}@{key}", post_url(topic, h["msg"]) if h["msg"] else thread_url(topic),
                           archive, h["title"], claim, h["first_utc"], h.get("basis", "source"), captured,
                           _hint(t), ex))
    for p in th["posts"]:
        ns = (p.get("carries") or {}).get("notices")
        if not ns:
            continue
        edited = p.get("edited_utc")
        posted, basis = (edited, "edit") if edited else (p.get("posted_utc"), "source" if p.get("posted_utc") else "capture")
        title = p.get("subject") or th.get("title") or ""
        out.append(_record(f"{PREFIX}:{topic}.{p['msg']}", post_url(topic, p["msg"]), archive, title, "notice",
                           posted, basis, captured, _hint(read_title(title)), {"notices": ns[:12]}))
    return out


WITHDRAWN_BY = ("Launch's reader: the time given is not when this title was set (the forum shows a later rename on "
                "earlier posts), so the record is withdrawn, not corrected")


def carry_withdrawn(earlier: list[dict], recs: list[dict], at: str) -> list[dict]:
    """Records an earlier build published and this one no longer makes: the report log keeps every record for good,
    so each stays in the file, marked `contradicted` with the reason, and is never silently dropped."""
    made = {r["id"] for r in recs}
    out = []
    for r in earlier:
        if r.get("id") in made:
            continue
        if (r.get("check") or {}).get("state") != "contradicted":
            r = {**r, "check": {"state": "contradicted", "by": WITHDRAWN_BY, "at": at}}
        out.append(r)
    return out


SOCIAL = re.compile(r"(^|\.)(x\.com|twitter\.com|t\.me|telegram\.|vk\.com|vk\.ru|youtube\.com|youtu\.be|facebook\.com|"
                    r"instagram\.com|livejournal\.com|dzen\.ru|zen\.yandex|ok\.ru|weibo\.|reddit\.com|bsky\.app)$", re.I)


def _med(xs: list[float]) -> float | None:
    return round(statistics.median(xs), 1) if xs else None


def build(threads: list[tuple[dict, str, str]], launches: list[dict], listed: list[tuple[str, str]] | None = None,
          issued: dict[str, list] | None = None, since: str = "2020-01-01", until: str | None = None) -> dict:
    """forums_nk.json: one row per archived thread (facts, title history, notice posts, the GCAT join) and the
    numbers. `threads` holds (parsed thread, capture timestamp, served URL); `listed` the (topic, title) pairs the
    yearly index threads list, with or without a copy; `issued` maps a notice number to the (issue time, start time)
    pairs Launch's own notice sources hold for it."""
    issued = issued or {}
    rows = []
    for th, ts, served in threads:
        t = read_title(th.get("title") or "")
        g, how = join(t, launches)
        first = th["posts"][0] if th["posts"] else {}
        notes = [{"msg": p["msg"], "posted_utc": p.get("edited_utc") or p.get("posted_utc"),
                  "basis": "edit" if p.get("edited_utc") else "source", "notices": p["carries"]["notices"]}
                 for p in th["posts"] if (p.get("carries") or {}).get("notices")]
        words, hosts = {}, set()
        for p in th["posts"]:
            for u in p.get("links", []):
                h = re.sub(r"^www\.", "", u.split("/")[2].lower()) if u.count("/") >= 2 else ""
                if h and not SOCIAL.search(h):
                    hosts.add(h)
            for w in (p.get("carries") or {}).get("words", []):
                words[w] = words.get(w, 0) + 1
        rows.append({
            "topic": th["topic"], "url": thread_url(th["topic"]),
            "archive_url": f"https://web.archive.org/web/{ts}/{thread_url(th['topic'])}",
            "captured_utc": iso(ts_utc(ts)), "title": th.get("title"), "read": t, "pages": th.get("pages"),
            "posts_read": len(th["posts"]), "first_post_utc": first.get("posted_utc"),
            "titles": [{"title": h["title"], "first_reply_utc": h["first_utc"], "msg": h["msg"]}
                       for h in title_history(th["posts"])],
            "notice_posts": notes, "word_posts": words, "link_hosts": sorted(hosts),
            "gcat": g["tag"] if g else None, "join": how, "launch_utc": g.get("time") if g else None,
        })
    rows.sort(key=lambda r: -int(r["topic"] or 0))
    return {"source": PUBLISHER, "host": HOST, "run": RUN, "board_zone": "Europe/Moscow (UTC+3)",
            "threads": rows, "numbers": numbers(rows, launches, listed or [], issued, since, until)}


def _non_us_orbital(launches, since, until):
    return [x for x in launches if x.get("kind") in ("orbital", "deep space") and x.get("country") != "US"
            and x.get("site_code") != "MAHIA" and x.get("date", "") >= since and (until is None or x["date"] <= until)]


def numbers(rows, launches, listed, issued, since, until) -> dict:
    """Coverage of non-US orbital launches (Rocket Lab's Mahia launches left out: the fetch skips US operators) and
    missile tests since `since`, and lead times: thread opened before launch, first notice post before launch, and
    notice post against the same notice's issue time in Launch's own sources."""
    den = _non_us_orbital(launches, since, until)
    tags = {x["tag"] for x in den}
    joined = {r["gcat"] for r in rows if r["gcat"] in tags}
    listed_tags = set()
    for _topic, title in listed:
        g, _ = join(read_title(title), launches)
        if g and g["tag"] in tags:
            listed_tags.add(g["tag"])
    missiles = [x for x in launches if x.get("kind") in ("missile", "lofted missile") and x.get("date", "") >= since
                and (until is None or x["date"] <= until)]
    by_country: dict = {}
    for x in den:
        c = by_country.setdefault(x.get("country") or "?", [0, 0, 0])
        c[0] += 1
        c[1] += x["tag"] in listed_tags or x["tag"] in joined
        c[2] += x["tag"] in joined
    opened, notice_lead, vs_issue = [], [], []
    matched_numbers = 0
    for r in rows:
        if not (r["gcat"] in tags and r["launch_utc"]):
            continue
        L = _t(r["launch_utc"])
        if r["first_post_utc"]:
            opened.append((L - _t(r["first_post_utc"])).total_seconds() / 86400)
        pre = [n for n in r["notice_posts"] if n["posted_utc"] and _t(n["posted_utc"]) <= L]
        if pre:
            notice_lead.append(min((L - _t(n["posted_utc"])).total_seconds() / 3600 for n in pre))
        for n in pre:
            for num in n["notices"]:
                for iss, start in issued.get(num, []):   # the same number in another FIR: start must be near
                    if iss and start and abs((_t(start) - L).total_seconds()) <= 10 * 86400:
                        matched_numbers += 1
                        vs_issue.append((_t(n["posted_utc"]) - _t(iss)).total_seconds() / 3600)
                        break
    seen, known = set(), set()
    for r in rows:
        L = _t(r["launch_utc"]) if r["gcat"] in tags and r["launch_utc"] else None
        for n in r["notice_posts"]:
            for num in n["notices"]:
                seen.add(num)
                if L and any(st and abs((_t(st) - L).total_seconds()) <= 10 * 86400 for _, st in issued.get(num, [])):
                    known.add(num)
    return {
        "since": since, "until": until,
        "notice_numbers": len(seen), "notice_numbers_also_in_launch_sources": len(known),
        "non_us_orbital_launches": len(den),
        "listed_in_index": len(listed_tags | joined),
        "with_archived_thread": len(joined),
        "by_country": {k: {"launches": v[0], "listed": v[1], "archived": v[2]} for k, v in sorted(by_country.items())},
        "missile_tests": len(missiles), "missile_tests_with_thread": 0,
        "threads_read": len(rows), "threads_joined": sum(1 for r in rows if r["gcat"]),
        "threads_with_notice_posts": sum(1 for r in rows if r["notice_posts"]),
        "thread_opened_days_before_launch_median": _med(opened), "thread_opened_n": len(opened),
        "first_notice_post_hours_before_launch_median": _med(notice_lead), "notice_lead_n": len(notice_lead),
        "notice_post_hours_after_issue_median": _med(vs_issue), "notice_numbers_matched_to_launch_sources": matched_numbers,
    }


# ---- raw folder -----------------------------------------------------------------------------------------------
def held(raw: Path) -> list[tuple[dict, str, str]]:
    """Parsed threads from the raw folder the fetch writes: fetch_log.tsv rows with status 200 and their pages."""
    out, seen = [], set()
    log = raw / "fetch_log.tsv"
    for line in log.read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        if len(f) < 7 or f[1] != "200" or "/web/" not in f[6]:
            continue
        key, url, served = f[3], f[5], f[6]
        m = re.search(r"topic=(\d+)\.0$", url)
        p = raw / "pages" / (key + ".gz")
        if not m or not p.exists() or m.group(1) in seen:
            continue
        ts = served.split("/web/")[1].split("id_")[0][:14]
        th = parse_thread(gzip.decompress(p.read_bytes()).decode("utf-8", "replace"), ts_utc(ts))
        if not th or not th["posts"] or re.match(r"Запуски \d{4}", th.get("title") or ""):
            continue
        th["topic"] = m.group(1)
        seen.add(m.group(1))
        out.append((th, ts, served))
    return out


class Smf21(forums.Smf):
    """Simple Machines Forum 2.1 pages, as this forum serves them: the addresses are SMF's, the layout is its own.
    For nsfnotams.build, which reads quoted notices and takes each post's number and time from here."""
    name = "smf21"

    def parse_thread(self, page: str, shown: datetime | None = None) -> dict | None:
        th = parse_thread(page, (shown - BOARD_OFFSET).replace(tzinfo=UTC) if shown else None)
        if not th or not th["posts"]:
            return None
        b = re.findall(r'href="[^"]*[?&;]board=(\d+)\.0"', page)
        def naive(t):
            return datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ") + BOARD_OFFSET if t else None
        return {"thread": th["topic"], "board": b[-1] if b else None, "title": th["title"],
                "posts": [{"post": p["msg"], "time": naive(p["posted_utc"])} for p in th["posts"]]}


class Held:
    """The pages the first fetch kept (fetch_log.tsv and pages/<key>.gz), read the way forums.Archive gives its own."""

    def __init__(self, raw: Path):
        self.raw = Path(raw)

    def pages(self):
        for line in (self.raw / "fetch_log.tsv").read_text(encoding="utf-8").splitlines():
            f = line.split("\t")
            if len(f) < 7 or f[1] != "200" or "/web/" not in f[6] or "topic=" not in f[5]:
                continue
            ts = f[6].split("/web/")[1][:14]
            key = forums.url_surt(HOST.split("//")[1]) + f[5].split(HOST.split("//")[1], 1)[1]
            yield ts, key, ts, {"f": f"pages/{f[3]}.gz"}

    def read(self, g: dict) -> bytes | None:
        p = self.raw / g["f"]
        return gzip.decompress(p.read_bytes()) if p.exists() else None


forums.register(forums.Source("nk", HOST.split("//")[1], Smf21(), PUBLISHER, utc_offset=3.0, lang="ru",
                              clock_note="Moscow, UTC+3"))


def issue_times(joey: Path | None, nms: Path | None) -> dict[str, list]:
    """Notice number -> [(issue time or None, start time)] from Launch's own notice sources: JOEY's archived NOTAMs
    (a creation time on some) and the NOTAM Search closures file (an issue time on all)."""
    out: dict[str, list] = {}
    for path, field in ((joey, "created"), (nms, "issued")):
        if not path or not Path(path).exists():
            continue
        for n in json.loads(Path(path).read_text(encoding="utf-8")).get("notices", []):
            t = (n.get(field) or "")[:19]
            if n.get("number"):
                out.setdefault(n["number"], []).append((t + "Z" if t else None,
                                                        (n.get("start") or "")[:19] + "Z" if n.get("start") else None))
    return out


P_INDEX_LINK = re.compile(r"<a\b[^>]*\bhref=[\"']([^\"']*?topic=(\d+)[^\"']*)[\"'][^>]*>(.*?)</a>", re.S | re.I)


def listed_topics(raw: Path) -> list[tuple[str, str]]:
    """(topic, title as the index shows it) for every launch thread the yearly index threads ("Запуски 2026
    года") link, from the cached index pages."""
    out: dict[str, str] = {}
    for line in (raw / "fetch_log.tsv").read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        p = raw / "pages" / (f[3] + ".gz") if len(f) > 3 else None
        if len(f) < 6 or f[1] != "200" or not p.exists():
            continue
        page = gzip.decompress(p.read_bytes()).decode("utf-8", "replace")
        top = P_TOP.search(page)
        if not top or not re.match(r"Запуски \d{4}", _text(top.group(1))):
            continue
        for m in P_INDEX_LINK.finditer(page):
            txt = _text(m.group(3))
            if txt and not txt.isdigit() and read_title(txt).get("net_utc"):
                out.setdefault(m.group(2), txt)
    return sorted(out.items())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--raw", required=True, type=Path)
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    ap.add_argument("--nms", type=Path, help="a copy of the published nms-closures.json, for issue times")
    a = ap.parse_args(argv)
    launches = json.loads((a.root / "history" / "ledger.json").read_text(encoding="utf-8"))["launches"]
    issued = issue_times(a.root / "history" / "joey.json", a.nms)
    threads = held(a.raw)
    # A thread whose facts trip the privacy check (a payload named like a listed name, say) stays private: it is
    # counted, and neither its row nor its records are published.
    from launch import privacy
    terms = privacy.private_terms()
    kept = [x for x in threads if not privacy.hits(json.dumps(x[0], ensure_ascii=False), terms)]
    doc = build(kept, launches, listed_topics(a.raw), issued, until=datetime.now(UTC).strftime("%Y-%m-%d"))
    doc["numbers"]["threads_held_by_privacy_check"] = len(threads) - len(kept)
    threads = kept
    (a.root / "history" / "forums_nk.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n",
                                                       encoding="utf-8")
    recs = [r for th, ts, served in threads for r in thread_records(th, ts, served)]
    prior = a.root / "history" / "reports" / f"{RUN}.json"   # read before it is deleted for `reports add`
    if prior.exists():
        gone = carry_withdrawn(json.loads(prior.read_text(encoding="utf-8")).get("reports") or [], recs,
                               datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"))
        print(f"{len(gone)} earlier records no longer made: kept, marked contradicted")
        recs += gone
    out = a.raw / "nk-records.json"   # then: python tools/launch.py reports add FILE --name nk-wayback
    out.write_text(json.dumps({"source_note": SOURCE_NOTE, "reports": recs}, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(json.dumps(doc["numbers"], ensure_ascii=False, indent=1))
    print(f"{len(threads)} threads, {len(recs)} records -> {out}")
    return 0


SOURCE_NOTE = ("Novosti Kosmonavtiki forum launch threads, page 1 of the latest archive.org copy of each. Times are "
               "the forum's own (Moscow, UTC+3, converted to UTC). A thread title's time is the first reply that "
               "shows it (it stood no later than then), or the first post's edit time for the current title. "
               "A title is dated only in a thread whose replies since June 2020 show a change of title. "
               "Members are not named; no post text is kept.")

if __name__ == "__main__":
    raise SystemExit(main())
