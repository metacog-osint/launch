# Orbit plane: do the launches already in a plane name the next payload's series? (21 Dec 2026)

A live plane row (`launch/nodetime.py`) gives the inclination a closure bearing points at and the node its window
implies, and counts the active satellites now in that plane by series. Forum analysts read such a plane as a payload
call: "this window points at plane N of X". This note tests that reading before it is made into a call. It was not
adopted: the test found no region where it names the series often enough, so the site makes no plane call.

## Method

- **Data:** the published History list of 21 Dec 2026 (`data/launches.json`, generated 2026-12-21T19:12Z), Orbit's
  active catalog (`data/sats.json`, CelesTrak GP data, read 2026-12-21T00:56Z) and `history/timing.json`.
- **Launches read:** 1,218 flown launches have a satellite in Orbit's catalog in a low orbit. Of those, the flown
  orbital launches since 2016 with a known series are read, each from the launches before it alone.
- **The plane:** the payload's own. That is its inclination and its node carried back to liftoff by the node rate
  (`nodetime.node_at`). This is the best a live reading could do. A live row reads the node from the window opening and
  the site's timing figures, and those errors are left out here, so the test is an upper bound.
- **Occupants:** earlier launches with a satellite within 1 degree of the inclination (`NEIGHBOUR_INC`) and, carried to
  liftoff, within 5 minutes of node (`NEIGHBOUR_MIN`, 1.25 degrees). Each is counted once, under its own series
  (`repeats.flew`), so a batch of 60 satellites counts as one launch. A second run widens the node by half the site's
  interquartile range of opening-to-liftoff, which is what a live row spans. That run covers only sites with timing
  figures.
- **The call:** the top series, where it holds 60% or more of the occupants and has a name of its own. A region would
  get calls only if those calls on launches before 2023 were right at least twice as often as wrong, with 5 or more
  right. That is the rule the base-rate and near-repeat calls used. Launches since 2023 test it.
- **Unlisted series:** Starlink, OneWeb, Amazon Leo (Kuiper), Qianfan and Guowang are counted apart. Their listings
  usually name them, and such a launch already reads "From the schedule".

Re-run: `python tools/backtest_plane.py --launches <dir>/launches.json --sats <dir>/sats.json`.

## Results

The payload's own plane, the plane row's tolerance (right / wrong):

| region | before 2023: launches | with occupants | calls | unlisted series | since 2023: launches | with occupants | calls | unlisted series |
|---|---|---|---|---|---|---|---|---|
| China coastal | 3 | 2 | 0 / 0 | 0 / 0 | 33 | 16 | 9 / 2 | 0 / 0 |
| China inland | 142 | 84 | 9 / 7 | 9 / 7 | 181 | 119 | 11 / 9 | 5 / 8 |
| China sea | 4 | 2 | 0 / 0 | 0 / 0 | 26 | 12 | 1 / 2 | 0 / 1 |
| Russia | 30 | 16 | 1 / 2 | 1 / 2 | 35 | 25 | 3 / 0 | 3 / 0 |
| US | 101 | 70 | 50 / 1 | 0 / 0 | 427 | 367 | 280 / 8 | 0 / 8 |
| other | 61 | 38 | 9 / 3 | 0 / 3 | 85 | 62 | 4 / 21 | 0 / 21 |

Widened by the site's liftoff spread (sites with timing figures):

| region | before 2023: launches | with occupants | calls | unlisted series | since 2023: launches | with occupants | calls | unlisted series |
|---|---|---|---|---|---|---|---|---|
| China coastal | 3 | 2 | 0 / 0 | 0 / 0 | 5 | 1 | 0 / 0 | 0 / 0 |
| China inland | 142 | 86 | 9 / 6 | 9 / 6 | 181 | 121 | 11 / 8 | 5 / 6 |
| China sea | 4 | 2 | 0 / 0 | 0 / 0 | 18 | 8 | 0 / 1 | 0 / 1 |
| US | 68 | 59 | 52 / 0 | 0 / 0 | 237 | 223 | 206 / 7 | 0 / 7 |

## What it shows

- **The plane names a series only where the listing already does.** Starlink, OneWeb and the Chinese broadband
  constellations fill planes they have flown before, so the occupants name them. Those launches' listings name them
  too.
- **For unlisted series no region qualifies.** China inland comes closest, at 9 right and 7 wrong before 2023 (6 wrong
  when widened). It needed twice as many right as wrong. Since 2023 it was 5 right and 8 wrong. Russia had 1 right
  before 2023. Elsewhere, every unlisted call was wrong.
- **Why China's planes say little:** a new Yaogan, Gaofen or Shiyan launch usually goes into a plane of its own, or
  into a sun-synchronous plane that many series share. The most common misses were Gaofen and Yaogan launches whose
  plane was held by other Earth-observation or unclassified launches.
- **Live rows would do worse.** This test uses the plane each payload actually reached. On 21 Dec 2026 no scheduled
  launch had a plane row at all. Most had too few earlier launches with a known orbit to calibrate the node (5 needed),
  or no window yet.

## Limits

- Only satellites still in Orbit's active catalog are counted, as occupants and as payloads. Satellites that reentered
  or were deorbited are missed, so older launches are under-read.
- Nodes are carried back by the J2 and J4 rate from today's element sets. A satellite that manoeuvred since liftoff is
  placed wrongly. The error between neighbours of like orbit is small, but it grows with years.
- The rule and the share were fixed before the test, and no setting was tuned on the launches since 2023.
