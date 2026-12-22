"""Russia Defence Forum reader: page parsing, the page clock, quotes, and the joins. Offline; the page is made up."""
import unittest
from datetime import datetime, timedelta, timezone

from launch import forum_russiadefence as rd

UTC = timezone.utc
URL = "https://www.russiadefence.net/t153p25-next-generation-rocket-angara-news"


def post(pid, when, body, who="Member_One"):
    return (f'<div id="p{pid}" class="post  clearfix post--{pid}" style=""><div class="postbody clearfix">'
            f'<h3><a href="/t153p25-next-generation-rocket-angara-news#{pid}">Re: Angara</a></h3>'
            f'<p class="author"><img class="sprite-icon_post_target" alt="Post" />&nbsp;&nbsp;{who} {when}</p></div>'
            f'<div class="post-entry"><div>{body}</div></div><div class="post-footer clearfix"></div></div>')


def page(posts, now="Sat May 18, 2024 3:30 am"):
    return ("<html><head><title>Next Generation Rocket Angara: News - Page 2</title></head><body>"
            + "".join(posts) + f"<p>Current date/time is {now}</p></body></html>")


class Clock(unittest.TestCase):
    def test_clock_time(self):
        self.assertEqual(rd.clock_time("Member Mon Jul 19, 2010 3:47 am"), datetime(2010, 7, 19, 3, 47))
        self.assertEqual(rd.clock_time("<strong>M</strong> Mon Dec 14, 2020 12:05 pm"), datetime(2020, 12, 14, 12, 5))
        self.assertEqual(rd.clock_time("M Sun Dec 13, 2020 12:05 am"), datetime(2020, 12, 13, 0, 5))
        now = datetime(2024, 5, 18, 3, 30)
        self.assertEqual(rd.clock_time("M Yesterday at 11:02 pm", now), datetime(2024, 5, 17, 23, 2))
        self.assertIsNone(rd.clock_time("M Today at 1:00 am"))
        self.assertIsNone(rd.clock_time("no time here"))

    def test_offset_from_the_page(self):
        off, now = rd.clock_offset(page([]), "20240518013035")
        self.assertEqual(off, timedelta(hours=2))
        self.assertEqual(now, datetime(2024, 5, 18, 3, 30))
        off, _ = rd.clock_offset(page([], now="Fri May 17, 2024 9:31 pm"), "20240518013035")
        self.assertEqual(off, timedelta(hours=-4))
        self.assertEqual(rd.clock_offset("<html></html>", "20240518013035"), (None, None))
        off, _ = rd.clock_offset(page([], now="Sat May 18, 2024 3:45 am"), "20240518013035")
        self.assertIsNone(off)   # a quarter of an hour off any half hour: not a clock offset


class Thread(unittest.TestCase):
    def setUp(self):
        self.doc = rd.parse_thread(page([
            post(100, "Mon Dec 14, 2020 7:50 am",
                 '<blockquote> <div><cite>Member_Two wrote:</cite>The launch slipped to Friday, NOTAM A1234/20</div> '
                 '</blockquote>Second Angara-A5 launched from Plesetsk today.<br />https://tass.ru/x/1'),
            post(101, "Mon Dec 14, 2020 8:10 am",
                 '<blockquote><div>HYDROARC 150/20<br />BARENTS SEA. ROCKET LAUNCHING.</div></blockquote>'
                 'The launch is delayed to 16 December because of weather. NOTAM P6213/20.'),
            post(102, "no time", "nothing"),
        ]), "20240518013035", URL)

    def test_page(self):
        d = self.doc
        self.assertEqual((d["thread"], d["start"], d["clock_hours"]), ("153", 25, 2.0))
        self.assertEqual(d["url"], URL)
        self.assertEqual([p["post"] for p in d["posts"]], ["100", "101"])
        self.assertEqual(d["posts"][0]["posted_utc"], "2020-12-14T05:50:00Z")

    def test_quoted_member_dropped_pasted_notice_kept(self):
        a, b = self.doc["posts"]
        self.assertNotIn("carries", a)                    # the slip and the NOTAM were the quoted member's
        self.assertIn("angara", a["names"])
        self.assertEqual(a["link_hosts"], ["tass.ru"])
        self.assertIn("P6213/20", b["carries"]["notices"])
        self.assertTrue(b["carries"]["slip"])
        self.assertEqual(b["carries"]["warnings"][0]["number"], "HYDROARC 150/20")

    def test_no_member_name_in_what_is_kept(self):
        import json
        self.assertNotIn("member_", json.dumps(self.doc).lower())

    def test_not_a_thread_page(self):
        self.assertIsNone(rd.parse_thread("<html></html>", "20240518013035", URL))
        self.assertIsNone(rd.parse_thread(page([post(1, "Mon Dec 14, 2020 7:50 am", "x")]), "20240518013035",
                                          "https://www.russiadefence.net/f16-strategic-rocket-and-space-forces"))


LAUNCHES = [
    {"tag": "2020-096", "time": "2020-12-14T05:50:00Z", "date": "2020-12-14", "vehicle_raw": "Angara A5",
     "flight": "IPM", "country": "RU", "kind": "orbital", "site_code": "GIK-1",
     "site": {"lat": 62.9, "lon": 40.5}, "payloads": {"names": ["IPM No. 2"]}},
    {"tag": "2020-S40", "time": None, "date": "2020-12-12", "vehicle_raw": "Bulava", "flight": "3M30",
     "country": "RU", "kind": "missile", "site": {"lat": 56.0, "lon": 150.0}, "payloads": {"names": []}},
    {"tag": "2021-008", "time": "2021-02-02T20:45:00Z", "date": "2021-02-02", "vehicle_raw": "Soyuz-2-1B",
     "flight": "Kosmos-2549", "country": "RU", "kind": "orbital", "site_code": "GIK-1",
     "site": {"lat": 62.9, "lon": 40.5}, "payloads": {"names": ["Kosmos-2549"]}},
]


class Joins(unittest.TestCase):
    def setUp(self):
        self.index = rd.index_launches(LAUNCHES)

    def at(self, s):
        return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=UTC)

    def test_names(self):
        self.assertEqual(rd.named_words("The Angara is a rocket."), [])          # no launch word
        self.assertEqual(rd.named_words("Angara is the launch vehicle for the capsule."), [])
        self.assertNotIn("soyuz", rd.named_words("Soyuz is cheaper. The Angara launched today."))
        self.assertIn("kosmos2549", rd.named_words("Soyuz launched Kosmos-2549 tonight"))
        self.assertIn("yars", rd.named_words("An RS-24 was test-fired from Plesetsk"))
        fam, exact = rd.launch_names(LAUNCHES[2])
        self.assertIn("soyuz", fam)
        self.assertEqual(exact, {"kosmos2549", "cosmos2549"})

    def test_named_join(self):
        g = rd.join_named(rd.named_words("Second Angara launched today"), self.at("2020-12-14 07:00"), self.index)
        self.assertEqual(g["tag"], "2020-096")
        g = rd.join_named(rd.named_words("Bulava salvo launched from the Sea of Okhotsk"), self.at("2020-12-12 15:00"),
                          self.index)
        self.assertEqual(g["tag"], "2020-S40")
        self.assertIsNone(rd.join_named(rd.named_words("Angara launched"), self.at("2020-12-20 07:00"), self.index))
        self.assertIsNone(rd.join_named(rd.named_words("Proton launched"), self.at("2020-12-14 07:00"), self.index))
        g = rd.join_named(rd.named_words("Cosmos 2549 was launched"), self.at("2021-02-03 07:00"), self.index)
        self.assertEqual(g["tag"], "2021-008")

    def test_build_and_records(self):
        d = rd.parse_thread(page([
            post(100, "Mon Dec 14, 2020 7:50 am", "Second Angara-A5 launched from Plesetsk today."),
            post(101, "Mon Dec 14, 2020 8:10 am", "Nice pictures."),
            post(102, "Tue Dec 15, 2020 8:10 am", "The next one is delayed, see NOTAM P6213/20."),
            post(103, "Mon Dec 14, 2015 8:10 am", "An older Angara launched."),
        ]), "20240518013035", URL)
        doc = rd.build([(d, "20240518013035")], LAUNCHES, until="2026-12-31")
        self.assertEqual([r["id"] for r in doc["posts"]], ["russiadefence:t153.100", "russiadefence:t153.102"])
        a, b = doc["posts"]
        self.assertEqual((a["gcat"], a["join"]), ("2020-096", "named"))
        self.assertEqual(a["url"], URL + "#100")
        self.assertTrue(a["archive_url"].startswith("https://web.archive.org/web/20240518013035/"))
        self.assertEqual((b["notices"], b["words"]), (["P6213/20"], ["slip"]))
        n = doc["numbers"]
        self.assertEqual((n["posts_read"], n["posts_kept"], n["launches_joined"]), (3, 2, 1))
        self.assertEqual((n["russian_orbital_launches"], n["russian_orbital_with_post"]), (2, 1))
        self.assertEqual(doc["threads"][0]["url"], "https://www.russiadefence.net/t153-next-generation-rocket-angara-news")
        recs = rd.records(doc)
        self.assertEqual([r["id"] for r in recs], ["russiadefence:t153.102"])
        self.assertEqual(recs[0]["extract"], {"notices": ["P6213/20"]})
        self.assertNotIn("names", a)


if __name__ == "__main__":
    unittest.main()
