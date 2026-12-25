# Rebuilding the repeat-area rates (launch-1.81)

`launch/rerate.py`, run by `python tools/launch.py rerate --write`. Each run re-reads the repeat-area rates
(`history/repeat_cal.json`) on every launch flown so far and appends one entry to `history/rerate_log.json`: the rates
before and after, which changed, the stored rates scored on the calls they had not seen, the back-test below, and
Launch's own scored calls from `data/scores.json`. The rates file is rewritten only when the back-test passes.

## The test

Over the two years before the read, each call is scored twice (Brier score): once with its class's rate fixed at the
start of the two years, and once with the rate rebuilt at the start of each month from the calls before it. The
classes are the payload series and the vehicle after one earlier launch on the area or after two and more, the payload
series from near repeats, and the vehicle from drop distances. A rebuild is stopped when the call-by-call difference
has a 95% range (2,000 resamples) wholly above zero, that is, when rebuilding is clearly worse.

The scores are reported beside it and do not decide it. On 25 Dec 2026 they hold one scored payload call with a
probability (Yaogan, 87%, a hit, Brier 0.017) and no scored vehicle call. That is far too few for a test.

## Results on 25 Dec 2026

The History list was read at 18:46Z on 25 Dec 2026. It gave 520 calls in all classes.

| Span starts | Block | Calls | Brier, fixed | Brier, rebuilt | Difference (95% range) |
|---|---|---|---|---|---|
| 1 Jan 2023 | month | 336 | 0.1208 | 0.1190 | -0.0018 (-0.0051 to +0.0017) |
| 1 Jan 2024 | month | 273 | 0.1130 | 0.1130 | 0.0000 (-0.0023 to +0.0024) |
| 1 Dec 2024 (the test) | month | 212 | 0.1219 | 0.1225 | +0.0006 (-0.0015 to +0.0028) |
| 1 Dec 2024 | year | 212 | 0.1219 | 0.1218 | 0.0000 (-0.0017 to +0.0016) |
| 1 Jun 2025 | month | 166 | 0.1303 | 0.1313 | +0.0010 (-0.0007 to +0.0024) |

No span or block length shows rebuilding as clearly better or clearly worse. That is expected: the rule is the same
and the rates move little, because each month adds a few calls to a hundred or more. The test is there to stop a
rebuild that goes wrong, for example a History list that lost launches or a change in which calls count.

The first run shipped. One vehicle call was added after one earlier launch (101 of 117, from 100 of 116), and the
rate stays at 86%. No other rate changed. The one call on a launch flown after the stored rates were read
(23 Dec 2026) was right.

## What the test cannot show

- The fixed rates in the test were read from the same History as the rebuilt ones. A change to how History joins
  notices to launches moves both, so the test does not measure that change. A rule change is still accepted by its own
  back-test (`doctrine/predictions.md`, How a method change is accepted).
- The rates of public claims (`history/claims_live.json`, `docs/validation/claims.md`) and `vehicles.py`'s rates are
  not rebuilt here.
- The scored calls are reported but too few to say whether the stated rates hold on live calls. Until they reach about
  a hundred in a class, the back-test on stored launches is the check.
