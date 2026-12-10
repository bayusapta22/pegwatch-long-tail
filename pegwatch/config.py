"""PegWatch configuration.

Watchlist: tokenized stocks / RWAs. Each asset has a CoinGecko RWA id
(the aggregated reference price) and one or more issuer coin ids from
``/coins/markets?category=tokenized-stock``. The xStocks issuer is the
Solana-native one; its Solana mint is resolved at runtime from
``/coins/{id}`` (detail_platforms.solana) with a hardcoded fallback
mint captured during research (10 Dec 2026).
"""
from __future__ import annotations

# Thresholds for premium grading (percent).
GRADE_NORMAL_MAX = 0.25
GRADE_WATCH_MAX = 0.75
GRADE_ALERT_MAX = 2.0
THIN_VOLUME_USD = 50_000.0
PAPER_NOTIONAL_USD = 1_000.0

# CoinGecko endpoints (public / Demo base; Pro base is used when a key is set).
PUBLIC_BASE = "https://api.coingecko.com/api/v3"
PRO_BASE = "https://pro-api.coingecko.com/api/v3"

SOLANA_RPC_URL = "https://api.mainnet-beta.solana.com"
# Solana Token Program (SPL) — used by getTokenAccountsByOwner.
TOKEN_PROGRAM_ID = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
# Wrapped SOL mint (native SOL is shown by getBalance instead).
WSOL_MINT = "So11111111111111111111111111111111111111112"

# rwa_id: CoinGecko RWA id (/rwas/markets). issuer_ids: coin ids in
# /coins/markets?category=tokenized-stock. solana_mint: xStocks mint on
# Solana (fallback; the agent re-resolves it live when possible).
WATCHLIST = [
    {
        "asset": "Apple",
        "symbol": "AAPL",
        "rwa_id": "apple",
        "issuer_ids": ["apple-xstock"],
        "solana_mint": "XsbEhLAtcf6HdfpFZ5xEMdqW8nfAvcsP5bdudRLJzJp",
    },
    {
        "asset": "Tesla",
        "symbol": "TSLA",
        "rwa_id": "tesla",
        "issuer_ids": ["tesla-xstock", "tesla-ondo-tokenized-stock", "tesla-bstocks-tokenized-stock"],
        "solana_mint": "XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB",
    },
    {
        "asset": "Nvidia",
        "symbol": "NVDA",
        "rwa_id": "nvidia",
        "issuer_ids": ["nvidia-xstock", "nvidia-ondo-tokenized-stock", "nvidia-bstocks"],
        "solana_mint": "Xsc9qvGR1efVDFGLrVsmkzv3qi45LTBjeUKSPmx9qEh",
    },
    {
        "asset": "Microsoft",
        "symbol": "MSFT",
        "rwa_id": "microsoft",
        "issuer_ids": ["microsoft-xstock", "microsoft-ondo-tokenized-stock", "microsoft-bstocks-tokenized-stock"],
        "solana_mint": None,
    },
    {
        "asset": "Amazon",
        "symbol": "AMZN",
        "rwa_id": "amazon",
        "issuer_ids": ["amazon-xstock"],
        "solana_mint": None,
    },
    {
        "asset": "Alphabet (Class A)",
        "symbol": "GOOGL",
        "rwa_id": "alphabet-class-a",
        "issuer_ids": ["alphabet-xstock"],
        "solana_mint": None,
    },
    {
        "asset": "Meta Platforms",
        "symbol": "META",
        "rwa_id": "meta-platforms",
        "issuer_ids": ["meta-xstock", "meta-platforms-ondo-tokenized-stock", "meta-coinbase-tokenized-stock"],
        "solana_mint": None,
    },
    {
        "asset": "Circle",
        "symbol": "CRCL",
        "rwa_id": "circle-internet-group",
        "issuer_ids": ["circle-xstock", "circle-internet-group-bstock", "circle-internet-group-ondo-tokenized-stock"],
        "solana_mint": None,
    },
    {
        "asset": "MicroStrategy",
        "symbol": "MSTR",
        "rwa_id": "microstrategy",
        "issuer_ids": ["microstrategy-xstock", "strategy-tokenized-bstocks"],
        "solana_mint": None,
    },
    {
        "asset": "SpaceX",
        "symbol": "SPCX",
        "rwa_id": "spacex",
        "issuer_ids": ["spacex-xstocks", "spacex-ondo-tokenized-stock", "spacex-bstocks-tokenized-stock"],
        "solana_mint": None,
    },
]

# Human-readable names for the xStocks issuer (used in the wallet report).
XSTOCK_ISSUER_SUFFIX = "-xstock"
