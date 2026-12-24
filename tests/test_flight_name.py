"""A notice names a vehicle without its version and gives its flight number ("STARSHIP FLT-16" for a listing named
"Starship V3 | ... (Starship Flight 16)"). Texts and windows as filed in December 2026."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from launch import live, predictions, timing  # noqa: E402

SHIP = {"id": "ship16", "name": "Starship | Starlink Group 31-3 (Starship Flight 16)", "vehicle": "Starship V3",
        "mission": "Starlink Group 31-3 (Starship Flight 16)", "net": "2026-12-21T21:13:00Z", "net_precision": "Minute",
        "lat": 25.99677, "lon": -97.15799}
NEXT = {**SHIP, "id": "ship17", "name": "Starship | Flight 17", "mission": "Flight 17"}
BARE = {**SHIP, "id": "bare", "name": "Starship | Starlink Group 31-4", "mission": "Starlink Group 31-4"}


def area(text, start="2026-12-21T21:00:00Z", end="2026-12-22T00:35:00Z", ring=None):
    return {"id": "A2160/26 TTZP", "source": "faa-nms", "text": text, "windows": [{"start": start, "end": end}],
            "ring": ring or [[-61.0, 12.7], [-60.0, 12.7], [-60.0, 11.7], [-61.0, 12.7]]}


PIARCO = area("A DEBRIS RESPONSE AREA HAS BEEN DEFINED WITHIN THE PIARCO FIR DUE TO THE LAUNCH OF THE 'SPACE X STARSHIP "
              "FLIGHT 16' ROCKET.")
RTLS = area("ZHU AIRSPACE DCC STARSHIP FLT 16 STLK 31-3 STNR ALT RESERVATION REENTRY RTLS US5", "2026-12-21T19:23:00Z",
            "2026-12-21T22:29:00Z", [[-98.4, 27.2], [-97.7, 27.2], [-97.7, 26.6], [-98.4, 27.2]])


def one(rows, lid="ship16"):
    return next((r for r in rows if r["launch"] == lid), None)


class Names(unittest.TestCase):
    def test_version_left_out(self):
        pat = live.vehicle_pattern("Starship V3")
        for t, want in (("LAUNCH OF SPACEX STARSHIP FLT-16", True), ("STARSHIP V3", True), ("STARSHIP REENTRY)", True),
                        ("STARSHIP V2 LAUNCH", False), ("STARSHIPS", False)):
            self.assertEqual(bool(pat.search(t)), want, t)
        vulcan = live.vehicle_pattern("Vulcan VC4S")
        self.assertTrue(vulcan.search("VULCAN LAUNCH"))
        self.assertFalse(vulcan.search("VULCAN VC2S LAUNCH"))
        self.assertFalse(live.vehicle_pattern("Atlas V N22").search("ATLAS V 551"))

    def test_flight_number(self):
        for name, want in (("Starship | Starlink Group 31-3 (Starship Flight 16)", 16), ("KAIROS | Flight 3", 3),
                           ("Starship | Integrated Flight Test 6", 6), ("H3-30 | H3-30 Test Flight", None),
                           ("Atlas V 551 | ViaSat-3 F2", None), ("Ceres-2 | Demo Flight", None)):
            self.assertEqual(live.flight_number({"name": name}), want, name)

    def test_flight_named(self):
        for t in ("SPACEX STARSHIP FLT-16", "STARSHIP 'FLT- 16' ROCKET", "SPACE X STARSHIP FLIGHT 16 LAUNCH",
                  "STARSHIP FLT16", "STARSHIP FLT 16 STLK 31-3"):
            self.assertEqual(live.named_in(SHIP, t)[1], "flight", t)
            self.assertIsNone(live.other_flight(SHIP, t), t)
            self.assertTrue(live.other_flight(NEXT, t), t)
            self.assertIsNone(live.other_flight(BARE, t), t)
        self.assertEqual(live.named_in(SHIP, "STARSHIP. ALL FLT 160 AND BELOW")[1], "vehicle")
        self.assertTrue(live.other_flight(SHIP, "STARSHIP FLT-1"))
        self.assertIsNone(live.other_flight(SHIP, "STARSHIP FLT-15 AND STARSHIP FLT-16"))

    def test_group_number(self):
        self.assertTrue(any(p.search("DCC STLK 31-4 STNR") for p in live.designators(BARE)))


class Ties(unittest.TestCase):
    def test_tied_without_a_place(self):
        """The name says whose notice it is: the row stays at "time", and no place is read from it."""
        r = one(live.match([SHIP], [PIARCO], [], []))
        self.assertEqual((r["named"], r["named_by"], r["level"]), ("STARSHIP FLIGHT 16", "flight", "time"))
        self.assertTrue(predictions._notice_tie([r])["made"])

    def test_no_other_flight(self):
        """A second Starship in the same window, or alone once Flight 16 has flown, takes nothing from its notice."""
        rows = live.match([SHIP, NEXT], [PIARCO], [], [])
        self.assertEqual(one(rows)["named_by"], "flight")
        for ups in ([SHIP, NEXT], [NEXT]):
            r = one(live.match(ups, [PIARCO], [], []), "ship17")
            self.assertEqual((r["named"], r["level"]), (None, "time"))
            self.assertEqual(r["names_other"], "STARSHIP FLIGHT 16")
        near = area(PIARCO["text"], ring=[[-96.5, 26.0], [-96.0, 26.0], [-96.0, 25.5], [-96.5, 26.0]])
        self.assertEqual(one(live.match([NEXT], [near], [], []), "ship17")["level"], "time")
        self.assertEqual(one(live.match([SHIP], [near], [], []))["level"], "time and place")

    def test_a_return_gives_no_liftoff(self):
        """The return area of the 20 December attempt was open when Flight 16 flew on the 21st: it is named, and neither
        its window nor its opening is read for the liftoff."""
        far = {**RTLS, "ring": [[-108.0, 30.5], [-107.0, 30.5], [-107.0, 29.5], [-108.0, 30.5]],
               "expect": {"site": "Starbase", "median_min": 30, "q1_min": 20, "q3_min": 40, "launches": 9}}
        sites = {"Starbase": {"pad": [-97.157, 25.997]}}
        corridors = [{"pad": [-97.157, 25.997], "events": 50, "bands": [{"from": 85, "to": 110, "downrange_nm": [50, 900]}]}]
        rows = live.match([SHIP], [far], corridors, [])
        self.assertEqual((rows[0]["named_by"], rows[0]["level"], rows[0]["named_return"]), ("flight", "time", True))
        self.assertFalse(predictions._notice_tie(rows)["made"])
        self.assertFalse(predictions._liftoff(rows, [far], None)["made"])
        self.assertEqual(timing.settle([far], rows, [SHIP], sites), 1)
        self.assertIsNone(far["expect"])
        plain = {**far, "text": "STARSHIP FLT 16 LAUNCH", "expect": {"site": "Starbase", "median_min": 30}}
        rows = live.match([SHIP], [plain], corridors, [])
        self.assertNotIn("named_return", rows[0])
        self.assertEqual(timing.settle([plain], rows, [SHIP], sites), 0)

    def test_disposal_names_the_flight(self):
        late = area("TEMPORARY DANGER AREA DUE TO SPACE DEBRIS REENTRY OF SPACEX STARSHIP FLT-16", "2026-12-21T23:45:00Z",
                    "2026-12-22T03:16:00Z", [[-150.0, 18.0], [-149.0, 18.0], [-149.0, 17.0], [-150.0, 18.0]])
        got = live.disposal_named([late], [SHIP, NEXT])
        self.assertEqual(got[0]["launch"], "ship16")
        self.assertEqual(live.disposal_named([late], [NEXT]), {})


if __name__ == "__main__":
    unittest.main()
