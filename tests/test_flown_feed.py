"""Flown launches in Launch's feed (launch-1.4, LA-PIR-4): one item per launch of a launch vehicle in the last 7 days,
from the History list's records, at the pad, with an id that survives GCAT listing a provisional launch."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from tic_doctrine import contract, registers  # noqa: E402
from launch import feed  # noqa: E402

NOW = "2026-12-09T23:32:12Z"
SNAP = {"generated_at": NOW, "lanes": {"orbit": {"status": "ok", "fetched_at": "2026-12-09T23:30:00Z"},
                                       "schedule": {"status": "ok", "fetched_at": "2026-12-09T23:31:00Z"}}}


def gcat(**kw):
    r = {"id": "gcat:2026-278", "status": "launched", "time": "2026-12-07T15:50:00Z", "time_basis": "time",
         "actor": "US", "label": "Falcon 9 FT5 · OneWeb L21", "vehicle": "Falcon 9", "gcat_vehicle": "Falcon 9 FT5",
         "payload": "OneWeb L21", "flight": "OneWeb L21", "pad": [-120.611, 34.632], "pad_basis": "ll2",
         "site": "Vandenberg", "orbit": "LEO", "kind": "Orbital", "outcome": "success",
         "payloads": {"count": 32, "names": ["OneWeb SL0000", "OneWeb SL1023"], "more": 30, "states": ["CA"]},
         "sources": ["gcat", "ll2"], "gcat": "2026-278", "ll2": "b0dc988c", "ll2_url": "https://ll.example/b0dc988c",
         "closures": [{"area": "navarea-xii-857-26", "level": "time and place"},
                      {"area": "navarea-xii-857-26", "level": "time and place"}]}
    r.update(kw)
    return r


def provisional(**kw):
    r = {"id": "ll2:b0dc988c", "status": "launched", "time": "2026-12-09T20:00:00Z", "time_basis": "net",
         "net_precision": "Minute", "actor": "US", "label": "Falcon 9 Block 5 | Starlink 12-3", "vehicle": "Falcon 9",
         "payload": "Starlink 12-3", "pad": [-80.577, 28.561], "pad_name": "Space Launch Complex 40",
         "site": "Cape Canaveral", "orbit": "LEO", "ll2_status": "Success", "kind": "Orbital", "sources": ["ll2"],
         "ll2": "b0dc988c", "ll2_url": "https://ll.example/b0dc988c", "provisional": True}
    r.update(kw)
    return r


def items(records):
    return {f["properties"]["id"]: f for f in feed.build_feed(SNAP, records)["features"]
            if f["properties"]["id"].startswith("launch:flown:")}


class FlownLaunches(unittest.TestCase):
    def test_a_flown_launch_is_an_item_at_the_pad(self):
        f = items([gcat()])["launch:flown:ll2:b0dc988c"]
        p = f["properties"]
        self.assertEqual(f["geometry"], {"type": "Point", "coordinates": [-120.611, 34.632]})
        self.assertEqual((p["kind"], p["tier"], p["requirement_ids"]), ("observation", "routine", ["LA-PIR-4"]))
        self.assertEqual(p["subject_id"], p["id"])
        self.assertEqual(p["event_start"], "2026-12-07T15:50:00Z")
        self.assertNotIn("event_time_precision", p)
        self.assertEqual((p["last_change"], p["last_change_at"]), ("new", "2026-12-07T15:50:00Z"))
        self.assertEqual(p["title"], "Launch: Falcon 9 FT5, OneWeb L21, from Vandenberg")
        self.assertIn("GCAT launch 2026-278", p["summary"])
        self.assertIn("32 payloads", p["summary"])
        self.assertIn("1 closure area with it (navarea-xii-857-26)", p["summary"])
        self.assertEqual(p["countries"], ["CA", "US"])
        self.assertEqual(p["precision_class"], "point")
        self.assertEqual(p["visual"]["url"], "https://launch.theintelligence.company/#history?sel=gcat%3A2026-278")
        self.assertEqual([s["id"] for s in p["sources"]], ["gcat-mcdowell", "ll2-thespacedevs"])
        self.assertEqual(p["sources"][0]["accessed_at"], "2026-12-09T23:30:00Z")
        m = p["measures"]
        self.assertEqual((m["gcat_tag"], m["ll2_id"], m["provisional"], m["outcome"]), ("2026-278", "b0dc988c", False, "success"))
        self.assertEqual(m["closure_areas"], ["navarea-xii-857-26"])

    def test_id_holds_when_gcat_lists_a_provisional_launch(self):
        before = items([provisional()])
        after = items([gcat()])
        self.assertEqual(list(before), list(after))
        p = before["launch:flown:ll2:b0dc988c"]["properties"]
        self.assertTrue(p["measures"]["provisional"])
        self.assertTrue(p["title"].endswith("(provisional)"))
        self.assertIn("GCAT has not listed it yet", p["summary"])
        self.assertEqual([s["id"] for s in p["sources"]], ["ll2-thespacedevs"])
        self.assertEqual(p["data_as_of"], "2026-12-09T23:31:00Z")

    def test_a_launch_without_ll2_is_keyed_by_gcat_tag(self):
        r = gcat(ll2=None, ll2_url=None, sources=["gcat"])
        self.assertEqual(list(items([r])), ["launch:flown:gcat:2026-278"])

    def test_only_launch_vehicles_in_the_last_seven_days(self):
        recs = [gcat(id="gcat:a", gcat="A", ll2=None, time="2026-12-02T23:33:00Z"),           # inside, just
                gcat(id="gcat:b", gcat="B", ll2=None, time="2026-12-02T23:31:00Z"),           # 7 days and a minute
                gcat(id="gcat:c", gcat="C", ll2=None, time="2026-12-10T00:00:00Z"),           # after the run
                gcat(id="gcat:d", gcat="D", ll2=None, kind="Missile test"),
                gcat(id="gcat:e", gcat="E", ll2=None, kind="Combat launch"),
                gcat(id="gcat:f", gcat="F", ll2=None, kind="Suborbital rocket"),
                gcat(id="gcat:g", gcat="G", ll2=None, status="upcoming"),
                gcat(id="hist:h", gcat=None, ll2=None),                                      # a charted event only
                gcat(id="gcat:i", gcat="I", ll2=None, time=None)]
        self.assertEqual(sorted(items(recs)), ["launch:flown:gcat:A", "launch:flown:gcat:F"])

    def test_newest_first(self):
        recs = [gcat(id="gcat:a", gcat="A", ll2=None, time="2026-12-04T00:00:00Z"),
                gcat(id="gcat:b", gcat="B", ll2=None, time="2026-12-08T00:00:00Z")]
        self.assertEqual(list(items(recs)), ["launch:flown:gcat:B", "launch:flown:gcat:A"])

    def test_date_only_or_uncertain_time_is_a_day(self):
        for r, words in ((gcat(time="2026-12-03T00:00:00Z", time_basis="date"), "on 2026-12-03 (time not known)"),
                         (gcat(time="2026-12-03T03:30:00Z", time_uncertain=True),
                          "on 2026-12-03 03:30 UTC (GCAT marks the time uncertain)")):
            p = items([r])["launch:flown:ll2:b0dc988c"]["properties"]
            self.assertEqual((p["event_start"], p["event_time_precision"]), ("2026-12-03T00:00:00Z", "day"))
            self.assertIn(words, p["summary"])

    def test_site_position_is_approximate_and_failure_is_named(self):
        p = items([gcat(pad_basis="site", outcome="failure")])["launch:flown:ll2:b0dc988c"]["properties"]
        self.assertEqual(p["precision_class"], "approximate")
        self.assertIn("site's, not the pad's own", p["summary"])
        self.assertTrue(p["title"].endswith("(failure)"))
        none = items([gcat(pad=None)])["launch:flown:ll2:b0dc988c"]
        self.assertIsNone(none["geometry"])
        self.assertEqual(none["properties"]["precision_class"], "none")

    def test_items_pass_the_contract(self):
        regs = registers.ids(ROOT / "doctrine")
        recs = [gcat(), provisional(id="ll2:x", ll2="x"), gcat(id="gcat:z", gcat="Z", ll2=None, pad=None, time_basis="date"),
                gcat(id="gcat:s", gcat="S", ll2=None, pad=[160.0, -50.0], pad_basis="region")]
        fs = items(recs)
        self.assertEqual(len(fs), 4)
        for fid, f in fs.items():
            errs = [m for s, sev, m in contract.check(f, regs) if sev == "error"]
            self.assertEqual(errs, [], fid)

    def test_without_records_the_feed_is_as_before(self):
        self.assertEqual(items(None), {})
        self.assertEqual(feed.build_feed(SNAP)["features"], [])


if __name__ == "__main__":
    unittest.main()
