"""launch/nocall.py: the plain word and the reason where Launch gives no figure, for new readings and stored ones.
Offline."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from launch import nocall as N, predictions as pr, repeats as R  # noqa: E402


def due(**kw):
    return {"id": "ll2:x", "ll2": "x", "status": "upcoming", "kind": "Orbital", "vehicle": "LM-4B", "pad": [111.59, 38.86], **kw}


def row(level="time and place", nm=335, inc=97.5, az=191.0, **kw):
    return {"launch": "x", "area": "A1/26 ZXXX", "level": level, "distance_nm": nm, "inclination_est": inc, "azimuth": az,
            "window": ["2026-12-11T03:03:00Z", "2026-12-11T03:31:00Z"], **kw}


class Words(unittest.TestCase):
    def test_the_page_has_the_same_words(self):
        js = (ROOT / "site_src" / "nocall.js").read_text(encoding="utf-8")
        block = re.search(r"WORDS = \{(.*?)\};", js, re.S).group(1)
        self.assertEqual(dict(re.findall(r'"([^"]+)": "([^"]+)"', block)), N.WORDS)
        self.assertEqual(re.findall(r'\["([^"]+)", "', js), list(N.WORDS))      # each word is explained

    def test_said_in_a_sentence(self):
        self.assertEqual(N.say("Vehicle", N.none(N.UNKNOWN, R.NOT_USED)), "Vehicle unknown: no earlier launch used this area.")
        self.assertEqual(N.say("Vehicle", {"made": False}), "Vehicle unknown.")
        self.assertEqual(N.say("Vehicle", N.none(N.WAITING, N.NO_NOTICE)),
                         "No published NOTAMs or navigation warnings found for this launch yet.")

    def test_the_old_words_are_gone_from_the_page(self):
        for f in (ROOT / "site_src").glob("*.*"):
            if f.suffix in (".js", ".html") and not f.name.startswith("tic-"):
                text = f.read_text(encoding="utf-8")
                self.assertNotIn("None made", text, f.name)
                for m in re.finditer(r"not made", text):         # the file's verdict, quoted, never a label
                    self.assertEqual(text[m.start() - 1] + text[m.end()], '""', (f.name, text[m.start() - 60:m.end() + 20]))


class Stored(unittest.TestCase):
    """Readings written before `state` existed: what the record shows, and no reason it does not."""

    def test_what_the_record_shows(self):
        for key, x, entry, want in (
            ("vehicle", {"listed": "LM-4B", "method": "launch-1.0"}, {"kind": "Orbital"}, (N.SCHEDULE, N.LISTED)),
            ("vehicle", {"listed": None}, {"unlisted": True}, (N.UNKNOWN, N.NEVER_LISTED)),
            ("inclination", {"method": "launch-1.16"}, {"kind": "Suborbital rocket"}, (N.NO_USE, N.NO_ORBIT)),
            ("liftoff", {"method": "launch-1.16"}, {"kind": "Suborbital rocket"}, (N.UNKNOWN, None)),
            ("payload_series", {"method": "launch-1.16"}, {"kind": "Orbital"},
             (N.NOT_YET, "Launch first made this call on 14 Dec 2026 (launch-1.18)")),
            ("node_time", {"method": "launch-1.3"}, {"kind": "Orbital"},
             (N.NOT_YET, "Launch first made this call on 10 Dec 2026 (launch-1.11)")),
            ("node_time", {"method": "launch-1.16"}, {"kind": "Orbital"}, (N.UNKNOWN, None)),
            ("liftoff", {"method": "launch-1.0"}, {"kind": "Orbital"}, (N.UNKNOWN, None)),
            ("payload_series", {"why": "no earlier launch used the area", "method": "launch-1.18"}, {}, (N.UNKNOWN, "no earlier launch used the area")),
            ("vehicle", {"why": "the earlier launches on the area flew different vehicles: LM-6A 2, LM-4B 1"}, {},
             (N.UNCLEAR, "the earlier launches on the area flew different vehicles: LM-6A 2, LM-4B 1")),
            ("path", {"note": "first read after liftoff"}, {}, (N.UNKNOWN, "first read after liftoff"))):
            with self.subTest(key=key, x=x):
                self.assertEqual(N.state_of(key, {"made": False, **x}, entry), want)

    def test_a_reading_that_says_so_itself_comes_first(self):
        x = N.none(N.UNCLEAR, "because")
        self.assertEqual(N.state_of("payload_series", {**x, "method": "launch-1.0"}, {"unlisted": True}), (N.UNCLEAR, "because"))

    def test_the_scores_carry_it_and_the_record_does_not_change(self):
        """A launch read at launch-1.16: the verdict stays "not made", the word is added to the scores alone."""
        rd = {k: {"made": False, "predicted_at": "2026-12-11T13:56:03Z", "since": "2026-12-11T13:56:03Z", "method": "launch-1.16"}
              for k in pr.KEYS}
        rd["vehicle"]["listed"] = "Falcon 9"
        e = {"id": "ll2:x", "label": "a", "site": "Vandenberg", "kind": "Orbital", "read_at": "2026-12-11T13:56:03Z",
             "frozen": "2026-12-11T14:10:00Z", "liftoff": "2026-12-11T14:00:00Z", "readings": rd}
        store = {"began": "2026-12-01T00:00:00Z", "launches": [e]}
        was = json.dumps(store)
        sc = pr.score(store, [], [], {}, "m", "2026-12-14T00:00:00Z")
        rows = {w["key"]: w for w in sc["launches"][0]["rows"]}
        self.assertEqual({w["verdict"] for w in rows.values()}, {"not made"})
        self.assertEqual((rows["vehicle"]["state"], rows["payload_series"]["state"], rows["liftoff"]["state"]),
                         (N.SCHEDULE, N.NOT_YET, N.UNKNOWN))
        self.assertNotIn("why", rows["liftoff"])
        p = {q["key"]: q for q in sc["predictions"]}
        self.assertEqual((p["vehicle"]["states"], p["vehicle"]["not_made"], p["vehicle"]["n"]), ({N.SCHEDULE: 1}, 1, 0))
        self.assertEqual(json.dumps(store), was)
        self.assertEqual(pr.update([store], [], {}, "2026-12-15T00:00:00Z")["launches"][0]["readings"], rd)


class Reasons(unittest.TestCase):
    """Each new reading with no figure says why."""

    def read(self, r=None, ms=(), areas=(), unread=None):
        return pr.readings(r or due(), list(ms), list(areas), None, unread)

    def test_nothing_tied(self):
        got = self.read()
        for k, x in got.items():
            self.assertFalse(x["made"], k)
            if k != "payload_series":                  # the build gives that one its call first
                self.assertTrue(x["why"], k)
            self.assertIn(x["state"], N.WORDS, k)
        self.assertEqual((got["vehicle"]["state"], got["vehicle"]["listed"]), (N.SCHEDULE, "LM-4B"))
        for k in ("liftoff", "notice_tie", "inclination", "stage_roles"):     # nothing is out yet
            self.assertEqual((got[k]["state"], got[k]["why"]), (N.WAITING, N.NO_NOTICE), k)

    def test_a_notice_far_off_is_not_the_launchs(self):
        self.assertEqual(self.read(ms=[row("time", nm=5000)])["notice_tie"], {
            "made": False, "state": N.WAITING, "why": N.NO_NOTICE, "time_only": 1})

    def test_never_none_out_when_one_covers_the_hours(self):
        got = self.read(ms=[row("time", nm=195)])
        self.assertNotIn(N.WAITING, {x.get("state") for x in got.values()})
        self.assertEqual(got["liftoff"]["why"], "no notice is tied to it")

    def test_tied_by_the_vehicles_name_alone(self):
        """The tie is made; what is read from where an area lies is not."""
        got = self.read(ms=[row("time", nm=195, named="ARIANE6", named_by="vehicle")])
        self.assertEqual((got["notice_tie"]["made"], got["notice_tie"]["value"]), (True, "named (vehicle)"))
        self.assertEqual({k for k in ("inclination", "node_time", "stage_roles") if got[k]["made"]}, set())

    def test_no_pad_to_look_near(self):
        self.assertNotIn(N.WAITING, {x.get("state") for x in self.read(due(pad=None)).values()})

    def test_hours_alone(self):
        got = self.read(ms=[row("time")])
        self.assertEqual((got["notice_tie"]["why"], got["notice_tie"]["time_only"]),
                         ("closures share its hours, but none fits it by place", 1))

    def test_a_tied_notice_without_a_usual_time(self):
        self.assertIn("give no usual time", self.read(ms=[row()])["liftoff"]["why"])

    def test_the_plane(self):
        """The reason is nodetime.unread()'s, carried by the snapshot."""
        x = self.read(unread={"state": N.WAITING, "why": N.NO_NOTICE})["node_time"]
        self.assertEqual(x, {"made": False, "state": N.WAITING, "why": N.NO_NOTICE})
        self.assertEqual(self.read()["node_time"]["state"], N.UNKNOWN)
        snap = {"generated_at": "2026-12-10T00:00:00Z", "planes_unread": {"x": {"state": N.UNCLEAR, "why": "w"}}}
        got = pr.capture([due(time="2026-12-11T03:13:00Z", net_precision="Minute")], snap)
        self.assertEqual(got[0]["readings"]["node_time"]["why"], "w")

    def test_suborbital(self):
        got = self.read(due(kind="Suborbital rocket", orbit="Suborbital", vehicle="Electron"))
        self.assertEqual({k for k, x in got.items() if x["state"] == N.NO_USE}, {"inclination", "node_time", "path"})
        self.assertEqual(got["vehicle"]["state"], N.SCHEDULE)

    def test_no_vehicle_listed(self):
        self.assertEqual(self.read(due(vehicle=None))["vehicle"]["state"], N.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
