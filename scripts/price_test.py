"""Apply the full activity test (volume AND price) to tokens that passed the volume screen.

The snapshot gives 24 h volume only. A token counts as active on day N only if its day-N volume is at
least $1k AND its last traded close on day N is at least 10% of the peak reached up to the end of day N
(SPEC, survival/outcomes.py). This script pulls hourly candles for the launch pool and the graduated
pool, merges them and stores the day-N status.

A seeded random sample of volume-FAILERS is checked the same way, to measure how often the snapshot
screen disagrees with candles (it should almost never pass a token the candles call active).

    python scripts/price_test.py --target 24 --dex pump-fun --fail-sample 300
"""

from __future__ import annotations

import argparse
import random
from datetime import UTC, datetime

from survival.client import CoinGeckoClient, ApiError
from survival.env import load_env
from survival.outcomes import DAY, merge_pools, status_at_day
from survival.store import connect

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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, choices=(24, 168, 336), required=True)
    ap.add_argument("--dex", default="pump-fun")
    ap.add_argument("--fail-sample", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261204)
    ap.add_argument("--fail-min-volume", type=float, default=0.0,
                    help="sample failers only from snapshot volume >= this (near-threshold check)")
    ap.add_argument("--skip-passers", action="store_true")
    args = ap.parse_args()
    day = args.target // 24
    load_env()
    db = connect()
    db.executescript(SCHEMA)
    rows = db.execute(
        """select p.pool, p.pool_created_at, s.dest_pool,
                  (coalesce(s.volume_h24,0)+coalesce(s.dest_volume_h24,0)) >= 1000,
                  coalesce(s.volume_h24,0)+coalesce(s.dest_volume_h24,0)
           from snapshots s join pools p on p.pool=s.pool
           where p.dex=? and s.target_age_h=?
             and not exists (select 1 from price_status x where x.pool=p.pool and x.target_age_h=s.target_age_h)
           order by p.pool""",
        (args.dex, args.target),
    ).fetchall()
    passers = [] if args.skip_passers else [r for r in rows if r[3]]
    failers = [r for r in rows if not r[3] and r[4] >= args.fail_min_volume]
    rng = random.Random(args.seed)
    sample = rng.sample(failers, min(args.fail_sample, len(failers)))
    todo = [(r, "pass") for r in passers] + [(r, "fail_sample") for r in sample]
    print(f"{args.dex} day {day}: {len(passers)} passers, {len(sample)} sampled failers to check", flush=True)
    now = int(datetime.now(UTC).timestamp())
    counts: dict[tuple[str, str], int] = {}
    with CoinGeckoClient() as cg:
        for i, ((pool, created, dest, _, _v), screen) in enumerate(todo, 1):
            launch = ts(created)
            before = launch + day * DAY + 3600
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
            status = status_at_day(candles, launch, day, now, data_ok=ok)
            start, end = launch + (day - 1) * DAY, launch + day * DAY
            # same windowing as outcomes.status_at_day (launch-hour candle clamped to the launch)
            win = [c for c in candles if start <= max(c.ts, launch) < end]
            traded = [c for c in win if c.volume_usd > 0]
            peak = max((c.high for c in candles if max(c.ts, launch) < end), default=None)
            first_hour = sum(c.volume_usd for c in candles if c.ts <= launch < c.ts + 3600)
            db.execute(
                "insert or replace into price_status values (?,?,?,?,?,?,?,?,?)",
                (pool, args.target, screen, str(status), sum(c.volume_usd for c in win), first_hour, peak,
                 traded[-1].close if traded else None, datetime.now(UTC).isoformat(timespec="seconds")),
            )
            counts[(screen, str(status))] = counts.get((screen, str(status)), 0) + 1
            if i % 100 == 0:
                db.commit()
                print(f"  {i}/{len(todo)} {counts} calls {cg.calls}", flush=True)
        db.commit()
        print("done", counts, "calls", cg.calls, flush=True)


if __name__ == "__main__":
    main()
