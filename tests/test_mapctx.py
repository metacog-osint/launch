"""The Live map's selection and right-click menu logic (site_src/mapctx.js), run in Node: the keys a pick
highlights, past closure areas that held a point, launches with similar paths, and a site's records and History
address (21 Dec 2026)."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MC = (ROOT / "site_src" / "mapctx.js").as_uri()
NT = (ROOT / "site_src" / "notam.js").as_uri()
NODE = shutil.which("node")

SCRIPT = r"""
const M = await import(%s), N = await import(%s);
const sq = (lon, lat, d = 1) => [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]];
const anti = [[179, -1], [-179, -1], [-179, 1], [179, 1], [179, -1]];   // across the antimeridian
const out = {};
out.inRing = [M.inRing([0, 0], sq(0, 0)), M.inRing([2, 0], sq(0, 0)), M.inRing([180, 0], anti), M.inRing([-179.5, 0.5], anti),
  M.inRing([178, 0], anti), M.inRing([0, 0], [[0, 0], [1, 1]]), M.inRing([0.3, 0.3], [[0, 0], [1, 0], [0, 1], [0, 0]]), M.inRing([0.9, 0.9], [[0, 0], [1, 0], [0, 1], [0, 0]]),
  // A wide Atlantic ring (100 W to 10 W) and points near its antipode or inside it; a ring drawn past 180.
  M.inRing([132, 27], [[-100, 20], [-10, 20], [-10, 30], [-100, 30], [-100, 20]]), M.inRing([-50, 25], [[-100, 20], [-10, 20], [-10, 30], [-100, 30], [-100, 20]]),
  M.inRing([-178.5, 0], [[178, -1], [182, -1], [182, 1], [178, 1], [178, -1]])];

// Records: a launch with a stored closure and a NotamForChina area over (10, 10); an older launch with a Joey0609
// area there (two rings, one elsewhere) and the same ring again under the forum (one area, listed once); a notice
// set charted there; a scheduled launch with a closure there (not past); one with nothing there.
const recs = [
  { id: "a", status: "launched", time: "2025-03-01T10:00:00Z", label: "A", actor: "CN",
    closures: [{ ring: sq(10, 10), area: "A1/25 ZGZU", window: ["2025-03-01T09:00:00Z", "2025-03-01T11:00:00Z"] }],
    nfc_notices: [{ number: "A2/25", ring: sq(10, 10, 2), start: null }] },
  { id: "b", status: "launched", time: "2024-06-01T10:00:00Z", label: "B", actor: "CN",
    joey_notices: [{ number: "B1/24", start: "2024-05-31T23:00:00Z", rings: [sq(10, 10, 0.5), sq(40, 40)] }],
    forum_notices: [{ number: "B1/24", start: "2024-05-31T23:00:00Z", rings: [sq(10, 10, 0.5)] }] },
  { id: "n", status: "notice", time: null, label: "set", actor: "CN", chart: ["c1"] },
  { id: "u", status: "upcoming", time: "2026-12-30T00:00:00Z", closures: [{ ring: sq(10, 10), area: "U1" }] },
  { id: "z", status: "launched", time: "2026-01-01T00:00:00Z", closures: [{ ring: sq(50, 50), area: "Z1" }] },
];
const events = { c1: [{ id: "c1", time: "2023-02-02T02:00:00Z", label: "charted", areas: [{ ring: sq(10, 10, 3), notam: "C9/23" }],
  notams: [{ number: "C9/23", start: "2023-02-01T22:00:00Z" }] }] };
const eventsOf = (r) => (r.chart || []).flatMap((id) => events[id] || []);
const hits = M.closuresAt([10, 10], recs, eventsOf);
out.hits = hits.map((h) => [h.r.id, h.src, h.label, h.start]);
out.ringsB = M.noticeRings(recs[1], []).map((n) => [n.src, n.label]);

// Lines and headings.
const east = N.greatCircle(0, 0, 90, 600), north = N.greatCircle(0, 0, 0, 600);
out.heading = [M.pathHeading(east), M.pathHeading(north), M.pathHeading([[0, 0]]), M.pathHeading([[0, 0], [0, 1]], 300)];
out.lineNm = [M.lineNm([5, 1], east), M.lineNm([-1, 0], east)];
out.nearest = M.nearestLine([0.5, 8], [{ key: "e", line: east }, { key: "n", line: north }, { key: "x", line: [] }]);
out.nearestNone = M.nearestLine([0, 0], []);

// Similar paths from a pad at (0, 0) heading east: same pad east (hit), 30 NM away heading 95 (hit), same pad
// heading 110 (miss), 200 NM away heading east (miss), upcoming (miss), the launch itself (skipped), no path (miss).
const P = (id, pad, az, extra = {}) => ({ id, status: "launched", pad, path: { az, nm: 800 }, time: "2025-01-0" + (id.length %% 9 + 1) + "T00:00:00Z", ...extra });
const pool = [P("s1", [0, 0], 90), P("s22", [0.5, 0], 95, { inc: 5 }), P("x1", [0, 0], 110), P("x2", [3.5, 0], 90),
  P("up", [0, 0], 90, { status: "upcoming" }), P("self", [0, 0], 90), { id: "np", status: "launched", pad: [0, 0] }];
const lineOf = (r) => (r.path ? N.estimatedLine(r.pad, r.path) : null);
const sim = M.similarPaths(east, pool, lineOf, { skip: "self" });
out.sim = { heading: Math.round(sim.heading), at: Math.round(sim.at), rows: sim.rows.map((x) => [x.r.id, Math.round(x.diff), Math.round(x.padNm)]) };
out.simNone = M.similarPaths([[0, 0]], pool, lineOf);

// Sites.
const sites = [{ name: "Here", lon: 0, lat: 0 }, { name: "There", lon: 1, lat: 0 }];
out.site = [M.nearestSite([0.1, 0], sites, 30), M.nearestSite([0.6, 0], sites, 30), M.nearestSite([5, 5], sites, 30)].map((x) => x && [x.site.name, Math.round(x.nm)]);
const S = [
  { id: "1", status: "launched", site: "Here", vehicle: "LM-2C", programmes: ["Yaogan"], time: "2024-02-01T01:00:00Z", pad: [0, 0], path: { az: 90, nm: 500 } },
  { id: "2", status: "launched", site: "Here", vehicle: "LM-2C", programmes: ["Shiyan"], time: "2025-02-01T01:00:00Z", pad: [0, 0], path: { az: 90, nm: 500 } },
  { id: "3", status: "launched", site: "Here", vehicle: "LM-4C", programmes: ["Yaogan"], time: "2026-02-01T01:00:00Z", closures: [{ ring: sq(0, 0) }] },
  { id: "4", status: "launched", site: "Here", vehicle: "LM-4C", programmes: [], time: "2026-03-01T01:00:00Z" },           // nothing to draw: listed
  { id: "5", status: "notice", site: "Here", time: null, chart: ["c1"] },
  { id: "6", status: "upcoming", site: "Here", vehicle: "LM-2C", time: "2026-12-30T00:00:00Z", pad: [0, 0], path: { az: 90, nm: 500 } },
  { id: "7", status: "launched", site: "There", vehicle: "LM-2C", time: "2025-01-01T00:00:00Z", pad: [1, 0], path: { az: 90, nm: 500 } },
];
const ids = (f) => M.siteRecords(S, "Here", f).map((r) => r.id);
out.siteRecs = [ids({}), ids({ veh: "LM-2C" }), ids({ prog: "Yaogan" }), ids({ from: "2025-01-01" }), ids({ to: "2025-12-31" }), ids({ from: "2025-01-01", to: "2025-12-31", veh: "LM-2C" })];
out.choices = M.siteChoices(S, "Here");
out.drawable = S.map((r) => M.drawable(r, eventsOf));
out.href = [M.siteHref("Here"), M.siteHref("Jiuquan", { veh: "LM-2C", prog: "Yaogan", from: "2025-01-01", to: "2025-12-31" })];

// Selection keys.
const byKey = new Map();
const L1 = { id: "u1", ll2: "L1", live: { closures: [{ i: 0, role: "path" }, { i: 1, role: "pad" }, { i: 2, role: "coincidence" }] } };
byKey.set("path:u1", { kind: "launch", r: L1 });
byKey.set("pad:L1", { kind: "pad", r: L1, u: {} });
byKey.set("live:A:0", { kind: "live", a: {}, launches: [L1] });
byKey.set("live:B:1", { kind: "live", a: {}, launches: [L1] });
byKey.set("live:C:2", { kind: "live", a: {}, launches: [] });
byKey.set("recent:g1", { kind: "recent", r: { id: "g1" } });
byKey.set("stack:0", { kind: "stack", keys: ["pad:L1", "recent:g1"] });
const areaKey = (i) => ["live:A:0", "live:B:1", "live:C:2"][i] || null;
const rk = (k) => { const s = M.relatedKeys(k, byKey, areaKey); return { main: s.main.sort(), tied: s.tied.sort() }; };
out.keys = { launch: rk("path:u1"), pad: rk("pad:L1"), area: rk("live:A:0"), lone: rk("live:C:2"), recent: rk("recent:g1"), stack: rk("stack:0"), none: rk("nope") };
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class MapContextTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % (json.dumps(MC), json.dumps(NT))],
                           capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_point_in_ring_across_the_antimeridian(self):
        self.assertEqual(self.o["inRing"], [True, False, True, True, False, False, True, False, False, True, True])

    def test_past_closures_at_a_point_newest_first(self):
        # The scheduled launch is left out; the forum's copy of Joey0609's ring (same NOTAM, same ring) is one; the
        # charted area takes its NOTAM's start; a stored closure its window's start; NotamForChina the launch time.
        self.assertEqual(self.o["hits"], [
            ["a", "nfc_notices", "A2/25", "2025-03-01T10:00:00Z"],
            ["a", "closures", "A1/25 ZGZU", "2025-03-01T09:00:00Z"],
            ["b", "joey_notices", "B1/24", "2024-05-31T23:00:00Z"],
            ["n", "chart", "C9/23", "2023-02-01T22:00:00Z"],
        ])
        self.assertEqual(self.o["ringsB"], [["joey_notices", "B1/24"], ["joey_notices", "B1/24"]])

    def test_headings_and_distances(self):
        h = self.o["heading"]
        self.assertAlmostEqual(h[0], 90, delta=0.5)
        self.assertAlmostEqual(h[1], 0, delta=0.5)
        self.assertIsNone(h[2])
        self.assertAlmostEqual(h[3], 0, delta=0.5)          # a line shorter than 300 NM: its own end
        self.assertAlmostEqual(self.o["lineNm"][0], 60, delta=1)   # 1 degree north of the line
        self.assertAlmostEqual(self.o["lineNm"][1], 60, delta=1)   # 1 degree behind its start
        self.assertEqual(self.o["nearest"]["key"], "n")
        self.assertAlmostEqual(self.o["nearest"]["nm"], 30, delta=1)
        self.assertIsNone(self.o["nearestNone"])

    def test_similar_paths(self):
        s = self.o["sim"]
        self.assertEqual((s["heading"], s["at"]), (90, 300))
        self.assertEqual(s["rows"], [["s1", 0, 0], ["s22", 5, 30]])
        self.assertEqual(self.o["simNone"], {"heading": None, "at": 0, "rows": []})

    def test_sites(self):
        self.assertEqual(self.o["site"], [["Here", 6], ["There", 24], None])
        self.assertEqual(self.o["siteRecs"], [["4", "3", "2", "1", "5"], ["2", "1"], ["3", "1"], ["4", "3", "2"], ["2", "1"], ["2"]])
        self.assertEqual(self.o["drawable"], [True, True, True, False, True, True, True])
        self.assertEqual(self.o["choices"], {"veh": [["LM-2C", 2], ["LM-4C", 2]], "prog": [["Yaogan", 2], ["Shiyan", 1]]})
        self.assertEqual(self.o["href"][0], "#history?st=launched%7Cnotice&site=Here&from=")
        self.assertEqual(self.o["href"][1], "#history?st=launched%7Cnotice&site=Jiuquan&veh=LM-2C&prog=Yaogan&from=2025-01-01&to=2025-12-31")

    def test_selection_keys(self):
        k = self.o["keys"]
        # A launch: its path, pad and the marker its pad shares; its path and pad closures, not the time-only one.
        self.assertEqual(k["launch"], {"main": ["pad:L1", "path:u1", "stack:0"], "tied": ["live:A:0", "live:B:1"]})
        self.assertEqual(k["pad"], k["launch"])
        self.assertEqual(k["area"], {"main": ["live:A:0"], "tied": ["pad:L1", "path:u1", "stack:0"]})
        self.assertEqual(k["lone"], {"main": ["live:C:2"], "tied": []})
        self.assertEqual(k["recent"], {"main": ["recent:g1", "stack:0"], "tied": []})
        self.assertEqual(k["stack"], {"main": ["pad:L1", "path:u1", "recent:g1", "stack:0"], "tied": ["live:A:0", "live:B:1"]})
        self.assertEqual(k["none"], {"main": [], "tied": []})


if __name__ == "__main__":
    unittest.main()
