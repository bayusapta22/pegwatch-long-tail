"""PegWatch CLI.

Usage (from the repo root, Python 3.10+, no pip dependencies):
    python3 -m pegwatch scan [--interval N --count M]   # one scan, or a watch loop
    python3 -m pegwatch briefing                        # regenerate briefing + dashboard
    python3 -m pegwatch wallet --address <solana>       # value a wallet's xStocks holdings
    python3 -m pegwatch test-data                       # print the latest scan as a table
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

from .agent import DATA_DIR, scan
from .coingecko import CoinGeckoClient
from .config import WATCHLIST
from .report import load_latest_scan, render_briefing, write_outputs
from .solana import SolanaRPC


def _print_table(scan_doc: dict) -> None:
    print(f"PegWatch scan — {scan_doc['scanned_at']} (UTC)")
    print(f"CoinGecko base: {scan_doc['coingecko_base']}  key: {'yes' if scan_doc['coingecko_key_present'] else 'no (keyless mode)'}")
    print(f"{'Asset':<22} {'Ref':>10} {'Issuer':<38} {'Price':>10} {'Premium':>9}  Grade")
    print("-" * 110)
    for asset in scan_doc["assets"]:
        ref = f"${asset['reference_price_usd']:,.2f}" if asset["reference_price_usd"] else "—"
        if not asset["issuers"]:
            print(f"{asset['asset']:<22} {ref:>10} {'—':<38} {'—':>10} {'—':>9}  {asset['status'].upper()}")
            continue
        for issuer in asset["issuers"]:
            print(
                f"{asset['asset']:<22} {ref:>10} {issuer['coin_id']:<38} "
                f"${issuer['price_usd']:>9,.2f} {issuer['premium_pct']:>+8.2f}%  {issuer['grade']}"
            )
    s = scan_doc["summary"]
    print("-" * 110)
    print(f"Assets: {s['assets_scanned']}  alerts: {s['alerts']}  watch: {s['watch']}  normal: {s['normal']}  unavailable: {s['unavailable']}")
    ledger = scan_doc["paper_ledger"]
    print(
        f"Paper ledger — open: {ledger['open_count']}  closed: {ledger['closed_count']}  "
        f"total closed paper P&L: ${ledger['total_closed_paper_pnl_usd']:,.2f} (US$1,000 notional, paper only)"
    )


def cmd_scan(args: argparse.Namespace) -> int:
    client = CoinGeckoClient()
    if args.count and args.count > 1:
        interval = args.interval or 900
        for i in range(args.count):
            doc = scan(client)
            _print_table(doc)
            write_outputs(doc, DATA_DIR)
            if i < args.count - 1:
                print(f"\nNext scan in {interval}s … (Ctrl+C to stop)\n")
                time.sleep(interval)
        return 0
    doc = scan(client)
    _print_table(doc)
    outputs = write_outputs(doc, DATA_DIR)
    print(f"\nWrote: {doc['scan_file']}")
    print(f"Briefing: {outputs['briefing']}")
    print(f"Dashboard: {outputs['dashboard']}")
    return 0


def cmd_briefing(_args: argparse.Namespace) -> int:
    doc = load_latest_scan(DATA_DIR)
    outputs = write_outputs(doc, DATA_DIR)
    print(render_briefing(doc))
    print(f"Briefing: {outputs['briefing']}")
    print(f"Dashboard: {outputs['dashboard']}")
    return 0


def cmd_wallet(args: argparse.Namespace) -> int:
    client = CoinGeckoClient()
    rpc = SolanaRPC()
    snapshot = rpc.wallet_snapshot(args.address)
    print(f"Wallet: {args.address}")
    print(f"SOL balance: {snapshot['sol_balance']:.4f} SOL")

    # Map Solana mints -> watchlist assets.
    mint_to_asset: dict[str, dict] = {}
    for entry in WATCHLIST:
        if entry.get("solana_mint"):
            mint_to_asset[entry["solana_mint"]] = entry
    # Resolve mints live for xStocks issuers without a hardcoded mint.
    for entry in WATCHLIST:
        for coin_id in entry["issuer_ids"]:
            if coin_id.endswith("-xstock") or coin_id.endswith("-xstocks"):
                mint = client.resolve_solana_mint(coin_id, fallback=entry.get("solana_mint"))
                if mint:
                    mint_to_asset.setdefault(mint, entry)

    reference = {}
    for row in client.rwa_markets():
        md = row.get("tokenized_market_data") or {}
        if md.get("current_price") is not None:
            reference[row["id"]] = md["current_price"]

    total_usd = 0.0
    print(f"{'Mint':<46} {'Amount':>14}  Asset / value at RWA reference")
    for token in snapshot["spl_tokens"]:
        entry = mint_to_asset.get(token["mint"])
        if entry:
            ref = reference.get(entry["rwa_id"])
            value = token["amount_ui"] * ref if ref else None
            if value:
                total_usd += value
            print(f"{token['mint']:<46} {token['amount_ui']:>14,.4f}  {entry['asset']} @ "
                  f"${ref:,.2f} = ${value:,.2f}" if value else f"{token['mint']}  {entry['asset']} (no reference price)")
        else:
            print(f"{token['mint']:<46} {token['amount_ui']:>14,.4f}  (not in PegWatch watchlist)")
    print(f"Watchlist holdings valued at RWA reference: ${total_usd:,.2f}")
    print("Note: values use CoinGecko RWA reference prices; onchain issuer prices may differ (see premium).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pegwatch", description="PegWatch — tokenized-stock premium sentinel for Solana")
    sub = parser.add_subparsers(dest="command", required=True)

    p_scan = sub.add_parser("scan", help="Run one live scan (or a watch loop)")
    p_scan.add_argument("--interval", type=int, default=900, help="Seconds between scans in watch mode (default 900)")
    p_scan.add_argument("--count", type=int, default=1, help="Number of scans (default 1)")
    p_scan.set_defaults(func=cmd_scan)

    p_brief = sub.add_parser("briefing", help="Regenerate briefing + dashboard from the latest scan")
    p_brief.set_defaults(func=cmd_briefing)

    p_wallet = sub.add_parser("wallet", help="Value a Solana wallet's watchlist holdings (read-only)")
    p_wallet.add_argument("--address", required=True, help="Solana wallet address")
    p_wallet.set_defaults(func=cmd_wallet)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
