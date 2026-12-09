"""Off-live texts added 9 Dec 2026 from the back-test's unplaced NMS areas; launch and reentry texts stay live."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from launch import nms  # noqa: E402


class OffLiveDec(unittest.TestCase):
    def test_non_launch_texts(self):
        for t, why in (
                ("SHIVELUCH VOLCANO 300270 5638N16119E. AVIATION COLOUR CODE RED. VOLCANO ERUPTION IN PROGRESS.",
                 "volcanic activity"),
                ("VOLCANIC ACTIVITY INFO SAKURAJIMA(AIRA CALDERA) VA CLD OBS AT 0817 ABV FL070 STNR", "volcanic activity"),
                ("DUE TO SPECIAL FLYING ACTIVITIES IN HONG KONG FIR: 1) ALL FLIGHTS ENTERING OR LEAVING HONG KONG FIR "
                 "VIA NOMAN SHALL USE FL290 OR ABOVE", "air traffic routing"),
                ("DUE AIRSPACE CAPACITY MANAGEMENT, ALL SABNO TRAFFIC ENTERING HONG KONG FIR SHALL USE F300 OR ABOVE.",
                 "air traffic routing"),
                ("AERODROME EQUIPMENT TESTING WILL TAKE PLACE AT 11.51330562N/43.07288086E", "aerodrome notice"),
                ("LIGHTSHOW AT EINDHOVEN, PSN 512630N 0052801E.", "public event"),
                ("NUMEROUS AIRCRAFT IN FLIGHT DURING THE GRAND BARA INTERNATIONAL RACE, SFC-FL100.", "public event"),
                ("AERIAL SURVEYING WILL TAKE PLACE RADIUS 14NM CENTRE 110009N1042101E", "aerial survey")):
            self.assertEqual(nms.off_live(t), why, t)

    def test_launch_texts_stay(self):
        for t in ("DUE TO AN AEROSPACE FLIGHT ACTIVITY, THE FLIGHT SAFETY OF THE AIRCRAFT IN FOLLOWING AREA MAY BE "
                  "AFFECTED",
                  "CHINESE AEROSPACE FLIGHT ACTIVITIES WILL TAKE PLACE FLW RECEIVED FROM CIVIL AVIATION ADMINISTRATION",
                  "THE AREA WITHIN A CIRCLE CENTERED AT N413245E0862222 WITH RADIUS OF 50KM CLSD.",
                  "A TEMPORARY DANGER AREA ESTABLISHED BOUNDED BY: N393900E0842400-N394600E0864300-N391100E0864500",
                  "TEMPO DANGER AREA ACT: 695000N0333800E-695800N0333800E-695800N0344800E",
                  "SPACEX WILL BE CONDUCTING HAZARDOUS OPERATIONS SURFACE TO UNL FOR ATMOSPHERIC RE-ENTRY AND SPLASHDOWN"):
            self.assertIsNone(nms.off_live(t), t)


if __name__ == "__main__":
    unittest.main()
