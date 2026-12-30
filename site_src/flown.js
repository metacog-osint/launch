/* Predicted and flown: a flown launch's predicted path as it was read before liftoff, the ground track of the orbit
   that flew, and the error of each figure. Pure functions, no DOM: tests/test_flown_track.py runs them in Node.

   Everything comes from one launch of data/scores.json (launch/predictions.py score()):
   - the path row's `line`: the pad, the heading, the length and the last turn or far end (`at`) of the path as read.
     Earlier turns are not kept in the record, so a path that bent is drawn through its last turn only;
   - `flown`: the inclination (GCAT's, or the first element set's until GCAT has one), and from the first element
     set the plane's right ascension at liftoff (`node`) and the branch over the pad (north or south);
   - the rows' own errors and verdicts, quoted as they stand: nothing is scored here.
   The flown track is a model, as the onward track is (track.js): a circular orbit at the class's altitude, with the
   Earth turning under it. With a node it is the element set's plane placed at liftoff, where the plane crosses the
   pad's latitude; without one, an orbit of the flown inclination drawn from the pad. */
import { estimatedLine, greatCircle } from "./notam.js";
import * as TK from "./track.js";

const R_KM = 6371.0088, MU = 398600.4418, W_E = 7.2921159e-5, R_NM = 3440.065;
const rad = (d) => (d * Math.PI) / 180, deg = (r) => (r * 180) / Math.PI;
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const num = (v) => typeof v === "number" && Number.isFinite(v);
const wrap = (a) => ((a % 360) + 360) % 360;

/* Greenwich mean sidereal angle (IAU 1982), degrees, at an ISO time: launch/nodetime.py gmst_deg(). */
export function gmstDeg(iso) {
  const d = Date.parse(iso) / 86400000 + 2440587.5 - 2451545.0, c = d / 36525;
  return wrap(280.46061837 + 360.98564736629 * d + 0.000387933 * c * c - c ** 3 / 38710000);
}

/* The heading over the ground of an orbit `km` up heading `az` in space at `lat`: launch/catalog.py ground_heading(),
   the inverse of track.js spaceHeading(). */
export function groundHeading(lat, az, km) {
  const v = Math.sqrt(MU / (R_KM + km)), e = W_E * (R_KM + km) * Math.cos(rad(lat)), b = rad(az);
  return wrap(deg(Math.atan2(v * Math.sin(b) - e, v * Math.cos(b))));
}

export function distNm(a, b) {
  const p1 = rad(a[1]), p2 = rad(b[1]), dl = rad(b[0] - a[0]);
  const c = Math.sin(p1) * Math.sin(p2) + Math.cos(p1) * Math.cos(p2) * Math.cos(dl);
  return Math.acos(clamp(c, -1, 1)) * R_NM;
}

/* The predicted path's line ([[lon, lat]]) from a path row's `line`: one great circle when its far end is `at`, else
   through `at` (its last turn) and on along its heading. null without a line. */
export function predictedLine(l) {
  if (!l || !Array.isArray(l.pad) || !num(l.az) || !num(l.nm) || l.nm <= 0) return null;
  const plain = greatCircle(l.pad[0], l.pad[1], l.az, l.nm);
  if (!Array.isArray(l.at) || distNm(plain[plain.length - 1], l.at) <= 5) return plain;
  return estimatedLine(l.pad, { az: l.az, nm: l.nm, via: [l.at] });
}

/* The flown orbit's ground track from where its plane crosses the pad's latitude (or comes nearest it), for about
   `nm` nautical miles. `f`: a scores launch's `flown`; `time`: liftoff; `near`: the predicted heading, which picks
   the branch when the element set gives none. Returns { coords, from ("plane" or "pad"), inc, north, offNm (from the
   pad to the track's start), east (the start lies east of the pad), beyond (the orbit turns back short of the pad's
   latitude) } or null without an inclination. */
export function flownTrack(pad, f, time, { orbit = null, nm = 1500, near = null } = {}) {
  if (!Array.isArray(pad) || !f || !num(f.inc) || f.inc <= 0 || f.inc >= 180) return null;
  const m = TK.modelFor(orbit || "Not known") || TK.MODEL["Not known"];
  const i = rad(f.inc), lat0 = pad[1];
  const north = f.branch ? f.branch === "north" : num(near) ? Math.cos(rad(near)) >= 0 : true;
  const a = Math.asin(clamp(Math.sin(rad(lat0)) / Math.sin(i), -1, 1)), u0 = north ? a : Math.PI - a;
  const lat = deg(Math.asin(clamp(Math.sin(i) * Math.sin(u0), -1, 1)));
  const plane = num(f.node) && !Number.isNaN(Date.parse(time || ""));
  let lon = plane ? f.node - gmstDeg(time) + deg(Math.atan2(Math.cos(i) * Math.sin(u0), Math.cos(u0))) : pad[0];
  while (lon - pad[0] > 180) lon -= 360;
  while (lon - pad[0] < -180) lon += 360;
  const az = wrap(deg(Math.atan2(Math.cos(i), Math.cos(u0) * Math.sin(i))));   // heading in space there
  const arc = Math.max(5, (Math.max(nm, 300) * 1.15) / 60);
  const t = TK.track([lon, lat], groundHeading(lat, az, m.km), { km: m.km, arc, inc: f.inc });
  const start = t.coords[0], beyond = Math.abs(Math.sin(rad(lat0))) > Math.sin(i);
  return { coords: t.coords, from: plane ? "plane" : "pad", inc: f.inc, north, offNm: Math.round(distNm(pad, start)),
    east: start[0] > pad[0], beyond };
}

const row = (L, key) => ((L && L.rows) || []).find((w) => w && w.key === key) || null;
const made = (w) => !!w && w.verdict !== "not made";

/* A scores launch for a History record id (`record`) or a Launch Library 2 id. */
export function scoreFor(scores, id) {
  if (!scores || !id) return null;
  return ((scores.launches) || []).find((L) => L && (L.record === id || L.id === id)) || null;
}

/* What the map draws and the card says for one scores launch: null when neither the path nor the inclination was
   predicted. { predicted: line or null, flown: flownTrack() or null, path, inclination (their rows), lines (card
   sentences) }. */
export function compare(L, { orbit = null, pad = null } = {}) {
  const p = row(L, "path"), inc = row(L, "inclination");
  if (!made(p) && !made(inc)) return null;
  const line = made(p) && p.line ? p.line : null, pl = predictedLine(line);
  const at = (line && line.pad) || pad;
  const fl = at && L.flown ? flownTrack(at, L.flown, L.time, { orbit, nm: line ? line.nm : 1500, near: made(p) ? p.predicted : null }) : null;
  return { predicted: pl, flown: fl, path: p, inclination: inc, lines: words(L, p, inc, fl, !!pl) };
}

/* The lines to draw, as GeoJSON: k "pred" (the predicted path) and k "flown" (the flown track). */
export function features(c) {
  const f = (k, coords) => ({ type: "Feature", properties: { k }, geometry: { type: "LineString", coordinates: coords } });
  return { type: "FeatureCollection", features: [
    ...(c && c.predicted && c.predicted.length > 1 ? [f("pred", c.predicted)] : []),
    ...(c && c.flown && c.flown.coords.length > 1 ? [f("flown", c.flown.coords)] : [])] };
}

const dg = (v) => `${Math.round(v * 10) / 10}°`;
const signed = (v) => (v > 0 ? "+" : v < 0 ? "−" : "") + dg(Math.abs(v));
const VERDICT = { hit: "a hit", miss: "a miss", open: "open" };

/* Where the plane lay at liftoff, from the pad: the vehicle reaches its orbit minutes later, as the Earth turns under
   the plane, so a track some way from the pad is not a sign that the plane is wrong. */
export function offWords(fl) {
  const nm = `${Math.round(fl.offNm).toLocaleString("en-US")} NM ${fl.east ? "east" : "west"} of the pad`;
  return (fl.beyond ? `At liftoff this orbit turned back ${nm}, short of the pad's latitude` : `At liftoff this plane crossed the pad's latitude ${nm}`)
    + ": the vehicle reaches its orbit later, as the Earth turns under the plane.";
}

/* The card's sentences: each figure predicted, what flew, the error (flown less predicted) and the verdict as
   scores.json gives them; `drawn`: the predicted path is on the map. */
export function words(L, p, inc, fl, drawn = true) {
  const out = [];
  if (made(p)) {
    const rule = "a hit is within 5°";
    out.push(p.verdict === "no heading" ? `Heading at the path's end: predicted ${dg(p.predicted)}; not scored, because ${p.why}.`
      : p.actual == null ? `Heading at the path's end: predicted ${dg(p.predicted)}; what flew is not known yet.`
      : `Heading at the path's end: predicted ${dg(p.predicted)}, flown ${dg(p.actual)} (${p.actual_source}), off by ${signed(p.error)}: ${VERDICT[p.verdict] || p.verdict} (${rule}).`);
  }
  if (made(inc)) {
    const rng = Array.isArray(inc.range) ? ` (${dg(inc.range[0])} to ${dg(inc.range[1])})` : "";
    out.push(inc.actual == null ? `Inclination: predicted ${dg(inc.predicted)}${rng}; what flew is not known yet.`
      : `Inclination: predicted ${dg(inc.predicted)}${rng}, flown ${dg(inc.actual)} (${inc.actual_source}), off by ${signed(inc.error)}: ${VERDICT[inc.verdict] || inc.verdict}.`);
  } else if (L && L.flown && num(L.flown.inc)) {
    out.push(`Inclination: no figure was given; flown ${dg(L.flown.inc)} (${L.flown.inc_source}).`);
  }
  if (fl) {
    out.push((drawn ? "On the map, the predicted path is dashed and the flown track solid: " : "On the map, the flown track: ") + (fl.from === "plane"
      ? "the plane of the first element set, placed at liftoff (a circular orbit, ascent not modelled)."
      : "an orbit of the flown inclination drawn from the pad (no element set places its plane)."));
    if (fl.from === "plane" && fl.offNm >= 50) out.push(offWords(fl));
  }
  return out;
}
