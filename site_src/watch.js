/* Watch a launch site or an area of your own (the Live tab's "Watch a site or area" fold). A site has its own Atom
   feed, built with the page (launch/watch.py, data/watch/<slug>.xml; the list is data/watch/index.json). An area of
   your own (a point and a radius) is watched in this browser only: the page has no server and no accounts, so the
   watch and the time you last looked are kept in this browser's storage (localStorage "launch.watch"), and the
   closures are read from the published data/nms-closures.json each time you look. Closures first read by Launch
   since your last look are marked new. Same distance rule as the feeds: an area counts when its outline comes within
   the radius of the point, or holds it. Pure functions apart from load() and store(); tested in Node
   (tests/test_watch_js.py). */
export const KEY = "launch.watch";
export const DAYS = 30, MAX_NM = 1000, DEFAULT_NM = 100;
const EARTH_NM = 6371.0088 / 1.852;
const rad = (d) => (d * Math.PI) / 180;

function hav(lat1, lon1, lat2, lon2) {
  const a = Math.sin(rad(lat2 - lat1) / 2) ** 2 + Math.cos(rad(lat1)) * Math.cos(rad(lat2)) * Math.sin(rad(lon2 - lon1) / 2) ** 2;
  return 2 * EARTH_NM * Math.asin(Math.min(1, Math.sqrt(a)));
}

/* Nautical miles from (lat, lon) to the area `ring` ([[lon, lat], ...]); 0 inside it; null for no area. */
export function ringNm(lat, lon, ring) {
  const pts = (ring || []).filter((p) => p && p.length >= 2 && isFinite(p[0]) && isFinite(p[1]));
  if (pts.length < 3) return null;
  const far = Math.min(...pts.map((p) => hav(lat, lon, p[1], p[0])));
  if (far > 3 * MAX_NM) return far;
  const k = 60 * Math.cos(rad(lat));
  const xy = pts.map((p) => [(((p[0] - lon + 540) % 360) - 180) * k, (p[1] - lat) * 60]);
  let inside = false;
  for (let i = 0, j = xy.length - 1; i < xy.length; j = i++) {
    const [x1, y1] = xy[i], [x2, y2] = xy[j];
    if ((y1 > 0) !== (y2 > 0) && 0 < ((x2 - x1) * (0 - y1)) / (y2 - y1) + x1) inside = !inside;
  }
  if (inside) return 0;
  let best = Infinity;
  for (let i = 0; i < xy.length; i++) {
    const [x1, y1] = xy[i], [x2, y2] = xy[(i + 1) % xy.length];
    const dx = x2 - x1, dy = y2 - y1, L = dx * dx + dy * dy;
    const t = L ? Math.max(0, Math.min(1, -(x1 * dx + y1 * dy) / L)) : 0;
    best = Math.min(best, Math.hypot(x1 + t * dx, y1 + t * dy));
  }
  return best;
}

/* A watch as stored: {lat, lon, nm, name?, seen?}; null when it is not one. */
export function clean(w) {
  if (!w || typeof w !== "object") return null;
  const lat = Number(w.lat), lon = Number(w.lon), nm = Number(w.nm || DEFAULT_NM);
  if (!(Math.abs(lat) <= 90) || !(Math.abs(lon) <= 180) || !(nm > 0 && nm <= MAX_NM)) return null;
  const out = { lat, lon, nm };
  if (typeof w.name === "string" && w.name.length <= 120) out.name = w.name;
  if (typeof w.seen === "string" && !isNaN(Date.parse(w.seen))) out.seen = w.seen;
  return out;
}
export function load(storage) {
  try { return clean(JSON.parse((storage || localStorage).getItem(KEY) || "null")); } catch { return null; }
}
export function store(w, storage) {
  try { (storage || localStorage).setItem(KEY, JSON.stringify(clean(w))); return true; } catch { return false; }
}

/* The closures of data/nms-closures.json that touch watch `w`, first read within DAYS of `now`, newest first:
   {number, fir, first, start, end, nm, cancelled, offLive, isNew}. isNew: first read after w.seen. */
export function matches(doc, w, now) {
  w = clean(w);
  if (!w) return [];
  const t = Date.parse(now || new Date().toISOString()), since = t - DAYS * 864e5;
  const seen = w.seen ? Date.parse(w.seen) : null;
  const out = [];
  for (const n of (doc && doc.notices) || []) {
    const first = Date.parse(n.first_seen);
    if (!n.rings || !n.rings.length || !(first >= since)) continue;
    const ds = n.rings.map((r) => ringNm(w.lat, w.lon, r)).filter((d) => d !== null);
    if (!ds.length || Math.min(...ds) > w.nm) continue;
    out.push({ number: n.number, fir: n.fir, first: n.first_seen, start: n.start, end: n.end, nm: Math.round(Math.min(...ds)),
      cancelled: n.cancelled_by ? n.cancel_issued || true : null, offLive: n.off_live || null,
      isNew: seen !== null && first > seen });
  }
  return out.sort((a, b) => (a.first < b.first ? 1 : a.first > b.first ? -1 : 0));
}

/* The watch after a look at `now`: the same watch, seen at `now`. */
export const looked = (w, now) => clean({ ...w, seen: now });
