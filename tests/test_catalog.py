"""Offline tests for the History tab's launch list (catalog.py, programs.py, gcat.py).
Run: python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import catalog, gcat  # noqa: E402
from launch import programs as P  # noqa: E402


def first_leg(pad, p):
    """The path's bearing from the pad: to its first via point, else its azimuth."""
    if p.get("via"):
        return round(catalog.history.bearing(pad[1], pad[0], p["via"][0][1], p["via"][0][0]), 1)
    return p["az"]

NOW = "2026-11-15T00:00:00Z"
SITES = {
    "WEN": {"name": "Wenchang", "gcat_name": "Wenchang", "lat": 19.6142, "lon": 110.9511, "country": "CN"},
    "VOST": {"name": "Vostochny", "gcat_name": "Vostochniy", "lat": 51.7, "lon": 128.0, "country": "RU"},
    "CC": {"name": "Cape Canaveral", "gcat_name": "Canaveral", "lat": 28.46, "lon": -80.54, "country": "US"},
    "KSC": {"name": "Kennedy (KSC)", "gcat_name": "Kennedy", "lat": 28.6083, "lon": -80.6041, "country": "US"},
    "VSFBS": {"name": "Vandenberg", "gcat_name": "Vandenberg", "lat": 34.63, "lon": -120.61, "country": "US"},
    "YJ": {"name": "Yangjiang (sea launch)", "gcat_name": "Yangjiang launch area", "lat": 21.28, "lon": 112.0, "country": "CN",
           "region": True},
}


def gcat_rec(tag, time, vehicle, mission, site_code, category="Sat LEO O", inc=None, country="CN", names=None):
    s = SITES[site_code]
    return {"id": "gcat:" + tag, "source": "gcat", "tag": tag, "time": time, "date": time[:10], "vehicle_raw": vehicle,
            "flight": mission, "mission": mission, "agency": "X", "country": country, "outcome": "success",
            "kind": "orbital", "category": category, "site_code": site_code,
            "site": {"name": s["gcat_name"], "lat": s["lat"], "lon": s["lon"], "country": s["country"]},
            "pad_name": "", "payloads": {"count": 1, "names": names or [mission], "more": 0, "owners": [], "states": [],
                                         "op_orbits": []}, "inc": inc, "updated": "2026-11-01T00:00:00Z"}


def chart_event(eid, time, vehicle, payload, pad, paths=None, areas=None, actor="CN"):
    return {"id": eid, "layer": "Previous Chinese Launches", "kind": "launch", "actor": actor, "label": f"x_{vehicle}_{payload}",
            "extra": None, "cancelled": False, "vehicle": vehicle, "payload": payload, "time": time, "time_basis": "time",
            "pad": pad, "areas": areas or [], "paths": paths or [], "points": [], "notams": [], "texts": [], "links": [],
            "withheld_notes": 0}


def of(ix, chart_id):
    """The record holding a charted event: the launch it joined, else its own notice set."""
    return [r for r in ix["records"] if chart_id in (r.get("chart") or [])][0]


class Names(unittest.TestCase):
    def test_vehicles(self):
        for raw, want in [("LM-7A", "LM-7A"), ("Chang Zheng 7A", "LM-7A"), ("Long March 7A", "LM-7A"),
                          ("Chang Zheng 2C/YZ-1S", "LM-2C"), ("LM-2F/G", "LM-2F"), ("Soyuz-2-1B", "Soyuz-2.1b"),
                          ("SOYUZ 2.1B W/FREGAT", "Soyuz-2.1b"), ("Soyuz 2.1b/Fregat-M", "Soyuz-2.1b"),
                          ("Gushenxing 1", "Ceres-1"), ("Shuang Quxian 1", "Hyperbola-1"), ("Yinli-1", "Gravity-1"),
                          ("Falcon 9 FT5", "Falcon 9"), ("???", P.NOT_KNOWN), ("", P.NOT_KNOWN),
                          ("LM-6A or 4B", "LM-6A or 4B")]:
            self.assertEqual(P.vehicle(raw), want, raw)

    def test_programmes(self):
        self.assertEqual(P.programmes("Yaogan-40 04A-C")[0], ["Yaogan"])
        # A drag sail carried by the stage is not a reentry mission.
        self.assertEqual(P.programmes("YG-35 02", "Yaogan 35 02 zu 01 xing", "CZ-2D Deorbit Sail 1"),
                         (["Yaogan"], P.MIL_A))
        self.assertEqual(P.programmes("DeOrbitSail")[0], [])
        self.assertEqual(P.programmes("Deorbit burn")[0], ["Reentry or landing"])
        self.assertEqual(P.programmes("Rassvet-3 G1")[1], "LEO broadband constellation")
        self.assertEqual(P.programmes("Tongxin Jishu Shiyan 24")[0], ["TJS"])  # not also Shiyan
        self.assertEqual(P.programmes("Xingwang Digui 27A-I")[0], ["Guowang (SatNet)"])
        self.assertEqual(P.programmes("Shenzhou-20 Return")[1], "Reentry / landing")
        self.assertEqual(P.programmes("Mystery payload"), ([], "Not classified"))
        self.assertIn("assessed", P.NOTES["Yaogan"])
        # Reviewed 15 Nov 2026
        for text, want in [("25 Sep 24_0044 UTC_ICBM", "Missile / suborbital test"),  # "_" splits words
                           ("WHG-03", "Communications"), ("Weixing Hulianwang Gaogui 01", "Communications"),
                           ("GMM KA", "Test flight"), ("Test?", "Test flight"), ("Tatara-1R", "Rideshare"),
                           ("Dragon C207.4", "Human spaceflight"), ("INSAT-2DS", "Weather"),
                           ("MACH-TB?", "Missile / suborbital test"), ("FOBS Test", "Missile / suborbital test"),
                           ("Multiple Payloads", "Rideshare")]:
            self.assertEqual(P.programmes(text)[1], want, text)
        self.assertEqual(P.programmes("Jielong-3 Multiple Payloads Tech Demo")[1], "Technology / experimental")

    def test_programmes_reviewed_16_nov(self):
        # The eight names left "Not classified" (GCAT's flight, mission and payload names, or the charted label)
        for texts, want in [(["Helusi 1", "Horus 1"], "Earth observation"),
                            (["Lingxi-03/Sixiang", "Sixiang", "Yinhe-8", "Kuangda Nanhu"], "Earth observation"),
                            (["Tianxing-1 02", "Chuangxin-15 02"], "Technology / experimental"),
                            (["EXSQ", "Enshi Xidou Shanquan"], "Earth observation"),
                            (["Enshi Xidu Shanquan"], "Earth observation"),
                            (["Cosmos Will See You Now", "Open Cosmos", "MR 1"], "LEO broadband constellation"),
                            (["ZK-14/15", "Jingan Mengxiang", "Muduo 1A", "Zhongke-1 15"], "Earth observation"),
                            (["25 Aug 26_0321 UTC_LM-6C_Jingan Mengxiang"], "Earth observation"),
                            (["Tanluzhe", "Tanluzhe A"], "Science / exploration"),
                            (["Pengcheng #1, Diting 01A-C, Chaozhisuan-1, Yunxiao Tanluzhe", "Pujiang-4"],
                             "Earth observation")]:
            self.assertEqual(P.programmes(*texts)[1], want, texts)
        # "Yaogan" is also the word for remote sensing: a customer's satellite is not the series
        for texts in [["Alsat-3A", "Aerjiliya Yaogan-3A"], ["PRSC-HS1", "Bajistan Yaogan 02"],
                      ["Aman Zhineng Yaogan-1"], ["Tianyi-51/52", "Caiyun SAR01", "Xinglianti Tianyuan YG01"]]:
            self.assertNotIn("Yaogan", P.programmes(*texts)[0], texts)
        for texts in [["Yaogan 39 05 zu 01 xing"], ["YG53/YG56"], ["9-20 Oct 26_1500-1459 UTC_LM-4B_Yaogan?"],
                      ["11 Jan 24_0352 UTC_Yaogan-40"], ["Shiyan-37 and Yaogan-38"], ["YG-40"]]:
            self.assertIn("Yaogan", P.programmes(*texts)[0], texts)
        # "Shiyan" is also the word for experimental: the series carries its number
        for text in ["Guanlan Shiyan Xing", "Dingzhihua Shiyan Zaihe", "Shutianyuxing-01 shiyan xing"]:
            self.assertNotIn("Shiyan", P.programmes(text)[0], text)
        for text in ["Shiyan 24C-01", "SY24A/B", "Shiyan-30 01 and 02", "Shi Yan 12"]:
            self.assertIn("Shiyan", P.programmes(text)[0], text)
        self.assertEqual(P.programmes("Chonfu Shiyong Shiyan HQ 4")[0], ["Reusable spacecraft (CSSHQ)"])

    def test_pla_owner(self):
        for owners in [["ZLZB"], ["ZZB/CAST"], ["ZLZB?"], ["CASC", "JHB"]]:
            self.assertEqual(P.programmes("Gao Fen 12-05", owners=owners),
                             (["Gaofen", P.PLA_OWNED], "Military / intelligence"), owners)
        for owners in [None, [], ["CAST"], ["CMSEO"], ["ZXW"], ["PLABS"]]:  # Planet's code starts with PLA
            self.assertEqual(P.programmes("Gao Fen 12-05", owners=owners), (["Gaofen"], "Earth observation"), owners)
        self.assertEqual(P.programmes("Shenzhou-20 Return", owners=["ZZB"])[1], "Reentry / landing")
        self.assertIn(P.PLA_OWNED, P.NOTES)

    def test_payload_unknown(self):
        for name in ["Unk Payload", "Unknown Payload DELAYED", "Payload Unk", "Payload", "UNK", "", None,
                     "2240-0320 ???", "Poss Zhuque-3 Unk Payload"]:
            self.assertTrue(P.payload_unknown(name), name)
        for name in ["Horus 1", "Test", "Funky-1"]:
            self.assertFalse(P.payload_unknown(name), name)
        self.assertEqual(P.MTYPES[-1], "Not classified")  # catalog.py reads the last as "not classified"

    def test_orbits(self):
        self.assertEqual(P.orbit_class("Sat SSO D"), "SSO / polar")
        self.assertEqual(P.orbit_class("Sat LSS O"), "Space station")
        self.assertEqual(P.orbit_class(None, "PO"), "SSO / polar")
        self.assertEqual(P.orbit_class("Test"), P.NOT_KNOWN)

    def test_gcat_dates_and_agency(self):
        self.assertEqual(gcat.vague_date("2026 Nov 12 0436:30")["time"], "2026-11-12T04:36:30Z")
        self.assertEqual(gcat.vague_date("2026 Nov  4?")["date"], "2026-11-04")
        self.assertTrue(gcat.vague_date("2026 Nov  4?")["uncertain"])
        self.assertEqual(gcat.agency_country("CALT/CASC", {"CALT": {"state": "CN"}}), "CN")
        self.assertEqual(gcat.agency_country("XX", {}), None)


class Azimuths(unittest.TestCase):
    def test_branches(self):
        # Baikonur to the ISS: 63.2 or 116.8 degrees in space, 61.9 or 118.1 over the turning ground
        az, direct = catalog.branches(45.92, 51.64)
        self.assertTrue(direct)
        self.assertAlmostEqual(az[0], 61.9, delta=0.2)
        self.assertAlmostEqual(az[1], 118.1, delta=0.2)
        self.assertEqual(catalog.branches(28.5, 10.0), ([90.0], False))  # below the latitude: due east
        polar = catalog.branches(34.6, 97.6)[0]  # retrograde: north-west or south-west
        self.assertTrue(any(180 < a < 200 for a in polar) and any(340 < a < 360 for a in polar))

    def test_ground_heading(self):
        # Taiyuan's stage-2 area (14.8 N), 97.5 deg: 187.8 in space, 191.3 over the ground; the inverse of
        # track.js spaceHeading(), so the onward track reads 97.5 back from the drawn heading.
        self.assertAlmostEqual(catalog.ground_heading(14.8, 187.8), 191.3, delta=0.1)
        self.assertEqual(round(catalog.ground_heading(10.0, 90.0), 6), 90.0)    # due east stays due east
        self.assertAlmostEqual(catalog.ground_heading(0.0, 0.0), 356.3, delta=0.1)  # north in space: west of north
        self.assertEqual(catalog.branches(14.8, 97.5)[0][0], 191.3)

    def test_choose(self):
        bands = [{"from": 140, "to": 145, "events": 6}]
        self.assertEqual(catalog.choose([40.0, 140.0], bands, None)[0], 140.0)
        az, why = catalog.choose([350.0, 190.0], [], "Vandenberg", polar=True)
        self.assertEqual(az, 190.0)
        self.assertIn("south-going", why)
        az, why = catalog.choose([40.0, 140.0], [], "Kourou")
        self.assertEqual(az, 40.0)
        self.assertIn("assumed", why)

    def test_infer_path_order(self):
        pad = [110.95, 19.61]
        line = catalog.infer_path(pad, "Wenchang", [], areas=[{"azimuth": 125.0, "downrange_nm": 400}, {"azimuth": 125.0, "downrange_nm": 900}], inc=50)
        # Areas on one line: one great circle to the farthest area, then the inclination's heading over the ground
        # there (142 deg; 139 in space).
        self.assertEqual((first_leg(pad, line), len(line["via"]), line["nm"]), (125.0, 1, 1035))
        self.assertAlmostEqual(line["az"], 142.0, delta=0.5)
        bend = catalog.infer_path(pad, "Wenchang", [], areas=[{"azimuth": 120.0, "downrange_nm": 400}, {"azimuth": 125.0, "downrange_nm": 900}], inc=50)
        self.assertEqual(len(bend["via"]), 2)  # 400 NM out, 35 NM off the line to the far area: through both
        self.assertIn("dog-leg", bend["basis"])
        far = catalog.infer_path(pad, "Wenchang", [], areas=[{"azimuth": 120.0, "downrange_nm": 400},
                                                               {"azimuth": 290.0, "downrange_nm": 9500}])
        self.assertEqual(far["az"], 120.0)  # a splashdown half a world away sets no azimuth
        # One area on a drop zone's bearing, well off the inclination: through it, then on the inclination's heading
        # (Plesetsk to 64.8 deg, Kosmos-2619 2026: X4748/26 at 91.6 deg, 201 NM; the orbit heads ~68 deg there).
        ple = catalog.infer_path([40.58, 62.93], "Plesetsk", [], areas=[{"azimuth": 91.6, "downrange_nm": 201}], inc=64.76)
        self.assertEqual(len(ple["via"]), 1)
        self.assertTrue(60 < ple["az"] < 75, ple["az"])
        self.assertIn("off the areas' line: a dog-leg", ple["basis"])
        lent = catalog.infer_path([40.58, 62.93], "Plesetsk", [], areas=[{"azimuth": 91.6, "downrange_nm": 201}], inc=64.76,
                                  inc_note="inclination 64.76° of the last launch")
        self.assertNotIn("via", lent)  # a borrowed inclination turns nothing
        geo = catalog.infer_path(pad, "Wenchang", [], orbit="GTO / GEO")
        self.assertEqual(geo["az"], 90.0)
        # Deep space goes east like GTO (Lucy, 2021, from the Cape: only a TFR round the pad), not from Vandenberg.
        lucy = catalog.infer_path([-80.5774, 28.5619], "Cape Canaveral", [], orbit="Deep space / lunar",
                                  areas=[{"azimuth": 300.0, "downrange_nm": 5}])
        self.assertEqual((lucy["az"], lucy["basis"]), (90.0, "bound for deep space or the Moon: due east"))
        self.assertEqual(catalog.infer_path([-120.61, 34.63], "Vandenberg", [], orbit="Deep space / lunar")["az"], 157.5)
        self.assertIsNone(catalog.infer_path(pad, "Wenchang", [{"from": 100, "to": 105, "events": 2}]))  # too few to use
        self.assertIsNone(catalog.infer_path(None, None, [], inc=50))

    def test_cape_polar_corridor(self):
        # PACE (8 Feb 2024, GCAT inclination 98.07): offshore to the turn point, then the inclination's azimuth from
        # there, not 189 deg from the pad across the Florida peninsula.
        slc40 = [-80.5774, 28.5619]
        p = catalog.infer_path(slc40, "Cape Canaveral", [], inc=98.07)
        self.assertEqual(p["via"], [[-79.7, 26.3]])
        self.assertTrue(188 < p["az"] < 195, p["az"])
        self.assertIn("dog-leg", p["basis"])
        self.assertIn("via", catalog.infer_path([-80.6041, 28.6082], "Kennedy (KSC)", [], inc=86.5))
        # North-going (a space station) and other sites keep a single great circle from the pad.
        self.assertNotIn("via", catalog.infer_path(slc40, "Cape Canaveral", [], inc=51.6))
        self.assertNotIn("via", catalog.infer_path([-120.61, 34.63], "Vandenberg", [], inc=97.6))
        # A measured bearing (a closure area) takes no corridor turn point: out to the area, then the orbit's heading.
        area = catalog.infer_path(slc40, "Cape Canaveral", [], areas=[{"azimuth": 170.0, "downrange_nm": 300}], inc=98.07)
        self.assertNotEqual(area["via"], [[-79.7, 26.3]])
        self.assertAlmostEqual(first_leg(slc40, area), 170.0, delta=0.5)

    def test_areas_bearing_checked_against_the_inclination(self):
        jiuquan = [100.29, 40.96]  # Shenzhou: the station's 41.5 deg allows about 83 or 97 from Jiuquan
        p = catalog.infer_path(jiuquan, "Jiuquan", [], areas=[{"azimuth": 162.0, "downrange_nm": 900}], orbit_code="LSS",
                               inc=41.47)
        self.assertAlmostEqual(p["az"], 97.0, delta=1.0)
        self.assertIn("off the ascent track", p["basis"])
        ok = catalog.infer_path(jiuquan, "Jiuquan", [], areas=[{"azimuth": 140.0, "downrange_nm": 900}], inc=41.47)
        self.assertAlmostEqual(first_leg(jiuquan, ok), 140.0, delta=0.5)  # a dog-leg: the areas' line, then the orbit's
        self.assertTrue(ok["basis"].startswith("bearing from the pad to its farthest closure area, then on the heading"))
        sso = catalog.infer_path([80.23, 13.72], "Sriharikota", [], areas=[{"azimuth": 149.2, "downrange_nm": 1500}], inc=97.5)
        # PSLV's dog-leg round Sri Lanka: the areas' track, not the plane's 188, then south on the plane's heading.
        self.assertAlmostEqual(first_leg([80.23, 13.72], sso), 149.2, delta=0.5)
        self.assertTrue(180 < sso["az"] < 195, sso["az"])
        lent = catalog.infer_path(jiuquan, "Jiuquan", [], areas=[{"azimuth": 162.0, "downrange_nm": 900}], inc=41.47,
                                  inc_note="inclination 41.47° of the last launch")
        self.assertEqual(lent["az"], 162.0)  # a borrowed inclination checks nothing

    def test_the_main_group_of_areas_sets_the_bearing(self):
        xichang = [102.03, 28.25]  # LM-3B ChinaSat-6E: four ascent areas east, an NGA warning of another event south-west
        areas = [{"azimuth": 98.0, "downrange_nm": 329}, {"azimuth": 99.0, "downrange_nm": 664},
                 {"azimuth": 99.0, "downrange_nm": 1436}, {"azimuth": 99.0, "downrange_nm": 1437},
                 {"azimuth": 237.0, "downrange_nm": 1459}, {"azimuth": 56.0, "downrange_nm": 0.4}]
        others = []
        p = catalog.infer_path(xichang, "Xichang", [], areas=areas, orbit="GTO / GEO", others=others)
        self.assertEqual((p["az"], p["nm"]), (99.0, round(1437 * 1.15)))
        self.assertEqual(others, [areas[4]])  # another event's: left out of far_nm, which counts the rest
        self.assertIn("set aside: 1 joined by window alone", p["basis"])  # the area at the pad (0.4 NM) counts for nothing
        ksc = catalog.infer_path([-80.60, 28.61], "Kennedy (KSC)", [], areas=[{"azimuth": 299.6, "downrange_nm": 2}], inc=45.05)
        self.assertIn("payload inclination", ksc["basis"])  # a TFR round the pad sets no azimuth
        sea = [{"azimuth": 0.0, "downrange_nm": 104}, {"azimuth": 1.0, "downrange_nm": 106}, {"azimuth": 127.0, "downrange_nm": 450}]
        self.assertEqual(catalog.infer_path([121.19, 34.9], None, [], areas=sea, coarse=True)["az"], 127.0)  # the platform's own areas
        p = catalog.infer_path([121.19, 34.9], None, [], areas=sea)
        self.assertEqual(p["az"], 0.5)  # to the centre of the two areas grouped as the farthest point
        self.assertIn("farthest closure areas' centre", p["basis"])

    def test_paths_drawn_back_to_the_pad_are_turned_round(self):
        wen = [110.95, 19.61]
        sites = {"WEN": SITES["WEN"]}
        back = {"id": "x", "pad": [120.0, 10.0], "paths": [[[120.0, 10.0], [115.0, 15.0], wen]]}
        e = catalog.orient_paths(back, sites)
        self.assertEqual(e["pad"], wen)
        self.assertEqual(e["paths"][0][0], wen)
        self.assertEqual(back["paths"][0][0], [120.0, 10.0])  # the source event is not changed
        sea = {"id": "y", "pad": [125.0, 30.0], "paths": [[[125.0, 30.0], [130.0, 25.0]]]}  # starts at no site
        self.assertIs(catalog.orient_paths(sea, sites), sea)
        legs = {"id": "z", "pad": [125.0, 30.0], "paths": [[[125.0, 30.0], [130.0, 25.0]], [[120.0, 10.0], wen]]}
        self.assertEqual(catalog.orient_paths(legs, sites)["pad"], wen)  # the first line starting at a site
        later = {"id": "w", "pad": [125.0, 30.0], "paths": [[[125.0, 30.0], [130.0, 25.0]], [wen, [120.0, 10.0]]]}
        self.assertEqual(catalog.orient_paths(later, sites)["pad"], wen)  # a later leg drawn first

    def test_farthest_area(self):
        # The History tab's range filter: the farthest area's distance.
        areas = [{"azimuth": 120.0, "downrange_nm": 400.4}, {"azimuth": 290.0, "downrange_nm": 9500.6}, {"ring": []}]
        self.assertEqual(catalog.farthest_nm([0, 0], areas), 9501)  # every area counts here, a splashdown too
        self.assertIsNone(catalog.farthest_nm(None, areas))
        self.assertIsNone(catalog.farthest_nm([0, 0], [{"ring": []}]))


class Ledger(unittest.TestCase):
    def test_merge_keeps_fields_and_unions(self):
        old = {"launches": [dict(gcat_rec("2026-001", "2026-01-01T00:00:00Z", "Chang Zheng 7A", "A", "WEN", inc=19.5), updated="2026-01-02T00:00:00Z")]}
        new = {"launches": [dict(gcat_rec("2026-001", "2026-01-01T00:00:00Z", "Chang Zheng 7A", "A", "WEN"), outcome="failure",
                                 updated="2026-01-03T00:00:00Z"),
                            gcat_rec("2026-002", "2026-01-05T00:00:00Z", "Falcon 9", "B", "CC", country="US")]}
        m = catalog.merge(old, None, new)
        self.assertEqual(len(m["launches"]), 2)
        a = m["launches"][0]
        self.assertEqual(a["outcome"], "failure")  # the newer reading wins
        self.assertEqual(a["inc"], 19.5)  # and a field it lacks is kept

    def test_flown_and_closures(self):
        up = [{"id": "u1", "net": "2026-11-14T01:00:00Z", "status": "Success", "name": "x", "lat": 51.88, "lon": 128.33},
              {"id": "u2", "net": "2026-11-20T01:00:00Z", "status": "Go", "name": "y", "lat": 51.88, "lon": 128.33}]
        f = catalog.flown_from_ll2(up, NOW)
        self.assertEqual([x["id"] for x in f], ["ll2:u1"])
        self.assertTrue(f[0]["provisional"])
        cl = catalog.closures_from_matches(
            [{"launch": "u2", "area": "A1", "level": "time and place", "area_source": "faa-tfr", "window": ["a", "b"]},
             {"launch": "u2", "area": "A2", "level": "time"}],
            [{"key": "A1", "ring": [[0, 0], [1, 0], [1, 1], [0, 0]]}, {"key": "A2", "ring": [[0, 0], [1, 0], [1, 1], [0, 0]]}], NOW)
        self.assertEqual([c["area"] for c in cl], ["A1"])  # time-only coincidences are not kept


class StoredClosures(unittest.TestCase):
    """ideas#134: slipped launches, notices with several areas, and flown provisional launches."""
    PAD = [102.0, 28.25]
    R1 = [[108.0, 27.0], [109.0, 27.0], [109.0, 28.0], [108.0, 27.0]]
    R2 = [[112.0, 26.0], [113.0, 26.0], [113.0, 27.0], [112.0, 26.0]]

    def closure(self, cid, ring, start, end, ll2="u1"):
        return {"id": cid, "ll2": ll2, "area": cid.split("|")[1].split("#")[0], "source": "faa-nms",
                "level": "time and place", "window": [start, end], "ring": ring, "azimuth": 100.0, "distance_nm": 400,
                "recorded": NOW}

    def flown(self, closures):
        f = {"id": "ll2:u1", "source": "ll2", "ll2": "u1", "time": "2026-11-20T12:00:00Z", "date": "2026-11-20",
             "status": "Launch Successful", "name": "Long March 2D | Test", "net_precision": "Minute",
             "lat": self.PAD[1], "lon": self.PAD[0], "updated": NOW}
        ledger = {"since": "2023-01-01", "sites": SITES, "launches": [f], "closures": closures}
        return catalog.build_index({"events": []}, ledger, [], [], "2026-11-21T00:00:00Z")["records"][0]

    def test_old_window_is_kept_in_the_store_and_left_off_the_launch(self):
        old = self.closure("u1|OLD", self.R1, "2026-11-12T11:50:00Z", "2026-11-12T12:20:00Z")
        new = self.closure("u1|NEW", self.R2, "2026-11-20T11:50:00Z", "2026-11-20T12:20:00Z")
        led = catalog.merge({"closures": [old]}, {"closures": [new]})
        self.assertEqual({c["id"] for c in led["closures"]}, {"u1|OLD", "u1|NEW"})
        self.assertEqual([c["area"] for c in self.flown(led["closures"])["closures"]], ["NEW"])

    def test_launch_may_precede_its_window_by_the_live_rule(self):
        c = self.closure("u1|A", self.R1, "2026-11-20T12:30:00Z", "2026-11-20T13:00:00Z")
        self.assertEqual(len(catalog.closures_holding([c], "2026-11-20T12:00:00Z", "Minute")), 1)
        self.assertEqual(catalog.closures_holding([c], "2026-11-20T11:00:00Z", "Minute"), [])

    def test_coarse_listing_keeps_only_closures_naming_its_mission(self):
        c = self.closure("u1|A", self.R1, "2026-11-20T12:30:00Z", "2026-11-20T13:00:00Z")
        # A Month or Year listing's date is a placeholder: a window holding it says nothing.
        self.assertEqual(catalog.closures_holding([c], "2026-11-30T00:00:00Z", "Month"), [])
        self.assertEqual(catalog.closures_holding([c], "2026-12-31T00:00:00Z", "Year"), [])
        named = {**c, "named": "Demo Flight"}
        self.assertEqual(catalog.closures_holding([named], "2026-12-31T00:00:00Z", "Year"), [named])
        self.assertEqual(len(catalog.closures_holding([c], "2026-11-20T12:00:00Z", None)), 1)
        self.assertEqual(len(catalog.closures_holding([c], "2026-11-20T00:00:00Z", "Day")), 1)
        self.assertEqual(catalog.closures_holding([c], "2026-11-25T00:00:00Z", "Day"), [])

    def test_slip_into_another_window_of_the_same_notice(self):
        a = self.closure("u1|A", self.R1, "2026-11-12T11:50:00Z", "2026-11-12T12:20:00Z")
        b = self.closure("u1|A", self.R1, "2026-11-20T11:50:00Z", "2026-11-20T12:20:00Z")
        led = catalog.merge({"closures": [a]}, {"closures": [b]})
        self.assertEqual(len(led["closures"]), 1)
        self.assertEqual(led["closures"][0]["window"], a["window"])  # the first reading stands
        held = catalog.closures_holding(led["closures"], "2026-11-20T12:00:00Z", "Minute")
        self.assertEqual(held[0]["window"], b["window"])

    def test_each_ring_of_a_notice_is_stored_with_a_stable_id(self):
        areas = [{"key": "other", "ring": self.R2}, {"key": "N", "ring": self.R1}, {"key": "N", "ring": self.R2}]
        m = [{"launch": "u1", "area": "N", "area_i": i, "level": "time and place", "window": ["a", "b"]} for i in (1, 2)]
        cl = catalog.closures_from_matches(m, areas, NOW)
        self.assertEqual([c["ring"] for c in cl], [self.R1, self.R2])
        self.assertEqual(cl[0]["id"], "u1|N")  # the id older records have
        self.assertTrue(cl[1]["id"].startswith("u1|N#"))
        moved = [{"key": "N", "ring": self.R1}, {"key": "N", "ring": self.R2}]
        m2 = [{"launch": "u1", "area": "N", "area_i": 1, "level": "time and place", "window": ["a", "b"]}]
        self.assertEqual(catalog.closures_from_matches(m2, moved, NOW)[0]["id"], cl[1]["id"])

    def test_old_match_without_an_index_reads_the_first_ring(self):
        areas = [{"key": "N", "ring": self.R1}, {"key": "N", "ring": self.R2}]
        m = [{"launch": "u1", "area": "N", "level": "time and place", "window": ["a", "b"]}]
        self.assertEqual(catalog.closures_from_matches(m, areas, NOW)[0]["ring"], self.R1)

    def test_a_ring_under_both_id_forms_is_one_area(self):
        a = self.closure("u1|N", self.R1, "2026-11-20T11:50:00Z", "2026-11-20T12:20:00Z")
        b = self.closure(f"u1|N#{catalog._ring_tag(self.R1)}", self.R1, "2026-11-20T11:50:00Z", "2026-11-20T12:20:00Z")
        self.assertEqual(len(self.flown([a, b])["closures"]), 1)

    def test_flown_provisional_keeps_a_path_through_held_closures(self):
        held = self.closure("u1|A", self.R1, "2026-11-20T11:50:00Z", "2026-11-20T12:20:00Z")
        slipped = self.closure("u1|B", self.R2, "2026-11-12T11:50:00Z", "2026-11-12T12:20:00Z")
        r = self.flown([held, slipped])
        self.assertTrue(r["provisional"])
        self.assertIn("closure area", r["path"]["basis"])
        la, lo = catalog.notam.centroid(self.R1)
        self.assertAlmostEqual(first_leg(self.PAD, r["path"]), catalog.history.bearing(self.PAD[1], self.PAD[0], la, lo), delta=1)

    def joined(self, closures, inc=50.0):
        """A GCAT launch from Wenchang joined to the LL2 record its closures are stored under."""
        t = "2026-11-20T12:00:00Z"
        g = gcat_rec("2026-300", t, "CZ-8A", "Test", "WEN", inc=inc)
        s = SITES["WEN"]
        f = {"id": "ll2:u1", "source": "ll2", "ll2": "u1", "time": t, "date": t[:10], "status": "Launch Successful",
             "name": "Long March 8A | Test", "net_precision": "Minute", "lat": s["lat"], "lon": s["lon"], "updated": NOW}
        ledger = {"since": "2023-01-01", "sites": SITES, "launches": [g, f], "closures": closures}
        recs = catalog.build_index({"events": []}, ledger, [], [], "2026-11-21T00:00:00Z")["records"]
        self.assertEqual([r["id"] for r in recs], ["gcat:2026-300"])  # the LL2 record folds into GCAT's
        return recs[0]

    WEN1 = [[114.0, 16.0], [115.0, 16.0], [115.0, 17.0], [114.0, 16.0]]

    def test_gcat_joined_launch_keeps_a_path_through_held_closures(self):
        held = self.closure("u1|A", self.WEN1, "2026-11-20T11:50:00Z", "2026-11-20T12:20:00Z")
        slipped = self.closure("u1|B", self.R2, "2026-11-12T11:50:00Z", "2026-11-12T12:20:00Z")
        r = self.joined([held, slipped])
        self.assertEqual([c["area"] for c in r["closures"]], ["A"])
        self.assertIn("closure area", r["path"]["basis"])
        la, lo = catalog.notam.centroid(self.WEN1)
        pad = r["pad"]
        self.assertAlmostEqual(first_leg(pad, r["path"]), catalog.history.bearing(pad[1], pad[0], la, lo), delta=1)
        self.assertAlmostEqual(r["far_nm"], catalog.notam.haversine_nm(pad[1], pad[0], la, lo), delta=2)

    def test_one_notice_from_two_sources_is_one_area(self):
        pad = [SITES["WEN"]["lon"], SITES["WEN"]["lat"]]
        t = "2026-11-20T12:00:00Z"
        c = self.closure("u1|A", self.WEN1, "2026-11-20T11:50:00Z", "2026-11-20T12:20:00Z")
        la, lo = catalog.notam.centroid(self.WEN1)
        same = {"centroid": [lo, la], "windows": [["2026-11-20T11:50:00Z", "2026-11-20T12:20:00Z"]]}
        self.assertEqual(catalog._new_closure_areas(pad, [c], [same], t), [])
        other_day = {**same, "windows": [["2026-11-12T11:50:00Z", "2026-11-12T12:20:00Z"]]}
        self.assertEqual(len(catalog._new_closure_areas(pad, [c], [other_day], t)), 1)
        elsewhere = {**same, "centroid": [lo + 3, la]}
        self.assertEqual(len(catalog._new_closure_areas(pad, [c], [elsewhere], t)), 1)


class Index(unittest.TestCase):
    def build(self, events, launches, upcoming=(), corridors=()):
        return catalog.build_index({"events": events}, {"since": "2023-01-01", "sites": SITES, "launches": launches, "closures": []},
                                   list(upcoming), list(corridors), NOW)

    def test_chart_joins_gcat_and_placemarks_fold(self):
        pad = [110.95, 19.61]
        ev1 = chart_event("hist:a", "2026-05-26T16:16:00Z", "LM-7A", "TJS-24", pad, paths=[[pad, [120.0, 15.0]]])
        ev2 = chart_event("hist:b", "2026-05-26T16:16:00Z", "LM-7A", "TJS-24 nav warning", None)
        g = gcat_rec("2026-116", "2026-05-26T16:16:30Z", "Chang Zheng 7A", "TJS-24", "WEN", category="Sat GTO O", inc=0.04)
        g2 = gcat_rec("2026-117", "2026-06-01T00:00:00Z", "Chang Zheng 5", "Other", "WEN")
        ix = self.build([ev1, ev2], [g, g2])
        recs = {r["id"]: r for r in ix["records"]}
        self.assertEqual(set(recs), {"gcat:2026-116", "gcat:2026-117"})  # a record per launch; the charted events fold in
        r = recs["gcat:2026-116"]
        self.assertEqual((r["chart"], r["chart_labels"], r["sources"]), (["hist:a", "hist:b"], [ev1["label"], ev2["label"]],
                                                                         ["gcat", "chart"]))
        self.assertEqual((r["gcat"], r["vehicle"], r["site"], r["orbit"]), ("2026-116", "LM-7A", "Wenchang", "GTO / GEO"))
        self.assertEqual(r["time"], "2026-05-26T16:16:30Z")  # GCAT's launch time
        self.assertEqual(r["path"]["kind"], "estimated")  # the charted line is not a flight path
        self.assertEqual(r["programmes"], ["TJS"])

    def test_an_event_no_launch_joins_is_a_notice_set(self):
        pad = [110.95, 19.61]
        area = {"ring": ring(112, 18), "centroid": [112.25, 17.75]}
        ev = chart_event("hist:z", "2026-05-01T10:00:00Z", "LM-7A", "TJS-30", pad, paths=[[pad, [120.0, 15.0]]], areas=[area])
        r = of(self.build([ev], []), "hist:z")
        self.assertEqual((r["id"], r["status"], r["notice_set"], r["kind"], r["vehicle"], r["sources"]),
                         ("hist:z", "notice", "none", P.NOT_KNOWN, "LM-7A", ["chart"]))
        self.assertNotIn("path", r)  # a notice set has no flight path: the charted line is not one
        self.assertIn("far_nm", r)
        later = of(self.build([dict(ev, time="2027-01-01T00:00:00Z")], []), "hist:z")
        self.assertEqual(later["notice_set"], "later")

    def test_second_pass_needs_vehicle_and_place(self):
        pad = [110.95, 19.61]
        ev = chart_event("hist:c", "2026-03-01T10:00:00Z", "LM-7A", "Unknown", pad)  # the map's time is a day early
        g = gcat_rec("2026-050", "2026-03-02T09:00:00Z", "Chang Zheng 7A", "Something", "WEN")
        r = of(self.build([ev], [g]), "hist:c")
        self.assertEqual(r["join"]["pass"], 2)
        self.assertEqual(r["chart_time"], "2026-03-01T10:00:00Z")
        other = gcat_rec("2026-051", "2026-03-02T09:00:00Z", "Chang Zheng 5", "Something", "WEN")
        r = of(self.build([ev], [other]), "hist:c")
        self.assertNotIn("gcat", r)  # a different vehicle a day later is not the same launch

    def test_same_country_far_away_needs_a_vehicle_that_does_not_differ(self):
        # An ICBM charted 1,393 NM from Wenchang joined a Wenchang launch 71 minutes away (25 Sep 2024) by country alone.
        far = [100.3, 40.96]
        g = gcat_rec("2026-060", "2026-04-01T10:00:00Z", "Chang Zheng 7A", "Something", "WEN")
        for veh, joined in (("ICBM", False), ("LM-7A", True), ("Unknown Rocket and Unknown Payload", True)):
            ev = chart_event("hist:f", "2026-04-01T11:00:00Z", veh, "X", far)
            r = of(self.build([ev], [g]), "hist:f")
            self.assertEqual("gcat" in r, joined, veh)
        self.assertFalse(catalog._other_vehicle("Pegasus", "Pegasus XL"))
        self.assertTrue(catalog._other_vehicle("ICBM", "Lijian-1"))

    def test_upcoming_and_borrowed_inclination(self):
        g = gcat_rec("2026-200", "2026-10-01T00:00:00Z", "Falcon 9", "Starlink Group 11-1", "VSFBS", inc=53.0, country="US")
        up = {"id": "u9", "name": "Falcon 9 | Starlink Group 11-9", "net": "2026-11-20T00:00:00Z", "status": "Go",
              "vehicle": "Falcon 9 Block 5", "mission": "Starlink Group 11-9", "orbit": "LEO", "provider_countries": ["US"],
              "location": "Vandenberg SFB, CA, USA", "lat": 34.632, "lon": -120.611}
        ix = self.build([], [g], [up])
        r = [x for x in ix["records"] if x["id"] == "ll2:u9"][0]
        self.assertEqual((r["status"], r["site"], r["mtype"]), ("upcoming", "Vandenberg", "LEO broadband constellation"))
        self.assertIn("last Starlink launch from Vandenberg", r["path"]["basis"])
        self.assertGreater(r["path"]["az"], 90)  # Vandenberg launches go south
        self.assertLess(r["path"]["az"], 270)

    def test_site_named_by_launch_library_wins(self):
        # SLC-41 is closer to GCAT's coarse Kennedy point than to its Canaveral point; the place name decides.
        self.assertEqual(catalog.nearest_site(28.583, -80.583, SITES, place="Cape Canaveral SFS, FL, USA"), "Cape Canaveral")
        self.assertEqual(catalog.nearest_site(28.583, -80.583, SITES), "Kennedy (KSC)")



def ring(lon, lat, d=0.5):
    return [[lon, lat], [lon + d, lat], [lon + d, lat - d], [lon, lat - d], [lon, lat]]


def nfc_launch(nid, time, vehicle_zh, site, notices, gcat=None):
    return {"id": nid, "vehicle": None, "vehicle_zh": vehicle_zh, "site": site, "site_zh": None, "time": time,
            "date": time[:10] if time else None, "notices": notices, "paths": [], "from": ["map"], "gcat": gcat}


def nn(fir, number=None, start=None, end=None, rg=None, label=None):
    return {"fir": fir, "number": number, "label": label, "start": start, "end": end, "ring": rg}


class NotamForChina(unittest.TestCase):
    def build(self, events, launches, launches_nfc):
        doc = {"source": "github.com/mikezang/NotamForChina", "commit": "x" * 40, "licence": "Apache-2.0",
               "attribution": "NotamForChina by mikezang", "launches": launches_nfc}
        return catalog.build_index({"events": events}, {"since": "2023-01-01", "sites": SITES, "launches": launches,
                                                         "closures": []}, [], [], NOW, doc)

    def recs(self, ix):
        return {r["id"]: r for r in ix["records"]}

    def test_notices_join_by_tag_and_areas_are_drawn(self):
        g = gcat_rec("2024-100", "2024-06-01T10:00:00Z", "Chang Zheng 7A", "X", "WEN")
        x = nfc_launch("nfc:1", "2024-06-01T10:00:00Z", "长征七号甲", "Wenchang",
                       [nn("ZJSA", "A1000/24", rg=ring(112, 18)), nn("ZJSA", "A1000/24", "2024-06-01T09:50:00Z", "2024-06-01T10:40:00Z")],
                       gcat="2024-100")
        ix = self.build([], [g], [x])
        r = self.recs(ix)["gcat:2024-100"]
        self.assertEqual(r["sources"], ["gcat", "nfc"])
        self.assertEqual(len(r["nfc_notices"]), 1)  # one notice: the sheet's window folded into the charted area
        self.assertEqual(r["nfc_notices"][0]["start"], "2024-06-01T09:50:00Z")
        self.assertIn("closure area", r["path"]["basis"])  # the charted area sets the azimuth
        self.assertEqual(ix["nfc"]["licence"], "Apache-2.0")
        self.assertEqual(ix["nfc"]["licence_file"], catalog.NFC_LICENCE_FILE)

    def test_a_tag_to_another_vehicle_is_refused(self):
        g = gcat_rec("2024-101", "2024-06-01T10:00:00Z", "Lijian-1", "X", "WEN")
        x = nfc_launch("nfc:2", "2024-06-01T10:05:00Z", "快舟一号甲", "Wenchang", [nn("ZJSA", "A1001/24")], gcat="2024-101")
        r = self.recs(self.build([], [g], [x]))
        self.assertNotIn("nfc", r["gcat:2024-101"])
        self.assertEqual(r["nfc:2"]["status"], "notice")  # GCAT covers 2024 and lists no such launch
        self.assertTrue(r["nfc:2"]["nfc_unmatched"])

    def test_untagged_joins_by_vehicle_and_time_else_stands_alone(self):
        g = gcat_rec("2023-145", "2023-09-17T04:13:00Z", "Chang Zheng 2D", "X", "WEN")
        x = nfc_launch("nfc:3", "2023-09-17T04:13:00Z", "长征二号丁", "Jiuquan", [nn("ZLHW", rg=ring(100, 40))])
        old = nfc_launch("nfc:4", "2019-01-01T00:00:00Z", "长征二号F", "Wenchang", [nn("ZJSA", rg=ring(112, 18))])
        undated = nfc_launch("nfc:5", None, None, None, [nn("ZBPE", rg=ring(110, 40))])
        ix = self.build([], [g], [x, old, undated])
        r = self.recs(ix)
        self.assertEqual(r["gcat:2023-145"]["nfc_join"], {"by": "vehicle", "hours": 0.0})  # the folder named another site
        self.assertEqual((r["nfc:4"]["status"], r["nfc:4"]["vehicle"], r["nfc:4"]["site"], r["nfc:4"]["sources"]),
                         ("launched", "LM-2F", "Wenchang", ["nfc"]))  # before GCAT's list here: NotamForChina's word
        self.assertNotIn("nfc:5", r)
        self.assertEqual(ix["counts"]["nfc"]["undated"], 1)

    def test_one_notice_with_toms_text_and_nfc_ring_as_a_check(self):
        pad = [110.95, 19.61]
        ev = chart_event("hist:t", "2025-03-01T10:00:00Z", "LM-7A", "Y", pad,
                       areas=[{"ring": ring(112, 18), "notam": "A0500/25", "centroid": [112.25, 17.75]}])
        ev["notams"] = [{"number": "A0500/25", "q": {"fir": "ZJSA"}, "locations": ["ZJSA"], "text": "x", "start": None, "end": None}]
        g = gcat_rec("2025-050", "2025-03-01T10:00:00Z", "Chang Zheng 7A", "Y", "WEN")
        x = nfc_launch("nfc:6", "2025-03-01T10:00:00Z", "长征七号甲", "Wenchang",
                       [nn("ZJSA", "A0500/25", rg=ring(112.01, 18)), nn("ZGZU", "A0500/25", rg=ring(116, 20)),
                        nn("ZJSA", "A0501/25", rg=ring(113, 17))], gcat="2025-050")
        r = self.recs(self.build([ev], [g], [x]))["gcat:2025-050"]
        by = {(n["number"], n["fir"]): n for n in r["nfc_notices"]}
        self.assertTrue(by[("A0500/25", "ZJSA")]["chart"])
        self.assertNotIn("ring", by[("A0500/25", "ZJSA")])  # the charted area is drawn; NotamForChina's is the check
        self.assertLess(by[("A0500/25", "ZJSA")]["gap_nm"], catalog.NFC_AGREE_NM)
        self.assertNotIn("chart", by[("A0501/25", "ZJSA")])
        # the same number in another FIR is another NOTAM
        self.assertEqual(len(r["nfc_notices"]), 3)
        self.assertNotIn("chart", by[("A0500/25", "ZGZU")])

    def test_a_shared_notam_joins_toms_misdated_event(self):
        ev = chart_event("hist:y", "2025-03-12T22:33:00Z", "LM-2D", "Z", [100.3, 40.96])  # the map's name is a year out
        ev["notams"] = [{"number": "A0600/26", "q": {"fir": "ZLHW"}, "locations": ["ZLHW"], "text": "x"}]
        g = gcat_rec("2026-048", "2026-03-12T22:33:00Z", "Chang Zheng 2D", "Z", "WEN")
        x = nfc_launch("nfc:7", "2026-03-12T22:33:00Z", "长征二号丁", "Wenchang", [nn("ZLHW", "A0600/26")], gcat="2026-048")
        ix = self.build([ev], [g], [x])
        r = self.recs(ix)
        self.assertNotIn("hist:y", r)
        y = r["gcat:2026-048"]
        self.assertEqual((y["chart"], y["join"]["pass"], y["join"]["via"]), (["hist:y"], 0, "nfc"))  # by NOTAM, first
        self.assertEqual(y["chart_time"], "2025-03-12T22:33:00Z")

    def test_fold_windows_only_when_one_to_one(self):
        rows = [nn("ZHWH/ZPKM", rg=ring(1, 1)), nn("ZHWH", start="2023-01-01T00:00:00Z", end="2023-01-01T01:00:00Z"),
                nn("ZPKM", start="2023-01-01T00:10:00Z", end="2023-01-01T01:10:00Z"), nn("ZLHW", rg=ring(2, 2)),
                nn("ZLHW", rg=ring(3, 3)), nn("ZLHW", start="2023-01-01T00:00:00Z", end="2023-01-01T00:30:00Z")]
        out = catalog.fold_windows(rows)
        self.assertEqual(len(out), 4)  # ZHWH and ZPKM fold into the area spanning both; ZLHW has two areas: stays
        self.assertEqual((out[0]["start"], out[0]["end"]), ("2023-01-01T00:00:00Z", "2023-01-01T01:10:00Z"))

    def test_vehicle_keys(self):
        self.assertTrue(catalog.same_vehicle("LM-11S", "LM-11"))
        self.assertTrue(catalog.same_vehicle("Zhuque-2E", "Zhuque-2"))
        self.assertFalse(catalog.same_vehicle("LM-2", "LM-2C"))
        self.assertIsNone(catalog.same_vehicle(P.NOT_KNOWN, "LM-2C"))


class AreaBearings(unittest.TestCase):
    def test_bearings_come_from_the_records_pad(self):
        # The import's bearing (from a line start inside the area) is stale once the pad is moved to the site.
        area = {"centroid": [107.7417, 37.9917], "azimuth": 74.3, "downrange_nm": 10.7}
        a = catalog._bear([111.585, 38.8587], [area])[0]
        self.assertAlmostEqual(a["azimuth"], 255.5, delta=0.5)
        self.assertAlmostEqual(a["downrange_nm"], 190, delta=2)
        self.assertEqual(catalog.farthest_nm([111.585, 38.8587], [a]), round(a["downrange_nm"]))
        self.assertEqual(catalog._bear([111.585, 38.8587], [{"ring": []}]), [{"ring": []}])  # no centroid: as it was


class CoarseSites(unittest.TestCase):
    """A sea launch: the charted launch point stands where it lies nearer the charted areas than GCAT's coarse point."""

    def build(self, events, launches):
        return catalog.build_index({"events": events}, {"since": "2023-01-01", "sites": SITES, "launches": launches,
                                                         "closures": []}, [], [], NOW)

    def test_the_point_nearer_the_areas(self):
        yj = [SITES["YJ"]["lon"], SITES["YJ"]["lat"]]
        haiyang = [121.2, 36.63]
        near = {"ring": ring(121.3, 36.5), "centroid": [121.4, 36.4]}
        g = gcat_rec("2024-009", "2024-01-11T05:30:00Z", "Gravity-1", "Yunyao-1 18", "YJ", country="CN")
        ev = chart_event("hist:g", "2024-01-11T05:30:00Z", "Gravity-1", "Yunyao-1 18", haiyang, areas=[near])
        r = of(self.build([ev], [g]), "hist:g")
        self.assertEqual((r["id"], r["pad"], r["pad_basis"]), ("gcat:2024-009", haiyang, "chart"))
        far = {"ring": ring(112.1, 21.2), "centroid": [112.2, 21.1]}  # the areas are at GCAT's point: its pad stands
        r = of(self.build([dict(ev, areas=[far])], [g]), "hist:g")
        self.assertEqual(r["pad"], yj)


class PadAtNoSite(unittest.TestCase):
    """A charted path drawn from a point downrange (Starship Flight 6, 19 Nov 2024: 219 NM out in the Gulf) left the
    charted event unjoined and the launch listed twice."""

    def build(self, events, launches):
        return catalog.build_index({"events": events}, {"since": "2023-01-01", "sites": SITES, "launches": launches,
                                                         "closures": []}, [], [], NOW)

    def test_joins_by_time_and_vehicle_and_takes_gcats_pad(self):
        sea = [-116.2, 33.5]  # about 230 NM from Vandenberg, at no launch site
        ev = chart_event("hist:s", "2026-04-01T10:00:00Z", "Falcon 9", "Starlink 9-9", sea,
                         paths=[[sea, [-115.0, 33.0]]], actor=None)
        g = gcat_rec("2026-070", "2026-04-01T10:05:00Z", "Falcon 9", "Starlink 9-9", "VSFBS", country="US")
        recs = {r["id"]: r for r in self.build([ev], [g])["records"]}
        self.assertEqual(set(recs), {"gcat:2026-070"})  # one record, not two
        r = recs["gcat:2026-070"]
        self.assertEqual((r["chart"], r["site"], r["join"]["pass"]), (["hist:s"], "Vandenberg", 1))
        self.assertEqual(r["pad"], [SITES["VSFBS"]["lon"], SITES["VSFBS"]["lat"]])
        self.assertNotIn("path", r)  # the charted line is not a flight path, and nothing else gives an azimuth
        op = chart_event("hist:v", "2026-04-01T10:00:00Z", "SpaceX", "Starlink 9-9", sea, actor=None)
        r = of(self.build([op], [g]), "hist:v")
        self.assertEqual((r["gcat"], r["vehicle"]), ("2026-070", "Falcon 9"))  # joined by programme; GCAT names the vehicle

    def test_needs_the_same_vehicle_and_a_pad_at_no_site(self):
        sea = [-116.2, 33.5]
        g = gcat_rec("2026-071", "2026-04-01T10:05:00Z", "Falcon 9", "Starlink 9-9", "VSFBS", country="US")
        other = chart_event("hist:t", "2026-04-01T10:00:00Z", "Minotaur IV", "NROL-1", sea, actor=None)
        r = of(self.build([other], [g]), "hist:t")
        self.assertNotIn("gcat", r)  # another vehicle at the same time is another launch
        self.assertNotIn("chart_pad", r)
        cape = chart_event("hist:u", "2026-04-01T10:00:00Z", "Falcon 9", "Starlink 9-9", [-80.54, 28.46], actor=None)
        r = of(self.build([cape], [g]), "hist:u")
        self.assertNotIn("gcat", r)  # a pad at a known site is measured from: the Cape is not Vandenberg


class NoPad(unittest.TestCase):
    """A charted event with no line has no pad (the import takes the pad from a line's first point), so the joins by
    place cannot run: Falcon 9/Optus-X (17 Nov 2024), Progress MS-34 (25 Apr 2026), Starship Flight 8 were listed twice."""

    def build(self, events, launches):
        return catalog.build_index({"events": events}, {"since": "2023-01-01", "sites": SITES, "launches": launches,
                                                         "closures": []}, [], [], NOW)

    def one(self, ev, launches):
        ix = self.build([ev], launches)
        return {**{r["id"]: r for r in ix["records"]}, ev["id"]: of(ix, ev["id"])}

    def test_joins_the_same_vehicle_nearest_in_time(self):
        far = gcat_rec("2026-080", "2026-04-04T09:00:00Z", "Falcon 9", "Starlink 1", "CC", country="US")
        near = gcat_rec("2026-081", "2026-04-02T09:00:00Z", "Falcon 9", "Starlink 2", "CC", country="US")
        recs = self.one(chart_event("hist:n", "2026-04-01T10:00:00Z", "/ Falcon 9 / Optus X", None, None, actor=None),
                        [far, near])
        r = recs["hist:n"]
        self.assertEqual((r["gcat"], r["vehicle"], r["join"]["pass"], r["join"]["hours"]), ("2026-081", "Falcon 9", 4, 23.0))
        self.assertEqual(sum(1 for k in recs if k.startswith("gcat:2026-08")), 2)  # listed once each
        self.assertEqual(catalog.build_index({"events": [chart_event("hist:n", "2026-04-01T10:00:00Z", "Falcon 9", None,
                                                                     None, actor=None)]},
                                             {"since": "2023-01-01", "sites": SITES, "launches": [near], "closures": []},
                                             [], [], NOW)["counts"]["chart_no_pad"], 1)

    def test_a_window_counts_from_its_end_and_nothing_before_it_opens(self):
        g = gcat_rec("2026-090", "2026-04-23T08:29:00Z", "Angara-1.2", "Kosmos", "VOST", country="RU")
        ev = dict(chart_event("hist:w", "2026-04-13T21:00:00Z", "Angara 1.2", "Unk Payload", None, actor="RU"),
                  kind="unknown", day_end=29, window_end_hhmm="2400")
        self.assertEqual(self.one(ev, [g])["hist:w"]["join"]["hours"], 0.0)  # inside 13-29 Apr
        early = dict(ev, time="2026-04-25T21:00:00Z", day_end=30)
        self.assertNotIn("gcat", self.one(early, [g])["hist:w"])  # launched two days before the window opened
        self.assertEqual(catalog.chart_window(dict(ev, day_end=None, window_end_hhmm="1700", time="2025-10-22T09:00:00Z"))[1].hour, 17)

    def test_another_vehicle_country_or_a_return_joins_nothing(self):
        g = gcat_rec("2026-070", "2026-04-01T10:05:00Z", "Falcon 9", "Starlink 9-9", "VSFBS", country="US")
        for ev in (chart_event("hist:a", "2026-04-01T10:00:00Z", "Electron", "Starlink 9-9", None, actor=None),
                   chart_event("hist:b", "2026-04-01T10:00:00Z", "Falcon 9", "Starlink 9-9", None, actor="CN"),
                   chart_event("hist:c", "2026-04-01T10:00:00Z", "Falcon 9", "Dragon Return", None, actor=None)):
            self.assertNotIn("gcat", self.one(ev, [g])[ev["id"]], ev["id"])

    def test_vehicle_names(self):
        self.assertEqual(P.vehicle("RS-24 Yars ICBM"), "Yars (missile)")
        self.assertEqual(P.vehicle("/ Falcon 9 / Optus X"), "Falcon 9")
        self.assertEqual(P.vehicle("Super Heavy Block 1/2"), "Starship")

    def test_delta_iv_variants_keep_their_own_names(self):
        for raw, name in (("Delta 4H", "Delta IV Heavy"), ("Delta 4H B", "Delta IV Heavy"), ("Delta 4H/Star 48BV", "Delta IV Heavy"),
                          ("Delta IV Heavy", "Delta IV Heavy"), ("Delta 4M", "Delta IV Medium"),
                          ("Delta 4M+(4,2)", "Delta IV Medium+ (4,2)"), ("Delta 4M+(5,2) A", "Delta IV Medium+ (5,2)"),
                          ("Delta 4M+(5,4)", "Delta IV Medium+ (5,4)"), ("Delta IV Medium+ (4,2)", "Delta IV Medium+ (4,2)"),
                          ("Delta IV", "Delta IV")):
            self.assertEqual(P.vehicle(raw), name, raw)
        self.assertEqual(P.vehicle("Delta 4925-8"), "Delta 4925-8")  # a Delta II, not a Delta IV


class SiteFixes(unittest.TestCase):
    SITES2 = dict(SITES, JQ={"name": "Jiuquan", "gcat_name": "Jiuquan", "lat": 41.31, "lon": 100.31, "country": "CN"},
                  TYSC={"name": "Taiyuan", "gcat_name": "Taiyuan", "lat": 38.85, "lon": 111.6, "country": "CN"})
    FIX = {"tag": "2026-218", "gcat_site_code": "JQ", "gcat_pad": "LC43/94", "site_code": "TYSC",
           "source": {"publisher": "CGTN", "url": "https://example.org/a", "date": "2026-09-20"}}

    def rec(self, code):
        s = self.SITES2[code]
        g = gcat_rec("2026-218", "2026-09-19T10:50:00Z", "Chang Zheng 2D", "PIESAT 2-13 to 16", "WEN",
                     category="Sat SSO L", inc=97.49)
        return dict(g, site_code=code, pad_name="LC43/94", site={"name": s["gcat_name"], "lat": s["lat"], "lon": s["lon"],
                                                              "country": "CN"})

    def test_fix_applies_while_gcat_gives_the_named_site(self):
        g = self.rec("JQ")
        out, done = catalog.apply_site_fixes([g], self.SITES2, [self.FIX])
        self.assertEqual((out[0]["site_code"], out[0]["site"]["lat"], out[0]["pad_name"]), ("TYSC", 38.85, ""))
        self.assertEqual((out[0]["site_fix"]["gcat_site"], out[0]["site_fix"]["gcat_pad"]), ("Jiuquan", "LC43/94"))
        self.assertEqual((g["site_code"], done), ("JQ", {"applied": ["2026-218"], "stale": []}))  # input untouched

    def test_fix_goes_stale_when_gcat_changes(self):
        out, done = catalog.apply_site_fixes([self.rec("TYSC")], self.SITES2, [self.FIX])
        self.assertNotIn("site_fix", out[0])
        self.assertEqual(done, {"applied": [], "stale": ["2026-218"]})

    def test_record_takes_the_fixed_site(self):
        ledger = {"since": "2023-01-01", "sites": self.SITES2, "launches": [self.rec("JQ")], "closures": []}
        r = catalog.build_index({"events": []}, ledger, [], [], NOW, site_fixes=[self.FIX])["records"][0]
        self.assertEqual((r["site"], r["pad"], r["site_fix"]["publisher"]), ("Taiyuan", [111.6, 38.85], "CGTN"))
        r0 = catalog.build_index({"events": []}, ledger, [], [], NOW)["records"][0]
        self.assertEqual((r0["site"], "site_fix" in r0), ("Jiuquan", False))


class Suborbital(unittest.TestCase):
    """GCAT's suborbital launches and missile firings (LaunchCode S, Y, A, M, L): kinds, orbit, paths and joins."""

    def sub_rec(self, tag, time, kind, site_code, category="Test", vehicle="Black Brant IX", country="US"):
        return dict(gcat_rec(tag, time, vehicle, tag, site_code, category=category, country=country, names=[]),
                    kind=kind, apogee_km=300.0)

    def build(self, events, launches):
        return catalog.build_index({"events": events}, {"since": "2023-01-01", "sites": SITES, "launches": launches,
                                                         "closures": []}, [], [], NOW)

    def test_kinds_and_mission_types(self):
        self.assertEqual(P.launch_kind("orbital"), P.ORBITAL)
        self.assertEqual(P.launch_kind("near-orbital"), P.ORBITAL)
        self.assertEqual(P.launch_kind("suborbital", "Auroral"), P.SUBORBITAL)
        self.assertEqual(P.launch_kind("crewed suborbital", "Tourist Flight"), P.CREWED_SUB)
        self.assertEqual(P.launch_kind("missile", "Weapon"), P.COMBAT_LAUNCH)
        self.assertEqual(P.launch_kind("missile", "Interceptor Weapon"), P.COMBAT_LAUNCH)
        self.assertEqual(P.launch_kind("missile", "Interceptor"), P.MISSILE)
        self.assertEqual(P.launch_kind("lofted missile", "Sat LEO S"), P.LOFTED)
        self.assertEqual(P.kind_mtype(P.COMBAT_LAUNCH, P.TEST), P.COMBAT)
        self.assertEqual(P.kind_mtype(P.SUBORBITAL, "Not classified", "Auroral"), P.SCI)
        self.assertEqual(P.kind_mtype(P.SUBORBITAL, "Not classified", "Hypersonic"), P.TECH)
        self.assertEqual(P.kind_mtype(P.SUBORBITAL, P.MSL, "Hypersonic"), P.MSL)  # a programme's type stays
        self.assertEqual(P.MTYPES[-1], "Not classified")
        self.assertEqual(P.NO_PAYLOAD, "Payload not known")
        self.assertEqual(set(P.KIND_NOTES), set(P.KINDS))

    def test_backfill_reads_every_kind(self):
        sites = {"WI": {"name": "Wallops I", "full_name": "Wallops Flight Facility", "lat": 37.8, "lon": -75.5, "country": "US"},
                 "SUNAN": {"name": "Sunan", "full_name": "Sunan Airport", "lat": 39.3, "lon": 125.7, "country": "KP"}}
        row = lambda tag, code, site, cat="Test", apo="129", inc="-": {
            "Launch_Tag": tag, "Launch_Date": "2025 Feb  4 1600:07", "LaunchCode": code, "LV_Type": "X", "Variant": "-",
            "Flight": "-", "Mission": "-", "Agency": "NASA", "Category": cat, "Launch_Site": site, "Launch_Pad": "-",
            "Apogee": apo, "Range": "1000", "Inc": inc}
        rows = [row("2025-S01", "SS", "WI"), row("2025-U01", "LS", "SUNAN?", "Sat LEO S", "6000", "40"),
                row("2025-M01", "MS", "SUNAN", "Weapon"), row("2025-001", "OS", "WI", "Sat LEO O", "-", "51.6"),
                row("2025-X01", "XS", "WI"), row("2025-Z01", "ZZ", "WI")]
        out = {r["tag"]: r for r in catalog.from_gcat_tables(rows, [], sites, {}, NOW)}
        self.assertEqual(set(out), {"2025-S01", "2025-U01", "2025-M01", "2025-001"})
        self.assertEqual(out["2025-S01"]["kind"], "suborbital")
        self.assertEqual(out["2025-S01"]["apogee_km"], 129.0)
        u = out["2025-U01"]
        self.assertEqual((u["kind"], u["site_code"], u["inc"], u.get("site_uncertain")), ("lofted missile", "SUNAN", None, True))
        self.assertEqual(u["site"]["name"], "Sunan")
        self.assertEqual(out["2025-001"]["inc"], 51.6)
        self.assertNotIn("apogee_km", out["2025-001"])

    def test_missile_tests_go_back_further_than_the_rest(self):
        cols = ("Launch_Tag", "Launch_Date", "LV_Type", "Launch_Site", "LaunchCode", "Category", "Agency")
        rows = [dict(zip(cols, x)) for x in (
            ("2010-S59", "2010 Oct  7 0715", "Bulava", "BELA", "MS", "R&D?", "VMF"), ("2010-S60", "2010 Oct  8", "Scud", "BELA", "MS", "Weapon", "VMF"),
            ("2010-001", "2010 Oct  9", "Rokot", "BELA", "OS", "Sat", "VMF"), ("2008-S01", "2008 Oct  9", "Bulava", "BELA", "MS", "R&D?", "VMF"),
            ("2012-S01", "2012 Oct  9", "Black Brant", "BELA", "SS", "Aeron", "VMF"))]
        sites = {"BELA": {"name": "White Sea", "full_name": "White Sea", "lat": 65.5, "lon": 38.0, "country": "RU"}}
        tags = lambda **kw: [g["tag"] for g in catalog.from_gcat_tables(rows, [], sites, {}, NOW, **kw)]
        self.assertEqual(tags(), ["2012-S01"])
        self.assertEqual(tags(missiles_since="2009-01-01"), ["2010-S59", "2012-S01"])
        m = catalog.merge({"since": "2012-01-01", "missiles_since": "2009-01-01"}, {"since": "2012-01-01"})
        self.assertEqual((m["since"], m["missiles_since"]), ("2012-01-01", "2009-01-01"))
        self.assertNotIn("missiles_since", catalog.merge({"since": "2012-01-01"}))

    def test_record_kind_orbit_and_no_borrowed_path(self):
        # An orbital launch from the same site would lend its inclination to an orbital launch; not to a sounding rocket.
        orb = gcat_rec("2026-010", "2026-01-01T00:00:00Z", "Falcon 9", "Starlink Group 1-1", "VSFBS", inc=53.0, country="US")
        s = self.sub_rec("2026-S01", "2026-02-01T00:00:00Z", "suborbital", "VSFBS", category="Auroral")
        m = self.sub_rec("2026-M01", "2026-02-02T00:00:00Z", "missile", "VSFBS", category="Weapon", vehicle="Minuteman 3")
        recs = {r["id"]: r for r in self.build([], [orb, s, m])["records"]}
        r = recs["gcat:2026-S01"]
        self.assertEqual((r["kind"], r["orbit"], r["mtype"], r["apogee_km"]), (P.SUBORBITAL, "Suborbital", P.SCI, 300.0))
        self.assertNotIn("path", r)
        self.assertEqual((recs["gcat:2026-M01"]["kind"], recs["gcat:2026-M01"]["mtype"]), (P.COMBAT_LAUNCH, P.COMBAT))
        self.assertEqual(recs["gcat:2026-010"]["kind"], P.ORBITAL)

    def test_suborbital_path_to_its_farthest_area(self):
        pad = [-120.61, 34.63]
        area = {"ring": [[-110, 20], [-109, 20], [-109, 21], [-110, 20]], "centroid": [-109.5, 20.5]}
        ev = chart_event("hist:m", "2026-03-01T10:00:00Z", "Minuteman", "GT 250", pad, areas=[area], actor="US")
        g = self.sub_rec("2026-M02", "2026-03-01T10:05:00Z", "missile", "VSFBS", vehicle="Minuteman 3")
        r = of(self.build([ev], [g]), "hist:m")
        self.assertEqual((r["gcat"], r["kind"]), ("2026-M02", P.MISSILE))
        self.assertEqual(r["path"]["kind"], "estimated")
        self.assertIn("suborbital", r["path"]["basis"])
        self.assertLess(r["path"]["nm"], 1100)  # drawn to the area (about 1,040 NM), not past it

    def test_joins_combat_never_suborbital_by_place_only(self):
        far_pad = [110.95, 19.61]  # Wenchang; the GCAT launches below are at Vandenberg
        ev = chart_event("hist:x", "2026-04-01T10:00:00Z", "Unknown", "Unknown", far_pad, actor="US")
        test = self.sub_rec("2026-M03", "2026-04-01T10:30:00Z", "missile", "VSFBS")
        r = of(self.build([ev], [test]), "hist:x")
        self.assertNotIn("gcat", r)  # same country, but 6,000 NM apart: a missile needs to be near in place
        near = chart_event("hist:y", "2026-04-01T10:00:00Z", "Unknown", "Unknown", [-120.6, 34.6], actor="US")
        combat = self.sub_rec("2026-M04", "2026-04-01T10:30:00Z", "missile", "VSFBS", category="Weapon")
        r = of(self.build([near], [combat]), "hist:y")
        self.assertNotIn("gcat", r)  # a missile fired in combat joins no charted event
        self.assertEqual(r["kind"], P.NOT_KNOWN)

    def test_counts_and_kinds_in_the_index(self):
        ix = self.build([], [self.sub_rec("2026-S05", "2026-02-01T00:00:00Z", "crewed suborbital", "VSFBS")])
        self.assertEqual(ix["kinds"], P.KINDS)
        self.assertEqual(ix["counts"]["gcat_kinds"][P.CREWED_SUB], 1)
        self.assertEqual(ix["records"][0]["mtype"], P.CREW)

    def test_merge_keeps_the_baselines_sites(self):
        base = {"sites": {"WI": {"name": "Wallops", "lat": 1, "lon": 2, "region": True}}}
        old = {"sites": {"WI": {"name": "Wallops I", "lat": 1, "lon": 2, "country": "US"}, "X": {"name": "X"}}}
        m = catalog.merge(base, old)
        self.assertEqual(m["sites"]["WI"], {"name": "Wallops", "lat": 1, "lon": 2, "region": True, "country": "US"})
        self.assertIn("X", m["sites"])


if __name__ == "__main__":
    unittest.main()
