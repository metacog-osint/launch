"""Offline back-test of Launch's closure joins and its vehicle and payload precedent.

Reads only stored copies, makes no request:
  --launches  the site's data/launches.json (the History list, with each launch's notices)
  --release   a folder holding release `ledger`'s launch-ledger.json, ll2-ledger.json and nms-closures.json
  history/joey.json, history/history.json, history/patterns.json, history/ledger.json, history/inc_bias.json (repo)

Three parts, each with its own ground truth, written to docs/validation/backtest.md and backtest.json:

A. Live joins against what flew. A1: every closure the live ledger recorded on a scheduled launch (launch-ledger.json
   `closures`) is checked against the launch's own flown record in the LL2 ledger: flew inside the closure's window,
   flew outside it, or has not flown; and whether another flown launch fits the window from a pad nearer the area
   (a possible wrong join). Lead time: launch time less the time the join was first recorded, and less the notice's
   issue time where the NMS ledger has it. A2: the NMS closure ledger replayed through live.match against every
   flown LL2 launch at its real launch time (the schedule assumed right), so the matcher itself is measured: launches
   with at least one time-and-place area, areas placed on one launch, on several, on none; and, where the notice's own
   text names the vehicle or the mission (live.named_in), whether the match is that launch.
B. The window join rule (catalog.joey_window_join, also the rule NGA warnings follow) against independent labels: a
   Joey0609 notice that NotamForChina or the charted notices list for a launch (join "by notam") is joined again by
   window and place alone, and the result compared with the listed launch.
C. Precedent, walk-forward: for each past orbital launch with notice areas, only earlier launches are used.
   Vehicle: ranked by count from the same site (pad within payloads.SITE_NM), then narrowed by the inclination the
   launch's farthest area implies (incbias), then by closure signature (payloads.SIG_NM). Payload series, the vehicle
   given: payloads.step's classes for the same steps (with payloads.TAU_YEARS' recency weights). Top 1 and top 3, by
   country and site; multi-class Brier.
C2. Payload series, every orbital launch with an earlier known launch of its vehicle and site (no notice needed):
   counts against recency weights at each of TAUS, then batch runs and the series' cadence on top of
   payloads.TAU_YEARS. Paired Brier gains with standard errors, by year and site, and a site-by-year cluster
   bootstrap, as launches of one series come in batches and are not independent.

What this cannot show: A1 and A2 cover only the NMS ledger's span (from 18 Nov 2026); B's labels come from the
sources' own lists, which are not complete; C's inclination table (history/inc_bias.json) was built on the whole
history, the launch itself included, so C's inclination step is slightly optimistic.

    python tools/backtest.py --launches DIR/launches.json --release DIR [--out docs/validation]
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from launch import catalog, history, incbias, live, nms, notam, payloads, programs  # noqa: E402

VERSION = "backtest-1.4"
CN_SEA = ("sea", "yellow", "haiyang", "yangjiang", "rizhao", "east china")
CN_COAST = ("wenchang", "hainan")


def _dt(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None
    except (ValueError, AttributeError):
        return None


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def region(country: str | None, site: str | None) -> str:
    """The groups the report is read by: China inland, coastal and sea; Russia; North Korea; Iran; US; other."""
    s = (site or "").lower()
    if country == "CN":
        if any(w in s for w in CN_SEA):
            return "China sea"
        if any(w in s for w in CN_COAST):
            return "China coastal"
        return "China inland"
    return {"RU": "Russia", "SU": "Russia", "KP": "North Korea", "IR": "Iran", "US": "US"}.get(country or "", "other")


def _rate(k: int, n: int) -> str:
    return f"{k}/{n} ({100 * k / n:.0f}%)" if n else "0/0"


def _med(xs):
    return round(statistics.median(xs), 1) if xs else None


# ---------------------------------------------------------------- A. live joins
def _ll2_flown(ll2: dict) -> dict:
    return {x["id"]: x for x in ll2.get("launches") or []
            if (x.get("status") or "") in ("Success", "Failure", "Partial Failure") and x.get("net")}


def part_a1(led: dict, ll2: dict, nms_doc: dict) -> dict:
    flown = _ll2_flown(ll2)
    until = _dt(ll2.get("updated_at")) or datetime.now(timezone.utc)
    issued = {}
    for n in nms_doc.get("notices") or []:
        k = f"{n.get('number')} {n.get('fir') or ''}".strip()
        t = _dt(n.get("issued"))
        if t and (k not in issued or t < issued[k]):
            issued[k] = t
    rows = []
    for c in led.get("closures") or []:
        u = flown.get(c.get("ll2"))
        wins = [(_dt(w[0]), _dt(w[1])) for w in catalog._closure_windows(c)]
        first = (_dt(c["window"][0]), _dt(c["window"][1]))
        s, e = first
        last_end = max(w[1] for w in wins)
        ring = c.get("ring") or []
        cen = notam.centroid(ring) if len(ring) >= 3 else None
        row = {"area": c["area"], "source": c.get("source"), "level": c.get("level"), "ll2": c.get("ll2"),
               "window": c["window"], "windows": len(wins)}
        if u:
            t = _dt(u["net"])
            held = next((w for w in wins if w[0] - timedelta(hours=live.BEFORE_H) <= t <= w[1]), None)
            if held:
                row["held"] = "first" if held == first else "later"
                s, e = held
            row.update(launch=u["name"], country=u.get("pad_country"), location=u.get("location"),
                       region=region(u.get("pad_country"), u.get("location")),
                       outcome="flew in window" if held else "flew outside window",
                       lead_recorded_h=round((t - _dt(c["recorded"])).total_seconds() / 3600, 1) if c.get("recorded") else None)
            base = c["area"].split(" area ")[0]
            if base in issued:
                row["lead_issued_h"] = round((t - issued[base]).total_seconds() / 3600, 1)
            if cen:
                mine = notam.haversine_nm(cen[0], cen[1], u["lat"], u["lon"])
                rivals = [x for x in flown.values() if x["id"] != u["id"] and x.get("lat") is not None
                          and s - timedelta(hours=live.BEFORE_H) <= _dt(x["net"]) <= e
                          and notam.haversine_nm(cen[0], cen[1], x["lat"], x["lon"]) < mine]
                if rivals:
                    row["nearer_flown"] = [x["name"] for x in rivals]
        else:
            row.update(outcome="window passed, not flown" if last_end < until else "pending", region="unknown")
        rows.append(row)
    return {"rows": rows, "n": len(rows), "until": ll2.get("updated_at")}


def _upcoming_shape(x: dict) -> dict:
    return {"id": x["id"], "name": x.get("name"), "lat": x.get("lat"), "lon": x.get("lon"), "net": x["net"],
            "vehicle": x.get("vehicle"), "mission": x.get("mission")}


def part_a2(nms_doc: dict, ll2: dict, corridors, flown_inc, bias) -> dict:
    latest = {}
    for n in nms_doc.get("notices") or []:
        if n.get("type") == "cancel":
            continue
        k = (n.get("number"), n.get("fir"))
        if k not in latest or (n.get("last_updated") or "") > (latest[k].get("last_updated") or ""):
            latest[k] = n
    notices = list(latest.values())
    areas = nms.areas({"notices": notices})
    for a in areas:
        a["key"] = a["id"]
    span = [_dt(n["start"]) for n in notices if n.get("start")] + [_dt(n["end"]) for n in notices if n.get("end")]
    lo, hi = min(span), max(span)
    ups = [_upcoming_shape(x) for x in _ll2_flown(ll2).values()
           if x.get("lat") is not None and lo <= _dt(x["net"]) <= hi]
    rows = live.match(ups, areas, corridors, [], flown_inc, bias)
    placed = [r for r in rows if r["level"] != "time"]
    by_area = defaultdict(set)
    for r in placed:
        by_area[r["area"]].add(r["launch"])
    on = [a for a in areas if not a.get("off_live")]
    named_ok = named_n = 0
    named_rows = []
    byid = {u["id"]: u for u in ups}
    for a in on:
        for u in ups:
            nm = live.named_in(u, a.get("text"))
            if nm:
                named_n += 1
                hit = u["id"] in by_area.get(a["id"], set())
                named_ok += hit
                named_rows.append({"area": a["id"], "launch": u["name"], "by": nm[1], "placed": hit})
    multi_day = [a for a in on if any((_dt(w["end"]) - _dt(w["start"])) > timedelta(hours=live.WINDOW_MAX_H)
                                      for w in a["windows"])]
    launches_placed = {r["launch"] for r in placed}
    return {"notices": len(notices), "areas": len(areas), "areas_on": len(on), "span": [lo.isoformat(), hi.isoformat()],
            "flown": len(ups), "flown_placed": len(launches_placed),
            "flown_not_placed": sorted(u["name"] for u in ups if u["id"] not in launches_placed),
            "areas_one": sum(1 for a in on if len(by_area.get(a["id"], ())) == 1),
            "areas_several": sum(1 for a in on if len(by_area.get(a["id"], ())) > 1),
            "areas_none": sum(1 for a in on if not by_area.get(a["id"])),
            "areas_multi_window": len(multi_day),
            "areas_multi_window_placed": sum(1 for a in multi_day if by_area.get(a["id"])),
            "named": named_n, "named_placed": named_ok, "named_rows": named_rows,
            "launch_names": {k: byid[k]["name"] for k in launches_placed}}


# ---------------------------------------------------------------- B. window rule against listed labels
def part_b(recs: list[dict], joey_doc: dict, led: dict, signature: bool = True) -> dict:
    jn = {n["id"]: n for n in joey_doc.get("notices") or []}
    gl = [g for g in led.get("launches") or [] if g.get("kind") == "orbital" and g.get("time")]
    for g in gl:
        g["id"] = g.get("id") or f"gcat:{g['tag']}"
    g_info = {g["id"]: {"time": g["time"], "pad": [g["site"]["lon"], g["site"]["lat"]] if (g.get("site") or {}).get("lat") is not None else None,
                        "vehicle": programs.vehicle(g.get("vehicle_raw"))}
              for g in gl}
    launching = {g.get("country") for g in gl}
    # The signature index as catalog builds it, from the listed notices (the labels part B scores against: only an
    # earlier launch's listed notices count for a notice, so a notice's own label is never read for itself).
    tags: dict = {}
    for r in recs:
        tag = (r.get("gcat") or (r["id"][5:] if r["id"].startswith("gcat:") else None))
        for j in (r.get("joey_notices") or []) if tag else []:
            if (j.get("join") or {}).get("by") == "notam" and j["id"] in jn and jn[j["id"]].get("number"):
                tags.setdefault(jn[j["id"]]["number"], {}).setdefault(catalog.joey_firs(jn[j["id"]]), set()).add(tag)
    notices = list(jn.values())
    win = dict(zip((n["id"] for n in notices), catalog.signature_joins(notices, gl, g_info, launching, tags)
                   if signature else (catalog.joey_window_join(n, gl, g_info, launching) for n in notices)))
    rows = []
    for r in recs:
        tag = (r.get("gcat") or (r["id"][5:] if r["id"].startswith("gcat:") else None))
        if not tag:
            continue
        for j in r.get("joey_notices") or []:
            if (j.get("join") or {}).get("by") != "notam" or j["id"] not in jn:
                continue
            n = jn[j["id"]]
            got, how = win[n["id"]]
            t, cr = _dt(r.get("time")), _dt(n.get("created"))
            rows.append({"id": j["id"], "fir": n.get("fir"), "q": (n.get("q_code") or "")[:3], "true": tag,
                         "got": got, "why": how if not got else None, "region": region(r.get("actor"), r.get("site")),
                         "site": r.get("site"), "rings": len(n.get("rings") or []),
                         "lead_h": round((t - cr).total_seconds() / 3600, 1) if t and cr else None,
                         "outcome": "right" if got == tag else ("wrong" if got else "none")})
    return {"rows": rows}


# ---------------------------------------------------------------- C. precedent, walk-forward
def vehicle_aware(r: dict) -> bool:
    """Whether the launch's notices may have been joined to it by its vehicle or a past signature: a charted event, a
    join the closure signature decided, or a window join with several launches to choose from."""
    joins = [n.get("join") for k in payloads.NOTICE_KEYS for n in r.get(k) or []]
    return bool(r.get("chart")) or any(isinstance(j, dict) and (j.get("signature") or (j.get("candidates") or 1) > 1)
                                       for j in joins)


def _centres_cache(recs, charted):
    return {r["id"]: payloads.centres(r, charted) for r in recs}


def _far(pad, cs):
    out = [(notam.haversine_nm(pad[1], pad[0], c[0], c[1]), c) for c in cs]
    out = [x for x in out if x[0] > payloads.NEAR_PAD_NM]
    return out


def _rank(cnt: Counter) -> list[str]:
    return [k for k, _ in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))]


def _steps(pool, inc, tc, cc, key):
    """Narrowing steps as payloads.rates_for: base, inclination, signature; each kept with its pool."""
    out = [("base", pool)]
    if inc is not None:
        near = [r for r in pool if r.get("inc") is not None and abs(r["inc"] - inc) <= payloads.INC_TOL]
        out.append(("inclination", near))
        if tc and len(near) >= payloads.MIN_N:
            out.append(("signature", [r for r in near if payloads._near_any(cc[r["id"]], tc)]))
    return out


def part_c(recs: list[dict], charted: dict, bias) -> dict:
    past_all = payloads._past(recs, None)
    cc = _centres_cache(past_all, charted)
    dated = [(r["time"], s) for r in recs if r.get("status") == "launched" and (s := incbias.sample(r))]
    rows = []
    for r in past_all:
        if not r.get("pad") or len(r["pad"]) < 2 or not cc[r["id"]]:
            continue
        far = _far(r["pad"], cc[r["id"]])
        t = r["time"]
        prior = [p for p in past_all if p["time"] < t]
        site = [p for p in prior if payloads._same_site(p, r)]
        if not site:
            continue
        inc = before = None
        if far:
            d, c = max(far, key=lambda x: x[0])
            az = history.bearing(r["pad"][1], r["pad"][0], c[0], c[1])
            inc, _ = incbias.implied(r["pad"][1], r["pad"][0], az, bias)
            before, _ = incbias.implied(r["pad"][1], r["pad"][0], az, [s for u, s in dated if u < t])
        tc = [c for _, c in far]
        row = {"id": r["id"], "time": t, "site": r.get("site"), "region": region(r.get("actor"), r.get("site")),
               "vehicle": r.get("vehicle"), "series": payloads.series(r) if payloads.known(r) else None,
               "inc": r.get("inc"), "implied": inc, "implied_before": before, "aware": vehicle_aware(r), "sources": sorted(set(k for k in payloads.NOTICE_KEYS if r.get(k))
                                                                         | ({"chart"} if r.get("chart") else set()))}
        # vehicle
        vs = _steps(site, inc, tc, cc, "vehicle")
        row["veh"] = {}
        for name, pool in vs:
            rk = _rank(Counter(p.get("vehicle") for p in pool))
            n = len(pool)
            row["veh"][name] = {"n": n, "top1": rk[:1] == [r.get("vehicle")], "top3": r.get("vehicle") in rk[:3],
                                "brier": payloads.brier({k: v / n for k, v in Counter(p.get("vehicle") for p in pool).items()},
                                                        r.get("vehicle")) if n else None}
        used = [n for n, p in vs if len(p) >= payloads.MIN_N]
        row["veh_used"] = used[-1] if used else None
        # payload series, vehicle given
        if row["series"]:
            veh = [p for p in site if p.get("vehicle") == r.get("vehicle")]
            ps = _steps(veh, inc, tc, cc, "series")
            row["pay"] = {}
            for name, pool in ps:
                st = payloads.step(name, pool, "", _dt(t), payloads.TAU_YEARS)
                rk = [x["class"] for x in st["series"]]
                probs = {x["class"]: x["rate"] for x in st["series"]}
                row["pay"][name] = {"n": st["n"], "top1": rk[:1] == [row["series"]], "top3": row["series"] in rk[:3],
                                    "brier": payloads.brier(probs, row["series"]) if probs else None}
            used = [n for n, p in ps if sum(1 for x in p if payloads.known(x)) >= payloads.MIN_N]
            row["pay_used"] = used[-1] if used else None
            # Comparison, not Launch's method: the series of the latest earlier launches (series fly in batches).
            last = []
            for x in reversed([x for x in veh if payloads.known(x)]):
                if payloads.series(x) not in last:
                    last.append(payloads.series(x))
            if last:
                row["pay"]["recent"] = {"n": len(veh), "top1": last[0] == row["series"], "top3": row["series"] in last[:3],
                                        "brier": None}
        rows.append(row)
    return {"rows": rows}


# ---------------------------------------------------------------- C2. payload series: recency, runs, cadence
TAUS = (1.0, 2.0, 3.0, 5.0)
RUN_GAP_DAYS = 365     # launches of one series this close together, with no gap longer, are one run
RUN_BOOST = 2.0        # an open run (shorter than the series' median finished run) counts this many times over
CADENCE_CAP = 3.0      # time since the series' last launch over its median interval, capped


def _yrs(a, b):
    return (b - a).total_seconds() / payloads.YEAR_S


def _runs(times):
    """Run lengths of a sorted list of launch times (gap over RUN_GAP_DAYS starts a new run)."""
    out, n = [], 0
    for i, t in enumerate(times):
        if i and (t - times[i - 1]).days > RUN_GAP_DAYS:
            out.append(n)
            n = 0
        n += 1
    return out + ([n] if n else [])


def _factor_probs(pool, at, tau, factor):
    """Class shares of `pool` with each launch's recency weight times `factor(series)` for its series."""
    w = Counter()
    for p in pool:
        s = payloads.series(p)
        w[s] += payloads.weight(p, at, tau) * factor(s)
    tot = sum(w.values())
    return {k: v / tot for k, v in w.items()} if tot else {}


def _score(probs, actual):
    rk = _rank(Counter({k: v for k, v in probs.items()}))
    return {"top1": rk[:1] == [actual], "top3": actual in rk[:3], "brier": payloads.brier(probs, actual)}


def part_c2(recs: list[dict], best_tau: float | None = payloads.TAU_YEARS) -> dict:
    """Every past orbital launch with a known series and an earlier known launch of the same vehicle and site, scored
    walk-forward (only earlier launches) under: counts (payloads-0.2), recency weights at each of TAUS, and, on top of
    `best_tau`'s weights, batch runs and the series' own cadence (an overdue series counts more)."""
    past = [r for r in payloads._past(recs, None) if payloads.known(r)]
    by_series = defaultdict(list)
    rows = []
    for r in past:
        at = _dt(r["time"])
        prior = [p for p in past if p["time"] < r["time"]]
        pool = [p for p in prior if p.get("vehicle") == r.get("vehicle") and payloads._same_site(p, r)]
        actual = payloads.series(r)
        if pool:
            row = {"id": r["id"], "time": r["time"], "site": r.get("site"), "region": region(r.get("actor"), r.get("site")),
                   "n": len(pool), "notices": any(r.get(k) for k in payloads.NOTICE_KEYS) or bool(r.get("chart")),
                   "m": {}}
            for tau in (None,) + TAUS:
                cnt, w, _ = payloads._weighted(pool, payloads.series, at, tau)    # payloads.step's rates, no ranges
                w = w or cnt
                tot = sum(w.values())
                row["m"][f"tau {tau:g}" if tau else "counts"] = _score({k: v / tot for k, v in w.items()}, actual)
            tau = best_tau

            # Batch runs: in this pool, a series' runs; open if its newest launch is within RUN_GAP_DAYS and the run
            # so far is shorter than the median of its finished runs (from the whole earlier history of the series).
            def run_factor(s):
                hist = sorted(_dt(x["time"]) for x in by_series.get(s, []))
                if not hist:
                    return 1.0
                rl = _runs(hist)
                if (at - hist[-1]).days > RUN_GAP_DAYS or len(rl) < 2:
                    return 1.0
                done = sorted(rl[:-1])
                return RUN_BOOST if rl[-1] < done[len(done) // 2] else 1.0 / RUN_BOOST

            def cadence_factor(s):
                hist = sorted(_dt(x["time"]) for x in by_series.get(s, []))
                if len(hist) < 3:
                    return 1.0
                gaps = sorted(_yrs(a, b) for a, b in zip(hist, hist[1:]))
                med = gaps[len(gaps) // 2]
                return min(CADENCE_CAP, max(1.0 / CADENCE_CAP, _yrs(hist[-1], at) / med)) if med > 0 else 1.0

            row["m"]["runs"] = _score(_factor_probs(pool, at, tau, run_factor), actual)
            row["m"]["cadence"] = _score(_factor_probs(pool, at, tau, cadence_factor), actual)
            rows.append(row)
        by_series[actual].append(r)
    return {"rows": rows, "best_tau": best_tau}


def c2_table(rows, models, base="counts"):
    """Lines: top 1, top 3, mean Brier per model; paired Brier gain over `base` with its standard error, all and by
    site (20 or more launches)."""
    L = _table(["model", "n", "top 1", "top 3", "mean Brier", "paired gain", "standard error", "z"],
               [[m, len(rows), _rate(sum(r["m"][m]["top1"] for r in rows), len(rows)),
                 _rate(sum(r["m"][m]["top3"] for r in rows), len(rows)),
                 round(statistics.mean(r["m"][m]["brier"] for r in rows), 3)] + _gain(rows, m, base) for m in models]) + [""]
    return L


def c2_render(c2) -> list[str]:
    rows, tau = c2["rows"], c2["best_tau"]
    tm = f"tau {tau:g}" if tau else "counts"
    models = ["counts"] + [f"tau {t:g}" for t in TAUS] + ["runs", "cadence"]
    L = ["## C2. Payload series: recency weights, batch runs, cadence", "",
         f"{len(rows)} past orbital launches with a known series and at least one earlier known launch of the same "
         "vehicle and site, each scored on earlier launches only. counts: every earlier launch alike (payloads-0.2). "
         "tau T: each counts exp(-age / T), age in years. runs and cadence multiply the "
         f"{tm} weights: runs, a series in an open run (newest launch within {RUN_GAP_DAYS} days, run shorter than the "
         f"median of its finished runs) counts {RUN_BOOST:g} times, one past it 1/{RUN_BOOST:g}; cadence, a series "
         "counts its time since its last launch over its median interval (capped at "
         f"{CADENCE_CAP:g} and 1/{CADENCE_CAP:g}), a stand-in for replacement pressure. Paired gain: mean Brier of "
         "counts less the model's, per launch; positive is better.", ""]
    L += c2_table(rows, models)
    L += [f"Against {tm} alone:", ""] + c2_table(rows, ["runs", "cadence"], base=tm)
    sub = [r for r in rows if r["notices"]]
    L += [f"The launches with notice areas (part C's set, n={len(sub)}):", ""] + c2_table(sub, models)
    if tau:
        by = defaultdict(list)
        for r in rows:
            by[r["time"][:4]].append(r)
        L += [f"{tm} against counts by year:", ""]
        L += _table(["year", "n", "counts top 1", f"{tm} top 1", "paired gain", "standard error", "z"],
                    [[y, len(v), sum(r["m"]["counts"]["top1"] for r in v), sum(r["m"][tm]["top1"] for r in v)]
                     + _gain(v, tm, "counts") for y, v in sorted(by.items())]) + [""]
        by = defaultdict(list)
        for r in rows:
            by[r.get("site") or "?"].append(r)
        L += [f"{tm} against counts by site (40 or more launches):", ""]
        L += _table(["site", "n", "counts top 1", f"{tm} top 1", "counts top 3", f"{tm} top 3", "paired gain",
                     "standard error", "z"],
                    [[k, len(v), _rate(sum(r["m"]["counts"]["top1"] for r in v), len(v)),
                      _rate(sum(r["m"][tm]["top1"] for r in v), len(v)), _rate(sum(r["m"]["counts"]["top3"] for r in v), len(v)),
                      _rate(sum(r["m"][tm]["top3"] for r in v), len(v))] + _gain(v, tm, "counts")
                     for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])) if len(v) >= 40]) + [""]
        cl = defaultdict(list)
        for r in rows:
            cl[(r.get("site"), r["time"][:4])].append(r["m"]["counts"]["brier"] - r["m"][tm]["brier"])
        keys, rng, ms = sorted(cl, key=str), random.Random(1), []
        for _ in range(2000):
            pick = [x for k in (rng.choice(keys) for _ in keys) for x in cl[k]]
            ms.append(sum(pick) / len(pick))
        ms.sort()
        L += [f"Site-by-year cluster bootstrap of the {tm} gain ({len(keys)} clusters, 2,000 draws, seed 1): 95% range "
              f"{ms[50]:+.3f} to {ms[1949]:+.3f}.", ""]
    return L


def _cluster(rows, gains, draws=2000):
    """95% range of the mean gain, whole site-years drawn."""
    by = defaultdict(list)
    for r, g in zip(rows, gains):
        by[(r.get("site"), r["time"][:4])].append(g)
    keys, rng, out = sorted(by, key=str), random.Random(1), []
    for _ in range(draws):
        pick = [x for k in rng.choices(keys, k=len(keys)) for x in by[k]]
        out.append(sum(pick) / len(pick))
    out.sort()
    return out[int(0.025 * draws)], out[int(0.975 * draws)]


def _gain(rows, m, base):
    if m == base or len(rows) < 2:
        return ["", "", ""]
    g = [r["m"][base]["brier"] - r["m"][m]["brier"] for r in rows]
    mu, se = statistics.mean(g), statistics.stdev(g) / len(g) ** 0.5
    return [f"{mu:+.3f}", f"{se:.3f}", f"{mu / se:+.1f}" if se else ""]


# ---------------------------------------------------------------- report
def _table(head, body):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(x) for x in b) + " |" for b in body]
    return out


def summarize(a1, a2, b, c) -> dict:
    s = {"version": VERSION}
    rows = a1["rows"]
    s["a1"] = {"n": len(rows), "outcomes": dict(Counter(r["outcome"] for r in rows)),
               "held": dict(Counter(r["held"] for r in rows if r.get("held"))),
               "nearer_flown": sum(1 for r in rows if r.get("nearer_flown")),
               "lead_recorded_h_median": _med([r["lead_recorded_h"] for r in rows if r.get("lead_recorded_h") is not None
                                               and r["outcome"] == "flew in window"]),
               "lead_issued_h_median": _med([r["lead_issued_h"] for r in rows if r.get("lead_issued_h") is not None
                                             and r["outcome"] == "flew in window"])}
    s["a2"] = {k: v for k, v in a2.items() if k not in ("named_rows", "launch_names")}
    br = b["rows"]
    s["b"] = {"n": len(br), "outcomes": dict(Counter(x["outcome"] for x in br)),
              "with_area": dict(Counter(x["outcome"] for x in br if x["rings"])),
              "lead_h_median": _med([x["lead_h"] for x in br if x["lead_h"] is not None])}
    cr = c["rows"]
    s["c"] = {"n": len(cr)}
    return s


def _groups(rows, key):
    g = defaultdict(list)
    for r in rows:
        g[r.get(key) or "?"].append(r)
    return sorted(g.items(), key=lambda kv: -len(kv[1]))


def render(a1, a2, b, c, s, inputs, c2=None) -> str:
    L = [f"# Back-test of closure joins and vehicle and payload precedent ({VERSION})", "",
         "Made by `tools/backtest.py` from stored copies only (no request). Re-run:", "",
         "```", "python tools/backtest.py --launches <data>/launches.json --release <release ledger folder>", "```", "",
         "Inputs: " + "; ".join(f"`{k}` generated {v}" for k, v in inputs.items()), "",
         "Measured counts unless a line says otherwise. A rate is k/n (per cent).", ""]
    # A1
    rows = a1["rows"]
    L += ["## A1. Live joins recorded on a scheduled launch, against what flew", "",
          f"{len(rows)} closures recorded on a scheduled launch in the launch ledger (live matcher, levels time and place "
          f"or grouped), checked against the LL2 ledger as of {a1['until']}. Every window the ledger keeps for a closure "
          "counts (a notice's reserve days, and the windows a slipping launch matched); 'held' says whether the launch "
          "flew in the window first recorded or a later one.", ""]
    oc = Counter(r["outcome"] for r in rows)
    L += _table(["outcome", "closures"], [[k, v] for k, v in oc.most_common()]) + [""]
    hc = Counter(r["held"] for r in rows if r.get("held"))
    L += _table(["held", "closures"], [[k, v] for k, v in hc.most_common()]) + [""]
    L += _table(["source", "n", "flew in window", "flew outside", "not flown", "nearer flown launch"],
                [[k, len(v), sum(r["outcome"] == "flew in window" for r in v), sum(r["outcome"] == "flew outside window" for r in v),
                  sum(r["outcome"].startswith("window passed") or r["outcome"] == "pending" for r in v),
                  sum(1 for r in v if r.get("nearer_flown"))] for k, v in _groups(rows, "source")]) + [""]
    L += _table(["region", "n", "flew in window", "median lead from first record (h)", "median lead from issue (h)"],
                [[k, len(v), sum(r["outcome"] == "flew in window" for r in v),
                  _med([r["lead_recorded_h"] for r in v if r.get("lead_recorded_h") is not None and r["outcome"] == "flew in window"]),
                  _med([r["lead_issued_h"] for r in v if r.get("lead_issued_h") is not None and r["outcome"] == "flew in window"])]
                 for k, v in _groups(rows, "region")]) + [""]
    per = defaultdict(list)
    for r in rows:
        per[r["ll2"]].append(r["outcome"])
    flew = [v for v in per.values() if any(o.startswith("flew") for o in v)]
    L += ["By launch, since closures on one launch pass or fail together:", ""]
    L += _table(["launches with a closure", "flown", "every closure held liftoff", "some did", "none did"],
                [[len(per), len(flew), sum(all(o == "flew in window" for o in v) for v in flew),
                  sum(len({o == "flew in window" for o in v}) == 2 for v in flew),
                  sum(all(o != "flew in window" for o in v) for v in flew)]]) + ["",
          "The lead times above are of closures that were joined and flew in their window, no others.", ""]
    odd = [r for r in rows if r["outcome"] != "flew in window" or r.get("nearer_flown")]
    if odd:
        L += ["Closures not confirmed by a launch inside their window, or with a nearer flown launch:", ""]
        L += _table(["area", "launch (LL2)", "window", "outcome", "nearer flown launch"],
                    [[r["area"], r.get("launch") or r["ll2"], " to ".join(x[5:16] for x in r["window"]), r["outcome"],
                      ", ".join(r.get("nearer_flown") or [])] for r in odd]) + [""]
    # A2
    L += ["## A2. NMS closure ledger replayed through the live matcher", "",
          f"{a2['notices']} NMS notices (latest version of each, cancellations left out) give {a2['areas']} areas, "
          f"{a2['areas_on']} not marked off-live, {a2['span'][0][:10]} to {a2['span'][1][:10]}. Each of the "
          f"{a2['flown']} launches the LL2 ledger shows flown in that span is matched at its real launch time "
          "(the schedule assumed right).", "",
          f"- Flown launches with at least one time-and-place NMS area: {_rate(a2['flown_placed'], a2['flown'])}.",
          f"- Areas placed on exactly one flown launch: {_rate(a2['areas_one'], a2['areas_on'])}; on several: "
          f"{a2['areas_several']}; on none: {a2['areas_none']} (non-launch notices, launches not in LL2, or misses).",
          f"- Areas whose window runs over {live.WINDOW_MAX_H} h (multi-day notices): {a2['areas_multi_window']}, of "
          f"which placed: {a2['areas_multi_window_placed']}.",
          f"- Areas whose text names a flown launch's vehicle or mission (live.named_in), an independent label: "
          f"{a2['named']}; placed on that launch: {_rate(a2['named_placed'], a2['named'])}.", ""]
    miss = [r for r in a2["named_rows"] if not r["placed"]]
    if miss:
        L += ["Named but not placed:", ""] + _table(["area", "launch", "named by"],
                                                   [[r["area"], r["launch"], r["by"]] for r in miss[:40]]) + [""]
    # B
    br = b["rows"]
    L += ["## B. The window join rule against NotamForChina's and the charted lists", "",
          f"{len(br)} Joey0609 notices that NotamForChina or the charted notices list for a launch, joined again by "
          f"window and place alone (`catalog.joey_window_join`: window {catalog.JOEY_TOL_HOURS} h either side, pad within "
          f"{catalog.JOEY_NM} NM, nearest pad). The same rule joins NGA warnings.", ""]
    L += _table(["group", "n", "right", "wrong", "none"],
                [["all", len(br), sum(x["outcome"] == "right" for x in br), sum(x["outcome"] == "wrong" for x in br),
                  sum(x["outcome"] == "none" for x in br)],
                 ["with an area", sum(1 for x in br if x["rings"]), sum(x["outcome"] == "right" for x in br if x["rings"]),
                  sum(x["outcome"] == "wrong" for x in br if x["rings"]), sum(x["outcome"] == "none" for x in br if x["rings"])]]
                + [[f"region: {k}", len(v), sum(x["outcome"] == "right" for x in v), sum(x["outcome"] == "wrong" for x in v),
                    sum(x["outcome"] == "none" for x in v)] for k, v in _groups(br, "region")]
                + [[f"FIR {k}", len(v), sum(x["outcome"] == "right" for x in v), sum(x["outcome"] == "wrong" for x in v),
                    sum(x["outcome"] == "none" for x in v)] for k, v in _groups(br, "fir")[:12]]) + [""]
    why = Counter(x["why"] if isinstance(x["why"], str) else "?" for x in br if x["outcome"] == "none")
    if why:
        L += ["Why no join: " + "; ".join(f"{k} {v}" for k, v in why.most_common()), ""]
    L += [f"Lead time, notice created to launch (where Joey0609 has the creation time, n="
          f"{sum(1 for x in br if x['lead_h'] is not None)}): median {s['b']['lead_h_median']} h.", ""]
    # C
    cr = c["rows"]
    L += ["## C. Precedent, walk-forward", "",
          f"{len(cr)} past orbital launches with notice areas and at least one earlier launch from the same site, each read from "
          "the launches before it alone. "
          "Steps: base (same site; for payload, same vehicle and site), inclination (within "
          f"{payloads.INC_TOL:g} deg of the farthest area's implied inclination), signature (a past area within "
          f"{payloads.SIG_NM} NM of one of the launch's areas beyond {payloads.NEAR_PAD_NM} NM). 'used' is the narrowest "
          f"step with {payloads.MIN_N} or more launches, as payloads.py forecasts. Payload classes count each launch "
          f"exp(-age / {payloads.TAU_YEARS:g}) years ({payloads.METHOD}; part C2).", ""]

    def vstat(rows, which, step):
        xs = [r[which][step] for r in rows if step in r.get(which, {}) and r[which][step]["n"] > 0]
        return xs

    def used(rows, which, uk):
        return [r[which][r[uk]] for r in rows if r.get(uk) and r[uk] in r.get(which, {})]

    body = []
    for label, sel in [("all", cr)] + [(f"{k}", v) for k, v in _groups(cr, "region")]:
        b0 = vstat(sel, "veh", "base")
        u = used(sel, "veh", "veh_used")
        body.append([label, len(b0), _rate(sum(x["top1"] for x in b0), len(b0)), _rate(sum(x["top3"] for x in b0), len(b0)),
                     _rate(sum(x["top1"] for x in u), len(u)), _rate(sum(x["top3"] for x in u), len(u))])
    L += ["### Vehicle from the closure's site and shape", ""]
    L += _table(["group", "n", "site only top 1", "site only top 3", "used step top 1", "used step top 3"], body) + [""]
    L += ["The same launches under both, where a narrower or the site step has enough launches. Brier: lower is better. The "
          "range is a site-by-year bootstrap's 95% (2,000 draws). The forecast's own rates are tested in "
          "[vehicle-rates.md](vehicle-rates.md).", ""]
    free = [r for r in cr if not r["aware"]]
    body = []
    for label, sel in [("all", cr), ("all, no join that knew the vehicle", free)] + _groups(cr, "region"):
        sel = [r for r in sel if r.get("veh_used")]
        if len(sel) < 10:
            continue
        b0, u = [r["veh"]["base"] for r in sel], used(sel, "veh", "veh_used")
        g = [x["brier"] - y["brier"] for x, y in zip(b0, u)]
        body.append([label, len(sel), _rate(sum(x["top1"] for x in b0), len(b0)), _rate(sum(x["top1"] for x in u), len(u)),
                     f"{statistics.mean(x['brier'] for x in b0):.3f}", f"{statistics.mean(x['brier'] for x in u):.3f}",
                     f"{statistics.mean(g):+.3f}", "{:+.3f} to {:+.3f}".format(*_cluster(sel, g))])
    L += _table(["group", "n", "site only top 1", "used step top 1", "site only Brier", "used step Brier", "gain", "95% range"],
                body) + [""]
    body = []
    for label, sel in [("all", cr)] + [(f"{k}", v) for k, v in _groups(cr, "region")]:
        sel = [r for r in sel if r.get("pay")]
        b0 = vstat(sel, "pay", "base")
        u = used(sel, "pay", "pay_used")
        bri = [x["brier"] for x in u if x.get("brier") is not None]
        body.append([label, len(b0), _rate(sum(x["top1"] for x in b0), len(b0)), _rate(sum(x["top3"] for x in b0), len(b0)),
                     _rate(sum(x["top1"] for x in u), len(u)), _rate(sum(x["top3"] for x in u), len(u)),
                     round(statistics.mean(bri), 3) if bri else ""])
    L += ["### Payload series, the vehicle given", ""]
    L += _table(["group", "n", "vehicle and site top 1", "top 3", "used step top 1", "used step top 3", "used step mean Brier"],
                body) + [""]
    rec = [r["pay"]["recent"] for r in cr if r.get("pay") and "recent" in r["pay"]]
    L += [f"Comparison (not Launch's method): the latest earlier launch's series of that vehicle and site, top 1 "
          f"{_rate(sum(x['top1'] for x in rec), len(rec))}; any of the last three distinct series "
          f"{_rate(sum(x['top3'] for x in rec), len(rec))}.", ""]
    st = Counter(r.get("pay_used") for r in cr if r.get("pay"))
    L += ["Used step for payload: " + "; ".join(f"{k} {v}" for k, v in st.most_common()), ""]
    # Paired gain of the narrowest used step over "vehicle and site", by site: payloads.NARROW_SITES is read from it.
    gain = defaultdict(list)
    for r in cr:
        p, u = r.get("pay") or {}, r.get("pay_used")
        if u and "base" in p and p["base"].get("brier") is not None and p[u].get("brier") is not None:
            gain[r.get("site") or "?"].append(p["base"]["brier"] - p[u]["brier"])
    body = []
    for k, v in sorted(gain.items(), key=lambda kv: -len(kv[1])):
        if len(v) >= 20:
            m, se = statistics.mean(v), statistics.stdev(v) / len(v) ** 0.5
            body.append([k, len(v), f"{m:+.3f}", f"{se:.3f}", f"{m / se:+.1f}" if se else ""])
    if body:
        L += ["Paired Brier gain of the narrowest used step over vehicle and site, by site (20 or more launches; "
              "positive is better; payloads.py forecasts from vehicle and site unless a site is in NARROW_SITES):", ""]
        L += _table(["site", "n", "mean gain", "standard error", "z"], body) + [""]
    body = []
    for label, key in (("every past launch, as live", "implied"), ("earlier launches alone (walk-forward)", "implied_before")):
        err = [abs(r[key] - r["inc"]) for r in cr if r.get(key) is not None and r.get("inc") is not None]
        body.append([label, len(err), _med(err), _rate(sum(e <= payloads.INC_TOL for e in err), len(err))])
    L += ["Implied inclination against GCAT's, by the past launches its correction is read from (`launch/incbias.py`):", ""]
    L += _table(["corrected on", "n", "median error, deg", f"within {payloads.INC_TOL:g} deg"], body) + [""]
    if c2:
        L += c2_render(c2)
    L += ["## Not measured here", "",
          "- NGA warnings and archived FAA TFRs carry no independent launch label in the stored data; their joins use "
          "the rule part B measures.",
          "- PAI news and social reporting: no stored ledger of reports with their times, so nothing to score yet.", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--launches", required=True, type=Path)
    ap.add_argument("--release", required=True, type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "docs" / "validation")
    ap.add_argument("--name", default="backtest")
    ap.add_argument("--full", action="store_true", help="also write every part B and part C row to the JSON")
    a = ap.parse_args(argv)
    doc = _load(a.launches)
    recs = doc["records"]
    led = _load(a.release / "launch-ledger.json")
    ll2 = _load(a.release / "ll2-ledger.json")
    nms_doc = _load(a.release / "nms-closures.json")
    hist = ROOT / "history"
    joey_doc = _load(hist / "joey.json")
    charted = payloads.charted_index(_load(hist / "history.json"))
    corridors = _load(hist / "patterns.json")["corridors"]
    flown_inc = [{"lat": x["site"]["lat"], "lon": x["site"]["lon"], "inc": x["inc"]} for x in _load(hist / "ledger.json")["launches"]
                 if x.get("kind") == "orbital" and x.get("inc") is not None and (x.get("site") or {}).get("lat") is not None]
    bias = _load(hist / "inc_bias.json")["samples"]
    a1 = part_a1(led, ll2, nms_doc)
    a2 = part_a2(nms_doc, ll2, corridors, flown_inc, bias)
    b = part_b(recs, joey_doc, led)
    c = part_c(recs, charted, bias)
    c2 = part_c2(recs)
    s = summarize(a1, a2, b, c)
    s["c2"] = {"n": len(c2["rows"]), "tau_years": c2["best_tau"]}
    inputs = {"launches.json": doc.get("generated_at"), "launch-ledger.json": led.get("generated_at"),
              "ll2-ledger.json": ll2.get("updated_at"), "nms-closures.json": nms_doc.get("generated_at"),
              "joey.json": (joey_doc.get("commit") or "")[:10]}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / f"{a.name}.md").write_text(render(a1, a2, b, c, s, inputs, c2), encoding="utf-8")
    doc_out = {"summary": s, "inputs": inputs, "a1": a1["rows"], "a2_named": a2["named_rows"],
               "b_not_right": [x for x in b["rows"] if x["outcome"] != "right"]}
    if a.full:
        doc_out.update(b=b["rows"], c=c["rows"])
    (a.out / f"{a.name}.json").write_text(json.dumps(doc_out, indent=1), encoding="utf-8")
    print(json.dumps(s, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
