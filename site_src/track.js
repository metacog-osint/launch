/* The onward ground track: where a launch's first orbit would carry it past the end of its estimated ascent path.
   Pure functions, no DOM: tests/test_track.py runs them in Node.

   The ascent path (notam.js estimatedLine) is a great circle fixed to the ground. An orbit is not: its plane stays
   put while the Earth turns under it, so the track over the ground bends west of the great circle, and on a flat map
   it draws the familiar wave between the latitudes the inclination reaches. This is a model, drawn to show where the
   orbit most likely goes, not a prediction of any one launch:
   - a circular orbit at one altitude for each orbit class (MODEL below);
   - the orbit starts at the end of the ascent path, on that path's heading there. The heading over the ground is
     turned into the heading in space by adding the Earth's own eastward speed at that latitude;
   - the inclination is GCAT's for the payloads when the record has one, else a live path's reading of its closure
     areas (`path.inc_est`, livepaths.js trackInc), else what that heading gives
     (cos i = cos latitude x sin heading in space). Where the two differ, the track eases from the heading's
     inclination to the payloads' over the first part of the orbit (EASE_DEG), so the line does not kink. Where
     they disagree on the way round (one prograde, the other retrograde, more than REVERSE_DEG apart), easing from one
     to the other would turn the line back on itself, so no track is drawn: Starship Flight 16's estimate of
     18 Dec 2026 ran west on 285.6 deg with an areas' reading of 32.4 deg, and its track doubled back east over
     the United States;
   - a launch bound for a transfer orbit (GTO, MEO, Molniya, deep space) is drawn on its low parking orbit for a
     quarter of a turn only: where it goes after its next burn is not modelled;
   - a suborbital launch has no orbit and gets no track. */

const R_KM = 6371.0088, MU = 398600.4418, W_E = 7.2921159e-5; // km, km^3/s^2, rad/s
const rad = (d) => (d * Math.PI) / 180, deg = (r) => (r * 180) / Math.PI;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

/* Orbit class (data/launches.json `orbit`) -> the circular altitude modelled (km) and how many degrees of the orbit
   are drawn past the ascent path. */
export const MODEL = {
  LEO: { km: 400, arc: 180 },
  "Space station": { km: 400, arc: 180 },
  "SSO / polar": { km: 600, arc: 180 },
  "Not known": { km: 400, arc: 120 },
  MEO: { km: 250, arc: 90, parking: true },
  "GTO / GEO": { km: 250, arc: 90, parking: true },
  "HEO / Molniya": { km: 250, arc: 90, parking: true },
  "Deep space / lunar": { km: 250, arc: 90, parking: true },
};
export const EASE_DEG = 12;
export const REVERSE_DEG = 45; // a heading's inclination and the payloads' this far apart, either side of 90: no track   // the inclination settles on the payloads' over a few times this much of the orbit
export const STEP_DEG = 0.5;  // one point every half degree of the orbit, about 30 NM over the ground
export const FADE = [0.8, 0.62, 0.46, 0.33, 0.22, 0.13]; // the line's opacity, in equal parts from its start

export const modelFor = (orbit) => MODEL[orbit] || null;
export const periodMin = (km) => (2 * Math.PI * Math.sqrt((R_KM + km) ** 3 / MU)) / 60;

function bearing([lon1, lat1], [lon2, lat2]) {
  const p1 = rad(lat1), p2 = rad(lat2), dl = rad(lon2 - lon1);
  return (deg(Math.atan2(Math.sin(dl) * Math.cos(p2), Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl))) + 360) % 360;
}

/* The heading in space of something moving over the ground on `heading` at latitude `lat` in a circular orbit `km`
   up: the ground's own eastward speed is added to its speed over the ground. */
export function spaceHeading(lat, heading, km) {
  const v = Math.sqrt(MU / (R_KM + km)), e = W_E * (R_KM + km) * Math.cos(rad(lat)), b = rad(heading);
  const s = -e * Math.sin(b) + Math.sqrt(Math.max(0, v * v - (e * Math.cos(b)) ** 2));
  return (deg(Math.atan2(s * Math.sin(b) + e, s * Math.cos(b))) + 360) % 360;
}
export const inclinationOf = (lat, headingInSpace) => deg(Math.acos(clamp(Math.cos(rad(lat)) * Math.sin(rad(headingInSpace)), -1, 1)));

/* Points [lon, lat] of the track from `start` ([lon, lat]) on `heading` (degrees over the ground) for `arc` degrees
   of a circular orbit `km` up; `inc` is the payloads' inclination when known. Longitudes run on past 180, as the
   ascent path's do, so the line stays in one piece. Returns { coords, inc (the inclination the track settles on),
   from (`incFrom`, "payloads" by default, when `inc` is given; else "heading") }, or null when the heading and `inc`
   go opposite ways round (REVERSE_DEG). */
export function track(start, heading, { km = 400, arc = 180, inc = null, incFrom = "payloads" } = {}) {
  const [lon0, lat0] = start, north = Math.cos(rad(heading)) >= 0;
  const lo = Math.abs(lat0) + 0.01, hi = 180 - lo;
  const iHead = clamp(inclinationOf(lat0, spaceHeading(lat0, heading, km)), lo, hi);
  const known = typeof inc === "number" && Number.isFinite(inc) && inc > 0 && inc < 180;
  const iEnd = known ? clamp(inc, lo, hi) : iHead;
  if ((iHead - 90) * (iEnd - 90) < 0 && Math.abs(iHead - iEnd) > REVERSE_DEG) return null;
  const n = Math.sqrt(MU / (R_KM + km) ** 3); // orbit's turn rate, rad/s
  const out = [];
  let prev = lon0;
  for (let k = 0, steps = Math.round(arc / STEP_DEG); k <= steps; k++) {
    const th = rad(k * STEP_DEG), i = rad(iEnd + (iHead - iEnd) * Math.exp(-(k * STEP_DEG) / EASE_DEG));
    const a = Math.asin(clamp(Math.sin(rad(lat0)) / Math.sin(i), -1, 1)), u0 = north ? a : Math.PI - a, u = u0 + th;
    const along = (x) => Math.atan2(Math.cos(i) * Math.sin(x), Math.cos(x));
    let lon = lon0 + deg(along(u) - along(u0)) - deg(W_E * (th / n));
    while (lon - prev > 180) lon -= 360;
    while (lon - prev < -180) lon += 360;
    prev = lon;
    out.push([Math.round(lon * 1000) / 1000, Math.round(deg(Math.asin(clamp(Math.sin(i) * Math.sin(u), -1, 1))) * 1000) / 1000]);
  }
  return { coords: out, inc: Math.round(iEnd * 10) / 10, from: known ? incFrom : "heading" };
}

/* The onward track of a record whose ascent path is `line` ([[lon, lat]], from estimatedLine): null for a suborbital
   launch, an orbit class with no model or a line too short to give a heading. `turns` scales how much is drawn (the
   History tab's selected launch gets twice the usual). `incFrom`: where `inc` came from ("payloads", "areas"). */
export function onward(line, { orbit, inc = null, incFrom = "payloads", turns = 1 } = {}) {
  const m = modelFor(orbit || "Not known");
  if (!m || !Array.isArray(line) || line.length < 2) return null;
  const end = line[line.length - 1], before = line[line.length - 2];
  if (end[0] === before[0] && end[1] === before[1]) return null;
  const t = track(end, bearing(before, end), { km: m.km, arc: Math.min(360, m.arc * turns), inc, incFrom });
  if (!t) return null;
  return { ...t, km: m.km, parking: !!m.parking, arc: Math.min(360, m.arc * turns) };
}

/* The track cut into FADE.length parts for drawing, each with its opacity `o`; neighbours share their end point. */
export function fade(coords) {
  const parts = [], n = FADE.length, size = Math.ceil((coords.length - 1) / n);
  for (let k = 0; k < n; k++) {
    const seg = coords.slice(k * size, Math.min(coords.length, (k + 1) * size + 1));
    if (seg.length >= 2) parts.push({ coords: seg, o: FADE[k] });
  }
  return parts;
}

const FROM_WORDS = {
  payloads: "GCAT's figure for the payloads",
  areas: "read from the bearing of its farthest closure area, corrected on past launches from the site",
  heading: "from the path's heading",
};

/* One sentence for a launch's card: what the onward line is. */
export function words(t) {
  if (!t) return "";
  const what = t.parking ? `a ${t.km} km parking orbit, drawn for a quarter of a turn (the transfer orbit after it is not modelled)`
    : `a circular ${t.km} km orbit, about ${Math.round(periodMin(t.km))} minutes a turn`;
  return `Onward ground track, modelled: ${what}, inclined ${t.inc}° (${FROM_WORDS[t.from] || FROM_WORDS.heading}), with the Earth turning under it.`;
}
