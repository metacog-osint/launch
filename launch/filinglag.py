"""How late each state files: the time from the launching state's first notice for a launch to each downrange
state's first notice for it, by launch site (ideas#1019).

Inputs, all kept by Launch already:
  - the NMS ledger (data/nms-closures.json, launch/nms.py): every closure notice kept since 18 Nov 2026, with the
    NMS `issued` time;
    and the route notices it keeps beside them (`kept` "route", nms.route_notice);
  - Joey0609/notams (history/joey.json): the notices whose text carries the FAA search's CREATED line (`created`, the
    issue time; 121 notices of Jul to Nov 2026 as pinned); the rest have no issue time and are not used;
  - the launches: Launch Library 2's ledger (flown, data/ll2-ledger.json) and the upcoming store's listed launches.
NotamForChina's list gives no issue times, so it adds nothing here.

A notice is tied to a launch as Launch ties Joey0609's notices (catalog.joey_window_join, rule 2, without the
signature pass): a window of the notice (B) to C)) holds the launch time within TOL_HOURS either side; the launch is
the state's the notice is for (the state its text names, else the issuing state when that state launches; else
any); its pad lies within MAX_NM of one of the notice's places (its areas, else its Q-line centre); of several, the
nearest pad, then the nearest in time; a window over LONG_HOURS ties only when one launch qualifies. One NOTAM
(number and FIR) is counted once, at its earliest issue time.

Per launch: the launching state's first notice (`home`), then each other issuing state's first notice and its lag
from `home`, in hours (negative when it came first). Per site and downrange state: the launches from that site with
a home notice, how many had that state's notice, and the lags (median, largest). A site with no home notice in
the record has no row. This is the record of the notices Launch has kept, which begins on 18 Nov 2026 for NMS; it
is history, not a forecast.

Standard-library Python only.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from statistics import median

from . import notam

TOL_HOURS = 2
MAX_NM = 5000          # catalog.JOEY_NM
LONG_HOURS = 7 * 24    # catalog.JOEY_LONG_HOURS
MIN_SEEN = 2           # a downrange state is named on a live launch only once it filed for this many past launches
SCHEMA = "launch-filing-lag/1"


def _dt(s) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")) if s else None
    except ValueError:
        return None


def _iso(d: datetime) -> str:
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def _hours(a: datetime, b: datetime) -> float:
    return round((b - a).total_seconds() / 3600, 1)


def places(n: dict) -> list[tuple[float, float]]:
    """(lat, lon) of a notice's areas, else of its Q-line centre (not when the Q-line radius is 999, the whole FIR)."""
    out = [notam.centroid(r) for r in n.get("rings") or [] if r and len(r) >= 3]
    if not out:
        c = n.get("q_centre") or ((n.get("q") or {}).get("centre"))
        rad = n.get("q_radius_nm") if "q_radius_nm" in n else (n.get("q") or {}).get("radius_nm")
        if c and len(c) == 2 and (rad is None or rad < 999):
            out = [(c[1], c[0])]
    return out


def windows(n: dict) -> list[tuple[datetime, datetime]]:
    """The notice's D) schedule as dated windows where it reads (notam.schedule_windows), else B) to C)."""
    ws = notam.schedule_windows(n.get("schedule"), n.get("start"), n.get("end")) or [(n.get("start"), n.get("end"))]
    out = [(_dt(a), _dt(b)) for a, b in ws]
    return [(a, b) for a, b in out if a and b]


def _named(r: dict, text: str) -> bool:
    """The launch's mission name (four letters or more) is in the notice's text ("ROCKET FRAGMENTS (BLIZZARD)")."""
    m = (r.get("mission") or (r.get("name") or "").split("|")[-1]).strip().upper()
    return len(m) >= 4 and not m.startswith("UNKNOWN") and m in text.upper()


def issue_time(n: dict) -> str | None:
    return n.get("issued") or n.get("created")


def notices_from(nms_doc: dict | None, routes_doc: dict | None, joey_doc: dict | None) -> list[dict]:
    """Every notice with an issue time, once per NOTAM (number and FIR), at its earliest issue time."""
    from .nms import off_live   # here: nms imports this module's tie for route notices
    best: dict[str, dict] = {}
    for name, doc in (("nms", nms_doc), ("nms-route", routes_doc), ("joey", joey_doc)):
        for n in (doc or {}).get("notices") or []:
            if n.get("kept") == "report":   # filed after a missile launch (launch/reported.py), not before one
                continue
            src = "nms-route" if n.get("kept") == "route" else name
            t = _dt(issue_time(n))
            if not (t and n.get("number") and n.get("start") and n.get("end")):
                continue
            if src == "nms" and off_live(n.get("text")):   # its text says it is not a space launch
                continue
            k = f"{n['number']}|{n.get('fir') or ''}"
            if k not in best or _dt(issue_time(best[k])) > t:
                best[k] = {**n, "source": src, "issued_at": _iso(t)}
    return list(best.values())


def launches_from(ll2_ledger: dict | None, records: list[dict] | None) -> list[dict]:
    """Launches with a time and a pad: LL2's ledger (flown), then the upcoming store's records not in it."""
    out, seen = [], set()
    for r in (ll2_ledger or {}).get("launches") or []:
        if r.get("net") and r.get("lat") is not None:
            out.append({**r, "key": "ll2:" + str(r.get("id")), "flown": True})
            seen.add(str(r.get("id")))
    for r in records or []:
        ref = (r.get("refs") or {}).get("ll2")
        if ref and str(ref) in seen:
            continue
        if r.get("net") and r.get("lat") is not None and (r.get("net_precision") or "").lower() in (
                "", "second", "minute", "hour", "closure window"):
            out.append({**r, "key": r.get("id"), "flown": False})
    return out


def _country(r: dict) -> str | None:
    return r.get("pad_country") or next(iter(r.get("provider_countries") or []), None)


def tie(n: dict, launches: list[dict], launching: set) -> dict | None:
    """The launch a notice is for (module docstring), or None. A launch whose mission name the text carries comes
    first. The notice's state's launches are tried first; when none fits, any state's (a downrange state that also
    launches, such as Japan or Brazil, files notices for others' launches), only when the text names a space-launch
    cause (nms.ROUTE_CAUSE). A notice with no place (no area, no usable Q-line) ties only when one launch qualifies."""
    s, e = _dt(n.get("start")), _dt(n.get("end"))
    wins = windows(n)
    if not (s and e and wins):
        return None
    pts = places(n)
    text = n.get("text") or n.get("e_text") or ""
    actor = (n.get("named_states") or [None])[0] or (n.get("issuing_state") if n.get("issuing_state") in launching
                                                       else None)
    mid = s + (e - s) / 2

    def fits(r) -> tuple | None:
        t = _dt(r.get("net"))
        if not t or not any(a - timedelta(hours=TOL_HOURS) <= t <= b + timedelta(hours=TOL_HOURS) for a, b in wins):
            return None
        d = min((notam.haversine_nm(r["lat"], r["lon"], la, lo_) for la, lo_ in pts), default=0.0)
        if d > MAX_NM:
            return None
        return (not _named(r, text), d, abs((t - mid).total_seconds()), r)

    from .nms import ROUTE_CAUSE   # here: nms imports this module for route notices
    cands = []
    for only in ([actor, None] if actor and ROUTE_CAUSE.search(text.upper()) else [actor]):
        cands = [c for c in (fits(r) for r in launches if only is None or _country(r) == only) if c]
        if cands:
            break
    if not cands:
        return None
    named = [c for c in cands if not c[0]]
    if len(named) == 1:
        return named[0][3]
    if len(cands) > 1 and (not pts or (e - s).total_seconds() / 3600 > LONG_HOURS):
        return None
    return min(cands, key=lambda c: c[:3])[3]


def per_launch(notices: list[dict], launches: list[dict]) -> list[dict]:
    """Each launch with at least one tied notice: its home notice and each state's first notice and lag."""
    launching = {_country(r) for r in launches if _country(r)}
    by: dict[str, list] = {}
    keyed = {r["key"]: r for r in launches}
    for n in notices:
        r = tie(n, launches, launching)
        if r:
            by.setdefault(r["key"], []).append(n)
    out = []
    for k, ns in by.items():
        r = keyed[k]
        home_state = _country(r)
        firsts: dict[str, dict] = {}
        for n in sorted(ns, key=lambda n: n["issued_at"]):
            st = n.get("issuing_state") or "?"
            firsts.setdefault(st, n)
        home = firsts.get(home_state)
        states = []
        for st, n in sorted(firsts.items(), key=lambda kv: kv[1]["issued_at"]):
            states.append({"state": st, "fir": n.get("fir"), "number": n.get("number"), "issued": n["issued_at"],
                           "source": n["source"], "kind": "route" if n["source"] == "nms-route" else "area",
                           "lag_h": _hours(_dt(home["issued_at"]), _dt(n["issued_at"])) if home else None,
                           "before_launch_h": _hours(_dt(n["issued_at"]), _dt(r["net"]))})
        out.append({"launch": k, "name": r.get("name"), "net": r.get("net"), "net_precision": r.get("net_precision"),
                    "site": r.get("location"),
                    "country": home_state, "flown": r["flown"], "home": home["issued_at"] if home else None,
                    "states": states})
    return sorted(out, key=lambda x: x["net"])


def table(rows: list[dict]) -> list[dict]:
    """Per site and downrange state: launches with a home notice, how many had the state's notice, and its lags."""
    sites: dict[str, list] = {}
    for x in rows:
        if x["home"] and x["flown"] and x.get("site"):
            sites.setdefault(x["site"], []).append(x)
    out = []
    for site, xs in sites.items():
        seen: dict[str, list] = {}
        firs: dict[str, set] = {}
        for x in xs:
            for s in x["states"]:
                if s["state"] != x["country"] and s["lag_h"] is not None:
                    seen.setdefault(s["state"], []).append(s["lag_h"])
                    firs.setdefault(s["state"], set()).add(s["fir"] or "")
        for st, lags in sorted(seen.items(), key=lambda kv: -len(kv[1])):
            out.append({"site": site, "country": xs[0]["country"], "state": st, "firs": sorted(firs[st] - {""}),
                        "launches": len(xs), "seen": len(lags), "median_h": round(median(lags), 1),
                        "max_h": max(lags), "min_h": min(lags), "before_home": sum(1 for v in lags if v < 0)})
    return sorted(out, key=lambda r: (r["site"], -r["seen"], r["state"]))


def pending(rows: list[dict], tab: list[dict], now: datetime) -> list[dict]:
    """Launches not yet flown with a home notice: each downrange state that filed for at least MIN_SEEN past launches
    from the site, and whether its notice is in yet ("a downrange notice from X usually follows within N h; none
    seen yet")."""
    by_site: dict[str, list] = {}
    for t in tab:
        if t["seen"] >= MIN_SEEN:
            by_site.setdefault(t["site"], []).append(t)
    out = []
    for x in rows:
        if x["flown"] or not x["home"] or (_dt(x["net"]) or now) < now - timedelta(hours=6):
            continue
        have = {s["state"] for s in x["states"]}
        exp = [{"state": t["state"], "firs": t["firs"], "seen": t["seen"], "launches": t["launches"],
                "median_h": t["median_h"], "max_h": t["max_h"], "in": t["state"] in have}
               for t in by_site.get(x.get("site") or "", [])]
        if exp:
            out.append({"launch": x["launch"], "name": x["name"], "net": x["net"], "net_precision": x["net_precision"],
                        "home": x["home"], "expect": exp})
    return out


def build(nms_doc, routes_doc, joey_doc, ll2_ledger, records, now: datetime) -> dict:
    notices = notices_from(nms_doc, routes_doc, joey_doc)
    rows = per_launch(notices, launches_from(ll2_ledger, records))
    tab = table(rows)
    return {"schema": SCHEMA, "generated_at": _iso(now),
            "about": " ".join(__doc__.split("\n\n")[0].split()) + " History, not a forecast.",
            "counts": {"notices": len(notices), "launches_with_notices": len(rows),
                       "with_home_notice": sum(1 for x in rows if x["home"])},
            "table": tab, "pending": pending(rows, tab, now), "launches": rows}
