"""How much two closure areas overlap: intersection over union (IoU), the share forum analysts read by eye when they
say a new area is "almost the same" as an old one.

Rings are [lon, lat] corners. Both are drawn on one flat plane in nautical miles, centred on their joint middle
(x = 60 * dlon * cos(lat0), y = 60 * dlat), which over a few hundred NM is close enough for a share. Where one of the
two is convex (most closure areas are) the intersection is exact (Sutherland-Hodgman, the convex one as the clip);
otherwise it is counted on a GRID x GRID lattice over the box both share.

Standard library only; no request.
"""
from __future__ import annotations

import math

GRID = 60


def _plane(a: list, b: list) -> tuple[list, list]:
    pts = [p for r in (a, b) for p in r]
    lat0 = sum(p[1] for p in pts) / len(pts)
    lon0 = pts[0][0]
    k = math.cos(math.radians(lat0))

    def f(r):
        out = [(60 * ((p[0] - lon0 + 540) % 360 - 180) * k, 60 * (p[1] - lat0)) for p in r]
        if len(out) > 1 and out[0] == out[-1]:
            out = out[:-1]
        return out
    return f(a), f(b)


def area(poly: list) -> float:
    """Signed shoelace area: positive counter-clockwise."""
    return 0.5 * sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))


def convex(poly: list) -> bool:
    sign = 0
    n = len(poly)
    for i in range(n):
        (x0, y0), (x1, y1), (x2, y2) = poly[i - 2], poly[i - 1], poly[i]
        c = (x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1)
        if abs(c) < 1e-12:
            continue
        s = 1 if c > 0 else -1
        if sign and s != sign:
            return False
        sign = s
    return True


def _clip(subject: list, clip: list) -> list:
    """Sutherland-Hodgman: `subject` cut to the convex `clip` (counter-clockwise)."""
    out = subject
    for i in range(len(clip)):
        (ax, ay), (bx, by) = clip[i - 1], clip[i]
        inp, out = out, []
        if not inp:
            break

        def side(p):
            return (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)
        for j in range(len(inp)):
            p, q = inp[j - 1], inp[j]
            sp, sq = side(p), side(q)
            if sq >= 0:
                if sp < 0:
                    t = sp / (sp - sq)
                    out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
                out.append(q)
            elif sp >= 0:
                t = sp / (sp - sq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def _inside(x: float, y: float, poly: list) -> bool:
    hit = False
    for i in range(len(poly)):
        (x0, y0), (x1, y1) = poly[i - 1], poly[i]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def _box(p: list) -> tuple[float, float, float, float]:
    xs, ys = [q[0] for q in p], [q[1] for q in p]
    return min(xs), min(ys), max(xs), max(ys)


def iou(a: list, b: list) -> float:
    """Intersection over union of two rings, 0 to 1."""
    if not a or not b or len(a) < 3 or len(b) < 3:
        return 0.0
    pa, pb = _plane(a, b)
    if len(pa) < 3 or len(pb) < 3:
        return 0.0
    aa, ab = abs(area(pa)), abs(area(pb))
    if aa <= 0 or ab <= 0:
        return 0.0
    ba, bb = _box(pa), _box(pb)
    x0, y0, x1, y1 = max(ba[0], bb[0]), max(ba[1], bb[1]), min(ba[2], bb[2]), min(ba[3], bb[3])
    if x0 >= x1 or y0 >= y1:
        return 0.0
    if convex(pb) or convex(pa):
        subject, clip = (pa, pb) if convex(pb) else (pb, pa)
        if area(clip) < 0:
            clip = clip[::-1]
        inter = min(abs(area(_clip(subject, clip))), aa, ab)
    else:
        dx, dy = (x1 - x0) / GRID, (y1 - y0) / GRID
        k = sum(1 for i in range(GRID) for j in range(GRID)
                if _inside(x0 + (i + 0.5) * dx, y0 + (j + 0.5) * dy, pa)
                and _inside(x0 + (i + 0.5) * dx, y0 + (j + 0.5) * dy, pb))
        inter = min(k * dx * dy, aa, ab)
    union = aa + ab - inter
    return inter / union if union > 0 else 0.0
