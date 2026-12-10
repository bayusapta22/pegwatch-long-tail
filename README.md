# PegWatch — Tokenized-Stock Premium Sentinel for Solana

> **Long Tail: a CoinGecko API Hackathon on Solana (Superteam Earn) — AI Agents track**
> Build window 1–15 Dec 2026 · Submissions close **15 Dec 2026, 23:59 UTC** (16 Dec, 06:59 WIB) · Results 22 Dec 2026

PegWatch is an autonomous agent that watches **tokenized stocks on Solana** and measures, every scan, how far each tokenized version trades from its CoinGecko RWA reference price — then grades the dislocation, logs every decision with its evidence, and keeps an honest paper ledger of the windows it finds.

![Worst premium per asset](screenshots/premium_chart.png)

![CLI scan](screenshots/cli_scan.png)

![Cross-issuer spread](screenshots/spread_chart.png)

## The problem

Tokenized stocks (xStocks, Ondo, bStocks, Coinbase, Robinhood) trade on Solana around the clock, while the underlying stocks only trade during market hours. The onchain price can drift from the reference price — a premium when buyers overpay, a discount when sellers panic — and the gap is where risk (and opportunity) lives. No one was watching that gap continuously, per asset, per issuer, with receipts.

## What PegWatch does

Every scan, the agent:

1. Fetches the **aggregated RWA reference price** for 10 assets (Apple, Tesla, Nvidia, Microsoft, Amazon, Alphabet, Meta, Circle, MicroStrategy, SpaceX) — `GET /rwas/markets`.
2. Fetches **per-issuer tokenized prices** — `GET /coins/markets?category=tokenized-stock`.
3. Computes **premium** = (issuer price − reference price) / reference price, per issuer, plus the **cross-issuer spread** (cheapest vs priciest issuer of the same stock).
4. Resolves each xStocks token's **Solana mint** (`GET /coins/{id}`, `detail_platforms.solana`) and, with an API key, fetches **Solana onchain depth** (liquidity, FDV, top pools).
5. **Grades** the dislocation with transparent deterministic rules — no invented numbers:
   - `|premium| < 0.25%` → NORMAL
   - `0.25–0.75%` → WATCH
   - `0.75–2%` → ALERT (PREMIUM / DISCOUNT)
   - `> 2%` → PEG BREAK
   - 24h volume < $50k caps the grade at WATCH (`thin_liquidity` flag).
6. Appends every decision to an **append-only decision log** (`data/decisions.jsonl`) with timestamps, prices, and the exact endpoints used as evidence.
7. Maintains a **paper ledger** (`data/paper_ledger.json`): a window opens on ALERT/PEG_BREAK and closes only when a later scan sees the premium revert below 0.25%. **Paper only — no real trades, no real money.** A single scan can open windows; it never claims a closed profit.
8. Writes a **briefing** (`data/briefing.md`) and a **dashboard** (`data/dashboard.html`).

Wallet mode (read-only): `python3 -m pegwatch wallet --address <solana-address>` reads SOL + SPL balances from the public Solana JSON-RPC and values any watchlist (xStocks) holdings at the RWA reference price. It never signs or sends a transaction.

### Live result (10 Dec 2026, 23:49 WIB)

10 assets scanned, 0 unavailable. **2 WATCH: Microsoft xStocks +0.26%, Meta xStocks +0.36%** (both premium, thin-guard not triggered). Everything else NORMAL (AAPLx +0.11%, TSLAx +0.02%, NVDAx +0.18%). Paper ledger: 0 open, 0 closed, $0.00 — correct, because no ALERT fired yet; the agent does not invent windows. See [`data/sample_scan_2026-12-10.json`](data/sample_scan_2026-12-10.json).

## Quick start

Requires Python 3.10+. No pip dependencies (standard library only).

```bash
git clone https://github.com/bayusapta22/pegwatch-long-tail.git
cd pegwatch-long-tail
cp .env.example .env   # optional: add COINGECKO_API_KEY for onchain depth
python3 -m pegwatch scan
```

Then open `data/dashboard.html` in a browser, or read `data/briefing.md`.

```bash
# Watch mode: scan every 15 minutes, 8 times
python3 -m pegwatch scan --count 8 --interval 900

# Regenerate briefing + dashboard from the latest scan
python3 -m pegwatch briefing

# Value a Solana wallet's xStocks holdings (read-only)
python3 -m pegwatch wallet --address BXToUwLJxmfQzgyYRBC8N8ezZjJ1auHgvcybAQfABUC1

# Tests (no network)
python3 -m unittest discover -s tests -v
```

## How CoinGecko API is used

| Need | Endpoint | Key needed? |
|---|---|---|
| RWA reference price (aggregated) | `GET /rwas/markets` | No — verified keyless |
| Per-issuer tokenized prices | `GET /coins/markets?category=tokenized-stock` | No — verified keyless |
| Solana mint per issuer | `GET /coins/{id}` (`detail_platforms.solana`) | No — verified keyless |
| Solana onchain token data (liquidity, FDV, top pools) | `GET /onchain/networks/solana/tokens/{mint}` | **Yes** — 401 without a key; agent marks it unavailable instead of failing |
| Token info (GT Score, mint/freeze authority) | `GET /onchain/networks/solana/tokens/{mint}/info` | **Yes** |
| Simple prices | `GET /simple/price` | No |

Base URL: `https://api.coingecko.com/api/v3` (keyless) or `https://pro-api.coingecko.com/api/v3` with `x-cg-pro-api-key` when `COINGECKO_API_KEY` is set (e.g. the free hackathon Analyst key). The key lives in `.env` only and is **never committed** — see `.gitignore`. Data shown in the dashboard and briefing is attributed to CoinGecko API.

## How Solana is used

- **Onchain data is the product's core:** every premium is measured against a tokenized stock that lives on Solana; each xStocks mint is verified on Solana (`XsbEhLAtcf6HdfpFZ5xEMdqW8nfAvcsP5bdudRLJzJp` for AAPLx, `XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB` for TSLAx, `Xsc9qvGR1efVDFGLrVsmkzv3qi45LTBjeUKSPmx9qEh` for NVDAx, and more resolved live).
- **Solana JSON-RPC** (`https://api.mainnet-beta.solana.com`, public, no key): wallet mode reads SOL balances and SPL token accounts (`getTokenAccountsByOwner`) to value a wallet's xStocks holdings.
- With an Analyst key, the agent also reads **Solana DEX pool data** via CoinGecko's onchain endpoints (liquidity, FDV, top pools).
- No transactions are signed or sent. No funds move. The paper ledger is explicitly paper.

## Project layout

```
pegwatch/            # agent package (stdlib only)
  config.py          # watchlist, thresholds, endpoints
  coingecko.py       # CoinGecko client (keyless + keyed, retries, 401 handling)
  solana.py          # Solana JSON-RPC client (read-only)
  agent.py           # scan / grading / decision log / paper ledger
  report.py          # briefing + dashboard rendering
  cli.py             # scan / watch / briefing / wallet commands
tests/test_agent.py  # 13 unit tests (premium math, grading, ledger) — no network
data/                # generated: scans, decisions.jsonl, paper_ledger.json,
                     # briefing.md, dashboard.html + sample_scan_2026-12-10.json
screenshots/          # premium_chart.png, spread_chart.png, cli_scan.png
PLAN.md              # hackathon rules, concept, build status, submission checklist
```

## Built during the hackathon

PegWatch was built 10–11 Dec 2026, inside the 1–15 Dec build window, for the Long Tail hackathon. It is a new project, not a reskin of the Builder Kit recipes (the kit's `market-agent` recipe links news to wallet holdings; PegWatch measures RWA premiums — a different problem, different endpoints, different outputs).

## Attribution

Data by CoinGecko API. Grades, scores, and paper-ledger entries are PegWatch's own computations, not CoinGecko fields. This project is not investment advice; premiums are measurements, not trading recommendations.

## Push to GitHub

```bash
cd pegwatch-long-tail
git init
git add .
git commit -m "PegWatch: tokenized-stock premium sentinel for Solana (Long Tail AI Agents)"
git branch -M main
git remote add origin https://github.com/bayusapta22/pegwatch-long-tail.git
git push -u origin main
```

Verify no key was committed: `git log --all -p | grep -i "COINGECKO_API_KEY=" ` should return nothing (and `.env` is gitignored).
