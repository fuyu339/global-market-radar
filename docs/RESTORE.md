# Restore and operations runbook (global-market-radar)

## What lives where
- Repository (public): code, configuration, frozen research files, summaries under `results/`.
- GitHub Actions cache (NOT permanent; entries unused for 7 days are deleted): downloaded raw files (`cache/duka`),
  the SQLite database and ETF raw responses (`cache/data`). Raw market data is never committed (licensing).
- Nothing in the cache is irreplaceable: it can be rebuilt from the sources with the workflows below.

## Rebuild from nothing (about 3-6 hours, mostly Dukascopy rate limiting)
1. `duka-fetch` (repeat until `results/probe/duka_v3.md` shows all years; EURGBP 2013 may stay missing).
2. `duka-clean` (builds the cleaned FX/gold daily series from the cached files + hourly files for 2026).
3. `etf-fetch` is optional (Eastmoney is rate-limited from GitHub); `build-dataset` falls back to Tencent + Sina.
4. `build-dataset` -> `results/dataset/manifest.json` holds SHA256 hashes per instrument for comparison.
5. `backtest` (mode sealed) reproduces the development results; mode `oos` refuses unless `config/frozen_rules.yaml` exists.

## Safety rules
- Never put tokens or passwords in files, commits or issues. Delete any token after use.
- Do not change files listed under `code_sha256` in `config/frozen_*.yaml`; that invalidates the one-shot tests.
- The post-2026-07-31 holdout and the six reserved assets must stay untouched until the next registered test.

## Tests
- `tests` workflow runs `pytest` (look-ahead, state machine, execution rules, sealed run, OOS refusal).

## Not implemented
- Daily scheduled report, live opportunity lifecycle, Attention score, A/B lists, TOP10, web publishing.
