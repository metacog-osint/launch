"""LL2's dated updates (launch/ll2updates.py), kept in the upcoming store (launch/schedule.py), and the change log's
backfill (launch/retro.py), offline, on made-up launches."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import ll2updates, retro, schedule  # noqa: E402

U1 = {"id": 11, "profile_image": "https://img.example/p.png", "comment": "Added launch per  NOTAMs.",
      "info_url": "https://forum.example.com/index.php?topic=1.msg2#msg2", "created_by": "some_editor",
      "created_on": "2026-12-01T10:00:00Z"}
U2 = {"id": 12, "comment": "Scrubbed due to weather.", "info_url": "https://x.com/someone/status/1",
      "created_by": "other_editor", "created_on": "2026-12-02T09:30:00Z"}


def raw_launch(lid="L1", net="2026-12-03T12:00:00Z", updates=(U1, U2), lat="28.5", lon="-80.6"):
    return {"id": lid, "name": "Rocket | Payload", "net": net, "status": {"abbrev": "Go"},
            "pad": {"name": "Pad 1", "latitude": lat, "longitude": lon, "location": {"name": "Cape"}},
            "updates": list(updates)}


class TestClean(unittest.TestCase):
    def test_keeps_time_comment_link_and_drops_the_editor(self):
        u = ll2updates.clean(U1)
        self.assertEqual(u, {"id": 11, "at": "2026-12-01T10:00:00Z", "comment": "Added launch per NOTAMs.",
                             "link": "https://forum.example.com/index.php?topic=1.msg2#msg2"})
        self.assertNotIn("some_editor", json.dumps(u))

    def test_social_post_keeps_its_host_only(self):
        u = ll2updates.clean(U2)
        self.assertEqual(u["via"], "x.com")
        self.assertNotIn("link", u)
        self.assertNotIn("someone", json.dumps(u))

    def test_long_comment_is_cut_and_bad_rows_dropped(self):
        u = ll2updates.clean({**U1, "comment": "x" * 500})
        self.assertEqual(len(u["comment"]), ll2updates.COMMENT_MAX)
        self.assertIsNone(ll2updates.clean({"id": 1}))
        self.assertEqual([u["id"] for u in ll2updates.from_raw({"updates": [U2, U1, {"x": 1}]})], [11, 12])


class TestMergeAndEvents(unittest.TestCase):
    def test_merge_keeps_first_seen_and_dropped_updates(self):
        a = ll2updates.merge([], ll2updates.from_raw({"updates": [U1]}), "2026-12-01T12:11:00Z")
        b = ll2updates.merge(a, ll2updates.from_raw({"updates": [{**U2}]}), "2026-12-02T12:11:00Z")
        self.assertEqual([(u["id"], u["seen"]) for u in b],
                         [(11, "2026-12-01T12:11:00Z"), (12, "2026-12-02T12:11:00Z")])

    def test_union_takes_the_earliest_seen(self):
        a = [{"id": 11, "at": "2026-12-01T10:00:00Z", "comment": "a", "seen": "2026-12-02T00:00:00Z"}]
        b = [{"id": 11, "at": "2026-12-01T10:00:00Z", "comment": "b", "seen": "2026-12-01T12:00:00Z"}]
        (u,) = ll2updates.union(a, b)
        self.assertEqual((u["seen"], u["comment"]), ("2026-12-01T12:00:00Z", "b"))

    def test_events_one_per_update_live_before_retro(self):
        store = ll2updates.merge([], ll2updates.from_raw({"updates": [U1]}), "2026-12-01T12:11:00Z")
        led = ll2updates.from_raw({"updates": [U1, U2]})
        old = [{"at": "2026-12-01T10:00:00Z", "kind": "update", "source": "ll2", "id": 11, "comment": "x",
                "retro": True},
               {"at": "2026-11-30T10:00:00Z", "kind": "update", "source": "ll2", "id": 10, "comment": "y",
                "retro": True},
               {"at": "2026-11-30T09:00:00Z", "kind": "notice", "number": "A1/26"}]
        ev = ll2updates.events(store, led, old)
        self.assertEqual([(e["id"], bool(e.get("retro")), e.get("seen")) for e in ev],
                         [(10, True, None), (11, False, "2026-12-01T12:11:00Z"), (12, False, None)])
        self.assertTrue(all(e["kind"] == "update" for e in ev))


class TestStore(unittest.TestCase):
    def test_ingest_keeps_updates_with_seen_and_union_merges_them(self):
        row = schedule.ll2_row(raw_launch(updates=(U1,)))
        self.assertEqual([u["id"] for u in row["updates"]], [11])
        st = schedule.empty()
        schedule.ingest(st, "ll2", [row], "2026-12-01T12:11:00Z", link_key="ll2_url")
        later = json.loads(json.dumps(st))
        schedule.ingest(later, "ll2", [schedule.ll2_row(raw_launch())], "2026-12-02T12:11:00Z", link_key="ll2_url")
        ups = later["records"][0]["by_source"]["ll2"]["updates"]
        self.assertEqual([(u["id"], u["seen"]) for u in ups],
                         [(11, "2026-12-01T12:11:00Z"), (12, "2026-12-02T12:11:00Z")])
        self.assertFalse(later["records"][0]["changes"])     # an update is not a field change
        # a stale copy that saw update 11 first still gives the earliest seen
        stale = json.loads(json.dumps(st))
        stale["records"][0]["by_source"]["ll2"]["updates"][0]["seen"] = "2026-11-30T00:00:00Z"
        merged = schedule.union(stale, later)
        ups = merged["records"][0]["by_source"]["ll2"]["updates"]
        self.assertEqual([(u["id"], u["seen"]) for u in ups],
                         [(11, "2026-11-30T00:00:00Z"), (12, "2026-12-02T12:11:00Z")])
        self.assertNotIn("updates", schedule.active(merged, schedule._dt("2026-12-02T13:00:00Z"))[0])


TEXT = ("HYDROPAC 899/2026 (NULL)\n231231Z MAR 26\nHYDROPAC 899/26.\nNORTH PACIFIC.\n"
        "1. HAZARDOUS OPERATIONS 270001Z TO 270400Z MAR\n2. CANCEL THIS MSG 270500Z MAR 26.")


class TestRetro(unittest.TestCase):
    def test_dtg_heading_a_warning_only(self):
        self.assertEqual(retro.dtg_headers(TEXT), [("HYDROPAC 899/26", "2026-03-23T12:31:00Z")])
        self.assertEqual(retro.dtg_headers("FM JRCC AUSTRALIA 050518Z JUL 26\nNAVAREA X 075/26\nCHART"),
                         [("NAVAREA X 075/26", "2026-07-05T05:18:00Z")])
        self.assertEqual(retro.dtg_headers("2. CANCEL THIS MSG 270001Z MAY 24."), [])

    def test_match_by_time_then_pad(self):
        recs = [{"id": "gcat:a", "time": "2026-03-27T11:05:00Z", "pad": [-80.6, 28.5], "status": "launched"},
                {"id": "gcat:b", "time": "2026-03-27T11:00:00Z", "pad": [100.3, 41.1], "status": "launched"},
                {"id": "hist:n", "time": "2026-03-27T11:00:00Z", "pad": None, "status": "notice"}]
        ls = retro.ll2_launches([raw_launch(net="2026-03-27T11:00:00Z")])
        self.assertEqual(retro.match(ls, recs)["L1"]["id"], "gcat:a")   # the nearer pad, not the nearer time
        far = retro.ll2_launches([raw_launch(net="2026-03-27T13:00:00Z")])
        self.assertEqual(retro.match(far, recs), {})

    def test_notice_events_earliest_issue_per_number(self):
        rec = {"id": "gcat:a", "chart": ["hist:x"],
               "joey_notices": [{"number": "A1/26", "fir": "ZBPE", "issuing_state": "CN", "created": "2026-03-20T01:00:00Z",
                                 "start": "2026-03-27T10:00:00Z", "end": "2026-03-27T12:00:00Z"},
                                {"number": "A2/26", "created": None}],
               "archive_notices": [{"kind": "faa-tfr", "id": "faa-tfr:6/1", "number": "6/1",
                                    "source": "https://web.archive.org/web/1/x"},
                                   {"kind": "nga", "id": "HYDROPAC 899/26", "issued": "2026-03-24T00:00:00Z"}]}
        ev = retro.notice_events(rec, {"faa-tfr:6/1": "2026-03-25T08:00:00Z"}, {"hist:x": [TEXT]})
        got = [(e["number"], e["source"], e["at"]) for e in ev]
        self.assertEqual(got, [("A1/26", "joey", "2026-03-20T01:00:00Z"),
                               ("HYDROPAC 899/26", "chart", "2026-03-23T12:31:00Z"),
                               ("6/1", "wayback", "2026-03-25T08:00:00Z")])
        self.assertTrue(all(e["retro"] and e["at_basis"] == "issued" and e["kind"] == "notice" for e in ev))

    def test_build_coverage_and_until(self):
        rows = [raw_launch("L1", "2026-03-27T11:00:00Z"),
                raw_launch("L2", "2026-11-20T11:00:00Z", updates=()),
                raw_launch("L3", "2026-12-01T11:00:00Z")]
        recs = [{"id": "gcat:a", "time": "2026-03-27T11:00:00Z", "pad": [-80.6, 28.5], "status": "launched",
                 "joey_notices": [{"number": "A1/26", "created": "2026-03-20T01:00:00Z"}]},
                {"id": "gcat:c", "time": "2026-12-01T11:00:00Z", "pad": [-80.6, 28.5], "status": "launched",
                 "joey_notices": [{"number": "A9/26", "created": "2026-11-28T01:00:00Z"}]}]
        doc = retro.build(rows, recs, {}, [], "2026-12-10T23:40:00Z", "2026-12-10T23:50:00Z")
        cov = doc["coverage"]
        self.assertEqual((cov["launches"], cov["before_until"], cov["notice_issue_time"], cov["by_source"]["joey"]),
                         (3, 1, 1, 1))
        by = retro.by_ll2(doc)
        self.assertEqual(sorted(by), ["L1", "L3"])            # L2 has no event
        self.assertFalse([e for e in by["L3"]["events"] if e["kind"] == "notice"])   # after UNTIL: the stores'
        self.assertEqual(by["L1"]["record"], "gcat:a")
        self.assertNotIn("some_editor", json.dumps(doc))


class TestHandedIn(unittest.TestCase):
    def test_one_event_per_update_across_store_ledger_and_backfill(self):
        st = schedule.empty()
        schedule.ingest(st, "ll2", [schedule.ll2_row(raw_launch(updates=(U1,)))], "2026-12-01T12:11:00Z")
        led = {"launches": [{"id": "L1", "updates": ll2updates.from_raw({"updates": [U1, U2]})},
                            {"id": "L9", "updates": []}]}
        rows = [raw_launch("L1", "2026-03-27T11:00:00Z", updates=(U1, {**U2, "id": 13})),
                raw_launch("L0", "2026-03-20T11:00:00Z")]
        recs = [{"id": "gcat:a", "time": "2026-03-27T11:00:00Z", "pad": [-80.6, 28.5], "status": "launched",
                 "joey_notices": [{"number": "A1/26", "created": "2026-03-20T01:00:00Z"}]}]
        rdoc = retro.build(rows, recs, {}, [], None, "2026-12-10T23:50:00Z")
        doc = ll2updates.handed_in(st, led, rdoc, "2026-12-10T23:55:00Z")
        got = sorted((e["ll2"], e["id"], bool(e.get("retro")), e.get("seen")) for e in doc["events"])
        self.assertEqual(got, [("L0", 11, True, None), ("L0", 12, True, None),
                               ("L1", 11, False, "2026-12-01T12:11:00Z"), ("L1", 12, False, None),
                               ("L1", 13, True, None)])
        self.assertTrue(all(e["kind"] == "update" and e["at"] for e in doc["events"]))
        self.assertEqual((doc["launches"], doc["n"]), (2, 5))
        nf = retro.notices_file(rdoc)
        self.assertEqual([(e["ll2"], e["kind"], e["number"]) for e in nf["events"]], [("L1", "notice", "A1/26")])


if __name__ == "__main__":
    unittest.main()
