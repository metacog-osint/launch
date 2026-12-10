"""Pads: GCAT's pad on each record, the reviewed fixes, the vehicle rule and Launch Library 2's pad names."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from launch import catalog, pads  # noqa: E402

POINTS = [{"code": "SLC4E", "lon": -120.6106, "lat": 34.632, "name": "Space Launch Complex 4-East, Vandenberg AFB"},
          {"code": "LC1", "lon": 110.9308, "lat": 19.5685, "name": "Pad 1, Hainan Commercial Space Launch Site"},
          {"code": "LC1", "lon": 63.3423, "lat": 45.9203, "name": "Ploshchadka 1, Baykonur"}]


def flown(tag, time, vehicle, site, code="", pos=None, kind="Orbital", **extra):
    r = {"id": "gcat:" + tag, "gcat": tag, "status": "launched", "time": time, "vehicle": vehicle, "site": site,
         "kind": kind, "pad": pos or [100.3, 40.96], "pad_basis": "site", "sources": ["gcat"], **extra}
    c, unsure = pads.clean(code)
    if c:
        r["pad_code"], r["pad_from"] = c, "gcat"
        if unsure:
            r["pad_uncertain"] = True
    return r


class Clean(unittest.TestCase):
    def test_gcat_pad_field(self):
        self.assertEqual(pads.clean("LC603  ?"), ("LC603", True))
        self.assertEqual(pads.clean("SLC4E"), ("SLC4E", False))
        self.assertEqual(pads.clean("LA2 ARC"), ("LA2 ARC", False))
        for blank in ("", "-", None):
            self.assertEqual(pads.clean(blank), ("", False))


class Points(unittest.TestCase):
    ROWS = [{"Code": "SLC4E", "Longitude": "-120.6106", "Latitude": "34.6320", "TStop": "*", "Name": "SLC 4-East"},
            {"Code": "PALC-A", "Longitude": "-120.6022", "Latitude": "34.6638", "TStop": "1965", "Name": "Old pad"},
            {"Code": "SLC3W", "Longitude": "-120.5929", "Latitude": "34.6437", "TStop": "1995 Mar 24", "Name": "Used"},
            {"Code": "LP9", "Longitude": "10.0", "Latitude": "10.0", "TStop": "*", "Name": "Far from every site"},
            {"Code": "5IN", "Longitude": "-", "Latitude": "-", "TStop": "-", "Name": "No position"}]

    def test_keeps_open_or_named_points_at_a_listed_site(self):
        got = pads.points_table(self.ROWS, [{"lat": 34.63, "lon": -120.61}], {"SLC3W"})
        self.assertEqual([p["code"] for p in got], ["SLC3W", "SLC4E"])  # closed 1965 and unnamed, far, no position: out
        self.assertEqual(got[1], {"code": "SLC4E", "lon": -120.6106, "lat": 34.632, "name": "SLC 4-East"})

    def test_a_code_is_located_by_its_site(self):
        by = {"LC1": [p for p in POINTS if p["code"] == "LC1"]}
        self.assertEqual(pads.locate(by, "LC1", [110.95, 19.6])["name"], "Pad 1, Hainan Commercial Space Launch Site")
        self.assertEqual(pads.locate(by, "LC1", [63.3, 45.9])["name"], "Ploshchadka 1, Baykonur")
        self.assertIsNone(pads.locate(by, "LC1", [-80.6, 28.5]))  # no LC1 within 60 NM of the Cape in this table
        self.assertIsNone(pads.locate(by, "LC1", None))


class Assign(unittest.TestCase):
    def test_gcat_pad_stands_and_the_register_counts_it(self):
        recs = [flown("2024-001", "2024-01-03T03:44:00Z", "Falcon 9", "Vandenberg", "SLC4E", [-120.61, 34.63]),
                flown("2024-002", "2024-02-03T03:44:00Z", "Falcon 9", "Vandenberg", "SLC4E?", [-120.61, 34.63])]
        out = pads.assign(recs, POINTS)
        self.assertEqual([(r["pad_code"], r["pad_from"], r.get("pad_uncertain")) for r in recs],
                         [("SLC4E", "gcat", None), ("SLC4E", "gcat", True)])
        self.assertEqual(out["pads"], [{"site": "Vandenberg", "code": "SLC4E", "n": 2, "first": "2024-01-03",
                                        "last": "2024-02-03", "name": "Space Launch Complex 4-East, Vandenberg AFB",
                                        "lon": -120.6106, "lat": 34.632, "vehicles": [["Falcon 9", 2]]}])
        self.assertEqual((out["counts"]["with_pad"], out["counts"]["uncertain"], out["counts"]["located"]), (2, 1, 1))
        self.assertEqual(recs[0]["pad"], [-120.61, 34.63])  # where the flight path starts is left alone

    def test_vehicle_rule_names_a_blank_pad(self):
        recs = [flown("2021-010", "2021-03-01T00:00:00Z", "Ceres-1", "Jiuquan", "LC43/95A"),
                flown("2021-020", "2021-09-01T00:00:00Z", "Ceres-1", "Jiuquan", "LC43/95A"),
                flown("2020-080", "2020-11-07T07:12:00Z", "Ceres-1", "Jiuquan")]
        out = pads.assign(recs, [])
        self.assertEqual((recs[2]["pad_code"], recs[2]["pad_from"], recs[2]["pad_n"]), ("LC43/95A", "vehicle", 2))
        # the rule's own check: each named pad hidden in turn. One other launch is under VEHICLE_MIN, so none is asked.
        self.assertEqual((out["counts"]["vehicle_rule"]["named"], out["counts"]["vehicle_rule"]["same"]), (0, 0))
        self.assertEqual(out["pads"][0]["n"], 3)

    def test_vehicle_rule_holds_back(self):
        def one(*others, target=("2020-080", "2020-11-07T07:12:00Z", "Electron", "Mahia"), **kw):
            recs = list(others) + [flown(*target, **kw)]
            pads.assign(recs, [], unknown_vehicle="Not known", rule_kinds=("Orbital",))
            return recs[-1].get("pad_from")
        a, b = (flown("2020-001", "2020-01-01T00:00:00Z", "Electron", "Mahia", "LC1A"),
                flown("2020-002", "2020-06-01T00:00:00Z", "Electron", "Mahia", "LC1B"))
        self.assertIsNone(one(a, b))  # two pads in use: the vehicle does not settle it
        self.assertIsNone(one(a))     # one launch is not enough
        old = [flown("2012-00%d" % i, "2012-0%d-01T00:00:00Z" % i, "Electron", "Mahia", "LC1A") for i in (1, 2)]
        self.assertIsNone(one(*old))  # more than three years away
        unsure = [flown("2020-00%d" % i, "2020-0%d-01T00:00:00Z" % i, "Electron", "Mahia", "LC1A?") for i in (1, 2)]
        self.assertIsNone(one(*unsure))  # a pad GCAT doubts is no precedent
        near = [flown("2020-00%d" % i, "2020-0%d-01T00:00:00Z" % i, "Electron", "Mahia", "LC1A") for i in (1, 2)]
        self.assertEqual(one(*near), "vehicle")
        self.assertIsNone(one(*near, kind="Missile test"))  # a kind the rule does not read
        nk = [flown("2020-00%d" % i, "2020-0%d-01T00:00:00Z" % i, "Not known", "Mahia", "LC1A") for i in (1, 2)]
        self.assertIsNone(one(*nk, target=("2020-080", "2020-11-07T07:12:00Z", "Not known", "Mahia")))

    def test_rule_check_counts_a_wrong_answer(self):
        recs = [flown("2020-00%d" % i, "2020-0%d-01T00:00:00Z" % i, "LM-2D", "Jiuquan", "LC43/94") for i in (1, 2, 3)]
        recs.append(flown("2020-004", "2020-04-01T00:00:00Z", "LM-2D", "Jiuquan", "LC43/91"))
        rule = pads.assign(recs, [])["counts"]["vehicle_rule"]
        # only the odd one out sees one pad among the others; the rule names LC43/94 for it and is wrong
        self.assertEqual((rule["named"], rule["same"]), (1, 0))

    def test_a_reviewed_fix_names_a_pad_gcat_leaves_blank(self):
        fixes = [{"tag": "2014-019", "pad": "SH", "says": "Palmachim", "source": {"publisher": "Example", "url": "https://example.org/x"}},
                 {"tag": "2014-020", "pad": "SH", "source": {"publisher": "Example", "url": "https://example.org/y"}}]
        recs = [flown("2014-019", "2014-04-09T19:15:00Z", "Shavit", "Palmachim"),
                flown("2014-020", "2014-05-09T19:15:00Z", "Shavit", "Palmachim", "ARW")]
        out = pads.assign(recs, [], fixes)
        self.assertEqual((recs[0]["pad_code"], recs[0]["pad_from"], recs[0]["pad_says"]), ("SH", "report", "Palmachim"))
        self.assertEqual(recs[0]["pad_source"], {"publisher": "Example", "url": "https://example.org/x"})
        self.assertEqual((recs[1]["pad_code"], recs[1]["pad_from"]), ("ARW", "gcat"))  # GCAT names one now: the fix is stale
        self.assertEqual(out["fixes"], {"applied": ["2014-019"], "stale": ["2014-020"]})

    def test_ll2_pad_name_takes_gcats_code_from_flown_launches(self):
        def sched(name, site="Vandenberg"):
            return {"id": "ll2:x", "status": "upcoming", "time": "2026-12-20T00:00:00Z", "vehicle": "Falcon 9", "site": site,
                    "pad": [-120.611, 34.632], "pad_name": name, "sources": ["ll2"], "kind": "Orbital"}
        past = [flown("2026-26%d" % i, "2026-11-2%dT00:00:00Z" % i, "Falcon 9", "Vandenberg", "SLC4E",
                      pad_name="Space Launch Complex 4E") for i in (1, 2)]
        once = [flown("2026-259", "2026-11-20T00:00:00Z", "LM-6A", "Taiyuan", "LC9A", pad_name="Launch Complex 9")]
        split = [flown("2026-30%d" % i, "2026-11-2%dT00:00:00Z" % i, "Electron", "Mahia", c, pad_name="Launch Complex 1")
                 for i, c in ((1, "LC1A"), (2, "LC1B"))]
        a, b, c, d = sched("Space Launch Complex 4E"), sched("Launch Complex 9", "Taiyuan"), sched("Launch Complex 1", "Mahia"), sched("Space Launch Complex 4E", "Cape Canaveral")
        out = pads.assign(past + once + split + [a, b, c, d], [])
        self.assertEqual((a["pad_code"], a["pad_from"], a["pad_n"]), ("SLC4E", "ll2", 2))
        for r in (b, c, d):  # one flown launch only; two codes under one name; the name at another site
            self.assertNotIn("pad_code", r)
        self.assertEqual(out["counts"]["ll2_rule"], {"names": 3, "one_code": 2, "named": 1, "min": 2})
        self.assertEqual(out["pads"][-1]["n"], 2)  # a scheduled launch is not counted at the pad


class Index(unittest.TestCase):
    def test_gcat_pad_reaches_the_published_record(self):
        sites = {"VS": {"name": "Vandenberg", "gcat_name": "Vandenberg SFB", "lat": 34.63, "lon": -120.61, "country": "US"}}
        g = {"id": "gcat:2024-001", "source": "gcat", "tag": "2024-001", "time": "2024-01-03T03:44:00Z", "date": "2024-01-03",
             "vehicle_raw": "Falcon 9", "flight": "F9-286", "mission": "Starlink", "agency": "SPX", "country": "US",
             "outcome": "success", "kind": "orbital", "category": "Sat LEO", "site_code": "VS",
             "site": {"name": "Vandenberg", "lat": 34.63, "lon": -120.61, "country": "US"}, "pad_name": "SLC4E?",
             "payloads": {"count": 1, "names": ["Starlink"], "more": 0, "owners": [], "states": [], "op_orbits": []},
             "inc": 53.0}
        ix = catalog.build_index({"events": []}, {"since": "2012-01-01", "sites": sites, "launches": [g], "closures": []},
                                 [], [], "2026-11-21T00:00:00Z", pad_points=POINTS)
        r = ix["records"][0]
        self.assertEqual((r["pad_code"], r["pad_from"], r["pad_uncertain"]), ("SLC4E", "gcat", True))
        self.assertEqual((ix["pads"][0]["code"], ix["pads"][0]["lat"]), ("SLC4E", 34.632))
        self.assertEqual(ix["counts"]["pads"]["from"], {"gcat": 1})
        self.assertNotIn("pad_fixes", ix)


if __name__ == "__main__":
    unittest.main()
