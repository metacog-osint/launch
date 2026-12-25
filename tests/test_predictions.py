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
        self.assertEqual((p["n"], p["hits"], p["brier"], p["expected_rate"], p["last_changed"]), (1, 1, 0.017, 0.87, "launch-1.79"))
        _, w, p = self.series({**self.CALL, "value": "Yaogan"})
        self.assertEqual((w["verdict"], w["brier"], p["misses"], p["brier"]), ("miss", 0.757, 1, 0.757))

    def test_scores_split_by_site_country_and_vehicle(self):
        """Each key's scored calls are grouped by site, launching country (the record's state code) and vehicle; a
        group of calls with a probability carries its mean Brier score."""
        _, sc = scored(pr.capture([upcoming(call={"payload_series": self.CALL})], snap()), [dict(FLOWN, actor="CN")])
        self.assertEqual({k: sc["launches"][0][k] for k in ("site", "country", "vehicle")},
                         {"site": "Taiyuan", "country": "CN", "vehicle": "LM-4B"})
        p = {q["key"]: q for q in sc["predictions"]}["payload_series"]
        self.assertEqual(p["by_site"], [{"site": "Taiyuan", "n": 1, "hits": 1, "median_abs_err": None, "brier": 0.017}])
        self.assertEqual(p["by_country"], [{"country": "CN", "n": 1, "hits": 1, "median_abs_err": None, "brier": 0.017}])
        self.assertEqual(p["by_vehicle"][0]["vehicle"], "LM-4B")
        _, sc = scored(pr.capture([upcoming(call={"payload_series": self.CALL})], snap()), [FLOWN])
        self.assertNotIn("country", sc["launches"][0])
        p = {q["key"]: q for q in sc["predictions"]}["payload_series"]
        self.assertEqual(p["by_country"][0]["country"], pr.NOT_KNOWN)

    def test_split_order_and_no_brier_without_probability(self):
        rows = [({"site": "B"}, {"verdict": "hit", "error": 1.0}), ({"site": "A"}, {"verdict": "miss", "error": 3.0}),
                ({"site": "A"}, {"verdict": "hit", "error": -1.0}), ({}, {"verdict": "hit", "error": None})]
        self.assertEqual(pr._split(rows, "site"), [
            {"site": "A", "n": 2, "hits": 1, "median_abs_err": 2.0}, {"site": "B", "n": 1, "hits": 1, "median_abs_err": 1.0},
            {"site": pr.NOT_KNOWN, "n": 1, "hits": 1, "median_abs_err": None}])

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


SITES = {"Jiuquan": {"pad": [100.291, 40.958]}}
N1, N2 = "A6508/26 ZLHW", "A6509/26 ZLHW"
WIN = ("2026-12-18T02:20:00Z", "2026-12-18T04:38:00Z")
VEH = {"made": True, "value": "Lijian-1", "p": 0.97, "lo": 0.93, "hi": 0.99, "right": 133, "cases": 137, "shared_by": 2,
       "confidence": "moderate", "inputs": ["repeat areas"], "areas": [N2]}
NO_CALL = {"made": False, "why": "no earlier launch used the area"}


def closed(at, call=VEH, keys=(N1, N2), windows=(WIN,)):
    """A run's snapshot with one closure near Jiuquan no schedule lists a launch for."""
    return {"generated_at": at, "method_version": "launch-1.19", "lanes": {}, "matches": [], "planes": [],
            "areas": [{"id": k, "windows": [{"start": a, "end": b} for a, b in windows]} for k in keys],
            "unlisted": [{"id": "unlisted:" + keys[0], "site": "Jiuquan", "start": windows[0][0], "end": windows[0][1],
                          "notices": [{"key": k, "source": "faa-nms"} for k in keys], "call": {"vehicle": call}}]}


def flew(t="2026-12-18T02:31:00Z", vehicle="Lijian-1", i="gcat:2026-290", **kw):
    return {"id": i, "status": "launched", "time": t, "kind": "Orbital", "label": f"{vehicle} test", "vehicle": vehicle,
            "site": "Jiuquan", "pad": [100.1, 40.85], "programmes": [], "sources": ["gcat"], **kw}


class Closures(unittest.TestCase):
    """The vehicle call for a closure with no listed launch: frozen when its window opens, scored by what flew."""

    def run_at(self, doc, at, *, snap_=None, recs=()):
        new = pr.capture_closures(snap_, SITES) if snap_ else []
        return pr.update([doc], [], pr.flown_times(list(recs)), at, new)

    def store(self, call=VEH, **kw):
        return self.run_at(None, "2026-12-18T00:11:00Z", snap_=closed("2026-12-18T00:11:00Z", call, **kw))

    def score(self, doc, recs, now="2026-12-18T12:00:00Z"):
        recs = list(recs)
        doc = self.run_at(doc, now, recs=recs)
        sc = pr.score(doc, recs, [], {}, "m", now)
        return sc, {p["key"]: p for p in sc["predictions"]}["vehicle"]

    def test_kept_and_frozen_at_the_opening(self):
        doc = self.run_at(None, "2026-12-17T06:11:00Z", snap_=closed("2026-12-17T06:11:00Z", NO_CALL, keys=(N1,)))
        doc = self.run_at(doc, "2026-12-18T00:11:00Z", snap_=closed("2026-12-18T00:11:00Z"))
        [e] = doc["closures"]
        x = e["readings"]["vehicle"]
        self.assertEqual((e["id"], e["notices"], e["opens"], e.get("frozen")), ("closure:" + N1, [N1, N2], WIN[0], None))
        self.assertEqual((x["value"], x["since"], x["prev"]["why"]), ("Lijian-1", "2026-12-18T00:11:00Z", NO_CALL["why"]))
        late = closed("2026-12-18T06:11:00Z", {**VEH, "value": "Ceres-1"}, windows=(WIN, ("2026-12-19T02:20:00Z", "2026-12-19T04:38:00Z")))
        after = self.run_at(doc, "2026-12-18T06:11:00Z", snap_=late)
        [e] = after["closures"]                       # a later window of the same notice is not read again
        self.assertEqual((e["frozen"], e["readings"]["vehicle"]["value"], e["readings"]["vehicle"]["predicted_at"]),
                         ("2026-12-18T06:11:00Z", "Lijian-1", "2026-12-18T00:11:00Z"))
        self.assertNotIn("prev", e["readings"]["vehicle"])
        self.assertEqual(self.run_at(after, "2026-12-19T00:00:00Z", snap_=late)["closures"], after["closures"])

    def test_nothing_is_read_once_the_window_is_open(self):
        self.assertEqual(pr.capture_closures(closed("2026-12-18T02:20:00Z"), SITES), [])
        self.assertEqual(self.store()["launches"], [])

    def test_a_frozen_copy_stands(self):
        doc = self.store()
        done = self.run_at(doc, "2026-12-18T06:11:00Z")
        self.assertIn("frozen", pr.update([doc, done], [], {}, "2026-12-18T02:00:00Z")["closures"][0])

    def test_hit_and_miss(self):
        sc, p = self.score(self.store(), [flew()])
        [c] = sc["closures"]
        self.assertEqual((c["record"], c["rows"][0]["verdict"], c["rows"][0]["brier"]), ("gcat:2026-290", "hit", 0.001))
        self.assertEqual((p["n"], p["hits"], p["not_made"], p["expected_rate"], p["last_changed"]), (1, 1, 0, 0.97, "launch-1.61"))
        self.assertEqual((p["newest"]["label"], p["by_site"][0]["site"]), ("Lijian-1 test", "Jiuquan"))
        _, p = self.score(self.store(), [flew(vehicle="Ceres-1")])
        self.assertEqual((p["misses"], p["brier"]), (1, 0.941))

    def test_the_launch_carries_the_call(self):
        """One Launch Library 2 lists after it flew: its scorecard has the closure's call, counted once."""
        sc, p = self.score(self.store(), [flew(ll2="x", sources=["ll2"], net_precision="Minute")])
        w = {r["key"]: r for r in sc["launches"][0]["rows"]}["vehicle"]
        self.assertEqual((w["predicted"], w["verdict"], w["closure"], sc["launches"][0]["listed_before"]),
                         ("Lijian-1", "hit", "closure:" + N1, False))
        self.assertEqual((p["n"], p["not_made"]), (1, 0))

    def test_open_then_no_launch_is_not_a_miss(self):
        others = [flew("2026-12-18T05:00:00Z"), flew(i="b", pad=[111.6, 38.9]), flew(i="c", status="upcoming"),
                  flew(i="d", kind="Combat launch")]   # after the window, another site, not flown, a combat launch
        sc, p = self.score(self.store(), others)
        self.assertEqual((sc["closures"][0]["rows"][0]["verdict"], p["n"], p["open"]), ("open", 1, 1))
        sc, p = self.score(self.store(), others, now="2026-12-26T00:00:00Z")
        self.assertEqual((sc["closures"][0]["rows"][0]["verdict"], p["n"], p["misses"], p["not_made"], p["no_launch"]),
                         ("no launch", 0, 0, 0, 1))
        _, p = self.score(self.store(), [flew()], now="2026-12-26T00:00:00Z")      # listed late: scored then
        self.assertEqual((p["hits"], p.get("no_launch")), (1, None))

    def test_a_time_not_known_settles_nothing(self):
        sc, _ = self.score(self.store(), [flew("2026-12-18T00:00:00Z", time_basis="date")], now="2026-12-26T00:00:00Z")
        self.assertEqual(sc["closures"][0]["rows"][0]["verdict"], "open")

    def test_not_made_says_why(self):
        sc, p = self.score(self.store(NO_CALL), [flew()])
        w = sc["closures"][0]["rows"][0]
        self.assertEqual((w["verdict"], w["why"], w["actual"]), ("not made", NO_CALL["why"], "Lijian-1"))
        self.assertEqual((p["n"], p["not_made"]), (0, 1))
        _, p = self.score(self.store(NO_CALL), [])                                 # nothing known to have flown yet
        self.assertEqual((p["n"], p["not_made"]), (0, 0))

    def test_the_estimate_is_scored_apart(self):
        """Inclination, azimuth and payload series frozen with the call: their own rows and counts."""
        def store(lo=97.4, hi=97.5, az=191.0):
            doc = self.store()
            stamp = {k: doc["closures"][0]["readings"]["vehicle"][k] for k in ("predicted_at", "since", "method")}
            doc["closures"][0]["readings"].update(
                inclination={"made": True, "value": 97.45, "lo": lo, "hi": hi, **stamp}, azimuth={"made": True, "value": az, **stamp},
                payload_series={"made": True, "value": "Yaogan", "p": 0.72, **stamp})
            return doc

        def verdicts(sc):
            return [w["verdict"] for w in sc["closures"][0]["estimate"]]
        yg = flew(inc=98.4, programmes=["Yaogan"])
        sc, _ = self.score(store(), [yg])
        inc, az, pay = sc["closures"][0]["estimate"]
        self.assertEqual((inc["verdict"], inc["error"], inc["range"]), ("hit", 0.95, [97.4, 97.5]))
        self.assertEqual((az["verdict"], abs(az["error"]) <= 5), ("hit", True))
        self.assertEqual((pay["verdict"], pay["brier"]), ("hit", 0.078))
        p = {x["key"]: x for x in sc["closure_estimates"]}
        self.assertEqual([(p[k]["n"], p[k]["hits"]) for k in ("inclination", "azimuth", "payload_series")], [(1, 1)] * 3)
        listed = {x["key"]: x for x in sc["predictions"]}
        self.assertEqual((listed["inclination"]["n"], listed["payload_series"]["n"]), (0, 0))
        sc, _ = self.score(store(), [flew(inc=98.6, programmes=["Gaofen"])])                    # 1.1 deg outside
        self.assertEqual(verdicts(sc)[::2], ["miss", "miss"])
        self.assertEqual(sc["closures"][0]["estimate"][0]["cause"]["id"], "unexplained")
        sc, _ = self.score(store(az=170.0), [yg])
        self.assertEqual(verdicts(sc)[1], "miss")
        sc, _ = self.score(store(), [flew(kind="Suborbital")])
        self.assertEqual(verdicts(sc)[:2], ["no orbit"] * 2)
        self.assertEqual([x["n"] for x in sc["closure_estimates"]][:2], [0, 0])
        sc, _ = self.score(store(), [], now="2026-12-18T12:00:00Z")
        self.assertEqual(verdicts(sc), ["open"] * 3)
        sc, _ = self.score(store(), [], now="2026-12-26T00:00:00Z")
        self.assertEqual((verdicts(sc), [x["n"] for x in sc["closure_estimates"]], [x["no_launch"] for x in sc["closure_estimates"]]),
                         (["no launch"] * 3, [0] * 3, [1] * 3))

    def test_one_launch_scores_one_closure(self):
        doc = self.run_at(None, "2026-12-17T06:11:00Z", snap_=closed("2026-12-17T06:11:00Z", keys=("A1/26 ZLHW",)))
        doc = self.run_at(doc, "2026-12-18T00:11:00Z", snap_=closed("2026-12-18T00:11:00Z"))   # the notice replaced
        sc, p = self.score(doc, [flew()])
        got = {c["id"]: c["rows"][0] for c in sc["closures"]}
        self.assertEqual((got["closure:" + N1]["verdict"], got["closure:A1/26 ZLHW"]["verdict"], got["closure:A1/26 ZLHW"]["scored_as"]),
                         ("hit", "duplicate", "closure:" + N1))
        self.assertEqual((p["n"], p["hits"]), (1, 1))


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
