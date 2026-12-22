"""history.review(): reviewed notes on charted events (history/chart_reviews.json); the charted names stay."""
import json
import unittest
from pathlib import Path

from launch import catalog, history
from launch import programs as P

ROOT = Path(__file__).resolve().parents[1]
CHARTED = {"20-24 Oct 25_0500-1700_Unk LV_Poss ASAT": "2025-S54",
           "20-30 Oct 25_2100-2100_Unk LV_Poss ASAT": "2025-S53",
           "20-30 Oct 25_0000-2359_Unk LV_Poss Nudol ASAT": "2025-S53",
           "20-30 Oct 25_0000-2359_Unk LV_Poss ASAT": "2025-S53"}


def table():
    return json.loads((ROOT / "history" / "chart_reviews.json").read_text(encoding="utf-8"))["reviews"]


class Review(unittest.TestCase):
    def test_keeps_the_charted_name_and_carries_the_review(self):
        ev = [{"id": "hist:x-old", "layer": "L", "label": "1 Jan 25_0000-2359_Unk LV_Poss ASAT", "vehicle": "Unk LV",
               "payload": "Poss ASAT", "time": "2025-01-01T00:00:00Z"},
              {"id": "hist:other", "layer": "L", "label": "untouched", "vehicle": "V", "payload": "P"}]
        rows = [{"label": "1 Jan 25_0000-2359_Unk LV_Poss ASAT", "status": "unsupported", "join": "2025-S01",
                 "note": "why", "sources": [{"publisher": "GCAT", "url": "u"}], "reviewed": "2026-12-22"}]
        self.assertEqual(history.review(ev, rows), 1)
        e = ev[0]
        self.assertEqual((e["id"], e["label"], e["payload"]), ("hist:x-old", "1 Jan 25_0000-2359_Unk LV_Poss ASAT", "Poss ASAT"))
        self.assertEqual((e["review"]["status"], e["review"]["join"]), ("unsupported", "2025-S01"))
        self.assertTrue(history.unsupported(e))
        self.assertNotIn("review", ev[1])
        self.assertFalse(history.unsupported(ev[1]))

    def test_file_rows_are_complete_and_kept_in_the_committed_history(self):
        rows = table()
        self.assertEqual({r["label"]: r["join"] for r in rows}, CHARTED)
        events = json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8"))["events"]
        by_label = {e["label"]: e for e in events}
        for r in rows:
            self.assertEqual(r["status"], "unsupported")
            self.assertTrue(r["note"] and r["sources"] and r["reviewed"])
            e = by_label[r["label"]]  # the charted event is still there, under its charted name
            self.assertEqual(e["review"]["status"], "unsupported")
            self.assertEqual(e["review"]["join"], r["join"])
        self.assertEqual(sum(1 for e in events if e.get("review")), len(rows))
        evidence = " ".join(r["note"] for r in rows)
        for needle in ("2021-S86", "2025-S53", "2025-S54", "81 km", "800 km", "Laptev", "Chyosha", "no 2025 test"):
            self.assertIn(needle, evidence)

    def test_notice_set_is_not_named_unconfirmed(self):
        # A name that says ASAT alone is "named, unconfirmed"; reviewed unsupported it is not.
        self.assertIn(P.ASAT_NAMED, P.programmes("Poss ASAT", "20-30 Oct 25_0000-2359_Unk LV_Poss ASAT")[0])
        ev = {"id": "hist:a", "label": "20-30 Oct 25_0000-2359_Unk LV_Poss ASAT", "payload": "Poss ASAT",
              "kind": "launch", "time": "2025-10-20T00:00:00Z", "time_basis": "time", "areas": [],
              "review": {"status": "unsupported"}}
        self.assertTrue(history.unsupported(ev))

    @unittest.skipUnless((ROOT / "site" / "data" / "launches.json").exists(), "site/ not built")
    def test_built_records(self):
        d = json.loads((ROOT / "site" / "data" / "launches.json").read_text(encoding="utf-8"))
        recs = {r["gcat"]: r for r in d["records"] if r.get("gcat")}
        for tag, n in (("2025-S53", 3), ("2025-S54", 1)):
            r = recs[tag]
            self.assertEqual(len(r["chart_reviews"]), n)
            self.assertTrue(all(v["status"] == "unsupported" for v in r["chart_reviews"]))
            self.assertTrue(any("ASAT" in v["label"] for v in r["chart_reviews"]))
            self.assertFalse([p for p in r["programmes"] if "ASAT" in p])
            self.assertEqual(r["join"]["pass"], "review")


if __name__ == "__main__":
    unittest.main()
