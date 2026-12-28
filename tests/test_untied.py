"""launch/untied.py: the review of a launch that flew with no notice tied, and its cause on the scores. Offline."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import live, misscause as mc, notam, predictions as pr, untied as un  # noqa: E402

PAD = [40.45, 62.9273]   # Plesetsk, [lon, lat]
INC = 82.29
T = "2026-12-03T03:30:00Z"
NET = "2026-12-03T03:30:00Z"
AZ = live.launch_azimuths(PAD[1], INC)[0]   # the northbound launch azimuth


def ring(az=AZ, nm=200, r=20):
    la, lo = notam.destination(PAD[1], PAD[0], az, nm)
    return notam.circle_ring(la, lo, r)


def area(aid="Q2994/26 ULLL", start="2026-12-03T02:00:00Z", end="2026-12-03T05:00:00Z", **kw):
    return {"id": aid, "source": "faa-nms", "ring": ring(**{k: kw.pop(k) for k in ("az", "nm") if k in kw}),
            "windows": [{"start": start, "end": end}], **kw}


def launch(**kw):
    return {"id": "ll2:x", "label": "Soyuz-2-1B", "time": T, "pad": PAD, "inc": INC, "net": NET,
            "net_precision": "Hour", **kw}


def review(areas=(), dropped=None, corridors=(), **kw):
    return un.review(launch(**kw), list(areas), dropped, list(corridors), [], "2026-12-03T06:00:00Z")


class Causes(unittest.TestCase):
    def test_long_window(self):
        r = review([area(start="2026-12-02T21:00:00Z", end="2026-12-07T20:59:00Z")])
        self.assertEqual(r["cause"], "tie-window-long")
        self.assertEqual(r["inputs"]["kept"][0]["window_h"], 120.0)

    def test_read_after_liftoff(self):
        r = review([area(first_seen="2026-12-03T04:00:00Z")])
        self.assertEqual((r["cause"], r["inputs"]["kept"][0]["first_read"]), ("tie-read-late", "2026-12-03T04:00:00Z"))

    def test_off_live(self):
        self.assertEqual(review([area(off_live="missile firing")])["cause"], "tie-off-live")

    def test_listing_moved(self):
        r = review([area(start="2026-12-03T02:00:00Z", end="2026-12-03T05:00:00Z")], net="2026-12-04T03:30:00Z")
        self.assertEqual(r["cause"], "tie-listing-moved")

    def test_place_rule(self):
        # A pad whose charted bands rest on many events and lie elsewhere: the live place rule refuses the area.
        cor = {"pad": PAD, "bands": [{"from": 200, "to": 220, "downrange_nm": [100, 300]}], "events": 50}
        r = review([area()], corridors=[cor])
        self.assertEqual(r["cause"], "tie-place-rule")
        self.assertIn("azimuth bands", r["inputs"]["kept"][0]["place_rule"])

    def test_off_the_flown_orbit_is_no_fit(self):
        r = review([area(az=(AZ + 90) % 360, nm=600)])
        self.assertEqual((r["cause"], r["inputs"]["notices_in_time_within_nm"]), ("no-notice-found", 1))

    def test_outside_the_window_is_no_fit(self):
        self.assertEqual(review([area(start="2026-12-03T10:00:00Z", end="2026-12-03T12:00:00Z")])["cause"],
                         "no-notice-found")

    def test_dropped_by_the_filter(self):
        text = ("AIRSPACE CLSD WI AREA: 654800N0431000E-654500N0423000E-655500N0421300E-662300N0425500E-"
                "654800N0431000E")
        d = {"number": "Q1/26", "fir": "ULLL", "start": "2026-12-02T21:00:00Z", "end": "2026-12-03T06:00:00Z",
             "reason": "top under FL100", "text": text}
        r = review([], dropped=[d])
        self.assertEqual((r["cause"], r["inputs"]["dropped"][0]["reason"], r["inputs"]["dropped_read"]),
                         ("filter-dropped", "top under FL100", True))

    def test_a_standing_notice_is_no_fit(self):
        r = review([area(start="2026-11-20T06:12:00Z", end="2026-12-18T22:00:00Z")])
        self.assertEqual(r["cause"], "no-notice-found")
        d = {"number": "M1/26", "fir": None, "start": "2026-11-20T06:12:00Z", "end": "2026-12-18T22:00:00Z",
             "reason": "top under FL100",
             "text": "AIRSPACE CLSD WI AREA: 654800N0431000E-654500N0423000E-655500N0421300E-662300N0425500E-654800N0431000E"}
        self.assertEqual(review([], dropped=[d])["cause"], "no-notice-found")

    def test_never_listed(self):
        r = review([area()], net=None)
        self.assertEqual((r["cause"], r["inputs"]["kept"][0]["rule"]), ("never-listed", "never-listed"))

    def test_no_flown_inclination_needs_two_launches_at_it(self):
        at = lambda i: {"lat": PAD[1], "lon": PAD[0], "inc": i}
        one = un.review(launch(inc=None), [area()], None, [], [at(60), at(60), at(INC)], T)
        two = un.review(launch(inc=None), [area()], None, [], [at(60), at(60), at(INC), at(INC)], T)
        self.assertEqual((one["cause"], two["cause"]), ("no-notice-found", "tie-other"))


class Keeping(unittest.TestCase):
    def test_due(self):
        self.assertFalse(un.due(T, "2026-12-03T04:00:00Z", None))
        self.assertTrue(un.due(T, "2026-12-03T05:00:00Z", None))
        self.assertTrue(un.due(T, "2026-12-07T05:00:00Z", {"cause": "no-notice-found"}))   # made before VERSION
        self.assertTrue(un.due(T, "2026-12-07T05:00:00Z", None))
        self.assertTrue(un.due(T, "2026-12-07T05:00:00Z", {"cause": "filter-dropped", "version": un.VERSION - 1}))
        self.assertFalse(un.due(T, "2026-12-07T05:00:00Z", {"cause": "filter-dropped", "version": un.VERSION}))

    def test_a_later_review_that_finds_less_keeps_the_earlier(self):
        old = {"cause": "filter-dropped", "reviewed_at": "a"}
        new = {"cause": "no-notice-found", "reviewed_at": "b"}
        self.assertEqual(un.keep(old, new), {**old, "checked_again": "b"})
        self.assertEqual(un.keep(new, old), old)
        self.assertEqual(un.keep(old, {**new, "version": un.VERSION}), {**new, "version": un.VERSION})

    def test_ledger_areas_carry_first_seen(self):
        n = {"number": "Q2994/26", "fir": "ULLL", "start": "2026-12-02T21:00:00Z", "end": "2026-12-07T20:59:00Z",
             "rings": [ring()], "kept": "recurring-area", "first_seen": "2026-12-02T11:46:04Z", "text": "AIRSPACE CLSD"}
        a = un.ledger_areas({"notices": [n]}, pr._dt("2026-12-01T00:00:00Z"), pr._dt("2026-12-04T00:00:00Z"))
        self.assertEqual((len(a), a[0]["id"], a[0]["first_seen"]), (1, "Q2994/26 ULLL", "2026-12-02T11:46:04Z"))
        self.assertEqual(un.ledger_areas({"notices": [n]}, pr._dt("2026-12-09T00:00:00Z"),
                                         pr._dt("2026-12-10T00:00:00Z")), [])


class OnTheScores(unittest.TestCase):
    def test_record_carries_reviews_and_scores_name_the_cause(self):
        e = {"id": "ll2:x", "label": "Soyuz", "site": "Plesetsk", "pad": PAD, "net": NET, "net_precision": "Hour",
             "read_at": "2026-12-03T02:00:00Z", "frozen": "2026-12-03T04:00:00Z", "liftoff": T,
             "readings": {"notice_tie": {"made": False, "predicted_at": "2026-12-03T02:00:00Z", "method": pr.CHANGED["notice_tie"],
                                         "state": "unknown"}}}
        rv = {"id": "ll2:x", "label": "Soyuz", "liftoff": T, "reviewed_at": "2026-12-03T05:00:00Z",
              "cause": "tie-window-long", "inputs": {"kept": []}}
        doc = pr.update([{"launches": [e], "reviews": [rv], "began": "2026-11-20T00:00:00Z"}], [], {}, "2026-12-04T00:00:00Z")
        self.assertEqual(doc["reviews"], [rv])
        rec = {"id": "gcat:x", "ll2": "x", "status": "launched", "time": T, "pad": PAD, "site": "Plesetsk",
               "kind": "Orbital", "sources": ["gcat"]}
        sc = pr.score(doc, [rec], [], None, pr.CHANGED["notice_tie"], "2026-12-04T00:00:00Z")
        w = next(w for w in sc["launches"][0]["rows"] if w["key"] == "notice_tie")
        self.assertEqual((w["verdict"], w["cause"]["id"], w["cause"]["current"]), ("not made", "tie-window-long", True))
        tie = next(p for p in sc["predictions"] if p["key"] == "notice_tie")
        self.assertEqual(tie["untied"], {"tie-window-long": 1})
        self.assertIn("never-listed", {c["id"] for c in sc["causes"]})

    def test_two_current_reviews_with_one_rule_are_a_repeat(self):
        rows = lambda i: {"id": f"ll2:{i}", "label": str(i), "time": f"2026-12-0{i}T00:00:00Z", "rows": [
            {"key": "notice_tie", "cause": {"id": "tie-place-rule", "current": True}}]}
        rep = mc.repeats([rows(1), rows(2)])
        self.assertEqual([r["id"] for r in rep], ["miss:notice_tie:tie-place-rule"])
        none = [{**rows(i), "rows": [{"key": "notice_tie", "cause": {"id": "no-notice-found", "current": True}}]}
                for i in (1, 2)]
        self.assertEqual(mc.repeats(none), [])



def rec(t="2026-11-01T00:00:00Z", inc=INC, pad=PAD, **kw):
    return {"status": "launched", "time": t, "pad": pad, "inc": inc, **kw}


class Carriers(unittest.TestCase):
    def test_carrier_names(self):
        self.assertEqual([un.carrier("Q2994/26 ULLL"), un.carrier("B5396/26"), un.carrier("6/2870"),
                          un.carrier("navarea-xii-836-26"), un.carrier("HYDROPAC 190/22"),
                          un.carrier(None, fir="zlhw"), un.carrier("faa-tfr:2/2950", kind="faa-tfr"), un.carrier("x")],
                         ["ULLL", "FAA (US domestic)", "FAA TFR", "NAVAREA XII", "HYDROPAC", "ZLHW", "FAA TFR", None])

    def test_no_notice_names_where_one_would_be(self):
        recs = [rec(joey_notices=[{"fir": "ULLL"}], closures=[{"area": "navarea-iv-1-26"}]),
                rec(t="2026-11-10T00:00:00Z", closures=[{"area": "Q1/26 ULLL"}]),
                rec(t="2026-11-20T00:00:00Z", archive_notices=[{"kind": "nga", "id": "HYDROARC 5/26"}]),
                rec(t="2026-12-05T00:00:00Z", joey_notices=[{"fir": "UUUU"}]),          # after liftoff
                rec(pad=[60.0, 45.0], joey_notices=[{"fir": "UAAA"}])]                  # another site
        read = [area("Q7/26 ULLL", az=AZ + 90, nm=900), area("Q7/26 ULLL area 2", az=AZ + 90, nm=900)]
        r = un.review(launch(over=[[{"cc": "RU", "from": 0, "to": 900}]]), read, [], [], [],
                      "2026-12-03T06:00:00Z", records=recs)
        self.assertEqual(r["cause"], "no-notice-found")
        c = r["inputs"]["carriers"]
        self.assertEqual((c["launches"], c["same_orbit"]), (3, True))
        self.assertEqual(c["carriers"], [{"carrier": "ULLL", "launches": 2, "read_near": 1},
                                         {"carrier": "HYDROARC", "launches": 1, "read_near": None},
                                         {"carrier": "NAVAREA IV", "launches": 1, "read_near": None}])
        self.assertEqual(r["inputs"]["over"], ["RU"])

    def test_other_orbits_when_too_few_on_this_one(self):
        recs = [rec(inc=51.6, joey_notices=[{"fir": "UNKL"}]), rec(joey_notices=[{"fir": "ULLL"}])]
        c = un.review(launch(), [], [], [], [], "2026-12-03T06:00:00Z", records=recs)["inputs"]["carriers"]
        self.assertEqual((c["launches"], c["same_orbit"], c["carriers"][0]["read_near"]), (2, False, 0))

    def test_a_notice_found_names_no_carriers(self):
        r = un.review(launch(), [area()], [], [], [], "2026-12-03T06:00:00Z", records=[rec(joey_notices=[{"fir": "ULLL"}])])
        self.assertNotIn("carriers", r["inputs"])


class Doc(unittest.TestCase):
    def test_every_cause_is_described(self):
        text = (ROOT / "doctrine" / "predictions.md").read_text(encoding="utf-8")
        for c in un.CAUSES:
            self.assertIn(f"`{c}`", text)

if __name__ == "__main__":
    unittest.main()


class Heard(unittest.TestCase):
    STORE = {"records": [{"id": "upcoming:ll2:x", "refs": {"ll2": "x"}, "by_source": {
        "ll2": {"first_seen": "2026-12-02T20:46:15Z"}, "rll": {"first_seen": "2026-12-03T01:00:00Z"},
        "closure": {"first_seen": "2026-12-01T00:00:00Z"}}}]}
    REPORTS = {"reports": [
        {"publisher": "B", "grade": "C", "published_utc": "2026-12-03T09:45:56Z", "launch_hint": {"ll2": ["x"]}},
        {"publisher": "A", "grade": "B", "published_utc": "2026-12-02T17:55:17Z", "launch_hint": {"ll2": ["x"]}},
        {"publisher": "Z", "published_utc": "2026-12-01T00:00:00Z", "launch_hint": {"ll2": ["y"]}},
        {"publisher": "R", "first_seen_utc": None, "published_utc": None, "launch_hint": {"ll2": ["x"]}}]}

    def test_first_listing_and_report(self):
        h = un.heard(self.STORE, self.REPORTS, "x", T)
        self.assertEqual(h["first_listed"], {"source": "ll2", "at": "2026-12-02T20:46:15Z", "lead_h": 6.7})
        self.assertEqual([x["source"] for x in h["listings"]], ["ll2", "rll"])
        self.assertEqual(h["closure_row"]["lead_h"], 51.5)
        self.assertEqual((h["first_report"]["publisher"], h["first_report"]["lead_h"]), ("A", 9.6))
        self.assertEqual(h["reports_before"], 1)
        self.assertIsNone(un.heard(None, None, "x", T))
        self.assertIsNone(un.heard(self.STORE, self.REPORTS, None, T))

    def test_listed_before_liftoff_is_not_read(self):
        h = un.heard(self.STORE, self.REPORTS, "x", T)
        r = un.review(launch(net=None, net_precision=None, heard=h), [area()], [], [], [], T)
        self.assertEqual(r["cause"], "listed-not-read")
        self.assertEqual(r["inputs"]["heard"], h)

    def test_listed_only_after_liftoff_is_never_listed(self):
        late = {"records": [{"refs": {"ll2": "x"}, "by_source": {"ll2": {"first_seen": "2026-12-03T05:00:00Z"}}}]}
        h = un.heard(late, None, "x", T)
        self.assertEqual(h["first_listed"]["lead_h"], -1.5)
        r = un.review(launch(net=None, net_precision=None, heard=h), [area()], [], [], [], T)
        self.assertEqual(r["cause"], "never-listed")
        self.assertEqual(un.review(launch(net=None, net_precision=None), [], [], [], [], T)["cause"], "never-listed")

    def test_a_listed_launch_carries_no_heard(self):
        r = un.review(launch(heard={"first_listed": {"lead_h": 3}}), [area()], [], [], [], T)
        self.assertNotIn("heard", r["inputs"])


class BeforeRecord(unittest.TestCase):
    def test_a_kept_notice_with_no_rule_is_a_rule_changed_since(self):
        self.assertEqual(review([area()])["cause"], "tie-other")
        r = review([area()], before_record=True)
        self.assertEqual((r["cause"], r["inputs"]["before_record"]), ("tie-rules-changed", True))
        self.assertFalse(un.CAUSES["tie-rules-changed"][2])

    def test_other_causes_stand_before_the_record(self):
        self.assertEqual(review([area(off_live="missile firing")], before_record=True)["cause"], "tie-off-live")
        self.assertEqual(review([], before_record=True)["cause"], "no-notice-found")

    def test_listing_at_rebuilds_the_fields_held_at_liftoff(self):
        rec = {"by_source": {"ll2": {"first_seen": "2026-11-19T17:00:00Z",
                                     "fields": {"net": "2026-11-21T04:20:35Z", "net_precision": "Second",
                                                "status": "In Flight"}}},
               "changes": [{"at": "2026-11-20T05:00:00Z", "source": "ll2",
                            "fields": {"net": ["2026-11-20T04:32:00Z", "2026-11-21T02:32:00Z"],
                                       "net_precision": ["Second", "Minute"]}},
                           {"at": "2026-11-21T01:00:00Z", "source": "ll2",
                            "fields": {"net": ["2026-11-21T02:32:00Z", "2026-11-21T04:20:35Z"],
                                       "net_precision": ["Minute", "Second"]}},
                           {"at": "2026-11-21T04:44:00Z", "source": "ll2", "fields": {"status": ["Go", "In Flight"]}}]}
        t = pr._dt("2026-11-21T04:20:35Z")
        ls = pr.listing_at(rec, t)
        self.assertEqual((ls["fields"]["net"], ls["fields"]["status"], ls["read_at"], ls["since"]),
                         ("2026-11-21T04:20:35Z", "Go", "2026-11-21T01:00:00Z", "2026-11-19T17:00:00Z"))
        ls = pr.listing_at(rec, pr._dt("2026-11-20T12:00:00Z"))
        self.assertEqual((ls["fields"]["net"], ls["fields"]["net_precision"]), ("2026-11-21T02:32:00Z", "Minute"))
        self.assertIsNone(pr.listing_at(rec, pr._dt("2026-11-19T12:00:00Z")))

    def test_backfill_adds_untied_launches_before_the_record(self):
        def rec(lid, time, kind="Orbital"):
            return {"id": "gcat:" + lid, "ll2": lid, "status": "launched", "time": time, "kind": kind,
                    "label": lid, "site": "Vandenberg", "pad": [-120.6, 34.6]}
        records = [rec("a", "2026-11-21T04:20:00Z"), rec("b", "2026-11-22T12:00:00Z"),
                   rec("c", "2026-11-23T12:00:00Z"), rec("d", "2026-11-24T12:00:00Z", kind="Suborbital"),
                   rec("e", "2026-11-18T12:00:00Z"), rec("f", "2026-12-15T12:00:00Z"), rec("g", "2026-11-25T12:00:00Z")]
        flown = pr.flown_times(records, [])
        store = {"records": [{"refs": {"ll2": "a"}, "by_source": {"ll2": {
            "first_seen": "2026-11-19T17:00:00Z", "fields": {"net": "2026-11-21T04:20:00Z", "net_precision": "Minute"}}}}]}
        doc = {"launches": [{"id": "ll2:b"}]}
        closures = [{"ll2": "c", "recorded": "2026-11-20T00:00:00Z"}]
        out = pr.backfill(doc, store, closures, flown, records, "2026-12-14T16:00:00Z", "2026-12-17T00:00:00Z")
        self.assertEqual([e["id"] for e in out], ["ll2:a", "ll2:g"])
        a, g = out
        self.assertEqual((a["net"], a["net_precision"], a.get("unlisted"), a["readings"]["notice_tie"]["made"]),
                         ("2026-11-21T04:20:00Z", "Minute", None, False))
        self.assertTrue(g["unlisted"])
        self.assertEqual(list(a["readings"]), ["notice_tie"])

    def test_a_backfilled_launch_is_reviewed_and_scored(self):
        e = {"id": "ll2:x", "label": "Soyuz-2-1B", "site": "Plesetsk", "pad": PAD, "kind": "Orbital", "net": NET,
             "net_precision": "Hour", "read_at": "2026-12-02T00:00:00Z", "frozen": "2026-12-17T00:00:00Z",
             "liftoff": T, "readings": {"notice_tie": {"made": False, "predicted_at": "2026-12-02T00:00:00Z",
                                                      "since": "2026-12-01T00:00:00Z", "method": None,
                                                      "recovered": pr.BACKFILL_LISTED}}}
        records = [{"id": "gcat:x", "ll2": "x", "status": "launched", "time": T, "kind": "Orbital", "pad": PAD,
                    "inc": INC, "label": "Soyuz-2-1B", "site": "Plesetsk", "sources": ["gcat"]}]
        doc = {"began": "2026-12-14T00:00:00Z", "launches": [e]}
        doc = pr.review_untied(doc, records, [], {}, [area()], None, None, [], [], "2026-12-17T00:00:00Z")
        self.assertEqual(doc["reviews"][0]["cause"], "tie-rules-changed")
        sc = pr.score(doc, records, [], {}, "launch-1.31", "2026-12-17T00:00:00Z")
        row = sc["launches"][0]["rows"][0]
        self.assertEqual((row["key"], row["verdict"], row["cause"]["id"]), ("notice_tie", "not made", "tie-rules-changed"))
