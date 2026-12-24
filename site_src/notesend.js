/* Handing one saved assessment to the private sending page (desk/), which a signed-in sender turns on in this browser
   from that page. This page sends nothing to a server: it opens the other one, and passes the note to it by
   postMessage once it says it is ready. The sending page shows the note and asks before it stores anything.
   Tested in Node (tests/test_mynotes.py). */
import { envelope } from "./mynotes.js";

export const SWITCH = "launch.desk";
export const DESK = "https://launch-desk.theintelligence.company";
const store = (s) => s || localStorage;

/* Whether this browser offers "Send to Launch". */
export function on(storage) { try { return store(storage).getItem(SWITCH) === "on"; } catch { return false; } }
/* Read ?desk=on or ?desk=off from the address; true when it was there (the caller then tidies the address). */
export function read(search, storage) {
  const v = new URLSearchParams(search || "").get("desk");
  if (v !== "on" && v !== "off") return false;
  try { if (v === "on") store(storage).setItem(SWITCH, "on"); else store(storage).removeItem(SWITCH); } catch { /* storage off: the button stays away */ }
  return true;
}
/* Whether the note as it stands has been sent. */
export const isSent = (note) => !!(note.sent && note.sent.changed === note.changed);

let stop = null;
/* Open the sending page and hand it `note` and what Launch showed beside it. `done(sent)` runs once it was stored, with
   { at, changed }. False when the browser would not open the page. */
export function hand(note, shown, done, { win = window, desk = DESK } = {}) {
  if (stop) stop();
  const w = win.open(desk + "/", "launch-desk");
  if (!w) return false;
  const hear = (ev) => {
    if (ev.origin !== desk || ev.source !== w || !ev.data) return;
    if (ev.data.type === "ready") w.postMessage({ type: "note", ...envelope(note, shown) }, desk);
    if (ev.data.type === "sent" && ev.data.id === note.id && ev.data.changed === note.changed) { stop(); done({ at: ev.data.at, changed: note.changed }); }
  };
  stop = () => { win.removeEventListener("message", hear); stop = null; };
  win.addEventListener("message", hear);
  return true;
}
