// launch-desk: the page and the store behind "Send to Launch". The logic is in desk.js; this file only bundles the
// page's files as text, so the tests can run desk.js in Node without a bundler. Wrangler takes .html and .txt files as
// text, and not .css or .js files, which is why those two end in .txt.
import html from "./page/index.html";
import css from "./page/desk.css.txt";
import js from "./page/client.js.txt";
import { handle } from "./desk.js";

export default { fetch: (request, env, ctx) => handle(request, env, ctx, { html, css, js }) };
