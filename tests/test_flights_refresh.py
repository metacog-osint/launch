"""The collect run's daily refresh of GCAT's missile flights (tools/launch.py update_flights, launch/testareas.py)."""
import importlib.util
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from launch import testareas as T  # noqa: E402
from tests.test_testareas import LAUNCH, SITES  # noqa: E402

_spec = importlib.util.spec_from_file_location("launch_cli_flights", ROOT / "tools" / "launch.py")
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

NOW = "2026-12-22T04:00:00Z"


def gcat(launch=LAUNCH, sites=SITES, calls=None):
    def get(url, timeout=0):
        if calls is not None:
            calls.append(url)
        if url == T.GCAT_LAUNCH:
            return launch
        if url == T.GCAT_SITES:
            return sites
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)
    return get


def down(url, timeout=0):
    raise urllib.error.HTTPError(url, 502, "Bad Gateway", {}, None)


class Refresh(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data = self.root / "data"
        (self.root / "history").mkdir()
        self.release = (None, urllib.error.HTTPError("x", 404, "Not Found", {}, None))
        self._rc = cli.release_copy
        cli.release_copy = lambda name, d, getter=None: self.release

    def tearDown(self):
        cli.release_copy = self._rc
        self.tmp.cleanup()

    def committed(self, stamp="2026 Dec 10 0100:00", n=3):
        doc = T.flights_doc(LAUNCH, SITES)
        doc["gcat_updated"] = stamp
        doc["flights"] = doc["flights"][:n]
        (self.root / T.FLIGHTS).write_text(T.dump_flights(doc), encoding="utf-8")
        return doc

    def live(self):
        return json.loads((self.root / T.LIVE_FLIGHTS).read_text(encoding="utf-8"))

    def test_first_read_replaces_older_committed_copy(self):
        self.committed()
        lane = cli.update_flights(self.data, self.root, gcat(), NOW)
        self.assertEqual((lane["status"], lane["replaced"]), ("ok", True))
        doc = self.live()
        self.assertEqual(doc["gcat_updated"], "2026 Dec 17 2248:05")
        self.assertEqual((doc["checked_at"], doc["tried_at"]), (NOW, NOW))
        self.assertEqual(T.load_flights(self.root)["gcat_updated"], "2026 Dec 17 2248:05")

    def test_read_at_most_once_a_day(self):
        calls = []
        cli.update_flights(self.data, self.root, gcat(calls=calls), NOW)
        self.assertEqual(len(calls), 2)
        lane = cli.update_flights(self.data, self.root, gcat(calls=calls), "2026-12-22T20:00:00Z")
        self.assertEqual((len(calls), lane["status"], lane["replaced"]), (2, "ok", False))
        cli.update_flights(self.data, self.root, gcat(calls=calls), "2026-12-23T04:00:01Z")
        self.assertEqual(len(calls), 4)

    def test_release_copy_counts_for_the_wait(self):
        doc = T.flights_doc(LAUNCH, SITES)
        doc["tried_at"] = "2026-12-22T01:00:00Z"
        self.release = (json.loads(T.dump_flights(doc)), None)
        calls = []
        lane = cli.update_flights(self.data, self.root, gcat(calls=calls), NOW)
        self.assertEqual((calls, lane["release"], lane["flights"]), ([], "read", len(doc["flights"])))
        self.assertEqual(self.live()["gcat_updated"], doc["gcat_updated"])

    def test_failed_read_keeps_copy_and_waits(self):
        old = self.committed()
        lane = cli.update_flights(self.data, self.root, down, NOW)
        self.assertEqual((lane["status"], lane["replaced"]), ("held", False))
        self.assertIn("502", lane["error"])
        doc = self.live()
        self.assertEqual((doc["gcat_updated"], len(doc["flights"]), doc["tried_at"]),
                         (old["gcat_updated"], 3, NOW))
        self.assertNotIn("checked_at", doc)

    def test_short_table_is_held(self):
        self.committed(n=5)
        short = b"\n".join(LAUNCH.split(b"\n")[:4]) + b"\n"   # header, date and two rows
        lane = cli.update_flights(self.data, self.root, gcat(launch=short), NOW)
        self.assertEqual(lane["status"], "held")
        self.assertEqual(len(self.live()["flights"]), 5)

    def test_older_table_is_held(self):
        self.committed(stamp="2026 Dec 20 0100:00")
        lane = cli.update_flights(self.data, self.root, gcat(), NOW)
        self.assertEqual(lane["status"], "held")
        self.assertIn("before the copy held", lane["error"])
        self.assertEqual(T.load_flights(self.root)["gcat_updated"], "2026 Dec 20 0100:00")

    def test_undated_table_is_held(self):
        undated = LAUNCH.replace(b"# Updated 2026 Dec 17 2248:05\n", b"")
        lane = cli.update_flights(self.data, self.root, gcat(launch=undated), NOW)
        self.assertEqual(lane["status"], "failed")   # nothing held either: no copy written
        self.assertFalse((self.root / T.LIVE_FLIGHTS).exists())

    def test_load_prefers_later_gcat_date(self):
        self.committed(stamp="2026 Dec 20 0100:00")
        self.data.mkdir()
        older = T.flights_doc(LAUNCH, SITES)
        (self.root / T.LIVE_FLIGHTS).write_text(T.dump_flights(older), encoding="utf-8")
        self.assertEqual(T.load_flights(self.root)["gcat_updated"], "2026 Dec 20 0100:00")


if __name__ == "__main__":
    unittest.main()
