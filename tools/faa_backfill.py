#!/usr/bin/env python3
"""Backfill of the FAA Command Center operations plans (launch/social.py), for .github/workflows/faa-backfill.yml.

    python tools/faa_backfill.py fetch 2024-01-01 2024-12-31 --out plans-2024.json
    python tools/faa_backfill.py tie plans-*.json --out history/reports/faa-plan-backfill.json

`fetch` reads one advisory list a day and each operations plan on it, a request a second, keeps the raw pages in
data/raw and writes the parsed launch blocks. `tie` ties each plan line to a past Launch Library 2 launch by site
and window (release `ledger`) and writes a record file of history/reports/. A record is a report, never a match.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from launch import fetch, ll2ledger, reports, social   # noqa: E402

NAME = "faa-plan-backfill"


def _read(source: str, url: str, raw: Path, getter, pause: float, sleep) -> bytes | None:
    """One page, or None after three tries."""
    for wait in (0, 30, 120):
        sleep(pause + wait)
        try:
            return fetch.fetch(source, url, raw, "html", getter=getter, gz=True)[0]
        except (OSError, ValueError) as exc:
            print(f"::warning::{source}: {type(exc).__name__}")
    return None


def fetch_plans(first: str, last: str, raw: Path, getter=None, pause: float = 1.0, sleep=time.sleep) -> dict:
    """{"plans": [...], "failed": [urls]} for the advisories sent from `first` to `last` (UTC days)."""
    day, end = datetime.strptime(first, "%Y-%m-%d"), datetime.strptime(last, "%Y-%m-%d")
    plans, failed = [], []
    while day <= end:
        url = social.FAA_LIST.format(day=day.strftime("%Y-%m-%d"))
        body = _read("faa-atcscc-list", url, raw, getter, pause, sleep)
        if body is None:
            failed.append(url)
        for plan in social.faa_plan_list(body) if body is not None else []:
            page = _read("faa-atcscc-plan", plan["url"], raw, getter, pause, sleep)
            if page is None:
                failed.append(plan["url"])
            else:
                plans.append({**plan, "launches": social.faa_launches(page)})
        if day.day == 1:
            print(f"{day:%Y-%m}: {len(plans)} plans so far, {len(failed)} pages failed", flush=True)
        day += timedelta(days=1)
    return {"first": first, "last": last, "plans": plans, "failed": failed}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("first")
    f.add_argument("last")
    f.add_argument("--out", required=True)
    t = sub.add_parser("tie")
    t.add_argument("files", nargs="+")
    t.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        doc = fetch_plans(a.first, a.last, ROOT / "data" / "raw")
        Path(a.out).write_text(json.dumps(doc), encoding="utf-8")
        print(f"{len(doc['plans'])} plans, {len(doc['failed'])} pages failed")
        return 1 if not doc["plans"] else 0
    docs = [json.loads(Path(p).read_text(encoding="utf-8")) for p in a.files]
    plans = [p for d in docs for p in d["plans"]]
    launches = json.loads(fetch.get(ll2ledger.PUBLIC_URL, 120))["launches"]
    records, counts = social.faa_past(plans, launches)
    failed = sum(len(d["failed"]) for d in docs)
    note = (f"FAA Command Center operations plan advisories sent {min(d['first'] for d in docs)} to "
            f"{max(d['last'] for d in docs)} (UTC): {len(plans)} plans read, {failed} pages not read. Plan lines are "
            f"tied to past Launch Library 2 launches by site and window ({counts['tied']} of {counts['listings']} "
            f"listings tied); one record for each change of a tied launch's line")
    out = reports.add(None, records, NAME, fetch.now_utc(), note)
    rows = ",\n".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in out.pop("reports"))
    head = json.dumps(out, ensure_ascii=False, separators=(",", ":"))[:-1]
    Path(a.out).write_text(f'{head},"reports":[\n{rows}\n]}}\n', encoding="utf-8", newline="\n")
    print(note + f"; {out['n']} records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
