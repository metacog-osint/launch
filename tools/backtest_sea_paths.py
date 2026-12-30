"""Back-test: sea warnings and forum-quoted notices as areas of a flown launch's path (launch/catalog.py infer_path()),
replayed on the History list.

    python tools/backtest_sea_paths.py run STATE_DIR --out ROWS.json
    python tools/backtest_sea_paths.py report ROWS.json

`run`: STATE_DIR holds one run's `snapshot.json` and `ledger.json` (the private archive's `state` lane). The site index
is built ten times from them with this checkout's history files and code (tools/launch.py index_from()), with the
switches in catalog.py set five ways (VARIANTS), each with OWN_INC on and off:

- `without`: SEA_FORUM_AREAS off. The sea and coastal warnings (history/sea_warnings.json) and the forum-quoted NOTAM
  texts (history/nsf_notams.json, nk_notams.json) joined to a launch are drawn and listed only, as before launch-1.85.
- `with`: every state's areas are areas of the launch's path as well, a sea warning tied by its window and place, a
  forum notice by its NOTAM number or else its window. `sea` and `forum` take one source alone.
- `ru`: only the notices Russia issued (RU_ONLY), the rule every build uses since launch-1.85.
- `catalog.OWN_INC`: on, a flown launch's path is estimated with its own inclination (GCAT's), as in every build. Off,
  it is estimated without it (leave-one-out), so it falls back to what a launch with no listed payload gets: the last
  launch of its programme or vehicle from the site, flown before it, and its areas.

Every flown GCAT launch to orbit with an inclination and a path is written out with its path in each build, and the
sea warnings and forum notices with areas it carries (the only launches whose own areas the switches change).

`report`: for each OWN_INC setting and each variant, the end error of each path, which is the path's heading at its
end against the heading over the ground GCAT's inclination gives there (predictions.end_heading() and PATH_DEG, the
rule data/scores.json scores paths by), without the areas and with them, on the launches that carry such areas, split
at 2020, and the ones that changed. Results: docs/validation/sea-forum-paths.md.

What it cannot show: the history files are today's, so the warnings, the forum quotes and an earlier launch's
inclination are the ones known now; a warning's join to its launch was made with the launch's GCAT time, which a
scheduled launch only has as its listed time.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from launch import catalog as C  # noqa: E402
from launch import predictions as PR  # noqa: E402


def _launch_tool():
    spec = importlib.util.spec_from_file_location("launch_tool", ROOT / "tools" / "launch.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _carries(r: dict) -> dict:
    """The sea warnings and forum notices with areas on a record (what SEA_FORUM_AREAS adds)."""
    sea = [w["id"] for w in r.get("sea_notices") or []]    # every stored warning has an area (ring or point)
    forum = [n["id"] for n in r.get("forum_notices") or [] if n.get("rings")]
    ru = [w["id"] for w in r.get("sea_notices") or [] if w.get("issuing_state") == "RU"] + [
        n["id"] for n in r.get("forum_notices") or [] if n.get("rings") and n.get("issuing_state") == "RU"]
    return {"sea": sea, "forum": forum, "ru": ru}


VARIANTS = ("without", "with", "sea", "forum", "ru")   # no such areas; both sources; sea warnings alone; forum notices
#                                                      alone; both, only the notices Russia issued
NAMES = {"with": "Sea warnings and forum notices", "sea": "Sea warnings alone", "forum": "Forum notices alone",
         "ru": "Sea warnings and forum notices that Russia issued"}


def run(state: Path) -> list[dict]:
    tool = _launch_tool()
    snap = json.loads((state / "snapshot.json").read_text(encoding="utf-8"))
    ledger = json.loads((state / "ledger.json").read_text(encoding="utf-8"))
    rows: dict[str, dict] = {}
    keep = C.OWN_INC, C.SEA_FORUM_AREAS, C.SEA_ONLY, C.FORUM_ONLY, C.RU_ONLY
    try:
        for own in (True, False):
            for extra in VARIANTS:
                C.OWN_INC, C.SEA_FORUM_AREAS = own, extra != "without"
                C.SEA_ONLY, C.FORUM_ONLY, C.RU_ONLY = extra == "sea", extra == "forum", extra == "ru"
                index, _ = tool.index_from(ROOT, snap, ledger)
                n = 0
                for r in index["records"]:
                    p = r.get("path") or {}
                    if r.get("status") != "launched" or not r.get("gcat") or not r.get("inc") or not p:
                        continue
                    n += 1
                    x = rows.setdefault(r["id"], {"id": r["id"], "label": r.get("label"), "site": r.get("site"),
                                                  "pad": r["pad"], "inc": r["inc"], "time": r.get("time"),
                                                  **_carries(r), "paths": {}})
                    x["paths"][f"{'own' if own else 'loo'}-{extra}"] = {
                        k: p.get(k) for k in ("az", "nm", "via", "basis")}
                print(f"own inclination {own}, sea and forum areas {extra}: {n} flown paths", file=sys.stderr)
    finally:
        C.OWN_INC, C.SEA_FORUM_AREAS, C.SEA_ONLY, C.FORUM_ONLY, C.RU_ONLY = keep
    return list(rows.values())


def _end(x: dict, p: dict | None) -> float | None:
    if not p:
        return None
    e = PR.end_heading(x["pad"], p)
    flew = PR._flown_heading(x["inc"], e["at"][1], e["value"], None)
    return None if flew is None else C._adiff(e["value"], flew)


def report(rows: list[dict]) -> str:
    out = []
    for mode, name in (("loo", "Own inclination withheld (leave-one-out)"), ("own", "Own inclination used (as on History)")):
      for v in ("with", "sea", "forum", "ru"):
        sub = [x for x in rows if (x["ru"] if v == "ru" else (x["sea"] and v != "forum") or (x["forum"] and v != "sea"))]
        b = [(x, _end(x, x["paths"].get(f"{mode}-without")), _end(x, x["paths"].get(f"{mode}-{v}"))) for x in sub]
        b = [t for t in b if t[1] is not None and t[2] is not None]
        hit0, hit1 = sum(e <= PR.PATH_DEG for _, e, _ in b), sum(e <= PR.PATH_DEG for _, _, e in b)
        changed = [t for t in b if (t[0]["paths"][f"{mode}-without"]["az"], t[0]["paths"][f"{mode}-without"].get("via"))
                   != (t[0]["paths"][f"{mode}-{v}"]["az"], t[0]["paths"][f"{mode}-{v}"].get("via"))]
        n = len(b)
        out += [f"### {name}: {NAMES[v]}", "",
                f"| | n | End within {PR.PATH_DEG:g} deg | Median end error |", "|---|---|---|---|",
                f"| Before | {n} | {hit0} ({hit0 / n:.0%}) | {median(e for _, e, _ in b):.1f} |" if n else "| Before | 0 | | |",
                f"| After | {n} | {hit1} ({hit1 / n:.0%}) | {median(e for _, _, e in b):.1f} |" if n else "| After | 0 | | |",
                "", f"{len(changed)} of {n} paths changed; better {sum(e1 < e0 - 0.05 for _, e0, e1 in changed)}, "
                f"worse {sum(e1 > e0 + 0.05 for _, e0, e1 in changed)}; crossed the {PR.PATH_DEG:g} deg line: "
                f"{sum(e0 > PR.PATH_DEG >= e1 for _, e0, e1 in changed)} in, {sum(e1 > PR.PATH_DEG >= e0 for _, e0, e1 in changed)} out.",
                "", "; ".join(f"{what}: {sum(e0 <= PR.PATH_DEG for _, e0, _ in h)} before, "
                              f"{sum(e1 <= PR.PATH_DEG for _, _, e1 in h)} after, of {len(h)}"
                              for what, h in (("launches before 2020", [t for t in b if (t[0]["time"] or "") < "2020"]),
                                              ("from 2020", [t for t in b if (t[0]["time"] or "") >= "2020"]))) + ".",
                "", "| Launch | Site | Inc | Sea / forum | Before: heading, end error | After |", "|---|---|---|---|---|---|"]
        for x, e0, e1 in sorted(changed, key=lambda t: t[0]["time"] or ""):
            p0, p1 = x["paths"][f"{mode}-without"], x["paths"][f"{mode}-{v}"]
            out.append(f"| {x['id']} {(x['label'] or '')[:40]} | {x['site']} | {x['inc']:g} | {len(x['sea'])} / "
                       f"{len(x['forum'])} | {p0['az']:g}, {e0:.1f} | {p1['az']:g}, {e1:.1f} |")
        out.append("")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("state", type=Path)
    r.add_argument("--out", type=Path, required=True)
    c = sub.add_parser("report")
    c.add_argument("rows", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        rows = run(a.state)
        a.out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(rows)} launches to {a.out}", file=sys.stderr)
        return 0
    print(report(json.loads(a.rows.read_text(encoding="utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
