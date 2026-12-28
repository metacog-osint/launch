"""Uncertainty cones for estimated flight paths (launch-1.62).

Each scheduled launch's estimated path (catalog.live_paths(), catalog.fill_paths()) is drawn on the Live map inside a
cone: a wedge from the pad whose half-angle is how far off past estimates of the same kind were. The kinds (`basis_of()`):

    areas     the path runs through at least one live closure area (role "path")
    orbit     no closure area is on it; the listed orbit or inclination gives the heading
    vehicle   from flown history (`path.fallback`): the vehicle's last launch from this pad
    corridor  from flown history: the site's most-used corridor of charted closures
    site      from flown history: the most common bearing flown from this pad
    nearby    from flown history: the most common bearing at the nearest site of the same country
    unlisted  a closure with no listed launch, through the areas earlier launches used (unlistedpath.attach())

The widths are in history/path_cones.json, made by tools/backtest_cones.py from stored copies of data/launches.json and
data/scores.json (docs/validation/cones.md). Each is the error that QUANTILE of the back-tested estimates of that kind
fell within, rounded up to the whole degree, at least MIN_DEG and at most MAX_DEG. A kind with fewer than MIN_N
back-tested estimates takes the widest width measured: too few to say, so drawn as weak.

What a cone is not: a forecast, a hazard area or the path's ground track. It shows how far estimates of that kind have
been off; four in five past ones fell inside, so one in five did not. Display only: no prediction reads it.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

TABLE = Path(__file__).resolve().parent.parent / "history" / "path_cones.json"
QUANTILE = 0.8
MIN_DEG = 2
MAX_DEG = 60
MIN_N = 8
KINDS = ("areas", "orbit", "vehicle", "corridor", "site", "nearby", "unlisted")
WHAT = {
    "areas": "through its closure areas",
    "orbit": "from the listed orbit, no closure area on it",
    "vehicle": "from the vehicle's last launch from this pad",
    "corridor": "from the site's most-used charted corridor",
    "site": "from the most common bearing flown from this pad",
    "nearby": "from the nearest site of the same country",
    "unlisted": "for a closure with no listed launch",
}


def basis_of(r: dict) -> str | None:
    """The kind of estimate the record's path is (KINDS), or None when it has no path to draw."""
    p = r.get("path") or {}
    if p.get("az") is None or not p.get("nm") or not r.get("pad"):
        return None
    if p.get("fallback"):
        return p["fallback"] if p["fallback"] in KINDS else None
    if any(c.get("role") == "path" for c in (r.get("live") or {}).get("closures") or []):
        return "areas"
    return "orbit"


def quantile(xs: list[float], q: float = QUANTILE) -> float | None:
    """The q-quantile of xs, by linear interpolation between order statistics; None for none."""
    s = sorted(xs)
    if not s:
        return None
    k = (len(s) - 1) * q
    lo = math.floor(k)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def widths(errors: dict[str, list[float]]) -> dict[str, dict]:
    """{kind: {deg, n, measured}} from the absolute errors in degrees by kind. A kind under MIN_N takes the widest
    measured width (`measured` false)."""
    out = {}
    for k in KINDS:
        xs = [abs(x) for x in errors.get(k) or [] if x is not None]
        q = quantile(xs)
        if len(xs) >= MIN_N and q is not None:
            out[k] = {"deg": int(min(MAX_DEG, max(MIN_DEG, math.ceil(q - 1e-9)))), "n": len(xs), "measured": True}
    widest = max((v["deg"] for v in out.values()), default=MAX_DEG)
    for k in KINDS:
        if k not in out:
            out[k] = {"deg": widest, "n": len([x for x in errors.get(k) or [] if x is not None]), "measured": False}
    return out


def load(path: Path = TABLE) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def cone(kind: str, table: dict | None) -> dict | None:
    """{deg, by, n, measured} for a path of `kind` from the table (load()), or None when the table has no width for it."""
    w = ((table or {}).get("kinds") or {}).get(kind)
    return {"deg": w["deg"], "by": kind, "n": w["n"], "measured": w["measured"]} if w else None


def attach(recs: list[dict], table: dict | None) -> dict[str, int]:
    """Give each scheduled launch's path, and each provisional one's, `cone` {deg, by, n, measured} from the table
    (load()). Returns the count by kind."""
    n: dict[str, int] = {}
    for r in recs:
        if r.get("status") != "upcoming" and not r.get("provisional"):
            continue
        k = basis_of(r)
        c = cone(k, table) if k else None
        if not c:
            continue
        r["path"]["cone"] = c
        n[k] = n.get(k, 0) + 1
    return n
