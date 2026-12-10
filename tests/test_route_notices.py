"""Route notices (launch/nms.py route_notice) and how late each state files (launch/filinglag.py), offline. The texts
are the NMS archive's own (Cordon, 19 Nov to 10 Dec 2026), cut short."""
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from launch import filinglag, nms  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 10, 18, 0, tzinfo=timezone.utc)


def feat(text: str, nid: str = "NMS_ID_1", issued: str = "2026-12-10T07:34:00.000Z") -> dict:
    return {"type": "Feature", "geometry": None, "properties": {"coreNOTAMData": {
        "notam": {"id": nid, "classification": "INTL", "issued": issued, "lastUpdated": issued},
        "notamTranslation": [{"type": "ICAO", "formattedText": text}]}}}


def icao(num, fir, q, centre, b, c, e, a=None, lo="000", up="999"):
    return (f"{num} NOTAMN\nQ) {fir}/{q}/I/NBO/E/{lo}/{up}/{centre}\nA) {a or fir} B) {b} C) {c}\nE) {e}")


MANILA = icao("B6557/26", "RPHI", "QANLC", "1237N11621E153", "2612202230", "2612240200",
              "RNAV RTE CLSD WI MANILA FIR: M754 (GUKUM - LULBU) M765 (PANDI - REKEL) DUE SPECIAL OPS (AEROSPACE FLT "
              "ACT). ALTN RTE: PANDI DCT 1229N 11710E DCT REKEL - VICE VERSA.")
BRAZIL = icao("N0106/26", "SBAO", "QANCH", "0417N03753W265", "2612141730", "2612180034",
              "RTE RNAV UM799 CHANGED DUE TO ROCKET FRAGMENTS (BLIZZARD) TO: 1) ODD TRACK: ESLEL / 025304N0375902W / "
              "051403N0352216W / MOVGA")
JAPAN = icao("Q2901/26", "RJJJ", "QARCH", "3310N14118E999", "2612170145", "2612220600",
             "ALTN RTE ARE ESTABLISHED DUE TO AN AEROSPACE FLIGHT ACTIVITY. 1.FLT PLANNED RTE IS REQ TO BE FILED AS "
             "FLW V75 (TOPAT - HALMA)")
HANOI = icao("A4567/26", "VVHN", "QARLT", "2100N10550E050", "2611270300", "2611301000",
             "DUE TO ROCKET FRNG ACT, DO NOT USE ATS ROUTE/SEGMENTS AND EN-ROUTE HLDG AS FLW: - W24 - A206: VIN - BUVAN")
AREA = icao("B6526/26", "RPHI", "QWMLW", "1300N11630E050", "2612202300", "2612240200",
            "SPECIAL OPS (AEROSPACE FLT ACT) WILL BE CONDUCTED BY CHINA. EST FALL AREA OF UNBURNED DEBRIS WI: "
            "131700N 1155500E - 133700N 1162100E - 124600N 1170300E - 131700N 1155500E.", up="999")


class RouteRule(unittest.TestCase):
    def test_kinds(self):
        self.assertEqual(nms.route_record(feat(MANILA))["route_kind"], "route closure")
        self.assertEqual(nms.route_record(feat(BRAZIL))["route_kind"], "route change")
        self.assertEqual(nms.route_record(feat(JAPAN))["route_kind"], "route change")

    def test_names_and_place(self):
        r = nms.route_record(feat(MANILA))
        self.assertEqual(r["routes"], ["M754", "M765"])
        self.assertEqual((r["kept"], r["rings"], r["q_radius_nm"]), ("route", [], 153))
        self.assertEqual(r["q_centre"], [116.35, 12.6167])
        self.assertEqual(nms.route_record(feat(BRAZIL))["routes"], ["UM799"])

    def test_rocket_firing_is_not_a_launch(self):
        self.assertIsNone(nms.route_record(feat(HANOI)))

    def test_an_area_is_not_a_route_notice(self):
        self.assertIsNone(nms.route_record(feat(AREA)))
        self.assertEqual(nms.notice(feat(AREA), [])["kept"], "words")

    def test_never_an_area(self):
        st = nms.from_set([feat(MANILA, "N1"), feat(AREA, "N2"), feat(JAPAN, "N3")], {}, [], NOW)
        self.assertEqual([n["number"] for n in st["notices"]], ["B6526/26"])
        self.assertEqual([r["number"] for r in st["routes"]], ["Q2901/26", "B6557/26"])
        self.assertEqual(st["counts"]["routes"], 2)
        self.assertEqual([a["id"] for a in nms.areas(st)], ["B6526/26 RPHI"])

    def test_us_twins_once(self):
        t = ("A3111/26 NOTAMN\nA) ZJX B) 2612111540 C) 2612111643\nE) ATS RTE CLSD Y299 Q93 DUE TO SPACE LAUNCH "
             "OPERATIONS")
        r = nms.routes_from_set([feat(t, "N1"), feat(t.replace("A) ZJX", "A) KZJX"), "N2")], NOW)
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["routes"][:2], ["Y299", "Q93"])

    def test_cancellation_and_long_window_left_out(self):
        self.assertIsNone(nms.route_record(feat(MANILA.replace("NOTAMN", "NOTAMC B6500/26"))))
        self.assertIsNone(nms.route_record(feat(MANILA.replace("2612240200", "2703240200"))))

    def test_ledger_keeps_route_records(self):
        r = nms.route_record(feat(MANILA))
        led = nms.ledger([], [r], "2026-12-10T08:00:00Z")
        self.assertEqual([(e["kept"], e["rings"]) for e in led["notices"]], [("route", [])])
        self.assertEqual(nms.areas({"notices": led["notices"]}), [])

    def test_backfill_file(self):
        doc = json.loads((ROOT / "history" / "nms_backfill.json").read_text(encoding="utf-8"))
        self.assertTrue(doc["notices"])
        self.assertTrue(all(n["kept"] == "route" and n["rings"] == [] and n["issued"] for n in doc["notices"]))
        self.assertEqual(len({n["ledger_key"] for n in doc["notices"]}), doc["n"])


def launch(i, name, net, lat, lon, cc, loc, mission=None, prec="Minute"):
    return {"id": i, "name": name, "net": net, "net_precision": prec, "lat": lat, "lon": lon, "pad_country": cc,
            "location": loc, "mission": mission or name.split("|")[-1].strip()}


WEN = (19.6, 110.95, "CN", "Wenchang")
UPCOMING = [
    {**launch("upcoming:ll2:a", "Long March 8A | SatNet", "2026-12-20T23:00:00Z", *WEN), "evidence": ["listed"]},
    {**launch("upcoming:ll2:b", "HASTE | Blizzard", "2026-12-14T17:30:00Z", 37.83, -75.49, "US", "Wallops"),
     "evidence": ["listed"]},
    {**launch("upcoming:ll2:c", "Ariane 62 | Metop-SG B1", "2026-12-18T00:36:00Z", 5.24, -52.77, "GF", "Kourou"),
     "evidence": ["listed"]},
]


class RouteTies(unittest.TestCase):
    def ties(self, *texts):
        routes = [nms.route_record(feat(t, f"N{i}")) for i, t in enumerate(texts)]
        return {r["number"]: (r["for"] or {}).get("name") for r in nms.route_ties(routes, UPCOMING, NOW)}

    def test_window_and_place(self):
        self.assertEqual(self.ties(MANILA)["B6557/26"], "Long March 8A | SatNet")

    def test_named_mission_wins_over_the_nearest_pad(self):
        # Kourou is nearer the Atlantic routes and its launch is in the window too; the text names Blizzard.
        self.assertEqual(self.ties(BRAZIL)["N0106/26"], "HASTE | Blizzard")

    def test_whole_fir_q_line_and_several_launches_tie_nothing(self):
        two = UPCOMING + [{**launch("upcoming:ll2:d", "Falcon 9 | X", "2026-12-19T16:35:00Z", 34.63, -120.61, "US",
                                    "Vandenberg"), "evidence": ["listed"]}]
        routes = [nms.route_record(feat(JAPAN))]
        self.assertIsNone(nms.route_ties(routes, two, NOW)[0]["for"])


def nms_notice(num, fir, state, issued, start, end, ring=None, text="AEROSPACE FLT ACT"):
    return {"number": num, "fir": fir, "issuing_state": state, "issued": issued, "start": start, "end": end,
            "rings": [ring] if ring else [], "text": text, "named_states": []}


SQ = [[110.0, 30.0], [111.0, 30.0], [111.0, 31.0], [110.0, 31.0], [110.0, 30.0]]
SQ_PH = [[118.0, 9.0], [119.0, 9.0], [119.0, 10.0], [118.0, 10.0], [118.0, 9.0]]


class FilingLag(unittest.TestCase):
    def doc(self):
        flown = [launch("x1", "LM | A", "2026-11-20T12:00:00Z", *WEN), launch("x2", "LM | B", "2026-11-28T12:00:00Z", *WEN)]
        nms_doc = {"notices": [
            nms_notice("A1/26", "ZJSA", "CN", "2026-11-15T00:00:00Z", "2026-11-20T11:00:00Z", "2026-11-20T13:00:00Z", SQ),
            nms_notice("B1/26", "RPHI", "PH", "2026-11-17T00:00:00Z", "2026-11-19T00:00:00Z", "2026-11-21T00:00:00Z", SQ_PH),
            nms_notice("A2/26", "ZJSA", "CN", "2026-11-23T00:00:00Z", "2026-11-28T11:00:00Z", "2026-11-28T13:00:00Z", SQ),
            nms_notice("B2/26", "RPHI", "PH", "2026-11-22T00:00:00Z", "2026-11-27T00:00:00Z", "2026-11-29T00:00:00Z", SQ_PH),
            # a military exercise in the window is not counted (nms.off_live)
            nms_notice("B9/26", "RPHI", "PH", "2026-11-10T00:00:00Z", "2026-11-19T00:00:00Z", "2026-11-21T00:00:00Z",
                       SQ_PH, "MIL EXER WILL TAKE PLACE"),
        ]}
        up = [launch("upcoming:ll2:n", "LM | C", "2026-12-12T12:00:00Z", *WEN)]
        cn3 = nms_notice("A3/26", "ZJSA", "CN", "2026-12-08T00:00:00Z", "2026-12-12T11:00:00Z", "2026-12-12T13:00:00Z", SQ)
        nms_doc["notices"].append(cn3)
        return filinglag.build(nms_doc, None, None, {"launches": flown}, up, NOW)

    def test_lag_by_site_and_state(self):
        t = self.doc()["table"]
        self.assertEqual(len(t), 1)
        self.assertEqual((t[0]["state"], t[0]["seen"], t[0]["launches"]), ("PH", 2, 2))
        self.assertEqual((t[0]["min_h"], t[0]["max_h"], t[0]["median_h"]), (-24.0, 48.0, 12.0))
        self.assertEqual(t[0]["before_home"], 1)

    def test_pending_names_the_state_not_yet_seen(self):
        p = self.doc()["pending"]
        self.assertEqual([(x["name"], [(e["state"], e["in"]) for e in x["expect"]]) for x in p], [("LM | C", [("PH", False)])])

    def test_joey_created_counts_as_issue_time(self):
        n = {**nms_notice("A9/26", "ZJSA", "CN", None, "2026-11-20T11:00:00Z", "2026-11-20T13:00:00Z", SQ),
             "created": "2026-11-14T00:00:00Z"}
        got = filinglag.notices_from(None, None, {"notices": [n]})
        self.assertEqual((got[0]["issued_at"], got[0]["source"]), ("2026-11-14T00:00:00Z", "joey"))


if __name__ == "__main__":
    unittest.main()
