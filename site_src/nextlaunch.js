/* The Live tab's "Next launch" card: the soonest scheduled launch, how long until its NET, its pad and the closures
   that coincide with it. Pure: app.js draws the card, tests/test_site_ux_next.py checks it in Node.

   Records are data/launches.json's (status "upcoming"). Which launch is next, and whether a countdown is shown:
   - A NET known to the second, minute or hour (or a closure's window) counts down; one known only to the day says
     how many UTC days away; a week, month or longer gives no countdown, and is next only when nothing finer is.
   - A launch on hold or scrubbed gives no countdown; its status says why.
   - A launch whose NET has passed while the page is open stays as a note for PASSED_H hours: the schedule was read
     before then, so the page cannot say whether it flew.
   - When the schedule is older than `staleH` hours there is no countdown at all: counting down from an old reading
     would show a time the schedule may no longer give. */

export const PASSED_H = 6;
const H = 3600e3;
const EXACT = new Set(["", "second", "minute", "closure window"]);
const DAYISH = new Set(["day", "morning", "afternoon"]);
const DONE = /success|failure|partial/i;   // LL2 statuses of a launch that has flown
const HOLD = /hold|scrub/i;

const prec = (r) => String(r.net_precision || "").toLowerCase();
// How sure the NET is: 0 exact to the minute, 1 to the hour, 2 to the day, 3 coarser.
function grade(r) {
  const p = prec(r);
  return EXACT.has(p) ? 0 : p === "hour" ? 1 : DAYISH.has(p) ? 2 : 3;
}
// The end of the period a NET names: a day-level NET holds all of its UTC day.
const until = (r, t) => (grade(r) === 2 ? t + 24 * H : grade(r) === 3 ? t + 31 * 24 * H : t);

/* "20 h 5 min", "about 20 h", "tomorrow (UTC)", or null when the NET is too coarse to count down. */
export function countdown(ms, r, now) {
  const g = grade(r);
  if (g === 3) return null;
  if (g === 2) {
    const day = (t) => Math.floor(t / (24 * H));
    const d = day(now + ms) - day(now);
    return d <= 0 ? "today (UTC)" : d === 1 ? "tomorrow (UTC)" : `in ${d} days (UTC)`;
  }
  const m = Math.max(0, Math.round(ms / 60e3));
  if (g === 1) {
    const h = Math.round(m / 60);
    if (h < 1) return "within the hour";
    return h < 48 ? `in about ${h} h` : `in about ${Math.floor(h / 24)} days ${h % 24} h`;
  }
  if (m < 1) return "in under a minute";
  if (m < 60) return `in ${m} min`;
  const h = Math.floor(m / 60), mm = m % 60;
  if (h < 48) return `in ${h} h${mm ? ` ${mm} min` : ""}`;
  return `in ${Math.floor(h / 24)} days ${h % 24} h`;
}

/* Distinct notices that coincide with the launch, by role: on its path, at its pad, elsewhere. A notice with
   lettered areas counts once, under its best role. */
export function closureCounts(r) {
  const best = new Map(), rank = { path: 0, pad: 1 };
  (((r || {}).live || {}).closures || []).forEach((c) => {
    const k = c.area || "", v = rank[c.role] ?? 2;
    if (!best.has(k) || v < best.get(k)) best.set(k, v);
  });
  const n = [0, 0, 0];
  best.forEach((v) => { n[v] += 1; });
  return { path: n[0], pad: n[1], other: n[2] };
}

export function closureWords(c) {
  const parts = [];
  if (c.path) parts.push(`${c.path} closure${c.path === 1 ? "" : "s"} on its path`);
  if (c.pad) parts.push(`${c.pad} at its pad`);
  if (c.other) parts.push(`${c.other} elsewhere`);
  return parts.length ? parts.join(", ") : "no live closure coincides with it";
}

/* The card's model, or { state: "none" } when nothing is scheduled.
   { state: "ok", r, count (text or null), why (why there is no countdown, or ""), hold, stale, ageH, closures,
     passed: [{ r, agoMin }] } */
export function nextLaunch(records, { now, readAt, staleH }) {
  const t0 = typeof now === "number" ? now : Date.parse(now);
  const read = Date.parse(readAt || "");
  const ageH = Number.isFinite(read) ? Math.max(0, (t0 - read) / H) : null;
  const stale = ageH === null || ageH > staleH;
  const ups = (records || []).filter((r) => r && r.status === "upcoming" && !DONE.test(r.ll2_status || ""))
    .map((r) => ({ r, t: Date.parse(r.time || "") })).filter((x) => Number.isFinite(x.t));
  const ahead = ups.filter((x) => until(x.r, x.t) > t0);
  // Finer NETs first: a month-level NET dated the 1st must not stand in front of a launch timed to the minute.
  const fine = ahead.filter((x) => grade(x.r) < 3), pick = (fine.length ? fine : ahead).sort((a, b) => a.t - b.t)[0];
  const passed = ups.filter((x) => grade(x.r) < 2 && x.t <= t0 && t0 - x.t < PASSED_H * H)
    .sort((a, b) => b.t - a.t).map((x) => ({ r: x.r, agoMin: Math.round((t0 - x.t) / 60e3) }));
  if (!pick) return { state: "none", stale, ageH, passed };
  const r = pick.r, hold = HOLD.test(r.ll2_status || "");
  let count = null, why = "";
  if (stale) why = ageH === null ? "the schedule's read time is not known" : `the schedule was read ${Math.round(ageH)} h ago`;
  else if (hold) why = `its status is ${r.ll2_status}`;
  else {
    count = countdown(pick.t - t0, r, t0);
    if (!count) why = "its NET is known only to the " + (prec(r) || "period");
  }
  return { state: "ok", r, count, why, hold, stale, ageH, closures: closureCounts(r), passed };
}

/* "2 h 5 min ago" style for a passed NET. */
export function agoWords(min) {
  if (min < 1) return "just now";
  if (min < 60) return `${min} min ago`;
  const h = Math.floor(min / 60), m = min % 60;
  return `${h} h${m ? ` ${m} min` : ""} ago`;
}
