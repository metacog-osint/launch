"""site_src/livecard.js (the Live tab's area card, hover label, stale-lane note, link guard and home-view span), run
in Node on made-up records. Skipped where Node is not installed."""
import json
import pathlib
import shutil
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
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
