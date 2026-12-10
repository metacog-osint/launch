"""Subscribable feeds: the build writes Atom and JSON Feed files under site/feeds/ with the kit's builder, from the
same items as data/feed.geojson, check_all validates them, and the home page links them."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("launch_cli_feeds", ROOT / "tools" / "launch.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)
from tic_doctrine import feeds  # noqa: E402

SQ = [[-80.0, 28.0], [-79.0, 28.0], [-79.0, 29.0], [-80.0, 29.0], [-80.0, 28.0]]
TFR = {"id": "6/7113", "facility": "ZJX", "state": "FL", "description": "Cape Canaveral", "created": "11/10/2026",
       "rings": [SQ], "detail": {"issued_utc": "2026-11-10T00:00:00Z"}}


class Feeds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            files = {
                "data/snapshot.json": {"generated_at": "2026-11-15T00:00:00Z", "lanes": {}, "tfr": [TFR],
                                       "areas": [], "matches": [], "orbit": {"upcoming": []}},
                "history/history.json": {"events": [], "sites": []},
                "history/patterns.json": {"corridors": []},
                "history/ledger.json": {"launches": [], "closures": [], "sites": {}},
                "history/public_sites.json": {"publish": {}, "notes": {}, "held": {}},
                "doctrine/sources.json": {"sources": []},
                "doctrine/kit/vocab/grading.json": {"admiralty": {"basis": "", "reliability": {}, "credibility": {}}},
                "doctrine/kit/geo/countries.json": {"source": "x", "countries": []},
                "site_src/index.html": "<!doctype html>",
            }
            for rel, body in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body if isinstance(body, str) else json.dumps(body), encoding="utf-8")
            cls.files = cli.build_site(root)
            out = root / "site" / "feeds"
            cls.problems = feeds.check_dir(out)
            cls.index = json.loads((out / "index.json").read_text(encoding="utf-8"))
            cls.items = json.loads((root / "site" / "data" / "feed.geojson").read_text(encoding="utf-8"))["features"]
            cls.main = (out / "feed.xml").read_text(encoding="utf-8")

    def test_every_file_is_valid_and_listed(self):
        self.assertEqual(self.problems, [])
        self.assertIn("feeds/index.json", self.files)
        paths = {f["path"] for f in self.index["feeds"]}
        for p in ("feeds/feed.xml", "feeds/feed.json", "feeds/anomalies.xml", "feeds/anomalies.json"):
            self.assertIn(p, paths)
        for kind in cli.FEED_KINDS:      # written even with no item of that kind
            self.assertIn(f"feeds/kind/{kind}.xml", paths)

    def test_the_feeds_carry_the_items(self):
        n = {f["path"]: f["entries"] for f in self.index["feeds"]}
        self.assertTrue(self.items)
        self.assertEqual(n["feeds/feed.xml"], len(self.items))
        self.assertEqual(n["feeds/kind/tfr.xml"], len([f for f in self.items
                                                       if f["properties"]["id"].startswith("launch:tfr:")]))
        self.assertIn("https://launch.theintelligence.company/feeds/feed.xml", self.main)

    def test_the_home_page_links_the_feeds(self):
        page = (ROOT / "site_src" / "index.html").read_text(encoding="utf-8")
        self.assertIn('type="application/atom+xml" title="Launch: new items and level changes" href="feeds/feed.xml"',
                      page)
        self.assertIn('<p class="subscribe', page)
        for href in ("feeds/feed.xml", "feeds/feed.json", "feeds/anomalies.xml", "data/closures.xml",
                     "feeds/kind/tfr.xml", "feeds/index.json"):
            self.assertIn(f'href="{href}"', page)


if __name__ == "__main__":
    unittest.main()
