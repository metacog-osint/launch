"""The Live map's provider filter (site_src/layers.js, menu.js; launch-1.60): a scheduled launch by Launch Library 2's
provider, a closure by the launch it is tied to, a closure with no listed launch by Launch's vehicle call, and a
closure tied to nothing by no provider at all. Run in Node."""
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
const win = [{ start: "2026-12-21T10:00:00Z", end: "2026-12-22T10:00:00Z" }];
// Three scheduled launches (two providers, one with none listed) and one flown Starship; six closures: one tied to
// the Falcon 9, one tied to the Electron, one tied to both, one with no listed launch whose vehicle call is Falcon 9,
// one with no listed launch and no call, and one tied to the flown Starship. A seventh is tied to nothing.
const f9 = { id: "ll2:f9", status: "upcoming", ll2: "f9", actor: "US", provider: "SpaceX", vehicle: "Falcon 9", ll2_vehicle: "Falcon 9 Block 5" };
const el = { id: "ll2:el", status: "upcoming", ll2: "el", actor: "US", provider: "Rocket Lab", vehicle: "Electron" };
const xx = { id: "ll2:xx", status: "upcoming", ll2: "xx", actor: "CN", vehicle: "Kuaizhou-1A" };
const ss = { id: "gcat:2026-291", status: "launched", actor: "US", vehicle: "Starship", site: "Starbase" };
const sz1 = { id: "ll2:s1", status: "upcoming", ll2: "s1", actor: "RU", provider: "Roscosmos", vehicle: "Soyuz-2.1b" };
const sz2 = { id: "ll2:s2", status: "upcoming", ll2: "s2", actor: "RU", provider: "Russian Space Forces", vehicle: "Soyuz-2.1b" };
const A = [
  { source: "faa-nms", id: "A1/26 KZLA", state: "US", windows: win },
  { source: "faa-nms", id: "A2/26 NZZO", state: "NZ", windows: win },
  { source: "cordon-navwarn", key: "hydropac-1-26", windows: win },
  { source: "faa-nms", id: "A4/26 KZMA", state: "US", windows: win },
  { source: "faa-nms", id: "A5/26 ZLHW", state: "CN", windows: win },
  { source: "faa-nms", id: "A6/26 KZHU", state: "US", windows: win, flown: [{ id: "gcat:2026-291", ll2: "zz" }] },
  { source: "cordon-navwarn", key: "navarea-9", windows: win },
];
const tied = [[f9], [el], [f9, el], [], [], [], []];
const unlistedRows = [
  { id: "unlisted:A4/26 KZMA", notices: [{ key: "A4/26 KZMA" }], call: { vehicle: { made: true, value: "Falcon 9", p: 0.9 } } },
  { id: "unlisted:A5/26 ZLHW", notices: [{ key: "A5/26 ZLHW" }], call: { vehicle: { made: false, state: "unknown" } } },
];
const recs = [f9, el, xx], vp = L.vehicleProviders(recs), calls = L.closureProviders(unlistedRows, A, [...recs, ss], vp);
const ctx = { now, records: recs, matches: [], unlisted: new Set(["A4/26 KZMA", "A5/26 ZLHW"]), vp, calls,
  areas: A.map((a, i) => ({ a, i, launches: tied[i] })),
  launches: recs.map((r) => ({ id: r.ll2, actor: r.actor, net: "2026-12-21T20:00:00Z", precision: "Hour", rec: r, provider: r.provider || "" })),
  recent: [ss] };
const lists = { prov: M.provList(recs.map((r) => r.provider)) };
const kept = (o) => A.map((a, i) => L.areaKept(a, tied[i], s({ rel: [...L.REL], ...o }), now, ctx.unlisted, i, calls));
const shown = (o) => recs.map((r) => L.launchShown(r.actor, "2026-12-21T20:00:00Z", s(o), now, "Hour", [], false, r.provider || ""));
const all = { rel: [...L.REL], show: ["areas", "paths", "pads", "recent"] };
const n = M.facets(s(all), ctx, lists), nOnly = M.facets(s({ ...all, prov: ["SpaceX"] }), ctx, lists);
const pick = (x, k) => (x[k] ? [x[k].areas, x[k].launches] : null);
const out = {
  vp: [vp.get("Falcon 9"), vp.get("Falcon 9 Block 5"), vp.get("Electron"), vp.get("Starship"), vp.get("Falcon Heavy"), vp.get("Kuaizhou-1A") || null],
  split: L.vehicleProviders([sz1, sz2]).get("Soyuz-2.1b") || null,
  fixedWins: L.vehicleProviders([{ provider: "Someone Else", vehicle: "Falcon 9" }]).get("Falcon 9"),
  provs: A.map((a, i) => L.areaProviders(a, tied[i], calls)),
  callProv: unlistedRows.map((u) => L.callProvider(u, vp)),
  none: kept({}), only: kept({ prov: ["SpaceX"] }), hide: kept({ xprov: ["SpaceX"] }),
  onlyTwo: kept({ prov: ["SpaceX", "Rocket Lab"] }), onlyRl: kept({ prov: ["Rocket Lab"] }),
  launchOnly: shown({ prov: ["SpaceX"] }), launchHide: shown({ xprov: ["SpaceX"] }), launchNone: shown({}),
  recent: [L.recentShown(ss, s(all), vp), L.recentShown(ss, s({ ...all, xprov: ["SpaceX"] }), vp), L.recentShown(ss, s({ ...all, prov: ["Rocket Lab"] }), vp),
    L.recentShown({ actor: "CN", vehicle: "LM-2D" }, s({ ...all, prov: ["SpaceX"] }), vp), L.recentShown({ actor: "CN", vehicle: "LM-2D" }, s({ ...all, xprov: ["SpaceX"] }), vp)],
  facets: { spacex: pick(n, "prov-SpaceX"), rl: pick(n, "prov-Rocket Lab"), noProv: pick(n, "prov-"),
    spacexUnderOnly: pick(nOnly, "prov-SpaceX"), rlUnderOnly: pick(nOnly, "prov-Rocket Lab"), noProvUnderOnly: pick(nOnly, "prov-") },
  tally: [M.tally(s(all), ctx), M.tally(s({ ...all, prov: ["SpaceX"] }), ctx), M.tally(s({ ...all, xprov: ["SpaceX"] }), ctx)],
  address: [L.query(s({ prov: ["SpaceX"] })), L.query(s({ xprov: ["SpaceX", "Rocket Lab"] })), L.query(s({}))],
  parsed: [L.parse("prov=SpaceX|Rocket%%20Lab"), L.parse("xprov=SpaceX"), L.parse("prov=SpaceX&xprov=SpaceX|Avio"), L.parse("")].map((x) => [x.prov, x.xprov]),
  roundTrip: L.parse(L.query(s({ prov: ["Rocket Lab"], xprov: ["SpaceX"] }))).xprov,
  settle: (() => { const x = L.settle(s({ prov: ["Gone Co"], xprov: ["SpaceX", "Gone Co"] }), [], [], { prov: ["SpaceX", "Rocket Lab"] }); return [x.prov, x.xprov]; })(),
  settleUnlisted: L.settle(s({ prov: ["Gone Co"] }), [], []).prov,
  narrowed: [L.closuresNarrowed(s({})), L.closuresNarrowed(s({ xprov: ["SpaceX"] })), L.closuresNarrowed(s({ prov: ["SpaceX"] }))],
  states: [M.chipState(s({}), "prov", "SpaceX"), M.chipState(s({ prov: ["SpaceX"] }), "prov", "SpaceX"), M.chipState(s({ xprov: ["SpaceX"] }), "prov", "SpaceX")],
  presses: [
    M.press(s({}), "prov", "SpaceX", "main"), M.press(s({ xprov: ["SpaceX"] }), "prov", "SpaceX", "main"),
    M.press(s({}), "prov", "SpaceX", "only"), M.press(s({ prov: ["SpaceX"] }), "prov", "SpaceX", "only"),
    M.press(s({ prov: ["SpaceX"] }), "prov", "SpaceX", "main"), M.press(s({ xprov: ["SpaceX"] }), "prov", "SpaceX", "only"),
    M.press(s({ prov: ["SpaceX"] }), "prov", "Rocket Lab", "only"),
  ].map((x) => [x.prov, x.xprov]),
  list: [M.provList(["Rocket Lab", "Avio S.p.A", "SpaceX", null, "Rocket Lab"]), M.provList([])],
  chips: M.provChips(M.provList(["Rocket Lab"])).map((c) => c.slice(0, 3)),
  active: [M.active(s({ prov: ["SpaceX"] })), M.active(s({ xprov: ["SpaceX", "Rocket Lab"] }))],
  note: [M.provNote(n, s({})), M.provNote(n, s({ prov: ["SpaceX"] })), M.provNote({}, s({}))],
};
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class ProviderFilterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % (json.dumps(MN), json.dumps(LY))],
                           capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_a_vehicles_provider_comes_from_the_schedule(self):
        # GCAT's and Launch Library 2's vehicle names both find it; the SpaceX vehicles need no listing.
        self.assertEqual(self.o["vp"], ["SpaceX", "SpaceX", "Rocket Lab", "SpaceX", "SpaceX", None])

    def test_a_vehicle_listed_under_two_providers_gets_none(self):
        self.assertIsNone(self.o["split"])
        self.assertEqual(self.o["fixedWins"], "SpaceX")

    def test_each_closures_providers(self):
        self.assertEqual(self.o["provs"], [["SpaceX"], ["Rocket Lab"], ["SpaceX", "Rocket Lab"], ["SpaceX"], [], ["SpaceX"], []])
        self.assertEqual(self.o["callProv"], ["SpaceX", ""])   # no call made: no provider

    def test_no_choice_keeps_every_closure(self):
        self.assertEqual(self.o["none"], [True] * 7)

    def test_only_keeps_that_providers_closures_and_drops_the_unassigned(self):
        self.assertEqual(self.o["only"], [True, False, True, True, False, True, False])
        self.assertEqual(self.o["onlyRl"], [False, True, True, False, False, False, False])
        self.assertEqual(self.o["onlyTwo"], [True, True, True, True, False, True, False])

    def test_hide_drops_that_providers_closures_and_keeps_the_unassigned(self):
        # The closure tied to both launches stays: the other provider's launch still shows.
        self.assertEqual(self.o["hide"], [False, True, True, False, True, False, True])

    def test_scheduled_launches_go_by_the_listed_provider(self):
        self.assertEqual(self.o["launchNone"], [True, True, True])
        self.assertEqual(self.o["launchOnly"], [True, False, False])   # a launch with no provider listed is left out
        self.assertEqual(self.o["launchHide"], [False, True, True])

    def test_past_week_launches_go_by_their_vehicle(self):
        self.assertEqual(self.o["recent"], [True, False, False, False, True])

    def test_counts(self):
        f = self.o["facets"]
        self.assertEqual(f["spacex"], [4, 2])    # four closures; the Falcon 9 and the flown Starship
        self.assertEqual(f["rl"], [2, 1])
        self.assertEqual(f["noProv"], [2, 0])
        # A provider's count does not move with the provider choices themselves.
        self.assertEqual((f["spacexUnderOnly"], f["rlUnderOnly"], f["noProvUnderOnly"]), ([4, 2], [2, 1], [2, 0]))
        self.assertEqual(self.o["tally"], [{"areas": 7, "launches": 4}, {"areas": 4, "launches": 2}, {"areas": 4, "launches": 2}])

    def test_the_address(self):
        self.assertEqual(self.o["address"], ["prov=SpaceX", "xprov=SpaceX|Rocket+Lab", ""])
        self.assertEqual(self.o["parsed"], [[["SpaceX", "Rocket Lab"], []], [[], ["SpaceX"]], [["SpaceX"], ["Avio"]], [[], []]])
        self.assertEqual(self.o["roundTrip"], ["SpaceX"])

    def test_a_provider_the_schedule_no_longer_lists_is_dropped(self):
        self.assertEqual(self.o["settle"], [[], ["SpaceX"]])
        self.assertEqual(self.o["settleUnlisted"], ["Gone Co"])   # no list handed in: not checked
        self.assertEqual(self.o["narrowed"], [False, True, True])

    def test_chip_states_and_presses(self):
        self.assertEqual(self.o["states"], ["show", "only", "hide"])
        self.assertEqual(self.o["presses"], [
            [[], ["SpaceX"]], [[], []], [["SpaceX"], []], [[], []], [[], []], [["SpaceX"], []],
            [["SpaceX", "Rocket Lab"], []]])

    def test_the_chips_lead_with_spacex(self):
        self.assertEqual(self.o["list"], [["SpaceX", "Avio S.p.A", "Rocket Lab"], ["SpaceX"]])
        self.assertEqual(self.o["chips"], [["prov", "SpaceX", "SpaceX"], ["prov", "Rocket Lab", "Rocket Lab"]])

    def test_the_menu_says_unassigned_closures_plainly(self):
        self.assertEqual(self.o["active"], [["Provider: only SpaceX"], ["Provider hidden: SpaceX, Rocket Lab"]])
        plain, only, empty = self.o["note"]
        self.assertEqual(plain, "A closure tied to no launch cannot be given a provider (2 now): it stays when a provider "
                                "is hidden, and is left out when one is shown alone.")
        self.assertEqual(only, "A closure tied to no launch cannot be given a provider (2 now): none is shown while a "
                               "provider is shown alone.")
        self.assertNotIn("now", empty)


if __name__ == "__main__":
    unittest.main()
