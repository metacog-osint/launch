# Vehicle rates for a closure with no listing: calibration (23 Dec 2026)

`launch/vehicles.py` gives private reference rates for the vehicle behind a closure no schedule lists a launch for. The old
rates (vehicles-0.1) were the plain counts of the narrowest step that had 3 launches. They ranked vehicles well but claimed
too much. vehicles-0.2 mixes the steps by sample size, counts recent launches more and keeps a share for a vehicle new to
the site. It is better on launches the settings never saw. It misses the test set for making the rates public, by one
band, so they stay private.

## Method

- Each flown launch with notice areas is read from the launches before it alone, the inclination correction included.
- **Settings**, fixed on the 370 launches before 2023: half a launch kept for a new vehicle; at China's inland and
  coastal sites, the site's rates stand for 4 launches against the inclination step's own, and those for half a launch
  against the closure signature step's. The 3-year recency weight at the site was set beforehand, on payload series.
- **Test:** the 487 launches from 2023 to 23 Dec 2026. Ranges are 95%, from a site-by-year bootstrap (2,000 draws).
- The Brier score counts a vehicle new to the site as a class of its own. Lower is better.

Re-run: `python tools/backtest_vehicles.py --launches <dir>/launches.json --grid`.

## The pass rule, set before the test

| | needed | found |
|---|---|---|
| gain on the site step, China inland and coastal | range above zero | +0.180 (+0.058 to +0.276): pass |
| each band of 30 or more launches | within 10 points | four of five within 6; under 30% it claimed 24% and was right 13% (6 of 45): **fail** |

By site the fit is uneven: Xichang claimed 60% and was right 35% (57 launches), Taiyuan 59% and 73% (52), Jiuquan 50%
and 42% (124). Plesetsk claimed 46% and was right 46% (28). New vehicles flew twice as often as the share kept for them
(27 against 13.1). No setting was changed after the test was read.

## Against the old rates

The mean Brier score fell from 0.630 to 0.566 on the same launches (gain +0.064, +0.021 to +0.103), and the vehicle named
first was right in 282 of 487 against 246. Where the old rates gave 90% or more they claimed 99% and were right 86%; the
new ones claim 95% and are right 93%. For China alone the gain on the old rates is +0.039, and its range includes zero. So vehicles-0.2
replaces them, still private.

## The site page's vehicle call, by site

That call is another method (`launch/repeats.py`): the areas repeat earlier launches' areas, and every one of those flew
one vehicle. It carries one rate for all sites, 86% after one earlier launch and 97% after two or more. Counted by site and region on
the same list:

| launches since 2023 | after one earlier launch | after two or more |
|---|---|---|
| all | 68 of 80 (85%) | 85 of 86 (99%) |
| China inland | 35 of 43 (81%) | 68 of 68 |
| China coastal | 15 of 15 | 9 of 10 |
| Russia | 8 of 11 | 5 of 5 |
| Jiuquan | 17 of 23 (74%) | 28 of 28 |
| Plesetsk | 3 of 6 | none |

The rate holds over all sites. After one earlier launch it is too high for Plesetsk so far, and may be for Jiuquan, but 6
and 23 calls are too few to give either a rate of its own. Nothing changes.

## Tables

### Search

On the 370 launches before 2023-01-01: mean Brier, lower is better

| share kept for a new vehicle | mean Brier, site |
|---|---|
| 0.5 | 0.6382 |
| 0.25 | 0.6387 |
| 0.1 | 0.6403 |
| 1.0 | 0.6405 |
| 0.0 | 0.6423 |
| 2.0 | 0.6500 |

China inland and coastal, 261 launches, the ten best:

| narrower steps' launches | K_INC | K_SIG | mean Brier |
|---|---|---|---|
| recent count more | 4.0 | 0.5 | 0.5976 |
| recent count more | 8.0 | 0.5 | 0.5981 |
| recent count more | 2.0 | 0.5 | 0.5989 |
| recent count more | 16.0 | 0.5 | 0.5990 |
| recent count more | 4.0 | 1.0 | 0.5995 |
| recent count more | 4.0 | 0.25 | 0.5997 |
| recent count more | 8.0 | 0.25 | 0.5999 |
| recent count more | 2.0 | 1.0 | 0.6004 |
| recent count more | 8.0 | 1.0 | 0.6005 |
| recent count more | 16.0 | 0.25 | 0.6006 |

### Brier score and the vehicle named first, the same launches

| launches | n | Brier, mixed | Brier, site | Brier, site, counts | Brier, narrowest | first right, mixed | first right, site | first right, narrowest | gain on site | 95% range | gain on narrowest | 95% range |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| all | 487 | 0.566 | 0.675 | 0.730 | 0.630 | 282/487 (58%) | 215/487 (44%) | 246/487 (51%) | +0.108 | +0.028 to +0.172 | +0.064 | +0.021 to +0.103 |
| China inland and coastal | 292 | 0.662 | 0.842 | 0.888 | 0.701 | 142/292 (49%) | 75/292 (26%) | 118/292 (40%) | +0.180 | +0.058 to +0.276 | +0.039 | -0.032 to +0.092 |
| China coastal | 59 | 0.562 | 0.861 | 0.890 | 0.560 | 32/59 (54%) | 12/59 (20%) | 29/59 (49%) | +0.299 | +0.129 to +0.415 | -0.002 | -0.091 to +0.084 |
| China inland | 233 | 0.687 | 0.837 | 0.887 | 0.737 | 110/233 (47%) | 63/233 (27%) | 89/233 (38%) | +0.150 | +0.007 to +0.256 | +0.050 | -0.032 to +0.107 |
| China sea | 20 | 0.689 | 0.689 | 0.895 | 0.959 | 8/20 (40%) | 8/20 (40%) | 6/20 (30%) | +0.000 | +0.000 to +0.000 | +0.271 | +0.094 to +0.544 |
| Russia | 47 | 0.683 | 0.683 | 0.759 | 0.796 | 25/47 (53%) | 25/47 (53%) | 20/47 (43%) | +0.000 | +0.000 to +0.000 | +0.113 | -0.002 to +0.246 |
| US | 90 | 0.220 | 0.220 | 0.240 | 0.246 | 80/90 (89%) | 80/90 (89%) | 78/90 (87%) | +0.000 | +0.000 to +0.000 | +0.026 | -0.053 to +0.064 |
| other | 34 | 0.435 | 0.435 | 0.536 | 0.597 | 24/34 (71%) | 24/34 (71%) | 22/34 (65%) | +0.000 | +0.000 to +0.000 | +0.163 | -0.018 to +0.355 |
| all, no vehicle-aware join | 170 | 0.446 | 0.517 | 0.578 | 0.534 | 118/170 (69%) | 99/170 (58%) | 111/170 (65%) | +0.071 | +0.007 to +0.145 | +0.087 | +0.036 to +0.149 |
| China inland and coastal, no vehicle-aware join | 57 | 0.664 | 0.875 | 0.929 | 0.759 | 30/57 (53%) | 11/57 (19%) | 25/57 (44%) | +0.211 | +0.045 to +0.362 | +0.095 | -0.002 to +0.173 |

### Claimed against what happened, the vehicle named first

| launches | rate given | mixed: n | claimed | right | narrowest: n | claimed | right |
|---|---|---|---|---|---|---|---|
| all | 0% to 30% | 45 | 24% | 13% | 41 | 26% | 12% |
| all | 30% to 50% | 136 | 42% | 46% | 94 | 39% | 35% |
| all | 50% to 70% | 112 | 58% | 54% | 160 | 58% | 40% |
| all | 70% to 90% | 152 | 81% | 75% | 116 | 76% | 68% |
| all | 90% to 100% | 42 | 95% | 93% | 76 | 99% | 86% |
| China inland and coastal | 0% to 30% | 44 | 24% | 11% | 41 | 26% | 12% |
| China inland and coastal | 30% to 50% | 92 | 41% | 41% | 68 | 39% | 31% |
| China inland and coastal | 50% to 70% | 66 | 58% | 56% | 108 | 57% | 35% |
| China inland and coastal | 70% to 90% | 66 | 78% | 62% | 43 | 79% | 58% |
| China inland and coastal | 90% to 100% | 24 | 95% | 88% | 32 | 99% | 91% |

| site | n | claimed | right |
|---|---|---|---|
| Jiuquan | 124 | 50% | 42% |
| Xichang | 57 | 60% | 35% |
| Taiyuan | 52 | 59% | 73% |
| Cape Canaveral | 45 | 85% | 87% |
| Wenchang | 30 | 53% | 47% |
| Hainan commercial (Wenchang) | 29 | 59% | 62% |
| Plesetsk | 28 | 46% | 46% |
| Vandenberg | 16 | 84% | 100% |
| Kennedy (KSC) | 16 | 86% | 94% |
| Yellow Sea (sea launch) | 15 | 52% | 33% |
| Tanegashima | 14 | 61% | 50% |
| Baikonur | 14 | 51% | 64% |

| region | n | claimed | right |
|---|---|---|---|
| China inland | 233 | 55% | 47% |
| US | 90 | 83% | 89% |
| China coastal | 59 | 56% | 54% |
| Russia | 47 | 50% | 53% |
| other | 34 | 70% | 71% |
| China sea | 20 | 53% | 40% |

A vehicle new to the site flew in 27 of 487; the rates kept for one add up to 13.1.

## What it cannot show

Every launch here flew and has notices. A closure with no listing may be no launch at all, and its site is inferred, so
each rate means "if a launch flies". Launches of one vehicle come in campaigns. Some notices were joined to a launch by its
vehicle or an earlier signature; the rows without those joins show the same gain.
