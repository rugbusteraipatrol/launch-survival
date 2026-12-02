"""Capture launch cohorts from the CoinGecko megafilter while they are still complete.

Probe 2026-12-02: megafilter lists every pump.fun pool for roughly the first 7-9 days, then most
pools drop out of it (10 d: ~53 per hour, 28 d: ~6 per hour vs 800+ per hour at 2-7 d). Cohorts
taken from megafilter for older dates would be survivorship-biased, so we capture pool addresses
early and track them later by address (pools/multi + OHLCV keep working after they leave the list).
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from typing import Any

from survival.client import CoinGeckoClient

MAX_PAGES_PER_WINDOW = 200  # 20 pools per page


def _float(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def capture_window(cg: CoinGeckoClient, db: sqlite3.Connection, dex: str, hour_min: int, hour_max: int) -> int:
    now = datetime.now(UTC)
    n = 0
    for row in cg.megafilter(dex=dex, created_hour_min=hour_min, created_hour_max=hour_max,
                             max_pages=MAX_PAGES_PER_WINDOW):
        a = row.get("attributes") or {}
        created = a.get("pool_created_at")
        pool = a.get("address")
        if not created or not pool:
            continue
        age_h = (now - datetime.fromisoformat(created.replace("Z", "+00:00"))).total_seconds() / 3600
        base = ((row.get("relationships") or {}).get("base_token") or {}).get("data") or {}
        db.execute(
            "insert or ignore into pools values (?,?,?,?,?,?,?,?,?)",
            (pool, dex, str(base.get("id", "")).removeprefix("solana_"), a.get("name"), created,
             now.isoformat(timespec="seconds"), round(age_h, 2), _float(a.get("reserve_in_usd")),
             _float(a.get("fdv_usd"))),
        )
        n += 1
    hit_cap = int(n >= MAX_PAGES_PER_WINDOW * 20)
    db.execute("insert into capture_runs values (?,?,?,?,?,?)",
               (now.isoformat(timespec="seconds"), dex, hour_min, hour_max, n, hit_cap))
    db.commit()
    return n
