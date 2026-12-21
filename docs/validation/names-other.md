# An area that names another launch (launch-1.51, 21 Dec 2026)

A notice's area is tied to a launch by time and place, by group, or by name. Nothing stopped an area whose text names
a different launch from being placed for the launch being matched, when it happened to lie on that launch's azimuth or
under its ground track.

## The case

Starship Flight 16 (Starbase, listed for 21:10Z 21 Dec 2026) was tied, time and place, to Mexico's B5691/26:
"DANGEROUS AREA FOR REENTRY OF ROCKET SPACEX 15-21 STAGE 1", off Baja California, 1,121 NM west of Starbase. The area
is the landing area for the first stage of Starlink Group 15-21 from Vandenberg, and its window that evening held both
listings. The ground-track rule placed it for Starship, 147 NM off a 26.5-degree track about 90 minutes after liftoff.

## The rule

`live.designators` gives the words a notice would use to name one launch alone: its mission designators
(`live.mission_words`, such as NROL136 or LE04) and, for a Starlink group, the group number after SPACEX, STARLINK or
GROUP ("SPACEX 15-21"). A bare number pair does not count. Where an area's text names another listed launch and not
the launch being matched, the row stays at time only, with the place basis "the notice names another listed launch
(...)", the vehicle's name does not tie it, and the ground track does not lift it (`live.names_other`, `on_track`).
An area naming both launches, or naming the launch by its mission, is unchanged.

## Back-test

`tools/backtest_names_other.py --release DIR` matches every stored FAA NMS notice (the release `ledger` copy of
`nms-closures.json`, 749 notices, 681 areas, read 21 Dec 2026) to the 921 launches Launch Library 2 lists as flown, as
though they were the schedule, with the guard and without it.

| | Without | With |
|---|---|---|
| Pairs tied by place or by name | 125 | 123 |
| Taken out | | 2 |
| Gained | | 0 |

Both pairs taken out were wrong: Tahiti's A1466/26 and A1508/26, "SPACE DEBRIS RETURN OF SPACEX NROL-136", five-day
areas still open after NROL-136 flew, had been placed for Long March 6A Yaogan 50-04 from Taiyuan on 27 Nov 2026. No
right tie was lost.

On the live listings of 21 Dec 2026, B5691/26 stays tied, time and place, to Starlink Group 15-21 (on the azimuth of a
70-degree orbit flown from Vandenberg, 336 NM) and is no longer tied to Starship Flight 16.

## What it does not cover

Only listed launches can be named: a notice naming a launch Launch does not list is read as before. The words matched
are the listing's own; a notice that names a launch some other way (a customer's name, a payload) is not caught.
