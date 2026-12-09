"""The graded report log (launch/reports.py) and its collect step, offline, on made-up reports."""
import json
import runpy
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

import gh_api

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import reports  # noqa: E402

ART = {"title": "Rocket set for launch", "site": "SpaceNews", "url": "https://news.example/a",
       "published_at": "2026-12-08T10:00:00Z", "launches": ["ll2-1"]}
THREAD = {"topic": "1234", "url": "https://forum.nasaspaceflight.com/index.php?topic=1234.0",
          "title": "Yaogan - CZ-2D - JSLC - 05:28UTC, September 28, 2024", "date": "2024-09-28", "time": "05:28",
          "vehicle": "CZ-2D"}


class TestReports(unittest.TestCase):
    def test_grades_by_source_type(self):
        self.assertEqual(reports.grade("NASA", "news"), "A")
        self.assertEqual(reports.grade("spacex", "news"), "A")
        self.assertEqual(reports.grade("SpaceNews", "news"), "B")
        self.assertEqual(reports.grade(None, "news"), "B")
        self.assertEqual(reports.grade("NASA", "forum"), "C")

    def test_news_reports_carry_first_seen(self):
        (r,) = reports.from_news({"articles": [ART, {"title": "no link"}]}, "2026-12-09T00:11:00Z")
        self.assertEqual((r["kind"], r["grade"], r["first_seen_utc"], r["retro"]),
                         ("news", "B", "2026-12-09T00:11:00Z", False))
        self.assertEqual(r["launch_hint"], {"ll2": ["ll2-1"]})
        self.assertTrue(r["id"].startswith("snapi:"))

    def test_forum_threads_are_retro_with_no_first_seen(self):
        (r,) = reports.from_nsf({"links": [THREAD, {"topic": "9"}]})
        self.assertEqual((r["id"], r["grade"], r["retro"], r["first_seen_utc"]), ("nsf:1234", "C", True, None))
        self.assertEqual(r["launch_hint"], {"date": "2024-09-28", "time": "05:28", "vehicle": "CZ-2D"})

    def test_union_keeps_earliest_first_seen_and_every_launch_id(self):
        old = reports.log([], reports.from_news({"articles": [ART]}, "2026-12-08T12:00:00Z"), "2026-12-08T12:00:00Z")
        later = reports.from_news({"articles": [{**ART, "launches": ["ll2-2"], "title": "Rocket set (updated)"}]},
                                  "2026-12-09T00:00:00Z")
        doc = reports.log([None, old], later, "2026-12-09T00:00:00Z")
        (r,) = doc["reports"]
        self.assertEqual(r["first_seen_utc"], "2026-12-08T12:00:00Z")
        self.assertEqual(r["launch_hint"]["ll2"], ["ll2-1", "ll2-2"])
        self.assertEqual(r["title"], "Rocket set (updated)")
        self.assertEqual((doc["n"], doc["by_grade"]), (1, {"A": 0, "B": 1, "C": 0}))

    def test_a_report_sets_no_match_vehicle_or_join(self):
        doc = reports.log([], reports.from_news({"articles": [ART]}, "t") + reports.from_nsf({"links": [THREAD]}), "t")
        for r in doc["reports"]:
            self.assertFalse({"match", "level", "vehicle", "join", "named"} & set(r), r)


def not_found(url, timeout=0):
    if (api := gh_api.answer(url)) is not None:   # release listed without the asset: no copy yet
        return api
    raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)


def down(url, timeout=0):
    raise urllib.error.HTTPError(url, 503, "Service Unavailable", {}, None)


class TestCollectStep(unittest.TestCase):
    def run_step(self, getter, lane=None, nsf=True, cached=None):
        mod = runpy.run_path(str(ROOT / "tools" / "launch.py"), run_name="reports_test")
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            data = root / "data"
            data.mkdir()
            (root / "history").mkdir()
            if nsf:
                (root / "history" / "nsf_links.json").write_text(json.dumps({"links": [THREAD]}), encoding="utf-8")
            if cached:
                (data / "reports.json").write_text(json.dumps(cached), encoding="utf-8")
            snap = {"generated_at": "2026-12-09T00:11:00Z",
                    "lanes": {"news": lane or {"status": "ok", "fetched_at": "2026-12-09T00:11:00Z",
                                               "from_previous": False}},
                    "news": {"read_at": "2026-12-09T00:11:02Z", "articles": [ART]}}
            st = mod["update_reports"](snap, data, root, getter)
            p = data / "reports.json"
            return st, (json.loads(p.read_text(encoding="utf-8")) if p.exists() else None)

    def test_first_run_writes_news_and_forum_reports(self):
        st, doc = self.run_step(not_found)
        self.assertEqual((st["status"], doc["n"], doc["by_grade"]["C"]), ("ok", 2, 1))
        news = next(r for r in doc["reports"] if r["kind"] == "news")
        self.assertEqual(news["first_seen_utc"], "2026-12-09T00:11:02Z")

    def test_carried_news_lane_adds_no_news_reports(self):
        st, doc = self.run_step(not_found, lane={"status": "failed", "from_previous": True})
        self.assertEqual([r["kind"] for r in doc["reports"]], ["forum"])

    def test_published_copy_is_unioned(self):
        old = reports.log([], [{**reports.from_news({"articles": [ART]}, "2026-12-01T00:00:00Z")[0], "id": "snapi:old"}],
                          "2026-12-01T00:00:00Z")
        st, doc = self.run_step(lambda url, timeout=0: json.dumps(old).encode())
        self.assertEqual((doc["n"], st["added"]), (3, 2))

    def test_unreadable_copies_write_no_smaller_log(self):
        st, doc = self.run_step(down, cached={"reports": []})
        self.assertEqual(st["status"], "held")
        self.assertIsNone(doc)


if __name__ == "__main__":
    unittest.main()
