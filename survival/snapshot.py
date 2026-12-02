"""Snapshots of every captured pool at fixed ages (24 h, 168 h, 336 h after launch).

pools/multi returns 24 h volume, unique traders, reserve, price and launchpad graduation details
(`completed`, `migrated_destination_pool_address`). Taken at age 24 h, the h24 numbers cover day 1;
at 168 h they cover day 7. Graduated pools are followed to their destination pool in the same run.
50 pools per call, so the whole population is covered (no sampling).
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime, timedelta
from typing import Any

from survival.client import CoinGeckoClient

TARGET_AGES_H = (24, 168, 336)
WINDOW_H = 2.0  # snapshot pools aged [target, target + WINDOW_H) that have no snapshot yet

SCHEMA = """
create table if not exists snapshots (
    pool text not null,
    target_age_h integer not null,
    taken_at text not null,
    age_h real not null,
    volume_h24 real, unique_traders_h24 integer, buys_h24 integer, sells_h24 integer,
    reserve_usd real, price_usd real, fdv_usd real,
    grad_completed integer, grad_completed_at text, dest_pool text,
    dest_volume_h24 real, dest_unique_traders_h24 integer, dest_reserve_usd real, dest_price_usd real,
    primary key (pool, target_age_h)
);
"""


def _f(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _i(v: Any) -> int | None:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _parse(a: dict[str, Any]) -> dict[str, Any]:
    tx = ((a.get("transactions") or {}).get("h24")) or {}
    lp = a.get("launchpad_details") or {}
    return {
        "volume_h24": _f((a.get("volume_usd") or {}).get("h24")),
        "unique_traders_h24": _i(tx.get("unique_traders")),
        "buys_h24": _i(tx.get("buys")),
        "sells_h24": _i(tx.get("sells")),
        "reserve_usd": _f(a.get("reserve_in_usd")),
        "price_usd": _f(a.get("base_token_price_usd")),
        "fdv_usd": _f(a.get("fdv_usd")),
        "grad_completed": None if not lp else int(bool(lp.get("completed"))),
        "grad_completed_at": lp.get("completed_at"),
        "dest_pool": lp.get("migrated_destination_pool_address"),
    }


def due_pools(db: sqlite3.Connection, target_h: int, now: datetime) -> list[tuple[str, str]]:
    lo = (now - timedelta(hours=target_h + WINDOW_H)).isoformat(timespec="seconds")
    hi = (now - timedelta(hours=target_h)).isoformat(timespec="seconds")
    rows = db.execute(
        """select p.pool, p.pool_created_at from pools p
           where replace(p.pool_created_at, 'Z', '+00:00') > ? and replace(p.pool_created_at, 'Z', '+00:00') <= ?
             and not exists (select 1 from snapshots s where s.pool = p.pool and s.target_age_h = ?)""",
        (lo, hi, target_h),
    ).fetchall()
    return [(r[0], r[1]) for r in rows]


def take_snapshots(cg: CoinGeckoClient, db: sqlite3.Connection, now: datetime | None = None) -> dict[int, int]:
    db.executescript(SCHEMA)
    now = now or datetime.now(UTC)
    done: dict[int, int] = {}
    for target in TARGET_AGES_H:
        due = due_pools(db, target, now)
        if not due:
            done[target] = 0
            continue
        created = dict(due)
        data = cg.pools_multi(created.keys(), include="base_token")["data"]
        parsed = {d["attributes"]["address"]: _parse(d["attributes"]) for d in data}
        dests = [p["dest_pool"] for p in parsed.values() if p["dest_pool"]]
        dest_parsed: dict[str, dict[str, Any]] = {}
        if dests:
            for d in cg.pools_multi(dests, include="base_token")["data"]:
                dest_parsed[d["attributes"]["address"]] = _parse(d["attributes"])
        taken = now.isoformat(timespec="seconds")
        for pool, p in parsed.items():
            c = datetime.fromisoformat(created[pool].replace("Z", "+00:00"))
            dp = dest_parsed.get(p["dest_pool"] or "", {})
            db.execute(
                "insert or ignore into snapshots values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (pool, target, taken, round((now - c).total_seconds() / 3600, 2),
                 p["volume_h24"], p["unique_traders_h24"], p["buys_h24"], p["sells_h24"],
                 p["reserve_usd"], p["price_usd"], p["fdv_usd"],
                 p["grad_completed"], p["grad_completed_at"], p["dest_pool"],
                 dp.get("volume_h24"), dp.get("unique_traders_h24"), dp.get("reserve_usd"), dp.get("price_usd")),
            )
        db.commit()
        done[target] = len(parsed)
    return done
