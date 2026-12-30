# What Launch says before a launch, and how it is scored

For each scheduled launch, Launch works out a few numbers from closure notices and past launches. For a closure near a
launch site with no listed launch it names the vehicle, where earlier launches point to one. This page lists each one: what goes in, what it is calibrated on, and the rule that calls it a hit or a miss. The rules were fixed on
14 Dec 2026, before the first score was computed. The code is `launch/predictions.py`; how each number is made in
full is in [method.md](method.md).

## The record and the scores

- `data/predictions.json` is the record. Every build writes down what it says of each scheduled launch. When the
  launch flies, its entry is frozen as it stood at the last run before liftoff, and no later run changes it. Each
  reading carries the time of that run (`predicted_at`), the first run that said the same (`since`) and the method
  version. Where Launch gave no figure, the record says so with [a plain word and the reason](#no-figure). Nothing is
  filled in after liftoff.
- `data/scores.json` is rebuilt from the record in every build. What flew comes from Launch Library 2 (liftoff time),
  GCAT (inclination) and the first catalogued element set (the orbit's plane, and the inclination until GCAT has one).
  No extra request is made for it.
- Verdicts: **hit**, **miss**, **open** (a number was given and what flew is not known yet) and **not scored**, where
  Launch gave no figure (`not made` in the file). Counts (`n`) hold the first three.
- Launches flown before the record began (14 Dec 2026) were read from stored copies of earlier runs, each written before the
  liftoff it is used for, and are marked `recovered`. From 29 Nov 2026 the copies are whole. For 20 to 27 Nov only the
  notices tied to a launch were kept, so those launches have that one row, and a launch of those days with no tied
  notice has no entry: this leaves the hit rate of the notice ties for those days looking better than it was.
- A launch no source listed before it flew is in the scores with `listed_before` false and nothing made, except the
  vehicle where Launch made a call from its closure.
- Closures with no listed launch are kept apart in both files (`closures`), from launch-1.19. Each has the notices, the
  windows still ahead and one reading, the [vehicle](#vehicle). It is frozen when the first window opens, as it stood
  at the last run before. Two verdicts are for them alone, and in no count of calls: **no launch**, where nothing
  Launch reads flew in a window by 7 days after the last one closed, and **duplicate**, where another closure read
  later is that launch's.

A hit rate means little from a few launches. `n` is beside every rate for that reason.

<a id="no-figure"></a>
## Where Launch gives no figure

The page gives one of six, with the reason where it is known (`launch/nocall.py`). None is a hit or a miss. In
the files the reading has `made` false, with `state` and `why`; a prediction's `states` counts them.

| Word | When | `state` |
| --- | --- | --- |
| No published NOTAMs or navigation warnings found for this launch yet | No notice for the launch was out when it was read. This is usual until a few days before liftoff, and not a fault. Once the launch has flown it reads "before it flew", and counts as No notice found. | `waiting` |
| Unknown | Nothing to go on: no closure tied to the launch, no earlier launch on the area, too few past launches. | `unknown` |
| Unclear | The evidence conflicts: earlier launches on the area flew different vehicles or payload series. | `unclear` |
| From the schedule | The listing names the vehicle, or the payload, so Launch makes no call of its own. | `schedule` |
| Doesn't apply | A suborbital flight, which has no orbit to read. | `does not apply` |
| Not predicted yet | The launch flew before Launch made that kind of call. | `not yet` |

Readings stored before 14 Dec 2026 are kept as they were written. Where one has no reason, its row in the scores has
only what the record shows: the listed vehicle, the kind of flight, the method version, or that no source listed the
launch. With none of those it reads Unknown and no more.

<a id="liftoff"></a>
## Expected liftoff

- **Inputs:** the opening of the closure window nearest the pad, and the times past launches from that site flew after
  their windows opened (`launch/timing.py`; median and quartiles, from 5 launches).
- **Calibration:** `history/timing.json`, by site, from the launches since 2012 with a notice and a time to the minute.
- **Hit:** liftoff inside the band from the lower to the upper quartile, its ends taken outward to the whole minute.
- **Reading it:** the band holds the middle half of past launches, so about half should hit. A rate far from 50%
  either way says the band is wrong. The error is liftoff less the median, in minutes.
- **No figure** where no notice is tied to the launch or the site's past launches give no usual time in such a window.
- **From the schedule** (23 Dec 2026): where the listing gives the time to the minute or second and was read 2 hours or
  less before it, the launch's card shows that time first, marked From the schedule, with Launch's own band beside it.
  Not where the listed time lies outside the closure's window. With 2 hours to go such a time was within 5 minutes in
  157 of 218 past launches; the band's median was, in 33 of 103 launches from Florida
  ([validation](../docs/validation/liftoff.md)). Further ahead the listing is no better than the band. The band, its frozen
  readings and the hit rule are unchanged, and a listed time is never scored as Launch's own.

<a id="notice-tie"></a>
## Notice tied to the launch

- **Inputs:** live closure notices (FAA NMS, NGA, FAA TFRs) and the launch's listed time and pad (`launch/live.py`).
- **The call:** a notice fits the launch by time and place, by group, or by name. An area that only shares the hours
  is shown as a coincidence and is not a call. From launch-1.21 (14 Dec 2026) the vehicle's name is enough where only one
  listed launch of that vehicle falls in the notice's windows ([validation](../docs/validation/named.md)); where the
  area lies then says nothing of the orbit. From launch-1.50 (21 Dec 2026) the orbits flown from a site that open
  an azimuth count launches within 1 degree of each other together, not in half-degree bins
  ([validation](../docs/validation/flown-near.md)): on stored notices, 12 ties gained, 10 right and 2 wrong, none lost.
  From launch-1.51 (21 Dec 2026) an area whose notice names another listed launch (its mission designator, or a
  Starlink group number after SPACEX) and not this one is not tied to this one by place or by the vehicle's name
  ([validation](../docs/validation/names-other.md)): on stored notices, 2 wrong ties taken out, none gained, no right one lost.
  From launch-1.66 (23 Dec 2026) neither is an area whose notice, or its twin (the same window over the same ground),
  names another vehicle ([validation](../docs/validation/names-vehicle.md)): 3 wrong ties taken out, no right one lost.
  From launch-1.52 (21 Dec 2026) a notice open for over a day and up to 7 days ties with the place where it opened
  at most 12 h before the listed time, as Russia's five-day notices opened 6.5 h before Rassvet-3 flew
  ([validation](../docs/validation/opening.md)): on stored notices, 3 ties gained, all Rassvet-3's own, none lost.
  From launch-1.55 (22 Dec 2026) an area within 1,500 NM of the pad that only the launch's ground track ties must lie
  within 60 degrees of a bearing flown from the pad: the track of a low orbit comes back near the pad after most of a
  revolution, and Starship Flight 16's had tied a Falcon 9 booster's area off Baja
  ([validation](../docs/validation/track-corridor.md)).
  From launch-1.69 (24 Dec 2026) a listing known only to the week, month, quarter or year ties no notice unless the
  notice names its mission: its date is a placeholder ([validation](../docs/validation/coarse-listings.md)): on 79
  stored runs, 66 placeholder ties taken out (8 by time and place), no notice named the mission, no scored reading changes.
  From launch-1.72 (24 Dec 2026) the ground track ties no area beyond 1,500 NM whose notice names no space activity or
  warns of an uncontrolled reentry ([validation](../docs/validation/far-text.md)): on 79 stored runs, 5 wrong areas taken
  out, no right one lost. And a notice that says the launch is from a known place ties to the one listed launch from
  there ([validation](../docs/validation/named-place.md)): 14 of Starship Flight 16's areas tied sooner, none wrong.
  From launch-1.76 (24 Dec 2026) a notice names the vehicle without its version, and names the launch by its flight number
  ("STARSHIP FLT-16"), which also rules out another flight of that vehicle ([validation](../docs/validation/flight-name.md)):
  on 79 stored runs, 13 of Flight 16's areas tied sooner, none wrong. A reentry area tied by name alone gives no window
  here and no expected liftoff, since it may be the return from an earlier day's attempt.
- **Hit:** liftoff inside a window of a tied notice. The error is the minutes outside the nearest one.
- **What it does not show:** a hit says the launch flew in the window, not that the notice was issued for it. A launch
  with no tie has no figure, and those are the launches to look into: a notice Launch missed, or none published.

<a id="inclination"></a>
## Inclination

- **Inputs:** the bearings from the pad to the areas on the launch's path, weighted by distance and spread.
- **Calibration:** each bearing is corrected by its error on past launches near that bearing and distance
  (`launch/incbias.py`, [validation](../docs/validation/inclination.md)).
- **Hit:** the flown inclination inside the range given, which held 85% of past launches left out one at a time.

<a id="node-time"></a>
## Orbit plane (node)

- **Inputs:** the expected liftoff band, the pad, the inclination, and the offset between the plane through the pad
  and the plane reached (`launch/nodetime.py`).
- **Calibration:** that offset measured on element sets of past launches, by site, vehicle family and corridor. With too
  few of one family, a site's families are pooled, but only those that agree, and only for a family with a sample in
  the pool ([validation](../docs/validation/node.md)).
- **A pad beyond the orbit's reach** (launch-1.20, 14 Dec 2026): an orbit at 142 degrees turns back at 38 degrees of
  latitude, short of Taiyuan, so the pad is in no such plane. The offset is measured from the plane that turns back on
  the pad's meridian instead. It serves the launch's own vehicle family alone, from 4 samples, and its range is at least
  5 minutes either side of the median ([validation](../docs/validation/node.md#pads-beyond-the-orbits-reach-launch-120-14-dec-2026)).
- **No figure** for a vehicle family with no usable offset, rather than another family's; and none without a window, since
  the liftoff time is what sets the plane. A notice that covers the launch's hours within 1,500 NM of its pad but is not
  tied to it is named in the reason, and the reading is Unclear.
- **Hit:** the flown orbit's node, carried back to liftoff, inside the band or within 5 minutes of it (the margin
  used to count satellites in the plane). The error is from the band's middle, in minutes of node (4 to a degree),
  and holds the whole chain: liftoff, inclination and offset. Local times of the node are mean solar time.

<a id="path"></a>
## Flight path

- **Inputs:** the areas on the launch's path in order of distance, then the orbit's heading; with no areas, an earlier
  launch's path or the listed orbit (`through_areas` says which).
- **With no closure area on it and no orbit listed that gives a heading** (launch-1.44, 19 Dec 2026): a path from flown
  history, marked `fallback` in the reading and in its row of the scores. First the path of the same vehicle's last
  launch from within 30 NM of the pad (`vehicle`); else the site's most-used charted corridor (`corridor`); else the
  bearing flown most from the pad (`site`); else, for a pad nothing has flown from, that of the nearest site the same
  country has flown from within 1,000 NM (`nearby`). Where the listing names an orbit other than a sun-synchronous one,
  earlier sun-synchronous flights are left out while any other is left. These are weak: in the
  [back-test](../docs/validation/flown-fallback.md) 27% ended within the 5 degrees, so expect most to miss. Read their
  rows apart from those with `through_areas`. With none of the four the launch has no path and says why (`path_why`).
- **Plausible ascents only** (launch-1.54, 22 Dec 2026): a live area more than 60 degrees from every bearing flown
  from the pad (three or more earlier launches read from their own areas), and not within 15 degrees of the launch's
  expected bearing, is set aside, and the row says so; a path
  from an inclination alone takes the branch flown from the pad to about that inclination rather than an assumed
  north-going one; and no path turns back on itself. Readings frozen before launch-1.54 stand as made. The
  [back-test](../docs/validation/plausible-paths.md) replays every scored launch on its stored run.
- **From launch-1.68** (24 Dec 2026) a launch with nothing to give it a bearing takes that of several areas open at its time
  that lie on one line from the pad ([validation](../docs/validation/line-areas.md)): on 27 stored runs, ends within
  5 degrees went from 47 to 51 of 76, all four of one launch, and none was lost.
- **From launch-1.90** (30 Dec 2026) a launch listed to an orbit other than a geostationary or deep-space one borrows no
  inclination from a launch that went to one, because that figure is the payload's final orbit's. The H3 listed for
  10 Jan 2027 had been drawn due east on Kirameki 3's 0.04 degrees; it now borrows IGS R-8's 97.3 and,
  with no areas of its own, the path of the H3 of 12 Jun 2026 to 97.69
  ([validation](../docs/validation/borrowed-inclination.md)).
- **Hit:** the path's heading at its end within 5 degrees of the heading over the ground that the flown inclination
  gives at that place, going the way the element set shows (north or south; before there is one, the nearer).
- **No heading to compare** (`no heading`, launch-1.90): where the path ends more than 1 degree beyond the highest latitude
  the flown orbit reaches, that orbit has no heading there, so the row is neither a hit nor a miss and is counted apart
  (`no_heading`). Until 30 Dec 2026 such a row was scored against 90 degrees, which no launch flew. Two rows change:
  Kosmos-2626 (63.78 degrees flown, path ended at 82.4 N) had counted as a miss and the Electron "LOX'd and Loaded"
  (40.0 degrees, 41.4 S) as a hit, so 18 of 26 became 17 of 24. The frozen readings stand as made.
- **What it does not show:** how far to one side the track lay, or where a stage fell.
- **On the map** (21 Dec 2026): a flown launch picked on the Live map or selected in History shows its
  path as read before liftoff, dashed, and the ground track of the orbit that flew, solid, with the heading and
  inclination errors from `data/scores.json` on its card (`site_src/flown.js`). The path row keeps the line as read
  (`line`: pad, heading, length and last turn; earlier turns are not in the record) and the launch what flew
  (`flown`: inclination, and from the first element set the plane at liftoff and the branch). With a plane the track
  is the element set's orbit placed at liftoff; without one, an orbit of the flown inclination drawn from the pad.
  Both are circular orbits with the Earth turning under them, the ascent not modelled. Where the plane lay 50 NM or
  more from the pad at liftoff, the card says how far and which way. Drawing them changes no score.

<a id="vehicle"></a>
## Vehicle

From launch-1.19 (14 Dec 2026), for a closure near a launch site in whose windows no schedule lists a launch from that
site. For a listed launch Launch showed the vehicle the schedule lists and made no call of its own until launch-1.61;
such a row reads From the schedule and keeps what was listed and what flew.

**A listed launch** (launch-1.61, 22 Dec 2026): a scheduled launch with a closure area tied to it gets a call of
Launch's own, which can differ from the listing's.
- **Inputs:** the launch's tied closure areas away from the pad, and the earlier launches from the site: those that
  used the same areas, else those whose areas within 1,500 NM of the pad lie at the same distances from it (each area
  of one within 10 NM of an area of the other).
- **The call:** made only when all of those earlier launches flew one vehicle. `inputs` says which rule it rested on
  (`repeat areas` or `drop distances`), `listed` what the schedule named and `agrees` whether the two are the same.
- **Calibration:** same areas, as below (86% and 97%). Drop distances: 81% (60 of 74) on past launches no earlier
  launch shared an area with, each read from the launches before it; the 10 NM was chosen on launches before 2023
  alone ([validation](../docs/validation/vehicle-call.md)). Both are rates of naming the vehicle that flew over all
  launches, most of which the schedule also listed rightly. They are not the chance that Launch is right when it
  differs from the listing; the rows' `agrees` lets that be counted as calls accumulate.
- **Hit:** the vehicle named flew. A call that agrees with the listing and one that differs are scored alike.
- **No figure:** where the earlier launches flew different vehicles or there is nothing to go on, the row reads From
  the schedule, as before.

- **Inputs:** the closure's areas more than 50 NM from the site's pad, and the areas of every earlier launch to orbit
  from within 30 NM of it (`launch/repeats.py`; the same test of two areas as the [payload series](#payload-series)).
  The launch's own pad is not known, so the site's stands in. The call names its inputs (`inputs`): nothing else
  enters it.
- **The call:** made only when every earlier launch on the area flew on the same vehicle.
- **Its probability** (`p`): how often such a call was right on past launches, each read from the launches before it
  alone: 86% after one earlier launch (100 of 116), 97% after two or more (133 of 137). Naming the vehicle the site
  had flown most was right for 33% of the same launches. Kept in `history/repeat_cal.json`; the back-test is in
  [repeat-areas.md](../docs/validation/repeat-areas.md). Confidence is low on one earlier launch, moderate on two or
  more.
- **Long windows:** from launch-1.23 (17 Dec 2026) a closure whose windows all run over 6 h, up to 24 h, is read too
  where its area fits the site's history in place, at sites with timing figures and at other sites with 10 or more
  launches to orbit since 2016 (Plesetsk among them). Its windows up to 24 h are the ones frozen and scored.
- **Frozen** when the closure's first window opens. If a schedule lists a launch before that, the closure leaves the
  list and its last call stands.
- **Hit:** the vehicle that flew inside a window, from within 100 NM of the site, is the one named. The launch's own row
  then shows the call. The Brier score is as for the payload series.
- **Unknown** where no earlier launch used the area or no area of the closure lies away from the pad. **Unclear** where
  the earlier launches flew on different vehicles, and, from launch-1.22 (15 Dec 2026), where the closure's areas do not
  all fit a launch from one site, so it names none ([method](method.md), closure with no listing).
- **No launch:** where nothing flew, the closure is counted apart (`no_launch`), not as a miss. The probability comes
  from launches that flew: it is of the vehicle if a launch flies, and says nothing of whether one will.
- **Estimate** (launch-1.56, 22 Dec 2026): a closure whose areas earlier launches used also freezes, with the vehicle
  call, the estimate's inclination (the median of those launches' and their range), its azimuth from the pad and the
  payload series call (`readings.inclination`, `azimuth`, `payload_series` of the entry in `closures`). They are kept
  as they stood when the first window opened, and scored by the rules [below](#closure-estimates). Far areas joined
  downrange are listed apart (`downrange`) and add no window.
- **Upper-stage disposal** (launch-1.57) is a class on the Live map only: it changes no tie, reading or score.

<a id="closure-estimates"></a>
## The estimate of a closure with no listed launch

The three figures frozen with the vehicle call since launch-1.56 are scored by the launch that flew in the closure's
window, the same one that scores its vehicle call. The rules were written on 23 Dec 2026, before any of the figures
was compared with what flew.
- **Inclination, hit:** the flown inclination lies in the range of the earlier launches' inclinations, or within 1
  degree of it. The range can be a single launch's, with no width of its own; 1 degree is the distance at which the
  notice tie counts two launches as flying the same orbit (launch-1.50). The error is the flown inclination less the
  estimate's median, in degrees.
- **Azimuth, hit:** the estimate's bearing from the pad is within 5 degrees of the heading over the ground that the
  flown inclination gives at the flown pad, going the way the first element set shows (north or south; before there is
  one, the nearer). This is the flight path's rule, taken at the pad in place of the path's end. The error is the flown
  heading less the estimate's, in degrees.
- **Payload series, hit:** the launch's own series is the one named, settled as for a
  [listed launch](#payload-series), with the call's probability and Brier score.
- **Counted apart, never a miss:** a closure nothing flew in (no launch), one whose launch another closure scores
  (duplicate), and, for the inclination and azimuth, one whose launch was suborbital (no orbit to compare). An azimuth is
  also counted apart (`no_heading`) when the flown orbit stays more than 1 degree short of the pad's latitude.
- **Kept apart:** `closure_estimates` in `data/scores.json` has each figure's counts with its n, and each closure its
  rows (`estimate`). They are in no count of the listed launches' inclination, path or payload series, which are made
  another way. The estimate rests on the areas earlier launches used and says nothing of whether a launch will come.

<a id="closure-calls"></a>
## The call on a closure with no listed launch

From launch-1.83 (25 Dec 2026), each closure with no listed launch also freezes three more readings when its first
window opens. They are kept in `data/predictions.json` and scored in `data/scores.json` (`calls` on each closure,
totals in `closure_calls`). The rules were written before any of them was compared with what flew.
- **Site:** the site the closure's areas fit, with its distance in nautical miles, or why no one site fits. It is
  recorded and not scored, because a closure is scored by a launch from its own site.
- **Expected liftoff:** the site's usual time in a window, counted from the first short window's opening, with the
  middle half of its past launches' times as the band, the day, and the number of launches behind it. A window over
  6 hours gives none: the site's timing says nothing of a window that long. **Hit:** the liftoff lies in the band,
  with the band's ends taken outward to the whole minute. A closure nothing flew in is counted apart.
- **No launch:** the chance that nothing flies from the site in any of the closure's windows. It is a base rate over
  closure notices near launch sites in the NMS ledger, 19 Oct to 24 Dec 2026 (`tools/backtest_long.py`, run 25 Dec
  2026): 135 of 185 notices with windows of 6 hours or less held no launch, and 13 of 16 with longer windows whose
  areas fit the site in place. The range is the Clopper-Pearson interval of that count. Confidence is low, because the
  rate is counted one notice at a time and says nothing of this closure's own areas. **Scored:** the Brier score of
  the chance given, against whether a launch flew from within 100 NM of the site in a window. It is a hit when the
  likelier side came true.

From launch-1.89 (29 Dec 2026) the Live card and the feed show the chance of no launch and the vehicle call as they stand
in this record (`launch/closurecalls.py`), and the Method tab shows the totals.

Every reading that gives a probability also carries its likelihood term (`likelihood`, the ICD 203 scale in
`doctrine/kit`), kept apart from its confidence. The inclination range of a listed launch and of a closure's estimate
carries the count of past launches it rests on (`launches`). Neither changes a reading or a hit rule.

<a id="lead-over-ll2"></a>
## Calls against Launch Library 2's listing

From launch-1.64 (23 Dec 2026), `data/scores.json` carries `lead_over_ll2` (`launch/ll2lead.py`): each scored vehicle
and payload series call Launch made, beside what Launch Library 2 listed when the reading was frozen and what flew.
It changes no reading, hit rule or count above.
- **Agree or differ:** a call agrees when it names what was listed (case, spaces and dashes aside). It differs when it
  names something else or nothing was listed (`listed_none`). Where they differ and what flew is known, the row reads
  Launch right, listing right or neither; else open.
- **Same as a note** (launch-1.91): Launch Library 2 also posts dated update notes. Where the listing names no payload
  series and a note posted before the reading was frozen does, the note stands for the listing (`noted`, with its time
  and whether it was hedged). A call that names the same series is counted apart as the same as a note, and does not
  differ.
- **Hours ahead:** for a call that flew, the first time Launch Library 2 carried what flew less the first run in which
  Launch made the call (`since`). Launch Library 2 carried it at its first listing where that already named it, else at
  the change-log event that changed the vehicle or the mission name to it, else, for the payload series, at an update
  note that named it, whichever came first (`ll2_basis`). `ll2_listed_at` gives the listing alone. Positive when
  Launch said it first; within 0.25 h either way, the same run. A right call Launch Library 2 never matched in the
  change log is "listing never", with no figure.
- **Shown with n:** every count is given with its n, 0 included, and never as a rate when n is 0.
- **Not compared:** the flight path. Launch Library 2 gives an orbit name, not a path.

**Correction, 30 Dec 2026 (launch-1.91).** From launch-1.64 to launch-1.90 the rule read only the listing's own fields:
its first listing, or the first change of its mission name after that. By that rule the page gave two payload series
calls, both "Launch right", with a median lead of +95.95 h (n = 1) and one "listing never". That lead was wrong.
Launch Library 2's update notes had named the Yaogan series as probable before Launch's first call in both cases:

| Launch | Launch Library 2's note | Launch's first call | Lead | The listing's own name |
|---|---|---|---|---|
| Long March 6A, 18 Dec 2026 | 14 Dec 07:36 UTC | 14 Dec 18:49 UTC | -11.23 h | 18 Dec 18:46 UTC |
| Long March 4B, 26 Dec 2026 | 17 Dec 19:06 UTC | 21 Dec 18:32 UTC | -95.44 h | 26 Dec, by 18:49 UTC |

By the rule above both calls are the same as a note, neither differs, and the median lead is -53.34 h (n = 2). The change
log also lacked the name the listing took after the second flight, because the schedule drops a launch once it has
flown; it now has it, with the names of five other launches that changed the same way (`changelog.after_flight()`). The
first rule was written before any figure was read. This one was written after its figures were seen, so it is a
correction and not a test. The old figures stay in `data/scores.json` (`lead_over_ll2.corrections`) and on the Method tab.
No frozen reading, hit rule or score changed.

<a id="payload-series"></a>
## Payload series

From launch-1.18 (14 Dec 2026). Launches flown before it read Not predicted yet.

- **Inputs:** the closure areas tied to the launch more than 50 NM from its pad, and the areas of every earlier launch
  from within 30 NM of that pad (`launch/repeats.py`). An area repeats an earlier one when every corner of each lies
  within 1 NM of a corner of the other. The call names its inputs (`inputs`).
- **The call:** made only when every earlier launch of the same vehicle on the area, its payload known, flew one
  series with a name of its own. A series is the family: Yaogan, not Yaogan-50. "Rideshare" or "Communications
  (other)" is a heading, not a series.
- **Its probability** (`p`): how often such a call was right on past launches, each read from the launches before it
  alone: 73% after one earlier launch (64 of 88), 87% after two or more (52 of 60). Kept in `history/repeat_cal.json`;
  the back-test and its limits are in [repeat-areas.md](../docs/validation/repeat-areas.md). Confidence is given apart:
  low on one earlier launch, moderate on two or more.
- **From public claims** (`launch/claimcall.py`, launch-1.32, 17 Dec 2026): only where the closure areas give no
  call. A reviewed file, `history/claims_live.json`, holds what people publicly said a scheduled launch would carry:
  the series, what the claim rested on, how firm it was, when it was posted, the kind of source and the link; no handle
  of a private person and no post text. A claim posted before lift-off names the series at the rate of claims resting
  on the same thing in forum thread titles ([claims.md](../docs/validation/claims.md)): **86%** for one reported by
  others (108 of 125, range 79 to 92%), **79%** for one worked out or guessed (31 of 39, range 64 to 91%), since
  launch-1.79 (25 Dec 2026, from 472 claims read for what they rested on, after 84% and 74% from launch-1.77 and
  90% and 72% before). An announced
  payload is the schedule's, and a claim that does not say what it rests on has no rate: neither makes a call. Claims
  naming different series make none (Unclear). Confidence is low, because the rates come from forum titles and other
  kinds of source have no record yet. The call names `public claims` in `inputs` and lists the claims, so its scores
  can be read apart. A claim never ties a notice to a launch.
- **Every claim on the card** (launch-1.49, 21 Dec 2026): each claim on file posted before lift-off is listed on its
  launch's card under Public claims, oldest first, whatever made the call (`claimcall.show`, the record's
  `public_claims`): the series, stated or guessed, what it rested on, the kind of source, when it was posted and its
  link where it has one, each marked unconfirmed. Announced and unsourced claims are listed too, and claims naming
  different series are all shown, with a line saying they differ. The list changes no call.
- **From the schedule** (launch-1.38, 18 Dec 2026): a launch with no call whose listing names what it carries reads
  From the schedule, with the listing's series (Starlink, Amazon Leo (Kuiper), Guowang (SatNet)) or, where it gives
  none, its payload's name (Metop-SG B1) in `listed`, in place of Unknown or No notice found. A listing that names no
  payload (Unknown Payload, a test flight, a military launch named by its mission such as USSF-xxx) is left as it was;
  a listing's own question mark is kept ("with a question mark in the listing"). A call made from the areas or from
  claims stands: the listing does not replace it (`repeats.attach_listed`).
- **From base rates** (launch-1.45, 21 Dec 2026; `launch/baserates.py`): where the areas, claims and listing give
  nothing, what the vehicle's earlier launches from the site carried, each counting exp(-age / 3 years), pulled toward
  the vehicle's rates from any site (weight 1) and leaving a share for a series new to the vehicle (weight 2). The two
  weights were fixed on launches before 2023 alone, and tested on the 1,069 since: where the top series was given 90%
  or more it flew 91% of the time (35 launches; plain shares said 99% and were right 69%), and every band of 30 or
  more launches was within 7 points. The call is made only where the top series has a name of its own and reaches
  the region's threshold: China coastal sites 60%, China inland 70%, Russian sites 50%. Those were set on launches
  before 2023, where such calls were right at least twice as often as wrong; since 2023 they were right 14 of 15, 4
  of 7 and 25 of 39 times, and the call quotes that record. US and other sites get no call: their listings mostly
  name the payload, and calls there before 2023 were wrong more often than right. Confidence is low. The call names
  `base rates` in `inputs`, so its scores can be read apart.
- **Near repeats** (launch-1.47, 21 Dec 2026; `launch/repeats.py` `near`, `launch/overlap.py`): where no earlier
  launch of the vehicle with a known payload used the same area, earlier launches whose area overlaps a live one by
  70% or more (intersection over union: the shared area over the area either covers) stand in, by the same rule: all
  flew one series with a name of its own. The 70% was the lowest share whose calls on launches before 2023 were right at
  least twice as often as wrong, counted against what base rates would have said there. None is made at China's
  coastal sites, where they added 1 right and 2 wrong since 2023 (chosen after seeing those launches). Elsewhere, since
  2023, such calls were right 22 of 31 times and, against base rates on the same launches, added 18 right calls and 7
  wrong. The call carries the rate of all such calls on past launches: **70%** (31 of 44). Confidence is low. The call names `near-repeat areas` in `inputs`, with the overlap (`iou`); the areas and the earlier
  launches are in `live.near`. Back-test: [near-repeat.md](../docs/validation/near-repeat.md).
- **Alternatives** (launch-1.45): every upcoming launch with an earlier known launch of its vehicle carries `ranked`,
  the top three series from base rates with their chances, and `other`, beside its call or its reason for none.
- **In the feed** (launch-1.48): every scheduled launch's feed item carries `measures.payload_call`, which is the call
  (`value`, `p`, `inputs`, `ranked`, `other`) or, where none is made, `state`, `why` and any `listed` payload.
  Before launch-1.48 it was left out where the launch had no sentence to show.
- **Orbit plane, not adopted** (21 Dec 2026): we tested whether the launches already in the plane a payload reached
  name its series. This was an upper bound, using each payload's own plane. Leaving out series the listings name,
  no region's calls before 2023 were right twice as often as wrong. China inland came closest: 9 right and 7 wrong,
  then 5 right and 8 wrong since 2023. No plane call is made. Back-test: [plane.md](../docs/validation/plane.md).
- **Hit:** the launch's own series is the one named. GCAT's payload settles it. Before GCAT lists the launch, Launch
  Library 2's payload does if it names a series, and the row stays open if it does not.
- **Brier score:** the square of `p` less 1 for a hit, or less 0 for a miss: 0 is perfect, 1 the worst. At 87% a hit
  scores 0.017 and a miss 0.757. The mean over all scored calls is given beside the hit rate, and the share that
  should hit is the mean of the probabilities given.
- **Unknown** where no closure area away from the pad is tied to the launch, no earlier launch used the area, or those
  that did flew no series with a name of its own. **Unclear** where they flew different series. **Doesn't apply** to a
  suborbital flight: calls are read from launches to orbit alone.
- **What it does not show:** the same area can serve another payload on the same corridor. A call does not say that the
  notice is for this launch.

<a id="stage-roles"></a>
## Stage roles of the areas

- **Inputs:** the distances at which the vehicle's past launches from the site had their areas (`launch/stages.py`).
- **Not scored:** no source Launch reads says where a stage fell, so the row stays open. The check against stage labels
  in charted notices is in [inclination.md](../docs/validation/inclination.md).

<a id="causes"></a>
## The cause of a miss

From 15 Dec 2026 every miss in `data/scores.json` carries a `cause` (`launch/misscause.py`). Each build
works it out again from the frozen reading and what flew. It changes no reading and no hit rule. The rules are tried in
a fixed order for each prediction, and the first that holds is the cause. The row keeps the values the rule compared
(`inputs`).

| Cause | Rule | For |
| --- | --- | --- |
| `site-moved` | The flown pad lies more than 100 NM from the pad the reading had. | liftoff, notice tie, inclination, plane, path |
| `notice-read-in-part` | A notice tied to the launch when it was read had its times read only in part, so a period of its schedule may have been lost (`notam.schedule_faults`; recorded on the reading from 15 Dec 2026 as `read_in_part`). | liftoff, notice tie, plane |
| `window-moved` | Liftoff lies outside every window of the notices tied to the launch when it was read: the launch or its closure moved after the reading. | liftoff, notice tie, plane |
| `listed-time` | The listing gave the time to the minute or second, the launch flew within a minute of it, and the band from the window did not hold it. | liftoff |
| `spread` | Liftoff outside the band by no more than the band is wide, or the flown inclination outside its range by no more than the range is wide. | liftoff, inclination |
| `liftoff-off` | The same launch's expected liftoff was a miss, and the plane follows the liftoff time. | plane |
| `past-flights` | The path was taken from past flights (`fallback`): no closure area lay on it and nothing listed gave a heading. | path |
| `inclination-off` | The same launch's inclination was a miss. | plane, path |
| `orbit-assumed` | No inclination was read, and the path's last leg follows one taken from the kind of orbit, which was not the one flown. | path |
| `against-odds` | A call given 90% or more named a vehicle or series that did not fly. | vehicle, payload series |
| `chance` | A call given under 90% named a vehicle or series that did not fly. | vehicle, payload series |
| `unexplained` | None of the rules above holds: the inputs were in hand and the figure was off. | all but the calls |

A row's `current` is true when the reading was made by the prediction's method as it stands: its version at or after
the prediction's `last_changed`. A prediction's `causes` counts its misses by cause, and the file's `causes` lists the
rules.

**A cause seen twice** on current misses of one prediction is listed in `repeats`, with id `miss:<prediction>:<cause>`
and the launches as fixtures. Launch publishes each one in `data/faults.json` (kind `repeat-miss`, `launch/faults.py`)
for the suite watchdog, to be looked into as its own piece of work. Its deadline is the listed time of the next
launch whose figure the cause could touch (for the vehicle, the next closure's opening), or the time of the run where
there is none. Three causes open no fault: `spread` and `chance` are the misses that the hit rule's own share and the
call's own probability allow for, and the hit rate and Brier score already weigh them; `past-flights` are the misses
its back-test says to expect. A miss made before its method
changed keeps its cause but counts toward no repeat, because the change was made for it. A repeat closes when the
method changes or the misses are no longer current.

**What it does not show:** a cause is the first rule that holds, not the whole story. `unexplained` means no rule
here found the cause; it does not mean there is none.

<a id="untied"></a>
## A launch with no notice tied: the review

From 17 Dec 2026 (`launch-1.24`) a launch that flew with no notice tied to it, and an orbital launch that no schedule
listed before it flew, is reviewed after liftoff (`launch/untied.py`). The review is made at each build from an hour
after liftoff to three days after it, then stands; it is kept in `data/predictions.json` (`reviews`) and its cause is
put on the launch's notice-tie row in `data/scores.json` (`cause`, with `review`, the time it was made). It is not a
reading: the frozen reading and its verdict, "not made", stay as they were.

It looks for a notice whose window held the liftoff (an hour early counting) and whose area fits the flight as flown:
within 30 NM of the pad, within 10 degrees of the launch azimuth of the flown inclination (and 1,500 NM), or under
that orbit's ground track. Before an inclination is known, the place test the live match uses, with every orbit flown
from the site twice or more (the live match asks five). A liftoff known only roughly is marked `time_coarse`. A notice whose window runs over seven days is no fit: one
standing for weeks lies on some orbit's line by chance. In order:

| Cause | Rule |
|---|---|
| `tie-read-late` | A notice that fits was kept, but Launch first read it after liftoff. |
| `tie-off-live` | A notice that fits was kept, but its text reads as something other than a launch. |
| `tie-listing-moved` | A notice that fits was kept, but the time listed at the last reading lay outside its windows. |
| `tie-window-long` | A notice that fits was kept, but its window runs over 24 h, the longest the tie rule takes. |
| `tie-place-rule` | A notice that fits was kept, but the place rule (the pad's charted bands, the orbits flown from it five times or more) did not take its area. |
| `tie-other` | A notice that fits was kept, and none of the rules above explains it. |
| `tie-rules-changed` | As `tie-other`, for a launch that flew before the record began: today's rules take the notice, the ones in force then did not. |
| `filter-dropped` | A notice that fits was read but left out by the NMS lane's filter, for the reason named. |
| `no-notice-found` | Nothing Launch reads fits. One may have been published where Launch does not read, or none was. |
| `listed-not-read` | A schedule Launch reads listed the launch before it flew, but no run froze a reading between that listing and liftoff. |
| `never-listed` | No schedule Launch reads listed the launch beforehand, so nothing could be tied. |

The review's `inputs` name up to five notices that fit, with the window, bearing, distance, why the place fits and the
rule that kept each from the tie, and say how many notices near the pad were in force at liftoff. A dropped notice can
be found only while it is in the lane's private list, about a day after it ends; a later review that finds less keeps
the earlier one, unless the review's rules (`untied.VERSION`) have changed since it was made; then every review is
made again at the next build. A prediction's `untied` counts its "not made" rows by cause. A cause seen on two current reviews is a
[repeat](#causes) like a miss cause; `no-notice-found` and `never-listed` open none, since neither names a rule of
Launch's to change, and `tie-rules-changed` none, since today's rules already take the notice. Every review
says `before_record` when the launch flew before the record began.

Launches flown between the schedule store's start (19 Nov 2026) and the record's (14 Dec 2026) with no notice tied in
the launch ledger and no stored copy of a run that read them were added to `history/predictions-recovered.json` by
`python tools/launch.py backfill-reviews STORE` (from `launch-1.31`): the notice tie alone, not made, with the listing
the store held at liftoff, rebuilt from its change history. They are reviewed like the rest, with today's rules and
the notices Launch kept (the NMS ledger from 19 Nov); NGA warnings of that time are not kept, so a notice only NGA
carried is not found.

A launch with no reading in the record (from `launch-1.29`) also says when the sources Launch reads first carried it
(`inputs.heard`): each schedule's first listing (`listings`, the earliest as `first_listed`), Launch's own row for a
closure with no listing when one was joined to it (`closure_row`, never counted as a listing), and the first public
report naming it (`first_report`, with `reports_before`, how many came before liftoff). Each has `lead_h`, hours
before liftoff, negative after. A listing before liftoff makes the cause `listed-not-read`: the gap is in Launch's own
runs (a run late or missed between the listing and liftoff), so two current reviews with it are a repeat.

When nothing fits (`no-notice-found`, or a launch with no reading and no notice found), `inputs.carriers` names where a notice
would have been published: the FIRs and NGA warning areas (NAVAREA, HYDROPAC and the like) that carried the notices
tied to earlier launches from the same pad, most launches first. Earlier launches on the flown inclination (within
5 deg) are used when there are three or more, else every launch from the pad (`same_orbit` false). For each FIR,
`read_near` counts the notices from it Launch read in force within 12 h of liftoff: some read and none fitting points to
no notice published, none read to a source gap. NGA areas and FAA TFRs are not counted (`null`): the run keeps only the
warnings in force now. `over` lists the countries under the record's expected path. FIR boundaries are not drawn,
since ICAO's are not free to reuse; a pad with no tied notices in History names no carrier.

`python tools/launch.py digest` counts the causes on the scored rows (misses and reviews) by cause, site, country
of the launch site and reading, with the repeats and the pre-launch watch flags (`launch/digest.py`). It adds nothing
to the record.

**What it does not show:** a fit by the flown orbit is found after the fact; it says a notice was there to tie, not
that the live rules could have told it apart before liftoff. `no-notice-found` cannot tell a source Launch does not read
from a launch with no notice at all; its `carriers` say where to look, not what was published.

## Scoring the report log (`data/reports.json`)

Each report carries a first-seen time for every Launch Library 2 id it names (`launch_hint.ll2_seen`, id to the time of
the run that first read the report with that id; the earliest stands through every union). An id with `null` is a tie
logged before per-id times were kept: it is on the report, but when it began is not known to that precision. The first
title and publication time are kept as `first_title` and `first_published_utc`; a changed title or time is kept in
`title` and `published_utc` beside them.

Rules for scoring from the log:
- Lead time is measured on the tie's own time (`ll2_seen` for that id), never on the report's `first_seen_utc`, which
  is when the report was first read with any tie.
- A tie with `null` is not scored for lead. It may be counted as a report that named the launch at some time.
- The lead is taken against the first closure notice, not the first listing. The news lane asks only for launches
  already listed, so a report cannot be older than a listing in that lane.
- Reports published before the log began (the log's first run for news) are left
  out.
- Records from research runs (`history/reports/`, `reports/2`) are never used in an accuracy rate; they can inform a
  review and nothing else. Forum titles (`retro`) carry no first-seen time and are never scored for lead.

## How the rates are rebuilt

From launch-1.81 (25 Dec 2026). The repeat-area rates (`history/repeat_cal.json`: the payload series and the vehicle
after one earlier launch or two and more, near repeats, drop distances) are rebuilt once a month by
`tools/launch.py rerate --write` (`launch/rerate.py`). A rebuild reads every launch flown so far, so a scored launch
counts once GCAT lists it. Each run appends to `history/rerate_log.json`: the rates before and after, which changed,
the stored rates scored on the calls they had not seen, the back-test, and the scored calls in `data/scores.json`.

- **The back-test:** over the two years before the read, each call is scored with its class's rate fixed at the start
  and with the rate rebuilt each month from the calls before it.
- **When a rebuild ships:** a rebuild ships unless rebuilding is clearly worse, which means that the call-by-call
  difference in Brier score has a 95% range wholly above zero. Otherwise the stored rates stay, and the log says why.
- **The scores:** Launch's scored calls are reported beside the back-test in each entry as a check. They do not
  decide a rebuild, because they hold too few calls with a probability (one payload call on 25 Dec 2026).
- Figures quoted on the page and in this file carry their date. The latest rates are in `history/repeat_cal.json` and
  the log ([rerate.md](../docs/validation/rerate.md)).

A change to the rule itself is not a rebuild. It is accepted as below.

## How a method change is accepted

1. It starts from a scored miss (a [repeat](#causes) above all), or from a gain measured on stored launches.
2. It is tried on stored copies only, each launch predicted from the others, before and after, on the same inputs.
3. It is kept when the error falls or the stated range holds its share better, and no site gets clearly worse.
4. The method version goes up. Frozen readings keep the version that made them, so old misses stay on the record.
5. The before and after numbers go in `docs/validation/`, with what the test cannot show.

A hit rule changes only for launches not yet flown, with the date and the reason written here.
