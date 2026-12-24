# Notices for a flight GCAT gives a date and no time (launch-1.70)

GCAT gives 1,463 of the 5,104 launches in Launch's ledger a date and no time, 581 of them not fired in combat, almost all
missile and sounding-rocket flights. The window join (`catalog.joey_window_join()`) needs a time, so no notice could
reach any of them by its window. The case that showed it: P3777/19 and Q6435/19, open 03:00 to 04:00 UTC on 15 Nov 2019 over the
Laptev Sea, and the Nudol' flight from Plesetsk that day (`gcat:2019-S84`).

## The rule

`catalog.day_join()`. A notice quoted on a forum or held by Joey0609/notams that no timed launch joined goes to such a flight when:

- it has an area, is open 24 hours or less, and opens on the flight's UTC date;
- the flight's own state issued it;
- the pad lies within 5,000 NM of the area and, where GCAT gives the flight a range, within 1.25 times it;
- no other flight of that state could be the one: none that day, and no timed one in the window.

The join is marked `day_only`, and the page says that GCAT gives the day and not the time.

## Back-test

`python tools/backtest_day_join.py`, on the history files of 23 Dec 2026 (3,608 notices):

| Notice | Open (UTC) | Flight | Nearest area from the site | GCAT's range |
|---|---|---|---|---|
| P3777/19, Q6435/19 | 15 Nov 2019, 03:00 to 04:00 | 2019-S84, Nudol', Plesetsk | 1,594 NM | 1,620 NM |
| A0391/23 (ZBPE, ZLHW) | 25 Feb 2023, 13:45 to 11:21 the next day | 2023-S25, DF-27, Taiyuan | 149 NM | 1,134 NM |
| A0392/23 (ZLHW) | the same, a minute later | 2023-S25 | 340 NM | 1,134 NM |
| A0393/23 (ZWUQ) | 13:55 to 11:32 | 2023-S25 | 1,123 NM | 1,134 NM |

Five notices join two flights, and none joined anything before. On both flights the farthest area lies within 2 percent of the
range GCAT gives, which the rule does not ask for. No notice left another launch.

By chance: the same notices with their windows moved by 1 to 12 whole weeks either way join 11 times in 24 runs, 0.46 a
run and 4 at most, against 5 with the windows as published.

## What it does not show

Two flights are few. Nothing outside GCAT and the notices was read to confirm either tie: the date, the issuing state and the
range agree, and no notice names the flight.
