"""The receiver of sent assessments (desk/) and the handover to it: runs its Node tests."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Desk(unittest.TestCase):
    def test_node_tests(self):
        r = subprocess.run(["node", "--test", "desk/desk.test.js"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout[-4000:] + r.stderr[-1000:])

    def test_one_address(self):
        """The Worker has one address, the one the Launch page opens, and no preview addresses."""
        t = (ROOT / "desk" / "wrangler.toml").read_text(encoding="utf-8")
        self.assertIn("preview_urls = false", t)
        self.assertNotIn("routes", t)
        self.assertIn('"https://launch-desk.metacog.workers.dev"', (ROOT / "site_src" / "notesend.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
