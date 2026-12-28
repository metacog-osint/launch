/* The Live map's selection and its right-click menu (mapmenu.js draws them): pure functions, no DOM, run in Node by
   tests/test_mapctx.py.

   Selection: relatedKeys() gives the map keys to highlight for a picked item, the item's own (`main`) and those
   tied to it (`tied`): a launch's closure areas on its path or at its pad, a closure's launches.

   The menu reads History's data (data/launches.json records and data/history.json charted events) as the History
   tab draws it (hmap.js):
   - closuresAt(): past closure areas whose shape holds a point, newest first, each with the launch it went with
     (none for a notice set no launch joined);
   - similarPaths(): past launches from the same or a nearby pad whose estimated path heads the same way as a given
     line, compared by the bearing from the pad to the point DEFAULT_AT_NM along each line, so a dog-leg is read by
     where it goes, not by its last leg;
   - siteRecords() / siteChoices() / siteHref(): one launch site's launches and notice sets, narrowed by vehicle,
     payload series (History's "Programme") and dates, and the History address of the same view. */
import { bearing, distNm } from "./traj.js";

export const PAD_NM = 50;          // "the same or a nearby pad": within this of the query line's start
export const AZ_TOL = 8;           // headings within this many degrees are similar
export const DEFAULT_AT_NM = 300;  // where along a line its heading is read

const rad = (d) => (d * Math.PI) / 180;
const wrap = (d) => ((((d + 180) % 360) + 360) % 360) - 180;   // -180..180

/* Is [lon, lat] inside the ring ([[lon, lat], ...])? The ring's longitudes are made continuous along it (each
   within 180 degrees of the last), and the point is moved by whole turns to the ring's middle, so a ring across the
   antimeridian (or drawn with longitudes past 180) is read the right way round. Even-odd rule. */
export function inRing(pt, ring) {
  if (!Array.isArray(ring) || ring.length < 3) return false;
  const xs = [], ys = ring.map((c) => c[1]);
  ring.forEach((c, i) => xs.push(i ? xs[i - 1] + wrap(c[0] - ring[i - 1][0]) : c[0]));
  const lo = Math.min(...xs), hi = Math.max(...xs), mid = (lo + hi) / 2, py = pt[1];
  const px = mid + wrap(pt[0] - mid);
  if (py < Math.min(...ys) || py > Math.max(...ys) || px < lo || px > hi) return false;
  let inside = false;
  for (let i = 0, j = xs.length - 1; i < xs.length; j = i++) {
    if ((ys[i] > py) !== (ys[j] > py) && px < ((xs[j] - xs[i]) * (py - ys[i])) / (ys[j] - ys[i]) + xs[i]) inside = !inside;
  }
  return inside;
}

/* Every notice area on a record, as History draws them (hmap.js): charted events' areas, stored live closures,
   NotamForChina, Joey0609/notams, forum, sea and coastal, archived FAA TFRs and NGA warnings, reviewed published
   notices and notices saved in this browser. Each: { ring, src, label, start }. */
export const SOURCE_NAMES = {
  chart: "Launch's charted notices", closures: "Live closure, stored", nfc_notices: "NotamForChina",
  joey_notices: "Joey0609/notams", forum_notices: "NASASpaceflight forum", sea_notices: "Sea or coastal warning",
  archive_notices: "Internet Archive copy", published_notices: "Published notice", saved_notices: "Saved in this browser",
};
const firstStart = (n) => n.start || (Array.isArray(n.window) ? n.window[0] : null) || ((n.windows || [])[0] || [])[0] || null;
const ok = (x) => Array.isArray(x) && x.length >= 3;
export function noticeRings(r, events) {
  const out = [], seen = new Set();
  const add = (ring, src, label, start) => {
    if (!ok(ring)) return;
    const k = `${label}|${ring[0][0]},${ring[0][1]}|${ring.length}`;
    if (seen.has(k)) return;
    seen.add(k);
    out.push({ ring, src, label: label || "", start: start || r.time || null });
  };
  (events || []).forEach((e) => (e.areas || []).forEach((a) => {
    const n = (e.notams || []).find((x) => x.number === a.notam);
    add(a.ring, "chart", a.notam || e.label, (n && n.start) || e.time);
  }));
  (r.closures || []).forEach((c) => add(c.ring, "closures", c.area, firstStart(c)));
  (r.nfc_notices || []).forEach((n) => add(n.ring, "nfc_notices", n.number || n.label || n.fir, firstStart(n)));
  (r.published_notices || []).forEach((n) => add(n.ring, "published_notices", n.number, firstStart(n)));
  ["joey_notices", "forum_notices", "sea_notices", "archive_notices", "saved_notices"].forEach((k) =>
    (r[k] || []).forEach((n) => (n.rings || []).forEach((g) => add(g, k, n.number || n.id, firstStart(n)))));
  return out;
}

/* Past closure areas (records not "upcoming") whose shape holds pt, newest first. `eventsOf(r)` gives a record's
   charted events. */
export function closuresAt(pt, records, eventsOf = () => []) {
  const hits = [];
  (records || []).forEach((r) => {
    if (r.status === "upcoming") return;
    noticeRings(r, eventsOf(r)).forEach((n) => { if (inRing(pt, n.ring)) hits.push({ ...n, r }); });
  });
  return hits.sort((a, b) => ((b.start || "") < (a.start || "") ? -1 : (b.start || "") > (a.start || "") ? 1 : 0));
}

/* Distance in NM from pt to a polyline, on a local flat projection around pt (good to a few per cent within a few
   hundred miles, which is all a pick needs). */
export function lineNm(pt, line) {
  const k = Math.cos(rad(pt[1]));
  const xy = (c) => [wrap(c[0] - pt[0]) * 60 * k, (c[1] - pt[1]) * 60];
  let best = Infinity;
  for (let i = 0; i < line.length; i++) {
    const a = xy(line[i]);
    if (i === line.length - 1) { best = Math.min(best, Math.hypot(a[0], a[1])); break; }
    const b = xy(line[i + 1]), dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy;
    const t = L ? Math.max(0, Math.min(1, -(a[0] * dx + a[1] * dy) / L)) : 0;
    best = Math.min(best, Math.hypot(a[0] + t * dx, a[1] + t * dy));
  }
  return best;
}

/* The nearest of `items` ([{ key, line }]) to pt: { key, nm }, or null when there is none. */
export function nearestLine(pt, items) {
  let best = null;
  (items || []).forEach((x) => {
    if (!Array.isArray(x.line) || !x.line.length) return;
    const d = lineNm(pt, x.line);
    if (!best || d < best.nm) best = { key: x.key, nm: d };
  });
  return best;
}

/* The bearing from a line's first point to the point `nm` along it (its last point when the line is shorter). */
export function pathHeading(line, nm = DEFAULT_AT_NM) {
  if (!Array.isArray(line) || line.length < 2) return null;
  let done = 0;
  for (let i = 1; i < line.length; i++) {
    const step = distNm(line[i - 1], line[i]);
    if (done + step >= nm) {
      const t = step ? (nm - done) / step : 0;
      const p = [line[i - 1][0] + t * wrap(line[i][0] - line[i - 1][0]), line[i - 1][1] + t * (line[i][1] - line[i - 1][1])];
      return bearing(line[0], p);
    }
    done += step;
  }
  return bearing(line[0], line[line.length - 1]);
}
export const lineLength = (line) => line.slice(1).reduce((s, c, i) => s + distNm(line[i], c), 0);
const azDiff = (a, b) => Math.abs(wrap(a - b));

/* Past launches whose path heads like `line` from within padNm of its start. `lineOf(r)` gives a record's path
   line (estimatedLine of its pad and path), or null. Both lines are read at the same distance out (DEFAULT_AT_NM,
   or the shorter line's length). Rows: { r, heading, diff, padNm }, closest heading first, then newest. */
export function similarPaths(line, records, lineOf, { padNm = PAD_NM, tol = AZ_TOL, atNm = DEFAULT_AT_NM, skip = null } = {}) {
  if (!Array.isArray(line) || line.length < 2) return { heading: null, at: 0, rows: [] };
  const at = Math.min(atNm, lineLength(line)), heading = pathHeading(line, at), pad = line[0], rows = [];
  (records || []).forEach((r) => {
    if (r.status !== "launched" || !Array.isArray(r.pad) || (skip && r.id === skip)) return;
    const d = distNm(pad, r.pad);
    if (d > padNm) return;
    const l = lineOf(r);
    if (!l || l.length < 2) return;
    const h = pathHeading(l, Math.min(at, lineLength(l)));
    if (h === null || azDiff(h, heading) > tol) return;
    rows.push({ r, heading: h, diff: azDiff(h, heading), padNm: d });
  });
  rows.sort((a, b) => Math.round(a.diff) - Math.round(b.diff) || ((b.r.time || "") < (a.r.time || "") ? -1 : 1));
  return { heading, at, rows };
}

/* The nearest launch site ({ name, lon, lat }) to pt within maxNm, or null. */
export function nearestSite(pt, sites, maxNm) {
  let best = null;
  (sites || []).forEach((s) => {
    const d = distNm(pt, [s.lon, s.lat]);
    if (d <= maxNm && (!best || d < best.nm)) best = { site: s, nm: d };
  });
  return best;
}

/* One site's past launches and notice sets, narrowed by vehicle, payload series and a day range (YYYY-MM-DD, either
   end open; `dayOf(iso)` gives a record's day, by default in UTC). Newest first. drawable() says which have a path
   or a notice area to draw (a missile test often has neither). */
const utcDay = (iso) => (iso ? iso.slice(0, 10) : "");
export const drawable = (r, eventsOf = () => []) => !!(r.path && r.path.az != null && r.path.nm) || noticeRings(r, eventsOf(r)).length > 0;
export function siteRecords(records, site, { veh = "", prog = "", from = "", to = "" } = {}, dayOf = utcDay) {
  return (records || []).filter((r) => {
    if (r.site !== site || r.status === "upcoming") return false;
    if (veh && r.vehicle !== veh) return false;
    if (prog && !(r.programmes || []).includes(prog)) return false;
    const day = dayOf(r.time);
    if ((from || to) && !day) return false;
    if (from && day < from) return false;
    return !(to && day > to);
  }).sort((a, b) => ((b.time || "") < (a.time || "") ? -1 : 1));
}

/* The vehicles and payload series flown from a site, with how many records each: [[name, n], ...], most first. */
export function siteChoices(records, site) {
  const veh = new Map(), prog = new Map();
  (records || []).forEach((r) => {
    if (r.site !== site || r.status === "upcoming") return;
    if (r.vehicle) veh.set(r.vehicle, (veh.get(r.vehicle) || 0) + 1);
    (r.programmes || []).forEach((p) => prog.set(p, (prog.get(p) || 0) + 1));
  });
  const order = (m) => [...m.entries()].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
  return { veh: order(veh), prog: order(prog) };
}

/* The History tab's address for the same view: its own site, vehicle, programme and date filters (history.js
   readHash), launches and notice sets. No dates is "any date" (from=). */
export function siteHref(site, { veh = "", prog = "", from = "", to = "" } = {}) {
  const p = new URLSearchParams({ st: "launched|notice", site });
  if (veh) p.set("veh", veh);
  if (prog) p.set("prog", prog);
  p.set("from", from || "");
  if (to) p.set("to", to);
  return "#history?" + p.toString();
}

/* The map keys to highlight for a picked entry of app.js byKey: { main, tied }. `areaKey(i)` gives the key of live
   area i; a pad's key is pad:<Launch Library 2 id>; markers drawn as one (a "stack") are highlighted when any of
   their keys is, and picking one highlights what each of its markers would. */
export function relatedKeys(key, byKey, areaKey) {
  const x = byKey.get(key);
  if (!x) return { main: [], tied: [] };
  const main = new Set([key]), tied = new Set();
  const launch = (r, into) => {
    if (!r) return;
    into.add("path:" + r.id);
    if (r.ll2) into.add("pad:" + r.ll2);
  };
  if (x.kind === "launch" || x.kind === "pad") {
    if (x.r) {
      launch(x.r, main);
      ((x.r.live || {}).closures || []).filter((c) => c.role === "path" || c.role === "pad").forEach((c) => { const k = areaKey(c.i); if (k) tied.add(k); });
    }
  } else if (x.kind === "unlisted") {   // a closure with no listed launch: its estimated path and its own areas
    (x.areas || []).forEach((i) => { const k = areaKey(i); if (k) tied.add(k); });
  } else if (x.kind === "live") {
    (x.launches || []).forEach((r) => launch(r, tied));
  } else if (x.kind === "stack") {   // markers drawn as one: each one's own keys and ties
    (x.keys || []).forEach((k) => {
      const y = byKey.get(k);
      if (!y || y.kind === "stack") { main.add(k); return; }
      const s = relatedKeys(k, byKey, areaKey);
      s.main.forEach((m) => main.add(m)); s.tied.forEach((t) => tied.add(t));
    });
  }
  byKey.forEach((y, k) => {
    if (y.kind !== "stack") return;
    if ((y.keys || []).some((s) => main.has(s))) main.add(k);
    else if ((y.keys || []).some((s) => tied.has(s))) tied.add(k);
  });
  main.forEach((k) => tied.delete(k));
  return { main: [...main], tied: [...tied] };
}
