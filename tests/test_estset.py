"""Estimated element sets (launch/estset.py). Offline."""
import importlib.util
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from datetime import datetime, timedelta, timezone

from launch import estset, nodetime as nt

PAD = [111.608, 38.849]
ROW = {"launch": "u1", "launch_name": "x", "liftoff_median": "2026-12-11T03:12:00Z", "inclination": 97.5,
       "branch": "south", "corridor": "SSO south", "node_band": [54.5, 55.16], "area": "A", "bearing_area": "B",
       "calibration": {"site": "Taiyuan", "count": 5}, "timing": {"launches": 19, "median_min": 9.0}}


class EstSet(unittest.TestCase):
    def test_altitude_table(self):
        recs = [{"kind": "Orbital", "outcome": "success", "site": "Taiyuan", "inc": 97.4, "orbit_km": [490 + i, 510 + i],
                 "orbit": "SSO / polar"}
                for i in range(5)]
        self.assertEqual(estset.altitude_table(recs)["Taiyuan|SSO"]["km"], 502)
        self.assertEqual(estset.altitude_table(recs[:4]), {})

    def test_estimate_labelled_and_tle_checksums(self):
        e = estset.estimate(ROW, {"lat": PAD[1], "lon": PAD[0]}, {"Taiyuan|SSO": {"km": 502, "lo": 484, "hi": 537,
                                                                               "launches": 61}})
        self.assertEqual(e["label"], "Estimate")
        self.assertAlmostEqual(e["raan"], 54.83, places=2)
        self.assertGreater(e["arg_latitude"], 90)   # heading south: the pad is on the descending half
        for line in e["tle"]:
            self.assertEqual(len(line), 69)
            self.assertEqual(int(line[-1]), estset._checksum(line[:-1]))
        self.assertIn("not where along the orbit", " ".join(e["assumptions"]))
        self.assertIsNone(estset.estimate(ROW, {"lat": PAD[1], "lon": PAD[0]}, {}))

    def test_score_and_withdraw(self):
        e = estset.estimate(ROW, {"lat": PAD[1], "lon": PAD[0]}, {"Taiyuan|SSO": {"km": 502, "lo": 484, "hi": 537,
                                                                               "launches": 61}})
        t = datetime(2026, 12, 11, 3, 12, tzinfo=timezone.utc)
        first = {"epoch": (t + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S"), "n": estset.mean_motion(510),
                 "e": 0.001, "i": 97.6, "raan": (e["raan"] + 1.0 + nt.node_rate_deg_day(estset.mean_motion(510), 0.001,
                                                                                         97.6)) % 360}
        s = estset.score(e, first)
        self.assertAlmostEqual(s["node_min"], -4.0, delta=0.1)
        self.assertEqual(s["altitude_km"], -8)
        led = estset.ledger([], [e], {"u1": {"elements": first, "object": {"cospar": "2026-280A"}}}, "now")
        self.assertIn("withdrawn", led["estimates"][0])
        led2 = estset.ledger([led], [dict(e, raan=0.0)], {}, "later")
        self.assertEqual(led2["estimates"][0]["raan"], e["raan"])   # the first estimate stands

    def test_altitude_from_the_plane_neighbours(self):
        alt = {"Taiyuan|SSO": {"km": 502, "lo": 484, "hi": 537, "launches": 61}}
        u = {"lat": PAD[1], "lon": PAD[0]}
        nb = {"count": 7, "altitude": {"km": 535, "lo": 520, "hi": 548, "n": 7}}
        e = estset.estimate(dict(ROW, neighbours=nb), u, alt)
        self.assertEqual((e["altitude_km"], e["altitude_basis"]), (535, "neighbours"))
        self.assertAlmostEqual(e["mean_motion"], estset.mean_motion(535), places=5)
        self.assertIn("7 active satellites already in this plane (520-548 km)", e["inputs"]["altitude"])
        few = {"count": 2, "altitude": {"km": 535, "lo": 520, "hi": 548, "n": 2}}
        e = estset.estimate(dict(ROW, neighbours=few), u, alt)
        self.assertEqual((e["altitude_km"], e["altitude_basis"]), (502, "site and band"))
        self.assertIn("61 past launches", e["inputs"]["altitude"])
        # an estimate is still made only where the site-and-band basis would make one
        self.assertIsNone(estset.estimate(dict(ROW, neighbours=nb), u, {}))

    def test_no_estimate_for_wide_spread_or_high_orbit(self):
        alt = {"Taiyuan|SSO": {"km": 502, "lo": 300, "hi": 537, "launches": 61}}
        self.assertIsNone(estset.estimate(ROW, {"lat": PAD[1], "lon": PAD[0]}, alt))
        alt = {"Taiyuan|SSO": {"km": 502, "lo": 484, "hi": 537, "launches": 61}}
        self.assertIsNone(estset.estimate(ROW, {"lat": PAD[1], "lon": PAD[0], "orbit": "GTO"}, alt))
        self.assertIsNotNone(estset.estimate(ROW, {"lat": PAD[1], "lon": PAD[0], "orbit": "SSO"}, alt))

    def test_altitude_table_low_orbits_only(self):
        recs = [{"kind": "Orbital", "outcome": "success", "site": "Xichang", "inc": 28.0, "orbit_km": [180, 300],
                 "orbit": "GTO / GEO"} for _ in range(6)]
        recs += [{"kind": "Orbital", "outcome": "success", "site": "Starbase", "inc": 26.0, "orbit_km": [-50, 200],
                  "orbit": "LEO"} for _ in range(6)]
        self.assertEqual(estset.altitude_table(recs), {})

    def test_first_sets_by_launch_and_summary(self):
        store = {"sets": [{"launch": "2026-280", "elements": {"epoch": "x"}}]}
        recs = [{"id": "gcat:2026-280", "ll2": "u1"}, {"id": "ll2:u2", "ll2": "u2"}]
        self.assertEqual(list(estset.first_sets_by_launch(store, recs)), ["u1"])
        doc = {"estimates": [{"withdrawn": "y", "score": {"inclination_deg": 0.1, "node_min": -4.0, "altitude_km": -8}},
                             {}]}
        self.assertEqual(estset.summary(doc), {"estimates": 2, "open": 1, "scored": 1, "median_abs": {
            "inclination_deg": 0.1, "node_min": 4.0, "altitude_km": 8}})
        led = estset.ledger([], [], {}, "now")
        self.assertIn("not an observation", led["note"])

    def test_run_unions_and_holds(self):
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location("launch_cli_estset", root / "tools" / "launch.py")
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        alt = {"Taiyuan|SSO": {"km": 502, "lo": 484, "hi": 537, "launches": 61}}
        up = [{"id": "u1", "lat": PAD[1], "lon": PAD[0]}]

        def missing(url, timeout=0):
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

        def down(url, timeout=0):
            raise urllib.error.HTTPError(url, 503, "Unavailable", {}, None)

        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.assertEqual(cli.update_estsets([ROW], up, alt, d, "t2", down)["status"], "held")
            self.assertFalse((d / "estsets.json").exists())
            out = cli.update_estsets([ROW], up, alt, d, "t1", missing)
            self.assertEqual((out["status"], out["fresh"], out["open"]), ("ok", 1, 1))
            doc = json.loads((d / "estsets.json").read_text(encoding="utf-8"))
            self.assertEqual(doc["estimates"][0]["made_at"], "t1")
            cli.update_estsets([dict(ROW, inclination=50.0)], up, alt, d, "t3", down)   # cached copy: not held
            doc2 = json.loads((d / "estsets.json").read_text(encoding="utf-8"))
            self.assertEqual(doc2["estimates"][0]["inclination"], 97.5)   # the first estimate stands


if __name__ == "__main__":
    unittest.main()
