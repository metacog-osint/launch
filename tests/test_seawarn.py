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

    def test_between_and_a_year_after_the_month(self):
        self.assertEqual(win("FROM 28 NOV UNTIL 29 NOV DAILY BETWEEN 0556 AND 0952 UTC", 19),
                         ["2019-11-28 0556/2019-11-28 0952", "2019-11-29 0556/2019-11-29 0952"])
        self.assertEqual(win("FROM 0400 TO 0800 UTC DAILY BETWEEN 13 DEC AND 14 DEC 2018", 18),
                         ["2018-12-13 0400/2018-12-13 0800", "2018-12-14 0400/2018-12-14 0800"])
        self.assertEqual(win("DURING OCTOBER 2019 BETWEEN DATES AND TIMES AS FOLLOWS: 142200 UNTIL 150330 UTC", 19),
                         ["2019-10-14 2200/2019-10-15 0330"])
        self.assertEqual(win("FROM 030205 UTC NOV 19 TO 040137 UTC NOV 19", 19), ["2019-11-03 0205/2019-11-04 0137"])
        self.assertEqual(win("...1600Z TO 1900Z DAILY 10 AND 11 JUL", 19),
                         ["2019-07-10 1600/2019-07-10 1900", "2019-07-11 1600/2019-07-11 1900"])

    def test_a_range_that_ends_on_a_month_with_no_day_is_not_read(self):
        self.assertEqual(win("31 МАЙ ПО ИЮНЬ 2016 2200 ДО 0500", 16), [])

    def test_the_reason_a_warning_gave_no_window(self):
        self.assertIn("sunset", S.why_unread("0530 ДО ЗАХОДА СОЛНЦА"))
        self.assertIn("only an end", S.why_unread("ПО 311700 АВГ ПЛАВАНИЕ ВРЕМЕННО ОПАСНО"))
        self.assertIn("malformed", S.why_unread("SPACE DEBRIS 311355Z TO 31652Z OCT"))
        self.assertIn("only a cancel time", S.why_unread("1. ROCKET LAUNCHING. 2. CANCEL THIS MSG 112000Z JUL 19."))

    def test_in_progress_until_runs_from_the_warnings_own_time(self):
        rec = {"windows": []}
        S._in_progress(rec, "HAZARDOUS OPERATIONS, SPACE DEBRIS IN PROGRESS UNTIL 280001Z FEB IN AREA", "2024-02-19T15:35:00Z", date(2024, 2, 19))
        self.assertEqual(rec["windows"], [["2024-02-19T15:35:00Z", "2024-02-28T00:01:00Z"]])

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

    def test_dtg_and_authority_forms(self):
        en = ("<blockquote>NAVAREA XII 247/2012(18,21). (080950Z SEP 2012)<br />EASTERN NORTH PACIFIC.<br />MISSILES.<br />"
              "1. HAZARDOUS OPERATIONS 100800Z TO 101200Z SEP<br />IN AREA BOUND BY:<br />A. 28-33N 080-30W<br />B. 29-00N 080-00W<br />"
              "C. 28-00N 079-30W<br />2. CANCEL THIS MSG 101300Z SEP 12.</blockquote>")
        (w,) = self.build(("1", 0, "09/12/2012 01:59 pm", "x", en))["warnings"]
        self.assertEqual(w["dtg"], "2012-09-08T09:50:00Z")
        self.assertNotIn("authority", w)
        before = ("101730 UTC DEC 20<br />NAVAREA XX 175/20<br />LAPTEV SEA.<br />CHARTS RUS 10102.<br />1. ROCKET LAUNCHING 0100 TO 0600 UTC "
                  "16 DEC<br />IN AREA BOUNDED BY:<br />83-00.0N 099-00.0E<br />83-00.0N 101-00.0E<br />82-00.0N 100-00.0E<br />"
                  "2. CANCEL THIS MESSAGE 160700 DEC 20<br />")
        (w,) = self.build(("1", 0, "12/12/2020 01:59 pm", "x", before))["warnings"]
        self.assertEqual((w["id"], w["dtg"]), ("NAVAREA XX 175/20", "2020-12-10T17:30:00Z"))
        ru = ("100700 UTC ДЕК 20<br />НАВАРЕА 200 175/20 КАРТА 10102<br />МОРЕ ЛАПТЕВЫХ.<br />1. ПУСКИ РАКЕТ 16 ДЕК С 0100 ДО 0600 UTC "
              "В РАЙОНЕ<br />83-00.0С 099-00.0В<br />83-00.0С 101-00.0В<br />82-00.0С 100-00.0В<br />2. ОТМ ЭТОТ НР 160700 ДЕК<br />")
        (w,) = self.build(("1", 0, "12/12/2020 01:59 pm", "x", ru))["warnings"]
        self.assertEqual((w["id"], w["dtg"]), ("NAVAREA XX 175/20", "2020-12-10T07:00:00Z"))
        auth = ("<blockquote>HYDROARC 314/21 (83)<br />ARCTIC.<br />1. ROCKET LAUNCHING 0100 TO 0600Z 16 DEC<br />IN AREA BOUNDED BY:<br />"
                "83-00N 099-00E<br />83-00N 101-00E<br />82-00N 100-00E<br />Authority: NAVAREA XX 175/20 081236Z DEC 20.</blockquote>")
        (w,) = self.build(("1", 0, "12/12/2021 01:59 pm", "x", auth))["warnings"]
        self.assertEqual((w["authority"], w["dtg"]), ("NAVAREA XX 175/20", "2020-12-08T12:36:00Z"))
        self.assertEqual(S.issuer("", "no dates here"), {})
        self.assertEqual(S.issuer("x\n3113 JAN 20", "NAVAREA IV 1/20"), {})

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


PLESETSK = (40.578, 62.926)
CHYOSHA = dict(at=(67.8, 47.15), windows=(("2015-11-18T07:00:00Z", "2015-11-18T13:00:00Z"),
                                          ("2015-11-19T07:00:00Z", "2015-11-19T13:00:00Z")), rid="NAVAREA XX 198/15")


class PlacesAndDays(unittest.TestCase):
    """A launch GCAT dates to the day, and missile firing over a launch site's own downrange areas (seawarn.PLACES)."""

    def join(self, w, *launches):
        by, rest, counts = S.targets({"warnings": [w]}, list(launches))
        return by, counts

    def day(self, pad=PLESETSK, d=18):
        return {**launch("2015-S79", pad=pad, at=datetime(2015, 11, d, tzinfo=timezone.utc)), "day": True}

    def test_a_day_only_launch_joins_a_warning_over_its_site_s_place(self):
        by, counts = self.join(warning(**CHYOSHA), self.day())
        j = by["2015-S79"][0]["join"]
        self.assertEqual((j.get("day_only"), "after_start_h" in j, counts["day_only"]), (True, False, 1))
        self.assertEqual(self.join(warning(**CHYOSHA), self.day(d=20))[0], {})       # not that day

    def test_a_day_only_launch_joins_nothing_elsewhere(self):
        self.assertEqual(self.join(warning(**{**CHYOSHA, "at": (70.0, 45.0)}), self.day())[0], {})
        self.assertEqual(self.join(warning(**CHYOSHA), self.day(pad=(45.7, 48.6)))[0], {})     # Kapustin Yar

    def test_missile_firing_over_a_place_of_the_launch_site(self):
        w = warning(hazard=S.FIRING, at=(68.5, 48.7), rid="NAVAREA XX 182/20",
                    windows=tuple((f"2020-12-{d}T05:00:00Z", f"2020-12-{d}T15:00:00Z") for d in (14, 15, 16)))
        by, counts = self.join(w, {**launch("2020-S47", at=datetime(2020, 12, 16, tzinfo=timezone.utc)), "day": True})
        self.assertEqual((by["2020-S47"][0]["join"]["place"], counts["by_place"]),
                         ("Chyosha Bay and Pomorsky Strait (Barents Sea)", 1))
        self.assertEqual(self.join(w, launch(pad=(45.7, 48.6), at=datetime(2020, 12, 16, 9, tzinfo=timezone.utc)))[0], {})
        long = {**w, "windows": [[f"2020-12-{d:02d}T06:00:00Z", f"2020-12-{d:02d}T13:00:00Z"] for d in range(9, 17)]}
        self.assertEqual(self.join(long, launch(at=datetime(2020, 12, 16, 9, tzinfo=timezone.utc)))[0], {})   # 56 h

    def test_the_place_needs_the_area_near_its_centre(self):
        self.assertEqual(S.place(warning(at=(79.1, 116.8)))["site"], "Plesetsk")
        self.assertIsNone(S.place(warning(at=(82.4, 100.7))))          # the Kara Sea box to its west


ISSUE_EN = """NOTICES TO MARINERS. PROMULGATED FROM 13.12.2020
NAVAREA XX
NAVAREA XX 184/20
BARENTS SEA POMORSKY STRAIT CHYOSHSKAYA GUBA
1. MISSILE FIRING 0500 TO 1500 UTC 19 AND DAILY 21 TO 23 DEC
NAVIGATION PROHIBITED IN TERRITORIAL WATERS DANGEROUS OUTSIDE IN AREA
68-30.0N 045-36.0E 68-30.0N 051-48.0E THEN COASTAL LINE TO 68-30.0N 045-36.0E
2. CANCEL THIS MSG 231600 UTC DEC 20
NAVAREA XX 186/20
1. CANCEL 175/20
2. CANCEL THIS MSG
NAVAREA XX 189/20
1. NAVAREA XX WARNINGS IN FORCE AT 200000 UTC DEC 20
2020: 135, 184, 185
2. CANCEL 181/20 AND THIS PARA
NAVAREA WARNINGS IN FORCE 0000 UTC 27.12.2020
NAVAREA XX
2020 - 135, 187
"""
ISSUE_RU = """ИЗВЕЩЕНИЯ МОРЕПЛАВАТЕЛЯМ PROMULGATED FROM 15.11.2015
НАВАРЕА 130 135/15
1. ДЕЙСТВУЮЩИЕ НАВАРЕА 13 НА 220000 НОЯБ 2015
2015: 132 76, 130 133
2. ОТМ 130 131/15 И ЭТОТ ПУНКТ
НАВАРЕА 200 199/15
1. ОТМ 200 197/15
2. ОТМ ЭТОТ НР
Перечни номеров действующих НАВАРЕА и НАВИП на 0000 22.11.2015
РАЙОН 20
НАВАРЕА
2015  . - 200 133, 201 198,
200 199
НАВИП
2015  . - 203 15
"""


class Numbers(unittest.TestCase):
    def test_every_number_an_english_issue_mentions(self):
        got = {(r["id"], r["how"], r.get("by")) for r in S.issue_numbers("engv_2102", ISSUE_EN)}
        self.assertIn(("NAVAREA XX 175/20", "cancelled", "NAVAREA XX 186/20"), got)
        self.assertIn(("NAVAREA XX 181/20", "cancelled", "NAVAREA XX 189/20"), got)
        self.assertIn(("NAVAREA XX 185/20", "in force", "NAVAREA XX 189/20"), got)
        self.assertIn(("NAVAREA XX 187/20", "in force", None), got)             # the list under the area's heading
        self.assertIn(("NAVAREA XX 184/20", "printed", None), got)

    def test_every_number_a_russian_issue_mentions(self):
        got = {(r["id"], r["how"]) for r in S.issue_numbers("bull_1549", ISSUE_RU)}
        for x in [("NAVAREA XIII 76/15", "in force"), ("NAVAREA XIII 131/15", "cancelled"), ("NAVAREA XX 197/15", "cancelled"),
                  ("NAVAREA XX 198/15", "in force"), ("NAVAREA XX 199/15", "in force"), ("NAVAREA XX 199/15", "printed")]:
            self.assertIn(x, got)
        self.assertNotIn(("NAVAREA XX 15/15", "in force"), got)                 # a NAVIP number

    def test_the_ledger_names_numbers_with_no_text(self):
        doc = S.number_ledger([("engv_2102", ISSUE_EN, "https://web.archive.org/x")], {"NAVAREA XX 181/20"})
        g = next(x for x in doc["years"] if x["area"] == "XX" and x["year"] == 2020)
        self.assertEqual([x["id"] for x in g["no_text"]], ["NAVAREA XX 135/20", "NAVAREA XX 175/20", "NAVAREA XX 185/20",
                                                         "NAVAREA XX 187/20"])
        self.assertEqual((g["text_elsewhere"], g["highest"], g["printed"]), (["NAVAREA XX 181/20"], 189, 3))
        self.assertEqual(g["no_text"][1]["mentioned"][0], {"how": "cancelled", "by": "NAVAREA XX 186/20", "issue": "engv_2102",
                                                           "archived": "https://web.archive.org/x"})
        self.assertEqual(doc["editions_held"], {"2021": [2]})


MSG_178 = """NAVAREA XX 178/20 (Barents Sea) now out:

120530 UTC DEC 20
NAVAREA XX 178/20
BARENTS SEA
POMORSKY STRAIT
CHYOSHSKAYA GUBA
CHART RUS 10100
1. MISSILE FIRING 0500 TO 1500 UTC 16 DEC
NAVIGATION PROHIBITED IN TERRITORIAL WATERS DANGEROUS
OUTSIDE IN AREA BOUNDED BY 68-30.0N 045-36.0E
68-30.0N 051-48.0E THEN COASTAL LINE TO
68-30.0N 045-36.0E
2. CANCEL THIS MSG 161600 UTC DEC 20.=

Looks like the companion to the Laptev area.
"""
TRANSCRIBED = {"id": "NAVAREA XX 175/20", "text": "101730 UTC DEC 20\nNAVAREA XX 175/20\nLAPTEV SEA.\n"
               "1. ROCKET LAUNCHING 0100 TO 0600 UTC 16 (RESERVE 20) DEC\nIN AREA TEMPORARILY DANGEROUS TO NAVIGATION "
               "BOUNDED BY:\n83-00.0N 099-00.0E, 83-00.0N 137-00.0E, 77-10.0N 137-00.0E,\n2. CANCEL THIS MSG 200700 UTC DEC 20.=",
               "source": {"publisher": "SeeSat-L mailing list", "url": "http://www.satobs.org/seesat/Dec-2020/0040.html",
                          "archived": "https://web.archive.org/web/20260119112604/http://www.satobs.org/seesat/Dec-2020/0040.html",
                          "posted_utc": "2020-12-10T19:00:00Z", "image": "https://postimg.cc/0MFmpy8C"},
               "reviewed": "2026-12-22"}


class SeeSatList(unittest.TestCase):
    def msg(self, text, url="http://www.satobs.org/seesat/Dec-2020/0049.html", images=()):
        return {"url": url, "archived": None, "read_live_utc": "2026-12-22T19:00:00Z", "posted_utc": "2020-12-12T08:00:00Z",
                "subject": "Barents warning", "text": text, "image_links": list(images)}

    def test_a_pasted_warning_is_read(self):
        ws, stubs = S.list_warnings([self.msg(MSG_178)], [])
        w = ws[0]
        self.assertEqual((w["id"], w["hazard"], w["windows"], stubs),
                         ("NAVAREA XX 178/20", S.FIRING, [["2020-12-16T05:00:00Z", "2020-12-16T15:00:00Z"]], []))
        self.assertNotIn("companion", w["text"])
        self.assertEqual(w["quoted"]["read_live_utc"], "2026-12-22T19:00:00Z")

    def test_a_warning_shown_only_as_an_image(self):
        img = self.msg("Laptev warning looks familiar: https://postimg.cc/0MFmpy8C",
                       url=TRANSCRIBED["source"]["url"], images=["https://postimg.cc/0MFmpy8C"])
        ws, stubs = S.list_warnings([img], [])
        self.assertEqual((ws, [x["url"] for x in stubs]), ([], [TRANSCRIBED["source"]["url"]]))
        self.assertNotIn("text", stubs[0])
        ws, stubs = S.list_warnings([img], [TRANSCRIBED])
        self.assertEqual(([w["id"] for w in ws], stubs), (["NAVAREA XX 175/20"], []))
        self.assertEqual((ws[0]["windows"][0], ws[0]["quoted"]["transcribed"]["reviewed"]),
                         (["2020-12-16T01:00:00Z", "2020-12-16T06:00:00Z"], "2026-12-22"))

    def test_built_with_the_rest(self):
        doc = S.build([], [], at="2026-12-22T00:00:00Z", lists=[self.msg(MSG_178)], transcribed=[TRANSCRIBED])
        self.assertEqual(([w["id"] for w in doc["warnings"]], doc["counts"]["list_warnings"], doc["counts"]["transcribed"]),
                         (["NAVAREA XX 175/20", "NAVAREA XX 178/20"], 1, 1))


class CordonNgaHistory(unittest.TestCase):
    """Cordon's append-only NGA history (data/navarea_history.jsonl): a warning NGA dropped from its lists is still read."""
    TEXT = ("NORTH PACIFIC.\nCALIFORNIA.\n1. HAZARDOUS OPERATIONS, ROCKET LAUNCHING\n   A. 130423Z TO 130846Z NOV, ALTERNATE\n"
            "      140409Z TO 140832Z NOV\n      IN AREA BOUND BY:\n      32-05.00N 119-08.00W, 32-30.00N 119-18.00W,\n"
            "      33-15.00N 119-38.00W, 34-12.00N 120-06.00W.\n2. CANCEL THIS MSG 140932Z NOV 26.")
    ROWS = [
        {"archived_at": "2026-11-13T05:20:11Z", "key": "12-785-2026", "event": "seen",
         "warning": {"number": "NAVAREA XII 785/2026", "issued": "062355Z NOV 2026", "text": TEXT, "cancel_at": "2026-11-14T09:32:00Z"}},
        {"archived_at": "2026-11-14T17:41:56Z", "key": "12-785-2026", "event": "gone"},
        {"archived_at": "2026-11-13T05:20:11Z", "key": "12-9-2026", "event": "seen",
         "warning": {"number": "NAVAREA XII 9/2026", "issued": "062355Z NOV 2026", "text": "NORTH PACIFIC.\n1. NAVTEX STATION UNRELIABLE."}},
    ]

    def test_a_dropped_launch_warning_is_read(self):
        ws = S.nga_warnings(self.ROWS)
        self.assertEqual([w["id"] for w in ws], ["NAVAREA XII 785/26"])    # the navtex warning names no launch
        w = ws[0]
        self.assertEqual((w["hazard"], w["issuing_state"], w["dtg"]), (S.LAUNCH, None, "2026-11-06T23:55:00Z"))
        self.assertEqual(w["windows"][0], ["2026-11-13T04:23:00Z", "2026-11-13T08:46:00Z"])
        self.assertEqual((w["nga"]["first_seen"], w["nga"]["gone"]), ("2026-11-13T05:20:11Z", "2026-11-14T17:41:56Z"))

    def test_a_warning_listed_again_is_not_gone(self):
        again = self.ROWS[:1] + [self.ROWS[1], {**self.ROWS[0], "archived_at": "2026-11-15T05:00:00Z"}]
        self.assertNotIn("gone", S.nga_warnings(again)[0]["nga"])

    def test_built_beside_a_forum_copy_keeps_one_record(self):
        doc = S.build([], [], at="2026-12-26T00:00:00Z", nga=self.ROWS)
        self.assertEqual((doc["counts"]["nga_warnings"], [w["id"] for w in doc["warnings"]]), (1, ["NAVAREA XII 785/26"]))
        self.assertEqual(S.for_page(doc["warnings"][0])["nga"]["key"], "12-785-2026")

    def test_added_to_a_store_once(self):
        store = S.build([], [], at="2026-12-22T00:00:00Z", lists=[], transcribed=[TRANSCRIBED])
        a = S.add_nga(store, self.ROWS, at="2026-12-26T00:00:00Z")
        b = S.add_nga(a, self.ROWS, at="2026-12-26T00:00:00Z")
        self.assertEqual((len(a["warnings"]), a["counts"]["nga_warnings"]), (2, 1))
        self.assertEqual(a["warnings"], b["warnings"])


class NgaAreaWithoutBoundWords(unittest.TestCase):
    def test_hydropac_2002_25(self):
        body = ("\nINDIAN OCEAN.\nDNC 03.\n1. HAZARDOUS OPERATIONS, SPACE DEBRIS\n0253Z TO 0420Z DAILY 13 THRU 23 AUG\n"
                "36-26.00S 084-18.00E, 36-26.00S 088-17.00E,\n15-20.00S 093-24.00E, 15-20.00S 089-47.00E.\n"
                "2. CANCEL THIS MSG 230520Z AUG 25.")
        r = S.read(body, 25)
        self.assertEqual((r["hazard"], len(r["windows"]), r["areas"][0]["ring"][0]), (S.PARTS, 11, [84.3, -36.43333]))


if __name__ == "__main__":
    unittest.main()
