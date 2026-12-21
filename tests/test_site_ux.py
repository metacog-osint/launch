"""site_src/livecard.js (the Live tab's area card, hover label, stale-lane note, link guard and home-view span), run
in Node on made-up records. Skipped where Node is not installed."""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))
from tic_doctrine.likelihood import term_for  # noqa: E402

LC = (ROOT / "site_src" / "livecard.js").as_uri()
NODE = shutil.which("node")

SCRIPT = r"""
const L = await import(%s);
const fmt = (s) => "<" + s + ">";
const nms = { source: "faa-nms", id: "P6201/26 RJJJ", label: "DUE TO AN AEROSPACE FLIGHT ACTIVITY, THE FLIGHT SAFETY OF THE",
  kept: "words", ring_basis: "text", state: "JP",
  windows: [1, 2, 3, 4, 5].map((d) => ({ start: `2026-12-1${d}T23:45:00Z`, end: `2026-12-1${d + 1}T03:16:00Z` })) };
const recs = [
  { number: "P6201/26", fir: "RJJJ", last_seen: "2026-12-08T13:00:00Z", text: "OLD", lower: "SFC", upper: "UNL" },
  { number: "P6201/26", fir: "RJJJ", last_seen: "2026-12-08T19:46:07Z", text: "NEW TEXT", lower: "SFC", upper: "UNL",
    issuing_state: "JP", schedule: "2345/0316" },
  { number: "P6201/26", fir: "RKRR", last_seen: "2026-12-09T00:00:00Z", text: "OTHER FIR" },
];
const nav = { source: "cordon-navwarn", key: "navarea-iv-1175-26", label: "A", hazard: "rocket launching",
  regions: ["NORTH ATLANTIC", "VIRGINIA"], windows: [{ start: "2026-12-08T17:00:00Z", end: "2026-12-08T22:15:00Z" }],
  broadcasts: [{ url: "https://msi.nga.mil/NavWarnings" }] };
const bad = { ...nav, broadcasts: [{ url: "javascript:alert(1)" }] };
const past = (n) => ({ id: "gcat:" + n, time: `2026-0${n}-01T00:00:00Z`, vehicle: "LM-6A", series: "Yaogan", payload: n === 1 ? null : "Yaogan 50-0" + n });
const made = { made: true, value: "Yaogan", p: 0.87, lo: 0.76, hi: 0.94, right: 53, cases: 61, shared_by: 3, confidence: "moderate" };
const fleet = { made: true, value: "LM-6A", p: 0.97, lo: 0.93, hi: 0.99, right: 133, cases: 137, shared_by: 3, confidence: "moderate" };
const called = (c, mtype) => L.payloadCall({ mtype, call: { payload_series: c } });
const why = { made: false, state: "unknown", why: "no earlier launch used this area" };
const mixed = { made: false, state: "unclear", why: "earlier launches on this area flew different vehicles: LM-4B 1, LM-6A 1" };
const now = "2026-12-08T22:00:00Z";
const lanes = (o) => ({ generated_at: "2026-12-08T19:46:07Z", lanes: { compare: { status: "ended" }, ...o } });
console.log(JSON.stringify({
  urls: ["https://a.b/c", "HTTP://x.y", " https://ok.z ", "javascript:alert(1)", "data:text/html,x", "//evil.com", "", null, 7, "https://"].map(L.safeUrl),
  rec: L.nmsRecord(recs, nms),
  none: L.nmsRecord(recs, { id: "A1/26 ZZZZ" }),
  cardFull: L.areaCard(nms, L.nmsRecord(recs, nms), "NOTAM (FAA NMS-API)"),
  cardBare: L.areaCard(nms, null, "NOTAM (FAA NMS-API)"),
  cardNav: L.areaCard(nav, null, "NGA navigational warning (via Cordon)"),
  cardBad: L.areaCard(bad, null, "NGA").link,
  hover: [
    L.hoverText({ kind: "live", a: nms, launches: [{ label: "Long March 4B | X" }] }, fmt),
    L.hoverText({ kind: "live", a: nav, launches: [] }, fmt),
    L.hoverText({ kind: "pad", u: { name: "Falcon 9 | NROL-53", net: "2026-12-10T14:01:00Z" } }, fmt),
    L.hoverText({ kind: "stack", keys: ["a", "b"] }, fmt),
    L.hoverText(undefined, fmt),
  ],
  repeats: [
    L.repeatNote({ live: { repeats: [{ area: "A1", n: 3, launches: [past(3), past(1)] }, { area: "A2", n: 2, launches: [past(2), past(1)] }] } }, 2),
    L.repeatNote({ live: {} }), L.repeatNote({}), L.repeatNote({ repeats: [{ area: "A9", n: 1, launches: [past(1)] }] }),
  ],
  vehicle: [{ ...fleet, p: 0.86, lo: 0.79, hi: 0.92, right: 100, cases: 116, shared_by: 1, confidence: "low" }, fleet, why, null, mixed, { made: false }]
    .map((v) => L.vehicleCall(v && { call: { vehicle: v } })),
  sites: [L.siteNote({ site: "Jiuquan", expect: { nm: 85 } }),
    L.siteNote({ site: null, site_call: { made: false, state: "unclear", why: "its areas do not all fit a launch from one site" },
      geometry: [{ from: "Jiuquan", key: "A6508/26 ZLHW", bearing: 137, nm: 85 }, { from: "Jiuquan", key: "A6511/26 ZWUQ", bearing: 262, nm: 542 }] })],
  calls: [called(made, "Payload not known"), called({ ...made, shared_by: 1, p: 0.72, lo: 0.62, hi: 0.81, confidence: "low" }, "Navigation"),
    called(why, "Payload not known"), called(why, "Navigation"), L.payloadCall({}),
    called({ made: true, value: "Yaogan", p: 0.72, lo: 0.51, hi: 0.88, right: 18, cases: 25, confidence: "low",
      why_confidence: "the rate comes from forum thread titles", inputs: ["public claims"], rested_on: "worked out",
      claims: [{ rested_on: "worked out", firmness: "guessed", posted_utc: "2026-12-15T00:00:00Z", source_kind: "member", link: null }] }, "Payload not known")],
  said: [L.claimsNote({ public_claims: [
      { series: "Yaogan", rested_on: "worked out", firmness: "guessed", posted_utc: "2026-12-15T00:00:00Z", source_kind: "member", link: "https://forum.example/t/1" },
      { series: "Gaofen", rested_on: "reported", firmness: "stated", posted_utc: "2026-12-16T00:00:00Z", source_kind: "watcher", link: null },
      { series: "Gaofen", rested_on: "announced", firmness: "stated", posted_utc: "2026-12-17T00:00:00Z", source_kind: "outlet", link: "javascript:x" }] }, fmt),
    L.claimsNote({ public_claims: [] }, fmt), L.claimsNote({}, fmt)],
  planes: [{ ll2: "a" }, { ll2: "b" }, { ll2: "c", kind: "Orbital" }, { ll2: "d" }, { ll2: "e" }, { ll2: "c", kind: "Suborbital rocket" }]
    .map((r) => L.planeNote(r, { planes: [
      { launch: "a", node_band: [205.71, 208.36], calibration: { vehicle: "LM-6A", count: 4 } },
      { launch: "b", node_band: [1, 2], node_kind: "LTDN", node_local: ["10:30", "10:33"], calibration: { vehicle: "*", count: 5 } }],
      planes_unread: { c: { state: "waiting", why: "no published NOTAMs or navigation warnings found for this launch yet" },
        d: { state: "unclear", why: "it is not tied" } } })),
  terms: Array.from({ length: 101 }, (_, i) => L.term(i / 100)),
  fresh: L.laneNotes(lanes({ tfr: { status: "ok", fetched_at: "2026-12-08T19:46:07Z" } }), now),
  failed: L.laneNotes(lanes({ tfr: { status: "failed", from_previous: true, fetched_at: "2026-12-07T19:46:07Z" },
    nms: { status: "waiting" }, orbit: { status: "ok", fetched_at: "2026-12-07T01:00:00Z" }, cordon: { status: "failed", fetched_at: null } }), now),
  oldReading: L.laneNotes({ generated_at: "2026-12-07T20:00:00Z", lanes: {} }, now),
  arcs: [
    L.lonArc([100, 112, 110, 177, -120, -52]),
    L.lonArc([-80, -120]),
    L.lonArc([170, -170]),
    L.lonArc([10]),
    L.lonArc([]),
  ],
}));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class LiveCard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps(LC)], capture_output=True,
                             text=True, encoding="utf-8", check=True)
        cls.r = json.loads(out.stdout)

    def test_links_from_other_sources_must_be_http(self):
        self.assertEqual(self.r["urls"], ["https://a.b/c", "HTTP://x.y", "https://ok.z", None, None, None, None, None, None, None])
        self.assertIsNone(self.r["cardBad"])
        self.assertEqual(self.r["cardNav"]["link"], {"href": "https://msi.nga.mil/NavWarnings", "label": "NGA's navigational warnings"})

    def test_nms_record_is_the_latest_revision_in_the_same_fir(self):
        self.assertEqual(self.r["rec"]["text"], "NEW TEXT")
        self.assertIsNone(self.r["none"])

    def test_area_card_says_window_altitude_issuer_and_text(self):
        c = self.r["cardFull"]
        self.assertEqual(c["title"], "NOTAM P6201/26 RJJJ")
        self.assertEqual(len(c["windows"]), 3)
        self.assertEqual(c["more"], 2)
        facts = dict(c["facts"])
        self.assertEqual(facts["Altitude"], "SFC to UNL")
        self.assertEqual(facts["Issued by"], "JP, FIR RJJJ")
        self.assertEqual(facts["Daily times (UTC)"], "2345/0316")
        self.assertEqual(facts["Shape"], "read from the notice's coordinates")
        self.assertEqual(c["text"], "NEW TEXT")
        bare = self.r["cardBare"]
        self.assertEqual(bare["text"], "")
        self.assertEqual(dict(bare["facts"])["Issued by"], "JP")
        nav = dict(self.r["cardNav"]["facts"])
        self.assertEqual((nav["Hazard"], nav["Where"], nav["Area"]), ("rocket launching", "NORTH ATLANTIC, VIRGINIA", "A"))

    def test_hover_names_the_shape(self):
        h = self.r["hover"]
        self.assertEqual(h[0], "P6201/26 RJJJ · NOTAM · opens <2026-12-11T23:45:00Z> (+4 more) · on the path of Long March 4B | X · click for details")
        self.assertEqual(h[1], "navarea-iv-1175-26 · rocket launching · opens <2026-12-08T17:00:00Z> · click for details")
        self.assertEqual(h[2], "Falcon 9 | NROL-53 · NET <2026-12-10T14:01:00Z> · click for the launch")
        self.assertEqual(h[3], "2 launches at this pad · click to list them")
        self.assertEqual(h[4], "")

    def test_earlier_launches_on_the_area(self):
        two, none, empty, _ = self.r["repeats"]
        self.assertEqual((two["areas"], two["n"], two["more"]), (["A1", "A2"], 3, 1))    # each launch once
        self.assertEqual([(d["id"], d["name"]) for d in two["launches"]],
                         [("gcat:3", "LM-6A · Yaogan 50-03"), ("gcat:2", "LM-6A · Yaogan 50-02")])
        self.assertIsNone(none)
        self.assertIsNone(empty)

    def test_orbit_plane(self):
        """The node, or a launch still waiting for its notices said plainly, with no "Unknown"."""
        self.assertEqual(self.r["planes"], [
            "Node (RAAN) about 205.7 to 208.4°, from the closure's opening and 4 past launches of this vehicle family from the site.",
            "LTDN about 10:30 to 10:33 local mean solar time, from the closure's opening and 5 past launches from the site.",
            "No published NOTAMs or navigation warnings found for this launch yet.", "Unclear: it is not tied.", None, None])

    def test_vehicle_call(self):
        one, two, none, empty, mixed, bare = self.r["vehicle"]
        self.assertEqual(one["text"], "If a launch flies, LM-6A is very likely (86% chance). The one earlier launch on this closure "
                         "area used LM-6A. The 86% is how often this rule was right when tested on past launches: 100 of 116 "
                         "(allowing for that number of cases, the true rate could be 79 to 92%). Confidence: low, because it rests on a single "
                         "earlier launch.")
        self.assertEqual((two["short"], two["made"]), ("LM-6A is almost certain (97% chance) if a launch flies", True))
        self.assertIn("All 3 earlier launches on this closure area", two["text"])
        self.assertEqual(none, {"made": False, "text": "Unknown: no earlier launch used this area.",
                                "short": "Unknown: no earlier launch used this area"})
        self.assertEqual(mixed["short"], "Unclear: earlier launches on this area flew different vehicles: LM-4B 1, LM-6A 1")
        self.assertEqual(bare["text"], "Unknown.")            # no reason in the data, so none is given
        self.assertIsNone(empty)
        self.assertEqual(self.r["repeats"][3]["areas"], ["A9"])    # a closure's row holds its repeats itself

    def test_site_note(self):
        named, unclear = self.r["sites"]
        self.assertEqual(named, {"short": "Jiuquan", "nm": 85, "text": "Jiuquan"})
        self.assertEqual(unclear["short"], "Unclear")
        self.assertIsNone(unclear["nm"])
        self.assertEqual(unclear["text"], "Unclear: its areas do not all fit a launch from one site. "
                         "A6508/26 ZLHW 137°, 85 NM from Jiuquan; A6511/26 ZWUQ 262°, 542 NM from Jiuquan.")

    def test_payload_call(self):
        many, one, why, known, none, claimed = self.r["calls"]
        self.assertTrue(many["made"])
        self.assertEqual(many["text"], "Yaogan is very likely (87% chance). All 3 earlier launches of this vehicle on this closure "
                         "area with a known payload carried Yaogan. The 87% is how often this rule was right when tested on past "
                         "launches: 53 of 61 (allowing for that number of cases, the true rate could be 76 to 94%). Confidence: moderate, "
                         "because two or more earlier launches agree.")
        ps = [i / 100 for i in range(101)]
        self.assertEqual(self.r["terms"], [term_for(p)["term"] for p in ps])    # the page and the kit say one term
        self.assertIn("The one earlier launch of this vehicle", one["text"])
        self.assertEqual(why, {"made": False, "text": "Unknown: no earlier launch used this area."})
        self.assertIsNone(known)                             # the payload is listed, so no reason is owed
        self.assertIsNone(none)
        self.assertEqual(claimed["text"], "Yaogan is likely (72% chance), from 1 unconfirmed public claim posted before lift-off; "
                         "no closure area gives a call. The 72% is how often a claim worked out or guessed was right when tested "
                         "on past launches: 18 of 25 (allowing for that number of cases, the true rate could be 51 to 88%). "
                         "Confidence: low, because the rate comes from forum thread titles.")

    def test_public_claims_all_listed_unconfirmed(self):
        said, empty, none = self.r["said"]
        self.assertTrue(said["differ"])
        self.assertEqual([x["text"] for x in said["lines"]], [
            "Yaogan: guessed, worked out; a forum member, posted <2026-12-15T00:00:00Z>. Unconfirmed.",
            "Gaofen: stated, reported by others; a launch watcher, posted <2026-12-16T00:00:00Z>. Unconfirmed.",
            "Gaofen: stated, says it was announced; a news outlet, posted <2026-12-17T00:00:00Z>. Unconfirmed."])
        self.assertEqual([x["href"] for x in said["lines"]], ["https://forum.example/t/1", None, None])   # http(s) only
        self.assertIsNone(empty)
        self.assertIsNone(none)

    def test_lane_notes(self):
        self.assertEqual(self.r["fresh"], {"lanes": [], "reading_h": 2, "old": False})
        got = {x["lane"]: (x["kind"], x["hours"]) for x in self.r["failed"]["lanes"]}
        self.assertEqual(got, {"tfr": ("failed", 26), "nms": ("waiting", None), "orbit": ("old", 45), "cordon": ("failed", None)})
        self.assertNotIn("compare", got)
        self.assertEqual((self.r["oldReading"]["reading_h"], self.r["oldReading"]["old"]), (26, True))

    def test_lon_arc_is_the_shortest_span(self):
        self.assertEqual(self.r["arcs"], [[100, 308], [-120, -80], [170, 190], [10, 10], None])


if __name__ == "__main__":
    unittest.main()
