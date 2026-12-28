# Soyuz-2.1a, 2.1b and 2.1v at Plesetsk: can closures tell them apart? (23 Dec 2026)

No. The vehicle call for a listed launch ([vehicle-call.md](vehicle-call.md)) is often wrong or absent for these three,
which share areas. Here window length, time of day, pad, orbit and payload series are tried as inputs beside the areas.
None that Launch can read before liftoff beats the call as it stands, so nothing changes.

From `tools/backtest_soyuz.py` on the site's launch list of 23 Dec 2026 (stored copies only, no request).

## Findings

- **Few launches to learn from.** 78 Soyuz-2 launches from Plesetsk since 2012 (49 on the 2.1b, 16 on the 2.1a, 13 on
  the 2.1v), 23 of them with a stored closure area, 21 of those since 2023.
- **The call as it stands** (shared areas, then drop distances, each launch read from earlier ones alone): 4 of 7 right.
  Those calls carry the rate of all sites (81% or more), so at Plesetsk they claim more than they have shown.
- **The orbit tells them apart best, but only when it is known to half a degree.** With the inclination that flew and
  the time of day, 6 of 7 calls right on the launches with an area, and 7 of 8 on all launches since 2023. That is a ceiling: the
  inclination that flew is not known beforehand. Known to 1 degree the same rule gives 6 of 8, to 2 degrees 3 of 5. The
  pairs that need telling apart lie close: Molniya orbits at 62.8 degrees flew on the 2.1a and at 63.8 on the 2.1b,
  and sun-synchronous launches at 96.6 to 98.6 flew on all three.
- **With the inclination Launch reads from the areas**, 1 of 2 right. The areas gave a corrected reading for only 9 of
  the 23 launches, with a range 1.6 to 2.7 degrees wide, which holds more than one variant.
- **Time of day alone:** 1 call in 21 launches since 2023 with an area. The 2.1v flew between 12:30
  and 20:30 UTC until March 2023, then at 07:03 twice and at 03:59.
- **Window length:** no call at all on a launch with an area; stored windows are mostly 2 hours whatever the variant.
- **Pad:** all three fly from LC43/4, and the 2.1a and 2.1b from LC43/3 too, so it never settles a launch. Notices do not name it.
- **Payload series:** 12 of 12 right, all of them 2.1b (GLONASS, Rassvet). The series comes from the schedule, which names
  the vehicle as well, so it adds nothing on a launch the schedule names; the military launches carry no series.
- **Other settings change nothing:** 1 to 4 hours for the time of day and 1 to 3 earlier launches needed gave the
  areas' own reading at best 3 of 4.
- **What could change this:** a corrected inclination good to half a degree at Plesetsk, or more launches with stored areas.

"Right of called" counts only launches where the rule made a call. The last column counts the calls on launches that
flew a 2.1a or 2.1v, since naming the 2.1b every time is right for 16 of the 25 launches since 2023.

Launch list of 2026-12-23T19:46:22Z: 78 Soyuz-2 launches from Plesetsk (2012-11-14 to 2026-12-03).

| Variant | Launches | With a closure area | With a stored window | Since 2023 | Since, with an area |
|---|---|---|---|---|---|
| Soyuz-2.1a | 16 | 5 | 4 | 5 | 4 |
| Soyuz-2.1b | 49 | 13 | 9 | 16 | 13 |
| Soyuz-2.1v | 13 | 5 | 6 | 4 | 4 |

## Earlier launches only, as a live call: every launch

| Rule | Right of called, of launches read | Before 2023 | Since 2023 | Since, 2.1a and 2.1v flown |
|---|---|---|---|---|
| the variant flown most (baseline) | 47/77 (61%) of 78 | 31/52 (60%) of 53 | 16/25 (64%) of 25 | 0 right, 9 wrong |
| inclination | 33/36 (92%) of 78 | 25/27 (93%) of 53 | 8/9 (89%) of 25 | 2 right, 0 wrong |
| hour | 7/9 (78%) of 78 | 6/8 (75%) of 53 | 1/1 (100%) of 25 | 0 right, 0 wrong |
| window | 0/1 (0%) of 78 | 0/1 (0%) of 53 | 0/0 of 25 | 0 right, 0 wrong |
| series | 12/12 (100%) of 78 | 5/5 (100%) of 53 | 7/7 (100%) of 25 | 0 right, 0 wrong |
| inclination + hour | 17/20 (85%) of 78 | 10/12 (83%) of 53 | 7/8 (88%) of 25 | 3 right, 0 wrong |
| inclination + pad | 30/33 (91%) of 78 | 23/25 (92%) of 53 | 7/8 (88%) of 25 | 2 right, 0 wrong |
| inclination + series | 32/35 (91%) of 78 | 23/25 (92%) of 53 | 9/10 (90%) of 25 | 2 right, 0 wrong |
| hour + pad | 7/9 (78%) of 78 | 6/8 (75%) of 53 | 1/1 (100%) of 25 | 0 right, 0 wrong |
| hour + series | 8/10 (80%) of 78 | 5/7 (71%) of 53 | 3/3 (100%) of 25 | 0 right, 0 wrong |
| window + pad | 0/1 (0%) of 78 | 0/1 (0%) of 53 | 0/0 of 25 | 0 right, 0 wrong |
| window + series | 0/1 (0%) of 78 | 0/1 (0%) of 53 | 0/0 of 25 | 0 right, 0 wrong |
| pad + series | 10/10 (100%) of 78 | 5/5 (100%) of 53 | 5/5 (100%) of 25 | 0 right, 0 wrong |
| inclination + hour + pad | 11/14 (79%) of 78 | 9/11 (82%) of 53 | 2/3 (67%) of 25 | 2 right, 0 wrong |
| inclination + hour + series | 9/11 (82%) of 78 | 4/5 (80%) of 53 | 5/6 (83%) of 25 | 3 right, 0 wrong |
| inclination + pad + series | 28/31 (90%) of 78 | 21/23 (91%) of 53 | 7/8 (88%) of 25 | 2 right, 0 wrong |
| hour + pad + series | 6/8 (75%) of 78 | 5/7 (71%) of 53 | 1/1 (100%) of 25 | 0 right, 0 wrong |
| window + pad + series | 0/1 (0%) of 78 | 0/1 (0%) of 53 | 0/0 of 25 | 0 right, 0 wrong |
| inclination + hour + pad + series | 6/8 (75%) of 78 | 4/5 (80%) of 53 | 2/3 (67%) of 25 | 2 right, 0 wrong |
| inclination + hour, the inclination known to 1 deg | 18/23 (78%) of 78 | 11/14 (79%) of 53 | 7/9 (78%) of 25 | 2 right, 1 wrong |
| inclination + hour, the inclination known to 2 deg | 11/17 (65%) of 78 | 8/12 (67%) of 53 | 3/5 (60%) of 25 | 1 right, 1 wrong |

13 of the 31 sets of inputs made no call and are left out.

## Earlier launches only, as a live call: launches with a closure area

| Rule | Right of called, of launches read | Before 2023 | Since 2023 | Since, 2.1a and 2.1v flown |
|---|---|---|---|---|
| the variant flown most (baseline) | 13/23 (57%) of 23 | 0/2 (0%) of 2 | 13/21 (62%) of 21 | 0 right, 8 wrong |
| current call: shared areas, then drop distances | 4/7 (57%) of 23 | 0/0 of 2 | 4/7 (57%) of 21 | 3 right, 1 wrong |
| inclination | 6/8 (75%) of 23 | 0/1 (0%) of 2 | 6/7 (86%) of 21 | 2 right, 0 wrong |
| hour | 1/1 (100%) of 23 | 0/0 of 2 | 1/1 (100%) of 21 | 0 right, 0 wrong |
| series | 4/4 (100%) of 23 | 0/0 of 2 | 4/4 (100%) of 21 | 0 right, 0 wrong |
| inclination + hour | 6/7 (86%) of 23 | 0/0 of 2 | 6/7 (86%) of 21 | 3 right, 0 wrong |
| inclination + pad | 6/8 (75%) of 23 | 0/1 (0%) of 2 | 6/7 (86%) of 21 | 2 right, 0 wrong |
| inclination + series | 6/8 (75%) of 23 | 0/1 (0%) of 2 | 6/7 (86%) of 21 | 2 right, 0 wrong |
| hour + pad | 1/1 (100%) of 23 | 0/0 of 2 | 1/1 (100%) of 21 | 0 right, 0 wrong |
| hour + series | 3/3 (100%) of 23 | 0/0 of 2 | 3/3 (100%) of 21 | 0 right, 0 wrong |
| pad + series | 3/3 (100%) of 23 | 0/0 of 2 | 3/3 (100%) of 21 | 0 right, 0 wrong |
| inclination + hour + pad | 2/3 (67%) of 23 | 0/0 of 2 | 2/3 (67%) of 21 | 2 right, 0 wrong |
| inclination + hour + series | 5/6 (83%) of 23 | 0/0 of 2 | 5/6 (83%) of 21 | 3 right, 0 wrong |
| inclination + pad + series | 5/7 (71%) of 23 | 0/1 (0%) of 2 | 5/6 (83%) of 21 | 2 right, 0 wrong |
| hour + pad + series | 1/1 (100%) of 23 | 0/0 of 2 | 1/1 (100%) of 21 | 0 right, 0 wrong |
| inclination + hour + pad + series | 2/3 (67%) of 23 | 0/0 of 2 | 2/3 (67%) of 21 | 2 right, 0 wrong |
| read + hour | 1/2 (50%) of 23 | 0/0 of 2 | 1/2 (50%) of 21 | 1 right, 1 wrong |
| read + hour + pad | 1/2 (50%) of 23 | 0/0 of 2 | 1/2 (50%) of 21 | 1 right, 1 wrong |
| read + hour + series | 1/2 (50%) of 23 | 0/0 of 2 | 1/2 (50%) of 21 | 1 right, 1 wrong |
| read + hour + pad + series | 1/2 (50%) of 23 | 0/0 of 2 | 1/2 (50%) of 21 | 1 right, 1 wrong |
| inclination + hour, the inclination known to 1 deg | 6/8 (75%) of 23 | 0/0 of 2 | 6/8 (75%) of 21 | 2 right, 1 wrong |
| inclination + hour, the inclination known to 2 deg | 3/5 (60%) of 23 | 0/0 of 2 | 3/5 (60%) of 21 | 1 right, 1 wrong |

29 of the 47 sets of inputs made no call and are left out.

## Leave one out: every launch

| Rule | Right of called, of launches read | Before 2023 | Since 2023 | Since, 2.1a and 2.1v flown |
|---|---|---|---|---|
| inclination | 34/35 (97%) of 78 | 27/28 (96%) of 53 | 7/7 (100%) of 25 | 1 right, 0 wrong |
| hour | 2/2 (100%) of 78 | 1/1 (100%) of 53 | 1/1 (100%) of 25 | 0 right, 0 wrong |
| series | 16/16 (100%) of 78 | 7/7 (100%) of 53 | 9/9 (100%) of 25 | 0 right, 0 wrong |
| inclination + hour | 33/36 (92%) of 78 | 23/25 (92%) of 53 | 10/11 (91%) of 25 | 4 right, 0 wrong |
| inclination + window | 0/1 (0%) of 78 | 0/1 (0%) of 53 | 0/0 of 25 | 0 right, 0 wrong |
| inclination + pad | 33/34 (97%) of 78 | 26/27 (96%) of 53 | 7/7 (100%) of 25 | 1 right, 0 wrong |
| inclination + series | 37/38 (97%) of 78 | 27/28 (96%) of 53 | 10/10 (100%) of 25 | 1 right, 0 wrong |
| hour + pad | 3/3 (100%) of 78 | 1/1 (100%) of 53 | 2/2 (100%) of 25 | 0 right, 0 wrong |
| hour + series | 8/8 (100%) of 78 | 4/4 (100%) of 53 | 4/4 (100%) of 25 | 0 right, 0 wrong |
| pad + series | 16/16 (100%) of 78 | 7/7 (100%) of 53 | 9/9 (100%) of 25 | 0 right, 0 wrong |
| inclination + hour + pad | 20/23 (87%) of 78 | 18/20 (90%) of 53 | 2/3 (67%) of 25 | 2 right, 0 wrong |
| inclination + hour + series | 22/25 (88%) of 78 | 15/17 (88%) of 53 | 7/8 (88%) of 25 | 4 right, 0 wrong |
| inclination + window + pad | 0/1 (0%) of 78 | 0/1 (0%) of 53 | 0/0 of 25 | 0 right, 0 wrong |
| inclination + pad + series | 35/36 (97%) of 78 | 25/26 (96%) of 53 | 10/10 (100%) of 25 | 1 right, 0 wrong |
| hour + pad + series | 2/2 (100%) of 78 | 1/1 (100%) of 53 | 1/1 (100%) of 25 | 0 right, 0 wrong |
| inclination + hour + pad + series | 13/16 (81%) of 78 | 11/13 (85%) of 53 | 2/3 (67%) of 25 | 2 right, 0 wrong |

15 of the 31 sets of inputs made no call and are left out.

## Leave one out: launches with a closure area

| Rule | Right of called, of launches read | Before 2023 | Since 2023 | Since, 2.1a and 2.1v flown |
|---|---|---|---|---|
| inclination | 5/6 (83%) of 23 | 0/1 (0%) of 2 | 5/5 (100%) of 21 | 1 right, 0 wrong |
| hour | 1/1 (100%) of 23 | 0/0 of 2 | 1/1 (100%) of 21 | 0 right, 0 wrong |
| series | 6/6 (100%) of 23 | 0/0 of 2 | 6/6 (100%) of 21 | 0 right, 0 wrong |
| inclination + hour | 7/8 (88%) of 23 | 0/0 of 2 | 7/8 (88%) of 21 | 3 right, 0 wrong |
| inclination + pad | 5/6 (83%) of 23 | 0/1 (0%) of 2 | 5/5 (100%) of 21 | 1 right, 0 wrong |
| inclination + series | 7/8 (88%) of 23 | 0/1 (0%) of 2 | 7/7 (100%) of 21 | 1 right, 0 wrong |
| hour + pad | 1/1 (100%) of 23 | 0/0 of 2 | 1/1 (100%) of 21 | 0 right, 0 wrong |
| hour + series | 4/4 (100%) of 23 | 0/0 of 2 | 4/4 (100%) of 21 | 0 right, 0 wrong |
| pad + series | 6/6 (100%) of 23 | 0/0 of 2 | 6/6 (100%) of 21 | 0 right, 0 wrong |
| inclination + hour + pad | 2/3 (67%) of 23 | 0/0 of 2 | 2/3 (67%) of 21 | 2 right, 0 wrong |
| inclination + hour + series | 6/7 (86%) of 23 | 0/0 of 2 | 6/7 (86%) of 21 | 3 right, 0 wrong |
| inclination + pad + series | 7/8 (88%) of 23 | 0/1 (0%) of 2 | 7/7 (100%) of 21 | 1 right, 0 wrong |
| hour + pad + series | 1/1 (100%) of 23 | 0/0 of 2 | 1/1 (100%) of 21 | 0 right, 0 wrong |
| inclination + hour + pad + series | 2/3 (67%) of 23 | 0/0 of 2 | 2/3 (67%) of 21 | 2 right, 0 wrong |
| read + hour | 0/2 (0%) of 23 | 0/0 of 2 | 0/2 (0%) of 21 | 0 right, 1 wrong |
| read + series | 2/3 (67%) of 23 | 0/0 of 2 | 2/3 (67%) of 21 | 0 right, 1 wrong |
| read + hour + pad | 0/2 (0%) of 23 | 0/0 of 2 | 0/2 (0%) of 21 | 0 right, 1 wrong |
| read + hour + series | 0/1 (0%) of 23 | 0/0 of 2 | 0/1 (0%) of 21 | 0 right, 0 wrong |
| read + pad + series | 2/3 (67%) of 23 | 0/0 of 2 | 2/3 (67%) of 21 | 0 right, 1 wrong |
| read + hour + pad + series | 0/1 (0%) of 23 | 0/0 of 2 | 0/1 (0%) of 21 | 0 right, 0 wrong |

27 of the 47 sets of inputs made no call and are left out.

## Each launch with a closure area

| Launch | Flew | Inclination | Read from areas | Hour (UTC) | Window, h | Pad | Current call | inclination + hour | read + hour |
|---|---|---|---|---|---|---|---|---|---|
| 2019-07-10 | 2.1v | 97.88 | none | 17.2 |  | LC43/4 | none | none | none |
| 2022-02-05 | 2.1a | 67.09 | none | 7.0 |  | LC43/4 | none | none | none |
| 2023-03-29 | 2.1v | 96.46 | none | 19.9 |  | LC43/4 | none | none | none |
| 2023-10-27 | 2.1b | 67.14 | none | 6.1 |  | LC43/3 | none | none | none |
| 2023-11-25 | 2.1b | 96.63 | none | 21.0 |  | LC43/4 | none | 2.1v | none |
| 2023-12-21 | 2.1a | 97.56 | 96.7 (95.8-97.7) | 8.8 |  | LC43/4 | 2.1b | 2.1a | 2.1a |
| 2023-12-27 | 2.1v | 96.75 | 97.0 (95.9-98.2) | 7.0 |  | LC43/4 | 2.1v | none | 2.1a |
| 2024-02-09 | 2.1v | 96.76 | 96.8 (96.0-97.6) | 6.0 | 2.0 | LC43/4 | 2.1v | none | none |
| 2024-05-16 | 2.1b | 98.59 | 97.3 (96.3-98.2) | 20.0 | 3.0 | LC43/4 | none | none | none |
| 2024-10-31 | 2.1a | 97.57 | 97.0 (95.7-98.4) | 7.0 | 2.0 | LC43/4 | none | 2.1a | none |
| 2024-12-04 | 2.1b | 67.14 | none | 18.0 | 2.0 | LC43/4 | 2.1b | none | none |
| 2025-02-05 | 2.1v | 81.99 | none | 3.0 | 2.0 | LC43/4 | none | none | none |
| 2025-03-02 | 2.1b | 64.85 | none | 22.0 | 2.0 | LC43/3 | none | 2.1b | none |
| 2025-05-23 | 2.1b | 72.98 | none | 8.0 | 2.0 | LC43/4 | none | none | none |
| 2025-09-13 | 2.1b | 64.76 | none | 2.5 | 1.0 | LC43/3 | none | none | none |
| 2025-12-25 | 2.1a | 97.97 | 97.1 (96.1-98.0) | 14.2 |  | LC43/4 | 2.1a | none | none |
| 2026-02-05 | 2.1b | 96.64 | none | 15.0 | 7.0 | LC43/4 | none | none | none |
| 2026-03-23 | 2.1b | 82.3 | 81.9 (81.1-82.7) | 17.4 |  | LC43/4 | 2.1v | none | none |
| 2026-04-03 | 2.1a | 62.79 | none | 6.5 |  | LC43/4 | none | 2.1a | none |
| 2026-04-16 | 2.1b | 96.95 | 96.0 (95.2-96.8) | 23.3 |  | LC43/4 | none | none | none |
| 2026-07-19 | 2.1b | 82.3 | 81.9 (81.1-82.7) | 17.8 |  | LC43/4 | none | none | none |
| 2026-08-24 | 2.1b | 64.73 | none | 2.7 |  | LC43/3 | 2.1a | 2.1b | none |
| 2026-09-17 | 2.1b | 64.78 | none | 16.8 |  | LC43/3 | none | 2.1b | none |

