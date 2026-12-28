"""The cause of each scored miss, and the causes seen twice (data/scores.json).

Every row of data/scores.json whose verdict is "miss" carries a `cause`: {id, inputs, current}. `id` is one of CAUSES,
the first whose rule holds, tried in the order RULES gives for the row's key; `inputs` are the values the rule
compared; `current` says the reading was made by the key's predictor as it stands (its method version at or after the
key's `last_changed`). A cause is worked out at each build from the frozen reading and what flew: nothing here changes
a reading or a hit rule.

A cause that holds on two or more current misses of one key, where the cause is one a fault is opened for (`fault`),
is listed in scores.json `repeats` with id `miss:<key>:<cause>` and the launches as fixtures; faults.py publishes each
as a `repeat-miss` fault. "spread" and "chance" open none: they are the misses a hit rule's own stated share allows
for. A miss of a predictor that has changed since stays on the record with its cause but counts toward no repeat: the
change was made for it.

Standard library only; no request.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from . import notam, timing, untied

LISTED_NM = timing.LISTED_NM   # a pad this far from the one the reading had is another site's
LISTED_FINE = ("Second", "Minute")   # a listed time this precise is a time, not a placeholder
LISTED_TOL_MIN = 1.0   # a liftoff this near the listed time flew at the listed time
SURE_P = 0.9   # a call this sure leaves a miss under one chance in ten

# id: (label, the rule in one sentence, whether two current misses open a fault)
CAUSES = {
    "site-moved": ("Flew from another site", f"The flown pad lies more than {LISTED_NM:g} NM from the pad the reading had.",
                   True),
    "notice-read-in-part": ("Notice read in part", "A notice tied to the launch at the reading had its times read "
                            "only in part (a period of its schedule may have been lost), and the miss is in a figure "
                            "read from its windows.", True),
    "window-moved": ("Window moved after the reading", "Liftoff lies outside every window of the notices tied to the "
                     "launch at the reading: the launch or its closure moved after it.", True),
    "listed-time": ("Listed time passed over", f"The listing gave the time to the {' or '.join(x.lower() for x in LISTED_FINE)}"
                    f", the launch flew within {LISTED_TOL_MIN:g} minute of it, and the band from the window did not "
                    "hold it.", True),
    "spread": ("Outside the band, within its spread", "Liftoff outside the band by no more than the band is wide, or a "
               "flown inclination outside its range by no more than the range is wide: one of the launches outside "
               "the share that the hit rule allows for.", False),
    "liftoff-off": ("Liftoff missed", "The same launch's expected liftoff was a miss, and the plane follows the liftoff "
                    "time.", True),
    "inclination-off": ("Inclination off its range", "The same launch's inclination was a miss: the flown inclination "
                        "lay outside the range given.", True),
    "orbit-assumed": ("Orbit assumed", "No inclination was read for the launch, and the path's last leg follows an "
                      "inclination taken from the kind of orbit, which was not the one flown.", True),
    "against-odds": ("Sure call wrong", f"A call given {SURE_P:.0%} or more named a vehicle or series that did not fly.",
                     True),
    "chance": ("Call wrong at its odds", f"A call given under {SURE_P:.0%} named a vehicle or series that did not fly: "
               "the misses its probability allows for, which the Brier score weighs.", False),
    "past-flights": ("Heading taken from past flights", "No closure area lay on the path and nothing listed gave a "
                     "heading, so the path was taken from earlier launches: a weak estimate, whose back-test says most "
                     "such paths miss.", False),
    "unexplained": ("No cause found", "None of the rules above holds: the inputs were in hand and the figure was off.",
                    True),
}

RULES = {
    "liftoff": ("site-moved", "notice-read-in-part", "window-moved", "listed-time", "spread", "unexplained"),
    "notice_tie": ("site-moved", "notice-read-in-part", "window-moved", "unexplained"),
    "inclination": ("site-moved", "spread", "unexplained"),
    "node_time": ("site-moved", "notice-read-in-part", "window-moved", "liftoff-off", "inclination-off",
                  "unexplained"),
    "azimuth": ("site-moved", "inclination-off", "unexplained"),   # a closure's estimate (predictions.ESTIMATES)
    "path": ("site-moved", "past-flights", "inclination-off", "orbit-assumed", "unexplained"),
    "vehicle": ("against-odds", "chance"),
    "payload_series": ("against-odds", "chance"),
}


def _dt(s) -> datetime | None:
    if not isinstance(s, str) or len(s) < 16:
        return None
    try:
        t = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def _version(m: str | None) -> tuple:
    try:
        return tuple(int(x) for x in (m or "").split("-")[1].split("."))
    except (IndexError, ValueError):
        return ()


def current(method: str | None, last_changed: str | None) -> bool:
    """Whether a reading of `method` was made by the predictor as it stands since `last_changed`."""
    m, c = _version(method), _version(last_changed)
    return bool(m) and (not c or m >= c)


def _minute(t: datetime, up: bool) -> datetime:
    f = t.replace(second=0, microsecond=0)
    return f + timedelta(minutes=1) if up and f != t else f


def _mins(a: datetime, b: datetime) -> float:
    return round((a - b).total_seconds() / 60, 1)


class _Facts:
    """What the rules read for one launch: its frozen entry, its flown record, its rows by key."""

    def __init__(self, entry: dict | None, record: dict | None, rows: list[dict]):
        self.e, self.r = entry or {}, record or {}
        self.rows = {w["key"]: w for w in rows}
        rd = (self.e.get("readings") or {})
        self.tie = rd.get("notice_tie") or {}
        self.path = rd.get("path") or {}
        t = next((w["actual"] for k in ("liftoff", "notice_tie") if (w := self.rows.get(k)) and w.get("actual")), None)
        self.liftoff = _dt(t or self.e.get("liftoff"))


def _site_moved(key, w, f):
    a, b = f.e.get("pad"), f.r.get("pad")
    if not a or not b:
        return None
    nm = notam.haversine_nm(a[1], a[0], b[1], b[0])
    return nm > LISTED_NM and {"read_site": f.e.get("site"), "flown_site": f.r.get("site"), "nm": round(nm)}


def _read_in_part(key, w, f):
    part = f.tie.get("read_in_part") if f.tie.get("made") else None
    return bool(part) and {"notices": part}


def _window_moved(key, w, f):
    wins = f.tie.get("windows") if f.tie.get("made") else None
    if not wins or not f.liftoff:
        return None
    if any(_dt(a) <= f.liftoff <= _dt(b) for a, b in wins):
        return None
    return {"liftoff": w.get("actual") if key == "liftoff" else _iso(f.liftoff), "windows": wins,
            "listed": f.e.get("net")}


def _iso(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def _band(w):
    g = w.get("range")
    if not g or len(g) != 2:
        return None
    lo, hi = _dt(g[0]), _dt(g[1])
    return (_minute(lo, False), _minute(hi, True)) if lo and hi else None


def _listed_time(key, w, f):
    net, prec, b = _dt(f.e.get("net")), f.e.get("net_precision"), _band(w)
    if not net or prec not in LISTED_FINE or not f.liftoff or not b:
        return None
    off = abs(_mins(f.liftoff, net))
    return off <= LISTED_TOL_MIN and {"listed": f.e.get("net"), "precision": prec, "liftoff": w.get("actual"),
                                      "band": w.get("range"), "listed_off_min": off}


def _off(w, f):
    b = _band(w)
    if not b or not f.liftoff:
        return None
    lo, hi = b
    return {"off_min": max(_mins(lo, f.liftoff), _mins(f.liftoff, hi), 0.0), "band_min": _mins(hi, lo)}


def _inc_spread(w):
    g, a = w.get("range"), w.get("actual")
    if not g or len(g) != 2 or not isinstance(a, (int, float)):
        return None
    lo, hi = g
    off = max(lo - a, a - hi, 0.0)
    return {"off_deg": round(off, 2), "range_deg": round(hi - lo, 2), "range": g, "flown": a} if off <= hi - lo else None


def _spread(key, w, f):
    if key == "inclination":
        return _inc_spread(w)
    x = _off(w, f)
    return x and x["off_min"] <= x["band_min"] and x


def _sibling_miss(name):
    def rule(key, w, f):
        s = f.rows.get(name)
        return bool(s and s.get("verdict") == "miss") and {
            f"{name}_error": s.get("error"), **({f"{name}_cause": s["cause"]["id"]} if s.get("cause") else {})}
    return rule


def _orbit_assumed(key, w, f):
    s = f.rows.get("inclination")
    if not s or s.get("verdict") != "not made" or "inclination" not in (f.path.get("basis") or ""):
        return None
    return {"inclination_read": False, "basis_names_inclination": True, "flown_inclination": s.get("actual")}


def _past_flights(key, w, f):
    k = f.path.get("fallback")
    return bool(k) and {"fallback": k, "error": w.get("error")}


def _odds(sure):
    def rule(key, w, f):
        p = w.get("p")
        return p is not None and (p >= SURE_P) == sure and {"named": w.get("predicted"), "p": p, "flew": w.get("actual")}
    return rule


def _unexplained(key, w, f):
    x = {"error": w.get("error")}
    if key == "liftoff":
        x.update(_off(w, f) or {})
    elif key == "node_time":
        x["calibration"] = ((f.e.get("readings") or {}).get("node_time") or {}).get("key")
    elif key == "path":
        x["through_areas"] = w.get("through_areas")
    elif key == "inclination":
        x["range"] = w.get("range")
    elif key == "notice_tie":
        x["windows"] = f.tie.get("windows")
    return x


TESTS = {"site-moved": _site_moved, "notice-read-in-part": _read_in_part, "window-moved": _window_moved, "listed-time": _listed_time, "spread": _spread,
         "liftoff-off": _sibling_miss("liftoff"), "inclination-off": _sibling_miss("inclination"),
         "orbit-assumed": _orbit_assumed, "past-flights": _past_flights, "against-odds": _odds(True), "chance": _odds(False),
         "unexplained": _unexplained}


def classify(key: str, row: dict, facts: _Facts) -> dict | None:
    """The cause of the miss `row` of `key`: {id, inputs}, or None for a row that is no miss or a key with no rules."""
    if row.get("verdict") != "miss":
        return None
    for c in RULES.get(key, ()):
        got = TESTS[c](key, row, facts)
        if got:
            return {"id": c, "inputs": got if isinstance(got, dict) else {}}
    return None


def attach(rows: list[dict], entry: dict | None, record: dict | None, last_changed: dict[str, str]) -> list[dict]:
    """Give each miss in one launch's `rows` its cause, in place, liftoff and inclination first so that a row which
    follows them can name their cause. `entry`: the launch's frozen entry (or the closure's); `record`: the flown
    record; `last_changed`: the method version that last changed each key's predictor."""
    f = _Facts(entry, record, rows)
    for w in sorted(rows, key=lambda w: (w["key"] not in ("liftoff", "inclination"))):
        c = classify(w["key"], w, f)
        if c:
            w["cause"] = {**c, "current": current(w.get("method"), last_changed.get(w["key"]))}
    return rows


def _cause(c: str) -> tuple:
    """(label, rule, fault) of a miss cause or of an untied review's cause (untied.CAUSES)."""
    return CAUSES.get(c) or untied.CAUSES[c]


def counts(rows: list[dict]) -> dict[str, int]:
    """Rows by cause, in CAUSES order, then untied.CAUSES order."""
    n = {}
    for w in rows:
        if w.get("cause"):
            n[w["cause"]["id"]] = n.get(w["cause"]["id"], 0) + 1
    return {c: n[c] for c in [*CAUSES, *untied.CAUSES] if c in n}


def next_affected(store: dict, key: str, now: str) -> dict | None:
    """The next launch not yet flown (or, for the vehicle, closure not yet open) whose reading of `key` gives a
    figure: the first the cause could touch. {id, label, time} or None."""
    ahead = [(e.get("net") or "", e["id"], e.get("label")) for e in store.get("launches") or []
             if not e.get("frozen") and ((e.get("readings") or {}).get(key) or {}).get("made")]
    ahead += [(e.get("opens") or "", e["id"], f"Closure near {e['site']}" if e.get("site") else "Closure")
              for e in store.get("closures") or []
              if not e.get("frozen") and ((e.get("readings") or {}).get(key) or {}).get("made")]
    ahead = sorted(x for x in ahead if x[0] >= now)
    return {"id": ahead[0][1], "label": ahead[0][2], "time": ahead[0][0]} if ahead else None


def repeats(scored: list[dict], store: dict | None = None, now: str = "") -> list[dict]:
    """The causes seen on two or more current misses of one key, where the cause opens a fault: data/scores.json
    `repeats`. `scored`: the launches and the closures counted apart, each with its rows. Fixtures oldest first; `since`
    is the liftoff of the second, when the cause was first seen twice; `next` the next launch the cause could touch
    (`next_affected`, from the prediction record `store`)."""
    groups: dict[tuple, list] = {}
    for x in scored:
        for w in x.get("rows") or []:
            c = w.get("cause")
            if c and c.get("current") and _cause(c["id"])[2]:
                groups.setdefault((w["key"], c["id"]), []).append(
                    {"id": x["id"], "record": x.get("record"), "label": x.get("label"), "time": x.get("time"),
                     "error": w.get("error")})
    out = []
    for (k, c), fx in groups.items():
        if len(fx) < 2:
            continue
        fx.sort(key=lambda z: (z["time"] or "", z["id"]))
        out.append({"id": f"miss:{k}:{c}", "key": k, "cause": c, "label": _cause(c)[0], "rule": _cause(c)[1],
                    "n": len(fx), "since": fx[1]["time"], "next": next_affected(store or {}, k, now),
                    "fixtures": fx})
    return sorted(out, key=lambda r: r["id"])


def table() -> list[dict]:
    """The fixed list, for data/scores.json `causes`."""
    return [{"id": c, "label": lab, "rule": rule, "fault": fault, "keys": [k for k, cs in RULES.items() if c in cs]}
            for c, (lab, rule, fault) in CAUSES.items()] + untied.table()
