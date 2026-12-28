"""The Novosti Kosmonavtiki forum reader (launch/forum_nk.py), offline, on a made-up SMF 2.1 thread page."""
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import forum_nk as F, reports  # noqa: E402

CAP = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)
SECRET = "Секретный текст участника"


def post(msg, when, subject, body, edited=""):
    mod = (f'<span class="smalltext modified floatright" id="modified_{msg}"><span class="lastedit">Последнее '
           f'редактирование</span>: {edited} от Участник\n</span>' if edited else
           f'<span class="smalltext modified floatright" id="modified_{msg}"></span>')
    return f'''<div class="windowbg" id="msg{msg}"><div class="post_wrapper"><div class="poster"><h4>
<a href="https://forum.novosti-kosmonavtiki.ru/index.php?action=profile;u=1" title="Просмотр профиля Участник">Участник</a>
</h4></div><div class="postarea"><div class="keyinfo"><div id="subject_{msg}" class="subject_title">
<a href="https://forum.novosti-kosmonavtiki.ru/index.php?msg={msg}" rel="nofollow">{subject}</a></div>
<div class="postinfo"><a href="https://forum.novosti-kosmonavtiki.ru/index.php?msg={msg}" title="{subject}" class="smalltext">{when}</a>
<span class="spacer"></span>{mod}
</div></div><div class="post"><div class="inner" data-msgid="{msg}" id="msg_{msg}">{body}</div>
</div><!-- .post --><div class="under_message"></div></div></div></div>'''


T1 = "Рассвет-3 – Союз-2.1б – Плесецк 43/4 – 02.12.2026"
T2 = "Рассвет-3 – Союз-2.1б – Плесецк 43/4 – 03.12.2026"
T3 = "Рассвет-3 – Союз-2.1б – Плесецк 43/4 – 03.12.2026 09:05 ДМВ"
QUOTE = ('<blockquote class="bbc_standard_quote"><cite><a href="https://forum.novosti-kosmonavtiki.ru/index.php?'
         'topic=26100.msg5#msg5">Цитата</a></cite>Q1111/26</blockquote>')
PAGE = ('<div id="display_head"><h2 class="display_title"><span id="top_subject">' + T3 + '</span></h2></div>'
        '<a class="nav_page" href="https://forum.novosti-kosmonavtiki.ru/index.php?topic=26100.20">2</a>'
        '<a class="nav_page" href="https://forum.novosti-kosmonavtiki.ru/index.php?topic=26100.40">3</a>'
        '<div id="forumposts">'
        + post(10, "20.11.2026 10:00:00", T3, SECRET, edited="02.12.2026 20:00:00")
        + post(11, "21.11.2026 11:00:00", T1, "Плановая дата " + SECRET)
        + post(12, "29.11.2026 12:00:00", T2, "Пуск перенесли на 3 декабря из-за погоды. " + SECRET)
        + post(13, "29.11.2026 13:00:00", T1, "Ошибка " + SECRET)
        + post(14, "29.11.2026 14:00:00", T2, "Пуск не перенесли " + SECRET)
        + post(15, "Сегодня в 10:30:00", T2,
               "Q2994/26 ULLL и НАВАРЕА XX 179/26, ПРИП АРХАНГЕЛЬСК 64/26 " + QUOTE +
               ' <a href="https://www.roscosmos.ru/1/">x</a> <a href="https://x.com/someone/status/1">y</a>')
        + '<div class="pagesection"></div></div>')

LAUNCHES = [
    {"tag": "2026-300", "time": "2026-12-03T06:05:10Z", "date": "2026-12-03", "site_code": "GIK-1", "kind": "orbital",
     "country": "RU"},
    {"tag": "2026-301", "time": "2026-12-03T06:30:00Z", "date": "2026-12-03", "site_code": "JQ", "kind": "orbital",
     "country": "CN"},
    {"tag": "2026-M01", "time": "2026-12-01T00:00:00Z", "date": "2026-12-01", "site_code": "GTsP-4",
     "kind": "missile", "country": "RU"},
]


class TestForumNk(unittest.TestCase):
    def test_board_time_is_moscow(self):
        self.assertEqual(F.iso(F.board_time("19.06.2025 17:34:21")), "2025-06-19T14:34:21Z")
        self.assertEqual(F.iso(F.board_time("Сегодня в 10:30:00", CAP)), "2026-12-05T07:30:00Z")
        self.assertEqual(F.iso(F.board_time("Вчера в 01:00:00", CAP)), "2026-12-03T22:00:00Z")
        self.assertIsNone(F.board_time("Сегодня в 10:30:00"))

    def test_read_title(self):
        t = F.read_title("Прогресс МС-32 (№462) – Союз-2.1а – Байконур 31/6 – 11.09.2025 18:54 ДМВ")
        self.assertEqual((t["vehicle"], t["site"], t["net_utc"], t["net_precision"]),
                         ("Союз-2.1а", "Байконур 31/6", "2025-09-11T15:54:00Z", "minute"))
        t = F.read_title("Яогань-50 04 – CZ-6A Y31 – Тайюань 9A – 27.11.2026 13:05 UTC")
        self.assertEqual(t["net_utc"], "2026-11-27T13:05:00Z")
        t = F.read_title("Космосы? – Союз-2/Ангара-1.2 – Плесецк – 13.04.2026 – 30.04.2026")
        self.assertEqual((t["site"], t["date"], t["net_precision"]), ("Плесецк", "2026-04-30", "day"))
        self.assertEqual(F.read_title("Электро-Л №5 – Протон-М/ДМ-03 – Байконур –февраль 2026")["month"], "2026-02")
        self.assertNotIn("net_utc", F.read_title("Kuiper – Ariane 64 – Kourou ELA-4 – 2026"))
        self.assertEqual(F.read_title("X – SD-3 – Морской старт – 12.02.2026 ~06:30 UTC")["net_utc"],
                         "2026-02-12T06:30:00Z")

    def test_notices(self):
        self.assertEqual(F.notices("Q2994/26 и Q2996/26, NAVAREA XII 241/26; НАВАРЕА XX 179/26; ПРИП МУРМАНСК 12/26 "
                                   "HYDROPAC 1234/26 а также A1234/2026"),
                         ["Q2994/26", "Q2996/26", "NAVAREA XII 241/26", "НАВАРЕА XX 179/26", "ПРИП МУРМАНСК 12/26",
                          "HYDROPAC 1234/26"])

    def test_carries_words_reason_dates_and_negation(self):
        at = datetime(2026, 11, 29, tzinfo=timezone.utc)
        c = F.carries("Пуск перенесли на 3 декабря из-за погоды", at)
        self.assertEqual((c["words"], c["reason_kind"], c["dates"]), (["slip"], "weather", ["2026-12-03"]))
        self.assertEqual(F.carries("Пуск не перенесли", at), {})
        self.assertEqual(F.carries("Отбой, замечание по двигателю", at)["words"], ["scrub"])
        self.assertEqual(F.carries("Отбой, замечание по двигателю", at)["reason_kind"], "vehicle")

    def test_parse_thread_keeps_facts_not_text(self):
        th = F.parse_thread(PAGE, CAP)
        self.assertEqual((th["topic"], th["title"], th["pages"], len(th["posts"])), ("26100", T3, 3, 6))
        p0, p5 = th["posts"][0], th["posts"][5]
        self.assertEqual((p0["posted_utc"], p0["edited_utc"]), ("2026-11-20T07:00:00Z", "2026-12-02T17:00:00Z"))
        self.assertEqual(p5["carries"]["notices"], ["Q2994/26", "НАВАРЕА XX 179/26", "ПРИП АРХАНГЕЛЬСК 64/26"])
        self.assertNotIn("Q1111/26", p5["carries"]["notices"])   # quoted from an earlier post
        self.assertEqual(p5["posted_utc"], "2026-12-05T07:30:00Z")
        self.assertNotIn(SECRET, json.dumps(th, ensure_ascii=False))
        self.assertNotIn("Участник", json.dumps(th, ensure_ascii=False))

    def test_title_history_drops_odd_reply(self):
        th = F.parse_thread(PAGE, CAP)
        h = F.title_history(th["posts"])
        self.assertEqual([x["title"] for x in h], [T1, T2])
        self.assertEqual(h[1]["first_utc"], "2026-11-29T09:00:00Z")

    def test_records_are_valid_and_text_free(self):
        th = F.parse_thread(PAGE, CAP)
        recs = F.thread_records(th, "20261205120000", "")
        self.assertEqual(reports.check_records(recs), [])
        by = {r["id"]: r for r in recs}
        self.assertEqual(by["nk:26100@11"]["claim"], "announcement")
        slip = by["nk:26100@12"]
        self.assertEqual((slip["claim"], slip["extract"]["net_utc"], slip["extract"]["prev_net_utc"],
                          slip["time_basis"]), ("slip", "2026-12-03T00:00:00Z", "2026-12-02T00:00:00Z", "source"))
        cur = by["nk:26100@10"]   # the current title, dated by the first post's edit
        self.assertEqual((cur["claim"], cur["time_basis"], cur["posted_utc"]),
                         ("announcement", "edit", "2026-12-02T17:00:00Z"))
        note = by["nk:26100.15"]
        self.assertEqual((note["claim"], note["extract"]["notices"][0], note["grade"], note["author_kind"]),
                         ("notice", "Q2994/26", "C", "member"))
        self.assertEqual(note["url"], "https://forum.novosti-kosmonavtiki.ru/index.php?topic=26100.msg15#msg15")
        blob = json.dumps(recs, ensure_ascii=False)
        self.assertNotIn(SECRET, blob)
        self.assertNotIn("Участник", blob)
        self.assertNotIn("someone", blob)

    def test_month_to_day_is_not_a_slip(self):
        page = ('<span id="top_subject">' + T2 + '</span>'
                + post(20, "01.11.2026 10:00:00", T2, SECRET)
                + post(21, "02.11.2026 10:00:00", "Рассвет-3 – Союз-2.1б – Плесецк 43/4 – декабрь 2026", SECRET)
                + post(22, "03.11.2026 10:00:00", T1, SECRET)
                + post(23, "04.11.2026 10:00:00", "Рассвет-3 – Союз-2.1б – Плесецк 43/4 – 2-3 декабря 2026", SECRET)
                + '<a href="https://forum.novosti-kosmonavtiki.ru/index.php?topic=26200.0">x</a>')
        recs = {r["id"]: r for r in F.thread_records(F.parse_thread(page, CAP), "20261205120000", "")}
        self.assertEqual([recs[k]["claim"] for k in ("nk:26200@21", "nk:26200@22")], ["announcement", "announcement"])
        self.assertEqual(recs["nk:26200@22"]["extract"]["net_precision"], "day")
        self.assertNotIn("nk:26200@23", recs)   # 2-3 December reads as the 2nd: the same date as before
        self.assertEqual(F.read_title("A – B – C – 3-4 сентября 2016")["date"], "2016-09-03")

    def test_a_title_set_after_its_date_is_no_claim(self):
        page = ('<span id="top_subject">' + T3 + '</span>'
                + post(30, "01.11.2026 10:00:00", T3, SECRET, edited="03.12.2026 20:00:00")
                + post(31, "02.11.2026 10:00:00", T2, SECRET)
                + post(32, "04.12.2026 10:00:00", T1, SECRET)
                + '<a href="https://forum.novosti-kosmonavtiki.ru/index.php?topic=26300.0">x</a>')
        ids = [r["id"] for r in F.thread_records(F.parse_thread(page, CAP), "20261205120000", "")]
        self.assertEqual(ids, ["nk:26300@31"])   # T1 shown after 2 Dec, T3 set after its 09:05 launch time

    def test_replies_before_the_subject_date_do_not_date_a_title(self):
        old = "Чанъэ-5 – CZ-5 – Вэньчан – 23.11.2020 20:30 UTC"   # the final title, shown on every old reply
        page = ('<span id="top_subject">' + old + '</span>'
                + post(40, "02.11.2006 05:31:22", old, SECRET)
                + post(41, "02.11.2006 10:31:54", old, "Q1234/06 " + SECRET)
                + post(42, "05.03.2019 10:00:00", old, SECRET)
                + '<a href="https://forum.novosti-kosmonavtiki.ru/index.php?topic=4220.0">x</a>')
        th = F.parse_thread(page, CAP)
        self.assertEqual(F.title_history(th["posts"]), [])
        recs = F.thread_records(th, "20261205120000", "")
        self.assertEqual([(r["id"], r["claim"]) for r in recs], [("nk:4220.41", "notice")])   # the post time stands
        late = page.replace("05.03.2019 10:00:00", "11.06.2020 10:00:00")   # a reply after the date does date it
        h = F.title_history(F.parse_thread(late, CAP)["posts"])
        self.assertEqual([(x["msg"], x["first_utc"]) for x in h], [("42", "2020-06-11T07:00:00Z")])
        # one title on every reply is not dated by them: a rename can be shown on all replies
        recs = F.thread_records(F.parse_thread(late, CAP), "20261205120000", "")
        self.assertEqual([r["claim"] for r in recs], ["notice"])
        # nor is the current title dated by a first-post edit made before the date
        aged = page.replace(post(40, "02.11.2006 05:31:22", old, SECRET),
                            post(40, "02.11.2006 05:31:22", old, SECRET, edited="03.11.2006 05:00:00"))
        self.assertEqual([r["claim"] for r in F.thread_records(F.parse_thread(aged, CAP), "20261205120000", "")],
                         ["notice"])

    def test_a_record_no_longer_made_is_kept_and_marked(self):
        th = F.parse_thread(PAGE, CAP)
        recs = F.thread_records(th, "20261205120000", "")
        old = [dict(recs[0]), {**recs[0], "id": "nk:1@2", "check": {"state": "unchecked"}}]
        gone = F.carry_withdrawn(old, recs, "2026-12-21T00:00:00Z")
        self.assertEqual([(r["id"], r["check"]["state"], r["check"]["at"]) for r in gone],
                         [("nk:1@2", "contradicted", "2026-12-21T00:00:00Z")])
        self.assertEqual(reports.check_records(recs + gone), [])
        again = F.carry_withdrawn(gone, recs, "2027-01-01T00:00:00Z")   # a later build keeps the first mark
        self.assertEqual(again[0]["check"]["at"], "2026-12-21T00:00:00Z")

    def test_join(self):
        g, how = F.join(F.read_title(T3), LAUNCHES)
        self.assertEqual((g["tag"], how), ("2026-300", "timed"))
        g, how = F.join(F.read_title(T2), LAUNCHES)
        self.assertEqual((g["tag"], how), ("2026-300", "dated"))
        self.assertEqual(F.join(F.read_title("X – Y – Байконур – 03.12.2026"), LAUNCHES), (None, None))
        self.assertEqual(F.join(F.read_title("X – Y – Нигде – 03.12.2026 09:05 ДМВ"), LAUNCHES)[0]["tag"], "2026-300")

    def test_build_numbers(self):
        th = F.parse_thread(PAGE, CAP)
        th["posts"][5]["posted_utc"] = "2026-12-02T10:00:00Z"   # the notice post, before the launch
        doc = F.build([(th, "20261205120000", "")], LAUNCHES, [("26100", T2), ("26101", "Y – CZ-2D – Цзюцюань – "
                                                                                     "03.12.2026 06:30 UTC")],
                      {"Q2994/26": [("2026-12-02T08:00:00Z", "2026-12-03T05:00:00Z"),
                                    ("2026-01-02T08:00:00Z", "2026-01-03T05:00:00Z")]}, until="2026-12-10")
        n = doc["numbers"]
        self.assertEqual((n["non_us_orbital_launches"], n["listed_in_index"], n["with_archived_thread"]), (2, 2, 1))
        self.assertEqual((n["missile_tests"], n["threads_joined"]), (1, 1))
        self.assertEqual(n["first_notice_post_hours_before_launch_median"], 20.1)
        self.assertEqual((n["notice_numbers_matched_to_launch_sources"], n["notice_post_hours_after_issue_median"]),
                         (1, 2.0))
        row = doc["threads"][0]
        self.assertEqual((row["gcat"], row["join"], row["link_hosts"]), ("2026-300", "timed", ["roscosmos.ru"]))


if __name__ == "__main__":
    unittest.main()
