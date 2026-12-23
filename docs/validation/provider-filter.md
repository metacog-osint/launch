# Provider filter (launch-1.60, 22 Dec 2026)

The Live map's provider filter (`site_src/layers.js`, `menu.js`) run in Node over Launch's published snapshot of
23 Dec 2026 03:46 UTC and the launch list of the same run: 104 live areas, 13 scheduled launches Launch Library 2
lists, 6 launches of the past 7 days. A display filter: nothing here is scored, and no frozen reading changes.

## What each provider holds

With every standing and layer on (flown closures, the past 7 days, non-launch NOTAMs):

| Provider (Launch Library 2's name) | Closures | Launches |
| --- | --- | --- |
| SpaceX | 11 | 7 (4 scheduled, 3 flown) |
| China Aerospace Science and Technology Corporation | 5 | 4 |
| Rocket Lab | 6 | 2 |
| China Rocket Co. Ltd. | 3 | 1 |
| Avio S.p.A | 0 | 1 |
| Russian Space Forces | 0 | 1 |
| ExPace | 2 | 1 (flown) |
| no provider | 77 | 0 |

Under the map's first view (flown closures, the past 7 days and non-launch NOTAMs off): SpaceX 7 closures and 4
launches; 60 of the 81 closures shown have no provider. "Only SpaceX" keeps 7 closures and 4 launches; "hide SpaceX"
keeps 74 closures and 9 launches.

## Where a closure's provider came from

- A scheduled launch's tie (on the path or at the pad): 21 of the 27 closures with a provider.
- A launch that has flown while its notice is still open: 6, by the launch's vehicle. Four are Starship Flight 16's
  (Starship is SpaceX's by the fixed list; Launch Library 2's provider is not kept on a launch once GCAT lists it), two
  a Kuaizhou-1A's, whose provisional record still carries Launch Library 2's provider (ExPace).
- A vehicle call on a closure with no listed launch: 0. Both rows of this run (Plesetsk, Jiuquan) carry no vehicle
  call (earlier launches on the Plesetsk areas flew Soyuz-2.1b twice and Soyuz-2.1a once; no earlier launch used the
  Jiuquan area), so neither can be given a provider. The rule is covered by `tests/test_provider_filter.py`.

## Limits

- The vehicle-to-provider table is built from this run's schedule, so a flown launch or a vehicle call whose vehicle
  has no scheduled launch gets no provider (here LM-8A and LM-6A of the past 7 days), unless it is one of SpaceX's
  three.
- 77 of 104 closures are tied to no launch and have no provider. The menu states this with the count; hiding a
  provider leaves them on the map, and showing one alone takes them off.
- A tie is a fit in time and place. A closure under a provider is not shown to be for that provider's launch.
