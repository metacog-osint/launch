"""site_src/fresh.js: the ids seen last visit, the baseline kept for the tab's session, and what is new (Node)."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FR = (ROOT / "site_src" / "fresh.js").as_uri()
NODE = shutil.which("node")

SCRIPT = r"""
const F = await import(%s);
const mem = () => { const m = {}; return { getItem: (k) => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = String(v); }, removeItem: (k) => { delete m[k]; } }; };
const A1 = [{ id: "A1/26 KZLA" }, { key: "navarea-1" }, { id: "FDC 6/1" }], L1 = [{ ll2: "u1" }, { ll2: "u2" }];
const A2 = [...A1, { id: "A2/26 KZLA" }], L2 = [...L1, { ll2: "u3" }];
const local = mem(), session = mem(), out = {};
const c1 = F.idsOf(A1, L1);
out.first = F.baseline(c1, "2026-12-20T10:00:00Z", local, session);            // first visit: null
const c2 = F.idsOf(A2, L2);
const sess2 = mem();
const b = F.baseline(c2, "2026-12-21T10:00:00Z", local, sess2);                 // second visit
out.at = b.at;
const n = F.newOnes(c2, b);
out.newAreas = [...n.areas]; out.newLaunches = [...n.launches];
const again = F.baseline(c2, "2026-12-21T10:05:00Z", local, sess2);             // a reload in the same tab
out.reloadAt = again.at; out.reloadNew = [...F.newOnes(c2, again).areas];
out.saved = JSON.parse(local.getItem("launch.seen")).at;
out.noStore = F.baseline(c2, "x", { getItem() { throw new Error("no"); } }, null);
out.dedupe = F.idsOf([{ id: "b" }, { id: "a" }, { id: "b" }, {}], []).areas;
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "node not installed")
class FreshTests(unittest.TestCase):
    def test_diff_and_baseline(self):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps(FR)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        self.assertIsNone(o["first"])
        self.assertEqual(o["at"], "2026-12-20T10:00:00Z")
        self.assertEqual(o["newAreas"], ["A2/26 KZLA"])
        self.assertEqual(o["newLaunches"], ["u3"])
        self.assertEqual(o["reloadAt"], "2026-12-20T10:00:00Z")
        self.assertEqual(o["reloadNew"], ["A2/26 KZLA"])
        self.assertEqual(o["saved"], "2026-12-21T10:00:00Z")
        self.assertIsNone(o["noStore"])
        self.assertEqual(o["dedupe"], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
