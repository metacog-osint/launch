/* "New since your last visit" (21 Dec 2026): which live closures and scheduled launches were not in the list the viewer
   saw last time. The list of ids from the last visit is kept in this browser only (localStorage "launch.seen"); nothing
   is sent anywhere. Pure but for the storages handed in: tests/test_fresh.py runs it in Node.

   A visit is a browser tab's session: the baseline is read once, kept in sessionStorage so a reload still marks the
   same items, and the saved list is then replaced by what this visit saw. A first visit has no baseline, so nothing is
   marked (everything would be new). Closures are told apart by their id (NOTAM number and FIR, TFR number, or the
   navigational warning's key), launches by Launch Library 2's id. */

export const KEY = "launch.seen";
const SESSION = "launch.seen.base";
const VERSION = 1;
const MAX = 3000;   // ids kept: a few hundred are live at once; the cap keeps the stored text small

const store = (s, which) => { try { return s || globalThis[which] || null; } catch { return null; } };

export const areaId = (a) => (a && (a.id || a.key || a.cordon_id)) || "";
export const launchId = (r) => (r && (r.ll2 || r.id)) || "";

/* The ids a snapshot holds: { areas: [..], launches: [..] }, in a stable order, with empty ids left out. */
export function idsOf(areas, launches) {
  const u = (xs) => [...new Set(xs.filter(Boolean))].sort().slice(0, MAX);
  return { areas: u((areas || []).map(areaId)), launches: u((launches || []).map(launchId)) };
}

function read(st, key) {
  try {
    const v = JSON.parse(st.getItem(key) || "null");
    if (!v || v.v !== VERSION || typeof v.at !== "string" || !Array.isArray(v.areas) || !Array.isArray(v.launches)) return null;
    return v;
  } catch { return null; }
}

/* The baseline for this visit: { at, areas: Set, launches: Set }, or null on a first visit or where nothing can be
   stored. `now` is the ISO time of the visit; `cur` is idsOf(...) of what is on the page. The saved list becomes
   `cur` (with `now`) the first time this is called in a session. */
export function baseline(cur, now, local, session) {
  const ls = store(local, "localStorage"), ss = store(session, "sessionStorage");
  if (!ls) return null;
  const thisVisit = ss && read(ss, SESSION);
  const prev = thisVisit || read(ls, KEY);
  if (!thisVisit) {
    try {
      if (ss && prev) ss.setItem(SESSION, JSON.stringify(prev));
      ls.setItem(KEY, JSON.stringify({ v: VERSION, at: now, areas: cur.areas, launches: cur.launches }));
    } catch { /* a full or private store: marks still work for this load */ }
  }
  return prev ? { at: prev.at, areas: new Set(prev.areas), launches: new Set(prev.launches) } : null;
}

/* The ids in `cur` that the baseline did not hold. */
export function newOnes(cur, base) {
  if (!base) return { areas: new Set(), launches: new Set() };
  return { areas: new Set(cur.areas.filter((x) => !base.areas.has(x))), launches: new Set(cur.launches.filter((x) => !base.launches.has(x))) };
}

export function clear(local, session) {
  try { store(local, "localStorage").removeItem(KEY); store(session, "sessionStorage").removeItem(SESSION); return true; } catch { return false; }
}
