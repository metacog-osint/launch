# A polar listing aimed at its programme's inclination (launch-1.74)

A scheduled launch listed by Launch Library 2 as sun-synchronous (SSO) or polar (PO) with no payload inclination was
aimed at 97.6 degrees, the typical sun-synchronous value (`programs.CLASS_INC`). Many constellations listed as polar fly
well away from that. OneWeb flies 86.5 to 87.9 degrees, and Qianfan flies about 89. OneWeb L21 (Vandenberg, 7 Dec 2026)
was drawn on a heading 9.6 degrees off the one it flew, against a limit of 5, and its basis already said that its closure
areas' line lay 11 degrees off the orbit assumed.

## The rule

`catalog.class_inc()`. For a launch listed in that class with no inclination of its own, Launch takes the last 3 to 5
launches of its programme that flew to between 80 and 105 degrees, from any site. When they agree within 2 degrees, the
path aims at the latest of their inclinations. Otherwise it keeps 97.6. The band leaves out a constellation's other
shells, such as Starlink's 53 and 70 degree shells. The path's basis names the programme and how many launches agreed.
The rule applies in History and on the Live tab (`build_index()` and `live_paths()`).

When the inclination a path turns onto is assumed (no payload inclination is known) and lies more than 5 degrees off the
line of the launch's own closure areas, the basis now adds that the heading beyond the areas is unclear.

## On the listed orbit class

`tools/backtest_class_inc.py`, on a copy of `data/launches.json` and the `ledger` release's `ll2-ledger.json` (read
24 Dec 2026). Each flown orbital launch with a GCAT inclination was joined to its LL2 listing by id, or else to the
listing within an hour of its launch time. The 209 launches that LL2 listed as SSO or PO, from 5 Jan 2024 to
11 Dec 2026, are the cases. Each was read with only the launches flown before it. A case is right when the inclination
aimed at is within 2 degrees of GCAT's.

| Rule | Right | Gained | Lost |
|---|---|---|---|
| 97.6 degrees alone (before) | 158 of 209 | | |
| Programme's last 3 to 5 in 80-105 degrees, any site (shipped) | 185 of 209 | 27 | 0 |
| The same with no band (all of a programme's launches count) | 169 of 209 | 11 | 0 |
| The same, launches from the same site only | 170 of 209 | 12 | 0 |

The 27 gained are Qianfan (12), Guowang (11), OneWeb (2) and NRO launches (2). OneWeb L21 itself is aimed at
86.51 degrees, its flown inclination. No Starlink launch was listed as SSO or PO in this period. An earlier count, which
picked its cases by flown inclination, lost 4 Starlink launches, and that loss does not arise on the listed class.

## On stored runs

`tools/backtest_paths.py`, on 27 stored runs from 29 Nov to 23 Dec 2026, replayed with launch-1.73's code and with this
rule. There were 298 launch-runs, 102 of them with a flown inclination to measure by.

| | Paths changed | End within 5 deg | Median end error |
|---|---|---|---|
| Before | | 69 of 102 (68%) | 3.4 |
| After | 31 of 298 | 74 of 102 (73%) | 2.3 |

| Launch | Runs | Before | After | End error before / after |
|---|---|---|---|---|
| OneWeb 21, Vandenberg (flown 7 Dec, 86.51 deg) | 5 | 177.4, then 191.9 | 177.4 | 12.7 / 1.7 (one run 11.0 / 1.1) |
| USSF-321, Vandenberg (flown 14 Dec) | 5 | 189.4 | 169.4, through its 4 areas on one line | not yet measured |
| SDA Tranche 1 Tracking and Transport Layer, Vandenberg | 5 | 189.4 | 170.8, aimed at 80.01 deg | not flown |
| Metop-SG B1, Kourou | 16 | 348.8 or 358.1 | 347.7 or 347.1, aimed at 98.71 deg | not flown |

The five gained are one launch, OneWeb 21. Before, USSF-321 took the path of an earlier Falcon 9 to 97.44 degrees, and
its four time-only areas (NAVAREA XII 873/26, B5396/26 and B5399/26, 72 to 363 NM out on 168 to 169 degrees) lay 20 to
21 degrees off that bearing, so none counted. With this rule its estimate before the areas lies within 15 degrees of
them, so all four count and the path runs through them. No measured path got worse.

What the replay cannot show is the same as in `line-areas.md`: the history files are today's, so a site's corridor and
the inclination calibration can hold what was learnt after the run.
