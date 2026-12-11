"""Launch Library 2's dated updates to a launch, as change-log events. No request of its own.

LL2's detailed launch record carries `updates`: short notes its editors add as a launch changes ("Added launch per
NOTAMs", "Rescheduled for July 10 UTC per new NOTAMs", "Scrubbed due to weather"), each with its time and often a
link to where the news came from. They are the nearest thing to a stated reason for a move that any source Launch
reads keeps. Launch already reads them: the schedule request (launch/schedule.py) and the LL2 ledger's pages
(launch/ll2ledger.py) both ask for `mode=detailed`, so keeping them adds no request.

Kept per update: `id` (LL2's), `at` (its `created_on`, UTC), `comment` (cut to COMMENT_MAX characters) and `link`
(its `info_url`). Not kept: the editor's user name and profile picture (a volunteer's handle, a private person's, is
never published). A link to a social-media post can carry a person's handle in its address, so for hosts in SOCIAL
only the host is kept (`via`).

`handed_in()` gives the change log (launch/changelog.py) its events file, data/changelog-events/ll2-updates.json,
written by collect: the upcoming store's updates, the LL2 ledger rows' and the backfill's (launch/retro.py), one event
per LL2 update id, so no update is shown twice.

An update says what LL2's editors wrote and when. It is LL2's reading, credited to The Space Devs, not Launch's.

Standard-library Python only.
"""
from __future__ import annotations

from urllib.parse import urlsplit

COMMENT_MAX = 300
SOCIAL = ("x.com", "twitter.com", "weibo.cn", "weibo.com", "bilibili.com", "t.me", "telegram.me", "bsky.app",
          "reddit.com", "facebook.com", "instagram.com", "threads.net", "mastodon.social", "vk.com", "tiktok.com")


def _host(url: str) -> str:
    try:
        h = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def _social(host: str) -> bool:
    return any(host == s or host.endswith("." + s) for s in SOCIAL)


def clean(u: dict) -> dict | None:
    """One LL2 update as kept: id, at, comment, and link (or `via`, the host only, for a social-media post)."""
    if not isinstance(u, dict) or u.get("id") is None or not u.get("created_on"):
        return None
    out = {"id": u["id"], "at": str(u["created_on"]).replace("+00:00", "Z"),
           "comment": " ".join(str(u.get("comment") or "").split())[:COMMENT_MAX]}
    url = str(u.get("info_url") or "").strip()
    if url.startswith(("http://", "https://")):
        host = _host(url)
        if _social(host):
            out["via"] = host
        elif host:
            out["link"] = url
    return out


def from_raw(r: dict) -> list[dict]:
    """A raw LL2 launch's updates, cleaned, oldest first."""
    got = [c for c in (clean(u) for u in (r.get("updates") or [])) if c]
    return sorted(got, key=lambda u: (u["at"], str(u["id"])))


def merge(kept: list[dict] | None, read: list[dict] | None, seen: str | None) -> list[dict]:
    """A source's kept updates and this read's, by id: an update keeps the time Launch first read it (`seen`);
    an update LL2 dropped is kept (nothing is lost); an edited comment takes the latest wording."""
    by = {str(u["id"]): dict(u) for u in kept or [] if u.get("id") is not None}
    for u in read or []:
        k = str(u.get("id"))
        if k in by:
            by[k].update({x: y for x, y in u.items() if x != "seen"})
        else:
            by[k] = {**u, **({"seen": seen} if seen and "seen" not in u else {})}
    return sorted(by.values(), key=lambda u: (u.get("at") or "", str(u.get("id"))))


def union(*lists: list[dict] | None) -> list[dict]:
    """Copies of one record's updates as one: by id, the earliest `seen` and the latest wording."""
    out: dict = {}
    for ls in lists:
        for u in ls or []:
            k = str(u.get("id"))
            old = out.get(k)
            if old is None:
                out[k] = dict(u)
                continue
            seen = min((s for s in (old.get("seen"), u.get("seen")) if s), default=None)
            old.update({x: y for x, y in u.items() if x != "seen"})
            if seen:
                old["seen"] = seen
    return sorted(out.values(), key=lambda u: (u.get("at") or "", str(u.get("id"))))


def events(store_updates: list[dict] | None = None, ledger_updates: list[dict] | None = None,
           retro_events: list[dict] | None = None) -> list[dict]:
    """`update` events for one launch, from the upcoming store's kept updates (with the time Launch first read each),
    the LL2 ledger row's updates, and the backfill's retro events (launch/retro.py), one event per LL2 update id.

    Event: {"at", "kind": "update", "source": "ll2", "id", "comment", "link" or "via", "seen"?, "retro"?}. `seen` is
    when Launch first read it (store only); `retro` marks one known only from the backfill, read after the fact."""
    live = union(store_updates, ledger_updates)
    ids = {str(u.get("id")) for u in live}
    out = [{"at": u["at"], "kind": "update", "source": "ll2", "id": u["id"], "comment": u.get("comment") or "",
            **{k: u[k] for k in ("link", "via", "seen") if u.get(k)}} for u in live if u.get("at")]
    out += [dict(e) for e in retro_events or [] if e.get("kind") == "update" and str(e.get("id")) not in ids]
    return sorted(out, key=lambda e: (e["at"], str(e.get("id"))))


def handed_in(store: dict | None, ledger: dict | None, retro_doc: dict | None, now: str) -> dict:
    """The change log's events file of LL2 updates: every launch the upcoming store, the LL2 ledger or the backfill
    holds updates for, each event naming its launch by `ll2`."""
    from_store: dict = {}
    for r in (store or {}).get("records") or []:
        lid = (r.get("refs") or {}).get("ll2")
        ups = ((r.get("by_source") or {}).get("ll2") or {}).get("updates")
        if lid and ups:
            from_store[lid] = union(from_store.get(lid), ups)
    from_ledger = {x["id"]: x["updates"] for x in (ledger or {}).get("launches") or []
                   if x.get("id") and x.get("updates")}
    from_retro = {x["ll2"]: x.get("events") or [] for x in (retro_doc or {}).get("launches") or [] if x.get("ll2")}
    events = []
    for lid in sorted(set(from_store) | set(from_ledger) | set(from_retro)):
        events += [{**e, "ll2": lid} for e in events_for(lid, from_store, from_ledger, from_retro)]
    return {"source": "ll2-updates", "generated_at": now,
            "credit": "Launch data: Launch Library 2, The Space Devs (thespacedevs.com)",
            "launches": len({e["ll2"] for e in events}), "n": len(events), "events": events}


def events_for(lid: str, from_store: dict, from_ledger: dict, from_retro: dict) -> list[dict]:
    return events(from_store.get(lid), from_ledger.get(lid), from_retro.get(lid))
