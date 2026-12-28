# An area that names another vehicle (launch-1.66, 23 Dec 2026)

A notice that names a vehicle is for a launch of that vehicle. Until this version only a notice naming another *listed
launch* was kept from being placed for a launch ([names-other](names-other.md)); a vehicle's name was read only to tie a
notice, never to rule one out.

## The case

Chile's R0245/26 ("SPACE ROCKET LAUNCH VEGA-C VV31 FM CENTRE SPATIAL GUYANAIS", 12:33 to 13:49Z daily) was shown on 23 Dec
2026 as the upper-stage disposal area of a Long March 4B from Jiuquan listed for 26 Dec, because it lay under that launch's
ground track. So were three areas that say nothing of whose they are:

| Notice | Why it is the same launch's |
|---|---|
| HYDROPAC 3753/26, area A | holds R0245/26's area; one of its two daily windows is the same |
| HYDROPAC 3743/26, area A | the same area as 3753/26, with the two windows written as one (10:43 to 13:49Z) |
| B6141/26 (New Zealand) | the western half of 3753/26's strip; the other of its two windows, within 3 minutes |

## The rule

`launch/noticename.py` reads the vehicles a text names. Where it names one or more and none is the launch's own, the area
stays at time only for that launch, whatever its place, and the ground track does not lift it. A maker's name (SPACEX,
ROCKET LAB) stands for any of its vehicles and is read only where no vehicle is named. A launch whose vehicle is not known
is left as it was, and a notice naming the launch's own mission stands.

An area whose own text names no vehicle and no listed launch takes the text of its **twin**: a notice that does, with

- a window that opens and closes within 5 minutes of one of the area's, and half or more of the smaller area inside the
  other (edges read as straight and as great circles, the better of the two: the strip above is 1,800 NM long); or
- the same area (intersection over union 0.95) and a window that opens or closes with it.

A twin of a twin counts, no further. A twin's text only rules an area out; it ties none.

The same reading hides closures already stored with the wrong launch from its record. The stored ledger keeps them.

A far area whose notice names one listed launch, or its vehicle where only one listed launch fits, at least 1,000 NM from
its pad and opening 30 minutes to 6 hours after its listed time, is shown as that launch's disposal area.

From launch-1.67 such an area joins no closure row with no listed launch either (`unlistedpath.downrange()`). Freed from
the Long March 4B, HYDROPAC 3753/26 and 3743/26 lay under the ground track read for an unlisted closure near Jiuquan and
joined it for one run on 23 Dec 2026.

## Back-test

`tools/backtest_names_vehicle.py --release DIR`, on the release `ledger` copies read 23 Dec 2026.

| | |
|---|---|
| Stored FAA NMS areas, against the 40 launches flown since the first of their windows | 734 |
| Pairs tied by place or by name, before | 160 |
| Taken out | 3 |
| Gained | 1 |
| Closures stored with a launch (NMS, NGA and FAA), on 42 launches | 242 |
| Of them, named for another launch or vehicle | 31 |

Each pair taken out was read by hand, and none was right. The 3: two Rocket Lab areas off Mahia placed for an Angara 1.2
from Plesetsk, and Starship Flight 16's reentry area for a Falcon 9. The 31 stored closures belong to Starship Flight 16,
Starlink 15-21 or Vega-C VV31, and were stored with other launches: Long March 12, 8A and 4B, Smart Dragon 3, Electron,
and Starlink 15-21, Starlink 15-19 and Starship Flight 16 crosswise.

The one gained is right: a debris area of a Russian launch (A5922/26, "ROCKET FIRINGS. DEBRIS FROM THIS LAUNCH") now
placed for that Angara. The Mahia area had been its farthest, and gave its ground track a wrong orbit.

## What this cannot show

The stored notices cover about four weeks and few issuers name the vehicle. China, Russia and Japan almost never do. The
40 launches are read at their final times. A new vehicle, or a name written another way, is read as no name.
