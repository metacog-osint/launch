"""history.relabel(): reviewed corrections of charted names (history/chart_relabels.json)."""
import hashlib
import json
import unittest
from pathlib import Path

from launch import history

ROOT = Path(__file__).resolve().parents[1]


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


class Relabel(unittest.TestCase):
    def test_renames_and_carries_the_review(self):
        ev = [{"id": "hist:x-old", "layer": "Previous Russian Launches", "label": "1 Jan 25_0000-2359_Unk LV_Old name",
               "vehicle": "Unk LV", "payload": "Old name", "extra": None, "time": "2025-01-01T00:00:00Z"},
              {"id": "hist:other", "layer": "L", "label": "untouched", "vehicle": "V", "payload": "P", "extra": None}]
        table = [{"label_sha256": sha("1 Jan 25_0000-2359_Unk LV_Old name"), "name": "1 Jan 25_0000-2359_Yars_ICBM test",
                  "join": "2025-S01", "note": "why", "sources": [{"publisher": "GCAT", "url": "u"}], "reviewed": "2026-12-22"}]
        self.assertEqual(history.relabel(ev, table), 1)
        e = ev[0]
        self.assertEqual((e["vehicle"], e["payload"]), ("Yars", "ICBM test"))
        self.assertEqual(e["id"], "hist:previous-russian-launches-1-jan-25-0000-2359-yars-icbm-test")
        self.assertEqual(e["review"]["join"], "2025-S01")
        self.assertEqual(e["time"], "2025-01-01T00:00:00Z")
        self.assertEqual(ev[1]["id"], "hist:other")

    def test_file_is_applied_to_the_committed_history(self):
        table = json.loads((ROOT / "history" / "chart_relabels.json").read_text(encoding="utf-8"))["relabels"]
        events = json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8"))["events"]
        labels = {sha(e["label"]) for e in events}
        reviewed = [e for e in events if e.get("review")]
        self.assertEqual(len(reviewed), len(table))
        for r in table:
            self.assertNotIn(r["label_sha256"], labels)  # no charted name it corrects is left
            self.assertTrue(r["join"] and r["note"] and r["sources"])


if __name__ == "__main__":
    unittest.main()
