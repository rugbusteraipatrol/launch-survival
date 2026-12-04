"""One-off price-test runs, including seeded samples of screen FAILERS (survival/pricecheck.py).

The hourly job checks new passers itself; use this for samples that validate the screen:

    python scripts/price_test.py --target 24 --dex pump-fun --fail-sample 300
    python scripts/price_test.py --target 24 --dex pump-fun --skip-passers --fail-min-volume 300 --fail-sample 600
"""

from __future__ import annotations

import argparse

from survival import pricecheck
from survival.client import CoinGeckoClient
from survival.env import load_env
from survival.store import connect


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
    load_env()
    db = connect()
    with CoinGeckoClient() as cg:
        counts = pricecheck.run(cg, db, args.target, dex=args.dex, fail_sample=args.fail_sample,
                                fail_min_volume=args.fail_min_volume, seed=args.seed,
                                skip_passers=args.skip_passers, log=True)
        print("done", counts, "calls", cg.calls, flush=True)


if __name__ == "__main__":
    main()
