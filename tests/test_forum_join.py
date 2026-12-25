"""catalog.forum_targets: NOTAM texts quoted on the forum join a launch by NOTAM, else by window and place, missiles
included. Offline; the notices are made up."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from launch import catalog  # noqa: E402


def ring(lat, lon, d=0.3):
    return [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]


PLESETSK, KURA = [40.6, 62.9], [161.0, 57.5]
GCAT = [{"id": "gcat:2025-S50", "tag": "2025-S50", "time": "2025-10-22T13:00:00Z", "country": "RU"}]
INFO = {"gcat:2025-S50": {"time": "2025-10-22T13:00:00Z", "pad": PLESETSK, "vehicle": "Yars", "kind": "Missile test"}}


def notice(nid, number, fir, start, end, lat, lon, **kw):
    return {"id": f"{number} {fir}", "number": number, "fir": fir, "locations": [fir], "start": start, "end": end,
            "rings": [ring(lat, lon)], "ring_basis": "text", "issuing_state": "RU", "named_states": [],
            "text": f"{number} NOTAMN ...", "quoted": {"thread": "1", "post": nid, "url": "https://example.org/p",
                                                      "archived": "https://web.archive.org/x", "posted_utc": start},
            **kw}


IMPACT = notice("1", "Y0950/25", "UHMM", "2025-10-22T12:00:00Z", "2025-10-22T15:00:00Z", *reversed(KURA))
HELD = notice("2", "A1234/25", "ULLL", "2025-10-22T12:00:00Z", "2025-10-22T15:00:00Z", 63.0, 41.0)
CANCEL = notice("3", "A1235/25", "ULLL", "2025-10-22T12:00:00Z", "2025-10-22T15:00:00Z", 63.0, 41.0, type="cancel")
LONG = notice("4", "A1236/25", "ULLL", "2025-06-01T00:00:00Z", "2025-10-30T00:00:00Z", 63.0, 41.0)
EARLY = notice("5", "A0001/24", "ULLL", "2024-03-01T00:00:00Z", "2024-03-01T03:00:00Z", 63.0, 41.0)


class ForumJoin(unittest.TestCase):
    def setUp(self):
        held = {"chart": {"A1234/25": {catalog.joey_firs(HELD): {"chart:e1"}}}, "joey": {}, "nfc": {}}
        self.by, self.counts = catalog.forum_targets({"notices": [IMPACT, HELD, CANCEL, LONG, EARLY]}, GCAT, INFO,
                                                     {"RU"}, {}, held)

    def test_a_missile_tests_impact_area_joins_by_window_and_place(self):
        (n,) = self.by["gcat:2025-S50"]
        self.assertEqual((n["number"], n["join"]["by"]), ("Y0950/25", "window"))
        self.assertEqual(self.counts["window_by_kind"], {"Missile test": 1})

    def test_a_notice_another_source_holds_goes_to_its_record_as_a_check(self):
        (n,) = self.by["chart:e1"]
        self.assertEqual((n["held_by"], n["join"]), ("chart", {"by": "notam"}))
        page = catalog.forum_notices([n])
        self.assertEqual(page[0]["held"], "chart")
        self.assertNotIn("text", page[0])
        self.assertNotIn("rings", page[0])

    def test_cancellations_and_long_windows_are_left_out_and_counted(self):
        self.assertEqual(self.counts["left_out"], {"cancellation": 1, "window over 62 days": 1})
        self.assertEqual((self.counts["unjoined"], self.counts["unjoined_by_year"]), (1, {"2024": 1}))

    def test_page_record_keeps_the_text_and_where_it_was_quoted(self):
        page = catalog.forum_notices(self.by["gcat:2025-S50"])[0]
        self.assertEqual(page["text"], "Y0950/25 NOTAMN ...")
        self.assertEqual(set(page["quoted"]), {"url", "archived", "posted_utc"})

    def test_another_states_notice_does_not_join_a_missile(self):
        # a drop zone issued by a state that does not launch, its own launch not in the window
        other = dict(IMPACT, id="F0001/25 FAJO", number="F0001/25", fir="FAJO", issuing_state="ZA")
        by, counts = catalog.forum_targets({"notices": [other]}, GCAT, INFO, {"RU"}, {}, {})
        self.assertEqual((by, counts["unjoined_why"]), ({}, {"no launch in the window": 1}))
        named = dict(other, named_states=["RU"])   # naming the launching state is not issuing it
        self.assertEqual(catalog.forum_targets({"notices": [named]}, GCAT, INFO, {"RU"}, {}, {})[0], {})

    def test_a_quote_with_no_fir_matches_a_number_only_near_the_launch(self):
        held = {"nfc": {"Z0001/25": {frozenset({"ZLHW"}): {"gcat:2025-S50"}}}}
        near = dict(IMPACT, id="Z0001/25 2025-10-20", number="Z0001/25", fir=None, locations=[], issuing_state=None,
                    start="2025-10-20T00:00:00Z", end="2025-10-20T02:00:00Z")
        by, _ = catalog.forum_targets({"notices": [near]}, GCAT, INFO, {"RU"}, {}, held)
        self.assertEqual(by["gcat:2025-S50"][0]["held_by"], "nfc")
        far = dict(near, id="Z0001/25 2025-03-01", start="2025-03-01T00:00:00Z", end="2025-03-01T02:00:00Z")
        self.assertEqual(catalog.forum_targets({"notices": [far]}, GCAT, INFO, {"RU"}, {}, held)[0], {})

    def test_a_daily_schedule_must_be_open_at_the_launch(self):
        daily = dict(IMPACT, start="2025-10-20T06:00:00Z", end="2025-10-23T09:00:00Z", schedule="DAILY 0600-0900")
        by, counts = catalog.forum_targets({"notices": [daily]}, GCAT, INFO, {"RU"}, {}, {})   # the launch is at 13:00
        self.assertEqual((by, counts["unjoined_why"]), ({}, {"no launch in the window": 1}))
        open_then = dict(daily, schedule="DAILY 1200-1500", end="2025-10-23T15:00:00Z")
        self.assertIn("gcat:2025-S50", catalog.forum_targets({"notices": [open_then]}, GCAT, INFO, {"RU"}, {}, {})[0])

    def test_nfc_copy_of_a_forum_notice_becomes_the_check(self):
        page = catalog.forum_notices([dict(IMPACT, join={"by": "window"})])
        nfc = [{"number": "Y0950/25", "fir": "UHMM", "ring": ring(57.5, 161.0)}]
        self.assertEqual(catalog.forum_over_nfc(nfc, page), 1)
        self.assertTrue(nfc[0]["forum"])
        self.assertEqual(nfc[0]["gap_nm"], 0)
        self.assertNotIn("ring", nfc[0])


LAPTEV = [[99.0, 83.0], [99.0, 80.5], [106.83, 78.67], [106.83, 78.33], [109.67, 77.83], [121.67, 77.33], [134.5, 76.0],
          [137.0, 77.17], [137.0, 83.0], [99.0, 83.0]]
NUDOL = {"id": "gcat:2019-S84", "tag": "2019-S84", "time": None, "date": "2019-11-15", "country": "RU", "range_km": 3000.0}


class DayJoin(unittest.TestCase):
    """The Nudol' flight of 15 Nov 2019, which GCAT gives a date and no time, and its two NOTAMs (catalog.day_join)."""

    def notice(self, number="P3777/19", **kw):
        return dict(notice("9", number, None, "2019-11-15T03:00:00Z", "2019-11-15T04:00:00Z", 0, 0),
                    **{"locations": [], "rings": [LAPTEV], **kw})

    def join(self, *notices, flights=(NUDOL,)):
        info = {g["id"]: {"time": g.get("time") or f"{g['date']}T00:00:00Z", "pad": PLESETSK, "vehicle": "Nudol'",
                          "kind": "Missile test"} for g in flights}
        return catalog.forum_targets({"notices": list(notices)}, list(flights), info, {"RU"}, {}, {})

    def test_both_notices_join_the_flight(self):
        by, counts = self.join(self.notice(), self.notice("Q6435/19"))
        got = by["gcat:2019-S84"]
        self.assertEqual([n["number"] for n in got], ["P3777/19", "Q6435/19"])
        self.assertEqual((got[0]["join"]["by"], got[0]["join"]["day_only"], counts["by_window"]), ("window", True, 2))
        self.assertAlmostEqual(got[0]["join"]["nm"], 1594, delta=15)
        self.assertNotIn("after_start_h", got[0]["join"])

    def test_nothing_else_that_day_may_be_the_flight(self):
        second = dict(NUDOL, id="gcat:2019-S85", tag="2019-S85")
        self.assertEqual(self.join(self.notice(), flights=(NUDOL, second))[0], {})
        timed = dict(second, time="2019-11-15T03:20:00Z")      # a timed launch in the window has the notice
        (tag,) = self.join(self.notice(), flights=(NUDOL, timed))[0]
        self.assertEqual(tag, "gcat:2019-S85")

    def test_what_the_date_alone_does_not_join(self):
        for why, kw in {"another day": {"start": "2019-11-14T03:00:00Z", "end": "2019-11-14T04:00:00Z"},
                        "open over a day": {"end": "2019-11-16T04:00:00Z"},
                        "another state's": {"issuing_state": "KZ"},
                        "no area": {"rings": []},
                        "past the flight's range": {"rings": [ring(57.5, 161.0), ring(50.0, 170.0)]}}.items():
            with self.subTest(why):
                self.assertEqual(self.join(self.notice(**kw))[0], {})


TASMANIA = [[162.46667, -55.2], [163.0, -54.86667], [163.0, -54.25], [147.66667, -44.28333], [146.71667, -44.83333],
            [162.46667, -55.2]]
TUNDRA = {"id": "gcat:2021-113", "tag": "2021-113", "time": "2021-11-25T01:09:13Z", "country": "RU", "inc": 63.8}
KUAIZHOU = {"id": "gcat:2021-112", "tag": "2021-112", "time": "2021-11-24T23:41:00Z", "country": "CN", "inc": 97.45}
JIUQUAN = [100.29, 40.96]


class FarJoin(unittest.TestCase):
    """F3482/21 YMMM, a debris area south of Tasmania 8,683 NM from Plesetsk, and Tundra #5 (catalog.far_join)."""

    def notice(self, **kw):
        base = notice("10", "F3482/21", "YMMM", "2021-11-25T00:30:00Z", "2021-11-26T02:30:00Z", 0, 0)
        return dict(base, **{"rings": [TASMANIA], "issuing_state": "AU", "named_states": ["RU"],
                             "schedule": "DAILY 0030/0230", **kw})

    def join(self, *notices, flights=(TUNDRA, KUAIZHOU)):
        pads = {"gcat:2021-112": JIUQUAN}
        info = {g["id"]: {"time": g["time"], "pad": pads.get(g["id"], PLESETSK), "vehicle": "Soyuz-2.1b",
                          "kind": catalog.P.ORBITAL} for g in flights}
        return catalog.forum_targets({"notices": list(notices)}, list(flights), info, {"RU", "CN", "AU"}, {}, {})

    def test_the_debris_area_joins_its_launch(self):
        by, counts = self.join(self.notice())
        (got,) = by["gcat:2021-113"]
        j = got["join"]
        self.assertEqual((j["by"], j["candidates"], counts["by_track"]), ("track", 1, 1))
        self.assertAlmostEqual(j["nm"], 8683, delta=20)
        self.assertEqual((j["track"]["inc"], j["track"]["north"]), (63.8, False))
        self.assertLess(j["track"]["nm"], 150)
        self.assertTrue(20 <= j["track"]["t_min"] <= 60)

    def test_what_the_track_does_not_join(self):
        for why, kw, flights in (
                ("names no state", {"named_states": []}, (TUNDRA,)),
                ("names another state", {"named_states": ["CN"]}, (TUNDRA,)),
                ("window misses the launch", {"start": "2021-11-25T04:00:00Z", "end": "2021-11-25T06:00:00Z",
                                              "schedule": None}, (TUNDRA,)),
                ("track misses the area", {"rings": [ring(-30.0, 60.0, 1.0)]}, (TUNDRA,)),
                ("no inclination", {}, (dict(TUNDRA, inc=None),)),
                ("two launches fit", {}, (TUNDRA, dict(TUNDRA, id="gcat:2021-X1", tag="2021-X1",
                                                       time="2021-11-25T01:20:00Z")))):
            with self.subTest(why):
                self.assertEqual(self.join(self.notice(**kw), flights=flights)[0], {})

    def test_a_near_launch_is_the_window_joins(self):
        """A pad within JOEY_NM is the window join's to judge: the track join leaves it alone."""
        near = self.notice(rings=[ring(63.0, 45.0)], schedule=None)
        by, counts = self.join(near, flights=(TUNDRA,))
        self.assertEqual(by["gcat:2021-113"][0]["join"]["by"], "window")
        self.assertEqual(counts.get("by_track", 0), 0)


if __name__ == "__main__":
    unittest.main()
