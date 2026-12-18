"""Closures in missile test areas: precedent from GCAT's flights, the Live tab's rows and the feed items
(launch/testareas.py, launch-1.39)."""
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from tic_doctrine import contract, registers  # noqa: E402
from launch import feed, nms, testareas as T  # noqa: E402

AREAS = [
    {"id": "aa-pad", "name": "Pad", "state": "RU", "centre": [40.0, 60.0], "radius_km": 100, "pairs_with": ["aa-sea"]},
    {"id": "aa-sea", "name": "Sea", "state": "RU", "host": "KZ", "centre": [160.0, 57.0], "radius_km": 100,
     "pairs_with": ["aa-pad"], "gcat_dest": ["Kura"]},
    {"id": "bb", "name": "Range", "state": "CN", "centre": [88.0, 39.0], "radius_km": 200}]
HEAD = "#Launch_Tag\tLaunch_Date\tLV_Type\tLaunch_Site\tDest\tLaunchCode\tCategory\n# Updated 2026 Dec 17 2248:05\n"
LAUNCH = (HEAD + "\n".join("\t".join(r) for r in [
    ("2011-S1", "2011 May  1", "Old", "PAD", "Kura", "MS", "Test"),
    ("2020-S1", "2020 May  1", "Yars", "PAD", "Kura", "MS", "OT"),
    ("2021-S1", "2021 Jun", "Yars", "PAD?", "(Kura?)", "LS", "Test"),
    ("2022-S1", "2022 Jul  9?", "Bulava", "ELSE", "Kura 5", "MF", "OT"),
    ("2023-S1", "2023 Jul  9", "Iskander", "PAD", "-", "MS", "Weapon"),
    ("2023-S2", "2023 Aug  9", "Rocket", "PAD", "-", "SS", "Sci"),
    ("2024-001", "2024 Jan  1", "Soyuz", "PAD", "-", "OS", "Sat"),
    ("2024-S1", "2024 Jan  2", "Yars", "PAD", "Kuratown", "MS", "Test")]) + "\n").encode()
SITES = ("#Site\tShortName\tName\tTStop\tLongitude\tLatitude\tStateCode\n"
         "PAD\tPad\tThe pad\t*\t40.1\t60.1\tRU\nELSE\tElsewhere\tAt sea\t*\t10.0\t10.0\tRU\n").encode()
NOW = datetime(2026, 12, 18, 12, tzinfo=timezone.utc)


def box(lon, lat):
    return [[lon - 1, lat - 1], [lon + 1, lat - 1], [lon + 1, lat + 1], [lon - 1, lat + 1], [lon - 1, lat - 1]]


def area(key, tid, a, b, **kw):
    t = next(x for x in AREAS if x["id"] == tid)
    return {"source": "faa-nms", "id": key, "ring": box(*t["centre"]), "windows": [{"start": a, "end": b}],
            "span": {"start": a, "end": b}, "issued": "2026-12-17T01:00:00Z", "state": t["state"], "kept": "unl-area",
            "test_area": {k: t[k] for k in ("id", "name", "state", "host") if k in t}, **kw}


def snap(*areas):
    return {"generated_at": "2026-12-18T12:00:00Z", "areas": list(areas), "nms": {"notices": [
        {"number": "A1/26", "fir": "ZWUQ", "lower": "GND", "upper": "UNL"}]}, "lanes": {
        "nms": {"status": "ok", "fetched_at": "2026-12-18T11:59:00Z"}}}


class Precedent(unittest.TestCase):
    def setUp(self):
        self.doc = T.flights_doc(LAUNCH, SITES)
        self.p = T.precedents(self.doc, AREAS)

    def test_combat_orbital_and_earlier_flights_are_left_out(self):
        self.assertEqual([r[0] for r in self.doc["flights"]], ["2020-S1", "2021-S1", "2022-S1", "2023-S2", "2024-S1"])
        self.assertEqual(self.doc["flights"][1][1], "2021-06")   # as exact as GCAT gives it
        self.assertEqual(T.gcat_stamp(self.doc), "2026-12-17T22:48:05Z")

    def test_from_and_into(self):
        pad, sea = self.p["aa-pad"], self.p["aa-sea"]
        self.assertEqual((pad["n"], pad["from"], pad["into"], pad["suborbital"]), (3, 3, 0, 1))
        self.assertEqual((sea["n"], sea["from"], sea["into"]), (3, 0, 3))   # "Kuratown" is another place
        self.assertEqual(sea["last"]["tag"], "2022-S1")
        self.assertEqual(sea["text"], "3 missile test flights since 2012 (0 from it, 3 into it), last 9 Jul 2022 (Bulava)")
        self.assertEqual(self.p["bb"]["text"], "no missile test flight from or into it since 2012")

    def test_the_file_round_trips(self):
        self.assertEqual(json.loads(T.dump_flights(self.doc)), self.doc)

    def test_every_listed_area_has_a_precedent_from_the_committed_file(self):
        doc = T.with_precedent({"areas": nms.test_areas()}, T.load_flights(ROOT))
        self.assertTrue(all(a["precedent"]["text"] for a in doc["areas"]))
        kura = next(a for a in doc["areas"] if a["id"] == "ru-kura")["precedent"]
        self.assertGreater(kura["into"], 60)


class Live(unittest.TestCase):
    def test_which_closures_count(self):
        a = area("A1/26 ZWUQ", "bb", "2026-12-18T13:00:00Z", "2026-12-18T14:00:00Z")
        listed = area("A2/26 ZWUQ", "bb", "2026-12-18T13:00:00Z", "2026-12-18T14:00:00Z")
        listed["test_area"]["listed"] = "Falcon 9"
        s = snap(a, listed,
                 area("A3/26 ZWUQ", "bb", "2026-12-18T09:00:00Z", "2026-12-18T11:00:00Z"),   # over
                 area("A4/26 ZWUQ", "bb", "2026-12-18T13:00:00Z", "2026-12-18T14:00:00Z", off_live="airdrop or airlift"),
                 area("A5/26 ZWUQ", "bb", "2026-12-18T13:00:00Z", "2026-12-18T14:00:00Z", off_live="missile firing"),
                 area("A6/26 ZWUQ area 1", "bb", "2026-12-18T13:00:00Z", "2026-12-18T14:00:00Z"),
                 area("A6/26 ZWUQ area 2", "bb", "2026-12-18T13:00:00Z", "2026-12-18T14:00:00Z"))
        c = {x["key"]: x for x in T.closures(s, NOW)}
        self.assertEqual(sorted(c), ["A1/26 ZWUQ", "A5/26 ZWUQ", "A6/26 ZWUQ"])
        self.assertEqual((c["A6/26 ZWUQ"]["area_i"], c["A5/26 ZWUQ"]["missile_text"]), ([5, 6], True))

    def test_rows_join_by_area_pair_and_time(self):
        s = snap(area("A1/26 ZWUQ", "bb", "2026-12-18T13:00:00Z", "2026-12-18T14:00:00Z"),
                 area("A2/26 ZWUQ", "bb", "2026-12-18T16:30:00Z", "2026-12-18T17:00:00Z"),
                 area("A3/26 ZWUQ", "bb", "2026-12-18T21:00:00Z", "2026-12-18T22:00:00Z"),
                 area("A4/26 ZWUQ", "bb", "2026-12-10T00:00:00Z", "2027-01-10T00:00:00Z"),
                 area("N1/26 UWWW", "aa-pad", "2026-12-18T13:00:00Z", "2026-12-19T14:00:00Z"),
                 area("Y1/26 UHMM", "aa-sea", "2026-12-19T13:00:00Z", "2026-12-19T15:00:00Z"))
        rows = T.live(s, AREAS, None)["rows"]
        self.assertEqual([[n["key"] for n in r["notices"]] for r in rows],
                         [["N1/26 UWWW", "Y1/26 UHMM"], ["A1/26 ZWUQ", "A2/26 ZWUQ"], ["A3/26 ZWUQ"], ["A4/26 ZWUQ"]])
        self.assertEqual([r["standing"] for r in rows], [False, False, False, True])
        self.assertEqual([a["id"] for a in rows[0]["areas"]], ["aa-pad", "aa-sea"])
        self.assertEqual(len(rows[1]["windows"]), 2)

    def test_feed_item(self):
        s = snap(area("A1/26 ZWUQ", "bb", "2026-12-18T13:00:00Z", "2026-12-18T14:00:00Z"))
        s["tests"] = T.live(s, AREAS, T.flights_doc(LAUNCH, SITES))
        doc = feed.build_feed(s)
        p = next(f for f in doc["features"] if ":test-area:" in f["properties"]["id"])["properties"]
        self.assertEqual((p["id"], p["tier"], p["kind"]), ("launch:test-area:A1/26-ZWUQ", "routine", "observation"))
        self.assertEqual((p["event_start"], p["event_end"]), ("2026-12-18T13:00:00Z", "2026-12-18T14:00:00Z"))
        self.assertIn("not that a test will occur", p["summary"])
        self.assertIn("GND to UNL", p["summary"])
        self.assertEqual(p["countries"], ["CN"])
        regs = registers.ids(ROOT / "doctrine")
        for f in doc["features"]:
            self.assertEqual([m for _, sev, m in contract.check(f, regs) if sev == "error"], [])



class Claims(unittest.TestCase):
    DOC = {"analysts": {"ann": {"name": "Ann Analyst"}}, "claims": [
        {"id": "c1", "analyst": "ann", "platform": "x", "url": None, "posted_utc": None,
         "posted_by_utc": "2026-12-17T12:37:00Z", "claim": "A test may come.", "area": "bb", "notices": []},
        {"id": "c2", "analyst": "ann", "platform": "x", "url": "https://example.org/1",
         "posted_utc": "2026-12-01T00:00:00Z", "claim": "An old one.", "area": None, "notices": []}]}

    def test_a_claim_is_named_unverified_and_changes_no_row_or_item(self):
        s = snap(area("A1/26 ZWUQ", "bb", "2026-12-19T01:00:00Z", "2026-12-19T02:00:00Z"))
        bare, got = T.live(s, AREAS, None), T.live(s, AREAS, None, self.DOC)
        self.assertEqual([(c["id"], c["by"], c["check"], c["area_name"]) for c in got["claims"]],
                         [("c1", "Ann Analyst", "unverified", "Range")])   # c2 is over a week old
        self.assertEqual({k: v for k, v in got.items() if k != "claims"},
                         {k: v for k, v in bare.items() if k != "claims"})

    def test_bad_claims_are_refused(self):
        def bad(**kw):
            return T.check_claims({**self.DOC, "claims": [{**self.DOC["claims"][0], **kw}]}, AREAS)
        self.assertEqual(T.check_claims(self.DOC, AREAS), [])
        for kw in ({"analyst": "nobody"}, {"area": "zz"}, {"platform": "fax"}, {"posted_utc": "2026-12-17T12:00:00Z"},
                   {"posted_by_utc": None}, {"posted_by_utc": "17 Dec"}, {"url": "http://x"}, {"claim": "x" * 301},
                   {"text": "the post"}):
            self.assertTrue(bad(**kw), kw)

    def test_the_file_on_disk_is_sound(self):
        areas = json.loads((ROOT / nms.TEST_AREAS).read_text(encoding="utf-8"))["areas"]
        self.assertTrue(T.load_claims(ROOT, areas)["claims"])


if __name__ == "__main__":
    unittest.main()
