# The ground track near the pad keeps to the pad's flown corridor (launch-1.55, 22 Dec 2026)

From the run of 18 Dec 2026 21:58 UTC, Starship Flight 16 (NET 20 Dec 21:00 UTC) had B5691/26 MMFR tied to it by
time and place. The notice is a Falcon 9 booster's area off Baja ("REENTRY OF ROCKET SPACEX 15-21 STAGE 1"),
1,121 NM from Starbase on 285.6 degrees. Launch-1.54 stopped the area from drawing Flight 16's path. The tie itself
stood.

## Why the tie was made

`live.place_test` turned the area down: "off the azimuths of the orbits flown from this site (GCAT)". Launches from
Starbase have flown 26.4 to 26.8 degrees, nine times, which gives launch azimuths of about 85 and 95 degrees. The
pad's two charted bands are 80-85 and 115-120 degrees. Then `live.on_track` tested the time-only rows against the
launch's ground track. The orbit came from Flight 16's farthest placed area, B5979/26 MMFR area 1 (151 NM on 114.9
degrees), which implies an orbit of about 32 to 35 degrees. That orbit's track crosses the Atlantic, Africa, the
Indian Ocean and the Pacific, and comes back over Baja about 90 minutes after NET, 22 degrees of longitude west of the
pad. It passed 122 NM from B5691, inside the window, so the row became "time and place". The ground-track rule was
written for an upper stage's disposal area far downrange. Here the track had come back round the earth to the pad's
own region.

## The rule

An area within 1,500 NM of the pad (`live.PLACE_NM`) that only the ground track ties must lie within 60 degrees
(`live.CORRIDOR_DEG`, the same width as `catalog.CORRIDOR_ASIDE_DEG`) of a bearing flown from the pad. Those bearings
are either branch of each inclination GCAT shows flown five or more times from the site (`live.flown_inclinations`),
plus the pad's charted bands. An area outside that keeps its time-only level and gains `track_aside`, the degrees off,
and its reason. A pad with neither inclinations nor bands keeps the old rule. A far area, beyond 1,500 NM, keeps it
too: the bearing from the pad says nothing of where a track lies thousands of miles out (NG-25's South Pacific areas
read 134.6 degrees against a 51.5-degree track).

A known return area off the corridor, such as a ship coming home on its last revolution, is not placed by this rule
unless it lies beyond 1,500 NM. No such notice has been seen in the stored runs.

## Replayed on stored runs

`live.match` was run with the code before and after on one stored run a day (the first after 12:00 UTC), 29 Nov to
21 Dec 2026, from the private archive's `state` lane, plus the run of 18 Dec 21:58 UTC. Each run's snapshot gave the
areas and the schedule, and this checkout's history files were used. That is 24 runs, 1,343 match rows, and 469
placed rows (time and place, or grouped).

| Change | Runs | Rows |
|---|---|---|
| Time and place became time | 4 (18 Dec 21:58, 19, 20 and 21 Dec) | 6, all Starship Flight 16's |
| Any other change | 0 | 0 |

The rows that changed are B5691/26 MMFR (285.6 degrees, 1,121 NM, 154 degrees off the nearest bearing flown) in each
of the four runs, and from 20 Dec navarea-xii-887-26, NGA's warning for the same booster area (284.5 degrees,
1,109 NM, 156 off). Flight 16 kept its own areas: B5979/26 MMFR areas 1 and 2, the Gulf drop zones.

No scored notice tie changed. Flight 16 flew in B5979's window, so its `notice_tie` reading holds either way.

One Flight 16 row that the rule does not reach stays placed: navarea-xii-897-26, 3,689 NM out on 285.6 degrees in the
Pacific, which the same track passes about 95 minutes after NET. Beyond 1,500 NM a pad's bearing is not tested,
so this rule does not set it aside. A later revision could test the track's time instead (most of a revolution).

## What it cannot show

The history files are today's, so a run's inclinations and bands can hold what was learnt after it. The stored
snapshots leave out each notice's text, so ties by name were not replayed. The rule uses a pad's flown inclinations,
not the bearings each launch actually flew (`catalog.pad_corridor`), because those are not available when
`collect` runs. With both branches of each inclination counted, the corridor is wider than the one flown: at Starbase
about 85 and 95 degrees, where launches flew about 96 to 112.
