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
