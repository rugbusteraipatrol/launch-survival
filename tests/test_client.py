"""Client tests replay recorded fixtures through httpx.MockTransport. No network."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest

from survival.client import ApiError, CoinGeckoClient, PlanRequired, parse_ohlcv

FIX = Path(__file__).parent / "fixtures"


def load(name: str) -> dict:
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def make_client(handler, api_key: str = "", **kw) -> CoinGeckoClient:
    kw.setdefault("min_interval_s", 0)
    kw.setdefault("sleep", lambda s: None)
    return CoinGeckoClient(api_key=api_key, transport=httpx.MockTransport(handler), **kw)


def test_parse_ohlcv_sorted_oldest_first() -> None:
    candles = parse_ohlcv(load("ohlcv_day_0.json"))
    assert candles, "fixture has candles"
    assert [c.ts for c in candles] == sorted(c.ts for c in candles)
    assert all(c.high >= c.low and c.volume_usd >= 0 for c in candles)


def test_parse_ohlcv_empty() -> None:
    assert parse_ohlcv({}) == []
    assert parse_ohlcv({"data": {"attributes": {"ohlcv_list": []}}}) == []


def test_pro_mode_sends_key_header_and_pro_base() -> None:
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=load("ohlcv_day_0.json"))

    with make_client(handler, api_key="test-key") as cg:
        assert cg.mode == "pro"
        cg.pool_ohlcv("POOL")
    req = seen[0]
    assert req.headers["x-cg-pro-api-key"] == "test-key"
    assert str(req.url).startswith("https://pro-api.coingecko.com/api/v3/onchain/networks/solana/pools/POOL/ohlcv/day")
    assert req.url.params["currency"] == "usd"


def test_public_mode_has_no_key_header() -> None:
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=load("pools_multi.json"))

    with make_client(handler) as cg:
        assert cg.mode == "public"
        out = cg.pools_multi(["A", "B"])
    assert "x-cg-pro-api-key" not in seen[0].headers
    assert str(seen[0].url).startswith("https://api.geckoterminal.com/api/v2/networks/solana/pools/multi/A,B")
    assert out["data"]


def test_pools_multi_batches_by_plan() -> None:
    paths: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        paths.append(req.url.path)
        return httpx.Response(200, json={"data": [], "included": []})

    addrs = [f"P{i}" for i in range(120)]
    with make_client(handler, api_key="k") as cg:
        cg.pools_multi(addrs)
    assert len(paths) == 3  # 50 + 50 + 20
    with make_client(handler) as cg:
        paths.clear()
        cg.pools_multi(addrs)
    assert len(paths) == 4  # 30 x 4


def test_retries_429_then_succeeds() -> None:
    calls = {"n": 0}
    slept: list[float] = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] < 3:
            return httpx.Response(429, headers={"retry-after": "1"})
        return httpx.Response(200, json=load("ohlcv_day_1.json"))

    with make_client(handler, sleep=slept.append) as cg:
        assert cg.pool_ohlcv("P")
    assert calls["n"] == 3
    assert slept == [1.0, 1.0]


def test_gives_up_and_raises() -> None:
    with make_client(lambda r: httpx.Response(429), max_retries=2) as cg, pytest.raises(ApiError) as e:
        cg.pool_ohlcv("P")
    assert e.value.status == 429


def test_404_not_retried() -> None:
    calls = {"n": 0}

    def handler(req: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return httpx.Response(404)

    with make_client(handler) as cg, pytest.raises(ApiError):
        cg.pool_ohlcv("P")
    assert calls["n"] == 1


def test_throttle_waits_min_interval() -> None:
    now = {"t": 100.0}
    slept: list[float] = []

    def sleep(s: float) -> None:
        slept.append(s)
        now["t"] += s

    def handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": []})

    with make_client(handler, min_interval_s=2.0, sleep=sleep, clock=lambda: now["t"]) as cg:
        cg.get("/x")
        cg.get("/x")
    assert slept == [2.0]


def test_megafilter_and_liquidity_need_key() -> None:
    with make_client(lambda r: httpx.Response(200, json={})) as cg:
        with pytest.raises(PlanRequired):
            list(cg.megafilter(dex="pump-fun", created_hour_min=24, created_hour_max=48, max_pages=1))
        with pytest.raises(PlanRequired):
            cg.liquidity_events("P")


def test_megafilter_pages_until_short_page() -> None:
    pages: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        pages.append(req.url.params["page"])
        n = 20 if req.url.params["page"] == "1" else 5
        return httpx.Response(200, json={"data": [{"id": i} for i in range(n)]})

    with make_client(handler, api_key="k") as cg:
        rows = list(cg.megafilter(dex="pump-fun", created_hour_min=24, created_hour_max=48, max_pages=10))
    assert len(rows) == 25 and pages == ["1", "2"]
