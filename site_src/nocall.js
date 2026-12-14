/* Where Launch gives no figure of its own, the plain word a reader sees, with the reason where the data gives one.
   launch/nocall.py holds the same words and says when each is used; a test keeps the two alike.
     noCall(c)      "Unknown: no earlier launch used this area" for a call or a scores.json row ({ state, why, listed })
     stateCounts(m) "5 unknown, 11 from the schedule" from a prediction's `states` */

export const WORDS = { "unknown": "Unknown", "unclear": "Unclear", "schedule": "From the schedule",
  "does not apply": "Doesn't apply", "not yet": "Not predicted yet" };
export const MEANS = [["unknown", "nothing to go on, such as no closure tied to the launch or no earlier launch on the area"],
  ["unclear", "the evidence conflicts, such as earlier launches that flew different vehicles"],
  ["schedule", "the listing gives it, so Launch makes no call of its own"],
  ["does not apply", "a suborbital flight has no orbit to read"],
  ["not yet", "the launch flew before Launch made that kind of call"]];

export const word = (state) => WORDS[state] || WORDS.unknown;

/* What the schedule lists stands in for the reason where the listing is the answer. No reason is made up where the data
   gives none. */
export function noCall(c) {
  const why = c.state === "schedule" && c.listed ? c.listed : c.why;
  return word(c.state) + (why ? `: ${why}` : "");
}

export function stateCounts(states) {
  return Object.keys(WORDS).filter((k) => states && states[k] > 0).map((k) => {
    const w = WORDS[k];
    return `${states[k]} ${w[0].toLowerCase()}${w.slice(1)}`;
  }).join(", ");
}
