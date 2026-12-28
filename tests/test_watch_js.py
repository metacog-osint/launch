"""site_src/watch.js (an area watched in this browser), run in Node. Skipped where Node is not installed. Made-up
notices only."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WATCH = (ROOT / "site_src" / "watch.js").as_uri()
NODE = shutil.which("node")

SCRIPT = """
import * as W from %s;
const mem = {}; const st = { getItem: (k) => mem[k] ?? null, setItem: (k, v) => { mem[k] = v; } };
const bad = { getItem: () => { throw new Error("off"); }, setItem: () => { throw new Error("off"); } };
const box = (lat, lon, d = 0.5) => [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]];
const n = (number, ring, first, extra) => ({ number, fir: "ZZZZ", start: "2026-02-01T00:00:00Z", end: "2026-02-01T04:00:00Z",
  rings: ring ? [ring] : [], first_seen: first, ...(extra || {}) });
const doc = { notices: [
  n("A1", box(30, -80), "2026-01-20T00:00:00Z"),
  n("A2", box(31.9, -80), "2026-01-25T00:00:00Z", { off_live: "missile firing", cancelled_by: "A9", cancel_issued: "2026-01-26T00:00:00Z" }),
  n("A3", box(40, -80), "2026-01-25T00:00:00Z"),
  n("A4", box(30, -80), "2025-12-01T00:00:00Z"),
  n("A5", null, "2026-01-25T00:00:00Z"),
] };
const out = {};
out.inside = W.ringNm(30, -80, box(30, -80));
out.edge = Math.round(W.ringNm(32, -80, box(30, -80)));
out.anti = W.ringNm(0.5, 180, [[179.5, 0], [-179.5, 0], [-179.5, 1], [179.5, 1], [179.5, 0]]);
out.none = W.ringNm(0, 0, [[0, 0]]);
const w = { lat: 30, lon: -80, nm: 100, seen: "2026-01-22T00:00:00Z" };
out.m = W.matches(doc, w, "2026-01-31T00:00:00Z").map((m) => [m.number, m.nm, m.isNew, !!m.cancelled, m.offLive]);
out.first = W.matches(doc, { lat: 30, lon: -80, nm: 100 }, "2026-01-31T00:00:00Z").map((m) => m.isNew);
out.bad = [W.clean({ lat: 91, lon: 0 }), W.clean({ lat: 0, lon: 0, nm: 5000 }), W.clean("x"), W.clean({ lat: "10", lon: "20" })];
out.stored = W.store(W.looked(w, "2026-01-31T00:00:00Z"), st); out.loaded = W.load(st);
out.badLoad = W.load(bad); out.badStore = W.store(w, bad);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class WatchJs(unittest.TestCase):
    def test_watch(self):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps(WATCH)], capture_output=True, text=True,
                           timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        self.assertEqual(o["inside"], 0)
        self.assertEqual(o["edge"], 90)
        self.assertEqual(o["anti"], 0)
        self.assertIsNone(o["none"])
        self.assertEqual(o["m"], [["A2", 84, True, True, "missile firing"], ["A1", 0, False, False, None]])
        self.assertEqual(o["first"], [False, False])
        self.assertEqual(o["bad"][:3], [None, None, None])
        self.assertEqual(o["bad"][3], {"lat": 10, "lon": 20, "nm": 100})
        self.assertTrue(o["stored"])
        self.assertEqual(o["loaded"], {"lat": 30, "lon": -80, "nm": 100, "seen": "2026-01-31T00:00:00Z"})
        self.assertIsNone(o["badLoad"])
        self.assertFalse(o["badStore"])


if __name__ == "__main__":
    unittest.main()
