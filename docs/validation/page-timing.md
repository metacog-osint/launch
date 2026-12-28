# Page timing

Measured 23 Dec 2026, 2:54 PM CST, on the live site: headless Chrome driven by Playwright, 1366 x 900 at device scale
2.5, a fresh context for each load, five loads a tab, medians below. The laptop (Intel i7-10510U) was at 100%
processor load from other work, so the times are upper bounds rather than what an idle machine shows.

| | Live tab | History tab |
|---|---|---|
| DOM content loaded | 1.5 s | 1.0 s |
| Largest contentful paint | 3.2 s | 4.8 s |
| First rows drawn (`#tiles`, `#h-list`) | 3.3 s | 5.0 s |
| Main thread blocked, total of gaps over 50 ms, first 8 s after that | 2.2 s | 3.8 s |
| Longest single block | 0.7 s | 1.6 s |
| Transferred | 2.8 MB, 87 requests | 2.8 MB, 100 requests |

The blocked time is the sum of gaps between `MessageChannel` turns added before the page's own scripts.
