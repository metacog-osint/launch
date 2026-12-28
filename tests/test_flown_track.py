"""Predicted and flown (site_src/flown.js, run in Node; launch/predictions.py score rows): the predicted path as it
was read, the flown orbit's ground track, and the errors on the card quoted from scores.json."""
import json
import pathlib
import shutil
import subprocess
import unittest
from datetime import datetime, timezone

from launch import catalog, nodetime, predictions as pr

ROOT = pathlib.Path(__file__).resolve().parents[1]
FL = (ROOT / "site_src" / "flown.js").as_uri()
NODE = shutil.which("node")
TAIYUAN = [111.5802, 38.8583]
LIFTOFF = "2026-12-18T17:12:00Z"


def run(script: str) -> dict:
    r = subprocess.run([NODE, "--input-type=module", "-e", f"const F = await import({json.dumps(FL)});\n" + script],
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    if r.returncode:
        raise AssertionError(r.stderr)
    return json.loads(r.stdout)


class ScoreRows(unittest.TestCase):
    """What the map draws comes from the score rows: the path row keeps the line as read, the launch what flew."""

    def test_path_row_keeps_its_line(self):
        x = {"made": True, "value": 252.4, "at": [107.176, 37.85], "az": 255.1, "nm": 216, "predicted_at": "t",
             "method": "launch-1.16"}
        row = pr.score_row("path", x, {"inclination": (142.0, "GCAT")}, {"pad": TAIYUAN})
        self.assertEqual(row["line"], {"pad": TAIYUAN, "az": 255.1, "nm": 216, "at": [107.176, 37.85]})
        self.assertEqual((row["actual"], row["error"], row["verdict"]), (266.5, 14.1, "miss"))   # as scores.json has it
        self.assertNotIn("line", pr.score_row("path", x, {}))   # no pad, no line
        self.assertNotIn("line", pr.score_row("path", {"made": False}, {}, {"pad": TAIYUAN}))

    def test_flown_orbit(self):
        self.assertEqual(pr.flown_orbit({}), {})
        self.assertEqual(pr.flown_orbit({"inclination": (97.5, "GCAT"), "node": (12.25, "first element set"),
                                         "branch": "south"}),
                         {"inc": 97.5, "inc_source": "GCAT", "node": 12.25, "branch": "south"})
        self.assertEqual(pr.flown_orbit({"inclination": (42.0, "first element set"), "branch": None}),
                         {"inc": 42.0, "inc_source": "first element set"})


@unittest.skipUnless(NODE, "Node is not installed")
class FlownJs(unittest.TestCase):
    def test_same_angles_as_the_python(self):
        out = run("""console.log(JSON.stringify({ g: F.gmstDeg("2026-12-18T17:12:00Z"),
          h: [F.groundHeading(14.8, 187.8, 400), F.groundHeading(0, 0, 400), F.groundHeading(10, 90, 400)] }));""")
        t = datetime(2026, 12, 18, 17, 12, tzinfo=timezone.utc)
        self.assertAlmostEqual(out["g"], nodetime.gmst_deg(t), places=4)
        for got, args in zip(out["h"], [(14.8, 187.8), (0.0, 0.0), (10.0, 90.0)]):
            self.assertAlmostEqual(got, catalog.ground_heading(*args), places=4)

    def test_predicted_line(self):
        out = run("""
const plain = F.predictedLine({ pad: [-120.611, 34.632], az: 155.1, nm: 1500, at: [-110.155, 11.532] });
const bent = F.predictedLine({ pad: [111.5802, 38.8583], az: 180, nm: 800, at: [110, 36] });
console.log(JSON.stringify({ plain: [plain[0], plain[plain.length - 1]], bent: bent.map((p) => F.distNm(p, [110, 36])),
  end: F.distNm(bent[0], bent[bent.length - 1]), none: [F.predictedLine(null), F.predictedLine({ pad: [0, 0], az: 90, nm: 0 })] }));""")
        self.assertEqual(out["plain"][0], [-120.611, 34.632])
        self.assertLess(abs(out["plain"][1][0] + 110.155) + abs(out["plain"][1][1] - 11.532), 0.05)  # one great circle to `at`
        self.assertLess(min(out["bent"]), 1)   # a path that turned goes through its last turn
        self.assertAlmostEqual(out["end"], 800, delta=60)
        self.assertEqual(out["none"], [None, None])

    def test_flown_track_from_the_plane_and_from_the_pad(self):
        # A plane built to lie over the pad at liftoff starts there; moved 5 degrees of node, it starts 5 degrees east.
        out = run("""
const pad = [-80.577, 28.562], t = "2026-12-04T03:00:00Z", inc = 53.5;
const i = inc * Math.PI / 180, u0 = Math.asin(Math.sin(pad[1] * Math.PI / 180) / Math.sin(i));
const along = Math.atan2(Math.cos(i) * Math.sin(u0), Math.cos(u0)) * 180 / Math.PI;
const node = pad[0] + F.gmstDeg(t) - along;
const on = F.flownTrack(pad, { inc, node, branch: "north" }, t, { orbit: "LEO", nm: 1000 });
const off = F.flownTrack(pad, { inc, node: node + 5, branch: "north" }, t, { orbit: "LEO", nm: 1000 });
const bare = F.flownTrack(pad, { inc }, t, { orbit: "LEO", nm: 1000, near: 41 });
const south = F.flownTrack([-120.611, 34.632], { inc: 97.5 }, t, { orbit: "SSO / polar", nm: 1500, near: 190 });
const beyond = F.flownTrack([111.5802, 38.8583], { inc: 142, branch: "north" }, t, { nm: 216 });
const h = (c) => { const [a, b] = [c[0], c[2]]; return (Math.atan2(b[0] - a[0], b[1] - a[1]) * 180 / Math.PI + 360) % 360; };
console.log(JSON.stringify({ on: [on.from, on.offNm, on.coords[0]], off: off.coords[0], bare: [bare.from, bare.offNm, h(bare.coords)],
  south: [south.north, south.coords[south.coords.length - 1][1]], beyond: [beyond.coords[0], beyond.offNm],
  none: [F.flownTrack(pad, {}, t), F.flownTrack(null, { inc }, t)], far: F.distNm(pad, on.coords[on.coords.length - 1]) }));""")
        self.assertEqual(out["on"][0], "plane")
        self.assertLessEqual(out["on"][1], 1)
        self.assertAlmostEqual(out["off"][0] - out["on"][2][0], 5, delta=0.01)
        self.assertEqual(out["bare"][:2], ["pad", 0])
        self.assertTrue(0 < out["bare"][2] < 90)        # north-east from Florida, the branch nearer the prediction
        self.assertEqual(out["south"][0], False)
        self.assertLess(out["south"][1], 34.632 - 15)   # south-going from Vandenberg
        self.assertAlmostEqual(out["beyond"][0][1], 38.0, delta=0.05)   # 142 deg turns back at 38 N: starts there
        self.assertLess(out["beyond"][1], 70)
        self.assertEqual(out["none"], [None, None])
        self.assertGreater(out["far"], 1000)            # drawn at least as far as the predicted path

    def test_offset_words(self):
        # Yaogan 50-05 (18 Dec 2026): GCAT 142 deg, node 205.9 at liftoff, beyond Taiyuan's latitude; its plane
        # turned back far east of the pad. A plane near the pad says nothing more.
        out = run("""
const far = F.flownTrack([111.5802, 38.8583], { inc: 142, node: 205.9 }, "2026-12-18T17:12:00Z", { nm: 216, near: 252.4 });
const L = (fl) => ({ time: "2026-12-18T17:12:00Z", flown: { inc: 142, node: fl }, rows: [{ key: "path", predicted: 252.4,
  actual: 266.5, actual_source: "GCAT", error: 14.1, verdict: "miss", line: { pad: [111.5802, 38.8583], az: 255.1, nm: 216, at: [107.176, 37.85] } }] });
console.log(JSON.stringify({ far: [far.offNm, far.east, far.beyond], words: F.offWords(far), lines: F.compare(L(205.9)).lines,
  west: F.offWords({ offNm: 120, east: false, beyond: false }) }));""")
        self.assertGreater(out["far"][0], 800)
        self.assertEqual(out["far"][1:], [True, True])
        self.assertTrue(out["words"].startswith("At liftoff this orbit turned back "))
        self.assertIn("NM east of the pad, short of the pad's latitude", out["words"])
        self.assertEqual(out["lines"][-1], out["words"])
        self.assertEqual(out["west"], "At liftoff this plane crossed the pad's latitude 120 NM west of the pad: the vehicle "
                                      "reaches its orbit later, as the Earth turns under the plane.")

    def test_card_quotes_the_scores(self):
        L = {"id": "ll2:y", "record": "gcat:2026-288", "time": LIFTOFF, "flown": {"inc": 142.0, "inc_source": "GCAT"},
             "rows": [
                 {"key": "inclination", "predicted": 141.9, "range": [141.0, 142.8], "actual": 142.0,
                  "actual_source": "GCAT", "error": 0.1, "verdict": "hit"},
                 {"key": "path", "predicted": 252.4, "actual": 266.5, "actual_source": "GCAT", "error": 14.1,
                  "verdict": "miss", "line": {"pad": TAIYUAN, "az": 255.1, "nm": 216, "at": [107.176, 37.85]}}]}
        not_made = {"id": "ll2:z", "record": "gcat:z", "rows": [{"key": "path", "verdict": "not made"},
                                                                {"key": "inclination", "verdict": "not made"}]}
        open_ = {"id": "ll2:o", "record": "ll2:o", "rows": [
            {"key": "path", "predicted": 116.7, "actual": None, "verdict": "open",
             "line": {"pad": [-97.157, 25.997], "az": 116.7, "nm": 1500, "at": [-80, 20]}}]}
        out = run(f"""
const S = {{ launches: [{json.dumps(L)}, {json.dumps(not_made)}, {json.dumps(open_)}] }};
const c = F.compare(F.scoreFor(S, "gcat:2026-288"), {{ orbit: "LEO" }}), o = F.compare(F.scoreFor(S, "ll2:o"));
console.log(JSON.stringify({{ lines: c.lines, k: F.features(c).features.map((f) => f.properties.k),
  not: F.compare(F.scoreFor(S, "gcat:z")), missing: F.scoreFor(S, "nope"), open: o.lines, openK: F.features(o).features.map((f) => f.properties.k) }}));""")
        self.assertEqual(out["lines"][0], "Heading at the path's end: predicted 252.4°, flown 266.5° (GCAT), off by "
                                          "+14.1°: a miss (a hit is within 5°).")
        self.assertEqual(out["lines"][1], "Inclination: predicted 141.9° (141° to 142.8°), flown 142° (GCAT), off by "
                                          "+0.1°: a hit.")
        self.assertIn("drawn from the pad", out["lines"][2])
        self.assertEqual(out["k"], ["pred", "flown"])
        self.assertIsNone(out["not"])
        self.assertIsNone(out["missing"])
        self.assertEqual(out["open"], ["Heading at the path's end: predicted 116.7°; what flew is not known yet."])
        self.assertEqual(out["openK"], ["pred"])


if __name__ == "__main__":
    unittest.main()
