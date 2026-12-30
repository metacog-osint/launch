/* The reader's own assessment on a card (mynotes.js has the notes): what they wrote beside what Launch shows, or the
   form to write one. Kept out of app.js; it is handed the page's helpers and says through `changed` when a note was
   saved or removed. A half-written form is kept while the page is open, so a card drawn again (a notice's text arriving,
   another card opened and closed) loses nothing. */
import * as NT from "./mynotes.js";
import * as NS from "./notesend.js";

const FIELDS = [
  ["site", "Launch site", "Site name, or lat, long", "note-sites"],
  ["vehicle", "Launch vehicle", "", "note-vehicles"],
  ["payload", "Payload", "", ""],
];
export function setup({ el, fmt, sites, changed }) {
  const forms = new Map();   // note id -> { f: the form being filled in, draw: the card section it is on now }
  let serial = 0;

  function form(ctx, note, done) {
    const f = el("form", "note-form"), n = ++serial, msg = el("p", "small badge-warn");
    msg.setAttribute("role", "alert"); msg.hidden = true;
    const row = (name, label, control) => {
      const l = el("label", "", label); l.htmlFor = control.id = `note-${name}-${n}`; control.name = name;
      const d = el("div", "note-row"); d.append(l, control); f.appendChild(d); return control;
    };
    f.appendChild(el("p", "small muted", `Fill in what you have a view on. ${NS.on() ? "This stays in this browser until you send it to Launch," : "This stays in this browser: nobody else sees it,"} and Launch's own readings do not change. Use publicly available information only.`));
    FIELDS.forEach(([name, label, hint, list]) => {
      const i = el("input"); i.type = "text"; i.maxLength = NT.MAX[name]; i.autocomplete = "off"; i.placeholder = hint;
      if (list) i.setAttribute("list", list);
      i.value = (note && note[name]) || ""; row(name, label, i);
    });
    const s = el("select");
    s.append(new Option("Not stated", ""), ...NT.SURE.map((x) => new Option(x[0].toUpperCase() + x.slice(1), x)));
    s.value = (note && note.sure) || ""; row("sure", "Your confidence", s);
    const t = el("textarea"); t.rows = 4; t.maxLength = NT.MAX.reason; t.value = (note && note.reason) || ""; row("reason", "Your reasoning", t);
    const u = el("input"); u.type = "text"; u.inputMode = "url"; u.maxLength = NT.MAX.source; u.placeholder = "https://"; u.autocomplete = "off"; u.value = (note && note.source) || "";
    row("source", "Source link", u);
    const save = el("button", "", "Save"), stop = el("button", "linkish", "Cancel"), p = el("p", "note-acts");
    save.type = "submit"; stop.type = "button"; p.append(save, " ", stop); f.append(msg, p);
    const warn = (x) => { msg.textContent = x; msg.hidden = !x; };
    stop.addEventListener("click", () => done(null));
    f.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const v = (k) => f.elements[k].value;
      const given = { about: ctx.about, made: note && note.made, sent: note && note.sent, sure: v("sure") };
      NT.SAY.forEach((k) => { given[k] = v(k); });
      if (given.source.trim() && !NT.webLink(given.source.trim())) { warn("The source link needs a full web address, starting with https://"); f.elements.source.focus(); return; }
      const made = NT.clean(given);
      if (!made) { warn("Nothing to save yet: fill in at least one field."); return; }
      const list = NT.put(NT.load(), made, note && note.id);
      if (list.length > NT.LIMIT) { warn(`This browser keeps ${NT.LIMIT} assessments. Remove one to add another.`); return; }
      if (!NT.store(list)) { warn("This browser would not save: its storage is off or full."); return; }
      done(made);
    });
    return f;
  }

  function shown(ctx, note, edit, drop, again) {
    const box = el("div"), at = NT.place(note.site, sites()), t = el("table", "note-table"), says = ctx.launch;   // null: Launch no longer shows it
    const head = el("tr"), body = el("tbody"), th = el("thead");
    ["", "You", ...(says ? ["Launch shows"] : [])].forEach((x) => { const c = el("th", "", x); c.scope = "col"; head.appendChild(c); });
    th.appendChild(head); t.append(th, body);
    FIELDS.forEach(([k, label]) => {
      if (!note[k]) return;
      const r = el("tr"), h = el("th", "", label); h.scope = "row";
      r.append(h, el("td", "", note[k])); if (says) r.append(el("td", "", says[k] || "Nothing named")); body.appendChild(r);
    });
    if (body.children.length) box.appendChild(t);
    const say = (k, v) => { const p = el("p", "small"); p.append(el("b", "", k + ": "), v); box.appendChild(p); };
    if (note.sure) say("Your confidence", note.sure);
    if (note.reason) { const p = el("p", "small note-why"); p.append(el("b", "", "Your reasoning: "), note.reason); box.appendChild(p); }
    if (note.source) { const a = el("a", "", note.source); a.href = note.source; a.rel = "noopener noreferrer"; a.target = "_blank"; say("Your source", a); }
    const ln = NT.line(at, ctx.areas);
    if (ln) say("From your site", ln.rows.map((x) => `${x.key} lies on bearing ${x.az}°, ${x.nm.toLocaleString("en-US")} NM away`).join("; ") + ".");
    else if (note.site && !at) say("Map", "this site is not in Launch's list, so no line is drawn. Give latitude, longitude to draw one.");
    const p = el("p", "small muted note-acts"), e = el("button", "linkish", "Edit"), d = el("button", "linkish", "Remove");
    e.type = d.type = "button"; e.addEventListener("click", edit); d.addEventListener("click", drop);
    p.append(note.sent ? `Saved ${fmt(note.changed)}. ${NS.isSent(note) ? "Sent" : "An earlier version was sent"} to Launch ${fmt(note.sent.at)}. ` : `Saved ${fmt(note.changed)} in this browser only. `, e, " · ", d);
    if (NS.on() && !NS.isSent(note)) {
      const s = el("button", "linkish", "Send to Launch"); s.type = "button"; s.addEventListener("click", () => send(note, says, s, again));
      p.append(" · ", s);
    }
    box.appendChild(p);
    return box;
  }

  /* Hand the note to the sending page; once it is stored there, mark it here if it has not changed since. */
  function send(note, says, button, again) {
    const say = (t) => { const m = el("p", "small badge-warn", t); m.setAttribute("role", "alert"); button.closest("p").after(m); };
    const opened = NS.hand(note, says, (sent) => {
      const list = NT.load(), now = list.find((n) => n.id === note.id);
      if (!now) return;
      NT.store(NT.put(list, { ...now, sent })); changed(null, null);
      again();
    });
    if (!opened) say("The browser blocked the sending page. Allow this site to open windows, then try again.");
  }

  /* The card's section for `ctx`: { about, areas, launch: { site, vehicle, payload } or null }. */
  function section(ctx) {
    const box = el("section", "note-box");
    const find = () => (ctx.about.kind === "closure" ? NT.forKeys(NT.load(), ctx.about.keys) : NT.forLaunch(NT.load(), { ll2: ctx.about.ll2, id: ctx.about.record }));
    const slot = NT.idOf(ctx.about);
    const draw = (focus) => {
      const note = find();
      box.textContent = "";
      const start = () => {
        const open = { draw };
        open.f = form(ctx, note, (saved) => { forms.delete(slot); open.draw(true); if (saved) changed(saved, ctx); });
        forms.set(slot, open);
        draw(); box.querySelector("input").focus();
      };
      const open = forms.get(slot);
      if (open || note) box.appendChild(el("h4", "", "Your assessment"));
      if (open) {   // the same form, moved to this card with what was typed; the cursor stays where it was
        const at = open.f.contains(document.activeElement) ? document.activeElement : null;
        open.draw = draw; box.appendChild(open.f);
        if (at) queueMicrotask(() => at.focus({ preventScroll: true }));
        return;
      }
      if (note) {
        box.appendChild(shown(ctx, note, start, () => {
          if (!window.confirm(`Remove your assessment of ${note.about.label}?`)) return;
          NT.store(NT.remove(NT.load(), note.id)); draw(true); changed(null, ctx);
        }, draw));
      } else {
        const b = el("button", "note-add", "Add your assessment"); b.type = "button";
        b.addEventListener("click", start); box.appendChild(b);
      }
      if (focus) { const b = box.querySelector("button"); if (b) b.focus({ preventScroll: true }); }
    };
    draw();
    return box;
  }
  return { section };
}
