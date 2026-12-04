# Launch Survival — Build Spec (v3, 2026-12-02)

Long Tail Hackathon (Superteam × CoinGecko API, Solana) · build window 1–15 Dec 2026 · submit by 15 Dec 23:59 UTC (aim ~20:00 Belgrade)
Track: **Analytics, Data & Media** (lens: "is the insight original and accurate, and would people share it?")
v3 folds in reviews from Qwen, ChatGPT and Gemini (all three asked the same prompt; ideas checked against the live API).

## 1. The question

> What share of new Solana tokens is still active 1, 7 and 14 days after launch — and how wrong is the
> number you get if you start counting late?

"Most tokens die" is known. Our two original findings, published whatever the data says:
1. **Late-discovery bias.** The megafilter lists every pump.fun pool for ~7–9 days, then most drop out
   (2 d: ~1,500/h; 10 d: ~53/h; 28 d: ~6/h). We captured every launch while young. Around 12 Dec we re-query the
   same birth windows and compare: full cohort vs the subset a late study would still find. Same tokens, same test.
2. **Graduation ≠ survival.** Day-7 activity of tokens that graduated (status frozen at 24 h, so no conditioning on
   the future) vs those that did not, within pump.fun.

Day 30 is shown only for cohorts that are ≥ 30 days old; never extrapolated. Before 15 Dec it says "pending".

## 2. Definitions (`survival/config.py`, versioned in `docs/THRESHOLD_CHANGES.md` after first publication)

- Unit = one launched **token**. Volume is summed over the launch pool and the graduated destination pool
  (`launchpad_details.migrated_destination_pool_address`), otherwise graduates would look dead.
- Day N = `[launch + (N-1)·24h, launch + N·24h)`, anchored to the launch time.
- **Active on day N:** day-N volume ≥ $1,000 AND price ≥ 10% of the peak reached up to day N (no look-ahead).
  Day 1 leaves out the candle that holds the launch (v2, 2026-12-04; see docs/THRESHOLD_CHANGES.md).
  Sensitivity view: ≥ 10 unique traders; volume-only.
- Four statuses: active · below · unresolved (missing data / API error) · too young. Range shown as A/N to (A+U)/N.
- Non-graduated bonding-curve reserve (~$2.5k virtual) is never a sign of life.
- Launchpad = CoinGecko DEX id (pump-fun, raydium-launchlab, meteora-dbc, bags-fm, letsbonk-fun, moonit).
  Pads with fewer than 30 tokens in a cell are greyed out. Wilson 95% intervals everywhere.

## 3. Data (all verified live on 2026-12-02 with the Analyst key)

- `/onchain/pools/megafilter` — capture every new pool per DEX in 1–2 h windows while ≤ 9 days old.
- `/onchain/networks/solana/pools/multi/{≤50}` — hourly snapshots of every pool at age 24 h / 168 h / 336 h:
  h24 volume, unique traders, buys/sells, reserve, price, graduation (`completed`, `completed_at`, destination pool).
  Whole population, no sampling (~1,500 pools/h ÷ 50 per call).
- `/onchain/networks/solana/pools/{pool}/ohlcv/hour` — price test and curves, only for tokens that pass the
  volume test plus a seeded random sample (call budget: 500k/month).
- `/onchain/networks/solana/pools/{pool}/liquidity_events` — LP pulls on graduated PumpSwap / Meteora DAMM v2 pools.
- Solana: migration and creation evidence for the inspectable example token; daily dataset SHA-256 written as a
  Memo (devnet while building; mainnet only on the owner's word). Claim: "this file matches the version committed at
  this slot" — not "the data is correct".

## 4. Output

1. Headline: late-discovery bias chart (two bars, same launch windows, denominators printed).
2. Survival by day (1/7/14) for pump.fun; other pads where n allows.
3. Graduated vs not (frozen at 24 h).
4. **Mint lookup:** paste a token → its launchpad, graduation, day-N status and the base rate of its cohort.
5. Methodology page; share cards (PNG) with CoinGecko attribution; CSV download.
6. `python -m survival demo` rebuilds every chart from the frozen dataset without a key; a keyed command refreshes a
   small live sample.

## 5. Out of scope (decided)

RPC backfill of November launches (too expensive, biased alternatives); funder clustering and creator scoring
(prior RugBuster work); "best launchpad" ranking on overlapping intervals; verdicts or "safe" labels.
Creator history: optional, sample-only, labelled "same-wallet lower bound" — decided after first numbers.

## 6. Stack

Python 3.12+, httpx, SQLite → static HTML + Chart.js on Cloudflare Pages. Hourly job via Windows Task Scheduler on the
owner's always-on machine (`LaunchSurvivalHourly`). `make test` = ruff + mypy + pytest, fixtures only.

## 7. Milestones

| Day | Goal |
|---|---|
| Dec 2 | ✅ key, client, capture of 1–9 day cohorts, hourly snapshots running |
| Dec 3–4 | OHLCV price test for volume-passers + sample; first numbers; first bias re-query on 10–12 d windows |
| Dec 5–7 | Dashboard v1 + mint lookup live |
| Dec 8–9 | Memo snapshot + verify script; share cards |
| Dec 10–11 | Public repo, README (what is new since 1 Dec), PRIOR_WORK, JUDGE_GUIDE |
| Dec 12 | Final late-discovery re-query; freeze dataset |
| Dec 13 | Evidence, demo script |
| Dec 14 | Owner records video |
| Dec 15 | Submit |

## 8. Honesty rules

Show n, missing data and intervals. Never round in our favour. No threshold changes after first publication without a
versioned note. If a finding is null, publish it as null.
