"""The plane a launch window points at (launch/nodetime.py). Offline."""
import math
import unittest
from datetime import datetime, timedelta, timezone

from launch import nodetime as nt

T0 = datetime(2026, 11, 29, 3, 53, tzinfo=timezone.utc)
PAD = [111.608, 38.849]   # Taiyuan LC9 (GCAT's launch point)

RB_SETS = [
    {"epoch": "2026-11-28T02:23:09.774", "n": 14.62755689, "e": 0.0202098, "i": 142.0415, "raan": 142.233},
    {"epoch": "2026-12-13T04:29:36.329", "n": 14.62777253, "e": 0.0200755, "i": 142.0423, "raan": 225.3816},
]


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


def beyond_set(t, offset_min, days_after=2.0, inc=142.0, pad=PAD, n=13.8325):
    """An element set whose node at `t` is `offset_min` from the plane that turns back on the pad's meridian."""
    g = nt.pad_node(pad[1], pad[0], inc, t, True) + offset_min / nt.MIN_PER_DEG
    raan = (g + nt.node_rate_deg_day(n, 0.001, inc) * days_after) % 360
    return {"epoch": (t + timedelta(days=days_after)).strftime("%Y-%m-%dT%H:%M:%S.%f"), "n": n, "e": 0.001, "i": inc,
            "raan": raan}


class BeyondReach(unittest.TestCase):
    """A pad farther from the equator than the orbit goes: 142 degrees reaches 38.0, Taiyuan is at 38.85."""
    OFFS = [78.9, 79.8, 80.3, 80.6]                     # Yaogan-50 01 to 04
    HOURS = [0, 61 * 24 - 1, 283 * 24 - 4, 318 * 24 - 1]   # different days and hours, so different planes

    def samples(self, offs=OFFS, vehicle="LM-6A", inc=142.0):
        out = []
        for i, (o, h) in enumerate(zip(offs, self.HOURS)):
            t = T0 - timedelta(days=320) + timedelta(hours=h)
            out.append(nt.sample(rec(f"2026-{i:03d}", t, vehicle), beyond_set(t, o, inc=inc)))
        return out

    def test_reach(self):
        self.assertFalse(nt.reaches(PAD[1], 142.0))
        self.assertTrue(nt.reaches(PAD[1], 97.5))
        self.assertTrue(nt.reaches(-39.26, 42.0))
        self.assertFalse(nt.reaches(-39.26, 38.0))
        self.assertIsNone(nt.geom_node(PAD[1], PAD[0], 142.0, T0, True))

    def test_turning_plane_meets_the_geometric_one(self):
        # At the edge of the reach the two agree: the pad is at the turning point.
        for lat, inc in ((38.0, 142.0 - 1e-7), (38.0, 38.0 + 1e-7), (-38.0, 38.0 + 1e-7)):
            edge = nt.geom_node(lat, 100.0, inc, T0, False)
            past = nt.pad_node(lat * 1.001, 100.0, inc, T0, False)
            self.assertAlmostEqual(nt._wrap(edge - past), 0, delta=0.05, msg=(lat, inc))

    def test_branch_makes_no_difference(self):
        a, d = (nt.pad_node(PAD[1], PAD[0], 142.0, T0, x) for x in (False, True))
        self.assertEqual(a, d)

    def test_sample(self):
        s = self.samples()[0]
        self.assertEqual(s["corridor"], "140 beyond reach")
        self.assertIsNone(s["branch"])
        self.assertAlmostEqual(s["offset_min"], 78.9, delta=0.05)

    def test_key_band_and_backtest(self):
        samples = self.samples()
        table = nt.calibrate(samples)
        self.assertEqual(list(table), ["Taiyuan|LM-6A|140 beyond reach"])     # no pool of the site's vehicles
        row = table["Taiyuan|LM-6A|140 beyond reach"]
        self.assertTrue(row["usable"])
        self.assertAlmostEqual(row["offset_min"], 80.05, delta=0.05)
        self.assertAlmostEqual(row["q3_min"] - row["q1_min"], 2 * nt.BEYOND_HALF_MIN, delta=0.02)
        self.assertIsNone(nt.lookup(table, "Taiyuan", "Long March 6", "140 beyond reach"))
        bt = nt.backtest(samples)["by_site"]["Taiyuan|140 beyond reach"]
        self.assertEqual(bt["count"], 4)
        self.assertLess(bt["p90_abs_min"], 1.5)

    def test_three_launches_make_no_key(self):
        self.assertEqual(nt.calibrate(self.samples()[:3]), {})

    def test_wide_spread_not_usable(self):
        table = nt.calibrate(self.samples(offs=[60, 75, 85, 100]))
        self.assertFalse(table["Taiyuan|LM-6A|140 beyond reach"]["usable"])

    def test_plane_row(self):
        u = {"lat": 38.8583, "lon": 111.5802, "site": "Taiyuan", "vehicle": "Long March 6A"}
        m = {"window": ["2026-12-18T17:04:00Z", "2026-12-18T17:25:00Z"], "azimuth": 255.1, "inclination_est": 141.9}
        tim = {"site_name": "Taiyuan", "launches": 19, "median_min": 9.0, "q1_min": 8.0, "q3_min": 9.0}
        p = nt.plane(u, m, tim, nt.calibrate(self.samples()), None)
        self.assertEqual(p["corridor"], "140 beyond reach")
        # The plane follows the liftoff: node less sidereal angle less a constant of the pad, plus the offset.
        want = nt.pad_node(u["lat"], u["lon"], 141.9, datetime(2026, 12, 18, 17, 12, tzinfo=timezone.utc), True)
        self.assertAlmostEqual(nt._wrap(p["node_band"][0] - want) * 4, 80.05 - nt.BEYOND_HALF_MIN, delta=0.1)
        self.assertAlmostEqual(nt._wrap(p["node_band"][1] - p["node_band"][0]) * 4, 2 * nt.BEYOND_HALF_MIN + 1, delta=0.1)
        self.assertIsNone(nt.plane(u, m, tim, nt.calibrate(self.samples()[:3]), None))   # three launches: not made


class Carry(unittest.TestCase):
    """Carrying a node back over months."""

    def test_second_order_rate(self):
        # Two published sets of the CZ-6A R/B 2026-006B, 15.09 days apart (Space-Track.org, 28 Nov and 13 Dec 2026).
        a, b = RB_SETS
        days = (nt._dt(b["epoch"]) - nt._dt(a["epoch"])).total_seconds() / 86400
        rate = (nt.node_rate_deg_day(a["n"], a["e"], a["i"]) + nt.node_rate_deg_day(b["n"], b["e"], b["i"])) / 2
        self.assertLess(abs(nt._wrap(b["raan"] - a["raan"] - rate * days)), 0.02)      # J2 alone: 0.11

    def test_long_span_needs_a_stage(self):
        t = T0
        el = beyond_set(t, 80.0, days_after=300)
        stage = dict(beyond_set(t, 75.0, days_after=299, n=14.6), ndot=0.0)
        self.assertIsNone(nt.sample(rec("x", t, "LM-6A"), el))
        s = nt.sample(rec("x", t, "LM-6A"), el, [stage])
        self.assertAlmostEqual(s["offset_min"], 80.0, delta=0.05)
        self.assertAlmostEqual(s["witness_deg"], -1.25, delta=0.02)
        self.assertIsNone(nt.sample(rec("x", t, "LM-6A"), el, [dict(stage, raan=(stage["raan"] + 5) % 360)]))
        self.assertIsNone(nt.sample(rec("x", t, "LM-6A"), beyond_set(t, 80.0, days_after=366), [stage]))
        # Within the orbit's reach the span stays MAX_SPAN_D.
        near = made_set(t, 6.0, days_after=300)
        self.assertIsNone(nt.sample(rec("x", t), near, [dict(near, ndot=0.0)]))

    def test_decaying_stage_at_its_mean_motion_halfway(self):
        el = beyond_set(T0, 80.0, days_after=100)
        n0, half_rate = 14.5, 1e-4                       # the sets' half rate: n grows by 2e-4 a day
        days, node = 100, nt.node_at(el, T0)
        for d in range(days):
            node += nt.node_rate_deg_day(n0 + 2 * half_rate * (d + 0.5), 0.001, 142.0)
        b = {"epoch": iso(T0 + timedelta(days=days)), "n": n0 + 2 * half_rate * days, "e": 0.001, "i": 142.0,
             "raan": node % 360, "ndot": half_rate}
        self.assertAlmostEqual(nt.witness(T0, el, [b]), 0, delta=0.02)

    def test_backfill_reads_stages(self):
        fields = ["cospar", "cls", "con", "type", "epoch", "n", "e", "i", "raan", "ndot"]
        row = lambda c, kind, el: [c, "leo", None, kind] + [el[k] for k in ("epoch", "n", "e", "i", "raan")] + [0.0]
        r = dict(rec("2026-006", T0, "LM-6A"), kind="Orbital", outcome="success")
        sats = {"fields": fields, "rows": [row("2026-006A", None, beyond_set(T0, 80.0, days_after=300))]}
        st = {"fields": fields, "rows": [row("2026-006B", "R", beyond_set(T0, 76.0, days_after=300, n=14.6))]}
        self.assertEqual(nt.backfill([r], sats), [])
        self.assertEqual([s["corridor"] for s in nt.backfill([r], sats, stages=st)], ["140 beyond reach"])
        st["rows"][0][3] = "D"                            # debris confirms nothing
        self.assertEqual(nt.backfill([r], sats, stages=st), [])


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
        self.assertEqual(r["neighbours"]["altitude"]["n"], 1)
        self.assertAlmostEqual(r["neighbours"]["altitude"]["km"], (nt.MU / (15.2 * 2 * math.pi / 86400) ** 2) ** (1 / 3) - nt.RE, delta=1)
        self.assertEqual(r["calibration"]["vehicle"], "*")
        self.assertEqual((r["calibration"]["family"], r["calibration"]["family_samples"]), ("LM-2D", 3))
        self.assertEqual(r["node_local"], ["10:19", "10:21"])
        self.assertEqual(nt.planes(matches, [dict(ups[0], vehicle="Long March 4B")], tim, table, sats), [])
        self.assertIn("backtest", r)

    def test_why_there_is_no_row(self):
        tim = {"Taiyuan": {"pad": PAD, "launches": 19, "median_min": 9.0, "q1_min": 8.0, "q3_min": 9.0}}
        m = {"level": "time and place", "window": [iso(T0), iso(T0)], "azimuth": 190, "distance_nm": 300,
             "inclination_est": 97.5}
        ids = ["no notice", "no pad", "near only", "far site", "few", "spread", "beyond", "loose", "afar", "row"]
        ups = [{"id": i, "lat": PAD[1], "lon": PAD[0], "vehicle": "LM-2D"} for i in ids]
        ups[1]["lat"], ups[3]["lat"], ups[4]["vehicle"], ups[5]["vehicle"] = None, 0.0, "LM-4B", "LM-6A"
        ms = [{**m, "launch": i} for i in ids[1:]]
        ms[1]["distance_nm"], ms[5]["inclination_est"] = 10, 142.0
        day = lambda i: T0 - timedelta(days=i)
        ms[6].update(level="time", distance_nm=195, area="G0417/26 SOOO")     # the same hours, not tied
        ms[7].update(level="time", distance_nm=4107)                           # the same hours, an ocean away
        samples = [nt.sample(rec(f"a{i}", day(i)), made_set(day(i), 6.0)) for i in range(5)]
        samples += [nt.sample(rec("b", day(9), "LM-4B"), made_set(day(9), 17.0))]
        samples += [nt.sample(rec(f"c{i}", day(i), "LM-6A"), made_set(day(i), o)) for i, o in enumerate([0, 10, -10, 20, -20])]
        table = nt.calibrate(samples)
        table.pop("Taiyuan|*|SSO south")
        rows = nt.planes(ms, ups, tim, table, None)
        self.assertEqual([r["launch"] for r in rows], ["row"])
        out = nt.unread(ms, ups, tim, table, samples, rows)
        self.assertEqual(list(out), ids[:-1])
        for i, words in (("no notice", "no published NOTAMs"), ("loose", "195 NM from the pad (G0417/26 SOOO)"),
                         ("afar", "no published NOTAMs"), ("no pad", "pad is not known"),
                         ("near only", "covers the pad"), ("far site", "from this site"),
                         ("few", "(1; 5 needed)"), ("spread", "the 5 past launches"), ("beyond", "(0; 4 needed)")):
            self.assertIn(words, out[i]["why"], i)
        states = {k: [i for i in out if out[i]["state"] == k] for k in ("waiting", "unclear", "unknown")}
        self.assertEqual(states, {"waiting": ["no notice", "near only", "afar"], "unclear": ["spread", "loose"],
                                  "unknown": ["no pad", "far site", "few", "beyond"]})

    def test_a_notice_tied_by_name_alone_gives_no_plane(self):
        u = {"id": "a", "lat": 5.26, "lon": -52.79, "vehicle": "Ariane 62"}
        m = {"launch": "a", "area": "G0417/26 SOOO", "level": "time", "distance_nm": 195, "azimuth": 22.5, "inclination_est": 67.6,
             "window": ["2026-12-17T23:36:00Z", "2026-12-18T01:06:00Z"], "named": "ARIANE6", "named_by": "vehicle"}
        tim = {"Kourou": {"pad": [-52.79, 5.26], "median_min": 60, "q1_min": 59, "q3_min": 62, "launches": 9}}
        self.assertEqual(nt.planes([m], [u], tim, {}, None), [])
        x = nt.unread([m], [u], tim, {}, [], [])["a"]
        self.assertEqual(x["state"], "unclear")
        self.assertIn("names this launch's vehicle (G0417/26 SOOO)", x["why"])

    def test_no_row_without_calibration(self):
        tim = {"Taiyuan": {"pad": PAD, "launches": 19, "median_min": 9.0, "q1_min": 8.0, "q3_min": 9.0}}
        m = [{"launch": "u1", "level": "time and place", "window": [iso(T0), iso(T0)], "azimuth": 190,
              "distance_nm": 300, "inclination_est": 97.5}]
        self.assertEqual(nt.planes(m, [{"id": "u1", "lat": PAD[1], "lon": PAD[0]}], tim, {}, None), [])


if __name__ == "__main__":
    unittest.main()
