# Orbits flown from a site, counted within a degree (launch-1.50, 21 Dec 2026)

Where a pad's charted history is thin, an area fits a launch in place when it lies on the launch azimuth (+-5 degrees)
of an inclination flown from the site five or more times (`live.flown_inclinations`, `live.place_test`). The same list
picks the orbits for a far area under the launch's ground track (`live.track_orbits`). Until this version the count was
made in half-degree bins.

## The miss

USSF-321, Falcon 9 from Vandenberg, flew at 02:10:58Z on 14 Dec 2026. Mexico's B5396/26 and B5399/26, "REENTRY OF
ROCKET SPACEX TH-4 STAGE 1", were held nine days ahead and their windows held the lift-off, but neither was tied. The
areas bear 169 degrees from the pad, an orbit of about 81 degrees. Ten launches had flown 80 to 81.5 degrees from there,
but the half-degree bins held 3, 3 and 4 of them, and none reached five.

## The rule

An inclination (to 0.5 degree) counts where GCAT shows five or more orbital launches from within 30 NM of the pad at
inclinations within 1 degree of it (`live.FLOWN_NEAR`). Five is unchanged.

## Back-test

`tools/backtest_flown_near.py --release DIR` matches every stored FAA NMS notice (the release `ledger` copy of
`nms-closures.json`, 747 notices, 679 areas, read 21 Dec 2026) to the 920 launches Launch Library 2 lists as flown, as
though they were the schedule, once with each count.

| Pairs placed (time and place, or by track) | Half-degree bins | Within 1 degree |
|---|---|---|
| All | 108 | 120 |
| Gained | | 12 |
| Lost | | 0 |

The 12 gained pairs, read by hand against the notices' texts:

| Launch | Notice | Read |
|---|---|---|
| USSF-266, Falcon 9, 24 Nov | B4503/26, B4504/26 (Mexico, "REENTRY OF ROCKET SPACEX USFF266-TH3 STAGE 1") | right |
| | A1483/26 NTTT ("SPACE DEBRIS RETURN OF SPACEX USSF266-TH3") | right |
| USSF-321, Falcon 9, 14 Dec | B5396/26, B5399/26 (Mexico, "SPACEX TH-4 STAGE 1") | right |
| | A1580/26, A1599/26 NTTT ("SPACE DEBRIS RETURN OF SPACEX TH-4"), B5992/26 NZZO and W4327/26 SCIZ (the same return's Auckland and Santiago areas) | right |
| Amazon Leo LE-04, Ariane 64, 24 Nov | R3515/26 SOOO ("ARIANE 6 VA 271 LAUNCH"), 50 NM from the pad | right |
| | C1096/26 EPWW, a Polish warning of space debris reentry that names no launch | wrong |
| USSF-491, Falcon 9, 17 Dec | W1710/26 ZWUQ, a restriction area in western China | wrong |

10 right, 2 wrong. Both wrong ones are far areas placed by the ground-track rule, which now reads more orbits; an area
tied that way is shown beside the launch and still says only that it coincides in time and place.

## Limits

- One store of FAA NMS notices (from late November 2026), so the count is small and mostly Vandenberg and Kourou.
- "Right" is read from each notice's own text; GCAT has no orbit yet for USSF-321 and USSF-491.
- Frozen predictions are not rewritten: the change counts for launches read from launch-1.50 on.
