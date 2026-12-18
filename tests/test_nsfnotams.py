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

    def test_page_of_another_thread_is_skipped(self):
        key = "org,example,forum)/index.php?topic=111.0"
        page = smf_page("222", "18", TITLE, [("1", 0, "12/02/2026 01:59 pm", TITLE, Q1)])
        with tempfile.TemporaryDirectory() as tmp:
            doc = N.build(SRC, [held(tmp, [("20261210000000", key, page)])], at="2026-12-18T00:00:00Z")
        self.assertEqual(doc["notices"], [])


if __name__ == "__main__":
    unittest.main()
