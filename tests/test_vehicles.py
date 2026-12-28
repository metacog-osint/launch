"""Vehicle reference rates for a closure with no listing (vehicles.py): steps, forecast and scoring."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from launch import vehicles  # noqa: E402

PAD = [100.29, 40.96]


def past(i, veh, inc, t):
    return {"id": f"gcat:{i}", "status": "launched", "kind": "Orbital", "time": t, "site": "Jiuquan", "pad": PAD,
            "actor": "CN", "vehicle": veh, "inc": inc, "mtype": "Earth observation"}


def ring(lat, lon, d=0.2):
    return [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]


RECS = ([past(i, "Long March 2D", 97.5, f"2025-0{1 + i % 9}-1{i % 9}T03:00:00Z") for i in range(5)]
        + [past(10 + i, "Kuaizhou 1A", 41.0, f"2025-0{1 + i}-20T05:00:00Z") for i in range(6)])
ROW = {"id": "unlisted:A1/26 ZLHW", "site": "Jiuquan", "start": "2026-01-10T03:00:00Z", "end": "2026-01-10T03:30:00Z",
       "notices": [{"key": "A1/26 ZLHW", "source": "faa-nms"}]}
# An area about 300 NM south-south-west of the pad: the bearing of a sun-synchronous orbit from Jiuquan.
SNAP = {"unlisted": [ROW], "areas": [{"key": "A1/26 ZLHW", "ring": ring(36.0, 99.0)}]}


class Vehicles(unittest.TestCase):
    def test_steps_narrow_to_inclination(self):
        res = vehicles.build(SNAP, RECS, {}, [])[0]
        site = res["steps"][0]
        self.assertEqual((site["step"], site["n"], site["vehicles"][0]["class"]), ("site", 11, "Kuaizhou 1A"))
        self.assertIsNotNone(res["implied_inclination"])
        inc = next(s for s in res["steps"] if s["step"] == "inclination")
        self.assertEqual([x["class"] for x in inc["vehicles"]], ["Long March 2D"])
        self.assertEqual(res["forecast_step"], "inclination")
        f = res["forecast"]
        self.assertEqual(f["vehicles"][0]["class"], "Long March 2D")          # the site alone names the Kuaizhou
        self.assertGreater(f["vehicles"][1]["rate"], 0)                       # which keeps a share
        self.assertAlmostEqual(sum(x["rate"] for x in f["vehicles"]) + f["other"], 1, 3)

    def test_mix(self):
        site, near = [("A", 0.0)] * 6 + [("B", 0.0)] * 2, [("B", 0.0)] * 4
        p, o = vehicles.mix(site, [near], "China inland", 2.0, (4.0, 0.5), None)
        self.assertEqual((p, o), ({"A": 0.3, "B": (4 + 4 * 0.2) / 8}, 0.1))
        self.assertEqual(vehicles.mix(site, [near], "US", 2.0, (4.0, 0.5), None), ({"A": 0.6, "B": 0.2}, 0.2))   # not narrowed
        self.assertAlmostEqual(vehicles.mix([("A", 0.0), ("B", 3.0)], [], "US", 0.0)[0]["B"], 0.2689, 3)          # recent count more

    def test_a_new_vehicle_is_a_class_of_its_own(self):
        self.assertAlmostEqual(vehicles.brier({"A": 0.7, "B": 0.2}, 0.1, "A"), 0.09 + 0.04 + 0.01)
        self.assertAlmostEqual(vehicles.brier({"A": 0.7, "B": 0.2}, 0.1, "C"), 0.49 + 0.04 + 0.81)

    def test_score_once_when_a_launch_flies_in_the_window(self):
        res = vehicles.build(SNAP, RECS, {}, [])
        led = vehicles.score([], res, RECS, "2026-01-09T00:00:00Z")
        self.assertEqual([e["kind"] for e in led], ["forecast"])
        self.assertEqual(vehicles.score(led, res, RECS, "2026-01-09T06:00:00Z"), [])   # unchanged: nothing new
        flew = RECS + [past(99, "Long March 2D", 97.4, "2026-01-10T03:10:00Z")]
        out = vehicles.score(led, res, flew, "2026-01-11T00:00:00Z")
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0]["actual"], out[0]["top_right"]), ("Long March 2D", True))
        self.assertEqual(vehicles.score(led + out, res, flew, "2026-01-12T00:00:00Z"), [])

    def test_no_launch_in_the_window_is_not_scored(self):
        res = vehicles.build(SNAP, RECS, {}, [])
        led = vehicles.score([], res, RECS, "2026-01-09T00:00:00Z")
        late = RECS + [past(98, "Long March 2D", 97.4, "2026-01-12T03:10:00Z")]
        self.assertEqual(vehicles.score(led, res, late, "2026-01-13T00:00:00Z"), [])


if __name__ == "__main__":
    unittest.main()
