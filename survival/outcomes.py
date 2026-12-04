"""Day-N activity status of one launched token from hourly candles (pure functions, no I/O).

Day N = the 24 h window [launch + (N-1)*24h, launch + N*24h), anchored to the launch time, not to
UTC days. The peak used for the price test is the highest high seen BEFORE the end of that window
(no look-ahead). Candles from all pools of the token (launch curve + graduated pool) are merged.
"""

from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum

from survival import config
from survival.client import Candle

HOUR = 3600
DAY = 24 * HOUR


class Status(StrEnum):
    ACTIVE = "active"  # met the activity test on day N
    BELOW = "below"  # data covers the window, test not met
    UNRESOLVED = "unresolved"  # data missing or an API error; never counted as active or dead
    TOO_YOUNG = "too_young"  # day N has not finished yet


def merge_pools(series: Iterable[list[Candle]]) -> list[Candle]:
    """Merge hourly candles of several pools: volume is summed, price comes from the busier pool."""
    by_ts: dict[int, Candle] = {}
    for candles in series:
        for c in candles:
            cur = by_ts.get(c.ts)
            if cur is None:
                by_ts[c.ts] = c
                continue
            busier = c if c.volume_usd > cur.volume_usd else cur
            by_ts[c.ts] = Candle(c.ts, busier.open, busier.high, busier.low, busier.close,
                                 cur.volume_usd + c.volume_usd)
    return [by_ts[t] for t in sorted(by_ts)]


def status_at_day(
    candles: list[Candle],
    launch_ts: int,
    day: int,
    now_ts: int,
    *,
    data_ok: bool = True,
    min_volume_usd: float = config.ALIVE_MIN_VOLUME_USD,
    min_price_fraction: float = config.ALIVE_MIN_PRICE_FRACTION,
) -> Status:
    start = launch_ts + (day - 1) * DAY
    end = launch_ts + day * DAY
    if now_ts < end:
        return Status.TOO_YOUNG
    if not data_ok:
        return Status.UNRESOLVED
    # an hourly candle starting at ts covers [ts, ts+1h); count it in the window its start falls in.
    # The launch-hour candle starts BEFORE the launch (candles are aligned to the clock hour), so its
    # start is clamped to the launch time, otherwise all first-hour trading would be dropped from day 1.
    window = [c for c in candles if start <= max(c.ts, launch_ts) < end]
    volume = sum(c.volume_usd for c in window)
    if volume < min_volume_usd:
        return Status.BELOW
    seen = [c for c in candles if max(c.ts, launch_ts) < end]
    peak = max((c.high for c in seen), default=0.0)
    traded = [c for c in window if c.volume_usd > 0]
    close = traded[-1].close if traded else 0.0
    if peak <= 0 or close < min_price_fraction * peak:
        return Status.BELOW
    return Status.ACTIVE
