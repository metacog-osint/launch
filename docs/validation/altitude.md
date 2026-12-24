# The estimated set's altitude: the plane's neighbours (launch-1.73)

An estimated element set (`launch/estset.py`) needs a mean altitude. Up to launch-1.72 it took the median mean altitude
of past launches from the same site in the same inclination band, from GCAT's perigee and apogee. That is the
insertion orbit, and payloads raise theirs: at launch-1.15 the estimate was off by a median of 144 km on 12 first sets
and too low in 10 of them. From launch-1.73 it takes the median mean altitude of the active satellites already in the
plane a window points at (the plane row's neighbours, from Orbit's element sets) where at least 3 are there. A
launch often joins a shell its own series already flies in.

## Method

`tools/backtest_altitude.py SATS NODESETS`, run on 24 Dec 2026 with Orbit's `/data/sats.json` (CelesTrak GP active
group, read 24 Dec 2026 00:34 UTC, 16,977 objects) and Launch's `/data/node-sets.json` (30 first sets).

- **A:** each launch with a kept first catalogued set. The truth is that set's mean altitude.
- **B:** the 48 calibration launches in `history/node_cal.json` (each payload's active set carried back to liftoff).
  The truth is that payload's mean altitude now.
- The plane is the launch's own inclination and node at liftoff. The plane row an estimate is made from has errors of
  its own, so the plane is also moved by 15 minutes of node and 0.7 degree of inclination, about the size of the
  scored estimate's misses.
- Neighbours are counted the way `nodetime.neighbours` counts them: low-orbit objects within 1 degree of inclination
  and 5 minutes of node. A launch's own objects and anything launched after it are left out (by international
  designator).
- Only launches where the site-and-band basis makes an estimate and at least 3 neighbours are there are compared, and
  both bases are scored on the same launches. The error is the estimate less the truth.

## Results

Median absolute error, with the median signed error (bias) in brackets.

| Set | Node moved (min) | Inclination moved (deg) | Launches | Neighbours | Site and band |
|---|---|---|---|---|---|
| A | 0 | 0 | 7 | 48 km (-48) | 92 km (-92) |
| A | +15 | 0 | 7 | 76 km (-16) | 85 km (-85) |
| A | -15 | 0 | 7 | 37 km (-16) | 85 km (-85) |
| A | 0 | +0.7 | 9 | 66 km (+1) | 88 km (-88) |
| A | 0 | -0.7 | 5 | 64 km (-64) | 85 km (-85) |
| A | +15 | +0.7 | 9 | 76 km (+44) | 88 km (-88) |
| B | 0 | 0 | 22 | 51 km (-51) | 104 km (-104) |
| B | +15 | 0 | 18 | 67 km (-54) | 116 km (-116) |
| B | -15 | 0 | 19 | 57 km (-39) | 87 km (-87) |
| B | 0 | +0.7 | 22 | 50 km (-22) | 87 km (-87) |
| B | 0 | -0.7 | 20 | 53 km (-49) | 72 km (-72) |
| B | +15 | +0.7 | 20 | 50 km (+5) | 87 km (-87) |

The neighbours' median had the smaller error in all 12 cases. The site-and-band median was low in every case, by a
median of 72 to 116 km. The neighbours' bias ran from 64 km low to 44 km high.

## Limits

- The sets are small (5 to 9 launches in A, 18 to 22 in B), and A and B share launches.
- The neighbours are today's active satellites. Satellites that were in orbit on the launch day and have since
  decayed are missing, and the altitudes used are today's.
- The truth in B is the payload's altitude now. An estimate is scored against the first catalogued set, as in A.
- Where fewer than 3 neighbours are there, the site-and-band median is still used, and the input line says so.