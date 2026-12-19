"""site_src/method.js reviewCounts(): the reviews section of the Method tab, run in Node. Skipped without Node."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")

SCORES = {
    "causes": [{"id": "tie-place-rule", "label": "Place rule did not take it", "fault": True},
               {"id": "no-notice-found", "label": "No notice found", "fault": False},
               {"id": "spread", "label": "Outside the band, within its spread", "fault": False}],
    "repeats": [],
    "launches": [
        {"id": "ll2:a", "record": "gcat:1", "label": "Falcon 9 · A", "time": "2026-12-01T00:00:00Z", "site": "Vandenberg",
         "rows": [{"key": "notice_tie", "verdict": "not made", "cause": {"id": "tie-place-rule", "current": True}},
                  {"key": "liftoff", "verdict": "hit"}]},
        {"id": "ll2:b", "record": "gcat:2", "label": "Falcon 9 · B", "time": "2026-12-05T00:00:00Z", "site": "Vandenberg",
         "rows": [{"key": "notice_tie", "verdict": "not made", "cause": {"id": "no-notice-found", "current": False}}]},
        {"id": "ll2:c", "label": "CZ-6C · C", "time": "2026-12-03T00:00:00Z", "site": "Taiyuan",
         "rows": [{"key": "liftoff", "verdict": "miss", "cause": {"id": "spread", "current": True}}]},
        {"id": "ll2:d", "label": "No causes", "time": "2026-12-04T00:00:00Z", "site": "Kourou", "rows": [{"key": "path"}]},
    ],
}
CHANGELOG = {"launches": [{"ll2": "a", "location": "Vandenberg SFB, CA, USA"},
                          {"ll2": "c", "location": "Taiyuan Satellite Launch Center, People's Republic of China"}]}

SCRIPT = """
import * as M from %s;
import { readFileSync } from "node:fs";
const d = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify([M.reviewCounts(d.scores, d.changelog), M.reviewCounts(null, null), M.reviewCounts(d.scores, null)]));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class Reviews(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps((ROOT / "site_src" / "method.js").as_uri())],
                           input=json.dumps({"scores": SCORES, "changelog": CHANGELOG}), capture_output=True, text=True,
                           encoding="utf-8")
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.full, cls.empty, cls.bare = json.loads(r.stdout)

    def test_rows_newest_first_with_cause_only(self):
        rows = self.full["rows"]
        self.assertEqual([r["id"] for r in rows], ["ll2:b", "ll2:c", "ll2:a"])
        self.assertEqual(self.full["launches"], 4)
        a = rows[2]
        self.assertEqual((a["label"], a["current"], a["fault"], a["country"]), ("Place rule did not take it", True, True, "USA"))

    def test_counts(self):
        self.assertEqual([(c["id"], c["n"], c["current"], c["fault"]) for c in self.full["byCause"]],
                         [("no-notice-found", 1, 0, False), ("spread", 1, 1, False), ("tie-place-rule", 1, 1, True)])
        self.assertEqual([(s["name"], s["n"]) for s in self.full["bySite"]], [("Vandenberg", 2), ("Taiyuan", 1)])
        self.assertEqual([(s["name"], s["n"]) for s in self.full["byCountry"]],
                         [("People's Republic of China", 1), ("USA", 1), ("not known", 1)])

    def test_missing_files(self):
        self.assertEqual((self.empty["launches"], self.empty["rows"], self.empty["byCause"]), (0, [], []))
        self.assertEqual({r["country"] for r in self.bare["rows"]}, {"not known"})


if __name__ == "__main__":
    unittest.main()
