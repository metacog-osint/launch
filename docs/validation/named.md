# A notice that names the vehicle (launch-1.21, 14 Dec 2026)

Until this version a notice that named a launch's vehicle counted only where its area also passed the place test. On 14 Dec
2026 two launches from Kourou showed what that leaves out:

| Launch (listed time, UTC) | Notice | What its text says | Its area from the pad |
|---|---|---|---|
| Ariane 62, Metop-SG B1 (18 Dec, 00:36) | G0417/26 and G0420/26 SOOO, 23:36 to 01:06 | "LAUNCH OF ROCKET ARIANE6", limits "VA272" | bearing 22.5 and 16.8 degrees, 195 and 286 NM |
| | A2010/26 TTZP, 00:35 to 01:10 | "ARIANE 6 LAUNCH VA272" | |
| Vega-C, IRIDE 1 (23 Dec, 09:44) | G0423/26 SOOO, 08:44 to 10:14 | "ROCKET VEGA(VV31) LAUNCH" | bearing 49.9 degrees, 244 NM |

A sun-synchronous launch from Kourou heads about 352 degrees. The vehicle turns onto its orbit after liftoff, so the
first drop areas lie well off the orbit's own bearing, and the place test turns them down.

## The rule

A notice is tied to a listed launch by the vehicle's name when its text has that name, the listed time (known to the
hour or better) lies inside one of its windows of 6 hours or less, and no other listed launch of a vehicle the text names
falls in any of its windows (`live.only_one`). The hour before a window opens, allowed elsewhere, does not count here.
A version letter left out of the text ("VEGA" for a Vega-C) still names the vehicle, unless another version follows.

## Back-test

`tools/backtest_named.py` reads every stored notice text (FAA NMS, Joey0609, the charted notices, archived warnings) against
the launches that flew, as though they were the schedule, wherever the notice's area lies.

| Notices whose text names a vehicle that has flown | 43 |
|---|---|
| Tied to one launch | 18, to 9 launches |
| No such launch in the windows (9 of them are for launches still to come) | 20 |
| Several launches fit: left alone | 1 (A2411/26, 17 days, two Soyuz launches) |
| Window over 6 hours: left alone | 3 (two of 16 hours, one read as several days) |
| No window read | 1 |

Each of the 18 ties was read by hand against its text, and none is to the wrong launch. In 16 the text has the flight's own
number or payload (Ariane VA271; Falcon 9 with Cygnus NG-25 and with CHORUS-C; Starship flights 3, 6, 7 and 9). The other
two, for a Kairos and a Kuaizhou-1A, name the vehicle alone, and no other launch of it was near.

## What the tie does not feed

The name says whose notice it is. It does not make the area's bearing the orbit's: read that way, G0417/26 gives an
inclination of 67.6 degrees for a launch to about 98.7. So the row keeps the level "time", and the inclination, the
flight path, the orbit plane, the repeat-area call and the closures kept for a flown launch's path take nothing from it.
The notice tie and the expected liftoff, which rest on the window alone, do.

## What this cannot show

Nine launches are few, and most of these notices come from a handful of issuers. The test reads launches that flew at
their final times: a notice for a launch that slipped can fit another launch of the same vehicle while the schedule still
lists the old time. Falcon 9 flies often enough for that to happen, so for it the other listed launches matter most.
A notice that names only the launch site ("SPACE LAUNCH FROM BOCA CHICA") is not tied by this rule.
