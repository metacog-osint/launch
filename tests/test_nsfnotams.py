"""launch/nsfnotams.py: NOTAM texts quoted in archived forum pages. Offline; the pages are made up."""
from __future__ import annotations

import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import forums as F, nsfnotams as N  # noqa: E402
from tests.test_forums import SRC, smf_page  # noqa: E402

Q1 = ("<div class=\"quoteheader\">Quote</div><blockquote class=\"bbc_standard_quote\">"
      "Q2994/26 NOTAMN<br />Q)ULLL/QRTCA/IV/BO/W/000/999/6604N04250E021<br />A)ULLL B)2612022100 C)2612072059<br />"
      "D)DAILY 2100-2059<br />E)AIRSPACE CLSD WI AREA:<br />"
      "654800N0431000E-654500N0423000E-654700N0422500E-655500N0421300E-<br />"
      "660700N0421500E-661900N0423000E-662300N0425500E-662300N0431000E-<br />661500N0432800E-654800N0431000E<br />"
      "F)GND&nbsp; G)UNL</blockquote>")
Q2 = ("<blockquote>Q2996/26 NOTAMN<br />Q)ULLL/QRDCA/IV/BO/W/000/999/7331N05137E304<br />"
      "A)ULLL B)2612022100 C)2612072059<br />E)TEMPO DANGER AREA ACT:<br />"
      "1. AREA: 690000N0442700E-701300N0454300E-700200N0471200E-684900N0455000E-690000N0442700E<br />"
      "F)GND G)UNL</blockquote>")
BAD = "<blockquote>A1234/26 NOTAMN<br />no items here</blockquote>"
TITLE = "Soyuz-2.1b - Rassvet-3 L3 (x16) - Plesetsk - 3 December 2026 (03:22 UTC)"


def held(tmp: str, pages: list[tuple[str, str, bytes]]) -> F.Archive:
    """A raw folder holding `pages`: (timestamp, urlkey, page bytes)."""
    d = Path(tmp)
    (d / "pages").mkdir(parents=True, exist_ok=True)
    lines = []
    for i, (ts, key, body) in enumerate(pages):
        f = f"pages/p{i}.gz"
        (d / f).write_bytes(gzip.compress(body))
        lines.append(json.dumps({"k": f"{ts}/{key}", "st": "ok", "f": f, "ts": ts}))
    (d / "got.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return F.Archive(d, log=lambda m: None)


class Blocks(unittest.TestCase):
    def test_two_notices_split_and_cut_at_g(self):
        text = N.plain("<p>NOTAMs appeared today:</p>" + Q1 + "<p>and the core stage:</p>" + Q2 + "<p>more words</p>")
        got = N.blocks(text)
        self.assertEqual([b[0] for b in got], ["Q2994/26", "Q2996/26"])
        self.assertTrue(got[0][1].rstrip().endswith("G)UNL"))
        self.assertNotIn("core stage", got[0][1])
        self.assertNotIn("more words", got[1][1])

    def test_a_notice_without_g_ends_before_the_members_words_and_the_post_footer(self):
        head = "A0998/19 NOTAMN<br />Q) VOMF/QWMLW/IV/BO/W/000/999/<br />A) VOMF B) 1905212330 C) 1905240030<br /><br /><br />"
        body = "E) ROCKET LAUNCH, DNG ZONE:<br /><br />1200N 08110E 1230N 08140E<br />END PART 1 OF 2"
        foot = "<div>&#171; <em>Last Edit: 05/16/2019 04:19 pm by somebody</em> &#187;</div><div>Logged</div>somebody likes this"
        for page in (f"<p>{head}{body}<br /><br /><br />Launch is likely today.</p>{foot}",
                     f"<blockquote>{head}{body}</blockquote>Launch is likely today.<br />{foot}",
                     f"<p>{head}{body}<br />\u041d\u0443 \u0438 \u0440\u0435\u0430\u043a\u0446\u0438\u044f</p>", f"<p>{head}{body}<br />So it flies on the 23rd.</p>",
                     f"<code>{head}{body}</code>{foot}", f"<p>{head}{body}</p>{foot}"):
            ((num, text),) = N.blocks(N.plain(page))
            self.assertEqual(num, "A0998/19")
            self.assertTrue(text.endswith("END PART 1 OF 2"), text)
            self.assertIn("1200N 08110E", text)

    def test_number_inside_other_text_is_not_a_header(self):
        self.assertEqual(N.blocks("see XQ2994/26 NOTAMN and A1/26 NOTAMN"), [])


class Build(unittest.TestCase):
    def test_one_record_a_notice_first_quote_kept(self):
        key = "org,example,forum)/index.php?topic=66644.0"
        later = "org,example,forum)/index.php?topic=26990.2780"
        p1 = smf_page("66644", "18", TITLE, [("3001", 0, "12/02/2026 01:59 pm", TITLE, "NOTAMs appeared today" + Q1 + Q2)])
        p2 = smf_page("26990", "18", "Plan of Russian space launches (part 2) Updates Only",
                      [("3005", 2781, "12/03/2026 09:00 am", "Re: Plan", Q1 + BAD)])
        with tempfile.TemporaryDirectory() as tmp:
            arch = held(tmp, [("20261210000000", key, p1), ("20261211000000", later, p2)])
            doc = N.build(SRC, [arch], at="2026-12-18T00:00:00Z")
        self.assertEqual(doc["counts"]["notices"], 2)
        self.assertEqual(doc["counts"]["unparsed"] + doc["counts"]["no_fir_or_start"], 1)
        by = {n["id"]: n for n in doc["notices"]}
        a = by["Q2994/26 ULLL"]
        self.assertEqual(a["quotes"], 2)
        self.assertEqual(a["quoted"]["thread"], "66644")
        self.assertEqual(a["quoted"]["post"], "3001")
        self.assertEqual(a["start"], "2026-12-02T21:00:00Z")
        self.assertEqual(a["upper"], "UNL")
        self.assertEqual(a["ring_basis"], "text")
        self.assertEqual(len(a["rings"]), 1)
        self.assertTrue(a["quoted"]["url"].endswith("topic=66644.msg3001#msg3001"))
        self.assertTrue(a["quoted"]["archived"].startswith("https://web.archive.org/web/20261210000000/"))
        self.assertNotIn("appeared today", a["text"])
        self.assertEqual(len(by["Q2996/26 ULLL"]["rings"]), 1)

    def test_words_typed_on_after_the_upper_limit_and_typed_markup_are_not_kept(self):
        q = "A0101/24 NOTAMR A0099/24[/size]\nQ) VYYF/QWELW/IV/NBO/A/000/999/1636N09351E010\nA) VYYF B) 2405112337 C) 2405120014\nE) AREA.\nF) GND G) "
        for tail in ("UNLThe text changed!", "UNL (it was later replaced)", "UNL"):
            ((_, got),) = N.blocks(N.plain(q + tail))
            self.assertTrue(got.startswith("A0101/24 NOTAMR A0099/24\n"), got)
            self.assertTrue(got.endswith("G) UNL"), got)

    def test_two_forums_merge_to_one_list_the_text_area_then_the_first_quote_winning(self):
        def n(nid, posted, basis="text"):
            return {"id": nid, "start": "2026-01-01T00:00:00Z", "ring_basis": basis, "quotes": 2, "quoted": {"posted_utc": posted}}
        one = {"source": "One", "notices": [n("A0001/26 ULLL", "2026-01-02T00:00:00Z"), n("A0002/26 ULLL", "2026-01-01T00:00:00Z", None)]}
        two = {"source": "Two", "notices": [n("A0001/26 ULLL", "2026-01-01T00:00:00Z"), n("A0002/26 ULLL", "2026-01-03T00:00:00Z")]}
        got = {x["id"]: x for x in N.merge([one, None, two])["notices"]}
        self.assertEqual([got[k]["quoted"]["forum"] for k in sorted(got)], ["Two", "Two"])
        self.assertEqual(got["A0001/26 ULLL"]["quotes"], 4)
        self.assertIsNone(N.merge([None]))

    def test_the_novosti_kosmonavtiki_layout_is_read(self):
        from launch import forum_nk
        from tests.test_forum_nk import PAGE, post
        body = PAGE.replace('<div class="pagesection">', post(16, "30.11.2026 10:00:00", "T", Q1 + "<br>Слова участника") + '<div class="pagesection">')
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "pages").mkdir()
            (d / "pages" / "k.gz").write_bytes(gzip.compress(body.encode("utf-8")))
            u = "https://forum.novosti-kosmonavtiki.ru/index.php?topic=26100.0"
            (d / "fetch_log.tsv").write_text(f"t\t200\t1\tk\t20270101000000\t{u}\thttps://web.archive.org/web/20261205000000id_/{u}\n", encoding="utf-8")
            doc = N.build(F.SOURCES["nk"], [forum_nk.Held(d)], at="2026-12-18T00:00:00Z")
        (a,) = doc["notices"]
        self.assertEqual((a["id"], a["quoted"]["post"], a["quoted"]["posted_utc"], a["quoted"]["forum"]),
                         ("Q2994/26 ULLL", "16", "2026-11-30T07:00:00Z", "Novosti Kosmonavtiki forum"))
        self.assertTrue(a["text"].endswith("G)UNL"))

    def test_page_of_another_thread_is_skipped(self):
        key = "org,example,forum)/index.php?topic=111.0"
        page = smf_page("222", "18", TITLE, [("1", 0, "12/02/2026 01:59 pm", TITLE, Q1)])
        with tempfile.TemporaryDirectory() as tmp:
            doc = N.build(SRC, [held(tmp, [("20261210000000", key, page)])], at="2026-12-18T00:00:00Z")
        self.assertEqual(doc["notices"], [])


FAA = ("V3120/11 - TEMPO DANGER AREA ACT WI: 1. 7115N 03707E-7031N 03635E-7042N 03427E- 7114N 03454E-7127N 03515E-7115N 03707E. "
       "2. 8153N 10506E-8128N 08713E-8236N 08448E- 8259N 10510E-8153N 10506E . SFC - UNL, 23 0700-1400, 24-26 0800-1500, "
       "23 MAY 07:00 2011 UNTIL 26 MAY 15:00 2011 . CREATED: 19 MAY 06:36 2011")
ROUTE = ("V3118/11 - ATS RTE B240 SEGMENT TILICHIKI NDB(TK)-OKLED CLSD . SFC - UNL, 23 0700-1400, "
         "23 MAY 07:00 2011 UNTIL 26 MAY 15:00 2011 . CREATED: 19 MAY 06:23 2011")


class Land:
    """A world with one country: Russia east of 33 E, south of 69.5 N."""
    def at(self, lon, lat):
        return "RU" if lon > 33 and lat < 69.5 else None


class FaaLayout(unittest.TestCase):
    def test_notices_split_and_end_at_created(self):
        page = f"<p>what is this?</p><blockquote>{FAA}</blockquote><blockquote>{ROUTE}</blockquote><p>and more words</p>"
        got = N.faa_blocks(N.plain(page))
        self.assertEqual([b[0] for b in got], ["V3120/11", "V3118/11"])
        self.assertTrue(got[0][1].endswith("CREATED: 19 MAY 06:36 2011"))

    def test_fields(self):
        n = N.faa_parse(FAA)
        self.assertEqual((n["number"], n["start"], n["end"]), ("V3120/11", "2011-05-23T07:00:00Z", "2011-05-26T15:00:00Z"))
        self.assertEqual((n["lower"], n["upper"], n["schedule"]), ("SFC", "UNL", "23 0700-1400, 24-26 0800-1500"))
        self.assertEqual([s["kind"] for s in n["shapes"]], ["polygon", "polygon"])
        for head in ("V3120/11 (Issued for ULMM ULAM) - ", "V3120/11 (Issued for ULMM ULAM)- "):
            (one,) = N.faa_blocks(N.plain("<p>" + FAA.replace("V3120/11 - ", head) + "</p>"))
            self.assertEqual((one[0], N.faa_parse(one[1])["shapes"]), ("V3120/11", n["shapes"]))
        comma = N.faa_parse("A3795/13 - ROCKET TEST FIRINGS. IMPACT AREA: N5218,0 E16410.0 N5120,0 E16411.4 N5043,5 E16130.0 N5054,0 E16045.0 "
                            "N5218,0 E16410.0 SFC - UNL, 2200-0900 DLY, 10 SEP 22:00 2013 UNTIL 16 SEP 09:00 2013")
        self.assertEqual([len(s["ring"]) for s in comma["shapes"]], [5])     # closed
        low = N.faa_parse("V6043/12 - TEMPO DANGER AREA ACT WI COORD: 6820N 03950E-7110N 04035E-6945N 04822E-6820N 03950E. "
                          "SFC - 35000M AGL, DAILY 0700-0900, 22 AUG 07:00 2012 UNTIL 24 AUG 09:00 2012. CREATED: 18 AUG 15:10 2012")
        self.assertEqual((low["upper"], low["schedule"]), ("35000M AGL", "DAILY 0700-0900"))

    def test_a_members_words_inside_drop_the_notice(self):
        self.assertEqual(N.faa_blocks(N.plain("<p>" + FAA.replace("SFC -", "so it is SFC -") + "</p>")), [])
        self.assertEqual(N.faa_blocks(N.plain("<p>V3120/11 - seen. Closed UNTIL Monday</p>")), [])

    def test_near_state(self):
        self.assertEqual(N.near_state(Land(), [[36, 70], [37, 70], [37, 71], [36, 71]]), "RU")
        self.assertIsNone(N.near_state(Land(), [[36, 80], [37, 80], [37, 81], [36, 81]]))

    def test_build_keeps_areas_only_and_prefers_the_full_copy(self):
        key = "org,example,forum)/index.php?topic=66644.0"
        near = FAA.replace(" 2. 8153N 10506E-8128N 08713E-8236N 08448E- 8259N 10510E-8153N 10506E", "")
        full = near.replace("V3120/11", "Q2994/26").replace("23 MAY 07:00 2011", "02 DEC 21:00 2026").replace("26 MAY 15:00 2011", "07 DEC 20:59 2026")
        post = f"<blockquote>{near}</blockquote><blockquote>{ROUTE}</blockquote><blockquote>{full}</blockquote>" + Q1
        page = smf_page("66644", "18", TITLE, [("3001", 0, "12/02/2026 01:59 pm", TITLE, post)])
        with tempfile.TemporaryDirectory() as tmp:
            doc = N.build(SRC, [held(tmp, [("20261210000000", key, page)])], at="2026-12-18T00:00:00Z", world=Land())
        self.assertEqual([n["id"] for n in doc["notices"]], ["V3120/11 2011-05-23", "Q2994/26 ULLL"])
        self.assertEqual(doc["notices"][0]["issuing_state"], "RU")
        self.assertIn("nearest land", doc["notices"][0]["state_basis"])
        self.assertEqual((doc["counts"]["faa_no_area"], doc["counts"]["faa_same_as_icao"]), (1, 1))

    def test_a_notice_that_names_the_russian_party_is_russian_wherever_its_area_is(self):
        key = "org,example,forum)/index.php?topic=66644.0"
        near = FAA.replace(" 2. 8153N 10506E-8128N 08713E-8236N 08448E- 8259N 10510E-8153N 10506E", "")
        navy = near.replace("TEMPO DANGER AREA ACT", "QWMLW THE RUSSIAN NAVY HAS PLANNED ROCKET TEST FIRINGS. DANGER AREA ACT")
        page = smf_page("66644", "18", TITLE, [("3001", 0, "12/02/2026 01:59 pm", TITLE, f"<blockquote>{navy}</blockquote>")])
        with tempfile.TemporaryDirectory() as tmp:
            doc = N.build(SRC, [held(tmp, [("20261210000000", key, page)])], at="2026-12-18T00:00:00Z", world=None)
        self.assertEqual(doc["notices"][0]["issuing_state"], "RU")
        self.assertIn("names the Russian Navy", doc["notices"][0]["state_basis"])
        for text, hit in (("THE RUSSIAN MINISTRY OF DEFENCE PLANS ROCKET FIRINGS", True),
                          ("THE RUSSIAN FEDERAL SPACE AGENCY HAS PLANNED A MISSILE LAUNCH", False),
                          ("DANGER AREA ACTIVATED. RUSSIAN SPACE MISSILE LAUNCH. DEBRIS", False),
                          ("AIRSPACE CLSD WI AREA ALONG BOARDER OF RUSSIAN FEDERATION", False)):
            self.assertEqual(bool(N.RUSSIAN_PARTY.search(text)), hit, text)


if __name__ == "__main__":
    unittest.main()
