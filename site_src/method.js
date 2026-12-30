/* The Method tab: one entry per prediction Launch makes (what it says, what it is made from, how it is calibrated),
   its live score from data/scores.json, the method version that last changed it and the detail on GitHub, then
   "How Launch learns" and a per-launch scorecard.

   data/scores.json (launch/predictions.py, score()):
     { generated_at, method,
       predictions: [{ key, label, unit, hit_rule, n, hits, misses, open, not_made, states, expected_rate, median_abs_err,
                       p90_abs_err, newest: { id, label, time }, last_changed, doc, causes: { <cause>: n },
                       by_site: [{ site, n, hits, median_abs_err, brier }], by_country: [{ country, ... }],
                       by_vehicle: [{ vehicle, ... }] }],
       causes: [{ id, label, rule, fault, keys }],
       repeats: [{ id, key, cause, label, rule, n, since, fixtures: [{ id, record, label, time, error }] }],
       launches: [{ id, record, label, time, site, country, vehicle, listed_before,
                    rows: [{ key, predicted, predicted_text, range, predicted_at, method, recovered, listed, actual,
                             actual_text, actual_source, error, verdict, p, brier, state, why, closure,
                             cause: { id, inputs, current } }] }],
       closures: [{ id, site, notices, windows, record, label, time, rows }] }
   closures: the closures with no listed launch whose window has opened; a launch that flew in one carries its row
   (`closure` names it). `no_launch` on the vehicle's prediction: the closures nothing flew in.
   A call with a probability carries `p`, the chance it gave, and once scored its `brier`; its prediction then has the
   mean of each (`expected_rate`, `brier`). A row with no figure has the verdict "not made" in the file; the
   page shows its `state` as a plain word with `why` (nocall.js), and `states` counts them by word.
   A miss carries its `cause` (launch/misscause.py), named from `causes`; `repeats` are the causes seen on two current
   misses of one prediction, each published as a fault.
   n counts hits, misses and open rows (a number was given and what flew is not known yet). Any field
   may be null. A missing file, a missing key or n = 0 reads "not scored yet". Every scored number shown comes from
   the file, none from this one. The rates a call carries come from data/method-rates.json (fill()); a figure that
   stands in an entry's words is a dated test's, and that test's note in docs/validation has it.

   The pure parts (ENTRIES, scoreFor, scoreWords, cardRows, docUrl, target) run in Node for the tests; render()
   needs a document. */

import { MEANS, noCall, stateCounts, word, WORDS } from "./nocall.js";

export const REPO = "https://github.com/metacog-osint/launch/blob/main/";
export const SHOW_ROWS = 10;   // a longer list scrolls at about this many rows, with Show all

const METHOD_MD = "doctrine/method.md";
const VALID = "docs/validation/";
const PRED = "doctrine/predictions.md#";

/* Each prediction, in the order a launch's figures are read. `reading`: a caution on what the score can show. `changed` and `doc` stand until scores.json gives its
   own `last_changed` and `doc`. Every claim here is checked against the code and the validation notes it names. */
export const ENTRIES = [
  {
    key: "liftoff", title: "Liftoff time",
    says: "When a launch from a site would lift off in a closure's window, if one comes. A closure area near a launch " +
      "site carries that site's usual liftoff time: \"if a launch from there, around 03:12\". For a scheduled launch " +
      "whose areas match in time and place, the liftoff band is the middle half of the site's past launches. With 2 hours or less to go, a time listed " +
      "to the minute or second stands beside it, marked From the schedule. It is the listing's, so it is not scored here.",
    from: "The opening of the nearest closure (a NOTAM, a Notice to Air Missions, or a navigational warning for " +
      "shipping) plus the site's median minutes from opening to liftoff, over its past launches whose notice lay " +
      "within 450 NM of the pad with a window of 6 h or less. A site needs 5 such launches.",
    calibrated: "On the site's own history: the median and the middle half (quartiles) of opening-to-liftoff, " +
      "rebuilt as the history grows. An area that matches a listed launch from another site carries no expected " +
      "time, since the nearest site is not its launch's. History, not a forecast.",
    changed: "launch-1.5", doc: PRED + "liftoff",
    reading: "The band holds the middle half of past launches, so about half should hit. Far from half either way says the band is wrong.",
  },
  {
    key: "notice_tie", title: "Notice tie level",
    says: "Whether a closure coincides with a scheduled launch, at one of three levels. Time: the launch's NET (its " +
      "\"no earlier than\" time) falls in a window of 6 h or less, or up to 1 h before it opens. Time and place: the " +
      "area also lies near the pad, on a bearing the pad's past closures used, or under the launch's ground track (the " +
      "line on the ground under its orbit). Grouped: GCAT has since dated a launch from that site inside the window. " +
      "\"Names it\" beside the level means the notice's text has the mission's name, or the " +
      "vehicle's where no other listed launch of it falls in the notice's windows. None says an area is for a launch.",
    from: "Launch Library 2's schedule; FAA NOTAMs through the FAA NMS-API and NGA navigational warnings, both read " +
      "through Cordon; FAA space-operations flight restrictions (TFRs); GCAT's launch list.",
    calibrated: "Rules are replayed on stored notices and the launches that flew. The closures recorded on a " +
      "scheduled launch are checked against what flew: {ties}. The vehicle's name alone tied 18 stored notices to 9 past launches, none to the wrong one.",
    changed: "launch-1.66", doc: PRED + "notice-tie",
    reading: "A hit says the launch flew inside the window, not that the notice was issued for it. A notice tied by the vehicle's name alone says nothing of the orbit, so its area feeds no other figure here but the liftoff time. A launch with no notice tied is counted apart, not as a miss. For launches of 20 to 27 Nov 2026 only tied ones were kept, so the rate looks better than it was.",
  },
  {
    key: "inclination", title: "Orbit inclination",
    says: "The tilt of the orbit against the equator, with a range: 0° follows the equator, 90° crosses the poles, " +
      "over 90° runs against Earth's spin. Read from where the closure areas lie downrange of the pad.",
    from: "The bearing from the pad to each closure area on the launch's path: cos i = cos(pad latitude) × " +
      "sin(bearing), the bearing taken over the ground, allowing for Earth's turn under the rocket.",
    calibrated: "Each area's reading is corrected by the median miss of past launches from the same site at a like " +
      "bearing and distance, whose real inclination GCAT lists. The areas are then read together, weighted toward the " +
      "farther and tighter ones. Back-test, each launch left out of its own correction (441 launches): mean error " +
      "0.97°, and the range held the real inclination 85% of the time.",
    changed: "launch-1.12", doc: PRED + "inclination",
    reading: "A hit only says the real figure was inside the range, so read the error and the width of the range with it.",
  },
  {
    key: "node_time", title: "Orbit plane: node and local time",
    says: "Where the orbit crosses the equator (its node). For a sun-synchronous orbit, one that passes over each place " +
      "at about the same local solar time every day, the node is given as that time: LTDN where the satellite crosses " +
      "heading south (the descending node), LTAN where it heads north. The time is mean solar time, the steady clock " +
      "that published values use: 12:00 is when the Sun is overhead on average over the year, and the real Sun runs " +
      "up to about 16 minutes ahead of or behind it. Then the active satellites already in that plane, by series. " +
      "Many launches share a plane; it names no payload.",
    from: "The pad's position, the liftoff band, the inclination above and the heading (north or south) give a " +
      "geometric node: at liftoff the pad lies in the orbit's plane.",
    calibrated: "The gap between that geometric node and the node the payload reached, measured per site, vehicle " +
      "family and corridor from past launches' element sets (CelesTrak's, through Orbit) carried back to liftoff. An " +
      "offset is used from 5 samples whose middle half spans 6 min or less. With too few of one family, a site's " +
      "families are pooled, but only those that agree to 6 min, and only for a family with a sample in the pool; any " +
      "other launch gets no plane, rather than another vehicle's. Where the pad lies farther from the equator than " +
      "the orbit reaches (a 142° orbit turns back at 38°, short of Taiyuan), the pad is in no such plane: the offset is " +
      "then measured from the plane that turns back on the pad's meridian, for the launch's own vehicle family alone, " +
      "from 4 samples, and the range is at least 5 min either side. Each row of " +
      "the plane table on the Live tab says how many launches its offset rests on and its back-test error.",
    changed: "launch-1.20", doc: PRED + "node-time",
    reading: "A launch with no closure notice out yet has no plane: the window is what it is read from. The error holds the whole chain: the liftoff time, the inclination and the offset.",
  },
  {
    key: "path", title: "Flight path and far area",
    says: "An estimated line from the pad through the matched closure areas and on along the orbit's heading. Where " +
      "the far notice is not out yet, it runs on toward where earlier launches with the same near areas had their " +
      "farthest area. With no closure area and no orbit to go on, a weak estimate from past flights: the vehicle's last " +
      "launch from the pad, else the site's usual bearing. An estimate drawn on the map, inside a cone of how far past " +
      "estimates of the same kind were off; a ground track is not airspace.",
    from: "The matched areas within 2,500 NM of the pad, the inclination's heading after the last area, and the " +
      "farthest areas of earlier launches from within 30 NM of the pad that had an area within 10 NM of each of this " +
      "launch's areas (the median of the last three such launches).",
    calibrated: "Back-test with each launch's farthest notice taken away, matched only against launches flown before " +
      "it (426 launches): the far area lay a median 2.8 NM off the line, against 10.0 NM for a line through the near " +
      "areas alone; 90% within 38.7 NM, against 65.6. A path from past flights alone, back-tested on 95 launches since " +
      "2016: 27% ended within 5° of the heading flown, the median 15° off. The Live map's cones: the error 80% of " +
      "back-tested estimates of each kind fell within (docs/validation/cones.md).",
    changed: "launch-1.54", doc: PRED + "path",
    reading: "The score tests the path's heading where it ends. It does not say how far to one side the rocket flew, or where a stage fell.",
  },
  {
    key: "vehicle", title: "Vehicle",
    says: "The vehicle behind a closure near a launch site that no schedule lists a launch for, if a launch comes, with " +
      "the chance that the call is right. A call is made only where the closure's area repeats one that earlier " +
      "launches used and all of them flew on the same vehicle. Otherwise it reads Unknown (nothing to go on) or Unclear " +
      "(the earlier launches differ, or the closure's areas do not all fit a launch from one site), with the reason. " +
      "A listed launch with a closure area tied to it also gets a call of Launch's own, from the same areas or from " +
      "drop distances; it can differ from the listing's. With no call, the listing's is shown.",
    from: "The closure's areas more than 50 NM from the site's pad, against the areas of every earlier launch to orbit " +
      "from within 30 NM of it. Two areas are the same when every corner of each lies within 1 NM of a corner of the " +
      "other. A closure whose windows all run over 6 h, up to a day, is read only where its area fits the site's past " +
      "launches in place; such closures also count at sites with no timing figures, such as Plesetsk.",
    calibrated: "Each past launch read only from the launches before it: right {vehicle 1} of the time after one earlier launch " +
      "and {vehicle 2+} after two or more. Those are the chances a call carries. In the first test (253 calls, to 14 Dec " +
      "2026), naming the vehicle the site had flown most was right 33% of the time on the same launches.",
    changed: "launch-1.61", doc: PRED + "vehicle",
    reading: "The call is frozen when the closure's first window opens, and scored by the launch that flies in a window. A closure where nothing flew is counted apart, not as a miss. The chances are pooled over all sites, and 216 of the 253 calls in the first test were Chinese launches. They come from launches that flew, so a call says nothing of whether one will.",
  },
  {
    key: "payload_series", title: "Payload series",
    says: "Which payload series (a satellite family, such as Yaogan or Gaofen) a scheduled launch carries, with the " +
      "chance that the call is right. A call is made only where the launch's closure area repeats one that earlier " +
      "launches used and all of them flew the same series. Otherwise it reads Unknown (nothing to go on) or Unclear " +
      "(the earlier launches differ), with the reason. Where no closure area gives a call, a public claim posted before " +
      "lift-off may name the series instead, marked unconfirmed. A suborbital flight has no orbit to read, so it doesn't apply there.",
    from: "The closure areas tied to the launch more than 50 NM from its pad, against the areas of every earlier " +
      "launch from within 30 NM of that pad. Two areas are the same when every corner of each lies within 1 NM of a " +
      "corner of the other. Only earlier launches of the same vehicle with a known payload count, and a heading such " +
      "as \"Rideshare\" is not a series.",
    calibrated: "Each past launch read only from the launches before it: right {payload_series 1} of the time after one " +
      "earlier launch and {payload_series 2+} after two or more. Those are the chances a call carries. On the 148 " +
      "launches tested to 23 Dec 2026, naming the series the vehicle had flown most from the site was right 49% and " +
      "85% of the time. The gain in Brier score (the error of a probability forecast, 0 is perfect) is 0.068; its " +
      "95% range, +0.002 to +0.131, only just leaves out no gain. A call from public claims carries the rate of " +
      "claims resting on the same thing in forum thread titles before lift-off: {claims reported} for one reported by " +
      "others and {claims worked_out} for one worked out or guessed. Claims from other kinds of source have no record of their own yet. " +
      "A call from base rates (launch-1.45), where nothing else gives one, carries the vehicle and site's rate, pulled " +
      "toward the vehicle's rate from any site and leaving a share for a series new to it; its settings were fixed on " +
      "launches before 2023 and tested on the 1,069 since: where it said 94% the series flew 91% of the time, against " +
      "99% and 69% for plain shares. It is made only at China coastal (60% or more), China inland (70%) and Russian " +
      "sites (50%), where such calls since 2023 were right 14 of 15, 4 of 7 and 25 of 39 times. " +
      "Where no earlier launch of the vehicle used the same area, one whose area overlaps it by 70% or more " +
      "(intersection over union) stands in, by the same rule (launch-1.47). The 70% was set on launches before 2023. " +
      "Launch makes no such call at China's coastal sites, where they added more wrong calls than right; elsewhere, on " +
      "launches since 2023, they were right 22 of 31 times and, against base rates on the same launches, added 18 right " +
      "calls and 7 wrong. They carry their own rate on all past launches, {near}.",
    changed: "launch-1.47", doc: PRED + "payload-series",
    reading: "Of calls given {payload_series 2+ rate}, that share should hit. The chances are pooled over all sites, and 125 of the 148 past calls were Chinese launches. The same area can serve another payload on the same corridor, and that is how a call misses.",
  },
  {
    key: "stage_roles", title: "Stage roles of areas",
    says: "The part of the rocket most likely to fall in each closure area: first stage, fairing or middle stage, or " +
      "upper stage. A likely role, never a finding that the area is for the launch.",
    from: "The distances at which the same vehicle's past launches from the same site, on the same corridor, had " +
      "their areas, grouped into recurring zones and counted outward: parts fall in the order they separate.",
    calibrated: "A corridor needs 3 past launches, and a zone counts where 30% of them (at least 2) had an area. " +
      "Checked against the stage labels NotamForChina gives some areas: 5 of 7 agree.",
    changed: "launch-1.12", doc: PRED + "stage-roles",
    reading: "No source Launch reads says where a stage fell, so a role is recorded and never scored.",
  },
];
export const KEYS = ENTRIES.map((e) => e.key);

/* The back-test rates in an entry's words, from data/method-rates.json (launch/methodrates.py): "{vehicle 1}" reads
   "NN% (k of n)", "{payload_series 2+ rate}" the share alone, "{ties}" the closures tied to a launch against what
   flew. A rate the file does not give says that it could not be read; no figure stands here in its place. */
export function fill(text, rates, fmt = (t) => t) {
  const r = rates || {};
  const pick = (k) => { const [a, b] = k.split(" ");
    return a === "claims" ? (r.claims || {})[b] : a === "near" ? (r.repeat || {}).near : ((r.repeat || {})[a] || {})[b]; };
  return text.replace(/\{([a-z0-9_+ ]+)\}/g, (_, key) => {
    if (key === "ties") {
      const t = r.ties;
      if (!t || !t.n) return "the counts could not be read";
      return `of ${t.n} closures read on ${fmt(t.read)}, ${t.in_window} flew inside their window, ${t.outside} flew outside it, ` +
        `${t.not_flown} passed with no flight and ${t.pending} were pending`;
    }
    const x = pick(key.replace(/ rate$/, ""));
    if (!x || !x.n) return "a share that could not be read";
    return Math.round(x.rate * 100) + "%" + (key.endsWith(" rate") ? "" : ` (${x.k} of ${x.n})`);
  });
}
export const CALLS_KEY = "closure_calls";   // the section on closures with no listed launch, linked from the Live card

/* A doc path from scores.json ("doctrine/predictions.md#liftoff") or a full address, as a link. */
export function docUrl(doc) {
  if (!doc) return REPO + METHOD_MD;
  return /^https?:\/\//.test(doc) ? doc : REPO + String(doc).replace(/^\/+/, "");
}

/* "#method?inclination" -> "inclination"; anything else -> null. */
export function target(hash) {
  const m = /^#?method\?([a-z_]+)/.exec(hash || "");
  return m && (KEYS.includes(m[1]) || m[1] === CALLS_KEY) ? m[1] : null;
}

const num = (x) => (typeof x === "number" && Number.isFinite(x) ? x : null);

/* One prediction's scored calls split by launch site, launching country and vehicle (scores.json by_site, by_country,
   by_vehicle), for the tables under its entry. A split with no group is left out; the Brier column shows only where
   some group's calls carry a probability. */
export function splits(s) {
  const one = (title, head, xs, field, name = (v) => v) => ({ title, head,
    rows: (xs || []).filter(Boolean).map((r) => ({ name: r[field] ? name(r[field]) : "?", n: r.n, hits: r.hits,
      median_abs_err: r.median_abs_err, brier: num(r.brier) })),
    brier: (xs || []).some((r) => r && num(r.brier) !== null) });
  return [one("By launch site", "Site", s.by_site, "site"), one("By launching country", "Country", s.by_country, "country", countryName),
    one("By vehicle", "Vehicle", s.by_vehicle, "vehicle")].filter((x) => x.rows.length);
}

/* One prediction's score, read defensively. state: "none" (no file or no row), "zero" (n = 0), "scored". */
export function scoreFor(scores, key) {
  const entry = ENTRIES.find((e) => e.key === key) || {};
  const p = ((scores && scores.predictions) || []).find((x) => x && x.key === key);
  const base = { key, label: (p && p.label) || entry.title || key, unit: (p && p.unit) || "",
    hit_rule: (p && p.hit_rule) || "", changed: p ? p.last_changed || null : entry.changed || null, expected: p ? num(p.expected_rate) : null,
    doc: docUrl((p && p.doc) || entry.doc), by_site: ((p && p.by_site) || []).filter(Boolean),
    by_country: ((p && p.by_country) || []).filter(Boolean), by_vehicle: ((p && p.by_vehicle) || []).filter(Boolean),
    causes: (p && p.causes && typeof p.causes === "object") ? p.causes : {} };
  const n = p ? num(p.n) : null;
  if (p) { base.no_launch = num(p.no_launch) || 0; base.states = p.states || {}; base.no_heading = num(p.no_heading) || 0; }
  if (!p || n === null) return { ...base, state: "none" };
  if (n === 0) return { ...base, state: "zero", n: 0, not_made: num(p.not_made) || 0 };
  const hits = num(p.hits) || 0, misses = num(p.misses) || 0, decided = hits + misses;
  return { ...base, state: "scored", n, hits, misses, open: num(p.open) || 0, not_made: num(p.not_made) || 0,
    rate: decided ? hits / decided : null, median: num(p.median_abs_err), p90: num(p.p90_abs_err),
    brier: num(p.brier), newest: p.newest && (p.newest.label || p.newest.id) ? p.newest : null };
}

/* A cause's name from the file's list, else its id. */
export function causeLabel(scores, id) {
  const c = ((scores && scores.causes) || []).find((x) => x && x.id === id);
  return (c && c.label) || String(id || "");
}

/* "Listed time passed over 1; Outside the band, within its spread 1", or "" with no miss given a cause. */
export function causeWords(scores, s) {
  return Object.entries(s.causes || {}).filter(([, n]) => num(n)).map(([id, n]) => `${causeLabel(scores, id)} ${n}`).join("; ");
}

/* The after-action reviews in one place (launch/digest.py does the same for the private copy): each scored row with a
   cause, newest first, and the counts by cause, by launch site, by launching country and by vehicle. Country and
   vehicle are the launch's own in scores.json (the country is GCAT's state code); a launch without one reads "not
   known". Nothing here makes a cause; it only counts what scores.json says. */
export const NOT_KNOWN = "not known";
let REGION = null;
try { REGION = new Intl.DisplayNames(["en"], { type: "region" }); } catch { REGION = null; }
/* A state code as a country name ("CN" -> "China"); "not known" and codes Intl does not know stay as they are. */
export function countryName(cc) {
  if (!cc || cc === NOT_KNOWN) return NOT_KNOWN;
  try { return (REGION && REGION.of(cc)) || cc; } catch { return cc; }
}
export function reviewCounts(scores) {
  const fault = new Map(((scores && scores.causes) || []).filter(Boolean).map((c) => [c.id, c.fault]));
  const rows = [];
  ((scores && scores.launches) || []).filter(Boolean).forEach((l) => (l.rows || []).forEach((r) => {
    const c = (r && r.cause) || {};
    if (!c.id) return;
    rows.push({ id: l.id, record: l.record || "", launch: l.label || l.id, time: l.time || "", site: l.site || NOT_KNOWN,
      country: l.country || NOT_KNOWN, vehicle: l.vehicle || NOT_KNOWN, key: r.key, verdict: r.verdict || "", cause: c.id, label: causeLabel(scores, c.id),
      current: !!c.current, fault: fault.get(c.id) === true });
  }));
  rows.sort((a, b) => b.time.localeCompare(a.time) || a.key.localeCompare(b.key));
  const tally = (xs, f) => {
    const m = new Map();
    xs.forEach((x) => { const k = f(x); m.set(k, (m.get(k) || 0) + 1); });
    return [...m.entries()].sort((a, b) => b[1] - a[1] || (a[0] === NOT_KNOWN) - (b[0] === NOT_KNOWN) || String(a[0]).localeCompare(String(b[0])));
  };
  const by = (field) => tally(rows, (r) => r[field]).map(([k, n]) =>
    ({ name: k, n, causes: tally(rows.filter((r) => r[field] === k), (r) => r.cause).map(([id, m]) => ({ id, label: causeLabel(scores, id), n: m })) }));
  const byCause = tally(rows, (r) => r.cause).map(([id, n]) => ({ id, label: causeLabel(scores, id), n,
    current: rows.filter((r) => r.cause === id && r.current).length, fault: fault.get(id) === true }));
  return { launches: ((scores && scores.launches) || []).filter(Boolean).length, rows, byCause,
    bySite: by("site"), byCountry: by("country"), byVehicle: by("vehicle"), repeats: ((scores && scores.repeats) || []).filter((r) => r && r.id) };
}

const withUnit = (x, unit) => {
  const r = Math.abs(x) >= 100 ? Math.round(x * 10) / 10 : Math.round(x * 100) / 100;
  if (!unit) return String(r);
  return unit === "deg" || unit === "°" ? r + "°" : r + " " + unit;
};
export const MIN_PCT = 5;   // a percentage (hit rate, 90% range) is given from this many scored launches
export const pct = (x) => Math.round(x * 100) + "%";

/* "3 of 4 hit", with a percentage only when enough launches are scored for one to mean something, and the share that
   should hit where the method states one (a band that holds the middle half of past launches should miss half). */
function hitWords(s) {
  const of = s.hits + s.misses;
  if (!of) return `${s.n} recorded, none scored`;
  const note = [of >= MIN_PCT ? pct(s.rate) : "", s.expected ? `about ${pct(s.expected)} should` : ""].filter(Boolean).join("; ");
  return `${s.hits} of ${of} hit` + (note ? ` (${note})` : "");
}

/* "; 2 ended beyond the latitudes the flown orbit reaches, ..." for headings with nothing flown to compare with. */
const noHeading = (n) => (n ? `; ${n} beyond the latitudes the orbit flown reaches, no heading to compare` : "");
const idleWords = (s) => `nothing flew in the windows of ${s.no_launch} closure${s.no_launch === 1 ? "" : "s"}, counted apart`;

/* The launches with no figure, by word: "16 launches: 5 unknown, 11 from the schedule". */
const withoutWords = (s, other = "") => `${s.not_made} ${other}launch${s.not_made === 1 ? "" : "es"}` +
  (stateCounts(s.states) ? `: ${stateCounts(s.states)}` : "");

/* The score in words. fmt formats a UTC time in the viewer's zone (tic-time.js). */
export function scoreWords(s, fmt = (t) => t) {
  if (s.state === "none") return "Not scored yet.";
  if (s.state === "zero") return "Not scored yet: Launch gave no figure of its own for a launch that has flown" +
    (s.not_made ? ` (${withoutWords(s)})` : "") +
    (s.no_launch ? `; ${idleWords(s)}.` : ".");
  const parts = [hitWords(s)];
  if (s.median !== null) parts.push(`median error ${withUnit(s.median, s.unit)}` +
    (s.p90 !== null && s.hits + s.misses >= MIN_PCT ? `, 90% within ${withUnit(s.p90, s.unit)}` : ""));
  if (s.brier !== null) parts.push(`Brier score ${s.brier} (0 is perfect, 1 the worst)`);
  if (s.open && s.hits + s.misses) parts.push(`${s.open} more where what flew is not known yet`);
  if (s.not_made) parts.push(`no figure for ${withoutWords(s, "other ")}`);
  if (s.no_launch) parts.push(idleWords(s));
  if (s.no_heading) parts.push(noHeading(s.no_heading).slice(2));
  let t = parts.join("; ") + ".";
  if (s.newest) t += ` Newest launch: ${s.newest.label || s.newest.id}` + (s.newest.time ? `, ${fmt(s.newest.time)}` : "") + ".";
  return t;
}

/* The short score for the summary table. */
export function scoreShort(s) {
  if (s.state !== "scored") return "not scored yet";
  return hitWords(s) + (s.median !== null ? ` · median ${withUnit(s.median, s.unit)}` : "");
}

const ISO = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/;
/* A predicted or actual value as text: a UTC time in the viewer's zone, a number with its unit, a range. */
export function valueText(v, unit, fmt = (t) => t) {
  if (v === null || v === undefined || v === "") return "—";
  if (Array.isArray(v)) return v.map((x) => valueText(x, unit, fmt)).join(" to ");
  if (typeof v === "string" && ISO.test(v)) return fmt(v);
  if (typeof v === "number") return withUnit(v, unit);
  if (typeof v === "object") {
    if ("lo" in v && "hi" in v) return valueText([v.lo, v.hi], unit, fmt);
    if ("value" in v) return valueText(v.value, unit, fmt);
    return Object.entries(v).map(([k, x]) => `${k} ${valueText(x, unit, fmt)}`).join(", ");
  }
  return String(v);
}
/* Where Launch gave no figure there is nothing to score: never a hit or a miss. */
const VERDICTS = { "hit": "hit", "miss": "miss", "open": "not known yet", "not made": "not scored", "no heading": "no heading to compare" };
/* What a row's predicted and actual values are in: not the error's unit (a node is in degrees, its error in minutes). */
const VALUE_UNIT = { inclination: "deg", node_time: "deg", path: "deg" };

/* A launch's scorecard rows in ENTRIES order (unknown keys after). fmt: a UTC time in the viewer's zone; span: two. */
export function cardRows(scores, launch, fmt = (t) => t, span = (a, b) => fmt(a) + " to " + fmt(b)) {
  const preds = new Map(((scores && scores.predictions) || []).filter(Boolean).map((p) => [p.key, p]));
  const order = (k) => (KEYS.indexOf(k) + 1) || 99;
  return ((launch && launch.rows) || []).filter((r) => r && r.key).slice()
    .sort((a, b) => order(a.key) - order(b.key))
    .map((r) => {
      const p = preds.get(r.key) || {}, e = ENTRIES.find((x) => x.key === r.key), u = VALUE_UNIT[r.key] || "";
      const err = num(r.error), made = r.predicted !== null && r.predicted !== undefined;
      const say = (x) => (r.key === "path" && typeof x === "number" ? "heading " : "") + valueText(x, u, fmt);
      const v = r.verdict || (made ? "open" : "not made");
      // The text form (a node as a local time) carries its own band, so the range in degrees is not repeated.
      const g = Array.isArray(r.range) && r.range.length === 2 && !r.predicted_text ? r.range : null;
      const range = !g ? "" : ISO.test(String(g[0])) ? span(g[0], g[1]) : valueText(g[0], u, fmt) + " to " + valueText(g[1], u, fmt);
      return { key: r.key, label: (e && e.title) || p.label || r.key,
        predicted: made ? r.predicted_text || say(r.predicted) : noCall(r).replace(" for this launch yet", " before it flew"), range,
        chance: made && num(r.p) !== null ? pct(r.p) : "",
        listed: !made && r.listed && r.state !== "schedule" ? String(r.listed) : "",
        actual: r.actual_text || say(r.actual),
        error: err === null ? "—" : (err > 0 ? "+" : "") + withUnit(err, p.unit),
        verdict: VERDICTS[v] || String(v), verdictKey: VERDICTS[v] ? v.replace(" ", "-") : "other",
        source: r.actual_source || "", method: r.method || "", at: r.predicted_at || "", recovered: r.recovered || "",
        cause: v === "miss" && r.cause && r.cause.id ? causeLabel(scores, r.cause.id) : "" };
    });
}

/* The launches with a scorecard, newest first. */
export function cardLaunches(scores) {
  return ((scores && scores.launches) || []).filter((l) => l && l.id && (l.rows || []).length)
    .slice().sort((a, b) => String(b.time || "").localeCompare(String(a.time || "")));
}
/* The one shown first: the newest with a hit or a miss on more than its notice tie (most launches have that), else
   the newest. */
export function firstLaunch(launches) {
  return launches.find((l) => l.rows.some((r) => r && r.key !== "notice_tie" && (r.verdict === "hit" || r.verdict === "miss"))) || launches[0] || null;
}

/* ---------- the page (browser only) ---------- */

function mk(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined && text !== null) e.textContent = text;
  return e;
}
const link = (href, text) => { const a = mk("a", "", text); a.href = href; if (/^https?:/.test(href)) a.rel = "noopener"; return a; };

/* A link to an entry on this page: it opens the entry even when the address already names it. */
function entryLink(box, key, text) {
  const a = link("#method?" + key, text);
  a.addEventListener("click", (ev) => {
    if (ev.ctrlKey || ev.metaKey || ev.shiftKey) return;
    ev.preventDefault(); history.replaceState(null, "", "#method?" + key); open(box, key);
  });
  return a;
}

/* A table that scrolls past SHOW_ROWS rows, with a Show all button. */
function longTable(head, rows) {
  const wrap = mk("div", "tbl-wrap m-long"), t = mk("table"), tr = mk("tr");
  head.forEach((h) => tr.appendChild(mk("th", h.num ? "num" : "", h.label || h)));
  t.appendChild(mk("thead")).appendChild(tr);
  const tb = t.appendChild(mk("tbody"));
  rows.forEach((r) => {
    const row = tb.appendChild(mk("tr"));
    r.forEach((c, i) => { const td = row.appendChild(mk("td", head[i].num ? "num" : "")); td.dataset.label = head[i].label || head[i];
      if (c instanceof Node) td.appendChild(c); else td.textContent = c; });
  });
  wrap.appendChild(t);
  if (rows.length <= SHOW_ROWS) return wrap;
  wrap.classList.add("m-capped");
  // A box that scrolls on its own takes the keyboard focus, so it can be scrolled without a pointer.
  wrap.tabIndex = 0;
  wrap.setAttribute("role", "group");
  wrap.setAttribute("aria-label", `Table of ${rows.length} rows: ${head.map((h) => h.label || h).join(", ")}`);
  const box = mk("div"), b = mk("button", "linkish", `Show all ${rows.length}`);
  b.type = "button";
  b.addEventListener("click", () => {
    const all = wrap.classList.toggle("m-capped") === false;
    b.textContent = all ? "Show fewer" : `Show all ${rows.length}`;
  });
  box.append(wrap, b);
  return box;
}

/* Lead over the community (data/leadtime.json, launch/leadtime.py): how far ahead of the NASASpaceflight forum, known
   watchers and Launch Library 2 Launch first showed each launch or closure. Lead is the source's time less Launch's,
   positive when Launch was first. */
export const LEAD_SOURCES = [["forum", "NASASpaceflight forum"], ["watchers", "Known watchers"], ["ll2", "Launch Library 2"]];
const hrs = (h) => (h === null || h === undefined ? "—" : (h > 0 ? "+" : h < 0 ? "−" : "") + Math.abs(h).toFixed(1) + " h");
export function leadLine(lead) {
  if (!lead || !lead.flag) return "No lead times are published yet.";
  const parts = LEAD_SOURCES.map(([k, name]) => {
    const s = lead.flag[k] || {};
    return `${name}: ahead on ${s.ahead || 0} of ${s.n || 0}` + (s.measured ? `, median lead ${hrs(s.median_h)}` : ", no lead measured");
  });
  return `Since ${String(lead.since || "").slice(0, 10)}, ${lead.n} launches and closures. ` + parts.join("; ") +
    `. ${lead.open_rows} row${lead.open_rows === 1 ? " is" : "s are"} still open, waiting for an archived copy of the forum.`;
}
export function leadCell(j) {
  if (!j) return "—";
  if ("lead_h" in j) return `${j.status}, ${hrs(j.lead_h)}`;
  if ("at_most_h" in j) return `behind, at least ${hrs(-j.at_most_h).replace("+", "")} (${j.basis})`;
  return j.status;
}
export function leadSection(lead, fmt = (t) => t) {
  const sec = mk("section", "card m-lead");
  sec.append(mk("h2", "", "Ahead of the community?"), mk("p", "small", leadLine(lead)));
  if (!lead || !lead.flag) return sec;
  const c = (s, k) => String((s || {})[k] || 0);
  sec.appendChild(longTable(["Source", { label: "Counted", num: true }, { label: "Ahead", num: true }, { label: "Behind", num: true },
    { label: "Same run", num: true }, { label: "Missed", num: true }, { label: "Nothing flew", num: true }, { label: "Median lead", num: true },
    { label: "Range", num: true }, { label: "Open or none", num: true }],
    LEAD_SOURCES.map(([k, name]) => { const s = lead.flag[k] || {};
      return [name, c(s, "n"), c(s, "ahead"), c(s, "behind"), c(s, "same run"), c(s, "missed"), c(s, "nothing flew"), hrs(s.median_h),
        s.measured ? `${hrs(s.min_h)} to ${hrs(s.max_h)}` : "—", String((s.open || 0) + (s.none || 0))]; })));
  const nm = lead.named || {}, named = LEAD_SOURCES.reduce((a, [k]) => a + ((nm[k] || {}).n || 0), 0);
  sec.appendChild(mk("p", "small muted", "Flagging a closure counts as first notice. Naming the vehicle is scored apart: " +
    (named ? LEAD_SOURCES.map(([k, name]) => `${name} ahead on ${(nm[k] || {}).ahead || 0} of ${(nm[k] || {}).n || 0}`).join("; ") + "."
      : "no vehicle call has been made for a closure yet.") + " Closures where nothing flew count against the share ahead. " +
    "A forum post is known only from an archived copy: with none the row is open, never ahead. Behind \"at least\" is a bound " +
    "from a capture or from a Launch Library 2 note citing the post. Lead is the source's time less Launch's first showing."));
  const rows = (lead.rows || []).filter((r) => r.outcome !== "pending").map((r) => [r.name || r.id, r.outcome,
    r.shown ? fmt(r.shown) : "never", ...LEAD_SOURCES.map(([k]) => leadCell((r.flag || {})[k]))]);
  sec.appendChild(longTable(["Launch or closure", "Outcome", "Launch first showed", ...LEAD_SOURCES.map(([, n]) => n)], rows));
  sec.appendChild(mk("p", "small muted", "")).append(link("data/leadtime.json", "Every row, with each time kept"), ".");
  return sec;
}

/* Render the Method tab into `box`. opts: fmt (UTC -> viewer's zone, zone named), example(key) -> Node or null (a
   worked example from the live data), span (two UTC times), method (the feed's method version), launch (the id of the launch to show). */
export function render(box, scores, opts = {}) {
  const fmt = opts.fmt || ((t) => t);
  box.textContent = "";
  const intro = mk("section", "card m-intro");
  intro.append(mk("h2", "", "How Launch predicts, and how it has scored"));
  const ip = mk("p", "small");
  ip.append("Launch reads eight things about a coming launch from closure notices and past launches. Each is an estimate " +
    "from history, and none says a closure is for a launch. What was said is recorded before the launch and scored " +
    "after it flies. ");
  const ver = (scores && scores.method) || opts.method;
  if (ver) ip.append("Method ", mk("code", "", ver), ". ");
  if (scores && scores.generated_at) ip.append(`Scores as of ${fmt(scores.generated_at)}.`);
  else ip.append("No scores are published yet: every entry reads \"not scored yet\" until the first scored launch.");
  intro.appendChild(ip);

  // One line per prediction: its name, its score and the version that last changed it; it opens to the entry.
  ENTRIES.forEach((e) => {
    const s = scoreFor(scores, e.key);
    const d = mk("details", "m-entry"); d.id = "m-" + e.key;
    const sum = mk("summary");
    sum.append(mk("span", "m-title", e.title), mk("span", "m-score small" + (s.state === "scored" ? "" : " muted"), scoreShort(s)),
      mk("code", "m-ver", s.changed || ""));
    d.appendChild(sum);
    const dl = mk("dl", "m-facts small");
    const fact = (k, v) => { const dd = mk("dd"); if (v instanceof Node) dd.appendChild(v); else dd.textContent = v; dl.append(mk("dt", "", k), dd); };
    fact("What it says", e.says);
    fact("Made from", e.from);
    fact("Calibrated", fill(e.calibrated, opts.rates, fmt));
    fact("Score", scoreWords(s, fmt) + (s.hit_rule && s.state !== "none" ? ` What counts as a hit: ${s.hit_rule}` : ""));
    const cw = causeWords(scores, s);
    if (cw) fact("Misses by cause", cw);
    if (e.reading) fact("Reading the score", fill(e.reading, opts.rates, fmt));
    const ch = mk("span"); if (s.changed) ch.append(mk("code", "", s.changed)); else ch.append("none: Launch makes no call of its own");
    fact("Last changed in", ch);
    const dd = mk("span"); dd.append(link(s.doc, "The detail, on GitHub"));
    fact("Detail", dd);
    d.appendChild(dl);
    const ex = opts.example ? opts.example(e.key) : null;
    if (ex) { const w = mk("div", "m-example"); w.append(mk("p", "small m-k", "Worked on today's data"), ex); d.appendChild(w); }
    splits(s).forEach(({ title, head, rows, brier }) => {
      const bs = mk("div", "m-sites small");
      bs.appendChild(mk("p", "m-k", title));
      const cols = [head, { label: "Scored", num: true }, { label: "Hits", num: true }, { label: "Median error", num: true }];
      if (brier) cols.push({ label: "Brier", num: true });
      bs.appendChild(longTable(cols, rows.map((r) => {
        const out = [r.name, String(num(r.n) ?? "—"), String(num(r.hits) ?? "—"),
          num(r.median_abs_err) === null ? "—" : withUnit(r.median_abs_err, s.unit)];
        if (brier) out.push(num(r.brier) === null ? "—" : String(r.brier));
        return out;
      })));
      d.appendChild(bs);
    });
    intro.appendChild(d);
  });
  box.appendChild(intro);

  // One launch's scorecard: each prediction against what flew.
  const sc = mk("section", "card m-card");
  sc.appendChild(mk("h2", "", "One launch, scored"));
  const launches = cardLaunches(scores);
  if (!launches.length) sc.appendChild(mk("p", "small muted", "Not scored yet: no launch has a scorecard."));
  else {
    const pick = mk("select"); pick.id = "m-launch";
    launches.forEach((l) => { const o = mk("option", "", `${l.label || l.id}${l.site ? ", " + l.site : ""}${l.time ? " · " + fmt(l.time) : ""}`); o.value = l.id; pick.appendChild(o); });
    pick.value = launches.some((l) => l.id === opts.launch) ? opts.launch : firstLaunch(launches).id;
    const lab = mk("label", "small"); lab.append("Launch ", pick);
    const out = mk("div");
    const show = () => {
      const l = launches.find((x) => x.id === pick.value) || launches[0];
      const all = cardRows(scores, l, fmt, opts.span);
      const rows = all.map((r) => {
        const name = mk("span"); name.append(KEYS.includes(r.key) ? entryLink(box, r.key, r.label) : r.label);
        if (r.method) name.title = `Said ${r.at ? fmt(r.at) + " " : ""}by ${r.method}`;
        const said = mk("span", "", r.predicted);
        if (r.chance) said.append(" ", mk("span", "m-range", `(${r.chance} chance)`));
        if (r.range) said.append(" ", mk("span", "m-range", `(range ${r.range})`));
        if (r.listed) said.append(" ", mk("span", "m-range", `(listed: ${r.listed})`));
        const v = mk("span"); v.append(mk("span", "m-v m-v-" + r.verdictKey, r.verdict));
        if (r.cause) v.append(" ", mk("span", "m-range", `(${r.cause})`));
        return [name, said, r.actual + (r.source && r.actual !== "—" ? ` (${r.source})` : ""), r.error, v];
      });
      const notes = mk("p", "small muted");
      if (l.listed_before === false) notes.append("No source Launch reads listed this launch before it flew, so " +
        (l.rows.some((r) => r && r.closure) ? "the only call is the one from its closure areas. " : "Launch gave no figures for it. "));
      if (all.some((r) => r.recovered)) notes.append("Read from stored copies of runs made before liftoff; the running record began later. ");
      notes.append("A hit can rest on a wide range: read the error with it. Error is what flew less what was said. ");
      if (l.record) notes.append(link("#history?" + new URLSearchParams({ sel: l.record }), "This launch in History"));
      const none = new Set(l.rows.filter((r) => r && r.verdict === "not made").map((r) => WORDS[r.state] ? r.state : "unknown"));
      const key = mk("p", "small muted", MEANS.filter(([k]) => none.has(k)).map(([k, t]) => `${word(k)}: ${t}.`).join(" "));
      out.replaceChildren(longTable(["Prediction", "Said before launch", "What flew", { label: "Error", num: true }, "Verdict"], rows), ...(none.size ? [key] : []), notes);
    };
    pick.addEventListener("change", show);
    sc.append(lab, out);
    show();
  }
  box.appendChild(sc);

  box.appendChild(reviewSection(box, scores, fmt));

  const learn = mk("section", "card m-learn");
  learn.appendChild(mk("h2", "", "How Launch learns"));
  const ol = mk("ol", "small");
  const li = (...parts) => { const x = mk("li"); x.append(...parts); ol.appendChild(x); };
  li("Before a launch, each prediction is recorded with the time it was made and the method version that made it (",
    link("data/predictions.json", "predictions"), ").");
  li("After the launch flies, each is scored against what flew: Launch Library 2 for the time, GCAT for the " +
    "inclination and the payload series, the payload's first element set for the plane. A hit or a miss follows the prediction's own rule, " +
    "given in its entry (", link("data/scores.json", "scores"), ").");
  li("A miss is reviewed for its cause: a matching rule that passed over a notice that fits, a filter that dropped " +
    "one, a calibration built on launches unlike this one, a source Launch does not read, or no notice at all. The ",
    link("data/changelog.json", "change log"), " lists what Launch read and when. An example: the orbit plane was " +
    "missed for the Long March 4B launch from Taiyuan on 11 Dec 2026 (UTC), because its offset came from Long March 2 " +
    "and 6 launches there. Since launch-1.17 a vehicle family with no measurement of its own in the pool gets no plane (",
    link(REPO + VALID + "node.md", "the miss and the test of the fix"), "). The miss stays in the score.");
  const reps = ((scores && scores.repeats) || []).filter((r) => r && r.id);
  li("Each miss also carries a cause from a short fixed list, each with its rule, worked out from the frozen reading " +
    "and what flew: the window moved after the reading, a listed time passed over, the inclination off its range, and " +
    "so on (", link(REPO + PRED + "causes", "the list"), "). A cause seen on two misses of a prediction as it stands " +
    "is published as a fault, with the launches, to be looked into on its own. Misses within the band's spread or at a " +
    "call's own odds open none. " + (reps.length ? "Seen twice now: " + reps.map((r) =>
      `${(ENTRIES.find((e) => e.key === r.key) || {}).title || r.key}, ${causeLabel(scores, r.cause).toLowerCase()} (${r.n})`).join("; ") + "."
      : "None is seen twice now."));
  li("A change to how a figure is worked out ships only with a back-test on past launches, and gets a new method " +
    "version, named on each entry here. Numbers already recorded keep the version that made them, so old misses " +
    "stay on the record (", link(REPO + "doctrine/predictions.md#how-a-method-change-is-accepted", "the test a change must pass"), ", ",
    link(REPO + VALID, "back-tests"), ", ", link(REPO + METHOD_MD, "the method in full"), ").");
  learn.appendChild(ol);
  box.appendChild(learn);
  if (opts.lead !== undefined) box.appendChild(leadSection(opts.lead, fmt));
  if (scores && (scores.closure_calls || []).length) box.appendChild(callSection(scores, fmt));
  if (scores && (scores.closure_estimates || []).length) box.appendChild(estimateSection(scores));
  if (scores && scores.lead_over_ll2) box.appendChild(ll2Section(scores.lead_over_ll2));
}

/* The estimate of a closure with no listed launch (data/scores.json closure_estimates, launch/predictions.py ESTIMATES):
   its inclination, azimuth and payload series against the launch that flew in the window. Every count with its n. */
export function estimateLine(p) {
  const n = num(p.n) || 0, done = (p.hits || 0) + (p.misses || 0), idle = p.no_launch || 0;
  return `${p.label}: ` + (n ? hitWords({ n, hits: p.hits || 0, misses: p.misses || 0, expected: num(p.expected_rate),
      rate: done ? (p.hits || 0) / done : null }) +
      (num(p.median_abs_err) !== null ? `, median error ${withUnit(p.median_abs_err, p.unit)}` : "") +
      (p.open && done ? `, ${p.open} open` : "") : "n = 0, no launch to score it yet") +
    (idle ? `; nothing flew in ${idle} closure${idle === 1 ? "" : "s"}, counted apart` : "") +
    (p.no_orbit ? `; ${p.no_orbit} flew suborbital, no orbit to compare` : "") + noHeading(p.no_heading);
}
export function estimateSection(scores) {
  const sec = mk("section", "card m-est"), ul = mk("ul", "small");
  for (const p of scores.closure_estimates) ul.appendChild(mk("li", "", estimateLine(p) + "."));
  sec.append(mk("h2", "", "Closures with no listed launch: the estimate"), ul,
    mk("p", "small muted", "Where earlier launches used a closure's areas, Launch gives the orbit, bearing and payload series " +
      "those launches point to. Each is kept as it stood when the first window opened and scored by the launch that " +
      "flew in it. These are in no count of the listed launches above."));
  const a = mk("a", "small", "The hit rules"); a.href = docUrl(scores.closure_estimates[0].doc);
  sec.appendChild(a);
  return sec;
}

/* Launch's calls on a closure with no listed launch (data/scores.json closure_calls, launch/predictions.py CLOSURE_CALLS):
   the expected liftoff and the chance that nothing flies. Every count with its n. */
export function callLine(p) {
  const n = num(p.n) || 0;
  if (!n) return `${p.label}: n = 0, no closure to score it yet`;
  return estimateLine(p) + (num(p.brier) !== null ? `, Brier score ${p.brier} (0 is perfect, 1 the worst)` : "");
}
/* The closures whose chance of no launch is recorded, newest first: [opened, site, notices, call, what happened, verdict]. */
export function callRows(scores, fmt = (t) => t) {
  return ((scores && scores.closures) || []).filter(Boolean).flatMap((c) => {
    const r = (c.calls || []).find((x) => x && x.key === "no_launch" && num(x.p) !== null);
    if (!r) return [];
    return [[((c.windows || [])[0] || [])[0] ? fmt(c.windows[0][0]) : "—", c.site || "Unclear", (c.notices || []).join(", "),
      `No launch, ${pct(r.p)}`, r.actual === "no launch" ? "No launch" : r.actual === "launch" ? c.label || "A launch flew" : "Not known yet",
      VERDICTS[r.verdict] || String(r.verdict || "")]];
  });
}
export function callSection(scores, fmt) {
  const sec = mk("section", "card m-calls"), ul = mk("ul", "small"), rows = callRows(scores, fmt);
  sec.id = "m-" + CALLS_KEY;
  for (const p of scores.closure_calls) ul.appendChild(mk("li", "", callLine(p) + "."));
  sec.append(mk("h2", "", "Closures with no listed launch: Launch's calls"),
    mk("p", "small", "For each closure near a launch site with no listed launch, Launch gives the chance that no launch flies, the " +
      "liftoff time to expect if one does, and the vehicle where earlier launches point to one. A call is a forecast and is never an alert."),
    ul);
  if (rows.length) sec.appendChild(longTable(["First window", "Site", "Notices", "Call", "What happened", "Verdict"], rows));
  sec.appendChild(mk("p", "small muted", "Each call is kept as it stood when the first window opened. The chance of no launch is scored " +
    "when a launch flies from the site in a window, or 7 days after the last window with none. It is a hit when the likelier side came " +
    "true. The vehicle calls are counted in the Vehicle entry above."));
  const a = mk("a", "small", "The hit rules"); a.href = docUrl(scores.closure_calls[0].doc);
  sec.appendChild(a);
  return sec;
}

/* Launch's own calls against Launch Library 2's listing (data/scores.json lead_over_ll2, launch/ll2lead.py). Every count
   with its n; a median only where one was measured. */
export const LL2_FACTS = [["vehicle", "Vehicle"], ["payload_series", "Payload series"]];
export function ll2Line(l) {
  if (!l || !l.facts) return "No calls are compared with Launch Library 2 yet.";
  return LL2_FACTS.map(([k, name]) => {
    const s = l.facts[k] || {}, n = s.n || 0;
    if (!n) return `${name}: n = 0, no call made yet`;
    const differ = s.differ || 0, noted = s["same as a note"] || 0, hedged = (s.leads_by || {})["hedged note"] || 0;
    return `${name}: ${n} call${n === 1 ? "" : "s"}, ${s.agree || 0} agreed with the listing, ` +
      (noted ? `${noted} said what an update note had already said, ` : "") + `${differ} differed` +
      (differ ? ` (Launch right ${s["Launch right"] || 0}, listing right ${s["listing right"] || 0}, neither ${s.neither || 0}, open ${s.open || 0})` : "") +
      (s.measured ? `; ${leadWords(s.median_h)} Launch Library 2 carried what flew (n = ${s.measured}` +
        (hedged ? `, ${hedged} counted from a hedged note` : "") + ")" : "; no lead measured");
  }).join(". ") + ".";
}
const leadWords = (h) => `Launch's call came a median ${Math.abs(h).toFixed(1)} h ${h < 0 ? "after" : "before"}`;

/* A figure this card once gave, kept as it stood: when the rule changed, what it said and why (ll2lead.py CORRECTIONS). */
const day = (d) => new Date(d + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
export function correctionText(c) {
  const w = c.was || {};
  return `Until ${day(c.date)} this card counted ${w.n} payload series calls, ${w["Launch right"]} of them as Launch right against the listing, ` +
    `with a median lead of ${hrs(w.median_h)} (n = ${w.measured}) and ${w["listing never"]} the listing never matched. ` +
    `The rule then: ${w.rule} ${c.why}`;
}
export function ll2Section(l) {
  const sec = mk("section", "card m-ll2");
  sec.append(mk("h2", "", "Calls against Launch Library 2"), mk("p", "small", ll2Line(l)));
  if (!l || !l.facts) return sec;
  const c = (s, k) => String((s || {})[k] || 0);
  sec.appendChild(longTable(["Fact", { label: "Calls", num: true }, { label: "Agreed", num: true }, { label: "Same as a note", num: true }, { label: "Differed", num: true },
    { label: "Launch right", num: true }, { label: "Listing right", num: true }, { label: "Neither", num: true }, { label: "Open", num: true },
    { label: "Ahead", num: true }, { label: "Behind", num: true }, { label: "Median lead", num: true }],
    LL2_FACTS.map(([k, name]) => { const s = l.facts[k] || {};
      return [name, c(s, "n"), c(s, "agree"), c(s, "same as a note"), c(s, "differ"), c(s, "Launch right"), c(s, "listing right"), c(s, "neither"), c(s, "open"),
        c(s, "ahead"), c(s, "behind"), hrs(s.median_h)]; })));
  sec.appendChild(mk("p", "small muted", "A call differs when it names something other than the listing, or the listing named none. " +
    "Launch Library 2 also posts dated update notes. Where the listing names no payload series and an earlier note does, " +
    "the call is counted as the same as the note, even when the note says only that the series is probable. " +
    "Lead is the first time Launch Library 2 carried what flew, in its listing or a note, less the first run in which Launch made the call. " +
    "The flight path is not compared: Launch Library 2 gives an orbit name, not a path."));
  (l.corrections || []).forEach((x) => {
    const p = mk("p", "small");
    p.append(mk("strong", "", `Corrected ${day(x.date)} (${x.method}). `), correctionText(x));
    sec.appendChild(p);
  });
  return sec;
}

/* "Every miss, reviewed": the counts reviewCounts() gives, as tables. */
function reviewSection(box, scores, fmt) {
  const sec = mk("section", "card m-reviews"); sec.id = "m-reviews";
  sec.appendChild(mk("h2", "", "Every miss, reviewed"));
  const d = reviewCounts(scores);
  const p = mk("p", "small");
  p.append("After a launch flies, each prediction that missed, and each launch with no closure notice tied to it beforehand, " +
    "is reviewed for its cause, from the fixed list (", link(REPO + PRED + "causes", "causes"), ", ",
    link(REPO + PRED + "untied", "launches with no notice tied"), "). ");
  if (!d.rows.length) { p.append("No review has named a cause yet."); sec.appendChild(p); return sec; }
  p.append(`${d.launches} launches are scored; ${d.rows.length} of their readings carry a cause. ` +
    "A cause counts as current when the reading was made by the rules in force now. A cause marked as a fault points at " +
    "a rule of Launch's to change; the others (a notice that does not exist, a miss within a band's own spread) do not.");
  sec.appendChild(p);
  const cs = (xs) => xs.map((c) => `${c.label} ${c.n}`).join("; ");
  sec.append(mk("h3", "", "By cause"), longTable(["Cause", { label: "Readings", num: true }, { label: "Current", num: true }, "A fault"],
    d.byCause.map((c) => [c.label, String(c.n), String(c.current), c.fault ? "yes" : "no"])));
  sec.append(mk("h3", "", "By launch site"), longTable(["Site", { label: "Readings", num: true }, "Causes"],
    d.bySite.map((s) => [s.name, String(s.n), cs(s.causes)])));
  sec.append(mk("h3", "", "By launching country"), longTable(["Country", { label: "Readings", num: true }, "Causes"],
    d.byCountry.map((s) => [countryName(s.name), String(s.n), cs(s.causes)])));
  sec.append(mk("h3", "", "By vehicle"), longTable(["Vehicle", { label: "Readings", num: true }, "Causes"],
    d.byVehicle.map((s) => [s.name, String(s.n), cs(s.causes)])));
  sec.appendChild(mk("p", "small", d.repeats.length
    ? "Seen twice under the current rules, so published as a fault: " + d.repeats.map((r) =>
      `${(ENTRIES.find((e) => e.key === r.key) || {}).title || r.key}, ${causeLabel(scores, r.cause).toLowerCase()} (${r.n})`).join("; ") + "."
    : "No cause is seen twice under the current rules."));
  sec.appendChild(mk("h3", "", "Each reading with a cause"));
  sec.appendChild(longTable(["Flew", "Launch", "Site", "Prediction", "Verdict", "Cause", "Current"],
    d.rows.map((r) => {
      const name = mk("span"); name.append(r.record ? link("#history?" + new URLSearchParams({ sel: r.record }), r.launch) : r.launch);
      const what = mk("span"); what.append(KEYS.includes(r.key) ? entryLink(box, r.key, (ENTRIES.find((e) => e.key === r.key) || {}).title || r.key) : r.key);
      return [r.time ? fmt(r.time) : "—", name, r.site, what, VERDICTS[r.verdict] || r.verdict, r.label, r.current ? "yes" : "no"];
    })));
  return sec;
}

/* Open one entry and bring it into view. */
export function open(box, key, scroll = true) {
  const d = box.querySelector("#m-" + key);
  if (!d) return;
  d.open = true;
  if (scroll) d.scrollIntoView({ block: "start" });
  const s = d.querySelector("summary"); if (s) s.focus({ preventScroll: true });
}

/* A small "how?" link to a prediction's entry, for figures on the Live tab. */
export function howLink(key, doc = document) {
  const a = doc.createElement("a");
  a.className = "how"; a.href = "#method?" + key; a.textContent = "how?";
  const e = ENTRIES.find((x) => x.key === key);
  a.title = e ? `How Launch makes the ${e.title.toLowerCase()}, and how it has scored` : "How this is made";
  return a;
}
