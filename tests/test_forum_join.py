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


if __name__ == "__main__":
    unittest.main()
