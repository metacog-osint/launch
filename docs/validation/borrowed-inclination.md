# Inclinations borrowed from geostationary launches (launch-1.90)

A launch with no inclination of its own takes that of the last launch of the same programme from the same site, or of the
vehicle's recent launches there when they agree (`catalog.build_index()`, `borrowed_inc`). GCAT gives a geostationary or
deep-space payload's final orbit, so that figure says nothing of the launch's heading.

The H3 listed for 10 Jan 2027 from Tanegashima carries a Japanese reconnaissance payload and is listed to LEO. The last military
launch there was Kirameki 3 (4 Nov 2024, geostationary, 0.04 degrees), so the path was drawn due east, on 90.0 degrees. The ten
launches of the reconnaissance series before it went to 97.21 to 97.52 degrees.

## The rule

A launch listed to any other orbit borrows no inclination from a launch to a geostationary or deep-space orbit. A launch whose
listing gives no orbit still may.

## Before and after

The whole History list was built twice on 30 Dec 2026, with the run of 05:56 UTC that day, with and without the rule: 6,497
records.

| Launch | Before | After | Taken from |
|---|---|---|---|
| H3, 10 Jan 2027 (not flown) | 90.0 | 191.7 | the H3 of 12 Jun 2026 to 97.69 degrees, set by its closure areas |
| Proton-M, 2 Jul 2013 (failed, no orbit) | 90.0 | 62.5 | the site's most-used charted corridor |

No other path changed. The same method version also measures 44 charted events from their launch sites, which moves the
closure azimuth bands that choose between an orbit's north- and south-going headings; against the site's list of 04:46 UTC no
orbital launch's path changed for that reason. Neither launch has a flown inclination, so the change moves no scored row and gives no measured gain. The
estimated headings of the series' earlier launches run from 175.9 to 191.9 degrees. `tests/test_recomputed.py` holds the case.
