from __future__ import annotations

from survival.client import Candle
from survival.outcomes import DAY, HOUR, Status, merge_pools, status_at_day

L = 1_700_000_000  # launch time


def c(hours_after: float, price: float, vol: float, high: float | None = None) -> Candle:
    return Candle(int(L + hours_after * HOUR), price, high or price, price, price, vol)


def test_too_young_before_window_ends() -> None:
    assert status_at_day([], L, 7, now_ts=L + 7 * DAY - 1) is Status.TOO_YOUNG
    assert status_at_day([], L, 7, now_ts=L + 7 * DAY) is Status.BELOW


def test_unresolved_when_data_failed() -> None:
    assert status_at_day([], L, 1, now_ts=L + 10 * DAY, data_ok=False) is Status.UNRESOLVED


def test_active_on_day_7() -> None:
    candles = [c(1, 1.0, 50_000), c(150, 0.5, 2_000)]
    assert status_at_day(candles, L, 7, now_ts=L + 8 * DAY) is Status.ACTIVE


def test_below_on_volume() -> None:
    candles = [c(1, 1.0, 50_000), c(150, 0.9, 500)]
    assert status_at_day(candles, L, 7, now_ts=L + 8 * DAY) is Status.BELOW


def test_below_on_price_vs_peak() -> None:
    candles = [c(1, 1.0, 50_000), c(150, 0.05, 5_000)]
    assert status_at_day(candles, L, 7, now_ts=L + 8 * DAY) is Status.BELOW


def test_no_look_ahead_peak() -> None:
    # a later pump on day 10 must not decide day 7
    candles = [c(1, 1.0, 50_000), c(150, 0.5, 2_000), c(230, 100.0, 9_000)]
    assert status_at_day(candles, L, 7, now_ts=L + 12 * DAY) is Status.ACTIVE


def test_window_is_anchored_to_launch_not_utc_day() -> None:
    # trades at hour 23 belong to day 1, at hour 24 to day 2
    candles = [c(23, 1.0, 2_000)]
    assert status_at_day(candles, L, 1, now_ts=L + 3 * DAY) is Status.ACTIVE
    assert status_at_day(candles, L, 2, now_ts=L + 3 * DAY) is Status.BELOW


def test_launch_hour_candle_counts_for_day_1() -> None:
    # real candles are aligned to the clock hour: the first one starts up to 1 h before the launch
    first = Candle(L - 40 * 60, 1.0, 1.0, 1.0, 1.0, 5_000)
    assert status_at_day([first], L, 1, now_ts=L + 3 * DAY) is Status.ACTIVE
    assert status_at_day([first], L, 2, now_ts=L + 3 * DAY) is Status.BELOW


def test_graduated_token_alive_via_second_pool() -> None:
    curve = [c(1, 1.0, 50_000), c(5, 2.0, 80_000)]  # curve stops trading after graduation
    amm = [c(150, 1.5, 3_000)]  # trading continues on the graduated pool
    assert status_at_day(curve, L, 7, now_ts=L + 8 * DAY) is Status.BELOW
    assert status_at_day(merge_pools([curve, amm]), L, 7, now_ts=L + 8 * DAY) is Status.ACTIVE


def test_merge_sums_volume_and_takes_busier_price() -> None:
    a = [c(1, 1.0, 100)]
    b = [c(1, 2.0, 300)]
    m = merge_pools([a, b])
    assert len(m) == 1 and m[0].volume_usd == 400 and m[0].close == 2.0
