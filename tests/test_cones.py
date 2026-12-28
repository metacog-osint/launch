"""Uncertainty cones round estimated paths (launch/cones.py, history/path_cones.json) and how the page draws and words
them (site_src/cones.js, livepaths.js, run in Node)."""
import json
import math
import pathlib
import shutil
import subprocess
import unittest

from launch import cones

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
PAD = [-120.611, 34.632]


def rec(path, **kw):
    return {"id": "ll2:x", "status": "upcoming", "pad": PAD, "path": {"az": 180.0, "nm": 1500, "basis": "b", **path}, **kw}


class Kinds(unittest.TestCase):
    def test_basis_of(self):
        self.assertEqual(cones.basis_of(rec({}, live={"closures": [{"role": "path"}]})), "areas")
        self.assertEqual(cones.basis_of(rec({}, live={"closures": [{"role": "coincidence"}]})), "orbit")
        self.assertEqual(cones.basis_of(rec({})), "orbit")
        for k in ("vehicle", "corridor", "site", "nearby"):
            self.assertEqual(cones.basis_of(rec({"fallback": k}, live={"closures": [{"role": "path"}]})), k)
        self.assertIsNone(cones.basis_of(rec({"az": None})))
        self.assertIsNone(cones.basis_of({**rec({}), "pad": None}))
        self.assertIsNone(cones.basis_of({"id": "x"}))


class Widths(unittest.TestCase):
    def test_quantile(self):
        self.assertIsNone(cones.quantile([]))
        self.assertEqual(cones.quantile([5.0]), 5.0)
        self.assertAlmostEqual(cones.quantile([0, 10]), 8.0)
        self.assertAlmostEqual(cones.quantile(list(range(11))), 8.0)

    def test_rounded_up_floored_capped_and_too_few(self):
        w = cones.widths({"areas": [0.1] * 10, "orbit": [3.2] * 9 + [50], "vehicle": [200.0] * 8, "site": [1.0] * 7})
        self.assertEqual(w["areas"], {"deg": cones.MIN_DEG, "n": 10, "measured": True})
        self.assertEqual(w["orbit"]["deg"], 4)   # the 80th percentile of ten is between the 8th and 9th: 3.2, rounded up
        self.assertEqual(w["vehicle"]["deg"], cones.MAX_DEG)
        # Too few to measure: the widest measured, and said so.
        self.assertEqual(w["site"], {"deg": cones.MAX_DEG, "n": 7, "measured": False})
        self.assertEqual(w["unlisted"], {"deg": cones.MAX_DEG, "n": 0, "measured": False})
        self.assertEqual(set(w), set(cones.KINDS))

    def test_negative_errors_count_by_size(self):
        self.assertEqual(cones.widths({"areas": [-9.0] * 8})["areas"]["deg"], 9)


class Attach(unittest.TestCase):
    TABLE = {"kinds": {"areas": {"deg": 9, "n": 17, "measured": True}, "orbit": {"deg": 9, "n": 600, "measured": True},
                       "vehicle": {"deg": 55, "n": 60, "measured": True}}}

    def test_scheduled_paths_only(self):
        up = rec({}, live={"closures": [{"role": "path"}]})
        weak = rec({"fallback": "vehicle"})
        flown = {**rec({}), "status": "launched"}
        prov = {**rec({}), "status": "launched", "provisional": True}
        odd = rec({"fallback": "corridor"})   # no width in the table
        n = cones.attach([up, weak, flown, prov, odd], self.TABLE)
        self.assertEqual(up["path"]["cone"], {"deg": 9, "by": "areas", "n": 17, "measured": True})
        self.assertEqual(weak["path"]["cone"]["deg"], 55)
        self.assertNotIn("cone", flown["path"])
        self.assertEqual(prov["path"]["cone"]["by"], "orbit")
        self.assertNotIn("cone", odd["path"])
        self.assertEqual(n, {"areas": 1, "vehicle": 1, "orbit": 1})

    def test_no_table_no_cone(self):
        r = rec({})
        self.assertEqual(cones.attach([r], None), {})
        self.assertNotIn("cone", r["path"])

    def test_committed_table(self):
        t = cones.load()
        self.assertIsNotNone(t, "history/path_cones.json is missing: run tools/backtest_cones.py --write")
        self.assertEqual(set(t["kinds"]), set(cones.KINDS))
        for k, w in t["kinds"].items():
            self.assertTrue(cones.MIN_DEG <= w["deg"] <= cones.MAX_DEG, k)
        # A weak estimate from flown history is never drawn tighter than one through closure areas.
        for k in ("vehicle", "corridor", "site", "nearby"):
            self.assertGreaterEqual(t["kinds"][k]["deg"], t["kinds"]["areas"]["deg"], k)


SCRIPT = """
import * as C from %s;
import * as N from %s;
import * as L from %s;
const pad = [-120.611, 34.632];
const line = N.estimatedLine(pad, { az: 180, nm: 1500 });
const ring = C.coneRing(line, 9);
const bent = C.coneRing(N.estimatedLine(pad, { az: 200, nm: 1500, via: [[-119, 30]] }), 20);
const dateline = C.coneRing(N.estimatedLine([170, 0], { az: 90, nm: 1500 }), 30);
const jumps = (r) => r.slice(1).some((c, i) => Math.abs(c[0] - r[i][0]) > 180);
const cone = { deg: 9, by: "areas", n: 17, measured: true };
const up = { status: "upcoming", pad, path: { az: 180, nm: 1500, basis: "b", cone }, live: { closures: [{ i: 0, role: "path" }] } };
console.log(JSON.stringify({
  closed: ring[0][0] === ring[ring.length - 1][0] && ring[0][1] === ring[ring.length - 1][1],
  n: ring.length, line: line.length, start: ring[0], far: [ring[line.length - 1], ring[line.length]],
  hw: C.halfWidth(1500, 9), hw0: C.halfWidth(0, 9),
  bent: !!bent && !jumps(bent), dateline: !!dateline && !jumps(dateline),
  none: [C.coneRing(line, 0), C.coneRing([pad], 9), C.coneRing(null, 9)],
  text: [C.coneText({ cone }), C.coneText({ cone: { deg: 60, by: "unlisted", n: 0, measured: false } }), C.coneText({})],
  card: L.pathText(up),
}));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class Page(unittest.TestCase):
    def test_ring_and_words(self):
        src = SCRIPT % tuple(json.dumps((ROOT / "site_src" / f).as_uri()) for f in ("cones.js", "notam.js", "livepaths.js"))
        r = subprocess.run([NODE, "--input-type=module", "-e", src], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        self.assertTrue(o["closed"])
        self.assertEqual(o["n"], 2 * o["line"] + 1)
        self.assertEqual(o["start"], PAD)   # no width at the pad
        self.assertAlmostEqual(o["hw0"], 0)
        # At 1,500 NM a 9 degree cone is about 227 NM either side (asin(sin(1500/R) sin 9 deg) R).
        self.assertAlmostEqual(o["hw"], 227.5, delta=1)
        (lw, ll), (rw, rl) = o["far"]
        self.assertAlmostEqual(ll, rl, delta=0.2)   # a path due south: the two edges at one latitude
        self.assertAlmostEqual(abs(lw - rw) * 60 * math.cos(math.radians(ll)) / 2, o["hw"], delta=3)
        self.assertTrue(o["bent"])
        self.assertTrue(o["dateline"])
        self.assertEqual(o["none"], [None, None, None])
        self.assertEqual(o["text"], [
            "Cone: 9° either side, the error four in five back-tested paths through closure areas fell within (17 tested).",
            "Cone: 60° either side, the widest measured: too few paths for a closure with no listed launch have been "
            "back-tested to measure their own.",
            ""])
        self.assertTrue(o["card"].endswith("Basis: b. " + o["text"][0]), o["card"])


if __name__ == "__main__":
    unittest.main()
