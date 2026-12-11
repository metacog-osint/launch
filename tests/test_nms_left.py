"""Cancelled, replaced and early-gone NMS notices (launch/nms.py mark_left, left_events) and the change log's
intake of their events (launch/changelog.py extra_events), offline."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import changelog, nms  # noqa: E402

AT = "2026-12-10T18:00:00Z"
REF = "2026-12-10T17:30:00Z"


def rec(num, fir="NTTT", end="2026-12-20T00:00:00Z", last_seen="2026-12-10T12:00:00Z", issued="2026-12-01T00:00:00Z",
        lu=None, refers_to=None):
    return {"number": num, "fir": fir, "end": end, "last_seen": last_seen, "issued": issued, "refers_to": refers_to,
            "last_updated": lu or issued, "ledger_key": f"{num}|{fir}|{lu or issued}"}


def led(*rs):
    return {"notices": list(rs)}


class Marks(unittest.TestCase):
    def test_cancel_needs_fir_and_a_later_issue(self):
        d = led(rec("A1/26"), rec("M2/26", fir=None), rec("A3/26"))
        nms.mark_left(d, None, AT, REF, [
            {"number": "A9/26", "refers_to": "A1/26", "fir": "NTTT", "issued": "2026-12-05T00:00:00.000Z"},
            {"number": "A8/26", "refers_to": "A1/26", "fir": "NTTT", "issued": "2026-12-06T00:00:00Z"},
            {"number": "M9/26", "refers_to": "M2/26", "fir": None, "issued": "2026-12-05T00:00:00Z"},
            {"number": "A7/26", "refers_to": "A3/26", "fir": "NTTT", "issued": "2026-11-05T00:00:00Z"}])
        a1, m2, a3 = d["notices"]
        self.assertEqual((a1["cancelled_by"], a1["cancel_issued"]), ("A9/26", "2026-12-05T00:00:00Z"))
        self.assertNotIn("cancelled_by", m2)   # no FIR: a number alone is not unique
        self.assertNotIn("cancelled_by", a3)   # issued before the notice: an earlier notice of that number

    def test_replaced(self):
        d = led(rec("A1/26"), rec("A2/26", refers_to="A1/26"))
        nms.mark_left(d, None, AT, REF)
        self.assertEqual(d["notices"][0]["replaced_by"], "A2/26")
        self.assertNotIn("replaced_by", d["notices"][1])

    def test_first_missing(self):
        gone, ended, here = rec("A1/26"), rec("A2/26", end="2026-12-10T15:00:00Z"), rec("A3/26", last_seen=AT)
        old = rec("A4/26", lu="2026-11-01T00:00:00Z")   # an older version of a notice still in the set
        new = rec("A4/26", last_seen=AT, lu="2026-12-02T00:00:00Z")
        d = led(gone, ended, here, old, new)
        c = nms.mark_left(d, [{"number": "A3/26", "fir": "NTTT"}, {"number": "A4/26", "fir": "NTTT"}], AT, REF)
        self.assertEqual(gone["first_missing"], AT)
        for r in (ended, here, old, new):
            self.assertNotIn("first_missing", r)
        self.assertEqual(c["first_missing"], 1)
        nms.mark_left(d, [{"number": "A1/26", "fir": "NTTT"}], "2026-12-11T00:00:00Z", REF)
        self.assertNotIn("first_missing", gone)   # seen again: cleared

    def test_no_marks_from_a_failed_or_short_read(self):
        d = led(rec("A1/26"), rec("A2/26"), rec("A3/26", last_seen=AT))
        nms.mark_left(d, None, AT, REF)
        self.assertFalse(any("first_missing" in r for r in d["notices"]))
        c = nms.mark_left(d, [{"number": "A3/26", "fir": "NTTT"}], AT, REF)   # 2 of 3 in force would go
        self.assertFalse(any("first_missing" in r for r in d["notices"]))
        self.assertEqual(c["first_missing_skipped"], 2)

    def test_us_centre_twins(self):
        d = led(rec("A5/26", fir="KZJX"))
        nms.mark_left(d, None, AT, REF, [{"number": "A6/26", "refers_to": "A5/26", "fir": "ZJX",
                                          "issued": "2026-12-05T00:00:00Z"}])
        self.assertEqual(d["notices"][0]["cancelled_by"], "A6/26")


class Events(unittest.TestCase):
    def setUp(self):
        self.d = led(rec("A1/26"), rec("A2/26"), rec("A3/26"), rec("A4/26", refers_to=None), rec("A5/26"),
                     rec("A6/26", refers_to="A4/26"))
        nms.mark_left(self.d, None, AT, REF, [{"number": "A9/26", "refers_to": "A1/26", "fir": "NTTT",
                                               "issued": "2026-12-05T00:00:00Z"}])
        for r in self.d["notices"]:
            if r["number"] in ("A2/26", "A4/26", "A5/26"):
                r["first_missing"] = AT
        self.launches = {"closures": [
            {"ll2": "L1", "area": "A1/26 NTTT", "source": "faa-nms"},
            {"ll2": "L1", "area": "A2/26 NTTT area 2", "source": "faa-nms"},
            {"ll2": "L2", "area": "A2/26 NTTT", "source": "faa-nms"},
            {"ll2": "L1", "area": "A4/26 NTTT", "source": "faa-nms"},
            {"ll2": "L3", "area": "A3/26 NTTT", "source": "faa-nms"}]}

    def test_kinds_and_ties(self):
        ev = nms.left_events(self.d, self.launches)["events"]
        got = sorted((e["kind"], e["number"], e["ll2"]) for e in ev)
        self.assertEqual(got, [("notice-cancelled", "A1/26 NTTT", "L1"), ("notice-expired", "A2/26 NTTT", "L1"),
                               ("notice-expired", "A2/26 NTTT", "L2")])   # A4 replaced, A5 untied, A3 in force
        c = next(e for e in ev if e["kind"] == "notice-cancelled")
        self.assertEqual((c["at"], c["by"], c["at_basis"]), ("2026-12-05T00:00:00Z", "A9/26 NTTT", "issued"))
        x = next(e for e in ev if e["kind"] == "notice-expired")
        self.assertEqual((x["at"], x["at_basis"], x["end"]), (AT, "first missing", "2026-12-20T00:00:00Z"))

    def test_change_log_takes_them(self):
        handed, rejected = changelog.extra_events([nms.left_events(self.d, self.launches)])
        self.assertEqual(rejected, 0)
        self.assertEqual(sum(len(v) for v in handed.values()), 3)

    def test_cancels_file(self):
        doc = json.loads((ROOT / nms.CANCELS_FILE).read_text(encoding="utf-8"))
        self.assertEqual(doc["n"], len(doc["cancels"]))
        for c in doc["cancels"]:
            self.assertTrue(c["fir"] and c["refers_to"] and c["issued"].endswith("Z"))
            self.assertEqual(set(c) - {"number", "refers_to", "fir", "issued", "first_pulled"}, set())


if __name__ == "__main__":
    unittest.main()
