"""launch/baserates.py: base rates of the vehicle and site, the call where nothing else gives one, and alternatives."""
import unittest

from launch import baserates as B, nocall, repeats
from launch import programs as P

PAD = [100.3, 41.0]          # Jiuquan-like (lon, lat)
FAR_PAD = [110.9, 19.6]      # another site of the same vehicle


def flown(i, series, year=2025, pad=PAD, vehicle="LM-2D"):
    return {"id": f"g{i}", "status": "launched", "kind": P.ORBITAL, "time": f"{year}-0{1 + i % 9}-1{i % 9}T00:00:00Z",
            "vehicle": vehicle, "pad": pad, "site": "Jiuquan" if pad == PAD else "Hainan", "actor": "CN",
            "programmes": [series], "mtype": "Earth observation"}


def upcoming(call=None, **k):
    return {"id": "ll2:x", "status": "upcoming", "kind": P.ORBITAL, "time": "2026-12-30T00:00:00Z", "vehicle": "LM-2D",
            "pad": PAD, "site": "Jiuquan", "actor": "CN", "mtype": "Payload not known",
            "call": {"payload_series": call or nocall.none(nocall.WAITING, nocall.NO_NOTICE)}, **k}


class Rates(unittest.TestCase):
    def test_shrinks_and_keeps_other(self):
        past = [flown(i, "Yaogan") for i in range(4)]
        raw = B.rates(upcoming(), past, None, shrink=False)
        self.assertEqual(raw["ranked"], [{"series": "Yaogan", "p": 1.0}])
        res = B.rates(upcoming(), past, None)
        self.assertLess(res["ranked"][0]["p"], 0.95)   # no longer certain after four launches
        self.assertGreater(res["other"], 0)
        self.assertAlmostEqual(res["ranked"][0]["p"] + res["other"], 1.0, places=2)

    def test_vehicle_elsewhere_pulls(self):
        past = [flown(i, "Yaogan") for i in range(3)] + [flown(10 + i, "Shiyan", pad=FAR_PAD) for i in range(6)]
        res = B.rates(upcoming(), past, None)
        names = [x["series"] for x in res["ranked"]]
        self.assertEqual(names[:2], ["Yaogan", "Shiyan"])
        self.assertEqual((res["n_site"], res["n_vehicle"]), (3, 9))

    def test_no_history(self):
        self.assertIsNone(B.rates(upcoming(), [flown(1, "Yaogan", vehicle="LM-4C")], None))


class Call(unittest.TestCase):
    def test_region_thresholds(self):
        res = {"ranked": [{"series": "Yaogan", "p": 0.72}], "other": 0.28, "n_site": 9, "n_vehicle": 9}
        c = B.call(res, "China inland")
        self.assertTrue(c["made"])
        self.assertEqual((c["value"], c["right"], c["cases"], c["inputs"]), ("Yaogan", 4, 7, [B.INPUT]))
        self.assertFalse(B.call({**res, "ranked": [{"series": "Yaogan", "p": 0.65}]}, "China inland")["made"])
        self.assertFalse(B.call(res, "US")["made"])                        # no calls in this region
        self.assertTrue(B.call({**res, "ranked": [{"series": "Kosmos", "p": 0.55}]}, "Russia")["made"])

    def test_heading_is_no_call(self):
        res = {"ranked": [{"series": "Chinese commercial", "p": 0.9}], "other": 0.1, "n_site": 9, "n_vehicle": 9}
        c = B.call(res, "China inland")
        self.assertEqual((c["made"], c["state"]), (False, nocall.UNKNOWN))


class Attach(unittest.TestCase):
    def test_call_only_where_nothing_else(self):
        past = [flown(i, "Yaogan") for i in range(8)]
        made = {"made": True, "value": "Gaofen", "p": 0.87, "inputs": [repeats.INPUT]}
        listed = {**nocall.none(nocall.SCHEDULE, repeats.LISTED), "listed": "Starlink"}
        rs = past + [upcoming(), upcoming(made), upcoming(listed), upcoming(nocall.none(nocall.NO_USE, nocall.NO_ORBIT))]
        self.assertEqual(B.attach(rs), 1)
        c0, c1, c2, c3 = (r["call"]["payload_series"] for r in rs[-4:])
        self.assertEqual((c0["value"], c0["inputs"]), ("Yaogan", [B.INPUT]))
        self.assertEqual(c1["value"], "Gaofen")                              # the areas' call stands ...
        self.assertEqual(c1["ranked"][0]["series"], "Yaogan")                # ... with its alternatives
        self.assertNotIn("ranked", c2)                                       # the listing names it
        self.assertNotIn("ranked", c3)

    def test_no_call_keeps_reason_and_adds_list(self):
        past = [flown(i, "Yaogan") for i in range(2)] + [flown(10 + i, "Shiyan") for i in range(2)]
        rs = past + [upcoming()]
        self.assertEqual(B.attach(rs), 0)
        c = rs[-1]["call"]["payload_series"]
        self.assertEqual(c["state"], nocall.WAITING)
        self.assertEqual(len(c["ranked"]), 2)
        self.assertIn("Base rates for this vehicle and site", B.alternatives(c))
        mil = upcoming(mtype="Military / intelligence")
        B.attach(past + [mil])
        self.assertNotIn("ranked", mil["call"]["payload_series"])            # the listing names its kind

    def test_words(self):
        past = [flown(i, "Yaogan") for i in range(8)]
        rs = past + [upcoming()]
        B.attach(rs)
        c = rs[-1]["call"]["payload_series"]
        w = repeats.words(rs[-1])
        self.assertIn("from base rates", w)
        self.assertIn("right 4 of 7", w)
        self.assertIn(f"Confidence: {B.CONFIDENCE}", w)
        self.assertTrue(w.endswith(B.alternatives(c)))


if __name__ == "__main__":
    unittest.main()


class FeedItem(unittest.TestCase):
    def test_alternatives_with_no_repeated_area(self):
        """A launch with base-rate alternatives and no repeated closure area builds its feed item."""
        from launch import feed
        c = nocall.none(nocall.WAITING, nocall.NO_NOTICE)
        c.update({"ranked": [{"series": "Yaogan", "p": 0.5}], "other": 0.5})
        rec = upcoming(call=c)
        self.assertTrue(repeats.words(rec))
        r = {"id": "ll2:x", "net": "2026-12-30T00:00:00Z", "name": "Long March 2D | Unknown Payload",
             "listed_by": ["ll2"], "sources": ["ll2"]}
        item = feed._upcoming_item(r, "2026-12-21T00:00:00Z", "2026-12-21T00:00:00Z", {}, rec=rec)
        m = item["properties"]["measures"]
        self.assertNotIn("repeat_areas", m)
        self.assertEqual(m["payload_call"]["ranked"][0]["series"], "Yaogan")

    def test_call_carried_without_words(self):
        """A launch whose call has no sentence (no alternatives, no area) still carries it, with its reason."""
        from launch import feed
        rec = upcoming()
        self.assertFalse(repeats.words(rec))
        r = {"id": "ll2:x", "net": "2026-12-30T00:00:00Z", "name": "Long March 2D | Unknown Payload",
             "listed_by": ["ll2"], "sources": ["ll2"]}
        m = feed._upcoming_item(r, "2026-12-21T00:00:00Z", "2026-12-21T00:00:00Z", {}, rec=rec)["properties"]["measures"]
        self.assertFalse(m["payload_call"]["made"])
        self.assertEqual(m["payload_call"]["state"], nocall.WAITING)
