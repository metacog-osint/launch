"""The listed time on a launch's card (site_src/livecard.js liftoffNote) and its back-test's readers. Offline."""
import json
import re
import shutil
import subprocess
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import backtest_liftoff as B  # noqa: E402

NODE = shutil.which("node")
SCRIPT = r"""
const L = await import(%s);
const at = (s) => s.slice(11, 16), span = (a, b) => at(a) + " to " + at(b);
const areas = [{ expect: { q1_min: 30, q3_min: 65.3, launches: 75 } }, {}];
const r = (o = {}) => ({ ll2: "x", time: "2026-12-19T11:18:00Z", net_precision: "Minute",
  live: { closures: [{ i: 1, level: "time", nm: 5, window: ["2026-12-19T08:00:00Z", "2026-12-19T12:00:00Z"] },
    { i: 0, level: "time and place", nm: 90, window: ["2026-12-19T08:54:00Z", "2026-12-19T13:00:00Z"] }] }, ...o });
const say = (x, read = "2026-12-19T10:46:00Z", more = {}) => L.liftoffNote(x, { generated_at: read, areas, ...more }, at, span);
console.log(JSON.stringify({
  near: say(r()), far: say(r(), "2026-12-19T09:17:00Z"), past: say(r(), "2026-12-19T11:19:00Z"), hour: say(r({ net_precision: "Hour" })),
  outside: say(r({ time: "2026-12-19T13:30:00Z" }), "2026-12-19T12:46:00Z"),
  bare: say(r({ live: {} })), none: [say(r({ live: {}, net_precision: "Day" })), say(null), L.liftoffNote(r(), null, at, span)],
  plane: say(r({ net_precision: "Hour" }), undefined, { planes: [{ launch: "x", liftoff_band: ["2026-12-19T09:00:00Z", "2026-12-19T09:10:00Z"], timing: { launches: 9 } }] }),
  rule: [L.LISTED_H, L.LISTED],
}));
"""
BAND = "09:24 to 09:59, the middle half of 75 past launches from the site, counted from the closure's opening."


@unittest.skipUnless(NODE, "Node is not installed")
class Card(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        lc = (ROOT / "site_src" / "livecard.js").as_uri()
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps(lc)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_a_listed_time_close_to_liftoff_is_from_the_schedule(self):
        self.assertTrue(self.o["near"]["schedule"])
        self.assertEqual(self.o["near"]["text"], "From the schedule: 11:18, listed to the minute. With 2 hours to go such a listing was within "
                         "5 minutes in 157 of 218 past launches. Launch's own estimate: " + BAND)

    def test_else_the_band_stands(self):
        for k in ("far", "past", "hour", "outside"):
            self.assertEqual(self.o[k], {"schedule": False, "text": BAND}, k)
        self.assertTrue(self.o["plane"]["text"].startswith("09:00 to 09:10, the middle half of "), self.o["plane"])

    def test_without_a_band(self):
        self.assertTrue(self.o["bare"]["schedule"])
        self.assertNotIn("own estimate", self.o["bare"]["text"])
        self.assertEqual(self.o["none"], [None, None, None])

    def test_the_figures_are_the_notes(self):
        h, w = self.o["rule"]
        note = (ROOT / "docs" / "validation" / "liftoff.md").read_text(encoding="utf-8")
        row = re.search(rf"^\| {h} \| (\d+) \| [\d.]+ \| \d+ \| (\d+) \|", note, re.M)
        self.assertEqual((w["cases"], w["right"]), (int(row[1]), int(row[2])))


class Readers(unittest.TestCase):
    def test_a_note_with_a_date_and_a_clock_time(self):
        at = datetime(2026, 1, 1, 2, tzinfo=timezone.utc)
        self.assertEqual(B.noted("Now targeting Dec 31 at 23:53 UTC", at), datetime(2025, 12, 31, 23, 53, tzinfo=timezone.utc))
        self.assertIsNone(B.noted("Now targeting Dec 31", at))
        self.assertIsNone(B.noted("Weather is 90% favorable", at))

    def test_the_listing_as_it_stood(self):
        rec = {"first_seen": "2026-12-01T00:00:00Z", "net": "2026-12-05T10:00:00Z", "net_precision": "Second", "changes": [
            {"at": "2026-12-03T00:00:00Z", "source": "ll2", "fields": {"net": ["2026-12-04T09:00:00Z", "2026-12-05T10:00:00Z"],
                                                                       "net_precision": ["Hour", "Second"]}}]}
        at = lambda d: datetime(2026, 12, d, 12, tzinfo=timezone.utc)
        self.assertEqual(B.standing(rec, at(2)), (datetime(2026, 12, 4, 9, tzinfo=timezone.utc), "Hour"))
        self.assertEqual(B.standing(rec, at(4)), (datetime(2026, 12, 5, 10, tzinfo=timezone.utc), "Second"))
        self.assertIsNone(B.standing(rec, datetime(2026, 11, 30, tzinfo=timezone.utc)))


if __name__ == "__main__":
    unittest.main()
