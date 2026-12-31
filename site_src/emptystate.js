/* Whether an empty list or a zero means the sources were read (the kit's docs/empty-results.md). The state comes
   from the snapshot's `health` (launch/feed.py feed_health), and the words from the kit's copy of emptyResult,
   which the build puts beside this file. */
import { emptyResult } from "./tic-doctrine.js";

const NAME = {
  tfr: "the FAA's TFR list",
  cordon: "NGA navigational warnings (read through Cordon)",
  nms: "the FAA NOTAM service (read through Cordon)",
  schedule: "the launch schedule (Launch Library 2)",
  orbit: "GCAT launches (read through Orbit)",
};
const sources = (...lanes) => Object.fromEntries(lanes.map((k) => [k, NAME[k]]));

/* Which lanes each list or figure rests on. */
export const LANES = {
  areas: sources("tfr", "cordon", "nms"),
  tfr: sources("tfr"),
  schedule: sources("schedule"),
  matches: sources("schedule", "tfr", "cordon", "nms"),
  tests: sources("cordon", "nms"),
  notams: sources("nms"),
  flown: sources("orbit", "schedule"),
  filing: sources("schedule", "nms"),
};

export const result = (health, lanes, what, now) => emptyResult(health, lanes, what, now);

/* A count's text: the number, or a dash when it is zero and a source was not read. */
export function figure(health, n, lanes, what, now) {
  if (n) return { v: String(n), r: null };
  const r = result(health, lanes, what, now);
  return r.state === "nothing_found" ? { v: "0", r: null } : { v: "\u2013", r };
}
