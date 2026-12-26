"""Every country code the data can carry has a flag file in site_src/flags/, so the marks never ask for a missing one."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import gcat, notam  # noqa: E402

FLAGS = {p.stem.upper() for p in (ROOT / "site_src" / "flags").glob("*.svg")}


class FlagFiles(unittest.TestCase):
    def test_fir_states_have_flags(self):
        self.assertEqual(sorted(set(notam.FIR_STATE.values()) - FLAGS), [])

    def test_gcat_states_have_flags(self):
        self.assertEqual(sorted(set(gcat.STATE_ISO.values()) - FLAGS), [])

    def test_overfly_outline_countries_have_flags(self):
        outlines = json.loads((ROOT / "doctrine" / "kit" / "geo" / "countries.json").read_text(encoding="utf-8"))
        codes = {c["cc"] for c in outlines["countries"]}
        self.assertEqual(sorted(codes - FLAGS), [])

    def test_named_codes(self):
        for cc in ("EU", "PF", "TT"):
            self.assertIn(cc, FLAGS)


if __name__ == "__main__":
    unittest.main()
