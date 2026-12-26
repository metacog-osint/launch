/* The reader's own assessments of closures and scheduled launches: a launch site, a vehicle, a payload, how sure they
   are, why, and a source. They live in this browser's storage only (localStorage "launch.notes"; a private window or
   cleared site data loses them) and are drawn and shown apart from what Launch reads: no match, call, path, feed or
   score uses them. The Live tab can export them to a JSON file and import one back. Pure apart from load() and store();
   tested in Node (tests/test_mynotes.py).

   A note is about a closure (`about.keys`, its notices' keys, so it still finds the closure when a later run groups
   the notices differently) or a scheduled launch (`about.ll2`, Launch Library 2's id, which its History record keeps
   once it has flown; `about.record` is the record's id). One note per closure or launch. */
import { analyse, areaCentre, bearing, distNm } from "./traj.js";

export const KEY = "launch.notes";
export const FORMAT = "launch-notes/1";
export const LIMIT = 300;
export const SURE = ["low", "moderate", "high"];
export const MAX = { site: 120, vehicle: 80, payload: 160, reason: 2000, source: 500 };
export const SAY = ["site", "vehicle", "payload", "reason", "source"];   // the fields a reader fills in as text
export const SAME_PAD_NM = 30;   // a launch note's site this near the launch's own pad says the same place

const text = (v, max) => (typeof v === "string" ? v.replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, "").trim().slice(0, max) : "");
const stamp = (v) => (typeof v === "string" && Number.isFinite(Date.parse(v)) ? new Date(Date.parse(v)).toISOString().slice(0, 19) + "Z" : null);
export const webLink = (u) => (/^https?:\/\/[^\s]+$/i.test(u || "") ? u : null);

/* What a note is about, checked; null when it names nothing. */
function about(a) {
  if (!a || typeof a !== "object") return null;
  const label = text(a.label, 200), start = stamp(a.start), end = stamp(a.end);
  if (a.kind === "closure") {
    const keys = [...new Set((Array.isArray(a.keys) ? a.keys : []).map((k) => text(k, 80)).filter(Boolean))].slice(0, 40);
    return keys.length ? { kind: "closure", keys, label: label || keys[0], start, end } : null;
  }
  if (a.kind === "launch") {
    const ll2 = text(a.ll2, 80) || null, record = text(a.record, 120) || null;
    return ll2 || record ? { kind: "launch", ll2, record, label: label || record || ll2, start, end } : null;
  }
  return null;
}
export const idOf = (a) => (a.kind === "closure" ? "closure:" + a.keys[0] : "launch:" + (a.ll2 || a.record));

/* A note from the form, storage or a file, with only the fields known here, or null when it says nothing. */
export function clean(n, now) {
  const a = about(n && n.about);
  if (!a) return null;
  const out = { id: idOf(a), about: a };
  SAY.forEach((k) => { out[k] = text(n[k], MAX[k]); });
  if (!SAY.some((k) => out[k])) return null;
  out.source = webLink(out.source) || "";
  out.sure = SURE.includes(n.sure) ? n.sure : "";
  out.changed = stamp(n.changed) || now || new Date().toISOString().slice(0, 19) + "Z";
  out.made = stamp(n.made) || out.changed;
  const at = n.sent && stamp(n.sent.at), of = n.sent && stamp(n.sent.changed);   // when it was sent (notesend.js), and which version
  if (at && of) out.sent = { at, changed: of };
  return out;
}
export function load(storage) {
  try {
    const v = JSON.parse((storage || localStorage).getItem(KEY) || "[]");
    return Array.isArray(v) ? v.map((n) => clean(n)).filter(Boolean) : [];
  } catch { return []; }
}
export function store(list, storage) {
  try { (storage || localStorage).setItem(KEY, JSON.stringify(list)); return true; } catch { return false; }
}
/* `list` with `note` in place of the one it replaces (`was`, its id when the closure's first notice has changed). */
export const put = (list, note, was) => list.filter((x) => x.id !== note.id && x.id !== was).concat([note]);
export const remove = (list, id) => list.filter((x) => x.id !== id);

/* What is handed to the sending page (notesend.js, desk/): the note, and what Launch showed beside it then. Read back
   field by field on the other side; null when it is not one. */
export const SEND = "launch-note-send/1";
const SHOWN = ["site", "vehicle", "payload"];
export function envelope(note, shown) {
  const n = { ...note }; delete n.sent;
  return { format: SEND, note: n, shown: shown ? Object.fromEntries(SHOWN.map((k) => [k, text(shown[k], 300)])) : null };
}
export function fromEnvelope(v) {
  if (!v || typeof v !== "object" || v.format !== SEND) return null;
  const n = v.note && stamp(v.note.changed) ? clean(v.note) : null;
  return n ? envelope(n, v.shown && typeof v.shown === "object" ? v.shown : null) : null;
}

/* An export, and a file read back. Of two notes on one closure or launch the later one stays. */
export const toFile = (list) => JSON.stringify({ format: FORMAT, note: "Assessments written by a reader on Launch (launch.theintelligence.company). They are the reader's own, not Launch's.", notes: list }, null, 1);
export function fromFile(json) {
  const v = typeof json === "string" ? JSON.parse(json) : json;
  if (!v || !Array.isArray(v.notes)) throw new Error("it holds no notes exported from Launch");
  return v.notes.map((n) => clean(n)).filter(Boolean);
}
export function merge(list, more) {
  const by = new Map(list.map((n) => [n.id, n]));
  let changed = 0;
  more.forEach((n) => { const old = by.get(n.id); if (!old || n.changed > old.changed) { by.set(n.id, n); changed += 1; } });
  return { list: [...by.values()], changed };
}

/* The note on a closure (any of its notices' keys) or on a launch record; the latest where two would do. */
const latest = (xs) => xs.reduce((b, n) => (!b || n.changed > b.changed ? n : b), null);
export const forKeys = (list, keys) => latest(list.filter((n) => n.about.kind === "closure" && n.about.keys.some((k) => keys.includes(k))));
export const forLaunch = (list, r) => (r ? latest(list.filter((n) => n.about.kind === "launch" && ((n.about.ll2 && n.about.ll2 === r.ll2) || (n.about.record && n.about.record === r.id)))) : null);

/* The place a note's site names: a launch site Launch knows, by name, or "latitude, longitude" in degrees. */
export function place(site, sites) {
  const s = (site || "").trim();
  if (!s) return null;
  const hit = (sites || []).find((x) => x.name.toLowerCase() === s.toLowerCase());
  if (hit) return { name: hit.name, lon: hit.lon, lat: hit.lat };
  const m = s.match(/^(-?\d{1,2}(?:\.\d+)?)\s*°?\s*([NS])?\s*[,; ]\s*(-?\d{1,3}(?:\.\d+)?)\s*°?\s*([EW])?$/i);
  if (!m) return null;
  const lat = Number(m[1]) * (/s/i.test(m[2] || "") ? -1 : 1), lon = Number(m[3]) * (/w/i.test(m[4] || "") ? -1 : 1);
  return Math.abs(lat) <= 90 && Math.abs(lon) <= 180 ? { name: s, lon, lat } : null;
}

// An area's notice, with its letter where one warning has several.
const nameOf = (a) => (a.key || a.id) + (/^[A-Z]{1,2}$/.test(a.label || "") ? ` area ${a.label}` : "");
/* The line from the note's site through the closure's areas: { pad, path, rows: [{key, az, nm}] }, null without a place
   or an area. The great circle from the site through its farthest area (traj.js analyse), nothing more. */
export function line(at, areas) {
  const xs = (areas || []).filter((a) => (a.ring || []).length >= 3);
  if (!at || !xs.length) return null;
  const pad = [at.lon, at.lat];
  const rows = xs.map((a) => { const c = areaCentre(a.ring).centre; return { key: nameOf(a), az: Math.round(bearing(pad, c)) % 360, nm: Math.round(distNm(pad, c)) }; });
  return { pad, rows, path: analyse(pad, xs.map((a) => ({ label: a.key || a.id, ring: a.ring }))).path };
}
export const samePlace = (at, pad) => !!(at && Array.isArray(pad) && distNm([at.lon, at.lat], pad) <= SAME_PAD_NM);
