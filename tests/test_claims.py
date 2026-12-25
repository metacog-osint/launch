"""launch/claims.py: what forum thread titles claimed before lift-off. Offline, made-up threads."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))
sys.path.insert(1, str(ROOT / "tools"))

import backtest_claim_calls as CC  # noqa: E402
import backtest_claims as B  # noqa: E402
from launch import claims as C  # noqa: E402

T0 = "2025-06-10T04:00:00Z"


def both(title, forum=C.NSF):
    pay, veh = C.split(title, forum)
    return C.payload_claim(pay), C.vehicle_claim(veh)


def tl(*titles, forum=C.NSF):
    return [(x["title"], x["proof"]) for x in C.timeline([{"title": t, "at": at, "captured": cap} for t, at, cap in titles], T0, forum)]


class Reading(unittest.TestCase):
    def test_payload_and_vehicle_apart(self):
        p, v = both("Yaogan 43 - CZ-4B - Xichang - September 2, 2024 (~01:30 UTC)")
        self.assertEqual((p["series"], p["firm"], v["names"], v["firm"]), (["Yaogan"], C.STATED, ["LM-4B"], C.STATED))

    def test_a_question_mark_is_a_guess_and_an_unknown_is_no_claim(self):
        p, v = both("? - CZ-4C? - Jiuquan - October 14, 2024 (~23:30 UTC)")
        self.assertEqual((p["firm"], v["firm"], v["names"]), (C.NONE, C.GUESSED, ["LM-4C"]))
        p, v = both("Неизв. КА -- Неизв. РН -- Тайюань -- 05.05.2022 после 02:30 UTC", C.NK)
        self.assertEqual((p["firm"], v["firm"]), (C.NONE, C.NONE))

    def test_two_vehicles_are_one_guess_with_two_answers(self):
        v = both("? - Gushenxing-1/Lijian-1 - Jiuquan - March 1, 2025 (~10:20 UTC)")[1]
        self.assertEqual((v["names"], v["firm"]), (["Ceres-1", "Lijian-1"], C.GUESSED))
        self.assertTrue(C.vehicle_right(v["names"], "Lijian-1"))
        self.assertFalse(C.vehicle_right(v["names"], "Kuaizhou-1A"))

    def test_an_unknown_serial_is_no_doubt(self):
        self.assertEqual(C.vehicle_claim("CZ-6A Y?")["firm"], C.STATED)

    def test_vehicle_first_titles(self):
        p, v = both("SpaceX F9 : Starlink group TBD : Florida : NET April 2025")
        self.assertEqual((p["series"], v["names"]), (["Starlink"], ["Falcon 9"]))

    def test_older_titles(self):
        p, v = both("LIVE: ULA Delta IV - WGS 4 - January 19, 2012")
        self.assertEqual((p["name"], v["names"]), ("WGS 4", ["Delta IV Heavy"]))    # programs.py names every Delta IV this way
        self.assertEqual(both("SCRUBBED: Ariane VA 210 - Star One C3 - now November 10, 2012")[0]["name"], "Star One C3")
        self.assertEqual(both("LIVE Atlas V 401 - GPS IIF-12 - Canaveral SLC-41, February 5, 2016")[0]["name"], "GPS IIF-12")
        self.assertEqual(both("Soyuz-2.1A/Fregat - Vostochniy - Kanopus-V n.º 3 and 4 - March, 2018")[0]["name"],
                         "Kanopus-V n.º 3 and 4")
        self.assertEqual(both("Electron - Flight 16 - LC-1 NET Nov 15 2020")[0]["firm"], C.NONE)
        self.assertEqual(both("Unknown SC -- Unknown LV -- Jiuquan -- 25.01.2022 after 23:00 UTC")[0]["firm"], C.NONE)

    def test_x37b_is_the_us_spaceplane(self):
        p = C.payload_claim("USSF-52 (X-37B OTV-7)")
        self.assertEqual((p["series"], p["programmes"]), ([], ["US Space Force"]))

    def test_russian_names(self):
        p, v = both("Яогань-36 (Yaogan-36) – CZ-2D – Сичан (XSLC) – 24.11.2022", C.NK)
        self.assertEqual((p["series"], v["names"]), (["Yaogan"], ["LM-2D"]))
        self.assertEqual(both("Прогресс МС-10 – Союз-ФГ – Байконур 31/6 – 31.10.2018", C.NK)[1]["names"], ["Soyuz-FG"])

    def test_site_written_before_the_vehicle(self):
        self.assertEqual(both("Неизвестный КА -- Цзюцюань -- CZ-4B(?) -- 27.12.2020 около 15:45 UTC", C.NK)[1]["names"], ["LM-4B"])

    def test_low_orbit_is_no_constellation(self):
        self.assertEqual(both("Qianfan Digui 08A-R - CZ-8 - Hainan - May 17, 2026 (~14:42 UTC)")[0]["series"], ["Qianfan"])


class Right(unittest.TestCase):
    REC = {"flight": "Yaogan 43 02", "payload": "Yaogan 43-02", "programmes": ["Yaogan"], "mtype": "Military / intelligence", "sources": ["gcat"], "gcat": "2024-001", "status": "launched",
           "payloads": {"names": ["Yaogan 43-02-01"]}}

    def claim(self, name, *series):
        return {"firm": C.STATED, "name": name, "series": list(series), "programmes": list(series)}

    def test_series(self):
        self.assertTrue(C.payload_right(self.claim("Yaogan 43", "Yaogan"), self.REC))
        self.assertFalse(C.payload_right(self.claim("Gaofen-3 02", "Gaofen"), self.REC))

    def test_a_name_that_settles_nothing_is_left_open(self):
        self.assertIsNone(C.payload_right(self.claim("Somebody & others"), self.REC))


class Time(unittest.TestCase):
    OLD, NEW = "? - CZ-2C - Jiuquan - June 12, 2025 (~04:00 UTC)", "Shiyan 30 - CZ-2C - Jiuquan - June 10, 2025 (04:00 UTC)"

    def test_a_later_title_is_never_read_as_a_claim(self):
        self.assertEqual(tl((self.OLD, "2025-06-01T00:00:00Z", None), (self.NEW, "2025-06-10T06:00:00Z", None)), [(self.OLD, "other day")])

    def test_the_only_title_giving_the_exact_lift_off_proves_nothing(self):
        # Every reply's subject can be rewritten at once.
        self.assertEqual(tl((self.NEW, "2025-06-01T00:00:00Z", None)), [])

    def test_a_copy_made_before_lift_off_proves_it(self):
        self.assertEqual(tl((self.NEW, "2025-06-01T00:00:00Z", "2025-06-09T00:00:00Z")), [(self.NEW, "captured")])

    def test_a_replaced_title_and_the_one_that_replaced_it(self):
        self.assertEqual(tl((self.OLD, "2025-06-01T00:00:00Z", None), (self.NEW, "2025-06-09T00:00:00Z", None)),
                         [(self.OLD, "followed"), (self.NEW, "dated")])

    def test_a_title_that_tells_the_outcome_is_no_claim(self):
        self.assertEqual(tl((self.OLD, "2025-06-01T00:00:00Z", None), ("FAILURE: " + self.NEW, "2025-06-09T23:00:00Z", None)),
                         [(self.OLD, "followed")])

    def test_standing(self):
        rows = [{"lead": 9.0}, {"lead": 2.0}, {"lead": 0.1}]
        self.assertEqual([(C.standing(rows, d) or {}).get("lead") for d in (0, 1, 3, 10)], [0.1, 2.0, 9.0, None])


class Rested(unittest.TestCase):
    """tools/backtest_claims.py: what a payload claim rested on, and a payload named late."""
    @staticmethod
    def case(*threads):
        return {"threads": [[{"forum": f, "thread": t, "lead": d, "payload": {"firm": firm}} for d, firm in rows] for f, t, rows in threads]}

    def test_the_firmest_of_two_threads(self):
        worked, told = B.RESTED["worked out"]["nk"].split()[0], B.RESTED["reported"]["nsf"].split()[0]
        one = ("nk", worked, [(2.0, C.STATED)])
        self.assertEqual(B.rests(self.case(one)), "worked out")
        self.assertEqual(B.rests(self.case(one, ("nsf", told, [(1.0, C.STATED)]))), "reported")
        self.assertIsNone(B.rests(self.case(("nk", "0", [(1.0, C.STATED)]))))

    def test_each_thread_has_one_label(self):
        n = sum(len(ids.split()) for by in B.RESTED.values() for ids in by.values())
        self.assertEqual(n, len(B.RESTS))

    def test_named_late(self):
        self.assertTrue(B.named_late(self.case(("nk", "1", [(1.0, C.STATED), (5.0, C.NONE)]))))
        self.assertFalse(B.named_late(self.case(("nk", "1", [(5.0, C.STATED), (1.0, C.NONE)]))))
        self.assertFalse(B.named_late(self.case(("nk", "1", [(5.0, C.NONE)]))))

    def test_a_wrong_call_at_low_odds_is_not_let_off(self):
        x = {"rec": {"programmes": ["Yaogan"], "mtype": "Military / intelligence", "payload": "Yaogan 43-02", "payloads": {"names": ["Yaogan 43-02-01"]},
                     "sources": ["gcat"], "gcat": "2024-001", "status": "launched"}, "shares": {"Shiyan": 0.5, "Yaogan": 0.5}}
        self.assertAlmostEqual(CC.miss(None, x), 0.5)
        self.assertAlmostEqual(CC.miss(("Yaogan", 0.9, True), x), 0.02)
        self.assertAlmostEqual(CC.miss(("Gaofen", 0.2, False), x), 0.04 + 0.16 + 0.36)



class NkOneTitle(unittest.TestCase):
    """A Novosti Kosmonavtiki thread whose replies show one title does not date it by the first reply."""

    def thread(self, titles, captured):
        rec = {"id": "L1", "gcat": "G1", "status": "launched", "time": "2024-05-03T09:27:00Z"}
        nk = {"threads": [{"topic": "1", "url": "u", "gcat": "G1", "captured_utc": captured,
                           "titles": [{"title": t, "first_reply_utc": at, "msg": 1} for t, at in titles]}]}
        return C.threads(None, nk, [rec])[0]["titles"]

    def test_one_title_keeps_only_the_capture(self):
        got = self.thread([("Chang'e-6 - CZ-5 - 01.05.2024", "2021-01-01T00:00:00Z")], "2024-06-01T00:00:00Z")
        self.assertEqual([x["at"] for x in got], [None])
        self.assertEqual(C.timeline(got, "2024-05-03T09:27:00Z", C.NK), [])

    def test_two_titles_keep_their_reply_times(self):
        got = self.thread([("A - 01.05.2024", "2024-01-01T00:00:00Z"), ("A - 03.05.2024", "2024-04-01T00:00:00Z")],
                          "2024-06-01T00:00:00Z")
        self.assertEqual([x["at"] for x in got], ["2024-01-01T00:00:00Z", "2024-04-01T00:00:00Z"])

if __name__ == "__main__":
    unittest.main()
