"""The shared "Space weather now" line (tic-swx) is placed above the scheduled launches and the CSP lets it read.
Run: python -m unittest discover -s tests"""
import re
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "site_src"
NF = "https://noisefloor.theintelligence.company"


class SwxLine(unittest.TestCase):
    def test_vendored_copies_keep_their_version_line(self):
        js = (SRC / "tic-swx.js").read_text(encoding="utf-8")
        self.assertRegex(js, r"^/\*! tic-swx\.js v\d+\.\d+ ")
        self.assertIn("SPDX-License-Identifier: MIT", js)
        self.assertTrue((SRC / "tic-swx.css").read_text(encoding="utf-8").strip())

    def test_line_sits_above_the_scheduled_launches_and_loads_after_tic_time(self):
        html = (SRC / "index.html").read_text(encoding="utf-8")
        self.assertEqual(html.count("data-tic-swx"), 1)
        self.assertLess(html.index("data-tic-swx"), html.index('id="f-board"'))
        self.assertLess(html.index('src="tic-time.js"'), html.index('src="tic-swx.js"'))
        self.assertIn('href="tic-swx.css"', html)

    def test_csp_connect_src_allows_noisefloor(self):
        headers = (SRC / "_headers").read_text(encoding="utf-8")
        connect = re.search(r"connect-src ([^;]*);", headers).group(1).split()
        self.assertIn(NF, connect)


if __name__ == "__main__":
    unittest.main()
