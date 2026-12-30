# Launch method (`launch-1.91`, 30 Dec 2026)

Launch maps the airspace and sea areas states close for launches, stage drops and reentries, keeps their
history, and says which scheduled launches coincide with them. Observations, and Launch's own scored calls on them. A call is a
forecast and is never an alert.

What Launch says of a launch before it flies, the rule that scores it, and how a method change is accepted:
[predictions.md](predictions.md).

1. **History** comes from Launch's charted notices (a Google My Maps export of 13 Nov 2026). One name per event groups its
   closure polygons, flight-path lines and points. Each closure polygon is kept as charted and, when its text is
   a NOTAM, checked against what Launch's parser reads from that text (largest vertex distance; "agrees" within
   5 NM). The map's exercise layer is not imported: it holds scenario text, not public notices.
   **Charted pads** (`catalog.charted_pads()`, launch-1.90): an area's azimuth, distance and implied inclination run from
   the launch site the event's line touches, at either end; for a line that touches none, from the site of the launch
   charted for the same state at the same time, or from a pad given by hand with its source (`pads` in
   `history/chart_reviews.json`). Until 30 Dec 2026 they ran from the line's first point, which for 44 events was
   not the pad: the LM-8A of 4 Aug 2026 read azimuth 325.3 for 142.9. The lines stay as drawn. An air
   or sea launch that none of these places keeps its line's first point.
   **Window joins** (Joey0609's notices, `catalog.joey_window_join`): a notice joins the orbital launch whose time
   its window holds (2 h either side), from a pad within 5,000 NM, the nearest pad first.
   **launch-1.3** (9 Dec 2026): when several launches qualify, those whose vehicle has the closure signature come
   first: an earlier launch of that vehicle with a notice area within 60 NM of one of this notice's areas (a notice
   NotamForChina lists for it, or one a first window pass joins to it). With none, the rule stands. Back-test part B
   (700 notices NotamForChina or the charted notices list): right 612 to 617, wrong 15 to 10.
   **launch-1.70** (24 Dec 2026): a notice from Joey0609 or a forum that no timed launch joins goes to the one flight of its own
   state that GCAT dates that day with no time (`catalog.day_join()`): open 24 h or less from that UTC date, an area
   within 5,000 NM of the pad and 1.25 times the range GCAT gives. Such a join is marked `day_only`. Five notices join
   two missile flights, against 0.46 by chance ([day-join.md](../docs/validation/day-join.md)).
   **Sea and coastal warnings** (`launch/seawarn.py`, 18 Dec 2026): NAVAREA, NAVIP and coastal (PRIP) warnings that
   name rocket launching, missile firing or falling rocket parts, from the Russian weekly Notices to Mariners, and
   warnings quoted on two forums (NGA's, NAVAREA, NAVTEX). Days and times are read only in listed forms and checked
   against the warning's own cancel time; one that does not fit has no window and joins nothing. A Russian
   warning joins the nearest launch in its windows (2 h either side); any other joins by its first window alone, with
   no allowance, because its later windows are backup days and at a busy range another launch often flies in them. The
   launch site must be within 1,200 NM for rocket launching and falling parts, with
   windows of 48 h or less in all (24 h for a launch that is not orbital); farther only for a Russian warning of 6 h
   or less; a Russian warning joins Russian launches only; missile firing joins Russian missile launches within 300 NM;
   missile and gunnery firing joins nothing. The same warnings with their windows moved by weeks give what chance
   would join: about 1 for every 12 ([sea-warnings.md](../docs/validation/sea-warnings.md)). The rest, missile and
   gunnery firing left out, stand as notices with no identified launch; one with a launch near only in a later window is
   left out and counted. A warning is a closure, not proof that
   anything was fired. Their areas are drawn. Since **launch-1.85** (26 Dec 2026) the areas of the warnings Russia
   issued, and of the forum-quoted NOTAMs Russia issued, are also areas of the flown launch's path, beside its other
   notices'. Other states' are drawn and listed only. With the launch's own inclination withheld, 48 of 62 such paths
   end within 5 degrees of the flown heading, against 24 without those areas. With every state's warnings the count
   falls, 584 of 982 against 668, because US warnings cover several launches' areas and backup days. Scheduled
   launches' paths do not change ([sea-forum-paths.md](../docs/validation/sea-forum-paths.md)).
   **Sea warnings over a site's own areas** (**launch-1.59**, 22 Dec 2026): `seawarn.PLACES` lists a launch site's
   own downrange areas, each with the warnings that show it (Plesetsk: Chyosha Bay and Pomorsky Strait in the Barents
   Sea, and the Laptev Sea box of 76-83N 99-137E). A Russian warning over one of them reaches that site's launches
   as a short warning does, whatever its hours, and missile firing there reaches past 300 NM: Russia words the same
   area "rocket launching" in some warnings and "missile firing" in others. A launch GCAT dates to the day with no
   time joins only such a warning whose window overlaps that day (UTC, 2 h either side), marked `day_only`; allowed
   everywhere, those joins were mostly chance (10 against 7.2). SeeSat-L, the satellite observers' mailing list, is a
   third source of warning texts (archived copies first, else the list itself at its crawl delay); a warning posted
   only as an image is transcribed into `history/sea_transcribed.json`. `history/navarea_numbers.json` lists every
   NAVAREA XIII, XX and XXI number an issue prints, cancels or lists in force, and which have no text held. On the
   same warnings, 612 join against 50.6 by chance (606 against 49.2 with the earlier rules).
   **Named ASAT** (**launch-1.58**, 22 Dec 2026): a name that says ASAT or Nudol gives the programme "ASAT test
   (named, unconfirmed)", never a graded test; the graded ones come from the reviewed list (ASAT tests, below).
   **Reviewed charted names** (**launch-1.58.1**, 22 Dec 2026): `history/chart_reviews.json` keeps a charted name as
   charted, the record of what the chart said, and adds a note marked "unsupported" with its evidence and sources
   (`review` on the charted event, `chart_reviews` on the joined launch's card). A name so reviewed is not "named,
   unconfirmed" and carries no ASAT programme. The four events of 20-30 Oct 2025 charted as a possible (Nudol) ASAT
   test are reviewed so: GCAT lists no Nudol flight after 2021-S86 and lists the Yars 2025-S53 and Sineva 2025-S54 on
   22 Oct 2025; their areas are Yars and Sineva fall areas. They join those launches; nothing is deleted.
   **Pads** (`launch/pads.py`): each flown launch carries the pad it left from (`pad_code`) and where that
   reading comes from (`pad_from`). GCAT's launch list names the pad for most launches (2,252 of 2,284 orbital
   ones on 9 Dec 2026); one it gives with a question mark is kept and marked. Where GCAT names none, a
   published source that does is used (`history/pad_fixes.json`, reviewed by hand, source shown). Failing that,
   the vehicle rule: when the same vehicle's other launches from the same site within 3 years whose pad GCAT
   names, at least 2 of them, all left from one pad, the launch is given that pad and marked as inferred. The
   rule reads orbital and suborbital rockets only, not missiles, whose launchers move. It is checked on every
   run by hiding each pad GCAT names and asking the rule for it: on 9 Dec 2026 it answered for 1,766 launches
   and named GCAT's pad for 1,754 (12 wrong, 0.7%). A scheduled launch keeps Launch Library 2's name for its
   pad and takes GCAT's code when at least 2 flown launches that Launch Library 2 listed under that name all
   carry one code; matching the two sources by map position was tried and named GCAT's pad for only 14 of 18
   launches, so it is not used. Pad names and positions are GCAT's launch-point table. A record's flight path
   still starts at the site position, not the pad's.
2. **Parser** (`launch/notam.py`): ICAO NOTAM header, Q-line and items A-G; shapes from the E) text (polygons,
   circles) or, only when the text has none, the Q-line circle marked approximate. Unreadable coordinates are
   listed, never guessed. "Relayed" means the text names a state other than the issuing FIR's. A Q-line may leave
   the traffic, purpose and scope fields empty, as the US oceanic FIRs do ("KZAK/QWMLW////000/999/"), and is still
   read (launch-1.78: 23 forum-quoted debris notices for launches from 2021 to 2026 were dropped before).
   **launch-1.1** (8 Dec 2026): also read are dashed degrees-minutes-seconds (35-52-59N/126-47-40E), decimal degrees
   (22.545113N 091.333112E), a radius written first ("2NM RADIUS OF <coord>", "2 NMR <coord>"), "CENTERED AT <coord>
   WITH RADIUS OF 50KM", and an arc inside a boundary ("CLOCKWISE ON A 20NM ARC CENTERED ON <coord> TO"), which is
   drawn as an arc and no longer splits the boundary or makes its centre a vertex. A labelled list ("AREA 1: ...
   AREA 2: ...", "A: ... B: ...") is one area per label. Any other coordinate-like token (a degree sign, a garbled
   symbol) is listed as unread. From 9 Dec 2026 also read: N11-31.850 E043-10.723, and
   "<coord> FOR 5 NM RADIUS". A circle near the antimeridian stays one continuous ring and its centre is taken
   across it. The browser copy (`site_src/notam.js`) reads the same forms.
3. **Patterns** (`launch/patterns.py`): per pad, closure azimuths in 5-degree bands with the inclination each
   implies (cos i = cos(lat) sin(az), LA-ASM-1); drop zones used by three or more events within 25 NM; window
   lengths; notices per FIR per year; launch hour by actor. Counted, not predicted. A drop zone's countries are counted by
   event, as its events are, and a median of an even count is the mean of the two middle values (both launch-1.90).
4. **Matching** (`launch/live.py`; since 25 Nov 2026 the scheduled launches are Launch's own records that Launch
   Library 2 lists, item 5, not Orbit's copy), three named levels: time (Orbit's rule, widened from 4 h on 22 Nov 2026: NET in
   a window of 6 h or less, or up to 1 h before it opens; Ariane 6 VA271's own areas ran 4.9 to 5.7 h); time and place (also within 30 NM of the pad, or inside an azimuth band the pad's
   charted history has; where that history rests on under 10 events, as at most US pads, also on the launch azimuth,
   +-5 degrees, of an inclination GCAT shows flown five or more times from the site, within 1,500 NM, added 24 Nov
   2026 after NG-25's and USSF-380's own areas read time only (from launch-1.50, 21 Dec 2026, launches within 1 degree
   of the inclination count together, not in half-degree bins: [validation](../docs/validation/flown-near.md); from launch-1.51, 21 Dec 2026, an area whose notice names another listed launch and not this one is not placed for this one, by any of these: [validation](../docs/validation/names-other.md); from launch-1.66, 23 Dec 2026, nor is an area whose notice names a vehicle this launch does not fly on, or whose twin does, a notice with the same window over the same ground: [validation](../docs/validation/names-vehicle.md); from launch-1.52, 21 Dec 2026, a window of over a day and up to 7 days that opened at most 12 h before NET counts like a long window, with the place: [validation](../docs/validation/opening.md)); within 1,500 NM where the pad has neither; or, for a far area, under the launch's own ground
   track, on the orbit its farthest place-matched area implies, within 150 NM of the area at a time its window allows,
   10 to 110 minutes after NET, over a rotating earth: an upper stage's disposal area, added 24 Nov 2026 after
   NG-25's South Pacific areas read time only; a launch with no place match has no direction and gets none; from
   launch-1.55, 22 Dec 2026, an area within 1,500 NM of the pad that the track alone ties must also lie within 60
   degrees of a bearing flown from the pad, a launch azimuth of an inclination GCAT shows flown five or more times
   from the site or one of its charted bands, else it stays time only and its row says why (`track_aside`): a low
   orbit's track comes back near the pad after most of a revolution, and Starship Flight 16's had tied a Falcon 9
   booster's area off Baja, 1,121 NM west of Starbase, about 90 minutes after NET: [validation](../docs/validation/track-corridor.md); from
   **launch-1.72**, 24 Dec 2026, nor does the track tie an area beyond 1,500 NM whose NOTAM names no space activity and no
   vehicle, or warns of a reentry nobody controls (`noticename.not_downrange()`): [validation](../docs/validation/far-text.md)); or, also from
   launch-1.72, where the notice says the launch is from a known place ("SPACE LAUNCH FROM BOCA CHICA",
   `noticename.launch_place()`) and one listed launch from within 30 NM of it, its time known to the hour or better, falls in the
   notice's windows (`named_place`; such an area gives the orbit only where no other does): [validation](../docs/validation/named-place.md); grouped (GCAT has since dated a launch from that site inside the window).
   None says an area is for a launch.
   **Windows** (launch-1.1, 8 Dec 2026): an NMS notice's windows are its D) schedule read as dated windows
   (`notam.schedule_windows`: "15 2325-2359, 16 0000-0040", "16-20 0500-1900", "DLY 1500-0300", "BTN 0435-0530 ON
   19,22,24 NOV"), else B) to C). A notice of several days with short daily windows now matches a launch in one of
   them, and a launch between them matches none; a notice naming the mission still counts over its whole B) to C)
   span. Back-test: `docs/validation/backtest.md`.
   **Times read in full** (15 Dec 2026): a notice's B) is the start of its first period and C) the end of its last,
   so a read whose windows do not reach both has lost a period (`notam.schedule_faults`; on 14 Dec the first of two
   ON groups was lost, ideas#1117). Such a notice, or one whose D) does not read, says so on its card and is listed
   in `data/faults.json` (`launch/faults.py`, schema `launch-faults/1`) for the suite watchdog. Dated periods
   ("2612082200 TO 2612082330") are read. On 15 Dec all 524 notices then in the NMS ledger read in full.
   **Named** (22 Nov 2026), beside the level: the notice's text has the launch's mission designator (a word of letters
   and digits in LL2's mission name, hyphens ignored, such as NROL-136), which also lets a window of up to 7 days
   match; or the vehicle's name (ARIANE 6 for an Ariane 64) where the place fits too. A match named by its mission is
   kept with the launch and may set its live path like a time-and-place match. Still a coincidence of words.
   **launch-1.21** (14 Dec 2026): the vehicle's name also counts where the place does not fit, when the listed time lies
   inside one of the notice's windows of 6 hours or less and no other listed launch of that vehicle falls in any of them
   (`live.only_one`). The drop areas of a launch that turns after liftoff, as from Kourou to a sun-synchronous orbit,
   lie off the orbit's bearing. Such a row stays at the level "time", and its area feeds no inclination, path, orbit
   plane or repeat-area call: the name says whose notice it is, not where the launch goes
   (docs/validation/named.md).
   **launch-1.76** (24 Dec 2026): the version may be left out of the name ("STARSHIP" for a Starship V3), and a notice
   that gives the listing's own flight number after the name ("STARSHIP FLT-16", `named_by` "flight") is that launch's
   wherever its area lies. One that gives another flight's number is not tied to it by place or by name
   (`live.other_flight()`). A reentry area tied by name alone (`named_return`) gives no expected liftoff and no window for
   the notice tie, since it may be the return from an earlier day's attempt (docs/validation/flight-name.md).
   **Off the live view** (`nms.off_live()`, 22 Nov 2026): a kept NOTAM whose text says it is an amateur rocketry
   window, no longer in force or an aerodrome notice, or, without space words (space, satellite, orbit, reentry,
   debris, rocket launch), a missile firing, an airdrop or airlift, a military exercise, an explosives demolition, a navaid flight
   inspection or a taxiway or landing-zone notice (5 Dec 2026), volcanic ash, air traffic routing round flying activities, an equipment test, a public event (light show, fireworks, race, air show) or an aerial survey (**launch-1.2**, 9 Dec 2026), or a stated ceiling under 10,000 ft (24 Nov 2026), or a prohibited area with no launch word, stays in the closure
   ledger, matches no launch, and is hidden on the Live map and list until the viewer turns such notices on. Terse notices ("AIRSPACE CLSD", "ACT") say nothing and stay.
   **Closure with no listing** (`launch/unlisted.py`, 21 Nov 2026): a window of 6 h or less in the next 14 days, within
   450 NM of a site with launch-timing history, with no exactly dated listed launch within 100 NM of that site in any
   of the notice's windows, and no time-and-place match to a listed launch elsewhere. A listing dated only to a day or
   month is named beside it. It says the schedule shows nothing for a closure, not that a launch is coming.
   Each such row is also a record in the upcoming store (25 Nov 2026, Ascent step 1b): source `closure`, id
   `upcoming:closure:<notice key>` (kept while any of its notices stays in a row), NET the window's opening with
   precision "closure window". When a source lists an exactly dated launch within 100 NM of the site inside the
   window, the two records are joined and the one seen first keeps its id. A closure record is never a listing.
   **launch-1.22** (15 Dec 2026): notices from one state issued within 30 minutes of each other, every window of each
   overlapping a window of the other, are one row, an area no site lies near included. A row names its site only
   where every area fits a launch from it: the areas more than 50 NM from its pad lie within 90 degrees of bearing of
   one another (one launch's areas: 43 degrees at most, 7.5 for 95 in 100, over 239 of NotamForChina's launches;
   docs/validation/together.md). Where none fits, the site reads Unclear, with each area's bearing and distance from
   the site its areas are near (`unlisted[].site_call`, `geometry`), and there is no expected liftoff, on the row or
   on its areas, and no vehicle call.
   **launch-1.71** (24 Dec 2026): each of those areas must also lie within 25 degrees of a heading a launch to orbit
   has flown from the site (the launch azimuths of the inclinations GCAT shows from within 100 NM), or the site reads
   Unclear, with the bearing and how far off it is. Left out one at a time, no launch of NotamForChina's 386 had an area
   more than 12 degrees off. A missile's heading is not in GCAT, so a missile test on a heading no orbital launch flies
   reads Unclear too. Sea launches, whose position moves, are not tested (docs/validation/site-heading.md).
   **launch-1.25** (17 Dec 2026): the review of an untied launch counts no notice whose window runs over 7 days, and
   a review made by an earlier method version is replaced by the next one.
   **launch-1.27** (17 Dec 2026): a review that finds no notice names where one would have been published: the FIRs
   and NGA warning areas that carried the notices of earlier launches from the pad, and how many notices from each FIR
   Launch read near liftoff ([predictions](predictions.md#untied)).
   **launch-1.26** (17 Dec 2026): the review's rules carry a version of their own (`untied.VERSION`); a review made by
   an earlier one is made again at the next build, however long ago the launch flew.
   **launch-1.24** (17 Dec 2026): each launch that flew with no notice tied to it, or that no schedule listed
   beforehand, gets a review after liftoff naming what was missed (`launch/untied.py`; [predictions](predictions.md#untied)).
   No reading, match or hit rule changes.
   **launch-1.23** (17 Dec 2026): a notice whose windows ahead all run over 6 h, up to 24 h, is a row where an area
   fits the nearest site's history in place, by the rule the time-and-place match uses on long windows (a band or an
   orbit flown from the site, within 1,500 NM; nearness alone at a pad with no history is not enough). The sites read
   are those with timing figures and every other site with 10 or more launches to orbit since 2016 in GCAT, more than
   100 NM from one with figures (Plesetsk, Baikonur, Vostochny, Vandenberg, Kourou and others). Such a row says the
   window is long and why it is shown (`unlisted[].long`), and gives no expected liftoff. Back-test on the NMS ledger,
   19 Oct to 15 Dec 2026: long notices that fit the site in place flew 3 of 16 times, short ones near a site 28 of 89
   (`docs/validation/long-windows.md`). Too few to quote as a rate.
   **launch-1.56** (22 Dec 2026, `launch/unlistedpath.py`): a row's far areas, and an estimate where earlier launches
   used its areas. (1) An NMS area that one state filed with the same B), C) and D) as a notice kept for its own
   reasons, bounded in its text, surface to unlimited, open 7 days or less, is kept too (`kept` "companion"): Russia's
   E1093/26 USTV (Western Siberia, about 900 NM east of Plesetsk) beside Q4578/26 and Q4579/26 ULLL, 22-27 Dec 2026.
   (2) An area near no site joins a row on its ascent line (within 1,500 NM of the pad and 10 degrees of the bearing
   to the row's farthest area, beyond it; `ascent`), or under the ground track, 10 to 110 minutes after liftoff, of an
   orbit flown from the site on that bearing (`downrange`: the debris of the launch far downrange, Australia's
   E4713/26 YMMM and New Zealand's B6170/26 NZZO south of Tasmania, about 37 minutes after a Plesetsk liftoff on a
   63-degree orbit). Either way its windows must cover at least half of one of the row's windows moved on by the pass
   time, and it must open no more than 24 h before the row's first. A downrange area gives the row no window and no
   path point. (3) Where earlier launches used the row's areas (`repeats`), the row carries `estimate`: the pad most of
   them flew from, the median of their inclinations with the range, a path through the row's areas on that
   inclination by the rules of a listed launch's live path (the pad's flown corridor, no turning back, the far point
   of earlier launches with the same near areas), its azimuth and the areas it goes through, and a payload-series
   call for the vehicle where the vehicle call is made. The Live map draws the path dashed, with a card, until a GCAT
   launch from the pad flies in one of the row's windows (`flown`). None of it says a launch is coming
   (`docs/validation/unlisted-path.md`).
   **launch-1.57** (22 Dec 2026, `live.disposal`): an upper stage's disposal area is its own part of "Reentry and
   space debris" on the Live map, apart from a notice whose words say reentry or debris (most say only "rocket
   launching"). An area is one where it is far downrange of a closure with no listed launch (launch-1.56's
   `downrange`); or tied to a scheduled launch (time and place, grouped or named) at least 1,000 NM from its pad and
   past the climb's first pass (its ground-track pass more than 20 minutes after NET, its window opening 30 minutes or
   more after NET, or, with no pass read, beyond 2,500 NM); or tied to nothing, 2,000 NM or more from every site GCAT
   shows a launch from since 2016, with windows of 6 h or less. The area carries `disposal` {by, ...}; the card says
   why. It names no launch the matching has not tied (`docs/validation/disposal.md`), except, from **launch-1.66**, the
   one listed launch whose name or vehicle the notice gives, opening 30 minutes to 6 hours after its listed time; from
   **launch-1.67** such an area joins no closure row with no listed launch.
   **Live paths** (`catalog.live_paths()`, 21 Nov 2026): a scheduled launch's estimated path runs through the matched
   areas within 2,500 NM of its pad, by the same rule as History's paths. A time-only match counts only within 15
   degrees of the launch's expected bearing, and a NET known only to the day ties nothing (from launch-1.14, nothing but its day-listing rows). A launch with no area on
   its ascent had no line on the Live map until launch-1.44. From **launch-1.68** (24 Dec 2026) a launch with nothing to give it
   a bearing (no estimate, only the site's usual corridor, or an assumed branch) takes that of two or more time-only areas
   on one line from the pad, 100 NM or more apart and one 500 NM or more out (`catalog.line_areas()`,
   [line-areas.md](../docs/validation/line-areas.md)).
   **launch-1.44** (19 Dec 2026): every scheduled launch has a path or says why not (`catalog.fill_paths()`). One with no
   closure area on its path, and nothing listed that gives a heading, takes a path from flown history: its vehicle's last
   launch from the pad, else the site's most-used charted corridor, else the bearing flown most from the pad, else that
   of the nearest site of the same country within 1,000 NM. `path.fallback` says which (`vehicle`, `corridor`, `site`,
   `nearby`), `path.borrowed` the launch it is taken from, and the basis calls it a weak estimate. It is worked out after
   the closure areas are read, so it never ties an area to a launch; the basis names an area that fits the launch's time
   and lies off the path. A launch with none has `path_why`. The Live map draws estimates with no closure area on them as
   lighter dotted lines, without an onward ground track where they come from past flights. Vega-C is now read as one
   vehicle in both spellings ("Vega-C", "Vega C"). Back-test: `docs/validation/flown-fallback.md`.
   **launch-1.54** (22 Dec 2026): a path must be a plausible ascent. In the runs from 18 Dec 2026 21:56 UTC to 19 Dec
   15:46 UTC Starship Flight 16's live path ran west from Starbase on 285.6 degrees to B5691/26 MMFR, 1,121 NM out off
   Baja (a Falcon 9 booster's area, "REENTRY OF ROCKET SPACEX 15-21 STAGE 1"), and its onward track, easing to that
   area's reading of 32.4 degrees, turned north over Utah and back east across the United States to the Atlantic;
   every launch from the pad had flown 96-100 degrees. Three rules:
   - *The pad's flown corridor* (`catalog.pad_corridor()`): the bearings from the pad to the area points of each
     earlier launch from within 30 NM whose own closure areas set its path. With three or more such launches, a live
     area more than 60 degrees from every one of them is set aside before the path is read, and its row says so
     ("set aside: outside the pad's flown corridor (95-100°, ...): 169° off the nearest"). An area within 15 degrees
     of the launch's expected bearing is kept whatever the corridor: a pad's corridor can be thin (Cape Canaveral's
     SLC-40 had four launches read from their own areas, and Cygnus NG-25's areas lay on the station's heading, off
     all four).
     A pad with fewer launches, a coarse pad (a sea or air launch, a region) and a suborbital launch keep the old
     reading. A new corridor from a pad is not drawn through its areas until a launch on it has flown.
   - *The branch of an inclination* (`catalog.flown_branch()`): a path from an inclination alone whose branch was
     assumed north-going (no charted corridor, no usual direction for the site) takes the branch that launches from
     the pad to within 5 degrees of that inclination flew. Flight 16's estimate before its areas was the assumed
     north-going branch of 30.5 degrees (72.5), which set its ascent areas aside as off that bearing.
   - *No turning back* (`ascent.route()`): a point reached on a leg more than 90 degrees off the first bearing from the
     pad is not drawn through, the farthest included, and the onward heading from the last area does not turn the line
     back either. Where the nearest and the farthest lie on opposite sides of the pad, the nearest still goes (the
     farthest keeps the direction, as before): History's back-test turned two flown launches the wrong way otherwise. On the map the onward ground track is not drawn where the
     path's heading and the inclination it eases to go opposite ways round (prograde and retrograde, more than 45
     degrees apart; `site_src/track.js`).
   A notice's own word "reentry" sets nothing aside: Mexico's notices say "DANGEROUS AREA FOR REENTRY OF ROCKET LAUNCH"
   of a launch's own drop zones on the ascent line. Back-test: `docs/validation/plausible-paths.md`.
   **launch-1.5** (10 Dec 2026): a path that bends through its areas runs on from the farthest one. When the launch
   has no payload, station or orbit-class inclination, the heading there is that of the farthest area's own
   inclination reading (`inclination_est`), used only where past launches from the site corrected it
   (`inclination_n` on the match row, new) or a ground track gave it; before, and still without such a reading, the
   path runs on at the last leg's heading. The basis says which.
   **launch-1.74** (24 Dec 2026): a launch listed as sun-synchronous or polar with no payload inclination was aimed
   at 97.6 degrees. It now aims at its programme's inclination when that programme's last 3 to 5 launches to 80-105
   degrees agree within 2 degrees (`catalog.class_inc()`), in History and on the Live tab. OneWeb flies 86.5 to 87.9
   degrees, and OneWeb L21 (7 Dec 2026) ended 9.6 degrees off. Where an assumed inclination lies more than 5 degrees
   off the line of the launch's own closure areas, the basis says the heading beyond the areas is unclear.
   [class-inclination.md](../docs/validation/class-inclination.md).
   **launch-1.69** (24 Dec 2026): a listing whose NET is known only to the week, the month, the quarter or the year
   (`live.coarse()`) carries a placeholder date (Launch Library 2 gives such a listing the last moment of its period,
   often 31 Dec 00:00 UTC), and a window that holds a placeholder says nothing. Such a listing now takes no match row
   and keeps no stored closure unless the notice names its mission; a day, a part of a day (Morning, Afternoon, Night)
   and a time are unchanged. On 79 stored runs (27 Nov to 23 Dec 2026), 66 launch-area pairs had been tied through a
   placeholder, 8 of them "time and place", on 5 listings (Globalstar 2-R Mission 2, USSF-31, Mir Demo Flight,
   Ariane 62 Metop-SG B1, Vega-C IRIDE 1); no notice named its mission, so all 66 go. See
   `docs/validation/coarse-listings.md`.
   **launch-1.10** (10 Dec 2026): a listing whose NET is known only to the day (Launch Library 2 precision "Day")
   has no time of day to test. It now takes, by the long-window rule, any window up to 24 h that opens on its NET's
   UTC day, where the area fits in place near the pad, or lies under the ground track timed from the opening of the
   launch's own farthest placed window that day; the row carries `day_listing` beside `long_window`. It matches
   nothing by the short rule: before, its NET's midnight matched whatever short window happened to hold 00:00 UTC,
   as time-only rows. On the 10 Dec 2026 snapshot (15 listings, 3 known to the day): 7 such time-only rows gone
   (Starlink Group 15-19 and Vega-C IRIDE 1 against Japanese and Philippine notices, Angara 1.2 against W1680/26),
   2 rows added (Starlink Group 15-19: B5591/26 near Vandenberg, A1594/26 under the track), and the Angara 1.2's
   areas, its NET given at its window's opening, unchanged.
   **launch-1.8** (10 Dec 2026): every heading worked out from an inclination (the azimuth from the pad, the heading
   after the last area, the tests of an area's bearing against the orbit) is now a heading over the ground: the
   heading in space (cos i = cos(lat) sin(az)) less the ground's own eastward speed, for an orbit 400 km up
   (`catalog.ground_heading()`), as the onward track reads it back. From Taiyuan's stage-2 area a 97.5-degree orbit
   heads 191.3 degrees over the ground, not 187.8. A live path with no payload inclination carries the reading it ran
   on (`path.inc_est`), and the onward track eases to it. Back-test: `docs/validation/frame.md`.
   **launch-1.9** (10 Dec 2026): a path that runs straight through its areas is drawn to its farthest area point (the
   centre of the farthest areas grouped as one), the point the bend test measures against, not on the single farthest
   area's bearing; the basis says "the farthest closure areas' centre" where the two differ.
   **launch-1.12** (10 Dec 2026): an area nearer than 600 NM has its inclination reading corrected on past launches'
   areas at a like distance (`incbias.reading()`; flown paths now carry `pts`, the area points they were read from,
   and `history/inc_bias.json` gains `area_samples`); each row carries the spread of the errors that corrected it
   (`inclination_sd`). A scheduled launch gains one reading with a range (`live.inclination`: the corrected readings of
   the areas on its path, weighted by distance squared over each one's spread and width; the range held GCAT's
   inclination for 85% of past launches), which the onward track eases to. Each closure row may carry `stage`, the
   likely role of an area at its distance and bearing from the vehicle's past launches from the site (`stages.py`:
   first stage, fairing or middle stage, upper stage), never a finding that the area is for the launch. Numbers:
   `docs/validation/inclination.md`.
   **launch-1.14** (10 Dec 2026): a live path for a launch listed only to the day. Since launch-1.10 such a listing
   matches the areas whose windows open on its UTC day where the place fits (`day_listing` rows), but the live
   path still tied nothing to it, so the Live map drew no line for it. Its path now runs through those areas, by
   the same rule as any other launch's except that no time of day is tested against their windows; the basis says
   the areas count by day and place. Any other row of a day listing still ties nothing. On the 11 Dec 2026
   snapshot: the Angara 1.2 from Plesetsk gains a path through its four areas 462 to 634 NM out.
   **launch-1.7** (10 Dec 2026): a window of more than 6 h, up to 24 h, now counts as time and place where the
   area also fits in place within 1,500 NM of the pad by the pad's own history (nearness alone, at a pad with no
   history, does not count), or, farther out, lies under the launch's ground track; the
   row carries `long_window` and its basis gives the window's length. Alone, a window that long matches nothing, and
   there is no time-only row for one. Before, such a window matched nothing at all: the areas for an Angara-1.2
   launch from Plesetsk (Q3691/26, B2006/26, A5922/26; 0600 to 2100 UTC daily from 11 Dec 2026) were on the map
   beside the listing and tied to no launch. Replayed over the notice ledger (18 Nov to 10 Dec 2026, 44 flown
   launches): 3 more areas placed on one launch, none more placed on several. A stored closure from such a match
   keeps the notice's other long windows, so a launch that slips to a reserve day keeps its areas.
   **launch-1.6** (10 Dec 2026): a launch's far notice can be issued days after its near ones, and a line through
   the near areas alone can miss the far area by tens of miles. An orbital launch's path through its live areas now
   runs on toward where earlier launches had their farthest area (`catalog.analog_far()`), when any match: flown
   orbital launches from within 30 NM of the pad that have an area point within 10 NM of each of this launch's area
   points and a farthest area, within 2,500 NM, farther out than this launch's by more than the width areas are
   grouped at (60 NM or 12% of the distance). The far point is the median of the farthest points of the last three
   such launches (one is enough). The path runs to it from the last live area and on at that leg's heading; the
   basis names the launches and says the point is an estimate from past launches, not a notice, and the path carries
   `analog` (the point and the launches' ids). With no such launch the path is drawn as before and the basis says
   none was found. Paths of flown launches do not change. Back-test: `docs/validation/far-area.md`.
   **launch-1.75** (24 Dec 2026): an earlier launch matches when it has an area point within 10 NM of this launch's
   farthest area point; the nearer points no longer have to match as well. On 432 flown launches with the farthest
   area removed, the rule applies to 273 in place of 256, and launches whose far area the path misses by 25 NM or
   more fall from 70 to 67. The Taiyuan launch of 11 Dec 2026 would have taken its far point from the launches of
   9 Mar 2023, 13 Nov 2024 and 16 Dec 2025 (miss 13.5 NM, against 44.4 for the line through its near areas).
   **Expected time** (`timing.expect`, `timing.settle`): an area within 450 NM of a site with launch-timing history
   carries that site's median time from a closure's opening to launch ("if a launch from there, around ..."):
   history, not a forecast. **launch-1.5**: an area that coincides in time and place with a listed launch (or names
   one), none of them from within 100 NM of that site, carries no expected time: the nearest site is not its launch's.
   **The plane a window points at** (`launch/nodetime.py`, launch-1.11): an orbit's plane is its inclination and its
   node (the right ascension of the ascending node). The bearing of the farthest matched area gives the inclination
   (as above); the liftoff time gives the node. At liftoff the pad lies in the plane, so the pad's latitude and
   longitude, the time, the inclination and the heading (north or south) give a geometric node. What closure areas do
   not show (time to orbit, a turn in the upper stages) leaves an offset between that node and the node the payload
   reached, measured per site, vehicle family and corridor (inclination to 5 degrees, sun-synchronous as one, and
   the heading) from element sets of past launches: GCAT's liftoff time, one payload's set (CelesTrak's GP data, the
   18th Space Defense Squadron's, through Orbit), its node carried back to liftoff by the node rate (J2 alone to launch-1.19, with SGP4's second-order
   terms since). Samples:
   each recent launch's earliest set in Orbit's `paths` lane, kept for good (`data/node-sets.json`), and a baseline
   (`history/node_cal.json`) of Orbit's active satellites carried back no more than 120 days (longer spans and
   constellations that raise their orbits after insertion scatter too widely). A key is used from 5 samples whose
   offsets spread (interquartile) 6 minutes or less; with too few of the launch's own vehicle family, the site's
   vehicles are pooled and the row says how many were on that family. **launch-1.17** (14 Dec 2026): a family whose
   offset stands more than 6 minutes from the other families' is left out of the pool, and the pool serves only a
   family it holds a sample of; any other launch has no plane row (docs/validation/node.md). **launch-1.20**
   (14 Dec 2026): where the orbit turns back short of the pad's latitude (142 degrees from Taiyuan) no such plane holds
   the pad, so the offset is measured from the plane that turns back on the pad's meridian at liftoff: in effect, past
   launches' node less the sidereal angle. Such a key serves one vehicle family, is never pooled, needs 4 samples, and
   gives at least 5 minutes either side of the median; its samples may be up to a year old where a rocket body of the
   same launch, carried back on its own, gives the same plane within 2 degrees. The snapshot's `planes_unread` gives
   the reason each other scheduled launch has no plane. For a scheduled launch whose areas match in
   time and place, the liftoff band is the nearest area's opening plus the site's quartiles from `timing.py`, the node
   band follows, and for a sun-synchronous orbit it is given as the local mean solar time of the node (LTDN or LTAN; apparent solar time, up to 16 minutes off, before
   launch-1.17). The
   active satellites in Orbit's `/data/sats.json` whose inclination is within 1 degree and whose node, carried to the
   liftoff, is within 5 minutes of the band are counted by series (the catalog name up to its first number).
   Back-test (`node-cal.json`, rebuilt each run): each sample predicted from the others' median for its key (leave
   one out), and, where the launch had a notice window, the whole chain from the window's opening; at launch-1.11
   only Taiyuan's sun-synchronous corridor qualified (5 launches, median error 1.3 min, 90% within 2.2 min). It is an
   observation about a plane, which many launches share; it names no payload.
   **Estimated element sets** (`launch/estset.py`, `data/estsets.json`, launch-1.15): for a plane row, a set in the
   two-line format, as hobbyist observers publish before launches whose orbit is not public, labelled **Estimate**
   on its face: a search orbit, not an observation; no object has been tracked at these elements; not a prediction
   of where any payload is, and silent on what the payload is. Inclination from the bearing, node at the median
   liftoff (both from the plane row), epoch at the median liftoff, circular, catalog number 99999, and the altitude
   the median mean altitude (GCAT's perigee and apogee) of at least 5 past successful launches from the site in the
   same inclination band, low orbits only (LEO, sun-synchronous or polar, space station: GCAT gives GTO and GEO
   launches a parking orbit), means under 150 km left out, and none where those launches' quartiles spread more than
   150 km, or where Launch Library 2 lists the launch for a higher orbit. The set places nothing along the orbit: it
   gives the plane and the period. Its inputs and assumptions are listed beside it on the Live tab. The first
   estimate made for a launch stands; once the launch's first catalogued set is in `data/node-sets.json` the estimate
   is withdrawn and scored against it (inclination in degrees, node in minutes, mean altitude in km, estimate less
   catalogued), and kept. Estimates are never in the feed or the snapshot. A hobbyist's own published estimate, when
   linked, is credited to its author with its date and marked as that author's, linked and not copied; none is
   collected. Back-test of the altitude basis at launch-1.15, against the 12 first sets kept so far whose key has an
   altitude: median error 144 km (0 to 545), the estimate lower in 10 of 12 (GCAT's orbit is the insertion orbit;
   payloads raise theirs, and a kept first set can be weeks after launch). The period is the weakest figure.
   **From launch-1.73** (24 Dec 2026) the altitude is the median mean altitude of the active satellites already in
   the plane (the plane row's neighbours, from Orbit's element sets: within 1 degree of inclination and 5 minutes of
   the node band) where at least 3 are there, and the site-and-band median otherwise. The input line says which basis
   was used. An estimate is still made only where the site-and-band basis would make one, so the labelling and the
   cases above are unchanged. Back-test (`docs/validation/altitude.md`): with the plane taken from the launch's own
   set, on the launches where the site-and-band basis makes an estimate and at least 3 neighbours are there, the
   median error was 48 km against 92 km on 7 first sets, and 51 km against 104 km on 22 calibration launches. With the
   plane moved 15 minutes in node or 0.7 degree in inclination, the neighbours' median still had the smaller error in
   all 12 cases tried. The site-and-band median was low in every case, by a median of 72 to 116 km. The neighbours'
   bias ran from 64 km low to 44 km high.
   **Repeat areas** (`launch/repeats.py`, **launch-1.18**, 14 Dec 2026): a scheduled orbital launch whose tied closure
   area, more than 50 NM from its pad, is the same as one an earlier launch from within 30 NM of that pad used carries
   those launches (`live.repeats`). The same: every corner of each ring within 1 NM of a corner of the other, the
   minute of arc that notices are written in. Tied: on the launch's path, or matched in time and place or by group; an
   area that only shares the hours says nothing of it. Where every earlier launch of the same vehicle on the area, its
   payload known, flew one payload series with a name of its own, the launch carries that series as Launch's call
   (`call.payload_series`) with the rate at which such calls were right on past launches: 73% after one earlier launch,
   87% after two or more (148 calls, each read from the launches before it alone; `docs/validation/repeat-areas.md`).
   Otherwise it reads Unknown or Unclear (`state`), with the reason (`why`). Shown on the launch's card and
   in its feed item, where `measures` carries `repeat_areas` and `payload_call`; frozen before liftoff and scored after it
   ([predictions.md](predictions.md#payload-series)).
   From **launch-1.19** (14 Dec 2026) a closure with no listing is read the same way, with the site's pad for the
   launch's, and the call is the vehicle (`unlisted[].call.vehicle`, with the earlier launches in `repeats`): made where
   every earlier launch to orbit on the area flew on one vehicle, right for 86% of past launches after one earlier
   launch and 97% after two or more (253 calls). It is of the vehicle if a launch flies. Otherwise `state` and
   `why` as above. Shown in the closures table, on the area's card and in the closure's feed item (`measures.vehicle_call`);
   frozen when the first window opens and scored by the launch that flies in one
   ([predictions.md](predictions.md#vehicle)). From **launch-1.22** a closure whose site is unclear makes no call
   (Unclear), and the far areas of notices issued with a closure's own count among its areas.
   **Vehicle call for a listed launch** (**launch-1.61**, 22 Dec 2026, `repeats.listed_vehicle`): a scheduled launch
   with a closure area tied to it gets a vehicle call of Launch's own beside the listing's (`call.vehicle`, with
   `listed` and, where made, `agrees`), so the two can differ. On 21 Dec 2026 Launch Library 2 listed a Kuaizhou-11
   from Jiuquan, a Kuaizhou-1A flew, and Launch had only repeated the listing. Two rules, in order. Where earlier
   launches used the launch's areas: the rule above, all of them flew one vehicle (86% after one earlier launch, 97%
   after two or more). Where none did: stage drop distances. The earlier launches from the site whose closure areas
   within 1,500 NM of the pad lie at the same distances from it as this launch's (each area of one within 10 NM of an
   area of the other, whatever the bearing) must all have flown one vehicle; a stage falls about as far downrange
   whichever way the launch heads. Tested on past launches with no shared area, each read from the launches before
   it, that named the vehicle that flew 60 times in 74 (81%; 23 of 33 before 2023, where the 10 NM was chosen, and 37
   of 41 since); confidence is low. It names Kuaizhou-1A for the launch of 21 Dec 2026 and was right on all five
   Kuaizhou launches it read; between Long March vehicles it was right 44 times in 56, and Soyuz-2.1a and 2.1b share
   areas at Plesetsk too often for either rule to say much there
   ([validation](../docs/validation/vehicle-call.md)). The percentage is of naming the vehicle that flew, over all
   past launches. How often Launch is right when it differs from the listing is not measured yet: the scores keep
   `agrees` on each row so it can be. Where no call is made (different vehicles, or nothing to go on) the card shows
   the listing's vehicle alone. Shown on the launch's card as "Launch Library 2 lists X; Launch's call: Y, likely,
   N%"; frozen before liftoff and scored after it ([predictions.md](predictions.md#vehicle)).
   **Far debris areas in History** (**launch-1.80**, 25 Dec 2026, `catalog.far_join()`): a forum-quoted notice whose
   areas all lie more than 5,000 NM from the pads its window holds was left unjoined, because the window join reaches
   only that far. Such a notice now joins a launch when its window holds the launch (2 h either side, or one of its
   daily openings), when its text names the launching state, and when the ground track of GCAT's inclination passes
   within 150 NM of the area 10 to 110 minutes after liftoff, at a time the area's window allows. The track is the one
   the Live lane uses for far areas. When two launches fit, or the notice names no state, it joins nothing. The join is
   marked `by` "track", and its areas set a flight path only when Russia issued it (launch-1.85). On the history files of 25 Dec 2026 it joins 59 of the
   964 unjoined forum notices, among them F3482/21 YMMM south of Tasmania to Tundra #5 (2021-113). Tried on launches
   of other states in the same windows, the track fits 6 of 108 (6%), which puts about 2 of the 59 down to chance
   ([validation](../docs/validation/far-debris-history.md)).
   **Rates rebuilt** (`launch/rerate.py`, **launch-1.81**, 25 Dec 2026): once a month the repeat-area rates are read
   again on every launch flown so far (`tools/launch.py rerate --write`), and each run is logged with the rates before
   and after in `history/rerate_log.json`. A rebuild ships unless a two-year back-test finds rebuilding month by month
   clearly worse than keeping the rates fixed. Launch's scored calls are reported beside it as a check. The first run
   added one vehicle call after one earlier launch (101 of 117). Every rate stayed as it was
   ([rerate.md](../docs/validation/rerate.md), [predictions.md](predictions.md#how-the-rates-are-rebuilt)).
5. **Live lanes:** FAA space-operations TFRs; Orbit's published snapshot (GCAT launches only); NGA warnings and FAA NMS NOTAMs through
   Cordon. The
   NASASpaceflight forum is linked, not collected.
   **Scheduled launches** (19 Nov 2026, from Orbit): one record per expected launch from one or more sources (Launch
   Library 2 first), with Launch's own id; each kind of evidence is named ("listed" so far), none is a forecast.
   Headlines are links only. The LL2 ledger is verified and extended each run; its launches GCAT has not listed are
   provisional until a GCAT launch joins them. Orbit's frozen ledger is read only to begin Launch's when none is held.
   **RocketLaunch.Live** (`launch/rll.py`, 26 Nov 2026): the free tier's next five launches, one request a run, a
   second listing source (`rll`, id `upcoming:rll:<its id>`). A RocketLaunch.Live record and a Launch Library 2 record
   are one launch, and are joined (the one seen first keeps its id), when they share a place word, their NETs are
   within 3 h (36 h when either is dated only to a day or coarser) and their vehicles do not differ ("H-3" and "H3-30"
   agree since launch-1.90; one launch was listed twice until then); with two equally
   near candidates neither joins. Launch Library 2's fields are shown when both hold a record. The free tier gives no
   coordinates or status: a record takes the coordinates of a Launch Library 2 launch at the same place, else none,
   and only Launch Library 2's records go to matching. Every copy says "Data by RocketLaunch.Live".
   **What a launch put in orbit** is Orbit's: Past 7 days and each orbital record in History link to Orbit by GCAT's
   tag (the launch's row on Orbit's launches page, and Orbit's object search, which lists the first 20 pieces with a
   count). Only launches of the kind Orbital get the payloads cell and the links; a missile test or suborbital flight
   puts nothing in orbit.
   **Route notices and filing lag** (**launch-1.13**, 10 Dec 2026): a NOTAM that closes or changes air routes,
   procedures or an aerodrome, gives a space launch as the cause ("aerospace flight activity", "rocket fragments",
   space launch, reentry, falling debris; not "rocket firing", which is artillery) and bounds no area is a route
   notice (`nms.route_notice`). It is kept in the NMS ledger (`kept` "route", no rings) and listed apart on the Live
   tab with its text and the routes it names; it is never drawn, never an area and never a match. It is set beside a
   scheduled launch (a closure with no listing included) whose time one of its windows holds (2 h either side), from
   within 5,000 NM of the notice's Q-line centre (none when the Q-line covers the whole FIR), the nearest, or the one
   whose mission the text names; a notice with no place, or a window over 7 days, only when one launch fits.
   Back-test on Cordon's NMS archive of 19 Nov to 10 Dec 2026: 24 route notices (Manila, Recife and Atlantico,
   Fukuoka, Oakland, Jacksonville, Miami and New York oceanic FIRs); 21 fit a launch; none was issued before that
   launch's first area notice (two US ones in the same minute as the FAA's own); two Manila notices came before
   Launch's first read of the launch's listing, a read that began on 19 Nov 2026, so that says nothing. In this record
   a route notice confirms a launch; it does not announce one. **Filing lag** (`launch/filinglag.py`): each notice
   with an issue time (NMS `issued`; Joey0609's CREATED line) is tied to a launch by Joey0609's window rule (catalog
   rule 2, without the signature pass; a notice whose text names a space-launch cause may tie to another state's
   launch when none of its own state fits); per launch site and issuing state, how long after the launching state's
   first notice that state's first notice came. The Live tab names, for a launch whose launching state has filed,
   each state that filed for at least two earlier launches from that site, its usual lag, and whether its notice is
   in yet. History, not a forecast. The Philippines filed its multi-day "special ops (aerospace flt act)" areas for
   both Wenchang launches in the record before China did (1.7 and 20.2 days earlier).
   **Cancelled and early-gone notices** (10 Dec 2026; no change to matching): the NMS ledger keeps every notice and
   marks it, removing none: `cancelled_by` and `cancel_issued` (a cancellation naming the notice and its FIR, issued
   after it), `replaced_by` (a later notice of the FIR replaces it), `first_missing` (the first read whose active set
   lacked it while its stated end was still to come; `last_seen` is the last read that had it; no marks from a read
   that failed or would mark over half the notices in force, and cleared if the notice is seen again). Launch's live
   read has no cancellations (Cordon's launch-areas subset leaves them out), so cancellations come from Cordon's NMS
   archive of 19 Nov to 10 Dec 2026 (`history/nms_cancels.json`, 106 of the ledger's notices); after that a notice
   that goes early shows as gone, not as cancelled. A notice the launch ledger ties to a launch gives that launch's
   change log a `notice-cancelled` event (at the cancellation's issue time) or, when gone early and neither cancelled
   nor replaced, a `notice-expired` event (at the first read that lacked it). A replaced notice gives neither: the
   replacing notice says what it replaces. On the first run the notices already gone carry that run's time with
   their `last_seen`, which bounds when they went.
   **Pre-launch watch** (**launch-1.28**, 17 Dec 2026): each change log entry carries `watch`, what changed in the
   7 days before the launch time (the flown time once flown): a tied notice that replaced another, and whether its
   areas moved (over 25 NM or 5 deg); a tied notice cancelled or gone early; and the launch time outside every standing
   tied notice's span (`net-outside`, an hour early counting) or off their days altogether (`day-disagrees`; a listing
   dated only to a day is checked by its day). It says the listing and its notices changed or disagree, not which is
   right. Rules: `launch/changelog.py` `watch()`.
   **First heard** (**launch-1.29**, 17 Dec 2026; no change to matching): the review of a launch with no reading in
   the prediction record says when each schedule first listed it and when the first public report named it, with the
   lead before liftoff; one listed before liftoff takes cause `listed-not-read`, a gap in Launch's own runs. Rules:
   [predictions](predictions.md#untied), `launch/untied.py` `heard()`.
   **Public claims** (`launch/claimcall.py`, **launch-1.32**, 17 Dec 2026): where the repeat areas give no payload
   call, a reviewed claim posted before lift-off (`history/claims_live.json`) names the series, at 86% for one reported
   by others or 79% for one worked out or guessed (**launch-1.79**, 25 Dec 2026, from 472 claims read for what they
   rested on, after 84% and 74% from launch-1.77 and 90% and 72% before), with `public claims` in `inputs`. Rules in
   [predictions.md](predictions.md#payload-series).
   **Day listings** (**launch-1.30**, 17 Dec 2026): a schedule listing dated only to the day or the week stays listed
   until a day (or a week) from its NET has passed, whatever window it gives. Launch Library 2 lists such launches at
   one hour of the day, often with a zero-length window, and the launch flies at another: the Soyuz 2.1b launch of 16
   Rassvet-3 satellites on 3 Dec 2026 was listed for 21:00Z 2 Dec and flew at 03:30Z, and was dropped from the schedule in between, so it had
   no reading. Rule: `launch/schedule.py` `within()`.
   **Reviews back to 19 Nov** (**launch-1.31**, 17 Dec 2026): the launches flown from 19 Nov 2026, when the schedule
   store began, to the start of the prediction record with no notice tied and no stored reading are reviewed too,
   with the listing the store held at liftoff. A notice that today's tie rules take, for a launch that flew before the
   record began, gives cause `tie-rules-changed`: the rules then did not take it. Rules:
   [predictions](predictions.md#untied).
6. **Not for navigation.**

## Space weather beside launches (**launch-1.84**, 26 Dec 2026)
Launch collects no space weather. Noisefloor does, once for the suite, and publishes it as contract `nf-swx/1`
(`https://noisefloor.theintelligence.company/data/swx/current.json`); Launch reads that file once a run
(`launch/swx.py`, lane `swx`) with NOAA's scale wording beside it. G, R and S are NOAA's space weather scales for
geomagnetic storms, radio blackouts and solar radiation storms, each from 1 (minor) to 5 (extreme). Kp is the
planetary index of geomagnetic activity, 0 to 9, given for 3-hour windows. The levels are NOAA's classification
and are quoted as that.

- **Forecast, on a scheduled launch.** When the listed time is given to the day or finer and its UTC day is one of
  the three days NOAA's 3-day forecast covers, the launch carries the highest G level and Kp NOAA forecasts for
  that day, and NOAA's chances of an R1 or R2 radio blackout, of R3 or stronger, and of an S1 or stronger radiation
  storm, with the time NOAA issued the forecast. It is always labelled a forecast. It is made only from a file
  younger than the file's own validity (3 hours) whose NOAA source is not marked stale: an old or unread file gives
  no line, never a quiet one. A forecast for a day says nothing of whether a launch will fly.
- **Measured, on a launch flown in the last 7 days** whose time is known to the minute: the Kp of the 3-hour window
  that holds the lift-off time, once NOAA no longer calls that value estimated, with the R and S levels of the same
  window once it has ended. Orbit puts the same Kp, by the same rule, on its own launch items and keeps the lasting
  record; Launch stores nothing and reads the line again each run.
- **After a launch to a low orbit** (orbit class LEO, SSO / polar or Space station): the highest Kp and G level in
  the observed windows since lift-off, for up to 3 days. Drag at low deployment altitudes rises in a geomagnetic
  storm. When the level reached G1, NOAA's own sentence for that level's effect on spacecraft is quoted; Launch
  writes none of its own.

The lines are facts about a time. They never say why a launch moved, failed or lost payloads. In the feed the
figures are in `measures`: `swx_forecast` on `launch:upcoming:*`, and `kp_at_launch`, `g_level_at_launch`,
`kp_source` (Orbit's names), `r_level_at_launch`, `s_level_at_launch` and `after` on `launch:flown:*`. The NOAA
source is credited in the sentence and the feed's attribution and is not in an item's `sources`, since it is no
second source for the launch. Tier and requirement do not change.

## ASAT tests (**launch-1.58**, 22 Dec 2026)
`history/asat_tests.json` (reviewed by hand; `launch/asat.py`) lists anti-satellite test launches, one row a GCAT
launch: 80 rows from 1959 to 2023, of the United States, the USSR, Russia, China and India. Each row gives the
test's system (High Virgo, Bold Orion, Program 505, Program 437, ASM-135, Delta 180, Burnt Frost, Polyot, IS,
Naryad, Kontakt, Nudol, SC-19, DN-2, DN-3, PDV Mk II), direct ascent or co-orbital, the target or none, whether it was
hit, whether the test left catalogued debris and how many pieces (Secure World Foundation's count from the public
catalogue), the testing state, a grade, a note and its sources. The rows follow SWF's *History of Anti-Satellite
Tests in Space* (updated 17 Feb 2026) and McDowell's *Antisatellite Operations*, matched to GCAT's launch tags; where
SWF's date differs from GCAT's, the note says so and GCAT's stands.

Grades:
- **confirmed**: the testing state acknowledged the test or the programme it belonged to (the US Army and Air Force
  systems, McNamara, 18 Sep 1964; Russia, 16 Nov 2021; China, 23 Jan 2007; India, 27 Mar 2019), or the target was
  hit and the test left catalogued debris. The row says which.
- **reported or alleged**: known only from other governments' statements, analysts' lists or the press. China's
  tests other than 2007 are here: China called those of 2010 and 2014 anti-missile tests, and the US State Department
  called the 2014 one a test of a missile designed to destroy satellites. So are Russia's Nudol flights before 2021, which hit no target.

A History record whose GCAT tag is listed gains the facts, the programmes of its system and grade ("Nudol (14A042)",
"ASAT test (confirmed)", "ASAT test (reported or alleged)") and the source "ASAT test list (reviewed)". A listed test
older than History's GCAT list (missile tests from 2009) becomes a record of its own from GCAT's fields, id
`asat:<tag>`, with the site's position and no flight path; these are kept apart in `data/launches.json`
(`asat.records`) and only the History tab reads them. Filters: ASAT test (the grade), ASAT system, ASAT testing state,
ASAT test debris, ASAT target and ASAT source; with Country, which reads the launching state (the USSR's under
Russia). Two views set them at any date: "ASAT tests, all nations" and "Nudol".

Left out, each with its reason in the file: Russia's co-orbital tests of 2017-2020 (they took place in orbit months
after their launches, so a launch record would date them wrongly), tests SWF lists that have no GCAT launch, the US
Navy's SIP and Hi-Ho flights of 1961-62, and Kosmos 316 (1969). SAINT, the US satellite inspector, has no flight in
GCAT or SWF's list.

## Known watchers (**launch-1.16**, 11 Dec 2026)
The report log (`launch/reports.py`, `data/reports.json`) keeps dated public reports about a launch, each graded by
who published it, never by what it says: A an operator or agency, B an outlet or its reporter, C a named analyst or
a forum or social post. A report never sets a match, a vehicle or a join; it is shown in the launch's change log
beside the notices and updates. The published log is in parts (24 Dec 2026), because the site takes at most 25 MiB
a file: `data/reports/<year>.json` holds each year's records (the launch's year where a record gives one, else the
year of the record's own earliest time), and `data/reports.json` holds the last three years and lists every part.
The change log shows a report at the time its source gives for the post. Where the source gives none, the report
stands at the earliest archived copy or read that shows it, and the log says **posted no later than** that time; such
a time is an upper bound and is never used to say who reported first. A report read from an archived forum thread is
tied to its launch by the thread's GCAT launch, and stands in that launch's log with what it claims (a new date at the
precision given, a scrub, a notice number, the class of reason stated) and the note that it was read later.
A record posted by an account in the register below carries `watcher` and the change log shows **known watcher**
beside its grade. The mark says who posted and how that account has done, measured over a stated span; it does not
change the grade and it does not make the claim checked. `check` says that: an outcome is confirmed by Launch
Library 2 at the time it gave the result; a notice claim stays unchecked until a notice Launch holds bears it out. The register (`history/watchers.json`)
lists public analysts, reporters, outlets and long-standing pen names only, each with the accounts checked on each
platform (Bluesky by its DID) and its measured record: own posts from 19 Nov to 10 Dec 2026, reposts left out,
counted by hand against the 20 launches flown in the change log in those dates. Bluesky was counted on 11 Dec 2026
with replies left out. X was counted on 14 Dec 2026 with replies included, so its post counts run higher. A post that
reports several launches counts for each. Delay runs from lift-off as the change log gives it to the first post that
reports the launch; a first is a date for a launch given before Launch Library 2 listed it. Three weeks: a
description, not a rating.

**Calls on a closure with no listed launch (launch-1.83, 25 Dec 2026).** Each such closure now also freezes its site,
its expected liftoff and day, and the chance that nothing flies, and each is scored as
[predictions.md](predictions.md#closure-calls) sets out. Readings that give a probability carry its likelihood term,
and inclination ranges carry the count of launches behind them.

**The calls shown (launch-1.89, 29 Dec 2026).** The Live card of such a closure gives the chance that no launch flies
and, where one is named, the vehicle if a launch does, each with its probability; confidence has a sentence of its own.
The feed carries each as an item of kind `forecast`, with the probability, its likelihood term, a separate confidence,
the alternative and the rule that settles it. It is always tier `routine`, never `anomaly`. Both are read from the
prediction record, so what is shown is what is scored, and it no longer changes once the first window has opened. The Method tab
shows the scores beside the estimate's. How the numbers are made did not change.

**X accounts (launch-1.82, 25 Dec 2026).** Four rows now list the account's X handle, each checked on X. X is read by
hand in a signed-in browser and never by script; a record from X is dated from its post number and links the post in
the form that carries no handle. Where a post on X repeats one already filed from the same account's Bluesky feed
(same launch, same claim, within 3 minutes), only the Bluesky record is kept. The Bluesky figures were corrected the
same day: 20 launches flew in the dates, not 21 (the 21st flew on 11 Dec), and McDowell's count rose from 14 to 18
because each launch in a batch post is now counted.

| Name | Kind | Bluesky | X | Covers | Record on Bluesky | Record on X |
|---|---|---|---|---|---|---|
| Jonathan McDowell | analyst | planet4589.bsky.social | planet4589 | every orbital launch after the fact: lift-off minute, payloads, orbit; catalogue changes | 65 posts; 18 of 20 launches reported; median 14 h after lift-off (3 min to 3.5 days); 0 firsts | about 91 posts; 18 of 20 launches reported; median 14 h; repeats his Bluesky posts within 3 minutes; nothing before lift-off |
| T.S. Kelso (CelesTrak) | analyst | tskelso.bsky.social | not read | element sets for each launch's objects, usually 1 to 2 days after launch | 30 posts; 13 of 20 launches reported; median 22 h after lift-off (4 h to 39 h); 0 firsts | |
| Anatoly Zak (RussianSpaceWeb) | reporter | anatolyzak.bsky.social | RussianSpaceWeb | Russian launches live; reads Russian navigational and air warnings | 29 posts; 1 of 20 launches reported, 51 s after lift-off (Progress MS-36); 1 first: on 2 Dec 2026 read warnings as a Soyuz launch from Plesetsk, 2 h 22 min before Launch Library 2 listed it | about 65 posts; both Russian launches reported (36 s and 1.1 h after lift-off); the same first, and the Progress MS-36 time 16 min before Launch Library 2's update |
| NASASpaceflight.com | outlet | nasaspaceflight.com | not read | US launches live, and articles | 136 posts; 11 of 20 launches reported; median 25 min after lift-off (10 min to 37 min, one article at 4.3 h); 0 firsts | |
| Cosmic Penguin (pen name) | analyst | cosmicpenguinov103.bsky.social | Cosmic_Penguin | Chinese and Russian launches and their closure notices | 3 posts; 1 of 20 launches reported, 6.3 h after lift-off (3 Dec 2026, Plesetsk) | about 133 posts; 9 of 20 launches reported, Chinese and Russian only; median 1 h after lift-off (6 min to 6.3 h); vehicle or payload stated before lift-off for 8 launches, all 8 right on the vehicle or family, one satellite number off by one; named Yaogan for the 9 Dec Long March 4B 5 h before lift-off, before Launch Library 2 |
| Marco Langbroek | analyst | marcolangbroek.bsky.social | Marco_Langbroek | navigational warnings for missile tests and reentries, reentry forecasts, tracking of classified payloads | 40 posts; none of the change log's launches reported: his subjects (missile tests, reentries) are not launches in the change log, so not measurable on it | about 80 posts; none of the change log's launches reported |

A stated lift-off minute is compared with the lift-off time the change log gives for the flown launch, not with the
time planned beforehand. On that comparison McDowell matches on 17 of 17 launches where he states a minute and
CelesTrak on 13 of 13, on Bluesky; an earlier version of this table compared with the planned time and so showed
both as a few minutes late on Chinese launches. Launch's History takes GCAT's time on joined
records. Bluesky posts are read by hand through Bluesky's public AppView (`public.api.bsky.app`, no account; its robots.txt
allows crawling the public API): `python tools/launch.py social bsky --picks FILE` dates each picked post from the
platform's own time, and a person writes its claim and description in Launch's words. No post text is kept.

## Unconfirmed claims (14 Dec 2026)
A claim about a launch in a private individual's post on a social platform is kept as four things: the time it was
posted, to the minute; the platform; one line in Launch's words; and the launch it concerns. It is grade C and marked
**unconfirmed**. It carries no name, no handle, no post text, and no link or post number, since either opens the post
and so names its author; `launch/reports.py` refuses a record that has one. A reader therefore cannot check such a
claim from the log, and should weigh it as hearsay. It sets no match, changes no grade and no probability, and is not
an input to any call (`inputs` in `data/predictions.json`). The mark stays after the launch: what happened is in the
launch's own entries. A claim that names no listed launch is kept apart, under `unplaced` in `data/changelog.json`
and at the foot of the Sources tab, and is not tied to a closure its post did not name.
A public analyst's claim about a missile test is kept apart from these, with the analyst's name: see
*Analysts' claims* under *Closures in missile test areas*.

## Feed contract revision 2.1 (23 Nov 2026)
Every feed item states `subject_id` and `last_change`, and `event_start` wherever the notice gives a time. Ids do not
change; `subject_id` is the id with any space replaced by a hyphen, because the contract allows none.

A TFR's event time runs from its first window's start to its last window's end, or is its issue time when it lists no
window. Its `last_change` is `new` at the FAA's issue time. A TFR issued within 72 hours is tier anomaly, and its
`signal` is the hours since issue. A coincidence carries the closure area's window, and its `last_change` is `none`,
because a coincidence has no source date and Launch keeps no log of its feed items.

**Upcoming launches** (Ascent step 3, 25 Nov 2026): each record in the schedule's live view is a feed item
(LA-PIR-3), id and `subject_id` both `launch:upcoming:<record id>` with spaces as hyphens, so
`launch:upcoming:ll2:<LL2 id>`, `launch:upcoming:rll:<RocketLaunch.Live id>` or
`launch:upcoming:closure:<notice key>`. Each listed item cites the sources that list it. A record keeps its id when another source
joins it, and so does its item. `measures.evidence` says what the record rests on ("listed", "closure with no
listing"). A listed launch's time is LL2's, floored to its stated precision; a closure record's times are the
window's, not a launch time. `last_change` is `new` at the time Launch first read the record.

**Closures in missile test areas** (**launch-1.39**, 18 Dec 2026; LA-PIR-5): each NOTAM closure whose centre lies in an
area of `history/test_areas.json`, and is not over, is a feed item, id and `subject_id`
`launch:test-area:<number>-<FIR>`. Left out: a closure a listed launch fits at a site that also flies to orbit, and a
notice whose text says it is something other than missile firing. The item says where the closure lies, never that a
test will occur. It carries the area's precedent: GCAT's missile test flights since 2012 (launch codes M and L, combat
use left out) from a site inside the area, or into it by GCAT's destination name (`gcat_dest`), and suborbital rockets
from it apart. `measures.standing` marks a closure in force for more than 7 days, whose dates say little about any one
event. GCAT names no destination for about two flights in three, so "into it" is a lower bound. The Live tab lists the
same closures as rows (`tests` in `data/snapshot.json`), one area's or paired areas' together when they open within 3
hours of each other, and draws them as their own layer. `data/test_areas.json` publishes the areas with their
precedent. Tier routine.

The area file covers 41 areas in 14 countries and Taiwan (launch-1.40, 18 Dec 2026). A surface-to-unlimited closure in one
of them is also kept on the area alone when it is open at most 7 days in periods of at most 4 hours (`kept`
"test-window"). Measured on Cordon's NMS archive of 19 Nov to 18 Dec 2026: 744 notices kept before, 753 after, none lost.
Eight of the nine gained are closures off India and South Korea. Left out of the file: sites whose closures are mostly
orbital launches or military flying.

**Test areas and closures with no listing** (**launch-1.41**, 18 Dec 2026): a closure with a test area's label is left out
of the closures with no listed launch unless a launch to orbit could explain it too. It stays at an `orbital_site` area.
It goes at the Chinese ranges (`any_heights`), with any notice issued together with it, and elsewhere where the area does
not fit the nearest launch site in place. A row that stays names the area (`unlisted[].test_area`). The closures left out
are still on the map and in the test areas' list. Measured in `docs/validation/test-areas.md`.

**Analysts' claims** (**launch-1.42**, 18 Dec 2026): a public analyst's post that says a missile test may come, or came,
is entered by hand in `history/test_claims.json` with the analyst's name, the platform, the claim in Launch's words, and
the link where it is held. No post text is kept. Every claim is marked unverified. Where the post's own time is not
held, the entry gives the latest time it can have gone up, and the site says **posted no later than**. The Live tab
lists the claims of the past 7 days under the closures, and `tests.claims` in `data/snapshot.json` holds them;
`data/test_claims.json` has them all. A claim sets, changes and removes no label, joins no row and is not a feed item.
Names sit in one register (`analysts`), and a claim points to its analyst by key.

**Launches reported after the fact** (**launch-1.43**, 18 Dec 2026; LA-PIR-5): North Korea announces no closure for its
missile tests, so no test area can show one. Launch keeps what its neighbours say afterwards (`launch/reported.py`). A NOTAM
that says a missile was launched from North Korea, open 48 h or less, is kept in the NMS ledger (`kept` "report",
`nms.launch_report`). The figures Japan's Ministry of Defense or South Korea's Joint Chiefs of Staff publish are entered by
hand in `history/reported_launches.json`, each with its link. One event is one state's launches of one UTC day. Its time is
the first launch time a report gives, else the first notice's issue time, the latest the first launch can have been
(`time_basis`). Each event is a feed item for 7 days, `launch:reported:<state>-<day>`, and is on the Live tab for 30. On
9 and 10 Dec 2026 the first notice was issued 4 and 5 minutes after the first launch time Japan gave; on 16 Dec South
Korea's came 33 minutes after, and Japan filed none.

**Reentry closures and the Live map's kinds** (**launch-1.46**, 21 Dec 2026): a live area carries `reentry: true` when its
notice's own words name a reentry ("REENTRY", "RE-ENTRY" or "RE ENTRY" in the full text, label or hazard;
`live.names_reentry`): a returning stage, a spacecraft coming home or debris falling from orbit. NGA's "SPACE DEBRIS"
warnings mostly do not say whether the debris is a stage falling during a launch or something reentering, so one counts
only when its text says so. Measured on the live set of 21 Dec 2026: 25 of the 101 NOTAM areas name a reentry in their
full text (their labels alone show 11), most of them Starship Flight 16's return and splashdown areas; none of the 18
NGA "space debris" areas does. The Live map shows, hides or shows alone four kinds: Reentry; Missile tests (a closure in a missile test area,
as above, and a launch whose kind is Missile test or Lofted missile test); Missile firings, purpose not said (a NOTAM
`off_live` "missile firing" outside the test areas, which does not say whether it is a test, training or an exercise;
hidden at first); and Missiles fired in combat (a launch of the past 7 days whose kind is Combat launch). No notice
announces a combat launch ahead of time, so no closure is of that kind. These are filters on what is shown; the feed
and the matching are unchanged.

**Reentry and space debris** (**launch-1.53**, 21 Dec 2026): the Reentry kind becomes "Reentry and space debris" and takes
two parts, counted apart. Reentry, as above: the notice says reentry. Space debris: a live area carries `debris: true`
when its notice says "SPACE DEBRIS", "UNBURNED DEBRIS", "DEBRIS RETURN", a space return with debris, or debris and
falling in one sentence (`live.names_debris`). NGA's "space debris" warnings and such NOTAMs cover a spent stage falling
during a launch and something reentering alike, and mostly do not say which, so the filter's help and each count keep
them apart from the notices that say reentry. A "debris response area" is not counted: it is held in case a vehicle
breaks up, not where debris is expected. Measured on the NOTAMs kept to 21 Dec 2026 (777): 110 say reentry, 128 more say
space debris or falling debris, and the 3 debris response areas are left out; all 18 live NGA "space debris" warnings
count.

**Time slider** (**launch-1.63**, 23 Dec 2026, `site_src/layers.js`, `app.js`): the Live map's time slider picks one
hour of the next 14 days (336 hours, from the hour now falls in), shown in the viewer's zone with the zone named, and
keeps what is open in that hour: a closure when one of its windows overlaps the hour (a window that ends as the hour
starts does not), a scheduled launch when its Launch Library 2 window overlaps it, else when its NET falls in it. A
NET coarser than a day is a placeholder, so that launch shows only with no hour chosen; a closure with no readable
window stays, as with "Open". The play button steps an hour at a time. The hour is in the address
(`#live?at=2026-12-24T15:00Z`, UTC) and is not kept for the next visit; an hour already past is dropped. The other
filters apply as before. The slider shows when notices and listings say areas and windows are open, not when a
launch will fly.

**The estimate of a closure is scored** (**launch-1.65**, 23 Dec 2026, `launch/predictions.py`): the inclination, azimuth and
payload series frozen for a closure with no listed launch are compared with the launch that flew in its window, by
[rules written before the first was](predictions.md#closure-estimates). `data/scores.json` gains `closure_estimates` (the
counts, with n) and an `estimate` on each closure; the Method tab shows the counts. No reading or earlier score changes.

**Calls against Launch Library 2** (**launch-1.64**, 23 Dec 2026, `launch/ll2lead.py`): `data/scores.json` gains
`lead_over_ll2`, Launch's vehicle and payload series calls beside Launch Library 2's listing, with who was right where
they differed and the hours by which Launch's call came first ([predictions](predictions.md#lead-over-ll2)). The Method
tab shows the counts with their n. No reading or score changes.
**Corrected in launch-1.91** (30 Dec 2026): the first rule read only the listing's own fields, and gave two payload calls
as right against the listing with a median lead of +95.95 h (n = 1). Launch Library 2's dated update notes had named the
same series as probable 11 and 95 hours before Launch did. A note now counts from its own time, a call that repeats one
is in a class of its own, and the median reads -53.34 h (n = 2). The old rule and figures stay on the card and in
[predictions](predictions.md#lead-over-ll2).

**Uncertainty cones** (**launch-1.62**, 23 Dec 2026, `launch/cones.py`, `site_src/cones.js`): the Live map draws each
estimated path, a listed launch's or a closure's with no listed launch, inside a faint wedge from the pad in the
launch's country colour. Its half-angle is the error that four in five back-tested estimates of the same kind fell
within (`path.cone`: `deg`, the kind `by`, `n` tested): through closure areas, from a listed orbit, or from flown
history by the fallback taken (`vehicle`, `corridor`, `site`, `nearby`). On the copies of 23 Dec 2026: 9 degrees either
side through closure areas and from a listed orbit, 48 to 60 for the paths from flown history. A kind with too few
back-tested estimates (a closure with no listed launch) takes the widest measured, and its card says so. The card's
path line gives the cone and what it rests on. A cone is not a forecast, a hazard area or a ground track; no reading,
tie or score uses it. Widths: `history/path_cones.json`, made by `tools/backtest_cones.py`; back-test
`docs/validation/cones.md`.

**Provider filter** (**launch-1.60**, 22 Dec 2026, `site_src/layers.js`, `menu.js`): the Live map shows, hides or shows
alone each launch provider, by the name Launch Library 2 lists, with SpaceX first. A scheduled launch goes by its
listed provider. A closure goes by the providers of the scheduled launches it is tied to (on the path or at the pad;
tied to launches of two providers, it stays while either shows). A closure tied to a launch that has flown goes by that
launch's vehicle, and a closure with no listed launch by Launch's vehicle call, where one is made. A vehicle's provider
is the one every scheduled launch of that vehicle lists in this run (two different providers: none); Falcon 9, Falcon
Heavy and Starship are SpaceX's whatever the schedule holds. A closure tied to no launch, and one with no vehicle call,
cannot be given a provider: it stays while a provider is hidden and is left out while one is shown alone, and the menu
says so with the count. The choice is kept in the address (`prov=` shown alone, `xprov=` hidden, names joined by `|`)
and in the browser's saved filters. A tie is a fit in time and place, so filing a closure under a provider does not
show it is that provider's. This is a filter on what is shown; the feed, the matching and the scored readings are
unchanged. Measured on the snapshot of 23 Dec 2026 03:46 UTC: `docs/validation/provider-filter.md`.

**Flown, notice still open** (**launch-1.53**, 21 Dec 2026): a live area tied to a launch while it was scheduled (the launch
ledger's `closures`: time and place, grouped, or named by its mission) gains `flown` at build when that launch has
flown (`live.mark_flown`), and the Live map leaves it out by default under the standing "Flown, notice still open",
though its window or its backup days are still open. The closure is kept in the snapshot, its card says which launch
flew, and the launch's marker under "Launches of the past 7 days" lists it. Left alone: an area a scheduled launch still
places, so a notice shared with a launch still to fly stays with that launch, and a launch that scrubbed is still
scheduled; and, while Launch Library 2 lists the flight as under way ("In Flight" or "Payload Deployed"), an area whose
notice says reentry or space debris with a window still ahead, since the vehicle's own return may be to come. "In
Flight" and "Payload Deployed" now count as flown (`catalog.LL2_FLOWN`): Starship Flight 16 read "Payload Deployed"
for hours after its launch and was neither scheduled nor flown in History until then. On 21 Dec 2026 at 22:46 UTC this
left out 11 of the 124 live areas: Kuaizhou-1A's five (NOTAMs D9067/26 YBBB and A6576/26 ZLHW, NGA HYDROPAC 3752, 3754
and 3767/26) and Starship Flight 16's six ascent and debris response areas; the ship's return areas for 22 Dec stayed.

**Flown launches** (**launch-1.4**, 9 Dec 2026; LA-PIR-4): each launch of a launch vehicle (kinds Orbital, Suborbital
rocket, Crewed suborbital) whose time falls in the 7 days before the run is a feed item, from Launch's own History
record: GCAT's launch list since 2012, and its missile tests since 2009 (recent orbital launches read through Orbit's published snapshot, the rest from GCAT's
tables) joined with Launch Library 2 and with the closure areas kept with the launch. Id and `subject_id` are
`launch:flown:ll2:<LL2 id>` when Launch Library 2 holds the launch, else `launch:flown:gcat:<GCAT tag>`, so an item
keeps its id when GCAT lists a launch Launch Library 2 reported flown first; until then `measures.provisional` is
true and the title says so. The point is the pad (`precision_class` point) where Launch Library 2 or the charted
notices give it, else the site (approximate). `event_start` is the launch time, floored to the day when GCAT gives
only a date or marks the time uncertain; the summary then gives GCAT's time and says it is uncertain. `last_change` is `new` at the launch time. Missile tests and combat launches
stay on the History tab and out of the feed. Tier routine.
