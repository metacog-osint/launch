"""SeeSat-L archive reader (launch/forum_seesat.py), offline, on a made-up Hypermail index and message."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import forum_seesat as S, reports  # noqa: E402

INDEX = ('<div class="messages-list"><ul>'
         '<li><a href="0001.html">2021SEP30.OBS</a>&nbsp;<a name="msg1" id="msg1"><em>Observer One</em></a>&nbsp;'
         '<em>(Fri Oct 01 2021 - 08:50:33 UTC)</em></li>'
         '<li><a href="0007.html">Kodiak launch alert / Nav Warn</a>&nbsp;<a name="msg7" id="msg7"><em>Observer Two'
         '</em></a>&nbsp;<em>(Tue Oct 05 2021 - 17:02:11 UTC)</em></li></ul></div>')
MSG = ('<h1>China launch: NAVAREA XI warning</h1><address class="headers"><span id="from"><dfn>From</dfn>: Observer '
       'Two &lt;two@example.org&gt;</span><br /><span id="date"><dfn>Date</dfn>: Tue Oct 05 2021 - 17:02:11 UTC'
       '</span><br /></address><!-- body="start" --><p>NAVAREA XI 812/21 and HYDROPAC 3301/21 for 7 Oct.<br />'
       '&gt; old warning NAVAREA XI 700/21<br />Track: <a href="https://www.example.com/track">t</a><br />--<br />'
       'Observer Two, private words</p><!-- body="end" -->')


class TestSeeSat(unittest.TestCase):
    def test_wanted(self):
        self.assertTrue(S.wanted("Kodiak launch alert / Nav Warn"))
        self.assertTrue(S.wanted("China tested a FOBS?"))
        self.assertFalse(S.wanted("2021SEP30.OBS"))
        self.assertFalse(S.wanted("Flare from Iridium 33"))

    def test_months(self):
        self.assertEqual(S.months("2020-11", "2021-02"), ["Nov-2020", "Dec-2020", "Jan-2021", "Feb-2021"])

    def test_index_has_no_names(self):
        rows = S.parse_index(INDEX, "Oct-2021")
        self.assertEqual([(r["file"], r["posted_utc"]) for r in rows],
                         [("0001.html", "2021-10-01T08:50:33Z"), ("0007.html", "2021-10-05T17:02:11Z")])
        self.assertEqual(rows[1]["url"], "http://www.satobs.org/seesat/Oct-2021/0007.html")
        self.assertNotIn("Observer", json.dumps(rows))

    def test_message_and_record(self):
        m = S.parse_message(MSG, "Oct-2021", "0007.html")
        self.assertEqual(m["carries"]["notices"], ["NAVAREA XI 812/21", "HYDROPAC 3301/21"])
        self.assertEqual(m["link_hosts"], ["example.com"])
        recs = S.records([m], {m["url"]: "20211010000000"})
        self.assertEqual(reports.check_records(recs), [])
        r = recs[0]
        self.assertEqual((r["id"], r["claim"], r["posted_utc"], r["grade"]),
                         ("seesat:Oct-2021.0007", "notice", "2021-10-05T17:02:11Z", "C"))
        blob = json.dumps([m, recs], ensure_ascii=False)
        for secret in ("Observer", "two@example", "private words", "700/21"):
            self.assertNotIn(secret, blob)


if __name__ == "__main__":
    unittest.main()
