"""Past-closure heat grid (launch/dropheat.py) and the Live map's layer built from it (site_src/layers.js heatFc)."""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import dropheat  # noqa: E402

NODE = shutil.which("node")


def box(lon, lat, w, h=None):
    h = w if h is None else h
    return [[lon, lat], [lon + w, lat], [lon + w, lat + h], [lon, lat + h], [lon, lat]]


def rec(i, site="Jiuquan", status="launched", **k):
    return {"id": f"r{i}", "status": status, "site": site, "time": f"20{10 + i:02d}-01-01T00:00:00Z", **k}


class Build(unittest.TestCase):
    def test_counts_launches_once_per_cell(self):
        # Two launches over the same half-degree box; the first also has a second, overlapping area.
        recs = [rec(1, closures=[{"ring": box(100, 40, 0.5)}, {"ring": box(100, 40, 0.25)}]),
                rec(2, nfc_notices=[{"ring": box(100, 40, 0.5)}]),
                rec(3, joey_notices=[{"rings": [box(110, 30, 0.5)]}])]
        out = dropheat.build(recs, {})
        s = out["sites"]["Jiuquan"]
        self.assertEqual((s["launches"], s["areas"], s["left_out"]), (3, 4, 0))
        cells = {(s["cells"][k], s["cells"][k + 1]): s["cells"][k + 2] for k in range(0, len(s["cells"]), 3)}
        self.assertEqual(cells, {(400, 160): 2, (401, 160): 2, (400, 161): 2, (401, 161): 2})  # the lone box drops
        self.assertEqual((s["first"], s["last"]), ("2011-01-01", "2013-01-01"))

    def test_charted_areas_and_sources(self):
        charted = {"hist:a": {"areas": [{"ring": box(-80, 28, 0.25)}]}}
        recs = [rec(1, site="Cape Canaveral", chart=["hist:a"]),
                rec(2, site="Cape Canaveral", sea_notices=[{"rings": [box(-80, 28, 0.25)]}]),
                rec(3, site="Cape Canaveral", archive_notices=[{"rings": [box(-80, 28, 0.25)]}]),
                rec(4, site="Cape Canaveral", status="notice", closures=[{"ring": box(-80, 28, 0.25)}]),
                rec(5, site=None, closures=[{"ring": box(-80, 28, 0.25)}])]
        s = dropheat.build(recs, charted)["sites"]["Cape Canaveral"]
        self.assertEqual(s["cells"], [-320, 112, 3])

    def test_large_areas_left_out(self):
        recs = [rec(i, closures=[{"ring": box(150, -40, 10)}, {"ring": box(100, 40, 0.25)}]) for i in range(2)]
        s = dropheat.build(recs, {})["sites"]["Jiuquan"]
        self.assertEqual((s["areas"], s["left_out"]), (2, 2))
        self.assertEqual(s["cells"], [400, 160, 2])

    def test_small_area_counts_at_its_centroid(self):
        tiny = [[100.01, 40.01], [100.05, 40.01], [100.05, 40.05], [100.01, 40.01]]
        self.assertEqual(dropheat.cells(tiny), {(400, 160)})

    def test_antimeridian(self):
        ring = [[179.5, -10], [-179.5, -10], [-179.5, -9.5], [179.5, -9.5], [179.5, -10]]
        c = dropheat.cells(ring)
        self.assertEqual(c, {(718, -40), (719, -40), (-720, -40), (-719, -40),
                             (718, -39), (719, -39), (-720, -39), (-719, -39)})


SCRIPT = r"""
const L = await import(%s);
const doc = %s;
const one = L.heatFc(doc, "A"), all = L.heatFc(doc, ""), none = L.heatFc(doc, "Z");
console.log(JSON.stringify({ one, all: { n: all.fc.features.map((f) => f.properties.n).sort(), about: all.about },
  none: none.fc.features.length, show: L.parse("show=areas,heat").show, dflt: L.parse("").show }));
"""


@unittest.skipUnless(NODE, "node not installed")
class Layer(unittest.TestCase):
    def test_heat_fc(self):
        doc = {"cell_deg": 0.25, "sites": {
            "A": {"launches": 5, "left_out": 1, "first": "2015-02-01", "last": "2020-03-01", "cells": [400, 160, 2, 401, 160, 4]},
            "B": {"launches": 3, "left_out": 0, "first": "2012-01-01", "last": "2026-01-01", "cells": [400, 160, 3]}}}
        js = SCRIPT % (json.dumps((ROOT / "site_src" / "layers.js").as_uri()), json.dumps(doc))
        out = json.loads(subprocess.run([NODE, "--input-type=module", "-e", js], capture_output=True, text=True,
                                        check=True).stdout)
        f = out["one"]["fc"]["features"]
        self.assertEqual([(x["geometry"]["type"], x["properties"]["n"]) for x in f],
                         [("Polygon", 2), ("Point", 2), ("Polygon", 4), ("Point", 4)])
        self.assertEqual(f[0]["geometry"]["coordinates"][0], [[100, 40], [100.25, 40], [100.25, 40.25], [100, 40.25], [100, 40]])
        self.assertEqual(f[1]["geometry"]["coordinates"], [100.125, 40.125])
        self.assertEqual(out["one"]["about"], {"site": "A", "sites": 1, "launches": 5, "left_out": 1, "first": "2015-02-01", "last": "2020-03-01"})
        self.assertEqual(out["all"]["n"], [4, 4, 5, 5])   # every site summed per cell (square and centre)
        self.assertEqual(out["all"]["about"]["launches"], 8)
        self.assertEqual((out["all"]["about"]["first"], out["all"]["about"]["last"]), ("2012-01-01", "2026-01-01"))
        self.assertEqual(out["none"], 0)
        self.assertEqual(out["show"], ["areas", "heat"])
        self.assertNotIn("heat", out["dflt"])     # off by default


if __name__ == "__main__":
    unittest.main()
