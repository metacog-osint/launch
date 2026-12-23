"""Where past closure areas fell, per launch site: a grid the Live map can shade behind a new closure, so it can be
read against the site's history at a glance (data/dropheat.json).

Each launched record in History with a site contributes every closure area it carries: the charted notices joined to
it, the live closures it was tied to, and the notices NotamForChina, Joey0609/notams, the forums, sea and coastal
warnings, archived FAA TFRs and NGA warnings, and reviewed published copies put on it (the same areas the History
map draws for a launch). The map is cut into CELL_DEG cells; a cell counts each launch once when the centre of the
cell lies inside one of its areas (an area too small to hold a cell centre counts in the cell of its centroid).
A cell is kept when MIN_LAUNCHES or more of the site's launches had an area over it.

An area covering more than MAX_CELLS cells (about 25 square degrees) is left out and counted in `left_out`: those
are broad ocean hazard boxes and reentry areas that would shade half an ocean and hide the drop zones. GCAT gives no
stage or fairing impact areas, so none are added here. Counted from history, never a forecast: a shaded cell says
past closures fell there, not that a part fell there or that a new closure is for a launch.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict

CELL_DEG = 0.25
MAX_CELLS = 400
MIN_LAUNCHES = 2
_WRAP = round(360 / CELL_DEG)


def rings(r: dict, charted: dict) -> list[list]:
    """A record's closure rings, as site_src/hmap.js draws them for a launch."""
    out = [a.get("ring") for cid in r.get("chart") or [] for a in (charted.get(cid) or {}).get("areas") or []]
    out += [c.get("ring") for c in r.get("closures") or []]
    out += [n.get("ring") for n in r.get("nfc_notices") or []]
    for k in ("joey_notices", "forum_notices", "sea_notices", "archive_notices"):
        for n in r.get(k) or []:
            out += n.get("rings") or []
    out += [n.get("ring") for n in r.get("published_notices") or []]
    return [x for x in out if x and len(x) >= 3]


def _inside(x: float, y: float, ring: list) -> bool:
    c = False
    for i in range(len(ring)):
        x1, y1 = ring[i][0], ring[i][1]
        x2, y2 = ring[i - 1][0], ring[i - 1][1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def cells(ring: list) -> set[tuple[int, int]] | None:
    """The (lon index, lat index) cells whose centres lie in the ring; None when it covers more than MAX_CELLS.
    A ring across the antimeridian is read with its western longitudes moved east by 360 degrees."""
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    if max(xs) - min(xs) > 180:
        ring = [[x + 360 if x < 0 else x, y] for x, y in ((p[0], p[1]) for p in ring)]
        xs = [p[0] for p in ring]
    i0, i1 = math.floor(min(xs) / CELL_DEG), math.floor(max(xs) / CELL_DEG)
    j0, j1 = math.floor(min(ys) / CELL_DEG), math.floor(max(ys) / CELL_DEG)
    out = set()
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            if _inside((i + 0.5) * CELL_DEG, (j + 0.5) * CELL_DEG, ring):
                out.add((i, j))
                if len(out) > MAX_CELLS:
                    return None
    if not out:
        out.add((math.floor(sum(xs) / len(xs) / CELL_DEG), math.floor(sum(ys) / len(ys) / CELL_DEG)))
    # back into -180..180
    return {(i - _WRAP if (i + 0.5) * CELL_DEG > 180 else i, j) for i, j in out}


def build(records: list[dict], charted: dict) -> dict:
    """{"cell_deg", "max_cells", "min_launches", "sites": {site: {"launches", "areas", "left_out", "first", "last",
    "cells": [lon index, lat index, launches, ...]}}}. A cell's south-west corner is (index * cell_deg)."""
    by: dict[str, dict] = defaultdict(lambda: {"launches": 0, "areas": 0, "left_out": 0, "times": [], "n": Counter()})
    for r in records:
        if r.get("status") != "launched" or not r.get("site"):
            continue
        got: set = set()
        s = by[r["site"]]
        for ring in rings(r, charted):
            c = cells(ring)
            if c is None:
                s["left_out"] += 1
                continue
            s["areas"] += 1
            got |= c
        if got:
            s["launches"] += 1
            s["n"].update(got)
            if r.get("time"):
                s["times"].append(r["time"])
    sites = {}
    for name in sorted(by):
        s = by[name]
        keep = sorted((k, v) for k, v in s["n"].items() if v >= MIN_LAUNCHES)
        if not keep:
            continue
        sites[name] = {"launches": s["launches"], "areas": s["areas"], "left_out": s["left_out"],
                       "first": min(s["times"])[:10] if s["times"] else None,
                       "last": max(s["times"])[:10] if s["times"] else None,
                       "cells": [x for (i, j), v in keep for x in (i, j, v)]}
    return {"cell_deg": CELL_DEG, "max_cells": MAX_CELLS, "min_launches": MIN_LAUNCHES, "sites": sites}
