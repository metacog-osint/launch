"""launch/watch.py: the per-site watch feeds. Made-up notices and sites only."""
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import atom, watch  # noqa: E402

NOW = "2026-01-31T00:00:00Z"
SITE = {"name": "Testpad Ä", "lat": 30.0, "lon": -80.0, "country": "ZZ"}
FAR = {"name": "Farpad", "lat": -30.0, "lon": 100.0}


def box(lat, lon, d=0.5):
    return [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]


def notice(num, ring, first="2026-01-20T00:00:00Z", **kw):
    n = {"id": "NMS_" + num, "number": num, "fir": "ZZZZ", "start": "2026-02-01T00:00:00Z", "end": "2026-02-01T04:00:00Z",
         "lower": "SFC", "upper": "UNL", "rings": [ring] if ring else [], "first_seen": first,
         "ledger_key": f"{num}|ZZZZ|{first}", "text": "MADE-UP AREA FOR A TEST"}
    n.update(kw)
    return n


class Distance(unittest.TestCase):
    def test_inside_edge_and_far(self):
        self.assertEqual(watch.ring_nm(30, -80, box(30, -80)), 0.0)
        # 2 degrees of latitude north of a box whose top edge is at 30.5: 1.5 deg = 90 NM to the edge
        self.assertAlmostEqual(watch.ring_nm(32, -80, box(30, -80)), 90, delta=1)
        self.assertGreater(watch.ring_nm(-30, 100, box(30, -80)), 5000)
        self.assertIsNone(watch.ring_nm(0, 0, [[0, 0], [1, 1]]))

    def test_antimeridian(self):
        ring = [[179.5, 0], [-179.5, 0], [-179.5, 1], [179.5, 1], [179.5, 0]]
        self.assertEqual(watch.ring_nm(0.5, 180.0, ring), 0.0)
        self.assertLess(watch.ring_nm(0.5, -179.0, ring), 31)


class Feeds(unittest.TestCase):
    def doc(self):
        return {"notices": [
            notice("A0001/26", box(30.2, -80.1)),
            notice("A0002/26", box(31.9, -80), first="2026-01-25T00:00:00Z", off_live="missile firing",
                   cancelled_by="A0009/26", cancel_issued="2026-01-26T00:00:00Z"),
            notice("A0003/26", box(40, -80)),                                # far
            notice("A0004/26", box(30, -80), first="2025-12-01T00:00:00Z"),  # older than FEED_DAYS
            notice("A0005/26", None),                                        # no area
        ]}

    def snap(self):
        return {"areas": [{"source": "cordon-navwarn", "key": "navarea-iv-1-26", "hazard": "rocket debris",
                           "ring": box(29.5, -79.5), "expires": "2026-02-02T00:00:00Z", "cordon_id": "cordon:navwarn:4-1-2026",
                           "broadcasts": [{"id": "NAVAREA IV 1/26", "issued": "2026-01-28T00:00:00Z", "url": "https://msi.nga.mil/NavWarnings"}]},
                          {"source": "cordon-navwarn", "key": "navarea-iv-1-26", "cordon_id": "cordon:navwarn:4-1-2026",
                           "ring": box(45, -79.5), "broadcasts": [{"id": "NAVAREA IV 1/26", "issued": "2026-01-28T00:00:00Z"}]},
                          {"source": "nms", "id": "x", "ring": box(30, -80)}]}

    def test_entries_and_index(self):
        files = watch.files([SITE, FAR, {"name": "No point"}], self.doc(), self.snap(), NOW)
        idx = json.loads(files[watch.INDEX])
        self.assertEqual([s["slug"] for s in idx["sites"]], ["farpad", "testpad-a"])
        near = next(s for s in idx["sites"] if s["slug"] == "testpad-a")
        self.assertEqual(near["n"], 3)
        self.assertEqual(near["latest"], "2026-01-28T00:00:00Z")
        root = ET.fromstring(files["data/watch/testpad-a.xml"])
        ns = "{http://www.w3.org/2005/Atom}"
        titles = [e.findtext(ns + "title") for e in root.findall(ns + "entry")]
        self.assertTrue(titles[0].startswith("NAVAREA IV 1/26 near Testpad"))
        self.assertIn("(cancelled)", titles[1])
        self.assertIn("over the site", titles[2])
        summ = root.findall(ns + "entry")[1].findtext(ns + "summary")
        self.assertIn("missile firing", summ)
        self.assertIn("Not FAA data", summ)
        self.assertEqual(root.findall(ns + "entry")[1].findtext(ns + "updated"), "2026-01-26T00:00:00Z")
        self.assertEqual(json.loads(files[watch.INDEX])["sites"][0]["n"], 0)

    def test_same_input_same_file(self):
        a = watch.files([SITE], self.doc(), self.snap(), NOW)
        b = watch.files([SITE], self.doc(), self.snap(), "2026-01-31T06:00:00Z")
        self.assertEqual(a["data/watch/testpad-a.xml"], b["data/watch/testpad-a.xml"])

    def test_problems(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(watch.problems(d))
            for p, v in watch.files([SITE, FAR], self.doc(), self.snap(), NOW).items():
                (Path(d) / p).parent.mkdir(parents=True, exist_ok=True)
                (Path(d) / p).write_text(v, encoding="utf-8")
            self.assertEqual(watch.problems(d), [])
            (Path(d) / "data/watch/farpad.xml").write_text("<feed", encoding="utf-8")
            errs = watch.problems(d)
            self.assertEqual(len(errs), 1)
            self.assertIn("site/data/watch/farpad.xml", errs[0])
        self.assertTrue(atom.problems)


if __name__ == "__main__":
    unittest.main()
