# A several-day notice that opens for the launch (launch-1.52, 21 Dec 2026)

A window of up to 6 h ties a launch by time; a window up to 24 h only with the place. A notice open for longer counted
only where it named the launch's mission. Russian notices for Plesetsk often open at the launch and stay open for the
backup days, so they were never tied.

## The case

Soyuz 2.1b with Rassvet-3 flew from Plesetsk at 03:30Z 3 Dec 2026. Russia's Q2994/26 ("AIRSPACE CLSD", 197 NM) and
Q2996/26 ("TEMPO DANGER AREA ACT", 415 and 946 NM), both 21:00Z 2 Dec to 20:59Z 7 Dec, bear 15 to 17 degrees from
the pad, the heading of the orbit flown, and were held about 16 h before liftoff. Their windows run five days.

## The rule

`live.opening_match`: a window over 24 h and up to 7 days (`live.NAMED_MAX_DAYS`) that opened at most 12 h
(`live.OPENING_H`) before NET, or up to 1 h after it, counts by the long-window rule: the place must fit near the pad,
or a far area lie under the launch's own ground track, else the row is dropped. The place basis says how long the
window runs and how long before NET it opened. A listing known only to the day does not use it.

## Back-test

`tools/backtest_opening.py --release DIR --hours 6 12 24` matches every stored FAA NMS notice (the release `ledger`
copy of `nms-closures.json`, 749 notices, 681 areas, read 21 Dec 2026) to the 921 launches Launch Library 2 lists as
flown, as though they were the schedule, with the rule off and at each setting.

| `OPENING_H` | Placed pairs | Gained | Lost |
|---|---|---|---|
| off | 120 | | |
| 6 h | 120 | 0 | 0 |
| 12 h | 123 | 3 | 0 |
| 24 h | 123 | 3 | 0 |

The three gained at 12 h and 24 h are Rassvet-3's own (Q2994/26, and both areas of Q2996/26), on the heading of its
orbit; GCAT has no orbit for it yet, so they are read by their bearing. Nothing else was gained. 12 h is the shorter
setting that holds the case.

## What it does not show

The sample is one launch: 298 stored notices run over a day, and only these opened within 12 h before a flown launch
from a pad whose place fits. The back-test uses the flown time; the listing read before liftoff may have differed.
