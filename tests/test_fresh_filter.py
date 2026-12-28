"""The 'new since your last visit' filter (layers.js `fresh`, menu.js facet and words), run in Node."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
LY = (ROOT / "site_src" / "layers.js").as_uri()
MN = (ROOT / "site_src" / "menu.js").as_uri()
NODE = shutil.which("node")

SCRIPT = r"""
const L = await import(%s), M = await import(%s);
const now = "2026-12-21T12:00:00Z", s = (o) => ({ ...L.parse(""), ...o });
const win = [{ start: "2026-12-21T11:00:00Z", end: "2026-12-21T14:00:00Z" }];
const A = [{ source: "faa-nms", id: "A1/26 KZLA", state: "US", windows: win, isNew: true }, { source: "faa-nms", id: "A2/26 KZLA", state: "US", windows: win }];
const u1 = { status: "upcoming", ll2: "u1", actor: "US", kind: "Orbital", isNew: true }, u2 = { status: "upcoming", ll2: "u2", actor: "US", kind: "Orbital" };
const ctx = { now, records: [u1, u2], matches: [], unlisted: new Set(), areas: A.map((a, i) => ({ a, i, launches: [] })),
  launches: [u1, u2].map((r) => ({ id: r.ll2, actor: "US", net: "2026-12-21T20:00:00Z", precision: "Hour", rec: r, isNew: !!r.isNew })), recent: [] };
const f = M.facets(s({}), ctx, {});
console.log(JSON.stringify({
  parse: [L.parse("new=1").fresh, L.parse("").fresh, L.parse("new=0").fresh],
  query: [L.query(s({ fresh: true })), L.query(s({}))],
  area: A.map((a, i) => L.areaKept(a, [], s({ fresh: true }), now, new Set(), i)),
  areaOff: A.map((a, i) => L.areaKept(a, [], s({}), now, new Set(), i)),
  launch: [L.launchShown("US", null, s({ fresh: true }), now, "Hour", [], true), L.launchShown("US", null, s({ fresh: true }), now, "Hour", [], false), L.launchShown("US", null, s({}), now, "Hour", [])],
  tally: M.tally(s({ fresh: true }), ctx), facet: f["new-1"],
  words: [M.active(s({ fresh: true }), { since: "21 Dec, 5:00 AM CST" }), M.active(s({}))],
}));
"""

@unittest.skipUnless(NODE, "node not installed")
class FreshFilter(unittest.TestCase):
    def test_filter(self):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % (json.dumps(LY), json.dumps(MN))], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        self.assertEqual(o["parse"], [True, False, False])
        self.assertEqual(o["query"], ["new=1", ""])
        self.assertEqual(o["area"], [True, False])
        self.assertEqual(o["areaOff"], [True, True])
        self.assertEqual(o["launch"], [True, False, True])
        self.assertEqual(o["tally"], {"areas": 1, "launches": 1})
        self.assertEqual(o["facet"], {"areas": 1, "launches": 1})
        self.assertEqual(o["words"], [["New since 21 Dec, 5:00 AM CST"], []])

if __name__ == "__main__":
    unittest.main()
