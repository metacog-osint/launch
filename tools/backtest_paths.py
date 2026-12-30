"""Back-test of scheduled launches' paths through their live closure areas (launch/catalog.py live_paths()), replayed
on stored runs.

    python tools/backtest_paths.py run STATE_DIR [STATE_DIR ...] --out PATHS.json [--ids ID ...]
    python tools/backtest_paths.py compare BEFORE.json AFTER.json --launches LAUNCHES.json [--scores SCORES.json]
    python tools/backtest_paths.py branches LAUNCHES.json

`branches`: the branch of an inclination a path from the inclination alone takes (catalog.corridor_branches()),
leave-one-out on a stored copy of data/launches.json. Each flown launch to orbit whose own closure areas set its
path (`path.pts`), with an inclination that allows two headings from its pad, is read as if it had only its
inclination: the branch choose() takes (the pad's charted corridors, the site's usual direction, else north-going,
assumed) against catalog.flown_branch() from the launches flown before it, scored on which branch its own areas' first
bearing lies nearer. Only launches where choose() would have to assume count for the change.

`run`: each STATE_DIR holds one run's data/snapshot.json and data/ledger.json as `snapshot.json` and `ledger.json`
(the private archive's `state` lane keeps both for every run). The site index is built from them with this checkout's
history files and code (tools/launch.py index_from(), build_site's first half), and every scheduled launch with live
closure rows is written out: its path (heading, length, the points it runs through, basis) and each row's role and
reason. Run it once with the code before a change (a checkout of the base commit) and once after.

`compare`: the two runs side by side, for each launch in both. Measured two ways, as tools/backtest_fallback.py does:
`end`, the path's heading at its end against the heading over the ground the flown inclination (GCAT's, in
LAUNCHES.json, a stored copy of data/launches.json) gives there, the rule data/scores.json scores paths by (PATH_DEG,
the nearer of the north- and south-going headings); `first`, the first bearing from the pad against the launch's
flown path's first bearing in LAUNCHES.json (a flown launch drawn through its own areas). A launch GCAT does not list
yet has neither: its first bearings are shown.

What it cannot show: the history files are today's, so an earlier launch's path, a site's corridor and the
inclination calibration can hold what was learnt after the run; the stored state is the one written at the end of the
run that froze the reading.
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


def run(states: list[Path], ids: set[str] | None, every: bool = False) -> list[dict]:
    """The scheduled launches with live closure rows of each stored run; `every`: also each other record's path
    (`history` rows: id, status, first bearing, heading, points), for what a change does to the History tab."""
    tool, out = _launch_tool(), []
    for d in states:
        snap = json.loads((d / "snapshot.json").read_text(encoding="utf-8"))
        ledger = json.loads((d / "ledger.json").read_text(encoding="utf-8"))
        index, _ = tool.index_from(ROOT, snap, ledger)
        for r in index["records"] if every else []:
            p = r.get("path") or {}
            if p and not ((r.get("live") or {}).get("closures") and r.get("status") == "upcoming"):
                out.append({"state": d.name, "history": True, "id": r["id"], "status": r.get("status"),
                            "site": r.get("site"), "pad": r.get("pad"), "first": round(C._expected_az(r), 1),
                            "path": {k: p.get(k) for k in ("az", "nm", "via", "basis")}})
        for r in index["records"]:
            rows = (r.get("live") or {}).get("closures") or []
            if r.get("status") != "upcoming" or not rows or (ids and r["id"] not in ids):
                continue
            p = r.get("path") or {}
            out.append({"state": d.name, "at": snap.get("generated_at"), "id": r["id"], "label": r.get("label"),
                        "site": r.get("site"), "pad": r.get("pad"), "time": r.get("time"),
                        "path": {k: p.get(k) for k in ("az", "nm", "via", "basis", "fallback", "borrowed")} if p else None,
                        "first": round(C._expected_az(r), 1) if p else None,
                        "through": [x["area"] for x in rows if x.get("role") == "path"],
                        "rows": [{k: x.get(k) for k in ("area", "nm", "azimuth", "level", "role", "why")} for x in rows]})
        print(f"{d.name}: {sum(1 for x in out if x['state'] == d.name)} scheduled launches with live closures",
              file=sys.stderr)
    return out


def _errors(rec: dict | None, pad, p: dict | None) -> tuple[float | None, float | None]:
    """(end, first) errors of the path `p` against the flown record `rec`, degrees; None where not measurable."""
    if not p or not rec:
        return None, None
    end = first = None
    if rec.get("inc"):
        e = PR.end_heading(pad, p)
        flew = PR._flown_heading(rec["inc"], e["at"][1], e["value"], None)
        end = None if flew is None else C._adiff(e["value"], flew)
    if (rec.get("path") or {}).get("pts"):
        first = C._adiff(C._expected_az({"pad": pad, "path": p}), C._expected_az(rec))
    return end, first


def compare(before: list[dict], after: list[dict], launches: dict, scores: dict | None) -> str:
    """A Markdown table of each launch's last stored run before and after, and the totals."""
    by_ll2 = {r.get("ll2"): r for r in launches["records"] if r.get("ll2") and r.get("status") == "launched"}
    scored = {}
    for x in (scores or {}).get("launches") or []:
        row = next((r for r in x["rows"] if r["key"] == "path"), None)
        if row:
            scored[x["record"]] = row
    key = lambda x: (x["id"], x["state"])  # noqa: E731
    h0 = {key(x): x for x in before if x.get("history")}
    h1 = [x for x in after if x.get("history")]
    before, after = [x for x in before if not x.get("history")], [x for x in after if not x.get("history")]
    b = {key(x): x for x in before}
    lines = ["| State | Launch | Site | Before | After | End error before / after | First error before / after |",
             "|---|---|---|---|---|---|---|"]
    tot = {"before": [], "after": []}
    changed = 0
    for x in sorted(after, key=lambda x: (x["at"] or "", x["id"])):
        y = b.get(key(x))
        if not y:
            continue
        rec = by_ll2.get(x["id"].split(":", 1)[-1])
        e0, f0 = _errors(rec, y["pad"], y["path"])
        e1, f1 = _errors(rec, x["pad"], x["path"])
        same = (y["path"] or {}).get("az") == (x["path"] or {}).get("az") and (y["path"] or {}).get("via") == (x["path"] or {}).get("via")
        changed += not same
        if rec and rec.get("inc"):
            tot["before"].append(e0)
            tot["after"].append(e1)

        def az(z):
            return "none" if not z["path"] else f"{z['first']:g}° → {z['path']['az']:g}°"

        def fmt(v):
            return "-" if v is None else f"{v:.1f}"
        lines.append(f"| {x['state'][:13]} | {(x['label'] or x['id'])[:48]} | {x['site']} | {az(y)} | "
                     f"{az(x)}{'' if same else ' (changed)'} | {fmt(e0)} / {fmt(e1)} | {fmt(f0)} / {fmt(f1)} |")

    def summary(name, errs):
        made = [e for e in errs if e is not None]
        if not made:
            return f"- {name}: no path measured"
        hits = sum(e <= PR.PATH_DEG for e in made)
        return (f"- {name}: {len(made)} measured, {hits} within {PR.PATH_DEG:g}° ({hits / len(made):.0%}), median end "
                f"error {median(made):.1f}°")
    return "\n".join(lines + ["", f"{changed} of {len(after)} paths changed.",
                              summary("before", tot["before"]), summary("after", tot["after"])]
                     + (history_lines(h0, h1, launches) if h0 and h1 else []))


def history_lines(h0: dict, h1: list[dict], launches: dict) -> list[str]:
    """The other records whose path changed, and for the flown ones the end error before and after."""
    flown = {r["id"]: r for r in launches["records"] if r.get("status") == "launched"}
    out = ["", "| Record | Site | Before | After | End error before / after |", "|---|---|---|---|---|"]
    n = 0
    for x in h1:
        y = h0.get((x["id"], x["state"]))
        if not y or (y["path"]["az"] == x["path"]["az"] and y["path"].get("via") == x["path"].get("via")):
            continue
        n += 1
        e0 = e1 = None
        rec = flown.get(x["id"])
        if rec and rec.get("inc"):
            e0 = _errors({"inc": rec["inc"]}, y["pad"], y["path"])[0]
            e1 = _errors({"inc": rec["inc"]}, x["pad"], x["path"])[0]
        f = lambda v: "-" if v is None else f"{v:.1f}"  # noqa: E731
        out.append(f"| {x['id']} | {x['site']} | {y['first']:g}° → {y['path']['az']:g}° | "
                   f"{x['first']:g}° → {x['path']['az']:g}° | {f(e0)} / {f(e1)} |")
    return out + ["", f"{n} of {len(h1)} other records' paths changed."]


def branches(launches: dict) -> str:
    """The leave-one-out branch table (see the module's docstring)."""
    recs = sorted((r for r in launches["records"] if r.get("time")), key=lambda r: r["time"])
    flown = [{"pad": r["pad"], "time": r["time"], "id": r["id"], "inc": r.get("inc"),
              "az": [C.history.bearing(r["pad"][1], r["pad"][0], y, x) for x, y in r["path"]["pts"]]}
             for r in recs if r.get("status") == "launched" and r.get("pad") and (r.get("path") or {}).get("pts")
             and not C.coarse_site(r)]
    pat = json.loads((ROOT / "history" / "patterns.json").read_text(encoding="utf-8"))
    sites = {s["name"]: s for s in launches.get("sites") or []}
    bands = C.site_bands(pat.get("corridors") or [], sites)
    tally: dict[str, list[int]] = {}
    rows = []
    for r in recs:
        if r.get("status") != "launched" or not r.get("inc") or not (r.get("path") or {}).get("pts") or C.coarse_site(r):
            continue
        opts, direct = C.branches(r["pad"][1], r["inc"])
        if not direct or len(opts) < 2 or C._adiff(opts[0], opts[1]) < 2 * C.SPREAD_DEG:
            continue
        own = C._expected_az(r)
        truth = min(opts, key=lambda o: C._adiff(o, own))
        if C._adiff(truth, own) > C.CORRIDOR_DEG:
            continue        # its own first bearing is near neither branch: a dog-leg, nothing to score a branch by
        old, how = C.choose(opts, bands.get(r.get("site") or "", []), r.get("site"), polar=r["inc"] >= 80)
        got = C.flown_branch(r["pad"], r["inc"], r["time"], flown, skip=r["id"])
        new = got[0] if got and how == C.ASSUMED else old
        key = "assumed" if how == C.ASSUMED else "decided by choose()"
        t = tally.setdefault(key, [0, 0, 0, 0, 0])
        t[0] += 1
        t[1] += C._adiff(old, truth) < 1
        t[2] += C._adiff(new, truth) < 1
        t[3] += bool(got)
        t[4] += bool(got) and C._adiff(got[0], truth) < 1
        if how == C.ASSUMED and C._adiff(old, new) >= 1:
            rows.append(f"| {r['id']} | {r.get('site')} | {r['inc']:g} | {own:.0f}° | {old:.1f}° | {new:.1f}° | "
                        f"{'right' if C._adiff(new, truth) < 1 else 'wrong'} |")
    out = ["| Launches | n | Right branch before | Right branch after | Flown branch found | ... and right |",
           "|---|---|---|---|---|---|"]
    for k, (n, b, a, g, gr) in sorted(tally.items()):
        out.append(f"| {k} | {n} | {b} ({b / n:.0%}) | {a} ({a / n:.0%}) | {g} | {gr} ({gr / g:.0%}) |" if g else
                   f"| {k} | {n} | {b} ({b / n:.0%}) | {a} ({a / n:.0%}) | 0 | |")
    return "\n".join(out + ["", "| Launch | Site | Inc | Own first bearing | Before | After | After is |",
                             "|---|---|---|---|---|---|---|"] + rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("states", nargs="+", type=Path)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--ids", nargs="*")
    r.add_argument("--every", action="store_true", help="also every other record's path (History)")
    c = sub.add_parser("compare")
    c.add_argument("before", type=Path)
    c.add_argument("after", type=Path)
    c.add_argument("--launches", type=Path, required=True)
    c.add_argument("--scores", type=Path)
    br = sub.add_parser("branches")
    br.add_argument("launches", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "branches":
        print(branches(json.loads(a.launches.read_text(encoding="utf-8"))))
        return 0
    if a.cmd == "run":
        rows = run(a.states, set(a.ids) if a.ids else None, a.every)
        a.out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(rows)} rows to {a.out}", file=sys.stderr)
        return 0
    load = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    print(compare(load(a.before), load(a.after), load(a.launches), load(a.scores) if a.scores else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
