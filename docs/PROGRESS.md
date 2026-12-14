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

### 2026-12-03: meteora-dbc "graduated" check

`launchpad_details.completed` is set for 2,635 of 3,075 DBC pools at 24h (86%). Time from pool creation to
`completed_at`:

| | <=60 s | 1-10 min | 10-60 min | >1 h |
|---|---|---|---|---|
| meteora-dbc graduated | 1,470 (31 with vol >= $1k at 24h) | 486 (113) | 655 (302) | 24 (16) |
| pump-fun graduated | 167 (102) | 533 (184) | 127 (85) | 192 (63) |

56% of DBC "graduations" complete within a minute of launch and almost none of those trade. These are launchpad
configs that migrate at once (or a creator buy that fills the curve), not a market outcome. Decision: graduation is
not reported as an outcome for meteora-dbc. DBC survival uses volume/price on the merged token only, and the
memo states why.

### 2026-12-04: full activity test (volume AND price) from hourly candles

`scripts/price_test.py` pulls hourly OHLCV for the launch pool and the graduated pool of every token that passed
the snapshot volume screen, plus seeded random samples of tokens that failed it, and applies
`outcomes.status_at_day`.

**Bug found and fixed:** hourly candles are aligned to the clock hour, so the candle that holds the launch starts
up to 59 min BEFORE `pool_created_at` and was dropped from day 1. Now its start is clamped to the launch time
(test added: `test_launch_hour_candle_counts_for_day_1`).

**Day 1 is dominated by the launch-hour burst.** Many tokens trade $1k+ in their first hour and never again.
The snapshot `volume_h24` taken at ~24 h sometimes still includes that hour and sometimes not, so the day-1
snapshot screen is not a stable measure. 23% of randomly sampled screen-FAILERS (69/300) are "active" by
candles, all through launch-hour volume only. Decision: day 1 is reported **excluding the launch-hour candle**
(volume over the rest of day 1 >= $1k and close >= 10% of peak). For that measure the screen holds: 0/300 random
failers pass it. In the near-threshold stratum (snapshot volume $300-$1k, 3,497 pump.fun tokens), 11 of 615
sampled pass, so about 62 tokens are missed. This is added as an estimate.

| launchpad | day | volume + price, incl. launch hour | excl. launch hour |
|---|---|---|---|
| pump-fun | 1 | not reported (screen unstable) | 1,133/71,276 = 1.59% [1.50-1.68], about 1.68% with the near-threshold estimate |
| pump-fun | 7 | 47/66,941 = 0.07% [0.05-0.09] | (same; launch hour is not in day 7) |
| letsbonk-fun | 1 | - | 32/1,213 = 2.64% [1.87-3.70] |
| raydium-launchlab | 1 | - | 19/871 = 2.18% [1.40-3.38] |
| meteora-dbc | 1 | - | 27/3,720 = 0.73% [0.50-1.05]; 541 of 598 volume passers fail the price test. Check before publishing. |

Day 7: 47 of 66 volume passers also pass the price test; 0 of 100 random failers are active.

**Late-discovery re-query, second window** (pump.fun births 11-26T07..11-27T05, run 12-04 07:08 UTC):
36,652 captured young, 5,172 (14.1%) still listed. Day-7 vol >= $1k: full cohort 39/36,652 = 0.11% [0.08-0.15]
vs late study 25/5,157 = 0.48% [0.33-0.71], about 4.4x. Both windows pooled: 0.095% vs 0.40%, about 4.2x, and the
intervals do not overlap.

Process note: never edit a .cmd file while cmd is running it. cmd re-reads the file by offset, and a line deleted
mid-run made it skip the meteora-dbc step.

## 2026-12-05: market crash during the study window

BTC fell below $50k on 4-5 Dec and briefly to about $42k (a rumour that AI breaks crypto signatures; OpenAI denied it; more than $3.6B liquidated). Cohorts born on 4-6 Dec reach day 1 and day 7 in a falling market. Compare their survival with earlier cohorts before reading one pooled number as normal; the dashboard pools all launch days.


## 2026-12-06: Meteora DBC price-test failures are real, third bias window

Meteora DBC, day 1: 1,212 tokens pass the volume screen and fail the price test, and 1,201 of them had graduated within the first hour. A random sample of three (DD, Jordglob, QAURA) shows the same thing. The bonding curve has one candle at about $25k FDV. The DAMM v2 destination pool now holds about $1 of liquidity at an FDV under $1, and its 24 h volume is $0. The liquidity is gone, so this is not a merge or units bug. "Below" is the right outcome. Caveat: the peak comes from a single bonding-curve candle.

Third bias window (pump.fun born 2026-11-28T20 to 11-29T20, re-queried 2026-12-06): every token 17/33,196 survive day 7. A late study finds 3,712 of them, and 12 of those 3,700 survive, about 6x higher. Pooled over three windows: every token 59/97,072 (0.061%), late study 41/12,361 (0.33%). The late study sees 12.7% of launches.

## 2026-12-08: first mainnet anchor (test)

- Dedicated anchor wallet `CMziRTT6d1iXC3tm4rV1oCSofnERfy8C8pzg652SxPcD`, funded by the author (0.03 SOL).
- Test export of 8 Dec (482,466 pools, 477,042 snapshots) anchored as a Memo:
  `3sk4XG95xoBTiZ1VKptscVcpbsXMTK4X8A1AxEcEwKdr1ivcVcV9RKmcNBoHXbhEd74KouVDiTs1dASsbGAqTc8K`
  (slot 478995085, 2026-12-08 12:40:04 UTC). Fee 0.000005 SOL.
- `verify` on that export: MATCH. One byte appended to one file: refused (SHA-256 does not match manifest.json).
- This is a test of the path. The final anchor is written after the freeze on 12 Dec.

## 2026-12-14: dataset frozen and anchored on Solana mainnet

- Export at 2026-12-14 09:55 UTC: pools 634,932, snapshots 878,192, price_status 27,729, bias_requery 12,858,
  capture_runs 1,841 rows. Tokens launched 2026-11-25T00:41Z to 2026-12-13T10:04Z.
- Digest `2f86c76f57805d706562366978abee23b5bd60b69f65371e174be584f52103d5` (thresholds v2) written as a Memo by the
  dedicated anchor wallet `CMziRTT6d1iXC3tm4rV1oCSofnERfy8C8pzg652SxPcD`:
  `64UDRQHBXZhBL2KFY4SPV9hf9cZDpJcjKVprHY7pXee8isJZNZPq34SkKkzxGMiCJmkNd55HRRom4BbrdSuRw6tR`, slot 481366887.
- `verify --cluster mainnet` on the frozen copy: MATCH.
- Dashboard rebuilt with `demo` from the frozen dataset and deployed, so every number on the page is the anchored one.
- Headline cells (Wilson 95%): pump.fun day 1 5,906/370,259 = 1.60% [1.56–1.64], day 7 214/361,175 = 0.06%
  [0.05–0.07], day 14 39/95,317 = 0.04% [0.03–0.06]. Raydium LaunchLab day 7 9/4,305 = 0.21%, Meteora DBC day 7
  8/15,918 = 0.05%, LetsBonk and Bags day 7 0. Day 1, 7 and 14 are different cohorts, so they are not a curve of the
  same tokens.
