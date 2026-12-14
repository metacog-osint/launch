# Public claims: how often forum threads named the payload and the vehicle before launch (14 Dec 2026)

Forum members write what they think a launch will carry, and on which vehicle, in the title of its thread, and rewrite
it as they learn more. `launch/claims.py` reads those titles as they stood before lift-off. This note says how often
they were right, and whether they improve the payload call that repeated closure areas make
([repeat-areas.md](repeat-areas.md)). No call on the site uses them yet.

## What it shows

- **Claims made before launch were nearly always right.** Starlink left out, the payload in 97% (415 of 426) and the
  vehicle in 96% (544 of 569), against 42% and 45% for the base rate on the same launches.
- **China too:** payload 95% (172 of 182) against 42%, vehicle 93% (291 of 313) against 29%.
- **Early claims are as good as late ones.** Seven days ahead Chinese payload claims were right in 86 of 87.
- **A question mark means something.** Claims marked as a guess were right in 74% (payload, 20 of 27) and 64% (vehicle,
  44 of 69).
- **Half the launches have no claim on file:** 536 of 1,114 flown in 2023 to 2026. Where a Chinese launch has a title, it
  names no payload in 42%. In Chinese military launches with a title, 23 of 24 payload claims were right, and 29 more
  titles named none.
- **They add nothing sure to a repeat-area call, and a lot where there is none.** A day ahead, the repeat-area calls are
  right in 116 of 148 with or without claims. On the 169 launches with a series claimed and no repeat-area call, the
  claim was right in 93%, the base rate in 52%; the Brier score fell from 0.218 to 0.071 (gain 0.147, 95% range 0.103 to
  0.187).

## What it would mean for a call

Measured here, not in use: where the repeat areas make no call, a series claimed a day or more ahead could be named at
the rate of claims as firm as it: 94% stated (183 of 195, 95% range 89 to 97%), 86% guessed (12 of 14, 57 to 98%, too
few to lean on). Where the repeat areas do make a call, the claim is worth showing beside it and changes no number.

**Nothing feeds it in time.** These titles come from archived pages, copied weeks or months after the launches. A call
before lift-off needs a claim read before lift-off, and no source Launch collects holds one regularly.

## Method

- **What flew:** the published History list (`data/launches.json`, generated 2026-12-14T17:56Z), orbital launches.
- **Claims:** the thread titles of two forums, NASASpaceflight (English) and Novosti Kosmonavtiki (Russian), from archived
  copies. The tables use every page held on 14 Dec 2026, more than `history/nsf_wayback.json` and
  `history/forums_nk.json` hold today. On those committed files alone the result is the same on fewer launches: payload
  148 of 154 (96%) against 48%, vehicle 237 of 248 (96%) against 40%, Starlink left out; where no repeat-area call is
  made, 50 of 53 against 30.
- **Before lift-off only.** A reply keeps the title its thread had when it was written, so each title is dated by the first
  reply that shows it. A thread's first title counts only when something shows it stood before lift-off, since every
  reply's title can be rewritten at once. The tables marked "sure time only" keep the titles whose date is certain, and
  give the same rates.
- **Right:** the vehicle is one of those named; the series named is among the launch's programmes, or the name stands in
  the launch's own names. What neither rule settled was judged one by one (`HAND` in `tools/backtest_claims.py`, with
  reasons). The call test is stricter: the series named must be the launch's own.
- **One launch is one case.** The titles of a thread are one origin; where both forums have a thread the launch counts
  once.
- **Base rate:** from the launches flown before each alone, the series that vehicle had flown most from that site, or the
  vehicle that site had flown most, recent ones counting more (exp(-age / 3 years)). It is given the true site, and for
  the payload the true vehicle.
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

- **People name a payload when they know it.** The rates hold for launches someone named, not for the silent ones. Many
  names had been announced by the agency or the operator: these are claims, not all of them guesses.
- **Grade and author cannot be compared.** Nearly every claim is a forum title, grade C. The social posts and news items on
  file hold almost none from before a launch.
- **Four threads tied to the wrong launch are left out.** Every tie was checked against its thread's last title, whatever
  the claim said. A Starlink thread tied to another Starlink launch would not show in that check.
- Only the first page of most Novosti Kosmonavtiki threads is archived, so a correction made later can be missing.
- "Kosmos" is the name every Russian military satellite gets. Claiming it is right and says little; one row leaves it out.
- The rules were written after seeing these launches. No claim has yet been scored on a launch that had not flown.

## Tables: the claims

launches.json generated 2026-12-14T17:56:05Z. 1360 orbital launches have a thread tied to them, 787 a title shown to have stood before lift-off (the first 2013-07-25).

### How much is on file

| year | flown | title on file | vehicle named | payload named | no claim on file |
|---|---|---|---|---|---|
| 2023 | 223 | 85/223 (38%) | 80/223 (36%) | 51/223 (23%) | 138/223 (62%) |
| 2024 | 263 | 173/263 (66%) | 171/263 (65%) | 137/263 (52%) | 90/263 (34%) |
| 2025 | 330 | 234/330 (71%) | 234/330 (71%) | 192/330 (58%) | 96/330 (29%) |
| 2026 | 298 | 86/298 (29%) | 86/298 (29%) | 77/298 (26%) | 212/298 (71%) |
| all | 1114 | 578/1114 (52%) | 571/1114 (51%) | 457/1114 (41%) | 536/1114 (48%) |

### Payload

| launches | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| all | 787 | 151/787 (19%) | 628 | 617/628 (98%) | 383/628 (61%) | +37 (+30 to +46) |
| all but Starlink | 585 | 151/585 (26%) | 426 | 415/426 (97%) | 181/426 (42%) | +55 (+49 to +61) |
| China | 325 | 137/325 (42%) | 182 | 172/182 (95%) | 76/182 (42%) | +53 (+45 to +60) |
| Russia | 85 | 2/85 (2%) | 83 | 82/83 (99%) | 55/83 (66%) | +33 (+20 to +46) |
| United States | 260 | 5/260 (2%) | 254 | 254/254 (100%) | 207/254 (81%) | +19 (+13 to +26) |
| United States but Starlink | 58 | 5/58 (9%) | 52 | 52/52 (100%) | 5/52 (10%) | +90 (+76 to +98) |
| other countries | 117 | 7/117 (6%) | 109 | 109/109 (100%) | 45/109 (41%) | +59 (+47 to +70) |
| NASASpaceflight forum | 415 | 61/415 (15%) | 353 | 352/353 (100%) | 259/353 (73%) | +26 (+20 to +37) |
| Novosti Kosmonavtiki forum | 440 | 123/440 (28%) | 310 | 300/310 (97%) | 145/310 (47%) | +50 (+43 to +57) |
| China, stated | 325 | 137/325 (42%) | 164 | 158/164 (96%) | 71/164 (43%) | +53 (+45 to +61) |
| China, guessed | 325 | 137/325 (42%) | 18 | 14/18 (78%) | 5/18 (28%) | +50 (+28 to +75) |
| China, a series named | 325 | 137/325 (42%) | 141 | 135/141 (96%) | 67/141 (48%) | +48 (+39 to +57) |
| China, military or PLA owner | 53 | 29/53 (55%) | 24 | 23/24 (96%) | 13/24 (54%) | +42 (+22 to +65) |

#### Payload, by days before lift-off

| China: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 325 | 137/325 (42%) | 182 | 172/182 (95%) | 76/182 (42%) | +53 (+45 to +60) |
| 1 h | 322 | 150/322 (47%) | 165 | 156/165 (95%) | 72/165 (44%) | +51 (+42 to +59) |
| 6 h | 316 | 146/316 (46%) | 163 | 154/163 (94%) | 71/163 (44%) | +51 (+42 to +59) |
| 1 d | 300 | 142/300 (47%) | 153 | 145/153 (95%) | 69/153 (45%) | +50 (+41 to +58) |
| 3 d | 247 | 113/247 (46%) | 129 | 122/129 (95%) | 55/129 (43%) | +52 (+43 to +61) |
| 7 d | 163 | 73/163 (45%) | 87 | 86/87 (99%) | 39/87 (45%) | +54 (+43 to +64) |
| 14 d | 116 | 47/116 (41%) | 65 | 65/65 (100%) | 32/65 (49%) | +51 (+39 to +63) |
| 30 d | 70 | 23/70 (33%) | 46 | 46/46 (100%) | 22/46 (48%) | +52 (+37 to +69) |

| all but Starlink: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 585 | 151/585 (26%) | 426 | 415/426 (97%) | 181/426 (42%) | +55 (+49 to +61) |
| 1 h | 582 | 164/582 (28%) | 409 | 399/409 (98%) | 177/409 (43%) | +54 (+48 to +61) |
| 6 h | 576 | 160/576 (28%) | 407 | 397/407 (98%) | 176/407 (43%) | +54 (+48 to +61) |
| 1 d | 560 | 158/560 (28%) | 395 | 386/395 (98%) | 173/395 (44%) | +54 (+47 to +61) |
| 3 d | 500 | 129/500 (26%) | 364 | 356/364 (98%) | 154/364 (42%) | +55 (+48 to +62) |
| 7 d | 397 | 87/397 (22%) | 305 | 303/305 (99%) | 125/305 (41%) | +58 (+51 to +66) |
| 14 d | 321 | 57/321 (18%) | 258 | 258/258 (100%) | 102/258 (40%) | +60 (+53 to +68) |
| 30 d | 247 | 29/247 (12%) | 216 | 216/216 (100%) | 84/216 (39%) | +61 (+53 to +70) |

| China, titles with a sure time only: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 226 | 93/226 (41%) | 128 | 124/128 (97%) | 56/128 (44%) | +53 (+45 to +61) |
| 1 h | 215 | 99/215 (46%) | 111 | 108/111 (97%) | 52/111 (47%) | +50 (+41 to +59) |
| 6 h | 212 | 97/212 (46%) | 110 | 107/110 (97%) | 51/110 (46%) | +51 (+42 to +59) |
| 1 d | 185 | 87/185 (47%) | 94 | 91/94 (97%) | 46/94 (49%) | +48 (+38 to +57) |
| 3 d | 143 | 63/143 (44%) | 77 | 75/77 (97%) | 39/77 (51%) | +47 (+36 to +58) |
| 7 d | 89 | 37/89 (42%) | 50 | 49/50 (98%) | 30/50 (60%) | +38 (+27 to +49) |
| 14 d | 57 | 21/57 (37%) | 35 | 35/35 (100%) | 21/35 (60%) | +40 (+28 to +52) |
| 30 d | 34 | 11/34 (32%) | 23 | 23/23 (100%) | 11/23 (48%) | +52 (+32 to +74) |

#### Payload: every different claim made before lift-off

| launches | firmness | right | made a day or more ahead | made in the last day |
|---|---|---|---|---|
| all | stated | 658/671 (98%) | 627/639 (98%) | 31/32 (97%) |
| all | guessed | 20/27 (74%) | 16/21 (76%) | 4/6 (67%) |
| all but Starlink | stated | 455/468 (97%) | 424/436 (97%) | 31/32 (97%) |
| all but Starlink | guessed | 20/27 (74%) | 16/21 (76%) | 4/6 (67%) |
| China | stated | 175/184 (95%) | 149/157 (95%) | 26/27 (96%) |
| China | guessed | 14/21 (67%) | 11/16 (69%) | 3/5 (60%) |
| Russia | stated | 85/86 (99%) | 84/85 (99%) | 1/1 (100%) |
| Russia | guessed | 2/2 (100%) | 2/2 (100%) | 0/0 |
| United States | stated | 262/263 (100%) | 262/263 (100%) | 0/0 |
| United States | guessed | 1/1 (100%) | 1/1 (100%) | 0/0 |
| United States but Starlink | stated | 59/60 (98%) | 59/60 (98%) | 0/0 |
| United States but Starlink | guessed | 1/1 (100%) | 1/1 (100%) | 0/0 |
| other countries | stated | 136/138 (99%) | 132/134 (99%) | 4/4 (100%) |
| other countries | guessed | 3/3 (100%) | 2/2 (100%) | 1/1 (100%) |

#### Payload claims that stood at lift-off and were wrong: 11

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
| 2025-11-19 | Jiuquan | Shiyan-30A-C | stated | Shi Jian 30A-C |

### Vehicle

| launches | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| all | 787 | 16/787 (2%) | 771 | 746/771 (97%) | 456/771 (59%) | +38 (+27 to +49) |
| all but Starlink | 585 | 16/585 (3%) | 569 | 544/569 (96%) | 254/569 (45%) | +51 (+43 to +59) |
| China | 325 | 12/325 (4%) | 313 | 291/313 (93%) | 92/313 (29%) | +64 (+53 to +73) |
| Russia | 85 | 1/85 (1%) | 84 | 82/84 (98%) | 45/84 (54%) | +44 (+30 to +57) |
| United States | 260 | 0/260 (0%) | 260 | 260/260 (100%) | 251/260 (97%) | +3 (+2 to +7) |
| United States but Starlink | 58 | 0/58 (0%) | 58 | 58/58 (100%) | 49/58 (84%) | +16 (+8 to +27) |
| other countries | 117 | 3/117 (3%) | 114 | 113/114 (99%) | 68/114 (60%) | +39 (+26 to +53) |
| NASASpaceflight forum | 415 | 0/415 (0%) | 415 | 411/415 (99%) | 316/415 (76%) | +23 (+13 to +40) |
| Novosti Kosmonavtiki forum | 440 | 17/440 (4%) | 423 | 400/423 (95%) | 164/423 (39%) | +56 (+48 to +62) |
| China, stated | 325 | 12/325 (4%) | 270 | 260/270 (96%) | 77/270 (29%) | +68 (+57 to +78) |
| China, guessed | 325 | 12/325 (4%) | 43 | 31/43 (72%) | 15/43 (35%) | +37 (+16 to +54) |

#### Vehicle, by days before lift-off

| China: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 325 | 12/325 (4%) | 313 | 291/313 (93%) | 92/313 (29%) | +64 (+53 to +73) |
| 1 h | 322 | 14/322 (4%) | 308 | 287/308 (93%) | 90/308 (29%) | +64 (+54 to +73) |
| 6 h | 316 | 14/316 (4%) | 302 | 280/302 (93%) | 89/302 (29%) | +63 (+53 to +72) |
| 1 d | 300 | 15/300 (5%) | 285 | 264/285 (93%) | 85/285 (30%) | +63 (+53 to +72) |
| 3 d | 247 | 17/247 (7%) | 230 | 216/230 (94%) | 64/230 (28%) | +66 (+56 to +75) |
| 7 d | 163 | 14/163 (9%) | 149 | 140/149 (94%) | 36/149 (24%) | +70 (+57 to +81) |
| 14 d | 116 | 10/116 (9%) | 106 | 102/106 (96%) | 24/106 (23%) | +74 (+59 to +86) |
| 30 d | 70 | 6/70 (9%) | 64 | 61/64 (95%) | 7/64 (11%) | +84 (+71 to +94) |

| all but Starlink: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 585 | 16/585 (3%) | 569 | 544/569 (96%) | 254/569 (45%) | +51 (+43 to +59) |
| 1 h | 582 | 18/582 (3%) | 564 | 540/564 (96%) | 252/564 (45%) | +51 (+43 to +59) |
| 6 h | 576 | 18/576 (3%) | 558 | 533/558 (96%) | 251/558 (45%) | +51 (+43 to +58) |
| 1 d | 560 | 20/560 (4%) | 540 | 516/540 (96%) | 246/540 (46%) | +50 (+42 to +58) |
| 3 d | 500 | 22/500 (4%) | 478 | 461/478 (96%) | 222/478 (46%) | +50 (+42 to +58) |
| 7 d | 397 | 18/397 (5%) | 379 | 366/379 (97%) | 182/379 (48%) | +49 (+40 to +57) |
| 14 d | 321 | 12/321 (4%) | 309 | 302/309 (98%) | 152/309 (49%) | +49 (+39 to +58) |
| 30 d | 247 | 9/247 (4%) | 238 | 232/238 (97%) | 113/238 (47%) | +50 (+41 to +60) |

| China, titles with a sure time only: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 226 | 5/226 (2%) | 221 | 209/221 (95%) | 60/221 (27%) | +67 (+55 to +78) |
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
| all | stated | 712/739 (96%) | 686/710 (97%) | 26/29 (90%) |
| all | guessed | 44/69 (64%) | 39/62 (63%) | 5/7 (71%) |
| all but Starlink | stated | 510/537 (95%) | 484/508 (95%) | 26/29 (90%) |
| all but Starlink | guessed | 44/69 (64%) | 39/62 (63%) | 5/7 (71%) |
| China | stated | 258/277 (93%) | 234/250 (94%) | 24/27 (89%) |
| China | guessed | 40/65 (62%) | 35/58 (60%) | 5/7 (71%) |
| Russia | stated | 83/87 (95%) | 82/86 (95%) | 1/1 (100%) |
| Russia | guessed | 2/2 (100%) | 2/2 (100%) | 0/0 |
| United States | stated | 260/260 (100%) | 260/260 (100%) | 0/0 |
| United States | guessed | 0/0 | 0/0 | 0/0 |
| United States but Starlink | stated | 58/58 (100%) | 58/58 (100%) | 0/0 |
| United States but Starlink | guessed | 0/0 | 0/0 | 0/0 |
| other countries | stated | 111/115 (97%) | 110/114 (96%) | 1/1 (100%) |
| other countries | guessed | 2/2 (100%) | 2/2 (100%) | 0/0 |

#### Vehicle claims that stood at lift-off and were wrong: 25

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

Launches with a title in both forums: 68; both name a payload in 35, one alone in 13, neither in 20.

## Tables: with the repeat-area call

### Where the repeat areas make a call

| launches | n | repeat areas right | with claims right | gain, points (95% range) | Brier without / with | Brier gain (95% range) |
|---|---|---|---|---|---|---|
| at lift-off: every repeat-area call | 148 | 116/148 (78%) | 119/148 (80%) | +2 (+0 to +4) | 0.176 / 0.156 | +0.020 (+0.008 to +0.035) |
| at lift-off: those with a claim too | 49 | 44/49 (90%) | 47/49 (96%) | +6 (+0 to +14) | 0.114 / 0.053 | +0.061 (+0.023 to +0.105) |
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
| at lift-off: all but Starlink | 184 | 90/184 (49%) | 172/184 (93%) | +45 (+37 to +52) | 0.215 / 0.065 | +0.150 (+0.108 to +0.192) |
| at lift-off: China | 101 | 37/101 (37%) | 92/101 (91%) | +54 (+44 to +65) | 0.203 / 0.085 | +0.117 (+0.065 to +0.175) |
| 1 d: all but Starlink | 169 | 88/169 (52%) | 157/169 (93%) | +41 (+33 to +49) | 0.218 / 0.071 | +0.147 (+0.103 to +0.187) |
| 1 d: China | 86 | 35/86 (41%) | 78/86 (91%) | +50 (+40 to +61) | 0.207 / 0.091 | +0.116 (+0.058 to +0.174) |
| 3 d: all but Starlink | 150 | 76/150 (51%) | 140/150 (93%) | +43 (+34 to +52) | 0.222 / 0.069 | +0.152 (+0.103 to +0.196) |
| 3 d: China | 70 | 26/70 (37%) | 64/70 (91%) | +54 (+38 to +69) | 0.203 / 0.085 | +0.118 (+0.045 to +0.182) |
| 7 d: all but Starlink | 116 | 62/116 (53%) | 110/116 (95%) | +41 (+31 to +53) | 0.226 / 0.056 | +0.170 (+0.116 to +0.217) |
| 7 d: China | 42 | 17/42 (40%) | 40/42 (95%) | +55 (+32 to +73) | 0.184 / 0.057 | +0.127 (+0.033 to +0.206) |
| 1 d: all but Starlink and unnamed Kosmos | 149 | 72/149 (48%) | 139/149 (93%) | +45 (+37 to +54) | 0.230 / 0.069 | +0.161 (+0.115 to +0.209) |

### How many launches get a call, 2023 on

| launches | flown | repeat-area call | a series claimed a day ahead | either |
|---|---|---|---|---|
| all but Starlink | 752 | 94/752 (12%) | 108/752 (14%) | 173/752 (23%) |
| China | 320 | 77/320 (24%) | 57/320 (18%) | 114/320 (36%) |

### Rates a claim would carry (Starlink left out)

| days before | firmness | launches | right | 95% range |
|---|---|---|---|---|
| at lift-off | stated | all | 206/218 (94%) | 91 to 97% |
| at lift-off | stated | China | 119/128 (93%) | 87 to 97% |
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
