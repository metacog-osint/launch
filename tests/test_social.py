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
        self.assertEqual(social.weibo_time(5370569560427106), "2026-11-29T04:37:06Z")
        got = social.post_time("https://twitter.com/someone/status/2129320147798397082?s=20")
        self.assertEqual((got["platform"], got["id"], got["posted_utc"]),
                         ("x", "x:2129320147798397082", "2026-12-05T21:00:58Z"))
        self.assertEqual(social.post_time("https://m.weibo.cn/detail/5370569560427106")["posted_utc"],
                         "2026-11-29T04:37:06Z")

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

    def test_ties(self):
        self.assertEqual(social.parse_ties(["NROL-1 = abc", "B=def"]), {"NROL-1": "abc", "B": "def"})
        with self.assertRaises(ValueError):
            social.parse_ties(["no id"])


DID, OTHER = "did:plc:abcdefghijklmnopqrstuvwx", "did:plc:zyxwvutsrqponmlkjihgfedc"
OWN, LATE, SHARED, GONE = "3n3aaaaaaaa2a", "3n3bbbbbbbb2b", "3n3ccccccccc2", "3n3dddddddd2d"
SAID = "Liftoff of the Acme rocket with Testsat-9 from the north pad, right on time, into clear skies!"


def feed_item(rkey, created, indexed, text=SAID, did=DID, repost=False, reply=False, langs=("en",)):
    rec = {"$type": "app.bsky.feed.post", "text": text, "createdAt": created, "langs": list(langs)}
    if reply:
        rec["reply"] = {"parent": {"uri": "at://x"}, "root": {"uri": "at://x"}}
    item = {"post": {"uri": f"at://{did}/app.bsky.feed.post/{rkey}", "cid": "bafy", "indexedAt": indexed,
                     "author": {"did": did, "handle": "someone.example"}, "record": rec}}
    if repost:
        item["reason"] = {"$type": "app.bsky.feed.defs#reasonRepost", "indexedAt": indexed}
    return item


def feed(*items, cursor=None):
    return json.dumps({"feed": list(items), **({"cursor": cursor} if cursor else {})}).encode()


FEED = feed(feed_item(OWN, "2026-12-05T21:10:28.229Z", "2026-12-05T21:10:30.306Z"),
            feed_item(LATE, "2026-12-06T02:00:00+01:00", "2026-12-06T00:59:58.900Z", reply=True, langs=()),
            feed_item(SHARED, "2026-12-04T08:00:00.000Z", "2026-12-04T08:00:01.000Z", did=OTHER, repost=True),
            {"post": {"uri": "at://not-a-post"}}, "noise")


def pick(rkey=OWN, **over):
    p = {"rkey": rkey, "ll2": LL2, "claim": "outcome", "title": "Acme Launch reports Testsat-9 lifting off",
         "extract": {"outcome": "lift-off"}}
    p.update(over)
    return p


class TestBluesky(unittest.TestCase):
    def test_rows_take_the_earlier_of_the_posters_and_the_networks_time(self):
        rows = social.bluesky_feed(FEED)
        self.assertEqual([(r["rkey"], r["posted_utc"]) for r in rows],
                         [(OWN, "2026-12-05T21:10:28Z"), (LATE, "2026-12-06T00:59:58Z"), (SHARED, "2026-12-04T08:00:00Z")])
        self.assertEqual([(r["did"], r["repost"], r["reply"], r["lang"]) for r in rows],
                         [(DID, False, False, "en"), (DID, False, True, None), (OTHER, True, False, "en")])
        none = social.bluesky_feed(feed(feed_item(OWN, "yesterday", None)))
        self.assertIsNone(none[0]["posted_utc"])
        self.assertEqual(social.bluesky_feed(b"[]"), [])

    def test_link_carries_the_permanent_id_and_no_handle(self):
        link = social.bluesky_link(DID, OWN)
        self.assertEqual(link, f"https://bsky.app/profile/{DID}/post/{OWN}")
        self.assertEqual(social.post_time(link)["id"], f"bsky:{DID}/{OWN}")
        url = social.bluesky_feed_url(DID)
        self.assertTrue(url.startswith(social.BSKY_FEED + "?actor=" + DID))
        self.assertIn("limit=100", url)
        self.assertIn("filter=posts_and_author_threads", url)
        self.assertTrue(social.bluesky_feed_url("someone.example", "2026-12-01T00:00:00Z").endswith(
            "&cursor=2026-12-01T00%3A00%3A00Z"))

    def test_a_record_holds_the_picks_words_and_never_the_posts(self):
        chk = {"state": "confirmed", "by": "ll2", "at": "2026-12-05T21:30:00Z"}
        recs = social.bluesky_records(social.bluesky_feed(FEED), [pick(check=chk), pick(LATE, extract={})],
                                      "Acme Launch", "operator")
        r = recs[0]
        self.assertEqual((r["id"], r["kind"], r["platform"], r["via"], r["url"]),
                         (f"bsky:{DID}/{OWN}", "social", "bluesky", "api", social.bluesky_link(DID, OWN)))
        self.assertEqual((r["posted_utc"], r["posted_precision"], r["time_basis"], r["title_kind"], r["lang"]),
                         ("2026-12-05T21:10:28Z", "second", "source", "ours", "en"))
        self.assertEqual((r["launch_hint"], r["claim"], r["extract"], r["check"]),
                         ({"ll2": [LL2], "tie": "named"}, "outcome", {"outcome": "lift-off"}, chk))
        self.assertTrue({"extract", "check", "lang"}.isdisjoint(recs[1]))
        self.assertEqual(reports.check_records([reports.normalize(x, "run-1") for x in recs]), [])
        kept = json.dumps(recs)
        self.assertNotIn("Liftoff", kept)
        self.assertNotIn("someone.example", kept)
        self.assertNotIn("text", kept)

    def test_refusals_name_every_bad_pick_and_give_no_record(self):
        rows = social.bluesky_feed(FEED)
        with self.assertRaises(ValueError) as e:
            social.bluesky_records(rows, [pick(), pick(GONE), pick(SHARED),
                                          pick(LATE, title="Acme says: " + SAID[10:52].upper())], "Acme Launch", "operator")
        msg = str(e.exception)
        self.assertIn(f"{GONE}: not in the feed read", msg)
        self.assertIn(f"{SHARED}: a repost", msg)
        self.assertIn(f"{LATE}: the title repeats 40 or more characters", msg)
        self.assertNotIn(OWN, msg)
        # 39 shared characters pass; a pick with no launch, no title or no time does not
        self.assertEqual(len(social.bluesky_records(rows, [pick(title="Acme says: " + SAID[10:49])], "Acme", "operator")), 1)
        for bad in (pick(ll2=""), pick(title=" ")):
            with self.assertRaises(ValueError):
                social.bluesky_records(rows, [bad], "Acme Launch", "operator")
        with self.assertRaises(ValueError):
            social.bluesky_records(social.bluesky_feed(feed(feed_item(OWN, None, None))), [pick()], "Acme", "operator")
        with self.assertRaises(ValueError):
            social.bluesky_records(rows, [pick()], "A community", "member")

    def test_an_own_post_stands_when_the_account_also_reposted_it(self):
        both = feed(feed_item(OWN, "2026-12-05T21:10:28Z", "2026-12-05T21:10:30Z", repost=True),
                    feed_item(OWN, "2026-12-05T21:10:28Z", "2026-12-05T21:10:30Z"))
        self.assertEqual(len(social.bluesky_records(social.bluesky_feed(both), [pick()], "Acme Launch", "operator")), 1)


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
        self.assertEqual(reports.check_records([record(author_kind="member")]), [])   # the handle-free link is fine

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

    def test_bluesky_reader_makes_one_request_an_account(self):
        asked = []

        def getter(url, timeout=0):
            asked.append(url)
            if "cursor=" in url:
                return feed(feed_item(GONE, "2026-11-20T10:00:00Z", "2026-11-20T10:00:01Z"))
            return feed(*json.loads(FEED)["feed"][:2], cursor="2026-12-01T00:00:00Z")

        run = self.mod["run_social"]
        res = run("bsky", [], actor=DID, picks=[pick()], publisher="Acme Launch", author_kind="operator",
                  getter=getter, pause=0, raw_dir=None)
        self.assertEqual(len(asked), 1)
        self.assertIn("actor=" + DID, asked[0])
        self.assertEqual([r["id"] for r in res["reports"]], [f"bsky:{DID}/{OWN}"])
        self.assertIn("1 request, 2 posts read, 1 picked by hand", res["source_note"])
        with self.assertRaises(ValueError):       # an older post is not reached by the one request
            run("bsky", [], actor=DID, picks=[pick(GONE)], publisher="Acme Launch", author_kind="operator",
                getter=getter, pause=0, raw_dir=None)
        del asked[:]
        res = run("bsky", [], actor=DID, picks=[pick(GONE)], publisher="Acme Launch", author_kind="operator",
                  getter=getter, pause=0, raw_dir=None, pages=5)
        self.assertEqual(len(asked), 2)           # the second page has no cursor: the reading stops there
        self.assertEqual(res["reports"][0]["posted_utc"], "2026-11-20T10:00:00Z")
        with self.assertRaises(ValueError):       # a post by another account than the one asked for
            run("bsky", [], actor=OTHER, picks=[pick()], publisher="Acme Launch", author_kind="operator",
                getter=getter, pause=0, raw_dir=None)

    def test_when_makes_no_request(self):
        res = self.mod["run_social"]("when", [], urls=["https://x.com/a/status/2129320147798397082", "https://example.org"])
        self.assertEqual([p["posted_utc"] for p in res["posts"]], ["2026-12-05T21:00:58Z", None])


if __name__ == "__main__":
    unittest.main()
