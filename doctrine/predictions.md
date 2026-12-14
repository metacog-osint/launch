# What Launch says before a launch, and how it is scored

For each scheduled launch, Launch works out a few numbers from closure notices and past launches. This page lists each
one: what goes in, what it is calibrated on, and the rule that calls it a hit or a miss. The rules were fixed on
14 Dec 2026, before the first score was computed. The code is `launch/predictions.py`; how each number is made in
full is in [method.md](method.md).

## The record and the scores

- `data/predictions.json` is the record. Every build writes down what it says of each scheduled launch. When the
  launch flies, its entry is frozen as it stood at the last run before liftoff, and no later run changes it. Each
  reading carries the time of that run (`predicted_at`), the first run that said the same (`since`) and the method
  version. Where Launch gave no number, the record says not made. Nothing is filled in after liftoff.
- `data/scores.json` is rebuilt from the record in every build. What flew comes from Launch Library 2 (liftoff time),
  GCAT (inclination) and the first catalogued element set (the orbit's plane, and the inclination until GCAT has one).
  No extra request is made for it.
- Verdicts: **hit**, **miss**, **open** (a number was given and what flew is not known yet) and **not made**. Counts
  (`n`) hold the first three.
- Launches flown before the record began (14 Dec 2026) were read from stored copies of earlier runs, each written before the
  liftoff it is used for, and are marked `recovered`. From 29 Nov 2026 the copies are whole. For 20 to 27 Nov only the
  notices tied to a launch were kept, so those launches have that one row, and a launch of those days with no tied
  notice has no entry: this leaves the hit rate of the notice ties for those days looking better than it was.
- A launch no source listed before it flew is in the scores with `listed_before` false and nothing made.

A hit rate means little from a few launches. `n` is beside every rate for that reason.

<a id="liftoff"></a>
## Expected liftoff

- **Inputs:** the opening of the closure window nearest the pad, and the times past launches from that site flew after
  their windows opened (`launch/timing.py`; median and quartiles, from 5 launches).
- **Calibration:** `history/timing.json`, by site, from the launches since 2012 with a notice and a time to the minute.
- **Hit:** liftoff inside the band from the lower to the upper quartile, its ends taken outward to the whole minute.
- **Reading it:** the band holds the middle half of past launches, so about half should hit. A rate far from 50%
  either way says the band is wrong. The error is liftoff less the median, in minutes.
- **Not made** where no notice is tied to the launch or the site has too few launches with a window.

<a id="notice-tie"></a>
## Notice tied to the launch

- **Inputs:** live closure notices (FAA NMS, NGA, FAA TFRs) and the launch's listed time and pad (`launch/live.py`).
- **The call:** a notice fits the launch by time and place, by group, or by name. An area that only shares the hours
  is shown as a coincidence and is not a call.
- **Hit:** liftoff inside a window of a tied notice. The error is the minutes outside the nearest one.
- **What it does not show:** a hit says the launch flew in the window, not that the notice was issued for it. A launch
  with no tie is not made, and those are the launches to look into: a notice Launch missed, or none published.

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
- **Not made** for a vehicle family with no usable offset, rather than another family's.
- **Hit:** the flown orbit's node, carried back to liftoff, inside the band or within 5 minutes of it (the margin
  used to count satellites in the plane). The error is from the band's middle, in minutes of node (4 to a degree),
  and holds the whole chain: liftoff, inclination and offset. Local times of the node are mean solar time.

<a id="path"></a>
## Flight path

- **Inputs:** the areas on the launch's path in order of distance, then the orbit's heading; with no areas, an earlier
  launch's path or the listed orbit (`through_areas` says which).
- **Hit:** the path's heading at its end within 5 degrees of the heading over the ground that the flown inclination
  gives at that place, going the way the element set shows (north or south; before there is one, the nearer).
- **What it does not show:** how far to one side the track lay, or where a stage fell.

<a id="vehicle"></a>
## Vehicle

Launch shows the vehicle the schedule lists and makes no call of its own, so the row reads not made. It keeps what
was listed and what flew.

<a id="payload-series"></a>
## Payload series

Launch shows the listing's payload. For an unknown payload it publishes no series, so the row reads not made and keeps
what flew.

<a id="stage-roles"></a>
## Stage roles of the areas

- **Inputs:** the distances at which the vehicle's past launches from the site had their areas (`launch/stages.py`).
- **Not scored:** no source Launch reads says where a stage fell, so the row stays open. The check against stage labels
  in charted notices is in [inclination.md](../docs/validation/inclination.md).

## How a method change is accepted

1. It starts from a scored miss, or from a gain measured on stored launches.
2. It is tried on stored copies only, each launch predicted from the others, before and after, on the same inputs.
3. It is kept when the error falls or the stated range holds its share better, and no site gets clearly worse.
4. The method version goes up. Frozen readings keep the version that made them, so old misses stay on the record.
5. The before and after numbers go in `docs/validation/`, with what the test cannot show.

A hit rule changes only for launches not yet flown, with the date and the reason written here.
