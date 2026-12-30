# Closures with no listing on windows of 6 to 24 hours

## The rates in use: run of 25 Dec 2026

`tools/backtest_long.py --wide` on the site's `data/nms-closures.json` with notices from 19 Oct to 24 Dec 2026, by the
same rules and the same eighteen sites as the first run below. `predictions.NO_LAUNCH_RATES` holds these counts.

| NMS ledger, notices near a site | A launch flew in a window | None flew |
|---|---|---|
| Short (6 h or less) | 50 of 185 (27%) | 135 of 185 (73%) |
| Long, the area fits the site's history in place | 3 of 16 (19%) | 13 of 16 (81%) |

Of the sixteen long notices, fifteen are for Plesetsk, and a launch flew in two of those. Only these two rows were kept
from this run, so the other tables below are the first run's.

## The first run, 16 Dec 2026

`tools/backtest_long.py`, run 16 Dec 2026 on the site's `data/nms-closures.json` (550 notice versions, issued
19 Oct to 16 Dec 2026) and `data/launches.json`, both generated 14:59Z 16 Dec 2026, and on `history/joey.json`
(Joey0609/notams, pinned, 1,544 notices from Dec 2020). Cases are notices whose windows had all ended by 14:59Z
15 Dec 2026.

`launch/unlisted.py` shows a closure with no listed launch only when it has a window of 6 hours or less
(`timing.MAX_WINDOW_H`) and lies within 450 NM of a site with launch-timing figures (`history/timing.json`: Cape
Canaveral, Kennedy, Wallops, Jiuquan, Xichang, Taiyuan, Wenchang and the Yellow Sea). The question here is what a
longer window, up to 24 hours, would add, and how often a launch flew in one.

## Against the timing sites alone

| Source | Short (6 h or less) | Long (over 6 h, to 24 h) |
|---|---|---|
| NMS ledger | 6 of 43 notices had a launch in a window (14%) | 0 of 4 |
| Joey0609 | 229 of 797 (29%) | 0 of 3 |

The seven long notices are Vietnamese (VVHN) and Taiwanese (RCAA) areas near Wenchang and Tanegashima; none fits a
launch from those sites in place. Raising the limit at these sites alone would show nothing more.

## Against every site with 10 or more orbital launches since 2016

Eighteen sites, the timing sites plus Baikonur, Hainan commercial, Kourou, Mahia, Plesetsk, Sriharikota, Starbase,
Tanegashima, Vandenberg and Vostochny (pads from the History list, the median of each site's launches).

| NMS ledger, notices near a site | A launch flew in a window |
|---|---|
| Short (6 h or less) | 28 of 89 (31%) |
| Long, all | 3 of 20 (15%) |
| Long, the area fits the site's history in place | 3 of 16 (19%) |
| Long, an area repeats an earlier launch's area | 0 of 0 |
| Long, neither | 0 of 4 |

"Fits in place" is the rule `live.match` already uses for a window over 6 hours: `live.place_test` with the pad's own
history (charted bands, or an inclination flown from the site), within `live.PLACE_NM`, never nearness alone.

Fifteen of the sixteen are Plesetsk notices (ULLL). Notices issued the same day for one activity count once below:

| Plesetsk, sets opening | Notices | Flew |
|---|---|---|
| 16 Nov 2026 | 3 | none |
| 21 Nov | 2 | none |
| 23 Nov | 2 | none |
| 24 Nov | 2 | none |
| 26 Nov | 2 | none |
| 7 Dec | 2 | none |
| 10 Dec | 2 | Angara-1.2, 10:50Z 11 Dec (gcat:2026-281) |

The sixteenth is B4576/26 (Mexico), a 23-hour window at Vandenberg that held gcat:2026-262.

## What this says

- The long windows that matter are Russian: Plesetsk's notices run 9 to 16 hours a day over several days. Launch has no
  timing figures for Plesetsk, so today such a closure is never a row, listed launch or not.
- A long-window row would be a closure with nothing flown in it more often than a short one: 1 of 7 Plesetsk sets
  against about 1 in 3 short notices. That is what a row already says ("a closure exists and the schedule shows no
  launch for it"), but its words should say how often such a window held a launch.
- The repeat-area test adds nothing here: no Russian launch in the History list carries closure areas of its own.
- The sample is 25 days of one ledger. Rerun after more weeks before a rate is quoted on the page.

Not measured: whether a schedule listed the launch before its window (the ledger keeps no schedule reads), so these
are all notices near a site, not only the ones that would have been rows.

```
curl -o <dir>/nms-closures.json https://launch.theintelligence.company/data/nms-closures.json
curl -o <dir>/launches.json https://launch.theintelligence.company/data/launches.json
python tools/backtest_long.py --nms <dir>/nms-closures.json --launches <dir>/launches.json --wide --list
python tools/backtest_long.py --nms <dir>/nms-closures.json --joey history/joey.json --launches <dir>/launches.json
```
