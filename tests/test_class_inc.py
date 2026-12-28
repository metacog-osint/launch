"""Offline tests for a class-listed launch's inclination from its programme's agreeing recent launches
(catalog.class_hist(), catalog.class_inc()) and the path basis's note when an assumed orbit lies off the areas' line.
Run: python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import catalog  # noqa: E402

VANDENBERG = [-120.611, 34.632]


def hist(*rows):
    return catalog.class_hist(rows)


class ClassInc(unittest.TestCase):
    def test_band_only_and_sorted(self):
        h = hist((["Starlink"], "2026-02-01T00:00:00Z", 53.0), (["Starlink"], "2026-01-01T00:00:00Z", 97.6),
                 (["Starlink"], "2026-03-01T00:00:00Z", 70.0), (["Starlink"], "2025-12-01T00:00:00Z", 97.5))
        self.assertEqual(h["Starlink"], [("2025-12-01T00:00:00Z", 97.5), ("2026-01-01T00:00:00Z", 97.6)])

    def test_three_agreeing_give_the_latest(self):
        h = hist((["OneWeb"], "2024-01-01T00:00:00Z", 87.9), (["OneWeb"], "2024-06-01T00:00:00Z", 87.4),
                 (["OneWeb"], "2024-10-20T00:00:00Z", 86.51))
        inc, what = catalog.class_inc(h, ["OneWeb"], "2026-12-07T15:50:00Z")
        self.assertEqual(inc, 86.51)
        self.assertIn("last 3 OneWeb launches", what)

    def test_needs_three_before_the_launch(self):
        h = hist((["OneWeb"], "2024-01-01T00:00:00Z", 87.9), (["OneWeb"], "2024-06-01T00:00:00Z", 87.4),
                 (["OneWeb"], "2026-12-08T00:00:00Z", 87.9))
        self.assertIsNone(catalog.class_inc(h, ["OneWeb"], "2026-12-07T15:50:00Z"))

    def test_spread_over_two_degrees_gives_none(self):
        h = hist((["Mixed"], "2024-01-01T00:00:00Z", 97.4), (["Mixed"], "2024-06-01T00:00:00Z", 87.4),
                 (["Mixed"], "2024-10-20T00:00:00Z", 97.5))
        self.assertIsNone(catalog.class_inc(h, ["Mixed"], "2026-01-01T00:00:00Z"))

    def test_only_the_last_five_count(self):
        rows = [(["Qianfan"], f"2024-0{m}-01T00:00:00Z", 97.0) for m in (1, 2)]
        rows += [(["Qianfan"], f"2025-0{m}-01T00:00:00Z", 89.0) for m in range(1, 6)]
        inc, _ = catalog.class_inc(hist(*rows), ["Qianfan"], "2026-01-01T00:00:00Z")
        self.assertEqual(inc, 89.0)

    def test_target_inc_prefers_the_programme_for_a_class(self):
        cls = (86.51, "inclination 86.51 deg of OneWeb")
        self.assertEqual(catalog._target_inc(None, None, None, "SSO / polar", cls), (86.51, cls[1], True))
        self.assertEqual(catalog._target_inc(None, None, None, "SSO / polar")[0], 97.6)
        self.assertEqual(catalog._target_inc(None, None, None, "LEO", cls), (None, None, False))
        self.assertEqual(catalog._target_inc(53.0, None, None, "SSO / polar", cls)[0], 53.0)


class AssumedOff(unittest.TestCase):
    AREAS = [{"azimuth": 177.4, "downrange_nm": 200}, {"azimuth": 177.4, "downrange_nm": 600}]

    def test_class_orbit_off_the_areas_says_unclear(self):
        p = catalog.infer_path(VANDENBERG, "Vandenberg", [], areas=self.AREAS, orbit="SSO / polar")
        self.assertIn("dog-leg", p["basis"])
        self.assertIn("the heading beyond the areas is unclear", p["basis"])

    def test_programme_inclination_on_the_areas_line_says_nothing(self):
        p = catalog.infer_path(VANDENBERG, "Vandenberg", [], areas=self.AREAS, orbit="SSO / polar",
                               cls_inc=(87.9, "inclination 87.9° of the last 3 OneWeb launches"))
        self.assertNotIn("unclear", p["basis"])
        self.assertNotIn("dog-leg", p["basis"])

    def test_payload_inclination_off_the_areas_has_no_note(self):
        p = catalog.infer_path(VANDENBERG, "Vandenberg", [], areas=self.AREAS, inc=97.6)
        self.assertIn("dog-leg", p["basis"])
        self.assertNotIn("unclear", p["basis"])


if __name__ == "__main__":
    unittest.main()
