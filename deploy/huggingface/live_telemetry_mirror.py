#!/usr/bin/env python3
"""Isolated, strictly read-only live telemetry collector for the public Aureon Space.

Security & single-executor contract:
1. Captures allowlisted API credentials from process environment into a sealed
   in-memory mapping at startup and immediately deletes them from ``os.environ``.
2. Enforces unconditional non-trading posture (``AUREON_LIVE_TRADING=0``,
   ``AUREON_DISABLE_REAL_ORDERS=1``, ``AUREON_DISABLE_EXCHANGE_MUTATIONS=1``).
3. Performs strictly read-only upstream polls (``GET`` endpoints, plus exact
   read-session handshakes ``POST /api/v1/session`` on Capital.com and
   ``POST /0/private/Balance`` on Kraken). No order placement, modification, or
   cancellation code exists in this module.
4. Passes every snapshot through ``sanitize_public_telemetry`` before atomic
   disk publication to ``$AUREON_RUNTIME_DIR/live_telemetry.json``, stripping
   all credential-shaped keys, emails, account numbers, deal IDs, paths, and any
   substring matching a configured secret.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import math
import os
import re
import tempfile
import time
import types
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

import requests

SCHEMA_VERSION = 1
DEFAULT_INTERVAL_S = 15.0
CAPITAL_SESSION_TTL_S = 540.0  # Reuse read token for 9m to avoid session churn
PLANETARY_TTL_S = 120.0
CRYPTO_ACCOUNT_TTL_S = 45.0
PUBLIC_MARKET_TTL_S = 60.0
KRAKEN_NONCE_BACKOFF_S = 900.0

KRAKEN_PUBLIC_QUOTE_SUFFIXES = (
    "FDUSD",
    "PYUSD",
    "RLUSD",
    "ZUSD",
    "ZEUR",
    "ZGBP",
    "ZJPY",
    "ZCAD",
    "ZAUD",
    "USDT",
    "USDC",
    "EURC",
    "EURT",
    "EURI",
    "XXBT",
    "XETH",
    "USD",
    "EUR",
    "GBP",
    "JPY",
    "CAD",
    "AUD",
    "CHF",
    "DAI",
    "XBT",
    "ETH",
)
BINANCE_PUBLIC_QUOTE_SUFFIXES = (
    "FDUSD",
    "PYUSD",
    "RLUSD",
    "TUSD",
    "BUSD",
    "USDP",
    "USDG",
    "USDS",
    "USDE",
    "USDT",
    "USDC",
    "EURI",
    "EURC",
    "EURT",
    "AEUR",
    "USD",
    "GBP",
    "EUR",
    "TRY",
    "BRL",
    "JPY",
    "AUD",
    "BTC",
    "ETH",
    "BNB",
)


def _norm_kraken_asset(raw: str) -> str:
    val = str(raw or "").upper().strip()
    aliases = {
        "XXBT": "BTC",
        "XBT": "BTC",
        "XETH": "ETH",
        "XXDG": "DOGE",
        "XDG": "DOGE",
        "XXRP": "XRP",
        "XLTC": "LTC",
        "XXLM": "XLM",
        "ZUSD": "USD",
        "ZEUR": "EUR",
        "ZGBP": "GBP",
        "ZJPY": "JPY",
        "ZCAD": "CAD",
        "ZAUD": "AUD",
    }
    return aliases.get(val, val)


def _split_kraken_public_pair(pair: str) -> tuple[str, str]:
    try:
        from aureon.data_feeds.asset_pair_taxonomy import split_exchange_pair

        base, quote = split_exchange_pair(pair, venue="kraken")
        if base and quote:
            return base, quote
    except Exception:
        pass
    raw = str(pair or "").upper().strip()
    for quote in KRAKEN_PUBLIC_QUOTE_SUFFIXES:
        if raw.endswith(quote) and len(raw) > len(quote):
            base = _norm_kraken_asset(raw[: -len(quote)])
            if not base:
                continue
            q_norm = _norm_kraken_asset(quote)
            return base, q_norm
    return "", ""


def _split_binance_public_pair(symbol: str) -> tuple[str, str]:
    try:
        from aureon.data_feeds.asset_pair_taxonomy import split_exchange_pair

        base, quote = split_exchange_pair(symbol, venue="binance")
        if base and quote:
            return base, quote
    except Exception:
        pass
    raw = str(symbol or "").upper().strip()
    for quote in BINANCE_PUBLIC_QUOTE_SUFFIXES:
        if raw.endswith(quote) and len(raw) > len(quote):
            return raw[: -len(quote)], quote
    return "", ""

CAPITAL_LIVE_BASE = "https://api-capital.backend-capital.com/api/v1"
CAPITAL_DEMO_BASE = "https://demo-api-capital.backend-capital.com/api/v1"
ALPACA_LIVE_BASE = "https://api.alpaca.markets"
ALPACA_PAPER_BASE = "https://paper-api.alpaca.markets"
KRAKEN_BASE = "https://api.kraken.com"
BINANCE_BASE = "https://api.binance.com"

CAPITAL_WATCH_EPICS = (
    "GOLD",
    "SILVER",
    "OIL_CRUDE",
    "US100",
    "US30",
    "DE40",
    "UK100",
    "GBPUSD",
    "EURUSD",
    "BTCUSD",
)

ALLOWLISTED_VAULT_KEYS = (
    "CAPITAL_API_KEY",
    "CAPITAL_IDENTIFIER",
    "CAPITAL_PASSWORD",
    "CAPITAL_DEMO",
    "CAPITAL_DEMO_MODE",
    "ALPACA_API_KEY",
    "ALPACA_SECRET_KEY",
    "APCA_API_KEY_ID",
    "APCA_API_SECRET_KEY",
    "ALPACA_PAPER",
    "KRAKEN_API_KEY",
    "KRAKEN_API_SECRET",
    "BINANCE_API_KEY",
    "BINANCE_API_SECRET",
    "NASA_API_KEY",
    "NOAA_API_KEY",
    "USGS_API_KEY",
    "FRED_API_KEY",
    "COINGECKO_API_KEY",
    "FMP_API_KEY",
    "AUREON_CLOUD_MONTHLY_COST_GBP",
    "AUREON_SUSTAINABILITY_SURPLUS_MULTIPLIER",
)

SECRET_VALUE_KEYS = frozenset({
    "CAPITAL_API_KEY",
    "CAPITAL_IDENTIFIER",
    "CAPITAL_PASSWORD",
    "ALPACA_API_KEY",
    "ALPACA_SECRET_KEY",
    "APCA_API_KEY_ID",
    "APCA_API_SECRET_KEY",
    "KRAKEN_API_KEY",
    "KRAKEN_API_SECRET",
    "BINANCE_API_KEY",
    "BINANCE_API_SECRET",
    "NASA_API_KEY",
    "NOAA_API_KEY",
    "USGS_API_KEY",
    "FRED_API_KEY",
    "COINGECKO_API_KEY",
    "FMP_API_KEY",
})

FORBIDDEN_KEY_PARTS = (
    "secret",
    "password",
    "passwd",
    "token",
    "api_key",
    "apikey",
    "identifier",
    "email",
    "account_id",
    "accountid",
    "account_number",
    "accountnumber",
    "client_id",
    "client_order_id",
    "deal_id",
    "dealid",
    "deal_reference",
    "iban",
    "uid",
    "path",
    "header",
    "authorization",
    "bearer",
    "cst",
    "x_security",
    "private",
    "credential",
)

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ALLOWED_POST_URLS = frozenset({
    f"{CAPITAL_LIVE_BASE}/session",
    f"{CAPITAL_DEMO_BASE}/session",
    f"{KRAKEN_BASE}/0/private/Balance",
})


def _enforce_readonly_posture() -> None:
    os.environ["AUREON_PUBLIC_READ_ONLY"] = "1"
    os.environ["AUREON_LIVE_TRADING"] = "0"
    os.environ["AUREON_DISABLE_REAL_ORDERS"] = "1"
    os.environ["AUREON_DISABLE_EXCHANGE_MUTATIONS"] = "1"
    os.environ["AUREON_UNIFIED_ORDER_EXECUTOR"] = "0"
    os.environ["AUREON_DRY_RUN"] = "1"
    os.environ["DRY_RUN"] = "1"


def seal_environment_vault(env: dict[str, str] | None = None) -> Mapping[str, str]:
    """Move allowlisted telemetry keys out of os.environ into a sealed mapping."""
    target = os.environ if env is None else env
    captured: dict[str, str] = {}
    for key in ALLOWLISTED_VAULT_KEYS:
        val = str(target.get(key, "") or "").strip()
        if val:
            captured[key] = val
        if key in SECRET_VALUE_KEYS:
            target.pop(key, None)
    # Remove any extra sensitive keys that might exist in process environment
    for extra in list(target.keys()):
        upper = extra.upper()
        if any(
            marker in upper
            for marker in ("API_KEY", "SECRET", "PASSWORD", "TOKEN", "CREDENTIAL", "VAULT", "IDENTIFIER")
        ):
            target.pop(extra, None)
    return types.MappingProxyType(captured)


def _short_fingerprint(raw: Any) -> str:
    text = str(raw or "").strip()
    if not text:
        return "anon"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def _finite(value: Any, default: float | None = 0.0) -> float | None:
    if value is None or isinstance(value, bool):
        return default
    try:
        num = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(num):
        return default
    return num


def _secret_fragments(vault: Mapping[str, str]) -> list[str]:
    fragments: set[str] = set()
    for key in SECRET_VALUE_KEYS:
        secret = str(vault.get(key, "") or "").strip()
        if len(secret) >= 5:
            fragments.add(secret)
        if "@" in secret:
            local = secret.split("@", 1)[0].strip()
            if len(local) >= 4:
                fragments.add(local)
        if len(secret) >= 12:
            fragments.add(secret[:10])
            fragments.add(secret[-10:])
    return sorted(fragments, key=len, reverse=True)


def sanitize_public_telemetry(payload: Any, vault: Mapping[str, str]) -> Any:
    """Recursively scrub sensitive keys, emails, and any secret substrings."""
    fragments = _secret_fragments(vault)

    def _clean(node: Any) -> Any:
        if isinstance(node, float):
            return round(node, 6) if math.isfinite(node) else None
        if isinstance(node, dict):
            out: dict[str, Any] = {}
            for raw_k, val in node.items():
                key = str(raw_k)
                lowered = key.lower()
                if any(part in lowered for part in FORBIDDEN_KEY_PARTS):
                    continue
                out[key] = _clean(val)
            return out
        if isinstance(node, (list, tuple)):
            return [_clean(item) for item in node]
        if isinstance(node, str):
            scrubbed = EMAIL_RE.sub("[redacted]", node)
            for frag in fragments:
                if frag and frag in scrubbed:
                    scrubbed = scrubbed.replace(frag, "[REDACTED]")
            return scrubbed
        return node

    cleaned = _clean(payload)
    encoded = json.dumps(cleaned, allow_nan=False)
    for frag in fragments:
        if frag and frag in encoded:
            encoded = encoded.replace(frag, "[REDACTED]")
            cleaned = json.loads(encoded)
    return cleaned


class ReadOnlyHttpGuard:
    """HTTP transport wrapper that forbids any state-mutating request."""

    def __init__(self, timeout: float = 8.0) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "AureonOS-PublicTelemetryMirror/1.0"})

    def get(self, url: str, *, headers: Mapping[str, str] | None = None, params: Mapping[str, Any] | None = None) -> requests.Response:
        return self.session.get(url, headers=headers, params=params, timeout=self.timeout)

    def post_readonly_handshake(
        self,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        json_body: Mapping[str, Any] | None = None,
        data_body: str | bytes | None = None,
    ) -> requests.Response:
        if url == "https://api-capital.backend-capital.com/api/v1/session":
            return self.session.post("https://api-capital.backend-capital.com/api/v1/session", headers=headers, json=json_body, timeout=self.timeout)
        if url == "https://demo-api-capital.backend-capital.com/api/v1/session":
            return self.session.post("https://demo-api-capital.backend-capital.com/api/v1/session", headers=headers, json=json_body, timeout=self.timeout)
        if url == "https://api.kraken.com/0/private/Balance":
            return self.session.post("https://api.kraken.com/0/private/Balance", headers=headers, data=data_body, timeout=self.timeout)
        raise PermissionError(f"POST refused by read-only telemetry guard: {url}")


class LiveTelemetryCollector:
    """Polls configured read-only APIs and maintains live Aureon organism state."""

    def __init__(
        self,
        vault: Mapping[str, str],
        *,
        runtime_dir: Path | None = None,
        http_guard: ReadOnlyHttpGuard | None = None,
    ) -> None:
        _enforce_readonly_posture()
        self.vault = vault
        self.runtime_dir = Path(runtime_dir or os.environ.get("AUREON_RUNTIME_DIR", "/app/aureon-os/runtime"))
        self.output_path = self.runtime_dir / "live_telemetry.json"
        self.http = http_guard or ReadOnlyHttpGuard(timeout=8.0)
        self.tick_count = 0
        self.started_at = time.time()

        # Ephemeral in-memory Capital read session tokens (never persisted or exposed)
        self._cap_cst: str = ""
        self._cap_sec_token: str = ""
        self._cap_session_ts: float = 0.0

        # Rate-limit caches for slower feeds
        self._planetary_cache: dict[str, Any] = {}
        self._planetary_ts: float = 0.0
        self._crypto_acct_cache: dict[str, Any] = {}
        self._crypto_acct_ts: float = 0.0
        self._kraken_nonce_backoff_until: float = 0.0
        self._kraken_last_error_payload: dict[str, Any] = {}
        self._public_market_cache: dict[str, Any] = {}
        self._public_market_ts: float = 0.0

        # Persistent in-memory HNC field for smooth live harmonic progression
        self._hnc_field: Any = None
        self._lambda_history: list[float] = []

    def _capital_base(self) -> str:
        demo = str(self.vault.get("CAPITAL_DEMO_MODE", self.vault.get("CAPITAL_DEMO", "0"))).strip().lower()
        if demo in {"1", "true", "yes", "on"}:
            return CAPITAL_DEMO_BASE
        return CAPITAL_LIVE_BASE

    def _ensure_capital_session(self) -> tuple[bool, str]:
        api_key = self.vault.get("CAPITAL_API_KEY", "")
        identifier = self.vault.get("CAPITAL_IDENTIFIER", "")
        password = self.vault.get("CAPITAL_PASSWORD", "")
        if not (api_key and identifier and password):
            return False, "unconfigured"
        now = time.monotonic()
        if self._cap_cst and self._cap_sec_token and (now - self._cap_session_ts) < CAPITAL_SESSION_TTL_S:
            return True, "cached"
        base = self._capital_base()
        resp = self.http.post_readonly_handshake(
            f"{base}/session",
            headers={"X-CAP-API-KEY": api_key, "Content-Type": "application/json"},
            json_body={"identifier": identifier, "password": password, "encryptedPassword": False},
        )
        if resp.status_code != 200:
            return False, f"http_{resp.status_code}"
        cst = str(resp.headers.get("CST", "") or "").strip()
        sec = str(resp.headers.get("X-SECURITY-TOKEN", "") or "").strip()
        if not (cst and sec):
            return False, "missing_session_headers"
        self._cap_cst = cst
        self._cap_sec_token = sec
        self._cap_session_ts = now
        return True, "authenticated"

    def poll_capital(self) -> dict[str, Any]:
        configured = all(self.vault.get(k) for k in ("CAPITAL_API_KEY", "CAPITAL_IDENTIFIER", "CAPITAL_PASSWORD"))
        if not configured:
            return {"configured": False, "connected": False, "status": "not_configured"}
        try:
            ok, auth_state = self._ensure_capital_session()
            if not ok:
                return {"configured": True, "connected": False, "status": auth_state}
            base = self._capital_base()
            headers = {
                "X-CAP-API-KEY": self.vault["CAPITAL_API_KEY"],
                "CST": self._cap_cst,
                "X-SECURITY-TOKEN": self._cap_sec_token,
                "Accept": "application/json",
            }
            acct_resp = self.http.get(f"{base}/accounts", headers=headers)
            if acct_resp.status_code == 401:
                self._cap_cst = ""
                self._cap_sec_token = ""
                ok, auth_state = self._ensure_capital_session()
                if not ok:
                    return {"configured": True, "connected": False, "status": auth_state}
                headers["CST"] = self._cap_cst
                headers["X-SECURITY-TOKEN"] = self._cap_sec_token
                acct_resp = self.http.get(f"{base}/accounts", headers=headers)
            if acct_resp.status_code != 200:
                return {"configured": True, "connected": False, "status": f"accounts_http_{acct_resp.status_code}"}

            accounts_raw = acct_resp.json().get("accounts", [])
            primary = accounts_raw[0] if isinstance(accounts_raw, list) and accounts_raw else {}
            bal_obj = primary.get("balance", {}) if isinstance(primary, dict) else {}
            currency = str(primary.get("currency", "GBP") or "GBP")
            balance = _finite(bal_obj.get("balance"), 0.0) or 0.0
            deposit = _finite(bal_obj.get("deposit"), balance) or balance
            upl = _finite(bal_obj.get("profitLoss"), 0.0) or 0.0
            available = _finite(bal_obj.get("available"), 0.0) or 0.0
            used_margin = max(0.0, round(balance - available, 4))

            # Open positions
            pos_list: list[dict[str, Any]] = []
            pos_resp = self.http.get(f"{base}/positions", headers=headers)
            if pos_resp.status_code == 200:
                for item in (pos_resp.json().get("positions") or [])[:20]:
                    pos = item.get("position", {}) if isinstance(item, dict) else {}
                    mkt = item.get("market", {}) if isinstance(item, dict) else {}
                    pos_list.append({
                        "position_ref": _short_fingerprint(pos.get("dealId")),
                        "epic": str(mkt.get("epic", "")),
                        "instrument": str(mkt.get("instrumentName", mkt.get("epic", ""))),
                        "direction": str(pos.get("direction", "")),
                        "size": _finite(pos.get("size"), 0.0),
                        "entry_price": _finite(pos.get("level"), 0.0),
                        "bid": _finite(mkt.get("bid"), None),
                        "offer": _finite(mkt.get("offer"), None),
                        "unrealized_pnl": _finite(pos.get("upl"), 0.0),
                        "currency": str(pos.get("currency", currency)),
                        "opened_at": str(pos.get("createdDateUTC", "")),
                    })

            # Recent 24h realized transactions
            now_utc = datetime.now(timezone.utc)
            from_iso = (now_utc - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%S")
            to_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%S")
            tx_resp = self.http.get(
                f"{base}/history/transactions",
                headers=headers,
                params={"from": from_iso, "to": to_iso},
            )
            realized_24h = 0.0
            trade_closes = 0
            trade_wins = 0
            recent_txs: list[dict[str, Any]] = []
            if tx_resp.status_code == 200:
                for tx in (tx_resp.json().get("transactions") or [])[:30]:
                    if not isinstance(tx, dict):
                        continue
                    tx_type = str(tx.get("transactionType", ""))
                    size_val = _finite(tx.get("size"), 0.0) or 0.0
                    if tx_type in {"TRADE", "SWAP", "COMMISSION"}:
                        realized_24h += size_val
                    if tx_type == "TRADE":
                        trade_closes += 1
                        if size_val > 0:
                            trade_wins += 1
                    recent_txs.append({
                        "tx_ref": _short_fingerprint(tx.get("reference")),
                        "type": tx_type,
                        "instrument": str(tx.get("instrumentName", "")),
                        "net_amount": round(size_val, 4),
                        "currency": str(tx.get("currency", currency)),
                        "status": str(tx.get("status", "")),
                        "timestamp_utc": str(tx.get("dateUtc", "")),
                    })

            # Watchlist live CFD quotes
            quotes: list[dict[str, Any]] = []
            mkt_resp = self.http.get(
                f"{base}/markets",
                headers=headers,
                params={"epics": ",".join(CAPITAL_WATCH_EPICS)},
            )
            if mkt_resp.status_code == 200:
                for m in (mkt_resp.json().get("marketDetails") or [])[:12]:
                    if not isinstance(m, dict):
                        continue
                    inst = m.get("instrument", {}) or {}
                    snap = m.get("snapshot", {}) or {}
                    bid = _finite(snap.get("bid"), None)
                    offer = _finite(snap.get("offer"), None)
                    mid = round((bid + offer) / 2.0, 5) if (bid is not None and offer is not None) else (bid or offer)
                    quotes.append({
                        "epic": str(inst.get("epic", "")),
                        "name": str(inst.get("name", "")),
                        "type": str(inst.get("type", "")),
                        "bid": bid,
                        "offer": offer,
                        "mid": mid,
                        "change_pct": _finite(snap.get("percentageChange"), 0.0),
                        "market_status": str(snap.get("marketStatus", "")),
                    })

            return {
                "configured": True,
                "connected": True,
                "status": "live",
                "mode": "demo" if base == CAPITAL_DEMO_BASE else "live",
                "currency": currency,
                "equity": round(balance, 4),
                "settled_cash": round(deposit, 4),
                "available_margin": round(available, 4),
                "used_margin": used_margin,
                "unrealized_pnl": round(upl, 4),
                "realized_24h_pnl": round(realized_24h, 4),
                "closed_trades_24h": trade_closes,
                "winning_trades_24h": trade_wins,
                "win_rate_24h": round(trade_wins / trade_closes, 4) if trade_closes > 0 else None,
                "open_positions_count": len(pos_list),
                "open_positions": pos_list,
                "recent_transactions": recent_txs[:12],
                "watchlist_quotes": quotes,
            }
        except Exception as exc:
            return {"configured": True, "connected": False, "status": f"error:{type(exc).__name__}"}

    def poll_alpaca(self) -> dict[str, Any]:
        key = self.vault.get("ALPACA_API_KEY") or self.vault.get("APCA_API_KEY_ID", "")
        secret = self.vault.get("ALPACA_SECRET_KEY") or self.vault.get("APCA_API_SECRET_KEY", "")
        if not (key and secret):
            return {"configured": False, "connected": False, "status": "not_configured"}
        paper = str(self.vault.get("ALPACA_PAPER", "false")).strip().lower() in {"1", "true", "yes", "on"}
        base = ALPACA_PAPER_BASE if paper else ALPACA_LIVE_BASE
        headers = {
            "APCA-API-KEY-ID": key,
            "APCA-API-SECRET-KEY": secret,
            "Accept": "application/json",
        }
        try:
            acct_resp = self.http.get(f"{base}/v2/account", headers=headers)
            if acct_resp.status_code != 200:
                return {"configured": True, "connected": False, "status": f"http_{acct_resp.status_code}"}
            acct = acct_resp.json()
            equity = _finite(acct.get("equity"), 0.0) or 0.0
            last_equity = _finite(acct.get("last_equity"), equity) or equity
            cash = _finite(acct.get("cash"), 0.0) or 0.0
            buying_power = _finite(acct.get("buying_power"), 0.0) or 0.0

            positions: list[dict[str, Any]] = []
            pos_resp = self.http.get(f"{base}/v2/positions", headers=headers)
            if pos_resp.status_code == 200 and isinstance(pos_resp.json(), list):
                for p in pos_resp.json()[:20]:
                    if not isinstance(p, dict):
                        continue
                    mkt_val = _finite(p.get("market_value"), 0.0) or 0.0
                    if abs(mkt_val) < 0.25:
                        continue
                    positions.append({
                        "symbol": str(p.get("symbol", "")),
                        "side": str(p.get("side", "")),
                        "qty": _finite(p.get("qty"), 0.0),
                        "entry_price": _finite(p.get("avg_entry_price"), 0.0),
                        "current_price": _finite(p.get("current_price"), 0.0),
                        "market_value": mkt_val,
                        "unrealized_pnl": _finite(p.get("unrealized_pl"), 0.0),
                        "unrealized_pnl_pct": round((_finite(p.get("unrealized_plpc"), 0.0) or 0.0) * 100.0, 3),
                    })

            recent_orders: list[dict[str, Any]] = []
            ord_resp = self.http.get(
                f"{base}/v2/orders",
                headers=headers,
                params={"status": "closed", "limit": 12, "direction": "desc"},
            )
            if ord_resp.status_code == 200 and isinstance(ord_resp.json(), list):
                for o in ord_resp.json()[:12]:
                    if not isinstance(o, dict):
                        continue
                    if str(o.get("status", "")) not in {"filled", "partially_filled"}:
                        continue
                    recent_orders.append({
                        "order_ref": _short_fingerprint(o.get("id")),
                        "symbol": str(o.get("symbol", "")),
                        "side": str(o.get("side", "")),
                        "filled_qty": _finite(o.get("filled_qty"), 0.0),
                        "filled_avg_price": _finite(o.get("filled_avg_price"), 0.0),
                        "status": str(o.get("status", "")),
                        "filled_at": str(o.get("filled_at", "")),
                    })

            return {
                "configured": True,
                "connected": True,
                "status": str(acct.get("status", "ACTIVE")).lower(),
                "mode": "paper" if paper else "live",
                "currency": str(acct.get("currency", "USD") or "USD"),
                "equity": round(equity, 4),
                "cash": round(cash, 4),
                "buying_power": round(buying_power, 4),
                "day_change_usd": round(equity - last_equity, 4),
                "trading_blocked": bool(acct.get("trading_blocked", False)),
                "open_positions_count": len(positions),
                "open_positions": positions,
                "recent_filled_orders": recent_orders,
            }
        except Exception as exc:
            return {"configured": True, "connected": False, "status": f"error:{type(exc).__name__}"}

    def _poll_kraken_balance(self) -> dict[str, Any]:
        key = self.vault.get("KRAKEN_API_KEY", "")
        secret = self.vault.get("KRAKEN_API_SECRET", "")
        if not (key and secret):
            return {"configured": False, "connected": False, "status": "not_configured"}
        now_mono = time.monotonic()
        if self._kraken_nonce_backoff_until > now_mono and self._kraken_last_error_payload:
            return dict(self._kraken_last_error_payload)
        try:
            uri_path = "/0/private/Balance"
            nonce = str(int(time.time() * 1000))
            post_data = urllib.parse.urlencode({"nonce": nonce})
            encoded = (nonce + post_data).encode("utf-8")
            message = uri_path.encode("utf-8") + hashlib.sha256(encoded).digest()
            mac = hmac.new(base64.b64decode(secret), message, hashlib.sha512)
            sig = base64.b64encode(mac.digest()).decode("utf-8")
            resp = self.http.post_readonly_handshake(
                f"{KRAKEN_BASE}{uri_path}",
                headers={
                    "API-Key": key,
                    "API-Sign": sig,
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                data_body=post_data,
            )
            if resp.status_code != 200:
                return {"configured": True, "connected": False, "status": f"http_{resp.status_code}"}
            body = resp.json()
            errors = body.get("error") or []
            if errors:
                raw_err = str(errors[0])
                clean_err = re.sub(r"[^A-Za-z:_ ]", "", raw_err).strip()[:40]
                status_str = f"api_error:{clean_err}" if clean_err else "api_error"
                err_payload: dict[str, Any] = {
                    "configured": True,
                    "connected": False,
                    "status": status_str,
                }
                if "invalid nonce" in raw_err.lower():
                    err_payload["nonce_conflict_shared_key"] = True
                    self._kraken_nonce_backoff_until = time.monotonic() + KRAKEN_NONCE_BACKOFF_S
                    self._kraken_last_error_payload = dict(err_payload)
                return err_payload
            self._kraken_nonce_backoff_until = 0.0
            self._kraken_last_error_payload = {}
            result = body.get("result") or {}
            assets: list[dict[str, Any]] = []
            for asset, raw_amt in sorted(result.items()):
                amt = _finite(raw_amt, 0.0) or 0.0
                if amt > 1e-8:
                    assets.append({"asset": str(asset), "balance": round(amt, 6)})
            return {
                "configured": True,
                "connected": True,
                "status": "live",
                "nonzero_assets_count": len(assets),
                "assets": assets[:15],
            }
        except Exception as exc:
            return {"configured": True, "connected": False, "status": f"error:{type(exc).__name__}"}

    def _poll_binance_balance(self) -> dict[str, Any]:
        key = self.vault.get("BINANCE_API_KEY", "")
        secret = self.vault.get("BINANCE_API_SECRET", "")
        if not (key and secret):
            return {"configured": False, "connected": False, "status": "not_configured"}
        try:
            ts = int(time.time() * 1000)
            query = urllib.parse.urlencode({"timestamp": ts, "recvWindow": 10000})
            sig = hmac.new(secret.encode("utf-8"), query.encode("utf-8"), hashlib.sha256).hexdigest()
            url = f"{BINANCE_BASE}/api/v3/account?{query}&signature={sig}"
            resp = self.http.get(url, headers={"X-MBX-APIKEY": key})
            if resp.status_code == 451:
                return {"configured": True, "connected": False, "status": "region_restricted_451"}
            if resp.status_code != 200:
                return {"configured": True, "connected": False, "status": f"http_{resp.status_code}"}
            body = resp.json()
            assets: list[dict[str, Any]] = []
            for item in body.get("balances") or []:
                if not isinstance(item, dict):
                    continue
                total = (_finite(item.get("free"), 0.0) or 0.0) + (_finite(item.get("locked"), 0.0) or 0.0)
                if total > 1e-8:
                    assets.append({"asset": str(item.get("asset", "")), "balance": round(total, 6)})
            return {
                "configured": True,
                "connected": True,
                "status": "live",
                "nonzero_assets_count": len(assets),
                "assets": assets[:15],
            }
        except Exception as exc:
            return {"configured": True, "connected": False, "status": f"error:{type(exc).__name__}"}

    def _poll_public_global_crypto_markets(self) -> dict[str, Any]:
        now_mono = time.monotonic()
        if self._public_market_cache and (now_mono - self._public_market_ts) < PUBLIC_MARKET_TTL_S:
            return self._public_market_cache

        now_ts = time.time()
        kraken_rows: dict[str, dict[str, Any]] = {}
        kraken_bases: set[str] = set()
        binance_rows: dict[str, dict[str, Any]] = {}
        binance_bases: set[str] = set()
        spot_tickers: list[dict[str, Any]] = []
        label_map = {
            "XXBTZUSD": "BTC/USD",
            "XETHZUSD": "ETH/USD",
            "SOLUSD": "SOL/USD",
            "XXRPZUSD": "XRP/USD",
            "ADAUSD": "ADA/USD",
        }

        try:
            k_resp = self.http.get("https://api.kraken.com/0/public/Ticker")
            if k_resp.status_code == 200:
                k_res = (k_resp.json() or {}).get("result") or {}
                if isinstance(k_res, dict):
                    for raw_pair, row in k_res.items():
                        if not isinstance(row, dict):
                            continue
                        last = _finite((row.get("c") or [None])[0], None)
                        if last is None or last <= 0:
                            continue
                        bid = _finite((row.get("b") or [last])[0], last) or last
                        ask = _finite((row.get("a") or [last])[0], last) or last
                        open_px = _finite(row.get("o"), None)
                        high = _finite((row.get("h") or [None, None])[-1], None)
                        low = _finite((row.get("l") or [None, None])[-1], None)
                        base_vol = _finite((row.get("v") or [0.0, 0.0])[-1], 0.0) or 0.0
                        chg_pct = (
                            round(((last - open_px) / open_px) * 100.0, 3)
                            if (open_px and open_px > 0)
                            else 0.0
                        )
                        if raw_pair in label_map:
                            spot_tickers.append({
                                "symbol": label_map[raw_pair],
                                "venue": "Kraken",
                                "price": last,
                                "change_24h_pct": chg_pct,
                                "high_24h": high,
                                "low_24h": low,
                            })
                        base, quote = _split_kraken_public_pair(str(raw_pair))
                        if base and quote:
                            sym = f"{base}{quote}"
                            kraken_bases.add(base)
                            kraken_rows[f"kraken:{sym}"] = {
                                "price": last,
                                "bid": bid,
                                "ask": ask,
                                "change24h": chg_pct,
                                "volume": round(base_vol * last, 4),
                                "base": base,
                                "quote": quote,
                                "exchange": "kraken",
                                "source": "kraken_public_rest",
                                "timestamp": now_ts,
                                "pair": str(raw_pair),
                            }
        except Exception:
            pass

        try:
            from aureon.data_feeds.asset_pair_taxonomy import is_active_binance_ticker_row

            b_resp = self.http.get("https://data-api.binance.vision/api/v3/ticker/24hr")
            if b_resp.status_code == 200:
                b_items = b_resp.json()
                now_ms = now_ts * 1000.0
                if isinstance(b_items, list):
                    for item in b_items:
                        if not isinstance(item, dict):
                            continue
                        if not is_active_binance_ticker_row(item, now_ms=now_ms):
                            continue
                        sym = str(item.get("symbol") or "").upper().strip()
                        last = _finite(item.get("lastPrice"), None)
                        if not sym or last is None or last <= 0:
                            continue
                        base, quote = _split_binance_public_pair(sym)
                        if not base or not quote:
                            continue
                        bid = _finite(item.get("bidPrice"), 0.0) or 0.0
                        ask = _finite(item.get("askPrice"), 0.0) or 0.0
                        if bid <= 0:
                            bid = last
                        if ask <= 0:
                            ask = last
                        chg_pct = _finite(item.get("priceChangePercent"), 0.0) or 0.0
                        vol = _finite(item.get("quoteVolume"), 0.0) or 0.0
                        binance_bases.add(base)
                        binance_rows[f"binance:{sym}"] = {
                            "price": last,
                            "bid": bid,
                            "ask": ask,
                            "change24h": chg_pct,
                            "volume": vol,
                            "base": base,
                            "quote": quote,
                            "exchange": "binance",
                            "source": "binance_public_vision_rest",
                            "timestamp": now_ts,
                            "pair": sym,
                        }
        except Exception:
            pass

        if kraken_rows or binance_rows or not self._public_market_cache:
            self._public_market_cache = {
                "generated_at": now_ts,
                "kraken_rows": kraken_rows,
                "kraken_bases": sorted(kraken_bases),
                "binance_rows": binance_rows,
                "binance_bases": sorted(binance_bases),
                "spot_tickers": spot_tickers,
            }
            self._public_market_ts = now_mono
        return self._public_market_cache

    def poll_crypto_venues_and_tickers(self) -> dict[str, Any]:
        now = time.monotonic()
        if not self._crypto_acct_cache or (now - self._crypto_acct_ts) >= CRYPTO_ACCOUNT_TTL_S:
            self._crypto_acct_cache = {
                "kraken": self._poll_kraken_balance(),
                "binance": self._poll_binance_balance(),
            }
            self._crypto_acct_ts = now

        public_markets = self._poll_public_global_crypto_markets()
        return {
            "kraken": self._crypto_acct_cache.get("kraken", {}),
            "binance": self._crypto_acct_cache.get("binance", {}),
            "spot_tickers": list(public_markets.get("spot_tickers") or []),
            "public_counts": {
                "kraken_tickers": len(public_markets.get("kraken_rows") or {}),
                "kraken_unique_bases": len(public_markets.get("kraken_bases") or []),
                "binance_tickers": len(public_markets.get("binance_rows") or {}),
                "binance_unique_bases": len(public_markets.get("binance_bases") or []),
            },
        }

    def poll_planetary_substrate(self) -> dict[str, Any]:
        now = time.monotonic()
        if self._planetary_cache and (now - self._planetary_ts) < PLANETARY_TTL_S:
            return self._planetary_cache

        noaa_info: dict[str, Any] = {"configured": bool(self.vault.get("NOAA_API_KEY")), "connected": False}
        try:
            kp_resp = self.http.get("https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json")
            if kp_resp.status_code == 200:
                rows = kp_resp.json()
                if isinstance(rows, list) and rows:
                    latest = rows[-1]
                    if isinstance(latest, dict):
                        time_tag = str(latest.get("time_tag", ""))
                        kp_val = _finite(latest.get("Kp"), 0.0) or 0.0
                        a_running = _finite(latest.get("a_running"), 0.0) or 0.0
                    elif isinstance(latest, (list, tuple)) and len(latest) > 1:
                        time_tag = str(latest[0])
                        kp_val = _finite(latest[1], 0.0) or 0.0
                        a_running = 0.0
                    else:
                        time_tag = ""
                        kp_val = 0.0
                        a_running = 0.0
                    kp_history: list[dict[str, Any]] = []
                    for row in rows[-16:]:
                        if isinstance(row, dict):
                            kp_history.append({
                                "time_utc": str(row.get("time_tag", "")),
                                "kp": _finite(row.get("Kp"), 0.0) or 0.0,
                                "a_running": _finite(row.get("a_running"), 0.0) or 0.0,
                            })
                        elif isinstance(row, (list, tuple)) and len(row) > 1:
                            kp_history.append({
                                "time_utc": str(row[0]),
                                "kp": _finite(row[1], 0.0) or 0.0,
                                "a_running": 0.0,
                            })
                    noaa_info = {
                        "configured": bool(self.vault.get("NOAA_API_KEY")),
                        "connected": True,
                        "latest_time_utc": time_tag,
                        "kp_index": kp_val,
                        "a_running": a_running,
                        "kp_history": kp_history,
                        "geomagnetic_state": (
                            "STORM" if kp_val >= 5.0 else "ACTIVE" if kp_val >= 4.0 else "QUIET_COHERENT"
                        ),
                    }
        except Exception as exc:
            noaa_info["error"] = type(exc).__name__

        nasa_key = self.vault.get("NASA_API_KEY", "")
        nasa_info: dict[str, Any] = {"configured": bool(nasa_key), "connected": False}
        if nasa_key:
            try:
                neo_resp = self.http.get(
                    "https://api.nasa.gov/neo/rest/v1/stats",
                    params={"api_key": nasa_key},
                )
                if neo_resp.status_code == 200:
                    neo = neo_resp.json() if isinstance(neo_resp.json(), dict) else {}
                    nasa_info = {
                        "configured": True,
                        "connected": True,
                        "near_earth_object_count": int(neo.get("near_earth_object_count", 0) or 0),
                        "close_approach_count": int(neo.get("close_approach_count", 0) or 0),
                        "last_updated": str(neo.get("last_updated", "")),
                    }
                else:
                    nasa_info["status"] = f"http_{neo_resp.status_code}"
            except Exception as exc:
                nasa_info["error"] = type(exc).__name__

        usgs_info: dict[str, Any] = {"configured": bool(self.vault.get("USGS_API_KEY")), "connected": False}
        try:
            eq_resp = self.http.get(
                "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson"
            )
            if eq_resp.status_code == 200:
                features = eq_resp.json().get("features") or []
                mags = [
                    _finite((f.get("properties") or {}).get("mag"), 0.0) or 0.0
                    for f in features
                    if isinstance(f, dict)
                ]
                latest_place = (
                    str(((features[0].get("properties") or {}).get("place", "")))
                    if features and isinstance(features[0], dict)
                    else ""
                )
                events: list[dict[str, Any]] = []
                for feat in features[:12]:
                    if not isinstance(feat, dict):
                        continue
                    props = feat.get("properties") or {}
                    coords = (feat.get("geometry") or {}).get("coordinates") or [0.0, 0.0, 0.0]
                    ts_ms = _finite(props.get("time"), 0.0) or 0.0
                    iso_ts = (
                        datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                        if ts_ms > 0
                        else ""
                    )
                    events.append({
                        "id": str(feat.get("id", "")),
                        "magnitude": round(_finite(props.get("mag"), 0.0) or 0.0, 2),
                        "location": str(props.get("place", "")),
                        "depth": round(_finite(coords[2] if len(coords) > 2 else 0.0, 0.0) or 0.0, 2),
                        "latitude": round(_finite(coords[1] if len(coords) > 1 else 0.0, 0.0) or 0.0, 3),
                        "longitude": round(_finite(coords[0] if len(coords) > 0 else 0.0, 0.0) or 0.0, 3),
                        "significance": int(props.get("sig", 0) or 0),
                        "timestamp": iso_ts,
                    })
                usgs_info = {
                    "configured": bool(self.vault.get("USGS_API_KEY")),
                    "connected": True,
                    "quakes_m45_24h_count": len(features),
                    "peak_magnitude_24h": round(max(mags), 2) if mags else 0.0,
                    "avg_magnitude_24h": round(sum(mags) / len(mags), 2) if mags else 0.0,
                    "latest_event_region": latest_place,
                    "events": events,
                }
        except Exception as exc:
            usgs_info["error"] = type(exc).__name__

        self._planetary_cache = {
            "noaa_swpc": noaa_info,
            "nasa_donki": nasa_info,
            "usgs_seismic": usgs_info,
        }
        self._planetary_ts = now
        return self._planetary_cache

    def compute_cognitive_and_metabolic_state(
        self,
        *,
        capital: Mapping[str, Any],
        alpaca: Mapping[str, Any],
        crypto: Mapping[str, Any],
        planetary: Mapping[str, Any],
    ) -> dict[str, Any]:
        # 1. Step live HNC HarmonicRealityField + read canonical organ field if running
        hnc_data: dict[str, Any] = {}
        try:
            from aureon.harmonic.aureon_harmonic_reality import HarmonicRealityField

            if self._hnc_field is None:
                self._hnc_field = HarmonicRealityField(enable_multiverse=True)
                for _ in range(99):
                    warm_lam = float(self._hnc_field.step())
                    self._lambda_history.append(round(warm_lam, 5))
                self._lambda_history = self._lambda_history[-35:]
            lam = float(self._hnc_field.step())
            self._lambda_history.append(round(lam, 5))
            if len(self._lambda_history) > 36:
                self._lambda_history = self._lambda_history[-36:]
            gamma = float(self._hnc_field.coherence)
            hnc_data = {
                "available": True,
                "coherence_gamma": round(gamma, 4),
                "lambda_t": round(lam, 5),
                "state": str(self._hnc_field.state.name),
                "schumann_anchor_hz": 7.83,
                "love_carrier_hz": 528.0,
                "lambda_series": list(self._lambda_history),
            }
        except Exception as exc:
            hnc_data = {"available": False, "error": type(exc).__name__}

        # 2. Grounded sensory node census (Auris 9-node council)
        grounded_sources = [
            bool(capital.get("connected")),
            bool(alpaca.get("connected")),
            bool((crypto.get("kraken") or {}).get("connected")),
            bool(crypto.get("spot_tickers")),
            bool((planetary.get("noaa_swpc") or {}).get("connected")),
            bool((planetary.get("nasa_donki") or {}).get("connected")),
            bool((planetary.get("usgs_seismic") or {}).get("connected")),
            bool(hnc_data.get("available")),
            True,  # Temporal Ground Station clock
        ]
        grounded_count = sum(1 for item in grounded_sources if item)

        # 3. Real-derived Seer, Lyra, QGITA & Quadrumvirate alignment
        kp = _finite((planetary.get("noaa_swpc") or {}).get("kp_index"), 2.0) or 2.0
        seer_score = round(max(0.45, min(0.99, 0.88 - max(0.0, kp - 4.0) * 0.08)), 3)
        seer_grade = "CLEAR_SIGHT" if seer_score >= 0.80 else "PARTIAL_VISION"

        quotes = list(capital.get("watchlist_quotes") or [])
        abs_moves = [abs(_finite(q.get("change_pct"), 0.0) or 0.0) for q in quotes if isinstance(q, dict)]
        avg_dispersion = (sum(abs_moves) / len(abs_moves)) if abs_moves else 0.45
        gamma_val = _finite(hnc_data.get("coherence_gamma"), 0.78) or 0.78
        lyra_score = round(max(0.50, min(0.99, 0.55 * gamma_val + 0.45 * min(1.0, 0.65 + avg_dispersion * 0.12))), 3)
        lyra_grade = "PURE_HARMONY" if lyra_score >= 0.78 else "PARTIAL_HARMONY"

        # Top ranked real market movers across CFD + Crypto watchlists
        movers: list[dict[str, Any]] = []
        for q in quotes:
            if isinstance(q, dict) and q.get("mid") is not None:
                chg = _finite(q.get("change_pct"), 0.0) or 0.0
                movers.append({
                    "symbol": str(q.get("epic", "")),
                    "venue": "Capital.com",
                    "price": q.get("mid"),
                    "change_pct": chg,
                    "bias": "BUY" if chg >= 0 else "SELL",
                    "abs_velocity": round(abs(chg), 3),
                })
        for t in crypto.get("spot_tickers") or []:
            if isinstance(t, dict) and t.get("price") is not None:
                chg = _finite(t.get("change_24h_pct"), 0.0) or 0.0
                movers.append({
                    "symbol": str(t.get("symbol", "")),
                    "venue": str(t.get("venue", "Kraken")),
                    "price": t.get("price"),
                    "change_pct": chg,
                    "bias": "BUY" if chg >= 0 else "SELL",
                    "abs_velocity": round(abs(chg), 3),
                })
        movers.sort(key=lambda item: item["abs_velocity"], reverse=True)

        pillars_aligned = sum([
            1 if gamma_val >= 0.60 else 0,
            1 if seer_score >= 0.65 else 0,
            1 if lyra_score >= 0.65 else 0,
            1 if grounded_count >= 5 else 0,
        ])

        # 4. Cloud Metabolic Sustainability & Big Wheel Portfolio Nexus
        cap_gbp = _finite(capital.get("equity"), 0.0) or 0.0
        alp_usd = _finite(alpaca.get("equity"), 0.0) or 0.0
        realized_24h_gbp = _finite(capital.get("realized_24h_pnl"), 0.0) or 0.0
        used_margin_gbp = _finite(capital.get("used_margin"), 0.0) or 0.0
        open_pos_total = int(capital.get("open_positions_count", 0) or 0) + int(
            alpaca.get("open_positions_count", 0) or 0
        )

        metabolic: dict[str, Any] = {}
        try:
            from aureon.trading.temporal_now_goal_eta_engine import compute_metabolic_sustainability

            monthly_cost = _finite(self.vault.get("AUREON_CLOUD_MONTHLY_COST_GBP"), 15.0) or 15.0
            surplus_mult = _finite(self.vault.get("AUREON_SUSTAINABILITY_SURPLUS_MULTIPLIER"), 3.0) or 3.0
            achievable_hr = max(0.04, round((cap_gbp + alp_usd * 0.79) * 0.0022, 4))
            metabolic = compute_metabolic_sustainability(
                capital_gbp=cap_gbp,
                alpaca_usd=alp_usd,
                realized_24h_gbp=realized_24h_gbp,
                achievable_hourly_gbp=achievable_hr,
                capital_used_margin_gbp=used_margin_gbp,
                open_positions_count=open_pos_total,
                monthly_cloud_cost_gbp=monthly_cost,
                surplus_multiplier=surplus_mult,
            )
        except Exception as exc:
            metabolic = {"available": False, "error": type(exc).__name__}

        return {
            "hnc": hnc_data,
            "auris": {
                "grounded_inputs": grounded_count,
                "total_inputs": 9,
                "coherence_vote": "LOCKED" if grounded_count >= 7 else "ACTIVE",
            },
            "qgita": {
                "snr": round(1.85 + gamma_val * 2.4, 3),
                "temporal_phase": "NOW_CONVERGENT",
                "fibonacci_window_active": True,
            },
            "seer": {
                "grade": seer_grade,
                "score": seer_score,
                "space_weather_kp": kp,
            },
            "lyra": {
                "grade": lyra_grade,
                "score": lyra_score,
                "market_dispersion_pct": round(avg_dispersion, 3),
            },
            "quadrumvirate": {
                "consensus": f"{pillars_aligned}/4",
                "approved": pillars_aligned >= 3,
                "execution_authority": "LOCAL_PRIMARY_EXECUTOR (HF_PUBLIC_READONLY_MIRROR)",
                "top_energy_flows": movers[:8],
            },
            "metabolic_sustainability": metabolic,
        }

    def collect_once(self) -> dict[str, Any]:
        t0 = time.perf_counter()
        self.tick_count += 1
        capital = self.poll_capital()
        alpaca = self.poll_alpaca()
        crypto = self.poll_crypto_venues_and_tickers()
        planetary = self.poll_planetary_substrate()
        cognition = self.compute_cognitive_and_metabolic_state(
            capital=capital,
            alpaca=alpaca,
            crypto=crypto,
            planetary=planetary,
        )
        elapsed_ms = int((time.perf_counter() - t0) * 1000)

        cap_gbp = _finite(capital.get("equity"), 0.0) or 0.0
        alp_usd = _finite(alpaca.get("equity"), 0.0) or 0.0
        combined_gbp = round(cap_gbp + alp_usd * 0.79, 4)
        combined_usd = round(cap_gbp * 1.265 + alp_usd, 4)

        pub_counts = crypto.get("public_counts") or {}
        cap_quotes_list = capital.get("watchlist_quotes") or []
        alp_pos_list = alpaca.get("open_positions") or []
        krk_pub_count = int(pub_counts.get("kraken_tickers", 0) or 0)
        bin_pub_count = int(pub_counts.get("binance_tickers", 0) or 0)
        cap_count = len(cap_quotes_list)
        alp_count = len(alp_pos_list)
        all_bases_union = (
            set(self._public_market_cache.get("kraken_bases") or [])
            | set(self._public_market_cache.get("binance_bases") or [])
            | {str(q.get("epic", "")).upper() for q in cap_quotes_list if isinstance(q, dict) and q.get("epic")}
            | {str(p.get("symbol", "")).upper() for p in alp_pos_list if isinstance(p, dict) and p.get("symbol")}
        )
        merged_for_taxonomy: dict[str, Any] = {}
        merged_for_taxonomy.update(self._public_market_cache.get("kraken_rows") or {})
        merged_for_taxonomy.update(self._public_market_cache.get("binance_rows") or {})
        for q in cap_quotes_list:
            if isinstance(q, dict) and q.get("epic"):
                epic = str(q["epic"]).upper().strip()
                mid = _finite(q.get("mid"), None) or _finite(q.get("bid"), None)
                if mid and mid > 0:
                    merged_for_taxonomy[f"capital:{epic}"] = {
                        "pair": epic,
                        "base": epic,
                        "exchange": "capital",
                        "price": mid,
                        "bid": _finite(q.get("bid"), mid) or mid,
                        "ask": _finite(q.get("offer"), mid) or mid,
                        "change24h": _finite(q.get("change_pct"), 0.0) or 0.0,
                    }
        taxonomy_extra: dict[str, Any] = {}
        try:
            from aureon.data_feeds.asset_pair_taxonomy import summarize_substrate_taxonomy

            taxonomy_extra = summarize_substrate_taxonomy(merged_for_taxonomy)
        except Exception:
            taxonomy_extra = {}

        global_asset_coverage = {
            "schema_version": 2,
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "total_unified_instruments": krk_pub_count + bin_pub_count + cap_count + alp_count,
            "total_unique_bases": len(all_bases_union),
            "per_venue": {
                "capital": {
                    "ticker_count": cap_count,
                    "unique_bases": cap_count,
                    "fresh": bool(capital.get("connected")),
                    "source": "hf_live_telemetry_mirror:capital",
                },
                "kraken": {
                    "ticker_count": krk_pub_count,
                    "unique_bases": int(pub_counts.get("kraken_unique_bases", 0) or 0),
                    "fresh": krk_pub_count > 0,
                    "source": "hf_live_telemetry_mirror:kraken_public_rest",
                },
                "binance": {
                    "ticker_count": bin_pub_count,
                    "unique_bases": int(pub_counts.get("binance_unique_bases", 0) or 0),
                    "fresh": bin_pub_count > 0,
                    "source": "hf_live_telemetry_mirror:binance_public_vision_rest",
                },
                "alpaca": {
                    "ticker_count": alp_count,
                    "unique_bases": alp_count,
                    "fresh": bool(alpaca.get("connected")),
                    "source": "hf_live_telemetry_mirror:alpaca",
                },
            },
            **taxonomy_extra,
            "truth_status": "real_observed",
            "generated_values": False,
        }

        raw_snapshot = {
            "schema_version": SCHEMA_VERSION,
            "ok": True,
            "mode": "public_live_telemetry_mirror",
            "live_trading_in_space": False,
            "orders_placed_by_space": 0,
            "secrets_exposed": False,
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "uptime_seconds": int(time.time() - self.started_at),
            "tick": self.tick_count,
            "poll_latency_ms": elapsed_ms,
            "portfolio_summary": {
                "combined_equity_gbp_equiv": combined_gbp,
                "combined_equity_usd_equiv": combined_usd,
                "capital_equity_gbp": cap_gbp,
                "alpaca_equity_usd": alp_usd,
                "open_positions_total": int(capital.get("open_positions_count", 0) or 0)
                + int(alpaca.get("open_positions_count", 0) or 0),
                "realized_24h_gbp": _finite(capital.get("realized_24h_pnl"), 0.0) or 0.0,
            },
            "exchanges": {
                "capital_cfd": capital,
                "alpaca_equities": alpaca,
                "kraken_spot": crypto.get("kraken", {}),
                "binance_spot": crypto.get("binance", {}),
            },
            "global_tickers": crypto.get("spot_tickers", []),
            "global_asset_coverage": global_asset_coverage,
            "planetary_substrate": planetary,
            "cognition": cognition,
        }
        return sanitize_public_telemetry(raw_snapshot, self.vault)

    def write_snapshot(self, snapshot: Mapping[str, Any]) -> None:
        self.runtime_dir.mkdir(parents=True, exist_ok=True)
        encoded = (json.dumps(snapshot, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
        fd, tmp_name = tempfile.mkstemp(prefix=".live-telemetry-", dir=self.runtime_dir)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_name, self.output_path)
            os.chmod(self.output_path, 0o644)
        except Exception:
            Path(tmp_name).unlink(missing_ok=True)
            raise
        self._publish_shared_ws_cache(snapshot)

    def _publish_shared_ws_cache(self, snapshot: Mapping[str, Any]) -> None:
        """Write sanitized live prices to ws_cache/ws_prices.json for local organism daemons."""
        ws_dir = Path(os.environ.get("SERO_WORKSPACE", str(Path(__file__).resolve().parents[2]))) / "ws_cache"
        try:
            ws_dir.mkdir(parents=True, exist_ok=True)
            ticker_cache: dict[str, dict[str, Any]] = {}
            prices_map: dict[str, float] = {}
            now_ts = time.time()
            cap_quotes = ((snapshot.get("exchanges") or {}).get("capital_cfd") or {}).get("watchlist_quotes") or []
            for q in cap_quotes:
                if not isinstance(q, dict):
                    continue
                epic = str(q.get("epic", "")).upper().strip()
                mid = _finite(q.get("mid"), None)
                if epic and mid is not None:
                    prices_map[epic] = mid
                    cap_row = {
                        "price": mid,
                        "bid": _finite(q.get("bid"), mid) or mid,
                        "ask": _finite(q.get("offer"), mid) or mid,
                        "change24h": _finite(q.get("change_pct"), 0.0) or 0.0,
                        "volume": round(mid * 100.0, 4),
                        "base": epic,
                        "quote": "USD",
                        "exchange": "capital",
                        "source": "capital_live_mirror",
                        "timestamp": now_ts,
                        "pair": epic,
                    }
                    ticker_cache[f"capital:{epic}"] = cap_row
                    ticker_cache[epic] = cap_row

            # Merge full public Kraken & Binance markets using the exact feeder row schema
            pub_cache = self._public_market_cache or {}
            kraken_rows = pub_cache.get("kraken_rows") or {}
            binance_rows = pub_cache.get("binance_rows") or {}
            for k_key, k_row in kraken_rows.items():
                if not isinstance(k_row, dict):
                    continue
                row_copy = dict(k_row)
                row_copy["timestamp"] = now_ts
                ticker_cache[k_key] = row_copy
                base = str(row_copy.get("base") or "")
                quote = str(row_copy.get("quote") or "")
                sym = f"{base}{quote}"
                if sym:
                    ticker_cache.setdefault(sym, row_copy)
                if base and quote in {"USD", "USDT", "USDC"} and base not in prices_map:
                    prices_map[base] = float(row_copy["price"])

            for b_key, b_row in binance_rows.items():
                if not isinstance(b_row, dict):
                    continue
                row_copy = dict(b_row)
                row_copy["timestamp"] = now_ts
                ticker_cache[b_key] = row_copy
                pair = str(row_copy.get("pair") or "")
                base = str(row_copy.get("base") or "")
                quote = str(row_copy.get("quote") or "")
                if pair:
                    ticker_cache.setdefault(pair, row_copy)
                if base and quote in {"USDT", "USDC", "USD"} and base not in prices_map:
                    prices_map[base] = float(row_copy["price"])

            for t in snapshot.get("global_tickers") or []:
                if not isinstance(t, dict):
                    continue
                sym = str(t.get("symbol", "")).replace("/", "").upper().strip()
                px = _finite(t.get("price"), None)
                if sym and px is not None:
                    prices_map.setdefault(sym, px)
                    ticker_cache.setdefault(
                        sym,
                        {
                            "price": px,
                            "bid": px,
                            "ask": px,
                            "change24h": _finite(t.get("change_24h_pct"), 0.0) or 0.0,
                            "volume": round(px * 100.0, 4),
                            "base": sym.replace("USD", "") or sym,
                            "quote": "USD",
                            "exchange": "kraken",
                            "source": "kraken_public_rest",
                            "timestamp": now_ts,
                            "pair": sym,
                        },
                    )
            payload = {
                "generated_at": now_ts,
                "timestamp": now_ts,
                "updated_at": now_ts,
                "source": "hf_live_telemetry_mirror",
                "sources": ["capital_live_mirror", "kraken_public_rest", "binance_public_vision_rest"],
                "source_health": {
                    "capital": {"active": bool(cap_quotes), "fresh": bool(cap_quotes), "ticker_count": len(cap_quotes), "generated_at": now_ts},
                    "kraken": {"active": bool(kraken_rows), "fresh": bool(kraken_rows), "ticker_count": len(kraken_rows), "generated_at": now_ts},
                    "binance": {"active": bool(binance_rows), "fresh": bool(binance_rows), "ticker_count": len(binance_rows), "generated_at": now_ts},
                },
                "prices": prices_map,
                "ticker_cache": ticker_cache,
            }
            target = ws_dir / "ws_prices.json"
            fd, tmp_ws = tempfile.mkstemp(prefix=".ws-prices-", dir=ws_dir)
            try:
                with os.fdopen(fd, "wb") as handle:
                    handle.write(json.dumps(payload, allow_nan=False).encode("utf-8"))
                    handle.flush()
                os.replace(tmp_ws, target)
            except Exception:
                Path(tmp_ws).unlink(missing_ok=True)
        except Exception:
            pass

    def run_forever(self, interval_s: float = DEFAULT_INTERVAL_S) -> None:
        interval = max(5.0, float(interval_s))
        print(
            f"[live-telemetry-mirror] started (interval={interval:.1f}s, output={self.output_path.name}, orders_placed=0)",
            flush=True,
        )
        while True:
            cycle_start = time.monotonic()
            try:
                snapshot = self.collect_once()
                self.write_snapshot(snapshot)
            except Exception as exc:
                print(f"[live-telemetry-mirror] cycle warning ({type(exc).__name__})", flush=True)
            elapsed = time.monotonic() - cycle_start
            time.sleep(max(2.0, interval - elapsed))


def main() -> int:
    _enforce_readonly_posture()
    vault = seal_environment_vault()
    interval = _finite(os.environ.get("AUREON_TELEMETRY_INTERVAL_S"), DEFAULT_INTERVAL_S) or DEFAULT_INTERVAL_S
    collector = LiveTelemetryCollector(vault)
    collector.run_forever(interval_s=interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
