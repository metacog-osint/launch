"""Closures in missile test areas: which are in force or announced, and what GCAT lists as flown there before.

The areas are history/test_areas.json's and the label is nms.test_area()'s. This module adds three things:
- Precedent: GCAT's missile test flights (launch codes M and L) since 2012, from a site inside the area or into it.
  A flight counts as into an area when GCAT's `Dest` is one of the area's `gcat_dest` names, or starts with one and a
  space; the doubt marks "(", ")" and "?" are dropped. Missiles fired in combat (programs.COMBAT_CATEGORIES) are left
  out. Suborbital rockets (code S) from a site inside the area are counted apart.
- Rows for the Live tab: the closures of one area, or of paired areas (`pairs_with`), whose times overlap or lie
  within GAP_H hours of each other, as one row. A closure open more than STANDING_DAYS days is `standing`: it stays in
  force for weeks, so its time says little about any one event, and it never joins a shorter one.
- The closures themselves, one per notice, for the feed.

Each is an observation of where a closure lies and what flew there before. None says a test will occur.

The flights are in history/missile_flights.json (`python tools/launch.py flights DIR`, from GCAT's launch.tsv and
sites.tsv), as of the date GCAT gives in `gcat_updated`. Precedent is worked out at each build, so an area added to the
file has its counts in the next one.

Standard library only; no request.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import gcat, nms, notam
from . import programs as P

FLIGHTS = "history/missile_flights.json"
SINCE = "2012"
MISSILE, SUBORBITAL = "missile", "suborbital"
CODES = {"M": MISSILE, "L": MISSILE, "S": SUBORBITAL}
FIELDS = ["tag", "date", "kind", "vehicle", "category", "site", "dest"]
GAP_H = 3
STANDING_DAYS = 7      # as nms.PAIR_MAX_DAYS: a closure open longer is the range's, not one event's
MISSILE_TEXT = "missile firing"     # nms.off_live's reason for a notice whose own text says missiles are fired
NOT_A_FORECAST = "This says where the closure lies, not that a test will occur."
ABOUT = ["GCAT's missile test flights (kind missile: launch codes M and L, combat use left out) and suborbital rocket "
         "flights (kind suborbital: code S) since 2012, one row a launch under `fields`. `date` is as exact as GCAT gives "
         "it: a day, a month or a year. `dest` is GCAT's name for where the flight came down, empty when it gives none. "
         "`sites` gives each launch site's [lon, lat] and name.",
         "Used for the precedent of the missile test areas in test_areas.json (launch/testareas.py)."]


# ---------- the flights file ----------

def _date(text: str) -> str | None:
    """GCAT's vague date as YYYY-MM-DD, YYYY-MM or YYYY."""
    d = gcat.vague_date(text)["date"]
    if d:
        return d
    m = re.match(r"^(\d{4})(?:\s+([A-Z][a-z]{2}))?", (text or "").strip())
    if not m:
        return None
    return m.group(1) + (f"-{gcat.MONTHS[m.group(2)]:02d}" if m.group(2) in gcat.MONTHS else "")


def flights_doc(launch_tsv: bytes, sites_tsv: bytes, since: str = SINCE) -> dict:
    """GCAT's launch.tsv and sites.tsv -> the flights file."""
    sites = gcat.sites_table(gcat.parse_tsv(sites_tsv))
    dash = lambda v: "" if (v or "").strip() in ("", "-") else v.strip()  # noqa: E731
    rows, used = [], {}
    for r in gcat.parse_tsv(launch_tsv):
        kind = CODES.get((r.get("LaunchCode") or "")[:1])
        date = _date(r.get("Launch_Date", ""))
        if not kind or not date or date < since or (r.get("Category") or "").strip() in P.COMBAT_CATEGORIES:
            continue
        code = (r.get("Launch_Site") or "").strip().rstrip("?")
        s = sites.get(code)
        if s:
            used[code] = [round(s["lon"], 4), round(s["lat"], 4), s["name"]]
        rows.append([r.get("Launch_Tag", ""), date, kind, dash(r.get("LV_Type")), dash(r.get("Category")), code,
                     dash(r.get("Dest"))])
    stamp = next((ln[len("# Updated"):].strip() for ln in launch_tsv[:4000].decode("utf-8", "replace").splitlines()
                  if ln.startswith("# Updated")), None)
    return {"version": 1, "about": ABOUT, "source": "https://planet4589.org/space/gcat/tsv/launch/launch.tsv",
            "citation": gcat.CITATION, "gcat_updated": stamp, "since": since, "fields": FIELDS,
            "sites": dict(sorted(used.items())), "flights": sorted(rows, key=lambda x: (x[1], x[0]))}


def dump_flights(doc: dict) -> str:
    """The flights file, one flight a line."""
    head = {k: v for k, v in doc.items() if k not in ("sites", "flights")}
    one = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))  # noqa: E731
    return (json.dumps(head, ensure_ascii=False, indent=1)[:-2]
            + ',\n "sites": {\n' + ",\n".join(f"  {one(k)}: {one(v)}" for k, v in doc["sites"].items())
            + '\n },\n "flights": [\n' + ",\n".join("  " + one(x) for x in doc["flights"]) + "\n ]\n}\n")


def load_flights(root: Path) -> dict | None:
    p = root / FLIGHTS
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def gcat_stamp(doc: dict | None) -> str | None:
    """`gcat_updated` ("2026 Dec 17 2248:05") as an ISO time."""
    d = gcat.vague_date((doc or {}).get("gcat_updated") or "")
    return d["time"] or (d["date"] + "T00:00:00Z" if d["date"] else None)


# ---------- precedent ----------

def into(dest: str, area: dict) -> bool:
    d = (dest or "").strip("()? ").lower()
    return bool(d) and any(d == n.lower() or d.startswith(n.lower() + " ") for n in area.get("gcat_dest") or [])


def home(lat: float, lon: float, areas: list[dict]) -> str | None:
    """The id of the first area holding a point, as nms.test_area() reads a closure's centre."""
    return next((a["id"] for a in areas if nms.in_test_area(lat, lon, a)), None)


def precedents(doc: dict | None, areas: list[dict]) -> dict[str, dict]:
    """Area id -> what GCAT lists there since `since`: `n` missile test flights, `from` and `into` (a flight that
    stays inside one area is in both and once in `n`), `last`, and `suborbital`, the suborbital rockets flown from it."""
    if not doc:
        return {}
    sites = doc.get("sites") or {}
    at = {code: home(v[1], v[0], areas) for code, v in sites.items()}
    out = {a["id"]: {"since": doc.get("since") or SINCE, "gcat_updated": doc.get("gcat_updated"), "n": 0, "from": 0,
                     "into": 0, "suborbital": 0, "last": None} for a in areas}
    for row in doc.get("flights") or []:
        r = dict(zip(doc.get("fields") or FIELDS, row))
        src = at.get(r["site"])
        if r["kind"] == SUBORBITAL:
            if src:
                out[src]["suborbital"] += 1
            continue
        for a in areas:
            here, there = src == a["id"], into(r["dest"], a)
            if not (here or there):
                continue
            p = out[a["id"]]
            p["n"] += 1
            p["from"] += here
            p["into"] += there
            if not p["last"] or r["date"] >= p["last"]["date"]:
                p["last"] = {"tag": r["tag"], "date": r["date"], "vehicle": r["vehicle"],
                             "site": (sites.get(r["site"]) or [None, None, r["site"]])[2], "dest": r["dest"] or None}
    for p in out.values():
        p["text"] = precedent_text(p)
    return out


_MON = list(gcat.MONTHS)


def _day(d: str) -> str:
    p = d.split("-")
    return " ".join(([str(int(p[2]))] if len(p) > 2 else []) + ([_MON[int(p[1]) - 1]] if len(p) > 1 else []) + [p[0]])


def precedent_text(p: dict) -> str:
    """"79 missile test flights since 2012 (0 from it, 79 into it), last 27 Aug 2026 (Yars)"."""
    if not p["n"]:
        s = f"no missile test flight from or into it since {p['since']}"
    else:
        s = (f"{p['n']} missile test flight{'s' if p['n'] != 1 else ''} since {p['since']} ({p['from']} from it, "
             f"{p['into']} into it), last {_day(p['last']['date'])} ({p['last']['vehicle']})")
    if p["suborbital"]:
        s += f"; {p['suborbital']} suborbital rocket{'s' if p['suborbital'] != 1 else ''} from it"
    return s


def with_precedent(doc: dict, flights: dict | None) -> dict:
    """test_areas.json as published on the site (data/test_areas.json): each area with its `precedent`."""
    prec = precedents(flights, doc.get("areas") or [])
    return {**doc, "areas": [{**a, **({"precedent": prec[a["id"]]} if a["id"] in prec else {})}
                             for a in doc.get("areas") or []]}


# ---------- live closures ----------

def _dt(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def closures(snap: dict, now: datetime) -> list[dict]:
    """The live notices in a missile test area, not yet over, one entry a notice with all its rings there. Left out: a
    notice a listed launch fits (nms.settle_tests), and one whose text says it is something other than missile firing."""
    by_id = {f"{n.get('number')} {n.get('fir') or ''}".strip(): n for n in (snap.get("nms") or {}).get("notices") or []}
    out: dict[str, dict] = {}
    for i, a in enumerate(snap.get("areas") or []):
        t = a.get("test_area")
        if not t or t.get("listed") or (a.get("off_live") or MISSILE_TEXT) != MISSILE_TEXT:
            continue
        wins = [w for w in a.get("windows") or [] if w.get("start") and w.get("end") and _dt(w["end"]) > now]
        if not wins:
            continue
        key = re.sub(r" area \d+$", "", a.get("id") or "")
        if key in out:
            if out[key]["area"] == t["id"]:
                out[key]["rings"].append(a["ring"])
                out[key]["area_i"].append(i)
            continue
        n = by_id.get(key) or {}
        span = a.get("span") or {"start": wins[0]["start"], "end": wins[-1]["end"]}
        out[key] = {"key": key, "area": t["id"], "name": t["name"], "state": t["state"],
                    **({"host": t["host"]} if t.get("host") else {}),
                    "windows": sorted(wins, key=lambda w: w["start"]), "start": span["start"], "end": span["end"],
                    "standing": _dt(span["end"]) - _dt(span["start"]) > timedelta(days=STANDING_DAYS),
                    "missile_text": a.get("off_live") == MISSILE_TEXT, "kept": a.get("kept"),
                    "lower": n.get("lower"), "upper": n.get("upper"), "issued": a.get("issued") or n.get("issued"),
                    **({"issuer": a["state"]} if a.get("state") else {}),
                    **({"pair": a["pair"]} if a.get("pair") else {}), "rings": [a["ring"]], "area_i": [i]}
    return sorted(out.values(), key=lambda c: (c["windows"][0]["start"], c["key"]))


def _merge(wins: list[dict]) -> list[dict]:
    out: list[dict] = []
    for w in sorted(wins, key=lambda w: (w["start"], w["end"])):
        if out and w["start"] <= out[-1]["end"]:
            out[-1]["end"] = max(out[-1]["end"], w["end"])
        else:
            out.append({"start": w["start"], "end": w["end"]})
    return out


def rows(found: list[dict], areas: list[dict], prec: dict[str, dict]) -> list[dict]:
    """closures() as the Live tab's rows: one area's, or paired areas', joined while their open times lie within GAP_H
    hours of each other; a standing closure joins only other standing ones. Soonest first, standing ones last."""
    pairs = {a["id"]: set(a.get("pairs_with") or []) for a in areas}
    gap = timedelta(hours=GAP_H)

    def near(x: dict, y: dict) -> bool:
        return any(_dt(v["start"]) <= _dt(w["end"]) + gap and _dt(w["start"]) <= _dt(v["end"]) + gap
                   for v in x["windows"] for w in y["windows"])

    groups: list[list[dict]] = []
    for c in found:
        hit = [g for g in groups if any((c["area"] == x["area"] or c["area"] in pairs.get(x["area"], ()))
                                        and c["standing"] == x["standing"] and near(c, x) for x in g)]
        groups = [g for g in groups if g not in hit] + [[x for g in hit for x in g] + [c]]
    out = []
    for g in groups:
        ids = sorted({c["area"] for c in g})
        first = {c["area"]: c for c in g}
        wins = _merge([w for c in g for w in c["windows"]])
        out.append({"areas": [{"id": i, "name": first[i]["name"], "state": first[i]["state"],
                               **({"host": first[i]["host"]} if first[i].get("host") else {}),
                               **({"precedent": prec[i]["text"]} if i in prec else {})} for i in ids],
                    "start": wins[0]["start"], "end": wins[-1]["end"], "windows": wins, "standing": g[0]["standing"],
                    "missile_text": any(c["missile_text"] for c in g),
                    "notices": [{"key": c["key"], "area": c["area"], "area_i": c["area_i"]}
                                for c in sorted(g, key=lambda c: c["key"])]})
    return sorted(out, key=lambda r: (r["standing"], r["start"], r["areas"][0]["id"]))


def live(snap: dict, areas: list[dict], flights: dict | None) -> dict:
    """snapshot.json's `tests`: the rows, the closures behind them (the feed's items) and the precedent's date."""
    found = closures(snap, _dt(snap["generated_at"]))
    prec = precedents(flights, areas)
    return {"note": NOT_A_FORECAST, "gcat_updated": (flights or {}).get("gcat_updated"), "gcat_at": gcat_stamp(flights),
            "rows": rows(found, areas, prec),
            "closures": [{**{k: v for k, v in c.items() if k != "rings"},
                          **({"precedent": prec[c["area"]]} if c["area"] in prec else {})} for c in found]}
