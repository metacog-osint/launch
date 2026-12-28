"""The per-launch change log (launch/changelog.py): events from the kept stores, their order, and the review flags."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import changelog  # noqa: E402

L = "11111111-aaaa-bbbb-cccc-000000000001"
NOW = "2026-12-06T00:00:00Z"


def store(**over):
    rec = {"id": f"upcoming:ll2:{L}", "refs": {"ll2": L}, "first_seen": "2026-11-23T19:16:06Z",
           "name": "Falcon 9 | Test-1", "net": "2026-12-05T21:00:00Z", "net_precision": "Minute", "status": "Go",
           "location": "Vandenberg SFB, CA, USA",
           "by_source": {"ll2": {"first_seen": "2026-11-23T19:16:06Z", "last_seen": "2026-12-05T20:46:00Z", "listed": True},
                         "rll": {"first_seen": "2026-12-01T22:46:19Z", "last_seen": "2026-12-05T20:46:00Z", "listed": True}},
           "joins": [{"at": "2026-12-01T22:46:19Z", "joined": "upcoming:rll:1", "basis": "same place, NETs within 3 h"}],
           "changes": [
               {"at": "2026-11-30T19:46:10Z", "source": "ll2", "fields": {"status": ["TBC", "Go"], "status_name": ["a", "b"]}},
               {"at": "2026-12-01T01:54:21Z", "source": "ll2",
                "fields": {"net": ["2026-12-02T20:30:00Z", "2026-12-03T20:16:00Z"],
                           "window_start": ["2026-12-02T20:30:00Z", "2026-12-03T20:16:00Z"]}},
               {"at": "2026-12-01T23:46:15Z", "source": "ll2", "fields": {"net": ["2026-12-03T20:16:00Z", "2026-12-05T21:00:00Z"]}},
               {"at": "2026-12-02T00:46:18Z", "source": "rll", "fields": {"net": ["2026-12-03T20:16:00Z", "2026-12-05T21:00:00Z"]}},
               {"at": "2026-12-03T00:00:00Z", "source": "ll2", "fields": {"mission": ["Test?", "Test-1"]}}]}
    rec.update(over)
    return {"records": [rec]}


LL2 = {"launches": [{"id": L, "name": "Falcon 9 | Test-1", "net": "2026-12-05T21:00:00Z", "status": "Success",
                     "status_name": "Launch Successful", "location": "Vandenberg SFB, CA, USA"}],
       "changes": [{"at": "2026-12-05T23:46:22Z", "id": L, "fields": {"status": ["In Flight", "Success"]}}]}
LEDGER = {"closures": [
    {"ll2": L, "area": "B4981/26", "source": "faa-nms", "level": "time and place", "distance_nm": 336, "azimuth": 170,
     "window": ["2026-12-02T20:30:00Z", "2026-12-02T22:49:00Z"], "recorded": "2026-11-25T22:25:42Z"},
    {"ll2": L, "area": "A1538/26 NTTT area 2", "source": "faa-nms", "level": "time and place", "distance_nm": 4100,
     "azimuth": 200, "window": ["2026-12-02T22:17:00Z", "2026-12-03T00:31:00Z"], "recorded": "2026-12-01T01:54:12Z"},
    {"ll2": L, "area": "navarea-xii-847-26", "source": "cordon-navwarn", "level": "time and place", "distance_nm": 12,
     "azimuth": 180, "window": ["2026-12-02T20:30:00Z", "2026-12-02T23:31:00Z"], "recorded": "2026-11-27T16:56:16Z"}]}
NMS = {"notices": [
    {"number": "B4981/26", "fir": None, "issued": "2026-11-25T21:11:00.000Z", "first_seen": "2026-11-25T22:25:42Z",
     "issuing_state": "MX", "type": "new", "start": "2026-12-02T20:30:00Z", "end": "2026-12-08T22:49:00Z"},
    {"number": "A1538/26", "fir": "NTTT", "issued": "2026-11-25T21:55:00.000Z", "first_seen": "2026-11-25T22:25:42Z",
     "issuing_state": "PF", "type": "replace", "refers_to": "A1517/26", "start": "2026-12-02T22:17:00Z",
     "end": "2026-12-09T00:31:00Z"}]}
REPORTS = {"reports": [
    {"id": "snapi:1", "kind": "news", "publisher": "SpaceNews", "title": "Test-1 slips", "url": "https://example.org/a",
     "grade": "B", "published_utc": "2026-12-01T03:00:00Z", "first_seen_utc": "2026-12-01T07:00:00Z",
     "launch_hint": {"ll2": [L]}},
    {"id": "nsf:1", "kind": "forum", "grade": "C", "retro": True, "published_utc": None, "first_seen_utc": None,
     "launch_hint": {"ll2": [L]}}]}


class ChangeLog(unittest.TestCase):
    def build(self, **over):
        return changelog.build(over.get("store", store()), over.get("ll2", LL2), over.get("ledger", LEDGER), NMS,
                               REPORTS, over.get("areas"), NOW, over.get("extra"))

    def one(self, **over):
        return self.build(**over)["launches"][0]

    def test_events_in_order_with_their_kinds(self):
        e = self.one()
        ats = [x["at"] for x in e["events"]]
        self.assertEqual(ats, sorted(ats))
        kinds = [x["kind"] for x in e["events"]]
        for k in ("listed", "joined", "net", "status", "detail", "notice", "report", "flown"):
            self.assertIn(k, kinds)
        self.assertEqual((e["flown"], e["ll2"], e["status"]), (True, L, "Success"))

    def test_a_slip_two_sources_show_is_one_event(self):
        nets = [x for x in self.one()["events"] if x["kind"] == "net"]
        self.assertEqual(len(nets), 2)
        self.assertEqual((nets[0]["shift_h"], nets[1]["sources"]), (23.8, ["ll2", "rll"]))
        s = self.one()["summary"]
        self.assertEqual((s["net_moves"], s["slips"], s["net_shift_h"]), (2, 2, 72.5))
        self.assertIn("slipped 2 times, +72.5 h in all", self.one()["review"])

    def test_notice_takes_its_issue_time_and_its_place_in_order(self):
        n = {x["number"]: x for x in self.one()["events"] if x["kind"] == "notice"}
        self.assertEqual((n["B4981/26"]["at"], n["B4981/26"]["at_basis"]), ("2026-11-25T21:11:00Z", "issued"))
        self.assertEqual(n["B4981/26"]["tied"], "2026-11-25T22:25:42Z")
        self.assertEqual(n["B4981/26"]["areas"][0]["order"], 1)
        far = n["A1538/26 NTTT"]
        self.assertEqual((far["replaces"], far["issuing_state"], far["areas"][0]["order"], far["areas"][0]["of"]),
                         ("A1517/26", "PF", 2, 2))
        # An NGA warning's issue time is known only while it is live; the pad's own area is not ranked.
        nga = n["navarea-xii-847-26"]
        self.assertEqual((nga["at_basis"], nga["at"]), ("first tied", "2026-11-27T16:56:16Z"))
        self.assertNotIn("order", nga["areas"][0])
        live = [{"key": "navarea-xii-847-26", "broadcasts": [{"issued": "2026-11-26T04:07:00Z"}]}]
        nga = {x["number"]: x for x in self.one(areas=live)["events"] if x["kind"] == "notice"}["navarea-xii-847-26"]
        self.assertEqual((nga["at_basis"], nga["at"]), ("issued", "2026-11-26T04:07:00Z"))

    def test_areas_rank_outward_by_distance_band(self):
        """A notice reissued for the same area keeps its rank; areas at about one distance share one; one notice's
        parts at different distances take their own; a repeated window of one area is listed once."""
        c = lambda area, nm, rec="2026-11-26T00:00:00Z": {"ll2": L, "area": area, "source": "faa-nms", "level": "time and place",
                                                          "distance_nm": nm, "azimuth": 155, "recorded": rec,
                                                          "window": ["2026-12-02T20:30:00Z", "2026-12-02T22:49:00Z"]}
        led = {"closures": [c("B4981/26", 336), c("B5029/26", 336), c("nav-1", 65), c("nav-1", 287), c("nav-1", 360),
                            c("A1538/26 NTTT", 3807), c("A1563/26 NTTT", 3807), c("A1563/26 NTTT", 3807), c("pad", 12)]}
        n = {x["number"]: x for x in self.one(ledger=led)["events"] if x["kind"] == "notice"}
        rank = lambda num: [(a["distance_nm"], a.get("order"), a.get("of")) for a in n[num]["areas"]]
        self.assertEqual(rank("B4981/26"), [(336, 2, 4)])
        self.assertEqual(rank("B5029/26"), [(336, 2, 4)])
        self.assertEqual(rank("nav-1"), [(65, 1, 4), (287, 2, 4), (360, 3, 4)])   # 73 NM past 287
        self.assertEqual(rank("A1563/26 NTTT"), [(3807, 4, 4)])
        self.assertEqual(rank("pad"), [(12, None, None)])
        self.assertEqual(changelog.bands([12, 65, 100, 126, 3807]), {65: 1, 100: 1, 126: 2, 3807: 3})

    def test_report_keeps_both_times_and_an_undated_one_is_left_out(self):
        r = [x for x in self.one()["events"] if x["kind"] == "report"]
        self.assertEqual(len(r), 1)
        self.assertEqual((r[0]["at"], r[0]["seen"], r[0]["grade"]), ("2026-12-01T03:00:00Z", "2026-12-01T07:00:00Z", "B"))
        self.assertNotIn("watcher", r[0])
        w = changelog.report_events([dict(REPORTS["reports"][0], watcher="test-watcher")])
        self.assertEqual((w[0]["watcher"], w[0]["grade"]), ("test-watcher", "B"))

    def test_a_report_with_no_post_time_stands_at_its_earliest_capture_as_an_upper_bound(self):
        base = {"id": "x:1", "kind": "forum", "grade": "C", "title": "A title", "published_utc": None, "posted_utc": None,
                "first_seen_utc": None, "time_basis": "capture", "captured_utc": "2026-12-02T10:00:00Z"}
        e = changelog.report_events([base])[0]
        self.assertEqual((e["at"], e["at_basis"]), ("2026-12-02T10:00:00Z", "capture"))
        self.assertNotIn("seen", e)
        # Launch's own live read counts when it is the earlier of the two
        e = changelog.report_events([dict(base, first_seen_utc="2026-12-01T09:00:00Z")])[0]
        self.assertEqual((e["at"], e["at_basis"], e["seen"]), ("2026-12-01T09:00:00Z", "capture", "2026-12-01T09:00:00Z"))
        # a post time, where the source gives one, stands as before
        e = changelog.report_events([dict(base, time_basis="source", published_utc="2026-12-01T03:00:00Z")])[0]
        self.assertEqual(e["at"], "2026-12-01T03:00:00Z")
        self.assertNotIn("at_basis", e)
        # capture basis with no capture and no read: still left out
        self.assertEqual(changelog.report_events([dict(base, captured_utc=None)]), [])

    def test_a_forum_record_tied_by_its_gcat_tag_stands_in_that_launch_log_with_its_claim_and_facts(self):
        f = {"id": "nsfw:1@2", "kind": "forum", "publisher": "A forum", "grade": "C", "title": "Test-1 : NET 5 December",
             "url": "https://example.org/t", "claim": "slip", "time_basis": "source", "published_utc": "2026-11-30T10:00:00Z",
             "first_seen_utc": None, "retro": True, "via": "archive", "launch_hint": {"gcat": "2026-900"},
             "extract": {"net_utc": "2026-12-05T00:00:00Z", "net_precision": "day", "reason_kind": "weather",
                         "notices": ["A1/26"]}}
        rep = {"reports": REPORTS["reports"] + [f, {**f, "id": "nsfw:1@3", "launch_hint": {"gcat": "2026-901"}}]}
        tags = changelog.gcat_ll2({"launches": [{"ll2": L, "record": "gcat:2026-900"}, {"ll2": "x", "record": "hist:9"}]},
                                  [{"id": "gcat:2026-902", "ll2": "y"}, {"id": "gcat:2026-903", "ll2": None}])
        self.assertEqual(tags, {"2026-900": L, "2026-902": "y"})
        doc = changelog.build(store(), LL2, LEDGER, NMS, rep, None, NOW, None, tags)
        got = [x for e in doc["launches"] for x in e["events"] if x["kind"] == "report" and x.get("claim")]
        self.assertEqual(len(got), 1)          # the record whose tag no launch here carries is not placed
        self.assertEqual((got[0]["at"], got[0]["claim"], got[0]["retro"]), ("2026-11-30T10:00:00Z", "slip", True))
        self.assertEqual(got[0]["extracted"], {"notices": ["A1/26"], "new_net": "2026-12-05T00:00:00Z",
                                               "new_net_precision": "day", "reason": "weather"})
        # without the tags nothing changes: the record waits in the report log
        doc = changelog.build(store(), LL2, LEDGER, NMS, rep, None, NOW)
        self.assertFalse([x for e in doc["launches"] for x in e["events"] if x.get("claim")])
        b = changelog.report_events([{**f, "extract": {"backup_utc": "2026-12-06T01:00:00Z"}}])[0]
        self.assertEqual(b["extracted"], {"backup": "2026-12-06T01:00:00Z"})
        # a claim of "other", a reason not stated and an empty extract add nothing to the event
        e = changelog.report_events([{**f, "claim": "other", "extract": {"reason_kind": "not_stated"}, "via": None}])[0]
        self.assertFalse({"claim", "extracted", "retro"} & set(e))

    def test_an_unconfirmed_claim_is_marked_and_never_tied_to_what_its_post_did_not_name(self):
        c = {"id": "unconfirmed-2026-12-02:01", "kind": "social", "publisher": "X", "grade": "C", "title": "A post says so",
             "published_utc": "2026-12-01T05:00:00Z", "first_seen_utc": None, "check": {"state": "unconfirmed"}}
        rep = {"reports": REPORTS["reports"] + [
            {**c, "launch_hint": {"ll2": [L]}},
            {**c, "id": "unconfirmed-2026-12-02:02", "title": "A post guesses", "launch_hint": {"site": "Jiuquan"}}]}
        doc = changelog.build(store(), LL2, LEDGER, NMS, rep, None, NOW)
        r = [x for x in doc["launches"][0]["events"] if x["kind"] == "report"]
        self.assertEqual([(x["title"], x.get("unconfirmed"), x.get("url")) for x in r],
                         [("Test-1 slips", None, "https://example.org/a"), ("A post says so", True, None)])
        self.assertEqual([(x["title"], x["unconfirmed"]) for x in doc["unplaced"]], [("A post guesses", True)])
        self.assertNotIn("A post guesses", str(doc["launches"]))
        recent, older = changelog.split(doc)
        self.assertEqual((len(recent["unplaced"]), "unplaced" in older), (1, False))
        self.assertEqual(self.build()["unplaced"], [])

    def test_lead_times_run_to_the_launch(self):
        s = self.one()["summary"]
        self.assertEqual(s["first_notice"], "2026-11-25T21:11:00Z")
        self.assertEqual((s["lead_listed_h"], s["lead_notice_h"]), (289.7, 239.8))

    def test_a_launch_never_listed_beforehand_is_flagged(self):
        other = "22222222-aaaa-bbbb-cccc-000000000002"
        ll2 = {"launches": LL2["launches"] + [{"id": other, "name": "Unha | Test", "net": "2026-12-04T03:00:00Z",
                                                "status": "Failure", "status_name": "Launch Failure"}], "changes": []}
        doc = self.build(ll2=ll2)
        missed = next(x for x in doc["launches"] if x["id"] == f"ll2:{other}")
        self.assertEqual(missed["review"], ["flew with no listing read beforehand", "flew with no closure notice tied to it",
                                            "Launch Library 2 status: Launch Failure"])
        self.assertEqual(doc["review_counts"]["flew with no listing read beforehand"], 1)
        # Before the stores began, nothing can be said: such a launch has no entry.
        old = {"launches": [{"id": other, "name": "Old", "net": "2026-01-04T03:00:00Z", "status": "Success"}], "changes": []}
        self.assertEqual([x["id"] for x in self.build(ll2=old)["launches"]], [f"upcoming:ll2:{L}"])

    def test_listed_after_it_flew_is_flagged(self):
        late = store(first_seen="2026-12-05T23:00:00Z",
                     by_source={"ll2": {"first_seen": "2026-12-05T23:00:00Z", "listed": True}}, changes=[], joins=[])
        self.assertIn("flew with no listing read beforehand", self.one(store=late)["review"])

    def test_delisted_before_its_time(self):
        gone = store(by_source={"ll2": {"first_seen": "2026-11-23T19:16:06Z", "last_seen": "2026-12-01T00:00:00Z",
                                        "listed": False}})
        e = self.one(store=gone, ll2={"launches": [], "changes": []})
        self.assertIn("delisted", [x["kind"] for x in e["events"]])
        self.assertIn("a source stopped listing it before its scheduled time", e["review"])
        self.assertFalse(e["flown"])

    def test_handed_in_events_join_their_launch_and_sit_beside_a_move(self):
        extra = [{"source": "ll2-updates", "events": [
            {"ll2": L, "kind": "update", "at": "2026-12-01T02:30:00Z", "comment": "Delayed a day", "link": None},
            {"ll2": L, "kind": "notice-cancelled", "at": "2026-12-04T00:00:00Z", "number": "B4981/26", "by": "B5000/26",
             "at_basis": "issued", "source": "faa-nms"},
            {"ll2": L, "kind": "notice-expired", "at": "2026-12-04T06:00:00Z", "number": "A1538/26 NTTT",
             "at_basis": "first missing", "end": "2026-12-09T00:31:00Z"},
            {"ll2": L, "kind": "guess", "at": "2026-12-04T06:00:00Z"},
            {"ll2": L, "kind": "update"}]}]
        doc = self.build(extra=extra)
        e = doc["launches"][0]
        by = {x["kind"]: x for x in e["events"]}
        for k in ("update", "notice-cancelled", "notice-expired"):
            self.assertEqual(by[k]["lane"], "ll2-updates")
        self.assertEqual(doc["rejected"], 2)
        # Both moves are within 24 h of the update: shown beside it, not as its cause; the report too.
        self.assertEqual(by["update"]["near"], ["2026-12-01T01:54:21Z", "2026-12-01T23:46:15Z"])
        self.assertIn("near", by["report"])
        self.assertNotIn("cause", by["update"])

    def test_a_handed_in_notice_is_kept_unless_the_stores_hold_its_number(self):
        extra = [{"source": "retro-notices", "events": [
            {"ll2": L, "kind": "notice", "at": "2026-11-24T00:00:00Z", "at_basis": "issued", "retro": True,
             "number": "B4981/26", "source": "joey"},                       # the stores already hold it
            {"ll2": L, "kind": "notice", "at": "2026-11-24T01:00:00Z", "at_basis": "issued", "retro": True,
             "number": "HYDROPAC 4053/26", "source": "wayback", "link": "https://web.archive.org/x"},
            {"ll2": L, "kind": "notice", "at": "2026-11-24T02:00:00Z", "at_basis": "issued", "retro": True,
             "number": "HYDROPAC 4053/26", "source": "joey"}]}]            # a second copy of the one above
        doc = self.build(extra=extra)
        got = [x for x in doc["launches"][0]["events"] if x["kind"] == "notice" and x.get("retro")]
        self.assertEqual([(x["number"], x["source"]) for x in got], [("HYDROPAC 4053/26", "wayback")])
        self.assertEqual(doc["rejected"], 0)
        self.assertEqual(changelog._notice_key("A1538/26 NTTT"), "A1538/26")

    def test_a_backfilled_launch_before_the_stores_gets_an_entry(self):
        other = "33333333-aaaa-bbbb-cccc-000000000003"
        ll2 = {"launches": LL2["launches"] + [{"id": other, "name": "Old | Retro", "net": "2025-03-04T03:00:00Z",
                                                "status": "Success", "location": "Somewhere"}], "changes": []}
        extra = [{"source": "backfill", "events": [{"ll2": other, "kind": "update", "at": "2025-03-01T00:00:00Z",
                                                     "retro": True}]}]
        got = next(x for x in self.build(ll2=ll2, extra=extra)["launches"] if x["id"] == f"ll2:{other}")
        self.assertEqual((got["name"], got["net"], got["flown"]), ("Old | Retro", "2025-03-04T03:00:00Z", True))
        self.assertTrue(got["events"][0]["retro"])

    def test_split_keeps_older_flown_launches_apart(self):
        other = "33333333-aaaa-bbbb-cccc-000000000003"
        ll2 = {"launches": LL2["launches"] + [{"id": other, "name": "Old | Retro", "net": "2025-03-04T03:00:00Z",
                                                "status": "Success"}], "changes": []}
        extra = [{"source": "backfill", "events": [{"ll2": other, "kind": "update", "at": "2025-03-01T00:00:00Z",
                                                     "retro": True}]}]
        doc = self.build(ll2=ll2, extra=extra)
        recent, older = changelog.split(doc)
        self.assertEqual([e["id"] for e in recent["launches"]], [f"upcoming:ll2:{L}"])
        self.assertEqual([e["id"] for e in older["launches"]], [f"ll2:{other}"])
        self.assertEqual((recent["n"], recent["flown"], older["n"], older["flown"]), (1, 1, 1, 1))
        self.assertEqual((recent["older"], older["recent"], older["part"]), (changelog.OLDER_PATH, changelog.PATH, "older"))
        self.assertEqual(recent["since"], doc["since"])

    def test_with_stages_gives_a_likely_role_by_the_launch(self):
        calls = []
        def role(site, veh, nm, az):
            calls.append((site, veh, nm, az))
            return {"role": "first stage", "zone": 1, "of": 2, "basis": "3 launches"} if nm < 1000 else None
        out = changelog.with_stages(LEDGER["closures"], {L: {"site": "Vandenberg", "vehicle": "Falcon 9"}}.get, role)
        self.assertEqual([(c["area"], (c.get("stage") or {}).get("role")) for c in out],
                         [("B4981/26", "first stage"), ("A1538/26 NTTT area 2", None), ("navarea-xii-847-26", "first stage")])
        self.assertEqual(calls[0], ("Vandenberg", "Falcon 9", 336, 170))
        self.assertNotIn("stage", LEDGER["closures"][0])                      # the ledger itself is not changed
        n = {x["number"]: x for x in self.one(ledger={"closures": out})["events"] if x["kind"] == "notice"}
        self.assertEqual(n["B4981/26"]["areas"][0]["stage"]["zone"], 1)
        self.assertEqual(changelog.with_stages(LEDGER["closures"], lambda i: None, role), LEDGER["closures"])

    def test_areas_name_no_stage_until_the_closure_carries_one(self):
        n = [x for x in self.one()["events"] if x["kind"] == "notice"]
        self.assertFalse([a for x in n for a in x["areas"] if "stage" in a])
        staged = {"closures": [dict(LEDGER["closures"][0], stage="first stage")] + LEDGER["closures"][1:]}
        n = {x["number"]: x for x in self.one(ledger=staged)["events"] if x["kind"] == "notice"}
        self.assertEqual(n["B4981/26"]["areas"][0]["stage"], "first stage")

    def test_empty_stores(self):
        doc = changelog.build(None, None, None, None, None, None, NOW)
        self.assertEqual((doc["n"], doc["launches"], doc["since"]), (0, [], None))


def notice(num, at, span, areas=((300, 170),), **kw):
    return {"kind": "notice", "at": at, "tied": at, "number": num, "span": list(span),
            "areas": [{"area": num, "distance_nm": d, "azimuth": a} for d, a in areas], **kw}


NET = "2026-12-10T12:00:00Z"
SPAN = ("2026-12-10T11:30:00Z", "2026-12-10T14:00:00Z")


class Watch(unittest.TestCase):
    def test_the_published_log_carries_a_watch(self):
        doc = changelog.build(store(), LL2, LEDGER, NMS, REPORTS, None, NOW)
        self.assertEqual(doc["launches"][0]["watch"], [])

    def test_a_replaced_notice_says_whether_its_areas_moved(self):
        ev = [notice("A1/26", "2026-12-05T00:00:00Z", SPAN),
              notice("A2/26", "2026-12-07T00:00:00Z", SPAN, replaces="A1/26"),
              notice("A3/26", "2026-12-08T00:00:00Z", SPAN, areas=((300, 170), (600, 175)), replaces="A2/26"),
              notice("A4/26", "2026-12-09T00:00:00Z", SPAN, replaces="A0/26")]
        w = changelog.watch(ev, NET, "Minute", None)
        self.assertEqual([(x["number"], x["areas_changed"]) for x in w],
                         [("A2/26", False), ("A3/26", True), ("A4/26", None)])

    def test_older_than_the_watch_is_left_out(self):
        ev = [notice("A2/26", "2026-12-01T00:00:00Z", SPAN, replaces="A1/26")]
        self.assertEqual(changelog.watch(ev, NET, "Minute", None), [])

    def test_cancelled_and_expired(self):
        ev = [notice("A1/26 ZXXX", "2026-12-05T00:00:00Z", SPAN),
              {"kind": "notice-cancelled", "at": "2026-12-09T00:00:00Z", "number": "A1/26 ZXXX", "by": "A9/26"},
              {"kind": "notice-expired", "at": "2026-12-09T06:00:00Z", "number": "B1/26", "end": "2026-12-11T00:00:00Z"}]
        w = changelog.watch(ev, NET, "Minute", None)
        self.assertEqual([x["flag"] for x in w], ["notice-cancelled", "notice-expired"])

    def test_a_move_out_of_the_notices(self):
        ev = [notice("A1/26", "2026-12-05T00:00:00Z", SPAN),
              {"kind": "net", "at": "2026-12-09T03:00:00Z", "from": NET, "to": "2026-12-10T20:00:00Z", "shift_h": 8}]
        w = changelog.watch(ev, "2026-12-10T20:00:00Z", "Minute", None)
        self.assertEqual((w[0]["flag"], w[0]["at"]), ("net-outside", "2026-12-09T03:00:00Z"))
        w = changelog.watch(ev, "2026-12-12T12:00:00Z", "Minute", None)
        self.assertEqual(w[0]["flag"], "day-disagrees")
        self.assertEqual(changelog.watch(ev, "2026-12-10T20:00:00Z", "Day", None), [])
        self.assertEqual(changelog.watch(ev, "2026-12-10T11:00:00Z", "Minute", None), [])   # an hour early counts

    def test_the_flown_time_rules_and_a_notice_tied_after_it_is_not_read(self):
        ev = [notice("A1/26", "2026-12-11T00:00:00Z", SPAN)]
        self.assertEqual(changelog.watch(ev, NET, "Minute", {"net": "2026-12-10T12:05:00Z"}), [])
        ev = [notice("A1/26", "2026-12-05T00:00:00Z", SPAN)]
        self.assertEqual(changelog.watch(ev, NET, "Minute", {"net": "2026-12-10T16:00:00Z"})[0]["flag"], "net-outside")


if __name__ == "__main__":
    unittest.main()
