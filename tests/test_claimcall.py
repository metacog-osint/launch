"""launch/claimcall.py: the payload call from public claims, only where the repeat areas give none."""
import unittest

from launch import claimcall as CC, nocall, repeats


def claim(**k):
    return {"launch": "ll2:x", "series": "Yaogan", "rested_on": "reported", "firmness": "stated",
            "posted_utc": "2026-12-15T00:00:00Z", "source_kind": "watcher", "link": None, **k}


def rec(call=None, **k):
    return {"id": "ll2:x", "status": "upcoming", "time": "2026-12-18T17:04:00Z",
            "call": {"payload_series": call or nocall.none(nocall.UNKNOWN, repeats.NOT_USED)}, **k}


class ClaimCall(unittest.TestCase):
    def test_reported_and_guessed_rates(self):
        c = CC.call([claim()], "2026-12-18T00:00:00Z")
        self.assertEqual((c["value"], c["p"], c["right"], c["cases"]), ("Yaogan", 0.86, 108, 125))
        self.assertEqual(c["inputs"], [CC.INPUT])
        g = CC.call([claim(firmness="guessed")], None)
        self.assertEqual((g["p"], g["rested_on"]), (0.79, CC.WORKED_OUT))
        self.assertEqual(CC.call([claim(rested_on="worked out")], None)["p"], 0.79)
        self.assertEqual(CC.call([claim(firmness="guessed"), claim()], None)["p"], 0.86)

    def test_no_call(self):
        self.assertIsNone(CC.call([claim(rested_on="announced")], None))
        self.assertIsNone(CC.call([claim(rested_on="not stated")], None))
        self.assertIsNone(CC.call([claim(posted_utc="2026-12-19T00:00:00Z")], "2026-12-18T17:04:00Z"))   # after lift-off
        c = CC.call([claim(), claim(series="Gaofen")], None)
        self.assertEqual((c["made"], c["state"]), (False, nocall.UNCLEAR))

    def test_attach_only_where_repeat_areas_give_none(self):
        made = {"made": True, "value": "Gaofen", "p": 0.87, "inputs": [repeats.INPUT]}
        rs = [rec(), rec(made), rec(id="ll2:y"), rec(nocall.none(nocall.NO_USE, nocall.NO_ORBIT))]
        rs[3]["id"] = "ll2:x"
        self.assertEqual(CC.attach(rs, [claim()]), 1)
        self.assertEqual(rs[0]["call"]["payload_series"]["value"], "Yaogan")
        self.assertEqual(rs[1]["call"]["payload_series"]["value"], "Gaofen")   # the repeat areas' call stands
        self.assertFalse(rs[2]["call"]["payload_series"]["made"])
        self.assertFalse(rs[3]["call"]["payload_series"]["made"])              # suborbital

    def test_show_lists_every_claim_before_lift_off(self):
        made = {"made": True, "value": "Gaofen", "p": 0.87, "inputs": [repeats.INPUT]}
        rs = [rec(made), rec(id="ll2:y")]
        cs = [claim(posted_utc="2026-12-16T00:00:00Z", series="Gaofen", rested_on="announced"), claim(),
              claim(posted_utc="2026-12-19T00:00:00Z"), claim(launch="ll2:z")]
        self.assertEqual(CC.show(rs, cs), 1)
        got = rs[0]["public_claims"]
        self.assertEqual([(c["series"], c["posted_utc"]) for c in got],
                         [("Yaogan", "2026-12-15T00:00:00Z"), ("Gaofen", "2026-12-16T00:00:00Z")])   # after lift-off left out
        self.assertEqual(set(got[0]), set(CC.SHOWN))
        self.assertNotIn("public_claims", rs[1])
        self.assertEqual(rs[0]["call"]["payload_series"]["value"], "Gaofen")   # the call is untouched

    def test_words(self):
        r = rec()
        CC.attach([r], [claim()])
        w = repeats.words(r)
        self.assertTrue(w.startswith("Payload series Yaogan is very likely (86% chance), from 1 unconfirmed public claim"), w)
        self.assertIn("108 of 125", w)
        self.assertIn("Confidence: low", w)

    def test_check(self):
        self.assertEqual(CC.check({"claims": [claim()]}), [])
        bad = CC.check({"claims": [claim(series="Rideshare", rested_on="heard", posted_utc="2026-12-15 00:00")]})
        self.assertEqual(len(bad), 3, bad)
        self.assertTrue(CC.check({"claims": [{"launch": "ll2:x"}]}))

    def test_reviewed_file_loads(self):
        from pathlib import Path
        CC.load(Path(__file__).resolve().parents[1] / "history" / "claims_live.json")


if __name__ == "__main__":
    unittest.main()
