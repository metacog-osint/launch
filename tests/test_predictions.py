"""launch/predictions.py: the record freezes at liftoff, and scores follow the fixed hit rules. Offline."""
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

from launch import estset, predictions as pr  # noqa: E402

L = "4fa7ff46-0475-41a1-ab4b-3eeea7386f54"
PAD = [111.589567, 38.863128]


def upcoming(**kw):
    """The Taiyuan launch of 11 Dec 2026 as the run of 02:49 UTC showed it."""
    return {"id": "ll2:" + L, "ll2": L, "status": "upcoming", "time": "2026-12-11T03:10:00Z", "net_precision": "Minute",
            "label": "Long March 4B | Unknown Payload", "vehicle": "LM-4B", "site": "Taiyuan", "kind": "Orbital",
            "pad": PAD, "programmes": [], "orbit": "SSO / polar",
            "path": {"az": 192.0, "nm": 1662, "via": [[110.771, 33.317], [110.783, 29.975], [110.458, 14.833]],
                     "basis": "through its closure areas"},
            "live": {"inclination": {"inc": 98.1, "lo": 97.3, "hi": 99.0, "areas": 3},
                     "closures": [{"area": "A6387/26 ZXXX", "nm": 335, "role": "path", "stage": {"role": "first stage"}},
                                  {"area": "A4861/26 VVHM", "nm": 1444, "role": "path"}]}, **kw}


def snap(at="2026-12-11T02:49:34Z", **kw):
    return {"generated_at": at, "method_version": "launch-1.15", "lanes": {}, "areas": [],
            "matches": [{"launch": L, "area": "A6387/26 ZXXX", "level": "time and place", "distance_nm": 335,
                         "window": ["2026-12-11T03:03:00Z", "2026-12-11T03:31:00Z"]}],
            "planes": [{"launch": L, "liftoff_band": ["2026-12-11T03:11:00Z", "2026-12-11T03:12:00Z"],
                        "liftoff_median": "2026-12-11T03:12:00Z", "node_band": [53.92, 54.58], "branch": "south",
                        "node_local": ["10:23", "10:26"], "node_kind": "LTDN", "timing": {"launches": 19},
                        "calibration": {"site": "Taiyuan", "vehicle": "*", "corridor": "SSO south", "count": 5}}], **kw}


FLOWN = {"id": "gcat:2026-280", "ll2": L, "status": "launched", "time": "2026-12-11T03:11:00Z", "kind": "Orbital",
         "label": "Chang Zheng 4B · GF7-02", "vehicle": "LM-4B", "site": "Taiyuan", "pad": PAD, "inc": None,
         "programmes": ["Gaofen"], "sources": ["gcat", "ll2"]}
SETS = {"sets": [{"launch": "2026-280", "elements": {"epoch": "2026-12-11T23:09:52.814304", "n": 15.22919542,
                                                     "e": 0.00109179, "i": 97.4944, "raan": 58.2004}}]}
NOW = "2026-12-14T17:00:00Z"


def scored(rec=None, recs=(FLOWN,), sets=SETS):
    recs = list(recs)
    flown = pr.flown_times(recs)
    doc = pr.update([], rec if rec is not None else pr.capture([upcoming()], snap()), {}, "2026-12-11T02:49:34Z")
    doc = pr.update([doc], [], flown, NOW)
    return doc, pr.score(doc, recs, [], estset.first_sets_by_launch(sets, recs), "launch-1.16", NOW)


class Scores(unittest.TestCase):
    def rows(self, sc):
        return {w["key"]: w for w in sc["launches"][0]["rows"]}

    def test_taiyuan_11_dec_2026(self):
        doc, sc = scored()
        self.assertEqual(doc["launches"][0]["frozen"], NOW)
        w = self.rows(sc)
        self.assertEqual({k: v["verdict"] for k, v in w.items()}, {
            "liftoff": "hit", "notice_tie": "hit", "inclination": "hit", "node_time": "miss", "path": "hit",
            "vehicle": "not made", "payload_series": "not made", "stage_roles": "open"})
        self.assertEqual((w["liftoff"]["error"], w["notice_tie"]["error"]), (-1.0, 0))
        self.assertEqual((w["inclination"]["actual"], w["inclination"]["actual_source"]), (97.494, "first element set"))
        self.assertAlmostEqual(w["node_time"]["actual"], 57.368, places=2)
        self.assertAlmostEqual(w["node_time"]["error"], 12.5, delta=0.2)   # the whole chain; the offset alone is +10.8
        self.assertEqual((w["node_time"]["predicted_text"], w["node_time"]["actual_text"]),   # mean solar time
                         ("LTDN 10:16-10:19", "LTDN 10:30"))
        self.assertEqual((w["payload_series"]["actual"], w["vehicle"]["listed"]), ("Gaofen", "LM-4B"))
        p = {q["key"]: q for q in sc["predictions"]}
        self.assertEqual(list(p), list(pr.KEYS))
        self.assertEqual((p["node_time"]["n"], p["node_time"]["misses"], p["vehicle"]["n"], p["vehicle"]["not_made"]),
                         (1, 1, 0, 1))
        self.assertEqual(p["node_time"]["by_site"][0]["site"], "Taiyuan")
        self.assertIsNone(p["vehicle"]["newest"])
        json.dumps(sc)

    def test_open_until_what_flew_is_known(self):
        _, sc = scored(sets=None)
        w = self.rows(sc)
        self.assertEqual([w[k]["verdict"] for k in ("liftoff", "inclination", "node_time", "path")],
                         ["hit", "open", "open", "open"])
        _, sc = scored(recs=[dict(FLOWN, time_uncertain=True)], sets=None)
        self.assertEqual(self.rows(sc)["liftoff"]["verdict"], "open")

    CALL = {"made": True, "value": "Gaofen", "p": 0.87, "lo": 0.76, "hi": 0.94, "right": 53, "cases": 61, "shared_by": 3,
            "confidence": "moderate", "inputs": ["repeat areas"]}

    def series(self, call=None, recs=(FLOWN,)):
        doc, sc = scored(pr.capture([upcoming(call={"payload_series": call or self.CALL})], snap()), recs)
        return doc, self.rows(sc)["payload_series"], {q["key"]: q for q in sc["predictions"]}["payload_series"]

    def test_payload_call(self):
        doc, w, p = self.series()
        x = doc["launches"][0]["readings"]["payload_series"]
        self.assertEqual((x["value"], x["p"], x["inputs"], x["predicted_at"]),
                         ("Gaofen", 0.87, ["repeat areas"], "2026-12-11T02:49:34Z"))
        self.assertEqual((w["predicted"], w["actual"], w["verdict"], w["p"], w["brier"]), ("Gaofen", "Gaofen", "hit", 0.87, 0.017))
        self.assertEqual((p["n"], p["hits"], p["brier"], p["expected_rate"], p["last_changed"]), (1, 1, 0.017, 0.87, "launch-1.18"))
        _, w, p = self.series({**self.CALL, "value": "Yaogan"})
        self.assertEqual((w["verdict"], w["brier"], p["misses"], p["brier"]), ("miss", 0.757, 1, 0.757))

    def test_payload_call_open_until_the_payload_is_known(self):
        """Before GCAT lists the launch, a payload the schedule names no series for settles nothing."""
        _, w, p = self.series(recs=[dict(FLOWN, programmes=[], mtype="Payload not known")])
        self.assertEqual((w["verdict"], w["actual"], p["open"], p.get("brier")), ("open", None, 1, None))
        _, w, _ = self.series(recs=[dict(FLOWN, programmes=["Rideshare"], mtype="Rideshare", sources=["ll2"])])
        self.assertEqual(w["verdict"], "open")
        _, w, _ = self.series(recs=[dict(FLOWN, programmes=["Rideshare"], mtype="Rideshare")])    # GCAT lists it
        self.assertEqual((w["verdict"], w["actual"]), ("miss", "Rideshare"))

    def test_payload_call_not_made_says_why(self):
        _, w, p = self.series({"made": False, "why": "no earlier launch used the area"})
        self.assertEqual((w["verdict"], w["why"], w["actual"]), ("not made", "no earlier launch used the area", "Gaofen"))
        self.assertEqual((p["n"], p["not_made"]), (0, 1))
        self.assertNotIn("brier", p)

    def test_bands(self):
        x = {"made": True, "value": "2026-12-11T03:12:00Z", "lo": "2026-12-11T03:10:40Z", "hi": "2026-12-11T03:12:20Z"}
        for t, v in (("03:09:59", "miss"), ("03:10:00", "hit"), ("03:13:00", "hit"), ("03:13:01", "miss")):
            self.assertEqual(pr.score_row("liftoff", x, {"time": (f"2026-12-11T{t}Z", "s")})["verdict"], v, t)
        x = {"made": True, "value": "grouped", "windows": [["2026-12-11T03:00:00Z", "2026-12-11T03:30:00Z"]]}
        r = pr.score_row("notice_tie", x, {"time": ("2026-12-11T03:42:00Z", "s")})
        self.assertEqual((r["verdict"], r["error"]), ("miss", 12.0))

    def test_node_band_over_zero(self):
        x = {"made": True, "value": 0.0, "lo": 359.5, "hi": 0.5}
        self.assertEqual(pr.score_row("node_time", x, {"node": (359.0, "s")})["verdict"], "hit")    # 4 min, 2 + 5 held
        self.assertEqual(pr.score_row("node_time", x, {"node": (358.0, "s")})["verdict"], "miss")

    def test_path_on_the_wrong_branch(self):
        x = {"made": True, "value": 345.0, "at": [100.0, 50.0]}
        near = pr.score_row("path", x, {"inclination": (97.5, "GCAT")})
        south = pr.score_row("path", x, {"inclination": (97.5, "GCAT"), "branch": "south"})
        self.assertEqual((near["verdict"], south["verdict"]), ("hit", "miss"))

    def test_never_listed(self):
        doc = {"began": "2026-12-01T00:00:00Z", "launches": []}
        sc = pr.score(doc, [FLOWN], [], {}, "m", NOW)
        self.assertFalse(sc["launches"][0]["listed_before"])
        self.assertEqual({w["verdict"] for w in sc["launches"][0]["rows"]}, {"not made"})


class Record(unittest.TestCase):
    def test_nothing_after_liftoff(self):
        doc, _ = scored()
        late = pr.capture([upcoming(time="2026-12-15T00:00:00Z")], snap("2026-12-14T18:00:00Z"))
        again = pr.update([doc], late, {}, "2026-12-14T18:00:00Z")
        self.assertEqual(again["launches"][0]["readings"], doc["launches"][0]["readings"])
        self.assertEqual(pr.capture([upcoming()], snap("2026-12-11T03:10:00Z")), [])   # the listed time has passed

    def test_last_reading_before_liftoff(self):
        a, b, c = (pr.capture([upcoming(net_precision="Day", live={"inclination": {"inc": i, "lo": i - 1, "hi": i + 1}})],
                              snap(at)) for i, at in ((96.0, "2026-12-11T01:00:00Z"), (97.0, "2026-12-11T02:00:00Z"),
                                                      (98.0, "2026-12-11T04:00:00Z")))
        doc = pr.update([], a, {}, "t")
        doc = pr.update([doc], b, {}, "t")
        self.assertEqual(doc["launches"][0]["readings"]["inclination"]["prev"]["value"], 96.0)
        doc = pr.update([doc], c, {}, "t")      # a run after liftoff, the listing only to the day
        doc = pr.update([doc], [], pr.flown_times([FLOWN]), NOW)
        x = doc["launches"][0]["readings"]
        self.assertEqual((x["inclination"]["value"], x["inclination"]["predicted_at"]), (97.0, "2026-12-11T02:00:00Z"))
        self.assertNotIn("prev", x["inclination"])
        self.assertEqual(x["notice_tie"]["predicted_at"], "2026-12-11T01:00:00Z")   # unchanged: the first run's stands

    def test_first_read_after_liftoff_is_not_made(self):
        doc = pr.update([], pr.capture([upcoming(net_precision="Day")], snap("2026-12-11T04:00:00Z")), {}, "t")
        doc = pr.update([doc], [], pr.flown_times([FLOWN]), NOW)
        self.assertFalse(doc["launches"][0]["readings"]["liftoff"]["made"])

    def test_frozen_copy_stands(self):
        doc, _ = scored()
        other = json.loads(json.dumps(doc))
        other["launches"][0].pop("frozen")
        other["launches"][0]["read_at"] = "2026-12-13T00:00:00Z"
        self.assertIn("frozen", pr.update([other, doc], [], {}, NOW)["launches"][0])

    def test_time_only_is_no_call(self):
        s = snap()
        s["matches"][0]["level"], s["planes"] = "time", []
        rd = pr.capture([upcoming(live=None, path=None)], s)[0]["readings"]
        self.assertFalse(any(v["made"] for v in rd.values()))
        self.assertEqual(rd["notice_tie"]["time_only"], 1)

    def test_liftoff_from_a_tied_area(self):
        s = snap(planes=[], areas=[{"expect": {"median_min": 9.0, "q1_min": 8.0, "q3_min": 9.5, "launches": 19}}])
        s["matches"][0]["area_i"] = 0
        x = pr.capture([upcoming()], s)[0]["readings"]["liftoff"]
        self.assertEqual((x["value"], x["lo"]), ("2026-12-11T03:12:00Z", "2026-12-11T03:11:00Z"))

    def test_recover(self):
        flown = {**pr.flown_times([FLOWN]), "u2": {"time": "2026-12-11T03:30:00Z", "source": "s", "record": "r"},
                 "u3": {"time": "2026-11-20T11:59:00Z", "source": "s", "record": "r"},
                 "u4": {"time": "2026-11-21T00:00:00Z", "source": "s", "record": "r"}}
        closures = [{"ll2": "u3", "area": "A1", "level": "grouped", "recorded": "2026-11-19T00:00:00Z",
                     "window": ["2026-11-20T11:50:00Z", "2026-11-20T12:10:00Z"]}]
        later = ("b", [upcoming(time="2026-12-12T00:00:00Z")], snap("2026-12-11T05:00:00Z"))
        doc = pr.recover([("a", [upcoming()], snap()), later], closures, flown, "2026-11-19", NOW)
        by = {e["id"]: e for e in doc["launches"]}
        self.assertEqual(set(by), {"ll2:" + L, "ll2:u2", "ll2:u3"})      # u4: no copy, no closure, so nothing is said
        self.assertEqual(by["ll2:" + L]["read_at"], "2026-12-11T02:49:34Z")
        self.assertIn("recovered", by["ll2:" + L]["readings"]["liftoff"])
        self.assertTrue(by["ll2:u2"]["unlisted"])
        self.assertEqual(list(by["ll2:u3"]["readings"]), ["notice_tie"])


class Run(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("launch_cli_predictions", ROOT / "tools" / "launch.py")
        self.cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.cli)

    def test_held_stops_the_build(self):
        def answer(code):
            def get(url, timeout=0):
                raise urllib.error.HTTPError(url, code, "x", {}, None)
            return get
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "data").mkdir()
            s = snap()
            s["lanes"]["predictions"] = self.cli.update_predictions(s, d / "data", answer(503))
            self.assertEqual(s["lanes"]["predictions"]["status"], "held")
            with self.assertRaises(SystemExit):
                self.cli.build_predictions(d, s, [upcoming()], {})
            s["lanes"]["predictions"] = self.cli.update_predictions(s, d / "data", answer(404))
            files = self.cli.build_predictions(d, s, [upcoming()], {})
            self.assertEqual(json.loads(files[pr.PATH])["n"], 1)
            self.assertEqual(self.cli.update_predictions(s, d / "data", answer(503))["status"], "ok")   # cached copy

    def test_recovered_file(self):
        doc = json.loads((ROOT / "history" / "predictions-recovered.json").read_text(encoding="utf-8"))
        for e in doc["launches"]:
            self.assertTrue(e["frozen"])
            for x in e["readings"].values():
                self.assertTrue(x["recovered"])
                self.assertTrue(x["predicted_at"] is None or x["predicted_at"] < e["liftoff"], e["id"])


class Doc(unittest.TestCase):
    def test_every_key_has_its_section(self):
        text = (ROOT / "doctrine" / "predictions.md").read_text(encoding="utf-8")
        for k in pr.KEYS:
            self.assertIn(f'<a id="{k.replace("_", "-")}"></a>', text)


if __name__ == "__main__":
    unittest.main()
