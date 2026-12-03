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

## 2026-12-02 (later)
- Reviews from Qwen + ChatGPT taken in: token as unit (follow graduation), running peak (no look-ahead), windows anchored to launch time on hourly candles, four statuses (active / below / unresolved / too young) with A/N..(A+U)/N range, graduation frozen at 24 h, pump.fun first.
- New headline candidate: late-discovery bias. Re-run megafilter around 12 Dec for the same birth windows captured today; compare day-7 activity of the full captured cohort vs the subset still listed.
- Call budget: 500k calls on the Analyst key. Capture ~16k calls for 9 days. Outcomes: random sample per launch hour (not every token), ~2 calls per token.
- outcomes.py + 9 tests (20 total).

- **Cliff at exactly 7 days:** megafilter returns ~1,800-2,200 pump.fun pools per hour for ages 144-167 h, then 1,100 at 168 h, ~300 at 169 h, ~130-250 per hour after. Capture of 182-216 h dropped (post-cliff, incomplete). Captured pools aged 160-167 h cross the cliff within hours -> first late-discovery comparison possible on 3 Dec.

## 2026-12-03 (morning)
- capture2 had died at 94 h on 12-02 (killed with the session); capture3 never ran. `scripts/backfill.cmd`, started detached, filled the pump.fun gap (births 11-26T14..11-28T17) and the other pads 24-168 h. 272,729 pools stored. Hourly job ran every hour overnight.
- First numbers, **volume-only, price test not applied yet** (snapshots at 24 h and 168 h, graduated pools merged):
  - pump.fun day 1: >= $1k volume 5.04% [4.81-5.28], n = 32,393. Day 7: 0.09% [0.07-0.14], n = 30,642 (different launch days).
  - meteora-dbc shows 86% "graduated" at 24 h: suspicious, probably the megafilter lists only graduated DBC pools or `completed` means something else there. Verify before publishing any DBC number.
  - Graduated-vs-not needs pools with both a 24 h and a 168 h snapshot: first overlap from 9 Dec.
- **First late-discovery re-query** (`scripts/bias_requery.py`, run 2026-12-03T08:11Z, pump.fun births 11-25T15..11-26T06):
  - captured young 27,224; still listed after the cliff 3,521 (12.9%); 3,504 of them were in our capture (17 missed by the capture, ~0.5%).
  - day-7 >= $1k volume: full cohort 0.08% [0.05-0.12] vs late study 0.29% [0.16-0.52], about 3.6x higher. >= 10 traders: 0.21% vs 0.77%. Graduated: 1.83% vs 2.48%.
  - Small counts (22 and 10 active). Repeat on more windows before calling it a finding.
