# One launch's areas in bearing from its pad (launch-1.22)

`tools/backtest_together.py`, run 15 Dec 2026 on `history/nfc.json` (NotamForChina, pinned) and `history/timing.json`.

A closure with no listed launch names a site only where every area fits a launch from it (`launch/unlisted.py`
`fits()`). Distance alone cannot say so: 300 of 388 launches from Jiuquan, Xichang, Taiyuan and Wenchang had an area
more than 450 NM from the pad. Their areas run downrange along one heading instead, so the test is the spread of
bearings from the pad to the centres of the areas more than 50 NM from it (nearer ones are pad closures, at any bearing).

| Launches with two or more such areas | 50% | 90% | 95% | 99% | Widest |
|---|---|---|---|---|---|
| 239 | 0.6 deg | 5.0 deg | 7.5 deg | 33.9 deg | 42.6 deg |

The widest five are Jiuquan launches whose areas lie east and south-east of the pad (42.6, 33.9, 33.9, 33.9 and 26.4
degrees). None passes 90 degrees, the limit `SPAN_DEG` sets.

The case that led to it: A6508/26 and A6509/26 (ZLHW) and A6511/26 (ZWUQ), issued 09:05 to 09:10Z 14 Dec 2026 with the
same two windows, lie at 137 degrees 85 NM, 104 degrees 245 NM and 262 degrees 542 NM from Jiuquan: 158 degrees apart.

Areas are left out when they have fewer than 3 points or reach more than 300 NM from their own centre (FIR
boundaries and whole regions in the source).
