"""site_src/orbitlinks.js (links from Launch to Orbit's imaging page and predicted reentries), run in Node on the
committed pad history and made-up areas. Skipped where Node is not installed."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
OL = (ROOT / "site_src" / "orbitlinks.js").as_uri()
NODE = shutil.which("node")

SCRIPT = r"""
const L = await import(%s);
const pads = %s;
console.log(JSON.stringify({
  pads: pads.map((c) => [c.site, (L.imagingPlace(c.pad) || {}).id || null]),
  odd: [L.imagingPlace(null), L.imagingPlace([]), L.imagingPlace(["x", 1]), L.imagingPlace([0, 0])],
  ids: L.IMAGING_PLACES.map((p) => p.id),
  byId: [(L.placeById("Jiuquan") || {}).name, L.placeById("nowhere"), L.placeById(null)],
  reentry: [
    L.isReentry({ label: "DANGEROUS AREA FOR REENTRY OF ROCKET SPACEX TH-4 STAGE 1" }),
    L.isReentry({ label: "SCIZ ZONE IN WATERS OCEAN PACIFIC DUE TO SPACE VEHICLE RE-ENTRY" }),
    L.isReentry({ label: "AEROSPACE FLIGHT ACTIVITY" }, { text: "...SPACE DEBRIS REENTRY..." }),
    L.isReentry({ label: "ROCKET LAUNCHING", hazard: "rocket launching" }),
    L.isReentry({ label: "ENTRY POINT XYZ" }),
    L.isReentry(null),
  ],
  urls: [L.IMAGING_URL, L.DECAY_URL],
}));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class OrbitLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pat = json.loads((ROOT / "history" / "patterns.json").read_text(encoding="utf-8"))
        pads = [{"site": c.get("site"), "pad": c["pad"]} for c in pat["corridors"] if c["events"] >= 3]
        out = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % (json.dumps(OL), json.dumps(pads))],
                             capture_output=True, text=True, encoding="utf-8", check=True)
        cls.r = json.loads(out.stdout)

    def test_charted_pads_link_to_their_site(self):
        got = dict((s, i) for s, i in self.r["pads"] if s)
        self.assertEqual(got["LC-95A"], "jiuquan")
        self.assertEqual(got["Deep Blue Pad"], "jiuquan")  # about 48 NM from Orbit's Jiuquan point
        self.assertEqual(got["LC-2 (West Pad)"], "xichang")
        self.assertEqual(got["LC-7"], "taiyuan")
        self.assertEqual(got["LC 35/1"], "plesetsk")
        self.assertEqual(got["LC 31/6"], "baikonur")
        self.assertEqual(got["1S (Soyuz)"], "vostochny")
        self.assertEqual(got["Wenchang Satellite Launch Center (WSLC)"], "wenchang")
        self.assertIsNone(got["Lianli Island VTVL Pad"])  # a sea and coast pad Orbit does not image

    def test_bad_pads_link_nowhere(self):
        self.assertEqual(self.r["odd"], [None, None, None, None])

    def test_site_address_takes_orbits_ids(self):
        self.assertEqual(len(self.r["ids"]), 15)
        self.assertEqual(len(set(self.r["ids"])), 15)
        self.assertEqual(self.r["byId"], ["Jiuquan Satellite Launch Center", None, None])

    def test_reentry_areas(self):
        self.assertEqual(self.r["reentry"], [True, True, True, False, False, False])

    def test_links_are_orbits_own_addresses(self):
        self.assertEqual(self.r["urls"], ["https://orbit.theintelligence.company/imaging.html#imaging-last",
                                          "https://orbit.theintelligence.company/reentries.html#decay"])


if __name__ == "__main__":
    unittest.main()
