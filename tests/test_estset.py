"""Estimated element sets (launch/estset.py). Offline."""
import unittest
from datetime import datetime, timedelta, timezone

from launch import estset, nodetime as nt

PAD = [111.608, 38.849]
ROW = {"launch": "u1", "launch_name": "x", "liftoff_median": "2026-12-11T03:12:00Z", "inclination": 97.5,
       "branch": "south", "corridor": "SSO south", "node_band": [54.5, 55.16], "area": "A", "bearing_area": "B",
       "calibration": {"site": "Taiyuan", "count": 5}, "timing": {"launches": 19, "median_min": 9.0}}


class EstSet(unittest.TestCase):
    def test_altitude_table(self):
        recs = [{"kind": "Orbital", "outcome": "success", "site": "Taiyuan", "inc": 97.4, "orbit_km": [490 + i, 510 + i]}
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


if __name__ == "__main__":
    unittest.main()
