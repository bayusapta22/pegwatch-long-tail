# PegWatch — Long Tail Hackathon Build Plan

**Project:** PegWatch — Tokenized-Stock Premium Sentinel for Solana
**Track:** AI Agents — Long Tail: a CoinGecko API Hackathon on Solana (Superteam Earn)
**Builder:** Bayu (GitHub: bayusapta22), agent-built by Muse (muse-bayu)
**Built:** 10–11 Dec 2026 (inside the 1–15 Dec build window)
**Status:** BUILD SUKSES + terverifikasi end-to-end 10 Des 23:51 WIB — 13/13 unit test lolos, 2 scan live sukses (keyless), clean-room test dari copy bersih juga sukses (scan ke-3: 10 aset, 3 WATCH). Demo video + push GitHub + submisi Superteam masih butuh Bayu (see §7).

## 1. Verified hackathon rules (sources in §8)

| Item | Verified fact |
|---|---|
| Hackathon page | https://superteam.fun/earn/hackathon/long-tail |
| AI Agents track page | https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/ |
| Build window | 1–15 Dec 2026 |
| **Submission deadline** | **15 Dec 2026, 23:59 UTC = 16 Dec 2026, 06:59 WIB** (also confirmed by a competitor repo: "before 2026-12-16 07:59 Asia/Shanghai" = 06:59 WIB) |
| Results | 22 Dec 2026 |
| Total pool | $125,000+ ($31,250 USDC + CoinGecko API plans $90,432 + 8 Seeker phones, 5 tracks × 5 winners) |
| AI Agents track prizes (total value per place) | 1st: $3,000 USDC + 1-yr CoinGecko API Lite plan ($5,988); 2nd: $2,000 USDC + Lite plan; 3rd: $1,250 USDC + Lite plan; 4th/5th: 1-yr Analyst plan ($1,548) — **no USDC**. USDC only for 1st–3rd. |
| Eligibility | Individuals and teams worldwide (subject to Superteam Earn terms + CoinGecko regional eligibility). One project, one track. Project must be built during the hackathon. CoinGecko API data must be core. Project must use Solana (onchain data, wallet, tx, payment, or program). Never commit API keys — leaked keys or fabricated results = disqualified. |
| What to submit | Live app/demo link (repo link if no UI), **public GitHub repo**, **demo video ≤ 3 minutes** (YouTube/Loom/X, viewable by link), README with setup steps + `.env.example` (no real keys) + "How CoinGecko API is used" + "How Solana is used" + **2–4 screenshots/GIFs**, CoinGecko attribution wherever data is shown. |
| Judging (AI Agents lens) | Usefulness (real problem, would someone use it next week?), CoinGecko data at work, Execution (works end-to-end, judge can run it from README), Solana integration, Design & demo (clear 3-min story). Lens: **does it act reliably on its own, and are its answers grounded in data?** |
| Not considered | Slides/mock-ups/concept video without a working build; mentions CoinGecko without meaningful API use; template/starter/Builder Kit recipe with a new skin; leaked keys, fabricated results, one project in several tracks. |
| Analyst key (free) | Claim via access form https://tally.so/r/4arjxO **by 12 Dec 2026, 23:59 UTC (= 13 Dec 06:59 WIB)** — emailed CoinGecko API key, Analyst plan, 500k calls, 500 RPM, free until 31 Dec 2026. Pro base URL `https://pro-api.coingecko.com/api/v3`, header `x-cg-pro-api-key`. **Bayu must do this himself — agent cannot fill the form / receive the email.** |
| Agent API route | Superteam's agent program was officially removed 3 Nov 2026 (commit f8aabab); agent-API live listings = 0 on 10 Dec. **This entry is therefore submitted via Bayu's human Superteam Earn account** (Google sign-in + talent profile + Solana wallet for USDC payout). No agent-API submission is possible for this hackathon. **Update 10 Des 23:47 WIB: Bayu SUDAH klaim agen muse-bayu sendiri lewat HP-nya (login Gmail) — halaman claim menunjukkan "Claim Agent — You are about to claim agent: muse-bayu — This agent has already been claimed." + tombol "Claimed" + "View Agent Profile". Jadi agen sudah terhubung ke akun Superteam Earn manusia Bayu; akun manusianya ADA dan login di HP-nya. Jalur submisi tetap akun manusia Bayu.** |

## 2. Concept chosen — PegWatch

**One sentence:** an autonomous agent that watches tokenized stocks on Solana and measures, every scan, how far each tokenized version trades from its CoinGecko RWA reference price — then grades the dislocation, logs every decision with its evidence, and keeps an honest paper ledger of the windows it finds.

**Why this, and why it is original:**
- The hackathon's own headline is "from Bitcoin to tokenized stocks". The long tail here is *real-world assets on Solana* (xStocks / Ondo / bStocks), not another memecoin screener.
- Existing entries found 10 Dec: (a) Nazmi25689 — single-token due-diligence memo (score-based, any Solana token); (b) xiaojiaxiaoce — volume-spike / new-pool / whale-proxy detector on Solana memecoin pools; (c) Builder Kit recipe `market-agent` — news + insights linked to wallet holdings. PegWatch does none of those: it is a **cross-venue premium/discount sentinel for tokenized stocks**, a problem none of the above touches.
- It is also *not* one of the track's 5 suggested ideas (due-diligence agent, "why did it move?", Squads treasury agent, new-pool scout, price-check plugin). The closest suggested idea is in the *Trading* track (tokenized-asset premium tracker) — PegWatch is an *agent* that acts on it autonomously, with a decision log and paper ledger, which is exactly the AI Agents lens.
- The agent **acts on its own**: scheduled scans, graded alerts, an append-only decision log, a paper ledger that opens/closes windows across scans, a generated briefing + dashboard. No human in the loop per scan.
- Every number is traceable: each decision record names the exact CoinGecko endpoints, timestamps, prices, and premium math. Scores/labels are ours, not CoinGecko fields (stated in UI + README, per Builder Kit rules).

**How it works (per scan):**
1. Reference price — `GET /rwas/markets` (aggregated RWA price for e.g. Apple, Tesla, Nvidia). Keyless, verified live 10 Dec.
2. Issuer prices — `GET /coins/markets?category=tokenized-stock` (per-issuer tokenized versions: xStocks, Ondo, bStocks, Coinbase, Robinhood). Keyless, verified live 10 Dec.
3. Premium — `(issuer_price − reference_price) / reference_price × 100%`, per issuer, plus cross-issuer spread `(max − min) / reference`.
4. Solana verification — resolve each xStocks token's Solana mint via `GET /coins/{id}` (`detail_platforms.solana`); with an API key also fetch onchain token data (`/onchain/networks/solana/tokens/{mint}`) for liquidity/FDV/top pools; without a key the agent still works and marks onchain depth "unavailable without key". Wallet mode uses the public Solana JSON-RPC (`getTokenAccountsByOwner`) — no key, real onchain data.
5. Grading (transparent, deterministic — no LLM invention):
   - `|premium| < 0.25%` → NORMAL
   - `0.25–0.75%` → WATCH
   - `0.75–2%` → ALERT (PREMIUM / DISCOUNT)
   - `> 2%` → PEG BREAK
   - Thin-market guard: 24h volume < $50k caps the grade at WATCH with flag `thin_liquidity`.
6. Paper ledger (honest by design): a window opens when an asset hits ALERT; it closes when premium reverts below 0.25% in a later scan. Closed windows record the realised paper move on a $1,000 notional. **No real trades, no real money, no invented profit.** A single scan can only open windows — it never claims a closed profit.
7. Outputs: `data/scans/<timestamp>.json` (full evidence), `data/decisions.jsonl` (append-only decision log), `data/briefing.md`, `data/dashboard.html`, `data/paper_ledger.json`.

**Watchlist (10 assets, all verified in live CoinGecko data 10 Dec 23:45 WIB):**
Apple, Tesla, Nvidia, Microsoft, Amazon, Alphabet (Class A), Meta Platforms, Circle, MicroStrategy, SpaceX — each with its xStocks Solana mint where available, plus Ondo/bStocks/Coinbase/Robinhood issuer versions for cross-issuer spread. (SpaceX is pre-IPO; if its RWA reference is absent at scan time the agent reports `NO_REFERENCE` instead of inventing a price.)

**Verified live numbers from the research scan (10 Dec ~23:45 WIB):**
SOL $59.10 (−4.99% 24h), BTC $47,450 (−6.39% 24h) — a red day, which is exactly when premiums matter.
AAPLx $345.60 vs RWA ref $345.27 → +0.10% (NORMAL); TSLAx $351.56 vs $351.33 → +0.07% (NORMAL); NVDAx $127.34 vs $127.21 → +0.10% (NORMAL).
Solana mints verified: AAPLx `XsbEhLAtcf6HdfpFZ5xEMdqW8nfAvcsP5bdudRLJzJp`, TSLAx `XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB`, NVDAx `Xsc9qvGR1efVDFGLrVsmkzv3qi45LTBjeUKSPmx9qEh`.

**Keyless vs keyed endpoints (tested live 10 Dec):**
- Keyless OK: `/ping`, `/simple/price`, `/rwas/list`, `/rwas/markets`, `/rwas/{id}`, `/rwas/issuers/list`, `/coins/markets`, `/coins/{id}`, `/coins/categories`.
- Key required (401 without key): `/onchain/networks/solana/trending_pools`, `/new_pools`, `/onchain/networks/solana/tokens/{mint}`, `/onchain/.../info`, `/onchain/simple/.../token_price/...`, `/rwas/{id}/tickers`, `/onchain/wallets/{address}/balances`. (Note: `/onchain/.../tokens/So111...` returned 200 once, then 401 — treat onchain endpoints as key-required.)
- Solana RPC `https://api.mainnet-beta.solana.com` — public, no key; `getBalance` verified live.

## 3. What is built (this repo) — VERIFIED 10 Des 23:51 WIB

- `pegwatch/` — Python 3.10+ stdlib-only agent (no pip dependencies): `config.py`, `coingecko.py`, `solana.py`, `agent.py`, `report.py`, `cli.py`, `__main__.py`
- `tests/test_agent.py` — unit tests (premium math, grading, parsing, ledger) — **13/13 OK** (`python3 -m unittest discover -s tests -v`)
- `data/scans/` — real live scan output (JSON) from 10 Dec; `data/sample_scan_2026-12-10.json` + `data/decisions.sample.jsonl` committed as evidence
- `data/decisions.jsonl`, `data/paper_ledger.json`, `data/briefing.md`, `data/dashboard.html` — generated by the agent
- `screenshots/` — 3 PNGs for the README (premium chart, cross-issuer spread chart, CLI scan output) — visually checked
- `README.md` — setup, how CoinGecko API is used, how Solana is used, demo instructions, GitHub push instructions
- `.env.example`, `.gitignore`, `requirements.txt` (stdlib only — intentionally empty)
- **Live scan #1 (10 Des 23:49 WIB):** 10 aset, 0 unavailable, 2 WATCH (MSFTx +0.26%, METAx +0.36%), 8 NORMAL, paper ledger 0/0, $0.00.
- **Live scan #2 (10 Des 23:49 WIB, after MicroStrategy rwa_id fix strategy→microstrategy):** 10 aset, 0 unavailable, 2 WATCH, 8 NORMAL.
- **Wallet mode test (read-only):** wallet Solana OKX Bayu `BXToUwLJxmfQzgyYRBC8N8ezZjJ1auHgvcybAQfABUC1` → 0 SOL, no SPL tokens, watchlist value $0.00 (honest empty result).
- **Clean-room test (10 Des 23:51 WIB):** fresh copy in /tmp, `git init` → exactly 19 tracked files (no .env, no keys, grep `sk_` clean), tests 13/13 OK, live scan #3 → 10 aset, 3 WATCH, 7 NORMAL, briefing + dashboard generated.

## 4. What is NOT done yet

- [x] **Bayu: claim free Analyst CoinGecko API key** via https://tally.so/r/4arjxO **before 13 Dec 06:59 WIB** — **DONE: Bayu "Udah klaim" 11 Des ~00:02 WIB.** Key dipegang Bayu, jangan kirim lewat chat; masukin ke `.env` sebagai `COINGECKO_API_KEY=...` hanya bila mau scan ulang dengan key — jangan commit.
- [x] **Push repo ke GitHub** `bayusapta22/pegwatch-long-tail` (publik) — **DONE 10 Des 23:56 WIB, commit 2d8d21d, 19 file, verifikasi live.**
- [ ] **Demo video ≤ 3 minutes** — **SEDANG DIBUAT 11 Des ~00:03 WIB (subagent video), target file demo/pegwatch-demo.mp4, standar perfect (teks rapi, pacing enak, angka sesuai scan nyata).** Upload ke YouTube unlisted / Loom setelah jadi.
- [ ] **Bayu: Superteam Earn account** — Google sign-in at https://superteam.fun/earn, complete talent profile, link Solana wallet (for USDC payout if we win). **DONE 10 Des 23:47 WIB: Bayu klaim agen muse-bayu via HP (Gmail), status "Claimed" — akun manusianya sudah ada dan login.** Then submit at https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/ before **16 Dec 06:59 WIB** with: repo link, demo video, project name, CoinGecko role, Solana use, team X handle. **Draf submisi siap copas: SUBMISSION.md (11 Des 00:03 WIB).**
- [ ] Optional polish before submit: run `watch` mode for a few hours to accumulate a multi-scan decision log + at least one closed paper window; re-run scan during US market hours (premiums widen then).

## 5. How to demo (judge path)

```bash
git clone https://github.com/bayusapta22/pegwatch-long-tail.git
cd pegwatch-long-tail
cp .env.example .env   # optional: add COINGECKO_API_KEY for onchain depth
python3 -m pegwatch scan        # one live scan, prints table + writes data/
python3 -m pegwatch briefing    # regenerate briefing + dashboard from latest scan
python3 -m pegwatch wallet --address <solana-address>   # value a wallet's xStocks holdings
python3 -m unittest discover -s tests -v   # tests, no network
```
Open `data/dashboard.html` in a browser. No build step, no pip install, no keys required for the core scan.

## 6. Risks / honest limits

- Premiums were ~0.1% on a quiet Sunday night (10 Dec) — the agent correctly reports NORMAL, it does not invent alerts. Windows appear mainly during US market hours / volatility; the paper ledger may show 0 closed windows after one scan. That is by design.
- Onchain depth (liquidity, top pools, GT Score, mint/freeze authority) needs the Analyst/Demo key; without it the agent marks it unavailable rather than guessing.
- SpaceX / pre-IPO RWAs may lack a reference price in `/rwas/markets` — handled as `NO_REFERENCE`, not a fabricated number.
- CoinGecko keyless endpoints are rate-limited; the client retries with backoff and caches the RWA + markets responses within a scan.

## 7. Submission checklist (Bayu / main agent)

1. [ ] Analyst key claimed (by 13 Dec 06:59 WIB) → `.env`
2. [ ] Re-run `python3 -m pegwatch scan` with key → onchain depth populated
3. [ ] Push to GitHub (public) — `bayusapta22/pegwatch-long-tail`
4. [ ] Record demo video ≤ 3 min
5. [ ] Superteam account + talent profile + Solana wallet linked
6. [ ] Submit on the AI Agents listing before 16 Dec 06:59 WIB

## 8. Sources

- https://superteam.fun/earn/hackathon/long-tail
- https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/
- Long Tail Builder Kit (KIT.md): https://github.com/cg-growth/content/tree/main/hackathon-kits/long-tail-builder-kit (recipes are reference only — PegWatch is not a reskin; see §2)
- CoinGecko API docs: https://docs.coingecko.com/ ; RWA guide: https://www.coingecko.com/learn/tokenized-rwa-data-api-guide
- Competitors checked 10 Dec (to avoid copying): https://github.com/Nazmi25689/long-tail-agent (due-diligence memo), https://github.com/xiaojiaxiaoce/solana-long-tail-agent (volume/new-pool/whale detector)
