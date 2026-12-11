/* Worked examples for the Sources tab ("How the numbers are worked out"): each picks a current row from the page's
   own data (data/snapshot.json, data/launches.json) and fills its arithmetic in. Pure functions, no DOM:
   tests/test_examples.py runs them in Node.

   1. inclination(): a place-matched area's inclination_est. The bearing from the pad to the area stands in for the
      launch azimuth A; a direct ascent from latitude L reaches cos i = cos L x sin A (launch/history.py
      inclination(), traj.js). Then incbias.implied(): the median error of the past launches from the site nearest
      that bearing (inclination_n of them) is taken off. The correction shown is the estimate less the plain reading.
      Then the launch's one reading (launch/catalog.py launch_reading(), the record's live.inclination): its path's
      corrected area readings combined, with a range. A launch that has one is picked first.
   2. expected(): an area's expect (launch/timing.py): the window's opening plus the site's median time from opening
      to launch, with the middle half of the site's launches (q1 to q3).
   3. track(): a time-only area placed by the ground track (live.on_track): the orbit from the launch's farthest
      place-matched area, flown from the pad at NET over a rotating earth, passes within 150 NM of the area at a time
      its window allows.

   Each returns null when the page has no such row; the page then says so. */

export const RAD = Math.PI / 180;

const future = (iso, now) => Date.parse(iso) >= now;

/* Rows soonest first among those still to come, then the latest past ones. */
function soonest(rows, at, now) {
  const t = (r) => Date.parse(at(r));
  const ahead = rows.filter((r) => future(at(r), now)).sort((a, b) => t(a) - t(b));
  const past = rows.filter((r) => !future(at(r), now)).sort((a, b) => t(b) - t(a));
  return ahead.concat(past);
}

export function padOf(records, uuid) {
  const r = (records || []).find((x) => x.ll2 === uuid || x.id === "ll2:" + uuid);
  return r && Array.isArray(r.pad) && r.pad.length >= 2 ? { lon: r.pad[0], lat: r.pad[1], site: r.site || "" } : null;
}

export function plainInclination(lat, az) {
  const c = Math.cos(lat * RAD) * Math.sin(az * RAD);
  return { cosLat: Math.cos(lat * RAD), sinAz: Math.sin(az * RAD), c, inc: Math.acos(Math.max(-1, Math.min(1, c))) / RAD };
}

/* The launch's one inclination reading with its range ({inc, lo, hi, areas}), or null. */
export function oneReading(records, uuid) {
  const r = (records || []).find((x) => x.ll2 === uuid || x.id === "ll2:" + uuid);
  const o = r && r.live && r.live.inclination;
  return o && o.inc != null && o.lo != null && o.hi != null ? { inc: o.inc, lo: o.lo, hi: o.hi, areas: o.areas || 0 } : null;
}

export function inclination(snap, records, now = Date.now()) {
  const rows = ((snap && snap.matches) || []).filter((m) => m.level !== "time" && m.inclination_n > 0
    && m.inclination_est != null && m.azimuth != null && padOf(records, m.launch));
  const withOne = rows.filter((m) => oneReading(records, m.launch));
  const m = soonest(withOne.length ? withOne : rows, (r) => r.net, now)[0];
  if (!m) return null;
  const pad = padOf(records, m.launch), p = plainInclination(pad.lat, m.azimuth);
  const plain = Math.round(p.inc * 10) / 10;
  return { launch: m.launch_name, net: m.net, area: m.area, site: pad.site, lat: pad.lat, az: m.azimuth,
    nm: m.distance_nm, cosLat: p.cosLat, sinAz: p.sinAz, c: p.c, plain, n: m.inclination_n, est: m.inclination_est,
    correction: Math.round((m.inclination_est - plain) * 10) / 10, one: oneReading(records, m.launch) };
}

export function expected(snap, now = Date.now()) {
  const rows = ((snap && snap.areas) || []).filter((a) => a.expect && a.expect.at && !a.off_live
    && (a.windows || []).length);
  const a = soonest(rows, (r) => r.expect.at, now)[0];
  if (!a) return null;
  const e = a.expect, open = a.windows[0].start;
  const plus = (min) => new Date(Date.parse(open) + min * 60000).toISOString().replace(".000Z", "Z");
  return { area: a.id, open, close: a.windows[0].end, site: e.site, nm: e.nm, launches: e.launches,
    median: e.median_min, q1: e.q1_min, q3: e.q3_min, at: e.at, from: plus(e.q1_min), to: plus(e.q3_min) };
}

export function track(snap, records, now = Date.now()) {
  const rows = ((snap && snap.matches) || []).filter((m) => m.track && m.track.t_min != null);
  const m = soonest(rows, (r) => r.net, now)[0];
  if (!m) return null;
  const t = m.track, pad = padOf(records, m.launch);
  const over = new Date(Date.parse(m.net) + t.t_min * 60000).toISOString().replace(".000Z", "Z");
  return { launch: m.launch_name, net: m.net, area: m.area, site: pad ? pad.site : "", inc: t.inc, north: t.north,
    tMin: t.t_min, nm: t.nm, over, window: m.window || [], longWindow: !!m.long_window };
}
