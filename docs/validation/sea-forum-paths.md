# Sea warnings and forum notices in flown launches' paths (launch-1.85, 26 Dec 2026)

Until launch-1.85, the sea and coastal warnings (`history/sea_warnings.json`) and the NOTAM texts quoted on two forums
(`history/nsf_notams.json`, `nk_notams.json`) were drawn on a flown launch's History record, but the path estimate did
not read their areas. Since launch-1.85 it reads the areas of the ones Russia issued. Other states' warnings and
notices are still drawn and listed only. Scheduled launches are unchanged, because both sources join only launches
that GCAT lists as flown.

## How the test was run

`python tools/backtest_sea_paths.py run STATE_DIR --out ROWS.json`, then `report ROWS.json`. The tool rebuilt the
History list from the stored run of 26 Dec 2026 20:52 UTC (the private archive's `state` lane) ten times, with the
switches in `launch/catalog.py` set five ways: no such areas, both sources, sea warnings alone, forum notices alone,
and both sources limited to the notices Russia issued. Each setting was built twice. The first build estimated each
flown launch's path with its own inclination, as History does. The second withheld the launch's own inclination
(leave-one-out), so its path came from its areas and from the inclination of the last launch of its programme or
vehicle from the site before it.

Each path was scored by the rule `data/scores.json` uses for paths. The path's heading at its end has to lie within
5 degrees of the heading over the ground that GCAT's flown inclination gives at that point (`doctrine/predictions.md`,
"Flight path"). The counts below cover only the flown launches to orbit that carry such areas, because no other
launch's own areas change.

## Results with the launch's own inclination withheld

| Areas added | n | Within 5 deg before | Within 5 deg after | Median end error before / after |
|---|---|---|---|---|
| Sea warnings and forum notices of every state | 982 | 668 (68%) | 584 (59%) | 2.9 / 3.5 |
| Sea warnings alone | 459 | 326 (71%) | 257 (56%) | 2.9 / 4.1 |
| Forum notices alone | 635 | 418 (66%) | 407 (64%) | 2.4 / 2.8 |
| Sea warnings and forum notices that Russia issued | 62 | 24 (39%) | 48 (77%) | 8.4 / 2.3 |

With every state's warnings the paths got worse, mostly at Cape Canaveral, Kennedy and Vandenberg. There the US
warnings cover several launches' debris areas and backup days, and they drew straight paths off the ascent line
(161 of the 171 paths that fell outside 5 degrees came from those three sites). The Russian notices
moved 49 of 62 paths: 37 came nearer and 12 went farther, and 23 crossed inside the 5-degree line while 2 crossed
out. The gain holds in both halves of the record. Before 2020, 13 of 40 paths were within 5 degrees without the areas
and 32 with them. From 2020 on, the counts were 11 and 16 of 22.

Most of the gain is at Plesetsk, where an inclination alone allows a north-east or a north-west heading and the
borrowed inclination often chose the wrong one. The Rokot launch of Kosmos-2482/3/4 (gcat:2013-001, 82.5 degrees)
went from 340.9 degrees, 145 degrees off at its end, to 15.9 degrees, 0.9 off. The worst one the rule moved was
Gonets-M Blok 16 (gcat:2020-068, 97.67 degrees), which went from 171.6 degrees off to 78.4 degrees off.

## Results with the launch's own inclination, as History shows it

| Areas added | n | Within 5 deg before | Within 5 deg after |
|---|---|---|---|
| Sea warnings and forum notices of every state | 1,001 | 799 (80%) | 844 (84%) |
| Sea warnings alone | 470 | 377 (80%) | 421 (90%) |
| Forum notices alone | 645 | 510 (79%) | 530 (82%) |
| Sea warnings and forum notices that Russia issued | 62 | 29 (47%) | 52 (84%) |

These counts look better for every source, but they partly measure the path's own construction. A path that bends
through its areas runs on along the heading its own inclination gives at the last area, which is the heading it is
scored against. The leave-one-out table above is the test that the choice rests on.

## The whole History list under launch-1.85

Built twice from the same stored run with `tools/backtest_paths.py run --every`, once without the areas and once with
the Russian ones:

- No scheduled launch's path changed.
- 153 flown launches' paths changed, all from Plesetsk (78), Baikonur (74) and Vostochny (1). At Plesetsk, 41 of 78
  were within 5 degrees at their end before and 52 after. At Baikonur all 72 that can be scored stayed within 5
  degrees. Of the 153, 59 carry Russian notices of their own. The rest moved because the paths of earlier launches
  from the same pad, which later paths borrow from, changed.
- 37 launches that had no path gained one. They are missile and other suborbital launches from the White, Barents and
  Okhotsk seas and from Plesetsk, drawn to their farthest area as suborbital flights are. GCAT gives them no inclination, so
  they cannot be scored.

## Choices the numbers settled

- **Only Russia's notices count.** The split by issuing state was chosen after the result by site was seen, so it was
  checked on the two halves of the record separately. It gained in both.
- **The scored path key keeps its date.** `predictions.KEYS["path"]` still reads launch-1.75, because scheduled
  launches' paths, which are the scored readings, do not change. `feed.METHOD` is launch-1.85.

## What it cannot show

- The history files are today's, so the warnings, the forum quotes and an earlier launch's inclination are the ones
  known now.
- A warning joins its launch by GCAT's launch time and place, which a launch only has once it has flown.
- 62 launches is a small number, and 55 of them are from Plesetsk.
