# Back-test of closure joins and vehicle and payload precedent (backtest-1.4)

Made by `tools/backtest.py` from stored copies only (no request). Re-run:

```
python tools/backtest.py --launches <data>/launches.json --release <release ledger folder>
```

Inputs: `launches.json` generated 2026-12-10T23:09:28Z; `launch-ledger.json` generated 2026-12-10T23:09:28Z; `ll2-ledger.json` generated 2026-12-10T23:09:39Z; `nms-closures.json` generated 2026-12-10T23:09:28Z; `joey.json` generated 8c4b7c8d97

Measured counts unless a line says otherwise. A rate is k/n (per cent).

## A1. Live joins recorded on a scheduled launch, against what flew

79 closures recorded on a scheduled launch in the launch ledger (live matcher, levels time and place or grouped), checked against the LL2 ledger as of 2026-12-10T23:09:39Z. Every window the ledger keeps for a closure counts (a notice's reserve days, and the windows a slipping launch matched); 'held' says whether the launch flew in the window first recorded or a later one.

| outcome | closures |
|---|---|
| flew in window | 57 |
| pending | 20 |
| flew outside window | 2 |

| held | closures |
|---|---|
| first | 49 |
| later | 8 |

| source | n | flew in window | flew outside | not flown | nearer flown launch |
|---|---|---|---|---|---|
| faa-nms | 57 | 35 | 2 | 20 | 1 |
| cordon-navwarn | 18 | 18 | 0 | 0 | 0 |
| faa-tfr | 4 | 4 | 0 | 0 | 0 |

| region | n | flew in window | median lead from first record (h) | median lead from issue (h) |
|---|---|---|---|---|
| US | 31 | 31 | 111.8 | 98.5 |
| unknown | 20 | 0 | None | None |
| China inland | 16 | 14 | 129.5 | 135.8 |
| China sea | 9 | 9 | 84.6 | 157.0 |
| China coastal | 2 | 2 | 36.5 | 104.2 |
| other | 1 | 1 | 45.5 | 46.0 |

Closures not confirmed by a launch inside their window, or with a nearer flown launch:

| area | launch (LL2) | window | outcome | nearer flown launch |
|---|---|---|---|---|
| B5591/26 | 05ffd064-8ad7-417e-a36c-905f046c602f | 12-16T02:35 to 12-16T07:18 | pending |  |
| A5992/26 ZPKM | Long March 6C | 4 satellites | 11-21T03:46 to 11-21T04:15 | flew outside window |  |
| A5993/26 ZPKM | Long March 6C | 4 satellites | 11-21T03:47 to 11-21T04:19 | flew outside window |  |
| A4861/26 VVHM | 4fa7ff46-0475-41a1-ab4b-3eeea7386f54 | 12-11T03:05 to 12-11T03:37 | pending |  |
| A6387/26 ZXXX | 4fa7ff46-0475-41a1-ab4b-3eeea7386f54 | 12-11T03:03 to 12-11T03:31 | pending |  |
| A6388/26 ZHWH | 4fa7ff46-0475-41a1-ab4b-3eeea7386f54 | 12-11T03:04 to 12-11T03:36 | pending |  |
| B5951/26 NZZC | 548df42c-ae26-4cc9-921a-f0042941911a | 12-11T13:15 to 12-11T14:35 | pending |  |
| B5952/26 NZZO | 548df42c-ae26-4cc9-921a-f0042941911a | 12-11T13:15 to 12-11T14:35 | pending |  |
| B5953/26 NZZO | 548df42c-ae26-4cc9-921a-f0042941911a | 12-11T13:15 to 12-11T14:35 | pending |  |
| B5955/26 NZZC | 548df42c-ae26-4cc9-921a-f0042941911a | 12-12T12:45 to 12-12T14:35 | pending |  |
| B5956/26 NZZO | 548df42c-ae26-4cc9-921a-f0042941911a | 12-12T12:45 to 12-12T14:35 | pending |  |
| B5957/26 NZZO | 548df42c-ae26-4cc9-921a-f0042941911a | 12-12T12:45 to 12-12T14:35 | pending |  |
| B6480/26 RPHI | 5ce59e3a-c343-430f-ae4e-e608ba536754 | 12-14T07:18 to 12-14T07:48 | pending |  |
| F4995/26 YMMM | 8fca9e92-5fe8-405e-8713-a4c9ccff9c95 | 12-10T16:00 to 12-16T17:54 | pending |  |
| A6471/26 ZSHA | 987c220c-0e1f-41ed-95b4-5980efa8e907 | 12-15T03:11 to 12-15T04:26 | pending |  |
| A5922/26 area 1 | a2987e9d-6996-4d39-a386-4de61b3f122d | 12-11T06:00 to 12-11T21:00 | pending |  |
| B2006/26 ENOB area 1 | a2987e9d-6996-4d39-a386-4de61b3f122d | 12-11T06:00 to 12-11T21:00 | pending |  |
| B2006/26 ENOB area 2 | a2987e9d-6996-4d39-a386-4de61b3f122d | 12-11T06:00 to 12-11T21:00 | pending |  |
| Q3691/26 ULLL area 1 | a2987e9d-6996-4d39-a386-4de61b3f122d | 12-11T06:00 to 12-11T21:00 | pending |  |
| Q3691/26 ULLL area 2 | a2987e9d-6996-4d39-a386-4de61b3f122d | 12-11T06:00 to 12-11T21:00 | pending |  |
| B6526/26 RPHI | b6d8c3ba-e676-4366-b3fe-5769486a91ce | 12-20T23:00 to 12-21T02:00 | pending |  |
| B6527/26 RPHI | b6d8c3ba-e676-4366-b3fe-5769486a91ce | 12-20T23:00 to 12-21T02:00 | pending |  |
| A1517/26 NTTT | Falcon 9 Block 5 | Cygnus CRS-2 NG-25 (S.S. James “Jim” A. Lovell) | 11-29T16:46 to 12-05T15:16 | flew in window | Falcon 9 Block 5 | USSF-380 |

## A2. NMS closure ledger replayed through the live matcher

416 NMS notices (latest version of each, cancellations left out) give 403 areas, 271 not marked off-live, 2026-10-19 to 2027-01-21. Each of the 44 launches the LL2 ledger shows flown in that span is matched at its real launch time (the schedule assumed right).

- Flown launches with at least one time-and-place NMS area: 17/44 (39%).
- Areas placed on exactly one flown launch: 66/271 (24%); on several: 3; on none: 202 (non-launch notices, launches not in LL2, or misses).
- Areas whose window runs over 6 h (multi-day notices): 54, of which placed: 5.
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
| all | 700 | 617 | 10 | 73 |
| with an area | 675 | 600 | 10 | 65 |
| region: China inland | 472 | 428 | 6 | 38 |
| region: China coastal | 152 | 137 | 3 | 12 |
| region: China sea | 69 | 52 | 0 | 17 |
| region: Russia | 7 | 0 | 1 | 6 |
| FIR RPHI | 128 | 116 | 2 | 10 |
| FIR ZLHW | 115 | 106 | 0 | 9 |
| FIR ZPKM | 72 | 68 | 0 | 4 |
| FIR ZXXX | 64 | 60 | 1 | 3 |
| FIR YMMM | 63 | 49 | 2 | 12 |
| FIR ZGZU | 37 | 32 | 1 | 4 |
| FIR ZJSA | 29 | 27 | 0 | 2 |
| FIR VVHM | 28 | 25 | 1 | 2 |
| FIR ZSHA | 28 | 28 | 0 | 0 |
| FIR ZBPE | 21 | 20 | 0 | 1 |
| FIR ZHWH | 19 | 17 | 1 | 1 |
| FIR WSJC | 19 | 16 | 0 | 3 |

Why no join: no launch in the window 62; several launches in the window 11

Lead time, notice created to launch (where Joey0609 has the creation time, n=37): median 130.4 h.

## C. Precedent, leave one out

853 past orbital launches with notice areas and at least one earlier launch from the same site. Steps: base (same site; for payload, same vehicle and site), inclination (within 3 deg of the farthest area's implied inclination), signature (a past area within 60 NM of one of the launch's areas beyond 50 NM). 'used' is the narrowest step with 3 or more launches, as payloads.py forecasts. Payload classes count each launch exp(-age / 3) years (payloads-0.3; part C2).

### Vehicle from the closure's site and shape

| group | n | site only top 1 | site only top 3 | used step top 1 | used step top 3 |
|---|---|---|---|---|---|
| all | 853 | 361/853 (42%) | 564/853 (66%) | 447/836 (53%) | 664/836 (79%) |
| China inland | 482 | 149/482 (31%) | 268/482 (56%) | 222/481 (46%) | 354/481 (74%) |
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
| all | 806 | 305/806 (38%) | 485/806 (60%) | 258/713 (36%) | 424/713 (59%) | 0.843 |
| China inland | 457 | 124/457 (27%) | 237/457 (52%) | 111/410 (27%) | 213/410 (52%) | 0.935 |
| US | 171 | 86/171 (50%) | 128/171 (75%) | 77/163 (47%) | 118/163 (72%) | 0.725 |
| China coastal | 69 | 44/69 (64%) | 50/69 (72%) | 34/56 (61%) | 37/56 (66%) | 0.601 |
| Russia | 46 | 27/46 (59%) | 38/46 (83%) | 26/45 (58%) | 35/45 (78%) | 0.616 |
| other | 43 | 13/43 (30%) | 20/43 (47%) | 10/36 (28%) | 20/36 (56%) | 0.929 |
| China sea | 17 | 8/17 (47%) | 9/17 (53%) | 0/3 (0%) | 1/3 (33%) | 1.5 |
| North Korea | 2 | 2/2 (100%) | 2/2 (100%) | 0/0 | 0/0 |  |
| Iran | 1 | 1/1 (100%) | 1/1 (100%) | 0/0 | 0/0 |  |

Comparison (not Launch's method): the latest earlier launch's series of that vehicle and site, top 1 276/806 (34%); any of the last three distinct series 470/806 (58%).

Used step for payload: base 364; signature 239; None 139; inclination 110

Paired Brier gain of the narrowest used step over vehicle and site, by site (20 or more launches; positive is better; payloads.py forecasts from vehicle and site unless a site is in NARROW_SITES):

| site | n | mean gain | standard error | z |
|---|---|---|---|---|
| Jiuquan | 184 | -0.005 | 0.018 | -0.3 |
| Xichang | 142 | -0.082 | 0.020 | -4.1 |
| Cape Canaveral | 89 | -0.002 | 0.002 | -1.0 |
| Taiyuan | 84 | -0.001 | 0.024 | -0.1 |
| Kennedy (KSC) | 40 | +0.014 | 0.014 | +1.0 |
| Wenchang | 35 | -0.080 | 0.051 | -1.6 |
| Plesetsk | 28 | +0.019 | 0.052 | +0.4 |
| Vandenberg | 26 | -0.272 | 0.151 | -1.8 |
| Hainan commercial (Wenchang) | 21 | +0.009 | 0.005 | +2.0 |

Implied inclination against GCAT's (n=715): median error 0.8 deg; within 3 deg 445/715 (62%).

## C2. Payload series: recency weights, batch runs, cadence

2123 past orbital launches with a known series and at least one earlier known launch of the same vehicle and site, each scored on earlier launches only. counts: every earlier launch alike (payloads-0.2). tau T: each counts exp(-age / T), age in years. runs and cadence multiply the tau 3 weights: runs, a series in an open run (newest launch within 365 days, run shorter than the median of its finished runs) counts 2 times, one past it 1/2; cadence, a series counts its time since its last launch over its median interval (capped at 3 and 1/3), a stand-in for replacement pressure. Paired gain: mean Brier of counts less the model's, per launch; positive is better.

| model | n | top 1 | top 3 | mean Brier | paired gain | standard error | z |
|---|---|---|---|---|---|---|---|
| counts | 2123 | 987/2123 (46%) | 1471/2123 (69%) | 0.736 |  |  |  |
| tau 1 | 2123 | 1054/2123 (50%) | 1497/2123 (71%) | 0.729 | +0.007 | 0.006 | +1.3 |
| tau 2 | 2123 | 1064/2123 (50%) | 1503/2123 (71%) | 0.711 | +0.025 | 0.004 | +6.7 |
| tau 3 | 2123 | 1055/2123 (50%) | 1509/2123 (71%) | 0.71 | +0.026 | 0.003 | +9.2 |
| tau 5 | 2123 | 1035/2123 (49%) | 1505/2123 (71%) | 0.715 | +0.021 | 0.002 | +11.4 |
| runs | 2123 | 1030/2123 (49%) | 1469/2123 (69%) | 0.725 | +0.011 | 0.003 | +3.3 |
| cadence | 2123 | 909/2123 (43%) | 1442/2123 (68%) | 0.797 | -0.061 | 0.005 | -11.2 |

Against tau 3 alone:

| model | n | top 1 | top 3 | mean Brier | paired gain | standard error | z |
|---|---|---|---|---|---|---|---|
| runs | 2123 | 1030/2123 (49%) | 1469/2123 (69%) | 0.725 | -0.015 | 0.002 | -6.7 |
| cadence | 2123 | 909/2123 (43%) | 1442/2123 (68%) | 0.797 | -0.086 | 0.006 | -15.6 |

The launches with notice areas (part C's set, n=822):

| model | n | top 1 | top 3 | mean Brier | paired gain | standard error | z |
|---|---|---|---|---|---|---|---|
| counts | 822 | 278/822 (34%) | 490/822 (60%) | 0.847 |  |  |  |
| tau 1 | 822 | 317/822 (39%) | 493/822 (60%) | 0.857 | -0.009 | 0.010 | -0.9 |
| tau 2 | 822 | 322/822 (39%) | 495/822 (60%) | 0.829 | +0.018 | 0.006 | +2.9 |
| tau 3 | 822 | 313/822 (38%) | 496/822 (60%) | 0.825 | +0.022 | 0.005 | +4.6 |
| tau 5 | 822 | 307/822 (37%) | 491/822 (60%) | 0.828 | +0.020 | 0.003 | +6.2 |
| runs | 822 | 301/822 (37%) | 472/822 (57%) | 0.848 | -0.000 | 0.006 | -0.1 |
| cadence | 822 | 266/822 (32%) | 456/822 (55%) | 0.924 | -0.076 | 0.009 | -8.4 |

tau 3 against counts by year:

| year | n | counts top 1 | tau 3 top 1 | paired gain | standard error | z |
|---|---|---|---|---|---|---|
| 2012 | 45 | 25 | 23 | +0.000 | 0.003 | +0.0 |
| 2013 | 66 | 26 | 28 | -0.012 | 0.004 | -3.0 |
| 2014 | 86 | 38 | 35 | -0.012 | 0.008 | -1.5 |
| 2015 | 83 | 37 | 38 | -0.019 | 0.007 | -2.5 |
| 2016 | 78 | 40 | 39 | -0.009 | 0.011 | -0.8 |
| 2017 | 80 | 40 | 40 | +0.004 | 0.011 | +0.4 |
| 2018 | 109 | 47 | 49 | +0.019 | 0.011 | +1.8 |
| 2019 | 95 | 45 | 46 | -0.007 | 0.013 | -0.6 |
| 2020 | 103 | 32 | 43 | +0.039 | 0.014 | +2.8 |
| 2021 | 143 | 54 | 67 | +0.038 | 0.016 | +2.3 |
| 2022 | 176 | 70 | 77 | +0.035 | 0.012 | +3.0 |
| 2023 | 210 | 96 | 100 | +0.048 | 0.009 | +5.5 |
| 2024 | 250 | 120 | 132 | +0.037 | 0.008 | +4.5 |
| 2025 | 319 | 171 | 180 | +0.039 | 0.007 | +5.8 |
| 2026 | 280 | 146 | 158 | +0.033 | 0.008 | +4.2 |

tau 3 against counts by site (40 or more launches):

| site | n | counts top 1 | tau 3 top 1 | counts top 3 | tau 3 top 3 | paired gain | standard error | z |
|---|---|---|---|---|---|---|---|---|
| Cape Canaveral | 444 | 234/444 (53%) | 247/444 (56%) | 344/444 (77%) | 354/444 (80%) | +0.045 | 0.007 | +6.8 |
| Vandenberg | 273 | 175/273 (64%) | 182/273 (67%) | 220/273 (81%) | 230/273 (84%) | +0.035 | 0.007 | +4.9 |
| Jiuquan | 222 | 53/222 (24%) | 62/222 (28%) | 103/222 (46%) | 103/222 (46%) | +0.008 | 0.009 | +0.8 |
| Baikonur | 177 | 101/177 (57%) | 105/177 (59%) | 142/177 (80%) | 146/177 (82%) | +0.009 | 0.008 | +1.2 |
| Xichang | 165 | 49/165 (30%) | 53/165 (32%) | 94/165 (57%) | 95/165 (58%) | +0.015 | 0.009 | +1.7 |
| Kennedy (KSC) | 127 | 51/127 (40%) | 57/127 (45%) | 80/127 (63%) | 84/127 (66%) | +0.023 | 0.013 | +1.7 |
| Taiyuan | 120 | 22/120 (18%) | 26/120 (22%) | 61/120 (51%) | 63/120 (52%) | -0.002 | 0.013 | -0.2 |
| Kourou | 116 | 59/116 (51%) | 60/116 (52%) | 84/116 (72%) | 85/116 (73%) | -0.001 | 0.008 | -0.2 |
| Plesetsk | 99 | 62/99 (63%) | 63/99 (64%) | 85/99 (86%) | 85/99 (86%) | +0.028 | 0.012 | +2.3 |
| Mahia | 87 | 38/87 (44%) | 42/87 (48%) | 60/87 (69%) | 60/87 (69%) | +0.064 | 0.009 | +6.9 |
| Sriharikota | 64 | 23/64 (36%) | 23/64 (36%) | 40/64 (62%) | 42/64 (66%) | +0.016 | 0.021 | +0.8 |
| Wenchang | 45 | 14/45 (31%) | 21/45 (47%) | 26/45 (58%) | 27/45 (60%) | +0.071 | 0.023 | +3.1 |
| Tanegashima | 44 | 14/44 (32%) | 15/44 (34%) | 28/44 (64%) | 31/44 (70%) | -0.013 | 0.014 | -0.9 |

Site-by-year cluster bootstrap of the tau 3 gain (245 clusters, 2,000 draws, seed 1): 95% range +0.017 to +0.034.

## Not measured here

- NGA warnings and archived FAA TFRs carry no independent launch label in the stored data; their joins use the rule part B measures.
- PAI news and social reporting: no stored ledger of reports with their times, so nothing to score yet.
