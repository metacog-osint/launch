"""site_src/method.js (the Method tab), run in Node on a small scores file. Skipped where Node is not installed."""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import claimcall, ll2lead, methodrates, predictions  # noqa: E402

SRC = ROOT / "site_src"
NODE = shutil.which("node")
SCORES = json.loads((ROOT / "tests" / "fixtures" / "method_scores.json").read_text(encoding="utf-8"))
KEYS = ["liftoff", "notice_tie", "inclination", "node_time", "path", "vehicle", "payload_series", "stage_roles"]

SCRIPT = """
import * as M from %s;
import { readFileSync } from "node:fs";
const d = JSON.parse(readFileSync(0, "utf8")), f = (t) => "<" + t + ">", out = {};
const all = (s) => Object.fromEntries(M.KEYS.map((k) => [k, M.scoreFor(s, k)]));
out.keys = M.KEYS; out.entries = M.ENTRIES;
out.scored = all(d.scores);
out.words = Object.fromEntries(M.KEYS.map((k) => [k, M.scoreWords(M.scoreFor(d.scores, k), f)]));
out.short = Object.fromEntries(M.KEYS.map((k) => [k, M.scoreShort(M.scoreFor(d.scores, k))]));
out.empty = [null, {}, { predictions: null, launches: null }, { predictions: [null, { key: "liftoff" }] }]
  .map((s) => [M.scoreWords(M.scoreFor(s, "liftoff"), f), M.cardLaunches(s).length]);
out.many = M.scoreWords(M.scoreFor({ predictions: [{ key: "path", unit: "NM", n: 12, hits: 9, misses: 3, open: 0, median_abs_err: 2.84, p90_abs_err: 138.66 }] }, "path"), f);
const call = { predictions: [{ key: "payload_series", n: 1, hits: 1, misses: 0, open: 0, not_made: 3, states: { "not yet": 2, unknown: 1 }, expected_rate: 0.87, brier: 0.017, last_changed: "launch-1.18" }] };
out.call = M.scoreWords(M.scoreFor(call, "payload_series"), f);
out.callRows = [{ key: "payload_series", predicted: "Yaogan", p: 0.87, actual: "Yaogan", brier: 0.017, verdict: "hit" },
  { key: "payload_series", predicted: null, state: "unknown", why: "no earlier launch used this area", listed: "Starlink", verdict: "not made" },
  { key: "vehicle", predicted: null, state: "schedule", why: "the schedule names the vehicle", listed: "LM-4B", verdict: "not made" },
  { key: "inclination", predicted: null, state: "does not apply", why: "a suborbital flight has no orbit to read", verdict: "not made" },
  { key: "node_time", predicted: null, state: "unknown", verdict: "not made" }]
  .map((r) => M.cardRows(null, { rows: [r] })[0]);
const idle = (n, hits, k) => ({ predictions: [{ key: "vehicle", n, hits, misses: 0, open: 0, not_made: 2, no_launch: k }] });
out.idle = [idle(0, 0, 1), idle(1, 1, 3)].map((s) => M.scoreWords(M.scoreFor(s, "vehicle"), f));
out.unjudged = M.scoreShort(M.scoreFor({ predictions: [{ key: "path", n: 4 }] }, "path"));
const ls = M.cardLaunches(d.scores);
out.launches = ls.map((l) => l.record); out.first = M.firstLaunch(ls).record;
out.rows = M.cardRows(d.scores, M.firstLaunch(ls), f);
out.verdicts = [{ key: "path", predicted: 1, verdict: null }, { key: "path", predicted: null, verdict: null }, { key: "path", predicted: 1, verdict: "odd" }]
  .map((r) => M.cardRows(null, { rows: [r] })[0].verdict);
out.targets = ["#method?inclination", "#method", "#live?x=1", "#method?nothing", ""].map(M.target);
out.docs = ["doctrine/predictions.md#liftoff", "https://example.org/x", null].map(M.docUrl);
out.values = [[["2026-12-11T03:11:00Z", "2026-12-11T03:20:00Z"], ""], [{ lo: 97.5, hi: 98.3 }, "deg"], [null, "NM"], ["10:30", ""]]
  .map(([v, u]) => M.valueText(v, u, f));
const cs = { causes: [{ id: "spread", label: "Outside the band, within its spread" }],
  predictions: [{ key: "liftoff", n: 2, hits: 0, misses: 2, causes: { spread: 1, "listed-time": 1 } }] };
out.causeRows = M.cardRows(cs, { rows: [{ key: "liftoff", predicted: "x", verdict: "miss", cause: { id: "spread" } },
  { key: "path", predicted: 1, verdict: "hit", cause: { id: "spread" } }, { key: "node_time", predicted: 1, verdict: "miss" }] })
  .map((r) => r.cause);
out.causeWords = [M.causeWords(cs, M.scoreFor(cs, "liftoff")), M.causeWords(null, M.scoreFor(null, "liftoff"))];
const ll2 = { facts: { vehicle: { n: 0 }, payload_series: { n: 1, agree: 0, differ: 1, "Launch right": 1, "listing right": 0, neither: 0,
  open: 0, ahead: 1, behind: 0, measured: 1, median_h: 95.95 } } };
out.ll2 = [M.ll2Line(ll2), M.ll2Line(null)];
const noted = { facts: { vehicle: { n: 0 }, payload_series: { n: 2, agree: 0, "same as a note": 2, differ: 0, measured: 2, median_h: -53.34, leads_by: { "hedged note": 2 } } } };
out.noted = M.ll2Line(noted); out.correction = M.correctionText(d.correction);
const filled = (r) => M.ENTRIES.map((e) => M.fill(e.calibrated + " " + (e.reading || ""), r, f)).join(" ");
out.filled = filled(d.rates); out.unread = [null, {}].map(filled);
out.est = [{ label: "Inclination", unit: "deg", n: 0, hits: 0, misses: 0, open: 0, no_launch: 1 },
  { label: "Azimuth from the pad", unit: "deg", n: 3, hits: 1, misses: 1, open: 1, median_abs_err: 4.5, no_orbit: 1 }].map(M.estimateLine);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class MethodView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps((SRC / "method.js").as_uri())],
                           input=json.dumps({"scores": SCORES, "rates": methodrates.build(ROOT), "correction": ll2lead.CORRECTIONS[0]}), capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_every_prediction_has_a_whole_entry(self):
        self.assertEqual(self.o["keys"], KEYS)
        for e in self.o["entries"]:
            for k in ("title", "says", "from", "calibrated", "doc"):
                self.assertTrue(e[k], (e["key"], k))

    def test_fallback_docs_exist(self):
        for e in self.o["entries"]:
            path, _, anchor = e["doc"].partition("#")
            text = (ROOT / path).read_text(encoding="utf-8")
            self.assertIn(f'<a id="{anchor}"></a>', text)

    def test_not_scored_yet(self):
        for words, launches in self.o["empty"]:
            self.assertEqual((words, launches), ("Not scored yet.", 0))
        self.assertEqual(self.o["scored"]["vehicle"]["state"], "zero")
        self.assertEqual(self.o["short"]["vehicle"], "not scored yet")
        self.assertIn("(16 launches)", self.o["words"]["vehicle"])         # a file with no words to count

    def test_score_words(self):
        w, short = self.o["words"], self.o["short"]
        self.assertTrue(w["liftoff"].startswith("4 of 6 hit (67%; about 50% should); median error 1.4 min, 90% within 31.6 min"))
        self.assertIn("<2026-12-11T03:11:00Z>", w["liftoff"])            # the time goes through the formatter
        self.assertIn("no figure for 10 other launches", w["liftoff"])
        self.assertTrue(w["node_time"].startswith("0 of 1 hit; median error 12.5 min;"))  # one launch gives no percentage
        self.assertTrue(w["inclination"].startswith("2 of 2 hit (about 85% should); median error 0.53°; "
                                                    "2 more where what flew is not known yet"))
        self.assertEqual(short["stage_roles"], "2 recorded, none scored")
        self.assertIn("9 of 12 hit (75%); median error 2.84 NM, 90% within 138.7 NM", self.o["many"])
        self.assertEqual(self.o["unjudged"], "4 recorded, none scored")

    def test_a_call_with_a_probability(self):
        self.assertEqual(self.o["call"], "1 of 1 hit (about 87% should); Brier score 0.017 (0 is perfect, 1 the worst); "
                                         "no figure for 3 other launches: 1 unknown, 2 not predicted yet.")
        made, none, listed, no_use, bare = self.o["callRows"]
        self.assertEqual((made["predicted"], made["chance"], made["verdict"]), ("Yaogan", "87%", "hit"))
        self.assertEqual((none["predicted"], none["chance"], none["listed"], none["verdict"]),
                         ("Unknown: no earlier launch used this area", "", "Starlink", "not scored"))
        self.assertEqual((listed["predicted"], listed["listed"]), ("From the schedule: LM-4B", ""))
        self.assertEqual(no_use["predicted"], "Doesn't apply: a suborbital flight has no orbit to read")
        self.assertEqual(bare["predicted"], "Unknown")

    def test_closures_where_nothing_flew_are_counted_apart(self):
        self.assertEqual(self.o["idle"], [
            "Not scored yet: Launch gave no figure of its own for a launch that has flown (2 launches); nothing flew in the "
            "windows of 1 closure, counted apart.",
            "1 of 1 hit; no figure for 2 other launches; nothing flew in the windows of 3 closures, counted apart."])

    def test_no_rate_from_the_private_ledger(self):
        e = {x["key"]: x for x in self.o["entries"]}["vehicle"]
        self.assertIn("{vehicle 2+}", e["calibrated"])
        self.assertNotIn("853", json.dumps(e))

    def test_the_rates_are_the_calibration_files(self):
        """Every rate a call carries is read from the file that holds it, and the page's own source has none of them."""
        cal = json.loads((ROOT / "history" / "repeat_cal.json").read_text(encoding="utf-8"))
        want = [cal[k]["groups"][g] for k in ("vehicle", "payload_series") for g in ("1", "2+")]
        want += [cal["near_series"]["all"], *claimcall.RATES.values()]
        src = (SRC / "method.js").read_text(encoding="utf-8")
        for r in want:
            self.assertIn(f"{round(r['rate'] * 100)}% ({r['k']} of {r['n']})", self.o["filled"])
            self.assertNotRegex(src, rf"\b{r['k']}\s+(\" \+\s+\")?of\s+(\" \+\s+\")?{r['n']}\b")
        a1 = json.loads((ROOT / "docs" / "validation" / "backtest.json").read_text(encoding="utf-8"))["summary"]["a1"]
        o = a1["outcomes"]
        self.assertIn(f"of {a1['n']} closures read on <2026-12-23T23:46:24Z>, {o['flew in window']} flew inside their window, "
                      f"{o['flew outside window']} flew outside it, {o['window passed, not flown']} passed with no flight and "
                      f"{o['pending']} were pending", self.o["filled"])
        self.assertNotIn("{", self.o["filled"])
        for old in ("57 flew", "45 of", "18 of 25", "100 of 116"):
            self.assertNotIn(old, src)

    def test_the_back_test_note_and_its_file_agree(self):
        md = (ROOT / "docs" / "validation" / "backtest.md").read_text(encoding="utf-8")
        t = methodrates.build(ROOT)["ties"]
        for k, words in methodrates.OUTCOMES.items():
            self.assertIn(f"| {words} | {t[k]} |", md)
        self.assertEqual(t["n"], sum(t[k] for k in methodrates.OUTCOMES))
        no = (ROOT / "docs" / "validation" / "long-windows.md").read_text(encoding="utf-8")
        for k, n, _ in predictions.NO_LAUNCH_RATES.values():
            self.assertIn(f"{k} of {n} (", no)

    def test_rates_that_cannot_be_read_give_no_figure(self):
        for t in self.o["unread"]:
            self.assertIn("a share that could not be read", t)
            self.assertIn("the counts could not be read", t)
            self.assertNotIn("{", t)
            self.assertNotIn("undefined", t)

    def test_a_call_a_note_had_made_first(self):
        self.assertIn("2 calls, 0 agreed with the listing, 2 said what an update note had already said, 0 differed; Launch's call "
                      "came a median 53.3 h after Launch Library 2 carried what flew (n = 2, 2 counted from a hedged note)", self.o["noted"])
        self.assertIn("a median lead of +96.0 h (n = 1)", self.o["correction"])
        self.assertIn("Until 30 Dec 2026", self.o["correction"])

    def test_changed_comes_from_the_file_when_it_has_the_row(self):
        s = self.o["scored"]
        self.assertEqual(s["liftoff"]["changed"], "launch-1.5")
        self.assertIsNone(s["vehicle"]["changed"])                        # Launch makes no call of its own
        self.assertTrue(s["liftoff"]["doc"].endswith("/doctrine/predictions.md#liftoff"))

    def test_scorecard(self):
        """The Taiyuan launch of 11 Dec 2026: hits, a miss and calls not made, each with its range and error."""
        self.assertEqual(self.o["launches"], ["gcat:2026-282", "gcat:2026-280", "gcat:2026-275", "gcat:2026-260"])
        self.assertEqual(self.o["first"], "gcat:2026-280")                # the newest has nothing scored
        rows = {r["key"]: r for r in self.o["rows"]}
        self.assertEqual(list(rows), KEYS)
        self.assertEqual([r["verdict"] for r in rows.values()],
                         ["hit", "hit", "hit", "miss", "hit", "not scored", "not scored", "not known yet"])
        lift, inc, node = rows["liftoff"], rows["inclination"], rows["node_time"]
        self.assertEqual((lift["predicted"], lift["range"], lift["error"]), ("<2026-12-11T03:12:00Z>",
                         "<2026-12-11T03:11:00Z> to <2026-12-11T03:12:00Z>", "-1 min"))
        self.assertEqual((inc["predicted"], inc["range"], inc["actual"], inc["error"]), ("98.1°", "97.3° to 99°", "97.49°", "-0.61°"))
        self.assertEqual((node["predicted"], node["range"], node["actual"], node["error"]), ("LTDN 10:16-10:19", "", "LTDN 10:30", "+12.5 min"))
        self.assertEqual((rows["path"]["predicted"], rows["path"]["error"]), ("heading 192°", "-0.7°"))
        self.assertEqual((rows["vehicle"]["predicted"], rows["vehicle"]["listed"], rows["vehicle"]["error"]), ("Unknown", "LM-4B", "—"))   # this file has no `state`
        self.assertEqual(self.o["verdicts"], ["not known yet", "not scored", "odd"])

    def test_the_estimate_of_a_closure_has_its_n(self):
        self.assertEqual(self.o["est"], [
            "Inclination: n = 0, no launch to score it yet; nothing flew in 1 closure, counted apart",
            "Azimuth from the pad: 1 of 2 hit, median error 4.5°, 1 open; 1 flew suborbital, no orbit to compare"])

    def test_causes(self):
        """A miss shows its cause by name from the file's list (its id where the list lacks it); a hit shows none."""
        self.assertEqual(self.o["causeRows"], ["Outside the band, within its spread", "", ""])
        self.assertEqual(self.o["causeWords"], ["Outside the band, within its spread 1; listed-time 1", ""])

    def test_addresses_and_values(self):
        self.assertEqual(self.o["targets"], ["inclination", None, None, None, None])
        self.assertEqual(self.o["docs"][1], "https://example.org/x")
        self.assertTrue(self.o["docs"][2].endswith("/doctrine/method.md"))
        self.assertEqual(self.o["values"], ["<2026-12-11T03:11:00Z> to <2026-12-11T03:20:00Z>", "97.5° to 98.3°", "—", "10:30"])

    def test_calls_against_the_listing(self):
        line, none = self.o["ll2"]
        self.assertIn("Vehicle: n = 0, no call made yet", line)
        self.assertIn("Payload series: 1 call, 0 agreed with the listing, 1 differed (Launch right 1", line)
        self.assertIn("a median 96.0 h before Launch Library 2 carried what flew (n = 1)", line)
        self.assertEqual(none, "No calls are compared with Launch Library 2 yet.")

    def test_page_wiring(self):
        html = (SRC / "index.html").read_text(encoding="utf-8")
        app = (SRC / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="tab-method"', html)
        self.assertIn('<section class="panel" id="method"', html)
        for key in re.findall(r'how: (?:[^"}]*&& )?"(\w+)"', app):
            self.assertIn(key, KEYS)


if __name__ == "__main__":
    unittest.main()
