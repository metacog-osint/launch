# Vehicle call for a listed launch (launch-1.61, 22 Dec 2026)

Can closure areas tell one vehicle of a family from its sibling, so that Launch can differ from the schedule? The
case that prompted it: on 21 Dec 2026 Launch Library 2 listed a Kuaizhou-11 from Jiuquan and a Kuaizhou-1A flew.

From `tools/backtest_vehicle.py` on the launch list built 23 Dec 2026 04:38 UTC (stored copies only, no request).

## Findings

- **Shared areas** (every launch that used one of the launch's areas flew one vehicle). Leaving one launch out at a
  time: 295 of 312 calls right (95%). As a live call, from earlier launches only: 233 of 253 (92%). Kuaizhou: 13 of 13
  as a live call. Soyuz-2: 10 of 13; at Plesetsk the 2.1a, 2.1b and 2.1v share areas, so the rule is wrong or makes no
  call there. Long March: 168 of 181, with most wrong calls naming another Long March from the same site.
- **The launch of 21 Dec 2026 shared no area with any earlier launch**, so shared areas alone would have made no call.
- **Stage drop distances** (closure areas within 1,500 NM of the pad at the same distances as an earlier launch's,
  whatever the bearing), read only where no area is shared: at 10 NM, 60 of 74 calls right (81%); 23 of 33 before
  2023, where the tolerance was chosen, and 37 of 41 since. Kuaizhou: 5 of 5, the 21 Dec 2026 launch among them
  (Kuaizhou-1A, from one earlier launch). Long March: 44 of 56.
- **Not adopted:** areas that overlap an earlier launch's without being the same (intersection over union 0.7 or
  more). As a live call they named the vehicle 99 times in 113 overall but 19 in 28 for Long March from Jiuquan, and
  drop distances cover those launches.
- **Not measured here:** window length, time of day, pad, orbit and payload series as inputs. The two rules above use
  where the areas lie and nothing else. They were tried later for Soyuz-2 at Plesetsk and not adopted
  ([soyuz-plesetsk.md](soyuz-plesetsk.md)).
- **Limit:** every rate here is of naming the vehicle that flew, over all launches. No stored record says what the
  schedule listed before each of these launches, so how often a call that differs from the listing is right cannot be
  back-tested; the scores count it from launch-1.61 on (`agrees` on each vehicle row).

Columns: "Called, same area" and "Right" are the shared-area rule; "Near areas only" are launches with no shared area
read from overlapping areas (not adopted); "Mixed" means the other launches flew different vehicles, so no call.

Launches read: 744 flown orbital launches with a closure area away from the pad (2012-09-18 to 2026-12-21); list of 2026-12-23T04:38:24Z.

## Leave-one-out (every other launch from the site)

| Launches | Read | Called, same area | Right | Mixed, same area | Near areas only: right | Near: mixed | No area shared or near |
|---|---|---|---|---|---|---|---|
| All vehicles | 744 | 312 | 295/312 (95%) | 116 | 95/102 (93%) | 27 | 187 |
| Kuaizhou, all | 38 | 19 | 18/19 (95%) | 1 | 3/4 (75%) | 0 | 14 |
| Soyuz-2, all | 39 | 18 | 16/18 (89%) | 8 | 2/3 (67%) | 1 | 9 |
| Long March, all | 461 | 207 | 199/207 (96%) | 98 | 51/55 (93%) | 23 | 78 |
| Kuaizhou-1A, Jiuquan | 22 | 14 | 14/14 (100%) | 1 | 0/0 | 0 | 7 |
| Kuaizhou-1A, Taiyuan | 3 | 1 | 0/1 (0%) | 0 | 1/1 (100%) | 0 | 1 |
| Kuaizhou-1A, Xichang | 5 | 2 | 2/2 (100%) | 0 | 0/0 | 0 | 3 |
| Kuaizhou-11, Jiuquan | 8 | 2 | 2/2 (100%) | 0 | 2/3 (67%) | 0 | 3 |
| Soyuz-2.1a, Baikonur | 10 | 8 | 8/8 (100%) | 0 | 1/1 (100%) | 0 | 1 |
| Soyuz-2.1a, Plesetsk | 5 | 1 | 0/1 (0%) | 2 | 0/0 | 1 | 1 |
| Soyuz-2.1a, Vostochny | 1 | 0 | 0/0 | 0 | 0/0 | 0 | 1 |
| Soyuz-2.1b, Baikonur | 2 | 0 | 0/0 | 0 | 0/0 | 0 | 2 |
| Soyuz-2.1b, Plesetsk | 13 | 2 | 2/2 (100%) | 6 | 1/2 (50%) | 0 | 3 |
| Soyuz-2.1b, Vostochny | 3 | 2 | 2/2 (100%) | 0 | 0/0 | 0 | 1 |
| Soyuz-2.1v, Plesetsk | 5 | 5 | 4/5 (80%) | 0 | 0/0 | 0 | 0 |
| Long March, Hainan commercial (Wenchang) | 29 | 15 | 15/15 (100%) | 2 | 6/6 (100%) | 2 | 4 |
| Long March, Jiuquan | 134 | 57 | 54/57 (95%) | 19 | 12/15 (80%) | 13 | 30 |
| Long March, Taiyuan | 94 | 41 | 38/41 (93%) | 0 | 21/22 (95%) | 5 | 26 |
| Long March, Wenchang | 46 | 24 | 24/24 (100%) | 2 | 7/7 (100%) | 3 | 10 |
| Long March, Xichang | 153 | 70 | 68/70 (97%) | 75 | 5/5 (100%) | 0 | 3 |
| Long March, Yangjiang (sea launch) | 1 | 0 | 0/0 | 0 | 0/0 | 0 | 1 |
| Long March, Yellow Sea (sea launch) | 4 | 0 | 0/0 | 0 | 0/0 | 0 | 4 |

## Earlier launches only (as a live call)

| Launches | Read | Called, same area | Right | Mixed, same area | Near areas only: right | Near: mixed | No area shared or near |
|---|---|---|---|---|---|---|---|
| All vehicles | 744 | 253 | 233/253 (92%) | 66 | 99/113 (88%) | 11 | 301 |
| Kuaizhou, all | 38 | 13 | 13/13 (100%) | 1 | 2/2 (100%) | 0 | 22 |
| Soyuz-2, all | 39 | 13 | 10/13 (77%) | 4 | 2/2 (100%) | 1 | 19 |
| Long March, all | 461 | 181 | 168/181 (93%) | 56 | 67/80 (84%) | 7 | 137 |
| Kuaizhou-1A, Jiuquan | 22 | 11 | 11/11 (100%) | 1 | 0/0 | 0 | 10 |
| Kuaizhou-1A, Taiyuan | 3 | 0 | 0/0 | 0 | 1/1 (100%) | 0 | 2 |
| Kuaizhou-1A, Xichang | 5 | 1 | 1/1 (100%) | 0 | 0/0 | 0 | 4 |
| Kuaizhou-11, Jiuquan | 8 | 1 | 1/1 (100%) | 0 | 1/1 (100%) | 0 | 6 |
| Soyuz-2.1a, Baikonur | 10 | 6 | 6/6 (100%) | 0 | 1/1 (100%) | 0 | 3 |
| Soyuz-2.1a, Plesetsk | 5 | 1 | 0/1 (0%) | 1 | 0/0 | 1 | 2 |
| Soyuz-2.1a, Vostochny | 1 | 0 | 0/0 | 0 | 0/0 | 0 | 1 |
| Soyuz-2.1b, Baikonur | 2 | 0 | 0/0 | 0 | 0/0 | 0 | 2 |
| Soyuz-2.1b, Plesetsk | 13 | 3 | 1/3 (33%) | 3 | 0/0 | 0 | 7 |
| Soyuz-2.1b, Vostochny | 3 | 1 | 1/1 (100%) | 0 | 0/0 | 0 | 2 |
| Soyuz-2.1v, Plesetsk | 5 | 2 | 2/2 (100%) | 0 | 1/1 (100%) | 0 | 2 |
| Long March, Hainan commercial (Wenchang) | 29 | 11 | 10/11 (91%) | 1 | 8/9 (89%) | 0 | 8 |
| Long March, Jiuquan | 134 | 45 | 40/45 (89%) | 10 | 19/28 (68%) | 1 | 50 |
| Long March, Taiyuan | 94 | 30 | 28/30 (93%) | 0 | 18/20 (90%) | 1 | 43 |
| Long March, Wenchang | 46 | 17 | 17/17 (100%) | 0 | 12/12 (100%) | 2 | 15 |
| Long March, Xichang | 153 | 78 | 73/78 (94%) | 45 | 10/11 (91%) | 3 | 16 |
| Long March, Yangjiang (sea launch) | 1 | 0 | 0/0 | 0 | 0/0 | 0 | 1 |
| Long March, Yellow Sea (sea launch) | 4 | 0 | 0/0 | 0 | 0/0 | 0 | 4 |

## Wrong calls (earlier launches only, same area)

20 wrong; 13 named a vehicle of the flown vehicle's own family.

| Launch | Site | Flew | Called | Earlier launches on its areas |
|---|---|---|---|---|
| 2013-07-15 | Jiuquan | LM-2C | LM-2D | 2 |
| 2015-03-30 | Xichang | LM-3C | LM-3B | 1 |
| 2016-06-12 | Xichang | LM-3C | LM-3B | 6 |
| 2020-12-09 | Xichang | LM-11 | LM-3C | 3 |
| 2022-09-26 | Taiyuan | LM-6 | Kuaizhou-1A | 1 |
| 2022-10-08 | Cape Canaveral | Falcon 9 | Atlas V | 1 |
| 2022-12-16 | Xichang | LM-11 | LM-2D | 1 |
| 2023-07-09 | Jiuquan | LM-2C | Ceres-1 | 1 |
| 2023-07-30 | Sriharikota | PSLV | LVM3 | 1 |
| 2023-08-03 | Jiuquan | LM-4C | LM-2C | 1 |
| 2023-10-15 | Jiuquan | LM-2D | Ceres-1 | 1 |
| 2023-12-21 | Plesetsk | Soyuz-2.1a | Soyuz-2.1b | 1 |
| 2025-01-17 | Jiuquan | LM-2D | LM-4C | 1 |
| 2025-05-17 | Jiuquan | Zhuque-2E | Zhuque-2 | 1 |
| 2025-07-03 | Xichang | LM-4C | LM-4B | 1 |
| 2025-12-03 | Jiuquan | Zhuque-3 | Zhuque-2E | 1 |
| 2026-03-23 | Plesetsk | Soyuz-2.1b | Soyuz-2.1v | 1 |
| 2026-03-25 | Taiyuan | LM-2D | LM-4B | 1 |
| 2026-08-24 | Plesetsk | Soyuz-2.1b | Soyuz-2.1a | 1 |
| 2026-09-23 | Hainan commercial (Wenchang) | LM-8A | LM-7A | 2 |

## Families: what the launches on a launch's areas flew (earlier only, same area)

### Kuaizhou

| Launch | Site | Flew | Areas | Earlier launches on them | Call |
|---|---|---|---|---|---|
| 2017-01-09 | Jiuquan | Kuaizhou-1A |  | none | no call |
| 2019-08-30 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x1 | right |
| 2019-11-13 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x2 | right |
| 2019-11-17 | Jiuquan | Kuaizhou-1A |  | none | no call |
| 2019-12-07 | Taiyuan | Kuaizhou-1A |  | none | no call |
| 2019-12-07 | Taiyuan | Kuaizhou-1A |  | none | no call |
| 2020-01-16 | Jiuquan | Kuaizhou-1A |  | none | no call |
| 2020-07-10 | Jiuquan | Kuaizhou-11 |  | none | no call |
| 2020-09-12 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x3 | right |
| 2021-09-27 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x4 | right |
| 2021-10-27 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x5 | right |
| 2021-11-24 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x6 | right |
| 2021-12-15 | Jiuquan | Kuaizhou-1A |  | none | no call |
| 2022-06-22 | Jiuquan | Kuaizhou-1A |  | none | no call |
| 2022-08-23 | Xichang | Kuaizhou-1A |  | none | no call |
| 2022-09-06 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x1 | right |
| 2022-09-24 | Taiyuan | Kuaizhou-1A | near | Kuaizhou-1A x1 | right |
| 2022-12-07 | Jiuquan | Kuaizhou-11 |  | none | no call |
| 2023-03-22 | Jiuquan | Kuaizhou-1A |  | none | no call |
| 2023-06-09 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x1 | right |
| 2023-07-20 | Jiuquan | Kuaizhou-1A | same | Ceres-1 x1, LM-2C x1 | no call |
| 2023-08-14 | Xichang | Kuaizhou-1A |  | none | no call |
| 2023-12-25 | Jiuquan | Kuaizhou-1A |  | none | no call |
| 2023-12-27 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x1 | right |
| 2024-01-05 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x2 | right |
| 2024-01-11 | Jiuquan | Kuaizhou-1A | same | Kuaizhou-1A x3 | right |
| 2024-05-21 | Jiuquan | Kuaizhou-11 |  | none | no call |
| 2024-09-20 | Xichang | Kuaizhou-1A |  | none | no call |
| 2024-12-04 | Xichang | Kuaizhou-1A |  | none | no call |
| 2025-03-01 | Jiuquan | Kuaizhou-1A |  | none | no call |
| 2025-07-31 | Xichang | Kuaizhou-1A | same | Kuaizhou-1A x1 | right |
| 2025-12-05 | Jiuquan | Kuaizhou-1A |  | none | no call |
| 2025-12-13 | Jiuquan | Kuaizhou-11 |  | none | no call |
| 2026-03-16 | Jiuquan | Kuaizhou-11 |  | none | no call |
| 2026-06-17 | Jiuquan | Kuaizhou-11 |  | none | no call |
| 2026-09-17 | Jiuquan | Kuaizhou-11 | near | Kuaizhou-11 x1 | right |
| 2026-12-02 | Jiuquan | Kuaizhou-11 | same | Kuaizhou-11 x1 | right |
| 2026-12-21 | Jiuquan | Kuaizhou-1A |  | none | no call |

### Soyuz-2

| Launch | Site | Flew | Areas | Earlier launches on them | Call |
|---|---|---|---|---|---|
| 2019-07-10 | Plesetsk | Soyuz-2.1v |  | none | no call |
| 2022-02-05 | Plesetsk | Soyuz-2.1a |  | none | no call |
| 2023-03-29 | Plesetsk | Soyuz-2.1v | near | Soyuz-2.1v x1 | right |
| 2023-08-23 | Baikonur | Soyuz-2.1a |  | none | no call |
| 2023-10-27 | Plesetsk | Soyuz-2.1b |  | none | no call |
| 2023-11-25 | Plesetsk | Soyuz-2.1b |  | none | no call |
| 2023-12-01 | Baikonur | Soyuz-2.1a | same | Soyuz-2.1a x1 | right |
| 2023-12-16 | Baikonur | Soyuz-2.1b |  | none | no call |
| 2023-12-21 | Plesetsk | Soyuz-2.1a | same | Soyuz-2.1b x1 | wrong |
| 2023-12-27 | Plesetsk | Soyuz-2.1v | same | Soyuz-2.1v x2 | right |
| 2024-02-09 | Plesetsk | Soyuz-2.1v | same | Soyuz-2.1v x3 | right |
| 2024-02-15 | Baikonur | Soyuz-2.1a |  | none | no call |
| 2024-02-29 | Vostochny | Soyuz-2.1b |  | none | no call |
| 2024-03-23 | Baikonur | Soyuz-2.1a | same | Soyuz-2.1a x1 | right |
| 2024-05-16 | Plesetsk | Soyuz-2.1b | same | Soyuz-2.1b x1, Soyuz-2.1a x1 | no call |
| 2024-05-30 | Baikonur | Soyuz-2.1a | same | Soyuz-2.1a x2 | right |
| 2024-09-11 | Baikonur | Soyuz-2.1a | same | Soyuz-2.1a x1 | right |
| 2024-10-31 | Plesetsk | Soyuz-2.1a | same | Soyuz-2.1b x2, Soyuz-2.1a x1 | no call |
| 2024-11-29 | Vostochny | Soyuz-2.1a |  | none | no call |
| 2024-12-04 | Plesetsk | Soyuz-2.1b | same | Soyuz-2.1b x1 | right |
| 2025-02-05 | Plesetsk | Soyuz-2.1v |  | none | no call |
| 2025-03-02 | Plesetsk | Soyuz-2.1b |  | none | no call |
| 2025-04-08 | Baikonur | Soyuz-2.1a | same | Soyuz-2.1a x4 | right |
| 2025-05-23 | Plesetsk | Soyuz-2.1b |  | none | no call |
| 2025-07-03 | Baikonur | Soyuz-2.1a |  | none | no call |
| 2025-07-25 | Vostochny | Soyuz-2.1b | same | Soyuz-2.1b x1 | right |
| 2025-08-20 | Baikonur | Soyuz-2.1b |  | none | no call |
| 2025-09-13 | Plesetsk | Soyuz-2.1b |  | none | no call |
| 2025-11-27 | Baikonur | Soyuz-2.1a | same | Soyuz-2.1a x1 | right |
| 2025-12-25 | Plesetsk | Soyuz-2.1a | near | Soyuz-2.1b x2, Soyuz-2.1a x2 | no call |
| 2025-12-28 | Vostochny | Soyuz-2.1b |  | none | no call |
| 2026-02-05 | Plesetsk | Soyuz-2.1b |  | none | no call |
| 2026-03-23 | Plesetsk | Soyuz-2.1b | same | Soyuz-2.1v x1 | wrong |
| 2026-04-03 | Plesetsk | Soyuz-2.1a |  | none | no call |
| 2026-04-16 | Plesetsk | Soyuz-2.1b |  | none | no call |
| 2026-07-14 | Baikonur | Soyuz-2.1a | near | Soyuz-2.1a x1 | right |
| 2026-07-19 | Plesetsk | Soyuz-2.1b | same | Soyuz-2.1v x1, Soyuz-2.1b x1 | no call |
| 2026-08-24 | Plesetsk | Soyuz-2.1b | same | Soyuz-2.1a x1 | wrong |
| 2026-09-17 | Plesetsk | Soyuz-2.1b | same | Soyuz-2.1a x1, Soyuz-2.1b x1 | no call |

## Drop distances, where no earlier launch shares an area (earlier launches only)

| Tolerance | Launches with a match | Mixed (no call) | Right, before 2023 | Right, 2023 on | Right, all |
|---|---|---|---|---|---|
| 3 NM | 58 | 18 | 10/16 (62%) | 20/24 (83%) | 30/40 (75%) |
| 5 NM | 83 | 21 | 16/25 (64%) | 34/37 (92%) | 50/62 (81%) |
| 10 NM | 104 | 30 | 23/33 (70%) | 37/41 (90%) | 60/74 (81%) |
| 15 NM | 126 | 37 | 25/37 (68%) | 48/52 (92%) | 73/89 (82%) |
| 20 NM | 139 | 50 | 25/36 (69%) | 47/53 (89%) | 72/89 (81%) |

Chosen: 10 NM (repeats.DROP_TOL_NM is 10).

| Family | Launches with a match | Mixed (no call) | Right |
|---|---|---|---|
| Kuaizhou | 5 | 0 | 5/5 (100%) |
| Soyuz-2 | 1 | 0 | 1/1 (100%) |
| Long March | 84 | 28 | 44/56 (79%) |
| Every other vehicle | 14 | 2 | 10/12 (83%) |

Family launches read by drop distances:

| Launch | Site | Flew | Earlier launches at the same distances | Call |
|---|---|---|---|---|
| 2020-01-16 | Jiuquan | Kuaizhou-1A | Kuaizhou-1A x3 | right |
| 2022-09-24 | Taiyuan | Kuaizhou-1A | Kuaizhou-1A x1 | right |
| 2023-12-25 | Jiuquan | Kuaizhou-1A | Kuaizhou-1A x5 | right |
| 2024-05-21 | Jiuquan | Kuaizhou-11 | Kuaizhou-11 x1 | right |
| 2025-12-25 | Plesetsk | Soyuz-2.1a | Soyuz-2.1a x1 | right |
| 2026-12-21 | Jiuquan | Kuaizhou-1A | Kuaizhou-1A x1 | right |

Wrong calls by drop distances: 14.

| Launch | Site | Flew | Called |
|---|---|---|---|
| 2016-09-15 | Jiuquan | LM-2F | LM-4B |
| 2018-01-09 | Taiyuan | LM-2D | LM-4C |
| 2019-09-25 | Jiuquan | LM-2D | LM-4B |
| 2020-01-15 | Taiyuan | LM-2D | LM-4B |
| 2020-09-21 | Jiuquan | LM-4B | LM-2D |
| 2021-01-29 | Jiuquan | LM-4C | LM-2D |
| 2021-10-14 | Taiyuan | LM-2D | LM-4C |
| 2022-06-02 | Xichang | LM-2C | LM-3B |
| 2022-07-27 | Jiuquan | Lijian-1 | Ceres-1 |
| 2022-12-14 | Jiuquan | Zhuque-2 | LM-2C |
| 2025-09-09 | Wenchang | LM-7A | LM-5 |
| 2025-12-09 | Jiuquan | LM-4B | LM-4C |
| 2025-12-23 | Jiuquan | LM-12A | LM-4C |
| 2026-03-27 | Jiuquan | LM-2C | Zhuque-2 |

## By how many earlier launches shared the area (earlier only, same area)

| Earlier launches | Called | Right |
|---|---|---|
| 1 | 116 | 100/116 (86%) |
| 2+ | 137 | 133/137 (97%) |

