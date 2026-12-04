from __future__ import annotations

import sqlite3
from pathlib import Path

from survival import dataset, report
from survival.pricecheck import SCHEMA as PRICE_SCHEMA
from survival.snapshot import SCHEMA as SNAP_SCHEMA
from survival.store import SCHEMA as STORE_SCHEMA


def test_day_status_codes() -> None:
    assert report.day_status(None, None, None, None, 24) == "-"
    assert report.day_status(0, None, None, None, 24) == "B"
    assert report.day_status(1, None, None, None, 24) == "P"
    assert report.day_status(1, "unresolved", None, None, 24) == "U"
    assert report.day_status(1, "below", 5000, 0, 24) == "B"
    assert report.day_status(1, "active", 5000, 100, 24) == "A"
    # day 1 without the launch hour: all volume in the launch hour -> not active
    assert report.day_status(1, "active", 5000, 4500, 24) == "B"
    # the launch hour is not part of day 7
    assert report.day_status(1, "active", 5000, 4500, 168) == "A"


def test_shard_is_stable_and_case_sensitive() -> None:
    # same value as shardOf() in web/index.html (checked in the browser on 2026-12-04)
    assert report.shard_of("8HuD7UYiWx3Fkpow9pEUerhtypyAar23TWQE1gENpump") == 664
    assert report.shard_of("ab") != report.shard_of("AB")


def _db(path: Path) -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.executescript(STORE_SCHEMA + SNAP_SCHEMA + PRICE_SCHEMA)
    db.execute("create table bias_requery (run_at text not null, dex text not null, pool text not null, "
               "pool_created_at text, primary key (run_at, pool))")
    db.executemany("insert into pools values (?,?,?,?,?,?,?,?,?)", [
        ("P1", "pump-fun", "M1", "x", "2026-12-01T10:30:00Z", "2026-12-02T10:31:00Z", 24, 1, 1),
        ("P2", "pump-fun", "M2", "y", "2026-12-01T11:30:00Z", "2026-12-02T11:31:00Z", 24, 1, 1)])
    db.execute("insert into snapshots (pool, target_age_h, taken_at, age_h, volume_h24, grad_completed) "
               "values ('P1',24,'2026-12-02T10:31:00Z',24,5000,0), ('P2',24,'2026-12-02T11:31:00Z',24,10,0)")
    db.execute("insert into price_status values ('P1',24,'pass','active',5000,200,1.0,0.5,'2026-12-02T12:00:00Z')")
    db.commit()
    return db


def test_export_load_roundtrip_gives_same_numbers(tmp_path: Path) -> None:
    db = _db(tmp_path / "a.sqlite3")
    before = report.build(db, tmp_path / "web1")
    dataset.export(db, tmp_path / "ds")
    again = report.build(dataset.load(tmp_path / "ds", tmp_path / "b.sqlite3"), tmp_path / "web2")
    assert before["survival"] == again["survival"]
    cell = next(c for c in before["survival"] if c["day"] == 1)
    assert (cell["active"], cell["below"]) == (1, 1)
