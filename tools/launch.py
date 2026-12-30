"""Launch CLI.

    python tools/launch.py history [KML]   # the charted notices -> history/history.json and history/patterns.json
    python tools/launch.py backfill DIR    # GCAT tables in DIR -> history/ledger.json (every launch since 2012, missile tests since 2009)
    python tools/launch.py flights DIR     # GCAT's launch.tsv and sites.tsv -> history/missile_flights.json
                                           # (collect also refreshes data/missile-flights.json once a day)
    python tools/launch.py pads FILE       # GCAT's launch-point table (lp.tsv) -> history/pads.json
    python tools/launch.py collect         # live lanes -> data/snapshot.json; new launches -> data/ledger.json;
                                           # schedule, LL2 ledger, comparison -> data/*.json for the release
    python tools/launch.py build           # site/ from history/ and data/snapshot.json
    python tools/launch.py check           # registers + feed lint + public gate + privacy check
    python tools/launch.py reports add FILE --name NAME   # a research run's report records -> history/reports/
    python tools/launch.py social faa|spacex|rocketlab|casc|cnsa|isro|when   # hand-run readers of posts and pages (launch/social.py)
    python tools/launch.py social bsky --picks FILE --out run.json   # picked Bluesky posts of known watchers
    python tools/launch.py forums fetch|build --source nsf --src DIR   # archived forum launch threads (launch/forums.py)
    python tools/launch.py seawarn --mil DIR --forum nk=DIR --forum nsf=DIR --seesat DIR   # sea and coastal warnings (launch/seawarn.py)
    python tools/launch.py forums notams --source nsf --src DIR [--also DIR]   # NOTAM texts quoted there (launch/nsfnotams.py)
    python tools/launch.py payloads        # reference rates for unknown payloads -> history/payloads_source/ (private)
                                           # (payloads and nfc|joey|wayback fetch then put their private-archive
                                           #  lane, payloads or copies, with the local gh login; --no-archive skips)

collect never makes data up. A failed lane keeps its last good copy (from_previous) or stays empty, and the
snapshot's "lanes" block says which.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "doctrine" / "kit" / "python"))

from launch import (asat, atom, baserates, catalog, changelog, claimcall, closurecalls, compare, digest, dropheat, faults, feed, fetch, filinglag, forum_nk, forum_seesat, forums, gcat, history, incbias, joey, leadtime, live, ll2lead,  # noqa: E402
                    ll2ledger,
                    ll2updates, news, nfc, nms, nodetime, noticename, estset, nsf, nsfnotams, overfly, pads, patterns, payloads, predictions, privacy, public,
                    repeats, rerate, reports, seawarn,
                    reported, retro, rll, schedule, stages, social, swx, testareas, timing, unlisted, unlistedpath, vehicles, watch, wayback)
from tic_doctrine import contract, registers  # noqa: E402

DEFAULT_KML = ROOT / "history" / "source" / "launch-map-2026-11-13.kml"
# Not imported: the exercise layer holds scenario text, not public notices.
EXCLUDED_LAYERS = {"Previous Exercise NOTAMs"}
LANE_FIELDS = {"tfr": ["tfr", "tfr_unshaped"], "orbit": ["orbit"], "cordon": ["cordon"], "nms": ["nms"], "schedule": ["schedule"],
               "news": ["news"], "rll": ["rll"], "swx": ["swx"], "faa_plan": ["faa_plan"]}
# The published ledger, read back on each run so a lost Actions cache loses no launch (merge is a union).
LIVE_LEDGER = "https://launch.theintelligence.company/data/ledger.json"
EMPTY = {"tfr": [], "tfr_unshaped": [], "orbit": {}, "cordon": {}, "nms": {}, "schedule": {}, "news": {}, "rll": {}, "swx": {}, "faa_plan": {}}
# The Ascent move's stores (19 Nov 2026), kept for good on this repository's public release `ledger`: the workflow
# uploads them after each collect, and collect reads them back from there (a local copy, when there is one, too).
STORE = {"upcoming": "upcoming-store.json", "ll2": ll2ledger.ASSET, "compare": "ascent-compare.json"}
# The launch ledger and the NMS closure ledger are on the release too (ideas#222, 24 Nov 2026): before that they
# lived only on the deployed site and in the Actions cache. The release copy is a third source in their union, so
# a site that answers 404 or an emptied cache restores from it, not from empty. data/ledger.json is uploaded as
# launch-ledger.json beside ll2-ledger.json. The dated copies in releases `ledger-YYYY-qN` (one a day until 3 Dec
# 2026) stay and are still read; since then every run's copy goes to the private archive's state lane instead.
RELEASE_COPY = {"ledger": "launch-ledger.json", "closures": "nms-closures.json", "reports": "reports.json"}
DATED_DAYS = 7   # how far back update_ledger looks for the newest dated copy (one a day was uploaded)
# The file each dated copy's stem has in the private archive's state lane (data/ as collect left it).
ARCHIVE_STATE = {"launch-ledger": "ledger.json", "nms-closures": "nms-closures.json"}
# A release asset's download URL answers 404 both when the asset is absent and when the repository cannot be seen (a
# private repository read without a token). A 404 counts as "no copy yet" only when the GitHub API, read with the
# token in GH_TOKEN or GITHUB_TOKEN, lists the release without that asset, or shows the repository without that
# release. Anything else is ReleaseUnreadable, which the store and ledger guards treat as unreadable.
RELEASES = ll2ledger.RELEASE.rstrip("/").rsplit("/", 1)[0] + "/"   # .../releases/download/
REPO = "/".join(RELEASES.split("/")[3:5])                          # owner/name
API = "https://api.github.com/repos/" + REPO


class ReleaseUnreadable(Exception):
    """A release asset answered 404 and its absence could not be confirmed: not a first run."""


def api_get(url: str, timeout: int = 60) -> bytes:
    """GET a GitHub API URL, with the token in GH_TOKEN or GITHUB_TOKEN when one is set."""
    headers = {"User-Agent": fetch.UA, "Accept": "application/vnd.github+json"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as resp:
        return resp.read()


_LISTED: dict = {}


def _listing(tag: str, lister) -> tuple[set | None, str | None]:
    """(asset names of release `tag`, or None when the repository is seen and has no such release; why it could not
    be told, or None). Read once per tag and lister."""
    key = (lister, tag)
    if key not in _LISTED:
        try:
            doc = json.loads(lister(f"{API}/releases/tags/{tag}", 60))
            _LISTED[key] = ({a.get("name") for a in doc.get("assets") or []}, None)
        except Exception as exc:  # noqa: BLE001
            if getattr(exc, "code", None) != 404:
                _LISTED[key] = (None, f"release {tag} could not be listed ({type(exc).__name__}: {exc})")
            else:
                try:
                    json.loads(lister(API, 60))["full_name"]
                    _LISTED[key] = (None, None)   # the repository is seen and has no such release yet
                except Exception as exc2:  # noqa: BLE001
                    _LISTED[key] = (None, f"release {tag} is not listed and the repository {REPO} cannot be seen "
                                          f"({type(exc2).__name__}: {exc2})")
    return _LISTED[key]


def release_get(tag: str, name: str, data_dir: Path, getter=None, source_id: str = "launch-release") -> bytes:
    """The bytes of asset `name` of release `tag`. A 404 is raised as is only when the asset is confirmed absent;
    otherwise as ReleaseUnreadable. Tests pass `getter`, which then answers the API reads too."""
    try:
        body, _ = fetch.fetch(source_id, f"{RELEASES}{tag}/{name}", data_dir / "raw", "json", getter=getter, gz=True)
        return body
    except Exception as exc:  # noqa: BLE001
        if getattr(exc, "code", None) != 404:
            raise
        assets, why = _listing(tag, getter or api_get)
        if why is None and assets is not None and name in assets:
            why = f"release {tag} lists {name}"
        if why is not None:
            raise ReleaseUnreadable(f"{tag}/{name} answered 404 but {why}") from exc
        raise


def _ledger_tag() -> str:
    return ll2ledger.RELEASE.rstrip("/").rsplit("/", 1)[1]
SITE_ROOT = "https://launch.theintelligence.company/"
SITE_DATA = SITE_ROOT + "data/"
# Payload reference rates and their scoring ledger: git-ignored, never published, never pruned (payloads.py).
PAYLOADS_DIR = ROOT / "history" / "payloads_source"
# Folders that exist only on the machine that runs these commands go to the private archive (tools/tic_archive.py,
# metacog-osint/tic-archive) as soon as a command writes them: lane -> (sources, include globs). Only changed files
# upload, and a snapshot identical to the lane's previous one is skipped.
ARCHIVE_PROGRAM = "launch"
FORUMS_SOURCE = ROOT / "history" / "forums_source"   # raw archived forum pages, one folder per forum (git-ignored)


def archive_lanes() -> dict:
    hist = ROOT / "history"
    return {
        "copies": ([f"history={hist}"], ["history/nfc_source/*", "history/joey_source/*",
                                         "history/wayback_source/*", "history/*-LICENSE.txt"]),
        "payloads": ([str(PAYLOADS_DIR)], []),
        "forums": ([f"forums_source={FORUMS_SOURCE}"], []),
    }


def archive_lane(lane: str, sources: list[str] | None = None) -> int:
    """Best effort, after the local write: put the lane's folders into the private archive with the local gh login.
    Returns 0, or 1 after printing an error; the local files are already written either way."""
    sys.path.append(str(Path(__file__).resolve().parent))   # after ROOT: this file must not shadow the package
    import tic_archive as ta
    src, include = archive_lanes()[lane]
    src = sources or src
    try:
        ta.Archive(ta.GhStore(), ARCHIVE_PROGRAM, lane).put(src, include)
        return 0
    except Exception as e:   # ArchiveError, OSError, a failed gh call: the run's own output stays written
        ta.error(f"archive put {ARCHIVE_PROGRAM}/{lane} failed after the local write: {e}")
        return 1


def forum_extra(name: str, root: Path = ROOT) -> list[str]:
    """Threads read whatever their board: for the NASASpaceflight forum, those in history/nsf_links.json and the
    central thread their posts point at for notices."""
    if name != "nsf":
        return []
    p = root / "history" / "nsf_links.json"
    doc = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return sorted({str(x["topic"]) for x in doc.get("links") or [] if x.get("topic")} | {"57867"}, key=int)


def add_nga_to_store(a) -> int:
    """seawarn --nga FILE --nga-only: history/sea_warnings.json with Cordon's NGA warnings added (seawarn.add_nga());
    no other source is read, so the store keeps what it holds."""
    if not a.nga:
        print("--nga-only needs --nga FILE", file=sys.stderr)
        return 2
    rows = [json.loads(ln) for ln in Path(a.nga).read_text(encoding="utf-8").splitlines() if ln.strip()]
    dest = ROOT / "history" / "sea_warnings.json"
    world = overfly.World(json.loads((ROOT / "doctrine" / "kit" / "geo" / "countries.json").read_text(encoding="utf-8")))
    doc = seawarn.add_nga(json.loads(dest.read_text(encoding="utf-8")), rows, world=world, at=fetch.now_utc())
    dest.write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
    print("Sea warnings:", doc["counts"], "->", dest.relative_to(ROOT))
    return 0


def run_seawarn(a) -> int:
    """history/sea_warnings.json from the weekly issues' texts (--mil: text/*.txt, with got.jsonl naming each file's
    archived copy), from the forums' held pages (--forum nsf=DIR, repeatable), from SeeSat-L messages (--seesat: the
    raw folder forum_seesat fetch writes) and from history/sea_transcribed.json; and history/navarea_numbers.json,
    every NAVAREA XIII, XX and XXI number the issues mention (seawarn.number_ledger())."""
    forums.load_plugins()
    if a.nga_only:
        return add_nga_to_store(a)
    urls, issues = {}, []
    if a.mil:
        mil = Path(a.mil)
        for line in (mil / "got.jsonl").read_text(encoding="utf-8").splitlines():
            g = json.loads(line)
            ts, key = g["k"].split("/", 1)
            if g["st"] == "ok" and key.endswith(".pdf"):
                urls[key.split("/")[-1][:-4]] = forums.SHOW.format(ts=g["ts"], url=forums.surt_url(key))
        issues = [(p.stem, p.read_text(encoding="utf-8"), urls.get(p.stem)) for p in sorted((mil / "text").glob("*.txt"))
                  if seawarn.ISSUE.match(p.stem) or seawarn.DAILY.match(p.stem)]
    held: dict[str, list] = {}
    for spec in a.forum or []:
        name, _, d = spec.partition("=")
        if name not in forums.SOURCES:
            print(f"no forum {name!r}; registered: {', '.join(sorted(forums.SOURCES))}", file=sys.stderr)
            return 2
        held.setdefault(name, []).append(forum_nk.Held(d) if (Path(d) / "fetch_log.tsv").exists() else forums.Archive(Path(d), log=print))
    lists = forum_seesat.seawarn_messages(Path(a.seesat)) if a.seesat else []
    nga = []
    if a.nga:
        nga = [json.loads(ln) for ln in Path(a.nga).read_text(encoding="utf-8").splitlines() if ln.strip()]
    tp = ROOT / "history" / "sea_transcribed.json"
    transcribed = json.loads(tp.read_text(encoding="utf-8"))["warnings"] if tp.exists() else []
    at = fetch.now_utc()
    doc = seawarn.build(issues, [(forums.SOURCES[n], archs) for n, archs in held.items()], at=at,
                        world=overfly.World(json.loads((ROOT / "doctrine" / "kit" / "geo" / "countries.json").read_text(encoding="utf-8"))),
                        lists=lists, transcribed=transcribed, nga=nga)
    dest = ROOT / "history" / "sea_warnings.json"
    dest.write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
    print("Sea warnings:", doc["counts"], "->", dest.relative_to(ROOT))
    if issues:
        nums = seawarn.number_ledger(issues, {w["id"] for w in doc["warnings"]}, at)
        out = ROOT / "history" / "navarea_numbers.json"
        out.write_text(dump(nums, compact=True), encoding="utf-8", newline="\n")
        print("NAVAREA numbers:", sum(len(g["no_text"]) for g in nums["years"]), "mentioned with no text ->", out.relative_to(ROOT))
    return 0


def run_forums(a) -> int:
    forums.load_plugins()
    src = forums.SOURCES.get(a.source)
    if not src:
        print(f"no forum {a.source!r}; registered: {', '.join(sorted(forums.SOURCES))}", file=sys.stderr)
        return 2
    raw = Path(a.src) if a.src else FORUMS_SOURCE / a.source
    extra = forum_extra(a.source)
    if a.step == "fetch":
        print("Forums fetch:", forums.fetch(src, raw, extra=extra, budget=a.budget, log=lambda m: print(m, flush=True)))
        return 0 if a.no_archive else archive_lane("forums", [f"{a.source}={raw}"])
    if a.step == "notams":
        archs = [forum_nk.Held(d) if (Path(d) / "fetch_log.tsv").exists() else forums.Archive(Path(d), log=print)
                 for d in [raw] + list(a.also or [])]
        doc = nsfnotams.build(src, archs, at=fetch.now_utc(), world=overfly.World(json.loads(
            (ROOT / "doctrine" / "kit" / "geo" / "countries.json").read_text(encoding="utf-8"))))
        dest = ROOT / "history" / f"{a.source}_notams.json"
        dest.write_text(dump(doc), encoding="utf-8", newline="\n")
        print("Forum NOTAMs:", doc["counts"], "->", dest.relative_to(ROOT))
        return 0
    rec_path = Path(a.records) if a.records else ROOT / "site" / "data" / "launches.json"
    if not rec_path.exists():
        print(f"{rec_path} is missing: run `build` first, or pass --records", file=sys.stderr)
        return 2
    recs = json.loads(rec_path.read_text(encoding="utf-8"))["records"]
    held = forums.hold(forums.Archive(raw, log=print), src)
    at = fetch.now_utc()
    private = privacy.private_terms()
    doc, rows = forums.build(src, held, recs, extra, at=at, since=a.since,
                             withheld=lambda title: bool(privacy.hits(title, private)))
    name = f"{a.source}-wayback"
    out = reports.add(None, rows, name, at, forums.source_note(src))   # rebuilt whole from the raw pages each time
    (ROOT / "history" / f"{a.source}_wayback.json").write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
    dest = ROOT / reports.RECORDS_DIR / f"{name}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(dump_records(out), encoding="utf-8", newline="\n")
    print("Forums build:", doc["counts"], "->", dest.relative_to(ROOT))
    return 0


def dump(obj, compact: bool = False) -> str:
    if compact:
        return json.dumps(obj, separators=(",", ":"), ensure_ascii=False) + "\n"
    return json.dumps(obj, indent=1, ensure_ascii=False) + "\n"


def dump_records(doc: dict) -> str:
    """A record file of history/reports/ written by a forum build: one compact record a line, so a large file stays
    small and a rebuild's diff still shows which records changed."""
    head = {k: v for k, v in doc.items() if k != "reports"}
    body = json.dumps(head, indent=1, ensure_ascii=False)[:-2]
    rows = ",\n".join(json.dumps(r, separators=(",", ":"), ensure_ascii=False) for r in doc.get("reports") or [])
    return body + (',\n "reports": [\n' + rows + "\n ]\n}\n" if rows else ',\n "reports": []\n}\n')


def build_history(kml: Path, root: Path = ROOT) -> dict:
    """history/history.json is published as it is written here, so only what public.py clears goes into it:
    the Launch Sites on history/public_sites.json, without the map's notes on them."""
    history.load_terms(kml.parent / "terms.json")  # private, git-ignored: refuses without it
    doc = history.load(kml.read_bytes())
    events = [e for e in doc["events"] if e["layer"] not in EXCLUDED_LAYERS]
    events.sort(key=lambda e: e["time"] or "0000")
    hdir = root / "history"
    hdir.mkdir(exist_ok=True)
    # Reviewed notes on charted events (history.review()); the charted names stay.
    rl_path = hdir / "chart_reviews.json"
    reviews = json.loads(rl_path.read_text(encoding="utf-8")) if rl_path.exists() else {}
    history.review(events, reviews.get("reviews") or [])
    # The pad each charted line touches, before anything is measured from it.
    led_path = hdir / "ledger.json"
    if led_path.exists():
        catalog.charted_pads(events, json.loads(led_path.read_text(encoding="utf-8"))["sites"], reviews.get("pads"))
    allow = public.allowlist(hdir / "public_sites.json")
    sites, gate = public.sites(doc["sites"], allow)
    out = {"source": kml.name, "imported_from": "Launch's charted notices (Google My Maps export)",
           "excluded_layers": sorted(EXCLUDED_LAYERS), "sites_rule": public.RULE, "sites": sites, "events": events}
    pat = patterns.build(events, sites)
    errs = public.problems(out, pat, allow)
    if errs:  # nothing is written that the check would refuse
        raise SystemExit("History not written, the public check failed:\n  - " + "\n  - ".join(errs))
    (hdir / "history.json").write_text(dump(out, compact=True), encoding="utf-8", newline="\n")
    (hdir / "patterns.json").write_text(dump(pat, compact=True), encoding="utf-8", newline="\n")
    held = dict(gate["withheld"])
    if doc["withheld"]["sites"]:
        held["the note names a restricted source"] = doc["withheld"]["sites"]
    shapes: dict[str, int] = {}
    for layer, counts in doc["withheld"]["shapes"].items():
        if layer not in EXCLUDED_LAYERS:
            for what, n in counts.items():
                shapes[what] = shapes.get(what, 0) + n
    kept = {layer: n for layer, n in doc["withheld"]["ships"].items() if layer not in EXCLUDED_LAYERS}
    gone = {layer: n for layer, n in doc["withheld"]["empty_events"].items() if layer not in EXCLUDED_LAYERS}
    return {"events": len(events), "areas": sum(len(e["areas"]) for e in events), "sites": len(sites),
            "recurring": len(pat["recurring"]), "pads": len(pat["corridors"]),
            "sites_on_map": len(doc["sites"]) + doc["withheld"]["sites"], "site_kinds": gate["kinds"],
            "site_notes": gate["notes"], "sites_withheld": held, "sites_not_listed": gate["not_listed"],
            "shapes_withheld": shapes,
            "events_withheld": {"named as a ship": sum(kept.values()),
                                "no date, no notice and no shape left": sum(gone.values())}}


def build_pads(lp_file: Path, root: Path = ROOT) -> dict:
    """GCAT's launch-point table (lp.tsv, or .gz) -> history/pads.json: the launch points at the ledger's sites
    that a launch names or that are still open (pads.points_table)."""
    import gzip
    body = lp_file.read_bytes()
    body = gzip.decompress(body) if lp_file.suffix == ".gz" else body
    stamp = next((ln[len("# Updated"):].strip() for ln in body[:2000].decode("utf-8", "replace").splitlines()[1:3]
                  if ln.startswith("# Updated")), None)
    led = json.loads((root / "history" / "ledger.json").read_text(encoding="utf-8"))
    codes = {pads.clean(g.get("pad_name"))[0] for g in led["launches"]} - {""}
    points = pads.points_table(gcat.parse_tsv(body), list(led["sites"].values()), codes)
    # A name the privacy check would refuse (a place named for a person on its list) is left out; the code and
    # the position stay.
    terms = privacy.private_terms()
    points = [p if not privacy.hits(p.get("name", ""), terms) else {k: v for k, v in p.items() if k != "name"}
              for p in points]
    doc = {"version": 1, "built_from": "GCAT launch points (lp.tsv)", "gcat_updated": stamp, "citation": gcat.CITATION,
           "points": points}
    (root / "history" / "pads.json").write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
    return {"points": len(points), "codes": len({p["code"] for p in points}), "gcat_updated": stamp}


def add_early_missiles(gdir: Path, root: Path = ROOT) -> dict:
    """GCAT's missile tests from catalog.MISSILES_SINCE up to LEDGER_SINCE, added to history/ledger.json; every record
    already there stays as it is. Reads the launch, sites and orgs tables only (a missile has no catalogued payload)."""
    raw = {t: (gdir / f"{t}.tsv").read_bytes() for t in ("launch", "sites", "orgs")}
    rows = {k: gcat.parse_tsv(v) for k, v in raw.items()}
    stamp = next(ln[len("# Updated"):].strip() for ln in raw["launch"][:2000].decode("utf-8", "replace").splitlines()[1:3]
                 if ln.startswith("# Updated"))
    sites = gcat.sites_table(rows["sites"])
    found = [g for g in catalog.from_gcat_tables(rows["launch"], [], sites, gcat.orgs_table(rows["orgs"]),
                                                 gcat.vague_date(stamp)["time"] or fetch.now_utc(),
                                                 missiles_since=catalog.MISSILES_SINCE)
             if (g.get("time") or g["date"])[:10] < catalog.LEDGER_SINCE]
    path = root / "history" / "ledger.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    have = {g["id"] for g in doc["launches"]}
    new = [g for g in found if g["id"] not in have]
    doc["launches"] = sorted(doc["launches"] + new, key=lambda r: (r.get("time") or r.get("date") or "", r["id"]))
    doc["sites"] = dict(sorted({**catalog.site_table(sites, {g["site_code"] for g in new}), **doc["sites"]}.items()))
    out = {}
    for k, v in doc.items():
        out[k] = v
        if k == "since":
            out["missiles_since"] = catalog.MISSILES_SINCE
    path.write_text(dump(out, compact=True), encoding="utf-8", newline="\n")
    return {"found": len(found), "added": len(new), "launches": len(out["launches"]), "gcat_updated": stamp}


def build_backfill(gdir: Path, root: Path = ROOT) -> dict:
    """Every launch GCAT lists since catalog.LEDGER_SINCE (orbital, suborbital and missiles: programs.GCAT_KIND), and
    missile tests since catalog.MISSILES_SINCE, from GCAT's own tables -> history/ledger.json."""
    t = gcat.read_dir(gdir)
    rows = {k: gcat.parse_tsv(v) for k, v in t.items()}
    sites = gcat.sites_table(rows["sites"])
    orgs = gcat.orgs_table(rows["orgs"])
    now = fetch.now_utc()
    stamp = {k: next((ln[len("# Updated"):].strip() for ln in v[:2000].decode("utf-8", "replace").splitlines()[1:3]
                      if ln.startswith("# Updated")), None) for k, v in t.items()}
    # Each record is as of the satellite catalog's date, not today's run, so a later reading in Orbit's snapshot
    # (more payloads catalogued since) wins the merge field by field.
    as_of = min((x for x in (gcat.vague_date(stamp.get(k) or "")["time"] for k in ("launch", "satcat")) if x),
                default=now)
    launches = catalog.from_gcat_tables(rows["launch"], rows["satcat"] + rows["satcat100k"], sites, orgs, as_of,
                                        missiles_since=catalog.MISSILES_SINCE)
    # Sites: every site with a launch of any kind since the ledger starts or 2015, whichever is earlier (missile
    # ranges too, for the charted notices' tests).
    floor = min(catalog.LEDGER_SINCE, "2015")
    used = {(r.get("Launch_Site") or "").rstrip("?") for r in rows["launch"]
            if (gcat.vague_date(r.get("Launch_Date", ""))["date"] or "") >= floor} | {g["site_code"] for g in launches}
    doc = {"version": 1, "since": catalog.LEDGER_SINCE, "missiles_since": catalog.MISSILES_SINCE, "built_from": "GCAT tables " + ", ".join(gcat.TABLES),
           "gcat_updated": stamp, "citation": gcat.CITATION, "generated_at": now, "launches": launches, "closures": [],
           "sites": catalog.site_table(sites, used)}
    (root / "history" / "ledger.json").write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
    # The payload owners' names, for the History tab's owner filter (the ledger carries GCAT's codes).
    names = gcat.owner_names(orgs, (o for g in launches for o in (g.get("payloads") or {}).get("owners") or []))
    # A name the privacy check would refuse (a school or body named for a person on its list) stays a bare code.
    terms = privacy.private_terms()
    names = {c: n for c, n in names.items() if not privacy.hits(n, terms)}
    (root / "history" / "owners.json").write_text(
        dump({"version": 1, "citation": gcat.CITATION, "gcat_updated": stamp.get("orgs"), "owners": names}, compact=True),
        encoding="utf-8", newline="\n")
    return {"launches": len(launches), "sites": len(doc["sites"]), "gcat_updated": stamp.get("launch")}


def _sites_from_orbit(launches: list[dict]) -> dict:
    out = {}
    for g in launches or []:
        s, code = g.get("site") or {}, g.get("site_code")
        if code and s.get("lat") is not None:
            out[code] = {"name": catalog.P.site_name(s.get("name")) or code,
                         "gcat_name": s.get("full_name") or s.get("name"),
                         "lat": s["lat"], "lon": s["lon"], "country": s.get("country")}
    return out


def update_ledger(snap: dict, areas: list[dict], data_dir: Path, root: Path, getter=None,
                  ll2_led: dict | None = None, archive=None) -> dict:
    """Baseline (committed) + last run's ledger (Actions cache) + the published copy + this run's launches. The LL2
    ledger's launches since GCAT's newest launch go in as provisional records (catalog.flown_from_ll2), which a GCAT
    launch joins once GCAT lists it. When the release copy cannot be read, the newest dated copy is read too: one
    of the last DATED_DAYS days in release `ledger-YYYY-qN`, else the newest copy in the private archive's state lane
    (dated_copy). A failed `gh release upload --clobber` leaves the release copy missing (a 404), and that copy still
    holds what it held. The workflow uploads what is written here over the release's copy, so when the release copy is
    unreadable (anything but a 404, which is no copy yet) and neither a dated nor an archived copy can be read, the
    run stops before writing, as the NMS closure ledger and the Ascent stores do: the local copy may be older than
    the release (a restored or stale cache), and so may the published copy (a run can upload the release copy and then
    fail to deploy). The run also stops if the merged ledger lacks a launch id any copy it read holds."""
    def read(p: Path):
        try:
            return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
        except ValueError:
            return None
    base, prev = read(root / "history" / "ledger.json"), read(data_dir / "ledger.json")
    status = {"status": "ok", "fetched_at": snap["generated_at"]}
    published = None
    try:
        body, _ = fetch.fetch("launch-ledger", LIVE_LEDGER, data_dir / "raw", "json", getter=getter)
        published = json.loads(body)
    except Exception as exc:  # the published copy is a safety net; the cache and the baseline still hold
        status = {"status": "failed", "error": f"{type(exc).__name__}: {exc}"[:200], "failed_at": snap["generated_at"]}
    released, rel_exc = release_copy(RELEASE_COPY["ledger"], data_dir, getter)   # the durable copy
    dated, dated_day, dated_exc = None, None, None
    if released is None:
        dated, dated_day, dated_exc = dated_copy("launch-ledger", snap["generated_at"], data_dir, getter,
                                                 _archive_for(archive, getter))
    if released is None and dated is None and rel_exc is not None and getattr(rel_exc, "code", None) != 404:
        why = f"; the dated copies: {_err(dated_exc)}" if dated_exc else ""
        raise RuntimeError(f"launch ledger: the release copy is unreadable ({type(rel_exc).__name__}: {rel_exc}) and "
                           f"no dated copy of the last {DATED_DAYS} days nor an archived copy can be read{why}; not "
                           "writing a ledger that could be smaller than the release's") from rel_exc
    orb = snap.get("orbit") or {}
    now = snap["generated_at"]
    gcat_now = catalog.from_orbit(orb.get("launches") or [], now)
    gcat_last = max((r.get("date") or "" for lg in (base, prev, published, {"launches": gcat_now}) if lg
                     for r in lg.get("launches") or [] if r.get("source") == "gcat"), default="")
    since_gcat = ll2ledger.after(ll2_led, gcat_last) if ll2_led and gcat_last else []
    fresh = {"launches": gcat_now + catalog.flown_from_ll2(ll2_upcoming(snap), now)
             + catalog.flown_from_ll2(since_gcat, now),
             "closures": catalog.closures_from_matches(snap.get("matches") or [], areas, now),
             "sites": _sites_from_orbit(orb.get("launches") or [])}
    read_ids = {r["id"] for lg in (base, prev, published, released, dated) if lg for r in lg.get("launches") or []}
    before = len(read_ids)
    led = catalog.merge(base, published, released, dated, prev, fresh)
    led["generated_at"] = now
    lost = read_ids - {r["id"] for r in led["launches"]}
    if lost:
        raise RuntimeError(f"launch ledger: the merged ledger lacks {len(lost)} launch id(s) a copy it read holds "
                           f"(first: {sorted(lost)[0]}); not writing it")
    (data_dir / "ledger.json").write_text(dump(led, compact=True), encoding="utf-8", newline="\n")
    status.update({"records": len(led["launches"]), "added": len(led["launches"]) - before,
                   "base": len((base or {}).get("launches") or []), "cache": prev is not None,
                   "published": published is not None, "release": released is not None, "dated": dated_day,
                   "gcat_last": gcat_last or None,
                   "ll2_since_gcat": len(since_gcat)})
    return status


def _read_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    except ValueError:
        return None


def load_store(name: str, data_dir: Path, getter=None, must: bool = True) -> tuple[dict | None, dict | None]:
    """(local copy, release copy) of one of the Ascent stores. The release copy is the durable one. With no local
    copy and the release unreadable (anything but a 404, which is a first run) a `must` store stops the run, so a
    smaller store is never written over the release's."""
    local = _read_json(data_dir / name)
    try:
        body = release_get(_ledger_tag(), name, data_dir, getter)
        return local, json.loads(body)
    except Exception as exc:  # noqa: BLE001
        if must and local is None and getattr(exc, "code", None) != 404:
            raise RuntimeError(f"{name}: no local copy and the release copy is unreadable "
                               f"({type(exc).__name__}: {exc}); not writing a smaller store") from exc
        return local, None


def release_copy(name: str, data_dir: Path, getter=None) -> tuple[dict | None, Exception | None]:
    """(the release copy of `name`, or None; the error when it could not be read). A 404 is no copy yet (see
    release_get: an unconfirmed 404 comes back as ReleaseUnreadable)."""
    try:
        body = release_get(_ledger_tag(), name, data_dir, getter)
        doc = fetch.published_json(body)
        return doc, None
    except Exception as exc:  # noqa: BLE001
        return None, exc


def dated_copy(stem: str, now_iso: str, data_dir: Path, getter=None, archive=None):
    """(the newest readable dated copy `<stem>-YYYY-MM-DD.json` of the last DATED_DAYS days in release
    `ledger-YYYY-qN`, or None; its day, or `archive <stamp>`; the first error that was not a confirmed absence, or
    None). With no dated copy readable, `archive(name)` (archive_state_file, when given) is asked for the newest copy
    of ARCHIVE_STATE[stem] in the private archive's state lane: the workflow stopped uploading dated copies on 3 Dec
    2026, so within DATED_DAYS days the archive is where the last runs' copies are."""
    try:
        day0 = datetime.fromisoformat(str(now_iso).replace("Z", "+00:00")).date()
    except ValueError:
        day0 = datetime.now(timezone.utc).date()
    err = None
    for i in range(DATED_DAYS):
        d = day0 - timedelta(days=i)
        try:
            body = release_get(f"ledger-{d.year}-q{(d.month - 1) // 3 + 1}", f"{stem}-{d.isoformat()}.json",
                               data_dir, getter, "launch-release-dated")
            return fetch.published_json(body), d.isoformat(), None
        except Exception as exc:  # noqa: BLE001
            if err is None and getattr(exc, "code", None) != 404:
                err = exc
    if archive is not None:
        try:
            doc, stamp = archive(ARCHIVE_STATE[stem])
            if doc is not None:
                return doc, f"archive {stamp}", None
        except Exception as exc:  # noqa: BLE001  an unreadable archive is one more unreadable copy
            if err is None:
                err = exc
    return None, None, err


def _gh_runner(token: str):
    """A tic_archive.GhStore runner that gives gh the archive token, only for that call: the job's own GH_TOKEN
    (github.token, which lists this repository's releases) stays as it is for every other read."""
    import tic_archive as ta
    env = {**os.environ, "GH_TOKEN": token}

    def run(args: list[str]) -> str:
        try:
            r = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                               env=env, timeout=120)
        except subprocess.TimeoutExpired as exc:
            raise ta.ArchiveError(f"gh {args[0]} timed out") from exc
        if r.returncode != 0:
            raise ta.ArchiveError(f"gh {args[0]} {args[1] if len(args) > 1 else ''} failed: {r.stderr.strip()[:400]}")
        return r.stdout
    return run


def archive_state_file(name: str, store=None) -> tuple[dict | None, str | None]:
    """(data/<name> in the newest snapshot of the private archive's state lane, or None when that snapshot lacks it;
    the snapshot's stamp, or None when the lane has none). Only that one file is downloaded, and its sha256 is checked
    against the snapshot's list. Raises when the archive cannot be read, or, with no `store`, when ARCHIVE_TOKEN (the
    workflow's name for secret TIC_ARCHIVE_TOKEN in the collect step) is not set."""
    sys.path.append(str(Path(__file__).resolve().parent))   # after ROOT: this file must not shadow the package
    import hashlib
    import tic_archive as ta
    if store is None:
        token = os.environ.get("ARCHIVE_TOKEN")
        if not token:
            raise RuntimeError("ARCHIVE_TOKEN is not set, so the private archive cannot be read")
        store = ta.GhStore(runner=_gh_runner(token))
    with tempfile.TemporaryDirectory(prefix="launch-archive-") as td:
        work = Path(td)
        doc = ta.Archive(store, ARCHIVE_PROGRAM, "state").latest(work)
        if doc is None:
            return None, None
        f = next((f for f in doc["files"] if f["path"] == name), None)
        if f is None:
            return None, doc["stamp"]
        with tarfile.open(store.download(f["release"], f["asset"], work), "r:gz") as tar:
            data = tar.extractfile(f["member"]).read()
        if hashlib.sha256(data).hexdigest() != f["sha256"]:
            raise RuntimeError(f"archive {doc['stamp']}: sha256 mismatch for {name}")
        return json.loads(data), doc["stamp"]


def _archive_for(archive, getter):
    """The archive reader for dated_copy: the one given, else archive_state_file for a live run (no getter). A test
    that passes a getter and no reader reads no archive, which counts as an archive that cannot be read."""
    if archive is not None:
        return archive
    return archive_state_file if getter is None else None


def _write(p: Path, doc) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")


def _err(exc: Exception) -> str:
    return f"{type(exc).__name__}: {exc}"[:300]


def ll2_upcoming(snap: dict) -> list[dict]:
    """Launch's own scheduled launches that Launch Library 2 lists, in the shape Orbit's `upcoming` lane had, for
    live.match, the ledger and the site index. `id` is the LL2 uuid, as it was in Orbit's
    copy, so match ids and ledger ids do not change. A record held only by a closure notice has no LL2 ref and is
    left out: it came from the areas, so matching it against them would be circular. So is a record LL2 has stopped
    listing (`listed_by`), whose LL2 fields are no longer shown."""
    out = []
    for r in (snap.get("schedule") or {}).get("records") or []:
        ref = (r.get("refs") or {}).get("ll2")
        if ref and "ll2" in r.get("listed_by", ["ll2"]):
            out.append({**{k: r.get(k) for k in schedule.FIELDS}, "id": ref,
                        "ll2_url": (r.get("links") or {}).get("ll2"), "last_updated": r.get("updated")})
    return out


def recent_flown(ll2_led: dict | None, now: datetime, days: int = unlisted.HORIZON_DAYS + 2) -> list[dict]:
    """The LL2 ledger's flown launches of the last `days` days, for unlisted.closures: a notice with a window one of
    them flew in is that launch's, not a closure with no listing."""
    since = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    until = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    return [r for r in (ll2_led or {}).get("launches") or []
            if r.get("status") in catalog.LL2_FLOWN and since <= (r.get("net") or "") <= until]


def update_schedule(snap: dict, data_dir: Path, now: datetime, getter=None) -> dict:
    """The multi-source upcoming store (launch/schedule.py): this run's LL2 read, when the schedule lane read it,
    applied to the store; the live view and each record's headlines go into the snapshot."""
    local, rel = load_store(STORE["upcoming"], data_dir, getter)
    store = schedule.union(rel, local)
    sch, lane = snap.get("schedule") or {}, snap["lanes"].get("schedule") or {}
    if lane.get("status") == "ok" and isinstance(sch.get("rows"), list):
        rep = schedule.ingest(store, "ll2", sch["rows"], sch["read_at"], link_key="ll2_url")
        lane["ingest"] = {k: len(v) if isinstance(v, (list, dict)) else v for k, v in rep.items()}
    update_rll(snap, store)
    _write(data_dir / STORE["upcoming"], store)
    _schedule_view(snap, store, now)
    return store


def update_rll(snap: dict, store: dict) -> None:
    """RocketLaunch.Live's next five (launch/rll.py) into the upcoming store, when its lane read them this run, then
    each RocketLaunch.Live record joined to the Launch Library 2 record that is the same launch. Never fails the run."""
    got, lane = snap.get("rll") or {}, snap["lanes"].get("rll") or {}
    if lane.get("status") != "ok" or not isinstance(got.get("rows"), list):
        return
    try:
        rows = [dict(x) for x in got["rows"]]
        rll.place(rows, store)
        rep = schedule.ingest(store, rll.SOURCE, rows, got["read_at"], link_key="rll_url")
        joined = [schedule.join(store, b, a, got["read_at"], "RocketLaunch.Live and Launch Library 2: same place, "
                                f"NETs within {rll.JOIN_HOURS:g} h, vehicles do not differ")["id"]
                  for a, b in rll.pairs(store)]
    except Exception as exc:  # noqa: BLE001
        lane["ingest"] = {"status": "failed", "error": _err(exc)}
        return
    lane["ingest"] = {**{k: len(v) if isinstance(v, (list, dict)) else v for k, v in rep.items()},
                      "joined": len(joined)}


def _schedule_view(snap: dict, store: dict, now: datetime) -> None:
    records = schedule.active(store, now)
    heads = news.for_records(snap.get("news") or {}, records)
    for r in records:
        r["news"] = heads.get(r["id"], [])
    snap["schedule"] = {"read_at": (store.get("reads") or {}).get("ll2"), "attribution": schedule.ATTRIBUTION,
                        "reads": dict(store.get("reads") or {}),
                        "credits": {"ll2": schedule.ATTRIBUTION, rll.SOURCE: rll.CREDIT},
                        "held": len(store["records"]), "records": records}


def update_closure_records(snap: dict, store: dict, sites: dict, data_dir: Path, now: datetime) -> None:
    """Ascent step 1b: this run's closures with no listing as `closure` records in the upcoming store, joined to a
    listed launch once one is listed in the window (launch/unlisted.py apply()). Never fails the run."""
    lane = snap["lanes"].setdefault("schedule", {})
    try:
        rep = unlisted.apply(store, snap.get("unlisted") or [], sites, now.strftime("%Y-%m-%dT%H:%M:%SZ"))
    except Exception as exc:  # noqa: BLE001
        lane["closure_records"] = {"status": "failed", "error": _err(exc)}
        return
    lane["closure_records"] = {k: len(v) if isinstance(v, (list, dict)) else v for k, v in rep.items()}
    _write(data_dir / STORE["upcoming"], store)
    _schedule_view(snap, store, now)


def update_ll2_ledger(data_dir: Path, getter=None) -> tuple[dict | None, dict | None, dict]:
    """One verify-and-extend pull of the LL2 ledger (launch/ll2ledger.py): one request and at most one by-id
    lookup. Begun from Orbit's frozen ledger only when Launch holds none; otherwise Orbit's copy is not read. A failed
    pull changes nothing and is not retried. Returns (ledger, Orbit's ledger when it was read, lane status)."""
    import copy
    import urllib.error
    get = getter or fetch.get
    raw = data_dir / "raw"
    local, rel = load_store(STORE["ll2"], data_dir, getter)
    led = ll2ledger.union(rel, local)
    status = {"status": "ok", "from_release": rel is not None, "local": local is not None}
    orbit_doc, orbit_sha = None, None
    if led is None:
        try:  # only the seed needs it: Orbit's ledger is frozen and the side-by-side check has ended
            body, rec = fetch.fetch("orbit-ledger", ll2ledger.ORBIT_LEDGER, raw, "json", getter=getter, gz=True)
            orbit_doc, orbit_sha = json.loads(body), rec["sha256"]
        except Exception as exc:  # noqa: BLE001
            status["orbit_ledger_error"] = _err(exc)
        if orbit_doc is None:
            status.update({"status": "failed", "error": "no ledger held and Orbit's unreadable: not starting over "
                                                          "from 1 Jan 2024; the next run tries again"})
            return None, None, status
        led = ll2ledger.seed(orbit_doc, orbit_sha, fetch.now_utc())
        status["seeded"] = led["seeded_from"]

    def lookup(launch_id):
        try:
            return get(ll2ledger.id_url(launch_id), 120)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            raise

    work = copy.deepcopy(led)
    try:
        body, _ = fetch.fetch("ll2-previous", ll2ledger.next_url(work), raw, "json", getter=get, gz=True)
        status["check"] = ll2ledger.step(work, body, fetch.now_utc(), lookup)
        led = work
    except Exception as exc:  # noqa: BLE001  a 429 included: nothing changes, the next run tries again
        status.update({"status": "failed", "error": "Launch Library 2 pull: " + _err(exc) + "; ledger unchanged"})
    _write(data_dir / STORE["ll2"], led)
    status["summary"] = ll2ledger.summary(led)
    return led, orbit_doc, status


def update_compare(snap: dict, store: dict, led: dict | None, orbit_doc: dict | None, data_dir: Path,
                   getter=None) -> dict:
    """One row of the side-by-side check with Orbit (launch/compare.py), kept with the earlier rows."""
    orb = snap.get("orbit") or {}
    if not orb.get("upcoming_read_at"):
        # Orbit retired its schedule lanes (Ascent step 4); the check passed on 21 Nov 2026 and was accepted on 24 Nov.
        # The stored runs stay in the release as they are.
        return {"status": "ended", "note": "Orbit no longer publishes a schedule; the side-by-side check has ended"}
    local, rel = load_store(STORE["compare"], data_dir, getter, must=False)
    doc = compare.union(rel, local)
    mine = [{**(r["by_source"]["ll2"].get("fields") or {}), "id": r["refs"]["ll2"],
             "last_updated": r["by_source"]["ll2"].get("last_updated")}
            for r in store.get("records") or [] if (r.get("refs") or {}).get("ll2")
            and (r.get("by_source") or {}).get("ll2", {}).get("listed")]
    up = compare.upcoming(orb.get("upcoming") or [], orb.get("upcoming_read_at"), mine,
                          (store.get("reads") or {}).get("ll2"))
    row = compare.row(snap["generated_at"], up, compare.ledger(orbit_doc, led))
    doc = compare.union(doc, {"runs": [row]})
    _write(data_dir / STORE["compare"], doc)
    return {"status": "ok", "verdict": row["verdict"], "runs": len(doc["runs"]), "started_at": doc["started_at"]}


def update_nms_ledger(snap: dict, data_dir: Path, getter=None, archive=None, root: Path | None = None) -> dict:
    """Every NMS closure notice ever kept (launch/nms.py ledger()): the cache's copy, the published copy, the release
    copy and this run's notices (only when the nms lane succeeded), a union. When the release copy cannot be read, the
    newest dated or archived copy is read too (dated_copy). With no cached copy and every other copy unreadable
    (anything but a 404, which is a first run), the run stops: publishing now would publish less than the site
    holds, and a later run tries again."""
    path = data_dir / "nms-closures.json"
    try:
        prev = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    except ValueError:
        prev = None
    published, status, pub_exc = None, {"status": "ok"}, None
    try:
        body, _ = fetch.fetch("launch-nms-closures", nms.LEDGER_URL, data_dir / "raw", "json", getter=getter)
        published = fetch.published_json(body)   # Pages' 200 HTML fallback for an undeployed path = not published
    except Exception as exc:  # noqa: BLE001
        pub_exc = exc
    released, rel_exc = release_copy(RELEASE_COPY["closures"], data_dir, getter)   # the durable copy (ideas#222)
    dated, dated_day = None, None
    if released is None:
        dated, dated_day, _ = dated_copy("nms-closures", snap["generated_at"], data_dir, getter,
                                         _archive_for(archive, getter))
    unreadable = [e for e in (pub_exc, rel_exc) if e is not None and getattr(e, "code", None) != 404]
    if prev is None and published is None and released is None and dated is None and unreadable:
        e = unreadable[0]
        raise RuntimeError(f"NMS closure ledger: no cached copy, and neither the published nor the release copy "
                           f"is readable ({type(e).__name__}: {e}); not publishing a smaller ledger") from e
    if pub_exc is not None:
        status = {"status": "ok" if getattr(pub_exc, "code", None) == 404 or released is not None else "failed",
                  "error": f"{type(pub_exc).__name__}: {pub_exc}"[:200]}
    # This run's notices, or the copy a failed lane carries from its last good read, stamped with the time they
    # were read (the lane's fetched_at), so the closures Launch read itself before Cordon's first bulk stay too.
    lane = (snap.get("lanes") or {}).get("nms") or {}
    fresh = [n for k in ("notices", "routes", "reports") for n in (snap.get("nms") or {}).get(k) or []]
    seen_at = lane.get("fetched_at") or snap["generated_at"]
    # The route notices of Cordon's NMS archive from 19 Nov 2026, before the lane kept them (ideas#1019).
    bf_path = root / "history" / "nms_backfill.json" if root else None
    backfill = json.loads(bf_path.read_text(encoding="utf-8")) if bf_path and bf_path.exists() else None
    before = len({nms.ledger_key(e) for d in (prev, published, released, dated) if d for e in d.get("notices") or []})
    led = nms.ledger([backfill, published, released, dated, prev], fresh, seen_at)
    led["generated_at"] = snap["generated_at"]
    # Cancelled, replaced and early-gone notices, marked on the records; nothing is removed (ideas#1023).
    cpath = root / nms.CANCELS_FILE if root else None
    cancels = (json.loads(cpath.read_text(encoding="utf-8")).get("cancels") if cpath and cpath.exists() else None)
    cancels = (cancels or []) + ((snap.get("nms") or {}).get("cancels") or [])   # the live lane's, from 17 Dec 2026
    read_ok = lane.get("status") == "ok" and not lane.get("from_previous")
    marks = nms.mark_left(led, fresh if read_ok else None, seen_at, (snap.get("nms") or {}).get("pulled_to"), cancels)
    path.write_text(dump(led, compact=True), encoding="utf-8", newline="\n")
    status.update({"records": led["n"], "added": led["n"] - before, "cache": prev is not None,
                   "published": published is not None, "release": released is not None, "dated": dated_day,
                   "marks": marks})
    return status


def update_notice_events(data_dir: Path) -> dict:
    """Cancelled and early-gone NMS notices of launches as the change log's events file,
    data/changelog-events/nms-notices.json (launch/nms.py left_events), from the two ledgers this run wrote."""
    def read(name):
        p = data_dir / name
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    doc = nms.left_events(read("nms-closures.json"), read("ledger.json"))
    (data_dir / "changelog-events").mkdir(parents=True, exist_ok=True)
    (data_dir / "changelog-events" / nms.EVENTS_FILE).write_text(dump(doc, compact=True), encoding="utf-8",
                                                                 newline="\n")
    kinds: dict = {}
    for e in doc["events"]:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    return {"status": "ok", "events": len(doc["events"]), **kinds}


def update_filing(snap: dict, data_dir: Path, root: Path, ll2_led: dict | None) -> dict:
    """How late each state files (launch/filinglag.py), from the NMS ledger this run wrote, Joey0609's notices with an
    issue time and the LL2 ledger: data/filing-lag.json in full, its table and pending launches in the snapshot."""
    def read(p: Path):
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    nms_doc = read(data_dir / "nms-closures.json")
    if ll2_led is None:
        ll2_led = read(data_dir / STORE["ll2"])
    doc = filinglag.build(nms_doc, None, read(root / "history" / "joey.json"), ll2_led,
                          (snap.get("schedule") or {}).get("records") or [], datetime.now(timezone.utc))
    (data_dir / "filing-lag.json").write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
    snap["filing_lag"] = {k: doc[k] for k in ("about", "counts", "table", "pending")}
    return {"status": "ok", **doc["counts"], "rows": len(doc["table"]), "pending": len(doc["pending"])}


def update_reports(snap: dict, data_dir: Path, root: Path = ROOT, getter=None) -> dict:
    """The graded report log (launch/reports.py), kept for good: the published copy, the release copy and this run's
    reports (the news lane's articles when it read this run, and the forum thread titles in history/nsf_links.json), a
    union. It is not cached, like the NMS closure ledger. When neither copy can be read (anything but a 404, which is
    a first run), nothing is written, so this run publishes and uploads no smaller log; the run goes on."""
    path = data_dir / "reports.json"
    published, pub_exc = None, None
    try:
        body, _ = fetch.fetch("launch-reports", reports.LOG_URL, data_dir / "raw", "json", getter=getter)
        published = fetch.published_json(body)
        # Since the split (reports.split) the published data/reports.json holds the recent years and lists every
        # year's file: the published copy is all of them. One part that cannot be read makes the copy unreadable,
        # 404 included, since the index says it is there.
        paths = reports.part_paths(published)
        if paths:
            parts = []
            for p in paths:
                pbody, _ = fetch.fetch("launch-reports-" + Path(p).stem, SITE_ROOT + p, data_dir / "raw", "json",
                                       getter=getter)
                parts.append(fetch.published_json(pbody))
            published = reports.joined(published, parts)
    except Exception as exc:  # noqa: BLE001
        if published is not None:   # the index was read and a part was not
            exc = RuntimeError(f"a part of the published report log is unreadable ({type(exc).__name__}: {exc})")
        published, pub_exc = None, exc
    released, rel_exc = release_copy(RELEASE_COPY["reports"], data_dir, getter)
    unreadable = [e for e in (pub_exc, rel_exc) if e is not None and getattr(e, "code", None) != 404]
    if published is None and released is None and unreadable:
        if path.exists():
            path.unlink()   # a copy from an earlier step of this checkout must not go out in its place
        e = unreadable[0]
        return {"status": "held", "error": f"{type(e).__name__}: {e}"[:200],
                "note": "neither the published nor the release copy is readable; no smaller log is written"}
    lane = (snap.get("lanes") or {}).get("news") or {}
    fresh = []
    if lane.get("status") == "ok" and not lane.get("from_previous"):
        news_doc = snap.get("news") or {}
        fresh += reports.from_news(news_doc, news_doc.get("read_at") or lane.get("fetched_at") or snap["generated_at"])
    fresh += [reports.normalize(r, "faa-plan") for r in (snap.get("faa_plan") or {}).get("records") or []]
    nsf_path = root / "history" / "nsf_links.json"
    if nsf_path.exists():
        fresh += reports.from_nsf(json.loads(nsf_path.read_text(encoding="utf-8")))
    filed, refused = reports.from_files(root / reports.RECORDS_DIR)   # research runs' records (reports add)
    fresh += filed
    before = len({r.get("id") for d in (published, released) if d for r in d.get("reports") or []})
    doc = reports.log([published, released], fresh, snap["generated_at"])
    path.write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
    return {"status": "ok", "records": doc["n"], "added": doc["n"] - before, "by_grade": doc["by_grade"],
            "published": published is not None, "release": released is not None, "filed": len(filed),
            **({"refused": refused[:10]} if refused else {})}


def reports_add(src: Path, name: str, note: str | None = None, root: Path = ROOT) -> dict:
    """Add a research run's report records to history/reports/<name>.json (launch/reports.py, `reports/2`). `src`
    is a JSON list of records or {"reports": [...], "source_note": "..."}. Every record is checked first; one
    problem refuses the whole file and nothing is written."""
    if not name or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in name):
        raise ValueError("--name is lower-case letters, digits and hyphens")
    doc = json.loads(Path(src).read_text(encoding="utf-8"))
    rows = doc.get("reports") if isinstance(doc, dict) else doc
    if not isinstance(rows, list):
        raise ValueError("the file holds a list of records, or an object with a `reports` list")
    dest = root / reports.RECORDS_DIR / f"{name}.json"
    old = json.loads(dest.read_text(encoding="utf-8")) if dest.exists() else None
    reg = root / reports.WATCHERS_FILE
    bad = reports.watcher_problems(rows, json.loads(reg.read_text(encoding="utf-8")) if reg.exists() else None)
    if bad:
        raise ValueError("records refused:\n  " + "\n  ".join(bad))
    out = reports.add(old, rows, name, fetch.now_utc(),
                      note or (doc.get("source_note") if isinstance(doc, dict) else None))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(dump(out), encoding="utf-8", newline="\n")
    return {"file": str(dest.relative_to(root)).replace("\\", "/"), "records": out["n"],
            "added": out["n"] - len((old or {}).get("reports") or []), "read": len(rows)}


def run_social(source: str, ties: list[str], first: str | None = None, last: str | None = None,
               urls: list[str] | None = None, getter=None, pause: float = 1.0, raw_dir: Path | None = None) -> dict:
    """One hand-run reader of launch/social.py -> {"source_note", "reports"} for `reports add`. By hand; collect has its own FAA
    lane (_lane_faa_plan). `faa` reads one advisory list a day from `first` to `last` and each operations plan on it, a request
    a second; `spacex`, `rocketlab`, `casc`, `cnsa` and `isro` make one request; `when` makes none."""
    import time
    if source == "when":
        return {"source_note": "post times read from the ids in the links; no request made",
                "posts": [{"url": u, **(social.post_time(u) or {"posted_utc": None})} for u in urls or []]}
    tie = social.parse_ties(ties)
    raw = raw_dir if raw_dir is not None else ROOT / "data" / "raw"
    if source == "spacex":
        body, rec = fetch.fetch("spacex-upcoming", social.SPACEX_UPCOMING, raw, "json", getter=getter)
        return {"source_note": "SpaceX's upcoming-launch list, read once; times are local to the launch site",
                "reports": social.spacex_records(social.spacex_upcoming(body), tie, rec["fetched_at"])}
    if source == "rocketlab":
        body, _ = fetch.fetch("rocketlab-news", social.ROCKETLAB_NEWS, raw, "html", getter=getter)
        return {"source_note": "Rocket Lab's news list, read once; the page gives a day for each item",
                "reports": social.rocketlab_records(social.rocketlab_news(body), tie)}
    if source in social.AGENCIES:
        url = {"casc": social.CASC_NEWS, "cnsa": social.CNSA_NEWS, "isro": social.ISRO_PRESS}[source]
        body, rec = fetch.fetch(f"{source}-news", url, raw, "html", getter=getter)
        items = {"casc": lambda b: social.casc_news(b, rec["fetched_at"]), "cnsa": social.cnsa_news,
                 "isro": social.isro_press}[source](body)
        short = social.AGENCIES[source][4]
        return {"source_note": f"{short}'s news list, read once ({len(items)} items); each item carries the "
                               "publisher's own calendar day, not a UTC day",
                "reports": social.agency_records(source, items, tie)}
    day, end, plans = datetime.strptime(first, "%Y-%m-%d"), datetime.strptime(last or first, "%Y-%m-%d"), []
    while day <= end:
        body, _ = fetch.fetch("faa-atcscc-list", social.FAA_LIST.format(day=day.strftime("%Y-%m-%d")), raw, "html",
                              getter=getter)
        for plan in social.faa_plan_list(body):
            time.sleep(pause)
            page, _ = fetch.fetch("faa-atcscc-plan", plan["url"], raw, "html", getter=getter)
            plans.append({**plan, "launches": social.faa_launches(page)})
        day += timedelta(days=1)
    return {"source_note": f"FAA Command Center operations plan advisories sent {first} to {last or first} (UTC): "
                           f"{len(plans)} plans read; one record for each change of a tied launch's line",
            "reports": social.faa_records(plans, tie)}


def bluesky_pages(actor: str, since: str, cache: Path, getter=None, pause: float = 2.0, sleep=None) -> list[dict]:
    """The rows of one account's Bluesky author feed back to `since` (UTC), at most social.BSKY_PAGES pages. Each
    answer is kept in `cache` under its link and the day it was read, so a page is asked for once a day; a request
    waits `pause` seconds after the one before."""
    import time
    from urllib.parse import quote
    sleep = sleep or time.sleep
    cache.mkdir(parents=True, exist_ok=True)
    rows, cursor, day = [], None, fetch.now_utc()[:10]
    for _ in range(social.BSKY_PAGES):
        url = social.BSKY_FEED.format(actor=quote(actor)) + (f"&cursor={quote(cursor)}" if cursor else "")
        f = cache / (hashlib.sha256(f"{url}|{day}".encode()).hexdigest()[:16] + ".json")
        if f.exists():
            body = f.read_bytes()
        else:
            sleep(pause)
            body = (getter or fetch.get)(url, 60)
            f.write_bytes(body)
        page, cursor = social.bluesky_feed(body)
        rows += page
        if not cursor or not page or min(r["created_utc"] or "9" for r in page) < since:
            break
    return rows


def run_bsky(picks_file: Path, cache: Path | None = None, getter=None, pause: float = 2.0, sleep=None) -> dict:
    """Records for the picked Bluesky posts in `picks_file` ({"accounts": {key: {did, publisher, author_kind,
    watcher}}, "picks": [{acct, rkey, ll2, claim, title, extract}]}): each picked account's feed is read back to a
    day before its oldest pick. Never called by collect."""
    doc = json.loads(Path(picks_file).read_text(encoding="utf-8"))
    accounts, picks = doc.get("accounts") or {}, doc.get("picks") or []
    cache = cache or ROOT / "data" / "raw" / "bluesky"
    rows = []
    for key in sorted({p.get("acct") for p in picks if p.get("acct") in accounts}):
        oldest = min(social.bluesky_time(p["rkey"]) or "9" for p in picks if p.get("acct") == key)
        since = (datetime.strptime(oldest, social.FMT) - timedelta(days=1)).strftime(social.FMT) if oldest < "9" else ""
        rows += bluesky_pages(accounts[key]["did"], since, cache, getter, pause, sleep)
    return {"source_note": ("Bluesky posts picked by hand from known watchers' author feeds (public.api.bsky.app, "
                            "read without an account); each dated by the post's own time; descriptions in Launch's "
                            "words, no post text"),
            "reports": social.bluesky_records(rows, picks, accounts)}


def update_planes(snap: dict, data_dir: Path, root: Path, tim: dict, getter=None
                  ) -> tuple[list[dict], dict[str, dict], dict]:
    """(the plane each place-matched window points at, why each other scheduled launch has none, the lane's status;
    launch/nodetime.py). The first-set store (data/node-sets.json)
    is the cache's copy, the published copy and this run's sets from Orbit's snapshot, a union; when the published
    copy cannot be read (anything but a 404) and there is no cached copy, nothing is written, so no smaller store is
    published. Orbit's active satellites (/data/sats.json) are read for the count of satellites in each plane; if they
    cannot be read, the rows go without it. Never fails the run."""
    try:
        path = data_dir / "node-sets.json"
        try:
            prev = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        except ValueError:
            prev = None
        published, pub_exc = None, None
        try:
            body, _ = fetch.fetch("launch-node-sets", SITE_DATA + "node-sets.json", data_dir / "raw", "json",
                                  getter=getter)
            published = fetch.published_json(body)
        except Exception as exc:  # noqa: BLE001
            pub_exc = exc
        fresh = (snap.get("orbit") or {}).get("first_sets") or []
        store = nodetime.merge_sets([published, prev], fresh, snap["generated_at"])
        held = prev is None and published is None and pub_exc is not None and getattr(pub_exc, "code", None) != 404
        if not held:
            path.write_text(dump(store, compact=True), encoding="utf-8", newline="\n")
        sats, sats_note = None, None
        try:
            body, _ = fetch.fetch("orbit-sats", nodetime.ORBIT_SATS, None, "json", getter=getter)
            sats = json.loads(body)
        except Exception as exc:  # noqa: BLE001
            sats_note = _err(exc)
        cal_path = root / "history" / "node_cal.json"
        cal_doc = json.loads(cal_path.read_text(encoding="utf-8")) if cal_path.exists() else {}
        base = cal_doc.get("samples") or []
        pads_path = root / "history" / "pads.json"
        pad_points = json.loads(pads_path.read_text(encoding="utf-8"))["points"] if pads_path.exists() else []
        sites = {s["site"]: s["pad"] for s in base}
        sites.update({n: f["pad"] for n, f in (tim or {}).items() if n not in sites})
        samples = nodetime.combine(base, nodetime.store_samples(store, pad_points, sites))
        table = nodetime.calibrate(samples)
        bt = nodetime.backtest(samples, tim)
        rows = nodetime.planes(snap.get("matches") or [], ll2_upcoming(snap), tim, table, sats, bt["by_site"], samples)
        unread = nodetime.unread(snap.get("matches") or [], ll2_upcoming(snap), tim, table, samples, rows)
        _write(data_dir / "node-cal.json", {"generated_at": snap["generated_at"], "rule": " ".join(nodetime.__doc__.split()),
                                            "table": table, "backtest": bt, "samples": samples})
        est = update_estsets(rows, ll2_upcoming(snap), cal_doc.get("altitudes") or {}, data_dir, snap["generated_at"],
                             getter)
        return rows, unread, {"status": "ok" if not held else "held", "first_sets": store["n"], "samples": len(samples),
                      "estsets": est,
                      "usable_keys": sum(1 for v in table.values() if v["usable"]), "planes": len(rows),
                      **({"sats": sats_note} if sats_note else {}),
                      **({"note": "published store unreadable and no cached copy: not written"} if held else {})}
    except Exception as exc:  # noqa: BLE001
        return [], {}, {"status": "failed", "error": _err(exc)}


def update_estsets(rows: list[dict], upcoming: list[dict], altitudes: dict, data_dir: Path, now: str,
                   getter=None) -> dict:
    """Estimated element sets (launch/estset.py), labelled Estimate, for each plane row: data/estsets.json is the
    published copy, the cache's and this run's, a union in which the first estimate for a launch stands. Held, as the
    first-set store is, when the published copy cannot be read and there is no cached copy. Scored and withdrawn at
    build, against the History list's first catalogued sets. Never in the feed or the snapshot."""
    ups = {u.get("id"): u for u in upcoming or []}
    fresh = [e for e in (estset.estimate(p, ups[p["launch"]], altitudes) for p in rows
                         if ups.get(p["launch"], {}).get("lat") is not None) if e]
    path = data_dir / "estsets.json"
    try:
        prev = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    except ValueError:
        prev = None
    published, pub_exc = None, None
    try:
        body, _ = fetch.fetch("launch-estsets", SITE_DATA + "estsets.json", data_dir / "raw", "json", getter=getter)
        published = fetch.published_json(body)
    except Exception as exc:  # noqa: BLE001
        pub_exc = exc
    if prev is None and published is None and pub_exc is not None and getattr(pub_exc, "code", None) != 404:
        return {"status": "held", "fresh": len(fresh)}
    doc = estset.ledger([published, prev], fresh, {}, now)
    path.write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
    return {"status": "ok", "fresh": len(fresh), **estset.summary(doc)}


def update_predictions(snap: dict, data_dir: Path, getter=None) -> dict:
    """The prediction record (launch/predictions.py) as earlier runs left it: the published copy and the cache's, a
    union in which a frozen launch stands. The build adds this run's readings, since they come from the History list it
    makes. Held, and then the build stops, when the published copy cannot be read (anything but not published) and
    there is no cached copy: a record once frozen is never published smaller."""
    path = data_dir / "predictions.json"
    try:
        prev = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    except ValueError:
        prev = None
    published, exc = None, None
    try:
        body, _ = fetch.fetch("launch-predictions", SITE_DATA + "predictions.json", data_dir / "raw", "json",
                              getter=getter)
        published = fetch.published_json(body)
    except Exception as e:  # noqa: BLE001
        exc = e
    if prev is None and published is None and exc is not None and getattr(exc, "code", None) != 404:
        return {"status": "held", "error": _err(exc)}
    doc = predictions.update([published, prev], [], {}, snap["generated_at"])
    path.write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
    return {"status": "ok", "launches": doc["n"], "published": published is not None, "cache": prev is not None}


def build_predictions(root: Path, snap: dict, records: list[dict], ledger: dict) -> dict[str, str]:
    """data/predictions.json and data/scores.json (launch/predictions.py): this run's readings for the scheduled
    launches, frozen for those that have flown, and for the closures with no listed launch, frozen for those whose
    window has opened; and every frozen one scored. The record is also left in data/, for
    the next run's cache. No request."""
    if ((snap.get("lanes") or {}).get("predictions") or {}).get("status") == "held":
        raise SystemExit("The prediction record's published copy could not be read and there is no cached copy: not "
                         "publishing a smaller one.")
    def read(p: Path):
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    now, rows = snap["generated_at"], ledger.get("launches") or []
    sites = (read(root / "history" / "timing.json") or {}).get("sites") or {}
    flown = predictions.flown_times(records, rows)
    kept = read(root / "data" / "predictions.json")
    doc = predictions.update([kept, read(root / "history" / "predictions-recovered.json")],
                             predictions.capture(records, snap), flown, now,
                             predictions.capture_closures(snap, sites))
    sets = estset.first_sets_by_launch(read(root / "data" / "node-sets.json"), records)
    pat = read(root / "history" / "patterns.json") or {}
    flown_sites = [{"lat": x["site"]["lat"], "lon": x["site"]["lon"], "inc": x["inc"]}
                   for x in (read(root / "history" / "ledger.json") or {}).get("launches") or []
                   if x.get("kind") == "orbital" and x.get("inc") is not None and (x.get("site") or {}).get("lat") is not None]
    dropped = read(root / "data" / nms.DROPPED_FILE)
    doc = predictions.review_untied(doc, records, rows, sets, snap.get("areas") or [],
                                    read(root / "data" / "nms-closures.json"), dropped and dropped.get("notices"),
                                    pat.get("corridors") or [], flown_sites, now, snap.get("method_version"),
                                    read(root / "data" / STORE["upcoming"]), read(root / "data" / "reports.json"))
    _write(root / "data" / "predictions.json", doc)
    return {predictions.PATH: dump(doc, compact=True),
            predictions.SCORES_PATH: dump(predictions.score(doc, records, rows, sets, snap.get("method_version"), now),
                                          compact=True)}


def recover_predictions(copies_dir: Path, since: str, root: Path = ROOT) -> dict:
    """history/predictions-recovered.json: the readings of launches that flew before the record began, from stored
    copies of earlier runs (one folder a run, with its launches.json and snapshot.json), against the built History
    list and the launch ledger."""
    def read(p: Path):
        return json.loads(p.read_text(encoding="utf-8"))
    ledger = read(root / "site" / "data" / "ledger.json")
    flown = predictions.flown_times(read(root / "site" / "data" / "launches.json")["records"], ledger["launches"])
    copies = [(d.name, read(d / "launches.json")["records"], read(d / "snapshot.json"))
              for d in sorted(copies_dir.iterdir()) if (d / "launches.json").exists() and (d / "snapshot.json").exists()]
    doc = predictions.recover(copies, ledger.get("closures") or [], flown, since, fetch.now_utc())
    (root / "history" / "predictions-recovered.json").write_text(dump(doc), encoding="utf-8", newline="\n")
    return doc


def backfill_reviews(store_file: Path, data_dir: Path, root: Path = ROOT) -> list[dict]:
    """Adds to history/predictions-recovered.json the launches flown between the upcoming store's start and the
    record's (`began` of data_dir's predictions.json) with no entry and no notice tied (predictions.backfill), so the
    next build reviews them (untied.py). `data_dir` holds launches.json, ledger.json and predictions.json as published;
    `store_file` is the release's upcoming-store.json. Returns the entries added."""
    def read(p: Path):
        return json.loads(p.read_text(encoding="utf-8"))
    path = root / "history" / "predictions-recovered.json"
    doc, ledger = read(path), read(data_dir / "ledger.json")
    records = read(data_dir / "launches.json")["records"]
    flown = predictions.flown_times(records, ledger["launches"])
    until = read(data_dir / "predictions.json")["began"]
    new = predictions.backfill(doc, read(store_file), ledger.get("closures") or [], flown, records, until,
                               fetch.now_utc())
    rows = sorted([*doc["launches"], *new], key=lambda e: (e["liftoff"], e["id"]))
    path.write_text(dump({**doc, "n": len(rows), "launches": rows}), encoding="utf-8", newline="\n")
    return new


def _lane_tfr(raw_dir: Path, prev: dict, getter):
    lst, r1 = fetch.fetch("faa-tfr-list", live.TFR_LIST, raw_dir, "json", getter=getter)
    shp, r2 = fetch.fetch("faa-tfr-shapes", live.TFR_SHAPES, raw_dir, "json", getter=getter)
    recs = [r1, r2]
    unshaped = []  # space-operations TFRs on the FAA list with no shape on its map service: counted, not drawn
    tfrs = live.tfr_space_ops(lst, shp, unshaped)
    for t in tfrs:
        url = live.tfr_xml_url(t["id"])
        t["page"] = live.TFR_PAGE.format(a=t["id"][0], b=t["id"][2:]) if url else None
        if url:
            try:
                body, rec = fetch.fetch("faa-tfr-xml", url, raw_dir, "xml", getter=getter)
                recs.append(rec)
                t["detail"] = live.tfr_detail(body)
            except Exception as exc:  # one TFR's XML failing leaves its shape
                t["detail_error"] = f"{type(exc).__name__}: {exc}"[:160]
    return {"tfr": tfrs, "tfr_unshaped": unshaped}, recs


def _lane_orbit(raw_dir: Path, prev: dict, getter):
    body, rec = fetch.fetch("orbit-snapshot", live.ORBIT_SNAPSHOT, raw_dir, "json", getter=getter)
    # Each recent launch's earliest element set in Orbit's paths lane, for the node calibration (launch/nodetime.py).
    return {"orbit": live.orbit_read(body) | {"first_sets": nodetime.read_sets(json.loads(body))}}, [rec]


def _lane_cordon(raw_dir: Path, prev: dict, getter):
    body, rec = fetch.fetch("cordon-feed", live.CORDON_FEED, raw_dir, "json", getter=getter)
    doc = live.cordon_read(body)
    if doc.get("nga_state") in live.NGA_UNREAD:
        # Cordon withholds its NGA set when its reader is stale or has never read: that is no reading, not zero
        # warnings, so the lane fails and keeps its last good copy (ideas#222).
        raise RuntimeError(f"Cordon's NGA warnings are withheld (its reader's state: {doc['nga_state']})")
    return {"cordon": doc}, [rec]


def _lane_nms(raw_dir: Path, prev: dict, getter):
    """FAA NMS-API NOTAMs through Cordon, the suite's one NMS reader (launch/nms.py): its index, then the
    launch-areas subset, the active set at Cordon's last pull. No FAA request. Until Cordon has published
    its subsets the lane fails, so the last good NMS areas stay (collect keeps a failed lane's previous copy)."""
    now = datetime.now(timezone.utc)
    body, rec = fetch.fetch("cordon-notams", nms.CORDON_NOTAMS + "index.json", raw_dir, "json", getter=getter)
    index = json.loads(body)
    files = {s["name"]: s for s in index.get("subsets") or []}
    if nms.SUBSET not in files:
        raise RuntimeError(f"Cordon's NOTAM index lists no {nms.SUBSET} subset (lane {index.get('lane_status')})")
    b, r = fetch.fetch("cordon-notams", nms.CORDON_NOTAMS + files[nms.SUBSET]["file"], raw_dir, "json",
                       getter=getter, gz=True)
    feats = nms.features(json.loads(b))
    state = nms.from_set(feats, index, nms.past_areas(ROOT), now)
    # The launch-worded notices the lane leaves out, for review (ideas#1011): data/ only, never the site or snapshot.
    try:
        (raw_dir.parent / nms.DROPPED_FILE).write_text(dump(nms.dropped(feats, now), compact=True),
                                                       encoding="utf-8", newline="\n")
    except Exception as exc:  # noqa: BLE001  the list never fails the lane
        state["counts"]["dropped_list"] = f"not written: {type(exc).__name__}"
    return {"nms": state}, [rec, r]


def _lane_schedule(raw_dir: Path, prev: dict, getter, snap=None):
    """Launch Library 2 upcoming launches (launch/schedule.py): one request. Applied to the upcoming store after the
    lanes (update_schedule)."""
    now = datetime.now(timezone.utc)
    body, rec = fetch.fetch("ll2-upcoming", schedule.ll2_url(now), raw_dir, "json", getter=getter, gz=True)
    rows = [{k: v for k, v in r.items() if k != "mission_description"}
            for r in schedule.within(schedule.ll2_parse(body), now)]
    return {"schedule": {"read_at": rec["fetched_at"], "rows": rows}}, [rec]


def _lane_news(raw_dir: Path, prev: dict, getter, snap=None):
    """Spaceflight News API headlines for the scheduled launches (launch/news.py), links only: one request, none
    when nothing is scheduled. The LL2 ids are this run's read, else the last live view's."""
    sch = (snap or {}).get("schedule") or {}
    ids = [r["id"] for r in sch.get("rows") or [] if r.get("id")] or [
        (r.get("refs") or {}).get("ll2") for r in ((prev.get("schedule") or {}).get("records") or [])
        if (r.get("refs") or {}).get("ll2")]
    if not ids:
        return {"news": {"read_at": fetch.now_utc(), "articles": [], "by_launch": {},
                         "note": "no scheduled launches"}}, []
    body, rec = fetch.fetch("snapi-articles", news.url(ids), raw_dir, "json", getter=getter)
    return {"news": {"read_at": rec["fetched_at"], "source": news.SITE, **news.parse(body, ids)}}, [rec]


def _lane_rll(raw_dir: Path, prev: dict, getter, snap=None):
    """RocketLaunch.Live's next five launches (launch/rll.py), free tier: one request. Applied to the upcoming
    store after the lanes (update_rll)."""
    now = datetime.now(timezone.utc)
    body, rec = fetch.fetch("rll-next5", rll.API, raw_dir, "json", getter=getter)
    rows = schedule.within(rll.parse(body), now)
    return {"rll": {"read_at": rec["fetched_at"], "credit": rll.CREDIT, "rows": rows}}, [rec]


def _lane_faa_plan(raw_dir: Path, prev: dict, getter, snap=None, pause: float = 1.0):
    """FAA Command Center operations plans (launch/social.py): the advisory list for yesterday and today (UTC) and
    each operations plan not read before, a request a second. Plan lines are tied to this run's scheduled launches
    by site and window."""
    import time
    now = datetime.now(timezone.utc)
    state = prev.get("faa_plan") or {}
    seen = set(state.get("seen") or [])
    recs, plans = [], []
    for day in (now - timedelta(days=1), now):
        body, rec = fetch.fetch("faa-atcscc-list", social.FAA_LIST.format(day=day.strftime("%Y-%m-%d")), raw_dir,
                                "html", getter=getter)
        recs.append(rec)
        for plan in social.faa_plan_list(body):
            if f"{plan['sent_utc'][:10]}/{plan['advn']}" in seen:
                continue
            if getter is None:
                time.sleep(pause)
            page, rec = fetch.fetch("faa-atcscc-plan", plan["url"], raw_dir, "html", getter=getter)
            recs.append(rec)
            plans.append({**plan, "launches": social.faa_launches(page)})
    sch = (snap or {}).get("schedule") or {}
    rows = sch.get("rows") or sch.get("records") or []
    out = social.faa_advance(state, plans, rows, now.strftime(social.FMT))
    return {"faa_plan": {**out, "read_at": now.strftime(social.FMT), "new_plans": len(plans)}}, recs


def _lane_swx(raw_dir: Path, prev: dict, getter):
    """Noisefloor's space weather file (launch/swx.py), one request, and NOAA's scale wording beside it."""
    body, rec = fetch.fetch("noisefloor-swx", swx.URL, raw_dir, "json", getter=getter)
    recs, scales = [rec], None
    try:   # the wording is quoted only when a level is reached: the lane stands without it
        scales, rec2 = fetch.fetch("noisefloor-swx", swx.SCALES_URL, raw_dir, "json", getter=getter)
        recs.append(rec2)
    except Exception:  # noqa: BLE001
        pass
    return {"swx": swx.read(body, scales)}, recs


LANES = {"tfr": _lane_tfr, "orbit": _lane_orbit, "cordon": _lane_cordon, "nms": _lane_nms,
         "schedule": _lane_schedule, "news": _lane_news, "rll": _lane_rll, "swx": _lane_swx,
         "faa_plan": _lane_faa_plan}


def collect(root: Path = ROOT, getter=None, only=None) -> dict:
    data_dir = root / "data"
    raw_dir = data_dir / "raw"
    snap_path = data_dir / "snapshot.json"
    prev = json.loads(snap_path.read_text(encoding="utf-8")) if snap_path.exists() else {}
    now = fetch.now_utc()
    snap = {"generated_at": now, "method_version": feed.METHOD, "lanes": {}}
    for lane, fn in LANES.items():
        prev_lane = (prev.get("lanes") or {}).get(lane) or {}
        if only and lane not in only:
            for k in LANE_FIELDS[lane]:
                snap[k] = prev.get(k, EMPTY[k])
            snap["lanes"][lane] = {**prev_lane, "from_previous": True} if prev_lane else {"status": "not run"}
            continue
        try:
            result, recs = fn(raw_dir, prev, getter, snap) if lane in ("news", "faa_plan") else fn(raw_dir, prev, getter)
            snap.update(result)
            snap["lanes"][lane] = {"status": "ok", "fetched_at": now, "from_previous": False,
                                   "fetches": [{k: r[k] for k in ("url", "sha256", "bytes")} for r in recs]}
        except nms.Waiting as exc:
            snap["nms"] = {}
            snap["lanes"][lane] = {"status": "waiting", "note": f"FAA NMS-API via Cordon: {exc}; nothing is read."}
        except Exception as exc:
            had = bool(prev_lane.get("fetched_at"))
            for k in LANE_FIELDS[lane]:
                snap[k] = prev.get(k, EMPTY[k]) if had else EMPTY[k]
            snap["lanes"][lane] = {"status": "failed", "error": f"{type(exc).__name__}: {exc}"[:300],
                                   "failed_at": now, "from_previous": had, "fetched_at": prev_lane.get("fetched_at")}
    pat_path = root / "history" / "patterns.json"
    corridors = json.loads(pat_path.read_text(encoding="utf-8"))["corridors"] if pat_path.exists() else []
    orb = snap.get("orbit") or {}
    # NGA warnings come from Cordon (decided 17 Nov 2026); Orbit's copy retired with the Ascent move (ideas#69).
    nav = (snap.get("cordon") or {}).get("areas") or []
    tim_path = root / "history" / "timing.json"
    tim = json.loads(tim_path.read_text(encoding="utf-8"))["sites"] if tim_path.exists() else {}
    areas = (list(nav) + live.tfr_areas(snap.get("tfr") or [], {})
             + nms.areas(snap.get("nms") or {}, {t["id"] for t in snap.get("tfr") or []}, tim))
    # An area's text is read for live.match (named_in) and left out of the snapshot: each notice links its source.
    # `reentry`: the text names a reentry (live.names_reentry); `debris`: it says space debris or falling debris
    # (live.names_debris). Both for the Live map's "Reentry and space debris" filter.
    snap["areas"] = [{k: v for k, v in a.items() if k not in ("detail", "text")}
                     | ({"reentry": True} if live.names_reentry(a) else {})
                     | ({"debris": True} if live.names_debris(a) else {}) for a in areas]
    led_path = root / "history" / "ledger.json"
    led_rows = json.loads(led_path.read_text(encoding="utf-8")).get("launches") or [] if led_path.exists() else []
    flown = [{"lat": x["site"]["lat"], "lon": x["site"]["lon"], "inc": x["inc"]} for x in led_rows
             if x.get("kind") == "orbital" and x.get("inc") is not None and (x.get("site") or {}).get("lat") is not None]
    bias_path = root / "history" / "inc_bias.json"
    bias_doc = json.loads(bias_path.read_text(encoding="utf-8")) if bias_path.exists() else {}
    bias, area_bias = bias_doc.get("samples"), bias_doc.get("area_samples")
    data_dir.mkdir(parents=True, exist_ok=True)
    # The Ascent move (19 Nov 2026): Launch's own schedule, LL2 ledger and the side-by-side check with Orbit's.
    ll2_led, store = None, None
    if not only or "schedule" in only:
        store = update_schedule(snap, data_dir, datetime.now(timezone.utc), getter)
        ll2_led, orbit_doc, snap["lanes"]["ll2_ledger"] = update_ll2_ledger(data_dir, getter)
        try:
            snap["lanes"]["compare"] = update_compare(snap, store, ll2_led, orbit_doc, data_dir, getter)
        except Exception as exc:  # noqa: BLE001  the check never fails the run
            snap["lanes"]["compare"] = {"status": "failed", "error": _err(exc)}
    # Scheduled launches against closure areas: Launch's own schedule (Ascent step 4), read after the store is updated.
    snap["matches"] = live.match(ll2_upcoming(snap), areas, corridors, orb.get("launches") or [], flown, bias,
                                  area_bias)
    # An area placed on a listed launch from another site carries no expected time from the site nearest it.
    timing.settle(snap["areas"], snap["matches"], ll2_upcoming(snap), tim)
    nms.settle_tests(snap["areas"], snap["matches"])
    # The plane a matched window points at (launch/nodetime.py): never fails the run.
    snap["planes"], snap["planes_unread"], snap["lanes"]["planes"] = update_planes(snap, data_dir, root, tim, getter)
    # Closure with no listing (Ascent step 1b): only against a schedule read in this run or carried from a good one.
    sched_lane = snap["lanes"].get("schedule") or {}
    sched_ok = bool((snap.get("schedule") or {}).get("read_at")) and sched_lane.get("status") != "failed"
    # Sites with timing figures, and other sites with launch history (unlisted.places), for windows up to a day long.
    places = unlisted.places(led_rows, tim)
    snap["unlisted"] = unlisted.closures(areas, (snap.get("schedule") or {}).get("records") or [], places,
                                         datetime.now(timezone.utc), schedule_ok=sched_ok, matches=snap["matches"],
                                         flown=recent_flown(ll2_led, datetime.now(timezone.utc)),
                                         long_fit=unlisted.place_fit(corridors, flown),
                                         site_headings=unlisted.headings(flown, places))
    # Far areas under a row's ground track (another state's debris notice for the same launch) join the row.
    # An area whose notice names a listed launch or its vehicle is that launch's, not a row's.
    named = live.disposal_named(areas, ll2_upcoming(snap))
    unlistedpath.downrange(snap["unlisted"], areas, snap["matches"], flown, datetime.now(timezone.utc), named)
    # Upper-stage disposal areas (live.disposal): far downrange of a launch or of such a row, or far from every site.
    live.disposal(snap["areas"], snap["matches"], snap["unlisted"], live.disposal_sites(led_rows),
                  named)
    # An area in a row that names another site, or none, carries no expected time from the site nearest it.
    unlisted.settle(snap["areas"], snap["unlisted"])
    if store is not None and sched_ok and tim:
        update_closure_records(snap, store, places, data_dir, datetime.now(timezone.utc))
    snap["lanes"]["ledger"] = update_ledger(snap, areas, data_dir, root, getter, ll2_led)
    if store is not None:   # LL2's update notes for the change log (launch/ll2updates.py); never fails the run
        lane = snap["lanes"].setdefault("schedule", {})
        try:
            lane["update_events"] = update_events_file(store, ll2_led, data_dir, root)
        except Exception as exc:  # noqa: BLE001
            lane["update_events"] = {"status": "failed", "error": _err(exc)}
    if not only or "nms" in only:
        snap["lanes"]["nms_ledger"] = update_nms_ledger(snap, data_dir, getter, root=root)
        try:   # the change log's notice-cancelled and notice-expired events; never fails the run
            snap["lanes"]["nms_ledger"]["events"] = update_notice_events(data_dir)
        except Exception as exc:  # noqa: BLE001
            snap["lanes"]["nms_ledger"]["events"] = {"status": "failed", "error": _err(exc)}
    # Route notices beside the launches they may be for, and how late each state files (ideas#1019).
    snap["route_notices"] = nms.route_ties((snap.get("nms") or {}).get("routes") or [],
                                           (snap.get("schedule") or {}).get("records") or [],
                                           datetime.now(timezone.utc))
    try:
        snap["lanes"]["filing"] = update_filing(snap, data_dir, root, ll2_led)
    except Exception as exc:  # noqa: BLE001  the table never fails the run
        snap["lanes"]["filing"] = {"status": "failed", "error": _err(exc)}
    if not only or {"news", "faa_plan"} & set(only):   # the graded report log, after the news lane (launch/reports.py)
        try:
            snap["lanes"]["reports"] = update_reports(snap, data_dir, root, getter)
        except Exception as exc:  # noqa: BLE001  the log never fails the run
            snap["lanes"]["reports"] = {"status": "failed", "error": _err(exc)}
    if not only:   # GCAT's missile flights for the test-area precedent, at most once a day (launch/testareas.py)
        try:
            snap["lanes"]["gcat_flights"] = update_flights(data_dir, root, getter, now)
        except Exception as exc:  # noqa: BLE001  the precedent never fails the run
            snap["lanes"]["gcat_flights"] = {"status": "failed", "error": _err(exc)}
    snap["lanes"]["predictions"] = update_predictions(snap, data_dir, getter)
    snap_path.write_text(dump(snap), encoding="utf-8", newline="\n")
    return snap


def update_flights(data_dir: Path, root: Path = ROOT, getter=None, now: str | None = None) -> dict:
    """GCAT's missile and suborbital flights for the test-area precedent (launch/testareas.py), refreshed at most once
    in testareas.REFRESH_H hours into data/missile-flights.json, which release `ledger` keeps. The copy held is the one
    GCAT dated latest of this checkout's, the release's and the committed history file. A read that fails, or that
    testareas.take_new refuses, keeps that copy and is tried again after the same wait; nothing is ever shrunk."""
    T = testareas
    now = now or fetch.now_utc()
    path = data_dir / Path(T.LIVE_FLIGHTS).name
    released, rel_exc = release_copy(path.name, data_dir, getter)
    held = T.newest(T._read(path), released if isinstance(released, dict) and isinstance(released.get("flights"), list)
                    else None, T._read(root / T.FLIGHTS))
    tried = max((d.get("tried_at") or "" for d in (T._read(path), released) if isinstance(d, dict)), default="")
    lane = {"release": "unreadable" if rel_exc is not None and getattr(rel_exc, "code", None) != 404 else
            ("read" if released is not None else "none")}
    when = datetime.fromisoformat(now.replace("Z", "+00:00"))
    if tried and when - datetime.fromisoformat(tried.replace("Z", "+00:00")) < timedelta(hours=T.REFRESH_H):
        status, why, fresh = "ok", None, None
        lane["note"] = f"GCAT last read {tried}; read again after {T.REFRESH_H} h"
    else:
        fresh, why = None, None
        try:
            lt, _ = fetch.fetch("gcat-launch", T.GCAT_LAUNCH, data_dir / "raw", "tsv", getter=getter, gz=True)
            st, _ = fetch.fetch("gcat-sites", T.GCAT_SITES, data_dir / "raw", "tsv", getter=getter, gz=True)
            fresh = T.flights_doc(lt, st)
            why = T.take_new(fresh, held)
        except Exception as exc:  # noqa: BLE001  a failed read keeps the copy held
            why = _err(exc)
        status = "held" if why else "ok"
        if why:
            fresh = None
        tried = now
        lane["read_at"] = now
    out = dict(fresh if fresh is not None else (held or {}))
    if not isinstance(out.get("flights"), list):
        return {**lane, "status": "failed", "error": why or "no flights copy to keep"}
    if fresh is not None:
        out["checked_at"] = now
    out["tried_at"] = tried
    data_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(T.dump_flights(out), encoding="utf-8", newline="\n")
    lane.update({"status": status, "gcat_updated": out.get("gcat_updated"), "flights": len(out["flights"]),
                 "replaced": fresh is not None})
    if why:
        lane["error"] = why[:300]
    return lane


def sources_doc(root: Path = ROOT) -> dict:
    reg = json.loads((root / "doctrine" / "sources.json").read_text(encoding="utf-8"))
    adm = json.loads((root / "doctrine" / "kit" / "vocab" / "grading.json").read_text(encoding="utf-8"))["admiralty"]
    out = []
    for s in reg["sources"]:
        g = s.get("grade") or ""
        out.append({"id": s["id"], "name": s["name"], "url": s["url"], "licence": s.get("licence", ""),
                    "use": s.get("use"), "grade": g, "reliability": adm["reliability"].get(g[:1], ""),
                    "credibility": adm["credibility"].get(g[1:], "")})
    return {"basis": adm["basis"], "sources": out, "datasets": DATASETS}


# Launch's own published files built from its kept stores (not sources: they are read from no one).
DATASETS = [
    {"path": changelog.PATH, "schema": changelog.SCHEMA, "about": changelog.ABOUT + " Launches not yet flown and those "
     "flown since the stores began."},
    {"path": changelog.OLDER_PATH, "schema": changelog.SCHEMA, "about": "The change log of launches flown before "
     "Launch's stores began (19 Nov 2026), from backfills: Launch Library 2's dated updates and archived notices."},
    {"path": predictions.PATH, "schema": predictions.SCHEMA,
     "about": "What Launch said of each scheduled launch, kept as it stood before liftoff, and of each closure with no "
              "listed launch, kept as it stood before its window opened (doctrine/predictions.md)."},
    {"path": predictions.SCORES_PATH, "schema": predictions.SCORES_SCHEMA,
     "about": "Those numbers scored against what flew, by launch and by prediction (doctrine/predictions.md)."},
    {"path": "data/reports.json",
     "about": "Public reports that name a launch, graded by the kind of source (launch/reports.py): the recent "
              "years, and a list of the year files that hold the whole log."},
    {"path": "data/reports/<year>.json",
     "about": "One year of the report log: the launch's year where a record gives one, else the record's own "
              "earliest year (undated.json: no year)."},
    {"path": "data/nms-closures.json", "about": "Every FAA NMS closure notice Launch kept (launch/nms.py)."},
    {"path": "data/upcoming.json", "schema": schedule.SCHEMA,
     "about": "Scheduled launches, Launch's own multi-source record (launch/schedule.py)."},
]


def changelog_doc(root: Path, snap: dict, records: list[dict] | None = None) -> dict | None:
    """The per-launch change log (launch/changelog.py) from the stores collect leaves in data/: the upcoming store,
    the LL2 ledger, the launch ledger's closures, the NMS closure ledger and the report log. None without the
    upcoming store or the LL2 ledger (a build from the committed baseline alone has no log to make). `records`: the
    History list, whose launches give each closure's likely stage (launch/stages.py)."""
    def read(name):
        path = root / "data" / name
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    store, ll2_led = read(STORE["upcoming"]), read(STORE["ll2"])
    if store is None and ll2_led is None:
        return None
    # Events other modules hand in (changelog.py's docstring): a run's in data/, a committed backfill's in history/.
    extra = [json.loads(f.read_text(encoding="utf-8")) for d in ("data", "history")
             for f in sorted((root / d / "changelog-events").glob("*.json"))]
    ledger = read("ledger.json")
    if ledger:
        ledger = shown_ledger(root, snap, ledger)
    if ledger and records:
        table = stages.zones(records, key=catalog._veh_key)
        by_ll2 = {r["ll2"]: r for r in records if r.get("ll2")}
        ledger = {**ledger, "closures": changelog.with_stages(
            ledger.get("closures"), by_ll2.get,
            lambda site, veh, nm, az: stages.role(table, site, veh, nm, az, key=catalog._veh_key))}
    rp = root / "history" / "changelog_retro.json"
    tags = changelog.gcat_ll2(json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None, records)
    return changelog.build(store, ll2_led, ledger, read("nms-closures.json"), read("reports.json"),
                           snap.get("areas"), snap["generated_at"], extra, tags)


def world_shapes(countries: dict, step: float = 0.1) -> dict:
    """Country outlines from the kit's Natural Earth file (public domain) for the map's base at world zoom."""
    feats = []
    for c in countries["countries"]:
        polys = []
        for ring in c["rings"]:
            out = []
            for x, y in ring:
                pt = [round(round(x / step) * step, 2), round(round(y / step) * step, 2)]
                if not out or out[-1] != pt:
                    out.append(pt)
            if len(out) >= 4:
                if out[0] != out[-1]:
                    out.append(out[0])
                polys.append([out])
        if polys:
            feats.append({"type": "Feature", "properties": {"cc": c["cc"]},
                          "geometry": {"type": "MultiPolygon", "coordinates": polys}})
    return {"type": "FeatureCollection", "source": countries["source"], "features": feats}


def shown_ledger(root: Path, snap: dict, ledger: dict) -> dict:
    """The launch ledger as the records read it: without the closures whose notice names another launch or another
    vehicle than the one they are stored with (noticename.misnamed). The stored ledger, and its published copy, keep
    every closure."""
    path = root / "data" / "nms-closures.json"
    if not ledger.get("closures") or not path.exists():
        return ledger
    names = [{"id": r.get("ll2"), "name": r.get("name") or r.get("payload"), "mission": r.get("mission") or r.get("payload"),
              "vehicle": r.get("vehicle") or r.get("vehicle_raw")} for r in ledger.get("launches") or [] if r.get("source") == "ll2"]
    names += [u for u in ll2_upcoming(snap) if u.get("id")]
    led2 = root / "data" / STORE["ll2"]
    if led2.exists():
        names += json.loads(led2.read_text(encoding="utf-8")).get("launches") or []
    bad = noticename.misnamed(ledger["closures"], nms.stored_areas(json.loads(path.read_text(encoding="utf-8"))),
                              names, live.designators)
    return {**ledger, "closures": [c for c in ledger["closures"] if c["id"] not in bad]} if bad else ledger


def index_from(root: Path, snap: dict, ledger: dict) -> tuple[dict, dict]:
    """(the site index, what else build_site reads from the files: hist, pat, the source documents, countries,
    published, pad_fixes and the licence paths) built from one run's snapshot and launch ledger with the history files
    under `root`: build_site's first half, and what tools/backtest_paths.py replays stored runs through."""
    # The committed files go through the public gate again here, so a history file written by older code
    # cannot publish a site or a note the allow-list does not clear.
    allow = public.allowlist(root / "history" / "public_sites.json")
    hist = public.history(json.loads((root / "history" / "history.json").read_text(encoding="utf-8")), allow)
    pat = public.patterns(json.loads((root / "history" / "patterns.json").read_text(encoding="utf-8")), hist)
    # NotamForChina (history/nfc.json, `launch.py nfc build`): Chinese launches and their notices, with its licence.
    nfc_path, lic_path = root / "history" / "nfc.json", root / "history" / "NOTAMFORCHINA-LICENSE.txt"
    nfc_doc = json.loads(nfc_path.read_text(encoding="utf-8")) if nfc_path.exists() else None
    if nfc_doc and not lic_path.exists():
        raise SystemExit("history/nfc.json is here without history/NOTAMFORCHINA-LICENSE.txt: its licence goes with it.")
    # Joey0609/notams (history/joey.json, `launch.py joey build`): launch-related NOTAMs with text, with its licence.
    joey_path, jlic_path = root / "history" / "joey.json", root / "history" / "JOEY-NOTAMS-LICENSE.txt"
    joey_doc = json.loads(joey_path.read_text(encoding="utf-8")) if joey_path.exists() else None
    if joey_doc and not jlic_path.exists():
        raise SystemExit("history/joey.json is here without history/JOEY-NOTAMS-LICENSE.txt: its licence goes with it.")
    # Internet Archive copies of FAA space-operations TFRs and NGA warnings (history/wayback.json, `launch.py wayback build`).
    wb_path = root / "history" / "wayback.json"
    wb_doc = json.loads(wb_path.read_text(encoding="utf-8")) if wb_path.exists() else None
    # Forum thread links from NotamForChina's list (history/nsf_links.json, `launch.py nfc links`; same licence).
    nsf_path = root / "history" / "nsf_links.json"
    nsf_doc = json.loads(nsf_path.read_text(encoding="utf-8")) if nsf_path.exists() and nfc_doc else None
    # NOTAM texts quoted on two forums, from archive.org copies (history/nsf_notams.json, nk_notams.json, `forums notams`).
    fn_paths = [root / "history" / f"{x}_notams.json" for x in ("nsf", "nk")]
    forum_doc = nsfnotams.merge([json.loads(p.read_text(encoding="utf-8")) for p in fn_paths if p.exists()])
    # Sea and coastal warnings (history/sea_warnings.json, `launch.py seawarn`), with the Russian material's licence note.
    sea_path, slic_path = root / "history" / "sea_warnings.json", root / "history" / "RU-NAVWARN-LICENSE.txt"
    sea_doc = json.loads(sea_path.read_text(encoding="utf-8")) if sea_path.exists() else None
    if sea_doc and not slic_path.exists():
        raise SystemExit("history/sea_warnings.json is here without history/RU-NAVWARN-LICENSE.txt: its licence goes with it.")
    countries = json.loads((root / "doctrine" / "kit" / "geo" / "countries.json").read_text(encoding="utf-8"))
    # Sites where GCAT's row is contradicted by the launching state's own report (history/site_fixes.json, reviewed).
    fix_path = root / "history" / "site_fixes.json"
    fixes = json.loads(fix_path.read_text(encoding="utf-8"))["fixes"] if fix_path.exists() else None
    # Closure areas no other source carries, each checked against a published copy (history/published_notices.json).
    pub_path = root / "history" / "published_notices.json"
    published = json.loads(pub_path.read_text(encoding="utf-8"))["notices"] if pub_path.exists() else None
    # Payload owners' names by GCAT code (history/owners.json, written by `backfill`).
    own_path = root / "history" / "owners.json"
    owners = json.loads(own_path.read_text(encoding="utf-8"))["owners"] if own_path.exists() else None
    # Pads: GCAT's launch points (history/pads.json, `launch.py pads`) and pads a published source names where
    # GCAT names none (history/pad_fixes.json, reviewed).
    pp_path, pf_path = root / "history" / "pads.json", root / "history" / "pad_fixes.json"
    pad_points = json.loads(pp_path.read_text(encoding="utf-8"))["points"] if pp_path.exists() else None
    pad_fixes = json.loads(pf_path.read_text(encoding="utf-8"))["fixes"] if pf_path.exists() else None
    # The reviewed ASAT test list (launch/asat.py).
    asat_doc = asat.load(root)
    bad = asat.problems(asat_doc)
    if bad:
        raise SystemExit("history/asat_tests.json: " + "; ".join(bad))
    index = catalog.build_index(hist, ledger, ll2_upcoming(snap), pat["corridors"],
                                snap["generated_at"], nfc_doc, joey_doc, wb_doc, world=overfly.World(countries),
                                nsf_doc=nsf_doc, forum_doc=forum_doc, site_fixes=fixes, published=published, owner_names=owners,
                                pad_points=pad_points, pad_fixes=pad_fixes, sea_doc=sea_doc,
                                asat_doc=asat_doc, live={"matches": snap.get("matches") or [], "areas": snap.get("areas") or []})
    return index, {"hist": hist, "pat": pat, "nfc_doc": nfc_doc, "joey_doc": joey_doc, "sea_doc": sea_doc,
                   "countries": countries, "published": published, "pad_fixes": pad_fixes, "lic_path": lic_path,
                   "jlic_path": jlic_path, "slic_path": slic_path}


def build_site(root: Path = ROOT) -> dict[str, str]:
    snap_path = root / "data" / "snapshot.json"
    if not snap_path.exists():
        raise SystemExit("No data/snapshot.json. Run `python tools/launch.py collect` first.")
    hist_path = root / "history" / "history.json"
    if not hist_path.exists():
        raise SystemExit("No history/history.json. Run `python tools/launch.py history` first.")
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    led_path = root / "data" / "ledger.json"
    if not led_path.exists():
        led_path = root / "history" / "ledger.json"
    ledger = json.loads(led_path.read_text(encoding="utf-8")) if led_path.exists() else {"launches": [], "sites": {}}
    shown = shown_ledger(root, snap, ledger)
    index, ctx = index_from(root, snap, shown)
    hist, pat, nfc_doc, joey_doc, sea_doc = ctx["hist"], ctx["pat"], ctx["nfc_doc"], ctx["joey_doc"], ctx["sea_doc"]
    countries, published, pad_fixes = ctx["countries"], ctx["published"], ctx["pad_fixes"]
    lic_path, jlic_path, slic_path = ctx["lic_path"], ctx["jlic_path"], ctx["slic_path"]
    for tag in (index.get("pad_fixes") or {}).get("stale") or []:
        print(f"pad_fixes.json: GCAT now names a pad for {tag}; review and drop the fix")
    for tag in (index.get("site_fixes") or {}).get("stale") or []:
        print(f"site_fixes.json: {tag} no longer has the site its fix names in GCAT; review and drop the fix")
    # Earlier launches that used a scheduled launch's closure areas, and the payload call they give (launch/repeats.py).
    cal_path = root / "history" / "repeat_cal.json"
    rep_cal = json.loads(cal_path.read_text(encoding="utf-8")) if cal_path.exists() else None
    charted = {e["id"]: e for e in catalog.chart_events(hist)}
    repeats.attach(index["records"], charted, snap.get("areas") or [], rep_cal)
    # Where the repeat areas give no payload call, public claims posted before lift-off may (launch/claimcall.py).
    live_claims = claimcall.load(root / "history" / "claims_live.json")
    claimcall.attach(index["records"], live_claims)
    # Every claim on file is listed on its launch's card, unconfirmed, beside whatever made the call.
    claimcall.show(index["records"], live_claims)
    # A launch whose listing names its payload says so in place of "no call" (repeats.attach_listed).
    repeats.attach_listed(index["records"])
    # Base rates of the vehicle and site: every call's alternatives, and the call where nothing else gives one.
    baserates.attach(index["records"])
    # The same for a closure with no listed launch, whose call is the vehicle: into the snapshot's `unlisted` rows.
    tim_path = root / "history" / "timing.json"
    if snap.get("unlisted"):
        repeats.attach_unlisted(snap["unlisted"], index["records"], charted, snap.get("areas") or [],
                                json.loads(tim_path.read_text(encoding="utf-8"))["sites"] if tim_path.exists() else {},
                                rep_cal)
        # Where earlier launches used the row's areas: a pad, inclination, path and payload call (launch/unlistedpath.py).
        unlistedpath.attach(snap["unlisted"], index["records"], snap.get("areas") or [],
                            catalog.site_bands(pat["corridors"], ledger.get("sites") or {}), rep_cal,
                            overfly.World(countries))
    # Closures in missile test areas, with what GCAT lists as flown there before (launch/testareas.py).
    ta_path = root / nms.TEST_AREAS
    ta_doc = json.loads(ta_path.read_text(encoding="utf-8")) if ta_path.exists() else {"areas": []}
    flights = testareas.load_flights(root)
    claims_doc = testareas.load_claims(root, ta_doc["areas"])
    snap["tests"] = testareas.live(snap, ta_doc["areas"], flights, claims_doc)
    # Missile launches the neighbours report after the fact (launch/reported.py): the hand-entered file and the ledger.
    nl_path = root / "data" / "nms-closures.json"
    rep_doc = reported.load(root)
    rep_all = reported.events(rep_doc, json.loads(nl_path.read_text(encoding="utf-8")) if nl_path.exists() else None)
    snap["reported"] = {"note": reported.NOTE, "days": reported.LIVE_DAYS, "events": reported.rows(reported.recent(
        rep_all, datetime.fromisoformat(snap["generated_at"].replace("Z", "+00:00")), reported.LIVE_DAYS))}
    # A live area tied to a launch while it was scheduled, whose launch has since flown (launch-1.53): `flown`, so the
    # Live map can leave it out by default while its notice is still open. Nothing is dropped from the snapshot.
    live.mark_flown(snap.get("areas") or [], shown.get("closures") or [], index["records"], snap.get("matches") or [],
                    snap["generated_at"])
    # NOAA's forecast beside scheduled launches and the measured levels beside flown ones (launch/swx.py).
    swx.attach(index["records"], snap.get("swx"), snap["generated_at"])
    # What Launch said of each launch before it flew, frozen, and its scores (launch/predictions.py). Before the feed and
    # the snapshot, which carry its calls on closures with no listed launch (launch/closurecalls.py).
    pred_files = build_predictions(root, snap, index["records"], ledger)
    record = json.loads(pred_files[predictions.PATH])
    closurecalls.attach(snap, record)
    feed_doc = feed.build_feed(snap, index["records"], record)
    files = {"data/snapshot.json": dump(snap), "data/feed.geojson": dump(feed_doc),
             "data/sources.json": dump(sources_doc(root)),
             # The charted map's lines are an analyst's guesses, not flight paths: not published.
             "data/history.json": dump(dict(hist, events=[{k: v for k, v in e.items() if k != "paths"}
                                                          for e in hist.get("events") or []]), compact=True),
             "data/patterns.json": dump(pat, compact=True),
             "data/world.geojson": dump(world_shapes(countries), compact=True),
             "data/launches.json": dump(index, compact=True), "data/ledger.json": dump(ledger, compact=True)}
    # Where each site's past closure areas fell, for the Live map's heat layer (launch/dropheat.py).
    files["data/dropheat.json"] = dump(dropheat.build(index["records"], charted), compact=True)
    files[reported.OUT] = dump(reported.published(rep_doc, rep_all))
    files["data/test_areas.json"] = dump(testareas.with_precedent(ta_doc, flights))
    files["data/test_claims.json"] = dump(claims_doc)
    # Every NMS closure notice ever kept (launch/nms.py ledger()), kept for good.
    nl_path = root / "data" / "nms-closures.json"
    if nl_path.exists():
        files["data/nms-closures.json"] = nl_path.read_text(encoding="utf-8")
    # First element sets, kept for good, and the node calibration built from them (launch/nodetime.py).
    for name in ("node-sets.json", "node-cal.json"):
        if (root / "data" / name).exists():
            files["data/" + name] = (root / "data" / name).read_text(encoding="utf-8")
    # How late each state files (launch/filinglag.py), rebuilt each run from the stores.
    fl_path = root / "data" / "filing-lag.json"
    if fl_path.exists():
        files["data/filing-lag.json"] = fl_path.read_text(encoding="utf-8")
    # Estimated element sets (launch/estset.py), kept for good: scored and withdrawn here once the launch's first
    # catalogued set is in the store. Labelled Estimate; the feed never reads them.
    es_path = root / "data" / "estsets.json"
    if es_path.exists():
        ns_path = root / "data" / "node-sets.json"
        store = json.loads(ns_path.read_text(encoding="utf-8")) if ns_path.exists() else None
        es_doc = json.loads(es_path.read_text(encoding="utf-8"))
        es_doc = estset.ledger([es_doc], [], estset.first_sets_by_launch(store, index["records"]),
                               es_doc.get("generated_at") or snap.get("generated_at"))
        files["data/estsets.json"] = dump(es_doc, compact=True)
    files.update(pred_files)
    # Live notices read only in part and causes seen on two scored misses, for the suite watchdog
    # (launch/faults.py, launch/misscause.py); never stops the build.
    files[faults.PATH] = dump(faults.collect(snap.get("areas") or [], snap.get("generated_at") or "",
                                             json.loads(files[predictions.SCORES_PATH]).get("repeats")))
    # The graded report log (launch/reports.py), kept for good; nothing on the page reads it. Published in parts, one
    # a year, with data/reports.json holding the recent years (reports.split); the release copy stays whole.
    rp_path = root / "data" / "reports.json"
    if rp_path.exists():
        for p, d in reports.split(json.loads(rp_path.read_text(encoding="utf-8"))).items():
            files[p] = dump(d, compact=True)
    # Each launch's dated events from the kept stores (launch/changelog.py): the Live card and History read it.
    cl_doc = changelog_doc(root, snap, index["records"])
    if cl_doc:
        recent, older = changelog.split(cl_doc)
        files[changelog.PATH], files[changelog.OLDER_PATH] = dump(recent, compact=True), dump(older, compact=True)
        # How far ahead of the forum, watchers and Launch Library 2 Launch showed each launch (launch/leadtime.py).
        nl = root / "data" / "nms-closures.json"
        files[leadtime.PATH] = dump(leadtime.build(cl_doc, json.loads(nl.read_text(encoding="utf-8")) if nl.exists() else None,
                                                   json.loads(files[predictions.PATH]) if predictions.PATH in files else None), compact=True)
        # Launch's vehicle and payload calls against Launch Library 2's listing (launch/ll2lead.py), in data/scores.json.
        if predictions.SCORES_PATH in files:
            sc = json.loads(files[predictions.SCORES_PATH])
            sc["lead_over_ll2"] = ll2lead.build(sc, cl_doc, json.loads(files[predictions.PATH]) if predictions.PATH in files else None)
            files[predictions.SCORES_PATH] = dump(sc, compact=True)
    # Scheduled launches, Launch's own multi-source record (launch/schedule.py), each with its headlines (links only),
    # and the side-by-side check with Orbit's lanes while both run (launch/compare.py). The stores themselves are on
    # the release `ledger`.
    sch = snap.get("schedule") or {}
    files["data/upcoming.json"] = dump({
        "schema": schedule.SCHEMA, "generated_at": snap["generated_at"], "read_at": sch.get("read_at"),
        "attribution": [schedule.ATTRIBUTION, rll.CREDIT + " (rocketlaunch.live), source rll",
                        "Headlines: Spaceflight News API (spaceflightnewsapi.net), links only"],
        "store": ll2ledger.RELEASE + STORE["upcoming"], "ledger": ll2ledger.PUBLIC_URL,
        "records": sch.get("records") or []})
    # Closures with no listed launch as an Atom feed (launch/atom.py): from the schedule store where collect left
    # it, which also holds the closures that have since been listed or have ended; else from the live records.
    st_path = root / "data" / STORE["upcoming"]
    closure_recs = (json.loads(st_path.read_text(encoding="utf-8")).get("records") if st_path.exists()
                    else sch.get("records")) or []
    files[atom.PATH] = atom.feed(closure_recs, snap["generated_at"])
    # One Atom feed per launch site of the closures that touch it, and their index (launch/watch.py).
    wl = root / "data" / "nms-closures.json"
    files.update(watch.files(index.get("sites") or [], json.loads(wl.read_text(encoding="utf-8")) if wl.exists() else None,
                             snap, snap["generated_at"]))
    cmp_path = root / "data" / STORE["compare"]
    if cmp_path.exists():
        files["data/ascent-compare.json"] = cmp_path.read_text(encoding="utf-8")
    if nfc_doc:
        files[catalog.NFC_LICENCE_FILE] = lic_path.read_text(encoding="utf-8")
    if joey_doc:
        files[catalog.JOEY_LICENCE_FILE] = jlic_path.read_text(encoding="utf-8")
    if sea_doc:
        files[catalog.SEA_LICENCE_FILE] = slic_path.read_text(encoding="utf-8")
    for p in sorted((root / "site_src").rglob("*")):
        if p.is_file():
            rel = p.relative_to(root / "site_src").as_posix()
            files[rel] = p.read_bytes() if p.suffix in (".png", ".ico", ".woff2") else p.read_text(encoding="utf-8")
    out = root / "site"
    for rel, body in files.items():
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(body, bytes):
            dest.write_bytes(body)
        else:
            dest.write_text(body, encoding="utf-8", newline="\n")
    # Subscribable feeds (kit 0.6.36): Atom and JSON Feed of every item, one pair for the anomalies and one per kind
    # of item (the second part of its id), under site/feeds/. The closures with no listed launch keep their own
    # Atom file (data/closures.xml), which also says what became of each one.
    from tic_doctrine import feeds as tic_feeds
    tic_feeds.build(feed_doc, out / "feeds", site=feed.SITE, title="Launch", by=[("kind", "id:2")],
                    views=[("anomalies", "tier", ["anomaly", "warning"])], known={"kind": list(FEED_KINDS)})
    files["feeds/index.json"] = (out / "feeds" / "index.json").read_text(encoding="utf-8")
    # Nothing private on the site: a listed term in site/ fails the build (launch/privacy.py).
    perrs, _ = privacy.problems(root, include_tracked=False)
    if perrs:
        raise SystemExit("Build failed, the privacy check found listed terms in site/:\n  - " + "\n  - ".join(perrs))
    return files


# The kinds of feed item (the second part of an item id) that get a feed of their own even when none is in the feed
# this run, so a subscription never breaks.
FEED_KINDS = ("tfr", "match", "upcoming", "flown", "test-area", "call")


# Cloudflare Pages, Free plan (developers.cloudflare.com/pages/platform/limits, read 19 Nov 2026): 25 MiB per file,
# 20,000 files per site. The file kept for good (data/nms-closures.json) grows without
# end, so check warns well ahead and fails before a deploy would be refused; the fix is splitting a file by year.
PAGES_FILE_LIMIT = 25 * 1024 * 1024
SIZE_WARN, SIZE_FAIL = 20 * 1024 * 1024, 24 * 1024 * 1024
PAGES_FILES_LIMIT, FILES_WARN = 20_000, 18_000


def site_size_problems(site: Path) -> tuple[list[str], list[str]]:
    """(problems, notes) for site/: a file over SIZE_FAIL or over FILES_WARN files fails; over SIZE_WARN is noted."""
    errs, notes = [], []
    files = [f for f in site.rglob("*") if f.is_file()] if site.exists() else []
    for f in sorted(files):
        n = f.stat().st_size
        rel = f.relative_to(site).as_posix()
        mib = f"{n / 1048576:.1f} MiB"
        if n > SIZE_FAIL:
            errs.append(f"site/{rel}: {mib}, near Cloudflare Pages' 25 MiB per-file limit: split it (by year)")
        elif n > SIZE_WARN:
            notes.append(f"site/{rel}: {mib} of Cloudflare Pages' 25 MiB per-file limit: plan a split (by year)")
    if len(files) > FILES_WARN:
        errs.append(f"site/: {len(files)} files, near Cloudflare Pages' {PAGES_FILES_LIMIT} files per site")
    return errs, notes


def check_all(root: Path = ROOT) -> list[str]:
    errs = registers.check(root / "doctrine")
    regs = registers.ids(root / "doctrine")
    fp = root / "site" / "data" / "feed.geojson"
    if not fp.exists():
        return errs + ["site/data/feed.geojson is missing: run collect and build first"]
    for feat in json.loads(fp.read_text(encoding="utf-8")).get("features", []):
        fid = (feat.get("properties") or {}).get("id", "?")
        for std, sev, msg in contract.check(feat, regs):
            if sev == "error":
                errs.append(f"{fid}: {std}: {msg}")
    # The closure feed as built: well-formed Atom with the elements a reader needs (launch/atom.py).
    errs += atom.problems(root / "site" / atom.PATH)
    errs += watch.problems(root / "site")
    # The subscribable feeds as built: every file valid and listed in feeds/index.json (kit feeds --check).
    from tic_doctrine import feeds as tic_feeds
    errs += [f"site/feeds: {e}" for e in tic_feeds.check_dir(root / "site" / "feeds")]
    # The history file as built, the one a deploy would publish: no ship, no dated position, no unlisted site,
    # no note that is not on the allow-list.
    hp, pp = root / "site" / "data" / "history.json", root / "site" / "data" / "patterns.json"
    if not hp.exists() or not pp.exists():
        return errs + ["site/data/history.json or patterns.json is missing: run build first"]
    errs += ["data/history.json: " + e for e in public.problems(
        json.loads(hp.read_text(encoding="utf-8")), json.loads(pp.read_text(encoding="utf-8")),
        public.allowlist(root / "history" / "public_sites.json"))]
    # Nothing private in site/ or in any tracked file (launch/privacy.py); shared copies are noted, not failed.
    perrs, notes = privacy.problems(root)
    serrs, snotes = site_size_problems(root / "site")
    for n in notes + snotes:
        print("  note:", n)
    return errs + perrs + serrs


def run_payloads(data: Path | None = None, out: Path = PAYLOADS_DIR, now: datetime | None = None,
                 getter=None) -> dict:
    """Reference rates for every upcoming unknown-payload launch, from the published launches.json and snapshot.json
    (or the copies in `data`) and history/history.json; writes out/rates.json and appends to out/ledger.jsonl."""
    def read(name):
        if data is not None:
            return json.loads((data / name).read_text(encoding="utf-8"))
        return json.loads((getter or fetch.get)(SITE_DATA + name))
    recs, snap = read("launches.json")["records"], read("snapshot.json")
    hist = ROOT / "history" / "history.json"
    charted = payloads.charted_index(json.loads(hist.read_text(encoding="utf-8")) if hist.exists() else None)
    at = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    results = payloads.build(recs, snap, charted)
    out.mkdir(parents=True, exist_ok=True)
    led_p = out / "ledger.jsonl"
    ledger = [json.loads(x) for x in led_p.read_text(encoding="utf-8").splitlines() if x.strip()] if led_p.exists() else []
    new = payloads.score(ledger, results, recs, at)
    with led_p.open("a", encoding="utf-8", newline="\n") as f:
        for e in new:
            f.write(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n")
    doc = {"generated_at": at, "method": payloads.METHOD, "rule": " ".join(payloads.__doc__.split()),
           "snapshot_at": snap.get("generated_at"), "launches": results, "score": payloads.summary(ledger + new)}
    (out / "rates.json").write_text(dump(doc), encoding="utf-8", newline="\n")
    # The vehicle behind each closure with no listing (vehicles.py): private too, its own ledger.
    bias_p = ROOT / "history" / "inc_bias.json"
    bias = json.loads(bias_p.read_text(encoding="utf-8"))["samples"] if bias_p.exists() else []
    vres = vehicles.build(snap, recs, charted, bias)
    vled_p = out / "vehicles-ledger.jsonl"
    vled = [json.loads(x) for x in vled_p.read_text(encoding="utf-8").splitlines() if x.strip()] if vled_p.exists() else []
    vnew = vehicles.score(vled, vres, recs, at)
    with vled_p.open("a", encoding="utf-8", newline="\n") as f:
        for e in vnew:
            f.write(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n")
    vdoc = {"generated_at": at, "method": vehicles.METHOD, "rule": " ".join(vehicles.__doc__.split()),
            "snapshot_at": snap.get("generated_at"), "rows": vres, "score": payloads.summary(vled + vnew)}
    (out / "vehicles.json").write_text(dump(vdoc), encoding="utf-8", newline="\n")
    return {"launches": len(results), "new_ledger_lines": len(new), "score": doc["score"], "results": results,
            "unlisted_rows": len(vres), "vehicle_ledger_lines": len(vnew), "vehicle_score": vdoc["score"]}


def build_retro(ll2_dir: Path, launches_file: Path) -> dict:
    """history/changelog_retro.json from LL2 pages read beforehand (launch/retro.py), the History list, the Wayback
    TFRs' issue dates and the charted notices' texts. Returns the coverage counts."""
    pages = sorted(ll2_dir.glob("previous_*.json"))
    if not pages:
        raise SystemExit(f"no previous_*.json pages in {ll2_dir}")
    rows = []
    for p in pages:
        rows += json.loads(p.read_text(encoding="utf-8")).get("results") or []
    read_at = datetime.fromtimestamp(min(p.stat().st_mtime for p in pages), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    records = json.loads(launches_file.read_text(encoding="utf-8"))["records"]
    wb = json.loads((ROOT / "history" / "wayback.json").read_text(encoding="utf-8"))
    tfr_issued = {t["id"]: t["issued"] for t in wb.get("tfrs") or [] if t.get("id") and t.get("issued")}
    chart = json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8")).get("events") or []
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    doc = retro.build(rows, records, tfr_issued, chart, read_at, now)
    (ROOT / "history" / "changelog_retro.json").write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
    (ROOT / "history" / "changelog-events").mkdir(exist_ok=True)
    (ROOT / "history" / "changelog-events" / "retro-notices.json").write_text(
        dump(retro.notices_file(doc), compact=True), encoding="utf-8", newline="\n")
    return doc["coverage"]


def update_events_file(store: dict | None, ll2_led: dict | None, data_dir: Path, root: Path = ROOT) -> dict:
    """LL2's update notes as the change log's events file, data/changelog-events/ll2-updates.json
    (launch/ll2updates.handed_in()): the upcoming store's, the LL2 ledger's and the committed backfill's."""
    rp = root / "history" / "changelog_retro.json"
    retro_doc = json.loads(rp.read_text(encoding="utf-8")) if rp.exists() else None
    doc = ll2updates.handed_in(store, ll2_led, retro_doc, datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    (data_dir / "changelog-events").mkdir(parents=True, exist_ok=True)
    (data_dir / "changelog-events" / "ll2-updates.json").write_text(dump(doc, compact=True), encoding="utf-8",
                                                                     newline="\n")
    return {"status": "ok", "launches": doc["launches"], "events": doc["n"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Launch: launch and reentry closure areas, history and matching.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("history")
    h.add_argument("kml", nargs="?", default=str(DEFAULT_KML))
    b = sub.add_parser("backfill")
    b.add_argument("gcat_dir", help="folder of GCAT tables (launch, satcat, satcat100k, sites, orgs), or Orbit's data/raw")
    b.add_argument("--early-missiles", action="store_true", help="only add the missile tests before 2012; needs launch, sites and orgs")
    fl = sub.add_parser("flights", help="GCAT's launch.tsv and sites.tsv -> history/missile_flights.json")
    fl.add_argument("gcat_dir", help="folder holding launch.tsv and sites.tsv")
    pd = sub.add_parser("pads", help="GCAT's launch-point table -> history/pads.json")
    pd.add_argument("lp_file", help="GCAT's lp.tsv (or lp.tsv.gz)")
    c = sub.add_parser("collect")
    c.add_argument("--only", nargs="*", choices=sorted(LANES))
    sub.add_parser("build")
    rp = sub.add_parser("recover", help="readings of launches flown before the prediction record began, from stored "
                                        "copies of earlier runs -> history/predictions-recovered.json")
    rp.add_argument("dir", help="one folder a run, each with its launches.json and snapshot.json")
    rp.add_argument("--since", default="2026-11-19", help="first liftoff day (default 2026-11-19)")
    bf = sub.add_parser("backfill-reviews", help="launches flown before the prediction record began with no notice "
                                                 "tied and no stored reading -> history/predictions-recovered.json, "
                                                 "so the build reviews them")
    bf.add_argument("store", help="the release's upcoming-store.json")
    bf.add_argument("--data", default=str(ROOT / "site" / "data"),
                    help="folder with launches.json, ledger.json and predictions.json as published (default site/data)")
    sub.add_parser("check")
    rn = sub.add_parser("readernotes", help="read sent assessments (desk/) against the published data: prints a report "
                        "and writes nothing to the site (launch/readernotes.py)")
    rn.add_argument("rows", help="JSON rows of the desk's store, as wrangler d1 execute --json prints them")
    rn.add_argument("--data", default="https://launch.theintelligence.company/data",
                    help="folder or address of snapshot.json and launches.json (default: the live site's)")
    rn.add_argument("--sql", help="write the statements that store the verdicts to this file")
    dg = sub.add_parser("digest", help="running counts of the reviews' causes by cause, site and country "
                                       "(launch/digest.py), from the published scores and change log, as Markdown")
    dg.add_argument("--data", help="read scores.json and changelog*.json from this folder, not the published site")
    dg.add_argument("--out", help="write here, not to standard output")
    pl = sub.add_parser("payloads", help="reference rates for upcoming launches with an unknown payload, from the "
                                         "published data -> history/payloads_source/ (git-ignored, private)")
    pl.add_argument("--data", help="read launches.json and snapshot.json from this folder instead of the site")
    pl.add_argument("--no-archive", action="store_true", help="skip the private-archive put of the payloads lane")
    sub.add_parser("timing", help="closure opening to launch, by site, from the built site/data/launches.json "
                                  "-> history/timing.json")
    ra = sub.add_parser("repeats", help="how often a repeated closure area named the payload series and the vehicle, "
                                        "by past launches -> history/repeat_cal.json")
    ra.add_argument("--launches", default=str(ROOT / "site" / "data" / "launches.json"),
                    help="the History list to read (default: the built site/data/launches.json)")
    rr = sub.add_parser("rerate", help="rebuild the repeat-area rates from every launch flown so far, back-test "
                                       "rebuilding against fixed rates, log before and after -> history/rerate_log.json")
    rr.add_argument("--launches", default=str(ROOT / "site" / "data" / "launches.json"),
                    help="the History list to read (default: the built site/data/launches.json)")
    rr.add_argument("--scores", default=str(ROOT / "data" / "scores.json"),
                    help="Launch's scored calls, read as a check (default: data/scores.json; skipped if missing)")
    rr.add_argument("--write", action="store_true",
                    help="append the run to the log, and write history/repeat_cal.json when the rebuild ships")
    nd = sub.add_parser("nodetime", help="node calibration baseline: the built site/data/launches.json and Orbit's "
                                         "active satellites -> history/node_cal.json")
    nd.add_argument("--sats", help="Orbit's sats.json, saved (default: read it from Orbit's site)")
    nd.add_argument("--stages", help="Orbit's sats-rd.json (rocket bodies and debris), saved (default: read it too)")
    nd.add_argument("--launches", default=str(ROOT / "site" / "data" / "launches.json"),
                    help="the History list to read (default: the built site/data/launches.json)")
    sub.add_parser("incbias", help="implied-inclination calibration samples, from the built site/data/launches.json "
                                   "-> history/inc_bias.json")
    n = sub.add_parser("nfc", help="NotamForChina: fetch its files at the pinned commit, or build history/nfc.json")
    n.add_argument("step", choices=["fetch", "build", "links"],
                   help="links: its list of forum thread links -> history/nsf_links.json")
    n.add_argument("--no-archive", action="store_true", help="skip the private-archive put after fetch or links")
    j = sub.add_parser("joey", help="Joey0609/notams: fetch its month files at the pinned commit, or build history/joey.json")
    j.add_argument("step", choices=["fetch", "build"])
    j.add_argument("--no-archive", action="store_true", help="skip the private-archive put after fetch")
    w = sub.add_parser("wayback", help="Internet Archive copies of FAA space-operations TFRs and NGA warnings")
    w.add_argument("step", choices=["fetch", "build"])
    w.add_argument("--since", help="fetch TFR detail pages listed from this date (YYYY-MM-DD) only; newest first")
    w.add_argument("--no-archive", action="store_true", help="skip the private-archive put after fetch")
    fo = sub.add_parser("forums", help="archived copies of forum launch threads (launch/forums.py): fetch captures, "
                        "or build history/<source>_wayback.json and history/reports/<source>-wayback.json")
    fo.add_argument("step", choices=["fetch", "build", "notams"],
                    help="notams: the NOTAM texts quoted in the held pages -> history/<source>_notams.json")
    fo.add_argument("--source", default="nsf", help="a registered forum (nsf, or a launch/forum_<name>.py)")
    fo.add_argument("--src", help="the raw folder (default history/forums_source/<source>, git-ignored)")
    fo.add_argument("--records", help="build: the History list to join to (default site/data/launches.json)")
    fo.add_argument("--since", help="build: leave out threads of launches before this day (YYYY-MM-DD)")
    fo.add_argument("--budget", type=int, help="fetch: stop after this many requests")
    fo.add_argument("--also", action="append", help="notams: another raw folder to read as well (repeatable)")
    fo.add_argument("--no-archive", action="store_true", help="skip the private-archive put after fetch")
    sw = sub.add_parser("seawarn", help="sea and coastal warnings read from held copies -> history/sea_warnings.json (launch/seawarn.py)")
    sw.add_argument("--mil", help="the folder of the Russian weekly Notices to Mariners (got.jsonl, text/)")
    sw.add_argument("--forum", action="append", metavar="NAME=DIR", help="a forum's raw folder (repeatable)")
    sw.add_argument("--seesat", help="SeeSat-L's raw folder (python -m launch.forum_seesat fetch)")
    sw.add_argument("--nga-only", action="store_true", help="only add the --nga warnings to the stored history/sea_warnings.json")
    sw.add_argument("--nga", help="Cordon's data/navarea_history.jsonl (NGA warnings Cordon kept, never pruned)")
    rt = sub.add_parser("retro", help="the change log's backfill (launch/retro.py) from LL2 pages read beforehand "
                                      "-> history/changelog_retro.json")
    rt.add_argument("ll2_dir", help="folder of LL2 `previous` pages in detailed mode (previous_*.json)")
    rt.add_argument("--launches", default=str(ROOT / "site" / "data" / "launches.json"),
                    help="the History list to join (default: the built site/data/launches.json)")
    rp = sub.add_parser("reports", help="add a research run's report records to history/reports/ (reports/2)")
    rp.add_argument("step", choices=["add"])
    rp.add_argument("file", help="JSON: a list of records, or {\"reports\": [...]}")
    rp.add_argument("--name", required=True, help="the record file's name: one per research run or source")
    rp.add_argument("--note", help="one line on where the records came from and how they were dated")
    so = sub.add_parser("social", help="hand-run readers of posts and pages about a launch (launch/social.py)")
    so.add_argument("source", choices=["faa", "spacex", "rocketlab", "casc", "cnsa", "isro", "when", "bsky"])
    so.add_argument("--picks", help="bsky: the picks file (accounts and picked posts)")
    so.add_argument("--cache", help="bsky: folder for the feed pages read (default data/raw/bluesky)")
    so.add_argument("args", nargs="*", help="faa: FIRST_DAY [LAST_DAY] (YYYY-MM-DD, UTC); when: post links")
    so.add_argument("--tie", action="append", default=[], help="NAME=LL2ID: the launch a name in the source is")
    so.add_argument("--out", help="write the records here (for `reports add`); default prints them")
    a = ap.parse_args(argv)
    if a.cmd == "digest":
        def get(name):
            if a.data:
                p = Path(a.data) / name
                return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
            body, _ = fetch.fetch("launch-digest", SITE_DATA + name, None, "json")
            return json.loads(body)
        text = digest.markdown(digest.digest(get("scores.json"), [get("changelog.json"), get("changelog-older.json")]))
        if a.out:
            Path(a.out).write_text(text, encoding="utf-8", newline="\n")
        else:
            sys.stdout.reconfigure(encoding="utf-8")
            print(text, end="")
        return 0
    if a.cmd == "retro":
        print("Change-log backfill:", build_retro(Path(a.ll2_dir), Path(a.launches)))
        return 0
    if a.cmd == "reports":
        try:
            print("Reports:", reports_add(Path(a.file), a.name, a.note))
        except ValueError as exc:
            print(exc)
            return 1
        return 0
    if a.cmd == "readernotes":
        from launch import readernotes
        def published(name: str) -> dict:
            web = a.data.startswith("https://")
            return json.loads(fetch.get(f"{a.data}/{name}") if web else (Path(a.data) / name).read_bytes())
        rows = json.loads(Path(a.rows).read_text(encoding="utf-8-sig"))
        if not readernotes.read(rows):
            print("No assessments have been sent.")
            return 0
        hist = json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8"))
        done = readernotes.run(rows, readernotes.Evidence(published("snapshot.json"), published("launches.json"),
                                                          {e["id"]: e for e in catalog.chart_events(hist)}))
        print(readernotes.report(done))
        if a.sql:
            Path(a.sql).write_text(readernotes.sql(done, fetch.now_utc()), encoding="utf-8", newline="\n")
        return 0
    if a.cmd == "social":
        if a.source == "faa" and not a.args:
            ap.error("social faa needs FIRST_DAY [LAST_DAY]")
        if a.source == "bsky" and not a.picks:
            ap.error("social bsky needs --picks FILE")
        res = run_bsky(Path(a.picks), Path(a.cache) if a.cache else None) if a.source == "bsky" else run_social(a.source, a.tie, *(a.args[:2] if a.source == "faa" else ()),
                         urls=a.args if a.source == "when" else None)
        if a.out:
            Path(a.out).write_text(dump(res), encoding="utf-8", newline="\n")
            print(f"Social {a.source}: {len(res.get('reports') or res.get('posts') or [])} records -> {a.out}")
        else:
            print(dump(res))
        return 0
    if a.cmd == "payloads":
        res = run_payloads(Path(a.data) if a.data else None, out=PAYLOADS_DIR)
        for r in res["results"]:
            print(f"{(r['net'] or '')[:16]}  {r['vehicle']} from {r['site']}  ({r['label']})")
            for s in r["steps"]:
                top = "; ".join(f"{x['class']} {x['k']}/{s['n']} ({x['lo']:.0%}-{x['hi']:.0%})" for x in s["series"][:4])
                print(f"    {s['step']}: n={s['n']}{'' if s['used'] else ' (too few, not used)'}  {top}")
        print("Payloads:", {k: v for k, v in res.items() if k != "results"}, "->", PAYLOADS_DIR)
        return 0 if a.no_archive else archive_lane("payloads")
    if a.cmd == "forums":
        return run_forums(a)
    if a.cmd == "seawarn":
        return run_seawarn(a)
    if a.cmd == "wayback":
        src = ROOT / "history" / "wayback_source"
        if a.step == "fetch":
            print("Wayback fetch:", wayback.fetch(src, log=lambda m: print(m, flush=True), since=a.since))
            return 0 if a.no_archive else archive_lane("copies")
        doc = wayback.build(src)
        print("Wayback build:", wayback.summary(doc))
        (ROOT / "history" / "wayback.json").write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
        return 0
    if a.cmd == "timing":
        recs = json.loads((ROOT / "site" / "data" / "launches.json").read_text(encoding="utf-8"))["records"]
        doc = {"rule": " ".join(timing.__doc__.split()), "sites": timing.by_site(recs)}
        print("Timing:", {k: (v["launches"], v["median_min"]) for k, v in doc["sites"].items()})
        (ROOT / "history" / "timing.json").write_text(dump(doc), encoding="utf-8", newline="\n")
        return 0
    if a.cmd == "repeats":
        src = json.loads(Path(a.launches).read_text(encoding="utf-8"))
        hist = json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8"))
        doc = {"rule": " ".join(repeats.__doc__.split()), "launches_read": src.get("generated_at"),
               **repeats.calibrate(src["records"], {e["id"]: e for e in catalog.chart_events(hist)})}
        print("Repeat areas:", {k: doc[k]["groups"] for k in ("payload_series", "vehicle")})
        (ROOT / "history" / "repeat_cal.json").write_text(dump(doc), encoding="utf-8", newline="\n")
        return 0
    if a.cmd == "rerate":
        src = json.loads(Path(a.launches).read_text(encoding="utf-8"))
        hist = json.loads((ROOT / "history" / "history.json").read_text(encoding="utf-8"))
        charted = {e["id"]: e for e in catalog.chart_events(hist)}
        cal_path, log_path = ROOT / "history" / "repeat_cal.json", ROOT / "history" / "rerate_log.json"
        old = json.loads(cal_path.read_text(encoding="utf-8")) if cal_path.exists() else None
        scores = json.loads(Path(a.scores).read_text(encoding="utf-8")) if Path(a.scores).exists() else None
        new = {"rule": " ".join(repeats.__doc__.split()), "launches_read": src.get("generated_at"),
               **repeats.calibrate(src["records"], charted)}
        entry = rerate.run(old, new, rerate.calls(src["records"], charted), scores, src.get("generated_at") or "")
        bt = entry["backtest"]
        print(f"Back-test from {bt['start']}: {bt['n']} calls, Brier fixed {bt['fixed']}, rebuilt {bt['refit']}")
        for k in entry["changed"]:
            print(f"  {k}: {entry['before'].get(k)} -> {entry['after'].get(k)}")
        print("Since the stored rates:", entry["since"], "| ledger:", entry["ledger"])
        print("Ships:" if entry["shipped"] else "Does not ship:", entry["why"])
        if a.write:
            log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else None
            log_path.write_text(dump(rerate.append(log, entry)), encoding="utf-8", newline="\n")
            if entry["shipped"]:
                cal_path.write_text(dump(new), encoding="utf-8", newline="\n")
        return 0
    if a.cmd == "nodetime":
        recs = json.loads(Path(a.launches).read_text(encoding="utf-8"))["records"]
        sats = json.loads(Path(a.sats).read_text(encoding="utf-8")) if a.sats else json.loads(
            fetch.get(nodetime.ORBIT_SATS))
        stages = json.loads(Path(a.stages).read_text(encoding="utf-8")) if a.stages else json.loads(
            fetch.get(nodetime.ORBIT_STAGES))
        samples = nodetime.backfill(recs, sats, timing.offset, stages)
        tim = json.loads((ROOT / "history" / "timing.json").read_text(encoding="utf-8"))["sites"]
        doc = {"rule": " ".join(nodetime.__doc__.split()), "sats_read": sats.get("read_at"),
               "stages_read": stages.get("read_at"), "samples": samples, "table": nodetime.calibrate(samples), "backtest": nodetime.backtest(samples, tim),
               "altitudes": estset.altitude_table(recs)}
        print("Node calibration:", len(samples), "samples;",
              {k: v["count"] for k, v in doc["table"].items() if v["usable"]}, doc["backtest"]["by_site"])
        (ROOT / "history" / "node_cal.json").write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
        return 0
    if a.cmd == "incbias":
        recs = json.loads((ROOT / "site" / "data" / "launches.json").read_text(encoding="utf-8"))["records"]
        doc = {"rule": " ".join(incbias.__doc__.split()), "fields": ["lon", "lat", "bearing", "inc"],
               "samples": incbias.samples(recs), "area_fields": ["lon", "lat", "bearing", "inc", "distance_nm"],
               "area_samples": incbias.area_samples(recs)}
        print("Inclination calibration:", len(doc["samples"]), "samples,", len(doc["area_samples"]), "area points")
        (ROOT / "history" / "inc_bias.json").write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
        return 0
    if a.cmd == "joey":
        src = ROOT / "history" / "joey_source"
        if a.step == "fetch":
            print("Joey0609/notams fetch:", joey.fetch(src))
            return 0 if a.no_archive else archive_lane("copies")
        doc = joey.build(src)
        print("Joey0609/notams build:", joey.summary(doc))
        (ROOT / "history" / "joey.json").write_text(dump(doc, compact=True), encoding="utf-8", newline="\n")
        lic = src / "LICENSE"
        if lic.exists():
            (ROOT / "history" / "JOEY-NOTAMS-LICENSE.txt").write_bytes(lic.read_bytes())
        return 0
    if a.cmd == "nfc":
        src = ROOT / "history" / "nfc_source"
        if a.step == "links":
            nsf.fetch(src)
            doc = nsf.build(src)
            print("NotamForChina forum links:", nsf.summary(doc))
            (ROOT / "history" / "nsf_links.json").write_text(dump(doc), encoding="utf-8", newline="\n")
            return 0 if a.no_archive else archive_lane("copies")
        if a.step == "fetch":
            print("NotamForChina fetch:", nfc.fetch(src))
            return 0 if a.no_archive else archive_lane("copies")
        doc = nfc.build(src)
        led = json.loads((ROOT / "history" / "ledger.json").read_text(encoding="utf-8"))
        led = led if isinstance(led, list) else led.get("launches", [])
        print("NotamForChina build:", nfc.join(doc, led), nfc.summary(doc))
        (ROOT / "history" / "nfc.json").write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False) + "\n",
                                                  encoding="utf-8")
        return 0
    if a.cmd == "history":
        r = build_history(Path(a.kml))
        print("History:", {k: r[k] for k in ("events", "areas", "sites", "recurring", "pads")})
        print(f"Sites: {r['sites_on_map']} on the map, {r['sites']} published {r['site_kinds']}, "
              f"{r['site_notes']} with a note (notes come from history/public_sites.json only).")
        print(f"Sites withheld: {sum(r['sites_withheld'].values())} {r['sites_withheld']}")
        if r["sites_not_listed"]:
            print("  Not on the allow-list, so not published (list each under its kind, or under 'held'):")
            for n in r["sites_not_listed"]:
                print("   -", n)
        if r["shapes_withheld"]:
            print(f"Event shapes withheld: {r['shapes_withheld']}")
        if any(r["events_withheld"].values()):
            print(f"Events withheld: {r['events_withheld']}")
        return 0
    if a.cmd == "pads":
        print("Pads:", build_pads(Path(a.lp_file)))
        return 0
    if a.cmd == "flights":
        gdir = Path(a.gcat_dir)
        doc = testareas.flights_doc((gdir / "launch.tsv").read_bytes(), (gdir / "sites.tsv").read_bytes())
        (ROOT / testareas.FLIGHTS).write_text(testareas.dump_flights(doc), encoding="utf-8", newline="\n")
        print(f"{testareas.FLIGHTS}: {len(doc['flights'])} flights from {len(doc['sites'])} sites, "
              f"GCAT as of {doc['gcat_updated']}")
        return 0
    if a.cmd == "backfill":
        print("Backfill:", (add_early_missiles if a.early_missiles else build_backfill)(Path(a.gcat_dir)))
        return 0
    if a.cmd == "collect":
        snap = collect(only=a.only)
        for lane, st in snap["lanes"].items():
            print(f"  {lane:6s} {st.get('status')}{' [last good copy]' if st.get('from_previous') else ''}"
                  f"{' (' + st['error'] + ')' if st.get('error') else ''}")
        from collections import Counter
        print(f"{len(snap.get('tfr') or [])} space-operations TFRs; {len(snap['areas'])} live areas; "
              f"{len((snap.get('orbit') or {}).get('upcoming') or [])} scheduled launches (Orbit), "
              f"{len((snap.get('schedule') or {}).get('records') or [])} (Launch); matches "
              f"{dict(Counter(m['level'] for m in snap['matches']))}")
        return 0 if any(s.get("status") == "ok" for s in snap["lanes"].values()) else 1
    if a.cmd == "build":
        print(f"Built site/ ({len(build_site())} files).")
        return 0
    if a.cmd == "backfill-reviews":
        new = backfill_reviews(Path(a.store), Path(a.data))
        for e in new:
            print(e["liftoff"], e["id"], e.get("label"), "listed" if not e.get("unlisted") else "not listed",
                  e.get("net"), e.get("net_precision"))
        print(f"history/predictions-recovered.json: {len(new)} launches added")
        return 0
    if a.cmd == "recover":
        doc = recover_predictions(Path(a.dir), a.since)
        print(f"history/predictions-recovered.json: {doc['n']} launches")
        return 0
    if a.cmd == "check":
        errs = check_all()
        for e in errs:
            print("  -", e)
        print(f"Launch check: {'PASS' if not errs else f'FAIL ({len(errs)} problems)'}")
        return 1 if errs else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
