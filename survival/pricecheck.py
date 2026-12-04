"""Full activity test (volume AND price) from hourly candles, for tokens that passed the snapshot volume screen.

The snapshot gives 24 h volume only. A token counts as active on day N only if its day-N volume is at least
$1k AND its last traded close on day N is at least 10% of the peak reached up to the end of day N (SPEC,
survival/outcomes.py). Candles of the launch pool and the graduated pool are merged.

Day 1 is reported EXCLUDING the launch-hour candle (docs/THRESHOLD_CHANGES.md, v2): many tokens trade only in
their first hour, and the 24 h snapshot sometimes still contains that hour and sometimes not. The volume of the
launch-hour candle is stored separately so both readings can be computed.
"""

from __future__ import annotations

import random
import sqlite3
from datetime import UTC, datetime

from survival.client import ApiError, CoinGeckoClient
from survival.outcomes import DAY, HOUR, merge_pools, status_at_day

SCHEMA = """
create table if not exists price_status (
    pool text not null,
    target_age_h integer not null,
    screen text not null,          -- 'pass' (snapshot volume >= $1k) or 'fail_sample'
    status text not null,          -- active / below / unresolved / too_young
    day_volume_usd real,
    first_hour_volume_usd real,    -- volume of the candle that holds the launch (the launch burst)
    peak real,
    close real,
    checked_at text not null,
    primary key (pool, target_age_h)
);
"""


def ts(s: str) -> int:
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


Pending = list[tuple[str, str, str | None, int, float]]


def pending(db: sqlite3.Connection, target: int, dex: str | None = None) -> Pending:
    """Snapshots at `target` with no price_status yet: (pool, created, dest, passed_screen, screen_volume)."""
    db.executescript(SCHEMA)
    q = """select p.pool, p.pool_created_at, s.dest_pool,
                  (coalesce(s.volume_h24,0)+coalesce(s.dest_volume_h24,0)) >= 1000,
                  coalesce(s.volume_h24,0)+coalesce(s.dest_volume_h24,0)
           from snapshots s join pools p on p.pool=s.pool
           where s.target_age_h=? and (? is null or p.dex=?)
             and not exists (select 1 from price_status x where x.pool=p.pool and x.target_age_h=s.target_age_h)
           order by p.pool"""
    return db.execute(q, (target, dex, dex)).fetchall()


def check_one(cg: CoinGeckoClient, db: sqlite3.Connection, pool: str, created: str, dest: str | None,
              target: int, screen: str, now: int) -> str:
    day = target // 24
    launch = ts(created)
    before = launch + day * DAY + HOUR
    ok = True
    series = []
    for addr in (pool, dest):
        if not addr:
            continue
        try:
            series.append(cg.pool_ohlcv(addr, "hour", before_timestamp=before, limit=1000))
        except ApiError:
            ok = False
    candles = merge_pools(series)
    status = str(status_at_day(candles, launch, day, now, data_ok=ok))
    start, end = launch + (day - 1) * DAY, launch + day * DAY
    # same windowing as outcomes.status_at_day (launch-hour candle clamped to the launch)
    win = [c for c in candles if start <= max(c.ts, launch) < end]
    traded = [c for c in win if c.volume_usd > 0]
    peak = max((c.high for c in candles if max(c.ts, launch) < end), default=None)
    first_hour = sum(c.volume_usd for c in candles if c.ts <= launch < c.ts + HOUR)
    db.execute(
        "insert or replace into price_status values (?,?,?,?,?,?,?,?,?)",
        (pool, target, screen, status, sum(c.volume_usd for c in win), first_hour, peak,
         traded[-1].close if traded else None, datetime.now(UTC).isoformat(timespec="seconds")),
    )
    return status


def run(cg: CoinGeckoClient, db: sqlite3.Connection, target: int, *, dex: str | None = None,
        fail_sample: int = 0, fail_min_volume: float = 0.0, seed: int = 20261204,
        skip_passers: bool = False, log: bool = False) -> dict[tuple[str, str], int]:
    rows = pending(db, target, dex)
    passers = [] if skip_passers else [r for r in rows if r[3]]
    failers = [r for r in rows if not r[3] and r[4] >= fail_min_volume]
    sample = random.Random(seed).sample(failers, min(fail_sample, len(failers)))
    todo = [(r, "pass") for r in passers] + [(r, "fail_sample") for r in sample]
    if log:
        print(f"{dex or 'all'} day {target // 24}: {len(passers)} passers, {len(sample)} sampled failers", flush=True)
    now = int(datetime.now(UTC).timestamp())
    counts: dict[tuple[str, str], int] = {}
    for i, ((pool, created, dest, _, _v), screen) in enumerate(todo, 1):
        status = check_one(cg, db, pool, created, dest, target, screen, now)
        counts[(screen, status)] = counts.get((screen, status), 0) + 1
        if i % 100 == 0:
            db.commit()
            if log:
                print(f"  {i}/{len(todo)} {counts} calls {cg.calls}", flush=True)
    db.commit()
    return counts
