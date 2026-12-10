# Headings over a turning Earth (launch-1.8, 10 Dec 2026)

An inclination gives a heading in space: cos i = cos(lat) sin(az). A path on the map is drawn over the ground, which
turns east under the orbit, so the heading over the ground lies further from east than the heading in space: from
Taiyuan's stage-2 area (14.8 N), 97.5 degrees heads 187.8 in space and 191.3 over the ground. Before this change the
catalog drew the heading in space as a heading over the ground, and the onward track (`site_src/track.js`), which does
add the Earth's turn, read a drawn heading back as a lower inclination (94.1 degrees for that launch, not 97.5).

`catalog.branches()` now gives headings over the ground (`catalog.ground_heading()`, the inverse of track.js
`spaceHeading()`, for a circular orbit 400 km up). Every heading worked out from an inclination changes: the azimuth
from the pad, the heading a path runs on at after its areas, and the tests that compare an area's bearing with the
inclination (a straight line turning onto the orbit's heading, areas giving way). A live path's inclination reading
(`path.inc_est`) is handed to the onward track, which eases to it as it does to a payload inclination.

## How it was scored

The History list was rebuilt offline with the repo's code from the live data of 10 Dec 2026 (snapshot 22:06 UTC,
5,120 records), before and after the change, on the same inputs.

| Test | Before | After |
|---|---|---|
| History paths that run on at an inclination's heading: the inclination track.js reads back, error (deg, median / 75th / 90th) | 2.5 / 3.5 / 3.7 (161 paths) | 0.0 / 0.1 / 0.2 (159) |
| Near areas only, payload inclination known (420 launches): miss at the removed farthest area (NM, median / 75th / 90th) | 10.6 / 35.9 / 91.2 | 10.0 / 28.4 / 72.0 |
| ... misses of 25 NM or more / 50 NM or more | 136 / 89 | 116 / 66 |
| Near areas only, as a live path (no inclination; each area's corrected reading, leave-one-out; 426 launches) | 10.1 / 31.2 / 84.6 | 9.8 / 29.5 / 85.4 |
| ... misses of 25 NM or more / 50 NM or more | 129 / 77 | 123 / 69 |
| Azimuth from the pad against the bearing of the nearest area 50-600 NM out (435 launches within 20 deg), median deg | 3.42 | 3.00 (closer in 245) |

The near-only tests take each flown orbital launch with two or more area points within 2,500 NM, remove the farthest
point's areas and draw the path on the rest; the miss is the cross-track distance at the removed point.

## Limits

- Where a path turns at a near area onto the orbit's heading, the change is mixed: of 132 launches whose near-only
  miss changes, 70 come closer and 62 go farther, 44 of them by 10 NM or more. The gains are larger (median miss of
  the changed launches 55.5 NM before, 29.3 after). A stage falling short of orbit does not follow the orbit's heading
  over the ground; the farthest area, which a path runs on from, is usually the one nearest orbital speed.
- From the pad the heading over the ground fits the first area better at Jiuquan (126 of 174), Wenchang (19 of 24),
  Plesetsk (16 of 19) and Hainan commercial (18 of 18), and worse at Taiyuan (25 of 84) and Xichang (15 of 70), where
  launches turn soon after lift-off and neither heading is the one flown.
- 904 History paths change heading, by a median 2.3 degrees (90th 3.6). Paths through areas that bend keep their
  points; only the heading after the last one changes.
