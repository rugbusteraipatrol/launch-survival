"""Pre-registered definitions and thresholds.

Every number that decides "alive", "dead" or "pulled" lives here. After the first published
run, any change gets a versioned entry in docs/THRESHOLD_CHANGES.md and a bump of
THRESHOLDS_VERSION, so old and new results are never mixed silently.
"""

from __future__ import annotations

THRESHOLDS_VERSION = "v1-draft"  # becomes "v1" on the first published run

# --- Alive at day N (from pool OHLCV, daily candles, USD) -------------------------------------
# In the 24 h candle that ends N days after pool creation:
ALIVE_MIN_VOLUME_USD = 1_000.0  # at least this much traded volume
ALIVE_MIN_PRICE_FRACTION = 0.10  # and close >= 10% of the post-launch peak (high)
SURVIVAL_DAYS = (1, 7, 30)

# --- Alive now (pool reserve) -----------------------------------------------------------------
# Graduated / non-bonding-curve pools only. Non-graduated pump.fun bonding-curve pools report a
# virtual reserve of roughly $2.4-2.8k even with no trades for weeks (probe 2026-12-02), so their
# reserve is never used as a sign of life.
ALIVE_MIN_RESERVE_USD = 5_000.0

# --- Liquidity pulled (CoinGecko liquidity events; PumpSwap + Meteora DAMM v2, May 2026+) ------
PULL_MIN_FRACTION = 0.80  # one remove event >= 80% of the pool's peak liquidity

# --- Creator history buckets (number of prior launches by the same creator wallet) -------------
CREATOR_BUCKETS = ((0, 0, "first launch"), (1, 9, "2-10 launches"), (10, None, "11+ launches"))

# --- Cohort sampling --------------------------------------------------------------------------
NETWORK = "solana"
COHORT_DEXES = ("pump-fun", "pumpswap", "raydium-launchlab", "meteora-dbc")
COHORT_CAP_PER_DEX_PER_DAY = 200  # megafilter returns 20 per page -> at most 10 pages per DEX/day
