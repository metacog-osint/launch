"""The Atom feed of closures with no listed launch (launch/atom.py): entries, states, ids and the built file's check."""
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import atom, schedule, unlisted  # noqa: E402

NS = atom.NS
NOW = "2026-12-09T22:00:00Z"
SITES = {"Jiuquan": {"pad": [100.291, 40.958]}}


def closure_row(key, start, end, site="Jiuquan"):
    return {"id": f"unlisted:{key}", "site": site, "start": start, "end": end, "more_windows": 0,
            "notices": [{"key": key, "source": "nms"}], "expect": {"site": site, "at": start}, "maybe_listed": []}


def store_with(rows_by_read):
    """A schedule store after each (read time, closure rows) pair is applied in turn."""
    store = schedule.empty()
    for read_at, rows in rows_by_read:
        unlisted.apply(store, rows, SITES, read_at)
    return store


class Entries(unittest.TestCase):
    def test_open_closure_is_one_entry_with_a_lasting_id(self):
        row = closure_row("A1/26 ZXXX", "2026-12-10T07:00:00Z", "2026-12-10T08:30:00Z")
        store = store_with([("2026-12-09T20:00:00Z", [row])])
        (e,) = atom.entries(store["records"], NOW)
        self.assertEqual(e["state"], "open")
        self.assertEqual(e["id"], atom.TAG + ":A1/26-ZXXX")
        self.assertEqual((e["published"], e["updated"]), ("2026-12-09T20:00:00Z", "2026-12-09T20:00:00Z"))
        self.assertIn("near Jiuquan", e["title"])
        self.assertIn("10 Dec 2026 07:00 UTC", e["title"])
        self.assertIn(atom.CAVEAT, e["lines"])
        # A later read that still holds the closure changes nothing: the same file is written.
        again = store_with([("2026-12-09T20:00:00Z", [row]), ("2026-12-09T21:00:00Z", [row])])
        self.assertEqual(atom.feed(again["records"], "2026-12-09T23:00:00Z"), atom.feed(store["records"], NOW))

    def test_window_closed_and_left_early_are_told_apart(self):
        closed = closure_row("A2/26 ZXXX", "2026-12-09T07:00:00Z", "2026-12-09T08:30:00Z")
        early = closure_row("A3/26 ZXXX", "2026-12-10T07:00:00Z", "2026-12-10T08:30:00Z")
        store = store_with([("2026-12-09T05:00:00Z", [closed, early]), ("2026-12-09T09:00:00Z", [])])
        by = {e["id"].rsplit(":", 1)[1]: e for e in atom.entries(store["records"], NOW)}
        self.assertEqual(by["A2/26-ZXXX"]["state"], "closed")
        self.assertEqual(by["A3/26-ZXXX"]["state"], "gone")
        self.assertTrue(any("grouped with another closure" in line and "placed with a listed launch." in line
                            for line in by["A3/26-ZXXX"]["lines"]))
        self.assertEqual(by["A2/26-ZXXX"]["updated"], "2026-12-09T09:00:00Z")
        # Left before its window closed: it stays "gone" once the window has passed, so the entry does not change
        # again with no new `updated`.
        later = {e["id"].rsplit(":", 1)[1]: e for e in atom.entries(store["records"], "2026-12-11T00:00:00Z")}
        self.assertEqual(later["A3/26-ZXXX"], by["A3/26-ZXXX"])

    def test_a_listing_in_the_window_marks_the_entry_listed(self):
        row = closure_row("A4/26 ZXXX", "2026-12-11T03:03:00Z", "2026-12-11T03:31:00Z")
        store = store_with([("2026-12-09T05:00:00Z", [row])])
        schedule.ingest(store, "ll2", [{"id": "abc", "name": "Long March 4B | Unknown Payload",
                                        "net": "2026-12-11T03:10:00Z", "net_precision": "Minute",
                                        "window_start": "2026-12-11T03:03:00Z", "window_end": "2026-12-11T03:31:00Z",
                                        "lat": 40.96, "lon": 100.29, "location": "Jiuquan Satellite Launch Center"}],
                        "2026-12-09T08:00:00Z")
        rep = unlisted.apply(store, [], SITES, "2026-12-09T08:00:00Z")
        self.assertEqual(len(rep["joined"]), 1)
        (e,) = atom.entries(store["records"], NOW)
        self.assertEqual(e["state"], "listed")
        self.assertEqual(e["id"], atom.TAG + ":A4/26-ZXXX")
        self.assertEqual(e["updated"], "2026-12-09T08:00:00Z")
        text = " ".join(e["lines"])
        self.assertIn("Launch Library 2 listed a launch in this window: Long March 4B | Unknown Payload", text)
        self.assertIn("near Jiuquan is notified for 11 Dec 2026 03:03 UTC", text)   # the closure's own window and site

    def test_a_moved_window_updates_the_entry(self):
        a = closure_row("navarea-iv-1/26", "2026-12-08T17:00:00Z", "2026-12-08T22:15:00Z")
        b = closure_row("navarea-iv-1/26", "2026-12-09T17:00:00Z", "2026-12-09T22:15:00Z")
        store = store_with([("2026-12-07T19:00:00Z", [a]), ("2026-12-08T22:40:00Z", [b])])
        (e,) = atom.entries(store["records"], "2026-12-09T00:00:00Z")
        self.assertEqual((e["state"], e["published"], e["updated"]),
                         ("open", "2026-12-07T19:00:00Z", "2026-12-08T22:40:00Z"))
        self.assertIn("9 Dec 2026 17:00 UTC", e["title"])
        self.assertTrue(any("moved since (1 time)" in line for line in e["lines"]))

    def test_only_closure_records_newest_first_within_the_feed_days(self):
        old = closure_row("A5/26 ZXXX", "2026-10-02T07:00:00Z", "2026-10-02T08:00:00Z")
        new = closure_row("A6/26 ZXXX", "2026-12-08T07:00:00Z", "2026-12-08T08:00:00Z")
        newer = closure_row("A7/26 ZXXX", "2026-12-10T07:00:00Z", "2026-12-10T08:00:00Z")
        store = store_with([("2026-10-01T05:00:00Z", [old]), ("2026-12-07T05:00:00Z", [new]),
                            ("2026-12-09T05:00:00Z", [newer])])
        schedule.ingest(store, "ll2", [{"id": "zzz", "name": "Falcon 9 | Starlink", "net": "2026-12-12T03:10:00Z",
                                        "net_precision": "Minute", "lat": 28.5, "lon": -80.6}], "2026-12-09T08:00:00Z")
        ids = [e["id"].rsplit(":", 1)[1] for e in atom.entries(store["records"], NOW)]
        self.assertEqual(ids, ["A7/26-ZXXX", "A6/26-ZXXX"])

    def test_public_records_give_the_open_entries(self):
        row = closure_row("A8/26 ZXXX", "2026-12-10T07:00:00Z", "2026-12-10T08:30:00Z")
        store = store_with([("2026-12-09T20:00:00Z", [row])])
        public = schedule.active(store, schedule._dt(NOW))
        (e,) = atom.entries(public, NOW)
        self.assertEqual((e["state"], e["id"]), ("open", atom.TAG + ":A8/26-ZXXX"))
        self.assertEqual(e, atom.entries(store["records"], NOW)[0])


class Document(unittest.TestCase):
    def test_feed_is_atom_a_reader_can_use(self):
        rows = [closure_row(f"A{i}/26 ZXXX", "2026-12-10T07:00:00Z", "2026-12-10T08:30:00Z", site="Jiuquan & <x>")
                for i in range(atom.FEED_ENTRIES + 5)]
        store = store_with([("2026-12-09T20:00:00Z", rows)])
        doc = atom.feed(store["records"], NOW)
        root = ET.fromstring(doc)
        self.assertEqual(root.tag, NS + "feed")
        self.assertEqual(root.findtext(NS + "id"), atom.TAG)
        self.assertEqual(root.findtext(NS + "updated"), "2026-12-09T20:00:00Z")
        links = {a.get("rel"): a.get("href") for a in root.findall(NS + "link")}
        self.assertEqual(links["self"], f"{atom.SITE}/{atom.PATH}")
        es = root.findall(NS + "entry")
        self.assertEqual(len(es), atom.FEED_ENTRIES)
        self.assertEqual(len({e.findtext(NS + "id") for e in es}), atom.FEED_ENTRIES)
        self.assertIn("Jiuquan & <x>", es[0].findtext(NS + "title"))          # escaped once, read back whole
        self.assertTrue(es[0].findtext(NS + "content").startswith("<p>A closure near Jiuquan &amp; &lt;x&gt;"))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "closures.xml"
            p.write_text(doc, encoding="utf-8")
            self.assertEqual(atom.problems(p), [])

    def test_empty_feed_is_valid_and_does_not_change(self):
        doc = atom.feed([], NOW)
        root = ET.fromstring(doc)
        self.assertEqual(root.findall(NS + "entry"), [])
        self.assertEqual(root.findtext(NS + "updated"), atom.EMPTY_UPDATED)
        self.assertEqual(doc, atom.feed([], "2027-01-01T00:00:00Z"))

    def test_problems_names_what_is_wrong(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "closures.xml"
            self.assertIn("missing", atom.problems(p)[0])
            p.write_text("<feed", encoding="utf-8")
            self.assertIn("not well-formed", atom.problems(p)[0])
            p.write_text('<feed xmlns="http://www.w3.org/2005/Atom"><id>x</id><title>t</title>'
                         "<entry><id>a</id><title>t</title><updated>2026-12-09T00:00:00Z</updated></entry>"
                         "<entry><id>a</id><title>t</title><updated>soon</updated></entry></feed>", encoding="utf-8")
            errs = " | ".join(atom.problems(p))
            for part in ("no updated", "no author", "not a time", "repeated"):
                self.assertIn(part, errs)

    def test_page_links_the_feed(self):
        page = (ROOT / "site_src" / "index.html").read_text(encoding="utf-8")
        self.assertIn(f'<link rel="alternate" type="application/atom+xml" title="{atom.TITLE}" href="{atom.PATH}">',
                      page)
        self.assertGreaterEqual(page.count(f'<a href="{atom.PATH}"'), 2)


if __name__ == "__main__":
    unittest.main()
