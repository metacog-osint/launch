# Coarse listings: no tie through a placeholder date (launch-1.69)

Launch Library 2 gives a listing known only to the week, the month, the quarter or the year a placeholder date, often
the last moment of its period (31 Dec 2026 00:00 UTC for a "Year" or "Month" listing in December). Before launch-1.69,
`live.match()` tested that placeholder against each notice's windows like a real time, so a notice whose window held
31 Dec 00:00 UTC could be rated "time" or, near the pad, "time and place", and `catalog.closures_holding()` kept every
stored closure of such a listing because its time could not rule one out.

**Rule from launch-1.69.** A listing whose precision is coarser than a day (`live.coarse()`: not a time, not "Day",
not a part of a day) takes no match row and keeps no stored closure unless the notice's text names its mission
(`live.named_in()`, kind "mission"). Listings known to the day, to a part of the day or to a time are unchanged.

**Measured on stored runs** (79 snapshots, 27 Nov to 23 Dec 2026, read before the change):

| | Before | After |
|---|---|---|
| Launch-area pairs tied through a placeholder | 66 | 0 |
| of them "time and place" | 8 | 0 |
| Listings with such a tie | 5 | 0 |
| Pairs whose notice named the listing's mission | 0 | 0 |

The 8 "time and place" pairs were on Globalstar 2-R Mission 2, USSF-31, Mir Demo Flight (P6410/26 RJJJ areas 1 and 2,
NET "Year": windows 27 to 31 Dec 00:00 to 04:00 UTC, about 125 degrees from Haiyang, the bearing of Smart Dragon 3's
path), Ariane 62 Metop-SG B1 and Vega-C IRIDE 1.

**Scores.** On 24 Dec 2026, 18 of the 63 frozen pre-launch readings in `data/predictions.json` were made on a listing
coarser than a day, and 4 of them carried a "time and place" notice tie (Ariane 62 Metop-SG B1, USSF-31, Mir Demo Flight,
Globalstar 2-R Mission 2). None has flown, so none is scored. A listed launch's readings are replaced at each build until
it flies, so theirs follow the new rule from the next build; no frozen reading of a flown launch changes.

Tests: `tests/test_launch.py` `test_coarse_listing_ties_nothing_through_its_placeholder` (the Mir case, synthetic
coordinates) and `tests/test_catalog.py` `test_coarse_listing_keeps_only_closures_naming_its_mission`.
