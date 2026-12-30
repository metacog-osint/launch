"""site_src/mynotes.js (a reader's own assessments, kept in the browser), run in Node. Skipped where Node is not
installed. Made-up notices and launches only."""
import json
import pathlib
import re
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE = (ROOT / "site_src" / "mynotes.js").as_uri()
NODE = shutil.which("node")

SCRIPT = """
import * as M from %s;
const mem = {}; const st = { getItem: (k) => mem[k] ?? null, setItem: (k, v) => { mem[k] = v; } };
const bad = { getItem: () => { throw new Error("off"); }, setItem: () => { throw new Error("off"); } };
const cl = (keys, x) => ({ about: { kind: "closure", keys, label: keys[0] }, changed: "2026-01-02T00:00:00Z", ...x });
const out = {};
const a = M.clean(cl(["A1/26 ZZZZ", "A2/26 ZZZZ"], { site: " Testland ", sure: "certain", source: "javascript:alert(1)", extra: 1, reason: "x".repeat(9000) }));
out.clean = { site: a.site, sure: a.sure, source: a.source, extra: "extra" in a, reason: a.reason.length, id: a.id, made: a.made };
out.nothing = [M.clean(cl(["A1/26 ZZZZ"], { sure: "high" })), M.clean({ site: "x" }), M.clean(null), M.clean(cl([], { site: "x" })), M.clean({ about: { kind: "other", keys: ["a"] }, site: "x" })];
out.stored = M.store([a], st); out.loaded = M.load(st).length; out.badLoad = M.load(bad); out.badStore = M.store([a], bad);
mem[M.KEY] = '{"not":"a list"}'; out.odd = M.load(st); mem[M.KEY] = "[1,null,{}]"; out.junk = M.load(st);
// the closure is found again by any of its notices; the edited note takes the old one's place under a new first key
out.find = [["A2/26 ZZZZ"], ["B9/26 ZZZZ"]].map((k) => (M.forKeys([a], k) || {}).id || null);
const b = M.clean(cl(["A0/26 ZZZZ", "A1/26 ZZZZ"], { site: "Elsewhere", changed: "2026-01-03T00:00:00Z" }));
out.put = M.put([a], b, a.id).map((n) => n.id); out.latest = M.forKeys([b, a], ["A1/26 ZZZZ"]).site;
const l = M.clean({ about: { kind: "launch", ll2: "abc", record: "upcoming:abc", label: "Test" }, payload: "P", changed: "2026-01-02T00:00:00Z" });
out.launch = [M.forLaunch([a, l], { id: "gcat:1", ll2: "abc" }), M.forLaunch([a, l], { id: "gcat:1", ll2: "xyz" }), M.forLaunch([a, l], { id: "gcat:1" }), M.forLaunch([l], null)].map((n) => !!n);
const back = M.fromFile(M.toFile([a, l]));
out.round = JSON.stringify(back) === JSON.stringify([a, l]);
const older = { ...a, site: "Old", changed: "2025-01-01T00:00:00Z" }, newer = { ...a, site: "New", changed: "2026-02-01T00:00:00Z" };
out.merge = [M.merge([a], [older, l]), M.merge([a], [newer])].map((m) => [m.changed, m.list.map((n) => n.site || n.payload)]);
try { M.fromFile('{"saved":[]}'); out.wrong = "read"; } catch (e) { out.wrong = e.message; }
const sites = [{ name: "Testland", lon: 10, lat: 0 }];
out.place = ["testland", "45.9N 63.3E", "-39.26, 177.86", "10S, 20W", "95, 10", "10, 190", "Site 51", ""].map((s) => { const p = M.place(s, sites); return p && [p.lon, p.lat]; });
const box = (x, y) => [[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]];
const ln = M.line({ name: "Testland", lon: 10, lat: 0 }, [{ key: "near", ring: box(14.5, -0.5) }, { id: "far", label: "B", ring: box(29.5, -0.5) }, { key: "none", ring: [] }]);
out.line = { rows: ln.rows, pad: ln.pad, first: ln.path[0], last: ln.path[ln.path.length - 1].map((v) => Math.round(v)) };
out.noline = [M.line(null, [{ key: "a", ring: box(0, 0) }]), M.line({ lon: 0, lat: 0 }, [])];
out.same = [M.samePlace({ lon: 10, lat: 0 }, [10.1, 0]), M.samePlace({ lon: 10, lat: 0 }, [20, 0]), M.samePlace(null, [0, 0]), M.samePlace({ lon: 1, lat: 1 }, null)];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class MyNotes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps(MODULE)],
                           capture_output=True, text=True, encoding="utf-8", timeout=60, cwd=ROOT)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.out = json.loads(r.stdout)

    def test_only_known_checked_fields_are_kept(self):
        c = self.out["clean"]
        self.assertEqual(c, {"site": "Testland", "sure": "", "source": "", "extra": False, "reason": 2000,
                             "id": "closure:A1/26 ZZZZ", "made": "2026-01-02T00:00:00Z"})
        self.assertEqual(self.out["nothing"], [None] * 5)

    def test_storage_that_is_off_or_odd_is_an_empty_list(self):
        o = self.out
        self.assertEqual((o["stored"], o["loaded"], o["badLoad"], o["badStore"]), (True, 1, [], False))
        self.assertEqual((o["odd"], o["junk"]), ([], []))

    def test_a_note_finds_its_closure_and_its_launch(self):
        o = self.out
        self.assertEqual(o["find"], ["closure:A1/26 ZZZZ", None])
        self.assertEqual(o["put"], ["closure:A0/26 ZZZZ"])
        self.assertEqual(o["latest"], "Elsewhere")
        self.assertEqual(o["launch"], [True, False, False, False])

    def test_export_and_import(self):
        o = self.out
        self.assertTrue(o["round"])
        self.assertEqual(o["merge"], [[1, ["Testland", "P"]], [1, ["New"]]])
        self.assertEqual(o["wrong"], "it holds no notes exported from Launch")

    def test_site_and_line(self):
        o = self.out
        self.assertEqual(o["place"], [[10, 0], [63.3, 45.9], [177.86, -39.26], [-20, -10], None, None, None, None])
        self.assertEqual([(r["key"], r["az"], r["nm"]) for r in o["line"]["rows"]], [("near", 90, 300), ("far area B", 90, 1201)])
        self.assertEqual((o["line"]["first"], o["line"]["last"][1]), ([10, 0], 0))
        self.assertGreaterEqual(o["line"]["last"][0], 30)
        self.assertEqual(o["noline"], [None, None])
        self.assertEqual(o["same"], [True, False, False, False])


class NothingLeavesTheBrowser(unittest.TestCase):
    def test_the_notes_code_makes_no_request(self):
        for name in ("mynotes.js", "notecard.js", "notesend.js"):
            code = (ROOT / "site_src" / name).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\bfetch\b|XMLHttpRequest|sendBeacon|WebSocket|innerHTML|location\.", code), name)


if __name__ == "__main__":
    unittest.main()
