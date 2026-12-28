# Uncertainty cones for estimated paths (launch-1.62, 23 Dec 2026)

The Live map draws each scheduled launch's estimated path inside a cone: a faint wedge from the pad, in the launch's
country colour, whose half-angle is how far past estimates of the same kind were off. A tight cone is an estimate of a
kind that has been near the flown path; a wide one is a kind that often has not. Widths are in
`history/path_cones.json`, made by `tools/backtest_cones.py` from stored copies of `data/launches.json` and
`data/scores.json` generated 2026-12-23T05:17Z (`launch/cones.py` has the kinds and the rule).

```
python tools/backtest_cones.py LAUNCHES.json SCORES.json --write
```

Each width is the error that 80% of the back-tested estimates of that kind fell within, rounded up to the whole degree,
between 2 and 60 degrees. A kind with fewer than 8 back-tested estimates takes the widest measured width, and its card
says it is too few to measure.

| Kind | What sets the path | n | Median error | Cone, either side |
|---|---|---|---|---|
| areas | through its live closure areas | 17 | 1.5° | 9° |
| orbit | the listed orbit or inclination, no closure area on it | 651 | 3.4° | 9° |
| vehicle | the vehicle's last launch from the pad (weak) | 60 | 21.7° | 55° |
| corridor | the site's most-used charted corridor (weak) | 10 | 24.0° | 48° |
| site | the bearing flown most from the pad (weak) | 15 | 13.1° | 48° |
| nearby | the nearest site of the same country (weak) | 8 | 48.8° | 60° |
| unlisted | a closure with no listed launch | 0 | | 60° (widest; not measured) |

How each was measured:

- **areas:** the scored live paths through closure areas (`scores.json`, key `path`): the path's heading at its end
  against the heading the flown inclination gives there, the rule the scores use. 13 of the 17 ended within the 9 degree
  cone. History's own paths were drawn with the flown inclination, so they cannot test this kind.
- **orbit:** each flown launch to orbit since 2016 with a GCAT inclination and a path its closure areas drew, read
  again from that inclination alone with no closure area (`catalog.infer_path()`): its first bearing from the pad
  against the area-drawn path's.
- **vehicle, corridor, site, nearby:** the back-test of the path from flown history (`tools/backtest_fallback.py`,
  [flown-fallback.md](flown-fallback.md)), first bearing from the pad against the launch's own path's, by the kind of
  fallback taken.

The first bearing tells a north-going path from a south-going one, and the cone is drawn from the pad, so it is the
measure wherever history can give it. A cone with half-angle d has, at s nautical miles along the path, the half-width
of a great circle d degrees off: asin(sin(s/R) sin d); at 1,500 NM a 9 degree cone is about 227 NM either side.

On the copy above, 14 scheduled launches had a path: 7 through closure areas, 5 from the listed orbit, 2 from the
vehicle's last launch.

## What it cannot show

- A cone is not a forecast, a hazard area or the ground track. It says how far past estimates of that kind were off; one
  in five fell outside.
- The areas row rests on 17 live readings, a few weeks of them, one site's misses can move it. It will be re-measured as
  scores grow.
- The orbit row takes the flown inclination as the one listed, which favours it: a listing can name the wrong orbit or
  none. The one scored live path of this kind (Vandenberg, 57.4 degrees off) fell outside its cone.
- The fallback rows measure the first bearing; a path that bends (`via`) is widened along its own line, so its cone
  follows the bend rather than fanning from the pad's bearing alone.
- No reading, tie or score uses the cones: they are drawn only.
