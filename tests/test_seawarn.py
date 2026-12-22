"""launch/seawarn.py: sea and coastal warnings, their windows and areas, and their launches. Offline; the forum pages
are made up, the warnings' forms are the published ones."""
from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import seawarn as S  # noqa: E402
from tests.test_forums import SRC, smf_page  # noqa: E402
from tests.test_nsfnotams import held  # noqa: E402


def win(text, yy, near=None):
    return [f"{a:%Y-%m-%d %H%M}/{b:%Y-%m-%d %H%M}" for a, b in S.windows(text, yy, near)]


BULLETIN = """РЕГИОН МУРМАНСК
ПРИП МУРМАНСК 135/15 КАРТА 10103
СЕВЕРО-ЗАПАДНЕЕ ОСТРОВОВ НОВАЯ ЗЕМЛЯ
1. ПУСКИ РАКЕТНЫЕ 15 ПО 16 МАЙ 1345 ДО 1445 РАЙОНЕ
ЗАПРЕТНОМ ДЛЯ ПЛАВАНИЯ 76-10-00С 059-30-00В 76-01-00С 060-04-00В
ДАЛЕЕ ПО БЕРЕГОВОЙ ЛИНИИ ДО 75-22-23С 057-02-45В 75-25-00С 056-30-00В
2. ОТМ ЭТОТ НР 161545 МАЙ

23
РЕГИОН АРХАНГЕЛЬСК
НАВАРЕА 200 14/15 КАРТА 10100
БАРЕНЦЕВО МОРЕ
1. СТРЕЛЬБЫ РАКЕТНЫЕ И АРТИЛЛЕРИЙСКИЕ 24 ИЮНЬ 1735 ДО 2100 И 25 ПО 27 ИЮНЬ 0300 ДО1300
РАЙОНЕ 71-15.0С 037-00.0В 70-50.0С 038-30.0В 69-35.0С 038-30.0В
2. ОТМ ЭТОТ НР 271400 ИЮНЬ
НАВАРЕА 034 710/15
1. ОТМ 034 604/15
2. ОТМ ЭТОТ НР
"""
ENGLISH_2015 = """NAVAREA WARNINGS PROMULGATED FROM 13.09.2015 TO 19.09.2015
NAVAREA XX
NAVAREA 143
BARENTS SEA
CHART RUS 10100
1. MISSILE FIRING 0300 TO 1900 UTC DAILY 16 TO 19 SEP
IN AREA BOUNDED BY 70-45.0N 033-00.0E 71-00.0N 036-00.0E
72-00.0N 043-30.0E
2. CANCEL THIS MSG 192000 UTC SEP 15
NAVAREA 144
1. CANCEL 139/15
2. CANCEL THIS MSG
NAVAREA 145
BARENTS SEA
1. GUNNERY EXERCISES 0500 TO 1700 UTC DAILY 21 TO 24 SEP
"""
HYDRO = ("<blockquote>HYDROARC 314/2021 (38)<br />ARCTIC.<br />LAPTEV SEA.<br />1. HAZARDOUS OPERATIONS, ROCKET LAUNCHING<br />"
         "150200Z TO 150500Z NOV, ALTERNATE<br />170200Z TO 170500Z NOV IN AREA BOUND BY<br />"
         "83-00N 099-00E, 83-00N 110-00E,<br />78-00N 110-00E, 78-00N 099-00E.<br />2. CANCEL THIS MSG 170600Z NOV 21.<br /></blockquote>"
         "A member's remark about 1. ROCKET LAUNCHING 1800.")


class Windows(unittest.TestCase):
    def test_days_with_a_time_either_way_round(self):
        two = ["2015-05-15 1345/2015-05-15 1445", "2015-05-16 1345/2015-05-16 1445"]
        self.assertEqual(win("15 ПО 16 МАЙ 1345 ДО 1445", 15), two)
        self.assertEqual(win("1345 TO 1445 UTC DAILY 15 TO 16 MAY", 15), two)

    def test_groups_of_days_with_their_own_times(self):
        self.assertEqual(win("12 СЕНТ 0700 ДО 1400 13 И 14 СЕНТ 0800 ДО 1330", 16),
                         ["2016-09-12 0700/2016-09-12 1400", "2016-09-13 0800/2016-09-13 1330", "2016-09-14 0800/2016-09-14 1330"])
        self.assertEqual(win("13 APR 2100 TO 2400 UTC AND 14 TO 15 APR 0000 TO 1600 UTC AND 2100 TO 2400 UTC", 26),
                         ["2026-04-13 2100/2026-04-14 0000", "2026-04-14 0000/2026-04-14 1600", "2026-04-14 2100/2026-04-15 0000",
                          "2026-04-15 0000/2026-04-15 1600", "2026-04-15 2100/2026-04-16 0000"])

    def test_days_over_a_month_end_share_the_time(self):
        self.assertEqual(win("28 ОКТ И 02 ПО 03 НОЯБ 0800 ДО 1500", 15),
                         ["2015-10-28 0800/2015-10-28 1500", "2015-11-02 0800/2015-11-02 1500", "2015-11-03 0800/2015-11-03 1500"])
        self.assertEqual(len(win("31 OCT TO 05 NOV 0700 TO 0900", 24)), 6)

    def test_day_and_time_in_one_number(self):
        self.assertEqual(win("292100 MAR TO 042100 APR", 20), ["2020-03-29 2100/2020-04-04 2100"])
        self.assertEqual(win("130300 TO 172100 UTC MAR", 17), ["2017-03-13 0300/2017-03-17 2100"])
        self.assertEqual(win("2300 07 DEC TO 0600 08 DEC", 9), ["2009-12-07 2300/2009-12-08 0600"])

    def test_a_length_in_hours(self):
        self.assertEqual(win("FOR 12 HOURS FROM 2000 UTC 20 TO 21 SEP", 15), ["2015-09-20 2000/2015-09-21 0800", "2015-09-21 2000/2015-09-22 0800"])
        self.assertEqual(win("26 ИЮЛЬ 2359 ТЕЧЕНИЕ 4 ЧАС 31 МИН", 17), ["2017-07-26 2359/2017-07-27 0430"])

    def test_sundays_left_out(self):
        self.assertEqual(win("01 ПО 03 АПР КРОМЕ ВОСКРЕСЕНИЙ 0500 ДО 1700", 17), ["2017-04-01 0500/2017-04-01 1700", "2017-04-03 0500/2017-04-03 1700"])

    def test_the_turn_of_the_year(self):
        self.assertEqual(win("09 ЯНВ 0500 ДО 1700", 15, date(2015, 12, 28)), ["2016-01-09 0500/2016-01-09 1700"])
        self.assertEqual(win("1855 TO 2012 DAILY 30 DEC THRU 01 JAN 19", 18, date(2018, 12, 20))[-1], "2019-01-01 1855/2019-01-01 2012")

    def test_words_that_do_not_read_give_nothing(self):
        for t in ("ПО 311700 АВГ", "11 ПО 13 НОЯБ 0500 ДО ЗАХОДА СОЛНЦА", "EVERY WEEK", "2575 TO 2600 UTC 10 MAR"):
            self.assertEqual(win(t, 16), [], t)


class Reading(unittest.TestCase):
    def test_the_cancel_time_checks_the_windows(self):
        t = "\n1. MISSILE FIRING 08 FEB 1400 TO 1600 IN AREA 42-10N 006-40E 42-10N 007-47E 42-00N 007-41E\n2. CANCEL THIS MSG 081700 {} 21"
        self.assertEqual(S.read(t.format("FEB"), 21)["window_basis"], "text")
        bad = S.read(t.format("APR"), 21)
        self.assertEqual(bad["windows"], [])
        self.assertIn("cancel time", bad["window_basis"])

    def test_a_daily_window_over_midnight_ends_on_the_last_day_named(self):
        r = S.read("\n1. ПУСКИ РАКЕТ ЕЖЕДНЕВНО 2029 ДО 0114 04 ПО 06 МАЙ РАЙОНЕ 03-10С 017-04З 01-28С 002-13З 00-19Ю 002-25З\n2. ОТМ ЭТОТ НР 060214 МАЙ", 17)
        self.assertEqual(S._iso(r["windows"][-1][1]), "2017-05-06T01:14:00Z")
        self.assertEqual(len(r["windows"]), 2)
        self.assertEqual(r["areas"][0]["ring"][2], [-2.41667, -0.31667])     # З is west, Ю is south

    def test_each_area_can_have_its_own_time(self):
        r = S.read("\n1. ПУСКИ РАКЕТ 12 АВГ РАЙОНЫ ПАДЕНИЯ\nA. 0447 ДО 1325 29-37С 135-42В 30-02С 135-44В 30-11С 135-57В\n"
                   "B. 0455 ДО 1346 24-24С 160-41В 26-04С 161-20В 22-02С 171-54В\n2. ОТМ ЭТОТ НР 121446 АВГ", 17)
        self.assertEqual([S._iso(a["windows"][0][0])[11:16] for a in r["areas"]], ["04:47", "04:55"])
        self.assertEqual(len(r["windows"]), 2)

    def test_a_circle(self):
        r = S.read("\n1. HAZARDOUS OPERATIONS, ROCKET LAUNCHING 0020Z TO 0120Z DAILY 25 AND 26 DEC WITHIN 27 MILES OF 78-16N 163-55E.\n2. CANCEL THIS MSG 260220Z DEC 13.", 13)
        self.assertEqual(r["areas"][0]["circle_nm"], 27)
        self.assertEqual(len(r["windows"]), 2)

    def test_a_box_given_as_two_spans(self):
        r = S.read("\n1. HAZARDOUS OPERATIONS, ROCKET LAUNCHING 0100Z TO 0300Z DAILY 12 TO 14 MAR IN AREA BETWEEN\n"
                   "30-30S 50-00S AND 130-00W 160-00W.\n2. CANCEL THIS MSG 140400Z MAR 17.", 17)
        self.assertEqual(r["areas"][0]["ring"], [[-130.0, -30.5], [-160.0, -30.5], [-160.0, -50.0], [-130.0, -50.0]])
        self.assertEqual(len(r["windows"]), 3)
        self.assertIsNone(S.spans("30-30S 30-30S AND 130-00W 160-00W"))

    def test_what_a_warning_names(self):
        for t, want in (("ПУСКИ РАКЕТНЫЕ", S.LAUNCH), ("СТРЕЛЬБЫ РАКЕТНЫЕ", S.FIRING), ("СТРЕЛЬБЫ РАКЕТНЫЕ И АРТИЛЛЕРИЙСКИЕ", S.MIXED),
                        ("MISSILE AND GUNNERY EXERCISES", S.MIXED), ("ПУСКИ РАКЕТ РАЙОНЫ ПАДЕНИЯ", S.LAUNCH), ("HAZARDOUS OPERATIONS, SPACE DEBRIS", S.PARTS),
                        ("ПАДЕНИЕ ЭЛЕМЕНТОВ РАКЕТЫ", S.PARTS), ("GUNNERY EXERCISES", None), ("СНС НАВСТАР СПУТНИК 10", None), ("HAZARDOUS OPERATIONS", None)):
            self.assertEqual(S.hazard(t), want, t)
        self.assertEqual(S.hazard("HAZARDOUS OPERATIONS", launch_thread=True), S.LAUNCH)


class Issues(unittest.TestCase):
    def test_the_russian_issue(self):
        a, b = S.issue_warnings("bull_1523", BULLETIN)
        self.assertEqual((a["id"], a["issuing_state"], a["region"], a["hazard"]),
                         ("COASTAL WARNING MURMANSK 135/15", "RU", "Barents Sea, off Novaya Zemlya", S.LAUNCH))
        self.assertTrue(a["areas"][0]["coast"])
        self.assertEqual(len(a["areas"][0]["ring"]), 4)
        self.assertNotIn("РЕГИОН", a["text"])
        self.assertEqual((b["id"], len(b["windows"])), ("NAVAREA XX 14/15", 4))

    def test_the_2015_english_numbers(self):
        (w,) = S.issue_warnings("engv_1540", ENGLISH_2015)
        self.assertEqual((w["id"], w["issue"]["date"], len(w["windows"])), ("NAVAREA XX 143/15", "2015-09-13", 4))

    def test_both_languages_are_one_warning(self):
        ru = "НАВАРЕА 200 143/15 КАРТА 10100\nБАРЕНЦЕВО МОРЕ\n1. СТРЕЛЬБЫ РАКЕТНЫЕ 16 ПО 19 СЕНТ 0300 ДО 1900 РАЙОНЕ 70-45.0С 033-00.0В 71-00.0С 036-00.0В 72-00.0С 043-30.0В\n2. ОТМ ЭТОТ НР 192000 СЕНТ\n"
        d = S.build([("bull_1538", ru, "u1"), ("engv_1540", ENGLISH_2015, "u2")], [])
        (w,) = d["warnings"]
        self.assertEqual(w["copies"], 2)
        self.assertIn("MISSILE FIRING", w["text"])


class Forum(unittest.TestCase):
    def build(self, *posts):
        with tempfile.TemporaryDirectory() as tmp:
            page = smf_page("222", "18", "Nudol", list(posts))
            return S.build([], [(SRC, [held(tmp, [("20211120000000", "org,example,forum)/index.php?topic=222.0", page)])])])

    def test_a_quoted_warning(self):
        (w,) = self.build(("1", 0, "11/15/2021 01:59 pm", "Nudol", HYDRO))["warnings"]
        self.assertEqual((w["id"], w["hazard"], len(w["windows"])), ("HYDROARC 314/21", S.LAUNCH, 2))
        self.assertNotIn("remark", w["text"])
        self.assertEqual((w["quoted"]["forum"], w["quoted"]["post"]), ("Example forum", "1"))

    def test_a_navtex_warning_takes_its_year_from_the_post(self):
        body = ("ZCZC KA15<br />100700 UTC MAR 25<br />COASTAL WARNING MURMANSK 75<br />BARENTS SEA<br />1. ROCKET LAUNCHING 15 TO 16 MAR<br />"
                "1030 TO 1130 IN AREAS DANGEROUS<br />TO NAVIGATION BOUNDED BY<br />A. 70-47-00N 046-22-00E<br />70-37-00N 047-36-00E<br />"
                "69-46-00N 046-36-00E<br />B. 74-04-00N 051-13-30E<br />73-51-40N 052-40-00E<br />72-44-00N 050-36-00E<br />"
                "2. CANCEL THIS MESSAGE 161230 MAR 25<br />NNNN<br />")
        (w,) = self.build(("1", 0, "03/12/2025 01:59 pm", "Angara", body))["warnings"]
        self.assertEqual((w["id"], w["issuing_state"], [a["label"] for a in w["areas"]]), ("COASTAL WARNING MURMANSK 75/25", "RU", ["A", "B"]))
        self.assertEqual(w["windows"][0], ["2025-03-15T10:30:00Z", "2025-03-15T11:30:00Z"])

    def test_a_warning_quoted_a_year_on_keeps_its_own_year(self):
        body = ("<blockquote>HYDROPAC 1816/2016 (83)<br />SOUTH PACIFIC.<br />SPACE DEBRIS.<br />DNC 06.<br />1. HAZARDOUS OPERATIONS "
                "221315Z TO 221515Z JUN<br />IN AREA BETWEEN 30-30S 50-00S AND 130-00W 160-00W.<br />2. CANCEL THIS MSG 221615Z JUN 16."
                "<br />170937Z JUN 2016</blockquote>")
        (w,) = self.build(("1", 0, "06/01/2017 01:59 pm", "Cygnus", body))["warnings"]
        self.assertEqual(w["windows"], [["2016-06-22T13:15:00Z", "2016-06-22T15:15:00Z"]])
        self.assertEqual(S.sent("X 170937Z JUN 2016"), S.date(2016, 6, 17))
        self.assertIsNone(S.sent("CANCEL THIS MSG 221615Z JUN 16."))

    def test_a_number_only_mentioned_is_not_a_warning(self):
        self.assertEqual(self.build(("1", 0, "11/15/2021 01:59 pm", "x", "1. ROCKET LAUNCHING. Authority: NAVAREA XI 473/20 081236Z DEC 20."))["warnings"], [])


def warning(hazard=S.LAUNCH, state="RU", at=(70.0, 45.0), windows=(("2017-01-16T07:00:00Z", "2017-01-16T09:00:00Z"),), rid="NAVAREA XX 3/17"):
    la, lo = at
    return {"id": rid, "series": rid.rsplit(" ", 1)[0], "issuing_state": state, "hazard": hazard, "region": None, "windows": [list(x) for x in windows],
            "areas": [{"ring": [[lo - 1, la - 1], [lo + 1, la - 1], [lo + 1, la + 1], [lo - 1, la + 1]]}], "text": rid}


def launch(tag="2017-S01", country="RU", orbital=False, pad=(40.5, 62.9), at=datetime(2017, 1, 16, 7, 52, tzinfo=timezone.utc)):
    return {"tag": tag, "time": at, "orbital": orbital, "country": country, "pad": list(pad)}


class Joins(unittest.TestCase):
    def join(self, w, *launches, skip=frozenset()):
        by, rest, counts = S.targets({"warnings": [w]}, list(launches), skip)
        return next(iter(by), None)

    def test_a_missile_launch_of_the_same_state(self):
        by, rest, counts = S.targets({"warnings": [warning()]}, [launch()])
        j = by["2017-S01"][0]["join"]
        self.assertEqual((j["by"], j["after_start_h"], j["candidates"], rest, counts["joined"]), ("window", 0.87, 1, [], 1))
        self.assertIsNone(self.join(warning(), launch(country="US")))
        self.assertIsNone(self.join(warning(state=None), launch()))      # state not known, and over PAD_NM away

    def test_long_windows_do_not_reach_far(self):
        far = warning(at=(78.0, 110.0))
        self.assertEqual(self.join(far, launch()), "2017-S01")           # 2 h in all
        day = warning(at=(78.0, 110.0), windows=(("2017-01-16T00:00:00Z", "2017-01-16T20:00:00Z"),))
        self.assertIsNone(self.join(day, launch()))
        week = warning(windows=tuple((f"2017-01-{d}T03:00:00Z", f"2017-01-{d}T19:00:00Z") for d in range(14, 19)))
        self.assertIsNone(self.join(week, launch()))
        self.assertIsNone(self.join(week, launch(orbital=True)))

    def test_missile_firing_needs_the_launch_area_near(self):
        self.assertIsNone(self.join(warning(hazard=S.FIRING), launch()))
        self.assertEqual(self.join(warning(hazard=S.FIRING), launch(pad=(43.0, 69.0))), "2017-S01")
        self.assertIsNone(self.join(warning(hazard=S.FIRING), launch(pad=(43.0, 69.0), orbital=True)))
        self.assertIsNone(self.join(warning(hazard=S.MIXED), launch(pad=(45.0, 70.0))))

    def test_the_nearest_of_two_and_what_another_source_holds(self):
        self.assertEqual(self.join(warning(), launch(), launch("2017-001", orbital=True, pad=(46.0, 69.5))), "2017-001")
        self.assertIsNone(self.join(warning(), launch(), skip={"NAVAREA XX 3/17"}))

    def test_outside_russia_only_the_first_window_joins(self):
        us = dict(state="US", at=(29.0, -80.0), rid="NAVAREA IV 1/17")
        days = tuple((f"2017-01-{d}T07:00:00Z", f"2017-01-{d}T09:00:00Z") for d in (16, 17))
        cape = dict(country="US", orbital=True, pad=(-80.5, 28.5))
        self.assertEqual(self.join(warning(windows=days, **us), launch(**cape)), "2017-S01")
        early = launch(**cape, at=datetime(2017, 1, 16, 6, 30, tzinfo=timezone.utc))
        self.assertIsNone(self.join(warning(windows=days, **us), early))
        backup = launch(**cape, at=datetime(2017, 1, 17, 8, 0, tzinfo=timezone.utc))
        by, rest, counts = S.targets({"warnings": [warning(windows=days, **us)]}, [backup])
        self.assertEqual((by, rest, counts["later"]), ({}, [], 1))
        self.assertEqual(self.join(warning(windows=days), launch(at=datetime(2017, 1, 17, 8, 0, tzinfo=timezone.utc))), "2017-S01")

    def test_a_warning_with_no_area_gets_no_record(self):
        self.assertEqual(S.sets([{**warning(), "areas": []}]), [])

    def test_the_rest_stand_as_notices_once(self):
        a, b = warning(), warning(rid="COASTAL WARNING MURMANSK 25/17")
        other = warning(rid="NAVAREA XIII 9/17", at=(50.0, 160.0))
        mixed, greek = warning(hazard=S.MIXED, rid="NAVAREA XX 4/17"), warning(hazard=S.FIRING, state=None, rid="NAVIP 032 5/17")
        self.assertEqual([[w["id"] for w in g] for g in S.sets([a, b, other, mixed, greek])], [[a["id"], b["id"]], [other["id"]]])

    def test_the_page_record(self):
        p = S.for_page({**warning(), "quoted": {"forum": "X", "post": "5", "url": "https://x.example/5", "thread": "1"}})
        self.assertEqual((p["start"], p["n_windows"], p["quoted"]), ("2017-01-16T07:00:00Z", 1, {"forum": "X", "url": "https://x.example/5"}))
        self.assertNotIn("windows", p)


if __name__ == "__main__":
    unittest.main()
