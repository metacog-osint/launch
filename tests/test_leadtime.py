"""launch/leadtime.py: Launch's lead over the forum, watchers and Launch Library 2, on a small made-up change log."""
import json
import pathlib
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import leadtime  # noqa: E402

NOW = "2026-12-21T00:00:00Z"


def entry(id_, net, flown, events):
    return {"id": id_, "name": id_, "net": net, "flown": flown, "events": events}


def log(*entries):
    return {"since": "2026-11-19T00:00:00Z", "generated_at": NOW, "launches": list(entries)}


CLOSURE = {"at": "2026-12-10T08:46:00Z", "kind": "listed", "source": "closure", "notices": ["A1/26 ZBPE"]}
NMS = {"notices": [{"number": "A1/26", "fir": "ZBPE", "issued": "2026-12-10T08:00:00.000Z", "first_seen": "2026-12-10T08:40:00Z"}]}


class LeadTime(unittest.TestCase):
    def build(self, *entries, pred=None):
        return leadtime.build(log(*entries), NMS, pred, NOW)

    def test_times_from_closure_and_nms(self):
        d = self.build(entry("upcoming:ll2:x", "2026-12-15T03:00:00Z", True, [
            CLOSURE, {"at": "2026-12-11T10:00:00Z", "kind": "listed", "source": "ll2"},
            {"at": "2026-12-12T10:00:00Z", "kind": "report", "grade": "C", "publisher": "Jonathan McDowell"}]))
        r = d["rows"][0]
        self.assertEqual((r["issued"], r["read"], r["shown"]), ("2026-12-10T08:00:00Z", "2026-12-10T08:40:00Z", "2026-12-10T08:46:00Z"))
        self.assertEqual(r["flag"]["ll2"], {"status": "ahead", "lead_h": 25.23})
        self.assertEqual(r["flag"]["watchers"]["status"], "ahead")
        # No archived forum post and no bound: open, never ahead.
        self.assertEqual(r["flag"]["forum"], {"status": "open"})
        self.assertEqual(d["open_rows"], 1)

    def test_forum_archived_post_and_bounds(self):
        post = {"at": "2026-12-10T07:00:00Z", "kind": "report", "grade": "C", "publisher": "NASASpaceflight forum", "retro": True}
        late = dict(post, at="2026-12-10T12:00:00Z")
        cap = dict(post, at="2026-12-10T08:00:00Z", at_basis="capture")
        cite = {"at": "2026-12-09T20:00:00Z", "kind": "update", "link": "https://forum.nasaspaceflight.com/index.php?topic=1.msg2#msg2"}
        f = lambda evs: self.build(entry("upcoming:ll2:x", "2026-12-15T03:00:00Z", True, [CLOSURE, *evs]))["rows"][0]["flag"]["forum"]
        self.assertEqual(f([post]), {"status": "behind", "lead_h": -1.77})
        self.assertEqual(f([late]), {"status": "ahead", "lead_h": 3.23})
        self.assertEqual(f([cap])["status"], "behind")
        self.assertEqual(f([cite])["basis"], "cited by Launch Library 2")
        # A capture after Launch's showing only bounds the post: still open.
        self.assertEqual(f([dict(cap, at="2026-12-11T00:00:00Z")]), {"status": "open"})

    def test_same_run_missed_nothing_flew_pending(self):
        same = entry("upcoming:ll2:a", "2026-12-15T03:00:00Z", True, [CLOSURE, {"at": "2026-12-10T08:50:00Z", "kind": "listed", "source": "ll2"}])
        missed = entry("upcoming:ll2:b", "2026-12-16T03:00:00Z", True, [{"at": "2026-12-10T08:50:00Z", "kind": "listed", "source": "ll2"}])
        empty = entry("upcoming:closure:A1/26 ZBPE", "2026-12-17T13:00:00Z", False, [CLOSURE])
        coming = entry("upcoming:closure:A2/26 ZBPE", "2026-12-25T13:00:00Z", False, [dict(CLOSURE, notices=["A2/26 ZBPE"])])
        quiet = entry("upcoming:ll2:c", "2026-12-01T03:00:00Z", False, [])  # nobody flagged it, nothing flew: not a row
        d = self.build(same, missed, empty, coming, quiet)
        st = {r["id"]: r["flag"]["ll2"]["status"] for r in d["rows"]}
        self.assertEqual(st, {"upcoming:ll2:a": "same run", "upcoming:ll2:b": "missed",
                              "upcoming:closure:A1/26 ZBPE": "nothing flew", "upcoming:closure:A2/26 ZBPE": "pending"})
        s = d["flag"]["ll2"]
        # Flagging everything costs: the empty closure is in the denominator, the pending one is not.
        self.assertEqual((s["n"], s["ahead"], s["same run"], s["missed"], s["nothing flew"], s["pending"]), (3, 0, 1, 1, 1, 1))
        self.assertEqual(s["share_ahead"], 0.0)

    def test_backfills_before_since_left_out(self):
        old = entry("ll2:old", "2025-06-01T00:00:00Z", True, [CLOSURE])
        self.assertEqual(self.build(old)["n"], 0)

    def test_named_scored_apart(self):
        pred = {"closures": [{"notices": ["A1/26 ZBPE"], "readings": {"vehicle": {"made": True, "predicted_at": "2026-12-11T00:00:00Z"}}},
                             {"notices": ["A1/26 ZBPE"], "readings": {"vehicle": {"made": False, "predicted_at": "2026-12-10T09:00:00Z"}}}]}
        d = self.build(entry("upcoming:ll2:x", "2026-12-15T03:00:00Z", True, [CLOSURE, {"at": "2026-12-11T10:00:00Z", "kind": "listed", "source": "ll2"}]), pred=pred)
        r = d["rows"][0]
        self.assertEqual(r["named"], "2026-12-11T00:00:00Z")
        self.assertEqual(r["named_lead"]["ll2"], {"status": "ahead", "lead_h": 10.0})
        self.assertEqual((d["named"]["ll2"]["n"], d["named"]["ll2"]["ahead"]), (1, 1))

    def test_no_log(self):
        self.assertIsNone(leadtime.build(None))


@unittest.skipUnless(shutil.which("node"), "Node not installed")
class LeadView(unittest.TestCase):
    def test_line_and_cells(self):
        src = (ROOT / "site_src" / "method.js").as_uri()
        script = f"""import * as M from {json.dumps(src)};
const lead = {{ since: "2026-11-19T00:00:00Z", n: 3, open_rows: 1, flag: {{ forum: {{ n: 2, ahead: 0, measured: 0 }},
  watchers: {{ n: 2, ahead: 1, measured: 1, median_h: 5 }}, ll2: {{ n: 3, ahead: 0, measured: 2, median_h: -2.5 }} }} }};
console.log(JSON.stringify([M.leadLine(lead), M.leadLine(null), M.leadCell({{ status: "ahead", lead_h: 3.2 }}),
  M.leadCell({{ status: "behind", at_most_h: -1.5, basis: "capture" }}), M.leadCell({{ status: "open" }})]));"""
        out = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True,
                                        encoding="utf-8", check=True).stdout)
        self.assertIn("NASASpaceflight forum: ahead on 0 of 2, no lead measured", out[0])
        self.assertIn("Known watchers: ahead on 1 of 2, median lead +5.0 h", out[0])
        self.assertIn("1 row is still open", out[0])
        self.assertEqual(out[1], "No lead times are published yet.")
        self.assertEqual(out[2:], ["ahead, +3.2 h", "behind, at least 1.5 h (capture)", "open"])


if __name__ == "__main__":
    unittest.main()
