"""The reviewed ASAT test list (history/asat_tests.json, launch/asat.py) and the History tab's ASAT facets
(site_src/facets.js, in Node)."""
import copy
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import asat  # noqa: E402
from launch import programs as P  # noqa: E402

DOC = json.loads((ROOT / asat.FILE).read_text(encoding="utf-8"))
NODE = shutil.which("node")
NUDOL_TAGS = {"2014-A49", "2015-A38", "2015-S79", "2016-S31", "2016-S67", "2018-S18", "2018-S83", "2019-S83", "2019-S84",
              "2020-S20", "2020-S47", "2021-S86"}


def row(tag, **kw):
    r = {"tag": tag, "system": "Nudol (14A042)", "trajectory": "direct ascent", "target": None, "hit": None,
         "debris": "no", "grade": "reported", "state": "Russia", "note": "", "sources": ["gcat"],
         "launch": {"date": "2015-04-22", "time": None, "vehicle_raw": "Nudol'", "flight": "LKI-2", "mission": None,
                    "country": "RU", "outcome": "failure", "kind": "missile", "category": "Test", "site": "Plesetsk",
                    "lon": 40.5, "lat": 62.9}}
    r.update(kw)
    return r


MINI = {"sources": {"gcat": {"publisher": "GCAT", "title": "launch list", "url": "https://planet4589.org/space/gcat/"}},
        "tests": [row("2015-A38"), row("1964-S98", system="Program 437 (Thor)", grade="confirmed", basis="acknowledged",
                                       launch={"date": "1964-02-14", "time": "1964-02-14T07:47:00Z",
                                               "vehicle_raw": "Thor DSV-2J", "flight": "AFP-437 Demo", "mission": None,
                                               "country": "US", "outcome": "success", "kind": "missile",
                                               "category": "Interceptor", "site": "Johnston I.", "lon": -169.52,
                                               "lat": 16.74})]}


class TheList(unittest.TestCase):
    def test_file_is_clean(self):
        self.assertEqual(asat.problems(DOC), [])

    def test_problems_found(self):
        bad = copy.deepcopy(MINI)
        bad["tests"][0].update(grade="maybe", debris="yes", sources=["nowhere"])
        bad["tests"][1].pop("basis")
        bad["tests"].append(dict(bad["tests"][0]))
        out = " | ".join(asat.problems(bad))
        for want in ("grade must be", "debris yes goes with", "every source", "on what basis", "listed twice"):
            self.assertIn(want, out)

    def test_every_nation_and_programme(self):
        tags = {r["tag"]: r for r in DOC["tests"]}
        self.assertTrue(NUDOL_TAGS <= {t for t, r in tags.items() if r["system"] == "Nudol (14A042)"})
        self.assertEqual({r["state"] for r in DOC["tests"]}, {"United States", "USSR", "Russia", "China", "India"})
        systems = {r["system"] for r in DOC["tests"]}
        for s in ("Bold Orion", "Program 437 (Thor)", "ASM-135", "Burnt Frost (SM-3)", "IS (Istrebitel Sputnikov)",
                  "SC-19", "DN-2", "DN-3 (possible)", "PDV Mk II (Mission Shakti)"):
            self.assertIn(s, systems)
        # The destructive tests named in the sources, each confirmed with its target and debris.
        for tag, cospar in (("2021-S86", "1982-092A"), ("2007-S01", "1999-025A"), ("2008-S10", "2006-057A"),
                            ("1985-S118", "1979-017A"), ("2019-S14", "2019-006A")):
            r = tags[tag]
            self.assertEqual((r["grade"], r["debris"], r["target"]["cospar"]), ("confirmed", "yes", cospar), tag)
        # No Nudol flight after 15 Nov 2021: the charted 2025 "possible Nudol ASAT" is not a test on the list.
        self.assertFalse([t for t in tags if t >= "2022" and tags[t]["system"].startswith("Nudol")])

    def test_confirmed_says_why_and_reported_does_not_claim_it(self):
        for r in DOC["tests"]:
            if r["grade"] == "confirmed":
                self.assertTrue(r.get("basis"), r["tag"])
            else:
                self.assertNotIn("basis", r, r["tag"])


class Attach(unittest.TestCase):
    def test_marks_records_and_adds_older_tests(self):
        rec = {"id": "gcat:2015-A38", "gcat": "2015-A38", "status": "launched", "sources": ["gcat"],
               "programmes": [P.ASAT_NAMED, "Test flight"]}
        other = {"id": "gcat:2015-001", "gcat": "2015-001", "status": "launched", "sources": ["gcat"], "programmes": []}
        out = asat.attach([rec, other], MINI)
        self.assertEqual(rec["programmes"], ["Test flight", "Nudol (14A042)", P.ASAT_REPORTED])
        self.assertEqual((rec["sources"], rec["asat"]["grade"]), (["gcat", "asat"], "reported"))
        self.assertNotIn("asat", other)
        self.assertEqual(out["on_records"], 1)
        (own,) = out["records"]
        self.assertEqual((own["id"], own["kind"], own["actor"], own["site"], own["pad"]),
                         ("asat:1964-S98", P.MISSILE, "US", "Johnston I.", [-169.52, 16.74]))
        self.assertEqual((own["programmes"], own["sources"], own["time"]),
                         (["Program 437 (Thor)", P.ASAT_CONFIRMED], ["gcat", "asat"], "1964-02-14T07:47:00Z"))
        self.assertEqual(asat.attach([], None), None)

    def test_named_is_not_a_grade(self):
        self.assertEqual(P.programmes("Nudol ASAT")[0], [P.ASAT_NAMED])
        self.assertNotIn("ASAT test (possible)", P.MTYPE_OF)


@unittest.skipUnless(NODE, "node not installed")
class Facets(unittest.TestCase):
    def test_asat_facets(self):
        script = """
import * as F from %s;
const a = { grade: "confirmed", system: "Nudol (14A042)", trajectory: "direct ascent", state: "Russia", hit: "yes",
  target: { name: "Kosmos 1408", cospar: "1982-092A" }, debris: "yes", debris_pieces: 1807, sources: ["swf", "x"] };
const srcs = { swf: { publisher: "Secure World Foundation" } };
const r = { asat: a }, none = {};
console.log(JSON.stringify([F.asatGrade(r), F.asatSystem(r), F.asatDebris(r), F.asatTargets(r), F.asatState(r),
  F.asatSources(r, srcs), F.asatGrade(none), F.asatSources(none, srcs), F.asatLine(a)]));
""" % json.dumps((ROOT / "site_src" / "facets.js").as_uri())
        out = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True, check=True)
        got = json.loads(out.stdout)
        self.assertEqual(got[:8], [["Confirmed"], ["Nudol (14A042)"], ["Left catalogued debris"],
                                   ["Kosmos 1408 (1982-092A)"], ["Russia"], [["Secure World Foundation", "x"]][0], [], []])
        self.assertIn("1,807 catalogued debris pieces", got[8])


if __name__ == "__main__":
    unittest.main()
