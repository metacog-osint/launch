"""The vehicle call for a listed launch (launch/repeats.py listed_vehicle, launch-1.61): from the earlier launches on
its closure areas, else from the earlier launches whose areas lie at the same distances from the pad; frozen and
scored (launch/predictions.py); worded on the card (site_src/livecard.js, in Node). Offline."""
import json
import math
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from launch import predictions as P  # noqa: E402
from launch import repeats as R  # noqa: E402

PAD = [100.291, 40.958]        # Jiuquan
NODE = shutil.which("node")
LC = (ROOT / "site_src" / "livecard.js").as_uri()
CAL = {"vehicle": {"groups": {"1": {"k": 100, "n": 116, "rate": 0.86, "lo": 0.79, "hi": 0.92},
                              "2+": {"k": 133, "n": 137, "rate": 0.97, "lo": 0.93, "hi": 0.99}}},
       "vehicle_drop": {"tol_nm": 10, "max_nm": 1500, "all": {"k": 60, "n": 74, "rate": 0.81, "lo": 0.7, "hi": 0.89}}}


def box(nm, bearing="south"):
    """A small closure area `nm` from the pad: due south, or due east."""
    lon, lat = PAD
    if bearing == "south":
        lat -= nm / 60
    else:
        lon += nm / (60 * math.cos(math.radians(lat)))
    return [[lon - 0.1, lat - 0.1], [lon + 0.1, lat - 0.1], [lon + 0.1, lat + 0.1], [lon - 0.1, lat + 0.1],
            [lon - 0.1, lat - 0.1]]


def flown(n, time, vehicle, rings):
    return {"id": f"gcat:{n}", "time": time, "status": "launched", "kind": "Orbital", "vehicle": vehicle, "pad": PAD,
            "programmes": ["CentiSpace"], "mtype": "Navigation", "flight": f"flight {n}",
            "closures": [{"ring": r, "area": f"A{n}-{i}"} for i, r in enumerate(rings)]}


def due(rings, vehicle="Kuaizhou-11"):
    rec = {"id": "ll2:x", "ll2": "x", "time": "2026-12-21T18:37:00Z", "status": "upcoming", "kind": "Orbital",
           "vehicle": vehicle, "pad": PAD,
           "live": {"closures": [{"i": i, "area": f"L{i}", "role": "path"} for i in range(len(rings))]}}
    return rec, [{"ring": r} for r in rings]


def vehicle_call(past, rings, vehicle="Kuaizhou-11", cal=CAL):
    rec, areas = due(rings, vehicle)
    R.attach([*past, rec], {}, areas, cal)
    return rec["call"]["vehicle"]


class DropDistances(unittest.TestCase):
    def test_distances_from_the_pad(self):
        d = R.drops(PAD, [box(100), box(600, "east"), box(3000), box(20)])
        self.assertEqual(len(d), 2)                    # the far area and the one at the pad are left out
        self.assertAlmostEqual(d[0], 100, delta=1.5)
        self.assertAlmostEqual(d[1], 600, delta=3)

    def test_alike_both_ways(self):
        self.assertTrue(R.alike([100.0, 600.0], [95.0, 608.0]))
        self.assertFalse(R.alike([100.0, 600.0], [100.0]))           # one launch has an area the other lacks
        self.assertFalse(R.alike([100.0], [100.0, 600.0]))
        self.assertFalse(R.alike([100.0], [111.0]))
        self.assertFalse(R.alike([], [100.0]))

    def test_earlier_launches_at_the_same_distances_whatever_the_bearing(self):
        past = [flown(1, "2025-03-01T10:01:00Z", "Kuaizhou-1A", [box(98, "east")]),
                flown(2, "2026-09-17T02:40:00Z", "Kuaizhou-11", [box(82), box(815)]),
                flown(3, "2027-01-01T00:00:00Z", "Kuaizhou-1A", [box(100)])]      # later: not read
        ix = R.index(past, {})
        self.assertEqual([d["id"] for d in R.by_drops(PAD, [box(100)], "2026-12-21T18:37:00Z", ix)], ["gcat:1"])


class ListedVehicle(unittest.TestCase):
    def test_same_area_names_the_vehicle_and_can_differ_from_the_listing(self):
        past = [flown(1, "2025-03-01T10:01:00Z", "Kuaizhou-1A", [box(100)]),
                flown(2, "2025-06-01T10:01:00Z", "Kuaizhou-1A", [box(100)])]
        c = vehicle_call(past, [box(100)])
        self.assertEqual((c["made"], c["value"], c["p"], c["shared_by"], c["inputs"]), (True, "Kuaizhou-1A", 0.97, 2, ["repeat areas"]))
        self.assertEqual((c["listed"], c["agrees"]), ("Kuaizhou-11", False))
        self.assertTrue(vehicle_call(past, [box(100)], vehicle="Kuaizhou-1A")["agrees"])

    def test_same_area_with_different_vehicles_makes_no_call(self):
        past = [flown(1, "2025-03-01T10:01:00Z", "Kuaizhou-1A", [box(100)]),
                flown(2, "2025-06-01T10:01:00Z", "Kuaizhou-11", [box(100)])]
        c = vehicle_call(past, [box(100)])
        self.assertEqual((c["made"], c["state"], c["listed"]), (False, "unclear", "Kuaizhou-11"))
        self.assertNotIn("agrees", c)

    def test_drop_distances_stand_in_where_no_area_was_used_before(self):
        """Launch Library 2 listed a Kuaizhou-11 on 21 Dec 2026; a Kuaizhou-1A flew. No earlier launch used its areas,
        but one Kuaizhou-1A had an area at the same distance from the pad."""
        past = [flown(1, "2025-03-01T10:01:00Z", "Kuaizhou-1A", [box(98, "east"), box(3186, "east")]),
                flown(2, "2026-09-17T02:40:00Z", "Kuaizhou-11", [box(82), box(815)])]
        c = vehicle_call(past, [box(100), box(3812)])
        self.assertEqual((c["made"], c["value"], c["p"], c["shared_by"], c["confidence"]), (True, "Kuaizhou-1A", 0.81, 1, "low"))
        self.assertEqual((c["inputs"], c["tol_nm"], c["listed"], c["agrees"]), (["drop distances"], 10, "Kuaizhou-11", False))

    def test_drop_distances_with_different_vehicles_make_no_call(self):
        past = [flown(1, "2025-03-01T10:01:00Z", "Kuaizhou-1A", [box(98, "east")]),
                flown(2, "2026-09-17T02:40:00Z", "Kuaizhou-11", [box(104, "east")])]
        c = vehicle_call(past, [box(100)])
        self.assertEqual((c["made"], c["state"]), (False, "unclear"))
        self.assertIn("Kuaizhou-11 1, Kuaizhou-1A 1", c["why"])

    def test_nothing_to_go_on(self):
        c = vehicle_call([flown(1, "2025-03-01T10:01:00Z", "Kuaizhou-1A", [box(400)])], [box(100)])
        self.assertEqual((c["made"], c["state"], c["why"]), (False, "unknown", R.NO_PRECEDENT))

    def test_no_probability_without_the_rates(self):
        past = [flown(1, "2025-03-01T10:01:00Z", "Kuaizhou-1A", [box(98, "east")])]
        self.assertFalse(vehicle_call(past, [box(100)], cal={"vehicle": CAL["vehicle"]})["made"])

    def test_a_launch_with_no_tied_area_gets_no_vehicle_call(self):
        rec = {"id": "ll2:x", "ll2": "x", "time": "2026-12-21T18:37:00Z", "status": "upcoming", "kind": "Orbital",
               "vehicle": "Kuaizhou-11", "pad": PAD}
        R.attach([rec], {}, [], CAL)
        self.assertNotIn("vehicle", rec["call"])

    def test_calibration_reads_each_launch_from_those_before_it(self):
        past = [flown(1, "2025-03-01T10:01:00Z", "Kuaizhou-1A", [box(98, "east")]),
                flown(2, "2025-09-17T02:40:00Z", "Kuaizhou-1A", [box(100)]),            # read from launch 1: right
                flown(3, "2026-01-17T02:40:00Z", "Kuaizhou-11", [box(103, "east")]),   # read from 1 and 2: wrong
                flown(4, "2026-02-17T02:40:00Z", "Kuaizhou-11", [box(100)])]            # shares launch 2's area: not read
        rows = R.cases_drop(past, {})
        self.assertEqual([(r["id"], r["vehicle"]["said"], r["vehicle"]["right"], r["vehicle"]["shared_by"]) for r in rows],
                         [("gcat:2", "Kuaizhou-1A", True, 1), ("gcat:3", "Kuaizhou-1A", False, 2)])
        cal = R.calibrate(past, {})["vehicle_drop"]
        self.assertEqual((cal["tol_nm"], cal["max_nm"], cal["all"]["k"], cal["all"]["n"]), (10, 1500, 1, 2))

    def test_the_committed_rates_carry_the_drop_call(self):
        cal = json.loads((ROOT / "history" / "repeat_cal.json").read_text(encoding="utf-8"))["vehicle_drop"]
        self.assertEqual(cal["tol_nm"], R.DROP_TOL_NM)
        self.assertGreaterEqual(cal["all"]["n"], R.MIN_CASES)


class FrozenAndScored(unittest.TestCase):
    CALL = {"made": True, "value": "Kuaizhou-1A", "p": 0.81, "lo": 0.7, "hi": 0.89, "right": 60, "cases": 74,
            "shared_by": 1, "inputs": ["drop distances"], "listed": "Kuaizhou-11", "agrees": False}

    def reading(self, call):
        r = {"id": "ll2:x", "ll2": "x", "status": "upcoming", "kind": "Orbital", "vehicle": "Kuaizhou-11", "pad": PAD,
             "time": "2026-12-21T18:37:00Z", "call": {"vehicle": call} if call else {}}
        return P.readings(r, [], [], None)["vehicle"]

    def test_a_call_made_is_the_reading(self):
        x = self.reading(self.CALL)
        self.assertEqual((x["made"], x["value"], x["listed"], x["p"]), (True, "Kuaizhou-1A", "Kuaizhou-11", 0.81))

    def test_no_call_leaves_the_listing(self):
        for call in (None, {"made": False, "state": "unclear", "why": "x", "listed": "Kuaizhou-11"}):
            x = self.reading(call)
            self.assertEqual((x["made"], x["state"], x["listed"]), (False, "schedule", "Kuaizhou-11"))

    def test_scored_against_what_flew(self):
        x = {**self.CALL, "predicted_at": "2026-12-20T00:00:00Z", "method": "launch-1.61"}
        hit = P.score_row("vehicle", x, {"vehicle": ("Kuaizhou-1A", "GCAT")})
        self.assertEqual((hit["predicted"], hit["listed"], hit["actual"], hit["agrees"], hit["verdict"], hit["brier"]),
                         ("Kuaizhou-1A", "Kuaizhou-11", "Kuaizhou-1A", False, "hit", 0.036))
        miss = P.score_row("vehicle", x, {"vehicle": ("Kuaizhou-11", "GCAT")})
        self.assertEqual((miss["verdict"], miss["brier"]), ("miss", 0.656))
        self.assertEqual(P.score_row("vehicle", x, {})["verdict"], "open")

    def test_the_key_names_the_version(self):
        self.assertEqual(P.CHANGED["vehicle"], "launch-1.61")


SCRIPT = r"""
const L = await import(%s);
const call = { made: true, value: "Kuaizhou-1A", p: 0.81, lo: 0.7, hi: 0.89, right: 60, cases: 74, shared_by: 1, tol_nm: 10,
  confidence: "low", why_confidence: "it rests on how far the areas lie from the pad", inputs: ["drop distances"], listed: "Kuaizhou-11", agrees: false };
const same = { made: true, value: "LM-2D", p: 0.97, lo: 0.93, hi: 0.99, right: 133, cases: 137, shared_by: 3, confidence: "moderate", inputs: ["repeat areas"], listed: "LM-2D", agrees: true };
console.log(JSON.stringify({
  differs: L.listedVehicleCall({ vehicle: "Kuaizhou-11", call: { vehicle: call } }),
  agrees: L.listedVehicleCall({ vehicle: "LM-2D", call: { vehicle: same } }),
  none: [L.listedVehicleCall({ vehicle: "LM-2D", call: { vehicle: { made: false, state: "unclear", why: "x" } } }), L.listedVehicleCall({ vehicle: "LM-2D" }), L.listedVehicleCall(null)],
}));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class CardWords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps(LC)], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_a_call_that_differs_from_the_listing(self):
        d = self.o["differs"]
        self.assertEqual(d["short"], "LL2 lists Kuaizhou-11; Launch's call: Kuaizhou-1A, very likely, 81%")
        self.assertFalse(d["agrees"])
        self.assertTrue(d["text"].startswith("Launch Library 2 lists Kuaizhou-11; Launch's call: Kuaizhou-1A, very likely, 81% (a different vehicle). "
                                             "No earlier launch used its closure areas; the one earlier launch from this site with closure areas at "
                                             "the same distances from the pad (within 10 NM) flew Kuaizhou-1A."))
        self.assertIn("60 of 74", d["text"])
        self.assertIn("how often Launch is right when it differs from the listing is scored as such calls are made", d["text"])

    def test_a_call_that_agrees(self):
        a = self.o["agrees"]
        self.assertEqual(a["short"], "LL2 lists LM-2D; Launch's call: LM-2D, almost certain, 97%")
        self.assertIn("(the same vehicle). All 3 earlier launches on its closure areas flew LM-2D.", a["text"])
        self.assertNotIn("differs from the listing", a["text"])

    def test_no_call_shows_nothing(self):
        self.assertEqual(self.o["none"], [None, None, None])


if __name__ == "__main__":
    unittest.main()
