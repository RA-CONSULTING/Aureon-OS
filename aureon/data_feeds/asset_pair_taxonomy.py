"""Canonical Asset & Tradable Pair Taxonomy and Venue Pricing-Structure Engine.

Provides zero-HTTP, deterministic classification of every instrument flowing through
Aureon OS (Kraken, Binance, Capital.com, Alpaca) into explicit financial categories,
pair archetypes, directional tradability flags, volatility priors, and venue-specific
spot/margin/CFD pricing structures.

Key guarantees:
  - Longest-first quote suffix parsing so ``BTCTUSD`` splits to ``("BTC", "TUSD")``
    and ``BTCFDUSD`` splits to ``("BTC", "FDUSD")`` — never phantom ``BTCT``/``BTCFD``.
  - Active-ticker hygiene filtering halted Binance ``BREAK`` rows where both
    ``bidPrice`` and ``askPrice`` are zero or ``closeTime`` is >24h stale, while
    remaining compatible with minimal synthetic unit-test payloads.
  - Explicit exclusion of ``stable_peg_pair`` instruments (e.g. ``USDCUSD``,
    ``USDTUSD``, ``USDCUSDT``, ``FDUSDUSDT``) from directional momentum trading.
  - Exact spot, margin, and CFD fee/spread/slippage/financing break-even math.
"""

from __future__ import annotations

import math
import os
import time
from collections import Counter
from typing import Any, Mapping

# ---------------------------------------------------------------------------
# Longest-first quote suffixes (5-char -> 4-char -> 3-char)
# ---------------------------------------------------------------------------
LONGEST_QUOTE_SUFFIXES: tuple[str, ...] = (
    # 5-char stablecoins
    "FDUSD",
    "PYUSD",
    "RLUSD",
    # 4-char stablecoins, Kraken Z-fiat, EUR stables, Kraken X-crypto
    "TUSD",
    "BUSD",
    "USDP",
    "USDG",
    "USDS",
    "USDE",
    "USDD",
    "GUSD",
    "USD1",
    "USDT",
    "USDC",
    "ZUSD",
    "ZEUR",
    "ZGBP",
    "ZJPY",
    "ZCAD",
    "ZAUD",
    "EURC",
    "EURT",
    "EURI",
    "AEUR",
    "XXBT",
    "XETH",
    # 3-char fiat & crypto quotes
    "USD",
    "EUR",
    "GBP",
    "JPY",
    "CAD",
    "AUD",
    "CHF",
    "NZD",
    "TRY",
    "BRL",
    "PLN",
    "ZAR",
    "DAI",
    "XBT",
    "BTC",
    "ETH",
    "BNB",
    "SOL",
    "XRP",
)

KRAKEN_QUOTE_SUFFIXES: tuple[str, ...] = (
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
    "BTC",
    "ETH",
)

BINANCE_QUOTE_SUFFIXES: tuple[str, ...] = (
    "FDUSD",
    "PYUSD",
    "RLUSD",
    "TUSD",
    "BUSD",
    "USDP",
    "USDG",
    "USDS",
    "USDE",
    "USDD",
    "GUSD",
    "USD1",
    "USDT",
    "USDC",
    "EURC",
    "EURT",
    "EURI",
    "AEUR",
    "USD",
    "EUR",
    "GBP",
    "JPY",
    "CAD",
    "AUD",
    "CHF",
    "NZD",
    "TRY",
    "BRL",
    "PLN",
    "ZAR",
    "DAI",
    "BTC",
    "ETH",
    "BNB",
    "SOL",
    "XRP",
)

KRAKEN_ASSET_ALIASES: dict[str, str] = {
    "XXBT": "BTC",
    "XBT": "BTC",
    "XETH": "ETH",
    "XXDG": "DOGE",
    "XDG": "DOGE",
    "XXRP": "XRP",
    "XLTC": "LTC",
    "XXLM": "XLM",
    "XETC": "ETC",
    "XXMR": "XMR",
    "XZEC": "ZEC",
    "XREP": "REP",
    "XMLN": "MLN",
    "ZUSD": "USD",
    "ZEUR": "EUR",
    "ZGBP": "GBP",
    "ZJPY": "JPY",
    "ZCAD": "CAD",
    "ZAUD": "AUD",
}

# ---------------------------------------------------------------------------
# Financial Ontology Sets
# ---------------------------------------------------------------------------
STABLECOIN_PEG_MAP: dict[str, str] = {
    # USD-pegged stablecoins
    "USDT": "USD",
    "USDC": "USD",
    "DAI": "USD",
    "FDUSD": "USD",
    "TUSD": "USD",
    "USDP": "USD",
    "PYUSD": "USD",
    "RLUSD": "USD",
    "USDS": "USD",
    "USDE": "USD",
    "FRAX": "USD",
    "USDG": "USD",
    "USDD": "USD",
    "GUSD": "USD",
    "BUSD": "USD",
    "LUSD": "USD",
    "CRVUSD": "USD",
    "GHO": "USD",
    "USD1": "USD",
    "USD0": "USD",
    "USTC": "USD",
    "SUSD": "USD",
    # Non-USD fiat-pegged stablecoins
    "EURC": "EUR",
    "EURT": "EUR",
    "EURI": "EUR",
    "AEUR": "EUR",
    "EURS": "EUR",
    "GYEN": "JPY",
    "BRZ": "BRL",
    "IDRT": "IDR",
    "TRYB": "TRY",
}
STABLECOIN_BASES: frozenset[str] = frozenset(STABLECOIN_PEG_MAP.keys())

FIAT_CURRENCIES: frozenset[str] = frozenset(
    {
        "USD",
        "GBP",
        "EUR",
        "JPY",
        "CHF",
        "AUD",
        "CAD",
        "NZD",
        "SEK",
        "NOK",
        "DKK",
        "PLN",
        "CZK",
        "HUF",
        "TRY",
        "BRL",
        "MXN",
        "ZAR",
        "SGD",
        "HKD",
        "AED",
        "ARS",
        "COP",
        "UAH",
        "RON",
    }
)

FOREX_PAIR_SYMBOLS: dict[str, tuple[str, str]] = {
    "EURUSD": ("EUR", "USD"),
    "GBPUSD": ("GBP", "USD"),
    "USDJPY": ("USD", "JPY"),
    "AUDUSD": ("AUD", "USD"),
    "USDCAD": ("USD", "CAD"),
    "EURGBP": ("EUR", "GBP"),
    "USDCHF": ("USD", "CHF"),
    "NZDUSD": ("NZD", "USD"),
    "EURJPY": ("EUR", "JPY"),
    "GBPJPY": ("GBP", "JPY"),
    "AUDJPY": ("AUD", "JPY"),
    "EURCHF": ("EUR", "CHF"),
    "GBPCHF": ("GBP", "CHF"),
    "AUDCAD": ("AUD", "CAD"),
    "AUDNZD": ("AUD", "NZD"),
    "CADJPY": ("CAD", "JPY"),
    "CHFJPY": ("CHF", "JPY"),
    "EURCAD": ("EUR", "CAD"),
    "EURAUD": ("EUR", "AUD"),
    "GBPAUD": ("GBP", "AUD"),
    "GBPCAD": ("GBP", "CAD"),
}

MEMECOIN_BASES: frozenset[str] = frozenset(
    {
        "DOGE",
        "SHIB",
        "PEPE",
        "BONK",
        "WIF",
        "FLOKI",
        "TRUMP",
        "MELANIA",
        "OFFICIALTRUMP",
        "POPCAT",
        "MOG",
        "BRETT",
        "NEIRO",
        "PNUT",
        "GOAT",
        "FARTCOIN",
        "ACT",
        "TURBO",
        "MEME",
        "BOME",
        "MEW",
        "PENGU",
        "BABYDOGE",
        "1MBABYDOGE",
        "1000PEPE",
        "1000SHIB",
        "1000BONK",
        "1000FLOKI",
        "1000CAT",
        "1000SATS",
        "1000CHEEMS",
        "1000WHY",
        "DOGS",
        "CATI",
        "MYRO",
        "SLERF",
        "CHILLGUY",
        "MOODENG",
        "GIGA",
        "TOSHI",
        "PONKE",
        "BONE",
        "LEASH",
        "ELON",
        "SAMO",
        "COQ",
        "WEN",
        "DEGEN",
        "HIGHER",
        "CHEEMS",
        "HMSTR",
        "BAN",
        "HIPPO",
        "FWOG",
        "MICHI",
        "APU",
        "ANDY",
        "WOJAK",
        "LADYS",
        "AIDOGE",
        "SATS",
        "ORDI",
        "RATS",
        "NOT",
        "SPX",
        "KEYCAT",
        "SIMONSCAT",
        "RETARDIO",
        "KISHU",
    }
)

TOKENIZED_COMMODITY_BASES: frozenset[str] = frozenset({"PAXG", "XAUT", "KAG", "KAU"})

PHYSICAL_COMMODITY_SYMBOLS: frozenset[str] = frozenset(
    {
        "GOLD",
        "XAU",
        "XAUUSD",
        "GCM2026",
        "SILVER",
        "XAG",
        "XAGUSD",
        "OIL_CRUDE",
        "OILCRUDE",
        "OIL",
        "WTI",
        "BRENT",
        "UKOIL",
        "USOIL",
        "NATURALGAS",
        "NATURAL_GAS",
        "NATGAS",
        "COPPER",
        "PLATINUM",
        "XPT",
        "PALLADIUM",
        "XPD",
        "WHEAT",
        "CORN",
        "COFFEE",
        "COCOA",
    }
)

CRYPTO_MAJOR_BASES: frozenset[str] = frozenset(
    {"BTC", "ETH", "SOL", "BNB", "XRP", "ADA", "AVAX", "DOT", "TRX", "TON", "LINK", "LTC", "BCH", "XLM"}
)

CRYPTO_L1_L2_BASES: frozenset[str] = frozenset(
    {
        "SUI",
        "APT",
        "NEAR",
        "ATOM",
        "ALGO",
        "HBAR",
        "ICP",
        "ETC",
        "XMR",
        "ZEC",
        "KAS",
        "SEI",
        "INJ",
        "TIA",
        "ARB",
        "OP",
        "POL",
        "MATIC",
        "STRK",
        "ZK",
        "MNT",
        "IMX",
        "METIS",
        "STX",
        "FTM",
        "S",
        "EGLD",
        "MINA",
        "FLOW",
        "KAVA",
        "CELO",
        "ROSE",
        "ONE",
        "VET",
        "EOS",
        "XTZ",
        "IOTA",
        "NEO",
        "QTUM",
        "ZIL",
        "WAVES",
        "DASH",
        "DCR",
        "SC",
        "CKB",
        "ASTR",
        "GLMR",
        "MOVR",
        "KSM",
        "CORE",
        "CFX",
        "BERA",
        "MON",
        "MOVE",
        "SONIC",
    }
)

CRYPTO_DEFI_RWA_BASES: frozenset[str] = frozenset(
    {
        "UNI",
        "AAVE",
        "MKR",
        "SKY",
        "LDO",
        "CRV",
        "CVX",
        "SNX",
        "COMP",
        "SUSHI",
        "1INCH",
        "PENDLE",
        "ENA",
        "JUP",
        "RAY",
        "ORCA",
        "CAKE",
        "RUNE",
        "DYDX",
        "GMX",
        "GNS",
        "MORPHO",
        "EIGEN",
        "RPL",
        "ETHFI",
        "ONDO",
        "OM",
        "SYRUP",
        "USUAL",
        "YFI",
        "BAL",
        "ZRX",
        "KNC",
        "UMA",
        "BNT",
        "LQTY",
        "FXS",
        "RSR",
        "SPELL",
        "ALCX",
        "PERP",
        "WOO",
        "OSMO",
        "JOE",
        "CETUS",
        "DRIFT",
        "KMNO",
        "AERO",
        "VELO",
        "COW",
    }
)

CRYPTO_AI_DEPIN_BASES: frozenset[str] = frozenset(
    {
        "FET",
        "ASI",
        "RENDER",
        "RNDR",
        "TAO",
        "WLD",
        "AKT",
        "AR",
        "FIL",
        "GRT",
        "THETA",
        "TFUEL",
        "IO",
        "ATH",
        "VIRTUAL",
        "AI16Z",
        "AIXBT",
        "GRASS",
        "GLM",
        "OCEAN",
        "AGIX",
        "NMR",
        "ARKM",
        "JASMY",
        "IOTX",
        "HNT",
        "MOBILE",
        "HONEY",
        "LPT",
        "STORJ",
        "ANKR",
        "FLUX",
        "NOS",
        "PHB",
        "NFP",
        "AI",
        "COOKIE",
        "CGPT",
        "PAAL",
        "TRAC",
        "RLC",
        "POWR",
    }
)

CRYPTO_GAMING_NFT_BASES: frozenset[str] = frozenset(
    {
        "AXS",
        "SAND",
        "MANA",
        "GALA",
        "APE",
        "BLUR",
        "ENS",
        "CHZ",
        "BEAM",
        "RON",
        "PIXEL",
        "PORTAL",
        "YGG",
        "ILV",
        "SUPER",
        "ENJ",
        "ALICE",
        "TLM",
        "SLP",
        "GMT",
        "MAGIC",
        "HIGH",
        "VOXEL",
        "LOKA",
        "COMBO",
        "XAI",
        "ACE",
        "MAVIA",
        "BIGTIME",
        "PRIME",
        "ANIME",
        "ME",
        "TNSR",
        "RARE",
        "AUDIO",
        "RAD",
    }
)

EQUITY_SYMBOLS: frozenset[str] = frozenset(
    {
        "SPY",
        "QQQ",
        "NVDA",
        "AAPL",
        "TSLA",
        "MSFT",
        "AMZN",
        "META",
        "GOOGL",
        "GLD",
        "GDX",
        "AMD",
        "COIN",
        "MSTR",
        "IWM",
        "TLT",
        "NFLX",
        "INTC",
        "PLTR",
        "SMCI",
        "AVGO",
        "ORCL",
        "CRM",
        "UBER",
        "JPM",
        "BAC",
        "XOM",
        "CVX",
    }
)

GLOBAL_INDEX_SYMBOLS: frozenset[str] = frozenset(
    {
        "US100",
        "USTECH",
        "NAS100",
        "NDX",
        "US500",
        "SPX500",
        "US30",
        "DJI",
        "US2000",
        "UK100",
        "DE40",
        "GER40",
        "FRA40",
        "EU50",
        "JP225",
        "HK50",
        "AUS200",
        "VIX",
    }
)

ALL_KNOWN_CRYPTO_BASES: frozenset[str] = (
    CRYPTO_MAJOR_BASES
    | CRYPTO_L1_L2_BASES
    | CRYPTO_DEFI_RWA_BASES
    | CRYPTO_AI_DEPIN_BASES
    | CRYPTO_GAMING_NFT_BASES
    | MEMECOIN_BASES
    | TOKENIZED_COMMODITY_BASES
)

KNOWN_SINGLE_ASSETS: frozenset[str] = (
    STABLECOIN_BASES
    | FIAT_CURRENCIES
    | ALL_KNOWN_CRYPTO_BASES
    | PHYSICAL_COMMODITY_SYMBOLS
    | EQUITY_SYMBOLS
    | GLOBAL_INDEX_SYMBOLS
)

# Volatility / sizing / leverage calibration priors per sub-category / category
CATEGORY_PROFILES: dict[str, dict[str, Any]] = {
    "stablecoin": {
        "sigma_15m_pct": 0.02,
        "category_sizing_weight": 0.0,
        "max_recommended_leverage": 1,
        "spread_floor_bps": 1.0,
        "slippage_bps": 0.5,
    },
    "fiat_currency": {
        "sigma_15m_pct": 0.12,
        "category_sizing_weight": 1.05,
        "max_recommended_leverage": 5,
        "spread_floor_bps": 2.0,
        "slippage_bps": 1.5,
    },
    "global_index": {
        "sigma_15m_pct": 0.22,
        "category_sizing_weight": 1.00,
        "max_recommended_leverage": 5,
        "spread_floor_bps": 2.5,
        "slippage_bps": 2.0,
    },
    "commodity": {
        "sigma_15m_pct": 0.28,
        "category_sizing_weight": 1.05,
        "max_recommended_leverage": 5,
        "spread_floor_bps": 4.0,
        "slippage_bps": 2.0,
    },
    "tokenized_precious_metal": {
        "sigma_15m_pct": 0.26,
        "category_sizing_weight": 1.00,
        "max_recommended_leverage": 3,
        "spread_floor_bps": 5.0,
        "slippage_bps": 2.5,
    },
    "equity": {
        "sigma_15m_pct": 0.45,
        "category_sizing_weight": 1.00,
        "max_recommended_leverage": 2,
        "spread_floor_bps": 5.0,
        "slippage_bps": 3.0,
    },
    "crypto_major": {
        "sigma_15m_pct": 0.65,
        "category_sizing_weight": 1.00,
        "max_recommended_leverage": 5,
        "spread_floor_bps": 4.0,
        "slippage_bps": 2.5,
    },
    "crypto_l1_l2": {
        "sigma_15m_pct": 1.05,
        "category_sizing_weight": 0.90,
        "max_recommended_leverage": 3,
        "spread_floor_bps": 8.0,
        "slippage_bps": 4.5,
    },
    "crypto_defi_rwa": {
        "sigma_15m_pct": 1.15,
        "category_sizing_weight": 0.88,
        "max_recommended_leverage": 3,
        "spread_floor_bps": 10.0,
        "slippage_bps": 5.0,
    },
    "crypto_ai_depin": {
        "sigma_15m_pct": 1.25,
        "category_sizing_weight": 0.88,
        "max_recommended_leverage": 3,
        "spread_floor_bps": 10.0,
        "slippage_bps": 5.0,
    },
    "crypto_gaming_nft": {
        "sigma_15m_pct": 1.35,
        "category_sizing_weight": 0.82,
        "max_recommended_leverage": 3,
        "spread_floor_bps": 12.0,
        "slippage_bps": 6.0,
    },
    "crypto_altcoin": {
        "sigma_15m_pct": 1.50,
        "category_sizing_weight": 0.80,
        "max_recommended_leverage": 3,
        "spread_floor_bps": 14.0,
        "slippage_bps": 7.0,
    },
    "memecoin": {
        "sigma_15m_pct": 2.40,
        "category_sizing_weight": 0.65,
        "max_recommended_leverage": 2,
        "spread_floor_bps": 22.0,
        "slippage_bps": 12.0,
    },
}


def _finite_float(value: Any, default: float = 0.0) -> float:
    if value is None or isinstance(value, bool):
        return default
    try:
        num = float(value)
        return num if math.isfinite(num) else default
    except (TypeError, ValueError):
        return default


def normalize_asset_code(raw: str, venue: str = "") -> str:
    """Normalize exchange-specific asset codes without mangling tokens like XAUT/ZETA."""
    token = str(raw or "").upper().strip()
    if not token:
        return ""
    if ":" in token:
        token = token.split(":", 1)[-1].strip()
    if token in KRAKEN_ASSET_ALIASES:
        return KRAKEN_ASSET_ALIASES[token]
    # Kraken sometimes appends staking/earn suffixes like .S / .F / .M
    if "." in token and venue.lower() == "kraken":
        head = token.split(".", 1)[0]
        return KRAKEN_ASSET_ALIASES.get(head, head)
    return token


def split_exchange_pair(pair: str, venue: str = "") -> tuple[str, str]:
    """Deterministically split an exchange pair into (base, quote) matching longest suffix first.

    Guarantees:
      - ``BTCTUSD`` -> ``("BTC", "TUSD")``
      - ``BTCFDUSD`` -> ``("BTC", "FDUSD")``
      - ``ZGBPZUSD`` -> ``("GBP", "USD")``
      - ``XXBTZGBP`` -> ``("BTC", "GBP")``
      - ``PAXGUSD`` -> ``("PAXG", "USD")``
      - ``1000PEPEUSDC`` -> ``("1000PEPE", "USDC")``
    """
    raw = str(pair or "").upper().strip()
    if not raw:
        return "", ""
    if ":" in raw:
        prefix, rest = raw.split(":", 1)
        if not venue and prefix.lower() in {"kraken", "binance", "alpaca", "capital"}:
            venue = prefix.lower()
        raw = rest.strip()

    for sep in ("/", "-"):
        if sep in raw:
            left, right = raw.split(sep, 1)
            return normalize_asset_code(left, venue=venue), normalize_asset_code(right, venue=venue)

    clean = raw.replace(" ", "")
    no_underscore = clean.replace("_", "")

    if clean in GLOBAL_INDEX_SYMBOLS or no_underscore in GLOBAL_INDEX_SYMBOLS:
        return clean, "USD"
    if clean in PHYSICAL_COMMODITY_SYMBOLS or no_underscore in PHYSICAL_COMMODITY_SYMBOLS:
        if no_underscore == "XAUUSD":
            return "XAU", "USD"
        if no_underscore == "XAGUSD":
            return "XAG", "USD"
        return clean, "USD"
    if clean in EQUITY_SYMBOLS and venue.lower() not in {"kraken", "binance"}:
        return clean, "USD"
    if no_underscore in FOREX_PAIR_SYMBOLS:
        return FOREX_PAIR_SYMBOLS[no_underscore]

    # Exact standalone symbol (no quote attached)
    norm_single = normalize_asset_code(no_underscore, venue=venue)
    if norm_single in KNOWN_SINGLE_ASSETS and no_underscore not in {"XBTUSD", "ETHUSD", "SOLUSD", "ADAUSD"}:
        # Handle 4-char Kraken prefixed single asset vs pair carefully:
        # Only treat as standalone if it is literally a known single asset token itself
        if norm_single == no_underscore or no_underscore in KRAKEN_ASSET_ALIASES:
            return norm_single, ""

    # Venue-aware suffix list: Kraken does NOT use TUSD/BUSD/GUSD/FDUSD as quotes (preventing DOTUSD->DO+TUSD, PAXGUSD->PAX+GUSD, SHIBUSD->SHI+BUSD)
    v_low = str(venue or "").lower().strip()
    if v_low == "kraken":
        candidate_suffixes = KRAKEN_QUOTE_SUFFIXES
    elif v_low == "binance":
        candidate_suffixes = BINANCE_QUOTE_SUFFIXES
    else:
        candidate_suffixes = LONGEST_QUOTE_SUFFIXES

    # Pass 1: prefer any split whose normalized base is a known canonical asset
    # Check primary fiat/major stable quotes cleanly against known bases first when venue is not binance
    preferred_order = (
        ("USDT", "USDC", "FDUSD", "PYUSD", "RLUSD", "ZUSD", "ZEUR", "ZGBP", "ZJPY", "ZCAD", "ZAUD", "EURC", "EURT", "EURI", "AEUR", "USD", "EUR", "GBP", "TUSD", "BUSD", "GUSD", "USDP", "USDS", "USDE", "USDD", "USDG", "USD1", "JPY", "CAD", "AUD", "CHF", "DAI", "XXBT", "XBT", "BTC", "XETH", "ETH", "BNB", "SOL", "XRP")
        if v_low != "binance"
        else BINANCE_QUOTE_SUFFIXES
    )
    for suffix in preferred_order:
        if suffix not in candidate_suffixes:
            continue
        if no_underscore.endswith(suffix) and len(no_underscore) > len(suffix):
            raw_base = no_underscore[: -len(suffix)]
            base = normalize_asset_code(raw_base, venue=v_low)
            quote = normalize_asset_code(suffix, venue=v_low)
            if base in KNOWN_SINGLE_ASSETS:
                return base, quote

    # Pass 2: fallback longest-suffix match for newly listed/unknown altcoins
    for suffix in candidate_suffixes:
        if no_underscore.endswith(suffix) and len(no_underscore) > len(suffix):
            raw_base = no_underscore[: -len(suffix)]
            base = normalize_asset_code(raw_base, venue=v_low)
            quote = normalize_asset_code(suffix, venue=v_low)
            if not base:
                continue
            # Avoid bogus 1-letter splits on obscure fiat suffixes when a real token ends in those letters
            if len(base) == 1 and quote in {"TRY", "BRL", "PLN", "ZAR", "NZD", "CHF", "CAD", "AUD", "JPY", "DAI", "SOL", "BNB", "XRP"}:
                continue
            return base, quote

    return normalize_asset_code(clean, venue=v_low), ""


def is_active_binance_ticker_row(
    row: Mapping[str, Any],
    *,
    now_ms: float | None = None,
    max_stale_ms: float = 86_400_000.0,
) -> bool:
    """Filter out halted/delisted Binance BREAK pairs while accepting minimal synthetic rows.

    Binance ``/api/v3/ticker/24hr`` continues serving frozen delisted/BREAK rows (e.g.
    ``BTCTUSD`` at old prices) with ``bidPrice == 0``, ``askPrice == 0``, and a
    ``closeTime`` days or weeks in the past. Minimal unit-test rows that omit
    ``bidPrice``/``askPrice`` and ``closeTime`` are preserved.
    """
    if not isinstance(row, Mapping):
        return False

    has_book_fields = ("bidPrice" in row) or ("askPrice" in row)
    if has_book_fields:
        bid = _finite_float(row.get("bidPrice"), 0.0)
        ask = _finite_float(row.get("askPrice"), 0.0)
        if bid <= 0.0 and ask <= 0.0:
            return False

    raw_close = row.get("closeTime")
    if raw_close is None:
        raw_close = row.get("C")
    if raw_close is not None:
        close_ms = _finite_float(raw_close, 0.0)
        if close_ms > 0.0:
            ref_now_ms = (time.time() * 1000.0) if now_ms is None else float(now_ms)
            if (ref_now_ms - close_ms) > max_stale_ms:
                return False

    return True


def _is_memecoin_base(base: str) -> bool:
    if base in MEMECOIN_BASES:
        return True
    if base.startswith("1000") and len(base) > 4:
        tail = base[4:]
        if tail in MEMECOIN_BASES or tail in {"PEPE", "SHIB", "BONK", "FLOKI", "CAT", "SATS", "CHEEMS", "WHY", "X", "RATS"}:
            return True
    if base.startswith("1M") and len(base) > 2:
        tail = base[2:]
        if tail in MEMECOIN_BASES or "DOGE" in tail or "PEPE" in tail or "SHIB" in tail or "CAT" in tail:
            return True
    return False


def classify_asset(symbol_or_base: str, venue: str = "") -> dict[str, Any]:
    """Classify a single asset or symbol into canonical Aureon financial ontology."""
    v = str(venue or "").lower().strip()
    raw = str(symbol_or_base or "").upper().strip()
    if ":" in raw:
        prefix, rest = raw.split(":", 1)
        if not v and prefix.lower() in {"kraken", "binance", "alpaca", "capital"}:
            v = prefix.lower()
        raw = rest.strip()
    no_sep = raw.replace("/", "").replace("-", "").replace("_", "")

    # Direct checks for multi-leg / index / commodity symbols first
    if raw in GLOBAL_INDEX_SYMBOLS or no_sep in GLOBAL_INDEX_SYMBOLS:
        return _build_asset_dict(raw, "global_index", "global_index", "global_indices")

    if raw in PHYSICAL_COMMODITY_SYMBOLS or no_sep in PHYSICAL_COMMODITY_SYMBOLS:
        return _build_asset_dict(raw, "commodity", "commodity", "commodities_energy_metals")

    if no_sep in FOREX_PAIR_SYMBOLS:
        b, q = FOREX_PAIR_SYMBOLS[no_sep]
        d = _build_asset_dict(no_sep, "fiat_currency", "fiat_currency", "global_forex")
        d["peg_currency"] = b
        d["quote_currency"] = q
        return d

    base = normalize_asset_code(raw, venue=v)
    if base not in KNOWN_SINGLE_ASSETS and ("/" in raw or "-" in raw or len(no_sep) > 5):
        parsed_base, parsed_quote = split_exchange_pair(raw, venue=v)
        if parsed_base:
            base = parsed_base
            # Re-check FX pair if both legs are fiat
            if base in FIAT_CURRENCIES and parsed_quote in FIAT_CURRENCIES and base != parsed_quote:
                d = _build_asset_dict(base, "fiat_currency", "fiat_currency", "global_forex")
                d["peg_currency"] = base
                return d

    if base in STABLECOIN_BASES:
        d = _build_asset_dict(base, "stablecoin", "stablecoin", "digital_assets_crypto")
        d["peg_currency"] = STABLECOIN_PEG_MAP[base]
        return d

    if base in FIAT_CURRENCIES:
        d = _build_asset_dict(base, "fiat_currency", "fiat_currency", "global_forex")
        d["peg_currency"] = base
        return d

    if base in TOKENIZED_COMMODITY_BASES:
        return _build_asset_dict(base, "commodity", "tokenized_precious_metal", "commodities_energy_metals")

    if base in PHYSICAL_COMMODITY_SYMBOLS:
        return _build_asset_dict(base, "commodity", "commodity", "commodities_energy_metals")

    if _is_memecoin_base(base):
        return _build_asset_dict(base, "memecoin", "memecoin", "digital_assets_crypto")

    if base in EQUITY_SYMBOLS and v not in {"kraken", "binance"}:
        return _build_asset_dict(base, "equity", "equity", "us_equities_etfs")

    if v == "alpaca" and base.isalpha() and len(base) <= 5 and base not in ALL_KNOWN_CRYPTO_BASES:
        return _build_asset_dict(base, "equity", "equity", "us_equities_etfs")

    if base in CRYPTO_MAJOR_BASES:
        return _build_asset_dict(base, "crypto", "crypto_major", "digital_assets_crypto")
    if base in CRYPTO_L1_L2_BASES:
        return _build_asset_dict(base, "crypto", "crypto_l1_l2", "digital_assets_crypto")
    if base in CRYPTO_DEFI_RWA_BASES:
        return _build_asset_dict(base, "crypto", "crypto_defi_rwa", "digital_assets_crypto")
    if base in CRYPTO_AI_DEPIN_BASES:
        return _build_asset_dict(base, "crypto", "crypto_ai_depin", "digital_assets_crypto")
    if base in CRYPTO_GAMING_NFT_BASES:
        return _build_asset_dict(base, "crypto", "crypto_gaming_nft", "digital_assets_crypto")

    if base in EQUITY_SYMBOLS:
        # Equity ticker symbol when venue omitted
        return _build_asset_dict(base, "equity", "equity", "us_equities_etfs")

    return _build_asset_dict(base, "crypto", "crypto_altcoin", "digital_assets_crypto")


def _build_asset_dict(
    base: str,
    asset_category: str,
    sub_category: str,
    legacy_asset_class: str,
) -> dict[str, Any]:
    prof = CATEGORY_PROFILES.get(sub_category) or CATEGORY_PROFILES.get(asset_category) or CATEGORY_PROFILES["crypto_altcoin"]
    return {
        "base": base,
        "asset_category": asset_category,
        "sub_category": sub_category,
        "legacy_asset_class": legacy_asset_class,
        "peg_currency": None,
        "sigma_15m_pct": float(prof["sigma_15m_pct"]),
        "category_sizing_weight": float(prof["category_sizing_weight"]),
        "max_recommended_leverage": int(prof["max_recommended_leverage"]),
        "spread_floor_bps": float(prof["spread_floor_bps"]),
        "slippage_bps": float(prof["slippage_bps"]),
    }


def classify_instrument(
    pair: str,
    *,
    base: str = "",
    quote: str = "",
    venue: str = "",
) -> dict[str, Any]:
    """Classify a full tradable pair into base/quote categories, pair archetype, and directional tradability."""
    v = str(venue or "").lower().strip()
    raw_pair = str(pair or "").upper().strip()
    if ":" in raw_pair:
        prefix, rest = raw_pair.split(":", 1)
        if not v and prefix.lower() in {"kraken", "binance", "alpaca", "capital"}:
            v = prefix.lower()
        raw_pair = rest.strip()

    parsed_base, parsed_quote = split_exchange_pair(raw_pair, venue=v)
    norm_base = normalize_asset_code(base, venue=v) if base else parsed_base
    norm_quote = normalize_asset_code(quote, venue=v) if quote else parsed_quote
    if not norm_base:
        norm_base = normalize_asset_code(raw_pair, venue=v)

    # Check if the raw pair itself is an index or physical commodity (e.g. GOLD, US100, OIL_CRUDE)
    no_sep = raw_pair.replace("/", "").replace("-", "").replace("_", "")
    if raw_pair in GLOBAL_INDEX_SYMBOLS or no_sep in GLOBAL_INDEX_SYMBOLS:
        base_info = classify_asset(raw_pair, venue=v)
        quote_info = classify_asset("USD", venue=v)
        return {
            **base_info,
            "pair": raw_pair,
            "venue": v,
            "quote": "USD",
            "quote_category": "fiat_currency",
            "pair_archetype": "index_pair",
            "directional_tradable": True,
        }
    if raw_pair in PHYSICAL_COMMODITY_SYMBOLS or no_sep in PHYSICAL_COMMODITY_SYMBOLS:
        base_info = classify_asset(raw_pair, venue=v)
        quote_info = classify_asset("USD", venue=v)
        return {
            **base_info,
            "pair": raw_pair,
            "venue": v,
            "quote": "USD",
            "quote_category": "fiat_currency",
            "pair_archetype": "commodity_pair",
            "directional_tradable": True,
        }

    base_info = classify_asset(norm_base, venue=v)
    quote_info = classify_asset(norm_quote, venue=v) if norm_quote else {"asset_category": "fiat_currency", "peg_currency": "USD"}

    b_cat = base_info["asset_category"]
    b_sub = base_info["sub_category"]
    q_cat = quote_info.get("asset_category", "fiat_currency")
    b_peg = base_info.get("peg_currency")
    q_peg = quote_info.get("peg_currency")

    directional_tradable = True
    legacy_class = base_info["legacy_asset_class"]

    if b_cat in {"stablecoin", "fiat_currency"} and q_cat in {"stablecoin", "fiat_currency"} and norm_quote:
        if b_peg and q_peg and b_peg == q_peg:
            pair_archetype = "stable_peg_pair"
            directional_tradable = False
            # Keep stable-peg under digital_assets_crypto legacy bucket if either leg is stablecoin
            legacy_class = "digital_assets_crypto" if ("stablecoin" in {b_cat, q_cat}) else "global_forex"
        else:
            pair_archetype = "fiat_forex_pair"
            directional_tradable = True
            legacy_class = "global_forex"
            # Treat EURC/USD or EUR/USDT with fiat FX volatility & sizing profile
            fx_prof = CATEGORY_PROFILES["fiat_currency"]
            base_info = {
                **base_info,
                "sigma_15m_pct": float(fx_prof["sigma_15m_pct"]),
                "category_sizing_weight": float(fx_prof["category_sizing_weight"]),
                "max_recommended_leverage": int(fx_prof["max_recommended_leverage"]),
                "spread_floor_bps": float(fx_prof["spread_floor_bps"]),
                "slippage_bps": float(fx_prof["slippage_bps"]),
            }
    elif b_cat == "commodity":
        pair_archetype = "tokenized_commodity_pair" if b_sub == "tokenized_precious_metal" else "commodity_pair"
    elif b_cat == "memecoin":
        pair_archetype = "memecoin_pair"
    elif b_cat == "equity":
        pair_archetype = "equity_pair"
    elif b_cat == "global_index":
        pair_archetype = "index_pair"
    elif norm_quote in {"BTC", "ETH", "BNB", "SOL", "XRP"}:
        pair_archetype = "crypto_cross_pair"
    elif b_sub == "crypto_major":
        pair_archetype = "crypto_major_pair"
    elif b_sub in {"crypto_l1_l2", "crypto_defi_rwa", "crypto_ai_depin", "crypto_gaming_nft"}:
        pair_archetype = "crypto_sector_pair"
    else:
        pair_archetype = "crypto_alt_pair"

    return {
        **base_info,
        "legacy_asset_class": legacy_class,
        "pair": raw_pair,
        "venue": v,
        "base": norm_base,
        "quote": norm_quote or "USD",
        "quote_category": q_cat,
        "pair_archetype": pair_archetype,
        "directional_tradable": directional_tradable,
    }


def taxonomy_bucket(tax: Mapping[str, Any]) -> str:
    """Canonical bucket key used across taxonomy, correlation, energy flow, calibration, and backtesting."""
    cat = str(tax.get("asset_category") or "crypto")
    sub = str(tax.get("sub_category") or cat)
    return sub if cat == "crypto" else cat


def compute_pair_pricing_structure(
    venue: str,
    market_type: str,
    pair: str,
    *,
    price: float = 0.0,
    bid: float = 0.0,
    ask: float = 0.0,
    quote_usd: float = 10.0,
    fee_rate_override: float | None = None,
    leverage: int = 1,
    min_profit_usd: float = 0.01,
    taxonomy: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute exact venue + market-type + category pricing structure and break-even hurdle."""
    v = str(venue or "kraken").lower().strip()
    mt = str(market_type or "spot").lower().strip()
    tax = dict(taxonomy) if isinstance(taxonomy, Mapping) else classify_instrument(pair, venue=v)

    archetype = str(tax.get("pair_archetype") or "crypto_alt_pair")
    asset_cat = str(tax.get("asset_category") or "crypto")
    quote_ccy = str(tax.get("quote") or "USD").upper()
    quote_val = max(0.0, _finite_float(quote_usd, 10.0))
    px = max(0.0, _finite_float(price, 0.0))
    b_px = max(0.0, _finite_float(bid, 0.0))
    a_px = max(0.0, _finite_float(ask, 0.0))
    lev = max(1, int(leverage or 1))
    min_prof = max(0.0, _finite_float(min_profit_usd, 0.01))

    maker_fee_bps = 25.0
    taker_fee_bps = 40.0
    margin_open_fee_bps = 0.0
    margin_rollover_4h_bps = 0.0
    regulatory_exit_usd = 0.0
    min_notional_usd = 5.0
    fee_schedule_type = f"{v}_{mt}"

    if v == "kraken":
        is_stable_fx = archetype in {"stable_peg_pair", "fiat_forex_pair"}
        if is_stable_fx:
            maker_fee_bps = 20.0
            taker_fee_bps = 20.0
            fee_schedule_type = "kraken_stable_fx"
        else:
            # Reflect real observed Kraken retail/account taker fee (80 bps default, env-overridable)
            # so breakeven & EV gates never underestimate round-trip fee friction.
            krk_taker = _finite_float(os.getenv("KRAKEN_TAKER_FEE_BPS", "80.0"), 80.0)
            krk_maker = _finite_float(os.getenv("KRAKEN_MAKER_FEE_BPS", "50.0"), 50.0)
            maker_fee_bps = max(10.0, krk_maker)
            taker_fee_bps = max(20.0, krk_taker)
            fee_schedule_type = "kraken_spot_crypto"
        if mt == "margin":
            margin_open_fee_bps = 1.0 if is_stable_fx else 2.0
            margin_rollover_4h_bps = 1.0 if is_stable_fx else 2.0
            fee_schedule_type = "kraken_margin"
        min_notional_usd = 5.0
    elif v == "binance":
        maker_fee_bps = 0.0 if quote_ccy == "FDUSD" else 10.0
        taker_fee_bps = 10.0
        fee_schedule_type = "binance_spot_zero_maker_fdusd" if quote_ccy == "FDUSD" else "binance_spot"
        min_notional_usd = 5.0
        if mt == "margin":
            maker_fee_bps = 10.0
            margin_rollover_4h_bps = 0.5
            fee_schedule_type = "binance_margin"
            min_notional_usd = 10.0
    elif v == "alpaca":
        if asset_cat in {"equity", "global_index"}:
            maker_fee_bps = 0.0
            taker_fee_bps = 0.0
            # SEC ($27.80/$1M) + FINRA TAF ($0.000166/sh) proportional on fractional shares, capped at $0.01
            regulatory_exit_usd = round(max(0.0005, min(0.01, quote_val * 0.0003)), 6) if quote_val > 0 else 0.0005
            fee_schedule_type = "alpaca_us_equity"
            min_notional_usd = 1.0
        else:
            maker_fee_bps = 15.0
            taker_fee_bps = 25.0
            fee_schedule_type = "alpaca_crypto"
            min_notional_usd = 1.0
    elif v == "capital":
        maker_fee_bps = 0.0
        taker_fee_bps = 0.0
        margin_rollover_4h_bps = 0.2
        fee_schedule_type = "capital_cfd_spread_only"
        min_notional_usd = 1.0

    if fee_rate_override is not None and _finite_float(fee_rate_override, -1.0) >= 0.0:
        override_bps = float(fee_rate_override) * 10_000.0
        taker_fee_bps = override_bps
        maker_fee_bps = min(maker_fee_bps, override_bps)

    spread_floor_bps = float(tax.get("spread_floor_bps", 8.0) or 8.0)
    if a_px > b_px > 0.0:
        mid = (a_px + b_px) / 2.0
        raw_spread_bps = ((a_px - b_px) / mid) * 10_000.0
        live_spread_bps = min(500.0, max(0.0, raw_spread_bps))
        spread_source = "live_bid_ask"
    else:
        raw_spread_bps = spread_floor_bps
        live_spread_bps = spread_floor_bps
        spread_source = "category_floor"

    slippage_bps = float(tax.get("slippage_bps", 5.0) or 5.0)
    round_trip_fee_bps = 2.0 * taker_fee_bps
    round_trip_cost_bps = round_trip_fee_bps + live_spread_bps + slippage_bps + margin_open_fee_bps + margin_rollover_4h_bps

    entry_fee_usd = quote_val * (taker_fee_bps / 10_000.0)
    exit_fee_usd = quote_val * (taker_fee_bps / 10_000.0) + regulatory_exit_usd
    spread_slippage_usd = quote_val * ((live_spread_bps + slippage_bps) / 10_000.0)
    margin_financing_usd = quote_val * ((margin_open_fee_bps + margin_rollover_4h_bps) / 10_000.0)
    round_trip_cost_usd = entry_fee_usd + exit_fee_usd + spread_slippage_usd + margin_financing_usd
    required_move_usd = round_trip_cost_usd + min_prof
    break_even_move_pct = (required_move_usd / quote_val * 100.0) if quote_val > 0.0 else (round_trip_cost_bps / 100.0)

    return {
        "schema_version": 1,
        "venue": v,
        "market_type": mt,
        "pair": tax.get("pair") or pair,
        "base": tax.get("base"),
        "quote": quote_ccy,
        "asset_category": asset_cat,
        "sub_category": tax.get("sub_category"),
        "pair_archetype": archetype,
        "directional_tradable": bool(tax.get("directional_tradable", True)),
        "fee_schedule_type": fee_schedule_type,
        "price": round(px, 8),
        "quote_usd": round(quote_val, 6),
        "leverage": lev,
        "max_recommended_leverage": int(tax.get("max_recommended_leverage", 3) or 3),
        "min_notional_usd": round(min_notional_usd, 4),
        "maker_fee_bps": round(maker_fee_bps, 4),
        "taker_fee_bps": round(taker_fee_bps, 4),
        "live_spread_bps": round(live_spread_bps, 4),
        "raw_spread_bps": round(raw_spread_bps, 4),
        "spread_source": spread_source,
        "slippage_bps": round(slippage_bps, 4),
        "margin_open_fee_bps": round(margin_open_fee_bps, 4),
        "margin_rollover_4h_bps": round(margin_rollover_4h_bps, 4),
        "round_trip_fee_bps": round(round_trip_fee_bps, 4),
        "round_trip_cost_bps": round(round_trip_cost_bps, 4),
        "round_trip_cost_pct": round(round_trip_cost_bps / 100.0, 6),
        "estimated_entry_fee_usd": round(entry_fee_usd, 8),
        "estimated_exit_fee_usd": round(exit_fee_usd, 8),
        "estimated_spread_slippage_usd": round(spread_slippage_usd, 8),
        "estimated_margin_financing_usd": round(margin_financing_usd, 8),
        "estimated_round_trip_cost_usd": round(round_trip_cost_usd, 8),
        "min_profit_usd": round(min_prof, 6),
        "required_move_usd": round(required_move_usd, 8),
        "break_even_move_pct": round(break_even_move_pct, 6),
    }


def summarize_substrate_taxonomy(ticker_cache: Mapping[str, Any]) -> dict[str, Any]:
    """Summarize categorized global asset counts, peg health, and venue pricing structure."""
    per_category: Counter[str] = Counter()
    per_sub_category: Counter[str] = Counter()
    per_pair_archetype: Counter[str] = Counter()
    cat_changes: dict[str, list[float]] = {}
    cat_spreads: dict[str, list[float]] = {}
    cat_leaders: dict[str, dict[str, Any]] = {}
    directional_tradable_count = 0
    stable_peg_pair_count = 0
    peg_deviations: list[dict[str, Any]] = []
    seen_keys: set[str] = set()

    for key, row in (ticker_cache or {}).items():
        if not isinstance(row, Mapping):
            continue
        k_str = str(key)
        venue = str(row.get("exchange") or (k_str.split(":", 1)[0] if ":" in k_str else "")).lower().strip()
        pair = str(row.get("pair") or (k_str.split(":", 1)[-1] if ":" in k_str else k_str)).upper().strip()
        dedup_key = f"{venue}:{pair}"
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)

        price = _finite_float(row.get("price"), 0.0)
        if price <= 0.0:
            continue

        tax = classify_instrument(
            pair,
            base=str(row.get("base") or ""),
            quote=str(row.get("quote") or ""),
            venue=venue,
        )
        cat = str(tax["asset_category"])
        sub = str(tax["sub_category"])
        arch = str(tax["pair_archetype"])
        tradable = bool(tax["directional_tradable"])

        per_category[cat] += 1
        per_sub_category[sub] += 1
        per_pair_archetype[arch] += 1
        if tradable:
            directional_tradable_count += 1
        if arch == "stable_peg_pair":
            stable_peg_pair_count += 1
            if 0.5 <= price <= 1.5:
                dev_bps = abs(price - 1.0) * 10_000.0
                peg_deviations.append(
                    {
                        "pair": pair,
                        "venue": venue,
                        "base": tax["base"],
                        "quote": tax["quote"],
                        "price": round(price, 6),
                        "deviation_bps": round(dev_bps, 2),
                    }
                )

        chg = _finite_float(row.get("change24h", row.get("change_24h", row.get("change_pct"))), 0.0)
        bid = _finite_float(row.get("bid"), 0.0)
        ask = _finite_float(row.get("ask"), 0.0)
        spread_bps = ((ask - bid) / ((ask + bid) / 2.0) * 10_000.0) if (ask > bid > 0.0) else float(tax["spread_floor_bps"])
        spread_bps = min(500.0, max(0.0, spread_bps))

        # Track directional metrics for each fine sub-category
        bucket = sub if cat == "crypto" else cat
        if tradable or bucket == "stablecoin":
            cat_changes.setdefault(bucket, []).append(chg)
            cat_spreads.setdefault(bucket, []).append(spread_bps)
            prev_leader = cat_leaders.get(bucket)
            if prev_leader is None or abs(chg) > abs(float(prev_leader.get("change_24h_pct", 0.0))):
                cat_leaders[bucket] = {
                    "symbol": tax["base"],
                    "pair": pair,
                    "venue": venue,
                    "price": round(price, 8),
                    "change_24h_pct": round(chg, 4),
                    "spread_bps": round(spread_bps, 2),
                }

    peg_deviations.sort(key=lambda item: float(item["deviation_bps"]), reverse=True)
    avg_peg_dev_bps = (
        round(sum(float(item["deviation_bps"]) for item in peg_deviations) / len(peg_deviations), 2)
        if peg_deviations
        else 0.0
    )
    max_peg_dev_bps = round(float(peg_deviations[0]["deviation_bps"]), 2) if peg_deviations else 0.0
    stablecoin_peg_health = {
        "tracked_peg_pairs": len(peg_deviations),
        "avg_peg_deviation_bps": avg_peg_dev_bps,
        "max_peg_deviation_bps": max_peg_dev_bps,
        "depeg_stress": bool(max_peg_dev_bps >= 35.0),
        "status": "DEPEG_STRESS" if max_peg_dev_bps >= 35.0 else "STABLE_PEG_INTACT",
        "top_deviations": peg_deviations[:6],
    }

    category_metrics: dict[str, dict[str, Any]] = {}
    for bucket in (
        "crypto_major",
        "crypto_l1_l2",
        "crypto_defi_rwa",
        "crypto_ai_depin",
        "crypto_gaming_nft",
        "crypto_altcoin",
        "memecoin",
        "commodity",
        "fiat_currency",
        "stablecoin",
        "equity",
        "global_index",
    ):
        chgs = cat_changes.get(bucket) or []
        sprs = cat_spreads.get(bucket) or []
        avg_chg = round(sum(chgs) / len(chgs), 4) if chgs else 0.0
        avg_spr = round(sum(sprs) / len(sprs), 2) if sprs else 0.0
        bias = "INFLOW_BULLISH" if avg_chg >= 0.20 else "OUTFLOW_BEARISH" if avg_chg <= -0.20 else "BALANCED"
        category_metrics[bucket] = {
            "count": int(per_sub_category.get(bucket, per_category.get(bucket, 0))),
            "avg_change_24h_pct": avg_chg,
            "avg_spread_bps": avg_spr,
            "flow_bias": bias if chgs else "NO_DATA",
            "leader": cat_leaders.get(bucket),
        }

    # Representative venue pricing-structure reference hurdles (10 USD reference notional)
    pricing_structure_summary = {
        "kraken_spot_crypto": compute_pair_pricing_structure("kraken", "spot", "BTCUSD", quote_usd=10.0),
        "kraken_spot_memecoin": compute_pair_pricing_structure("kraken", "spot", "PEPEUSD", quote_usd=10.0),
        "kraken_spot_stable_fx": compute_pair_pricing_structure("kraken", "spot", "GBPUSD", quote_usd=10.0),
        "kraken_margin_crypto": compute_pair_pricing_structure("kraken", "margin", "BTCUSD", quote_usd=10.0, leverage=3),
        "binance_spot_crypto": compute_pair_pricing_structure("binance", "spot", "BTCUSDC", quote_usd=10.0),
        "binance_spot_memecoin": compute_pair_pricing_structure("binance", "spot", "PEPEUSDC", quote_usd=10.0),
        "binance_margin_crypto": compute_pair_pricing_structure("binance", "margin", "BTCUSDT", quote_usd=10.0, leverage=3),
        "alpaca_spot_equity": compute_pair_pricing_structure("alpaca", "spot", "NVDA", quote_usd=10.0),
        "capital_cfd_commodity": compute_pair_pricing_structure("capital", "cfd", "GOLD", quote_usd=10.0),
        "capital_cfd_forex": compute_pair_pricing_structure("capital", "cfd", "GBPUSD", quote_usd=10.0),
    }

    return {
        "per_category": {
            "crypto": int(per_category.get("crypto", 0)),
            "memecoin": int(per_category.get("memecoin", 0)),
            "stablecoin": int(per_category.get("stablecoin", 0)),
            "fiat_currency": int(per_category.get("fiat_currency", 0)),
            "commodity": int(per_category.get("commodity", 0)),
            "equity": int(per_category.get("equity", 0)),
            "global_index": int(per_category.get("global_index", 0)),
        },
        "per_sub_category": {
            "crypto_major": int(per_sub_category.get("crypto_major", 0)),
            "crypto_l1_l2": int(per_sub_category.get("crypto_l1_l2", 0)),
            "crypto_defi_rwa": int(per_sub_category.get("crypto_defi_rwa", 0)),
            "crypto_ai_depin": int(per_sub_category.get("crypto_ai_depin", 0)),
            "crypto_gaming_nft": int(per_sub_category.get("crypto_gaming_nft", 0)),
            "crypto_altcoin": int(per_sub_category.get("crypto_altcoin", 0)),
            "memecoin": int(per_sub_category.get("memecoin", 0)),
            "stablecoin": int(per_sub_category.get("stablecoin", 0)),
            "fiat_currency": int(per_sub_category.get("fiat_currency", 0)),
            "commodity": int(per_sub_category.get("commodity", 0)),
            "tokenized_precious_metal": int(per_sub_category.get("tokenized_precious_metal", 0)),
            "equity": int(per_sub_category.get("equity", 0)),
            "global_index": int(per_sub_category.get("global_index", 0)),
        },
        "per_pair_archetype": dict(per_pair_archetype),
        "directional_tradable_count": directional_tradable_count,
        "stable_peg_pair_count": stable_peg_pair_count,
        "stablecoin_peg_health": stablecoin_peg_health,
        "category_metrics": category_metrics,
        "pricing_structure_summary": {
            k: {
                "venue": v["venue"],
                "market_type": v["market_type"],
                "fee_schedule_type": v["fee_schedule_type"],
                "maker_fee_bps": v["maker_fee_bps"],
                "taker_fee_bps": v["taker_fee_bps"],
                "live_spread_bps": v["live_spread_bps"],
                "slippage_bps": v["slippage_bps"],
                "margin_open_fee_bps": v["margin_open_fee_bps"],
                "margin_rollover_4h_bps": v["margin_rollover_4h_bps"],
                "round_trip_cost_bps": v["round_trip_cost_bps"],
                "break_even_move_pct": v["break_even_move_pct"],
                "min_notional_usd": v["min_notional_usd"],
            }
            for k, v in pricing_structure_summary.items()
        },
    }
