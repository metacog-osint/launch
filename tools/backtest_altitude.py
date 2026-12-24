"""The estimated set's altitude basis (launch/estset.py, launch-1.73): the median mean altitude of the active satellites
already in the plane (nodetime.neighbours) against the median of past launches from the site in the same inclination
band (estset.altitude_table, history/node_cal.json). docs/validation/altitude.md.

    python tools/backtest_altitude.py SATS NODESETS

SATS is Orbit's /data/sats.json and NODESETS Launch's /data/node-sets.json, as read on the day. Two sets of launches:
A, each first catalogued set in NODESETS, truth its mean altitude; B, the calibration samples in history/node_cal.json
(each payload's active set carried back to liftoff), truth that payload's mean altitude in SATS. The plane is the
launch's own (inclination, and node at liftoff), then moved by 15 minutes of node and 0.7 degree of inclination, about
the plane row's own errors. A launch's own objects and anything launched later are left out of its neighbours. Only
launches where the site-and-band basis makes an estimate and at least estset.NEIGHBOUR_ALT_MIN neighbours are there
are compared."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from launch import estset, nodetime as nt  # noqa: E402

SHIFTS = ((0, 0.0), (15, 0.0), (-15, 0.0), (0, 0.7), (0, -0.7), (15, 0.7))   # node minutes, inclination degrees


def alt_of(n: float) -> float:
    return (nt.MU / (n * 2 * math.pi / 86400) ** 2) ** (1 / 3) - nt.RE


def main(sats_path: str, sets_path: str) -> None:
    sats = json.loads(Path(sats_path).read_text(encoding="utf-8"))
    ix = {f: i for i, f in enumerate(sats["fields"])}
    store = json.loads(Path(sets_path).read_text(encoding="utf-8"))
    cal = json.loads((ROOT / "history" / "node_cal.json").read_text(encoding="utf-8"))
    alts = cal["altitudes"]

    def neighbours(inc, node, t, tag):
        rows = [r for r in sats["rows"] if (r[ix["cospar"]] or "")[:8] < tag]   # earlier launches only
        nb = nt.neighbours(rows, sats["fields"], inc, node, node, t)
        return nb.get("altitude")

    A = []
    for s in store["sets"]:
        el, t = s["elements"], estset._dt(s["time"])
        A.append((s["launch"], t, s["site_name"], el["i"], nt.node_at(el, t), alt_of(el["n"])))
    by_tag: dict[str, list] = {}
    for r in sats["rows"]:
        by_tag.setdefault((r[ix["cospar"]] or "")[:8], []).append(r)
    B = []
    for s in cal["samples"]:
        rows = sorted(by_tag.get(s["launch"], []), key=lambda r: r[ix["cospar"]])
        if rows and s.get("inc") is not None and s.get("node") is not None:
            B.append((s["launch"], estset._dt(s["time"]), s["site"], s["inc"], s["node"], alt_of(float(rows[0][ix["n"]]))))

    for label, launches in (("A, first catalogued sets", A), ("B, calibration samples", B)):
        print(f"\n{label}: {len(launches)} launches")
        print("node min | inc deg | n | neighbours median |err| (bias) | site and band median |err| (bias)")
        for dnode, dinc in SHIFTS:
            nb_err, cur_err = [], []
            for tag, t, site, inc, node, truth in launches:
                cur = alts.get(f"{site}|{estset.band(nt.corridor(inc, True))}")
                if not cur or cur["hi"] - cur["lo"] > estset.MAX_SPREAD_KM:
                    continue
                nb = neighbours(inc + dinc, (node + dnode / nt.MIN_PER_DEG) % 360, t, tag)
                if not nb or nb["n"] < estset.NEIGHBOUR_ALT_MIN:
                    continue
                nb_err.append(nb["km"] - truth)
                cur_err.append(cur["km"] - truth)
            if nb_err:
                m = lambda xs: f"{median(abs(x) for x in xs):.0f} km ({median(xs):+.0f})"  # noqa: E731
                print(f"{dnode:+d} | {dinc:+.1f} | {len(nb_err)} | {m(nb_err)} | {m(cur_err)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
