from __future__ import annotations

from survival import anchor


def _manifest(h1: str = "aa", h2: str = "bb") -> dict[str, object]:
    return {"exported_at": "2026-12-06T00:00:00+00:00", "thresholds_version": "v2",
            "tables": {"pools": {"file": "pools.csv.gz", "sha256": h1},
                       "snapshots": {"file": "s.csv.gz", "sha256": h2}}}


def test_digest_ignores_export_time_and_order() -> None:
    a = _manifest()
    b = _manifest()
    b["exported_at"] = "2027-01-01T00:00:00+00:00"
    b["tables"] = dict(reversed(list(b["tables"].items())))  # type: ignore[attr-defined]
    assert anchor.digest(a) == anchor.digest(b)  # type: ignore[arg-type]
    assert anchor.digest(a) != anchor.digest(_manifest(h2="bc"))  # type: ignore[arg-type]


def test_memo_text_fits_one_memo() -> None:
    text = anchor.memo_text(_manifest())  # type: ignore[arg-type]
    assert text.startswith("launch-survival dataset v2 sha256:")
    assert len(text.encode()) < 566


def test_memos_in_reads_parsed_memo_only() -> None:
    tx = {"transaction": {"message": {"instructions": [
        {"programId": "11111111111111111111111111111111", "parsed": {"type": "transfer"}},
        {"programId": anchor.MEMO_PROGRAM, "parsed": "launch-survival dataset v2 sha256:00"},
    ]}}}
    assert anchor.memos_in(tx) == ["launch-survival dataset v2 sha256:00"]
