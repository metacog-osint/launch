# Far debris areas in History (launch-1.80)

History joins a notice quoted on a forum to a launch by its window only when the launch pad lies within 5,000 NM of
the notice's area (`catalog.joey_window_join()`, `JOEY_NM`). A stage or debris area far downrange lies beyond that, so
it stayed unjoined even when its window held the launch and its text named the launching state. The case that showed
it is F3482/21 YMMM. Australia issued it for an area south of Tasmania (49-49S 154-10E), open daily from 00:30 to
02:30 UTC on 25 and 26 Nov 2021, and its text says a rocket launch from Russia will take place. Tundra #5
(`gcat:2021-113`) left Plesetsk at 01:09 UTC on 25 Nov 2021, 8,683 NM away. The Live lane already groups far areas of
this kind with a closure (`live.on_track()`).

## The rule

`catalog.far_join()` runs for a forum notice that the NOTAM, window and day joins all left unjoined. It joins a launch
when all of these hold.

- The notice names a state in its text (`named_states`), and the launch is that state's.
- The launch is orbital, GCAT gives its time and inclination, and the notice's window holds that time, 2 h either
  side (one of its own openings, where its schedule reads).
- The pad lies more than 5,000 NM from every area of the notice, since nearer launches are the window join's.
- The ground track of GCAT's inclination from the pad, on either branch, passes within 150 NM of an area's edge 10 to
  110 minutes after liftoff, at a time the area's window allows (`live.track_fit()`, the Live lane's test).
- No other launch passes all of these.

The join is marked `by` "track" and carries the track's inclination, branch, minutes after liftoff and distance from
the area. Forum areas do not set a flight path, so no path changes.

## Back-test

`python tools/backtest_far_join.py`, on the history files of 25 Dec 2026 (3,056 forum notices):

- The new join takes 59 notices. Before it, 964 notices joined nothing, and now 905 do.
- Of the launches of the named state whose window and distance qualify, the track fits 86 of
  288. When two of them fit, the notice joins nothing (13 notices).
- As a control, the same test on launches of other states in the same windows fits 6 of
  108 (6%). At that rate, the other launches of the named state in each
  joined notice's window would give about 2.1 of the 59 joins by chance.
- F3482/21 YMMM joins Tundra #5. The 63.8-degree track on its southbound branch passes 123 NM from the area about
  36 minutes after liftoff.

The joins by named state, issuing FIR and vehicle:

| Named state | FIR | Vehicle | Notices |
|---|---|---|---|
| US | YMMM | Falcon 9 | 27 |
| US | FAJO | Falcon 9 | 20 |
| RU | YMMM | Soyuz-2.1b | 4 |
| RU | SCIZ | Soyuz-2.1b | 1 |
| RU | YMMM | Soyuz-2.1a | 1 |
| RU | KZAK | Angara-1.2 | 1 |
| US | NTTT | Falcon 9 | 1 |
| US | FIMM | Falcon 9 | 1 |
| US | YMMM | Starship | 1 |
| IN | SCIZ | PSLV | 1 |
| RU | KZWY | Soyuz-2.1b | 1 |

Most are Falcon 9 second-stage disposal areas off Australia and southern Africa, with windows of up to a week and a
daily opening. Their windows often hold several Falcon 9 launches, and the track then picks one of them. The
expected chance figure above is mostly these.
