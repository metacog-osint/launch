"""The review digest: running counts of what the after-action reviews found, for a person to read.

From the scored record (data/scores.json, launch/predictions.py) and the change log (data/changelog.json,
launch/changelog.py). Each scored row with a cause (a miss's cause, launch/misscause.py, or the review of a launch
with no notice tied, launch/untied.py) is counted by cause, by site and by the country of the launch site (the change
log's location, its last part). Beside them: the repeats (a cause on two current rows), the pre-launch watch flags
(changelog.watch) by kind, and the change log's own review counts. Nothing here makes a reading or a cause; it only
counts what the record already says.

`digest()` gives the counts as data; `markdown()` a page of them. Standard library only; no request.
"""
from __future__ import annotations

from collections import Counter

UNKNOWN = "not known"


def country(location: str | None) -> str:
    """'Plesetsk Cosmodrome, Russian Federation' -> 'Russian Federation'."""
    return (location or "").rsplit(",", 1)[-1].strip() or UNKNOWN


def _ll2(i: str | None) -> str | None:
    return i.split(":", 1)[1] if i and i.startswith("ll2:") else i


def digest(scores: dict | None, changelogs: list[dict | None], label: dict | None = None) -> dict:
    """{generated_at, method, launches, rows (one a scored row with a cause), by_cause, by_site, by_country,
    by_key, repeats, watch, review_counts}. `label`: cause id -> label (scores' `causes`, used when given)."""
    scores = scores or {}
    labels = label or {c["id"]: c.get("label") for c in scores.get("causes") or [] if c.get("id")}
    where = {}
    watch: Counter = Counter()
    review: Counter = Counter()
    for doc in changelogs:
        for e in (doc or {}).get("launches") or []:
            if e.get("ll2"):
                where[e["ll2"]] = e.get("location")
            for f in e.get("watch") or []:
                watch[f.get("flag") or UNKNOWN] += 1
        for k, n in ((doc or {}).get("review_counts") or {}).items():
            review[k] += n
    rows = []
    for ln in scores.get("launches") or []:
        for r in ln.get("rows") or []:
            c = r.get("cause") or {}
            if not c.get("id"):
                continue
            rows.append({"launch": ln.get("label"), "time": ln.get("time"), "site": ln.get("site") or UNKNOWN,
                         "country": country(where.get(_ll2(ln.get("id")))), "key": r["key"],
                         "verdict": r.get("verdict"), "cause": c["id"], "label": labels.get(c["id"]),
                         "current": bool(c.get("current"))})
    rows.sort(key=lambda r: (r["time"] or "", r["key"]))

    def by(field):
        out: dict = {}
        for r in rows:
            out.setdefault(r[field], Counter())[r["cause"]] += 1
        return {k: dict(v.most_common()) for k, v in sorted(out.items(), key=lambda kv: (-sum(kv[1].values()), kv[0]))}
    return {"generated_at": scores.get("generated_at"), "method": scores.get("method"),
            "launches": len(scores.get("launches") or []), "rows": rows,
            "by_cause": dict(Counter(r["cause"] for r in rows).most_common()), "by_site": by("site"),
            "by_country": by("country"), "by_key": by("key"), "labels": labels,
            "repeats": scores.get("repeats") or [], "watch": dict(watch.most_common()),
            "review_counts": dict(review.most_common())}


def _table(title: str, data: dict) -> list[str]:
    out = [f"### {title}", "", "| | Rows | Causes |", "|---|---|---|"]
    for k, causes in data.items():
        out.append(f"| {k} | {sum(causes.values())} | " + ", ".join(f"`{c}` {n}" for c, n in causes.items()) + " |")
    return out + [""]


def markdown(d: dict) -> str:
    lab = d.get("labels") or {}
    out = ["# Launch review digest", "",
           f"From `data/scores.json` generated {d.get('generated_at')} ({d.get('method')}): {d['launches']} scored "
           f"launches, {len(d['rows'])} rows with a cause.", "", "## By cause", "", "| Cause | Rows | Label |",
           "|---|---|---|"]
    out += [f"| `{c}` | {n} | {lab.get(c) or ''} |" for c, n in d["by_cause"].items()]
    out += ["", "## Running counts", ""]
    out += _table("By site", d["by_site"]) + _table("By country", d["by_country"]) + _table("By reading", d["by_key"])
    out += ["## Repeats (a cause on two current rows)", ""]
    out += [f"- `{r.get('id')}` ({r.get('n')}, since {r.get('since')}): "
            + ", ".join(str(x.get("label")) for x in r.get("fixtures") or []) for r in d["repeats"]] or ["None."]
    out += ["", "## Pre-launch watch flags", ""]
    out += [f"- `{k}`: {n}" for k, n in d["watch"].items()] or ["None."]
    out += ["", "## Change log review counts", ""]
    out += [f"- {k}: {n}" for k, n in d["review_counts"].items()] or ["None."]
    out += ["", "## Rows", "", "| Flown | Launch | Site | Country | Reading | Verdict | Cause | Current |",
            "|---|---|---|---|---|---|---|---|"]
    out += [f"| {r['time']} | {r['launch']} | {r['site']} | {r['country']} | {r['key']} | {r['verdict']} | "
            f"`{r['cause']}` | {'yes' if r['current'] else 'no'} |" for r in d["rows"]]
    return "\n".join(out) + "\n"
