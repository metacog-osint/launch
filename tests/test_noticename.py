"""A notice that names a vehicle is never tied to a launch of another vehicle (launch/noticename.py, launch-1.66), on the
notices of Vega-C flight VV31 as they stood on 23 Dec 2026."""
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from launch import live, noticename as N  # noqa: E402

CHILE = "ZONE ...D... ACT DUE TO SPACE ROCKET LAUNCH VEGA-C VV31 FM CENTRE SPATIAL GUYANAIS."
W1 = {"start": "2026-12-26T10:43:00Z", "end": "2026-12-26T11:59:00Z"}
W2 = {"start": "2026-12-26T12:33:00Z", "end": "2026-12-26T13:49:00Z"}
V2 = {"start": "2026-12-28T12:33:00Z", "end": "2026-12-28T13:49:00Z"}
STRIP = [[-112.667, -33.667], [-111.9, -34.467], [-150.2, -48.733], [-150.517, -47.817], [-112.667, -33.667]]
R0245 = {"id": "R0245/26 SCIZ", "source": "faa-nms", "text": CHILE, "windows": [W2, V2],
         "ring": [[-112.66667, -33.66667], [-111.9, -34.46667], [-131.0, -40.58333], [-131.0, -40.7], [-112.66667, -33.66667]]}
H3753 = {"key": "hydropac-3753-26", "source": "cordon-navwarn", "ring": STRIP, "windows": [W1, W2]}
H3743 = {"key": "hydropac-3743-26", "source": "cordon-navwarn", "ring": STRIP,
         "windows": [{"start": W1["start"], "end": W2["end"]}]}
B6141 = {"id": "B6141/26 NZZO", "source": "faa-nms", "text": "TEMPO DANGER AREA NZD023 ACTIVITY: SPACE DEBRIS RETURN",
         "ring": [[-131.0, -42.83333], [-131.0, -44.16667], [-150.2, -48.73333], [-150.51667, -47.81667], [-131.0, -42.83333]],
         "windows": [{"start": "2026-12-26T10:40:00Z", "end": "2026-12-26T12:00:00Z"}]}
OTHER = {"key": "hydropac-3783-26", "source": "cordon-navwarn", "windows": [{"start": "2026-12-26T05:15:00Z", "end": "2026-12-26T15:00:00Z"}],
         "ring": [[-164.6, -32.5], [-160.25, -31.1], [-159.8, -32.1], [-164.2, -33.5], [-164.6, -32.5]]}
LM4B = {"id": "lm4b", "name": "Long March 4B | Unknown Payload", "vehicle": "Long March 4B", "mission": "Unknown Payload",
        "net": "2026-12-26T11:40:00Z", "net_precision": "Hour", "lat": 40.960482, "lon": 100.298059}
VEGA = {"id": "iride", "name": "Vega-C | IRIDE 1", "vehicle": "Vega-C", "mission": "IRIDE 1",
        "net": "2026-12-28T09:44:25Z", "net_precision": "Second", "lat": 5.236, "lon": -52.775}


class Names(unittest.TestCase):
    def test_vehicles_read_from_a_text(self):
        self.assertEqual(N.vehicles(CHILE), {"Vega": "VEGA-C"})
        self.assertEqual(N.vehicles("SPACE DEBRIS REENTRY OF VEGAC VV31"), {"Vega": "VEGAC"})
        self.assertEqual(N.vehicles("RE-ENTRY OF CZ-2F ROCKET BODY"), {"LM-2F": "CZ-2F"})
        self.assertEqual(list(N.vehicles("SPACEX STARSHIP FLT-16")), ["Starship"])   # the vehicle, not its maker
        self.assertEqual(N.vehicles("ACTIVATION OF DELTA AND ALPHA AREAS, CHARACTERISTICS AS BELOW"), {})

    def test_other_vehicle(self):
        self.assertEqual(N.other_vehicle("Long March 4B", CHILE), "VEGA-C")
        for own, text in (("Vega-C", CHILE), ("Ariane 62", "LAUNCH OF ROCKET ARIANE6"), ("Falcon 9 Block 5", "SPACEX NROL-136"),
                          ("Starship V3", "SPACEX STARSHIP FLT-16"), ("Long March 2F/G", "CZ-2F"), ("Long March 2C", "CZ-2"),
                          ("Unknown", CHILE), (None, CHILE), ("Long March 4B", "ROCKET LAUNCHING"),
                          ("Launch Vehicle Mark-3 (GSLV Mk III)", "GSLV MK III LAUNCH"), ("PSLV XL", "SPACE LAUNCH PSLV-C63")):
            self.assertIsNone(N.other_vehicle(own, text), (own, text))
        self.assertEqual(N.other_vehicle("Long March 4C", "CZ-4B"), "CZ-4B")
        self.assertEqual(N.other_vehicle("Falcon 9 Block 5", "SPACEX STARSHIP FLT-16"), "STARSHIP")
        self.assertEqual(N.other_vehicle("Angara 1.2", "ROCKET LAB BLIZZARD LAUNCH"), "ROCKET LAB")

    def test_twins_take_the_text(self):
        """The whole strip in NGA's warning, its earlier issue with one merged window, and New Zealand's part of it."""
        got = N.texts([R0245, H3753, H3743, B6141, OTHER])
        self.assertEqual([bool(N.vehicles(t)) for t, _ in got], [True, True, True, True, False])
        self.assertEqual(got[1][1], "R0245/26 SCIZ")
        self.assertIsNone(got[0][1])

    def test_same_place_at_another_time_is_no_twin(self):
        later = {**H3753, "windows": [{"start": "2026-12-26T18:00:00Z", "end": "2026-12-26T19:16:00Z"}]}
        self.assertEqual(N.texts([R0245, later])[1], ("", None))


class Matching(unittest.TestCase):
    def test_the_long_march_gets_none_of_them(self):
        with_place = live.on_track
        try:   # placed for the test: the rule must win over the ground track
            live.on_track = lambda u, net, mine, *a, **k: mine
            rows = live.match([LM4B, VEGA], [R0245, H3753, B6141, OTHER], [], [])
        finally:
            live.on_track = with_place
        by = {r["area"]: r for r in rows if r["launch"] == "lm4b"}
        self.assertEqual(by["R0245/26 SCIZ"]["names_other"], "VEGA-C")
        self.assertIn("names another vehicle (VEGA-C)", by["R0245/26 SCIZ"]["place_basis"])
        self.assertIn("R0245/26 SCIZ, with the same window", by["hydropac-3753-26"]["place_basis"])
        self.assertEqual({r["level"] for r in by.values()}, {"time"})
        self.assertFalse(any(r.get("named") for r in by.values()))

    def test_disposal_area_names_its_launch(self):
        areas = [R0245, H3753, OTHER]
        d = live.disposal_named(areas, [LM4B, VEGA])
        self.assertEqual((d[0]["launch"], d[0]["after_min"]), ("iride", 169))
        self.assertNotIn(2, d)
        # Two Vega launches that month: the name alone does not say which.
        self.assertEqual(live.disposal_named(areas, [VEGA, {**VEGA, "id": "v2", "net_precision": "Month"}]), {})
        out = [{**a} for a in areas]
        live.disposal(out, [], [], [(5.2, -52.8), (40.96, 100.3)], d)
        self.assertEqual(out[0]["disposal"]["by"], "named")

    def test_stored_closures(self):
        c = [{"id": f"{u}|{a}", "ll2": u, "area": a, "ring": x["ring"], "windows": [[w["start"], w["end"]] for w in x["windows"]]}
             for u in ("lm4b", "iride") for a, x in (("R0245/26 SCIZ", R0245), ("hydropac-3753-26", H3753), ("hydropac-3783-26", OTHER))]
        bad = N.misnamed(c, [{**R0245, "key": R0245["id"]}], [LM4B, VEGA], live.designators)
        self.assertEqual(set(bad), {"lm4b|R0245/26 SCIZ", "lm4b|hydropac-3753-26"})


@unittest.skipUnless(shutil.which("node"), "node not installed")
class Card(unittest.TestCase):
    def test_words(self):
        js = ('import * as C from "./site_src/livecard.js"; console.log(C.disposalText('
              '{by:"named",name:"Vega-C | IRIDE 1",nm:4500,after_min:169,via:"R0245/26 SCIZ"}));')
        r = subprocess.run(["node", "--input-type=module", "-e", js], cwd=Path(__file__).resolve().parents[1],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertIn("R0245/26 SCIZ, with the same window over the same area, names Vega-C | IRIDE 1", r.stdout, r.stderr)


if __name__ == "__main__":
    unittest.main()
