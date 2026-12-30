"""The back-test rates the Method tab quotes, in one published file (data/method-rates.json), so the page states none of
its own. Each comes from the file that holds it: a call's chance and the words that explain it cannot drift apart.

  repeat   history/repeat_cal.json: right calls of the vehicle and payload series by how many earlier launches used the
           area ("1", "2+"), and of a payload series named by an overlapping area ("near")
  claims   claimcall.RATES: right calls from public claims, by what the claim rested on
  ties     docs/validation/backtest.json, part A1 (tools/backtest.py): the closures recorded on a scheduled launch,
           against what flew. Counts of closures, not of launches.

A rate is {k, n, rate}: right, cases, share. Standard library only, no request.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import claimcall

PATH = "data/method-rates.json"
SCHEMA = "launch-method-rates/1"
CAL, TIES = "history/repeat_cal.json", "docs/validation/backtest.json"
OUTCOMES = {"in_window": "flew in window", "outside": "flew outside window", "not_flown": "window passed, not flown",
            "pending": "pending"}


def _rate(x: dict | None) -> dict | None:
    return {"k": x["k"], "n": x["n"], "rate": x["rate"]} if x and x.get("n") else None


def _read(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def build(root: Path) -> dict:
    cal, bt = _read(root / CAL), _read(root / TIES)
    rep = {f: {g: _rate(((cal.get(f) or {}).get("groups") or {}).get(g)) for g in ("1", "2+")}
           for f in ("vehicle", "payload_series")}
    rep["near"] = _rate((cal.get("near_series") or {}).get("all"))
    a1 = (bt.get("summary") or {}).get("a1") or {}
    return {"schema": SCHEMA, "about": " ".join(__doc__.split()),
            "repeat": {"source": CAL, "launches_read": cal.get("launches_read"), **rep},
            "claims": {"source": "launch/claimcall.py", "reported": _rate(claimcall.RATES[claimcall.REPORTED]),
                       "worked_out": _rate(claimcall.RATES[claimcall.WORKED_OUT])},
            "ties": {"source": TIES, "read": (bt.get("inputs") or {}).get("launch-ledger.json"), "n": a1.get("n"),
                     **{k: (a1.get("outcomes") or {}).get(v, 0) for k, v in OUTCOMES.items()}}}
