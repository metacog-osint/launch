# Which vehicles share a node offset, and the node's local time (launch-1.17, 14 Dec 2026)

The first scored miss of the orbit plane: the Long March 4B launch from Taiyuan on 11 Dec 2026 (GCAT 2026-280). Its plane
row gave a node at 53.9 to 54.6 degrees; the first element set, carried back to liftoff, has 57.4, a miss of 12.5
minutes of node. Of that, the offset alone accounts for 10.8: it came from a pool of Taiyuan launches to sun-synchronous
orbit with no Long March 4 in it.

## The samples

Samples of `data/node-cal.json`, 14 Dec 2026, 15:46 UTC: 43 launches. The offset is the node reached less the node of the
plane through the pad, in minutes.

| Site and corridor | Family | Offsets |
|---|---|---|
| Taiyuan, sun-synchronous | LM-2C | 6.2 |
| | LM-2D | 7.2, 7.9 |
| | LM-6C | 4.5, 5.6 |
| | LM-4 | **17.0** |
| Jiuquan, 45 degrees | LM-4 | 12.7, 13.7, 13.9 |

## Pools: before and after

| | launch-1.16 | launch-1.17 |
|---|---|---|
| Taiyuan pool | 6 launches, offset 6.7 min | 5 launches (LM-2C, LM-2D, LM-6C), offset 6.2 min |
| Leave-one-out error, median | 1.6 min (6 launches) | 1.6 min (4 launches) |
| Leave-one-out error, largest | 10.8 min | 2.2 min |
| Long March 4 from Taiyuan | the pool's offset, 10.8 min out | no plane row |

Two rules make the difference (`nodetime.pool()`, `nodetime.lookup()`):

1. A family whose median offset stands more than 6 minutes from the other families' together is left out of the pool. Six
   is the spread at which a key is already not used.
2. A pool serves only a family it holds a sample of. Each sample was predicted from the others at its site and
   corridor (3 or more of them): where none of its own family was in the pool, six launches, the errors were 0.6, 0.6,
   1.0, 1.2, 7.4 and 10.8 minutes; where one was, four launches, 1.0 to 2.7. Two of six unseen families were far out,
   and nothing said which beforehand.

The second rule costs rows: LM-2C's one sample can no longer be predicted from the others, and a vehicle new to a
corridor has no plane row until its first element set is in.

## A provisional Long March 4 row, tried and not used

The three Jiuquan samples predict Taiyuan's 17.0 from their median, 13.7: 3.4 minutes out, nearer than the pool but
outside their own range. They are another corridor, and one launch tests nothing. Over the other families with three or
more samples elsewhere, a family's offset at another site or corridor ran from 0.3 to 11.5 minutes out (11 launches) and
lay inside the range of the others in 6. So a width for such a row would be a guess. Long March 4 from Taiyuan gets a
plane row when it has five samples of its own.

## Local time of the node

`local_time_h()` took the Sun's apparent right ascension, so every local time of a node was apparent solar time. Published
ones are mean solar time. The two differ by the equation of time, up to about 16 minutes over the year. It now takes the
mean Sun. The launch above reads 10:30 where it read 10:37. Node errors do not change: they compare nodes, not local times.

What this cannot show: the samples are few, one orbit carried back days or weeks stands for each, and a family can change
its upper-stage profile from one launch to the next.

# Pads beyond the orbit's reach (launch-1.NN, 14 Dec 2026)

An orbit at 142 degrees turns back at 38.0 degrees of latitude. The pad at Taiyuan is at 38.9, so no such plane passes
over it: the vehicle turns onto the orbit after liftoff, and the geometry above gives no node. Until this version these
launches had no plane row.

For them the offset is measured from the plane whose turning point lies on the pad's meridian at liftoff. That plane's
node is the Greenwich sidereal angle plus a constant of the pad, so the reading is, in effect, the node less the
sidereal angle of past launches of the same vehicle on the same corridor, added to the sidereal angle at the expected
liftoff.

Inputs: Launch's History list and Orbit's element sets as published on 14 Dec 2026 (active satellites from CelesTrak;
rocket bodies and debris from Space-Track.org, redistributed by Orbit).

## How many such launches there are

Of 2,178 orbital launches flown since 2012 with an inclination in GCAT, 414 have one lower than the pad's latitude. Most
(386) went to geostationary, medium, lunar or other high orbits, where the inclination GCAT gives is mostly that of the
orbit reached later. In low orbit there are 28:

| Site | Vehicles and launches | Usable samples |
|---|---|---|
| Mahia | Electron 8 | 5 (4 near 38 degrees, 1 at 36.0) |
| Sriharikota | PSLV 5 | 0, flown 2015 to 2024 |
| Taiyuan | LM-6A 4, LM-6 1 | 4 (LM-6A, 142 degrees) |
| Xichang | LM-4 2, LM-3B 1 | 0, over a year old |
| Kennedy and Cape Canaveral | Falcon 9 2, Minotaur 1, Pegasus XL 1 | 0 |
| Uchinoura, Kwajalein | Epsilon 1, SS-520 1, Pegasus XL 1 | 0 |

A usable sample needs an element set close enough to liftoff to be carried back (below). The Long March 6 from Taiyuan
to 38.0 degrees in April 2026 has a set 232 days old and no catalogued stage to check it by.

## Carrying a node back

**The rate.** Until now the node was carried by the J2 term alone. Two published sets of each of 9,388 rocket bodies and
pieces of debris in quiet low orbits, 8 or more days apart (28 Nov and 13 Dec 2026), measure the error. The rate now
holds the second-order terms that SGP4 uses.

| Orbits | Count | J2 alone, degrees in 100 days (median; 90%) | With second-order terms |
|---|---|---|---|
| All | 9,388 | 0.12; 0.16 | 0.02; 0.07 |
| 95 to 102 degrees | 4,470 | 0.13; 0.15 | 0.01; 0.04 |
| 30 to 40 degrees | 59 | 1.14; 1.30 | 0.07; 0.10 |
| 140 to 146 degrees | 13 | 0.74; 0.78 | 0.02; 0.06 |

**The span.** A sample spans 120 days at most, because a satellite that changed its orbit since is carried back wrongly.
Two of the four launches at 142 degrees are 273 and 334 days old. A longer span, up to 365 days, now counts for a launch
beyond reach when a rocket body of the same launch, carried back on its own orbit, gives the same plane within 2
degrees. At 142 degrees the payload's plane and the stage's differ by 0.8 and 1.1 degrees at 334 and 273 days, and by 1.3
and 1.3 at 51 and 16 days, so the old sets carry back no worse than the new ones. Among all launches between 120 and 365
days old the check passes 16: the two above and 14 within reach, with offsets of -5 to +17 minutes. The oddest offsets of
that age (-364, -91, +55 and -32 minutes) are all in launches with no such confirmation.

The longer span is not used within the orbit's reach. Tried there, it gave one key no back-test and another a
single test, 9.4 minutes out.

## The launches, and the back-test

Each launch predicted from the others of its site, vehicle and corridor, in minutes of node (4 to a degree):

| Launch | Days carried | Node at liftoff | Node less sidereal angle | Node against the mean Sun | Offset | Error, left out |
|---|---|---|---|---|---|---|
| Taiyuan, LM-6A, 142: 2026-006 | 334 | 188.4 | 221.3 | 17.0 h | 78.9 | -1.4 |
| 2026-051 | 273 | 235.3 | 221.6 | 16.1 h | 79.8 | -0.5 |
| 2026-240 | 51 | 47.3 | 221.7 | 13.0 h | 80.3 | +0.5 |
| 2026-269 | 16 | 124.4 | 221.7 | 15.9 h | 80.6 | +0.8 |
| Mahia, Electron, 38: 2026-201 | 102 | 71.7 | 269.8 | 18.0 h | 7.9 | +1.6 |
| 2026-217 | 84 | 319.0 | 270.4 | 9.4 h | 10.3 | +4.0 |
| 2026-223 | 78 | 284.0 | 269.4 | 6.6 h | 6.3 | -1.6 |
| 2026-268 | 16 | 339.0 | 269.3 | 6.2 h | 5.7 | -2.2 |

Against plain guesses, the median and largest error in minutes:

| | Taiyuan, LM-6A (4) | Mahia, Electron (4) |
|---|---|---|
| This method | 0.6; 1.4 | 1.9; 4.0 |
| The plane turning back over the pad, no offset | 80; 81 | 7; 10 |
| The same local solar time as the others | 84; 199 | 194; 638 |
| The plane of the launch before (3) | 309; 688 | 220; 451 |

With J2 alone the four at Taiyuan spread over 6.3 minutes (81.0 to 87.3) in place of 1.7, all of it from the carry.

## Is it only that the launches went up at similar hours?

No. If it were, the node would stand as still against the Sun as against the turning Earth. At Taiyuan it ranges over
4.0 hours against the Sun and 1.7 minutes against the sidereal angle; at Mahia over 11.8 hours and 4.6 minutes. The four
planes at Taiyuan are 47, 124, 188 and 235 degrees. What repeats is the ascent: the same turn from the same pad, on a
turning Earth.

**What the method does not say.** The operator chooses the plane, and does so by choosing the hour. The reading turns a
published window into the plane a launch in that window reaches. It does not say which plane will be wanted next,
and without a window it says nothing. A window moved by an hour moves the plane by 15 degrees.

## The range

Four launches are too few for a range of their own: their quartiles would give a band under 2 minutes wide.
The width comes from a larger test. Every launch, at any reach, with two to four others of its own site, vehicle and
corridor was predicted from them, with spans to a year where a stage confirms: 22 launches on 6 keys. The errors were 5.0
minutes or less in 21 and 9.4 in one. Without the launches at Taiyuan the figures are 17 of 18 and the same 5.0. So:

- the band is 5 minutes (1.25 degrees) either side of the median offset, plus the spread of the expected liftoff;
- a key needs four launches, one more than the back-test predicts from. With fewer the reading is not made. Four
  is one below the minimum elsewhere, and is paid for with the wider band;
- families are not pooled: the offset is the vehicle's own turn, and no two families have flown one such corridor.

## Within the orbit's reach

The new rate changes the samples a little. The one usable key, Taiyuan to sun-synchronous orbit, has a leave-one-out
error of 1.7 minutes median and 2.1 largest (4 launches), against 1.6 and 2.1 before. Its offset goes from 6.2 to 7.0.

What this cannot show: eight launches on two corridors are the whole direct test. The vehicle could fly another profile
on the same closure area, and then the offset is another one. A sun-synchronous or other orbit that does pass over the
pad is not read here at all: the inclination decides which rule applies, and an inclination read wrongly near the
limit gives no reading or a wrong one.
