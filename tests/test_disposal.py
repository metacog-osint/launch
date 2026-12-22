"""Upper-stage disposal areas (launch-1.57): live.disposal on the closures of 22 Dec 2026 (made-up rings at the
notices' places), and the Live map's part of "Reentry and space debris" in Node."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from launch import live  # noqa: E402


def box(lon: float, lat: float, d: float = 1.0) -> list:
    return [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]


def wins(start: str = "2026-12-23T02:55:00Z", end: str = "2026-12-23T04:11:00Z") -> list[dict]:
    return [{"start": start, "end": end}]


SITES = [(5.2, -52.8), (13.7, 80.2), (8.5, 76.9), (40.96, 100.3), (-39.3, 177.9), (62.9, 40.6)]   # Kourou, Sriharikota, Thumba, Jiuquan, Mahia, Plesetsk


def match(i: int, nm: float, level: str = "time and place", t_min=None, net="2026-12-26T11:40:00Z",
          window=("2026-12-26T10:43:00Z", "2026-12-26T11:59:00Z")) -> dict:
    return {"area_i": i, "launch": "lm4b", "launch_name": "Long March 4B | Unknown Payload", "net": net,
            "window": list(window), "level": level, "distance_nm": nm, "named_by": None,
            "track": {"inc": 42.5, "north": False, "t_min": t_min, "nm": 0} if t_min is not None else None}


class Rules(unittest.TestCase):
    def test_tied_far_and_past_the_first_pass(self):
        areas = [{"key": "hydropac-3753-26", "ring": box(-130, -40), "windows": wins()},     # 37 min out on its track
                 {"key": "D1/26 YBBB", "ring": box(150, -25), "windows": wins()},            # 3,400 NM, 15 min: ascent
                 {"key": "A1/26 ZLHW", "ring": box(101, 39), "windows": wins()},             # near the pad
                 {"key": "H2/26", "ring": box(-100, -45), "windows": wins()}]                # 8,000 NM, time only
        ms = [match(0, 8506, t_min=37), match(1, 3400, t_min=15), match(2, 120), match(3, 8000, level="time")]
        live.disposal(areas, ms, [], SITES)
        self.assertEqual(areas[0]["disposal"]["by"], "tied")
        self.assertEqual(areas[0]["disposal"]["t_min"], 37)
        self.assertNotIn("disposal", areas[1])
        self.assertNotIn("disposal", areas[2])
        self.assertEqual(areas[3]["disposal"]["by"], "far")   # a time-only match says nothing of the place

    def test_late_opening_or_far_with_no_track(self):
        late = match(0, 1500, window=("2026-12-26T13:40:00Z", "2026-12-26T14:56:00Z"))
        self.assertEqual(live._disposal_tied(late)["after_min"], 120)
        self.assertIsNotNone(live._disposal_tied(match(0, 3000)))
        self.assertIsNone(live._disposal_tied(match(0, 1500)))

    def test_far_from_every_site(self):
        """HYDROPAC 3682/26: a strip in the Indian Ocean, 76 minutes a day, tied to nothing."""
        strip = [[91.52, -13.27], [93.20, -13.62], [87.12, -38.43], [85.02, -38.03], [91.52, -13.27]]
        areas = [{"key": "hydropac-3682-26", "ring": strip, "windows": wins()},
                 {"key": "A4525/26 FAJA", "ring": box(40, -45), "windows": wins(end="2026-12-23T11:30:00Z")},   # 8.5 h
                 {"key": "A9/26", "ring": box(40, -45), "windows": wins(), "off_live": "missile firing"},
                 {"key": "A8/26 VOMF", "ring": box(84, 5), "windows": wins()}]                                    # near Sriharikota
        self.assertEqual(live.disposal(areas, [], [], SITES), 1)
        self.assertEqual(areas[0]["disposal"]["by"], "far")
        self.assertGreater(areas[0]["disposal"]["site_nm"], 2000)

    def test_downrange_of_a_row(self):
        areas = [{"key": "Q4579/26 ULLL", "ring": box(51.7, 62.3), "windows": wins()},
                 {"key": "E4713/26 YMMM", "ring": box(158, -52), "windows": wins()}]
        rows = [{"id": "unlisted:Q4578/26 ULLL", "site": "Plesetsk", "notices": [
            {"key": "Q4579/26 ULLL"},
            {"key": "E4713/26 YMMM", "downrange": {"inc": 63.0, "north": False, "t_min": 36.8, "nm": 0}}]}]
        self.assertEqual(live.disposal(areas, [], rows, SITES), 1)
        self.assertEqual(areas[1]["disposal"]["by"], "downrange")
        self.assertEqual(areas[1]["disposal"]["site"], "Plesetsk")

    def test_sites(self):
        rows = [{"site": {"lat": 62.93, "lon": 40.58}, "time": "2026-12-01"},
                {"site": {"lat": 62.91, "lon": 40.57}, "time": "2020-01-01"},
                {"site": {"lat": 10.0, "lon": 10.0}, "time": "2001-01-01"}]
        self.assertEqual(live.disposal_sites(rows), [(62.9, 40.6)])


NODE = shutil.which("node")
SCRIPT = r"""
const L = await import(%s), C = await import(%s), M = await import(%s);
const areas = [{ key: "a", disposal: { by: "far", site_nm: 2183 }, hazard: "rocket launching" },
               { key: "b", disposal: { by: "tied", name: "LM-4B", nm: 8506, t_min: 37 }, debris: true },
               { key: "c", reentry: true }, { key: "d", debris: true }, { key: "e" }];
const ctx = { now: "2026-12-22T16:00:00Z", areas: areas.map((a, i) => ({ a, i, launches: [] })), launches: [], recent: [],
              records: [], matches: [], unlisted: new Set() };
const n = M.facets(L.DEFAULT, ctx);
console.log(JSON.stringify({ parts: areas.map(L.reentryPart), kinds: areas.map((a) => L.areaKinds(a).includes("re")),
  counts: ["kind-re", "kind-re-disposal", "kind-re-reentry", "kind-re-debris"].map((k) => n[k].areas),
  title: M.chipTitle("re", "Reentry and space debris", n["kind-re"], n),
  texts: [C.disposalText(areas[0].disposal), C.disposalText(areas[1].disposal),
          C.disposalText({ by: "downrange", site: "Plesetsk", inc: 63, t_min: 36.8 })] }));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class Map(unittest.TestCase):
    def test_part_counts_and_words(self):
        src = Path(__file__).resolve().parents[1] / "site_src"
        uris = [json.dumps((src / f).as_uri()) for f in ("layers.js", "livecard.js", "menu.js")]
        out = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % tuple(uris)], capture_output=True,
                             encoding="utf-8", check=True).stdout
        got = json.loads(out)
        self.assertEqual(got["parts"], ["disposal", "disposal", "reentry", "debris", ""])
        self.assertEqual(got["kinds"], [True, True, True, True, False])
        self.assertEqual(got["counts"], [4, 2, 1, 1])
        self.assertIn("2 upper-stage disposal areas", got["title"])
        self.assertIn("2,183 NM from the nearest launch site", got["texts"][0])
        self.assertIn("about 37 min after NET", got["texts"][1])
        self.assertIn("near Plesetsk", got["texts"][2])


if __name__ == "__main__":
    unittest.main()
