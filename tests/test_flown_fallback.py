"""A path from flown history for a scheduled launch with nothing of its own to give a heading (catalog.fill_paths),
the reason when there is none, and how the page words both (site_src/livepaths.js, run in Node)."""
import json
import pathlib
import shutil
import subprocess
import unittest

from launch import catalog, misscause, predictions
from launch import programs as P

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
MAHIA, KOUROU, XICHANG, WENCHANG = [177.866, -39.261], [-52.775, 5.236], [102.029, 28.247], [110.951, 19.614]
NOW = "2026-12-19T06:00:00Z"


def flown(i, time, vehicle, pad, inc, site, actor="US", orbit="LEO", az=None, **kw):
    az = catalog.branches(pad[1], inc)[0][-1] if az is None else az
    return {"id": f"gcat:{i}", "status": "launched", "kind": P.ORBITAL, "time": time, "vehicle": vehicle, "pad": pad, "inc": inc,
            "site": site, "actor": actor, "orbit": orbit, "path": {"kind": "estimated", "az": az, "nm": 900, "basis": "b"}, **kw}


def listed(vehicle, pad, actor="US", orbit="LEO", **kw):
    return {"id": "ll2:x", "ll2": "x", "status": "upcoming", "kind": P.ORBITAL, "time": "2026-12-23T09:44:25Z", "vehicle": vehicle,
            "net_precision": "Second", "pad": pad, "actor": actor, "orbit": orbit, **kw}


class Fallback(unittest.TestCase):
    def fill(self, r, *past):
        self.counts = catalog.fill_paths([*past, r])
        return r.get("path")

    def test_the_vehicles_last_launch_comes_first(self):
        r = listed("Electron", MAHIA)
        p = self.fill(r, flown(1, "2025-01-01T00:00:00Z", "Electron", MAHIA, 45, "Mahia", az=70.0),
                      flown(2, "2026-01-01T00:00:00Z", "Electron", MAHIA, 42, "Mahia", az=106.6),
                      flown(3, "2026-02-01T00:00:00Z", "Other", MAHIA, 60, "Mahia", az=140.0),
                      flown(4, "2027-01-01T00:00:00Z", "Electron", MAHIA, 60, "Mahia", az=150.0))   # not flown yet then
        self.assertEqual((p["fallback"], p["borrowed"], p["az"], p["nm"]), ("vehicle", "gcat:2", 106.6, 1500))
        self.assertIn("1 of 2 Electron launches", p["basis"])
        self.assertIn("weak estimate", p["basis"])
        self.assertEqual(self.counts, {"vehicle": 1})

    def test_it_takes_over_from_the_charted_corridor_and_no_other_path(self):
        past = flown(1, "2025-12-23T00:00:00Z", "LM-12A", XICHANG, 69, "Xichang", "CN", az=157.3)
        corridor = {"kind": "estimated", "az": 192.5, "nm": 1500, "fallback": "corridor", "basis": "the site's most-used corridor"}
        self.assertEqual(self.fill(listed("LM-12A", XICHANG, "CN", path=dict(corridor)), past)["fallback"], "vehicle")
        p = self.fill(listed("LM-9", XICHANG, "CN", path=dict(corridor)), past)
        self.assertEqual((p["fallback"], p["az"]), ("corridor", 192.5))
        self.assertIn("weak estimate", p["basis"])
        own = {"kind": "estimated", "az": 90.0, "nm": 1500, "basis": "geostationary-bound: due east"}
        self.assertEqual(self.fill(listed("LM-12A", XICHANG, "CN", path=dict(own)), past), own)

    def test_a_listed_orbit_leaves_sun_synchronous_flights_out(self):
        smile = flown(1, "2026-05-19T00:00:00Z", "Vega C", KOUROU, 70.0, "Kourou", "IT", az=16.6)
        sentinel = flown(2, "2026-09-15T00:00:00Z", "Vega C", KOUROU, 98.64, "Kourou", "IT", "SSO / polar", az=347.7)
        p = self.fill(listed("Vega C", KOUROU, "IT"), smile, sentinel)
        self.assertEqual(p["borrowed"], "gcat:1")
        self.assertIn("sun-synchronous flights left out", p["basis"])
        self.assertEqual(self.fill(listed("Vega C", KOUROU, "IT", P.NOT_KNOWN), smile, sentinel)["borrowed"], "gcat:2")
        p = self.fill(listed("Vega C", KOUROU, "IT"), sentinel)   # nothing else has flown: they come back
        self.assertEqual(p["borrowed"], "gcat:2")
        self.assertNotIn("left out", p["basis"])

    def test_the_pads_most_common_bearing(self):
        past = [flown(i, f"202{i}-01-01T00:00:00Z", "Falcon 9", KOUROU, 52, "Kourou", az=az)
                for i, az in enumerate((40.0, 42.0, 130.0))]
        p = self.fill(listed("New One", KOUROU), *past)
        self.assertEqual((p["fallback"], p["borrowed"], p["az"]), ("site", "gcat:1", 42.0))
        self.assertIn("2 of 3 launches", p["basis"])
        self.assertIn("no New One has flown from it", p["basis"])

    def test_the_nearest_site_of_the_same_country(self):
        via = flown(1, "2016-01-01T00:00:00Z", "LM-3B", XICHANG, 43, "Xichang", "CN")
        via["path"] = {"kind": "estimated", "az": 120.0, "nm": 1600, "via": [[107.0, 25.0]], "basis": "b"}
        p = self.fill(listed("LM-7", WENCHANG, "CN"), via)
        self.assertEqual(p["fallback"], "nearby")
        self.assertNotIn("via", p)   # another pad's turn points mean nothing from this one
        self.assertAlmostEqual(p["az"], catalog._expected_az(via), delta=0.1)
        self.assertIn("nothing has flown to orbit from this pad", p["basis"])
        r = listed("LM-7", WENCHANG, "KR")
        self.assertIsNone(self.fill(r, via))
        self.assertIn("same country", r["path_why"])

    def test_geostationary_flights_and_paths_from_history_are_no_donors(self):
        gto = flown(1, "2025-01-01T00:00:00Z", "Vega C", KOUROU, 6, "Kourou", orbit="GTO / GEO", az=90.0)
        weak = flown(2, "2025-01-01T00:00:00Z", "Vega C", KOUROU, 6, "Kourou", az=90.0)
        weak["path"]["fallback"] = "site"
        self.assertIsNone(self.fill(listed("Vega C", KOUROU), gto, weak))

    def test_a_time_only_area_stays_off_the_path_and_is_named(self):
        live = {"closures": [{"area": "navarea-iv-2028-26", "role": "coincidence", "nm": 244, "azimuth": 49.9, "level": "time"},
                             {"area": "far", "role": "coincidence", "nm": 7000, "azimuth": 3.0, "level": "time"}]}
        past = flown(1, "2026-05-19T00:00:00Z", "Vega C", KOUROU, 70.0, "Kourou", az=16.6)
        p = self.fill(listed("Vega C", KOUROU, live=live), past)
        self.assertEqual(p["az"], 16.6)
        self.assertIn("navarea-iv-2028-26, 244 NM from the pad on 49.9", p["basis"])
        self.assertNotIn("far", p["basis"])
        live["closures"].append({"area": "G0423/26 SOOO", "role": "coincidence", "nm": 244, "azimuth": 49.9, "named": "VEGA"})
        self.assertIn("G0423/26 SOOO, 244 NM from the pad on 49.9°, names the vehicle",
                      self.fill(listed("Vega C", KOUROU, live=live), past)["basis"])
        self.assertNotIn("navarea", self.fill(listed("Vega C", KOUROU, live=live, net_precision="Month"), past)["basis"])

    def test_a_flown_launch_gcat_does_not_list_yet_keeps_its_path(self):
        past = flown(1, "2026-05-19T00:00:00Z", "Vega C", KOUROU, 70.0, "Kourou", az=16.6)
        self.assertTrue(self.fill(listed("Vega C", KOUROU) | {"status": "launched", "provisional": True}, past))
        self.assertIsNone(self.fill(listed("Vega C", KOUROU) | {"status": "launched"}, past))

    def test_both_spellings_of_vega_c(self):
        self.assertEqual([P.vehicle(v) for v in ("Vega-C", "Vega C", "VegaC", "Vega")], ["Vega C", "Vega C", "Vega C", "Vega"])


class EveryListing(unittest.TestCase):
    def test_every_scheduled_launch_has_a_path_or_a_reason(self):
        def u(i, vehicle, pad, orbit, country="US"):
            return {"id": i, "name": f"{vehicle} | Test", "net": "2026-12-31T00:00:00Z", "net_precision": "Year", "status": "TBD",
                    "provider_countries": [country], "vehicle": vehicle, "mission": "Test", "orbit": orbit, "pad": "Pad",
                    "location": "Somewhere", "lat": pad and pad[1], "lon": pad and pad[0]}
        ups = [u("leo", "Electron", MAHIA, "LEO"), u("gto", "Ariane 64", KOUROU, "GTO", "FR"), u("sso", "Vega-C", KOUROU, "SSO", "IT"),
               u("none", "Mir", [126.37, 33.22], None, "KR"), u("nopad", "Mir", None, "LEO", "KR"),
               u("sub", "New Shepard", [-104.76, 31.42], "Suborbital"), u("subnopad", "New Shepard", None, "Suborbital")]
        ix = catalog.build_index({"events": []}, {"since": "2023-01-01", "sites": {}, "launches": [], "closures": []}, ups, [], NOW)
        got = {r["ll2"]: r for r in ix["records"] if r["status"] == "upcoming"}
        self.assertEqual(len(got), len(ups))
        for i, r in got.items():
            self.assertTrue(bool(r.get("path")) != bool(r.get("path_why")), i)   # one, and not both
        self.assertEqual({i for i, r in got.items() if r.get("path")}, {"gto", "sso"})
        self.assertIn("suborbital", got["sub"]["path_why"])
        self.assertIn("no pad position", got["nopad"]["path_why"])
        self.assertEqual(ix["counts"]["paths"]["from_history"], {"none": 5})


class Scored(unittest.TestCase):
    def test_the_reading_says_it_is_from_past_flights(self):
        r = listed("Vega C", KOUROU)
        catalog.fill_paths([flown(1, "2026-05-19T00:00:00Z", "Vega C", KOUROU, 70.0, "Kourou", az=16.6), r])
        x = predictions._path(r)
        self.assertEqual((x["made"], x["fallback"], x["through_areas"]), (True, "vehicle", False))
        row = predictions.score_row("path", x, {"inclination": (40.0, "GCAT")})
        self.assertEqual((row["verdict"], row["fallback"]), ("miss", "vehicle"))
        misscause.attach([row], {"readings": {"path": x}}, r, {"path": "launch-1.44"})
        self.assertEqual(row["cause"]["id"], "past-flights")
        self.assertFalse(misscause.CAUSES["past-flights"][2])   # its misses are expected: they open no fault
        none = predictions._path({**listed("Mir", KOUROU), "path_why": "nothing to go on"})
        self.assertEqual((none["made"], none["why"]), (False, "nothing to go on"))


SCRIPT = """
import * as L from %s;
const up = { status: "upcoming", pad: [0, 0] }, path = { az: 155, nm: 1500, basis: "b" };
const live = { ...up, path, live: { closures: [{ i: 1, role: "path" }] } }, orbit = { ...up, path };
const weak = { ...up, path: { ...path, via: [[1, 1]], fallback: "vehicle" } }, none = { ...up, path_why: "no pad position is listed" };
const all = [live, orbit, weak, none, { ...orbit, status: "launched" }];
console.log(JSON.stringify({ est: all.map(L.hasEstimate), weak: all.map(L.isWeak), n: L.estimateRecords(all).length, text: all.slice(0, 4).map(L.pathText) }));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class Page(unittest.TestCase):
    def test_words_and_which_lines_are_drawn(self):
        src = SCRIPT % json.dumps((ROOT / "site_src" / "livepaths.js").as_uri())
        r = subprocess.run([NODE, "--input-type=module", "-e", src], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        self.assertEqual(o["est"], [False, True, True, False, False])
        self.assertEqual(o["weak"], [False, False, True, False, False])
        self.assertEqual(o["n"], 2)
        self.assertEqual(o["text"], [
            "Estimated: azimuth 155°, drawn 1,500 NM. Basis: b.",
            "Estimated, with no closure area on it: azimuth 155°, drawn 1,500 NM. Basis: b.",
            "Weak estimate, from past flights: through 1 point, then on 155°, drawn 1,500 NM. Basis: b.",
            "None: no pad position is listed."])


if __name__ == "__main__":
    unittest.main()
