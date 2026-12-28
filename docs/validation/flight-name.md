# A notice that numbers the flight (launch-1.76)

Launch Library 2 lists Starship Flight 16 as "Starship V3 | Starlink Group 31-3 (Starship Flight 16)". Notices for it read
"LAUNCH OF SPACEX STARSHIP FLT-16", "SPACE X STARSHIP FLIGHT 16" or "STARSHIP FLT 16 STLK 31-3". Until this version the
vehicle's name counted only with its "V3", and the flight number was not read, so none of them tied by name.

## The rule

- **The version is optional.** A version such as "V3" or "VC4S" may be left out of the vehicle's name, as the "C" of
  Vega-C already could, unless the text gives another version (`live.vehicle_pattern`).
- **The flight number names the launch.** Where the listing gives the vehicle's flight number, a notice with that number
  straight after the vehicle's name is tied to that launch (`live.flight_pattern`, `named_by` "flight"). The listed time
  must fit a window of the notice, as for any tie, and the tie holds wherever the area lies.
- **Another flight's number rules the launch out.** Flight 16's notices list backup days into January 2027. They no
  longer tie to a listing for Flight 17 by its place or its vehicle's name (`live.other_flight`).
- "STLK 31-3" names Starlink Group 31-3, as "STARLINK 31-3" already did.

As with a vehicle's name, the row keeps the level "time", so the inclination, the path and the orbit plane take nothing
from where the area lies.

A reentry area tied by name alone also gives no liftoff time and no window for the notice tie (`named_return`). Flight 16
slipped from 20 to 21 December. The areas for the ship's return, filed for the day after the first attempt, were then open
from 19:11 UTC on the day it flew, at 21:13 UTC. They are Flight 16's notices, but their opening says nothing of its liftoff.

## Back-test

`tools/backtest_flight_name.py`, on stored copies read 24 Dec 2026.

- **Stored texts that number a flight** (105, for Starship flights 3, 6 to 9, 15 and 16): each names one flown launch and no
  other. The launch's time lies in a window of 46 of them. The rest were filed for other days or for the return.
- **Flown launches** (746 FAA NMS areas, 40 launches): 154 tied pairs become 164. The 10 gained are all the right launch by
  their texts: one for Flight 15 and nine for Flight 16, six of them the return areas described above. None is lost.
- **Stored runs** (79, 27 Nov to 23 Dec 2026): 13 areas are tied to Flight 16 in runs where they had shared only its
  hours, for up to 7 runs each. All are Flight 16's by their texts. No tie is lost, and no expected liftoff,
  disposal mark or closure without a listed launch changes.

## Limits

Every notice found that numbers a flight is for Starship. Other listings give a flight number, such as KAIROS Flight 3, but
no stored notice for them does. No stored run holds a second Starship listing in the same windows, so the rule against
another flight rests on its tests.
