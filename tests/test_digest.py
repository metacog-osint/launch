"""launch/digest.py: running counts of the reviews' causes. Offline."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import digest as dg  # noqa: E402

SCORES = {"generated_at": "2026-12-17T12:00:00Z", "method": "launch-1.29",
          "causes": [{"id": "tie-place-rule", "label": "Place rule did not take it"}],
          "repeats": [{"id": "miss:path:unexplained", "n": 2, "since": "2026-12-10T00:00:00Z",
                       "fixtures": [{"label": "A"}, {"label": "B"}]}],
          "launches": [
              {"id": "ll2:a", "label": "A", "time": "2026-12-14T00:00:00Z", "site": "Vandenberg", "rows": [
                  {"key": "notice_tie", "verdict": "not made", "cause": {"id": "tie-place-rule", "current": True}},
                  {"key": "liftoff", "verdict": "hit"}]},
              {"id": "ll2:b", "label": "B", "time": "2026-12-03T00:00:00Z", "site": "Plesetsk", "rows": [
                  {"key": "notice_tie", "verdict": "not made", "cause": {"id": "listed-not-read", "current": True}},
                  {"key": "path", "verdict": "miss", "cause": {"id": "unexplained", "current": False}}]},
              {"id": "ll2:c", "label": "C", "time": "2026-12-05T00:00:00Z", "site": None, "rows": []}]}
LOG = {"launches": [
    {"ll2": "a", "location": "Vandenberg SFB, CA, USA", "watch": [{"flag": "net-outside"}]},
    {"ll2": "b", "location": "Plesetsk Cosmodrome, Russian Federation",
     "watch": [{"flag": "notice-cancelled"}, {"flag": "notice-cancelled"}]}],
    "review_counts": {"slipped": 2}}


class Digest(unittest.TestCase):
    def test_counts(self):
        d = dg.digest(SCORES, [LOG, None, {"review_counts": {"slipped": 1}}])
        self.assertEqual(d["by_cause"], {"tie-place-rule": 1, "listed-not-read": 1, "unexplained": 1})
        self.assertEqual(d["by_site"], {"Plesetsk": {"listed-not-read": 1, "unexplained": 1},
                                        "Vandenberg": {"tie-place-rule": 1}})
        self.assertEqual(list(d["by_country"]), ["Russian Federation", "USA"])
        self.assertEqual(d["by_key"]["notice_tie"], {"tie-place-rule": 1, "listed-not-read": 1})
        self.assertEqual(d["watch"], {"notice-cancelled": 2, "net-outside": 1})
        self.assertEqual(d["review_counts"], {"slipped": 3})
        self.assertEqual([r["launch"] for r in d["rows"]], ["B", "B", "A"])
        self.assertEqual(d["launches"], 3)

    def test_unknown_place(self):
        d = dg.digest({"launches": [{"id": "x", "label": "X", "time": "t", "rows": [
            {"key": "path", "verdict": "miss", "cause": {"id": "unexplained"}}]}]}, [])
        self.assertEqual((d["rows"][0]["site"], d["rows"][0]["country"]), (dg.UNKNOWN, dg.UNKNOWN))
        self.assertEqual(dg.country("Somewhere, Kazakhstan"), "Kazakhstan")
        self.assertEqual(dg.country(None), dg.UNKNOWN)

    def test_markdown(self):
        md = dg.markdown(dg.digest(SCORES, [LOG]))
        self.assertIn("| `tie-place-rule` | 1 | Place rule did not take it |", md)
        self.assertIn("- `miss:path:unexplained` (2, since 2026-12-10T00:00:00Z): A, B", md)
        self.assertIn("| Russian Federation | 2 |", md)
        self.assertIn("- `notice-cancelled`: 2", md)
        self.assertEqual(dg.markdown(dg.digest(None, []))[:22], "# Launch review digest")


if __name__ == "__main__":
    unittest.main()
