"""CoinGecko API client for PegWatch.

Design notes (verified live 10 Dec 2026):
- Keyless (public base) works for: /ping, /simple/price, /rwas/list,
  /rwas/markets, /rwas/{id}, /rwas/issuers/list, /coins/markets,
  /coins/{id}, /coins/categories.
- Key-required (401 without a key): onchain token/pool endpoints,
  /rwas/{id}/tickers, /onchain/wallets/.../balances. The client treats
  those as *optional enrichment*: on 401 it returns None and the agent
  marks onchain depth "unavailable without key" instead of failing.
- With COINGECKO_API_KEY set, the client switches to the Pro base URL
  and the x-cg-pro-api-key header. A Demo key uses the public base
  with x-cg-demo-api-key; the client auto-detects via
  COINGECKO_PLAN=demo|pro (default: pro if a key looks like a Pro key
  is not detectable, so default to pro when a key is present — the
  hackathon Analyst key is a Pro key).
- Never log the API key. The key is read from the environment only.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

from .config import PRO_BASE, PUBLIC_BASE

USER_AGENT = "PegWatch/1.0 (Long Tail Hackathon; +https://superteam.fun/earn/hackathon/long-tail)"


class CoinGeckoError(Exception):
    pass


class CoinGeckoClient:
    def __init__(self, api_key: str | None = None, plan: str | None = None,
                 base_url: str | None = None, timeout: int = 25):
        self.api_key = api_key or os.environ.get("COINGECKO_API_KEY") or None
        self.plan = (plan or os.environ.get("COINGECKO_PLAN") or "").lower()
        if base_url:
            self.base_url = base_url
        elif self.api_key:
            # Hackathon Analyst keys are Pro keys.
            self.base_url = PRO_BASE if self.plan != "demo" else PUBLIC_BASE
        else:
            self.base_url = PUBLIC_BASE
        self.timeout = timeout
        self._cache: dict[str, object] = {}

    @property
    def has_key(self) -> bool:
        return bool(self.api_key)

    def _headers(self) -> dict[str, str]:
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if self.api_key:
            if self.base_url == PRO_BASE:
                headers["x-cg-pro-api-key"] = self.api_key
            else:
                headers["x-cg-demo-api-key"] = self.api_key
        return headers

    def get_json(self, path: str, *, cache: bool = False,
                 retries: int = 3) -> object:
        """GET path (starting with /) and return parsed JSON.

        Returns None on a 401 (endpoint needs a key we do not have).
        Raises CoinGeckoError on other HTTP errors after retries.
        """
        url = self.base_url + path
        if cache and url in self._cache:
            return self._cache[url]
        last_exc: Exception | None = None
        for attempt in range(retries):
            try:
                req = urllib.request.Request(url, headers=self._headers())
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                if cache:
                    self._cache[url] = data
                return data
            except urllib.error.HTTPError as exc:
                if exc.code == 401:
                    return None  # key-required endpoint, no key available
                if exc.code == 429 and attempt < retries - 1:
                    time.sleep(2 ** attempt * 5)
                    continue
                raise CoinGeckoError(f"CoinGecko {path} -> HTTP {exc.code}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                last_exc = exc
                if attempt < retries - 1:
                    time.sleep(2 ** attempt * 2)
        raise CoinGeckoError(f"CoinGecko {path} failed: {last_exc}")

    # -- endpoints -----------------------------------------------------
    def ping(self) -> object:
        return self.get_json("/ping")

    def rwa_markets(self, asset_type: str | None = None) -> list[dict]:
        path = "/rwas/markets?per_page=250"
        if asset_type:
            path += f"&asset_type={asset_type}"
        data = self.get_json(path, cache=True)
        return data if isinstance(data, list) else []

    def tokenized_markets(self) -> list[dict]:
        data = self.get_json(
            "/coins/markets?vs_currency=usd&category=tokenized-stock"
            "&per_page=250&order=market_cap_desc",
            cache=True,
        )
        return data if isinstance(data, list) else []

    def coin_detail(self, coin_id: str) -> dict | None:
        data = self.get_json(f"/coins/{coin_id}", cache=True)
        return data if isinstance(data, dict) else None

    def simple_price(self, ids: list[str]) -> dict:
        data = self.get_json(
            "/simple/price?ids=" + ",".join(ids)
            + "&vs_currencies=usd&include_24hr_change=true",
            cache=True,
        )
        return data if isinstance(data, dict) else {}

    def onchain_token(self, mint: str) -> dict | None:
        """Solana onchain token data (liquidity, FDV, top pools).

        Key-required; returns None without a key (or on 401).
        """
        data = self.get_json(f"/onchain/networks/solana/tokens/{mint}")
        return data if isinstance(data, dict) and "data" in data else None

    def onchain_token_info(self, mint: str) -> dict | None:
        data = self.get_json(f"/onchain/networks/solana/tokens/{mint}/info")
        return data if isinstance(data, dict) and "data" in data else None

    def resolve_solana_mint(self, coin_id: str, fallback: str | None = None) -> str | None:
        """Solana contract address for a tokenized-stock coin id."""
        detail = self.coin_detail(coin_id)
        if detail:
            platforms = detail.get("detail_platforms") or {}
            sol = platforms.get("solana") or {}
            addr = sol.get("contract_address")
            if addr:
                return addr
        return fallback
