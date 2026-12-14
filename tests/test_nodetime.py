"""The plane a launch window points at (launch/nodetime.py). Offline."""
import unittest
from datetime import datetime, timedelta, timezone

from launch import nodetime as nt

T0 = datetime(2026, 11, 29, 3, 53, tzinfo=timezone.utc)
PAD = [111.608, 38.849]   # Taiyuan LC9 (GCAT's launch point)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def made_set(t, offset_min, days_after=2.0, inc=97.5, desc=True, n=15.2):
    """An element set whose node, carried back to `t`, is the geometric node plus `offset_min`."""
    g = nt.geom_node(PAD[1], PAD[0], inc, t, desc) + offset_min / nt.MIN_PER_DEG
    ep = t + timedelta(days=days_after)
    raan = (g + nt.node_rate_deg_day(n, 0.001, inc) * days_after) % 360
    return {"epoch": ep.strftime("%Y-%m-%dT%H:%M:%S.%f"), "n": n, "e": 0.001, "i": inc, "raan": raan}


def rec(tag, t, vehicle="LM-2D"):
    return {"gcat": tag, "time": iso(t), "time_basis": "time", "pad": PAD, "site": "Taiyuan", "vehicle": vehicle}


class Geometry(unittest.TestCase):
    def test_gmst_j2000(self):
        # GMST at 2000-01-01 12:00 UT1 is 280.46061837 degrees.
        self.assertAlmostEqual(nt.gmst_deg(datetime(2000, 1, 1, 12, tzinfo=timezone.utc)), 280.4606, places=3)

    def test_mean_sun_is_mean_solar_time(self):
        # Mean solar time at Greenwich is UT: the sidereal angle less the mean Sun's right ascension, plus 12 h, all
        # year round. The apparent Sun would be up to 16 min off.
        for day in range(0, 365, 15):
            t = datetime(2026, 1, 1, 6, tzinfo=timezone.utc) + timedelta(days=day)
            lmt = (12 + (nt.gmst_deg(t) - nt.mean_sun_deg(t)) / 15) % 24
            self.assertAlmostEqual(lmt, 6.0, delta=0.005, msg=str(t))

    def test_published_local_time(self):
        # Taiyuan, 11 Dec 2026 (GCAT 2026-280): the first set's node at liftoff. Mean solar time 10:30; the apparent
        # Sun gave 10:37.
        self.assertEqual(nt.hhmm(nt.local_time_h(57.368, datetime(2026, 12, 11, 3, 11, tzinfo=timezone.utc))), "10:30")

    def test_sun_synchronous_rate(self):
        # About 500 km at 97.4 degrees turns with the Sun: 360/365.2422 = 0.9856 degrees a day eastward.
        self.assertAlmostEqual(nt.node_rate_deg_day(15.22, 0.001, 97.4), 0.9856, delta=0.02)

    def test_branches_differ(self):
        a = nt.geom_node(PAD[1], PAD[0], 97.5, T0, False)
        d = nt.geom_node(PAD[1], PAD[0], 97.5, T0, True)
        self.assertGreater(abs(nt._wrap(a - d)), 150)
        self.assertIsNone(nt.geom_node(60.0, 0.0, 45.0, T0, False))   # beyond the inclination's reach

    def test_descending_from_azimuth(self):
        self.assertTrue(nt.descending(190))
        self.assertFalse(nt.descending(350))
        self.assertFalse(nt.descending(45))

    def test_ltdn_moves_a_minute_a_minute(self):
        g1 = nt.geom_node(PAD[1], PAD[0], 97.5, T0, True)
        g2 = nt.geom_node(PAD[1], PAD[0], 97.5, T0 + timedelta(minutes=10), True)
        dl = (nt.local_time_h(g2, T0 + timedelta(minutes=10)) - nt.local_time_h(g1, T0)) * 60
        self.assertAlmostEqual(dl, 10.0, delta=0.1)


class Samples(unittest.TestCase):
    def test_sample_recovers_offset(self):
        s = nt.sample(rec("2026-270", T0), made_set(T0, 6.0, days_after=30))
        self.assertEqual(s["branch"], "south")
        self.assertEqual(s["corridor"], "SSO south")
        self.assertAlmostEqual(s["offset_min"], 6.0, delta=0.05)
        self.assertEqual(s["node_kind"], "LTDN")

    def test_sample_refusals(self):
        self.assertIsNone(nt.sample(rec("x", T0), made_set(T0, 6.0, days_after=nt.MAX_SPAN_D + 1)))
        self.assertIsNone(nt.sample(rec("x", T0) | {"time_basis": "day"}, made_set(T0, 6.0)))
        self.assertIsNone(nt.sample(rec("x", T0), made_set(T0, 6.0, days_after=-1)))

    def test_calibrate_and_backtest(self):
        offs = [5.6, 6.2, 7.2, 5.4, 6.6, 6.0]
        samples = [nt.sample(rec(f"2026-{i:03d}", T0 - timedelta(days=10 * i), "LM-6C" if i % 2 else "LM-2D"),
                             made_set(T0 - timedelta(days=10 * i), o)) for i, o in enumerate(offs)]
        table = nt.calibrate(samples)
        row = table["Taiyuan|*|SSO south"]
        self.assertEqual(row["count"], 6)
        self.assertTrue(row["usable"])
        self.assertAlmostEqual(row["offset_min"], 6.1, delta=0.15)
        self.assertNotIn("Taiyuan|LM-2D|SSO south", table)   # 3 samples: under MIN_SAMPLES
        bt = nt.backtest(samples)
        self.assertEqual(bt["by_site"]["Taiyuan|SSO south"]["count"], 6)
        self.assertLess(bt["by_site"]["Taiyuan|SSO south"]["median_abs_min"], 1.0)

    def test_family_apart_from_the_pool(self):
        # The pool of 14 Dec 2026: LM-4's one sample stands 10.8 min from the other families' median.
        offs = [("LM-2C", 6.22), ("LM-6C", 4.53), ("LM-2D", 7.22), ("LM-2D", 7.85), ("LM-6C", 5.57), ("LM-4B", 17.04)]
        samples = [nt.sample(rec(f"2026-{i:03d}", T0 - timedelta(days=10 * i), v),
                             made_set(T0 - timedelta(days=10 * i), o)) for i, (v, o) in enumerate(offs)]
        table = nt.calibrate(samples)
        row = table["Taiyuan|*|SSO south"]
        self.assertEqual((row["count"], row["families"]), (5, ["LM-2C", "LM-2D", "LM-6C"]))
        self.assertAlmostEqual(row["offset_min"], 6.22, delta=0.05)
        self.assertAlmostEqual(row["apart"]["LM-4"], 17.04, delta=0.05)
        self.assertIsNone(nt.lookup(table, "Taiyuan", "Long March 4B", "SSO south"))
        self.assertIs(nt.lookup(table, "Taiyuan", "Long March 2D", "SSO south"), row)
        self.assertIsNone(nt.lookup(table, "Taiyuan", "Long March 6A", "SSO south"))   # no sample of its own here
        own = nt.calibrate(samples + [dict(samples[-1], launch=f"x{i}") for i in range(4)])
        self.assertEqual(nt.lookup(own, "Taiyuan", "LM-4C", "SSO south")["vehicle"], "LM-4")   # five: its own key

    def test_wide_spread_not_usable(self):
        offs = [0, 10, -10, 20, -20]
        samples = [nt.sample(rec(f"2026-{i:03d}", T0 - timedelta(days=i)), made_set(T0 - timedelta(days=i), o))
                   for i, o in enumerate(offs)]
        self.assertFalse(nt.calibrate(samples)["Taiyuan|*|SSO south"]["usable"])

    def test_names(self):
        self.assertEqual(nt.family("Chang Zheng 4B"), "LM-4")
        self.assertEqual(nt.family("Long March 6A"), "LM-6A")
        self.assertEqual(nt.family("LM-2D"), "LM-2D")
        self.assertEqual(nt.series("YAOGAN-40 01 OBJECT A"), "YAOGAN")
        self.assertEqual(nt.series("ZIYUAN 3-04"), "ZIYUAN")
        self.assertEqual(nt.series("SATELIOT_3"), "SATELIOT")
        self.assertEqual(nt.series("2026-270A"), "(no name yet)")


class Stores(unittest.TestCase):
    SNAP = {"generated_at": "2026-12-10T23:30:00Z",
            "launches": [{"launch_tag": "2026-270", "time": iso(T0), "time_uncertain": False, "vehicle": "Chang Zheng 6C",
                          "site_code": "TYSC", "pad": "LC9", "outcome": "success",
                          "site": {"name": "Taiyuan", "lat": 38.85, "lon": 111.6}}],
            "payload_sets": {"by_launch": {"2026-270": [
                {"norad": "1", "name": "2026-270B", "cospar": "2026-270B", "gcat_payload": True,
                 "elements": made_set(T0, 6.0, days_after=3)},
                {"norad": "2", "name": "2026-270A", "cospar": "2026-270A", "gcat_payload": True,
                 "elements": made_set(T0, 6.0, days_after=1)}]}}}

    def test_read_and_merge_keep_earliest(self):
        sets = nt.read_sets(self.SNAP)
        self.assertEqual(len(sets), 1)
        self.assertEqual(sets[0]["object"]["cospar"], "2026-270A")
        later = [dict(sets[0], elements=made_set(T0, 6.0, days_after=9))]
        doc = nt.merge_sets([{"sets": sets}], later, "now")
        self.assertEqual(doc["n"], 1)
        self.assertEqual(doc["sets"][0]["elements"]["epoch"], sets[0]["elements"]["epoch"])

    def test_store_samples_use_gcat_pad(self):
        store = nt.merge_sets([], nt.read_sets(self.SNAP), "now")
        pads = [{"code": "LC9", "lon": PAD[0], "lat": PAD[1], "name": "LC9"}]
        out = nt.store_samples(store, pads, {"Taiyuan": PAD})
        self.assertEqual(out[0]["site"], "Taiyuan")
        self.assertEqual(out[0]["vehicle"], "LM-6C")
        self.assertAlmostEqual(out[0]["offset_min"], 6.0, delta=0.05)
        self.assertEqual(out[0]["basis"], "first set")

    def test_combine_prefers_first_set(self):
        base = [{"launch": "a", "time": "1", "offset_min": 9.0, "open_min": 8.0}]
        out = nt.combine(base, [{"launch": "a", "time": "1", "offset_min": 6.0}])
        self.assertEqual(out[0]["offset_min"], 6.0)
        self.assertEqual(out[0]["open_min"], 8.0)


class Plane(unittest.TestCase):
    def test_plane_row(self):
        offs = [5.6, 6.2, 7.2, 5.4, 6.6]
        samples = [nt.sample(rec(f"2026-{i:03d}", T0 - timedelta(days=10 * i), "LM-6C" if i % 2 else "LM-2D"),
                             made_set(T0 - timedelta(days=10 * i), o)) for i, o in enumerate(offs)]
        table = nt.calibrate(samples)
        tim = {"Taiyuan": {"pad": PAD, "launches": 19, "median_min": 9.0, "q1_min": 8.0, "q3_min": 9.0}}
        open_t = datetime(2026, 12, 11, 3, 3, tzinfo=timezone.utc)
        # One satellite in the plane the window points at, one in another plane, one at another inclination.
        mid = open_t + timedelta(minutes=9)
        node = nt.geom_node(PAD[1], PAD[0], 97.5, mid, True) + 6.2 / nt.MIN_PER_DEG
        fields = ["name", "cls", "epoch", "n", "e", "i", "raan"]
        ep = mid.strftime("%Y-%m-%dT%H:%M:%S")
        sats = {"fields": fields, "read_at": "x", "rows": [
            ["YAOGAN-40 01", "leo", ep, 15.2, 0.001, 97.6, node],
            ["GAOFEN 1", "leo", ep, 15.2, 0.001, 97.6, node + 40],
            ["ISS (ZARYA)", "leo", ep, 15.5, 0.001, 51.6, node]]}
        matches = [{"launch": "u1", "level": "time and place", "window": [iso(open_t), iso(open_t + timedelta(minutes=28))],
                    "azimuth": 190, "distance_nm": 20, "inclination_est": 97.5, "area": "near", "area_i": 0},
                   {"launch": "u1", "level": "time and place", "window": [iso(open_t), iso(open_t + timedelta(minutes=40))],
                    "azimuth": 189, "distance_nm": 330, "inclination_est": 97.5, "area": "far", "area_i": 1},
                   {"launch": "u2", "level": "time", "window": [iso(open_t), iso(open_t)], "azimuth": 190,
                    "distance_nm": 20, "inclination_est": 97.5}]
        ups = [{"id": "u1", "name": "Long March 2D | Unknown Payload", "net": iso(open_t), "lat": PAD[1], "lon": PAD[0],
                "vehicle": "Long March 2D"}, {"id": "u2", "lat": PAD[1], "lon": PAD[0]}]
        rows = nt.planes(matches, ups, tim, table, sats, nt.backtest(samples)["by_site"], samples)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual(r["node_kind"], "LTDN")
        self.assertEqual(r["area"], "near")
        self.assertEqual(r["bearing_area"], "far")
        self.assertEqual(r["liftoff_band"], ["2026-12-11T03:11:00Z", "2026-12-11T03:12:00Z"])
        self.assertEqual(r["neighbours"]["count"], 1)
        self.assertEqual(r["neighbours"]["by_series"], {"YAOGAN": 1})
        self.assertEqual(r["calibration"]["vehicle"], "*")
        self.assertEqual((r["calibration"]["family"], r["calibration"]["family_samples"]), ("LM-2D", 3))
        self.assertEqual(r["node_local"], ["10:19", "10:21"])
        self.assertEqual(nt.planes(matches, [dict(ups[0], vehicle="Long March 4B")], tim, table, sats), [])
        self.assertIn("backtest", r)

    def test_no_row_without_calibration(self):
        tim = {"Taiyuan": {"pad": PAD, "launches": 19, "median_min": 9.0, "q1_min": 8.0, "q3_min": 9.0}}
        m = [{"launch": "u1", "level": "time and place", "window": [iso(T0), iso(T0)], "azimuth": 190,
              "distance_nm": 300, "inclination_est": 97.5}]
        self.assertEqual(nt.planes(m, [{"id": "u1", "lat": PAD[1], "lon": PAD[0]}], tim, {}, None), [])


if __name__ == "__main__":
    unittest.main()
