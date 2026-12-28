"""The Live tab's layers and filters (site_src/layers.js) and its upcoming-launch board (site_src/board.js), run
in Node (25 Nov 2026)."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
LY = (ROOT / "site_src" / "layers.js").as_uri()
BD = (ROOT / "site_src" / "board.js").as_uri()
NODE = shutil.which("node")

SCRIPT = r"""
const L = await import(%s), B = await import(%s);
const now = "2026-11-25T12:00:00Z";
const D = L.parse("");
const s = (o) => ({ ...L.parse(""), ...o });
const area = (o) => ({ source: "faa-nms", windows: [{ start: "2026-11-25T00:00:00Z", end: "2026-11-25T18:00:00Z" }], ...o });
const later = area({ windows: [{ start: "2026-11-30T00:00:00Z", end: "2026-11-30T02:00:00Z" }] });
const out = {
  dflt: D, dq: L.query(D),
  parsed: L.parse("show=recent,paths,bogus&src=tfr&cc=cn,ru&within=3"),
  q: L.query(L.parse("show=recent,paths,bogus&src=tfr&cc=cn,ru&within=3")),
  none: L.parse("show=none"), noneQ: L.query(s({ show: [] })), junk: L.parse("show=x&cc=&within=5&open=5h&re=bogus&stage=x"), w14: L.parse("within=14").open, w0q: L.query(s({ open: "14d" })),
  // The older address: days ahead and the "tests" layer, which a missile-test kind choice replaced.
  legacy: [L.parse("within=1").open, L.parse("within=7").open, L.parse("show=areas,tests,paths").show],
  kindQ: [L.query(s({ re: "only", mf: "show", mt: "hide" })), L.parse("re=only&mf=show&mt=hide&mc=only"), L.parse("iss=fir:ZLHW&stage=upper")],
  kinds: [{ source: "faa-tfr" }, { source: "faa-nms" }, { source: "cordon-navwarn" }, {}].map(L.srcKind),
  groups: [L.areaGroup({ state: "CN" }, [{ actor: "US" }]), L.areaGroup({ source: "faa-tfr" }, []), L.areaGroup({ state: "RU" }, []), L.areaGroup({ state: "JP" }), L.areaGroup({})],
  shown: [
    L.areaShown(area({}), [], D, now),
    L.areaShown(area({ off_live: "airdrop" }), [], D, now),
    L.areaShown(area({ off_live: "airdrop" }), [], s({ show: ["areas", "off"] }), now),
    L.areaShown(area({}), [], s({ show: ["paths"] }), now),
    L.areaShown(area({}), [], s({ src: ["tfr", "nga"] }), now),
    L.areaShown(area({ state: "CN" }), [], s({ cc: ["us"] }), now),
    L.areaShown(area({ state: "CN" }), [{ actor: "US" }], s({ cc: ["us"] }), now),
    L.areaShown(later, [], D, now),
    L.areaShown(later, [], s({ open: "72h" }), now),
    L.areaShown(area({ windows: [{ start: "2026-11-20T00:00:00Z", end: "2026-11-21T00:00:00Z" }] }), [], D, now),
    L.areaShown(area({ windows: [] }), [], s({ open: "24h" }), now),
    L.areaShown(area({ windows: [{ start: "2027-01-10T00:00:00Z", end: "2027-01-11T00:00:00Z" }] }), [], D, now),   // any time
    L.areaShown(later, [], s({ open: "14d" }), now),
  ],
  // Open now: a window holding this moment; 6 h: one opening by 18:00.
  openNow: [area({}), later, area({ windows: [{ start: "2026-11-25T17:00:00Z", end: "2026-11-25T19:00:00Z" }] })]
    .map((a) => [L.openBy(a, "now", now), L.openBy(a, "6h", now)]),
  launches: [
    L.launchShown("US", "2026-11-26T00:00:00Z", s({ open: "24h" }), now),
    L.launchShown("US", "2026-11-27T00:00:00Z", s({ open: "24h" }), now),
    L.launchShown("US", "2026-11-24T00:00:00Z", s({ open: "24h" }), now),
    L.launchShown("JP", "2026-11-26T00:00:00Z", s({ cc: ["us", "cn", "ru"] }), now),
    L.launchShown(null, null, D, now),
    L.launchShown("US", "2026-12-30T00:00:00Z", D, now),
  ],
  recent: [L.recentShown({ actor: "CN" }, D), L.recentShown({ actor: "CN" }, s({ show: ["recent"] })), L.recentShown({ actor: "CN" }, s({ show: ["recent"], cc: ["us"] }))],
  sum: [L.summary(1, 1, 1, 1), L.summary(12, 65, 4, 10)],
};
const recs = [
  { id: "ll2:b", ll2: "b", status: "upcoming", time: "2026-11-27T00:00:00Z", actor: "US", site: "Vandenberg", ll2_status: "Go",
    live: { closures: [{ role: "path" }, { role: "path" }, { role: "pad" }, { role: "none", why: "x" }] } },
  { id: "ll2:a", ll2: "a", status: "upcoming", time: "2026-11-26T00:00:00Z", actor: "CN", pad_name: "LC-3", ll2_status: "TBC" },
  { id: "ll2:c", ll2: "c", status: "upcoming", time: null, actor: "RU" },
  { id: "ll2:old", ll2: "old", status: "launched", time: "2026-11-20T00:00:00Z" },
];
const sched = [
  { refs: { ll2: "b" }, net_changes: 4, net_moves: [{ at: "2026-11-24T00:00:00Z", from: "2026-11-26T00:00:00Z", to: "2026-11-27T02:00:00Z" }] },
  { refs: { ll2: "a" }, net_changes: 0, net_moves: [] },
];
const rows = B.boardRows(recs, sched);
out.board = rows.map((r) => [r.id, r.site, r.status, r.moves, r.path, r.pad, r.other, B.moveText(r), B.closureText(r)]);
out.bare = B.boardRows(recs, null).map((r) => [r.id, r.moves, B.moveText(r)]);
out.moves = [
  { moves: 1, lastMove: { from: "2026-11-26T00:00:00Z", to: "2026-11-26T00:40:00Z" } },
  { moves: 2, lastMove: { from: "2026-11-26T05:00:00Z", to: "2026-11-26T02:00:00Z" } },
  { moves: 3, lastMove: { from: "2026-11-26T00:00:00Z", to: "2026-11-28T00:00:00Z" } },
  { moves: 2, lastMove: { from: "bad", to: "2026-11-28T00:00:00Z" } },
].map(B.moveText);
// A schedule record with no LL2 id (a closure with no listing) joins no board row, even one without an id.
out.noid = B.boardRows([{ id: "x", status: "upcoming", time: "2026-11-26T00:00:00Z" }],
  [{ refs: {}, net_changes: 9, net_moves: [{ at: "a", from: "b", to: "c" }] }]).map((r) => r.moves);
const f = (iso) => "T(" + iso + ")";
const N = "2026-11-30T00:00:00Z";
out.net = ["Minute", "Hour", "Day", "Month", "Week", "Quarter (Q1)", null, "closure window"].map((p) => B.netWords(N, p, f));
out.netBad = B.netWords("", "Hour", f);
out.seen = [{ at: "a", from: "b", to: "c", source: "ll2" }, { at: "a", from: "b", to: "c", source: "rll" }, null].map((m) => B.seenText(m, f));
out.coarse = [
  L.launchShown("US", "2026-11-26T00:00:00Z", s({ open: "72h" }), now, "Month"),
  L.launchShown("US", "2026-11-26T00:00:00Z", D, now, "Month"),
  L.launchShown("US", "2026-11-26T00:00:00Z", s({ open: "72h" }), now, "Hour"),
  L.launchShown("US", "2026-11-26T00:00:00Z", s({ open: "72h" }), now, "Day"),
];
// Kinds: reentry (the snapshot's flag, else the label), missile test areas, missile firings elsewhere, combat launches.
const re = area({ reentry: true }), reLabel = area({ label: "DANGEROUS AREA FOR RE-ENTRY OF ROCKET" }), plain = area({});
const test = area({ test_area: { id: "kr-anheung" } }), testFire = area({ test_area: { id: "x" }, off_live: "missile firing" });
const fire = area({ off_live: "missile firing" }), drill = area({ off_live: "military exercise" }), listed = area({ test_area: { id: "y", listed: "ll2:z" } });
out.areaKinds = [re, reLabel, plain, test, testFire, fire, drill, listed].map(L.areaKinds);
out.launchKinds = [{ kind: "Missile test" }, { kind: "Lofted missile test" }, { kind: "Combat launch" }, { kind: "Orbital" }, null].map(L.launchKinds);
const K = (o) => [re, plain, test, fire, drill].map((a) => L.areaShown(a, [], s(o), now));
out.kindShown = [K({}), K({ re: "only" }), K({ re: "hide" }), K({ mf: "show" }), K({ mf: "only", mt: "only" }), K({ mt: "hide" }), K({ show: ["areas", "off"] })];
out.kindLaunch = [L.launchShown("KP", null, s({ mt: "only" }), now, null, ["mt"]), L.launchShown("US", null, s({ mt: "only" }), now, null, []),
  L.launchShown("US", null, s({ mc: "hide" }), now, null, ["mc"]), L.recentShown({ actor: "RU", kind: "Combat launch" }, s({ show: ["recent"], mc: "hide" }))];
// Stage roles from the launches a closure lies on; FIR from a NOTAM's id.
const staged = [{ live: { closures: [{ i: 3, stage: { role: "first stage" } }, { i: 4, stage: { role: "upper stage" } }, { i: 3 }] } }];
out.stages = [L.stagesOf(3, staged), L.stagesOf(4, staged), L.stagesOf(5, staged), L.stagesOf(3, [])];
out.stageKept = ["first", "upper", "none"].map((st) => L.areaKept(plain, staged, s({ stage: st }), now, null, 3));
const nms = area({ id: "A6576/26 ZLHW area 2", state: "CN" });
out.fir = [L.firOf(nms), L.firOf({ source: "faa-tfr", id: "FDC 6/7131" }), L.issuedBy(nms, "fir:ZLHW"), L.issuedBy(nms, "fir:ZBPE"), L.issuedBy(nms, "CN"), L.issuedBy(nms, "")];
out.narrowedKinds = [L.closuresNarrowed(D), L.closuresNarrowed(s({ mf: "show" })), L.closuresNarrowed(s({ stage: "none" }))];
out.stacks = L.stacks([{ k: 1, at: [-120.61, 34.63] }, { k: 2, at: [100, 40] }, { k: 3, at: [-120.61, 34.632] }, { k: 4, at: [-120.5, 34.63] }], 5)
  .map((g) => g.map((m) => m.k));
const fr = [
  { status: "upcoming", ll2: "a", site: "Taiyuan", live: { closures: [{ i: 0, level: "time and place" }, { i: 1, level: "time" }] } },
  { status: "upcoming", ll2: "b", site: "Vandenberg", live: { closures: [{ i: 2, level: "time" }] } },
  { status: "upcoming", ll2: "c", site: "Taiyuan" },
  { status: "launched", ll2: "d", site: "Taiyuan", live: { closures: [{ i: 9, level: "time" }] } },
];
const fm = [{ launch: "a", area_i: 3, level: "time" }, { launch: "c", area_i: 4, level: "grouped" }, { launch: "b", area_i: 5, level: "time and place" }];
const fa = [{}, {}, {}, {}, {}, {}, { expect: { site: "Taiyuan" } }, { expect: { site: "Xichang" } }];
const F = (o) => { const x = L.focus(s(o), fr, fm, fa); return x && [[...x.launches].sort(), [...x.areas].sort((m, n) => m - n)]; };
out.focus = [F({}), F({ match: "place" }), F({ site: "Taiyuan" }), F({ site: "Taiyuan", match: "place" }), F({ launch: "a" }), F({ launch: "b", match: "place" })];
const q = "site=Hainan+commercial+%%28Wenchang%%29&match=place";
out.siteQ = [L.parse(q).site, L.parse(q).match, L.query(L.parse(q)), L.parse("match=bogus").match];
out.settle = [L.settle(s({ site: "Nowhere", launch: "z" }), ["Taiyuan"], ["a"]), L.settle(s({ site: "Taiyuan", launch: "a" }), ["Taiyuan"], ["a"])]
  .map((x) => [x.site, x.launch]);
out.matchShown = ["time", "time and place", "grouped"].map((level) => [L.matchShown({ level }, D), L.matchShown({ level }, s({ match: "place" }))]);
out.matchNamed = L.matchShown({ level: "time", named: "ARIANE6" }, s({ match: "place" }));
const rv = { actor: "CN", site: "Taiyuan" }, rs = (o) => L.recentShown(rv, s({ show: ["recent"], ...o }));
out.recentFocus = [rs({ site: "Taiyuan" }), rs({ site: "Xichang" }), rs({ launch: "a" })];
const pc = { site: "Vandenberg", pad_code: "SLC4E", pad_name: "Space Launch Complex 4E" }, pn = { site: "Mahia", pad_name: "Pad B" };
out.padOf = [L.padOf(pc), L.padOf(pn), L.padOf({}), L.launchPicked(pc, s({ pad: "Vandenberg · SLC4E" })), L.launchPicked(pc, s({ pad: "Space Launch Complex 4E" })), L.launchPicked(pn, s({ pad: "Mahia · Pad B" }))].map((x) => (typeof x === "string" ? x.replace("·", "(dot)") : x));
// The time slider: one hour, UTC, within the next 14 days.
out.atParse = ["2026-11-26T15:00Z", "2026-11-26T15:42:10Z", "2026-11-26T15:00:00.000Z", "2026-13-01T00:00Z", "2026-02-30T00:00Z", "bogus", "", null].map(L.atParse);
out.atOffset = ["2026-11-25T12:00Z", "2026-11-26T15:00Z", "2026-11-25T11:00Z", "2026-12-09T12:00Z", "2026-12-09T13:00Z", ""].map((a) => L.atOffset(a, now))
  .concat([L.atOffset("2026-11-25T13:00Z", "2026-11-25T12:30:00Z")]);
out.atAt = [L.atAt(27, now), L.atAt(999, now), L.atAt(-5, "2026-11-25T12:30:00Z")];
out.atSettle = [L.atSettle("2026-11-26T15:00Z", now), L.atSettle("2026-11-24T15:00Z", now), L.atSettle("x", now)];
out.openAt = ["2026-11-25T17:00Z", "2026-11-25T18:00Z", "2026-11-25T00:00Z", "2026-11-24T23:00Z", ""].map((at) => L.openAt(area({}), at))
  .concat([L.openAt(later, "2026-11-30T01:00Z"), L.openAt(area({ windows: [] }), "2026-11-30T01:00Z"),
    L.openAt(area({ windows: [{ start: "2026-11-26T00:00:00Z", end: "2026-11-26T02:00:00Z" }, { start: "2026-11-27T00:00:00Z", end: "2026-11-27T02:00:00Z" }] }), "2026-11-27T01:00Z")]);
out.atShown = [L.areaShown(area({}), [], s({ at: "2026-11-30T01:00Z" }), now), L.areaShown(later, [], s({ at: "2026-11-30T01:00Z" }), now)];
const W = { start: "2026-11-25T22:00:00Z", end: "2026-11-26T03:00:00Z" };
out.launchAt = [
  L.launchAt("2026-11-26T00:00Z", "2026-11-26T00:00:00Z", "Hour", null),
  L.launchAt("2026-11-26T00:00Z", "2026-11-26T00:30:00Z", "Minute", null),
  L.launchAt("2026-11-26T00:00Z", "2026-11-26T01:00:00Z", "Minute", null),
  L.launchAt("2026-11-26T00:00Z", "2026-11-26T00:00:00Z", "Month", W),
  L.launchAt("2026-11-26T02:00Z", "2026-11-25T22:00:00Z", "Minute", W),
  L.launchAt("2026-11-26T03:00Z", "2026-11-25T22:00:00Z", "Minute", W),
  L.launchAt("", "2026-11-26T00:00:00Z", "Month", null),
  L.launchShown("US", "2026-11-25T22:00:00Z", s({ at: "2026-11-26T02:00Z" }), now, "Minute", [], false, "", W),
  L.launchShown("US", "2026-11-25T22:00:00Z", s({ at: "2026-11-26T02:00Z" }), now, "Minute"),
];
out.atQ = [L.query(s({ at: "2026-11-26T15:00Z" })), L.parse("at=2026-11-26T15:42Z").at, L.parse("at=soon").at, L.closuresNarrowed(s({ at: "2026-11-26T15:00Z" }))];
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class LayersJsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % (json.dumps(LY), json.dumps(BD))],
                           capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_the_default_is_areas_paths_and_pads_everywhere_for_14_days(self):
        self.assertEqual(self.o["dflt"], {"show": ["areas", "paths", "pads"], "src": ["notam", "nga", "tfr"],
                                          "cc": ["us", "cn", "ru", "other"], "open": "",
                                          "site": "", "launch": "", "match": "all", "rel": ["tied", "unlisted", "other"], "iss": "", "q": "",
                                          "veh": "", "orb": "", "pad": "", "stage": "",
                                          "re": "show", "mt": "show", "mf": "hide", "mc": "show", "fresh": False,
                                          "prov": [], "xprov": [], "at": ""})
        self.assertEqual(self.o["dq"], "")

    def test_the_address_round_trips_and_drops_unknown_names(self):
        self.assertEqual(self.o["parsed"], {"show": ["recent", "paths"], "src": ["tfr"], "cc": ["cn", "ru"], "open": "72h",
                                            "site": "", "launch": "", "match": "all", "rel": ["tied", "unlisted", "other"], "iss": "", "q": "",
                                            "veh": "", "orb": "", "pad": "", "stage": "",
                                            "re": "show", "mt": "show", "mf": "hide", "mc": "show", "fresh": False,
                                          "prov": [], "xprov": [], "at": ""})
        self.assertEqual(self.o["q"], "show=paths,recent&src=tfr&cc=cn,ru&open=72h")   # canonical order
        self.assertEqual(self.o["none"]["show"], [])
        self.assertEqual(self.o["noneQ"], "show=none")
        self.assertEqual(self.o["junk"], self.o["dflt"])   # a mistyped address never hides everything
        self.assertEqual((self.o["w14"], self.o["w0q"]), ("14d", "open=14d"))

    def test_an_older_address_still_reads(self):
        self.assertEqual(self.o["legacy"], ["24h", "7d", ["areas", "paths"]])

    def test_kinds_stage_and_fir_in_the_address(self):
        q, p, f = self.o["kindQ"]
        self.assertEqual(q, "re=only&mt=hide&mf=show")
        self.assertEqual((p["re"], p["mt"], p["mf"], p["mc"]), ("only", "hide", "show", "only"))
        self.assertEqual((f["iss"], f["stage"]), ("fir:ZLHW", "upper"))

    def test_open_now_and_in_6_hours(self):
        # now 12:00: the first is open (00-18), the second opens in 5 days, the third opens at 17:00
        self.assertEqual(self.o["openNow"], [[True, True], [False, False], [False, True]])

    def test_kinds_of_closure_and_launch(self):
        self.assertEqual(self.o["areaKinds"], [["re"], ["re"], [], ["mt"], ["mt"], ["mf"], [], []])
        self.assertEqual(self.o["launchKinds"], [["mt"], ["mt"], ["mc"], [], []])

    def test_show_hide_and_only_by_kind(self):
        # reentry, plain, test area, missile firing, exercise
        self.assertEqual(self.o["kindShown"], [
            [True, True, True, False, False],     # missile firings hidden at first; exercises need "off"
            [True, False, False, False, False],   # reentry only
            [False, True, True, False, False],
            [True, True, True, True, False],
            [False, False, True, True, False],    # two "only" choices keep either
            [True, True, False, False, False],
            [True, True, True, False, True],      # "off" shows the exercise, not the firing
        ])
        self.assertEqual(self.o["kindLaunch"], [True, False, False, False])

    def test_stage_roles_and_fir(self):
        self.assertEqual(self.o["stages"], [["first"], ["upper"], ["none"], ["none"]])
        self.assertEqual(self.o["stageKept"], [True, False, False])
        self.assertEqual(self.o["fir"], ["ZLHW", "", True, False, True, True])
        self.assertEqual(self.o["narrowedKinds"], [False, True, True])

    def test_source_and_country_of_an_area(self):
        self.assertEqual(self.o["kinds"], ["tfr", "notam", "nga", "nga"])
        self.assertEqual(self.o["groups"], ["us", "us", "ru", "other", "other"])   # a tied launch's country first

    def test_which_areas_show(self):
        # index 9: every window closed; "any time" still draws it, as the map did before the filters
        self.assertEqual(self.o["shown"], [True, False, True, False, False, False, True, True, False, True, True, True, True])

    def test_which_launches_show(self):
        self.assertEqual(self.o["launches"], [True, False, True, False, True, True])
        self.assertEqual(self.o["recent"], [False, True, False])

    def test_a_site_or_launch_narrows_to_its_launches_and_closures(self):
        none, level_only, site, site_place, launch, other = self.o["focus"]
        self.assertIsNone(none)
        self.assertIsNone(level_only)   # the match choice alone leaves the map's areas as they were
        self.assertEqual(site, [["a", "c"], [0, 1, 3, 4, 6]])   # with the area whose timing note names the site
        self.assertEqual(site_place, [["a", "c"], [0, 4, 6]])
        self.assertEqual(launch, [["a"], [0, 1, 3]])
        self.assertEqual(other, [["b"], [5]])
        self.assertEqual(self.o["recentFocus"], [True, False, False])

    def test_pad_choice_is_site_and_gcat_code_else_ll2_name(self):
        self.assertEqual(self.o["padOf"], ["Vandenberg (dot) SLC4E", "Mahia (dot) Pad B", "", True, False, True])

    def test_site_launch_and_match_in_the_address(self):
        self.assertEqual(self.o["siteQ"], ["Hainan commercial (Wenchang)", "place",
                                           "site=Hainan+commercial+%28Wenchang%29&match=place", "all"])
        self.assertEqual(self.o["settle"], [["", ""], ["Taiyuan", "a"]])   # a flown or unknown name is dropped
        self.assertEqual(self.o["matchShown"], [[True, False], [True, True], [True, True]])
        self.assertTrue(self.o["matchNamed"])                 # a notice that names the launch is more than its hours

    def test_summary_line(self):
        self.assertEqual(self.o["sum"], ["Showing 1 of 1 area and 1 of 1 scheduled launch on the map.",
                                         "Showing 12 of 65 areas and 4 of 10 scheduled launches on the map."])

    def test_board_rows_soonest_first_with_moves_and_closures(self):
        self.assertEqual(self.o["board"], [
            ["ll2:a", "LC-3", "TBC", 0, 0, 0, 0, "Not moved", "None"],
            ["ll2:b", "Vandenberg", "Go", 4, 2, 1, 1, "4 times; last 1 day 2 h later", "2 on the path, 1 at the pad, 1 elsewhere"],
            ["ll2:c", "", "", 0, 0, 0, 0, "Not moved", "None"],    # no NET: last
        ])
        self.assertEqual(self.o["bare"], [["ll2:a", 0, "Not moved"], ["ll2:b", 0, "Not moved"], ["ll2:c", 0, "Not moved"]])

    def test_move_text(self):
        self.assertEqual(self.o["moves"], ["Once; last 40 min later", "2 times; last 3 h earlier", "3 times; last 2 days later", "2 times"])

    def test_a_schedule_record_without_an_ll2_id_joins_nothing(self):
        self.assertEqual(self.o["noid"], [0])

    def test_net_words_claim_no_more_than_the_precision(self):
        self.assertEqual(self.o["net"], [
            "T(2026-11-30T00:00:00Z)", "T(2026-11-30T00:00:00Z) (to the hour)", "30 Nov 2026 UTC (to the day)",
            "Nov 2026 (month only)", "Week of 30 Nov 2026 UTC", "2026 (Quarter (Q1))", "T(2026-11-30T00:00:00Z)",
            "T(2026-11-30T00:00:00Z)"])
        self.assertEqual(self.o["netBad"], "")
        self.assertEqual(self.o["seen"], ["Seen T(a): from T(b) to T(c)",
                                          "Seen T(a): from T(b) to T(c) (Data by RocketLaunch.Live)", ""])

    def test_a_coarse_net_shows_only_with_any_time(self):
        self.assertEqual(self.o["coarse"], [False, True, True, True])

    def test_time_slider_hours(self):
        o = self.o
        self.assertEqual(o["atParse"], ["2026-11-26T15:00Z"] * 3 + [""] * 5)
        self.assertEqual(o["atOffset"], [0, 27, None, 336, None, None, 1])
        self.assertEqual(o["atAt"], ["2026-11-26T15:00Z", "2026-12-09T12:00Z", "2026-11-25T12:00Z"])
        self.assertEqual(o["atSettle"], ["2026-11-26T15:00Z", "", ""])
        self.assertEqual(o["atQ"], ["at=2026-11-26T15:00Z", "2026-11-26T15:00Z", "", True])

    def test_time_slider_keeps_what_is_open_in_that_hour(self):
        # 00:00-18:00 window: open at 17:00 and 00:00, not at 18:00 (it ends as the hour starts) nor before it opens.
        self.assertEqual(self.o["openAt"], [True, False, True, False, True, True, True, True])
        self.assertEqual(self.o["atShown"], [False, True])
        # NET in the hour; a window overlapping it; a coarse NET never; a window's end hour not.
        self.assertEqual(self.o["launchAt"], [True, True, False, False, True, False, True, True, False])

    def test_markers_within_5_km_stack(self):
        self.assertEqual(self.o["stacks"], [[1, 3], [2], [4]])   # 0.2 km apart stack; 10 km apart do not


@unittest.skipUnless(NODE, "Node is not installed")
class PrefsTimeTest(unittest.TestCase):
    def test_an_hour_on_the_time_slider_is_not_kept_for_the_next_visit(self):
        pf = (ROOT / "site_src" / "prefs.js").as_uri()
        js = "const P = await import(%s); console.log(P.liveQuery('show=areas&at=2026-11-26T15:00Z&src=tfr'));" % json.dumps(pf)
        r = subprocess.run([NODE, "--input-type=module", "-e", js], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.stdout.strip(), "show=areas&src=tfr")


if __name__ == "__main__":
    unittest.main()
