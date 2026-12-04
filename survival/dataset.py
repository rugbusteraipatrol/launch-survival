"""Frozen dataset: export the study tables to CSV.gz with a SHA-256 manifest, and load them back.

`python -m survival export` writes dist/dataset/. `python -m survival demo` loads that folder into a fresh
SQLite file and rebuilds every dashboard number without an API key.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from survival import config

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "dist" / "dataset"
TABLES = ("pools", "snapshots", "price_status", "bias_requery", "capture_runs")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def export(db: sqlite3.Connection, out: Path = DATASET) -> dict[str, object]:
    out.mkdir(parents=True, exist_ok=True)
    files: dict[str, dict[str, object]] = {}
    for table in TABLES:
        cur = db.execute(f"select * from {table}")  # noqa: S608 - fixed table names
        cols = [d[0] for d in cur.description]
        schema = db.execute("select sql from sqlite_master where type='table' and name=?", (table,)).fetchone()[0]
        path = out / f"{table}.csv.gz"
        n = 0
        # mtime=0 so the same rows always give the same bytes (and the same hash)
        with gzip.GzipFile(path, "wb", mtime=0) as gz, io.TextIOWrapper(gz, encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(cols)
            for row in cur:
                w.writerow(row)
                n += 1
        files[table] = {"file": path.name, "rows": n, "sha256": sha256(path), "schema": schema}
    manifest: dict[str, object] = {"exported_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "thresholds_version": config.THRESHOLDS_VERSION, "tables": files}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


def load(src: Path = DATASET, db_path: Path = ROOT / "dist" / "demo.sqlite3") -> sqlite3.Connection:
    manifest = json.loads((src / "manifest.json").read_text(encoding="utf-8"))
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    db = sqlite3.connect(db_path)
    for table, meta in manifest["tables"].items():
        path = src / meta["file"]
        if sha256(path) != meta["sha256"]:
            raise SystemExit(f"{path.name}: SHA-256 does not match manifest.json")
        db.execute(meta["schema"])
        with gzip.open(path, "rt", encoding="utf-8", newline="") as f:
            r = csv.reader(f)
            cols = next(r)
            marks = ",".join("?" * len(cols))
            db.executemany(f"insert into {table} values ({marks})",  # noqa: S608 - names from our manifest
                           ([None if v == "" else v for v in row] for row in r))
        db.commit()
    return db
