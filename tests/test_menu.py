"""The Live map's filter menu (site_src/menu.js): counts on every chip and select under the other choices, the chips'
show / hide / only presses, and the active choices in words, run in Node (21 Dec 2026)."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MN = (ROOT / "site_src" / "menu.js").as_uri()
LY = (ROOT / "site_src" / "layers.js").as_uri()
NODE = shutil.which("node")

SCRIPT = r"""
const M = await import(%s), L = await import(%s);
const now = "2026-12-21T12:00:00Z";
const s = (o) => ({ ...L.parse(""), ...o });
const win = (h0, h1) => [{ start: new Date(Date.parse(now) + h0 * 3600000).toISOString(), end: new Date(Date.parse(now) + h1 * 3600000).toISOString() }];
// Five closures: a NOTAM on launch u1's path (first stage), a reentry NOTAM, a navigational warning, a missile test
// area NOTAM opening in 2 days, and a missile firing NOTAM elsewhere; three scheduled launches and one combat launch
// of the past week.
const u1 = { status: "upcoming", ll2: "u1", actor: "US", site: "Vandenberg", vehicle: "Falcon 9", orbit: "LEO", kind: "Orbital",
  live: { closures: [{ i: 0, level: "time and place", role: "path", stage: { role: "first stage" } }] } };
const u2 = { status: "upcoming", ll2: "u2", actor: "CN", site: "Jiuquan", vehicle: "Kuaizhou-11", orbit: "SSO", kind: "Orbital" };
const u3 = { status: "upcoming", ll2: "u3", actor: "US", site: "Vandenberg", vehicle: "Minuteman III", orbit: "Not known", kind: "Missile test" };
const A = [
  { source: "faa-nms", id: "A1/26 KZLA", state: "US", windows: win(-1, 2) },
  { source: "faa-nms", id: "B5979/26 MMFR", state: "MX", reentry: true, windows: win(3, 5) },
  { source: "cordon-navwarn", key: "hydropac-1-26", hazard: "space debris", windows: win(-2, 1) },
  { source: "faa-nms", id: "E5903/26 RKRR", state: "KR", test_area: { id: "kr-anheung" }, windows: win(48, 50) },
  { source: "faa-nms", id: "A9151/26 LHCC", state: "HU", off_live: "missile firing", windows: win(-1, 1) },
];
const ctx = { now, records: [u1, u2, u3], matches: [], unlisted: new Set(),
  areas: A.map((a, i) => ({ a, i, launches: i === 0 ? [u1] : [] })),
  launches: [u1, u2, u3].map((r) => ({ id: r.ll2, actor: r.actor, net: "2026-12-21T20:00:00Z", precision: "Hour", rec: r })),
  recent: [{ actor: "RU", kind: "Combat launch", site: "Kapustin Yar" }] };
const lists = { iss: ["US", "MX", "nav", "KR", "HU"], fir: ["KZLA", "MMFR", "RKRR", "LHCC"], site: ["Vandenberg", "Jiuquan"],
  veh: ["Falcon 9", "Kuaizhou-11", "Minuteman III"], orb: ["LEO", "SSO", "Not known"], pad: [], launch: ["u1", "u2", "u3"] };
const pick = (n, keys) => Object.fromEntries(keys.map((k) => [k, n[k] ? [n[k].areas, n[k].launches] : null]));
const dflt = M.facets(s({}), ctx, lists), reOnly = M.facets(s({ re: "only" }), ctx, lists), nga = M.facets(s({ src: ["nga"] }), ctx, lists);
const withRecent = M.facets(s({ show: ["areas", "paths", "pads", "recent"] }), ctx, lists);
const KEYS = ["src-notam", "src-nga", "src-tfr", "kind-re", "kind-mt", "kind-mf", "kind-mc", "rel-tied", "rel-other", "cc-us", "cc-other",
  "open-", "open-now", "open-6h", "open-72h", "iss-", "iss-MX", "iss-fir:MMFR", "stage-first", "stage-none", "site-Vandenberg", "veh-Minuteman III", "launch-u1", "launch-"];
const out = {
  tally: M.tally(s({}), ctx),
  dflt: pick(dflt, KEYS), reOnly: pick(reOnly, KEYS), nga: pick(nga, ["src-notam", "src-nga", "kind-re", "open-now", "iss-nav"]),
  recent: pick(withRecent, ["kind-mc", "cc-ru"]),
  words: [{ areas: 3, launches: 1 }, { areas: 1, launches: 0 }, { areas: 0, launches: 2 }, { areas: 0, launches: 0 }, null].map(M.countWords),
  chip: [M.chipCount("src", { areas: 2, launches: 5 }), M.chipCount("kind", { areas: 2, launches: 5 }), M.chipCount("kind", undefined)],
  states: [M.chipState(s({}), "src", "nga"), M.chipState(s({ src: ["nga"] }), "src", "nga"), M.chipState(s({ src: ["nga"] }), "src", "tfr"), M.chipState(s({}), "mf", "mf")],
  presses: [
    M.press(s({}), "src", "nga", "main").src,
    M.press(s({ src: ["notam"] }), "src", "nga", "main").src,
    M.press(s({}), "src", "nga", "only").src,
    M.press(s({ src: ["nga"] }), "src", "nga", "only").src,
    M.press(s({ src: ["nga"] }), "src", "nga", "main").src,
    M.press(s({}), "re", "re", "main").re,
    M.press(s({ re: "hide" }), "re", "re", "main").re,
    M.press(s({}), "re", "re", "only").re,
    M.press(s({ re: "only" }), "re", "re", "only").re,
    M.press(s({ re: "only" }), "re", "re", "main").re,
    M.press(s({}), "mf", "mf", "main").mf,
  ],
  active: [M.active(s({})), M.active(s({ src: ["notam", "tfr"], re: "only", mf: "show", open: "now", iss: "fir:MMFR", stage: "first",
    q: "starship", site: "Vandenberg", launch: "u1", cc: ["us"], match: "place", show: ["areas", "off"] }), { iss: (v) => "FIR " + v.slice(4), launch: () => "Falcon 9 | Starlink" })],
  chips: Object.fromEntries(Object.entries(M.CHIPS).map(([k, v]) => [k, v.map((c) => c[0] + ":" + c[1])])),
};
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class MenuJsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % (json.dumps(MN), json.dumps(LY))],
                           capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_the_default_keeps_all_but_the_missile_firing(self):
        self.assertEqual(self.o["tally"], {"areas": 4, "launches": 3})

    def test_counts_under_the_default(self):
        d = self.o["dflt"]
        self.assertEqual(d["src-notam"], [3, 0])          # the missile firing is hidden at first
        self.assertEqual(d["src-nga"], [1, 0])
        self.assertEqual(d["src-tfr"], [0, 0])
        self.assertEqual(d["kind-re"], [2, 0])             # the reentry NOTAM and the space debris warning (launch-1.53)
        self.assertEqual(d["kind-mt"], [1, 1])            # the test area and the Minuteman III
        self.assertEqual(d["kind-mf"], [1, 0])            # what "only" would show, though hidden now
        self.assertEqual(d["kind-mc"], [0, 0])            # the past week's layer is off
        self.assertEqual((d["rel-tied"], d["rel-other"]), ([1, 0], [3, 0]))
        self.assertEqual((d["cc-us"], d["cc-other"]), ([1, 2], [3, 0]))   # the Chinese launch is under China
        self.assertEqual((d["open-"], d["open-now"], d["open-6h"], d["open-72h"]), ([4, 3], [2, 0], [3, 0], [4, 3]))
        self.assertEqual((d["iss-"], d["iss-MX"], d["iss-fir:MMFR"]), ([4, 3], [1, 3], [1, 3]))
        self.assertEqual((d["stage-first"], d["stage-none"]), ([1, 3], [3, 3]))
        self.assertEqual((d["site-Vandenberg"], d["veh-Minuteman III"]), ([1, 2], [0, 1]))   # a site keeps its closures too
        self.assertEqual((d["launch-u1"], d["launch-"]), ([1, 1], [4, 3]))

    def test_counts_follow_the_other_choices(self):
        r = self.o["reOnly"]
        self.assertEqual((r["src-notam"], r["src-nga"]), ([1, 0], [1, 0]))
        self.assertEqual((r["kind-re"], r["kind-mt"]), ([2, 0], [1, 1]))   # adding "only" missile tests keeps both kinds
        self.assertEqual((r["open-now"], r["iss-MX"], r["launch-"]), ([1, 0], [1, 0], [2, 0]))   # the warning is open now
        n = self.o["nga"]
        self.assertEqual((n["src-notam"], n["src-nga"]), ([3, 0], [1, 0]))  # a chip counts as if its own row were open
        self.assertEqual((n["kind-re"], n["open-now"], n["iss-nav"]), ([1, 0], [1, 0], [1, 3]))   # open now: no launch due within the hour
        self.assertEqual(self.o["recent"], {"kind-mc": [0, 1], "cc-ru": [0, 1]})

    def test_count_words(self):
        self.assertEqual(self.o["words"], ["3 closures and 1 launch", "1 closure", "2 launches", "0 closures", ""])
        self.assertEqual(self.o["chip"], [2, 7, 0])

    def test_chip_states_and_presses(self):
        self.assertEqual(self.o["states"], ["show", "only", "hide", "hide"])
        self.assertEqual(self.o["presses"], [
            ["notam", "tfr"], ["notam", "nga"], ["nga"], ["notam", "nga", "tfr"], ["notam", "nga", "tfr"],
            "hide", "show", "only", "show", "show", "show"])

    def test_active_choices_in_words(self):
        none, many = self.o["active"]
        self.assertEqual(none, [])
        self.assertEqual(many, [
            "Closures: NOTAMs, FAA TFRs", "Reentry and space debris: only these", "Missile firings, purpose not said: shown",
            "Open: open now", "Issued by: FIR MMFR", "Stage role: first stage", 'Words: "starship"', "Site: Vandenberg",
            "Launch: Falcon 9 | Starlink", "Countries: only United States", "Time-only coincidences hidden",
            "Non-launch NOTAMs shown"])

    def test_every_chip_row(self):
        self.assertEqual(self.o["chips"], {
            "src": ["src:notam", "src:nga", "src:tfr"], "kind": ["re:re", "mt:mt", "mf:mf", "mc:mc"],
            "rel": ["rel:tied", "rel:unlisted", "rel:other", "rel:flown"], "cc": ["cc:us", "cc:cn", "cc:ru", "cc:other"]})


if __name__ == "__main__":
    unittest.main()
