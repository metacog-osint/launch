"""launch-1.53: a closure tied to a launch that has since flown leaves the Live map's default view (standing "Flown,
notice still open"), and the "Reentry and space debris" filter takes notices that say space debris or falling debris,
kept apart from those that say reentry. Python: live.names_debris, live.mark_flown, catalog.LL2_FLOWN. Node:
site_src/layers.js and site_src/menu.js."""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import catalog, live  # noqa: E402

MN = (ROOT / "site_src" / "menu.js").as_uri()
LY = (ROOT / "site_src" / "layers.js").as_uri()
NODE = shutil.which("node")


class DebrisWordsTest(unittest.TestCase):
    def test_space_debris_and_falling_debris(self):
        cases = [
            ({"hazard": "space debris"}, True),   # NGA's warnings through Cordon
            ({"text": "TEMPORARY DANGER AREA DUE TO SPACE DEBRIS RETURN OF SPACEX USSF-317"}, True),
            ({"text": "SPECIAL OPS (AEROSPACE FLT ACT) WILL BE CONDUCTED BY CHINA. EST FALL AREA OF UNBURNED DEBRIS WI: "
                      "125900N 1160900E - 132000N 1163500E"}, True),
            ({"text": "SPACEX HAS PLANNED A ROCKET LAUNCH. DEBRIS FM THIS LAUNCH WILL FALL WI AN AREA DEFINED AS"}, True),
            ({"text": "ARIANE6 VA272 ROCKET LAUNCH FM FRENCH GUIANA WILL TAKE PLACE WITH DEBRIS FALLING AREA ZD"}, True),
            ({"text": "ACTIVITY: ROCKET DEBRIS RETURN USING AGENCY: ROCKET LAB LIMITED"}, True),
            ({"text": "TEMPO RESTRICTED AREA ACT DUE SPACE RTN (CAPSULE AND DEBRIS) WI AREA BOUNDED BY"}, True),
            # Held only in case a vehicle breaks up: not an area where debris is expected.
            ({"text": "DEBRIS RESPONSE AREA AIRSPACE RESERVATION DUE TO SPACEX STARSHIP FLT-16 LAUNCH."}, False),
            ({"text": "RESTRICTED AREA (DEBRIS RESPONSE AREA) ACT DUE LAUNCH OF SPACEX STARSHIP FLT-16"}, False),
            ({"hazard": "rocket launching", "text": "ROCKET LAUNCHING. ENTRY PROHIBITED"}, False),
            ({"text": None, "label": None}, False),
        ]
        for area, want in cases:
            self.assertEqual(live.names_debris(area), want, area)


class MarkFlownTest(unittest.TestCase):
    def setUp(self):
        self.areas = [{"key": "hydropac-3752-26"}, {"id": "D9067/26 YBBB"}, {"key": "navarea-iv-2033-26"},
                      {"id": "A1/26 KZLA"}, {"id": "A2/26 KZLA"}]
        self.recs = [
            {"id": "ll2:k1", "ll2": "k1", "status": "launched", "time": "2026-12-21T18:37:00Z", "label": "Kuaizhou 1A"},
            {"id": "ll2:s1", "ll2": "s1", "status": "launched", "time": "2026-12-21T21:13:56Z", "label": "Starship Flight 16"},
            {"id": "ll2:u1", "ll2": "u1", "status": "upcoming", "time": "2026-12-23T09:34:00Z", "label": "Ariane 6"},
        ]
        self.closures = [{"ll2": "k1", "area": "hydropac-3752-26"}, {"ll2": "k1", "area": "D9067/26 YBBB"},
                         {"ll2": "u1", "area": "navarea-iv-2033-26"},
                         {"ll2": "s1", "area": "A1/26 KZLA"}, {"ll2": "s1", "area": "A2/26 KZLA"}]

    def test_a_flown_launchs_closures_are_marked_and_kept(self):
        n = live.mark_flown(self.areas, self.closures, self.recs, [])
        self.assertEqual(n, 4)
        self.assertEqual(len(self.areas), 5)   # nothing removed
        self.assertEqual(self.areas[0]["flown"], [{"ll2": "k1", "id": "ll2:k1", "name": "Kuaizhou 1A",
                                                   "time": "2026-12-21T18:37:00Z"}])
        self.assertNotIn("flown", self.areas[2])   # its launch has not flown (or scrubbed: still scheduled)

    def test_a_notice_a_scheduled_launch_still_places_stays_with_it(self):
        # A2 is shared: Starship flew, and a scheduled launch also places it in time and place.
        m = [{"launch": "u2", "area": "A2/26 KZLA", "level": "time and place"},
             {"launch": "u3", "area": "A1/26 KZLA", "level": "time"}]   # time only does not hold it
        live.mark_flown(self.areas, self.closures, self.recs, m)
        self.assertNotIn("flown", self.areas[4])
        self.assertIn("flown", self.areas[3])

    def test_a_return_still_to_come_stays_while_the_flight_is_under_way(self):
        """Starship Flight 16, 21 Dec 2026: Launch Library 2 read "Deployed" while the ship's return areas were open
        for the next day. Its ascent areas drop; a reentry or space debris area with a window ahead stays until the
        status is final."""
        self.recs[1]["ll2_status"] = "Deployed"
        self.areas[3].update(reentry=True, windows=[{"start": "2026-12-22T19:11:00Z", "end": "2026-12-22T22:29:00Z"}])
        self.areas[4].update(windows=[{"start": "2026-12-22T19:11:00Z", "end": "2026-12-22T22:29:00Z"}])
        live.mark_flown(self.areas, self.closures, self.recs, [], "2026-12-21T23:00:00Z")
        self.assertNotIn("flown", self.areas[3])   # its return: still to come
        self.assertIn("flown", self.areas[4])      # not a reentry or debris notice: its window is a backup day
        live.mark_flown(self.areas, self.closures, self.recs, [], "2026-12-23T00:00:00Z")
        self.assertIn("flown", self.areas[3])      # every window has closed
        self.recs[1]["ll2_status"] = "Success"
        live.mark_flown(self.areas, self.closures, self.recs, [], "2026-12-21T23:00:00Z")
        self.assertIn("flown", self.areas[3])      # the flight is over

    def test_a_rebuild_clears_an_old_mark(self):
        self.areas[2]["flown"] = [{"ll2": "x"}]
        live.mark_flown(self.areas, self.closures, self.recs, [])
        self.assertNotIn("flown", self.areas[2])

    def test_payload_deployed_and_in_flight_count_as_flown(self):
        up = [{"id": "s1", "status": "Deployed", "net": "2026-12-21T21:13:56Z"},
              {"id": "s2", "status": "In Flight", "net": "2026-12-21T22:00:00Z"},
              {"id": "s3", "status": "Go", "net": "2026-12-22T22:00:00Z"}]
        self.assertEqual([r["ll2"] for r in catalog.flown_from_ll2(up, "2026-12-21T23:00:00Z")], ["s1", "s2"])


SCRIPT = r"""
const M = await import(%s), L = await import(%s);
const now = "2026-12-21T22:00:00Z";
const s = (o) => ({ ...L.parse(""), ...o });
const win = [{ start: "2026-12-21T17:00:00Z", end: "2026-12-23T23:00:00Z" }];
const u1 = { status: "upcoming", ll2: "u1", actor: "FR", site: "Kourou", kind: "Orbital" };
const A = [
  { source: "cordon-navwarn", key: "hydropac-3752-26", hazard: "space debris", windows: win, flown: [{ ll2: "k1", time: "2026-12-21T18:37:00Z" }] },
  { source: "faa-nms", id: "D9067/26 YBBB", state: "AU", windows: win, flown: [{ ll2: "k1", time: "2026-12-21T18:37:00Z" }] },
  { source: "faa-nms", id: "A1/26 KZLA", state: "US", reentry: true, debris: true, windows: win },
  { source: "faa-nms", id: "A2/26 SOOO", state: "FR", windows: win, flown: [{ ll2: "s1" }] },   // tied to u1 too
  { source: "faa-nms", id: "A3/26 NZZO", state: "NZ", debris: true, windows: win },
];
const tied = (i) => (i === 3 ? [u1] : []);
const ctx = { now, records: [u1], matches: [], unlisted: new Set(), recent: [],
  areas: A.map((a, i) => ({ a, i, launches: tied(i) })), launches: [] };
const kept = (st) => A.map((a, i) => L.areaKept(a, tied(i), st, now, ctx.unlisted, i) ? 1 : 0).join("");
const n = M.facets(s({}), ctx, {});
const out = {
  rel: A.map((a, i) => L.relOf(a, tied(i), ctx.unlisted)),
  parts: A.map(L.reentryPart),
  dflt: kept(s({})), flownOnly: kept(s({ rel: ["flown"] })), withFlown: kept(L.parse("rel=tied,unlisted,other,flown")),
  reOnly: kept(s({ re: "only" })), reHidden: kept(s({ re: "hide" })),
  query: [L.query(s({})), L.query(s({ rel: [...L.REL] })), L.query(s({ rel: ["flown"] }))],
  parsed: [L.parse("").rel, L.parse("rel=flown").rel, L.parse("rel=none").rel],
  narrowed: [L.closuresNarrowed(s({})), L.closuresNarrowed(s({ rel: [...L.REL] }))],
  facets: [n["rel-flown"], n["rel-tied"], n["rel-other"], n["kind-re"], n["kind-re-reentry"], n["kind-re-debris"]],
  title: M.chipTitle("re", "Reentry and space debris", n["kind-re"], n),
  states: [M.chipState(s({}), "rel", "flown"), M.chipState(s({}), "rel", "tied")],
  presses: [M.press(s({}), "rel", "flown", "main").rel, M.press(s({}), "rel", "tied", "only").rel,
    M.press(s({ rel: ["tied"] }), "rel", "tied", "only").rel, M.press(s({ rel: ["flown"] }), "rel", "flown", "only").rel,
    M.press(s({ rel: ["tied"] }), "rel", "tied", "main").rel],
  active: [M.active(s({ rel: [...L.REL] })), M.active(s({ re: "hide" }))],
};
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class FlownAndDebrisJsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % (json.dumps(MN), json.dumps(LY))],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_standing_of_a_flown_launchs_closure(self):
        # A scheduled launch's tie wins over a flown one's.
        self.assertEqual(self.o["rel"], ["flown", "flown", "other", "tied", "other"])

    def test_hidden_by_default_and_shown_on_request(self):
        self.assertEqual(self.o["dflt"], "00111")
        self.assertEqual(self.o["flownOnly"], "11000")
        self.assertEqual(self.o["withFlown"], "11111")

    def test_the_address_keeps_flown_off_by_default(self):
        self.assertEqual(self.o["query"], ["", "rel=tied,unlisted,other,flown", "rel=flown"])
        self.assertEqual(self.o["parsed"], [["tied", "unlisted", "other"], ["flown"], []])
        self.assertEqual(self.o["narrowed"], [False, True])

    def test_reentry_and_space_debris_kept_apart(self):
        # Reentry wins where a notice says both; an NGA "space debris" hazard alone is debris.
        self.assertEqual(self.o["parts"], ["debris", "", "reentry", "", "debris"])
        self.assertEqual(self.o["reOnly"], "00101")   # the flown debris warning stays hidden by its standing
        self.assertEqual(self.o["reHidden"], "00010")

    def test_counts(self):
        cnt = [x and x["areas"] for x in self.o["facets"]]
        self.assertEqual(cnt, [2, 1, 2, 2, 1, 1])
        self.assertEqual(self.o["title"], "Reentry and space debris · 2 closures · 1 whose notice says reentry, "
                                          "1 whose notice says space debris or falling debris")

    def test_chips(self):
        self.assertEqual(self.o["states"], ["hide", "show"])
        self.assertEqual(self.o["presses"], [
            ["tied", "unlisted", "other", "flown"],   # turned on
            ["tied"],                                 # only
            ["tied", "unlisted", "other"],            # a second press: the default again, flown still off
            ["tied", "unlisted", "other", "flown"],   # flown shown alone, then everything with it
            ["tied", "unlisted", "other"]])           # off "only": the default
        self.assertEqual(self.o["active"], [
            ["Standing: on a launch's path, with no listed launch, on no path, flown, notice still open"],
            ["Reentry and space debris: hidden"]])


if __name__ == "__main__":
    unittest.main()
