# PegWatch — Submisi Superteam Long Tail (AI Agents track) — DRAFT SIAP COPAS

**Listing:** https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data/
**Deadline:** 16 Des 2026, 06:59 WIB (15 Des 23:59 UTC)
**Repo (publik, live):** https://github.com/bayusapta22/pegwatch-long-tail
**Video demo (≤3 mnt):** https://youtu.be/KbPueMpqXT0?si=ry7ABftPsoMVkLZO — di-upload Bayu 11 Des 23:05 WIB, TERVERIFIKASI live 23:05 WIB: judul sesuai, kanal The Universal Studio, durasi 2:50, bisa diputar tanpa login
**Project:** PegWatch — Tokenized-Stock Premium Sentinel for Solana
**Builder:** Bayu — GitHub bayusapta22
**Team X handle:** @lisdayantigaho (cek lagi sebelum submit — ini handle X Bayu yang tercatat untuk form whitelist 17 Nov 2026)

## Project description (copas ke form)
PegWatch is an autonomous agent that watches tokenized stocks on Solana and measures, every scan, how far each tokenized version trades from its CoinGecko RWA reference price — then grades the dislocation, logs every decision with its evidence, and keeps an honest paper ledger of the windows it finds.

Tokenized stocks (xStocks, Ondo, bStocks, Coinbase, Robinhood) trade on Solana around the clock while the underlying stocks only trade during market hours. The onchain price can drift from the reference price — a premium when buyers overpay, a discount when sellers panic — and the gap is where risk (and opportunity) lives. No one was watching that gap continuously, per asset, per issuer, with receipts. PegWatch does.

Live result (10 Dec 2026): 10 assets scanned, 0 unavailable — 2 WATCH: Microsoft xStocks +0.26%, Meta xStocks +0.36%; the rest NORMAL. Paper ledger: 0 open / 0 closed / $0.00 — correct, because no ALERT fired; the agent never invents windows.

## How CoinGecko API is used (copas ke form)
- `GET /rwas/markets` — aggregated RWA reference price for 10 assets (Apple, Tesla, Nvidia, Microsoft, Amazon, Alphabet, Meta, Circle, MicroStrategy, SpaceX).
- `GET /coins/markets?category=tokenized-stock` — per-issuer tokenized prices (xStocks, Ondo, bStocks, Coinbase, Robinhood).
- `GET /coins/{id}` (`detail_platforms.solana`) — resolve each xStocks token's Solana mint.
- With an Analyst API key: `GET /onchain/networks/solana/tokens/{mint}` — onchain depth (liquidity, FDV, top pools). Without a key the agent still works keyless and marks onchain depth "unavailable" instead of guessing.
- Premium = (issuer price − reference price) / reference price, per issuer, plus cross-issuer spread. Grading is transparent and deterministic: NORMAL <0.25%, WATCH 0.25–0.75%, ALERT 0.75–2%, PEG BREAK >2%; 24h volume <$50k caps the grade at WATCH.

## How Solana is used (copas ke form)
- Every xStocks token is verified by its Solana mint (resolved from CoinGecko `detail_platforms.solana`).
- Onchain depth per mint via CoinGecko onchain endpoints (with API key).
- Wallet mode (read-only): `python3 -m pegwatch wallet --address <solana-address>` reads SOL + SPL balances from the public Solana JSON-RPC and values any xStocks holdings at the RWA reference price. It never signs or sends a transaction.
- Paper ledger only — no real trades, no real money.

## Cara jalanin (buat juri, dari README)
```bash
git clone https://github.com/bayusapta22/pegwatch-long-tail.git
cd pegwatch-long-tail
cp .env.example .env   # optional: COINGECKO_API_KEY for onchain depth
python3 -m pegwatch scan
python3 -m pegwatch briefing   # atau buka data/dashboard.html
python3 -m pegwatch wallet --address <alamat-solana>
python3 -m unittest discover -s tests -v   # 13/13 tests
```
No build step, no pip install, no keys required for the core scan. Python 3.10+, stdlib only.

## Checklist submit
- [x] Analyst key diklaim Bayu (10/11 Des — "Udah klaim")
- [x] Repo publik di GitHub (10 Des 23:56 WIB, commit 2d8d21d, 19 file)
- [x] Video demo ≤3 menit — file: demo/pegwatch-demo.mp4, SUDAH di-upload Bayu ke YouTube 11 Des 23:05 WIB: https://youtu.be/KbPueMpqXT0 — TERVERIFIKASI live: judul sesuai, durasi 2:50, bisa diputar
- [x] Upload video ke YouTube unlisted / Loom, tempel link di atas — link sudah ditempel di atas
- [x] Akun Superteam Bayu sudah ada + agen muse-bayu sudah di-klaim (10 Des 23:47 WIB)
- [ ] Profil talent + wallet Solana (untuk payout USDC kalau menang) — cek di akun Bayu
- [ ] Submit di listing AI Agents sebelum 16 Des 06:59 WIB
