"""live.tfr_space_ops: a space-operations TFR the FAA lists without a map-service shape is kept apart, not dropped
unseen, and a change to the list's or the map service's fields fails the lane instead of reading as zero TFRs."""
import importlib.util
import json
import pathlib
import unittest

from launch import live

ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("launch_cli_tfr_unshaped", ROOT / "tools" / "launch.py")
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

SQ = [[-97.2, 26.0], [-97.1, 26.0], [-97.1, 26.1], [-97.2, 26.0]]
LIST = [{"notam_id": "6/7131", "type": "SPACE OPERATIONS", "facility": "ZHU", "state": "TX", "description": "STARBASE",
         "creation_date": "11/12/2026"},
        {"notam_id": "6/7200", "type": "SPACE OPERATIONS", "facility": "ZJX", "state": "FL", "description": "CAPE CANAVERAL",
         "creation_date": "11/13/2026"},
        {"notam_id": "6/7529", "type": "SECURITY"}]
SHAPES = {"features": [
    {"properties": {"NOTAM_KEY": "6/7131-1-FDC-F"}, "geometry": {"type": "Polygon", "coordinates": [SQ]}},
    {"properties": {"NOTAM_KEY": "6/7529-1-FDC-F"}, "geometry": {"type": "Polygon", "coordinates": [SQ]}}]}
enc = lambda x: json.dumps(x).encode()


class TfrUnshaped(unittest.TestCase):
    def test_list_only_space_ops_tfr_is_kept_apart(self):
        un = []
        got = live.tfr_space_ops(enc(LIST), enc(SHAPES), un)
        self.assertEqual([t["id"] for t in got], ["6/7131"])
        self.assertEqual([(t["id"], t["rings"], t["no_shape"], t["description"]) for t in un],
                         [("6/7200", [], True, "CAPE CANAVERAL")])

    def test_old_callers_unchanged(self):
        self.assertEqual([t["id"] for t in live.tfr_space_ops(enc(LIST), enc(SHAPES))], ["6/7131"])

    def test_empty_list_and_shapes_is_zero_not_an_error(self):
        self.assertEqual(live.tfr_space_ops(b"[]", enc({"features": []}), []), [])

    def test_renamed_fields_fail_the_lane(self):
        renamed = [{("kind" if k == "type" else k): v for k, v in x.items()} for x in LIST]
        with self.assertRaises(live.TfrFormatChanged):
            live.tfr_space_ops(enc(renamed), enc(SHAPES))
        no_id = [{("id" if k == "notam_id" else k): v for k, v in x.items()} for x in LIST]
        with self.assertRaises(live.TfrFormatChanged):
            live.tfr_space_ops(enc(no_id), enc(SHAPES))
        keyless = {"features": [{"properties": {"KEY": "6/7131"}, "geometry": f["geometry"]} for f in SHAPES["features"]]}
        with self.assertRaises(live.TfrFormatChanged):
            live.tfr_space_ops(enc(LIST), enc(keyless))
        with self.assertRaises(live.TfrFormatChanged):
            live.tfr_space_ops(enc({"tfrs": LIST}), enc(SHAPES))

    def test_no_shape_joins_any_listed_tfr(self):
        other = {"features": [{"properties": {"NOTAM_KEY": "FDC_6_7131"}, "geometry": {"type": "Polygon", "coordinates": [SQ]}}]}
        with self.assertRaises(live.TfrFormatChanged):
            live.tfr_space_ops(enc(LIST), enc(other))


class TfrLane(unittest.TestCase):
    def test_lane_writes_tfr_unshaped(self):
        def getter(url, timeout):
            if url == live.TFR_LIST:
                return enc(LIST)
            if url == live.TFR_SHAPES:
                return enc(SHAPES)
            raise OSError("no XML in this test")  # one TFR's XML failing leaves its shape
        out, recs = cli._lane_tfr(None, {}, getter)
        self.assertEqual([t["id"] for t in out["tfr"]], ["6/7131"])
        self.assertEqual([t["id"] for t in out["tfr_unshaped"]], ["6/7200"])
        self.assertEqual(len(recs), 2)
        self.assertIn("tfr_unshaped", cli.LANE_FIELDS["tfr"])
        self.assertEqual(cli.EMPTY["tfr_unshaped"], [])


if __name__ == "__main__":
    unittest.main()
