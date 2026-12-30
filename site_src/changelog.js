/* A launch's change log on its Live card and its History record (data/changelog.json, launch/changelog.py), kept
   apart from the page so it runs in Node (tests/test_site_changelog.py):
   entryFor()  the log entry for a launch record: by its Launch Library 2 id, else by the entry's own id.
   view()      what the card shows: the review list first, a one-line summary, then each event as a time and words,
               oldest first. `fmt` formats a UTC time in the viewer's zone (tic-time.js on the page).
   A log says what Launch read and when. A report or update dated near a move of the scheduled time is shown beside
   it, never as its cause; a notice's areas are ranked outward from the pad, and a stage is named, as likely, only where the record
   carries one. Times stay UTC strings here. */

export const SOURCE_NAMES = {
  ll2: "Launch Library 2", rll: "RocketLaunch.Live", orbit: "Orbit", closure: "a closure with no listed launch",
  "faa-nms": "NOTAM (FAA NMS-API)", "faa-tfr": "FAA TFR", "cordon-navwarn": "NGA navigational warning",
  joey: "Joey0609/notams", nfc: "NotamForChina", wayback: "an Internet Archive copy", chart: "Launch's charted notices",
};
const srcName = (s) => SOURCE_NAMES[s] || s || "";
const FIELD_NAMES = { window_start: "window opening", window_end: "window close", pad_name: "pad", vehicle_name: "vehicle",
  mission_name: "mission", orbit_abbrev: "orbit" };
const fieldName = (k) => FIELD_NAMES[k] || k.replace(/_/g, " ");
const signed = (h) => (h > 0 ? "+" : "") + h + " h";
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;

/* The entry for a record from data/launches.json or the schedule (`ll2` the LL2 id, `id` its own). */
export function entryFor(doc, r) {
  const list = (doc && doc.launches) || [];
  if (!r) return null;
  if (r.ll2) {
    const hit = list.find((e) => e.ll2 === r.ll2);
    if (hit) return hit;
  }
  return list.find((e) => e.id === r.id) || null;
}

function areaWords(a) {
  const where = [a.distance_nm != null ? `${Math.round(a.distance_nm).toLocaleString("en-US")} NM` : "",
    a.azimuth != null ? `${a.azimuth}°` : ""].filter(Boolean).join(" at ");
  const rank = a.order ? `${a.order} of ${a.of} outward from the pad` : "at the pad";
  const st = a.stage && a.stage.role ? `likely ${a.stage.role} (zone ${a.stage.zone} of ${a.stage.of})` : "";
  return [a.area, rank, where, st].filter(Boolean).join(", ");
}

/* What a report claims, as its record classes it (launch/reports.py). */
const CLAIM_WORDS = { slip: "Reports a new, later date", scrub: "Reports a scrub", cancellation: "Reports a cancellation",
  notice: "Points at a closure notice", announcement: "Announces or first lists the launch", outcome: "Reports the outcome",
  speculation: "Speculation" };

/* A report's new date at the precision it was given: a day, month or coarser date is a UTC calendar date, not a time. */
function netWords(x, fmt) {
  const p = x.new_net_precision, s = String(x.new_net);
  if (p === "day") return `${s.slice(0, 10)} (UTC date)`;
  if (p === "month" || p === "quarter") return `${s.slice(0, 7)} (${p})`;
  if (p === "year") return s.slice(0, 4);
  return fmt(x.new_net);
}

/* The backup window on file for a launch: the opening in the newest FAA operations plan report of its log, as
   {open, sent, href}. null when that plan gives none, the launch has flown, or the opening is not after both `now`
   and `net` (the scheduled time). A plan is traffic planning, not a launch commitment. */
export function backupOnFile(entry, net, now) {
  if (!entry || entry.flown) return null;
  const plans = (entry.events || []).filter((e) => e.kind === "report" && /^https:\/\/www\.fly\.faa\.gov\//.test(e.url || ""));
  const last = plans.reduce((a, e) => (!a || Date.parse(e.at) >= Date.parse(a.at) ? e : a), null);
  const open = last && (last.extracted || {}).backup;
  if (!open || !(Date.parse(open) > Math.max(Date.parse(now), Date.parse(net) || 0))) return null;
  return { open, sent: last.at, href: last.url };
}

/* {text, more: [lines], link: {href, label} | null, mark: {word, href} | null} for one event. */
export function eventWords(e, fmt) {
  const more = [];
  let text = "", link = null, mark = null;
  switch (e.kind) {
    case "listed":
      text = e.source === "closure" ? "Launch recorded a closure with no listed launch" : `Listed by ${srcName(e.source)}`;
      break;
    case "delisted": text = `${srcName(e.source)} stopped listing it (last listing seen)`; break;
    case "joined": text = `Found to be the same launch as ${e.record}` + (e.basis ? ` (${e.basis})` : ""); break;
    case "net":
      text = `Scheduled time moved ${e.shift_h != null ? signed(e.shift_h) : ""}: ${fmt(e.from)} to ${fmt(e.to)}`;
      if ((e.sources || []).length) more.push("Shown by " + e.sources.map(srcName).join(", "));
      break;
    case "status": text = `Status ${e.from} to ${e.to}`; break;
    case "detail": text = "Changed: " + [...new Set(Object.keys(e.fields || {}).map(fieldName))].join(", ");
      if (e.at_basis === "LL2 last updated") more.push("Changed no later than this time, after the flight");
      break;
    case "notice":
      text = `Notice ${e.number} ` + (e.at_basis === "issued" ? "issued" : "tied to the launch (issue time not known)")
        + (e.issuing_state ? ` by ${e.issuing_state}` : "") + (e.replaces ? `, replaces ${e.replaces}` : "");
      if (e.at_basis === "issued" && e.tied) more.push(`Tied to the launch ${fmt(e.tied)}`);
      if (e.retro && e.source) more.push(`From ${srcName(e.source)}`);
      link = e.link ? { href: e.link, label: e.source === "wayback" ? "archived copy" : "source" } : null;
      if (e.span) more.push(`In force ${fmt(e.span[0])} to ${fmt(e.span[1])}`);
      (e.areas || []).forEach((a) => more.push("Area " + areaWords(a)));
      break;
    case "notice-cancelled": text = `Notice ${e.number} cancelled` + (e.by ? ` by ${e.by}` : ""); break;
    case "notice-expired":
      text = `Notice ${e.number} left the notices in force before its end` + (e.end ? ` (${fmt(e.end)})` : ""); break;
    case "update":
      text = "Launch Library 2 update" + (e.comment ? `: ${e.comment}` : "");
      link = e.link ? { href: e.link, label: "source" } : null;
      break;
    case "report":
      if (e.watcher) mark = { word: "known watcher", href: WATCHERS_HREF };
      text = `Report, grade ${e.grade || "?"}` + (e.unconfirmed ? ", unconfirmed" : "") + (mark ? `, ${mark.word}` : "") + (e.publisher ? `, ${e.publisher}` : "") + (e.title ? `: ${e.title}` : "");
      link = e.url ? { href: e.url, label: "link" } : null;
      if (e.at_basis === "capture") more.push("Posted no later than this time: the source gives no post time, so this is the earliest copy that shows it");
      if (e.extracted) {
        const x = e.extracted;
        more.push(["notam" in x && x.notam ? `NOTAM ${x.notam}` : "",
          (x.notices || []).length ? `gives ${x.notices.length === 1 ? "notice" : "notices"} ${x.notices.join(", ")}` : "",
          x.new_net ? `new date ${netWords(x, fmt)}` : "",
          x.reason ? `reason given: ${x.reason}` : ""].filter(Boolean).join("; "));
      }
      if (CLAIM_WORDS[e.claim]) more.unshift(CLAIM_WORDS[e.claim]);
      break;
    case "flown": text = "Launched" + (e.status_name ? `: ${e.status_name}` : e.status ? `: ${e.status}` : ""); break;
    default: text = e.kind;
  }
  if ((e.near || []).length) more.push(`Within 24 h of a move of the scheduled time (${e.near.map((t) => fmt(t)).join(", ")}); shown beside it, not as its cause`);
  if (e.seen && e.seen !== e.at) more.push(`Read by Launch ${fmt(e.seen)}`);
  if (e.retro) more.push("Read later from an archive, not as it happened");
  return { text, more: more.filter(Boolean), link, mark };
}

/* {review: [lines], summary: line, events: [{at, when, kind, text, more, link}]} for an entry. */
export function view(entry, fmt) {
  if (!entry) return null;
  const s = entry.summary || {};
  const parts = [];
  const ref = entry.flown ? "the launch" : "the scheduled time";
  const lead = (h) => (h >= 0 ? `${h} h before ${ref}` : `${-h} h after ${ref}`);
  if (s.lead_listed_h != null) parts.push(`first listed ${lead(s.lead_listed_h)}`);
  if (s.lead_notice_h != null) parts.push(`first notice ${lead(s.lead_notice_h)}`);
  if (s.net_moves) parts.push(`${plural(s.net_moves, "move")} of the scheduled time (${signed(s.net_shift_h)} in all)`);
  if (s.notices) parts.push(plural(s.notices, "notice"));
  if (s.reports) parts.push(plural(s.reports, "report"));
  return {
    review: entry.review || [],
    summary: parts.join(" · "),
    events: (entry.events || []).map((e) => ({ at: e.at, when: fmt(e.at), kind: e.kind, ...eventWords(e, fmt) })),
  };
}

/* data/changelog.json (launches not yet flown and those flown since 19 Nov 2026), read once, on the first card that
   shows a log; data/changelog-older.json (launches flown before, from backfills) only when a History record is not
   in the first. A failed read is tried again next time. */
const loading = {};
export const PATH = "data/changelog.json", OLDER_PATH = "data/changelog-older.json";
export function load(get, path = PATH) {
  loading[path] = loading[path] || get(path).catch((err) => { delete loading[path]; throw err; });
  return loading[path];
}

/* The entry for `r`, from the recent file, else (`older` true) from the older one. */
export async function find(get, r, older = false) {
  const hit = entryFor(await load(get), r);
  if (hit || !older) return hit;
  return entryFor(await load(get, OLDER_PATH), r);
}

/* Private individuals' claims that name no listed launch (`unplaced` in data/changelog.json), in a fold of their own:
   none is tied to a launch or a closure its post did not name. Nothing is added when there are none. */
export function renderUnplaced(box, doc, fmt) {
  const list = (doc && doc.unplaced) || [];
  if (!list.length) return null;
  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const d = mk("details", "notam changelog");
  d.appendChild(mk("summary", "", `Unconfirmed claims that name no listed launch (${list.length})`));
  d.appendChild(mk("p", "small muted", "From posts by private individuals, in Launch's words. Not tied to any launch or closure, and no part of any call Launch makes."));
  const ol = mk("ol", "cl-events");
  list.forEach((e) => {
    const li = mk("li", "cl-report"), t = mk("time", "cl-when", fmt(e.at));
    t.dateTime = e.at;
    li.append(t, document.createTextNode(" " + eventWords(e, fmt).text));
    ol.appendChild(li);
  });
  d.appendChild(ol);
  box.appendChild(d);
  return d;
}

/* The register of known launch watchers, on the method page. */
export const WATCHERS_HREF = "https://github.com/metacog-osint/launch/blob/main/doctrine/method.md#known-watchers";

const safeHref = (u) => (typeof u === "string" && /^https?:\/\/[^\s]/i.test(u.trim()) ? u.trim() : null);

/* The log as page nodes, appended to `box` (browser only): heading, review list, summary, then the events in a
   fold, oldest first. Nothing is added when the launch has no entry. */
export function render(box, entry, fmt, open = false) {
  const v = view(entry, fmt);
  if (!v) return null;
  const mk = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
  const sec = mk("section", "changelog");
  sec.appendChild(mk("h4", "", "Change log"));
  if (v.review.length) {
    const ul = mk("ul", "cl-review");
    v.review.forEach((t) => ul.appendChild(mk("li", "", t)));
    sec.appendChild(ul);
  }
  if (v.summary) sec.appendChild(mk("p", "small", v.summary + "."));
  const d = mk("details", "notam cl-fold");
  d.open = open;
  d.appendChild(mk("summary", "", `${plural(v.events.length, "event")}, oldest first`));
  const ol = mk("ol", "cl-events");
  v.events.forEach((e) => {
    const li = mk("li", "cl-" + e.kind);
    const t = mk("time", "cl-when", e.when); t.dateTime = e.at;
    const at = e.mark ? e.text.indexOf(e.mark.word) : -1;
    if (at < 0) li.append(t, document.createTextNode(" " + e.text));
    else {
      const w = mk("a", "cl-mark", e.mark.word); w.href = e.mark.href; w.rel = "noopener";
      w.title = "In Launch's register of known launch watchers, with its measured record. It does not change the grade.";
      li.append(t, document.createTextNode(" " + e.text.slice(0, at)), w, document.createTextNode(e.text.slice(at + e.mark.word.length)));
    }
    const href = e.link && safeHref(e.link.href);
    if (href) { const a = mk("a", "", e.link.label); a.href = href; a.rel = "noopener"; li.append(" (", a, ")"); }
    e.more.forEach((m) => li.appendChild(mk("span", "cl-more small muted", m)));
    ol.appendChild(li);
  });
  d.appendChild(ol);
  sec.appendChild(d);
  sec.appendChild(mk("p", "small muted", "What Launch read and when (data/changelog.json). It does not say why a launch moved."));
  box.appendChild(sec);
  return sec;
}
