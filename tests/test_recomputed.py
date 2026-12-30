"""Published numbers that an independent rebuild found wrong on 29 Dec 2026, each as a fixture: a due-east path borrowed
from a geostationary launch, one launch listed twice, charted pads at the far end of the line drawn, path scores against
a heading no orbit has, medians of an even count, and areas counted as events."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from launch import catalog, notam, patterns, predictions as pr, rll  # noqa: E402

TNSC = {"code": "TNSC", "name": "Tanegashima", "gcat_name": "Tanegashima", "lat": 30.4, "lon": 130.97, "country": "J"}
TYSC = {"code": "TYSC", "name": "Taiyuan", "gcat_name": "Taiyuan", "lat": 38.85, "lon": 111.6, "country": "CN"}
SITES = {"TNSC": TNSC, "TYSC": TYSC}
NOW = "2026-12-29T12:00:00Z"


def gcat_rec(tag, time, vehicle, mission, category, inc):
    return {"id": "gcat:" + tag, "source": "gcat", "tag": tag, "time": time, "date": time[:10], "vehicle_raw": vehicle,
            "flight": mission, "mission": mission, "agency": "X", "country": "J", "outcome": "success", "kind": "orbital",
            "category": category, "site_code": "TNSC", "site": {k: TNSC[k] for k in ("lat", "lon", "country")} | {"name": "Tanegashima"},
            "pad_name": "", "payloads": {"count": 1, "names": [mission], "more": 0, "owners": [], "states": [], "op_orbits": []},
            "inc": inc, "updated": "2026-11-01T00:00:00Z"}


class BorrowedInclination(unittest.TestCase):
    """The H3 of 10 Jan 2027 is listed to LEO with a reconnaissance payload. The last military launch from Tanegashima
    was Kirameki 3, whose 0.04 deg is a geostationary satellite's final orbit; the one before was IGS R-8, 97.3 deg."""
    IGS = gcat_rec("2024-176", "2024-09-26T05:24:00Z", "H-IIA 202", "IGS R-8", "Sat LEO/S MIL-IMGR", 97.3)
    KIRAMEKI = gcat_rec("2024-198", "2024-11-04T06:48:00Z", "H3-22S", "Kirameki 3", "Sat GEO MIL-COM", 0.04)

    def path(self, orbit, *flown):
        up = {"id": "u1", "name": "H3-30 | IGS Optical Time Diversification 1", "net": "2027-01-10T23:00:00Z", "status": "Go",
              "vehicle": "H3-30", "mission": "IGS Optical Time Diversification 1", "orbit": orbit,
              "mission_type": "Government/Top Secret", "provider_countries": ["JP"],
              "location": "Tanegashima Space Center, Japan", "lat": 30.401, "lon": 130.977}
        ix = catalog.build_index({"events": []}, {"since": "2023-01-01", "sites": SITES, "launches": list(flown),
                                                 "closures": []}, [up], [], NOW)
        recs = {r["id"]: r for r in ix["records"]}
        self.assertEqual(recs["gcat:2024-198"]["orbit"], "GTO / GEO")
        return recs["ll2:u1"].get("path")

    def test_a_low_orbit_launch_borrows_no_geostationary_inclination(self):
        p = self.path("LEO", self.IGS, self.KIRAMEKI)
        self.assertIn("inclination 97.3", p["basis"])
        self.assertIn("neither a geostationary nor a deep-space orbit (2024-09-26", p["basis"])
        self.assertLess(abs(p["az"] - 180), 20)
        self.assertNotIn("due east", p["basis"])

    def test_with_only_a_geostationary_launch_to_borrow_from_there_is_no_borrowed_path(self):
        p = self.path("LEO", self.KIRAMEKI)
        self.assertNotIn("0.04", (p or {}).get("basis", ""))

    def test_a_listing_with_no_orbit_still_borrows_the_last_launch(self):
        self.assertIn("0.04", self.path("", self.IGS, self.KIRAMEKI)["basis"])


class SameVehicle(unittest.TestCase):
    def test_a_hyphen_between_letters_and_a_number_is_no_difference(self):
        for a, b in (("H-3", "H3-30"), ("H3", "H-3"), ("Soyuz-2.1b", "Soyuz 2.1b/Fregat"), ("LVM-3", "LVM3"), ("KZ-1A", "KZ1A")):
            self.assertTrue(rll.same_vehicle(a, b), (a, b))

    def test_other_vehicles_still_differ(self):
        for a, b in (("H-3", "H-IIA 202"), ("H3-22S", "H3-30"), ("Long March 6", "Long March 6A"), ("LM-3B", "LM-3C"),
                     ("Falcon 9", "Falcon Heavy"), ("H-3", "H-30")):
            self.assertFalse(rll.same_vehicle(a, b), (a, b))


def event(eid, pad, paths, centroids, label=None, time="2026-08-04T08:52:00Z"):
    return {"id": eid, "label": label or eid, "kind": "launch", "actor": "CN", "time": time, "time_basis": "time",
            "layer": "x", "pad": pad, "paths": paths, "notams": [],
            "areas": [{"ring": [c, c, c], "centroid": c, "azimuth": 1.0, "downrange_nm": 1.0, "inclination_est": 1.0}
                      for c in centroids]}


class ChartedPads(unittest.TestCase):
    HOME, FAR, AREA = [111.608, 38.8486], [112.7, 31.4], [112.4, 33.0]

    def check(self, e):
        self.assertEqual(e["pad"], self.HOME)
        self.assertLess(abs(e["areas"][0]["azimuth"] - 173.6), 1)
        self.assertLess(abs(e["areas"][0]["downrange_nm"] - 353), 5)
        self.assertLess(e["areas"][0]["inclination_est"], 100)

    def test_a_line_drawn_back_to_the_pad(self):
        e = event("a", self.FAR, [[self.FAR, self.HOME]], [self.AREA])
        self.assertEqual(catalog.charted_pads([e], SITES), 1)
        self.check(e)
        self.assertEqual(e["paths"], [[self.FAR, self.HOME]])   # the line stays as charted

    def test_a_second_leg_takes_the_pad_of_the_same_launch(self):
        e = event("a", self.FAR, [[self.FAR, [112.4, 17.4]]], [self.AREA])
        catalog.charted_pads([e, event("b", self.HOME, [[self.HOME, self.FAR]], [])], SITES)
        self.check(e)

    def test_an_event_of_unknown_kind_at_the_same_time_counts(self):
        e = event("a", self.FAR, [[self.FAR, [112.4, 17.4]]], [self.AREA])
        e["kind"] = "unknown"
        catalog.charted_pads([e, event("b", self.HOME, [[self.HOME, self.FAR]], [])], SITES)
        self.check(e)

    def test_a_reviewed_pad(self):
        e = event("a", self.FAR, [[self.FAR, [112.4, 17.4]]], [self.AREA], label="odd")
        catalog.charted_pads([e], SITES, [{"label": "odd", "pad": self.HOME}])
        self.check(e)

    def test_a_line_at_no_site_is_left(self):   # an air launch
        e = event("a", self.FAR, [[self.FAR, [112.4, 17.4]]], [self.AREA])
        self.assertEqual(catalog.charted_pads([e], SITES), 0)
        self.assertEqual((e["pad"], e["areas"][0]["azimuth"]), (self.FAR, 1.0))

    def test_the_published_file(self):
        """Every charted line that touches a launch site has its pad there, and each area's bearing runs from it."""
        read = lambda n: json.loads((ROOT / "history" / n).read_text(encoding="utf-8"))  # noqa: E731
        events, sites = read("history.json")["events"], read("ledger.json")["sites"]
        self.assertEqual(catalog.charted_pads(events, sites, read("chart_reviews.json")["pads"]), 0)
        for e in events:
            for a in e["areas"] if e.get("pad") else []:
                self.assertAlmostEqual(a["downrange_nm"], notam.haversine_nm(
                    e["pad"][1], e["pad"][0], a["centroid"][1], a["centroid"][0]), delta=0.2)


class NoFlownHeading(unittest.TestCase):
    """Kosmos-2626 (63.78 deg) against a path that ended at 82.4 N, and an Electron (40 deg) at 41.35 S: neither orbit
    reaches the latitude, so there is no flown heading to compare with."""
    def row(self, lat, inc):
        return pr.score_row("path", {"made": True, "value": 88.1, "at": [170.0, lat]}, {"inclination": (inc, "GCAT")})

    def test_no_heading_is_no_hit_and_no_miss(self):
        for lat, inc in ((82.446, 63.78), (-41.352, 40.0)):
            w = self.row(lat, inc)
            self.assertEqual((w["verdict"], w["actual"], w["error"]), ("no heading", None, None))
            self.assertIn("never reaches", w["why"])
        self.assertEqual(self.row(-39.9, 40.0)["verdict"], "hit")
        # Within a degree of its highest latitude the orbit turns, and its heading there is due east.
        self.assertEqual((self.row(-40.6, 40.0)["verdict"], self.row(-40.6, 40.0)["actual"]), ("hit", 90.0))
        self.assertEqual(self.row(38.85, 142.0)["actual"], 270.0)

    def test_the_count_leaves_it_out(self):
        doc = {"began": "2026-01-01T00:00:00Z", "launches": [
            {"id": f"ll2:{i}", "frozen": NOW, "read_at": "2026-12-01T00:00:00Z", "net": None, "pad": [177.9, -39.3], "label": i,
             "readings": {"path": {"made": True, "value": 88.1, "at": [170.0, lat], "predicted_at": "2026-12-01T00:00:00Z",
                                   "method": "launch-1.89"}}} for i, lat in (("a", -41.352), ("b", -39.9))]}
        recs = [{"id": f"gcat:{i}", "ll2": i, "status": "launched", "time": "2026-12-02T00:00:00Z", "kind": "Orbital", "inc": 40.0,
                 "label": i, "pad": [177.9, -39.3], "programmes": [], "sources": ["gcat", "ll2"]} for i in "ab"]
        p = {x["key"]: x for x in pr.score(doc, recs, [], {}, "x", NOW)["predictions"]}["path"]
        self.assertEqual((p["n"], p["hits"], p["misses"], p["open"], p["not_made"], p["no_heading"]), (1, 1, 0, 0, 0, 1))


class PatternCounts(unittest.TestCase):
    def test_medians_of_an_even_count(self):
        notams = [{"start": "2026-01-01T00:00:00Z", "end": e} for e in ("2026-01-01T00:30:00Z", "2026-01-12T00:00:00Z")]
        w = patterns.windows([{"layer": "x", "notams": notams}])["x"]
        self.assertEqual((w["median_h"], w["notams"]), (132.25, 2))
        e = event("a", [111.6, 38.8], [], [[112.4, 33.0], [112.5, 33.1]])
        e["areas"][0].update(azimuth=171.0, inclination_est=96.0)
        e["areas"][1].update(azimuth=172.0, inclination_est=97.0)
        self.assertEqual(patterns.corridors([e], [])[0]["bands"][0]["inclination_median"], 96.5)

    def test_the_country_column_counts_events(self):
        evs = [event(f"e{i}", None, [], [[100.05, 40.03], [100.1, 40.05]], time=f"2026-0{i + 1}-01T00:00:00Z") for i in range(3)]
        z = patterns.recurring(evs)[0]
        self.assertEqual((z["events"], z["actors"]), (3, {"CN": 3}))


if __name__ == "__main__":
    unittest.main()
