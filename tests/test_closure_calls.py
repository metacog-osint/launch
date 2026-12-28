"""Launch's call on a closure with no listed launch (launch-1.83): likelihood terms, the counts behind ranges, the
closure's site, expected liftoff and day, the chance that nothing flies, and how those calls are scored."""
import unittest

from launch import incbias
from launch import predictions as pr

SITES = {"Jiuquan": {"pad": [100.291, 40.958]}}
N1 = "A6508/26 ZLHW"
WIN = ("2026-12-18T02:20:00Z", "2026-12-18T04:38:00Z")
VEH = {"made": True, "value": "Lijian-1", "p": 0.97, "lo": 0.93, "hi": 0.99, "right": 133, "cases": 137, "shared_by": 2,
       "confidence": "moderate", "inputs": ["repeat areas"]}
EXPECT = {"site": "Jiuquan", "nm": 40, "median_min": 30, "q1_min": 10, "q3_min": 60, "launches": 25,
          "at": "2026-12-18T02:50:00Z"}


def snap(at, *, long=None, expect=EXPECT, site="Jiuquan", windows=(WIN,)):
    row = {"id": "unlisted:" + N1, "site": site, "start": windows[0][0], "end": windows[0][1], "nm": 40,
           "expect": expect, "notices": [{"key": N1, "source": "faa-nms"}], "call": {"vehicle": VEH}}
    if long:
        row["long"] = long
    if not site:
        row["site_call"] = {"made": False, "state": "unclear", "why": "its areas fit no one site"}
    return {"generated_at": at, "method_version": "launch-1.83", "lanes": {}, "matches": [], "planes": [],
            "areas": [{"id": N1, "windows": [{"start": a, "end": b} for a, b in windows]}], "unlisted": [row]}


def flew(t="2026-12-18T02:31:00Z"):
    return {"id": "gcat:2026-290", "status": "launched", "time": t, "kind": "Orbital", "label": "Lijian-1 test",
            "vehicle": "Lijian-1", "site": "Jiuquan", "pad": [100.1, 40.85], "programmes": [], "sources": ["gcat"]}


class Words(unittest.TestCase):
    def test_a_probability_carries_its_term_apart_from_confidence(self):
        x = pr.worded(dict(VEH))
        self.assertEqual((x["likelihood"], x["confidence"]), ("Almost certain", "moderate"))
        self.assertNotIn("likelihood", pr.worded({"made": False, "why": "x"}))

    def test_a_term_alone_is_no_new_reading(self):
        old = {**VEH, "predicted_at": "a", "since": "a", "method": "m"}
        new = pr.worded({**VEH, "predicted_at": "b", "since": "b", "method": "m"})
        got = pr._renew(old, new)
        self.assertEqual((got["since"], got["predicted_at"], got["likelihood"]), ("a", "b", "Almost certain"))
        self.assertNotIn("prev", got)

    def test_the_inclination_range_names_its_count(self):
        reads = [{"inc": 97.5, "n": 12, "sd": 0.5, "nm": 300, "az": 190, "half": 1},
                 {"inc": 97.0, "n": 4, "sd": 2.0, "nm": 600, "az": 190, "half": 1}]
        self.assertEqual(incbias.combine(40.9, reads)["launches"], 12)


class Capture(unittest.TestCase):
    def test_site_liftoff_and_no_launch(self):
        [e] = pr.capture_closures(snap("2026-12-18T00:11:00Z"), SITES)
        r = e["readings"]
        self.assertEqual((r["site"]["value"], r["site"]["nm"]), ("Jiuquan", 40))
        self.assertEqual((r["liftoff"]["value"], r["liftoff"]["lo"], r["liftoff"]["hi"], r["liftoff"]["day"],
                          r["liftoff"]["launches"]),
                         ("2026-12-18T02:50:00Z", "2026-12-18T02:30:00Z", "2026-12-18T03:20:00Z", "2026-12-18", 25))
        k, n, _ = pr.NO_LAUNCH_RATES["short"]
        x = r["no_launch"]
        self.assertEqual((x["p"], x["right"], x["cases"], x["windows"], x["confidence"]),
                         (round(k / n, 2), k, n, "short", "low"))
        self.assertTrue(x["lo"] < x["p"] < x["hi"])
        self.assertIn("likelihood", x)
        self.assertEqual(r["vehicle"]["likelihood"], "Almost certain")

    def test_a_long_row_gives_no_time_but_a_chance(self):
        [e] = pr.capture_closures(snap("2026-12-18T00:11:00Z", long="fits in place", expect=None), SITES)
        r = e["readings"]
        self.assertFalse(r["liftoff"]["made"])
        self.assertIn("this long", r["liftoff"]["why"])
        self.assertEqual(r["no_launch"]["windows"], "long")
        self.assertEqual(r["site"]["basis"], "fits the site's history in place")

    def test_no_site_no_call(self):
        [e] = pr.capture_closures(snap("2026-12-18T00:11:00Z", site=None, expect=None), SITES)
        r = e["readings"]
        self.assertEqual({r[k]["state"] for k in ("site", "liftoff", "no_launch")}, {"unclear"})


class Score(unittest.TestCase):
    def scored(self, recs, now):
        doc = pr.update([None], [], {}, "2026-12-18T00:11:00Z", pr.capture_closures(snap("2026-12-18T00:11:00Z"), SITES))
        doc = pr.update([doc], [], pr.flown_times(recs), now, [])
        sc = pr.score(doc, recs, [], {}, "m", now)
        [c] = sc["closures"]
        return {w["key"]: w for w in c["calls"]}, {t["key"]: t for t in sc["closure_calls"]}

    def test_a_launch_flew(self):
        rows, tot = self.scored([flew()], "2026-12-18T12:00:00Z")
        p = pr.NO_LAUNCH_RATES["short"][0] / pr.NO_LAUNCH_RATES["short"][1]
        self.assertEqual((rows["no_launch"]["verdict"], rows["no_launch"]["actual"]), ("miss", "launch"))
        self.assertAlmostEqual(rows["no_launch"]["brier"], round(round(p, 2) ** 2, 3))
        self.assertEqual((rows["liftoff"]["verdict"], rows["liftoff"]["error"]), ("hit", -19.0))
        self.assertEqual((tot["no_launch"]["misses"], tot["liftoff"]["hits"]), (1, 1))

    def test_nothing_flew(self):
        rows, tot = self.scored([], "2026-12-30T00:00:00Z")
        self.assertEqual((rows["no_launch"]["verdict"], rows["no_launch"]["actual"]), ("hit", "no launch"))
        self.assertEqual(rows["liftoff"]["verdict"], "no launch")
        self.assertEqual(tot["liftoff"]["n"], 0)
        self.assertIn("brier", tot["no_launch"])

    def test_open_until_the_wait_is_over(self):
        rows, _ = self.scored([], "2026-12-19T00:00:00Z")
        self.assertEqual(rows["no_launch"]["verdict"], "open")


if __name__ == "__main__":
    unittest.main()
