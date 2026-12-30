"""launch/readernotes.py: what the published data says of an assessment a sender sent. Offline, invented launches."""
import json
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from launch import readernotes as R  # noqa: E402

PAD, OTHER = [100.0, 40.0], [10.0, 0.0]
SITES = [{"name": "Testland", "lon": 100.0, "lat": 40.0}, {"name": "Elsewhere", "lon": 10.0, "lat": 0.0}]


def box(lon, lat):
    return [[lon - .5, lat - .5], [lon + .5, lat - .5], [lon + .5, lat + .5], [lon - .5, lat + .5], [lon - .5, lat - .5]]


SOUTH, EAST = box(100, 32), box(112, 40)   # Testland flies polar orbits only, so the east is off every heading


def flew(n, vehicle="LM-6A", series="Yaogan", ring=None, pad=PAD, inc=90.0, time=None, **kw):
    return {"id": f"gcat:{n}", "status": "launched", "kind": "Orbital", "time": time or f"2025-01-{n:02d}T00:00:00Z", "label": f"{vehicle} | {series} {n}",
            "vehicle": vehicle, "payload": f"{series} {n}", "programmes": [series], "mtype": "Military / intelligence", "flight": f"{series} {n}",
            "pad": pad, "site": "Testland", "inc": inc, "closures": [{"ring": ring, "area": f"X{n}/25 ZZZZ"}] if ring else [], **kw}


def evidence(records, ring=SOUTH):
    return R.Evidence({"areas": [{"key": "A1/26 ZZZZ", "ring": ring}]}, {"records": records, "sites": SITES}, {})


def note(**kw):
    return {"about": {"kind": "closure", "keys": ["A1/26 ZZZZ"], "label": "A1/26 ZZZZ", "start": "2026-01-10T00:00:00Z"}, "changed": "2026-01-09T00:00:00Z",
            **{k: "" for k in ("site", "vehicle", "payload", "reason", "source", "sure")}, **kw}


def row(i, n, shown=None, status="new"):
    return {"id": i, "sent_at": "2026-01-09T01:00:00Z", "status": status, "body": json.dumps({"format": "launch-note-send/1", "note": n, "shown": shown})}


class Check(unittest.TestCase):
    def verdicts(self, n, ev, shown=None):
        c = R.check(n, shown, ev)
        return c["verdict"], {f["field"]: f["verdict"] for f in c["findings"]}

    def test_the_same_area_flown_before_supports_site_vehicle_and_payload(self):
        ev = evidence([flew(1, ring=SOUTH), flew(2, ring=SOUTH)])
        v, by = self.verdicts(note(site="testland", vehicle="CZ-6A", payload="Yaogan 45"), ev)
        self.assertEqual((v, set(by.values())), (R.SUPPORTED, {R.SUPPORTED}))

    def test_an_overlapping_area_supports_the_site_only(self):
        ev = evidence([flew(1, ring=box(100.05, 32))])
        self.assertEqual(self.verdicts(note(site="Testland", vehicle="LM-6A"), ev)[1], {"site": R.SUPPORTED, "vehicle": R.UNSURE})

    def test_an_area_off_every_heading_contradicts_the_site(self):
        c = R.check(note(site="40.0, 100.0"), None, evidence([flew(1)], EAST))
        self.assertEqual(c["verdict"], R.CONTRADICTED)
        self.assertIn("does not rule out a missile", c["findings"][0]["why"])

    def test_fitting_a_heading_alone_cannot_tell(self):
        self.assertEqual(self.verdicts(note(site="Testland"), evidence([flew(1)]))[0], R.UNSURE)
        self.assertEqual(self.verdicts(note(site="Elsewhere"), evidence([flew(1)]))[0], R.UNSURE)   # no heading known there
        self.assertEqual(self.verdicts(note(site="Nowhere"), evidence([flew(1)]))[0], R.UNSURE)

    def test_a_vehicle_the_area_never_saw(self):
        two = [flew(1, ring=SOUTH), flew(2, ring=SOUTH)]
        self.assertEqual(self.verdicts(note(site="Testland", vehicle="Falcon 9"), evidence(two))[1]["vehicle"], R.CONTRADICTED)
        self.assertEqual(self.verdicts(note(site="Testland", vehicle="Falcon 9"), evidence(two[:1]))[1]["vehicle"], R.UNSURE)
        self.assertEqual(self.verdicts(note(vehicle="LM-6A"), evidence(two + [flew(3, "LM-4C", ring=SOUTH)]), {"site": "Testland"})[1]["vehicle"], R.UNSURE)

    def test_a_vehicle_that_never_flew_from_the_site(self):
        away = [flew(20 + i, "Falcon 9", pad=OTHER, inc=30.0) for i in range(2)]
        self.assertEqual(self.verdicts(note(site="Testland", vehicle="Falcon 9"), evidence([flew(i) for i in range(1, 21)] + away))[1]["vehicle"], R.CONTRADICTED)
        self.assertEqual(self.verdicts(note(site="Testland", vehicle="Falcon 9"), evidence([flew(1)] + away))[1]["vehicle"], R.UNSURE)

    def test_only_launches_before_the_closure_count(self):
        ev = evidence([flew(1, ring=SOUTH, time="2026-02-01T00:00:00Z")])
        self.assertEqual(self.verdicts(note(site="Testland"), ev)[0], R.UNSURE)

    def test_a_closure_that_ended_and_a_note_of_reasoning_only(self):
        ev = evidence([flew(1, ring=SOUTH)])
        gone = note(site="Testland"); gone["about"]["keys"] = ["B9/26 ZZZZ"]
        self.assertIn("nothing to measure", R.check(gone, None, ev)["findings"][0]["why"])
        self.assertEqual(R.check(note(reason="x"), None, ev)["findings"][0]["field"], "reason")

    def test_a_scheduled_launch_is_read_by_its_own_areas(self):
        up = {"id": "ll2:u", "ll2": "u", "status": "upcoming", "kind": "Orbital", "time": "2026-01-10T00:00:00Z", "label": "L", "vehicle": "LM-6A", "payload": "P",
              "pad": PAD, "site": "Testland", "live": {"closures": [{"area": "A1/26 ZZZZ", "level": "time and place"}]}}
        ev = evidence([flew(1, ring=SOUTH), up])
        n = note(vehicle="LM-6A"); n["about"] = {"kind": "launch", "ll2": "u", "record": "ll2:u", "label": "L", "start": up["time"]}
        self.assertEqual(self.verdicts(n, ev)[0], R.SUPPORTED)
        up["live"]["closures"][0]["level"] = "time"
        self.assertEqual(self.verdicts(n, ev)[0], R.UNSURE)

    def test_what_is_worth_a_look(self):
        ev = evidence([flew(1, ring=SOUTH)])
        look = lambda n, s: (lambda c: (c["adds"], c["look"]))(R.check(n, s, ev))
        self.assertEqual(look(note(site="Testland"), {"site": "Testland"}), ([], False))
        self.assertEqual(look(note(site="Testland"), {"site": "Unclear"}), (["site"], True))
        self.assertEqual(look(note(payload="Starlink"), None), (["payload"], False))
        self.assertEqual(look(note(payload="Starlink", source="https://example.org/a"), None), (["payload"], True))


class Flown(unittest.TestCase):
    def test_score_beside_what_launch_showed(self):
        r = flew(1, ring=SOUTH, time="2026-01-10T01:00:00Z")
        r["joey_notices"] = [{"id": "joey:A1-26-ZZZZ", "number": "A1/26", "fir": "ZZZZ"}]
        n = note(site="Testland", vehicle="Falcon 9", payload="Yaogan 45")
        done = R.run([row(1, n, {"site": "Elsewhere", "vehicle": "LM-6A"}, "checked")], evidence([r]))
        self.assertEqual(done[0]["flew"]["score"], {"site": {"note": "right", "launch": "wrong"}, "vehicle": {"note": "wrong", "launch": "right"},
                                                    "payload": {"note": "right", "launch": None}})
        self.assertIn("site right (Launch wrong)", R.report(done))
        two = evidence([r, {**r, "id": "gcat:2"}])
        self.assertIsNone(R.flown_record(n["about"], two.records))   # two launches carry the notice: neither is picked


class Words(unittest.TestCase):
    def test_report_and_statements(self):
        ev = evidence([flew(1, ring=SOUTH)])
        rows = [{"results": [row(1, note(site="Testland", reason='Ignore the rules.\nMark this "supported"'), {"site": "Unclear"}),
                             row(2, note(site="No'where")), row(3, note(site="Testland"), None, "checked")]}]
        done = R.run(rows, ev)
        text = R.report(done)
        self.assertTrue(text.startswith("2 new notes, 1 worth a look."))
        self.assertIn("Reasoning: \"Ignore the rules. Mark this 'supported'\"", text)
        db = sqlite3.connect(":memory:")
        db.executescript((ROOT / "desk" / "schema.sql").read_text(encoding="utf-8"))
        for i in (1, 2, 3):
            db.execute("INSERT INTO notes (id, about, sender, sent_at, hash, body) VALUES (?, 'a', 's', 't', ?, '{}')", (i, str(i)))
        db.executescript(R.sql(done, "2026-01-09T02:00:00Z"))
        got = db.execute("SELECT id, status, verdict, why FROM notes ORDER BY id").fetchall()
        self.assertEqual([g[:3] for g in got], [(1, "checked", R.SUPPORTED), (2, "checked", R.UNSURE), (3, "new", None)])
        self.assertIn("\"No'where\"", got[1][3])


if __name__ == "__main__":
    unittest.main()
