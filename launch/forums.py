"""Dated launch threads from a public forum, read from the Internet Archive's copies of its pages.

What this gives Launch: when a launch thread was started, what its title said on each day the archive holds a copy
of it (a moved date is usually in the title), and which posts carry a closure notice's number (a NOTAM, an FAA flight
restriction, a navigational warning), a new date, or a scrub or slip word, each with the post's own time and link.

What is read, and what is not:
- Only web.archive.org is requested (`Archive.get` refuses any other address). The forum itself is never asked for a
  page, a feed or a search.
- `fetch` lists captures with the CDX API, then fetches captures with the id_ form (the bytes as archived), at most
  one request every two seconds, waiting five minutes when the archive refuses or does not answer. Every response is kept and none is fetched twice: a
  rerun resumes where the last one stopped. The raw pages stay in the folder `fetch` is given; they are not
  published and not committed.
- `build` reads those pages with regular expressions. It keeps facts only: thread and post numbers and links, thread
  titles, post times, notice numbers as written, dates, and which of a short list of words a post uses. No post
  text is kept, and no member's name: the pages' author fields are not parsed at all.

A forum is described by a `Source` (its host, its engine, its clock) and an engine (how its addresses and pages are
laid out). `Smf` reads Simple Machines Forum 2.0 pages, which is what the NASASpaceflight forum runs. Another forum
plugs in by subclassing `Engine` in `launch/forum_<name>.py` and calling `register()`; `load_plugins()` imports
every such module, and the `forums` command then takes its name.

A thread is a report source, graded C (launch/reports.py): nothing here sets a match level, a vehicle or a join in
the live picture. `join()` puts a thread on a History launch by the rules catalog.nsf_join() uses for the thread
titles in NotamForChina's list.

Standard-library Python only.
"""
from __future__ import annotations

import gzip
import hashlib
import html
import importlib
import json
import pkgutil
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

UA = "Mozilla/5.0 (compatible; archive-reader; python-urllib)"
CDX = "https://web.archive.org/cdx/search/cdx"
WEB = "https://web.archive.org/web/{ts}id_/{url}"
SHOW = "https://web.archive.org/web/{ts}/{url}"   # the capture as a reader opens it (the link published)
ONLY = ("https://web.archive.org/cdx/", "https://web.archive.org/web/")
CDX_FL = "urlkey,timestamp,statuscode,length"
PAUSE = 2.0       # seconds between any two requests (two fetch jobs may share the archive from one machine)
RETRIES = 6
BACKOFF = 300     # seconds to wait after a refusal or a timeout, then doubling (at most 900)
STOP_FILE = "STOP"  # a file of this name in the source's folder ends a fetch after the capture in hand


class Stop(Exception):
    """A fetch was asked to end (the STOP file, or its request budget)."""


class Archive:
    """One source's folder, paced and cached: cdx/<tag>/ holds the index pages as served, pages/ the captures
    (gzip of the archived bytes), got.jsonl one line for each capture asked for."""

    def __init__(self, dest: Path, opener=None, pause: float = PAUSE, log=print, tag: str = "base",
                 sleep=time.sleep, budget: int | None = None):
        self.dest, self.pause, self.log, self.tag, self.sleep = Path(dest), pause, log, tag, sleep
        (self.dest / "cdx" / tag).mkdir(parents=True, exist_ok=True)
        (self.dest / "pages").mkdir(exist_ok=True)
        self.gpath = self.dest / "got.jsonl"
        self.got: dict[str, dict] = {}
        if self.gpath.exists():
            for ln in self.gpath.read_text(encoding="utf-8").splitlines():
                try:
                    g = json.loads(ln)
                    self.got[g["k"]] = g
                except (ValueError, KeyError):   # a line cut short by a stopped run: that capture is asked again
                    continue
        self.opener = opener or self._open
        self.last = 0.0
        self.requests = 0
        self.failed = 0
        self.budget = budget
        self.served = None

    def _open(self, url: str) -> bytes:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
        with urllib.request.urlopen(req, timeout=120) as r:
            self.served = r.geturl()
            body = r.read()
        return gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body

    def get(self, url: str) -> bytes:
        if not url.startswith(ONLY):
            raise ValueError("only the archive is read: " + url)
        err = None
        for i in range(RETRIES):
            if self.budget is not None and self.requests >= self.budget:
                raise Stop("request budget used")
            wait = self.pause - (time.monotonic() - self.last)
            if wait > 0:
                self.sleep(wait)
            self.last = time.monotonic()
            self.requests += 1
            again = None
            try:
                return self.opener(url)
            except urllib.error.HTTPError as e:
                if 400 <= e.code < 500 and e.code not in (408, 429):
                    raise   # the archive has no usable copy (404, or 403 for a page it will not serve): not asked again
                err = e
                try:
                    again = float(e.headers.get("Retry-After") or 0) or None
                except (TypeError, ValueError, AttributeError):
                    again = None
            except Exception as e:  # noqa: BLE001  (network trouble: wait longer and retry)
                err = e
            self.sleep(min(900, again or BACKOFF * 2 ** i))   # 429, 503, refusals and timeouts: 5 minutes, then doubling
        raise IOError(f"gave up after {RETRIES} tries: {url}: {err}")

    def cdx(self, name: str, prefix: str, since: str | None = None):
        """Every index row for addresses starting `prefix`, as (urlkey, timestamp, status, length). The pages are
        kept as served under cdx/<tag>/, so a listing is made once; a later listing takes a new tag and `since`."""
        d = self.dest / "cdx" / self.tag
        params = {"url": prefix + "*", "fl": CDX_FL}
        if since:
            params["from"] = since
        pp = d / f"{name}_pages.txt"
        if not pp.exists():
            n = self.get(CDX + "?" + urllib.parse.urlencode({**params, "showNumPages": "true"}))
            pp.write_text(str(int(n.decode("ascii", "replace").strip() or 0)), encoding="ascii")
        for p in range(int(pp.read_text(encoding="ascii").strip())):
            f = d / f"{name}_p{p:03d}.txt"
            if not f.exists():
                body = self.get(CDX + "?" + urllib.parse.urlencode({**params, "page": str(p)}))
                if body.strip() and b")/" not in body[:300]:   # an error page, not index rows
                    raise IOError(f"the index did not answer with rows for {name} page {p}")
                tmp = f.with_suffix(".tmp")
                tmp.write_bytes(body)
                tmp.replace(f)
            with f.open(encoding="utf-8", errors="replace") as fh:
                for ln in fh:
                    parts = ln.split()
                    if len(parts) >= 4:
                        yield parts[0], parts[1], parts[2], parts[3]

    def have(self, ts: str, urlkey: str) -> bool:
        return f"{ts}/{urlkey}" in self.got

    def _note(self, rec: dict) -> None:
        self.got[rec["k"]] = rec
        with self.gpath.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, separators=(",", ":")) + "\n")

    def capture(self, ts: str, urlkey: str) -> bytes | None:
        """The archived bytes of one capture, fetched once. None when the archive has no such page (kept as
        missing, not asked again) or the request failed this run (asked again on the next)."""
        k = f"{ts}/{urlkey}"
        g = self.got.get(k)
        if g:
            return self.read(g) if g.get("st") == "ok" else None
        if (self.dest / STOP_FILE).exists():
            raise Stop("stop file")
        self.served = None
        try:
            body = self.get(WEB.format(ts=ts, url=surt_url(urlkey)))
        except urllib.error.HTTPError as e:
            self._note({"k": k, "st": "missing", "code": e.code})
            return None
        except IOError as e:
            self.log(f"  skipped {k}: {e}"[:200])
            self.failed += 1
            return None
        name = hashlib.sha1(k.encode("utf-8")).hexdigest()[:20]
        f = f"pages/{name[:2]}/{name}.gz"
        (self.dest / f).parent.mkdir(parents=True, exist_ok=True)
        tmp = (self.dest / f).with_suffix(".tmp")
        tmp.write_bytes(gzip.compress(body, 6))
        tmp.replace(self.dest / f)
        m = re.search(r"/web/(\d{14})", self.served or "")
        self._note({"k": k, "st": "ok", "f": f, "ts": m.group(1) if m else ts})
        return body

    def read(self, g: dict) -> bytes | None:
        p = self.dest / g["f"]
        return gzip.decompress(p.read_bytes()) if p.exists() else None

    def pages(self):
        """Every capture held: (asked timestamp, urlkey, served timestamp, entry)."""
        for k, g in self.got.items():
            if g.get("st") == "ok":
                ts, key = k.split("/", 1)
                yield ts, key, g.get("ts") or ts, g


def surt_url(urlkey: str) -> str:
    """The address an index key stands for: 'com,example,forum)/index.php?topic=1.0' ->
    'http://forum.example.com/index.php?topic=1.0' (the archive finds the capture by the key either way)."""
    host, _, path = urlkey.partition(")")
    return "http://" + ".".join(reversed(host.split(","))) + (path or "/")


def url_surt(host: str) -> str:
    return ",".join(reversed(host.lower().split("."))) + ")"


def ts_utc(ts: str) -> str:
    """A capture timestamp (YYYYMMDDhhmmss, UTC) as ISO."""
    return f"{ts[:4]}-{ts[4:6]}-{ts[6:8]}T{ts[8:10]}:{ts[10:12]}:{ts[12:14]}Z"


def _text(fragment: str) -> str:
    t = re.sub(r"(?is)<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", fragment)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t).strip()


# ---- what a post carries: facts only -----------------------------------------------------------------------------

MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                      "september", "october", "november", "december"], 1)}
_MON3 = {m[:3]: i for m, i in MONTHS.items()}
_MON = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
# Notice numbers, as written. A NOTAM's series letter, four digits and year; an FAA flight restriction with its
# FDC, TFR or NOTAM label; a navigational warning with its area.
N_NOTAM = re.compile(r"(?<![A-Za-z0-9/])([A-Z]\d{4}/\d{2})(?![\d/])")
N_FDC = re.compile(r"\b(?:FDC|TFR|NOTAM)\s*(?:number|no\.?|#)?\s*:?\s*(\d/\d{4})(?!\d)", re.I)
N_NAV = re.compile(r"\b(HYDROLANT|HYDROPAC|HYDROARC|NAVAREA\s+(?:[IVX]{1,5}|\d{1,2}))\s+(\d{1,4}/\d{2,4})(?![\d/])", re.I)
W_SCRUB = re.compile(r"\b(scrub(?:bed|s)?|abort(?:ed|s)?|st(?:and(?:ing|s)?|ood)[- ]down|recycl(?:e|ed|ing))\b", re.I)
W_SLIP = re.compile(r"\b(slip(?:ped|s)?|delay(?:ed|s)?|postpon(?:e|ed|ement)|pushed (?:back|to)|moved (?:back|to|from)"
                    r"|resched(?:ule|uled)|no earlier than|NET)\b")
W_SLIP_I = re.compile(r"\b(slip(?:ped|s)?|delay(?:ed|s)?|postpon(?:e|ed|ement)|pushed (?:back|to)|moved (?:back|to)"
                      r"|resched(?:ule|uled))\b", re.I)
REASONS = (   # reason class, by the words a scrub or slip post uses near them; the first class that matches
    ("weather", re.compile(r"\b(weather|winds?|lightning|clouds?|cumulus|anvil|storms?|sea states?|seas|swell|"
                           r"rain|hurricane|typhoon|upper[- ]level)\b", re.I)),
    ("recovery", re.compile(r"\b(recovery (?:weather|conditions|zone|area)|drone ?ship|booster recovery)\b", re.I)),
    ("range", re.compile(r"\b(range (?:violation|issue|safety|is red|conflict)|boat in|fouled range|wayward boat|"
                         r"aircraft in the)\b", re.I)),
    ("payload", re.compile(r"\b(payload|spacecraft|satellite) (?:issue|problem|anomaly|delay|readiness)\b", re.I)),
    ("ground", re.compile(r"\b(ground (?:system|systems|equipment|side)|GSE|pad (?:issue|problem)|"
                          r"tower|umbilical|propellant loading|ground helium)\b", re.I)),
    ("vehicle", re.compile(r"\b(engine|valve|leak|sensor|helium|avionics|actuator|igniter|turbopump|"
                           r"second stage|first stage|booster|vehicle (?:issue|problem)|technical)\b", re.I)),
    ("regulatory", re.compile(r"\b(FAA|licen[cs]e|regulatory|approval)\b", re.I)),
)
D_MDY = re.compile(r"\b" + _MON + r"\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?\b", re.I)
D_DMY = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+" + _MON + r"(?:,?\s+(\d{4}))?(?![\d:])", re.I)
T_UTC = re.compile(r"\b(\d{1,2}):?(\d{2})(?::\d{2})?\s*(?:UTC|GMT|Z)\b")


def notices(text: str) -> list[str]:
    """Notice numbers in a text, as written, each once, in order: 'A1234/24', 'FDC 4/1234', 'HYDROLANT 123/24'."""
    found = [(m.start(), m.group(1)) for m in N_NOTAM.finditer(text)]
    found += [(m.start(), "FDC " + m.group(1)) for m in N_FDC.finditer(text)]
    found += [(m.start(), re.sub(r"\s+", " ", m.group(1).upper()) + " " + m.group(2)) for m in N_NAV.finditer(text)]
    out: list[str] = []
    for _, n in sorted(found):
        if n not in out:
            out.append(n)
    return out


def _month(word: str) -> int:
    return _MON3[word[:3].lower()]


def stated_dates(text: str, near: datetime) -> list[str]:
    """Calendar dates a text states with a month name, as YYYY-MM-DD, each once, in order. A date written without
    its year takes the year that puts it nearest `near` (the post's own time)."""
    found = []
    for rx, order in ((D_MDY, "mdy"), (D_DMY, "dmy")):
        for m in rx.finditer(text):
            mon, day, year = (m.group(1), m.group(2), m.group(3)) if order == "mdy" else (m.group(2), m.group(1), m.group(3))
            try:
                mo, d = _month(mon), int(day)
                if year:
                    dt = datetime(int(year), mo, d, tzinfo=timezone.utc)
                else:
                    cands = []
                    for y in (near.year - 1, near.year, near.year + 1):
                        try:
                            cands.append(datetime(y, mo, d, tzinfo=timezone.utc))
                        except ValueError:
                            continue
                    dt = min(cands, key=lambda c: abs((c - near).total_seconds()))
            except (ValueError, KeyError):
                continue
            found.append((m.start(), dt.strftime("%Y-%m-%d")))
    out: list[str] = []
    for _, d in sorted(found):
        if d not in out:
            out.append(d)
    return out


def carries(text: str, at: datetime | None = None) -> dict:
    """What a post's own words carry (quoted earlier posts already removed): notice numbers; `scrub` or `slip` when
    it uses one of those words; with either, the reason class its words point at and the dates it states. Empty when
    it carries none of these. The text itself is not returned."""
    out: dict = {}
    ns = notices(text)
    if ns:
        out["notices"] = ns
    scrub, slip = W_SCRUB.search(text), W_SLIP_I.search(text)
    if scrub:
        out["scrub"] = True
    if slip:
        out["slip"] = True
    if scrub or slip:
        out["reason_kind"] = next((k for k, rx in REASONS if rx.search(text)), "not_stated")
        if at is not None:
            ds = stated_dates(text, at)
            if ds:
                out["dates"] = ds[:4]
    return out


# ---- engines ------------------------------------------------------------------------------------------------------

class Engine:
    """How one forum software lays out its addresses and pages. Subclass, then register() a Source that uses it.

    Addresses are index keys ('com,example,forum)/index.php?topic=1.0': host reversed, lower case, as the CDX API
    lists them). Times are returned as the page writes them, as naive datetimes in the forum's clock; the Source
    turns them into UTC. `parse_thread` returns each post's own words as `text` for carries(); the caller drops it.
    """
    name = ""
    prefixes: tuple[tuple[str, str], ...] = ()   # (cache name, path prefix under the host) for each CDX listing

    def kind(self, urlkey: str) -> tuple | None:
        """('thread', thread id, page token) | ('board', board id, offset) | ('index',) | None for anything else."""
        raise NotImplementedError

    def parse_index(self, page: str) -> list[dict]:
        """The forum's front page: [{board, name}]."""
        raise NotImplementedError

    def parse_board(self, page: str) -> dict | None:
        """A board's thread list: {board, name, threads: [{thread, title, replies, sticky}]}."""
        raise NotImplementedError

    def parse_thread(self, page: str, shown: datetime | None = None) -> dict | None:
        """A page of a thread: {thread, board, board_name, title, posts: [{post, n, time, edited, text}]}. `shown`
        is the capture's time in the forum's clock, for pages that write "Today"."""
        raise NotImplementedError

    def thread_url(self, host: str, thread: str) -> str:
        raise NotImplementedError

    def post_url(self, host: str, thread: str, post: str) -> str:
        raise NotImplementedError


class Source:
    """One forum: where it is, which engine reads it, which boards hold launch threads, and its clock."""

    def __init__(self, name: str, host: str, engine: Engine, label: str, boards: dict[str, str] | None = None,
                 utc_offset=0.0, lang: str = "en", prefix: str | None = None, clock_note: str = "",
                 recent_from: int | None = None, want=None):
        self.name, self.host, self.engine, self.label = name, host, engine, label
        self.boards = dict(boards or {})   # board id -> name: the boards whose threads are read, richest first
        self.recent_from = recent_from     # thread numbers from here on are looked at one by one (no board list needed)
        self.want = want or wanted         # which thread titles are launch threads
        self.utc_offset = utc_offset       # hours east of UTC of the times pages show, or a function of the naive time
        self.lang = lang
        self.prefix = prefix or name       # the report id prefix
        self.clock_note = clock_note

    def offset(self, naive: datetime) -> float:
        return self.utc_offset(naive) if callable(self.utc_offset) else float(self.utc_offset)

    def utc(self, naive: datetime | None) -> datetime | None:
        if naive is None:
            return None
        return (naive - timedelta(hours=self.offset(naive))).replace(tzinfo=timezone.utc)

    def shown(self, ts: str) -> datetime:
        """A capture's time in the forum's clock (naive)."""
        t = datetime.strptime(ts, "%Y%m%d%H%M%S")
        return t + timedelta(hours=self.offset(t))


SOURCES: dict[str, Source] = {}


def register(source: Source) -> Source:
    SOURCES[source.name] = source
    return source


def load_plugins() -> list[str]:
    """Import every launch/forum_<name>.py, each of which registers its own Source."""
    pkg = importlib.import_module(__package__)
    names = sorted(m.name for m in pkgutil.iter_modules(pkg.__path__) if m.name.startswith("forum_"))
    for n in names:
        importlib.import_module(f"{__package__}.{n}")
    return names


def iso(t: datetime | None) -> str | None:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ") if t else None


# ---- Simple Machines Forum 2.0 ------------------------------------------------------------------------------------

_AMPM = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4}),?\s+(\d{1,2}):(\d{2})(?::\d{2})?\s*([AaPp][Mm])?")
_DMON = re.compile(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*,?\s+(\d{4}),?\s+(\d{1,2}):(\d{2})(?::\d{2})?\s*([AaPp][Mm])?")
_MONTHD = re.compile(r"([A-Za-z]{3})[a-z]*\s+(\d{1,2}),\s+(\d{4}),\s+(\d{1,2}):(\d{2})(?::\d{2})?\s*([AaPp][Mm])?")
_REL = re.compile(r"(Today|Yesterday)\W+at\s+(\d{1,2}):(\d{2})(?::\d{2})?\s*([AaPp][Mm])?", re.I)


def _hour(h: str, ampm: str | None) -> int:
    hh = int(h)
    if ampm:
        hh = hh % 12 + (12 if ampm.lower() == "pm" else 0)
    return hh


def page_time(text: str, shown: datetime | None = None) -> datetime | None:
    """A time as an SMF page writes it, naive, in the forum's clock: '05/18/2024 01:38 am', '18 May, 2024 01:38',
    'May 18, 2024, 01:38:00 am', or 'Today at 06:28 pm' against the capture's own time."""
    t = _text(text)
    try:
        m = _AMPM.search(t)
        if m:
            return datetime(int(m.group(3)), int(m.group(1)), int(m.group(2)), _hour(m.group(4), m.group(6)), int(m.group(5)))
        m = _DMON.search(t)
        if m and m.group(2).lower() in _MON3:
            return datetime(int(m.group(3)), _MON3[m.group(2).lower()], int(m.group(1)), _hour(m.group(4), m.group(6)), int(m.group(5)))
        m = _MONTHD.search(t)
        if m and m.group(1).lower() in _MON3:
            return datetime(int(m.group(3)), _MON3[m.group(1).lower()], int(m.group(2)), _hour(m.group(4), m.group(6)), int(m.group(5)))
        m = _REL.search(t)
        if m and shown:
            day = shown.date() - timedelta(days=1 if m.group(1).lower() == "yesterday" else 0)
            return datetime(day.year, day.month, day.day, _hour(m.group(2), m.group(4)), int(m.group(3)))
    except ValueError:
        return None
    return None


_Q_FROM = re.compile(r'(?is)<div class="quoteheader">\s*<div class="topslice_quote">\s*<a [^>]*>\s*Quote from:.*?</a>\s*</div>\s*</div>\s*'
                     r'(?=<blockquote\b)')
_BQ = re.compile(r"(?i)<(/?)blockquote\b[^>]*>")


def own_words(body: str) -> str:
    """A post's body as text, without the earlier posts it quotes (a quote that names a post: 'Quote from: ...').
    A quote with no post named stays: that is how notice texts and outside material are pasted."""
    while True:
        m = _Q_FROM.search(body)
        if not m:
            break
        depth, end = 0, None
        for b in _BQ.finditer(body, m.end()):
            depth += -1 if b.group(1) else 1
            if depth == 0:
                end = b.end()
                break
        body = body[:m.start()] + " " + (body[end:] if end else "")
    return _text(body)


class Smf(Engine):
    """Simple Machines Forum 2.0. A thread page is index.php?topic=<thread>.<offset> (or .msg<post>, which shows
    the page holding that post); a board's list is index.php?board=<board>.<offset>. Print and action addresses
    are not read. Two layouts are read: the full one, where every post has its own subject line (a reply's subject
    is 'Re: ' and the thread's title when the reply was written), and the SMF4Mobile one some crawls were served,
    which has post times but no subject lines."""
    name = "smf"
    # the third listing: addresses that carry a visitor's session id before the topic or board
    prefixes = (("board", "index.php?board="), ("topic", "index.php?topic="), ("phpsessid", "index.php?phpsessid="))
    _TOPIC = re.compile(r"^topic=(\d+)(?:\.(\d+|msg\d+))?$")
    _BOARD = re.compile(r"^board=(\d+)(?:\.(\d+))?$")
    _SKIP = re.compile(r"^(?:action=|wap|wap2|imode|prev_next=|theme=|thememode=|sort=|desc$|asc$|nowap|start=)")

    @staticmethod
    def _page(token: str | None) -> str:
        """A page token as the planner keys it: ".00", ".060" and ".01" are pages 0, 60 and 1."""
        return str(int(token)) if token and token.isdigit() else token or "0"

    def kind(self, urlkey: str) -> tuple | None:
        path = urlkey.partition(")")[2]
        if path in ("/", "/index.php"):
            return ("index",)
        if not path.startswith("/index.php?"):
            return None
        hit, whole = None, False
        for part in re.split(r"[;&]", path[len("/index.php?"):]):
            if part == "all":
                whole = True
            if not part or part.startswith("phpsessid=") or part in ("all", "topicseen", "new", "nowap"):
                continue
            if self._SKIP.match(part):
                return None
            m = self._TOPIC.match(part)
            if m and not hit:
                hit = ("thread", m.group(1), self._page(m.group(2)))
                continue
            m = self._BOARD.match(part)
            if m and not hit:
                hit = ("board", m.group(1), self._page(m.group(2)))
                continue
            return None   # any other parameter: not a plain page
        if hit and whole and hit[0] == "thread":
            return ("thread", hit[1], "all")   # the whole thread on one page, where the forum allows it
        return hit

    def thread_url(self, host: str, thread: str) -> str:
        return f"https://{host}/index.php?topic={thread}.0"

    def post_url(self, host: str, thread: str, post: str) -> str:
        return f"https://{host}/index.php?topic={thread}.msg{post}#msg{post}"

    # -- pages --
    _NAV = re.compile(r'(?s)<div class="navigate_section">(.*?)</div>')
    _NAV_A = re.compile(r'(?s)<a [^>]*href="([^"]*)"[^>]*>\s*<span>(.*?)</span>')
    _POST = re.compile(r'(?s)<h5 id="subject_(\d+)">\s*<a [^>]*>(.*?)</a>\s*</h5>\s*<div class="smalltext">(.*?)</div>')
    _EDIT = r'(?s)id="modified_%s">\s*(?:&#171;|\u00ab)\s*<em>\s*Last Edit:(.*?)\bby\b'
    _PAGES = re.compile(r'(?s)<div class="pagelinks[^"]*">(.*?)</div>')
    _M_POST = re.compile(r'(?s)<li class="ui-li-static ui-li-has-alt"[^>]*>\s*<div[^>]*>(.*?)<span class="ui-li-desc"[^>]*>\s*by\s*</span>'
                         r'.*?<span class="ui-li-desc"[^>]*>\s*on\s+(.*?)</span>\s*</div>\s*</li>\s*<li[^>]*>\s*<a id="msg(\d+)">')
    _M_BOARD = re.compile(r'<a href="[^"]*[?&;]board=(\d+)\.\d+"[^>]*class="ui-btn-left"')
    _ROW = re.compile(r'(?s)<span id="msg_(\d+)">\s*<a href="[^"]*[?&;]topic=(\d+)\.0"[^>]*>(.*?)</a>\s*</span>(.*?)(?=<span id="msg_\d+">|</table>|$)')
    _IDX = re.compile(r'(?s)<a class="subject" href="[^"]*[?&;]board=(\d+)\.0"[^>]*>(.*?)</a>')

    @staticmethod
    def mobile(page: str) -> bool:
        return 'id="jqm"' in page[:6000]

    def _where(self, page: str) -> tuple[str | None, str | None, str | None, str | None]:
        """From the full layout's breadcrumb: (board id, board name, thread id, the last crumb's text)."""
        m = self._NAV.search(page)
        board = name = thread = last = None
        for href, text in self._NAV_A.findall(m.group(1) if m else ""):
            href = html.unescape(href)
            b = re.search(r"[?&;]board=(\d+)", href)
            t = re.search(r"[?&;]topic=(\d+)", href)
            last = _text(text)
            if b:
                board, name = b.group(1), last
            if t:
                thread = t.group(1)
        return board, name, thread, last

    def parse_index(self, page: str) -> list[dict]:
        return [{"board": b, "name": _text(n)} for b, n in self._IDX.findall(page)]

    def parse_board(self, page: str) -> dict | None:
        board, name, _, _ = self._where(page)
        if self.mobile(page) or not board:
            return None
        threads = []
        for first, thread, title, rest in self._ROW.findall(page):
            r = re.search(r"([\d,]+)\s+Replies", rest)
            threads.append({"thread": thread, "title": _text(title), "first_post": first,
                            "replies": int(r.group(1).replace(",", "")) if r else None})
        return {"board": board, "name": name, "threads": threads}

    def parse_thread(self, page: str, shown: datetime | None = None) -> dict | None:
        return self._thread_mobile(page, shown) if self.mobile(page) else self._thread_full(page, shown)

    def _thread_full(self, page: str, shown: datetime | None) -> dict | None:
        board, name, thread, title = self._where(page)
        heads = list(self._POST.finditer(page))
        if not thread or not heads:
            return None
        posts = []
        for i, m in enumerate(heads):
            post, subject, when = m.group(1), _text(m.group(2)), m.group(3)
            n = re.search(r"Reply\s+#(\d+)", _text(when))
            start = page.find(f'id="msg_{post}"', m.end())
            body = ""
            if start >= 0:
                start = page.find(">", start) + 1
                ends = [e for e in (page.find('<div class="moderatorbar">', start), page.find(f'id="msg_{post}_footer"', start),
                                    heads[i + 1].start() if i + 1 < len(heads) else -1) if e >= 0]
                body = page[start:min(ends)] if ends else page[start:start + 60000]
            e = re.search(self._EDIT % post, page[m.end():m.end() + len(body) + 4000])
            posts.append({"post": post, "n": int(n.group(1)) if n else 0, "time": page_time(when, shown),
                          "edited": page_time(e.group(1), shown) if e else None, "subject": subject,
                          "text": own_words(body), "links": self._links(body, thread)})
        nav = self._PAGES.search(page)
        offsets = sorted({int(x) for x in re.findall(r"[?&;]topic=%s\.(\d+)" % thread, nav.group(1))}) if nav else []
        return {"thread": thread, "board": board, "board_name": name, "title": title, "layout": "full",
                "posts": posts, "offsets": offsets}

    def _thread_mobile(self, page: str, shown: datetime | None) -> dict | None:
        heads = list(self._M_POST.finditer(page))
        t = re.search(r"(?s)<h1>(.*?)</h1>", page)
        th = re.search(r"topic(?:%3D|=)(\d+)", page[page.find("thememode=full"):][:300]) if "thememode=full" in page else None
        if not heads or not t:
            return None
        b = self._M_BOARD.search(page)
        posts = []
        for i, m in enumerate(heads):
            label, when, post = _text(m.group(1)), m.group(2), m.group(3)
            n = re.match(r"#(\d+)$", label)
            start = m.end()
            end = heads[i + 1].start() if i + 1 < len(heads) else page.find("</ul>", start)
            body = page[start:end if end >= 0 else start + 60000]
            posts.append({"post": post, "n": int(n.group(1)) if n else 0, "time": page_time(when, shown), "edited": None,
                          "subject": None, "text": own_words(body), "links": self._links(body, th.group(1) if th else None)})
        return {"thread": th.group(1) if th else None, "board": b.group(1) if b else None, "board_name": None,
                "title": _text(t.group(1)), "layout": "mobile", "posts": posts, "offsets": []}

    @staticmethod
    def _links(body: str, own: str | None) -> list[list[str]]:
        """Posts in other threads that a post's own words link to: [[thread, post]]."""
        out = []
        cut = _Q_FROM.sub(" ", body)
        for t, p in re.findall(r'href="[^"]*[?&;]topic=(\d+)\.msg(\d+)', cut):
            if t != own and [t, p] not in out:
                out.append([t, p])
        return out[:8]


# ---- thread titles -------------------------------------------------------------------------------------------------

_T_MDY = re.compile(r"\b" + _MON + r"\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b", re.I)
_T_DMY = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+" + _MON + r",?\s+(\d{4})\b", re.I)
_T_TIME = re.compile(r"(?<![\d:])(\d{1,2}):?(\d{2})(?::\d{2}(?:\.\d+)?)?\s*(?:UTC|GMT|Z\b)|\b(?:UTC|GMT)\s*(\d{1,2}):(\d{2})", re.I)
_WANT = re.compile(r"\b20[0-3]\d\b|\bNET\b|\bNOTAMs?\b")


def wanted(title: str) -> bool:
    """A launch thread, by its title: it carries a year, 'NET' or 'NOTAM'."""
    return bool(_WANT.search(title or ""))


def read_title(title: str) -> dict:
    """What a thread title gives: the launch date (YYYY-MM-DD) when it is written with its year, the UTC time
    (HH:MM) when one stands beside it, and the vehicle (programs.vehicle's name). Each None when not given."""
    from . import programs as P
    t = re.sub(r"\s+", " ", title or "")
    date, span = None, (0, 0)
    for rx, order in ((_T_DMY, "dmy"), (_T_MDY, "mdy")):
        m = rx.search(t)
        if not m:
            continue
        mon, day, year = (m.group(2), m.group(1), m.group(3)) if order == "dmy" else (m.group(1), m.group(2), m.group(3))
        try:
            date, span = datetime(int(year), _month(mon), int(day)).strftime("%Y-%m-%d"), m.span()
            break
        except (ValueError, KeyError):
            continue
    time_ = None
    if date:
        for x in _T_TIME.finditer(t):
            if x.start() < span[1] and x.end() > span[0]:
                continue   # inside the date: the year is not a time
            hh, mm = (x.group(1), x.group(2)) if x.group(1) else (x.group(3), x.group(4))
            if int(hh) < 24 and int(mm) < 60:
                time_ = f"{int(hh):02d}:{mm}"
                break
    veh = None
    up = re.sub(r"\bFH\b", "FALCON HEAVY", t.upper())
    for w in re.finditer(r"(?<![A-Z0-9])[A-Z]", up):
        seg = up[w.start():]
        for rx, out in P._V:
            m = rx.match(seg)
            if m:
                veh = out(m) if callable(out) else out
                break
        if veh:
            break
    return {"date": date, "time": time_, "vehicle": veh}


# ---- what the folder holds ---------------------------------------------------------------------------------------

def decode(body: bytes) -> str:
    m = re.search(rb"charset=[\"']?([\w-]+)", body[:3000])
    enc = (m.group(1).decode("ascii", "replace") if m else "utf-8").lower()
    try:
        return body.decode(enc, "replace")
    except LookupError:
        return body.decode("utf-8", "replace")


def read_capture(src: Source, ts: str, urlkey: str, served: str, body: bytes) -> dict | None:
    """One held capture as facts: a thread page ({kind: thread, thread, token, ts, board, title, layout, posts,
    offsets}) or a board list ({kind: board, board, offset, ts, name, threads}). Post text is turned into
    carries() here and dropped."""
    k = src.engine.kind(urlkey)
    if not k or k[0] not in ("thread", "board"):
        return None
    page = decode(body)
    if k[0] == "board":
        d = src.engine.parse_board(page)
        return {"kind": "board", "board": k[1], "offset": k[2], "ts": served, "name": (d or {}).get("name"),
                "threads": (d or {}).get("threads") or [], "read": bool(d)}
    d = src.engine.parse_thread(page, src.shown(served))
    out = {"kind": "thread", "thread": k[1], "token": k[2], "ts": served, "asked": ts, "key": urlkey, "read": bool(d), "posts": [],
           "board": None, "board_name": None, "title": None, "layout": None, "offsets": []}
    if not d or (d.get("thread") and d["thread"] != k[1]):
        out["read"] = False   # an error page, or the archive served another thread's page
        return out
    out.update({x: d.get(x) for x in ("board", "board_name", "title", "layout", "offsets")})
    for p in d["posts"]:
        at = src.utc(p["time"])
        out["posts"].append({"post": p["post"], "n": p["n"], "t": iso(at), "e": iso(src.utc(p["edited"])),
                             "s": p.get("subject"), "c": carries(p["text"], at), "l": p.get("links") or []})
    return out


class Held:
    """Everything read from the folder so far, by thread and by board."""

    def __init__(self, src: Source):
        self.src = src
        self.threads: dict[str, list[dict]] = {}
        self.boards: dict[str, list[dict]] = {}
        self.layout_by_month: dict[str, list[int]] = {}   # capture month -> [full, mobile]
        self.listed: dict[str, dict] = {}                 # thread -> {title, board} from board lists

    def add(self, d: dict | None) -> None:
        if not d:
            return
        if d["kind"] == "board":
            self.boards.setdefault(d["board"], []).append(d)
            for t in d["threads"]:
                old = self.listed.get(t["thread"])
                if not old or old["ts"] < d["ts"]:
                    self.listed[t["thread"]] = {"title": t["title"], "board": d["board"], "ts": d["ts"]}
            return
        self.threads.setdefault(d["thread"], []).append(d)
        if d["read"]:
            c = self.layout_by_month.setdefault(d["ts"][:6], [0, 0])
            c[0 if d["layout"] == "full" else 1] += 1

    def full_odds(self, ts: str) -> float:
        f, m = self.layout_by_month.get(ts[:6], (0, 0))
        return (f + 1) / (f + m + 2)

    def board_of(self, thread: str) -> str | None:
        for d in self.threads.get(thread, []):
            if d.get("board"):
                return d["board"]
        return (self.listed.get(thread) or {}).get("board")

    def title_of(self, thread: str) -> str | None:
        ds = [d for d in self.threads.get(thread, []) if d.get("title")]
        if ds:
            return max(ds, key=lambda d: d["ts"])["title"]
        return (self.listed.get(thread) or {}).get("title")

    def is_wanted(self, thread: str) -> bool:
        return self.board_of(thread) in self.src.boards and self.src.want(self.title_of(thread) or "")


def hold(arch: Archive, src: Source, log=print) -> Held:
    h = Held(src)
    n = 0
    for ts, key, served, g in arch.pages():
        body = arch.read(g)
        if body is not None:
            h.add(read_capture(src, ts, key, served, body))
            n += 1
    log(f"  holding {n} captures: {len(h.threads)} threads, {len(h.boards)} boards")
    return h


def listing(arch: Archive, src: Source, since: str | None = None) -> dict:
    """The archive's captures, from the CDX listings: threads {id: {token: [(timestamp, urlkey)]}} and the same for
    the source's boards (status 200 only)."""
    threads: dict[str, dict] = {}
    boards: dict[str, dict] = {}
    host = url_surt(src.host)
    for name, prefix in src.engine.prefixes:
        for key, ts, status, _ in arch.cdx(name, f"{src.host}/{prefix}", since):
            if status != "200" or not key.startswith(host):
                continue
            k = src.engine.kind(key)
            if not k or len(k) < 3:
                continue
            if k[0] == "thread":
                threads.setdefault(k[1], {}).setdefault(k[2], []).append((ts, key))
            elif k[0] == "board" and k[1] in src.boards:
                boards.setdefault(k[1], {}).setdefault(k[2], []).append((ts, key))
    return {"threads": threads, "boards": boards}


# ---- fetch --------------------------------------------------------------------------------------------------------

MAX_PAGES = 60     # pages read of one thread (about 1,200 posts), from its start
STRIDE = 20        # posts on a page when a thread's own pages do not say


def _pick(h: Held, caps: list, tried: set) -> tuple | None:
    """The capture to ask for next: the one most likely in the full layout (by what its month has shown), then
    the latest."""
    left = [c for c in caps if c[0] not in tried]
    return max(left, key=lambda c: (round(h.full_odds(c[0]), 1), c[0])) if left else None


def fetch(src: Source, dest: Path, extra: list[str] | None = None, budget: int | None = None, log=print,
          opener=None, pause: float = PAUSE, stages: tuple = ("recent", "boards", "threads"),
          max_pages: int = MAX_PAGES, sleep=time.sleep) -> dict:
    """Fetch what is not yet held, richest first; stops cleanly on the STOP file or when `budget` requests are
    used. `extra`: thread numbers to read whatever their board (threads already linked from Launch)."""
    arch = Archive(dest, opener=opener, pause=pause, log=log, budget=budget, sleep=sleep)
    lst = listing(arch, src)
    h = hold(arch, src, log)
    done = {"asked": 0, "threads_completed": 0}

    def get(ts: str, key: str) -> dict | None:
        body = arch.capture(ts, key)
        done["asked"] += 1
        if body is None:
            return None
        d = read_capture(src, ts, key, (arch.got.get(f"{ts}/{key}") or {}).get("ts") or ts, body)
        h.add(d)
        if done["asked"] % 200 == 0:
            log(f"  {done['asked']} asked this run, {arch.requests} requests, {len(h.threads)} threads held")
        return d

    def asked(caps: list) -> set:
        return {ts for ts, key in caps if arch.have(ts, key)}

    def complete(thread: str) -> None:
        tokens = lst["threads"].get(thread) or {}
        if not tokens:
            return
        numeric = sorted(int(t) for t in tokens if t.isdigit())
        for _ in range(4 * max_pages):
            pages = [d for d in h.threads.get(thread, []) if d["read"]]
            covered = {p["n"] for d in pages for p in d["posts"]}
            full = {p["n"] for d in pages if d["layout"] == "full" for p in d["posts"]}
            stride = STRIDE
            offs = sorted({o for d in pages for o in d["offsets"]})
            if len(offs) > 1:
                stride = min(b - a for a, b in zip(offs, offs[1:]))
            limit = max_pages * stride
            target = None
            if not pages and "all" in tokens and not asked(tokens["all"]):
                target = ("all", _pick(h, tokens["all"], set()))
            if not target:
                # a numbered page whose first post is not held; then one held only in the mobile layout (one retry,
                # two for the first page)
                for o in numeric:
                    if o >= limit:
                        break
                    caps, tried = tokens[str(o)], asked(tokens[str(o)])
                    if o not in covered and len(tried) < 3:
                        target = (str(o), _pick(h, caps, tried))
                    elif o in covered and o not in full and len(tried) < (3 if o == 0 else 2):
                        c = _pick(h, caps, tried)
                        target = (str(o), c) if c and h.full_odds(c[0]) >= 0.3 else None
                    if target and target[1]:
                        break
                    target = None
            if not target:
                # posts between held pages: a capture addressed by a post number that falls in the gap
                ids = sorted((int(p["post"]), p["n"]) for d in pages for p in d["posts"])
                msgs = sorted(int(t[3:]) for t in tokens if t.startswith("msg") and not asked(tokens[t]))
                last_n = max(covered) if covered else -1
                top = max([last_n] + offs) if offs else last_n
                for (a, na), (b, nb) in zip(ids, ids[1:] + [(10 ** 12, top + 1 if top > last_n else last_n + 1)]):
                    if nb - na > 1 and na + 1 < limit:
                        c = next((m for m in msgs if a < m < b), None)
                        if c is not None:
                            target = (f"msg{c}", _pick(h, tokens[f"msg{c}"], set()))
                            break
                if not target and not pages:
                    first = next((t for t in sorted(tokens) if not asked(tokens[t])), None)
                    target = (first, _pick(h, tokens[first], set())) if first else None
            if not target or not target[1]:
                break
            get(*target[1])
        done["threads_completed"] += 1

    try:
        if "recent" in stages and src.recent_from:
            for t in sorted((t for t in lst["threads"] if int(t) >= src.recent_from), key=int, reverse=True):
                if t in h.threads:
                    continue
                tokens = lst["threads"][t]
                tok = "0" if "0" in tokens else "all" if "all" in tokens else sorted(tokens)[0]
                c = _pick(h, tokens[tok], set())
                if c:
                    get(*c)
        if "boards" in stages:
            for b in src.boards:
                for off in sorted(lst["boards"].get(b) or {}, key=int):
                    caps = lst["boards"][b][off]
                    if not asked(caps):
                        get(*max(caps))
        if "threads" in stages:
            want = {t for t in set(h.threads) | set(h.listed) if h.is_wanted(t)} | set(extra or [])
            order = sorted(want, key=lambda t: (0 if src.recent_from and int(t) >= src.recent_from else
                                                1 if t in set(extra or []) else 2, -int(t)))
            log(f"  {len(order)} launch threads to complete")
            for t in order:
                complete(t)
        done["stopped"] = None
    except Stop as e:
        done["stopped"] = str(e)
    done.update({"requests": arch.requests, "failed": arch.failed, "held": len(arch.got),
                 "threads": len(h.threads), "boards": len(h.boards)})
    return done


# ---- build: each launch thread as facts, joined to a launch, and its report records -------------------------------

JOIN_HOURS = 3     # a timed title joins the nearest launch this close (catalog.NSF_HOURS)
_RE_PREFIX = re.compile(r"^(?:\s*(?:re|aw|sv)\s*:\s*)+", re.I)
_OUTCOME = re.compile(r"\b(SUCCESS(?:FUL)?|FAILURE|FAILED|PARTIAL (?:SUCCESS|FAILURE)|ANOMALY)\b", re.I)
SOURCE_NOTE = ("Archived copies (web.archive.org) of the forum's launch threads, read by a script: thread titles, "
               "post times and links, notice numbers, and scrub or slip words with the reason class and dates they "
               "state; no post text and no member's name. {clock} A reply's subject keeps the thread's title as it "
               "stood when the reply was written, so a title is dated by the first held reply that carries it "
               "(time_basis source); a title seen only on a capture is dated by that capture (time_basis capture). "
               "A post that shows an edit is dated by the edit (time_basis edit).")


def _bare(subject: str | None) -> str:
    return re.sub(r"\s+", " ", _RE_PREFIX.sub("", subject or "")).strip()


def thread_posts(caps: list[dict]) -> dict[str, dict]:
    """One thread's posts by post id, each as the earliest held capture shows it. A post that carries nothing there
    and something in a later capture was edited in between: the later copy, with its edit time, is kept."""
    posts: dict[str, dict] = {}
    for d in sorted((d for d in caps if d["read"]), key=lambda d: d["ts"]):
        for p in d["posts"]:
            q = posts.get(p["post"])
            cur = {**p, "cap": d["ts"], "key": d.get("key")}
            if q is None:
                posts[p["post"]] = cur
            else:
                if q.get("s") is None and p.get("s"):
                    q["s"] = p["s"]       # read again in the full layout: its subject line
                if not q["c"] and p["c"]:
                    q.update({"c": p["c"], "e": p["e"], "cap": d["ts"], "key": d.get("key")})
    return posts


def title_history(posts: dict[str, dict], caps: list[dict]) -> list[dict]:
    """The thread's titles in order: [{title, at, basis, post|None, cap, key}]. From the replies' subject lines
    ('Re: ' and the title when the reply was written): runs of one title, where a lone reply between two runs of
    the same title (A, X, A) and a lone last reply that no capture's title confirms are dropped, being a subject the
    member typed. Then each title a capture shows that no reply carries, dated by the earliest such capture."""
    replies = sorted((p for p in posts.values() if p.get("t") and p.get("s") and p["n"] != 0
                      and _RE_PREFIX.match(p["s"])), key=lambda p: (p["t"], int(p["post"])))
    runs: list[dict] = []
    for p in replies:
        t = _bare(p["s"])
        if runs and runs[-1]["title"] == t:
            runs[-1]["n"] += 1
        else:
            runs.append({"title": t, "n": 1, "p": p})
    shown = sorted(((d["ts"], _bare(d["title"]), d.get("key")) for d in caps if d["read"] and d.get("title")))
    shown_titles = {t for _, t, _ in shown}
    kept: list[dict] = []
    for i, r in enumerate(runs):
        lone = r["n"] == 1 and r["title"] not in shown_titles
        between = 0 < i < len(runs) - 1 and runs[i - 1]["title"] == runs[i + 1]["title"]
        if lone and (between or i == len(runs) - 1):
            continue
        if kept and kept[-1]["title"] == r["title"]:
            continue
        kept.append(r)
    out = [{"title": r["title"], "at": r["p"]["t"], "basis": "source", "post": r["p"]["post"], "cap": r["p"]["cap"],
            "key": r["p"]["key"]} for r in kept]
    seen = {r["title"] for r in kept}
    for ts, t, key in shown:
        if t and t not in seen:
            seen.add(t)
            out.append({"title": t, "at": None, "basis": "capture", "post": None, "cap": ts, "key": key})
    return sorted(out, key=lambda x: x["at"] or ts_utc(x["cap"]))


def launch_candidates(recs: list[dict]) -> list[tuple]:
    """(record, lift-off time) of every flown launch in the History list (site/data/launches.json records)."""
    from . import catalog as C
    out = []
    for r in recs or []:
        if r.get("status") == "launched" and r.get("time"):
            t = C._dt(r["time"])
            if t:
                out.append((r, t))
    return out


def join_title(cands: list[tuple], title: str) -> tuple[dict | None, str | None]:
    """The launch a thread title names, by catalog.nsf_join()'s rules, for every country: a title with a date and
    a UTC time joins the nearest launch within JOIN_HOURS whose vehicle is not another; a title with a date and a
    vehicle but no time joins the day's only launch of that vehicle sharing a payload word (or the only one within a
    day); an undated title joins nothing. (record, 'timed' | 'dated') or (None, None)."""
    from . import catalog as C, programs as P
    x = read_title(title)
    if not x["date"]:
        return None, None
    day = datetime.fromisoformat(x["date"]).replace(tzinfo=timezone.utc)
    if x["time"]:
        at = day + timedelta(hours=int(x["time"][:2]), minutes=int(x["time"][3:]))
        c = sorted((abs((t - at).total_seconds()) / 3600, r["id"], r) for r, t in cands
                   if abs((t - at).total_seconds()) <= JOIN_HOURS * 3600
                   and not C._other_vehicle(x["vehicle"], P.vehicle(r.get("vehicle"))))
        return (c[0][2], "timed") if c else (None, None)
    if not x["vehicle"]:
        return None, None
    words = C._words(re.split(r"\s+[-:|]\s+|,", title)[0]) or C._words(title)
    c = [(r, t) for r, t in cands if abs((t.date() - day.date()).days) <= 1 and r.get("vehicle")
         and not C._other_vehicle(x["vehicle"], P.vehicle(r.get("vehicle"))) and words & C._payload_words(r)]
    same = [r for r, t in c if t.date() == day.date()]
    best = same[0] if len(same) == 1 else c[0][0] if len(c) == 1 else None
    return (best, "dated") if best else (None, None)


def _net(x: dict) -> tuple[str | None, str | None]:
    if not x.get("date"):
        return None, None
    return (f"{x['date']}T{x['time']}:00Z", "minute") if x.get("time") else (f"{x['date']}T00:00:00Z", "day")


def _moved(prev: dict | None, x: dict) -> bool:
    """Whether a title's launch date or stated time differs from the title before it. A time added to the same date, or
    dropped from it, moves nothing."""
    if not (prev and x["date"] and prev["date"]):
        return False
    return x["date"] != prev["date"] or bool(x["time"] and prev["time"] and x["time"] != prev["time"])


def build(src: Source, h: Held, recs: list[dict], extra: list[str] | None = None, run: str | None = None,
          at: str | None = None, since: str | None = None, withheld=None) -> tuple[dict, list[dict]]:
    """(doc, report records) from what the folder holds. doc: every launch thread (a launch board's thread with a
    launch title, and each thread in `extra`) with its link, board, title history, first post time, the launch it
    joins, and the posts that carry a notice number, a scrub or slip word or a link to another thread's post. The
    records (`reports/2`, launch/reports.py) are made for threads that join a launch or whose title gives a date:
    one per title (claim announcement for the first, slip when the date or a stated time moved, outcome or scrub when
    the title says so, else other; `_moved`), one per notice-carrying post, and one per scrub or slip post written
    before the launch. Everything is rebuilt from the raw pages each time, so a rerun after a longer fetch takes in the new captures.
    `since` (YYYY-MM-DD) leaves out threads of launches before that day, by the joined launch's time, else the latest
    title's date, else the first post; `counts.before_since` says how many. A thread with none of the three stays.
    `withheld` (a function of a title, true when the title may not be published) leaves out a thread that makes no
    record (no launch joined, no date in its title) when one of its titles fails it; `counts.withheld` says how many."""
    eng, run = src.engine, run or f"{src.name}-wayback"
    cands = launch_candidates(recs)
    extra_set = set(extra or [])
    threads, records = [], []
    counts = {"threads_held": len(h.threads), **({"before_since": 0} if since else {}),
              **({"withheld": 0} if withheld else {}), "launch_threads": 0,
              "dated": 0, "joined": 0, "titles": 0,
              "title_changes": 0, "posts_read": 0, "posts_kept": 0, "records": 0}

    def show(cap: str, key: str | None, thread: str) -> str:
        return SHOW.format(ts=cap, url=surt_url(key) if key else eng.thread_url(src.host, thread))

    def base(id_, url, archive_url, title, claim, lh):
        return {"id": id_, "kind": "forum", "platform": "forum", "publisher": src.label, "author_kind": "member",
                "url": url, "archive_url": archive_url, "title": title[:200], "title_kind": "source", "claim": claim,
                "lang": src.lang, "launch_hint": lh, "via": "archive", "run": run}

    for tid in sorted(h.threads, key=int):
        caps = h.threads[tid]
        if not (h.is_wanted(tid) or tid in extra_set):
            continue
        posts = thread_posts(caps)
        if not posts and not any(d["read"] for d in caps):
            continue
        hist = title_history(posts, caps)
        latest = (h.title_of(tid) or (hist[-1]["title"] if hist else "")).strip()
        first = min((p for p in posts.values() if p["n"] == 0 and p.get("t")), key=lambda p: p["t"], default=None)
        rec, how = join_title(cands, latest) if latest else (None, None)
        if not rec:   # the latest title may have lost its date ("SUCCESS ..."): try the titles before it, latest first
            for x in reversed(hist[:-1]):
                rec, how = join_title(cands, x["title"])
                if rec:
                    break
        lx = read_title(latest)
        day = (rec["time"] if rec else None) or lx["date"] or (first["t"] if first else None)
        if since and day and day[:10] < since:
            counts["before_since"] += 1
            continue
        if withheld and not rec and not lx["date"] and any(withheld(x) for x in [latest] + [x["title"] for x in hist]):
            counts["withheld"] += 1
            continue
        counts["launch_threads"] += 1
        counts["posts_read"] += len(posts)
        counts["dated"] += bool(lx["date"])
        counts["joined"] += bool(rec)
        joined = None
        if rec:
            joined = {"id": rec["id"], "how": how, "time": rec.get("time"), "vehicle": rec.get("vehicle"),
                      "label": rec.get("label"), "ll2": rec.get("ll2")}
        kept = []
        for p in sorted(posts.values(), key=lambda p: (p.get("t") or "", int(p["post"]))):
            if p["c"] or p.get("l"):
                kept.append({"post": p["post"], "n": p["n"], "url": eng.post_url(src.host, tid, p["post"]),
                             "posted_utc": p.get("t"), "edited_utc": p.get("e"), "captured_utc": ts_utc(p["cap"]),
                             "carries": p["c"], "links": p.get("l") or []})
        counts["posts_kept"] += len(kept)
        titles = []
        for x in hist:
            r = read_title(x["title"])
            titles.append({"title": x["title"], "from_utc": x["at"], "basis": x["basis"], "post": x["post"],
                           "captured_utc": ts_utc(x["cap"]), "date": r["date"], "time": r["time"], "vehicle": r["vehicle"]})
        counts["titles"] += len(titles)
        counts["title_changes"] += max(0, len(titles) - 1)
        caps_read = sorted(d["ts"] for d in caps if d["read"])
        threads.append({"thread": tid, "url": eng.thread_url(src.host, tid), "board": h.board_of(tid),
                        "board_name": src.boards.get(h.board_of(tid) or ""), "title": latest,
                        "first_post_utc": first["t"] if first else None, "captures": len(caps_read),
                        "first_capture_utc": ts_utc(caps_read[0]) if caps_read else None,
                        "last_capture_utc": ts_utc(caps_read[-1]) if caps_read else None,
                        "titles": titles, "joins": joined, "posts": kept})
        if not rec and not lx["date"]:
            continue
        lh = {"date": lx["date"], "time": lx["time"], "vehicle": lx["vehicle"], "tie": "thread"}
        if rec:
            lh.update({"date": rec["time"][:10], "time": rec["time"][11:16], "vehicle": rec.get("vehicle")})
            if rec.get("ll2"):
                lh["ll2"] = [rec["ll2"]]
            if str(rec["id"]).startswith("gcat:"):
                lh["gcat"] = rec["id"][5:]
        lh = {k: v for k, v in lh.items() if v}
        prev = None
        for i, x in enumerate(titles):
            net, prec = _net(x)
            ex: dict = {}
            if i == 0:
                claim = "announcement"
            elif _moved(prev, x):
                claim = "slip"
                ex["prev_net_utc"] = _net(prev)[0]
            elif _OUTCOME.search(x["title"]) and not _OUTCOME.search(prev["title"] if prev else ""):
                claim = "outcome"
                w = _OUTCOME.search(x["title"]).group(1).lower()
                ex["outcome"] = "failure" if w.startswith(("fail", "anomal")) else "partial" if "partial" in w else "success"
            elif W_SCRUB.search(x["title"]) and not W_SCRUB.search(prev["title"] if prev else ""):
                claim = "scrub"
            else:
                claim = "other"
            if net and (claim in ("announcement", "slip") or (x["date"], x["time"]) != (prev["date"], prev["time"])):
                ex.update({"net_utc": net, "net_precision": prec})
            if x["basis"] == "source":
                r = base(f"{src.prefix}:{tid}@{x['post']}", eng.post_url(src.host, tid, x["post"]),
                         show(_cap_of(posts, x["post"]), _key_of(posts, x["post"]), tid), x["title"], claim, lh)
                r.update({"posted_utc": x["from_utc"], "posted_precision": "minute", "time_basis": "source"})
            else:
                key = next((d.get("key") for d in caps if d["ts"] == _cap_ts(x)), None)
                r = base(f"{src.prefix}:{tid}@{_cap_ts(x)}", eng.thread_url(src.host, tid), show(_cap_ts(x), key, tid),
                         x["title"], claim, lh)
                r.update({"posted_utc": None, "time_basis": "capture"})
            r["captured_utc"] = x["captured_utc"]
            if ex:
                r["extract"] = ex
            records.append(r)
            prev = x
        lift = rec["time"] if rec else None
        for p in sorted(posts.values(), key=lambda p: int(p["post"])):
            c = p["c"]
            if not c:
                continue
            claims = []
            if c.get("notices"):
                claims.append(("notice", {"notices": c["notices"]}))
            before = lift is None or (p.get("t") and p["t"] < lift)
            for word in ("scrub", "slip"):
                if c.get(word) and before:
                    ex = {"reason_kind": c.get("reason_kind") or "not_stated"}
                    if len(c.get("dates") or []) == 1:
                        ex.update({"net_utc": c["dates"][0] + "T00:00:00Z", "net_precision": "day"})
                    claims.append((word, ex))
            title = _bare(p.get("s"))   # the title when the post was written, never a subject a member typed
            title = title if title in {x["title"] for x in titles} else latest
            for j, (claim, ex) in enumerate(claims):
                r = base(f"{src.prefix}:{tid}.{p['post']}" + (f"#{j + 1}" if j else ""),
                         eng.post_url(src.host, tid, p["post"]), show(p["cap"], p.get("key"), tid), title, claim, lh)
                if p.get("e"):
                    r.update({"posted_utc": p["e"], "posted_precision": "minute", "time_basis": "edit"})
                elif p.get("t"):
                    r.update({"posted_utc": p["t"], "posted_precision": "minute", "time_basis": "source"})
                else:
                    r.update({"posted_utc": None, "time_basis": "capture"})
                r["captured_utc"] = ts_utc(p["cap"])
                r["extract"] = ex
                records.append(r)
    counts["records"] = len(records)
    doc = {"schema": f"{src.name}_wayback/1", "source": src.label, "host": src.host, "generated_at": at,
           "note": ("Facts read from web.archive.org's copies of the forum's launch threads: links, titles, times, "
                    "notice numbers and which scrub or slip words a post uses. No post text, no member names. "
                    + src.clock_note),
           "counts": counts, "threads": threads}
    return doc, records


def _cap_of(posts: dict, post: str) -> str:
    return posts[post]["cap"]


def _key_of(posts: dict, post: str) -> str | None:
    return posts[post].get("key")


def _cap_ts(x: dict) -> str:
    return re.sub(r"\D", "", x["captured_utc"])


def source_note(src: Source) -> str:
    return SOURCE_NOTE.format(clock=src.clock_note)


# ---- the forum this module was written for ------------------------------------------------------------------------

NSF_BOARDS = {   # launch boards, richest first (names as the forum's front page gave them, November 2026)
    "55": "SpaceX Falcon Missions Section", "40": "Chinese Launchers", "72": "SpaceX Starship Program",
    "82": "Rocket Lab", "13": "ULA - Delta, Atlas, Vulcan", "18": "Russian Launchers - Soyuz, Progress and Uncrewed",
    "17": "ESA Launchers - Ariane/Vega", "43": "Japanese Launchers", "62": "Indian Launchers", "78": "Blue Origin",
    "86": "Firefly, Relativity, Astra", "58": "Other US Launchers", "10": "Other Launchers (Korean, Brazilian etc.)",
    "46": "NGIS - Antares (MLV)/Cygnus Section", "74": "Suborbital Missions", "81": "Virgin Spaceflight",
}
def _last_sunday(year: int, month: int) -> datetime:
    d = datetime(year, month, 31)
    return d - timedelta(days=(d.weekday() + 1) % 7)


def nsf_clock(naive: datetime) -> float:
    """Hours the NASASpaceflight pages run ahead of UTC at a shown time: 0 in British summer time, -1 the rest of the year.
    The pages follow a British clock set back an hour, so a winter time reads an hour early."""
    return 0.0 if _last_sunday(naive.year, 3) + timedelta(hours=1) <= naive < _last_sunday(naive.year, 10) + timedelta(hours=1) else -1.0


NSF = register(Source(
    "nsf", "forum.nasaspaceflight.com", Smf(), "NASASpaceflight forum", boards=NSF_BOARDS, utc_offset=nsf_clock, prefix="nsfw",
    recent_from=59500,
    clock_note="The archived pages show UTC from the last Sunday of March to the last Sunday of October, and an hour "
               "less the rest of the year; the times here are corrected to UTC. Measured on 118 short replies that "
               "report a lift-off: the 62 from the summer months stand about 2 minutes after it, the 56 from the winter "
               "months 59 minutes before it as shown, whenever the page was archived."))
