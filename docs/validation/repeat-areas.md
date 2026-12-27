# Repeat areas: do they name the payload series and the vehicle? (launch-1.18, 14 Dec 2026)

A launch site often closes the same area for launch after launch. `launch/repeats.py` finds the earlier launches that
used a live area and, where they agree, names what they flew. This note is the back-test behind that call and the
probability it carries.

## Method

- **Data:** the published History list of 14 Dec 2026 (`data/launches.json`, generated 2026-12-14T17:56Z) and the
  charted notices in `history/history.json`. Only launches already flown are read; no scheduled launch is in it.
- **Launches:** 2,291 flown orbital launches since 2012, of which 747 carry a closure area more than 50 NM from the
  pad. An area nearer than that repeats for everything the pad flies and is left out.
- **The same area:** every corner of each ring within 1 NM of a corner of the other, 1 NM being the minute of arc that
  notices are written in; the earlier launch's pad within 30 NM.
- **Walk-forward:** each launch is read from the launches flown before it alone. 323 flew on an area an earlier
  launch had used.
- **Payload series:** among the earlier launches of the same vehicle. A series is a launch's first programme with a
  name of its own (Yaogan, BeiDou, Starlink). "Rideshare" or "Communications (other)" is a heading, not a series.
- **Base rate, on the same launches:** the series that vehicle had flown most from that site, recent launches counting
  more (exp(-age / 3 years)); for the vehicle, the one that site had flown most.

**Programme names, 27 Dec 2026 (launch-1.86).** Naming Uragan-M under GLONASS, Yinhe and Tian Lian with a space, and
Jilin-1 ahead of Gaofen moved the payload-series calls by two launches. Calls from an area earlier launches agree on
were right 117 of 149 times (79%) before and after; the rate over all that could be read moved from 159 of 300 (53%)
to 157 of 300 (52%). Brier against the base rate: +0.069 before, +0.070 after. The rates the site uses
(`history/repeat_cal.json`) stay at 73% after one earlier launch and 87% after two or more; the next
`python tools/launch.py repeats` run on a built list rewrites the counts.

Re-run: `python tools/backtest_repeats.py --launches <dir>/launches.json`. The rates the site uses are written by
`python tools/launch.py repeats` to `history/repeat_cal.json`.

## What it shows

- **Where the earlier launches disagree, there is no call to make.** The commonest series among them flew again in
  24%, the base rate's 23%.
- **Where they agree on a series, it flew again in 78%** (116 of 148), against 64% for the base rate: 72% (63 of 87)
  after one earlier launch, 87% (53 of 61) after two or more. These two rates are the probabilities a call carries.
- **The gain is almost all in the calls that rest on one earlier launch** (72% against 48%). After two or more, the
  base rate is right about as often (85%), since a vehicle that keeps one area mostly keeps one payload.
- **Rates carried since 23 Dec 2026** (`history/repeat_cal.json`, the History list read that day, 148 series calls):
  73% (64 of 88) after one earlier launch and 87% (52 of 60) after two or more, against 49% and 85% for the base
  rate. Brier gain +0.068, 95% range +0.002 to +0.131. The figures below are the first run's.
- **The gain in Brier score is not settled.** It is 0.067 over 148 calls, and its 95% range, drawn by site and year,
  just includes zero (-0.007 to +0.130). More scored calls will settle it or not.
- **The vehicle is the stronger reading:** where the earlier launches agree, right in 92% (233 of 253) against 33% for
  the base rate: 86% after one, 97% after two or more.
- **Sites differ, and most have too few calls for a rate of their own.** At Taiyuan and Wenchang calls on one earlier
  launch were right about half the time (5 of 9, 6 of 11). The rates are pooled over all sites, so a call there may
  be worth less than it says.

## The rule

A call is made only when every earlier launch on the area agrees and, for a payload, on a series with a name of its
own. It carries the rate of its class (one earlier launch, or two and more), the count behind the rate and the number
of launches that share the area. Confidence is low on one earlier launch and moderate on two or more. Otherwise the
record says no call was made, and why.

## The vehicle call for a closure with no listed launch (launch-1.19)

The rates above read each past launch from its own pad. For a closure with no listed launch the pad is not known, and
the site's median pad (`history/timing.json`) stands in for it. Read that way, the 579 launches with an area that flew
from a site with timing history give the same call, or none, in every case. They hold 212 of the 253 vehicle calls:
78 of 90 right after one earlier launch (87%) and 119 of 122 after two or more (98%), so the pooled rates stand.
The other 41 were from sites with too few timed launches, near which no closure is listed.

## What was tried and not kept

- **Naming the commonest series where the launches disagree:** no better than the base rate (24% against 23%).
- **Other tolerances** (last table but one): 0.5 to 3 NM give the same rates within their ranges. 1 NM was kept
  because it is the notices' own rounding, not for its score. At 10 NM the calls on one launch fall to 63%.

## What it cannot show

- The rule was settled after seeing these launches, so the split by period is a check, not a test on unseen data: the
  calls were right in 82% to the end of 2022 and 76% since.
- Launches of one series come in campaigns on one area. They are not independent, and ranges that treat them so are
  too narrow.
- 7 of the calls are on launches with a notice that was joined partly because its area resembled an earlier one, which
  favours the rule slightly.
- 125 of the 148 series calls are Chinese launches. It says little of other countries.
- A repeated area does not show that a notice is for a launch, nor that the launch will fly.

## Tables

### Payload series

| launches | repeat area right | base rate right |
|---|---|---|
| all that can be read | 158/301 (52%) | 134/301 (45%) |
| earlier launches disagree | 29/121 (24%) | 28/121 (23%) |
| agree on a heading, not a series | 13/32 (41%) | 12/32 (38%) |
| **call made** | 116/148 (78%) | 94/148 (64%) |
| call, 1 earlier launch | 63/87 (72%) | 42/87 (48%) |
| call, 2+ earlier launches | 53/61 (87%) | 52/61 (85%) |
| call, exactly 2 | 24/28 (86%) | 24/28 (86%) |
| call, 3 to 5 | 20/24 (83%) | 20/24 (83%) |
| call, 6 or more | 9/9 (100%) | 8/9 (89%) |
| call, 2012 to 2022 | 42/51 (82%) | 36/51 (71%) |
| call, 2023 to 2026 | 74/97 (76%) | 58/97 (60%) |

| country | calls | right, 1 earlier launch | right, 2 or more | base rate right |
|---|---|---|---|---|
| CN | 125 | 49/70 (70%) | 47/55 (85%) | 78/125 (62%) |
| RU | 15 | 10/12 (83%) | 3/3 (100%) | 9/15 (60%) |
| US | 8 | 4/5 (80%) | 3/3 (100%) | 7/8 (88%) |

| site | calls | right, 1 earlier launch | right, 2 or more | base rate right |
|---|---|---|---|---|
| Xichang | 44 | 15/20 (75%) | 20/24 (83%) | 29/44 (66%) |
| Jiuquan | 43 | 18/25 (72%) | 16/18 (89%) | 28/43 (65%) |
| Taiyuan | 14 | 5/9 (56%) | 4/5 (80%) | 3/14 (21%) |
| Wenchang | 14 | 6/11 (55%) | 2/3 (67%) | 8/14 (57%) |
| Hainan commercial (Wenchang) | 10 | 5/5 (100%) | 5/5 (100%) | 10/10 (100%) |
| Plesetsk | 10 | 7/7 (100%) | 3/3 (100%) | 8/10 (80%) |
| Baikonur | 4 | 3/4 (75%) | 0/0 | 1/4 (25%) |
| Cape Canaveral | 4 | 2/3 (67%) | 1/1 (100%) | 3/4 (75%) |
| Vandenberg | 3 | 1/1 (100%) | 2/2 (100%) | 3/3 (100%) |
| Starbase | 1 | 1/1 (100%) | 0/0 | 1/1 (100%) |
| Vostochny | 1 | 0/1 (0%) | 0/0 | 0/1 (0%) |

### Vehicle

| launches | repeat area right | base rate right |
|---|---|---|
| all that can be read | 289/323 (89%) | 136/323 (42%) |
| earlier launches disagree | 56/70 (80%) | 52/70 (74%) |
| **call made** | 233/253 (92%) | 84/253 (33%) |
| call, 1 earlier launch | 100/116 (86%) | 38/116 (33%) |
| call, 2+ earlier launches | 133/137 (97%) | 46/137 (34%) |
| call, exactly 2 | 40/42 (95%) | 7/42 (17%) |
| call, 3 to 5 | 42/43 (98%) | 12/43 (28%) |
| call, 6 or more | 51/52 (98%) | 27/52 (52%) |
| call, 2012 to 2022 | 81/88 (92%) | 40/88 (45%) |
| call, 2023 to 2026 | 152/165 (92%) | 44/165 (27%) |

| country | calls | right, 1 earlier launch | right, 2 or more | base rate right |
|---|---|---|---|---|
| CN | 216 | 78/89 (88%) | 123/127 (97%) | 60/216 (28%) |
| RU | 16 | 8/11 (73%) | 5/5 (100%) | 4/16 (25%) |
| US | 14 | 8/9 (89%) | 5/5 (100%) | 14/14 (100%) |
| IN | 4 | 3/4 (75%) | 0/0 | 4/4 (100%) |
| JP | 1 | 1/1 (100%) | 0/0 | 0/1 (0%) |
| KP | 1 | 1/1 (100%) | 0/0 | 1/1 (100%) |
| NZ | 1 | 1/1 (100%) | 0/0 | 1/1 (100%) |

| site | calls | right, 1 earlier launch | right, 2 or more | base rate right |
|---|---|---|---|---|
| Jiuquan | 79 | 32/38 (84%) | 40/41 (98%) | 8/79 (10%) |
| Xichang | 79 | 19/22 (86%) | 55/57 (96%) | 43/79 (54%) |
| Taiyuan | 31 | 11/13 (85%) | 18/18 (100%) | 1/31 (3%) |
| Wenchang | 17 | 12/12 (100%) | 5/5 (100%) | 8/17 (47%) |
| Hainan commercial (Wenchang) | 10 | 4/4 (100%) | 5/6 (83%) | 0/10 (0%) |
| Plesetsk | 9 | 3/6 (50%) | 3/3 (100%) | 3/9 (33%) |
| Vandenberg | 7 | 3/3 (100%) | 4/4 (100%) | 7/7 (100%) |
| Baikonur | 6 | 4/4 (100%) | 2/2 (100%) | 0/6 (0%) |
| Cape Canaveral | 6 | 4/5 (80%) | 1/1 (100%) | 6/6 (100%) |
| Sriharikota | 4 | 3/4 (75%) | 0/0 | 4/4 (100%) |
| Mahia | 1 | 1/1 (100%) | 0/0 | 1/1 (100%) |
| Sohae | 1 | 1/1 (100%) | 0/0 | 1/1 (100%) |
| Starbase | 1 | 1/1 (100%) | 0/0 | 1/1 (100%) |
| Tanegashima | 1 | 1/1 (100%) | 0/0 | 0/1 (0%) |
| Vostochny | 1 | 1/1 (100%) | 0/0 | 1/1 (100%) |

### Brier score of the series named

|  | n | call | base rate | gain | 95% range of the gain (site-years) |
|---|---|---|---|---|---|
| all calls | 148 | 0.176 | 0.244 | +0.067 | -0.007 to +0.130 (45) |
| 2012 to 2022 | 51 | 0.171 | 0.284 | +0.112 | -0.043 to +0.207 (18) |
| 2023 to 2026 | 97 | 0.179 | 0.222 | +0.044 | -0.033 to +0.113 (27) |

### Tolerance

| corners within | series calls right | 1 earlier launch | 2 or more | vehicle calls right |
|---|---|---|---|---|
| 0.5 NM | 103/128 (80%) | 59/79 (75%) | 44/49 (90%) | 202/222 (91%) |
| 1 NM | 116/148 (78%) | 63/87 (72%) | 53/61 (87%) | 233/253 (92%) |
| 2 NM | 131/162 (81%) | 66/88 (75%) | 65/74 (88%) | 252/274 (92%) |
| 3 NM | 137/168 (82%) | 67/89 (75%) | 70/79 (89%) | 247/271 (91%) |
| 5 NM | 140/178 (79%) | 64/94 (68%) | 76/84 (90%) | 253/280 (90%) |
| 10 NM | 134/177 (76%) | 55/87 (63%) | 79/90 (88%) | 248/276 (90%) |

Calls on launches with a notice joined by its closure signature: 7.

Series calls that missed:

| launch | site | vehicle | call | earlier launches | flew |
|---|---|---|---|---|---|
| 2013-12-20 | Xichang | LM-3B | Zhongxing (ChinaSat) | 1 | Not classified (Tupac Katari) |
| 2015-10-07 | Jiuquan | LM-2D | Gaofen | 1 | Jilin-1 (Jilin-1) |
| 2015-10-16 | Xichang | LM-3B | TJS | 1 | Communications (other) (Apstar-9) |
| 2016-11-22 | Xichang | LM-3C | BeiDou | 2 | Tianlian (Tian Lian-1 04) |
| 2018-06-27 | Xichang | LM-2C | Yaogan | 4 | PLA owner (GCAT) (Xin Jishu Shiyan Shuan) |
| 2019-08-30 | Jiuquan | Kuaizhou-1A | Shiyan | 1 | Not classified (KX-09) |
| 2021-03-30 | Jiuquan | LM-4C | Yaogan | 1 | Gaofen (Gao Fen 12-02) |
| 2021-09-27 | Xichang | LM-3B | BeiDou | 3 | Shiyan (Shiyan 10) |
| 2022-10-12 | Taiyuan | LM-2C | SuperView | 1 | Huanjing (HJ-2-05) |
| 2023-03-17 | Cape Canaveral | Falcon 9 | OneWeb | 1 | Communications (other) (SES-18/19) |
| 2023-06-09 | Jiuquan | Kuaizhou-1A | CentiSpace | 1 | Chinese technology (Longjiang-3) |
| 2023-07-22 | Jiuquan | Ceres-1 | Tianmu-1 | 1 | Xingshidai (Lemon Tree) |
| 2023-11-23 | Xichang | LM-2D | Yaogan | 1 | Guowang (SatNet) (XQG-02) |
| 2024-01-11 | Jiuquan | Kuaizhou-1A | Tianmu-1 | 3 | Chinese technology (Tianxing-1 02) |
| 2024-03-23 | Baikonur | Soyuz-2.1a | Progress | 1 | Soyuz MS (Soyuz MS-25) |
| 2024-05-09 | Xichang | LM-3B | Shiyan | 1 | Zhihui Tianwang (Zhuhui Tianwang 1-01) |
| 2024-12-16 | Taiyuan | LM-2D | Gaofen | 1 | Chinese commercial (PIESAT-2 09-12) |
| 2025-02-27 | Jiuquan | LM-2C | Haiyang | 1 | SuperView (Siwei Gaojing 1-03/04) |
| 2025-03-29 | Wenchang | LM-7A | Zhongxing (ChinaSat) | 1 | TJS (TJS 16) |
| 2025-06-05 | Taiyuan | LM-6A | Qianfan | 4 | Guowang (SatNet) (WHDW 04) |
| 2025-07-25 | Vostochny | Soyuz-2.1b | Meteor-M | 1 | Russian science (Ionosfera-M No. 3/4) |
| 2025-07-31 | Xichang | Kuaizhou-1A | Zhongke-1 (AIRSAT) | 1 | Earth observation (other) (PRSS) |
| 2025-11-03 | Wenchang | LM-7A | Shiyan | 1 | Yaogan (Yaogan 46) |
| 2025-11-19 | Jiuquan | LM-2C | Guowang (SatNet) | 2 | Shijian (Shi Jian 30A-C) |
| 2025-12-16 | Taiyuan | LM-4B | Haiyang | 1 | Ziyuan (ZY3-04) |
| 2025-12-30 | Wenchang | LM-7A | TJS | 1 | Shijian (Shijian-29A/B) |
| 2026-06-09 | Jiuquan | Zhuque-2E | Guowang (SatNet) | 1 | Qianfan (Qianfan DTC1/ZYD-02) |
| 2026-06-23 | Wenchang | LM-7A | Shijian | 2 | TJS (TJS-26A) |
| 2026-07-29 | Wenchang | LM-7A | TJS | 1 | Tianlian (Tianlian 3-01) |
| 2026-08-10 | Wenchang | LM-7A | Tianlian | 1 | Zhongxing (ChinaSat) (ZX-4B) |
| 2026-08-25 | Taiyuan | LM-6C | Gaofen | 1 | Zhongke-1 (AIRSAT) (ZK-14/15) |
| 2026-11-26 | Xichang | LM-2D | Shiyan | 2 | Yaogan (Yaogan 49 01 zu) |
