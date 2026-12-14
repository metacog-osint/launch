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
