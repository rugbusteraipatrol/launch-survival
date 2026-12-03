"""Late-discovery bias, first pass.

Re-query the megafilter for pump.fun birth windows that are now past the ~7-day listing cliff and compare what a
late study would still find with the full cohort we captured while the pools were young.

    python scripts/bias_requery.py --from-hours 169 --to-hours 186
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime

from survival.client import CoinGeckoClient
from survival.env import load_env
from survival.store import connect

SCHEMA = """
create table if not exists bias_requery (
    run_at text not null,
    dex text not null,
    pool text not null,
    pool_created_at text,
    primary key (run_at, pool)
);
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dex", default="pump-fun")
    ap.add_argument("--from-hours", type=int, default=169)
    ap.add_argument("--to-hours", type=int, default=186)
    args = ap.parse_args()
    load_env()
    db = connect()
    db.executescript(SCHEMA)
    run_at = datetime.now(UTC).isoformat(timespec="seconds")
    found = 0
    with CoinGeckoClient() as cg:
        for h in range(args.from_hours, args.to_hours):
            n = 0
            for d in cg.megafilter(dex=args.dex, created_hour_min=h, created_hour_max=h + 1, max_pages=50):
                a = d["attributes"]
                db.execute("insert or ignore into bias_requery values (?,?,?,?)",
                           (run_at, args.dex, a["address"], a.get("pool_created_at")))
                n += 1
            db.commit()
            found += n
            print(f"{args.dex} {h}-{h + 1}h: {n} still listed", flush=True)
    print("run_at", run_at, "found", found, "calls", cg.calls)


if __name__ == "__main__":
    main()
