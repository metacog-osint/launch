"""Launch's calls on a closure with no listed launch as a reader sees them (launch/closurecalls.py, launch-1.89): the Live
card's words, the feed's forecast items against the contract, and the Method tab's lines."""
import json
import pathlib
import shutil
import subprocess
import unittest

from launch import closurecalls as cc
from launch import feed, predictions as pr
from tests.test_closure_calls import N1, SITES, snap, flew
from tic_doctrine import contract, registers

ROOT = pathlib.Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
AT = "2026-12-18T00:11:00Z"
RING = [[100, 38], [101, 38], [101, 39], [100, 39], [100, 38]]


def shown(at=AT, **kw):
    s = snap(at, **kw)
    s["areas"][0].update(ring=RING, source="faa-nms", key=N1)
    s["schedule"] = {"records": []}
    doc = pr.update([None], [], {}, at, pr.capture_closures(s, SITES))
    return s, doc


def calls(s, doc):
    return {f["properties"]["id"]: f["properties"] for f in feed.build_feed(s, [], doc)["features"]
            if f["properties"]["kind"] == "forecast"}


class Words(unittest.TestCase):
    def test_the_live_card(self):
        s, doc = shown()
        cc.attach(s, doc)
        self.assertEqual(s["unlisted"][0]["launch_call"],
                         "Launch's call: no launch is likely from this closure (73% chance). The 73% is how often closure notices "
                         "like this one held no launch: 135 of 185 notices near launch sites since 19 Oct 2026. Confidence is low, "
                         "because the rate says nothing of this closure's own areas. If a launch flies, its vehicle is almost "
                         "certainly Lijian-1 (97% chance). Each call is scored when the windows pass.")

    def test_a_long_window_says_what_it_counts(self):
        s, doc = shown(long="fits in place", expect=None)
        cc.attach(s, doc)
        self.assertIn("13 of 16 notices near launch sites with windows over 6 hours", s["unlisted"][0]["launch_call"])

    def test_no_site_no_call(self):
        s, doc = shown(site=None, expect=None)
        cc.attach(s, doc)
        self.assertIn("makes no call", s["unlisted"][0]["launch_call"])
        self.assertEqual([k for k in calls(s, doc) if "no-launch" in k], [])

    def test_nothing_recorded_nothing_shown(self):
        s, doc = shown()
        cc.attach(s, None)
        self.assertNotIn("launch_call", s["unlisted"][0])
        s["unlisted"][0]["flown"] = {"id": "x"}
        self.assertEqual(calls(s, doc), {})


class Feed(unittest.TestCase):
    def test_each_call_is_a_forecast_that_passes_the_contract(self):
        s, doc = shown()
        regs = registers.ids(ROOT / "doctrine")
        feats = feed.build_feed(s, [], doc)["features"]
        self.assertEqual([e for f in feats for e in contract.check(f, regs) if e[1] == "error"], [])
        got = calls(s, doc)
        self.assertEqual(sorted(got), ["launch:call:no-launch:A6508/26-ZLHW", "launch:call:vehicle:A6508/26-ZLHW"])
        n, v = got["launch:call:no-launch:A6508/26-ZLHW"], got["launch:call:vehicle:A6508/26-ZLHW"]
        self.assertEqual((n["tier"], n["probability"], n["likelihood_term"], n["confidence"]), ("routine", 0.73, "likely", "low"))
        self.assertEqual((v["tier"], v["probability"], v["likelihood_term"], v["confidence"]),
                         ("routine", 0.97, "almost_certain", "moderate"))
        self.assertEqual(n["resolution"]["resolve_by"], "2026-12-25T04:38:00Z")
        self.assertEqual((n["change_from_prior"], n["last_change"]), ("new", "new"))

    def test_the_frozen_reading_stands_while_a_window_is_open(self):
        s, doc = shown()
        later, _ = shown("2026-12-18T03:00:00Z")
        later["unlisted"][0]["call"]["vehicle"] = {**later["unlisted"][0]["call"]["vehicle"], "value": "Kuaizhou-11"}
        doc = pr.update([doc], [], {}, later["generated_at"], pr.capture_closures(later, SITES))
        v = calls(later, doc)["launch:call:vehicle:A6508/26-ZLHW"]
        self.assertEqual((v["measures"]["call"], v["measures"]["fixed"]), ("Lijian-1", True))
        self.assertEqual(calls({**later, "generated_at": "2026-12-18T05:00:00Z"}, doc), {})


@unittest.skipUnless(NODE, "Node is not installed")
class Page(unittest.TestCase):
    def test_card_and_method_lines(self):
        s, doc = shown()
        cc.attach(s, doc)
        recs = [flew()]
        doc = pr.update([doc], [], pr.flown_times(recs), "2026-12-18T12:00:00Z", [])
        sc = pr.score(doc, recs, [], {}, "m", "2026-12-18T12:00:00Z")
        src = (f"import * as M from {json.dumps((ROOT / 'site_src/method.js').as_uri())};"
               f"import * as L from {json.dumps((ROOT / 'site_src/livecard.js').as_uri())};"
               "import { readFileSync } from 'node:fs'; const d = JSON.parse(readFileSync(0, 'utf8'));"
               "console.log(JSON.stringify({ card: L.launchCall(d.row), none: L.launchCall({}), t: M.target('#method?closure_calls'),"
               " lines: d.sc.closure_calls.map(M.callLine), empty: M.callLine({ label: 'No launch', n: 0 }), rows: M.callRows(d.sc) }))")
        r = subprocess.run([NODE, "--input-type=module", "-e", src], input=json.dumps({"row": s["unlisted"][0], "sc": sc}),
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        o = json.loads(r.stdout)
        self.assertTrue(o["card"].startswith("No launch is likely from this closure (73% chance)."))
        self.assertEqual((o["none"], o["t"]), ("", "closure_calls"))
        self.assertEqual(o["empty"], "No launch: n = 0, no closure to score it yet")
        self.assertIn("0 of 1 hit", o["lines"][1])
        self.assertIn("Brier score 0.533", o["lines"][1])
        self.assertEqual(o["rows"], [["2026-12-18T02:20:00Z", "Jiuquan", N1, "No launch, 73%", "Lijian-1 test", "miss"]])


if __name__ == "__main__":
    unittest.main()
