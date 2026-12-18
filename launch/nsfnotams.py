"""NOTAM texts quoted in forum posts, read from the Internet Archive's copies of the forum's pages (forums.py fetches
them; nothing here makes a request).

Members of the NASASpaceflight forum quote launch notices in full, in ICAO form ("Q2994/26 NOTAMN / Q)ULLL/QRTCA/...
/ A)ULLL B)2612022100 C)2612072059 / E)AIRSPACE CLSD WI AREA: ... / F)GND G)UNL"), for Russian launches mostly in
the sticky thread that lists Russia's coming launches, and in each launch's own thread. This reads every held thread
page, finds each quoted notice, parses it with notam.parse, and keeps one record a notice (number and FIR): the
notice text as quoted (a public notice; SOURCE lines dropped as in joey.py), its parsed fields and areas, and where
it was quoted first (thread, post, the post's time, the archived copy). No other post text and no member's name is
read or kept.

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
ANCHOR = re.compile(r'id="msg_?(\d+)"')
SOURCE_NOTE = ("NOTAM texts that members of the forum quoted in their posts, read by a script from web.archive.org "
               "copies of the forum's pages: the notice text only, with where and when it was first quoted. No other "
               "post text and no member's name. A quoted text is a copy, not the issuing state's record; the post time "
               "is when it was quoted, not when it was issued.")


def plain(fragment: str) -> str:
    """HTML -> text with the line breaks a quoted notice needs (br, div, p, li and blockquote ends)."""
    t = re.sub(r"(?is)<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", fragment)
    t = re.sub(r"(?i)<br\s*/?>|</div>|</p>|</li>|</blockquote>|</pre>|</code>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")
    return re.sub(r"[ \t]+", " ", t)


def blocks(text: str) -> list[tuple[str, str]]:
    """Each quoted notice in a text: (number, its text from the header to the end of its G) line, or to the next
    notice's header when it has no G))."""
    starts = list(START.finditer(text))
    out = []
    for i, m in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        chunk = text[m.start():min(end, m.start() + BLOCK_MAX)].strip().lstrip("(")
        g = G_ITEM.search(chunk)
        if g:
            chunk = chunk[:g.end()]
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
                where = {"thread": k[1], "post": post, "posted_utc": posted,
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
