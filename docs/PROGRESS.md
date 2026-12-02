# Progress log

## 2026-12-02
- Spec v2 (survival study) replaces Creator Dump Radar.
- Keyless probe, 30 October tokens: 28/30 still have pool + OHLCV data; 22/28 traded only on day 1 (feed-picked sample, not a result).
- Non-graduated pump.fun pools report ~$2.4-2.8k virtual reserve even when dead -> "alive" for them is trading only.
- Client (`survival/client.py`) with throttle, retries, Pro/public modes; 11 fixture tests.
- Analyst key works (megafilter OK).
- **Finding: megafilter completeness by pool age (pump.fun, 1 h windows):** 2 d and 7 d >= 800/h (1,543 in one full hour at 2 d);
  10 d 53/h, 14 d 35/h, 21 d 13/h, 28 d 6/h, 35 d 0/h. Older cohorts from megafilter would be survivorship-biased.
  Fix: capture every launch pool by address while it is 1-9 days old, track it later by address.
- Started full capture of pools aged 24-216 h (pump.fun, raydium-launchlab, meteora-dbc, bags-fm, letsbonk-fun, moonit).

## Consequence for the timeline
Day-1 and day-7 survival are measurable by 15 Dec for cohorts from ~23 Nov on. Day-14 for cohorts up to ~1 Dec.
Day-30 is not measurable before the deadline without a biased sample; the dashboard will say so and fill in as cohorts age.

## Open checks
- Liquidity events: cursor/meta field names are assumed; verify against a live response.
