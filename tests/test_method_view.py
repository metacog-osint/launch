"""site_src/method.js (the Method tab), run in Node on a small scores file. Skipped where Node is not installed."""
import json
import pathlib
import re
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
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
out.unjudged = M.scoreShort(M.scoreFor({ predictions: [{ key: "path", n: 4 }] }, "path"));
out.launches = M.cardLaunches(d.scores).map((l) => l.id);
out.rows = M.cardRows(d.scores, d.scores.launches[0], f);
out.verdicts = [{ key: "path", predicted: 1, verdict: null }, { key: "path", predicted: null, verdict: null }, { key: "path", predicted: 1, verdict: "open" }]
  .map((r) => M.cardRows(null, { rows: [r] })[0].verdict);
out.targets = ["#method?inclination", "#method", "#live?x=1", "#method?nothing", ""].map(M.target);
out.docs = ["doctrine/predictions.md#liftoff", "https://example.org/x", null].map(M.docUrl);
out.values = [[["2026-12-11T03:11:00Z", "2026-12-11T03:20:00Z"], ""], [{ lo: 97.5, hi: 98.3 }, "deg"], [null, "NM"], ["10:30", ""]]
  .map(([v, u]) => M.valueText(v, u, f));
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class MethodView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps((SRC / "method.js").as_uri())],
                           input=json.dumps({"scores": SCORES}), capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_every_prediction_has_a_whole_entry(self):
        self.assertEqual(self.o["keys"], KEYS)
        for e in self.o["entries"]:
            for k in ("title", "says", "from", "calibrated", "changed", "doc"):
                self.assertTrue(e[k], (e["key"], k))

    def test_fallback_docs_exist(self):
        for e in self.o["entries"]:
            path, _, anchor = e["doc"].partition("#")
            text = (ROOT / path).read_text(encoding="utf-8")
            if anchor:
                heads = [re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#+ (.+)$", text, re.M)]
                self.assertIn(anchor, heads)

    def test_not_scored_yet(self):
        for words, launches in self.o["empty"]:
            self.assertEqual((words, launches), ("Not scored yet.", 0))
        self.assertEqual(self.o["scored"]["stage_roles"]["state"], "none")     # no row for it in the file
        self.assertEqual(self.o["scored"]["notice_tie"]["state"], "zero")
        self.assertIn("3 waiting", self.o["words"]["notice_tie"])
        self.assertEqual(self.o["short"]["vehicle"], "not scored yet")

    def test_score_words(self):
        w = self.o["words"]
        self.assertTrue(w["liftoff"].startswith("1 of 1 hit; median error 1 min"))
        self.assertIn("<2026-12-11T03:11:00Z>", w["liftoff"])                 # the time goes through the formatter
        self.assertNotIn("%", w["liftoff"])                                  # one launch gives no percentage
        self.assertTrue(w["node_time"].startswith("0 of 1 hit; median error 10.8 min"))
        self.assertIn("9 of 12 hit (75%); median error 2.84 NM, 90% within 138.7 NM", self.o["many"])
        self.assertEqual(self.o["unjudged"], "4 recorded, none judged a hit or a miss")

    def test_changed_and_doc_come_from_the_file_when_it_has_them(self):
        s = self.o["scored"]
        self.assertEqual(s["node_time"]["changed"], "launch-1.17")
        self.assertTrue(s["liftoff"]["doc"].endswith("/doctrine/predictions.md#liftoff"))
        self.assertEqual(s["stage_roles"]["changed"], "launch-1.12")
        self.assertTrue(s["stage_roles"]["doc"].endswith("/docs/validation/inclination.md#stage-roles"))

    def test_scorecard(self):
        rows = self.o["rows"]
        self.assertEqual([r["key"] for r in rows], ["liftoff", "inclination", "node_time", "vehicle", "payload_series"])
        self.assertEqual([r["verdict"] for r in rows], ["hit", "hit", "miss", "not made", "not made"])
        self.assertEqual(rows[0]["predicted"], "<2026-12-11T03:12:00Z>")
        self.assertEqual((rows[1]["predicted"], rows[1]["actual"], rows[1]["error"]), ("97.5°", "97.49°", "+0.01°"))
        self.assertEqual(rows[2]["error"], "-10.8 min")
        self.assertEqual((rows[3]["predicted"], rows[3]["error"]), ("—", "—"))
        self.assertEqual(self.o["verdicts"], ["not scored", "not made", "waiting"])

    def test_addresses_and_values(self):
        self.assertEqual(self.o["targets"], ["inclination", None, None, None, None])
        self.assertEqual(self.o["docs"][1], "https://example.org/x")
        self.assertTrue(self.o["docs"][2].endswith("/doctrine/method.md"))
        self.assertEqual(self.o["values"], ["<2026-12-11T03:11:00Z> to <2026-12-11T03:20:00Z>", "97.5° to 98.3°", "—", "10:30"])

    def test_page_wiring(self):
        html = (SRC / "index.html").read_text(encoding="utf-8")
        app = (SRC / "app.js").read_text(encoding="utf-8")
        self.assertIn('id="tab-method"', html)
        self.assertIn('<section class="panel" id="method"', html)
        for key in re.findall(r'how: (?:[^"}]*&& )?"(\w+)"', app):
            self.assertIn(key, KEYS)


if __name__ == "__main__":
    unittest.main()
