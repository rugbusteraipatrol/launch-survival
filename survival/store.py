"""SQLite storage for cohorts and pool snapshots."""

from __future__ import annotations

import sqlite3
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "survival.sqlite3"

SCHEMA = """
create table if not exists pools (
    pool text primary key,
    dex text not null,
    base_token text,
    name text,
    pool_created_at text not null,
    first_seen_at text not null,
    first_seen_age_hours real not null,
    reserve_usd_at_capture real,
    fdv_usd_at_capture real
);
create index if not exists pools_created on pools(pool_created_at);
create index if not exists pools_dex on pools(dex);
create table if not exists capture_runs (
    run_at text not null,
    dex text not null,
    hour_min integer not null,
    hour_max integer not null,
    rows integer not null,
    hit_page_cap integer not null
);
"""


def connect(path: Path = DEFAULT_DB) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=120)
    db.execute("pragma journal_mode=wal")
    db.executescript(SCHEMA)
    return db
