"""Launch pads: the pad each launch left from (`pad_code`, `pad_from`) and the pad list (data/launches.json `pads`).

A record's pad comes from the first of these that gives one (`pad_from`):

- "gcat": GCAT's launch list names it (Launch_Pad, J. McDowell, CC BY 4.0). A pad GCAT gives with a "?" is read as
  that pad and marked `pad_uncertain`.
- "report": GCAT names none and a published source does (history/pad_fixes.json, reviewed by hand; the record
  carries `pad_source`, and `pad_says`, the source's own words). A fix goes quiet once GCAT names a pad for the
  launch: the build lists it as stale.
- "vehicle": GCAT names none, and every launch of the same vehicle from the same site within VEHICLE_YEARS years
  whose pad GCAT does name left from one pad, at least VEHICLE_MIN of them (`pad_n` is how many). This is an
  inference from the record, not a report: a rocket flies from the pad built for it, but nothing published says
  so for this launch. `counts.pads.vehicle_rule` measures the rule on each run: every launch whose pad GCAT names
  is hidden in turn and the rule asked for it (`named`), and `same` counts the answers that match GCAT.
- "ll2": a scheduled or provisional launch. Launch Library 2 names the pad in its own words (`pad_name`, kept on
  a flown launch too, beside GCAT's code). `pad_code` is the code GCAT gave the flown launches that Launch
  Library 2 listed under that same name at that site: at least LL2_MIN of them, all with one code (`pad_n`).
  Matching the two sources by map position was tried and dropped: on the 18 launches of 19 Nov to 9 Dec 2026
  that carry both readings it named GCAT's pad 14 times (pads 130 m apart, and positions that differ between
  the sources). The two sources do sometimes name different pads for one launch; both stay on the record.

A pad is told apart by its site and code together: "LC1" is a pad at a dozen sites. Names and positions are GCAT's
launch-point table (lp.tsv), kept in history/pads.json (`launch.py pads FILE`); a code GCAT's table does not list
at the site has no position. The record's `pad` (where its flight path starts) is unchanged by any of this.
"""
from __future__ import annotations

import re
from collections import Counter

from . import notam

VEHICLE_YEARS = 3   # the vehicle's other launches from the site this near in time count
VEHICLE_MIN = 2     # ... and at least this many of them, all from one pad
LL2_MIN = 2         # flown launches behind a Launch Library 2 pad name, all with one GCAT code
SITE_NM = 60        # a launch point belongs to a site within this distance
OPEN_FROM = 2010    # pads.json keeps a launch point still open at or after this year
TOP_VEHICLES = 6


def clean(text: str | None) -> tuple[str, bool]:
    """GCAT's pad field as (code, uncertain): 'LC603  ?' -> ('LC603', True), '-' or '' -> ('', False)."""
    t = (text or "").strip()
    if t in ("", "-"):
        return "", False
    return re.sub(r"\s+", " ", t.rstrip("?").strip()), t.endswith("?")


def _num(x: str | None) -> float | None:
    try:
        return float((x or "").strip())
    except ValueError:
        return None


def _open(stop: str | None) -> bool:
    s = (stop or "").strip()
    m = re.match(r"(\d{4})", s)
    return s in ("", "-", "*") or bool(m and int(m.group(1)) >= OPEN_FROM)


def points_table(lp_rows: list[dict], sites: list[dict], codes: set[str]) -> list[dict]:
    """history/pads.json's list from GCAT's lp.tsv rows: the launch points within SITE_NM of a site Launch lists
    (`sites`: dicts with lat and lon) that a launch in the ledger names (`codes`) or that are still open."""
    spots = [(s["lat"], s["lon"]) for s in sites if s.get("lat") is not None and s.get("lon") is not None]
    out, seen = [], set()
    for r in lp_rows:
        code, lat, lon = (r.get("Code") or "").strip(), _num(r.get("Latitude")), _num(r.get("Longitude"))
        if not code or lat is None or lon is None or not (code in codes or _open(r.get("TStop"))):
            continue
        if not any(abs(lat - la) < 2 and notam.haversine_nm(lat, lon, la, lo) <= SITE_NM for la, lo in spots):
            continue
        key = (code, round(lon, 4), round(lat, 4))
        if key in seen:
            continue
        seen.add(key)
        name = (r.get("Name") or "").strip()
        out.append({"code": code, "lon": round(lon, 4), "lat": round(lat, 4)}
                   | ({"name": name} if name not in ("", "-") else {}))
    return sorted(out, key=lambda p: (p["code"], p["lon"], p["lat"]))


def locate(points_by_code: dict[str, list[dict]], code: str, pos) -> dict | None:
    """GCAT's launch point of this code nearest the position ([lon, lat]), within SITE_NM; None without one."""
    if not pos:
        return None
    best = None
    for p in points_by_code.get(code, []):
        d = notam.haversine_nm(pos[1], pos[0], p["lat"], p["lon"])
        if d <= SITE_NM and (best is None or d < best[0]):
            best = (d, p)
    return best[1] if best else None


def _year(iso: str | None) -> float | None:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", iso or "")
    return int(m.group(1)) + (int(m.group(2)) - 1) / 12 + (int(m.group(3)) - 1) / 372 if m else None


def by_vehicle(stated: dict, vehicle: str | None, site: str | None, time: str | None, skip=None) -> tuple[str, int] | None:
    """The vehicle rule: (pad code, how many launches say so), or None. `stated` maps (vehicle, site) to the
    launches whose pad GCAT names, as (year, code, id); `skip` leaves one id out (the rule's own check)."""
    y = _year(time)
    if not vehicle or not site or y is None:
        return None
    near = [c for (yy, c, i) in stated.get((vehicle, site), []) if i != skip and abs(yy - y) <= VEHICLE_YEARS]
    if len(near) < VEHICLE_MIN or len(set(near)) != 1:
        return None
    return near[0], len(near)


def assign(recs: list[dict], points: list[dict] | None, fixes: list[dict] | None = None,
           unknown_vehicle: str | None = None, rule_kinds=None) -> dict:
    """Give each record its pad (see the module's text) and return {"pads": the pad list, "counts", "fixes"}.
    Records GCAT names a pad for already carry `pad_code` and `pad_from` "gcat" (catalog.build_index).
    `rule_kinds`: the launch kinds the vehicle rule reads (all when None). Launch leaves missiles out: a
    road-mobile launcher has no pad of its own."""
    by_code: dict[str, list[dict]] = {}
    for p in points or []:
        by_code.setdefault(p["code"], []).append(p)
    flown = [r for r in recs if r.get("status") == "launched" and r.get("gcat")]
    fix_by = {f["tag"]: f for f in fixes or []}
    done = {"applied": [], "stale": []}
    for r in flown:
        f = fix_by.get(r["gcat"])
        if not f:
            continue
        if r.get("pad_code"):
            done["stale"].append(f["tag"])
            continue
        r["pad_code"], r["pad_from"] = f["pad"], "report"
        r["pad_source"] = {k: f["source"][k] for k in ("publisher", "url", "date") if f["source"].get(k)}
        if f.get("says"):
            r["pad_says"] = f["says"]
        done["applied"].append(f["tag"])

    def usable(r: dict) -> bool:
        return bool(r.get("vehicle")) and r["vehicle"] != unknown_vehicle and bool(r.get("site")) \
            and r.get("pad_basis") != "region" and (rule_kinds is None or r.get("kind") in rule_kinds)

    stated: dict = {}
    for r in flown:
        if r.get("pad_from") == "gcat" and not r.get("pad_uncertain") and usable(r) and _year(r.get("time")) is not None:
            stated.setdefault((r["vehicle"], r["site"]), []).append((_year(r["time"]), r["pad_code"], r["id"]))
    rule = {"named": 0, "same": 0}
    for r in flown:
        if not usable(r):
            continue
        if r.get("pad_from") == "gcat" and not r.get("pad_uncertain"):
            got = by_vehicle(stated, r["vehicle"], r["site"], r.get("time"), skip=r["id"])
            if got:
                rule["named"] += 1
                rule["same"] += got[0] == r["pad_code"]
        elif not r.get("pad_code"):
            got = by_vehicle(stated, r["vehicle"], r["site"], r.get("time"))
            if got:
                r["pad_code"], r["pad_from"], r["pad_n"] = got[0], "vehicle", got[1]

    reg: dict = {}
    for r in flown:
        if not r.get("pad_code") or not r.get("site"):
            continue
        e = reg.setdefault((r["site"], r["pad_code"]), {"site": r["site"], "code": r["pad_code"], "n": 0,
                                                        "first": r["time"][:10], "last": r["time"][:10],
                                                        "_veh": Counter(), "_pos": r.get("pad")})
        e["n"] += 1
        e["first"], e["last"] = min(e["first"], r["time"][:10]), max(e["last"], r["time"][:10])
        if r.get("vehicle") and r["vehicle"] != unknown_vehicle:
            e["_veh"][r["vehicle"]] += 1
    pads = []
    for e in reg.values():
        p = locate(by_code, e["code"], e.pop("_pos"))
        veh = e.pop("_veh")
        if p:
            e.update({k: p[k] for k in ("name", "lon", "lat") if k in p})
        e["vehicles"] = [[v, n] for v, n in sorted(veh.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_VEHICLES]]
        pads.append(e)
    pads.sort(key=lambda p: (p["site"], p["code"]))

    names: dict = {}   # (site, Launch Library 2's pad name) -> GCAT's codes for the flown launches listed under it
    for r in flown:
        if r.get("pad_from") == "gcat" and not r.get("pad_uncertain") and r.get("pad_name") and r.get("site"):
            names.setdefault((r["site"], r["pad_name"]), Counter())[r["pad_code"]] += 1
    ll2 = {"names": len(names), "one_code": sum(1 for c in names.values() if len(c) == 1), "named": 0}
    for r in recs:
        c = names.get((r.get("site"), r.get("pad_name")))
        if r.get("gcat") or r.get("pad_code") or not c or len(c) != 1 or sum(c.values()) < LL2_MIN:
            continue
        r["pad_code"], r["pad_from"], r["pad_n"] = next(iter(c)), "ll2", sum(c.values())
        ll2["named"] += 1
    frm = Counter(r.get("pad_from") for r in flown if r.get("pad_from"))
    counts = {"flown": len(flown), "with_pad": sum(frm.values()), "from": dict(sorted(frm.items())),
              "uncertain": sum(1 for r in flown if r.get("pad_uncertain")), "pads": len(pads),
              "located": sum(1 for p in pads if p.get("lat") is not None),
              "vehicle_rule": {**rule, "years": VEHICLE_YEARS, "min": VEHICLE_MIN},
              "ll2_rule": {**ll2, "min": LL2_MIN}}
    return {"pads": pads, "counts": counts, "fixes": done}
