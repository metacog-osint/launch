# Back-test of closure joins and vehicle and payload precedent (backtest-1.2)

Made by `tools/backtest.py` from stored copies only (no request). Re-run:

```
python tools/backtest.py --launches <data>/launches.json --release <release ledger folder>
```

Inputs: `launches.json` generated 2026-12-09T02:46:16Z; `launch-ledger.json` generated 2026-12-09T02:46:16Z; `ll2-ledger.json` generated 2026-12-09T02:46:30Z; `nms-closures.json` generated 2026-12-09T02:46:16Z; `joey.json` generated 8c4b7c8d97

Measured counts unless a line says otherwise. A rate is k/n (per cent).

## A1. Live joins recorded on a scheduled launch, against what flew

62 closures recorded on a scheduled launch in the launch ledger (live matcher, levels time and place or grouped), checked against the LL2 ledger as of 2026-12-09T02:46:30Z. Every window the ledger keeps for a closure counts (a notice's reserve days, and the windows a slipping launch matched); 'held' says whether the launch flew in the window first recorded or a later one.

| outcome | closures |
|---|---|
| flew in window | 54 |
| pending | 6 |
| flew outside window | 2 |

| held | closures |
|---|---|
| first | 46 |
| later | 8 |

| source | n | flew in window | flew outside | not flown | nearer flown launch |
|---|---|---|---|---|---|
| faa-nms | 40 | 32 | 2 | 6 | 1 |
| cordon-navwarn | 18 | 18 | 0 | 0 | 0 |
| faa-tfr | 4 | 4 | 0 | 0 | 0 |

| region | n | flew in window | median lead from first record (h) | median lead from issue (h) |
|---|---|---|---|---|
| US | 31 | 31 | 111.8 | 98.5 |
| China inland | 13 | 11 | 125.6 | 126.5 |
| China sea | 9 | 9 | 84.6 | 157.0 |
| unknown | 6 | 0 | None | None |
| China coastal | 2 | 2 | 36.5 | 104.2 |
| other | 1 | 1 | 45.5 | 46.0 |

Closures not confirmed by a launch inside their window, or with a nearer flown launch:

| area | launch (LL2) | window | outcome | nearer flown launch |
|---|---|---|---|---|
| A5992/26 ZPKM | Long March 6C | 4 satellites | 11-21T03:46 to 11-21T04:15 | flew outside window |  |
| A5993/26 ZPKM | Long March 6C | 4 satellites | 11-21T03:47 to 11-21T04:19 | flew outside window |  |
| A6358/26 ZLHW | 269aaac7-1875-4fd8-88df-dadfdea16c50 | 12-09T23:19 to 12-09T23:41 | pending |  |
| A6359/26 ZLHW | 269aaac7-1875-4fd8-88df-dadfdea16c50 | 12-09T23:20 to 12-09T23:45 | pending |  |
| P6153/26 RJJJ | 269aaac7-1875-4fd8-88df-dadfdea16c50 | 12-09T23:21 to 12-09T23:48 | pending |  |
| A6387/26 ZXXX | 4fa7ff46-0475-41a1-ab4b-3eeea7386f54 | 12-11T03:03 to 12-11T03:31 | pending |  |
| A6388/26 ZHWH | 4fa7ff46-0475-41a1-ab4b-3eeea7386f54 | 12-11T03:04 to 12-11T03:36 | pending |  |
| B6480/26 RPHI | 5ce59e3a-c343-430f-ae4e-e608ba536754 | 12-14T07:18 to 12-14T07:48 | pending |  |
| A1517/26 NTTT | Falcon 9 Block 5 | Cygnus CRS-2 NG-25 (S.S. James “Jim” A. Lovell) | 11-29T16:46 to 12-05T15:16 | flew in window | Falcon 9 Block 5 | USSF-380 |

## A2. NMS closure ledger replayed through the live matcher

359 NMS notices (latest version of each, cancellations left out) give 351 areas, 232 not marked off-live, 2026-10-19 to 2027-01-21. Each of the 43 launches the LL2 ledger shows flown in that span is matched at its real launch time (the schedule assumed right).

- Flown launches with at least one time-and-place NMS area: 16/43 (37%).
- Areas placed on exactly one flown launch: 58/232 (25%); on several: 3; on none: 171 (non-launch notices, launches not in LL2, or misses).
- Areas whose window runs over 6 h (multi-day notices): 45, of which placed: 2.
- Areas whose text names a flown launch's vehicle or mission (live.named_in), an independent label: 30; placed on that launch: 17/30 (57%).

Named but not placed:

| area | launch | named by |
|---|---|---|
| A1508/26 NTTT | Falcon 9 Block 5 | NROL-136 | mission |
| A1864/26 TTZP | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| A6439/26 LPPO | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| B4504/26 | Falcon 9 Block 5 | USSF-266 | mission |
| A1483/26 NTTT | Falcon 9 Block 5 | USSF-266 | mission |
| R3515/26 SOOO | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| A6727/26 LPPO | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| A1510/26 NTTT | Falcon 9 Block 5 | USSF-266 | mission |
| A1220/26 | Falcon 9 Block 5 | Cygnus CRS-2 NG-25 (S.S. James “Jim” A. Lovell) | mission |
| A3067/26 | Falcon 9 Block 5 | Cygnus CRS-2 NG-25 (S.S. James “Jim” A. Lovell) | mission |
| A3117/26 | Falcon 9 Block 5 | Cygnus CRS-2 NG-25 (S.S. James “Jim” A. Lovell) | mission |
| A2010/26 TTZP | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| E4647/26 YMMM | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |

## B. The window join rule against NotamForChina's and the charted lists

700 Joey0609 notices that NotamForChina or the charted notices list for a launch, joined again by window and place alone (`catalog.joey_window_join`: window 2 h either side, pad within 5000 NM, nearest pad). The same rule joins NGA warnings.

| group | n | right | wrong | none |
|---|---|---|---|---|
| all | 700 | 612 | 15 | 73 |
| with an area | 675 | 595 | 15 | 65 |
| region: China inland | 472 | 424 | 10 | 38 |
| region: China coastal | 152 | 137 | 3 | 12 |
| region: China sea | 69 | 51 | 1 | 17 |
| region: Russia | 7 | 0 | 1 | 6 |
| FIR RPHI | 128 | 116 | 2 | 10 |
| FIR ZLHW | 115 | 106 | 0 | 9 |
| FIR ZPKM | 72 | 68 | 0 | 4 |
| FIR ZXXX | 64 | 60 | 1 | 3 |
| FIR YMMM | 63 | 46 | 5 | 12 |
| FIR ZGZU | 37 | 32 | 1 | 4 |
| FIR ZJSA | 29 | 27 | 0 | 2 |
| FIR VVHM | 28 | 25 | 1 | 2 |
| FIR ZSHA | 28 | 28 | 0 | 0 |
| FIR ZBPE | 21 | 20 | 0 | 1 |
| FIR ZHWH | 19 | 16 | 2 | 1 |
| FIR WSJC | 19 | 16 | 0 | 3 |

Why no join: no launch in the window 62; several launches in the window 11

Lead time, notice created to launch (where Joey0609 has the creation time, n=37): median 130.4 h.

## C. Precedent, leave one out

852 past orbital launches with notice areas and at least one earlier launch from the same site. Steps: base (same site; for payload, same vehicle and site), inclination (within 3 deg of the farthest area's implied inclination), signature (a past area within 60 NM of one of the launch's areas beyond 50 NM). 'used' is the narrowest step with 3 or more launches, as payloads.py forecasts.

### Vehicle from the closure's site and shape

| group | n | site only top 1 | site only top 3 | used step top 1 | used step top 3 |
|---|---|---|---|---|---|
| all | 852 | 361/852 (42%) | 564/852 (66%) | 447/835 (54%) | 663/835 (79%) |
| China inland | 481 | 149/481 (31%) | 268/481 (56%) | 222/480 (46%) | 353/480 (74%) |
| US | 177 | 140/177 (79%) | 167/177 (94%) | 135/174 (78%) | 164/174 (94%) |
| China coastal | 74 | 12/74 (16%) | 34/74 (46%) | 35/72 (49%) | 59/72 (82%) |
| Russia | 48 | 18/48 (38%) | 33/48 (69%) | 19/48 (40%) | 36/48 (75%) |
| other | 45 | 31/45 (69%) | 42/45 (93%) | 30/43 (70%) | 37/43 (86%) |
| China sea | 23 | 9/23 (39%) | 17/23 (74%) | 4/14 (29%) | 11/14 (79%) |
| North Korea | 2 | 1/2 (50%) | 2/2 (100%) | 1/2 (50%) | 2/2 (100%) |
| Iran | 2 | 1/2 (50%) | 1/2 (50%) | 1/2 (50%) | 1/2 (50%) |

### Payload series, the vehicle given

| group | n | vehicle and site top 1 | top 3 | used step top 1 | used step top 3 | used step mean Brier |
|---|---|---|---|---|---|---|
| all | 805 | 270/805 (34%) | 477/805 (59%) | 229/712 (32%) | 417/712 (59%) | 0.859 |
| China inland | 456 | 107/456 (23%) | 232/456 (51%) | 97/409 (24%) | 210/409 (51%) | 0.937 |
| US | 171 | 79/171 (46%) | 123/171 (72%) | 73/163 (45%) | 114/163 (70%) | 0.767 |
| China coastal | 69 | 36/69 (52%) | 49/69 (71%) | 28/56 (50%) | 37/56 (66%) | 0.664 |
| Russia | 46 | 26/46 (57%) | 39/46 (85%) | 23/45 (51%) | 36/45 (80%) | 0.601 |
| other | 43 | 11/43 (26%) | 22/43 (51%) | 8/36 (22%) | 19/36 (53%) | 0.962 |
| China sea | 17 | 8/17 (47%) | 9/17 (53%) | 0/3 (0%) | 1/3 (33%) | 1.407 |
| North Korea | 2 | 2/2 (100%) | 2/2 (100%) | 0/0 | 0/0 |  |
| Iran | 1 | 1/1 (100%) | 1/1 (100%) | 0/0 | 0/0 |  |

Comparison (not Launch's method): the latest earlier launch's series of that vehicle and site, top 1 275/805 (34%); any of the last three distinct series 469/805 (58%).

Used step for payload: base 363; signature 239; None 139; inclination 110

Paired Brier gain of the narrowest used step over vehicle and site, by site (20 or more launches; positive is better; payloads.py forecasts from vehicle and site unless a site is in NARROW_SITES):

| site | n | mean gain | standard error | z |
|---|---|---|---|---|
| Jiuquan | 183 | -0.005 | 0.018 | -0.3 |
| Xichang | 142 | -0.065 | 0.016 | -4.0 |
| Cape Canaveral | 89 | -0.004 | 0.003 | -1.3 |
| Taiyuan | 84 | +0.023 | 0.023 | +1.0 |
| Kennedy (KSC) | 40 | +0.012 | 0.012 | +1.0 |
| Wenchang | 35 | -0.083 | 0.041 | -2.0 |
| Plesetsk | 28 | +0.041 | 0.021 | +2.0 |
| Vandenberg | 26 | -0.243 | 0.133 | -1.8 |
| Hainan commercial (Wenchang) | 21 | +0.019 | 0.016 | +1.2 |

Implied inclination against GCAT's (n=714): median error 0.8 deg; within 3 deg 444/714 (62%).

## Not measured here

- NGA warnings and archived FAA TFRs carry no independent launch label in the stored data; their joins use the rule part B measures.
- PAI news and social reporting: no stored ledger of reports with their times, so nothing to score yet.
