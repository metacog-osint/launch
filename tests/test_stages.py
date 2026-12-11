"""Offline tests for stage roles of closure areas (launch/stages.py), the like-with-like inclination calibration and
the one reading per launch (launch/incbias.py), and their use on live paths (catalog.live_paths)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import ascent, catalog, history, incbias, stages  # noqa: E402

TAIYUAN = [111.608, 38.849]


def flown(i, dists, az=184.5, vehicle="LM-4B", inc=97.5, orbit="SSO / polar"):
    pts = [ascent.dest(TAIYUAN, az, d) for d in dists]
    return {"id": f"gcat:{i}", "status": "launched", "kind": "Orbital", "site": "Taiyuan", "vehicle": vehicle,
            "pad": list(TAIYUAN), "inc": inc, "orbit": orbit, "time": f"2025-0{1 + i % 9}-01T00:00:00Z",
            "path": {"az": az, "basis": "bearing from the pad to its farthest closure area", "pts": pts}}


class Roles(unittest.TestCase):
    PAST = [flown(i, [530 + i, 1460 + 5 * i]) for i in range(5)] + [flown(9, [530])]

    def test_zones_recur_by_corridor(self):
        t = stages.zones(self.PAST)
        (fam,) = t[("Taiyuan", "LM-4B")]
        self.assertEqual([z["seen"] for z in fam["zones"]], [6, 5])
        self.assertEqual(fam["launches"], 6)

    def test_roles_by_order_outward(self):
        t = stages.zones(self.PAST)
        near = stages.role(t, "Taiyuan", "LM-4B", 535, 184.5)
        far = stages.role(t, "Taiyuan", "LM-4B", 1443, 182.7)
        self.assertEqual((near["role"], near["zone"], near["of"]), ("first stage", 1, 2))
        self.assertEqual((far["role"], far["zone"]), ("upper stage", 2))
        self.assertIn("6 LM-4B launches from Taiyuan", near["basis"])
        self.assertIsNone(stages.role(t, "Taiyuan", "LM-4B", 900, 184.5))      # in no recurring zone
        self.assertIsNone(stages.role(t, "Taiyuan", "LM-4B", 535, 120.0))      # another corridor
        self.assertIsNone(stages.role(t, "Taiyuan", "LM-2D", 535, 184.5))      # another vehicle
        self.assertIsNone(stages.role(t, "Jiuquan", "LM-4B", 535, 184.5))

    def test_a_middle_zone_is_fairing_or_middle_stage_and_one_far_zone_gets_none(self):
        three = [flown(i, [330, 660, 1440], az=99.0, vehicle="LM-3B") for i in range(4)]
        t = stages.zones(three)
        self.assertEqual(stages.role(t, "Taiyuan", "LM-3B", 664, 99.0)["role"], "fairing or middle stage")
        lone = stages.zones([flown(i, [794], az=141.0, vehicle="LM-12") for i in range(4)])
        self.assertIsNone(stages.role(lone, "Taiyuan", "LM-12", 794, 141.0))
        few = stages.zones([flown(i, [530, 1460]) for i in range(2)])
        self.assertEqual(few, {})


class Calibration(unittest.TestCase):
    def test_area_samples_come_from_flown_paths_through_areas(self):
        s = incbias.area_samples([flown(1, [530, 1460])])
        self.assertEqual([x[4] for x in s], [530, 1460])
        self.assertEqual(s[0][3], 97.5)
        borrowed = flown(2, [530])
        borrowed["path"]["basis"] = "the path of the LM-4B of 2025-01-01"
        self.assertEqual(incbias.area_samples([borrowed, {**flown(3, [530]), "status": "upcoming"}]), [])

    def test_a_near_area_is_corrected_on_areas_at_a_like_distance(self):
        far = [[TAIYUAN[0], TAIYUAN[1], 187.0 + k / 10, 99.0, 1450] for k in range(5)]   # far areas: read low
        near = [[TAIYUAN[0], TAIYUAN[1], 187.0 + k / 10, 97.5, 340] for k in range(5)]
        raw = history.inclination(TAIYUAN[1], 187.2)
        like = incbias.reading(TAIYUAN[1], TAIYUAN[0], 187.2, far, 335, far + near)
        self.assertTrue(like["like"])
        self.assertAlmostEqual(like["inc"], 97.5, delta=0.2)
        self.assertIn("like distance", incbias.basis(like["n"], like["like"]))
        out = incbias.reading(TAIYUAN[1], TAIYUAN[0], 187.2, far, 1440, far + near)   # beyond LIKE_NM: far samples
        self.assertFalse(out["like"])
        self.assertAlmostEqual(out["inc"], 99.0, delta=0.2)
        self.assertEqual(incbias.reading(TAIYUAN[1], TAIYUAN[0], 187.2, None)["inc"], raw)
        self.assertEqual(incbias.reading(TAIYUAN[1], TAIYUAN[0], 187.2, None)["sd"], incbias.SD_UNCORRECTED)
        self.assertEqual(incbias.implied(TAIYUAN[1], TAIYUAN[0], 187.2, far, 335, far + near), (like["inc"], 5))

    def test_one_reading_leans_on_the_far_area_and_has_a_range(self):
        reads = [{"inc": 96.5, "n": 5, "sd": 0.5, "nm": 335, "az": 187.0, "half": 0.5},
                 {"inc": 98.0, "n": 5, "sd": 0.5, "nm": 1444, "az": 182.7, "half": 0.5},
                 {"inc": 90.0, "n": 0, "sd": 4.0, "nm": 2000, "az": 182.0}]           # uncorrected: left out
        one = incbias.combine(TAIYUAN[1], reads)
        self.assertEqual(one["areas"], 2)
        self.assertTrue(97.8 < one["inc"] < 98.0, one)
        self.assertTrue(one["lo"] < one["inc"] < one["hi"])
        self.assertAlmostEqual(one["hi"] - one["lo"], 2 * incbias.RANGE_Z * (0.5 ** 2 + incbias.width(
            TAIYUAN[1], 187.0, 0.5) ** 2) ** 0.5, delta=0.15)
        self.assertIsNone(incbias.combine(TAIYUAN[1], reads[2:]))

    def test_one_reading_basis_reads_for_one_area_and_for_several(self):
        def used(nm, inc):
            return {"_m": {"inclination_n": 5, "inclination_est": inc, "inclination_sd": 0.5}, "azimuth": 187.0,
                    "downrange_nm": nm, "ring": []}
        one = catalog.launch_reading(TAIYUAN, [used(335, 96.5)])
        self.assertTrue(one["basis"].startswith("the corrected reading of the one closure area on its path;"), one)
        self.assertNotIn("weighted", one["basis"])
        two = catalog.launch_reading(TAIYUAN, [used(335, 96.5), used(1444, 98.0)])
        self.assertTrue(two["basis"].startswith("the corrected readings of the 2 closure areas on its path,"), two)


def area(az, nm, key):
    lon, lat = ascent.dest(TAIYUAN, az, nm)
    w = 0.2
    return {"key": key, "source": "faa-nms", "ring": [[lon - w, lat - w], [lon + w, lat - w], [lon + w, lat + w],
                                                      [lon - w, lat + w], [lon - w, lat - w]],
            "windows": [{"start": "2026-12-11T02:50:00Z", "end": "2026-12-11T03:40:00Z"}]}


class LiveUse(unittest.TestCase):
    def test_live_launch_gains_one_reading_and_stage_roles(self):
        past = [flown(i, [530 + i, 1460 + 5 * i], az=184.0) for i in range(5)]
        for p in past:   # as during the build: the internal copy of the points
            p["path"]["_pts"] = p["path"].pop("pts")
        areas = [area(184.5, 535, "mid"), area(182.7, 1443, "far")]
        up = {"id": "ll2:x", "ll2": "x", "status": "upcoming", "time": "2026-12-11T03:10:00Z", "net_precision": "Minute",
              "pad": list(TAIYUAN), "site": "Taiyuan", "vehicle": "LM-4B", "orbit": "Not known", "kind": "Orbital"}
        ms = [{"launch": "x", "area": a["key"], "area_i": i, "area_source": "faa-nms", "level": "time and place",
               "window": ["2026-12-11T02:50:00Z", "2026-12-11T03:40:00Z"], "inclination_est": est,
               "inclination_n": 5, "inclination_sd": 0.5}
              for i, (a, est) in enumerate(zip(areas, (97.9, 98.2)))]
        catalog.live_paths(past + [up], ms, areas, {})
        one = up["live"]["inclination"]
        self.assertEqual(one["areas"], 2)
        self.assertTrue(97.9 <= one["inc"] <= 98.2)
        self.assertIn("weighted by distance squared", one["basis"])
        self.assertEqual(up["path"]["inc_est"], one["inc"])
        st = {c["area"]: (c.get("stage") or {}).get("role") for c in up["live"]["closures"]}
        self.assertEqual(st, {"mid": "first stage", "far": "upper stage"})
        self.assertEqual(len(past[0]["path"]["pts"]), 2)                     # published for the calibration
        self.assertFalse([k for k in past[0]["path"] if k.startswith("_")])


if __name__ == "__main__":
    unittest.main()
