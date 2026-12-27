# Forum thread titles: how often they named the payload and the vehicle before launch (25 Dec 2026)

Members of two launch forums write what they think a launch will carry, and on which vehicle, in the title of its
thread, and rewrite it as they learn more. `launch/claims.py` reads those titles as they stood before lift-off. This
note says how often they were right, how many of them were guesses, and whether they improve the payload call that
repeated closure areas make ([repeat-areas.md](repeat-areas.md)). Where the closure areas give no call, a reviewed
public claim names the series at the rates measured here (`launch/claimcall.py`).

**Run again on 24 Dec 2026.** The NASASpaceflight launch threads now go back to 2012, so 1,679 launches have a title
shown to have stood before lift-off, against 798 on 14 Dec. The reader was corrected for older titles: it now drops a
leading "LIVE" or "SCRUBBED", reads a launch company's name before the vehicle, skips a flight number and two more
spellings of Russian sites, and reads X-37B as a US Space Force payload instead of the Chinese reusable spacecraft.
The rates a claim carries moved from 90% to 84% for one reported by others and from 72% to 74% for one worked out
(launch-1.77).

**Run again on 25 Dec 2026.** A Novosti Kosmonavtiki thread whose replies show one title no longer dates that title
by its first reply. A rename can be shown on every reply, so the time of the first reply can be months or years
before the title was set. Such a title now counts only where an archived copy of the page from before lift-off
shows it. This took out 14 of the forum's titles on 14 launches. One more stays, since its copy predates lift-off.
1,673 launches now have a title shown to have stood before lift-off. The right rates did not move, and neither did
the rates a claim carries.

**What 306 more claims rested on, 25 Dec 2026.** The payload claims on Chinese launches added with the older
NASASpaceflight threads were read for what they rested on, so the split now rests on 472 threads instead of 166. The
rates a claim carries moved from 84% to 86% for one reported by others and from 74% to 79% for one worked out
(launch-1.79).

**Programme names, 27 Dec 2026 (launch-1.86).** Four kinds of GCAT name left a launch outside its own series, so a right
claim or call scored as a miss: Glonass-M launches listed as "Kosmos" with "Uragan-M" only in the mission field, Yinhe
and Tian Lian written with a space, and Jilin-1 satellites named "Gaofen" (the first programme found was Gaofen).
31 launches of the History list changed programmes (`launch/programs.py`, cases in `tests/test_programme_names.py`).
Re-run on the published list with those programmes recomputed: a claim named the launch's own series at lift-off in
332 of 368 launches other than Starlink (90%) before, 346 of 368 (94%)
after; on Chinese launches 179 of 212 (84%) before, 191 of 212 (90%) after. Four of the hand rulings (`HAND`) are
dropped because the rule now settles them, and the tables of `backtest_claims.py` do not move. Two threads about
Yinhe still keep theirs, since the rule does not settle them.

**Delta IV names, 27 Dec 2026 (launch-1.87).** All 28 Delta IV launches of the History list were named Delta IV
Heavy; 17 of them flew a Medium or Medium+ and now carry GCAT's own configuration (Delta IV Medium, Medium+ (4,2),
(5,2) or (5,4)), and a title that says only "Delta IV" is named Delta IV. Re-run on the published list with those
names recomputed: the vehicle and payload claim rates did not move; the payload base rate from the vehicle and site
rose from 668 to 670 of 1,299 (51% to 52%); the vehicle-call tables did not move. The call back-test's rows moved
by a point or less (the claim's gain over the base rate at lift-off stayed +57 points).

## Results

- **Most right claims were not guesses.** On Chinese launches, what each payload claim rested on was read from the
  replies made up to then, with the outcome hidden. These are the claims standing at lift-off:

| the claim was | right | 95% range | base rate on the same launches |
|---|---|---|---|
| announced by the operator, the maker, an agency or state media | 97 of 98 (99%) | 94 to 100% | 20% |
| reported by other watchers | 114 of 120 (95%) | 89 to 98% | 36% |
| worked out by a member from drop zones, the orbit or an earlier launch | 31 of 39 (79%) | 64 to 91% | 49% |
| not stated | 49 of 55 (89%) | 78 to 96% | 51% |

- **A guess is right about 4 times in 5.** Claims a member worked out were right in 79%. Claims with a question mark,
  in all countries, were right in 60 of 80 for the payload (75%) and 78 of 119 for the vehicle (66%).
- **All claims together**, Starlink left out: the payload claim was right in 98% (937 of 958) against 35% for the base
  rate, and the vehicle claim in 97% (1,170 of 1,206) against 51%. On Chinese launches the payload claim was right in
  94% (323 of 344) against 38%, and the vehicle claim in 95% (460 of 486) against 34%.
- **A quarter of recent launches have no claim on file.** 320 of the 1,122 launches flown from 2023 to 2026 have none,
  most of them from 2026, which the archived pages barely reach yet. Where a Chinese launch has a title, it names no
  payload in 29%. Of 120 Chinese military launches with a title, 39 titles named no payload, and 70 of the 78 claims
  that did were right.
- **Claims add little to a repeat-area call, and a lot where there is none.** A day ahead, the repeat-area calls are
  right in 116 of 148. Putting a claim first makes it 120 of 148. The two named different series on 6 launches, and the
  claim was right on 5 of them. Among the claims read as reported by others or worked out, the repeat areas were right on 5 of 5 and the claims on 4 of 5. On the 357 launches with a
  series claimed a day ahead and no repeat-area call, Starlink left out, the claim was right in 91% and the base rate
  in 39%.

## Launches whose payload the schedule did not name

**The direct test still has no cases.** What the launch schedule (Launch Library 2) said before lift-off is stored only
from 18 November 2026, and the newest launch with a thread title on file flew on 19 July 2026.

Stand-ins, all Chinese launches with a series claimed a day ahead and no repeat-area call:

| stand-in | base rate right | claim right | gain, points (95% range) | Brier gain (95% range) |
|---|---|---|---|---|
| claim worked out | 6 of 18 | 12 of 18 | +33 (+14 to +60) | +0.18 (-0.14 to +0.58) |
| claim reported or worked out and never announced | 30 of 96 | 81 of 96 | +53 (+42 to +64) | +0.59 (+0.41 to +0.78) |
| named after a title that said the payload was unknown | 7 of 34 | 26 of 34 | +56 (+38 to +72) | +0.52 (+0.22 to +0.82) |
| military launch, claim reported or worked out | 17 of 40 | 34 of 40 | +42 (+26 to +60) | +0.41 (+0.17 to +0.68) |

The gain does not come from announced launches alone. For guesses proper it rests on 18 launches, and the Brier range
takes in zero.

## The call that uses them

Where the repeat areas make a call, a claim changes nothing: the claims Launch would use add nothing there. Where they
make none, a reviewed claim posted before lift-off names the series at the rate of claims resting on the same thing:

- **86% for one reported by others**: 108 of 125 series claims on Chinese launches a day ahead that were reported or
  worked out and not announced (95% range 79 to 92%). It was 38 of 45 (84%) before the 306 newer claims were read,
  and 45 of 50 (90%) on 14 Dec 2026. Among the wrong ones are a Yunyao claim for a Jilin-1 launch and a TJS claim
  for a test flight.
- **79% for a guess**, worked out or marked with a question mark: 31 of 39 claims at lift-off (95% range 64 to 91%).
  It was 17 of 23 (74%).

The rate of all claims together, 94% on Chinese launches, mixes in announced payloads and is too high for a rumour.

**Little feeds it in time.** These titles come from archived pages, copied weeks or months after the launches. A call
before lift-off needs a claim read before lift-off, from Bluesky, news or posts read by hand, and the reviewed file
`history/claims_live.json` was still empty on 24 Dec 2026.

## Method

- **What flew:** the published History list (`data/launches.json`, generated 2026-12-25T15:46:23Z), orbital launches.
- **Claims:** the thread titles of two forums, from archived copies: NASASpaceflight in English
  (`history/nsf_wayback.json`, 3,298 launch threads back to 2012, 24 Dec 2026) and Novosti Kosmonavtiki in Russian
  (`history/forums_nk.json`, 21 Dec 2026).
- **Before lift-off only.** A reply keeps the title its thread had when it was written, so each title is dated by the first
  reply that shows it. A thread's first title counts only when something shows it stood before lift-off, since every
  reply's title can be rewritten at once. The tables marked "sure time only" keep the titles whose date is certain, and
  give the same rates.
- **The forums' clocks.** On NASASpaceflight, 1,174 short replies that report a lift-off were measured on 24 Dec 2026
  in three periods (2012 to 2016, 2017 to 2021, 2022 to 2026). In each, the replies written in British summer time
  stand a minute after the lift-off as shown, and those from the rest of the year 59 minutes before it, so the
  correction in `forums.nsf_clock` holds for every year. Novosti Kosmonavtiki shows Moscow time, UTC+3. Moscow kept
  UTC+4 from March 2011 to October 2014, but no title from that forum here is older than 2020.
- **Right:** the vehicle is one of those named. The series named is among the launch's programmes, or the name stands in
  the launch's own names. What neither rule settled was judged one by one (`HAND` in `tools/backtest_claims.py`, with
  reasons). The call test is stricter: the series named must be the launch's own.
- **What a claim rested on** (`RESTED` in the same file) was read by hand for 472 threads that claim a payload on a
  Chinese launch, crew, cargo and lunar flights left out. The first 166 were read by one reader, who had judged some
  of the same claims right or wrong before, so the outcome was hidden from the reading but was not always unknown.
  The other 306 (302 from NASASpaceflight, 4 from Novosti Kosmonavtiki) were read on 25 Dec 2026 from the archived
  replies written up to the time the claim that stood last before lift-off was first shown, with the launch's
  outcome and label left out of what the readers saw. Where the only archived copy of a thread's first post was
  edited after lift-off (267 threads), its text was withheld and the claim was read from the other replies. A random
  20 of the 306 were read a second time by another reader, and the two agreed on 16 (80%). Of the four that
  differed, two set worked out against not stated, and two set announced against reported where a post cited both a
  forum and a company's article. The first reading is the one kept. Outside China it was not read.
- **One launch is one case.** The titles of a thread are one origin. Where both forums have a thread, the launch counts
  once.
- **Base rate:** from the launches flown before each alone, the series that vehicle had flown most from that site, or the
  vehicle that site had flown most, recent ones counting more (exp(-age / 3 years)). It is given the true site, and for
  the payload the true vehicle.
- **Two Brier scores.** Most tables score the odds given to the one series named. That lets a wrong call off lightly when
  its odds were low, so the split by what a claim rested on scores every series the launch could carry.
- **Ranges** draw whole site-years, since launches come in campaigns.

Re-run:

```
python -X utf8 tools/backtest_claims.py --launches <dir>/launches.json
python -X utf8 tools/backtest_claim_calls.py --launches <dir>/launches.json
```

## How well the titles are read

On 14 Dec 2026, 110 random titles from threads the reader had not been written against were read one by one. In
English 3 of 50 payloads were missed and no vehicle, and in Russian 1 of 60 payloads and 8 of 60 vehicles. All were
claims missed, none read as something else. The causes were fixed, and a second random sample of 90 titles had 2
payload errors and no vehicle error.

On 24 Dec 2026, 50 random titles from NASASpaceflight threads before 2020 were read the same way, after the fixes for
older titles. The payload was missed in 4 and never read as something else. The vehicle was missed in 9 and read
wrongly in 1, where a Delta IV Medium+ was read as a Delta IV Heavy. Most misses come from titles of 2012 to 2016
that separate their parts with commas or double spaces. A missed claim is left out of the scores and is never counted as wrong.

## Limits

- **People name a payload when they know it.** The rates hold for launches someone named. They say nothing about the silent ones.
- **What a claim rested on is what the replies say.** A member may know more than they write. 55 claims give no reason,
  and the first post, where a thread's starter often gives a source, could not be read for most of the 306 newer threads.
- **Vehicle claims were not read for what they rested on.** The question mark (66%) is the nearest measure.
- **Grade and author cannot be compared.** Nearly every claim is a forum title, grade C. The social posts and news items on
  file hold almost none from before a launch.
- **Many claims are left unscored.** Where a payload is no series and GCAT spells its name differently, as with an NRO
  mission and its USA number, no rule settles the claim and it is not scored. The list at the end of the claim
  tables gives them.
- **GCAT's programmes miss some series.** A Glonass-M launch is listed only as Kosmos, and GalaxySpace's and some
  Tianlian launches have no series. Claims on them were settled by hand here, but the strict call test counts them as
  misses.
- **Four threads tied to the wrong launch are left out.** Put back, with two titles about other launches, the payload claims are
  right in 1,279 of 1,300 instead of 1,278 of 1,299, and the vehicle claims in 1,512 of 1,548 instead of 1,511 of 1,547. A Starlink thread
  tied to another Starlink launch would not show in that check.
- Only the first page of most Novosti Kosmonavtiki threads is archived, so a correction made later can be missing.
- "Kosmos" is the name every Russian military satellite gets. Claiming it is right and says little, so one row leaves it out.
- The rules were written after seeing these launches. No claim has yet been scored on a launch that had not flown.

## Tables: the claims

launches.json generated 2026-12-25T15:46:23Z. 1932 orbital launches have a thread tied to them, 1673 a title shown to have stood before lift-off (the first 2012-01-09).

### How much is on file

| year | flown | title on file | vehicle named | payload named | no claim on file |
|---|---|---|---|---|---|
| 2023 | 223 | 201/223 (90%) | 197/223 (88%) | 167/223 (75%) | 22/223 (10%) |
| 2024 | 263 | 234/263 (89%) | 231/263 (88%) | 199/263 (76%) | 29/263 (11%) |
| 2025 | 330 | 269/330 (82%) | 268/330 (81%) | 221/330 (67%) | 61/330 (18%) |
| 2026 | 306 | 98/306 (32%) | 96/306 (31%) | 83/306 (27%) | 208/306 (68%) |
| all | 1122 | 802/1122 (71%) | 792/1122 (71%) | 670/1122 (60%) | 320/1122 (29%) |

### Payload

| launches | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| all | 1673 | 232/1673 (14%) | 1299 | 1278/1299 (98%) | 673/1299 (52%) | +47 (+42 to +52) |
| all but Starlink | 1331 | 231/1331 (17%) | 958 | 937/958 (98%) | 336/958 (35%) | +63 (+58 to +68) |
| China | 535 | 155/535 (29%) | 344 | 323/344 (94%) | 130/344 (38%) | +56 (+50 to +62) |
| Russia | 199 | 50/199 (25%) | 138 | 138/138 (100%) | 81/138 (59%) | +41 (+31 to +52) |
| United States | 670 | 15/670 (2%) | 599 | 599/599 (100%) | 380/599 (63%) | +37 (+31 to +45) |
| United States but Starlink | 328 | 14/328 (4%) | 258 | 258/258 (100%) | 43/258 (17%) | +83 (+76 to +89) |
| other countries | 269 | 12/269 (4%) | 218 | 218/218 (100%) | 82/218 (38%) | +62 (+56 to +69) |
| NASASpaceflight forum | 1591 | 213/1591 (13%) | 1232 | 1214/1232 (99%) | 648/1232 (53%) | +46 (+41 to +52) |
| Novosti Kosmonavtiki forum | 374 | 121/374 (32%) | 247 | 237/247 (96%) | 113/247 (46%) | +50 (+42 to +57) |
| China, stated | 535 | 155/535 (29%) | 296 | 286/296 (97%) | 111/296 (38%) | +59 (+52 to +65) |
| China, guessed | 535 | 155/535 (29%) | 48 | 37/48 (77%) | 19/48 (40%) | +38 (+21 to +56) |
| China, a series named | 535 | 155/535 (29%) | 278 | 260/278 (94%) | 115/278 (41%) | +52 (+45 to +59) |
| China, military or PLA owner | 120 | 39/120 (32%) | 78 | 70/78 (90%) | 39/78 (50%) | +40 (+25 to +55) |

#### Payload, by days before lift-off

| China: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 535 | 155/535 (29%) | 344 | 323/344 (94%) | 130/344 (38%) | +56 (+50 to +62) |
| 1 h | 533 | 158/533 (30%) | 339 | 318/339 (94%) | 129/339 (38%) | +56 (+49 to +62) |
| 6 h | 530 | 156/530 (29%) | 338 | 317/338 (94%) | 129/338 (38%) | +56 (+49 to +62) |
| 1 d | 519 | 159/519 (31%) | 330 | 306/330 (93%) | 124/330 (38%) | +55 (+49 to +61) |
| 3 d | 475 | 139/475 (29%) | 305 | 282/305 (92%) | 113/305 (37%) | +55 (+49 to +62) |
| 7 d | 377 | 97/377 (26%) | 253 | 239/253 (94%) | 94/253 (37%) | +57 (+50 to +65) |
| 14 d | 312 | 70/312 (22%) | 215 | 208/215 (97%) | 80/215 (37%) | +60 (+52 to +68) |
| 30 d | 226 | 41/226 (18%) | 164 | 161/164 (98%) | 59/164 (36%) | +62 (+54 to +70) |

| all but Starlink: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 1331 | 231/1331 (17%) | 958 | 937/958 (98%) | 336/958 (35%) | +63 (+58 to +68) |
| 1 h | 1328 | 234/1328 (18%) | 952 | 931/952 (98%) | 334/952 (35%) | +63 (+58 to +67) |
| 6 h | 1324 | 233/1324 (18%) | 948 | 927/948 (98%) | 333/948 (35%) | +63 (+58 to +67) |
| 1 d | 1312 | 251/1312 (19%) | 932 | 908/932 (97%) | 330/932 (35%) | +62 (+57 to +67) |
| 3 d | 1254 | 234/1254 (19%) | 889 | 865/889 (97%) | 313/889 (35%) | +62 (+57 to +67) |
| 7 d | 1136 | 189/1136 (17%) | 820 | 806/820 (98%) | 283/820 (35%) | +64 (+59 to +69) |
| 14 d | 1030 | 158/1030 (15%) | 748 | 740/748 (99%) | 248/748 (33%) | +66 (+61 to +71) |
| 30 d | 884 | 119/884 (13%) | 650 | 647/650 (100%) | 207/650 (32%) | +68 (+62 to +73) |

| China, titles with a sure time only: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 473 | 124/473 (26%) | 313 | 297/313 (95%) | 118/313 (38%) | +57 (+51 to +63) |
| 1 h | 469 | 126/469 (27%) | 307 | 291/307 (95%) | 118/307 (38%) | +56 (+50 to +63) |
| 6 h | 464 | 125/464 (27%) | 303 | 287/303 (95%) | 118/303 (39%) | +56 (+49 to +62) |
| 1 d | 435 | 120/435 (28%) | 285 | 269/285 (94%) | 111/285 (39%) | +55 (+49 to +62) |
| 3 d | 375 | 99/375 (26%) | 250 | 234/250 (94%) | 99/250 (40%) | +54 (+47 to +61) |
| 7 d | 273 | 58/273 (21%) | 192 | 182/192 (95%) | 78/192 (41%) | +54 (+46 to +63) |
| 14 d | 216 | 38/216 (18%) | 156 | 151/156 (97%) | 61/156 (39%) | +58 (+50 to +66) |
| 30 d | 149 | 26/149 (17%) | 110 | 108/110 (98%) | 36/110 (33%) | +65 (+56 to +74) |

#### Payload: every different claim made before lift-off

| launches | firmness | right | made a day or more ahead | made in the last day |
|---|---|---|---|---|
| all | stated | 1619/1649 (98%) | 1554/1584 (98%) | 65/65 (100%) |
| all | guessed | 60/80 (75%) | 51/68 (75%) | 9/12 (75%) |
| all but Starlink | stated | 1278/1308 (98%) | 1213/1243 (98%) | 65/65 (100%) |
| all but Starlink | guessed | 59/79 (75%) | 50/67 (75%) | 9/12 (75%) |
| China | stated | 350/373 (94%) | 332/355 (94%) | 18/18 (100%) |
| China | guessed | 44/62 (71%) | 35/50 (70%) | 9/12 (75%) |
| Russia | stated | 204/206 (99%) | 188/190 (99%) | 16/16 (100%) |
| Russia | guessed | 4/5 (80%) | 4/5 (80%) | 0/0 |
| United States | stated | 699/702 (100%) | 692/695 (100%) | 7/7 (100%) |
| United States | guessed | 4/5 (80%) | 4/5 (80%) | 0/0 |
| United States but Starlink | stated | 358/361 (99%) | 351/354 (99%) | 7/7 (100%) |
| United States but Starlink | guessed | 3/4 (75%) | 3/4 (75%) | 0/0 |
| other countries | stated | 366/368 (99%) | 342/344 (99%) | 24/24 (100%) |
| other countries | guessed | 8/8 (100%) | 8/8 (100%) | 0/0 |

#### Payload claims that stood at lift-off and were wrong: 21

| lift-off | site | said | firmness | flew |
|---|---|---|---|---|
| 2014-09-04 | Jiuquan | SY-6 Shiyan-6 (?) | guessed | CX-1-04/LQ |
| 2015-09-14 | Jiuquan | Yaogan-28(?), Long March 2D, JSLC | guessed | Gaofen 9 |
| 2015-11-26 | Taiyuan | Gaofen-10 (GF-10) | stated | Yaogan 29 |
| 2016-05-15 | Jiuquan | Gaofen-10 (GF-10) | stated | Yaogan 30 |
| 2016-06-29 | Jiuquan | Yaogan 31 (YG-31) (?) | guessed | SJ-16-02 |
| 2017-12-03 | Jiuquan | Yaogan-31? or LZK-01? | guessed | Ludi Kancha Weixing 1 |
| 2018-06-27 | Xichang | Yaogan-30-group 05 | stated | Xin Jishu Shiyan Shuan |
| 2019-10-04 | Taiyuan | YG-34 Yaogan Weixing-34 (?) | guessed | GaoFen 10 |
| 2019-11-27 | Taiyuan | Ziyuan-XX? | stated | GaoFen 12 |
| 2021-09-27 | Xichang | Beidou-4 I1-S (???) | guessed | Shiyan 10 |
| 2021-12-29 | Xichang | Chinasat-6D or Tiantong-1D | stated | TJS 9 |
| 2022-08-24 | Taiyuan | Jilin-1 Gaofen-03D08/19-26/34 | stated | Beijing-3B |
| 2022-09-26 | Taiyuan | Jilin-1 (?) | guessed | Shiyan 16AB/17 |
| 2022-10-29 | Jiuquan | Yaogan-33C? | guessed | Shiyan 20C |
| 2023-02-24 | Jiuquan | Siwei gaojing-1 03/04 | stated | Helusi 1 |
| 2023-03-17 | Xichang | Zhongxing-6E? | guessed | Gao Fen 13-02 |
| 2023-11-16 | Jiuquan | MisrSat 2 (?) | guessed | HY3-01 |
| 2023-12-05 | Yangjiang (sea launch) | Xianggang xing (Xianggang xing) | stated | CX-20 |
| 2023-12-25 | Yangjiang (sea launch) | Xianggang xing (Hongkong star) | stated | Shiyan-24C 1-3 |
| 2024-05-09 | Xichang | Shiyan-10 №03 | stated | Zhuhui Tianwang 1-01 |
| 2024-12-03 | Xichang | Zhihui Tianwang (?) | guessed | TJS 13 |

### Vehicle

| launches | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| all | 1673 | 126/1673 (8%) | 1547 | 1511/1547 (98%) | 962/1547 (62%) | +35 (+29 to +43) |
| all but Starlink | 1331 | 125/1331 (9%) | 1206 | 1170/1206 (97%) | 621/1206 (51%) | +46 (+40 to +51) |
| China | 535 | 49/535 (9%) | 486 | 460/486 (95%) | 163/486 (34%) | +61 (+53 to +68) |
| Russia | 199 | 34/199 (17%) | 165 | 164/165 (99%) | 88/165 (53%) | +46 (+36 to +56) |
| United States | 670 | 10/670 (1%) | 660 | 653/660 (99%) | 552/660 (84%) | +15 (+11 to +22) |
| United States but Starlink | 328 | 9/328 (3%) | 319 | 312/319 (98%) | 211/319 (66%) | +32 (+25 to +40) |
| other countries | 269 | 33/269 (12%) | 236 | 234/236 (99%) | 159/236 (67%) | +32 (+23 to +41) |
| NASASpaceflight forum | 1591 | 130/1591 (8%) | 1461 | 1436/1461 (98%) | 927/1461 (63%) | +35 (+29 to +43) |
| Novosti Kosmonavtiki forum | 374 | 17/374 (5%) | 357 | 336/357 (94%) | 133/357 (37%) | +57 (+49 to +64) |
| China, stated | 535 | 49/535 (9%) | 436 | 420/436 (96%) | 149/436 (34%) | +62 (+54 to +70) |
| China, guessed | 535 | 49/535 (9%) | 50 | 40/50 (80%) | 14/50 (28%) | +52 (+37 to +65) |

#### Vehicle, by days before lift-off

| China: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 535 | 49/535 (9%) | 486 | 460/486 (95%) | 163/486 (34%) | +61 (+53 to +68) |
| 1 h | 533 | 49/533 (9%) | 484 | 460/484 (95%) | 162/484 (33%) | +62 (+54 to +69) |
| 6 h | 530 | 49/530 (9%) | 481 | 456/481 (95%) | 161/481 (33%) | +61 (+53 to +68) |
| 1 d | 519 | 52/519 (10%) | 467 | 442/467 (95%) | 157/467 (34%) | +61 (+53 to +68) |
| 3 d | 475 | 55/475 (12%) | 420 | 395/420 (94%) | 142/420 (34%) | +60 (+53 to +67) |
| 7 d | 377 | 49/377 (13%) | 328 | 305/328 (93%) | 109/328 (33%) | +60 (+52 to +68) |
| 14 d | 312 | 47/312 (15%) | 265 | 242/265 (91%) | 91/265 (34%) | +57 (+47 to +66) |
| 30 d | 226 | 41/226 (18%) | 185 | 165/185 (89%) | 54/185 (29%) | +60 (+47 to +72) |

| all but Starlink: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 1331 | 125/1331 (9%) | 1206 | 1170/1206 (97%) | 621/1206 (51%) | +46 (+40 to +51) |
| 1 h | 1328 | 126/1328 (9%) | 1202 | 1168/1202 (97%) | 619/1202 (51%) | +46 (+40 to +51) |
| 6 h | 1324 | 126/1324 (10%) | 1198 | 1163/1198 (97%) | 617/1198 (52%) | +46 (+40 to +51) |
| 1 d | 1312 | 114/1312 (9%) | 1198 | 1163/1198 (97%) | 623/1198 (52%) | +45 (+40 to +50) |
| 3 d | 1254 | 113/1254 (9%) | 1141 | 1106/1141 (97%) | 606/1141 (53%) | +44 (+39 to +49) |
| 7 d | 1136 | 103/1136 (9%) | 1033 | 997/1033 (97%) | 561/1033 (54%) | +42 (+37 to +47) |
| 14 d | 1030 | 101/1030 (10%) | 929 | 894/929 (96%) | 514/929 (55%) | +41 (+36 to +46) |
| 30 d | 884 | 98/884 (11%) | 786 | 753/786 (96%) | 432/786 (55%) | +41 (+36 to +46) |

| China, titles with a sure time only: days before | with a title on file | title names none | claims scored | claim right | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|---|
| at lift-off | 473 | 49/473 (10%) | 424 | 406/424 (96%) | 144/424 (34%) | +62 (+54 to +69) |
| 1 h | 469 | 48/469 (10%) | 421 | 404/421 (96%) | 143/421 (34%) | +62 (+54 to +70) |
| 6 h | 464 | 46/464 (10%) | 418 | 401/418 (96%) | 141/418 (34%) | +62 (+54 to +70) |
| 1 d | 435 | 44/435 (10%) | 391 | 377/391 (96%) | 134/391 (34%) | +62 (+53 to +70) |
| 3 d | 375 | 41/375 (11%) | 334 | 318/334 (95%) | 110/334 (33%) | +62 (+54 to +70) |
| 7 d | 273 | 34/273 (12%) | 239 | 223/239 (93%) | 75/239 (31%) | +62 (+52 to +71) |
| 14 d | 216 | 32/216 (15%) | 184 | 172/184 (93%) | 56/184 (30%) | +63 (+51 to +74) |
| 30 d | 149 | 25/149 (17%) | 124 | 115/124 (93%) | 36/124 (29%) | +64 (+50 to +76) |

#### Vehicle: every different claim made before lift-off

| launches | firmness | right | made a day or more ahead | made in the last day |
|---|---|---|---|---|
| all | stated | 1486/1577 (94%) | 1460/1548 (94%) | 26/29 (90%) |
| all | guessed | 78/119 (66%) | 74/113 (65%) | 4/6 (67%) |
| all but Starlink | stated | 1145/1236 (93%) | 1119/1207 (93%) | 26/29 (90%) |
| all but Starlink | guessed | 78/119 (66%) | 74/113 (65%) | 4/6 (67%) |
| China | stated | 416/474 (88%) | 398/453 (88%) | 18/21 (86%) |
| China | guessed | 64/102 (63%) | 60/96 (62%) | 4/6 (67%) |
| Russia | stated | 181/189 (96%) | 178/186 (96%) | 3/3 (100%) |
| Russia | guessed | 6/7 (86%) | 6/7 (86%) | 0/0 |
| United States | stated | 654/669 (98%) | 654/669 (98%) | 0/0 |
| United States | guessed | 0/1 (0%) | 0/1 (0%) | 0/0 |
| United States but Starlink | stated | 313/328 (95%) | 313/328 (95%) | 0/0 |
| United States but Starlink | guessed | 0/1 (0%) | 0/1 (0%) | 0/0 |
| other countries | stated | 235/245 (96%) | 230/240 (96%) | 5/5 (100%) |
| other countries | guessed | 8/9 (89%) | 8/9 (89%) | 0/0 |

#### Vehicle claims that stood at lift-off and were wrong: 36

| lift-off | site | said | firmness | flew |
|---|---|---|---|---|
| 2013-04-19 | Baikonur | Soyuz-2.1b | stated | Soyuz-2.1a |
| 2015-11-08 | Taiyuan | LM-4C | stated | LM-4B |
| 2016-03-29 | Xichang | LM-3B | stated | LM-3A |
| 2016-12-20 | Uchinoura | Epsilon | stated | Epsilon 2 |
| 2018-07-31 | Taiyuan | LM-4C | guessed | LM-4B |
| 2019-11-02 | Wallops | Antares | stated | Antares 230+ |
| 2020-07-03 | Taiyuan | LM-4C | stated | LM-4B |
| 2020-10-03 | Wallops | Antares | stated | Antares 230+ |
| 2020-12-27 | Jiuquan | LM-4B | guessed | LM-4C |
| 2021-02-20 | Wallops | Antares | stated | Antares 230+ |
| 2021-03-30 | Jiuquan | LM-2D | stated | LM-4C |
| 2021-08-10 | Wallops | Antares | stated | Antares 230+ |
| 2021-11-22 | Jiuquan | LM-2C | stated | LM-4C |
| 2021-11-24 | Jiuquan | Ceres-1 | stated | Kuaizhou-1A |
| 2021-12-29 | Jiuquan | LM-4B | guessed | LM-2D |
| 2022-02-19 | Wallops | Antares | stated | Antares 230+ |
| 2022-05-05 | Taiyuan | LM-2C | stated | LM-2D |
| 2022-07-15 | Taiyuan | LM-2D | stated | LM-2C |
| 2022-08-23 | Xichang | LM-11 | stated | Kuaizhou-1A |
| 2022-10-07 | Yellow Sea (sea launch) | Jielong-3 | stated | LM-11 |
| 2022-10-29 | Jiuquan | LM-4C | guessed | LM-2D |
| 2022-11-07 | Wallops | Antares | stated | Antares 230+ |
| 2022-12-27 | Taiyuan | LM-4C | stated | LM-4B |
| 2023-05-21 | Jiuquan | LM-2F | guessed | LM-2C |
| 2023-08-02 | Wallops | Antares | stated | Antares 230+ |
| 2023-11-23 | Xichang | Kuaizhou-1A | guessed | LM-2D |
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
| announced | 98 | 97/98 (99%) | 94 to 100% | 20/98 (20%) | +79 (+69 to +87) |
| reported | 120 | 114/120 (95%) | 89 to 98% | 43/120 (36%) | +59 (+50 to +69) |
| worked out | 39 | 31/39 (79%) | 64 to 91% | 19/39 (49%) | +31 (+16 to +52) |
| not stated | 55 | 49/55 (89%) | 78 to 96% | 28/55 (51%) | +38 (+20 to +57) |
| reported or worked out | 159 | 145/159 (91%) | 86 to 95% | 62/159 (39%) | +52 (+43 to +62) |
| named after a title that said unknown | 62 | 55/62 (89%) | 78 to 95% | 20/62 (32%) | +56 (+43 to +69) |

| 1 d: the claim was | claims scored | claim right | 95% range | base rate right | gain, points (95% range) |
|---|---|---|---|---|---|
| announced | 97 | 95/97 (98%) | 93 to 100% | 21/97 (22%) | +76 (+67 to +85) |
| reported | 113 | 107/113 (95%) | 89 to 98% | 41/113 (36%) | +58 (+49 to +68) |
| worked out | 36 | 27/36 (75%) | 58 to 88% | 17/36 (47%) | +28 (+14 to +48) |
| not stated | 52 | 45/52 (87%) | 74 to 94% | 25/52 (48%) | +38 (+19 to +56) |
| reported or worked out | 149 | 134/149 (90%) | 84 to 94% | 58/149 (39%) | +51 (+43 to +61) |
| named after a title that said unknown | 53 | 45/53 (85%) | 72 to 93% | 17/53 (32%) | +53 (+39 to +68) |

### The wrongly tied threads put back

| launches | left out: payload right | vehicle right | put back: payload right | vehicle right |
|---|---|---|---|---|
| all | 1278/1299 (98%) | 1511/1547 (98%) | 1279/1300 (98%) | 1512/1548 (98%) |
| all but Starlink | 937/958 (98%) | 1170/1206 (97%) | 937/958 (98%) | 1170/1206 (97%) |
| China | 323/344 (94%) | 460/486 (95%) | 323/344 (94%) | 460/486 (95%) |
| Russia | 138/138 (100%) | 164/165 (99%) | 138/138 (100%) | 164/165 (99%) |
| United States | 599/599 (100%) | 653/660 (99%) | 600/600 (100%) | 654/661 (99%) |
| United States but Starlink | 258/258 (100%) | 312/319 (98%) | 258/258 (100%) | 312/319 (98%) |
| other countries | 218/218 (100%) | 234/236 (99%) | 218/218 (100%) | 234/236 (99%) |

Launches with a title in both forums: 292; both name a payload in 190, one alone in 46, neither in 56.

Payload claims neither rule settles, to judge by hand:

| lift-off | forum | thread | title | flew |
|---|---|---|---|---|
| 2012-04-03 | nsf | 27693 | Delta IV M+(5,2) - NROL-25 - March 29, 2012 | USA 234 ; TOPAZ 2? ; USA 234 |
| 2012-04-03 | nsf | 27693 | Delta IV M+(5,2) - NROL-25 - March 30, 2012 | USA 234 ; TOPAZ 2? ; USA 234 |
| 2012-04-03 | nsf | 27693 | Delta IV M+(5,2) - NROL-25 - April 2, 2012 | USA 234 ; TOPAZ 2? ; USA 234 |
| 2012-04-03 | nsf | 27693 | Delta IV M+(5,2) - NROL-25 - April 3, 2012 | USA 234 ; TOPAZ 2? ; USA 234 |
| 2012-04-03 | nsf | 27693 | LIVE: Delta IV M+(5,2) - NROL-25 - April 3, 2012 | USA 234 ; TOPAZ 2? ; USA 234 |
| 2012-06-20 | nsf | 28559 | Atlas V 401 - NROL-38 - June 20, 2012 | USA 236 ; QUASAR 17? ; USA 236 |
| 2012-06-20 | nsf | 28559 | Atlas V 401 - NROL-38 - June 18, 2012 | USA 236 ; QUASAR 17? ; USA 236 |
| 2012-06-20 | nsf | 28559 | Atlas V 401 - NROL-38 - June 20, 2012 | USA 236 ; QUASAR 17? ; USA 236 |
| 2012-06-20 | nsf | 28559 | Atlas V 401 - NROL-38 - June 18, 2012 | USA 236 ; QUASAR 17? ; USA 236 |
| 2012-06-20 | nsf | 28559 | Atlas V 401 - NROL-38 - June 20, 2012 | USA 236 ; QUASAR 17? ; USA 236 |
| 2012-06-20 | nsf | 28559 | Atlas V 401 - NROL-38 - June 18, 2012 | USA 236 ; QUASAR 17? ; USA 236 |
| 2012-06-20 | nsf | 28559 | LIVE: Atlas V 401 - NROL-38 - June 20, 2012 | USA 236 ; QUASAR 17? ; USA 236 |
| 2012-06-29 | nsf | 28414 | Delta IV Heavy - NROL-15 June 28, 2012 | USA 237      [RH12] ; ORION 8 ; USA 237 |
| 2012-06-29 | nsf | 28414 | Delta IV Heavy - NROL-15 | USA 237      [RH12] ; ORION 8 ; USA 237 |
| 2012-06-29 | nsf | 28414 | Delta IV Heavy - NROL-15 - June 29 | USA 237      [RH12] ; ORION 8 ; USA 237 |
| 2012-09-13 | nsf | 28638 | NROL-36 | USA 238/OUTSAT ; INTRUDER 10 ; USA 238 ; SMDC-ONE 2.2 (Baker) ; Aeneas ; CSSWE ; CXBN ; CP |
| 2012-09-13 | nsf | 28638 | LIVE: Atlas V 401 NROL-36 August 2, 2012 | USA 238/OUTSAT ; INTRUDER 10 ; USA 238 ; SMDC-ONE 2.2 (Baker) ; Aeneas ; CSSWE ; CXBN ; CP |
| 2012-09-13 | nsf | 28638 | SCRUB: Atlas V 401 NROL-36 August 2, 2012 | USA 238/OUTSAT ; INTRUDER 10 ; USA 238 ; SMDC-ONE 2.2 (Baker) ; Aeneas ; CSSWE ; CXBN ; CP |
| 2012-09-13 | nsf | 28638 | LIVE: Atlas V 401 NROL-36 August 4, 2012 | USA 238/OUTSAT ; INTRUDER 10 ; USA 238 ; SMDC-ONE 2.2 (Baker) ; Aeneas ; CSSWE ; CXBN ; CP |
| 2012-09-13 | nsf | 28638 | LIVE: Atlas V 401 NROL-36 August 14, 2012 | USA 238/OUTSAT ; INTRUDER 10 ; USA 238 ; SMDC-ONE 2.2 (Baker) ; Aeneas ; CSSWE ; CXBN ; CP |
| 2012-09-13 | nsf | 28638 | LIVE: Atlas V 401 NROL-36 NET August 30, 2012 | USA 238/OUTSAT ; INTRUDER 10 ; USA 238 ; SMDC-ONE 2.2 (Baker) ; Aeneas ; CSSWE ; CXBN ; CP |
| 2012-09-13 | nsf | 28638 | LIVE: Atlas V 401 NROL-36 August 14, 2012 | USA 238/OUTSAT ; INTRUDER 10 ; USA 238 ; SMDC-ONE 2.2 (Baker) ; Aeneas ; CSSWE ; CXBN ; CP |
| 2012-09-13 | nsf | 28638 | LIVE: Atlas V 401 NROL-36 September 13, 2012 | USA 238/OUTSAT ; INTRUDER 10 ; USA 238 ; SMDC-ONE 2.2 (Baker) ; Aeneas ; CSSWE ; CXBN ; CP |
| 2012-12-02 | nsf | 29860 | Soyuz ST-A Flight VS04 - Pleiades 2 - November, 2012 | Pleiades 1B ; Pleiades HR-2 ; Pleiades 1b |
| 2012-12-02 | nsf | 29860 | Soyuz ST-A Flight VS04 - Pleiades 2 - December 1, 2012 | Pleiades 1B ; Pleiades HR-2 ; Pleiades 1b |
| 2013-04-19 | nsf | 31144 | Soyuz-2-1A launch with Bion-M and others - Baikonur - April 30, 2013 | Bion-M No. 1 ; Bion-M No. 1/Cubesats ; Bion-M No. 1 ; OSSI 1 ; Dove-2 ; Aist 2 ; SOMP ; BE |
| 2013-04-19 | nsf | 31144 | Soyuz-2-1B launch with Bion-M and others - Baikonur - April 30, 2013 | Bion-M No. 1 ; Bion-M No. 1/Cubesats ; Bion-M No. 1 ; OSSI 1 ; Dove-2 ; Aist 2 ; SOMP ; BE |
| 2013-08-28 | nsf | 31004 | Delta IV Heavy - NROL-65 - Aug 2013 | USA 245      [IC] ; EIS CRYSTAL ; USA 245 |
| 2013-08-28 | nsf | 31004 | Delta IV Heavy - NROL-65 - Aug 28 2013 | USA 245      [IC] ; EIS CRYSTAL ; USA 245 |
| 2013-08-28 | nsf | 31004 | Delta IV Heavy - NROL-65 - Aug 2013 | USA 245      [IC] ; EIS CRYSTAL ; USA 245 |
| 2013-08-28 | nsf | 31004 | Delta IV Heavy - NROL-65 - August 28 2013 | USA 245      [IC] ; EIS CRYSTAL ; USA 245 |
| 2013-08-28 | nsf | 31004 | LIVE: Delta IV Heavy - NROL-65 - August 28 2013 | USA 245      [IC] ; EIS CRYSTAL ; USA 245 |
| 2013-09-07 | nsf | 28459 | Livestream? | LADEE ; LADEE ; LADEE |
| 2013-09-25 | nsf | 32914 | Jiuquan launch - September 25, 2013 | Kuaizhou-1 ; Kuaizhou-1 ; Kuaizhou-1 |
| 2013-10-29 | nsf | 32847 | Jiuquan launch - September 25, 2013 | Yaogan 18 ; YW18 ; Yaogan Weixing 18 |
| 2013-12-06 | nsf | 32686 | Atlas V 501 - NROL-39 - December 5, 2013 | USA 247 ; TOPAZ 3 ; USA 247 ; FIREBIRD U1 ; FIREBIRD U2 ; Aerocube 5a ; Aerocube 5b ; ALIC |
| 2013-12-06 | nsf | 32686 | Atlas V 501 - NROL-39 - December 5, 2013 (ETD 23:13 PST) | USA 247 ; TOPAZ 3 ; USA 247 ; FIREBIRD U1 ; FIREBIRD U2 ; Aerocube 5a ; Aerocube 5b ; ALIC |
| 2013-12-06 | nsf | 32686 | LIVE: Atlas V 501 - NROL-39 - December 5, 2013 (ETD 23:13 PST) | USA 247 ; TOPAZ 3 ; USA 247 ; FIREBIRD U1 ; FIREBIRD U2 ; Aerocube 5a ; Aerocube 5b ; ALIC |
| 2013-12-28 | nsf | 33256 | First Soyuz-2-1V launch - December 12, 2013 | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | First Soyuz-2-1V launch - December 23, 2013 | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | First Soyuz-2-1V launch - December 12, 2013 | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | First Soyuz-2-1V launch - December 23, 2013 | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | First Soyuz-2-1V launch - December 23, 2013 (ETD 1230UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | First Soyuz-2-1v launch - December 23, 2013 (ETD 1230UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | Aist, 1st Soyuz-2-1v launch - December 24, 2013 (ETD 1230UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | Aist, 1st Soyuz-2-1v launch - December 25, 2013 (ETD 1230UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | Aist, 1st Soyuz-2-1v launch - NET December 25, 2013 (ETD 1230UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | Aist, 1st Soyuz-2-1v launch - December 25, 2013 (ETD 1230UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2-1v launch - December 25, 2013 (12:30 UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2-1v launch with AIST - December 25, 2013 (ETD 12:30 UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2-1v launch with AIST - December 25, 2013 (ETD 1400UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2-1v launch - December 25, 2013 (12:30 UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2-1v launch with AIST - 2014 | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2-1v launch with AIST - TBD | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2.1v launch with AIST - TBD | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2.1v launch with AIST - December 27 2013 (TBC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2.1v launch with AIST - December 28 2013 (TBC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2.1v launch with AIST - December 28 2013 | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2.1v launch with AIST - December 28 2013 (ETD 1000UTC) | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2013-12-28 | nsf | 33256 | 1st Soyuz-2.1v launch with AIST - NET December 28 2013 1400UTC | Aist-1/SKRL-756 ; Aist-1 ; Kosmos-2493 ; Kosmos-2494 ; Aist 1 |
| 2014-04-03 | nsf | 33868 | Sentinel-1 | Sentinel 1A ; Sentinel 1A ; Sentinel-1A |
| 2014-04-03 | nsf | 33868 | Soyuz-STA/Fregat-M - VS07 - Sentinel-1A, April 3 2014 (ETD 2102UTC) | Sentinel 1A ; Sentinel 1A ; Sentinel-1A |
| 2014-04-03 | nsf | 33868 | LIVE: Soyuz-STA/Fregat-M - VS07 - Sentinel-1A, April 3 2014 (ETD 2102UTC) | Sentinel 1A ; Sentinel 1A ; Sentinel-1A |
| 2014-05-24 | nsf | 28679 | JAXA - ALOS-2 updates | ALOS-2 ; ALOS-2 ; Daichi-2 ; UNIFORM-1 ; SOCRATES ; Raijin-2 ; SPROUT |
| 2014-12-13 | nsf | 36303 | LIVE: Atlas V 541 - NROL-35 - December 11, 2014 | USA 259 ; Adv  TRUMPET 3? ; USA 259 |
| 2014-12-13 | nsf | 36303 | SCRUB: Atlas V 541 - NROL-35 - December 11, 2014 | USA 259 ; Adv  TRUMPET 3? ; USA 259 |
| 2014-12-13 | nsf | 36303 | LIVE: Atlas V 541 - NROL-35 - December 12, 2014 | USA 259 ; Adv  TRUMPET 3? ; USA 259 |
| 2015-01-31 | nsf | 34835 | NASA's Soil Moisture Active Passive Mission - Nov. 5, 2014 | SMAP ; SMAP ; SMAP ; FIREBIRD U3 ; FIREBIRD U4 ; GRIFEX ; ExoCube |
| 2015-01-31 | nsf | 34835 | NASA's Soil Moisture Active Passive Mission - Jan. 29, 2015 | SMAP ; SMAP ; SMAP ; FIREBIRD U3 ; FIREBIRD U4 ; GRIFEX ; ExoCube |
| 2015-03-13 | nsf | 36399 | Atlas V 421 - MMS (4x) - March 13, 2015 | MMS ; MMS 1-4 ; MMS 1 ; MMS 2 ; MMS 3 ; MMS 4 |
| 2015-03-13 | nsf | 36399 | Atlas V 421 - MMS (4x) - March 12, 2015 (10:44pm Eastern ) | MMS ; MMS 1-4 ; MMS 1 ; MMS 2 ; MMS 3 ; MMS 4 |
| 2015-03-13 | nsf | 36399 | LIVE: Atlas V 421 - MMS - March 12/13, 2015 (02:44 UTC/10:44 pm Eastern) | MMS ; MMS 1-4 ; MMS 1 ; MMS 2 ; MMS 3 ; MMS 4 |
| 2015-05-20 | nsf | 36415 | Atlas V 501- AFSPC-05 - May 20, 2015 | X-37B OTV FLT-4 ; X-37B No. 2? ; X-37B OTV-4 ; USS Langley ; Opticube 01 ; ParkinsonSat ;  |
| 2015-06-26 | nsf | 37888 | TSLC launch, June 26 2015 unknown payload | Gaofen 8 ; GF-8 ; Gao Fen 8 |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3, Indian PSLV C28, mid-2015 | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3, Indian PSLV C28, June 2015 | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3, Indian PSLV C28, June 15-21 2015 | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3, Skysat-3 PSLV C28, June 22-30 2015 | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3, Skysat-3 - PSLV C28, June 22-30 2015 | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3, Skysat-3 - PSLV C28, June 25 2015 | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3, Skysat-3 - PSLV C28, July 10 2015 | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3 & 2 SSTL sats - PSLV C28, July 10 2015 | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3 & 2 SSTL sats- PSLV C28, July 10 2015 | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3, DeorbitSail-1, CBNT-1 - PSLV C28 - July 10 2015 | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3, DeorbitSail-1, CBNT-1 - PSLV C28 - July 10 2015 (16:28 UTC) | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | 3 x DMC-3, DeorbitSail-1, CBNT-1 - PSLV C28 - July 10, 2015 (16:28 UTC) | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-07-10 | nsf | 36727 | LIVE: PSLV C28 - 3xDMC-3, DeorbitSail-1, CBNT-1 - July 10, 2015 (16:28 UTC) | DMC3 ; DMC3 ; DMC3-1 ; DMC3-2 ; DMC3-3 ; Carbonite 1 ; DeOrbitSail |
| 2015-08-27 | nsf | 33771 | Indian launch | GSAT-6 ; GSAT-6 ; GSAT-6 |
| 2015-08-28 | nsf | 36688 | LIVE: Proton-M/Briz-M  Inmarsat 5-F3  August 28, 2015 (11:44 UTC) | Inmarsat 5F3 ; Inmarsat 5F3 ; Inmarsat 5F3 |
| 2015-09-12 | nsf | 38375 | GW-1, CZ-3B, Xichang, Late September 2015 | Tongxing Jishu Shiyan 1 ; TJS 1 ; Tongxin Jishu Shiyan 1 |
| 2015-09-25 | nsf | 31260 | First CZ-11 launch expected before 2016 | TW-1? ; TW-1? ; Pujiang-1 ; NJFA-1 ; NJUST-2 ; Shangkeda-2 |
| 2015-12-22 | nsf | 38148 | SpaceX Falcon 9 FT - ORBCOMM-2 - SLC-40 - TBA December 2015 - UPDATES | Orbcomm OG2 Mission 2 ; Orbcomm OG2 ; Orbcomm FM114 ; Orbcomm FM119 ; Orbcomm FM105 ; Orbc |
| 2015-12-22 | nsf | 38148 | SpaceX Falcon 9 FT - ORBCOMM-2 - SLC-40 - TBA Nov/Dec 2015 - UPDATES | Orbcomm OG2 Mission 2 ; Orbcomm OG2 ; Orbcomm FM114 ; Orbcomm FM119 ; Orbcomm FM105 ; Orbc |
| 2015-12-22 | nsf | 38148 | SpaceX Falcon 9 FT - ORBCOMM-2 - SLC-40 - TBA Dec 2015 - UPDATES | Orbcomm OG2 Mission 2 ; Orbcomm OG2 ; Orbcomm FM114 ; Orbcomm FM119 ; Orbcomm FM105 ; Orbc |
| 2015-12-22 | nsf | 38148 | SpaceX Falcon 9 FT - ORBCOMM-2 - SLC-40 - Dec 15, 2015 - UPDATES | Orbcomm OG2 Mission 2 ; Orbcomm OG2 ; Orbcomm FM114 ; Orbcomm FM119 ; Orbcomm FM105 ; Orbc |
| 2015-12-22 | nsf | 38148 | SpaceX Falcon 9 FT - ORBCOMM-2 - SLC-40 - Dec 19, 2015 - UPDATES | Orbcomm OG2 Mission 2 ; Orbcomm OG2 ; Orbcomm FM114 ; Orbcomm FM119 ; Orbcomm FM105 ; Orbc |
| 2015-12-22 | nsf | 38148 | SpaceX Falcon 9 FT - ORBCOMM-2 - SLC-40 - Dec 20, 2015 - UPDATES | Orbcomm OG2 Mission 2 ; Orbcomm OG2 ; Orbcomm FM114 ; Orbcomm FM119 ; Orbcomm FM105 ; Orbc |
| 2015-12-22 | nsf | 38148 | LIVE: SpaceX Falcon 9 FT - ORBCOMM-2 - SLC-40 - Dec 20, 2015 - UPDATES | Orbcomm OG2 Mission 2 ; Orbcomm OG2 ; Orbcomm FM114 ; Orbcomm FM119 ; Orbcomm FM105 ; Orbc |
| 2015-12-22 | nsf | 38148 | LIVE: SpaceX Falcon 9 FT - ORBCOMM-2 - SLC-40 - Dec 21, 2015 - UPDATES | Orbcomm OG2 Mission 2 ; Orbcomm OG2 ; Orbcomm FM114 ; Orbcomm FM119 ; Orbcomm FM105 ; Orbc |
| 2015-12-22 | nsf | 38149 | SpaceX Falcon 9 FT - ORBCOMM-2 - RTF (Return To Flight) DISCUSSION THREAD | Orbcomm OG2 Mission 2 ; Orbcomm OG2 ; Orbcomm FM114 ; Orbcomm FM119 ; Orbcomm FM105 ; Orbc |
| 2015-12-22 | nsf | 38149 | SpaceX Falcon 9 FT - ORBCOMM-2 - Dec. 21, 2015 (Return To Flight) DISCUSSION | Orbcomm OG2 Mission 2 ; Orbcomm OG2 ; Orbcomm FM114 ; Orbcomm FM119 ; Orbcomm FM105 ; Orbc |
| 2016-02-10 | nsf | 36057 | Delta IV - NROL-45 - April 15, 2015 | USA 267 ; TOPAZ 4 ; USA 267 |
| 2016-02-10 | nsf | 36057 | Delta IV - NROL-45 - February 10, 2016 | USA 267 ; TOPAZ 4 ; USA 267 |
| 2016-02-10 | nsf | 36057 | Delta IV - NROL-45 - February 10, 2016 (11:39 UTC) | USA 267 ; TOPAZ 4 ; USA 267 |
| 2016-02-10 | nsf | 36057 | LIVE: Delta IV - NROL-45 - February 10, 2016 (11:39 UTC) | USA 267 ; TOPAZ 4 ; USA 267 |
| 2016-02-17 | nsf | 28598 | JAXA/ESA - ASTRO H - updates | Hitomi ; ASTRO-H ; Hitomi ; Kinshachi 2 ; Kinshachi 3 ; Horyu-4 |
| 2016-02-17 | nsf | 28598 | JAXA - ASTRO H - updates | Hitomi ; ASTRO-H ; Hitomi ; Kinshachi 2 ; Kinshachi 3 ; Horyu-4 |
| 2016-03-10 | nsf | 37155 | LIVE: ISRO PSLV XL (C32) - IRNSS-1F - SLP, March 10 2016 | IRNSS-1F ; IRNSS-1F ; IRNSS-R1F |
| 2016-06-09 | nsf | 36690 | LIVE: Proton-M/Briz-M  Intelsat-31  June 8, 2016 (07:10 UTC) | Intelsat IS-31 ; Intelsat IS-31/DLA-2 ; Intelsat IS-31 |
| 2016-06-09 | nsf | 36690 | LIVE: Proton-M/Briz-M  Intelsat-31  June 9, 2016 (07:10 UTC) | Intelsat IS-31 ; Intelsat IS-31/DLA-2 ; Intelsat IS-31 |
| 2016-06-11 | nsf | 39207 | May 12 - NROL-37: Orion 9 - Delta IV-H - Canaveral SLC-37B | USA 268 ; ORION 9 ; USA 268 |
| 2016-06-11 | nsf | 39207 | NROL-37 - Delta IV-H - Canaveral SLC-37B - May 12, 2016 | USA 268 ; ORION 9 ; USA 268 |
| 2016-06-11 | nsf | 39207 | NROL-37 - Delta IV-H - Canaveral SLC-37B - June 3, 2016 | USA 268 ; ORION 9 ; USA 268 |
| 2016-06-11 | nsf | 39207 | NROL-37 - Delta IV-H - Canaveral SLC-37B - June 4, 2016 | USA 268 ; ORION 9 ; USA 268 |
| 2016-06-11 | nsf | 39207 | ULA Delta IV-H - NROL-37 - Canaveral SLC-37B - June, 2016 | USA 268 ; ORION 9 ; USA 268 |
| 2016-06-11 | nsf | 39207 | ULA Delta IV-H - NROL-37 - Canaveral SLC-37B - June 9, 2016 | USA 268 ; ORION 9 ; USA 268 |
| 2016-06-11 | nsf | 39207 | LIVE: Delta IV-H - NROL-37 - Canaveral SLC-37B - June 9, 2016 | USA 268 ; ORION 9 ; USA 268 |
| 2016-06-11 | nsf | 39207 | SCRUB: Delta IV-H - NROL-37 - Canaveral SLC-37B - June 9, 2016 | USA 268 ; ORION 9 ; USA 268 |
| 2016-06-11 | nsf | 39207 | LIVE: Delta IV-H - NROL-37 - Canaveral SLC-37B - June 11, 2016 | USA 268 ; ORION 9 ; USA 268 |
| 2016-06-22 | nsf | 39448 | PSLV(XL)-C34 - Cartosat-2C and 19 other satellites - June 20, 2016 (04:00 UTC) | Cartosat-2(S) ; PSLV Rideshare 07 ; Cartosat-2 Series Satellite ; Sathyabamasat ; SkySat C |
| 2016-06-22 | nsf | 39448 | PSLV(XL)-C34 - Cartosat-2C and 19 other satellites - June 22, 2016 (03:55 UTC) | Cartosat-2(S) ; PSLV Rideshare 07 ; Cartosat-2 Series Satellite ; Sathyabamasat ; SkySat C |
| 2016-06-22 | nsf | 39448 | LIVE: PSLV(XL)-C34 - Cartosat-2C + 19 satellites - June 22, 2016 (03:55 UTC) | Cartosat-2(S) ; PSLV Rideshare 07 ; Cartosat-2 Series Satellite ; Sathyabamasat ; SkySat C |
| 2016-07-28 | nsf | 39220 | ULA Atlas V 421 - NROL-61 - June 24, 2016 | USA 269 ; QUASAR 19? ; USA 269 |
| 2016-07-28 | nsf | 39220 | ULA Atlas V 421 - NROL-61 - Late July, 2016 | USA 269 ; QUASAR 19? ; USA 269 |
| 2016-07-28 | nsf | 39220 | ULA Atlas V 421 - NROL-61 - July 28, 2016 | USA 269 ; QUASAR 19? ; USA 269 |
| 2016-07-28 | nsf | 39220 | LIVE: ULA Atlas V 421 - NROL-61 - July 28, 2016 | USA 269 ; QUASAR 19? ; USA 269 |
| 2016-08-24 | nsf | 40718 | Ariane 5 Flight VA232 - Intelsat 33E & Intelsat 36 - August 24, 2016 | IS-33e/IS-36 ; IS-33e/IS-36 ; Intelsat IS-36 ; Intelsat IS-33e |
| 2016-08-24 | nsf | 40718 | LIVE: Ariane 5 Flight VA232 - Intelsat 33E & Intelsat 36 - August 24, 2016 | IS-33e/IS-36 ; IS-33e/IS-36 ; Intelsat IS-36 ; Intelsat IS-33e |
| 2016-12-05 | nsf | 32166 | Vega Flight VV08 - Göktürk-1A - 5th December 2016 | Gokturk-1 ; Gokturk-1 ; Gokturk-1 |
| 2016-12-05 | nsf | 32166 | LIVE: Vega Flight VV08 - Göktürk-1A - 5th December 2016 | Gokturk-1 ; Gokturk-1 ; Gokturk-1 |
| 2016-12-18 | nsf | 38184 | ULA Atlas V - EchoStar XIX - Cape Canaveral - 2016 | Echostar 19 ; Echostar 19 (Jupiter 2) ; Echostar 19 |
| 2016-12-18 | nsf | 38184 | Atlas V 431 - EchoStar XIX - Cape Canaveral - December 18, 2016 (18:27 UTC) | Echostar 19 ; Echostar 19 (Jupiter 2) ; Echostar 19 |
| 2016-12-18 | nsf | 38184 | LIVE: Atlas V 431 - EchoStar XIX - Cape Canaveral - Dec 18, 2016 (18:27 UTC) | Echostar 19 ; Echostar 19 (Jupiter 2) ; Echostar 19 |
| 2016-12-20 | nsf | 39791 | ERG - Epsilon, 2016 | ERG ; ERG ; Arase |
| 2016-12-20 | nsf | 39791 | ERG - Epsilon-2 - December 20, 2016 (11:07 UTC) | ERG ; ERG ; Arase |
| 2016-12-20 | nsf | 39791 | ERG - Epsilon-2 - December 20, 2016 (11:00:00 UTC) | ERG ; ERG ; Arase |
| 2016-12-20 | nsf | 39791 | LIVE: ERG - Epsilon-2 - December 20, 2016 (11:00 UTC) | ERG ; ERG ; Arase |
| 2017-01-14 | nsf | 40509 | SS-520-4 nanosat launcher based on sounding rocket | TRICOM 1 ; TRICOM-1 |
| 2017-01-14 | nsf | 40509 | SS-520-4 (JAXA's nanosat launcher) - TRICOM-1 - January 10, 2017 (22:20 UTC) | TRICOM 1 ; TRICOM-1 |
| 2017-01-14 | nsf | 40509 | SS-520-4 (JAXA's nanosat launcher) - TRICOM-1 - January 10, 2017 (23:48 UTC) | TRICOM 1 ; TRICOM-1 |
| 2017-01-14 | nsf | 40509 | LIVE: SS-520-4 (JAXA's nanosat launcher) - TRICOM-1 January 10, 2017 (23:48 UTC) | TRICOM 1 ; TRICOM-1 |
| 2017-01-14 | nsf | 40509 | SCRUB: SS-520-4 (JAXA's nanosat launcher) - TRICOM-1 Jan, 2017 | TRICOM 1 ; TRICOM-1 |
| 2017-01-14 | nsf | 40509 | LIVE: SS-520-4 (JAXA's nanosat launcher) - TRICOM-1 January 14, 2017 (23:33 UTC) | TRICOM 1 ; TRICOM-1 |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 82 S/C - PSLV-C37 - January 2017 | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 82 S/C - PSLV(XL)-C37 - January 2017 | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 82 S/C - PSLV(XL)-C37 - January 27 2017 | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 82 S/C - PSLV(XL)-C37 - January 27, 2017 | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 102 S/C - PSLV(XL)-C37 - February 1-5, 2017 | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 102 S/C - PSLV(XL)-C37 - February 8, 2017 | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 102 S/C - PSLV(XL)-C37 - February 8, 2017 (03:09 UTC) | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 102 S/C - PSLV(XL)-C37 (FLP) - February 15, 2017 (~03:00 UTC) | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 103 S/C - PSLV(XL)-C37 (FLP) - February 15, 2017 (~03:00 UTC) | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 103 S/C - PSLV(XL)-C37 (FLP) - February 15 or 17 , 2017 | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 103 S/C - PSLV(XL)-C37 (FLP) - February 15, 2017 (04:02 UTC) | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 103 S/C - PSLV(XL)-C37 (FLP) - February 15 or 17 , 2017 | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | Cartosat-2D & 103 S/C - PSLV(XL)-C37 (FLP) - February 15, 2017 (03:58 UTC) | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-02-15 | nsf | 41528 | LIVE: Cartosat-2D & 103 S/C - PSLV-XL (C37) - February 15, 2017 (03:58 UTC) | Cartosat-2(S)/Flock-3p ; PSLV Rideshare 09 ; Cartosat-2 Series Satellite ; INS-1A ; Flock  |
| 2017-03-01 | nsf | 41053 | Atlas V 401 - NROL-79 - VAFB SLC-3E - December 01, 2016 | USA 274 ; INTRUDER ; USA 274 ; USA 274 P/L 2 |
| 2017-03-01 | nsf | 41053 | Atlas V 401 - NROL-79 - VAFB SLC-3E - January 26, 2017 (NET) | USA 274 ; INTRUDER ; USA 274 ; USA 274 P/L 2 |
| 2017-03-01 | nsf | 41053 | Atlas V 401 - NROL-79 - VAFB SLC-3E - Jan. 26, 2017 | USA 274 ; INTRUDER ; USA 274 ; USA 274 P/L 2 |
| 2017-03-01 | nsf | 41053 | Atlas V 401 - NROL-79 - VAFB SLC-3E - Jan, 2017 | USA 274 ; INTRUDER ; USA 274 ; USA 274 P/L 2 |
| 2017-03-01 | nsf | 41053 | Atlas V 401 - NROL-79 - VAFB SLC-3E - March 1, 2017 | USA 274 ; INTRUDER ; USA 274 ; USA 274 P/L 2 |
| 2017-03-01 | nsf | 41053 | LIVE: Atlas V 401 - NROL-79 - VAFB SLC-3E - March 1, 2017 (17:50 UTC) | USA 274 ; INTRUDER ; USA 274 ; USA 274 P/L 2 |
| 2017-03-02 | nsf | 42261 | New Kaituozhe series to fly in February 2017?? | Tiankun-1 ; Tiankun-1 ; Tiankun-1 |
| 2017-03-02 | nsf | 42261 | Kaituozhe-2A with Tiankong-1 - Jiuquan - February 28, 2017 | Tiankun-1 ; Tiankun-1 ; Tiankun-1 |
| 2017-03-02 | nsf | 42261 | Kaituozhe-2A with Tiankong-1 (?) - Jiuquan | Tiankun-1 ; Tiankun-1 ; Tiankun-1 |
| 2017-03-02 | nsf | 42261 | Kaituozhe-2A with Tiankong-1 (?) - Jiuquan - March 2, 2017 (~23:45 UTC) (?) | Tiankun-1 ; Tiankun-1 ; Tiankun-1 |
| 2017-03-07 | nsf | 41607 | Vega Flight VV09 - Sentinel 2-B - March, 2017 | Sentinel-2B ; Sentinel-2B ; Sentinel-2B |
| 2017-03-17 | nsf | 42128 | H-IIA - IGS Radar-5 - March 16, 2017 | IGS R-5 ; IGS R-5 ; JSE reda-5 gouki |
| 2017-03-17 | nsf | 42128 | H-IIA - IGS Radar-5 - March 17, 2017 (01:20 UTC) | IGS R-5 ; IGS R-5 ; JSE reda-5 gouki |
| 2017-03-17 | nsf | 42128 | LIVE: H-IIA 202 - IGS Radar-5 - March 17, 2017 (01:20 UTC) | IGS R-5 ; IGS R-5 ; JSE reda-5 gouki |
| 2017-04-18 | nsf | 41564 | Atlas V 401 - OAS-7 - March 2017 | S.S. John Glenn ; Cygnus OA-7 ; SS John Glenn ; HAVELSAT ; SOMP 2 ; Columbia Sat ; SGSat ; |
| 2017-05-05 | nsf | 36540 | SAARC satellite - 2016 | GSAT-9 ; GSAT-9 ; South Asia Satellite |
| 2017-05-05 | nsf | 36540 | SAARC satellite -PSLV - NET Dec 2016 | GSAT-9 ; GSAT-9 ; South Asia Satellite |
| 2017-05-05 | nsf | 36540 | SAARC satellite -GSLV MkII - NET Dec 2016 | GSAT-9 ; GSAT-9 ; South Asia Satellite |
| 2017-05-05 | nsf | 36540 | SAARC satellite -GSLV MkII - NET Dec 2016 | GSAT-9 ; GSAT-9 ; South Asia Satellite |
| 2017-05-15 | nsf | 42846 | SpaceX Falcon 9 - Inmarsat 5 F4 - May 15, 2017 - UPDATES | Inmarsat 5F4 ; Inmarsat 5F4 ; Inmarsat 5F4 |
| 2017-05-15 | nsf | 42846 | LIVE: SpaceX Falcon 9 - Inmarsat 5 F4 - May 15, 2017 - UPDATES | Inmarsat 5F4 ; Inmarsat 5F4 ; Inmarsat 5F4 |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight "It's a Test" - NET 21 May 2017 (21:00 UTC) | It's A Test ; It's A Test |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight &quot;It's a Test&quot; - NET 22 May 2017 (00:30 UTC) | It's A Test ; It's A Test |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight "It's a Test" - NET 22 May 2017 (00:30 UTC) | It's A Test ; It's A Test |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight "It's a Test" - NET 23 May 2017 (00:30 UTC) | It's A Test ; It's A Test |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight "It's a Test" - NET 22 May 2017 (00:30 UTC) | It's A Test ; It's A Test |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight "It's a Test" - NET 23 May 2017 (00:30 UTC) | It's A Test ; It's A Test |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight "It's a Test" - NET 24 May 2017 (00:30 UTC) | It's A Test ; It's A Test |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight "It's a Test" - NET 23 May 2017 (00:30 UTC) | It's A Test ; It's A Test |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight &quot;It's a Test&quot; - NET 24 May 2017 (00:30 UTC) | It's A Test ; It's A Test |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight "It's a Test" - NET 24 May 2017 (00:30 UTC) | It's A Test ; It's A Test |
| 2017-05-25 | nsf | 42966 | RocketLab Electron Maiden Flight "It's a Test" - NET 25 May 2017 (00:30 UTC) | It's A Test ; It's A Test |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - 25 June 2016 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - 29 June 2016 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - August 29, 2016 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - October 10, 2016 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - November 23, 2016 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - December 22, 2016 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - December 28/31, 2016 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - December 28, 2016 (16:02:54UTC) | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - NET January 2017 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - February 2, 2017 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - NET February 6, 2017 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - June-July 2017 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - early April 2017 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - Early April 2017 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - May 2017 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - May 29, 2017 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - June 1 / 7, 2017 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - June 5 / 7, 2017 | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | Proton-M/Briz-M - EchoStar XXI - June 8, 2017 (03:45 UTC) | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-08 | nsf | 38738 | LIVE: Proton-M/Briz-M - EchoStar XXI - June 8, 2017 (03:45 UTC) | Echostar 21 ; Echostar 21 ; Echostar 21 |
| 2017-06-23 | nsf | 41762 | EMIsat? - PSLV-C38 2017-Q2 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & nanosats - PSLV-C38 2017-Q2 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & nanosats - PSLV-C38 - end April 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & nanosats - PSLV-C38 - late May 2017? | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & nanosats - PSLV-C38 - late May 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & 36 nanosats - PSLV-C38 - May 25, 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & 36 nanosats - PSLV-C38 - June, 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & 36 nanosats - PSLV-C38 - June 23-30, 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & 36 nanosats - PSLV-C38 - June 23, 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & 36 nanosats - PSLV-C38 - June 28, 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & 36 nanosats - PSLV-C38 - June 23, 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & 36 nanosats - PSLV-C38 - June 23, 2017 (03:59 UTC) | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | Cartosat-2E & 30 nanosats - PSLV-C38 - June 23, 2017 (03:59 UTC) | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | LIVE: Cartosat-2E & 30 nanosats - PSLV-C38 - June 23, 2017 (03:59 UTC) | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | LIVE: PSVL C38 - Cartosat-2E & 30 nanosats - June 23, 2017 (03:59 UTC) | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-06-23 | nsf | 41762 | LIVE: PSLV C38 - Cartosat-2E & 30 nanosats - June 23, 2017 (03:59 UTC) | Cartosat-2(S)/Cubesats ; PSLV Rideshare 10 ; UCLSat ; NIUSAT-Keralshree ; Cartosat-2 Serie |
| 2017-07-05 | nsf | 43211 | SpaceX Falcon 9 : Intelsat 35e : July 2017 : UPDATES | Intelsat IS-35e ; Intelsat IS-35e ; Intelsat IS-35e |
| 2017-07-05 | nsf | 43211 | SpaceX Falcon 9 : Intelsat 35e : July 2, 2017 : UPDATES | Intelsat IS-35e ; Intelsat IS-35e ; Intelsat IS-35e |
| 2017-07-05 | nsf | 43211 | SCRUB: SpaceX Falcon 9 : Intelsat 35e : July 2, 2017 : UPDATES | Intelsat IS-35e ; Intelsat IS-35e ; Intelsat IS-35e |
| 2017-07-05 | nsf | 43211 | LIVE: SpaceX Falcon 9 : Intelsat 35e : July 3, 2017 : UPDATES | Intelsat IS-35e ; Intelsat IS-35e ; Intelsat IS-35e |
| 2017-07-05 | nsf | 43211 | LIVE: SpaceX Falcon 9 : Intelsat 35e : July 5, 2017 : UPDATES | Intelsat IS-35e ; Intelsat IS-35e ; Intelsat IS-35e |
| 2017-08-24 | nsf | 43547 | SpaceX Falcon 9 : CRS-12 : Aug 14, 2017 : LAUNCH VIEWING MEETUP - LONDON | Formosat-5 ; Formosat-5 ; FORMOSAT 5 |
| 2017-09-24 | nsf | 37827 | Atlas V 541 - NROL-42 - VAFB SLC-3E - June 13, 2017 | USA 278 ; Adv TRUMPET 4? ; USA 278 |
| 2017-09-24 | nsf | 37827 | Atlas V 541 - NROL-42 - VAFB SLC-3E - September 11, 2017 | USA 278 ; Adv TRUMPET 4? ; USA 278 |
| 2017-09-24 | nsf | 37827 | Atlas V 541 - NROL-42 - VAFB SLC-3E - September 14, 2017 | USA 278 ; Adv TRUMPET 4? ; USA 278 |
| 2017-09-24 | nsf | 37827 | Atlas V 541 - NROL-42 - VAFB SLC-3E - September, 2017 | USA 278 ; Adv TRUMPET 4? ; USA 278 |
| 2017-09-24 | nsf | 37827 | Atlas V 541 - NROL-42 - VAFB SLC-3E - September 21, 2017 | USA 278 ; Adv TRUMPET 4? ; USA 278 |
| 2017-09-24 | nsf | 37827 | Atlas V 541 - NROL-42 - VAFB SLC-3E - (Sep 22, 2017 05:38 UTC) (Sep 21 2238 PST) | USA 278 ; Adv TRUMPET 4? ; USA 278 |
| 2017-09-24 | nsf | 37827 | Atlas V 541 - NROL-42 - VAFB SLC-3E - (Sep 22, 2017 05:38 UTC) (Sep 21 2238 PDT) | USA 278 ; Adv TRUMPET 4? ; USA 278 |
| 2017-09-24 | nsf | 37827 | Atlas V 541 - NROL-42 - VAFB SLC-3E - (Sep 24, 2017 05:38 UTC) (Sep 23 2238 PDT) | USA 278 ; Adv TRUMPET 4? ; USA 278 |
| 2017-09-24 | nsf | 37827 | Atlas V 541 - NROL-42 - VAFB SLC-3E - Sep 24, 2017 05:30 UTC (Sep 23 2230 PDT) | USA 278 ; Adv TRUMPET 4? ; USA 278 |
| 2017-09-28 | nsf | 43481 | Proton-M/Briz M - AsiaSat9 - NET Sep 28, 2017 | Asiasat 9 ; Asiasat 9 ; Asiasat 9 |
| 2017-10-15 | nsf | 42905 | Atlas V 421 - NROL-52 Canaveral SLC-41 - August 31, 2017 | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | Atlas V 421 - NROL-52 Canaveral SLC-41 - September 25, 2017 | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | Atlas V 421 - NROL-52 Canaveral SLC-41 - September 28, 2017 | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | Atlas V 421 - NROL-52 Canaveral SLC-41 - October 5, 2017 | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | Atlas V 421 - NROL-52 Canaveral SLC-41 - October 5, 2017 (08:07 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | Atlas V 421 - NROL-52 Canaveral SLC-41 - October 6, 2017 (08:03 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | SCRUB: Atlas V 421 - NROL-52 Canaveral SLC-41 - October 6, 2017 (08:03 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | LIVE: Atlas V 421 - NROL-52 Canaveral SLC-41 - October 7, 2017 (07:59 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | SCRUB: Atlas V 421 - NROL-52 Canaveral SLC-41 - October 7, 2017 (07:59 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | SCRUB: Atlas V 421 - NROL-52 Canaveral SLC-41 - October 14, 2017 (07:59 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | SCRUB: Atlas V 421 - NROL-52 Canaveral SLC-41 - October 14, 2017 (07:31 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | LIVE: Atlas V 421 - NROL-52 Canaveral SLC-41 - October 14, 2017 (07:31 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | SCRUB: Atlas V 421 - NROL-52 Canaveral SLC-41 - October 14, 2017 (07:31 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | SCRUB: Atlas V 421 - NROL-52 Canaveral SLC-41 - October 14, 2017 (07:59 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-15 | nsf | 42905 | LIVE: Atlas V 421 - NROL-52 Canaveral SLC-41 - October 15, 2017 (07:28 UTC) | USA 279 ; QUASAR 20? ; USA 279 |
| 2017-10-31 | nsf | 34062 | Minotaur-C - SkySat-4/5/6/7/8/9? - Late 2015 | Skysat-8-13/Flock 3m ; Planet Express ; SkySat C11 ; SkySat C10 ; SkySat C9 ; SkySat C8 ;  |
| 2017-11-08 | nsf | 43800 | Vega flight VV11 - MN35-A (Morocco EO Sat 1) - Nov 8 (01:42:30 UTC) | Mohammed VI-A ; Mohammed VI-A ; Mohammed VI-A |
| 2018-01-12 | nsf | 43951 | Cartosat-2ER & al. - PSLV C40 - mid December 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 11 ; Cartosat-2 Series Satellite ; LEO Vantage 1 ; |
| 2018-01-12 | nsf | 43951 | Cartosat-2ER & 30 nanosats - PSLV C40 - December 16-31, 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 11 ; Cartosat-2 Series Satellite ; LEO Vantage 1 ; |
| 2018-01-12 | nsf | 43951 | Cartosat-2ER & 30 nanosats - PSLV C40 - December 30, 2017 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 11 ; Cartosat-2 Series Satellite ; LEO Vantage 1 ; |
| 2018-01-12 | nsf | 43951 | Cartosat-2ER & 30 nanosats - PSLV C40 - December 30 - January 7 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 11 ; Cartosat-2 Series Satellite ; LEO Vantage 1 ; |
| 2018-01-12 | nsf | 43951 | Cartosat-2ER & 30 nanosats - PSLV C40 - Dec 30, 2017 to Jan 7, 2018 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 11 ; Cartosat-2 Series Satellite ; LEO Vantage 1 ; |
| 2018-01-12 | nsf | 43951 | Cartosat-2ER & 30 nanosats - PSLV C40 - early January 2018 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 11 ; Cartosat-2 Series Satellite ; LEO Vantage 1 ; |
| 2018-01-12 | nsf | 43951 | Cartosat-2F & 30 nanosats - PSLV C40 - early January 2018 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 11 ; Cartosat-2 Series Satellite ; LEO Vantage 1 ; |
| 2018-01-12 | nsf | 43951 | Cartosat-2F & 30 nanosats - PSLV C40 - NET Jan 10, 2018 | Cartosat-2(S)/Cubesats ; PSLV Rideshare 11 ; Cartosat-2 Series Satellite ; LEO Vantage 1 ; |
| 2018-01-12 | nsf | 43951 | Cartosat-2F & 30 nanosats - PSLV C40 - January 12, 2018 (03:58 UTC) | Cartosat-2(S)/Cubesats ; PSLV Rideshare 11 ; Cartosat-2 Series Satellite ; LEO Vantage 1 ; |
| 2018-01-12 | nsf | 43951 | LIVE: Cartosat-2F & 30 nanosats - PSLV C40 - January 12, 2018 (03:58 UTC) | Cartosat-2(S)/Cubesats ; PSLV Rideshare 11 ; Cartosat-2 Series Satellite ; LEO Vantage 1 ; |
| 2018-01-12 | nsf | 42699 | Delta IV-M+(5,2) - NROL-47 October 18 -Vandenberg SLC-6 | USA 281 ; TOPAZ 5? ; USA 281 |
| 2018-01-12 | nsf | 42699 | Delta IV-M+(5,2) - NROL-47 December 20, 2017 -VAFB SLC-6 | USA 281 ; TOPAZ 5? ; USA 281 |
| 2018-01-12 | nsf | 42699 | Delta IV-M+(5,2) - NROL-47 October 18, 2017 -VAFB SLC-6 | USA 281 ; TOPAZ 5? ; USA 281 |
| 2018-01-12 | nsf | 42699 | Delta IV-M+(5,2) - NROL-47 December 13, 2017 -VAFB SLC-6 | USA 281 ; TOPAZ 5? ; USA 281 |
| 2018-01-12 | nsf | 42699 | Delta IV-M+(5,2) - NROL-47 Jan 10, 2018 -VAFB SLC-6 | USA 281 ; TOPAZ 5? ; USA 281 |
| 2018-01-12 | nsf | 42699 | LIVE: Delta IV-M+(5,2) - NROL-47 - Vandenberg - January 10, 2018 | USA 281 ; TOPAZ 5? ; USA 281 |
| 2018-01-12 | nsf | 42699 | SCRUB: Delta IV-M+(5,2) - NROL-47 - Vandenberg - January 10, 2018 | USA 281 ; TOPAZ 5? ; USA 281 |
| 2018-01-12 | nsf | 42699 | LIVE: Delta IV-M+(5,2) - NROL-47 - Vandenberg - January 11, 2018 | USA 281 ; TOPAZ 5? ; USA 281 |
| 2018-01-12 | nsf | 42699 | SCRUB: Delta IV-M+(5,2) - NROL-47 - Vandenberg - January 11, 2018 | USA 281 ; TOPAZ 5? ; USA 281 |
| 2018-01-12 | nsf | 42699 | LIVE: Delta IV-M+(5,2) - NROL-47 - Vandenberg - January 12, 2018 | USA 281 ; TOPAZ 5? ; USA 281 |
| 2018-01-21 | nsf | 43625 | SCRUB: Electron 2nd Test Flight "Still Testing" - 3 Cubesats - December 15, 2017 | Still Testing ; Electron 02 Rideshare ; Dove Pioneer ; Lemur-2-Marshall ; Lemur-2-Tallhamn |
| 2018-01-21 | nsf | 43625 | Electron 2nd Test Flight "Still Testing" - 3 Cubesats - NET January 2018 | Still Testing ; Electron 02 Rideshare ; Dove Pioneer ; Lemur-2-Marshall ; Lemur-2-Tallhamn |
| 2018-01-21 | nsf | 43625 | SCRUB: Electron 2nd Test Flight "Still Testing" - 3 Cubesats - January 20, 2018 | Still Testing ; Electron 02 Rideshare ; Dove Pioneer ; Lemur-2-Marshall ; Lemur-2-Tallhamn |
| 2018-02-03 | nsf | 42693 | SS-520-5 - TRICOM-1R - Early 2018 | Tasuki ; TRICOM-1R ; Tasuki |
| 2018-02-03 | nsf | 42693 | SS-520-5 - TRICOM-1R - December 25, 2017 (01:00 UTC) | Tasuki ; TRICOM-1R ; Tasuki |
| 2018-02-03 | nsf | 42693 | SS-520-5 - TRICOM-1R - December 28, 2017 (03:30 UTC) | Tasuki ; TRICOM-1R ; Tasuki |
| 2018-02-03 | nsf | 42693 | SS-520-5 - TRICOM-1R - NET Late December 2017 | Tasuki ; TRICOM-1R ; Tasuki |
| 2018-02-03 | nsf | 42693 | SS-520-5 - TRICOM-1R - NET January 2018 | Tasuki ; TRICOM-1R ; Tasuki |
| 2018-02-03 | nsf | 42693 | SS-520-5 - TRICOM-1R - February 3, 2018 (05:00 UTC) | Tasuki ; TRICOM-1R ; Tasuki |
| 2018-02-03 | nsf | 42693 | SS-520-5 - TRICOM-1R - February 3, 2018 (05:03 UTC) | Tasuki ; TRICOM-1R ; Tasuki |
| 2018-02-03 | nsf | 42693 | LIVE: SS-520-5 - TRICOM-1R - February 3, 2018 (05:03 UTC) | Tasuki ; TRICOM-1R ; Tasuki |
| 2018-02-22 | nsf | 44892 | SpaceX Falcon 9 : PAZ & Microsat 2a/2b : SLC-4E Vandy - UPDATES - Feb 16, 2018 | PAZ ; Tintin Prototypes ; Paz ; Tintin A ; Tintin B |
| 2018-02-22 | nsf | 44892 | SpaceX Falcon 9 : PAZ & Microsat 2a/2b : SLC-4E Vandy - UPDATES - Feb 17, 2018 | PAZ ; Tintin Prototypes ; Paz ; Tintin A ; Tintin B |
| 2018-02-22 | nsf | 44892 | SpaceX Falcon 9 : PAZ & Microsat 2a/2b : SLC-4E Vandy - UPDATES - Feb 18, 2018 | PAZ ; Tintin Prototypes ; Paz ; Tintin A ; Tintin B |
| 2018-02-22 | nsf | 44892 | SpaceX Falcon 9 : PAZ & Microsat 2a/2b : SLC-4E Vandy - UPDATES - Feb 21, 2018 | PAZ ; Tintin Prototypes ; Paz ; Tintin A ; Tintin B |
| 2018-02-22 | nsf | 44892 | SpaceX Falcon 9 : PAZ & Microsat 2a/2b : SLC-4E Vandy - UPDATES - Feb 22, 2018 | PAZ ; Tintin Prototypes ; Paz ; Tintin A ; Tintin B |
| 2018-02-27 | nsf | 44532 | IGS Optical-6 - H-IIA F38 - February 25, 2018 (04:00-06:00 UTC) | IGS O-6 ; IGS O-6 ; JSE kougaku 6 gouki |
| 2018-02-27 | nsf | 44532 | IGS Optical-6 - H-IIA F38 - February 25, 2018 04:05-06:00 UTC | IGS O-6 ; IGS O-6 ; JSE kougaku 6 gouki |
| 2018-02-27 | nsf | 44532 | IGS Optical-6 - H-IIA F38 - February 26, 2018 04:34-04:48 UTC | IGS O-6 ; IGS O-6 ; JSE kougaku 6 gouki |
| 2018-02-27 | nsf | 44532 | LIVE: IGS Optical-6 - H-IIA F38 - February 27, 2018 (04:34 UTC) | IGS O-6 ; IGS O-6 ; JSE kougaku 6 gouki |
| 2018-04-14 | nsf | 44719 | Atlas V 551 - AFSPC-11 - April 12, 2018 | CBAS/EAGLE ; CBAS/EAGLE ; CBAS-SATCOM ; EAGLE ; USA 285 ; USA 286 ; MYCROFT |
| 2018-04-14 | nsf | 44719 | Atlas V 551 - AFSPC-11 - April 14, 2018 | CBAS/EAGLE ; CBAS/EAGLE ; CBAS-SATCOM ; EAGLE ; USA 285 ; USA 286 ; MYCROFT |
| 2018-04-26 | nsf | 45170 | Zhuai-1 sats & others - CZ-11 - JSLC - End of March or April 2018 | Zhuhai-1 02 zu ; OVS-2, OHS-1A/B/C/D ; Qingkeda 1 ; OVS-2 ; OHS-1 02 xing ; Guiyang-1 ; OH |
| 2018-06-12 | nsf | 45460 | H-IIA F39 - IGS Radar-6 - June 11, 2018 (04:00-06:00 UTC) | IGS R-6 ; IGS R-6 ; JSE reda-6 gouki |
| 2018-06-12 | nsf | 45460 | H-IIA F39 - IGS Radar-6 - June 12, 2018 (04:20-04:33 UTC) | IGS R-6 ; IGS R-6 ; JSE reda-6 gouki |
| 2018-08-22 | nsf | 27667 | ESA - ADM-Aeolus updates | Aeolus ; ADM-Aeolus ; Aeolus |
| 2018-09-16 | nsf | 46022 | SSTL S1-4 and NovaSAR-1 - PSLV C42 - September 15th 2018 | NovaSAR-S/S1-4 ; PSLV Rideshare 12 ; S1-4 ; NovaSAR-S |
| 2018-09-16 | nsf | 46022 | SSTL S1-4 and NovaSAR-1 - PSLV C42 - September 16th 2018 | NovaSAR-S/S1-4 ; PSLV Rideshare 12 ; S1-4 ; NovaSAR-S |
| 2018-09-16 | nsf | 46022 | SSTL S1-4 and NovaSAR-1 - PSLV C42 - September 15th 2018 | NovaSAR-S/S1-4 ; PSLV Rideshare 12 ; S1-4 ; NovaSAR-S |
| 2018-09-16 | nsf | 46022 | SSTL S1-4 and NovaSAR-1 - PSLV C42 - September 16, 2018 (16:38 UTC) | NovaSAR-S/S1-4 ; PSLV Rideshare 12 ; S1-4 ; NovaSAR-S |
| 2018-10-27 | nsf | 46247 | CCTV Future-1 - ZhuQue-1 - JSLC - Q4 2018 | Weilai ; Weilai |
| 2018-10-27 | nsf | 46247 | CCTV Future-1 - ZhuQue-1 - JSLC - Oct 14, 2018 | Weilai ; Weilai |
| 2018-10-27 | nsf | 46247 | Weilai-1 (Future-1) - ZhuQue-1 - JSLC - Oct 14, 2018 | Weilai ; Weilai |
| 2018-10-27 | nsf | 46247 | Weilai-1 (Future-1) - ZhuQue-1 - JSLC - October 27, 2018 | Weilai ; Weilai |
| 2018-11-19 | nsf | 46640 | SaudiSAT 5A/B & others - CZ-2D - Jiuquan - November 19, 2018 (~23:40 UTC) | Shiyan 6 ; Shiyan 6 ; Tianzhi-1 ; Shiyan 6 ; Tianping-1A ; Jiading-1 ; Tianping-1B |
| 2018-11-29 | nsf | 45497 | SSTL-S1? - PSLV C42 - August 2018 | HySIS/Cubesats ; PSLV Rideshare 13 ; HySIS ; HSAT-1 ; FACSAT ; Centauri 2 ; Flock 3r-9 ; F |
| 2018-11-29 | nsf | 45497 | "ISRO EO sat" & 25-30 foreign small sats - PSLV C42 - August 2018 | HySIS/Cubesats ; PSLV Rideshare 13 ; HySIS ; HSAT-1 ; FACSAT ; Centauri 2 ; Flock 3r-9 ; F |
| 2018-11-29 | nsf | 45497 | Indian launch schedule | HySIS/Cubesats ; PSLV Rideshare 13 ; HySIS ; HSAT-1 ; FACSAT ; Centauri 2 ; Flock 3r-9 ; F |
| 2018-12-03 | nsf | 38551 | SpaceX Falcon 9 - SSO-A (Sun Synch Express) - late 2017 | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 38551 | SpaceX Falcon 9 - Spaceflight SSO-A (Sun Synch Express) - 2018 | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 38551 | SpaceX Falcon 9 - Spaceflight SSO-A (Sun Synch Express) - Q1 2018 | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 38551 | SpaceX Falcon 9 : Spaceflight SSO-A (Sun Synch Express) : Q1 2018 | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 38551 | SpaceX Falcon 9 : Spaceflight SSO-A (Sun Synch Express) : Q2 2018 | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 38551 | SpaceX Falcon 9 : Spaceflight SSO-A : December 3, 2018 - DISCUSSION | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 46756 | SpaceX Falcon 9 : Spaceflight SSO-A (Sun Synch Express) : Nov 19, 2018 - UPDATES | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 46756 | SpaceX Falcon 9 : Spaceflight SSO-A : Nov 19, 2018 - UPDATES | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 46756 | SpaceX Falcon 9 : Spaceflight SSO-A : NET Nov. 2018 - UPDATES | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 46756 | SpaceX Falcon 9 : Spaceflight SSO-A : NET Nov. 27, 2018 - UPDATES | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 46756 | SpaceX Falcon 9 : Spaceflight SSO-A : Nov. 28, 2018 - UPDATES | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 46756 | SpaceX Falcon 9 : Spaceflight SSO-A : NET Dec. 1, 2018 - UPDATES | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 46756 | SpaceX Falcon 9 : Spaceflight SSO-A : Dec. 2, 2018 - UPDATES | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-03 | nsf | 46756 | SpaceX Falcon 9 : Spaceflight SSO-A : NET Dec. 3, 2018 - UPDATES | SSO-A ; SSO-A ; MinXSS 2 ; SIRION Pathfinder 2 ; Sherpa LFF ; WeissSat 1 ; STPSat-5 ; Sher |
| 2018-12-16 | nsf | 43403 | Electron - ELaNA XIX - NET 1st March 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron "BUSINESS TIME" - ELaNA XIX - NET 1st March 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron - ELaNA XIX - NET Q2 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron - ELaNA XIX - NET June, 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron - ELaNA XIX - H2 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron - ELaNA XIX - December, 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron - VCLS-1 - December 10, 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron - ELaNA XIX - December 10, 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron - ELaNA XIX - NET December 13, 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron - ELaNA XIX - NET December, 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron - ELaNA XIX - NET December 16, 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-16 | nsf | 43403 | Electron - ELaNA XIX - December 16, 2018 | This One's For Pickering ; Electron 04 Rideshare ; TOMSAT R3 ; Shields ; STF-1 ; CeREs ; R |
| 2018-12-19 | nsf | 46988 | New Shepard - Flight 10 - 18 Dec 2018 (14:30 UTC) | CSO 1 ; CSO 1 ; CSO-1 |
| 2018-12-19 | nsf | 46988 | New Shepard - Flight 10 - 19 Dec 2018 (14:30 UTC) | CSO 1 ; CSO 1 ; CSO-1 |
| 2018-12-29 | nsf | 45066 | China announces the Hongyan satellite constellation | Hongyan-1 ; Hongyan-1 ; Yunhai-2 01 xing ; Yunhai-2 02 xing ; Yunhai-2 03 xing ; Yunhai-2  |
| 2018-12-29 | nsf | 45066 | Hongyan - CZ-2D - JSLC, LC43/94 - December 2018 (?) | Hongyan-1 ; Hongyan-1 ; Yunhai-2 01 xing ; Yunhai-2 02 xing ; Yunhai-2 03 xing ; Yunhai-2  |
| 2018-12-29 | nsf | 45066 | Hongyan - CZ-2D/YZ-3 - JSLC, LC43/94 - December 29, 2018 | Hongyan-1 ; Hongyan-1 ; Yunhai-2 01 xing ; Yunhai-2 02 xing ; Yunhai-2 03 xing ; Yunhai-2  |
| 2018-12-29 | nsf | 45066 | Hongyan - CZ-2D/YZ-3 - JSLC, LC43/94 - December 29, 2018 (~08:00 UTC) | Hongyan-1 ; Hongyan-1 ; Yunhai-2 01 xing ; Yunhai-2 02 xing ; Yunhai-2 03 xing ; Yunhai-2  |
| 2019-01-18 | nsf | 46898 | Innovative Satellite-1 - Epsilon(F4) - January 17, 2019 (0:50 UST) | RAPIS ; RAPIS ; RAPIS-1 ; Fuji-OSCAR-98 ; RiseSat ; MicroDragon ; Fuji-OSCAR-99 ; ALE-1 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - Sep 15, 2018 - VAFB SLC-6 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - Sep 26, 2018 - VAFB SLC-6 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - Dec. 3, 2018 - VAFB SLC-6 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - Nov 29, 2018 - VAFB SLC-6 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - Nov. 29, 2018 - VAFB SLC-6 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - Dec. 7, 2018 - VAFB SLC-6 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - December 7, 2018 - VAFB SLC-6 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - December 7, 2018 - VAFB SLC-6 (20:19 PST) | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | SCRUB: Delta IV-H - NROL-71 - December 7, 2018 - VAFB SLC-6 (20:19 PST) | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - December 8, 2018 - VAFB SLC-6 (20:06 PST) | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - December 8, 2018 - VAFB SLC-6 (20:15 PST) | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | SCRUB: Delta IV-H - NROL-71 - December 8, 2018 - VAFB SLC-6 (20:15 PST) | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - December 18, 2018 - VAFB SLC-6 (17:57 PST) | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | SCRUB: Delta IV-H - NROL-71 - December 8, 2018 - VAFB SLC-6 (20:15 PST) | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - December 18/19, 2018 - VAFB SLC-6 (1757 PST, 0157 UTC) | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - December 19/20, 2018 - VAFB SLC-6 (1744 PST, 0144 UTC) | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | SCRUB: Delta IV-H - NROL-71 - December 19/20, 2018 - SLC-6 (1744 PST, 0144 UTC) | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - NET December 30, 2018 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - NET Jan 6, 2019 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - NET January 11, 2019 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-19 | nsf | 44545 | Delta IV-H - NROL-71 - January 19, 2019 | USA 290 ; Improved CRYSTAL? ; USA 290 |
| 2019-01-24 | nsf | 46206 | EMIsat - PSLV C44 - December 2018 | Microsat-R ; Microsat-R ; Microsat-R ; KalamSat |
| 2019-01-24 | nsf | 46206 | EMIsat - PSLV C44 - NET January 2019 | Microsat-R ; Microsat-R ; Microsat-R ; KalamSat |
| 2019-03-02 | nsf | 36966 | SpaceX Falcon 9 - Dragon 2 - SpX-DM1 - December, 2016 - General Thread | Crew Dragon DM-1 ; Dragon C204 ; Crew Dragon |
| 2019-03-02 | nsf | 36966 | SpaceX Falcon 9 / Dragon 2 : SpX-DM1 : March 2, 2019 : DISCUSSION | Crew Dragon DM-1 ; Dragon C204 ; Crew Dragon |
| 2019-03-02 | nsf | 36966 | SpaceX Falcon 9 / Dragon 2 : SpX-DM1 : February, 2018 : General Thread | Crew Dragon DM-1 ; Dragon C204 ; Crew Dragon |
| 2019-03-02 | nsf | 47095 | SpaceX Falcon 9 / Dragon 2 : SpX-DM1 : NET February 2019 : UPDATES | Crew Dragon DM-1 ; Dragon C204 ; Crew Dragon |
| 2019-03-02 | nsf | 47095 | SpaceX Falcon 9 / Dragon 2 : SpX-DM1 : NET March 2019 : UPDATES | Crew Dragon DM-1 ; Dragon C204 ; Crew Dragon |
| 2019-03-02 | nsf | 47095 | SpaceX Falcon 9 / Dragon 2 : SpX-DM1 : NET March: UPDATES | Crew Dragon DM-1 ; Dragon C204 ; Crew Dragon |
| 2019-03-02 | nsf | 47095 | SpaceX Falcon 9 / Dragon 2 : SpX-DM1 : NET March 2, 2019: UPDATES | Crew Dragon DM-1 ; Dragon C204 ; Crew Dragon |
| 2019-03-02 | nsf | 47095 | SpaceX Falcon 9 / Dragon 2 : SpX-DM1 : March 2, 2019: UPDATES | Crew Dragon DM-1 ; Dragon C204 ; Crew Dragon |
| 2019-06-29 | nsf | 48136 | Electron - Spaceflight - "Make it Rain" - NET June, 2019 | Make It Rain ; BlackSky Global 3 ; PAINANI-1 ; Prometheus 2.9 ; Global-3 ; ACRUX 1 ; Space |
| 2019-06-29 | nsf | 48136 | Electron - Spaceflight - "Make it Rain" - June 27, 2019 (04:30 UTC) | Make It Rain ; BlackSky Global 3 ; PAINANI-1 ; Prometheus 2.9 ; Global-3 ; ACRUX 1 ; Space |
| 2019-06-29 | nsf | 48136 | Electron - Spaceflight - "Make it Rain" - June 29, 2019 (04:30 UTC) | Make It Rain ; BlackSky Global 3 ; PAINANI-1 ; Prometheus 2.9 ; Global-3 ; ACRUX 1 ; Space |
| 2019-07-11 | nsf | 47707 | Vega VV15 - Falcon Eye 1 - NET April 2019 | FalconEye 1 ; FalconEye 1 |
| 2019-07-11 | nsf | 47707 | Vega VV15 - Falcon Eye 1 - NET July 2019 | FalconEye 1 ; FalconEye 1 |
| 2019-07-11 | nsf | 47707 | Vega VV15 - Falcon Eye 1 - July 6, 2019 (01:53 UTC) | FalconEye 1 ; FalconEye 1 |
| 2019-07-11 | nsf | 47707 | Vega VV15 - Falcon Eye 1 - July 7, 2019 (01:53 UTC) | FalconEye 1 ; FalconEye 1 |
| 2019-07-11 | nsf | 47707 | Vega VV15 - Falcon Eye 1 - July 8, 2019 (01:53 UTC) | FalconEye 1 ; FalconEye 1 |
| 2019-07-11 | nsf | 47707 | Vega VV15 - Falcon Eye 1 - July 9, 2019 (01:53 UTC) | FalconEye 1 ; FalconEye 1 |
| 2019-07-11 | nsf | 47707 | Vega VV15 - Falcon Eye 1 - NET July 9, 2019 (01:53 UTC) | FalconEye 1 ; FalconEye 1 |
| 2019-07-11 | nsf | 47707 | Vega VV15 - Falcon Eye 1 - July 10, 2019 (01:53 UTC) | FalconEye 1 ; FalconEye 1 |
| 2019-07-11 | nsf | 47707 | Vega VV15 - Falcon Eye 1 - NET July 11, 2019 (01:53 UTC) | FalconEye 1 ; FalconEye 1 |
| 2019-07-11 | nsf | 47707 | Vega VV15 - Falcon Eye 1 - July 11, 2019 (01:53 UTC) | FalconEye 1 ; FalconEye 1 |
| 2019-07-25 | nsf | 48087 | Hyperbola-1 maiden launch - Jiuquan - late May 2019 | CAS-7B ; CAS-7B ; Bei Ligong 1 hao |
| 2019-07-25 | nsf | 48087 | Hyperbola-1 (SQX-1) maiden launch - Jiuquan - late May 2019 | CAS-7B ; CAS-7B ; Bei Ligong 1 hao |
| 2019-07-25 | nsf | 48087 | Hyperbola-1 (SQX-1) maiden launch - Jiuquan - June 2019 | CAS-7B ; CAS-7B ; Bei Ligong 1 hao |
| 2019-07-25 | nsf | 48087 | Hyperbola-1 (SQX-1) maiden launch - Jiuquan - June 10, 2019 | CAS-7B ; CAS-7B ; Bei Ligong 1 hao |
| 2019-07-25 | nsf | 48087 | Hyperbola-1 (SQX-1) maiden launch - Jiuquan - Late June 2019 | CAS-7B ; CAS-7B ; Bei Ligong 1 hao |
| 2019-07-25 | nsf | 48087 | Hyperbola-1 (SQX-1) maiden launch - Jiuquan - July 2019 | CAS-7B ; CAS-7B ; Bei Ligong 1 hao |
| 2019-07-25 | nsf | 48087 | Hyperbola-1 (SQX-1) maiden launch - Jiuquan - July 22, 2019 | CAS-7B ; CAS-7B ; Bei Ligong 1 hao |
| 2019-07-25 | nsf | 48087 | Hyperbola-1 (SQX-1) maiden launch - Jiuquan - July 25, 2019 (05:00UTC) | CAS-7B ; CAS-7B ; Bei Ligong 1 hao |
| 2019-08-06 | nsf | 47418 | Ariane 5 VA249? - Intelsat 39 and GSAT-30 - NET June 2019 | EDRS-C/IS-39 ; EDRS-C/IS-39 ; EDRS C ; Intelsat IS-39 |
| 2019-08-06 | nsf | 47418 | Ariane 5 VA249 - Intelsat 39 and GSAT-30 - NET June 2019 | EDRS-C/IS-39 ; EDRS-C/IS-39 ; EDRS C ; Intelsat IS-39 |
| 2019-08-06 | nsf | 47418 | Ariane 5 VA249 - Intelsat 39 and GSAT-30 - 3rd quarter 2019 | EDRS-C/IS-39 ; EDRS-C/IS-39 ; EDRS C ; Intelsat IS-39 |
| 2019-08-17 | nsf | 48034 | Jielong-1 maiden launch - Jiuquan - June 10, 2019 | QS1-01 ; QS1-01 ; Qiancheng-01 ; Tianqi Xingzuo 1-03 ; Xingshidai-5 |
| 2019-08-17 | nsf | 48034 | Jielong-1 maiden launch - Jiuquan - NET May 2019 | QS1-01 ; QS1-01 ; Qiancheng-01 ; Tianqi Xingzuo 1-03 ; Xingshidai-5 |
| 2019-08-17 | nsf | 48034 | Jielong-1 maiden launch - Jiuquan - NET June 2019 | QS1-01 ; QS1-01 ; Qiancheng-01 ; Tianqi Xingzuo 1-03 ; Xingshidai-5 |
| 2019-08-17 | nsf | 48034 | Jielong-1 maiden launch - Jiuquan - NET July 2019 | QS1-01 ; QS1-01 ; Qiancheng-01 ; Tianqi Xingzuo 1-03 ; Xingshidai-5 |
| 2019-08-17 | nsf | 48034 | Jielong-1 maiden launch - Jiuquan - August 2019 | QS1-01 ; QS1-01 ; Qiancheng-01 ; Tianqi Xingzuo 1-03 ; Xingshidai-5 |
| 2019-08-17 | nsf | 48034 | Jielong-1 maiden launch - Jiuquan - August 17(?), 2019 | QS1-01 ; QS1-01 ; Qiancheng-01 ; Tianqi Xingzuo 1-03 ; Xingshidai-5 |
| 2019-08-17 | nsf | 48034 | Jielong-1 maiden launch - Jiuquan - August 17, 2019 (~04:15 UTC?) | QS1-01 ; QS1-01 ; Qiancheng-01 ; Tianqi Xingzuo 1-03 ; Xingshidai-5 |
| 2019-10-09 | nsf | 41418 | ILS Proton-M - EUTELSAT 5 West B - 2018 | MEV-1/Eutelsat-5WB ; MEV-1/Eutelsat-5WB ; EUTELSAT 5WB ; MEV-1 |
| 2019-11-26 | nsf | 48235 | Ariane 5 VA250 - Inmarsat 5 F5 (GX-5) & ? - Nov 22, 2019 | TIBA-1/Inmarsat GX5 ; TIBA-1/Inmarsat GX5 ; Tiba 1 ; Inmarsat GX5 |
| 2019-12-07 | nsf | 49515 | Xingyun-2 01 & 02 - KZ-1A (Y6) - JSLC - December 2019 | HEAD/Tianqi ; HEAD/Tianqi ; HEAD-2A ; HEAD-2B ; Tianyi-16 ; Tianyi-17 ; Tianqi Xingzuo 1-0 |
| 2019-12-07 | nsf | 49515 | Xingyun-2 01 & 02 - KZ-1A (Y6) - TSLC - December 7, 2019 | HEAD/Tianqi ; HEAD/Tianqi ; HEAD-2A ; HEAD-2B ; Tianyi-16 ; Tianyi-17 ; Tianqi Xingzuo 1-0 |
| 2019-12-07 | nsf | 49515 | Xingyun-2 01 & 02 - KZ-1A (Y6) - TSLC - December 7, 2019 (~08:55 UTC) | HEAD/Tianqi ; HEAD/Tianqi ; HEAD-2A ; HEAD-2B ; Tianyi-16 ; Tianyi-17 ; Tianqi Xingzuo 1-0 |
| 2019-12-07 | nsf | 49515 | Xingyun-2 01 & 02 (?) - KZ-1A (Y6) - TSLC - December 7, 2019 (~08:55 UTC) | HEAD/Tianqi ; HEAD/Tianqi ; HEAD-2A ; HEAD-2B ; Tianyi-16 ; Tianyi-17 ; Tianqi Xingzuo 1-0 |
| 2020-02-09 | nsf | 49502 | H-IIA-202 F41(?) - IGS Optical-7 - 2020 | IGS O-7 ; IGS O-7 ; JSE kougaku 7 gouki |
| 2020-02-09 | nsf | 49502 | H-IIA-202 F41 - IGS Optical-7 - January 27, 2020 (01:XX UTC) | IGS O-7 ; IGS O-7 ; JSE kougaku 7 gouki |
| 2020-02-09 | nsf | 49502 | H-IIA-202 F41 - IGS Optical-7 - January 28, 2020 (01:34 UTC) | IGS O-7 ; IGS O-7 ; JSE kougaku 7 gouki |
| 2020-02-09 | nsf | 49502 | H-IIA-202 F41 - IGS Optical-7 - January 2020 (NET) | IGS O-7 ; IGS O-7 ; JSE kougaku 7 gouki |
| 2020-02-09 | nsf | 49502 | H-IIA-202 F41 - IGS Optical-7 - NET February 2020 | IGS O-7 ; IGS O-7 ; JSE kougaku 7 gouki |
| 2020-02-09 | nsf | 49502 | H-IIA-202 F41 - IGS Optical-7 - NET February 8, 2020, ~01:34 UTC | IGS O-7 ; IGS O-7 ; JSE kougaku 7 gouki |
| 2020-02-09 | nsf | 49502 | H-IIA-202 F41 - IGS Optical-7 - February 9, 2020 (01:34 UTC) | IGS O-7 ; IGS O-7 ; JSE kougaku 7 gouki |
| 2020-02-09 | nsf | 49952 | Zafar-1 - Simorgh - Imam Khomeini SC - February 1-11, 2020 | Zafar ; Zafar |
| 2020-02-09 | nsf | 49952 | Zafar-1 - Simorgh - Imam Khomeini SC - February 7, 2020 | Zafar ; Zafar |
| 2020-02-09 | nsf | 49952 | Zafar-1 - Simorgh - Imam Khomeini SC - NLT February 11, 2020 | Zafar ; Zafar |
| 2020-02-19 | nsf | 50062 | XJS-F (?) - CZ-2D - Xichang - February 2020 | XJS C-F ; XJS C-F ; Xin jishu shiyan C xing ; Xin jishu shiyan D xing ; Xin jishu shiyan E |
| 2020-02-19 | nsf | 50062 | XJS-F (?) - CZ-2D - Xichang - February 19 / 21, 2020 | XJS C-F ; XJS C-F ; Xin jishu shiyan C xing ; Xin jishu shiyan D xing ; Xin jishu shiyan E |
| 2020-02-19 | nsf | 50062 | XJS-F (?) - CZ-2D - Xichang - February 19, 2020, ~21:05 UTC | XJS C-F ; XJS C-F ; Xin jishu shiyan C xing ; Xin jishu shiyan D xing ; Xin jishu shiyan E |
| 2020-03-16 | nsf | 49871 | XJY-6 - CZ-7A (Y1) - WSLC - March, 2020 | XYZ-6 ; XYZ-6 |
| 2020-03-16 | nsf | 49871 | XJY-6 - CZ-7A (Y1) - WSLC - March 2020 | XYZ-6 ; XYZ-6 |
| 2020-03-16 | nsf | 49871 | XJY-6 - CZ-7A (Y1) - WSLC - March 16, 2020 | XYZ-6 ; XYZ-6 |
| 2020-03-16 | nsf | 49871 | XJY-6 - CZ-7A (Y1) - WSLC - NET March 16, 2020 | XYZ-6 ; XYZ-6 |
| 2020-03-16 | nsf | 49871 | XJY-6 - CZ-7A (Y1) - WSLC - March 16, 2020 (12:42 UTC?) | XYZ-6 ; XYZ-6 |
| 2020-03-16 | nsf | 49871 | XJY-6 - CZ-7A (Y1) - WSLC - March 16, 2020 (13:15 UTC?) | XYZ-6 ; XYZ-6 |
| 2020-05-05 | nsf | 43133 | New Generation Manned Spacecraft - CZ-5B - Wenchang - 2018 | XZF-SC/RCS-FC-SC ; XZF-FC/RCS-FC-SC ; XZF-SC ; RCS-FC-SC |
| 2020-05-05 | nsf | 43133 | New Generation Chinese Crew Spacecraft - CZ-5B - Wenchang - April 2020 | XZF-SC/RCS-FC-SC ; XZF-FC/RCS-FC-SC ; XZF-SC ; RCS-FC-SC |
| 2020-05-05 | nsf | 43133 | CZ-5B - New Generation Chinese Crew Spacecraft - Wenchang - April 2020 | XZF-SC/RCS-FC-SC ; XZF-FC/RCS-FC-SC ; XZF-SC ; RCS-FC-SC |
| 2020-05-05 | nsf | 43133 | New Generation Chinese Crew Spacecraft - CZ-5B - Wenchang - ~April 24, 2020 | XZF-SC/RCS-FC-SC ; XZF-FC/RCS-FC-SC ; XZF-SC ; RCS-FC-SC |
| 2020-05-05 | nsf | 43133 | New Generation Chinese Crew Spacecraft - CZ-5B - Wenchang - April (?) 2020 | XZF-SC/RCS-FC-SC ; XZF-FC/RCS-FC-SC ; XZF-SC ; RCS-FC-SC |
| 2020-05-05 | nsf | 43133 | New Generation Chinese Crew Spacecraft - CZ-5B - Wenchang - May 2020 | XZF-SC/RCS-FC-SC ; XZF-FC/RCS-FC-SC ; XZF-SC ; RCS-FC-SC |
| 2020-05-05 | nsf | 43133 | New Generation Chinese Crew Spacecraft - CZ-5B - Wenchang - May 5, 2020 | XZF-SC/RCS-FC-SC ; XZF-FC/RCS-FC-SC ; XZF-SC ; RCS-FC-SC |
| 2020-05-05 | nsf | 43133 | New Generation Crew Spacecraft Test - CZ-5B - Wenchang - May 5, 2020 - 1000UTC | XZF-SC/RCS-FC-SC ; XZF-FC/RCS-FC-SC ; XZF-SC ; RCS-FC-SC |
| 2020-06-30 | nsf | 42527 | SpaceX Falcon 9 - GPS IIIA-3 (Awarded 2017-03-14) - Cape Canaveral - Feb. 2019 | GPS III SV-03 ; GPS III SV-03 ; GPS III SV03 |
| 2020-07-04 | nsf | 51126 | Shiyan Weixing-6 (02) - CZ-2D - JSLC - July 2020 | Shiyan 6-02 ; SW6-02 ; Shiyan 6-02 |
| 2020-07-04 | nsf | 51126 | Shiyan Weixing-6 (02) - CZ-2D - JSLC - July 4, 2020 (~23:45 UTC) | Shiyan 6-02 ; SW6-02 ; Shiyan 6-02 |
| 2020-07-23 | nsf | 48559 | Chinese Mars mission | Tianwen-1 ; Tianwen-1 ; Tianwen-1 Orbiter |
| 2020-10-28 | nsf | 51977 | Electron - Flight 15 Canon/Planet - LC-1 - October 2020 | In Focus ; Electron 15 Rideshare ; Flock 4e'-1 ; Flock 4e'-7 ; Flock 4e'-9 ; Flock 4e'-8 ; |
| 2020-11-06 | nsf | 47198 | Satellogic sats - CZ-6 - TSLC - Late 2019 | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | Satellogic sats - CZ-6 - TSLC - July 2020 | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | Satellogic sats - CZ-6 - TSLC - 2020 | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | Satellogic sats - CZ-6 - TSLC - Late September 2020 | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | Satellogic sats - CZ-6 - Taiyuan - Mid-October 2020 | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | Satellogic sats - CZ-6 - Taiyuan - October 14, 2020 | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | 13 Satellogic ÑuSats - CZ-6 - Taiyuan - October 14, 2020 | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | 10 Satellogic ÑuSats - CZ-6 - Taiyuan - October 14, 2020 | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | 10 Satellogic ÑuSats - CZ-6 - Taiyuan - October 2020 (?) | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | 10 Satellogic ÑuSats - CZ-6 - Taiyuan - October 20, 2020 (?) | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | 10 Satellogic ÑuSats - CZ-6 - Taiyuan - October 2020 (?) | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | 10 Satellogic ÑuSats - CZ-6 - Taiyuan - November 6, 2020 | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-06 | nsf | 47198 | 10 Satellogic ÑuSats - CZ-6 - Taiyuan - November 6, 2020 (03:18 UTC) | Nusat 9-18 ; Nusat 9-18 ; Dorothy ; Alice ; Cora ; Katherine ; Hedy ; Caroline |
| 2020-11-13 | nsf | 49323 | Atlas V 551 - NROL-101 - CC SLC-41 - August 2020 | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - September 2020 | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - October 2020 | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 2020 | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 3, 2020 (22:30 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 3, 2020 (22:58 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 3, 2020 (22:30 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 3, 2020 (22:58 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - NET November 4, 2020 | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 4, 2020, 22:54UTC | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 4, 2020 (22:54 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | SCRUB: Atlas V 531 - NROL-101 - CC SLC-41 - November 4, 2020 (22:54 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | SCRUB : Atlas V 531 - NROL-101 - CC SLC-41 - November 4, 2020 (22:54 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - NET November 6, 2020 (~22:46 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - Nov 8, 2020 (22:36 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - Nov 11, 2020 (22:22 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 11, 2020 (22:22 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 12, 2020 (22:18 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 13, 2020 (22:13 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 13, 2020 (22:24 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-13 | nsf | 49323 | Atlas V 531 - NROL-101 - CC SLC-41 - November 13, 2020 (22:32 UTC) | USA 310 ; TOPAZ? ; USA 310 |
| 2020-11-29 | nsf | 51985 | Japanese Data Relay Satellite-1 (JDRS-1)? | DRS-1/ODRS ; Deta Chukei Eisei 1 ; Deta chukei eisei 1-goki |
| 2020-11-29 | nsf | 51985 | H-IIA - Japanese Data Relay Satellite-1 (JDRS-1) - October 29, 2020 | DRS-1/ODRS ; Deta Chukei Eisei 1 ; Deta chukei eisei 1-goki |
| 2020-11-29 | nsf | 51985 | H-IIA F43 - Japanese Data Relay Satellite-1 (JDRS-1) - November 29, 2020 | DRS-1/ODRS ; Deta Chukei Eisei 1 ; Deta chukei eisei 1-goki |
| 2020-11-29 | nsf | 51985 | H-IIA-204? F43 - Japanese Data Relay Satellite-1 (JDRS-1) - Nov 29 2020 0725 UTC | DRS-1/ODRS ; Deta Chukei Eisei 1 ; Deta chukei eisei 1-goki |
| 2020-11-29 | nsf | 51985 | H-IIA-202 F43 - Japanese Data Relay Satellite-1 (JDRS-1) - Nov 29 2020 0725 UTC | DRS-1/ODRS ; Deta Chukei Eisei 1 ; Deta chukei eisei 1-goki |
| 2020-12-02 | nsf | 49576 | Soyuz-ST-A/Fregat-M (VS24) - Falcon Eye 2 - NET February 20, 2020 | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-02 | nsf | 49576 | Soyuz-ST-A/Fregat-M (VS24) - Falcon Eye 2 - March 6, 2020 01:33 UTC | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-02 | nsf | 49576 | Soyuz-ST-A/Fregat-M VS24 - Falcon Eye 2 - March 6, 2020, 01:33 UTC | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-02 | nsf | 49576 | Soyuz-ST-A/Fregat-M VS24 - Falcon Eye 2 - March 7, 2020, 01:33 UTC | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-02 | nsf | 49576 | Soyuz-ST-A/Fregat-M VS24a - Falcon Eye 2 - NET end of November 2020 (01:33 UTC) | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-02 | nsf | 49576 | Soyuz-ST-A/Fregat-M VS24a - Falcon Eye 2 - November 28, 2020 (01:33 UTC) | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-02 | nsf | 49576 | Soyuz-ST-A/Fregat-M VS24a - Falcon Eye 2 - November 29, 2020 (01:33 UTC) | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-02 | nsf | 49576 | Soyuz-ST-A/Fregat-M VS24a - Falcon Eye 2 - November 30, 2020 (01:33 UTC) | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-02 | nsf | 49576 | Soyuz-ST-A/Fregat-M VS24 - Falcon Eye 2 - NET December 1, 2020 (01:33 UTC) | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-02 | nsf | 49576 | SCRUB : Soyuz-ST-A/Fregat-M VS24 - Falcon Eye 2 - December 1, 2020 (01:33 UTC) | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-02 | nsf | 49576 | Soyuz-ST-A/Fregat-M VS24 - Falcon Eye 2 - December 2, 2020 (01:33 UTC) | FalconEye 2 ; FalconEye 2 ; FalconEye 2 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : NET October 30, 2020 | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : November 15, 2020 | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : KSC LC-39A : November 22, 2020 | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : KSC LC-39A : NET late November 2020 | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : KSC LC-39A : NET late November, 2020 | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : KSC LC-39A : NET December, 2020 | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : KSC LC-39A : NET Dec. 2, 2020 (17:50 UTC) | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : KSC LC-39A : Dec 5, 2020 (16:39 UTC) | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : KSC LC-39A : Dec 5, 2020 (16:40 UTC) | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : KSC LC-39A : Dec 5, 2020 (16:39 UTC) | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-06 | nsf | 51769 | SpaceX F9 / Dragon 2 : CRS2 SpX-21 : KSC LC-39A : Dec 6, 2020 (16:17 UTC) | Dragon CRS-21 ; Dragon C208 ; Dragon CRS-21 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - June 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - August 26, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - August 26, 2020 (06:16 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - August 27, 2020 (06:16 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - August 27, 2020 (06:12 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | SCRUB : Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - August 27, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - August 28, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - Aug 29, 2020 (06:04 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | SCRUB: Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - Aug 29, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - NET September 5, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - September TBA, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - NET September 18, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - NET September 26, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - September 26, 2020 (04:01 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - September 26, 2020 (04:14 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - September 27, 2020 (16:10 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - September 2, 2020 (0406 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - September 27, 2020 (04:10 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - September 28, 2020 (0406 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - September 28, 2020 (04:06 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - NET Sep 29, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - Sep 30, 2020 03:58 UTC | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - Oct 1, 2020 03:54 UTC | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - Sep. 30/Oct 1, 2020 03:54 UTC | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - Oct 1, 2020 03:54 UTC | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - Sep. 30/Oct 1, 2020 03:54 UTC | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | SCRUB : Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - Oct 1, 2020 (03:54 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - TBD 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - NET Oct 15/16, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - NET Oct 23/24, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - Oct 23/Oct 24, 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - NET Oct 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - November 2020? | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - likely November 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - November 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - November? 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - NET December 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - NET 10 December 2020 | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - December 10, 2020 (22:50 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - December 10, 2020 (23:15 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - December 10/11, 2020 (01:00 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-11 | nsf | 48305 | Delta IV-Heavy - NROL-44 - Canaveral SLC-37B - December 10/11, 2020 (01:09 UTC) | USA 311 ; ORION 10? ; USA 311 |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - NET Q2 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - NET December 2019 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - H1 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - NET Q2 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - Q3 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - November 3, 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - November 24, 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - November 28, 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - November 28, 2020 (05:22 UTC) | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - NET December 4, 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - NLT December 11, 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - December ??, 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - NET December 14, 2020 | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - December 14, 2020 (0550 UTC) | IPM ; 5A4PP? ; GVM |
| 2020-12-14 | nsf | 49259 | Angara-A5/Briz-M - dummy payload - Plesetsk - December 14, 2020 (05:50 UTC) | IPM ; 5A4PP? ; GVM |
| 2020-12-19 | nsf | 51425 | Virgin Orbit LauncherOne : Orbital Test Flight 2: NET 2020 | USA 312/USA 313 ; NROL-108 ; USA 312 ; USA 313 |
| 2020-12-19 | nsf | 51425 | Virgin Orbit LauncherOne : Orbital Test Flight 2 : NET Dec 18 2020 (1700 UTC) | USA 312/USA 313 ; NROL-108 ; USA 312 ; USA 313 |
| 2020-12-19 | nsf | 51425 | Virgin Orbit LauncherOne : Orbital Test Flight 2 : NET Dec 19 2020 (1700 UTC) | USA 312/USA 313 ; NROL-108 ; USA 312 ; USA 313 |
| 2020-12-19 | nsf | 51425 | Virgin Orbit LauncherOne : Orbital Test Flight 2 : NET Dec 19 2020 (18:00 UTC) | USA 312/USA 313 ; NROL-108 ; USA 312 ; USA 313 |
| 2020-12-19 | nsf | 51425 | Virgin Orbit LauncherOne : Orbital Test Flight 2 : NET January 2021 | USA 312/USA 313 ; NROL-108 ; USA 312 ; USA 313 |
| 2021-01-20 | nsf | 52607 | Electron - Flight 18 - LC1 - early 2021 | Another One Leaves.. ; BIU GMS-T ; GMS-T |
| 2021-01-24 | nsf | 50075 | SpaceX F9 : SpaceX SSO-1 Rideshare : December 2020 | Transporter-1 ; Transporter-1 ; Starlink 2199 ; Starlink 2200 ; Starlink 2201 ; Starlink 2 |
| 2021-01-24 | nsf | 50075 | SpaceX F9 : SpaceX SSO-1 Rideshare : NET December 2020 | Transporter-1 ; Transporter-1 ; Starlink 2199 ; Starlink 2200 ; Starlink 2201 ; Starlink 2 |
| 2021-01-24 | nsf | 50075 | SpaceX F9 : SpaceX SSO-1 Rideshare : NET December 2020 | Transporter-1 ; Transporter-1 ; Starlink 2199 ; Starlink 2200 ; Starlink 2201 ; Starlink 2 |
| 2021-02-28 | nsf | 50228 | PSLV - Amazônia-1 - September 2020 | Amazonia-1 ; PSLV Rideshare 18 ; Amazonia-1 ; NanoConnect-2/SAI-1 ; Sindhu Netra ; SpaceBE |
| 2021-02-28 | nsf | 50228 | PSLV C5X - Amazônia-1 - September 2020 (?) | Amazonia-1 ; PSLV Rideshare 18 ; Amazonia-1 ; NanoConnect-2/SAI-1 ; Sindhu Netra ; SpaceBE |
| 2021-02-28 | nsf | 50228 | PSLV C5X - Amazônia-1 - February 2021 | Amazonia-1 ; PSLV Rideshare 18 ; Amazonia-1 ; NanoConnect-2/SAI-1 ; Sindhu Netra ; SpaceBE |
| 2021-02-28 | nsf | 50228 | PSLV-DL C51 - Amazônia-1 - February 2021 | Amazonia-1 ; PSLV Rideshare 18 ; Amazonia-1 ; NanoConnect-2/SAI-1 ; Sindhu Netra ; SpaceBE |
| 2021-02-28 | nsf | 50228 | PSLV-DL C51 - Amazônia-1 & 3 others - Early March 2021 | Amazonia-1 ; PSLV Rideshare 18 ; Amazonia-1 ; NanoConnect-2/SAI-1 ; Sindhu Netra ; SpaceBE |
| 2021-02-28 | nsf | 50228 | PSLV-DL C51 - Amazônia-1 & 3 others - February 22, 2021 | Amazonia-1 ; PSLV Rideshare 18 ; Amazonia-1 ; NanoConnect-2/SAI-1 ; Sindhu Netra ; SpaceBE |
| 2021-02-28 | nsf | 50228 | PSLV-DL C51 - Amazônia-1 & 18 others - 28 February 2021 (04:54 UTC) | Amazonia-1 ; PSLV Rideshare 18 ; Amazonia-1 ; NanoConnect-2/SAI-1 ; Sindhu Netra ; SpaceBE |
| 2021-02-28 | nsf | 50228 | PSLV-DL C51 - Amazônia-1 & 18 others - FLP - 28 February 2021 (04:54 UTC) | Amazonia-1 ; PSLV Rideshare 18 ; Amazonia-1 ; NanoConnect-2/SAI-1 ; Sindhu Netra ; SpaceBE |
| 2021-03-11 | nsf | 52876 | XJY-6-02 - CZ-7A (Y2) - Wenchang - NET March 2021 | Shiyan 9 ; Shiyan 9 ; Shiyan 9 |
| 2021-03-11 | nsf | 52876 | XJY-6-02 - CZ-7A (Y2) - Wenchang - March 2021 | Shiyan 9 ; Shiyan 9 ; Shiyan 9 |
| 2021-03-11 | nsf | 52876 | XJY-6-02 - CZ-7A (Y2) - Wenchang - March 11/13, 2021 | Shiyan 9 ; Shiyan 9 ; Shiyan 9 |
| 2021-03-11 | nsf | 52876 | XJY-6-02 - CZ-7A (Y2) - Wenchang - March 12, 2021 | Shiyan 9 ; Shiyan 9 ; Shiyan 9 |
| 2021-03-11 | nsf | 52876 | XJY-6-02 - CZ-7A (Y2) - Wenchang - March 11, 2021 | Shiyan 9 ; Shiyan 9 ; Shiyan 9 |
| 2021-03-11 | nsf | 52876 | XJY-6-02 - CZ-7A (Y2) - Wenchang - March 11, 2021 (~17:50 UTC?) | Shiyan 9 ; Shiyan 9 ; Shiyan 9 |
| 2021-03-22 | nsf | 50971 | Soyuz-2.1a/Fregat - Rideshare - Baikonur 31/6 - 20 March 2021 (06:07 UTC) | CAS500-1 ; Soyuz Rideshare 9 ; CAS500-1 ; GRUS-1C ; GRUS-1B ; GRUS-1E ; Suisen ; SAMSON 1 |
| 2021-03-22 | nsf | 50971 | Soyuz-2.1a/Fregat - Rideshare - Baikonur 31/6 - 20 March 2021 (06:07 UTC) | CAS500-1 ; Soyuz Rideshare 9 ; CAS500-1 ; GRUS-1C ; GRUS-1B ; GRUS-1E ; Suisen ; SAMSON 1 |
| 2021-03-22 | nsf | 50971 | SCRUB: Soyuz-2.1a/Fregat - Rideshare - Baikonur 31/6 - 20 March 2021 (06:07 UTC) | CAS500-1 ; Soyuz Rideshare 9 ; CAS500-1 ; GRUS-1C ; GRUS-1B ; GRUS-1E ; Suisen ; SAMSON 1 |
| 2021-03-22 | nsf | 50971 | Soyuz-2.1a/Fregat - Rideshare - Baikonur 31/6 - 22 March 2021 (05:15 UTC) | CAS500-1 ; Soyuz Rideshare 9 ; CAS500-1 ; GRUS-1C ; GRUS-1B ; GRUS-1E ; Suisen ; SAMSON 1 |
| 2021-03-22 | nsf | 50971 | Soyuz-2.1a/Fregat - Rideshare - Baikonur 31/6 - 22 March 2021 (06:07 UTC) | CAS500-1 ; Soyuz Rideshare 9 ; CAS500-1 ; GRUS-1C ; GRUS-1B ; GRUS-1E ; Suisen ; SAMSON 1 |
| 2021-04-26 | nsf | 49912 | Delta IV-H - NROL-82 - Vandenberg SLC-6 - Q4 2020 | USA 314 ; Improved CRYSTAL? ; USA 314 |
| 2021-04-26 | nsf | 49912 | Delta IV-H - NROL-82 - Vandenberg SLC-6 - December 2020 | USA 314 ; Improved CRYSTAL? ; USA 314 |
| 2021-04-26 | nsf | 49912 | Delta IV-H - NROL-82 - Vandenberg SLC-6 - December? 2020 | USA 314 ; Improved CRYSTAL? ; USA 314 |
| 2021-04-26 | nsf | 49912 | Delta IV-H - NROL-82 - Vandenberg SLC-6 - TBD 2021 | USA 314 ; Improved CRYSTAL? ; USA 314 |
| 2021-04-26 | nsf | 49912 | Delta IV-H - NROL-82 - Vandenberg SLC-6 - Q2 2021 | USA 314 ; Improved CRYSTAL? ; USA 314 |
| 2021-04-26 | nsf | 49912 | Delta IV-H - NROL-82 - Vandenberg SLC-6 - end of April 2021 | USA 314 ; Improved CRYSTAL? ; USA 314 |
| 2021-04-26 | nsf | 49912 | Delta IV-H - NROL-82 - Vandenberg SLC-6 - NET 26 April 2021 | USA 314 ; Improved CRYSTAL? ; USA 314 |
| 2021-04-26 | nsf | 49912 | Delta IV-H - NROL-82 - Vandenberg SLC-6 - NET 26 April 2021 (19:39 UTC) | USA 314 ; Improved CRYSTAL? ; USA 314 |
| 2021-04-26 | nsf | 49912 | Delta IV-H - NROL-82 - Vandenberg SLC-6 - 26 April 2021 (20:46 UTC) | USA 314 ; Improved CRYSTAL? ; USA 314 |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 (?) et al. - January/Q1 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | SUPERSEDED? : Vega C or 2x Vega (?) - Pléiades Neo 1 & 2 - early 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Pléiades Neo 1 & 2 - early 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 (?) et al. - early February 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 & rideshares - early February 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 & rideshares - February 3, 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 & rideshares - February 3 (?), 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 & rideshares - NLT end of Q1 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 & rideshares - late March 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 & rideshares - April 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 & rideshares - 16 April 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 & rideshares - 22 April 2021 | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 50924 | Vega VV18 - Pléiades Neo 1 & rideshares - 20 April 2021 (01:50 UTC) | Pleiades Neo 3 ; Pleiades-Neo 3 ; Pleiades Neo 3 ; Lemur-2-Amanda-Svante ; AII-Bravo ; ELO |
| 2021-04-29 | nsf | 40613 | TianHe-1 (TH-1) Core Module - CZ-5B - WSLC - 2018 | Tianhe ; Tianhe ; Tianhe |
| 2021-04-29 | nsf | 40613 | TianHe-1 (TH-1) Core Module - CZ-5B - WSLC - 2020 | Tianhe ; Tianhe ; Tianhe |
| 2021-04-29 | nsf | 40613 | Tianhe-1 Core Module - CZ-5B - WSLC - 1st half 2021 | Tianhe ; Tianhe ; Tianhe |
| 2021-04-29 | nsf | 40613 | Tianhe-1 Core Module - CZ-5B - WSLC - April 2021 | Tianhe ; Tianhe ; Tianhe |
| 2021-04-29 | nsf | 40613 | Tianhe-1 Core Module - CZ-5B - WSLC - March or April 2021 | Tianhe ; Tianhe ; Tianhe |
| 2021-04-29 | nsf | 40613 | Tianhe-1 Core Module - CZ-5B - WSLC - April 2021 | Tianhe ; Tianhe ; Tianhe |
| 2021-04-29 | nsf | 40613 | Tianhe-1 Core Module - CZ-5B - WSLC - April 29, 2021 | Tianhe ; Tianhe ; Tianhe |
| 2021-04-29 | nsf | 40613 | Tianhe-1 Core Module - CZ-5B - WSLC - April 29, 2021 (~03:18 UTC) | Tianhe ; Tianhe ; Tianhe |
| 2021-04-29 | nsf | 40613 | Tianhe-1 Core Module - CZ-5B - WSLC - April 29, 2021 (~03:22 UTC) | Tianhe ; Tianhe ; Tianhe |
| 2021-04-29 | nsf | 40613 | Tianhe-1 Core Module - CZ-5B - WSLC - April 29, 2021 (03:22 UTC) | Tianhe ; Tianhe ; Tianhe |
| 2021-05-15 | nsf | 53535 | Electron - Fl 20 - NET May 2021 | Running out of Toes ; Global-8/Global-9 |
| 2021-05-15 | nsf | 53535 | Electron - Fl 20 - LC-1 - NET May 2021 | Running out of Toes ; Global-8/Global-9 |
| 2021-06-11 | nsf | 52004 | Origin Space - NEO-1 asteroid prospector mission | Beijing 3-01 ; Beijing-3 ; Tianjian ; Yangwang 1 ; Haisi-2 ; Beijing-3 |
| 2021-07-09 | nsf | 54217 | Ningxia-1 Group 02 (x5) ? - CZ-6 - Taiyuan - 9 July 2021 (~12:00 UTC) | Zhongzi xinguo 02 zu ; Zhongzi 02 ; Zhongzi 02 zu 01 xing ; Zhongzi 02 zu 02 xing ; Zhongz |
| 2021-07-29 | nsf | 50788 | Electron : (Flight 21) STP-27RM : LC-1 : NET July 29, 2021 | It's a Little Chile UpH. ; Monolith ; Monolith |
| 2021-08-21 | nsf | 54172 | ABORT: Soyuz-2.1b/Fregat - OneWeb F9 (x34) - Baikonur - TBD August 2021 | OneWeb L9 ; OneWeb L9 ; OneWeb SL0285 ; OneWeb SL0286 ; OneWeb SL0287 ; OneWeb SL0288 ; On |
| 2021-08-24 | nsf | 54523 | HWR? (x2) - CZ-2C - Jiuquan - 17 August 2021 | RSW ; RSW ; Ronghe Shiyan Weixing 1 ; Test satellite ; Ronghe Shiyan Weixing 2 |
| 2021-08-24 | nsf | 54523 | HWR? (x2) - CZ-2C - Jiuquan - 20 August 2021 | RSW ; RSW ; Ronghe Shiyan Weixing 1 ; Test satellite ; Ronghe Shiyan Weixing 2 |
| 2021-08-24 | nsf | 54523 | HWR? (x2) - CZ-2C - Jiuquan - 21 August 2021 | RSW ; RSW ; Ronghe Shiyan Weixing 1 ; Test satellite ; Ronghe Shiyan Weixing 2 |
| 2021-08-24 | nsf | 54523 | HWR? (x2) - CZ-2C - Jiuquan - August 24 (?), 2021 | RSW ; RSW ; Ronghe Shiyan Weixing 1 ; Test satellite ; Ronghe Shiyan Weixing 2 |
| 2021-08-24 | nsf | 54523 | HWR? (x2) - CZ-2C/YZ-1S - Jiuquan - 24 August 2021 (~11:30 UTC) | RSW ; RSW ; Ronghe Shiyan Weixing 1 ; Test satellite ; Ronghe Shiyan Weixing 2 |
| 2021-08-29 | nsf | 52283 | SpaceX F9/Dragon 2 : CRS2 SpX-23 : August 28, 2021 (07:37 UTC) | Dragon CRS-23 ; Dragon C208.2 ; Dragon CRS-23 ; Binar-1 ; Maya-3 ; Maya-4 ; CUAVA-1 ; CAPS |
| 2021-08-29 | nsf | 52283 | SpaceX F9/Dragon 2 : CRS2 SpX-23 : August 29, 2021 (07:14 UTC) | Dragon CRS-23 ; Dragon C208.2 ; Dragon CRS-23 ; Binar-1 ; Maya-3 ; Maya-4 ; CUAVA-1 ; CAPS |
| 2021-09-09 | nsf | 54382 | Soyuz-2.1v - EMKA #2 - Plesetsk - NET July 24, 2021 (~20:00 UTC) | Kosmos-2551 ; EO-MKA No. 1? ; Kosmos-2551 |
| 2021-09-09 | nsf | 54382 | Soyuz-2.1v - Razbeg (?) - Plesetsk - July 25, 2021 (~20:00 UTC) | Kosmos-2551 ; EO-MKA No. 1? ; Kosmos-2551 |
| 2021-09-09 | nsf | 54382 | Soyuz-2.1v - Razbeg#1 (?) - Plesetsk - July 25, 2021 (~20:00 UTC) | Kosmos-2551 ; EO-MKA No. 1? ; Kosmos-2551 |
| 2021-09-09 | nsf | 54382 | Soyuz-2.1v - Razbeg#1 (?) - Plesetsk - 2021-Q3 | Kosmos-2551 ; EO-MKA No. 1? ; Kosmos-2551 |
| 2021-09-09 | nsf | 54382 | Soyuz-2.1v - Razbeg #1 (?) - Plesetsk - Q3 2021 | Kosmos-2551 ; EO-MKA No. 1? ; Kosmos-2551 |
| 2021-09-09 | nsf | 54382 | Soyuz-2.1v - Razbeg #1 (?) - Plesetsk 43/4 - 9 September 2021 (~20:00 UTC) | Kosmos-2551 ; EO-MKA No. 1? ; Kosmos-2551 |
| 2021-10-14 | nsf | 54886 | SSS-2A - CZ-2D - Taiyuan - NET October 2021 | CHASE ; CHASE ; Tianyuan-1 ; Xihe ; Tianshu-1 ; JTSY ; HEAD-2E ; Jin Zijing Weixing 2 |
| 2021-10-14 | nsf | 54886 | SSS-2A & others- CZ-2D - Taiyuan - NET October 2021 | CHASE ; CHASE ; Tianyuan-1 ; Xihe ; Tianshu-1 ; JTSY ; HEAD-2E ; Jin Zijing Weixing 2 |
| 2021-10-14 | nsf | 54886 | SSS-2A & others - CZ-2D - Taiyuan - NET October 2021 | CHASE ; CHASE ; Tianyuan-1 ; Xihe ; Tianshu-1 ; JTSY ; HEAD-2E ; Jin Zijing Weixing 2 |
| 2021-10-14 | nsf | 54886 | (TBD) & SSS-2A - CZ-2D - Taiyuan - October 14, 2021 (~10:50 UTC) | CHASE ; CHASE ; Tianyuan-1 ; Xihe ; Tianshu-1 ; JTSY ; HEAD-2E ; Jin Zijing Weixing 2 |
| 2021-10-15 | nsf | 43086 | SShenzhou-13 - CZ-2F - JSLC - 2021 | Shenzhou 13 ; Shenzhou 13 ; Shenzhou 13 |
| 2021-10-24 | nsf | 54123 | HOLD: Ariane 5 VA255 - SES-17 & Syracuse-4A - October 24, 2021 | SES-17/Syracuse 4A ; SES-17/Syracuse 4A ; SES-17 ; Syracuse 4A |
| 2021-11-05 | nsf | 55133 | Unk SC -- Taiyuan -- Unk LV -- 5 Nov 2021, 02:12 UTC | Guangmu (CASEarth) ; SDGSAT-1 ; SDGSAT-1 |
| 2021-11-05 | nsf | 55133 | Unk SC -- Taiyuan -- Unk LV -- Nov 5, 2021 (~02:12 UTC) | Guangmu (CASEarth) ; SDGSAT-1 ; SDGSAT-1 |
| 2021-11-05 | nsf | 55133 | Unk SC -- Taiyuan -- Unk LV -- Nov 5, 2021 (~02:19 UTC) | Guangmu (CASEarth) ; SDGSAT-1 ; SDGSAT-1 |
| 2021-12-09 | nsf | 54974 | Black Sky - Electron (flight 23) - LC-1 A Data with Destiny NET Nov 27 2021 | Data With Destiny ; Global-16/Global-17 ; Global-17 ; Global-16 |
| 2021-12-09 | nsf | 54974 | Black Sky - Electron (flight 23) - LC-1 A Data with Destiny December 2021 | Data With Destiny ; Global-16/Global-17 ; Global-17 ; Global-16 |
| 2021-12-09 | nsf | 54974 | Electron (flight 23) - Black Sky - LC-1 - December 7, 2021 (00:40 UTC) | Data With Destiny ; Global-16/Global-17 ; Global-17 ; Global-16 |
| 2021-12-09 | nsf | 54974 | Electron (flight 23) - Black Sky - LC-1 - December 8, 2021 (23:45 UTC) | Data With Destiny ; Global-16/Global-17 ; Global-17 ; Global-16 |
| 2021-12-09 | nsf | 54974 | Electron (flight 23) - Black Sky - LC-1 - December 9, 2021 (00:02 UTC) | Data With Destiny ; Global-16/Global-17 ; Global-17 ; Global-16 |
| 2021-12-13 | nsf | 55327 | Tiānhuì-3 - CZ-3B - Xīchāng - December 13, 2021 | Tian Lian 2-02 ; TL2-02 ; Tian Lian 2-02 |
| 2021-12-19 | nsf | 44189 | SpaceX Falcon 9 : Türksat 5B : Q2-2021 | Turksat 5B ; Turksat 5B ; Turksat 5B |
| 2021-12-19 | nsf | 44189 | SpaceX Falcon 9 : Türksat 5B : June 2021 | Turksat 5B ; Turksat 5B ; Turksat 5B |
| 2021-12-19 | nsf | 44189 | SpaceX Falcon 9 : Türksat 5B : Q4 2021 | Turksat 5B ; Turksat 5B ; Turksat 5B |
| 2021-12-19 | nsf | 44189 | SpaceX Falcon 9 : Türksat 5B : late 2021 | Turksat 5B ; Turksat 5B ; Turksat 5B |
| 2021-12-19 | nsf | 44189 | SpaceX Falcon 9 : Türksat 5B : end of 2021 | Turksat 5B ; Turksat 5B ; Turksat 5B |
| 2021-12-19 | nsf | 44189 | SpaceX Falcon 9 : Türksat 5B : CCSFS SLC-40 : December 2021 | Turksat 5B ; Turksat 5B ; Turksat 5B |
| 2021-12-19 | nsf | 44189 | SpaceX Falcon 9 : Türksat 5B : CCSFS SLC-40 : 18/19 December 2021 | Turksat 5B ; Turksat 5B ; Turksat 5B |
| 2021-12-19 | nsf | 44189 | SpaceX Falcon 9 : Türksat 5B : CCSFS SLC-40 : 18/19 December 2021 (03:58 UTC) | Turksat 5B ; Turksat 5B ; Turksat 5B |
| 2021-12-21 | nsf | 52370 | SpaceX F9 / Dragon 2 : CRS2 SpX-24 : KSC LC-39A : November 2021 | Dragon CRS-24 ; Dragon C209.2 ; Dragon CRS-24 ; GASPACS ; FEES-2 ; TARGIT ; PATCOOL ; DAIL |
| 2021-12-21 | nsf | 52370 | SpaceX F9 / Dragon 2 : CRS2 SpX-24 : KSC LC-39A : 15 November 2021 | Dragon CRS-24 ; Dragon C209.2 ; Dragon CRS-24 ; GASPACS ; FEES-2 ; TARGIT ; PATCOOL ; DAIL |
| 2021-12-21 | nsf | 52370 | SpaceX F9 / Dragon 2 : CRS2 SpX-24 : Florida : 02 December 2021 | Dragon CRS-24 ; Dragon C209.2 ; Dragon CRS-24 ; GASPACS ; FEES-2 ; TARGIT ; PATCOOL ; DAIL |
| 2021-12-21 | nsf | 52370 | SpaceX F9 / Dragon 2 : CRS2 SpX-24 : Florida : 04 December 2021 | Dragon CRS-24 ; Dragon C209.2 ; Dragon CRS-24 ; GASPACS ; FEES-2 ; TARGIT ; PATCOOL ; DAIL |
| 2021-12-21 | nsf | 52370 | SpaceX F9 / Dragon 2 : CRS2 SpX-24 : Florida : second half of December 2021 | Dragon CRS-24 ; Dragon C209.2 ; Dragon CRS-24 ; GASPACS ; FEES-2 ; TARGIT ; PATCOOL ; DAIL |
| 2021-12-21 | nsf | 52370 | SpaceX F9 / Dragon 2 : CRS2 SpX-24 : KSC LC-39A : second half of December 2021 | Dragon CRS-24 ; Dragon C209.2 ; Dragon CRS-24 ; GASPACS ; FEES-2 ; TARGIT ; PATCOOL ; DAIL |
| 2021-12-21 | nsf | 52370 | SpaceX F9 / Dragon 2 : CRS2 SpX-24 : KSC LC-39A : 21 December 2021 | Dragon CRS-24 ; Dragon C209.2 ; Dragon CRS-24 ; GASPACS ; FEES-2 ; TARGIT ; PATCOOL ; DAIL |
| 2021-12-21 | nsf | 52370 | SpaceX F9 / Dragon 2 : CRS2 SpX-24 : KSC LC-39A : 21 December 2021 (10:06 UTC) | Dragon CRS-24 ; Dragon C209.2 ; Dragon CRS-24 ; GASPACS ; FEES-2 ; TARGIT ; PATCOOL ; DAIL |
| 2021-12-23 | nsf | 54931 | HOTS (High Orbit Test Satellite) - CZ-7A - WSLC - 23 Nov, 2021 | SY-12 01/02 ; Shiyan 12 01/02 ; Shiyan 12-01 ; Shiyan 12-02 |
| 2021-12-23 | nsf | 54931 | HOTS (High Orbit Test Satellite) - CZ-7A - WSLC - 24 Dec, 2021 | SY-12 01/02 ; Shiyan 12 01/02 ; Shiyan 12-01 ; Shiyan 12-02 |
| 2021-12-23 | nsf | 54931 | HOTS (High Orbit Test Satellite) - CZ-7A - WSLC - 22 December 2021 | SY-12 01/02 ; Shiyan 12 01/02 ; Shiyan 12-01 ; Shiyan 12-02 |
| 2021-12-23 | nsf | 54931 | HOTS (High Orbit Test Satellite) - CZ-7A - WSLC - 23 December 2021 (10:30 UTC?) | SY-12 01/02 ; Shiyan 12 01/02 ; Shiyan 12-01 ; Shiyan 12-02 |
| 2021-12-23 | nsf | 54931 | HOTS (High Orbit Test Satellite) - CZ-7A - WSLC - 2X December 2021 (10:30 UTC?) | SY-12 01/02 ; Shiyan 12 01/02 ; Shiyan 12-01 ; Shiyan 12-02 |
| 2021-12-23 | nsf | 54931 | HOTS (High Orbit Test Satellite) - CZ-7A - WSLC - 23 Dec 2021 (10:10 UTC) | SY-12 01/02 ; Shiyan 12 01/02 ; Shiyan 12-01 ; Shiyan 12-02 |
| 2021-12-23 | nsf | 54931 | HOTS (High Orbit Test Satellite) - CZ-7A - WSLC - 23 Dec 2021 (~10:10 UTC) | SY-12 01/02 ; Shiyan 12 01/02 ; Shiyan 12-01 ; Shiyan 12-02 |
| 2021-12-25 | nsf | 49417 | Ariane 5 VA256 - James Webb Space Telescope - NET 22 December 2021 | JWST ; JWST ; JWST |
| 2021-12-25 | nsf | 49417 | Ariane 5 VA256 - James Webb Space Telescope - 22 December 2021 (12:20 UTC) | JWST ; JWST ; JWST |
| 2021-12-25 | nsf | 49417 | Ariane 5 VA256 - James Webb Space Telescope - NET 24 December 2021 (12:20 UTC) | JWST ; JWST ; JWST |
| 2021-12-25 | nsf | 49417 | Ariane 5 VA256 - James Webb Space Telescope - 22 December 2021 (12:20 UTC) | JWST ; JWST ; JWST |
| 2021-12-25 | nsf | 49417 | Ariane 5 VA256 - James Webb Space Telescope - NET 24 December 2021 (12:20 UTC) | JWST ; JWST ; JWST |
| 2021-12-25 | nsf | 49417 | Ariane 5 VA256 - James Webb Space Telescope - NET 25 December 2021 (12:20 UTC) | JWST ; JWST ; JWST |
| 2021-12-27 | nsf | 47428 | Angara-A5/Persey - payload TBD - Plesetsk - 202? | IPN ; IPN ; GMM PN |
| 2021-12-27 | nsf | 47428 | Angara-A5/Persey - dummy payload - Plesetsk - NET 9 December 2021 | IPN ; IPN ; GMM PN |
| 2021-12-27 | nsf | 47428 | Angara-A5/Persey - dummy payload - Plesetsk - NET late December 2021 | IPN ; IPN ; GMM PN |
| 2021-12-27 | nsf | 47428 | Angara-A5/Persey - dummy payload - Plesetsk - 20 December 2021? | IPN ; IPN ; GMM PN |
| 2021-12-27 | nsf | 47428 | Angara-A5/Persey - dummy payload - Plesetsk - 23 December 2021 (15:00 UTC) | IPN ; IPN ; GMM PN |
| 2021-12-27 | nsf | 47428 | Angara-A5/Persey - dummy payload - Plesetsk - December 24, 2021 (15:00 UTC) | IPN ; IPN ; GMM PN |
| 2021-12-27 | nsf | 47428 | Angara-A5/Persey - IPN-1 - Plesetsk - 24 December 2021 (15:00 UTC) | IPN ; IPN ; GMM PN |
| 2021-12-27 | nsf | 47428 | Scrubbed: Angara-A5/Persey - IPN-1 - Plesetsk - 24 December 2021 (15:00 UTC) | IPN ; IPN ; GMM PN |
| 2021-12-27 | nsf | 47428 | Angara-A5/Persey - IPN-1 - Plesetsk - 25 December 2021 (~15:00 UTC) | IPN ; IPN ; GMM PN |
| 2021-12-27 | nsf | 47428 | Angara-A5/Persey - IPN-1 - Plesetsk - TBD December 2021 (~15:00 UTC) | IPN ; IPN ; GMM PN |
| 2021-12-27 | nsf | 47428 | Angara-A5/Persey - IPN-1 - Plesetsk - 27 December 2021 (19:00 UTC) | IPN ; IPN ; GMM PN |
| 2021-12-29 | nsf | 55454 | Unk SC -- Jiuquan -- CZ-4B (?) -- 2021 Dec 29, 11:05 UTC | Tianhui-4 ; Tianhui-4 ; Tianhui-4 01 ; Tianhui-4 02 |
| 2021-12-29 | nsf | 55454 | Unk SC -- Jiuquan -- CZ-4B (?) -- 2021 Dec 29, ~11:12 UTC | Tianhui-4 ; Tianhui-4 ; Tianhui-4 01 ; Tianhui-4 02 |
| 2021-12-29 | nsf | 55454 | Unk SC -- Jiuquan -- CZ-2D (?) -- 2021 Dec 29, ~11:12 UTC | Tianhui-4 ; Tianhui-4 ; Tianhui-4 01 ; Tianhui-4 02 |
| 2021-12-29 | nsf | 55454 | Unk SC - CZ-2D (?) - Jiuquan - 29 December 2021 (~11:12 UTC) | Tianhui-4 ; Tianhui-4 ; Tianhui-4 01 ; Tianhui-4 02 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : Florida : NET Nov. 2021 | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : Florida : NET November 2021 | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : Florida : NET Nov. 2021 | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : Florida : December 2021 | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : Florida : NET December 14, 2021 | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : December 2021 | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : December 2021? | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : Florida : early 2022 | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : Florida : January 2022 | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 24 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 27 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 28 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 30 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 29 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 28 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 29 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 30 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 31 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 28 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-01-31 | nsf | 54913 | SpaceX F9 : CSG-2 : CCSFS SLC-40 : 31 January 2022 (23:11 UTC) | COSMO-Skymed SG FM2 ; COSMO-Skymed SG FM2 ; CSG FM2 |
| 2022-02-02 | nsf | 47476 | SpaceX Falcon 9 : NROL-87 : SLC-4E Vandenberg : NET 2021 | USA 326 ; CRYSTAL Block 5? ; USA 326 |
| 2022-02-02 | nsf | 47476 | SpaceX Falcon 9 : NROL-87 : SLC-4E Vandenberg : February 2022 | USA 326 ; CRYSTAL Block 5? ; USA 326 |
| 2022-02-02 | nsf | 47476 | SpaceX Falcon 9 : NROL-87 : SLC-4E Vandenberg : 2 February 2022 | USA 326 ; CRYSTAL Block 5? ; USA 326 |
| 2022-02-02 | nsf | 47476 | SpaceX Falcon 9 : NROL-87 : SLC-4E Vandenberg : 2 February 2022 (20:18 UTC) | USA 326 ; CRYSTAL Block 5? ; USA 326 |
| 2022-02-02 | nsf | 47476 | SpaceX Falcon 9 : NROL-87 : SLC-4E Vandenberg : 2 February 2022 (20:27 UTC) | USA 326 ; CRYSTAL Block 5? ; USA 326 |
| 2022-02-05 | nsf | 46672 | Soyuz-2-1a/Fregat-M - Neitron #1  Plesetsk 43/4 - NET October 2019 | Kosmos-2553 ; Neitron 1 ; Kosmos-2553 |
| 2022-02-05 | nsf | 46672 | Soyuz-2-1a/Fregat-M - Neitron #1  Plesetsk 43/? - NET October 2019 | Kosmos-2553 ; Neitron 1 ; Kosmos-2553 |
| 2022-02-05 | nsf | 46672 | Soyuz-2-1a/Fregat-M - Neitron #1  Plesetsk 43/? - NET December 2019? | Kosmos-2553 ; Neitron 1 ; Kosmos-2553 |
| 2022-02-05 | nsf | 46672 | Soyuz-2-1a/Fregat-M - Neitron #1  Plesetsk 43/? - 2020 | Kosmos-2553 ; Neitron 1 ; Kosmos-2553 |
| 2022-02-05 | nsf | 46672 | Soyuz-2-1a/Fregat - Neitron #1  Plesetsk 43/X - 2021? | Kosmos-2553 ; Neitron 1 ; Kosmos-2553 |
| 2022-02-05 | nsf | 46672 | Soyuz-2.1a/Fregat - Neitron #1  Plesetsk 43/X - 2021? | Kosmos-2553 ; Neitron 1 ; Kosmos-2553 |
| 2022-02-05 | nsf | 46672 | Soyuz-2.1a/Fregat - Neitron #1 - Plesetsk 43/X - 3 February 2022 (07:00 UTC) | Kosmos-2553 ; Neitron 1 ; Kosmos-2553 |
| 2022-02-05 | nsf | 46672 | Soyuz-2.1a/Fregat - Neitron #1 - Plesetsk 43/X - 5 February 2022 (07:00 UTC) | Kosmos-2553 ; Neitron 1 ; Kosmos-2553 |
| 2022-02-10 | nsf | 55588 | Astra - LV0008 - NASA VCLS Demo-2 - CCSFS SLC-46 - Jan 23 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2 - CCSFS SLC-46 - Jan TBD 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2 - CCSFS SLC-46 - Jan 19 ?? 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2 - CCSFS SLC-46 - Jan 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2 - CCSFS SLC-46 - Feb 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2 - CCSFS SLC-46 - Feb 5 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2 - CCSFS SLC-46 - Feb 5 2022 19:10 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2 - CCSFS SLC-46 - Feb 5 2022 20:30 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2 - CCSFS SLC-46 - Feb 6 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2 - CCSFS SLC-46 - Feb 7 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2A - CCSFS SLC-46 - Feb 7 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2A - CCSFS SLC-46 - Feb 7 2022 TBD UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2A - CCSFS SLC-46 - Feb T 2022 18:0 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2A - CCSFS SLC-46 - Feb TBD 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2A - CCSFS SLC-46 - Feb T 2022 18:0 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2A - CCSFS SLC-46 - Feb 9 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2A - CCSFS SLC-46 - Feb 10 2022 18:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-10 | nsf | 55588 | Astra R3.3 - LV0008 - NASA VCLS Demo-2A - CCSFS SLC-46 - Feb 10 2022 20:00 UTC | Rocket 3.3 ; VCLS Demo 2 |
| 2022-02-26 | nsf | 55675 | L-SAR 01B - CZ-4C - Jiuquan - February 25, 2022 - 23:44 UTC | Ludi Tance 1-01B ; LT1-01B ; Ludi Tance 1-01B |
| 2022-02-28 | nsf | 55781 | Electron F24 - BlackSky - Mahia LC-1 - 27 February, 2022 (20:35 UTC) | The Owl'sNight Continues ; Strix Beta ; StriX-Beta |
| 2022-02-28 | nsf | 55781 | Electron F24 - BlackSky - Mahia LC-1 - 28 February, 2022 | The Owl'sNight Continues ; Strix Beta ; StriX-Beta |
| 2022-03-05 | nsf | 55541 | Yituhao Xingyuan and Xuanming Xingyuan - CZ-2C - Xichang - NET January 2022 | Yinhe 2-01/06 ; Yinhe 2-01/06 ; Yinhe 2-01 ; Yinhe 2-02 ; Yinhe 2-05 ; Yinhe 2-04 ; Yinhe  |
| 2022-03-05 | nsf | 55541 | Yituhao Xingyuan and Xuanming Xingyuan - CZ-2C - Xichang - January 16, 2022 | Yinhe 2-01/06 ; Yinhe 2-01/06 ; Yinhe 2-01 ; Yinhe 2-02 ; Yinhe 2-05 ; Yinhe 2-04 ; Yinhe  |
| 2022-03-05 | nsf | 55541 | Yituhao Xingyuan and Xuanming Xingyuan - CZ-2C - Xichang - NET January, 2022 | Yinhe 2-01/06 ; Yinhe 2-01/06 ; Yinhe 2-01 ; Yinhe 2-02 ; Yinhe 2-05 ; Yinhe 2-04 ; Yinhe  |
| 2022-03-15 | nsf | 55685 | Astra R3.3 - LV0009 - S4 CROSSOVER - PSCA LP-3B - Feb 20 2022 14:30 UTC | Rocket 3.3 ; Spaceflight Astra 1 ; S4 CROSSOVER ; SpaceBEE-121 ; SpaceBEE-114 ; SpaceBEE-1 |
| 2022-03-15 | nsf | 55685 | Astra R3.3 - LV0009 - S4 CROSSOVER - PSCA LP-3B - Feb 28 2022 14:30 UTC | Rocket 3.3 ; Spaceflight Astra 1 ; S4 CROSSOVER ; SpaceBEE-121 ; SpaceBEE-114 ; SpaceBEE-1 |
| 2022-03-15 | nsf | 55685 | Astra R3.3 - LV0009 - S4 CROSSOVER - PSCA LP-3B - TBD 2022 14:30 UTC | Rocket 3.3 ; Spaceflight Astra 1 ; S4 CROSSOVER ; SpaceBEE-121 ; SpaceBEE-114 ; SpaceBEE-1 |
| 2022-03-15 | nsf | 55685 | Astra R3.3 - LV0009 - S4 CROSSOVER - PSCA LP-3B - March 8 2022 16:22 UTC | Rocket 3.3 ; Spaceflight Astra 1 ; S4 CROSSOVER ; SpaceBEE-121 ; SpaceBEE-114 ; SpaceBEE-1 |
| 2022-03-15 | nsf | 55685 | Astra R3.3 - LV0009 - S4 CROSSOVER - PSCA LP-3B - March 13 2022 15:22 UTC | Rocket 3.3 ; Spaceflight Astra 1 ; S4 CROSSOVER ; SpaceBEE-121 ; SpaceBEE-114 ; SpaceBEE-1 |
| 2022-03-15 | nsf | 55685 | Astra R3.3 - LV0009 - S4 CROSSOVER - PSCA LP-3B - March 13 2022 16:22 UTC | Rocket 3.3 ; Spaceflight Astra 1 ; S4 CROSSOVER ; SpaceBEE-121 ; SpaceBEE-114 ; SpaceBEE-1 |
| 2022-03-15 | nsf | 55685 | Astra R3.3 - LV0009 - S4 CROSSOVER - PSCA LP-3B - NET March 14 2022 16:22 UTC | Rocket 3.3 ; Spaceflight Astra 1 ; S4 CROSSOVER ; SpaceBEE-121 ; SpaceBEE-114 ; SpaceBEE-1 |
| 2022-03-15 | nsf | 55685 | Astra R3.3 - LV0009 - S4 CROSSOVER - PSCA LP-3B - NET March 15 2022 16:22 UTC | Rocket 3.3 ; Spaceflight Astra 1 ; S4 CROSSOVER ; SpaceBEE-121 ; SpaceBEE-114 ; SpaceBEE-1 |
| 2022-03-17 | nsf | 56023 | Taijing-1 01/02 - Gushenxing-1 - Jiuquan - 1Q 2022 | YG-34 02 ; Yaogan 34 02 ; Yaogan 34-02 ; Mozi ji yanzheng xitong |
| 2022-04-01 | nsf | 54106 | SpaceX F9 : SpaceX Transporter Rideshare : March 2022 | Transporter-4 ; Transporter-4 ; Spark-1 ; GNOMES-3 ; ENMAP ; Alfa Crux ; ARCSAT ; Lynk Tow |
| 2022-04-29 | nsf | 54797 | Angara-A1.2/AM - MKA-R - Plesetsk - NET 20 December | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-04-29 | nsf | 54797 | Angara-A1.2/AM - MKA-R - Plesetsk - 2022 | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-04-29 | nsf | 54797 | Angara-A1.2/AM - MKA-R - Plesetsk - 19 April 2022 | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-04-29 | nsf | 54797 | Angara-A1.2/AM - MKA-R - Plesetsk - 27 April 2022 | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-04-29 | nsf | 54797 | Angara-A1.2/AM - MKA-R - Plesetsk - 26 April 2022 | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-04-29 | nsf | 54797 | Angara-A1.2/AM - MKA-R - Plesetsk - 26 April 2022 (19:30 UTC) | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-04-29 | nsf | 54797 | Angara-A1.2/AM - MKA-R - Plesetsk - NET May 1, 2022 (19:30 UTC) | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-04-29 | nsf | 54797 | Angara-A1.2/AM - MKA-R - Plesetsk - 28 April 2022 (19:55 UTC) | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-04-29 | nsf | 54797 | Angara-1.2/AM - MKA-R - Plesetsk - 28 April 2022 (19:55 UTC) | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-04-29 | nsf | 54797 | SCRUB : Angara-1.2 - MKA-R - Plesetsk - 28 April 2022 (19:55 UTC) | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-04-29 | nsf | 54797 | Angara-1.2 - MKA-R - Plesetsk - 29 April 2022 (19:55 UTC) | Kosmos-2555 ; EO MKA-2 ; Kosmos-2555 |
| 2022-05-13 | nsf | 56150 | Jiuquan - April 12, 2022 (0600 UTC) ? | Jilin-1 Mofang 1A/R ; Jilin-1 MF01 |
| 2022-05-13 | nsf | 56150 | Jiuquan - April 12, 2022 (0600 UTC) ? | Jilin-1 Mofang 1A/R ; Jilin-1 MF01 |
| 2022-05-20 | nsf | 56261 | SATech-01 and Chuangxin-15 - ?? - JSLC - May 2022 | BSX-1/2 ; BSX-1/2 ; Digui Tongxin Shiyan Wei. |
| 2022-05-20 | nsf | 56261 | SATech-01 and Chuangxin-15 (?) - CZC?? - JSLC - May 20, 2022 (~10:30 UTC) | BSX-1/2 ; BSX-1/2 ; Digui Tongxin Shiyan Wei. |
| 2022-05-20 | nsf | 56261 | SATech-01 and Chuangxin-15 (?) - CZ-2C/YZ-1S - JSLC - May 20, 2022 (~10:30 UTC) | BSX-1/2 ; BSX-1/2 ; Digui Tongxin Shiyan Wei. |
| 2022-05-25 | nsf | 53091 | SpaceX F9 : SpaceX Transporter-4 Rideshare : June 2022 | Transporter-5 ; Transporter-5 ; Lemur-2 TennysonLily ; Lemur-2 VanDenDries ; PTD-3 ; CICER |
| 2022-05-25 | nsf | 53091 | SpaceX F9 : Transporter Rideshare : June 2022 | Transporter-5 ; Transporter-5 ; Lemur-2 TennysonLily ; Lemur-2 VanDenDries ; PTD-3 ; CICER |
| 2022-06-02 | nsf | 56424 | Yinhe Hangtian-03? - CZ-2C? - Xichang - June 2, 2022 (04:00 UTC) | Geely Xingguo 01 zu ; GeeSat 01-01/09 ; Geely Xingzuo 01 zu 01 xing ; Geely Xingzuo 01 zu  |
| 2022-06-12 | nsf | 56445 | Astra R3.3 - LV0010 - TROPICS Flight 1 - CCSFS SLC-46 - NET June, 2022 | Rocket 3.3 ; TROPICS 1 |
| 2022-06-12 | nsf | 56445 | Astra R3.3 - LV0010 - TROPICS Flight 1 - CCSFS SLC-46 - NET 12 June 2022 | Rocket 3.3 ; TROPICS 1 |
| 2022-06-12 | nsf | 56445 | Astra R3.3 - LV0010 - TROPICS Flight 1 - CCSFS SLC-46 - 12 June 2022 (16:00 UTC) | Rocket 3.3 ; TROPICS 1 |
| 2022-06-12 | nsf | 56445 | Astra R3.3 - LV0010 - TROPICS Flight 1 - CCSFS SLC-46 - 12 June 2022 16:12 Z | Rocket 3.3 ; TROPICS 1 |
| 2022-06-12 | nsf | 56445 | Astra R3.3 - LV0010 - TROPICS Flight 1 - CCSFS SLC-46 - 12 June 2022 TBD | Rocket 3.3 ; TROPICS 1 |
| 2022-06-12 | nsf | 56445 | Astra R3.3 - LV0010 - TROPICS Flight 1 - CCSFS SLC-46 - 12 June 2022 17:43 Z | Rocket 3.3 ; TROPICS 1 |
| 2022-06-21 | nsf | 56420 | Nuri : Test Flight #2 : Naro, South Korea : 15 June 2022 (06:00 UTC) | PVSAT ; PVSAT ; PVSAT ; Wiseongmosache ; STEP Cube Lab II ; RANDEV ; SNUGLITE-2 ; MIMAN |
| 2022-06-21 | nsf | 56420 | Nuri : Test Flight #2 : Naro, South Korea : NET 16 June 2022 (06:00 UTC) | PVSAT ; PVSAT ; PVSAT ; Wiseongmosache ; STEP Cube Lab II ; RANDEV ; SNUGLITE-2 ; MIMAN |
| 2022-06-21 | nsf | 56420 | Nuri : Test Flight #2 : Naro, South Korea : TBD | PVSAT ; PVSAT ; PVSAT ; Wiseongmosache ; STEP Cube Lab II ; RANDEV ; SNUGLITE-2 ; MIMAN |
| 2022-06-21 | nsf | 56420 | Nuri : Test Flight #2 : Naro, South Korea : June 21, 2022 | PVSAT ; PVSAT ; PVSAT ; Wiseongmosache ; STEP Cube Lab II ; RANDEV ; SNUGLITE-2 ; MIMAN |
| 2022-06-21 | nsf | 56420 | Nuri : Test Flight #2 : Naro, South Korea : June 21, 2022 (07:00 UTC) | PVSAT ; PVSAT ; PVSAT ; Wiseongmosache ; STEP Cube Lab II ; RANDEV ; SNUGLITE-2 ; MIMAN |
| 2022-06-23 | nsf | 56394 | Changguang - CZ-2C - Xichang - May 2022 | YG-35 02 ; Yaogan 35 02 ; Yaogan 35 02 zu 01 xing ; Yaogan 35 02 zu 03 xing ; Yaogan 35 02 |
| 2022-06-23 | nsf | 56394 | LEO - CZ-2D - Xichang - June 25 2022 | YG-35 02 ; Yaogan 35 02 ; Yaogan 35 02 zu 01 xing ; Yaogan 35 02 zu 03 xing ; Yaogan 35 02 |
| 2022-06-23 | nsf | 56394 | LEO - CZ-2D - Xichang - June 23 2022 (~02:20 UTC) | YG-35 02 ; Yaogan 35 02 ; Yaogan 35 02 zu 01 xing ; Yaogan 35 02 zu 03 xing ; Yaogan 35 02 |
| 2022-06-23 | nsf | 56394 | Geely-01 10-13? - CZ-2D - Xichang - June 23 2022 (~02:20 UTC) | YG-35 02 ; Yaogan 35 02 ; Yaogan 35 02 zu 01 xing ; Yaogan 35 02 zu 03 xing ; Yaogan 35 02 |
| 2022-06-30 | nsf | 56603 | PSLV-CA C53 - 3 Singaporean eosats - SLP - NET 26 June 2022 | DS-EO ; DS-EO/POEM ; DS-EO ; NeuSAR ; SCOOB-I ; POEM |
| 2022-06-30 | nsf | 56603 | PSLV-CA C53 - DS-EO & Others - SLP - June 30, 2022 (12:30 UTC) | DS-EO ; DS-EO/POEM ; DS-EO ; NeuSAR ; SCOOB-I ; POEM |
| 2022-06-30 | nsf | 56603 | PSLV-CA C53 - DS-EO & Others - SLP - June 30, 2022 (12:32 UTC) | DS-EO ; DS-EO/POEM ; DS-EO ; NeuSAR ; SCOOB-I ; POEM |
| 2022-07-13 | nsf | 50323 | HOLD : Vega-C VV21, maiden flight - LARES 2 - 13 July 2022 | LARES 2 ; LARES 2 ; LARES 2 ; Italy-OSCAR 117 ; AstroBio Cubesat ; Trisat-R ; Alpha ; Cele |
| 2022-07-13 | nsf | 50323 | HOLD : Vega-C VV21, maiden flight - LARES 2 - 13 July 2022 | LARES 2 ; LARES 2 ; LARES 2 ; Italy-OSCAR 117 ; AstroBio Cubesat ; Trisat-R ; Alpha ; Cele |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : Florida : April 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : Florida : May 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : May 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : 1 May 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : 7 June 2022 (15:25 UTC) | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : 7 June 2022 (15:15 UTC) | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : 7 June 2022 (15:30 UTC) | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : 9 June 2022 (14:45 UTC) | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : 10 June 2022 (14:22 UTC) | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : June 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : NET late June 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : 28 June 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : NET 11 Jul 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : NET 11/12 July 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : NET 7 July 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : NET 14 July 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9/Dragon 2 : CRS2 SpX-25 : KSC LC-39A : NET 15 July 2022 (~01:00 UTC) | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : KSC LC-39A : NET 14 July 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9 / Dragon 2 : CRS2 SpX-25 : Florida : April 2022 | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 53740 | SpaceX F9/Dragon 2 : CRS2 SpX-25 : KSC LC-39A : 15 July 2022 (00:44 UTC) | Dragon CRS-25 ; Dragon C208.3 ; Dragon CRS-25 ; HSU-SAT-1 ; FUTABA ; TUMnanosat ; D3 ; Bea |
| 2022-07-15 | nsf | 56743 | Multi Payloads - CZ-2D - Taiyuan - July 15, 2022 (~22:50 UTC) | Siwei 2-01/02 ; Siwei GJ 2-01/02 ; Siwei Gaojing 2-01 ; Siwei Gaojing 2-02 |
| 2022-08-09 | nsf | 54078 | Soyuz-2.1a/Fregat? - Project 505 Iranian recon sat - Baikonur - August 2022 | Khayyam ; Soyuz Rideshare 10 ; Khayyam ; Polytech Univers-2 ; Polytech Univers-1 ; CYCLOPS |
| 2022-08-09 | nsf | 54078 | Soyuz-2.1a/Fregat? - Project 505 Iranian recon sat - Baikonur - 9 Aug 2022 | Khayyam ; Soyuz Rideshare 10 ; Khayyam ; Polytech Univers-2 ; Polytech Univers-1 ; CYCLOPS |
| 2022-08-09 | nsf | 54078 | Soyuz-2.1a/Fregat? - Project 505 Iranian recon sat - Baikonur - 9 August 2022 | Khayyam ; Soyuz Rideshare 10 ; Khayyam ; Polytech Univers-2 ; Polytech Univers-1 ; CYCLOPS |
| 2022-08-09 | nsf | 54078 | Soyuz-2.1a/Fregat? - Project 505 Iransat - Baikonur - 9 August 2022 (05:52 UTC) | Khayyam ; Soyuz Rideshare 10 ; Khayyam ; Polytech Univers-2 ; Polytech Univers-1 ; CYCLOPS |
| 2022-08-10 | nsf | 56392 | SpaceX F9 : SES-22 : CCSFS SLC-40 : 29 June 2022 (21:04 UTC) | Starlink-56 ; Starlink Group 4-26 ; Starlink 4522 ; Starlink 4523 ; Starlink 4517 ; Starli |
| 2022-09-02 | nsf | 56920 | Chaohu-2/3/4 - CZ-4C - Jiuquan - September 2, 2022 (~23:20) | YG-33 02 ; Yaogan 33 02 ; Yaogan 33-02 |
| 2022-09-02 | nsf | 56920 | Chaohu-2/3/4 - CZ-4C - Jiuquan - September 2, 2022 (~23:20 UTC) | YG-33 02 ; Yaogan 33 02 ; Yaogan 33-02 |
| 2022-09-20 | nsf | 57185 | Wangjizhou? - CZ-2D - Jiuquan - September 20, 2022 (~23:15) | Yunhai 1-03 ; Yunhai 1-03 ; Yunhai 1-03 |
| 2022-09-20 | nsf | 57185 | Wangqizhou? - CZ-2D - Jiuquan - September 20, 2022 (~23:15 UTC) | Yunhai 1-03 ; Yunhai 1-03 ; Yunhai 1-03 |
| 2022-09-24 | nsf | 54621 | Delta IV-Heavy - NROL-91 - Vandenberg SLC-6 - ~1 August 2022 | USA 338 ; Improved CRYSTAL? ; USA 338 |
| 2022-09-24 | nsf | 54621 | Delta IV-Heavy - NROL-91 - Vandenburg SLC-6 - ~1 August 2022 | USA 338 ; Improved CRYSTAL? ; USA 338 |
| 2022-09-24 | nsf | 54621 | Delta IV-Heavy - NROL-91 - Vandenberg SLC-6 - August 2022 | USA 338 ; Improved CRYSTAL? ; USA 338 |
| 2022-09-24 | nsf | 54621 | Delta IV-Heavy - NROL-91 - Vandenberg SLC-6 - NET August 2022 | USA 338 ; Improved CRYSTAL? ; USA 338 |
| 2022-09-24 | nsf | 54621 | Delta IV-Heavy - NROL-91 - Vandenberg SLC-6 - NET September 2022 | USA 338 ; Improved CRYSTAL? ; USA 338 |
| 2022-09-24 | nsf | 54621 | Delta IV-Heavy - NROL-91 - Vandenberg SLC-6 - September 24, 2022 | USA 338 ; Improved CRYSTAL? ; USA 338 |
| 2022-09-24 | nsf | 54621 | Delta IV-Heavy - NROL-91 - Vandenberg SLC-6 - 24 September 2022 (20:50 UTC) | USA 338 ; Improved CRYSTAL? ; USA 338 |
| 2022-09-24 | nsf | 54621 | Delta IV-Heavy - NROL-91 - Vandenberg SLC-6 - 24 September 2022 (21:53 UTC) | USA 338 ; Improved CRYSTAL? ; USA 338 |
| 2022-09-24 | nsf | 54621 | Delta IV-Heavy - NROL-91 - Vandenberg SLC-6 - 24 September 2022 (22:25 UTC) | USA 338 ; Improved CRYSTAL? ; USA 338 |
| 2022-09-24 | nsf | 57128 | Wangqizhou? - Kuaizhou-1A /CZ-6？- Taiyuan - September 24, 2022 (~22:50 UTC) | Shiyan 14/15 ; Shiyan 14/15 ; Shiyan 14 ; Shiyan 15 |
| 2022-09-24 | nsf | 57128 | Wangqizhou? - CZ-6 - Taiyuan - September 24, 2022 (~22:50 UTC) | Shiyan 14/15 ; Shiyan 14/15 ; Shiyan 14 ; Shiyan 15 |
| 2022-09-24 | nsf | 57128 | Wangqizhou? - CZ-6/KZ-1A? - Taiyuan - September 24, 2022 (~22:50 UTC) | Shiyan 14/15 ; Shiyan 14/15 ; Shiyan 14 ; Shiyan 15 |
| 2022-09-24 | nsf | 57128 | Wangqizhou? - Kuaizhou-1A - Taiyuan - September 24, 2022 (~22:50 UTC) | Shiyan 14/15 ; Shiyan 14/15 ; Shiyan 14 ; Shiyan 15 |
| 2022-10-04 | nsf | 51645 | Atlas V - SESx2 - SLC-41 Cape Canaveral - 2022 | SES-20/SES-21 ; SES-20/SES-21 ; SES-20 ; SES-21 |
| 2022-10-08 | nsf | 55642 | Advanced Space-based Solar Observatory (ASO-S) - CZ-2D (?) - XSLC - Spring 2022 | Kuafu-1 ; ASO-S ; Kuafu-1 |
| 2022-10-08 | nsf | 55642 | Advanced Space-based Solar Observatory (ASO-S) - CZ-2D (?) - XSLC - October 2022 | Kuafu-1 ; ASO-S ; Kuafu-1 |
| 2022-10-08 | nsf | 55642 | Advanced Space-based Solar Observatory (ASO-S) - CZ-2D - Jiuquan - Oct 2022 | Kuafu-1 ; ASO-S ; Kuafu-1 |
| 2022-10-08 | nsf | 55642 | Advanced Space-based Solar Observatory (ASO-S) - CZ-2D - Jiuquan - October 2022 | Kuafu-1 ; ASO-S ; Kuafu-1 |
| 2022-10-08 | nsf | 55642 | ASO-S - CZ-2D - Jiuquan - 6 October 2022 (~23:40 UTC) | Kuafu-1 ; ASO-S ; Kuafu-1 |
| 2022-10-15 | nsf | 54125 | SpaceX Falcon 9 : Hotbird 13F? : Florida : NET 17 October, 2022 | Hot Bird 13F ; Hot Bird 13F ; EUTELSAT HOT BIRD 13F |
| 2022-10-15 | nsf | 54125 | SpaceX Falcon 9 : Hotbird 13F or 13G : Florida : NET 17 October, 2022 | Hot Bird 13F ; Hot Bird 13F ; EUTELSAT HOT BIRD 13F |
| 2022-10-15 | nsf | 54125 | SpaceX Falcon 9 : Hotbird 13F : Florida : NET 17 October, 2022 | Hot Bird 13F ; Hot Bird 13F ; EUTELSAT HOT BIRD 13F |
| 2022-10-15 | nsf | 54125 | SpaceX Falcon 9 : Hotbird 13F : Florida : NET 17 October 2022 | Hot Bird 13F ; Hot Bird 13F ; EUTELSAT HOT BIRD 13F |
| 2022-10-15 | nsf | 54125 | SpaceX Falcon 9 : Hotbird 13F : Florida : 13/14 October 2022 (03:25 UTC) | Hot Bird 13F ; Hot Bird 13F ; EUTELSAT HOT BIRD 13F |
| 2022-10-15 | nsf | 54125 | SpaceX Falcon 9 : Hotbird 13F : Florida : 12/13 October 2022 (03:25 UTC) | Hot Bird 13F ; Hot Bird 13F ; EUTELSAT HOT BIRD 13F |
| 2022-10-15 | nsf | 54125 | SpaceX Falcon 9 : Hotbird 13F : Florida : October 2022 | Hot Bird 13F ; Hot Bird 13F ; EUTELSAT HOT BIRD 13F |
| 2022-10-15 | nsf | 54125 | SpaceX Falcon 9 : Hotbird 13F : Florida : 14 October 2022 (03:25 UTC) | Hot Bird 13F ; Hot Bird 13F ; EUTELSAT HOT BIRD 13F |
| 2022-10-15 | nsf | 54125 | SpaceX Falcon 9 : Hotbird 13F : Florida : 15 October 2022 (03:26 UTC) | Hot Bird 13F ; Hot Bird 13F ; EUTELSAT HOT BIRD 13F |
| 2022-10-15 | nsf | 54125 | SpaceX Falcon 9 : Hotbird 13F : Florida : 14/15 October 2022 (03:26 UTC) | Hot Bird 13F ; Hot Bird 13F ; EUTELSAT HOT BIRD 13F |
| 2022-10-21 | nsf | 57374 | Soyuz-2.1v/Volga - MKA #1/2/3? - Plesetsk 43/4 - 18 October 2022 (NET 19:00 UTC) | Kosmos-2561/2562 ; 14F164/14F172 ; Kosmos-2561 ; Kosmos-2562 |
| 2022-10-21 | nsf | 57374 | Soyuz-2.1v/Volga - MKA #1/2/3? - Plesetsk 43/4 - 18 October 2022 (NET 19:00 UTC) | Kosmos-2561/2562 ; 14F164/14F172 ; Kosmos-2561 ; Kosmos-2562 |
| 2022-11-03 | nsf | 57177 | SpaceX Falcon 9 : Hotbird 13G : Florida : NET November, 2022 | Hot Bird 13G ; Hot Bird 13G ; EUTELSAT HOT BIRD 13G |
| 2022-11-03 | nsf | 57177 | SpaceX Falcon 9 : Hotbird 13G : CCSFS SLC-40 : November, 2022 | Hot Bird 13G ; Hot Bird 13G ; EUTELSAT HOT BIRD 13G |
| 2022-11-03 | nsf | 57177 | SpaceX Falcon 9 : Hotbird 13G : CCSFS SLC-40 : November 2022 | Hot Bird 13G ; Hot Bird 13G ; EUTELSAT HOT BIRD 13G |
| 2022-11-03 | nsf | 57177 | SpaceX Falcon 9 : Hotbird 13G : CCSFS SLC-40 : 3 November 2022 | Hot Bird 13G ; Hot Bird 13G ; EUTELSAT HOT BIRD 13G |
| 2022-11-03 | nsf | 57177 | SpaceX Falcon 9 : Hotbird 13G : CCSFS SLC-40 : November 2022 | Hot Bird 13G ; Hot Bird 13G ; EUTELSAT HOT BIRD 13G |
| 2022-11-03 | nsf | 57177 | SpaceX Falcon 9 : Hotbird 13G : CCSFS SLC-40 : 2/3 November 2022 (03:25 UTC) | Hot Bird 13G ; Hot Bird 13G ; EUTELSAT HOT BIRD 13G |
| 2022-11-03 | nsf | 57177 | SpaceX Falcon 9 : Hotbird 13G : CCSFS SLC-40 : 2/3 November 2022 (03:26 UTC) | Hot Bird 13G ; Hot Bird 13G ; EUTELSAT HOT BIRD 13G |
| 2022-11-03 | nsf | 57177 | SpaceX Falcon 9 : Hotbird 13G : CCSFS SLC-40 : 3 November 2022 (05:22 UTC) | Hot Bird 13G ; Hot Bird 13G ; EUTELSAT HOT BIRD 13G |
| 2022-11-11 | nsf | 57577 | Qilu-2/3 & 12 sats - CZ-6A - Taiyuan - November 11, 2022 (~22:50 UTC) | Yunhai-3 ; Yunhai-3 ; Yunhai-3 |
| 2022-11-11 | nsf | 57577 | Qilu-2/3 & 12 sats - CZ-6A - Taiyuan - November 11, 2022 (~22:50 UTC) | Yunhai-3 ; Yunhai-3 ; Yunhai-3 |
| 2022-11-26 | nsf | 49907 | PSLV-CA C50? - Oceansat-3 - 2020 | EOS-06 ; PSLV Rideshare 19 ; EOS-06 ; Thybolt 1 ; Thybolt 2 ; INS-2B ; Anand ; Astrocast-0 |
| 2022-11-26 | nsf | 49907 | PSLV-CA C50? - Oceansat-3 - NET June 2020 | EOS-06 ; PSLV Rideshare 19 ; EOS-06 ; Thybolt 1 ; Thybolt 2 ; INS-2B ; Anand ; Astrocast-0 |
| 2022-11-26 | nsf | 49907 | PSLV-CA C5X - Oceansat-3 - 2020 | EOS-06 ; PSLV Rideshare 19 ; EOS-06 ; Thybolt 1 ; Thybolt 2 ; INS-2B ; Anand ; Astrocast-0 |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : October 2022 | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : November 2022 | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : 18 November 2022 | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : 18 November 2022 (22:00 UTC) | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : 20 November 2022 (~22:00 UTC) | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : 18 November 2022 (22:27 UTC) | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : 19 November 2022 (22:04 UTC) | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : 21 November 2022 (21:15 UTC) | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : 21 November 2022 (21:19 UTC) | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : 22 November 2022 (20:54 UTC) | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-11-26 | nsf | 56660 | SpaceX F9/Dragon 2 : CRS2 SpX-26 : KSC LC-39A : 26 November 2022 (19:20 UTC) | Dragon CRS-26 ; Dragon C211 ; Dragon CRS-26 ; MARIO ; NUTSAT ; LORIS ; ORCASat ; DANTESat |
| 2022-12-08 | nsf | 57807 | Hede-2H - CZ-2D? - Taiyuan - December 10, 2022 (~18:40 UTC) | Gaofen 5-01A ; Gaofen 5-01A ; Gao Fen 5-01A |
| 2022-12-08 | nsf | 57807 | Hede-2H - CZ-2D? - Taiyuan - December 8, 2022 (~18:40 UTC) | Gaofen 5-01A ; Gaofen 5-01A ; Gao Fen 5-01A |
| 2022-12-14 | nsf | 57855 | Yaogao-36 04? - CZ-2D - Xichang - December 14, 2022 (~18:23 UTC) | YG-36 04 ; Yaogan 36 04 ; Yaogan 36 04 zu 01 xing ; CZ-2D Deorbit Sail 8 ; Yaogan 36 04 zu |
| 2022-12-14 | nsf | 57855 | Yaogao-36 04 - CZ-2D - Xichang - December 14, 2022 (~18:23 UTC) | YG-36 04 ; Yaogan 36 04 ; Yaogan 36 04 zu 01 xing ; CZ-2D Deorbit Sail 8 ; Yaogan 36 04 zu |
| 2023-01-09 | nsf | 57939 | Several sats - Gushenxing-1 (Y5) - JSLC - January 2023 | Gime Me Five ; Keji-1/Tianmu/Tianqi ; Xiamen Keji 1 ; Nantong Zhongxue Hao ; Tianmu-1 qixi |
| 2023-01-09 | nsf | 57939 | Several sats - Gushenxing-1 (Y5) - JSLC - January 9, 2023 (~05:15 UTC) | Gime Me Five ; Keji-1/Tianmu/Tianqi ; Xiamen Keji 1 ; Nantong Zhongxue Hao ; Tianmu-1 qixi |
| 2023-01-12 | nsf | 58027 | Yatai-6E - CZ-2C (?) - Xichang - January 13, 2023 (~18:20 UTC) | Apstar 6E ; Apstar 6AE ; Apstar 6E |
| 2023-01-24 | nsf | 56220 | Electron - HawkEye 360 - Wallops LC-2 - NET Dec 2022 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Electron: HawkEye 360: Virginia is for Launch Lovers: Wallops LC-2: 7 Dec 2022 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Electron: HawkEye 360: Virginia is for Launch Lovers: Wallops LC-2:9Dec 2022 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Electron: HawkEye 360: Virginia is for Launch Lovers: Wallops LC-2: 9 Dec 2022 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Electron: HawkEye 360: Virginia is for Launch Lovers: Wallops LC-2: 13 Dec 2022 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Electron: HawkEye 360: VA is for Launch Lovers: Wallops LC-2: NET 15 Dec 2022 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Electron: HawkEye 360: VA is for Launch Lovers: Wallops LC-2: NET 16 Dec 2022 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Electron: HawkEye 360: VA is for Launch Lovers: Wallops LC-2: NET 18 Dec 2022 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Scrub: Electron: HawkEye 360: VA for Launch Lovers:Wallops LC-2: 18/19 Dec 2022 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Electron: HawkEye 360: VA for Launch Lovers: Wallops LC-2: 19 Dec 2022 23:00 UTC | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Electron: HawkEye 360: VA for Launch Lovers: Wallops LC-2: Dec 2022 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-24 | nsf | 56220 | Electron: HawkEye 360: VA for Launch Lovers: Wallops LC-2: Jan 2023 | VA is for Launch Lovers ; Hawk 6 ; Hawk 6B ; Hawk 6C ; Hawk 6A |
| 2023-01-26 | nsf | 57778 | HIIA-202 F46 - IGS Radar-7 - Tanegashima - NET December 2022 | IGS R-7 ; IGS R-7 ; JSE reda-7 gouki |
| 2023-01-26 | nsf | 57778 | HIIA-202 F46 - IGS Radar-7 - Tanegashima - January 25, 2023 | IGS R-7 ; IGS R-7 ; JSE reda-7 gouki |
| 2023-01-26 | nsf | 57778 | HIIA-202 F46 - IGS Radar-7 - Tanegashima - January 26, 2023 (01:49 UTC) | IGS R-7 ; IGS R-7 ; JSE reda-7 gouki |
| 2023-02-10 | nsf | 49717 | SSLV D2 - (x4) Black Sky Global sats - FLP - 2020 | EOS-07 ; EOS-07 ; EOS-07 ; AzaadiSAT-2 ; Janus-1 |
| 2023-02-10 | nsf | 49717 | SSLV D2 - (x4) Black Sky Global sats - FLP - 2020? | EOS-07 ; EOS-07 ; EOS-07 ; AzaadiSAT-2 ; Janus-1 |
| 2023-02-10 | nsf | 49717 | SSLV D2 - (x4) Black Sky Global sats - FLP - July 2021 | EOS-07 ; EOS-07 ; EOS-07 ; AzaadiSAT-2 ; Janus-1 |
| 2023-02-10 | nsf | 49717 | SSLV D2 - (x4) Black Sky Global sats - FLP - August 2022 | EOS-07 ; EOS-07 ; EOS-07 ; AzaadiSAT-2 ; Janus-1 |
| 2023-02-10 | nsf | 49717 | SSLV D2 - payload(s) TBD - FLP - TBD | EOS-07 ; EOS-07 ; EOS-07 ; AzaadiSAT-2 ; Janus-1 |
| 2023-02-10 | nsf | 49717 | SSLV D2 - payload(s) TBD - FLP - November 2022 | EOS-07 ; EOS-07 ; EOS-07 ; AzaadiSAT-2 ; Janus-1 |
| 2023-02-10 | nsf | 49717 | SSLV D2 - payload(s) TBD - FLP - NLT March 2023 | EOS-07 ; EOS-07 ; EOS-07 ; AzaadiSAT-2 ; Janus-1 |
| 2023-02-10 | nsf | 49717 | SSLV D2 - payload(s) TBD - FLP - NET 26 January 2023 | EOS-07 ; EOS-07 ; EOS-07 ; AzaadiSAT-2 ; Janus-1 |
| 2023-02-10 | nsf | 49717 | SSLV D2 - payload(s) TBD - FLP - NET February 2023 | EOS-07 ; EOS-07 ; EOS-07 ; AzaadiSAT-2 ; Janus-1 |
| 2023-02-10 | nsf | 49717 | SSLV D2 - payload(s) TBD - FLP - February 2023 | EOS-07 ; EOS-07 ; EOS-07 ; AzaadiSAT-2 ; Janus-1 |
| 2023-02-18 | nsf | 52798 | SpaceX F9 : Inmarsat I-6 F2 : 2022 | Inmarsat 6 F2 ; Inmarsat 6 F2 ; Inmarsat 6 F2 |
| 2023-02-18 | nsf | 52798 | SpaceX Falcon : Inmarsat I-6 F2 (GX6B) : 2022 | Inmarsat 6 F2 ; Inmarsat 6 F2 ; Inmarsat 6 F2 |
| 2023-02-18 | nsf | 52798 | SpaceX F9 : Inmarsat I-6 F2 (GX6B) : Q1 2023 | Inmarsat 6 F2 ; Inmarsat 6 F2 ; Inmarsat 6 F2 |
| 2023-02-18 | nsf | 52798 | SpaceX F9 : Inmarsat I-6 F2 (GX6B) : February 2023 | Inmarsat 6 F2 ; Inmarsat 6 F2 ; Inmarsat 6 F2 |
| 2023-02-18 | nsf | 52798 | SpaceX F9 : Inmarsat I-6 F2 (GX6B) : CCSFS SLC-40 : mid-late February 2023 | Inmarsat 6 F2 ; Inmarsat 6 F2 ; Inmarsat 6 F2 |
| 2023-02-18 | nsf | 52798 | SpaceX F9 : Inmarsat I-6 F2 (GX6B) : CCSFS SLC-40 : 18 February 2023 | Inmarsat 6 F2 ; Inmarsat 6 F2 ; Inmarsat 6 F2 |
| 2023-02-18 | nsf | 52798 | SpaceX F9 : Inmarsat I-6 F2 (GX6B) : CCSFS SLC-40 : NET 16/17 February 2023 | Inmarsat 6 F2 ; Inmarsat 6 F2 ; Inmarsat 6 F2 |
| 2023-02-18 | nsf | 52798 | SpaceX F9 : Inmarsat I-6 F2 (GX6B) : CCSFS SLC-40 : NET 17/18 Feb 2023 03:58 UTC | Inmarsat 6 F2 ; Inmarsat 6 F2 ; Inmarsat 6 F2 |
| 2023-03-16 | nsf | 57285 | Electron : LC-1 : Black Sky The Beat Goes On : NET 16 March 2023 | Stronger Together ; Capella 9/10 ; Capella 10 ; Capella 9 |
| 2023-03-23 | nsf | 58470 | Soyuz-2.1v - EO MKA #4? - Plesetsk - NET 23 March 2023 (~07:00 UTC) | Kosmos-2567 ; Bars-M No. 4 ; Kosmos-2567 |
| 2023-03-30 | nsf | 57276 | Hangtian Hongtu-1 - CZ-2D? - Taiyuan - March 30 2023 | PIESAT 1-4 ; PIESAT 1-4 ; Zhongyuan-1 ; Hebi-1 ; Hebi-2 ; Hebi-3 |
| 2023-04-02 | nsf | 52704 | SpaceX Falcon 9 : TTL-1 : SLC-4E Vandenberg : September 2022 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX Falcon 9 : SDA Tranche 0 Flight 1 : SLC-4E Vandenberg : September 2022 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX Falcon 9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : NET 24 Sep 2022 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX Falcon 9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : NET 24 Sep 22 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : NET 24 September 2022 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : NET 24 September 2022 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : NET 29 September 2022 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : 29 September 2022 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : NET mid-December 2022 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : early 2023 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : January 2023 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : March 2023 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : Vandenberg SLC-4E : late March 2023 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : VSFB SLC-4E : 30 March 2023 (13:59 UTC) | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : VSFB SLC-4E : 30 March 2023 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : VSFB SLC-4E : 30 March 2023 (14:29 UTC) | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | ABORT: SpaceX F9 : SDA Tranche 0 Flight 1 : VSFB SLC-4E : 30 March 2023 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : VSFB SLC-4E : 30 March 2023 (14:29 UTC) | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | ABORT: SpaceX F9 : SDA Tranche 0 Flight 1 : VSFB SLC-4E : 30 March 2023 | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : VSFB SLC-4E : 31 March 2023 (14:29 UTC) | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : VSFB SLC-4E : ? April 2023 (14:29 UTC) | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-02 | nsf | 52704 | SpaceX F9 : SDA Tranche 0 Flight 1 : VSFB SLC-4E : 2 April 2023 (14:29 UTC) | SDA-0A ; SDA-0A ; Checkmate 8 ; Checkmate 5 ; Checkmate 4 ; Checkmate 6 ; Checkmate 7 ; Ch |
| 2023-04-07 | nsf | 48630 | Maxar Technologies | Intelsat IS-40e/TEMPO ; IS-40e ; Intelsat IS-40e |
| 2023-04-20 | nsf | 53846 | SpaceX Starship : First Flight : Starbase, TX : NET April 2023 - DISCUSSION | Starship Flight 1 ; Ship 24 |
| 2023-04-20 | nsf | 58568 | SpaceX Starship : First Flight : Starbase, TX : NET April 2023 - UPDATES | Starship Flight 1 ; Ship 24 |
| 2023-04-20 | nsf | 58568 | SpaceX Starship : First Flight : Starbase, TX : NET 10 April 2023 - UPDATES | Starship Flight 1 ; Ship 24 |
| 2023-04-20 | nsf | 58568 | SpaceX Starship : First Flight : Starbase, TX : NET 17 April 2023 - UPDATES | Starship Flight 1 ; Ship 24 |
| 2023-04-20 | nsf | 58568 | SpaceX Starship : First Flight : Starbase, TX : 17 Apr 2023 14:00 UTC - UPDATES | Starship Flight 1 ; Ship 24 |
| 2023-04-20 | nsf | 58568 | SpaceX Starship : First Flight : Starbase, TX : 17 Apr 2023 13:00 UTC - UPDATES | Starship Flight 1 ; Ship 24 |
| 2023-04-20 | nsf | 58568 | SpaceX Starship : First Flight : Starbase, TX : 17 Apr 2023 13:20 UTC - UPDATES | Starship Flight 1 ; Ship 24 |
| 2023-04-20 | nsf | 58568 | SCRUB: SpaceX Starship : First Flight : Starbase, TX : 17 Apr 2023 - UPDATES | Starship Flight 1 ; Ship 24 |
| 2023-04-20 | nsf | 58568 | SpaceX Starship : First Flight : Starbase, TX : 20 April 2023 - UPDATES | Starship Flight 1 ; Ship 24 |
| 2023-04-20 | nsf | 58568 | SCRUB: SpaceX Starship : First Flight : Starbase, TX : 20 April 2023 - ATTEMPT 1 | Starship Flight 1 ; Ship 24 |
| 2023-04-22 | nsf | 56971 | PSLV C55 - payload(s) TBA - 2023 | TeLEOS-2 ; TeLEOS-2 ; POEM-2 ; LUMELITE-4 ; TeLEOS-2 |
| 2023-04-22 | nsf | 56971 | PSLV C55 - payload(s) TBA - FLP? - end of March 2023 | TeLEOS-2 ; TeLEOS-2 ; POEM-2 ; LUMELITE-4 ; TeLEOS-2 |
| 2023-05-20 | nsf | 57143 | SpaceX F9 : Iridium 9 rideshare : mid-2023 | Iridium-OneWeb ; OneWeb L19/Iridium ; OneWeb SL0561 ; OneWeb SL0668 ; OneWeb SL0676 ; OneW |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - early 2023 | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - March 2023 | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - 1H 2023 | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - April 2023 | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - 20 April 2023 | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - NET April 2023 | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - NET May 2023 | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - NET June 2023 | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - 21 June 2023 (07:00 UTC) | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - 21 June 2023 | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - 21 June 2023 (NET 07:00 UTC) | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - 21 June 2023 (07:29 UTC) | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - 21 June 2023 (07:56 UTC) | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - 22 June 2023 (07:25 UTC) | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - 22 June 2023 (09:10 UTC) | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-22 | nsf | 55907 | Delta IV Heavy - NROL-68 - CCSFS SLC-37B - 22 June 2023 (09:18 UTC) | USA 345 ; ORION 11? ; USA 345 |
| 2023-06-27 | nsf | 50338 | Soyuz-2.1?/Fregat - StriX-β and rideshares - Vostochny - Q4 2021? | Meteor-M No. 2-3 ; Soyuz Rideshare 11 ; Meteor-M No. 2-3 ; Stratosat TK-1 ; Samsat-ION ; R |
| 2023-07-26 | nsf | 59191 | Liangxi spaceship? - CZ-2D - Xichang - July 25, 2023 (~20:31 UTC) | YG-36 05 ; Yaogan 36 05 ; Yaogan 36 05 zu 01 xing ; Yaogan 36 05 zu 02 xing ; Yaogan 36 05 |
| 2023-07-26 | nsf | 59191 | Liangxi spaceship? - CZ-2D - Xichang - July 26, 2023 (~20:00 UTC) | YG-36 05 ; Yaogan 36 05 ; Yaogan 36 05 zu 01 xing ; Yaogan 36 05 zu 02 xing ; Yaogan 36 05 |
| 2023-08-03 | nsf | 55851 | SpaceX F9 : Galaxy 13R/37 : 2023 | Galaxy 37 ; Galaxy 37 ; Galaxy 37 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : NET June 2023 | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : NET end of June/July 2023 | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : 2023 | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA T&TL Tranche 0 Flight 2 : VSFB SLC-4E : Q3 2023 | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA T&TL Tranche 0 Flight 2 : VSFB SLC-4E : late July 2023 | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA T&TL Tranche 0 Flight 2 : VSFB SLC-4E : late August 2023 | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA T&TL Tranche 0 Flight 2 : VSFB SLC-4E : NET late Aug. 2023 | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA T&TL Tranche 0 Flight 2 : VSFB SLC-4E : 30 August 2023 | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA T&TL Tranche 0 Flight 2 : VSFB SLC-4E : 31 Aug 2023 (~14:00 UTC) | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : 31 Aug 2023 (~14:30 UTC) | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : 31 Aug 2023 (14:26 UTC) | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : 31 Aug 2023 (14:56 UTC) | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : 31 Aug 2023 (15:25 UTC) | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : NET 1 Sep 2023 (14:26 UTC) | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : 1 Sep 2023 (14:26 UTC) | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : NET 2 Sep 2023 (14:25 UTC) | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : 2 Sep 2023 (14:25 UTC) | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-02 | nsf | 58866 | SpaceX F9 : SDA Tranche 0 Flight 2 : VSFB SLC-4E : 2 September 2023 (14:25 UTC) | SDA-0B ; SDA-0B ; Wildfire 4 ; BB 4 ; Wildfire 3 ; BB 3 ; Wildfire 7 ; Checkmate 10 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - SILENTBARKER - Cape Canaveral SLC-41 - March 2022 | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - SILENTBARKER - Cape Canaveral SLC-41 - TBD | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - SILENTBARKER - Cape Canaveral SLC-41 - TBD 2022 | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - SILENTBARKER - Cape Canaveral SLC-41 - TBD 2023 | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - SILENTBARKER - Cape Canaveral SLC-41 - 2023 | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - NROL 107 SILENTBARKER - SLC-41 - NET Q3 2023 | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - NROL 107 SILENTBARKER - SLC-41 - summer 2023 | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - NROL-107 SILENTBARKER - SLC-41 - August 29, 2023 - TBD | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - NROL-107 SILENTBARKER - CCSFS SLC-41 - 29 August 2023 | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - NROL-107 SILENTBARKER - CCSFS SLC-41 - 29 Aug 2023 (12:34 UTC) | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - NROL-107 SILENTBARKER - CCSFS SLC-41 - Sep. 2023 (12:34 UTC) | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - NROL-107 SILENTBARKER - CCSFS SLC-41 - 9 Sep 2023 ~13:00 UTC | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - NROL-107 SILENTBARKER - CCSFS SLC-41 - 9 Sep 2023 12:51 UTC | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-09-10 | nsf | 47478 | ULA Atlas V 551 - NROL-107 SILENTBARKER - CCSFS SLC-41 - 10 Sep 2023 12:47 UTC | SILENT BARKER ; SILENT BARKER ; USA 346 ; USA 347 ; USA 348 |
| 2023-11-10 | nsf | 59081 | SpaceX F9/Dragon 2 : CRS2 SpX-29 : KSC LC-39A : 1 November 2023 | Dragon CRS-29 ; Dragon C211.2 ; Dragon CRS-29 ; BEAK ; Clark-Sat-1 ; ILLUMA-T |
| 2023-11-10 | nsf | 59081 | SpaceX F9/Dragon 2 : CRS2 SpX-29 : KSC LC-39A : 1 November 2023 (~05:00 UTC) | Dragon CRS-29 ; Dragon C211.2 ; Dragon CRS-29 ; BEAK ; Clark-Sat-1 ; ILLUMA-T |
| 2023-11-10 | nsf | 59081 | SpaceX F9/Dragon 2 : CRS2 SpX-29 : KSC LC-39A : 3/4 November 2023 (03:49 UTC) | Dragon CRS-29 ; Dragon C211.2 ; Dragon CRS-29 ; BEAK ; Clark-Sat-1 ; ILLUMA-T |
| 2023-11-10 | nsf | 59081 | SpaceX F9/Dragon 2 : CRS2 SpX-29 : KSC LC-39A : 5/6 November 2023 (03:02 UTC) | Dragon CRS-29 ; Dragon C211.2 ; Dragon CRS-29 ; BEAK ; Clark-Sat-1 ; ILLUMA-T |
| 2023-11-10 | nsf | 59081 | SpaceX F9/Dragon 2 : CRS2 SpX-29 : KSC LC-39A : 5/6 Nov 2023 (03:01 UTC) | Dragon CRS-29 ; Dragon C211.2 ; Dragon CRS-29 ; BEAK ; Clark-Sat-1 ; ILLUMA-T |
| 2023-11-10 | nsf | 59081 | SpaceX F9/Dragon 2 : CRS2 SpX-29 : KSC LC-39A : 5/6 November 2023 (03:01 UTC) | Dragon CRS-29 ; Dragon C211.2 ; Dragon CRS-29 ; BEAK ; Clark-Sat-1 ; ILLUMA-T |
| 2023-11-10 | nsf | 59081 | SpaceX F9/Dragon 2 : CRS2 SpX-29 : KSC LC-39A : 7/8 November 2023 (02:16 UTC) | Dragon CRS-29 ; Dragon C211.2 ; Dragon CRS-29 ; BEAK ; Clark-Sat-1 ; ILLUMA-T |
| 2023-11-10 | nsf | 59081 | SpaceX F9/Dragon 2 : CRS2 SpX-29 : KSC LC-39A : 9/10 November 2023 (01:28 UTC) | Dragon CRS-29 ; Dragon C211.2 ; Dragon CRS-29 ; BEAK ; Clark-Sat-1 ; ILLUMA-T |
| 2023-12-01 | nsf | 59066 | SpaceX F9 : 425 Project EO/IR : TBD : November 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59066 | SpaceX F9 : 425 Project EO/IR : Vandenberg : 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59066 | SpaceX F9 : 425 Project EO/IR : Vandenberg : November 30, 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59066 | SpaceX F9 : 425 Project EO/IR : Vandenberg : 30 November 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59066 | SpaceX F9 : 425 Project EO/IR : Vandenberg : 29/30 November 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59066 | 425 Project EO/IR : VSFB SLC-4E : 29/30 November | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59066 | SpaceX F9 : 425 Project EO/IR : VSFB SLC-4E : 29/30 November 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59066 | SpaceX F9 : 425 Project EO/IR : VSFB SLC-4E : 29 November 2023 (18:04 UTC) | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59066 | SpaceX F9 : 425 Project EO/IR : VSFB SLC-4E : 1 December 2023 (18:04 UTC) | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59066 | SpaceX F9 : 425 Project EO/IR : VSFB SLC-4E : 1 December 2023 (18:19 UTC) | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59389 | SpaceX F9 : 425 Project EO/IR : TBD : November 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59389 | SpaceX F9 : 425 Project EO/IR : Vandenberg : 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59389 | SpaceX F9 : 425 Project EO/IR : Vandenberg : November 30, 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59389 | SpaceX F9 : 425 Project EO/IR : Vandenberg : 30 November 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59389 | SpaceX F9 : 425 Project EO/IR : Vandenberg : 29/30 November 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59389 | 425 Project EO/IR : VSFB SLC-4E : 29/30 November | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59389 | SpaceX F9 : 425 Project EO/IR : VSFB SLC-4E : 29/30 November 2023 | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59389 | SpaceX F9 : 425 Project EO/IR : VSFB SLC-4E : 29 November 2023 (18:04 UTC) | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-01 | nsf | 59389 | SpaceX F9 : 425 Project EO/IR : VSFB SLC-4E : 1 December 2023 (18:04 UTC) | Project 425 ; Korea 425 ; GNOMES-4 ; Korsat-7 ; KOYOH ; Bane ; uHETsat ; Lilium 1 |
| 2023-12-24 | nsf | 44263 | SpaceX Falcon 9 : SARah 2/3 (2019) : Vandenberg | SARAH-2 ; SARah-2/3 ; SARah 2 ; SARah 3 |
| 2023-12-24 | nsf | 44263 | SpaceX Falcon 9 : Vandenberg : SARah 2/3 : H2 2022 | SARAH-2 ; SARah-2/3 ; SARah 2 ; SARah 3 |
| 2024-01-03 | nsf | 46592 | SpaceX FH : Ovzon : Very NET end of 2020 | Ovzon-3 ; Ovzon-3 ; Ovzon 3 |
| 2024-01-03 | nsf | 46592 | Ariane 5 VA260 - Syracuse 4B & ? - NET 17 February 2023 (00:15 UTC) | Ovzon-3 ; Ovzon-3 ; Ovzon 3 |
| 2024-01-12 | nsf | 59867 | H-IIA-202 F48 - IGS Optical-8 - January 11, 2024 (04:xx UTC) | IGS O-8 ; IGS O-8 ; JSE kougaku 8 gouki |
| 2024-01-12 | nsf | 59867 | H-IIA-202 F48 - IGS Optical-8 - January 12, 2024 (04:44 UTC) | IGS O-8 ; IGS O-8 ; JSE kougaku 8 gouki |
| 2024-01-18 | nsf | 58382 | SpaceX F9/Dragon : Axiom-3 Crewed Flight : Florida : 9/10 Jan 2024 (01:00 UTC) | Axiom Ax-3 ; Dragon C212.3 ; Axiom Ax-3 |
| 2024-01-18 | nsf | 58382 | SpaceX F9/Dragon : Axiom-3 Crewed Flight : Florida : 10/11 Jan 2024 (01:13 UTC) | Axiom Ax-3 ; Dragon C212.3 ; Axiom Ax-3 |
| 2024-01-18 | nsf | 58382 | SpaceX F9/Dragon : Axiom-3 Crewed Flight : Florida : 9/10 Jan 2024 (01:18 UTC) | Axiom Ax-3 ; Dragon C212.3 ; Axiom Ax-3 |
| 2024-01-18 | nsf | 58382 | SpaceX F9/Dragon : Axiom-3 Crewed Flight : Florida : Jan 2024 | Axiom Ax-3 ; Dragon C212.3 ; Axiom Ax-3 |
| 2024-01-18 | nsf | 58382 | SpaceX F9/Dragon : Axiom-3 Crewed Flight : Florida : NET 17 Jan 2024 | Axiom Ax-3 ; Dragon C212.3 ; Axiom Ax-3 |
| 2024-01-18 | nsf | 58382 | SpaceX F9/Dragon : Axiom-3 Crewed Flight : Florida : NET 17 Jan 2024 (17:06 UTC) | Axiom Ax-3 ; Dragon C212.3 ; Axiom Ax-3 |
| 2024-01-18 | nsf | 58382 | SpaceX F9/Dragon : Axiom-3 Crewed Flight : Florida : NET 17 Jan 2024 (22:06 UTC) | Axiom Ax-3 ; Dragon C212.3 ; Axiom Ax-3 |
| 2024-01-18 | nsf | 58382 | SpaceX F9/Crew Dragon : Axiom-3 : KSC LC-39A : 17 January 2024 (22:11 UTC) | Axiom Ax-3 ; Dragon C212.3 ; Axiom Ax-3 |
| 2024-01-18 | nsf | 58382 | SpaceX F9/Crew Dragon : Axiom-3 : KSC LC-39A : NET 18 January 2024 (21:49 UTC) | Axiom Ax-3 ; Dragon C212.3 ; Axiom Ax-3 |
| 2024-01-18 | nsf | 58382 | SpaceX F9/Crew Dragon : Axiom-3 : KSC LC-39A : 18 January 2024 (21:49 UTC) | Axiom Ax-3 ; Dragon C212.3 ; Axiom Ax-3 |
| 2024-01-31 | nsf | 59101 | Electron : NorthStar Earth & Space (4 sats) : LC-1 : NET 2023 | Four of a Kind ; Lemur SSA 1-4 ; Lemur-2 Nimbus2000 ; Lemur-2 Valhalla ; Lemur-2 Oba-Ni-Je |
| 2024-01-31 | nsf | 59101 | Electron : NorthStar Earth & Space (4 sats) : LC-1 : NET early 2024 | Four of a Kind ; Lemur SSA 1-4 ; Lemur-2 Nimbus2000 ; Lemur-2 Valhalla ; Lemur-2 Oba-Ni-Je |
| 2024-01-31 | nsf | 59101 | Electron : NorthStar Earth & Space (4 sats) : LC-1 : NET January 2024 | Four of a Kind ; Lemur SSA 1-4 ; Lemur-2 Nimbus2000 ; Lemur-2 Valhalla ; Lemur-2 Oba-Ni-Je |
| 2024-01-31 | nsf | 59101 | Electron : Skylark (x4) : Four Of A Kind : LC-1 : 18 January 2024 (06:15 UTC) | Four of a Kind ; Lemur SSA 1-4 ; Lemur-2 Nimbus2000 ; Lemur-2 Valhalla ; Lemur-2 Oba-Ni-Je |
| 2024-01-31 | nsf | 59101 | Electron : NorthStar (x4) : Four Of A Kind : LC-1 : 18 January 2024 (06:15 UTC) | Four of a Kind ; Lemur SSA 1-4 ; Lemur-2 Nimbus2000 ; Lemur-2 Valhalla ; Lemur-2 Oba-Ni-Je |
| 2024-01-31 | nsf | 59101 | Electron : NorthStar (x4) : Four Of A Kind : LC-1 : 27 January 2024 (06:15 UTC) | Four of a Kind ; Lemur SSA 1-4 ; Lemur-2 Nimbus2000 ; Lemur-2 Valhalla ; Lemur-2 Oba-Ni-Je |
| 2024-01-31 | nsf | 59101 | Electron : NorthStar (x4) : Four Of A Kind : LC-1 : 28 January 2024 (06:15 UTC) | Four of a Kind ; Lemur SSA 1-4 ; Lemur-2 Nimbus2000 ; Lemur-2 Valhalla ; Lemur-2 Oba-Ni-Je |
| 2024-01-31 | nsf | 59101 | Electron : NorthStar (x4) : Four Of A Kind : LC-1 : 31 January 2024 (06:15 UTC) | Four of a Kind ; Lemur SSA 1-4 ; Lemur-2 Nimbus2000 ; Lemur-2 Valhalla ; Lemur-2 Oba-Ni-Je |
| 2024-01-31 | nsf | 59101 | Electron : NorthStar (x4) : Four Of A Kind : LC-1 : 31 January 2024 (06:22 UTC) | Four of a Kind ; Lemur SSA 1-4 ; Lemur-2 Nimbus2000 ; Lemur-2 Valhalla ; Lemur-2 Oba-Ni-Je |
| 2024-01-31 | nsf | 59101 | Electron : NorthStar (x4) : Four Of A Kind : LC-1 : 31 January 2024 (06:34 UTC) | Four of a Kind ; Lemur SSA 1-4 ; Lemur-2 Nimbus2000 ; Lemur-2 Valhalla ; Lemur-2 Oba-Ni-Je |
| 2024-02-02 | nsf | 60112 | Jili-1 Group-2 (11 sats) - CZ-2C ? - XSLC ? - February 2024 | Geely Xingguo 02 zu ; GeeSat ; Geely Xingzuo 02 zu 01 xing ; Geely Xingzuo 02 zu 02 xing ; |
| 2024-02-02 | nsf | 60112 | Jili-1 Group-2 (11 sats) - CZ-2C ? - XSLC ? - February 3, 2024 | Geely Xingguo 02 zu ; GeeSat ; Geely Xingzuo 02 zu 01 xing ; Geely Xingzuo 02 zu 02 xing ; |
| 2024-02-02 | nsf | 60112 | Jili-1 Group-2 (11 sats) - CZ-2C - Xichang - February 3, 2024 | Geely Xingguo 02 zu ; GeeSat ; Geely Xingzuo 02 zu 01 xing ; Geely Xingzuo 02 zu 02 xing ; |
| 2024-02-03 | nsf | 59024 | Xingmu-1 - Jielong-3 - Sea - June, 2023 | NEXSAT-1/DFHG-1 ; NEXSAT-1/DFHG-1 ; Rongpaio ; Yantai-2 ; Weihai-1 01 ; Xingyi Lianxin Sho |
| 2024-02-03 | nsf | 59024 | Xingmu-1 - Jielong-3 - Sea - September, 2023 | NEXSAT-1/DFHG-1 ; NEXSAT-1/DFHG-1 ; Rongpaio ; Yantai-2 ; Weihai-1 01 ; Xingyi Lianxin Sho |
| 2024-02-03 | nsf | 59024 | Xingmu-1 - Jielong-3 - Sea - 2023 (?) | NEXSAT-1/DFHG-1 ; NEXSAT-1/DFHG-1 ; Rongpaio ; Yantai-2 ; Weihai-1 01 ; Xingyi Lianxin Sho |
| 2024-02-03 | nsf | 59024 | Huakai Tianxia - ? - ? - January, 2024 | NEXSAT-1/DFHG-1 ; NEXSAT-1/DFHG-1 ; Rongpaio ; Yantai-2 ; Weihai-1 01 ; Xingyi Lianxin Sho |
| 2024-02-03 | nsf | 59024 | Various Sats - Jielong-3 (Y3) - South China Sea - January 26, 2024 | NEXSAT-1/DFHG-1 ; NEXSAT-1/DFHG-1 ; Rongpaio ; Yantai-2 ; Weihai-1 01 ; Xingyi Lianxin Sho |
| 2024-02-03 | nsf | 59024 | Various Sats - Jielong-3 (Y3) - South China Sea - February 2, 2024 | NEXSAT-1/DFHG-1 ; NEXSAT-1/DFHG-1 ; Rongpaio ; Yantai-2 ; Weihai-1 01 ; Xingyi Lianxin Sho |
| 2024-02-03 | nsf | 59024 | Various Sats - Jielong-3 (Y3) - South China Sea - February 2 (~03:00 UTC), 2024 | NEXSAT-1/DFHG-1 ; NEXSAT-1/DFHG-1 ; Rongpaio ; Yantai-2 ; Weihai-1 01 ; Xingyi Lianxin Sho |
| 2024-02-23 | nsf | 60236 | DFH-4E based sat ? - CZ-5B - WSLC - February 23, 2024 | TJS 11 ; TJS 11 ; Tongxin Jishu Shiyan 11 |
| 2024-02-23 | nsf | 60236 | DFH-4E based sat ? - CZ-5/5B - WSLC - February 23, 2024 | TJS 11 ; TJS 11 ; Tongxin Jishu Shiyan 11 |
| 2024-02-23 | nsf | 60236 | DFH-4E based sat ? - CZ-5B - WSLC - February 23, 2024 | TJS 11 ; TJS 11 ; Tongxin Jishu Shiyan 11 |
| 2024-02-23 | nsf | 60236 | DFH-4E based sat ? - CZ-5 (Y7) - WSLC - February 23, 2024 | TJS 11 ; TJS 11 ; Tongxin Jishu Shiyan 11 |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : March 2024 | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : 4 April 2024 | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : 13 March 2024 (~00:30 UTC) | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : 12 March 2024 (~01:00 UTC) | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : 12 March 2024 (00:47 UTC) | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CCSFS SLC-40 : CRS2 SpX-30 : 12 March 2024 (00:47 UTC) | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : CCSFS SLC-40 : 12 March 2024 (00:47 UTC) | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : CCSFS SLC-40 : NET March 2024 | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : CCSFS SLC-40 : mid March 2024 | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : CCSFS SLC-40 : 15 March 2024 (23:13 UTC) | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : CCSFS SLC-40 : late March 2024 | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : CCSFS SLC-40 : 21 March 2024 (20:54 UTC) | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-03-21 | nsf | 59082 | SpaceX F9/Dragon 2 : CRS2 SpX-30 : CCSFS SLC-40 : 21 March 2024 (20:55 UTC) | Dragon CRS-30 ; Dragon C209.4 ; Dragon CRS-30 ; MicroOrbiter-1 ; CURTIS ; Kashiwa ; Killic |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - March 01, 2024 - TBD | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - 2024 | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - NET 14 March 2024 | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - NET March 2024 | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - NET 28 March 2024 | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - 28 March 2024 (17:40 UTC) | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - 28 March 2024 (18:03 UTC) | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - 28 March 2024 (18:45 UTC) | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | HOLD: Delta IV Heavy - NROL-70 - CCSFS SLC-37B - 28 March 2024 | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | SCRUB: Delta IV Heavy - NROL-70 - CCSFS SLC-37B - 28 March 2024 | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - 29 March 2024 (17:37 UTC) | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - NET 1 April 2024 (17:25 UTC) | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - TBD April 2024 | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - 8 April 2024 (16:57 UTC) | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-09 | nsf | 58567 | Delta IV Heavy - NROL-70 - CCSFS SLC-37B - 9 April 2024 (16:53 UTC) | USA 353 ; ORION 12? ; USA 353 |
| 2024-04-28 | nsf | 51544 | Cancelled: Soyuz-ST-B/Fregat-MT VS28 - Galileo-FOC FM25 & 26 | Galileo FM25/FM27 ; Galileo L12 ; GalileoSat-29 ; GalileoSat-30 |
| 2024-05-07 | nsf | 59059 | Maiden - CZ-6C - Taiyuan - May 7, 2024 (~03:20 UTC) | Haiwangxing-01/Zhixing ; Haiwangxing-01 ; Haiwangxing-01 ; Zhixing 1C ; Kuanfu Guangxue We |
| 2024-05-11 | nsf | 60680 | Fudan Xinxi/SJX-1 - CZ-4C - Jiuquan - May 6, 2024 (~23:00 UTC) | Shiyan 23 ; Shiyan 23 ; Shiyan 23 Weixing |
| 2024-05-11 | nsf | 60680 | Fudan Xinxi/SJX-1 - CZ-4C - Jiuquan - May 11, 2024 (~23:00 UTC) | Shiyan 23 ; Shiyan 23 ; Shiyan 23 Weixing |
| 2024-05-11 | nsf | 60680 | Fudan Xinxi/SJX-1 - CZ-4C - Jiuquan - May 11, 2024 (~23:45 UTC) | Shiyan 23 ; Shiyan 23 ; Shiyan 23 Weixing |
| 2024-06-05 | nsf | 47978 | SCRUB: Updates Atlas V N22 - Starliner CFT (Crewed) - CCSFS SLC-41 - 1 June 2024 | Starliner CFT ; Starliner SC3 ; Calypso |
| 2024-06-05 | nsf | 47978 | Updates Atlas V N22 - Starliner CFT (Crewed) - CCSFS SLC-41 - NET 5 June 2024 | Starliner CFT ; Starliner SC3 ; Calypso |
| 2024-06-20 | nsf | 60215 | Electron : Kinéis (x5) : LC-1 : 10 June 2024 - 9 July 2024 | No Time Toulouse ; Kineis 1A-1E ; Kineis-1B ; Kineis-1C ; Kineis-1D ; Kineis-1E ; Kineis-1 |
| 2024-06-20 | nsf | 60215 | Electron : Kinéis Flight 1 : LC-1 : NET 10 June 2024 | No Time Toulouse ; Kineis 1A-1E ; Kineis-1B ; Kineis-1C ; Kineis-1D ; Kineis-1E ; Kineis-1 |
| 2024-06-20 | nsf | 60215 | Electron : Kinéis Flight 1 : LC-1 : NET 17 June 2024 | No Time Toulouse ; Kineis 1A-1E ; Kineis-1B ; Kineis-1C ; Kineis-1D ; Kineis-1E ; Kineis-1 |
| 2024-06-20 | nsf | 60215 | Electron : Kinéis Flight 1 : LC-1 : NET 19 June 2024 | No Time Toulouse ; Kineis 1A-1E ; Kineis-1B ; Kineis-1C ; Kineis-1D ; Kineis-1E ; Kineis-1 |
| 2024-06-20 | nsf | 60215 | Electron : Kinéis Flight 1 : LC-1 : NET 18 June 2024 | No Time Toulouse ; Kineis 1A-1E ; Kineis-1B ; Kineis-1C ; Kineis-1D ; Kineis-1E ; Kineis-1 |
| 2024-06-20 | nsf | 60215 | Electron : Kinéis Flight 1 : LC-1 : 18 June 2024 (18:13 UTC) | No Time Toulouse ; Kineis 1A-1E ; Kineis-1B ; Kineis-1C ; Kineis-1D ; Kineis-1E ; Kineis-1 |
| 2024-06-20 | nsf | 60215 | Electron : Kinéis Flight 1 : LC-1 : 20 June 2024 (18:13 UTC) | No Time Toulouse ; Kineis 1A-1E ; Kineis-1B ; Kineis-1C ; Kineis-1D ; Kineis-1E ; Kineis-1 |
| 2024-06-20 | nsf | 60215 | Electron : Kinéis Flight 1 : LC-1B : 20 June 2024 (18:13 UTC) | No Time Toulouse ; Kineis 1A-1E ; Kineis-1B ; Kineis-1C ; Kineis-1D ; Kineis-1E ; Kineis-1 |
| 2024-07-08 | nsf | 54796 | SpaceX Falcon 9 : Türksat 6A : Q1 2023 | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX Falcon 9 : Türksat 6A : 2023 | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX Falcon 9 : Türksat 6A : Q2 2023 | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX Falcon 9 : Türksat 6A : Florida : early 2024 | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX Falcon 9 : Türksat 6A : Florida : March 2024 | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX Falcon 9 : Türksat 6A : Florida : mid-2024 | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX Falcon 9 : Türksat 6A : Florida : June 2024 | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX Falcon 9 : Türksat 6A : Florida : NET 8 July 2024 | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX Falcon 9 : Türksat 6A : Florida : 7/8 July 2024 (02:00 UTC) | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX Falcon 9 : Türksat 6A : CCSFS SLC-40 : 7/8 July 2024 (02:00 UTC) | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX F9 : Türksat 6A : CCSFS SLC-40 : 7/8 July 2024 (02:00 UTC) | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX F9 : Türksat 6A : CCSFS SLC-40 : 8 July 2024 (21:20 UTC) | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX F9 : Türksat 6A : CCSFS SLC-40 : 8 July 2024 (21:21 UTC) | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX F9 : Türksat 6A : CCSFS SLC-40 : 8 July 2024 (21:41 UTC) | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX F9 : Türksat 6A : CCSFS SLC-40 : 8 July 2024 (22:00 UTC) | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX F9 : Türksat 6A : CCSFS SLC-40 : 8 July 2024 (21:21 UTC) | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX F9 : Türksat 6A : CCSFS SLC-40 : 8 July 2024 (22:00 UTC) | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-07-08 | nsf | 54796 | SpaceX F9 : Türksat 6A : CCSFS SLC-40 : 8 July 2024 (22:30 UTC) | Turksat 6A ; Turksat 6A ; Turksat 6A |
| 2024-08-16 | nsf | 59826 | SSLV D3 : payload? : FLP : NET end of 2023 | EOS-08 ; EOS-08 ; EOS-08 ; SR-0 Demosat |
| 2024-08-16 | nsf | 59826 | SSLV D3 : payload? : FLP : 2024 | EOS-08 ; EOS-08 ; EOS-08 ; SR-0 Demosat |
| 2024-08-16 | nsf | 59826 | SSLV D3 : primary payload? : FLP : 2024 | EOS-08 ; EOS-08 ; EOS-08 ; SR-0 Demosat |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : NET Late 2023 | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : Q1 2024 | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : NET March 2024 | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : Florida : NET March 2024 | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : Florida : NET Q2 2024 | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : Florida : NET Q3 2024 | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : Florida : September 2024 | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : CCSFS SLC-40 : early September 2024 | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : CCSFS SLC-40 : NET mid-September 2024 | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : CCSFS SLC-40 : NET 13 September 2024 | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-12 | nsf | 56966 | SpaceX F9 : SpaceMobile BlueBird Block 1 : CCSFS SLC-40 : 12 Sep 2024 08:52 UTC | BlueBird 1-1 ; BlueBird 1-1 ; SpaceMobile-003 ; SpaceMobile-005 ; SpaceMobile-001 ; SpaceM |
| 2024-09-20 | nsf | 61389 | Electron : Kinéis Mission II : LC-1 : 16 September 2024 (23:01 UTC) | Kineis Killed the RadIOT ; Kineis 3A-3E ; Kineis-3C ; Kineis-3D ; Kineis-3E ; Kineis-3A ;  |
| 2024-09-20 | nsf | 61389 | Electron : Kinéis Mission II : LC-1B : 16 September 2024 (23:01 UTC) | Kineis Killed the RadIOT ; Kineis 3A-3E ; Kineis-3C ; Kineis-3D ; Kineis-3E ; Kineis-3A ;  |
| 2024-09-20 | nsf | 61389 | Electron : Kinéis Mission II : LC-1A : 18 September 2024 (23:00 UTC) | Kineis Killed the RadIOT ; Kineis 3A-3E ; Kineis-3C ; Kineis-3D ; Kineis-3E ; Kineis-3A ;  |
| 2024-09-20 | nsf | 61389 | SCRUB: Electron : Kinéis Mission II : LC-1A : 18 September 2024 (23:01 UTC) | Kineis Killed the RadIOT ; Kineis 3A-3E ; Kineis-3C ; Kineis-3D ; Kineis-3E ; Kineis-3A ;  |
| 2024-09-20 | nsf | 61389 | Electron : Kinéis Mission II : LC-1A : 20 September 2024 (23:01 UTC) | Kineis Killed the RadIOT ; Kineis 3A-3E ; Kineis-3C ; Kineis-3D ; Kineis-3E ; Kineis-3A ;  |
| 2024-11-09 | nsf | 59884 | Zhuzhou x 4 - ? - Jiuquan - November, 2024 | PIESAT-2 ; PIESAT-2 ; Zhongyuan-2 ; Hebi-4 ; Hebi-5 ; Hebi-6 |
| 2024-11-30 | nsf | 60438 | Maiden - CZ-12 - Hainan - 2024 | SITS ; WHJSW 05 ; JSW-03 ; Xingwang Jishu SW 05-01 |
| 2024-11-30 | nsf | 60438 | Maiden - CZ-12 - Hainan - July, 2024 | SITS ; WHJSW 05 ; JSW-03 ; Xingwang Jishu SW 05-01 |
| 2024-11-30 | nsf | 60438 | Maiden - CZ-12 - Hainan - August 28?, 2024 | SITS ; WHJSW 05 ; JSW-03 ; Xingwang Jishu SW 05-01 |
| 2024-11-30 | nsf | 60438 | Maiden - CZ-12 - Hainan - September 15, 2024 | SITS ; WHJSW 05 ; JSW-03 ; Xingwang Jishu SW 05-01 |
| 2024-11-30 | nsf | 60438 | Maiden - CZ-12 - Hainan - 4Q, 2024 | SITS ; WHJSW 05 ; JSW-03 ; Xingwang Jishu SW 05-01 |
| 2024-11-30 | nsf | 60438 | Maiden - CZ-12 - Hainan - Nov-Dec, 2024 | SITS ; WHJSW 05 ; JSW-03 ; Xingwang Jishu SW 05-01 |
| 2024-11-30 | nsf | 60438 | Maiden - CZ-12 - Hainan - November 30, 2024 (~13:20 UTC) | SITS ; WHJSW 05 ; JSW-03 ; Xingwang Jishu SW 05-01 |
| 2024-11-30 | nsf | 60438 | Maiden - CZ-12 - Hainan - Nov-Dec, 2024 | SITS ; WHJSW 05 ; JSW-03 ; Xingwang Jishu SW 05-01 |
| 2024-11-30 | nsf | 60438 | Maiden - CZ-12 - Hainan - November 30, 2024 (~13:30 UTC) | SITS ; WHJSW 05 ; JSW-03 ; Xingwang Jishu SW 05-01 |
| 2024-11-30 | nsf | 60438 | Maiden - CZ-12 - Hainan - November 30, 2024 (~14:25 UTC) | SITS ; WHJSW 05 ; JSW-03 ; Xingwang Jishu SW 05-01 |
| 2024-12-05 | nsf | 51661 | ESA - Sentinel-1C updates | Sentinel-1C ; Sentinel-1C ; Sentinel-1C |
| 2024-12-05 | nsf | 51661 | ESA - Sentinel-1C updates & discussion | Sentinel-1C ; Sentinel-1C ; Sentinel-1C |
| 2024-12-29 | nsf | 56128 | SpaceX F9 : ABORT: Astranis Block 2 : CCSFS SLC-40 : 20/21 Dec 2024 05:00 UTC | Astranis ; Astranis ; UtilitySat ; NuView Alpha ; AGILA ; NuView Bravo |
| 2024-12-30 | nsf | 42851 | ISRO Orbital Rendezvous & Docking Experiment | SPADEX ; SPADEX ; SPADEX-A ; SPADEX-B ; POEM-4 |
| 2025-01-16 | nsf | 61459 | New Glenn : 1st flight : Blue Ring tech : CCSFS SLC-36B : NET Nov 2024 | Blue Ring Pathfinder ; DS-1 ; Blue Ring Pathfinder |
| 2025-01-16 | nsf | 61459 | New Glenn : 1st flight : Blue Ring tech : CCSFS SLC-36B : NET December 2024 | Blue Ring Pathfinder ; DS-1 ; Blue Ring Pathfinder |
| 2025-01-16 | nsf | 61459 | New Glenn : 1st flight : Blue Ring tech : CCSFS SLC-36B : NET December 2024 | Blue Ring Pathfinder ; DS-1 ; Blue Ring Pathfinder |
| 2025-01-16 | nsf | 61459 | New Glenn : 1st flight : Blue Ring tech : CCSFS SLC-36B : NET January 2025 | Blue Ring Pathfinder ; DS-1 ; Blue Ring Pathfinder |
| 2025-02-27 | nsf | 53795 | SpaceX F9: Intuitive Machines IM-3 : 2025 | IM-2 ; IM-2/Odin/LTB/CGEO-1 ; IM-2 Athena ; Chimera GEO 1 ; Lunar Trailblazer ; Odin |
| 2025-05-28 | nsf | 47991 | Possible Chinese Asteroid Mission | Tianwen-2 ; Tianwen-2 ; Tianwen-2 |
| 2025-07-29 | nsf | 60477 | Gilmour Space Eris flight 1 : Bowen Spaceport : NET 2025 | Test ; Test |
| 2025-07-29 | nsf | 60477 | Gilmour Space Eris flight 1 : Bowen Spaceport : NET June 2025 | Test ; Test |
| 2025-07-30 | nsf | 32478 | ISRO-NASA Joint Satellite Project | NISAR ; NISAR ; NISAR |
| 2025-08-08 | nsf | 62946 | Jili 04A-K - Jielong-3 - Yellow Sea - August 8, 2025 (~16:30 UTC) | Gili 04 zu 01-11 ; Gili 04 zu 01-11 ; Geely Xingzuo 04 zu 01 xing ; Geely Xingzuo 04 zu 02 |
| 2025-08-08 | nsf | 62946 | Jili 04A-K - Jielong-3 - Yellow Sea - August 8, 2025 (16:33 UTC) | Gili 04 zu 01-11 ; Gili 04 zu 01-11 ; Geely Xingzuo 04 zu 01 xing ; Geely Xingzuo 04 zu 02 |
| 2025-12-13 | nsf | 62232 | Dier-4 (B300-L2) - ? - ? - July, 2025 | Dier-5/Xiwang-5-2 ; Dier-5/Xiwang-5-2 ; Xi Wang 5-2 ; Dier-5 |
| 2025-12-13 | nsf | 62232 | Dier-4 (B300-L022) - ? - ? - August, 2025 | Dier-5/Xiwang-5-2 ; Dier-5/Xiwang-5-2 ; Xi Wang 5-2 ; Dier-5 |
| 2025-12-13 | nsf | 62232 | Dier-4 (B300-L02) - ? - ? - August, 2025 | Dier-5/Xiwang-5-2 ; Dier-5/Xiwang-5-2 ; Xi Wang 5-2 ; Dier-5 |
| 2026-01-12 | nsf | 59073 | PSLV-DL C62 : EOS-N1 and others : FLP : NET 25 December 2025 | EOS-N1 ; PSLV Rideshare 20 |
| 2026-01-12 | nsf | 59073 | PSLV-DL C62 : EOS-N1 and others : FLP : 31 December 2025 (NET 04:15 UTC) | EOS-N1 ; PSLV Rideshare 20 |
| 2026-01-12 | nsf | 59073 | PSLV-DL C62 : EOS-N1 and others : FLP : 10 January 2026 (NET 04:15 UTC) | EOS-N1 ; PSLV Rideshare 20 |
| 2026-01-12 | nsf | 59073 | PSLV-DL C62 : EOS-N1 and others : FLP : 12 January 2026 (04:47 UTC) | EOS-N1 ; PSLV Rideshare 20 |
| 2026-01-12 | nsf | 59073 | PSLV-DL C62 : EOS-N1 and others : FLP : 12 January 2026 (04:48 UTC) | EOS-N1 ; PSLV Rideshare 20 |
| 2026-03-05 | nsf | 64035 | Space One KAIROS LV third launch - NET February 25, 2026 (02:00 UTC) | Tatara-1R |
| 2026-03-05 | nsf | 64035 | Space One KAIROS LV third launch - NET March 4, 2026 (02:00 UTC) | Tatara-1R |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Return to Flight TBA : VSFB SLC-2W : NET Q1 2026 | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : 18/19 February 2026 00:50 UTC | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : 20/21 February 2026 00:20 UTC | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : 27/28 February 2026 00:50 UTC | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : 28 Feb/1 March 2026 00:50 UTC | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : 1/2 March 2026 (00:50 UTC) | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : 1/2 March 2026 (02:43 UTC) | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : TBD March 2026 (00:50 UTC) | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : NET 9/10 March 2026 00:50 UTC | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : 9/10 March 2026 (00:50 UTC) | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : NET 10/11 March 2026 00:50 UTC | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : 10/11 March 2026 (00:50 UTC) | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | SCRUB: Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : 11 March 2026 00:50 UTC | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-03-12 | nsf | 61069 | Firefly Alpha FLTA007 : Ret to Fl : VSFB SLC-2W : 11/12 March 2026 (00:50 UTC) | Stairway To Seven ; LM-400 Tech Demo ; ICOR SV |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FMs 2-5 : Florida : NET September 2025 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FMs 2-5 : Florida : NET Q4 2025 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FMs 2-5 : Florida : NET Q4 2025 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FM 2 : Florida : NET Q4 2025 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FM 2 : Florida : NET Q1 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FM 2 : Florida : NET Q1 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FM 2 : Florida : NET Q1 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FM 2 : Florida : NET Q1 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FM 2 : Florida : NET January 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FM 2 : Florida : NET January 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FM 2 : Florida : NET January 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | SpaceX F9 : BlueBird Block 2 FM 2 : CCSFS SLC-40 : NET January 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - CCSFS SLC36 - 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - CCSFS SLC36 - NET late February 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - CCSFS SLC36 - NET March 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - CCSFS SLC36 - NET 10 April 2026 | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - NET 12 April 2026 (10:45 UTC) | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - NET 14 April 2026 (10:45 UTC) | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - NET 16 April 2026 (10:45 UTC) | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - NET 17 April 2026 (10:45 UTC) | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - NET 18 April 2026 (10:45 UTC) | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - NET 19 April 2026 (10:45 UTC) | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-19 | nsf | 62873 | New Glenn Flt 3 - BlueBird Block 2 FM2 - 19 April 2026 (10:45 UTC) | SpaceMobile-007 ; SpaceMobile-007 ; SpaceMobile-007 |
| 2026-04-30 | nsf | 63657 | Soyuz-5 - GMM - Baikonur - NET Q2 2026/TBD (TBD UTC) | GMM ; GMM |
| 2026-04-30 | nsf | 63657 | Soyuz-5 - GMM - Baikonur - 27 March 2026 (11:00 UTC) | GMM ; GMM |
| 2026-04-30 | nsf | 63657 | Soyuz-5 - GMM - Baikonur - 2 April 2026 (11:00 UTC) | GMM ; GMM |
| 2026-04-30 | nsf | 63657 | Soyuz-5 - GMM - Baikonur - NET Q2 2026/TBD (TBD UTC) | GMM ; GMM |
| 2026-04-30 | nsf | 63657 | Soyuz-5 - GMM - Baikonur - NET 26 April 2026 (11:00 UTC) | GMM ; GMM |
| 2026-04-30 | nsf | 63657 | Soyuz-5 - GMM - Baikonur - NET TBD April 2026 (11:00 UTC) | GMM ; GMM |
| 2026-04-30 | nsf | 63657 | Soyuz-5 - GMM - Baikonur - NET 29? April 2026 (11:00 UTC) | GMM ; GMM |
| 2026-06-01 | nsf | 64209 | Inaugural flight - CZ-12B - HCSLS - NET Late January/March | Qianfan 08 ; Qianfan ; Qianfan Xingzuo 10-01 ; Qianfan Xingzuo 10-02 |
| 2026-06-01 | nsf | 64209 | Inaugural flight - CZ-12B - JSLC - NET Late January/March | Qianfan 08 ; Qianfan ; Qianfan Xingzuo 10-01 ; Qianfan Xingzuo 10-02 |
| 2026-06-01 | nsf | 64209 | Inaugural flight - CZ-12B - JSLC - NET March | Qianfan 08 ; Qianfan ; Qianfan Xingzuo 10-01 ; Qianfan Xingzuo 10-02 |
| 2026-06-01 | nsf | 64209 | Inaugural flight - CZ-12B - JSLC - 2026 | Qianfan 08 ; Qianfan ; Qianfan Xingzuo 10-01 ; Qianfan Xingzuo 10-02 |

## Tables: with the repeat-area call

### Where the repeat areas make a call

| launches | n | repeat areas right | with claims right | gain, points (95% range) | Brier without / with | Brier gain (95% range) |
|---|---|---|---|---|---|---|
| at lift-off: every repeat-area call | 148 | 116/148 (78%) | 120/148 (81%) | +3 (+1 to +6) | 0.177 / 0.134 | +0.042 (+0.026 to +0.062) |
| at lift-off: those with a claim too | 80 | 74/80 (92%) | 78/80 (98%) | +5 (+1 to +11) | 0.117 / 0.039 | +0.078 (+0.054 to +0.106) |
| 1 d: every repeat-area call | 148 | 116/148 (78%) | 120/148 (81%) | +3 (+0 to +6) | 0.177 / 0.134 | +0.043 (+0.023 to +0.066) |
| 1 d: those with a claim too | 78 | 72/78 (92%) | 76/78 (97%) | +5 (+0 to +12) | 0.117 / 0.036 | +0.081 (+0.047 to +0.118) |
| 3 d: every repeat-area call | 148 | 116/148 (78%) | 119/148 (80%) | +2 (-1 to +5) | 0.177 / 0.137 | +0.040 (+0.019 to +0.063) |
| 3 d: those with a claim too | 72 | 67/72 (93%) | 70/72 (97%) | +4 (-1 to +11) | 0.116 / 0.034 | +0.082 (+0.046 to +0.123) |
| 7 d: every repeat-area call | 148 | 116/148 (78%) | 118/148 (80%) | +1 (-3 to +5) | 0.177 / 0.140 | +0.036 (+0.010 to +0.063) |
| 7 d: those with a claim too | 61 | 57/61 (93%) | 59/61 (97%) | +3 (-7 to +12) | 0.113 / 0.025 | +0.088 (+0.032 to +0.132) |
| 1 d, titles with a sure time only | 72 | 66/72 (92%) | 70/72 (97%) | +6 (-1 to +13) | 0.120 / 0.034 | +0.086 (+0.048 to +0.128) |

One day ahead the two name the same series on 72 launches, right on 71; different ones on 6, where the claim was right on 5 and the repeat areas on 1.

| launch | site | repeat areas said | claim said | flew |
|---|---|---|---|---|
| 2015-10-07 | Jiuquan | Gaofen | Jilin-1 (stated) | Jilin-1 |
| 2016-11-22 | Xichang | BeiDou | Tianlian (stated) | Tianlian |
| 2021-03-30 | Jiuquan | Yaogan | Gaofen (stated) | Gaofen |
| 2022-12-29 | Xichang | Shiyan | BeiDou (guessed) | Shiyan |
| 2023-07-22 | Jiuquan | Tianmu-1 | Xingshidai (stated) | Xingshidai |
| 2024-03-23 | Baikonur | Progress | Soyuz MS (stated) | Soyuz MS |

### Where the repeat areas make no call: the claim against the base rate

| launches | n | base rate right | with claims right | gain, points (95% range) | Brier without / with | Brier gain (95% range) |
|---|---|---|---|---|---|---|
| at lift-off: all but Starlink | 368 | 141/368 (38%) | 341/368 (93%) | +54 (+48 to +61) | 0.227 / 0.066 | +0.161 (+0.122 to +0.198) |
| at lift-off: China | 212 | 61/212 (29%) | 188/212 (89%) | +60 (+52 to +67) | 0.231 / 0.097 | +0.134 (+0.079 to +0.189) |
| 1 d: all but Starlink | 357 | 141/357 (39%) | 324/357 (91%) | +51 (+45 to +58) | 0.221 / 0.082 | +0.139 (+0.099 to +0.180) |
| 1 d: China | 203 | 59/203 (29%) | 174/203 (86%) | +57 (+49 to +64) | 0.224 / 0.123 | +0.101 (+0.040 to +0.166) |
| 3 d: all but Starlink | 339 | 134/339 (40%) | 308/339 (91%) | +51 (+44 to +58) | 0.227 / 0.082 | +0.145 (+0.106 to +0.187) |
| 3 d: China | 190 | 55/190 (29%) | 163/190 (86%) | +57 (+48 to +65) | 0.231 / 0.123 | +0.109 (+0.046 to +0.174) |
| 7 d: all but Starlink | 293 | 117/293 (40%) | 271/293 (92%) | +53 (+45 to +60) | 0.235 / 0.069 | +0.166 (+0.123 to +0.207) |
| 7 d: China | 152 | 45/152 (30%) | 134/152 (88%) | +59 (+48 to +68) | 0.241 / 0.106 | +0.136 (+0.059 to +0.208) |
| 1 d: all but Starlink and unnamed Kosmos | 325 | 116/325 (36%) | 293/325 (90%) | +54 (+48 to +61) | 0.231 / 0.086 | +0.145 (+0.100 to +0.191) |

### China, by what the claim rested on, one day ahead

| no repeat-area call; the claim was | n | base rate right | claim right | gain, points (95% range) | Brier over every series, without / with | Brier gain (95% range) |
|---|---|---|---|---|---|---|
| all | 203 | 59/203 (29%) | 174/203 (86%) | +57 (+49 to +64) | 0.90 / 0.27 | +0.64 (+0.53 to +0.75) |
| announced | 56 | 11/56 (20%) | 51/56 (91%) | +71 (+56 to +84) | 0.99 / 0.18 | +0.81 (+0.63 to +0.99) |
| reported | 78 | 24/78 (31%) | 69/78 (88%) | +58 (+47 to +69) | 0.91 / 0.23 | +0.68 (+0.50 to +0.88) |
| worked out | 18 | 6/18 (33%) | 12/18 (67%) | +33 (+14 to +60) | 0.78 / 0.60 | +0.18 (-0.14 to +0.58) |
| not stated | 31 | 10/31 (32%) | 22/31 (71%) | +39 (+12 to +62) | 0.85 / 0.47 | +0.37 (+0.14 to +0.57) |
| reported or worked out | 96 | 30/96 (31%) | 81/96 (84%) | +53 (+42 to +64) | 0.89 / 0.30 | +0.59 (+0.41 to +0.78) |
| named after a title that said unknown | 34 | 7/34 (21%) | 26/34 (76%) | +56 (+38 to +72) | 0.95 / 0.44 | +0.52 (+0.22 to +0.82) |
| marked as a guess | 24 | 6/24 (25%) | 15/24 (62%) | +38 (+12 to +62) | 0.84 / 0.57 | +0.27 (-0.03 to +0.56) |
| a military launch, however claimed | 54 | 21/54 (39%) | 46/54 (85%) | +46 (+28 to +64) | 0.77 / 0.28 | +0.49 (+0.29 to +0.72) |
| a military launch, reported or worked out | 40 | 17/40 (42%) | 34/40 (85%) | +42 (+26 to +60) | 0.71 / 0.29 | +0.41 (+0.17 to +0.68) |

| a repeat-area call; the claim was | n | repeat areas right | claim right | gain, points (95% range) | Brier over every series, without / with | Brier gain (95% range) |
|---|---|---|---|---|---|---|
| all | 64 | 59/64 (92%) | 62/64 (97%) | +5 (-2 to +12) | 0.23 / 0.11 | +0.12 (+0.02 to +0.22) |
| announced | 5 | 3/5 (60%) | 5/5 (100%) | too few | 0.70 / 0.01 | too few |
| reported | 16 | 14/16 (88%) | 15/16 (94%) | +6 (+0 to +25) | 0.30 / 0.13 | +0.17 (+0.07 to +0.41) |
| worked out | 13 | 13/13 (100%) | 12/13 (92%) | -8 (-19 to +0) | 0.13 / 0.20 | -0.08 (-0.27 to +0.14) |
| not stated | 18 | 17/18 (94%) | 18/18 (100%) | +6 (+0 to +19) | 0.18 / 0.11 | +0.07 (-0.02 to +0.25) |
| reported or worked out | 29 | 27/29 (93%) | 27/29 (93%) | +0 (-8 to +12) | 0.22 / 0.16 | +0.06 (-0.07 to +0.23) |
| named after a title that said unknown | 11 | 9/11 (82%) | 9/11 (82%) | +0 (-17 to +33) | 0.34 / 0.36 | -0.02 (-0.25 to +0.46) |
| marked as a guess | 10 | 10/10 (100%) | 9/10 (90%) | -10 (-21 to +0) | 0.11 / 0.24 | -0.13 (-0.26 to +0.07) |
| a military launch, however claimed | 18 | 16/18 (89%) | 17/18 (94%) | +6 (+0 to +18) | 0.27 / 0.17 | +0.10 (-0.02 to +0.25) |
| a military launch, reported or worked out | 15 | 14/15 (93%) | 14/15 (93%) | +0 (+0 to +0) | 0.21 / 0.18 | +0.03 (-0.03 to +0.11) |

| series claims, one day ahead, China | right | 95% range |
|---|---|---|
| announced | 56/61 (92%) | 82 to 97% |
| reported | 84/94 (89%) | 81 to 95% |
| worked out | 24/31 (77%) | 59 to 90% |
| not stated | 40/49 (82%) | 68 to 91% |
| reported or worked out | 108/125 (86%) | 79 to 92% |
| named after a title that said unknown | 35/45 (78%) | 63 to 89% |
| marked as a guess | 24/34 (71%) | 53 to 85% |
| a military launch, however claimed | 63/72 (88%) | 78 to 94% |
| a military launch, reported or worked out | 48/55 (87%) | 76 to 95% |

### How many launches get a call, 2023 on

| launches | flown | repeat-area call | a series claimed a day ahead | either |
|---|---|---|---|---|
| all but Starlink | 759 | 95/759 (13%) | 130/759 (17%) | 193/759 (25%) |
| China | 324 | 78/324 (24%) | 67/324 (21%) | 121/324 (37%) |

### Rates a claim would carry (Starlink left out)

| days before | firmness | launches | right | 95% range |
|---|---|---|---|---|
| at lift-off | stated | all | 381/400 (95%) | 93 to 97% |
| at lift-off | stated | China | 223/239 (93%) | 89 to 96% |
| at lift-off | guessed | all | 32/42 (76%) | 61 to 88% |
| at lift-off | guessed | China | 29/39 (74%) | 58 to 87% |
| 1 d | stated | all | 367/392 (94%) | 91 to 96% |
| 1 d | stated | China | 212/233 (91%) | 87 to 94% |
| 1 d | guessed | all | 27/37 (73%) | 56 to 86% |
| 1 d | guessed | China | 24/34 (71%) | 53 to 85% |
| 3 d | stated | all | 351/375 (94%) | 91 to 96% |
| 3 d | stated | China | 201/221 (91%) | 86 to 94% |
| 3 d | guessed | all | 21/30 (70%) | 51 to 85% |
| 3 d | guessed | China | 18/27 (67%) | 46 to 83% |
| 7 d | stated | all | 308/324 (95%) | 92 to 97% |
| 7 d | stated | China | 167/179 (93%) | 89 to 96% |
| 7 d | guessed | all | 16/24 (67%) | 45 to 84% |
| 7 d | guessed | China | 13/21 (62%) | 38 to 82% |

Series claims that stood a day ahead and missed:

| launch | site | said | firmness | flew |
|---|---|---|---|---|
| 2013-09-25 | Jiuquan | Shijian | guessed | Not classified (Kuaizhou-1) |
| 2014-09-04 | Jiuquan | Tianhui | stated | Chinese technology (CX-1-04/LQ) |
| 2015-09-14 | Jiuquan | Yaogan | guessed | Gaofen (Gaofen 9) |
| 2015-11-26 | Taiyuan | Gaofen | stated | Yaogan (Yaogan 29) |
| 2016-01-15 | Xichang | Zhongxing (ChinaSat) | stated | Not classified (Belintersat-1) |
| 2016-05-15 | Jiuquan | Gaofen | stated | Yaogan (Yaogan 30) |
| 2016-06-29 | Jiuquan | Yaogan | guessed | Shijian (SJ-16-02) |
| 2017-12-03 | Jiuquan | Yaogan | guessed | PLA owner (GCAT) (Ludi Kancha Weixing 1) |
| 2018-06-27 | Xichang | Yaogan | stated | PLA owner (GCAT) (Xin Jishu Shiyan Shuan) |
| 2019-06-05 | Yellow Sea (sea launch) | Jilin-1 | stated | Gaofen (Jilin/JSW) |
| 2019-10-04 | Taiyuan | Yaogan | guessed | Gaofen (GaoFen 10) |
| 2019-11-27 | Taiyuan | Ziyuan | stated | Gaofen (GaoFen 12) |
| 2019-12-11 | Plesetsk | GLONASS | stated | Kosmos (Russian military) (Kosmos-2544) |
| 2020-01-16 | Jiuquan | GalaxySpace | stated | Not classified (Yinhe 1) |
| 2020-07-10 | Jiuquan | CentiSpace | stated | Gaofen (Jilin Gaofen 02E) |
| 2021-02-04 | Xichang | Tianhui | stated | TJS (TJS 6) |
| 2021-07-06 | Xichang | Tianlian | stated | Not classified (Tian Lian 1-05) |
| 2021-08-24 | Jiuquan | TJS | stated | Test flight (RSW) |
| 2021-12-29 | Xichang | Tiantong | stated | TJS (TJS 9) |
| 2022-03-05 | Xichang | GalaxySpace | stated | Not classified (Yinhe 2-01/06) |
| 2022-08-10 | Taiyuan | Yunyao | stated | Jilin-1 (Jilin-1) |
| 2022-08-24 | Taiyuan | Gaofen | stated | Earth observation (other) (Beijing-3B) |
| 2022-09-26 | Taiyuan | Jilin-1 | stated | Shiyan (Shiyan 16AB/17) |
| 2022-10-29 | Jiuquan | Yaogan | guessed | Shiyan (Shiyan 20C) |
| 2022-11-28 | Plesetsk | GLONASS | stated | Kosmos (Russian military) (Kosmos-2564) |
| 2022-12-16 | Xichang | Shijian | stated | Shiyan (Shiyan-21) |
| 2022-12-29 | Xichang | BeiDou | guessed | Shiyan (Shiyan 10-02) |
| 2023-02-24 | Jiuquan | SuperView | stated | Earth observation (other) (Helusi 1) |
| 2023-03-17 | Xichang | Zhongxing (ChinaSat) | guessed | Gaofen (Gao Fen 13-02) |
| 2023-06-15 | Taiyuan | Jilin-1 | stated | Gaofen (Jilin-1) |
| 2023-06-27 | Vostochny | Meteor-M | stated | Rassvet (Meteor-M No. 2-3) |
| 2024-01-11 | Yellow Sea (sea launch) | Gaofen | guessed | Yunyao (Yunyao-1 18-20) |
| 2024-05-09 | Xichang | Shiyan | stated | Zhihui Tianwang (Zhuhui Tianwang 1-01) |
| 2024-12-03 | Xichang | Zhihui Tianwang | guessed | TJS (TJS 13) |
| 2025-09-13 | Plesetsk | Kosmos (Russian military) | stated | GLONASS (Kosmos-2595/2596) |
