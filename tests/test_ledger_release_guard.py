"""tools/launch.py update_ledger: a run that can read neither the release copy of the launch ledger (anything but a
404) nor a dated copy of the last days stops before writing, so the workflow never uploads a possibly smaller ledger
over the release's copy and that day's dated copy. The newest dated copy is read as one more source, so a release copy
lost to a failed upload (a 404) loses nothing. With no dated copy readable, the newest copy in the private archive's
state lane is read instead; when that cannot be read either, the guard still stops."""
import importlib.util
import json
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

import gh_api

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location("launch_cli_ledger_guard", ROOT / "tools" / "launch.py")
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)


def rec(n, date="2026-11-01"):
    return {"id": f"gcat:2026-{n:03d}", "source": "gcat", "date": date, "updated": "2026-11-01T00:00:00Z"}


def not_found(url):
    return urllib.error.HTTPError(url, 404, "Not Found", {}, None)


def server_error(url):
    return urllib.error.HTTPError(url, 502, "Bad Gateway", {}, None)


class LedgerReleaseGuard(unittest.TestCase):
    def run_ledger(self, release, site, cached=None, dated=not_found, listed=(), archive=None):
        """release / site / dated: a ledger dict to serve, or a function url -> exception to raise. `dated` may also
        be {day: ledger}, the dated copies by day (others 404). listed: the asset names the GitHub API lists for
        every release (default none, so a 404 is no copy yet)."""
        self.urls = []

        def get(url, timeout=0):
            self.urls.append(url)
            if (api := gh_api.answer(url, listed)) is not None:
                return api
            if "/download/ledger-" in url:
                src = dated
                if isinstance(src, dict) and "launches" not in src:
                    src = next((v for d, v in dated.items() if url.endswith(f"-{d}.json")), not_found)
            else:
                src = release if "releases/download" in url else site
            if callable(src):
                raise src(url)
            return json.dumps(src).encode()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "history").mkdir()
            (root / "history" / "ledger.json").write_text(json.dumps({"launches": [rec(1)]}), encoding="utf-8")
            data = root / "data"
            data.mkdir()
            if cached is not None:
                (data / "ledger.json").write_text(json.dumps(cached), encoding="utf-8")
            snap = {"generated_at": "2026-11-27T06:11:00Z", "orbit": {}, "matches": []}
            st = cli.update_ledger(snap, [], data, root, get, archive=archive)
            return st, json.loads((data / "ledger.json").read_text(encoding="utf-8"))

    def test_release_and_dated_unreadable_stops_even_with_a_local_copy(self):
        # The local copy (a restored or stale cache) lacks what the release holds; writing it would be uploaded.
        with self.assertRaises(RuntimeError):
            self.run_ledger(server_error, server_error, cached={"launches": [rec(1)]}, dated=server_error)
        with self.assertRaises(RuntimeError):
            self.run_ledger(lambda url: urllib.error.URLError("down"), not_found)

    def test_nothing_written_when_it_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data"
            data.mkdir()

            def get(url, timeout=0):
                raise server_error(url)
            with self.assertRaises(RuntimeError):
                cli.update_ledger({"generated_at": "t", "orbit": {}, "matches": []}, [], data, root, get)
            self.assertFalse((data / "ledger.json").exists())

    def test_published_copy_alone_is_not_enough(self):
        """Case (b): a run uploaded the release copy and then failed to deploy, so the published copy is older. With
        the release unreadable, a cache miss and no dated copy, the published copy alone could lose what that run
        added: stop."""
        with self.assertRaises(RuntimeError):
            self.run_ledger(server_error, {"launches": [rec(1), rec(2)]})

    def test_older_published_copy_with_a_dated_copy_keeps_the_last_run(self):
        """Case (b) with the dated copy that last run uploaded beside the release copy: its launches are kept."""
        st, led = self.run_ledger(server_error, {"launches": [rec(1), rec(2)]},
                                  dated={"2026-11-27": {"launches": [rec(1), rec(2), rec(3)]}})
        self.assertEqual((st["published"], st["release"], st["dated"]), (True, False, "2026-11-27"))
        self.assertEqual({r["id"] for r in led["launches"]}, {"gcat:2026-001", "gcat:2026-002", "gcat:2026-003"})

    def test_release_lost_to_a_failed_upload_restores_from_the_dated_copy(self):
        """Case (a): the release copy answers 404 (a failed --clobber upload deleted it), the cache missed and the
        site is unreadable. Today's dated copy is missing too; yesterday's holds the launches, and none is lost."""
        st, led = self.run_ledger(not_found, server_error,
                                  dated={"2026-11-26": {"launches": [rec(1), rec(4), rec(5)]}})
        self.assertEqual((st["release"], st["dated"]), (False, "2026-11-26"))
        self.assertEqual({r["id"] for r in led["launches"]}, {"gcat:2026-001", "gcat:2026-004", "gcat:2026-005"})
        # The dated copies are read from the quarter's release, newest day first.
        dated = [u for u in self.urls if "/download/ledger-" in u]
        self.assertTrue(dated[0].endswith("/ledger-2026-q4/launch-ledger-2026-11-27.json"), dated[0])
        self.assertTrue(dated[1].endswith("/ledger-2026-q4/launch-ledger-2026-11-26.json"), dated[1])

    def test_a_merge_that_drops_an_id_stops(self):
        with mock.patch.object(cli.catalog, "merge", lambda *lgs: {"launches": [rec(1)]}):
            with self.assertRaises(RuntimeError):
                self.run_ledger({"launches": [rec(1), rec(3)]}, not_found)

    def test_release_readable_goes_on(self):
        st, led = self.run_ledger({"launches": [rec(1), rec(3)]}, server_error)
        self.assertEqual((st["status"], st["release"]), ("failed", True))
        self.assertIn("gcat:2026-003", {r["id"] for r in led["launches"]})

    def test_first_run_404s_go_on(self):
        st, led = self.run_ledger(not_found, not_found)
        self.assertEqual((st["published"], st["release"], st["dated"]), (False, False, None))
        self.assertEqual([r["id"] for r in led["launches"]], ["gcat:2026-001"])

    def test_private_repo_404_with_the_asset_listed_stops(self):
        # A private repository's download URLs answer 404 to a read without a token; the listing (read with the
        # Actions token) shows the copies are there. That is unreadable, not a first run.
        listed = ["launch-ledger.json"] + [f"launch-ledger-2026-11-{d:02d}.json" for d in range(21, 28)]
        with self.assertRaisesRegex(RuntimeError, "release copy is unreadable"):
            self.run_ledger(not_found, not_found, cached={"launches": [rec(1)]}, listed=listed)

    # ---- the private archive's state lane, once no dated copy is uploaded ----

    def archive_of(self, doc=None, exc=None):
        self.asked = []

        def archive(name):
            self.asked.append(name)
            if exc is not None:
                raise exc
            return doc, "20261203T061100Z"
        return archive

    def test_release_dated_and_archive_unreadable_stops(self):
        archive = self.archive_of(exc=RuntimeError("gh api failed"))
        with self.assertRaisesRegex(RuntimeError, "nor an archived copy"):
            self.run_ledger(server_error, server_error, cached={"launches": [rec(1)]}, dated=server_error,
                            archive=archive)
        self.assertEqual(self.asked, ["ledger.json"])
        with self.assertRaisesRegex(RuntimeError, "release copy is unreadable"):
            self.run_ledger(server_error, {"launches": [rec(1), rec(2)]}, archive=self.archive_of(exc=OSError("x")))

    def test_no_archive_token_is_an_unreadable_archive(self):
        with mock.patch.dict(cli.os.environ, {"ARCHIVE_TOKEN": ""}):
            with self.assertRaisesRegex(RuntimeError, "ARCHIVE_TOKEN is not set"):
                cli.archive_state_file("ledger.json")
            with self.assertRaises(RuntimeError):
                self.run_ledger(server_error, server_error, dated=server_error, archive=cli.archive_state_file)

    def test_an_archive_with_no_snapshot_or_no_ledger_still_stops(self):
        for doc in (None,):
            with self.assertRaises(RuntimeError):
                self.run_ledger(server_error, server_error, archive=self.archive_of(doc))

    def test_release_unreadable_and_no_dated_copy_restores_from_the_archive(self):
        st, led = self.run_ledger(server_error, server_error,
                                  archive=self.archive_of({"launches": [rec(1), rec(6), rec(7)]}))
        self.assertEqual((st["release"], st["dated"]), (False, "archive 20261203T061100Z"))
        self.assertEqual({r["id"] for r in led["launches"]}, {"gcat:2026-001", "gcat:2026-006", "gcat:2026-007"})

    def test_release_lost_to_a_failed_upload_restores_from_the_archive(self):
        st, led = self.run_ledger(not_found, server_error, archive=self.archive_of({"launches": [rec(8)]}))
        self.assertEqual(st["dated"], "archive 20261203T061100Z")
        self.assertIn("gcat:2026-008", {r["id"] for r in led["launches"]})

    def test_a_dated_copy_comes_before_the_archive(self):
        st, _ = self.run_ledger(server_error, server_error, dated={"2026-11-26": {"launches": [rec(1)]}},
                                archive=self.archive_of({"launches": [rec(9)]}))
        self.assertEqual(st["dated"], "2026-11-26")
        self.assertEqual(self.asked, [])

    def test_a_readable_release_reads_neither_dated_copies_nor_the_archive(self):
        st, _ = self.run_ledger({"launches": [rec(1), rec(3)]}, server_error,
                                archive=self.archive_of({"launches": [rec(9)]}))
        self.assertEqual((st["release"], st["dated"]), (True, None))
        self.assertEqual(self.asked, [])
        self.assertFalse([u for u in self.urls if "/download/ledger-" in u])


class ArchiveStateFile(unittest.TestCase):
    """archive_state_file reads one file of the newest state snapshot, as the workflow's state lane put it."""

    def test_reads_the_newest_snapshot_and_checks_its_hash(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import tic_archive as ta
        from datetime import datetime, timezone
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            store = ta.DirStore(tmp / "store")
            data = tmp / "data"
            (data / "raw").mkdir(parents=True)
            (data / "raw" / "x.json").write_text("{}", encoding="utf-8")
            arc = ta.Archive(store, "launch", "state")
            self.assertEqual(cli.archive_state_file("ledger.json", store), (None, None))
            (data / "ledger.json").write_text(json.dumps({"launches": [rec(1)]}), encoding="utf-8")
            arc.put(data, exclude=["raw/*"], now=datetime(2026, 12, 2, 6, 11, tzinfo=timezone.utc))
            (data / "ledger.json").write_text(json.dumps({"launches": [rec(1), rec(2)]}), encoding="utf-8")
            (data / "nms-closures.json").write_text(json.dumps({"notices": [{"n": 1}]}), encoding="utf-8")
            arc.put(data, exclude=["raw/*"], now=datetime(2026, 12, 3, 6, 11, tzinfo=timezone.utc))
            doc, stamp = cli.archive_state_file("ledger.json", store)
            self.assertEqual(([r["id"] for r in doc["launches"]], stamp),
                             (["gcat:2026-001", "gcat:2026-002"], "20261203T061100Z"))
            self.assertEqual(cli.archive_state_file("nms-closures.json", store)[0], {"notices": [{"n": 1}]})
            self.assertEqual(cli.archive_state_file("absent.json", store), (None, "20261203T061100Z"))

            class Tampered(ta.DirStore):   # a snapshot list whose hash does not match the archived bytes
                def download(self, tag, name, dest_dir):
                    p = super().download(tag, name, dest_dir)
                    if name.endswith(".files.json"):
                        doc = json.loads(p.read_text(encoding="utf-8"))
                        for f in doc["files"]:
                            f["sha256"] = "0" * 64
                        p.write_text(json.dumps(doc), encoding="utf-8")
                    return p
            with self.assertRaisesRegex(RuntimeError, "sha256 mismatch"):
                cli.archive_state_file("ledger.json", Tampered(tmp / "store"))


class NmsLedgerArchive(unittest.TestCase):
    """update_nms_ledger: with no cached copy and the published and release copies unreadable, the newest dated or
    archived closure ledger is read; with none of them readable the run stops."""

    def run_nms(self, archive):
        def get(url, timeout=0):
            if (api := gh_api.answer(url, ())) is not None:
                return api
            raise server_error(url)
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            snap = {"generated_at": "2026-12-03T06:11:00Z", "lanes": {}, "nms": {}}
            st = cli.update_nms_ledger(snap, data, get, archive=archive)
            return st, json.loads((data / "nms-closures.json").read_text(encoding="utf-8"))

    def test_archive_fills_the_gap(self):
        n = {"number": "A0001/26", "fir": "ZXXX", "last_updated": "2026-12-01T00:00:00Z", "start": "2026-12-02T00:00Z",
             "end": "2026-12-02T06:00Z"}
        held = cli.nms.ledger([], [n], "2026-12-01T00:00:00Z")
        st, led = self.run_nms(lambda name: (held, "20261203T061100Z") if name == "nms-closures.json" else (None, None))
        self.assertEqual((st["dated"], led["n"]), ("archive 20261203T061100Z", held["n"]))

    def test_nothing_readable_stops(self):
        def archive(name):
            raise RuntimeError("down")
        with self.assertRaisesRegex(RuntimeError, "not publishing a smaller ledger"):
            self.run_nms(archive)


class ReleaseGet(unittest.TestCase):
    """release_get: a download 404 is no copy only when the GitHub API confirms the asset is absent."""

    def setUp(self):
        cli._LISTED.clear()

    def read(self, api):
        def get(url, timeout=0):
            if url.startswith(gh_api.API):
                out = api(url)
                if isinstance(out, Exception):
                    raise out
                return out
            raise not_found(url)
        with tempfile.TemporaryDirectory() as tmp:
            cli.release_get("ledger", "upcoming-store.json", Path(tmp), get)

    def test_listed_without_the_asset_is_no_copy(self):
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.read(lambda url: gh_api.answer(url, ["ll2-ledger.json"]))
        self.assertEqual(cm.exception.code, 404)

    def test_repository_seen_without_the_release_is_no_copy(self):
        def api(url):
            return not_found(url) if "/releases/tags/" in url else gh_api.answer(url)
        with self.assertRaises(urllib.error.HTTPError) as cm:
            self.read(api)
        self.assertEqual(cm.exception.code, 404)

    def test_listed_with_the_asset_is_unreadable(self):
        with self.assertRaisesRegex(cli.ReleaseUnreadable, "lists upcoming-store.json"):
            self.read(lambda url: gh_api.answer(url, ["upcoming-store.json"]))

    def test_repository_not_seen_is_unreadable(self):
        with self.assertRaisesRegex(cli.ReleaseUnreadable, "cannot be seen"):
            self.read(not_found)

    def test_listing_fails_is_unreadable(self):
        with self.assertRaisesRegex(cli.ReleaseUnreadable, "could not be listed"):
            self.read(server_error)

    def test_unreadable_store_stops_load_store(self):
        def get(url, timeout=0):
            if (api := gh_api.answer(url, ["upcoming-store.json"])) is not None:
                return api
            raise not_found(url)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, "not writing a smaller store"):
                cli.load_store("upcoming-store.json", Path(tmp), get)


if __name__ == "__main__":
    unittest.main()
