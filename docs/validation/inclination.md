# One inclination reading per launch, and stage roles (launch-1.12, 10 Dec 2026)

Scored on the History list rebuilt offline from the live data of 10 Dec 2026 (5,120 records, launch-1.9 paths):
511 flown low-orbit launches (LEO, sun-synchronous or polar, space station) with a GCAT inclination and 875 area
points 50-2,500 NM from the pad. Every reading is leave-one-out: the launch's own samples are taken out of both
tables first.

## Each area's reading

`incbias.reading()`: an area nearer than 600 NM is corrected on past launches' area points at a like distance (0.75
to 1.33 times its own) on its bearing from the same site, where three or more lie within 5 degrees; else, as before,
on past launches' farthest areas.

| Mean absolute error, deg (median / 90th) | Before | After |
|---|---|---|
| All 875 area points | 2.62 (90th 6.40; over 3 deg: 158) | 2.44 (5.91; 145) |
| The farthest point of each launch (511) | 1.97 (5.70; 87) | 1.93 (5.37; 85) |
| Nearer points (364) | 3.54 (7.53; 71) | 3.15 (6.66; 60) |
| Points under 300 NM (173) | 4.83 (9.86; 51) | 4.07 (7.53; 36) |

Like with like was also tried for the farthest areas (2.05, worse) and as the same zone of the same vehicle (no
better than distance alone).

## One reading per launch

`incbias.combine()`: the corrected readings of the areas, weighted by distance squared over each reading's variance
(the spread of the past errors that corrected it, at least 0.5 deg, and the area's width as seen from the pad), with
a range of 1.25 times the tightest area's spread. Compared on the same launches with the farthest area's reading as
before:

| | Launches | Before (farthest area) | After (one reading) | Range held GCAT's inclination |
|---|---|---|---|---|
| All area points | 441 | MAE 1.06, over 3 deg 42 | MAE 0.97, over 3 deg 36 | 85% (median width 2.4 deg) |
| Farthest point left out (before the far notice) | 253 | MAE 1.71, over 3 deg 22 | MAE 1.21, over 3 deg 17 | 88% |

70 launches have no corrected reading on any area and get no combined reading. Weights by distance alone, distance
squared alone, or the plain median gave mean absolute errors within 0.1 degree of each other; the variance term
mostly trims the tail.

## Does the far area's distance say anything about altitude?

No usable relation. For upper-stage areas (700 NM or more out), grouped by site, vehicle and 10-degree corridor (8
groups of 6 to 14 launches), the rank correlation between the farthest area's distance and GCAT's mean height runs
from -0.54 to +0.90 with no common sign; within a group the far area moves by tens of miles while heights differ by
hundreds of kilometres.

## Stage roles

`stages.role()`: the distances at which a vehicle's past launches from a site, on the same corridor (farthest-area
bearing within 8 degrees), had their areas, grouped where a gap of more than 30 NM or 6% opens, and kept where at
least 30% of those launches (and two or more) had one. Counted outward: the farthest of two or more zones, 700 NM or
more out, "upper stage"; the nearest, under 700 NM, "first stage"; any other "fairing or middle stage". 46 site and
vehicle pairs have zones (65 corridors).

NotamForChina labels some of its charted areas by stage. Of the 7 areas labelled first, second or third stage that
get a role, 5 agree. The 2 that do not are both labelled first stage at the farther of two near zones of a two-stage
or three-stage vehicle whose launches on that corridor also close a nearer zone (LM-2C from Jiuquan, 298 and 515 NM;
LM-6 from Taiyuan, 445 and 532 NM); the rule calls them "fairing or middle stage". The labels are few, and which part
falls in each zone is not published for most launches, so a role is a likely one, said as such.
