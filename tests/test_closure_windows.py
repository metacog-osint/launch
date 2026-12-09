"""A stored closure keeps every launch-length window of its notice, so a reserve-day launch still finds its window."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from launch import catalog  # noqa: E402

RING = [[-120.6, 34.6], [-120.4, 34.6], [-120.4, 34.4], [-120.6, 34.4], [-120.6, 34.6]]
WINDOWS = [{"start": "2026-12-02T20:30:00Z", "end": "2026-12-03T00:13:00Z"},
           {"start": "2026-12-03T20:16:00Z", "end": "2026-12-03T23:59:00Z"},
           {"start": "2026-12-05T19:48:00Z", "end": "2026-12-05T23:31:00Z"},
           {"start": "2026-12-01T00:00:00Z", "end": "2026-12-09T00:00:00Z"}]   # too long to be a launch window


def _match():
    return {"launch": "ll2-a", "area": "navarea-xii-847-26", "area_i": 0, "area_source": "cordon-navwarn",
            "level": "time and place", "window": ["2026-12-02T20:30:00Z", "2026-12-03T00:13:00Z"],
            "azimuth": 152.5, "distance_nm": 65}


class ClosureWindows(unittest.TestCase):
    def test_reserve_windows_stored(self):
        areas = [{"id": "navarea-xii-847-26", "ring": RING, "windows": WINDOWS}]
        c = catalog.closures_from_matches([_match()], areas, "2026-11-27T16:56:16Z")[0]
        self.assertEqual(c["window"], ["2026-12-02T20:30:00Z", "2026-12-03T00:13:00Z"])
        self.assertEqual(c["windows"], [["2026-12-02T20:30:00Z", "2026-12-03T00:13:00Z"],
                                        ["2026-12-03T20:16:00Z", "2026-12-03T23:59:00Z"],
                                        ["2026-12-05T19:48:00Z", "2026-12-05T23:31:00Z"]])

    def test_one_window_adds_no_list(self):
        areas = [{"id": "navarea-xii-847-26", "ring": RING, "windows": WINDOWS[:1]}]
        c = catalog.closures_from_matches([_match()], areas, "2026-11-27T16:56:16Z")[0]
        self.assertNotIn("windows", c)

    def test_reserve_day_launch_holds(self):
        areas = [{"id": "navarea-xii-847-26", "ring": RING, "windows": WINDOWS}]
        c = catalog.closures_from_matches([_match()], areas, "2026-11-27T16:56:16Z")
        held = catalog.closures_holding(c, "2026-12-05T21:00:00Z", "Minute")
        self.assertEqual(len(held), 1)
        self.assertEqual(held[0]["window"], ["2026-12-05T19:48:00Z", "2026-12-05T23:31:00Z"])
        self.assertEqual(catalog.closures_holding(c, "2026-12-07T21:00:00Z", "Minute"), [])


if __name__ == "__main__":
    unittest.main()
