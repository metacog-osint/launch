"""launch/repeats.py: the earlier launches that used a closure area, and the payload series they point to. Offline."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from launch import repeats as R  # noqa: E402

PAD = [40.5749, 62.9273]       # Plesetsk, LC-35/1
BOX = [[33.0, 70.0], [35.0, 70.0], [35.0, 71.0], [33.0, 71.0], [33.0, 70.0]]
NM = 1 / 60                    # a minute of arc of latitude, in degrees
CAL = {"groups": {"1": {"k": 63, "n": 87, "rate": 0.72, "lo": 0.62, "hi": 0.81},
                  "2+": {"k": 53, "n": 61, "rate": 0.87, "lo": 0.76, "hi": 0.94}}}


def moved(ring, north_nm=0.0):
    return [[x, round(y + north_nm * NM, 5)] for x, y in ring]


def flown(n, time, series="Yaogan", vehicle="LM-6A", rings=(BOX,), pad=PAD, **kw):
    return {"id": f"gcat:{n}", "time": time, "status": "launched", "kind": "Orbital", "vehicle": vehicle, "pad": pad,
            "programmes": [series] if series else [], "mtype": "Military / intelligence", "flight": f"{series} {n}",
            "closures": [{"ring": r, "area": f"A{n}"} for r in rings], **kw}


def due(**kw):
    return {"id": "ll2:x", "ll2": "x", "time": "2026-12-18T17:10:00Z", "status": "upcoming", "kind": "Orbital",
            "vehicle": "LM-6A", "pad": PAD, "live": {"closures": [{"i": 0, "area": "A1/26", "role": "path"}]}, **kw}


def attach(rec, past, ring=BOX, cal=CAL):
    done = R.attach([*past, rec], {}, [{"ring": ring}], {"payload_series": cal})
    return done, rec["call"]["payload_series"]


class SameArea(unittest.TestCase):
    def test_within_a_minute_of_arc(self):
        self.assertTrue(R.same(BOX, BOX))
        self.assertTrue(R.same(BOX, moved(BOX, 1)))          # the notices' own rounding
        self.assertFalse(R.same(BOX, moved(BOX, 1.2)))
        self.assertTrue(R.same(BOX, BOX[2:4] + BOX[:3]))     # another first corner
        self.assertTrue(R.same(BOX, BOX[::-1]))              # the other way round

    def test_both_ways(self):
        """Every corner of each: an area that holds all of another's corners and one more is not the same."""
        more = BOX[:-1] + [[32.0, 70.5], BOX[0]]
        self.assertFalse(R.same(BOX, more))
        self.assertFalse(R.same(more, BOX))

    def test_over_the_date_line(self):
        a = [[179.995, 10.0], [178.0, 10.0], [178.0, 12.0], [179.995, 10.0]]
        self.assertTrue(R.same(a, [[-179.995, 10.0], [178.0, 10.0], [178.0, 12.0], [-179.995, 10.0]]))


class Earlier(unittest.TestCase):
    def ids(self, past, before="2026-12-18T17:10:00Z", pad=PAD, ring=BOX):
        return [d["id"] for d, _ in R.earlier(pad, [ring], before, R.index(past, {}))]

    def test_only_launches_before_this_one(self):
        past = [flown(1, "2026-01-01T00:00:00Z"), flown(2, "2026-06-01T00:00:00Z"), flown(3, "2026-09-01T00:00:00Z")]
        self.assertEqual(self.ids(past), ["gcat:1", "gcat:2", "gcat:3"])
        self.assertEqual(self.ids(past, before="2026-06-01T00:00:00Z"), ["gcat:1"])    # not the launch itself

    def test_left_out(self):
        past = [flown(1, "2026-01-01T00:00:00Z", pad=[60.0, 50.0]),                    # another site
                flown(2, "2026-01-02T00:00:00Z", status="upcoming"),
                flown(3, "2026-01-03T00:00:00Z", rings=(moved(BOX, 30),))]             # another area
        self.assertEqual(self.ids(past), [])
        near = [[40.4, 62.8], [40.7, 62.8], [40.7, 63.0], [40.4, 62.8]]                # round the pad
        self.assertEqual(self.ids([flown(4, "2026-01-04T00:00:00Z", rings=(near,))], ring=near), [])

    def test_charted_areas_count(self):
        r = flown(1, "2026-01-01T00:00:00Z", rings=(), chart=["hist:a"])
        self.assertEqual([x["id"] for x, _ in R.index([r], {"hist:a": {"areas": [{"ring": BOX}]}})], ["gcat:1"])

    def test_angara_11_dec_2026(self):
        """The Angara-1.2 of 11 Dec 2026: its areas repeat those of 21 Aug 2025 and 23 Apr 2026, as charted, and not
        those of the Angara-1.2 of 25 Nov 2025, which flew another way."""
        def rec(i, time, *rings):
            return flown(i, time, "Kosmos (Russian military)", "Angara-1.2", rings)
        past = [
            rec("2025-182", "2025-08-21T09:32:00Z",
                [[-127.211389, 32.846667], [-128.701944, 33.101389], [-129.628611, 28.600556], [-128.269444, 28.336667], [-127.211389, 32.846667]],
                [[33.869444, 70.771111], [32.611389, 70.565556], [33.957222, 69.580278], [35.220278, 69.763611], [33.869444, 70.771111]]),
            rec("2025-273", "2025-11-25T13:42:00Z",
                [[51.22517, 74.066713], [49.216832, 72.950047], [50.600169, 72.73338], [52.679218, 73.881617], [51.22517, 74.066713]]),
            rec("2026-090", "2026-04-23T08:29:00Z",
                [[-128.70071, 33.1005], [-129.621043, 28.600167], [-128.257043, 28.323833], [-127.20421, 32.838167], [-128.70071, 33.1005]],
                [[32.914444, 71.886111], [32.083333, 72.383333], [32.083333, 71.75], [32.914444, 71.886111]])]
        live = {
            "A5922/26": [[-128.26167, 28.32861], [-129.62389, 28.60028], [-128.70111, 33.10083], [-127.20694, 32.84139], [-128.26167, 28.32861]],
            "Q3691/26 area 1": [[33.95722, 69.58028], [35.22028, 69.76361], [33.86944, 70.77111], [32.61139, 70.56556], [33.95722, 69.58028]],
            "Q3691/26 area 2": [[32.91444, 71.88611], [32.08333, 71.75], [32.08333, 72.38333], [32.91444, 71.88611]]}
        r = due(time="2026-12-11T10:50:00Z", vehicle="Angara-1.2",
                live={"closures": [{"i": i, "area": a, "level": "time and place"} for i, a in enumerate(live)]})
        R.attach([*past, r], {}, [{"ring": x} for x in live.values()], {"payload_series": CAL})
        got = {x["area"]: [d["id"] for d in x["launches"]] for x in r["live"]["repeats"]}
        self.assertEqual(got, {"A5922/26": ["gcat:2026-090", "gcat:2025-182"], "Q3691/26 area 1": ["gcat:2025-182"],
                               "Q3691/26 area 2": ["gcat:2026-090"]})
        c = r["call"]["payload_series"]
        self.assertEqual((c["made"], c["value"], c["shared_by"], c["p"]), (True, "Kosmos (Russian military)", 2, 0.87))


class Call(unittest.TestCase):
    def test_agree(self):
        two = [flown(1, "2026-01-01T00:00:00Z"), flown(2, "2026-06-01T00:00:00Z")]
        r = due()
        done, c = attach(r, two)
        self.assertEqual(done, 1)
        self.assertEqual(c, {"made": True, "value": "Yaogan", "p": 0.87, "lo": 0.76, "hi": 0.94, "right": 53, "cases": 61,
                             "shared_by": 2, "confidence": "moderate", "inputs": ["repeat areas"], "areas": ["A1/26"]})
        self.assertEqual([(x["area"], x["n"], x["launches"][0]["id"]) for x in r["live"]["repeats"]], [("A1/26", 2, "gcat:2")])
        self.assertIn("payload series Yaogan is very likely (87% chance). The 87% is how often this rule was right when tested on "
                      "past launches: 53 of 61. Confidence: moderate, because two or more earlier launches agree.", R.words(r))
        _, c = attach(due(), two[:1])
        self.assertEqual((c["p"], c["confidence"], c["shared_by"]), (0.72, "low", 1))

    def not_made(self, past, why, **kw):
        r = due()
        _, c = attach(r, past, **kw)
        self.assertFalse(c["made"])
        self.assertIn(why, c["why"])
        self.assertNotIn("p", c)
        return r

    def test_disagree(self):
        r = self.not_made([flown(1, "2026-01-01T00:00:00Z"), flown(2, "2026-02-01T00:00:00Z", "Gaofen"),
                           flown(3, "2026-03-01T00:00:00Z")], "different series: Yaogan 2, Gaofen 1")
        self.assertEqual(r["live"]["repeats"][0]["n"], 3)    # the launches are still named
        self.assertIn("Payload series unclear: earlier launches on this area flew different series", R.words(r))
        self.assertEqual(r["call"]["payload_series"]["state"], "unclear")

    def test_heading_is_no_series(self):
        self.not_made([flown(1, "2026-01-01T00:00:00Z", "Rideshare")], "no series with a name of its own (Rideshare)")

    def test_too_few_cases(self):
        past = [flown(1, "2026-01-01T00:00:00Z")]
        self.not_made(past, "too few past cases", cal={"groups": {"1": {"k": 15, "n": 19, "rate": 0.79, "lo": 0.5, "hi": 0.9}}})
        self.not_made(past, "too few past cases", cal=None)

    def test_other_vehicle_or_payload_not_known(self):
        self.not_made([flown(1, "2026-01-01T00:00:00Z", vehicle="LM-4B"),
                       flown(2, "2026-02-01T00:00:00Z", None, mtype="Payload not known")], "no earlier launch of this vehicle")

    def test_no_earlier_launch_and_no_area(self):
        self.assertEqual(R.words(self.not_made([], "no earlier launch used this area")), "")
        r = due(live={"closures": [{"i": 0, "area": "A1/26", "role": "off", "level": "time"}]})   # shares the hours only
        _, c = attach(r, [flown(1, "2026-01-01T00:00:00Z")])
        self.assertIn("no closure area away from its pad", c["why"])
        self.assertNotIn("repeats", r["live"])

    def test_vehicle(self):
        past = [flown(1, "2026-01-01T00:00:00Z"), flown(2, "2026-02-01T00:00:00Z", "Gaofen")]
        self.assertEqual(R.call_vehicle(past, CAL)["value"], "LM-6A")
        past.append(flown(3, "2026-03-01T00:00:00Z", vehicle="LM-4B"))
        self.assertIn("different vehicles: LM-6A 2, LM-4B 1", R.call_vehicle(past, CAL)["why"])


NEAR_CAL = {"iou": 0.7, "all": {"k": 31, "n": 44, "rate": 0.7, "lo": 0.55, "hi": 0.83}}


class Near(unittest.TestCase):
    """An area that overlaps an earlier launch's by NEAR_IOU or more, where none is the same (launch-1.47)."""
    def attach(self, past, ring=BOX, cal=NEAR_CAL, **kw):
        r = due(**kw)
        R.attach([*past, r], {}, [{"ring": ring}], {"payload_series": CAL, "near_series": cal})
        return r, r["call"]["payload_series"]

    def test_overlapping_area_names_the_series(self):
        # BOX is a degree of latitude tall: 6 NM north, it overlaps by 0.9 / 1.1.
        r, c = self.attach([flown(1, "2026-01-01T00:00:00Z", rings=(moved(BOX, 6),))])
        self.assertTrue(c["made"])
        self.assertEqual((c["value"], c["p"], c["right"], c["cases"], c["inputs"], c["confidence"]),
                         ("Yaogan", 0.7, 31, 44, [R.NEAR_INPUT], "low"))
        self.assertAlmostEqual(c["iou"], 0.82, delta=0.01)
        self.assertEqual(r["live"]["near"][0]["n"], 1)
        self.assertNotIn("repeats", r["live"])
        w = R.words(r)
        self.assertIn("No earlier launch of this vehicle used the same area", w)
        self.assertIn("by up to 82% (intersection over union)", w)
        self.assertIn("From that alone, payload series Yaogan is likely (70% chance)", w)
        self.assertIn("are not the same", w)

    def test_too_little_overlap(self):
        r, c = self.attach([flown(1, "2026-01-01T00:00:00Z", rings=(moved(BOX, 24),))])   # 0.6 / 1.4
        self.assertFalse(c["made"])
        self.assertEqual(c["why"], R.NOT_USED)
        self.assertNotIn("near", r.get("live") or {})

    def test_exact_repeat_comes_first(self):
        _, c = self.attach([flown(1, "2026-01-01T00:00:00Z", "Gaofen", rings=(moved(BOX, 6),)),
                            flown(2, "2026-02-01T00:00:00Z")])
        self.assertEqual((c["value"], c["inputs"]), ("Yaogan", [R.INPUT]))

    def test_disagree(self):
        r, c = self.attach([flown(1, "2026-01-01T00:00:00Z", rings=(moved(BOX, 6),)),
                            flown(2, "2026-02-01T00:00:00Z", "Gaofen", rings=(moved(BOX, -6),))])
        self.assertFalse(c["made"])
        self.assertIn("areas overlapping this one flew different series", c["why"])
        self.assertIn("Payload series unclear", R.words(r))

    def test_coastal_china_left_out_and_cal_needed(self):
        past = [flown(1, "2026-01-01T00:00:00Z", rings=(moved(BOX, 6),))]
        _, c = self.attach(past, actor="CN", site="Wenchang")
        self.assertIn("China coastal", c["why"])
        _, c = self.attach(past, cal=None)
        self.assertIn("too few past cases", c["why"])

    def test_calibration_rows(self):
        past = [flown(1, "2026-01-01T00:00:00Z", rings=(moved(BOX, 6),)), flown(2, "2026-02-01T00:00:00Z"),
                flown(3, "2026-03-01T00:00:00Z", "Gaofen", rings=(moved(BOX, -6),))]
        rows = {x["id"]: x["series"] for x in R.cases_near(past, {})}
        self.assertNotIn("gcat:1", rows)
        self.assertEqual((rows["gcat:2"]["said"], rows["gcat:2"]["right"]), ("Yaogan", True))
        self.assertFalse(rows["gcat:3"]["right"])       # 1 and 2 overlap it, both Yaogan; it flew Gaofen
        self.assertEqual(R.calibrate(past, {})["near_series"]["all"]["n"], 2)


class Calibration(unittest.TestCase):
    def test_each_launch_from_those_before_it(self):
        past = [flown(1, "2026-01-01T00:00:00Z"), flown(2, "2026-02-01T00:00:00Z"), flown(3, "2026-03-01T00:00:00Z", "Gaofen"),
                flown(4, "2026-04-01T00:00:00Z")]
        rows = {r["id"]: r["series"] for r in R.cases(past, {})}
        self.assertNotIn("gcat:1", rows)                     # nothing flew there before it
        self.assertEqual([(k, v["said"], v["right"], v["agree"]) for k, v in rows.items()],
                         [("gcat:2", "Yaogan", True, True), ("gcat:3", "Yaogan", False, True), ("gcat:4", "Yaogan", True, False)])
        cal = R.calibrate(past, {})["payload_series"]        # the fourth's earlier launches disagree, so no call
        self.assertEqual([(g, c["k"], c["n"]) for g, c in cal["groups"].items()], [("1", 1, 1), ("2+", 0, 1)])

    def test_file(self):
        doc = json.loads((ROOT / "history" / "repeat_cal.json").read_text(encoding="utf-8"))
        for key in ("payload_series", "vehicle"):
            g = doc[key]["groups"]
            self.assertEqual(set(g), {"1", "2+"})
            self.assertEqual(sum(c["n"] for c in g.values()), doc[key]["all"]["n"])
            for c in g.values():
                self.assertGreaterEqual(c["n"], R.MIN_CASES)
                self.assertEqual(c["rate"], round(c["k"] / c["n"], 2))
                self.assertTrue(c["lo"] <= c["rate"] <= c["hi"])


class Suborbital(unittest.TestCase):
    def test_the_reason_is_given(self):
        """HASTE, a suborbital Electron from Wallops: no call, and why."""
        r = due(kind="Suborbital rocket", vehicle="Electron", pad=[-75.488235, 37.833262], live=None)
        R.attach([r], {}, [], {"payload_series": CAL})
        self.assertEqual(r["call"]["payload_series"],
                         {"made": False, "state": "does not apply", "why": "a suborbital flight has no orbit to read"})
        r = due(pad=None)
        R.attach([r], {}, [], {"payload_series": CAL})
        self.assertEqual(r["call"]["payload_series"], {"made": False, "state": "unknown", "why": "its pad is not known"})
        r = due(kind="Not known")                  # not said to be suborbital
        R.attach([r], {}, [], {"payload_series": CAL})
        self.assertEqual(r["call"]["payload_series"]["state"], "unknown")


VCAL = {"groups": {"1": {"k": 100, "n": 116, "rate": 0.86, "lo": 0.79, "hi": 0.92},
                   "2+": {"k": 133, "n": 137, "rate": 0.97, "lo": 0.93, "hi": 0.99}}}
SITES = {"Plesetsk": {"pad": [40.6, 62.9]}}


class Unlisted(unittest.TestCase):
    """The vehicle call for a closure no schedule lists a launch for."""

    def row(self, past, rings=(BOX,), keys=("A1/26 ULLL",), cal=VCAL):
        u = {"id": "unlisted:" + keys[0], "site": "Plesetsk", "start": "2026-12-18T02:20:00Z",
             "notices": [{"key": k, "source": "faa-nms"} for k in keys]}
        areas = [{"id": k, "ring": r} for k, r in zip(keys, rings)] + [{"id": "other", "ring": moved(BOX, 60)}]
        done = R.attach_unlisted([u], past, {}, areas, SITES, {"vehicle": cal})
        self.assertEqual(done, 1 if u.get("repeats") else 0)
        return u, u["call"]["vehicle"]

    def test_agree(self):
        one, two = flown(1, "2026-01-01T00:00:00Z"), flown(2, "2026-06-01T00:00:00Z", "Gaofen")   # any payload counts
        u, c = self.row([one, two])
        self.assertEqual(c, {"made": True, "value": "LM-6A", "p": 0.97, "lo": 0.93, "hi": 0.99, "right": 133, "cases": 137,
                             "shared_by": 2, "confidence": "moderate", "inputs": ["repeat areas"], "areas": ["A1/26 ULLL"]})
        self.assertEqual([(x["area"], x["n"], x["launches"][0]["id"]) for x in u["repeats"]], [("A1/26 ULLL", 2, "gcat:2")])
        w = R.words_unlisted(u)
        self.assertIn("Closure area A1/26 ULLL repeats the area of 2 earlier launches from this site: LM-6A on 2026-06-01", w)
        self.assertIn("if a launch flies, vehicle LM-6A is almost certain (97% chance). The 97% is how often this rule was right "
                      "when tested on past launches: 133 of 137. Confidence: moderate, because", w)
        _, c = self.row([one])
        self.assertEqual((c["p"], c["confidence"], c["shared_by"]), (0.86, "low", 1))

    def test_site_unclear_makes_no_call(self):
        u = {"id": "unlisted:A1/26 ULLL", "site": None, "start": "2026-12-18T02:20:00Z",
             "notices": [{"key": "A1/26 ULLL", "source": "faa-nms"}]}
        R.attach_unlisted([u], [flown(1, "2026-01-01T00:00:00Z")], {}, [{"id": "A1/26 ULLL", "ring": BOX}], SITES,
                          {"vehicle": VCAL})
        self.assertEqual(u["call"]["vehicle"], {"made": False, "state": "unclear", "why": "the closure's site is unclear"})
        self.assertNotIn("repeats", u)
        self.assertEqual(R.words_unlisted(u), "Vehicle unclear: the closure's site is unclear.")

    def test_disagree(self):
        u, c = self.row([flown(1, "2026-01-01T00:00:00Z"), flown(2, "2026-02-01T00:00:00Z", vehicle="LM-4B")])
        self.assertEqual(c, {"made": False, "state": "unclear",
                             "why": "earlier launches on this area flew different vehicles: LM-4B 1, LM-6A 1"})
        self.assertEqual(u["repeats"][0]["n"], 2)

    def test_none_used_it(self):
        u, c = self.row([flown(1, "2026-01-01T00:00:00Z", rings=(moved(BOX, 5.5),)),       # near is not the same
                         flown(2, "2026-12-18T02:30:00Z")])                                 # flew in this very window
        self.assertEqual(c, {"made": False, "state": "unknown", "why": "no earlier launch used this area"})
        self.assertNotIn("repeats", u)
        self.assertEqual(R.words_unlisted(u), "Vehicle unknown: no earlier launch used this area.")

    def test_two_notices_are_one_closure(self):
        other = moved(BOX, 200)
        u, c = self.row([flown(1, "2026-01-01T00:00:00Z"), flown(2, "2026-02-01T00:00:00Z", rings=(other,), vehicle="LM-4B")],
                        (BOX, other), ("A1/26 ULLL", "A2/26 ULLL"))
        self.assertFalse(c["made"])                   # each area points to another vehicle
        self.assertEqual([x["area"] for x in u["repeats"]], ["A1/26 ULLL", "A2/26 ULLL"])

    def test_area_at_the_pad_says_nothing(self):
        near = [[40.4, 62.8], [40.7, 62.8], [40.7, 63.0], [40.4, 62.8]]
        _, c = self.row([flown(1, "2026-01-01T00:00:00Z")], (near,))
        self.assertIn("more than 50 NM from the site's pad", c["why"])

    def test_no_call_without_the_rates(self):
        self.assertEqual(R.words_unlisted({}), "")
        _, c = self.row([flown(1, "2026-01-01T00:00:00Z")], cal=None)
        self.assertFalse(c["made"])


class Listed(unittest.TestCase):
    """attach_listed: a listing that names the payload says so in place of a no-call reason."""

    def rec(self, payload, mtype, programmes=(), call=None):
        r = due(payload=payload, mtype=mtype, programmes=list(programmes))
        r["call"] = {"payload_series": call or {"made": False, "state": "unknown", "why": "no earlier launch used this area"}}
        return r

    def test_series_named(self):
        r = self.rec("Starlink Group 15-21", "LEO broadband constellation", ["Starlink"])
        self.assertEqual(R.attach_listed([r]), 1)
        c = r["call"]["payload_series"]
        self.assertEqual((c["made"], c["state"], c["listed"]), (False, "schedule", "Starlink"))

    def test_payload_name_where_no_series(self):
        r = self.rec("Metop-SG B1", "Weather", ["Weather (other)"])
        R.attach_listed([r])
        self.assertEqual(r["call"]["payload_series"]["listed"], "Metop-SG B1")

    def test_question_mark_kept(self):
        r = self.rec("SatNet LEO Group TBD?", "LEO broadband constellation", ["Guowang (SatNet)"])
        R.attach_listed([r])
        self.assertEqual(r["call"]["payload_series"]["listed"], "Guowang (SatNet) (with a question mark in the listing)")

    def test_unnamed_listings_left(self):
        for payload, mtype in (("Unknown Payload", "Payload not known"), ("USSF-xxx", "Military / intelligence"),
                               ("Demo Flight", "Test flight")):
            r = self.rec(payload, mtype)
            self.assertEqual(R.attach_listed([r]), 0)
            self.assertEqual(r["call"]["payload_series"]["state"], "unknown")

    def test_call_made_stands(self):
        made = {"made": True, "value": "Guowang (SatNet)", "p": 0.87}
        r = self.rec("SatNet LEO Group TBD?", "LEO broadband constellation", ["Guowang (SatNet)"], call=made)
        self.assertEqual(R.attach_listed([r]), 0)
        self.assertIs(r["call"]["payload_series"], made)

    def test_suborbital_stands(self):
        r = self.rec("Starlink", "LEO broadband constellation", ["Starlink"],
                     call={"made": False, "state": "does not apply", "why": "a suborbital flight has no orbit to read"})
        self.assertEqual(R.attach_listed([r]), 0)


if __name__ == "__main__":
    unittest.main()
