/* The Live map's menu: a right click, a long press on a touch screen, or the context-menu key (Shift+F10) on the
   focused map (map.js onContext). It offers, for the point asked about:
   - the past closure areas whose shape held that point (History's data, mapctx.js closuresAt);
   - past launches whose path heads like the nearest drawn path, from the same or a nearby pad (similarPaths);
   - for a launch site, its past paths and closure areas, narrowed by vehicle, payload series and dates, with the
     same view on the History tab (siteRecords, siteHref).
   Each draws a temporary overlay on the map (map.js overlay) and a card under the map (#map-info) that lists it.
   "Clear overlay", Escape and "Reset map" take it away. The logic is in mapctx.js; this file is the page's part. */
import * as MC from "./mapctx.js";
import { geodesic } from "./notam.js";
import { compass } from "./traj.js";

const DRAW_MAX = 300;   // records drawn at most on one overlay (newest first); the card says when there are more
const LIST_MAX = 40;    // rows listed at most
const SITE_PX = 24;     // a launch site within this many pixels of the point is offered
const BIG = { US: "us", CN: "cn", RU: "ru" };
const group = (cc) => BIG[cc] || "other";
const fc = (features) => ({ type: "FeatureCollection", features });
const latLon = ([lon, lat]) => `${Math.abs(lat).toFixed(2)}° ${lat < 0 ? "S" : "N"}, ${Math.abs(lon).toFixed(2)}° ${lon < 0 ? "W" : "E"}`;

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined && text !== null) e.textContent = text;
  return e;
}
const btn = (text, cls = "linkish") => { const b = el("button", cls, text); b.type = "button"; return b; };
const link = (text, href, title) => { const a = el("a", "", text); a.href = href; if (title) a.title = title; return a; };

/* deps: map (map.js's handle), records(), sites(), eventsOf(r), lines() ([{ key, line }] the drawn paths),
   recordOf(key) (the scheduled launch of a path or pad key), lineOf(r) (a record's path line or null), siteOfKey(key), compareRow(r), historyHref(r),
   fmt(iso, opts), dayOf(iso), zoneLabel(), box() (#map-info), before() (clears the selection before an overlay). */
export function setupMapMenu(deps) {
  let menu = null, shown = null, returnFocus = false, closedAt = 0;

  function close(refocus) {
    if (!menu) return;
    menu.remove(); menu = null; closedAt = Date.now();
    document.removeEventListener("pointerdown", outside, true);
    if (refocus) deps.map.focus();
  }
  function outside(e) { if (menu && !menu.contains(e.target)) close(false); }

  function open(info) {
    close(false);
    const at = info.at, items = [];
    const hits = MC.closuresAt(at, deps.records(), deps.eventsOf);
    items.push([`Closures at this point before (${hits.length.toLocaleString("en-US")})`, "Past closure areas whose shape held this point", () => showClosures(at, hits)]);
    const lines = deps.lines(), pk = info.keys.find((k) => k.startsWith("path:"));
    const near = pk ? { key: pk, nm: 0 } : MC.nearestLine(at, lines);
    const pr = near && deps.recordOf(near.key);
    if (pr) items.push([`Launches with paths like ${pr.label}`, "Past launches from the same or a nearby pad whose path heads the same way", () => showSimilar(pr, lines.find((x) => x.key === near.key).line)]);
    const sk = info.keys.find((k) => /^(pad|recent|stack):/.test(k));
    let site = sk ? deps.siteOfKey(sk) : null;
    if (!site) { const s = MC.nearestSite(at, deps.sites(), Math.max(5, SITE_PX * deps.map.nmPerPx(at[1]))); site = s && s.site.name; }
    if (site) items.push([`${site}: past paths and closures`, "This site's launches, narrowed by vehicle, payload series and dates", () => showSite(site, {})]);
    if (shown) items.push(["Clear overlay", "Take the overlay off the map", () => clear()]);

    menu = el("div", "la-ctx");
    menu.setAttribute("role", "menu");
    menu.setAttribute("aria-label", "Map menu for " + latLon(at));
    menu.appendChild(el("p", "la-ctx-head", latLon(at)));
    items.forEach(([label, title, go]) => {
      const b = btn(label, "la-ctx-item");
      b.setAttribute("role", "menuitem"); b.setAttribute("aria-description", title); b.tabIndex = -1;
      b.addEventListener("click", () => { close(false); go(); });
      menu.appendChild(b);
    });
    menu.addEventListener("keydown", (e) => {
      const bs = [...menu.querySelectorAll(".la-ctx-item")], i = bs.indexOf(document.activeElement);
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); close(true); }
      else if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); bs[(i + (e.key === "ArrowDown" ? 1 : bs.length - 1)) % bs.length].focus(); }
      else if (e.key === "Home" || e.key === "End") { e.preventDefault(); bs[e.key === "Home" ? 0 : bs.length - 1].focus(); }
      else if (e.key === "Tab") close(false);
    });
    const c = deps.map.container();
    c.appendChild(menu);
    const w = menu.offsetWidth, h = menu.offsetHeight;
    menu.style.left = Math.max(4, Math.min(info.point.x + 4, c.clientWidth - w - 4)) + "px";
    menu.style.top = Math.max(4, Math.min(info.point.y + 4, c.clientHeight - h - 4)) + "px";
    returnFocus = info.how === "key";
    menu.querySelector(".la-ctx-item").focus({ preventScroll: true });
    setTimeout(() => document.addEventListener("pointerdown", outside, true), 0);
  }

  /* The card for an overlay: heading, what it shows in plain words, then the parts given, and "Clear overlay". */
  function card(title, intro, ...parts) {
    const box = deps.box(), c = el("div", "launch-card ov-card");
    c.appendChild(el("h3", "", title));
    intro.forEach((t) => c.appendChild(typeof t === "string" ? el("p", "small", t) : t));
    parts.filter(Boolean).forEach((p) => c.appendChild(p));
    const row = el("p", "small ov-actions"), x = btn("Clear overlay", "chip-btn");
    x.addEventListener("click", () => clear());
    row.appendChild(x);
    c.appendChild(row);
    box.replaceChildren(c);
    return c;
  }
  function draw(o, kind, fitTo) {
    deps.before();
    shown = kind;
    deps.map.overlay(o);
    deps.map.select({ main: [], tied: [], dimAll: true });
    if (fitTo && fitTo.length) deps.map.fitCoords(fitTo);
  }
  const day = (iso) => (iso ? deps.fmt(iso, { time: false, year: true }) : "date not known");
  const areaFeature = (ring, r) => ({ type: "Feature", properties: { group: group(r.actor) }, geometry: { type: "Polygon", coordinates: [geodesic(ring)] } });
  const lineFeature = (line, r, main) => ({ type: "Feature", properties: { group: group(r && r.actor), main: main ? 1 : 0 }, geometry: { type: "LineString", coordinates: line } });
  const pointFeature = (p) => ({ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: p } });
  const zoneNote = () => el("p", "small muted", `Dates are in ${deps.zoneLabel()}.`);

  /* Past closure areas whose shape held the point. */
  function showClosures(at, hits) {
    const drawn = hits.slice(0, DRAW_MAX);
    draw({ areas: fc(drawn.map((h) => areaFeature(h.ring, h.r))), paths: null, points: fc([pointFeature(at)]) }, "closures",
      drawn.length ? [at, ...drawn.flatMap((h) => h.ring)] : null);
    const ul = el("ul", "plain ov-list");
    hits.slice(0, LIST_MAX).forEach((h) => {
      const li = el("li"), d = btn(day(h.start));
      d.title = "Show this area on the map";
      d.addEventListener("click", () => deps.map.fitCoords(h.ring));
      const r = h.r, name = r.status === "notice" ? "a notice set no launch joined" : (r.label || r.payload || r.id);
      li.append(d, ` · ${h.label || "notice"} (${MC.SOURCE_NAMES[h.src] || h.src}) · `,
        r.status === "notice" ? "" : "went with ", link(name, deps.historyHref(r), "Open in History"));
      ul.appendChild(li);
    });
    const p = new URLSearchParams({ st: "launched|notice", near: `${at[1].toFixed(2)},${at[0].toFixed(2)}`, from: "" });
    const hist = el("p", "small");
    hist.append(link("In History: notice areas centred within 60 NM of this point", "#history?" + p.toString(),
      "History's Same closures filter: launches and notice sets with a notice area whose centre lies within 60 NM of this point"));
    card(`Closures at this point before: ${hits.length.toLocaleString("en-US")}`,
      [`Past closure areas (NOTAMs, navigational and coastal warnings, FAA flight restrictions) whose shape held ${latLon(at)}, newest first, and the launch each went with. From the History tab's data: charted notices since 2022, Chinese notices since 2012, archived FAA and NGA notices and stored live closures.`,
        hits.length ? "" : "None of History's closure areas held this point."].filter(Boolean),
      hits.length ? ul : null, hits.length > LIST_MAX ? el("p", "small muted", `The newest ${LIST_MAX} are listed${hits.length > DRAW_MAX ? ` and the newest ${DRAW_MAX} drawn` : ""}.`) : null,
      hist, zoneNote());
  }

  /* Past launches whose path heads like the scheduled launch r's drawn line. */
  function showSimilar(r, line) {
    const res = MC.similarPaths(line, deps.records(), deps.lineOf, { skip: r.id });
    const drawn = res.rows.slice(0, DRAW_MAX);
    draw({ areas: null, paths: fc([...drawn.map((x) => lineFeature(deps.lineOf(x.r), x.r, false)), lineFeature(line, r, true)]), points: fc([pointFeature(line[0])]) },
      "similar", [line[0], ...line, ...drawn.flatMap((x) => deps.lineOf(x.r))]);
    const ul = el("ul", "plain ov-list");
    res.rows.slice(0, LIST_MAX).forEach((x) => {
      const li = el("li");
      li.append(`${day(x.r.time)} · `, link(x.r.label || x.r.payload || x.r.id, deps.historyHref(x.r), "Open in History"),
        ` · heading ${Math.round(x.heading)}° (${Math.round(x.diff)}° off)` + (typeof x.r.inc === "number" ? ` · inclination ${x.r.inc}°` : "")
        + (x.padNm > 5 ? ` · pad ${Math.round(x.padNm)} NM away` : ""));
      ul.appendChild(li);
    });
    const at = Math.round(res.at);
    card(`Launches with paths like ${r.label}: ${res.rows.length.toLocaleString("en-US")}`,
      [`${r.label}'s estimated path heads ${Math.round(res.heading)}° (${compass(res.heading)}) from its pad, read ${at} NM out. Listed: past launches from within ${MC.PAD_NM} NM of that pad whose estimated path heads within ${MC.AZ_TOL}° of it, read the same distance out, closest first. Past paths are History's estimates from each launch's notices or orbit, not tracked flights.`,
        res.rows.length ? "" : "No past launch from here heads that way in History."].filter(Boolean),
      res.rows.length ? ul : null, res.rows.length > LIST_MAX ? el("p", "small muted", `The closest ${LIST_MAX} are listed${res.rows.length > DRAW_MAX ? ` and ${DRAW_MAX} drawn` : ""}.`) : null,
      deps.compareRow(r), zoneNote());
  }

  /* A site's past paths and closure areas, narrowed. */
  function showSite(site, f) {
    const all = deps.records(), rows = MC.siteRecords(all, site, f, deps.dayOf), ch = MC.siteChoices(all, site);
    const withShape = rows.filter((r) => MC.drawable(r, deps.eventsOf)), drawn = withShape.slice(0, DRAW_MAX);
    const paths = drawn.map((r) => { const l = deps.lineOf(r); return l ? lineFeature(l, r, false) : null; }).filter(Boolean);
    const areas = drawn.flatMap((r) => MC.noticeRings(r, deps.eventsOf(r)).map((n) => areaFeature(n.ring, r)));
    const s = deps.sites().find((x) => x.name === site);
    draw({ areas: fc(areas), paths: fc(paths), points: fc(s ? [pointFeature([s.lon, s.lat])] : []) }, "site",
      (s ? [[s.lon, s.lat]] : []).concat(paths.flatMap((p) => p.geometry.coordinates)));
    const form = el("div", "ov-form small");
    const pickOne = (label, key, opts) => {
      const l = el("label", "", label + " "), sel = el("select");
      sel.appendChild(new Option("Any", ""));
      opts.forEach(([v, n]) => sel.appendChild(new Option(`${v} (${n})`, v)));
      sel.value = f[key] || "";
      sel.addEventListener("change", () => showSite(site, { ...f, [key]: sel.value }));
      l.appendChild(sel); form.appendChild(l);
    };
    pickOne("Vehicle", "veh", ch.veh);
    pickOne("Payload series", "prog", ch.prog);
    ["from", "to"].forEach((k) => {
      const l = el("label", "", (k === "from" ? "From" : "To") + " "), i = el("input");
      i.type = "date"; i.value = f[k] || "";
      i.addEventListener("change", () => showSite(site, { ...f, [k]: i.value }));
      l.appendChild(i); form.appendChild(l);
    });
    const ul = el("ul", "plain ov-list");
    rows.slice(0, LIST_MAX).forEach((r) => {
      const li = el("li");
      li.append(`${day(r.time)} · `, link(r.status === "notice" ? `notice set: ${r.label || r.id}` : (r.label || r.payload || r.id), deps.historyHref(r), "Open in History"),
        r.vehicle ? ` · ${r.vehicle}` : "");
      ul.appendChild(li);
    });
    const hist = el("p", "small");
    hist.append(link("Open this view in History", MC.siteHref(site, f), "The History tab with the same site, vehicle, payload series and dates"));
    const c = card(`${site}: ${rows.length.toLocaleString("en-US")} past launches and notice sets`,
      [`Past launches from ${site} and notice sets there (a notice set is a group of closure notices no launch joined), newest first. ${withShape.length.toLocaleString("en-US")} have an estimated path or a closure area in History, drawn on the map${withShape.length > DRAW_MAX ? ` (the newest ${DRAW_MAX})` : ""}; the rest (often missile tests) have neither. Payload series is History's programme. Lines are estimated paths, not tracked flights.`],
      form, rows.length ? ul : el("p", "small", "Nothing from this site matches."),
      rows.length > LIST_MAX ? el("p", "small muted", `The newest ${LIST_MAX} are listed.`) : null,
      hist, zoneNote());
    return c;
  }

  /* Take the overlay away (and its card). */
  function clear() {
    if (!shown) return;
    shown = null;
    deps.map.overlay(null);
    deps.map.select(null);
    deps.box().textContent = "";
  }

  return { open, close: () => close(returnFocus), clear, menuOpen: () => !!menu, active: () => !!shown,
    justClosed: () => Date.now() - closedAt < 500 };   // the click that closed the menu is not a click on the map
}
