"""The private list of launch-worded notices the nms lane leaves out (launch/nms.py dropped), offline."""
import importlib.util
import inspect
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))
from launch import nms  # noqa: E402

_spec = importlib.util.spec_from_file_location("launch_cli_dropped", ROOT / "tools" / "launch.py")
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

NOW = datetime(2026, 12, 10, 18, 0, tzinfo=timezone.utc)


def feat(text: str, nid: str, issued: str = "2026-12-10T07:34:00.000Z") -> dict:
    return {"type": "Feature", "geometry": None, "properties": {"coreNOTAMData": {
        "notam": {"id": nid, "classification": "INTL", "issued": issued, "lastUpdated": issued},
        "notamTranslation": [{"type": "ICAO", "formattedText": text}]}}}


def icao(num, fir, q, b, c, e, lo="000", up="999", kind="NOTAMN"):
    return f"{num} {kind}\nQ) {fir}/{q}/I/NBO/E/{lo}/{up}/1300N11630E050\nA) {fir} B) {b} C) {c}\nE) {e}"


AREA = icao("B6526/26", "RPHI", "QWMLW", "2612202300", "2612240200",
            "SPECIAL OPS (AEROSPACE FLT ACT) WILL BE CONDUCTED BY CHINA. EST FALL AREA OF UNBURNED DEBRIS WI: "
            "131700N 1155500E - 133700N 1162100E - 124600N 1170300E - 131700N 1155500E.")
ROUTE = icao("B6557/26", "RPHI", "QANLC", "2612202230", "2612240200",
             "RNAV RTE CLSD WI MANILA FIR: M754 (GUKUM - LULBU) DUE SPECIAL OPS (AEROSPACE FLT ACT).")
LOW = icao("A0001/26", "KZAK", "QRDCA", "2612202300", "2612210200",
           "ROCKET LAUNCH WI 10NM OF 1300N11630E SFC-5000FT", up="050")
MODEL = icao("A0002/26", "KZAK", "QRDCA", "2612202300", "2612210200", "MODEL ROCKET LAUNCH WI 2NM OF PT")
LONG = icao("A0003/26", "KZAK", "QWMLW", "2612202300", "2705210200", "ROCKET LAUNCH ACT WI AREA")
STAGE = icao("A0004/26", "KZAK", "QWMLW", "2612202300", "2612210200", "STAGE 2 OF RUNWAY WORKS", up="300")
OLD = icao("A0005/26", "KZAK", "QRDCA", "2612010000", "2612020000", "MODEL ROCKET LAUNCH WI 2NM OF PT")


class Dropped(unittest.TestCase):
    def test_kept_and_route_notices_are_not_listed(self):
        d = nms.dropped([feat(AREA, "N1"), feat(ROUTE, "N2"), feat(LOW, "N3"), feat(MODEL, "N4"), feat(LONG, "N5"),
                         feat(STAGE, "N6"), feat(OLD, "N7")], NOW)
        got = {r["number"]: r["reason"] for r in d["notices"]}
        self.assertNotIn("B6526/26", got)
        self.assertNotIn("B6557/26", got)
        self.assertNotIn("A0005/26", got)   # ended over a day ago
        self.assertEqual(got["A0001/26"], "top under FL100")
        self.assertTrue(got["A0002/26"].startswith("not-launch words"))
        self.assertEqual(got["A0003/26"], "window over 62 days")
        self.assertEqual(got["A0004/26"], "only Cordon's wider words (stage, missile)")
        self.assertEqual(d["n"], 4)
        self.assertEqual(sum(d["by_reason"].values()), 4)
        self.assertTrue(d["private"])

    def test_latest_version_once(self):
        a = feat(LOW, "N1", "2026-12-09T00:00:00.000Z")
        b = feat(LOW.replace("SFC-5000FT", "SFC-6000FT"), "N2", "2026-12-10T00:00:00.000Z")
        d = nms.dropped([b, a], NOW)
        self.assertEqual(d["n"], 1)
        self.assertIn("6000FT", d["notices"][0]["text"])

    def test_never_published(self):
        self.assertNotIn(nms.DROPPED_FILE, inspect.getsource(cli.build_site))
        self.assertNotIn("dropped", inspect.getsource(nms.from_set))


if __name__ == "__main__":
    unittest.main()
