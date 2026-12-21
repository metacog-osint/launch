# Base-rate payload call (launch-1.45)

From `tools/backtest_baserates.py` on the site's `data/launches.json` generated 2026-12-21T14:46:39Z, and `history/history.json`.
Each flown launch is read from the launches before it alone. Truth is the series the scores read (`repeats.flew`).

**Method** (`launch/baserates.py`). The series the vehicle's earlier launches from the same site (pad within 30 NM)
carried, each counting exp(-age / 3 years), are pulled toward the vehicle's rates from any site with weight M, and
those toward a share for a series new to the vehicle with weight A.

**Settings, fixed before testing.** On launches before 2023 (1,088), A and M were chosen as the lowest mean Brier among
the settings whose every probability band of 30 or more launches was within 10 points of what flew. The lowest Brier
overall (A 0.5, M 0.5, 0.775) said 77% in the 70-90% band where 56% flew, so it was passed over; A 2, M 1 scored
0.788 with its worst band 8 points off. Held out, A 0.5 and M 0.5 would have been 12 points off in that band, and A 2
and M 1 are 7 points off.

**Regions and thresholds, fixed before testing.** A region gets calls at the lowest threshold where calls made on
launches before 2023 (where no repeat-area call was made) were right at least twice as often as wrong, with 5 or more
calls. A first rule, right more often than wrong, was looked at on the held-out launches before this one was chosen:
it gave China inland 60%, which was right 4 and wrong 6 times since 2023. The 2:1 rule was chosen after seeing that,
so the China inland figures below are not a clean test.

**What it cannot show.** Launches of one series come in batches, so the launches are not independent; the bootstrap
draws whole site-years. US launches since 2023 are mostly Starlink, which the listing names, so the US rows say little
of a launch whose listing names no payload. A new series has no history. At China inland sites the calls gained said
82% on average and were right 4 of 7.

### Calls gained (no repeat-area call), right / wrong, by threshold and period

| region | fit 50% | fit 60% | fit 70% | fit 80% | held out 50% | held out 60% | held out 70% | held out 80% |
|---|---|---|---|---|---|---|---|---|
| China coastal | 4 / 4 | 4 / 2 | 2 / 1 | 1 / 0 | 15 / 1 | 14 / 1 | 12 / 1 | 11 / 1 |
| China inland | 23 / 36 | 17 / 14 | 10 / 5 | 5 / 2 | 6 / 11 | 4 / 6 | 4 / 3 | 4 / 1 |
| China sea | 1 / 1 | 0 / 1 | 0 / 1 | 0 / 0 | 3 / 4 | 2 / 2 | 1 / 1 | 0 / 0 |
| Iran | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| North Korea | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Russia | 107 / 27 | 92 / 19 | 73 / 12 | 56 / 5 | 25 / 14 | 18 / 8 | 6 / 4 | 5 / 0 |
| US | 7 / 13 | 0 / 0 | 0 / 0 | 0 / 0 | 349 / 146 | 298 / 128 | 88 / 36 | 9 / 2 |
| other | 8 / 6 | 3 / 2 | 2 / 0 | 0 / 0 | 0 / 1 | 0 / 1 | 0 / 0 | 0 / 0 |

## Held-out launches from 2023-01-01

1083 flown launches with a known series and an earlier known launch of the same vehicle; 1069 of them also with one from the same site (the step payloads.py forecasts from).

| region | n | top 1, raw shares | top 1, calibrated | Brier raw | Brier calibrated | gain (95% range) |
|---|---|---|---|---|---|---|
| all | 1069 | 581/1069 (54%) | 582/1069 (54%) | 0.712 | 0.706 | +0.007 (+0.001 to +0.013) |
| China coastal | 56 | 36/56 (64%) | 36/56 (64%) | 0.512 | 0.524 | -0.011 (-0.043 to +0.025) |
| China inland | 226 | 58/226 (26%) | 58/226 (26%) | 1.048 | 1.031 | +0.018 (+0.006 to +0.031) |
| China sea | 14 | 6/14 (43%) | 6/14 (43%) | 1.032 | 0.892 | +0.140 (+0.031 to +0.294) |
| Russia | 70 | 37/70 (53%) | 37/70 (53%) | 0.652 | 0.647 | +0.005 (-0.023 to +0.042) |
| US | 578 | 388/578 (67%) | 389/578 (67%) | 0.573 | 0.57 | +0.003 (-0.003 to +0.008) |
| other | 118 | 52/118 (44%) | 52/118 (44%) | 0.841 | 0.846 | -0.005 (-0.029 to +0.016) |

### Calibration of the top series' probability, held out

| rates | band | n | said (mean) | right |
|---|---|---|---|---|
| raw shares | 0.0-0.3 | 111 | 25% | 21% |
| raw shares | 0.3-0.5 | 225 | 40% | 34% |
| raw shares | 0.5-0.7 | 479 | 63% | 64% |
| raw shares | 0.7-0.9 | 146 | 75% | 68% |
| raw shares | 0.9-1.0 | 108 | 99% | 69% |
| calibrated | 0.0-0.3 | 137 | 25% | 20% |
| calibrated | 0.3-0.5 | 246 | 40% | 33% |
| calibrated | 0.5-0.7 | 486 | 63% | 67% |
| calibrated | 0.7-0.9 | 165 | 76% | 70% |
| calibrated | 0.9-1.0 | 35 | 94% | 91% |

### Calls at each region's threshold (baserates.REGION_P), held out

| region | launches | calls | right | gained (no repeat call) | gained right | gained wrong | said (mean) |
|---|---|---|---|---|---|---|---|
| all | 1083 | 101 | 76/101 (75%) | 61 | 43 | 18 | 77% |
| China coastal | 56 | 29 | 28/29 (97%) | 15 | 14 | 1 | 88% |
| China inland | 227 | 20 | 14/20 (70%) | 7 | 4 | 3 | 82% |
| China sea | 24 | 0 | 0/0 | 0 | 0 | 0 | - |
| Iran | 5 | 0 | 0/0 | 0 | 0 | 0 | - |
| North Korea | 2 | 0 | 0/0 | 0 | 0 | 0 | - |
| Russia | 71 | 52 | 34/52 (65%) | 39 | 25 | 14 | 68% |
| US | 580 | 0 | 0/0 | 0 | 0 | 0 | - |
| other | 118 | 0 | 0/0 | 0 | 0 | 0 | - |

