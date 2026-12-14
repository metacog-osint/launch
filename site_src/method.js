/* The Method tab: one entry per prediction Launch makes (what it says, what it is made from, how it is calibrated),
   its live score from data/scores.json, the method version that last changed it and the detail on GitHub, then
   "How Launch learns" and a per-launch scorecard.

   data/scores.json (built by the scoring step, launch/*.py):
     { generated_at, method,
       predictions: [{ key, label, unit, hit_rule, n, hits, misses, open, median_abs_err, p90_abs_err,
                       newest: { id, label, time }, last_changed, doc, by_site: [{ site, n, hits, median_abs_err }] }],
       launches: [{ id, label, time, site, rows: [{ key, predicted, predicted_at, method, actual, actual_source,
                                                    error, verdict }] }] }
   Any field may be null. A missing file, a missing key or n = 0 reads "not scored yet".

   The pure parts (ENTRIES, scoreFor, scoreWords, cardRows, docUrl, target) run in Node for the tests; render()
   needs a document. */

export const REPO = "https://github.com/metacog-osint/launch/blob/main/";
export const SHOW_ROWS = 10;   // a longer list scrolls at about this many rows, with Show all

const METHOD_MD = "doctrine/method.md";
const VALID = "docs/validation/";

/* Each prediction, in the order a launch's figures are read. `changed` and `doc` stand until scores.json gives its
   own `last_changed` and `doc`. Every claim here is checked against the code and the validation notes it names. */
export const ENTRIES = [
  {
    key: "liftoff", title: "Liftoff time",
    says: "When a launch from a site would lift off in a closure's window, if one comes. A closure area near a launch " +
      "site carries that site's usual liftoff time: \"if a launch from there, around 03:12\". For a scheduled launch " +
      "whose areas match in time and place, the liftoff band is the middle half of the site's past launches.",
    from: "The opening of the nearest closure (a NOTAM, a Notice to Air Missions, or a navigational warning for " +
      "shipping) plus the site's median minutes from opening to liftoff, over its past launches whose notice lay " +
      "within 450 NM of the pad with a window of 6 h or less. A site needs 5 such launches.",
    calibrated: "On the site's own history: the median and the middle half (quartiles) of opening-to-liftoff, " +
      "rebuilt as the history grows. An area that matches a listed launch from another site carries no expected " +
      "time, since the nearest site is not its launch's. History, not a forecast.",
    changed: "launch-1.11", doc: METHOD_MD,
  },
  {
    key: "notice_tie", title: "Notice tie level",
    says: "Whether a closure coincides with a scheduled launch, at one of three levels. Time: the launch's NET (its " +
      "\"no earlier than\" time) falls in a window of 6 h or less, or up to 1 h before it opens. Time and place: the " +
      "area also lies near the pad, on a bearing the pad's past closures used, or under the launch's ground track (the " +
      "line on the ground under its orbit). Grouped: GCAT has since dated a launch from that site inside the window. " +
      "\"Names it\" beside the level means the notice's text has the mission's name. None says an area is for a launch.",
    from: "Launch Library 2's schedule; FAA NOTAMs through the FAA NMS-API and NGA navigational warnings, both read " +
      "through Cordon; FAA space-operations flight restrictions (TFRs); GCAT's launch list.",
    calibrated: "Rules are replayed on stored notices and the launches that flew. The closures recorded on a " +
      "scheduled launch are checked against what flew: on 10 Dec 2026, of 79, 57 flew in their window, 2 outside it, " +
      "20 still pending.",
    changed: "launch-1.10", doc: VALID + "backtest.md",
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
    changed: "launch-1.12", doc: VALID + "inclination.md",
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
      "offset is used from 5 samples whose middle half spans 6 min or less, so most sites have none yet. Each row of " +
      "the plane table on the Live tab names the launches its offset rests on and its back-test error.",
    changed: "launch-1.11", doc: METHOD_MD,
  },
  {
    key: "path", title: "Flight path and far area",
    says: "An estimated line from the pad through the matched closure areas and on along the orbit's heading. Where " +
      "the far notice is not out yet, it runs on toward where earlier launches with the same near areas had their " +
      "farthest area. An estimate drawn on the map; a ground track is not airspace.",
    from: "The matched areas within 2,500 NM of the pad, the inclination's heading after the last area, and the " +
      "farthest areas of earlier launches from within 30 NM of the pad that had an area within 10 NM of each of this " +
      "launch's areas (the median of the last three such launches).",
    calibrated: "Back-test with each launch's farthest notice taken away, matched only against launches flown before " +
      "it (426 launches): the far area lay a median 2.8 NM off the line, against 10.0 NM for a line through the near " +
      "areas alone; 90% within 38.7 NM, against 65.6.",
    changed: "launch-1.14", doc: VALID + "far-area.md",
  },
  {
    key: "vehicle", title: "Vehicle",
    says: "For a listed launch the vehicle shown is Launch Library 2's, not Launch's. For a closure with no listed " +
      "launch, Launch counts which vehicles flew from that site before, narrowed by the orbit the areas imply and by " +
      "past areas in the same places.",
    from: "GCAT's past launches from the site; the areas' inclination reading; past notice areas within 60 NM of " +
      "this one's.",
    calibrated: "Counts with 95% ranges, kept in Launch's own ledger and scored when a launch flies in the window; " +
      "they are not shown per closure on this site. Back-test, each launch left out (853 launches): the site alone " +
      "names the right vehicle first 42% of the time, narrowed by orbit and areas 53%.",
    changed: "vehicles-0.1", doc: VALID + "backtest.md",
  },
  {
    key: "payload_series", title: "Payload series",
    says: "For a launch whose payload is not listed: which payload series (a satellite family, such as Yaogan or " +
      "Gaofen) the same vehicle has carried from the same site, recent launches counting more.",
    from: "GCAT's past launches of the vehicle from the site, each counted less the older it is (halving about every " +
      "2 years). Narrowing by orbit and closure areas was tried and is not used: it added nothing in the back-test.",
    calibrated: "Back-test (806 launches): the top series was right 38% of the time and within the top three 60%. The " +
      "age weighting lowered the Brier score (the error of a probability forecast, 0 is perfect) from 0.736 to 0.710 " +
      "over 2,123 launches. Kept in Launch's own ledger and scored once the payload is known; not shown per launch " +
      "on this site.",
    changed: "payloads-0.3", doc: VALID + "backtest.md",
  },
  {
    key: "stage_roles", title: "Stage roles of areas",
    says: "The part of the rocket most likely to fall in each closure area: first stage, fairing or middle stage, or " +
      "upper stage. A likely role, never a finding that the area is for the launch.",
    from: "The distances at which the same vehicle's past launches from the same site, on the same corridor, had " +
      "their areas, grouped into recurring zones and counted outward: parts fall in the order they separate.",
    calibrated: "A corridor needs 3 past launches, and a zone counts where 30% of them (at least 2) had an area. " +
      "Checked against the stage labels NotamForChina gives some areas: 5 of 7 agree.",
    changed: "launch-1.12", doc: VALID + "inclination.md#stage-roles",
  },
];
export const KEYS = ENTRIES.map((e) => e.key);

/* A doc path from scores.json ("doctrine/predictions.md#liftoff") or a full address, as a link. */
export function docUrl(doc) {
  if (!doc) return REPO + METHOD_MD;
  return /^https?:\/\//.test(doc) ? doc : REPO + String(doc).replace(/^\/+/, "");
}

/* "#method?inclination" -> "inclination"; anything else -> null. */
export function target(hash) {
  const m = /^#?method\?([a-z_]+)/.exec(hash || "");
  return m && KEYS.includes(m[1]) ? m[1] : null;
}

const num = (x) => (typeof x === "number" && Number.isFinite(x) ? x : null);

/* One prediction's score, read defensively. state: "none" (no file or no row), "zero" (n = 0), "scored". */
export function scoreFor(scores, key) {
  const entry = ENTRIES.find((e) => e.key === key) || {};
  const p = ((scores && scores.predictions) || []).find((x) => x && x.key === key);
  const base = { key, label: (p && p.label) || entry.title || key, unit: (p && p.unit) || "",
    hit_rule: (p && p.hit_rule) || "", changed: (p && p.last_changed) || entry.changed || null,
    doc: docUrl((p && p.doc) || entry.doc), by_site: ((p && p.by_site) || []).filter(Boolean) };
  const n = p ? num(p.n) : null;
  if (!p || n === null) return { ...base, state: "none" };
  if (n === 0) return { ...base, state: "zero", n: 0, open: num(p.open) || 0 };
  const hits = num(p.hits) || 0, misses = num(p.misses) || 0, decided = hits + misses;
  return { ...base, state: "scored", n, hits, misses, open: num(p.open) || 0,
    rate: decided ? hits / decided : null, median: num(p.median_abs_err), p90: num(p.p90_abs_err),
    newest: p.newest && (p.newest.label || p.newest.id) ? p.newest : null };
}

const withUnit = (x, unit) => {
  const r = Math.abs(x) >= 100 ? Math.round(x * 10) / 10 : Math.round(x * 100) / 100;
  if (!unit) return String(r);
  return unit === "deg" || unit === "°" ? r + "°" : r + " " + unit;
};
export const MIN_PCT = 5;   // a percentage (hit rate, 90% range) is given from this many scored launches
export const pct = (x) => Math.round(x * 100) + "%";

/* "3 of 4 hit", with a percentage only when enough launches are scored for one to mean something. */
function hitWords(s) {
  const of = s.hits + s.misses;
  return of ? `${s.hits} of ${of} hit` + (of >= MIN_PCT ? ` (${pct(s.rate)})` : "") : `${s.n} recorded, none judged a hit or a miss`;
}

/* The score in words. fmt formats a UTC time in the viewer's zone (tic-time.js). */
export function scoreWords(s, fmt = (t) => t) {
  if (s.state === "none") return "Not scored yet.";
  if (s.state === "zero") return "Not scored yet: no launch has flown since it was first recorded" +
    (s.open ? ` (${s.open} waiting).` : ".");
  const parts = [hitWords(s)];
  if (s.median !== null) parts.push(`median error ${withUnit(s.median, s.unit)}` +
    (s.p90 !== null && s.n >= MIN_PCT ? `, 90% within ${withUnit(s.p90, s.unit)}` : ""));
  if (s.open) parts.push(`${s.open} waiting for the launch`);
  let t = parts.join("; ") + ".";
  if (s.newest) t += ` Newest: ${s.newest.label || s.newest.id}` + (s.newest.time ? `, ${fmt(s.newest.time)}` : "") + ".";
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
/* A figure Launch gave no reading of its own for is "not made", never a hit or a miss. */
const VERDICT = { hit: "hit", miss: "miss", open: "waiting", pending: "waiting", not_made: "not made", none: "not made" };
const verdictOf = (r) => { const v = String(r.verdict || "").trim().toLowerCase().replace(/[\s-]+/g, "_");
  return v || (r.predicted === null || r.predicted === undefined ? "not_made" : "unscored"); };

/* A launch's scorecard rows in ENTRIES order (unknown keys after), each with its prediction's label and unit. */
export function cardRows(scores, launch, fmt = (t) => t) {
  const preds = new Map(((scores && scores.predictions) || []).filter(Boolean).map((p) => [p.key, p]));
  const order = (k) => (KEYS.indexOf(k) + 1) || 99;
  return ((launch && launch.rows) || []).filter((r) => r && r.key).slice()
    .sort((a, b) => order(a.key) - order(b.key))
    .map((r) => {
      const p = preds.get(r.key) || {}, unit = p.unit || "";
      const e = ENTRIES.find((x) => x.key === r.key);
      const err = num(r.error), v = verdictOf(r);
      return { key: r.key, label: p.label || (e && e.title) || r.key,
        predicted: valueText(r.predicted, unit, fmt), actual: valueText(r.actual, unit, fmt),
        error: err === null ? (r.error ? String(r.error) : "—") : (err > 0 ? "+" : "") + withUnit(err, unit),
        verdict: VERDICT[v] || (v === "unscored" ? "not scored" : v.replace(/_/g, " ")), verdictKey: v, source: r.actual_source || "", method: r.method || "",
        at: r.predicted_at || "" };
    });
}

/* The launches with a scorecard, newest first. */
export function cardLaunches(scores) {
  return ((scores && scores.launches) || []).filter((l) => l && l.id && (l.rows || []).length)
    .slice().sort((a, b) => String(b.time || "").localeCompare(String(a.time || "")));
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
  const box = mk("div"), b = mk("button", "linkish", `Show all ${rows.length}`);
  b.type = "button";
  b.addEventListener("click", () => {
    const all = wrap.classList.toggle("m-capped") === false;
    b.textContent = all ? "Show fewer" : `Show all ${rows.length}`;
  });
  box.append(wrap, b);
  return box;
}

/* Render the Method tab into `box`. opts: fmt (UTC -> viewer's zone, zone named), example(key) -> Node or null (a
   worked example from the live data), method (the feed's method version), launch (the id of the launch to show). */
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
    fact("Calibrated", e.calibrated);
    fact("Score", scoreWords(s, fmt) + (s.hit_rule ? ` A hit: ${s.hit_rule}` : ""));
    const ch = mk("span"); if (s.changed) ch.append(mk("code", "", s.changed)); else ch.append("not recorded");
    fact("Last changed in", ch);
    const dd = mk("span"); dd.append(link(s.doc, "The detail, on GitHub"));
    fact("Detail", dd);
    d.appendChild(dl);
    const ex = opts.example ? opts.example(e.key) : null;
    if (ex) { const w = mk("div", "m-example"); w.append(mk("p", "small m-k", "Worked on today's data"), ex); d.appendChild(w); }
    if (s.by_site.length) {
      const bs = mk("div", "m-sites small");
      bs.appendChild(mk("p", "m-k", "By launch site"));
      bs.appendChild(longTable(["Site", { label: "Scored", num: true }, { label: "Hits", num: true }, { label: "Median error", num: true }],
        s.by_site.map((r) => [r.site || "?", String(num(r.n) ?? "—"), String(num(r.hits) ?? "—"),
          num(r.median_abs_err) === null ? "—" : withUnit(r.median_abs_err, s.unit)])));
      d.appendChild(bs);
    }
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
    if (launches.some((l) => l.id === opts.launch)) pick.value = opts.launch;
    const lab = mk("label", "small"); lab.append("Launch ", pick);
    const out = mk("div");
    const show = () => {
      const l = launches.find((x) => x.id === pick.value) || launches[0];
      const rows = cardRows(scores, l, fmt).map((r) => {
        const v = mk("span", "m-v m-v-" + r.verdictKey, r.verdict);
        const lab2 = mk("span"); lab2.append(KEYS.includes(r.key) ? entryLink(box, r.key, r.label) : r.label);
        if (r.method) lab2.title = `Predicted ${r.at ? fmt(r.at) + " " : ""}by ${r.method}`;
        return [lab2, r.predicted, r.actual + (r.source ? ` (${r.source})` : ""), r.error, v];
      });
      out.replaceChildren(longTable(["Prediction", "Predicted", "What flew", { label: "Error", num: true }, "Verdict"], rows));
    };
    pick.addEventListener("change", show);
    sc.append(lab, out);
    show();
  }
  box.appendChild(sc);

  const learn = mk("section", "card m-learn");
  learn.appendChild(mk("h2", "", "How Launch learns"));
  const ol = mk("ol", "small");
  const li = (...parts) => { const x = mk("li"); x.append(...parts); ol.appendChild(x); };
  li("Before a launch, each prediction is recorded with the time it was made and the method version that made it (",
    link("data/predictions.json", "predictions"), ").");
  li("After the launch flies, each is scored against what flew: Launch Library 2 and GCAT for the time, vehicle and " +
    "payload, the payload's first element set for the plane. A hit or a miss follows the prediction's own rule, " +
    "given in its entry (", link("data/scores.json", "scores"), ").");
  li("A miss is reviewed for its cause: a matching rule that passed over a notice that fits, a filter that dropped " +
    "one, a calibration built on launches unlike this one, a source Launch does not read, or no notice at all. The ",
    link("data/changelog.json", "change log"), " lists what Launch read and when.");
  li("A change to how a figure is worked out ships only with a back-test on past launches, and gets a new method " +
    "version, named on each entry here (", link(REPO + VALID, "back-tests"), ", ", link(REPO + METHOD_MD, "the method in full"), ").");
  learn.appendChild(ol);
  box.appendChild(learn);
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
