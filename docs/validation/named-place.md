# A notice that names the launch place (launch-1.72)

Cuba's notices for Starship Flight 16 read "DANGER ZONE NOTICE DUE TO SPACE LAUNCH FROM BOCA CHICA" and name no vehicle.
The first was issued on 8 Dec 2026. The area lies outside the azimuths charted for Starbase, so it stayed at "time" until
the FAA's own areas appeared on 19 Dec; the ground track then placed it for a pass 97 minutes after liftoff, which is not
why the area is closed.

## The rule

Where the place test fails, the area is tied, time and place, when its own text says the launch is from a known place
(`noticename.launch_place`: Boca Chica, SHAR or Satish Dhawan, Naro, French Guiana or Kourou), the launch's pad is within
30 NM of it, the listed time is known to the hour or better and lies in a window of 6 h or less, and no other listed
launch from there falls in any of the notice's windows. A notice that names another vehicle or launch is still ruled out
first. The row carries `named_place`.

Such an area gives the launch's orbit, from which far areas are placed, only where no other area does. Without that
limit the Cuban area moved Starship's reading from 26.5 to 27 degrees and three of its own debris response areas were lost.

## Back-test

`tools/backtest_far_text.py`, on stored copies read 24 Dec 2026.

- **Stored runs** (79, 27 Nov to 23 Dec 2026): 14 areas tied sooner, from 15 Dec, all Flight 16's own by their texts or as
  NGA's warnings for the same areas; none wrong, none lost. Two are the Cuban notices; the other 12 follow from the
  direction they give.
- **Flown launches** (FAA NMS notices): the five Cuban areas tie by their words, and no pair is gained or lost.
- **Forum notices since 2012** that name one of these places (77): 25 with a window of 6 h or less held exactly one
  launch from there. In 20 the text names the vehicle, and it is the one that flew in all 20; 5 name none. 14 held no
  launch, and 38 have only longer windows and are not read.

## The drawn path

The Cuban ring joins several boxes, so its middle could have pulled the path sideways. Ten stored runs of 15 to 21 Dec 2026
were replayed through `catalog.live_paths()` with the rule off and on. The path goes through the same points in all ten:
the Cuban areas were already on it, as areas open at the launch's time within 15 degrees of its expected bearing, at 107 to
108 degrees between neighbours at 111 and 105. No other launch's path changed.

In 4 of the 10, 15 to 18 Dec, the heading at the path's end changes, because the farthest area now has a corrected
inclination reading. The flown heading there was 120.7 degrees: the path's was 112.0 (three runs) and 116.0, and is
118.0 (one run) and 116.7.

## Limits

One launch gains by it so far. Only places found in stored notices are read; a notice that names only a country is not.
