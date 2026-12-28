"""site_src/changelog.js (a launch's change log on its Live card and History record), run in Node on the log
launch/changelog.py makes from the made-up stores in test_changelog.py. Skipped where Node is not installed."""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from launch import changelog  # noqa: E402
import test_changelog as T  # noqa: E402

CL = (ROOT / "site_src" / "changelog.js").as_uri()
NODE = shutil.which("node")

SCRIPT = r"""
const C = await import(%s);
const doc = %s;
const fmt = (s) => "<" + s + ">";
const reads = [];
const get = async (p) => { reads.push(p); return p === C.OLDER_PATH ? { launches: [{ id: "ll2:old-1", ll2: "old-1", events: [] }] } : doc; };
const e = C.entryFor(doc, { ll2: %s, id: "gcat:2026-999" });
console.log(JSON.stringify({
  found: e && e.id,
  byId: (C.entryFor(doc, { id: "upcoming:closure:X" }) || {}).id || null,
  none: C.entryFor(doc, { ll2: "nope", id: "nope" }),
  view: C.view(e, fmt),
  empty: C.view(null, fmt),
  found_older: (await C.find(get, { ll2: "old-1" }, true) || {}).id || null,
  live_only: await C.find(get, { ll2: "old-1" }, false),
  reads,
}));
"""


BACKUP_SCRIPT = r"""
const C = await import(%s);
const plan = (at, backup) => ({ kind: "report", at, url: "https://www.fly.faa.gov/adv/x", extracted: backup ? { backup } : {} });
const two = { events: [plan("2026-12-01T00:00:00Z", "2026-12-05T01:00:00Z"), plan("2026-12-02T00:00:00Z", "2026-12-06T01:00:00Z")] };
const now = "2026-12-03T00:00:00Z", net = "2026-12-04T00:00:00Z";
const get = (e, t = net, n = now) => (C.backupOnFile(e, t, n) || {}).open || null;
console.log(JSON.stringify([get(two), get({ events: [...two.events, plan("2026-12-02T12:00:00Z")] }),
  get(two, "2026-12-06T01:00:00Z"), get(two, net, "2026-12-07T00:00:00Z"), get({ ...two, flown: true }), get(null)]));
"""


@unittest.skipUnless(NODE, "Node is not installed")
class BackupOnFile(unittest.TestCase):
    def test_newest_plan_decides_and_past_openings_are_left_out(self):
        out = subprocess.run([NODE, "--input-type=module", "-e", BACKUP_SCRIPT % json.dumps(CL)],
                             capture_output=True, text=True, encoding="utf-8", check=True)
        self.assertEqual(json.loads(out.stdout), ["2026-12-06T01:00:00Z"] + [None] * 5)


@unittest.skipUnless(NODE, "Node is not installed")
class ChangeLogCard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        extra = [{"source": "test", "events": [
            {"ll2": T.L, "kind": "update", "at": "2026-12-01T02:30:00Z", "comment": "Delayed a day",
             "link": "https://example.org/u"},
            {"ll2": T.L, "kind": "notice-cancelled", "at": "2026-12-04T00:00:00Z", "number": "B4981/26", "by": "B5000/26"},
            {"launch": "upcoming:closure:X", "kind": "notice-expired", "at": "2026-12-04T06:00:00Z", "number": "A1/26",
             "name": "Closure X", "retro": True},
            {"ll2": T.L, "kind": "notice", "at": "2026-11-24T01:00:00Z", "at_basis": "issued", "retro": True,
             "number": "HYDROPAC 4053/26", "source": "wayback", "link": "https://web.archive.org/x"}]}]
        led = {"closures": [dict(T.LEDGER["closures"][0], stage={"role": "first stage", "zone": 1, "of": 2, "basis": "x"})]
               + T.LEDGER["closures"][1:]}
        doc = changelog.build(T.store(), T.LL2, led, T.NMS, T.REPORTS, None, T.NOW, extra)
        out = subprocess.run([NODE, "--input-type=module", "-e", SCRIPT % (json.dumps(CL), json.dumps(doc), json.dumps(T.L))],
                             capture_output=True, text=True, encoding="utf-8", check=True)
        cls.r = json.loads(out.stdout)
        cls.ev = cls.r["view"]["events"]

    def test_entry_by_ll2_then_by_id(self):
        self.assertEqual(self.r["found"], f"upcoming:ll2:{T.L}")
        self.assertEqual(self.r["byId"], "upcoming:closure:X")
        self.assertIsNone(self.r["none"])
        self.assertIsNone(self.r["empty"])

    def test_a_stage_is_named_as_likely_beside_the_rank(self):
        self.assertIn("Area B4981/26, 1 of 2 outward from the pad, 336 NM at 170°, likely first stage (zone 1 of 2)",
                      next(x for x in self.ev if x["kind"] == "notice" and "B4981" in x["text"])["more"])

    def test_older_file_read_only_when_a_history_record_needs_it(self):
        self.assertEqual(self.r["found_older"], "ll2:old-1")
        self.assertIsNone(self.r["live_only"])
        self.assertEqual(self.r["reads"], ["data/changelog.json", "data/changelog-older.json"])   # each read once

    def test_review_first_and_summary(self):
        v = self.r["view"]
        self.assertEqual(v["review"], ["slipped 2 times, +72.5 h in all"])
        self.assertEqual(v["summary"], "first listed 289.7 h before the launch · first notice 284 h before the launch"
                                       " · 2 moves of the scheduled time (+72.5 h in all) · 4 notices · 1 report")

    def test_events_oldest_first_with_times_in_the_viewers_zone(self):
        ats = [x["at"] for x in self.ev]
        self.assertEqual(ats, sorted(ats))
        self.assertTrue(all(x["when"] == f"<{x['at']}>" for x in self.ev))
        net = next(x for x in self.ev if x["kind"] == "net")
        self.assertEqual(net["text"], "Scheduled time moved +23.8 h: <2026-12-02T20:30:00Z> to <2026-12-03T20:16:00Z>")

    def test_notice_areas_outward_from_the_pad_and_no_stage(self):
        n = next(x for x in self.ev if x["kind"] == "notice" and "A1538/26" in x["text"])
        self.assertEqual(n["text"], "Notice A1538/26 NTTT issued by PF, replaces A1517/26")
        self.assertIn("Area A1538/26 NTTT area 2, 2 of 2 outward from the pad, 4,100 NM at 200°", n["more"])
        self.assertEqual([m.split(",")[0] for x in self.ev for m in x["more"] if "stage" in m], ["Area B4981/26"])
        pad = next(x for x in self.ev if x["kind"] == "notice" and "navarea" in x["text"])
        self.assertEqual(pad["text"], "Notice navarea-xii-847-26 tied to the launch (issue time not known)")
        self.assertIn("Area navarea-xii-847-26, at the pad, 12 NM at 180°", pad["more"])

    def test_a_notice_from_an_archive_says_so_and_links_its_copy(self):
        n = next(x for x in self.ev if x["kind"] == "notice" and "HYDROPAC" in x["text"])
        self.assertEqual(n["text"], "Notice HYDROPAC 4053/26 issued")
        self.assertEqual(n["link"], {"href": "https://web.archive.org/x", "label": "archived copy"})
        self.assertIn("From an Internet Archive copy", n["more"])
        self.assertIn("Read later from an archive, not as it happened", n["more"])

    def test_update_and_report_beside_a_move_not_its_cause(self):
        u = next(x for x in self.ev if x["kind"] == "update")
        self.assertEqual((u["text"], u["link"]), ("Launch Library 2 update: Delayed a day",
                                                  {"href": "https://example.org/u", "label": "source"}))
        self.assertTrue(any("shown beside it, not as its cause" in m for m in u["more"]))
        self.assertFalse([x for x in self.ev if "because" in x["text"]])
        c = next(x for x in self.ev if x["kind"] == "notice-cancelled")
        self.assertEqual(c["text"], "Notice B4981/26 cancelled by B5000/26")


    def test_known_watcher_sits_beside_the_grade_and_links_the_register(self):
        js = ("const C = await import(%s); const f = (s) => s; console.log(JSON.stringify([C.eventWords({kind: 'report', "
              "grade: 'C', watcher: 'w', publisher: 'P', title: 'T', url: 'https://example.org/p'}, f), "
              "C.eventWords({kind: 'report', grade: 'C', publisher: 'P', title: 'T'}, f), C.WATCHERS_HREF]));") % json.dumps(CL)
        out = subprocess.run([NODE, "--input-type=module", "-e", js], capture_output=True, text=True, encoding="utf-8",
                             check=True)
        w, plain, href = json.loads(out.stdout)
        self.assertEqual(w["text"], "Report, grade C, known watcher, P: T")
        self.assertEqual(w["mark"], {"word": "known watcher", "href": href})
        self.assertTrue(href.endswith("method.md#known-watchers"))
        self.assertEqual((plain["text"], plain["mark"]), ("Report, grade C, P: T", None))

    def test_a_report_dated_by_its_capture_says_no_later_than(self):
        js = ("const C = await import(%s); const f = (s) => s; console.log(JSON.stringify([C.eventWords({kind: 'report', "
              "grade: 'C', publisher: 'P', title: 'T', at_basis: 'capture'}, f).more, "
              "C.eventWords({kind: 'report', grade: 'C', publisher: 'P', title: 'T'}, f).more]));") % json.dumps(CL)
        out = subprocess.run([NODE, "--input-type=module", "-e", js], capture_output=True, text=True, encoding="utf-8",
                             check=True)
        bound, plain = json.loads(out.stdout)
        self.assertEqual(len(bound), 1)
        self.assertTrue(bound[0].startswith("Posted no later than this time"))
        self.assertEqual(plain, [])

    def test_a_report_shows_its_claim_and_its_new_date_at_the_precision_given(self):
        js = ("const C = await import(%s); const f = (s) => 'T:' + s; const r = (x) => C.eventWords({kind: 'report', "
              "grade: 'C', publisher: 'P', title: 'T', claim: 'slip', extracted: x}, f).more; console.log(JSON.stringify(["
              "r({new_net: '2026-12-05T00:00:00Z', new_net_precision: 'day', reason: 'weather', notices: ['A1/26']}), "
              "r({new_net: '2026-12-05T20:16:00Z', new_net_precision: 'minute'}), "
              "r({new_net: '2026-12-01T00:00:00Z', new_net_precision: 'month'}), "
              "C.eventWords({kind: 'report', grade: 'B', extracted: {notam: 'B1/26', new_net: '2026-12-05T20:16:00Z'}}, f).more]));"
              ) % json.dumps(CL)
        out = subprocess.run([NODE, "--input-type=module", "-e", js], capture_output=True, text=True, encoding="utf-8",
                             check=True)
        day, minute, month, old = json.loads(out.stdout)
        self.assertEqual(day, ["Reports a new, later date",
                               "gives notice A1/26; new date 2026-12-05 (UTC date); reason given: weather"])
        self.assertEqual(minute[1], "new date T:2026-12-05T20:16:00Z")
        self.assertEqual(month[1], "new date 2026-12 (month)")
        self.assertEqual(old, ["NOTAM B1/26; new date T:2026-12-05T20:16:00Z"])   # a handed-in event reads as before

    def test_an_unconfirmed_claim_says_so_and_has_no_link(self):
        js = ("const C = await import(%s); console.log(JSON.stringify(C.eventWords({kind: 'report', grade: 'C', "
              "unconfirmed: true, publisher: 'X', title: 'A post says so', url: null}, (s) => s)));") % json.dumps(CL)
        out = subprocess.run([NODE, "--input-type=module", "-e", js], capture_output=True, text=True, encoding="utf-8",
                             check=True)
        e = json.loads(out.stdout)
        self.assertEqual((e["text"], e["link"], e["mark"]), ("Report, grade C, unconfirmed, X: A post says so", None, None))


if __name__ == "__main__":
    unittest.main()
