# Expected liftoff: a listed time against the window band (23 Dec 2026)

Launch's expected liftoff is a band: the closure window's opening plus the middle half of the site's past times from
opening to liftoff. Where the schedule lists the launch to the minute or second, that time is a rival. This note counts how
good each is, by hours to liftoff.

## Method

- **Listed time, from notes:** Launch Library 2's update notes, Jan 2024 to Nov 2026 (`history/changelog_retro.json`,
  907 launches). The newest note by then that gives a date and a clock time in UTC. 230 launches have one; 217 of the
  234 in a first count were Falcon launches.
- **Listed time, from listings:** what Launch itself had read from Launch Library 2 by then, since 19 Nov 2026 (release
  `ledger`, `upcoming-store.json`), where the precision was Minute or Second. 19 launches.
- **Band:** for each launch, from the launches of its site before it alone (5 or more), at the opening of the window
  nearest the pad that held liftoff. Picking the window that held liftoff favours the band.

Re-run: `python tools/backtest_liftoff.py --data <dir>`, with `launches.json`, `upcoming-store.json` and `ll2-ledger.json`.

## The listed time alone

| hours ahead | notes: n | median off, min | within 1 min | within 5 | within 30 | listings: n | median off, min | within 1 min | within 5 | within 30 |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 230 | 0.4 | 195 | 197 | 202 | 19 | 0.0 | 15 | 16 | 19 |
| 1 | 226 | 0.5 | 178 | 182 | 195 | 19 | 0.0 | 13 | 14 | 18 |
| 2 | 218 | 0.7 | 145 | 157 | 173 | 19 | 0.0 | 13 | 14 | 18 |
| 3 | 214 | 0.8 | 117 | 134 | 161 | 19 | 0.8 | 11 | 11 | 15 |
| 6 | 202 | 9.6 | 76 | 92 | 124 | 19 | 0.8 | 11 | 11 | 14 |
| 12 | 194 | 28.2 | 49 | 68 | 97 | 19 | 13.9 | 7 | 8 | 12 |
| 24 | 153 | 128.8 | 7 | 10 | 33 | 18 | 94.0 | 4 | 5 | 8 |
| 72 | 116 | 180.6 | 1 | 4 | 18 | 16 | 276.5 | 3 | 3 | 5 |

## The band alone

| site | n | median off, min | within 5 min | within 30 | band hits | median width, min |
|---|---|---|---|---|---|---|
| Cape Canaveral | 73 | 23.5 | 23 | 44 | 31 | 20.5 |
| Kennedy (KSC) | 30 | 9.3 | 10 | 23 | 17 | 35.7 |
| Wallops | 4 | 27.8 | 0 | 2 | 0 | 19.5 |
| Jiuquan | 35 | 1.0 | 32 | 34 | 25 | 3.0 |
| Taiyuan | 16 | 1.0 | 14 | 16 | 13 | 1.5 |
| Xichang | 11 | 1.0 | 9 | 11 | 9 | 3.0 |

Wenchang and the Yellow Sea have one launch each. Vandenberg, Starbase and Mahia have no band.

## Both on the same launches

Only 9 launches have both, all Falcon 9 from Florida.

| hours ahead | from notes: listed nearer / band nearer | from listings: listed nearer / band nearer |
|---|---|---|
| 0 | 4 / 2 | 3 / 0 |
| 1 | 4 / 2 | 3 / 0 |
| 2 | 4 / 2 | 3 / 0 |
| 3 | 2 / 3 | 2 / 1 |
| 6 | 1 / 3 | 2 / 1 |
| 12 | 1 / 3 | 2 / 1 |
| 24 | 0 / 3 | 2 / 1 |

At 2 hours, with the listed time inside the closure's window, it was nearer in 7 of 8.

Beside the band's whole record from Florida (33 of 103 within 5 minutes), notes from Florida 2 hours ahead were within 5
minutes in 34 of 57 launches in 2024 and 2025, and in 35 of 41 in 2026. At 3 hours the paired count is even.

## What follows

- **With 2 hours or less to go**, a time listed to the minute or second is the better figure for launches from the US. The
  launch's card shows it first, From the schedule, with Launch's own band beside it.
- **Further ahead the band stays.** A day ahead the listing was within 30 minutes in 33 of 153.
- **China:** the stored listings from China are to the hour bar one, and the band is a minute off at the median, so nothing
  changes there.
- The band, its frozen readings and its hit rule are unchanged. A copied listing is never scored as Launch's own hit.

## The orbit plane: not changed

The plane row takes its liftoff from the same band, and a minute of liftoff is a minute of node. Only three keys can give a
plane (`history/node_cal.json`): Taiyuan's two, where listings are to the hour, and Electron from Mahia, which has no band and
so no plane row. The listed time could give Mahia one, but its three stored listings were 10 minutes off at the
median at liftoff and 31 minutes off 6 hours ahead, against a node hit rule of a few minutes. Three launches are too few to
build on.

## What it cannot show

The paired count is 9 launches of one vehicle. A note can be older than a change nobody wrote up. The 2-hour limit was
chosen on these launches; the 2026 notes agree with it but were seen. Launches whose notes give a time may be better
followed than the rest.
