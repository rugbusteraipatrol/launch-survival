"""Anchor the frozen dataset on Solana with a Memo, and verify a download against that Memo.

The memo holds one SHA-256 over the per-table hashes in dist/dataset/manifest.json, so anyone can check that the
files they downloaded are the ones that existed at a given slot.

    python -m survival verify --tx <signature> [--cluster devnet]     # no key, no wallet: plain JSON-RPC
    python -m survival anchor --cluster devnet                        # writes the memo (needs `pip install solders`)

Verification needs only httpx. Writing needs a keypair file and the optional `solders` package.
"""

from __future__ import annotations

import base64
import hashlib
import json
import time
from pathlib import Path
from typing import Any

import httpx

from survival.dataset import DATASET, sha256

MEMO_PROGRAM = "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr"
PREFIX = "launch-survival dataset"
RPC = {
    "devnet": "https://api.devnet.solana.com",
    "mainnet": "https://api.mainnet-beta.solana.com",
}


def digest(manifest: dict[str, Any]) -> str:
    """SHA-256 over the sorted table -> file hash map. Same files, same digest, whatever the export time."""
    hashes = {t: meta["sha256"] for t, meta in manifest["tables"].items()}
    return hashlib.sha256(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def memo_text(manifest: dict[str, Any]) -> str:
    return f"{PREFIX} {manifest['thresholds_version']} sha256:{digest(manifest)}"


def read_manifest(src: Path = DATASET, check_files: bool = True) -> dict[str, Any]:
    manifest: dict[str, Any] = json.loads((src / "manifest.json").read_text(encoding="utf-8"))
    if check_files:
        for meta in manifest["tables"].values():
            if sha256(src / meta["file"]) != meta["sha256"]:
                raise SystemExit(f"{meta['file']}: SHA-256 does not match manifest.json")
    return manifest


def rpc(cluster: str, method: str, params: list[Any]) -> Any:
    r = httpx.post(RPC[cluster], json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout=30)
    r.raise_for_status()
    body = r.json()
    if "error" in body:
        raise SystemExit(f"{method}: {body['error']}")
    return body["result"]


def memos_in(tx: dict[str, Any]) -> list[str]:
    """Memo strings from a jsonParsed transaction (top-level instructions)."""
    out = []
    for ix in tx["transaction"]["message"]["instructions"]:
        if ix.get("programId") == MEMO_PROGRAM and isinstance(ix.get("parsed"), str):
            out.append(ix["parsed"])
    return out


def verify(signature: str, cluster: str = "devnet", src: Path = DATASET) -> dict[str, Any]:
    manifest = read_manifest(src)
    expected = memo_text(manifest)
    tx = rpc(cluster, "getTransaction",
             [signature, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 0, "commitment": "confirmed"}])
    if tx is None:
        raise SystemExit(f"transaction {signature} not found on {cluster}")
    memos = memos_in(tx)
    return {"ok": expected in memos, "expected": expected, "found": memos, "slot": tx["slot"],
            "block_time": tx.get("blockTime"), "signer": tx["transaction"]["message"]["accountKeys"][0]["pubkey"]}


def anchor(keypair_path: Path, cluster: str = "devnet", src: Path = DATASET, airdrop: bool = False) -> str:
    """Send one Memo transaction with the dataset digest. Returns the signature."""
    try:
        from solders.hash import Hash
        from solders.instruction import Instruction
        from solders.keypair import Keypair
        from solders.message import Message
        from solders.pubkey import Pubkey
        from solders.transaction import Transaction
    except ImportError as e:  # pragma: no cover - optional dependency
        raise SystemExit("anchor needs the optional package: pip install solders") from e

    text = memo_text(read_manifest(src))
    kp = Keypair.from_bytes(bytes(json.loads(keypair_path.read_text(encoding="utf-8"))))
    me = str(kp.pubkey())
    if airdrop and cluster == "devnet" and rpc(cluster, "getBalance", [me])["value"] < 1_000_000:
        rpc(cluster, "requestAirdrop", [me, 100_000_000])
        for _ in range(30):
            time.sleep(2)
            if rpc(cluster, "getBalance", [me])["value"] >= 1_000_000:
                break
    ix = Instruction(Pubkey.from_string(MEMO_PROGRAM), text.encode(), [])
    latest = rpc(cluster, "getLatestBlockhash", [{"commitment": "confirmed"}])
    blockhash = Hash.from_string(latest["value"]["blockhash"])
    tx = Transaction([kp], Message([ix], kp.pubkey()), blockhash)
    raw = base64.b64encode(bytes(tx)).decode()
    sig: str = rpc(cluster, "sendTransaction", [raw, {"encoding": "base64", "preflightCommitment": "confirmed"}])
    return sig
