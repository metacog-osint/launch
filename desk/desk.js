// The receiver's logic. Every route needs a sender that Cloudflare Access signed in.
//   GET  /            the page: shows an assessment handed over by the Launch site and asks before sending it
//   POST /send        stores one assessment: checked field by field (site_src/mynotes.js), from this page only
//   GET  /sent        the sender's own latest assessments, with what the evidence check said
// There is no route that reads another sender's notes, changes a note or deletes one.
import { fromEnvelope } from "../site_src/mynotes.js";

export const MAX_BYTES = 16384;
export const DAY_LIMIT = 100;    // assessments one sender may store in 24 hours
export const LIST = 50;

const HEAD = {
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
  "X-Robots-Tag": "noindex",
  "Strict-Transport-Security": "max-age=31536000",
  "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
};
const reply = (body, status, type) => new Response(body, { status, headers: { ...HEAD, "Content-Type": type + "; charset=utf-8" } });
const json = (v, status = 200) => reply(JSON.stringify(v), status, "application/json");
const no = (status, why) => json({ error: why }, status);
const utc = (d) => d.toISOString().slice(0, 19) + "Z";

/* The signed-in sender's address, or null. Closed unless Access authenticated this request for this application. */
export async function sender(env, ctx) {
  const a = ctx && ctx.access;
  if (!a || !env.ACCESS_AUD || ![].concat(a.aud || []).includes(env.ACCESS_AUD)) return null;
  const who = await a.getIdentity();
  const email = who && typeof who.email === "string" ? who.email.trim().toLowerCase() : "";
  return email || null;
}
async function sha(text) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(d)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
/* The body as text, or null past MAX_BYTES; the length header is not trusted. */
async function readBody(request) {
  if (!request.body) return "";
  const parts = []; let n = 0;
  for await (const chunk of request.body) { n += chunk.byteLength; if (n > MAX_BYTES) return null; parts.push(chunk); }
  const all = new Uint8Array(n); let at = 0;
  parts.forEach((p) => { all.set(p, at); at += p.byteLength; });
  return new TextDecoder().decode(all);
}

async function send(request, env, who, now) {
  // Another site's page cannot send with this sender's cookie: a browser states where a POST comes from.
  if (request.headers.get("Origin") !== new URL(request.url).origin) return no(403, "Send from this page only.");
  if (!/^application\/json\b/i.test(request.headers.get("Content-Type") || "")) return no(415, "Expected JSON.");
  const text = await readBody(request);
  if (text === null) return no(413, "That assessment is too long.");
  let given = null;
  try { given = fromEnvelope(JSON.parse(text)); } catch { /* not JSON: refused below */ }
  if (!given) return no(400, "That is not an assessment from the Launch site.");
  const body = JSON.stringify(given), hash = await sha(body);
  const had = await env.DB.prepare("SELECT sent_at FROM notes WHERE sender = ? AND hash = ?").bind(who, hash).first();
  if (had) return json({ id: given.note.id, changed: given.note.changed, at: had.sent_at, again: true });
  const since = utc(new Date(now.getTime() - 864e5));
  const { n } = await env.DB.prepare("SELECT COUNT(*) AS n FROM notes WHERE sender = ? AND sent_at > ?").bind(who, since).first();
  if (n >= DAY_LIMIT) return no(429, `${DAY_LIMIT} assessments were sent in the last 24 hours, which is the limit. Try again later.`);
  const at = utc(now);
  await env.DB.prepare("INSERT INTO notes (about, sender, sent_at, hash, body) VALUES (?, ?, ?, ?, ?) ON CONFLICT (sender, hash) DO NOTHING")
    .bind(given.note.id, who, at, hash, body).run();
  return json({ id: given.note.id, changed: given.note.changed, at }, 201);
}

async function sent(env, who) {
  const { results } = await env.DB.prepare("SELECT sent_at, body, status, verdict, why FROM notes WHERE sender = ? ORDER BY id DESC LIMIT ?").bind(who, LIST).all();
  return json({ notes: results.map((r) => {
    const { note } = JSON.parse(r.body);
    return { label: note.about.label, site: note.site, vehicle: note.vehicle, payload: note.payload, at: r.sent_at, status: r.status, verdict: r.verdict, why: r.why };
  }) });
}

export async function handle(request, env, ctx, files, now = new Date()) {
  const who = await sender(env, ctx);
  if (!who) return no(403, "Sign-in required.");
  const { pathname } = new URL(request.url), get = request.method === "GET";
  if (pathname === "/send") return request.method === "POST" ? send(request, env, who, now) : no(405, "Use POST.");
  if (!get) return no(405, "Use GET.");
  if (pathname === "/") return reply(files.html.replaceAll("{{LAUNCH}}", env.LAUNCH_ORIGIN), 200, "text/html");
  if (pathname === "/desk.css") return reply(files.css, 200, "text/css");
  if (pathname === "/client.js") return reply(files.js, 200, "text/javascript");
  if (pathname === "/sent") return sent(env, who);
  return no(404, "Not found.");
}
