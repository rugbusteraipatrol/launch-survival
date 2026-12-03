# Related work (Colosseum Crypto World's Fair directory, read 2026-12-02)

Source: the hackathon's public project export (2,973 projects, 2,504 on Solana). Only projects that publish numbers
about how new Solana launches end. Quoted claims are theirs, not checked by us.

| Project | What they measure | Their headline number | Link |
|---|---|---|---|
| SCOPE | Records every pump.fun launch, labels how it ended under published rules | 106,000 launches since 9 Oct | github.com/nhsjdiwlcnsv/scope-ledger |
| memescope | Samples launches hourly, publishes insider share of profit daily | — | github.com/AIpiggyyy/memescope |
| TrenchTruth | Creator funders, bundles, what a buyer 3 s / 30 s in got | "82% dead within 5 minutes" (15,000+ launches) | github.com/Sadovsky33/trenchtruth |
| synt | Audit score in the first minutes | 9.5% vs 49.7% later collapsed, n = 12,783 | github.com/munf/synt-v10 |
| Opal | Coordinated launches, backtest on ~20k graduations | 93% vs 63% collapsed within 24 h | github.com/edmondtam1/dax |
| ClusterPulse | Score 15 s after creation, "trap" outcome | 29.5% of red vs 1.9% base (57k launches) | github.com/Pahan4ek/cluster |
| Flagkan | Risk light, every call graded 6 h later in public | — | github.com/ilGentEAcutoO/flagkan |
| Solana Market Forensics | CoinGecko/GeckoTerminal momentum signals on SOL, JUP, RAY, JTO, PYTH | — | github.com/AungKyawWin20/Solana_Market_Forensics |

## How Launch Survival differs

- Population, not sample: every launch on six launchpads captured while ≤ 9 days old (CoinGecko megafilter).
- Survival on day 1 / 7 / 14 with a published definition, unresolved cases shown as a range, Wilson intervals.
- The late-discovery bias test: the same birth windows re-queried after the 7-day cliff.
- Graduation frozen at 24 h vs later activity.

Their numbers answer "which launches are risky". Ours answers "how many launches are still alive, and how wrong is the
count if you start late". Different windows (minutes / 24 h vs days 1–14), so the numbers are not compared head to head.
