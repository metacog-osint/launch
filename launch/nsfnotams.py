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

A quoted notice is a copy someone made, not the issuing state's own record: a text can be cut short or re-wrapped,
and the post's time says when it was quoted, not when it was issued. Notices that do not parse, or that carry no
Q-line FIR or start time, are counted and left out.

Standard-library Python only.
"""
from __future__ import annotations

import html
import re
from datetime import datetime, timezone

from . import forums, notam, public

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
    return {"schema": SCHEMA, "sources": [d.get("source") for d in docs],
            "notices": sorted(got.values(), key=lambda r: (r.get("start") or "", r["id"]))}


def build(src: forums.Source, archives: list[forums.Archive], at: datetime | str | None = None) -> dict:
    """Every notice quoted in the held thread pages of `archives` (raw folders forums.fetch filled), one record each
    (number and FIR), first quoted first."""
    got: dict[str, dict] = {}
    counts = {"pages": 0, "pages_with_notices": 0, "quoted": 0, "unparsed": 0, "no_fir_or_start": 0}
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
            if "NOTAM" not in page:
                continue
            found = page_notices(page)
            if not found:
                continue
            counts["pages_with_notices"] += 1
            parsed = src.engine.parse_thread(page, src.shown(served)) or {}
            if parsed.get("thread") and parsed["thread"] != k[1]:
                continue   # the archive served another thread's page
            times = {p["post"]: src.utc(p["time"]) for p in parsed.get("posts") or []}
            for post, num, chunk in found:
                counts["quoted"] += 1
                try:
                    n = notam.parse(chunk)
                except notam.ParseError:
                    counts["unparsed"] += 1
                    continue
                fir = (n.get("q") or {}).get("fir")
                if not fir or not n.get("start") or not n.get("number"):
                    counts["no_fir_or_start"] += 1
                    continue
                posted = forums.iso(times.get(post)) if post else None
                where = {"forum": src.label, "thread": k[1], "post": post, "posted_utc": posted,
                         "url": src.engine.post_url(src.host, k[1], post) if post else src.engine.thread_url(src.host, k[1]),
                         "archived": forums.SHOW.format(ts=served, url=forums.surt_url(key)),
                         "board": parsed.get("board"), "thread_title": parsed.get("title")}
                rid = f"{n['number']} {fir}"
                old = got.get(rid)
                if old is None:
                    got[rid] = {"id": rid, **record(n, chunk), "quoted": where, "quotes": 1}
                    continue
                old["quotes"] += 1
                if posted and (not old["quoted"]["posted_utc"] or posted < old["quoted"]["posted_utc"]):
                    old["quoted"] = where
    notices = sorted(got.values(), key=lambda r: (r["start"] or "", r["id"]))
    counts["notices"] = len(notices)
    return {"schema": SCHEMA, "source": src.label, "host": src.host,
            "generated_at": at if isinstance(at, str) else forums.iso(at or datetime.now(timezone.utc)), "note": SOURCE_NOTE, "counts": counts,
            "notices": notices}
