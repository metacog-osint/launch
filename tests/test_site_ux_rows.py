"""The Live tab for a first-time reader: one pad reading per notice (layers.js placedPads), the home view kept above
the map's credit box (livecard.js homeFrame), tables that stack on a phone and plain column names. The first two run
in Node on made-up records and are skipped where Node is not installed; the rest is read from the page's files."""
import json
import math
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "site_src"
NODE = shutil.which("node")

SCRIPT = r"""
const C = await import(%s), L = await import(%s);
const recs = [{ status: "upcoming", ll2: "j", site: "Jiuquan" }, { status: "upcoming", ll2: "t", site: "Taiyuan" }];
const matches = [
  { area: "A1/26 ZLHW", area_i: 0, launch: "j", level: "time and place" },
  { area: "A1/26 ZLHW", area_i: 0, launch: "j", level: "time and place" },
  { area: "A2/26 ZBPE", area_i: 1, launch: "t", level: "time" },
];
const areas = [
  { key: "A1/26 ZLHW", expect: { site: "Taiyuan" } },
  { key: "A2/26 ZBPE", expect: { site: "Taiyuan" } },
  { key: "A3/26 ZBPE", expect: { site: "Taiyuan" } },
];
const state = { ...L.DEFAULT, site: "Taiyuan", match: "place" };
const o = { zoom: Math.log2(1285 / 512), height: 420 };
console.log(JSON.stringify({
  placed: Object.fromEntries(L.placedPads(recs, matches)),
  taiyuan: [...L.focus(state, recs, matches, areas).areas].sort(),
  south: C.homeFrame([40.9, 28.2, -39.3], o),
  north: C.homeFrame([40.9, 19.6], o),
  tall: C.homeFrame([62.9, -39.3], o),
  empty: C.homeFrame([], o),
}));
"""


def _y(lat, zoom):
    return (0.5 - math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) / (2 * math.pi)) * 512 * 2 ** zoom


@unittest.skipUnless(NODE, "Node is not installed")
class Rows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        script = SCRIPT % (json.dumps((SRC / "livecard.js").as_uri()), json.dumps((SRC / "layers.js").as_uri()))
        out = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True,
                             encoding="utf-8", check=True)
        cls.got = json.loads(out.stdout)

    def test_a_notice_matched_in_place_is_read_from_the_launch_pad(self):
        self.assertEqual(self.got["placed"], {"A1/26 ZLHW": [{"launch": "j", "site": "Jiuquan"}]})

    def test_the_site_filter_follows_that_reading(self):
        # A1 is Jiuquan's; A2 (time only) and A3 (no match) keep the nearest pad's reading.
        self.assertEqual(self.got["taiyuan"], [1, 2])

    def assertInView(self, frame, lats, height=420, top=16, bottom=50):
        for lat in lats:
            px = _y(lat, frame["zoom"]) - _y(frame["lat"], frame["zoom"]) + height / 2
            self.assertGreaterEqual(px, top - 0.01, lat)
            self.assertLessEqual(px, height - bottom + 0.01, lat)

    def test_a_southern_pad_stays_above_the_credit_box(self):
        zoom = math.log2(1285 / 512)
        # At the usual centre (20 north) Mahia falls in the strip the credit box covers.
        self.assertGreater(_y(-39.3, zoom) - _y(20, zoom) + 210, 370)
        self.assertInView(self.got["south"], [40.9, 28.2, -39.3])
        self.assertAlmostEqual(self.got["south"]["zoom"], zoom)

    def test_the_usual_centre_is_kept_when_everything_fits(self):
        self.assertEqual(self.got["north"]["lat"], 20)
        self.assertEqual(self.got["empty"]["lat"], 20)

    def test_a_wide_short_map_zooms_out(self):
        self.assertLess(self.got["tall"]["zoom"], math.log2(1285 / 512))
        self.assertInView(self.got["tall"], [62.9, -39.3])


class Page(unittest.TestCase):
    def test_column_names_are_plain(self):
        app = (SRC / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("UTC shown in your zone", app)
        self.assertNotIn("Az / NM", app)
        self.assertIn('"Window (your time)"', app)
        self.assertIn('"Heading / distance (NM)"', app)

    def test_live_tables_stack_on_a_phone(self):
        app, css = ((SRC / f).read_text(encoding="utf-8") for f in ("app.js", "style.css"))
        page = (SRC / "index.html").read_text(encoding="utf-8")
        self.assertIn("td.dataset.label = h", app)
        block = css[css.index("@media (max-width: 599px)"):]
        for box in ("board-table", "match-table", "area-table", "unlisted-table", "past-table"):
            self.assertIn(f'id="{box}"', page)
            self.assertIn("#" + box, block)
        self.assertIn("content: attr(data-label)", block)
        self.assertIn("tbody tr:not([hidden]):not(.tic-fold-miss)", block)


if __name__ == "__main__":
    unittest.main()
