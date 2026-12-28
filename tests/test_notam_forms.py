"""Coordinate forms, circles, arcs, area labels, antimeridian rings and D) schedules,
in launch/notam.py and its browser copy site_src/notam.js. Texts are trimmed from real notices."""
import json
import shutil
import subprocess
import unittest
from datetime import datetime, timezone
from pathlib import Path

from launch import live, nms, notam

ROOT = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")

DECIMAL = ("BANGLADESH ARMY WILL CARRY OUT INDIGENOUS ROCKET TEST FRNG AT SWARNADWEEP MIL TRG AREA,NOAKHALI WI THE AREA "
           "BOUNDED BY THE LINES JOINING THE FLW COORD: 22.545113N 091.333112E, 22.594217N\n091.357772E, 22.549825N "
           "091.391222E, 22.500726N 091.366558E AND\n22.545113N 091.333112E.")
DMS_DASH = "CIVILIAN ROCKET TEST WITHIN 1NM RADIUS OF 35-52-59N/126-47-40E , SFC TO 5,000 AGL ON 21 NOVEMBER 2026"
NUM_FIRST = ("AIRSPACE BOISE, ID..TEMPORARY FLIGHT RESTRICTIONS WI AN AREA DEFINED AS 2NM RADIUS OF 431415N1161927W "
             "(BOI180020) SFC-FL440 TO PROVIDE A SAFE ENVIRONMENT FOR ROCKET LAUNCH ACTIVITY.")
DMS_DEG = "GRAND BARA WEST CDZ 11\u00b015'51.3\"N 42\u00b036'13.0\"E FOR 5 NM RADIUS"
DMS_DEG_OPEN = "GRAND BARA WEST CDZ 11\u00b015'51.3N 42\u00b036'13.0E FOR 5 NM RADIUS"
NMR = "ROCKET ACTIVITY 2 NMR 35-06-16N/117-47-42W (AERIAL ACRES) SFC TO 17,428' MSL"
CENTRED_WITH = "THE AREA WITHIN A CIRCLE CENTERED AT N413245E0862222 WITH \nRADIUS OF 50KM CLSD."
ARC_RU = ("AIRSPACE CLSD WI UIUU AD AREA:\n520600N 1073748E - 520000N 1080054E - 515124N 1080524E -\n514000N 1075330E - "
          "CLOCKWISE ARC (RADIUS 35KM CENTRED ON 514830N\n1072618E) - 520600N 1073748E\nGNS - FL100")
ARC_FAA = ("WI AN AREA DEFINED AS 283000N0803000W TO 285000N0800000W THENCE CLOCKWISE ON A 20NM ARC CENTERED ON "
           "283000N0800000W TO 281000N0800000W TO 283000N0803000W SFC-UNL")
UNREAD = "WI 5NM RADIUS OF COORD 32°19'19.38\"N - 64°42'40.79\"W. SKYLANTERNS MAY POSE A HAZARD"
LABELLED = ("AREA 1: 400000N1200000E 401000N1201000E 400000N1202000E 395000N1201000E "
            "AREA 2: 410000N1200000E 411000N1201000E 410000N1202000E 405000N1201000E")
# A2385/26 VECF: "POINT B:" names the next corner, so the list is one area.
POINT_LABELS = ("AREA BOUNDED BY COORD: POINT A: 204548N 0870013E POINT B: 203956N 0870343E "
                "POINT C: 201903N 0874606E POINT D: 205107N 0881937E POINT E: 213453N 0875228E.")
LETTERED = ("A: 400000N1200000E 401000N1201000E 400000N1202000E 395000N1201000E "
            "B: 410000N1200000E 411000N1201000E 410000N1202000E 405000N1201000E")
DASH_PREFIX = ("HIGH-ALTITUDE AIRDROPS AT KATHERINE DZ, LOCATED APPROXIMATELY DTI VOR R-101/005 DME AT N11-31.850 "
               "E043-10.723 FOR 5 NM RADIUS, SURFACE TO FL130.")
BAD_PREFIX = "ROCKET LAUNCH WI 5NM RADIUS OF N33040E0984900"
TEXTS = {"points": POINT_LABELS, "dash_prefix": DASH_PREFIX, "bad_prefix": BAD_PREFIX,
         "decimal": DECIMAL, "dms_dash": DMS_DASH, "dms_deg": DMS_DEG, "dms_deg_open": DMS_DEG_OPEN, "num_first": NUM_FIRST, "nmr": NMR, "centred_with": CENTRED_WITH,
         "arc_ru": ARC_RU, "arc_faa": ARC_FAA, "unread": UNREAD, "labelled": LABELLED, "lettered": LETTERED}


def kinds(text):
    sh, rej = notam.shapes_from_text(notam.clean(text))
    return [s["kind"] for s in sh], sh, rej


class TestCoordinateForms(unittest.TestCase):
    def test_decimal_degrees_polygon(self):
        k, sh, rej = kinds(DECIMAL)
        self.assertEqual(k, ["polygon"])
        self.assertEqual(sh[0]["vertices"], 4)
        self.assertAlmostEqual(sh[0]["ring"][0][1], 22.545113)
        self.assertAlmostEqual(sh[0]["ring"][0][0], 91.333112)

    def test_degree_sign_dms_circle(self):
        for text in (DMS_DEG, DMS_DEG_OPEN):
            k, sh, rej = kinds(text)
            self.assertEqual(k, ["circle"])
            self.assertEqual(rej, [])
            self.assertAlmostEqual(sh[0]["centre"][1], 11 + 15 / 60 + 51.3 / 3600, places=5)
            self.assertAlmostEqual(sh[0]["centre"][0], 42 + 36 / 60 + 13.0 / 3600, places=5)
            self.assertEqual(sh[0]["radius_nm"], 5)

    def test_dashed_dms_circle(self):
        k, sh, _ = kinds(DMS_DASH)
        self.assertEqual(k, ["circle"])
        self.assertAlmostEqual(sh[0]["centre"][1], 35 + 52 / 60 + 59 / 3600, places=5)
        self.assertAlmostEqual(sh[0]["centre"][0], 126 + 47 / 60 + 40 / 3600, places=5)
        self.assertEqual(sh[0]["radius_nm"], 1)

    def test_prefix_degrees_decimal_minutes(self):
        good, rej = notam.coords(notam.clean(DASH_PREFIX))
        self.assertEqual([(g["form"], g["lat"], g["lon"]) for g in good],
                         [("dash_prefix", round(11 + 31.85 / 60, 6), round(43 + 10.723 / 60, 6))])
        self.assertEqual(rej, [])
        # an out-of-range one is reported, and a taxiway range is not a coordinate
        self.assertEqual([r["reason"] for r in notam.coords("N11-61.0 E043-10.7")[1]], ["out of range"])
        self.assertEqual(notam.coords("TWY N1-2 CLSD, TWY E3-12 WIP"), ([], []))

    def test_radius_after_for(self):
        k, sh, _ = kinds(DASH_PREFIX)
        self.assertEqual(k, ["circle"])
        self.assertEqual(sh[0]["radius_nm"], 5)
        self.assertAlmostEqual(sh[0]["centre"][1], 11 + 31.85 / 60, places=5)

    def test_malformed_prefix_token_rejected(self):
        _, _, rej = kinds(BAD_PREFIX)
        self.assertEqual([r["reason"] for r in rej], ["digit count fits no coordinate form"])

    def test_number_first_radius(self):
        for text, nm in ((NUM_FIRST, 2), (NMR, 2)):
            k, sh, _ = kinds(text)
            self.assertEqual(k, ["circle"], text)
            self.assertEqual(sh[0]["radius_nm"], nm)

    def test_centred_at_with_radius(self):
        k, sh, _ = kinds(CENTRED_WITH)
        self.assertEqual(k, ["circle"])
        self.assertAlmostEqual(sh[0]["radius_nm"], 50 / 1.852, places=2)

    def test_arc_keeps_one_polygon(self):
        for text, verts in ((ARC_RU, 4), (ARC_FAA, 3)):
            k, sh, _ = kinds(text)
            self.assertEqual(k, ["polygon"], text)
            self.assertEqual(sh[0]["vertices"], verts)
            self.assertGreater(sh[0]["arc_points"], 3)
        # the arc's points lie on the 20 NM circle about its centre
        _, sh, _ = kinds(ARC_FAA)
        ring = sh[0]["ring"]
        arc = ring[2:2 + sh[0]["arc_points"]]
        for lon, lat in arc:
            self.assertAlmostEqual(notam.haversine_nm(28.5, -80.0, lat, lon), 20, delta=0.6)
        self.assertTrue(all(lon > -80.0 for lon, _ in arc))   # clockwise from north to south: the east side

    def test_unread_tokens_rejected(self):
        _, _, rej = kinds(UNREAD)
        self.assertEqual(len(rej), 2)
        self.assertTrue(all(r["reason"] == "coordinate form not read" for r in rej))

    def test_area_labels_break_runs(self):
        for text in (LABELLED, LETTERED):
            k, _, _ = kinds(text)
            self.assertEqual(k, ["polygon", "polygon"], text)
        self.assertEqual(kinds(POINT_LABELS)[0], ["polygon"])


class TestAntimeridian(unittest.TestCase):
    def test_circle_ring_continuous_and_centroid(self):
        ring = notam.circle_ring(-40, 179.55, 50)
        self.assertTrue(all(abs(a[0] - b[0]) < 180 for a, b in zip(ring, ring[1:])))
        la, lo = notam.centroid(ring)
        self.assertAlmostEqual(la, -40, delta=0.05)
        self.assertAlmostEqual(lo, 179.55, delta=0.05)

    def test_centroid_of_wrapped_polygon(self):
        la, lo = notam.centroid([[179.5, 10], [-179.5, 10], [-179.5, 11], [179.5, 11], [179.5, 10]])
        self.assertAlmostEqual(abs(lo), 180, delta=1e-6)
        self.assertAlmostEqual(la, 10.5)


class TestSchedule(unittest.TestCase):
    D3560 = ("15 2325-2359, 16 0000-0040, 19 1045-1145", "2026-11-15T23:25:00Z", "2026-11-19T11:45:00Z")

    def test_forms(self):
        f = notam.schedule_windows
        self.assertEqual(f(*self.D3560), [("2026-11-15T23:25:00Z", "2026-11-16T00:40:00Z"),
                                          ("2026-11-19T10:45:00Z", "2026-11-19T11:45:00Z")])
        self.assertEqual(len(f("16-20 0500-1900", "2026-11-16T05:00:00Z", "2026-11-20T19:00:00Z")), 5)
        self.assertEqual(f("DLY 1500-0300", "2026-11-17T15:00:00Z", "2026-11-19T03:00:00Z"),
                         [("2026-11-17T15:00:00Z", "2026-11-18T03:00:00Z"), ("2026-11-18T15:00:00Z", "2026-11-19T03:00:00Z")])
        self.assertEqual([w[0][8:10] for w in f("BTN 0435-0530 ON 19,22,24 NOV 2026", "2026-11-19T04:35:00Z",
                                                "2026-11-24T05:30:00Z")], ["19", "22", "24"])
        self.assertEqual([w[0][8:10] for w in f("16 20 0800-1700, 18-19 0800-1400", "2026-11-16T08:00:00Z",
                                                "2026-11-20T17:00:00Z")], ["16", "18", "19", "20"])
        self.assertEqual(f("30 2300-2359, 01 0000-0100", "2026-11-30T23:00:00Z", "2026-12-01T01:00:00Z"),
                         [("2026-11-30T23:00:00Z", "2026-12-01T01:00:00Z")])
        self.assertIsNone(f("SR-SS", "2026-11-19T06:00:00Z", "2026-11-21T14:30:00Z"))
        self.assertIsNone(f(None, "2026-11-19T06:00:00Z", "2026-11-21T14:30:00Z"))

    def test_each_on_group_dates_its_own_periods(self):
        """A6508/26 ZLHW, 14 Dec 2026: the first window was put on the second group's day and lost."""
        f = lambda s: [(a[8:13], b[8:13]) for a, b in notam.schedule_windows(s, "2026-12-17T01:00:00Z", "2026-12-19T23:00:00Z")]
        two = [("17T13", "17T15"), ("18T02", "18T04")]
        self.assertEqual(notam.schedule_windows("1300-1518 ON 17, 0220-0438 ON 18", "2026-12-17T13:00:00Z", "2026-12-18T04:38:00Z"),
                         [("2026-12-17T13:00:00Z", "2026-12-17T15:18:00Z"), ("2026-12-18T02:20:00Z", "2026-12-18T04:38:00Z")])
        self.assertEqual(f("1300-1518 ON 17, 0220-0438 ON 18, 0500-0600 ON 19"), two + [("19T05", "19T06")])
        self.assertEqual(f("0100-0200 0500-0600 ON 17, 0220-0438 ON 18"), [("17T01", "17T02"), ("17T05", "17T06"), ("18T02", "18T04")])
        self.assertEqual(f("ON 17 1300-1518, ON 18 0220-0438"), two)
        self.assertEqual(f("ON 17,18 0500-0600"), [("17T05", "17T06"), ("18T05", "18T06")])

    def _area(self, sched, text="ROCKET LAUNCH"):
        n = {"number": "D3560/26", "fir": "RKRR", "start": self.D3560[1], "end": self.D3560[2], "schedule": sched,
             "rings": [[[127, 33], [127.2, 33], [127.2, 33.2], [127, 33]]], "text": text, "kept": "words"}
        return nms.areas({"notices": [n]})[0]

    def test_nms_area_matches_a_launch_in_a_daily_window(self):
        a = self._area(self.D3560[0])
        net = datetime(2026, 11, 16, 0, 20, tzinfo=timezone.utc)
        self.assertEqual(len(a["windows"]), 2)
        self.assertIsNotNone(live.time_match(net, live._windows_of(a)))
        # B) to C) alone (no D) or one that does not read) stays one window, too long to match
        b = self._area(None)
        self.assertEqual(b["windows"], [{"start": self.D3560[1], "end": self.D3560[2]}])
        self.assertIsNone(live.time_match(net, live._windows_of(b)))
        # a launch between the daily windows matches none
        self.assertIsNone(live.time_match(datetime(2026, 11, 17, 12, 0, tzinfo=timezone.utc), live._windows_of(a)))

    def test_named_mission_keeps_the_whole_span(self):
        a = self._area(self.D3560[0], text="LAUNCH OF NROL-136 ROCKET")
        a["key"] = a["id"]
        u = {"id": "u1", "name": "Falcon 9 Block 5 | NROL-136", "lat": 33.1, "lon": 127.1, "net": "2026-11-17T12:00:00Z"}
        rows = live.match([u], [a], [], [], None, None)
        self.assertEqual([r["named_by"] for r in rows], ["mission"])


@unittest.skipUnless(NODE, "Node is not installed")
class TestBrowserCopy(unittest.TestCase):
    def test_same_shapes_as_python(self):
        js = (ROOT / "site_src" / "notam.js").as_uri()
        code = (f'import * as N from "{js}";\nconst T = JSON.parse(process.argv[1]); const out = {{}};\n'
                'for (const [k, t] of Object.entries(T)) { const p = N.parse("A0001/26 NOTAMN\\nE) " + t);\n'
                '  out[k] = { kinds: p.shapes.map((s) => s.kind), rejected: p.rejected.length,\n'
                '    first: p.shapes[0] ? (p.shapes[0].ring || [p.shapes[0].point])[0] : null }; }\n'
                'console.log(JSON.stringify(out));')
        r = subprocess.run([NODE, "--input-type=module", "-e", code, json.dumps(TEXTS)], capture_output=True, text=True,
                           check=True)
        got = json.loads(r.stdout)
        for k, t in TEXTS.items():
            p = notam.parse("A0001/26 NOTAMN\nE) " + t)
            want = [s["kind"] for s in p["shapes"]]
            self.assertEqual(got[k]["kinds"], want, k)
            self.assertEqual(got[k]["rejected"], len(p["rejected"]), k)
            if not p["shapes"]:
                self.assertIsNone(got[k]["first"], k)
                continue
            first = (p["shapes"][0].get("ring") or [p["shapes"][0].get("point")])[0]
            self.assertAlmostEqual(got[k]["first"][0], first[0], places=4, msg=k)
            self.assertAlmostEqual(got[k]["first"][1], first[1], places=4, msg=k)


if __name__ == "__main__":
    unittest.main()
