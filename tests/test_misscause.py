"""launch/misscause.py: each scored miss gets a cause from the fixed list, and a cause seen twice is a repeat. Offline."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from launch import faults, misscause as mc, predictions as pr, untied as un  # noqa: E402
from test_predictions import FLOWN, scored, snap, upcoming  # noqa: E402

T = "2026-11-29T15:47:23Z"
TIE = {"made": True, "value": "time and place", "windows": [["2026-11-29T15:30:00Z", "2026-11-29T16:43:00Z"]]}
BAND = {"made": True, "value": "2026-11-29T16:19:00Z", "lo": "2026-11-29T16:15:00Z", "hi": "2026-11-29T16:50:18Z",
        "method": "launch-1.0"}


def entry(**kw):
    """Cygnus NG-25 from Cape Canaveral, 29 Nov 2026, as the run of 14:46 UTC read it."""
    rd = {"liftoff": BAND, "notice_tie": TIE, **kw.pop("readings", {})}
    return {"id": "ll2:ng25", "site": "Cape Canaveral", "pad": [-80.577, 28.562], "net": T, "net_precision": "Second",
            "liftoff": T, "readings": rd, **kw}


REC = {"site": "Cape Canaveral", "pad": [-80.577, 28.562]}


def causes(e, act, rec=REC, changed=pr.CHANGED):
    rows = [pr.score_row(k, e["readings"][k], act, e) for k in pr.KEYS if k in e["readings"]]
    mc.attach(rows, e, rec, changed)
    return {w["key"]: w.get("cause") for w in rows}


class InclinationSpread(unittest.TestCase):
    def test_near_miss_is_spread_far_miss_is_unexplained(self):
        near = {"key": "inclination", "verdict": "miss", "actual": 40.0, "range": [40.2, 42.2], "error": -1.2}
        far = {"key": "inclination", "verdict": "miss", "actual": 45.0, "range": [48.7, 50.1], "error": -4.4}
        f = mc._Facts(None, None, [])
        c = mc.classify("inclination", near, f)
        self.assertEqual((c["id"], c["inputs"]["off_deg"]), ("spread", 0.2))
        self.assertEqual(mc.classify("inclination", far, f)["id"], "unexplained")


class Liftoff(unittest.TestCase):
    def test_listed_time_passed_over(self):
        c = causes(entry(), {"time": (T, "s")})["liftoff"]
        self.assertEqual((c["id"], c["inputs"]["precision"], c["inputs"]["listed_off_min"], c["current"]),
                         ("listed-time", "Second", 0.0, False))

    def test_spread_then_unexplained(self):
        coarse = entry(net_precision="Hour")
        self.assertEqual(causes(coarse, {"time": ("2026-11-29T16:00:00Z", "s")})["liftoff"]["id"], "spread")
        c = causes(coarse, {"time": ("2026-11-29T15:35:00Z", "s")})["liftoff"]     # 40 min off a 36-min band
        self.assertEqual((c["id"], c["inputs"]["off_min"], c["inputs"]["band_min"]), ("unexplained", 40.0, 36.0))

    def test_window_moved(self):
        c = causes(entry(net_precision="Hour"), {"time": ("2026-11-30T15:20:00Z", "s")})
        self.assertEqual((c["liftoff"]["id"], c["notice_tie"]["id"]), ("window-moved", "window-moved"))
        self.assertEqual(c["liftoff"]["inputs"]["windows"], TIE["windows"])

    def test_notice_read_in_part_comes_before_the_window(self):
        """A period lost from a notice's schedule is what puts a launch outside its windows (ideas#1117)."""
        e = entry(net_precision="Hour", readings={"notice_tie": {**TIE, "read_in_part": ["A6508/26 ZLHW"]}})
        c = causes(e, {"time": ("2026-11-30T15:20:00Z", "s")})
        self.assertEqual((c["liftoff"]["id"], c["notice_tie"]["id"], c["notice_tie"]["inputs"]),
                         ("notice-read-in-part", "notice-read-in-part", {"notices": ["A6508/26 ZLHW"]}))

    def test_site_moved_first(self):
        c = causes(entry(), {"time": (T, "s")}, rec={"site": "Vandenberg", "pad": [-120.611, 34.632]})["liftoff"]
        self.assertEqual((c["id"], c["inputs"]["flown_site"]), ("site-moved", "Vandenberg"))

    def test_a_hit_has_no_cause(self):
        self.assertIsNone(causes(entry(), {"time": ("2026-11-29T16:20:00Z", "s")})["liftoff"])


class Orbit(unittest.TestCase):
    PATH = {"made": True, "value": 188.8, "at": [-120.363, 29.902], "method": "launch-1.0",
            "basis": "bearing from the pad to its farthest closure area, then on the heading of sun-synchronous "
                     "inclination, about 97.6 there"}

    def test_orbit_assumed(self):
        """OneWeb L21 from Vandenberg, 7 Dec 2026: no inclination read, the path's last leg sun-synchronous."""
        e = entry(readings={"inclination": {"made": False}, "path": self.PATH})
        c = causes(e, {"time": (T, "s"), "inclination": (86.51, "GCAT")})["path"]
        self.assertEqual((c["id"], c["inputs"]["flown_inclination"]), ("orbit-assumed", 86.51))
        c = causes(entry(readings={"inclination": {"made": False}, "path": {**self.PATH, "basis": "areas"}}),
                   {"time": (T, "s"), "inclination": (86.51, "GCAT")})["path"]
        self.assertEqual(c["id"], "unexplained")

    def test_inclination_and_liftoff_come_first(self):
        inc = {"made": True, "value": 97.6, "lo": 97.0, "hi": 98.2, "method": "launch-1.23"}
        node = {"made": True, "value": 54.0, "lo": 53.9, "hi": 54.1, "method": "launch-1.23"}
        e = entry(net_precision="Hour", readings={"inclination": inc, "path": self.PATH, "node_time": node})
        c = causes(e, {"time": ("2026-11-29T15:35:00Z", "s"), "inclination": (86.51, "GCAT"), "node": (70.0, "s")})
        self.assertEqual((c["inclination"]["id"], c["path"]["id"], c["node_time"]["id"]),
                         ("unexplained", "inclination-off", "liftoff-off"))
        self.assertEqual(c["node_time"]["inputs"]["liftoff_cause"], "unexplained")
        self.assertTrue(c["node_time"]["current"])

    def test_taiyuan_11_dec_2026(self):
        """GF7-02: liftoff and inclination hit, the plane missed by a predictor changed since (launch-1.17)."""
        _, sc = scored()
        w = {r["key"]: r for r in sc["launches"][0]["rows"]}
        self.assertEqual(w["node_time"]["cause"]["id"], "unexplained")
        self.assertEqual(w["node_time"]["cause"]["inputs"]["calibration"]["count"], 5)
        self.assertFalse(w["node_time"]["cause"]["current"])
        self.assertEqual([k for k, x in w.items() if "cause" in x], ["node_time"])
        p = {q["key"]: q for q in sc["predictions"]}
        self.assertEqual((p["node_time"]["causes"], "causes" in p["liftoff"]), ({"unexplained": 1}, False))
        self.assertEqual((sc["repeats"], [c["id"] for c in sc["causes"]]), ([], [*mc.CAUSES, *un.CAUSES]))
        json.dumps(sc)

    def test_site_moved_from_the_record(self):
        _, sc = scored(recs=[dict(FLOWN, pad=[100.291, 40.958], site="Jiuquan")])
        w = {r["key"]: r for r in sc["launches"][0]["rows"]}
        self.assertEqual({x["cause"]["id"] for x in w.values() if x.get("cause")}, {"site-moved"})


class Capture(unittest.TestCase):
    def test_read_in_part_is_recorded(self):
        area = {"id": "A6387/26 ZXXX", "read_faults": [{"part": "B)", "why": "lost"}]}
        run = snap(areas=[area])
        run["matches"][0]["area_i"] = 0
        [e] = pr.capture([upcoming()], run)
        self.assertEqual(e["readings"]["notice_tie"]["read_in_part"], ["A6387/26 ZXXX"])
        run["areas"] = [{"id": "A6387/26 ZXXX"}]
        [e] = pr.capture([upcoming()], run)
        self.assertNotIn("read_in_part", e["readings"]["notice_tie"])   # a full read adds nothing to the reading


class Calls(unittest.TestCase):
    def test_odds(self):
        for p, want in ((0.97, "against-odds"), (0.9, "against-odds"), (0.86, "chance")):
            row = pr.score_row("vehicle", {"made": True, "value": "Lijian-1", "p": p, "method": pr.CHANGED["vehicle"]},
                               {"vehicle": ("Ceres-1", "GCAT")})
            mc.attach([row], {}, {}, pr.CHANGED)
            self.assertEqual((row["cause"]["id"], row["cause"]["inputs"]["flew"], row["cause"]["current"]),
                             (want, "Ceres-1", True), p)


def miss(i, t, key="liftoff", cause="listed-time", cur=True):
    return {"id": i, "record": "gcat:" + i, "label": i, "time": t,
            "rows": [{"key": key, "verdict": "miss", "error": 1.0, "cause": {"id": cause, "inputs": {}, "current": cur}}]}


class Repeats(unittest.TestCase):
    def test_a_cause_seen_twice(self):
        got = mc.repeats([miss("b", "2026-12-20T00:00:00Z"), miss("a", "2026-12-19T00:00:00Z"),
                          miss("c", "2026-12-21T00:00:00Z", key="path")])
        self.assertEqual([(r["id"], r["n"], r["since"]) for r in got],
                         [("miss:liftoff:listed-time", 2, "2026-12-20T00:00:00Z")])
        self.assertEqual([f["id"] for f in got[0]["fixtures"]], ["a", "b"])

    def test_spread_chance_and_changed_predictors_open_none(self):
        self.assertEqual(mc.repeats([miss("a", "1", cause="spread"), miss("b", "2", cause="spread")]), [])
        self.assertEqual(mc.repeats([miss("a", "1", key="vehicle", cause="chance"),
                                     miss("b", "2", key="vehicle", cause="chance")]), [])
        self.assertEqual(mc.repeats([miss("a", "1", cur=False), miss("b", "2")]), [])

    def test_published_as_faults(self):
        reps = mc.repeats([miss("b", "2026-12-20T00:00:00Z"), miss("a", "2026-12-19T00:00:00Z")])
        doc = faults.collect([], "2026-12-21T00:00:00Z", reps)
        [f] = doc["faults"]
        self.assertEqual((f["id"], f["kind"], f["opened"], f["deadline"], f["subject"], f["link"].split("/")[-1]),
                         ("miss:liftoff:listed-time", "repeat-miss", "2026-12-20T00:00:00Z", "2026-12-21T00:00:00Z",
                          "liftoff: listed-time", "#method?liftoff"))
        self.assertEqual(set(f), {"id", "kind", "program", "opened", "deadline", "subject", "detail", "link"})
        self.assertIn("listed time passed over", f["detail"])
        self.assertIn("a (2026-12-19), b (2026-12-20)", f["detail"])
        store = {"launches": [
            {"id": "ll2:x", "label": "X", "net": "2026-12-23T00:00:00Z", "readings": {"liftoff": {"made": True}}},
            {"id": "ll2:y", "label": "Y", "net": "2026-12-22T00:00:00Z", "readings": {"liftoff": {"made": False}}},
            {"id": "ll2:z", "label": "Z", "net": "2026-12-19T00:00:00Z", "frozen": "t", "readings": {"liftoff": {"made": True}}}],
            "closures": [{"id": "closure:k", "site": "Jiuquan", "opens": "2026-12-22T02:00:00Z",
                          "readings": {"vehicle": {"made": True}}}]}
        reps = mc.repeats([miss("b", "2026-12-20T00:00:00Z"), miss("a", "2026-12-19T00:00:00Z")], store, "2026-12-21T00:00:00Z")
        part = {"id": "A1/26 ZLHW", "span": {"start": "2026-12-22T00:00:00Z", "end": "2026-12-24T00:00:00Z"},
                "read_faults": [{"part": "B)", "why": "lost"}]}
        doc = faults.collect([part], "2026-12-21T00:00:00Z", reps)
        self.assertEqual([(f["id"], f["deadline"]) for f in doc["faults"]],
                         [("read:A1/26 ZLHW", "2026-12-22T00:00:00Z"), ("miss:liftoff:listed-time", "2026-12-23T00:00:00Z")])
        self.assertTrue(doc["faults"][1]["detail"].endswith("Next it could touch: X."))
        self.assertEqual(mc.next_affected(store, "vehicle", "2026-12-21T00:00:00Z")["label"], "Closure near Jiuquan")
        self.assertEqual(faults.collect([], "x")["faults"], [])
        json.dumps(doc)

    def test_current(self):
        self.assertEqual([mc.current(m, "launch-1.20") for m in ("launch-1.15", "launch-1.20", "launch-1.23", None)],
                         [False, True, True, False])

    def test_every_key_scored_has_rules(self):
        self.assertEqual(set(mc.RULES), set(pr.KEYS) - {"stage_roles"} | {"azimuth"})
        for k, cs in mc.RULES.items():
            self.assertTrue(set(cs) <= set(mc.CAUSES) and cs[-1] in ("unexplained", "chance"), k)


class Doc(unittest.TestCase):
    def test_every_cause_is_described(self):
        text = (ROOT / "doctrine" / "predictions.md").read_text(encoding="utf-8")
        for c in mc.CAUSES:
            self.assertIn(f"`{c}`", text)


if __name__ == "__main__":
    unittest.main()
