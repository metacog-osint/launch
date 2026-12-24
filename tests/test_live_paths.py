"""The Live tab's estimated paths: which live closure areas a scheduled launch's path runs through
(catalog.live_paths) and site_src/livepaths.js, run in Node."""
import json
import pathlib
import shutil
import subprocess
import unittest

from launch import ascent, catalog, live

ROOT = pathlib.Path(__file__).resolve().parents[1]
LP = (ROOT / "site_src" / "livepaths.js").as_uri()
NODE = shutil.which("node")
VANDENBERG = [-120.611, 34.632]
NET = "2026-11-22T12:16:00Z"
WINDOW = {"start": "2026-11-22T12:00:00Z", "end": "2026-11-22T13:30:00Z"}


def area(pad, az, nm, key, windows=None, half=0.2):
    lon, lat = ascent.dest(pad, az, nm)
    ring = [[lon - half, lat - half], [lon + half, lat - half], [lon + half, lat + half], [lon - half, lat + half],
            [lon - half, lat - half]]
    return {"key": key, "source": "cordon-navwarn", "ring": ring, "windows": [WINDOW] if windows is None else windows}


def rec(pad=VANDENBERG, az=155.4, **kw):
    return {"id": "ll2:x", "ll2": "x", "status": "upcoming", "time": NET, "net_precision": "Minute", "pad": list(pad),
            "site": "Vandenberg", "orbit": "LEO", "kind": "Orbital", "actor": "US",
            "path": {"kind": "estimated", "az": az, "nm": 1500, "basis": "the estimate before any live area"}, **kw}


def row(i, a, level="time", launch="x"):
    return {"launch": launch, "area": a["key"], "area_i": i, "area_source": a["source"], "level": level,
            "window": [WINDOW["start"], WINDOW["end"]]}


def roles(r):
    return {c["area"]: c["role"] for c in r["live"]["closures"]}


class LivePathsTest(unittest.TestCase):
    def run_one(self, r, areas, levels=None):
        ms = [row(i, a, (levels or {}).get(a["key"], "time")) for i, a in enumerate(areas)]
        return catalog.live_paths([r], ms, areas, {})

    def test_time_only_areas_on_the_expected_bearing_set_the_path(self):
        areas = [area(VANDENBERG, 156, 104, "a"), area(VANDENBERG, 154, 271, "b"), area(VANDENBERG, 156, 332, "c")]
        r = rec()
        self.assertEqual(self.run_one(r, areas), 1)
        self.assertEqual(set(roles(r).values()), {"path"})
        self.assertAlmostEqual(r["path"]["az"], 156, delta=1)
        self.assertGreater(r["path"]["nm"], 332)
        self.assertIn("closure area", r["path"]["basis"])
        self.assertFalse([k for k in r["path"] if k.startswith("_")])

    def test_a_far_coincidence_draws_nothing_and_keeps_the_estimate(self):
        kourou = [-52.77, 5.24]   # the window holds an Ariane too, 4,000 NM from the area
        areas = [area(kourou, 303, 4077, "far")]
        r = rec(pad=kourou, az=38.3)
        before = dict(r["path"])
        self.assertEqual(self.run_one(r, areas), 0)
        self.assertEqual(r["path"], before)
        self.assertEqual(roles(r), {"far": "coincidence"})
        self.assertIn("NM from the pad", r["live"]["closures"][0]["why"])

    def test_a_time_only_area_off_the_expected_bearing_is_not_on_the_path(self):
        r = rec()
        self.assertEqual(self.run_one(r, [area(VANDENBERG, 250, 400, "off")]), 0)
        self.assertEqual(roles(r), {"off": "coincidence"})
        self.assertIn("off the launch's expected bearing", r["live"]["closures"][0]["why"])

    def test_a_time_only_area_with_no_expected_bearing_is_not_used(self):
        r = rec()
        r.pop("path")
        self.assertEqual(self.run_one(r, [area(VANDENBERG, 155, 400, "a")]), 0)
        self.assertNotIn("path", r)
        self.assertIn("nothing listed for the launch gives an expected bearing", r["live"]["closures"][0]["why"])

    # Vega-C IRIDE 1 (23 Dec 2026): no heading listed, and its notices' areas at 244 and 996 NM on 50 and 44 degrees.
    KOUROU = [-52.77, 5.24]

    def iride(self, path=None, spec=((49.9, 244), (43.9, 997), (325.3, 2096)), **kw):
        areas = [area(self.KOUROU, az, nm, f"a{i}") for i, (az, nm) in enumerate(spec)]
        r = rec(pad=self.KOUROU, site="Kourou", **kw)
        r["path"] = path
        return r, areas

    def test_areas_on_one_line_set_the_path_where_nothing_gives_a_heading(self):
        r, areas = self.iride()
        self.assertEqual(self.run_one(r, areas), 1)
        self.assertEqual(roles(r), {"a0": "path", "a1": "path", "a2": "coincidence"})
        self.assertAlmostEqual(r["path"]["az"], 44.4, delta=2)
        self.assertIn("they lie on one line from the pad", r["path"]["basis"])
        self.assertIn("off the line of the other areas that fit it", r["live"]["closures"][-1]["why"])

    def test_a_line_outranks_an_assumed_bearing_and_not_one_from_an_earlier_launch(self):
        assumed = {"kind": "estimated", "az": 130.0, "nm": 1500, "basis": f"inclination 40\u00b0; {catalog.ASSUMED}"}
        r, areas = self.iride(dict(assumed))
        self.assertEqual(self.run_one(r, areas), 1)
        r, areas = self.iride(dict(assumed, basis="the path of the Vega C of 2026-05-19", borrowed="gcat:2026-109"))
        self.assertEqual(self.run_one(r, areas), 0)
        self.assertEqual(r["path"]["az"], 130.0)

    def test_what_is_no_line(self):
        for why, spec in {"one area": ((49.9, 997),), "one distance": ((49.9, 600), (48.0, 640)),
                          "none far enough": ((49.9, 120), (48.0, 440)), "two headings": ((49.9, 244), (90.0, 997))}.items():
            with self.subTest(why):
                r, areas = self.iride(spec=spec)
                self.assertEqual(self.run_one(r, areas), 0)

    def test_another_launchs_areas_make_no_line(self):
        r, areas = self.iride()
        ms = [row(i, a) for i, a in enumerate(areas)] + [row(1, areas[1], "time and place", launch="other")]
        self.assertEqual(catalog.live_paths([r], ms, areas, {}), 0)

    def test_time_and_place_sets_the_path_off_the_site_estimate(self):
        # Taiyuan's 255-degree drop zone (the Yaogan-50 launches) against a corridor estimate of 172.5
        taiyuan = [111.608, 38.849]
        a = area(taiyuan, 255, 188, "A6107/26 ZLHW")
        r = rec(pad=taiyuan, az=172.5, orbit="Not known")
        self.assertEqual(self.run_one(r, [a], {"A6107/26 ZLHW": "time and place"}), 1)
        self.assertAlmostEqual(r["path"]["az"], 255, delta=1)

    def test_areas_that_bend_give_a_path_through_them(self):
        jiuquan = [100.29, 40.96]
        areas = [area(jiuquan, 112, 506, "a"), area(jiuquan, 102, 1109, "b")]
        r = rec(pad=jiuquan, az=102.7)
        self.run_one(r, areas, {"a": "time and place", "b": "time and place"})
        self.assertEqual(len(r["path"]["via"]), 2)

    # A southward launch from Taiyuan whose areas bend east: 187.5 deg at 335 NM, 182.7 at 1,443 (11 Dec 2026).
    TAIYUAN = [111.608, 38.849]

    def bent(self, orbit="Not known", **far):
        areas = [area(self.TAIYUAN, 187.5, 335, "near"), area(self.TAIYUAN, 184.5, 535, "mid"),
                 area(self.TAIYUAN, 182.7, 1443, "far")]
        r = rec(pad=self.TAIYUAN, az=187.0, orbit=orbit, site="Taiyuan")
        ms = [row(i, a, "time and place") for i, a in enumerate(areas)]
        ms[2].update(far)
        catalog.live_paths([r], ms, areas, {})
        return r["path"]

    def test_a_bent_path_runs_on_at_its_far_areas_corrected_inclination(self):
        p = self.bent(inclination_est=97.5, inclination_n=5)
        self.assertEqual(len(p["via"]), 3)
        # cos 97.5 = cos(14.8 N) x sin(az): 187.8 deg in space at the far area, 191.3 over the ground, where the
        # last leg arrives on about 181; the onward track eases to the reading
        self.assertAlmostEqual(p["az"], 191.3, delta=0.3)
        self.assertEqual(p["inc_est"], 97.5)
        self.assertIn("the inclination that area's bearing gives, about 97.5", p["basis"])
        self.assertIn("no payload inclination is known", p["basis"])
        self.assertNotIn("last leg", p["basis"])

    def test_a_ground_tracks_inclination_sets_the_onward_heading_too(self):
        p = self.bent(inclination_est=97.5, inclination_n=None, track={"inc": 97.5, "north": False})
        self.assertAlmostEqual(p["az"], 191.3, delta=0.3)

    def test_an_uncorrected_reading_leaves_the_last_legs_heading(self):
        for far in ({"inclination_est": 92.1, "inclination_n": 0}, {}):
            p = self.bent(**far)
            self.assertIn("then on the last leg's heading", p["basis"])
            self.assertAlmostEqual(p["az"], 181.2, delta=1.0)

    def test_an_orbit_class_inclination_comes_before_the_areas_reading(self):
        p = self.bent(orbit="SSO / polar", inclination_est=92.0, inclination_n=5)
        self.assertIn("sun-synchronous inclination", p["basis"])
        self.assertNotIn("that area's bearing gives", p["basis"])

    def test_match_rows_say_how_many_launches_corrected_the_reading(self):
        up = [{"id": "x", "name": "LM-4B", "net": NET, "lat": self.TAIYUAN[1], "lon": self.TAIYUAN[0]}]
        a = area(self.TAIYUAN, 182.7, 300, "a")
        plain = live.match(up, [a], [], [])[0]
        self.assertEqual(plain["inclination_n"], 0)
        table = [[self.TAIYUAN[0], self.TAIYUAN[1], 182.0 + k, 97.5] for k in range(3)]
        fixed = live.match(up, [a], [], [], None, table)[0]
        self.assertEqual(fixed["inclination_n"], 3)
        self.assertGreater(fixed["inclination_est"], plain["inclination_est"])

    def test_an_area_at_the_pad_is_marked_and_sets_no_path(self):
        r = rec()
        before = dict(r["path"])
        self.assertEqual(self.run_one(r, [area(VANDENBERG, 0, 5, "pad", half=0.05)], {"pad": "time and place"}), 0)
        self.assertEqual(roles(r), {"pad": "pad"})
        self.assertEqual(r["path"], before)

    def test_a_net_known_only_to_the_day_ties_nothing(self):
        r = rec(net_precision="Day")
        self.assertEqual(self.run_one(r, [area(VANDENBERG, 155, 300, "a")], {"a": "time and place"}), 0)
        self.assertEqual(roles(r), {"a": "coincidence"})
        self.assertIn("known only to the day", r["live"]["closures"][0]["why"])

    def test_a_day_listing_takes_the_areas_the_day_rule_placed(self):
        # Plesetsk, 11 Dec 2026: an Angara-1.2 listed only to the day, its areas open 0600 to 2100 UTC that day.
        r = rec(net_precision="Day", time="2026-11-22T00:00:00Z")
        areas = [area(VANDENBERG, 155, 300, "a"), area(VANDENBERG, 156, 600, "b"), area(VANDENBERG, 155, 450, "other")]
        ms = [{**row(i, a, "time and place"), **({} if a["key"] == "other" else {"long_window": True, "day_listing": True})}
              for i, a in enumerate(areas)]
        self.assertEqual(catalog.live_paths([r], ms, areas, {}), 1)
        self.assertEqual(roles(r), {"a": "path", "b": "path", "other": "coincidence"})
        self.assertAlmostEqual(r["path"]["az"], 156, delta=1.5)
        self.assertIn("the listing gives only the day", r["path"]["basis"])
        self.assertIn("known only to the day", next(c for c in r["live"]["closures"] if c["area"] == "other")["why"])

    def test_an_area_off_the_line_of_the_others_stays_a_coincidence(self):
        areas = [area(VANDENBERG, 155, 300, "a"), area(VANDENBERG, 156, 600, "b"), area(VANDENBERG, 215, 500, "side")]
        r = rec()
        self.run_one(r, areas, {k: "time and place" for k in ("a", "b", "side")})
        self.assertEqual(roles(r), {"a": "path", "b": "path", "side": "coincidence"})
        self.assertIn("off the line", next(c for c in r["live"]["closures"] if c["area"] == "side")["why"])

    def test_only_upcoming_records_change(self):
        r = rec(status="launched")
        self.assertEqual(self.run_one(r, [area(VANDENBERG, 155, 300, "a")]), 0)
        self.assertNotIn("live", r)

    def test_match_names_the_area_by_its_place_in_the_list(self):
        up = [{"id": "x", "name": "F9", "net": NET, "lat": VANDENBERG[1], "lon": VANDENBERG[0]}]
        late = {"start": "2026-11-23T12:00:00Z", "end": "2026-11-23T13:00:00Z"}
        areas = [area(VANDENBERG, 155, 100, "same", [late]), area(VANDENBERG, 155, 200, "same"),
                 area(VANDENBERG, 155, 300, "same")]
        self.assertEqual([m["area_i"] for m in live.match(up, areas, [], [])], [1, 2])

    def test_build_index_gives_history_and_live_the_same_path(self):
        up = {"id": "x", "name": "Falcon 9 | NROL", "net": NET, "net_precision": "Minute", "status": "Go",
              "provider_countries": ["US"], "vehicle": "Falcon 9", "mission": "NROL", "orbit": "SSO", "pad": "SLC-4E",
              "location": "Vandenberg SFB, CA, USA", "lat": VANDENBERG[1], "lon": VANDENBERG[0]}
        a = area(VANDENBERG, 190, 400, "a")
        ix = catalog.build_index({"events": []}, {"since": "2023-01-01", "sites": {}, "launches": [], "closures": []},
                                 [up], [], "2026-11-21T00:00:00Z",
                                 live={"matches": [row(0, a, "time and place")], "areas": [a]})
        r = next(x for x in ix["records"] if x["status"] == "upcoming")
        self.assertEqual(roles(r), {"a": "path"})
        self.assertAlmostEqual(r["path"]["az"], 190, delta=1)
        self.assertEqual(ix["counts"]["paths"]["live"], 1)


class FarAreaFromPastLaunchesTest(unittest.TestCase):
    """launch-1.6: a live path through near areas alone runs on toward where earlier launches with the same near
    areas had their farthest area (catalog.analog_far)."""
    TAIYUAN = [111.608, 38.849]

    def flown(self, tag, time, near=(187.0, 335), far=(182.7, 1443), pad=None, vehicle="LM-4B", kind="Orbital"):
        pad = pad or self.TAIYUAN
        path = catalog.infer_path(pad, "Taiyuan", [], areas=[{"azimuth": near[0], "downrange_nm": near[1]},
                                                             {"azimuth": far[0], "downrange_nm": far[1]}])
        return {"id": "gcat:" + tag, "status": "launched", "kind": kind, "time": time, "pad": list(pad),
                "site": "Taiyuan", "vehicle": vehicle, "path": path}

    def live(self, donors, areas=None, **kw):
        areas = areas or [area(self.TAIYUAN, 187.0, 335, "near")]
        r = rec(pad=self.TAIYUAN, az=187.0, orbit="Not known", site="Taiyuan", **kw)
        recs = donors + [r]
        catalog.live_paths(recs, [row(i, a, "time and place") for i, a in enumerate(areas)], areas, {})
        self.assertFalse([k for x in recs for k in (x.get("path") or {}) if k.startswith("_")])
        return r

    def test_the_far_point_of_earlier_launches_with_the_same_near_area_is_added(self):
        donors = [self.flown("2024-001", "2024-03-01T03:00:00Z", far=(182.0, 1440)),
                  self.flown("2025-001", "2025-03-01T03:00:00Z", far=(182.7, 1443)),
                  self.flown("2026-001", "2026-03-01T03:00:00Z", far=(183.4, 1450))]
        p = self.live(donors)["path"]
        want = ascent.dest(self.TAIYUAN, 182.7, 1443)
        self.assertEqual(len(p["via"]), 2)
        self.assertAlmostEqual(p["via"][-1][0], want[0], delta=0.05)   # the median of the three far points
        self.assertAlmostEqual(p["via"][-1][1], want[1], delta=0.05)
        self.assertEqual(p["analog"]["launches"], ["gcat:2024-001", "gcat:2025-001", "gcat:2026-001"])
        self.assertEqual(p["analog"]["point"], p["via"][-1])
        self.assertGreater(p["nm"], 1443)
        self.assertIn("the last 3 earlier launches from this site", p["basis"])
        self.assertIn("LM-4B of 2025-03-01 (gcat:2025-001)", p["basis"])
        self.assertIn("not a notice", p["basis"])
        # the leg leaves the near area east of the line from the pad through it, as those launches did
        near = ascent.dest(self.TAIYUAN, 187.0, 335)
        leg = catalog.history.bearing(near[1], near[0], p["via"][-1][1], p["via"][-1][0])
        self.assertLess(leg, ascent.final_bearing(self.TAIYUAN, near) - 3)

    def test_one_earlier_launch_is_enough_and_only_the_last_three_count(self):
        p = self.live([self.flown("2025-001", "2025-03-01T03:00:00Z")])["path"]
        self.assertEqual(p["analog"]["launches"], ["gcat:2025-001"])
        self.assertIn("an earlier launch from this site", p["basis"])
        four = [self.flown(f"202{k}-001", f"202{k}-03-01T03:00:00Z") for k in (2, 3, 4, 5)]
        self.assertEqual(self.live(four)["path"]["analog"]["launches"], ["gcat:2023-001", "gcat:2024-001", "gcat:2025-001"])

    def test_a_launch_that_does_not_match_is_no_analog(self):
        other_site = ascent.dest(self.TAIYUAN, 90, 200)
        for d in (self.flown("a", "2025-03-01T03:00:00Z", near=(190.5, 335)),            # near area 20 NM away
                  self.flown("b", "2027-03-01T03:00:00Z"),                                # flown after this launch's NET
                  self.flown("c", "2025-03-01T03:00:00Z", pad=other_site),                # another site
                  self.flown("d", "2025-03-01T03:00:00Z", kind="Suborbital rocket"),      # not an orbital launch
                  self.flown("e", "2025-03-01T03:00:00Z", near=(187.0, 250), far=(187.0, 335))):   # nothing farther out
            p = self.live([d])["path"]
            self.assertNotIn("analog", p, d["id"])
            self.assertNotIn("via", p, d["id"])
            self.assertAlmostEqual(p["az"], 187.0, delta=0.5)
            self.assertIn("no earlier launch from this site had an area within 10 NM of the farthest", p["basis"])
            self.assertIn("nothing is added beyond them", p["basis"])

    def test_the_farthest_live_point_has_to_match(self):
        areas = [area(self.TAIYUAN, 187.0, 335, "near"), area(self.TAIYUAN, 184.5, 535, "mid")]
        one = self.flown("2025-001", "2025-03-01T03:00:00Z")                      # no area near 535 NM
        self.assertNotIn("analog", self.live([one], areas)["path"])
        # launch-1.75: an area near the farthest live point is enough; the nearer one need not match
        apart = catalog.infer_path(self.TAIYUAN, "Taiyuan", [], areas=[
            {"azimuth": 190.5, "downrange_nm": 335}, {"azimuth": 184.5, "downrange_nm": 535},
            {"azimuth": 182.7, "downrange_nm": 1443}])
        p = self.live([{**one, "id": "gcat:2025-003", "path": apart}], areas)["path"]
        self.assertEqual(p["analog"]["launches"], ["gcat:2025-003"])
        self.assertIn("of the farthest of these", p["basis"])
        path = catalog.infer_path(self.TAIYUAN, "Taiyuan", [], areas=[
            {"azimuth": 187.0, "downrange_nm": 335}, {"azimuth": 184.5, "downrange_nm": 535},
            {"azimuth": 182.7, "downrange_nm": 1443}])
        both = {**one, "id": "gcat:2025-002", "path": path}
        p = self.live([both], areas)["path"]
        self.assertEqual(p["analog"]["launches"], ["gcat:2025-002"])
        mid = ascent.dest(self.TAIYUAN, 184.5, 535)
        self.assertEqual(len(p["via"]), 2)             # the two live areas lie on one line: its last point, then the far point
        self.assertAlmostEqual(p["via"][0][1], mid[1], delta=0.05)
        self.assertIn("2 areas, 335-535 NM out", p["basis"])

    def test_a_live_path_that_reaches_as_far_as_past_launches_gains_nothing(self):
        areas = [area(self.TAIYUAN, 187.0, 335, "near"), area(self.TAIYUAN, 182.7, 1443, "far")]
        p = self.live([self.flown("2025-001", "2025-03-01T03:00:00Z")], areas)["path"]
        self.assertNotIn("analog", p)
        self.assertEqual(len(p["via"]), 2)
        self.assertIn("so the path bends", p["basis"])

    def test_a_suborbital_launch_takes_no_far_point(self):
        r = self.live([self.flown("2025-001", "2025-03-01T03:00:00Z")], kind="Suborbital rocket")
        self.assertNotIn("analog", r["path"])
        self.assertIn("a suborbital flight", r["path"]["basis"])
        self.assertNotIn("no earlier launch", r["path"]["basis"])

    def test_the_median_point_holds_across_the_date_line(self):
        pad = [177.87, -39.26]
        donors = [{"id": f"g{k}", "time": f"202{k}-01-01T00:00:00Z", "pad": pad,
                   "path": {"_pts": [ascent.dest(pad, 100, 100), [lon, -42.0]]}}
                  for k, lon in ((1, 179.6), (2, -179.9), (3, -179.4))]
        pf, hits = catalog.analog_far(pad, [ascent.dest(pad, 100, 100)], "2026-01-01T00:00:00Z", donors)
        self.assertEqual(pf, [-179.9, -42.0])
        self.assertEqual(len(hits), 3)
        self.assertIsNone(catalog.analog_far(pad, [], None, donors))

    def test_history_paths_carry_no_internal_keys_after_a_build(self):
        up = {"id": "x", "name": "LM-4B | X", "net": NET, "net_precision": "Minute", "status": "Go",
              "provider_countries": ["CN"], "vehicle": "LM-4B", "mission": "X", "orbit": "SSO", "pad": "LC-9",
              "location": "Taiyuan", "lat": self.TAIYUAN[1], "lon": self.TAIYUAN[0]}
        a = area(self.TAIYUAN, 187.0, 335, "a")
        ix = catalog.build_index({"events": []}, {"since": "2023-01-01", "sites": {}, "launches": [], "closures": []},
                                 [up], [], "2026-11-21T00:00:00Z",
                                 live={"matches": [row(0, a, "time and place")], "areas": [a]})
        r = next(x for x in ix["records"] if x["status"] == "upcoming")
        self.assertFalse([k for k in r["path"] if k.startswith("_")])
        self.assertIn("nothing is added beyond them", r["path"]["basis"])


STARBASE = [-97.158, 25.997]
FLIGHT16_NET = "2026-12-20T21:00:00Z"
F16_WINDOW = {"start": "2026-12-20T20:30:00Z", "end": "2026-12-20T23:00:00Z"}


class PlausibleAscentTest(unittest.TestCase):
    """Starship Flight 16 as Launch read it from 18 Dec 2026 21:56 UTC: its estimate before any live area was the
    north-going branch of 30.5 deg (72.5 deg, assumed), so the time-only areas along its real ascent (104-116 deg) lay
    off that bearing, and of the two areas tied by time and place the farther, a booster's area off Baja 1,121 NM out
    on 285.6 deg, drew the path west. Every earlier launch from the pad had flown 96-100 deg."""

    def flown(self, n=3, az=(97.0, 99.0, 98.0)):
        out = []
        for k in range(n):
            pts = [ascent.dest(STARBASE, az[k % len(az)], nm) for nm in (120, 400, 900)]
            out.append({"id": f"gcat:2025-U0{k}", "status": "launched", "time": f"2025-0{k + 1}-01T00:00:00Z",
                        "kind": "Orbital", "pad": list(STARBASE), "site": "Starbase",
                        "path": {"kind": "estimated", "az": az[k % len(az)], "nm": 1035, "_pts": pts}})
        return out

    def scheduled(self, az=72.5, basis=f"payload inclination 30.5° (borrowed) from the pad's latitude; {catalog.ASSUMED}"):
        return {"id": "ll2:f16", "ll2": "f16", "status": "upcoming", "time": FLIGHT16_NET, "net_precision": "Second",
                "pad": list(STARBASE), "site": "Starbase", "orbit": "LEO", "kind": "Orbital", "actor": "US",
                "vehicle": "Starship", "path": {"kind": "estimated", "az": az, "nm": 1500, "basis": basis}}

    def areas(self):
        spec = [("navarea-iv-2021-26", 108.9, 107, "time"), ("B5979/26 MMFR area 1", 114.9, 151, "time and place"),
                ("A4637/26 MUFH area 1", 107.9, 790, "time"), ("B5691/26 MMFR", 285.6, 1121, "time and place"),
                ("A0794/26 MDCS", 105.5, 1593, "time"), ("A0119/26 FIMM", 89.9, 10290, "time and place")]
        out, ms = [], []
        for i, (key, az, nm, level) in enumerate(spec):
            a = area(STARBASE, az, nm, key, windows=[F16_WINDOW])
            out.append(a)
            ms.append({"launch": "f16", "area": key, "area_i": i, "area_source": a["source"], "level": level,
                       "window": [F16_WINDOW["start"], F16_WINDOW["end"]]})
        return out, ms

    def test_flight_16_no_longer_runs_west(self):
        flown = self.flown()
        for d in flown:
            d["inc"] = 26.4
        r = self.scheduled()
        r["path"].update({"_by": "inc", "_inc": 30.5})
        recs = flown + [r]
        catalog.corridor_branches(recs)     # build_index: before the live areas are read
        r["path"].pop("_by"), r["path"].pop("_inc")
        a, ms = self.areas()
        self.assertEqual(catalog.live_paths(recs, ms, a, {}), 1)
        first = catalog._expected_az(r)
        self.assertTrue(100 <= first <= 120, first)
        rows = {c["area"]: c for c in r["live"]["closures"]}
        self.assertEqual(rows["B5691/26 MMFR"]["role"], "coincidence")
        self.assertIn("set aside: outside the pad's flown corridor (97-99°, from 3 launches",
                      rows["B5691/26 MMFR"]["why"])
        for k in ("navarea-iv-2021-26", "B5979/26 MMFR area 1", "A4637/26 MUFH area 1", "A0794/26 MDCS"):
            self.assertEqual(rows[k]["role"], "path", k)
        self.assertIn("1 outside the pad's flown corridor", r["path"]["basis"])
        self.assertFalse([k for k in r["path"] if k.startswith("_")])

    def test_the_far_area_off_the_corridor_draws_nothing_even_on_the_assumed_bearing(self):
        recs = self.flown() + [self.scheduled()]        # 72.5 deg, as on 18 Dec: the time-only areas stay off
        a, ms = self.areas()
        catalog.live_paths(recs, ms, a, {})
        # the line its areas share (launch-1.68; it flew 112.4), not B5691 off Baja
        self.assertAlmostEqual(recs[-1]["path"]["az"], 113.0, delta=0.5)

    def test_areas_near_the_launchs_expected_bearing_are_never_set_aside(self):
        # a station launch on a heading the pad's few launches read from their areas have not flown
        recs = self.flown() + [self.scheduled(az=46.0, basis="space station inclination 51.6° from the pad's latitude; "
                                                             "direction from the site's closure history")]
        a = [area(STARBASE, 46.0, 250, "ne", windows=[F16_WINDOW]), area(STARBASE, 47.0, 600, "ne2", windows=[F16_WINDOW])]
        ms = [{"launch": "f16", "area": x["key"], "area_i": i, "area_source": x["source"], "level": "time and place",
               "window": [F16_WINDOW["start"], F16_WINDOW["end"]]} for i, x in enumerate(a)]
        catalog.live_paths(recs, ms, a, {})
        self.assertEqual(set(roles(recs[-1]).values()), {"path"})

    def test_a_pad_with_too_little_history_takes_the_line_its_areas_share(self):
        recs = self.flown(n=catalog.CORRIDOR_MIN - 1) + [self.scheduled()]
        a, ms = self.areas()
        catalog.live_paths(recs, ms, a, {})
        r = recs[-1]
        self.assertAlmostEqual(r["path"]["az"], 113.0, delta=0.5)   # 285.6 as Launch drew it on 18 Dec
        self.assertEqual({c["area"]: c["role"] for c in r["live"]["closures"]}["B5691/26 MMFR"], "coincidence")

    def test_the_corridor_is_read_from_launches_before_this_one_only(self):
        later = self.flown()
        for d in later:
            d["time"] = "2027-01-01T00:00:00Z"
        self.assertIsNone(catalog.pad_corridor(STARBASE, FLIGHT16_NET, catalog.flown_bearings(later)))
        cor = catalog.pad_corridor(STARBASE, FLIGHT16_NET, catalog.flown_bearings(self.flown(az=(97.0, 117.0, 98.0))))
        self.assertEqual((cor["n"], cor["words"]), (3, "97-98°, 117°"))
        self.assertAlmostEqual(catalog.corridor_off(cor, 285.6), 168.6, places=6)

    def test_an_assumed_branch_takes_the_one_flown_from_the_pad(self):
        opts, _ = catalog.branches(STARBASE[1], 30.5)
        north = min(opts, key=lambda o: catalog._adiff(o, 0))
        r = self.scheduled(az=north)
        r["path"].update({"_by": "inc", "_inc": 30.5, "basis": f"payload inclination 30.5° (GCAT) from the pad's "
                                                               f"latitude; {catalog.ASSUMED}"})
        flown = self.flown()
        self.assertEqual(catalog.corridor_branches(flown + [r]), 0)     # no launch from there to about 30.5 deg
        for d in flown:
            d["inc"] = 26.4
        self.assertEqual(catalog.corridor_branches(flown + [r]), 1)
        self.assertTrue(100 <= r["path"]["az"] <= 115, r["path"]["az"])
        self.assertIn("the branch launches from this pad to within 5° of that inclination have flown (97-99°, from 3 "
                      "launches", r["path"]["basis"])
        self.assertNotIn("assumed", r["path"]["basis"])

    def test_a_pad_that_flies_both_ways_takes_the_branch_flown_to_that_inclination(self):
        cape = [-80.577, 28.561]
        opts, _ = catalog.branches(cape[1], 43.0)       # about 42 and 139 deg; the Cape has flown both
        flown = []
        for k, (az, inc) in enumerate([(44.0, 51.6), (45.0, 51.6), (139.0, 43.0), (140.0, 43.0), (88.0, 28.5)]):
            flown.append({"pad": cape, "time": f"2025-0{k + 1}-01T00:00:00Z", "id": f"g{k}", "inc": inc,
                          "az": [az]})
        best, why = catalog.flown_branch(cape, 43.0, "2026-01-01T00:00:00Z", flown)
        self.assertEqual(best, max(opts))
        self.assertIn("to within 5° of that inclination have flown (139-140°, from 2 launches", why)
        # no launch to about that inclination: the pad's corridor alone decides nothing
        self.assertIsNone(catalog.flown_branch(cape, 43.0, "2026-01-01T00:00:00Z", flown[:2] + flown[4:]))

    def test_the_line_never_turns_back_on_itself(self):
        # out east 300 and 600 NM, then a farthest point back toward the pad: the point it turns back to goes (a
        # sharp turn alone keeps the farthest and drops the one before it)
        pts = [ascent.dest(STARBASE, 100, 300), ascent.dest(STARBASE, 100, 600)]
        kept, out = ascent.route(STARBASE, pts + [ascent.dest(STARBASE, 104, 350)])
        self.assertEqual((kept, out), (pts, 1))


SCRIPT = """
import * as L from %s;
const closure = (i, role) => ({ i, role, area: "A" + i });
const path = { az: 155, nm: 400, basis: "b" };
const on = { id: "ll2:b", status: "upcoming", time: "2026-11-24T00:00:00Z", pad: [0, 0], path, live: { closures: [closure(1, "path"), closure(2, "pad"), closure(3, "coincidence")] } };
const soon = { id: "ll2:a", status: "upcoming", time: "2026-11-23T00:00:00Z", pad: [0, 0], path, live: { closures: [closure(1, "path")] } };
const none = { id: "ll2:c", status: "upcoming", time: "2026-11-22T00:00:00Z", pad: [0, 0], path, live: { closures: [closure(4, "coincidence")] } };
const bare = { id: "ll2:d", status: "upcoming", time: "2026-11-22T00:00:00Z", pad: [0, 0], path };
const flown = { ...on, id: "gcat:z", status: "launched" };
const tied = L.tiedAreas([on, soon, none, bare, flown]);
const week = (time, id, status = "launched") => ({ id, status, time });
const now = "2026-11-21T12:00:00Z";
const out = {
  has: [on, soon, none, bare, flown, null].map(L.hasLivePath),
  trackInc: [{ inc: 53, path: { inc_est: 97.5 } }, { path: { inc_est: 97.5 } }, { path }, null].map(L.trackInc),
  records: L.livePathRecords([on, none, soon]).map((r) => r.id),
  tied: [...tied.keys()].sort(),
  first: tied.get(1).map((r) => r.id),
  pad: tied.get(2).map((r) => r.id),
  past: L.pastWeek([week("2026-11-14T12:00:00Z", "edge"), week("2026-11-14T11:59:59Z", "old"), week("2026-11-21T04:20:00Z", "new"),
    week("2026-11-18T22:51:00Z", "mid"), week("2026-11-21T12:00:01Z", "later"), week("2026-11-20T00:00:00Z", "up", "upcoming"), { id: "no-time", status: "launched" }], now).map((r) => r.id),
  bad: L.pastWeek([week("2026-11-20T00:00:00Z", "x")], "not a date"),
  href: L.historyHref({ id: "ll2:7b d" }),
  grouped: L.groupMatches([
    { launch: "u", launch_name: "U", net: "2026-11-29T04:39:00Z", area: "nav", area_i: 0, level: "time and place", distance_nm: 287, azimuth: 154.3 },
    { launch: "u", launch_name: "U", net: "2026-11-29T04:39:00Z", area: "nav", area_i: 1, level: "time and place", distance_nm: 65, azimuth: 152.5 },
    { launch: "u", launch_name: "U", net: "2026-11-29T04:39:00Z", area: "nav", area_i: 2, level: "time", distance_nm: 360, azimuth: 155.1 },
    { launch: "c", launch_name: "C", net: "2026-11-29T03:50:00Z", area: "nav", area_i: 0, level: "time", distance_nm: 5592, azimuth: 40.8 },
    { launch: "c", launch_name: "C", net: "2026-11-29T03:50:00Z", area: "far", area_i: 3, level: "time", distance_nm: 8000, azimuth: 320, named: null, track: null },
    { launch: "c", launch_name: "C", net: "2026-11-29T03:50:00Z", area: "named", area_i: 4, level: "time", distance_nm: 8000, azimuth: 320, named: "C-1", named_by: "mission" },
    { launch: "c", launch_name: "C", net: "2026-11-29T03:50:00Z", area: "near", area_i: 5, level: "time", distance_nm: 900, azimuth: 120 },
  ], [{ label: "A" }, { label: "B" }, { label: "C" }, {}, {}, {}]).map((r) => [r.launch, r.area, r.level, r.parts.join(""), r.nm.join("-"), r.az.join("-"), r.area_is.join(","), r.also.join(","), r.far]),
};
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class LivePathsJsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % json.dumps(LP)],
                           capture_output=True, text=True, timeout=60)
        if r.returncode:
            raise AssertionError(r.stderr)
        cls.o = json.loads(r.stdout)

    def test_a_path_needs_a_closure_on_it(self):
        self.assertEqual(self.o["has"], [True, True, False, False, False, False])
        self.assertEqual(self.o["trackInc"], [{"inc": 53, "incFrom": "payloads"}, {"inc": 97.5, "incFrom": "areas"},
                                              {"inc": None}, {"inc": None}])
        self.assertEqual(self.o["records"], ["ll2:b", "ll2:a"])

    def test_tied_areas_are_those_on_a_path_or_at_its_pad(self):
        self.assertEqual(self.o["tied"], [1, 2])
        self.assertEqual(self.o["first"], ["ll2:a", "ll2:b"])   # soonest first: it sets the area's colour
        self.assertEqual(self.o["pad"], ["ll2:b"])

    def test_past_week_is_newest_first_and_bounded(self):
        self.assertEqual(self.o["past"], ["new", "mid", "edge"])
        self.assertEqual(self.o["bad"], [])

    def test_history_link_is_encoded(self):
        self.assertEqual(self.o["href"], "#history?sel=ll2%3A7b%20d")

    def test_matches_fold_by_notice_and_far_time_only_is_marked(self):
        """24 Nov 2026: NAVAREA XII 836/26's three parts were three rows (and three feed items sharing one id)."""
        g = {(r[0], r[1]): r for r in self.o["grouped"]}
        self.assertEqual(len(self.o["grouped"]), 5)
        self.assertEqual(g[("u", "nav")][2:], ["time and place", "ABC", "65-360", "152.5-155.1", "1,0,2", "", False])
        self.assertEqual(g[("c", "nav")][7:], ["U", True])     # time only, far, and the notice fits U in place
        self.assertTrue(g[("c", "far")][8])
        self.assertFalse(g[("c", "named")][8])                # a notice that names the launch never folds away
        self.assertFalse(g[("c", "near")][8])
        self.assertEqual([r[0] for r in self.o["grouped"]], ["c", "c", "c", "c", "u"])   # by NET


if __name__ == "__main__":
    unittest.main()
