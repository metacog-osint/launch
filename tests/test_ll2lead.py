"""launch/ll2lead.py: Launch's vehicle and payload series calls against Launch Library 2's listing, on made-up rows."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from launch import ll2lead  # noqa: E402

KZ, YG, F9 = "aaaa-kz", "bbbb-yg", "cccc-f9"


def scores(*launches):
    return {"launches": list(launches)}


def launch(lid, rows, label="x"):
    return {"id": "ll2:" + lid, "label": label, "time": "2026-12-21T18:37:00Z", "rows": rows}


def log(*entries):
    return {"launches": [{"ll2": lid, "events": evs} for lid, evs in entries]}


LISTED = {"kind": "listed", "source": "ll2", "at": "2026-12-17T19:46:30Z"}


class LeadOverLL2(unittest.TestCase):
    def test_vehicle_differs_and_launch_was_right(self):
        # A closure call of Kuaizhou-1A, made before the listing, which named Kuaizhou 11 and was corrected after liftoff.
        sc = scores(launch(KZ, [{"key": "vehicle", "predicted": "Kuaizhou-1A", "listed": "Kuaizhou 11", "actual": "Kuaizhou 1A",
                                 "verdict": "hit", "closure": "closure:A1/26 ZLHW"}]))
        cl = log((KZ, [LISTED, {"kind": "detail", "at": "2026-12-21T20:22:26Z", "sources": ["ll2"],
                                "fields": {"vehicle": ["Kuaizhou 11", "Kuaizhou 1A"]}}]))
        pred = {"closures": [{"id": "closure:A1/26 ZLHW", "readings": {"vehicle": {"made": True, "since": "2026-12-17T08:46:26Z"}}}]}
        d = ll2lead.build(sc, cl, pred)
        r = d["rows"][0]
        self.assertEqual((r["class"], r["ll2_basis"], r["lead"]), ("Launch right", "corrected", "ahead"))
        self.assertEqual(r["lead_h"], 107.6)
        v = d["facts"]["vehicle"]
        self.assertEqual((v["n"], v["differ"], v["Launch right"], v["ahead"], v["median_h"]), (1, 1, 1, 1, 107.6))

    def test_payload_named_before_the_listing_had_one(self):
        sc = scores(launch(YG, [{"key": "payload_series", "predicted": "Yaogan", "listed": None, "actual": "Yaogan", "verdict": "hit"}]))
        cl = log((YG, [{"kind": "listed", "source": "ll2", "at": "2026-12-15T00:00:00Z"},
                       {"kind": "detail", "at": "2026-12-18T18:46:34Z", "sources": ["ll2"],
                        "fields": {"mission": ["Unknown Payload", "Yaogan 50-05"]}}]))
        pred = {"launches": [{"id": "ll2:" + YG, "readings": {"payload_series": {"made": True, "since": "2026-12-14T18:49:48Z"}}}]}
        r = ll2lead.build(sc, cl, pred)["rows"][0]
        self.assertEqual((r["class"], r["listed_none"], r["ll2_basis"], r["lead_h"]), ("Launch right", True, "mission name changed", 95.95))

    def test_agree_and_behind(self):
        sc = scores(launch(F9, [{"key": "vehicle", "predicted": "Falcon 9", "listed": "Falcon 9", "actual": "Falcon 9", "verdict": "hit"}]))
        cl = log((F9, [{"kind": "listed", "source": "ll2", "at": "2026-12-14T23:21:59Z"}]))
        pred = {"launches": [{"id": "ll2:" + F9, "readings": {"vehicle": {"made": True, "since": "2026-12-23T05:17:17Z"}}}]}
        d = ll2lead.build(sc, cl, pred)
        r = d["rows"][0]
        self.assertEqual((r["class"], r["ll2_basis"], r["lead"]), ("agree", "first listing", "behind"))
        self.assertEqual(d["facts"]["vehicle"]["differ"], 0)

    def test_listing_right_open_and_never(self):
        sc = scores(launch("d", [{"key": "vehicle", "predicted": "LM-2D", "listed": "LM-4B", "actual": "LM-4B", "verdict": "miss"}]),
                    launch("e", [{"key": "vehicle", "predicted": "LM-2D", "listed": "LM-4B", "actual": None, "verdict": "open"}]),
                    launch("f", [{"key": "vehicle", "predicted": "LM-2D", "listed": None, "actual": "LM-2D", "verdict": "hit"}]))
        d = ll2lead.build(sc, log(("d", [LISTED])), {})
        cls = {r["id"]: (r["class"], r.get("lead")) for r in d["rows"]}
        self.assertEqual(cls, {"ll2:d": ("listing right", None), "ll2:e": ("open", None), "ll2:f": ("Launch right", None)})
        sc2 = scores(launch("f", [{"key": "vehicle", "predicted": "LM-2D", "listed": None, "actual": "LM-2D", "verdict": "hit"}]))
        pred = {"launches": [{"id": "ll2:f", "readings": {"vehicle": {"made": True, "since": "2026-12-01T00:00:00Z"}}}]}
        self.assertEqual(ll2lead.build(sc2, log(("f", [LISTED])), pred)["rows"][0]["lead"], "listing never")

    def test_no_call_counts_nothing_and_n_is_zero(self):
        sc = scores(launch(F9, [{"key": "vehicle", "predicted": None, "listed": "Falcon 9", "actual": "Falcon 9", "verdict": "not made"},
                                {"key": "path", "predicted": 190.0, "verdict": "hit"}]))
        d = ll2lead.build(sc, log(), {})
        self.assertEqual(d["rows"], [])
        for f in ("vehicle", "payload_series"):
            self.assertEqual((d["facts"][f]["n"], d["facts"][f]["median_h"]), (0, None))
        self.assertIn("path", d["not_compared"])
        self.assertIsNone(ll2lead.build(None, None, None))

    def test_names_compared_without_case_or_dashes(self):
        self.assertEqual(ll2lead.norm("Kuaizhou-1A"), ll2lead.norm("kuaizhou 1a"))


if __name__ == "__main__":
    unittest.main()
