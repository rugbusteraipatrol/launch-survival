"""Check the CoinGecko key from .env works (never prints the key)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from survival.client import CoinGeckoClient  # noqa: E402
from survival.env import load_env  # noqa: E402


def main() -> None:
    load_env()
    with CoinGeckoClient() as cg:
        print("mode:", cg.mode)
        if not cg.pro:
            sys.exit("no key in .env")
        rows = list(cg.megafilter(dex="pump-fun", created_hour_min=24 * 7, created_hour_max=24 * 8, max_pages=1))
        print("megafilter pump-fun pools aged 7-8 days (page 1):", len(rows))
        if rows:
            a = rows[0]["attributes"]
            print("example:", a.get("name"), "| created", a.get("pool_created_at"),
                  "| reserve", a.get("reserve_in_usd"))
        print("api calls:", cg.calls)


if __name__ == "__main__":
    main()
