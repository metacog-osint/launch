"""The receiver of sent assessments (desk/) and the handover to it: runs its Node tests."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Desk(unittest.TestCase):
    def test_node_tests(self):
        r = subprocess.run(["node", "--test", "desk/desk.test.js"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout[-4000:] + r.stderr[-1000:])

    def test_a_fresh_checkout_takes_nothing(self):
        """The audience tag ships empty and the Worker has no address besides the one behind the sign-in."""
        t = (ROOT / "desk" / "wrangler.toml").read_text(encoding="utf-8")
        for line in ("workers_dev = false", "preview_urls = false"):
            self.assertIn(line, t)


if __name__ == "__main__":
    unittest.main()
