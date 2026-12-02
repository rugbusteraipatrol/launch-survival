"""Record test fixtures from the keyless public API (no key, no secrets in the output).

Usage: python scripts/record_fixtures.py
Writes JSON responses into tests/fixtures/. Tests replay these; they never call the network.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from survival.client import CoinGeckoClient  # noqa: E402

OUT = ROOT / "tests" / "fixtures"


def save(name: str, payload: object) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(json.dumps(payload, indent=1, sort_keys=True), encoding="utf-8")
    print("saved", name)


def main() -> None:
    with CoinGeckoClient(api_key="") as cg:
        assert cg.mode == "public"
        save("dexes_solana_p1.json", cg.get("/networks/solana/dexes", {"page": 1}))
        top = cg.get("/networks/solana/dexes/pump-fun/pools", {"page": 1, "include": "base_token"})
        save("pumpfun_pools_p1.json", top)
        pools = [p["attributes"]["address"] for p in (top.get("data") or [])[:3]]
        multi = cg.get(f"/networks/solana/pools/multi/{','.join(pools)}", {"include": "base_token,dex"})
        save("pools_multi.json", multi)
        for i, pool in enumerate(pools):
            ohlcv = cg.get(f"/networks/solana/pools/{pool}/ohlcv/day", {"limit": 60, "currency": "usd"})
            save(f"ohlcv_day_{i}.json", ohlcv)
        print("api calls:", cg.calls)


if __name__ == "__main__":
    main()
