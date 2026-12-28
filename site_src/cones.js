/* Uncertainty cones round the Live map's estimated paths (launch/cones.py). Pure functions, no DOM: tests/test_cones.py
   runs them in Node. `path.cone` is {deg, by, n, measured}: the half-angle that four in five past estimates of the same
   kind (`by`) fell within (history/path_cones.json, docs/validation/cones.md). The cone is the wedge of lines that leave
   the pad up to `deg` either side of the drawn one: at a distance s along the path its half-width is the offset of a
   great circle `deg` off, asin(sin s x sin deg). Display only: not a forecast, a hazard area or a ground track. */

const R_NM = 3440.065;
const rad = (d) => (d * Math.PI) / 180, deg = (r) => (r * 180) / Math.PI;

function dest(lon, lat, brg, nm) {
  const p1 = rad(lat), l1 = rad(lon), th = rad(brg), dl = nm / R_NM;
  const p2 = Math.asin(Math.sin(p1) * Math.cos(dl) + Math.cos(p1) * Math.sin(dl) * Math.cos(th));
  const l2 = l1 + Math.atan2(Math.sin(th) * Math.sin(dl) * Math.cos(p1), Math.cos(dl) - Math.sin(p1) * Math.sin(p2));
  return [deg(l2), deg(p2)];
}
function bearing(a, b) {
  const p1 = rad(a[1]), p2 = rad(b[1]), dl = rad(b[0] - a[0]);
  return (deg(Math.atan2(Math.sin(dl) * Math.cos(p2), Math.cos(p1) * Math.sin(p2) - Math.sin(p1) * Math.cos(p2) * Math.cos(dl))) + 360) % 360;
}
function distNm(a, b) {
  const p1 = rad(a[1]), p2 = rad(b[1]), dl = rad(b[0] - a[0]);
  const c = Math.sin(p1) * Math.sin(p2) + Math.cos(p1) * Math.cos(p2) * Math.cos(dl);
  return Math.acos(Math.max(-1, Math.min(1, c))) * R_NM;
}
// A longitude put on the same side of the antimeridian as `ref`, so a ring stays whole where the line runs past 180.
const near = (lon, ref) => { let x = lon; while (x - ref > 180) x -= 360; while (x - ref < -180) x += 360; return x; };

/* Half-width in NM at `s` NM along a path whose cone is `half` degrees either side. */
export function halfWidth(s, half) {
  const a = Math.min(Math.max(half, 0), 89.9);
  return Math.asin(Math.min(1, Math.sin(s / R_NM) * Math.sin(rad(a)))) * R_NM;
}

/* The cone round `line` ([[lon, lat]], notam.js estimatedLine()) as one closed ring, or null for no line or no width. */
export function coneRing(line, half) {
  if (!Array.isArray(line) || line.length < 2 || !(half > 0)) return null;
  const left = [], right = [];
  let s = 0;
  for (let i = 0; i < line.length; i++) {
    if (i) s += distNm(line[i - 1], line[i]);
    const a = line[Math.max(0, i - 1)], b = line[Math.min(line.length - 1, i === 0 ? 1 : i)];
    const brg = bearing(a, b), w = halfWidth(s, half), c = line[i];
    if (w < 0.01) { left.push([c[0], c[1]]); right.push([c[0], c[1]]); continue; }
    const l = dest(c[0], c[1], brg - 90, w), r = dest(c[0], c[1], brg + 90, w);
    left.push([near(l[0], c[0]), l[1]]); right.push([near(r[0], c[0]), r[1]]);
  }
  const ring = [...left, ...right.reverse()];
  ring.push(ring[0]);
  return ring.map(([x, y]) => [Math.round(x * 1000) / 1000, Math.round(y * 1000) / 1000]);
}

const WHAT = {
  areas: "paths through closure areas", orbit: "paths from a listed orbit with no closure area on them",
  vehicle: "paths from the vehicle's last launch from the pad", corridor: "paths from the site's most-used charted corridor",
  site: "paths from the bearing flown most from the pad", nearby: "paths from the nearest site of the same country",
  unlisted: "paths for a closure with no listed launch",
};

/* The card's sentence on the cone, or "" for a path with none. */
export function coneText(path) {
  const c = path && path.cone;
  if (!c || !(c.deg > 0)) return "";
  const kind = WHAT[c.by] || "estimates of this kind";
  return c.measured
    ? `Cone: ${c.deg}° either side, the error four in five back-tested ${kind} fell within (${c.n} tested).`
    : `Cone: ${c.deg}° either side, the widest measured: too few ${kind} have been back-tested to measure their own.`;
}
