# The far area of a live path (launch-1.6)

A scheduled launch's far notice can be issued days after its near ones. For the Taiyuan launch of 11 Dec 2026 the
near notices were issued on 7 Dec and the stage-2 notice, in another state's FIR, on 9 Dec; for two days the line
through the near areas missed the far area by about 45 NM. `catalog.analog_far()` adds a far point from earlier
launches with the same near areas. This note is the back-test behind it.

## Method

- **Data:** the History list rebuilt offline with the repository's code from the published data of 10 Dec 2026
  (snapshot generated 2026-12-10T22:06Z), with the areas each path was drawn through recorded. The rebuilt list
  matched the published one (5,120 records).
- **Launches:** flown orbital launches whose path runs through two or more area points within 2,500 NM of the pad
  (the distance a live path reads): 426.
- **Test:** for each launch the farthest point's areas are removed, as if that notice had not been issued. The
  path is drawn on the rest two ways: as before (`catalog.infer_path()`), and with a leg from the last remaining
  point toward the far point `analog_far()` gives. The score is how far the removed point lies off each line
  (cross-track, NM).
- **Walk-forward:** a launch is matched only against launches flown before it.

## Result

Rule as shipped: an earlier launch from within 30 NM of the pad matches when it has an area point within 10 NM of
each remaining point and a farthest area farther out; the far point is the median of the last three matches' farthest
points; one match is enough.

| | Launches | Rule applies | Miss where it applies: rule (median / 75th / 90th) | Same launches, line as before | Closer / worse | Worse by 10 NM or more | All launches, miss of 25 NM or more: rule / before |
|---|---|---|---|---|---|---|---|
| All sites | 426 | 253 | 0.6 / 6.0 / 18.0 | 9.5 / 26.5 / 63.7 | 212 / 41 | 4 | 71 / 120 |
| Taiyuan | 56 | 36 | 6.1 / 24.0 / 31.2 | 35.5 / 64.5 / 72.7 | 28 / 8 | 0 | 17 / 29 |
| Jiuquan | 115 | 74 | 1.1 / 8.5 / 17.5 | 17.1 / 38.5 / 65.7 | 57 / 17 | 4 | 24 / 51 |
| Xichang | 119 | 97 | 0.5 / 1.4 / 9.5 | 8.4 / 9.6 / 18.0 | 86 / 11 | 0 | 5 / 8 |
| Wenchang | 44 | 21 | 0.2 / 1.0 / 1.7 | 11.6 / 13.2 / 18.9 | 20 / 1 | 0 | 4 / 4 |
| Other sites | 92 | 25 | 0.3 / 5.8 / 23.8 | 20.1 / 29.2 / 198.3 | 21 / 4 | 0 | 21 / 28 |

Over all 426 launches (the line as before where the rule does not apply) the median miss goes from 10.0 NM to 2.8,
the 75th percentile from 29.0 to 16.3 and the 90th from 65.6 to 38.7. Where the rule applies it brings 52 launches
under 25 NM and pushes 3 over. By period the rule is closer in each: 2012-2019 41 of 49, 2020-2022 32 of 44,
2023-2024 47 of 58, 2025-2026 92 of 102.

## What was tried and not kept

Each is compared with the rule as shipped on the launches where both apply.

- **A 30 NM match, three matches needed** (the first form of the rule): applies to 200, median miss 1.1 NM against
  9.5 for the line as before, worse by 10 NM or more in 14, pushed over 25 NM in 8. Thirty miles is 25 degrees of
  bearing at an area 70 NM from the pad and 5 degrees at 335 NM, so launches on different corridors were mixed. At
  10 NM with three needed: applies to 144, worse by 10 NM or more in 2. Launches with one or two matches score as
  well as those with three (median 0.5 and 1.0 NM against 0.5), so one is enough.
- **Same vehicle as well:** slightly closer where it applies (233 launches: median 0.4 NM against 0.5, 75th
  percentile 3.0 against 5.3; closer in 17, worse in 10) and it applies to 20 fewer. Over all 426 launches, 73 miss
  by 25 NM or more against 71. No gain overall.
- **Same orbit class as well:** closer in 8 and worse in 15 of 227; applies to 26 fewer.
- **A payload inclination within 1 degree as well:** closer in 33 and worse in 20 of 210, the same median; applies
  to 43 fewer, and the inclination is not known before launch.
- **Matching the nearest area only:** applies to 16 more, worse by 10 NM or more in 9 against 4. **The last area
  only:** applies to 16 more with the same count made worse; the difference from matching every point is 2 launches
  in the count that miss by 25 NM or more.
- **The matches' median turn or median bearing in place of their median point:** the same medians; worse by 10 NM or
  more in 8 and 6 against 4, and a longer tail at Jiuquan (90th percentile 25.9 and 27.8 NM against 17.5).
- **The last five matches, or all of them, in place of the last three:** the last five closer in 28 and worse in 39;
  all of them worse at Jiuquan (12 launches miss by 25 NM or more against 6). Recent practice counts for more.

## Limits

- 173 of 426 launches have no match and keep the line as before; the basis says so.
- The four launches made worse by 10 NM or more are from Jiuquan, where launches that share a first area go on to
  far areas at different distances.
- The Taiyuan launch of 11 Dec 2026 itself had no match: no earlier launch has areas within 10 NM of both of its
  near points. The rule would not have changed that path.
- The removed far point stands in for a notice not yet issued. Which notice is late in practice is not recorded.
