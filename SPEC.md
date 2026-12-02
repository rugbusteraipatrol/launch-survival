# Launch Survival — Build Spec (v2)

Long Tail Hackathon (Superteam × CoinGecko API, Solana) · build window 1–15 Dec 2026 · winners 22 Dec
Track: **Analytics, Data & Media** (lens: "is the insight original and accurate, and would people share it?")
Replaces the v1 "Creator Dump Radar" spec. Working name; the owner picks the final name.

Rules checked on 2026-12-02 from the official listing (superteam.fun/earn/listing/long-tail-analytics-data-and-media-with-coingecko-data):
new work from 1 Dec only (README must say what is new), CoinGecko API core, Solana used meaningfully,
no keys in the repo, no fabricated results, judge can run it from the README, ≤3-minute demo, CoinGecko attribution.

## 1. The question (everything serves this)

> How many new Solana tokens are still alive 1, 7 and 30 days after launch —
> by launchpad, by graduation, and by **the creator's launch history**?

CoinGecko lists "Launchpad survival study" as its first Analytics idea. Our edge is the creator angle:
does a creator who has launched many tokens before produce tokens that die faster? We publish
whatever the data says, including "no difference".

## 2. Definitions (pre-registered in `survival/config.py`, versioned in `docs/THRESHOLD_CHANGES.md`)

- **Launch cohort:** Solana pools created in a given UTC day, per launchpad/DEX, taken from the
  CoinGecko pools megafilter (`networks=solana`, `dexes=…`, `pool_created_hour_min/max`, `sort=pool_created_at_desc`).
  Sampling rule fixed in config (cap per cohort per DEX), written on the dashboard.
- **Alive at day N:** in the 24 h window ending N days after creation, USD volume ≥ `ALIVE_MIN_VOLUME_USD`
  and close ≥ `ALIVE_MIN_PRICE_FRACTION` × post-launch peak (from pool OHLCV).
- **Alive now:** current `reserve_in_usd` ≥ `ALIVE_MIN_RESERVE_USD` (pool data) — **graduated pools only**.
  Probe 2026-12-02: non-graduated pump.fun bonding-curve pools report ~$2.4–2.8k reserve even with no trades for
  weeks (virtual curve reserve), so for them "alive" is decided by trading activity only.
- **Liquidity pulled:** a `remove` liquidity event ≥ `PULL_MIN_FRACTION` of the pool's peak liquidity
  (CoinGecko liquidity events; PumpSwap and Meteora DAMM v2 only, May 2026 onward). Shown only where supported.
- **No data / not resolvable** is its own bucket, never counted as alive or dead.

## 3. Data

CoinGecko Pro API (Analyst key, header `x-cg-pro-api-key`, base `https://pro-api.coingecko.com/api/v3`):
- `/onchain/pools/megafilter` — cohort universe by pool age and DEX
- `/onchain/networks/solana/pools/multi/{addresses}` — up to 50 pools per call; reserve, FDV, `launchpad_details` (graduation)
- `/onchain/networks/solana/pools/{pool}/ohlcv/{timeframe}` — history back to Sep 2021 on Analyst
- `/onchain/networks/solana/pools/{pool}/liquidity_events` — add/remove events
- optional: `/onchain/networks/solana/tokens/{addr}/top_holders`, holders chart

Solana:
- Creator wallet and its prior launches read from chain (Solana RPC) — new code in this repo.
  The RugBuster Solana API may be used as an external service for cross-checks only; it is prior work and is
  named as such in `docs/PRIOR_WORK.md`.
- Weekly dataset snapshot: SHA-256 of the published CSV, written as a **Solana Memo** transaction
  (devnet while building; mainnet only with the owner's word and a dedicated wallet he funds). The dashboard links each
  snapshot's transaction, and `scripts/verify_snapshot.py` re-hashes the CSV and checks the memo.

## 4. Output

Public static dashboard (Cloudflare Pages) + JSON/CSV:
1. Survival curves (day 1 / 7 / 30) per launchpad
2. Same, split by creator history bucket (first launch, 2–10, 11+)
3. Graduated vs not graduated (bonding-curve tokens)
4. "This week's cohort" updating daily
5. Methodology page: definitions, thresholds, sample sizes, what is missing
6. Share cards (PNG) for each headline chart + a weekly X thread draft
7. CoinGecko attribution wherever data is shown

## 5. Out of scope

Trading, wallets holding funds, verdicts or "safe" labels, multi-chain, retraining any model,
reskinning a Builder Kit recipe, claims not backed by the published data.

## 6. Stack

Python 3.12, httpx, SQLite (data) → static HTML + Chart.js. GitHub Actions daily refresh (key as a GitHub secret).
`make test` = ruff + mypy + pytest. CI uses recorded fixtures only, never live APIs.
Judge path: `python -m survival demo` builds the dashboard from fixtures with no key.

## 7. Milestones

| Day | Goal |
|---|---|
| Dec 2–3 | Probe data, CoinGecko client with fixtures, backfill a 30-day sample |
| Dec 4–5 | Survival metrics + creator history join, tests |
| Dec 6–7 | Dashboard v1 live |
| Dec 8 | Memo snapshot + verify script |
| Dec 9–10 | Share cards, daily refresh |
| Dec 11–12 | Hardening, README, PRIOR_WORK, JUDGE_GUIDE |
| Dec 13 | Evidence snapshots, demo script |
| Dec 14 | Owner review, video |
| Dec 15 | Submit (by ~20:00 Belgrade) |

## 8. Honesty rules

Show sample sizes and missing data. Never round in our favour. Do not change thresholds after the first
published run without a versioned note. If the creator angle shows nothing, say so.
