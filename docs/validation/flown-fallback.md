# A path from flown history (launch-1.44, 19 Dec 2026)

A scheduled launch can have no closure area on its path and a listing that gives no heading ("LEO", no inclination, no
station). Before launch-1.44 it took the site's most-used corridor of charted closures, or, at a site with fewer than
three, no path. On the copy of `data/launches.json` generated 2026-12-19T06:03Z, 3 of 17 scheduled launches had none.
Now it takes one from the launches flown before it (`catalog.flown_fallback()`; order in
[predictions.md](../../doctrine/predictions.md#path)).

`python tools/backtest_fallback.py LAUNCHES.json` on that copy: each launch to orbit since 2016 that a listing could leave
with no heading (95), read from the launches flown before it alone.

| | Path given | End within 5 deg | Median end error | Median pad error | Pad within 15 deg |
|---|---|---|---|---|---|
| Before: corridor or none | 26 of 95 | 3 (12%) | 29.3 | 32.7 | 10 (38%) |
| After | 93 of 95 | 25 (27%) | 15.4 | 18.9 | 43 (46%) |
| Before, where both give one | 26 of 26 | 3 (12%) | 29.3 | 32.7 | 10 (38%) |
| After, where both give one | 26 of 26 | 8 (31%) | 14.8 | 16.6 | 13 (50%) |
| After: the vehicle's last launch | 60 of 60 | 19 (32%) | 15.2 | 20.2 | 27 (45%) |
| After: charted corridor | 10 of 10 | 1 (10%) | 20.4 | 24.0 | 5 (50%) |
| After: the pad's usual bearing | 15 of 15 | 2 (13%) | 14.4 | 13.1 | 9 (60%) |
| After: the nearest site | 8 of 8 | 3 (38%) | 27.5 | 48.8 | 2 (25%) |

End error is the rule `data/scores.json` scores paths by; pad error is the first bearing against the launch's own path.

Choices the numbers settled:

- **The vehicle before the corridor.** Where both exist the vehicle's last launch was nearer (the two rows "where both").
  Median pad error by site: Jiuquan 47 to 22 deg (n=9), Xichang 20 to 10 (8), Taiyuan 54 to 53 (3), Wenchang and the
  Hainan commercial site unchanged (2 each), Baikonur 24 to 37 (1) and Plesetsk 34 to 75 (1). The two that got worse are
  one launch each.
- **Sun-synchronous flights left out** when the listing names another orbit. With them in, 18 of 93 ended within 5 deg and
  the median end error was 22.5. Launch Library 2 gave "LEO" for 19 launches GCAT has since listed, and GCAT
  classes none of them as sun-synchronous; it does so for all 5 given "SSO".
- **The same country, within 1,000 NM,** for a pad nothing has flown from. First flights from new pads whose nearest site
  was another country's were 36 to 94 deg off at the end (4 launches): no guide, so such a launch gets a reason instead.

## What it cannot show

- These are guesses. About three in four miss the 5 degrees, so the site calls them weak, draws them as dotted lines and
  gives them no onward ground track, and they tie no closure area to a launch.
- GCAT's orbit class stands in for what a listing said at the time. The launches GCAT calls sun-synchronous are left out
  of the test, so it favours leaving sun-synchronous flights out; the 24 listings above are the check on that.
- The corridors are today's and may hold the tested launch's own closure, which favours the corridor.
- The end error takes the nearer of an orbit's north- and south-going headings; the pad error tells them apart.
- The nearest-site row rests on 8 launches.
