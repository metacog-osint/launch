"""An area the ground track alone ties, within live.PLACE_NM of the pad, must lie in the pad's flown corridor
(launch-1.55): Starship Flight 16 (NET 20 Dec 2026 21:00 UTC) and B5691/26 MMFR, a Falcon 9 booster's area off Baja
1,121 NM west of Starbase that a 32-degree orbit's track passes about 90 minutes after NET."""
from __future__ import annotations

import unittest

from launch import live

STARBASE = {"lat": 25.997, "lon": -97.157}
NET = "2026-12-20T21:00:00Z"
FLOWN = [{"lat": 25.997, "lon": -97.157, "inc": 26.5}] * 6
CORR = [{"pad": [-97.1554, 25.9971], "site": "Starbase", "events": 2,
         "bands": [{"from": 80, "to": 85, "downrange_nm": [3.8, 3.8]}, {"from": 115, "to": 120, "downrange_nm": [58.1, 58.1]}]}]
# B5979/26 MMFR area 1: the ship's own drop zone in the Gulf, 151 NM out on 114.9 degrees.
GULF = {"key": "B5979/26 MMFR area 1", "windows": [{"start": "2026-12-20T21:00:00Z", "end": "2026-12-20T22:55:00Z"}],
        "ring": [[-97.16667, 25.93333], [-97.0, 26.0], [-95.91667, 26.0], [-93.0, 24.5], [-91.05, 24.5], [-91.5, 23.43333],
                 [-93.45, 23.76667], [-94.31667, 24.13333], [-95.83333, 25.01667], [-97.11667, 25.83333], [-97.16667, 25.93333]]}
BAJA = {"key": "B5691/26 MMFR", "windows": [{"start": "2026-12-20T20:45:00Z", "end": "2026-12-21T01:28:00Z"}],
        "ring": [[-119.05, 31.63333], [-118.83333, 31.73333], [-117.65, 29.8], [-117.26667, 29.6], [-117.31667, 28.83333],
                 [-117.31667, 28.25], [-117.33333, 28.23333], [-117.81667, 28.83333], [-117.98333, 29.03333],
                 [-118.03333, 29.25], [-118.13333, 29.4], [-118.2, 29.58333], [-119.05, 31.63333]]}


def run_it(areas, corr=CORR, flown=FLOWN):
    up = [{"id": "u1", "name": "Starship | Starlink Group 31-3 (Starship Flight 16)", "net": NET, **STARBASE}]
    return {r["area"]: r for r in live.match(up, areas, corr, [], flown)}


class TrackCorridor(unittest.TestCase):
    def test_the_booster_area_off_baja_is_not_placed(self):
        m = run_it([GULF, BAJA])
        self.assertEqual(m["B5979/26 MMFR area 1"]["level"], "time and place")
        baja = m["B5691/26 MMFR"]
        self.assertEqual(baja["level"], "time")
        self.assertIsNone(baja["track"])
        self.assertGreater(baja["track_aside"], 60)
        self.assertIn("the track has come round the earth", baja["place_basis"])

    def test_without_a_corridor_the_track_still_places_it(self):
        # A pad with no charted bands and no inclination flown five times keeps the old rule.
        m = run_it([GULF, BAJA], corr=[], flown=[])
        self.assertEqual(m["B5691/26 MMFR"]["level"], "time and place")
        self.assertNotIn("track_aside", m["B5691/26 MMFR"])

    def test_corridor_off_reads_bands_and_both_branches(self):
        c = CORR[0]
        self.assertEqual(live.corridor_off(c, [], 26.0, 117.0), 0.0)            # inside a band
        self.assertAlmostEqual(live.corridor_off(c, [], 26.0, 125.0), 5.0)      # 5 past its edge
        self.assertIsNone(live.corridor_off(None, [], 26.0, 125.0))
        az = live.launch_azimuths(26.0, 26.5)
        self.assertLess(live.corridor_off(None, [26.5], 26.0, az[1] + 2), 2.01)
        self.assertGreater(live.corridor_off(c, [26.5], 26.0, 285.6), 150)


if __name__ == "__main__":
    unittest.main()
