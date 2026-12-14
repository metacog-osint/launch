# Forum thread titles: how often they named the payload and the vehicle before launch (14 Dec 2026)

Members of two launch forums write what they think a launch will carry, and on which vehicle, in the title of its
thread, and rewrite it as they learn more. `launch/claims.py` reads those titles as they stood before lift-off. This
note says how often they were right, how many of them were guesses, and whether they improve the payload call that
repeated closure areas make ([repeat-areas.md](repeat-areas.md)). No call on the site uses them.

**Corrected the same day.** The NASASpaceflight pages show an hour less than UTC from the end of October to the end of
March, and the first version read them as UTC. Some titles written just after a winter lift-off were counted as written
before it. The clock is fixed, the stored times are corrected, and every figure here is new. Payload claims on Chinese
launches fell from 182 to 167. The main rates moved by 2 points at most.

## What it shows

- **Most right claims were not guesses.** On Chinese launches, what each payload claim rested on was read from the
  replies made up to then, with the outcome hidden:

| the claim was | right | 95% range | base rate on the same launches |
|---|---|---|---|
| announced by the operator, the maker, an agency or state media | 36 of 37 (97%) | 86 to 100% | 24% |
| reported by other watchers | 49 of 49 (100%) | 93 to 100% | 41% |
| worked out by a member from drop zones, the orbit or an earlier launch | 18 of 25 (72%) | 51 to 88% | 32% |
| not stated | 34 of 35 (97%) | 85 to 100% | 49% |

- **A guess is right about 7 times in 10.** Claims a member worked out: 72%. Claims with a question mark, all countries:
  payload 18 of 25 (72%), vehicle 43 of 68 (63%).
- **All claims together:** Starlink left out, payload 98% (406 of 416) against 43% for the base rate, vehicle 95% (547 of
  573) against 45%. China: payload 95% (158 of 167) against 43%, vehicle 93% (289 of 312) against 29%.
- **Half the launches have no claim on file:** 525 of 1,114 flown in 2023 to 2026. Where a Chinese launch has a title, it
  names no payload in 46%. Of 53 Chinese military launches with a title, 34 titles named no payload; 18 of the 19
  that did were right.
- **They add nothing to a repeat-area call, and a lot where there is none.** A day ahead, the repeat-area calls are right
  in 116 of 148 with or without claims. On the 169 launches with a series claimed and no repeat-area call, the claim was
  right in 93%, the base rate in 52%.

## Launches whose payload the schedule did not name

**The direct test has no cases: 0 launches.** What the launch schedule (Launch Library 2) said before lift-off is stored
only from 18 November 2026. 27 orbital launches have flown since, 5 of them with the payload unnamed in the schedule up
to lift-off. The newest launch with a thread title on file flew on 19 July 2026.

Stand-ins, all Chinese launches with a series claimed a day ahead and no repeat-area call:

| stand-in | base rate right | claim right | gain, points (95% range) | Brier gain (95% range) |
|---|---|---|---|---|
| claim worked out | 4 of 12 | 10 of 12 | +50 (+21 to +82) | +0.24 (-0.07 to +0.58) |
| claim reported or worked out, not announced | 17 of 41 | 38 of 41 | +51 (+36 to +68) | +0.59 (+0.38 to +0.80) |
| named after a title that said the payload was unknown | 5 of 14 | 14 of 14 | +64 (+43 to +92) | +0.87 (+0.51 to +1.33) |
| military launch, claim not announced | 7 of 14 | 13 of 14 | +43 (+19 to +73) | +0.49 (+0.19 to +0.81) |

The gain does not come from announced launches alone. For guesses proper it rests on 12 launches, and the Brier range
takes in zero. Where the repeat areas do make a call, guesses were right on 3 of 5 and the repeat areas on 4 of 5.

## What it would mean for a call

Measured here, not in use:

- Where the repeat areas make a call, a claim changes nothing.
- Where they make none, a claim could name the series at the rate of claims resting on the same thing: **72% for a guess**,
  worked out or marked with a question mark; **90% for one reported by others** (45 of 50 series claims not announced,
  95% range 78 to 97%; the 49 of 49 is too good to carry forward). The rate of all claims together, 94%, mixes in
  announced payloads and is too high for a rumour.

**Nothing feeds it in time.** These titles come from archived pages, copied weeks or months after the launches. A call
before lift-off needs a claim read before lift-off, and no source Launch collects holds one regularly.

## Method

- **What flew:** the published History list (`data/launches.json`, generated 2026-12-14T17:56:05Z), orbital launches.
- **Claims:** the thread titles of two forums, NASASpaceflight (English) and Novosti Kosmonavtiki (Russian), from archived
  copies. The tables use every page held on 14 Dec 2026, more than `history/nsf_wayback.json` and
  `history/forums_nk.json` hold today. On those committed files alone the result is the same on fewer launches: payload
  138 of 143 (97%) against 50%, vehicle 235 of 247 (95%) against 40%, Starlink left out; where no repeat-area call is
  made, 50 of 53 against 30; worked out, 7 of 11.
- **Before lift-off only.** A reply keeps the title its thread had when it was written, so each title is dated by the first
  reply that shows it. A thread's first title counts only when something shows it stood before lift-off, since every
  reply's title can be rewritten at once. The tables marked "sure time only" keep the titles whose date is certain, and
  give the same rates.
- **The forum's clock** was measured on 118 short replies that report a lift-off: the 62 written in British summer time
  stand about 2 minutes after it as shown, the 56 from the rest of the year 59 minutes before it. The Russian
  forum's times were checked the same way and are right.
- **Right:** the vehicle is one of those named; the series named is among the launch's programmes, or the name stands in
  the launch's own names. What neither rule settled was judged one by one (`HAND` in `tools/backtest_claims.py`, with
  reasons). The call test is stricter: the series named must be the launch's own.
- **What a claim rested on** (`RESTED` in the same file) was read by hand for the 166 threads that claim a payload on a
  Chinese launch, crew, cargo and lunar flights left out. One reader, who had judged some of the same claims right or
  wrong before, so the outcome was hidden and not always unknown. Outside China it was not read.
- **One launch is one case.** The titles of a thread are one origin; where both forums have a thread the launch counts
  once.
- **Base rate:** from the launches flown before each alone, the series that vehicle had flown most from that site, or the
  vehicle that site had flown most, recent ones counting more (exp(-age / 3 years)). It is given the true site, and for
  the payload the true vehicle.
- **Two Brier scores.** Most tables score the odds given to the one series named. That lets a wrong call off lightly when
  its odds were low, so the split by what a claim rested on scores every series the launch could carry.
- **Ranges** draw whole site-years, since launches come in campaigns.

Re-run:

```
python tools/backtest_claims.py --launches <dir>/launches.json
python tools/backtest_claim_calls.py --launches <dir>/launches.json
```

## How well the titles are read

110 random titles from threads the reader had not been written against, read one by one: in English 3 of 50 payloads
were missed and no vehicle; in Russian 1 of 60 payloads and 8 of 60 vehicles. All were claims missed, none read as
something else. The causes were fixed and a second random sample of 90 titles had 2 payload errors and no vehicle error.

## What it cannot show

- **People name a payload when they know it.** The rates hold for launches someone named, not for the silent ones.
- **What a claim rested on is what the replies say.** A member may know more than they write. 35 claims give no reason.
- **Vehicle claims were not read for what they rested on.** The question mark (63%) is the nearest measure.
- **Grade and author cannot be compared.** Nearly every claim is a forum title, grade C. The social posts and news items on
  file hold almost none from before a launch.
- **Four threads tied to the wrong launch are left out.** Every tie was checked against its thread's last title, whatever
  the claim said. Put back, with two titles about other launches, payload is 405 of 417 (97%) instead of 406 of 416
  (98%), vehicle 548 of 574 instead of 547 of 573. A Starlink thread tied to another Starlink launch would not show in
  that check.
- Only the first page of most Novosti Kosmonavtiki threads is archived, so a correction made later can be missing.
- "Kosmos" is the name every Russian military satellite gets. Claiming it is right and says little; one row leaves it out.
- The rules were written after seeing these launches. No claim has yet been scored on a launch that had not flown.

## Tables: the claims

launches.json generated 2026-12-14T17:56:05Z. 1372 orbital launches have a thread tied to them, 798 a title shown to have stood before lift-off (the first 2013-07-25).

### How much is on file

| year | flown | title on file | vehicle named | payload named | no claim on file |
|---|---|---|---|---|---|
| 2023 | 223 | 85/223 (38%) | 80/223 (36%) | 51/223 (23%) | 138/223 (62%) |
| 2024 | 263 | 183/263 (70%) | 181/263 (69%) | 145/263 (55%) | 80/263 (30%) |
| 2025 | 330 | 234/330 (71%) | 234/330 (71%) | 185/330 (56%) | 96/330 (29%) |
| 2026 | 298 | 87/298 (29%) | 86/298 (29%) | 73/298 (24%) | 211/298 (71%) |
| all | 1114 | 589/1114 (53%) | 581/1114 (52%) | 454/1114 (41%) | 525/1114 (47%) |

### Payload

| launches | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| all | 798 | 165/798 (21%) | 624 | 614/624 (98%) | 386/624 (62%) | +37 (+30 to +46) |
| all but Starlink | 590 | 165/590 (28%) | 416 | 406/416 (98%) | 178/416 (43%) | +55 (+48 to +62) |
| China | 325 | 151/325 (46%) | 167 | 158/167 (95%) | 72/167 (43%) | +51 (+43 to +59) |
| Russia | 85 | 2/85 (2%) | 83 | 82/83 (99%) | 55/83 (66%) | +33 (+20 to +46) |
| United States | 271 | 5/271 (2%) | 265 | 265/265 (100%) | 214/265 (81%) | +19 (+14 to +27) |
| United States but Starlink | 63 | 5/63 (8%) | 57 | 57/57 (100%) | 6/57 (11%) | +89 (+75 to +98) |
| other countries | 117 | 7/117 (6%) | 109 | 109/109 (100%) | 45/109 (41%) | +59 (+47 to +70) |
| NASASpaceflight forum | 426 | 76/426 (18%) | 348 | 348/348 (100%) | 261/348 (75%) | +25 (+19 to +36) |
| Novosti Kosmonavtiki forum | 440 | 123/440 (28%) | 310 | 300/310 (97%) | 145/310 (47%) | +50 (+43 to +57) |
| China, stated | 325 | 151/325 (46%) | 149 | 144/149 (97%) | 67/149 (45%) | +52 (+43 to +60) |
| China, guessed | 325 | 151/325 (46%) | 18 | 14/18 (78%) | 5/18 (28%) | +50 (+26 to +75) |
| China, a series named | 325 | 151/325 (46%) | 129 | 124/129 (96%) | 64/129 (50%) | +47 (+37 to +56) |
| China, military or PLA owner | 53 | 34/53 (64%) | 19 | 18/19 (95%) | 11/19 (58%) | +37 (+16 to +62) |

#### Payload, by days before lift-off

| China: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 325 | 151/325 (46%) | 167 | 158/167 (95%) | 72/167 (43%) | +51 (+43 to +59) |
| 1 h | 322 | 151/322 (47%) | 164 | 155/164 (95%) | 71/164 (43%) | +51 (+43 to +60) |
| 6 h | 316 | 146/316 (46%) | 163 | 154/163 (94%) | 71/163 (44%) | +51 (+42 to +59) |
| 1 d | 300 | 142/300 (47%) | 153 | 145/153 (95%) | 69/153 (45%) | +50 (+41 to +58) |
| 3 d | 247 | 113/247 (46%) | 129 | 122/129 (95%) | 55/129 (43%) | +52 (+43 to +61) |
| 7 d | 163 | 73/163 (45%) | 87 | 86/87 (99%) | 39/87 (45%) | +54 (+43 to +64) |
| 14 d | 116 | 47/116 (41%) | 65 | 65/65 (100%) | 32/65 (49%) | +51 (+39 to +63) |
| 30 d | 70 | 23/70 (33%) | 46 | 46/46 (100%) | 22/46 (48%) | +52 (+37 to +69) |

| all but Starlink: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 590 | 165/590 (28%) | 416 | 406/416 (98%) | 178/416 (43%) | +55 (+48 to +62) |
| 1 h | 587 | 165/587 (28%) | 413 | 403/413 (98%) | 177/413 (43%) | +55 (+48 to +61) |
| 6 h | 581 | 161/581 (28%) | 411 | 401/411 (98%) | 176/411 (43%) | +55 (+48 to +61) |
| 1 d | 565 | 158/565 (28%) | 400 | 391/400 (98%) | 174/400 (44%) | +54 (+47 to +61) |
| 3 d | 505 | 129/505 (26%) | 369 | 361/369 (98%) | 155/369 (42%) | +56 (+49 to +63) |
| 7 d | 402 | 87/402 (22%) | 310 | 308/310 (99%) | 126/310 (41%) | +59 (+51 to +66) |
| 14 d | 326 | 57/326 (17%) | 263 | 263/263 (100%) | 103/263 (39%) | +61 (+53 to +68) |
| 30 d | 251 | 29/251 (12%) | 220 | 220/220 (100%) | 85/220 (39%) | +61 (+53 to +70) |

| China, titles with a sure time only: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 218 | 101/218 (46%) | 112 | 109/112 (97%) | 51/112 (46%) | +52 (+43 to +60) |
| 1 h | 215 | 100/215 (47%) | 110 | 107/110 (97%) | 51/110 (46%) | +51 (+42 to +59) |
| 6 h | 212 | 97/212 (46%) | 110 | 107/110 (97%) | 51/110 (46%) | +51 (+42 to +59) |
| 1 d | 185 | 87/185 (47%) | 94 | 91/94 (97%) | 46/94 (49%) | +48 (+38 to +57) |
| 3 d | 143 | 63/143 (44%) | 77 | 75/77 (97%) | 39/77 (51%) | +47 (+36 to +58) |
| 7 d | 89 | 37/89 (42%) | 50 | 49/50 (98%) | 30/50 (60%) | +38 (+27 to +49) |
| 14 d | 57 | 21/57 (37%) | 35 | 35/35 (100%) | 21/35 (60%) | +40 (+28 to +52) |
| 30 d | 34 | 11/34 (32%) | 23 | 23/23 (100%) | 11/23 (48%) | +52 (+32 to +74) |

#### Payload: every different claim made before lift-off

| launches | firmness | right | made a day or more ahead | made in the last day |
|---|---|---|---|---|
| all | stated | 656/669 (98%) | 638/651 (98%) | 18/18 (100%) |
| all | guessed | 18/25 (72%) | 16/21 (76%) | 2/4 (50%) |
| all but Starlink | stated | 447/460 (97%) | 429/442 (97%) | 18/18 (100%) |
| all but Starlink | guessed | 18/25 (72%) | 16/21 (76%) | 2/4 (50%) |
| China | stated | 162/170 (95%) | 149/157 (95%) | 13/13 (100%) |
| China | guessed | 13/20 (65%) | 11/16 (69%) | 2/4 (50%) |
| Russia | stated | 85/86 (99%) | 84/85 (99%) | 1/1 (100%) |
| Russia | guessed | 2/2 (100%) | 2/2 (100%) | 0/0 |
| United States | stated | 273/275 (99%) | 273/275 (99%) | 0/0 |
| United States | guessed | 1/1 (100%) | 1/1 (100%) | 0/0 |
| United States but Starlink | stated | 64/66 (97%) | 64/66 (97%) | 0/0 |
| United States but Starlink | guessed | 1/1 (100%) | 1/1 (100%) | 0/0 |
| other countries | stated | 136/138 (99%) | 132/134 (99%) | 4/4 (100%) |
| other countries | guessed | 2/2 (100%) | 2/2 (100%) | 0/0 |

#### Payload claims that stood at lift-off and were wrong: 10

| lift-off | site | said | firmness | flew |
|---|---|---|---|---|
| 2021-07-04 | Jiuquan | Gaofen-3 02 | stated | Feng Yun 3E |
| 2022-06-02 | Xichang | Yinge Hangtian Group 03? | guessed | Geely Xingguo 01 zu |
| 2022-09-26 | Taiyuan | Jilin-1 (?) | guessed | Shiyan 16AB/17 |
| 2023-02-24 | Jiuquan | Siwei gaojing-1 03/04 | stated | Helusi 1 |
| 2023-03-23 | Plesetsk | ЭМКА №4 | stated | Kosmos-2567 |
| 2023-11-16 | Jiuquan | MisrSat 2 (?) | guessed | HY3-01 |
| 2023-12-05 | Yangjiang (sea launch) | Xianggang xing (Xianggang xing) | stated | CX-20 |
| 2023-12-25 | Yangjiang (sea launch) | Xianggang xing (Hongkong star) | stated | Shiyan-24C 1-3 |
| 2024-05-09 | Xichang | Shiyan-10 №03 | stated | Zhuhui Tianwang 1-01 |
| 2024-12-03 | Xichang | Zhihui Tianwang (?) | guessed | TJS 13 |

### Vehicle

| launches | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| all | 798 | 17/798 (2%) | 781 | 755/781 (97%) | 465/781 (60%) | +37 (+27 to +49) |
| all but Starlink | 590 | 17/590 (3%) | 573 | 547/573 (95%) | 257/573 (45%) | +51 (+43 to +59) |
| China | 325 | 13/325 (4%) | 312 | 289/312 (93%) | 92/312 (29%) | +63 (+53 to +72) |
| Russia | 85 | 1/85 (1%) | 84 | 82/84 (98%) | 45/84 (54%) | +44 (+30 to +57) |
| United States | 271 | 0/271 (0%) | 271 | 271/271 (100%) | 260/271 (96%) | +4 (+2 to +8) |
| United States but Starlink | 63 | 0/63 (0%) | 63 | 63/63 (100%) | 52/63 (83%) | +17 (+9 to +31) |
| other countries | 117 | 3/117 (3%) | 114 | 113/114 (99%) | 68/114 (60%) | +39 (+26 to +53) |
| NASASpaceflight forum | 426 | 1/426 (0%) | 425 | 420/425 (99%) | 325/425 (76%) | +22 (+13 to +39) |
| Novosti Kosmonavtiki forum | 440 | 17/440 (4%) | 423 | 400/423 (95%) | 164/423 (39%) | +56 (+48 to +62) |
| China, stated | 325 | 13/325 (4%) | 269 | 258/269 (96%) | 77/269 (29%) | +67 (+57 to +77) |
| China, guessed | 325 | 13/325 (4%) | 43 | 31/43 (72%) | 15/43 (35%) | +37 (+16 to +54) |

#### Vehicle, by days before lift-off

| China: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 325 | 13/325 (4%) | 312 | 289/312 (93%) | 92/312 (29%) | +63 (+53 to +72) |
| 1 h | 322 | 14/322 (4%) | 308 | 287/308 (93%) | 90/308 (29%) | +64 (+54 to +73) |
| 6 h | 316 | 14/316 (4%) | 302 | 280/302 (93%) | 89/302 (29%) | +63 (+53 to +72) |
| 1 d | 300 | 15/300 (5%) | 285 | 264/285 (93%) | 85/285 (30%) | +63 (+53 to +72) |
| 3 d | 247 | 17/247 (7%) | 230 | 216/230 (94%) | 64/230 (28%) | +66 (+56 to +75) |
| 7 d | 163 | 14/163 (9%) | 149 | 140/149 (94%) | 36/149 (24%) | +70 (+57 to +81) |
| 14 d | 116 | 10/116 (9%) | 106 | 102/106 (96%) | 24/106 (23%) | +74 (+59 to +86) |
| 30 d | 70 | 6/70 (9%) | 64 | 61/64 (95%) | 7/64 (11%) | +84 (+71 to +94) |

| all but Starlink: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 590 | 17/590 (3%) | 573 | 547/573 (95%) | 257/573 (45%) | +51 (+43 to +59) |
| 1 h | 587 | 18/587 (3%) | 569 | 545/569 (96%) | 255/569 (45%) | +51 (+43 to +59) |
| 6 h | 581 | 19/581 (3%) | 562 | 537/562 (96%) | 253/562 (45%) | +51 (+43 to +58) |
| 1 d | 565 | 20/565 (4%) | 545 | 521/545 (96%) | 249/545 (46%) | +50 (+42 to +57) |
| 3 d | 505 | 22/505 (4%) | 483 | 466/483 (96%) | 225/483 (47%) | +50 (+42 to +58) |
| 7 d | 402 | 18/402 (4%) | 384 | 371/384 (97%) | 185/384 (48%) | +48 (+40 to +57) |
| 14 d | 326 | 12/326 (4%) | 314 | 307/314 (98%) | 155/314 (49%) | +48 (+39 to +58) |
| 30 d | 251 | 9/251 (4%) | 242 | 236/242 (98%) | 116/242 (48%) | +50 (+40 to +60) |

| China, titles with a sure time only: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 218 | 6/218 (3%) | 212 | 200/212 (94%) | 57/212 (27%) | +67 (+56 to +78) |
| 1 h | 215 | 7/215 (3%) | 208 | 197/208 (95%) | 54/208 (26%) | +69 (+57 to +79) |
| 6 h | 212 | 7/212 (3%) | 205 | 194/205 (95%) | 52/205 (25%) | +69 (+58 to +79) |
| 1 d | 185 | 7/185 (4%) | 178 | 171/178 (96%) | 43/178 (24%) | +72 (+59 to +83) |
| 3 d | 143 | 7/143 (5%) | 136 | 130/136 (96%) | 26/136 (19%) | +76 (+64 to +87) |
| 7 d | 89 | 5/89 (6%) | 84 | 81/84 (96%) | 9/84 (11%) | +86 (+74 to +95) |
| 14 d | 57 | 3/57 (5%) | 54 | 53/54 (98%) | 6/54 (11%) | +87 (+75 to +97) |
| 30 d | 34 | 4/34 (12%) | 30 | 29/30 (97%) | 3/30 (10%) | +87 (+71 to +97) |

#### Vehicle: every different claim made before lift-off

| launches | firmness | right | made a day or more ahead | made in the last day |
|---|---|---|---|---|
| all | stated | 721/748 (96%) | 697/721 (97%) | 24/27 (89%) |
| all | guessed | 43/68 (63%) | 39/62 (63%) | 4/6 (67%) |
| all but Starlink | stated | 513/540 (95%) | 489/513 (95%) | 24/27 (89%) |
| all but Starlink | guessed | 43/68 (63%) | 39/62 (63%) | 4/6 (67%) |
| China | stated | 256/275 (93%) | 234/250 (94%) | 22/25 (88%) |
| China | guessed | 39/64 (61%) | 35/58 (60%) | 4/6 (67%) |
| Russia | stated | 83/87 (95%) | 82/86 (95%) | 1/1 (100%) |
| Russia | guessed | 2/2 (100%) | 2/2 (100%) | 0/0 |
| United States | stated | 271/271 (100%) | 271/271 (100%) | 0/0 |
| United States | guessed | 0/0 | 0/0 | 0/0 |
| United States but Starlink | stated | 63/63 (100%) | 63/63 (100%) | 0/0 |
| United States but Starlink | guessed | 0/0 | 0/0 | 0/0 |
| other countries | stated | 111/115 (97%) | 110/114 (96%) | 1/1 (100%) |
| other countries | guessed | 2/2 (100%) | 2/2 (100%) | 0/0 |

#### Vehicle claims that stood at lift-off and were wrong: 26

| lift-off | site | said | firmness | flew |
|---|---|---|---|---|
| 2015-09-29 | Xichang | LM-3C | guessed | LM-3B |
| 2019-04-04 | Baikonur | Soyuz-FG | stated | Soyuz-2.1a |
| 2020-07-03 | Taiyuan | LM-4C | stated | LM-4B |
| 2020-12-27 | Jiuquan | LM-4B | guessed | LM-4C |
| 2021-11-22 | Jiuquan | LM-2C | stated | LM-4C |
| 2021-11-24 | Jiuquan | Ceres-1 | stated | Kuaizhou-1A |
| 2021-12-29 | Jiuquan | LM-4B | guessed | LM-2D |
| 2022-08-23 | Xichang | LM-11 | stated | Kuaizhou-1A |
| 2022-10-29 | Jiuquan | LM-4C | guessed | LM-2D |
| 2022-12-08 | Taiyuan | LM-4C | stated | LM-2D |
| 2022-12-27 | Taiyuan | LM-4C | stated | LM-4B |
| 2023-03-23 | Plesetsk | Soyuz-2.1v | stated | Soyuz-2.1a |
| 2023-05-21 | Jiuquan | LM-2F | guessed | LM-2C |
| 2023-11-23 | Xichang | Kuaizhou-1A | guessed | LM-2D |
| 2023-12-25 | Jiuquan | LM-2C | guessed | Kuaizhou-1A |
| 2024-01-09 | Xichang | LM-2D | guessed | LM-2C |
| 2024-04-02 | Xichang | LM-2C | guessed | LM-2D |
| 2024-05-27 | Sohae | Chollima-1 | stated | NK Kerolox LV |
| 2024-07-19 | Taiyuan | LM-6A | stated | LM-4B |
| 2024-09-24 | Yellow Sea (sea launch) | Ceres-1S | stated | Jielong-3 |
| 2024-11-13 | Taiyuan | LM-4C | guessed | LM-4B |
| 2024-12-12 | Jiuquan | Kuaizhou-1A or Kuaizhou-11 | guessed | LM-2D |
| 2024-12-19 | Yellow Sea (sea launch) | Ceres-1 | stated | Ceres-1S |
| 2025-03-01 | Jiuquan | Ceres-1 or Lijian-1 | guessed | Kuaizhou-1A |
| 2025-07-31 | Xichang | Kuaizhou-11 | stated | Kuaizhou-1A |
| 2025-12-09 | Jiuquan | LM-2D | stated | LM-4B |

### China: what the payload claim rested on

| at lift-off: the claim was | claims scored | claim right | 95% range | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|
| announced | 37 | 36/37 (97%) | 86 to 100% | 9/37 (24%) | +73 (+58 to +86) |
| reported | 49 | 49/49 (100%) | 93 to 100% | 20/49 (41%) | +59 (+45 to +73) |
| worked out | 25 | 18/25 (72%) | 51 to 88% | 8/25 (32%) | +40 (+21 to +61) |
| not stated | 35 | 34/35 (97%) | 85 to 100% | 17/35 (49%) | +49 (+30 to +69) |
| reported or worked out | 74 | 67/74 (91%) | 81 to 96% | 28/74 (38%) | +53 (+41 to +63) |
| named after a title that said unknown | 26 | 26/26 (100%) | 87 to 100% | 9/26 (35%) | +65 (+46 to +85) |

| 1 d: the claim was | claims scored | claim right | 95% range | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|
| announced | 38 | 37/38 (97%) | 86 to 100% | 10/38 (26%) | +71 (+56 to +86) |
| reported | 41 | 41/41 (100%) | 91 to 100% | 18/41 (44%) | +56 (+42 to +70) |
| worked out | 22 | 16/22 (73%) | 50 to 89% | 7/22 (32%) | +41 (+20 to +67) |
| not stated | 31 | 30/31 (97%) | 83 to 100% | 16/31 (52%) | +45 (+26 to +67) |
| reported or worked out | 63 | 57/63 (90%) | 80 to 96% | 25/63 (40%) | +51 (+39 to +64) |
| named after a title that said unknown | 20 | 20/20 (100%) | 83 to 100% | 7/20 (35%) | +65 (+42 to +89) |

### The wrongly tied threads put back

| launches | left out: payload right | vehicle right | put back: payload right | vehicle right |
|---|---|---|---|---|
| all | 614/624 (98%) | 755/781 (97%) | 613/625 (98%) | 756/782 (97%) |
| all but Starlink | 406/416 (98%) | 547/573 (95%) | 405/417 (97%) | 548/574 (95%) |
| China | 158/167 (95%) | 289/312 (93%) | 158/167 (95%) | 289/312 (93%) |
| Russia | 82/83 (99%) | 82/84 (98%) | 82/83 (99%) | 82/84 (98%) |
| United States | 265/265 (100%) | 271/271 (100%) | 264/266 (99%) | 272/272 (100%) |
| United States but Starlink | 57/57 (100%) | 63/63 (100%) | 56/58 (97%) | 64/64 (100%) |
| other countries | 109/109 (100%) | 113/114 (99%) | 109/109 (100%) | 113/114 (99%) |

Launches with a title in both forums: 68; both name a payload in 34, one alone in 9, neither in 25.

## Tables: with the repeat-area call

### Where the repeat areas make a call

| launches | n | repeat areas right | with claims right | gain, points (95% range) | Brier without / with | Brier gain (95% range) |
|---|---|---|---|---|---|---|
| at lift-off: every repeat-area call | 148 | 116/148 (78%) | 117/148 (79%) | +1 (+0 to +2) | 0.176 / 0.164 | +0.013 (+0.004 to +0.023) |
| at lift-off: those with a claim too | 42 | 40/42 (95%) | 41/42 (98%) | +2 (+0 to +8) | 0.084 / 0.040 | +0.044 (+0.015 to +0.079) |
| 1 d: every repeat-area call | 148 | 116/148 (78%) | 116/148 (78%) | +0 (-2 to +2) | 0.176 / 0.168 | +0.008 (-0.006 to +0.021) |
| 1 d: those with a claim too | 40 | 38/40 (95%) | 38/40 (95%) | +0 (-7 to +8) | 0.087 / 0.058 | +0.029 (-0.020 to +0.077) |
| 3 d: every repeat-area call | 148 | 116/148 (78%) | 116/148 (78%) | +0 (-2 to +2) | 0.176 / 0.167 | +0.009 (-0.003 to +0.022) |
| 3 d: those with a claim too | 36 | 34/36 (94%) | 34/36 (94%) | +0 (-7 to +9) | 0.092 / 0.056 | +0.036 (-0.012 to +0.089) |
| 7 d: every repeat-area call | 148 | 116/148 (78%) | 117/148 (79%) | +1 (+0 to +2) | 0.176 / 0.164 | +0.012 (+0.005 to +0.022) |
| 7 d: those with a claim too | 24 | 23/24 (96%) | 24/24 (100%) | +4 (+0 to +13) | 0.090 / 0.017 | +0.073 (+0.044 to +0.121) |
| 1 d, titles with a sure time only | 25 | 25/25 (100%) | 25/25 (100%) | +0 (+0 to +0) | 0.061 / 0.014 | +0.047 (+0.035 to +0.059) |

One day ahead the two name the same series on 38 launches, right on 37; different ones on 2, where the claim was right on 1 and the repeat areas on 1.

| launch | site | repeat areas said | claim said | flew |
|---|---|---|---|---|
| 2022-12-29 | Xichang | Shiyan | BeiDou (guessed) | Shiyan |
| 2024-03-23 | Baikonur | Progress | Soyuz MS (stated) | Soyuz MS |

### Where the repeat areas make no call: the claim against the base rate

| launches | n | base rate right | with claims right | gain, points (95% range) | Brier without / with | Brier gain (95% range) |
|---|---|---|---|---|---|---|
| at lift-off: all but Starlink | 179 | 89/179 (50%) | 167/179 (93%) | +44 (+36 to +51) | 0.214 / 0.066 | +0.148 (+0.105 to +0.190) |
| at lift-off: China | 96 | 36/96 (38%) | 87/96 (91%) | +53 (+43 to +64) | 0.200 / 0.090 | +0.110 (+0.058 to +0.171) |
| 1 d: all but Starlink | 169 | 88/169 (52%) | 157/169 (93%) | +41 (+33 to +49) | 0.218 / 0.071 | +0.147 (+0.103 to +0.187) |
| 1 d: China | 86 | 35/86 (41%) | 78/86 (91%) | +50 (+40 to +61) | 0.207 / 0.091 | +0.116 (+0.058 to +0.174) |
| 3 d: all but Starlink | 150 | 76/150 (51%) | 140/150 (93%) | +43 (+34 to +52) | 0.222 / 0.069 | +0.152 (+0.103 to +0.196) |
| 3 d: China | 70 | 26/70 (37%) | 64/70 (91%) | +54 (+38 to +69) | 0.203 / 0.085 | +0.118 (+0.045 to +0.182) |
| 7 d: all but Starlink | 116 | 62/116 (53%) | 110/116 (95%) | +41 (+31 to +53) | 0.226 / 0.056 | +0.170 (+0.116 to +0.217) |
| 7 d: China | 42 | 17/42 (40%) | 40/42 (95%) | +55 (+32 to +73) | 0.184 / 0.057 | +0.127 (+0.033 to +0.206) |
| 1 d: all but Starlink and unnamed Kosmos | 149 | 72/149 (48%) | 139/149 (93%) | +45 (+37 to +54) | 0.230 / 0.069 | +0.161 (+0.115 to +0.209) |

### China, by what the claim rested on, one day ahead

| no repeat-area call; the claim was | n | base rate right | claim right | gain, points (95% range) | Brier over every series, without / with | Brier gain (95% range) |
|---|---|---|---|---|---|---|
| all | 86 | 35/86 (41%) | 78/86 (91%) | +50 (+40 to +61) | 0.77 / 0.20 | +0.57 (+0.44 to +0.71) |
| announced | 20 | 4/20 (20%) | 18/20 (90%) | +70 (+42 to +91) | 1.05 / 0.23 | +0.83 (+0.48 to +1.10) |
| reported | 29 | 13/29 (45%) | 28/29 (97%) | +52 (+36 to +70) | 0.81 / 0.08 | +0.73 (+0.53 to +0.98) |
| worked out | 12 | 4/12 (33%) | 10/12 (83%) | +50 (+21 to +82) | 0.59 / 0.35 | +0.24 (-0.07 to +0.58) |
| not stated | 15 | 7/15 (47%) | 12/15 (80%) | +33 (+0 to +53) | 0.72 / 0.41 | +0.31 (+0.10 to +0.48) |
| reported or worked out | 41 | 17/41 (41%) | 38/41 (93%) | +51 (+36 to +68) | 0.74 / 0.16 | +0.59 (+0.38 to +0.80) |
| named after a title that said unknown | 14 | 5/14 (36%) | 14/14 (100%) | +64 (+43 to +92) | 0.92 / 0.04 | +0.87 (+0.51 to +1.33) |
| marked as a guess | 9 | 3/9 (33%) | 8/9 (89%) | too few | 0.76 / 0.22 | too few |
| a military launch, however claimed | 16 | 8/16 (50%) | 15/16 (94%) | +44 (+20 to +67) | 0.63 / 0.18 | +0.44 (+0.19 to +0.74) |
| a military launch, reported or worked out | 14 | 7/14 (50%) | 13/14 (93%) | +43 (+19 to +73) | 0.64 / 0.15 | +0.49 (+0.19 to +0.81) |

| a repeat-area call; the claim was | n | repeat areas right | claim right | gain, points (95% range) | Brier over every series, without / with | Brier gain (95% range) |
|---|---|---|---|---|---|---|
| all | 31 | 30/31 (97%) | 29/31 (94%) | -3 (-9 to +0) | 0.14 / 0.18 | -0.05 (-0.18 to +0.05) |
| announced | 0 |  |  |  |  |  |
| reported | 4 | 4/4 (100%) | 4/4 (100%) | too few | 0.12 / 0.13 | too few |
| worked out | 5 | 4/5 (80%) | 3/5 (60%) | too few | 0.35 / 0.73 | too few |
| not stated | 11 | 11/11 (100%) | 11/11 (100%) | +0 (+0 to +0) | 0.09 / 0.13 | -0.05 (-0.11 to +0.01) |
| reported or worked out | 9 | 8/9 (89%) | 7/9 (78%) | too few | 0.25 / 0.46 | too few |
| named after a title that said unknown | 1 | 1/1 (100%) | 1/1 (100%) | too few | 0.08 / 0.03 | too few |
| marked as a guess | 2 | 2/2 (100%) | 1/2 (50%) | too few | 0.05 / 0.88 | too few |
| a military launch, however claimed | 3 | 3/3 (100%) | 3/3 (100%) | too few | 0.06 / 0.16 | too few |
| a military launch, reported or worked out | 2 | 2/2 (100%) | 2/2 (100%) | too few | 0.05 / 0.12 | too few |

| series claims, one day ahead, China | right | 95% range |
|---|---|---|
| announced | 18/20 (90%) | 68 to 99% |
| reported | 32/33 (97%) | 84 to 100% |
| worked out | 13/17 (76%) | 50 to 93% |
| not stated | 23/26 (88%) | 70 to 98% |
| reported or worked out | 45/50 (90%) | 78 to 97% |
| named after a title that said unknown | 15/15 (100%) | 78 to 100% |
| marked as a guess | 9/11 (82%) | 48 to 98% |
| a military launch, however claimed | 18/19 (95%) | 74 to 100% |
| a military launch, reported or worked out | 15/16 (94%) | 70 to 100% |

### How many launches get a call, 2023 on

| launches | flown | repeat-area call | a series claimed a day ahead | either |
|---|---|---|---|---|
| all but Starlink | 752 | 94/752 (12%) | 108/752 (14%) | 173/752 (23%) |
| China | 320 | 77/320 (24%) | 57/320 (18%) | 114/320 (36%) |

### Rates a claim would carry (Starlink left out)

| days before | firmness | launches | right | 95% range |
|---|---|---|---|---|
| at lift-off | stated | all | 195/206 (95%) | 91 to 97% |
| at lift-off | stated | China | 108/116 (93%) | 87 to 97% |
| at lift-off | guessed | all | 13/15 (87%) | 60 to 98% |
| at lift-off | guessed | China | 11/13 (85%) | 55 to 98% |
| 1 d | stated | all | 183/195 (94%) | 89 to 97% |
| 1 d | stated | China | 98/106 (92%) | 86 to 97% |
| 1 d | guessed | all | 12/14 (86%) | 57 to 98% |
| 1 d | guessed | China | 9/11 (82%) | 48 to 98% |
| 3 d | stated | all | 165/175 (94%) | 90 to 97% |
| 3 d | stated | China | 84/90 (93%) | 86 to 98% |
| 3 d | guessed | all | 9/11 (82%) | 48 to 98% |
| 3 d | guessed | China | 6/8 (75%) | 35 to 97% |
| 7 d | stated | all | 132/138 (96%) | 91 to 98% |
| 7 d | stated | China | 57/59 (97%) | 88 to 100% |
| 7 d | guessed | all | 2/2 (100%) | 16 to 100% |
| 7 d | guessed | China | 1/1 (100%) | 2 to 100% |

Series claims that stood a day ahead and missed:

| launch | site | said | firmness | flew |
|---|---|---|---|---|
| 2016-06-04 | Plesetsk | Kosmos (Russian military) | stated | Not classified (Geo-IK-2 No. 12) |
| 2019-05-27 | Plesetsk | GLONASS | stated | Kosmos (Russian military) (Kosmos-2534) |
| 2020-03-16 | Plesetsk | GLONASS | stated | Kosmos (Russian military) (Kosmos-2545) |
| 2020-07-10 | Jiuquan | CentiSpace | stated | Gaofen (Jilin Gaofen 02E) |
| 2021-07-04 | Jiuquan | Gaofen | stated | Fengyun (Feng Yun 3E) |
| 2021-07-06 | Xichang | Tianlian | stated | Not classified (Tian Lian 1-05) |
| 2021-08-24 | Jiuquan | TJS | stated | Test flight (RSW) |
| 2022-03-05 | Xichang | GalaxySpace | stated | Not classified (Yinhe 2-01/06) |
| 2022-12-29 | Xichang | BeiDou | guessed | Shiyan (Shiyan 10-02) |
| 2023-02-24 | Jiuquan | SuperView | stated | Earth observation (other) (Helusi 1) |
| 2023-06-15 | Taiyuan | Jilin-1 | stated | Gaofen (Jilin-1) |
| 2024-05-09 | Xichang | Shiyan | stated | Zhihui Tianwang (Zhuhui Tianwang 1-01) |
| 2024-12-03 | Xichang | Zhihui Tianwang | guessed | TJS (TJS 13) |
| 2025-09-13 | Plesetsk | Kosmos (Russian military) | stated | GLONASS (Kosmos-2595/2596) |
