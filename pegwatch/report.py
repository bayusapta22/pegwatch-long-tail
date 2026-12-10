"""Report rendering: Markdown briefing + static HTML dashboard.

Both are generated from a scan dict — no live API calls here, so the
briefing a judge reads is exactly the scan the agent ran.
"""
from __future__ import annotations

import html
import json
import os


def _fmt_usd(value: float | None, decimals: int = 2) -> str:
    if value is None:
        return "—"
    return f"${value:,.{decimals}f}"


def render_briefing(scan: dict) -> str:
    lines = [
        "# PegWatch — Tokenized-Stock Premium Briefing",
        "",
        f"Scanned at: {scan['scanned_at']} (UTC) · Source: CoinGecko API",
        f"Assets: {scan['summary']['assets_scanned']} · "
        f"ALERT/PEG_BREAK: {scan['summary']['alerts']} · "
        f"WATCH: {scan['summary']['watch']} · NORMAL: {scan['summary']['normal']} · "
        f"unavailable: {scan['summary']['unavailable']}",
        "",
        "Premium = (issuer token price − CoinGecko RWA reference price) / reference price. "
        "Grades are PegWatch's own deterministic rules (NORMAL <0.25%, WATCH 0.25–0.75%, "
        "ALERT 0.75–2%, PEG BREAK >2%; thin 24h volume <$50k caps at WATCH). "
        "Paper ledger is paper only — no real trades.",
        "",
        "| Asset | Reference (RWA) | Issuer | Price | Premium | Grade |",
        "|---|---|---|---|---|---|",
    ]
    for asset in scan["assets"]:
        ref = _fmt_usd(asset["reference_price_usd"])
        if not asset["issuers"]:
            lines.append(
                f"| {asset['asset']} | {ref} | — | — | — | {asset['status'].upper()} |"
            )
            continue
        for issuer in asset["issuers"]:
            lines.append(
                f"| {asset['asset']} | {ref} | {issuer['coin_id']} | "
                f"{_fmt_usd(issuer['price_usd'])} | {issuer['premium_pct']:+.2f}% | "
                f"{issuer['grade']} |"
            )
    lines += [
        "",
        "## Paper ledger",
        "",
        f"Open windows: {scan['paper_ledger']['open_count']} · "
        f"Closed windows: {scan['paper_ledger']['closed_count']} · "
        f"Total closed paper P&L (US$1,000 notional): "
        f"${scan['paper_ledger']['total_closed_paper_pnl_usd']:,.2f}",
        "",
        "## Notes",
        "",
    ]
    for asset in scan["assets"]:
        if asset.get("note"):
            lines.append(f"- {asset['asset']}: {asset['note']}")
        if asset.get("onchain_note"):
            lines.append(f"- {asset['asset']} (Solana): {asset['onchain_note']}")
    lines += [
        "",
        "Data by CoinGecko API. Scores, grades and paper-ledger entries are PegWatch's own "
        "computations, not CoinGecko fields.",
    ]
    return "\n".join(lines) + "\n"


GRADE_COLORS = {
    "NORMAL": "#16a34a",
    "WATCH": "#ca8a04",
    "ALERT": "#ea580c",
    "PEG_BREAK": "#dc2626",
}


def render_dashboard(scan: dict) -> str:
    rows = []
    for asset in scan["assets"]:
        ref = _fmt_usd(asset["reference_price_usd"])
        mint = asset.get("solana_mint") or "—"
        if not asset["issuers"]:
            rows.append(
                f"<tr><td>{html.escape(asset['asset'])}</td><td>{ref}</td>"
                f"<td>—</td><td>—</td><td>—</td>"
                f"<td>{html.escape(asset['status'])}</td>"
                f"<td><code>{html.escape(mint)}</code></td></tr>"
            )
            continue
        for issuer in asset["issuers"]:
            color = GRADE_COLORS.get(issuer["grade"], "#666")
            rows.append(
                f"<tr><td>{html.escape(asset['asset'])}</td><td>{ref}</td>"
                f"<td>{html.escape(issuer['coin_id'])}</td>"
                f"<td>{_fmt_usd(issuer['price_usd'])}</td>"
                f"<td>{issuer['premium_pct']:+.2f}%</td>"
                f"<td style='color:{color};font-weight:700'>{issuer['grade']}</td>"
                f"<td><code>{html.escape(mint)}</code></td></tr>"
            )
    ledger = scan["paper_ledger"]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>PegWatch — Tokenized-Stock Premium Sentinel</title>
<style>
body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:2rem auto;max-width:960px;padding:0 1rem;color:#111}}
h1{{font-size:1.6rem}} table{{border-collapse:collapse;width:100%}} th,td{{border:1px solid #ddd;padding:8px;text-align:left;font-size:.9rem}}
th{{background:#f3f4f6}} code{{font-size:.8rem}} .meta{{color:#555}}
</style></head><body>
<h1>PegWatch — Tokenized-Stock Premium Sentinel</h1>
<p class="meta">Scanned at {html.escape(scan['scanned_at'])} (UTC) · Data by CoinGecko API ·
Alerts: {scan['summary']['alerts']} · Watch: {scan['summary']['watch']} · Normal: {scan['summary']['normal']}</p>
<p>Premium = (issuer token price − CoinGecko RWA reference price) / reference price.
Grades are PegWatch's own rules (NORMAL &lt;0.25%, WATCH 0.25–0.75%, ALERT 0.75–2%, PEG BREAK &gt;2%).
Paper ledger is paper only — no real trades.</p>
<table><tr><th>Asset</th><th>RWA reference</th><th>Issuer token</th><th>Price</th><th>Premium</th><th>Grade</th><th>Solana mint (xStocks)</th></tr>
{''.join(rows)}
</table>
<h2>Paper ledger</h2>
<p>Open windows: {ledger['open_count']} · Closed windows: {ledger['closed_count']} ·
Total closed paper P&amp;L (US$1,000 notional): ${ledger['total_closed_paper_pnl_usd']:,.2f}</p>
<p class="meta">Scores, grades and paper-ledger entries are PegWatch's own computations, not CoinGecko fields.
Solana onchain depth requires a CoinGecko API key; without one the agent marks it unavailable rather than guessing.</p>
</body></html>
"""


def write_outputs(scan: dict, data_dir: str) -> dict[str, str]:
    briefing = render_briefing(scan)
    dashboard = render_dashboard(scan)
    briefing_path = os.path.join(data_dir, "briefing.md")
    dashboard_path = os.path.join(data_dir, "dashboard.html")
    with open(briefing_path, "w", encoding="utf-8") as fh:
        fh.write(briefing)
    with open(dashboard_path, "w", encoding="utf-8") as fh:
        fh.write(dashboard)
    return {"briefing": briefing_path, "dashboard": dashboard_path}


def load_latest_scan(data_dir: str) -> dict:
    path = os.path.join(data_dir, "latest_scan.json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
