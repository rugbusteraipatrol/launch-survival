"""CLI: python -m survival capture --from-hours 24 --to-hours 216"""

from __future__ import annotations

import argparse
import time

from survival import config
from survival.capture import capture_window
from survival.client import CoinGeckoClient
from survival.env import load_env
from survival.store import connect


def cmd_capture(args: argparse.Namespace) -> None:
    load_env()
    db = connect()
    dexes = args.dexes.split(",") if args.dexes else list(config.COHORT_DEXES)
    with CoinGeckoClient() as cg:
        if not cg.pro:
            raise SystemExit("capture needs COINGECKO_API_KEY in .env (megafilter is Analyst+)")
        for dex in dexes:
            # young -> old with created_at desc: pools only drift into the next (older) window,
            # so drift during paging gives duplicates (ignored), never gaps.
            for h in range(args.from_hours, args.to_hours, args.step):
                t = time.time()
                n = capture_window(cg, db, dex, h, h + args.step)
                print(f"{dex} {h}-{h + args.step}h: {n} pools in {time.time() - t:.0f}s (calls {cg.calls})", flush=True)
    total = db.execute("select count(*) from pools").fetchone()[0]
    print("pools stored:", total, flush=True)


def cmd_hourly(args: argparse.Namespace) -> None:
    """Hourly job: capture pools that just turned 24 h old, then snapshot pools at 24/168/336 h."""
    from datetime import UTC, datetime

    from survival.snapshot import take_snapshots

    load_env()
    db = connect()
    with CoinGeckoClient() as cg:
        if not cg.pro:
            raise SystemExit("hourly needs COINGECKO_API_KEY in .env")
        for dex in config.COHORT_DEXES:
            capture_window(cg, db, dex, 23, 25)  # overlapping 2 h window; duplicates are ignored
        done = take_snapshots(cg, db)
        print(datetime.now(UTC).isoformat(timespec="seconds"), "snapshots", done, "calls", cg.calls, flush=True)
        from survival import pricecheck

        for target in (24, 168, 336):
            counts = pricecheck.run(cg, db, target)  # new screen passers only; samples are one-off runs
            print(f"  price test day {target // 24}: {counts} calls {cg.calls}", flush=True)
    from survival import report

    report.build(db)  # refresh web/data for the dashboard


def cmd_report(args: argparse.Namespace) -> None:
    from survival import report

    s = report.build(connect())
    print("tokens", s["tokens"], "| survival cells", len(s["survival"]), "| bias runs", len(s["bias"]))


def cmd_export(args: argparse.Namespace) -> None:
    from survival import dataset

    m = dataset.export(connect())
    for t, meta in m["tables"].items():  # type: ignore[attr-defined]
        print(f"{t:14} {meta['rows']:>9,} rows  sha256 {meta['sha256']}")


def cmd_demo(args: argparse.Namespace) -> None:
    """Rebuild every dashboard number from the frozen dataset, no API key needed."""
    from pathlib import Path

    from survival import dataset, report

    db = dataset.load(Path(args.dataset))
    s = report.build(db)
    print(f"tokens {s['tokens']:,} launched {s['launch_range'][0]} -> {s['launch_range'][1]}")
    for c in s["survival"]:
        if c["shown"]:
            r = c["rate"]
            print(f"  {c['dex']:18} day {c['day']:>2}: {r['k']:>5,}/{r['n']:>6,} = {100 * r['p']:.2f}% "
                  f"[{100 * r['lo']:.2f}-{100 * r['hi']:.2f}]")
    for b in s["bias"]:
        f, late = b["full"], b["late"]
        print(f"  bias {b['born_from'][:13]}..{b['born_to'][:13]}: every token {f['k']}/{f['n']}, "
              f"late study {late['k']}/{late['n']} (still listed {b['still_listed']:,} of {b['captured']:,})")
    print("dashboard data written to web/data; view it with: python -m http.server 8000 --directory web")


def cmd_verify(args: argparse.Namespace) -> None:
    from pathlib import Path

    from survival import anchor

    r = anchor.verify(args.tx, args.cluster, Path(args.dataset))
    when = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(r["block_time"])) if r["block_time"] else "?"
    print(f"{args.cluster} slot {r['slot']} ({when}), signed by {r['signer']}")
    print("expected:", r["expected"])
    print("on chain:", r["found"] or "no memo")
    print("MATCH: this dataset is the one anchored in that transaction" if r["ok"] else "NO MATCH")
    if not r["ok"]:
        raise SystemExit(1)


def cmd_anchor(args: argparse.Namespace) -> None:
    from pathlib import Path

    from survival import anchor

    if args.cluster == "mainnet" and not args.keypair:
        raise SystemExit("mainnet needs an explicit --keypair (a dedicated wallet, funded by its owner)")
    keypair = Path(args.keypair or "keys/devnet.json")
    sig = anchor.anchor(keypair, args.cluster, Path(args.dataset), airdrop=args.cluster == "devnet")
    print("memo sent:", sig)
    print(f"check it: python -m survival verify --cluster {args.cluster} --tx {sig}")


def main() -> None:
    p = argparse.ArgumentParser(prog="survival")
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture", help="store launch cohorts from megafilter")
    c.add_argument("--from-hours", type=int, default=24)
    c.add_argument("--to-hours", type=int, default=48)
    c.add_argument("--step", type=int, default=1)
    c.add_argument("--dexes", default="")
    c.set_defaults(func=cmd_capture)
    h = sub.add_parser("hourly", help="capture newest cohort hour + age snapshots")
    h.set_defaults(func=cmd_hourly)
    r = sub.add_parser("report", help="build web/data (summary.json + lookup shards) from the database")
    r.set_defaults(func=cmd_report)
    e = sub.add_parser("export", help="write the frozen dataset (CSV.gz + SHA-256 manifest) to dist/dataset")
    e.set_defaults(func=cmd_export)
    d = sub.add_parser("demo", help="rebuild the dashboard from the frozen dataset (no API key)")
    d.add_argument("--dataset", default="dist/dataset")
    d.set_defaults(func=cmd_demo)
    v = sub.add_parser("verify", help="check the local dataset against a Solana Memo transaction (no key needed)")
    v.add_argument("--tx", required=True)
    v.add_argument("--cluster", choices=("devnet", "mainnet"), default="devnet")
    v.add_argument("--dataset", default="dist/dataset")
    v.set_defaults(func=cmd_verify)
    a = sub.add_parser("anchor", help="write the dataset digest to Solana as a Memo (needs solders + a keypair)")
    a.add_argument("--cluster", choices=("devnet", "mainnet"), default="devnet")
    a.add_argument("--keypair", default="")
    a.add_argument("--dataset", default="dist/dataset")
    a.set_defaults(func=cmd_anchor)
    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
