/* The Live map's layers and filters (25 Nov 2026): which layers show, which sources' areas, which countries,
   how far ahead, one pad site or one scheduled launch, and whether time-only coincidences count. The choice lives in
   the Live tab's address (#live?show=...&src=...&cc=...&open=...&site=...&launch=...&match=place), so a view can be
   shared; only what differs from the default is written. Pure functions: app.js draws, tests/test_layers.py checks
   these in Node. The lists below the map stay complete whatever is chosen here, except that match=place leaves the
   time-only rows out of the coincidence list. */

export const SHOW = ["areas", "paths", "pads", "recent", "zones", "heat", "off"];

/* The past-closure heat layer (data/dropheat.json, launch/dropheat.py): for the chosen site, or every site summed
   when none is chosen, one square per grid cell that two or more past launches had a closure area over, with `n`,
   how many. `about` says what was counted, for the map key. Off by default ("heat" in show). */
export function heatFc(doc, site) {
  const all = (doc && doc.sites) || {}, d = (doc && doc.cell_deg) || 0.25;
  const names = site ? (all[site] ? [site] : []) : Object.keys(all);
  const n = new Map(), about = { site: site || "", sites: names.length, launches: 0, left_out: 0, first: "", last: "" };
  names.forEach((name) => {
    const s = all[name];
    about.launches += s.launches; about.left_out += s.left_out;
    if (s.first && (!about.first || s.first < about.first)) about.first = s.first;
    if (s.last && s.last > about.last) about.last = s.last;
    for (let k = 0; k + 2 < s.cells.length; k += 3) {
      const key = s.cells[k] + "," + s.cells[k + 1];
      n.set(key, (n.get(key) || 0) + s.cells[k + 2]);
    }
  });
  // Each cell twice: its square (drawn close in) and its centre (the heat map drawn at world zoom, map.js).
  const features = [...n].flatMap(([key, c]) => {
    const [i, j] = key.split(",").map(Number), x = i * d, y = j * d;
    return [{ type: "Feature", properties: { n: c },
      geometry: { type: "Polygon", coordinates: [[[x, y], [x + d, y], [x + d, y + d], [x, y + d], [x, y]]] } },
    { type: "Feature", properties: { n: c }, geometry: { type: "Point", coordinates: [x + d / 2, y + d / 2] } }];
  });
  return { fc: { type: "FeatureCollection", features }, about };
}
export const SRC = ["notam", "nga", "tfr"];
export const CC = ["us", "cn", "ru", "other"];
/* How soon a closure is open (21 Dec 2026): open now, within 6, 24 or 72 hours, 7 or 14 days, or any time (""). A
   launch is kept when its NET falls before the same horizon; "now" keeps launches due within the hour. */
export const OPEN = ["", "now", "6h", "24h", "72h", "7d", "14d"];
export const OPEN_H = { now: 0, "6h": 6, "24h": 24, "72h": 72, "7d": 168, "14d": 336 };
const LEGACY_WITHIN = { 1: "24h", 3: "72h", 7: "7d", 14: "14d" };   // the older address's days ahead
export const MATCH = ["all", "place"];   // place: time-only coincidences left out
/* Kinds of closure and launch (21 Dec 2026), each shown, hidden or shown alone ("only"); several "only" choices
   keep what is in any of them. re: reentry and space debris: the notice's own text names a reentry (`reentry`,
   launch/live.py names_reentry) or says space debris or falling debris (`debris`, names_debris; launch-1.53);
   mt: a missile test: a closure in a missile test area (isTest), or a launch GCAT or Launch Library 2 lists as a
   missile test; mf: a NOTAM that says missile firing outside the known test areas, which does not say whether it is
   a test, training or an exercise (hidden at first, as the other non-launch NOTAMs are); mc: a launch GCAT lists as
   fired in combat. No notice marks a combat launch ahead of time, so no closure is "mc". */
export const KINDS = ["re", "mt", "mf", "mc"];
export const TRI = ["show", "hide", "only"];
/* Stage roles (launch/stages.py) of a closure on a launch's path, read from where the same vehicle's past launches
   from the site dropped parts; "none" is a closure with no role. */
export const STAGE = { first: "first stage", middle: "fairing or middle stage", upper: "upper stage", none: "" };
/* How a closure stands to the schedule: "tied" lies on a scheduled launch's estimated path or at its pad;
   "flown" was tied to a launch that has since flown while its notice is still open (snapshot area `flown`,
   launch/live.py mark_flown; launch-1.53), left out by default; "unlisted" is near a launch site while the schedule
   lists nothing from it (snapshot `unlisted`); "other" the rest. */
export const REL = ["tied", "unlisted", "other", "flown"];
/* More to narrow by (9 Dec 2026). Closures: rel (above), iss (the issuing state's code, "nav" for a navigational
   warning, "none" when the notice gives no state) and q (words that must all be in the notice's id, place names,
   hazard or state). Scheduled launches: veh (Launch Library 2's vehicle name, so a variant), orb (orbit class) and
   pad (padOf: the site and GCAT's pad code, else the site and Launch Library 2's pad name, the same key as
   History's pad filter); like site and launch, each keeps those launches and the closures that coincide with them. */
export const DEFAULT = Object.freeze({ show: ["areas", "paths", "pads"], src: [...SRC], cc: [...CC], open: "",
  site: "", launch: "", match: "all", rel: ["tied", "unlisted", "other"], iss: "", q: "", veh: "", orb: "", pad: "", stage: "",
  re: "show", mt: "show", mf: "hide", mc: "show", fresh: false, prov: [], xprov: [], at: "" });
/* A moment on the time slider (launch-1.63): `at` is the start of one hour, UTC ("2026-12-24T15:00Z"), within the
   next AT_HOURS hours. A closure shows when one of its windows is open in that hour; a scheduled launch when its
   window (Launch Library 2's window_start to window_end) overlaps the hour, else when its NET falls in it. A NET
   coarser than a day is a placeholder, so that launch shows only with no time chosen. A closure with no readable
   window stays, as with "Open". In the address: at=2026-12-24T15:00Z. An hour already past, or past the slider's
   end, is dropped (atSettle). */
export const AT_HOURS = 336;
const HOUR = 3600000;
const atStr = (t) => new Date(t).toISOString().slice(0, 13) + ":00Z";
/* The hour a value names, written one way ("" when it names none). Minutes and seconds are dropped. */
export function atParse(v) {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2})(?::\d{2}(?::\d{2}(?:\.\d+)?)?)?Z$/.exec(String(v || "").trim());
  if (!m) return "";
  const t = Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4]);
  return Number.isFinite(t) && atStr(t).slice(0, 13) === `${m[1]}-${m[2]}-${m[3]}T${m[4]}` ? atStr(t) : "";
}
/* The hour now falls in, and the slider's position (hours after it) for a chosen hour: null when none is chosen or
   it lies outside the slider. */
export const atNow = (now) => { const t = ms(now); return t === null ? null : Math.floor(t / HOUR) * HOUR; };
export function atOffset(at, now) {
  const t = ms(atParse(at)), t0 = atNow(now);
  if (t === null || t0 === null) return null;
  const h = Math.round((t - t0) / HOUR);
  return h >= 0 && h <= AT_HOURS ? h : null;
}
/* The hour at a slider position. */
export const atAt = (h, now) => { const t0 = atNow(now); return t0 === null ? "" : atStr(t0 + Math.max(0, Math.min(AT_HOURS, h)) * HOUR); };
/* A chosen hour the slider still holds, else "". */
export const atSettle = (at, now) => (atOffset(at, now) === null ? "" : atParse(at));
/* Does a span (ISO start, end) overlap the hour from `at`? A span that ends as the hour starts does not; a moment
   (start = end) does when it falls in the hour. null when the span is unreadable. */
export function inHour(start, end, at) {
  const a = ms(atParse(at)), s0 = ms(start), e0 = ms(end);
  if (a === null || s0 === null || e0 === null) return null;
  return s0 < a + HOUR && Math.max(e0, s0 + 1) > a;
}
/* Is a closure open in the chosen hour? With none chosen, or no readable window, yes. */
export function openAt(a, at) {
  if (!at) return true;
  const ws = (a.windows || []).map((w) => inHour(w.start, w.end, at)).filter((x) => x !== null);
  return !ws.length || ws.includes(true);
}
/* Is a scheduled launch's window open in the chosen hour? `win` ({ start, end }) is its window, where listed. */
export function launchAt(at, net, precision, win) {
  if (!at) return true;
  if (coarseNet(precision)) return false;
  const w = win ? inHour(win.start, win.end, at) : null;
  return w !== null ? w : inHour(net, net, at) === true;
}
/* Launch providers (launch-1.60), each shown, hidden or shown alone: `prov` holds the providers shown alone, `xprov`
   the hidden ones, by the name Launch Library 2 lists ("SpaceX"). In the address: prov=SpaceX|Rocket Lab and
   xprov=SpaceX. A scheduled launch goes by the provider Launch Library 2 lists for it; a closure by the providers of
   the scheduled launches it is tied to (on the path or at the pad); a closure tied to a launch that has flown by that
   launch's vehicle; a closure with no listed launch by Launch's vehicle call, where one is made. A vehicle's provider
   (vehicleProviders) is the one the schedule's launches of that vehicle all list; Falcon 9, Falcon Heavy and Starship
   are SpaceX's whatever the schedule holds. A closure tied to no launch, and one whose vehicle is not called, has no
   provider: it stays while a provider is hidden and is left out while one is shown alone. */
export const PROV_FIRST = "SpaceX";
const PROV_FIXED = { "Falcon 9": "SpaceX", "Falcon Heavy": "SpaceX", Starship: "SpaceX" };
const names = (v) => [...new Set(String(v || "").split("|").map((x) => x.trim().slice(0, 80)).filter(Boolean))].slice(0, 20);
/* Vehicle name -> provider, from the scheduled launches (records with `provider`; both GCAT's and Launch Library 2's
   vehicle names are keys). A vehicle the schedule lists under two providers gets none. */
export function vehicleProviders(records) {
  const seen = new Map();
  (records || []).forEach((r) => {
    if (!r || !r.provider) return;
    [r.vehicle, r.ll2_vehicle].filter(Boolean).forEach((v) => { if (!seen.has(v)) seen.set(v, new Set()); seen.get(v).add(r.provider); });
  });
  const out = new Map(Object.entries(PROV_FIXED));
  seen.forEach((ps, v) => { if (out.has(v)) return; if (ps.size === 1) out.set(v, [...ps][0]); });
  return out;
}
/* A launch record's provider: the listed one, else its vehicle's (`vp`: vehicleProviders), else "". */
export const providerOf = (r, vp) => (r && (r.provider || (vp && (vp.get(r.vehicle) || vp.get(r.ll2_vehicle))))) || "";
/* The provider behind a closure row with no listed launch (snapshot `unlisted`): its vehicle call's, where made. */
export const callProvider = (u, vp) => { const c = ((u || {}).call || {}).vehicle; return (c && c.made && c.value && vp && vp.get(c.value)) || ""; };
/* Notice key -> [providers] for the closures that take a provider from something other than a scheduled launch: the
   notices of a closure with no listed launch whose vehicle is called, and the closures tied to a launch that has
   flown (`flown`: [{ id, ll2 }], looked up in `records`, every record of the page). */
export function closureProviders(unlisted, areas, records, vp) {
  const out = new Map(), add = (k, p) => { if (!k || !p) return; const xs = out.get(k) || []; if (!xs.includes(p)) xs.push(p); out.set(k, xs); };
  (unlisted || []).forEach((u) => { const p = callProvider(u, vp); (u.notices || []).forEach((n) => add(n.key, p)); });
  const byId = new Map();
  (areas || []).forEach((a) => (a.flown || []).forEach((f) => {
    if (!byId.size) (records || []).forEach((r) => { byId.set(r.id, r); if (r.ll2) byId.set("ll2:" + r.ll2, r); });
    add(a.key || a.id, providerOf(byId.get(f.id) || byId.get("ll2:" + f.ll2), vp));
  }));
  return out;
}
/* A closure's providers: those of the scheduled launches it is tied to, else what `calls` (closureProviders) gives. */
export function areaProviders(a, launches, calls) {
  const out = [...new Set((launches || []).map((r) => r.provider).filter(Boolean))];
  return out.length ? out : (calls && calls.get(a.key || a.id)) || [];
}
/* Do the provider choices keep a thing of these providers? With none of its own it stays unless a provider is shown
   alone; else one shown alone must be among them, or one of them must not be hidden. */
export function provKept(provs, s) {
  const only = s.prov || [], hide = s.xprov || [];
  if (!only.length && !hide.length) return true;
  if (!provs.length) return !only.length;
  return only.length ? provs.some((p) => only.includes(p)) : provs.some((p) => !hide.includes(p));
}
const TEXT = ["site", "launch", "match", "iss", "q", "veh", "orb", "pad", "stage"];
export const vehOf = (r) => (r && (r.ll2_vehicle || r.vehicle)) || "";
export const padOf = (r) => { const p = r && (r.pad_code || r.pad_name); return p ? (r.site ? `${r.site} · ${p}` : p) : ""; };
export const issuer = (a) => a.state || (a.source === "faa-tfr" ? "US" : a.source === "cordon-navwarn" ? "nav" : "none");
/* A NOTAM's flight information region: the four letters after its number ("A6576/26 ZLHW"). TFRs and navigational
   warnings carry none. */
export const firOf = (a) => { const m = a && a.source === "faa-nms" && /^\S+\s+([A-Z]{4})\b/.exec(a.id || ""); return m ? m[1] : ""; };
/* Does a closure answer the "Issued by" choice: a state's code, "nav", "none", or "fir:" and a FIR? */
export const issuedBy = (a, iss) => (!iss ? true : iss.startsWith("fir:") ? firOf(a) === iss.slice(4) : issuer(a) === iss);
/* Is one of the launch choices set? */
export const narrowed = (s) => !!(s.site || s.launch || s.veh || s.orb || s.pad);

const BIG = { US: "us", CN: "cn", RU: "ru" };
export const group = (cc) => BIG[cc] || "other";
const list = (v, allowed) => [...new Set(String(v).split(",").map((s) => s.trim()).filter((s) => allowed.includes(s)))];
const same = (a, b) => a.length === b.length && a.every((x) => b.includes(x));

/* The state from the part of the Live tab's address after "?". Unknown names are dropped; a list left empty by
   them falls back to the default, so a mistyped address never hides everything. "none" is an empty list on
   purpose. */
export function parse(query) {
  const p = new URLSearchParams(query || "");
  const pick = (k, allowed) => {
    if (!p.has(k)) return [...DEFAULT[k]];
    if (p.get(k) === "none") return [];
    const v = list(p.get(k), allowed);
    return v.length ? v : [...DEFAULT[k]];
  };
  const open = p.has("open") ? p.get("open") : LEGACY_WITHIN[p.get("within")] || "";
  const text = (k) => (p.get(k) || "").trim().slice(0, 120);
  const tri = (k) => (TRI.includes(p.get(k)) ? p.get(k) : DEFAULT[k]);
  return { show: pick("show", SHOW), src: pick("src", SRC), cc: pick("cc", CC), open: OPEN.includes(open) ? open : DEFAULT.open,
    site: p.get("site") || "", launch: p.get("launch") || "", match: MATCH.includes(p.get("match")) ? p.get("match") : DEFAULT.match,
    rel: pick("rel", REL), iss: text("iss"), q: text("q"), veh: text("veh"), orb: text("orb"), pad: text("pad"),
    stage: Object.keys(STAGE).includes(p.get("stage")) ? p.get("stage") : "", re: tri("re"), mt: tri("mt"), mf: tri("mf"), mc: tri("mc"), fresh: p.get("new") === "1",
    prov: names(p.get("prov")), xprov: names(p.get("xprov")).filter((x) => !names(p.get("prov")).includes(x)), at: atParse(p.get("at")) };
}

/* The address query for a state: "" when it is the default. Lists keep their canonical order. */
export function query(s) {
  const p = new URLSearchParams();
  const put = (k, allowed) => {
    if (same(s[k], DEFAULT[k])) return;
    p.set(k, s[k].length ? allowed.filter((x) => s[k].includes(x)).join(",") : "none");
  };
  put("show", SHOW); put("src", SRC); put("cc", CC); put("rel", REL);
  KINDS.forEach((k) => { if (s[k] && s[k] !== DEFAULT[k]) p.set(k, s[k]); });
  if (s.open) p.set("open", s.open);
  if (s.fresh) p.set("new", "1");
  TEXT.forEach((k) => { if (s[k] && s[k] !== DEFAULT[k]) p.set(k, s[k]); });
  ["prov", "xprov"].forEach((k) => { if ((s[k] || []).length) p.set(k, s[k].join("|")); });
  if (s.at) p.set("at", s.at);
  return p.toString().replace(/%2C/g, ",").replace(/%3A/g, ":").replace(/%7C/g, "|");
}

/* A site or launch the page's data no longer has (a launch that has flown, a mistyped name) is dropped, so an old
   address or a saved choice never hides everything. `lists` ({ veh, orb, pad, iss }: what this run's data has)
   does the same for those choices; one left out is not checked. */
export const settle = (s, sites, launches, lists = {}) => {
  const out = { ...s, site: sites.includes(s.site) ? s.site : "", launch: launches.includes(s.launch) ? s.launch : "" };
  ["veh", "orb", "pad", "iss"].forEach((k) => { if (lists[k] && !lists[k].includes(out[k]) && !(k === "iss" && out[k].startsWith("fir:") && lists.fir && lists.fir.includes(out[k].slice(4)))) out[k] = ""; });
  if (lists.prov) ["prov", "xprov"].forEach((k) => { out[k] = (out[k] || []).filter((x) => lists.prov.includes(x)); });
  return out;
};

/* Coincidences the match choice keeps. */
export const matchShown = (m, s) => s.match !== "place" || m.level !== "time" || !!m.named;

/* The scheduled launches each notice coincides with in time and place (or grouped), with their sites:
   notice key -> [{ launch, site }]. A notice in here is read from those pads, not from the nearest one. */
export function placedPads(records, matches) {
  const site = new Map((records || []).filter((r) => r.ll2 && r.site).map((r) => [r.ll2, r.site])), out = new Map();
  (matches || []).forEach((m) => {
    if (!m.area || m.level === "time" || !site.has(m.launch)) return;
    const xs = out.get(m.area) || [];
    if (!xs.some((x) => x.launch === m.launch)) xs.push({ launch: m.launch, site: site.get(m.launch) });
    out.set(m.area, xs);
  });
  return out;
}

/* What a chosen site or launch narrows the map and the board to: null when neither is chosen. `launches` are the
   scheduled launches' ids (Launch Library 2); `areas` the indexes in the live areas of the closures that coincide
   with them and, for a site alone, of the areas whose launch-timing note names that site and that coincide with no
   launch in time and place. */
export function focus(s, records, matches, areas) {
  if (!narrowed(s)) return null;
  const picked = (records || []).filter((r) => r.status === "upcoming" && launchPicked(r, s));
  const ids = new Set(picked.map((r) => r.ll2)), out = new Set();
  picked.forEach((r) => ((r.live || {}).closures || []).forEach((c) => { if (matchShown(c, s)) out.add(c.i); }));
  (matches || []).forEach((m) => { if (ids.has(m.launch) && m.area_i !== undefined && matchShown(m, s)) out.add(m.area_i); });
  const placed = placedPads(records, matches);
  if (s.site && !s.launch && !s.veh && !s.orb && !s.pad) (areas || []).forEach((a, i) => { if (a.expect && a.expect.site === s.site && !placed.has(a.key || a.id)) out.add(i); });
  return { launches: ids, areas: out };
}
/* Does a launch record answer the site, launch, vehicle, orbit and pad choices? */
export function launchPicked(r, s) {
  return (!s.launch || r.ll2 === s.launch) && (!s.site || r.site === s.site) && (!s.veh || vehOf(r) === s.veh)
    && (!s.orb || (r.orbit || "Not known") === s.orb) && (!s.pad || padOf(r) === s.pad);
}

/* A closure's standing (REL): `launches` are the scheduled launches it is tied to, `unlisted` the keys of the notices
   near a site with nothing listed. A scheduled launch's tie wins over a flown one's. */
export const relOf = (a, launches, unlisted) => (launches && launches.length ? "tied"
  : a && (a.flown || []).length ? "flown"
  : unlisted && unlisted.has(a.key || a.id) ? "unlisted" : "other");

/* The words a search reads on a closure, lower case. */
export const areaText = (a) => [a.key, a.id, a.label, a.hazard, a.state, a.off_live, (a.expect || {}).site,
  ...(a.regions || []), ...(a.broadcasts || []).map((b) => b.id)].filter(Boolean).join(" ").toLowerCase();
const found = (a, q) => { const t = areaText(a); return q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => t.includes(w)); };

/* A closure in a missile test area (launch/testareas.py): not one a listed launch fits, nor one whose text says it is
   something other than missile firing. A notice of missile firing in one is a missile test closure ("mt"), whatever
   the "off" layer says. */
export const isTest = (a) => !!a.test_area && !a.test_area.listed && (!a.off_live || a.off_live === "missile firing");

/* Does a closure name a reentry? The snapshot's `reentry` (the notice's full text, launch-1.46), else its label or
   hazard, for a snapshot written before that. */
const REENTRY = /\bRE-?\s?ENTRY\b/i;
export const isReentry = (a) => !!a && (!!a.reentry || [a.label, a.hazard].some((x) => typeof x === "string" && REENTRY.test(x)));
/* Does a closure say space debris or falling debris? The snapshot's `debris` (the full text, launch-1.53), else an NGA
   warning's hazard "space debris". Such a notice covers a stage falling during a launch and a reentry alike. */
export const isDebris = (a) => !!a && (!!a.debris || (typeof a.hazard === "string" && /\bspace debris\b/i.test(a.hazard)));
/* Is a closure an upper stage's disposal area (launch/live.py disposal, launch-1.57): far downrange of a launch or of
   a closure with no listed launch, beyond the ascent's first pass, or far from every launch site? */
export const isDisposal = (a) => !!a && !!a.disposal;
/* Which part of the "Reentry and space debris" kind a closure is in: "disposal" (an upper stage's disposal area, by
   where and when it lies, whatever its text says), "reentry" (its text says reentry), "debris" (it says space debris
   or falling debris), or "". */
export const RE_PARTS = ["disposal", "reentry", "debris"];
export const reentryPart = (a) => (isDisposal(a) ? "disposal" : isReentry(a) ? "reentry" : isDebris(a) ? "debris" : "");
/* The kinds (KINDS) a closure or a launch is of. */
export function areaKinds(a) {
  const out = [];
  if (reentryPart(a)) out.push("re");
  if (isTest(a)) out.push("mt");
  else if (a.off_live === "missile firing") out.push("mf");
  return out;
}
const MISSILE_TEST = ["Missile test", "Lofted missile test"];   // launch/programs.py KINDS
export const launchKinds = (r) => (!r ? [] : MISSILE_TEST.includes(r.kind) ? ["mt"] : r.kind === "Combat launch" ? ["mc"] : []);
/* Do the kind choices keep a thing of these kinds? One hidden kind hides it; with any kind "only", it must be one of them. */
export function kindKept(kinds, s) {
  if (kinds.some((k) => (s[k] || DEFAULT[k]) === "hide")) return false;
  const only = KINDS.filter((k) => s[k] === "only");
  return !only.length || kinds.some((k) => only.includes(k));
}
/* The stage roles (STAGE keys) the launches a closure lies on give it (area index i), or ["none"]. */
export function stagesOf(i, launches) {
  const out = new Set();
  (launches || []).forEach((r) => (((r.live || {}).closures) || []).forEach((c) => {
    if (c.i === i && c.stage && c.stage.role) { const k = Object.keys(STAGE).find((x) => STAGE[x] === c.stage.role); if (k) out.add(k); }
  }));
  return out.size ? [...out] : ["none"];
}
/* Is a closure open before the horizon (OPEN) and not yet closed? One with no readable window is kept. */
export function openBy(a, open, now) {
  if (!open) return true;
  const t0 = ms(now), t1 = t0 === null ? null : t0 + OPEN_H[open] * 3600000;
  const ws = (a.windows || []).filter((w) => ms(w.start) !== null && ms(w.end) !== null);
  return !ws.length || t0 === null || ws.some((w) => ms(w.start) <= t1 && ms(w.end) >= t0);
}

/* The closure choices alone (source, country, standing, issuer, words, how soon, kind, stage role), without the layer
   switch: the area list under the map follows these too. `i` is the closure's index in the live areas (for its stage
   roles). A non-launch NOTAM shows only with the "off" layer, except the missile firings, which their own kind
   choice governs. */
export function areaKept(a, launches, s, now, unlisted, i, calls) {
  if (a.off_live && a.off_live !== "missile firing" && !isTest(a) && !s.show.includes("off")) return false;
  if (!kindKept(areaKinds(a), s)) return false;
  if (!provKept(areaProviders(a, launches, calls), s)) return false;
  if (!s.src.includes(srcKind(a))) return false;
  if (!s.cc.includes(areaGroup(a, launches))) return false;
  if (s.rel && !s.rel.includes(relOf(a, launches, unlisted))) return false;
  if (s.iss && !issuedBy(a, s.iss)) return false;
  if (s.q && !found(a, s.q)) return false;
  if (s.stage && !stagesOf(i, launches).includes(s.stage)) return false;
  if (s.fresh && !a.isNew) return false;   // new since the last visit (fresh.js)
  if (!openAt(a, s.at)) return false;   // the time slider
  return openBy(a, s.open, now);
}
/* Has the viewer narrowed the closures (anything but the layer switches)? */
export const closuresNarrowed = (s) => !same(s.src, DEFAULT.src) || !same(s.cc, DEFAULT.cc) || !same(s.rel || DEFAULT.rel, DEFAULT.rel)
  || !!s.iss || !!s.q || !!s.open || !!s.stage || KINDS.some((k) => (s[k] || DEFAULT[k]) !== DEFAULT[k]) || narrowed(s)
  || !!(s.prov || []).length || !!(s.xprov || []).length || !!s.at;

/* Which source filter an area answers to: FAA NOTAMs (NMS), FAA space-operations TFRs, or a navigational warning
   (NGA's via Cordon, or the ones Orbit reads). */
export const srcKind = (a) => (a.source === "faa-tfr" ? "tfr" : a.source === "faa-nms" ? "notam" : "nga");

/* An area's country group: the country of the first scheduled launch whose path it lies on, else the issuing state
   (a TFR is the United States'), else "other". */
export function areaGroup(a, launches) {
  if (launches && launches.length && launches[0].actor) return group(launches[0].actor);
  if (a.source === "faa-tfr") return "us";
  return group(a.state);
}

const ms = (iso) => { const t = Date.parse(iso || ""); return Number.isFinite(t) ? t : null; };
const horizon = (now, open) => (open ? ms(now) + Math.max(1, OPEN_H[open]) * 3600000 : Infinity);

/* An area shows when the closure layer is on and the closure choices keep it (areaKept). With "any time" every live
   area shows, as the map drew them before the filters. One with no readable window shows (the list says "see the
   notice"). */
export function areaShown(a, launches, s, now, unlisted, i, calls) {
  return s.show.includes("areas") && areaKept(a, launches, s, now, unlisted, i, calls);
}

/* NET precisions finer than a week: the how-far-ahead choice can test these against the horizon. A coarser NET (a
   week, month, quarter or year) is a placeholder instant, so it shows only with "any time". */
const FINE = ["", "second", "minute", "hour", "morning", "afternoon", "day", "closure window"];
export const coarseNet = (precision) => !FINE.includes(String(precision || "").toLowerCase());

/* A scheduled launch shows when its country is on and its NET is before the horizon. A NET already passed (a launch
   that slipped without word) still shows, as the schedule does, until the schedule drops it. With an hour on the
   time slider, its window (`win`, { start, end }) must be open then (launchAt). */
export function launchShown(actor, net, s, now, precision, kinds = [], isNew = false, provider = "", win = null) {
  if (!s.cc.includes(group(actor))) return false;
  if (!provKept(provider ? [provider] : [], s)) return false;
  if (s.fresh && !isNew) return false;   // new since the last visit (fresh.js)
  if (!kindKept(kinds, s)) return false;
  if (s.open && coarseNet(precision)) return false;
  if (!launchAt(s.at, net, precision, win)) return false;
  const t = ms(net), t1 = horizon(now, s.open);
  return t === null || ms(now) === null || t <= t1;
}

/* Markers ({at: [lon, lat], ...}) in groups: each joins the first group holding a marker within `km` of it. */
export function stacks(marks, km) {
  const rad = Math.PI / 180, near = (a, b) => {
    const dl = (b[1] - a[1]) * rad, dn = (b[0] - a[0]) * rad;
    const h = Math.sin(dl / 2) ** 2 + Math.cos(a[1] * rad) * Math.cos(b[1] * rad) * Math.sin(dn / 2) ** 2;
    return 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(h))) <= km;
  };
  const out = [];
  marks.forEach((m) => { const g = out.find((s) => s.some((x) => near(x.at, m.at))); if (g) g.push(m); else out.push([m]); });
  return out;
}

/* A launch of the past seven days shows on the map when that layer and its country are on. */
export const recentShown = (r, s, vp) => s.show.includes("recent") && s.cc.includes(group(r.actor))
  && !s.launch && launchPicked(r, s) && kindKept(launchKinds(r), s) && provKept([providerOf(r, vp)].filter(Boolean), s);

/* "Showing 12 of 65 areas and 4 of 10 scheduled launches" for the line under the controls. */
export function summary(nAreas, ofAreas, nLaunches, ofLaunches) {
  const pl = (n, w) => `${n} ${w}${n === 1 ? "" : w.endsWith("h") ? "es" : "s"}`;
  return `Showing ${nAreas} of ${pl(ofAreas, "area")} and ${nLaunches} of ${pl(ofLaunches, "scheduled launch")} on the map.`;
}
