# Plausible ascents only (launch-1.54, 22 Dec 2026)

In the runs from 18 Dec 2026 21:56 UTC to 19 Dec 15:46 UTC, Starship Flight 16's live path ran west from Starbase on
285.6 degrees to B5691/26 MMFR, 1,121 NM out off Baja, and its onward track turned north over Utah and back east across
the United States to the Atlantic. Every launch from the pad had flown 96-100 degrees, and Flight 16 flew about 112.
Replayed on the stored run of 18 Dec 21:58 UTC with the code of the time, the chain was:

1. Flight 16 had no payload inclination, so it borrowed 30.5 degrees from the Starships of 28 Sep and 13 Nov 2026,
   whose own paths were that inclination's north-going branch, 72.5 degrees, "assumed (no closure history to choose
   by)". Its estimate before any live area was the same 72.5.
2. Its ascent areas matched by time alone (104-116 degrees) were 32-43 degrees off that bearing, more than the 15
   allowed, so none counted.
3. Two areas matched by time and place: B5979/26 MMFR area 1 (114.9 degrees, 151 NM) and B5691/26 MMFR (285.6
   degrees, 1,121 NM), a Falcon 9 booster's area ("REENTRY OF ROCKET SPACEX 15-21 STAGE 1"). Each was a group of one,
   and `ascent.select()` breaks that tie by distance, so the farther drew the path.
4. The live path carried B5691's inclination reading, 32.4 degrees, and `site_src/track.js` eased the onward track
   from the heading's own retrograde inclination to it, which turned the line back.

The rules that now stop it are in [method.md](../../doctrine/method.md) (launch-1.54): the pad's flown corridor, the
branch flown from the pad to about that inclination, and no turning back, on the path and on the onward track.

## Scheduled launches, replayed on their stored runs

`python tools/backtest_paths.py run STATE ...` on 26 stored runs (the private archive's `state` lane: each run's
snapshot and launch ledger), once with the code before and once after, then `compare` against the published copy of
`data/launches.json` and `data/scores.json` of 22 Dec 2026 04:12 UTC. The runs are the one that froze each scored path
reading (21 launches, 29 Nov to 21 Dec), plus Flight 16's runs of 16 to 21 Dec. 283 launch-runs in all.

| | Paths changed | End within 5 deg (of 74 measured) | Median end error |
|---|---|---|---|
| Before | | 41 (55%) | 3.4 |
| After | 8 of 283 | 41 (55%) | 3.4 |

The 8 that changed, all Starship Flight 16:

| Run | Launch | Before: first bearing, end heading | After | First-bearing error before / after |
|---|---|---|---|---|
| 16 Dec 02:47, 17 Dec 05:57, 18 Dec 16:48 | Starship Flight 16 | 72.5, 72.5 | 108.9, 112-116 | 39.9 / 3.5 |
| 18 Dec 21:58, 19 Dec 10:48, 19 Dec 12:02 | Starship Flight 16 | 285.6, 285.6 | 112.4, 116 | 173.2 / 0.0 |
| 21 Dec 18:34, 21 Dec 20:51 | Starship Flight 16 | 112.4, 114.8-116.7 | 112.4, 116.4-116.7 | 0.0 / 0.0 |

Flight 16's first-bearing error is against its flown path (112.4 degrees); GCAT does not list it yet, so it has no end
error. No scored launch's path changed, so no frozen verdict would have been different. The corridor set aside two
areas in these runs, both Flight 16's: B5691/26 MMFR (169 degrees off the bearings flown) and, in one run,
navarea-xii-887-26 (168 degrees off).

## The branch of an inclination

A path from an inclination alone takes one of the two headings the inclination allows from the pad. Where the pad's
charted corridors and the site's usual direction give no answer, it was taken north-going, "assumed". Now it is the
branch launches from the pad to within 5 degrees of that inclination flew (`catalog.flown_branch()`), when there are
any. `python tools/backtest_paths.py branches LAUNCHES.json`, leave-one-out on the same copy: every flown launch whose
own closure areas set its path, with two headings at least 30 degrees apart, read from its inclination alone and
scored on which branch its own first bearing lies nearer.

| Launches | n | Right branch before | Right branch after | Flown branch found, and right |
|---|---|---|---|---|
| Where the branch was assumed | 9 | 2 (22%) | 5 (56%) | 4 of 4 |
| Where choose() decided | 459 | 459 | 459 (unchanged) | 422 of 424 |

The three it put right are Electron launches from Mahia (gcat:2023-041, 2023-F08, 2023-196: flown 107-130 degrees,
assumed north-east). A pad's corridor alone, without an inclination near the launch's, was tried and dropped: Cape
Canaveral's SLC-40 had four launches read from their own areas, at 87-151 degrees, and that took Cygnus NG-25
(51.66 degrees, flown at 46) south-east. A 2-degree match found too few launches; 3 and 5 gave the same results.

On the History tab (the run of 21 Dec 20:51 UTC, `run --every`) 118 of 2,321 paths change, all of them paths from an
inclination alone whose branch was assumed: 111 at Cape Canaveral and Kennedy (mostly 43 degrees, now south-east,
125.6, as Starlink flights to 43 degrees fly), 4 Electron launches from Mahia, an Epsilon from Uchinoura (now south),
and the two Starships of 28 Sep and 13 Nov 2026 (now 107.5). Every one that can be scored stays within 5 degrees at
its end; the end rule does not tell the branches apart, so these rest on the leave-one-out table.

## Choices the numbers settled

- **A notice's word "reentry" sets nothing aside.** Tried first: it set aside B5979/26 MMFR, Flight 16's own drop zones
  151 and 518 NM out on its ascent line, which Mexico's notices call "DANGEROUS AREA FOR REENTRY OF ROCKET LAUNCH".
- **The farthest point keeps the direction**, as before, where the nearest and farthest lie on opposite sides of the
  pad. Dropping the farthest instead turned the 2022 Yellow Sea sea launch (gcat:2022-167, flown south) north-east and
  a Jiuquan launch of 2025 (gcat:2025-284) west.
- **60 degrees around the bearings flown.** 20 was tried first. It set aside CHORUS's own area at Cape Canaveral
  (46 degrees, 42 off the four launches SLC-40 had read from their own areas, 88-152 degrees): the path then fell back
  to an earlier launch's and its end came nearer by chance (6.2 to 1.6 degrees off). It also set aside four Vandenberg
  rows 21-41 degrees off that were coincidences already. At 60 only Flight 16's stray areas go. An area within 15
  degrees of the launch's expected bearing is never set aside (Cygnus NG-25's areas lay on the station's heading).

## What it cannot show

- The history files are today's, so a pad's corridor and an earlier launch's path can hold launches read after the run.
- 21 scored launches and 9 assumed branches are few. The corridor sets nothing aside at a pad with fewer than three
  launches read from their own areas, and a new corridor from a pad is not drawn through its areas until a launch on
  it has flown.
- B5691/26 MMFR matched Flight 16 by time and place although it belonged to a Falcon 9 from Vandenberg. The place test
  that let it through (`live.place_test`) is unchanged; the corridor now stops it from setting a path.
