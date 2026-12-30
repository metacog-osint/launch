# Validation

`page-timing.md`: load times and main-thread blocking of the Live and History tabs, measured in headless Chrome.

`inclination.md`: one inclination reading per launch, like-with-like calibration, stage roles (launch-1.12).

`repeat-areas.md`: how often a closure area used before names the payload series and the vehicle (launch-1.18).

`rerate.md`: rebuilding those rates from every launch flown so far, and the back-test that decides whether a rebuild
ships (launch-1.81), from `tools/launch.py rerate`.

`claims.md`: how often forum thread titles named the payload and the vehicle before launch, how many of those claims
were guesses, and what they add to the repeat-area call.

`test-areas.md`: GCAT's missile and suborbital flights since 2022 against closures labelled "in a missile test area"
(launch-1.39).

`node.md`: which vehicles share a node offset, and node local time as mean solar time (launch-1.17); pads beyond the
orbit's reach, and the node carried back with second-order terms (launch-1.20).

`names-vehicle.md`: areas whose notice, or its twin, names another vehicle (launch-1.66), from
`tools/backtest_names_vehicle.py`.

`named.md`: notices tied to a launch by the vehicle's name alone (launch-1.21), from `tools/backtest_named.py`.

`sea-warnings.md`: sea and coastal warnings joined to launches, against the same warnings with their windows moved
(chance), from `tools/backtest_sea.py`.

`line-areas.md`: a first bearing from several time-only areas on one line (launch-1.68), from `tools/backtest_paths.py` on stored
runs and `tools/backtest_line.py`.

`coarse-listings.md`: a listing known only to the week or coarser ties no notice through its placeholder date (launch-1.69),
from the stored runs.

`day-join.md`: notices for a flight GCAT gives a date and no time (launch-1.70), from `tools/backtest_day_join.py`.
`borrowed-inclination.md`: no inclination borrowed from a geostationary launch (launch-1.90).

`sea-forum-paths.md`: Russia's sea warnings and forum-quoted notices as areas of flown launches' paths (launch-1.85),
leave-one-out on the History list, from `tools/backtest_sea_paths.py`.
`far-debris-history.md`: forum notices for far debris areas joined by the launch's ground track (launch-1.80), from `tools/backtest_far_join.py`.

`far-text.md`, `named-place.md`: a far area whose words are not a launch's, and a notice that names the launch place
(launch-1.72), from `tools/backtest_far_text.py`.

`flight-name.md`: notices that name a vehicle without its version or give its flight number (launch-1.76), from
`tools/backtest_flight_name.py`.

`class-inclination.md`: a launch listed as sun-synchronous or polar aimed at its programme's agreeing recent
inclination (launch-1.74), from `tools/backtest_class_inc.py` and `tools/backtest_paths.py`.

`altitude.md`: the estimated set's altitude from the active satellites already in the plane (launch-1.73), from
`tools/backtest_altitude.py`.

`together.md`: how widely one launch's areas spread in bearing from its pad, the test of a closure's site
(launch-1.22), from `tools/backtest_together.py`.

`site-heading.md`: how far one launch's areas lie off the headings flown from its site, the second test of a closure's
site (launch-1.71), from `tools/backtest_site_heading.py`.

`long-windows.md`: how often a launch flew in a closure window of 6 to 24 hours near a launch site, against windows
of 6 hours or less, from `tools/backtest_long.py`.

`frame.md`: headings from an inclination over a turning Earth (launch-1.8), and straight lines drawn to the
farthest area point (launch-1.9).

`far-area.md`: the back-test of the far point a live path takes from earlier launches (launch-1.6, launch-1.75).

`track-corridor.md`: an area the ground track alone ties near the pad must lie in the pad's flown corridor
(launch-1.55), on one stored run a day from 29 Nov to 22 Dec 2026.

`unlisted-path.md`: far areas joined to a closure with no listed launch and the estimate from earlier launches on its
areas (launch-1.56), on Launch's snapshot of 22 Dec 2026.

`disposal.md`: upper-stage disposal areas (launch-1.57), on Launch's snapshot and launch ledger of 22 Dec 2026.

`vehicle-call.md`: the vehicle call for a listed launch, from shared closure areas and from stage drop distances, by
vehicle family and site, leaving one launch out at a time and as a live call (launch-1.61), from
`tools/backtest_vehicle.py`.

`soyuz-plesetsk.md`: window length, time of day, pad, orbit and payload series as inputs to tell Soyuz-2.1a, 2.1b and
2.1v apart at Plesetsk (none adopted), from `tools/backtest_soyuz.py` on the launch list of 23 Dec 2026.

`cones.md`: widths of the Live map's uncertainty cones round estimated paths, by the kind of estimate (launch-1.62),
from `tools/backtest_cones.py` on copies of `data/launches.json` and `data/scores.json` of 23 Dec 2026.

`provider-filter.md`: what the Live map's provider filter keeps and what it cannot assign (launch-1.60), on Launch's
snapshot of 23 Dec 2026.

`plausible-paths.md`: the pad's flown corridor, the branch flown from the pad and no turning back (launch-1.54),
from `tools/backtest_paths.py` on stored runs; Starship Flight 16's west-running path of 18-19 Dec 2026.

`flown-fallback.md`: a path from past flights for a scheduled launch with no closure area and no orbit that gives a
heading (launch-1.44), from `tools/backtest_fallback.py`.

`near-repeat.md`: the payload call from closure areas that overlap earlier launches' areas but are not the same
(launch-1.47), from `tools/backtest_near.py`.

`base-rates.md`: the base-rate payload call and its settings, fixed on launches before 2023 and tested on those since
(launch-1.45), from `tools/backtest_baserates.py`.

`vehicle-rates.md`: the private vehicle rates for a closure with no listing (vehicles-0.2), settings fixed before 2023 and
tested since, from `tools/backtest_vehicles.py`.

`liftoff.md`: a listed launch time against the window band on the same launches, by hours ahead, from
`tools/backtest_liftoff.py`.

`plane.md`: whether the launches already in the orbit plane a launch reached name its series. Not adopted: no region
qualified. From `tools/backtest_plane.py`.

`backtest.md` and `backtest.json` come from `tools/backtest.py`, which reads stored copies only (the site's
`data/launches.json`, release `ledger`'s `launch-ledger.json`, `ll2-ledger.json` and `nms-closures.json`, and the
committed `history/` files) and makes no request. Its docstring says what each part measures and what it cannot show.

```
gh release download ledger -R metacog-osint/launch -D <dir>
curl -o <dir>/launches.json https://launch.theintelligence.company/data/launches.json
python tools/backtest.py --launches <dir>/launches.json --release <dir>
```

## Change with launch-1.1 (8 Dec 2026)

The same inputs (generated 2026-12-08T19:46Z), run before and after the D) schedule windows and the new coordinate
forms:

| NMS replay (part A2) | launch-1.0 | launch-1.1 |
|---|---|---|
| Flown launches with a time-and-place NMS area | 12/43 | 16/43 |
| Areas placed on a flown launch | 38/245 | 61/245 |
| Areas still one window over 6 h | 128 | 45 |
| Areas naming a flown launch, placed on it | 17/29 | 17/29 |

Parts A1, B and C do not change with launch-1.1: A1 reads the joins already recorded, and B and C read the stored
History list.
