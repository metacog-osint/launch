"""NOTAM texts quoted in forum posts, read from the Internet Archive's copies of the forums' pages (forums.py fetches
them; nothing here makes a request). Two forums: NASASpaceflight (`nsf`) and Novosti Kosmonavtiki (`nk`,
forum_nk.py), one file each, joined as one list by `merge`.

Members of the NASASpaceflight forum quote launch notices in full, in ICAO form ("Q2994/26 NOTAMN / Q)ULLL/QRTCA/...
/ A)ULLL B)2612022100 C)2612072059 / E)AIRSPACE CLSD WI AREA: ... / F)GND G)UNL"), for Russian launches mostly in
the sticky thread that lists Russia's coming launches, and in each launch's own thread. This reads every held thread
page, finds each quoted notice, parses it with notam.parse, and keeps one record a notice (number and FIR): the
notice text as quoted (a public notice; SOURCE lines dropped as in joey.py), its parsed fields and areas, and where
it was quoted first (thread, post, the post's time, the archived copy). No other post text and no member's name is
read or kept: a notice that closes with its G) item ends there; one quoted without it ends where its quote or code box
does, at the first wide gap, CREATED line or line of ordinary prose after its E) item, or at the post's own furniture (FURNITURE), whichever comes first.

A second layout is read too, the one the FAA's NOTAM search printed for years ("V3120/11 - TEMPO DANGER AREA ACT WI:
... . SFC - UNL, 23 0700-1400, 23 MAY 07:00 2011 UNTIL 26 MAY 15:00 2011. CREATED: 19 MAY 06:36 2011"): `faa_blocks`
and `faa_parse`. It names no FIR and no Q-code. Such a notice is kept only when an area is read from its text, under
the id "<number> <start day>"; its state is given as Russia when its own text names the Russian Navy or Ministry of Defence as the party firing
(RUSSIAN_PARTY: "THE RUSSIAN NAVY HAS PLANNED ROCKET TEST FIRINGS"; the state of the activity, not the publishing
office). "THE RUSSIAN FEDERAL SPACE AGENCY HAS PLANNED A MISSILE LAUNCH" and "RUSSIAN SPACE MISSILE LAUNCH" are left
alone: on 22 Dec 2026 they marked Soyuz launches GCAT lists under another state (Globalstar, OneWeb), so Russia would
cut true joins. Else, Russia when the land nearest every one of
its areas is Russia (`near_state`; 18 Dec 2026, on the 1,868 quoted notices with a FIR and an area: right for 12 of
Russia's 13, and for none of the other 1,855), else left out.

A quoted notice is a copy someone made, not the issuing state's own record: a text can be cut short or re-wrapped,
and the post's time says when it was quoted, not when it was issued. Notices that do not parse, or that carry no
Q-line FIR or start time, are counted and left out.

Standard-library Python only.
"""
from __future__ import annotations

import html
import re
from datetime import datetime, timezone

from . import forums, notam, overfly, public

SCHEMA = "nsf_notams/1"
TEXT_MAX = 3000          # characters of one notice's text kept (a long E) item is cut, and said so)
BLOCK_MAX = 6000         # characters looked at after a notice's header
START = re.compile(r"(?<![A-Z0-9/])\(?([A-Z]\d{4}/\d{2})\s+NOTAM([NRC])\b")
G_ITEM = re.compile(r"(?m)\bG\)\s*[^\n]*")
G_TAIL = re.compile(r"(?<=[A-Z0-9)./])\s*\(?(?:[A-Z][a-z]|\b[a-z])[a-z]+\b.*$")   # ordinary words typed on after a G) item
END_BOX = "\x1e"          # plain() leaves this where a quote or code box, or a post's body, closes
GAP = re.compile(r"\n(?:[ \t]*\n){2,}|\n[ \t]*-{10,}")          # two or more blank lines, or a typed rule
E_ITEM = re.compile(r"\bE\)")
# What forum pages print around a post, English and Russian: never part of a notice.
FURNITURE = re.compile(r"\u00ab|Last Edit\b|\bLogged\b|Quote from:|\blikes? this\b|Reply #\d|Score hidden|"
                       r"\u0426\u0438\u0442\u0438\u0440\u043e\u0432\u0430\u0442\u044c|\u0426\u0438\u0442\u0430\u0442\u0430:|"
                       r"\u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0435\u0435 \u0440\u0435\u0434\u0430\u043a\u0442\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435|\u0417\u0430\u043f\u0438\u0441\u0430\u043d")
CREATED = re.compile(r"(?m)^\s*CREATED:[^\n]*")     # the last line some NOTAM services print
PROSE = re.compile(r"(?m)^[^\n]*(?:[\u0430-\u044f\u0451]{2}|(?:\b[a-z']{2,}\b[^\n]*?){3})[^\n]*$|\[/[a-z]+\]")   # a member's sentence or markup
# The FAA NOTAM search's printed layout: number, dash, text, limits, schedule, window, CREATED.
FAA_START = re.compile(r"(?<![A-Z0-9/])([A-Z]\d{4}/\d{2})\s*(?:\(Issued for [A-Z ]{4,80}\)\s*)?[-\u2013\u2014]\s+(?=[A-Z0-9(])")
FAA_QUOTE = re.compile(r"(?<=:)\s*\u0426\u0438\u0442\u0438\u0440\u043e\u0432\u0430\u0442\u044c\s+(?=\d{4,6}[NS])")     # a quote box opened inside the notice
_FAA_DAY = r"(\d{1,2}) ([A-Z]{3}) (\d{2}):?(\d{2}) (\d{4})"
FAA_WINDOW = re.compile(_FAA_DAY + r" UNTIL " + _FAA_DAY + r"(?: ESTIMATED)?")
FAA_CREATED = re.compile(r"\s*\.?\s*CREATED: " + _FAA_DAY)
FAA_LIMITS = re.compile(r"[.\s]\s*(SFC|GND|FL ?\d{2,3}|\d+ ?(?:M|FT)(?: (?:AGL|AMSL|MSL))?) ?- ?"
                        r"(UNL|FL ?\d{2,3}|\d+ ?(?:M|FT)(?: (?:AGL|AMSL|MSL))?)\s*,\s*")
MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
NEAR_NM = 300            # near_state looks no farther than this for land
# A notice in the FAA search's layout whose text names the Russian Navy or Ministry of Defence
RUSSIAN_PARTY = re.compile(r"\bRUSSIAN\s+(?:NAVY|MINISTRY\s+OF\s+DEFEN[CS]E)\b")
ANCHOR = re.compile(r'id="msg_?(\d+)"')
SOURCE_NOTE = ("NOTAM texts that members of the forum quoted in their posts, read by a script from web.archive.org "
               "copies of the forum's pages: the notice text only, with where and when it was first quoted. No other "
               "post text and no member's name. A quoted text is a copy, not the issuing state's record; the post time "
               "is when it was quoted, not when it was issued.")


def plain(fragment: str) -> str:
    """HTML -> text with the line breaks a quoted notice needs (br, div, p, li and blockquote ends)."""
    t = re.sub(r"(?is)<script.*?</script>|<style.*?</style>", " ", fragment)
    t = re.sub(r'<!-- \.post -->|<div class="moderatorbar">', END_BOX, t)   # the end of a post's body
    t = re.sub(r"(?s)<!--.*?-->", " ", t)
    t = re.sub(r"(?i)</blockquote>|</pre>|</code>", "\n" + END_BOX + "\n", t)
    t = re.sub(r"(?i)<br\s*/?>|</div>|</p>|</li>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")
    t = html.unescape(re.sub(r"\[/?(?:tt|b|i|u|code|size|color|font)(?:=[^\]\n]*)?\]", "", t))   # markup typed as text; a text escaped twice
    return re.sub(r"[ \t]+", " ", t)


def blocks(text: str) -> list[tuple[str, str]]:
    """Each quoted notice in a text: (number, its text from the header to the end of its G) line, or, with no G), to
    where the notice ends (see the module's docstring))."""
    starts = list(START.finditer(text))
    out = []
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        chunk = text[m.start():min(end, m.start() + BLOCK_MAX)].strip().lstrip("(")
        for rx in (re.compile(END_BOX), FURNITURE):
            x = rx.search(chunk)
            if x:
                chunk = chunk[:x.start()]
        g = G_ITEM.search(chunk)
        if g:
            chunk = chunk[:g.start()] + "G)" + G_TAIL.sub("", g.group(0)[2:])
        else:
            e = E_ITEM.search(chunk)
            at = e.end() if e else 0
            x = GAP.search(chunk, at)
            if x:
                chunk = chunk[:x.start()]
            x = CREATED.search(chunk, at)
            if x:
                chunk = chunk[:x.end()]
            x = PROSE.search(chunk, at)   # notices are written in capitals
            if x:
                chunk = chunk[:x.start()]
        out.append((m.group(1), chunk.strip()))
    return out


def faa_blocks(text: str) -> list[tuple[str, str]]:
    """Each notice quoted in the FAA search's layout: (number, its text from the number to its window, and the CREATED
    stamp when it follows). One that does not reach its window inside its own quote box, before the next notice and
    before any line of ordinary prose, is not returned."""
    out = []
    for box in text.split(END_BOX):
        starts = list(FAA_START.finditer(box))
        for i, m in enumerate(starts):
            end = min(starts[i + 1].start() if i + 1 < len(starts) else len(box), m.start() + BLOCK_MAX)
            flat = FAA_QUOTE.sub(" ", re.sub(r"\s+", " ", box[m.start():end]))
            w = FAA_WINDOW.search(flat)
            if not w:
                continue
            c = FAA_CREATED.match(flat, w.end())
            chunk = flat[:c.end() if c else w.end()]
            if re.search(r"[\u0400-\u04ff]|\b[a-z]{2,}\b", chunk[FAA_START.match(chunk).end():]) or FURNITURE.search(chunk):
                continue
            out.append((m.group(1), chunk))
    return out


def _faa_time(g: tuple) -> str | None:
    d, mon, h, mi, y = g
    try:
        return datetime(int(y), MONTHS.index(mon) + 1, int(d), int(h), int(mi)).strftime("%Y-%m-%dT%H:%M:00Z")
    except ValueError:
        return None


def faa_parse(chunk: str) -> dict:
    """A notice in the FAA search's layout as notam.parse would give it, without what the layout lacks (FIR, Q-code,
    type, the notice it replaces)."""
    number, rest = FAA_START.match(chunk).group(1), chunk[FAA_START.match(chunk).end():]
    w = FAA_WINDOW.search(rest)
    head = rest[:w.start()]
    lim = None
    for lim in FAA_LIMITS.finditer(" " + head):
        pass          # the limits are the last such pair before the window
    body = (" " + head)[:lim.start()] if lim else head
    sched = (" " + head)[lim.end():].strip(" ,") if lim else ""
    shapes, _ = notam.shapes_from_text(re.sub(r"\b([NSEW]\d{4,5}),(\d)\b", r"\1.\2", body))       # N5218,0: a decimal comma
    return {"number": number, "start": _faa_time(w.groups()[:5]), "end": _faa_time(w.groups()[5:]),
            "schedule": sched or None, "lower": lim.group(1) if lim else None, "upper": lim.group(2) if lim else None,
            "shapes": shapes}


def near_state(world: "overfly.World", ring: list[list[float]]) -> str | None:
    """The country whose land is nearest a ring's centre (the most bearings at the first distance that meets any), within
    NEAR_NM; None when there is none."""
    lat, lon = notam.centroid(ring)
    at = world.at(lon, lat)
    if at:
        return at
    for nm in [*range(10, 200, 10), *range(200, NEAR_NM + 1, 20)]:
        hits: dict[str, int] = {}
        for az in range(0, 360, 6):
            la, lo = notam.destination(lat, lon, az, nm)
            cc = world.at(lo, la)
            if cc:
                hits[cc] = hits.get(cc, 0) + 1
        if hits:
            return max(sorted(hits), key=hits.get)
    return None


def post_spans(page: str) -> list[tuple[str, int]]:
    """(post id, offset) of each post's body in a thread page, in page order (full layout: id="msg_<post>"; the
    mobile layout: id="msg<post>")."""
    seen, out = set(), []
    for m in ANCHOR.finditer(page):
        if m.group(1) not in seen:
            seen.add(m.group(1))
            out.append((m.group(1), m.start()))
    return out


def page_notices(page: str) -> list[tuple[str | None, str, str]]:
    """(post id or None, number, text) for each notice quoted on a thread page."""
    spans = post_spans(page)
    out = []
    for i, (post, at) in enumerate(spans or [(None, 0)]):
        end = spans[i + 1][1] if i + 1 < len(spans) else len(page)
        for num, chunk in blocks(plain(page[at:end])):
            out.append((post, num, chunk))
    return out


def page_faa_notices(page: str) -> list[tuple[str | None, str, str]]:
    """page_notices for the FAA search's layout."""
    if "UNTIL" not in page:
        return []
    spans = post_spans(page)
    out = []
    for i, (post, at) in enumerate(spans or [(None, 0)]):
        end = spans[i + 1][1] if i + 1 < len(spans) else len(page)
        out += [(post, num, chunk) for num, chunk in faa_blocks(plain(page[at:end]))]
    return out


def record(n: dict, chunk: str) -> dict:
    """A parsed notice as Launch keeps it (the fields joey.py keeps, and the text)."""
    q = n.get("q") or {}
    rings = [s["ring"] for s in n["shapes"] if s["kind"] in ("polygon", "circle")
             and not (s.get("derived") or "").startswith("Q-line")]
    basis = "text" if rings else None
    if not rings:
        rings = [s["ring"] for s in n["shapes"] if s["kind"] == "circle"]
        basis = "Q-line circle (approximate)" if rings else None
    text = "\n".join(ln for ln in chunk.splitlines() if not public.SOURCE_LINE.search(ln)).strip()
    cut = len(text) > TEXT_MAX
    return {"number": n.get("number"), "type": n.get("type"), "refers_to": n.get("refers_to"), "fir": q.get("fir"),
            "locations": n.get("locations") or [], "q_code": q.get("code"), "start": n.get("start"), "end": n.get("end"),
            "schedule": n.get("schedule"), "lower": n.get("lower"),
            "upper": (n.get("upper") or "").split("\n")[0].strip() or None, "issuing_state": n.get("issuing_state"),
            "named_states": n.get("named_states") or [],
            "rings": [[[round(x, 5), round(y, 5)] for x, y in r] for r in rings], "ring_basis": basis,
            "text": text[:TEXT_MAX] + (" [cut]" if cut else "")}


def merge(docs: list[dict | None]) -> dict | None:
    """The forums' files as one list of notices, each once: the copy with an area read from its text first, then the one
    quoted first; `quotes` is their sum. None when there is no file."""
    docs = [d for d in docs if d]
    if not docs:
        return None
    got: dict[str, dict] = {}
    for d in docs:
        for n in d.get("notices") or []:
            n = {**n, "quoted": {"forum": d.get("source"), **(n.get("quoted") or {})}}
            old = got.get(n["id"])
            if old:
                a, b = sorted((old, n), key=lambda x: (x.get("ring_basis") != "text", x["quoted"].get("posted_utc") or "~"))
                n = {**a, "quotes": (a.get("quotes") or 1) + (b.get("quotes") or 1)}
            got[n["id"]] = n
    full = {(n.get("number"), (n.get("start") or "")[:10]) for n in got.values() if n.get("fir")}
    got = {i: n for i, n in got.items() if n.get("fir") or (n.get("number"), (n.get("start") or "")[:10]) not in full}
    return {"schema": SCHEMA, "sources": [d.get("source") for d in docs],
            "notices": sorted(got.values(), key=lambda r: (r.get("start") or "", r["id"]))}


def _keep(got: dict, rid: str, n: dict, chunk: str, post, times: dict, src: forums.Source, k: tuple, served: str, key: str,
          parsed: dict) -> None:
    """Add a parsed notice to `got`, or one more quote of one it holds; the earliest quote is the one kept."""
    posted = forums.iso(times.get(post)) if post else None
    where = {"forum": src.label, "thread": k[1], "post": post, "posted_utc": posted,
             "url": src.engine.post_url(src.host, k[1], post) if post else src.engine.thread_url(src.host, k[1]),
             "archived": forums.SHOW.format(ts=served, url=forums.surt_url(key)),
             "board": parsed.get("board"), "thread_title": parsed.get("title")}
    old = got.get(rid)
    if old is None:
        got[rid] = {"id": rid, **record(n, chunk), "quoted": where, "quotes": 1}
        return
    old["quotes"] += 1
    if posted and (not old["quoted"]["posted_utc"] or posted < old["quoted"]["posted_utc"]):
        old["quoted"] = where


def build(src: forums.Source, archives: list[forums.Archive], at: datetime | str | None = None,
          world: "overfly.World | None" = None) -> dict:
    """Every notice quoted in the held thread pages of `archives` (raw folders forums.fetch filled), one record each
    (number and FIR; in the FAA search's layout number and start day), first quoted first. `world`: for near_state."""
    got: dict[str, dict] = {}
    counts = {"pages": 0, "pages_with_notices": 0, "quoted": 0, "unparsed": 0, "no_fir_or_start": 0,
              "faa_quoted": 0, "faa_no_area": 0, "faa_same_as_icao": 0}
    for arch in archives:
        for ts, key, served, g in arch.pages():
            k = src.engine.kind(key)
            if not k or k[0] != "thread":
                continue
            body = arch.read(g)
            if body is None:
                continue
            page = forums.decode(body)
            counts["pages"] += 1
            found = page_notices(page) if "NOTAM" in page else []
            faa = page_faa_notices(page)
            if not found and not faa:
                continue
            counts["pages_with_notices"] += 1
            parsed = src.engine.parse_thread(page, src.shown(served)) or {}
            if parsed.get("thread") and parsed["thread"] != k[1]:
                continue   # the archive served another thread's page
            times = {p["post"]: src.utc(p["time"]) for p in parsed.get("posts") or []}
            for post, num, chunk in found + faa:
                layout = "faa" if (post, num, chunk) in faa else "icao"
                counts["faa_quoted" if layout == "faa" else "quoted"] += 1
                if layout == "faa":
                    n = faa_parse(chunk)
                    if not n["start"] or not n["end"] or not any(s["kind"] in ("polygon", "circle") for s in n["shapes"]):
                        counts["faa_no_area"] += 1
                        continue
                    _keep(got, f"{n['number']} {n['start'][:10]}", n, chunk, post, times, src, k, served, key, parsed)
                    continue
                try:
                    n = notam.parse(chunk)
                except notam.ParseError:
                    counts["unparsed"] += 1
                    continue
                fir = (n.get("q") or {}).get("fir")
                if not fir or not n.get("start") or not n.get("number"):
                    counts["no_fir_or_start"] += 1
                    continue
                _keep(got, f"{n['number']} {fir}", n, chunk, post, times, src, k, served, key, parsed)
    icao = {(r["number"], (r["start"] or "")[:10]) for r in got.values() if r["fir"]}
    for rid, r in list(got.items()):
        if r["fir"]:
            continue
        if (r["number"], (r["start"] or "")[:10]) in icao:      # quoted in full too: the fuller copy stands
            counts["faa_same_as_icao"] += 1
            del got[rid]
        elif RUSSIAN_PARTY.search(r.get("text") or ""):
            r["issuing_state"], r["state_basis"] = "RU", "the text names the Russian Navy or Ministry of Defence (the quote names no FIR)"
        elif world and r["rings"] and {near_state(world, x) for x in r["rings"]} == {"RU"}:
            r["issuing_state"], r["state_basis"] = "RU", "nearest land to every area (the quote names no FIR)"
    notices = sorted(got.values(), key=lambda r: (r["start"] or "", r["id"]))
    counts["notices"] = len(notices)
    return {"schema": SCHEMA, "source": src.label, "host": src.host,
            "generated_at": at if isinstance(at, str) else forums.iso(at or datetime.now(timezone.utc)), "note": SOURCE_NOTE, "counts": counts,
            "notices": notices}
