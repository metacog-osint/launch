"""Missile launches reported after the fact (launch/reported.py, nms.launch_report), offline. The notices' texts are the
NMS archive's own (Cordon, Nov and Dec 2026)."""
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))
from launch import feed, filinglag, nms, reported  # noqa: E402
from tic_doctrine import contract, registers  # noqa: E402

REGS = registers.ids(ROOT / "doctrine")
NOW = datetime(2026, 12, 18, 22, 0, tzinfo=timezone.utc)


def feat(num, fir, issued, b, c, e, centre="3310N14118E999"):
    text = f"{num} NOTAMN\nQ) {fir}/QWMLW/IV/BO/W/000/999/{centre}\nA) {fir} B) {b} C) {c}\nE) {e}\nF) SFC G) UNL"
    return {"type": "Feature", "geometry": None, "properties": {"coreNOTAMData": {
        "notam": {"id": num, "classification": "INTL", "issued": issued, "lastUpdated": issued},
        "notamTranslation": [{"type": "ICAO", "formattedText": text}]}}}


JAPAN = feat("P6243/26", "RJJJ", "2026-12-09T07:31:00.000Z", "2612090731", "2612100731",
             "OBJECT POTENTIALLY BALLISTIC MISSILE POSSIBLY LAUNCHED FROM NORTH\nKOREA")
KOREA = feat("Z0948/26", "RKRR", "2026-12-16T07:53:00.000Z", "2612160753", "2612161500",
             "MISSILE LAUNCHED FROM NORTH KOREA\nIN THE INTEREST OF AVIATION SAFETY, WI INCHEON FIR ALL ACFT ARE\n"
             "STRONGLY ADVISED TO KEEP LISTENING TO THE FREQUENCY", "3535N12700E999")
RADIO = feat("P6244/26", "RJJJ", "2026-12-09T07:32:00.000Z", "2612090732", "2612100732",
             "ALL ACFT TO COMMUNICATE BY CWP REQUESTED TO KEEP LISTENING WATCH\nINFO CONCERNED LAUNCHING OBJECT "
             "POTENTIALLY BALLISTIC MISSILE FROM\nNORTH KOREA")
DEFENCE = feat("P5748/26", "RJJJ", "2026-11-16T02:36:00.000Z", "2611160236", "2702151500",
               "ANTIBALLISTIC MISSILES MAY BE LAUNCHED FOR THE DESTRUCTION OF THE\nROCKET EXPECTED TO BE LAUNCHED FROM "
               "NORTH KOREA.")


def ledger(*feats):
    return {"notices": nms.reports_from_set(list(feats))}


class Reported(unittest.TestCase):
    def test_only_a_notice_that_says_one_was_launched(self):
        got = nms.reports_from_set([JAPAN, KOREA, RADIO, DEFENCE])
        self.assertEqual([(r["number"], r["kept"], r["reported_state"], r["rings"]) for r in got],
                         [("P6243/26", "report", "KP", []), ("Z0948/26", "report", "KP", [])])

    def test_a_report_is_no_closure_area_and_no_filing_before_a_launch(self):
        led = ledger(JAPAN, KOREA)
        self.assertEqual(nms.areas(led), [])
        self.assertEqual(filinglag.notices_from(led, None, None), [])

    def test_a_notice_alone_makes_an_event_by_its_issue_time(self):
        [e] = reported.events({"events": []}, ledger(KOREA))
        self.assertEqual((e["id"], e["time"], e["time_basis"]), ("KP-2026-12-16", "2026-12-16T07:53:00Z", "notice"))
        self.assertEqual(e["notices"][0]["key"], "Z0948/26 RKRR")

    def test_a_report_joins_the_day_and_the_id_stays(self):
        doc = reported.load(ROOT)
        e = next(x for x in reported.events(doc, ledger(KOREA)) if x["id"] == "KP-2026-12-16")
        self.assertEqual((e["time"], e["time_basis"], len(e["notices"])), ("2026-12-16T07:20:00Z", "report", 1))

    def test_the_committed_file(self):
        doc = reported.load(ROOT)
        self.assertEqual(reported.check(doc), [])
        e = next(x for x in reported.events(doc, None) if x["id"] == "KP-2026-12-09")
        self.assertIn("at least 2 ballistic missiles from inland North Korea toward the Sea of Japan; about 07:27 UTC, "
                      "height about 60 km, range about 530 km", reported.report_text(e["reports"][0]))
        bad = {"events": [{"id": "KP-2026-12-09", "reports": [{"by": "x", "url": "http://a", "text": "y"}]}]}
        self.assertEqual(len(reported.check(bad)), 2)

    def test_feed_items_pass_the_contract(self):
        evs = reported.rows(reported.events(reported.load(ROOT), ledger(KOREA)))
        self.assertEqual(reported.recent(evs, NOW, 7), evs[:1])   # 16 Dec; 10 Dec is past 7 days
        for e in evs:
            f = feed._reported_item(e, "2026-12-18T22:00:00Z", "2026-12-18T21:50:00Z")
            self.assertEqual([m for _, sev, m in contract.check(f, REGS) if sev == "error"], [], e["id"])
            self.assertIn("Not a warning or a forecast.", f["properties"]["summary"])
        self.assertEqual(f["properties"]["id"], "launch:reported:KP-2026-12-09")


if __name__ == "__main__":
    unittest.main()
