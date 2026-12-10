"""launch/forums.py: archived forum threads. Offline; the pages are made up, in the shape of archived SMF 2.0 pages."""
from __future__ import annotations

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


class SmfAddressTest(unittest.TestCase):
    def test_kinds(self):
        k = F.Smf().kind
        base = "org,example,forum)/index.php"
        self.assertEqual(k(base + "?topic=34220.msg1177512"), ("thread", "34220", "msg1177512"))
        self.assertEqual(k(base + "?topic=1.0;all"), ("thread", "1", "all"))
        self.assertEqual(k(base + "?topic=1"), ("thread", "1", "0"))
        self.assertEqual(k(base + "?phpsessid=abc&topic=55.40"), ("thread", "55", "40"))
        self.assertEqual(k(base + "?board=45.20"), ("board", "45", "20"))
        self.assertEqual(k(base), ("index",))
        for other in ("?action=printpage;topic=1.0", "?topic=5.0;wap2", "?topic=5.0;prev_next=next",
                      "?board=4.0;sort=subject", "?topic='%20+%20cur_topic_id%20+%20'.0", "?action=profile;u=5"):
            self.assertIsNone(k(base + other), other)


if __name__ == "__main__":
    unittest.main()
