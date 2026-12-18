# Closures in missile test areas: back-test since 2022

Question: before how many of GCAT's missile test and suborbital flights did Launch hold a closure labelled "in a missile
test area", and how many labelled closures had no such flight?

`python tools/backtest_tests.py NMS_CLOSURES_JSON` (the site's `data/nms-closures.json`), run 18 Dec 2026. Period: 1 Jan
2022 to 18 Nov 2026, the last flight in `history/ledger.json`. Closures: every notice Launch holds with an area of its
own. Labelled as the live lane does it, by the centre of the area. Left out: 7 notices open more than 7 days, and 6 at
sites that also fly to orbit whose window held an orbital launch. A flight has a closure when one in its area is open
within 2 hours of its time, or on its UTC day when GCAT gives no sure time.

| flights (GCAT, no combat use) | all | from or into a listed area | with a labelled closure open |
|---|---|---|---|
| missile tests | 276 | 75 | **0** |
| suborbital rockets | 199 | 72 | 3 (all Wallops) |

**151 labelled closures; 146 had no GCAT missile or suborbital flight in their area while open.**

| source of the closure | labelled | no flight |
|---|---|---|
| archived FAA TFRs | 73 | 68 |
| Joey0609/notams (China) | 45 | 45 |
| charted notices | 31 | 31 |
| quoted on the forum | 1 | 1 |
| archived NGA warnings | 1 | 1 |

| area | flights | with a closure | closures | no flight |
|---|---|---|---|---|
| cn-taklamakan | 0 | 0 | 55 | 55 |
| us-wallops | 41 | 3 | 67 | 62 |
| ru-barents-sea | 5 | 0 | 8 | 8 |
| ru-nyonoksa | 2 | 0 | 7 | 7 |
| us-kodiak | 1 | 0 | 5 | 5 |
| ru-sary-shagan | 3 | 0 | 4 | 4 |
| ru-kura | 17 | 0 | 2 | 2 |
| ru-kapustin-yar, us-white-sands, pk-sonmiani | 27 | 0 | 3 | 3 |
| us-reagan-test-site | 23 | 0 | 0 | 0 |
| us-vandenberg | 20 | 0 | 0 | 0 |
| us-pmrf | 18 | 0 | 0 | 0 |
| in-itr | 11 | 0 | 0 | 0 |
| ru-plesetsk | 9 | 0 | 0 | 0 |
| the other eight listed areas | 9 | 0 | 0 | 0 |

## Closures with no listed launch (launch-1.41)
Should a closure with the label also stand as a closure with no listed launch? Every labelled notice held, with a window of
6 h or less and a launch site within 450 NM, against the launches to orbit from that site in its windows
(`python tools/backtest_unlisted_tests.py NMS_CLOSURES_JSON`, 18 Dec 2026):

| area | closures | a launch to orbit flew |
|---|---|---|
| Chinese ranges (Jilantai, Taklamakan) | 61 | 1 |
| other areas, fits the site in place (Chizha, Pankovo) | 2 | 1 |
| other areas, does not fit (Anheung, Chizha) | 5 | 0 |
| shared with an orbital site (Wallops, Vandenberg, Plesetsk) | 82 | 7 |

So a Chinese range's closure is left out, with the notices issued together with it. Elsewhere one is left out only where it does
not fit the site in place. One at a shared site stays. Sary-Shagan shows why the label alone is not enough: all 4 notices
held there were open while a launch to orbit flew from Baikonur.

Replayed every 12 hours from 25 Oct to 19 Dec 2026 on the stored NMS notices, with no launch listed: 78 notices in rows
before, 67 after, none new. No launch to orbit from any site flew in the windows of the 11 left out (27 Nov, 1, 7, 17 and
18 Dec).

## What this does and does not show
- **The 0 of 75 measures the record, not the label.** Before 16 Nov 2026 Launch holds notices collected for space launches.
  It has no closure at all in the Vandenberg, Kwajalein, Kauai or Odisha areas, so no flight there could have
  been matched. Russia announces most of its tests in navigational warnings that no source here keeps.
- **The closures with no flight are not false alarms.** The label says where a closure lies. GCAT lists no missile test
  into the Taklamakan area in the period, and only 2 since 2012: tests there are seldom made public, so 55 closures
  with no listed flight is what the record would show either way.
- So the label carries no hit rate, and the site and feed give none: they give the closure, and what GCAT lists as
  flown in the area.
- A rate can be measured from 19 Nov 2026 on, when the full NOTAM archive starts.
