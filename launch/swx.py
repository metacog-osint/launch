"""Space weather beside launches: NOAA's forecast for a scheduled launch's day, and the measured levels at lift-off.

Launch collects no space weather. Noisefloor does, once for every program, and publishes it as contract `nf-swx/1`
(noisefloor.theintelligence.company/data/swx/current.json). This module reads that file, one request a run, and
NOAA's scale wording beside it (scales.json), and writes two kinds of line:

  forecast   on a scheduled launch whose listed day is one of the three UTC days NOAA's 3-day forecast covers: the
             highest G level and Kp NOAA forecasts for that day, and NOAA's chances of an R1-R2 or R3+ radio blackout
             and of an S1+ radiation storm. Always labelled a forecast, with the time NOAA issued it. Made only from a
             file younger than its own `valid_for_s` whose NOAA source is not stale: an old file is no reading, never
             a quiet one.
  measured   on a launch flown in the last FLOWN_DAYS days whose time is known to the minute: the Kp of the 3-hour
             window that holds the lift-off time once NOAA no longer calls it estimated (Orbit's rule for the same
             figure on its `orbit:launch:*` items, so the two programs agree), with the R and S levels of that window
             once it has ended. For a launch to a low orbit, also the highest Kp and G level in the observed windows
             since, up to AFTER_DAYS days: drag at low deployment altitudes rises in a geomagnetic storm, and NOAA's
             own words for that level's effect on spacecraft are quoted when the level reached G1.

G, R and S are NOAA's space weather scales (geomagnetic storms, radio blackouts, solar radiation storms), each from 1
(minor) to 5 (extreme); Kp is the planetary index of geomagnetic activity, 0 to 9, in 3-hour windows. The levels are
NOAA's classification and are quoted as that. A line says what NOAA forecast or measured at a time. It never says a
launch will slip, and never that space weather explains anything that happened to a launch or its payloads.

Nothing is stored: each run reads the lines again from Noisefloor's seven-day series, and Orbit keeps the lasting
record of the Kp at each launch. Standard library only.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

URL = "https://noisefloor.theintelligence.company/data/swx/current.json"
SCALES_URL = "https://noisefloor.theintelligence.company/data/swx/scales.json"
CONTRACT = "nf-swx/1"
SOURCE = "noaa-swpc"
CREDIT = "NOAA Space Weather Prediction Center, read from Noisefloor"
PAGE = "https://noisefloor.theintelligence.company/space"
VALID_S = 10800             # the contract's default when a file gives no valid_for_s
WINDOW_H = 3                # NOAA's Kp windows
FLOWN_DAYS = 7              # as feed.FLOWN_DAYS: a flown launch carries its line this long
AFTER_DAYS = 3              # how long after lift-off the "since" reading follows a low-orbit launch
LOW_ORBITS = ("LEO", "SSO / polar", "Space station")   # catalog's orbit classes that deploy in low orbit
EXACT = ("second", "minute")    # a listed time this fine places a lift-off in one 3-hour window
DAY = ("second", "minute", "hour", "day")   # a listed time this fine places a launch in one UTC day
DESCRIPTOR = {1: "minor", 2: "moderate", 3: "strong", 4: "severe", 5: "extreme"}
SCALE_NAME = {"G": "geomagnetic storm", "R": "radio blackout", "S": "solar radiation storm"}


def _dt(s) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def _rows(x, keys: tuple[str, ...]) -> list[dict]:
    return [{k: r.get(k) for k in keys if r.get(k) is not None} for r in x or [] if isinstance(r, dict)]


def read(body: bytes, scales_body: bytes | None = None) -> dict:
    """The parts of Noisefloor's file Launch uses. Raises ValueError on another contract; tolerates missing keys."""
    d = json.loads(body)
    if not isinstance(d, dict) or d.get("contract") != CONTRACT:
        raise ValueError(f"not a {CONTRACT} file")
    sc, ix = d.get("scales") or {}, d.get("indices") or {}
    g, r, s = (sc.get(k) or {} for k in "GRS")
    noaa = next((x for x in d.get("sources") or [] if isinstance(x, dict) and x.get("id") == SOURCE), None)
    out = {
        "contract": CONTRACT, "generated": d.get("generated"), "valid_for_s": _num(d.get("valid_for_s")) or VALID_S,
        # No NOAA source row is no reading of NOAA, as a stale one is.
        "stale": bool(noaa.get("stale")) if noaa else True,
        "forecast_issued": g.get("forecast_issued"),
        "g_forecast": _rows(g.get("forecast"), ("day", "max", "kp_max")),
        "r_forecast": _rows(r.get("forecast"), ("day", "p_r1_r2", "p_r3_plus")),
        "s_forecast": _rows(s.get("forecast"), ("day", "p_s1_plus")),
        "kp_3h": _rows(ix.get("kp_3h"), ("start", "kp", "kind", "g")),
        "r_3h": _rows(ix.get("r_3h"), ("start", "max", "class_max")),
        "s_3h": _rows(ix.get("s_3h"), ("start", "max")),
    }
    if scales_body:
        try:
            levels = (json.loads(scales_body) or {}).get("levels") or {}
        except ValueError:
            levels = {}
        craft = {}
        for n in range(1, 6):
            for e in (levels.get(f"G{n}") or {}).get("effects") or []:
                if isinstance(e, dict) and str(e.get("label") or "").lower().startswith("spacecraft") and e.get("text"):
                    craft[str(n)] = e["text"].strip()
        if craft:
            out["g_spacecraft"] = craft
    return out


def level(scale: str, n) -> str:
    """'below G1' or 'G2 (moderate)': NOAA's level with NOAA's descriptor."""
    n = int(n or 0)
    return f"below {scale}1" if n < 1 else f"{scale}{n} ({DESCRIPTOR.get(n, 'level ' + str(n))})"


def current(doc: dict | None, now: datetime) -> bool:
    """True when the file may be read as a present reading: NOAA not stale, and generated within its own validity."""
    gen = _dt((doc or {}).get("generated"))
    return bool(doc) and not doc.get("stale") and gen is not None and (
        timedelta(0) <= now - gen <= timedelta(seconds=doc.get("valid_for_s") or VALID_S)
        or gen > now)   # a file stamped a little after the run's own clock is as fresh as one can be


def _minute(s: str | None) -> str:
    return (s or "")[:16].replace("T", " ") + " UTC" if s else "a time not given"


def forecast(doc: dict | None, net: str | None, precision: str | None, now: datetime) -> dict | None:
    """NOAA's forecast for the UTC day of a scheduled launch's listed time, or None when the file is not current,
    the listed time is coarser than a day or already past, or the day lies outside NOAA's three days."""
    t = _dt(net)
    if not current(doc, now) or t is None or (precision or "minute").lower() not in DAY:
        return None
    day = t.astimezone(timezone.utc).strftime("%Y-%m-%d")
    if day < now.strftime("%Y-%m-%d"):
        return None
    by = {k: next((x for x in doc.get(k) or [] if x.get("day") == day), None)
          for k in ("g_forecast", "r_forecast", "s_forecast")}
    g = by["g_forecast"]
    if not g or _num(g.get("max")) is None:
        return None
    out = {"kind": "forecast", "day": day, "issued": doc.get("forecast_issued"), "read": doc.get("generated"),
           "g_max": int(g["max"]), "source": SOURCE}
    if _num(g.get("kp_max")) is not None:
        out["kp_max"] = g["kp_max"]
    for src, keys in (("r_forecast", ("p_r1_r2", "p_r3_plus")), ("s_forecast", ("p_s1_plus",))):
        for k in keys:
            if by[src] and _num(by[src].get(k)) is not None:
                out[k] = by[src][k]
    bits = [f"geomagnetic activity {level('G', out['g_max'])}"
            + (f" (highest Kp {out['kp_max']:g})" if "kp_max" in out else "")]
    if "p_r1_r2" in out or "p_r3_plus" in out:
        bits.append("a radio blackout: " + " and ".join(
            x for x in (f"{out['p_r1_r2']:g}% chance of R1 or R2" if "p_r1_r2" in out else "",
                        f"{out['p_r3_plus']:g}% of R3 or stronger" if "p_r3_plus" in out else "") if x))
    if "p_s1_plus" in out:
        bits.append(f"a solar radiation storm: {out['p_s1_plus']:g}% chance of S1 or stronger")
    out["text"] = (f"NOAA's forecast for {day} (UTC), issued {_minute(out['issued'])}: " + "; ".join(bits)
                   + ". This is NOAA's forecast for the day of the listed time, not a measurement, and it says "
                   "nothing of whether the launch will fly.")
    return out


def _window(rows: list[dict], t: datetime) -> dict | None:
    for x in rows or []:
        s = _dt(x.get("start"))
        if s and s <= t < s + timedelta(hours=WINDOW_H):
            return x
    return None


def measured(doc: dict | None, time: str | None, orbit: str | None = None, exact: bool = True) -> dict | None:
    """The measured levels in the 3-hour window holding a flown launch's time, or None while NOAA's Kp for that window
    is still its estimate, when the window has left Noisefloor's series, or when the time is not known to the minute."""
    t = _dt(time)
    if not doc or t is None or not exact:
        return None
    w = _window(doc.get("kp_3h"), t)
    if not w or w.get("kind") != "observed" or _num(w.get("kp")) is None:
        return None
    g = int(w["g"]) if _num(w.get("g")) is not None else None
    out = {"kind": "measured", "kp_at_launch": w["kp"], "kp_window": w["start"], "kp_source": SOURCE,
           **({"g_level_at_launch": g} if g is not None else {})}
    words = [f"Kp was {w['kp']:g} in the 3 hours from {_minute(w['start'])}"
             + (f", {level('G', g)} on NOAA's geomagnetic storm scale" if g is not None else "")]
    gen = _dt(doc.get("generated"))
    ended = gen is not None and _dt(w["start"]) + timedelta(hours=WINDOW_H) <= gen
    for scale, key in (("R", "r_3h"), ("S", "s_3h")):
        x = _window(doc.get(key), t) if ended else None
        if x and _num(x.get("max")) is not None:
            out[f"{scale.lower()}_level_at_launch"] = int(x["max"])
            words.append(f"{SCALE_NAME[scale]}s were {level(scale, x['max'])}"
                         + (f" (largest flare {x['class_max']})" if scale == "R" and x.get("class_max") else ""))
    text = "At lift-off, by NOAA's measurements: " + "; ".join(words) + "."
    if orbit in LOW_ORBITS:
        end = t + timedelta(days=AFTER_DAYS)
        since = [x for x in doc.get("kp_3h") or [] if x.get("kind") == "observed" and _num(x.get("kp")) is not None
                 and (s := _dt(x.get("start"))) and _dt(w["start"]) < s < end]
        if since:
            top = max(since, key=lambda x: x["kp"])
            to = min(_dt(since[-1]["start"]) + timedelta(hours=WINDOW_H), end)
            gmax = max(int(x.get("g") or 0) for x in since)
            out["after"] = {"to": _iso(to), "kp_max": top["kp"], "kp_max_window": top["start"], "g_max": gmax,
                            "complete": to >= end}
            hours = round((to - t).total_seconds() / 3600)
            span = f"{hours} hours" if hours < 48 else f"{round(hours / 24)} days"
            text += (f" In the {span} after (to {_minute(_iso(to))}; followed for {AFTER_DAYS} days because the launch "
                     f"went to a low orbit), the highest Kp was {top['kp']:g}, {level('G', gmax)}"
                     + (f", in the 3 hours from {_minute(top['start'])}" if gmax >= 1 else "") + ".")
            quote = (doc.get("g_spacecraft") or {}).get(str(gmax))
            if gmax >= 1 and quote:
                text += f" NOAA's scale says of G{gmax}, for spacecraft: \"{quote.rstrip('.')}.\""
    out["text"] = text + " These are facts about the time, not about the launch or its payloads."
    return out


def exact_time(r: dict) -> bool:
    """A History record whose launch time is known to the minute (catalog.build_index fields)."""
    if r.get("time_basis") == "date" or r.get("time_uncertain"):
        return False
    return not r.get("provisional") or str(r.get("net_precision") or "minute").lower() in EXACT


def attach(records: list[dict], doc: dict | None, generated: str) -> int:
    """Put `swx` on each scheduled record NOAA's forecast covers and on each launch flown in the last FLOWN_DAYS
    days that has a measured reading. Returns how many records gained a line."""
    now = _dt(generated)
    if not doc or now is None:
        return 0
    n = 0
    for r in records:
        line = None
        if r.get("status") == "upcoming":
            line = forecast(doc, r.get("time"), r.get("net_precision"), now)
        elif r.get("status") == "launched" and (t := _dt(r.get("time"))) and now - timedelta(days=FLOWN_DAYS) <= t <= now:
            line = measured(doc, r.get("time"), r.get("orbit"), exact_time(r))
        if line:
            r["swx"] = line
            n += 1
    return n
