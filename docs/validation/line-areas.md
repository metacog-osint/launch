# Several time-only areas on one line (launch-1.68)

Vega-C IRIDE 1 (Kourou, listed for 28 Dec 2026, 09:44 UTC) has no listed heading. Four areas open at its time lie 244 NM out on
49.9 degrees (G0471/26 SOOO, NAVAREA IV 2028/26) and 996 NM out on 43.9 (A2199/26 TTZP, NAVAREA IV 2028/26). An area tied by time
alone counted only near a bearing already expected, and there was none, so the path drawn was the last Vega C's, on 16.6 degrees.

## The rule

`catalog.line_areas()`. A launch with nothing to give it a first bearing (`catalog.no_bearing()`: no estimate, only the site's
usual corridor, or the north-going one of two branches because nothing chose between them) takes the bearing of its
time-only areas when two or more lie within 15 degrees of one bearing, at distances 100 NM or more apart, the farthest 500 NM or
more out. An area counts only from 50 to 2,500 NM, inside the pad's flown corridor, when its notice names no other
launch or vehicle and no other scheduled launch holds it by place or by name. The path's basis says so.

## On stored runs

`tools/backtest_paths.py`, on 27 stored runs from 29 Nov to 23 Dec 2026: the run that froze each scored path reading and four
more. 298 launch-runs, 76 with a flown inclination to measure by. The replay used launch-1.67's code and this rule.

| | Paths changed | End within 5 deg | Median end error |
|---|---|---|---|
| Before | | 47 of 76 (62%) | 3.4 |
| After | 11 of 298 | 51 of 76 (67%) | 3.4 |

| Launch | Runs | Before | After | End error before / after |
|---|---|---|---|---|
| Kinetica 1, Yellow Sea (flown 16 Dec, 54.98 deg) | 4 | 109.1 | 136.5 | 21.6 / 1.8 |
| Vega-C IRIDE 1, Kourou (not flown) | 7 | 16.6 | 49.9, then 44.3 | - |

The four gained are one launch. Kinetica 1's areas were A6472/26 ZSHA, 61 NM out, and P6290/26 RJJJ, 692 and 711 NM out, on 136 to 137
degrees.

## What was tried and left out

- **A line over a bearing borrowed from an earlier launch.** It moved two more launches, both wrongly: Starlink 15-19 and
  15-21, from Vandenberg, went from 155 degrees to 106, onto Starship Flight 16's areas 1,300 to 2,300 NM away, open at the
  same hour.
- **One of the areas must name the vehicle.** It kept IRIDE 1 and lost Kinetica 1, and stopped no wrong line.

An assumed branch gave way in no stored run. Starship Flight 16's areas of 18 Dec, as `tests/test_live_paths.py` holds them, show
it: from the assumed 72.5 degrees the path now starts on 113, and Flight 16 flew 112.4.

## Against past flights

`python tools/backtest_line.py LAUNCHES.json`, on the published `data/launches.json` of 23 Dec 2026: launches to orbit since 2020 whose own
areas set their path, read from their time and pad alone. 257 had an area open at their time and 115 held a line.

| Launches | n | Path | End within 5 deg | Median end error |
|---|---|---|---|---|
| All | 115 | the line | 74 | 2.8 |
| | | from launches flown before | 34 | 25.5 |
| Not bound for GTO or deep space | 84 | the line | 70 | 1.2 |
| | | from launches flown before | 34 | 13.2 |

These areas are the launches' own, nearly all Chinese, and no window held another launch's: the table says what a line is worth when it is
the launch's, not how often it is. The stored runs are the only test of that, and they hold two launches with a line.

## Open

IRIDE 1's flown inclination will say whether 44 to 50 degrees was right. A first drop area can lie well off the orbit's bearing
([named.md](named.md)), which is why the far area is asked for.
