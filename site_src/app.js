/* Launch page: reads data/snapshot.json, data/history.json, data/launches.json, data/patterns.json and
   data/sources.json and draws them, one tab at a time (#live, #history, #patterns, #paste, #sources; the History
   tab is history.js). Times are stored UTC and shown in the viewer's zone through tic-time.js. No inline scripts (CSP). */
import { createMap } from "./map.js";
import * as N from "./notam.js";
import * as TR from "./traj.js";
import { initHistory } from "./history.js";
import * as SV from "./saved.js";
import * as LP from "./livepaths.js";
import * as LY from "./layers.js";
import * as MN from "./menu.js";
import * as BD from "./board.js";
import * as SM from "./same.js";
import * as LC from "./livecard.js";
import * as NL from "./nextlaunch.js";
import * as OL from "./orbitlinks.js";
import * as FL from "./flown.js";
import * as TK from "./track.js";
import * as CN from "./cones.js";
import * as PF from "./prefs.js";
import * as FR from "./fresh.js";
import * as CL from "./changelog.js";
import * as EX from "./examples.js";
import * as MV from "./method.js";
import * as MC from "./mapctx.js";
import { setupMapMenu } from "./mapmenu.js";
import * as WT from "./watch.js";
import * as NT from "./mynotes.js";
import * as NC from "./notecard.js";
import { word as callWord } from "./nocall.js";
import * as ES from "./emptystate.js";

const T = window.TicTime;
const $ = (id) => document.getElementById(id);
const BIG = { US: "us", CN: "cn", RU: "ru" };
let REGION = null;
try { REGION = new Intl.DisplayNames(["en"], { type: "region" }); } catch { REGION = null; }
const countryName = (cc) => { try { return (REGION && REGION.of(cc)) || cc; } catch { return cc; } };
const group = (cc) => BIG[cc] || "other";

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined && text !== null) e.textContent = text;
  return e;
}
const fmt = (iso, o) => (!iso ? "" : T ? T.format(iso, o || {}) : iso.replace("T", " ").replace(":00Z", "Z"));
// A NET worded by its precision (board.js netWords): a clock time only when the schedule gives one.
const netText = (iso, precision) => BD.netWords(iso, precision, fmt);
// A window "start to end": the end's date is left off only when it falls on the start's day in the viewer's zone, so
// a window over midnight or over several days does not read as ending before it opens.
const span = (a, b) => fmt(a) + " to " + fmt(b, fmt(a, { time: false }) === fmt(b, { time: false }) ? { date: false } : {});
function mark(cc) {
  const s = el("span", "cc g-" + group(cc));
  if (!cc) { s.textContent = "?"; s.title = "Not known"; return s; }
  s.title = countryName(cc);
  const img = document.createElement("img");
  img.src = "flags/" + cc.toLowerCase() + ".svg"; img.alt = ""; img.width = 16; img.height = 12; img.loading = "lazy";
  img.onerror = () => img.remove();
  s.append(img, document.createTextNode(cc));
  return s;
}
function table(head, rows, onRow) {
  const t = el("table"), th = el("thead"), tr = el("tr");
  head.forEach((h) => { const c = tr.appendChild(el("th", h.num ? "num" : "", h.label || h)); if (h.how) c.append(" ", MV.howLink(h.how)); });
  th.appendChild(tr); t.appendChild(th);
  const tb = el("tbody");
  rows.forEach((r) => {
    const row = el("tr");
    r.cells.forEach((c, i) => {
      const td = el("td", head[i] && head[i].num ? "num" : "");
      if (c instanceof Node) td.appendChild(c); else td.textContent = c === null || c === undefined ? "" : String(c);
      const h = head[i] && (head[i].label || head[i]); // a narrow screen stacks a row, each value under this name
      if (h) td.dataset.label = h;
      row.appendChild(td);
    });
    if (onRow) { row.tabIndex = 0; row.className = "pickable"; row.addEventListener("click", () => onRow(r)); row.addEventListener("keydown", (e) => { if (e.key === "Enter") onRow(r); }); }
    tb.appendChild(row);
  });
  t.appendChild(tb);
  return t;
}
const put = (box, node) => { box.textContent = ""; box.appendChild(node); };
const muted = (t) => el("p", "muted small", t);
// An empty list says whether its sources were read, in the kit's sentence (emptystate.js); tic-time.js shows its
// times in the viewer's zone.
function emptyNote(lanes, what, extra) {
  const r = ES.result(snap.health, lanes, what);
  const p = document.adoptNode(new DOMParser().parseFromString(r.html, "text/html").body.firstElementChild);
  p.className = "muted small";
  if (extra) p.append(" " + extra);
  if (T) T.renderAll(p);
  return p;
}
// Orbit (orbit.theintelligence.company) holds what launches put in orbit: its launch rows cover GCAT's last 7 days;
// its object search finds every piece of a launch by its COSPAR launch id (GCAT's tag), any year.
const ORBIT = {
  site: "https://orbit.theintelligence.company/",
  launchRow: (tag) => ORBIT.site + "launches.html#launch-" + encodeURIComponent(String(tag).replace(/ /g, "-")),
  objects: (tag) => ORBIT.site + "?q=" + encodeURIComponent(tag) + "#obj-search",
};
// Long tables open in a window with the hub's tic-fold.js: about 10 rows tall, and 5 on a phone, where each row
// stands as a card of its own (each table lists the soonest or largest first), then "Show all"; a find box over 25
// or more. It re-applies when a table is redrawn. The History tab's list has its own paging and is left.
const folds = (panel) => {
  $(panel).querySelectorAll(".tbl-wrap > table").forEach((t) => {
    t.setAttribute("data-tic-fold", "5 10");
    t.setAttribute("data-tic-fold-find", "");
  });
};
const poly = (ring, props) => ({ type: "Feature", properties: props, geometry: { type: "Polygon", coordinates: [N.geodesic(ring)] } }); // edges as great circles

async function getJSON(p) { const r = await fetch(p, { cache: "no-cache" }); if (!r.ok) throw new Error(p + " " + r.status); return r.json(); }

let snap, hist, pat, srcs, ix, map, H = null, Hstart = null, liveM = null, openCard = null, sched = [];
const byKey = new Map();
/* New since the last visit (fresh.js): ids absent from the list this browser saved last time; empty on a first visit. */
let FRESH = { at: null, areas: new Set(), launches: new Set() };
const isNewLaunch = (id) => FRESH.launches.has(id);
const sinceText = () => (FRESH.at ? fmt(FRESH.at) : "");
const withTag = (text) => { const s = el("span", "", text + " "); s.append(el("span", "badge badge-new", "new")); return s; };
const upcomingRecs = () => ix.records.filter((r) => r.status === "upcoming");
// Scheduled launches Launch Library 2 lists, from Launch's own schedule (snap.schedule.records), in the shape Orbit's
// `upcoming` lane had: `id` is the LL2 uuid. The same rows tools/launch.py ll2_upcoming() matches against the areas.
// (Orbit no longer publishes `upcoming`, so snap.orbit.upcoming is now always empty.)
const upcomingRows = () => ((snap.schedule || {}).records || []).filter((r) => (r.refs || {}).ll2 && (r.listed_by || ["ll2"]).includes("ll2")).map((r) => ({ ...r, id: r.refs.ll2, ll2_url: (r.links || {}).ll2 }));
const scheduled = (r) => upcomingRows().find((u) => u.id === r.ll2) || null;

function tiles() {
  const box = $("tiles"); box.textContent = "";
  const lv = {};   // one per launch and notice, as the list and the feed count them
  LP.groupMatches(snap.matches || [], snap.areas || []).forEach((m) => { lv[m.level] = (lv[m.level] || 0) + 1; });
  // One row of small figures under the map, each label first so a screen reader hears what the number is.
  const fig = (n, lanes, what) => ES.figure(snap.health, n, lanes, what);
  const items = [
    ["live closure areas", fig((snap.areas || []).filter((a) => !a.off_live).length, ES.LANES.areas, "live closure areas")],
    ["FAA space-operations TFRs", fig((snap.tfr || []).length + (snap.tfr_unshaped || []).length, ES.LANES.tfr, "FAA space-operations TFRs")],
    ["launches scheduled, 14 days", fig(upcomingRows().length, ES.LANES.schedule, "launches scheduled in the next 14 days")],
    ["coincidences in time and place", fig(lv["time and place"] || 0, ES.LANES.matches, "coincidences in time and place")],
    ["in time only", fig(lv.time || 0, ES.LANES.matches, "coincidences in time only")],
    ["grouped", fig(lv.grouped || 0, ES.LANES.matches, "grouped coincidences")],
    [`launches since ${(ix.ledger_since || "2012").slice(0, 4)}`, whole(ix.records.filter((r) => r.status === "launched" && (r.time || "") >= (ix.ledger_since || "2012")).length)],
    ["recurring drop zones", pat.recurring.length],
  ];
  items.forEach(([k, f]) => {
    const t = el("div", "fig"), r = typeof f === "object" ? f.r : null;
    t.append(el("span", "visually-hidden", k + ": "), el("b", "v", typeof f === "object" ? f.v : String(f)), el("span", "k", " " + k));
    t.lastChild.setAttribute("aria-hidden", "true");
    if (r) { t.title = r.sentence; t.append(el("span", "visually-hidden", ` (${r.label})`)); }
    box.appendChild(t);
  });
  // Today's reading (tic-shell): this run's counts. A closure announces intent, so a coincidence is only that.
  let unread = false;
  const num = (v, lanes, what) => { const f = ES.figure(snap.health, v, lanes, what); unread = unread || !!f.r; return el("b", "", f.v); };
  const areas = (snap.areas || []).filter((a) => !a.off_live).length, tfr = (snap.tfr || []).length + (snap.tfr_unshaped || []).length, up = upcomingRows().length, both = lv["time and place"] || 0;
  const line = [el("span", "tic-reading-k", "Today\u2019s reading"),
    num(areas, ES.LANES.areas, "live closure areas"), ` live closure area${areas === 1 ? "" : "s"}, `,
    num(tfr, ES.LANES.tfr, "FAA space-operations TFRs"), ` FAA space-operations TFR${tfr === 1 ? "" : "s"} and `,
    num(up, ES.LANES.schedule, "launches scheduled in the next 14 days"), ` launch${up === 1 ? "" : "es"} scheduled in the next 14 days. `,
    num(both, ES.LANES.matches, "coincidences in time and place"),
    ` coincidence${both === 1 ? "" : "s"} between a scheduled launch and a closure, in both time and place. `];
  if (unread) line.push("A dash means a source behind that figure has no current data. ");
  $("reading").replaceChildren(...line, el("span", "tic-reading-at", "Live areas read " + fmt(snap.generated_at) + "."));
  laneNote();
}

/* The "Next launch" card over the map (nextlaunch.js): the soonest scheduled launch, the time to its NET in the
   viewer's zone, its pad and the closures that coincide with it. A click opens its card and fits the map to it.
   Redrawn every 30 seconds, so a NET that passes while the page is open turns into a note. */
let nextTimer = null;
function nextCard() {
  const box = $("next-launch");
  if (!box || !ix) return;
  const m = NL.nextLaunch(ix.records, { now: Date.now(), readAt: snap.generated_at, staleH: LC.STALE_H });
  const parts = [];
  if (m.state === "none") {
    const none = emptyNote(ES.LANES.schedule, "launches scheduled in the next 14 days");
    none.className = "nl-none";
    none.prepend("Next launch: ");
    parts.push(none);
  } else {
    const r = m.r, b = el("button", "nl-go");
    b.type = "button";
    const pad = r.site || r.pad_name || "an unnamed pad";
    const sp = () => document.createTextNode(" "); // spoken between the parts; a flex row draws no space for it
    b.append(el("span", "nl-k", "Next launch:"), sp(), el("b", "nl-name", r.label || r.vehicle || "Scheduled launch"), document.createTextNode(` from ${pad}.`), sp());
    const when = el("span", "nl-when");
    const net = netText(r.time, r.net_precision);
    if (m.count) when.append(el("b", "", "NET " + m.count), document.createTextNode(` (${net.replace(/ \(([^()]*)\)$/, ", $1")})`));
    else when.append(document.createTextNode(`NET ${net}` + (m.why ? `; no countdown: ${m.why}` : "")));
    if (r.ll2_status && !/^go$/i.test(r.ll2_status)) when.append(document.createTextNode(` · status ${r.ll2_status}`));
    when.append(".");
    b.append(when, sp(), el("span", "nl-cl", NL.closureWords(m.closures) + "."));
    b.setAttribute("aria-label", b.textContent.replace(/\s+/g, " ").trim());
    b.addEventListener("click", () => nextOpen(r));
    parts.push(b);
    if (m.closures.path || m.closures.pad || m.closures.other)
      parts.push(el("p", "nl-note", "A coincidence in time and place, which does not show a closure is for this launch."));
  }
  if (m.state !== "none") { const cmp = compareRow(m.r); if (cmp) parts.push(cmp); }
  m.passed.forEach((x) => parts.push(el("p", "nl-note", `${x.r.label}: its NET passed ${NL.agoWords(x.agoMin)}. The schedule was read before then, so this page does not show whether it flew.`)));
  box.replaceChildren(...parts);
  box.hidden = false;
  if (!nextTimer) nextTimer = setInterval(() => { if (document.body.dataset.tab === "live" && !document.hidden) nextCard(); }, 30e3);
}
function nextOpen(r) {
  launchCard(r);
  if (map && !LP.hasLivePath(r) && !LP.hasEstimate(r)) {   // no path drawn: fit the pad and the closures that coincide with it
    const feats = Array.isArray(r.pad) ? [{ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: r.pad } }] : [];
    ((r.live || {}).closures || []).forEach((c) => { const a = (snap.areas || [])[c.i]; if (a && (c.role === "path" || c.role === "pad")) feats.push(poly(a.ring, {})); });
    if (feats.length) map.fit({ type: "FeatureCollection", features: feats });
  }
  const info = $("map-info");
  if (info && info.scrollIntoView && info.getBoundingClientRect().top > innerHeight) info.scrollIntoView({ block: "nearest" });
}

/* What on this page is not this run's reading (livecard.js laneNotes): a failed or waiting lane, a lane's last good
   copy older than LC.STALE_H hours, the whole reading when it is that old; and FAA space-operations TFRs the FAA
   lists but its map service has no shape for (counted, not drawn). Hidden when there is nothing to say. */
function laneNote() {
  const box = $("lane-note");
  if (!box) return;
  const n = LC.laneNotes(snap, nowIso()), parts = [];
  if (n.old) parts.push(`This reading is ${n.reading_h} hours old: Launch reads its sources every hour, so the latest runs have not published.`);
  n.lanes.forEach((x) => parts.push(x.kind === "waiting" ? `${x.name}: not read yet.`
    : x.kind === "failed" ? `${x.name}: the last read failed; ` + (x.at ? `shown from the last good copy, read ${fmt(x.at)} (${x.hours} h ago).` : "none shown.")
    : `${x.name}: shown from a copy read ${fmt(x.at)} (${x.hours} h ago).`));
  const un = snap.tfr_unshaped || [];
  if (un.length) parts.push(`${un.length} FAA space-operations TFR${un.length === 1 ? " is" : "s are"} on the FAA's list without a shape on its map service, so ${un.length === 1 ? "it is" : "they are"} counted but not drawn: ` + un.map((t) => `FDC ${t.id}${t.description ? " (" + t.description + ")" : ""}`).join("; ") + ".");
  box.hidden = !parts.length;
  box.replaceChildren(...(parts.length ? [el("b", "", "Not current: "), document.createTextNode(parts.join(" "))] : []));
}

// NOTAMs whose text says they are not a launch (nms.off_live: exercises, airdrops, missile firings...) are areas with
// `off_live`. They match no launch, and the map and the area list leave them out until the viewer turns them on
// ("off" in the layer choice). The layer choice (layers.js) decides what else the map draws; the lists stay complete.
let lay = LY.parse("");
const showOff = () => lay.show.includes("off");
const nowIso = () => new Date().toISOString();
const STACK_KM = 5;
function liveModel() {
  const now = nowIso(), fc = () => ({ type: "FeatureCollection", features: [] });
  const live = fc(), paths = fc(), tracks = fc(), cones = fc(), pads = fc(), recent = fc(), marks = [];
  // The uncertainty cone round an estimated path (cones.js): how far past estimates of its kind were off.
  const cone = (key, actor, line, path) => {
    const ring = CN.coneRing(line, ((path || {}).cone || {}).deg);
    if (!ring) return;
    drawn.cone = 1;
    cones.features.push({ type: "Feature", properties: { key, group: group(actor) }, geometry: { type: "Polygon", coordinates: [ring] } });
  };
  const tied = LP.tiedAreas(upcomingRecs()), un = unlistedKeys(), vp = vehProv(), calls = provCalls(), wins = winMap();
  const only = LY.focus(lay, upcomingRecs(), snap.matches, snap.areas), picked = (id) => !only || only.launches.has(id);
  let areasAll = 0;
  const drawn = {};   // what is drawn, by map-key entry: the key lists only those
  (snap.areas || []).forEach((a, i) => {
    const key = "live:" + (a.key || a.id) + ":" + i;
    const on = tied.get(i) || [];
    byKey.set(key, { kind: "live", a, launches: on });
    if (!offHidden(a)) areasAll += 1;
    if (!LY.areaShown(a, on, lay, now, un, i, calls) || (only && !only.areas.has(i))) return;
    drawn[LY.isTest(a) ? "test" : on.length ? "tied" : "area"] = 1;
    live.features.push(poly(a.ring, { key, test: LY.isTest(a) ? 1 : 0, tied: on.length ? 1 : 0, isnew: a.isNew ? 1 : 0, group: on.length ? group(on[0].actor) : a.source === "faa-tfr" ? "us" : "other" }));
  });
  LP.livePathRecords(upcomingRecs()).forEach((r) => {
    const key = "path:" + r.id;
    byKey.set(key, { kind: "launch", r });
    if (!lay.show.includes("paths") || !picked(r.ll2) || !LY.launchShown(r.actor, r.time, lay, now, r.net_precision, LY.launchKinds(r), r.isNew, LY.providerOf(r, vp), wins.get(r.ll2) || null)) return;
    const line = N.estimatedLine(r.pad, r.path), on = TK.onward(line, { orbit: r.orbit, ...LP.trackInc(r) });
    drawn.path = 1;
    if (on) drawn.track = 1;
    paths.features.push({ type: "Feature", properties: { key, group: group(r.actor) }, geometry: { type: "LineString", coordinates: line } });
    cone(key, r.actor, line, r.path);
    // A far point taken from past launches (catalog._analog_path), not from a notice: its own open circle, placed on
    // the drawn line (which may run past 180 degrees of longitude).
    const fp = r.path.analog && r.path.analog.point;
    if (Array.isArray(fp)) {
      const at = line.reduce((b, c) => { const d = Math.abs(c[1] - fp[1]) + Math.abs(((c[0] - fp[0] + 540) % 360) - 180); return d < b[0] ? [d, c] : b; }, [Infinity, fp])[1];
      paths.features.push({ type: "Feature", properties: { key, group: group(r.actor), far: 1 }, geometry: { type: "Point", coordinates: at } });
    }
    // The modelled ground track of the first orbit (track.js), fading as it goes on.
    if (on) TK.fade(on.coords).forEach((p) => tracks.features.push({ type: "Feature", properties: { key, group: group(r.actor), o: p.o }, geometry: { type: "LineString", coordinates: p.coords } }));
  });
  // The other scheduled launches' estimates, from a listed orbit or from past flights: lighter dotted lines with no
  // ground track, since no closure area bears them out.
  LP.estimateRecords(upcomingRecs()).forEach((r) => {
    const key = "path:" + r.id;
    byKey.set(key, { kind: "launch", r });
    if (!lay.show.includes("paths") || !picked(r.ll2) || !LY.launchShown(r.actor, r.time, lay, now, r.net_precision, LY.launchKinds(r), r.isNew, LY.providerOf(r, vp), wins.get(r.ll2) || null)) return;
    drawn.est = 1;
    const line = N.estimatedLine(r.pad, r.path);
    paths.features.push({ type: "Feature", properties: { key, group: group(r.actor), est: 1 }, geometry: { type: "LineString", coordinates: line } });
    cone(key, r.actor, line, r.path);
  });
  // A closure with no listed launch whose areas earlier launches used (launch/unlistedpath.py): its estimated path,
  // dashed like a listed launch's, until GCAT shows a launch flew in its window. Its card opens from the line.
  LC.estimates(snap.unlisted).forEach((u) => {
    const key = u.id, areas = [];
    (snap.areas || []).forEach((a, i) => { if ((u.notices || []).some((n) => n.key === (a.key || a.id))) areas.push(i); });
    byKey.set(key, { kind: "unlisted", u, areas });
    if (!lay.show.includes("paths") || only || !LY.launchShown(u.estimate.actor, u.start, lay, now, "hour", [], false, LY.callProvider(u, vp), { start: u.start, end: u.end })) return;
    drawn.path = 1;
    const line = N.estimatedLine(u.estimate.pad, u.estimate.path);
    paths.features.push({ type: "Feature", properties: { key, group: group(u.estimate.actor) }, geometry: { type: "LineString", coordinates: line } });
    cone(key, u.estimate.actor, line, u.estimate.path);
  });
  // The reader's own assessments (mynotes.js) that name a site: a line through the closures now on the map.
  const mine = fc(), onMap = new Set(live.features.map((f) => f.properties.key));
  if (lay.show.includes("paths")) NT.load().forEach((n) => {
    const t = noteTarget(n), at = NT.place(n.site, ix.sites);
    if (!t || !at || (t.r && NT.samePlace(at, t.r.pad)) || !t.at.some((i) => onMap.has(areaKeyOf(i)))) return;
    const ln = NT.line(at, t.at.map((i) => snap.areas[i])), key = "mine:" + n.id;
    if (!ln) return;
    byKey.set(key, { kind: "mine", n, at });
    drawn.mine = 1;
    mine.features.push({ type: "Feature", properties: { key }, geometry: { type: "LineString", coordinates: N.geodesic(ln.path) } },
      { type: "Feature", properties: { key }, geometry: { type: "Point", coordinates: ln.pad } });
  });
  const ups = upcomingRows();
  let launchesShown = 0;
  ups.forEach((u) => {
    const r = upcomingRecs().find((x) => x.ll2 === u.id) || null, cc = (r && r.actor) || (u.provider_countries || [])[0];
    const shown = picked(u.id) && LY.launchShown(cc, u.net, lay, now, u.net_precision, LY.launchKinds(r), isNewLaunch(u.id), (r && r.provider) || u.provider || "", wins.get(u.id) || null);
    if (shown) launchesShown += 1;
    if (u.lat === null || u.lat === undefined) return;
    const key = "pad:" + u.id;
    byKey.set(key, { kind: "pad", u, r });
    if (!lay.show.includes("pads") || !shown) return;
    marks.push({ key, kind: "pad", group: group(cc), at: [u.lon, u.lat] });
  });
  LP.pastWeek(ix.records, snap.generated_at).forEach((r) => {
    if (!Array.isArray(r.pad)) return;
    const key = "recent:" + r.id;
    byKey.set(key, { kind: "recent", r });
    if (!LY.recentShown(r, lay, vp)) return;
    drawn.recent = 1;
    marks.push({ key, kind: "recent", group: group(r.actor), at: r.pad });
  });
  // Markers within STACK_KM of each other (two launches from one pad, or a past-week launch from a scheduled pad)
  // are drawn as one, so none hides another: a ring when one is scheduled, with a dot inside when one has launched,
  // and the card lists each.
  LY.stacks(marks, STACK_KM).forEach((s, n) => {
    const pad = s.find((m) => m.kind === "pad"), first = pad || s[0];
    let key = first.key;
    if (s.length > 1) { key = "stack:" + n; byKey.set(key, { kind: "stack", keys: s.map((m) => m.key) }); }
    const f = { type: "Feature", properties: { key, group: first.group, recent: s.some((m) => m.kind === "recent") ? 1 : 0 }, geometry: { type: "Point", coordinates: first.at } };
    (pad ? pads : recent).features.push(f);
  });
  if (pads.features.length) drawn.pad = 1;
  if (recent.features.some((f) => f.properties.recent)) drawn.recent = 1;
  return { live, paths, tracks, cones, mine, pads, recent, drawn, counts: [live.features.length, areasAll, launchesShown, ups.length] };
}
// A non-launch NOTAM other than a missile firing or a test-range closure, while "Non-launch NOTAMs" is off: no filter
// counts it.
const offHidden = (a) => !!a.off_live && a.off_live !== "missile firing" && !LY.isTest(a) && !showOff();
// The notices near a launch site while the schedule lists nothing from it (launch/unlisted.py), by key.
const unlistedKeys = () => new Set((snap.unlisted || []).flatMap((u) => (u.notices || []).map((n) => n.key)));
// Each scheduled launch's window (Launch Library 2's window_start to window_end) by its id, for the time slider.
const winMap = () => new Map(upcomingRows().filter((u) => u.window_start && u.window_end).map((u) => [u.id, { start: u.window_start, end: u.window_end }]));
// Providers (layers.js): each vehicle's provider from the schedule, and the closures that take one from a vehicle
// call or a flown launch.
const vehProv = () => LY.vehicleProviders(upcomingRecs());
const provCalls = () => LY.closureProviders(snap.unlisted, snap.areas, ix.records, vehProv());
const provNames = () => MN.provList([...upcomingRecs().map((r) => r.provider), ...upcomingRows().map((u) => u.provider),
  ...LP.pastWeek(ix.records, snap.generated_at).map((r) => LY.providerOf(r, vehProv()))]);

const SRC_LABEL = { "faa-tfr": "FAA TFR", "faa-nms": "NOTAM (FAA NMS-API)", "cordon-navwarn": "NGA navigational warning (via Cordon)" };
const srcLabel = (a) => SRC_LABEL[a.source] || "Navigational warning";
const KEPT = { words: "launch words in the text", "cn-area": "China's surface-to-unlimited danger area, short window",
  "unl-area": "surface-to-unlimited area, short window", "recurring-area": "near a closure area in Launch's history",
  "test-area": "in a missile test area, any heights",
  "test-window": "in a missile test area, surface to unlimited, a few hours a day",
  "test-pair": "closed together with a paired missile test area",
  companion: "filed by the same state with the same dates and hours as a notice kept for its own reasons" };
// "If a launch from <site>, around <time>": the site's median minutes from closure opening to launch (history/timing.json).
const expectText = (x) => x ? `if a launch from ${x.site}, around ${fmt(x.at, { date: false })} (median ${x.median_min} min after opening, ${x.launches} launches; middle half ${x.q1_min}-${x.q3_min} min)` : "";

// A notice that coincides in time and place with a listed launch from another site carries no `expect`
// (launch/timing.py settle()), so the nearest pad's timing is read only where it can apply.
const padText = (a) => expectText(a.expect);

// Far time-only coincidences (LP.groupMatches `far`) fold away until the viewer asks for them.
let showFar = false, listAll = false;
const range = (lo, hi, f = (x) => x) => (lo === hi ? f(lo) : `${f(lo)}-${f(hi)}`);
// The plane a place-matched window points at (launch/nodetime.py rows, snap.planes).
const signed = (x) => (x > 0 ? "+" : "") + x.toFixed(1);
function planeTable() {
  const rows = (snap.planes || []).map((p) => {
    const c = p.calibration, nb = p.neighbours, bt = p.backtest;
    const node = p.node_local ? `${p.node_kind} ${range(p.node_local[0], p.node_local[1])} local mean solar time`
      : `node (RAAN) ${range(p.node_band[0].toFixed(1), p.node_band[1].toFixed(1))}°`;
    const pooled = c.vehicle === "*" ? `${c.site}'s vehicles pooled` : `${c.site}, ${c.vehicle}`;
    const own = c.vehicle === "*" ? (c.family_samples ? `; ${c.family_samples} on ${c.family}` : `; none on ${c.family}`) : "";
    const series = nb ? Object.entries(nb.by_series).map(([k, v]) => `${k} ${v}`).join(", ") + (nb.other ? `, others ${nb.other}` : "") : "";
    return { cells: [p.launch_name, span(p.liftoff_band[0], p.liftoff_band[1]),
      `${p.inclination}° heading ${p.branch} (from the bearing)`, node,
      `${pooled}, ${p.corridor}: ${c.count} launches, offset ${signed(c.offset_min)} min (${signed(c.q1_min)} to ${signed(c.q3_min)})${own}`,
      nb ? `${nb.count} within ${nb.inc_tol}° and ${nb.node_tol_min} min${series ? ": " + series : ""}` : "not read this run",
      bt ? `median ${bt.median_abs_min} min, 90% within ${bt.p90_abs_min} min (${bt.count} launches)` : "none yet"] };
  });
  put($("plane-table"), rows.length ? table(["Scheduled launch", { label: "Liftoff band (your time)", how: "liftoff" }, { label: "Inclination", how: "inclination" }, { label: "Node", how: "node_time" },
    "Offset measured on", "Active satellites in that plane now", "Back-test error (node)"], rows)
    : muted("No scheduled launch has a plane reading now. Each launch's card says why."));
}
// Estimated element sets (launch/estset.py, data/estsets.json): labelled Estimate and kept apart from the
// observations. An open set is one not yet withdrawn whose epoch is less than 3 days past; scored ones follow.
let estLoad = null;
const estSets = () => (estLoad = estLoad || getJSON("data/estsets.json").catch(() => { estLoad = null; return null; }));
const plus = (x) => (x > 0 ? "+" : "") + x;
function estBlock() {
  const box = $("est-sets");
  if (!box) return;
  estSets().then((doc) => {
    if (!doc) { put(box, muted("The estimated element sets could not be read.")); return; }
    const frag = document.createDocumentFragment(), ests = doc.estimates || [];
    frag.appendChild(el("p", "est-note", doc.note));
    const open = ests.filter((e) => !e.withdrawn && Date.parse(e.epoch) > Date.now() - 3 * 86400000);
    if (!open.length) frag.appendChild(muted("No estimate is open."));
    open.forEach((e) => {
      const card = el("div", "est-card");
      card.appendChild(el("h4", "", `${doc.label}: ${e.launch_name || e.launch}`));
      card.appendChild(el("pre", "", e.tle.join("\n")));
      const ul = el("ul", "small");
      ul.appendChild(el("li", "", `Epoch ${fmt(e.epoch)}; inclination ${e.inclination}°; node (RAAN) ${e.raan}°; `
        + `${e.mean_motion} revolutions a day (${e.altitude_km} km, circular)`));
      Object.entries(e.inputs || {}).forEach(([k, v]) => ul.appendChild(el("li", "", `Input, ${k}: ${v}`)));
      (e.assumptions || []).forEach((a) => ul.appendChild(el("li", "", `Assumed: ${a}`)));
      if (e.made_at) ul.appendChild(el("li", "", `Made ${fmt(e.made_at)}`));
      card.appendChild(ul);
      frag.appendChild(card);
    });
    const scored = ests.filter((e) => e.score);
    frag.appendChild(muted(scored.length ? `Past estimates scored against each launch's first catalogued element set `
      + `(estimate less catalogued): ${scored.length}.` : "No estimate has been scored yet."));
    if (scored.length) frag.appendChild(table(["Launch", "Epoch (your time)", "Inclination", "Node (min)", "Altitude (km)",
      "Withdrawn"], scored.map((e) => ({ cells: [e.launch_name || e.launch, fmt(e.epoch), plus(e.score.inclination_deg) + "°",
      plus(e.score.node_min), plus(e.score.altitude_km), e.withdrawn] }))));
    put(box, frag);
  });
}
function liveTables() {
  const matches = snap.matches || [];
  planeTable();
  estBlock();
  const all = LP.groupMatches(matches.filter((m) => LY.matchShown(m, lay)), snap.areas || []);
  const timeOnly = LP.groupMatches(matches, snap.areas || []).length - all.length;
  const farN = all.filter((m) => m.far).length, ms = all.filter((m) => showFar || !m.far);
  const recOf = new Map(upcomingRecs().map((r) => [r.ll2, r]));
  const onPath = (m) => ((recOf.get(m.launch) || {}).live || { closures: [] }).closures.some((c) => m.area_is.includes(c.i) && c.role === "path");
  const lvlBadge = (m) => {
    const s = el("span", "lvl");
    s.append(el("span", "badge" + (m.level === "time" ? "" : " badge-warn"), m.level));
    if (m.named) { const n = el("span", "badge badge-warn", "names it"); n.title = `The notice's text has "${m.named}"`; s.append(n); }
    if (onPath(m)) s.append(el("span", "badge badge-path", "on path"));
    return s;
  };
  put($("match-table"), ms.length ? table(
    ["Scheduled launch", "NET", "Area", "Window (your time)", { label: "Level", how: "notice_tie" }, { label: "Heading / distance (NM)", num: true }, "Why"],
    ms.map((m) => ({ m, cells: [m.launch_name, fmt(m.net), m.area + (m.parts.length ? ` (areas ${m.parts.join(", ")})` : ""),
      span(m.window[0], m.window[1]), lvlBadge(m), `${range(m.az[0], m.az[1], (x) => x + "°")} / ${range(m.nm[0], m.nm[1])}`,
      (m.level === "grouped" ? "GCAT launch " + m.grouped_with.launch_tag : m.place_basis)
        + (m.also.length ? `; the same notice also coincides in time and place with ${m.also.join(", ")}` : "")] })),
    (row) => {
      const rec = recOf.get(row.m.launch);
      if (rec) { // with no path, the card says why each closure is not on one, and the map shows the row's area
        launchCard(rec);
        const a = (snap.areas || [])[row.m.area_i];
        if (!LP.hasLivePath(rec) && a) map.fit({ type: "FeatureCollection", features: [poly(a.ring, {})] });
        return;
      }
      const k = row.m.area_i !== undefined ? `live:${row.m.area}:${row.m.area_i}` : [...byKey.keys()].find((x) => x.startsWith("live:" + row.m.area + ":"));
      if (k) pickLive(k);
    }) : emptyNote(ES.LANES.matches, timeOnly ? "scheduled launches that coincide with a live closure area in time and place or grouped"
    : "scheduled launches that coincide with a live closure area"));
  if (timeOnly) $("match-table").append(muted(`${timeOnly} time-only coincidence${timeOnly === 1 ? " is" : "s are"} left out by "Hide time-only coincidences" under the map's layers and filters.`));
  if (farN) {
    const b = el("button", "linkish small", showFar ? `Fold away the ${farN} far time-only coincidence${farN === 1 ? "" : "s"}`
      : `Show ${farN} far time-only coincidence${farN === 1 ? "" : "s"}: over 1,500 NM from the pad, naming nothing and on no ground track`);
    b.type = "button";
    b.addEventListener("click", () => { showFar = !showFar; liveTables(); });
    const p = el("p", "small");
    p.append(b);
    $("match-table").append(p);
  }
  const rows = (snap.areas || []).map((a, i) => ({ a, key: "live:" + (a.key || a.id) + ":" + i, cells: [
    srcLabel(a), a.isNew ? withTag(a.key || a.id) : a.key || a.id, (a.off_live ? `Not a launch (${a.off_live}): ` : "") + (a.label || (a.regions || []).join(", ") || ""),
    ((a.windows || []).slice(0, 2).map((w) => span(w.start, w.end)).join("; ") + ((a.windows || []).length > 2 ? ` and ${(a.windows.length - 2)} more` : "") || "see the notice")
      + (a.expect ? "; " + padText(a) : "")] }));
  const off = (snap.areas || []).filter((a) => a.off_live && a.off_live !== "missile firing" && !LY.isTest(a)).length, every = rows.filter((r) => !offHidden(r.a));
  // The closure filters over the map narrow this list too (layers.js areaKept); a link lists every area again.
  const tiedTo = LP.tiedAreas(upcomingRecs()), un = unlistedKeys(), only = LY.focus(lay, upcomingRecs(), snap.matches, snap.areas), now = nowIso();
  const calls = provCalls();
  const kept = every.filter((r) => { const i = Number(r.key.slice(r.key.lastIndexOf(":") + 1)); return LY.areaKept(r.a, tiedTo.get(i) || [], lay, now, un, i, calls) && (!only || only.areas.has(i)); });
  const shown = listAll ? every : kept;
  $("off-count").textContent = `(${off})`;
  put($("area-table"), shown.length ? table(["Source", "Notice", "Where", { label: "Windows", how: shown.some((r) => r.a.expect) && "liftoff" }], shown, (r) => pickLive(r.key))
    : every.length ? muted("No live area matches the filters over the map.") : emptyNote(ES.LANES.areas, "live closure areas"));
  if (kept.length < every.length) {
    const b = el("button", "linkish small", listAll ? `List only the ${kept.length} that match the filters over the map` : `List all ${every.length}`); b.type = "button";
    b.addEventListener("click", () => { listAll = !listAll; liveTables(); });
    const p = el("p", "small muted", listAll ? `Listing all ${every.length} areas. ` : `Listing ${kept.length} of ${every.length} areas: the filters over the map apply. `);
    p.append(b);
    $("area-table").prepend(p);
  }
  if (off && !showOff()) $("area-table").append(muted(`${off} non-launch NOTAM${off === 1 ? " is" : "s are"} hidden (exercises, airdrops and the like): turn them on with "Non-launch NOTAMs" under the map's layers and filters. Missile firings have their own filter over the map.`));
  testTable();
  reportedTable();
  unlistedTable();
  routeTable();
  filingTables();
  pastWeek();
  folds("live");
}

/* Closures in missile test areas (launch/testareas.py, snap.tests.rows): whose area, when it is closed, the notices,
   and what GCAT lists as flown there since 2012. Where a closure lies, never that a test will occur. */
function testTable() {
  const t = snap.tests || {}, rows = (t.rows || []).map((r) => {
    const where = el("span");
    r.areas.forEach((a, i) => where.append(i ? " with " : "", mark(a.state), ` ${a.name}${a.host ? `, in ${countryName(a.host)}` : ""}`));
    const w = r.windows.slice(0, 2).map((x) => span(x.start, x.end)).join("; ") + (r.windows.length > 2 ? ` and ${r.windows.length - 2} more` : "");
    const n = r.notices[0];
    return { key: `live:${((snap.areas || [])[n.area_i[0]] || {}).id}:${n.area_i[0]}`, cells: [where,
      r.standing ? `In force to ${fmt(r.end, { time: false, year: true })}, next ${span(r.windows[0].start, r.windows[0].end)}` : w,
      r.notices.map((x) => x.key).join(", ") + (r.missile_text ? " (text says missile firing)" : ""),
      r.areas.map((a) => (r.areas.length > 1 ? a.name + ": " : "") + (a.precedent || "not read")).join("; ")] };
  });
  put($("test-table"), rows.length ? table(["Test area", "Closed", "Notices", "Flown there, by GCAT"], rows, (r) => pickLive(r.key))
    : emptyNote(ES.LANES.tests, "live NOTAM closures in listed missile test areas"));
  if (rows.length && t.gcat_at) $("test-table").append(muted(`GCAT as of ${fmt(t.gcat_at, { time: false, year: true })}.`));
  testClaims(t.claims || []);
}

/* Analysts' claims about missile tests (history/test_claims.json): by name, unverified, beside the closures and tied to none. */
function testClaims(claims) {
  const box = $("test-claims"), ul = el("ul", "small");
  box.textContent = "";
  if (!claims.length) return;
  for (const c of claims) {
    const li = el("li");
    li.append(el("b", "", c.by), ` on ${c.platform_name}, ${c.posted_utc ? "posted" : "posted no later than"} ${fmt(c.posted_utc || c.posted_by_utc)}. Unverified claim: ${c.claim}`);
    if (c.url) { const a = el("a", "", "Post"); a.href = c.url; a.rel = "noopener"; li.append(" ", a); }
    ul.append(li);
  }
  box.append(el("h3", "", "Analysts' claims, unverified"), ul);
}

/* Missile launches the neighbours reported after the fact (launch/reported.py, snap.reported): North Korea announces none. */
function reportedTable() {
  const es = (snap.reported || {}).events || [];
  const said = (e) => {
    const d = el("div");
    for (const r of e.reports) { const p = el("p", "small", r.text + " "), a = el("a", "", "Source"); a.href = r.url; a.rel = "noopener"; p.append(a); d.append(p); }
    if (!e.reports.length) d.append("No ministry report entered yet");
    return d;
  };
  put($("reported-table"), es.length ? table(["State", "First launch", "Reported by its neighbours", "Notices filed after it"],
    es.map((e) => ({ cells: [mark(e.state), (e.time_basis === "notice" ? "by " : "") + fmt(e.time), said(e),
      e.notices.map((n) => n.key).join(", ") || "None held"] })))
    : emptyNote(ES.LANES.notams, "missile launches reported in the past 30 days", "Ministry reports are entered by hand."));
}

// Closure with no listing (launch/unlisted.py): a closure and a schedule that shows nothing for it, never a launch.
// Its vehicle call (launch/repeats.py) is for the launch, if one comes.
// A row in a missile test area stays only where a launch to orbit could explain it too (unlisted.py), and says so.
const listedNote = (u) => (u.maybe_listed.length ? "None in this window. Dated only roughly: " + u.maybe_listed.join(", ") : "None listed")
  + (u.test_area ? `. Also in a missile test area: ${u.test_area.name}` : "");
function unlistedTable() {
  const us = snap.unlisted || [];
  put($("unlisted-table"), us.length ? table(["Nearest site", { label: "Distance (NM)", num: true }, "Window", "Notices", "Schedule", { label: "Vehicle call", how: "vehicle" }],
    us.map((u) => ({ u, cells: [LC.siteNote(u).text, LC.siteNote(u).nm ?? "—", fmt(u.start) + " to " + fmt(u.end, { date: false }) + (u.more_windows ? ` and ${u.more_windows} more` : ""),
      u.notices.map((n) => n.key).join(", "),
      listedNote(u),
      (LC.vehicleCall(u) || { short: "—" }).short] })),
    (r) => { if (byKey.has(r.u.id)) { pickLive(r.u.id); return; } const k = [...byKey.keys()].find((x) => x.startsWith("live:" + r.u.notices[0].key + ":")); if (k) pickLive(k); })
    : emptyNote(ES.LANES.matches, "closures near a launch site without a listed launch"));
}

// Route notices (launch/nms.py route_notice): launch-caused route closures with no area, beside the launch they may be
// for. Never on the map.
function routeTable() {
  const rs = snap.route_notices || [];
  const forCell = (r) => (r.for ? `${r.for.name || r.for.id}, NET ${netText(r.for.net, r.for.net_precision)}` : "No scheduled launch fits");
  const text = (r) => { const d = el("details", "small"); d.append(el("summary", "", (r.routes || []).join(", ") || "Text"), el("p", "", r.text || "")); return d; };
  put($("route-table"), rs.length ? table(["Notice", "State", "Kind", "Issued", "Window", "Routes and text", "May be for"],
    rs.map((r) => ({ cells: [`${r.number} ${r.fir || ""}`.trim(), mark(r.issuing_state), r.route_kind, fmt(r.issued), span(r.start, r.end), text(r), forCell(r)] })))
    : emptyNote(ES.LANES.notams, "route notices with a space-launch cause in force"));
}

// Hours as hours under two days, else days; a negative lag is "before".
const lagWords = (h) => { const a = Math.abs(h), t = a < 48 ? `${Math.round(a)} h` : `${(a / 24).toFixed(1)} days`; return h < 0 ? `${t} before` : `${t} after`; };

// How late each state files (launch/filinglag.py): downrange notices still to come on scheduled launches, and the
// history by site and state.
function filingTables() {
  const fl = snap.filing_lag || {}, ps = fl.pending || [], tab = fl.table || [];
  const rows = ps.flatMap((p) => p.expect.map((e) => ({ cells: [p.name, netText(p.net, p.net_precision), mark(e.state), (e.firs || []).join(", "),
    `usually ${lagWords(e.median_h)} the launching state's first notice (${e.seen} of ${e.launches} launches from this site)`,
    e.in ? "In" : "None seen yet"] })));
  put($("filing-table"), rows.length ? table(["Launch", "Scheduled", "State", "FIR", "Earlier launches", "This launch"], rows)
    : emptyNote(ES.LANES.filing, "scheduled launches with a launching state's notice and a downrange state that filed before from the site"));
  put($("filing-history"), tab.length ? table(["Site", "State", "FIR", { label: "Launches", num: true }, { label: "Filed for", num: true }, "Median", "Range"],
    tab.map((t) => ({ cells: [t.site, mark(t.state === "?" ? null : t.state), (t.firs || []).join(", "), t.launches, t.seen, lagWords(t.median_h), `${lagWords(t.min_h)} to ${lagWords(t.max_h)}`] })))
    : muted("No launch in the record has notices from more than one state with issue times."));
}

// Launches of the seven days to the last data read, newest first, each a link to its History record.
function pastWeek() {
  const rows = LP.pastWeek(ix.records, snap.generated_at);
  const name = (r) => { const a = el("a", "", r.label || r.payload || r.id); a.href = LP.historyHref(r); return a; };
  const result = (r) => {
    const s = el("span", "", (r.outcome || r.ll2_status || "Not reported").replace(/^./, (c) => c.toUpperCase()));
    if (r.provisional) { s.append(" "); s.append(el("span", "badge", "provisional")); }
    return s;
  };
  // Payloads as GCAT lists them; what each reached, and its path, is Orbit's (its launch row, by GCAT tag).
  const payloads = (r) => {
    const p = r.payloads || {}, box = el("span", "");
    if (!LP.inOrbit(r)) return box;
    if (!p.count) { box.textContent = "Not yet cataloged"; return box; }
    box.textContent = p.names.slice(0, 3).join(", ") + (p.count > 3 ? ` and ${p.count - 3} more` : "") + " ";
    { const a = el("a", "", "On Orbit"); a.href = ORBIT.launchRow(r.gcat); a.rel = "noopener"; box.append(a); }
    return box;
  };
  put($("past-table"), rows.length ? table(["Launched", "Launch", "Site", "Country", "Orbit", "Payloads", "Outcome"],
    rows.map((r) => ({ cells: [fmt(r.time), name(r), r.site || "", mark(r.actor), r.orbit || "", payloads(r), result(r)] })))
    : emptyNote(ES.LANES.flown, "launches in the past seven days"));
}

// Elsewhere today (tic-related.js from the hub): the countries of the pads with launches scheduled in the next 14
// days, strongest first: those with a launch that coincides with a live closure area, then by launches scheduled.
function related() {
  const box = $("tic-related");
  if (!box || !window.TicRelated) return;
  const up = upcomingRows();
  const matched = new Set((snap.matches || []).map((m) => m.launch));
  const score = new Map();
  up.forEach((u, i) => {
    const cc = u.pad_country || (u.provider_countries || [])[0];
    if (!cc) return;
    const s = score.get(cc) || { cc, m: 0, n: 0, i };
    s.m += matched.has(u.id) ? 1 : 0; s.n += 1;
    score.set(cc, s);
  });
  const ranked = [...score.values()].sort((a, b) => (b.m - a.m) || (b.n - a.n) || (a.i - b.i)).map((s) => s.cc);
  if (!ranked.length) return;
  const names = {};
  ranked.forEach((cc) => { names[cc] = countryName(cc); });
  window.TicRelated.render(box, { countries: ranked, here: "launch", names, level: 2 });
}

/* After a click on the map, bring the card it opened (#map-info, under the map) into view when it starts below the
   window, so the click visibly opens the card and does not only zoom the map. The card's top goes to 40% of the
   window's height, which keeps the lower part of the map, now fitted to the pick, in view above it. */
function cardInView() {
  const info = $("map-info");
  if (!info || !info.firstChild) return;
  const top = info.getBoundingClientRect().top;
  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (top > innerHeight - 80) scrollBy({ top: top - innerHeight * 0.4, behavior: still ? "auto" : "smooth" });
}

/* The selection on the map (mapctx.js relatedKeys): the picked item, and the closures tied to a launch or the
   launches tied to a closure, drawn over the rest, which dims. clearPick() takes it away with its card. */
const areaKeyOf = (i) => { const a = (snap.areas || [])[i]; return a ? "live:" + (a.key || a.id) + ":" + i : null; };
function highlight(key) {
  if (menu) menu.clear();
  if (map && map.select) map.select(MC.relatedKeys(key, byKey, areaKeyOf));
}
/* A flown launch's predicted path and flown track (flown.js), from data/scores.json: drawn on the map, the errors
   on its card. A later pick empties the card first, so an answer that comes late draws nothing. */
let scoresLoad = null;
const scoresJSON = () => (scoresLoad = scoresLoad || getJSON("data/scores.json").catch(() => { scoresLoad = null; return null; }));
function flownCard(box, r) {
  const slot = el("span"); box.append(slot);
  scoresJSON().then((scores) => {
    const c = FL.compare(FL.scoreFor(scores, r.id), { orbit: r.orbit, pad: r.pad });
    if (!c || !slot.isConnected || !map) return;
    slot.append(el("br"), el("b", "", "Predicted and flown: "), document.createTextNode(c.lines.join(" ")));
    const fc = FL.features(c);
    map.set("flown", fc);
    const pts = fc.features.flatMap((f) => f.geometry.coordinates);
    if (pts.length) map.fitCoords(pts.concat(r.pad ? [r.pad] : []));
  });
}
function clearPick() {
  openCard = null; openArea = null;
  $("map-info").textContent = "";
  if (map) map.set("flown", null);
  if (map && map.select) map.select(null);
}
let menu = null;

function pickLive(key) {
  const x = byKey.get(key);
  if (!x) return;
  if (map) map.set("flown", null);
  if (x.kind === "launch" || (x.kind === "pad" && x.r)) { launchCard(x.r); return; }
  if (x.kind === "unlisted") { unlistedCard(x.u); return; }
  if (x.kind === "mine") { openNote(x.n); return; }
  highlight(key);
  openCard = null; openArea = null;
  const box = $("map-info"); box.textContent = "";
  if (x.kind === "recent") {
    const r = x.r, a = el("a", "", "Open in History"); a.href = LP.historyHref(r);
    box.append(el("b", "", r.label || r.payload || r.id), document.createTextNode(` · launched ${fmt(r.time)} · ${[r.pad_name, r.site].filter(Boolean).join(", ")} · `),
      mark(r.actor), document.createTextNode(" · "), a);
    // The objects Orbit lists from it (GCAT's tag): a count and orbits with a link, or "Not yet catalogued".
    const objs = LP.orbitObjects(r);
    if (objs) {
      box.append(el("br"), document.createTextNode("In orbit: " + objs.text + " "));
      if (objs.catalogued) { const o = el("a", "", "On Orbit"); o.href = ORBIT.launchRow(r.gcat); o.rel = "noopener"; box.append(o); }
    }
    flownCard(box, r);
    // Its closures whose notices are still open (live.mark_flown), each opening its card, drawn or not.
    const still = (snap.areas || []).map((y, i) => [y, i]).filter(([y]) => (y.flown || []).some((f) => f.ll2 && f.ll2 === r.ll2));
    if (still.length) {
      box.append(el("br"), document.createTextNode(`Closures still open from this launch (${still.length}): `));
      still.forEach(([y, i], n) => {
        const b = el("button", "linkish", y.key || y.id); b.type = "button";
        b.addEventListener("click", () => pickLive("live:" + (y.key || y.id) + ":" + i));
        box.append(...(n ? [document.createTextNode(", "), b] : [b]));
      });
    }
    return;
  }
  if (x.kind === "stack") {
    box.append(el("b", "", `${x.keys.length} launches at this pad`));
    x.keys.forEach((k) => {
      const y = byKey.get(k); if (!y) return;
      const b = el("button", "linkish", y.kind === "recent" ? (y.r.label || y.r.payload || y.r.id) : ((y.r && y.r.label) || y.u.name)); b.type = "button";
      b.addEventListener("click", () => pickLive(k));
      box.append(el("br"), document.createTextNode(y.kind === "recent" ? `Launched ${fmt(y.r.time)}: ` : `Scheduled, NET ${netText(y.u.net, y.u.net_precision)}: `), b);
    });
    return;
  }
  if (x.kind === "pad") {
    box.append(el("b", "", x.u.name), document.createTextNode(` · NET ${netText(x.u.net, x.u.net_precision)} · ${x.u.pad || ""}, ${x.u.location || ""} · `), mark((x.u.provider_countries || [])[0]));
    return;
  }
  areaCard(key, x, null);
  map.fit({ type: "FeatureCollection", features: [poly(x.a.ring, {})] });
  // false: read, and no record for this notice (or the file failed); the card then says so.
  if (x.a.source === "faa-nms") nmsNotices().then((ns) => LC.nmsRecord(ns, x.a) || false, () => false).then((full) => { if (openArea === key) areaCard(key, x, full); });
}

/* NOTAMs' full records (data/nms-closures.json, about 0.5 MB), read on the first click on a NOTAM area. */
let nmsLoad = null, openArea = null;
const nmsNotices = () => (nmsLoad = nmsLoad || getJSON("data/nms-closures.json").then((d) => d.notices || []).catch((err) => { nmsLoad = null; throw err; }));

/* A live area's card (livecard.js areaCard): windows, altitude, issuer, shape basis, the launches whose path it is
   on, and the notice's own text when it has been read. */
function areaCard(key, x, full) {
  openArea = key;
  if (!full) highlight(key);
  const a = x.a, c = LC.areaCard(a, full || null, srcLabel(a)), box = $("map-info"), card = el("div", "launch-card"), dl = el("dl", "facts");
  const head = el("h3", "", c.title);
  card.appendChild(head);
  if (a.label && a.source !== "cordon-navwarn" && !c.text) card.appendChild(el("p", "small", a.label));
  if (a.off_live) card.appendChild(el("p", "small badge-warn", `Not a launch notice (${a.off_live}): it matches no launch.`));
  const fact = (k, v, how) => { const d = el("dd"); if (v instanceof Node) d.appendChild(v); else d.textContent = v; const t = el("dt", "", k); if (how) t.append(" ", MV.howLink(how)); dl.append(t, d); };
  if (c.windows.length) fact(c.windows.length + c.more === 1 ? "Window" : "Windows", c.windows.map((w) => span(w.start, w.end)).join("; ") + (c.more ? ` and ${c.more} more` : ""));
  else fact("Window", "none read from the notice: see its text");
  // notam.schedule_faults: the notice's times were not read in full (a period may be missing above).
  if ((a.read_faults || []).length) fact("Times read", "Not in full: " + a.read_faults.map((f) => f.why).join("; ") + ". See the notice's text.");
  c.facts.forEach(([k, v]) => fact(k, v));
  // Reentry and space debris (layers.js reentryPart): which of the two the notice's words say.
  const part = LY.reentryPart(a);
  if (part) fact(part === "disposal" ? "Upper-stage disposal" : "Reentry or debris", part === "disposal" ? LC.disposalText(a.disposal)
    : part === "reentry" ? "The notice says reentry."
    : "The notice says space debris or falling debris: a stage falling during a launch or something reentering (it mostly does not say which).");
  // Tied to a launch while it was scheduled, and that launch has flown (live.mark_flown).
  (a.flown || []).forEach((f) => fact("Launch flown", `${f.name || f.ll2} launched ${fmt(f.time)}. This closure was tied to it `
    + "while it was scheduled. Its notice is still open (backup days or a long window), so the map leaves it out unless "
    + "Standing \u201cFlown, notice still open\u201d is on."));
  const row = (snap.unlisted || []).find((u) => (u.notices || []).some((n) => n.key === (a.key || a.id)));
  if (row) {
    fact("Launch listed", row.site ? `${listedNote(row)} (${row.site})` : listedNote(row));
    if (!row.site) fact("Site", LC.siteNote(row).text);
    if (row.long) fact("Window over 6 h", `Shown because the area fits ${row.site}'s history in place: ${row.long}.`);
    const again = LC.repeatNote(row), call = LC.vehicleCall(row);
    if (LC.launchCall(row)) fact("Launch's call", LC.launchCall(row), "closure_calls");
    if (again) fact("Area used before", usedBefore(again));
    if (call) fact("Vehicle call", call.text, "vehicle");
    if (LC.estimates([row]).length) {
      const b = el("button", "linkish", `Estimated path from ${row.site}`); b.type = "button";
      b.addEventListener("click", () => unlistedCard(row));
      fact("Estimate", b);
    }
  }
  if (a.source === "faa-nms") fact("Kept", (KEPT[a.kept] || a.kept) + (a.expect ? "; " + padText(a) : ""), a.expect ? "liftoff" : null);
  if (a.test_area) fact("Test area", a.test_area.listed
    ? `${a.test_area.name}, also a launch site: the listed launch ${a.test_area.listed} fits this closure`
    : `closure in a missile test area: ${a.test_area.name} (${a.test_area.state}${a.test_area.host ? ", in " + a.test_area.host : ""}); not a statement that a test will occur`);
  if (a.pair) fact("Paired closure", `closed over the same window as ${a.pair.with.join(", ")} (test areas ${a.pair.areas.join(" and ")}): a launch site and impact area closing together, not a statement that a test will occur`);
  (x.launches || []).forEach((r) => {
    const b = el("button", "linkish", r.label); b.type = "button";
    b.addEventListener("click", () => launchCard(r));
    fact("On the path of", b);
  });
  card.append(dl, notes.section(areaNoteCtx(a, x)));
  if (c.text) { const d = el("details", "notam"); d.open = true; d.append(el("summary", "", "The notice's text"), el("pre", "", c.text)); card.appendChild(d); }
  else if (a.source === "faa-nms") card.appendChild(el("p", "small muted", full === false ? "The notice's full text could not be read here." : "Reading the notice's full text…"));
  const links = el("p", "small");
  if (c.link) { const l = el("a", "", c.link.label); l.href = c.link.href; l.rel = "noopener"; links.append(l, document.createTextNode(" · ")); }
  // A reentry area: Orbit's predicted reentries of objects in orbit, a cross-reference (not matched to this area).
  if (OL.isReentry(a, full)) {
    const r = el("a", "", "Predicted reentries on Orbit"); r.href = OL.DECAY_URL; r.rel = "noopener";
    r.title = "Orbit's list of objects predicted to reenter (not matched to this area)";
    links.append(r, document.createTextNode(" · "));
  }
  // Same closures (same.js): History's past launches with a notice area centred within SIG_NM of this one's centre.
  if (a.ring && a.ring.length >= 3) {
    const h = el("a", "", "Past launches with notices here");
    h.href = "#history?" + new URLSearchParams({ st: "launched", near: SM.write([SM.centroid(a.ring)]) }).toString();
    h.title = `Launches in History with a notice area whose centre lies within ${SM.SIG_NM} NM of this area's centre`;
    links.append(h);
  }
  card.appendChild(links);
  if (a.source === "faa-nms") card.appendChild(el("p", "small muted", (snap.nms || {}).source_note || ""));
  box.replaceChildren(card);
}

/* The card for a closure with no listed launch that earlier launches' areas place (launch/unlistedpath.py): where a
   launch would fly from and on what heading, the calls, the window, the earlier launches and the far areas joined. */
function unlistedCard(u) {
  highlight(u.id);
  openCard = null; openArea = null;
  const box = $("map-info"), card = el("div", "launch-card"), dl = el("dl", "facts");
  const fact = (k, v, how) => { if (v === null || v === undefined || v === "") return; const d = el("dd"); if (v instanceof Node) d.appendChild(v); else d.textContent = v; const t = el("dt", "", k); if (how) t.append(" ", MV.howLink(how)); dl.append(t, d); };
  const head = el("h3", "", `Closure with no listed launch: ${u.site || "site unclear"}`);
  if (u.estimate && u.estimate.actor) head.append(" ", mark(u.estimate.actor));
  card.append(head, el("p", "small", "Estimated from the earlier launches that used these closure areas. It does not say a launch is coming: closures are also issued for tests and other activity, and some are cancelled."));
  fact("Window", fmt(u.start) + " to " + fmt(u.end, { date: false }) + (u.more_windows ? ` and ${u.more_windows} more` : ""));
  fact("Launch listed", listedNote(u));
  fact("Launch's call", LC.launchCall(u), "closure_calls");
  LC.estimateFacts(u).forEach(([k, v]) => fact(k, v));
  const call = LC.vehicleCall(u), pay = LC.payloadCall({ call: u.call });
  if (call) fact("Vehicle call", call.text, "vehicle");
  if (pay) fact("Payload call", pay.text, "payload_series");
  const again = LC.repeatNote(u);
  if (again) fact("Area used before", usedBefore(again));
  if (u.flown) fact("Launch flown", `${u.flown.label || u.flown.id} launched ${fmt(u.flown.time)} (GCAT), inside this closure's window: the map no longer draws the estimate.`);
  const ns = el("span");
  (u.notices || []).forEach((n, j) => {
    const i = (snap.areas || []).findIndex((a) => (a.key || a.id) === n.key);
    const b = el("button", "linkish", n.key); b.type = "button";
    if (i >= 0) b.addEventListener("click", () => pickLive("live:" + n.key + ":" + i)); else b.disabled = true;
    ns.append(...(j ? [document.createTextNode(", "), b] : [b]));
  });
  fact("Notices", ns);
  card.append(dl, notes.section(rowNoteCtx(u)));
  box.replaceChildren(card);
  // The view: the drawn path and the row's own areas (far areas downrange would widen it to half the globe).
  if (map && LC.estimates([u]).length) {
    const own = (snap.areas || []).filter((a) => (u.notices || []).some((n) => n.key === (a.key || a.id) && !n.downrange) && (a.ring || []).length >= 3);
    map.fit({ type: "FeatureCollection", features: [{ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: N.estimatedLine(u.estimate.pad, u.estimate.path) } },
      ...own.map((a) => poly(a.ring, {}))] });
  }
}

/* ---------- the reader's own assessments (mynotes.js, notecard.js): in this browser only ---------- */
const rowOfArea = (a) => (snap.unlisted || []).find((u) => (u.notices || []).some((n) => n.key === (a.key || a.id)));
const areasOf = (keys) => (snap.areas || []).flatMap((a, i) => (keys.includes(a.key || a.id) && (a.ring || []).length >= 3 ? [i] : []));
// The areas a line is drawn through: a row's own, without the far ones joined under its ground track.
const lineKeys = (keys) => {
  const far = new Set((snap.unlisted || []).flatMap((u) => (u.notices || []).filter((n) => n.downrange).map((n) => n.key)));
  const near = keys.filter((k) => !far.has(k));
  return near.length ? near : keys;
};
const pathAreas = (r) => ((r.live || {}).closures || []).filter((c) => c.role === "path").map((c) => c.i);
const callShort = (c) => (!c ? "" : c.made ? c.value : callWord(c.state));
function closureCtx(keys, start, end, launch) {
  return { about: { kind: "closure", keys, label: keys[0] + (keys.length > 1 ? ` and ${keys.length - 1} more` : ""), start, end },
    areas: areasOf(lineKeys(keys)).map((i) => snap.areas[i]), launch };
}
const rowNoteCtx = (u) => closureCtx(u.notices.map((n) => n.key), u.start, u.end,
  { site: LC.siteNote(u).short, vehicle: callShort((u.call || {}).vehicle), payload: callShort((u.call || {}).payload_series) });
function areaNoteCtx(a, x) {
  const row = rowOfArea(a), w = (a.windows || [])[0] || {}, on = (k) => uniq((x.launches || []).map((r) => r[k])).join("; ");
  return row ? rowNoteCtx(row) : closureCtx([a.key || a.id], w.start, w.end, { site: on("site"), vehicle: on("vehicle"), payload: on("payload") });
}
const launchNoteCtx = (r) => ({ about: { kind: "launch", ll2: r.ll2, record: r.id, label: r.label, start: r.time },
  areas: pathAreas(r).map((i) => snap.areas[i]), launch: { site: r.site, vehicle: r.ll2_vehicle || r.vehicle, payload: r.payload } });
/* Where a note's closure or launch is now: { at: its areas' places in snap.areas, r: the scheduled launch }, or null
   once the closure has ended or the launch has left the schedule. */
function noteTarget(n) {
  if (n.about.kind === "launch") {
    const r = upcomingRecs().find((x) => NT.forLaunch([n], x));
    return r ? { r, at: pathAreas(r) } : null;
  }
  const at = areasOf(lineKeys(n.about.keys));
  return at.length ? { at } : null;
}
const notes = NC.setup({ el, fmt, sites: () => ix.sites, changed: (n) => {
  redraw();
  const x = n && byKey.get("mine:" + n.id), t = x && noteTarget(n);
  if (t && map) map.fit({ type: "FeatureCollection", features: [...liveM.mine.features.filter((f) => f.properties.key === "mine:" + n.id), ...t.at.map((i) => poly(snap.areas[i].ring, {}))] });
} });
function openNote(n) {
  const t = noteTarget(n);
  if (t && t.r) { launchCard(t.r); return; }
  if (t) { pickLive(areaKeyOf(t.at[0])); return; }
  // Ended or flown: the note on a card of its own, with the launch's record where it has one.
  clearPick();
  const card = el("div", "launch-card"), r = flownOf(n);
  card.append(el("h3", "", n.about.label), el("p", "small", r ? `Launched ${fmt(r.time)}. ` : n.about.kind === "launch" ? "This launch is no longer on the schedule Launch reads."
    : `This closure is no longer on the map${n.about.end ? `. Its window ended ${fmt(n.about.end)}` : ""}.`));
  if (r) { const a = el("a", "", "Open in History"); a.href = LP.historyHref(r); card.lastChild.append(a); }
  card.append(notes.section({ about: n.about, areas: [], launch: r ? { site: r.site, vehicle: r.vehicle, payload: r.payload } : null }));
  $("map-info").replaceChildren(card);
}
const flownOf = (n) => (n.about.kind === "launch" ? ix.records.find((r) => r.status === "launched" && NT.forLaunch([n], r)) : null);
function notesTable() {
  const list = NT.load().sort((a, b) => b.changed.localeCompare(a.changed));
  put($("notes-table"), list.length ? table(["About", "Launch site", "Vehicle", "Payload", "Confidence", "Now", "Saved"], list.map((n) => {
    const r = flownOf(n);
    return { n, cells: [n.about.label, n.site || "—", n.vehicle || "—", n.payload || "—", n.sure || "—",
      noteTarget(n) ? "Open" : r ? `Launched ${fmt(r.time)}` : "Ended", fmt(n.changed)] };
  }), (x) => { openNote(x.n); cardInView(); }) : muted("None yet."));
  $("notes-export").disabled = $("notes-clear").disabled = !list.length;
}
function notesSetup() {
  const fill = (id, xs) => { const d = el("datalist"); d.id = id; xs.forEach((x) => d.append(new Option(x))); document.body.append(d); };
  fill("note-sites", ix.sites.map((s) => s.name).sort((a, b) => a.localeCompare(b)));
  fill("note-vehicles", uniq(ix.records.map((r) => r.vehicle)).filter((v) => v !== "Not known").sort((a, b) => a.localeCompare(b)));
  const say = (t) => { $("notes-msg").textContent = t; };
  $("notes-export").addEventListener("click", () => {
    const a = el("a"); a.href = URL.createObjectURL(new Blob([NT.toFile(NT.load())], { type: "application/json" }));
    a.download = "launch-assessments.json"; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  });
  $("notes-import").addEventListener("change", async (ev) => {
    const f = ev.target.files && ev.target.files[0]; ev.target.value = "";
    if (!f) return;
    try {
      const got = NT.merge(NT.load(), NT.fromFile(await f.text()));
      if (got.list.length > NT.LIMIT) { say(`That would make ${got.list.length} assessments, and this browser keeps ${NT.LIMIT}. Nothing was imported.`); return; }
      if (!NT.store(got.list)) { say("This browser would not save: its storage is off or full."); return; }
      say(`${got.changed} assessment${got.changed === 1 ? "" : "s"} added or updated.`); redraw();
    } catch (err) { say("Could not read that file: " + err.message + "."); }
  });
  $("notes-clear").addEventListener("click", () => {
    if (!confirm("Remove every assessment from this browser? Export them first to keep a copy.")) return;
    NT.store([]); clearPick(); redraw(); say("Removed.");
  });
}

/* livecard.js repeatNote() as a line: the areas, then each earlier launch linked to History. */
function usedBefore(again) {
  const s = el("span", "", `${again.areas.join(", ")} ${again.areas.length > 1 ? "repeat areas" : "repeats the area"} of ${again.n} earlier launch${again.n === 1 ? "" : "es"} from this site: `);
  again.launches.forEach((d, i) => { const a = el("a", "", d.name); a.href = LP.historyHref(d); s.append(i ? "; " : "", a, ` (${fmt(d.time, { time: false, year: true })})`); });
  if (again.more) s.append(`; and ${again.more} more`);
  return s;
}

/* The card for a scheduled launch: what is scheduled, how the path was estimated, and each closure that coincides. */
function launchCard(r, fit = true) {
  highlight(byKey.has("path:" + r.id) ? "path:" + r.id : "pad:" + r.ll2);
  openCard = r; openArea = null;
  const box = $("map-info"), u = scheduled(r) || {}, card = el("div", "launch-card"), dl = el("dl");
  const fact = (k, v, how) => { if (v === null || v === undefined || v === "") return; const d = el("dd"); if (v instanceof Node) d.appendChild(v); else d.textContent = v; const t = el("dt", "", k); if (how) t.append(" ", MV.howLink(how)); dl.append(t, d); };
  const head = el("h3", "", r.label); head.append(" ", mark(r.actor));
  card.appendChild(head);
  fact("Vehicle", r.ll2_vehicle || r.vehicle);
  const vcall = LC.listedVehicleCall(r);
  if (vcall) fact("Vehicle call", vcall.text, "vehicle");
  fact("Payload", r.payload);
  const again = LC.repeatNote(r), call = LC.payloadCall(r);
  if (again) fact("Area used before", usedBefore(again));
  if (call) fact("Payload call", call.text, "payload_series");
  const said = LC.claimsNote(r, fmt);
  if (said) {   // every public claim on file, beside Launch's own call (launch/claimcall.py show())
    const ul = el("ul", "plain");
    said.lines.forEach((x) => {
      const li = el("li", "", x.text);
      if (x.href) { const a = el("a", "", "source"); a.href = x.href; a.rel = "noopener"; li.append(" ", a); }
      ul.appendChild(li);
    });
    if (said.differ) ul.appendChild(el("li", "small muted", "The claims name different series; all are listed."));
    fact("Public claims", ul, "payload_series");
  }
  fact("NET", netText(r.time, r.net_precision) + (r.ll2_status ? ` · ${r.ll2_status}` : ""));
  if (u.window_start && u.window_end) fact("Window", span(u.window_start, u.window_end));
  const backupSlot = document.createComment("backup window");   // filled from the change log, below
  dl.appendChild(backupSlot);
  if (r.swx && r.swx.kind === "forecast") fact("Space weather (NOAA forecast)", LC.swxText(r.swx, fmt));
  const lift = LC.liftoffNote(r, snap, fmt, span);
  if (lift) fact("Expected liftoff", lift.text, "liftoff");
  fact("Pad", [r.pad_name, r.site].filter(Boolean).join(", "));
  const cl = (r.live || {}).closures || [];
  const sourceNames = [...new Set(cl.map((c) => SRC_LABEL[c.source] || c.source))];
  fact("Sources", ["Schedule: Launch Library 2", ...(sourceNames.length ? ["closures: " + sourceNames.join(", ")] : [])].join("; "));
  fact("Path", LP.pathText(r), "path");
  if (cl.length) {
    const ul = el("ul", "plain lc-areas");
    cl.forEach((c) => {
      const a = (snap.areas || [])[c.i];
      const li = el("li"), b = el("button", "linkish", c.area + (a && /^[A-Z]$/.test(a.label || "") ? ` area ${a.label}` : "")); b.type = "button";
      if (a) b.addEventListener("click", () => map.fit({ type: "FeatureCollection", features: [poly(a.ring, {})] }));
      const role = c.role === "path" ? "on the path" : c.role === "pad" ? "at the pad" : "not on the path: " + c.why;
      const stage = c.stage ? ` · likely ${c.stage.role} (zone ${c.stage.zone} of ${c.stage.of})` : "";
      li.append(b, document.createTextNode(` · ${c.level}${c.named ? ", names it" : ""} · ${c.azimuth}° / ${whole(c.nm)} NM · ${span(c.window[0], c.window[1])} · ${role}${stage}`));
      if (c.stage) li.title = "Likely role: " + c.stage.basis + ". History, not a finding that the area is for this launch.";
      ul.appendChild(li);
    });
    fact("Closures", ul, cl.some((c) => c.stage) ? "stage_roles" : "notice_tie");
  }
  const inc = (r.live || {}).inclination;
  if (inc) fact("Inclination", `About ${inc.inc}° (${inc.lo}–${inc.hi}°), read from its closure areas. Basis: ${inc.basis}.`, "inclination");
  const plane = LC.planeNote(r, snap);
  if (plane) fact("Orbit plane", plane, "node_time");
  if (LP.hasLivePath(r)) fact("Onward", TK.words(TK.onward(N.estimatedLine(r.pad, r.path), { orbit: r.orbit, ...LP.trackInc(r) })).replace(/^Onward ground track, modelled: /, "Modelled ground track: "));
  card.append(dl, notes.section(launchNoteCtx(r)));
  const cmp = compareRow(r);
  if (cmp) card.appendChild(cmp);
  const more = el("a", "", "Open in History"); more.href = LP.historyHref(r);
  card.append(el("p", "small muted", "A closure on the path coincides with the launch in time and place. That does not show it is for this launch. "));
  card.lastChild.appendChild(more);
  // Its change log (changelog.js), read on the first card that shows one; the review list comes first.
  CL.load(getJSON).then((doc) => {
    if (openCard !== r || !card.isConnected) return;
    const entry = CL.entryFor(doc, r), b = CL.backupOnFile(entry, r.time, new Date().toISOString());
    if (b) {
      const d = el("dd", "", `${fmt(b.open)} (opening), from the FAA operations plan sent ${fmt(b.sent)} `), a = el("a", "", "source");
      a.href = b.href; a.rel = "noopener";
      d.appendChild(a);
      backupSlot.before(el("dt", "", "Backup window on file"), d);
    }
    CL.render(card, entry, fmt);
  }).catch(() => {});
  box.textContent = ""; box.appendChild(card);
  if (fit && map && (LP.hasLivePath(r) || LP.hasEstimate(r))) {
    const onPath = cl.filter((c) => c.role === "path" && (snap.areas || [])[c.i]).map((c) => poly(snap.areas[c.i].ring, {}));
    map.fit({ type: "FeatureCollection", features: [{ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: N.estimatedLine(r.pad, r.path) } }, ...onPath] });
  }
}

/* "Compare with past launches" for a scheduled launch: links that open History on the past launches that share
   its site, vehicle, variant, orbit or programme, with this launch selected so its path is drawn over theirs. The
   count is of launches flown since the history begins. The pad link needs GCAT's pad code on the scheduled launch
   (pads.py learns it from flown launches), and is by site and code, since a code such as LC1 is a pad at many
   sites. The variant is GCAT's name for the newest flown launch of the same vehicle; the link also takes Launch
   Library 2's name for this launch's own variant, so the scheduled launch is in the list it opens. */
function compareRow(r) {
  const past = ix.records.filter((x) => x.status === "launched");
  const chips = [], seen = new Set();
  const add = (label, params, test, title) => {
    const n = past.filter(test).length, k = JSON.stringify(params);
    if (!n || seen.has(k)) return;
    seen.add(k);
    const a = el("a", "chip-link", label); a.append(" ", el("span", "n", whole(n)));
    a.href = "#history?" + new URLSearchParams({ st: "launched|upcoming", ...params, from: "", sel: r.id }).toString();
    a.title = title || `${whole(n)} past launch${n === 1 ? "" : "es"} in History, with this launch selected`;
    chips.push(a);
  };
  const orb = r.orbit && r.orbit !== "Not known" ? r.orbit : "";
  if (r.site) add(r.site, { site: r.site }, (x) => x.site === r.site);
  if (r.vehicle) add(r.vehicle, { veh: r.vehicle }, (x) => x.vehicle === r.vehicle);
  if (r.pad_code && r.site) add(`Pad ${r.pad_code}, ${r.site}`, { pd: `${r.site} · ${r.pad_code}` }, (x) => x.site === r.site && x.pad_code === r.pad_code,
    "Past launches from this pad (GCAT's pad code), with this launch selected");
  if (r.vehicle && r.site) add(`${r.vehicle} from ${r.site}`, { veh: r.vehicle, site: r.site }, (x) => x.vehicle === r.vehicle && x.site === r.site);
  const newest = past.filter((x) => x.vehicle === r.vehicle && x.gcat_vehicle).sort((a, b) => ((a.time || "") < (b.time || "") ? 1 : -1))[0];
  if (newest && newest.gcat_vehicle !== r.vehicle) add(`Variant ${newest.gcat_vehicle}`, { gv: [newest.gcat_vehicle, r.ll2_vehicle].filter(Boolean).join("|") }, (x) => x.gcat_vehicle === newest.gcat_vehicle,
    `GCAT's name for the newest ${r.vehicle} flown; Launch Library 2 lists this launch as ${r.ll2_vehicle || r.vehicle}`);
  if (orb && r.site) add(`${orb} from ${r.site}`, { orb, site: r.site }, (x) => x.orbit === orb && x.site === r.site);
  if (orb && r.vehicle) add(`${r.vehicle} to ${orb}`, { orb, veh: r.vehicle }, (x) => x.orbit === orb && x.vehicle === r.vehicle);
  (r.programmes || []).slice(0, 2).forEach((p) => add(p, { prog: p }, (x) => (x.programmes || []).includes(p)));
  if (r.mtype && r.site) add(`${r.mtype} from ${r.site}`, { mt: r.mtype, site: r.site }, (x) => x.mtype === r.mtype && x.site === r.site);
  if (!chips.length) return null;
  const box = el("p", "cmp-row small");
  box.append(el("span", "qf-k", "Compare with past launches"), ...chips);
  return box;
}

/* The upcoming-launch board (board.js): the map's country, how-far-ahead, site and launch choices apply. */
function board() {
  const now = nowIso(), only = LY.focus(lay, upcomingRecs(), snap.matches, snap.areas), all = BD.boardRows(ix.records, sched), wins = winMap();
  const rows = all.filter((x) => (!only || only.launches.has(x.r.ll2)) && LY.launchShown(x.actor, x.net, lay, now, x.precision, LY.launchKinds(x.r), !!x.r.isNew, x.r.provider || "", wins.get(x.r.ll2) || null));
  const moved = (x) => {
    const s = el("span", "", BD.moveText(x));
    if (x.lastMove) s.append(el("br"), el("span", "muted small", BD.seenText(x.lastMove, fmt)));
    return s;
  };
  put($("board-table"), rows.length ? table(["NET", "Launch", "Country", "Site", "Status", "NET moved", "Live closures"],
    rows.map((x) => ({ x, cells: [netText(x.net, x.precision), x.r.isNew ? withTag(x.r.label) : x.r.label, mark(x.actor), x.site, x.status, moved(x), BD.closureText(x)] })),
    (row) => { launchCard(row.x.r); const c = $("map-card"); if (c.scrollIntoView) c.scrollIntoView({ block: "start" }); })
    : all.length ? muted("No scheduled launch matches the map's filters.") : emptyNote(ES.LANES.schedule, "launches scheduled in the next 14 days"));
  if (rows.length && rows.length < all.length) $("board-table").append(muted(`${all.length - rows.length} more hidden by the map's filters.`));
  folds("board-card");
}

/* Layers and filters (layers.js, menu.js): the controls show `lay`; a change redraws the map and the board and
   rewrites the Live tab's address. A bare #live (the tab link) keeps the current choice. */
const siteNames = () => [...new Set([...upcomingRecs().map((r) => r.site), ...LP.pastWeek(ix.records, snap.generated_at).map((r) => r.site),
  ...(snap.areas || []).map((a) => (a.expect || {}).site)].filter(Boolean))].sort((a, b) => a.localeCompare(b));
// The site and launch lists come from this run's data, and the launch times follow the viewer's time zone.
const ISS_NAME = { nav: "Navigational warnings (NGA)", none: "No issuing state given" };
const issName = (v) => (v.startsWith("fir:") ? `FIR ${v.slice(4)}` : ISS_NAME[v] || countryName(v));
const uniq = (xs) => [...new Set(xs.filter(Boolean))];
const upLists = () => {
  const ups = upcomingRecs(), areas = (snap.areas || []).filter((a) => !offHidden(a));
  return { veh: uniq(ups.map(LY.vehOf)), orb: uniq(ups.map((r) => r.orbit || "Not known")), pad: uniq(ups.map(LY.padOf)),
    iss: uniq(areas.map(LY.issuer)), fir: uniq(areas.map(LY.firOf)), site: siteNames(), prov: provNames(),
    launch: upcomingRecs().filter((r) => r.ll2).sort((a, b) => ((a.time || "") < (b.time || "") ? -1 : 1)).map((r) => r.ll2) };
};
/* What menu.js counts over: every live area, the scheduled launches, the past week's. */
function menuCtx() {
  const tied = LP.tiedAreas(upcomingRecs()), recs = upcomingRecs();
  return { now: nowIso(), records: recs, matches: snap.matches, unlisted: unlistedKeys(), vp: vehProv(), calls: provCalls(),
    areas: (snap.areas || []).map((a, i) => ({ a, i, launches: tied.get(i) || [] })),
    launches: upcomingRows().map((u) => { const r = recs.find((x) => x.ll2 === u.id) || null; return { id: u.id, actor: (r && r.actor) || (u.provider_countries || [])[0], net: u.net, precision: u.net_precision, rec: r, isNew: isNewLaunch(u.id), provider: (r && r.provider) || u.provider || "",
      win: u.window_start && u.window_end ? { start: u.window_start, end: u.window_end } : null }; }),
    recent: LP.pastWeek(ix.records, snap.generated_at) };
}
let facetN = {};
const launchName = (id) => { const r = upcomingRecs().find((x) => x.ll2 === id); return r ? r.label : id; };
/* The selects, each choice with its count (menu.js facets) under the other choices as they stand. A choice that
   would keep nothing stays listed, marked with its 0. */
function pickOptions() {
  const lists = upLists(), n = facetN;
  const opt = (v, t) => new Option(t, v);
  const fill = (id, opts, value) => { const el = $(id); el.replaceChildren(...opts); el.value = value; if (el.value !== value) el.value = ""; };
  const ln = (c) => (c ? c.launches : 0), an = (c) => (c ? c.areas : 0);
  const launchOpts = (k, every, name = (v) => v) => [opt("", `${every} (${ln(n[`${k}-`])})`),
    ...lists[k].slice().sort((a, b) => name(a).localeCompare(name(b))).map((v) => opt(v, `${name(v)} (${ln(n[`${k}-${v}`])})`))];
  fill("layers-pad", launchOpts("pad", "every pad"), lay.pad);
  fill("layers-veh", launchOpts("veh", "every vehicle"), lay.veh);
  fill("layers-orb", launchOpts("orb", "every orbit"), lay.orb);
  // A site counts its launches, and its closures when no launch from it is listed (a closure's timing note names it).
  fill("layers-site", [opt("", `every site (${ln(n["site-"])})`), ...lists.site.map((v) => {
    const c = n[`site-${v}`] || { areas: 0, launches: 0 };
    return opt(v, `${v} (${c.launches || !c.areas ? c.launches : MN.countWords({ areas: c.areas })})`);
  })], lay.site);
  fill("layers-launch", [opt("", `every launch (${ln(n["launch-"])})`), ...lists.launch.map((id) => {
    const r = upcomingRecs().find((x) => x.ll2 === id), c = n[`launch-${id}`];
    return opt(id, `${netText(r.time, r.net_precision)}: ${r.label} (${an(c)} closure${an(c) === 1 ? "" : "s"})`);
  })], lay.launch);
  const iss = document.createElement("optgroup"), fir = document.createElement("optgroup");
  iss.label = "Issuing state"; fir.label = "Flight information region (FIR)";
  iss.append(...lists.iss.slice().sort((a, b) => issName(a).localeCompare(issName(b))).map((v) => opt(v, `${issName(v)} (${an(n[`iss-${v}`])})`)));
  fir.append(...lists.fir.slice().sort().map((v) => opt("fir:" + v, `${v} (${an(n[`iss-fir:${v}`])})`)));
  fill("layers-iss", [opt("", `anyone (${an(n["iss-"])})`), iss, ...(lists.fir.length ? [fir] : [])], lay.iss);
  fill("layers-open", LY.OPEN.map((v) => opt(v, `${MN.OPEN_NAME[v].replace(/^./, (c) => c.toUpperCase())} (${an(n[`open-${v}`])})`)), lay.open);
  fill("layers-stage", ["", ...Object.keys(LY.STAGE)].map((v) => opt(v, `${v ? MN.STAGE_NAME[v].replace(/^./, (c) => c.toUpperCase()) : "Any"} (${an(n[`stage-${v}`])})`)), lay.stage);
}
/* The chips (menu.js CHIPS): a body that hides or shows, and an "only" button. */
function chipsBuild() {
  document.querySelectorAll("#map-card [data-chips]").forEach((box) => {
    // The provider chips follow this run's schedule: rebuilt when its providers change.
    const rows = box.dataset.chips === "prov" ? MN.provChips(provNames()) : MN.CHIPS[box.dataset.chips], sig = rows.map((r) => r[1]).join("|");
    if (box.childElementCount && box.dataset.sig === sig) return;
    box.dataset.sig = sig;
    box.replaceChildren();
    rows.forEach(([dim, val, label, title]) => {
      const c = el("span", "tri"), main = el("button", "tri-main"), only = el("button", "tri-only", "only");
      c.dataset.dim = dim; c.dataset.val = val; c.dataset.row = box.dataset.chips;
      main.type = only.type = "button";
      main.append(el("span", "tri-mark"), document.createTextNode(label + " "), el("span", "n"));
      main.dataset.title = title;
      only.setAttribute("aria-label", `Show only: ${label}`);
      c.append(main, only);
      box.append(c);
    });
  });
}
function chipsShow() {
  document.querySelectorAll("#map-card .tri").forEach((c) => {
    const st = MN.chipState(lay, c.dataset.dim, c.dataset.val), k = c.dataset.row === "kind" ? `kind-${c.dataset.dim}` : `${c.dataset.dim}-${c.dataset.val}`;
    const cnt = facetN[k], label = c.querySelector(".tri-main").dataset.title;
    c.dataset.state = st;
    c.querySelector(".tri-main").setAttribute("aria-pressed", st === "hide" ? "false" : "true");
    c.querySelector(".tri-only").setAttribute("aria-pressed", st === "only" ? "true" : "false");
    c.querySelector(".n").textContent = String(MN.chipCount(c.dataset.row, cnt));
    c.querySelector(".tri-main").title = MN.chipTitle(c.dataset.dim, label, cnt, facetN);
  });
}
function layersUi() {
  const lists = upLists();
  lay = LY.settle(lay, siteNames(), upcomingRecs().map((r) => r.ll2), { veh: ["", ...lists.veh], orb: ["", ...lists.orb], pad: ["", ...lists.pad], iss: ["", ...lists.iss], fir: lists.fir, prov: lists.prov });
  lay = { ...lay, at: LY.atSettle(lay.at, nowIso()) };
  chipsBuild();
  facetN = MN.facets(lay, menuCtx(), upLists());
  pickOptions(); chipsShow();
  $("layers-place").checked = lay.match === "place";
  const nw = $("layers-new");
  nw.checked = !!lay.fresh; nw.disabled = !FRESH.at;
  $("layers-new-t").textContent = FRESH.at ? `New since ${sinceText()} (${MN.countWords(facetN["new-1"]) || "nothing new"})` : "New since your last visit (nothing to compare with yet: this is a first visit)";
  const box = $("map-card");
  box.querySelectorAll("[data-layer]").forEach((i) => { i.checked = lay.show.includes(i.dataset.layer); });
  if ($("layers-q").value.trim() !== lay.q) $("layers-q").value = lay.q;
  // The full filter menu folds at every width (folds.js keeps the reader's choice), and opens when one of its filters is set.
  if (lay.open || lay.iss || lay.q || lay.stage || LY.narrowed(lay)) $("qf-more").open = true;
  // The layer switches and the country and time-only choices sit in the folded panel: open it when one is set.
  const d = LY.DEFAULT, eq = (a, b) => a.length === b.length && a.every((x) => b.includes(x));
  if (!eq(lay.show, d.show) || !eq(lay.cc, d.cc) || lay.match !== d.match) $("layers").open = true;
}
/* The choices the selects, the search and the layer boxes hold; the chips change `lay` themselves. */
function layersRead() {
  const box = $("map-card"), on = (attr) => [...box.querySelectorAll(`[data-${attr}]`)].filter((i) => i.checked).map((i) => i.dataset[attr]);
  return { ...lay, show: on("layer"), open: $("layers-open").value,
    site: $("layers-site").value, launch: $("layers-launch").value, match: $("layers-place").checked ? "place" : "all", fresh: $("layers-new").checked,
    iss: $("layers-iss").value, q: $("layers-q").value.trim(), veh: $("layers-veh").value, orb: $("layers-orb").value, pad: $("layers-pad").value,
    stage: $("layers-stage").value };
}
/* The counts on every chip and select, the line under them, the map key and the "Reset filters" link. */
let restored = false;
function quickSummary() {
  facetN = MN.facets(lay, menuCtx(), upLists());
  pickOptions(); chipsShow();
  const q = LY.query(lay), on = MN.active(lay, { iss: issName, launch: launchName, since: sinceText(), at: atName });
  atShow();
  $("layers-sum").textContent = LY.summary(...liveM.counts);
  $("qf-pv-note").textContent = MN.provNote(facetN, lay);
  const mf = (snap.areas || []).filter((a) => LY.areaKinds(a).includes("mf")).length;
  $("layers-active").textContent = on.length ? `Filters: ${on.join("; ")}.`
    : mf && lay.mf === "hide" ? `No filters set; the ${mf} missile firing${mf === 1 ? "" : "s"} with no purpose said ${mf === 1 ? "is" : "are"} hidden until you show ${mf === 1 ? "it" : "them"}.` : "No filters set.";
  $("layers-reset").hidden = !q;
  $("qf-saved").textContent = q && restored ? " These are your filters from your last visit." : "";
  // The map key lists only what is drawn now.
  const drawn = { ...liveM.drawn, zone: lay.show.includes("zones") ? 1 : 0, heat: lay.show.includes("heat") ? 1 : 0 };
  let any = false;
  $("map-key").querySelectorAll("li[data-key]").forEach((li) => { if (li.dataset.key === "empty") return; li.hidden = !drawn[li.dataset.key]; any = any || !li.hidden; });
  $("map-key").querySelector('[data-key="empty"]').hidden = any;
}
/* The time slider (layers.js `at`): one hour of the next 14 days, in the viewer's zone (tic-time.js). The map, the
   counts and the board keep what is open in that hour; the play button steps an hour at a time. Position -1 is no
   hour chosen. */
const atName = (at) => fmt(at, { weekday: true });
const hoursText = (h) => (h === 0 ? "this hour" : h < 24 ? `in ${h} h` : `in ${Math.floor(h / 24)} d${h % 24 ? ` ${h % 24} h` : ""}`);
function atShow() {
  const r = $("at-range"), h = LY.atOffset(lay.at, nowIso());
  r.value = String(h === null ? -1 : h);
  const text = h === null ? "Any time. Move the slider to see what is open in one hour of the next 14 days."
    : `${atName(lay.at)} to ${fmt(LY.atAt(h + 1, nowIso()), { date: false })} (${hoursText(h)})`;
  $("at-text").textContent = text;
  r.setAttribute("aria-valuetext", h === null ? "Any time" : text);
  $("at-clear").hidden = h === null;
}
let atTimer = null, atFrame = 0;
function atStop() {
  if (!atTimer) return;
  clearInterval(atTimer); atTimer = null;
  const b = $("at-play");
  b.setAttribute("aria-pressed", "false"); b.textContent = "\u25B6"; b.setAttribute("aria-label", "Play: step through the next 14 days an hour at a time");
}
function atSet(h) { lay = { ...lay, at: h < 0 ? "" : LY.atAt(h, nowIso()) }; redraw(); chose(); }
function atSetup() {
  $("at-range").max = String(LY.AT_HOURS);
  $("at-range").addEventListener("input", () => { atStop(); cancelAnimationFrame(atFrame); atFrame = requestAnimationFrame(() => atSet(Number($("at-range").value))); });
  $("at-clear").addEventListener("click", () => { atStop(); atSet(-1); $("at-range").focus(); });
  $("at-play").addEventListener("click", () => {
    if (atTimer) { atStop(); return; }
    const h = LY.atOffset(lay.at, nowIso()), b = $("at-play");
    atSet(h === null || h >= LY.AT_HOURS ? 0 : h + 1);
    b.setAttribute("aria-pressed", "true"); b.textContent = "\u275A\u275A"; b.setAttribute("aria-label", "Pause");
    atTimer = setInterval(() => {
      const n = LY.atOffset(lay.at, nowIso());
      if (document.body.dataset.tab !== "live" || n === null || n >= LY.AT_HOURS) { atStop(); return; }
      atSet(n + 1);
    }, 400);
  });
}
function writeAddress() {
  if (document.body.dataset.tab !== "live") return;
  const q = LY.query(lay), want = "#live" + (q ? "?" + q : "");
  if (location.hash === want || (!q && !location.hash)) return;
  try { history.replaceState(null, "", want); } catch { /* address not kept; the view still changes */ }
}
// A filter the viewer changed: the address takes it, and this browser keeps it for the next visit (prefs.js).
function chose() { restored = false; PF.save("live", LY.query(lay)); writeAddress(); }
// The map's home view (map.js homeView): the scheduled pads and the areas on their paths first, then every area drawn.
const homePoints = () => {
  if (document.body.dataset.tab === "patterns" && pat) { // Patterns: the recurring drop zones
    const pts = pat.recurring.flatMap((z) => z.ring);
    return { core: pts, all: pts };
  }
  if (!liveM) return {};
  const core = liveM.pads.features.map((f) => f.geometry.coordinates), all = [...core];
  liveM.live.features.forEach((f) => f.geometry.coordinates[0].forEach((c) => { all.push(c); if (f.properties.tied) core.push(c); }));
  return { core, all };
};
const allZones = () => ({ type: "FeatureCollection", features: pat.recurring.map((z, i) => poly(z.ring, { key: "zone:" + i })) });
const zonesFc = () => (lay.show.includes("zones") ? allZones() : null);
let zonesDrawn = false;
/* What the shared map draws on each tab. Patterns shows the recurring drop zones alone (its tables are about past
   closures), and fits them on the way in; Live and Paste show the live layers as the layer choice has them. */
let mapTab = null;
function tabLayers(tab) {
  if (!map || !liveM) return;
  if (tab === "patterns") {
    ["live", "paths", "tracks", "cones", "mine", "pads", "recent", "heat"].forEach((k) => map.set(k, null));
    map.set("zones", allZones()); zonesDrawn = true; heatShown = "";
    if (mapTab !== "patterns") map.home();
  } else if (mapTab === "patterns" || mapTab === null) { redraw(); if (mapTab === "patterns") map.home(); }
  else { ["paths", "tracks", "cones", "mine"].forEach((k) => map.set(k, tab === "live" ? liveM[k] : null)); } // the launch paths belong to the Live tab
  mapTab = tab;
}
const zoneHover = (k) => {
  const z = pat.recurring[Number(k.slice(5))];
  return z ? `Recurring drop zone ${Number(k.slice(5)) + 1}: ${z.events} closure${z.events === 1 ? "" : "s"}` + (z.latest && z.latest.time ? `, latest ${fmt(z.latest.time, { time: false })}` : "") : "";
};
function redraw() {
  liveM = liveModel();
  ["live", "pads", "recent"].forEach((k) => map.set(k, liveM[k]));
  ["paths", "tracks", "cones", "mine"].forEach((k) => map.set(k, document.body.dataset.tab === "live" ? liveM[k] : null));
  const z = lay.show.includes("zones");
  if (z || zonesDrawn) map.set("zones", zonesFc());
  zonesDrawn = z;
  drawHeat();
  quickSummary();
  liveTables(); notesTable(); board();
}
/* Past closures (layers.js heatFc, data/dropheat.json): the chosen site's, or every site's when none is chosen. The
   file is read the first time the layer is turned on; `heatShown` is the site drawn ("*" for every site). */
let heatLoad = null, heatShown = "";
const heatDoc = () => (heatLoad = heatLoad || getJSON("data/dropheat.json").catch(() => { heatLoad = null; return null; }));
function drawHeat() {
  if (!lay.show.includes("heat") || document.body.dataset.tab === "patterns") {
    if (heatShown) map.set("heat", null);
    heatShown = "";
    return;
  }
  const want = lay.site || "*";
  if (heatShown === want) return;
  $("key-heat-text").textContent = "Past closures: loading";
  heatDoc().then((doc) => {
    if (!lay.show.includes("heat") || (lay.site || "*") !== want) return;
    if (!doc) { $("key-heat-text").textContent = "Past closures could not be loaded"; return; }
    const { fc, about: a } = LY.heatFc(doc, lay.site);
    map.set("heat", fc); heatShown = want;
    const years = a.first && a.last ? ` (${a.first.slice(0, 4)} to ${a.last.slice(0, 4)})` : "";
    $("key-heat-text").textContent = !fc.features.length
      ? `Past closures: none on file from ${lay.site}`
      : `Past closures from ${lay.site || `all ${a.sites} sites`}: ${a.launches.toLocaleString()} launches${years}; darker where more of them closed the spot`
        + (a.left_out ? `. ${a.left_out.toLocaleString()} very large areas left out` : "");
  });
}

/* ---------- patterns ---------- */
// Closure corridors by pad: pads with three or more charted events. `#patterns?site=<id>` (an id of Orbit's imaging
// places, orbitlinks.js) lists every charted pad within OL.IMAGING_NM of that site, however few its events, so Orbit's
// imaging rows can link here; each pad near one links to Orbit's imaging.
function corridors() {
  const m = location.hash.match(/^#patterns\?(.*)$/), want = m ? OL.placeById(new URLSearchParams(m[1]).get("site")) : null;
  const rows = pat.corridors.filter((c) => (want ? (OL.imagingPlace(c.pad) || {}).id === want.id : c.events >= 3)).slice(0, 40);
  const imagery = (c) => {
    const p = OL.imagingPlace(c.pad);
    if (!p) return "";
    const a = el("a", "", `${p.name} on Orbit`); a.href = OL.IMAGING_URL; a.rel = "noopener";
    a.title = "Orbit's imaging page: the last satellite scene and the next Landsat pass over this site";
    return a;
  };
  const note = $("corridor-site");
  note.textContent = "";
  if (want) {
    note.append(`Pads within ${OL.IMAGING_NM} NM of ${want.name}: ${rows.length ? rows.length : "none in Launch's charted notices"}. `);
    const all = el("a", "", "All pads"); all.href = "#patterns"; note.append(all);
  }
  note.hidden = !want;
  put($("corridor-table"), table(["Pad", { label: "Events", num: true }, "Azimuth bands: events (implied inclination)", "Site imagery"],
    rows.map((c) => ({ c, cells: [c.site || `${c.pad[1].toFixed(2)}, ${c.pad[0].toFixed(2)}`, c.events,
      c.bands.filter((b) => b.events >= 2).map((b) => `${b.from}–${b.to}°: ${b.events} (≈${b.inclination_median}°)`).join("; ") || "no band with two or more events", imagery(c)] }))));
  if (want) $("corridor-h").scrollIntoView({ block: "start" });
}

function patterns() {
  corridors();
  const zoneRows = pat.recurring.map((z, i) => ({ z, cells: [i + 1, z.events, Object.entries(z.actors).map(([a, n]) => `${a} ${n}`).join(", "),
    z.first.label, z.latest.time ? fmt(z.latest.time, { time: false }) : "", `${z.centre[1].toFixed(2)}, ${z.centre[0].toFixed(2)}`] }));
  put($("zone-table"), table(["#", { label: "Events", num: true }, "Country", "First seen", "Latest", "Centre"], zoneRows.slice(0, 60), (r) => {
    map.set("zones", { type: "FeatureCollection", features: [poly(r.z.ring, { key: "zone" })] });
    map.fit({ type: "FeatureCollection", features: [poly(r.z.ring, {})] });
    $("show-zones").checked = false;
    lay = { ...lay, show: lay.show.filter((x) => x !== "zones") }; zonesDrawn = false;
  }));
  const years = [...new Set(pat.firs.flatMap((f) => Object.keys(f.by_year)))].sort();
  put($("fir-table"), table(["FIR", "State", ...years.map((y) => ({ label: y, num: true })), { label: "Total", num: true }],
    pat.firs.slice(0, 25).map((f) => ({ cells: [f.fir, f.state ? mark(f.state) : "", ...years.map((y) => f.by_year[y] || ""), f.total] }))));
  put($("window-table"), table(["Layer", { label: "Notices", num: true }, { label: "Median h", num: true }, { label: "90% under h", num: true }],
    Object.entries(pat.windows).map(([k, w]) => ({ cells: [k, w.notams, w.median_h, w.p90_h] }))));
  put($("hour-table"), table(["Country", "00–05", "06–11", "12–17", "18–23"], Object.entries(pat.hours).map(([a, h]) => ({ cells: [
    a === "other" ? "Other" : mark(a), ...[0, 6, 12, 18].map((s) => h.slice(s, s + 6).reduce((x, y) => x + y, 0))] }))));
  folds("patterns");
}

/* ---------- paste ---------- */
function paste() {
  const out = $("paste-out");
  $("paste-go").addEventListener("click", () => {
    out.textContent = "";
    const parts = N.splitMany($("paste-text").value);
    if (!parts.length) { out.appendChild(muted("No NOTAM header or Q-line found.")); map.set("paste", null); return; }
    const feats = [];
    trajAreas = [];
    parts.forEach((p, k) => {
      let n;
      try { n = N.parse(p); } catch (err) { out.appendChild(muted("Could not read: " + err.message)); return; }
      const d = el("div", "paste-item");
      d.appendChild(el("p", "small", `${n.number || "Notice"}${n.q ? ` · ${n.q.fir} · ${n.q.code}` : ""}${n.q && n.q.subject_text ? ` (${n.q.subject_text}${n.q.condition_text ? ", " + n.q.condition_text : ""})` : ""}` +
        ` · ${n.start ? fmt(n.start.slice(0, 20)) : "?"} to ${n.end && n.end !== "PERM" ? fmt(n.end.slice(0, 20)) : n.end || "?"}` + (n.lower ? ` · ${n.lower} to ${n.upper}` : "")));
      const areaShapes = n.shapes.filter((s) => s.ring || s.point);
      n.shapes.forEach((s) => {
        d.appendChild(el("p", "small muted", "Shape: " + s.derived));
        if (s.ring || s.point) {
          const label = (n.number || `Notice ${k + 1}`) + (areaShapes.length > 1 ? ` area ${areaShapes.indexOf(s) + 1}` : "");
          trajAreas.push(s.ring ? { label, ring: s.ring } : { label, point: s.point });
        }
        if (s.ring) feats.push(poly(s.ring, { key: "paste" }));
        if (s.line) feats.push({ type: "Feature", properties: { key: "paste" }, geometry: { type: "LineString", coordinates: s.line } });
      });
      n.rejected.forEach((r) => d.appendChild(el("p", "small badge-warn", `Not read: ${r.token} (${r.reason})`)));
      const sp = el("p", "small"), sb = el("button", "linkish", "Save to History (this browser)"); sb.type = "button";
      sb.addEventListener("click", () => { saveNotices([p]); sb.disabled = true; sb.textContent = "Saved"; });
      sp.appendChild(sb); d.appendChild(sp);
      out.appendChild(d);
    });
    if (parts.length > 1) {
      const sp = el("p", "small"), sb = el("button", "", `Save all ${parts.length} to History (this browser)`); sb.type = "button";
      sb.addEventListener("click", () => { saveNotices(parts); out.querySelectorAll(".paste-item button.linkish").forEach((b) => { b.disabled = true; b.textContent = "Saved"; }); sb.disabled = true; });
      sp.appendChild(sb); out.appendChild(sp);
    }
    pasteFc = { type: "FeatureCollection", features: feats };
    map.set("paste", pasteFc); if (feats.length) map.fit(pasteFc);
    trajRun(true);
  });
  $("paste-clear").addEventListener("click", () => { $("paste-text").value = ""; out.textContent = ""; map.set("paste", null); pasteFc = null; trajAreas = []; trajRun(false); });
}

/* ---------- notices saved in this browser (saved.js), shown on the History tab ---------- */
function savedMsg(t) { $("saved-msg").textContent = t; }
function saveNotices(texts) {
  const before = SV.load(), after = SV.add(before, texts.map((t) => SV.entry(t)));
  if (!SV.store(after)) { savedMsg("This browser would not save: its storage is off or full."); return; }
  savedRender(after.length - before.length);
}
function savedRender(added, fromHistory) {
  const list = SV.load(), ul = $("saved-list"); ul.textContent = "";
  list.map(SV.read).filter(Boolean).forEach((n) => {
    const li = el("li");
    li.appendChild(el("b", "", n.number || "Notice"));
    li.appendChild(document.createTextNode(" · " + [n.firs.join(" "), n.q_code, n.start ? `${fmt(n.start)} to ${n.end ? fmt(n.end) : "?"}` : "no window read",
      n.rings.length + n.points.length ? `${n.rings.length + n.points.length} area${n.rings.length + n.points.length === 1 ? "" : "s"}` : "no area read"].filter(Boolean).join(" · ") + " "));
    const b = el("button", "linkish", "Remove"); b.type = "button";
    b.addEventListener("click", () => { SV.store(SV.load().filter((x) => x.id !== n.id)); savedRender(); });
    li.appendChild(b); ul.appendChild(li);
  });
  if (!list.length) ul.appendChild(el("li", "muted", "None saved yet."));
  $("saved-export").disabled = $("saved-clear").disabled = !list.length;
  let msg = added === undefined ? "" : added ? `Saved ${added} notice${added === 1 ? "" : "s"}.` : "Already saved.";
  if (H && !fromHistory) {
    const c = H.savedChanged();
    if (added !== undefined) msg += ` On the History tab: ${c.joined} of ${c.saved} on a launch, ${c.own} with no identified launch.`;
  }
  if (added !== undefined) savedMsg(msg);
}
function savedSetup() {
  $("saved-export").addEventListener("click", () => {
    const a = el("a"); a.href = URL.createObjectURL(new Blob([SV.toFile(SV.load())], { type: "application/json" }));
    a.download = "launch-saved-notices.json"; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  });
  $("saved-import").addEventListener("change", async (ev) => {
    const f = ev.target.files && ev.target.files[0]; ev.target.value = "";
    if (!f) return;
    try {
      const before = SV.load(), after = SV.add(before, SV.fromFile(await f.text()));
      if (!SV.store(after)) { savedMsg("This browser would not save: its storage is off or full."); return; }
      savedRender(after.length - before.length);
    } catch (err) { savedMsg("Could not read that file: " + err.message); }
  });
  $("saved-clear").addEventListener("click", () => {
    if (!confirm("Remove every saved notice from this browser? Export them first to keep a copy.")) return;
    SV.store([]); savedRender(); savedMsg("Removed.");
  });
  window.addEventListener("launch:saved", () => savedRender(undefined, true));
  savedRender();
}

/* ---------- trajectory from a pad (traj.js has the maths and its limits) ---------- */
let pasteFc = null, trajAreas = [], trajPad = null, picking = false;
const whole = (x) => Math.round(x).toLocaleString("en-US");
const latLon = (lon, lat) => `${Math.abs(lat).toFixed(3)}° ${lat < 0 ? "S" : "N"}, ${Math.abs(lon).toFixed(3)}° ${lon < 0 ? "W" : "E"}`;
const azText = (az) => `${az.toFixed(1)}° ${TR.compass(az)}`;
function trajSetup() {
  const sel = $("traj-pad"), btn = $("traj-click");
  sel.append(new Option("Choose a launch site", ""));
  [...ix.sites].sort((a, b) => a.name.localeCompare(b.name)).forEach((s) => sel.append(new Option(`${s.name} (${countryName(s.country)})`, s.name)));
  const choose = (s) => { trajPad = s ? { name: s.name, lon: s.lon, lat: s.lat } : null; sel.value = s ? s.name : ""; trajRun(true); };
  trajSetup.choose = choose;
  sel.addEventListener("change", () => {
    if (sel.value === "__point") return;
    sel.querySelectorAll('option[value="__point"]').forEach((o) => o.remove());
    choose(ix.sites.find((x) => x.name === sel.value));
  });
  const stop = () => { picking = false; btn.textContent = "or click the map"; map.pickPoint(null); };
  btn.addEventListener("click", () => {
    if (picking) { stop(); return; }
    picking = true; btn.textContent = "Click the pad's position on the map (or here to cancel)";
    map.pickPoint(([lon, lat]) => {
      stop();
      trajPad = { name: "Point clicked on the map", lon, lat };
      sel.querySelectorAll('option[value="__point"]').forEach((o) => o.remove());
      sel.append(new Option("Point: " + latLon(lon, lat), "__point")); sel.value = "__point";
      trajRun(true);
    });
  });
}
function trajRun(fit) {
  const out = $("traj-out");
  $("traj").hidden = !trajAreas.length;
  out.textContent = "";
  map.set("traj", null); map.set("trajpad", null);
  if (!trajAreas.length) return;
  if (!trajPad) {
    const centres = trajAreas.map((a) => (a.ring ? TR.areaCentre(a.ring).centre : a.point));
    const near = ix.sites.map((s) => {
      const p = [s.lon, s.lat];
      const c = centres.reduce((best, x) => (TR.distNm(p, x) < TR.distNm(p, best) ? x : best));
      const az = TR.bearing(p, c);
      return { s, nm: TR.distNm(p, c), az, inc: TR.inclination(s.lat, az) };
    }).sort((a, b) => a.nm - b.nm).slice(0, 5);
    out.append(muted("No pad chosen. The launch sites nearest the pasted areas; choose one, or pick a pad above:"),
      table(["Launch site", { label: "To the nearest area, NM", num: true }, "Azimuth", { label: "Implied inclination", num: true }],
        near.map((r) => ({ r, cells: [r.s.name, whole(r.nm), azText(r.az), r.inc.toFixed(1) + "°"] })), (row) => trajSetup.choose(row.r.s)));
    return;
  }
  const pad = [trajPad.lon, trajPad.lat];
  const res = TR.analyse(pad, trajAreas), d = res.dogleg;
  const say = !d.tested ? "One area: the dog-leg test needs two or more."
    : !d.flagged ? `No sign of a dog-leg: every area lies on the great circle from the pad through ${d.farthest.label} (within ${TR.OFF_LINE_NM} NM).`
    : `Possible dog-leg: ${d.worst.label} ${d.worst.line.behind ? "lies behind the pad" : `lies ${whole(d.worst.line.off)} NM outside the great circle from the pad through ${d.farthest.label}`}. It can also mean the areas are from different events.`;
  out.append(el("p", "small", `${trajPad.name} (${latLon(pad[0], pad[1])}). `), el("p", d.flagged ? "small badge-warn" : "small", say));
  const lineText = (r) => (!r.line ? "not tested" : r === d.farthest ? "sets the line" : r.line.behind ? "behind the pad" : r.line.on ? "on it" : `${whole(r.line.off)} NM off`);
  out.append(el("div", "tbl-wrap"));
  out.lastChild.append(table(["Area", "Azimuth", { label: "Distance NM", num: true }, { label: "km", num: true },
    { label: "Implied inclination", num: true }, "Orbit type", "Mirrored azimuth", "On the line"],
    res.rows.map((r) => ({ cells: [r.label, azText(r.az), whole(r.nm), whole(r.nm * 1.852), r.inc.toFixed(1) + "°", r.type, azText(r.mirror), lineText(r)] }))));
  map.set("traj", { type: "FeatureCollection", features: [{ type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: N.geodesic(res.path) } }] });
  const padFeat = { type: "Feature", properties: {}, geometry: { type: "Point", coordinates: pad } };
  map.set("trajpad", { type: "FeatureCollection", features: [padFeat] });
  if (fit) map.fit({ type: "FeatureCollection", features: [...((pasteFc && pasteFc.features) || []), padFeat] });
}

// The claims in the change log that name no listed launch, read when the Sources tab opens.
function unplaced() {
  CL.load(getJSON).then((doc) => { const box = $("changelog-unplaced"); box.textContent = ""; CL.renderUnplaced(box, doc, fmt); }).catch(() => {});
}

function sourcesBox() {
  // Each source is an item of the folded list (index.html #f-sources); the credits under it stay in view.
  const box = $("source-list"); box.textContent = "";
  const ul = $("source-items"); ul.textContent = "";
  (srcs.sources || []).forEach((s) => {
    const li = el("li");
    const href = LC.safeUrl(s.url), a = href ? el("a", "", s.name) : el("span", "", s.name);
    if (href) { a.href = href; a.rel = "noopener"; }
    li.append(a, document.createTextNode(` · ${s.use === "ingest" ? "read" : s.use === "link" ? "linked, not collected" : "not read yet"}` + (s.grade ? ` · grade ${s.grade} (${s.reliability}; ${s.credibility})` : "") + ` · ${s.licence}`));
    ul.appendChild(li);
  });
  // NotamForChina's credit, from the data it came in (data/launches.json, from history/nfc.json), with its licence.
  const n = ix && ix.nfc;
  if (n) {
    const p = el("p", "nfc-credit");
    const a = el("a", "", "NotamForChina"); a.href = `https://${n.source}/tree/${n.commit}`; a.rel = "noopener";
    const lic = el("a", "", "licence text"); lic.href = n.licence_file;
    p.append(el("b", "", "Chinese launches and their NOTAMs: "), a, document.createTextNode(` (commit ${n.commit.slice(0, 7)}) · ${n.licence} · `), lic, el("br"), document.createTextNode(n.attribution));
    box.appendChild(p);
  }
  // Joey0609/notams' credit, from the data it came in (data/launches.json, from history/joey.json), with its licence.
  const j = ix && ix.joey;
  if (j) {
    const p = el("p", "nfc-credit");
    const a = el("a", "", "Joey0609/notams"); a.href = `https://${j.source}/tree/${j.commit}`; a.rel = "noopener";
    const lic = el("a", "", "licence text"); lic.href = j.licence_file;
    p.append(el("b", "", "Launch NOTAMs with their text, mostly China's, from December 2020: "), a, document.createTextNode(` (commit ${j.commit.slice(0, 7)}) · ${j.licence} · `), lic, el("br"), document.createTextNode(j.attribution));
    box.appendChild(p);
  }
  $("lane-list").textContent = "Lanes: " + Object.entries(snap.lanes || {}).map(([k, v]) => `${k} ${v.status}` + (v.fetched_at ? " (" + fmt(v.fetched_at) + ")" : "") + (v.from_previous ? ", last good copy" : "")).join("; ") + ".";
}

/* The Method tab (method.js): each prediction's entry, its score from data/scores.json (missing: "not scored yet"),
   and, for three of them, a worked example on the current live data (examples.js). */
function howExample(key) {
  const recs = (ix && ix.records) || [], n1 = (x) => x.toFixed(1), n3 = (x) => x.toFixed(3);
  const note = (t) => el("p", "small how-worked", t);
  if (key === "inclination") {
    const i = EX.inclination(snap, recs);
    return i && note(`${i.launch} (NET ${fmt(i.net)}) from ${i.site}, latitude ${n1(i.lat)}°. Area ${i.area} lies ${i.nm} NM away on ` +
      `bearing ${n1(i.az)}°. cos i = cos ${n1(i.lat)}° × sin ${n1(i.az)}° = ${n3(i.cosLat)} × ${n3(i.sinAz)} = ${n3(i.c)}, ` +
      `so i = ${n1(i.plain)}°. The ${i.n} past launches from ${i.site} nearest that bearing read ` +
      `${n1(Math.abs(i.correction))}° too ${i.correction >= 0 ? "low" : "high"} (median), so the estimate is ${n1(i.plain)}° ` +
      `${i.correction >= 0 ? "+" : "−"} ${n1(Math.abs(i.correction))}° = ${n1(i.est)}° for this area.` +
      (!i.one ? "" : i.one.areas > 1
        ? ` Read together with the other ${i.one.areas - 1} area${i.one.areas === 2 ? "" : "s"} on its path, the ` +
          `launch's one reading is ${n1(i.one.inc)}°, range ${n1(i.one.lo)}° to ${n1(i.one.hi)}°.`
        : ` It is the only area on its path, so the launch's one reading is ${n1(i.one.inc)}°, range ` +
          `${n1(i.one.lo)}° to ${n1(i.one.hi)}°.`));
  }
  if (key === "liftoff") {
    const e = EX.expected(snap);
    return e && note(`Area ${e.area} is closed ${span(e.open, e.close)}; it lies ${e.nm} NM from ${e.site}. Over ` +
      `${e.launches} past launches from ${e.site}, liftoff came a median ${e.median} min after the closure opened ` +
      `(middle half ${e.q1} to ${e.q3} min). So if a launch from there: around ${fmt(e.at)}, the middle half ` +
      `${span(e.from, e.to)}.`);
  }
  if (key === "notice_tie") {
    const t = EX.track(snap, recs);
    return t && note(`Ground-track test. ${t.launch} (NET ${fmt(t.net)})${t.site ? " from " + t.site : ""}: its farthest area implies a ${n1(t.inc)}° ` +
      `orbit, heading ${t.north ? "north" : "south"} from the pad. Flown from the pad at NET, that track passes ` +
      `${t.nm ? t.nm + " NM from" : "over"} area ${t.area} about ${t.tMin} min later, at ${fmt(t.over)}` +
      (t.window.length === 2 ? `, inside its window (${span(t.window[0], t.window[1])})` : "") + ", so the area counts as " +
      "time and place." + (t.longWindow ? " Its window runs over 6 h, so it counts only because the track fits." : ""));
  }
  return null;
}
let methodLoad = null, methodScores = null, methodLead = null, methodRates = null;
// Drawn again when the viewer changes the time zone or clock, with the same entries open and the same launch picked.
function drawMethod() {
  const box = $("method-box"), was = [...box.querySelectorAll("details[open]")].map((d) => d.id), pick = ($("m-launch") || {}).value;
  MV.render(box, methodScores, { fmt, span, example: howExample, method: snap.method_version, launch: pick, lead: methodLead, rates: methodRates });
  was.forEach((id) => { if ($(id)) $(id).open = true; });
}
async function methodTab(key) {
  const box = $("method-box");
  if (!methodLoad) methodLoad = Promise.all(["scores", "leadtime", "method-rates"].map((n) => getJSON(`data/${n}.json`).catch(() => null)))
    .then(([scores, lead, rates]) => { methodScores = scores; methodLead = lead; methodRates = rates; drawMethod(); });
  await methodLoad;
  if (key) MV.open(box, key);
}

/* ---------- tabs ---------- */
const TABS = ["live", "history", "patterns", "paste", "sources", "method"];
const MAP_TABS = { live: "live", patterns: "patterns", paste: "paste" }; // tabs that show the shared map
async function showTab() {
  const name = (location.hash.replace(/^#/, "").split("?")[0]) || "live";
  const tab = TABS.includes(name) ? name : "live";
  document.body.dataset.tab = tab;
  document.title = (tab === "live" ? "" : $("tab-" + tab).textContent + " · ") + "Launch · The Intelligence Company";
  TABS.forEach((t) => {
    $(t).hidden = t !== tab;
    const a = $("tab-" + t); a.setAttribute("aria-selected", t === tab ? "true" : "false");
    if (t === tab) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  if (tab === "live") {
    const q = location.hash.includes("?") ? location.hash.slice(location.hash.indexOf("?") + 1) : null;
    if (q !== null && q !== LY.query(lay)) { lay = LY.parse(q); if (map && liveM) { layersUi(); redraw(); } }
    writeAddress();
  }
  if (MAP_TABS[tab]) {
    const card = $("map-card"), panel = $(tab);
    if (tab === "live") { if (card.parentElement !== panel) panel.querySelector(".hero").after(card); }
    else if (card.parentElement !== panel) panel.prepend(card);
    if (map) map.resize();
  }
  tabLayers(tab);
  if (tab === "live") nextCard();
  if (tab === "patterns" && pat) corridors();
  if (tab === "sources") unplaced();
  if (tab === "method") methodTab(MV.target(location.hash));
  if (tab === "history") {
    if (!H) H = await (Hstart = Hstart || initHistory(ix, hist));
    // A History address with filters (a link from Live, a bookmark) takes that view; the bare tab link keeps the last one.
    else { H.resize(); if (location.hash.includes("?")) H.fromHash(); else H.refresh(); }
  }
}

/* The map's menu (mapmenu.js) on History's data: the records, their charted events, their path lines. */
const lineCache = new Map();
const lineOf = (r) => {
  if (!r || !Array.isArray(r.pad) || !r.path || r.path.az === null || r.path.az === undefined || !r.path.nm) return null;
  if (!lineCache.has(r.id)) lineCache.set(r.id, N.estimatedLine(r.pad, r.path));
  return lineCache.get(r.id);
};
let chartIx = null;
const eventsOf = (r) => {
  if (!chartIx) { chartIx = new Map(); (hist.events || []).forEach((e) => { if (!chartIx.has(e.id)) chartIx.set(e.id, []); chartIx.get(e.id).push(e); }); }
  return (r.chart || []).flatMap((id) => chartIx.get(id) || []);
};
let dayFmt = null;
const dayOf = (iso) => {
  if (!iso) return "";
  try { return (dayFmt = dayFmt || new Intl.DateTimeFormat("en-CA", { timeZone: T ? T.zone() : "UTC", year: "numeric", month: "2-digit", day: "2-digit" })).format(new Date(iso)); }
  catch { return iso.slice(0, 10); }
};
function mapMenu() {
  const recOf = (key) => { const x = byKey.get(key); return x && (x.kind === "launch" || x.kind === "pad") ? x.r || null : null; };
  return setupMapMenu({
    map, records: () => ix.records, sites: () => ix.sites || [], eventsOf, lineOf, dayOf, fmt,
    lines: () => ((liveM && liveM.paths.features) || []).filter((f) => f.geometry.type === "LineString").map((f) => ({ key: f.properties.key, line: f.geometry.coordinates })),
    recordOf: recOf,
    siteOfKey: (key) => {
      const x = byKey.get(key), k = x && x.kind === "stack" ? x.keys[0] : key, y = byKey.get(k);
      return (y && y.r && y.r.site) || null;
    },
    compareRow, historyHref: LP.historyHref, box: () => $("map-info"),
    zoneLabel: () => (T && T.zoneLabel ? T.zoneLabel() : "UTC"),
    before: () => { openCard = null; openArea = null; },
  });
}

/* The "Watch a site or area" fold (watch.js): each site's own Atom feed, read here too, and an area of the reader's
   own, kept in this browser. Its data loads only when the fold is opened. */
function setupWatch() {
  const fold = $("f-watch");
  if (!fold) return;
  let idx = null, closures = null, started = false;
  const ATOM = "http://www.w3.org/2005/Atom";
  const empty = (box, text) => put(box, el("p", "muted small", text));
  // Ten rows, then a button for the rest (a long list stays in a short window).
  const putRows = (box, head, rows) => {
    put(box, table(head, rows.slice(0, 10)));
    if (rows.length <= 10) return;
    const more = box.appendChild(el("button", "", `Show all ${rows.length}`));
    more.type = "button";
    more.addEventListener("click", () => put(box, table(head, rows)));
  };
  // A feed entry's lines for the page: what the closure is, and whether it was cancelled or is not shown as a launch
  // closure. The notice text, the source note and the caveat stay in the feed (the caveat heads this fold).
  const lines = (html) => [...new DOMParser().parseFromString(html, "text/html").querySelectorAll("p")].map((p) => p.textContent)
    .filter((t, i) => i === 0 || /^(Cancelled|Launch does not show)/.test(t)).join(" ");
  async function showSite(slug) {
    const box = $("watch-site-list"), a = $("watch-feed");
    const s = ((idx && idx.sites) || []).find((x) => x.slug === slug);
    if (!s) { a.hidden = true; box.textContent = ""; return; }
    a.href = s.feed; a.hidden = false;
    try {
      const r = await fetch(s.feed, { cache: "no-cache" });
      const doc = new DOMParser().parseFromString(await r.text(), "application/xml");
      const es = [...doc.getElementsByTagNameNS(ATOM, "entry")];
      if (!es.length) { put(box, emptyNote(ES.LANES.notams, `closures within ${idx.watch_nm} NM of ${s.name} first read in the last ${idx.feed_days} days`)); return; }
      const txt = (e, k) => (e.getElementsByTagNameNS(ATOM, k)[0] || {}).textContent || "";
      putRows(box, ["First read", "Closure", "What Launch read"], es.map((e) => ({ cells: [fmt(txt(e, "published")), txt(e, "title"), lines(txt(e, "content"))] })));
    } catch (err) { empty(box, "The site's feed could not be read: " + err.message); }
  }
  async function showArea(w, now) {
    const box = $("watch-area-list");
    $("watch-clear").hidden = !w;
    if (!w) { box.textContent = ""; return; }
    try { closures = closures || await getJSON("data/nms-closures.json"); } catch (err) { empty(box, "Closures could not be read: " + err.message); return; }
    const ms = WT.matches(closures, w, now);
    if (!ms.length) put(box, emptyNote(ES.LANES.notams, `closures within ${w.nm} NM of ${w.lat}, ${w.lon} first read in the last ${WT.DAYS} days`));
    else putRows(box, ["First read", "NOTAM", { label: "NM", num: true }, "Window", "Note"], ms.map((m) => ({ cells: [
      (m.isNew ? "New: " : "") + fmt(m.first), m.fir ? `${m.number} (${m.fir})` : m.number, m.nm, `${fmt(m.start)} to ${fmt(m.end)}`,
      [m.cancelled ? "Cancelled" : "", m.offLive ? "Not shown as a launch closure: " + m.offLive : ""].filter(Boolean).join(". ")] })));
    WT.store(WT.looked(w, now));
  }
  async function start() {
    if (started) return; started = true;
    try { idx = await getJSON("data/watch/index.json"); } catch { idx = { sites: [] }; }
    const sel = $("watch-site");
    idx.sites.forEach((s) => sel.appendChild(el("option", "", `${s.name} (${s.n})`)).value = s.slug);
    sel.addEventListener("change", () => showSite(sel.value));
    const w = WT.load();
    if (w) { $("watch-lat").value = w.lat; $("watch-lon").value = w.lon; $("watch-nm").value = w.nm; }
    showArea(w, new Date().toISOString());
  }
  fold.addEventListener("toggle", () => { if (fold.open) start(); });
  if (fold.open) start();
  $("watch-form").addEventListener("submit", (ev) => {
    ev.preventDefault();
    const w = WT.clean({ lat: $("watch-lat").value, lon: $("watch-lon").value, nm: $("watch-nm").value });
    if (!w) { empty($("watch-area-list"), "Give a latitude (-90 to 90), a longitude (-180 to 180) and a radius of 1 to 1000 NM."); return; }
    WT.store(w); showArea(w, new Date().toISOString());
  });
  $("watch-clear").addEventListener("click", () => { try { localStorage.removeItem(WT.KEY); } catch { /* storage off */ } showArea(null); });
}

async function main() {
  // data/upcoming.json is the schedule's own record, for the board's NET moves. Without it the board still lists
  // every launch.
  [snap, hist, pat, srcs, ix, sched] = await Promise.all([...["data/snapshot.json", "data/history.json", "data/patterns.json", "data/sources.json", "data/launches.json"].map(getJSON),
    getJSON("data/upcoming.json").then((d) => d.records || []).catch(() => [])]);
  // The Live view: the address's when it carries one (a shared link), else the one this browser kept (prefs.js).
  const hq = location.hash.match(/^#live\?(.*)$/), kept = PF.load().live;
  if (hq) lay = LY.parse(hq[1]);
  else if (kept && (!location.hash || location.hash === "#live")) { lay = LY.parse(kept); restored = true; }
  if (T && T.mountSettings) T.mountSettings($("time-settings"));
  setupWatch();
  // New since the last visit: the saved list of ids stays in this browser (fresh.js); a first visit marks nothing.
  try {
    const cur = FR.idsOf(snap.areas, upcomingRecs()), base = FR.baseline(cur, nowIso()), nw = FR.newOnes(cur, base);
    FRESH = { at: base ? base.at : null, areas: nw.areas, launches: nw.launches };
    (snap.areas || []).forEach((a) => { a.isNew = FRESH.areas.has(FR.areaId(a)); });
    ix.records.forEach((r) => { r.isNew = FRESH.launches.has(FR.launchId(r)); });
  } catch { /* storage refused: nothing is marked */ }
  if (!FRESH.at && lay.fresh) lay = { ...lay, fresh: false };   // nothing to compare with: the filter would hide everything
  tiles(); nextCard(); liveTables(); board(); sourcesBox(); related();
  // Address changes (tab links, a pasted or hand-edited History address) are taken from the start: waiting for the
  // maps to load left every tab link dead until then, and for good where a map never loads.
  window.addEventListener("hashchange", () => {
    const t = location.hash.replace(/^#/, "").split("?")[0];
    if (t === "history" && H && document.body.dataset.tab === "history") H.fromHash(); else showTab();
  });
  const shown = showTab();
  const model = liveM = liveModel();
  try {
    map = await createMap($("map"), model, { onPick: (k) => { if (/^(live|pad|path|recent|stack|unlisted|mine):/.test(k)) { pickLive(k); cardInView(); } },
      onHover: (k) => (/^(live|pad|path|recent|stack|unlisted|mine):/.test(k) ? LC.hoverText(byKey.get(k), fmt) : /^zone:\d+$/.test(k) ? zoneHover(k) : ""), home: homePoints,
      onReset: () => { if (menu) { menu.close(); menu.clear(); } clearPick(); },
      onEmpty: () => { if (menu && (menu.active() || menu.justClosed())) return; clearPick(); },
      onContext: (info) => menu && menu.open(info) });
    menu = mapMenu();
  } catch (err) { // no map (no WebGL 2, or the map failed): every tab still works, and every area is in the tables
    $("map").textContent = "The map could not load: " + err.message + ". Every area and launch is listed on this page.";
    map = { set() {}, fit() {}, pickPoint() {}, home() {}, resize() {} };
  }
  // Escape: closes the map's menu (mapmenu.js), else clears the selection, else the menu's overlay.
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || !menu || !$("map").offsetParent || e.defaultPrevented || /^(INPUT|SELECT|TEXTAREA)$/.test((e.target || {}).tagName || "")) return;
    if (menu.menuOpen()) menu.close();
    else if (openCard || openArea || ($("map-info").firstChild && !menu.active())) clearPick();
    else if (menu.active()) menu.clear();
  });
  if (document.body.dataset.tab !== "live") ["paths", "tracks", "mine"].forEach((k) => map.set(k, null));
  patterns(); paste(); trajSetup(); savedSetup(); notesSetup();
  atSetup(); layersUi(); redraw(); mapTab = "live"; tabLayers(document.body.dataset.tab);
  const KINDS_OF = ["layers-site", "layers-pad", "layers-veh", "layers-orb"];
  $("map-card").addEventListener("change", (e) => {
    const id = (e.target || {}).id || "";
    if (!e.target.closest || !e.target.closest("#qf, #layers") || id === "layers-q" || id === "at-range" || e.target.closest(".tri")) return;
    // One launch and the kinds of launch (site, pad, vehicle, orbit) replace each other, so they never cancel out;
    // the map moves to what was chosen.
    const moved = id === "layers-launch" || KINDS_OF.includes(id);
    if (KINDS_OF.includes(id)) $("layers-launch").value = "";
    if (id === "layers-launch") KINDS_OF.forEach((k) => { $(k).value = ""; });
    lay = layersRead(); redraw(); chose();
    const found = [...liveM.live.features, ...liveM.paths.features, ...liveM.pads.features];
    if (moved && LY.narrowed(lay) && found.length) map.fit({ type: "FeatureCollection", features: found });
  });
  let typing = null;
  $("layers-q").addEventListener("input", () => { clearTimeout(typing); typing = setTimeout(() => { lay = layersRead(); redraw(); chose(); }, 200); });
  $("layers-reset").addEventListener("click", () => { atStop(); lay = LY.parse(""); layersUi(); redraw(); chose(); map.home(); });
  // A chip's body hides or shows it; its "only" shows it alone (menu.js press).
  $("map-card").addEventListener("click", (e) => {
    const b = e.target.closest && e.target.closest(".tri button"), c = b && b.closest(".tri");
    if (!c) return;
    lay = MN.press(lay, c.dataset.dim, c.dataset.val, b.classList.contains("tri-only") ? "only" : "main");
    redraw(); chose();
  });
  $("prefs-forget").addEventListener("click", () => {
    PF.clear(); restored = false; quickSummary();
    $("prefs-forget").textContent = "Forgotten: the next visit opens on the default view";
  });
  map.resize();
  await shown;
  if (T && T.onChange) T.onChange(() => { dayFmt = null; atShow(); tiles(); nextCard(); pickOptions(); liveTables(); board(); sourcesBox(); if (document.body.dataset.tab === "sources") unplaced(); if (methodLoad) methodLoad.then(drawMethod); if (openCard) launchCard(openCard, false); });
}
main().catch((err) => { document.querySelector("main").prepend(el("p", "notice", "Launch could not load its data: " + err.message)); });
