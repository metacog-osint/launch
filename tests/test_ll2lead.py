"""launch/ll2lead.py: Launch's vehicle and payload series calls against Launch Library 2's listing, on made-up rows."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from launch import changelog, ll2lead, ll2updates  # noqa: E402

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

    def test_a_note_after_the_freeze_does_not_stand_for_the_listing(self):
        note = {"kind": "update", "source": "ll2", "at": "2026-12-20T00:00:00Z", "comment": "Payload is Yaogan 50-05."}
        w = {"key": "payload_series", "predicted": "Yaogan", "predicted_at": "2026-12-18T00:00:00Z", "listed": None, "actual": "Yaogan"}
        r = ll2lead.row({"id": "ll2:x", "time": "2026-12-19T00:00:00Z"}, w, "2026-12-15T00:00:00Z", {"events": [LISTED, note]})
        self.assertEqual((r["class"], r.get("noted"), r["ll2_basis"], r["lead_h"]), ("Launch right", None, "note", 120.0))

    def test_a_note_that_names_another_series(self):
        note = {"kind": "update", "source": "ll2", "at": "2026-12-14T00:00:00Z", "comment": "Probably a Gaofen satellite."}
        w = {"key": "payload_series", "predicted": "Yaogan", "predicted_at": "2026-12-18T00:00:00Z", "listed": None}
        r = [ll2lead.row({"id": "ll2:x"}, {**w, "actual": a}, None, {"events": [note]})["class"] for a in ("Gaofen", "Yaogan", None)]
        self.assertEqual(r, ["listing right", "Launch right", "open"])

    def test_what_a_note_names(self):
        self.assertEqual(ll2lead.series_named("identities uncertain, probably with Yaogan-50 series satellites"), ["Yaogan"])
        self.assertEqual(ll2lead.series_named("Aerjiliya Yaogan-3A"), [])          # a customer's satellite, not the series
        self.assertEqual(ll2lead.series_named("Launch success."), [])
        self.assertEqual(ll2lead.notes({"events": [{"kind": "update", "source": "ll2", "at": "x", "comment": "Yaogan or Gaofen"}]}), [])
        self.assertTrue(ll2lead.HEDGE.search("payload probably Yaogan"))
        self.assertFalse(ll2lead.HEDGE.search("See https://forum.example/index.php?topic=1 for Yaogan"))

    def test_names_compared_without_case_or_dashes(self):
        self.assertEqual(ll2lead.norm("Kuaizhou-1A"), ll2lead.norm("kuaizhou 1a"))


class YaoganLaunches(unittest.TestCase):
    """The launches of 18 and 26 Dec 2026, from the stores: Launch Library 2's notes named the series first."""
    LM6A, LM4B = "ll2:71b49ac5-941f-4804-9943-e9346877914a", "ll2:517a5db1-26e7-499c-9b1b-67a81d88e7bd"

    @classmethod
    def setUpClass(cls):
        d = json.loads((pathlib.Path(__file__).parent / "fixtures" / "ll2_yaogan.json").read_text(encoding="utf-8"))
        extra = [ll2updates.handed_in(d["store"], d["ledger"], None, "2026-12-30T00:00:00Z")]
        cls.d = d
        cls.log = changelog.build(d["store"], d["ledger"], None, None, None, None, "2026-12-30T00:00:00Z", extra)
        cls.out = ll2lead.build(d["scores"], cls.log, d["predictions"])
        cls.rows = {r["id"]: r for r in cls.out["rows"]}

    def test_neither_is_a_lead_for_launch(self):
        s = self.out["facts"]["payload_series"]
        self.assertEqual((s["n"], s["same as a note"], s["differ"], s["Launch right"], s["ahead"], s["listing never"]), (2, 2, 0, 0, 0, 0))
        self.assertEqual((s["behind"], s["measured"], s["median_h"], s["leads_by"]["hedged note"]), (2, 2, -53.34, 2))

    def test_each_note_counts_from_its_own_time(self):
        a, b = self.rows[self.LM6A], self.rows[self.LM4B]
        self.assertEqual((a["ll2_right_at"], a["ll2_basis"], a["lead_h"], a["ll2_listed_at"]),
                         ("2026-12-14T07:36:00Z", "hedged note", -11.23, "2026-12-18T18:46:34Z"))
        self.assertEqual((b["ll2_right_at"], b["ll2_basis"], b["lead_h"], b["ll2_listed_at"]),
                         ("2026-12-17T19:06:00Z", "hedged note", -95.44, "2026-12-26T18:49:09Z"))

    def test_the_name_taken_after_the_flight_is_recorded(self):
        def names(lid):
            e = next(x for x in self.log["launches"] if x.get("ll2") == lid[4:])
            return [(v["at"], v["fields"]["mission"], v.get("at_basis")) for v in e["events"] if v["kind"] == "detail"]
        self.assertEqual(names(self.LM4B), [("2026-12-26T18:49:09Z", ["Unknown Payload", "Yaogan 56-04 to 09"], "LL2 last updated")])
        self.assertEqual(names(self.LM6A), [("2026-12-18T18:46:34Z", ["Unknown Payload", "Yaogan 50-05"], None)])   # logged already, once

    def test_the_correction_keeps_the_old_rule_and_figures(self):
        c = self.out["corrections"][0]
        self.assertEqual((c["was"]["n"], c["was"]["Launch right"], c["was"]["median_h"], c["was"]["listing never"]), (2, 2, 95.95, 1))
        text = (pathlib.Path(__file__).resolve().parents[1] / "doctrine" / "predictions.md").read_text(encoding="utf-8")
        for s in ("+95.95 h", "-53.34 h", "-11.23 h", "-95.44 h", c["method"]):
            self.assertIn(s, text)


if __name__ == "__main__":
    unittest.main()
