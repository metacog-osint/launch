/* The Live map's filter menu (21 Dec 2026): how many closures and scheduled launches each choice would keep, given
   every other choice as it stands, and the active choices in words. Pure functions over layers.js; app.js draws the
   menu and tests/test_menu.py checks these in Node.

   ctx: { now, areas: [{ a, i, launches }] (every live area with its index and the launches it lies on),
          launches: [{ id, actor, net, precision, rec }] (the scheduled launches; rec is the upcoming record, with
          `kind`), recent (launches of the past 7 days), records (the upcoming records, for layers.focus), matches,
          unlisted (Set of notice keys), vp (layers.vehicleProviders), calls (layers.closureProviders) };
          each of `launches` may carry `provider` (Launch Library 2's) and `win` (its window, { start, end }) */
import * as L from "./layers.js";

/* The closures and launches a state keeps, as two counts; `fa` and `fl` narrow what is counted. */
export function tally(s, ctx, fa = () => true, fl = () => true) {
  const only = L.focus(s, ctx.records, ctx.matches, (ctx.areas || []).map((x) => x.a));
  let areas = 0, launches = 0;
  (ctx.areas || []).forEach((x) => {
    if (fa(x) && L.areaKept(x.a, x.launches, s, ctx.now, ctx.unlisted, x.i, ctx.calls) && (!only || only.areas.has(x.i))) areas += 1;
  });
  (ctx.launches || []).forEach((x) => {
    if (fl(x) && (!only || only.launches.has(x.id)) && L.launchShown(x.actor, x.net, s, ctx.now, x.precision, L.launchKinds(x.rec), !!x.isNew, provOf(x, ctx), x.win || null)) launches += 1;
  });
  // Launches of the past 7 days count while their layer is on (layers.recentShown).
  (ctx.recent || []).forEach((r) => { if (fl({ rec: r, actor: r.actor, recent: true }) && L.recentShown(r, s, ctx.vp)) launches += 1; });
  return { areas, launches };
}
/* The provider of one of ctx.launches, or of a past-week launch ({ rec, recent }). */
const provOf = (x, ctx) => x.provider || L.providerOf(x.rec, ctx.vp);
const NONE = () => false;
const LAUNCH_KEYS = ["site", "pad", "veh", "orb"];

/* Every choice's counts: "src-notam", "rel-tied", "cc-us", "kind-re", "open-6h", "iss-CN", "iss-fir:ZLHW",
   "stage-first", "site-<name>", "pad-<key>", "veh-<name>", "orb-<name>", "launch-<id>"; an empty value ("site-") is
   the "every" choice. Each counts what that choice would keep with every other choice as it is. `lists` holds the
   values to count for iss (states), fir, site, pad, veh, orb, launch and prov. "prov-<name>" counts that provider's
   closures and launches with the provider choices set aside; "prov-" the closures that have no provider. */
export function facets(s, ctx, lists = {}) {
  const n = {};
  const put = (k, c) => { n[k] = c; };
  L.SRC.forEach((v) => put("src-" + v, tally({ ...s, src: [...L.SRC] }, ctx, (x) => L.srcKind(x.a) === v, NONE)));
  L.REL.forEach((v) => put("rel-" + v, tally({ ...s, rel: [...L.REL] }, ctx, (x) => L.relOf(x.a, x.launches, ctx.unlisted) === v, NONE)));
  L.CC.forEach((v) => put("cc-" + v, tally({ ...s, cc: [...L.CC] }, ctx, (x) => L.areaGroup(x.a, x.launches) === v, (x) => L.group(x.actor) === v)));
  L.KINDS.forEach((k) => put("kind-" + k, tally({ ...s, [k]: "only" }, ctx, (x) => L.areaKinds(x.a).includes(k), (x) => L.launchKinds(x.rec).includes(k))));
  // The parts of "Reentry and space debris", kept apart: an upper stage's disposal area (by where and when it lies);
  // else the text says reentry; else it says space debris.
  L.RE_PARTS.forEach((p) => put("kind-re-" + p, tally({ ...s, re: "only" }, ctx, (x) => L.reentryPart(x.a) === p, NONE)));
  const anyProv = { ...s, prov: [], xprov: [] };
  (lists.prov || []).forEach((v) => put("prov-" + v, tally(anyProv, ctx, (x) => L.areaProviders(x.a, x.launches, ctx.calls).includes(v), (x) => provOf(x, ctx) === v)));
  put("prov-", tally(anyProv, ctx, (x) => !L.areaProviders(x.a, x.launches, ctx.calls).length, NONE));
  put("new-1", tally({ ...s, fresh: true }, ctx));
  L.OPEN.forEach((v) => put("open-" + v, tally({ ...s, open: v }, ctx)));
  ["", ...(lists.iss || []), ...(lists.fir || []).map((f) => "fir:" + f)].forEach((v) => put("iss-" + v, tally({ ...s, iss: v }, ctx)));
  ["", ...Object.keys(L.STAGE)].forEach((v) => put("stage-" + v, tally({ ...s, stage: v }, ctx)));
  LAUNCH_KEYS.forEach((k) => ["", ...(lists[k] || [])].forEach((v) => put(`${k}-${v}`, tally({ ...s, [k]: v, launch: "" }, ctx))));
  const free = { ...s, site: "", pad: "", veh: "", orb: "" };
  ["", ...(lists.launch || [])].forEach((v) => put("launch-" + v, tally({ ...free, launch: v }, ctx)));
  return n;
}

/* A count in words for a chip's or an option's title: "3 closures and 1 launch". */
export function countWords(c) {
  const pl = (k, w) => `${k} ${w}${k === 1 ? "" : w.endsWith("h") ? "es" : "s"}`;
  if (!c) return "";
  if (c.areas && c.launches) return `${pl(c.areas, "closure")} and ${pl(c.launches, "launch")}`;
  return c.launches ? pl(c.launches, "launch") : pl(c.areas, "closure");
}

const SRC_NAME = { notam: "NOTAMs", nga: "navigational warnings", tfr: "FAA TFRs" };
const REL_NAME = { tied: "on a launch's path", unlisted: "with no listed launch", other: "on no path", flown: "flown, notice still open" };
const CC_NAME = { us: "United States", cn: "China", ru: "Russia", other: "everyone else" };
export const KIND_NAME = { re: "Reentry and space debris", mt: "Missile tests", mf: "Missile firings, purpose not said", mc: "Missiles fired in combat" };
export const OPEN_NAME = { "": "any time", now: "open now", "6h": "in the next 6 hours", "24h": "in the next 24 hours",
  "72h": "in the next 72 hours", "7d": "in the next 7 days", "14d": "in the next 14 days" };
export const STAGE_NAME = { first: "first stage", middle: "fairing or middle stage", upper: "upper stage", none: "no stage role" };

/* A list choice in words: "only NOTAMs", "NOTAMs and FAA TFRs", "none". */
function listWords(chosen, all, names) {
  if (!chosen.length) return "none";
  const w = all.filter((x) => chosen.includes(x)).map((x) => names[x]);
  return chosen.length === 1 ? "only " + w[0] : w.join(", ");
}

/* The active choices in words, in the menu's order. `name` ({ iss(v), launch(id) }) names an issuer and a launch. */
export function active(s, name = {}) {
  const D = L.DEFAULT, out = [], same = (a, b) => a.length === b.length && a.every((x) => b.includes(x));
  if (!same(s.src, D.src)) out.push("Closures: " + listWords(s.src, L.SRC, SRC_NAME));
  L.KINDS.forEach((k) => { if (s[k] !== D[k]) out.push(`${KIND_NAME[k]}: ${s[k] === "only" ? "only these" : s[k] === "hide" ? "hidden" : "shown"}`); });
  if (!same(s.rel, D.rel)) out.push("Standing: " + listWords(s.rel, L.REL, REL_NAME));
  if ((s.prov || []).length) out.push("Provider: only " + s.prov.join(", "));
  if ((s.xprov || []).length) out.push("Provider hidden: " + s.xprov.join(", "));
  if (s.fresh) out.push(name.since ? "New since " + name.since : "New since your last visit");
  if (s.open) out.push("Open: " + OPEN_NAME[s.open]);
  if (s.at) out.push("Open at " + (name.at ? name.at(s.at) : s.at));
  if (s.iss) out.push("Issued by: " + (name.iss ? name.iss(s.iss) : s.iss));
  if (s.stage) out.push("Stage role: " + STAGE_NAME[s.stage]);
  if (s.q) out.push(`Words: "${s.q}"`);
  if (s.site) out.push("Site: " + s.site);
  if (s.pad) out.push("Pad: " + s.pad);
  if (s.veh) out.push("Vehicle: " + s.veh);
  if (s.orb) out.push("Orbit: " + s.orb);
  if (s.launch) out.push("Launch: " + (name.launch ? name.launch(s.launch) : s.launch));
  if (!same(s.cc, D.cc)) out.push("Countries: " + listWords(s.cc, L.CC, CC_NAME));
  if (s.match === "place") out.push("Time-only coincidences hidden");
  if (s.show.includes("off")) out.push("Non-launch NOTAMs shown");
  return out;
}

/* A chip's state for the menu: "show", "hide" or "only". A list dimension (src, rel, cc) shows "only" when it holds
   one value of several. */
export function chipState(s, dim, val) {
  if (L.KINDS.includes(dim)) return s[dim];
  if (dim === "prov") return (s.prov || []).includes(val) ? "only" : (s.xprov || []).includes(val) ? "hide" : "show";
  const all = { src: L.SRC, rel: L.REL, cc: L.CC }[dim], on = s[dim] || [];
  if (!on.includes(val)) return "hide";
  return on.length === 1 && all.length > 1 ? "only" : "show";
}
/* The state after a click on a chip's body ("main") or its "only" button. The body turns a chip on or off (an "only"
   chip goes back to shown alongside the rest); "only" shows that alone, and a second press shows everything again. */
export function press(s, dim, val, part) {
  if (L.KINDS.includes(dim)) {
    const cur = s[dim];
    const next = part === "only" ? (cur === "only" ? "show" : "only") : cur === "show" ? "hide" : "show";
    return { ...s, [dim]: next };
  }
  if (dim === "prov") {
    const cur = chipState(s, dim, val), next = part === "only" ? (cur === "only" ? "show" : "only") : cur === "show" ? "hide" : "show";
    const less = (xs) => (xs || []).filter((x) => x !== val);
    return { ...s, prov: next === "only" ? [...less(s.prov), val] : less(s.prov), xprov: next === "hide" ? [...less(s.xprov), val] : less(s.xprov) };
  }
  const all = { src: L.SRC, rel: L.REL, cc: L.CC }[dim], on = s[dim] || [], st = chipState(s, dim, val);
  // "Everything again": the default choices and whatever else was on (a standing hidden by default, "flown", stays
  // hidden unless it was the one shown alone).
  const back = all.filter((x) => L.DEFAULT[dim].includes(x) || on.includes(x));
  if (part === "only") return { ...s, [dim]: st === "only" ? back : [val] };
  if (st === "only") return { ...s, [dim]: back };
  return { ...s, [dim]: on.includes(val) ? on.filter((x) => x !== val) : all.filter((x) => on.includes(x) || x === val) };
}


/* The chips, row by row: [dim, value, label, title]. A kind chip's dim is the kind itself ("re", "mt", ...). */
export const CHIPS = {
  src: [["src", "notam", "NOTAMs", "Notices to airmen, from the FAA's NOTAM service"],
    ["src", "nga", "Navigational warnings", "Warnings to ships, from NGA through Cordon"],
    ["src", "tfr", "FAA TFRs", "The FAA's temporary flight restrictions for space operations"]],
  kind: [["re", "re", "Reentry and space debris", "Closures whose notice says reentry, or says space debris or falling debris (a stage falling during a launch or something reentering: the notice mostly does not say which), and upper-stage disposal areas: far downrange of a launch, past the climb's first pass, or far from every launch site"],
    ["mt", "mt", "Missile tests", "Closures in a known missile test range, and launches listed as missile tests"],
    ["mf", "mf", "Missile firings, purpose not said", "NOTAMs that say missile firing outside the known test ranges: test, training or exercise is not said"],
    ["mc", "mc", "Missiles fired in combat", "Launches GCAT lists as fired in combat, past 7 days; no closure is ever counted here"]],
  rel: [["rel", "tied", "On a launch's path", "On a scheduled launch's estimated path, or at its pad"],
    ["rel", "unlisted", "No listed launch", "Near a launch site while the schedule lists nothing from it in the closure's windows"],
    ["rel", "other", "On no path", "Every other closure"],
    ["rel", "flown", "Flown, notice still open", "Tied to a launch that has since flown, while its notice (or its backup days) is still open: hidden at first"]],
  cc: [["cc", "us", "United States", ""], ["cc", "cn", "China", ""], ["cc", "ru", "Russia", ""], ["cc", "other", "Everyone else", ""]],
};
/* The provider chips for this run: [dim, value, label, title] for each provider the schedule lists, the first-named
   one (layers.PROV_FIRST) leading whether or not it has a launch listed, then by name. */
export const PROV_TITLE = "Scheduled launches Launch Library 2 lists under this provider, the closures tied to them, and closures with no listed launch where Launch's vehicle call is one of this provider's vehicles";
export const provList = (found) => [L.PROV_FIRST, ...[...new Set((found || []).filter((p) => p && p !== L.PROV_FIRST))].sort((a, b) => a.localeCompare(b))];
export const provChips = (list) => list.map((p) => ["prov", p, p, PROV_TITLE]);
/* The line under the provider chips: how many closures have no provider, and what the choices do with them. */
export function provNote(n, s) {
  const k = ((n || {})["prov-"] || {}).areas || 0, only = ((s || {}).prov || []).length;
  return `A closure tied to no launch cannot be given a provider${k ? ` (${k} now)` : ""}: `
    + (only ? "none is shown while a provider is shown alone." : "it stays when a provider is hidden, and is left out when one is shown alone.");
}

/* A chip's title: its help text and what it would keep. "Reentry and space debris" names its parts apart
   (facets "kind-re-disposal", "kind-re-reentry", "kind-re-debris"). */
export function chipTitle(dim, label, cnt, n = {}) {
  const parts = [label, countWords(cnt) || "none"];
  if (dim === "re") {
    const u = (n["kind-re-disposal"] || {}).areas || 0, r = (n["kind-re-reentry"] || {}).areas || 0, d = (n["kind-re-debris"] || {}).areas || 0;
    parts.push((u ? `${u} upper-stage disposal area${u === 1 ? "" : "s"}, ` : "") + `${r} whose notice says reentry, ${d} whose notice says space debris or falling debris`);
  }
  return parts.join(" · ");
}
/* The count a chip shows: closures for closure-only rows, closures and launches together for kinds and countries. */
export const chipCount = (row, c) => (!c ? 0 : row === "src" || row === "rel" ? c.areas : c.areas + c.launches);
