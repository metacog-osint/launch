"""Two readings of a notice's own words (launch/noticename.py): a far area whose words name no space activity, or a reentry
nobody controls, is not placed by the ground track; a notice naming its launch place ties to the one listed launch from
there. Texts and areas as filed in December 2026."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from launch import live, noticename as N  # noqa: E402

PAD = {"lat": -39.262, "lon": 177.865}   # Mahia
ELECTRON = {"id": "loxsat", "name": "Electron | LOXSAT 1", "vehicle": "Electron", "mission": "LOXSAT 1",
            "net": "2026-12-23T05:16:00Z", "net_precision": "Minute", **PAD}
STAGE = {"id": "B6149/26 NZZO", "source": "faa-nms", "text": "TEMPO DANGER AREA NZD033 ACTIVITY: SPACE DEBRIS RETURN",
         "windows": [{"start": "2026-12-23T01:15:00Z", "end": "2026-12-23T06:20:00Z"}],
         "ring": [[-158.25, -41.0], [-158.3, -42.0], [-163.1, -41.8], [-163.0, -40.8], [-158.25, -41.0]]}
ODISHA = {"id": "A2461/26 VECF", "source": "faa-nms", "text": "AERIAL ACT INPR WI AREA BOUNDED BY COORD: NO OVERFLYING",
          "windows": [{"start": "2026-12-23T03:30:00Z", "end": "2026-12-23T07:30:00Z"}],
          "ring": [[87.02944, 20.79139], [86.81861, 20.27639], [87.31389, 19.00667], [88.205, 19.345], [87.63583, 20.58694],
                   [87.02944, 20.79139]]}
FLOWN = [{**PAD, "inc": 43.0}] * 6 + [{**PAD, "inc": 45.0}] * 6

STARBASE = {"lat": 25.99677, "lon": -97.15799}
SHIP = {"id": "ship16", "name": "Starship | Starship Flight 16", "vehicle": "Starship V3", "mission": "Starship Flight 16",
        "net": "2026-12-21T21:10:00Z", "net_precision": "Minute", **STARBASE}
CUBA = {"id": "A4607/26 MUFH", "source": "faa-nms", "text": "DANGER ZONE NOTICE DUE TO SPACE LAUNCH FROM BOCA CHICA IN THE\n  AREAS",
        "windows": [{"start": f"2026-12-{d}T21:00:00Z", "end": f"2026-12-{d}T22:55:00Z"} for d in (20, 21, 22)],
        "ring": [[-86.0, 21.3], [-86.0, 22.3], [-83.0, 21.4], [-78.7, 20.0], [-82.0, 20.0], [-86.0, 21.3]]}


class Words(unittest.TestCase):
    def test_not_downrange(self):
        def why(t, **k):
            return N.not_downrange({"source": "faa-nms", "text": t, **k})
        for t in ("TEMPORARY RESTRICTED AREA ACTIVATED AREA BOUNDED BY: 483752N 0483955E",
                  "REF AIP CHINA ZWWW-3P-5, THE RESTRICTION AREA ACTIVE, AIRCRAFT FLYING INTO THE AREA IS FORBIDDEN.",
                  "AIRSPACE CLOSED WI THE FLW AREA", ODISHA["text"]):
            self.assertIn("no space activity", why(t) or "", t)
        self.assertIn("nobody controls", why("POTENTIAL HAZARD MAY OCCUR DUE TO RE-ENTRY OF SPACE DEBRIS. CHECK WWW.EUSST.EU"))
        for t in ("SPACE DEBRIS RETURN OF SPACEX TH-4", "THE RUSSIAN FEDERATION PLANS TO CONDUCT ROCKET FIRINGS",
                  "CHINESE AEROSPACE FLIGHT ACTIVITIES WILL TAKE PLACE", "SPACE VEHICLE RE-ENTRY AND SPLASHDOWN ACTIVITY",
                  "THE RUSSIAN FEDERATION PLANS TO LAUNCH MISSILE IN THE SPACE", "DCC STARSHIP FLT 16 STNR ALT RESERVATION", ""):
            self.assertIsNone(why(t), t)
        self.assertIsNone(why("AREA A", hazard="space debris"))                      # an NGA warning says its hazard
        self.assertIsNone(N.not_downrange(ODISHA, "ROCKET LAUNCH VEGA-C VV31"))      # its twin names a launch

    def test_launch_place(self):
        for t, p in ((CUBA["text"], "BOCA CHICA"), ("PSLV-C40 ROCKET LAUNCH FM SHAR RANGE, SRIHARIKOTA", "SHAR"),
                     ("LAUNCHING OF PSLV-C34 ROCKET FROM SHAR", "SHAR"), ("SPACE LAUNCH PSLV-C63 FM SATISH DHAWAN SPACE CENTRE", "SATISH DHAWAN"),
                     ("KSLV-II LAUNCH FM NARO SPACE CENTER", "NARO SPACE CENTER"),
                     ("ARIANE6 VA272 ROCKET LAUNCH FM FRENCH GUIANA WILL TAKE PLACE", "FRENCH GUIANA")):
            self.assertEqual((N.launch_place(t) or [None])[0], p, t)
        for t in ("ROCKET LAUNCH FROM RUSSIA WILL TAKE PLACE", "TEMPO DANGER AREA NZD031 (MAHIA EAST CAPE)", "BOCA CHICA BEACH CLOSED", None):
            self.assertIsNone(N.launch_place(t), t)


class FarAreas(unittest.TestCase):
    def rows(self, *areas):
        return {r["area"]: r for r in live.match([ELECTRON], list(areas), [], [], FLOWN)}

    def test_a_range_closure_is_not_placed_by_the_track(self):
        r = self.rows(STAGE, ODISHA)["A2461/26 VECF"]
        self.assertEqual((r["level"], r["track"]), ("time", None))
        self.assertIn("its notice names no space activity, so it is not placed", r["place_basis"])
        self.assertEqual(self.rows(STAGE, ODISHA)["B6149/26 NZZO"]["level"], "time and place")

    def test_the_same_area_said_to_be_debris_is(self):
        r = self.rows(STAGE, {**ODISHA, "text": "SPACE DEBRIS RETURN"})["A2461/26 VECF"]
        self.assertEqual(r["level"], "time and place")
        self.assertIsNotNone(r["track"])

    def test_within_place_distance_the_words_are_not_asked(self):
        """Russia's and China's notices for their own drop zones say nothing of what they are for (Q2996/26 ULLL)."""
        near = {**ODISHA, "id": "near", "ring": [[-165.0, -42.5], [-160.0, -42.5], [-160.0, -41.0], [-165.0, -41.0], [-165.0, -42.5]]}
        self.assertEqual(self.rows(STAGE, near)["near"]["level"], "time and place")


class NamedPlace(unittest.TestCase):
    def row(self, up, areas=(CUBA,), lid="ship16"):
        return next((r for r in live.match(up, list(areas), [], [], [{**STARBASE, "inc": 26.5}] * 6)
                     if r["launch"] == lid and r["area"] == CUBA["id"]), None)

    def test_ties_to_the_one_launch_from_there(self):
        r = self.row([SHIP])
        self.assertEqual((r["level"], r["named_place"], r["track"]), ("time and place", "BOCA CHICA", None))
        cape = {**SHIP, "id": "cape", "name": "Falcon 9 | X", "vehicle": "Falcon 9", "lat": 28.5, "lon": -80.6}
        self.assertEqual(self.row([SHIP, cape])["level"], "time and place")           # another site's launch says nothing
        self.assertNotIn("named_place", self.row([SHIP, cape], lid="cape"))

    def test_two_launches_from_there_tie_neither(self):
        second = {**SHIP, "id": "ship17", "net": "2026-12-22T21:30:00Z"}
        self.assertNotIn("named_place", self.row([SHIP, second]))
        self.assertNotIn("named_place", self.row([SHIP, {**second, "net_precision": "Day"}]))

    def test_does_not_choose_the_orbit(self):
        """The Cuban area's middle lies off the ship's heading: where another area is placed, that one gives the orbit."""
        gulf = {"id": "gulf", "source": "faa-nms", "text": "", "windows": CUBA["windows"],
                "ring": [[-94.2, 25.4], [-93.8, 25.4], [-93.8, 25.8], [-94.2, 25.8], [-94.2, 25.4]]}
        far = {"id": "far", "source": "faa-nms", "text": "DEBRIS RESPONSE AREA", "windows": CUBA["windows"], "ring":
               [[-71.7, 17.4], [-69.2, 16.4], [-68.2, 16.0], [-70.5, 16.0], [-71.7, 17.4]]}
        rows = {r["area"]: r for r in live.match([SHIP], [CUBA, gulf, far], [], [], [{**STARBASE, "inc": 26.5}] * 6)}
        self.assertEqual(rows["gulf"]["level"], "time and place")
        if rows["far"]["track"]:
            self.assertIn("gulf", rows["far"]["place_basis"])


if __name__ == "__main__":
    unittest.main()
