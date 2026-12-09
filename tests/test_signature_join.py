"""Of several launches in a notice's window, the one whose vehicle has the closure signature comes first."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from launch import catalog  # noqa: E402


def ring(lat, lon, d=0.3):
    return [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]


ZONE = ring(-25.0, 125.0)   # an Australian drop zone
JQ, TY = [100.29, 40.96], [111.6, 38.85]   # Jiuquan, Taiyuan: Taiyuan is the nearer pad to the zone
GCAT = [{"id": "gcat:2025-001", "tag": "2025-001", "time": "2025-01-10T03:00:00Z", "country": "CN"},   # past LM-2D
        {"id": "gcat:2025-100", "tag": "2025-100", "time": "2025-06-01T04:00:00Z", "country": "CN"},   # Kuaizhou
        {"id": "gcat:2025-101", "tag": "2025-101", "time": "2025-06-01T05:00:00Z", "country": "CN"}]   # LM-2D
INFO = {"gcat:2025-001": {"time": "2025-01-10T03:00:00Z", "pad": JQ, "vehicle": "Long March 2D"},
        "gcat:2025-100": {"time": "2025-06-01T04:00:00Z", "pad": TY, "vehicle": "Kuaizhou 1A"},
        "gcat:2025-101": {"time": "2025-06-01T05:00:00Z", "pad": JQ, "vehicle": "Long March 2D"}}
PAST = {"id": "j1", "number": "F0001/25", "fir": "YMMM", "start": "2025-01-10T02:00:00Z", "end": "2025-01-10T04:00:00Z",
        "rings": [ZONE], "issuing_state": "AU"}
NOW = {"id": "j2", "number": "F0500/25", "fir": "YMMM", "start": "2025-06-01T03:30:00Z", "end": "2025-06-01T05:30:00Z",
       "rings": [ring(-25.2, 125.3)], "issuing_state": "AU", "named_states": ["CN"]}
LISTED = {"F0001/25": {catalog.joey_firs(PAST): {"2025-001"}}}


class SignatureJoin(unittest.TestCase):
    def test_without_signature_the_nearer_pad_wins(self):
        tag, how = catalog.joey_window_join(NOW, GCAT, INFO, {"CN"})
        self.assertEqual((tag, how["candidates"]), ("2025-100", 2))
        self.assertNotIn("signature", how)

    def test_signature_puts_the_vehicle_that_closed_this_zone_first(self):
        got = catalog.signature_joins([PAST, NOW], GCAT, INFO, {"CN"}, LISTED)
        tag, how = got[1]
        self.assertEqual((tag, how["candidates"], how.get("signature")), ("2025-101", 2, True))

    def test_no_signature_anywhere_leaves_the_rule_as_it_was(self):
        got = catalog.signature_joins([NOW], GCAT, INFO, {"CN"}, {})
        self.assertEqual(got[0][0], "2025-100")


if __name__ == "__main__":
    unittest.main()
