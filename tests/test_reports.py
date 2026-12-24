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
        self.assertEqual(r["launch_hint"], {"ll2": ["ll2-1"], "ll2_seen": {"ll2-1": "2026-12-09T00:11:00Z"}})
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

    def test_an_article_that_gains_a_launch_id_keeps_each_tie_time(self):
        first = reports.log([], reports.from_news({"articles": [ART]}, "2026-12-08T12:00:00Z"), "2026-12-08T12:00:00Z")
        later = reports.from_news({"articles": [{**ART, "launches": ["ll2-1", "ll2-2"]}]}, "2026-12-09T06:00:00Z")
        doc = reports.log([first], later, "2026-12-09T06:00:00Z")
        (r,) = doc["reports"]
        self.assertEqual(r["launch_hint"]["ll2_seen"], {"ll2-1": "2026-12-08T12:00:00Z", "ll2-2": "2026-12-09T06:00:00Z"})
        self.assertEqual(r["first_seen_utc"], "2026-12-08T12:00:00Z")
        again = reports.from_news({"articles": [{**ART, "launches": ["ll2-1", "ll2-2"]}]}, "2026-12-10T06:00:00Z")
        (r2,) = reports.log([doc], again, "2026-12-10T06:00:00Z")["reports"]
        self.assertEqual(r2["launch_hint"]["ll2_seen"], r["launch_hint"]["ll2_seen"])

    def test_ties_logged_before_per_id_times_stay_unknown(self):
        legacy = {"generated_at": "2026-12-01T00:00:00Z", "reports": [
            {"id": "snapi:x", "kind": "news", "title": "T", "first_seen_utc": "2026-12-01T00:00:00Z",
             "published_utc": "2026-11-30T23:00:00Z", "launch_hint": {"ll2": ["ll2-1"]}}]}
        fresh = [{"id": "snapi:x", "kind": "news", "title": "T", "first_seen_utc": "2026-12-05T00:00:00Z",
                  "published_utc": "2026-11-30T23:00:00Z",
                  "launch_hint": {"ll2": ["ll2-1", "ll2-3"], "ll2_seen": {"ll2-1": "2026-12-05T00:00:00Z",
                                                                          "ll2-3": "2026-12-05T00:00:00Z"}}}]
        (r,) = reports.log([legacy], fresh, "2026-12-05T00:00:00Z")["reports"]
        self.assertEqual(r["launch_hint"]["ll2_seen"], {"ll2-1": None, "ll2-3": "2026-12-05T00:00:00Z"})
        (only,) = reports.log([legacy], [], "2026-12-05T00:00:00Z")["reports"]
        self.assertEqual(only["launch_hint"]["ll2_seen"], {"ll2-1": None})

    def test_first_title_and_publication_time_are_kept_beside_a_change(self):
        first = reports.log([], reports.from_news({"articles": [ART]}, "2026-12-08T12:00:00Z"), "t")
        changed = reports.from_news({"articles": [{**ART, "title": "Rocket set (updated)",
                                                  "published_at": "2026-12-08T13:00:00Z"}]}, "2026-12-09T00:00:00Z")
        (r,) = reports.log([first], changed, "t")["reports"]
        self.assertEqual((r["title"], r["published_utc"]), ("Rocket set (updated)", "2026-12-08T13:00:00Z"))
        self.assertEqual((r["first_title"], r["first_published_utc"]), (ART["title"], ART["published_at"]))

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

    def published_split(self, fail_part=None):
        old = made_log("2026-12-01T00:00:00Z")
        site = {"https://launch.theintelligence.company/" + p: json.dumps(d).encode()
                for p, d in reports.split(old).items()}

        def getter(url, timeout=0):
            if fail_part and url.endswith(fail_part):
                return down(url)
            if url in site:
                return site[url]
            return not_found(url)
        return old, getter

    def test_a_split_published_copy_is_read_in_full(self):
        old, getter = self.published_split()
        st, doc = self.run_step(getter)
        self.assertTrue(st["published"])
        self.assertLessEqual({r["id"] for r in old["reports"]}, {r["id"] for r in doc["reports"]})

    def test_an_unreadable_part_makes_the_published_copy_unreadable(self):
        _, getter = self.published_split(fail_part="2013.json")

        def no_release(url, timeout=0):
            return down(url) if "/releases/" in url else getter(url, timeout)
        st, doc = self.run_step(no_release, cached={"reports": []})
        self.assertEqual(st["status"], "held")
        self.assertIsNone(doc)

    def test_unreadable_copies_write_no_smaller_log(self):
        st, doc = self.run_step(down, cached={"reports": []})
        self.assertEqual(st["status"], "held")
        self.assertIsNone(doc)


def made_log(at="2026-12-09T00:11:00Z"):
    """A made-up log across years: forum threads of 2013 and 2025, news of 2026, a record with no time."""
    rows = [{"id": f"nsf:{y}", "kind": "forum", "grade": "C", "launch_hint": {"date": f"{y}-05-01"}} for y in (2013, 2025)]
    rows += reports.from_news({"articles": [ART]}, at)
    rows += [{"id": "x:gcat", "kind": "social", "grade": "C", "launch_hint": {"gcat": "2019-042"},
              "posted_utc": "2026-01-01T00:00:00Z"}, {"id": "x:none", "kind": "social", "grade": "C"}]
    return reports.log([], rows, at)


class TestSplit(unittest.TestCase):
    def test_year_is_the_launchs_then_the_records_own(self):
        by_id = {r["id"]: reports.year_of(r) for r in made_log()["reports"]}
        self.assertEqual(by_id["nsf:2013"], "2013")
        self.assertEqual(by_id["x:gcat"], "2019")                           # the launch's year, not the post's
        self.assertEqual(by_id[reports.from_news({"articles": [ART]}, "t")[0]["id"]], "2026")
        self.assertEqual(by_id["x:none"], reports.UNDATED)

    def test_every_record_is_in_exactly_one_part_and_the_index_holds_the_recent_years(self):
        doc = made_log()
        out = reports.split(doc)
        index = out[reports.INDEX_PATH]
        parts = {p: d for p, d in out.items() if p != reports.INDEX_PATH}
        self.assertEqual(sorted(parts), ["data/reports/2013.json", "data/reports/2019.json", "data/reports/2025.json",
                                         "data/reports/2026.json", "data/reports/undated.json"])
        ids = [r["id"] for d in parts.values() for r in d["reports"]]
        self.assertEqual(sorted(ids), sorted(r["id"] for r in doc["reports"]))
        self.assertEqual(index["recent_since"], "2024")
        self.assertEqual({r["id"] for r in index["reports"]}, {r["id"] for r in doc["reports"]
                                                               if reports.year_of(r) in ("2025", "2026")})
        self.assertEqual((index["n_all"], index["n"]), (5, 2))
        self.assertEqual(reports.part_paths(index), sorted(parts))
        self.assertEqual(index["schema"], reports.SCHEMA)                  # the old address keeps its form

    def test_joined_gives_back_the_whole_log(self):
        doc = made_log()
        out = reports.split(doc)
        index = out.pop(reports.INDEX_PATH)
        back = reports.joined(index, list(out.values()))
        self.assertEqual(back["reports"], doc["reports"])
        self.assertEqual(reports.joined({"reports": doc["reports"]}, [])["n"], doc["n"])   # a copy from before the split

    def test_a_forum_record_file_is_one_compact_record_a_line(self):
        mod = runpy.run_path(str(ROOT / "tools" / "launch.py"), run_name="reports_test")
        for rows in (made_log()["reports"], []):
            doc = {"name": "nsf-wayback", "n": len(rows), "reports": rows}
            text = mod["dump_records"](doc)
            self.assertEqual(json.loads(text), doc)
            self.assertEqual(len(text.splitlines()), 6 + len(rows) if rows else 5)


def claim(**over):
    """A private individual's post in the form it is kept in. Made up."""
    r = {"id": "unconfirmed-2026-01-02:01", "kind": "social", "platform": "x", "publisher": "X", "author_kind": "member",
         "title": "A post says a Testrocket flies on 5 January", "title_kind": "ours", "claim": "speculation",
         "posted_utc": "2026-01-02T03:04:00Z", "posted_precision": "minute", "time_basis": "source",
         "launch_hint": {"ll2": ["11111111-2222-3333-4444-555555555555"], "tie": "named"}}
    return {**r, **over}


class TestUnconfirmedClaims(unittest.TestCase):
    RUN = "unconfirmed-2026-01-02"

    def refused(self, r, want):
        got = reports.check_records([reports.normalize(r, self.RUN)])
        self.assertTrue(any(want in g for g in got), (want, got))
        with self.assertRaises(ValueError):
            reports.add(None, [r], self.RUN, "2026-01-03T00:00:00Z")

    def test_the_form_is_accepted_and_marked(self):
        r = reports.normalize(claim(), self.RUN)
        self.assertEqual(reports.check_records([r]), [])
        self.assertEqual((r["grade"], r["check"]), ("C", {"state": "unconfirmed"}))
        self.assertFalse({"url", "archive_url", "via", "extract", "watcher"} & set(r))
        (p,) = reports.add(None, [claim()], self.RUN, "2026-01-03T00:00:00Z")["reports"]
        self.assertEqual(p, r)

    def test_a_link_is_refused(self):
        for k in ("url", "archive_url"):
            self.refused(claim(**{k: "https://x.com/i/status/9999999999999999999"}), f"carries no {k}")
        for t in ("See https://example.org/p", "See x.com/i/status/1", "See bsky.app/profile/x", "See t.co/abc"):
            self.refused(claim(title=t), "carries a link")

    def test_an_id_from_the_platform_is_refused(self):
        for i in ("x:9999999999999999999", "x:9999999999999999999#a", "bsky:did:plc:abc/3kabc", "unconfirmed-2026-01-02",
                  "unconfirmed-2026-01-02:9999999999999999999", "unconfirmed-2026-01-02:a1b2c3"):
            self.refused(claim(id=i), "the id of a private individual's post")
        self.refused(claim(id="other-2026-01-02:01"), "starts with its run's name")
        self.refused(claim(title="Post 9999999999999999999 says so"), "an id from the platform")
        self.refused(claim(launch_hint={"payload": "9999999999999999999"}), "an id from the platform")
        self.refused(claim(launch_hint={"ll2": ["9999999999999999999"]}), "not a Launch Library 2 id")

    def test_a_handle_or_a_name_for_a_publisher_is_refused(self):
        self.refused(claim(title="@someone says a Testrocket flies"), "a handle")
        self.refused(claim(launch_hint={"vehicle": "Testrocket, says u/someone"}), "a handle")
        self.refused(claim(publisher="Some One"), "the platform's name")
        self.refused(claim(watcher="some-one"), "carries no watcher")

    def test_other_fields_finer_times_and_other_marks_are_refused(self):
        self.refused(claim(extract={"outcome": "flew"}), "carries no extract")
        self.refused(claim(title_kind="source"), "in Launch's words")
        self.refused(claim(posted_utc="2026-01-02T03:04:05Z"), "no finer")       # an X post's number holds its second
        self.refused(claim(posted_precision="second"), "no finer")
        for state in ("unchecked", "confirmed"):
            self.refused(claim(check={"state": state}), "marked unconfirmed")

    def test_the_rule_is_for_private_individuals_social_posts_only(self):
        thread = claim(kind="forum", platform="forum", publisher="A forum", url="https://example.org/t/1", id="f:1")
        self.assertEqual(reports.check_records([reports.normalize(thread, "run-1")]), [])
        analyst = claim(author_kind="analyst", publisher="An Analyst", url="https://x.com/i/status/1", id="x:1")
        self.assertEqual(reports.check_records([reports.normalize(analyst, "run-1")]), [])
        bad = reports.check_records([reports.normalize(dict(analyst, check={"state": "unconfirmed"}), "run-1")])
        self.assertTrue(any("only for a private individual's post" in b for b in bad), bad)
        self.refused(claim(kind="news", url="https://x.com/i/status/1"), "carries no url")     # the platform decides too
        # The earlier run's name lets no new post through.
        early = dict(reports.normalize(claim(id="relay:testrocket-1", lang="en"), "social-2026-12-10"),
                     posted_utc="2026-12-09T00:00:00Z", check={"state": "unchecked"})
        self.assertEqual(reports.check_records([early]), [])
        self.assertTrue(reports.check_records([dict(early, posted_utc="2026-12-11T00:00:00Z")]))
        for over in ({"url": "https://x.com/i/status/1"}, {"id": "x:9999999999999999999"}):
            self.assertTrue(any("a link or an id" in p for p in reports.check_records([dict(early, **over)])), over)

    def test_an_older_copy_of_the_log_never_brings_a_private_posts_link_back(self):
        linked = dict(claim(id="weibo:9999999999999999", platform="weibo", publisher="Weibo"),
                      url="https://m.weibo.cn/detail/9999999999999999", first_seen_utc=None)
        kept = reports.normalize(claim(), self.RUN)
        analyst = dict(linked, id="x:9999999999999999999", author_kind="analyst", platform="x", url="https://x.com/i/status/1")
        thread = dict(linked, id="forum:1234567890", kind="forum", platform="forum", url="https://example.org/t/1")
        doc = reports.log([{"generated_at": "2026-01-01T00:00:00Z", "reports": [linked, analyst, thread]}], [kept],
                          "2026-01-03T00:00:00Z")
        self.assertEqual({r["id"] for r in doc["reports"]}, {analyst["id"], thread["id"], kept["id"]})

    def test_every_filed_record_passes(self):
        got, problems = reports.from_files(ROOT / reports.RECORDS_DIR)
        self.assertEqual(problems, [])
        for r in got:
            if reports.unconfirmed_form(r):
                self.assertFalse(set(r) - reports.UNCONFIRMED_FIELDS, r["id"])


if __name__ == "__main__":
    unittest.main()
