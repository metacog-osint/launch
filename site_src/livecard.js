/* The Live tab's reading aids, kept apart from the page so they run in Node (tests/test_site_ux.py):
   safeUrl()     a link built from another source's data is used only when it is http(s); anything else is no link.
   areaCard()    what a clicked closure area's card says: its windows, altitude, issuer, how its shape was read and
                 the notice's own text (a NOTAM's from data/nms-closures.json, fetched on the first click).
   hoverText()   the one-line label shown while the pointer is over a shape on the map.
   laneNotes()   the lanes whose reading on the page is not this run's: a failed or waiting lane, or a last good
                 copy older than STALE_H hours; and the age of the whole reading.
   repeatNote()  the earlier launches that used a scheduled launch's closure areas (launch/repeats.py, live.repeats).
   payloadCall() the payload series those launches point to, with the chance it is right, or a plain word and the reason
                 (nocall.js).
   vehicleCall() the same for the vehicle behind a closure with no listed launch (the snapshot's `unlisted` rows).
   launchCall()  Launch's own calls on that closure, as recorded and scored (launch/closurecalls.py words them).
   siteNote()    that closure's site: the site and its distance, or, where its areas fit no one site, "Unclear" and
                 each area's bearing and distance (launch/unlisted.py `geometry`).
   estimates()   the closures with no listed launch whose areas earlier launches used and that have an estimated
                 path (launch/unlistedpath.py), not yet flown: what the Live map draws for them.
   estimateFacts() an estimate's facts in words: pad, azimuth, inclination, the path's basis and the far areas joined.
   planeNote()   the orbit plane a scheduled launch's window points at (launch/nodetime.py), or why there is none.
   lonArc()      the shortest span of longitude that holds every point, so the map's first view can hold every
                 scheduled pad on a narrow screen (east may pass 180, as MapLibre's bounds allow).
   Times stay UTC strings here; the page formats them in the viewer's zone. */

import { coneText } from "./cones.js";
import { noCall, word } from "./nocall.js";

export const safeUrl = (u) => (typeof u === "string" && /^https?:\/\/[^\s]/i.test(u.trim()) ? u.trim() : null);

// The lanes the page reads (tools/launch.py LANES), named for a reader.
export const LANE_NAMES = {
  tfr: "FAA TFRs", orbit: "Orbit's launch list", cordon: "NGA navigational warnings (via Cordon)",
  nms: "NOTAMs (FAA NMS-API via Cordon)", schedule: "Launch Library 2 schedule", news: "launch news links",
  rll: "RocketLaunch.Live schedule", swx: "space weather (NOAA, read from Noisefloor)",
};
/* A record's space weather line (launch/swx.py) with its UTC times put in the reader's own zone. NOAA's forecast
   day stays a UTC day, as NOAA gives it. */
export const swxText = (s, fmt) => (!s || !s.text ? "" : s.text.replace(/(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}) UTC/g,
  (m, d, t) => fmt(`${d}T${t}:00Z`) || m));
export const STALE_H = 3; // a run every hour: two missed runs and some slack

const hoursBetween = (a, b) => (Date.parse(b) - Date.parse(a)) / 3.6e6;

/* [{lane, name, kind: "failed" | "waiting" | "old", at, hours}] for the lanes a reader should know about, and
   `reading_h`, the hours since the page's data was read. `at` is when the copy shown was fetched (null if never). */
export function laneNotes(snap, now) {
  const lanes = (snap && snap.lanes) || {}, out = [];
  for (const [lane, name] of Object.entries(LANE_NAMES)) {
    const v = lanes[lane];
    if (!v) continue;
    const at = v.fetched_at || null, hours = at ? Math.round(hoursBetween(at, now)) : null;
    if (v.status === "failed") out.push({ lane, name, kind: "failed", at, hours });
    else if (v.status === "waiting") out.push({ lane, name, kind: "waiting", at: null, hours: null });
    else if (v.status === "ok" && hours !== null && hours > STALE_H) out.push({ lane, name, kind: "old", at, hours });
  }
  const reading_h = snap && snap.generated_at ? Math.round(hoursBetween(snap.generated_at, now)) : null;
  return { lanes: out, reading_h, old: reading_h !== null && reading_h > STALE_H };
}

const BASIS = { text: "read from the notice's coordinates", "Q-line circle (approximate)": "the Q-line's circle (approximate): the text gave no shape" };
export const basisText = (b) => (!b ? "" : BASIS[b] || b);

/* The full NMS record for a live area: same number and FIR, the one seen last (a notice revised in place has a row
   per revision). */
export function nmsRecord(notices, a) {
  const [number, fir] = String(a.id || a.key || "").split(" ");
  let best = null;
  (notices || []).forEach((n) => {
    if (n.number !== number || (fir && n.fir !== fir)) return;
    if (!best || (n.last_seen || "") > (best.last_seen || "")) best = n;
  });
  return best;
}

/* The card's content for a live area `a` (snap.areas[i]); `full` is its NMS record when one was found. Returns
   { title, facts: [[label, text]], windows: [{start, end}], more, text, link: {href, label} | null }. */
export function areaCard(a, full, srcLabel, maxWindows = 3) {
  const prefix = a.source === "faa-tfr" ? "FAA TFR " : a.source === "faa-nms" ? "NOTAM " : "";
  const facts = [];
  const add = (k, v) => { if (v !== null && v !== undefined && v !== "") facts.push([k, String(v)]); };
  add("Source", srcLabel);
  if (a.source === "cordon-navwarn") {
    add("Hazard", a.hazard);
    add("Where", (a.regions || []).join(", "));
    if (a.label && /^[A-Z]{1,2}$/.test(a.label)) add("Area", a.label);
  }
  const d = a.detail || {};
  if (full) {
    add("Issued by", [full.issuing_state, full.fir].filter(Boolean).join(", FIR "));
    if (full.lower || full.upper) add("Altitude", `${full.lower || "?"} to ${full.upper || "?"}`);
    if (full.schedule) add("Daily times (UTC)", full.schedule);
  } else {
    add("Issued by", a.state);
    const alt = (d.areas || []).map((x) => `${x.lower} to ${x.upper}`).join("; ");
    add("Altitude", alt);
  }
  if (d.activity) add("Activity", d.activity);
  add("Shape", basisText(a.ring_basis || (full && full.ring_basis)) || (a.source === "cordon-navwarn" ? "read from the warning's coordinates (Cordon)" : ""));
  const all = a.windows || [];
  const b = ((a.broadcasts || [])[0] || {});
  const href = safeUrl(b.url) || safeUrl(a.page);
  return {
    title: prefix + (a.key || a.id),
    facts,
    windows: all.slice(0, maxWindows),
    more: Math.max(all.length - maxWindows, 0),
    text: (full && full.text) || "",
    link: href ? { href, label: a.source === "cordon-navwarn" ? "NGA's navigational warnings" : "The FAA's page" } : null,
  };
}

/* One line for the shape under the pointer. `x` is the page's record for a map key (app.js byKey); `fmt` formats a
   UTC time in the viewer's zone. */
export function hoverText(x, fmt) {
  if (!x) return "";
  if (x.kind === "live") {
    const a = x.a, w = (a.windows || [])[0], n = (a.windows || []).length;
    const id = a.key || a.id;
    const what = a.hazard || (a.source === "faa-tfr" ? "FAA TFR" : a.source === "faa-nms" ? "NOTAM" : "warning");
    return `${id} · ${what}` + (w ? ` · opens ${fmt(w.start)}` + (n > 1 ? ` (+${n - 1} more)` : "") : "")
      + ((x.launches || []).length ? ` · on the path of ${x.launches.map((r) => r.label).join(", ")}` : "") + " · click for details";
  }
  if (x.kind === "launch" || x.kind === "pad") {
    const r = x.r || {}, u = x.u || {};
    return `${r.label || u.name || "Scheduled launch"} · NET ${fmt(r.time || u.net)} · click for the launch`;
  }
  if (x.kind === "recent") return `${x.r.label || x.r.payload || x.r.id} · launched ${fmt(x.r.time)} · click for details`;
  if (x.kind === "mine") return `Your assessment: ${x.n.about.label}, from ${x.at.name} · click for the card`;
  if (x.kind === "stack") return `${x.keys.length} launches at this pad · click to list them`;
  if (x.kind === "unlisted") return `Estimated path: closure with no listed launch near ${x.u.site} · opens ${fmt(x.u.start)} · click for details`;
  return "";
}

/* The earlier launches that used a scheduled launch's closure areas (its History record), or those of a closure with no
   listed launch (its `unlisted` row), newest first and each once, or null where no area repeats: { areas, n, launches: [{ id, time, name }], more }. `n` counts them all, `more` those past `max`. */
export function repeatNote(r, max = 5) {
  const reps = (r && (r.repeats || (r.live || {}).repeats)) || [];
  if (!reps.length) return null;
  const by = new Map();
  reps.forEach((x) => (x.launches || []).forEach((d) => by.set(d.id, d)));
  const all = [...by.values()].sort((a, b) => String(b.time).localeCompare(String(a.time)));
  const n = Math.max(all.length, ...reps.map((x) => x.n || 0)), shown = all.slice(0, max);
  return { areas: reps.map((x) => x.area), n, more: n - shown.length,
    launches: shown.map((d) => ({ id: d.id, time: d.time, name: `${d.vehicle || "?"} · ${d.payload || d.series || "payload not known"}` })) };
}

/* The payload call in words: { made, text }. Where there is none, the word and the reason are given only for a launch
   whose payload is not known; null otherwise, and where the data carries no call. */
export const PAYLOAD_NOT_KNOWN = "Payload not known";   // launch/payloads.py UNKNOWN, the record's mtype
export function payloadCall(r) {
  const c = ((r && r.call) || {}).payload_series;
  if (!c) return null;
  const alt = alternatives(c);
  if (!c.made) return c.why && (!r.mtype || r.mtype === PAYLOAD_NOT_KNOWN) ? { made: false, text: noCall(c) + "." + (alt ? " " + alt : "") } : null;
  if (c.claims) {   // from public claims (launch/claimcall.py words())
    const n = c.claims.length;
    return { made: true, claims: c.claims, text: `${odds(c)}, from ${n} unconfirmed public claim${n === 1 ? "" : "s"} posted ` +
      `before lift-off; no closure area gives a call. ${basis(c).replace("this rule was right", `a claim ${c.rested_on === "reported" ? "reported by others" : "worked out or guessed"} was right`)}` + (alt ? " " + alt : "") };
  }
  if ((c.inputs || []).includes(BASE_RATES)) {   // launch/baserates.py words()
    const from = c.n_site ? `what the vehicle's ${c.n_site} earlier launches from this site carried`
      : `what the vehicle's ${c.n_vehicle} earlier launches carried (none from this site)`;
    return { made: true, text: `${odds(c)}, from base rates: ${from}, recent ones counting more; no closure area or ` +
      `public claim gives a call.` + (c.cases ? ` Tested on launches since 2023, such calls at sites in this region ` +
      `(${c.region}) were right ${c.right} of ${c.cases}.` : "") + ` Confidence: ${c.confidence}, because ${c.why_confidence}.` +
      (alt ? " " + alt : "") };
  }
  if ((c.inputs || []).includes(NEAR_REPEATS)) {   // launch/repeats.py call_near()
    return { made: true, text: `${odds(c)}. No earlier launch of this vehicle used the same area; ${earlier(c).toLowerCase()} ` +
      `of it on an area overlapping this one by up to ${pc(c.iou)}% (intersection over union) carried ${c.value}. ${basis(c)}` +
      (alt ? " " + alt : "") };
  }
  return { made: true, text: `${odds(c)}. ${earlier(c)} of this vehicle on this closure area ` +
    `with a known payload carried ${c.value}. ${basis(c)}` + (alt ? " " + alt : "") };
}
/* The public claims on file for a launch (launch/claimcall.py show()), each posted before lift-off, oldest first:
   { lines: [{ text, href }], differ } or null where there are none. All are listed, conflicting ones included, and every
   one is marked unconfirmed. `differ` says the claims name more than one series. */
const RESTED = { reported: "reported by others", "worked out": "worked out", announced: "says it was announced",
  "not stated": "does not say what it rests on" };
const KIND = { watcher: "a launch watcher", member: "a forum member", outlet: "a news outlet", agency: "an agency",
  operator: "the operator" };
export function claimsNote(r, fmt) {
  const cs = (r && r.public_claims) || [];
  if (!cs.length) return null;
  return { differ: new Set(cs.map((c) => c.series)).size > 1,
    lines: cs.map((c) => ({ href: safeUrl(c.link),
      text: `${c.series}: ${c.firmness === "guessed" ? "guessed" : "stated"}, ${RESTED[c.rested_on] || c.rested_on}; ` +
        `${KIND[c.source_kind] || c.source_kind}, posted ${fmt(c.posted_utc)}. Unconfirmed.` })) };
}
export const BASE_RATES = "base rates";   // launch/baserates.py INPUT
export const NEAR_REPEATS = "near-repeat areas";   // launch/repeats.py NEAR_INPUT

/* A call's ranked alternatives from base rates (launch/baserates.py alternatives()): "" where it carries none. */
export function alternatives(c) {
  const rest = (c.ranked || []).filter((x) => x.series !== c.value);
  if (!rest.length && !c.other) return "";
  const parts = rest.map((x) => `${x.series} ${pc(x.p)}%`).join(", ");
  return `${c.made ? "Next most likely from base rates" : "Base rates for this vehicle and site"}: ${parts}${parts ? "; " : ""}other ${pc(c.other || 0)}%.`;
}
const pc = (x) => Math.round(100 * x);
const odds = (c) => `${c.value} is ${term(c.p).toLowerCase()} (${pc(c.p)}% chance)`;
const earlier = (c) => c.shared_by === 1 ? "The one earlier launch" : c.shared_by === 2 ? "Both earlier launches" : `All ${c.shared_by} earlier launches`;

/* The ICD 203 term for a chance, as the kit's likelihood.term_for (a test holds the two together). */
export const term = (p) => p < 0.05 ? "Almost no chance" : p < 0.2 ? "Very unlikely" : p < 0.45 ? "Unlikely" : p <= 0.55 ? "Roughly even chance"
  : p <= 0.8 ? "Likely" : p <= 0.95 ? "Very likely" : "Almost certain";

/* Where a call's percentage comes from, and how far to trust it: confidence has a sentence of its own and its reason
   (launch/repeats.py WHY_CONFIDENCE). */
const WHY_CONFIDENCE = { low: "it rests on a single earlier launch", moderate: "two or more earlier launches agree" };
const basis = (c) => `The ${pc(c.p)}% is how often this rule was right when tested on past launches: ${c.right} of ${c.cases} ` +
  `(allowing for that number of cases, the true rate could be ${pc(c.lo)} to ${pc(c.hi)}%). Confidence: ${c.confidence}` +
  ((c.why_confidence || WHY_CONFIDENCE[c.confidence]) ? `, because ${c.why_confidence || WHY_CONFIDENCE[c.confidence]}.` : ".");

/* The vehicle call of a closure with no listed launch: { made, text, short }, null where the data carries none. The
   word and the reason are always given where there is no call: nothing else on the page names a vehicle for it. */
export function vehicleCall(u) {
  const c = ((u && u.call) || {}).vehicle;
  if (!c) return null;
  if (!c.made) return { made: false, text: noCall(c) + ".", short: noCall(c) };
  return { made: true, short: `${odds(c)} if a launch flies`,
    text: `If a launch flies, ${odds(c)}. ${earlier(c)} on this closure area used ` +
      `${c.value}. ${basis(c)}` };
}

/* Launch's own calls on a closure with no listed launch: that nothing flies, and the vehicle if a launch does. "" where the
   record holds none. */
export const launchCall = (u) => String((u && u.launch_call) || "").replace(/^Launch's call: ./, (x) => x.slice(-1).toUpperCase());

/* The vehicle call of a scheduled launch beside the listing's (launch/repeats.py listed_vehicle, launch-1.61):
   { made, agrees, short, text }, null where no call is made (the listing's vehicle then stands alone). */
export const DROP_DISTANCES = "drop distances";   // launch/repeats.py DROP_INPUT
export function listedVehicleCall(r) {
  const c = ((r && r.call) || {}).vehicle;
  if (!c || !c.made) return null;
  const listed = c.listed || (r && r.vehicle) || "no vehicle", same = c.value === listed;
  const how = (c.inputs || []).includes(DROP_DISTANCES)
    ? `No earlier launch used its closure areas; ${earlier(c).replace(/^./, (x) => x.toLowerCase())} from this site with closure areas at the same distances from the pad (within ${c.tol_nm} NM) flew ${c.value}.`
    : `${earlier(c)} on its closure areas flew ${c.value}.`;
  return { made: true, agrees: same,
    short: `LL2 lists ${listed}; Launch's call: ${c.value}, ${term(c.p).toLowerCase()}, ${pc(c.p)}%`,
    text: `Launch Library 2 lists ${listed}; Launch's call: ${c.value}, ${term(c.p).toLowerCase()}, ${pc(c.p)}% ` +
      `(${same ? "the same vehicle" : "a different vehicle"}). ${how} ${basis(c)}` +
      (same ? "" : " That rate is for naming the vehicle that flew on all past launches; how often Launch is right when it differs from the listing is scored as such calls are made.") };
}

/* The site of a closure with no listed launch: { short, nm, text }. Where its areas fit no one launch site the row names
   none (`site` null): the word, the reason and each area's bearing and distance, nothing more. */
export function siteNote(u) {
  if (u && u.site) return { short: u.site, nm: (u.expect || {}).nm ?? u.nm ?? null, text: u.site };
  const c = (u && u.site_call) || { state: "unclear" };
  const geo = ((u && u.geometry) || []).map((g) => `${g.key} ${g.bearing}°, ${g.nm} NM from ${g.from}`);
  return { short: word(c.state), nm: null, text: noCall(c) + "." + (geo.length ? " " + geo.join("; ") + "." : "") };
}

/* Expected liftoff of the scheduled launch `r`: Launch's own band (launch/predictions.py `_liftoff`: the plane row's, else
   the nearest tied closure whose site has usual times), and, where the listing gives the time to the minute or second and
   was read LISTED_H hours or less before it, that time, From the schedule. LISTED: what a listing that near was worth on
   past launches (docs/validation/liftoff.md). Only the band is Launch's own, and only the band is scored.
   { schedule, text }, null where there is neither. */
export const LISTED_H = 2, LISTED = { min: 5, right: 157, cases: 218 };
const FINE = { Second: "second", Minute: "minute" };
export function liftoffNote(r, snap, fmt, span) {
  if (!r || !r.ll2 || !snap) return null;
  const areas = snap.areas || [], p = (snap.planes || []).find((x) => x.launch === r.ll2);
  let band = p && p.liftoff_band, near = null, win = null;
  const tied = ((r.live || {}).closures || []).filter((c) => c.level === "time and place" || c.level === "grouped" || c.named)
    .sort((a, b) => (a.nm || 0) - (b.nm || 0));
  for (const c of tied) {
    const x = (areas[c.i] || {}).expect, t = Date.parse((c.window || [])[0]);
    if (!x || !Number.isFinite(t)) continue;
    near = x; win = c.window;
    if (!band) band = [x.q1_min, x.q3_min].map((m) => new Date(t + m * 60000).toISOString().slice(0, 19) + "Z");
    break;
  }
  const net = Date.parse(r.time), read = Date.parse(snap.generated_at), lead = (net - read) / 3600000;
  // A listed time outside the closure's window is not taken over the band: one of the two is out of date.
  const listed = FINE[r.net_precision] && lead >= 0 && lead <= LISTED_H && (!win || (net >= Date.parse(win[0]) && net <= Date.parse(win[1])));
  const n = near ? near.launches : p && (p.timing || {}).launches;
  const own = band ? `${span(band[0], band[1])}, the middle half of ${n ? n + " " : ""}past launches from the site, counted from the closure's opening` : "";
  if (listed) {
    return { schedule: true, text: `From the schedule: ${fmt(r.time)}, listed to the ${FINE[r.net_precision]}. With ${LISTED_H} hours to go such a ` +
      `listing was within ${LISTED.min} minutes in ${LISTED.right} of ${LISTED.cases} past launches.` + (own ? ` Launch's own estimate: ${own}.` : "") };
  }
  return own ? { schedule: false, text: `${own[0].toUpperCase()}${own.slice(1)}.` } : null;
}

/* The plane of the scheduled launch `r` in words, from the snapshot's `planes` and `planes_unread`; null where it has
   neither, and for a launch that is not to orbit. */
export function planeNote(r, snap) {
  if (!r || !r.ll2 || (r.kind && r.kind !== "Orbital")) return null;
  const p = ((snap && snap.planes) || []).find((x) => x.launch === r.ll2);
  if (p) {
    const c = p.calibration, at = p.node_local ? `${p.node_kind} about ${p.node_local[0]} to ${p.node_local[1]} local mean solar time`
      : `Node (RAAN) about ${p.node_band[0].toFixed(1)} to ${p.node_band[1].toFixed(1)}°`;
    return `${at}, from the closure's opening and ${c.count} past launches ${c.vehicle === "*" ? "" : "of this vehicle family "}from the site.`;
  }
  const no = ((snap && snap.planes_unread) || {})[r.ll2];
  return no ? noCall(no) + "." : null;
}

/* [west, east] longitudes of the shortest arc holding every longitude: the arc's complement is the widest gap
   between neighbours. east > 180 when the arc crosses the antimeridian. Null for no points. */
export function lonArc(lons) {
  const xs = [...new Set(lons.filter((x) => Number.isFinite(x)).map((x) => ((x + 540) % 360) - 180))].sort((a, b) => a - b);
  if (!xs.length) return null;
  if (xs.length === 1) return [xs[0], xs[0]];
  let gap = xs[0] + 360 - xs[xs.length - 1], west = xs[0], east = xs[xs.length - 1];
  for (let i = 1; i < xs.length; i++) {
    const g = xs[i] - xs[i - 1];
    if (g > gap) { gap = g; west = xs[i]; east = xs[i - 1] + 360; }
  }
  return [west, east];
}

/* Where the flat home view sits north to south: the latitude to centre on and the zoom, so that every latitude in
   `lats` lies inside a map `height` px tall with `top` px clear above it and `bottom` px below (the map's credit box
   covers that strip, and hid a southern pad's ring). `lat` (the usual centre) and `zoom` (the world zoom) are kept
   when they already do that. The zoom drops, by at most `maxOut`, only when the points are taller than the room;
   if they still are, the southern ones stay in view. */
const mercY = (lat) => 0.5 - Math.log(Math.tan(Math.PI / 4 + (Math.max(-85, Math.min(85, lat)) * Math.PI) / 360)) / (2 * Math.PI);
const mercLat = (y) => ((2 * Math.atan(Math.exp((0.5 - y) * 2 * Math.PI)) - Math.PI / 2) * 180) / Math.PI;
export function homeFrame(lats, { zoom, height, lat = 20, top = 16, bottom = 50, maxOut = 1 }) {
  const ys = lats.filter((x) => Number.isFinite(x)).map(mercY), room = height - top - bottom;
  if (!ys.length || !(room > 0)) return { lat, zoom };
  const north = Math.min(...ys), south = Math.max(...ys); // y grows southwards, as a fraction of the world
  const z = (south - north) * 512 * 2 ** zoom > room ? Math.max(zoom - maxOut, Math.log2(room / ((south - north) * 512))) : zoom;
  const w = 512 * 2 ** z, min = south * w - height / 2 + bottom, max = north * w + height / 2 - top;
  const usual = mercY(lat) * w, y = min > max ? min : Math.min(Math.max(usual, min), max);
  return { lat: y === usual ? lat : mercLat(y / w), zoom: z };
}

/* The closures with no listed launch that have an estimated path (launch/unlistedpath.py `estimate`), leaving out a
   row a GCAT launch has flown in (`flown`): the Live map draws these, dashed, and gives each a card. */
export const estimates = (rows) => (rows || []).filter((u) => u && !u.flown && u.estimate && u.estimate.path && Array.isArray(u.estimate.pad));

/* A far area joined to a closure row (unlistedpath.downrange): on its ascent line, or under its ground track. */
export function downrangeText(d) {
  if (d.ascent) return `${d.key}: on the ascent line, ${d.along_nm} NM from the pad (${d.off_deg}° off the bearing to the row's farthest area)`;
  return `${d.key}: under the ${d.inc}° ground track${d.north ? " (northbound)" : ""}, about ${Math.round(d.t_min)} min after liftoff` +
    (d.nm ? `, ${d.nm} NM from its edge` : "");
}

/* An estimate's facts as [label, text] pairs (times are left to the page). */
export function estimateFacts(u) {
  const e = (u && u.estimate) || {}, out = [];
  const ll = (v, p, n) => `${Math.abs(v).toFixed(2)}°${v < 0 ? n : p}`;
  if (Array.isArray(e.pad)) out.push(["Pad", `${ll(e.pad[1], "N", "S")} ${ll(e.pad[0], "E", "W")} (${e.pad_basis})`]);
  if (e.azimuth !== undefined && e.azimuth !== null) out.push(["Azimuth", `${e.azimuth}° from the pad` + ((e.through || []).length ? `, through ${e.through.join(", ")}` : "")]);
  const i = e.inclination;
  out.push(["Inclination", i ? `about ${i.inc}°, ${i.basis}; ${i.n === 1 ? "one launch" : `${i.n} launches, ${i.lo}° to ${i.hi}°`}`
    : "not estimated: the earlier launches on these areas have no inclination in GCAT"]);
  if (e.path && e.path.basis) out.push(["Path", `${e.path.nm} NM drawn: ${e.path.basis}`]);
  if (e.path && coneText(e.path)) out.push(["Cone", coneText(e.path).replace(/^Cone: /, "")]);
  const far = (u.downrange || []).filter((d) => !d.ascent);
  if (far.length) out.push(["Far areas", far.map(downrangeText).join("; ")]);
  const asc = (u.downrange || []).filter((d) => d.ascent);
  if (asc.length) out.push(["Ascent areas joined", asc.map(downrangeText).join("; ")]);
  return out;
}

/* Why a closure is an upper stage's disposal area (launch/live.py disposal), in words. */
export function disposalText(d) {
  if (!d) return "";
  if (d.by === "downrange") return `Far downrange of the closure with no listed launch near ${d.site}: under the ${d.inc}° ground track about ${Math.round(d.t_min)} min after liftoff, past the climb.`;
  if (d.by === "tied") return `On ${d.name || "a scheduled launch"}, ${d.nm.toLocaleString("en-US")} NM from its pad` +
    (d.t_min !== undefined ? `, under its ground track about ${d.t_min} min after NET` : "") +
    (d.after_min !== undefined && d.after_min >= 30 ? `, opening ${d.after_min} min after NET` : "") + ": past the climb's first pass.";
  if (d.by === "named") return `${d.via ? `${d.via}, with the same window over the same area,` : "Its notice"} names ${d.name || "a scheduled launch"} or its vehicle, the only listed launch that fits: ${d.nm.toLocaleString("en-US")} NM from its pad, opening ${d.after_min} min after NET, past the climb's first pass.`;
  if (d.by === "far") return `Tied to no launch, and ${d.site_nm.toLocaleString("en-US")} NM from the nearest launch site, with short windows: no launch's climb reaches that far, so a stage's disposal (or something else falling) is the likely use. It names no launch.`;
  return "";
}
