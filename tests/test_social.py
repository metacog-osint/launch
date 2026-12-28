"""The hand-run readers of posts and pages (launch/social.py) and the report-record files (launch/reports.py,
schema reports/2), offline, on made-up pages and records."""
import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import reports, social  # noqa: E402

LL2 = "11111111-2222-3333-4444-555555555555"
PLAN = """<html><body><pre>ATCSCC ADVZY 041 DCC 12/02/2026 OPERATIONS PLAN
EVENT TIME: 02/1436 - AND LATER<br>
TERMINAL CONSTRAINTS:
SEA - LOW CIGS

PLANNED LAUNCH/REENTRY:
ACME TESTSAT-9, VANDENBERG SFB, CA
PRIMARY:\t\t{primary}
BACKUP:\t\t{backup}

OTHERCO RIDESHARE 3, CAPE CANAVERAL SFS, FL
PRIMARY:\t12/06/26\t1544Z-1648Z
BACKUP:\t\t12/07/26\t1540Z-1643Z

FLIGHT CHECK(S):
AFTER 1730\t-SAU VOR/DME
</pre></body></html>"""
LIST = """<table><tr><td>092</td><td>DCC</td><td>12/02/26</td><td><a href="/adv/adv_otherdis?adv_date=12022026&amp;advn=92">
VOLCANIC ACTIVITY BULLETIN</a></td><td>12/02/26 23:51</td></tr>
<tr><td>041</td><td>DCC</td><td>12/02/26</td><td><a href="/adv/adv_otherdis?adv_date=12022026&amp;advn=41">OPERATIONS PLAN</a></td>
<td>12/02/26 14:36</td></tr>
<tr><td>033</td><td>DCC</td><td>12/02/26</td><td><a href="/adv/adv_otherdis?adv_date=12022026&amp;advn=33">OPERATIONS PLAN</a></td>
<td>12/02/26 12:23</td></tr></table>"""


def plan(advn, sent, primary, backup):
    return {"advn": advn, "sent_utc": sent, "url": f"https://www.fly.faa.gov/adv/adv_otherdis?adv_date=12022026&advn={advn}",
            "launches": social.faa_launches(PLAN.format(primary=primary, backup=backup))}


def record(**over):
    r = {"id": "x:2129320147798397082", "kind": "social", "platform": "x", "publisher": "Acme Launch",
         "author_kind": "operator", "url": "https://x.com/i/status/2129320147798397082",
         "title": "Acme says lift-off of Testsat-9", "title_kind": "ours", "claim": "outcome",
         "posted_utc": "2026-12-05T21:00:58Z", "posted_precision": "second", "time_basis": "source",
         "launch_hint": {"ll2": [LL2], "tie": "named"}, "via": "relay"}
    r.update(over)
    return r


class TestPostTimes(unittest.TestCase):
    def test_x_and_weibo_ids_carry_the_post_time(self):
        self.assertEqual(social.x_time(2129320147798397082), "2026-12-05T21:00:58Z")
        self.assertEqual(social.weibo_time(5372991483412480), "2026-12-05T21:00:58Z")
        got = social.post_time("https://twitter.com/someone/status/2129320147798397082?s=20")
        self.assertEqual((got["platform"], got["id"], got["posted_utc"]),
                         ("x", "x:2129320147798397082", "2026-12-05T21:00:58Z"))
        self.assertEqual(social.post_time("https://m.weibo.cn/detail/5372991483412480")["posted_utc"],
                         "2026-12-05T21:00:58Z")

    def test_bluesky_record_key_carries_the_posters_clock(self):
        micros = 1796504458123456       # 2026-12-05T21:00:58Z
        n, key = micros << 10, ""
        for _ in range(13):
            key, n = social.TID[n % 32] + key, n // 32
        self.assertEqual(social.bluesky_time(key), "2026-12-05T21:00:58Z")
        self.assertEqual(social.post_time(f"https://bsky.app/profile/did:plc:abc/post/{key}")["platform"], "bluesky")
        self.assertIsNone(social.bluesky_time("not-a-key"))

    def test_links_without_a_dated_id_give_nothing(self):
        for u in ("https://x.com/someone/status/12345", "https://mastodon.social/@someone/117738282891718457",
                  "https://t.me/s/somechannel/123", "https://example.org/a"):
            self.assertIsNone(social.post_time(u), u)
        self.assertEqual(social.x_link("2129320147798397082"), "https://x.com/i/status/2129320147798397082")


class TestFaaPlans(unittest.TestCase):
    def test_list_keeps_operations_plans_oldest_first(self):
        got = social.faa_plan_list(LIST)
        self.assertEqual([(p["advn"], p["sent_utc"]) for p in got],
                         [("033", "2026-12-02T12:23:00Z"), ("041", "2026-12-02T14:36:00Z")])
        self.assertEqual(got[1]["url"], "https://www.fly.faa.gov/adv/adv_otherdis?adv_date=12022026&advn=41")

    def test_launch_block_gives_primary_and_backup_windows(self):
        a, b = social.faa_launches(PLAN.format(primary="12/04/26\t2002Z-2345Z", backup="12/05/26\t1948Z-0031Z"))
        self.assertEqual(a["name"], "ACME TESTSAT-9, VANDENBERG SFB, CA")
        self.assertEqual(a["primary"], {"open_utc": "2026-12-04T20:02:00Z", "close_utc": "2026-12-04T23:45:00Z"})
        self.assertEqual(a["backups"], [{"open_utc": "2026-12-05T19:48:00Z", "close_utc": "2026-12-06T00:31:00Z"}])
        self.assertEqual(b["name"], "OTHERCO RIDESHARE 3, CAPE CANAVERAL SFS, FL")
        self.assertEqual(social.faa_launches("<pre>OPERATIONS PLAN\nNO LAUNCHES HERE</pre>"), [])
        # plans of 2024 head the block "PLANNED LAUNCH" or "LAUNCH/REENTRY"
        early = PLAN.format(primary="12/04/26\t2002Z-2345Z", backup="12/05/26\t1948Z-0031Z").replace("/REENTRY", "")
        self.assertEqual(len(social.faa_launches(PLAN.format(primary="12/04/26\t2002Z-2345Z", backup="x").replace("PLANNED ", ""))), 2)
        self.assertEqual(len(social.faa_launches(early)), 2)

    def test_a_window_that_does_not_parse_is_left_out_not_guessed(self):
        (a, _) = social.faa_launches(PLAN.format(primary="12/05/26\t1948Z-2310Z", backup="12/06/26\t19434-2256Z"))
        self.assertEqual(a["backups"], [])
        self.assertIn("19434-2256Z", a["line"])

    def test_one_record_for_each_change_of_a_tied_launch(self):
        plans = [plan("033", "2026-12-02T12:23:00Z", "12/03/26\t2016Z-2359Z", "12/04/26\t2002Z-2345Z"),
                 plan("041", "2026-12-02T14:36:00Z", "12/04/26\t2002Z-2345Z", "12/05/26\t1948Z-2331Z"),
                 plan("050", "2026-12-02T16:30:00Z", "12/04/26\t2002Z-2345Z", "12/05/26\t1948Z-2331Z"),
                 plan("060", "2026-12-02T18:30:00Z", "12/04/26\t2002Z-2345Z", "12/05/26\t1950Z-2331Z")]
        recs = social.faa_records(plans, {"TESTSAT-9": LL2})
        self.assertEqual([(r["posted_utc"], r["claim"]) for r in recs],
                         [("2026-12-02T12:23:00Z", "announcement"), ("2026-12-02T14:36:00Z", "slip"),
                          ("2026-12-02T18:30:00Z", "announcement")])
        slip = recs[1]
        self.assertEqual(slip["extract"], {"net_utc": "2026-12-04T20:02:00Z", "net_precision": "minute",
                                           "prev_net_utc": "2026-12-03T20:16:00Z",
                                           "window_end_utc": "2026-12-04T23:45:00Z",
                                           "backup_utc": "2026-12-05T19:48:00Z", "reason": "not stated",
                                           "reason_kind": "not_stated"})
        self.assertEqual((slip["author_kind"], slip["time_basis"], slip["launch_hint"]),
                         ("agency", "source", {"ll2": [LL2], "tie": "named"}))
        self.assertEqual(len({r["id"] for r in recs}), 3)
        self.assertEqual(reports.check_records([reports.normalize(r) for r in recs]), [])
        self.assertEqual(social.faa_records(plans, {"NOT LISTED": LL2}), [])


def line(name, primary, backup=None):
    w = social._window
    return {"name": name, "line": name, "primary": w(primary), "backups": [w(backup)] if backup else []}


def sched(i, net, where, precision="Minute"):
    return {"id": i, "net": net, "net_precision": precision, "location": where}


class TestFaaLane(unittest.TestCase):
    ROWS = [sched("v1", "2026-12-03T20:16:00Z", "Vandenberg SFB, CA, USA"),
            sched("c1", "2026-12-03T21:00:00Z", "Cape Canaveral SFS, FL, USA")]
    NAME = "ACME TESTSAT-9, VANDENBERG SFB, CA"

    def plan(self, advn, sent, primary, backup=None, name=NAME):
        return {"advn": advn, "sent_utc": sent, "url": "https://www.fly.faa.gov/adv/adv_otherdis?advn=" + advn,
                "launches": [line(name, primary, backup)]}

    def test_tie_needs_one_launch_at_the_site_inside_a_window(self):
        a = line(self.NAME, "12/03/26 2000Z-2359Z")
        self.assertEqual(social.faa_tie([a], self.ROWS), {self.NAME: "v1"})
        self.assertEqual(social.faa_tie([line(self.NAME, "12/04/26 2000Z-2359Z")], self.ROWS), {})
        self.assertEqual(social.faa_tie([a], self.ROWS + [sched("v2", "2026-12-03T22:00:00Z", "Vandenberg SFB")]), {})
        self.assertEqual(social.faa_tie([a, line("OTHER 2, VANDENBERG SFB, CA", "12/03/26 2000Z-2100Z")], self.ROWS), {})
        self.assertEqual(social.faa_tie([line("ACME REENTRY, VANDENBERG SFB, CA", "12/03/26 2000Z-2359Z")],
                                        self.ROWS), {})
        self.assertEqual(social.faa_tie([a], [sched("v1", "2026-12-03T00:00:00Z", "Vandenberg SFB", "Day")]), {})

    def test_the_tie_holds_through_a_slip_the_schedule_does_not_show(self):
        first = social.faa_advance(None, [self.plan("033", "2026-12-02T12:23:00Z", "12/03/26 2000Z-2359Z")],
                                   self.ROWS, "2026-12-02T13:00:00Z")
        self.assertEqual([r["claim"] for r in first["records"]], ["announcement"])
        slip = self.plan("041", "2026-12-02T14:36:00Z", "12/04/26 2002Z-2345Z", "12/05/26 1948Z-2331Z")
        second = social.faa_advance(first, [slip], self.ROWS, "2026-12-02T19:00:00Z")
        r = second["records"][-1]
        self.assertEqual((r["claim"], r["launch_hint"], r["extract"]["backup_utc"], r["first_seen_utc"]),
                         ("slip", {"ll2": ["v1"], "tie": "inferred"}, "2026-12-05T19:48:00Z", "2026-12-02T19:00:00Z"))
        self.assertEqual(second["seen"], ["2026-12-02/033", "2026-12-02/041"])
        self.assertEqual(reports.check_records([reports.normalize(x) for x in second["records"]]), [])
        again = social.faa_advance(second, [], self.ROWS, "2026-12-03T01:00:00Z")
        self.assertEqual(again["records"], second["records"])

    def test_past_plans_keep_the_windows_given_before_a_slip(self):
        plans = [self.plan("033", "2026-12-01T12:00:00Z", "12/02/26 2000Z-2359Z"),
                 self.plan("041", "2026-12-02T14:00:00Z", "12/03/26 2000Z-2359Z")]
        records, counts = social.faa_past(plans, self.ROWS)
        self.assertEqual([(r["claim"], r["launch_hint"]) for r in records],
                         [("announcement", {"ll2": ["v1"], "tie": "inferred"}),
                          ("slip", {"ll2": ["v1"], "tie": "inferred"})])
        self.assertEqual(counts, {"listings": 1, "tied": 1})
        later = self.plan("050", "2027-02-01T12:00:00Z", "02/02/27 2000Z-2359Z")   # the name comes round again
        records, counts = social.faa_past(plans + [later], self.ROWS)
        self.assertEqual((len(records), counts), (2, {"listings": 2, "tied": 1}))
        self.assertEqual(reports.check_records([reports.normalize(r, "faa-plan-backfill") for r in records]), [])


class TestOperatorPages(unittest.TestCase):
    def test_spacex_list_keeps_the_local_time_as_listed(self):
        body = json.dumps([{"title": "TESTSAT-9  Mission", "link": "testsat9", "launchSite": "SLC-4E, California",
                            "launchDate": "2026-12-10", "launchTime": "06:01:00"},
                           {"title": "No date", "launchDate": None}])
        (row,) = social.spacex_upcoming(body)
        self.assertEqual(row, {"title": "TESTSAT-9 Mission", "slug": "testsat9", "site": "SLC-4E, California",
                               "date": "2026-12-10", "time": "06:01"})
        (r,) = social.spacex_records([row], {"testsat-9": LL2}, "2026-12-10T23:40:00Z")
        self.assertEqual((r["time_basis"], r["captured_utc"], r["first_seen_utc"], r["url"]),
                         ("capture", "2026-12-10T23:40:00Z", "2026-12-10T23:40:00Z",
                          "https://www.spacex.com/launches/testsat9"))
        self.assertEqual(r["extract"], {"net_utc": "2026-12-10T00:00:00Z", "net_precision": "day"})
        self.assertIn("06:01 local time at the launch site", r["title"])
        self.assertEqual(reports.check_records([reports.normalize(r)]), [])

    def test_rocketlab_news_items_carry_a_day(self):
        page = ('<a href="/updates/mission-success-testsat-9/"><span>November 27, 2026</span> MISSION SUCCESS: '
                'Acme Launches Testsat-9 <i>Read more</i></a><a href="/updates/other/">December 3, 2026 Other news '
                'Read more</a><a href="/updates/mission-success-testsat-9/">again</a><a href="/about/">About</a>')
        items = social.rocketlab_news(page)
        self.assertEqual(items[0], {"date": "2026-11-27", "title": "MISSION SUCCESS: Acme Launches Testsat-9",
                                    "url": "https://rocketlabcorp.com/updates/mission-success-testsat-9/"})
        self.assertEqual(len(items), 2)
        (r,) = social.rocketlab_records(items, {"Testsat-9": LL2})
        self.assertEqual((r["claim"], r["posted_utc"], r["posted_precision"], r["title_kind"]),
                         ("outcome", "2026-11-27T00:00:00Z", "day", "source"))
        self.assertEqual(reports.check_records([reports.normalize(r)]), [])

    def test_casc_list_takes_its_year_from_the_read(self):
        page = ('<ul class="olist_list"><li>\n<a href="../../n2/n3/c11/content.html" target="_blank">'
                '\u7532\u706b\u7bad\u6210\u529f\u53d1\u5c04\u6d4b\u8bd5\u4e5d\u53f7</a>\n<span>01-03</span>\n</li>'
                '<li><a href="../../n2/n3/c10/content.html">\u5176\u4ed6\u65b0\u95fb</a><span>12-30</span></li>'
                '<li><a href="../../n2/n3/c09/content.html">\u65e0\u65e5\u671f</a><span>13-40</span></li>'
                '<li><a href="../../n2/index.html">\u6808\u76ee</a><span>12-01</span></li></ul>')
        items = social.casc_news(page, "2027-01-04T02:00:00Z")
        self.assertEqual([(i["date"], i["url"]) for i in items],
                         [("2027-01-03", "https://www.spacechina.com/n25/n2/n3/c11/content.html"),
                          ("2026-12-30", "https://www.spacechina.com/n25/n2/n3/c10/content.html")])
        self.assertEqual(social.casc_news(page, "2027-01-01T23:00:00Z")[0]["date"], "2027-01-03")
        self.assertEqual(social.casc_news(page, "2026-12-31T23:00:00Z")[0]["date"], "2026-01-03")
        self.assertEqual(social.casc_news(page, "2027-06-01T00:00:00Z")[1]["date"], "2026-12-30")
        (r,) = social.agency_records("casc", items, {"\u6d4b\u8bd5\u4e5d\u53f7": LL2})
        self.assertEqual((r["claim"], r["posted_utc"], r["posted_precision"], r["title_kind"], r["author_kind"]),
                         ("outcome", "2027-01-03T00:00:00Z", "day", "ours", "operator"))
        self.assertNotIn("\u7532\u706b\u7bad", r["title"])          # the headline is never written
        self.assertIn("CASC reports the launch: \u6d4b\u8bd5\u4e5d\u53f7", r["title"])
        self.assertEqual(reports.check_records([reports.normalize(r)]), [])

    def test_cnsa_list_items_carry_their_own_date(self):
        li = ('<li class="cont_list_li clearfloat"><a href="../../n1/n2/c{n}/content.html" target="_blank"  '
              'title="{t}"><div class="ejlist_cont_tit pc">{t}<span class="ejlist_cont_tit_rq">{d}</span> </div>'
              '<div class="ejlist_cont_wz pc">summary text</div></a></li>')
        page = ('<a href="https://www.cnsa.gov.cn/" title="logo">x</a>'
                + li.format(n=5, t="\u6d4b\u8bd5\u4e5d\u53f7\u53d1\u5c04\u5931\u5229", d="2026-12-10")
                + li.format(n=4, t="\u4f1a\u8bae\u6d88\u606f \u6d4b\u8bd5\u4e5d\u53f7", d="2026-12-06")
                + li.format(n=4, t="repeat", d="2026-12-06") + li.format(n=3, t="bad day", d="2026-13-45"))
        items = social.cnsa_news(page)
        self.assertEqual([(i["date"], i["url"]) for i in items],
                         [("2026-12-10", "https://www.cnsa.gov.cn/n1/n2/c5/content.html"),
                          ("2026-12-06", "https://www.cnsa.gov.cn/n1/n2/c4/content.html")])
        a, b = social.agency_records("cnsa", items, {"\u6d4b\u8bd5\u4e5d\u53f7": LL2})
        self.assertEqual((a["claim"], b["claim"], a["author_kind"]), ("outcome", "announcement", "agency"))
        self.assertIn("CNSA reports a launch failure", a["title"])
        self.assertIn("CNSA carries a news item", b["title"])
        self.assertNotIn("summary", json.dumps([a, b]))
        self.assertEqual(reports.check_records([reports.normalize(a), reports.normalize(b)]), [])

    def test_isro_press_rows_in_every_date_form(self):
        row = ('<tr><td>{n}</td><td class="title2026"><span class="pageContent"><a href="{h}" target="_blank" '
               'title="x">\n {t}\n</a></span></td><td class="date2026"> <span class="pageContent">\n{d} </span>'
               '</td></tr>')
        page = ('<table><thead><tr><th>SN</th><th>Title</th><th>Date</th></tr></thead>'
                + row.format(n=1, h="Testsat9_mission.html", t="TLV-C9 / Testsat-9 mission\n accomplished", d="August 12, 2026")
                + row.format(n=2, h="b.html", t="Second", d="Mar 26, 2023") + row.format(n=3, h="c.html", t="Third", d="Nov, 23, 2022")
                + row.format(n=4, h="d.html", t="Fourth", d="Feb,14,2022") + row.format(n=5, h="e.html", t="No date", d="soon")
                + row.format(n=6, h="b.html", t="Second again", d="Mar 26, 2023") + '</table>')
        items = social.isro_press(page)
        self.assertEqual([i["date"] for i in items], ["2026-08-12", "2023-03-26", "2022-11-23", "2022-02-14"])
        self.assertEqual(items[0]["url"], "https://www.isro.gov.in/Testsat9_mission.html")
        (r,) = social.agency_records("isro", items, {"Testsat-9": LL2})
        self.assertEqual((r["title"], r["title_kind"], r["claim"], r["lang"]),
                         ("TLV-C9 / Testsat-9 mission accomplished", "source", "outcome", "en"))
        self.assertEqual(reports.check_records([reports.normalize(r)]), [])

    def test_ties(self):
        self.assertEqual(social.parse_ties(["NROL-1 = abc", "B=def"]), {"NROL-1": "abc", "B": "def"})
        with self.assertRaises(ValueError):
            social.parse_ties(["no id"])


class TestRecordChecks(unittest.TestCase):
    def test_a_good_record_normalises_for_old_and_new_readers(self):
        r = reports.normalize(record(), "run-1")
        self.assertEqual(reports.check_records([r]), [])
        self.assertEqual((r["grade"], r["published_utc"], r["retro"], r["first_seen_utc"], r["check"], r["run"]),
                         ("A", "2026-12-05T21:00:58Z", True, None, {"state": "unchecked"}, "run-1"))
        self.assertEqual(reports.normalize(record(author_kind="reporter"))["grade"], "B")
        self.assertEqual(reports.normalize(record(author_kind="member"))["grade"], "C")
        self.assertFalse(reports.normalize(record(first_seen_utc="2026-12-05T21:05:00Z"))["retro"])

    def test_problems_are_named(self):
        cases = {"fields not in the schema: handle, text": record(text="the post", handle="@someone"),
                 "claim 'rumour' is not one of": record(claim="rumour"),
                 "grade 'A' does not follow author_kind 'member'": record(author_kind="member", grade="A"),
                 "time_basis source needs posted_utc": record(posted_utc=None),
                 "time_basis capture carries no posted_utc": record(time_basis="capture",
                                                                   captured_utc="2026-12-05T22:00:00Z"),
                 "time_basis capture needs captured_utc": record(time_basis="capture", posted_utc=None),
                 "posted_utc is not YYYY-MM-DDTHH:MM:SSZ": record(posted_utc="2026-12-05 21:00"),
                 "url carries a private member's handle": record(author_kind="member",
                                                                 url="https://x.com/someone/status/2129320147798397082"),
                 "title is over 200 characters": record(title="x" * 201),
                 "extract holds only": record(extract={"quote": "words"}),
                 "extract.reason is over 120 characters": record(extract={"reason": "y" * 121}),
                 "launch_hint is an object": record(launch_hint={}),
                 "launch_hint.ll2 is a list": record(launch_hint={"ll2": LL2}),
                 "check is {state": record(check={"state": "true"})}
        for want, r in cases.items():
            got = reports.check_records([r])
            self.assertTrue(any(want in g for g in got), (want, got))
        self.assertTrue(any("id used twice" in g for g in reports.check_records([record(), record()])))
        self.assertEqual(reports.check_records([record()]), [])   # every other author kind keeps its link
        self.assertTrue(any("carries no url" in g for g in reports.check_records([record(author_kind="member")])))

    def test_add_refuses_a_whole_file_on_one_problem(self):
        with self.assertRaises(ValueError) as cm:
            reports.add(None, [record(), record(id="x:2", claim="rumour")], "run-1", "2026-12-10T00:00:00Z")
        self.assertIn("x:2: claim", str(cm.exception))

    def test_add_merges_by_id_and_keeps_the_earliest_first_seen(self):
        one = reports.add(None, [record(first_seen_utc="2026-12-05T21:05:00Z")], "run-1", "2026-12-10T00:00:00Z", "note")
        two = reports.add(one, [record(title="Acme confirms lift-off of Testsat-9"),
                                record(id="x:2129322881859604679", posted_utc="2026-12-05T21:11:50Z")],
                          "run-1", "2026-12-10T01:00:00Z")
        self.assertEqual((two["schema"], two["n"], two["source_note"]), ("reports/2", 2, "note"))
        first = two["reports"][0]
        self.assertEqual((first["title"], first["first_seen_utc"], first["retro"]),
                         ("Acme confirms lift-off of Testsat-9", "2026-12-05T21:05:00Z", False))

    def test_record_files_feed_the_log_and_the_change_log_fields(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "run-1.json").write_text(json.dumps(reports.add(None, [record()], "run-1", "t")), encoding="utf-8")
            (d / "bad.json").write_text(json.dumps({"reports": [record(id="x:9", claim="rumour"), "junk"]}),
                                        encoding="utf-8")
            (d / "broken.json").write_text("{", encoding="utf-8")
            got, problems = reports.from_files(d)
            self.assertEqual(([r["id"] for r in got], len(problems)), (["x:2129320147798397082"], 3))
            self.assertEqual(reports.from_files(d / "missing"), ([], []))
        doc = reports.log([], got, "2026-12-10T00:00:00Z")
        (r,) = doc["reports"]
        self.assertEqual((doc["schema"], doc["by_grade"]["A"], r["published_utc"], r["launch_hint"]["ll2"]),
                         ("reports/2", 1, "2026-12-05T21:00:58Z", [LL2]))
        self.assertFalse({"match", "level", "vehicle", "join", "named"} & set(r))

    def test_committed_record_files_pass_the_checks(self):
        folder = ROOT / reports.RECORDS_DIR
        for f in sorted(folder.glob("*.json")) if folder.is_dir() else []:
            rows = json.loads(f.read_text(encoding="utf-8"))["reports"]
            self.assertEqual(reports.check_records(rows), [], f.name)
            self.assertEqual(rows, [reports.normalize(r) for r in rows], f.name)


class TestCommands(unittest.TestCase):
    def setUp(self):
        self.mod = runpy.run_path(str(ROOT / "tools" / "launch.py"), run_name="social_test")

    def test_reports_add_writes_the_named_file(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            src = root / "run.json"
            src.write_text(json.dumps({"source_note": "made up", "reports": [record()]}), encoding="utf-8")
            st = self.mod["reports_add"](src, "run-1", root=root)
            self.assertEqual((st["file"], st["records"], st["added"]), ("history/reports/run-1.json", 1, 1))
            doc = json.loads((root / "history" / "reports" / "run-1.json").read_text(encoding="utf-8"))
            self.assertEqual((doc["run"], doc["source_note"], doc["reports"][0]["grade"]), ("run-1", "made up", "A"))
            self.assertEqual(self.mod["reports_add"](src, "run-1", root=root)["added"], 0)
            with self.assertRaises(ValueError):
                self.mod["reports_add"](src, "Bad Name", root=root)
            src.write_text(json.dumps([record(claim="rumour")]), encoding="utf-8")
            with self.assertRaises(ValueError):
                self.mod["reports_add"](src, "run-2", root=root)
            self.assertFalse((root / "history" / "reports" / "run-2.json").exists())

    def test_faa_reader_asks_for_each_day_and_each_plan_once(self):
        asked = []

        def getter(url, timeout=0):
            asked.append(url)
            if "adv_list" in url:
                return LIST.encode()
            n = url.rsplit("=", 1)[1]
            return PLAN.format(primary="12/03/26\t2016Z-2359Z" if n == "33" else "12/04/26\t2002Z-2345Z",
                               backup="12/05/26\t1948Z-2331Z").encode()

        res = self.mod["run_social"]("faa", [f"TESTSAT-9={LL2}"], "2026-12-02", "2026-12-02", getter=getter, pause=0,
                                     raw_dir=None)
        self.assertEqual(len(asked), 3)
        self.assertIn("date=2026-12-02", asked[0])
        self.assertEqual([r["claim"] for r in res["reports"]], ["announcement", "slip"])
        self.assertIn("2 plans read", res["source_note"])

    def test_agency_readers_make_one_request_each(self):
        for source, host in (("casc", "www.spacechina.com"), ("cnsa", "www.cnsa.gov.cn"), ("isro", "www.isro.gov.in")):
            asked = []
            res = self.mod["run_social"](source, [f"TESTSAT-9={LL2}"], getter=lambda u, timeout=0: asked.append(u) or b"",
                                         raw_dir=None)
            self.assertEqual(len(asked), 1)
            self.assertIn(host, asked[0])
            self.assertEqual(res["reports"], [])
            self.assertIn("0 items", res["source_note"])

    def test_when_makes_no_request(self):
        res = self.mod["run_social"]("when", [], urls=["https://x.com/a/status/2129320147798397082", "https://example.org"])
        self.assertEqual([p["posted_utc"] for p in res["posts"]], ["2026-12-05T21:00:58Z", None])


DID = "did:plc:aaaaaaaaaaaaaaaaaaaaaaaa"
OTHER = "did:plc:bbbbbbbbbbbbbbbbbbbbbbbb"
POST_TEXT = "Testsat-9 launched from Vandenberg at 2100 UTC on a Falcon 9, three payloads aboard, orbit to follow"


def bsky_page(cursor=None, created="2026-12-05T23:13:41.542Z", indexed="2026-12-05T23:13:42.003Z"):
    def item(did, rkey, text, created, indexed, reason=None, reply=False):
        rec = {"text": text, "createdAt": created, "langs": ["en"]}
        if reply:
            rec["reply"] = {"parent": {}}
        it = {"post": {"uri": f"at://{did}/app.bsky.feed.post/{rkey}", "indexedAt": indexed, "record": rec,
                       "author": {"did": did, "handle": "someone.example"}}}
        if reason:
            it["reason"] = {"$type": "app.bsky.feed.defs#reasonRepost", "indexedAt": indexed}
        return it
    return json.dumps({"cursor": cursor, "feed": [
        item(DID, "3n3xgmfky5k2g", POST_TEXT, created, indexed),
        item(OTHER, "3n3x7q2qxwc2o", "someone else's post", "2026-12-05T21:10:28.229Z", "2026-12-05T21:10:29Z", reason=True),
        item(DID, "3n3xgkmm35c2g", "a reply", "2026-12-05T23:12:41.809Z", "2026-12-05T23:12:42Z", reply=True),
        {"post": {"uri": "at://not-a-post", "record": {}}}]})


ACCOUNTS = {"w": {"did": DID, "publisher": "Test Watcher", "author_kind": "analyst", "watcher": "test-watcher"}}
REGISTER = {"watchers": {"test-watcher": {"name": "Test Watcher", "accounts": {"bluesky": {"did": DID}}}}}


def pick(**over):
    p = {"acct": "w", "rkey": "3n3xgmfky5k2g", "ll2": LL2, "claim": "outcome",
         "title": "Test Watcher lists the Testsat-9 launch at 21:00 UTC on 5 December",
         "extract": {"net_utc": "2026-12-05T21:00:00Z", "net_precision": "minute", "outcome": "launched"}}
    p.update(over)
    return p


class TestBluesky(unittest.TestCase):
    def test_feed_rows_keep_reposts_and_replies_apart(self):
        rows, cursor = social.bluesky_feed(bsky_page("c1"))
        self.assertEqual(cursor, "c1")
        self.assertEqual([(r["did"], r["repost"], r["reply"]) for r in rows],
                         [(DID, False, False), (OTHER, True, False), (DID, False, True)])
        self.assertEqual((rows[0]["created_utc"], rows[0]["indexed_utc"], rows[0]["lang"]),
                         ("2026-12-05T23:13:41Z", "2026-12-05T23:13:42Z", "en"))

    def test_a_pick_becomes_a_record_with_no_post_text(self):
        rows, _ = social.bluesky_feed(bsky_page())
        [r] = social.bluesky_records(rows, [pick()], ACCOUNTS)
        self.assertEqual((r["id"], r["url"], r["posted_utc"], r["time_basis"], r["watcher"]),
                         (f"bsky:{DID}/3n3xgmfky5k2g", f"https://bsky.app/profile/{DID}/post/3n3xgmfky5k2g",
                          "2026-12-05T23:13:41Z", "source", "test-watcher"))
        self.assertNotIn("Vandenberg", json.dumps(r))
        self.assertEqual(reports.check_records([reports.normalize(r)]), [])
        self.assertEqual(reports.normalize(r)["grade"], "C")

    def test_the_earlier_of_post_and_index_time(self):
        rows, _ = social.bluesky_feed(bsky_page(created="2026-12-05T23:14:00Z", indexed="2026-12-05T23:13:50Z"))
        self.assertEqual(social.bluesky_records(rows, [pick()], ACCOUNTS)[0]["posted_utc"], "2026-12-05T23:13:50Z")

    def test_picks_are_refused_and_named(self):
        rows, _ = social.bluesky_feed(bsky_page())
        for bad, why in ((pick(rkey="3n3x7q2qxwc2o"), "own post"), (pick(rkey="3n3xgkmm35c2g", acct="nobody"), "account"),
                         (pick(title="Says " + POST_TEXT[:45]), "repeats")):
            with self.assertRaises(ValueError) as e:
                social.bluesky_records(rows, [pick(), bad], ACCOUNTS)
            self.assertIn(why, str(e.exception))
        rows, _ = social.bluesky_feed(bsky_page(created="2026-12-05T20:00:00Z", indexed="2026-12-05T23:13:42Z"))
        with self.assertRaises(ValueError) as e:
            social.bluesky_records(rows, [pick()], ACCOUNTS)
        self.assertIn("over an hour apart", str(e.exception))

    def test_watcher_must_be_a_register_row_for_that_account(self):
        rows, _ = social.bluesky_feed(bsky_page())
        [r] = social.bluesky_records(rows, [pick()], ACCOUNTS)
        self.assertEqual(reports.watcher_problems([r], REGISTER), [])
        self.assertIn("not in", reports.watcher_problems([dict(r, watcher="nobody")], REGISTER)[0])
        self.assertIn("publisher", reports.watcher_problems([dict(r, publisher="Someone")], REGISTER)[0])
        self.assertIn("Bluesky account", reports.watcher_problems([dict(r, id=f"bsky:{OTHER}/x")], REGISTER)[0])
        self.assertIn("X account", reports.watcher_problems([dict(r, platform="x")], REGISTER)[0])
        self.assertIn("private member", " ".join(reports._problems(dict(r, author_kind="member"))))

    def test_committed_register_and_records_agree(self):
        reg = json.loads((ROOT / reports.WATCHERS_FILE).read_text(encoding="utf-8"))
        for key, w in reg["watchers"].items():
            self.assertRegex(key, r"^[a-z0-9-]+$")
            self.assertIn(w["author_kind"], ("analyst", "reporter", "outlet", "official"))
            self.assertRegex(w["accounts"]["bluesky"]["did"], r"^did:plc:[a-z2-7]{24}$")
            self.assertFalse("x" in w["accounts"] and not w["accounts"]["x"].get("verified"), key)
            self.assertIn(w["name"], (ROOT / "doctrine" / "method.md").read_text(encoding="utf-8"))
        rows, _ = reports.from_files(ROOT / reports.RECORDS_DIR)
        self.assertEqual(reports.watcher_problems(rows, reg), [])


class TestBlueskyCommand(unittest.TestCase):
    def setUp(self):
        self.mod = runpy.run_path(str(ROOT / "tools" / "launch.py"), run_name="social_test")

    def test_reads_back_to_a_day_before_the_oldest_pick_and_keeps_each_page(self):
        asked, slept = [], []

        def getter(url, timeout=0):
            asked.append(url)
            return bsky_page(None if "cursor=" in url else "c1").encode()

        with tempfile.TemporaryDirectory() as t:
            picks = Path(t) / "picks.json"
            picks.write_text(json.dumps({"accounts": ACCOUNTS, "picks": [pick()]}), encoding="utf-8")
            res = self.mod["run_bsky"](picks, Path(t) / "cache", getter=getter, pause=2.0, sleep=slept.append)
            self.assertEqual(len(asked), 2)
            self.assertTrue(asked[0].startswith(social.BSKY_FEED.format(actor="did%3Aplc%3A" + DID[8:])))
            self.assertIn("cursor=c1", asked[1])
            self.assertEqual(slept, [2.0, 2.0])
            self.assertEqual([r["watcher"] for r in res["reports"]], ["test-watcher"])
            self.mod["run_bsky"](picks, Path(t) / "cache", getter=getter, pause=2.0, sleep=slept.append)
            self.assertEqual(len(asked), 2)

    def test_reports_add_refuses_a_watcher_not_in_the_register(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "history").mkdir()
            (root / reports.WATCHERS_FILE).write_text(json.dumps(REGISTER), encoding="utf-8")
            rows, _ = social.bluesky_feed(bsky_page())
            recs = social.bluesky_records(rows, [pick()], ACCOUNTS)
            src = root / "run.json"
            src.write_text(json.dumps({"reports": recs}), encoding="utf-8")
            self.assertEqual(self.mod["reports_add"](src, "w-1", root=root)["records"], 1)
            src.write_text(json.dumps({"reports": [dict(recs[0], watcher="nobody")]}), encoding="utf-8")
            with self.assertRaises(ValueError):
                self.mod["reports_add"](src, "w-2", root=root)
            self.assertFalse((root / "history" / "reports" / "w-2.json").exists())


if __name__ == "__main__":
    unittest.main()
