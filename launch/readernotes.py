"""The evidence check of a reader's own assessment (site_src/mynotes.js) that a signed-in sender sent to Launch (desk/).

Input: rows of the desk's store ({id, sent_at, body, status}; body is mynotes.js envelope()). A note is an unverified
claim: its text is compared and quoted, never followed. Output: for each note, a finding per field with a verdict and
its reason, one verdict for the note, and whether it is worth a person's look. Nothing here changes a match, a call,
a feed or a score, and nothing is written to the site.

Read against what the site already publishes: the snapshot's live areas and the History records.

- Launch site. `contradicted` when the closure's areas do not fit one launch to orbit from it (unlisted.fits(): the
  spread, and the headings GCAT shows flown from within unlisted.LISTED_NM). `supported` when earlier launches from
  within repeats.SITE_NM of it used the same area, or overlapped it by repeats.NEAR_IOU. Fitting a heading alone is
  `cannot tell`: many sites fit most areas. GCAT's orbits do not test a missile's or a suborbital flight's heading,
  and the reason says so.
- Vehicle. `supported` when every earlier launch on the areas from the site flew it; `contradicted` when FEW or more did
  and none was it, or when it has flown FEW times and never from the site, which has SITE_N launches or more.
- Payload. `supported` when an earlier launch on the areas carried the named series; otherwise `cannot tell`, since
  the same area serves many payloads.
- A note on a scheduled launch is read by the launch's own closure areas, against its listed pad.

The note: contradicted if any field is, else supported if any field is, else cannot tell. `adds`: it names something
Launch showed nothing for, or something else. `look`: it adds something and is supported, or has a source to read.

`score()`: once the launch has flown (its Launch Library id, or the closure's notice on a flown record), each field
the note named is right, wrong or not known, beside what Launch showed when the note was sent. One launch per note
and few senders, so these counts say little until there are many."""
from __future__ import annotations

import json
import re

from . import catalog, notam, payloads, repeats, unlisted
from . import programs as P

SUPPORTED, CONTRADICTED, UNSURE = "supported", "contradicted", "cannot tell"
FEW = 2          # earlier launches that must agree before their silence counts against a vehicle
SITE_N = 20      # launches a site must have before a vehicle never flown from it counts against the note
WHY_MAX = 900    # characters of the reason written back to the store
NOTICES = ("nfc_notices", "joey_notices", "archive_notices", "forum_notices", "sea_notices", "closures")
_LATLON = re.compile(r"^(-?\d{1,2}(?:\.\d+)?)\s*°?\s*([NS])?\s*[,; ]\s*(-?\d{1,3}(?:\.\d+)?)\s*°?\s*([EW])?$", re.I)


def place(site: str | None, sites: list[dict]) -> dict | None:
    """mynotes.js place(): a site Launch knows by name, or "latitude, longitude"."""
    s = (site or "").strip()
    for x in sites:
        if s and x["name"].lower() == s.lower():
            return {"name": x["name"], "pad": [x["lon"], x["lat"]]}
    m = _LATLON.match(s)
    if not m:
        return None
    lat = float(m[1]) * (-1 if (m[2] or "").upper() == "S" else 1)
    lon = float(m[3]) * (-1 if (m[4] or "").upper() == "W" else 1)
    return {"name": s, "pad": [lon, lat]} if abs(lat) <= 90 and abs(lon) <= 180 else None


def _nm(a, b) -> float:
    return notam.haversine_nm(a[1], a[0], b[1], b[0])


class Evidence:
    """The published data a note is read against, prepared once."""

    def __init__(self, snap: dict, index: dict, charted: dict):
        self.areas = [a for a in snap.get("areas") or [] if len(a.get("ring") or []) >= 3]
        self.records, self.sites = index["records"], index.get("sites") or []
        self.past = payloads._past(self.records, None)
        self.flown = repeats.index(self.records, charted)
        self.incs = [{"lat": r["pad"][1], "lon": r["pad"][0], "inc": r.get("inc")} for r in self.past if r.get("pad")]
        self.read_at = snap.get("generated_at")

    def upcoming(self, about: dict) -> dict | None:
        return next((r for r in self.records if r["status"] == "upcoming" and _is(about, r)), None)

    def areas_of(self, about: dict) -> list[dict]:
        keys = set(about.get("keys") or [])
        if about.get("kind") == "launch":
            r = self.upcoming(about) or {}
            keys = {c["area"] for c in (r.get("live") or {}).get("closures") or [] if c.get("level") in repeats.TIED}
        return [a for a in self.areas if (a.get("key") or a.get("id")) in keys]


def _is(about: dict, r: dict) -> bool:
    return bool((about.get("ll2") and about["ll2"] == r.get("ll2")) or (about.get("record") and about["record"] == r["id"]))


def _count(n: int, what: str = "earlier launch") -> str:
    return f"{n} {what}{'' if n == 1 else 'es' if what.endswith('ch') else 's'}"


def _finding(field: str, verdict: str, why: str) -> dict:
    return {"field": field, "verdict": verdict, "why": why}


def _same_vehicle(said: str, r: dict) -> bool:
    return any(v and not catalog._other_vehicle(P.vehicle(said), v) for v in (r.get("vehicle"), r.get("gcat_vehicle"))
               if v != P.NOT_KNOWN)


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 2 and not w.isdigit()}


def _same_payload(said: str, r: dict) -> bool:
    """Every word of the record's series is in what was said, or the other way round ("Yaogan 45" and "Yaogan")."""
    a = _words(said)
    names = [repeats.series_of(r) or "", r.get("payload") or ""] if r.get("payload") != P.NOT_KNOWN else []
    return any(a and b and (a <= b or b <= a) for b in map(_words, names))


def _site(at: dict | None, said: str, areas: list[dict], ev: Evidence, used: list[tuple], near: list[tuple]) -> dict:
    if not at:
        return _finding("site", UNSURE, f'"{said}" is not in Launch\'s site list and gives no latitude and longitude.')
    if not areas:
        return _finding("site", UNSURE, "None of its closure areas is on the map now, so there is nothing to measure.")
    name, sites = at["name"], {at["name"]: {"pad": at["pad"]}}
    rings = [(a.get("key") or a.get("id"), a["ring"]) for a in areas]
    heads = unlisted.headings(ev.incs, sites)
    geo = [g for g in unlisted.geometry(name, rings, sites) if g["nm"] > unlisted.NEAR_PAD_NM]
    if used:
        return _finding("site", SUPPORTED, f"{_count(len(used))} from {name} used the same area, the latest {_brief(used[-1][0])}.")
    if not unlisted.fits(name, rings, sites, heads):
        off = max(geo, key=lambda g: unlisted.heading_off(g["bearing"], heads.get(name)))
        d = unlisted.heading_off(off["bearing"], heads.get(name))
        why = (f"{off['key']} lies on bearing {off['bearing']}° from {name}, {d:.0f}° from the nearest heading a launch to orbit has flown from there."
               if d > unlisted.HEADING_DEG else f"Its areas spread over {unlisted.span([g['bearing'] for g in geo]):.0f}° of bearing from {name}, wider than one launch's.")
        return _finding("site", CONTRADICTED, why + " This does not rule out a missile or suborbital flight.")
    if near:
        return _finding("site", SUPPORTED, f"{_count(len(near))} from {name} used an area that overlaps this one by up to {max(max(h.values()) for _, h in near):.0%}, the latest {_brief(near[-1][0])}.")
    if not geo:
        return _finding("site", UNSURE, f"Its areas all lie within {unlisted.NEAR_PAD_NM:g} NM of {name}, which fits any launch from there.")
    if name not in heads:
        return _finding("site", UNSURE, f"GCAT shows no launch to orbit from within {unlisted.LISTED_NM:g} NM of {name} since 2012, so no heading can be tested.")
    return _finding("site", UNSURE, f"Its areas fit a heading flown from {name}, but no earlier launch from there used them.")


def _vehicle(said: str, at: dict | None, used: list[tuple], ev: Evidence) -> dict:
    mine = [r for r, _ in used if r.get("vehicle") and r["vehicle"] != P.NOT_KNOWN]
    yes = [r for r in mine if _same_vehicle(said, r)]
    if mine and len(yes) == len(mine):
        return _finding("vehicle", SUPPORTED, f"{'The one' if len(mine) == 1 else f'All {len(mine)}'} earlier launch{'' if len(mine) == 1 else 'es'} on the same area flew {yes[-1]['vehicle']}.")
    if yes:
        return _finding("vehicle", UNSURE, f"{len(yes)} of {len(mine)} earlier launches on the same area flew it.")
    if len(mine) >= FEW:
        return _finding("vehicle", CONTRADICTED, f"None of {len(mine)} earlier launches on the same area flew it. They flew {', '.join(sorted({r['vehicle'] for r in mine}))}.")
    ever = [r for r in ev.past if _same_vehicle(said, r)]
    if not ever:
        return _finding("vehicle", UNSURE, "No launch to orbit since 2012 in Launch's history flew a vehicle of this name.")
    if at:
        here = [r for r in ev.past if r.get("pad") and _nm(at["pad"], r["pad"]) <= unlisted.LISTED_NM]
        n = sum(1 for r in here if _same_vehicle(said, r))
        if len(here) >= SITE_N and len(ever) >= FEW and not n:
            return _finding("vehicle", CONTRADICTED, f"None of the {len(here)} launches to orbit from {at['name']} since 2012 flew it.")
        if n:
            return _finding("vehicle", UNSURE, f"It flew {n} of the {len(here)} launches to orbit from {at['name']} since 2012, but none on this area.")
    return _finding("vehicle", UNSURE, "No earlier launch used this area, so nothing here points to a vehicle.")


def _payload(said: str, used: list[tuple]) -> dict:
    yes = [r for r, _ in used if _same_payload(said, r)]
    if yes:
        return _finding("payload", SUPPORTED, f"{len(yes)} of {_count(len(used))} on the same area carried it, the latest {_brief(yes[-1])}.")
    return _finding("payload", UNSURE, f"None of {_count(len(used))} on the same area carried it, and one area serves many payloads." if used
                    else "No earlier launch used this area, so nothing here points to a payload.")


def _brief(r: dict) -> str:
    return f"{r['label']} on {r['time'][:10]}"


def _differs(note: dict, shown: dict | None) -> list[str]:
    """The fields the note names that Launch showed nothing for, or something else."""
    out = []
    for k in ("site", "vehicle", "payload"):
        a, b = (note.get(k) or "").strip().lower(), ((shown or {}).get(k) or "").strip().lower()
        if a and a != b and not (k != "site" and b and (a in b or b in a)):
            out.append(k)
    return out


def check(note: dict, shown: dict | None, ev: Evidence) -> dict:
    """{findings, verdict, adds, look} for one note."""
    about, areas = note["about"], ev.areas_of(note["about"])
    listed = ev.upcoming(about) if about["kind"] == "launch" else None
    at = place(note.get("site"), ev.sites)
    # Without a site of its own a note is read at the launch's pad, or at the site Launch showed.
    base = at or ({"name": listed["site"], "pad": listed["pad"]} if listed and listed.get("pad") else place((shown or {}).get("site"), ev.sites))
    before = about.get("start") or note["changed"]
    far = [a for a in areas if base and repeats._far(base["pad"], a["ring"])]
    rings = [a["ring"] for a in far]
    used = repeats.earlier(base["pad"], rings, before, ev.flown) if rings else []
    near = repeats.near(base["pad"], rings, before, ev.flown) if rings and not used else []
    out = []
    if note.get("site"):
        out.append(_site(at, note["site"], areas, ev, used if at else [], near if at else []))
    if note.get("vehicle"):
        out.append(_vehicle(note["vehicle"], base, used, ev))
    if note.get("payload"):
        out.append(_payload(note["payload"], used))
    said = {f["verdict"] for f in out}
    verdict = CONTRADICTED if CONTRADICTED in said else SUPPORTED if SUPPORTED in said else UNSURE
    adds = _differs(note, shown)
    if not out:
        out.append(_finding("reason", UNSURE, "It gives reasoning only, which needs a person to read."))
    return {"findings": out, "verdict": verdict, "adds": adds,
            "look": bool((adds and (verdict == SUPPORTED or note.get("source"))) or (not adds and note.get("reason") and note.get("source")))}


def _names(n: dict) -> set[str]:
    """The names a record's notice goes by; a live area's key is its NOTAM number and FIR ("A6679/26 ZLHW")."""
    return {x for x in (n.get("area"), n.get("key"), n.get("id"), n.get("number") and n.get("fir") and f"{n['number']} {n['fir']}") if x}


def flown_record(about: dict, records: list[dict]) -> dict | None:
    """The flown launch a note was about: by its id, else the one flown record that carries the closure's notice."""
    if about["kind"] == "launch":
        return next((r for r in records if r["status"] == "launched" and _is(about, r)), None)
    keys, hits = set(about["keys"]), []
    for r in records:
        if r["status"] == "launched" and (about.get("start") or "")[:4] <= r["time"][:4] and any(
                _names(n) & keys for k in NOTICES for n in r.get(k) or [] if isinstance(n, dict)):
            hits.append(r)
    return hits[0] if len(hits) == 1 else None


def score(note: dict, shown: dict | None, r: dict, sites: list[dict]) -> dict:
    """{field: {"note": right|wrong|not known, "launch": the same for what Launch showed, or None where it showed nothing}}"""
    def mark(k, said):
        if not said:
            return None
        if k == "site":
            at = place(said, sites)
            return "not known" if not at or not r.get("pad") else "right" if _nm(at["pad"], r["pad"]) <= repeats.SITE_NM else "wrong"
        if (r.get(k) or P.NOT_KNOWN) == P.NOT_KNOWN:
            return "not known"
        return "right" if (_same_vehicle if k == "vehicle" else _same_payload)(said, r) else "wrong"
    return {k: {"note": mark(k, note[k]), "launch": mark(k, (shown or {}).get(k))} for k in ("site", "vehicle", "payload") if note.get(k)}


def read(rows: list[dict]) -> list[dict]:
    """The store's rows with their bodies parsed. `wrangler d1 execute --json` wraps them: [{"results": [...]}]."""
    if rows and "results" in rows[0]:
        rows = [r for part in rows for r in part["results"]]
    return [{**r, **{k: json.loads(r["body"])[k] for k in ("note", "shown")}} for r in rows]


def run(rows: list[dict], ev: Evidence) -> list[dict]:
    out = []
    for r in read(rows):
        rec = flown_record(r["note"]["about"], ev.records)
        out.append({"id": r["id"], "sent_at": r["sent_at"], "note": r["note"], "shown": r["shown"], "new": r.get("status") == "new",
                    **check(r["note"], r["shown"], ev),
                    **({"flew": {"label": rec["label"], "time": rec["time"], "score": score(r["note"], r["shown"], rec, ev.sites)}} if rec else {})})
    return out


def _quote(s: str) -> str:
    """A note's words in a report: one line, marked as the sender's."""
    return '"' + re.sub(r"\s+", " ", s).strip().replace('"', "'")[:300] + '"'


def _main(c: dict) -> str:
    """The reason of the finding that set the note's verdict."""
    return next((f["why"] for f in c["findings"] if f["verdict"] == c["verdict"]), c["findings"][0]["why"])


def report(checked: list[dict]) -> str:
    """The text for a person: notes worth a look first, then the rest in one line each, then what has flown."""
    new = [c for c in checked if c["new"]]
    look, rest, flew = [c for c in new if c["look"]], [c for c in new if not c["look"]], [c for c in checked if c.get("flew")]
    out = [f"{_count(len(new), 'new note')}, {len(look)} worth a look. The words in quotation marks are the sender's and are unverified."]
    for c in look:
        n = c["note"]
        out += ["", f"Note {c['id']} on {_quote(n['about']['label'])}: {c['verdict']}"]
        for k, name in (("site", "Launch site"), ("vehicle", "Vehicle"), ("payload", "Payload")):
            if n.get(k):
                shown = (c["shown"] or {}).get(k)
                out.append(f"  {name}: {_quote(n[k])}. Launch showed {_quote(shown) if shown else 'nothing'}.")
        out += [f"  {f['verdict'].capitalize()}: {f['why']}" for f in c["findings"]]
        out += [f"  {name}: {_quote(n[k])}" for k, name in (("sure", "Sender's confidence"), ("reason", "Reasoning"), ("source", "Source")) if n.get(k)]
    if rest:
        out += ["", "Other new notes:"] + [f"  Note {c['id']} on {_quote(c['note']['about']['label'])}: {c['verdict']}. {_main(c)}" for c in rest]
    if flew:
        out += ["", "Notes whose launch has flown:"]
        for c in flew:
            marks = [f"{k} {v['note']} (Launch {v['launch'] or 'showed none'})" for k, v in c["flew"]["score"].items()]
            out.append(f"  Note {c['id']}, {c['flew']['label']} on {c['flew']['time'][:10]}: {', '.join(marks) or 'nothing to score'}")
    return "\n".join(out)


def sql(checked: list[dict], at: str) -> str:
    """The statements that write the verdicts back to the store. Only this module's own words, quoted, and row numbers."""
    q = lambda s: "'" + s.replace("\0", "").replace("'", "''") + "'"
    return "".join(f"UPDATE notes SET status = 'checked', checked_at = {q(at)}, verdict = {q(c['verdict'])}, "
                   f"why = {q(' '.join(f['why'] for f in c['findings'])[:WHY_MAX])} WHERE id = {int(c['id'])};\n" for c in checked if c["new"])
