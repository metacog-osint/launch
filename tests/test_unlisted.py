import unittest
from datetime import datetime, timezone

from launch import schedule, unlisted

NOW = datetime(2026, 11, 21, 20, 0, tzinfo=timezone.utc)
SITES = {"Jiuquan": {"pad": [100.3, 41.0], "launches": 40, "median_min": 9.0, "q1_min": 8.0, "q3_min": 10.0}}
RING = [[100.0, 40.8], [100.6, 40.8], [100.6, 41.2], [100.0, 41.2], [100.0, 40.8]]


def area(key="A1/26", start="2026-11-29T21:06:00Z", end="2026-11-29T21:36:00Z", **kw):
    return {"source": "faa-nms", "id": key, "ring": RING, "windows": [{"start": start, "end": end}], **kw}


def listed(net="2026-11-29T21:15:00Z", precision="Minute", lat=41.0, lon=100.3, name="LM-2D"):
    return {"name": name, "net": net, "net_precision": precision, "lat": lat, "lon": lon}


class Closures(unittest.TestCase):
    def run_it(self, areas, records=(), **kw):
        return unlisted.closures(list(areas), list(records), SITES, NOW, **kw)

    def test_closure_with_no_listing(self):
        rows = self.run_it([area()])
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["id"], rows[0]["site"]), ("unlisted:A1/26", "Jiuquan"))
        self.assertEqual(rows[0]["evidence"], "closure with no listing")

    def test_listed_launch_in_window_removes_it(self):
        self.assertEqual(self.run_it([area()], [listed()]), [])

    def test_listed_launch_elsewhere_does_not(self):
        self.assertEqual(len(self.run_it([area()], [listed(lat=19.6, lon=110.9)])), 1)

    def test_reserve_day_of_a_listed_launch_is_left_out(self):
        a = area()
        a["windows"].append({"start": "2026-11-30T21:06:00Z", "end": "2026-11-30T21:36:00Z"})
        self.assertEqual(self.run_it([a], [listed(net="2026-11-30T21:15:00Z")]), [])

    def test_month_listing_is_named_not_treated_as_a_match(self):
        rows = self.run_it([area()], [listed(net="2026-11-30T00:00:00Z", precision="Month", name="Kuaizhou")])
        self.assertEqual(rows[0]["maybe_listed"], ["Kuaizhou"])

    def test_no_schedule_read_means_no_rows(self):
        self.assertEqual(self.run_it([area()], schedule_ok=False), [])

    def test_past_horizon_and_long_and_ended_windows_are_out(self):
        self.assertEqual(self.run_it([area(start="2026-12-06T21:06:00Z", end="2026-12-06T21:36:00Z")]), [])
        self.assertEqual(self.run_it([area(end="2026-11-30T05:00:00Z")]), [])
        self.assertEqual(self.run_it([area(start="2026-11-20T21:06:00Z", end="2026-11-20T21:36:00Z")]), [])

    def test_far_from_any_site_is_out(self):
        far = area()
        far["ring"] = [[x + 60, y] for x, y in RING]
        self.assertEqual(self.run_it([far]), [])

    def test_amateur_tfr_is_out(self):
        self.assertEqual(self.run_it([area(detail={"activity": "amateur/high-power rocketry (FAA 91.143)"})]), [])

    def test_area_placed_on_a_listed_launch_elsewhere_is_out(self):
        placed = [{"area": "A1/26", "level": "time and place"}]
        self.assertEqual(self.run_it([area()], matches=placed), [])
        self.assertEqual(len(self.run_it([area()], matches=[{"area": "A1/26", "level": "time"}])), 1)

    def test_non_launch_notam_is_out(self):
        self.assertEqual(self.run_it([area(off_live="military exercise")]), [])

    def test_area_naming_a_listed_launch_is_out(self):
        named = [{"area": "A1/26", "level": "time", "named": "NG-25"}]
        self.assertEqual(self.run_it([area()], matches=named), [])

    def test_separate_notice_for_a_reserve_day_is_out(self):
        """A warning placed on a listed launch lists the launch day and reserve days; a separate notice for each
        reserve day, its window ending at the same minute, is that launch's, not a closure with no listing."""
        warn = area("NAV-1/26", start="2026-11-29T21:10:00Z", end="2026-11-29T21:36:00Z")
        warn["windows"] += [{"start": "2026-11-30T20:50:00Z", "end": "2026-11-30T21:16:00Z"},
                            {"start": "2026-12-01T20:30:00Z", "end": "2026-12-01T20:56:00Z"}]
        day2 = area("A2/26", start="2026-11-30T20:44:00Z", end="2026-11-30T21:16:00Z")
        day3 = area("A3/26", start="2026-12-01T20:24:00Z", end="2026-12-01T20:56:00Z")
        placed = [{"area": "NAV-1/26", "level": "time and place"}]
        self.assertEqual(self.run_it([warn, day2, day3], matches=placed), [])
        # Without the placed warning (it is then a row itself), or on another day's hours, they stay rows.
        self.assertEqual(len(self.run_it([warn, day2, day3])), 3)
        other = area("A4/26", start="2026-11-30T09:00:00Z", end="2026-11-30T09:30:00Z")
        self.assertEqual([r["id"] for r in self.run_it([warn, other], matches=placed)], ["unlisted:A4/26"])

    def test_areas_opening_together_are_one_row(self):
        rows = self.run_it([area("A1/26"), area("A2/26", start="2026-11-29T21:20:00Z", end="2026-11-29T21:50:00Z"),
                            area("A3/26", start="2026-11-30T09:00:00Z", end="2026-11-30T09:30:00Z")])
        self.assertEqual(len(rows), 2)
        self.assertEqual([n["key"] for n in rows[0]["notices"]], ["A1/26", "A2/26"])
        self.assertEqual(rows[0]["end"], "2026-11-29T21:50:00Z")



def ll2(uid="u1", net="2026-11-29T21:15:00Z", precision="Minute", lat=41.0, lon=100.3, name="LM-2D"):
    return {"id": uid, "name": name, "net": net, "net_precision": precision, "lat": lat, "lon": lon}


class ClosureRecords(unittest.TestCase):
    """Ascent step 1b: closure rows as records in the multi-source upcoming store."""

    def rows(self, areas, records=()):
        return unlisted.closures(list(areas), list(records), SITES, NOW)

    def test_row_becomes_a_closure_record(self):
        store = schedule.empty()
        rep = unlisted.apply(store, self.rows([area()]), SITES, "2026-11-21T20:00:00Z")
        self.assertEqual(rep["new"], ["upcoming:closure:A1/26"])
        r = store["records"][0]
        self.assertEqual((r["sources"], r["evidence"]), (["closure"], ["closure with no listing"]))
        self.assertEqual((r["net"], r["net_precision"], r["location"]), ("2026-11-29T21:06:00Z", "closure window", "Jiuquan"))
        self.assertEqual((r["lat"], r["lon"]), (41.0, 100.3))
        pub = schedule.active(store, NOW)[0]
        self.assertEqual(pub["closure"]["notices"], ["A1/26"])
        self.assertTrue(pub["closure"]["listed"])

    def test_closure_records_are_not_listings(self):
        store = schedule.empty()
        unlisted.apply(store, self.rows([area()]), SITES, "2026-11-21T20:00:00Z")
        again = self.rows([area()], schedule.active(store, NOW))
        self.assertEqual(len(again), 1)
        self.assertEqual(again[0]["maybe_listed"], [])

    def test_regrouped_row_keeps_its_record(self):
        store = schedule.empty()
        unlisted.apply(store, self.rows([area("A2/26")]), SITES, "2026-11-21T20:00:00Z")
        # An earlier notice joins the same group: the row's first key is now A1/26, the record stays A2/26's.
        rows = self.rows([area("A1/26", start="2026-11-29T21:00:00Z"), area("A2/26")])
        rep = unlisted.apply(store, rows, SITES, "2026-11-21T21:00:00Z")
        self.assertEqual(rep["new"], [])
        self.assertEqual(len(store["records"]), 1)
        self.assertEqual(store["records"][0]["by_source"]["closure"]["notices"], ["A1/26", "A2/26"])

    def test_gone_row_is_kept_and_marked(self):
        store = schedule.empty()
        unlisted.apply(store, self.rows([area()]), SITES, "2026-11-21T20:00:00Z")
        rep = unlisted.apply(store, [], SITES, "2026-11-21T21:00:00Z")
        self.assertEqual(rep["unlisted"], ["upcoming:closure:A1/26"])
        self.assertEqual(len(store["records"]), 1)
        self.assertEqual(schedule.active(store, NOW), [])

    def test_later_listing_joins_and_first_id_is_kept(self):
        store = schedule.empty()
        unlisted.apply(store, self.rows([area()]), SITES, "2026-11-21T20:00:00Z")
        schedule.ingest(store, "ll2", [ll2()], "2026-11-22T20:00:00Z")
        listed = schedule.active(store, NOW)
        rows = self.rows([area()], listed)
        self.assertEqual(rows, [])  # the listed launch now explains the closure
        rep = unlisted.apply(store, rows, SITES, "2026-11-22T20:00:00Z")
        self.assertEqual(rep["joined"], [{"kept": "upcoming:closure:A1/26", "closure": "upcoming:closure:A1/26",
                                          "listed": "upcoming:ll2:u1"}])
        self.assertEqual(len(store["records"]), 1)
        r = store["records"][0]
        self.assertEqual(r["id"], "upcoming:closure:A1/26")
        self.assertEqual(r["refs"], {"closure": "A1/26", "ll2": "u1"})
        self.assertEqual(r["name"], "LM-2D")  # LL2's fields show once it lists the launch
        self.assertEqual(schedule.resolve(store, "upcoming:ll2:u1")["id"], "upcoming:closure:A1/26")
        # The next LL2 read finds the joined record by its own id, and nothing is made twice.
        rep2 = schedule.ingest(store, "ll2", [ll2(net="2026-11-29T21:20:00Z")], "2026-11-22T21:00:00Z")
        self.assertEqual((rep2["new"], len(store["records"])), ([], 1))
        self.assertEqual(len(schedule.active(store, NOW)), 1)

    def test_day_only_or_far_listing_does_not_join(self):
        store = schedule.empty()
        unlisted.apply(store, self.rows([area()]), SITES, "2026-11-21T20:00:00Z")
        schedule.ingest(store, "ll2", [ll2("u1", net="2026-11-29T00:00:00Z", precision="Day"),
                                       ll2("u2", lat=19.6, lon=110.9)], "2026-11-22T20:00:00Z")
        rows = self.rows([area()], schedule.active(store, NOW))
        self.assertEqual(rows[0]["maybe_listed"], ["LM-2D"])
        rep = unlisted.apply(store, rows, SITES, "2026-11-22T20:00:00Z")
        self.assertEqual(rep["joined"], [])
        self.assertEqual(len(store["records"]), 3)


class FlownLaunch(unittest.TestCase):
    """A notice with reserve-day windows: once its launch flew and the schedule dropped it, the notice is that
    launch's, not a closure with no listing."""
    WINDOWS = [{"start": "2026-11-20T21:06:00Z", "end": "2026-11-20T21:36:00Z"},
               {"start": "2026-11-22T21:06:00Z", "end": "2026-11-22T21:36:00Z"}]

    def flown(self, lat=41.0, lon=100.3, net="2026-11-20T21:15:00Z", precision="Minute"):
        return [{"name": "LM-2D", "net": net, "net_precision": precision, "lat": lat, "lon": lon, "status": "Success"}]

    def test_reserve_day_after_the_launch_flew_is_no_row(self):
        a = area(windows=self.WINDOWS)
        self.assertEqual(len(unlisted.closures([a], [], SITES, NOW)), 1)
        self.assertEqual(unlisted.closures([a], [], SITES, NOW, flown=self.flown()), [])

    def test_a_launch_elsewhere_or_outside_the_windows_keeps_the_row(self):
        a = area(windows=self.WINDOWS)
        self.assertEqual(len(unlisted.closures([a], [], SITES, NOW, flown=self.flown(lat=28.5, lon=-80.6))), 1)
        self.assertEqual(len(unlisted.closures([a], [], SITES, NOW, flown=self.flown(net="2026-11-19T10:00:00Z"))), 1)
        self.assertEqual(len(unlisted.closures([a], [], SITES, NOW, flown=self.flown(precision="Day"))), 1)

    def test_recent_flown_from_the_ll2_ledger(self):
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location("launch_cli_unlisted",
                                                      Path(__file__).resolve().parents[1] / "tools" / "launch.py")
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        led = {"launches": [{"id": "a", "net": "2026-11-20T21:15:00Z", "status": "Success"},
                            {"id": "b", "net": "2026-11-20T22:00:00Z", "status": "Go"},
                            {"id": "c", "net": "2026-10-01T00:00:00Z", "status": "Success"},
                            {"id": "d", "net": "2026-11-23T00:00:00Z", "status": "Success"}]}
        self.assertEqual([r["id"] for r in cli.recent_flown(led, NOW)], ["a"])
        self.assertEqual(cli.recent_flown(None, NOW), [])


class IssuedTogether(unittest.TestCase):
    """A6508/26, A6509/26 (ZLHW) and A6511/26 (ZWUQ), issued 09:05 to 09:10Z 14 Dec 2026 with the same two windows:
    from Jiuquan they lie at 137 deg 85 NM, 104 deg 246 NM and 262 deg 542 NM, so no one launch from it fits them."""
    NOW = datetime(2026, 12, 15, 3, 0, tzinfo=timezone.utc)
    SITES = {"Jiuquan": {"pad": [100.291, 40.958], "launches": 40, "median_min": 9.0, "q1_min": 8.0, "q3_min": 10.0,
                         "max_window_min": 279.0}}
    WINDOWS = [{"start": "2026-12-17T13:00:00Z", "end": "2026-12-17T15:18:00Z"},
               {"start": "2026-12-18T02:20:00Z", "end": "2026-12-18T04:38:00Z"}]
    RINGS = {
        "A6508/26 ZLHW": [[101.935, 40.29417], [101.16722, 40.30667], [101.15889, 39.52278], [101.935, 39.52083],
                          [101.935, 40.29417]],
        "A6509/26 ZLHW": [[105.71667, 40.23972], [105.27417, 40.26278], [105.1975, 39.46417], [105.63667, 39.45],
                          [105.71667, 40.23972]],
        "A6511/26 ZWUQ": [[88.80583, 39.49194], [88.43972, 39.36972], [88.70556, 38.67917], [89.07833, 38.78694],
                          [88.80583, 39.49194]],
    }
    ISSUED = {"A6508/26 ZLHW": "2026-12-14T09:05:00.000Z", "A6509/26 ZLHW": "2026-12-14T09:05:00.000Z",
              "A6511/26 ZWUQ": "2026-12-14T09:10:00.000Z"}

    def areas(self, **over):
        return [{"source": "faa-nms", "id": k, "ring": r, "windows": [dict(w) for w in self.WINDOWS],
                 "issued": self.ISSUED[k], "state": "CN", **(over.get(k) or {})} for k, r in self.RINGS.items()]

    def run_it(self, areas):
        return unlisted.closures(areas, [], self.SITES, self.NOW)

    def test_one_row_site_unclear_no_liftoff(self):
        rows = self.run_it(self.areas())
        self.assertEqual(len(rows), 1)
        u = rows[0]
        self.assertEqual([n["key"] for n in u["notices"]], ["A6508/26 ZLHW", "A6509/26 ZLHW", "A6511/26 ZWUQ"])
        self.assertEqual(u["id"], "unlisted:A6508/26 ZLHW")
        self.assertIsNone(u["site"])
        self.assertIsNone(u["expect"])
        self.assertEqual((u["start"], u["end"], u["more_windows"]),
                         ("2026-12-17T13:00:00Z", "2026-12-17T15:18:00Z", 1))
        self.assertEqual((u["site_call"]["made"], u["site_call"]["state"]), (False, "unclear"))
        self.assertEqual([(g["key"], g["bearing"], g["nm"]) for g in u["geometry"]],
                         [("A6508/26 ZLHW", 137, 85), ("A6509/26 ZLHW", 104, 245), ("A6511/26 ZWUQ", 262, 542)])

    def test_without_the_far_notice_the_site_stands(self):
        rows = self.run_it(self.areas()[:2])
        self.assertEqual((rows[0]["site"], rows[0]["expect"]["at"]), ("Jiuquan", "2026-12-17T13:09:00Z"))
        self.assertNotIn("geometry", rows[0])

    def test_issued_apart_or_by_another_state_or_other_windows_is_not_together(self):
        for over in ({"issued": "2026-12-14T11:10:00.000Z"}, {"state": "MN"},
                     {"windows": [{"start": "2026-12-17T16:00:00Z", "end": "2026-12-17T17:00:00Z"}]}):
            rows = self.run_it(self.areas(**{"A6511/26 ZWUQ": over}))
            self.assertEqual([n["key"] for n in rows[0]["notices"]], ["A6508/26 ZLHW", "A6509/26 ZLHW"], over)
            self.assertEqual(rows[0]["site"], "Jiuquan")

    def test_far_area_on_the_heading_joins_and_keeps_the_site(self):
        a = self.areas()
        a[2]["ring"] = [[x + 13.0, y] for x, y in self.RINGS["A6508/26 ZLHW"]]   # 600 NM on, east of A6509
        rows = self.run_it(a)
        self.assertEqual(len(rows[0]["notices"]), 3)
        self.assertEqual(rows[0]["site"], "Jiuquan")

    def test_settle_drops_the_areas_expected_time(self):
        a = self.areas()
        for x in a:
            x["expect"] = {"site": "Jiuquan", "at": "2026-12-17T13:09:00Z"}
        a[2]["expect"] = None
        self.assertEqual(unlisted.settle(a, self.run_it(self.areas())), 2)
        self.assertEqual([x["expect"] for x in a], [None, None, None])

    def test_record_and_span(self):
        rows = self.run_it(self.areas())
        rec = unlisted.record_rows(rows, self.SITES, {"records": []})[0]
        self.assertEqual((rec["name"], rec["location"], rec["lat"]), ("Closure with no listed launch, site unclear", None, None))
        self.assertEqual(len(rec["geometry"]), 3)
        self.assertEqual(unlisted.span([350, 10]), 20)
        self.assertEqual(unlisted.span([198, 198]), 0)
        self.assertEqual(unlisted.span([104, 137, 262]), 158)


if __name__ == "__main__":
    unittest.main()
