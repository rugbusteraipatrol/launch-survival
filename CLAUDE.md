# CLAUDE.md — Launch Survival

Read `SPEC.md` first. It is the source of truth.

- Hackathon: Long Tail (Superteam × CoinGecko API, Solana), Analytics track. Submit by 15 Dec (aim ~20:00 Belgrade).
- Owner: Fedja. He records the video and submits. Talk to him in short Serbian.
- Only new work from 1 Dec. Anything from RugBuster is prior work, called over HTTP, never copied, and listed in `docs/PRIOR_WORK.md`.

Invariants:
1. No secrets in code, logs, tests or commits. `.env` only; keep `.env.example` current.
2. CI and tests never hit live APIs; use recorded fixtures in `tests/fixtures/`.
3. Thresholds live in `survival/config.py`; any change after the first published run gets a versioned note.
4. Missing data is its own bucket. Never count it as alive or dead.
5. Every number on the dashboard comes from the pipeline. No hand-typed figures.

Stop and ask the owner before: spending SOL or using mainnet, creating a public repo or deploying under a new name,
changing a threshold after publishing, anything that needs his key or wallet.

Commands: `make test`, `python -m survival demo`, `python -m survival backfill --days 30`.
