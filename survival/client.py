"""CoinGecko onchain API client (Pro/Analyst key, or keyless public GeckoTerminal for development).

The key is read from the environment (COINGECKO_API_KEY, loaded from .env) and only ever sent in
the `x-cg-pro-api-key` header. It is never logged, printed or written to disk by this module.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from typing import Any

import httpx

PRO_BASE = "https://pro-api.coingecko.com/api/v3/onchain"
PUBLIC_BASE = "https://api.geckoterminal.com/api/v2"
USER_AGENT = "launch-survival/0.1 (+https://github.com/rugbusteraipatrol)"

PRO_MIN_INTERVAL_S = 60 / 450  # Analyst = 500 req/min; keep a margin
PUBLIC_MIN_INTERVAL_S = 60 / 28  # keyless = ~30 req/min
RETRY_STATUSES = {429, 500, 502, 503, 504}

JSON = dict[str, Any]


class PlanRequired(RuntimeError):
    """Endpoint needs a paid (Analyst+) key; the keyless public API does not have it."""


class ApiError(RuntimeError):
    def __init__(self, status: int, path: str) -> None:
        super().__init__(f"HTTP {status} for {path}")
        self.status = status
        self.path = path


@dataclass(frozen=True)
class Candle:
    ts: int  # unix seconds, start of the interval (UTC)
    open: float
    high: float
    low: float
    close: float
    volume_usd: float


def parse_ohlcv(payload: JSON) -> list[Candle]:
    """Parse an OHLCV response into candles sorted oldest first."""
    rows = ((payload.get("data") or {}).get("attributes") or {}).get("ohlcv_list") or []
    candles = [Candle(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])) for r in rows]
    return sorted(candles, key=lambda c: c.ts)


class CoinGeckoClient:
    def __init__(
        self,
        api_key: str | None = None,
        *,
        transport: httpx.BaseTransport | None = None,
        min_interval_s: float | None = None,
        max_retries: int = 4,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY", "").strip()
        self.pro = bool(key)
        headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
        if self.pro:
            headers["x-cg-pro-api-key"] = key
        self._http = httpx.Client(
            base_url=PRO_BASE if self.pro else PUBLIC_BASE, headers=headers, timeout=30.0, transport=transport
        )
        default_interval = PRO_MIN_INTERVAL_S if self.pro else PUBLIC_MIN_INTERVAL_S
        self._min_interval = default_interval if min_interval_s is None else min_interval_s
        self._max_retries = max_retries
        self._sleep = sleep
        self._clock = clock
        self._last_call: float | None = None
        self.calls = 0

    @property
    def mode(self) -> str:
        return "pro" if self.pro else "public"

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> CoinGeckoClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # --- transport -----------------------------------------------------------------------------

    def _throttle(self) -> None:
        if self._last_call is not None:
            wait = self._min_interval - (self._clock() - self._last_call)
            if wait > 0:
                self._sleep(wait)
        self._last_call = self._clock()

    def get(self, path: str, params: dict[str, Any] | None = None) -> JSON:
        clean = {k: v for k, v in (params or {}).items() if v is not None}
        for attempt in range(self._max_retries + 1):
            self._throttle()
            self.calls += 1
            resp = self._http.get(path, params=clean)
            if resp.status_code == 200:
                data: JSON = resp.json()
                return data
            if resp.status_code in RETRY_STATUSES and attempt < self._max_retries:
                retry_after = resp.headers.get("retry-after", "")
                delay = float(retry_after) if retry_after.replace(".", "", 1).isdigit() else 2.0 * 2**attempt
                self._sleep(min(delay, 60.0))
                continue
            raise ApiError(resp.status_code, path)
        raise AssertionError("unreachable")

    def _require_pro(self, what: str) -> None:
        if not self.pro:
            raise PlanRequired(f"{what} needs a CoinGecko Analyst key (set COINGECKO_API_KEY in .env)")

    # --- endpoints ----------------------------------------------------------------------------

    def dexes(self, network: str = "solana") -> list[JSON]:
        out: list[JSON] = []
        for page in range(1, 20):
            data = self.get(f"/networks/{network}/dexes", {"page": page}).get("data") or []
            out.extend(data)
            if len(data) < 100:
                break
        return out

    def token_pools(self, token: str, network: str = "solana") -> list[JSON]:
        data: list[JSON] = self.get(f"/networks/{network}/tokens/{token}/pools", {"page": 1}).get("data") or []
        return data

    def pools_multi(self, addresses: Iterable[str], network: str = "solana", include: str = "base_token,dex") -> JSON:
        """Pool snapshots (reserve, FDV, launchpad details). Batches of 50 (pro) / 30 (public).

        Returns {"data": [...], "included": [...]} merged across batches.
        """
        addrs = list(dict.fromkeys(addresses))
        size = 50 if self.pro else 30
        merged: JSON = {"data": [], "included": []}
        for i in range(0, len(addrs), size):
            chunk = ",".join(addrs[i : i + size])
            resp = self.get(f"/networks/{network}/pools/multi/{chunk}", {"include": include})
            merged["data"].extend(resp.get("data") or [])
            merged["included"].extend(resp.get("included") or [])
        return merged

    def pool_ohlcv(
        self,
        pool: str,
        timeframe: str = "day",
        *,
        network: str = "solana",
        aggregate: int = 1,
        before_timestamp: int | None = None,
        limit: int = 1000,
    ) -> list[Candle]:
        payload = self.get(
            f"/networks/{network}/pools/{pool}/ohlcv/{timeframe}",
            {"aggregate": aggregate, "before_timestamp": before_timestamp, "limit": limit, "currency": "usd"},
        )
        return parse_ohlcv(payload)

    def megafilter(
        self,
        *,
        dex: str,
        created_hour_min: int,
        created_hour_max: int,
        max_pages: int,
        network: str = "solana",
        sort: str = "pool_created_at_desc",
    ) -> Iterator[JSON]:
        """Pools on one DEX whose age is between created_hour_min and created_hour_max hours."""
        self._require_pro("megafilter")
        for page in range(1, max_pages + 1):
            data = self.get(
                "/pools/megafilter",
                {
                    "networks": network,
                    "dexes": dex,
                    "pool_created_hour_min": created_hour_min,
                    "pool_created_hour_max": created_hour_max,
                    "sort": sort,
                    "page": page,
                    "include": "base_token",
                },
            ).get("data") or []
            yield from data
            if len(data) < 20:
                return

    def liquidity_events(self, pool: str, network: str = "solana", max_pages: int = 20) -> list[JSON]:
        self._require_pro("liquidity events")
        out: list[JSON] = []
        cursor: str | None = None
        for _ in range(max_pages):
            resp = self.get(f"/networks/{network}/pools/{pool}/liquidity_events", {"cursor": cursor})
            out.extend(resp.get("data") or [])
            cursor = (resp.get("meta") or {}).get("next_cursor")
            if not cursor:
                break
        return out
