"""Space weather beside launches (launch/swx.py, launch-1.84): NOAA's forecast on a scheduled launch's day, the
measured levels at lift-off and after, and the cases that give no line. Read from a small nf-swx/1 file."""
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from launch import feed, swx  # noqa: E402

NOW = "2026-12-26T13:30:00Z"


def kp(start, value, kind="observed", g=0):
    return {"start": start, "kp": value, "kind": kind, "g": g}


def source(**kw):
    d = {
        "contract": "nf-swx/1", "generated": "2026-12-26T12:53:35Z", "valid_for_s": 10800,
        "scales": {
            "G": {"forecast_issued": "2026-12-26T12:30:00Z",
                  "forecast": [{"day": "2026-12-26", "max": 0, "kp_max": 3.0}, {"day": "2026-12-27", "max": 2, "kp_max": 5.67},
                               {"day": "2026-12-28", "max": 0, "kp_max": 2.67}]},
            "R": {"forecast": [{"day": "2026-12-26", "p_r1_r2": 5, "p_r3_plus": 1},
                               {"day": "2026-12-27", "p_r1_r2": 35, "p_r3_plus": 5}]},
            "S": {"forecast": [{"day": "2026-12-26", "p_s1_plus": 1}, {"day": "2026-12-27", "p_s1_plus": 10}]},
        },
        "indices": {
            "kp_3h": [kp("2026-12-23T03:00:00Z", 0.67), kp("2026-12-23T06:00:00Z", 2.0),
                      kp("2026-12-24T03:00:00Z", 5.67, g=2), kp("2026-12-26T09:00:00Z", 1.0),
                      kp("2026-12-26T12:00:00Z", 2.0, kind="estimated")],
            "r_3h": [{"start": "2026-12-23T03:00:00Z", "max": 1, "class_max": "M1.2"},
                     {"start": "2026-12-26T12:00:00Z", "max": 0, "class_max": "B7.2"}],
            "s_3h": [{"start": "2026-12-23T03:00:00Z", "max": 0}, {"start": "2026-12-26T12:00:00Z", "max": 0}],
        },
        "sources": [{"id": "noaa-swpc", "stale": False}],
    }
    d.update(kw)
    return json.dumps(d).encode()


SCALES = json.dumps({"levels": {"G2": {"descriptor": "Moderate", "effects": [
    {"label": "Power systems", "text": "High-latitude power systems may experience voltage alarms."},
    {"label": "Spacecraft operations", "text": "Possible changes in drag affect orbit predictions."}]}}}).encode()


def at(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


class Read(unittest.TestCase):
    def test_another_contract_is_refused(self):
        with self.assertRaises(ValueError):
            swx.read(json.dumps({"contract": "nf-swx/2"}).encode())

    def test_missing_keys_are_tolerated_and_no_noaa_row_is_stale(self):
        doc = swx.read(json.dumps({"contract": "nf-swx/1", "generated": NOW}).encode())
        self.assertTrue(doc["stale"])
        self.assertEqual(doc["g_forecast"], [])
        self.assertIsNone(swx.forecast(doc, "2026-12-27T12:00:00Z", "Minute", at(NOW)))

    def test_spacecraft_wording_is_noaas(self):
        doc = swx.read(source(), SCALES)
        self.assertEqual(doc["g_spacecraft"], {"2": "Possible changes in drag affect orbit predictions."})


class Forecast(unittest.TestCase):
    def setUp(self):
        self.doc = swx.read(source(), SCALES)

    def test_the_day_of_the_listed_time(self):
        f = swx.forecast(self.doc, "2026-12-27T12:15:00Z", "Minute", at(NOW))
        self.assertEqual((f["kind"], f["day"], f["g_max"], f["kp_max"]), ("forecast", "2026-12-27", 2, 5.67))
        self.assertEqual((f["p_r1_r2"], f["p_r3_plus"], f["p_s1_plus"]), (35, 5, 10))
        self.assertEqual(f["issued"], "2026-12-26T12:30:00Z")
        self.assertIn("NOAA's forecast for 2026-12-27 (UTC), issued 2026-12-26 12:30 UTC", f["text"])
        self.assertIn("G2 (moderate)", f["text"])
        self.assertIn("not a measurement", f["text"])

    def test_a_day_with_no_r_or_s_forecast_keeps_what_noaa_gave(self):
        f = swx.forecast(self.doc, "2026-12-28T09:00:00Z", "Hour", at(NOW))
        self.assertEqual(f["g_max"], 0)
        self.assertNotIn("p_r1_r2", f)
        self.assertNotIn("radio blackout", f["text"])
        self.assertIn("below G1", f["text"])

    def test_no_line_outside_noaas_three_days_or_for_a_coarse_time(self):
        self.assertIsNone(swx.forecast(self.doc, "2026-12-30T01:20:00Z", "Minute", at(NOW)))
        self.assertIsNone(swx.forecast(self.doc, "2026-12-27T00:00:00Z", "Month", at(NOW)))
        self.assertIsNone(swx.forecast(self.doc, None, "Minute", at(NOW)))

    def test_an_old_or_stale_file_is_no_reading(self):
        self.assertIsNone(swx.forecast(self.doc, "2026-12-27T12:15:00Z", "Minute", at("2026-12-26T16:00:00Z")))
        stale = swx.read(source(sources=[{"id": "noaa-swpc", "stale": True}]))
        self.assertIsNone(swx.forecast(stale, "2026-12-27T12:15:00Z", "Minute", at(NOW)))


class Measured(unittest.TestCase):
    def setUp(self):
        self.doc = swx.read(source(), SCALES)

    def test_the_window_holding_liftoff(self):
        m = swx.measured(self.doc, "2026-12-23T05:16:00Z", "GTO / GEO")
        self.assertEqual((m["kp_at_launch"], m["g_level_at_launch"], m["kp_source"]), (0.67, 0, "noaa-swpc"))
        self.assertEqual((m["r_level_at_launch"], m["s_level_at_launch"]), (1, 0))
        self.assertNotIn("after", m)
        self.assertIn("Kp was 0.67 in the 3 hours from 2026-12-23 03:00 UTC", m["text"])
        self.assertIn("R1 (minor) (largest flare M1.2)", m["text"])
        self.assertTrue(m["text"].endswith("not about the launch or its payloads."))

    def test_a_low_orbit_launch_carries_the_days_after_with_noaas_words(self):
        m = swx.measured(self.doc, "2026-12-23T05:16:00Z", "LEO")
        self.assertEqual((m["after"]["kp_max"], m["after"]["g_max"]), (5.67, 2))
        self.assertEqual(m["after"]["kp_max_window"], "2026-12-24T03:00:00Z")
        self.assertIn("G2 (moderate)", m["text"])
        self.assertIn('NOAA\'s scale says of G2, for spacecraft: "Possible changes in drag affect orbit predictions."',
                      m["text"])

    def test_an_estimated_kp_waits(self):
        self.assertIsNone(swx.measured(self.doc, "2026-12-26T12:40:00Z", "LEO"))

    def test_a_window_out_of_the_series_or_a_coarse_time_gives_none(self):
        self.assertIsNone(swx.measured(self.doc, "2026-12-10T12:40:00Z", "LEO"))
        self.assertIsNone(swx.measured(self.doc, "2026-12-23T05:16:00Z", "LEO", exact=False))

    def test_only_observed_windows_count_after(self):
        m = swx.measured(self.doc, "2026-12-26T09:10:00Z", "LEO")
        self.assertNotIn("after", m)   # the one later window is NOAA's estimate


class Attach(unittest.TestCase):
    def test_scheduled_and_flown_records(self):
        recs = [
            {"id": "ll2:a", "status": "upcoming", "time": "2026-12-27T12:15:00Z", "net_precision": "Minute"},
            {"id": "gcat:b", "status": "launched", "time": "2026-12-23T05:16:00Z", "orbit": "LEO"},
            {"id": "gcat:c", "status": "launched", "time": "2026-12-23T05:16:00Z", "orbit": "LEO", "time_basis": "date"},
            {"id": "ll2:d", "status": "launched", "time": "2026-12-23T05:00:00Z", "provisional": True, "net_precision": "Hour"},
            {"id": "gcat:e", "status": "launched", "time": "2026-12-01T05:16:00Z", "orbit": "LEO"},
            {"id": "n:f", "status": "notice", "time": "2026-12-27T12:15:00Z"},
        ]
        self.assertEqual(swx.attach(recs, swx.read(source(), SCALES), NOW), 2)
        self.assertEqual([r["swx"]["kind"] if "swx" in r else None for r in recs],
                         ["forecast", "measured", None, None, None, None])

    def test_no_file_no_lines(self):
        recs = [{"id": "ll2:a", "status": "upcoming", "time": "2026-12-27T12:15:00Z"}]
        self.assertEqual(swx.attach(recs, {}, NOW), 0)
        self.assertNotIn("swx", recs[0])


class Feed(unittest.TestCase):
    def test_a_flown_item_carries_the_measured_figures_and_no_new_source(self):
        r = {"id": "gcat:2026-293", "status": "launched", "kind": "Orbital", "time": "2026-12-23T05:16:00Z",
             "gcat": "2026-293", "vehicle": "Falcon 9", "site": "Vandenberg", "orbit": "LEO", "outcome": "success"}
        swx.attach([r], swx.read(source(), SCALES), NOW)
        p = feed._flown_item(r, NOW, NOW, NOW)["properties"]
        self.assertEqual(p["measures"]["kp_at_launch"], 0.67)
        self.assertEqual(p["measures"]["after"]["g_max"], 2)
        self.assertNotIn("text", p["measures"])
        self.assertIn("At lift-off, by NOAA's measurements", p["summary"])
        self.assertEqual([s["id"] for s in p["sources"]], ["gcat-mcdowell"])
        self.assertEqual(p["tier"], "routine")

    def test_a_scheduled_item_carries_the_forecast_labelled(self):
        store = {"id": "upcoming:ll2:x", "net": "2026-12-27T12:15:00Z", "net_precision": "Minute", "name": "Electron | Test",
                 "listed_by": ["ll2"], "sources": ["ll2"], "refs": {"ll2": "x"}}
        rec = {"id": "ll2:x", "status": "upcoming", "time": "2026-12-27T12:15:00Z", "net_precision": "Minute"}
        swx.attach([rec], swx.read(source(), SCALES), NOW)
        p = feed._upcoming_item(store, NOW, NOW, {}, None, rec)["properties"]
        self.assertEqual(p["measures"]["swx_forecast"]["g_max"], 2)
        self.assertEqual(p["measures"]["swx_forecast"]["day"], "2026-12-27")
        self.assertIn("NOAA's forecast for 2026-12-27 (UTC)", p["summary"])
        self.assertEqual([s["id"] for s in p["sources"]], ["ll2-thespacedevs"])

    def test_no_line_no_change(self):
        r = {"id": "gcat:2026-293", "status": "launched", "kind": "Orbital", "time": "2026-12-23T05:16:00Z",
             "gcat": "2026-293", "vehicle": "Falcon 9", "site": "Vandenberg", "orbit": "LEO"}
        p = feed._flown_item(r, NOW, NOW, NOW)["properties"]
        self.assertNotIn("kp_at_launch", p["measures"])
        self.assertNotIn("NOAA", p["summary"])


if __name__ == "__main__":
    unittest.main()
