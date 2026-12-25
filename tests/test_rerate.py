"""launch/rerate.py: rebuilding the repeat-area rates, the back-test that decides it, and the append-only log. Offline."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from launch import rerate as RR  # noqa: E402


def call(time, right, cls="payload_series", group="1", n=0):
    return {"cls": cls, "group": group, "id": f"gcat:{time}-{n}", "time": time, "right": right}


def cal(k1, n1, k2=9, n2=10):
    def r(k, n):
        return {"k": k, "n": n, "rate": round(k / n, 2), "lo": 0.0, "hi": 1.0}
    return {"launches_read": "2026-12-01T00:00:00Z",
            "payload_series": {"groups": {"1": r(k1, n1), "2+": r(k2, n2)}, "all": r(k1 + k2, n1 + n2)},
            "vehicle": {"groups": {"1": r(8, 10)}, "all": r(8, 10)},
            "near_series": {"iou": 0.7, "all": r(7, 10)}, "vehicle_drop": {"tol_nm": 10, "all": r(6, 10)}}


class Blocks(unittest.TestCase):
    def test_origin(self):
        self.assertEqual(RR._origin("2025-03-15T00:00:00Z", "2025-01-01", 1), "2025-03-01")
        self.assertEqual(RR._origin("2025-03-15T00:00:00Z", "2025-01-01", 3), "2025-01-01")
        self.assertEqual(RR._origin("2026-01-02T00:00:00Z", "2025-12-01", 1), "2026-01-01")

    def test_start(self):
        self.assertEqual(RR.backtest_start("2026-12-25T18:46:23Z"), "2024-12-01")


class Backtest(unittest.TestCase):
    def test_fixed_and_rebuilt(self):
        # Before the span: 1 right in 2. In the span: Jan right (both rates 0.5), Feb right (rebuilt: 2 of 3).
        cs = [call("2024-11-01T00:00:00Z", True, n=1), call("2024-11-02T00:00:00Z", False, n=2),
              call("2025-01-10T00:00:00Z", True, n=3), call("2025-02-10T00:00:00Z", True, n=4)]
        bt = RR.backtest(cs, "2025-01-01")
        self.assertEqual(bt["n"], 2)
        self.assertEqual(bt["fixed"], 0.25)
        self.assertEqual(bt["refit"], round((0.25 + (1 / 3) ** 2) / 2, 4))
        self.assertLess(bt["diff"]["mean"], 0)
        self.assertEqual(bt["by_class"][0]["before"], 2)

    def test_class_with_no_past_is_left_out(self):
        bt = RR.backtest([call("2025-02-01T00:00:00Z", True, cls="vehicle")], "2025-01-01")
        self.assertEqual(bt["n"], 0)
        self.assertEqual(RR.decide(bt), (False, "no call in the back-test span"))

    def test_classes_kept_apart(self):
        cs = [call("2024-11-01T00:00:00Z", True, n=1), call("2024-11-01T00:00:00Z", False, group="2+", n=2),
              call("2025-01-05T00:00:00Z", True, n=3), call("2025-01-05T00:00:00Z", True, group="2+", n=4)]
        bt = RR.backtest(cs, "2025-01-01")
        self.assertEqual({(r["group"], r["fixed_rate"]) for r in bt["by_class"]}, {("1", 1.0), ("2+", 0.0)})


class Decide(unittest.TestCase):
    def bt(self, lo, hi, mean=0.001):
        return {"n": 100, "fixed": 0.12, "refit": 0.121, "diff": {"mean": mean, "lo": lo, "hi": hi}}

    def test_noise_ships(self):
        self.assertTrue(RR.decide(self.bt(-0.002, 0.003))[0])

    def test_clearly_worse_stops(self):
        ok, why = RR.decide(self.bt(0.001, 0.004, 0.002))
        self.assertFalse(ok)
        self.assertIn("clearly worse", why)

    def test_paired_range_holds_the_mean(self):
        d = RR.paired([0.1, -0.05, 0.02, 0.0, 0.03] * 10)
        self.assertLessEqual(d["lo"], d["mean"])
        self.assertLessEqual(d["mean"], d["hi"])
        self.assertEqual(d, RR.paired([0.1, -0.05, 0.02, 0.0, 0.03] * 10))   # the same seed, the same range
        self.assertEqual(RR.paired([]), {"mean": None, "lo": None, "hi": None})


class Record(unittest.TestCase):
    def test_rates_flatten(self):
        r = RR.rates(cal(7, 10))
        self.assertEqual(set(r), {"payload_series 1", "payload_series 2+", "vehicle 1", "near_series all",
                                  "vehicle_drop all"})
        self.assertEqual(r["payload_series 1"], {"k": 7, "n": 10, "rate": 0.7})
        self.assertEqual(RR.rates(None), {})

    def test_since_scores_unseen_calls_with_stored_rates(self):
        cs = [call("2026-11-30T00:00:00Z", False, n=1), call("2026-12-05T00:00:00Z", True, n=2)]
        s = RR.since(cs, cal(7, 10), "2026-12-01T00:00:00Z")
        self.assertEqual((s["n"], s["right"], s["brier"]), (1, 1, 0.09))

    def test_ledger_counts_scored_calls_with_a_probability(self):
        scores = {"launches": [{"rows": [{"key": "payload_series", "verdict": "hit", "brier": 0.017},
                                         {"key": "payload_series", "verdict": "not made"},
                                         {"key": "liftoff", "verdict": "hit"}]}],
                  "closures": [{"rows": [{"key": "vehicle", "verdict": "no launch"}]}]}
        led = RR.ledger(scores)
        self.assertEqual(led["payload_series"], {"n": 1, "hits": 1, "brier": 0.017})
        self.assertEqual(led["vehicle"], {"n": 0, "hits": 0, "brier": None})

    def test_run_and_append(self):
        cs = [call("2024-11-01T00:00:00Z", True, n=1), call("2025-01-10T00:00:00Z", True, n=2)]
        e = RR.run(cal(7, 10), cal(8, 11), cs, None, "2026-12-25T00:00:00Z", now="2026-12-25T19:00:00Z")
        self.assertEqual(e["changed"], ["payload_series 1"])
        self.assertTrue(e["shipped"])
        same = RR.run(cal(7, 10), cal(7, 10), cs, None, "2026-12-25T00:00:00Z", now="2026-12-25T19:00:00Z")
        self.assertFalse(same["shipped"])
        self.assertEqual(same["why"], "no rate changed")
        log = RR.append(RR.append(None, e), same)
        self.assertEqual([x["run_at"] for x in log["runs"]], ["2026-12-25T19:00:00Z"] * 2)
        self.assertIs(log["runs"][0]["shipped"], True)

    def test_stored_log_is_append_only(self):
        p = ROOT / "history" / "rerate_log.json"
        if p.exists():
            import json
            runs = json.loads(p.read_text(encoding="utf-8"))["runs"]
            self.assertTrue(runs)
            self.assertEqual([r["run_at"] for r in runs], sorted(r["run_at"] for r in runs))


if __name__ == "__main__":
    unittest.main()
