"""PegWatch agent core: scan, grade, decide, log, paper ledger.

Every number in a scan comes from a live CoinGecko API call (or is
explicitly marked unavailable). Grades and paper-ledger entries are
computed by transparent deterministic rules in this file — they are
PegWatch's own labels, not CoinGecko fields.
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from .coingecko import CoinGeckoClient
from .config import (
    GRADE_ALERT_MAX,
    GRADE_NORMAL_MAX,
    GRADE_WATCH_MAX,
    PAPER_NOTIONAL_USD,
    THIN_VOLUME_USD,
    WATCHLIST,
)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def premium_pct(issuer_price: float, reference_price: float) -> float:
    return (issuer_price - reference_price) / reference_price * 100.0


def grade_premium(premium: float, volume_24h: float | None) -> tuple[str, list[str]]:
    """Grade a premium/discount. Returns (grade, flags)."""
    flags: list[str] = []
    ap = abs(premium)
    if ap < GRADE_NORMAL_MAX:
        grade = "NORMAL"
    elif ap < GRADE_WATCH_MAX:
        grade = "WATCH"
    elif ap < GRADE_ALERT_MAX:
        grade = "ALERT"
    else:
        grade = "PEG_BREAK"
    if volume_24h is not None and volume_24h < THIN_VOLUME_USD:
        flags.append("thin_liquidity")
        # Never shout about a thin market.
        if grade in ("ALERT", "PEG_BREAK"):
            grade = "WATCH"
    direction = "PREMIUM" if premium > 0 else ("DISCOUNT" if premium < 0 else "FLAT")
    if grade != "NORMAL":
        flags.append(direction.lower())
    return grade, flags


GRADE_RANK = {"NORMAL": 0, "WATCH": 1, "ALERT": 2, "PEG_BREAK": 3}


@dataclass
class IssuerReading:
    coin_id: str
    symbol: str
    price_usd: float
    volume_24h: float | None
    market_cap_usd: float | None
    premium_pct: float
    grade: str
    flags: list[str]
    source: str = "coins/markets?category=tokenized-stock"


@dataclass
class AssetScan:
    asset: str
    symbol: str
    rwa_id: str
    reference_price_usd: float | None
    reference_source: str = "rwas/markets"
    issuers: list[IssuerReading] = field(default_factory=list)
    cross_issuer_spread_pct: float | None = None
    solana_mint: str | None = None
    solana_mint_verified: bool = False
    onchain: dict | None = None
    onchain_note: str = ""
    grade: str = "NORMAL"
    status: str = "ok"  # ok | no_reference | no_issuers | error
    note: str = ""


def worst_grade(grades: list[str]) -> str:
    return max(grades, key=lambda g: GRADE_RANK.get(g, 0), default="NORMAL")


class PaperLedger:
    """Honest paper ledger: windows open on ALERT/PEG_BREAK and close
    only when a later scan sees the premium revert below 0.25%.

    A single scan can open windows; it can never claim a closed profit.
    All figures are paper — no real trades, no real money.
    """

    def __init__(self, path: str):
        self.path = path
        self.data: dict = {"notional_usd": PAPER_NOTIONAL_USD, "open": [], "closed": []}
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as fh:
                    self.data = json.load(fh)
            except (OSError, json.JSONDecodeError):
                pass

    def save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, indent=2)

    def update(self, scan: dict) -> dict:
        """Update open/closed windows from one scan. Returns a summary."""
        opened, closed = [], []
        by_asset = {a["asset"]: a for a in scan["assets"]}
        # Close windows whose premium has reverted.
        still_open = []
        for window in self.data.get("open", []):
            asset_scan = by_asset.get(window["asset"])
            if asset_scan is None:
                still_open.append(window)
                continue
            worst = min(
                (abs(i["premium_pct"]) for i in asset_scan["issuers"]),
                default=999.0,
            )
            if worst < GRADE_NORMAL_MAX:
                entry_price = window["entry_price_usd"]
                exit_price = asset_scan["reference_price_usd"]
                if entry_price and exit_price:
                    # Paper P&L on the notional, long the discounted leg:
                    # bought the issuer token at entry, valued at reference on exit.
                    pnl = PAPER_NOTIONAL_USD * (exit_price / entry_price - 1.0)
                    window["exit_price_usd"] = exit_price
                    window["exit_time"] = scan["scanned_at"]
                    window["paper_pnl_usd"] = round(pnl, 2)
                    window["status"] = "closed"
                    self.data.setdefault("closed", []).append(window)
                    closed.append(window)
                else:
                    still_open.append(window)
            else:
                still_open.append(window)
        self.data["open"] = still_open
        # Open windows for assets now at ALERT/PEG_BREAK and not already open.
        open_assets = {w["asset"] for w in self.data["open"]}
        for asset in scan["assets"]:
            if asset["grade"] in ("ALERT", "PEG_BREAK") and asset["asset"] not in open_assets:
                worst_issuer = max(
                    asset["issuers"],
                    key=lambda i: abs(i["premium_pct"]),
                    default=None,
                )
                if worst_issuer is None:
                    continue
                window = {
                    "asset": asset["asset"],
                    "symbol": asset["symbol"],
                    "issuer_coin_id": worst_issuer["coin_id"],
                    "entry_price_usd": worst_issuer["price_usd"],
                    "entry_premium_pct": round(worst_issuer["premium_pct"], 4),
                    "grade": asset["grade"],
                    "opened_at": scan["scanned_at"],
                    "status": "open",
                }
                self.data["open"].append(window)
                opened.append(window)
        self.save()
        total_pnl = round(sum(w.get("paper_pnl_usd", 0) for w in self.data.get("closed", [])), 2)
        return {
            "opened": opened,
            "closed": closed,
            "open_count": len(self.data["open"]),
            "closed_count": len(self.data.get("closed", [])),
            "total_closed_paper_pnl_usd": total_pnl,
        }


def scan(client: CoinGeckoClient, data_dir: str = DATA_DIR) -> dict:
    """Run one full scan. Returns the scan dict (also written to disk)."""
    scanned_at = utcnow_iso()
    rwa_rows = client.rwa_markets()
    reference = {}
    for row in rwa_rows:
        md = row.get("tokenized_market_data") or {}
        if md.get("current_price") is not None:
            reference[row["id"]] = md["current_price"]
    issuer_rows = client.tokenized_markets()
    by_coin_id = {row["id"]: row for row in issuer_rows}

    assets: list[dict] = []
    for entry in WATCHLIST:
        ref_price = reference.get(entry["rwa_id"])
        asset_scan = AssetScan(
            asset=entry["asset"],
            symbol=entry["symbol"],
            rwa_id=entry["rwa_id"],
            reference_price_usd=ref_price,
            solana_mint=entry.get("solana_mint"),
        )
        if ref_price is None:
            asset_scan.status = "no_reference"
            asset_scan.note = (
                f"No aggregated RWA reference price for '{entry['rwa_id']}' "
                "in /rwas/markets — reported as unavailable, not estimated."
            )
            assets.append(asdict(asset_scan))
            continue
        for coin_id in entry["issuer_ids"]:
            row = by_coin_id.get(coin_id)
            if not row or row.get("current_price") is None:
                continue
            price = float(row["current_price"])
            prem = premium_pct(price, ref_price)
            grade, flags = grade_premium(prem, row.get("total_volume"))
            asset_scan.issuers.append(
                IssuerReading(
                    coin_id=coin_id,
                    symbol=row.get("symbol", ""),
                    price_usd=price,
                    volume_24h=row.get("total_volume"),
                    market_cap_usd=row.get("market_cap"),
                    premium_pct=round(prem, 4),
                    grade=grade,
                    flags=flags,
                )
            )
        if not asset_scan.issuers:
            asset_scan.status = "no_issuers"
            asset_scan.note = "No issuer prices in /coins/markets for this asset."
            assets.append(asdict(asset_scan))
            continue
        prices = [i.price_usd for i in asset_scan.issuers]
        asset_scan.cross_issuer_spread_pct = round(
            (max(prices) - min(prices)) / ref_price * 100.0, 4
        )
        asset_scan.grade = worst_grade([i.grade for i in asset_scan.issuers])

        # Solana mint resolution + optional onchain depth (key-required).
        xstock_ids = [c for c in entry["issuer_ids"] if c.endswith("-xstock") or c.endswith("-xstocks")]
        mint = entry.get("solana_mint")
        if xstock_ids:
            resolved = client.resolve_solana_mint(xstock_ids[0], fallback=mint)
            if resolved:
                mint = resolved
                asset_scan.solana_mint_verified = True
        asset_scan.solana_mint = mint
        if mint and client.has_key:
            token = client.onchain_token(mint)
            if token:
                attrs = (token.get("data") or {}).get("attributes") or {}
                asset_scan.onchain = {
                    "price_usd": attrs.get("price_usd"),
                    "fdv_usd": attrs.get("fdv_usd"),
                    "volume_24h_usd": (attrs.get("volume_usd") or {}).get("h24"),
                    "market_cap_usd": attrs.get("market_cap_usd"),
                    "source": "onchain/networks/solana/tokens/{mint}",
                }
                asset_scan.onchain_note = "Onchain Solana token data (Analyst key)."
            else:
                asset_scan.onchain_note = "Onchain token endpoint returned no data."
        elif mint:
            asset_scan.onchain_note = (
                "Onchain depth unavailable without a CoinGecko API key "
                "(set COINGECKO_API_KEY) — premium is computed from keyless endpoints."
            )
        assets.append(asdict(asset_scan))

    scan_doc = {
        "project": "PegWatch",
        "track": "Long Tail — AI Agents (Superteam Earn)",
        "scanned_at": scanned_at,
        "coingecko_base": client.base_url,
        "coingecko_key_present": client.has_key,
        "sources": {
            "reference": "GET /rwas/markets",
            "issuers": "GET /coins/markets?category=tokenized-stock",
            "mint_resolution": "GET /coins/{id} (detail_platforms.solana)",
            "onchain": "GET /onchain/networks/solana/tokens/{mint} (key-required)",
        },
        "assets": assets,
        "summary": {
            "assets_scanned": len(assets),
            "alerts": sum(1 for a in assets if a["grade"] in ("ALERT", "PEG_BREAK")),
            "watch": sum(1 for a in assets if a["grade"] == "WATCH"),
            "normal": sum(1 for a in assets if a["grade"] == "NORMAL"),
            "unavailable": sum(1 for a in assets if a["status"] != "ok"),
        },
    }

    # Decision log (append-only) + paper ledger.
    os.makedirs(os.path.join(data_dir, "scans"), exist_ok=True)
    scan_path = os.path.join(
        data_dir, "scans", scanned_at.replace(":", "-").replace(".", "-") + ".json"
    )
    with open(scan_path, "w", encoding="utf-8") as fh:
        json.dump(scan_doc, fh, indent=2)
    with open(os.path.join(data_dir, "latest_scan.json"), "w", encoding="utf-8") as fh:
        json.dump(scan_doc, fh, indent=2)

    decisions_path = os.path.join(data_dir, "decisions.jsonl")
    with open(decisions_path, "a", encoding="utf-8") as fh:
        for asset in assets:
            fh.write(json.dumps({
                "scanned_at": scanned_at,
                "asset": asset["asset"],
                "symbol": asset["symbol"],
                "reference_price_usd": asset["reference_price_usd"],
                "grade": asset["grade"],
                "status": asset["status"],
                "issuers": [
                    {
                        "coin_id": i["coin_id"],
                        "price_usd": i["price_usd"],
                        "premium_pct": i["premium_pct"],
                        "grade": i["grade"],
                        "flags": i["flags"],
                    }
                    for i in asset["issuers"]
                ],
                "cross_issuer_spread_pct": asset["cross_issuer_spread_pct"],
                "solana_mint": asset["solana_mint"],
                "evidence": "rwas/markets + coins/markets?category=tokenized-stock",
            }) + "\n")

    ledger = PaperLedger(os.path.join(data_dir, "paper_ledger.json"))
    scan_doc["paper_ledger"] = ledger.update(scan_doc)
    with open(os.path.join(data_dir, "latest_scan.json"), "w", encoding="utf-8") as fh:
        json.dump(scan_doc, fh, indent=2)
    scan_doc["scan_file"] = scan_path
    return scan_doc
