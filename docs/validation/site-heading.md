# A closure's bearing against the headings its site has flown (launch-1.71)

`tools/backtest_site_heading.py`, run 24 Dec 2026 on `history/nfc.json` (NotamForChina, pinned), `history/ledger.json`
(GCAT) and the site's own `data/nms-closures.json` and `data/launches.json` of that day.

A closure with no listed launch names a site where its areas fit one launch from there (`launch/unlisted.py` `fits()`).
Until now that meant only that the areas lay within 90 degrees of one another, so a single area always passed. Each area
more than 50 NM from the pad must now also lie within `HEADING_DEG`, 25 degrees, of a heading flown from the site: the
launch azimuths, both branches, of every inclination GCAT shows flown to orbit from within 100 NM. One launch on a
heading is enough.

## Real launches

The angle from each launch's farthest-off area to the nearest flown heading, launches from Jiuquan, Xichang, Taiyuan and
Wenchang with an area past 50 NM:

| Headings from | Launches | 50% | 95% | 99% | Most | Over 25 deg |
|---|---|---|---|---|---|---|
| every other launch (this one left out) | 386 | 1.6 | 6.6 | 10.7 | 12.0 | 0 |
| only the launches before it | 385 | 2.1 | 9.0 | 36.8 | 70.0 | 4 |

The second row shows the cost: the first launch on a new heading would read Unclear. The four are Wenchang's first Long
March 5 (3 Nov 2016), a Taiyuan Long March 6 (13 Nov 2019), Xichang's Long March 3B of 6 Dec 2020 and Wenchang's first
Long March 8 (22 Dec 2020). None since.

## Stored notices

Every notice kept since 19 Nov 2026, replayed every 12 hours with no schedule, so the closures of launches that flew are
rows too: 45 rows name a site. 39 keep it, among them all 9 with a launch from the site in a window. 6 now read Unclear,
none with a launch, all of them near Jiuquan:

| Window opens | Areas | Bearing from Jiuquan | Off the nearest flown heading |
|---|---|---|---|
| 1 Dec 02:15Z | A6238/26 ZLHW, A6239/26 ZWUQ | 211, 262 | 69 |
| 7 Dec 02:08Z | A6382/26 ZXXX | 270 | 77 |
| 7 Dec 07:22Z | A6383/26 ZXXX | 270 | 77 |
| 23 Dec 05:50Z | A6636/26 ZLHW, then with A6669/26 ZLHW (2 rows) | 238 | 45 |
| 24 Dec 08:20Z | A6679/26 and A6678/26 ZLHW | 238, 237 | 45 |

Five Jiuquan launches in the History list carry a notice on bearings 248 to 262, each joined by its window alone.
NotamForChina, which lists a launch's own notices, has none there for any Jiuquan launch.

## What it does not catch

The test only helps where a site has left headings unflown. Within 25 degrees of a flown heading lie 71 per cent of all
bearings from Jiuquan, about 69 from Xichang, Wenchang and the Cape, but 97 from Taiyuan and 99 from Vandenberg, where it
takes out next to nothing.

A6149/26 ZBPE and A6150/26 ZWUQ (27 Nov 2026, 04:59Z) lie on bearings 279 and 280 from Taiyuan. No launch flew in their
window, but the row keeps the site: Taiyuan has flown west to 142-degree orbits since January 2026 (Yaogan 50-01 to
50-05), whose notices lie on 254 to 256 and whose heading from the pad is near 270. A Taiyuan flight GCAT lists as a
DF-27 test (25 Feb 2023, site uncertain) also had areas on 279 to 285. A limit tight enough to take the pair out, under
10 degrees, would take out real launches as well.

GCAT gives no heading for a missile, so a missile test on a heading no launch to orbit has flown reads Unclear. Of the
missile tests with a notice within 450 NM, Vandenberg's lay up to 21 degrees off and Plesetsk's under 15, inside the limit.
The Yellow Sea launches are left out of the test: their position moves, so a bearing from one point says little.
