// Launch's map, on the suite's stack (Orbit, COP, Blackout): vendored MapLibre GL JS 6.14.0, Natural Earth land
// from this site at world zoom, OpenFreeMap's vector map past DETAIL_ZOOM, Natural Earth alone if OpenFreeMap
// can't be reached. Colours come from style.css tokens through MapLibre paint (no inline styles, CSP).
// Layers: live closure areas (FAA space-operations TFRs, and NGA navigational warnings and FAA NMS NOTAMs through
// Cordon), scheduled launches' estimated
// paths through them, scheduled launch pads, launches of the past seven days,
// recurring drop zones, pasted notices. The History tab has its own map (hmap.js).
import * as ml from "./vendor/maplibre-gl/maplibre-gl.mjs";
import { homeFrame, lonArc } from "./livecard.js";

const dark = matchMedia("(prefers-color-scheme: dark)");
const DETAIL_ZOOM = 3.5;
const BASE = {
  light: { style: "https://tiles.openfreemap.org/styles/positron", land: "#F2F3F0", water: "#C2C8CA", border: "#B9BEC2" },
  dark: { style: "https://tiles.openfreemap.org/styles/dark", land: "#1A1D22", water: "#0C0F14", border: "#3A3F46" },
};
const EMPTY = { type: "FeatureCollection", features: [] };
const theme = () => (dark.matches ? "dark" : "light");
const css = (n) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const worldSource = () => ({ type: "geojson", data: new URL("data/world.geojson", location.href).href, maxzoom: 5, tolerance: 1 });
const worldLayers = (b, maxzoom) => [
  { id: "la-land", type: "fill", source: "la_world", ...(maxzoom ? { maxzoom } : {}), paint: { "fill-color": b.land } },
  { id: "la-borders", type: "line", source: "la_world", ...(maxzoom ? { maxzoom } : {}), paint: { "line-color": b.border, "line-width": 0.6 } },
];
// MapLibre draws with WebGL 2. Some browsers have it off or lack it (a locked-down machine, an old phone, a remote
// desktop): the page then says so and every tab but the map still works.
export const NO_WEBGL2 = "this browser cannot draw maps (WebGL 2 is off or not supported)";
export function hasWebGL2() {
  try { return !!document.createElement("canvas").getContext("webgl2"); } catch { return false; }
}

export async function buildStyle() {
  const b = BASE[theme()];
  try {
    const r = await fetch(b.style);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    const s = await r.json();
    s.layers = s.layers.filter((l) => l.source !== "ne2_shaded");
    delete s.sources.ne2_shaded;
    for (const l of s.layers) {
      if (l.type === "background") l.paint = { ...l.paint, "background-color": ["step", ["zoom"], b.water, DETAIL_ZOOM, (l.paint && l.paint["background-color"]) || b.land] };
      else if (l.source) l.minzoom = Math.max(l.minzoom || 0, DETAIL_ZOOM);
    }
    s.sources.la_world = worldSource();
    s.layers.splice(s.layers.findIndex((l) => l.type === "background") + 1, 0, ...worldLayers(b, DETAIL_ZOOM));
    s.projection = { type: projection };
    return { style: s, fellBack: false };
  } catch {
    return { style: { version: 8, projection: { type: projection }, sources: { la_world: worldSource() },
      layers: [{ id: "bg", type: "background", paint: { "background-color": b.water } }, ...worldLayers(b)] }, fellBack: true };
  }
}

/* Flat map or globe, one choice for both maps, saved in this browser. The flat map stays the default: on the
   globe a polar path (Vostochny, Plesetsk) runs over the pole instead of off the top of the map. The choice goes
   into every style buildStyle() makes (the first one and the light/dark switch's), and the button switches maps
   already drawn. */
const PROJ_KEY = "launch.projection";
let projection = "mercator";
try { if (localStorage.getItem(PROJ_KEY) === "globe") projection = "globe"; } catch { /* storage blocked: flat */ }
const projMaps = new Set(); // { map, ctl, atWorld, pending } per map
const sized = (c) => c.clientWidth > 0 && c.clientHeight > 0;
const nearWorld = (m) => m.map.getZoom() <= worldZoom(m.map.getContainer(), m.map.getCenter().lat) + 0.05;
class ProjectionToggle {
  onAdd(map) {
    this._map = map;
    this._el = document.createElement("div");
    this._el.className = "maplibregl-ctrl maplibregl-ctrl-group";
    this._btn = document.createElement("button");
    this._btn.type = "button";
    this._btn.appendChild(Object.assign(document.createElement("span"), { className: "maplibregl-ctrl-icon" }));
    this._btn.addEventListener("click", () => {
      // A map at (or out past) its world view goes to the other projection's world view: the flat map's leaves
      // the globe a small disc, the globe's leaves the flat map zoomed in on one region. A map in a hidden tab has
      // no size, so it catches up the next time it has one.
      projMaps.forEach((m) => { if (sized(m.map.getContainer())) m.atWorld = nearWorld(m); });
      projection = projection === "globe" ? "mercator" : "globe";
      try { localStorage.setItem(PROJ_KEY, projection); } catch { /* not saved; still switches */ }
      projMaps.forEach((m) => {
        m.map.setProjection({ type: projection }); m.ctl.sync();
        if (!m.atWorld) return;
        if (sized(m.map.getContainer())) m.map.easeTo({ zoom: worldZoom(m.map.getContainer(), m.map.getCenter().lat), duration: 400 });
        else m.pending = true;
      });
    });
    this._el.appendChild(this._btn);
    this.sync();
    return this._el;
  }
  sync() {
    const on = projection === "globe";
    this._btn.className = on ? "maplibregl-ctrl-globe-enabled" : "maplibregl-ctrl-globe";
    const t = on ? "Show the flat map" : "Show as a globe";
    this._btn.title = t; this._btn.setAttribute("aria-label", t); this._btn.setAttribute("aria-pressed", String(on));
  }
  onRemove() { this._el.remove(); }
}
export const isGlobe = () => projection === "globe";
/* MapLibre's world is 512 px around at zoom 0, and its globe keeps the flat map's scale at the centre latitude, so
   the globe's radius is 512 * 2^zoom / (2pi cos lat): the same zoom draws a bigger globe over Plesetsk than over
   the equator. The camera's perspective draws the disc somewhat smaller than that radius (about 0.8 of it,
   measured in the preview 15 Nov 2026), so a fit made with the radius alone leaves a margin. */
const globeZoom = (halfPx, sinTheta, lat) => Math.log2((2 * Math.PI * Math.max(halfPx, 40) * Math.max(Math.cos((lat * Math.PI) / 180), 0.087))
  / (512 * Math.max(sinTheta, 1e-4)));
/* The whole-world zoom: flat, the map's width; a globe, about 85% of the map's shorter side once drawn. */
export function worldZoom(container, lat = 30) {
  const w = container.clientWidth, h = container.clientHeight;
  return isGlobe() ? globeZoom(0.52 * Math.min(w, h), 1, lat) : Math.max(0, Math.log2(w / 512));
}
/* Fit [lon, lat] points. Flat: their bounds. Globe: a bounding box picks the wrong side of the world for a path
   over the pole (Plesetsk to the South Pacific centred on the Atlantic, both ends out of sight), so centre on the
   midpoint of the two points farthest apart (found from the first point, then from the farthest; not the mean,
   which a curved closure ring's hundreds of vertices would pull) and zoom until every point is in view. Points
   that no hemisphere holds (Plesetsk to a South Pacific drop zone, 167 degrees) can't all be seen on a globe, and
   the short way between the two ends may not be the path's way: then centre on the first point (the pad, for a
   selected launch) and show the whole globe; the flat map shows such a launch whole. `padding` is a number or
   {top, bottom, left, right}; it shifts the centre, not the map's padding. */
export function fitCoords(map, coords, { padding = 50, maxZoom = 6, duration = 600 } = {}) {
  if (!coords.length) return;
  if (!isGlobe()) {
    const b = new ml.LngLatBounds();
    coords.forEach((c) => b.extend(c));
    map.fitBounds(b, { padding, maxZoom, duration });
    return;
  }
  const r = (d) => (d * Math.PI) / 180;
  const v = coords.map(([lon, lat]) => [Math.cos(r(lat)) * Math.cos(r(lon)), Math.cos(r(lat)) * Math.sin(r(lon)), Math.sin(r(lat))]);
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const farthest = (from) => v.reduce((best, a) => (dot(a, from) < dot(best, from) ? a : best), from);
  const a = farthest(v[0]), b = farthest(a);
  let [x, y, z] = [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
  const n = Math.hypot(x, y, z);
  if (n < 1e-6) [x, y, z] = a; else { x /= n; y /= n; z /= n; }
  let cosMin = Math.min(...v.map((p) => dot(p, [x, y, z])));
  if (cosMin <= 0) { [x, y, z] = v[0]; cosMin = 0; }
  const sinT = cosMin <= 0 ? 1 : Math.sqrt(1 - cosMin * cosMin);
  const p = typeof padding === "number" ? { top: padding, bottom: padding, left: padding, right: padding } : padding;
  const c = map.getContainer();
  const half = Math.min(c.clientWidth - p.left - p.right, c.clientHeight - p.top - p.bottom) / 2;
  const lat = (Math.asin(z) * 180) / Math.PI;
  map.easeTo({ center: [(Math.atan2(y, x) * 180) / Math.PI, lat],
    zoom: Math.min(maxZoom, globeZoom(half, sinT, lat)), offset: [(p.left - p.right) / 2, (p.top - p.bottom) / 2], duration });
}

/* The globe button, and each map's world view kept right: a map made in a hidden tab has no size, so its world
   zoom is wrong (a globe the size of a coin) until it has one. resize() fires moveend too, so "at world view" is
   only read while the map has a size and nothing is pending. */
/* On a narrow map (a phone) MapLibre opens its compact credit box over the map; start it closed, behind its (i)
   button: now (Launch's own credits open it when the map is made) and again at the load, in case the style's credits
   opened it. The credits are also on the Sources tab. */
export function collapseAttribution(map) {
  const close = () => {
    if (map.getContainer().offsetWidth > 640) return;
    map.getContainer().querySelectorAll(".maplibregl-ctrl-attrib.maplibregl-compact-show").forEach((e) => e.classList.remove("maplibregl-compact-show"));
  };
  close();
  map.once("load", close);
}

export function addProjectionToggle(map) {
  const ctl = new ProjectionToggle();
  map.addControl(ctl, "top-right");
  const c = map.getContainer();
  const m = { map, ctl, atWorld: true, pending: !sized(c) };
  projMaps.add(m);
  map.on("moveend", () => { if (sized(c) && !m.pending) m.atWorld = nearWorld(m); });
  map.on("resize", () => {
    if (!m.pending || !sized(c)) return;
    m.pending = false;
    if (m.atWorld) map.jumpTo({ zoom: worldZoom(c, map.getCenter().lat) });
  });
}

/* The "Reset map" button: clears the selection, its card and any overlay the map's menu drew, and goes back to the
   map's home view (home(), below). The filters stay as they are ("Reset filters" in the menu clears those). */
class HomeControl {
  constructor(go) { this._go = go; }
  onAdd() {
    this._el = document.createElement("div");
    this._el.className = "maplibregl-ctrl maplibregl-ctrl-group la-home";
    const b = document.createElement("button");
    const t = "Clear the selection and any overlay, and go back to the whole map";
    b.type = "button"; b.textContent = "Reset map"; b.title = t; b.setAttribute("aria-label", t);
    b.addEventListener("click", () => this._go());
    this._el.appendChild(b);
    return this._el;
  }
  onRemove() { this._el.remove(); }
}

/* The home view, at the world zoom, centred on the middle of the shortest span of longitude (lonArc) through `core`
   ([lon, lat]: the scheduled pads and the areas on their paths), else through `all` (every area drawn): a phone,
   too narrow for the whole world, opens on the pads rather than on one side of them, and a wide map keeps them
   away from its edge. North to south, homeFrame keeps those points above the credit box, zooming out a little when
   a wide map is too short to hold them. Globe: fitCoords. Nothing: the old default. */
export function homeView(map, { core = [], all = [] } = {}, duration = 600) {
  const c = map.getContainer(), wz = worldZoom(c, 20), points = core.length ? core : all;
  if (!points.length) { map.easeTo({ center: [110, 20], zoom: wz, duration }); return; }
  if (isGlobe()) { fitCoords(map, points, { padding: 30, maxZoom: wz, duration }); return; }
  const [west, east] = lonArc(points.map((p) => p[0]));
  const f = homeFrame(points.map((p) => p[1]), { zoom: wz, height: c.clientHeight });
  map.easeTo({ center: [((((west + east) / 2) + 540) % 360) - 180, f.lat], zoom: f.zoom, duration });
}

/* A selection's look: the picked item and what is tied to it keep their opacity, everything else on these layers
   is drawn at DIM of it. [layer, paint property, its own value]. */
const DIM = 0.28;
const tiedExpr = ["==", ["get", "tied"], 1];
const DIMMED = [
  ["live-fill", "fill-opacity", ["case", tiedExpr, 0.24, 0.07]], ["live-line", "line-opacity", 0.85],
  ["test-fill", "fill-opacity", 0.2], ["test-line", "line-opacity", 1], ["track-line", "line-opacity", ["get", "o"]],
  ["cone-fill", "fill-opacity", 0.08], ["cone-line", "line-opacity", 0.5], ["path-casing", "line-opacity", 1], ["path-line", "line-opacity", 1], ["path-est", "line-opacity", 0.75],
  ["path-far", "circle-stroke-opacity", 1], ["recent", "circle-opacity", 0.9], ["recent", "circle-stroke-opacity", 1],
  ["pads", "circle-opacity", 1], ["pads", "circle-stroke-opacity", 1], ["pads-recent", "circle-opacity", 1],
];
const keyIn = (keys) => ["in", ["get", "key"], ["literal", keys]];
export const LONG_PRESS_MS = 500;

export async function createMap(container, model, { onPick, onHover, home, onReset, onEmpty, onContext }) {
  if (!hasWebGL2()) throw new Error(NO_WEBGL2);
  const first = await buildStyle();
  const map = new ml.Map({
    container, style: first.style, center: [110, 20], zoom: worldZoom(container, 20),
    dragRotate: false, pitchWithRotate: false, cooperativeGestures: true,
    attributionControl: { compact: true, customAttribution: "Land: Natural Earth · Areas: FAA, NGA via Cordon, Launch's charted notices" },
  });
  map.touchZoomRotate.disableRotation();
  map.addControl(new ml.NavigationControl({ showCompass: false }), "top-right");
  addProjectionToggle(map);
  const goHome = () => homeView(map, (home && home()) || {});
  map.addControl(new HomeControl(() => { if (onReset) onReset(); goHome(); }), "top-right");
  collapseAttribution(map);
  map.getCanvas().setAttribute("aria-label", "Map of launch and reentry closure areas. Every item on it is also listed on this page.");
  const data = { live: model.live, paths: model.paths || EMPTY, tracks: model.tracks || EMPTY, cones: model.cones || EMPTY, mine: model.mine || EMPTY, pads: model.pads, recent: model.recent || EMPTY, heat: EMPTY, zones: EMPTY, paste: EMPTY, traj: EMPTY, trajpad: EMPTY,
    ova: EMPTY, ovp: EMPTY, ovx: EMPTY,   // the menu's overlay (mapmenu.js): past areas, past paths, its points
    flown: EMPTY };   // a flown launch's predicted path (k "pred") and flown track (k "flown"), flown.js
  const note = (on) => {
    container.parentElement.querySelectorAll(".fallback-note").forEach((e) => e.remove());
    if (on) { const p = document.createElement("p"); p.className = "fallback-note small muted"; p.textContent = "Detailed base map unavailable: showing outline land."; container.parentElement.append(p); }
  };
  note(first.fellBack);

  function addLayers() {
    const g = { us: css("--g-us"), cn: css("--g-cn"), ru: css("--g-ru"), other: css("--g-other") };
    const ink = css("--text"), panel = css("--panel"), accent = css("--accent"), warn = css("--warn");
    const actor = ["match", ["get", "group"], "us", g.us, "cn", g.cn, "ru", g.ru, g.other];
    for (const [k, v] of Object.entries(data)) map.addSource("la_" + k, { type: "geojson", data: v });
    // Past closures (layers.js heatFc), under everything else, darker where more past launches closed a spot: a
    // heat map of the cells' centres while the squares are too small to see, the squares themselves from zoom 6.
    const inkA = (a) => { const h = /^#[0-9a-f]{6}$/i.test(ink) ? ink : "#808080";   // --text is a #rrggbb token
      return `rgba(${[1, 3, 5].map((k) => parseInt(h.slice(k, k + 2), 16)).join(",")},${a})`; };
    map.addLayer({ id: "heat-blur", type: "heatmap", source: "la_heat", maxzoom: 6.5, filter: ["==", ["geometry-type"], "Point"], paint: {
      "heatmap-weight": ["interpolate", ["linear"], ["get", "n"], 2, 0.25, 10, 1],
      "heatmap-radius": ["interpolate", ["linear"], ["zoom"], 0, 4, 3, 8, 6, 18],
      "heatmap-color": ["interpolate", ["linear"], ["heatmap-density"], 0, inkA(0), 0.15, inkA(0.1), 0.5, inkA(0.25), 1, inkA(0.45)],
      "heatmap-opacity": ["interpolate", ["linear"], ["zoom"], 5.5, 1, 6.5, 0] } });
    map.addLayer({ id: "heat-fill", type: "fill", source: "la_heat", minzoom: 5.5, filter: ["==", ["geometry-type"], "Polygon"], paint: {
      "fill-color": ink, "fill-opacity": ["interpolate", ["linear"], ["zoom"], 5.5, 0,
        6.5, ["step", ["get", "n"], 0.1, 3, 0.17, 5, 0.26, 10, 0.36]] } });
    map.addLayer({ id: "zones-fill", type: "fill", source: "la_zones", paint: { "fill-color": warn, "fill-opacity": 0.14 } });
    map.addLayer({ id: "zones-line", type: "line", source: "la_zones", paint: { "line-color": warn, "line-width": 1, "line-dasharray": [2, 2] } });
    // A live area on a scheduled launch's estimated path takes that launch's country colour; any other stays grey.
    const tied = ["==", ["get", "tied"], 1];
    map.addLayer({ id: "live-fill", type: "fill", source: "la_live", paint: { "fill-color": ["case", tied, actor, ink], "fill-opacity": ["case", tied, 0.24, 0.07] } });
    map.addLayer({ id: "live-line", type: "line", source: "la_live", paint: { "line-color": ["case", tied, actor, ink], "line-width": ["case", tied, 1.8, 1.3], "line-opacity": 0.85 } });
    // A closure new since the last visit (fresh.js): a dashed ink outline over the rest.
    map.addLayer({ id: "new-line", type: "line", source: "la_live", filter: ["==", ["get", "isnew"], 1], paint: { "line-color": accent, "line-width": 2.6, "line-dasharray": [1.5, 1] } });
    // A closure in a missile test area (layers.js isTest) is drawn over the grey in its own colour.
    const test = ["all", ["==", ["get", "test"], 1], ["!=", ["get", "tied"], 1]], tc = css("--test");
    map.addLayer({ id: "test-fill", type: "fill", source: "la_live", filter: test, paint: { "fill-color": tc, "fill-opacity": 0.2 } });
    map.addLayer({ id: "test-line", type: "line", source: "la_live", filter: test, paint: { "line-color": tc, "line-width": 2 } });
    // The selected area (ink) and the areas tied to a selected launch (their own colour), outlined over the rest.
    map.addLayer({ id: "hl-live-glow", type: "line", source: "la_live", filter: keyIn([]), paint: { "line-color": actor, "line-width": 9, "line-blur": 5, "line-opacity": 0.45 } });
    map.addLayer({ id: "hl-live", type: "line", source: "la_live", filter: keyIn([]), paint: { "line-color": actor, "line-width": 3.2 } });
    // The uncertainty cone round each estimated path (cones.js): a faint wedge in the country's colour, under the
    // tracks and paths. It takes no click: the path inside it does.
    map.addLayer({ id: "cone-fill", type: "fill", source: "la_cones", paint: { "fill-color": actor, "fill-opacity": 0.08 } });
    map.addLayer({ id: "cone-line", type: "line", source: "la_cones", paint: { "line-color": actor, "line-width": 0.8, "line-opacity": 0.5 } });
    // The modelled ground track of each launch's first orbit (track.js): thinner than the path, fading as it goes
    // on (`o`), under the path so the two read as one line. A wide invisible line takes the click.
    map.addLayer({ id: "track-hit", type: "line", source: "la_tracks", layout: { "line-cap": "round" }, paint: { "line-color": ink, "line-width": 14, "line-opacity": 0.001 } });
    map.addLayer({ id: "track-line", type: "line", source: "la_tracks", layout: { "line-cap": "round", "line-join": "round" }, paint: { "line-color": actor, "line-width": 1.6, "line-opacity": ["get", "o"] } });
    // Scheduled launches' estimated paths: a wide invisible line takes the click, so a phone can hit it.
    map.addLayer({ id: "path-hit", type: "line", source: "la_paths", layout: { "line-cap": "round" }, paint: { "line-color": ink, "line-width": 16, "line-opacity": 0.001 } });
    map.addLayer({ id: "path-casing", type: "line", source: "la_paths", filter: ["!=", ["get", "est"], 1], layout: { "line-cap": "round" }, paint: { "line-color": panel, "line-width": 4.6 } });
    map.addLayer({ id: "path-line", type: "line", source: "la_paths", filter: ["!=", ["get", "est"], 1], layout: { "line-cap": "round" }, paint: { "line-color": actor, "line-width": 2.2, "line-dasharray": [2.4, 1.4] } });
    // An estimate no closure area bears out (livepaths.js hasEstimate): lighter, and dotted.
    map.addLayer({ id: "path-est", type: "line", source: "la_paths", filter: ["==", ["get", "est"], 1], layout: { "line-cap": "round" }, paint: { "line-color": actor, "line-width": 1.8, "line-opacity": 0.75, "line-dasharray": [0.2, 2.6] } });
    // A path's far point taken from past launches, not from a notice (app.js): a small open circle on the line.
    // The selected launch's path (and the paths of the launches tied to a selected area): a glow under a solid line.
    const isLine = ["==", ["geometry-type"], "LineString"];
    map.addLayer({ id: "hl-path-glow", type: "line", source: "la_paths", filter: ["all", isLine, keyIn([])], layout: { "line-cap": "round" }, paint: { "line-color": actor, "line-width": 11, "line-blur": 5, "line-opacity": 0.45 } });
    map.addLayer({ id: "hl-path", type: "line", source: "la_paths", filter: ["all", isLine, keyIn([])], layout: { "line-cap": "round" }, paint: { "line-color": actor, "line-width": 3.4 } });
    map.addLayer({ id: "path-far", type: "circle", source: "la_paths", filter: ["==", ["get", "far"], 1], paint: { "circle-radius": 4, "circle-color": panel, "circle-opacity": 0, "circle-stroke-color": actor, "circle-stroke-width": 1.6 } });
    // The reader's own assessments (mynotes.js): a line from the site they name, and that site.
    const mineLine = { source: "la_mine", type: "line", filter: isLine, layout: { "line-cap": "round" } };
    map.addLayer({ ...mineLine, id: "mine-hit", paint: { "line-color": ink, "line-width": 16, "line-opacity": 0.001 } });
    map.addLayer({ ...mineLine, id: "mine-casing", paint: { "line-color": panel, "line-width": 5 } });
    map.addLayer({ ...mineLine, id: "mine-line", paint: { "line-color": accent, "line-width": 2.4, "line-dasharray": [3.5, 1.8, 0.2, 1.8] } });
    map.addLayer({ id: "mine-site", type: "circle", source: "la_mine", filter: ["==", ["geometry-type"], "Point"], paint: { "circle-radius": 5, "circle-color": accent, "circle-stroke-color": panel, "circle-stroke-width": 1.8 } });
    map.addLayer({ id: "paste-fill", type: "fill", source: "la_paste", paint: { "fill-color": accent, "fill-opacity": 0.2 } });
    map.addLayer({ id: "paste-line", type: "line", source: "la_paste", paint: { "line-color": accent, "line-width": 2 } });
    // Launches of the past seven days (off unless the viewer turns them on): a filled dot in the country's colour.
    map.addLayer({ id: "recent", type: "circle", source: "la_recent", paint: { "circle-radius": 4.5, "circle-color": actor, "circle-stroke-color": panel, "circle-stroke-width": 1.4, "circle-opacity": 0.9 } });
    map.addLayer({ id: "pads", type: "circle", source: "la_pads", paint: { "circle-radius": 5.5, "circle-color": panel, "circle-stroke-color": actor, "circle-stroke-width": 2.6 } });
    // A scheduled pad that also launched in the past seven days (one marker, app.js stacks): a dot inside the ring.
    map.addLayer({ id: "pads-recent", type: "circle", source: "la_pads", filter: ["==", ["get", "recent"], 1], paint: { "circle-radius": 2.2, "circle-color": actor } });
    // A selected pad or past-week launch: a ring around its marker.
    for (const s of ["pads", "recent"]) map.addLayer({ id: "hl-" + s, type: "circle", source: "la_" + s, filter: keyIn([]), paint: { "circle-radius": 10.5, "circle-color": "rgba(0,0,0,0)", "circle-stroke-color": ink, "circle-stroke-width": 2.2 } });
    // The Paste tab's trajectory: the great circle from the chosen pad through the pasted areas, and the pad.
    map.addLayer({ id: "traj-casing", type: "line", source: "la_traj", layout: { "line-cap": "round" }, paint: { "line-color": panel, "line-width": 5 } });
    map.addLayer({ id: "traj-line", type: "line", source: "la_traj", layout: { "line-cap": "round" }, paint: { "line-color": ink, "line-width": 2, "line-dasharray": [2, 1.5] } });
    map.addLayer({ id: "traj-pad", type: "circle", source: "la_trajpad", paint: { "circle-radius": 6.5, "circle-color": panel, "circle-stroke-color": accent, "circle-stroke-width": 3.5 } });
    // The menu's overlay, on top: past closure areas and paths in their country's colour, the query's own line
    // (`main`) in ink, and the point or pad asked about.
    map.addLayer({ id: "ov-area-fill", type: "fill", source: "la_ova", paint: { "fill-color": actor, "fill-opacity": 0.1 } });
    map.addLayer({ id: "ov-area-line", type: "line", source: "la_ova", paint: { "line-color": actor, "line-width": 1.5, "line-opacity": 0.9 } });
    map.addLayer({ id: "ov-path-casing", type: "line", source: "la_ovp", layout: { "line-cap": "round" }, paint: { "line-color": panel, "line-width": ["case", ["==", ["get", "main"], 1], 6, 3.6], "line-opacity": 0.8 } });
    map.addLayer({ id: "ov-path", type: "line", source: "la_ovp", layout: { "line-cap": "round" }, paint: { "line-color": ["case", ["==", ["get", "main"], 1], ink, actor], "line-width": ["case", ["==", ["get", "main"], 1], 3, 1.6], "line-opacity": 0.9 } });
    // A picked flown launch: its predicted path dashed, the flown orbit's ground track solid, both in ink.
    map.addLayer({ id: "fl-casing", type: "line", source: "la_flown", layout: { "line-cap": "round", "line-join": "round" }, paint: { "line-color": panel, "line-width": 5.5, "line-opacity": 0.85 } });
    map.addLayer({ id: "fl-pred", type: "line", source: "la_flown", filter: ["==", ["get", "k"], "pred"], paint: { "line-color": ink, "line-width": 2.6, "line-dasharray": [2, 1.6] } });
    map.addLayer({ id: "fl-track", type: "line", source: "la_flown", filter: ["==", ["get", "k"], "flown"], layout: { "line-cap": "round", "line-join": "round" }, paint: { "line-color": ink, "line-width": 2.2 } });
    map.addLayer({ id: "ov-point", type: "circle", source: "la_ovx", paint: { "circle-radius": 6, "circle-color": panel, "circle-stroke-color": ink, "circle-stroke-width": 2.5 } });
    paintSel();
  }
  /* The selection (select()): { main, tied } map keys, or null; `dimAll` dims every item (an overlay is shown). */
  let sel = null;
  function paintSel() {
    if (!map.getLayer("live-fill")) return;
    const keep = sel ? [...sel.main, ...sel.tied] : [];
    DIMMED.forEach(([id, prop, base]) => { if (map.getLayer(id)) map.setPaintProperty(id, prop, sel ? ["case", keyIn(keep), base, ["*", DIM, base]] : base); });
    const main = sel ? sel.main : [], ink = css("--text");
    map.setFilter("hl-live-glow", keyIn(keep)); map.setFilter("hl-live", keyIn(keep));
    map.setPaintProperty("hl-live", "line-color", ["case", keyIn(main), ink, ["match", ["get", "group"], "us", css("--g-us"), "cn", css("--g-cn"), "ru", css("--g-ru"), css("--g-other")]]);
    const isLine = ["==", ["geometry-type"], "LineString"];
    map.setFilter("hl-path-glow", ["all", isLine, keyIn(keep)]); map.setFilter("hl-path", ["all", isLine, keyIn(keep)]);
    map.setFilter("hl-pads", keyIn(keep)); map.setFilter("hl-recent", keyIn(keep));
  }
  function select(s) {
    sel = s && (s.main.length || s.tied.length || s.dimAll) ? { main: s.main || [], tied: s.tied || [] } : null;
    paintSel();
  }
  map.on("style.load", addLayers);
  dark.addEventListener("change", async () => { const n = await buildStyle(); note(n.fellBack); map.setStyle(n.style, { diff: false }); });
  const CLICK = ["pads", "recent", "mine-site", "path-far", "mine-hit", "path-hit", "live-fill", "zones-fill", "paste-fill", "track-hit"]; // in the order a click prefers them
  // Every key within px of the point, in the order a click prefers them.
  const pickAll = (pt, px = 6) => {
    const f = map.queryRenderedFeatures([[pt.x - px, pt.y - px], [pt.x + px, pt.y + px]], { layers: CLICK.filter((l) => map.getLayer(l)) });
    const rank = (x) => CLICK.indexOf(x.layer.id);
    return [...new Set(f.sort((a, b) => rank(a) - rank(b)).map((x) => x.properties.key))];
  };
  const pick = (pt) => pickAll(pt)[0] || null;
  // pickPoint(): the next click on the map gives its position (the Paste tab's "click the map" for a pad) instead
  // of picking an item; pickPoint(null) cancels.
  // A click on empty map clears the selection (onEmpty).
  let armed = null, pressed = 0;
  map.on("click", (e) => {
    if (Date.now() - pressed < 700) return;   // the finger lifting after a long press
    if (armed) { const f = armed; armed = null; map.getCanvas().style.cursor = ""; f([e.lngLat.wrap().lng, e.lngLat.lat]); return; }
    const k = pick(e.point);
    if (k) onPick(k); else if (onEmpty) onEmpty();
  });
  // A label for the shape under the pointer (onHover gives its text), whenever the pointer is a mouse or a pen.
  // The pointer's own type decides, not the (hover: hover) media query: Chrome on a touch-screen laptop, or with
  // a touch device attached, reports no hover for its primary pointer while a mouse is in use. A finger's tap
  // sends a mousemove too, and its pointerType keeps the label off a phone.
  const tip = onHover ? new ml.Popup({ closeButton: false, closeOnClick: false, className: "la-hover", offset: 12, maxWidth: "320px" }) : null;
  let tipKey = null, mouse = matchMedia("(any-hover: hover)").matches;
  map.getCanvasContainer().addEventListener("pointermove", (e) => { mouse = e.pointerType === "mouse" || e.pointerType === "pen"; }, { passive: true });
  const hideTip = () => { if (tip) tip.remove(); tipKey = null; };
  map.on("mousemove", (e) => {
    const k = armed ? null : pick(e.point);
    map.getCanvas().style.cursor = armed ? "crosshair" : k ? "pointer" : "";
    if (!tip || !mouse) { hideTip(); return; }
    const text = k ? onHover(k) : "";
    if (!text) { hideTip(); return; }
    if (k !== tipKey) { tip.setText(text); tipKey = k; if (!tip.isOpen()) tip.addTo(map); }
    tip.setLngLat(e.lngLat);
  });
  map.on("mouseout", hideTip);
  map.on("movestart", hideTip);

  /* The map's menu (onContext, mapmenu.js): a right click; a long press (LONG_PRESS_MS) of one finger that stays
     within 10 px, on a touch screen; or the context-menu key or Shift+F10 while the map has the keyboard focus,
     at the map's centre. A browser that also sends its own contextmenu event for the long press or the key opens
     the menu once. */
  let opened = 0;
  const open = (point, how) => {
    if (!onContext || armed || Date.now() - opened < 800) return;
    opened = Date.now(); hideTip();
    const ll = map.unproject([point.x, point.y]).wrap();
    onContext({ at: [ll.lng, ll.lat], point: { x: point.x, y: point.y }, keys: pickAll(point, 10), how });
  };
  map.on("contextmenu", (e) => { if (e.originalEvent) e.originalEvent.preventDefault(); open(e.point, "pointer"); });
  const cc = map.getCanvasContainer();
  let hold = null;
  const drop = () => { if (hold) { clearTimeout(hold.t); hold = null; } };
  const local = (e) => { const r = cc.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
  cc.addEventListener("pointerdown", (e) => {
    drop();
    if (e.pointerType !== "touch" || !e.isPrimary) return;
    const p = local(e);
    hold = { p, t: setTimeout(() => { hold = null; pressed = Date.now(); open(p, "touch"); }, LONG_PRESS_MS) };
  }, { passive: true });
  cc.addEventListener("pointermove", (e) => { if (hold && (!e.isPrimary || Math.hypot(local(e).x - hold.p.x, local(e).y - hold.p.y) > 10)) drop(); }, { passive: true });
  ["pointerup", "pointercancel"].forEach((t) => cc.addEventListener(t, drop, { passive: true }));
  cc.addEventListener("touchstart", (e) => { if (e.touches.length > 1) drop(); }, { passive: true });
  map.getCanvas().addEventListener("keydown", (e) => {
    if (e.key !== "ContextMenu" && !(e.shiftKey && e.key === "F10")) return;
    e.preventDefault();
    const c = map.getCanvas();
    open({ x: c.clientWidth / 2, y: c.clientHeight / 2 }, "key");
  });
  const pickPoint = (cb) => { armed = cb; map.getCanvas().style.cursor = cb ? "crosshair" : ""; };

  function set(name, fc) {
    data[name] = fc || EMPTY;
    const s = map.getSource("la_" + name);
    if (s) s.setData(data[name]);
  }
  function fit(fc) {
    const pts = [];
    const add = (c) => { if (typeof c[0] === "number") pts.push(c); else c.forEach(add); };
    (fc.features || []).forEach((f) => f.geometry && add(f.geometry.coordinates));
    placed = true;
    fitCoords(map, pts, { padding: 40, maxZoom: 7, duration: 700 });
  }
  // The first view: home, once the map has its size and its style, unless the reader has already picked
  // something (fit) or moved the map in the first seconds: that view stands.
  let placed = false;
  map.on("movestart", (e) => { if (e.originalEvent) placed = true; });
  map.once("load", () => { if (!placed) homeView(map, (home && home()) || {}, 0); });
  /* The overlay: { areas, paths, points } FeatureCollections, or null to clear it. */
  function overlay(o) { set("ova", o && o.areas); set("ovp", o && o.paths); set("ovx", o && o.points); }
  // Nautical miles across one pixel at latitude `lat` (MapLibre's 512 px world at zoom 0).
  const nmPerPx = (lat = map.getCenter().lat) => (40075016.686 * Math.cos((lat * Math.PI) / 180)) / (512 * 2 ** map.getZoom()) / 1852;
  return { set, fit, pickPoint, home: goHome, resize: () => map.resize(), select, overlay, nmPerPx,
    fitCoords: (coords) => fitCoords(map, coords, { padding: 40, maxZoom: 7, duration: 700 }),
    container: () => map.getContainer(), focus: () => map.getCanvas().focus() };
}
