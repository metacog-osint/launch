"""A closure with no listed launch: companion areas (nms.companions), far areas downrange and on the ascent line
(unlistedpath.downrange) and the estimate from precedent (unlistedpath.attach), on the Plesetsk closures of
22-27 Dec 2026 (Q4578/26 and Q4579/26 ULLL, E1093/26 USTV, E4713/26 YMMM, B6170/26 NZZO). Rings are the notices'
own, rounded."""
import json
import shutil
import subprocess
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from launch import nms, predictions, unlistedpath  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_nms import feat, icao  # noqa: E402

PAD = [40.575, 62.928]   # Plesetsk, the pad the Meridian-M and GLONASS launches of 2026 flew from (lon, lat)
Q4578 = [[46.5, 62.9], [49.3, 62.9], [49.3, 62.2], [46.5, 62.2], [46.5, 62.9]]
Q4579 = [[51.067, 62.2], [52.35, 61.983], [52.4, 62.5], [51.1, 62.6], [51.067, 62.2]]
E1093 = [[69.0, 58.0], [72.0, 58.0], [72.0, 59.3], [69.0, 59.3], [69.0, 58.0]]
E4713 = [[162.467, -55.2], [154.152, -50.004], [156.5, -49.0], [164.5, -54.0], [162.467, -55.2]]
B6170 = [[163.0, -54.274], [163.433, -54.5], [166.0, -53.0], [165.5, -52.6], [163.0, -54.274]]
A2461 = [[87.029, 20.791], [86.819, 20.276], [87.6, 20.0], [87.8, 20.6], [87.029, 20.791]]   # off Odisha
NOW = datetime(2026, 12, 22, 16, tzinfo=timezone.utc)


def daily(first: str, days: int, start: str = "21:00", hours: float = 12) -> list[dict]:
    t0 = datetime.fromisoformat(f"{first}T{start}:00+00:00")
    return [{"start": (t0 + timedelta(days=i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "end": (t0 + timedelta(days=i, hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")} for i in range(days)]


def area(key: str, ring: list, wins: list[dict]) -> dict:
    return {"key": key, "source": "nms", "ring": ring, "windows": wins}


def row() -> dict:
    return {"id": "unlisted:Q4578/26 ULLL", "site": "Plesetsk", "pad": PAD, "start": "2026-12-22T21:00:00Z",
            "long": "on the azimuth of a 63-degree orbit flown from this site (GCAT), within 1500 NM",
            "notices": [{"key": "Q4578/26 ULLL", "source": "nms"}, {"key": "Q4579/26 ULLL", "source": "nms"}]}


FLOWN = [{"lat": 62.93, "lon": 40.58, "inc": 64.8}, {"lat": 62.93, "lon": 40.58, "inc": 63.0},
         {"lat": 62.93, "lon": 40.58, "inc": 67.1}]


class Companion(unittest.TestCase):
    def test_same_schedule_as_a_kept_notice(self):
        """E1093/26 USTV: no launch words, near no past area; filed by Russia with Q4579's B), C) and D)."""
        kw = dict(b="2612222100", c="2612270900", d="DAILY 2100-0900", q="QRTCA", a="ULLL")
        q = icao(num="Q4579/26", fir="ULLL", e="AIRSPACE CLSD WI AREA: 621200N0510400E-615900N0522100E-"
                 "623000N0522400E-623600N0510600E-621200N0510400E.", **kw)
        e = icao(num="E1093/26", fir="USTV", e="AIRSPACE CLSD WI AREA: 580000N0690000E-580000N0720000E-"
                 "591800N0720000E-591800N0690000E-580000N0690000E.", **{**kw, "a": "USTV"})
        past = [(62.3, 51.7)]   # Q4579 recurs (recurring-area); E1093 lies near nothing
        res = nms.apply({}, [feat(q, "N1"), feat(e, "N2")], past, NOW, replace_all=True)["notices"]
        kept = {v["number"]: v for v in res.values()}
        self.assertEqual(kept["E1093/26"]["kept"], "companion")
        self.assertEqual(kept["E1093/26"]["companion"], ["Q4579/26 ULLL"])
        alone = nms.apply({}, [feat(e, "N2")], past, NOW, replace_all=True)["notices"]
        self.assertEqual(alone, {})
        other = icao(num="E1094/26", fir="USTV", e="AIRSPACE CLSD WI AREA: 580000N0690000E-580000N0720000E-"
                     "591800N0720000E-591800N0690000E-580000N0690000E.", **{**kw, "a": "USTV", "d": "DAILY 0300-0700"})
        res = nms.apply({}, [feat(q, "N1"), feat(other, "N3")], past, NOW, replace_all=True)["notices"]
        self.assertNotIn("E1094/26", {v["number"] for v in res.values()})


class Downrange(unittest.TestCase):
    def areas(self, **more):
        wins = daily("2026-12-22", 5)
        return [area("Q4578/26 ULLL", Q4578, wins), area("Q4579/26 ULLL", Q4579, wins),
                *[area(k, ring, w) for k, (ring, w) in more.items()]]

    def test_south_of_tasmania_and_tyumen_join(self):
        """A 63-degree track from Plesetsk crosses the Tasmanian area about 37 minutes after liftoff."""
        wins = daily("2026-12-22", 5)
        r = row()
        n = unlistedpath.downrange([r], self.areas(**{"E4713/26 YMMM": (E4713, wins), "B6170/26 NZZO": (B6170, wins),
                                                      "E1093/26 USTV": (E1093, wins)}), [], FLOWN, NOW)
        self.assertEqual(n, 3)
        got = {d["key"]: d for d in r["downrange"]}
        self.assertTrue(got["E1093/26 USTV"]["ascent"])
        self.assertGreater(got["E1093/26 USTV"]["along_nm"], 850)
        tas = got["E4713/26 YMMM"]
        self.assertFalse(tas["north"])
        self.assertTrue(30 <= tas["t_min"] <= 45, tas)
        self.assertTrue(62 <= tas["inc"] <= 65, tas)
        self.assertEqual(len(r["notices"]), 5)

    def test_short_or_early_areas_stay_out(self):
        """A 4-hour area in a 12-hour window covers too little of it; an area open two days before is another event's."""
        r = row()
        n = unlistedpath.downrange([r], self.areas(**{
            "A2461/26 VECF": (A2461, daily("2026-12-23", 2, "03:30", 4)),
            "E4799/26 YMMM": (E4713, daily("2026-12-20", 7))}), [], FLOWN, NOW)
        self.assertEqual(n, 0)
        self.assertNotIn("downrange", r)

    def test_an_area_named_for_another_launch_stays_out(self):
        """By a vehicle in its text, by its twin's text (the same window over the same ground), or as a listed launch's."""
        wins = daily("2026-12-22", 5)
        for text, twin, named, n in (("", None, None, 1), ("SPACE ROCKET LAUNCH VEGA-C VV31", None, None, 0),
                                     ("", "SPACE ROCKET LAUNCH VEGA-C VV31", None, 0), ("", None, {2: {}}, 0)):
            xs = self.areas(**{"E4713/26 YMMM": (E4713, wins)})
            xs[2]["text"] = text
            if twin:
                xs.append({**area("R0245/26 SCIZ", E4713, wins), "text": twin})
            self.assertEqual(unlistedpath.downrange([row()], xs, [], FLOWN, NOW, named), n, (text, twin, named))

    def test_held_or_placed_areas_stay(self):
        wins = daily("2026-12-22", 5)
        r = row()
        n = unlistedpath.downrange([r], self.areas(**{"E4713/26 YMMM": (E4713, wins)}),
                                   [{"area": "E4713/26 YMMM", "level": "time and place"}], FLOWN, NOW)
        self.assertEqual(n, 0)


def gcat(tag: str, t: str, inc: float, vehicle: str = "Soyuz-2.1b") -> dict:
    return {"id": f"gcat:{tag}", "status": "launched", "kind": "Orbital launch", "sources": ["gcat"], "pad": PAD,
            "time": t, "inc": inc, "vehicle": vehicle, "site": "Plesetsk",
            "path": {"pts": [PAD, [47.9, 62.67], [51.9, 62.3]]}}


class Estimate(unittest.TestCase):
    def setUp(self):
        wins = daily("2026-12-22", 5)
        self.areas = [area("Q4578/26 ULLL", Q4578, wins), area("Q4579/26 ULLL", Q4579, wins),
                      area("E4713/26 YMMM", E4713, wins), area("E1093/26 USTV", E1093, wins)]
        self.recs = [gcat("2026-071", "2026-04-03T12:00:00Z", 62.79), gcat("2026-194", "2026-08-24T12:00:00Z", 64.78),
                     gcat("2026-216", "2026-09-17T12:00:00Z", 64.73)]
        self.r = row()
        self.r["repeats"] = [{"launches": [{"id": d["id"]} for d in self.recs]}]
        unlistedpath.downrange([self.r], self.areas, [], FLOWN, NOW)

    def test_path_and_calls(self):
        n = unlistedpath.attach([self.r], self.recs, self.areas, {}, None)
        self.assertEqual(n, 1)
        est = self.r["estimate"]
        self.assertEqual(est["pad"], PAD)
        self.assertEqual(est["inclination"]["inc"], 64.73)
        self.assertEqual((est["inclination"]["lo"], est["inclination"]["hi"]), (62.79, 64.78))
        self.assertEqual(est["through"], ["Q4578/26 ULLL", "Q4579/26 ULLL", "E1093/26 USTV"])
        self.assertNotIn("E4713/26 YMMM", est["through"])   # debris far downrange: no ascent area
        self.assertTrue(85 <= est["azimuth"] <= 100, est["azimuth"])
        self.assertGreater(est["path"]["nm"], 850)
        self.assertNotIn("flown", self.r)
        self.assertFalse(self.r["call"]["payload_series"]["made"])

    def test_flown_and_frozen(self):
        self.recs.append(gcat("2026-260", "2026-12-23T03:10:00Z", 64.8))
        unlistedpath.attach([self.r], self.recs, self.areas, {}, None)
        self.assertEqual(self.r["flown"]["id"], "gcat:2026-260")
        snap = {"generated_at": "2026-12-22T16:00:00Z", "areas": self.areas, "unlisted": [self.r],
                "method_version": "launch-1.56"}
        e = predictions.capture_closures(snap, {})[0]
        self.assertEqual(e["notices"], ["E1093/26 USTV", "Q4578/26 ULLL", "Q4579/26 ULLL"])
        self.assertEqual(e["downrange"], ["E4713/26 YMMM"])
        self.assertEqual(e["readings"]["inclination"]["value"], 64.73)
        self.assertIn("azimuth", e["readings"])

    def test_no_precedent_no_estimate(self):
        self.r.pop("repeats")
        self.assertEqual(unlistedpath.attach([self.r], self.recs, self.areas, {}, None), 0)
        self.assertNotIn("estimate", self.r)


NODE = shutil.which("node")
CARD = r"""
const C = await import(%s);
const u = { id: "unlisted:Q", site: "Plesetsk", start: "2026-12-22T21:00:00Z",
  estimate: { pad: [40.575, 62.928], pad_basis: "b", azimuth: 92.8, through: ["Q4578/26 ULLL"],
    inclination: { inc: 64.73, lo: 62.79, hi: 64.78, n: 3, basis: "m" }, path: { nm: 1040, az: 92.8, basis: "p" } },
  downrange: [{ key: "E4713/26 YMMM", inc: 63, north: false, t_min: 36.8, nm: 0 },
              { key: "E1093/26 USTV", ascent: true, along_nm: 906, off_deg: 1.2 }] };
console.log(JSON.stringify({ shown: C.estimates([u, { ...u, flown: { id: "g" } }, { id: "x" }]).length,
  facts: C.estimateFacts(u), hover: C.hoverText({ kind: "unlisted", u }, (t) => t) }));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class Card(unittest.TestCase):
    def test_card_and_map(self):
        src = Path(__file__).resolve().parents[1] / "site_src" / "livecard.js"
        out = subprocess.run([NODE, "--input-type=module", "-e", CARD % json.dumps(src.as_uri())],
                             capture_output=True, encoding="utf-8", text=True, check=True).stdout
        got = json.loads(out)
        self.assertEqual(got["shown"], 1)   # a flown row and a row with no estimate are not drawn
        facts = dict(got["facts"])
        self.assertTrue(facts["Pad"].startswith("62.93°N 40.58°E"))
        self.assertIn("about 37 min after liftoff", facts["Far areas"])
        self.assertIn("906 NM from the pad", facts["Ascent areas joined"])
        self.assertIn("Plesetsk", got["hover"])


if __name__ == "__main__":
    unittest.main()
