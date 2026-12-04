"""Build every dashboard number from the database (no hand-typed figures).

Writes web/data/summary.json (charts) and web/data/lookup/<n>.json (mint lookup shards). The shard number is
FNV-1a 32-bit of the mint modulo SHARDS; web/index.html computes the same hash. (Not the first characters of the
mint: base58 is case-sensitive and Windows file names are not, so "8H" and "8h" would overwrite each other.)

Per-token day-N status codes:
  A  active: passed the volume screen AND the candle test (volume + price; day 1 without the launch hour)
  B  below: failed the screen, or passed it and failed the candle test
  P  pending: passed the screen, candle test not run yet
  U  unresolved: candle data missing or an API error
  -  no snapshot for that age (too young, or the snapshot was missed)
"""

from __future__ import annotations

import json
import math
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from survival import config

WEB = Path(__file__).resolve().parents[1] / "web"
TARGETS = (24, 168, 336)
MIN_VOL = config.ALIVE_MIN_VOLUME_USD
SHARDS = 2048


def shard_of(key: str) -> int:
    h = 0x811C9DC5
    for b in key.encode("utf-8"):
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h % SHARDS


def wilson(k: int, n: int) -> dict[str, Any]:
    if n == 0:
        return {"k": 0, "n": 0, "p": None, "lo": None, "hi": None}
    p, z = k / n, 1.96
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return {"k": k, "n": n, "p": p, "lo": max(0.0, c - h), "hi": min(1.0, c + h)}


def day_status(screen_pass: int | None, price: str | None, day_vol: float | None, first_hour: float | None,
               target: int) -> str:
    if screen_pass is None:
        return "-"
    if not screen_pass:
        return "B"
    if price is None:
        return "P"
    if price == "unresolved":
        return "U"
    if price != "active":
        return "B"
    if target == 24 and config.DAY1_EXCLUDES_LAUNCH_HOUR and (day_vol or 0) - (first_hour or 0) < MIN_VOL:
        return "B"
    return "A"


def token_rows(db: sqlite3.Connection) -> dict[str, dict[str, Any]]:
    """One entry per pool with its launchpad, graduation at 24 h and day-1/7/14 status."""
    out: dict[str, dict[str, Any]] = {}
    for pool, dex, mint, created in db.execute("select pool, dex, base_token, pool_created_at from pools"):
        out[pool] = {"pool": pool, "dex": dex, "mint": mint, "created": created, "grad24": None,
                     "s": {t: "-" for t in TARGETS}}
    q = """select s.pool, s.target_age_h,
                  (coalesce(s.volume_h24,0)+coalesce(s.dest_volume_h24,0)) >= ?, s.volume_h24 is null,
                  s.grad_completed, x.status, x.day_volume_usd, x.first_hour_volume_usd
           from snapshots s left join price_status x on x.pool=s.pool and x.target_age_h=s.target_age_h"""
    for pool, target, passed, missing, grad, price, dv, fh in db.execute(q, (MIN_VOL,)):
        row = out.get(pool)
        if row is None:
            continue
        row["s"][target] = "U" if missing else day_status(passed, price, dv, fh, target)
        if target == 24:
            row["grad24"] = grad
    return out


def survival_table(rows: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    cells: dict[tuple[str, int], dict[str, int]] = {}
    for r in rows.values():
        for t, s in r["s"].items():
            if s == "-":
                continue
            c = cells.setdefault((r["dex"], t), {"A": 0, "B": 0, "P": 0, "U": 0})
            c[s] += 1
    table = []
    for (dex, t), c in sorted(cells.items()):
        resolved = c["A"] + c["B"]
        table.append({"dex": dex, "day": t // 24, "active": c["A"], "below": c["B"], "pending": c["P"],
                      "unresolved": c["U"], "rate": wilson(c["A"], resolved),
                      "shown": resolved >= config.MIN_CELL_N})
    return table


def graduation_split(rows: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for dex in sorted({r["dex"] for r in rows.values()}):
        if dex == "meteora-dbc":  # graduation is not an outcome there (PROGRESS 2026-12-03)
            continue
        for g in (1, 0):
            sub = [r["s"][168] for r in rows.values() if r["dex"] == dex and r["grad24"] == g and r["s"][168] in "AB"]
            out.append({"dex": dex, "graduated_by_24h": bool(g), "day": 7, "rate": wilson(sub.count("A"), len(sub)),
                        "shown": len(sub) >= config.MIN_CELL_N})
    return out


def bias_runs(db: sqlite3.Connection, rows: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Each late-discovery re-query: full captured cohort vs what a late study still finds (day 7, v2)."""
    try:
        runs = [r[0] for r in db.execute("select distinct run_at from bias_requery order by run_at")]
    except sqlite3.OperationalError:
        return []
    out = []
    for run in runs:
        dex, lo, hi = db.execute("select dex, min(pool_created_at), max(pool_created_at) from bias_requery "
                                 "where run_at=? group by dex", (run,)).fetchone()
        lo_h, hi_h = lo[:13] + ":59:59", hi[:13]  # inner full hours only, so window edges do not distort
        refound = {p for (p,) in db.execute("select pool from bias_requery where run_at=? and pool_created_at > ? "
                                             "and pool_created_at < ?", (run, lo_h, hi_h))}
        cohort = [r for r in rows.values() if r["dex"] == dex and lo_h < r["created"] < hi_h]
        full = [r["s"][168] for r in cohort if r["s"][168] in "AB"]
        late = [r["s"][168] for r in cohort if r["pool"] in refound and r["s"][168] in "AB"]
        out.append({"run_at": run, "dex": dex, "born_from": lo_h, "born_to": hi_h, "captured": len(cohort),
                    "still_listed": len(refound), "full": wilson(full.count("A"), len(full)),
                    "late": wilson(late.count("A"), len(late))})
    return out


def build(db: sqlite3.Connection, out_dir: Path = WEB / "data") -> dict[str, Any]:
    rows = token_rows(db)
    summary = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "thresholds_version": config.THRESHOLDS_VERSION,
        "thresholds": {"min_volume_usd": MIN_VOL, "min_price_fraction": config.ALIVE_MIN_PRICE_FRACTION,
                       "day1_excludes_launch_hour": config.DAY1_EXCLUDES_LAUNCH_HOUR,
                       "min_cell_n": config.MIN_CELL_N},
        "tokens": len(rows),
        "launch_range": [min(r["created"] for r in rows.values()), max(r["created"] for r in rows.values())],
        "survival": survival_table(rows),
        "graduation": graduation_split(rows),
        "bias": bias_runs(db, rows),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    shards: dict[str, dict[str, list[Any]]] = {}
    for r in rows.values():
        key = r["mint"] or r["pool"]
        shards.setdefault(str(shard_of(key)), {})[key] = [r["dex"], r["created"], r["pool"], r["grad24"],
                                                r["s"][24], r["s"][168], r["s"][336]]
    lk = out_dir / "lookup"
    lk.mkdir(exist_ok=True)
    for old in lk.glob("*.json"):
        old.unlink()
    for prefix, data in shards.items():
        (lk / f"{prefix}.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    return summary
