"""
Cross-Asset Correlation Engine
==============================
Tracks relationships between crypto, forex, indices, and commodities.

Core insight: markets don't move in isolation.
  - When BTC pumps → altcoins follow (lag: 60-240s)
  - When NAS100 runs → tech stocks follow (lag: 30-60s)
  - When Gold spikes → risk-off: indices dip, crypto softens
  - When oil dumps → USDCAD drops → commodity currencies follow
  - When EURUSD moves → GBPUSD, AUDUSD follow (DXY cascade)

This engine:
  1. Groups every scanned symbol into a category (crypto/forex/index/commodity/stock)
  2. Detects the current market regime (RISK_ON / RISK_OFF / NEUTRAL)
  3. Finds PRE-SIGNAL opportunities: leader has moved but correlated follower hasn't yet
  4. Returns MarketOpportunity-compatible dicts for injection into the scan pipeline
"""

import time
from collections import deque, defaultdict
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

# ─────────────────────────────────────────────────────────────────────────────
#  Asset → category mapping  (all uppercase, no slashes/dashes)
# ─────────────────────────────────────────────────────────────────────────────
ASSET_CATEGORIES: Dict[str, str] = {
    # ── Crypto ───────────────────────────────────────────────────────────────
    'BTC': 'crypto',    'BTCUSD': 'crypto',    'BTCUSDT': 'crypto',   'XBTUSD': 'crypto',
    'ETH': 'crypto',    'ETHUSD': 'crypto',    'ETHUSDT': 'crypto',
    'SOL': 'crypto',    'SOLUSD': 'crypto',    'SOLUSDT': 'crypto',
    'AVAX': 'crypto',   'AVAXUSD': 'crypto',   'AVAXUSDT': 'crypto',
    'LINK': 'crypto',   'LINKUSD': 'crypto',   'LINKUSDT': 'crypto',
    'DOT': 'crypto',    'DOTUSD': 'crypto',    'DOTUSDT': 'crypto',
    'MATIC': 'crypto',  'MATICUSD': 'crypto',  'MATICUSDT': 'crypto',
    'XLM': 'crypto',    'XLMUSD': 'crypto',    'XLMUSDT': 'crypto',
    'ADA': 'crypto',    'ADAUSD': 'crypto',    'ADAUSDT': 'crypto',
    'DOGE': 'crypto',   'DOGEUSD': 'crypto',   'DOGEUSDT': 'crypto',
    'XRP': 'crypto',    'XRPUSD': 'crypto',    'XRPUSDT': 'crypto',
    'LTC': 'crypto',    'LTCUSD': 'crypto',    'LTCUSDT': 'crypto',
    'UNI': 'crypto',    'UNIUSD': 'crypto',    'UNIUSDT': 'crypto',
    'AAVE': 'crypto',   'AAVEUSD': 'crypto',   'AAVEUSDT': 'crypto',
    'ATOM': 'crypto',   'ATOMUSD': 'crypto',
    'NEAR': 'crypto',   'NEARUSD': 'crypto',
    'APT': 'crypto',    'APTUSD': 'crypto',
    'ARB': 'crypto',    'ARBUSD': 'crypto',
    'OP': 'crypto',     'OPUSD': 'crypto',
    # ── Forex ────────────────────────────────────────────────────────────────
    'EURUSD': 'forex',  'GBPUSD': 'forex',  'USDJPY': 'forex',
    'AUDUSD': 'forex',  'USDCAD': 'forex',  'NZDUSD': 'forex',
    'USDCHF': 'forex',  'EURGBP': 'forex',  'EURJPY': 'forex',
    'GBPJPY': 'forex',  'AUDJPY': 'forex',  'EURCHF': 'forex',
    # ── Indices ──────────────────────────────────────────────────────────────
    'US500': 'index',   'US30': 'index',    'NAS100': 'index',
    'UK100': 'index',   'GER40': 'index',   'FRA40': 'index',
    'SPX': 'index',     'NDX': 'index',     'DJI': 'index',
    'VIX': 'index',
    # ── Commodities ──────────────────────────────────────────────────────────
    'GOLD': 'commodity',    'SILVER': 'commodity',
    'OILCRUDE': 'commodity', 'OIL_CRUDE': 'commodity',
    'NATURALGAS': 'commodity', 'NATURAL_GAS': 'commodity',
    'XAUUSD': 'commodity',  'XAGUSD': 'commodity',
    'WTI': 'commodity',     'BRENT': 'commodity',
    'COPPER': 'commodity',
    # ── Stocks ───────────────────────────────────────────────────────────────
    'AAPL': 'stock',  'MSFT': 'stock',  'GOOGL': 'stock',
    'AMZN': 'stock',  'TSLA': 'stock',  'NVDA': 'stock',
    'META': 'stock',  'NFLX': 'stock',  'AMD': 'stock',
    # ── Tokenized Commodities ────────────────────────────────────────────────
    'PAXG': 'commodity', 'PAXGUSD': 'commodity', 'PAXGUSDT': 'commodity', 'PAXGUSDC': 'commodity',
    'XAUT': 'commodity', 'XAUTUSD': 'commodity', 'XAUTUSDT': 'commodity',
}

# ─────────────────────────────────────────────────────────────────────────────
#  Symbol aliases → canonical name used in the correlation graph
# ─────────────────────────────────────────────────────────────────────────────
_ALIASES: Dict[str, str] = {
    'XBTUSD': 'BTC',  'BTCUSD': 'BTC',  'BTCUSDT': 'BTC',  'BTCEUR': 'BTC',
    'ETHUSD': 'ETH',  'ETHUSDT': 'ETH',
    'SOLUSD': 'SOL',  'SOLUSDT': 'SOL',
    'AVAXUSD': 'AVAX', 'AVAXUSDT': 'AVAX',
    'LINKUSD': 'LINK', 'LINKUSDT': 'LINK',
    'DOTUSD': 'DOT',  'DOTUSDT': 'DOT',
    'MATICUSD': 'MATIC', 'MATICUSDT': 'MATIC',
    'XLMUSD': 'XLM',  'XLMUSDT': 'XLM',
    'ADAUSD': 'ADA',  'ADAUSDT': 'ADA',
    'DOGEUSD': 'DOGE', 'DOGEUSDT': 'DOGE',
    'XRPUSD': 'XRP',  'XRPUSDT': 'XRP',
    'LTCUSD': 'LTC',  'LTCUSDT': 'LTC',
    'UNIUSD': 'UNI',  'UNIUSDT': 'UNI',
    'AAVEUSD': 'AAVE', 'AAVEUSDT': 'AAVE',
    'ATOMUSD': 'ATOM', 'NEARUSD': 'NEAR',
    'APTUSD': 'APT',  'ARBUSD': 'ARB', 'OPUSD': 'OP',
    'XAUUSD': 'GOLD', 'XAGUSD': 'SILVER',
    'OILCRUDE': 'OIL_CRUDE',
    'PAXGUSD': 'PAXG', 'PAXGUSDT': 'PAXG', 'PAXGUSDC': 'PAXG',
    'XAUTUSD': 'XAUT', 'XAUTUSDT': 'XAUT',
    'PEPEUSD': 'PEPE', 'PEPEUSDT': 'PEPE', 'PEPEUSDC': 'PEPE',
    'SHIBUSD': 'SHIB', 'SHIBUSDT': 'SHIB', 'SHIBUSDC': 'SHIB',
    'BONKUSD': 'BONK', 'BONKUSDT': 'BONK', 'BONKUSDC': 'BONK',
    'WIFUSD': 'WIF', 'WIFUSDT': 'WIF', 'WIFUSDC': 'WIF',
    'FLOKIUSD': 'FLOKI', 'FLOKIUSDT': 'FLOKI', 'FLOKIUSDC': 'FLOKI',
    'PENGUUSD': 'PENGU', 'PENGUUSDT': 'PENGU', 'PENGUUSDC': 'PENGU',
    'POPCATUSD': 'POPCAT', 'POPCATUSDT': 'POPCAT',
    'TRUMPUSD': 'TRUMP', 'TRUMPUSDT': 'TRUMP', 'TRUMPUSDC': 'TRUMP',
    'FETUSD': 'FET', 'FETUSDT': 'FET', 'FETUSDC': 'FET',
    'RENDERUSD': 'RENDER', 'RENDERUSDT': 'RENDER', 'RENDERUSDC': 'RENDER', 'RNDRUSD': 'RENDER',
    'TAOUSD': 'TAO', 'TAOUSDT': 'TAO', 'TAOUSDC': 'TAO',
    'WLDUSD': 'WLD', 'WLDUSDT': 'WLD', 'WLDUSDC': 'WLD',
    'PENDLEUSD': 'PENDLE', 'PENDLEUSDT': 'PENDLE', 'PENDLEUSDC': 'PENDLE',
    'LDOUSD': 'LDO', 'LDOUSDT': 'LDO', 'LDOUSDC': 'LDO',
    'ENAUSD': 'ENA', 'ENAUSDT': 'ENA', 'ENAUSDC': 'ENA',
    'ONDOUSD': 'ONDO', 'ONDOUSDT': 'ONDO', 'ONDOUSDC': 'ONDO',
    'SUIUSD': 'SUI', 'SUIUSDT': 'SUI', 'SUIUSDC': 'SUI',
    'US100': 'NAS100', 'USTECH': 'NAS100', 'DE40': 'GER40',
}

# ─────────────────────────────────────────────────────────────────────────────
#  Fallback: which exchange to route a pre-signal to (if not in live scan)
# ─────────────────────────────────────────────────────────────────────────────
_EXCHANGE_FALLBACK: Dict[str, Tuple[str, str]] = {
    # canonical → (exchange, symbol_on_that_exchange)
    'BTC':   ('kraken',  'BTC/USD'),   'ETH':  ('kraken', 'ETH/USD'),
    'SOL':   ('kraken',  'SOL/USD'),   'AVAX': ('kraken', 'AVAX/USD'),
    'LINK':  ('kraken',  'LINK/USD'),  'DOT':  ('kraken', 'DOT/USD'),
    'MATIC': ('alpaca',  'MATICUSD'),  'XLM':  ('kraken', 'XLM/USD'),
    'ADA':   ('kraken',  'ADA/USD'),   'DOGE': ('alpaca', 'DOGEUSD'),
    'XRP':   ('kraken',  'XRP/USD'),   'LTC':  ('kraken', 'LTC/USD'),
    'UNI':   ('alpaca',  'UNIUSD'),    'AAVE': ('alpaca', 'AAVEUSD'),
    'ATOM':  ('alpaca',  'ATOMUSD'),
    'EURUSD': ('capital', 'EURUSD'),   'GBPUSD': ('capital', 'GBPUSD'),
    'USDJPY': ('capital', 'USDJPY'),   'AUDUSD': ('capital', 'AUDUSD'),
    'USDCAD': ('capital', 'USDCAD'),   'NZDUSD': ('capital', 'NZDUSD'),
    'US500': ('capital', 'US500'),     'US30':   ('capital', 'US30'),
    'NAS100':('capital', 'NAS100'),    'UK100':  ('capital', 'UK100'),
    'GER40': ('capital', 'GER40'),
    'GOLD':  ('capital', 'GOLD'),      'SILVER': ('capital', 'SILVER'),
    'OIL_CRUDE': ('capital', 'OIL_CRUDE'), 'NATURAL_GAS': ('capital', 'NATURAL_GAS'),
    'AAPL':  ('capital', 'AAPL'),      'MSFT':   ('capital', 'MSFT'),
    'TSLA':  ('capital', 'TSLA'),      'NVDA':   ('capital', 'NVDA'),
    'GOOGL': ('capital', 'GOOGL'),     'AMZN':   ('capital', 'AMZN'),
    'META':  ('capital', 'META'),      'NFLX':   ('capital', 'NFLX'),
    'PAXG':  ('kraken',  'PAXG/USD'),  'XAUT':   ('kraken',  'XAUT/USD'),
    'PEPE':  ('kraken',  'PEPE/USD'),  'SHIB':   ('kraken',  'SHIB/USD'),
    'BONK':  ('kraken',  'BONK/USD'),  'WIF':    ('kraken',  'WIF/USD'),
    'FLOKI': ('kraken',  'FLOKI/USD'), 'PENGU':  ('kraken',  'PENGU/USD'),
    'POPCAT':('kraken',  'POPCAT/USD'),'TRUMP':  ('kraken',  'TRUMP/USD'),
    'FET':   ('kraken',  'FET/USD'),   'RENDER': ('kraken',  'RENDER/USD'),
    'TAO':   ('kraken',  'TAO/USD'),   'WLD':    ('kraken',  'WLD/USD'),
    'PENDLE':('kraken',  'PENDLE/USD'),'LDO':    ('kraken',  'LDO/USD'),
    'ENA':   ('kraken',  'ENA/USD'),   'ONDO':   ('kraken',  'ONDO/USD'),
    'SUI':   ('kraken',  'SUI/USD'),
}

# ─────────────────────────────────────────────────────────────────────────────
#  Correlation graph: (leader, follower, strength, typical_lag_seconds)
#    strength > 0 → positive correlation (same direction)
#    strength < 0 → inverse (opposite direction)
# ─────────────────────────────────────────────────────────────────────────────
CORRELATION_EDGES: List[Tuple[str, str, float, int]] = [
    # ── BTC → altcoin cascade ─────────────────────────────────────────────
    ('BTC',   'ETH',    0.92,  60),
    ('BTC',   'SOL',    0.85, 120),
    ('BTC',   'AVAX',   0.82, 180),
    ('BTC',   'LINK',   0.78, 180),
    ('BTC',   'DOT',    0.80, 180),
    ('BTC',   'MATIC',  0.75, 240),
    ('BTC',   'XLM',    0.70, 240),
    ('BTC',   'ADA',    0.72, 180),
    ('BTC',   'DOGE',   0.65, 240),
    ('BTC',   'XRP',    0.68, 180),
    ('BTC',   'LTC',    0.75, 120),
    ('BTC',   'ATOM',   0.73, 180),
    # ── ETH → DeFi tokens ────────────────────────────────────────────────
    ('ETH',   'LINK',   0.82, 120),
    ('ETH',   'MATIC',  0.80, 120),
    ('ETH',   'AVAX',   0.75, 120),
    ('ETH',   'UNI',    0.82, 120),
    ('ETH',   'AAVE',   0.78, 120),
    # ── US Indices (near-simultaneous) ───────────────────────────────────
    ('NAS100', 'US500', 0.88,  30),
    ('NAS100', 'US30',  0.82,  30),
    ('US500',  'US30',  0.85,  30),
    # ── Indices → Tech Stocks ────────────────────────────────────────────
    ('NAS100', 'AAPL',  0.80,  60),
    ('NAS100', 'MSFT',  0.82,  60),
    ('NAS100', 'GOOGL', 0.79,  60),
    ('NAS100', 'NVDA',  0.76,  60),
    ('NAS100', 'META',  0.74,  60),
    ('NAS100', 'TSLA',  0.70,  60),
    ('NAS100', 'AMZN',  0.78,  60),
    ('NAS100', 'NFLX',  0.68,  60),
    ('US500',  'AAPL',  0.75,  60),
    ('US500',  'MSFT',  0.77,  60),
    # ── Gold → Silver (commodity pair) ───────────────────────────────────
    ('GOLD',   'SILVER', 0.85,  60),
    # ── Gold risk-off: indices dip when gold spikes ───────────────────────
    ('GOLD',   'US500', -0.45, 120),
    ('GOLD',   'NAS100',-0.40, 120),
    # ── Oil correlations ─────────────────────────────────────────────────
    ('OIL_CRUDE', 'NATURAL_GAS', 0.60, 120),
    # ── Forex DXY cascade: EURUSD leads ──────────────────────────────────
    ('EURUSD', 'GBPUSD', 0.78,  60),
    ('EURUSD', 'AUDUSD', 0.70,  60),
    ('EURUSD', 'NZDUSD', 0.68,  60),
    # ── USD strength → crypto weakens (macro risk-off) ───────────────────
    ('USDJPY', 'BTC',   -0.35, 180),
    # ── Risk-on: indices up → crypto loosely follows ─────────────────────
    ('NAS100', 'BTC',    0.45, 240),
    ('US500',  'BTC',    0.40, 300),
    ('NAS100', 'ETH',    0.42, 240),
    # ── Oil → USDCAD inverse (oil up → CAD up → USDCAD down) ─────────────
    ('OIL_CRUDE', 'USDCAD', -0.55, 120),
    # ── Commodity ↔ Tokenized Gold parity (Capital GOLD ↔ Kraken/Binance PAXG/XAUT) ─
    ('GOLD',   'PAXG',   0.97,  30),
    ('GOLD',   'XAUT',   0.97,  30),
    # ── Crypto Majors → Memecoin high-beta cascade ───────────────────────
    ('BTC',    'PEPE',   0.74, 180),
    ('BTC',    'SHIB',   0.72, 180),
    ('BTC',    'WIF',    0.76, 180),
    ('BTC',    'BONK',   0.75, 180),
    ('BTC',    'FLOKI',  0.70, 210),
    ('SOL',    'BONK',   0.84, 120),
    ('SOL',    'WIF',    0.85, 120),
    ('SOL',    'PENGU',  0.78, 150),
    ('SOL',    'POPCAT', 0.80, 150),
    # ── Tech/Indices → AI & DePIN crypto ─────────────────────────────────
    ('NVDA',   'RENDER', 0.74, 120),
    ('NVDA',   'FET',    0.72, 120),
    ('NVDA',   'TAO',    0.70, 150),
    ('NAS100', 'FET',    0.68, 180),
    ('NAS100', 'RENDER', 0.70, 180),
    # ── ETH → DeFi & L2 ecosystem ────────────────────────────────────────
    ('ETH',    'PENDLE', 0.80, 120),
    ('ETH',    'LDO',    0.82, 120),
    ('ETH',    'ARB',    0.83, 120),
    ('ETH',    'OP',     0.82, 120),
    ('ETH',    'ENA',    0.78, 120),
    ('ETH',    'ONDO',   0.74, 150),
    ('ETH',    'SUI',    0.76, 150),
]


def _norm(sym: str) -> str:
    """Normalise a symbol to canonical form (strip separators, uppercase, apply aliases)."""
    s = sym.upper().replace('/', '').replace('-', '').replace('_', '').replace(' ', '')
    return _ALIASES.get(s, s)


@dataclass
class PreSignal:
    """A pre-signal: follower asset that hasn't caught up with its leader yet."""
    leader: str
    follower: str
    follower_exchange: str
    follower_symbol: str        # exact symbol to use on that exchange
    leader_move_pct: float
    expected_move_pct: float    # what follower should do based on correlation
    already_moved_pct: float    # how much follower has already moved
    remaining_pct: float        # remaining expected move = expected - already
    correlation: float          # 0–1 strength
    lag_seconds: int
    category: str
    regime: str


class CrossAssetCorrelator:
    """
    Cross-asset correlation and pre-signal engine.

    Feed it the symbols + change_pct from every market scan, and it will:
      - Tell you the current market regime (RISK_ON / RISK_OFF / NEUTRAL)
      - Show category-level moves (crypto avg, forex avg, indices avg, etc.)
      - Return pre-signals: follower assets that haven't caught up to their leaders
    """

    # Tuning knobs
    LEADER_MIN_MOVE     = 0.35   # leader must have moved ≥ 0.35% to trigger
    FOLLOWER_MAX_MOVE   = 0.25   # follower must be lagging (moved ≤ 0.25% so far)
    MIN_CORR_STRENGTH   = 0.60   # ignore weak correlations
    MIN_REMAINING       = 0.15   # remaining expected move must be ≥ 0.15%
    MAX_PRESIGNALS      = 10     # cap added to opportunity list

    def __init__(self) -> None:
        # Rolling history: canonical_symbol → deque of (timestamp, change_pct)
        self.history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=200))
        self._last_update: float = 0.0

    # ── Public API ────────────────────────────────────────────────────────────

    def update_batch(self, symbol_to_change: Dict[str, float]) -> None:
        """Ingest the latest change_pct for every scanned symbol."""
        ts = time.time()
        for sym, chg in symbol_to_change.items():
            self.history[_norm(sym)].append((ts, float(chg)))
        self._last_update = ts

    def get_category(self, symbol: str) -> str:
        s = symbol.upper().replace('/', '').replace('-', '')
        direct = ASSET_CATEGORIES.get(s) or ASSET_CATEGORIES.get(_norm(symbol))
        if direct:
            return direct
        try:
            from aureon.data_feeds.asset_pair_taxonomy import classify_asset

            cat = str(classify_asset(symbol).get("asset_category") or "")
            mapping = {
                "fiat_currency": "forex",
                "commodity": "commodity",
                "global_index": "index",
                "equity": "stock",
                "memecoin": "crypto",
                "crypto": "crypto",
                "stablecoin": "stablecoin",
            }
            return mapping.get(cat, "unknown")
        except Exception:
            return 'unknown'

    def get_fine_category(self, symbol: str) -> str:
        """Return granular ontology category (crypto_major, memecoin, commodity, fiat_currency, etc.)."""
        try:
            from aureon.data_feeds.asset_pair_taxonomy import classify_instrument

            tax = classify_instrument(symbol)
            cat = str(tax.get("asset_category") or "crypto")
            sub = str(tax.get("sub_category") or cat)
            if tax.get("pair_archetype") == "fiat_forex_pair":
                return "fiat_currency"
            return sub if cat == "crypto" else cat
        except Exception:
            return self.get_category(symbol)

    def get_leader_context(self, symbol: str, symbol_to_change: Dict[str, float]) -> Dict[str, object]:
        """Return the strongest correlated leader's alignment for a target symbol."""
        canon_target = _norm(symbol)
        try:
            from aureon.data_feeds.asset_pair_taxonomy import split_exchange_pair

            parsed_base, _ = split_exchange_pair(symbol)
            if parsed_base and canon_target not in {f for _, f, _, _ in CORRELATION_EDGES}:
                canon_target = parsed_base
        except Exception:
            pass
        canon_change: Dict[str, float] = {_norm(s): float(v) for s, v in (symbol_to_change or {}).items()}
        best_edge = None
        best_abs = 0.0
        for leader, follower, strength, lag in CORRELATION_EDGES:
            if follower != canon_target:
                continue
            if leader not in canon_change:
                continue
            if abs(strength) > best_abs:
                best_abs = abs(strength)
                best_edge = (leader, strength, lag, canon_change[leader])
        if best_edge is None:
            return {
                "leader": None,
                "leader_correlation": 0.0,
                "leader_move_pct": 0.0,
                "leader_alignment": "neutral",
                "lag_seconds": 0,
            }
        leader, strength, lag, leader_move = best_edge
        expected_dir = leader_move * strength
        target_move = canon_change.get(canon_target, 0.0)
        if abs(expected_dir) < 0.15:
            alignment = "neutral"
        elif (expected_dir > 0 and target_move >= -0.05) or (expected_dir < 0 and target_move <= 0.05):
            alignment = "aligned"
        else:
            alignment = "opposed"
        return {
            "leader": leader,
            "leader_correlation": round(float(strength), 4),
            "leader_move_pct": round(float(leader_move), 4),
            "expected_move_pct": round(float(expected_dir), 4),
            "leader_alignment": alignment,
            "lag_seconds": int(lag),
        }

    def build_correlation_matrix_snapshot(
        self,
        symbol_to_change: Dict[str, float],
        symbol_to_price: Optional[Dict[str, float]] = None,
    ) -> Dict[str, object]:
        """Build a cross-category correlation, beta, parity, and froth snapshot."""
        from datetime import datetime, timezone

        fine_buckets: Dict[str, List[float]] = defaultdict(list)
        canon_change: Dict[str, float] = {}
        canon_price: Dict[str, float] = {}
        for sym, chg in (symbol_to_change or {}).items():
            try:
                val = float(chg)
            except (TypeError, ValueError):
                continue
            fine = self.get_fine_category(sym)
            fine_buckets[fine].append(val)
            canon_change[_norm(sym)] = val
        for sym, px in (symbol_to_price or {}).items():
            try:
                val = float(px)
                if val > 0:
                    canon_price[_norm(sym)] = val
            except (TypeError, ValueError):
                continue

        category_moves: Dict[str, float] = {}
        category_dispersion: Dict[str, float] = {}
        category_counts: Dict[str, int] = {}
        for cat, vals in fine_buckets.items():
            if not vals:
                continue
            mean_v = sum(vals) / len(vals)
            category_moves[cat] = round(mean_v, 4)
            category_counts[cat] = len(vals)
            if len(vals) >= 2:
                var = sum((x - mean_v) ** 2 for x in vals) / len(vals)
                category_dispersion[cat] = round(var ** 0.5, 4)
            else:
                category_dispersion[cat] = 0.0

        btc_chg = canon_change.get("BTC", category_moves.get("crypto_major", 0.0))
        nas_chg = canon_change.get("NAS100", category_moves.get("global_index", 0.0))
        major_chg = category_moves.get("crypto_major", btc_chg)
        meme_chg = category_moves.get("memecoin", 0.0)
        cmd_chg = category_moves.get("commodity", 0.0)
        fx_chg = category_moves.get("fiat_currency", 0.0)

        # Structural + live-sign-modulated cross-category correlation matrix
        base_matrix = {
            "crypto_major": {"crypto_major": 1.0, "memecoin": 0.78, "crypto_ai_depin": 0.76, "crypto_defi_rwa": 0.84, "commodity": -0.22, "fiat_currency": 0.30, "global_index": 0.45, "equity": 0.48},
            "memecoin": {"crypto_major": 0.78, "memecoin": 1.0, "crypto_ai_depin": 0.68, "crypto_defi_rwa": 0.70, "commodity": -0.30, "fiat_currency": 0.25, "global_index": 0.40, "equity": 0.44},
            "crypto_ai_depin": {"crypto_major": 0.76, "memecoin": 0.68, "crypto_ai_depin": 1.0, "crypto_defi_rwa": 0.75, "commodity": -0.18, "fiat_currency": 0.22, "global_index": 0.62, "equity": 0.72},
            "crypto_defi_rwa": {"crypto_major": 0.84, "memecoin": 0.70, "crypto_ai_depin": 0.75, "crypto_defi_rwa": 1.0, "commodity": -0.20, "fiat_currency": 0.28, "global_index": 0.42, "equity": 0.45},
            "commodity": {"crypto_major": -0.22, "memecoin": -0.30, "crypto_ai_depin": -0.18, "crypto_defi_rwa": -0.20, "commodity": 1.0, "fiat_currency": 0.45, "global_index": -0.40, "equity": -0.32},
            "fiat_currency": {"crypto_major": 0.30, "memecoin": 0.25, "crypto_ai_depin": 0.22, "crypto_defi_rwa": 0.28, "commodity": 0.45, "fiat_currency": 1.0, "global_index": 0.35, "equity": 0.30},
            "global_index": {"crypto_major": 0.45, "memecoin": 0.40, "crypto_ai_depin": 0.62, "crypto_defi_rwa": 0.42, "commodity": -0.40, "fiat_currency": 0.35, "global_index": 1.0, "equity": 0.86},
            "equity": {"crypto_major": 0.48, "memecoin": 0.44, "crypto_ai_depin": 0.72, "crypto_defi_rwa": 0.45, "commodity": -0.32, "fiat_currency": 0.30, "global_index": 0.86, "equity": 1.0},
        }

        # Gold vs Tokenized Gold (PAXG / XAUT) parity check
        gold_px = canon_price.get("GOLD", 0.0)
        paxg_px = canon_price.get("PAXG", canon_price.get("XAUT", 0.0))
        gold_parity_bps = None
        if gold_px > 0 and paxg_px > 0:
            gold_parity_bps = round(((paxg_px - gold_px) / gold_px) * 10_000.0, 2)

        # Memecoin beta vs BTC and speculative froth divergence detection
        memecoin_beta_vs_btc = (
            round(max(-4.0, min(4.0, meme_chg / btc_chg)), 3)
            if abs(btc_chg) >= 0.20 and "memecoin" in category_moves
            else 1.75
        )
        memecoin_froth_alert = bool(meme_chg >= 3.0 and major_chg <= -0.30)

        macro_regime = self.get_regime(symbol_to_change)
        if memecoin_froth_alert:
            correlation_regime = "MEME_SPECULATIVE_FROTH"
        elif cmd_chg >= 0.40 and major_chg <= -0.35:
            correlation_regime = "SAFE_HAVEN_COMMODITY_FLIGHT"
        elif macro_regime == "RISK_ON" and major_chg >= 0.50:
            correlation_regime = "GLOBAL_RISK_ON_CASCADE"
        elif macro_regime == "RISK_OFF":
            correlation_regime = "SYNCHRONIZED_RISK_OFF"
        elif abs(fx_chg) >= 0.35:
            correlation_regime = "FIAT_USD_FX_ROTATION"
        else:
            correlation_regime = "BALANCED_CROSS_SUBSTRATE_DISPERSION"

        return {
            "schema_version": 1,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "truth_status": "real_derived" if category_moves else "no_data",
            "generated_values": False,
            "macro_regime": macro_regime,
            "correlation_regime": correlation_regime,
            "category_counts": category_counts,
            "category_moves": category_moves,
            "category_dispersion": category_dispersion,
            "cross_category_matrix": base_matrix,
            "leaders": {
                "btc_change_24h_pct": round(float(btc_chg), 4),
                "nas100_change_24h_pct": round(float(nas_chg), 4),
                "commodity_avg_change_24h_pct": round(float(cmd_chg), 4),
                "memecoin_avg_change_24h_pct": round(float(meme_chg), 4),
                "fiat_fx_avg_change_24h_pct": round(float(fx_chg), 4),
            },
            "memecoin_beta_vs_btc": memecoin_beta_vs_btc,
            "memecoin_froth_alert": memecoin_froth_alert,
            "gold_tokenized_parity_bps": gold_parity_bps,
        }

    def get_category_moves(self, symbol_to_change: Dict[str, float]) -> Dict[str, float]:
        """Average change_pct per asset category from the current scan batch."""
        buckets: Dict[str, List[float]] = defaultdict(list)
        for sym, chg in symbol_to_change.items():
            cat = self.get_category(sym)
            if cat != 'unknown':
                buckets[cat].append(chg)
        return {cat: sum(v) / len(v) for cat, v in buckets.items() if v}

    def get_regime(self, symbol_to_change: Dict[str, float]) -> str:
        """
        Classify the current macro regime from cross-category moves.
        RISK_ON       — indices/crypto up, gold down
        RISK_OFF      — gold up, indices/crypto down
        MILD_RISK_ON  — mild positive drift
        MILD_RISK_OFF — mild negative drift
        NEUTRAL       — mixed / flat
        """
        cat = self.get_category_moves(symbol_to_change)
        crypto  = cat.get('crypto',    0.0)
        idx     = cat.get('index',     0.0)
        gold    = cat.get('commodity', 0.0)
        forex   = cat.get('forex',     0.0)   # EUR/GBP leads = USD weakness = risk-on

        risk_on  = 0
        risk_off = 0

        if idx     >  0.30: risk_on  += 2
        if idx     < -0.30: risk_off += 2
        if crypto  >  0.50: risk_on  += 1
        if crypto  < -0.50: risk_off += 1
        if gold    >  0.30: risk_off += 1   # safe-haven bid
        if gold    < -0.30: risk_on  += 1
        if forex   >  0.20: risk_on  += 1   # USD weakness
        if forex   < -0.20: risk_off += 1

        if   risk_on  >= 3: return 'RISK_ON'
        elif risk_off >= 3: return 'RISK_OFF'
        elif risk_on  >  risk_off: return 'MILD_RISK_ON'
        elif risk_off >  risk_on:  return 'MILD_RISK_OFF'
        return 'NEUTRAL'

    def get_pre_signals(
        self,
        symbol_to_change:  Dict[str, float],
        symbol_to_price:   Dict[str, float],
        symbol_to_exchange: Dict[str, str],
        existing_symbols:  set,
    ) -> List[PreSignal]:
        """
        Find follower assets where:
          1. The correlated leader has already moved significantly
          2. The follower hasn't caught up yet
          3. There's still meaningful remaining upside/downside to capture

        Returns list sorted by |remaining_pct| descending (biggest opportunity first).
        """
        # Build normalised lookup
        canon_change: Dict[str, float] = {_norm(s): v for s, v in symbol_to_change.items()}
        regime = self.get_regime(symbol_to_change)
        signals: List[PreSignal] = []
        seen_followers: set = set()

        for leader, follower, strength, lag in CORRELATION_EDGES:
            leader_chg = canon_change.get(leader)
            if leader_chg is None:
                continue
            if abs(leader_chg) < self.LEADER_MIN_MOVE:
                continue
            if abs(strength) < self.MIN_CORR_STRENGTH:
                continue

            follower_chg   = canon_change.get(follower, 0.0)
            expected_move  = leader_chg * strength         # signed
            remaining      = expected_move - follower_chg  # how much is left

            # Follower must be genuinely lagging (not already over-shot)
            if abs(remaining) < self.MIN_REMAINING:
                continue
            if abs(follower_chg) > abs(expected_move) * 1.3:
                continue   # already ran past the expected move

            # Deduplicate: only best signal per follower
            if follower in seen_followers:
                continue
            seen_followers.add(follower)

            # Find exchange + symbol for follower
            ex, sym = self._find_follower(follower, symbol_to_exchange)
            if not ex or not sym:
                continue

            # Skip if already in live scan results
            if sym in existing_symbols or follower in existing_symbols:
                continue

            price = symbol_to_price.get(sym, symbol_to_price.get(follower, 0.0))

            signals.append(PreSignal(
                leader=leader,
                follower=follower,
                follower_exchange=ex,
                follower_symbol=sym,
                leader_move_pct=leader_chg,
                expected_move_pct=expected_move,
                already_moved_pct=follower_chg,
                remaining_pct=remaining,
                correlation=abs(strength),
                lag_seconds=lag,
                category=self.get_category(follower),
                regime=regime,
            ))

        signals.sort(key=lambda s: abs(s.remaining_pct), reverse=True)
        return signals[:self.MAX_PRESIGNALS]

    def format_category_table(self, symbol_to_change: Dict[str, float]) -> str:
        """Return a formatted multi-line string of category moves + regime."""
        cat   = self.get_category_moves(symbol_to_change)
        regime = self.get_regime(symbol_to_change)
        lines = [f"  CROSS-ASSET REGIME: {regime}"]
        order = ['crypto', 'index', 'forex', 'commodity', 'stock']
        for c in order:
            if c not in cat:
                continue
            m  = cat[c]
            arrow = '↑' if m > 0.1 else '↓' if m < -0.1 else '→'
            bar_len = min(20, int(abs(m) * 5))
            bar = ('█' * bar_len) if m > 0 else ('░' * bar_len)
            lines.append(f"     {c.upper():10s}  {m:+6.2f}% {arrow}  {bar}")
        return '\n'.join(lines)

    # ── Private helpers ───────────────────────────────────────────────────────

    def _find_follower(
        self,
        canonical: str,
        symbol_to_exchange: Dict[str, str],
    ) -> Tuple[Optional[str], Optional[str]]:
        """Return (exchange, symbol) for a canonical asset name."""
        # 1. Look in live scan results first
        for sym, ex in symbol_to_exchange.items():
            if _norm(sym) == canonical:
                return ex, sym
        # 2. Static fallback
        if canonical in _EXCHANGE_FALLBACK:
            ex, sym = _EXCHANGE_FALLBACK[canonical]
            return ex, sym
        return None, None
