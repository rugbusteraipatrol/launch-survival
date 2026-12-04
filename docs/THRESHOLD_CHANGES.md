# Method changes

Every change to a definition or threshold after a number was published. Newest first.

## v2 — 2026-12-04: day 1 excludes the launch hour; price test applied

- **Published before (v1, 2026-12-03, X build log day 3):** "Day 1: 5.0%" of pump.fun tokens still trading
  $1k+/day. That was the snapshot volume screen only (24 h volume taken at ~24 h after launch), no price test.
- **Why it changed:** hourly candles show that many tokens trade $1k+ in their launch hour and never again. Whether
  the 24 h snapshot still contains that hour depends on minutes of timing, so the v1 day-1 number mixed "still
  trading" with "had a launch burst". 23% of randomly sampled screen failers (69/300) were "active" by candles,
  and all of them only because of launch-hour volume.
- **v2 definition:** a token is active on day N if volume in day N is >= $1k AND the last traded close in day N
  is >= 10% of the peak up to the end of day N. For day 1, the candle that holds the launch is excluded from the
  volume sum. Thresholds in `survival/config.py` are unchanged.
- **Effect:** pump.fun day 1 went from 5.0% (v1, volume only) to about 1.6% (v2). Day 7 went from 0.09%
  (volume only) to 0.07% (v2). See docs/PROGRESS.md 2026-12-04.
- Correction published in X build log day 4.
