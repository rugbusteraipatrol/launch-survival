"""Pre-registered definitions and thresholds.

Every number that decides "alive", "dead" or "pulled" lives here. After the first published
run, any change gets a versioned entry in docs/THRESHOLD_CHANGES.md and a bump of
THRESHOLDS_VERSION, so old and new results are never mixed silently.
"""

from __future__ import annotations

THRESHOLDS_VERSION = "v2"  # v1 published 2026-12-03 (volume only); v2 2026-12-04, see docs/THRESHOLD_CHANGES.md

# --- Alive at day N (from pool OHLCV, hourly candles, USD) -------------------------------------
# Unit = one launched TOKEN (not one pool). A pump.fun token that graduates moves its trading from
# the bonding-curve pool to a PumpSwap pool; volume and price are summed/taken across all of the
# token's pools, otherwise every graduated token would look dead the day it graduates.
# In the 24 h window [launch + (N-1) days, launch + N days):
ALIVE_MIN_VOLUME_USD = 1_000.0  # at least this much traded volume (all pools of the token)
ALIVE_MIN_PRICE_FRACTION = 0.10  # and close >= 10% of the peak reached UP TO day N (no look-ahead)
SURVIVAL_DAYS = (1, 7, 14, 30)  # 30 is reported only for cohorts that are >= 30 days old; never extrapolated
# Day 1 leaves out the candle that holds the launch: many tokens trade only in their launch hour (v2).
DAY1_EXCLUDES_LAUNCH_HOUR = True
MIN_CELL_N = 30  # cells with fewer tokens are shown greyed out, with Wilson 95% intervals everywhere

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
# Launchpads (bonding-curve venues) as named by CoinGecko onchain. PumpSwap is where pump.fun tokens
# graduate to, so it is not a launch venue. All pools are captured (no sampling): ~1,500 pump.fun
# pools per hour on 2026-11-30.
COHORT_DEXES = ("pump-fun", "raydium-launchlab", "meteora-dbc", "bags-fm", "letsbonk-fun", "moonit")
CAPTURE_MAX_AGE_HOURS = 216  # megafilter is complete for ~7-9 days, then pools drop out of it
