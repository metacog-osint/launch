# Sea and coastal warnings and their launches

`tools/backtest_sea.py`, run 18 Dec 2026 on `history/sea_warnings.json` (warnings that name rocket launching, missile
firing or falling rocket parts, from archived issues of the Russian Notices to Mariners and from archived forum pages)
and `history/ledger.json` (GCAT's launch times, sites and kinds, combat launches left out).

The question: when `launch/seawarn.py` joins a warning to a launch by time and distance, how often is that chance? The
same warnings are joined again with every window moved by 7, 14, 21, 28, 35 and 42 days, earlier and later. No moved
warning is about the launch it meets, so what still joins, averaged over the twelve moves, is what chance gives.

## With the rules in use

| Warning names | Launch | Joined | Joined by chance |
|---|---|---|---|
| falling rocket parts or space debris | orbital | 66 | 4.8 |
| missile firing | missile or suborbital | 17 | 2.7 |
| rocket launching | missile or suborbital | 26 | 3.6 |
| rocket launching | orbital | 484 | 37.9 |
| all | | 593 | 49.0 |

## A site's own areas and launches known only to the day (launch-1.59)

Run 22 Dec 2026 on the rebuilt store (3,477 warnings: SeeSat-L's 106 and one transcribed warning added). Two launches
GCAT dates to the day with no time, 2015-S79 and 2020-S47, had warnings over Plesetsk's own downrange areas that
joined nothing: the join skipped every untimed launch, and missile firing reached only 300 NM.

| Rules | Joined | Joined by chance |
|---|---|---|
| before, on the store as it was (3,410 warnings) | 594 | 49.1 |
| before, on the rebuilt store | 606 | 49.2 |
| launch-1.59, on the rebuilt store | 612 | 50.6 |

With launch-1.59, by how the join was made:

| Joined how | Joined | Joined by chance |
|---|---|---|
| launch known to the day, in a place of its site | 6 | 0.8 |
| launch timed | 589 | 47.2 |
| launch timed, in a place of its site | 17 | 2.5 |

A launch known to the day joining any warning in reach was mostly chance (10 joined, 7.2 by chance), so a day-only
launch joins only a warning over one of its own site's places. The six joins the new rules add came with 1.4 more by
chance: about 1 in 4, weaker than the 1 in 12 overall. They are NAVAREA XX 175/20, 178/20 and 182/20 on 2020-S47,
NAVAREA XX 198/15 and COASTAL WARNING MURMANSK 373/15 on 2015-S79, and NAVAREA XX 19/22 on the Yars 2022-S15, all
three launches from Plesetsk known only to the day; none was dropped. NAVAREA XX 168/20 (eight daily windows, 56 h in
all) stays past the 48 h limit, and NAVAREA XX 64/21 and 65/21 (29 May 2021) have no GCAT launch that day.

## Why only the first window counts outside Russia

US warnings name a launch day and several backup days. With every window allowed (and 2 h either side), the same test
gave:

| The launch flew in | Joined | Joined by chance |
|---|---|---|
| the warning's first window | 513 | 60.4 |
| a later window | 421 | 274.8 |

Most of the later-window matches were other launches from the same range. A warning with a launch near it only in a later
window joins none and gets no record; the index counts them (`counts.sea.later`). Russian warnings keep all their
windows and 2 h either side: 77 joined against 9.1 by chance.

## What this does not show

- The limits were chosen on these same warnings, so the table is likely somewhat better than new warnings would do.
- It says nothing about launches a warning was missed for. The sources are samples: the Russian issues held are mostly
  from 2015 to 2017, and the forum pages quote what members chose to quote.
- Warnings of missile and gunnery firing matched launches no more often than chance, so they join nothing and are not on
  the page.
- Moving windows by whole weeks keeps the hour of day, so a range that launches at a set hour raises the chance figure.

## SeeSat-L 2014-2019 warning messages complete (24 Dec 2026)

The remaining SeeSat-L messages for 2014 to 2019 that carry a warning were read from the Internet Archive and the store
rebuilt (3,574 warnings, 152 from SeeSat-L). `tools/backtest_sea.py` on the rebuilt store:

| Rules | Joined | Joined by chance |
|---|---|---|
| launch-1.59, on the rebuilt store | 637 | 50.8 |

By how the join was made: launch known to the day, in a place of its site, 6 (0.8 by chance); launch timed, 614 (47.4);
launch timed, in a place of its site, 17 (2.5).

## NGA warnings Cordon kept (26 Dec 2026)

Cordon keeps every NGA navigational warning it reads in an append-only file (`data/navarea_history.jsonl`, never pruned,
read from 31 Oct 2026; 1,525 warnings, 127 of them naming a rocket, missile or falling parts). NGA's own lists drop a
warning once it is cancelled, so a warning in force for two or three days is otherwise gone before it can be read.
`launch.py seawarn --nga FILE --nga-only` adds those 127 to the stored warnings (`seawarn.add_nga()`), each with when
Cordon first read it and when it read it gone (`nga`). Cordon's runs come about twice a day on most days, with gaps of up
to three days (18 to 21 Dec), so a warning that began and ended inside a gap is still missed.
`tools/backtest_sea.py` on the store before and after:

| Store | Joined | Joined by chance |
|---|---|---|
| 3,574 warnings, before | 637 | 50.8 |
| 3,701 warnings, with Cordon's NGA history | 643 | 51.1 |

The six added joins are falling parts over orbital launches (4), rocket launching (2: one orbital, one not), and missile
firing none. A new warning joins a launch only when it falls in the 31 Oct to 25 Dec span the history covers.

