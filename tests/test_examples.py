"""site_src/examples.js (the Sources tab's worked examples), run in Node on a made-up snapshot. Skipped where Node is
not installed."""
import json
import math
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import history  # noqa: E402

EX = (ROOT / "site_src" / "examples.js").as_uri()
NODE = shutil.which("node")

SCRIPT = """
import * as EX from %s;
import { readFileSync } from "node:fs";
const d = JSON.parse(readFileSync(0, "utf8"));
const now = Date.parse(d.now);
console.log(JSON.stringify({ inc: EX.inclination(d.snap, d.records, now), exp: EX.expected(d.snap, now),
  trk: EX.track(d.snap, d.records, now), none: [EX.inclination({}, [], now), EX.expected({}, now), EX.track({}, [], now)] }));
"""

RECORDS = [{"id": "ll2:u1", "ll2": "u1", "status": "upcoming", "pad": [111.59, 38.86], "site": "Taiyuan"},
           {"id": "ll2:u2", "ll2": "u2", "status": "upcoming", "pad": [40.68, 62.93], "site": "Plesetsk"},
           {"id": "ll2:u3", "ll2": "u3", "status": "upcoming", "pad": [111.59, 38.86], "site": "Taiyuan",
            "live": {"inclination": {"inc": 98.1, "lo": 97.3, "hi": 99.0, "areas": 3}}}]
MATCH = {"launch": "u1", "launch_name": "Long March 4B | Unknown Payload", "net": "2026-12-11T03:10:00Z",
         "area": "A6387/26 ZXXX", "level": "time and place", "azimuth": 187.0, "distance_nm": 335,
         "inclination_est": 96.7, "inclination_n": 5, "track": None, "window": ["2026-12-11T03:03:00Z", "2026-12-11T03:31:00Z"]}
SNAP = {
    "matches": [
        dict(MATCH, launch="u1", net="2026-12-01T00:00:00Z", area="OLD"),          # past: picked only when nothing ahead
        MATCH,
        dict(MATCH, launch="u3", net="2026-12-12T03:10:00Z", area="A6390/26 ZXXX"),  # later, but has one reading
        dict(MATCH, area="TIME", level="time"),                                     # time-only rows have no direction
        dict(MATCH, launch="u2", launch_name="Angara 1.2", net="2026-12-11T06:00:00Z", area="A5922/26 area 1",
             level="time and place", inclination_est=96.5, inclination_n=None, long_window=True,
             track={"inc": 96.5, "north": True, "t_min": 21, "nm": 0},
             window=["2026-12-11T06:00:00Z", "2026-12-11T21:00:00Z"]),
    ],
    "areas": [
        {"id": "OFF", "off_live": "prohibited area", "windows": [{"start": "2026-12-11T01:00:00Z", "end": "2026-12-11T01:10:00Z"}],
         "expect": {"site": "X", "nm": 1, "median_min": 1, "q1_min": 1, "q3_min": 1, "launches": 5, "at": "2026-12-11T01:01:00Z"}},
        {"id": "A6387/26 ZXXX", "windows": [{"start": "2026-12-11T03:03:00Z", "end": "2026-12-11T03:31:00Z"}],
         "expect": {"site": "Taiyuan", "nm": 335, "median_min": 9.0, "q1_min": 8.0, "q3_min": 9.5, "launches": 19,
                    "at": "2026-12-11T03:12:00Z"}},
    ],
}


@unittest.skipUnless(NODE, "node not installed")
class Examples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        doc = {"now": "2026-12-10T23:00:00Z", "snap": SNAP, "records": RECORDS}
        out = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps(EX)], input=json.dumps(doc),
                             capture_output=True, text=True, encoding="utf-8", check=True)
        cls.r = json.loads(out.stdout)

    def test_inclination_matches_the_python_reading(self):
        i = self.r["inc"]
        self.assertEqual((i["area"], i["site"], i["n"], i["est"]), ("A6390/26 ZXXX", "Taiyuan", 5, 96.7))
        self.assertEqual(i["one"], {"inc": 98.1, "lo": 97.3, "hi": 99.0, "areas": 3})   # the launch's reading first
        self.assertEqual(i["plain"], history.inclination(38.86, 187.0))        # same formula as launch/history.py
        self.assertAlmostEqual(i["c"], math.cos(math.radians(38.86)) * math.sin(math.radians(187.0)), places=9)
        self.assertAlmostEqual(i["correction"], round(96.7 - i["plain"], 1), places=6)

    def test_expected_time_skips_off_live_areas(self):
        e = self.r["exp"]
        self.assertEqual((e["area"], e["median"], e["launches"]), ("A6387/26 ZXXX", 9.0, 19))
        self.assertEqual((e["from"], e["to"]), ("2026-12-11T03:11:00Z", "2026-12-11T03:12:30Z"))

    def test_track_time_is_net_plus_the_pass(self):
        t = self.r["trk"]
        self.assertEqual((t["area"], t["site"], t["tMin"], t["nm"], t["north"]), ("A5922/26 area 1", "Plesetsk", 21, 0, True))
        self.assertEqual(t["over"], "2026-12-11T06:21:00Z")
        self.assertTrue(t["longWindow"])

    def test_nothing_to_show(self):
        self.assertEqual(self.r["none"], [None, None, None])


if __name__ == "__main__":
    unittest.main()
