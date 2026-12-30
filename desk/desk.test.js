import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { DatabaseSync } from "node:sqlite";
import { handle, MAX_BYTES, DAY_LIMIT } from "./desk.js";
import { clean, envelope, fromEnvelope } from "../site_src/mynotes.js";
import { hand, on, read, isSent } from "../site_src/notesend.js";

const here = (f) => readFileSync(new URL(f, import.meta.url), "utf8");
const HOST = "https://desk.test", LAUNCH = "https://launch.test", NOW = new Date("2026-01-10T12:00:00Z");
const files = { html: here("./page/index.html"), css: here("./page/desk.css.txt"), js: here("./page/client.js.txt") };

/* D1's prepare().bind().first()/all()/run() over a SQLite database with the real schema. */
function d1() {
  const db = new DatabaseSync(":memory:"); db.exec(here("./schema.sql"));
  return { db, prepare: (sql) => ({ bind: (...v) => ({
    first: async () => db.prepare(sql).get(...v) ?? null, all: async () => ({ results: db.prepare(sql).all(...v) }), run: async () => db.prepare(sql).run(...v) }) }) };
}
const env = (o) => ({ LAUNCH_ORIGIN: LAUNCH, ACCESS_AUD: "app", DB: d1(), ...o });
const as = (email, aud = "app") => ({ access: { aud, getIdentity: async () => (email ? { email } : undefined) } });
const note = (o) => clean({ about: { kind: "closure", keys: ["A1/26 ZZZZ"], label: "A1/26 ZZZZ" }, site: "Testland", source: "https://example.org/a", sure: "low", changed: "2026-01-09T00:00:00Z", ...o });
const post = (body, h) => new Request(HOST + "/send", { method: "POST", body: typeof body === "string" ? body : JSON.stringify(body), headers: { Origin: HOST, "Content-Type": "application/json", ...h } });
const get = (p) => new Request(HOST + p);
const ask = (r, e, c = as("sender-one"), now = NOW) => handle(r, e, c, files, now);

test("nothing answers without a sign-in for this application", async () => {
  const e = env();
  for (const c of [undefined, {}, as("sender-one", "other"), as(""), { access: { getIdentity: async () => ({ email: "sender-one" }) } }]) {
    for (const r of [get("/"), get("/sent"), get("/client.js"), post(envelope(note(), null))]) assert.equal((await handle(r, e, c, files, NOW)).status, 403);
  }
  assert.equal((await ask(get("/"), env({ ACCESS_AUD: "" }), as("sender-one", ""))).status, 403);
  assert.equal(e.DB.db.prepare("SELECT COUNT(*) n FROM notes").get().n, 0);
});
test("the bundler takes every page file as text", () => {
  const got = [...here("./worker.js").matchAll(/from "(\.\/page\/[^"]+)"/g)].map((m) => m[1]);
  assert.equal(got.length, 3); got.forEach((f) => { assert.match(f, /\.(html|txt)$/); assert.ok(here(f).length > 100); });
});
test("the page is served with a closed policy and the Launch site's address", async () => {
  const r = await ask(get("/"), env()), t = await r.text();
  assert.equal(r.status, 200); assert.ok(t.includes(LAUNCH) && !t.includes("{{"));
  assert.match(r.headers.get("Content-Security-Policy"), /default-src 'none'.*frame-ancestors 'none'/);
  assert.equal(r.headers.get("Access-Control-Allow-Origin"), null);
  assert.match((await ask(get("/client.js"), env())).headers.get("Content-Type"), /javascript/);
});
test("a note is stored once, with only the known fields", async () => {
  const e = env(), v = { ...envelope(note(), { site: "Elsewhere", extra: 1 }), more: "x" }; v.note.extra = "x";
  const a = await ask(post(v), e); assert.equal(a.status, 201);
  assert.deepEqual(await a.json(), { id: "closure:A1/26 ZZZZ", changed: "2026-01-09T00:00:00Z", at: "2026-01-10T12:00:00Z" });
  const b = await (await ask(post(v), e, undefined, new Date("2026-01-11T00:00:00Z"))).json();
  assert.deepEqual([b.again, b.at], [true, "2026-01-10T12:00:00Z"]);
  const rows = e.DB.db.prepare("SELECT * FROM notes").all(); assert.equal(rows.length, 1);
  assert.deepEqual([rows[0].sender, rows[0].status, rows[0].body.includes("extra"), JSON.parse(rows[0].body).shown.site], ["sender-one", "new", false, "Elsewhere"]);
  await ask(post(envelope(note({ site: "Other", changed: "2026-01-09T01:00:00Z" }), null)), e);
  assert.equal(e.DB.db.prepare("SELECT COUNT(*) n FROM notes").get().n, 2);
});
test("what is not a note from this page is refused", async () => {
  const e = env(), ok = envelope(note(), null);
  const codes = async (...xs) => Promise.all(xs.map(async (r) => (await ask(r, e)).status));
  assert.deepEqual(await codes(post(ok, { Origin: LAUNCH }), post(ok, { "Content-Type": "text/plain" }), post("{"), post("null"), post({ ...ok, format: "x" }),
    post({ ...ok, note: { about: ok.note.about, changed: ok.note.changed } }), post("x".repeat(MAX_BYTES + 1))), [403, 415, 400, 400, 400, 400, 413]);
  assert.deepEqual(await codes(get("/send"), new Request(HOST + "/sent", { method: "DELETE" }), get("/nothing")), [405, 405, 404]);
  assert.equal(e.DB.db.prepare("SELECT COUNT(*) n FROM notes").get().n, 0);
});
test("a sender has a daily limit and reads only their own notes", async () => {
  const e = env(), at = (i) => envelope(note({ reason: "n" + i }), null);
  for (let i = 0; i < DAY_LIMIT; i++) assert.equal((await ask(post(at(i)), e)).status, 201);
  assert.equal((await ask(post(at("x")), e)).status, 429);
  assert.equal((await ask(post(at("x")), e, as("sender-two"))).status, 201);
  assert.equal((await ask(post(at("x")), e, undefined, new Date("2026-01-11T12:00:01Z"))).status, 201);
  const mine = (await (await ask(get("/sent"), e, as("Sender-Two"))).json()).notes;
  assert.deepEqual(mine.map((n) => [n.site, n.status, n.verdict]), [["Testland", "new", null]]);
});
test("SQL in a note is text", async () => {
  const e = env(); await ask(post(envelope(note({ site: "'); DROP TABLE notes;--" }), null)), e);
  assert.equal((await (await ask(get("/sent"), e)).json()).notes[0].site, "'); DROP TABLE notes;--");
});
test("the longest note a reader can save fits", () => {
  const long = note({ site: "é".repeat(120), vehicle: "é".repeat(80), payload: "é".repeat(160), reason: "é".repeat(2000), source: "https://example.org/" + "a".repeat(470),
    about: { kind: "closure", keys: Array.from({ length: 40 }, (_, i) => "K".repeat(70) + i), label: "x" } });
  assert.ok(new TextEncoder().encode(JSON.stringify(envelope(long, { site: "é".repeat(300), vehicle: "é".repeat(300), payload: "é".repeat(300) }))).length < MAX_BYTES);
});

test("the handover: only the sending page is answered, and only its own note is marked sent", () => {
  const heard = [], posted = [], done = [], desk = "https://desk.test", w = { postMessage: (m, o) => posted.push([m.type, m.note.sent, o]) };
  const win = { open: () => w, addEventListener: (_, f) => heard.push(f), removeEventListener: (_, f) => heard.splice(heard.indexOf(f), 1) };
  const n = clean({ ...note(), sent: { at: "2026-01-01T00:00:00Z", changed: "2026-01-01T00:00:00Z" } });
  const say = (m, origin = desk, source = w) => [...heard].forEach((f) => f({ origin, source, data: m }));
  assert.equal(isSent(n), false);
  assert.equal(hand(n, null, (s) => done.push(s), { win, desk }), true);
  say({ type: "ready" }, "https://bad.test"); say({ type: "ready" }, desk, {}); assert.equal(posted.length, 0);
  say({ type: "ready" }); assert.deepEqual(posted, [["note", undefined, desk]]);
  say({ type: "sent", id: "closure:other", changed: n.changed, at: "2026-01-10T12:00:00Z" }); assert.equal(done.length, 0);
  say({ type: "sent", id: n.id, changed: n.changed, at: "2026-01-10T12:00:00Z" });
  assert.deepEqual([done, heard.length], [[{ at: "2026-01-10T12:00:00Z", changed: n.changed }], 0]);
  assert.equal(isSent(clean({ ...n, sent: done[0] })), true);
  assert.equal(hand(n, null, () => {}, { win: { ...win, open: () => null }, desk }), false);
  assert.equal(fromEnvelope({ format: "launch-note-send/1", note: { site: "x" } }), null);
});
test("the button is off until the address turns it on", () => {
  const m = new Map(), s = { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, v), removeItem: (k) => m.delete(k) };
  assert.deepEqual([on(s), read("?veh=x", s), read("?desk=yes", s), on(s), read("?desk=on", s), on(s), read("?desk=off", s), on(s)], [false, false, false, false, true, true, true, false]);
});
