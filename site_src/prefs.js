/* The viewer's own settings, kept in this browser between visits (localStorage "launch.prefs"): the Live map's
   layers and filters and the History tab's filters, each as the query its address carries. Nothing leaves the
   browser; a private window or cleared site data starts fresh. Pure but for the storage handed in:
   tests/test_prefs.py runs it in Node.

   An address that carries a view of its own (a shared link, a bookmark) wins over the saved one, and the saved one
   changes only when the viewer changes a filter. What belongs to one visit is not kept: a single scheduled launch
   (its id lasts days), an hour on the time slider, a search, a selected launch, a compare tray, a "same closures" place and fixed dates. "Any
   date" (an empty from=) is a setting and is kept.

   The map's flat or globe choice (map.js, "launch.projection") and the time settings (tic-time.js) are saved by
   their own code. */

export const KEY = "launch.prefs";
const VERSION = 1;
const LIVE_DROP = ["launch", "q", "at"];
const HIST_DROP = ["sel", "cmp", "near", "q", "to"];

const store = (s) => { try { return s || globalThis.localStorage || null; } catch { return null; } };

export function load(storage) {
  const blank = { live: "", hist: "" };
  try {
    const v = JSON.parse(store(storage).getItem(KEY) || "null");
    if (!v || v.v !== VERSION) return blank;
    return { live: typeof v.live === "string" ? v.live : "", hist: typeof v.hist === "string" ? v.hist : "" };
  } catch { return blank; }
}

function strip(query, drop, keepEmptyFrom) {
  const p = new URLSearchParams(query || "");
  drop.forEach((k) => p.delete(k));
  if (keepEmptyFrom && p.has("from") && p.get("from") !== "") p.delete("from");
  p.sort(); // one spelling for one view, whatever order the address had
  return p.toString().replace(/%2C/g, ",");
}
export const liveQuery = (query) => strip(query, LIVE_DROP, false);
export const historyQuery = (query) => strip(String(query || "").replace(/^#?history\??/, ""), HIST_DROP, true);

/* Save one part ("live" or "hist"). Returns false when the browser will not store it. */
export function save(part, query, storage) {
  try {
    const next = { ...load(storage), [part]: part === "live" ? liveQuery(query) : historyQuery(query), v: VERSION };
    store(storage).setItem(KEY, JSON.stringify(next));
    return true;
  } catch { return false; }
}

export function clear(storage) {
  try { store(storage).removeItem(KEY); return true; } catch { return false; }
}

/* Is anything saved? */
export const any = (storage) => { const v = load(storage); return !!(v.live || v.hist); };
