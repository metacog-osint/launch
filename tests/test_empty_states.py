"""An empty list or a zero says whether its sources were read (the kit's docs/empty-results.md)."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-12-30T22:00:00Z"


def entry(state="up", last_ok="2026-12-30T21:21:30Z"):
    return {"state": state, "checked_at": "2026-12-30T21:21:30Z", "last_ok": last_ok}


class TestEmptyStates(unittest.TestCase):
    def figure(self, health, n=0):
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(ROOT / "doctrine" / "kit" / "js" / "tic-doctrine.js", Path(tmp) / "tic-doctrine.mjs")
            src = (ROOT / "site_src" / "emptystate.js").read_text(encoding="utf-8")
            (Path(tmp) / "emptystate.mjs").write_text(src.replace("./tic-doctrine.js", "./tic-doctrine.mjs"),
                                                      encoding="utf-8")
            (Path(tmp) / "run.mjs").write_text(
                'import * as ES from "./emptystate.mjs";\n'
                f'console.log(JSON.stringify(ES.figure({json.dumps(health)}, {n}, ES.LANES.areas, "live closure areas", '
                f'{json.dumps(NOW)})));\n', encoding="utf-8")
            out = subprocess.run([node, str(Path(tmp) / "run.mjs")], capture_output=True, text=True, check=True,
                                 encoding="utf-8")
        return json.loads(out.stdout)

    def test_zero_with_every_source_read(self):
        got = self.figure({k: entry() for k in ("tfr", "cordon", "nms")})
        self.assertEqual(got, {"v": "0", "r": None})

    def test_zero_with_one_source_down_is_a_dash(self):
        health = {"tfr": entry(), "cordon": entry(), "nms": entry("failing", "2026-12-20T06:00:00Z")}
        got = self.figure(health)
        self.assertEqual(got["v"], "\u2013")
        self.assertEqual(got["r"]["state"], "partly_read")
        self.assertIn("no current data from the FAA NOTAM service", got["r"]["sentence"])

    def test_no_health_record_is_not_nothing_found(self):
        self.assertEqual(self.figure(None)["r"]["state"], "not_read")

    def test_a_count_above_zero_stands(self):
        self.assertEqual(self.figure({}, 3), {"v": "3", "r": None})

    def test_the_build_publishes_the_kits_functions(self):
        self.assertIn('files["tic-doctrine.js"]', (ROOT / "tools" / "launch.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
