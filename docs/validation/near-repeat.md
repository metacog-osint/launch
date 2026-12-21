# Near repeats: do areas that overlap an earlier launch's name the payload series? (launch-1.47, 21 Dec 2026)

`launch/repeats.py` names a payload series where a live closure area is the same as an earlier launch's (every corner
within 1 NM; [repeat-areas.md](repeat-areas.md)). Forum analysts also read areas that are close but not the same: the
same corridor, moved or resized a little. This note tests that reading: where no earlier launch of the vehicle used the
same area, does one whose area overlaps it name the series?

## Method

- **Data:** the published History list of 21 Dec 2026 (`data/launches.json`, generated 2026-12-21T18:01Z) and the
  charted notices in `history/history.json`. Only flown launches are read.
- **Overlap:** intersection over union (IoU), the area both cover over the area either covers, on a flat plane in
  nautical miles centred on the two areas (`launch/overlap.py`). Exact where one of the two is convex, as most closure
  areas are; counted on a 60 x 60 lattice otherwise.
- **Launches read:** 236 flown launches on which no earlier launch of the same vehicle with a known payload used the
  same area, and at least one used an area overlapping it by 0.05 or more. Each is read from the launches before it
  alone. The earlier launch's pad is within 30 NM, and areas within 50 NM of the pad are left out, as for exact repeats.
- **The call:** the same rule as for exact repeats. Every earlier launch of the vehicle at the share or more flew one
  series, and it has a name of its own.
- **Counted against base rates** (`launch/baserates.py`): a near call on a launch where base rates would have made none
  is gained; one where they would have made one replaces it, and fixes or breaks the launch.
- **The share was chosen on launches before 2023 alone:** the lowest whose calls there were right at least twice as
  often as wrong, net of base rates, with 5 or more right. That was 0.7. Launches since 2023 test it.

Re-run: `python tools/backtest_near.py --launches <dir>/launches.json`. The rate the site uses is written by
`python tools/launch.py repeats` to `history/repeat_cal.json` (`near_series`).

## What it shows

- **Near repeats reach launches exact ones miss.** Of 742 flown launches with an area away from the pad, 236 had no
  earlier launch of their vehicle on the same area but one on an area overlapping theirs.
- **Overlap of 0.5 or more names the series about as well as an exact repeat after one launch:** 70% to 100% by band,
  against 72% for exact repeats on one earlier launch. Below 0.5 it falls to a coin toss or worse (47%, then 27%).
- **At 0.7 or more, since 2023:** right 33 of 44 times. Against base rates on the same launches: 19 right calls added,
  9 wrong.
- **China's coastal sites (Wenchang, Hainan commercial) are left out.** There the near calls since 2023 added 1 right
  and 2 wrong; the base rates already made most of those calls. This was decided after seeing the launches since 2023,
  so it is not a test.
- **As made, since 2023:** right 22 of 31 times; 18 right calls added against 7 wrong. On all past launches, 31 of 44
  (70%): that is the rate a call carries. Confidence is low, as for an exact repeat on one earlier launch.
- **Brier score** of the series named, against the share base rates gave it: 0.212 against 0.270 (gain +0.059 over 59
  calls at 0.7, coastal included). No range is given: there are too few site-years.
- **On 21 Dec 2026 no scheduled launch gets a near call.** The closest overlap of a launch with an unnamed payload was
  under 0.05; Starship's flight-test areas overlap earlier ones by 0.36, and its listing names the payload.

## What it cannot show

- The share is chosen on 15 calls before 2023: the choice between 0.7 and 0.8 rests on one call.
- Launches of one series come in campaigns on one corridor, so the calls are not independent.
- Most near calls rest on one earlier launch (43 of 59); calls on two or more were right 13 of 16.
- Most misses are a different payload on the same corridor (Taiyuan's sun-synchronous areas carry Shiyan, Tianhui,
  Huanjing and SuperView alike). The overlap says the corridor, not the series.
- The region rule for the coast was set after seeing the held-out launches.

## Tables

### Choosing the share, launches before 2023

| IoU at least | near calls right | gained: right / wrong | replacing base rates: fixes / breaks | net: right / wrong | right twice as often as wrong |
|---|---|---|---|---|---|
| 0.95 | 0/1 (0%) | 0 / 1 | 0 / 0 | 0 / 1 | no |
| 0.9 | 5/8 (62%) | 4 / 3 | 1 / 0 | 5 / 3 | no |
| 0.8 | 9/13 (69%) | 7 / 3 | 1 / 0 | 8 / 3 | yes |
| 0.7 | 10/15 (67%) | 8 / 4 | 1 / 0 | 9 / 4 | yes |
| 0.6 | 12/21 (57%) | 10 / 8 | 1 / 0 | 11 / 8 | no |
| 0.5 | 14/22 (64%) | 12 / 7 | 1 / 0 | 13 / 7 | no |
| 0.4 | 15/26 (58%) | 13 / 10 | 1 / 0 | 14 / 10 | no |
| 0.3 | 16/29 (55%) | 13 / 12 | 1 / 0 | 14 / 12 | no |
| 0.2 | 17/31 (55%) | 14 / 12 | 1 / 0 | 15 / 12 | no |

Chosen: 0.7 (repeats.NEAR_IOU is 0.7).

### Held out: launches since 2023, at IoU 0.7 or more

|  | near calls right | gained: right / wrong | replacing base rates: fixes / breaks | net: right / wrong |
|---|---|---|---|---|
| all | 33/44 (75%) | 17 / 9 | 2 / 0 | 19 / 9 |
| IoU at least 0.95 | 5/9 (56%) | 4 / 4 | 0 / 0 | 4 / 4 |
| IoU at least 0.9 | 15/25 (60%) | 8 / 9 | 1 / 0 | 9 / 9 |
| IoU at least 0.8 | 30/40 (75%) | 17 / 8 | 2 / 0 | 19 / 8 |
| IoU at least 0.6 | 35/44 (80%) | 18 / 7 | 3 / 0 | 21 / 7 |
| IoU at least 0.5 | 36/48 (75%) | 20 / 10 | 3 / 0 | 23 / 10 |
| IoU at least 0.4 | 37/53 (70%) | 20 / 13 | 3 / 0 | 23 / 13 |
| IoU at least 0.3 | 39/55 (71%) | 21 / 13 | 3 / 0 | 24 / 13 |
| IoU at least 0.2 | 39/52 (75%) | 22 / 10 | 3 / 0 | 25 / 10 |

### By region, at the chosen share

|  | near calls right | gained: right / wrong | replacing base rates: fixes / breaks | net: right / wrong |
|---|---|---|---|---|
| China inland, before 2023 | 7/11 (64%) | 6 / 4 | 1 / 0 | 7 / 4 |
| China inland, since | 12/20 (60%) | 9 / 7 | 1 / 0 | 10 / 7 |
| China coastal, before 2023 | 1/2 (50%) | 0 / 0 | 0 / 0 | 0 / 0 |
| China coastal, since | 11/13 (85%) | 1 / 2 | 0 / 0 | 1 / 2 |
| US, before 2023 | 2/2 (100%) | 2 / 0 | 0 / 0 | 2 / 0 |
| US, since | 3/3 (100%) | 3 / 0 | 0 / 0 | 3 / 0 |
| China sea, before 2023 | 0/0 | 0 / 0 | 0 / 0 | 0 / 0 |
| China sea, since | 4/4 (100%) | 4 / 0 | 0 / 0 | 4 / 0 |
| Russia, before 2023 | 0/0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Russia, since | 3/4 (75%) | 0 / 0 | 1 / 0 | 1 / 0 |

### As made: at the chosen share, no call in China coastal

|  | near calls right | gained: right / wrong | replacing base rates: fixes / breaks | net: right / wrong |
|---|---|---|---|---|
| before 2023 | 9/13 (69%) | 8 / 4 | 1 / 0 | 9 / 4 |
| since | 22/31 (71%) | 16 / 7 | 2 / 0 | 18 / 7 |
| all | 31/44 (70%) | 24 / 11 | 3 / 0 | 27 / 11 |

### By overlap band (agreeing earlier launches, best IoU)

| best IoU | calls right | before 2023 | since |
|---|---|---|---|
| 0.9 to 1 | 14/18 (78%) | 5/6 (83%) | 9/12 (75%) |
| 0.8 to 0.9 | 13/18 (72%) | 2/4 (50%) | 11/14 (79%) |
| 0.7 to 0.8 | 8/8 (100%) | 1/1 (100%) | 7/7 (100%) |
| 0.5 to 0.7 | 9/11 (82%) | 5/6 (83%) | 4/5 (80%) |
| 0.3 to 0.5 | 8/17 (47%) | 2/7 (29%) | 6/10 (60%) |
| 0.05 to 0.3 | 6/22 (27%) | 2/11 (18%) | 4/11 (36%) |

### By how many earlier launches, at the chosen share

| earlier launches | calls right |
|---|---|
| 1 | 30/43 (70%) |
| 2 or more | 13/16 (81%) |

### Brier score of the series named, at the chosen share

|  | n | near call | base rates | gain |
|---|---|---|---|---|
| all | 59 | 0.212 | 0.270 | +0.059 |
| before 2023 | 15 | 0.257 | 0.322 | +0.066 |
| since | 44 | 0.206 | 0.253 | +0.047 |

Near calls that missed, at the chosen share:

| launch | site | vehicle | call | IoU | earlier launches | flew | base rates |
|---|---|---|---|---|---|---|---|
| 2019-05-17 | Xichang | LM-3C | TJS | 0.94 | 1 | BeiDou | no call |
| 2021-11-22 | Jiuquan | LM-4C | Yaogan | 0.75 | 1 | Gaofen | no call |
| 2022-09-13 | Wenchang | LM-7A | Shiyan | 0.87 | 1 | Zhongxing (ChinaSat) | Shiyan |
| 2022-09-24 | Taiyuan | Kuaizhou-1A | Tianqi | 0.90 | 1 | Shiyan | no call |
| 2022-09-26 | Taiyuan | LM-6 | Jilin-1 | 0.90 | 1 | Shiyan | no call |
| 2023-03-09 | Taiyuan | LM-4C | Ziyuan | 0.84 | 1 | Tianhui | no call |
| 2023-08-08 | Taiyuan | LM-2C | SuperView | 0.89 | 1 | Huanjing | no call |
| 2023-12-15 | Wenchang | LM-5 | Shijian | 0.91 | 1 | Yaogan | no call |
| 2024-02-23 | Wenchang | LM-5 | Yaogan | 0.85 | 1 | TJS | no call |
| 2024-03-26 | Taiyuan | LM-6A | Tianhui | 0.81 | 1 | Yunhai | no call |
| 2024-05-09 | Xichang | LM-3B | Shiyan | 0.95 | 2 | Zhihui Tianwang | no call |
| 2024-09-27 | Jiuquan | LM-2D | Yaogan | 0.89 | 1 | Shijian | no call |
| 2025-09-29 | Xichang | LM-2D | Yaogan | 0.92 | 15 | Shiyan | Yaogan |
| 2025-12-25 | Plesetsk | Soyuz-2.1a | Kosmos (Russian military) | 0.87 | 2 | Russian Earth observation | Kosmos (Russian military) |
| 2026-04-17 | Jiuquan | LM-4C | Shiyan | 0.80 | 1 | Huanjing | no call |
| 2026-09-17 | Jiuquan | Kuaizhou-11 | CentiSpace | 0.92 | 1 | Chinese technology | no call |

