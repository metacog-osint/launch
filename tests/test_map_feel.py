"""The onward ground track (site_src/track.js), the settings kept between visits (site_src/prefs.js) and the Live
map's closure and launch filters added 9 Dec 2026 (site_src/layers.js), run in Node."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "site_src"
NODE = shutil.which("node")

SCRIPT = r"""
const T = await import(%s), P = await import(%s), L = await import(%s);
const mem = () => { const m = new Map(); return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k) }; };
const eq = T.track([0, 0], 90, { km: 400, arc: 180 });
const cape = T.track([-80.58, 28.56], 46.1, { km: 400, arc: 180 });
const known = T.track([-80.58, 28.56], 46.1, { km: 400, arc: 180, inc: 43 });
const south = T.track([-120.61, 34.63], 189.4, { km: 600, arc: 180 });
const line = [[-120.61, 34.63], [-120.7, 34.0], [-120.8, 33.4]];
const on = T.onward(line, { orbit: "SSO / polar" }), gto = T.onward(line, { orbit: "GTO / GEO" });
const read = T.onward(line, { orbit: "SSO / polar", inc: 97.5, incFrom: "areas" });
const st = mem();
P.save("live", "src=notam&launch=abc&q=zbpe&within=3", st);
P.save("hist", "#history?veh=Falcon 9&st=launched&sel=gcat:1&from=2026-01-01&to=2026-02-01&cmp=a|b&near=1,2", st);
const anyDate = P.historyQuery("st=launched&from=&site=X");
const now = "2026-12-09T12:00:00Z";
const s = (o) => ({ ...L.parse(""), ...o });
const area = (o) => ({ source: "faa-nms", key: "A4754/26 ZBPE", state: "CN", regions: ["YELLOW SEA"], windows: [{ start: "2026-12-09T00:00:00Z", end: "2026-12-09T18:00:00Z" }], ...o });
const un = new Set(["B1/26 RJJJ"]);
const recs = [
  { status: "upcoming", ll2: "u1", site: "Vandenberg", pad_name: "SLC-4E", ll2_vehicle: "Falcon 9 Block 5", vehicle: "Falcon 9", orbit: "LEO", live: { closures: [{ i: 0, level: "time and place", role: "path" }] } },
  { status: "upcoming", ll2: "u2", site: "Taiyuan", pad_name: "LC-9", ll2_vehicle: "Long March 4B", vehicle: "LM-4B", live: { closures: [{ i: 1, level: "time", role: "coincidence" }] } },
];
const out = {
  eqEnd: eq.coords[eq.coords.length - 1], eqInc: eq.inc, eqLat: Math.max(...eq.coords.map((c) => Math.abs(c[1]))),
  capeInc: cape.inc, capeFrom: cape.from, capeTop: Math.max(...cape.coords.map((c) => c[1])), capeStart: cape.coords[0],
  knownInc: known.inc, knownFrom: known.from, knownTop: Math.max(...known.coords.map((c) => c[1])),
  southInc: south.inc, southLow: Math.min(...south.coords.map((c) => c[1])), southSecond: south.coords[1][1] < south.coords[0][1],
  steps: Math.max(...cape.coords.slice(1).map((c, i) => Math.abs(c[0] - cape.coords[i][0]))),
  on: [on.km, on.arc, on.parking, on.coords.length], gto: [gto.km, gto.arc, gto.parking],
  // Starship Flight 16's estimate of 18 Dec 2026: west from Starbase on 285.6 deg, its areas' reading 32.4 deg.
  west: T.onward([[-97.158, 25.997], [-117.911, 29.515]], { orbit: "LEO", inc: 32.4, incFrom: "areas" }),
  westOwn: T.onward([[-97.158, 25.997], [-117.911, 29.515]], { orbit: "LEO" }) !== null,
  sub: T.onward(line, { orbit: "Suborbital" }), short: T.onward([[0, 0]], { orbit: "LEO" }), turns: T.onward(line, { orbit: "LEO", turns: 2 }).arc,
  fade: T.fade(cape.coords).map((p) => [p.coords.length, p.o]), fadeJoin: T.fade(cape.coords)[0].coords.at(-1).join() === T.fade(cape.coords)[1].coords[0].join(),
  period: Math.round(T.periodMin(400) * 10) / 10, words: T.words(on), wordsGto: T.words(gto), readInc: read.inc, readFrom: read.from, wordsRead: T.words(read),
  spaceEast: Math.round(T.spaceHeading(0, 90, 400)), spaceNorth: Math.round(T.spaceHeading(0, 0, 400) * 10) / 10,
  prefs: P.load(st), anyDate, blank: P.load(mem()), cleared: (P.clear(st), P.load(st)), any: P.any(st),
  bad: (() => { const b = mem(); b.setItem(P.KEY, "{not json"); return P.load(b); })(),
  dq: L.query(L.parse("")), rt: L.query(L.parse("rel=tied,unlisted&iss=CN&q=zbpe yellow&veh=Falcon 9 Block 5&orb=LEO&pad=SLC-4E")),
  relJunk: L.parse("rel=bogus").rel, relNone: L.parse("rel=none").rel,
  issuer: [L.issuer({ state: "JP" }), L.issuer({ source: "faa-tfr" }), L.issuer({ source: "cordon-navwarn" }), L.issuer({ source: "faa-nms" })],
  rel: [L.relOf(area({}), [{}], un), L.relOf(area({ key: "B1/26 RJJJ" }), [], un), L.relOf(area({}), [], un)],
  shown: [
    L.areaShown(area({}), [], s({}), now, un),
    L.areaShown(area({}), [], s({ rel: ["tied"] }), now, un),
    L.areaShown(area({}), [{ actor: "CN" }], s({ rel: ["tied"] }), now, un),
    L.areaShown(area({ key: "B1/26 RJJJ" }), [], s({ rel: ["unlisted"] }), now, un),
    L.areaShown(area({}), [], s({ iss: "CN" }), now, un),
    L.areaShown(area({}), [], s({ iss: "JP" }), now, un),
    L.areaShown(area({}), [], s({ q: "zbpe yellow" }), now, un),
    L.areaShown(area({}), [], s({ q: "zbpe pacific" }), now, un),
    L.areaShown(area({}), [], s({ q: "A4754" }), now, un),
    L.areaShown(area({}), [], s({ show: ["paths"] }), now, un),
    L.areaKept(area({}), [], s({ show: ["paths"] }), now, un),
  ],
  focus: [L.focus(s({}), recs, [], []), L.focus(s({ veh: "Falcon 9 Block 5" }), recs, [], []), L.focus(s({ orb: "Not known" }), recs, [], []), L.focus(s({ pad: "Taiyuan · LC-9", match: "place" }), recs, [], [])]
    .map((f) => f && { launches: [...f.launches], areas: [...f.areas] }),
  settled: L.settle(s({ veh: "Gone", orb: "LEO", iss: "ZZ", pad: "SLC-4E" }), [], [], { veh: ["", "Falcon 9 Block 5"], orb: ["", "LEO"], iss: ["", "CN"] }),
  narrowed: [L.closuresNarrowed(s({})), L.closuresNarrowed(s({ q: "x" })), L.closuresNarrowed(s({ rel: ["tied"] })), L.closuresNarrowed(s({ show: ["areas"] })), L.narrowed(s({ pad: "x" }))],
  recent: [L.recentShown({ actor: "US", site: "Vandenberg", vehicle: "Falcon 9" }, s({ show: ["recent"], veh: "Falcon 9" })), L.recentShown({ actor: "US", site: "Vandenberg", vehicle: "Falcon 9" }, s({ show: ["recent"], veh: "Electron" }))],
};
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class MapFeel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        uris = tuple(json.dumps((SRC / n).as_uri()) for n in ("track.js", "prefs.js", "layers.js"))
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % uris], capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_equatorial_track_lags_by_the_earths_turn(self):
        o = self.o
        # Half a turn at 400 km takes about 46.2 minutes, in which the Earth turns about 11.6 degrees.
        self.assertAlmostEqual(o["period"], 92.4, delta=0.3)
        self.assertAlmostEqual(o["eqEnd"][0], 180 - 11.6, delta=0.3)
        self.assertLess(o["eqLat"], 0.2)
        self.assertLess(o["eqInc"], 0.2)

    def test_heading_gives_the_inclination_and_the_track_stays_inside_it(self):
        o = self.o
        self.assertEqual(o["capeFrom"], "heading")
        # 46.1 degrees over the ground from the Cape is about 48.4 in space, which gives 49 degrees.
        self.assertTrue(48.5 < o["capeInc"] < 49.5, o["capeInc"])
        self.assertAlmostEqual(o["capeTop"], o["capeInc"], delta=0.3)
        self.assertEqual(o["capeStart"], [-80.58, 28.56])
        self.assertLess(o["steps"], 3)                            # no jump in longitude: one unbroken line
        self.assertEqual(o["spaceEast"], 90)
        self.assertTrue(3 < o["spaceNorth"] < 4.5, o["spaceNorth"])  # due north over the ground is east of north in space

    def test_known_inclination_wins_and_the_line_eases_to_it(self):
        o = self.o
        self.assertEqual((o["knownInc"], o["knownFrom"]), (43, "payloads"))
        self.assertTrue(43 <= o["knownTop"] < 46, o["knownTop"])

    def test_south_going_polar_track(self):
        o = self.o
        self.assertTrue(o["southSecond"])
        self.assertTrue(95 < o["southInc"] < 101, o["southInc"])
        self.assertLess(o["southLow"], -75)

    def test_models_by_orbit_class(self):
        o = self.o
        self.assertEqual(o["on"][:3], [600, 180, False])
        self.assertEqual(o["on"][3], 361)
        self.assertEqual(o["gto"], [250, 90, True])
        self.assertIsNone(o["sub"])
        self.assertIsNone(o["short"])
        self.assertEqual(o["turns"], 360)
        self.assertIn("circular 600 km orbit", o["words"])
        self.assertIn("parking orbit", o["wordsGto"])
        self.assertEqual((o["readInc"], o["readFrom"]), (97.5, "areas"))
        self.assertIn("inclined 97.5", o["wordsRead"])
        self.assertIn("(read from the bearing of its farthest closure area, corrected", o["wordsRead"])

    def test_no_track_where_the_heading_and_the_inclination_go_opposite_ways_round(self):
        # easing from a retrograde heading to a prograde reading would turn the line back over the United States
        self.assertIsNone(self.o["west"])
        self.assertTrue(self.o["westOwn"])

    def test_fade_parts_join(self):
        o = self.o
        self.assertEqual(len(o["fade"]), 6)
        self.assertEqual(sum(n - 1 for n, _ in o["fade"]), 360)
        self.assertTrue(all(a[1] > b[1] for a, b in zip(o["fade"], o["fade"][1:])))
        self.assertTrue(o["fadeJoin"])

    def test_prefs_keep_settings_and_drop_one_visit_choices(self):
        o = self.o
        self.assertEqual(o["prefs"], {"live": "src=notam&within=3", "hist": "st=launched&veh=Falcon+9"})
        self.assertEqual(o["anyDate"], "from=&site=X&st=launched")
        self.assertEqual(o["blank"], {"live": "", "hist": ""})
        self.assertEqual(o["cleared"], {"live": "", "hist": ""})
        self.assertFalse(o["any"])
        self.assertEqual(o["bad"], {"live": "", "hist": ""})

    def test_new_filters_in_the_address(self):
        o = self.o
        self.assertEqual(o["dq"], "")
        self.assertEqual(o["rt"], "rel=tied,unlisted&iss=CN&q=zbpe+yellow&veh=Falcon+9+Block+5&orb=LEO&pad=SLC-4E")
        self.assertEqual(o["relJunk"], ["tied", "unlisted", "other"])
        self.assertEqual(o["relNone"], [])

    def test_closure_filters(self):
        o = self.o
        self.assertEqual(o["issuer"], ["JP", "US", "nav", "none"])
        self.assertEqual(o["rel"], ["tied", "unlisted", "other"])
        self.assertEqual(o["shown"], [True, False, True, True, True, False, True, False, True, False, True])
        self.assertEqual(o["narrowed"], [False, True, True, False, True])

    def test_launch_filters(self):
        o = self.o
        self.assertIsNone(o["focus"][0])
        self.assertEqual(o["focus"][1], {"launches": ["u1"], "areas": [0]})
        self.assertEqual(o["focus"][2], {"launches": ["u2"], "areas": [1]})
        self.assertEqual(o["focus"][3], {"launches": ["u2"], "areas": []})
        s = o["settled"]
        self.assertEqual((s["veh"], s["orb"], s["iss"], s["pad"]), ("", "LEO", "", "SLC-4E"))
        self.assertEqual(o["recent"], [True, False])


if __name__ == "__main__":
    unittest.main()
