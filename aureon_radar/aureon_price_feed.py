"""
Aureon Price Feed Router v3

Priority: Free APIs first, Capital.com ONLY for execution.

1. Yahoo Finance (free, no auth) — stocks, forex, commodities, indices
2. Binance (free, no auth) — crypto
3. CoinGecko (free, no auth) — crypto fallback
4. Capital.com — RATE LIMITED, execution only

Gary Leckey | 2026 | Free data, paid execution
"""

import json
import logging
import re
import sys
import time
from pathlib import Path
from typing import Dict, Optional
from urllib.request import urlopen, Request
from urllib.parse import quote

try:
    from aureon_fusion.api_communion import get_json as _communion_get_json
except ImportError:  # radar runs with aureon_radar/ as sys.path[0]
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from aureon_fusion.api_communion import get_json as _communion_get_json

logger = logging.getLogger(__name__)

# Communion TTLs per upstream source (seconds)
YAHOO_TTL_S = 90
BINANCE_TTL_S = 30
COINGECKO_TTL_S = 60

# Cache
_price_cache: Dict[str, dict] = {}
_CACHE_TTL = 5  # 5 second cache

# ── US EQUITY SYMBOLS (Alpaca / Yahoo USD reference) ──
_US_EQUITY_SYMBOLS = {
    "AAPL", "TSLA", "NVDA", "MSFT", "AMZN", "GOOGL", "META", "NFLX", "AMD",
    "INTC", "CRM", "UBER", "COIN", "PLTR", "ARKK", "QQQ", "SPY", "IWM",
    "XLE", "XOP", "VDE", "OIH", "IXC", "USO", "UNG", "GLD", "SLV",
}

_NON_EQUITY_SHORT_SYMBOLS = {
    "GOLD", "SILVER", "US100", "US500", "US30", "UK100", "GER40", "USOIL", "UKOIL",
}

# ── YAHOO FINANCE SYMBOL MAP ──
# Covers: stocks, indices, forex, commodities, crypto
YAHOO_MAP = {
    # Forex
    "USDJPY": "USDJPY=X", "EURUSD": "EURUSD=X", "GBPUSD": "GBPUSD=X",
    # Indices
    "US100": "^NDX", "US500": "^GSPC", "US30": "^DJI", "UK100": "^FTSE", "GER40": "^GDAXI",
    # Stocks & ETFs
    "AAPL": "AAPL", "TSLA": "TSLA", "NVDA": "NVDA", "MSFT": "MSFT",
    "AMZN": "AMZN", "GOOGL": "GOOGL", "META": "META", "NFLX": "NFLX",
    "AMD": "AMD", "INTC": "INTC", "CRM": "CRM", "UBER": "UBER",
    "COIN": "COIN", "PLTR": "PLTR", "ARKK": "ARKK", "QQQ": "QQQ",
    "SPY": "SPY", "IWM": "IWM", "XLE": "XLE", "XOP": "XOP",
    "VDE": "VDE", "OIH": "OIH", "IXC": "IXC", "USO": "USO",
    "UNG": "UNG", "GLD": "GLD", "SLV": "SLV",
    # Commodities (futures)
    "GOLD": "GC=F", "SILVER": "SI=F", "OIL_CRUDE": "CL=F", "NATURALGAS": "NG=F",
    # Crypto (Yahoo has these too)
    "BTCUSD": "BTC-USD", "ETHUSD": "ETH-USD",
    "BTCUSDT": "BTC-USD", "ETHUSDT": "ETH-USD",
}

# ── BINANCE MAP ──
BINANCE_MAP = {
    "BTCUSD": "BTCUSDT", "ETHUSD": "ETHUSDT",
    "BTCUSDT": "BTCUSDT", "ETHUSDT": "ETHUSDT",
}

# ── COINGECKO MAP ──
COINGECKO_MAP = {
    "BTCUSD": "bitcoin", "ETHUSD": "ethereum",
    "BTCUSDT": "bitcoin", "ETHUSDT": "ethereum",
}

# ── CAPITAL SCALING FIX ──
# Maps Capital.com native quote units → normalized (Yahoo-consistent) units.
# Capital returns some instruments in "pip/point" format that must be rescaled
# to match Yahoo/free data. Order placement converts normalized levels back to
# Capital native units by dividing by the same factor.
CAPITAL_SCALE = {
    "USDJPY": 0.01,      # 15843 → 158.43
    "EURUSD": 0.0001,    # 11579 → 1.1579
    "GBPUSD": 0.0001,    # 13485 → 1.3485
    "NATURALGAS": 0.001, # 3052  → 3.052 (Capital ticker is ×1000)
    "OIL_CRUDE": 0.01,   # 9045  → 90.45 (Capital ticker is ×100)
    "SILVER": 0.01,      # 6545  → 65.45 (Capital ticker is ×100)
    "AAPL": 0.01,        # 31976 → 319.76 (single-stock CFDs quoted in cents)
    "TSLA": 0.01,        # 35338 → 353.38
    "NVDA": 0.01,        # 22997 → 229.97
    "MSFT": 0.01,        # 46500 → 465.00
    "AMZN": 0.01,        # single-stock CFDs quoted in cents
    "GOOGL": 0.01,
    "NFLX": 0.01,
    "AMD": 0.01,
    "INTC": 0.01,
    "CRM": 0.01,
    "UBER": 0.01,
    "COIN": 0.01,
    "PLTR": 0.01,
}


def _fetch_yahoo(symbol: str) -> Optional[float]:
    """Fetch from Yahoo Finance (free, no auth needed)."""
    sym = str(symbol or "").strip().upper()
    yahoo_sym = YAHOO_MAP.get(sym)
    if not yahoo_sym:
        if re.fullmatch(r"[A-Z]{1,5}", sym) and sym not in _NON_EQUITY_SHORT_SYMBOLS:
            yahoo_sym = sym
        else:
            return None
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(yahoo_sym)}?interval=1d&range=1d"
        # Browser-like UA — Yahoo rejects obvious bot agents
        data = _communion_get_json(
            url, ttl_s=YAHOO_TTL_S, timeout=5,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        if not data:
            logger.debug(f"Yahoo failed for {symbol}")
            return None
        result = data.get("chart", {}).get("result", [{}])[0]
        meta = result.get("meta", {})
        # Try current price first, then previous close
        price = meta.get("regularMarketPrice")
        if price is None:
            price = meta.get("previousClose")
        if price and price > 0:
            logger.debug(f"[PRICE] Yahoo {symbol} = {price}")
            return float(price)
    except Exception as e:
        logger.debug(f"Yahoo failed for {symbol}: {e}")
    return None


def _fetch_binance(symbol: str) -> Optional[float]:
    """Fetch from Binance (free, no auth)."""
    bin_sym = BINANCE_MAP.get(symbol)
    if not bin_sym:
        return None
    try:
        url = f"https://api.binance.com/api/v3/ticker/price?symbol={bin_sym}"
        data = _communion_get_json(url, ttl_s=BINANCE_TTL_S, timeout=3)
        if not data:
            logger.debug(f"Binance failed for {symbol}")
            return None
        price = float(data.get("price", 0))
        if price > 0:
            logger.debug(f"[PRICE] Binance {symbol} = {price}")
            return price
    except Exception as e:
        logger.debug(f"Binance failed for {symbol}: {e}")
    return None


def _fetch_coingecko(symbol: str) -> Optional[float]:
    """Fetch from CoinGecko (free tier, no auth)."""
    cg_id = COINGECKO_MAP.get(symbol)
    if not cg_id:
        return None
    try:
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={cg_id}&vs_currencies=usd"
        data = _communion_get_json(url, ttl_s=COINGECKO_TTL_S, timeout=5)
        if not data:
            logger.debug(f"CoinGecko failed for {symbol}")
            return None
        price = data.get(cg_id, {}).get("usd", 0)
        if price > 0:
            logger.debug(f"[PRICE] CoinGecko {symbol} = {price}")
            return float(price)
    except Exception as e:
        logger.debug(f"CoinGecko failed for {symbol}: {e}")
    return None


def _fetch_capital(
    capital_connector,
    symbol: str,
    reference_price: Optional[float] = None,
) -> Optional[float]:
    """Fetch live price from Capital.com and normalize to Yahoo-style units."""
    if not capital_connector:
        return None
    sym = str(symbol or "").strip().upper()
    try:
        ticker = capital_connector.get_ticker(sym)
        if ticker and ticker.get("price"):
            raw = float(ticker["price"])
            # Normalize from Capital's native quote units to Yahoo-style units.
            scale = CAPITAL_SCALE.get(sym, 1.0)
            fixed = raw * scale
            if reference_price and reference_price > 0:
                if abs(fixed / reference_price - 1.0) > 0.25:
                    if abs((raw * 0.01) / reference_price - 1.0) <= 0.15:
                        fixed = raw * 0.01
                    else:
                        logger.warning(
                            f"[PRICE] Rejecting mismatched Capital quote for {sym}: "
                            f"raw={raw} scaled={fixed} vs ref={reference_price}"
                        )
                        return None
            logger.info(f"[PRICE] Capital {sym} raw={raw} scaled={fixed}")
            return fixed
    except Exception as e:
        logger.debug(f"Capital failed for {sym}: {e}")
    return None


def get_price(symbol: str, capital_connector=None, prefer_capital: bool = False) -> Optional[float]:
    """
    Get price. Priority:
    1. Capital.com (when prefer_capital=True and connector is ready)
    2. Yahoo Finance (covers everything)
    3. Binance (crypto)
    4. CoinGecko (crypto)
    5. Capital.com (fallback when not preferred)
    """
    sym = str(symbol or "").strip().upper()
    # Check cache (skip when execution-grade Capital freshness is requested)
    if not prefer_capital and sym in _price_cache:
        cached = _price_cache[sym]
        if time.time() - cached["time"] < _CACHE_TTL:
            return cached["price"]

    price = None
    source = None

    # 1. Capital.com first when execution-grade freshness is required.
    # For US equities, cross-verify Capital quotes against Yahoo USD reference
    # so unscaled cents or wrong-epic matches (e.g., META) cannot poison pricing.
    if prefer_capital and capital_connector is not None:
        if sym in _US_EQUITY_SYMBOLS:
            yahoo_ref = _fetch_yahoo(sym)
            price = _fetch_capital(capital_connector, sym, reference_price=yahoo_ref)
            if price:
                source = "capital"
            elif yahoo_ref:
                price = yahoo_ref
                source = "yahoo"
        else:
            price = _fetch_capital(capital_connector, sym)
            if price:
                source = "capital"

    # 2. Yahoo Finance first for normal/non-trading calls
    if not price:
        price = _fetch_yahoo(sym)
        if price:
            source = "yahoo"

    # 3. Binance for crypto
    if not price:
        price = _fetch_binance(sym)
        if price:
            source = "binance"

    # 4. CoinGecko for crypto fallback
    if not price:
        price = _fetch_coingecko(sym)
        if price:
            source = "coingecko"

    # 5. Capital.com fallback
    if not price:
        price = _fetch_capital(capital_connector, sym)
        if price:
            source = "capital"

    if price:
        _price_cache[sym] = {"price": price, "time": time.time()}
        if source:
            logger.info(f"[PRICE] {sym} = {price} (via {source})")
    else:
        logger.warning(f"[PRICE] Could not fetch {sym}")

    return price


def get_all_prices(symbols: list, capital_connector=None) -> Dict[str, float]:
    """Batch fetch prices."""
    results = {}
    
    # Batch Binance first for crypto
    crypto_syms = [s for s in symbols if BINANCE_MAP.get(s)]
    if crypto_syms:
        try:
            url = "https://api.binance.com/api/v3/ticker/price"
            with urlopen(url, timeout=5) as resp:
                data = json.loads(resp.read().decode())
                for item in data:
                    sym = item.get("symbol", "")
                    for our_sym, bin_sym in BINANCE_MAP.items():
                        if bin_sym == sym:
                            results[our_sym] = float(item.get("price", 0))
                            break
        except Exception as e:
            logger.debug(f"Binance batch failed: {e}")
    
    # Fill gaps individually
    for sym in symbols:
        if sym not in results:
            price = get_price(sym, capital_connector)
            if price:
                results[sym] = price
    
    return results
