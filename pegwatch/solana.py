"""Solana JSON-RPC client (public endpoint, no key required).

Used by PegWatch's wallet mode: read a Solana wallet's SOL balance
and SPL token balances, then value any watchlist (xStocks) holdings at
the CoinGecko RWA reference price. Read-only — never signs, never
sends a transaction.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

from .config import SOLANA_RPC_URL, TOKEN_PROGRAM_ID, WSOL_MINT


class SolanaError(Exception):
    pass


class SolanaRPC:
    def __init__(self, rpc_url: str | None = None, timeout: int = 25):
        import os

        self.rpc_url = rpc_url or os.environ.get("SOLANA_RPC_URL") or SOLANA_RPC_URL
        self.timeout = timeout

    def _call(self, method: str, params: list) -> object:
        body = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        ).encode("utf-8")
        req = urllib.request.Request(
            self.rpc_url, data=body,
            headers={"Content-Type": "application/json", "User-Agent": "PegWatch/1.0"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError) as exc:
            raise SolanaError(f"Solana RPC {method} failed: {exc}") from exc
        if "error" in payload:
            raise SolanaError(f"Solana RPC {method} error: {payload['error']}")
        return payload.get("result")

    def get_sol_balance(self, address: str) -> float:
        """Native SOL balance (lamports -> SOL)."""
        result = self._call("getBalance", [address])
        lamports = (result or {}).get("value", 0)
        return lamports / 1_000_000_000

    def get_token_accounts(self, address: str) -> list[dict]:
        """Parsed SPL token accounts owned by `address`.

        Returns a list of {mint, amount_ui, decimals} with zero balances
        dropped.
        """
        result = self._call(
            "getTokenAccountsByOwner",
            [
                address,
                {"programId": TOKEN_PROGRAM_ID},
                {"encoding": "jsonParsed"},
            ],
        )
        accounts: list[dict] = []
        for entry in (result or {}).get("value", []):
            info = entry.get("account", {}).get("data", {}).get("parsed", {}).get("info", {})
            token_amount = info.get("tokenAmount", {})
            amount_ui = float(token_amount.get("uiAmount") or 0)
            if amount_ui <= 0:
                continue
            accounts.append(
                {
                    "mint": info.get("mint"),
                    "amount_ui": amount_ui,
                    "decimals": token_amount.get("decimals"),
                }
            )
        return accounts

    def wallet_snapshot(self, address: str) -> dict:
        return {
            "address": address,
            "sol_balance": self.get_sol_balance(address),
            "spl_tokens": self.get_token_accounts(address),
        }
