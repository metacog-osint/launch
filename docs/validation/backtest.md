# Back-test of closure joins and vehicle and payload precedent (backtest-1.4)

Made by `tools/backtest.py` from stored copies only (no request). Re-run:

```
python tools/backtest.py --launches <data>/launches.json --release <release ledger folder>
```

Inputs: `launches.json` generated 2026-12-23T23:46:24Z; `launch-ledger.json` generated 2026-12-23T23:46:24Z; `ll2-ledger.json` generated 2026-12-23T23:46:34Z; `nms-closures.json` generated 2026-12-23T23:46:24Z; `joey.json` generated 8c4b7c8d97

Measured counts unless a line says otherwise. A rate is k/n (per cent).

## A1. Live joins recorded on a scheduled launch, against what flew

245 closures recorded on a scheduled launch in the launch ledger (live matcher, levels time and place or grouped), checked against the LL2 ledger as of 2026-12-23T23:46:34Z. Every window the ledger keeps for a closure counts (a notice's reserve days, and the windows a slipping launch matched); 'held' says whether the launch flew in the window first recorded or a later one.

| outcome | closures |
|---|---|
| flew in window | 134 |
| pending | 71 |
| flew outside window | 32 |
| window passed, not flown | 8 |

| held | closures |
|---|---|
| first | 112 |
| later | 22 |

| source | n | flew in window | flew outside | not flown | nearer flown launch |
|---|---|---|---|---|---|
| faa-nms | 159 | 90 | 26 | 43 | 3 |
| cordon-navwarn | 74 | 36 | 2 | 36 | 0 |
| faa-tfr | 12 | 8 | 4 | 0 | 0 |

| region | n | flew in window | median lead from first record (h) | median lead from issue (h) |
|---|---|---|---|---|
| US | 92 | 79 | 51.3 | 69.2 |
| unknown | 79 | 0 | None | None |
| China inland | 25 | 23 | 105.4 | 117.3 |
| other | 22 | 8 | 34.6 | 62.2 |
| China coastal | 11 | 9 | 77.0 | 104.2 |
| China sea | 11 | 10 | 82.8 | 122.8 |
| Russia | 5 | 5 | 14.4 | 25.7 |

By launch, since closures on one launch pass or fail together:

| launches with a closure | flown | every closure held liftoff | some did | none did |
|---|---|---|---|---|
| 42 | 29 | 21 | 7 | 1 |

The lead times above are of closures that were joined and flew in their window, no others.

Closures not confirmed by a launch inside their window, or with a nearer flown launch:

| area | launch (LL2) | window | outcome | nearer flown launch |
|---|---|---|---|---|
| FDC 6/2653 | HASTE | Blizzard | 12-14T17:20 to 12-14T23:15 | flew outside window |  |
| FDC 6/2661 | HASTE | Blizzard | 12-15T17:20 to 12-15T23:15 | flew outside window |  |
| navarea-xii-907-26 | 0825dab9-0f0f-4855-818e-3e88038d5799 | 12-28T01:48 to 12-28T06:31 | pending |  |
| navarea-xii-907-26 | 0825dab9-0f0f-4855-818e-3e88038d5799 | 12-28T01:48 to 12-28T06:31 | pending |  |
| navarea-xii-907-26 | 0825dab9-0f0f-4855-818e-3e88038d5799 | 12-28T01:48 to 12-28T06:31 | pending |  |
| A6577/26 ZJSA | 113d7d42-1e9d-4431-87a7-ccdf61580f4e | 12-24T14:21 to 12-24T14:46 | pending |  |
| A5992/26 ZPKM | Long March 6C | 4 satellites | 11-21T03:46 to 11-21T04:15 | flew outside window |  |
| A5993/26 ZPKM | Long March 6C | 4 satellites | 11-21T03:47 to 11-21T04:19 | flew outside window |  |
| FDC 6/2870 | Falcon 9 Block 5 | USSF-321 | 12-13T16:30 to 12-14T01:30 | flew outside window |  |
| E5903/26 RKRR | 22e117bf-041c-49d5-9d09-7b180036e143 | 12-22T23:00 to 12-23T01:00 | pending |  |
| navarea-iv-2010-26 | 22e117bf-041c-49d5-9d09-7b180036e143 | 12-22T23:36 to 12-23T01:06 | pending |  |
| navarea-iv-2032-26 | 22e117bf-041c-49d5-9d09-7b180036e143 | 12-22T00:26 to 12-22T01:06 | pending |  |
| B6689/26 RPHI | 2827cda3-4066-4607-a3f5-2baac564cafd | 12-28T20:00 to 12-28T23:00 | pending |  |
| hydropac-3739-26 | 2827cda3-4066-4607-a3f5-2baac564cafd | 12-28T20:37 to 12-29T01:15 | pending |  |
| hydropac-3794-26 | 2827cda3-4066-4607-a3f5-2baac564cafd | 12-28T20:37 to 12-29T01:15 | pending |  |
| A1645/26 NTTT | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T21:49 to 12-24T02:27 | pending |  |
| A5519/26 KZLA | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-19T16:35 to 12-19T20:59 | window passed, not flown |  |
| A5520/26 KZLA | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-19T16:35 to 12-19T20:57 | window passed, not flown |  |
| A5550/26 KZLA | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-20T20:45 to 12-21T01:07 | window passed, not flown |  |
| A5551/26 KZLA | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-20T20:45 to 12-21T01:09 | window passed, not flown |  |
| A5593/26 KZLA | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T19:11 to 12-23T22:29 | window passed, not flown |  |
| A5594/26 KZLA | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T20:02 to 12-24T00:24 | pending |  |
| A5595/26 KZLA | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T20:02 to 12-24T00:26 | pending |  |
| A6154/26 KZAK | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T19:11 to 12-23T22:29 | window passed, not flown |  |
| B5691/26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-19T16:35 to 12-19T21:18 | pending |  |
| B5691/26 MMFR | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-19T16:35 to 12-19T21:18 | pending |  |
| B5982/26 MMFR | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T19:11 to 12-23T22:29 | pending |  |
| B5983/26 MMFR | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T19:14 to 12-23T22:29 | pending |  |
| B6037/26 MMFR | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T19:11 to 12-23T22:29 | pending |  |
| B6038/26 MMFR | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T19:14 to 12-23T22:29 | pending |  |
| B6079/26 MMFR | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T19:24 to 12-23T21:28 | pending |  |
| B6080/26 MMFR | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T19:27 to 12-23T21:28 | pending |  |
| hydropac-3794-26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T21:49 to 12-24T02:27 | pending |  |
| navarea-xii-887-26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-19T16:35 to 12-19T21:18 | pending |  |
| navarea-xii-887-26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-19T16:35 to 12-19T21:18 | pending |  |
| navarea-xii-887-26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-19T16:35 to 12-19T21:18 | pending |  |
| navarea-xii-898-26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T20:02 to 12-24T00:45 | pending |  |
| navarea-xii-898-26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T20:02 to 12-24T00:45 | pending |  |
| navarea-xii-898-26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T20:02 to 12-24T00:45 | pending |  |
| navarea-xii-902-26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T20:02 to 12-24T00:45 | pending |  |
| navarea-xii-902-26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T20:02 to 12-24T00:45 | pending |  |
| navarea-xii-902-26 | 3cdb9dee-b5cb-406c-bbd1-06a219930fb7 | 12-23T20:02 to 12-24T00:45 | pending |  |
| navarea-iv-2010-26 | 4c78e865-8f03-4f47-a081-b507da270d19 | 12-30T23:36 to 12-31T01:06 | pending |  |
| A6619/26 ZLHW | 517a5db1-26e7-499c-9b1b-67a81d88e7bd | 12-26T11:32 to 12-26T11:54 | pending |  |
| A6620/26 ZLHW | 517a5db1-26e7-499c-9b1b-67a81d88e7bd | 12-26T11:33 to 12-26T11:58 | pending |  |
| B6141/26 NZZO | 517a5db1-26e7-499c-9b1b-67a81d88e7bd | 12-26T10:40 to 12-26T12:00 | pending |  |
| P6392/26 RJJJ | 517a5db1-26e7-499c-9b1b-67a81d88e7bd | 12-26T10:00 to 12-26T13:00 | pending |  |
| P6477/26 RJJJ | 517a5db1-26e7-499c-9b1b-67a81d88e7bd | 12-26T11:34 to 12-26T12:01 | pending |  |
| R0245/26 SCIZ | 517a5db1-26e7-499c-9b1b-67a81d88e7bd | 12-26T12:33 to 12-26T13:49 | pending |  |
| hydropac-3743-26 | 517a5db1-26e7-499c-9b1b-67a81d88e7bd | 12-26T10:43 to 12-26T13:49 | pending |  |
| hydropac-3753-26 | 517a5db1-26e7-499c-9b1b-67a81d88e7bd | 12-26T10:43 to 12-26T11:59 | pending |  |
| hydropac-3783-26 | 517a5db1-26e7-499c-9b1b-67a81d88e7bd | 12-26T05:15 to 12-26T15:00 | pending |  |
| B5951/26 NZZC | Electron | Insight In Shining Armor (BlackSky Gen-3 6) | 12-11T13:15 to 12-11T14:35 | flew outside window |  |
| B5952/26 NZZO | Electron | Insight In Shining Armor (BlackSky Gen-3 6) | 12-11T13:15 to 12-11T14:35 | flew outside window |  |
| B5953/26 NZZO | Electron | Insight In Shining Armor (BlackSky Gen-3 6) | 12-11T13:15 to 12-11T14:35 | flew outside window |  |
| B5955/26 NZZC | Electron | Insight In Shining Armor (BlackSky Gen-3 6) | 12-12T12:45 to 12-12T14:35 | flew outside window |  |
| B5956/26 NZZO | Electron | Insight In Shining Armor (BlackSky Gen-3 6) | 12-12T12:45 to 12-12T14:35 | flew outside window |  |
| B5957/26 NZZO | Electron | Insight In Shining Armor (BlackSky Gen-3 6) | 12-12T12:45 to 12-12T14:35 | flew outside window |  |
| B5997/26 NZZC | Electron | Insight In Shining Armor (BlackSky Gen-3 6) | 12-13T12:15 to 12-13T14:35 | flew outside window |  |
| B5998/26 NZZO | Electron | Insight In Shining Armor (BlackSky Gen-3 6) | 12-13T12:15 to 12-13T14:35 | flew outside window |  |
| B5999/26 NZZO | Electron | Insight In Shining Armor (BlackSky Gen-3 6) | 12-13T12:15 to 12-13T14:35 | flew outside window |  |
| B6144/26 NZZC | Electron | LOX'd & Loaded (LOXSAT 1) | 12-22T01:15 to 12-22T06:20 | flew outside window |  |
| B6145/26 NZZO | Electron | LOX'd & Loaded (LOXSAT 1) | 12-22T01:15 to 12-22T06:20 | flew outside window |  |
| B6146/26 NZZO | Electron | LOX'd & Loaded (LOXSAT 1) | 12-22T01:15 to 12-22T06:20 | flew outside window |  |
| hydropac-3697-26 | Electron | LOX'd & Loaded (LOXSAT 1) | 12-21T22:17 to 12-22T02:55 | flew outside window |  |
| hydropac-3739-26 | Electron | LOX'd & Loaded (LOXSAT 1) | 12-22T22:03 to 12-23T02:41 | flew outside window |  |
| B6210/26 NZZC | 5aa3575e-f3ff-48ec-969f-e7e4c669f866 | 12-26T12:45 to 12-26T15:05 | pending |  |
| B6211/26 NZZO | 5aa3575e-f3ff-48ec-969f-e7e4c669f866 | 12-26T12:45 to 12-26T15:05 | pending |  |
| B6212/26 NZZO | 5aa3575e-f3ff-48ec-969f-e7e4c669f866 | 12-26T12:45 to 12-26T15:05 | pending |  |
| hydropac-3782-26 | 5aa3575e-f3ff-48ec-969f-e7e4c669f866 | 12-26T05:15 to 12-26T15:00 | pending |  |
| hydropac-3783-26 | 5aa3575e-f3ff-48ec-969f-e7e4c669f866 | 12-26T05:15 to 12-26T15:00 | pending |  |
| hydropac-3783-26 | 5aa3575e-f3ff-48ec-969f-e7e4c669f866 | 12-26T05:15 to 12-26T15:00 | pending |  |
| A0119/26 FIMM | Starship | Starlink Group 31-3 (Starship Flight 16) | 12-20T21:08 to 12-20T23:30 | flew outside window |  |
| A0586/26 MKJK | Starship | Starlink Group 31-3 (Starship Flight 16) | 12-20T21:00 to 12-20T22:55 | flew outside window |  |
| A2117/26 TTZP | Starship | Starlink Group 31-3 (Starship Flight 16) | 12-20T21:00 to 12-21T00:35 | flew outside window |  |
| A4107/26 KZHU | Starship | Starlink Group 31-3 (Starship Flight 16) | 12-20T21:00 to 12-20T22:55 | flew outside window |  |
| A4108/26 KZHU | Starship | Starlink Group 31-3 (Starship Flight 16) | 12-20T21:00 to 12-20T22:55 | flew outside window |  |
| A5556/26 KZLA | Starship | Starlink Group 31-3 (Starship Flight 16) | 12-20T21:00 to 12-20T22:55 | flew outside window |  |
| A5557/26 KZLA | Starship | Starlink Group 31-3 (Starship Flight 16) | 12-20T21:00 to 12-20T22:55 | flew outside window |  |
| A6100/26 KZAK | Starship | Starlink Group 31-3 (Starship Flight 16) | 12-20T21:00 to 12-20T22:55 | flew outside window |  |
| A6101/26 KZAK | Starship | Starlink Group 31-3 (Starship Flight 16) | 12-20T21:00 to 12-20T22:55 | flew outside window |  |
| FDC 6/4159 | Starship | Starlink Group 31-3 (Starship Flight 16) | 12-20T20:45 to 12-20T22:55 | flew outside window |  |
| F4995/26 YMMM | Falcon 9 Block 5 | NROL-53 | 12-10T16:00 to 12-16T17:54 | flew in window | Long March 4B | Gaofen 7-02, Angara 1.2 | Kosmos (Unknown Payload), Long March 12 | SatNet LEO Group 31, Electron | Insight In Shining Armor (BlackSky Gen-3 6), Kinetica 1 | 2 satellites |
| navarea-iv-2010-26 | 912a8aee-8fc2-47b4-81a5-040fa0e0a36f | 12-30T23:36 to 12-31T01:06 | pending |  |
| navarea-iv-2032-26 | 912a8aee-8fc2-47b4-81a5-040fa0e0a36f | 12-31T00:26 to 12-31T01:06 | pending |  |
| navarea-iv-2033-26 | 912a8aee-8fc2-47b4-81a5-040fa0e0a36f | 12-23T09:34 to 12-23T10:14 | pending |  |
| A1594/26 NTTT | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-22T02:59 to 12-22T07:37 | window passed, not flown |  |
| B5591/26 | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-22T01:12 to 12-22T05:55 | window passed, not flown |  |
| B5691/26 | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-22T20:16 to 12-23T00:59 | pending |  |
| B5691/26 MMFR | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-22T20:16 to 12-23T00:59 | pending |  |
| B5982/26 MMFR | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-23T19:11 to 12-23T22:29 | pending |  |
| B5983/26 MMFR | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-23T19:14 to 12-23T22:29 | pending |  |
| B6095/26 MMFR | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-30T18:21 to 12-30T23:04 | pending |  |
| navarea-xii-887-26 | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-22T20:16 to 12-23T00:59 | pending |  |
| navarea-xii-887-26 | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-22T20:16 to 12-23T00:59 | pending |  |
| navarea-xii-887-26 | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-22T20:16 to 12-23T00:59 | pending |  |
| navarea-xii-898-26 | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-22T20:16 to 12-23T00:59 | pending |  |
| navarea-xii-898-26 | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-22T20:16 to 12-23T00:59 | pending |  |
| navarea-xii-898-26 | 935c53f8-218c-425f-9644-6d083e9aa2fc | 12-22T20:16 to 12-23T00:59 | pending |  |
| A6471/26 ZSHA | Kinetica 1 | 2 satellites | 12-15T03:11 to 12-15T04:26 | flew outside window |  |
| P6410/26 RJJJ area 1 | 9e27a1ed-e81a-4918-b32b-0380cf3a9f8f | 12-31T00:00 to 12-31T04:00 | pending |  |
| P6410/26 RJJJ area 2 | 9e27a1ed-e81a-4918-b32b-0380cf3a9f8f | 12-31T00:00 to 12-31T04:00 | pending |  |
| A5922/26 area 1 | Angara 1.2 | Kosmos (Unknown Payload) | 12-11T06:00 to 12-11T21:00 | flew in window | Falcon 9 Block 5 | NROL-53 |
| A2079/26 TTZP area 1 | Long March 8A | SatNet LEO Group 32 | 12-20T21:00 to 12-21T00:35 | flew outside window |  |
| A2079/26 TTZP area 2 | Long March 8A | SatNet LEO Group 32 | 12-20T21:00 to 12-21T00:35 | flew outside window |  |
| A1517/26 NTTT | Falcon 9 Block 5 | Cygnus CRS-2 NG-25 (S.S. James “Jim” A. Lovell) | 11-29T16:46 to 12-05T15:16 | flew in window | Falcon 9 Block 5 | USSF-380 |
| navarea-iv-2010-26 | e61d353c-db55-4a57-8184-0fab187231e6 | 12-30T23:36 to 12-31T01:06 | pending |  |
| A6660/26 ZSHA | fa12ae06-9a43-447b-836b-977e5a3fdc97 | 12-27T00:41 to 12-27T01:02 | pending |  |
| P6410/26 RJJJ area 1 | fa12ae06-9a43-447b-836b-977e5a3fdc97 | 12-27T00:00 to 12-27T04:00 | pending |  |
| P6410/26 RJJJ area 2 | fa12ae06-9a43-447b-836b-977e5a3fdc97 | 12-27T00:00 to 12-27T04:00 | pending |  |
| P6508/26 RJJJ area 1 | fa12ae06-9a43-447b-836b-977e5a3fdc97 | 12-27T00:43 to 12-27T01:17 | pending |  |
| P6508/26 RJJJ area 2 | fa12ae06-9a43-447b-836b-977e5a3fdc97 | 12-27T00:43 to 12-27T01:17 | pending |  |
| hydropac-3739-26 | fa12ae06-9a43-447b-836b-977e5a3fdc97 | 12-26T21:06 to 12-27T01:44 | pending |  |
| hydropac-3794-26 | fa12ae06-9a43-447b-836b-977e5a3fdc97 | 12-26T21:05 to 12-27T01:43 | pending |  |

## A2. NMS closure ledger replayed through the live matcher

816 NMS notices (latest version of each, cancellations left out) give 740 areas, 566 not marked off-live, 2026-10-19 to 2027-02-12. Each of the 59 launches the LL2 ledger shows flown in that span is matched at its real launch time (the schedule assumed right).

- Flown launches with at least one time-and-place NMS area: 32/59 (54%).
- Areas placed on exactly one flown launch: 151/566 (27%); on several: 2; on none: 413 (non-launch notices, launches not in LL2, or misses).
- Areas whose window runs over 6 h (multi-day notices): 68, of which placed: 16.
- Areas whose text names a flown launch's vehicle or mission (live.named_in), an independent label: 42; placed on that launch: 20/42 (48%).

Named but not placed:

| area | launch | named by |
|---|---|---|
| A1508/26 NTTT | Falcon 9 Block 5 | NROL-136 | mission |
| A1864/26 TTZP | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| A6439/26 LPPO | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| A6727/26 LPPO | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| A1510/26 NTTT | Falcon 9 Block 5 | USSF-266 | mission |
| A1220/26 | Falcon 9 Block 5 | Cygnus CRS-2 NG-25 (S.S. James “Jim” A. Lovell) | mission |
| A3067/26 | Falcon 9 Block 5 | Cygnus CRS-2 NG-25 (S.S. James “Jim” A. Lovell) | mission |
| A3117/26 | Falcon 9 Block 5 | Cygnus CRS-2 NG-25 (S.S. James “Jim” A. Lovell) | mission |
| F4995/26 YMMM | Falcon 9 Block 5 | NROL-53 | mission |
| F5064/26 YMMM | Falcon 9 Block 5 | NROL-53 | mission |
| A2086/26 TTZP | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| G0417/26 SOOO | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| G0420/26 SOOO | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| A2010/26 TTZP | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| E4647/26 YMMM | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| G0447/26 SOOO | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| E4705/26 YMMM | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| A2118/26 TTZP | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| A2169/26 TTZP | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| E4707/26 YMMM | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| A2197/26 TTZP | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |
| E4710/26 YMMM | Ariane 64 Block 2 | Amazon Leo (LE-04) | vehicle |

## B. The window join rule against NotamForChina's and the charted lists

700 Joey0609 notices that NotamForChina or the charted notices list for a launch, joined again by window and place alone (`catalog.joey_window_join`: window 2 h either side, pad within 5000 NM, nearest pad). The same rule joins NGA warnings.

| group | n | right | wrong | none |
|---|---|---|---|---|
| all | 700 | 617 | 10 | 73 |
| with an area | 675 | 600 | 10 | 65 |
| region: China inland | 472 | 428 | 6 | 38 |
| region: China coastal | 152 | 137 | 3 | 12 |
| region: China sea | 69 | 52 | 0 | 17 |
| region: Russia | 7 | 0 | 1 | 6 |
| FIR RPHI | 128 | 116 | 2 | 10 |
| FIR ZLHW | 115 | 106 | 0 | 9 |
| FIR ZPKM | 72 | 68 | 0 | 4 |
| FIR ZXXX | 64 | 60 | 1 | 3 |
| FIR YMMM | 63 | 49 | 2 | 12 |
| FIR ZGZU | 37 | 32 | 1 | 4 |
| FIR ZJSA | 29 | 27 | 0 | 2 |
| FIR VVHM | 28 | 25 | 1 | 2 |
| FIR ZSHA | 28 | 28 | 0 | 0 |
| FIR ZBPE | 21 | 20 | 0 | 1 |
| FIR ZHWH | 19 | 17 | 1 | 1 |
| FIR WSJC | 19 | 16 | 0 | 3 |

Why no join: no launch in the window 62; several launches in the window 11

Lead time, notice created to launch (where Joey0609 has the creation time, n=37): median 130.4 h.

## C. Precedent, walk-forward

857 past orbital launches with notice areas and at least one earlier launch from the same site, each read from the launches before it alone. Steps: base (same site; for payload, same vehicle and site), inclination (within 3 deg of the farthest area's implied inclination), signature (a past area within 60 NM of one of the launch's areas beyond 50 NM). 'used' is the narrowest step with 3 or more launches, as payloads.py forecasts. Payload classes count each launch exp(-age / 3) years (payloads-0.3; part C2).

### Vehicle from the closure's site and shape

| group | n | site only top 1 | site only top 3 | used step top 1 | used step top 3 |
|---|---|---|---|---|---|
| all | 857 | 365/857 (43%) | 569/857 (66%) | 451/841 (54%) | 671/841 (80%) |
| China inland | 478 | 148/478 (31%) | 268/478 (56%) | 221/477 (46%) | 354/477 (74%) |
| US | 181 | 144/181 (80%) | 171/181 (94%) | 139/178 (78%) | 168/178 (94%) |
| China coastal | 75 | 12/75 (16%) | 34/75 (45%) | 34/74 (46%) | 60/74 (81%) |
| Russia | 49 | 18/49 (37%) | 33/49 (67%) | 20/49 (41%) | 37/49 (76%) |
| other | 46 | 32/46 (70%) | 43/46 (93%) | 31/44 (70%) | 38/44 (86%) |
| China sea | 24 | 9/24 (38%) | 17/24 (71%) | 4/15 (27%) | 11/15 (73%) |
| North Korea | 2 | 1/2 (50%) | 2/2 (100%) | 1/2 (50%) | 2/2 (100%) |
| Iran | 2 | 1/2 (50%) | 1/2 (50%) | 1/2 (50%) | 1/2 (50%) |

The same launches under both, where a narrower or the site step has enough launches. Brier: lower is better. The range is a site-by-year bootstrap's 95% (2,000 draws). The forecast's own rates are tested in [vehicle-rates.md](vehicle-rates.md).

| group | n | site only top 1 | used step top 1 | site only Brier | used step Brier | gain | 95% range |
|---|---|---|---|---|---|---|---|
| all | 841 | 355/841 (42%) | 451/841 (54%) | 0.707 | 0.614 | +0.093 | +0.051 to +0.138 |
| all, no join that knew the vehicle | 494 | 258/494 (52%) | 303/494 (61%) | 0.629 | 0.572 | +0.057 | +0.025 to +0.091 |
| China inland | 477 | 147/477 (31%) | 221/477 (46%) | 0.817 | 0.692 | +0.125 | +0.069 to +0.184 |
| US | 178 | 141/178 (79%) | 139/178 (78%) | 0.364 | 0.364 | -0.000 | -0.014 to +0.017 |
| China coastal | 74 | 12/74 (16%) | 34/74 (46%) | 0.881 | 0.576 | +0.306 | +0.179 to +0.403 |
| Russia | 49 | 18/49 (37%) | 20/49 (41%) | 0.771 | 0.813 | -0.042 | -0.181 to +0.102 |
| other | 44 | 31/44 (70%) | 31/44 (70%) | 0.471 | 0.520 | -0.050 | -0.116 to -0.005 |
| China sea | 15 | 4/15 (27%) | 4/15 (27%) | 0.860 | 0.860 | +0.000 | +0.000 to +0.000 |

### Payload series, the vehicle given

| group | n | vehicle and site top 1 | top 3 | used step top 1 | used step top 3 | used step mean Brier |
|---|---|---|---|---|---|---|
| all | 809 | 315/809 (39%) | 491/809 (61%) | 266/718 (37%) | 428/718 (60%) | 0.835 |
| China inland | 453 | 130/453 (29%) | 237/453 (52%) | 115/407 (28%) | 213/407 (52%) | 0.922 |
| US | 175 | 86/175 (49%) | 130/175 (74%) | 77/167 (46%) | 118/167 (71%) | 0.745 |
| China coastal | 70 | 46/70 (66%) | 52/70 (74%) | 36/58 (62%) | 39/58 (67%) | 0.579 |
| Russia | 47 | 28/47 (60%) | 39/47 (83%) | 27/46 (59%) | 36/46 (78%) | 0.603 |
| other | 44 | 14/44 (32%) | 21/44 (48%) | 11/37 (30%) | 21/37 (57%) | 0.918 |
| China sea | 17 | 8/17 (47%) | 9/17 (53%) | 0/3 (0%) | 1/3 (33%) | 1.5 |
| North Korea | 2 | 2/2 (100%) | 2/2 (100%) | 0/0 | 0/0 |  |
| Iran | 1 | 1/1 (100%) | 1/1 (100%) | 0/0 | 0/0 |  |

Comparison (not Launch's method): the latest earlier launch's series of that vehicle and site, top 1 282/809 (35%); any of the last three distinct series 474/809 (59%).

Used step for payload: base 365; signature 238; None 138; inclination 115

Paired Brier gain of the narrowest used step over vehicle and site, by site (20 or more launches; positive is better; payloads.py forecasts from vehicle and site unless a site is in NARROW_SITES):

| site | n | mean gain | standard error | z |
|---|---|---|---|---|
| Jiuquan | 184 | -0.005 | 0.018 | -0.3 |
| Xichang | 139 | -0.081 | 0.021 | -4.0 |
| Cape Canaveral | 90 | -0.002 | 0.002 | -1.0 |
| Taiyuan | 84 | +0.005 | 0.025 | +0.2 |
| Kennedy (KSC) | 40 | +0.014 | 0.014 | +1.0 |
| Wenchang | 35 | -0.079 | 0.051 | -1.5 |
| Plesetsk | 29 | +0.018 | 0.050 | +0.4 |
| Vandenberg | 27 | -0.270 | 0.146 | -1.9 |
| Hainan commercial (Wenchang) | 23 | +0.009 | 0.004 | +2.1 |

Implied inclination against GCAT's, by the past launches its correction is read from (`launch/incbias.py`):

| corrected on | n | median error, deg | within 3 deg |
|---|---|---|---|
| every past launch, as live | 715 | 0.8 | 443/715 (62%) |
| earlier launches alone (walk-forward) | 715 | 1.6 | 426/715 (60%) |

## C2. Payload series: recency weights, batch runs, cadence

2136 past orbital launches with a known series and at least one earlier known launch of the same vehicle and site, each scored on earlier launches only. counts: every earlier launch alike (payloads-0.2). tau T: each counts exp(-age / T), age in years. runs and cadence multiply the tau 3 weights: runs, a series in an open run (newest launch within 365 days, run shorter than the median of its finished runs) counts 2 times, one past it 1/2; cadence, a series counts its time since its last launch over its median interval (capped at 3 and 1/3), a stand-in for replacement pressure. Paired gain: mean Brier of counts less the model's, per launch; positive is better.

| model | n | top 1 | top 3 | mean Brier | paired gain | standard error | z |
|---|---|---|---|---|---|---|---|
| counts | 2136 | 1001/2136 (47%) | 1484/2136 (69%) | 0.733 |  |  |  |
| tau 1 | 2136 | 1064/2136 (50%) | 1510/2136 (71%) | 0.726 | +0.006 | 0.006 | +1.2 |
| tau 2 | 2136 | 1075/2136 (50%) | 1518/2136 (71%) | 0.708 | +0.024 | 0.004 | +6.6 |
| tau 3 | 2136 | 1068/2136 (50%) | 1524/2136 (71%) | 0.707 | +0.025 | 0.003 | +9.1 |
| tau 5 | 2136 | 1048/2136 (49%) | 1519/2136 (71%) | 0.711 | +0.021 | 0.002 | +11.4 |
| runs | 2136 | 1043/2136 (49%) | 1485/2136 (70%) | 0.722 | +0.010 | 0.003 | +3.1 |
| cadence | 2136 | 923/2136 (43%) | 1458/2136 (68%) | 0.792 | -0.059 | 0.005 | -10.9 |

Against tau 3 alone:

| model | n | top 1 | top 3 | mean Brier | paired gain | standard error | z |
|---|---|---|---|---|---|---|---|
| runs | 2136 | 1043/2136 (49%) | 1485/2136 (70%) | 0.722 | -0.015 | 0.002 | -6.8 |
| cadence | 2136 | 923/2136 (43%) | 1458/2136 (68%) | 0.792 | -0.085 | 0.005 | -15.4 |

The launches with notice areas (part C's set, n=833):

| model | n | top 1 | top 3 | mean Brier | paired gain | standard error | z |
|---|---|---|---|---|---|---|---|
| counts | 833 | 292/833 (35%) | 500/833 (60%) | 0.836 |  |  |  |
| tau 1 | 833 | 327/833 (39%) | 503/833 (60%) | 0.847 | -0.010 | 0.010 | -1.1 |
| tau 2 | 833 | 333/833 (40%) | 506/833 (61%) | 0.819 | +0.018 | 0.006 | +2.8 |
| tau 3 | 833 | 326/833 (39%) | 507/833 (61%) | 0.815 | +0.021 | 0.005 | +4.6 |
| tau 5 | 833 | 320/833 (38%) | 502/833 (60%) | 0.817 | +0.019 | 0.003 | +6.2 |
| runs | 833 | 314/833 (38%) | 484/833 (58%) | 0.837 | -0.001 | 0.006 | -0.2 |
| cadence | 833 | 280/833 (34%) | 468/833 (56%) | 0.906 | -0.070 | 0.009 | -7.8 |

tau 3 against counts by year:

| year | n | counts top 1 | tau 3 top 1 | paired gain | standard error | z |
|---|---|---|---|---|---|---|
| 2012 | 45 | 25 | 23 | +0.000 | 0.003 | +0.0 |
| 2013 | 66 | 26 | 28 | -0.012 | 0.004 | -3.0 |
| 2014 | 86 | 38 | 35 | -0.012 | 0.008 | -1.5 |
| 2015 | 83 | 37 | 38 | -0.020 | 0.008 | -2.6 |
| 2016 | 78 | 40 | 39 | -0.008 | 0.011 | -0.7 |
| 2017 | 80 | 40 | 40 | +0.004 | 0.011 | +0.4 |
| 2018 | 109 | 47 | 49 | +0.019 | 0.011 | +1.8 |
| 2019 | 95 | 45 | 46 | -0.007 | 0.013 | -0.6 |
| 2020 | 103 | 32 | 43 | +0.039 | 0.014 | +2.8 |
| 2021 | 143 | 54 | 67 | +0.038 | 0.016 | +2.3 |
| 2022 | 176 | 71 | 78 | +0.035 | 0.012 | +2.9 |
| 2023 | 210 | 102 | 106 | +0.047 | 0.009 | +5.4 |
| 2024 | 250 | 122 | 132 | +0.036 | 0.008 | +4.4 |
| 2025 | 319 | 171 | 180 | +0.039 | 0.007 | +5.8 |
| 2026 | 293 | 151 | 164 | +0.033 | 0.008 | +4.3 |

tau 3 against counts by site (40 or more launches):

| site | n | counts top 1 | tau 3 top 1 | counts top 3 | tau 3 top 3 | paired gain | standard error | z |
|---|---|---|---|---|---|---|---|---|
| Cape Canaveral | 445 | 234/445 (53%) | 247/445 (56%) | 344/445 (77%) | 354/445 (80%) | +0.045 | 0.007 | +6.7 |
| Vandenberg | 276 | 175/276 (63%) | 182/276 (66%) | 223/276 (81%) | 233/276 (84%) | +0.035 | 0.007 | +4.9 |
| Jiuquan | 223 | 53/223 (24%) | 62/223 (28%) | 103/223 (46%) | 103/223 (46%) | +0.007 | 0.009 | +0.8 |
| Baikonur | 177 | 101/177 (57%) | 105/177 (59%) | 142/177 (80%) | 146/177 (82%) | +0.009 | 0.008 | +1.2 |
| Xichang | 165 | 58/165 (35%) | 60/165 (36%) | 96/165 (58%) | 98/165 (59%) | +0.013 | 0.009 | +1.5 |
| Kennedy (KSC) | 127 | 51/127 (40%) | 57/127 (45%) | 80/127 (63%) | 84/127 (66%) | +0.023 | 0.013 | +1.7 |
| Taiyuan | 122 | 23/122 (19%) | 28/122 (23%) | 63/122 (52%) | 65/122 (53%) | -0.002 | 0.012 | -0.1 |
| Kourou | 116 | 59/116 (51%) | 60/116 (52%) | 84/116 (72%) | 85/116 (73%) | -0.001 | 0.008 | -0.2 |
| Plesetsk | 100 | 63/100 (63%) | 64/100 (64%) | 86/100 (86%) | 86/100 (86%) | +0.027 | 0.012 | +2.3 |
| Mahia | 89 | 39/89 (44%) | 43/89 (48%) | 61/89 (69%) | 61/89 (69%) | +0.063 | 0.010 | +6.6 |
| Sriharikota | 64 | 23/64 (36%) | 23/64 (36%) | 41/64 (64%) | 44/64 (69%) | +0.016 | 0.021 | +0.8 |
| Wenchang | 45 | 14/45 (31%) | 21/45 (47%) | 26/45 (58%) | 27/45 (60%) | +0.071 | 0.023 | +3.1 |
| Tanegashima | 44 | 14/44 (32%) | 15/44 (34%) | 28/44 (64%) | 31/44 (70%) | -0.013 | 0.014 | -0.9 |

Site-by-year cluster bootstrap of the tau 3 gain (245 clusters, 2,000 draws, seed 1): 95% range +0.017 to +0.034.

## Not measured here

- NGA warnings and archived FAA TFRs carry no independent launch label in the stored data; their joins use the rule part B measures.
- PAI news and social reporting: no stored ledger of reports with their times, so nothing to score yet.
