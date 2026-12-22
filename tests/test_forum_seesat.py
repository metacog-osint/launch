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
       'Two &lt;two' + '@' + 'example.org&gt;</span><br /><span id="date"><dfn>Date</dfn>: Tue Oct 05 2021 - 17:02:11 UTC'
       '</span><br /></address><!-- body="start" --><p>NAVAREA XI 812/21 and HYDROPAC 3301/21 for 7 Oct.<br />'
       '&gt; old warning NAVAREA XI 700/21<br />Track: <a href="https://www.example.com/track">t</a><br />--<br />'
       'Observer Two, private words</p><!-- body="end" -->')

PASTED = ('<h1>Is this a test?</h1><!-- received="Tue Mar 24 00:18:21 2026" --><!-- isosent="20260324071813" -->'
          '<span id="date"><dfn>Date</dfn>: Tue, 24 Mar 2026 07:18:13 +0000</span><!-- body="start" --><pre>'
          '240250Z MAR 26\nNAVAREA IV 278/26.\nNORTH ATLANTIC.\nFLORIDA.\n1. HAZARDOUS OPERATIONS, ROCKET LAUNCHING\n'
          '   261630Z TO 282032Z MAR IN AREAS BOUND BY:\n   A. 28-30.35N 080-32.97W, 27-44.00N 077-25.00W.\n'
          '2. CANCEL THIS MSG 282132Z MAR 26.\n\nHYDROARC 49/26\nBARENTS SEA.\n1. ROCKET LAUNCHING 1500 TO 2100 UTC '
          '15 APR IN AREA BOUNDED BY: 68-33-09N 047-36-22E, 68-20-31N 048-45-25E.\n\nThe first try was scrubbed.\n'
          '&gt; 010101Z JAN 26\n&gt; NAVAREA IV 1/26\n--\nObserver Two, private words</pre>'
          '<span id="received"><dfn>Received on</dfn> Tue Mar 24 2026 - 00:18:21 UTC</span><!-- body="end" -->')
LAUNCHES = [{"tag": "2026-F01", "time": "2026-03-26T16:30:00Z", "date": "2026-03-26", "kind": "missile",
             "country": "US", "site_code": "SPFLA", "site": {"lat": 28.5, "lon": -80.6}},
            {"tag": "2026-050", "time": "2026-03-27T03:00:00Z", "date": "2026-03-27", "kind": "orbital",
             "country": "CN", "site_code": "JQ", "site": {"lat": 41.3, "lon": 100.3}}]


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

    def test_sent_time_and_pasted_warning(self):
        m = S.parse_message(PASTED, "Mar-2026", "0072.html")
        self.assertEqual(m["posted_utc"], "2026-03-24T07:18:13Z")      # the sent time, not the "Received on" line
        w = m["carries"]["warnings"]
        self.assertEqual([x["number"] for x in w], ["NAVAREA IV 278/26", "HYDROARC 49/26"])
        self.assertEqual(w[0]["issued_utc"], "2026-03-24T02:50:00Z")
        self.assertEqual(w[0]["windows"], [["2026-03-26T16:30:00Z", "2026-03-28T20:32:00Z"]])
        self.assertEqual(w[0]["points"][0], [-80.5495, 28.5058])
        self.assertEqual(w[1]["points"][0], [47.6061, 68.5525])        # degrees, minutes, seconds
        self.assertNotIn("issued_utc", w[1])
        self.assertEqual(m["carries"]["words"], ["scrub"])

    def test_join(self):
        w = [["2026-03-26T16:30:00Z", "2026-03-28T20:32:00Z"]]
        pad, far = [[-80.55, 28.51]], [[-60.0, 26.0]]
        self.assertEqual(S.join_launch(w, pad, LAUNCHES)[1], "area")
        self.assertEqual(S.join_launch(w, pad, LAUNCHES)[0]["tag"], "2026-F01")
        self.assertEqual(S.join_launch(w, far, LAUNCHES)[1], "window")           # 1,100 NM downrange, one launch
        self.assertEqual(S.join_launch(w, [[20.0, -40.0]], LAUNCHES), (None, None))   # no launch near
        self.assertEqual(S.join_launch([], pad, LAUNCHES), (None, None))
        late = [["2026-04-02T00:00:00Z", "2026-04-02T04:00:00Z"]]
        self.assertEqual(S.join_launch(late, pad, LAUNCHES), (None, None))       # no launch in the window

    def test_build_joins_replies_and_keeps_no_area(self):
        m = S.parse_message(PASTED, "Mar-2026", "0072.html")
        reply = {"month": "Mar-2026", "file": "0075.html", "url": S.HOST + "/Mar-2026/0075.html",
                 "subject": "Re: Is this a test?", "posted_utc": "2026-03-25T01:00:00Z"}
        other = dict(reply, file="0090.html", url=S.HOST + "/Mar-2026/0090.html", subject="Kodiak launch alert")
        doc = S.build([(reply, "20260401000000", ""), (m, "20260401000000", ""), (other, "20260401000000", "")],
                      LAUNCHES, issued={"NAVAREA IV 278/26": "2026-03-24T02:55:00Z"}, wanted_n=5)
        rows = {r["id"]: r for r in doc["messages"]}
        self.assertEqual((rows["seesat:Mar-2026.0072"]["gcat"], rows["seesat:Mar-2026.0072"]["join"]),
                         ("2026-F01", "area"))
        self.assertEqual((rows["seesat:Mar-2026.0075"]["gcat"], rows["seesat:Mar-2026.0075"]["join"]),
                         ("2026-F01", "thread"))
        self.assertIsNone(rows["seesat:Mar-2026.0090"]["gcat"])
        n = doc["numbers"]
        self.assertEqual((n["messages_read"], n["messages_joined"], n["launches_joined"], n["warnings_pasted"],
                          n["warnings_with_issue_time"], n["warnings_also_in_launch_nga_archive"]), (3, 2, 1, 2, 1, 1))
        self.assertEqual(n["missile_tests_with_message"], 1)
        self.assertEqual(n["message_hours_after_printed_issue_time_median"], 4.5)
        blob = json.dumps(doc)
        for secret in ("points", "28-30.35N", "Observer", "private words"):
            self.assertNotIn(secret, blob)

    def test_subject_naming_its_sender_is_held(self):
        self.assertTrue(S.FROM_SUBJECT.match("Re: From Some Person (an office) on a launch"))
        self.assertFalse(S.FROM_SUBJECT.match("Launch from Plesetsk upcoming ?"))

    def test_notam_window_from_own_files(self):
        own = {"F0092/20": [("2020-01-19T03:00:00Z", "2020-01-19T07:00:00Z", [[[80.2, 13.7], [85.0, 10.0]]]),
                            ("2019-01-19T03:00:00Z", "2019-01-19T07:00:00Z", [[[0.0, 0.0]]])]}
        posted = S.nk._t("2020-01-15T10:00:00Z")
        wins, pts = S.notam_windows(["F0092/20"], posted, own)
        self.assertEqual(wins, [["2020-01-19T03:00:00Z", "2020-01-19T07:00:00Z"]])   # last year's number left out
        self.assertEqual(pts, [[80.2, 13.7], [85.0, 10.0]])



class TestFetch(unittest.TestCase):
    """fetch(): the Archive first; with `live`, the list itself for a message the Archive lacks; nothing asked twice."""

    IDX = ('<li><a href="0040.html">Laptev warning looks familiar</a>&nbsp;<a name="msg40" id="msg40"><em>X</em></a>&nbsp;'
           '<em>(Thu Dec 10 2020 - 20:45:07 UTC)</em></li>'
           '<li><a href="0049.html">Re: Laptev warning looks familiar</a>&nbsp;<a name="msg49" id="msg49"><em>X</em></a>'
           '&nbsp;<em>(Sat Dec 12 2020 - 07:52:42 UTC)</em></li>'
           '<li><a href="0050.html">2020DEC11.OBS</a>&nbsp;<a name="msg50" id="msg50"><em>X</em></a>&nbsp;'
           '<em>(Sat Dec 12 2020 - 17:59:38 UTC)</em></li>')
    M40 = ('<h1>Laptev warning looks familiar</h1><!-- isosent="20201210204507" --><!-- body="start" --><p>See the warning: '
           '<a href="https://postimg.cc/0MFmpy8C">https://postimg.cc/0MFmpy8C</a></p><!-- body="end" -->')
    M49 = ('<h1>Re: Laptev warning looks familiar</h1><!-- isosent="20201212075242" --><!-- body="start" --><pre>'
           '120530 UTC DEC 20\nNAVAREA XX 178/20\nBARENTS SEA\n1. MISSILE FIRING 0500 TO 1500 UTC 16 DEC\nNAVIGATION '
           'PROHIBITED IN TERRITORIAL WATERS DANGEROUS OUTSIDE IN AREA BOUNDED BY 68-30.0N 045-36.0E 68-30.0N 051-48.0E '
           'THEN COASTAL LINE TO 68-30.0N 045-36.0E\n2. CANCEL THIS MSG 161600 UTC DEC 20.=</pre><!-- body="end" -->')

    def getter(self, url):
        self.asked.append(url)
        if url.endswith("index.html"):
            return 200, "https://web.archive.org/web/20250101000000id_/" + url.split("id_/")[1], self.IDX.encode()
        if url.endswith("0040.html") and "web.archive.org" in url:
            return 200, "https://web.archive.org/web/20260119112604id_/" + url.split("id_/")[1], self.M40.encode()
        if url.startswith("https://www.satobs.org/") and url.endswith("0049.html"):
            return 200, url, self.M49.encode()
        return 404, "", b""

    def test_fetch_and_messages(self):
        import tempfile
        from launch import seawarn
        self.asked = []
        with tempfile.TemporaryDirectory() as d:
            raw = Path(d)
            n = S.fetch(raw, ["Dec-2020"], warnings_only=True, getter=self.getter, sleep=lambda s: None, log=lambda *a: None)
            self.assertEqual((n["new_wanted"], n["messages"], n["live"]), (2, 1, 0))
            n = S.fetch(raw, ["Dec-2020"], getter=self.getter, sleep=lambda s: None, log=lambda *a: None, live=True)
            self.assertEqual((n["asked"], n["live"]), (1, 1))          # the index and 0040 are held; 0049 from the list
            n = S.fetch(raw, ["Dec-2020"], getter=self.getter, sleep=lambda s: None, log=lambda *a: None, live=True)
            self.assertEqual(n["asked"], 0)
            msgs = {m["url"].rsplit("/", 1)[1]: m for m in S.seawarn_messages(raw)}
            self.assertEqual(msgs["0040.html"]["image_links"], ["https://postimg.cc/0MFmpy8C"])
            self.assertTrue(msgs["0040.html"]["archived"].startswith("https://web.archive.org/web/20260119112604/"))
            self.assertIsNone(msgs["0049.html"]["archived"])
            self.assertEqual([m["file"] for m, _, _ in S.held(raw)], ["0040.html"])     # report records: archived copies only
            ws, stubs = seawarn.list_warnings(list(msgs.values()), [])
            self.assertEqual(([w["id"] for w in ws], [x["url"].rsplit("/", 1)[1] for x in stubs]),
                             (["NAVAREA XX 178/20"], ["0040.html"]))

    def test_warned(self):
        self.assertTrue(S.warned("Laptev warning looks familiar ! Nudol ?"))
        self.assertFalse(S.warned("The Brightness of OneWeb Satellites"))


if __name__ == "__main__":
    unittest.main()
