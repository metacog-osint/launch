# A far area whose words are not a launch's (launch-1.72)

An area far from the pad is tied to a launch when the launch's ground track passes it while its window is open
(`live.on_track`). Nothing asked what the notice says. Test ranges and restricted areas on another continent were tied
when a track happened to pass.

## The rule

Beyond 1,500 NM from the pad (`live.PLACE_NM`), the ground track does not place an area whose NOTAM

- names no space activity: no space, rocket, launch, stage, satellite, orbit, reentry, splashdown, debris or missile, and
  no vehicle; or
- warns of a reentry nobody controls (it points to the EU's space surveillance service, or says "uncontrolled").

`noticename.not_downrange` reads the notice's own text, or its twin's where its own names nothing. NGA warnings and FAA
flight restrictions state their hazard or class and are not asked. The same test keeps such an area out of a closure
with no listed launch (`unlistedpath.downrange`). The area stays at "time", and its basis says why.

Nearer than 1,500 NM the words are not asked: China's and Russia's notices for their own drop zones say only "temporary
danger area" (Q2996/26 ULLL, 946 NM from Plesetsk, was Rassvet-3's).

## Back-test

`tools/backtest_far_text.py`, on stored copies read 24 Dec 2026. Every pair that moved was read by hand.

| Set | Placed by the track beyond 1,500 NM | Taken out, wrong | Taken out, right |
|---|---|---|---|
| FAA NMS notices (741 areas) against the 40 launches flown since the first | 45 | 4 | 0 |
| 79 stored runs, 27 Nov to 23 Dec 2026, as each was listed | | 5 areas, in 30 runs | 0 |
| Joey0609 notices, Dec 2020 on, against GCAT's launches | 52 | 0 | 0 |

| Notice | What it is | Had been tied to |
|---|---|---|
| C1096/26 EPWW | Poland, a warning of uncontrolled reentry | Ariane 64, LE-04 |
| C8534/26, C8230/26 UATT | western Kazakhstan, a restricted area | Long March 12 |
| W1710/26 ZWUQ | western China, a restriction area | Falcon 9, USSF-491 |
| E5903/26 RKRR | Korea, a restricted area | Ariane 62, Metop-SG B1 |
| A2461/26 VECF | India, off the Odisha test range | Electron, LOXSAT 1 |

Two test areas off Sinop (A5857/26 and A5881/26 LTAA) also leave a closure row near the Cape that had taken them as
debris areas, in 6 runs. No area taken out joined another launch or row.

## Limits

The notices of about five weeks, and one collection chosen partly for its launch words. A state that files a drop zone
beyond 1,500 NM without saying what it is for would be left at "time"; none was found.
