"""launch/forums.py: archived forum threads. Offline; the pages are made up, in the shape of archived SMF 2.0 pages."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import forums as F  # noqa: E402

KEY = "org,example,forum)/index.php?topic="
AT = datetime(2024, 12, 30, 12, tzinfo=timezone.utc)


class FakeWeb:
    """Stands in for the archive: CDX answers from `rows`, captures from `pages` ({(ts, url): bytes})."""

    def __init__(self, rows: list[str], pages: dict):
        self.rows, self.pages, self.asked = rows, pages, []

    def __call__(self, url: str) -> bytes:
        self.asked.append(url)
        if url.startswith(F.CDX):
            if "showNumPages" in url:
                return b"1\n"
            return ("\n".join(self.rows) + "\n").encode()
        ts, _, target = url[len("https://web.archive.org/web/"):].partition("id_/")
        if (ts, target) not in self.pages:
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        return self.pages[(ts, target)]


def archive(tmp: str, web: FakeWeb, **kw) -> F.Archive:
    return F.Archive(Path(tmp), opener=web, pause=0, log=lambda m: None, sleep=lambda s: None, **kw)


class ArchiveTest(unittest.TestCase):
    def test_only_the_archive_is_asked(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = archive(tmp, FakeWeb([], {}))
            for url in ("https://forum.example.org/index.php?topic=1.0", "http://web.archive.org/web/2020/x",
                        "https://web.archive.org.example.org/web/1/x"):
                with self.assertRaises(ValueError):
                    a.get(url)

    def test_index_and_captures_are_asked_once(self):
        rows = [KEY + "7.0 20240101000000 200 900", KEY + "7.20 20240102000000 200 900"]
        web = FakeWeb(rows, {("20240101000000", "http://forum.example.org/index.php?topic=7.0"): b"<html>one</html>"})
        with tempfile.TemporaryDirectory() as tmp:
            a = archive(tmp, web)
            self.assertEqual(len(list(a.cdx("topic", "forum.example.org/index.php?topic="))), 2)
            self.assertEqual(a.capture("20240101000000", KEY + "7.0"), b"<html>one</html>")
            self.assertIsNone(a.capture("20240102000000", KEY + "7.20"))   # the archive has no such page
            n = len(web.asked)
            b = archive(tmp, web)                                            # a second run
            self.assertEqual(len(list(b.cdx("topic", "forum.example.org/index.php?topic="))), 2)
            self.assertEqual(b.capture("20240101000000", KEY + "7.0"), b"<html>one</html>")
            self.assertIsNone(b.capture("20240102000000", KEY + "7.20"))
            self.assertEqual(len(web.asked), n)                              # nothing asked again
            self.assertEqual([(ts, key) for ts, key, _, _ in b.pages()], [("20240101000000", KEY + "7.0")])

    def test_a_page_the_archive_will_not_serve_is_kept_as_missing(self):
        class Refused(FakeWeb):
            def __call__(self, url):
                self.asked.append(url)
                raise urllib.error.HTTPError(url, 403, "Forbidden", None, None)
        web = Refused([], {})
        with tempfile.TemporaryDirectory() as tmp:
            a = archive(tmp, web)
            self.assertIsNone(a.capture("20240101000000", KEY + "7.0"))
            self.assertIsNone(archive(tmp, web).capture("20240101000000", KEY + "7.0"))
            self.assertEqual(len(web.asked), 1)   # asked once, not retried, not asked on the next run

    def test_stop_file_and_budget_end_a_run(self):
        web = FakeWeb([], {("20240101000000", "http://forum.example.org/index.php?topic=7.0"): b"x"})
        with tempfile.TemporaryDirectory() as tmp:
            a = archive(tmp, web, budget=0)
            with self.assertRaises(F.Stop):
                a.get(F.CDX + "?url=x")
            a = archive(tmp, web)
            (Path(tmp) / F.STOP_FILE).write_text("", encoding="ascii")
            with self.assertRaises(F.Stop):
                a.capture("20240101000000", KEY + "7.0")
            self.assertEqual(web.asked, [])

    def test_an_error_page_is_not_kept_as_index_rows(self):
        class Bad(FakeWeb):
            def __call__(self, url):
                return b"1\n" if "showNumPages" in url else b"<html>Temporarily Offline</html>"
        with tempfile.TemporaryDirectory() as tmp:
            a = archive(tmp, Bad([], {}))
            with self.assertRaises(IOError):
                list(a.cdx("topic", "forum.example.org/index.php?topic="))
            self.assertEqual(list((Path(tmp) / "cdx" / "base").glob("topic_p0*.txt")), [])

    def test_keys_and_times(self):
        self.assertEqual(F.surt_url(KEY + "1.0;all"), "http://forum.example.org/index.php?topic=1.0;all")
        self.assertEqual(F.url_surt("Forum.Example.org"), "org,example,forum)")
        self.assertEqual(F.ts_utc("20240102030405"), "2024-01-02T03:04:05Z")


class CarriesTest(unittest.TestCase):
    def test_notice_numbers_as_written(self):
        text = ("NOTAM A1234/24 again A1234/24; FDC 4/1234 and TFR 4/5678; HYDROLANT 1234/24, "
                "navarea  xi 5/25, NAVAREA IV 123/2024. A ratio of 3/2024 and a12/24 are not notices.")
        self.assertEqual(F.notices(text), ["A1234/24", "FDC 4/1234", "FDC 4/5678", "HYDROLANT 1234/24",
                                           "NAVAREA XI 5/25", "NAVAREA IV 123/2024"])

    def test_scrub_and_slip_words_reason_and_dates(self):
        c = F.carries("Scrubbed today for upper level winds. Next try January 2 at 03:15 UTC, not Dec 31.", AT)
        self.assertEqual(c, {"scrub": True, "reason_kind": "weather", "dates": ["2025-01-02", "2024-12-31"]})
        c = F.carries("They delayed it, a valve on the second stage. Now 3 March 2025.", AT)
        self.assertEqual(c, {"slip": True, "reason_kind": "vehicle", "dates": ["2025-03-03"]})
        self.assertEqual(F.carries("Postponed, no reason given.", AT), {"slip": True, "reason_kind": "not_stated"})
        self.assertEqual(F.carries("A fine photograph of the pad on March 3.", AT), {})
        self.assertNotIn("text", F.carries("Scrub. A1234/24", AT))

    def test_a_date_without_a_year_takes_the_nearest(self):
        self.assertEqual(F.stated_dates("Jan 2, then 14 February; February 31 never; May 5, 2026", AT),
                         ["2025-01-02", "2025-02-14", "2026-05-05"])


class PlannerTest(unittest.TestCase):
    def test_a_page_number_with_a_leading_zero_is_read_once(self):
        page = smf_page("7", "55", "Falcon 9", [])
        rows = [f"org,example,forum)/index.php?topic=7.{t} 2024010100000{i} 200 9" for i, t in enumerate(("0", "00", "01"))]
        src = F.Source("x", "forum.example.org", F.Smf(), "Example", boards={"55": "Falcon"})

        def web(url):
            if url.startswith(F.CDX):
                return b"1\n" if "showNumPages" in url else ("\n".join(rows) + "\n").encode()
            asked.append(url)
            return page
        asked = []
        with tempfile.TemporaryDirectory() as tmp:
            r = F.fetch(src, Path(tmp), extra=["7"], opener=web, pause=0, log=lambda m: None, sleep=lambda s: None,
                        stages=("threads",))
            self.assertIsNone(r["stopped"])
            self.assertEqual(r["threads_completed"], 1)
            self.assertEqual(len(asked), len(set(asked)))          # no capture asked for twice
            self.assertIn("01", {u.rsplit(".", 1)[1] for u in asked})


class SmfAddressTest(unittest.TestCase):
    def test_kinds(self):
        k = F.Smf().kind
        base = "org,example,forum)/index.php"
        self.assertEqual(k(base + "?topic=34220.msg1177512"), ("thread", "34220", "msg1177512"))
        self.assertEqual(k(base + "?topic=1.0;all"), ("thread", "1", "all"))
        self.assertEqual(k(base + "?topic=1"), ("thread", "1", "0"))
        self.assertEqual(k(base + "?phpsessid=abc&topic=55.40"), ("thread", "55", "40"))
        self.assertEqual(k(base + "?board=45.20"), ("board", "45", "20"))
        self.assertEqual(k(base + "?topic=35611.01"), ("thread", "35611", "1"))   # pages written with a leading zero
        self.assertEqual(k(base + "?topic=52552.00"), ("thread", "52552", "0"))
        self.assertEqual(k(base + "?board=45.020"), ("board", "45", "20"))
        self.assertEqual(k(base), ("index",))
        for other in ("?action=printpage;topic=1.0", "?topic=5.0;wap2", "?topic=5.0;prev_next=next",
                      "?board=4.0;sort=subject", "?topic='%20+%20cur_topic_id%20+%20'.0", "?action=profile;u=5"):
            self.assertIsNone(k(base + other), other)


def smf_page(thread: str, board: str, title: str, posts: list[tuple]) -> bytes:
    """A made-up SMF 2.0 thread page in the full layout: posts are (post id, n, 'MM/DD/YYYY hh:mm am', subject,
    body[, last edit])."""
    out = ['<html><head><meta charset="UTF-8"></head><body><div class="navigate_section"><ul>',
           '<li><a href="https://forum.example.org/index.php"><span>Forum</span></a></li>',
           f'<li><a href="https://forum.example.org/index.php?board={board}.0"><span>Launchers</span></a></li>',
           f'<li class="last"><a href="https://forum.example.org/index.php?topic={thread}.0"><span>{title}</span></a></li>',
           '</ul></div>']
    for pid, n, when, subject, body, *edit in posts:
        label = f"Reply #{n} on:" if n else "on:"
        out.append(f'<h5 id="subject_{pid}"><a href="https://forum.example.org/index.php?topic={thread}.msg{pid}#msg{pid}">'
                   f'{subject}</a></h5><div class="smalltext">&#171; <strong>{label} </strong>{when} &#187;</div>'
                   f'<div class="inner" id="msg_{pid}">{body}</div>')
        if edit:
            out.append(f'<div class="smalltext modified" id="modified_{pid}">&#171; <em>Last Edit: {edit[0]} by x</em></div>')
        out.append('<div class="moderatorbar"></div>')
    out.append("</body></html>")
    return "".join(out).encode("utf-8")


SRC = F.Source("test", "forum.example.org", F.Smf(), "Example forum", boards={"55": "Launches"}, prefix="exw")
T1 = "F9 : Starlink 10-1 : SLC-40 : 17 May 2024 (05:00 UTC)"
T2 = "F9 : Starlink 10-1 : SLC-40 : 18 May 2024 (05:28 UTC)"
LAUNCHES = [
    {"id": "gcat:2024-090", "status": "launched", "time": "2024-05-18T05:28:00Z", "vehicle": "Falcon 9",
     "label": "Falcon 9 | Starlink Group 10-1", "payload": "Starlink Group 10-1", "ll2": "abc"},
    {"id": "gcat:2024-091", "status": "launched", "time": "2024-05-18T06:30:00Z", "vehicle": "Electron",
     "label": "Electron | Other", "payload": "Other"},
]


def held_from(pages: list[tuple]) -> F.Held:
    h = F.Held(SRC)
    for ts, thread, body in pages:
        h.add(F.read_capture(SRC, ts, f"org,example,forum)/index.php?topic={thread}.0", ts, body))
    return h


class NsfClockTest(unittest.TestCase):
    def test_a_winter_time_reads_an_hour_early(self):
        utc = lambda *t: F.iso(F.NSF.utc(datetime(*t)))      # noqa: E731
        self.assertEqual(utc(2025, 12, 9, 3, 13), "2025-12-09T04:13:00Z")     # the lift-off was at 03:41
        self.assertEqual(utc(2025, 3, 15, 3, 46), "2025-03-15T04:46:00Z")     # American summer time, British winter time
        self.assertEqual(utc(2024, 6, 5, 21, 51), "2024-06-05T21:51:00Z")
        self.assertEqual(utc(2025, 3, 30, 1, 0), "2025-03-30T01:00:00Z")
        self.assertEqual(utc(2025, 10, 26, 1, 0), "2025-10-26T02:00:00Z")


class BuildTest(unittest.TestCase):
    def page(self):
        return smf_page("700", "55", T2, [
            ("1", 0, "05/10/2024 10:00 am", T2, "New thread.", "05/17/2024 09:00 pm"),
            ("2", 1, "05/12/2024 08:00 am", "Re: " + T1, "NOTAM A1234/24 is out."),
            ("3", 2, "05/13/2024 08:00 am", "Re: " + T1, "Nice."),
            ("4", 3, "05/14/2024 09:00 am", "Re: Something I typed", "Nothing. NOTAM A5555/24."),
            ("5", 4, "05/15/2024 09:00 am", "Re: " + T1, "Ok."),
            ("6", 5, "05/16/2024 11:15 pm", "Re: " + T2, "Delayed a day for weather, now May 18."),
            ("7", 6, "05/17/2024 01:00 am", "Re: " + T2, "Thanks.", "05/17/2024 02:00 am"),
        ])

    def test_title_history_from_reply_subjects(self):
        h = held_from([("20240520000000", "700", self.page())])
        posts = F.thread_posts(h.threads["700"])
        hist = F.title_history(posts, h.threads["700"])
        self.assertEqual([(x["title"], x["at"], x["basis"], x["post"]) for x in hist],
                         [(T1, "2024-05-12T08:00:00Z", "source", "2"), (T2, "2024-05-16T23:15:00Z", "source", "6")])

    def test_join_rules(self):
        cands = F.launch_candidates(LAUNCHES)
        self.assertEqual(F.join_title(cands, T2)[0]["id"], "gcat:2024-090")
        self.assertEqual(F.join_title(cands, "F9 : Starlink 10-1 : SLC-40 : 18 May 2024 (09:00 UTC)"), (None, None))
        self.assertEqual(F.join_title(cands, "Electron : Other : 18 May 2024 (05:40 UTC)")[0]["id"], "gcat:2024-091")
        self.assertEqual(F.join_title(cands, "F9 : Starlink 10-1 : SLC-40 : 18 May 2024")[0]["id"], "gcat:2024-090")
        self.assertEqual(F.join_title(cands, "F9 : Starlink 10-1 : SLC-40 : NET May 2024"), (None, None))

    def test_records_are_dated_by_the_post_and_carry_no_text(self):
        from launch import reports as R
        h = held_from([("20240520000000", "700", self.page())])
        doc, rows = F.build(SRC, h, LAUNCHES, at="2024-06-01T00:00:00Z")
        self.assertEqual(R.check_records([R.normalize(r) for r in rows]), [])
        by = {r["id"]: r for r in rows}
        self.assertEqual(by["exw:700@2"]["claim"], "announcement")
        self.assertEqual(by["exw:700@6"]["claim"], "slip")
        self.assertEqual(by["exw:700@6"]["posted_utc"], "2024-05-16T23:15:00Z")
        self.assertEqual(by["exw:700@6"]["extract"], {"prev_net_utc": "2024-05-17T05:00:00Z",
                                                      "net_utc": "2024-05-18T05:28:00Z", "net_precision": "minute"})
        self.assertEqual(by["exw:700.2"]["extract"], {"notices": ["A1234/24"]})
        self.assertEqual(by["exw:700.2"]["time_basis"], "source")
        self.assertEqual(by["exw:700.6"]["claim"], "slip")
        self.assertEqual(by["exw:700.4"]["title"], T2)   # a typed subject is not kept
        self.assertEqual(by["exw:700.6"]["extract"]["reason_kind"], "weather")
        self.assertEqual(by["exw:700.2"]["launch_hint"]["gcat"], "2024-090")
        self.assertEqual(by["exw:700.2"]["title"], T1)
        self.assertEqual(by["exw:700.2"]["url"], "https://forum.example.org/index.php?topic=700.msg2#msg2")
        self.assertTrue(by["exw:700.2"]["archive_url"].startswith("https://web.archive.org/web/20240520000000/"))
        th = doc["threads"][0]
        self.assertEqual((th["joins"]["id"], th["first_post_utc"]), ("gcat:2024-090", "2024-05-10T10:00:00Z"))
        text = json.dumps([doc, rows])
        for words in ("New thread", "is out", "Nice", "Something I typed", "Thanks"):
            self.assertNotIn(words, text)

    def test_a_title_seen_only_on_a_capture_is_dated_by_it(self):
        mob = smf_page("701", "55", "Electron : Other : 18 May 2024 (05:40 UTC)", [
            ("9", 0, "05/01/2024 10:00 am", "Electron : Other : 18 May 2024 (05:40 UTC)", "Start.")])
        h = held_from([("20240502000000", "701", mob)])
        doc, rows = F.build(SRC, h, LAUNCHES, at="2024-06-01T00:00:00Z")
        r = [r for r in rows if r["id"].startswith("exw:701@")][0]
        self.assertEqual((r["id"], r["time_basis"], r["posted_utc"], r["captured_utc"]),
                         ("exw:701@20240502000000", "capture", None, "2024-05-02T00:00:00Z"))

    def test_a_time_added_to_the_same_date_is_not_a_slip(self):
        day, timed = "F9 : Starlink 10-1 : SLC-40 : 18 May 2024", T2
        later = timed.replace("05:28", "06:28")
        self.assertNotEqual(later, timed)
        page = smf_page("702", "55", later, [
            ("1", 0, "05/10/2024 10:00 am", later, "a"), ("2", 1, "05/11/2024 08:00 am", "Re: " + day, "b"),
            ("3", 2, "05/12/2024 08:00 am", "Re: " + timed, "c"), ("4", 3, "05/13/2024 08:00 am", "Re: " + later, "d")])
        _, rows = F.build(SRC, held_from([("20240520000000", "702", page)]), LAUNCHES, at="2024-06-01T00:00:00Z")
        by = {r["id"]: (r["claim"], r.get("extract", {}).get("net_utc"), r.get("extract", {}).get("prev_net_utc"))
              for r in rows}
        self.assertEqual(by["exw:702@2"], ("announcement", "2024-05-18T00:00:00Z", None))
        self.assertEqual(by["exw:702@3"], ("other", "2024-05-18T05:28:00Z", None))
        self.assertEqual(by["exw:702@4"], ("slip", "2024-05-18T06:28:00Z", "2024-05-18T05:28:00Z"))

    def test_withheld_leaves_out_a_thread_with_no_record_only(self):
        plain = smf_page("703", "55", "Electron launch updates NET summer", [("1", 0, "05/10/2024 10:00 am", "Electron launch updates NET summer", "a")])
        h = held_from([("20240520000000", "700", self.page()), ("20240520000000", "703", plain)])
        doc, rows = F.build(SRC, h, LAUNCHES, at="2024-06-01T00:00:00Z")
        self.assertEqual([t["thread"] for t in doc["threads"]], ["700", "703"])
        self.assertNotIn("withheld", doc["counts"])
        kept, rows2 = F.build(SRC, h, LAUNCHES, at="2024-06-01T00:00:00Z", withheld=lambda title: True)
        self.assertEqual(([t["thread"] for t in kept["threads"]], kept["counts"]["withheld"]), (["700"], 1))
        self.assertEqual(rows2, rows)

    def test_since_leaves_out_threads_of_earlier_launches(self):
        h = held_from([("20240520000000", "700", self.page())])
        doc, rows = F.build(SRC, h, LAUNCHES, at="2024-06-01T00:00:00Z", since="2024-05-19")
        self.assertEqual((doc["threads"], rows, doc["counts"]["before_since"]), ([], [], 1))
        doc, rows = F.build(SRC, h, LAUNCHES, at="2024-06-01T00:00:00Z", since="2024-05-18")
        self.assertEqual((len(doc["threads"]), doc["counts"]["before_since"]), (1, 0))
        self.assertTrue(rows)


if __name__ == "__main__":
    unittest.main()
