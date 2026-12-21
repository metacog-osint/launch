"""site_src/nextlaunch.js (the Live tab's "Next launch" card), run in Node on made-up records; and the Live tab's
order (caution, reading, map, figures, board), the History tab's 12-month default and its one set of launch-kind
controls, read from the page's files. The Node part is skipped where Node is not installed."""
import json
import pathlib
import re
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NLJS = (ROOT / "site_src" / "nextlaunch.js").as_uri()
NODE = shutil.which("node")

SCRIPT = r"""
const L = await import(%s);
const now = Date.parse("2026-12-08T22:00:00Z"), readAt = "2026-12-08T19:46:00Z", o = { now, readAt, staleH: 13 };
const up = (id, time, extra = {}) => ({ id, status: "upcoming", time, label: id, net_precision: "Minute", ll2_status: "Go", ...extra });
const path3 = { live: { closures: [
  { area: "A1/26 ZLHW", role: "path" }, { area: "A2/26 ZLHW", role: "path" }, { area: "A2/26 ZLHW", role: "coincidence" },
  { area: "P3/26 RJJJ", role: "path" }, { area: "N1", role: "pad" }, { area: "X9", role: "coincidence" }, { area: "X9", role: "coincidence" } ] } };
const pick = (recs, opts = o) => { const m = L.nextLaunch(recs, opts); return { ...m, id: m.r ? m.r.id : null, r: undefined,
  passed: m.passed.map((x) => [x.r.id, x.agoMin]) }; };
console.log(JSON.stringify({
  soonest: pick([up("later", "2026-12-10T14:01:00Z"), up("soon", "2026-12-09T23:25:00Z", { net_precision: "Hour", ...path3 }), up("flown", "2026-12-08T23:00:00Z", { ll2_status: "Launch Successful" })]),
  minute: pick([up("m", "2026-12-09T00:35:00Z")]),
  under: pick([up("m", "2026-12-08T22:00:20Z")]),
  days: pick([up("m", "2026-12-11T01:00:00Z")]),
  dayOnly: pick([up("d", "2026-12-10T00:00:00Z", { net_precision: "Day" })]),
  today: pick([up("d", "2026-12-08T00:00:00Z", { net_precision: "Day" })]),
  monthOnly: pick([up("mo", "2026-12-01T00:00:00Z", { net_precision: "Month" })]),
  monthBehind: pick([up("mo", "2026-12-01T00:00:00Z", { net_precision: "Month" }), up("fine", "2026-12-12T03:10:00Z")]),
  hold: pick([up("h", "2026-12-09T03:00:00Z", { ll2_status: "On Hold" })]),
  stale: pick([up("s", "2026-12-09T03:00:00Z")], { ...o, readAt: "2026-12-08T05:00:00Z" }),
  noRead: pick([up("s", "2026-12-09T03:00:00Z")], { ...o, readAt: null }),
  passed: pick([up("gone", "2026-12-08T21:40:00Z"), up("old", "2026-12-08T10:00:00Z"), up("next", "2026-12-09T03:00:00Z")]),
  none: pick([]),
  noTime: pick([up("x", null)]),
  words: [L.closureWords(L.closureCounts(path3)), L.closureWords(L.closureCounts({})), L.closureWords({ path: 1, pad: 0, other: 0 })],
  ago: [0, 20, 60, 125].map(L.agoWords),
}));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class NextLaunch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps(NLJS)], capture_output=True,
                             text=True, encoding="utf-8", check=True)
        cls.r = json.loads(out.stdout)

    def test_soonest_launch_not_yet_flown_with_its_closures(self):
        m = self.r["soonest"]
        self.assertEqual((m["state"], m["id"]), ("ok", "soon"))
        self.assertEqual(m["count"], "in about 25 h")   # NET to the hour: an hour count, said as "about"
        self.assertEqual(m["closures"], {"path": 3, "pad": 1, "other": 1})   # each notice once, under its best role
        self.assertFalse(m["stale"])

    def test_countdown_words_follow_the_net_precision(self):
        self.assertEqual(self.r["minute"]["count"], "in 2 h 35 min")
        self.assertEqual(self.r["under"]["count"], "in under a minute")
        self.assertEqual(self.r["days"]["count"], "in 2 days 3 h")
        self.assertEqual(self.r["dayOnly"]["count"], "in 2 days (UTC)")
        self.assertEqual(self.r["today"]["count"], "today (UTC)")   # a day-level NET holds its whole UTC day

    def test_a_net_known_only_to_the_month_has_no_countdown_and_never_goes_first(self):
        m = self.r["monthOnly"]
        self.assertEqual(m["id"], "mo")
        self.assertIsNone(m["count"])
        self.assertIn("month", m["why"])
        self.assertEqual(self.r["monthBehind"]["id"], "fine")

    def test_hold_and_stale_data_give_no_countdown(self):
        h = self.r["hold"]
        self.assertTrue(h["hold"])
        self.assertIsNone(h["count"])
        self.assertEqual(h["why"], "its status is On Hold")
        s = self.r["stale"]
        self.assertTrue(s["stale"])
        self.assertIsNone(s["count"])
        self.assertEqual(s["why"], "the schedule was read 17 h ago")
        self.assertIsNone(self.r["noRead"]["count"])
        self.assertTrue(self.r["noRead"]["stale"])

    def test_a_net_passed_during_the_visit_becomes_a_note_and_the_next_one_counts(self):
        m = self.r["passed"]
        self.assertEqual(m["id"], "next")
        self.assertEqual(m["passed"], [["gone", 20]])   # "old" is past PASSED_H hours: dropped

    def test_nothing_scheduled(self):
        self.assertEqual(self.r["none"]["state"], "none")
        self.assertEqual(self.r["noTime"]["state"], "none")

    def test_words(self):
        self.assertEqual(self.r["words"], ["3 closures on its path, 1 at its pad, 1 elsewhere",
                                           "no live closure coincides with it", "1 closure on its path"])
        self.assertEqual(self.r["ago"], ["just now", "20 min ago", "1 h ago", "2 h 5 min ago"])


class LiveLayout(unittest.TestCase):
    """Map first: the caution, the reading and "What is this?" come before the map; the figures and the board after."""
    HTML = (ROOT / "site_src" / "index.html").read_text(encoding="utf-8")

    def test_live_tab_order(self):
        live = self.HTML[self.HTML.index('id="live"'):self.HTML.index('id="history"')]
        order = ['id="reading"', 'id="about"', 'id="map-card"', 'id="next-launch"', 'id="map"', 'id="tiles"', 'id="board-card"']
        at = [live.index(k) for k in order]
        self.assertEqual(at, sorted(at), order)
        self.assertLess(self.HTML.index('id="caution"'), self.HTML.index('id="live"'))

    def test_caution_keeps_the_terms_visible_in_one_line(self):
        summary = re.search(r'<details class="notice small caution" id="caution">\s*<summary>(.*?)</summary>', self.HTML, re.S).group(1)
        self.assertIn("Not for navigation or flight planning.", summary)
        self.assertIn("not authoritative outside the US", summary)

    def test_menus_and_lists_start_folded_with_a_count(self):
        """Each list, key and menu below the map is a closed fold (folds.js) whose summary counts what it holds."""
        live = self.HTML[self.HTML.index('id="live"'):self.HTML.index('id="history"')]
        folds = re.findall(r'<details ([^>]*data-fold[^>]*)>', live)
        ids = {re.search(r'id="([^"]+)"', f).group(1): f for f in folds}
        for box, fid in (("board-table", "f-board"), ("past-table", "f-past"), ("test-table", "f-test"),
                         ("reported-table", "f-reported"), ("match-table", "f-match"), ("unlisted-table", "f-unlisted"),
                         ("route-table", "f-routes"), ("filing-table", "f-filing"), ("area-table", "f-areas")):
            self.assertIn(f'data-fold-count="#{box} tbody tr"', ids[fid])
        for fid in ("qf-more", "qf-help", "f-key", "f-how", "layers", "f-terms", "f-related"):
            self.assertIn(fid, ids)
        self.assertFalse([f for f in folds if re.search(r'\sopen(\s|$)', f)], "every fold starts closed")
        self.assertLess(self.HTML.index('src="folds.js"'), self.HTML.index('src="app.js"'))
        js = (ROOT / "site_src" / "folds.js").read_text(encoding="utf-8")
        self.assertIn('"launch.folds"', js)   # the reader's choice is kept in this browser
        self.assertIn("hashchange", js)       # a link into a fold opens it

    def test_intro_and_terms_fold_under_what_is_this(self):
        about = self.HTML[self.HTML.index('id="about"'):self.HTML.index('id="map-card"')]
        self.assertIn("What is this?", about)
        self.assertIn('class="lede"', about)
        self.assertIn("<dt>NOTAM</dt>", about)


class HistoryDefaults(unittest.TestCase):
    JS = (ROOT / "site_src" / "history.js").read_text(encoding="utf-8")

    def test_opens_on_the_last_12_months_with_any_date_next_to_it(self):
        self.assertIn('const NAMES_VIEW = ["from", "to", "sel", "cmp", "near"];', self.JS)
        self.assertIn('[s.from, s.to] = defaultDates(); return s;', self.JS)
        self.assertIn('["Last 12 months", back(365), today], ["Any date", "", ""]]', self.JS)
        self.assertIn('p.set("from", "");   // any date', self.JS)

    def test_launch_kinds_are_one_set_of_controls(self):
        self.assertIn('if (f.k === "kind") return; // launch kinds are the chips over the map', self.JS)


if __name__ == "__main__":
    unittest.main()
