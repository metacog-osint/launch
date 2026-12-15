"""Notices whose times are read only in part are flagged (notam.schedule_faults) and listed in data/faults.json
(launch/faults.py) for the suite watchdog."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import faults, nms, notam  # noqa: E402

# The Jiuquan closure of 17-18 Dec 2026 (A6508/26 ZLHW): two ON groups.
SCHED, B, C = "1300-1518 ON 17, 0220-0438 ON 18", "2026-12-17T13:00:00Z", "2026-12-18T04:38:00Z"


class ScheduleFaults(unittest.TestCase):
    def test_lost_first_period_is_flagged(self):
        # What the reader returned before launch#167: the second period alone.
        old = [("2026-12-18T02:20:00Z", "2026-12-18T04:38:00Z")]
        got = notam.schedule_faults(SCHED, B, C, old)
        self.assertEqual([f["part"] for f in got], ["B)"])
        self.assertIn("2026-12-18T02:20:00Z", got[0]["why"])

    def test_lost_last_period_is_flagged(self):
        got = notam.schedule_faults(SCHED, B, C, [("2026-12-17T13:00:00Z", "2026-12-17T15:18:00Z")])
        self.assertEqual([f["part"] for f in got], ["C)"])

    def test_full_read_has_no_fault(self):
        self.assertEqual(notam.schedule_faults(SCHED, B, C), [])
        self.assertEqual(notam.schedule_faults("DLY 1500-0300", "2026-12-01T15:00:00Z", "2026-12-04T03:00:00Z"), [])

    def test_unread_schedule_is_a_fault(self):
        got = notam.schedule_faults("MON-FRI 0800-1600", "2026-12-14T08:00:00Z", "2026-12-18T16:00:00Z")
        self.assertEqual([f["part"] for f in got], ["D)"])

    def test_no_schedule_no_fault(self):
        self.assertEqual(notam.schedule_faults(None, B, C), [])
        self.assertEqual(notam.schedule_faults("", B, C), [])


class DatedPeriods(unittest.TestCase):
    def test_dated_periods_read(self):
        s = "2612082200 TO 2612082330 2612090030 TO 2612090130 2612090400 TO 2612090530"
        got = notam.schedule_windows(s, "2026-12-08T22:00:00Z", "2026-12-09T05:30:00Z")
        self.assertEqual(got, [("2026-12-08T22:00:00Z", "2026-12-08T23:30:00Z"),
                               ("2026-12-09T00:30:00Z", "2026-12-09T01:30:00Z"),
                               ("2026-12-09T04:00:00Z", "2026-12-09T05:30:00Z")])
        self.assertEqual(notam.schedule_faults(s, "2026-12-08T22:00:00Z", "2026-12-09T05:30:00Z"), [])

    def test_dated_periods_clipped_and_mixed_text_unread(self):
        s = "2612041615 TO 2612041720 2612051555 TO 2612051700"
        self.assertEqual(notam.schedule_windows(s, "2026-12-05T00:00:00Z", "2026-12-05T17:00:00Z"),
                         [("2026-12-05T15:55:00Z", "2026-12-05T17:00:00Z")])
        self.assertIsNone(notam.schedule_windows(s + " SR-SS", "2026-12-04T16:15:00Z", "2026-12-05T17:00:00Z"))


def _notice(**k):
    ring = [[100.0, 40.0], [101.0, 40.0], [101.0, 39.5], [100.0, 40.0]]
    return {"number": "A6508/26", "fir": "ZLHW", "start": B, "end": C, "schedule": SCHED, "rings": [ring, ring],
            "kept": "launch", "text": "A TEMPORARY DANGER AREA", "issued": "2026-12-14T03:00:00Z", **k}


class AreasAndFile(unittest.TestCase):
    def test_area_carries_read_faults(self):
        clean = nms.areas({"notices": [_notice()]})
        self.assertTrue(all("read_faults" not in a for a in clean))
        bad = nms.areas({"notices": [_notice(schedule="MON-FRI 0800-1600")]})
        self.assertEqual([f["part"] for f in bad[0]["read_faults"]], ["D)"])

    def test_collect_one_fault_per_notice(self):
        areas = nms.areas({"notices": [_notice(schedule="MON-FRI 0800-1600"),
                                       _notice(number="A1/26", end="2026-12-01T00:00:00Z", start="2026-11-30T00:00:00Z",
                                               schedule="SR-SS"),
                                       _notice(number="A2/26")]})
        doc = faults.collect(areas, "2026-12-15T03:00:00Z")
        self.assertEqual(doc["schema"], "launch-faults/1")
        self.assertEqual(len(doc["faults"]), 1)   # two rings are one notice; the ended notice and the clean one none
        f = doc["faults"][0]
        self.assertEqual((f["id"], f["kind"], f["program"], f["deadline"], f["opened"], f["subject"]),
                         ("read:A6508/26 ZLHW", "schedule-unread", "launch", B, "2026-12-14T03:00:00Z", "A6508/26 ZLHW"))
        self.assertEqual(set(f), {"id", "kind", "program", "opened", "deadline", "subject", "detail", "link"})
        json.dumps(doc)

    def test_partial_read_kind_and_off_live_skipped(self):
        a = {"id": "A6508/26 ZLHW area 1", "span": {"start": B, "end": C}, "issued": "x",
             "read_faults": [{"part": "B)", "why": "lost"}]}
        self.assertEqual(faults.collect([a], "2026-12-15T00:00:00Z")["faults"][0]["kind"], "partial-read")
        self.assertEqual(faults.collect([{**a, "off_live": "demolition"}], "2026-12-15T00:00:00Z")["faults"], [])

    def test_card_and_build_use_it(self):
        self.assertIn("read_faults", (ROOT / "site_src" / "app.js").read_text(encoding="utf-8"))
        self.assertIn("faults.collect(", (ROOT / "tools" / "launch.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
