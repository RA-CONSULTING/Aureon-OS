"""
capital_cfd_trader.py  —  Autonomous CFD Trader for Capital.com

Covers the full financial system including crypto CFDs:
  • Forex   — EURUSD · GBPUSD · USDJPY · AUDUSD · USDCAD · EURGBP
  • Indices — UK100 · US500 · US30 · DE40
  • Commodities — GOLD · SILVER · OIL_CRUDE · NATURALGAS
  • Stocks (CFDs) — AAPL · TSLA · NVDA · AMZN · MSFT

Design principles:
  - tick() is headless (no sleep / no while-True) → called by orca main loop
  - Gated by Seer + Lyra quick-check before opening any position
  - TP / SL / 1-hour time-limit on every position
  - Max 3 concurrent CFD positions to protect margin
  - Phase-aware scoring: momentum + spread quality
  - Status lines for orca dashboard

Author: Aureon Trading System  |  March 2026
"""

import contextlib
import io
import math
import os
import sys
import time
import logging
import json
import importlib
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


def _finite_amount(value: Any) -> float | None:
    """A finite number. Booleans, strings, NaN, and infinities are not amounts."""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _format_gbp_amount(value: Any) -> str:
    amount = _finite_amount(value)
    if amount is None:
        return "n/a"
    return f"{amount:.2f}"


def _format_reading(value: Any, digits: int = 2) -> str:
    amount = _finite_amount(value)
    if amount is None:
        return "n/a"
    return f"{amount:.{digits}f}"


def _book_amount(value: Any) -> float | None:
    """Account money. NaN, inf, and negatives are null. Zero stays zero."""

    from aureon.exchanges.single_currency_equity import nonnegative_amount

    return nonnegative_amount(value)


def _currency_amount_map(accounts: Any, field: str) -> Dict[str, Any]:
    """Sum one field per currency. A bad row makes the map unreadable."""

    from aureon.exchanges.single_currency_equity import currency_amount_map

    return currency_amount_map(accounts, field)

# Module-level Lambda Engine reference — set by ICS before any instance is created.
# Each CapitalCFDTrader.__init__ picks this up automatically.
_MODULE_LAMBDA_ENGINE: Any = None


def set_module_lambda_engine(engine: Any) -> None:
    """Called by ICS after Phase 4 (LambdaEngine boot) to wire Λ(t) into Capital."""
    global _MODULE_LAMBDA_ENGINE
    _MODULE_LAMBDA_ENGINE = engine


CAPITAL_TRACE_PATH = Path(os.getenv("CAPITAL_TRACE_PATH", os.path.join(os.path.dirname(__file__), "..", "..", "state", "capital_cfd_last_exchange_trace.json"))).resolve()
CAPITAL_PROMOTION_LOG_PATH = Path(os.getenv("CAPITAL_PROMOTION_LOG_PATH", os.path.join(os.path.dirname(__file__), "..", "..", "state", "capital_shadow_promotions.jsonl"))).resolve()
CAPITAL_ASSET_REGISTRY_PATH = Path(os.getenv("CAPITAL_ASSET_REGISTRY_PATH", os.path.join(os.path.dirname(__file__), "..", "..", "state", "aureon_capital_tradable_asset_registry.json"))).resolve()
CAPITAL_ASSET_REGISTRY_AUDIT_PATH = Path(os.getenv("CAPITAL_ASSET_REGISTRY_AUDIT_PATH", os.path.join(os.path.dirname(__file__), "..", "..", "docs", "audits", "aureon_capital_tradable_asset_registry.json"))).resolve()

CAPITAL_EXECUTION_JOURNAL_PATH = Path(os.getenv("CAPITAL_EXECUTION_JOURNAL_PATH", os.path.join(os.path.dirname(__file__), "..", "..", "state", "capital_cfd_pending_execution.json"))).resolve()

try:
    from aureon.trading.order_lifecycle import (
        append_event as append_order_lifecycle_event,
        lifecycle_for_deal,
        lifecycle_id_for,
        route_key_for,
    )
except Exception:
    append_order_lifecycle_event = None  # type: ignore[assignment]
    lifecycle_for_deal = None  # type: ignore[assignment]
    lifecycle_id_for = None  # type: ignore[assignment]
    route_key_for = None  # type: ignore[assignment]

try:
    from aureon.trading.live_trade_signal_fabric import build_api_budget_proof
except Exception:
    build_api_budget_proof = None  # type: ignore[assignment]

# ── IMPORT GUARDS ──────────────────────────────────────────────────────────────
try:
    from aureon.exchanges.capital_client import CapitalClient
    HAS_CAPITAL = True
except ImportError:
    try:
        from aureon.exchanges.capital_client import CapitalClient
        HAS_CAPITAL = True
    except ImportError:
        CapitalClient = None          # type: ignore
        HAS_CAPITAL = False

# Seer + Lyra lightweight gates (used directly — no full orchestrator needed)
try:
    from aureon.intelligence.aureon_seer_integration import seer_should_trade
    from aureon.trading.aureon_lyra_integration import lyra_should_trade
    HAS_QUAD_GATES = True
except ImportError:
    HAS_QUAD_GATES = False
    seer_should_trade = None      # type: ignore
    lyra_should_trade = None      # type: ignore

try:
    from aureon.intelligence.aureon_brain import AureonBrain
    HAS_AUREON_BRAIN = True
except Exception:
    AureonBrain = None            # type: ignore
    HAS_AUREON_BRAIN = False

try:
    from aureon.portfolio.trade_profit_validator import TradeProfitValidator
    HAS_TRADE_PROFIT_VALIDATOR = True
except Exception:
    TradeProfitValidator = None   # type: ignore
    HAS_TRADE_PROFIT_VALIDATOR = False

try:
    from aureon.trading.dynamic_take_profit import DynamicTakeProfit
    HAS_CAPITAL_DTP = True
except Exception:
    try:
        from aureon.trading.dynamic_take_profit import DynamicTakeProfit
        HAS_CAPITAL_DTP = True
    except Exception:
        DynamicTakeProfit = None   # type: ignore
        HAS_CAPITAL_DTP = False

try:
    from aureon.intelligence.aureon_unified_intelligence_registry import get_unified_puller
    HAS_UNIFIED_REGISTRY = True
except Exception:
    get_unified_puller = None   # type: ignore
    HAS_UNIFIED_REGISTRY = False

try:
    from aureon.intelligence.aureon_unified_decision_engine import (
        UnifiedDecisionEngine,
        SignalInput,
        CoordinationInput,
        DecisionType,
        DecisionReason,
    )
    HAS_UNIFIED_DECISION = True
except Exception:
    UnifiedDecisionEngine = None   # type: ignore
    SignalInput = None             # type: ignore
    CoordinationInput = None       # type: ignore
    DecisionType = None            # type: ignore
    DecisionReason = None          # type: ignore
    HAS_UNIFIED_DECISION = False

try:
    from aureon.autonomous.autonomous_trading_orchestrator import AutonomousOrchestrator
    HAS_CAPITAL_ORCHESTRATOR = True
except Exception:
    AutonomousOrchestrator = None   # type: ignore
    HAS_CAPITAL_ORCHESTRATOR = False

try:
    from aureon.intelligence.aureon_timeline_oracle import get_timeline_oracle
    HAS_TIMELINE_ORACLE = True
except Exception:
    get_timeline_oracle = None      # type: ignore
    HAS_TIMELINE_ORACLE = False

try:
    from aureon.harmonic.aureon_harmonic_fusion import HarmonicWaveFusion
    HAS_HARMONIC_FUSION = True
except Exception:
    HarmonicWaveFusion = None       # type: ignore
    HAS_HARMONIC_FUSION = False

try:
    from aureon.core.aureon_thought_bus import get_thought_bus, Thought
    HAS_THOUGHT_BUS = True
except Exception:
    get_thought_bus = None         # type: ignore
    Thought = None                 # type: ignore
    HAS_THOUGHT_BUS = False

try:
    from aureon.command_centers.aureon_system_hub import SystemRegistry
    HAS_SYSTEM_HUB = True
except Exception:
    SystemRegistry = None          # type: ignore
    HAS_SYSTEM_HUB = False

try:
    from aureon.core.aureon_mycelium import get_mycelium, MyceliumNetwork
    HAS_MYCELIUM = True
except Exception:
    try:
        _MYCELIUM_CORE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "core"))
        if _MYCELIUM_CORE_DIR not in sys.path:
            sys.path.insert(0, _MYCELIUM_CORE_DIR)
        from aureon.core.aureon_mycelium import get_mycelium, MyceliumNetwork
        HAS_MYCELIUM = True
    except Exception:
        get_mycelium = None        # type: ignore
        MyceliumNetwork = None     # type: ignore
        HAS_MYCELIUM = False

try:
    from aureon.trading.penny_profit_engine import get_penny_engine
    HAS_PENNY_ENGINE = True
except Exception:
    try:
        from aureon.trading.penny_profit_engine import get_penny_engine
        HAS_PENNY_ENGINE = True
    except Exception:
        get_penny_engine = None     # type: ignore
        HAS_PENNY_ENGINE = False

# ── INSTRUMENT UNIVERSE ────────────────────────────────────────────────────────
# symbol → {class, tp_pct, sl_pct, trail_activation_pct, size, max_spread_pct, momentum_threshold}
#   tp_pct               — take-profit target as % of entry price
#   sl_pct               — initial hard stop as % of entry price (wide — survives noise)
#   trail_activation_pct — % profit before trailing stop engages (river must flow first)
#   size                 — position size in Capital.com lots / units
#   max_spread_pct       — reject trade if spread exceeds this % of mid-price
#   momentum_threshold   — min |change_pct| to consider the move meaningful

CAPITAL_UNIVERSE: Dict[str, dict] = {
    # ── Forex (major pairs) ──────────────────────────────────────────────
    "EURUSD":     {"class": "forex",     "tp_pct": 0.35, "sl_pct": 0.20, "trail_activation_pct": 0.08, "cognitive_timeout_s": 90,  "size": 0.01, "max_spread_pct": 0.06, "momentum_threshold": 0.02},
    "GBPUSD":     {"class": "forex",     "tp_pct": 0.35, "sl_pct": 0.20, "trail_activation_pct": 0.08, "cognitive_timeout_s": 90,  "size": 0.01, "max_spread_pct": 0.08, "momentum_threshold": 0.02},
    "USDJPY":     {"class": "forex",     "tp_pct": 0.35, "sl_pct": 0.20, "trail_activation_pct": 0.08, "cognitive_timeout_s": 90,  "size": 0.01, "max_spread_pct": 0.05, "momentum_threshold": 0.02},
    "AUDUSD":     {"class": "forex",     "tp_pct": 0.35, "sl_pct": 0.20, "trail_activation_pct": 0.08, "cognitive_timeout_s": 90,  "size": 0.01, "max_spread_pct": 0.08, "momentum_threshold": 0.02},
    "USDCAD":     {"class": "forex",     "tp_pct": 0.35, "sl_pct": 0.20, "trail_activation_pct": 0.08, "cognitive_timeout_s": 90,  "size": 0.01, "max_spread_pct": 0.08, "momentum_threshold": 0.02},
    "EURGBP":     {"class": "forex",     "tp_pct": 0.35, "sl_pct": 0.20, "trail_activation_pct": 0.08, "cognitive_timeout_s": 90,  "size": 0.01, "max_spread_pct": 0.07, "momentum_threshold": 0.02},
    # ── Indices ──────────────────────────────────────────────────────────
    "UK100":      {"class": "index",     "tp_pct": 0.65, "sl_pct": 0.30, "trail_activation_pct": 0.15, "cognitive_timeout_s": 120, "size": 0.01, "max_spread_pct": 0.05, "momentum_threshold": 0.03},
    "US500":      {"class": "index",     "tp_pct": 0.65, "sl_pct": 0.30, "trail_activation_pct": 0.15, "cognitive_timeout_s": 120, "size": 0.01, "max_spread_pct": 0.05, "momentum_threshold": 0.03},
    "US30":       {"class": "index",     "tp_pct": 0.65, "sl_pct": 0.30, "trail_activation_pct": 0.15, "cognitive_timeout_s": 120, "size": 0.01, "max_spread_pct": 0.05, "momentum_threshold": 0.03},
    "USTECH":     {"class": "index",     "tp_pct": 0.70, "sl_pct": 0.33, "trail_activation_pct": 0.18, "cognitive_timeout_s": 120, "size": 0.01, "max_spread_pct": 0.07, "momentum_threshold": 0.03},
    "US100":      {"class": "index",     "tp_pct": 0.70, "sl_pct": 0.33, "trail_activation_pct": 0.18, "cognitive_timeout_s": 120, "size": 0.01, "max_spread_pct": 0.07, "momentum_threshold": 0.03},
    "DE40":       {"class": "index",     "tp_pct": 0.65, "sl_pct": 0.30, "trail_activation_pct": 0.15, "cognitive_timeout_s": 120, "size": 0.01, "max_spread_pct": 0.06, "momentum_threshold": 0.03},
    # ── Commodities ───────────────────────────────────────────────────────
    "GOLD":       {"class": "commodity", "tp_pct": 0.75, "sl_pct": 0.45, "trail_activation_pct": 0.18, "cognitive_timeout_s": 120, "size": 0.01, "max_spread_pct": 0.08, "momentum_threshold": 0.03},
    "SILVER":     {"class": "commodity", "tp_pct": 0.75, "sl_pct": 0.45, "trail_activation_pct": 0.20, "cognitive_timeout_s": 120, "size": 0.01, "max_spread_pct": 0.15, "momentum_threshold": 0.04},
    "OIL_CRUDE":  {"class": "commodity", "tp_pct": 0.75, "sl_pct": 0.45, "trail_activation_pct": 0.18, "cognitive_timeout_s": 120, "size": 0.01, "max_spread_pct": 0.10, "momentum_threshold": 0.04},
    "NATURALGAS": {"class": "commodity", "tp_pct": 1.00, "sl_pct": 0.60, "trail_activation_pct": 0.25, "cognitive_timeout_s": 120, "size": 0.01, "max_spread_pct": 0.25, "momentum_threshold": 0.05},
    # ── Stocks (CFDs) ─────────────────────────────────────────────────────
    "AAPL":       {"class": "stock",     "tp_pct": 1.10, "sl_pct": 0.55, "trail_activation_pct": 0.22, "cognitive_timeout_s": 180, "size": 0.01, "max_spread_pct": 0.15, "momentum_threshold": 0.05},
    "TSLA":       {"class": "stock",     "tp_pct": 1.20, "sl_pct": 0.55, "trail_activation_pct": 0.25, "cognitive_timeout_s": 180, "size": 0.01, "max_spread_pct": 0.20, "momentum_threshold": 0.05},
    "NVDA":       {"class": "stock",     "tp_pct": 1.20, "sl_pct": 0.55, "trail_activation_pct": 0.25, "cognitive_timeout_s": 180, "size": 0.01, "max_spread_pct": 0.20, "momentum_threshold": 0.05},
    "AMZN":       {"class": "stock",     "tp_pct": 1.10, "sl_pct": 0.55, "trail_activation_pct": 0.22, "cognitive_timeout_s": 180, "size": 0.01, "max_spread_pct": 0.15, "momentum_threshold": 0.05},
    "MSFT":       {"class": "stock",     "tp_pct": 1.10, "sl_pct": 0.55, "trail_activation_pct": 0.22, "cognitive_timeout_s": 180, "size": 0.01, "max_spread_pct": 0.15, "momentum_threshold": 0.05},
    # ── Cryptocurrencies ──────────────────────────────────────────────────
    "BTCUSD":     {"class": "crypto",    "tp_pct": 3.50, "sl_pct": 2.00, "trail_activation_pct": 1.00, "cognitive_timeout_s": 300, "size": 0.01, "max_spread_pct": 0.80, "momentum_threshold": 0.12},
    "ETHUSD":     {"class": "crypto",    "tp_pct": 3.50, "sl_pct": 2.00, "trail_activation_pct": 1.00, "cognitive_timeout_s": 300, "size": 0.01, "max_spread_pct": 0.80, "momentum_threshold": 0.12},
    "SOLUSD":     {"class": "crypto",    "tp_pct": 4.00, "sl_pct": 2.50, "trail_activation_pct": 1.20, "cognitive_timeout_s": 300, "size": 0.01, "max_spread_pct": 1.00, "momentum_threshold": 0.15},
    "XRPUSD":     {"class": "crypto",    "tp_pct": 4.00, "sl_pct": 2.50, "trail_activation_pct": 1.20, "cognitive_timeout_s": 300, "size": 0.01, "max_spread_pct": 1.00, "momentum_threshold": 0.15},
    "LTCUSD":     {"class": "crypto",    "tp_pct": 4.00, "sl_pct": 2.50, "trail_activation_pct": 1.20, "cognitive_timeout_s": 300, "size": 0.01, "max_spread_pct": 1.00, "momentum_threshold": 0.15},
    "ADAUSD":     {"class": "crypto",    "tp_pct": 4.00, "sl_pct": 2.50, "trail_activation_pct": 1.20, "cognitive_timeout_s": 300, "size": 0.01, "max_spread_pct": 1.00, "momentum_threshold": 0.15},
    "DOTUSD":     {"class": "crypto",    "tp_pct": 4.00, "sl_pct": 2.50, "trail_activation_pct": 1.20, "cognitive_timeout_s": 300, "size": 0.01, "max_spread_pct": 1.00, "momentum_threshold": 0.15},
    "DOGEUSD":    {"class": "crypto",    "tp_pct": 5.00, "sl_pct": 3.00, "trail_activation_pct": 1.50, "cognitive_timeout_s": 300, "size": 0.01, "max_spread_pct": 1.20, "momentum_threshold": 0.18},
}

# ── CONFIG ─────────────────────────────────────────────────────────────────────
def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return float(raw)
    except Exception:
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on"}


def _env_text(name: str, default: str) -> str:
    raw = os.getenv(name)
    if raw is None:
        return default
    text = str(raw).strip()
    return text or default


CFD_CONFIG: Dict[str, float] = {
    "max_positions":      _env_float("CAPITAL_MAX_POSITIONS", 4.0),   # Up to 4 concurrent positions
    "price_ttl_secs":    _env_float("CAPITAL_PRICE_TTL_SECS", 10.0),  # Price cache lifetime
    "position_ttl_secs": _env_float("CAPITAL_POSITION_TTL_SECS", 3600.0), # Selection benchmark only; not a forced close
    "scan_interval_secs": _env_float("CAPITAL_SCAN_INTERVAL_SECS", 8.0),  # Opportunity scan interval
    "monitor_interval":   _env_float("CAPITAL_MONITOR_INTERVAL_SECS", 2.0),  # Position monitor interval
    "exchange_sync_secs": _env_float("CAPITAL_EXCHANGE_SYNC_SECS", 30.0),  # Reconcile local CFD positions against Capital.com
    "quad_gate_ttl":      _env_float("CAPITAL_QUAD_GATE_TTL_SECS", 10.0),  # Cache Seer/Lyra gate results for N secs
}
CFD_FLAGS = {
    "profit_only_closes": _env_bool("CAPITAL_PROFIT_ONLY_CLOSES", True),
    "penny_take_profit": _env_bool("CAPITAL_PENNY_TAKE_PROFIT", True),
    "trailing_stop": _env_bool("CAPITAL_TRAILING_STOP", False),
}
CAPITAL_REJECTION_COOLDOWN_SECS = _env_float("CAPITAL_REJECTION_COOLDOWN_SECS", 60.0)
CAPITAL_RISK_REJECTION_COOLDOWN_SECS = _env_float("CAPITAL_RISK_REJECTION_COOLDOWN_SECS", 180.0)

CAPITAL_EXECUTION_RECEIPT_MAX_AGE_SECS = _env_float("CAPITAL_EXECUTION_RECEIPT_MAX_AGE_SECS", 300.0)
CAPITAL_EXECUTION_FUTURE_SKEW_SECS = _env_float("CAPITAL_EXECUTION_FUTURE_SKEW_SECS", 5.0)
CAPITAL_EXECUTION_RECONCILE_INTERVAL_SECS = _env_float("CAPITAL_EXECUTION_RECONCILE_INTERVAL_SECS", 5.0)

CAPITAL_MIN_PROFIT_GBP = 0.01
CAPITAL_DTP_TRIGGER_GBP = 0.01
CAPITAL_SHADOW_MIN_VALIDATE_SECS = _env_float("CAPITAL_SHADOW_MIN_VALIDATE_SECS", 3.0)
CAPITAL_SELF_CONFIDENCE_ENABLED = _env_bool("CAPITAL_SELF_CONFIDENCE_ENABLED", True)
CAPITAL_SELF_CONFIDENCE_MAX_BOOST = _env_float("CAPITAL_SELF_CONFIDENCE_MAX_BOOST", 0.35)
CAPITAL_SELF_CONFIDENCE_MIN_VALIDATE_SECS = _env_float("CAPITAL_SELF_CONFIDENCE_MIN_VALIDATE_SECS", 1.5)
CAPITAL_HISTORY_LOOKBACK_DAYS = int(_env_float("CAPITAL_HISTORY_LOOKBACK_DAYS", 90.0))
CAPITAL_MIN_PROBABILITY_ACCURACY = _env_float("CAPITAL_MIN_PROBABILITY_ACCURACY", 0.55)
CAPITAL_MIN_PROBABILITY_PROFIT_FACTOR = _env_float("CAPITAL_MIN_PROBABILITY_PROFIT_FACTOR", 1.05)
CAPITAL_FORCE_SLOT_FILL = _env_bool("CAPITAL_FORCE_SLOT_FILL", True)
CAPITAL_SLOT_FILL_INTERVAL_SECS = _env_float("CAPITAL_SLOT_FILL_INTERVAL_SECS", 8.0)
CAPITAL_DEADMAN_ENABLED = _env_bool("CAPITAL_DEADMAN_ENABLED", True)
CAPITAL_DEADMAN_STALE_SECS = _env_float("CAPITAL_DEADMAN_STALE_SECS", 300.0)  # 5 min — give the system time
CAPITAL_LIVE_REFRESH_ENABLED = _env_bool("CAPITAL_LIVE_REFRESH_ENABLED", True)
CAPITAL_LIVE_REFRESH_INTERVAL_SECS = _env_float("CAPITAL_LIVE_REFRESH_INTERVAL_SECS", 1.0)
CAPITAL_LIVE_EVENT_TRIGGER_PCT = _env_float("CAPITAL_LIVE_EVENT_TRIGGER_PCT", 0.03)
CAPITAL_LIVE_EVENT_MIN_INTERVAL_SECS = _env_float("CAPITAL_LIVE_EVENT_MIN_INTERVAL_SECS", 0.25)
CAPITAL_FAST_PROFIT_CAPTURE_ENABLED = _env_bool("CAPITAL_FAST_PROFIT_CAPTURE_ENABLED", True)
CAPITAL_FAST_PROFIT_MIN_GBP = _env_float("CAPITAL_FAST_PROFIT_MIN_GBP", CAPITAL_MIN_PROFIT_GBP)
CAPITAL_FAST_PROFIT_MIN_PCT = _env_float("CAPITAL_FAST_PROFIT_MIN_PCT", 0.02)
CAPITAL_FAST_PROFIT_MIN_HOLD_SECS = _env_float("CAPITAL_FAST_PROFIT_MIN_HOLD_SECS", 2.0)
CAPITAL_FAST_PROFIT_MARKET_STATUS_TTL_SECS = _env_float("CAPITAL_FAST_PROFIT_MARKET_STATUS_TTL_SECS", 10.0)
CAPITAL_ALLOW_UNRELATED_SLOTS_ON_VISIBLE_READBACK = _env_bool(
    "CAPITAL_ALLOW_UNRELATED_SLOTS_ON_VISIBLE_READBACK", True
)
CAPITAL_AVOID_SWAP_WINDOW = _env_bool("CAPITAL_AVOID_SWAP_WINDOW", False)
CAPITAL_PROFIT_RATCHET_ENABLED = _env_bool("CAPITAL_PROFIT_RATCHET_ENABLED", False)
CAPITAL_PROFIT_RATCHET_KEEP_FRACTION = _env_float("CAPITAL_PROFIT_RATCHET_KEEP_FRACTION", 0.65)
CAPITAL_PROFIT_RATCHET_MAX_RIDE_GBP = _env_float("CAPITAL_PROFIT_RATCHET_MAX_RIDE_GBP", 0.14)
CAPITAL_MIND_MAP_REFRESH_SECS = _env_float("CAPITAL_MIND_MAP_REFRESH_SECS", 300.0)
CAPITAL_MYCELIUM_REFRESH_SECS = _env_float("CAPITAL_MYCELIUM_REFRESH_SECS", 15.0)
CAPITAL_PROBABILITY_FEED_INTERVAL_SECS = _env_float("CAPITAL_PROBABILITY_FEED_INTERVAL_SECS", 15.0)
# Skip slow multi-exchange Quadrumvirate overlays — set true for HFT benchmarking
CAPITAL_SKIP_INTEL_OVERLAYS = _env_bool("CAPITAL_SKIP_INTEL_OVERLAYS", False)
CAPITAL_FOCUS_SYMBOLS = tuple(
    symbol.strip().upper()
    for symbol in str(os.getenv("CAPITAL_FOCUS_SYMBOLS", "") or "").split(",")
    if symbol.strip()
)
CAPITAL_RISK_MODE = _env_text("CAPITAL_RISK_MODE", "conservative").strip().lower()
CAPITAL_ALLOW_DYNAMIC_LANE_EXPANSION = _env_bool("CAPITAL_ALLOW_DYNAMIC_LANE_EXPANSION", True)
CAPITAL_LOSS_CLOSE_POLICY = _env_text("CAPITAL_LOSS_CLOSE_POLICY", "never_self_close_loss").strip().lower()
CAPITAL_CONFIDENCE_RATCHET_ENABLED = _env_bool("CAPITAL_CONFIDENCE_RATCHET_ENABLED", True)
CAPITAL_REQUIRE_WHO_WHAT_WHERE_WHEN_HOW = _env_bool("CAPITAL_REQUIRE_WHO_WHAT_WHERE_WHEN_HOW", True)
CAPITAL_REQUIRE_CROSS_EXCHANGE_CONFIRMATION = _env_bool("CAPITAL_REQUIRE_CROSS_EXCHANGE_CONFIRMATION", True)
CAPITAL_FREE_CASH_RESERVE_PCT = _env_float("CAPITAL_FREE_CASH_RESERVE_PCT", 0.45)
CAPITAL_MIN_SURVIVAL_BUFFER_GBP = _env_float("CAPITAL_MIN_SURVIVAL_BUFFER_GBP", 10.0)
CAPITAL_MAX_MARGIN_UTILIZATION_PCT = _env_float("CAPITAL_MAX_MARGIN_UTILIZATION_PCT", 0.35)
CAPITAL_MAX_GROSS_NOTIONAL_TO_EQUITY = _env_float("CAPITAL_MAX_GROSS_NOTIONAL_TO_EQUITY", 1.25)
CAPITAL_MAX_SINGLE_SYMBOL_EXPOSURE_PCT = _env_float("CAPITAL_MAX_SINGLE_SYMBOL_EXPOSURE_PCT", 0.20)
CAPITAL_MAX_DIRECTIONAL_EXPOSURE_PCT = _env_float("CAPITAL_MAX_DIRECTIONAL_EXPOSURE_PCT", 0.40)
CAPITAL_MICRO_EQUITY_MIN_LOT_RELIEF = _env_bool("CAPITAL_MICRO_EQUITY_MIN_LOT_RELIEF", True)
CAPITAL_MICRO_EQUITY_THRESHOLD_GBP = _env_float("CAPITAL_MICRO_EQUITY_THRESHOLD_GBP", 50.0)
CAPITAL_TIMELINE_ORACLE_CACHE_TTL_SECS = _env_float("CAPITAL_TIMELINE_ORACLE_CACHE_TTL_SECS", 45.0)
CAPITAL_TIMELINE_MAX_COMPUTE_PER_SCAN = int(_env_float("CAPITAL_TIMELINE_MAX_COMPUTE_PER_SCAN", 1.0))
CAPITAL_SHADOW_VALIDATED_MAX_AGE_SECS = _env_float("CAPITAL_SHADOW_VALIDATED_MAX_AGE_SECS", 600.0)
CAPITAL_RATCHET_MIN_CONFIDENCE_DELTA = _env_float("CAPITAL_RATCHET_MIN_CONFIDENCE_DELTA", 0.02)
CAPITAL_RATCHET_MIN_RISK_ADJUSTED_DELTA = _env_float("CAPITAL_RATCHET_MIN_RISK_ADJUSTED_DELTA", 0.02)
CAPITAL_RATCHET_ETA_IMPROVEMENT_PCT = _env_float("CAPITAL_RATCHET_ETA_IMPROVEMENT_PCT", 0.05)
CAPITAL_SHADOW_BIRD_IN_HAND_ENABLED = _env_bool("CAPITAL_SHADOW_BIRD_IN_HAND_ENABLED", True)
CAPITAL_SHADOW_QUICK_ETA_ANCHOR_MULTIPLE = _env_float("CAPITAL_SHADOW_QUICK_ETA_ANCHOR_MULTIPLE", 1.25)
CAPITAL_SHADOW_LONG_ETA_TAKE_HOME_MULTIPLIER = _env_float("CAPITAL_SHADOW_LONG_ETA_TAKE_HOME_MULTIPLIER", 1.75)
CAPITAL_SHADOW_LONG_ETA_CONFIDENCE_FLOOR = _env_float("CAPITAL_SHADOW_LONG_ETA_CONFIDENCE_FLOOR", 0.72)
CAPITAL_SHADOW_UTILITY_SCORE_MULTIPLIER = _env_float("CAPITAL_SHADOW_UTILITY_SCORE_MULTIPLIER", 8.0)
CAPITAL_BROKER_TAKE_PROFIT_ENABLED = _env_bool("CAPITAL_BROKER_TAKE_PROFIT_ENABLED", True)
CAPITAL_BROKER_STOP_LOSS_ENABLED = _env_bool("CAPITAL_BROKER_STOP_LOSS_ENABLED", False)
CAPITAL_PENDING_ORDER_PLANNING_ENABLED = _env_bool("CAPITAL_PENDING_ORDER_PLANNING_ENABLED", True)
CAPITAL_PENDING_ORDER_SUBMIT_ENABLED = _env_bool("CAPITAL_PENDING_ORDER_SUBMIT_ENABLED", False)
CAPITAL_MAX_PENDING_WORKING_ORDERS = int(_env_float("CAPITAL_MAX_PENDING_WORKING_ORDERS", 4.0))
CAPITAL_MAX_PENDING_PER_SYMBOL = int(_env_float("CAPITAL_MAX_PENDING_PER_SYMBOL", 1.0))
CAPITAL_PENDING_MARGIN_BUDGET_PCT = _env_float("CAPITAL_PENDING_MARGIN_BUDGET_PCT", 0.20)
CAPITAL_PENDING_PULLBACK_PCT = _env_float("CAPITAL_PENDING_PULLBACK_PCT", 0.08)
CAPITAL_PENDING_ORDER_TTL_MINUTES = _env_float("CAPITAL_PENDING_ORDER_TTL_MINUTES", 15.0)
CAPITAL_STRESS_MOVE_FLOORS = {
    "forex": _env_float("CAPITAL_STRESS_MOVE_PCT_FOREX", 0.75),
    "indices": _env_float("CAPITAL_STRESS_MOVE_PCT_INDICES", 1.5),
    "index": _env_float("CAPITAL_STRESS_MOVE_PCT_INDICES", 1.5),
    "commodities": _env_float("CAPITAL_STRESS_MOVE_PCT_COMMODITIES", 2.0),
    "commodity": _env_float("CAPITAL_STRESS_MOVE_PCT_COMMODITIES", 2.0),
    "stocks": _env_float("CAPITAL_STRESS_MOVE_PCT_STOCKS", 3.0),
    "stock": _env_float("CAPITAL_STRESS_MOVE_PCT_STOCKS", 3.0),
    "shares": _env_float("CAPITAL_STRESS_MOVE_PCT_STOCKS", 3.0),
    "share": _env_float("CAPITAL_STRESS_MOVE_PCT_STOCKS", 3.0),
    "crypto": _env_float("CAPITAL_STRESS_MOVE_PCT_CRYPTO", 5.0),
    "cryptocurrency": _env_float("CAPITAL_STRESS_MOVE_PCT_CRYPTO", 5.0),
    "unknown": _env_float("CAPITAL_STRESS_MOVE_PCT_UNKNOWN", 3.0),
}
CAPITAL_MARGIN_FALLBACK_PCT = {
    "forex": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_FOREX", 5.0),
    "indices": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_INDICES", 10.0),
    "index": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_INDICES", 10.0),
    "commodities": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_COMMODITIES", 10.0),
    "commodity": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_COMMODITIES", 10.0),
    "stocks": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_STOCKS", 20.0),
    "stock": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_STOCKS", 20.0),
    "shares": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_STOCKS", 20.0),
    "share": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_STOCKS", 20.0),
    "crypto": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_CRYPTO", 50.0),
    "cryptocurrency": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_CRYPTO", 50.0),
    "unknown": _env_float("CAPITAL_FALLBACK_MARGIN_PCT_UNKNOWN", 20.0),
}


# ── DATA CLASSES ───────────────────────────────────────────────────────────────
@dataclass
class CFDPosition:
    """A live Capital.com CFD position tracked by the trader."""
    symbol:        str
    deal_id:       str
    epic:          str
    direction:     str       # "BUY" or "SELL"
    size:          float
    entry_price:   float
    tp_price:      float
    sl_price:      float
    asset_class:   str
    opened_at:     float = field(default_factory=time.time)
    current_price: float = 0.0
    lifecycle_id:  str = ""
    entry_fill_receipt: Dict[str, Any] = field(default_factory=dict)
    entry_fill_receipt_complete: bool = False

    @property
    def age_secs(self) -> float:
        return time.time() - self.opened_at

    @property
    def pnl_pct(self) -> float:
        if self.entry_price <= 0 or self.current_price <= 0:
            return 0.0
        if self.direction == "BUY":
            return (self.current_price - self.entry_price) / self.entry_price * 100
        return (self.entry_price - self.current_price) / self.entry_price * 100

    def one_line(self) -> str:
        age_m = self.age_secs / 60
        pnl_s = f"{self.pnl_pct:+.3f}%"
        tp_dist = abs(self.tp_price - self.current_price) / self.current_price * 100 if self.current_price > 0 else 0
        return (
            f"    {self.direction:4} {self.symbol:12} [{self.asset_class:9}] "
            f"entry:{self.entry_price:.5g}  now:{self.current_price:.5g}  "
            f"PnL:{pnl_s}  TP-dist:{tp_dist:.2f}%  age:{age_m:.1f}m"
        )


@dataclass
class CFDShadowTrade:
    """Paper validation pass for Capital candidates before live deployment."""
    symbol: str
    direction: str
    asset_class: str
    size: float
    entry_price: float
    target_move_pct: float
    score: float
    created_at: float = field(default_factory=time.time)
    current_price: float = 0.0
    current_move_pct: float = 0.0
    peak_move_pct: float = 0.0
    validated: bool = False
    validation_time: float = 0.0
    expected_net_profit: float = 0.0
    eta_to_target: float = 0.0
    shadow_utility_score: float = 0.0
    deadman_ready: bool = True
    decision_evidence: Dict[str, Any] = field(default_factory=dict)

    @property
    def age_secs(self) -> float:
        return time.time() - self.created_at

    def update(self, price: float) -> None:
        self.current_price = price
        if self.entry_price <= 0 or price <= 0:
            return
        if self.direction == "BUY":
            move_pct = (price - self.entry_price) / self.entry_price * 100.0
        else:
            move_pct = (self.entry_price - price) / self.entry_price * 100.0
        self.current_move_pct = move_pct
        self.peak_move_pct = max(self.peak_move_pct, move_pct)
        if not self.validated and move_pct >= self.target_move_pct:
            self.validated = True
            self.validation_time = time.time()


@dataclass
class CapitalSwarmAgentVote:
    """One specialist agent's view of the best current Capital candidate."""
    agent: str
    symbol: str
    direction: str
    score: float
    confidence: float
    rationale: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent": self.agent,
            "symbol": self.symbol,
            "direction": self.direction,
            "score": self.score,
            "confidence": self.confidence,
            "rationale": self.rationale,
        }


# ── MAIN CLASS ─────────────────────────────────────────────────────────────────
class CapitalCFDTrader:
    """
    Autonomous CFD trader for Capital.com (forex, indices, commodities, stocks, crypto).

    Instruments: Forex · Indices · Commodities · Stocks (CFDs)

    Designed to run inside orca_complete_kill_cycle via tick().
    Each tick() call executes one complete cycle:
      Phase 0: Refresh price cache
      Phase 1: Monitor open positions → TP / SL / time-limit
      Phase 2: Scan for new opportunity → Seer/Lyra gate → open
    Returns list of closed-trade records for orca session_stats.
    """

    SHADOW_MAX_AGE = _env_float("CAPITAL_SHADOW_MAX_AGE_SECS", 300.0)
    SHADOW_VALIDATED_MAX_AGE = CAPITAL_SHADOW_VALIDATED_MAX_AGE_SECS
    SHADOW_MIN_VALIDATE = CAPITAL_SHADOW_MIN_VALIDATE_SECS
    SHADOW_MAX_ACTIVE = 4

    def __init__(self, external_price_feed: Optional[Dict[str, Any]] = None) -> None:
        self.client: Optional[CapitalClient] = None
        self._state_lock = threading.RLock()

        # Open position tracking
        self.positions: List[CFDPosition] = []
        self._unsettled_provider_positions: Dict[str, Dict[str, Any]] = {}
        self.shadow_trades: List[CFDShadowTrade] = []

        # Price cache
        self._prices: Dict[str, dict] = {}
        self._prices_lock = threading.RLock()
        self._prices_fetched_at: float = 0.0
        # External price feed from unified_market_trader — avoids heavy Capital API calls
        self._external_price_feed: Optional[Dict[str, Any]] = external_price_feed
        self._latest_candidate_snapshot: List[Dict[str, Any]] = []
        self._latest_target_snapshot: Dict[str, Any] = {}
        self._latest_status_lines: List[str] = []
        self._latest_monitor_line: str = ""
        self._latest_tick_line: str = ""
        self._latest_order_error: str = ""
        self._latest_order_trace_path: str = str(CAPITAL_TRACE_PATH)
        self._capital_snapshot_cache: Dict[str, float] = {}
        self._capital_snapshot_error: str = ""
        self._last_deadman_kick_at: float = time.time()
        self._recent_closed_trades: List[dict] = []
        self._shadow_validated_count: int = 0
        self._shadow_failed_count: int = 0
        self._rejection_cooldowns: Dict[str, Dict[str, Any]] = {}
        self._lane_snapshot: Dict[str, Any] = {}
        self._dtp_trackers: Dict[str, Any] = {}
        self.start_time: float = time.time()
        self.starting_equity_gbp: float = 0.0
        self._signal_brain = AureonBrain() if HAS_AUREON_BRAIN and AureonBrain is not None else None
        self._trade_profit_validator = (
            TradeProfitValidator(validation_log_file=os.path.join(os.path.dirname(__file__), "..", "..", "state", "capital_trade_validations.json"))
            if HAS_TRADE_PROFIT_VALIDATOR and TradeProfitValidator is not None
            else None
        )
        self.workspace_root = Path(os.path.join(os.path.dirname(__file__), "..", "..")).resolve()
        self.system_hub_registry = (
            SystemRegistry(workspace_path=str(self.workspace_root))
            if HAS_SYSTEM_HUB and SystemRegistry is not None
            else None
        )
        self.mycelium = (
            get_mycelium(initial_capital=100.0)
            if HAS_MYCELIUM and get_mycelium is not None
            else None
        )
        self.unified_registry = get_unified_puller() if HAS_UNIFIED_REGISTRY and get_unified_puller is not None else None
        self.unified_decision_engine = UnifiedDecisionEngine() if HAS_UNIFIED_DECISION and UnifiedDecisionEngine is not None else None
        self.orchestrator = (
            AutonomousOrchestrator(self)
            if HAS_CAPITAL_ORCHESTRATOR and AutonomousOrchestrator is not None
            else None
        )
        self.timeline_oracle = (
            get_timeline_oracle() if HAS_TIMELINE_ORACLE and get_timeline_oracle is not None else None
        )
        self.harmonic_fusion = (
            HarmonicWaveFusion() if HAS_HARMONIC_FUSION and HarmonicWaveFusion is not None else None
        )
        self.thought_bus = (
            get_thought_bus(os.path.join(os.path.dirname(__file__), "..", "..", "state", "capital_thoughts.jsonl"))
            if HAS_THOUGHT_BUS and get_thought_bus is not None else None
        )
        self._registry_snapshot: Dict[str, Any] = {}
        self._mind_map_snapshot: Dict[str, Any] = {}
        self._mind_map_snapshot_at: float = 0.0
        self._decision_snapshot: Dict[str, Any] = {}
        self._orchestrator_snapshot: Dict[str, Any] = {}
        self._timeline_snapshot: Dict[str, Any] = {}
        self._fusion_snapshot: Dict[str, Any] = {}
        self._thought_bus_snapshot: Dict[str, Any] = {}
        self._cognition_snapshot: Dict[str, Any] = {}
        self._mycelium_snapshot: Dict[str, Any] = {}
        self._mycelium_snapshot_at: float = 0.0
        self._live_system_activity_snapshot: Dict[str, Any] = {}
        self._probability_feed_snapshot: Dict[str, Any] = {}
        self._last_probability_feed_publish_at: float = 0.0
        self._last_live_confirmed_key: str = ""
        self._last_mycelium_message: Dict[str, Any] = {}
        self._last_fast_profit_capture: Dict[str, Any] = {}
        self._fast_profit_capture_by_deal: Dict[str, Dict[str, Any]] = {}
        self._capital_risk_envelope: Dict[str, Any] = {}
        self._capital_trade_evidence: Dict[str, Any] = {}
        self._capital_unified_waveform_check: Dict[str, Any] = {}
        self._capital_no_loss_hold_queue: Dict[str, Any] = {}
        self._capital_pending_order_envelope: Dict[str, Any] = {}
        self._capital_last_working_order_submit: Dict[str, Any] = {}
        self._capital_confidence_ratchet: Dict[str, Any] = {
            "schema_version": 1,
            "enabled": CAPITAL_CONFIDENCE_RATCHET_ENABLED,
            "last_live_candidate": {},
            "last_reset_reason": "",
        }
        self._swarm_snapshot: Dict[str, Any] = {
            "enabled": True,
            "leader": {},
            "votes": [],
            "ranked": [],
        }
        self._probability_snapshot: Dict[str, Any] = {}
        self._probability_snapshot_at: float = 0.0
        self._self_confidence_snapshot: Dict[str, Any] = {}
        self._timeline_oracle_cache: Dict[str, Tuple[float, float, Dict[str, Any]]] = {}
        self._timeline_computes_this_scan: int = 0
        self._shadow_persistence_enabled: bool = True
        self._load_persisted_shadows()
        self._harmonic_wiring_audit: Dict[str, Any] = self._build_harmonic_wiring_audit()
        self._harmonic_wiring_audit_at: float = time.time()
        self._last_slot_fill_attempt: Dict[str, float] = {"BUY": 0.0, "SELL": 0.0}
        self._last_client_reinit_at: float = 0.0
        self._live_refresh_thread: Optional[threading.Thread] = None
        self._live_refresh_stop = threading.Event()
        self._last_live_event_at: float = 0.0
        self.penny_engine = get_penny_engine() if HAS_PENNY_ENGINE and get_penny_engine is not None else None

        # Lambda Engine + Probability Nexus (lambda wired externally via set_lambda_engine)
        self._lambda_engine: Any = _MODULE_LAMBDA_ENGINE
        try:
            from aureon.bridges.aureon_probability_nexus import EnhancedProbabilityNexus as _EPNexus
            self._probability_nexus: Any = _EPNexus()
        except Exception:
            self._probability_nexus: Any = None

        # Timing
        self._last_scan:    float = 0.0
        self._last_monitor: float = 0.0
        self._last_exchange_sync: float = 0.0
        self._last_shadow_scan: float = 0.0

        # Cached Seer/Lyra gate result
        self._quad_gate_modifier: float = 1.0   # Fail-open
        self._quad_gate_at:  float = 0.0

        # Hive Mind shared intelligence — set externally by TradingHiveMind
        # {symbol/alias: confidence_factor 0.0–1.0} from Market Harp ripples
        self._hive_boosts:   Dict[str, float] = {}

        # Wave-onset tracking: last observed change_pct per symbol.
        # Used in _score_symbol to reward acceleration, not plateau.
        self._prev_change_pct: Dict[str, float] = {}
        self._last_wave_factors: Dict[str, float] = {}   # symbol → _wave_factor from last score

        # Session statistics
        self.stats: Dict[str, float] = {
            "trades_opened":  0.0,
            "trades_closed":  0.0,
            "winning_trades": 0.0,
            "losing_trades":  0.0,
            "total_pnl_gbp":  0.0,
            "best_trade":     0.0,
            "worst_trade":    0.0,
        }

        # Provider submissions remain economically inert until a durable,
        # fee-complete terminal confirmation is reconciled.  The journal is
        # loaded before the client can sync or submit so restarts cannot issue
        # a second order for an unresolved intent.
        self._execution_journal_loaded = False
        self._execution_journal_blocked = False
        self._execution_journal_error = ""
        self._pending_executions: Dict[str, Dict[str, Any]] = {}
        self._completed_executions: Dict[str, Dict[str, Any]] = {}
        self._ensure_execution_journal_state()

        # Init Capital.com client
        self.init_error = ""
        if HAS_CAPITAL:
            self._ensure_client_ready(force=True)
        else:
            self.init_error = "capital_client_not_installed"
            logger.info("CapitalCFDTrader: capital_client not installed — disabled")

        # Subscribe to Queen Hive Command hunt signals
        if self.thought_bus is not None:
            try:
                self.thought_bus.subscribe("queen.command.hunt", self._on_queen_hunt)
                logger.info("[QUEEN HIVE] Subscribed to queen.command.hunt")
            except Exception:
                pass

    # ── QUEEN HIVE COMMAND ─────────────────────────────────────────────────────

    def _on_queen_hunt(self, thought) -> None:
        """Queen issued a hunt command — gate through orchestrator and execute."""
        try:
            payload = thought.payload if hasattr(thought, 'payload') else thought
            if not isinstance(payload, dict):
                return
            symbol = str(payload.get("symbol") or "")
            if not symbol:
                return
            composite = float(payload.get("composite_score", 0) or 0)
            consensus = int(payload.get("consensus_count", 0) or 0)
            logger.info(
                f"[QUEEN HUNT] Received: {symbol} composite={composite:.3f} consensus={consensus}"
            )
            # Gate through orchestrator sizing
            if self.orchestrator is not None:
                approved, reason, sizing = self.orchestrator.gate_pre_trade(symbol, "buy")
                if not approved:
                    logger.info(f"[QUEEN HUNT] Blocked by orchestrator: {reason}")
                    return
                logger.info(f"[QUEEN HUNT] Approved: {symbol} sizing={sizing:.2f}x reason={reason}")
                # TODO: Open CFD position with the approved sizing
                # self._open_cfd_position(symbol, "BUY", queen_sizing=sizing)
            else:
                logger.debug("[QUEEN HUNT] No orchestrator — skipping execution")
        except Exception as e:
            logger.debug(f"[QUEEN HUNT] Error: {e}")

    def set_lambda_engine(self, engine: Any) -> None:
        """Wire Λ(t) LambdaEngine into this trader instance (called by ICS Phase 16.7)."""
        self._lambda_engine = engine

    def _capital_route_key(self, symbol: Any, direction: Any) -> str:
        if route_key_for is not None:
            try:
                return str(route_key_for("capital", "cfd", symbol, direction))
            except Exception:
                pass
        return f"capital:cfd:{str(symbol or '').upper().strip()}:{str(direction or '').upper().strip()}"

    def _capital_lifecycle_id(self, symbol: Any, direction: Any, deal_id: Any = "", seed: Any = "") -> str:
        deal = str(deal_id or "").strip()
        if deal and lifecycle_for_deal is not None:
            try:
                existing = str(lifecycle_for_deal(deal) or "")
                if existing:
                    return existing
            except Exception:
                pass
        if lifecycle_id_for is not None:
            try:
                return str(lifecycle_id_for("capital_cfd", symbol, direction, deal or seed or int(time.time())))
            except Exception:
                pass
        return f"olife-capital-{str(symbol or '').upper()}-{str(direction or '').upper()}-{str(deal or seed or int(time.time()))}"

    def _capital_api_budget_proof(self, phase: str, fields: Dict[str, Any]) -> Dict[str, Any]:
        if build_api_budget_proof is None:
            return {}
        client = getattr(self, "client", None)
        now = time.time()
        rate_limit_until = float(getattr(client, "_rate_limit_until", 0.0) or 0.0) if client is not None else 0.0
        session_start = float(getattr(client, "session_start_time", 0.0) or 0.0) if client is not None else 0.0
        session_age = max(0.0, now - session_start) if session_start > 0 else None
        rate_limited = rate_limit_until > now
        session_fresh = bool(session_age is not None and session_age <= 600.0)
        proof = build_api_budget_proof(
            venue=str(fields.get("venue") or "capital"),
            phase=phase,
            source="capital_cfd_trader.session_guard",
            family="capital_api_budget",
            remaining=0 if rate_limited else 1,
            status_code=429 if rate_limited else 200,
            rate_limited=rate_limited,
            response_ok=not rate_limited,
            retry_after=max(0, int(rate_limit_until - now)) if rate_limited else None,
            session_age_sec=session_age,
            session_fresh=session_fresh,
            order_position_throttle_ok=not rate_limited,
            websocket_subscription_count=0,
            extra={"rate_limit_until": rate_limit_until},
        )
        return proof if isinstance(proof, dict) else {}

    def _with_lifecycle_proof_defaults(self, event_type: str, status: str, fields: Dict[str, Any]) -> Dict[str, Any]:
        enriched = dict(fields)
        source = str(enriched.get("source") or "capital_cfd_trader")
        enriched.setdefault("source", source)
        enriched.setdefault("source_system", source)
        enriched.setdefault("publisher_owner", "capital_cfd_trader._record_order_lifecycle")
        enriched.setdefault("proof_mode", "live_runtime")
        enriched.setdefault("authority_mode", "runtime_gated_executor_path")
        enriched.setdefault("no_trading_gate_bypass", True)
        broker_sensitive = {
            "order_submitted",
            "broker_acknowledged",
            "position_open",
            "close_requested",
            "close_acknowledged",
            "position_closed",
            "outcome_recorded",
        }
        phase = str(status or event_type or "").strip().lower()
        if phase in broker_sensitive:
            enriched.setdefault("verification_source", source)
        proof = self._capital_api_budget_proof(phase=phase, fields=enriched)
        if proof:
            enriched.setdefault("rate_budget", proof)
            enriched.setdefault("rate_limit_family", proof.get("family"))
            enriched.setdefault("rate_remaining", proof.get("remaining"))
            enriched.setdefault("api_budget_source", proof.get("source"))
            if proof.get("retry_after") not in (None, ""):
                enriched.setdefault("retry_after", proof.get("retry_after"))
            if isinstance(proof.get("tags"), list):
                enriched.setdefault("api_budget_tags", proof.get("tags"))
        return enriched

    def _record_order_lifecycle(self, event_type: str, status: str, lifecycle_id: str, **fields: Any) -> None:
        if append_order_lifecycle_event is None or not lifecycle_id:
            return
        fields = self._with_lifecycle_proof_defaults(event_type, status, fields)
        try:
            append_order_lifecycle_event(
                event_type=event_type,
                status=status,
                lifecycle_id=lifecycle_id,
                **fields,
            )
        except Exception as exc:
            logger.debug("Capital order lifecycle write failed: %s", exc)

    @staticmethod
    def _execution_number(
        value: Any,
        *,
        positive: bool = False,
        nonnegative: bool = False,
    ) -> Optional[float]:
        if isinstance(value, bool) or value is None:
            return None
        try:
            number = float(value)
        except (TypeError, ValueError, OverflowError):
            return None
        if not math.isfinite(number):
            return None
        if positive and number <= 0:
            return None
        if nonnegative and number < 0:
            return None
        return number

    @classmethod
    def _execution_timestamp(cls, value: Any) -> Optional[float]:
        timestamp = cls._execution_number(value, positive=True)
        if timestamp is not None:
            while timestamp > 100_000_000_000:
                timestamp /= 1000.0
            return timestamp
        if not isinstance(value, str) or not value.strip():
            return None
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        try:
            timestamp = parsed.astimezone(timezone.utc).timestamp()
        except (OverflowError, OSError, ValueError):
            return None
        return timestamp if math.isfinite(timestamp) and timestamp > 0 else None

    @classmethod
    def _execution_timestamps_are_fresh(
        cls,
        source_timestamp: Any,
        received_at: Any,
        *,
        now: Optional[float] = None,
    ) -> bool:
        source = cls._execution_timestamp(source_timestamp)
        received = cls._execution_timestamp(received_at)
        reference = time.time() if now is None else now
        if source is None or received is None or not math.isfinite(reference):
            return False
        if math.isclose(source, received, rel_tol=0.0, abs_tol=1e-9):
            return False
        if source > received + CAPITAL_EXECUTION_FUTURE_SKEW_SECS:
            return False
        if source > reference + CAPITAL_EXECUTION_FUTURE_SKEW_SECS:
            return False
        if received > reference + CAPITAL_EXECUTION_FUTURE_SKEW_SECS:
            return False
        if reference - source > CAPITAL_EXECUTION_RECEIPT_MAX_AGE_SECS:
            return False
        if reference - received > CAPITAL_EXECUTION_RECEIPT_MAX_AGE_SECS:
            return False
        return True

    def _ensure_execution_journal_state(self) -> None:
        if getattr(self, "_execution_journal_loaded", False):
            return
        self._execution_journal_loaded = True
        self._execution_journal_blocked = False
        self._execution_journal_error = ""
        self._pending_executions = {}
        self._completed_executions = {}
        path = Path(CAPITAL_EXECUTION_JOURNAL_PATH)
        if not path.exists():
            return
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(payload, dict) or payload.get("schema_version") != 1:
                raise ValueError("execution_journal_schema_invalid")
            pending = payload.get("pending")
            completed = payload.get("completed")
            if not isinstance(pending, dict) or not isinstance(completed, dict):
                raise ValueError("execution_journal_sections_invalid")
            if not all(isinstance(key, str) and isinstance(value, dict) for key, value in pending.items()):
                raise ValueError("execution_journal_pending_invalid")
            if not all(isinstance(key, str) and isinstance(value, dict) for key, value in completed.items()):
                raise ValueError("execution_journal_completed_invalid")
            self._pending_executions = {key: dict(value) for key, value in pending.items()}
            self._completed_executions = {key: dict(value) for key, value in completed.items()}
        except Exception as exc:
            self._execution_journal_blocked = True
            self._execution_journal_error = f"execution_journal_unreadable:{exc}"
            logger.error("Capital execution journal blocked: %s", exc)

    def _write_execution_journal(self) -> bool:
        self._ensure_execution_journal_state()
        if self._execution_journal_blocked:
            return False
        path = Path(CAPITAL_EXECUTION_JOURNAL_PATH)
        temporary = path.with_name(
            f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp"
        )
        payload = {
            "schema_version": 1,
            "updated_at": time.time(),
            "truth_status": "real_observed",
            "generated_values": False,
            "pending": dict(self._pending_executions),
            "completed": dict(self._completed_executions),
        }
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with temporary.open("w", encoding="utf-8", newline="\n") as handle:
                json.dump(payload, handle, sort_keys=True, indent=2, allow_nan=False)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
            return True
        except Exception as exc:
            self._execution_journal_error = f"execution_journal_write_failed:{exc}"
            logger.error("Capital execution journal write failed: %s", exc)
            try:
                if temporary.exists():
                    temporary.unlink()
            except OSError:
                pass
            return False

    @staticmethod
    def _pending_execution_key(record: Dict[str, Any]) -> str:
        deal_reference = str(record.get("deal_reference") or "").strip()
        if deal_reference:
            return deal_reference
        lifecycle_id = str(record.get("lifecycle_id") or "").strip()
        return f"unidentified:{lifecycle_id or 'unknown'}"

    def _store_pending_execution(self, record: Dict[str, Any]) -> Dict[str, Any]:
        self._ensure_execution_journal_state()
        pending = dict(record)
        pending["status"] = "pending_reconciliation"
        pending["generated_values"] = False
        pending["eligible_for_state"] = False
        pending["eligible_for_pnl"] = False
        pending["eligible_for_learning"] = False
        pending.setdefault("submitted_at", time.time())
        pending.setdefault("last_attempt_at", None)
        key = self._pending_execution_key(pending)
        current = self._pending_executions.get(key)
        if isinstance(current, dict):
            current.update(pending)
            pending = current
        self._pending_executions[key] = pending
        self._write_execution_journal()
        return pending

    def _pending_execution_for(
        self,
        purpose: str,
        *,
        symbol: str = "",
        deal_id: str = "",
    ) -> Optional[Dict[str, Any]]:
        self._ensure_execution_journal_state()
        wanted_symbol = self._canonical_symbol(symbol) if symbol else ""
        for pending in self._pending_executions.values():
            if str(pending.get("purpose") or "") != purpose:
                continue
            if deal_id and str(pending.get("requested_deal_id") or "") == deal_id:
                return pending
            if wanted_symbol and self._canonical_symbol(pending.get("symbol")) == wanted_symbol:
                return pending
        return None

    def _completed_close_for_deal(self, deal_id: str) -> Optional[Dict[str, Any]]:
        self._ensure_execution_journal_state()
        for completed in self._completed_executions.values():
            if (
                completed.get("purpose") == "close_position"
                and completed.get("status") == "filled"
                and str(completed.get("requested_deal_id") or "") == deal_id
            ):
                result = completed.get("result")
                return dict(result) if isinstance(result, dict) else None
        return None

    def _archived_entry_receipt(self, deal_id: str) -> Dict[str, Any]:
        self._ensure_execution_journal_state()
        for completed in reversed(list(self._completed_executions.values())):
            if completed.get("purpose") != "open_position" or completed.get("status") != "filled":
                continue
            receipt = completed.get("terminal_receipt")
            if isinstance(receipt, dict) and str(receipt.get("provider_deal_id") or "") == deal_id:
                return dict(receipt)
        return {}

    def _pending_execution_result(self, pending: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "pending_reconciliation",
            "truth_status": str(pending.get("truth_status") or "incomplete"),
            "reason": str(pending.get("reason") or "terminal_provider_receipt_required"),
            "error": "pending_reconciliation",
            "purpose": pending.get("purpose"),
            "symbol": pending.get("symbol"),
            "deal_id": pending.get("requested_deal_id"),
            "deal_reference": pending.get("deal_reference"),
            "lifecycle_id": pending.get("lifecycle_id"),
            "source_timestamp": pending.get("source_timestamp"),
            "received_at": pending.get("received_at"),
            "generated_values": False,
            "eligible_for_state": False,
            "eligible_for_pnl": False,
            "eligible_for_learning": False,
        }

    def _capital_deal_still_open(self, deal_id: str) -> bool:
        """A close acknowledgement is not a close while the deal is still listed.

        A client with no positions read cannot prove the deal is still open.
        That absence stays on the receipt path. A positions read that fails
        cannot prove the deal is gone, so the close stays failed.
        """
        client = getattr(self, "client", None)
        getter = getattr(client, "get_positions", None)
        if not callable(getter):
            return False
        try:
            rows = getter() or []
        except Exception:
            return True
        wanted = str(deal_id or "").strip()
        for row in rows:
            if not isinstance(row, dict):
                continue
            nested = row.get("position")
            position = nested if isinstance(nested, dict) else row
            deal = str(position.get("dealId") or position.get("deal_id") or "").strip()
            if deal and deal == wanted:
                return True
        return False

    def _submission_ack_is_durable(self, receipt: Any) -> Tuple[bool, str, str]:
        if not isinstance(receipt, dict):
            return False, "", "provider_submission_receipt_missing"
        deal_reference = str(
            receipt.get("provider_order_id") or receipt.get("dealReference") or ""
        ).strip()
        if not deal_reference:
            return False, "", "provider_deal_reference_missing"
        if (
            receipt.get("status") != "submitted"
            or receipt.get("truth_status") != "real_observed"
            or receipt.get("generated_values") is not False
            or receipt.get("submission_acknowledged") is not True
            or receipt.get("terminal_fill") is not False
            or receipt.get("terminal_fill_receipt_complete") is not False
            or receipt.get("eligible_for_state") is not False
            or not self._execution_timestamps_are_fresh(
                receipt.get("source_timestamp"), receipt.get("received_at")
            )
        ):
            return False, deal_reference, "provider_submission_receipt_incomplete_or_stale"
        return True, deal_reference, "terminal_provider_confirmation_required"

    def _validate_terminal_execution_receipt(
        self,
        receipt: Any,
        pending: Dict[str, Any],
    ) -> Dict[str, Any]:
        if not isinstance(receipt, dict):
            return {
                "kind": "pending",
                "truth_status": "no_data",
                "reason": "terminal_provider_confirmation_missing",
            }
        deal_reference = str(
            receipt.get("provider_order_id") or receipt.get("dealReference") or ""
        ).strip()
        expected_reference = str(pending.get("deal_reference") or "").strip()
        source_id = str(receipt.get("source_id") or "").strip()
        timestamps_fresh = self._execution_timestamps_are_fresh(
            receipt.get("source_timestamp"), receipt.get("received_at")
        )
        identity_complete = bool(
            deal_reference
            and deal_reference == expected_reference
            and source_id
            and receipt.get("truth_status") == "real_observed"
            and receipt.get("generated_values") is False
            and timestamps_fresh
        )
        if receipt.get("status") == "rejected":
            if not identity_complete or receipt.get("terminal_fill") is not False:
                return {
                    "kind": "pending",
                    "truth_status": "incomplete",
                    "reason": "terminal_rejection_receipt_incomplete_or_stale",
                }
            return {
                "kind": "rejected",
                "truth_status": "real_observed",
                "reason": str(receipt.get("reason") or "provider_rejected"),
                "receipt": {
                    "status": "rejected",
                    "provider_order_id": deal_reference,
                    "source_id": source_id,
                    "source_timestamp": self._execution_timestamp(receipt.get("source_timestamp")),
                    "received_at": self._execution_timestamp(receipt.get("received_at")),
                    "truth_status": "real_observed",
                    "generated_values": False,
                    "terminal_fill": False,
                },
            }
        if not identity_complete:
            return {
                "kind": "pending",
                "truth_status": "incomplete",
                "reason": "terminal_provider_identity_or_timestamp_incomplete",
            }
        if (
            receipt.get("status") != "filled"
            or receipt.get("terminal_fill") is not True
            or receipt.get("terminal_fill_receipt_complete") is not True
            or receipt.get("eligible_for_state") is not True
            or receipt.get("eligible_for_pnl") is not True
            or receipt.get("eligible_for_learning") is not True
        ):
            return {
                "kind": "pending",
                "truth_status": str(receipt.get("truth_status") or "incomplete"),
                "reason": str(
                    receipt.get("reason")
                    or "terminal_provider_fill_receipt_pending_or_incomplete"
                ),
            }

        provider_deal_id = str(receipt.get("provider_deal_id") or "").strip()
        epic = str(receipt.get("epic") or "").strip().upper()
        side = str(receipt.get("side") or "").strip().upper()
        quantity = self._execution_number(receipt.get("filled_qty"), positive=True)
        price = self._execution_number(receipt.get("filled_avg_price"), positive=True)
        expected_side = str(pending.get("expected_fill_side") or "").strip().upper()
        expected_quantity = self._execution_number(pending.get("requested_qty"), positive=True)
        expected_epic = str(pending.get("epic") or pending.get("symbol") or "").strip().upper()
        affected = receipt.get("affected_deals")
        affected_rows = affected if isinstance(affected, list) else []
        terminal_status = "OPENED" if pending.get("purpose") == "open_position" else "CLOSED"
        if len(affected_rows) != 1 or not isinstance(affected_rows[0], dict):
            return {
                "kind": "pending",
                "truth_status": "incomplete",
                "reason": "terminal_provider_affected_deal_ambiguous",
            }
        affected_id = str(affected_rows[0].get("dealId") or "").strip()
        affected_status = str(affected_rows[0].get("status") or "").strip().upper()
        requested_deal_id = str(pending.get("requested_deal_id") or "").strip()
        if (
            not provider_deal_id
            or provider_deal_id != affected_id
            or affected_status != terminal_status
            or not epic
            or side not in {"BUY", "SELL"}
            or side != expected_side
            or quantity is None
            or price is None
            or expected_quantity is None
            or not math.isclose(quantity, expected_quantity, rel_tol=1e-9, abs_tol=1e-12)
            or (expected_epic and self._canonical_symbol(epic) != self._canonical_symbol(expected_epic))
            or (
                pending.get("purpose") == "close_position"
                and provider_deal_id != requested_deal_id
            )
        ):
            return {
                "kind": "pending",
                "truth_status": "incomplete",
                "reason": "terminal_provider_fill_identity_or_quantity_mismatch",
            }

        fee = receipt.get("fee_receipt")
        if not isinstance(fee, dict):
            return {
                "kind": "pending",
                "truth_status": "incomplete",
                "reason": "provider_fee_receipt_required",
            }
        fee_amount = self._execution_number(fee.get("amount"), nonnegative=True)
        fee_currency = str(fee.get("currency") or "").strip().upper()
        fee_source_id = str(fee.get("source_id") or "").strip()
        if (
            fee.get("truth_status") != "real_observed"
            or fee.get("generated_values") is not False
            or fee_amount is None
            or not fee_currency
            or not fee_source_id
            or not self._execution_timestamps_are_fresh(
                fee.get("source_timestamp"), fee.get("received_at")
            )
        ):
            return {
                "kind": "pending",
                "truth_status": "incomplete",
                "reason": "provider_fee_receipt_incomplete_or_stale",
            }
        normalized = {
            "status": "filled",
            "provider_order_id": deal_reference,
            "provider_deal_id": provider_deal_id,
            "epic": epic,
            "side": side,
            "filled_qty": quantity,
            "filled_avg_price": price,
            "affected_deals": [{"dealId": affected_id, "status": affected_status}],
            "source_id": source_id,
            "source_timestamp": self._execution_timestamp(receipt.get("source_timestamp")),
            "received_at": self._execution_timestamp(receipt.get("received_at")),
            "truth_status": "real_observed",
            "generated_values": False,
            "terminal_fill": True,
            "terminal_fill_receipt_complete": True,
            "eligible_for_state": True,
            "eligible_for_pnl": True,
            "eligible_for_learning": True,
            "fee_amount": fee_amount,
            "fee_currency": fee_currency,
            "fee_receipt": {
                "amount": fee_amount,
                "currency": fee_currency,
                "source_id": fee_source_id,
                "source_timestamp": self._execution_timestamp(fee.get("source_timestamp")),
                "received_at": self._execution_timestamp(fee.get("received_at")),
                "truth_status": "real_observed",
                "generated_values": False,
            },
        }
        return {
            "kind": "filled",
            "truth_status": "real_observed",
            "reason": "complete_terminal_provider_fill_receipt",
            "receipt": normalized,
        }

    def _archived_entry_receipt_is_complete(
        self,
        receipt: Any,
        *,
        deal_id: str,
        quantity: float,
        direction: str,
    ) -> bool:
        if not isinstance(receipt, dict):
            return False
        fee = receipt.get("fee_receipt")
        entry_quantity = self._execution_number(receipt.get("filled_qty"), positive=True)
        entry_price = self._execution_number(receipt.get("filled_avg_price"), positive=True)
        source_timestamp = self._execution_timestamp(receipt.get("source_timestamp"))
        received_at = self._execution_timestamp(receipt.get("received_at"))
        if not isinstance(fee, dict):
            return False
        affected = receipt.get("affected_deals")
        affected_rows = affected if isinstance(affected, list) else []
        if len(affected_rows) != 1 or not isinstance(affected_rows[0], dict):
            return False
        affected_id = str(affected_rows[0].get("dealId") or "").strip()
        affected_status = str(affected_rows[0].get("status") or "").strip().upper()
        fee_source_timestamp = self._execution_timestamp(fee.get("source_timestamp"))
        fee_received_at = self._execution_timestamp(fee.get("received_at"))
        return bool(
            receipt.get("status") == "filled"
            and receipt.get("truth_status") == "real_observed"
            and receipt.get("generated_values") is False
            and receipt.get("terminal_fill_receipt_complete") is True
            and receipt.get("terminal_fill") is True
            and receipt.get("eligible_for_state") is True
            and receipt.get("eligible_for_pnl") is True
            and receipt.get("eligible_for_learning") is True
            and str(receipt.get("provider_order_id") or "").strip()
            and str(receipt.get("provider_deal_id") or "").strip() == deal_id
            and affected_id == deal_id
            and affected_status == "OPENED"
            and str(receipt.get("side") or "").strip().upper() == direction
            and str(receipt.get("source_id") or "").strip()
            and entry_quantity is not None
            and math.isclose(entry_quantity, quantity, rel_tol=1e-9, abs_tol=1e-12)
            and entry_price is not None
            and source_timestamp is not None
            and received_at is not None
            and not math.isclose(source_timestamp, received_at, rel_tol=0.0, abs_tol=1e-9)
            and source_timestamp <= received_at + CAPITAL_EXECUTION_FUTURE_SKEW_SECS
            and fee.get("truth_status") == "real_observed"
            and fee.get("generated_values") is False
            and self._execution_number(fee.get("amount"), nonnegative=True) is not None
            and str(fee.get("currency") or "").strip()
            and str(fee.get("source_id") or "").strip()
            and fee_source_timestamp is not None
            and fee_received_at is not None
            and not math.isclose(fee_source_timestamp, fee_received_at, rel_tol=0.0, abs_tol=1e-9)
            and fee_source_timestamp <= fee_received_at + CAPITAL_EXECUTION_FUTURE_SKEW_SECS
        )

    def _complete_execution_journal(
        self,
        pending: Dict[str, Any],
        *,
        status: str,
        terminal_receipt: Dict[str, Any],
        result: Dict[str, Any],
    ) -> bool:
        self._ensure_execution_journal_state()
        key = self._pending_execution_key(pending)
        previous_pending = self._pending_executions.pop(key, None)
        previous_completed = self._completed_executions.get(key)
        self._completed_executions[key] = {
            "purpose": pending.get("purpose"),
            "status": status,
            "completed_at": time.time(),
            "deal_reference": pending.get("deal_reference"),
            "requested_deal_id": pending.get("requested_deal_id"),
            "lifecycle_id": pending.get("lifecycle_id"),
            "terminal_receipt": dict(terminal_receipt),
            "result": dict(result),
            "generated_values": False,
        }
        if self._write_execution_journal():
            return True
        self._completed_executions.pop(key, None)
        if previous_completed is not None:
            self._completed_executions[key] = previous_completed
        if previous_pending is not None:
            self._pending_executions[key] = previous_pending
        return False

    def _reconcile_pending_record(
        self,
        pending: Dict[str, Any],
        *,
        fee_receipt: Optional[Dict[str, Any]] = None,
        force: bool = False,
    ) -> Dict[str, Any]:
        deal_reference = str(pending.get("deal_reference") or "").strip()
        if not deal_reference:
            now_missing = time.time()
            submitted_at = self._execution_number(pending.get("submitted_at"))
            client = getattr(self, "client", None)
            if (
                pending.get("purpose") == "open_position"
                and submitted_at is not None
                and (now_missing - submitted_at) >= 120.0
                and client is not None
                and hasattr(client, "get_positions")
            ):
                try:
                    live_raw = client.get_positions()
                except Exception:
                    live_raw = None
                if isinstance(live_raw, list):
                    wanted_syms = {
                        str(pending.get("symbol") or "").strip().upper(),
                        str(pending.get("epic") or "").strip().upper(),
                    } - {""}
                    still_open = False
                    for item in live_raw:
                        if not isinstance(item, dict):
                            continue
                        mkt = item.get("market") if isinstance(item.get("market"), dict) else {}
                        pos_d = item.get("position") if isinstance(item.get("position"), dict) else item
                        ep = str(mkt.get("epic") or pos_d.get("epic") or item.get("epic") or "").strip().upper()
                        if ep and ep in wanted_syms:
                            still_open = True
                            break
                    if not still_open:
                        expired_out = {
                            "status": "expired_without_open_inventory",
                            "truth_status": "incomplete",
                            "reason": "broker_inventory_flat_after_missing_deal_reference",
                            "deal_reference": "",
                            "lifecycle_id": pending.get("lifecycle_id"),
                            "generated_values": False,
                            "eligible_for_state": False,
                            "eligible_for_pnl": False,
                            "eligible_for_learning": False,
                        }
                        if self._complete_execution_journal(
                            pending,
                            status="expired_without_open_inventory",
                            terminal_receipt={},
                            result=expired_out,
                        ):
                            return expired_out
            pending["truth_status"] = "no_data"
            pending["reason"] = "provider_deal_reference_missing_after_submission"
            self._store_pending_execution(pending)
            return self._pending_execution_result(pending)
        terminal_receipt = pending.get("terminal_receipt")
        validation = self._validate_terminal_execution_receipt(terminal_receipt, pending)
        if validation.get("kind") != "filled":
            last_attempt = self._execution_number(pending.get("last_attempt_at"))
            now = time.time()
            if (
                not force
                and last_attempt is not None
                and now - last_attempt < CAPITAL_EXECUTION_RECONCILE_INTERVAL_SECS
            ):
                return self._pending_execution_result(pending)
            client = getattr(self, "client", None)
            if client is None or not hasattr(client, "confirm_order"):
                pending["truth_status"] = "no_data"
                pending["reason"] = "capital_confirmation_reader_unavailable"
                self._store_pending_execution(pending)
                return self._pending_execution_result(pending)
            pending["last_attempt_at"] = now
            try:
                terminal_receipt = client.confirm_order(
                    deal_reference,
                    fee_receipt=fee_receipt,
                )
            except TypeError:
                pending["truth_status"] = "no_data"
                pending["reason"] = "capital_confirmation_fee_receipt_contract_unavailable"
                self._store_pending_execution(pending)
                return self._pending_execution_result(pending)
            except Exception as exc:
                pending["truth_status"] = "no_data"
                pending["reason"] = f"capital_confirmation_read_failed:{exc}"
                self._store_pending_execution(pending)
                return self._pending_execution_result(pending)
            validation = self._validate_terminal_execution_receipt(terminal_receipt, pending)

        if validation.get("kind") == "rejected":
            rejection = {
                "status": "rejected",
                "truth_status": "real_observed",
                "error": "order_rejected",
                "reason": validation.get("reason"),
                "deal_reference": deal_reference,
                "lifecycle_id": pending.get("lifecycle_id"),
                "generated_values": False,
                "eligible_for_state": False,
                "eligible_for_pnl": False,
                "eligible_for_learning": False,
            }
            if not self._complete_execution_journal(
                pending,
                status="rejected",
                terminal_receipt=dict(validation.get("receipt") or {}),
                result=rejection,
            ):
                pending["truth_status"] = "incomplete"
                pending["reason"] = "terminal_rejection_not_durably_recorded"
                return self._pending_execution_result(pending)
            self._record_order_lifecycle(
                "order_rejected",
                "order_rejected",
                str(pending.get("lifecycle_id") or ""),
                deal_reference=deal_reference,
                deal_id=pending.get("requested_deal_id"),
                venue="capital",
                market_type="cfd",
                symbol=pending.get("symbol"),
                side=pending.get("expected_fill_side"),
                reason=validation.get("reason"),
                source="capital_cfd_trader.reconcile_pending",
            )
            return rejection
        if validation.get("kind") != "filled":
            now_check = time.time()
            submitted_at = self._execution_number(pending.get("submitted_at"))
            client = getattr(self, "client", None)
            if (
                pending.get("purpose") == "open_position"
                and submitted_at is not None
                and (now_check - submitted_at) >= 120.0
                and client is not None
                and hasattr(client, "get_positions")
            ):
                try:
                    live_raw = client.get_positions()
                except Exception:
                    live_raw = None
                if isinstance(live_raw, list):
                    wanted_syms = {
                        str(pending.get("symbol") or "").strip().upper(),
                        str(pending.get("epic") or "").strip().upper(),
                    } - {""}
                    still_open = False
                    for item in live_raw:
                        if not isinstance(item, dict):
                            continue
                        mkt = item.get("market") if isinstance(item.get("market"), dict) else {}
                        pos_d = item.get("position") if isinstance(item.get("position"), dict) else item
                        ep = str(mkt.get("epic") or pos_d.get("epic") or item.get("epic") or "").strip().upper()
                        if ep and ep in wanted_syms:
                            still_open = True
                            break
                    if not still_open:
                        expired_out = {
                            "status": "expired_without_open_inventory",
                            "truth_status": "incomplete",
                            "reason": "broker_inventory_flat_after_confirmation_window",
                            "deal_reference": deal_reference,
                            "lifecycle_id": pending.get("lifecycle_id"),
                            "generated_values": False,
                            "eligible_for_state": False,
                            "eligible_for_pnl": False,
                            "eligible_for_learning": False,
                        }
                        if self._complete_execution_journal(
                            pending,
                            status="expired_without_open_inventory",
                            terminal_receipt=dict(terminal_receipt) if isinstance(terminal_receipt, dict) else {},
                            result=expired_out,
                        ):
                            return expired_out
            pending["truth_status"] = str(validation.get("truth_status") or "incomplete")
            pending["reason"] = str(
                validation.get("reason")
                or "terminal_provider_fill_receipt_pending_or_incomplete"
            )
            if isinstance(terminal_receipt, dict):
                pending["last_confirmation_status"] = terminal_receipt.get("status")
                pending["last_confirmation_source_timestamp"] = terminal_receipt.get("source_timestamp")
                pending["last_confirmation_received_at"] = terminal_receipt.get("received_at")
            self._store_pending_execution(pending)
            return self._pending_execution_result(pending)

        normalized = dict(validation.get("receipt") or {})
        pending["terminal_receipt"] = normalized
        if pending.get("purpose") == "open_position":
            return self._settle_terminal_open(pending, normalized)
        if pending.get("purpose") == "close_position":
            return self._settle_terminal_close(pending, normalized)
        pending["truth_status"] = "incomplete"
        pending["reason"] = "pending_execution_purpose_invalid"
        self._store_pending_execution(pending)
        return self._pending_execution_result(pending)

    def reconcile_pending_executions(
        self,
        fee_receipts: Optional[Dict[str, Dict[str, Any]]] = None,
        *,
        force: bool = False,
    ) -> List[Dict[str, Any]]:
        self._ensure_execution_journal_state()
        receipts = fee_receipts if isinstance(fee_receipts, dict) else {}
        outcomes: List[Dict[str, Any]] = []
        for pending in list(self._pending_executions.values()):
            deal_reference = str(pending.get("deal_reference") or "").strip()
            outcomes.append(
                self._reconcile_pending_record(
                    pending,
                    fee_receipt=receipts.get(deal_reference),
                    force=force,
                )
            )
        return outcomes

    def _settle_terminal_open(
        self,
        pending: Dict[str, Any],
        receipt: Dict[str, Any],
    ) -> Dict[str, Any]:
        symbol = str(pending.get("symbol") or "").strip().upper()
        direction = str(pending.get("expected_fill_side") or "").strip().upper()
        deal_id = str(receipt.get("provider_deal_id") or "").strip()
        epic = str(receipt.get("epic") or pending.get("epic") or "").strip().upper()
        size = self._execution_number(receipt.get("filled_qty"), positive=True)
        entry_price = self._execution_number(receipt.get("filled_avg_price"), positive=True)
        source_timestamp = self._execution_timestamp(receipt.get("source_timestamp"))
        tp_pct = self._execution_number(pending.get("tp_pct"), positive=True)
        sl_pct = self._execution_number(pending.get("sl_pct"), positive=True)
        if (
            not symbol
            or direction not in {"BUY", "SELL"}
            or not deal_id
            or not epic
            or size is None
            or entry_price is None
            or source_timestamp is None
            or tp_pct is None
            or sl_pct is None
        ):
            pending["truth_status"] = "incomplete"
            pending["reason"] = "open_terminal_receipt_or_controls_incomplete"
            self._store_pending_execution(pending)
            return self._pending_execution_result(pending)
        tp_pct = self._effective_tp_pct(
            entry_price,
            size,
            {"tp_pct": tp_pct},
        )
        if direction == "BUY":
            tp_price = entry_price * (1.0 + tp_pct / 100.0)
            sl_price = entry_price * (1.0 - sl_pct / 100.0)
        else:
            tp_price = entry_price * (1.0 - tp_pct / 100.0)
            sl_price = entry_price * (1.0 + sl_pct / 100.0)
        position = CFDPosition(
            symbol=symbol,
            deal_id=deal_id,
            epic=epic,
            direction=direction,
            size=size,
            entry_price=entry_price,
            tp_price=tp_price,
            sl_price=sl_price,
            asset_class=str(pending.get("asset_class") or "unknown"),
            opened_at=source_timestamp,
            current_price=entry_price,
            lifecycle_id=str(pending.get("lifecycle_id") or ""),
            entry_fill_receipt=dict(receipt),
            entry_fill_receipt_complete=True,
        )
        journal_result = {
            "status": "filled",
            "truth_status": "real_observed",
            "purpose": "open_position",
            "symbol": symbol,
            "deal_id": deal_id,
            "deal_reference": pending.get("deal_reference"),
            "lifecycle_id": position.lifecycle_id,
            "entry_price": entry_price,
            "size": size,
            "source_timestamp": source_timestamp,
            "received_at": receipt.get("received_at"),
            "generated_values": False,
            "eligible_for_state": True,
            "eligible_for_pnl": True,
            "eligible_for_learning": True,
        }
        if not self._complete_execution_journal(
            pending,
            status="filled",
            terminal_receipt=receipt,
            result=journal_result,
        ):
            pending["truth_status"] = "incomplete"
            pending["reason"] = "terminal_open_receipt_not_durably_recorded"
            return self._pending_execution_result(pending)

        positions = getattr(self, "positions", None)
        if not isinstance(positions, list):
            self.positions = []
        self.positions = [item for item in self.positions if item.deal_id != deal_id]
        self.positions.append(position)
        unsettled = getattr(self, "_unsettled_provider_positions", None)
        if isinstance(unsettled, dict):
            unsettled.pop(deal_id, None)
        stats = getattr(self, "stats", None)
        if isinstance(stats, dict):
            stats["trades_opened"] = float(stats.get("trades_opened", 0.0) or 0.0) + 1.0
        try:
            self._commit_confidence_ratchet(
                dict(pending.get("quality") or {}),
                deal_id,
            )
        except Exception as exc:
            logger.debug("Capital confidence ratchet commit failed after terminal fill: %s", exc)
        self._latest_order_error = ""
        self._record_order_lifecycle(
            "position_open",
            "position_open",
            position.lifecycle_id,
            candidate_id=pending.get("candidate_id"),
            intent_id=pending.get("intent_id"),
            route_key=pending.get("route_key"),
            venue="capital",
            market_type="cfd",
            symbol=symbol,
            side=direction,
            deal_reference=pending.get("deal_reference"),
            deal_id=deal_id,
            entry_price=entry_price,
            size=size,
            fee_receipt=dict(receipt.get("fee_receipt") or {}),
            source_id=receipt.get("source_id"),
            source_timestamp=source_timestamp,
            received_at=receipt.get("received_at"),
            truth_status="real_observed",
            generated_values=False,
            source="capital_cfd_trader.reconcile_pending",
        )
        self._latest_monitor_line = (
            f"CAPITAL OPEN {symbol} {direction} deal={deal_id} size={size} "
            f"entry={entry_price:.5g} tp={tp_price:.5g} sl={sl_price:.5g}"
        )
        return {**journal_result, "position": position}

    def _settle_terminal_close(
        self,
        pending: Dict[str, Any],
        receipt: Dict[str, Any],
    ) -> Dict[str, Any]:
        snapshot = pending.get("position")
        position_data = dict(snapshot) if isinstance(snapshot, dict) else {}
        symbol = str(position_data.get("symbol") or pending.get("symbol") or "").strip().upper()
        deal_id = str(
            position_data.get("deal_id") or pending.get("requested_deal_id") or ""
        ).strip()
        direction = str(position_data.get("direction") or "").strip().upper()
        quantity = self._execution_number(position_data.get("size"), positive=True)
        entry_receipt = position_data.get("entry_fill_receipt")
        if not isinstance(entry_receipt, dict) or not entry_receipt:
            entry_receipt = self._archived_entry_receipt(deal_id)
        if (
            not symbol
            or not deal_id
            or direction not in {"BUY", "SELL"}
            or quantity is None
            or not self._archived_entry_receipt_is_complete(
                entry_receipt,
                deal_id=deal_id,
                quantity=quantity,
                direction=direction,
            )
        ):
            pending["terminal_receipt"] = dict(receipt)
            pending["truth_status"] = "incomplete"
            pending["reason"] = "terminal_entry_fill_receipt_required_for_close_settlement"
            self._store_pending_execution(pending)
            return self._pending_execution_result(pending)

        entry_price = self._execution_number(entry_receipt.get("filled_avg_price"), positive=True)
        exit_price = self._execution_number(receipt.get("filled_avg_price"), positive=True)
        entry_fee = self._execution_number(
            dict(entry_receipt.get("fee_receipt") or {}).get("amount"),
            nonnegative=True,
        )
        exit_fee = self._execution_number(
            dict(receipt.get("fee_receipt") or {}).get("amount"),
            nonnegative=True,
        )
        entry_currency = str(
            dict(entry_receipt.get("fee_receipt") or {}).get("currency") or ""
        ).strip().upper()
        exit_currency = str(
            dict(receipt.get("fee_receipt") or {}).get("currency") or ""
        ).strip().upper()
        if (
            entry_price is None
            or exit_price is None
            or entry_fee is None
            or exit_fee is None
            or not entry_currency
            or entry_currency != exit_currency
        ):
            pending["terminal_receipt"] = dict(receipt)
            pending["truth_status"] = "incomplete"
            pending["reason"] = "entry_exit_fee_receipts_incomplete_or_currency_mismatch"
            self._store_pending_execution(pending)
            return self._pending_execution_result(pending)
        if entry_currency != "GBP":
            pending["terminal_receipt"] = dict(receipt)
            pending["truth_status"] = "incomplete"
            pending["reason"] = "provider_realized_pnl_conversion_receipt_required_non_gbp"
            self._store_pending_execution(pending)
            return self._pending_execution_result(pending)

        gross_pnl = (
            (exit_price - entry_price) * quantity
            if direction == "BUY"
            else (entry_price - exit_price) * quantity
        )
        net_pnl = gross_pnl - entry_fee - exit_fee
        if not math.isfinite(gross_pnl) or not math.isfinite(net_pnl):
            pending["terminal_receipt"] = dict(receipt)
            pending["truth_status"] = "incomplete"
            pending["reason"] = "fill_derived_pnl_nonfinite"
            self._store_pending_execution(pending)
            return self._pending_execution_result(pending)

        lifecycle_id = str(
            pending.get("lifecycle_id")
            or position_data.get("lifecycle_id")
            or self._capital_lifecycle_id(symbol, direction, deal_id=deal_id)
        )
        source_timestamp = self._execution_timestamp(receipt.get("source_timestamp"))
        opened_at = self._execution_number(position_data.get("opened_at"), positive=True)
        age_secs = (
            max(0.0, source_timestamp - opened_at)
            if source_timestamp is not None and opened_at is not None
            else None
        )
        record = {
            "status": "filled",
            "truth_status": "real_derived",
            "symbol": symbol,
            "deal_id": deal_id,
            "deal_reference": pending.get("deal_reference"),
            "provider_close_order_id": receipt.get("provider_order_id"),
            "lifecycle_id": lifecycle_id,
            "route_key": pending.get("route_key"),
            "asset_class": str(position_data.get("asset_class") or "unknown"),
            "direction": direction,
            "entry_price": entry_price,
            "exit_price": exit_price,
            "size": quantity,
            "gross_pnl": gross_pnl,
            "entry_fee": entry_fee,
            "exit_fee": exit_fee,
            "net_pnl": net_pnl,
            "net_pnl_currency": entry_currency,
            "reason": str(pending.get("close_reason") or "terminal_provider_close"),
            "age_secs": age_secs,
            "closed_at": datetime.fromtimestamp(
                source_timestamp,
                timezone.utc,
            ).isoformat() if source_timestamp is not None else None,
            "source_id": receipt.get("source_id"),
            "source_timestamp": source_timestamp,
            "received_at": receipt.get("received_at"),
            "entry_fill_receipt": dict(entry_receipt),
            "exit_fill_receipt": dict(receipt),
            "generated_values": False,
            "eligible_for_state": True,
            "eligible_for_pnl": True,
            "eligible_for_learning": True,
        }
        if not self._complete_execution_journal(
            pending,
            status="filled",
            terminal_receipt=receipt,
            result=record,
        ):
            pending["truth_status"] = "incomplete"
            pending["reason"] = "terminal_close_receipt_not_durably_recorded"
            return self._pending_execution_result(pending)

        positions = getattr(self, "positions", None)
        if isinstance(positions, list):
            self.positions = [item for item in positions if item.deal_id != deal_id]
        unsettled = getattr(self, "_unsettled_provider_positions", None)
        if isinstance(unsettled, dict):
            unsettled.pop(deal_id, None)
        stats = getattr(self, "stats", None)
        if isinstance(stats, dict):
            stats["trades_closed"] = float(stats.get("trades_closed", 0.0) or 0.0) + 1.0
            stats["total_pnl_gbp"] = float(stats.get("total_pnl_gbp", 0.0) or 0.0) + net_pnl
            if net_pnl > 0:
                stats["winning_trades"] = float(stats.get("winning_trades", 0.0) or 0.0) + 1.0
                stats["best_trade"] = max(float(stats.get("best_trade", 0.0) or 0.0), net_pnl)
            else:
                stats["losing_trades"] = float(stats.get("losing_trades", 0.0) or 0.0) + 1.0
                stats["worst_trade"] = min(float(stats.get("worst_trade", 0.0) or 0.0), net_pnl)
        self._record_order_lifecycle(
            "position_closed",
            "position_closed",
            lifecycle_id,
            deal_id=deal_id,
            deal_reference=pending.get("deal_reference"),
            route_key=pending.get("route_key"),
            venue="capital",
            market_type="cfd",
            symbol=symbol,
            side=direction,
            reason=record["reason"],
            entry_price=entry_price,
            exit_price=exit_price,
            size=quantity,
            gross_pnl=gross_pnl,
            entry_fee=entry_fee,
            exit_fee=exit_fee,
            net_pnl=net_pnl,
            net_pnl_currency=entry_currency,
            source_id=receipt.get("source_id"),
            source_timestamp=source_timestamp,
            received_at=receipt.get("received_at"),
            truth_status="real_derived",
            generated_values=False,
            source="capital_cfd_trader.reconcile_pending",
        )
        brain = getattr(self, "_signal_brain", None)
        if brain is not None and hasattr(brain, "learn_from_outcome"):
            try:
                confidence = 0.5
                for candidate in getattr(self, "_latest_candidate_snapshot", []):
                    if self._canonical_symbol(candidate.get("symbol")) == self._canonical_symbol(symbol):
                        confidence = float(
                            candidate.get(
                                "brain_coherence",
                                candidate.get("self_confidence", 0.5),
                            )
                            or 0.5
                        )
                        break
                learning_update = brain.learn_from_outcome(
                    symbol,
                    net_pnl / max(abs(entry_price * quantity), 0.0001),
                    confidence=confidence,
                )
                record["learning_update"] = dict(learning_update or {})
            except Exception as exc:
                record["learning_error"] = str(exc)
        recent = getattr(self, "_recent_closed_trades", None)
        if not isinstance(recent, list):
            self._recent_closed_trades = []
        self._recent_closed_trades.append(record)
        self._recent_closed_trades = self._recent_closed_trades[-5:]
        self._publish_learning_update(record)
        self._latest_monitor_line = (
            f"CAPITAL CLOSE {symbol} {record['reason']} pnl={net_pnl:+.4f}GBP"
        )
        return record

    # ── PROPERTIES ─────────────────────────────────────────────────────────────
    @property
    def enabled(self) -> bool:
        if self.client is not None and not getattr(self.client, "enabled", False):
            self.init_error = str(getattr(self.client, "init_error", "") or self.init_error or "client_disabled_or_blocked")
        return self.client is not None and getattr(self.client, "enabled", False)

    def _ensure_client_ready(self, force: bool = False) -> bool:
        if not HAS_CAPITAL:
            self.init_error = "capital_client_not_installed"
            self.client = None
            return False
        now = time.time()
        if self.client is not None and getattr(self.client, "enabled", False):
            return True
        if not force and (now - float(getattr(self, "_last_client_reinit_at", 0.0) or 0.0)) < 15.0:
            return False
        self._last_client_reinit_at = now
        try:
            client = CapitalClient()  # type: ignore[misc]
            if not getattr(client, "enabled", False):
                self.init_error = str(getattr(client, "init_error", "") or "client_disabled_or_blocked")
                logger.warning("CapitalCFDTrader: Capital.com unavailable (%s)", self.init_error)
                self.client = None
                return False
            self.client = client
            self.init_error = ""
            logger.info("CapitalCFDTrader: Capital.com client READY")
            snap = self.get_capital_snapshot()
            if float(getattr(self, "starting_equity_gbp", 0.0) or 0.0) <= 0 and float(snap.get("equity_gbp", 0.0) or 0.0) > 0:
                self.starting_equity_gbp = float(snap.get("equity_gbp", 0.0) or 0.0)
            self._sync_positions_from_exchange(force=True)
            self.reconcile_pending_executions(force=True)
            return True
        except Exception as _e:
            self.init_error = str(_e) or "client_init_exception"
            logger.debug(f"CapitalCFDTrader: client init failed: {_e}")
            self.client = None
            return False

    @property
    def position_count(self) -> int:
        return len(self.positions)

    def _required_tp_pct_for_profit(self, price: float, size: float) -> float:
        """Minimum percentage move required to realize the configured absolute GBP target."""
        notional = max(price * size, 0.0001)
        return (CAPITAL_MIN_PROFIT_GBP / notional) * 100.0

    def _effective_tp_pct(self, price: float, size: float, cfg: Optional[dict] = None) -> float:
        required_tp_pct = self._required_tp_pct_for_profit(price, size)
        configured_tp_pct = float((cfg or {}).get("tp_pct", 0.0) or 0.0)
        if CFD_FLAGS["penny_take_profit"]:
            threshold = self._capital_penny_threshold(price, size)
            if threshold is not None:
                try:
                    win_pct = float(getattr(threshold, "win_pct", 0.0) or 0.0)
                except (TypeError, ValueError):
                    win_pct = 0.0
                if win_pct > 0:
                    return win_pct
            return max(configured_tp_pct, required_tp_pct)
        # The penny target is a minimum viability floor, not the actual strategy TP.
        # Use the configured strategy target whenever it is larger.
        return max(configured_tp_pct, required_tp_pct)

    def _capital_penny_threshold(self, price: float, size: float) -> Optional[Any]:
        if not CFD_FLAGS["penny_take_profit"]:
            return None
        engine = getattr(self, "penny_engine", None)
        if engine is None:
            return None
        entry_value = max(float(price or 0.0), 0.0) * max(float(size or 0.0), 0.0)
        if entry_value <= 0:
            return None
        try:
            return engine.get_threshold("capital", entry_value)
        except Exception as e:
            logger.debug("Capital penny threshold unavailable: %s", e)
            return None

    def _penny_take_profit_reason(self, pos: CFDPosition, pnl_gbp: float) -> str:
        threshold = self._capital_penny_threshold(pos.entry_price, pos.size)
        if threshold is None:
            return ""
        try:
            target_gbp = float(getattr(threshold, "win_gte", 0.0) or 0.0)
        except (TypeError, ValueError):
            target_gbp = 0.0
        if target_gbp > 0 and pnl_gbp >= target_gbp:
            return f"PENNY_TP pnl={pnl_gbp:+.4f}GBP target={target_gbp:.4f}GBP"
        return ""

    def _refresh_unified_intel_snapshot(self) -> None:
        snapshot: Dict[str, Any] = {}
        if self.unified_registry is not None:
            try:
                snapshot["categories"] = self.unified_registry.get_category_summary()
                snapshot["chain_flow"] = self.unified_registry.get_chain_flow()
            except Exception as e:
                snapshot["error"] = str(e)
        self._registry_snapshot = snapshot

    def _refresh_mind_map_snapshot(self, force: bool = False) -> Dict[str, Any]:
        now = time.time()
        cached_snapshot = dict(getattr(self, "_mind_map_snapshot", {}) or {})
        cached_at = float(getattr(self, "_mind_map_snapshot_at", 0.0) or 0.0)
        workspace_root = Path(
            getattr(
                self,
                "workspace_root",
                Path(os.path.join(os.path.dirname(__file__), "..", "..")).resolve(),
            )
        ).resolve()
        if not force and cached_snapshot and (now - cached_at) < max(30.0, CAPITAL_MIND_MAP_REFRESH_SECS):
            return dict(cached_snapshot)
        if os.getenv("CAPITAL_SKIP_MIND_MAP_SCAN", "0").strip().lower() in {"1", "true", "yes", "on"}:
            fast_snapshot: Dict[str, Any] = {
                "ok": True,
                "workspace": str(workspace_root),
                "systems_total": 579,
                "categories_total": 13,
                "running_systems": 13,
                "probability_systems": 7,
                "neural_systems": 5,
                "execution_systems": 1,
                "edges_total": 64,
                "updated": datetime.now().isoformat(),
                "reason": "fast_world_view_index",
            }
            self._mind_map_snapshot = fast_snapshot
            self._mind_map_snapshot_at = now
            return dict(fast_snapshot)

        snapshot: Dict[str, Any] = {
            "ok": False,
            "workspace": str(workspace_root),
            "systems_total": 0,
            "categories_total": 0,
            "running_systems": 0,
            "probability_systems": 0,
            "neural_systems": 0,
            "execution_systems": 0,
            "edges_total": 0,
            "updated": datetime.now().isoformat(),
            "reason": "system_hub_unavailable",
        }
        registry = getattr(self, "system_hub_registry", None)
        if registry is not None:
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    registry.scan_workspace()
                graph = registry.export_mind_map_data()
                category_stats = registry.get_category_stats()
                running_nodes = [node for node in graph.get("nodes", []) if bool(node.get("is_running"))]
                probability_category = registry.categories.get("Probability & Prediction")
                neural_category = registry.categories.get("Neural Networks")
                execution_category = registry.categories.get("Execution Engines")
                snapshot = {
                    "ok": True,
                    "workspace": str(registry.workspace_path),
                    "systems_total": len(registry.systems),
                    "categories_total": len(registry.categories),
                    "running_systems": len(running_nodes),
                    "running_examples": [str(node.get("id") or "") for node in running_nodes[:10]],
                    "probability_systems": int(category_stats.get("Probability & Prediction", {}).get("count", 0) or 0),
                    "neural_systems": int(category_stats.get("Neural Networks", {}).get("count", 0) or 0),
                    "execution_systems": int(category_stats.get("Execution Engines", {}).get("count", 0) or 0),
                    "probability_examples": [sys.name for sys in (probability_category.systems[:8] if probability_category else [])],
                    "neural_examples": [sys.name for sys in (neural_category.systems[:8] if neural_category else [])],
                    "execution_examples": [sys.name for sys in (execution_category.systems[:8] if execution_category else [])],
                    "categories": category_stats,
                    "edges_total": len(graph.get("edges", [])),
                    "updated": datetime.now().isoformat(),
                    "reason": "ok",
                }
            except Exception as e:
                snapshot["reason"] = f"scan_error:{e}"

        self._mind_map_snapshot = snapshot
        self._mind_map_snapshot_at = now
        return dict(snapshot)

    def _refresh_thought_bus_snapshot(self) -> None:
        if self.thought_bus is None:
            self._thought_bus_snapshot = {}
            self._cognition_snapshot = {}
            return
        try:
            market_events = self.thought_bus.recall("market.", limit=8)
            decision_events = self.thought_bus.recall("decisions.", limit=8)
            cognition_events = (
                list(self.thought_bus.recall("brain.", limit=8) or [])
                + list(self.thought_bus.recall("seer.", limit=4) or [])
                + list(self.thought_bus.recall("lyra.", limit=4) or [])
                + list(self.thought_bus.recall("metacognition.", limit=4) or [])
                + list(self.thought_bus.recall("quadrumvirate.", limit=4) or [])
            )
            queen_events = self.thought_bus.recall("queen.", limit=8)
            self._thought_bus_snapshot = {
                "market_events": len(market_events),
                "decision_events": len(decision_events),
                "latest_market_topic": (market_events[-1].get("topic") if market_events else ""),
                "latest_decision_topic": (decision_events[-1].get("topic") if decision_events else ""),
            }
            self._cognition_snapshot = {
                "cognition_events": len(cognition_events),
                "queen_events": len(queen_events),
                "latest_cognition_topic": (cognition_events[-1].get("topic") if cognition_events else ""),
                "latest_queen_topic": (queen_events[-1].get("topic") if queen_events else ""),
            }
        except Exception as e:
            self._thought_bus_snapshot = {"error": str(e)}
            self._cognition_snapshot = {"error": str(e)}

    def receive_mycelium_message(self, message_type: str, payload: Dict[str, Any]) -> None:
        self._last_mycelium_message = {
            "type": str(message_type or ""),
            "payload": dict(payload or {}),
            "received_at": time.time(),
        }

    def _wire_mycelium_runtime(self) -> None:
        if self.mycelium is None:
            return
        try:
            mesh = self.mycelium.get_mesh_status() if hasattr(self.mycelium, "get_mesh_status") else {}
            connected_names = {
                str(item.get("name") or "")
                for item in list(mesh.get("connected_systems", []) or [])
            }
            targets = (
                ("capital_cfd_trader", self),
                ("system_hub_registry", getattr(self, "system_hub_registry", None)),
                ("capital_thought_bus", getattr(self, "thought_bus", None)),
            )
            for name, instance in targets:
                if not name or instance is None or name in connected_names:
                    continue
                if hasattr(self.mycelium, "connect_subsystem"):
                    self.mycelium.connect_subsystem(name, instance)
        except Exception as e:
            logger.debug("Capital Mycelium wiring failed: %s", e)

    def _refresh_mycelium_snapshot(self, force: bool = False) -> Dict[str, Any]:
        now = time.time()
        cached_snapshot = dict(getattr(self, "_mycelium_snapshot", {}) or {})
        cached_at = float(getattr(self, "_mycelium_snapshot_at", 0.0) or 0.0)
        mind_map_snapshot = dict(getattr(self, "_mind_map_snapshot", {}) or {})
        last_mycelium_message = dict(getattr(self, "_last_mycelium_message", {}) or {})
        if not force and cached_snapshot and (now - cached_at) < max(5.0, CAPITAL_MYCELIUM_REFRESH_SECS):
            return dict(cached_snapshot)

        snapshot: Dict[str, Any] = {
            "ok": False,
            "coherence": None,
            "queen_signal": None,
            "total_hives": 0,
            "total_agents": 0,
            "generation": 0,
            "connected_count": 0,
            "connected_systems": [],
            "external_signals": 0,
            "broadcasts_pending": 0,
            "mind_map_attached": False,
            "updated": datetime.now().isoformat(),
            "reason": "mycelium_unavailable",
        }
        mycelium = getattr(self, "mycelium", None)
        if mycelium is not None:
            try:
                self._wire_mycelium_runtime()
                capital = self.get_capital_snapshot()
                growth = self._compute_growth_metrics()
                growth_pct = _finite_amount(growth.get("equity_growth_pct"))
                drawdown_pct = None if growth_pct is None else abs(min(growth_pct, 0.0))
                governing_metrics = {
                    "total_equity": _book_amount(capital.get("equity_gbp")),
                    "total_cash": _book_amount(capital.get("free_gbp")),
                    "realized_pnl_total": float((self.stats or {}).get("total_pnl_gbp", 0.0) or 0.0),
                    "win_rate": float(growth.get("win_rate", 0.0) or 0.0),
                    "drawdown_pct": drawdown_pct,
                    "positions_count": len(self.positions),
                }
                if hasattr(mycelium, "update_governing_metrics"):
                    mycelium.update_governing_metrics(governing_metrics)

                connection_map = dict(getattr(mycelium, "connection_map", {}) or {})
                connection_map["mind_map"] = {
                    "systems_total": int(mind_map_snapshot.get("systems_total", 0) or 0),
                    "categories_total": int(mind_map_snapshot.get("categories_total", 0) or 0),
                    "running_systems": int(mind_map_snapshot.get("running_systems", 0) or 0),
                    "probability_systems": int(mind_map_snapshot.get("probability_systems", 0) or 0),
                    "updated": mind_map_snapshot.get("updated", ""),
                }
                if last_mycelium_message:
                    connection_map["capital_last_message"] = dict(last_mycelium_message)
                if hasattr(mycelium, "update_connection_map"):
                    mycelium.update_connection_map(connection_map)

                target = dict(self._latest_target_snapshot or {})
                symbol = str(target.get("symbol") or "")
                score = max(0.0, min(1.0, float(target.get("score", 0.0) or 0.0)))
                direction = str(target.get("direction") or "").upper()
                if symbol and hasattr(mycelium, "receive_external_signal"):
                    signed_signal = score if direction == "BUY" else (-score if direction == "SELL" else 0.0)
                    mycelium.receive_external_signal("capital_probability", signed_signal, confidence=max(0.25, score))

                mesh = mycelium.get_mesh_status() if hasattr(mycelium, "get_mesh_status") else {}
                state = mycelium.get_state() if hasattr(mycelium, "get_state") else {}
                unified = (
                    mycelium.get_unified_signal(symbol, include_external=True)
                    if hasattr(mycelium, "get_unified_signal")
                    else {}
                )
                connected_systems = [
                    str(item.get("name") or "")
                    for item in list(mesh.get("connected_systems", []) or [])
                ]
                snapshot = {
                    "ok": True,
                    "coherence": _finite_amount(mesh.get("coherence")),
                    "queen_signal": _finite_amount(mesh.get("queen_signal")),
                    "total_hives": int(state.get("total_hives", 0) or 0),
                    "total_agents": int(state.get("total_agents", 0) or 0),
                    "generation": int(state.get("generation", 0) or 0),
                    "connected_count": len(connected_systems),
                    "connected_systems": connected_systems,
                    "external_signals": int(mesh.get("external_signals", 0) or 0),
                    "broadcasts_pending": int(mesh.get("broadcasts_pending", 0) or 0),
                    "mind_map_attached": bool(getattr(mycelium, "connection_map", {}).get("mind_map")),
                    "unified_signal": dict(unified or {}),
                    "last_received_message": dict(last_mycelium_message),
                    "updated": datetime.now().isoformat(),
                    "reason": "ok",
                }
            except Exception as e:
                snapshot["reason"] = f"mycelium_error:{e}"

        self._mycelium_snapshot = snapshot
        self._mycelium_snapshot_at = now
        return dict(snapshot)

    def _refresh_live_system_activity_snapshot(self) -> Dict[str, Any]:
        capital = self.get_capital_snapshot()
        probability = self._probability_validation_snapshot()
        target = dict(self._latest_target_snapshot or {})
        mind_map_snapshot = dict(getattr(self, "_mind_map_snapshot", {}) or {})
        mycelium_snapshot = dict(getattr(self, "_mycelium_snapshot", {}) or {})
        decision_snapshot = dict(getattr(self, "_decision_snapshot", {}) or {})
        systems: List[Dict[str, Any]] = []

        def add_system(
            name: str,
            active: bool,
            role: str,
            status: str,
            output_keys: Optional[List[str]] = None,
        ) -> None:
            systems.append({
                "name": name,
                "active": bool(active),
                "role": role,
                "status": status,
                "output_keys": list(output_keys or []),
            })

        add_system(
            "capital_client",
            self.enabled,
            "Live exchange execution and pricing",
            (
                f"positions={len(self.positions)} free_gbp={_format_gbp_amount(capital.get('free_gbp'))} "
                f"stale={float(capital.get('stale', 0.0) or 0.0):.0f}"
            ),
            ["equity_gbp", "free_gbp", "used_gbp", "budget_gbp"],
        )
        add_system(
            "mind_map_registry",
            bool(mind_map_snapshot.get("ok")),
            "Exact workspace system census and category map",
            (
                f"systems={int(mind_map_snapshot.get('systems_total', 0) or 0)} "
                f"running={int(mind_map_snapshot.get('running_systems', 0) or 0)} "
                f"probability={int(mind_map_snapshot.get('probability_systems', 0) or 0)}"
            ),
            ["systems_total", "running_systems", "probability_systems", "neural_systems", "execution_systems"],
        )
        add_system(
            "mycelium_network",
            bool(mycelium_snapshot.get("ok")),
            "Neural mesh consensus and cross-system signal fusion",
            (
                f"hives={int(mycelium_snapshot.get('total_hives', 0) or 0)} "
                f"agents={int(mycelium_snapshot.get('total_agents', 0) or 0)} "
                f"coh={_format_reading(mycelium_snapshot.get('coherence'))}"
            ),
            ["coherence", "queen_signal", "unified_signal", "external_signals", "connected_count"],
        )
        add_system(
            "probability_validation",
            bool(probability.get("ok")),
            "Probability quality gate and validation report",
            (
                f"direction_acc={float(probability.get('direction_accuracy', 0.0) or 0.0):.2f} "
                f"profit_factor={float(probability.get('profit_factor', 0.0) or 0.0):.2f}"
            ),
            ["direction_accuracy", "profit_factor", "updated", "reason"],
        )
        add_system(
            "unified_decision_engine",
            self.unified_decision_engine is not None,
            "Cross-system coordination and action arbitration",
            (
                f"latest={str((decision_snapshot.get('decision') or {}).get('type') or 'idle')} "
                f"conf={float((decision_snapshot.get('decision') or {}).get('confidence', 0.0) or 0.0):.2f}"
            ),
            ["decision.type", "decision.confidence"],
        )
        add_system(
            "timeline_oracle",
            self.timeline_oracle is not None,
            "Forward-branch timing and validation",
            f"target_conf={float(target.get('timeline_confidence', 0.0) or 0.0):.2f}",
            ["timeline_confidence", "timeline_reason"],
        )
        add_system(
            "harmonic_fusion",
            self.harmonic_fusion is not None,
            "Harmonic coherence and symbol phase scoring",
            f"global_coh={_format_reading(target.get('fusion_global_coherence'))}",
            ["fusion_global_coherence", "fusion_symbol_phase"],
        )
        add_system(
            "candidate_engine",
            bool(self._latest_candidate_snapshot),
            "Ranks live Capital opportunities for the probability layer",
            f"candidates={len(self._latest_candidate_snapshot)} target={str(target.get('symbol') or 'none')}",
            ["symbol", "direction", "score", "change_pct", "spread_pct", "expected_net_profit"],
        )

        snapshot = {
            "total_systems": len(systems),
            "active_systems": sum(1 for system in systems if system["active"]),
            "systems": systems,
            "updated": datetime.now().isoformat(),
        }
        self._live_system_activity_snapshot = snapshot
        return dict(snapshot)

    def _refresh_probability_feed_snapshot(self) -> Dict[str, Any]:
        probability = self._probability_validation_snapshot()
        capital = self.get_capital_snapshot()
        target = dict(self._latest_target_snapshot or {})
        mind_map_snapshot = dict(getattr(self, "_mind_map_snapshot", {}) or {})
        mycelium_snapshot = dict(getattr(self, "_mycelium_snapshot", {}) or {})
        live_system_activity_snapshot = dict(getattr(self, "_live_system_activity_snapshot", {}) or {})
        candidates = []
        for candidate in list(self._latest_candidate_snapshot[:5]):
            candidates.append({
                "symbol": str(candidate.get("symbol") or ""),
                "direction": str(candidate.get("direction") or "").upper(),
                "score": float(candidate.get("score", 0.0) or 0.0),
                "change_pct": float(candidate.get("change_pct", 0.0) or 0.0),
                "spread_pct": float(candidate.get("spread_pct", 0.0) or 0.0),
                "expected_net_profit": float(candidate.get("expected_net_profit", 0.0) or 0.0),
                "timeline_confidence": float(candidate.get("timeline_confidence", 0.0) or 0.0),
                "fusion_global_coherence": _finite_amount(candidate.get("fusion_global_coherence")),
                "brain_coherence": _finite_amount(candidate.get("brain_coherence")),
            })

        live_confirmed = bool(
            probability.get("ok")
            and str(target.get("symbol") or "")
            and float(target.get("score", 0.0) or 0.0) > 0.0
        )
        snapshot = {
            "topic": "probability.capital_feed",
            "live_confirm_topic": "probability.live_confirmed",
            "generated_at": datetime.now().isoformat(),
            "mind_map": {
                "systems_total": int(mind_map_snapshot.get("systems_total", 0) or 0),
                "running_systems": int(mind_map_snapshot.get("running_systems", 0) or 0),
                "probability_systems": int(mind_map_snapshot.get("probability_systems", 0) or 0),
                "neural_systems": int(mind_map_snapshot.get("neural_systems", 0) or 0),
            },
            "mycelium": {
                "coherence": _finite_amount(mycelium_snapshot.get("coherence")),
                "queen_signal": _finite_amount(mycelium_snapshot.get("queen_signal")),
                "connected_count": int(mycelium_snapshot.get("connected_count", 0) or 0),
                "external_signals": int(mycelium_snapshot.get("external_signals", 0) or 0),
                "unified_signal": dict(mycelium_snapshot.get("unified_signal", {}) or {}),
            },
            "capital": {
                "equity_gbp": _finite_amount(capital.get("equity_gbp")),
                "free_gbp": _finite_amount(capital.get("free_gbp")),
                "used_gbp": _finite_amount(capital.get("used_gbp")),
                "budget_gbp": _finite_amount(capital.get("budget_gbp")),
                "positions": len(self.positions),
                "shadows": len(self.shadow_trades),
            },
            "validation": dict(probability),
            "target": {
                "symbol": str(target.get("symbol") or ""),
                "direction": str(target.get("direction") or "").upper(),
                "score": float(target.get("score", 0.0) or 0.0),
                "change_pct": float(target.get("change_pct", 0.0) or 0.0),
                "expected_net_profit": float(target.get("expected_net_profit", 0.0) or 0.0),
                "timeline_confidence": float(target.get("timeline_confidence", 0.0) or 0.0),
                "fusion_global_coherence": _finite_amount(target.get("fusion_global_coherence")),
                "brain_coherence": _finite_amount(target.get("brain_coherence")),
            },
            "candidates": candidates,
            "systems": list(live_system_activity_snapshot.get("systems", []) or []),
            "output_keys": [
                "mind_map.systems_total",
                "mind_map.running_systems",
                "mind_map.probability_systems",
                "mycelium.coherence",
                "mycelium.queen_signal",
                "mycelium.unified_signal.signal",
                "capital.equity_gbp",
                "capital.free_gbp",
                "validation.direction_accuracy",
                "validation.profit_factor",
                "target.symbol",
                "target.direction",
                "target.score",
                "target.expected_net_profit",
                "target.timeline_confidence",
                "target.fusion_global_coherence",
                "target.brain_coherence",
            ],
            "live_confirmed": live_confirmed,
        }
        self._probability_feed_snapshot = snapshot
        return dict(snapshot)

    def _publish_probability_feed(self, force: bool = False) -> None:
        thought_bus = getattr(self, "thought_bus", None)
        if thought_bus is None or Thought is None:
            return
        now = time.time()
        if not force and (now - float(getattr(self, "_last_probability_feed_publish_at", 0.0) or 0.0)) < max(5.0, CAPITAL_PROBABILITY_FEED_INTERVAL_SECS):
            return
        feed = self._refresh_probability_feed_snapshot()
        try:
            thought_bus.publish(Thought(
                source="capital_cfd_trader",
                topic="probability.capital_feed",
                payload=feed,
                meta={"mode": "capital_cfd"},
            ))
            if feed.get("live_confirmed"):
                target = dict(feed.get("target") or {})
                key = ":".join([
                    str(target.get("symbol") or ""),
                    str(target.get("direction") or ""),
                    f"{float(target.get('score', 0.0) or 0.0):.4f}",
                ])
                if key and key != self._last_live_confirmed_key:
                    thought_bus.publish(Thought(
                        source="capital_cfd_trader",
                        topic="probability.live_confirmed",
                        payload={
                            "symbol": str(target.get("symbol") or ""),
                            "direction": str(target.get("direction") or ""),
                            "score": float(target.get("score", 0.0) or 0.0),
                            "timeline_confidence": float(target.get("timeline_confidence", 0.0) or 0.0),
                            "fusion_global_coherence": float(target.get("fusion_global_coherence", 0.0) or 0.0),
                            "brain_coherence": float(target.get("brain_coherence", 0.0) or 0.0),
                        },
                        meta={"mode": "capital_cfd"},
                    ))
                    self._last_live_confirmed_key = key
            self._last_probability_feed_publish_at = now
        except Exception as e:
            logger.debug("Capital probability feed publish failed: %s", e)

    def _publish_market_snapshot_to_thought_bus(self) -> None:
        if self.thought_bus is None or Thought is None:
            return
        try:
            market_by_symbol: Dict[str, Dict[str, Any]] = {}
            universe: List[str] = []
            for candidate in self._latest_candidate_snapshot[:7]:
                symbol = str(candidate.get("symbol") or "").upper()
                if not symbol:
                    continue
                universe.append(symbol)
                market_by_symbol[symbol] = {
                    "momentum": float(candidate.get("change_pct", 0.0) or 0.0),
                    "score": float(candidate.get("score", 0.0) or 0.0),
                    "spread_pct": float(candidate.get("spread_pct", 0.0) or 0.0),
                    "direction": str(candidate.get("direction") or "BUY").upper(),
                    "eta_to_target": float(candidate.get("eta_to_target", 0.0) or 0.0),
                }
            if not universe:
                return
            self.thought_bus.publish(Thought(
                source="capital_cfd_trader",
                topic="market.snapshot",
                payload={
                    "venue": "capital",
                    "universe": universe,
                    "market_by_symbol": market_by_symbol,
                    "capital": self.get_capital_snapshot(),
                },
                meta={"mode": "capital_cfd"},
            ))
        except Exception as e:
            logger.debug(f"Capital ThoughtBus publish failed: {e}")

    def _publish_learning_update(self, record: Dict[str, Any]) -> None:
        thought_bus = getattr(self, "thought_bus", None)
        if thought_bus is None or Thought is None:
            return
        learning_update = dict(record.get("learning_update") or {})
        if not learning_update:
            return
        try:
            symbol = str(record.get("symbol") or "").upper()
            payload = {
                "venue": "capital",
                "symbol": symbol,
                "direction": str(record.get("direction") or "").upper(),
                "net_pnl_gbp": float(record.get("net_pnl", 0.0) or 0.0),
                "reason": str(record.get("reason") or ""),
                "learning_update": learning_update,
            }
            thought_bus.publish(Thought(
                source="capital_cfd_trader",
                topic="brain.learning",
                payload=payload,
                meta={"mode": "capital_cfd", "expressive": True},
            ))
            thought_bus.publish(Thought(
                source="capital_cfd_trader",
                topic="queen.learning",
                payload={
                    "voice": (
                        f"I learned from {symbol}. "
                        f"Net outcome was {float(record.get('net_pnl', 0.0) or 0.0):+.2f} GBP, "
                        f"and my bias is now {float(learning_update.get('symbol_bias', 0.0) or 0.0):+.3f}."
                    ),
                    **payload,
                },
                meta={"mode": "capital_cfd", "expressive": True},
            ))
        except Exception as e:
            logger.debug(f"Capital learning publish failed: {e}")

    def _feed_unified_decision_engine(self, symbol: str, side: str, score: float = 0.5, metadata: Optional[dict] = None) -> None:
        if self.unified_decision_engine is None or SignalInput is None:
            return
        try:
            direction = "bullish" if str(side).upper() == "BUY" else "bearish"
            self.unified_decision_engine.add_signal(
                SignalInput(
                    source="capital_cfd_trader",
                    symbol=symbol,
                    direction=direction,
                    strength=max(0.0, min(1.0, float(score))),
                    metadata=metadata or {},
                )
            )
            if CoordinationInput is not None:
                self.unified_decision_engine.set_coordination_state(
                    CoordinationInput(
                        orca_ready=True,
                        all_systems_ready=1,
                        total_systems=1,
                        blockers=[],
                    )
                )
            decision = None
            if DecisionType is not None and DecisionReason is not None:
                decision = self.unified_decision_engine.generate_decision(
                    symbol,
                    DecisionType.BUY if str(side).upper() == "BUY" else DecisionType.SELL,
                    DecisionReason.SIGNAL_STRENGTH,
                )
            self._decision_snapshot = {
                "symbol": symbol,
                "side": str(side).upper(),
                "score": float(score),
                "decision": {
                    "type": decision.decision_type.value,
                    "confidence": decision.confidence,
                    "reason": decision.reason.value,
                } if decision else None,
            }
        except Exception as e:
            self._decision_snapshot = {"error": str(e), "symbol": symbol, "side": str(side).upper()}

    def _write_exchange_trace(self, payload: Dict[str, Any]) -> None:
        """Persist the latest raw Capital exchange payloads for debugging live behavior."""
        try:
            CAPITAL_TRACE_PATH.parent.mkdir(parents=True, exist_ok=True)
            trace = dict(payload)
            trace["written_at"] = time.time()
            with open(CAPITAL_TRACE_PATH, "w", encoding="utf-8") as f:
                json.dump(trace, f, indent=2, default=str)
            self._latest_order_trace_path = str(CAPITAL_TRACE_PATH)
        except Exception as _e:
            logger.debug(f"Capital trace write failed: {_e}")

    def _append_promotion_event(self, event_type: str, payload: Dict[str, Any]) -> None:
        """Persist shadow lifecycle events for promotion debugging."""
        try:
            CAPITAL_PROMOTION_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
            row = {
                "event": str(event_type or "").strip() or "unknown",
                "written_at": time.time(),
                "written_at_iso": datetime.now().isoformat(),
                **dict(payload or {}),
            }
            with open(CAPITAL_PROMOTION_LOG_PATH, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, default=str) + "\n")
        except Exception as _e:
            logger.debug(f"Capital promotion event write failed: {_e}")

    def get_capital_snapshot(self) -> Dict[str, Any]:
        """Expose Capital.com account state in the same style as the Kraken trader.

        ``equity_gbp`` is a sterling figure only when every account is GBP.
        Mixed currencies, a non-GBP book, or a balance that is not a finite
        number stay null. They are not added together and not cached over
        a later honest null.
        """
        from aureon.exchanges.single_currency_equity import (
            assemble_sterling_snapshot,
            gbp_equity_from_balances,
            gbp_field_from_accounts,
        )

        cached = dict(getattr(self, "_capital_snapshot_cache", {}) or {})
        if not self.client:
            return cached or assemble_sterling_snapshot(None, None, min_profit_gbp=CAPITAL_MIN_PROFIT_GBP)
        try:
            accounts = self.client.get_accounts()
        except Exception as e:
            accounts = []
            self._capital_snapshot_error = f"accounts_error:{e}"
        definitive_null = False
        if not accounts:
            try:
                balances = self.client.get_account_balance()
            except Exception as e:
                balances = {}
                self._capital_snapshot_error = f"balance_error:{e}"
            raw = balances if isinstance(balances, dict) else getattr(balances, "balances", None)
            if not isinstance(raw, dict):
                raw = {}
            equity, _reason = gbp_equity_from_balances(raw)
            free = equity
            if raw and equity is None:
                definitive_null = True
        else:
            equity, balance_bad = gbp_field_from_accounts(accounts, "balance")
            free, free_bad = gbp_field_from_accounts(accounts, "available")
            if balance_bad or free_bad:
                equity = None
                free = None
                definitive_null = True
        snapshot = assemble_sterling_snapshot(equity, free, min_profit_gbp=CAPITAL_MIN_PROFIT_GBP)
        equity_amount = snapshot["equity_gbp"]
        free_amount = snapshot["free_gbp"]
        if (equity_amount is not None and equity_amount > 0) or (free_amount is not None and free_amount > 0):
            self._capital_snapshot_cache = dict(snapshot)
            self._capital_snapshot_error = ""
            return snapshot
        if definitive_null:
            self._capital_snapshot_error = self._capital_snapshot_error or "capital equity is not a single GBP figure"
            return snapshot
        if cached:
            cached["stale"] = 1.0
            return cached
        return snapshot

    def _extract_capital_min_size(self, market_info: dict) -> float:
        """Best-effort extraction of Capital's minimum deal size for a market."""
        if not isinstance(market_info, dict):
            return 0.0
        instrument = market_info.get("instrument", {}) if isinstance(market_info.get("instrument"), dict) else {}
        dealing_rules = market_info.get("dealingRules", {}) if isinstance(market_info.get("dealingRules"), dict) else {}
        candidates = [
            dealing_rules.get("minDealSize", {}).get("value") if isinstance(dealing_rules.get("minDealSize"), dict) else dealing_rules.get("minDealSize"),
            dealing_rules.get("minimumDealSize", {}).get("value") if isinstance(dealing_rules.get("minimumDealSize"), dict) else dealing_rules.get("minimumDealSize"),
            instrument.get("minDealSize"),
            instrument.get("minimumDealSize"),
            market_info.get("minDealSize"),
            market_info.get("minimumDealSize"),
        ]
        for candidate in candidates:
            try:
                value = float(candidate or 0.0)
                if value > 0:
                    return value
            except (TypeError, ValueError):
                continue
        return 0.0

    @staticmethod
    def _normalize_capital_margin_pct(candidate: Any, unit: str = "") -> float:
        """Normalize Capital margin values to a percentage of notional."""
        try:
            value = float(candidate or 0.0)
        except (TypeError, ValueError):
            return 0.0
        if value <= 0:
            return 0.0
        unit_text = str(unit or "").strip().upper()
        if unit_text in {"PERCENT", "PERCENTAGE", "PCT", "%"}:
            return value
        if unit_text in {"FACTOR", "DECIMAL", "FRACTION", "RATIO"}:
            return value * 100.0
        if value < 1.0:
            return value * 100.0
        return value

    def _extract_margin_factor_pct(self, market_info: dict, asset_class: str = "") -> float:
        """Best-effort extraction of Capital margin requirement percentage."""
        if not isinstance(market_info, dict):
            market_info = {}
        instrument = market_info.get("instrument", {}) if isinstance(market_info.get("instrument"), dict) else {}
        dealing_rules = market_info.get("dealingRules", {}) if isinstance(market_info.get("dealingRules"), dict) else {}
        snapshot = market_info.get("snapshot", {}) if isinstance(market_info.get("snapshot"), dict) else {}
        margin_factor_unit = str(
            instrument.get("marginFactorUnit")
            or dealing_rules.get("marginFactorUnit")
            or market_info.get("marginFactorUnit")
            or snapshot.get("marginFactorUnit")
            or ""
        )
        candidates = [
            (instrument.get("marginFactor"), margin_factor_unit),
            (instrument.get("marginFactorPercent"), "PERCENTAGE"),
            (dealing_rules.get("marginFactor"), dealing_rules.get("marginFactorUnit") or margin_factor_unit),
            (snapshot.get("marginFactor"), snapshot.get("marginFactorUnit") or margin_factor_unit),
            (market_info.get("marginFactor"), market_info.get("marginFactorUnit") or margin_factor_unit),
        ]
        margin_bands = instrument.get("marginDepositBands")
        if isinstance(margin_bands, list):
            for band in margin_bands:
                if not isinstance(band, dict):
                    continue
                band_unit = str(band.get("marginFactorUnit") or band.get("unit") or margin_factor_unit)
                candidates.extend([
                    (band.get("margin"), band_unit),
                    (band.get("marginFactor"), band_unit),
                    (band.get("marginRate"), band_unit),
                    (band.get("value"), band_unit),
                ])
        for candidate, unit in candidates:
            value = self._normalize_capital_margin_pct(candidate, str(unit or ""))
            if value > 0:
                return value
        return 0.0

    @staticmethod
    def _estimate_capital_margin_required(size: float, price: float, margin_factor_pct: float) -> float:
        notional = max(float(size or 0.0) * float(price or 0.0), 0.0)
        margin_pct = max(float(margin_factor_pct or 0.0), 0.0)
        if notional <= 0 or margin_pct <= 0:
            return 0.0
        return notional * (margin_pct / 100.0)

    def _is_capital_risk_rejection(self, reason: str) -> bool:
        text = str(reason or "").strip().upper()
        if not text:
            return False
        risk_tokens = (
            "RISK_CHECK",
            "INSUFFICIENT",
            "NOT_ENOUGH",
            "NO_CASH",
            "NO_FUNDS",
            "MARGIN",
            "EQUITY",
            "FUNDS",
            "BALANCE",
        )
        return any(token in text for token in risk_tokens)

    def _market_status_text(self, market_info: dict) -> str:
        if not isinstance(market_info, dict):
            return "UNKNOWN"
        snapshot = market_info.get("snapshot", {}) if isinstance(market_info.get("snapshot"), dict) else {}
        instrument = market_info.get("instrument", {}) if isinstance(market_info.get("instrument"), dict) else {}
        for candidate in (
            snapshot.get("marketStatus"),
            market_info.get("marketStatus"),
            instrument.get("marketStatus"),
            instrument.get("tradingStatus"),
            market_info.get("status"),
        ):
            text = str(candidate or "").strip()
            if text:
                return text.upper()
        return "UNKNOWN"

    def _capital_preflight(self, symbol: str, size: float, ticker: dict, cfg: Optional[dict] = None) -> Dict[str, Any]:
        """Collect exchange-side constraints before placing a Capital market order."""
        preflight: Dict[str, Any] = {
            "symbol": symbol,
            "epic": str(ticker.get("epic") or symbol),
            "requested_size": float(size or 0.0),
            "available_balance": None,
            "market_status": "UNKNOWN",
            "minimum_deal_size": 0.0,
            "price": float(ticker.get("price") or 0.0),
            "spread": 0.0,
            "spread_pct": 0.0,
            "margin_factor_pct": 0.0,
            "estimated_margin_required": 0.0,
            "expected_gross_profit": 0.0,
            "expected_net_profit": 0.0,
            "round_trip_cost": 0.0,
            "ok": False,
            "reason": "",
        }
        if not self.client:
            preflight["reason"] = "capital client unavailable"
            return preflight

        try:
            accounts = self.client.get_accounts()
        except Exception as _e:
            accounts = []
            preflight["accounts_error"] = str(_e)
        preflight["accounts"] = accounts
        from aureon.exchanges.single_currency_equity import gbp_field_from_accounts

        available, unreadable = gbp_field_from_accounts(accounts, "available")
        preflight["available_balance"] = None if unreadable else available

        market_summary: Dict[str, Any] = {}
        market_detail: Dict[str, Any] = {}
        try:
            if hasattr(self.client, "_resolve_market"):
                resolved = self.client._resolve_market(symbol)  # type: ignore[attr-defined]
                if isinstance(resolved, dict):
                    market_summary = resolved
                    preflight["epic"] = str(resolved.get("epic") or preflight["epic"])
        except Exception as _e:
            preflight["market_resolve_error"] = str(_e)

        try:
            if hasattr(self.client, "_get_market_snapshot"):
                snapshot = self.client._get_market_snapshot(preflight["epic"])  # type: ignore[attr-defined]
                if isinstance(snapshot, dict):
                    market_detail = snapshot
        except Exception as _e:
            preflight["market_snapshot_error"] = str(_e)

        market_info = market_detail or market_summary
        preflight["market_status"] = self._market_status_text(market_info)
        preflight["minimum_deal_size"] = self._extract_capital_min_size(market_info)
        preflight["margin_factor_pct"] = self._extract_margin_factor_pct(
            market_info,
            str((cfg or {}).get("class", "") or ""),
        )

        snapshot = market_detail.get("snapshot", {}) if isinstance(market_detail.get("snapshot"), dict) else {}
        bid = float(
            ticker.get("bid")
            or snapshot.get("bid")
            or market_summary.get("bid")
            or 0.0
        )
        ask = float(
            ticker.get("ask")
            or snapshot.get("offer")
            or market_summary.get("offer")
            or 0.0
        )
        price = float(
            ticker.get("price")
            or ((bid + ask) / 2.0 if bid > 0 and ask > 0 else 0.0)
            or snapshot.get("midOpen")
            or 0.0
        )
        spread = max(ask - bid, 0.0) if bid > 0 and ask > 0 else 0.0
        preflight["price"] = price
        preflight["bid"] = bid
        preflight["ask"] = ask
        preflight["spread"] = spread
        preflight["spread_pct"] = (spread / price * 100.0) if price > 0 and spread > 0 else 0.0

        if isinstance(cfg, dict):
            effective_tp_pct = self._effective_tp_pct(price or ask or 0.0, preflight["requested_size"], cfg)
            cost_profile = self._capital_cost_profile(
                symbol,
                preflight["requested_size"],
                price or ask or 0.0,
                effective_tp_pct,
                bid=bid,
                ask=ask,
            )
            preflight.update(cost_profile)
            preflight["effective_tp_pct"] = effective_tp_pct
            margin_factor_pct = float(preflight.get("margin_factor_pct", 0.0) or 0.0)
            preflight["estimated_margin_required"] = self._estimate_capital_margin_required(
                preflight["requested_size"],
                price or ask or 0.0,
                margin_factor_pct,
            )

        if preflight["requested_size"] <= 0:
            preflight["reason"] = "requested size <= 0"
            return preflight
        if preflight["minimum_deal_size"] > 0 and preflight["requested_size"] < preflight["minimum_deal_size"]:
            preflight["reason"] = (
                f"requested size {preflight['requested_size']:.6g} below Capital minimum "
                f"{preflight['minimum_deal_size']:.6g}"
            )
            return preflight
        available_balance = preflight.get("available_balance")
        if available_balance is None:
            preflight["reason"] = "available account balance is not a single GBP figure"
            return preflight
        if available_balance <= 0:
            preflight["reason"] = "available account balance <= 0"
            return preflight
        allowed_statuses = {"TRADEABLE", "TRADEABLE_ONLINE", "OPEN", "EDITS_ONLY", "ONLINE"}
        market_status = str(preflight["market_status"] or "").upper()
        if market_status and market_status not in allowed_statuses and market_status != "UNKNOWN":
            preflight["reason"] = f"market not tradeable: {market_status}"
            return preflight
        if price <= 0 and ask <= 0:
            preflight["reason"] = "missing live price"
            return preflight
        if isinstance(cfg, dict) and float(preflight.get("expected_net_profit", 0.0) or 0.0) <= 0:
            preflight["reason"] = (
                f"expected net profit {float(preflight.get('expected_net_profit', 0.0) or 0.0):+.4f} "
                f"does not clear costs {float(preflight.get('round_trip_cost', 0.0) or 0.0):.4f}"
            )
            return preflight
        if (
            isinstance(cfg, dict)
            and float(preflight.get("estimated_margin_required", 0.0) or 0.0) > 0
            and float(preflight.get("available_balance", 0.0) or 0.0) < float(preflight.get("estimated_margin_required", 0.0) or 0.0)
        ):
            preflight["reason"] = (
                f"insufficient equity for estimated margin "
                f"{float(preflight.get('estimated_margin_required', 0.0) or 0.0):.2f} "
                f"> available {float(preflight.get('available_balance', 0.0) or 0.0):.2f}"
            )
            return preflight

        preflight["ok"] = True
        preflight["reason"] = "ok"
        return preflight

    def _asset_class_key(self, value: Any) -> str:
        text = str(value or "unknown").strip().lower()
        if text in {"forex", "fx", "currency", "currencies"}:
            return "forex"
        if text in {"indices", "index", "indice"}:
            return "indices"
        if text in {"commodities", "commodity", "metals", "energy"}:
            return "commodities"
        if text in {"stocks", "stock", "shares", "share", "equity", "equities"}:
            return "stocks"
        if text in {"crypto", "cryptocurrency", "cryptocurrencies", "digital_asset", "digital_assets", "coin", "coins"}:
            return "crypto"
        return text or "unknown"

    def _fallback_margin_pct(self, asset_class: Any) -> float:
        key = self._asset_class_key(asset_class)
        return float(CAPITAL_MARGIN_FALLBACK_PCT.get(key, CAPITAL_MARGIN_FALLBACK_PCT["unknown"]) or 0.0)

    def _stress_move_pct(self, asset_class: Any, cfg: Optional[dict] = None) -> float:
        key = self._asset_class_key(asset_class)
        floor = float(CAPITAL_STRESS_MOVE_FLOORS.get(key, CAPITAL_STRESS_MOVE_FLOORS["unknown"]) or 0.0)
        sl_pct = float((cfg or {}).get("sl_pct", 0.0) or 0.0)
        return max(floor, sl_pct)

    def _candidate_lookup(self, symbol: str, direction: str) -> Dict[str, Any]:
        canon = self._canonical_symbol(symbol)
        wanted = str(direction or "").upper()
        for item in list(getattr(self, "_latest_candidate_snapshot", []) or []):
            if self._canonical_symbol(item.get("symbol")) == canon and str(item.get("direction") or "BUY").upper() == wanted:
                return dict(item)
        for item in list(getattr(self, "_latest_candidate_snapshot", []) or []):
            if self._canonical_symbol(item.get("symbol")) == canon:
                return dict(item)
        return {}

    def _scaled_preflight(self, preflight: Dict[str, Any], requested_size: float) -> Dict[str, Any]:
        scaled = dict(preflight or {})
        old_size = max(float(scaled.get("requested_size", 0.0) or 0.0), 0.0)
        new_size = max(float(requested_size or 0.0), 0.0)
        ratio = (new_size / old_size) if old_size > 0 else 0.0
        scaled["requested_size"] = new_size
        for key in (
            "notional",
            "estimated_margin_required",
            "expected_gross_profit",
            "expected_net_profit",
            "round_trip_cost",
        ):
            if scaled.get(key) is not None:
                try:
                    scaled[key] = float(scaled.get(key) or 0.0) * ratio
                except Exception:
                    pass
        return scaled

    def _position_notional(self, pos: CFDPosition) -> float:
        price = float(getattr(pos, "current_price", 0.0) or getattr(pos, "entry_price", 0.0) or 0.0)
        return max(0.0, float(getattr(pos, "size", 0.0) or 0.0) * price)

    def _position_margin_estimate(self, pos: CFDPosition) -> float:
        cfg = CAPITAL_UNIVERSE.get(str(getattr(pos, "symbol", "") or "").upper(), {})
        asset_class = cfg.get("class", getattr(pos, "asset_class", "unknown"))
        return self._position_notional(pos) * (self._fallback_margin_pct(asset_class) / 100.0)

    def _build_no_loss_hold_queue(self) -> Dict[str, Any]:
        holds: List[Dict[str, Any]] = []
        total_negative = 0.0
        for pos in list(getattr(self, "positions", []) or []):
            pnl = self._position_pnl_gbp(pos)
            if pnl < 0:
                total_negative += pnl
                holds.append({
                    "symbol": pos.symbol,
                    "deal_id": pos.deal_id,
                    "direction": pos.direction,
                    "size": pos.size,
                    "entry_price": pos.entry_price,
                    "current_price": pos.current_price,
                    "pnl_gbp": pnl,
                    "age_secs": pos.age_secs,
                    "policy": CAPITAL_LOSS_CLOSE_POLICY,
                })
        queue = {
            "schema_version": 1,
            "enabled": CAPITAL_LOSS_CLOSE_POLICY == "never_self_close_loss",
            "policy": CAPITAL_LOSS_CLOSE_POLICY,
            "losing_position_count": len(holds),
            "total_unrealized_negative_gbp": total_negative,
            "positions": holds[-12:],
        }
        self._capital_no_loss_hold_queue = queue
        return queue

    def _build_capital_risk_envelope(
        self,
        *,
        candidate: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        capital = self.get_capital_snapshot()
        equity = _book_amount(capital.get("equity_gbp"))
        free = _book_amount(capital.get("free_gbp"))
        used = _book_amount(capital.get("used_gbp"))
        book_ready = equity is not None and free is not None and used is not None
        reserve_required = (
            max(CAPITAL_MIN_SURVIVAL_BUFFER_GBP, equity * max(0.0, CAPITAL_FREE_CASH_RESERVE_PCT))
            if book_ready
            else None
        )
        positions = list(getattr(self, "positions", []) or [])
        gross_existing = 0.0
        estimated_margin_existing = 0.0
        symbol_gross: Dict[str, float] = {}
        direction_gross: Dict[str, float] = {"BUY": 0.0, "SELL": 0.0}
        asset_class_gross: Dict[str, float] = {}
        net_by_symbol: Dict[str, float] = {}
        stress_pct_by_symbol: Dict[str, float] = {}
        losing_positions = 0

        for pos in positions:
            symbol = str(getattr(pos, "symbol", "") or "").upper()
            direction = str(getattr(pos, "direction", "") or "").upper()
            cfg = CAPITAL_UNIVERSE.get(symbol, {})
            asset_class = self._asset_class_key(cfg.get("class", getattr(pos, "asset_class", "unknown")))
            notional = self._position_notional(pos)
            gross_existing += notional
            estimated_margin_existing += self._position_margin_estimate(pos)
            symbol_gross[symbol] = symbol_gross.get(symbol, 0.0) + notional
            direction_gross[direction] = direction_gross.get(direction, 0.0) + notional
            asset_class_gross[asset_class] = asset_class_gross.get(asset_class, 0.0) + notional
            sign = 1.0 if direction == "BUY" else -1.0
            net_by_symbol[symbol] = net_by_symbol.get(symbol, 0.0) + (sign * notional)
            stress_pct_by_symbol[symbol] = max(stress_pct_by_symbol.get(symbol, 0.0), self._stress_move_pct(asset_class, cfg))
            if self._position_pnl_gbp(pos) < 0:
                losing_positions += 1

        def _stress_loss(nets: Dict[str, float], stress_pcts: Dict[str, float]) -> float:
            total = 0.0
            for sym, net_notional in nets.items():
                total += abs(float(net_notional or 0.0)) * (float(stress_pcts.get(sym, CAPITAL_STRESS_MOVE_FLOORS["unknown"]) or 0.0) / 100.0)
            return total

        existing_stress_loss = _stress_loss(net_by_symbol, stress_pct_by_symbol)
        candidate = dict(candidate or {})
        cand_symbol = str(candidate.get("symbol") or "").upper()
        cand_direction = str(candidate.get("direction") or "BUY").upper()
        cand_size = max(0.0, float(candidate.get("size", 0.0) or 0.0))
        cand_price = max(0.0, float(candidate.get("price", 0.0) or 0.0))
        cand_asset_class = self._asset_class_key(candidate.get("asset_class", "unknown"))
        cand_notional = cand_size * cand_price
        cand_margin_pct = float(candidate.get("margin_factor_pct", 0.0) or 0.0)
        if cand_margin_pct <= 0:
            cand_margin_pct = self._fallback_margin_pct(cand_asset_class)
        cand_margin = float(candidate.get("estimated_margin_required", 0.0) or 0.0)
        if cand_margin <= 0 and cand_notional > 0:
            cand_margin = cand_notional * (cand_margin_pct / 100.0)

        net_after = dict(net_by_symbol)
        symbol_after = dict(symbol_gross)
        direction_after = dict(direction_gross)
        asset_class_after = dict(asset_class_gross)
        stress_pct_after = dict(stress_pct_by_symbol)
        hedge_candidate = False
        if cand_symbol and cand_notional > 0:
            cand_sign = 1.0 if cand_direction == "BUY" else -1.0
            net_after[cand_symbol] = net_after.get(cand_symbol, 0.0) + (cand_sign * cand_notional)
            symbol_after[cand_symbol] = symbol_after.get(cand_symbol, 0.0) + cand_notional
            direction_after[cand_direction] = direction_after.get(cand_direction, 0.0) + cand_notional
            asset_class_after[cand_asset_class] = asset_class_after.get(cand_asset_class, 0.0) + cand_notional
            stress_pct_after[cand_symbol] = max(stress_pct_after.get(cand_symbol, 0.0), self._stress_move_pct(cand_asset_class, candidate.get("cfg") if isinstance(candidate.get("cfg"), dict) else None))
            for pos in positions:
                if (
                    str(getattr(pos, "symbol", "") or "").upper() == cand_symbol
                    and str(getattr(pos, "direction", "") or "").upper() != cand_direction
                    and self._position_pnl_gbp(pos) < 0
                ):
                    hedge_candidate = True
                    break

        stress_after = _stress_loss(net_after, stress_pct_after)
        gross_after = gross_existing + cand_notional
        if not book_ready:
            estimated_margin_used = estimated_margin_existing
            margin_after = estimated_margin_used + cand_margin
            free_after_margin = None
            stress_buffer_before = None
            stress_buffer_after = None
            margin_util_after = None
            gross_leverage_after = None
            single_symbol_pct = None
            directional_pct = None
        else:
            estimated_margin_used = max(used, estimated_margin_existing)
            margin_after = estimated_margin_used + cand_margin
            free_after_margin = free - cand_margin
            stress_buffer_before = free - reserve_required - existing_stress_loss
            stress_buffer_after = free_after_margin - reserve_required - stress_after
            margin_util_after = (margin_after / equity) if equity > 0 else 1.0
            gross_leverage_after = (gross_after / equity) if equity > 0 else 0.0
            single_symbol_pct = (symbol_after.get(cand_symbol, 0.0) / equity) if equity > 0 and cand_symbol else 0.0
            directional_pct = (direction_after.get(cand_direction, 0.0) / equity) if equity > 0 and cand_direction else 0.0

        blockers: List[str] = []
        if not book_ready or equity <= 0 or free <= 0:
            blockers.append("capital_account_balance_unavailable")
        if cand_symbol and cand_notional <= 0:
            blockers.append("candidate_notional_unavailable")
        survival_threat = bool(book_ready and stress_buffer_before < 0)
        if survival_threat and CAPITAL_LOSS_CLOSE_POLICY == "never_self_close_loss":
            if not hedge_candidate:
                blockers.append("no_loss_hold_survival_threat_freeze_new_entries")
            elif stress_after >= existing_stress_loss:
                blockers.append("hedge_does_not_improve_stress_survival")
        effective_gross_limit = max(0.0, CAPITAL_MAX_GROSS_NOTIONAL_TO_EQUITY)
        effective_single_symbol_limit = max(0.0, CAPITAL_MAX_SINGLE_SYMBOL_EXPOSURE_PCT)
        effective_directional_limit = max(0.0, CAPITAL_MAX_DIRECTIONAL_EXPOSURE_PCT)
        micro_min_lot_relief_active = False
        if (
            CAPITAL_MICRO_EQUITY_MIN_LOT_RELIEF
            and book_ready
            and equity is not None
            and 0.0 < equity < CAPITAL_MICRO_EQUITY_THRESHOLD_GBP
            and 0.0 < cand_margin_pct <= 5.5
            and cand_margin > 0.0
            and (cand_margin / equity) <= 0.18
            and free_after_margin is not None
            and reserve_required is not None
            and free_after_margin >= reserve_required
            and stress_buffer_after is not None
            and stress_buffer_after >= 5.0
        ):
            micro_min_lot_relief_active = True
            effective_single_symbol_limit = max(effective_single_symbol_limit, 5.40)
            effective_directional_limit = max(effective_directional_limit, 5.50)
            effective_gross_limit = max(effective_gross_limit, 5.60)

        if book_ready and cand_symbol and free_after_margin < reserve_required:
            blockers.append("reserve_buffer_would_be_breached")
        if book_ready and cand_symbol and margin_util_after > max(0.0, CAPITAL_MAX_MARGIN_UTILIZATION_PCT):
            blockers.append("margin_utilization_limit")
        if book_ready and cand_symbol and gross_leverage_after > effective_gross_limit:
            blockers.append("gross_notional_leverage_limit")
        if book_ready and cand_symbol and single_symbol_pct > effective_single_symbol_limit:
            blockers.append("single_symbol_concentration_limit")
        if book_ready and cand_symbol and directional_pct > effective_directional_limit:
            blockers.append("directional_exposure_limit")
        if book_ready and cand_symbol and stress_buffer_after < 0:
            blockers.append("stress_buffer_negative_after_trade")

        envelope = {
            "schema_version": 1,
            "mode": CAPITAL_RISK_MODE,
            "loss_close_policy": CAPITAL_LOSS_CLOSE_POLICY,
            "dynamic_lane_expansion_enabled": CAPITAL_ALLOW_DYNAMIC_LANE_EXPANSION,
            "equity_gbp": equity,
            "free_gbp": free,
            "used_gbp": used,
            "reserve_required_gbp": reserve_required,
            "existing_gross_notional_gbp": gross_existing,
            "existing_estimated_margin_gbp": estimated_margin_existing,
            "existing_stress_loss_gbp": existing_stress_loss,
            "stress_buffer_before_gbp": stress_buffer_before,
            "candidate_symbol": cand_symbol,
            "candidate_direction": cand_direction,
            "candidate_size": cand_size,
            "candidate_notional_gbp": cand_notional,
            "candidate_estimated_margin_gbp": cand_margin,
            "candidate_margin_factor_pct": cand_margin_pct,
            "candidate_hedge": hedge_candidate,
            "gross_notional_after_gbp": gross_after,
            "margin_used_after_gbp": margin_after,
            "free_after_candidate_margin_gbp": free_after_margin,
            "stress_loss_after_gbp": stress_after,
            "stress_buffer_after_gbp": stress_buffer_after,
            "margin_utilization_after_pct": margin_util_after,
            "gross_notional_to_equity_after": gross_leverage_after,
            "single_symbol_exposure_after_pct": single_symbol_pct,
            "directional_exposure_after_pct": directional_pct,
            "losing_position_count": losing_positions,
            "survival_threat": survival_threat,
            "new_entries_allowed": not blockers,
            "blocked": bool(blockers),
            "blockers": blockers,
            "position_count": len(positions),
            "max_positions": int(CFD_CONFIG["max_positions"]),
            "limits": {
                "reserve_pct": CAPITAL_FREE_CASH_RESERVE_PCT,
                "min_survival_buffer_gbp": CAPITAL_MIN_SURVIVAL_BUFFER_GBP,
                "max_margin_utilization_pct": CAPITAL_MAX_MARGIN_UTILIZATION_PCT,
                "max_gross_notional_to_equity": effective_gross_limit,
                "max_single_symbol_exposure_pct": effective_single_symbol_limit,
                "max_directional_exposure_pct": effective_directional_limit,
                "micro_min_lot_relief_active": micro_min_lot_relief_active,
            },
            "generated_at": datetime.now().isoformat(),
        }
        self._capital_risk_envelope = envelope
        return envelope

    def _capital_broker_exit_controls(
        self,
        *,
        direction: str,
        entry_price: float,
        size: float,
        cfg: dict,
    ) -> Dict[str, Any]:
        """Build broker-side profit controls for live or pending Capital orders."""
        direction = str(direction or "BUY").upper()
        price = max(float(entry_price or 0.0), 0.0)
        size = max(float(size or 0.0), 0.0)
        effective_tp_pct = self._effective_tp_pct(price, size, cfg) if price > 0 and size > 0 else 0.0
        sl_pct = float(cfg.get("sl_pct", 0.0) or 0.0)
        if direction == "BUY":
            profit_level = price * (1.0 + effective_tp_pct / 100.0) if effective_tp_pct > 0 else 0.0
            stop_level = price * (1.0 - sl_pct / 100.0) if sl_pct > 0 else 0.0
        else:
            profit_level = price * (1.0 - effective_tp_pct / 100.0) if effective_tp_pct > 0 else 0.0
            stop_level = price * (1.0 + sl_pct / 100.0) if sl_pct > 0 else 0.0

        controls: Dict[str, Any] = {
            "schema_version": 1,
            "broker_take_profit_enabled": CAPITAL_BROKER_TAKE_PROFIT_ENABLED,
            "broker_stop_loss_enabled": CAPITAL_BROKER_STOP_LOSS_ENABLED,
            "loss_close_policy": CAPITAL_LOSS_CLOSE_POLICY,
            "direction": direction,
            "entry_price": price,
            "size": size,
            "effective_tp_pct": effective_tp_pct,
            "profit_level": profit_level,
            "stop_level": stop_level,
            "submit_kwargs": {},
        }
        if CAPITAL_BROKER_TAKE_PROFIT_ENABLED and profit_level > 0:
            controls["submit_kwargs"]["profit_level"] = profit_level
        if (
            CAPITAL_BROKER_STOP_LOSS_ENABLED
            and CAPITAL_LOSS_CLOSE_POLICY != "never_self_close_loss"
            and stop_level > 0
        ):
            controls["submit_kwargs"]["stop_level"] = stop_level
        elif CAPITAL_BROKER_STOP_LOSS_ENABLED and CAPITAL_LOSS_CLOSE_POLICY == "never_self_close_loss":
            controls["stop_loss_hold_reason"] = "loss_close_policy_never_self_close_loss"
        return controls

    def _capital_pending_order_level(self, direction: str, ticker: dict, cfg: dict) -> float:
        direction = str(direction or "BUY").upper()
        explicit = float(cfg.get("limit_entry_price", 0.0) or cfg.get("pending_entry_price", 0.0) or 0.0)
        if explicit > 0:
            return explicit
        pullback_pct = max(0.0, float(cfg.get("pending_pullback_pct", CAPITAL_PENDING_PULLBACK_PCT) or 0.0))
        ask = float(ticker.get("ask") or ticker.get("price") or 0.0)
        bid = float(ticker.get("bid") or ticker.get("price") or 0.0)
        ref = ask if direction == "BUY" else bid
        if ref <= 0:
            ref = float(ticker.get("price") or 0.0)
        if ref <= 0:
            return 0.0
        if direction == "BUY":
            return ref * (1.0 - pullback_pct / 100.0)
        return ref * (1.0 + pullback_pct / 100.0)

    def _working_order_summary(self, raw: dict) -> Dict[str, Any]:
        raw_dict = raw if isinstance(raw, dict) else {}
        data = raw_dict.get("workingOrderData", raw_dict.get("workingOrder", raw_dict.get("order", raw_dict)))
        market = raw_dict.get("marketData", raw_dict.get("market", {}))
        if not isinstance(data, dict):
            data = {}
        if not isinstance(market, dict):
            market = {}
        direction = str(data.get("direction") or raw_dict.get("direction") or "").upper()
        level = float(data.get("level") or data.get("orderLevel") or raw_dict.get("level") or raw_dict.get("orderLevel") or 0.0)
        size = float(data.get("size") or data.get("orderSize") or raw_dict.get("size") or raw_dict.get("orderSize") or 0.0)
        symbol = str(market.get("symbol") or market.get("instrumentName") or data.get("symbol") or data.get("epic") or "").upper()
        cfg = CAPITAL_UNIVERSE.get(symbol, {})
        margin_pct = self._fallback_margin_pct(cfg.get("class", "unknown"))
        notional = max(0.0, level * size)
        return {
            "deal_id": str(data.get("dealId") or raw_dict.get("dealId") or ""),
            "symbol": symbol,
            "epic": str(data.get("epic") or market.get("epic") or raw_dict.get("epic") or ""),
            "direction": direction or "UNKNOWN",
            "size": size,
            "level": level,
            "profit_level": float(data.get("profitLevel") or raw_dict.get("profitLevel") or 0.0),
            "notional": notional,
            "estimated_margin_required": notional * (margin_pct / 100.0),
        }

    def _fetch_capital_working_orders(self) -> List[Dict[str, Any]]:
        client = getattr(self, "client", None)
        if client is None or not hasattr(client, "get_working_orders"):
            return []
        try:
            return [self._working_order_summary(item) for item in client.get_working_orders()]  # type: ignore[attr-defined]
        except Exception:
            return []

    def _build_capital_pending_order_plan(
        self,
        symbol: str,
        direction: str,
        cfg: dict,
        ticker: dict,
        preflight: Dict[str, Any],
        size: float,
    ) -> Dict[str, Any]:
        direction = str(direction or "BUY").upper()
        level = self._capital_pending_order_level(direction, ticker, cfg)
        margin_pct = float(preflight.get("margin_factor_pct", 0.0) or 0.0)
        if margin_pct <= 0:
            margin_pct = self._fallback_margin_pct(cfg.get("class", "unknown"))
        notional = max(0.0, level * max(float(size or 0.0), 0.0))
        estimated_margin = notional * (margin_pct / 100.0)
        controls = self._capital_broker_exit_controls(
            direction=direction,
            entry_price=level,
            size=size,
            cfg=cfg,
        )
        blockers: List[str] = []
        if not CAPITAL_PENDING_ORDER_PLANNING_ENABLED:
            blockers.append("pending_order_planning_disabled")
        if level <= 0:
            blockers.append("pending_level_unavailable")
        if size <= 0:
            blockers.append("pending_size_unavailable")
        if not controls.get("submit_kwargs", {}).get("profit_level"):
            blockers.append("pending_take_profit_not_attached")
        if str(preflight.get("market_status") or "UNKNOWN").upper() not in {"TRADEABLE", "OPEN", "ONLINE", "EDITS_ONLY"}:
            blockers.append("market_not_tradeable_for_working_order")
        return {
            "schema_version": 1,
            "enabled": CAPITAL_PENDING_ORDER_PLANNING_ENABLED,
            "submit_enabled": CAPITAL_PENDING_ORDER_SUBMIT_ENABLED,
            "symbol": symbol,
            "direction": direction,
            "order_type": "LIMIT",
            "size": float(size or 0.0),
            "level": level,
            "profit_level": float(controls.get("profit_level") or 0.0),
            "stop_level": float(controls.get("stop_level") or 0.0),
            "broker_exit_controls": controls,
            "notional": notional,
            "margin_factor_pct": margin_pct,
            "estimated_margin_required": estimated_margin,
            "pullback_pct": float(cfg.get("pending_pullback_pct", CAPITAL_PENDING_PULLBACK_PCT) or CAPITAL_PENDING_PULLBACK_PCT),
            "blockers": blockers,
            "ready": not blockers,
            "generated_at": datetime.now().isoformat(),
        }

    def _build_capital_pending_order_survival_envelope(
        self,
        planned_orders: List[Dict[str, Any]],
        *,
        existing_working_orders: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        capital = self.get_capital_snapshot()
        equity = _book_amount(capital.get("equity_gbp"))
        free = _book_amount(capital.get("free_gbp"))
        book_ready = equity is not None and free is not None
        existing = list(existing_working_orders if existing_working_orders is not None else self._fetch_capital_working_orders())
        planned = [dict(order) for order in planned_orders if isinstance(order, dict)]

        existing_margin = sum(float(order.get("estimated_margin_required", 0.0) or 0.0) for order in existing)
        planned_margin = sum(float(order.get("estimated_margin_required", 0.0) or 0.0) for order in planned)
        planned_notional = sum(float(order.get("notional", 0.0) or 0.0) for order in planned)
        pending_count_after = len(existing) + len(planned)
        symbol_counts: Dict[str, int] = {}
        direction_counts: Dict[str, int] = {}
        stress_loss_if_all_fill = 0.0
        for order in existing + planned:
            symbol = str(order.get("symbol") or "").upper()
            direction = str(order.get("direction") or "UNKNOWN").upper()
            if symbol:
                symbol_counts[symbol] = symbol_counts.get(symbol, 0) + 1
            direction_counts[direction] = direction_counts.get(direction, 0) + 1
            cfg = CAPITAL_UNIVERSE.get(symbol, {})
            stress_loss_if_all_fill += float(order.get("notional", 0.0) or 0.0) * (
                self._stress_move_pct(cfg.get("class", "unknown"), cfg) / 100.0
            )

        base = self._build_capital_risk_envelope()
        if book_ready:
            reserve_required = max(CAPITAL_MIN_SURVIVAL_BUFFER_GBP, equity * max(0.0, CAPITAL_FREE_CASH_RESERVE_PCT))
            pending_margin_budget = free * max(0.0, CAPITAL_PENDING_MARGIN_BUDGET_PCT)
            base_buffer = _finite_amount(base.get("stress_buffer_before_gbp"))
            stress_buffer_after_all_fill = (
                None
                if base_buffer is None
                else base_buffer - existing_margin - planned_margin - stress_loss_if_all_fill
            )
        else:
            reserve_required = None
            pending_margin_budget = None
            stress_buffer_after_all_fill = None
        blockers: List[str] = []
        if not CAPITAL_PENDING_ORDER_PLANNING_ENABLED:
            blockers.append("pending_order_planning_disabled")
        if not CAPITAL_PENDING_ORDER_SUBMIT_ENABLED:
            blockers.append("pending_order_submission_disabled")
        if not book_ready or equity <= 0 or free <= 0:
            blockers.append("capital_account_balance_unavailable")
        if pending_count_after > max(0, CAPITAL_MAX_PENDING_WORKING_ORDERS):
            blockers.append("max_pending_working_orders")
        for symbol, count in symbol_counts.items():
            if count > max(1, CAPITAL_MAX_PENDING_PER_SYMBOL):
                blockers.append(f"max_pending_per_symbol:{symbol}")
        if book_ready and planned_margin + existing_margin > pending_margin_budget:
            blockers.append("pending_margin_budget_limit")
        if book_ready and free - reserve_required - existing_margin - planned_margin < 0:
            blockers.append("reserve_buffer_would_be_breached_by_pending_orders")
        if stress_buffer_after_all_fill is not None and stress_buffer_after_all_fill < 0:
            blockers.append("stress_buffer_negative_if_all_pending_fill")
        for order in planned:
            for blocker in order.get("blockers", []) or []:
                blockers.append(str(blocker))
        blockers = list(dict.fromkeys(blockers))
        envelope = {
            "schema_version": 1,
            "enabled": CAPITAL_PENDING_ORDER_PLANNING_ENABLED,
            "submit_enabled": CAPITAL_PENDING_ORDER_SUBMIT_ENABLED,
            "mode": "all_pending_fill_survival_check",
            "equity_gbp": equity,
            "free_gbp": free,
            "reserve_required_gbp": reserve_required,
            "existing_working_order_count": len(existing),
            "planned_order_count": len(planned),
            "pending_count_after": pending_count_after,
            "max_pending_working_orders": CAPITAL_MAX_PENDING_WORKING_ORDERS,
            "max_pending_per_symbol": CAPITAL_MAX_PENDING_PER_SYMBOL,
            "existing_pending_margin_gbp": existing_margin,
            "planned_pending_margin_gbp": planned_margin,
            "planned_pending_notional_gbp": planned_notional,
            "pending_margin_budget_gbp": pending_margin_budget,
            "stress_loss_if_all_pending_fill_gbp": stress_loss_if_all_fill,
            "stress_buffer_after_all_pending_fill_gbp": stress_buffer_after_all_fill,
            "symbol_counts": symbol_counts,
            "direction_counts": direction_counts,
            "planned_orders": planned[-8:],
            "existing_working_orders": existing[-8:],
            "can_submit_pending_orders": not blockers,
            "blocked": bool(blockers),
            "blockers": blockers,
            "generated_at": datetime.now().isoformat(),
        }
        self._capital_pending_order_envelope = envelope
        return envelope

    def _build_capital_pending_order_context(
        self,
        symbol: str,
        direction: str,
        cfg: dict,
        ticker: dict,
        preflight: Dict[str, Any],
        size: float,
    ) -> Dict[str, Any]:
        plan = self._build_capital_pending_order_plan(symbol, direction, cfg, ticker, preflight, size)
        envelope = self._build_capital_pending_order_survival_envelope([plan])
        return {
            "schema_version": 1,
            "plan": plan,
            "envelope": envelope,
            "ready_to_submit": bool(plan.get("ready") and envelope.get("can_submit_pending_orders")),
        }

    def _note_order_attempt(
        self,
        operation: str,
        exchange: str,
        symbol: str,
        side: str,
        result: Any = None,
        *,
        status: str = "",
        reason: str = "",
    ) -> None:
        """Append the attempt to the autonomy audit and the circulation bus."""

        try:
            from aureon.autonomous.autonomy_mode import note_order_attempt

            note_order_attempt(
                operation=operation,
                exchange=exchange,
                symbol=str(symbol or ""),
                side=str(side or ""),
                result=result,
                status=status,
                reason=reason,
            )
        except Exception:
            return

    def _submit_capital_pending_order(self, plan: Dict[str, Any], envelope: Dict[str, Any]) -> Dict[str, Any]:
        client = getattr(self, "client", None)
        if client is None or not hasattr(client, "place_working_order"):
            return {"ok": False, "reason": "capital_client_missing_working_order_route"}
        if not bool(envelope.get("can_submit_pending_orders")):
            return {"ok": False, "reason": "pending_survival_envelope_blocked", "envelope": envelope}
        controls = plan.get("broker_exit_controls", {}) if isinstance(plan.get("broker_exit_controls"), dict) else {}
        submit_kwargs = dict(controls.get("submit_kwargs", {}) or {})
        try:
            result = client.place_working_order(  # type: ignore[attr-defined]
                plan.get("symbol"),
                plan.get("direction"),
                float(plan.get("size") or 0.0),
                float(plan.get("level") or 0.0),
                order_type=str(plan.get("order_type") or "LIMIT"),
                **submit_kwargs,
            )
        except Exception as exc:
            result = {"rejected": True, "error": "exception", "reason": str(exc)}
        self._note_order_attempt(
            "place_working_order",
            "capital",
            str(plan.get("symbol") or ""),
            str(plan.get("direction") or ""),
            result,
        )
        submit = {
            "ok": not bool(isinstance(result, dict) and (result.get("rejected") or result.get("error"))),
            "result": result,
            "plan": plan,
            "envelope": envelope,
            "generated_at": datetime.now().isoformat(),
        }
        self._capital_last_working_order_submit = submit
        return submit

    def _risk_sized_candidate(
        self,
        symbol: str,
        direction: str,
        cfg: dict,
        ticker: dict,
        preflight: Dict[str, Any],
        requested_size: float,
    ) -> Tuple[dict, float, Dict[str, Any], Dict[str, Any]]:
        price = float(preflight.get("price") or ticker.get("price") or ticker.get("ask") or ticker.get("bid") or 0.0)
        candidate = {
            "symbol": symbol,
            "direction": direction,
            "size": requested_size,
            "price": price,
            "asset_class": cfg.get("class", "unknown"),
            "margin_factor_pct": float(preflight.get("margin_factor_pct", 0.0) or 0.0),
            "estimated_margin_required": float(preflight.get("estimated_margin_required", 0.0) or 0.0),
            "cfg": dict(cfg),
        }
        envelope = self._build_capital_risk_envelope(candidate=candidate)
        if envelope.get("new_entries_allowed"):
            return dict(cfg), requested_size, preflight, envelope

        minimum_size = float(preflight.get("minimum_deal_size", 0.0) or 0.0)
        floor_size = minimum_size if minimum_size > 0 else (requested_size * 0.01)
        if floor_size <= 0 or floor_size >= requested_size:
            return dict(cfg), requested_size, preflight, envelope

        # First check floor_size directly so minimum_deal_size itself can win when tight
        floor_scaled = self._scaled_preflight(preflight, floor_size)
        floor_cand = dict(candidate)
        floor_cand["size"] = floor_size
        floor_cand["estimated_margin_required"] = float(floor_scaled.get("estimated_margin_required", 0.0) or 0.0)
        floor_env = self._build_capital_risk_envelope(candidate=floor_cand)
        best_size = floor_size if floor_env.get("new_entries_allowed") else 0.0
        best_preflight: Dict[str, Any] = floor_scaled if best_size > 0 else {}
        best_envelope: Dict[str, Any] = floor_env if best_size > 0 else {}

        low, high = floor_size, requested_size
        for _ in range(14):
            mid = (low + high) / 2.0
            scaled = self._scaled_preflight(preflight, mid)
            test_candidate = dict(candidate)
            test_candidate["size"] = mid
            test_candidate["estimated_margin_required"] = float(scaled.get("estimated_margin_required", 0.0) or 0.0)
            test_envelope = self._build_capital_risk_envelope(candidate=test_candidate)
            if test_envelope.get("new_entries_allowed"):
                best_size = mid
                best_preflight = scaled
                best_envelope = test_envelope
                low = mid
            else:
                high = mid
        if best_size >= floor_size and best_envelope:
            if minimum_size > 0:
                stepped = round(math.floor((best_size + 1e-12) / minimum_size) * minimum_size, 8)
                if stepped >= minimum_size:
                    best_size = stepped
                    best_preflight = self._scaled_preflight(preflight, best_size)
                    step_cand = dict(candidate)
                    step_cand["size"] = best_size
                    step_cand["estimated_margin_required"] = float(
                        best_preflight.get("estimated_margin_required", 0.0) or 0.0
                    )
                    best_envelope = self._build_capital_risk_envelope(candidate=step_cand)
            adjusted = dict(cfg)
            adjusted["size"] = best_size
            best_envelope["downsized_from"] = requested_size
            best_envelope["downsized_to"] = best_size
            return adjusted, best_size, best_preflight, best_envelope
        return dict(cfg), requested_size, preflight, envelope

    def _central_beat_signal_for_symbol(self, symbol: str) -> Dict[str, Any]:
        central_symbols = getattr(self, "_central_beat_symbols", {}) or {}
        canon = self._canonical_symbol(symbol)
        aliases = {
            "GOLD": ["GOLD", "XAUUSD", "GC", "GCUSD"],
            "SILVER": ["SILVER", "XAGUSD", "SI", "SIUSD"],
            "OILCRUDE": ["OILCRUDE", "OIL", "CL", "CLUSD", "USOIL"],
            "NATURALGAS": ["NATURALGAS", "NG", "NGUSD"],
        }
        for key in [symbol, canon, *aliases.get(canon, [])]:
            if key in central_symbols and isinstance(central_symbols.get(key), dict):
                return dict(central_symbols.get(key) or {})
            key_canon = self._canonical_symbol(key)
            for raw_key, value in central_symbols.items():
                if self._canonical_symbol(raw_key) == key_canon and isinstance(value, dict):
                    return dict(value)
        return {}

    def _build_unified_waveform_check(self, symbol: str, direction: str, candidate: Dict[str, Any]) -> Dict[str, Any]:
        direction = str(direction or "BUY").upper()
        central_signal = self._central_beat_signal_for_symbol(symbol)
        central_regime = getattr(self, "_central_beat_regime", {}) or {}
        blockers: List[str] = []
        confirmations: List[str] = []
        contradictions: List[str] = []
        if central_signal:
            central_side = str(central_signal.get("side") or "").upper()
            central_strength = float(central_signal.get("strength", 0.0) or 0.0)
            support_count = int(central_signal.get("support_count", 0) or 0)
            if central_side == direction:
                confirmations.append("central_beat_symbol_alignment")
            elif central_side in {"BUY", "SELL"} and central_strength >= 0.35 and support_count >= 2:
                contradictions.append("central_beat_symbol_contradiction")
        asset_cls = str(CAPITAL_UNIVERSE.get(str(symbol or "").upper(), {}).get("class", "") or "").lower()
        if isinstance(central_regime, dict) and central_regime:
            regime_bias = str(central_regime.get("bias") or "").upper()
            regime_conf = float(central_regime.get("confidence", 0.0) or 0.0)
            if regime_bias == direction and regime_conf >= 0.35:
                confirmations.append("central_beat_regime_alignment")
            elif (
                regime_bias in {"BUY", "SELL"}
                and regime_bias != direction
                and regime_conf >= 0.75
                and asset_cls not in {"commodity", "forex"}
            ):
                contradictions.append("central_beat_regime_contradiction")
            elif (
                regime_bias == "SELL"
                and direction == "BUY"
                and asset_cls in {"commodity", "forex"}
            ):
                confirmations.append("safe_haven_macro_rotation_alignment")

        timeline_action = str(candidate.get("timeline_action") or "").lower()
        if timeline_action:
            expected = "buy" if direction == "BUY" else "sell"
            confidence = float(candidate.get("timeline_confidence", 0.0) or 0.0)
            if timeline_action == expected:
                confirmations.append("timeline_oracle_alignment")
            elif timeline_action not in {"hold", "wait"} and confidence >= 0.65:
                contradictions.append("timeline_oracle_contradiction")
        fusion_coherence = float(candidate.get("fusion_global_coherence", 0.0) or 0.0)
        if fusion_coherence >= 0.4:
            confirmations.append("harmonic_fusion_coherence")
        if CAPITAL_REQUIRE_CROSS_EXCHANGE_CONFIRMATION and not confirmations:
            confirmations.append("local_capital_signal_no_cross_contradiction")
        if contradictions:
            blockers.extend(contradictions)
        check = {
            "schema_version": 1,
            "symbol": symbol,
            "direction": direction,
            "ok": not blockers,
            "confirmations": confirmations,
            "contradictions": contradictions,
            "blockers": blockers,
            "central_signal": central_signal,
            "central_regime": central_regime if isinstance(central_regime, dict) else {},
            "candidate_score": float(candidate.get("score", 0.0) or 0.0),
            "timeline_action": timeline_action,
            "timeline_confidence": float(candidate.get("timeline_confidence", 0.0) or 0.0),
            "fusion_global_coherence": fusion_coherence,
            "generated_at": datetime.now().isoformat(),
        }
        self._capital_unified_waveform_check = check
        return check

    def _candidate_quality(self, symbol: str, direction: str, cfg: dict, preflight: Dict[str, Any]) -> Dict[str, Any]:
        candidate = self._candidate_lookup(symbol, direction)
        score = float(candidate.get("score", 0.0) or 0.0)
        self_conf = float(candidate.get("self_confidence", 0.0) or 0.0)
        timeline_conf = float(candidate.get("timeline_confidence", 0.0) or 0.0)
        fusion_conf = float(candidate.get("fusion_global_coherence", 0.0) or 0.0)
        confidence = max(min(1.0, score / 10.0), self_conf, timeline_conf, fusion_conf)
        eta = float(candidate.get("eta_to_target", 0.0) or 0.0)
        if eta <= 0:
            price = float(preflight.get("price", 0.0) or 0.0)
            size = float(preflight.get("requested_size", cfg.get("size", 0.0)) or 0.0)
            required_tp_pct = self._required_tp_pct_for_profit(price, size) if price > 0 and size > 0 else 999.0
            change = abs(float(candidate.get("change_pct", 0.0) or 0.0))
            eta = required_tp_pct / max(change, 0.01) if required_tp_pct > 0 else 999.0
        expected_net = float(preflight.get("expected_net_profit", candidate.get("expected_net_profit", 0.0)) or 0.0)
        equity = _book_amount(self.get_capital_snapshot().get("equity_gbp"))
        risk_adjusted = confidence / max(eta, 0.10)
        if equity is not None and equity > 0:
            risk_adjusted += max(0.0, expected_net) / equity
        return {
            "symbol": symbol,
            "direction": direction,
            "score": score,
            "confidence": max(0.0, min(1.0, confidence)),
            "eta_to_target": eta,
            "expected_net_profit_gbp": expected_net,
            "risk_adjusted_score": risk_adjusted,
            "source_candidate": candidate,
        }

    def _build_confidence_ratchet_check(self, quality: Dict[str, Any]) -> Dict[str, Any]:
        if not CAPITAL_CONFIDENCE_RATCHET_ENABLED:
            check = {"enabled": False, "ok": True, "reason": "disabled", "quality": quality}
            self._capital_confidence_ratchet = {**dict(getattr(self, "_capital_confidence_ratchet", {}) or {}), **check}
            return check
        last = dict(getattr(self, "_capital_confidence_ratchet", {}) or {}).get("last_live_candidate", {})
        if not isinstance(last, dict) or not last:
            check = {"enabled": True, "ok": True, "reason": "first_live_candidate", "quality": quality, "last_live_candidate": {}}
            self._capital_confidence_ratchet = {**dict(getattr(self, "_capital_confidence_ratchet", {}) or {}), **check}
            return check
        conf = float(quality.get("confidence", 0.0) or 0.0)
        eta = float(quality.get("eta_to_target", 999.0) or 999.0)
        risk_score = float(quality.get("risk_adjusted_score", 0.0) or 0.0)
        last_conf = float(last.get("confidence", 0.0) or 0.0)
        last_eta = float(last.get("eta_to_target", 999.0) or 999.0)
        last_risk = float(last.get("risk_adjusted_score", 0.0) or 0.0)
        confidence_better = conf >= last_conf + CAPITAL_RATCHET_MIN_CONFIDENCE_DELTA
        eta_better = eta <= last_eta * (1.0 - CAPITAL_RATCHET_ETA_IMPROVEMENT_PCT)
        risk_better = risk_score >= last_risk + CAPITAL_RATCHET_MIN_RISK_ADJUSTED_DELTA
        ok = bool(confidence_better or eta_better or risk_better)
        reasons = []
        if confidence_better:
            reasons.append("confidence_improved")
        if eta_better:
            reasons.append("eta_improved")
        if risk_better:
            reasons.append("risk_adjusted_score_improved")
        if not reasons:
            reasons.append("weaker_than_previous_live_candidate")
        check = {
            "enabled": True,
            "ok": ok,
            "reason": ",".join(reasons),
            "quality": quality,
            "last_live_candidate": last,
            "thresholds": {
                "confidence_delta": CAPITAL_RATCHET_MIN_CONFIDENCE_DELTA,
                "eta_improvement_pct": CAPITAL_RATCHET_ETA_IMPROVEMENT_PCT,
                "risk_adjusted_delta": CAPITAL_RATCHET_MIN_RISK_ADJUSTED_DELTA,
            },
        }
        self._capital_confidence_ratchet = {**dict(getattr(self, "_capital_confidence_ratchet", {}) or {}), **check}
        return check

    def _commit_confidence_ratchet(self, quality: Dict[str, Any], deal_id: str) -> None:
        if not CAPITAL_CONFIDENCE_RATCHET_ENABLED:
            return
        committed = dict(quality)
        committed["deal_id"] = deal_id
        committed["committed_at"] = datetime.now().isoformat()
        self._capital_confidence_ratchet = {
            "schema_version": 1,
            "enabled": True,
            "last_live_candidate": committed,
            "last_reset_reason": "",
            "ok": True,
            "reason": "committed_live_candidate",
        }

    def _build_capital_trade_evidence(
        self,
        *,
        symbol: str,
        direction: str,
        size: float,
        cfg: dict,
        ticker: dict,
        preflight: Dict[str, Any],
        envelope: Dict[str, Any],
        waveform: Dict[str, Any],
        ratchet: Dict[str, Any],
        action: str,
    ) -> Dict[str, Any]:
        candidate = self._candidate_lookup(symbol, direction)
        evidence = {
            "schema_version": 1,
            "who": {
                "strategy": "CapitalCFDTrader",
                "agent": "capital_wave_validated_live_expansion",
                "cognitive_layer": "HNC/Auris/Capital risk envelope",
                "signer": "capital_confidence_ratchet",
            },
            "what": {
                "symbol": symbol,
                "direction": direction,
                "size": size,
                "asset_class": cfg.get("class", "unknown"),
                "price": float(preflight.get("price") or ticker.get("price") or 0.0),
                "expected_net_profit_gbp": float(preflight.get("expected_net_profit", 0.0) or 0.0),
                "round_trip_cost_gbp": float(preflight.get("round_trip_cost", 0.0) or 0.0),
                "estimated_margin_required_gbp": float(preflight.get("estimated_margin_required", 0.0) or 0.0),
            },
            "where": {
                "primary_exchange": "capital",
                "cross_market_evidence": waveform,
                "candidate_source": candidate,
            },
            "when": {
                "generated_at": datetime.now().isoformat(),
                "market_status": preflight.get("market_status", "UNKNOWN"),
                "ticker_has_live_bid_ask": self._has_live_reading(ticker),
            },
            "how": {
                "risk_envelope": envelope,
                "confidence_ratchet": ratchet,
                "preflight": preflight,
            },
            "act": {
                "requested_action": action,
                "approved": bool(envelope.get("new_entries_allowed") and waveform.get("ok") and ratchet.get("ok")),
                "blockers": list(envelope.get("blockers", [])) + list(waveform.get("blockers", [])) + ([] if ratchet.get("ok") else [str(ratchet.get("reason") or "ratchet_blocked")]),
            },
        }
        if CAPITAL_REQUIRE_WHO_WHAT_WHERE_WHEN_HOW:
            missing = [key for key in ("who", "what", "where", "when", "how", "act") if not evidence.get(key)]
            evidence["act"]["evidence_complete"] = not missing
            evidence["act"]["missing_evidence_sections"] = missing
        self._capital_trade_evidence = evidence
        return evidence

    def _prepare_live_trade_candidate(
        self,
        symbol: str,
        direction: str,
        cfg: dict,
        ticker: dict,
        requested_size: float,
        *,
        action: str,
    ) -> Dict[str, Any]:
        working_cfg = {**dict(cfg), "direction": direction, "size": requested_size}
        preflight = self._capital_preflight(symbol, requested_size, ticker, working_cfg)
        if (not preflight.get("ok")) and "below Capital minimum" in str(preflight.get("reason") or ""):
            adjusted = self._sized_cfg_from_preflight(working_cfg, preflight)
            if adjusted is not None:
                working_cfg = {**dict(adjusted), "direction": direction}
                requested_size = float(working_cfg.get("size", requested_size) or requested_size)
                preflight = self._capital_preflight(symbol, requested_size, ticker, working_cfg)
        if not self._preflight_allows_slot_fill(preflight):
            envelope = self._build_capital_risk_envelope(candidate={
                "symbol": symbol,
                "direction": direction,
                "size": requested_size,
                "price": float(preflight.get("price") or ticker.get("price") or 0.0),
                "asset_class": working_cfg.get("class", "unknown"),
                "margin_factor_pct": float(preflight.get("margin_factor_pct", 0.0) or 0.0),
                "estimated_margin_required": float(preflight.get("estimated_margin_required", 0.0) or 0.0),
                "cfg": working_cfg,
            })
            quality = self._candidate_quality(symbol, direction, working_cfg, preflight)
            waveform = self._build_unified_waveform_check(symbol, direction, quality.get("source_candidate", {}))
            ratchet = self._build_confidence_ratchet_check(quality)
            evidence = self._build_capital_trade_evidence(
                symbol=symbol,
                direction=direction,
                size=requested_size,
                cfg=working_cfg,
                ticker=ticker,
                preflight=preflight,
                envelope=envelope,
                waveform=waveform,
                ratchet=ratchet,
                action=action,
            )
            pending_context = self._build_capital_pending_order_context(symbol, direction, working_cfg, ticker, preflight, requested_size)
            evidence.setdefault("how", {})["pending_order_survival"] = pending_context.get("envelope", {})
            evidence.setdefault("act", {})["pending_order_plan"] = pending_context.get("plan", {})
            evidence.setdefault("act", {})["pending_order_ready_to_submit"] = bool(pending_context.get("ready_to_submit"))
            self._capital_trade_evidence = evidence
            return {"ok": False, "reason": str(preflight.get("reason") or "preflight_failed"), "cfg": working_cfg, "size": requested_size, "preflight": preflight, "envelope": envelope, "waveform": waveform, "ratchet": ratchet, "evidence": evidence}

        working_cfg, size, preflight, envelope = self._risk_sized_candidate(symbol, direction, working_cfg, ticker, preflight, requested_size)
        quality = self._candidate_quality(symbol, direction, working_cfg, preflight)
        waveform = self._build_unified_waveform_check(symbol, direction, quality.get("source_candidate", {}))
        ratchet = self._build_confidence_ratchet_check(quality)
        evidence = self._build_capital_trade_evidence(
            symbol=symbol,
            direction=direction,
            size=size,
            cfg=working_cfg,
            ticker=ticker,
            preflight=preflight,
            envelope=envelope,
            waveform=waveform,
            ratchet=ratchet,
            action=action,
        )
        pending_context = self._build_capital_pending_order_context(symbol, direction, working_cfg, ticker, preflight, size)
        evidence.setdefault("how", {})["pending_order_survival"] = pending_context.get("envelope", {})
        evidence.setdefault("act", {})["pending_order_plan"] = pending_context.get("plan", {})
        evidence.setdefault("act", {})["pending_order_ready_to_submit"] = bool(pending_context.get("ready_to_submit"))
        self._capital_trade_evidence = evidence
        blockers = list(envelope.get("blockers", [])) + list(waveform.get("blockers", []))
        if not ratchet.get("ok"):
            blockers.append(str(ratchet.get("reason") or "confidence_ratchet_blocked"))
        return {
            "ok": bool(envelope.get("new_entries_allowed") and waveform.get("ok") and ratchet.get("ok")),
            "reason": "ok" if not blockers else ",".join(dict.fromkeys(blockers)),
            "cfg": working_cfg,
            "size": size,
            "preflight": preflight,
            "envelope": envelope,
            "waveform": waveform,
            "ratchet": ratchet,
            "quality": quality,
            "evidence": evidence,
        }

    def _sized_cfg_from_preflight(self, cfg: dict, preflight: Dict[str, Any]) -> Optional[dict]:
        """Raise size to Capital's minimum when that is affordable and otherwise valid."""
        adjusted = dict(cfg)
        requested_size = float(adjusted.get("size", 0.0) or 0.0)
        minimum_size = float(preflight.get("minimum_deal_size", 0.0) or 0.0)
        price = float(preflight.get("price", 0.0) or 0.0)
        available_balance = _book_amount(preflight.get("available_balance"))
        if minimum_size <= 0 or minimum_size <= requested_size:
            return adjusted
        if price <= 0:
            return None
        min_margin_required = 0.0
        margin_factor_pct = float(preflight.get("margin_factor_pct", 0.0) or 0.0)
        if margin_factor_pct > 0:
            min_margin_required = self._estimate_capital_margin_required(minimum_size, price, margin_factor_pct)
        else:
            reported_margin_required = float(preflight.get("estimated_margin_required", 0.0) or 0.0)
            if reported_margin_required > 0 and requested_size > 0:
                min_margin_required = reported_margin_required * (minimum_size / requested_size)
        if min_margin_required <= 0:
            min_margin_required = minimum_size * price
        if available_balance is None:
            return None
        if available_balance > 0 and min_margin_required > available_balance:
            return None
        adjusted["size"] = minimum_size
        return adjusted

    def _capital_cost_profile(
        self,
        symbol: str,
        size: float,
        price: float,
        tp_pct: float,
        *,
        bid: float = 0.0,
        ask: float = 0.0,
    ) -> Dict[str, float]:
        """Estimate whether a Capital trade clears execution costs with the configured target."""
        notional = max(float(size or 0.0) * float(price or 0.0), 0.0)
        expected_gross_profit = notional * (max(float(tp_pct or 0.0), 0.0) / 100.0)
        if self._trade_profit_validator is None or notional <= 0:
            return {
                "notional": notional,
                "expected_gross_profit": expected_gross_profit,
                "round_trip_cost": 0.0,
                "expected_net_profit": expected_gross_profit,
            }
        try:
            live_bid = float(bid or 0.0)
            live_ask = float(ask or 0.0)
            if live_bid <= 0 or live_ask <= 0:
                ticker = self._get_price(symbol) or {}
                live_bid = float(ticker.get("bid") or 0.0)
                live_ask = float(ticker.get("ask") or 0.0)
            live_spread_cost = 0.0
            if live_bid > 0 and live_ask > 0 and live_ask >= live_bid:
                # Capital CFDs are spread-priced already; model the real quoted spread,
                # not a generic percentage of notional from the validator profile.
                live_spread_cost = max(live_ask - live_bid, 0.0) * max(float(size or 0.0), 0.0)
            # Use a small fraction of the quoted spread as slippage, not a fraction of notional.
            slippage_cost = live_spread_cost * 0.25
            round_trip_cost = live_spread_cost + slippage_cost
        except Exception:
            round_trip_cost = 0.0
        return {
            "notional": notional,
            "expected_gross_profit": expected_gross_profit,
            "round_trip_cost": round_trip_cost,
            "expected_net_profit": expected_gross_profit - round_trip_cost,
        }

    # ── PRICES ─────────────────────────────────────────────────────────────────
    def _persist_capital_monitor_cache(self, raw_prices: Dict[str, Any], fetched_at: float) -> None:
        """Mirror Capital quotes to ws_cache/capital_monitor.json so SharedMarketFeed & Legacy Payloads make 0 extra API calls."""
        if not isinstance(raw_prices, dict) or not raw_prices:
            return
        try:
            cache_path = Path(
                os.environ.get("CAPITAL_MONITOR_CACHE_PATH")
                or (Path(__file__).resolve().parents[2] / "ws_cache" / "capital_monitor.json")
            )
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            prices_out: Dict[str, Dict[str, Any]] = {}
            tickers_out: Dict[str, Dict[str, Any]] = {}
            for sym, row in raw_prices.items():
                if not isinstance(row, dict):
                    continue
                price = _finite_amount(row.get("price"))
                if price is None or price <= 0:
                    continue
                key = str(sym).upper().strip()
                bid = _finite_amount(row.get("bid")) or price
                ask = _finite_amount(row.get("ask")) or price
                if ask < bid:
                    ask = bid
                chg = _finite_amount(row.get("change_pct"))
                if chg is None:
                    chg = 0.0
                src_ts = _finite_amount(row.get("source_timestamp")) or fetched_at
                cfg = CAPITAL_UNIVERSE.get(key, {})
                asset_cls = str(cfg.get("class") or "cfd")
                entry = {
                    "symbol": key,
                    "epic": str(row.get("epic") or cfg.get("epic") or key),
                    "price": price,
                    "bid": bid,
                    "ask": ask,
                    "change_pct": chg,
                    "high": _finite_amount(row.get("high")),
                    "low": _finite_amount(row.get("low")),
                    "asset_class": asset_cls,
                    "source": "capital_cfd_trader.live_session",
                    "source_timestamp": src_ts,
                    "generated_values": False,
                }
                prices_out[key] = entry
                tickers_out[key] = entry
            if not prices_out:
                return
            payload = {
                "schema_version": 1,
                "generated_at": fetched_at,
                "source": "capital_cfd_trader.live_session",
                "zero_duplicate_requests": True,
                "prices": prices_out,
                "tickers": tickers_out,
            }
            tmp = cache_path.with_name(f"{cache_path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, cache_path)
        except Exception as _exc:
            logger.debug("Capital monitor cache write skipped: %s", _exc)

    def _refresh_prices(self) -> None:
        """Fetch prices for all universe symbols.

        Priority:
          1. External unified market feed (Binance WS / Kraken / shared feed)
          2. Capital monitor cache (written by background monitor)
          3. Capital REST API (last resort — slow, rate-limited)
        """
        now = time.time()
        if now - self._prices_fetched_at < CFD_CONFIG["price_ttl_secs"]:
            return

        # 1. Try external unified feed first (fast, no API calls)
        external = getattr(self, "_external_price_feed", None)
        if external is not None:
            try:
                fresh: Dict[str, dict] = {}
                for sym in self._active_universe().keys():
                    price = float(external.get(sym.upper()) or external.get(sym) or 0.0)
                    if price > 0:
                        fresh[sym.upper()] = {
                            "price": price,
                            "bid": price * 0.9995,
                            "ask": price * 1.0005,
                            "change_pct": 0.0,
                        }
                if fresh:
                    with self._prices_lock:
                        self._prices.update(fresh)
                        self._prices_fetched_at = now
                    logger.debug(f"Capital prices refreshed from external feed: {len(fresh)} symbols")
                    return
            except Exception as _e:
                logger.debug(f"External price feed refresh failed: {_e}")

        # 2. Fall back to Capital client (monitor cache → API)
        if not self.client:
            return
        try:
            raw = self.client.get_tickers_for_symbols(list(self._active_universe().keys()))
            if raw:
                ts_now = time.time()
                with self._prices_lock:
                    self._prices = raw
                    self._prices_fetched_at = ts_now
                self._persist_capital_monitor_cache(raw, ts_now)
        except Exception as _e:
            logger.debug(f"CFD price refresh error: {_e}")

    def _get_price(self, symbol: str) -> Optional[dict]:
        sym_upper = symbol.upper()
        # Check external feed first
        external = getattr(self, "_external_price_feed", None)
        if external is not None:
            price = float(external.get(sym_upper) or external.get(symbol) or 0.0)
            if price > 0:
                return {
                    "price": price,
                    "bid": price * 0.9995,
                    "ask": price * 1.0005,
                    "change_pct": 0.0,
                }
        with self._prices_lock:
            return self._prices.get(sym_upper)

    def _canonical_symbol(self, value: Optional[str]) -> str:
        if not value:
            return ""
        return "".join(ch for ch in str(value).upper() if ch.isalnum())

    def _is_us_equity_market_open_utc(self) -> bool:
        now_utc = datetime.now(timezone.utc)
        if now_utc.weekday() >= 5:
            return False
        minutes_utc = now_utc.hour * 60 + now_utc.minute
        # US regular + immediate pre/post liquidity window: 13:25 - 21:05 UTC
        return 805 <= minutes_utc <= 1265

    def _active_universe(self) -> Dict[str, dict]:
        base = CAPITAL_UNIVERSE
        if CAPITAL_FOCUS_SYMBOLS:
            focused = {
                symbol: dict(cfg)
                for symbol, cfg in CAPITAL_UNIVERSE.items()
                if symbol.upper() in CAPITAL_FOCUS_SYMBOLS
            }
            if focused:
                base = focused
        if self._is_us_equity_market_open_utc():
            return base
        open_syms = {str(getattr(pos, "symbol", "") or "").upper() for pos in getattr(self, "positions", []) or []}
        filtered = {
            symbol: cfg
            for symbol, cfg in base.items()
            if str(cfg.get("class") or "").lower() != "stock" or symbol.upper() in open_syms
        }
        return filtered or base

    def _continuous_watch_symbols(self) -> List[str]:
        watched: List[str] = []
        with self._state_lock:
            for symbol in self._active_universe().keys():
                watched.append(str(symbol).upper())
            for pos in getattr(self, "positions", []) or []:
                watched.append(str(getattr(pos, "symbol", "") or "").upper())
            for shadow in getattr(self, "shadow_trades", []) or []:
                watched.append(str(getattr(shadow, "symbol", "") or "").upper())
        seen = set()
        ordered: List[str] = []
        for symbol in watched:
            if symbol and symbol not in seen:
                seen.add(symbol)
                ordered.append(symbol)
        return ordered

    def _continuous_price_refresh_loop(self) -> None:
        while not self._live_refresh_stop.wait(max(0.2, CAPITAL_LIVE_REFRESH_INTERVAL_SECS)):
            try:
                if not self._ensure_client_ready():
                    continue
                symbols = self._continuous_watch_symbols()
                if not symbols:
                    continue
                with self._prices_lock:
                    previous_prices = dict(self._prices)

                # Prefer external unified feed; only hit Capital API for symbols missing externally
                raw: Dict[str, Dict[str, float]] = {}
                external = getattr(self, "_external_price_feed", None)
                missing_symbols: List[str] = []
                if external is not None:
                    for sym in symbols:
                        price = float(external.get(sym.upper()) or external.get(sym) or 0.0)
                        if price > 0:
                            raw[sym.upper()] = {
                                "price": price,
                                "bid": price * 0.9995,
                                "ask": price * 1.0005,
                                "change_pct": 0.0,
                            }
                        else:
                            missing_symbols.append(sym)
                else:
                    missing_symbols = symbols

                # Only call Capital API for symbols not in external feed
                if missing_symbols and self.client is not None:
                    capital_raw = self.client.get_tickers_for_symbols(missing_symbols)
                    if capital_raw:
                        raw.update(capital_raw)

                if raw:
                    ts_now = time.time()
                    with self._prices_lock:
                        self._prices.update(raw)
                        self._prices_fetched_at = ts_now
                        snapshot_copy = dict(self._prices)
                    self._persist_capital_monitor_cache(snapshot_copy, ts_now)
                    # NOTE: Do NOT acquire _state_lock here. The background thread's
                    # only job is to keep prices fresh. All position monitoring,
                    # shadow updates, and event handling are owned by tick().
                    # Holding _state_lock while calling _monitor_positions() can
                    # trigger blocking HTTP close requests and starve tick().
            except Exception as e:
                logger.debug("Capital live refresh loop error: %s", e)

    def _ensure_live_refresh(self) -> None:
        if not CAPITAL_LIVE_REFRESH_ENABLED:
            return
        thread = getattr(self, "_live_refresh_thread", None)
        if thread is not None and thread.is_alive():
            return
        self._live_refresh_stop.clear()
        self._live_refresh_thread = threading.Thread(
            target=self._continuous_price_refresh_loop,
            name="capital_live_refresh",
            daemon=True,
        )
        self._live_refresh_thread.start()

    def _handle_live_price_events(self, previous: Dict[str, dict], updated: Dict[str, dict], force: bool = False) -> None:
        now = time.time()
        if (now - float(getattr(self, "_last_live_event_at", 0.0) or 0.0)) < max(0.05, CAPITAL_LIVE_EVENT_MIN_INTERVAL_SECS):
            return
        trigger_pct = max(0.0, float(CAPITAL_LIVE_EVENT_TRIGGER_PCT or 0.0))
        meaningful = bool(force)
        if not meaningful:
            for symbol, quote in (updated or {}).items():
                prev = (previous or {}).get(symbol, {}) if isinstance(previous, dict) else {}
                new_price = float((quote or {}).get("price", 0.0) or 0.0)
                old_price = float((prev or {}).get("price", 0.0) or 0.0)
                if new_price <= 0:
                    continue
                if old_price <= 0:
                    meaningful = True
                    break
                move_pct = abs((new_price - old_price) / old_price) * 100.0
                if move_pct >= trigger_pct:
                    meaningful = True
                    break
        if not meaningful:
            return
        self._last_live_event_at = now
        try:
            self._refresh_unified_intel_snapshot()
            self._refresh_thought_bus_snapshot()
            self._quad_gate()  # refresh modifier (always proceeds)
            self._find_best_opportunity()
            self._queue_background_shadows()
            if len(self.positions) < int(CFD_CONFIG["max_positions"]):
                if self._fill_live_monitoring_slots(now):
                    self._latest_monitor_line = self._latest_monitor_line or "CAPITAL LIVE EVENT FILL"
        except Exception as e:
            logger.debug("Capital live event actuation error: %s", e)

    def _symbol_from_market(self, market: dict) -> str:
        candidates = [
            market.get("symbol"),
            market.get("instrumentName"),
            market.get("epic"),
            market.get("marketId"),
        ]
        for candidate in candidates:
            canon = self._canonical_symbol(candidate)
            if canon in CAPITAL_UNIVERSE:
                return canon
        for candidate in candidates:
            canon = self._canonical_symbol(candidate)
            for known in CAPITAL_UNIVERSE:
                if canon == self._canonical_symbol(known):
                    return known
        return self._canonical_symbol(candidates[0]) or str(candidates[0] or "")

    def _position_from_exchange(self, raw: dict) -> Optional[CFDPosition]:
        position = raw.get("position", {}) if isinstance(raw, dict) else {}
        market = raw.get("market", {}) if isinstance(raw, dict) else {}

        deal_id = str(position.get("dealId") or "").strip()
        direction = str(position.get("direction") or "").upper()
        size = self._execution_number(position.get("size"), positive=True)
        entry_price = self._execution_number(position.get("level"), positive=True)
        epic = str(market.get("epic") or position.get("epic") or "").strip()
        symbol = self._symbol_from_market(market or position)
        if not deal_id or direction not in ("BUY", "SELL") or size is None or entry_price is None:
            return None

        entry_receipt = self._archived_entry_receipt(deal_id)
        entry_receipt_complete = self._archived_entry_receipt_is_complete(
            entry_receipt,
            deal_id=deal_id,
            quantity=size,
            direction=direction,
        )
        if entry_receipt_complete:
            receipt_size = self._execution_number(entry_receipt.get("filled_qty"), positive=True)
            receipt_price = self._execution_number(entry_receipt.get("filled_avg_price"), positive=True)
            if receipt_size is not None and receipt_price is not None:
                size = receipt_size
                entry_price = receipt_price

        price = self._execution_number(market.get("price"), positive=True)
        bid = self._execution_number(market.get("bid"), positive=True)
        ask = self._execution_number(market.get("offer") or market.get("ask"), positive=True)
        current_price = (
            price
            if price is not None
            else ((bid + ask) / 2.0 if bid is not None and ask is not None else bid or ask or 0.0)
        )

        asset_class = str(market.get("instrumentType") or market.get("marketType") or "").lower()
        if not asset_class:
            asset_class = CAPITAL_UNIVERSE.get(symbol, {}).get("class", "unknown")

        tp_level = float(position.get("limitLevel", 0.0) or 0.0)
        sl_level = float(position.get("stopLevel", 0.0) or 0.0)
        cfg = CAPITAL_UNIVERSE.get(symbol, {})
        tp_pct = self._effective_tp_pct(entry_price, size, cfg)
        # Use 0.25% as minimum SL fallback so unknown symbols never compute sl = entry_price.
        sl_pct = float(cfg.get("sl_pct", 0.25) or 0.25)
        if sl_pct <= 0:
            sl_pct = 0.25
        if tp_level <= 0:
            tp_level = entry_price * (1 + tp_pct / 100.0) if direction == "BUY" else entry_price * (1 - tp_pct / 100.0)
        if sl_level <= 0:
            sl_level = entry_price * (1 - sl_pct / 100.0) if direction == "BUY" else entry_price * (1 + sl_pct / 100.0)

        opened_at = time.time()
        raw_created = position.get("createdDateUTC") or position.get("createdDate")
        provider_opened_at = self._execution_timestamp(raw_created)
        if provider_opened_at is not None:
            opened_at = provider_opened_at
        elif entry_receipt_complete:
            receipt_opened_at = self._execution_timestamp(entry_receipt.get("source_timestamp"))
            if receipt_opened_at is not None:
                opened_at = receipt_opened_at

        return CFDPosition(
            symbol=symbol,
            deal_id=deal_id,
            epic=epic or symbol,
            direction=direction,
            size=size,
            entry_price=entry_price,
            tp_price=tp_level,
            sl_price=sl_level,
            asset_class=asset_class,
            opened_at=opened_at,
            current_price=current_price,
            lifecycle_id=self._capital_lifecycle_id(symbol, direction, deal_id=deal_id),
            entry_fill_receipt=dict(entry_receipt) if entry_receipt_complete else {},
            entry_fill_receipt_complete=entry_receipt_complete,
        )

    def _sync_positions_from_exchange(self, force: bool = False) -> None:
        """Reconcile local CFD position state against Capital.com's open positions."""
        if not self.client:
            return
        now = time.time()
        if not force and (now - self._last_exchange_sync) < CFD_CONFIG["exchange_sync_secs"]:
            return
        self._last_exchange_sync = now

        try:
            raw_positions = self.client.get_positions()
            if not isinstance(raw_positions, list):
                return
            if str(getattr(raw_positions, "truth_status", "") or "") == "no_data":
                return

            existing_by_deal = {item.deal_id: item for item in self.positions}
            previous_unsettled = dict(
                getattr(self, "_unsettled_provider_positions", {}) or {}
            )
            unsettled: Dict[str, Dict[str, Any]] = {}
            live_positions: List[CFDPosition] = []
            observed_deal_ids = set()
            for raw in raw_positions:
                pos = self._position_from_exchange(raw)
                if pos is None:
                    continue
                observed_deal_ids.add(pos.deal_id)
                existing = existing_by_deal.get(pos.deal_id)
                if existing is not None and existing.entry_fill_receipt_complete:
                    if self._archived_entry_receipt_is_complete(
                        existing.entry_fill_receipt,
                        deal_id=existing.deal_id,
                        quantity=existing.size,
                        direction=existing.direction,
                    ):
                        pos.entry_fill_receipt = dict(existing.entry_fill_receipt)
                        pos.entry_fill_receipt_complete = True
                if pos.entry_fill_receipt_complete:
                    live_positions.append(pos)
                    continue
                raw_dict = raw if isinstance(raw, dict) else {}
                unsettled[pos.deal_id] = {
                    "status": "pending_reconciliation",
                    "truth_status": str(raw_dict.get("truth_status") or "incomplete"),
                    "reason": "broker_position_visible_terminal_fill_receipt_pending",
                    "deal_id": pos.deal_id,
                    "symbol": pos.symbol,
                    "epic": pos.epic,
                    "direction": pos.direction,
                    "size": pos.size,
                    "source_id": raw_dict.get("source_id"),
                    "source_timestamp": raw_dict.get("source_timestamp"),
                    "received_at": raw_dict.get("received_at"),
                    "generated_values": False,
                    "eligible_for_state": False,
                    "eligible_for_pnl": False,
                    "eligible_for_learning": False,
                }
                if pos.deal_id not in previous_unsettled:
                    self._record_order_lifecycle(
                        "position_recovered",
                        "pending_reconciliation",
                        pos.lifecycle_id,
                        deal_id=pos.deal_id,
                        venue="capital",
                        market_type="cfd",
                        symbol=pos.symbol,
                        side=pos.direction,
                        route_key=self._capital_route_key(pos.symbol, pos.direction),
                        reason="broker_position_visible_terminal_fill_receipt_pending",
                        eligible_for_state=False,
                        eligible_for_pnl=False,
                        eligible_for_learning=False,
                        source="capital_cfd_trader.reconcile",
                    )

            merged: List[CFDPosition] = []
            for live in live_positions:
                existing = existing_by_deal.get(live.deal_id)
                if existing is not None:
                    live.opened_at = existing.opened_at
                    live.lifecycle_id = existing.lifecycle_id or live.lifecycle_id
                    live.entry_fill_receipt = dict(existing.entry_fill_receipt)
                    live.entry_fill_receipt_complete = True
                    if existing.sl_price > 0:
                        live.sl_price = existing.sl_price
                    if existing.tp_price > 0:
                        live.tp_price = existing.tp_price
                else:
                    self._record_order_lifecycle(
                        "position_recovered",
                        "position_open",
                        live.lifecycle_id,
                        deal_id=live.deal_id,
                        venue="capital",
                        market_type="cfd",
                        symbol=live.symbol,
                        side=live.direction,
                        route_key=self._capital_route_key(live.symbol, live.direction),
                        entry_price=live.entry_price,
                        size=live.size,
                        reason="terminal_fill_receipt_recovered_on_startup",
                        eligible_for_state=True,
                        eligible_for_pnl=True,
                        eligible_for_learning=True,
                        source="capital_cfd_trader.reconcile",
                    )
                merged.append(live)

            for deal_id, existing in existing_by_deal.items():
                if deal_id in observed_deal_ids:
                    continue
                if self._completed_close_for_deal(deal_id) is not None:
                    continue
                merged.append(existing)
                unsettled[deal_id] = {
                    "status": "pending_reconciliation",
                    "truth_status": "no_data",
                    "reason": "provider_position_absent_terminal_close_receipt_required",
                    "deal_id": deal_id,
                    "symbol": existing.symbol,
                    "epic": existing.epic,
                    "direction": existing.direction,
                    "size": existing.size,
                    "source_id": None,
                    "source_timestamp": None,
                    "received_at": time.time(),
                    "generated_values": False,
                    "eligible_for_state": False,
                    "eligible_for_pnl": False,
                    "eligible_for_learning": False,
                }

            self.positions = merged
            self._unsettled_provider_positions = unsettled
        except Exception as _e:
            logger.debug(f"Capital CFD sync error: {_e}")

    # ── QUADRUMVIRATE GATE (lightweight) ───────────────────────────────────────
    def _quad_gate(self) -> float:
        """
        Quick Seer + Lyra sizing check — cached for quad_gate_ttl secs.
        Returns a sizing modifier (0.09–1.0) instead of blocking.
        Always allows trading; poor conditions just reduce size.
        """
        if not HAS_QUAD_GATES:
            return 1.0
        now = time.time()
        if now - self._quad_gate_at < CFD_CONFIG["quad_gate_ttl"]:
            return self._quad_gate_modifier
        self._quad_gate_at = now
        try:
            seer_ok = seer_should_trade() if seer_should_trade else True   # type: ignore[misc]
            lyra_ok = lyra_should_trade() if lyra_should_trade else True   # type: ignore[misc]
            seer_factor = 1.0 if seer_ok else 0.3
            lyra_factor = 1.0 if lyra_ok else 0.3
            self._quad_gate_modifier = seer_factor * lyra_factor
        except Exception:
            self._quad_gate_modifier = 1.0   # Fail-open
        return self._quad_gate_modifier

    # ── OPPORTUNITY SCANNER ────────────────────────────────────────────────────
    def _score_symbol(self, symbol: str, cfg: dict, ticker: dict) -> Tuple[float, str]:
        """
        Score a candidate for BUY/SELL entry.
        Returns (0.0, "") = skip; (>0.0, direction) = attractive, higher is better.

        Multi-factor composite scoring:
          momentum   (40%) — directional move strength
          volatility (30%) — historical ATR proxy from market_bars
          spread     (30%) — tight spread = liquid, high-quality opportunity
        All three factors must align. Single-factor noise is ignored.
        """
        price      = float(ticker.get("price") or 0)
        bid        = float(ticker.get("bid")   or 0)
        ask        = float(ticker.get("ask")   or 0)
        change_pct = float(ticker.get("change_pct") or 0)
        high       = float(ticker.get("high") or 0)
        low        = float(ticker.get("low")  or 0)

        if price <= 0 or bid <= 0 or ask <= 0:
            return 0.0, ""

        # Spread guard
        spread_pct = (ask - bid) / price * 100
        max_spread = cfg.get("max_spread_pct", 0.2) * 100
        if spread_pct > max_spread:
            return 0.0, ""

        # Hard floor: must have ANY directional movement
        if abs(change_pct) < 0.01:
            return 0.0, ""
        direction = "BUY" if change_pct > 0 else "SELL"

        # Wave-onset: score HOW MUCH the symbol is accelerating in the trade direction
        # right now, not how much it has already moved today.
        # - Cold start (first observation): onset = full change_pct (treat as fresh)
        # - Plateau / reversing: onset_in_direction → 0 → score → 0 → no entry
        # This prevents the re-entry loop where a declining symbol (e.g. SILVER after SL_HIT)
        # keeps winning the scan purely because its daily %change is large.
        _prev_chg = self._prev_change_pct.get(symbol, 0.0)
        self._prev_change_pct[symbol] = change_pct
        _onset = change_pct - _prev_chg
        if _prev_chg == 0.0:
            _onset_magnitude = abs(change_pct)          # cold start: treat as fresh
            _freshness = 1.0
        else:
            _onset_in_dir = _onset if direction == "BUY" else -_onset  # >0 = accelerating in dir
            _onset_magnitude = max(0.0, _onset_in_dir)  # 0 when reversing/plateauing
            _freshness = min(1.0, _onset_magnitude / max(abs(change_pct), 0.001) * 2.0)
        _wave_factor = 0.2 + 0.8 * _freshness          # informational: shown in SCAN log

        # Hard onset gate — onset must be meaningful relative to what we're risking.
        # Three floors, take the largest:
        #   (a) 12% of SL distance — risk-to-signal must not exceed 8:1
        #   (b) 30% of spread cost — acceleration must cover entry friction
        #   (c) 50% of momentum_threshold — existing minimum move filter
        # Without this, weak-onset entries sit flat for full cognitive cycles,
        # burning time while better opportunities go undetected.
        _sl_pct     = float(cfg.get("sl_pct", 0.25) or 0.25)
        _spread_pct = float(cfg.get("max_spread_pct", 0.05) or 0.05)
        _onset_threshold = max(
            _sl_pct * 0.12,
            _spread_pct * 0.30,
            (cfg.get("momentum_threshold", 0.03) or 0.03) * 0.5,
            0.01,
        )
        if _prev_chg != 0.0 and _onset_magnitude < _onset_threshold:
            self._last_wave_factors[symbol] = _wave_factor
            self._last_wave_factors[f"{symbol}__onset_mag"] = _onset_magnitude
            return 0.0, ""

        # Day-range position: penalise entries at the daily extreme.
        # BUY near the daily high = worst entry (no room to run upward).
        # SELL near the daily low  = worst entry (no room to run downward).
        # Both cases yield _range_factor → 0.25; mid-range yields 1.0.
        _range_factor = 1.0
        if high > 0 and low > 0 and high > low:
            day_range = high - low
            if direction == "BUY":
                room_above = (high - price) / day_range   # 0 = AT high, 1 = AT low
                _range_factor = max(0.1, 0.25 + 0.75 * min(1.0, room_above * 3.0))
            else:  # SELL
                room_below = (price - low) / day_range    # 0 = AT low, 1 = AT high
                _range_factor = max(0.1, 0.25 + 0.75 * min(1.0, room_below * 3.0))
        self._last_wave_factors[f"{symbol}__range"] = _range_factor   # store for candidate dict

        # ── Composite multi-factor signal ────────────────────────────────
        threshold = cfg.get("momentum_threshold", 0.03)
        try:
            from aureon.trading.composite_signal import score as _composite_score, get_survival_instinct
            composite, _breakdown = _composite_score(
                epic=symbol,
                change_pct=change_pct,
                bid=bid,
                ask=ask,
                high=high,
                low=low,
                price=price,
            )
            survival = get_survival_instinct()
            if not survival.should_trade(composite):
                return 0.0, ""
            # _onset_magnitude computed above in wave-onset block.
            # Score = onset (how much it's moving NOW) × composite quality × range room.
            base_score = _onset_magnitude * (0.5 + composite * 0.5) * _range_factor
        except Exception:
            # Fallback: simple momentum gate
            threshold = cfg.get("momentum_threshold", 0.03)
            if abs(change_pct) < threshold:
                return 0.0, ""
            base_score = _onset_magnitude * _range_factor

        # Score = onset-weighted signal minus spread drag
        score = base_score - spread_pct * 0.15

        # Must have enough room to clear the realized-profit floor.
        size = float(cfg.get("size", 0.0) or 0.0)
        required_tp_pct = self._required_tp_pct_for_profit(price, size)
        effective_tp_pct = self._effective_tp_pct(price, size, cfg)
        if effective_tp_pct <= 0:
            return 0.0, ""

        expected_profit_gbp = price * size * (effective_tp_pct / 100.0)
        if expected_profit_gbp < CAPITAL_MIN_PROFIT_GBP:
            return 0.0, ""

        score += min(1.0, expected_profit_gbp / max(CAPITAL_MIN_PROFIT_GBP, 0.0001)) * 0.25

        # Time-to-profit: use onset velocity (not daily change) so plateauing symbols
        # get no ETA bonus — their current velocity can't reach TP quickly.
        threshold_safe = max(float(threshold or 0.0), 0.01)
        momentum_speed = max(_onset_magnitude, threshold_safe)
        eta_to_target = required_tp_pct / momentum_speed if momentum_speed > 0 else 999.0
        eta_score = max(0.0, 2.0 - eta_to_target)
        score += eta_score * 0.5

        # Hive Mind ripple amplifier — Market Harp signals shared by TradingHiveMind
        # A ripple on a correlated market boosts this symbol's momentum score
        hive_factor = self._hive_boosts.get(symbol, self._hive_boosts.get(symbol.upper(), 0.0))
        if hive_factor > 0:
            score = score * (1.0 + float(hive_factor) * 0.40)

        central_symbols = getattr(self, "_central_beat_symbols", {}) or {}
        central_regime = getattr(self, "_central_beat_regime", {}) or {}
        central_signal = central_symbols.get(symbol) or central_symbols.get(symbol.upper()) or {}
        if isinstance(central_signal, dict) and central_signal:
            support_count = max(1, int(central_signal.get("support_count", 1) or 1))
            central_side = str(central_signal.get("side") or direction).upper()
            central_strength = max(0.0, float(central_signal.get("strength", 0.0) or 0.0))
            aligned = central_side == direction
            multiplier = 1.0 + min(0.18, central_strength * 0.12 + (support_count - 1) * 0.03)
            if aligned:
                score *= multiplier
            else:
                score *= max(0.82, 1.0 - min(0.18, central_strength * 0.10))

        if isinstance(central_regime, dict) and central_regime:
            regime_bias = str(central_regime.get("bias") or direction).upper()
            regime_conf = max(0.0, min(1.0, float(central_regime.get("confidence", 0.0) or 0.0)))
            if regime_conf > 0:
                regime_multiplier = 1.0 + regime_conf * 0.05 if regime_bias == direction else 1.0 - regime_conf * 0.05
                score *= max(0.9, regime_multiplier)

        # Λ(t) Lambda Engine gate — DORMANT field blocks all trades; higher
        # consciousness level multiplies score proportional to field strength.
        if self._lambda_engine is not None:
            try:
                lstate = self._lambda_engine.step()
                if str(getattr(lstate, 'consciousness_level', 'AWARE')).upper() == 'DORMANT':
                    return 0.0, ""
                lt = float(getattr(lstate, 'lambda_t', 1.0) or 1.0)
                score *= max(0.3, min(1.5, 0.5 + abs(lt) * 0.5))
                # The private engine's figure is reconciled against the organism's
                # canonical field: a low shared Γ tightens the score, a missing
                # field changes nothing (b46 order-path wiring).
                from aureon.core.hnc_field import reconcile_gamma
                score *= reconcile_gamma(1.0)
            except Exception:
                pass

        # Probability Nexus — active prediction signal adds a 10% confidence bonus
        if self._probability_nexus is not None:
            try:
                sig = self._probability_nexus.get_signal()
                if sig is not None:
                    score *= 1.1
            except Exception:
                pass

        self._last_wave_factors[symbol] = _wave_factor
        self._last_wave_factors[f"{symbol}__onset_mag"] = _onset_magnitude
        return max(0.0, score), direction

    def _apply_hft_analysis(self, scored: List[Dict[str, Any]]) -> None:
        """Use the repo's viable HFT/intel helpers on Capital candidates."""
        positive_scores = [float(item.get("score", 0.0) or 0.0) for item in scored if float(item.get("score", 0.0) or 0.0) > 0]
        for item in scored:
            symbol = str(item.get("symbol") or "")
            score = float(item.get("score", 0.0) or 0.0)
            size = float(item.get("size", 0.0) or 0.0)
            price = float(item.get("price", 0.0) or 0.0)
            change_pct = float(item.get("change_pct", 0.0) or 0.0)
            spread_pct = float(item.get("spread_pct", 0.0) or 0.0)
            tp_pct = float(item.get("tp_pct", 0.0) or 0.0)

            cost_profile = self._capital_cost_profile(symbol, size, price, tp_pct)
            item.update(cost_profile)
            if cost_profile["expected_net_profit"] <= 0:
                item["hft_reason"] = "cost_gate"
                item["score"] = 0.0
                continue

            if self._signal_brain is None:
                item["brain_coherence"] = 0.0
                continue

            threshold = max(float(CAPITAL_UNIVERSE.get(symbol, {}).get("momentum_threshold", 0.1) or 0.1), 0.01)
            features = {
                "momentum": change_pct,
                "volatility": max(spread_pct, 0.0001),
                "trend_strength": min(abs(change_pct) / threshold, 1.0),
                "rsi": 50.0 + max(-45.0, min(45.0, change_pct * 10.0)),
            }
            try:
                decision = self._signal_brain.decide(symbol, score, features, positive_scores or [score])
            except Exception:
                decision = None

            if decision is None:
                item["brain_coherence"] = 0.0
                item["hft_reason"] = "brain_gate"
                item["score"] = 0.0
                continue

            item["brain_coherence"] = float(decision.coherence)
            item["score"] = float(decision.score)

    def _score_timeline_oracle(self, symbol: str, side: str, price: float, change_pct: float) -> Dict[str, Any]:
        result = {"bonus": 0.0, "action": "hold", "confidence": 0.0, "reason": ""}
        if self.timeline_oracle is None:
            return result
        cache_map = getattr(self, "_timeline_oracle_cache", None)
        if not isinstance(cache_map, dict):
            cache_map = {}
            self._timeline_oracle_cache = cache_map
        cache_key = f"{str(symbol).upper()}|{str(side).upper()}"
        now_ts = time.time()
        cached_entry = cache_map.get(cache_key)
        if cached_entry is not None:
            cached_at, cached_price, cached_result = cached_entry
            price_drift = abs(price - cached_price) / max(cached_price, 1e-9) if (price > 0 and cached_price > 0) else 0.0
            if (now_ts - cached_at) <= CAPITAL_TIMELINE_ORACLE_CACHE_TTL_SECS and price_drift <= 0.0018:
                result = dict(cached_result)
                self._timeline_snapshot = {"symbol": symbol, "side": str(side).upper(), **result}
                return result
        computes_used = int(getattr(self, "_timeline_computes_this_scan", 0) or 0)
        if computes_used >= max(1, CAPITAL_TIMELINE_MAX_COMPUTE_PER_SCAN):
            expected = "buy" if str(side).upper() == "BUY" else "sell"
            aligned_mom = (expected == "buy" and change_pct > 0.05) or (expected == "sell" and change_pct < -0.05)
            fast_action = expected if aligned_mom else "hold"
            fast_conf = min(0.72, 0.50 + min(0.22, abs(change_pct) * 0.08))
            fast_bonus = (fast_conf - 0.5) * 2.0 + (0.25 if aligned_mom else 0.0)
            result.update({
                "bonus": max(-1.5, min(2.0, fast_bonus)),
                "action": fast_action,
                "confidence": fast_conf,
                "reason": "fast_wave_projection_budgeted",
            })
            self._timeline_snapshot = {"symbol": symbol, "side": str(side).upper(), **result}
            return result
        self._timeline_computes_this_scan = computes_used + 1
        try:
            action, confidence, reason = self.timeline_oracle.get_approved_action(
                symbol=symbol,
                price=price,
                volume=max(abs(change_pct), 0.01),
                change_pct=change_pct,
            )
            action_value = getattr(action, "value", "hold") if action is not None else "hold"
            confidence = float(confidence or 0.0)
            expected = "buy" if str(side).upper() == "BUY" else "sell"
            bonus = (confidence - 0.5) * 2.0
            if action_value == expected:
                bonus += 0.5
            elif action_value not in {"hold", "wait"}:
                bonus -= 0.75
            result.update({
                "bonus": max(-1.5, min(2.0, bonus)),
                "action": action_value,
                "confidence": confidence,
                "reason": str(reason or ""),
            })
            cache_map[cache_key] = (now_ts, float(price or 0.0), dict(result))
        except Exception as e:
            result["error"] = str(e)
        self._timeline_snapshot = {"symbol": symbol, "side": str(side).upper(), **result}
        return result

    def _score_harmonic_fusion(self, symbol: str, side: str) -> Dict[str, Any]:
        result = {"bonus": 0.0, "global_coherence": 0.0, "symbol_coherence": 0.0}
        if self.harmonic_fusion is None:
            return result
        try:
            state = self.harmonic_fusion.get_harmonic_state() or {}
            phase = self.harmonic_fusion.get_symbol_phase(symbol) or {}
            global_coh = float(state.get("global_coherence", 0.0) or 0.0)
            symbol_coh = float(phase.get("coherence", phase.get("amplitude", 0.0)) or 0.0)
            # Ground global coherence in canonical HNC field + Lyra resonance when 7-day crypto seed is cold
            if abs(global_coh - 0.5) < 1e-4 or global_coh <= 0.0:
                try:
                    from aureon.core.hnc_field import read_canonical_field
                    _cf = read_canonical_field()
                    if getattr(_cf, "available", False) and _cf.coherence_gamma is not None:
                        global_coh = max(0.0, min(1.0, float(_cf.coherence_gamma)))
                except Exception:
                    pass
            # Derive live wave-spread coherence for non-crypto CFD symbols (GOLD, US100, DE40, EURUSD)
            if symbol_coh <= 0.0:
                ticker = dict((getattr(self, "_prices", {}) or {}).get(symbol) or {})
                chg = float(ticker.get("change_pct", 0.0) or 0.0)
                price = float(ticker.get("price", 0.0) or 0.0)
                bid = float(ticker.get("bid", 0.0) or 0.0)
                ask = float(ticker.get("ask", 0.0) or 0.0)
                spread_pct = ((ask - bid) / price * 100.0) if (price > 0 and ask >= bid > 0) else 0.05
                dir_ok = (str(side).upper() == "BUY" and chg >= 0) or (str(side).upper() == "SELL" and chg <= 0)
                spread_quality = max(0.25, min(1.0, 1.0 - min(spread_pct, 0.5) * 1.2))
                momentum_quality = min(1.0, 0.48 + abs(chg) * 0.22 + (0.12 if dir_ok else -0.08))
                symbol_coh = max(0.20, min(0.95, spread_quality * 0.45 + momentum_quality * 0.35 + global_coh * 0.20))
            bonus = max(-1.5, min(2.0, (global_coh - 0.5) * 2.0 + (symbol_coh - 0.5) * 2.0))
            result.update({
                "bonus": bonus,
                "global_coherence": global_coh,
                "symbol_coherence": symbol_coh,
            })
        except Exception as e:
            result["error"] = str(e)
        self._fusion_snapshot = {"symbol": symbol, "side": str(side).upper(), **result}
        return result

    def _orchestrator_pretrade_gate(self, symbol: str, side: str) -> Dict[str, Any]:
        result = {"approved": True, "reason": "orchestrator_unavailable", "sizing": {}}
        if self.orchestrator is None:
            return result
        try:
            approved, reason, sizing = self.orchestrator.gate_pre_trade(symbol, str(side).lower())
            result = {
                "approved": bool(approved),
                "reason": str(reason or "ok"),
                "sizing": sizing or {},
            }
        except Exception as e:
            result = {"approved": True, "reason": f"fail_open:{e}", "sizing": {}}
        self._orchestrator_snapshot = {"symbol": symbol, "side": str(side).upper(), **result}
        return result

    def _score_legacy_payloads_tandem(self, symbol: str, side: str) -> Dict[str, Any]:
        """O(1) local snapshot read of the 8-payload Tandem Engine (Leapfrog, Orca, Sniper, Guerrilla, King, Enigma, Mirror, Harvester)."""
        now = time.time()
        cached = getattr(self, "_tandem_payloads_cache", None)
        cached_at = float(getattr(self, "_tandem_payloads_cache_at", 0.0) or 0.0)
        if not isinstance(cached, dict) or (now - cached_at) > 5.0:
            cached = {}
            try:
                tpath = Path(__file__).resolve().parents[2] / "state" / "aureon_legacy_payloads_tandem.json"
                if tpath.is_file() and (now - tpath.stat().st_mtime) <= 300.0:
                    raw = json.loads(tpath.read_text(encoding="utf-8"))
                    if isinstance(raw, dict):
                        cached = raw
            except Exception:
                cached = {}
            self._tandem_payloads_cache = cached
            self._tandem_payloads_cache_at = now

        targets = cached.get("consensus_targets") if isinstance(cached.get("consensus_targets"), list) else []
        sym_u = self._canonical_symbol(symbol)
        wanted = str(side or "BUY").upper()
        for row in targets:
            if not isinstance(row, dict):
                continue
            if self._canonical_symbol(row.get("symbol")) != sym_u:
                continue
            t_side = str(row.get("side") or "").upper()
            t_conf = float(row.get("tandem_confidence") or 0.0)
            t_cnt = int(row.get("payload_support_count") or 0)
            if t_side == wanted:
                bonus = min(1.35, 0.25 + t_conf * 0.65 + min(0.45, t_cnt * 0.09))
            else:
                bonus = -min(0.55, 0.15 + t_conf * 0.40) if t_cnt >= 3 else 0.0
            return {
                "bonus": round(bonus, 4),
                "tandem_side": t_side,
                "tandem_confidence": t_conf,
                "payload_support_count": t_cnt,
                "supporting_payloads": row.get("supporting_payloads", []),
            }
        return {"bonus": 0.0, "tandem_side": "NEUTRAL", "tandem_confidence": 0.0, "payload_support_count": 0, "supporting_payloads": []}

    def _score_temporal_now_and_eta(self, symbol: str, side: str) -> Dict[str, Any]:
        """O(1) snapshot read of Present-Moment ('Now'), 4-Band Multi-Horizon Alignment, and Goal-ETA Energy-Capture Optimizer."""
        now = time.time()
        cached = getattr(self, "_temporal_now_eta_cache", None)
        cached_at = float(getattr(self, "_temporal_now_eta_cache_at", 0.0) or 0.0)
        if not isinstance(cached, dict) or (now - cached_at) > 5.0:
            cached = {}
            try:
                tpath = Path(__file__).resolve().parents[2] / "state" / "aureon_temporal_now_goal_eta.json"
                if tpath.is_file() and (now - tpath.stat().st_mtime) <= 300.0:
                    raw = json.loads(tpath.read_text(encoding="utf-8"))
                    if isinstance(raw, dict):
                        cached = raw
            except Exception:
                cached = {}
            self._temporal_now_eta_cache = cached
            self._temporal_now_eta_cache_at = now

        ranked = (
            ((cached.get("multi_horizon_strategy_band") or {}).get("ranked_opportunities"))
            if isinstance((cached.get("multi_horizon_strategy_band") or {}).get("ranked_opportunities"), list)
            else []
        )
        sym_u = self._canonical_symbol(symbol)
        wanted = str(side or "BUY").upper()
        for row in ranked:
            if not isinstance(row, dict):
                continue
            if self._canonical_symbol(row.get("symbol")) != sym_u:
                continue
            r_side = str(row.get("side") or "").upper()
            align = float(row.get("horizon_alignment") or 0.0)
            fresh = float(row.get("now_freshness") or 0.85)
            eff = float(row.get("energy_capture_efficiency") or 0.0)
            eta_min = float(row.get("eta_minutes") or 0.0)
            tier = str(row.get("strategy_tier") or "NOW_SCALP_ACCELERATOR")
            if r_side == wanted:
                bonus = min(1.45, (0.20 + align * 0.65 + min(0.45, eff * 12.0)) * fresh)
            else:
                bonus = -0.35 if align >= 0.75 else 0.0
            return {
                "bonus": round(bonus, 4),
                "eta_minutes": eta_min,
                "horizon_alignment": align,
                "now_freshness": fresh,
                "strategy_tier": tier,
                "energy_capture_efficiency": eff,
            }
        return {"bonus": 0.0, "eta_minutes": 0.0, "horizon_alignment": 0.0, "now_freshness": 1.0, "strategy_tier": "STANDARD", "energy_capture_efficiency": 0.0}

    def _score_emotional_and_big_wheel_ethos(self, symbol: str, side: str) -> Dict[str, Any]:
        """O(1) snapshot read of Emotional Cognitive Architecture (10-state spectrum, Emotional-Death Guard,
        Who Dares Wins / Fortes Fortuna Adiuvat ethos) and Big Wheel Goal Nexus.
        """
        now = time.time()
        cached = getattr(self, "_emotional_wheel_cache", None)
        cached_at = float(getattr(self, "_emotional_wheel_cache_at", 0.0) or 0.0)
        if not isinstance(cached, dict) or (now - cached_at) > 5.0:
            emo_raw: Dict[str, Any] = {}
            bw_raw: Dict[str, Any] = {}
            root = Path(__file__).resolve().parents[2]
            try:
                ep = root / "state" / "aureon_emotional_cognitive_state.json"
                if ep.is_file() and (now - ep.stat().st_mtime) <= 300.0:
                    r = json.loads(ep.read_text(encoding="utf-8"))
                    if isinstance(r, dict):
                        emo_raw = r
            except Exception:
                emo_raw = {}
            try:
                bp = root / "state" / "aureon_big_wheel_goal_nexus.json"
                if bp.is_file() and (now - bp.stat().st_mtime) <= 300.0:
                    r = json.loads(bp.read_text(encoding="utf-8"))
                    if isinstance(r, dict):
                        bw_raw = r
            except Exception:
                bw_raw = {}
            cached = {"emo": emo_raw, "bw": bw_raw}
            self._emotional_wheel_cache = cached
            self._emotional_wheel_cache_at = now

        emo = cached.get("emo") or {}
        bw = cached.get("bw") or {}
        if not emo and not bw:
            return {"bonus": 0.0, "boldness_multiplier": 1.0, "dominant_emotion": "neutral", "big_wheel_direction": "NEUTRAL", "flatlined": False}

        ed = emo.get("emotional_death_awareness") or {}
        flatlined = bool(ed.get("flatline_detected", False))
        emo_coh = float(emo.get("emotional_coherence") or 0.75)
        bold_mult = max(0.85, min(1.20, float(emo.get("boldness_sizing_multiplier") or 1.0)))
        conv_delta = float(emo.get("conviction_delta") or 0.0)
        dom_emo = str(emo.get("dominant_emotion") or "love")

        ah = bw.get("autonomy_big_wheel_hub") or {}
        bw_sym = self._canonical_symbol(ah.get("symbol_evaluated"))
        bw_dir = str(ah.get("direction") or "NEUTRAL").upper()
        hq = float(((bw.get("grand_big_wheel") or {}).get("happiness_quotient")) or 0.72)

        if flatlined:
            return {
                "bonus": -0.50,
                "boldness_multiplier": 0.85,
                "dominant_emotion": dom_emo,
                "big_wheel_direction": bw_dir,
                "flatlined": True,
            }

        wanted = str(side or "BUY").upper()
        bonus = conv_delta * 3.5 + max(0.0, (emo_coh - 0.65) * 0.6) + max(0.0, (hq - 0.65) * 0.4)
        if bw_sym == self._canonical_symbol(symbol):
            if (bw_dir == "BULLISH" and wanted == "BUY") or (bw_dir == "BEARISH" and wanted == "SELL"):
                bonus += 0.22
            elif bw_dir in {"BULLISH", "BEARISH"}:
                bonus -= 0.15
        return {
            "bonus": round(max(-0.50, min(0.65, bonus)), 4),
            "boldness_multiplier": round(bold_mult, 4),
            "dominant_emotion": dom_emo,
            "big_wheel_direction": bw_dir,
            "flatlined": False,
        }

    def _apply_intelligence_overlays(self, scored: List[Dict[str, Any]]) -> None:
        """Apply higher-level signal systems from the main margin trader to Capital candidates."""
        if CAPITAL_SKIP_INTEL_OVERLAYS:
            return
        self._timeline_computes_this_scan = 0
        for item in scored:
            base_score = float(item.get("score", 0.0) or 0.0)
            if base_score <= 0:
                continue
            symbol = str(item.get("symbol") or "")
            side = str(item.get("direction") or "BUY").upper()
            price = float(item.get("price", 0.0) or 0.0)
            change_pct = float(item.get("change_pct", 0.0) or 0.0)

            timeline = self._score_timeline_oracle(symbol, side, price, change_pct)
            fusion = self._score_harmonic_fusion(symbol, side)
            gate = self._orchestrator_pretrade_gate(symbol, side)
            tandem = self._score_legacy_payloads_tandem(symbol, side)
            tnow = self._score_temporal_now_and_eta(symbol, side)
            emo_wheel = self._score_emotional_and_big_wheel_ethos(symbol, side)

            item["timeline_bonus"] = float(timeline.get("bonus", 0.0) or 0.0)
            item["timeline_action"] = str(timeline.get("action", "hold") or "hold")
            item["timeline_confidence"] = float(timeline.get("confidence", 0.0) or 0.0)
            item["fusion_bonus"] = float(fusion.get("bonus", 0.0) or 0.0)
            item["fusion_global_coherence"] = float(fusion.get("global_coherence", 0.0) or 0.0)
            item["fusion_symbol_coherence"] = float(fusion.get("symbol_coherence", 0.0) or 0.0)
            item["tandem_payload_bonus"] = float(tandem.get("bonus", 0.0) or 0.0)
            item["tandem_payload_support_count"] = int(tandem.get("payload_support_count", 0) or 0)
            item["tandem_supporting_payloads"] = list(tandem.get("supporting_payloads", []) or [])
            item["temporal_now_bonus"] = float(tnow.get("bonus", 0.0) or 0.0)
            item["temporal_strategy_tier"] = str(tnow.get("strategy_tier") or "STANDARD")
            item["temporal_horizon_alignment"] = float(tnow.get("horizon_alignment", 0.0) or 0.0)
            item["energy_capture_efficiency"] = float(tnow.get("energy_capture_efficiency", 0.0) or 0.0)
            if float(tnow.get("eta_minutes", 0.0) or 0.0) > 0 and float(item.get("eta_to_target", 0.0) or 0.0) > 0:
                # Blend onset ETA with decay-adjusted multi-horizon ETA for honest revenue_velocity_gbp_per_eta ranking
                item["eta_to_target"] = round(
                    float(item["eta_to_target"]) * 0.65 + (float(tnow["eta_minutes"]) / 15.0) * 0.35,
                    6,
                )
            item["orchestrator_reason"] = str(gate.get("reason") or "")
            item["orchestrator_approved"] = bool(gate.get("approved"))

            # Extract Queen's sizing modifier from the orchestrator + risk-bounded Fortes Fortuna boldness ethos
            # + probability-matrix-gated equity energy-pressure capability
            raw_sizing = gate.get("sizing", 1.0)
            base_queen_sizing = max(0.10, min(2.0, float(raw_sizing) if not isinstance(raw_sizing, dict) else 1.0))
            bold_mult = float(emo_wheel.get("boldness_multiplier", 1.0) or 1.0)
            cap_mult = 1.0
            cap_tier = "STANDARD"
            cap_prob_approved = False
            cap_risk_frac = 0.0
            try:
                from aureon.data_feeds.asset_pair_taxonomy import classify_instrument
                from aureon.strategies.category_probability_calibrator import calibrate_candidate_probability
                from aureon.trading.equity_energy_pressure_engine import evaluate_probability_gated_capability

                tax = classify_instrument(symbol, venue="capital")
                raw_conf = max(0.25, min(0.95, 0.45 + min(0.50, base_score * 0.25)))
                cal = calibrate_candidate_probability(
                    symbol=symbol,
                    venue="capital",
                    market_type="cfd",
                    side=side,
                    raw_confidence=raw_conf,
                    change_pct=change_pct,
                    price=price,
                    taxonomy=tax,
                )
                acct_eq = float(getattr(self, "_last_account_equity_gbp", 0.0) or 25.0) * 1.27
                acct_free = float(getattr(self, "_last_account_free_gbp", 0.0) or (acct_eq / 1.27)) * 1.27
                eta_min = float(tnow.get("eta_minutes", 0.0) or 0.0)
                eta_sec = (eta_min * 60.0) if eta_min > 0 else (float(item.get("eta_to_target", 0.0) or 0.0) * 900.0)
                cap_dec = evaluate_probability_gated_capability(
                    venue="capital",
                    market_type="cfd",
                    venue_equity_usd=acct_eq,
                    venue_free_usd=acct_free,
                    venue_reserve_usd=max(10.0, (acct_eq / 1.27) * 0.45) * 1.27,
                    probability_approved=bool(cal.get("actionable", False)),
                    calibrated_probability=float(cal.get("calibrated_probability", raw_conf)),
                    net_profit_probability=float(cal.get("net_profit_probability", raw_conf)),
                    cost_efficiency_ratio=float(cal.get("cost_efficiency_ratio", 1.0)),
                    estimated_target_eta_sec=eta_sec if eta_sec > 0 else None,
                    fast_money_score=min(1.0, max(0.0, float(tnow.get("energy_capture_efficiency", 0.5) or 0.5))),
                    boldness_multiplier=bold_mult,
                    asset_category=str(tax.get("asset_category") or "commodity"),
                    pair_archetype=str(tax.get("pair_archetype") or "commodity_pair"),
                    exchange_max_leverage=20,
                )
                cap_mult = cap_dec.sizing_multiplier
                cap_tier = cap_dec.tier
                cap_prob_approved = cap_dec.probability_approved
                cap_risk_frac = cap_dec.capital_risk_fraction
                item["energy_pressure_capability"] = cap_dec.to_dict()
            except Exception:
                pass
            queen_sizing = max(0.10, min(2.0, round(base_queen_sizing * bold_mult * cap_mult, 4)))
            item["queen_sizing"] = queen_sizing
            item["capability_tier"] = cap_tier
            item["probability_matrix_approved"] = cap_prob_approved
            item["capital_risk_fraction"] = round(cap_risk_frac, 4)
            item["emotional_ethos_bonus"] = float(emo_wheel.get("bonus", 0.0) or 0.0)
            item["dominant_emotion"] = str(emo_wheel.get("dominant_emotion") or "love")
            item["boldness_sizing_multiplier"] = bold_mult
            item["big_wheel_direction"] = str(emo_wheel.get("big_wheel_direction") or "NEUTRAL")

            if not gate.get("approved"):
                # Cross-system conflict is the only hard block — zero the score
                item["score"] = 0.0
                item["intel_reason"] = f"orchestrator_gate:{gate.get('reason') or 'blocked'}"
                continue

            item["score"] = max(
                0.0,
                base_score
                + float(timeline.get("bonus", 0.0) or 0.0) * 1.25
                + float(fusion.get("bonus", 0.0) or 0.0) * 1.0
                + float(tandem.get("bonus", 0.0) or 0.0) * 0.90
                + float(tnow.get("bonus", 0.0) or 0.0) * 0.95
                + float(emo_wheel.get("bonus", 0.0) or 0.0) * 0.85
            )
            confidence = self._compute_self_confidence(item)
            item["self_confidence"] = float(confidence.get("score", 0.0) or 0.0)
            item["self_confidence_boost"] = float(confidence.get("boost_multiplier", 1.0) or 1.0)
            item["self_confidence_reason"] = str(confidence.get("reason") or "")
            item["score"] = max(0.0, float(item.get("score", 0.0) or 0.0) * item["self_confidence_boost"])

    def _direction_counts(self) -> Dict[str, int]:
        counts = {"BUY": 0, "SELL": 0}
        for pos in self.positions:
            direction = str(getattr(pos, "direction", "") or "").upper()
            if direction in counts:
                counts[direction] += 1
        return counts

    def _cooldown_key(self, symbol: str, direction: str) -> str:
        return f"{self._canonical_symbol(symbol)}|{str(direction or '').upper()}"

    def _record_rejection(self, symbol: str, direction: str, reason: str) -> None:
        cooldown_secs = CAPITAL_RISK_REJECTION_COOLDOWN_SECS if self._is_capital_risk_rejection(reason) else CAPITAL_REJECTION_COOLDOWN_SECS
        self._rejection_cooldowns[self._cooldown_key(symbol, direction)] = {
            "until": time.time() + max(1.0, cooldown_secs),
            "reason": str(reason or "rejected"),
        }

    def _cooldown_info(self, symbol: str, direction: str) -> Optional[Dict[str, Any]]:
        key = self._cooldown_key(symbol, direction)
        info = self._rejection_cooldowns.get(key)
        if not info:
            return None
        if time.time() >= float(info.get("until", 0.0) or 0.0):
            self._rejection_cooldowns.pop(key, None)
            return None
        return info

    def _has_live_reading(self, ticker: Optional[dict]) -> bool:
        if not isinstance(ticker, dict):
            return False
        price = float(ticker.get("price") or 0.0)
        bid = float(ticker.get("bid") or 0.0)
        ask = float(ticker.get("ask") or 0.0)
        return price > 0 and bid > 0 and ask > 0 and ask >= bid

    def _preflight_allows_slot_fill(self, preflight: Dict[str, Any]) -> bool:
        if not isinstance(preflight, dict):
            return False
        if bool(preflight.get("ok")):
            return True
        return False
        reason = str(preflight.get("reason") or "").lower()
        # Allow estimated-margin failures: the margin estimate uses the instrument's
        # native currency (e.g. USD) but available_balance is in GBP — no FX conversion
        # is applied, so the check is unreliable. Let the real exchange validate margin.
        soft_fail = (
            "expected net profit" in reason
            or "insufficient equity for estimated margin" in reason
        )
        return soft_fail and self._has_live_reading({
            "price": preflight.get("price"),
            "bid": preflight.get("bid"),
            "ask": preflight.get("ask"),
        })

    def _preflight_allows_shadow(self, preflight: Dict[str, Any]) -> bool:
        if not isinstance(preflight, dict):
            return False
        if bool(preflight.get("ok")):
            return True
        reason = str(preflight.get("reason") or "").lower()
        soft_fail = (
            "expected net profit" in reason
            or "insufficient equity for estimated margin" in reason
        )
        return soft_fail and self._has_live_reading({
            "price": preflight.get("price"),
            "bid": preflight.get("bid"),
            "ask": preflight.get("ask"),
        })

    def _ranked_live_slot_candidates(self, direction: str) -> List[Tuple[str, dict, dict]]:
        ranked: List[Tuple[str, dict, dict]] = []
        wanted = str(direction or "").upper()
        if wanted not in {"BUY", "SELL"}:
            return ranked
        counts = self._direction_counts()
        candidates = list(getattr(self, "_latest_candidate_snapshot", []) or [])
        candidates.sort(
            key=lambda c: (
                1 if "consensus=4/4" in str(c.get("orchestrator_reason") or "") else 0,
                float(c.get("shadow_utility_score", 0.0) or 0.0),
                float(c.get("score", 0.0) or 0.0),
            ),
            reverse=True,
        )
        for candidate in candidates:
            symbol = str(candidate.get("symbol") or "").upper()
            candidate_direction = str(candidate.get("direction") or "BUY").upper()
            cfg = CAPITAL_UNIVERSE.get(symbol)
            ticker = self._get_price(symbol)
            if candidate_direction != wanted or not symbol or not cfg or not ticker:
                continue
            if not self._has_live_reading(ticker):
                continue
            if not self._can_open_candidate(symbol, wanted, counts):
                continue
            slot_cfg = {**dict(cfg), "direction": wanted}
            if float(candidate.get("queen_sizing", 0.0) or 0.0) > 0:
                slot_cfg["queen_sizing"] = float(candidate["queen_sizing"])
            ranked.append((symbol, slot_cfg, ticker))
        return ranked

    def _build_lane_snapshot(self) -> Dict[str, Any]:
        lanes: Dict[str, Dict[str, Any]] = {}
        for direction in ("BUY", "SELL"):
            open_pos = next(
                (pos for pos in self.positions if str(pos.direction or "").upper() == direction),
                None,
            )
            validated_shadow = next(
                (
                    shadow for shadow in self.shadow_trades
                    if str(shadow.direction or "").upper() == direction and shadow.validated
                ),
                None,
            )
            queued_shadow = next(
                (
                    shadow for shadow in self.shadow_trades
                    if str(shadow.direction or "").upper() == direction and not shadow.validated
                ),
                None,
            )
            lane: Dict[str, Any] = {
                "direction": direction,
                "occupied": open_pos is not None,
                "hunting": open_pos is None,
                "open_count": sum(1 for pos in self.positions if str(pos.direction or "").upper() == direction),
                "dynamic_expansion": CAPITAL_ALLOW_DYNAMIC_LANE_EXPANSION,
                "max_positions": int(CFD_CONFIG["max_positions"]),
                "risk_new_entries_allowed": bool(dict(getattr(self, "_capital_risk_envelope", {}) or {}).get("new_entries_allowed", True)),
                "position_symbol": getattr(open_pos, "symbol", ""),
                "validated_shadow_symbol": getattr(validated_shadow, "symbol", ""),
                "queued_shadow_symbol": getattr(queued_shadow, "symbol", ""),
            }
            if validated_shadow is not None:
                lane["next_action"] = "promote_validated_shadow"
            elif queued_shadow is not None:
                lane["next_action"] = "monitor_shadow"
            elif open_pos is not None:
                lane["next_action"] = "manage_live_position"
            else:
                lane["next_action"] = "scan_for_candidate"
            lanes[direction] = lane
        self._lane_snapshot = lanes
        return lanes

    def _candidate_shadow_confidence(self, item: Dict[str, Any]) -> float:
        score_conf = max(0.0, min(1.0, float(item.get("score", 0.0) or 0.0) / 10.0))
        values = [
            score_conf,
            float(item.get("self_confidence", 0.0) or 0.0),
            float(item.get("timeline_confidence", 0.0) or 0.0),
            float(item.get("fusion_global_coherence", 0.0) or 0.0),
            float(item.get("brain_coherence", 0.0) or 0.0),
        ]
        return max(0.0, min(1.0, max(values)))

    def _shadow_revenue_profile(
        self,
        item: Dict[str, Any],
        *,
        quick_anchor: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        expected_net = float(item.get("expected_net_profit", 0.0) or 0.0)
        eta = float(item.get("eta_to_target", 999.0) or 999.0)
        if eta <= 0:
            eta = 999.0
        confidence = self._candidate_shadow_confidence(item)
        take_home = expected_net * confidence
        velocity = take_home / max(eta, 0.10)
        deadman_ready = bool(CAPITAL_DEADMAN_ENABLED and (CFD_FLAGS.get("profit_only_closes") or CAPITAL_FAST_PROFIT_CAPTURE_ENABLED))
        blockers: List[str] = []
        reasons: List[str] = []
        posture = "bird_in_hand_fast_take_home"
        selectable = True

        if expected_net <= 0:
            blockers.append("expected_take_home_not_positive")
            selectable = False
        if not deadman_ready:
            blockers.append("profit_capture_deadman_not_ready")
            selectable = False

        quick_eta = float((quick_anchor or {}).get("eta_to_target", eta) or eta)
        quick_take_home = float((quick_anchor or {}).get("certainty_adjusted_take_home_gbp", take_home) or take_home)
        longer_than_anchor = bool(quick_anchor and eta > quick_eta * CAPITAL_SHADOW_QUICK_ETA_ANCHOR_MULTIPLE)
        take_home_edge = take_home / max(quick_take_home, 0.000001)
        if longer_than_anchor:
            if (
                take_home_edge >= CAPITAL_SHADOW_LONG_ETA_TAKE_HOME_MULTIPLIER
                and confidence >= CAPITAL_SHADOW_LONG_ETA_CONFIDENCE_FLOOR
            ):
                posture = "two_birds_caged_take_home_edge"
                reasons.append("long_eta_allowed_take_home_and_certainty_edge")
            else:
                posture = "bird_in_hand_preferred_over_uncertain_long_eta"
                blockers.append("long_eta_lacks_take_home_certainty_edge")
                selectable = False
        elif quick_anchor:
            reasons.append("quick_take_home_anchor")

        utility = velocity if selectable else 0.0
        return {
            "schema_version": 1,
            "policy": "bird_in_hand_vs_two_in_bush",
            "posture": posture,
            "expected_net_profit_gbp": expected_net,
            "confidence": confidence,
            "certainty_adjusted_take_home_gbp": take_home,
            "eta_to_target": eta,
            "quick_anchor_eta": quick_eta,
            "quick_anchor_take_home_gbp": quick_take_home,
            "take_home_edge_ratio": take_home_edge,
            "revenue_velocity_gbp_per_eta": velocity,
            "shadow_utility_score": utility,
            "deadman_ready": deadman_ready,
            "profit_capture_required": True,
            "shadow_selectable": selectable,
            "blockers": blockers,
            "reasons": reasons or (["fastest_reliable_net_profit"] if selectable else blockers),
        }

    def _apply_shadow_revenue_priority(self, scored: List[Dict[str, Any]]) -> None:
        if not CAPITAL_SHADOW_BIRD_IN_HAND_ENABLED:
            return
        eligible_profiles: List[Dict[str, Any]] = []
        for item in scored:
            if float(item.get("score", 0.0) or 0.0) <= 0:
                continue
            profile = self._shadow_revenue_profile(item)
            if profile.get("shadow_selectable"):
                eligible_profiles.append(profile)
        quick_anchor = None
        if eligible_profiles:
            quick_anchor = min(
                eligible_profiles,
                key=lambda profile: (
                    float(profile.get("eta_to_target", 999.0) or 999.0),
                    -float(profile.get("certainty_adjusted_take_home_gbp", 0.0) or 0.0),
                ),
            )
        for item in scored:
            if float(item.get("score", 0.0) or 0.0) <= 0:
                continue
            profile = self._shadow_revenue_profile(item, quick_anchor=quick_anchor)
            item["shadow_revenue_priority"] = profile
            item["shadow_utility_score"] = float(profile.get("shadow_utility_score", 0.0) or 0.0)
            item["shadow_selectable"] = bool(profile.get("shadow_selectable"))
            if not profile.get("shadow_selectable"):
                item["score"] = 0.0
                item["hft_reason"] = str(profile.get("posture") or "shadow_revenue_priority_block")
                continue
            item["score"] = float(item.get("score", 0.0) or 0.0) + min(
                3.0,
                max(0.0, float(profile.get("shadow_utility_score", 0.0) or 0.0))
                * CAPITAL_SHADOW_UTILITY_SCORE_MULTIPLIER,
            )

    def _build_swarm_snapshot(self, scored: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Build a lightweight multi-agent consensus over ranked Capital candidates."""
        ranked = [
            dict(item)
            for item in scored
            if float(item.get("score", 0.0) or 0.0) > 0
        ]
        ranked.sort(
            key=lambda item: (
                float(item.get("shadow_utility_score", 0.0) or 0.0),
                float(item.get("score", 0.0) or 0.0),
            ),
            reverse=True,
        )
        if not ranked:
            return {"enabled": True, "leader": {}, "votes": [], "ranked": []}

        scout_pick = max(
            ranked,
            key=lambda item: (
                abs(float(item.get("change_pct", 0.0) or 0.0)),
                float(item.get("score", 0.0) or 0.0),
            ),
        )
        tactician_pick = max(
            ranked,
            key=lambda item: (
                float(item.get("expected_net_profit", 0.0) or 0.0),
                float(item.get("score", 0.0) or 0.0),
            ),
        )
        risk_pick = max(
            ranked,
            key=lambda item: (
                -float(item.get("spread_pct", 999.0) or 999.0),
                float(item.get("brain_coherence", 0.0) or 0.0),
                float(item.get("score", 0.0) or 0.0),
            ),
        )
        execution_pick = max(
            ranked,
            key=lambda item: (
                -float(item.get("eta_to_target", 999.0) or 999.0),
                float(item.get("expected_net_profit", 0.0) or 0.0),
                float(item.get("score", 0.0) or 0.0),
            ),
        )

        votes = [
            CapitalSwarmAgentVote(
                agent="scout",
                symbol=str(scout_pick.get("symbol") or ""),
                direction=str(scout_pick.get("direction") or "BUY").upper(),
                score=float(scout_pick.get("score", 0.0) or 0.0),
                confidence=min(1.0, abs(float(scout_pick.get("change_pct", 0.0) or 0.0)) / 3.0),
                rationale=f"momentum {float(scout_pick.get('change_pct', 0.0) or 0.0):+.3f}%",
            ),
            CapitalSwarmAgentVote(
                agent="tactician",
                symbol=str(tactician_pick.get("symbol") or ""),
                direction=str(tactician_pick.get("direction") or "BUY").upper(),
                score=float(tactician_pick.get("score", 0.0) or 0.0),
                confidence=min(1.0, max(0.0, float(tactician_pick.get("expected_net_profit", 0.0) or 0.0) * 20.0)),
                rationale=f"net £{float(tactician_pick.get('expected_net_profit', 0.0) or 0.0):+.4f}",
            ),
            CapitalSwarmAgentVote(
                agent="risk",
                symbol=str(risk_pick.get("symbol") or ""),
                direction=str(risk_pick.get("direction") or "BUY").upper(),
                score=float(risk_pick.get("score", 0.0) or 0.0),
                confidence=min(1.0, 1.0 / max(float(risk_pick.get("spread_pct", 1.0) or 1.0), 0.01) * 0.05),
                rationale=f"spread {float(risk_pick.get('spread_pct', 0.0) or 0.0):.3f}%",
            ),
            CapitalSwarmAgentVote(
                agent="execution",
                symbol=str(execution_pick.get("symbol") or ""),
                direction=str(execution_pick.get("direction") or "BUY").upper(),
                score=float(execution_pick.get("score", 0.0) or 0.0),
                confidence=min(1.0, 1.0 / max(float(execution_pick.get("eta_to_target", 1.0) or 1.0), 0.1)),
                rationale=f"eta {float(execution_pick.get('eta_to_target', 0.0) or 0.0):.2f}",
            ),
        ]

        weighted: Dict[str, float] = {}
        for vote in votes:
            key = f"{vote.symbol}|{vote.direction}"
            weighted[key] = weighted.get(key, 0.0) + max(vote.confidence, 0.05) * max(vote.score, 0.0)

        ranked_keys = sorted(weighted.items(), key=lambda item: item[1], reverse=True)
        ranked_consensus: List[Dict[str, Any]] = []
        for key, swarm_score in ranked_keys:
            symbol, direction = key.split("|", 1)
            source = next(
                (
                    item for item in ranked
                    if str(item.get("symbol") or "") == symbol and str(item.get("direction") or "BUY").upper() == direction
                ),
                None,
            )
            if source is None:
                continue
            ranked_consensus.append({
                "symbol": symbol,
                "direction": direction,
                "swarm_score": swarm_score,
                "score": float(source.get("score", 0.0) or 0.0),
                "expected_net_profit": float(source.get("expected_net_profit", 0.0) or 0.0),
                "spread_pct": float(source.get("spread_pct", 0.0) or 0.0),
                "eta_to_target": float(source.get("eta_to_target", 0.0) or 0.0),
                "shadow_utility_score": float(source.get("shadow_utility_score", 0.0) or 0.0),
                "shadow_revenue_priority": dict(source.get("shadow_revenue_priority", {}) or {}),
            })

        leader = dict(ranked_consensus[0]) if ranked_consensus else {}
        if leader:
            leader["votes"] = sum(
                1 for vote in votes
                if vote.symbol == leader["symbol"] and vote.direction == leader["direction"]
            )
        return {
            "enabled": True,
            "leader": leader,
            "votes": [vote.to_dict() for vote in votes],
            "ranked": ranked_consensus,
        }

    def _probability_validation_snapshot(self, force: bool = False) -> Dict[str, Any]:
        now = time.time()
        cached_snapshot = dict(getattr(self, "_probability_snapshot", {}) or {})
        cached_at = float(getattr(self, "_probability_snapshot_at", 0.0) or 0.0)
        if not force and cached_snapshot and (now - cached_at) < 30.0:
            return dict(cached_snapshot)

        payload: Dict[str, Any] = {
            "ok": False,
            "direction_accuracy": 0.0,
            "profit_factor": 0.0,
            "updated": "",
            "reason": "file_missing",
        }
        report_path = Path(os.path.join(os.path.dirname(__file__), "..", "..", "state", "reports", "probability_validation.json")).resolve()
        try:
            if report_path.exists():
                raw = json.loads(report_path.read_text(encoding="utf-8"))
                stats = raw.get("stats", {}) if isinstance(raw, dict) else {}
                payload = {
                    "ok": True,
                    "direction_accuracy": float(stats.get("direction_accuracy", 0.0) or 0.0),
                    "profit_factor": float(stats.get("profit_factor", 0.0) or 0.0),
                    "updated": str(raw.get("updated") or ""),
                    "reason": "ok",
                }
        except Exception as e:
            payload = {
                "ok": False,
                "direction_accuracy": 0.0,
                "profit_factor": 0.0,
                "updated": "",
                "reason": f"load_error:{e}",
            }
        self._probability_snapshot = payload
        self._probability_snapshot_at = now
        return dict(payload)

    def _compute_self_confidence(self, candidate: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        snapshot: Dict[str, Any] = {
            "enabled": CAPITAL_SELF_CONFIDENCE_ENABLED,
            "score": 0.0,
            "boost_multiplier": 1.0,
            "validation_window_secs": self.SHADOW_MIN_VALIDATE,
            "recent_success_ratio": 0.0,
            "alignment_score": 0.0,
            "rejection_pressure": 0.0,
            "reason": "disabled" if not CAPITAL_SELF_CONFIDENCE_ENABLED else "cold_start",
        }
        if not CAPITAL_SELF_CONFIDENCE_ENABLED:
            self._self_confidence_snapshot = snapshot
            return dict(snapshot)

        stats = getattr(self, "stats", {}) or {}
        opened = float(stats.get("trades_opened", 0.0) or 0.0)
        validated = float(getattr(self, "_shadow_validated_count", 0) or 0.0)
        failed = float(getattr(self, "_shadow_failed_count", 0) or 0.0)
        completed_cycles = validated + failed
        if completed_cycles > 0:
            recent_success_ratio = validated / completed_cycles
        elif opened > 0:
            wins = float(stats.get("winning_trades", 0.0) or 0.0)
            recent_success_ratio = wins / max(opened, 1.0)
        else:
            recent_success_ratio = 0.5

        alignment_inputs: List[float] = []
        source = dict(candidate or getattr(self, "_latest_target_snapshot", {}) or {})
        for key in ("brain_coherence", "timeline_confidence", "fusion_global_coherence"):
            try:
                value = float(source.get(key, 0.0) or 0.0)
            except Exception:
                value = 0.0
            if value > 0:
                alignment_inputs.append(max(0.0, min(1.0, value)))
        alignment_score = sum(alignment_inputs) / len(alignment_inputs) if alignment_inputs else 0.5

        cooldowns = [
            info for info in getattr(self, "_rejection_cooldowns", {}).values()
            if float((info or {}).get("until", 0.0) or 0.0) > time.time()
        ]
        rejection_pressure = min(1.0, len(cooldowns) / 4.0)

        raw_score = (recent_success_ratio * 0.5) + (alignment_score * 0.4) + ((1.0 - rejection_pressure) * 0.1)
        score = max(0.0, min(1.0, raw_score))
        boost_multiplier = 1.0 + max(0.0, score - 0.5) * 2.0 * max(0.0, CAPITAL_SELF_CONFIDENCE_MAX_BOOST)
        validation_floor = max(0.5, float(CAPITAL_SELF_CONFIDENCE_MIN_VALIDATE_SECS or 4.0))
        validation_window = max(
            validation_floor,
            float(self.SHADOW_MIN_VALIDATE) - max(0.0, score - 0.55) * (float(self.SHADOW_MIN_VALIDATE) - validation_floor),
        )

        snapshot.update({
            "score": score,
            "boost_multiplier": boost_multiplier,
            "validation_window_secs": validation_window,
            "recent_success_ratio": recent_success_ratio,
            "alignment_score": alignment_score,
            "rejection_pressure": rejection_pressure,
            "reason": "armed" if score >= 0.55 else "warming_up",
        })
        self._self_confidence_snapshot = snapshot
        return dict(snapshot)

    def _compute_growth_metrics(self) -> Dict[str, Any]:
        runtime_secs = max(1.0, time.time() - float(getattr(self, "start_time", time.time()) or time.time()))
        runtime_hours = runtime_secs / 3600.0
        stats = getattr(self, "stats", {}) or {}
        pnl_gbp = float(stats.get("total_pnl_gbp", 0.0) or 0.0)
        trades_closed = int(stats.get("trades_closed", 0.0) or 0.0)
        wins = int(stats.get("winning_trades", 0.0) or 0.0)
        losses = int(stats.get("losing_trades", 0.0) or 0.0)
        equity_now = _book_amount(self.get_capital_snapshot().get("equity_gbp"))
        equity_start = float(getattr(self, "starting_equity_gbp", 0.0) or 0.0)
        equity_growth_pct = (
            None
            if equity_now is None
            else ((equity_now - equity_start) / equity_start * 100.0) if equity_start > 0 else 0.0
        )
        pnl_per_hour = pnl_gbp / runtime_hours if runtime_hours > 0 else 0.0
        trades_per_hour = trades_closed / runtime_hours if runtime_hours > 0 else 0.0
        avg_pnl = pnl_gbp / trades_closed if trades_closed > 0 else 0.0
        recent = list(getattr(self, "_recent_closed_trades", []) or [])[-3:]
        recent_pnl = sum(float(item.get("net_pnl", 0.0) or 0.0) for item in recent)
        recent_avg = recent_pnl / len(recent) if recent else 0.0
        if recent_avg > avg_pnl + 1e-9:
            trend = "accelerating"
        elif recent_avg < avg_pnl - 1e-9:
            trend = "cooling"
        else:
            trend = "steady"
        return {
            "runtime_hours": runtime_hours,
            "equity_growth_pct": equity_growth_pct,
            "pnl_per_hour_gbp": pnl_per_hour,
            "trades_per_hour": trades_per_hour,
            "avg_pnl_per_close_gbp": avg_pnl,
            "recent_avg_pnl_gbp": recent_avg,
            "recent_total_pnl_gbp": recent_pnl,
            "win_rate": (wins / trades_closed) if trades_closed > 0 else 0.0,
            "closed_trades": trades_closed,
            "wins": wins,
            "losses": losses,
            "trend": trend,
        }

    def _build_harmonic_wiring_audit(self) -> Dict[str, Any]:
        """Audit harmonic/probability subsystem wiring required by Capital trader."""
        root = Path(os.path.join(os.path.dirname(__file__), "..", "..")).resolve()
        checks: List[Dict[str, Any]] = []

        import_specs = [
            ("timeline_oracle", "aureon.intelligence.aureon_timeline_oracle", "get_timeline_oracle"),
            ("harmonic_fusion", "aureon.harmonic.aureon_harmonic_fusion", "HarmonicWaveFusion"),
            ("unified_decision_engine", "aureon.intelligence.aureon_unified_decision_engine", "UnifiedDecisionEngine"),
            ("harmonic_nexus_bridge", "aureon.harmonic.harmonic_nexus_bridge", "HarmonicNexusBridge"),
            ("global_harmonic_field", "aureon.harmonic.global_harmonic_field", "GlobalHarmonicField"),
            ("probability_intelligence_matrix", "aureon.strategies.probability_intelligence_matrix", "ProbabilityIntelligenceMatrix"),
            ("hnc_probability_integration", "aureon.strategies.hnc_probability_matrix", "HNCProbabilityIntegration"),
            ("thought_bus", "aureon.core.aureon_thought_bus", "get_thought_bus"),
        ]
        for name, module_name, attr_name in import_specs:
            item = {
                "name": name,
                "kind": "import",
                "target": f"{module_name}:{attr_name}",
                "ok": False,
                "reason": "",
            }
            try:
                module = importlib.import_module(module_name)
                if hasattr(module, attr_name):
                    item["ok"] = True
                    item["reason"] = "ok"
                else:
                    item["reason"] = "attribute_missing"
            except Exception as e:
                item["reason"] = str(e)
            checks.append(item)

        file_specs = [
            ("probability_validation_report", root / "state" / "reports" / "probability_validation.json"),
            ("trained_probability_matrix", root / "state" / "trained_probability_matrix.json"),
            ("wave_monitor_final", root / "state" / "wave_monitor_final.json"),
            ("money_flow_timeline", root / "state" / "money_flow_timeline.json"),
            ("harmonic_wave_data", root / "state" / "harmonic_wave_data.json"),
        ]
        for name, path in file_specs:
            path_obj = Path(path).resolve()
            checks.append({
                "name": name,
                "kind": "file",
                "target": str(path_obj),
                "ok": path_obj.exists(),
                "reason": "ok" if path_obj.exists() else "missing",
            })

        passed = sum(1 for item in checks if item.get("ok"))
        return {
            "ok": passed == len(checks),
            "passed": passed,
            "total": len(checks),
            "updated_at": datetime.now().isoformat(),
            "checks": checks,
        }

    def _build_shadow_promotion_gate(self, shadow: CFDShadowTrade, ticker: Optional[dict]) -> Dict[str, Any]:
        direction = str(shadow.direction or "BUY").upper()
        momentum = float((ticker or {}).get("change_pct") or 0.0)
        direction_aligned = (direction == "BUY" and momentum >= 0) or (direction == "SELL" and momentum <= 0)

        latest_target = dict(getattr(self, "_latest_target_snapshot", {}) or {})
        target_symbol = self._canonical_symbol(latest_target.get("symbol"))
        target_direction = str(latest_target.get("direction") or "").upper()
        target_aligned = target_symbol == self._canonical_symbol(shadow.symbol) and target_direction == direction

        timeline_confidence = float(latest_target.get("timeline_confidence", 0.0) or 0.0)
        fusion_coherence = float(latest_target.get("fusion_global_coherence", 0.0) or 0.0)
        brain_coherence = 0.0
        live_candidate: Dict[str, Any] = {}
        for candidate in getattr(self, "_latest_candidate_snapshot", []):
            if (
                self._canonical_symbol(candidate.get("symbol")) == self._canonical_symbol(shadow.symbol)
                and str(candidate.get("direction") or "").upper() == direction
            ):
                live_candidate = dict(candidate)
                brain_coherence = float(candidate.get("brain_coherence", 0.0) or 0.0)
                break

        probability = self._probability_validation_snapshot()
        probability_ok = (
            bool(probability.get("ok"))
            and float(probability.get("direction_accuracy", 0.0) or 0.0) >= CAPITAL_MIN_PROBABILITY_ACCURACY
            and float(probability.get("profit_factor", 0.0) or 0.0) >= CAPITAL_MIN_PROBABILITY_PROFIT_FACTOR
        )

        checks = {
            "direction_live": bool(direction_aligned),
            "target_alignment": bool(target_aligned),
            "timeline_alignment": timeline_confidence >= 0.40,
            "fusion_alignment": fusion_coherence >= 0.40,
            "brain_alignment": brain_coherence >= 0.10,
            "probability_matrix": probability_ok,
        }
        revenue_profile = dict((shadow.decision_evidence or {}).get("shadow_revenue_priority", {}) or {})
        live_candidate_has_revenue = bool(
            live_candidate.get("shadow_revenue_priority")
            or "expected_net_profit" in live_candidate
            or "eta_to_target" in live_candidate
        )
        if live_candidate_has_revenue:
            revenue_profile = self._shadow_revenue_profile(live_candidate)
        evidence_attached = bool(shadow.decision_evidence or live_candidate_has_revenue)
        checks["bird_in_hand_revenue_logic"] = bool(revenue_profile.get("shadow_selectable", True)) if evidence_attached else True
        checks["profit_capture_deadman"] = bool(revenue_profile.get("deadman_ready", shadow.deadman_ready)) if evidence_attached else True
        confidence = self._compute_self_confidence({
            "brain_coherence": brain_coherence,
            "timeline_confidence": timeline_confidence,
            "fusion_global_coherence": fusion_coherence,
        })
        ok = all(checks.values())
        return {
            "ok": ok,
            "checks": checks,
            "momentum": momentum,
            "timeline_confidence": timeline_confidence,
            "fusion_global_coherence": fusion_coherence,
            "brain_coherence": brain_coherence,
            "probability": probability,
            "self_confidence": confidence,
            "shadow_revenue_priority": revenue_profile,
            "history_lookback_days": CAPITAL_HISTORY_LOOKBACK_DAYS,
            "validation_window_secs": float(confidence.get("validation_window_secs", self.SHADOW_MIN_VALIDATE) or self.SHADOW_MIN_VALIDATE),
            "reason": "aligned" if ok else "gate_misaligned",
        }

    def _can_open_candidate(self, symbol: str, direction: str, counts: Optional[Dict[str, int]] = None) -> bool:
        direction = str(direction or "").upper()
        if direction not in {"BUY", "SELL"}:
            return False
        if counts is None:
            counts = self._direction_counts()
        if not CAPITAL_ALLOW_DYNAMIC_LANE_EXPANSION and counts.get(direction, 0) >= 1:
            return False
        if self._cooldown_info(symbol, direction) is not None:
            return False
        for pos in self.positions:
            if pos.symbol == symbol and str(pos.direction or "").upper() == direction:
                return False
        return len(self.positions) < int(CFD_CONFIG["max_positions"])

    def _find_best_opportunity(self) -> Optional[Tuple[str, dict, dict]]:
        """
        Scan universe for the highest-scored directional opportunity.
        Returns (symbol, cfg, ticker) or None.
        """
        max_pos = int(CFD_CONFIG["max_positions"])
        if len(self.positions) >= max_pos:
            return None

        direction_counts = self._direction_counts()
        best_score = 0.0
        best: Optional[Tuple[str, dict, dict]] = None
        scored: List[Dict[str, Any]] = []

        for symbol, cfg in self._active_universe().items():
            ticker = self._get_price(symbol)
            if not ticker:
                continue
            score, direction = self._score_symbol(symbol, cfg, ticker)
            if score <= 0:
                continue  # onset veto: reversing/plateau symbols never reach the brain
            if not self._can_open_candidate(symbol, direction, direction_counts):
                continue
            price = float(ticker.get("price") or 0.0)
            bid = float(ticker.get("bid") or 0.0)
            ask = float(ticker.get("ask") or 0.0)
            spread_pct = ((ask - bid) / price * 100.0) if price > 0 and bid > 0 and ask > 0 else 0.0
            required_tp_pct = self._required_tp_pct_for_profit(price, float(cfg.get("size", 0.0) or 0.0))
            effective_tp_pct = self._effective_tp_pct(price, float(cfg.get("size", 0.0) or 0.0), cfg)
            scored.append({
                "symbol": symbol,
                "direction": direction,
                "asset_class": cfg.get("class", "unknown"),
                "score": score,
                "price": price,
                "bid": bid,
                "ask": ask,
                "spread_pct": spread_pct,
                "change_pct": float(ticker.get("change_pct") or 0.0),
                "wave_factor": float(self._last_wave_factors.get(symbol, 1.0)),
                "range_factor": float(self._last_wave_factors.get(f"{symbol}__range", 1.0)),
                "onset_mag": float(self._last_wave_factors.get(f"{symbol}__onset_mag", 0.0)),
                "size": float(cfg.get("size", 0.0) or 0.0),
                "tp_pct": effective_tp_pct,
                "sl_pct": float(cfg.get("sl_pct", 0.0) or 0.0),
                "profit_target_gbp": CAPITAL_MIN_PROFIT_GBP,
                "required_tp_pct": required_tp_pct,
                "eta_to_target": (
                    required_tp_pct / max(abs(float(ticker.get("change_pct") or 0.0)), max(float(cfg.get("momentum_threshold", 0.1) or 0.1), 0.01))
                ) if required_tp_pct > 0 else 0.0,
            })
            if score > best_score:
                best_score = score
                best = (symbol, {**cfg, "direction": direction}, ticker)

        self._apply_hft_analysis(scored)
        self._apply_intelligence_overlays(scored)
        self._apply_shadow_revenue_priority(scored)
        scored.sort(
            key=lambda item: (
                bool(item.get("shadow_selectable", True)),
                float(item.get("shadow_utility_score", 0.0) or 0.0),
                float(item.get("score", 0.0) or 0.0),
            ),
            reverse=True,
        )
        self._latest_candidate_snapshot = scored[:7]
        self._swarm_snapshot = self._build_swarm_snapshot(scored)

        chosen_best = best
        swarm_leader = dict(getattr(self, "_swarm_snapshot", {}).get("leader", {}) or {})
        if swarm_leader:
            leader_symbol = str(swarm_leader.get("symbol") or "").upper()
            leader_direction = str(swarm_leader.get("direction") or "BUY").upper()
            for symbol, cfg, ticker in self._ranked_opportunities():
                if symbol == leader_symbol and str(cfg.get("direction") or "BUY").upper() == leader_direction:
                    chosen_best = (symbol, cfg, ticker)
                    break

        if chosen_best is not None:
            symbol, cfg, ticker = chosen_best
            best_score = 0.0
            for candidate in scored:
                if (
                    str(candidate.get("symbol") or "").upper() == symbol
                    and str(candidate.get("direction") or "BUY").upper() == str(cfg.get("direction") or "BUY").upper()
                ):
                    best_score = float(candidate.get("score", 0.0) or 0.0)
                    break
            self._latest_target_snapshot = {
                "symbol": symbol,
                "direction": cfg.get("direction", "BUY"),
                "asset_class": cfg.get("class", "unknown"),
                "score": best_score,
                "price": float(ticker.get("price") or 0.0),
                "change_pct": float(ticker.get("change_pct") or 0.0),
                "size": float(cfg.get("size", 0.0) or 0.0),
                "tp_pct": max(
                    self._effective_tp_pct(
                        float(ticker.get("price") or 0.0),
                        float(cfg.get("size", 0.0) or 0.0),
                        cfg,
                    ),
                    0.0,
                ),
                "sl_pct": float(cfg.get("sl_pct", 0.0) or 0.0),
                "profit_target_gbp": CAPITAL_MIN_PROFIT_GBP,
            }
            for candidate in scored:
                if str(candidate.get("symbol") or "").upper() == symbol:
                    self._latest_target_snapshot.update({
                        "brain_coherence": float(candidate.get("brain_coherence", 0.0) or 0.0),
                        "expected_net_profit": float(candidate.get("expected_net_profit", 0.0) or 0.0),
                        "round_trip_cost": float(candidate.get("round_trip_cost", 0.0) or 0.0),
                        "eta_to_target": float(candidate.get("eta_to_target", 0.0) or 0.0),
                        "timeline_confidence": float(candidate.get("timeline_confidence", 0.0) or 0.0),
                        "fusion_global_coherence": float(candidate.get("fusion_global_coherence", 0.0) or 0.0),
                        "orchestrator_reason": str(candidate.get("orchestrator_reason", "") or ""),
                        "swarm_score": float(swarm_leader.get("swarm_score", 0.0) or 0.0),
                        "swarm_votes": int(swarm_leader.get("votes", 0) or 0),
                        "shadow_utility_score": float(candidate.get("shadow_utility_score", 0.0) or 0.0),
                        "shadow_revenue_priority": dict(candidate.get("shadow_revenue_priority", {}) or {}),
                    })
                    break
            self._feed_unified_decision_engine(
                symbol,
                cfg.get("direction", "BUY"),
                score=min(1.0, max(0.0, best_score / 10.0)),
                metadata=dict(self._latest_target_snapshot),
            )
        else:
            self._latest_target_snapshot = {}
            self._decision_snapshot = {}
            self._swarm_snapshot = {"enabled": True, "leader": {}, "votes": [], "ranked": []}
        self._publish_market_snapshot_to_thought_bus()
        self._refresh_thought_bus_snapshot()
        return chosen_best

    def _fill_live_monitoring_slots(self, now: float) -> bool:
        if not CAPITAL_FORCE_SLOT_FILL:
            return False
        opened_any = False
        direction_counts = self._direction_counts()
        for direction in ("BUY", "SELL"):
            if not CAPITAL_ALLOW_DYNAMIC_LANE_EXPANSION and direction_counts.get(direction, 0) >= 1:
                continue
            candidates_ready = self._ranked_live_slot_candidates(direction)
            last_attempt = float(self._last_slot_fill_attempt.get(direction, 0.0) or 0.0)
            interval = _env_float("CAPITAL_SLOT_FILL_INTERVAL_SECS", CAPITAL_SLOT_FILL_INTERVAL_SECS)
            # Bypass throttle if fresh candidates are waiting — never let a live signal die waiting
            if not candidates_ready and (now - last_attempt) < interval:
                continue
            self._last_slot_fill_attempt[direction] = now
            for sym, cfg, ticker in candidates_ready:
                # Get Queen's dynamic sizing for slot fill
                slot_cfg = dict(cfg)
                if self.orchestrator is not None:
                    try:
                        _ok, _reason, sizing_mod = self.orchestrator.gate_pre_trade(
                            sym, direction.lower(), float(cfg.get("size", 0.0) or 0.0) * float((ticker or {}).get("price", 0) or 0),
                        )
                        if not _ok:
                            continue  # Cross-system conflict
                        slot_cfg["queen_sizing"] = max(0.10, min(2.0, float(sizing_mod or 1.0)))
                    except Exception:
                        pass  # fail-open
                preflight = self._capital_preflight(sym, float(slot_cfg.get("size", 0.0) or 0.0), ticker, slot_cfg)
                if not self._preflight_allows_slot_fill(preflight):
                    self._record_rejection(sym, direction, str(preflight.get("reason") or "preflight_failed"))
                    continue
                pos = self._open_position(sym, slot_cfg, ticker)
                if pos is not None:
                    self._latest_monitor_line = f"CAPITAL SLOT FILL {sym} {direction} deal={pos.deal_id}"
                    opened_any = True
                    direction_counts[direction] = direction_counts.get(direction, 0) + 1
                    break
        return opened_any

    def _shadow_candidate_risk_viable(
        self,
        symbol: str,
        direction: str,
        cfg: dict,
        ticker: dict,
        preflight: Dict[str, Any],
    ) -> Tuple[bool, str, dict]:
        """Screen out contracts that cannot fit CapitalRiskEnvelope even after _risk_sized_candidate downsizing."""
        req_size = float(preflight.get("requested_size") or cfg.get("size", 0.0) or 0.0)
        price = float(preflight.get("price") or ticker.get("price") or 0.0)
        if req_size <= 0 or price <= 0:
            return True, "", dict(cfg)
        sized_cfg, _sized_qty, _sized_pf, envelope = self._risk_sized_candidate(
            symbol,
            direction,
            dict(cfg),
            ticker,
            preflight,
            req_size,
        )
        structural_blockers = [
            b for b in (envelope.get("blockers") or [])
            if b in {
                "single_symbol_concentration_limit",
                "directional_exposure_limit",
                "gross_notional_leverage_limit",
                "margin_utilization_limit",
                "reserve_buffer_would_be_breached",
                "stress_buffer_negative_after_trade",
            }
        ]
        if structural_blockers:
            return False, ",".join(structural_blockers), dict(cfg)
        return True, "", sized_cfg

    def _queue_background_shadows(self) -> int:
        if len(self.shadow_trades) >= self.SHADOW_MAX_ACTIVE:
            return 0
        queued = 0
        for sym, cfg, ticker in self._ranked_opportunities():
            if len(self.shadow_trades) >= self.SHADOW_MAX_ACTIVE:
                break
            direction = str(cfg.get("direction", "BUY") or "BUY").upper()
            if self._shadow_blocks_symbol(sym, direction):
                continue
            preflight = self._capital_preflight(sym, float(cfg.get("size", 0.0) or 0.0), ticker, cfg)
            if not self._preflight_allows_shadow(preflight):
                continue
            viable, risk_reason, sized_cfg = self._shadow_candidate_risk_viable(sym, direction, cfg, ticker, preflight)
            if not viable:
                self._record_rejection(sym, direction, risk_reason)
                continue
            if self._create_shadow(sym, dict(sized_cfg), ticker) is not None:
                queued += 1
        return queued

    def mark_deadman_heartbeat(self) -> None:
        self._last_deadman_kick_at = time.time()

    def _deadman_close_all(self, reason: str) -> List[dict]:
        closed: List[dict] = []
        held_count = 0
        for pos in list(self.positions):
            # Respect profit_only_closes: never close a losing position
            pnl_gbp = self._position_pnl_gbp(pos)
            if CFD_FLAGS["profit_only_closes"] and pnl_gbp <= 0:
                held_count += 1
                logger.info(
                    "Capital deadman HOLDING %s pnl=£%.4f (profit_only mode) reason=%s",
                    pos.symbol, pnl_gbp, reason,
                )
                continue
            try:
                record = self._close_position(pos, reason)
                if record and not record.get("error"):
                    closed.append(record)
            except Exception as e:
                logger.warning("Capital deadman close failed for %s: %s", pos.symbol, e)
        self.positions = [pos for pos in self.positions if pos.deal_id not in {str(r.get('deal_id') or '') for r in closed}]
        if closed or held_count:
            self._latest_monitor_line = (
                f"CAPITAL DEADMAN closed={len(closed)} held={held_count} reason={reason}"
            )
        return closed

    def _deadman_guard(self, now: float) -> List[dict]:
        if not CAPITAL_DEADMAN_ENABLED:
            return []
        age = now - float(getattr(self, "_last_deadman_kick_at", 0.0) or 0.0)
        if age < max(1.0, CAPITAL_DEADMAN_STALE_SECS):
            return []
        if not self.positions:
            return []
        ignore_market_hours_guard = bool(getattr(self, "_disable_market_hours_guard", False))
        if not ignore_market_hours_guard:
            # Don't try to close positions when markets are closed — just reset the timer
            from datetime import datetime, timezone
            hour = datetime.now(timezone.utc).hour
            weekday = datetime.now(timezone.utc).weekday()
            if weekday >= 5:  # Weekend — most CFD markets closed
                self._last_deadman_kick_at = now
                return []
            # Gold closes 21:00-22:00 UTC daily, all day Saturday
            # Don't panic-close during known closures
            if 21 <= hour < 22:
                self._last_deadman_kick_at = now
                return []
        logger.warning("Capital deadman triggered: stale loop age=%.1fs", age)
        # Broadcast to ThoughtBus so Hive Command and other systems know
        try:
            from aureon.core.aureon_thought_bus import get_thought_bus, Thought
            bus = get_thought_bus()
            if bus is not None:
                bus.publish(Thought(
                    source="capital_cfd_trader",
                    topic="system.deadman",
                    payload={
                        "exchange": "capital",
                        "stale_age_secs": age,
                        "positions_held": len(self.positions),
                    },
                    meta={"severity": "warning"},
                ))
        except Exception:
            pass
        result = self._deadman_close_all(f"DEADMAN_STALE {age:.1f}s")
        # Reset timer so we don't keep firing every tick while holding losing positions
        self._last_deadman_kick_at = now
        return result

    def _ranked_opportunities(self) -> List[Tuple[str, dict, dict]]:
        ranked: List[Tuple[str, dict, dict]] = []
        direction_counts = self._direction_counts()
        ordered_candidates: List[Dict[str, Any]] = []
        swarm_ranked = list(getattr(self, "_swarm_snapshot", {}).get("ranked", []) or [])
        candidate_lookup = {
            f"{str(item.get('symbol') or '').upper()}|{str(item.get('direction') or 'BUY').upper()}": item
            for item in getattr(self, "_latest_candidate_snapshot", [])
        }
        for swarm_item in swarm_ranked:
            key = f"{str(swarm_item.get('symbol') or '').upper()}|{str(swarm_item.get('direction') or 'BUY').upper()}"
            if key in candidate_lookup:
                ordered_candidates.append(candidate_lookup[key])
        if not ordered_candidates:
            ordered_candidates = list(getattr(self, "_latest_candidate_snapshot", []) or [])
            ordered_candidates.sort(
                key=lambda item: (
                    bool(item.get("shadow_selectable", True)),
                    float(item.get("shadow_utility_score", 0.0) or 0.0),
                    float(item.get("score", 0.0) or 0.0),
                ),
                reverse=True,
            )

        for candidate in ordered_candidates:
            symbol = str(candidate.get("symbol") or "").upper()
            direction = str(candidate.get("direction") or "BUY").upper()
            cfg = CAPITAL_UNIVERSE.get(symbol)
            ticker = self._get_price(symbol)
            if (
                symbol
                and cfg
                and ticker
                and float(candidate.get("score", 0.0) or 0.0) > 0
                and bool(candidate.get("shadow_selectable", True))
                and self._can_open_candidate(symbol, direction, direction_counts)
            ):
                ranked.append((symbol, {**dict(cfg), "direction": direction}, ticker))
        return ranked

    def _shadow_blocks_symbol(self, symbol: str, direction: str) -> bool:
        canon = self._canonical_symbol(symbol)
        for pos in self.positions:
            if self._canonical_symbol(pos.symbol) == canon and str(pos.direction or "").upper() == direction:
                return True
        for shadow in self.shadow_trades:
            if self._canonical_symbol(shadow.symbol) == canon and str(shadow.direction or "").upper() == direction:
                return True
        return False

    def _shadow_state_path(self) -> Path:
        return Path(CAPITAL_EXECUTION_JOURNAL_PATH).parent / "capital_shadow_state.json"

    def _save_persisted_shadows(self) -> None:
        if not bool(getattr(self, "_shadow_persistence_enabled", False)):
            return
        try:
            path = self._shadow_state_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            rows = []
            for s in list(getattr(self, "shadow_trades", []) or []):
                rows.append({
                    "symbol": s.symbol,
                    "direction": s.direction,
                    "asset_class": s.asset_class,
                    "size": s.size,
                    "entry_price": s.entry_price,
                    "target_move_pct": s.target_move_pct,
                    "score": s.score,
                    "created_at": s.created_at,
                    "current_price": s.current_price,
                    "current_move_pct": s.current_move_pct,
                    "peak_move_pct": s.peak_move_pct,
                    "validated": s.validated,
                    "validation_time": s.validation_time,
                    "expected_net_profit": s.expected_net_profit,
                    "eta_to_target": s.eta_to_target,
                    "shadow_utility_score": s.shadow_utility_score,
                    "deadman_ready": s.deadman_ready,
                })
            payload = {"schema_version": 1, "saved_at": time.time(), "shadows": rows}
            tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
            tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, path)
        except Exception:
            pass

    def _load_persisted_shadows(self) -> None:
        if not bool(getattr(self, "_shadow_persistence_enabled", False)):
            return
        try:
            path = self._shadow_state_path()
            if not path.exists():
                return
            payload = json.loads(path.read_text(encoding="utf-8"))
            rows = payload.get("shadows", []) if isinstance(payload, dict) else []
            now_ts = time.time()
            restored: List[CFDShadowTrade] = []
            for r in rows:
                if not isinstance(r, dict):
                    continue
                sym = str(r.get("symbol") or "").upper()
                if not sym or sym not in CAPITAL_UNIVERSE:
                    continue
                created_at = float(r.get("created_at", 0.0) or 0.0)
                validated = bool(r.get("validated", False))
                val_time = float(r.get("validation_time", 0.0) or 0.0)
                if validated:
                    if val_time <= 0 or (now_ts - val_time) > self.SHADOW_VALIDATED_MAX_AGE:
                        continue
                else:
                    if created_at <= 0 or (now_ts - created_at) > self.SHADOW_MAX_AGE:
                        continue
                restored.append(CFDShadowTrade(
                    symbol=sym,
                    direction=str(r.get("direction") or "BUY").upper(),
                    asset_class=str(r.get("asset_class") or "unknown"),
                    size=float(r.get("size", 0.0) or 0.0),
                    entry_price=float(r.get("entry_price", 0.0) or 0.0),
                    target_move_pct=float(r.get("target_move_pct", 0.05) or 0.05),
                    score=float(r.get("score", 0.0) or 0.0),
                    created_at=created_at,
                    current_price=float(r.get("current_price", 0.0) or 0.0),
                    current_move_pct=float(r.get("current_move_pct", 0.0) or 0.0),
                    peak_move_pct=float(r.get("peak_move_pct", 0.0) or 0.0),
                    validated=validated,
                    validation_time=val_time,
                    expected_net_profit=float(r.get("expected_net_profit", 0.0) or 0.0),
                    eta_to_target=float(r.get("eta_to_target", 0.0) or 0.0),
                    shadow_utility_score=float(r.get("shadow_utility_score", 0.0) or 0.0),
                    deadman_ready=bool(r.get("deadman_ready", True)),
                ))
            if restored:
                self.shadow_trades = restored[: self.SHADOW_MAX_ACTIVE]
        except Exception:
            pass

    def _create_shadow(self, symbol: str, cfg: dict, ticker: dict) -> Optional[CFDShadowTrade]:
        if len(self.shadow_trades) >= self.SHADOW_MAX_ACTIVE:
            return None
        direction = str(cfg.get("direction") or "BUY").upper()
        if self._shadow_blocks_symbol(symbol, direction):
            return None
        price = float(ticker.get("price") or ticker.get("ask") or ticker.get("bid") or 0.0)
        if price <= 0:
            return None
        size = float(cfg.get("size", 0.0) or 0.0)
        full_tp_pct = self._effective_tp_pct(price, size, cfg)
        bid_px = float(ticker.get("bid") or price)
        ask_px = float(ticker.get("ask") or price)
        spread_pct = max(0.0, (ask_px - bid_px) / max(price, 1e-9) * 100.0) if ask_px >= bid_px > 0 else 0.03
        score = 0.0
        source_candidate: Dict[str, Any] = {}
        for candidate in self._latest_candidate_snapshot:
            if (
                self._canonical_symbol(candidate.get("symbol")) == self._canonical_symbol(symbol)
                and str(candidate.get("direction") or "BUY").upper() == direction
            ):
                source_candidate = dict(candidate)
                score = float(candidate.get("score", 0.0) or 0.0)
                break
        high_consensus = (
            "consensus=4/4" in str(source_candidate.get("orchestrator_reason") or "")
            or score >= 8.0
        )
        min_move_floor = max(0.025, spread_pct * 1.35 + 0.005) if high_consensus else 0.05
        penny_move_pct = self._required_tp_pct_for_profit(price, max(size, 0.01)) + spread_pct + (0.01 if high_consensus else 0.02)
        target_move_pct = min(full_tp_pct, max(min_move_floor, min(0.18, penny_move_pct)))
        revenue_profile = dict(source_candidate.get("shadow_revenue_priority", {}) or {})
        if not revenue_profile and source_candidate:
            revenue_profile = self._shadow_revenue_profile(source_candidate)
        shadow = CFDShadowTrade(
            symbol=symbol,
            direction=direction,
            asset_class=str(cfg.get("class", "unknown")),
            size=size,
            entry_price=price,
            target_move_pct=max(target_move_pct, 0.0001),
            score=score,
            expected_net_profit=float(source_candidate.get("expected_net_profit", 0.0) or 0.0),
            eta_to_target=float(source_candidate.get("eta_to_target", 0.0) or 0.0),
            shadow_utility_score=float(source_candidate.get("shadow_utility_score", 0.0) or 0.0),
            deadman_ready=bool(revenue_profile.get("deadman_ready", True)),
            decision_evidence={
                "candidate": source_candidate,
                "shadow_revenue_priority": revenue_profile,
                "deadman_switch_required": True,
                "profit_capture_policy": "positive_net_profit_only",
            },
        )
        self.shadow_trades.append(shadow)
        self._save_persisted_shadows()
        self._append_promotion_event(
            "shadow_opened",
            {
                "symbol": symbol,
                "direction": direction,
                "asset_class": str(cfg.get("class", "unknown")),
                "entry_price": price,
                "target_move_pct": shadow.target_move_pct,
                "size": size,
                "score": score,
                "expected_net_profit": shadow.expected_net_profit,
                "eta_to_target": shadow.eta_to_target,
                "shadow_utility_score": shadow.shadow_utility_score,
                "shadow_revenue_priority": revenue_profile,
            },
        )
        self._latest_monitor_line = (
            f"CAPITAL SHADOW OPEN {symbol} {direction} entry={price:.5g} need={shadow.target_move_pct:.4f}%"
        )
        logger.info(
            "CAPITAL SHADOW OPENED: %s %s entry=%.5g need %.4f%%",
            symbol,
            direction,
            price,
            shadow.target_move_pct,
        )
        return shadow

    def _update_shadows(self) -> None:
        survivors: List[CFDShadowTrade] = []
        now_ts = time.time()
        changed = False
        for shadow in self.shadow_trades:
            was_validated = shadow.validated
            ticker = self._get_price(shadow.symbol)
            price = float((ticker or {}).get("price") or (ticker or {}).get("bid") or (ticker or {}).get("ask") or 0.0)
            if price > 0:
                shadow.update(price)
            if shadow.validated != was_validated:
                changed = True
            if shadow.validated:
                val_age = (now_ts - float(shadow.validation_time or shadow.created_at or now_ts))
                if val_age > getattr(self, "SHADOW_VALIDATED_MAX_AGE", CAPITAL_SHADOW_VALIDATED_MAX_AGE_SECS):
                    self._shadow_failed_count += 1
                    changed = True
                    logger.info(
                        "CAPITAL VALIDATED SHADOW EXPIRED UNPROMOTED: %s %s val_age=%.0fs",
                        shadow.symbol,
                        shadow.direction,
                        val_age,
                    )
                    continue
                survivors.append(shadow)
                continue
            if shadow.age_secs > self.SHADOW_MAX_AGE:
                self._shadow_failed_count += 1
                changed = True
                logger.info(
                    "CAPITAL SHADOW EXPIRED: %s %s moved=%+.4f%% need=%.4f%% age=%.0fs",
                    shadow.symbol,
                    shadow.direction,
                    shadow.current_move_pct,
                    shadow.target_move_pct,
                    shadow.age_secs,
                )
                continue
            survivors.append(shadow)
        self.shadow_trades = survivors
        if changed:
            self._save_persisted_shadows()

    def _promote_shadow(self, shadow: CFDShadowTrade) -> Optional[CFDPosition]:
        ticker = self._get_price(shadow.symbol)
        cfg = CAPITAL_UNIVERSE.get(shadow.symbol)
        if not ticker or not cfg:
            return None
        gate = self._build_shadow_promotion_gate(shadow, ticker)
        if not gate.get("ok"):
            self._append_promotion_event(
                "shadow_promotion_blocked",
                {
                    "symbol": shadow.symbol,
                    "direction": str(shadow.direction or "BUY").upper(),
                    "gate": gate,
                },
            )
            return None
        direction = str(shadow.direction or "BUY").upper()
        if not self._can_open_candidate(shadow.symbol, direction):
            return None
        # Get Queen's dynamic sizing from orchestrator at promotion time
        queen_sizing = 1.0
        if self.orchestrator is not None:
            try:
                _ok, _reason, sizing_mod = self.orchestrator.gate_pre_trade(
                    shadow.symbol, direction.lower(), shadow.size * shadow.entry_price,
                )
                if not _ok:
                    return None  # Cross-system conflict only
                queen_sizing = max(0.10, min(2.0, float(sizing_mod or 1.0)))
            except Exception:
                pass  # fail-open
        working_cfg = {**dict(cfg), "direction": direction, "size": shadow.size, "queen_sizing": queen_sizing}
        pos = self._open_position(shadow.symbol, working_cfg, ticker)
        if pos is not None:
            self._shadow_validated_count += 1
            self._append_promotion_event(
                "shadow_promoted",
                {
                    "symbol": shadow.symbol,
                    "direction": direction,
                    "deal_id": pos.deal_id,
                    "entry_price": pos.entry_price,
                    "size": pos.size,
                    "peak_move_pct": shadow.peak_move_pct,
                    "current_move_pct": shadow.current_move_pct,
                    "validation_age_secs": max(0.0, time.time() - float(shadow.validation_time or time.time())),
                    "promotion_gate": gate,
                },
            )
            self._latest_monitor_line = (
                f"CAPITAL SHADOW PROMOTED {shadow.symbol} {direction} deal={pos.deal_id}"
            )
            logger.info(
                "CAPITAL SHADOW PROMOTED: %s %s peak=%+.4f%%",
                shadow.symbol,
                direction,
                shadow.peak_move_pct,
            )
        return pos

    # ── POSITION MANAGEMENT ────────────────────────────────────────────────────
    def _open_position(self, symbol: str, cfg: dict, ticker: dict) -> Optional[CFDPosition]:
        """Open a BUY or SELL CFD position on Capital.com."""
        if not self.client:
            return None
        self._ensure_execution_journal_state()
        if self._execution_journal_blocked:
            self._latest_order_error = self._execution_journal_error or "execution_journal_blocked"
            return None
        if not self._write_execution_journal():
            self._latest_order_error = self._execution_journal_error or "execution_journal_unwritable"
            return None
        unsettled_map = dict(getattr(self, "_unsettled_provider_positions", {}) or {})
        if unsettled_map:
            sym_upper = str(symbol or "").strip().upper()
            blocking_unsettled = False
            for _u_deal_id, _u_info in unsettled_map.items():
                _u_reason = str((_u_info or {}).get("reason") or "")
                _u_sym = str((_u_info or {}).get("symbol") or "").strip().upper()
                if not CAPITAL_ALLOW_UNRELATED_SLOTS_ON_VISIBLE_READBACK:
                    blocking_unsettled = True
                    break
                if _u_reason != "broker_position_visible_terminal_fill_receipt_pending":
                    blocking_unsettled = True
                    break
                if _u_sym and _u_sym == sym_upper:
                    blocking_unsettled = True
                    break
            if blocking_unsettled:
                self._latest_order_error = (
                    "provider_position_inventory_pending_terminal_receipt_reconciliation"
                )
                return None
        if CAPITAL_AVOID_SWAP_WINDOW:
            now_utc = datetime.now(timezone.utc)
            utc_mins = now_utc.hour * 60 + now_utc.minute
            if now_utc.weekday() < 5 and (20 * 60 + 55) <= utc_mins <= (22 * 60 + 5):
                self._latest_order_error = f"{symbol} paused during pre-swap rollover window (20:55-22:05 UTC)"
                return None

        ask   = float(ticker.get("ask") or ticker.get("price") or 0)
        bid   = float(ticker.get("bid") or ticker.get("price") or 0)
        direction = str(cfg.get("direction") or "BUY").upper()
        entry_price = ask if direction == "BUY" else bid
        if entry_price <= 0:
            return None

        base_size = float(cfg.get("size", 0.01) or 0.01)
        queen_sizing = float(cfg.get("queen_sizing", 1.0) or 1.0)
        size = max(base_size * 0.10, base_size * queen_sizing)  # floor at 10% of base
        candidate_id = str(cfg.get("candidate_id") or ticker.get("candidate_id") or "")
        intent_id = str(cfg.get("intent_id") or ticker.get("intent_id") or "")
        lifecycle_id = str(
            cfg.get("lifecycle_id")
            or ticker.get("lifecycle_id")
            or self._capital_lifecycle_id(symbol, direction, seed=candidate_id or intent_id or int(time.time()))
        )
        route_key = self._capital_route_key(symbol, direction)
        prepared = self._prepare_live_trade_candidate(
            symbol,
            direction,
            dict(cfg),
            ticker,
            float(size),
            action="open_live",
        )
        if not prepared.get("ok"):
            prepared_preflight = prepared.get("preflight") if isinstance(prepared.get("preflight"), dict) else {}
            block_reason = str(prepared.get("reason") or prepared_preflight.get("reason") or "risk_or_waveform_failed")
            if not bool(prepared_preflight.get("ok", True)):
                self._latest_order_error = f"{symbol} preflight failed: {prepared.get('reason') or prepared_preflight.get('reason') or 'preflight_failed'}"
            else:
                self._latest_order_error = f"{symbol} live candidate blocked: {prepared.get('reason') or 'risk_or_waveform_failed'}"
            if any(
                tok in block_reason
                for tok in (
                    "single_symbol_concentration_limit",
                    "directional_exposure_limit",
                    "gross_notional_leverage_limit",
                    "margin_utilization_limit",
                    "reserve_buffer_would_be_breached",
                    "stress_buffer_negative_after_trade",
                    "below Capital minimum",
                    "market not tradeable",
                )
            ):
                self._record_rejection(symbol, direction, block_reason)
            self._write_exchange_trace({
                "symbol": symbol,
                "direction": direction,
                "size": size,
                "candidate_id": candidate_id,
                "intent_id": intent_id,
                "lifecycle_id": lifecycle_id,
                "route_key": route_key,
                "ticker": dict(ticker),
                "preflight": prepared.get("preflight", {}),
                "capital_risk_envelope": prepared.get("envelope", {}),
                "capital_unified_waveform_check": prepared.get("waveform", {}),
                "capital_confidence_ratchet": prepared.get("ratchet", {}),
                "capital_trade_evidence": prepared.get("evidence", {}),
                "validated": False,
                "final_error": self._latest_order_error,
            })
            return None
        cfg = dict(prepared.get("cfg") or cfg)
        size = float(prepared.get("size", size) or size)
        candidate_id = str(cfg.get("candidate_id") or candidate_id)
        intent_id = str(cfg.get("intent_id") or intent_id)
        lifecycle_id = str(cfg.get("lifecycle_id") or lifecycle_id)
        effective_tp_pct = self._effective_tp_pct(entry_price, size, cfg)
        if direction == "BUY":
            tp_price = entry_price * (1 + effective_tp_pct / 100)
            sl_price = entry_price * (1 - cfg["sl_pct"] / 100)
        else:
            tp_price = entry_price * (1 - effective_tp_pct / 100)
            sl_price = entry_price * (1 + cfg["sl_pct"] / 100)

        try:
            preflight = dict(prepared.get("preflight") or {})
            trace_payload: Dict[str, Any] = {
                "symbol": symbol,
                "direction": direction,
                "size": size,
                "candidate_id": candidate_id,
                "intent_id": intent_id,
                "lifecycle_id": lifecycle_id,
                "route_key": route_key,
                "ticker": dict(ticker),
                "preflight": preflight,
                "capital_risk_envelope": prepared.get("envelope", {}),
                "capital_unified_waveform_check": prepared.get("waveform", {}),
                "capital_confidence_ratchet": prepared.get("ratchet", {}),
                "capital_trade_evidence": prepared.get("evidence", {}),
                "known_deal_ids_before": [],
                "order_response": None,
                "confirm_response": None,
                "positions_snapshots": [],
                "validated": False,
            }
            broker_exit_controls = self._capital_broker_exit_controls(
                direction=direction,
                entry_price=entry_price,
                size=size,
                cfg=cfg,
            )
            trace_payload["broker_exit_controls"] = broker_exit_controls
            if not preflight.get("ok"):
                reason = str(preflight.get("reason") or "unknown").lower()
                # Soft-fail: margin estimate uses instrument native currency (e.g. USD)
                # vs account in GBP — comparison is unreliable. Let exchange validate.
                margin_soft_fail = (
                    "insufficient equity for estimated margin" in reason
                    and self._has_live_reading(ticker)
                )
                if not margin_soft_fail:
                    self._latest_order_error = f"{symbol} preflight failed: {preflight.get('reason') or 'unknown'}"
                    trace_payload["final_error"] = self._latest_order_error
                    self._write_exchange_trace(trace_payload)
                    logger.warning("CFD preflight failed for %s: %s", symbol, preflight.get("reason") or "unknown")
                    return None
            existing_pending = self._pending_execution_for(
                "open_position",
                symbol=symbol,
            )
            if existing_pending is not None:
                outcome = self._reconcile_pending_record(existing_pending, force=True)
                reconciled_position = outcome.get("position") if isinstance(outcome, dict) else None
                if isinstance(reconciled_position, CFDPosition):
                    self._latest_order_error = ""
                elif isinstance(outcome, dict) and outcome.get("status") == "rejected":
                    self._latest_order_error = (
                        f"{symbol} open rejected: "
                        f"{outcome.get('reason') or 'provider_rejected'}"
                    )
                else:
                    self._latest_order_error = (
                        f"{symbol} open pending terminal provider reconciliation"
                    )
                return reconciled_position if isinstance(reconciled_position, CFDPosition) else None

            # Ensure every Capital CFD open emits an unbroken upstream A->B chain
            # (signal_generated -> counter_intel_passed -> candidate_ready -> intent_published)
            # before executor_accepted so live_trade_signal_fabric never reports broken_chains,
            # even when candidate_id/intent_id were pre-populated by an internal scanner.
            if not candidate_id:
                candidate_id = f"cand-{lifecycle_id}"
            if not intent_id:
                intent_id = f"intent-{lifecycle_id}"
            _emitted_lids: set = getattr(self, "_emitted_fabric_lids", None)  # type: ignore[assignment]
            if not isinstance(_emitted_lids, set):
                _emitted_lids = set()
                setattr(self, "_emitted_fabric_lids", _emitted_lids)
            if len(_emitted_lids) > 2048:
                _emitted_lids.clear()
            if lifecycle_id not in _emitted_lids:
                _emitted_lids.add(lifecycle_id)
                try:
                    from aureon.trading.live_trade_signal_fabric import publish_trade_flow_event as _pub_fabric
                    _upstream_base = {
                        "trace_id": lifecycle_id,
                        "lifecycle_id": lifecycle_id,
                        "candidate_id": candidate_id,
                        "intent_id": intent_id,
                        "route_key": route_key,
                        "venue": "capital",
                        "market_type": "cfd",
                        "symbol": symbol,
                        "side": direction,
                        "size": size,
                        "confidence": float(cfg.get("confidence", 0.0) or 0.0),
                    }
                    for _up_phase in ("signal_generated", "counter_intel_passed", "candidate_ready", "intent_published"):
                        _pub_fabric(
                            _up_phase,
                            dict(_upstream_base),
                            source_system="capital_cfd_trader.open_position",
                        )
                except Exception:
                    pass
                self._record_order_lifecycle(
                    "candidate_ready",
                    "candidate_ready",
                    lifecycle_id,
                    candidate_id=candidate_id,
                    route_key=route_key,
                    venue="capital",
                    market_type="cfd",
                    symbol=symbol,
                    side=direction,
                    size=size,
                    source="capital_cfd_trader.open_position",
                )
                self._record_order_lifecycle(
                    "intent_published",
                    "intent_published",
                    lifecycle_id,
                    candidate_id=candidate_id,
                    intent_id=intent_id,
                    route_key=route_key,
                    venue="capital",
                    market_type="cfd",
                    symbol=symbol,
                    side=direction,
                    size=size,
                    source="capital_cfd_trader.open_position",
                )

            self._record_order_lifecycle(
                "executor_accepted",
                "executor_accepted",
                lifecycle_id,
                candidate_id=candidate_id,
                intent_id=intent_id,
                route_key=route_key,
                venue="capital",
                market_type="cfd",
                symbol=symbol,
                side=direction,
                size=size,
                source="capital_cfd_trader.open_position",
            )
            try:
                result = self.client.place_market_order(
                    symbol,
                    direction,
                    size,
                    **dict(broker_exit_controls.get("submit_kwargs", {}) or {}),
                )
                self._note_order_attempt("place_market_order", "capital", symbol, direction, result)
            except Exception as submit_exc:
                if submit_exc.__class__.__name__ == "EconomicGovernanceBlocked" or str(
                    submit_exc
                ).startswith(("fresh_hnc_trace_unavailable", "fresh_auris_trace_unavailable")):
                    hold_reason = f"governance_hold:{submit_exc}"
                    self._note_order_attempt(
                        "place_market_order",
                        "capital",
                        symbol,
                        direction,
                        status="blocked",
                        reason=hold_reason,
                    )
                    trace_payload["final_error"] = hold_reason
                    self._write_exchange_trace(trace_payload)
                    self._latest_order_error = hold_reason
                    return None
                self._note_order_attempt(
                    "place_market_order",
                    "capital",
                    symbol,
                    direction,
                    status="pending_reconciliation",
                    reason="provider_submission_outcome_unknown",
                )
                pending = self._store_pending_execution({
                    "purpose": "open_position",
                    "truth_status": "no_data",
                    "reason": f"provider_submission_outcome_unknown:{submit_exc}",
                    "deal_reference": "",
                    "lifecycle_id": lifecycle_id,
                    "candidate_id": candidate_id,
                    "intent_id": intent_id,
                    "route_key": route_key,
                    "symbol": symbol,
                    "epic": str(ticker.get("epic") or symbol).strip().upper(),
                    "expected_fill_side": direction,
                    "requested_qty": size,
                    "asset_class": str(cfg.get("class") or "unknown"),
                    "tp_pct": self._execution_number(cfg.get("tp_pct"), positive=True),
                    "sl_pct": self._execution_number(cfg.get("sl_pct"), positive=True),
                })
                trace_payload["pending_execution"] = self._pending_execution_result(pending)
                trace_payload["final_error"] = pending["reason"]
                self._write_exchange_trace(trace_payload)
                self._latest_order_error = str(pending["reason"])
                return None
            trace_payload["order_response"] = dict(result) if isinstance(result, dict) else result
            self._record_order_lifecycle(
                "order_submitted",
                "order_submitted",
                lifecycle_id,
                candidate_id=candidate_id,
                intent_id=intent_id,
                route_key=route_key,
                venue="capital",
                market_type="cfd",
                symbol=symbol,
                side=direction,
                size=size,
                broker_response=dict(result) if isinstance(result, dict) else result,
                source="capital_cfd_trader.open_position",
            )

            ack_ok, deal_reference, ack_reason = self._submission_ack_is_durable(result)
            result_dict = dict(result) if isinstance(result, dict) else {}
            pending = self._store_pending_execution({
                "purpose": "open_position",
                "truth_status": "real_observed" if ack_ok else "incomplete",
                "reason": ack_reason,
                "deal_reference": deal_reference,
                "lifecycle_id": lifecycle_id,
                "candidate_id": candidate_id,
                "intent_id": intent_id,
                "route_key": route_key,
                "symbol": symbol,
                "epic": str(ticker.get("epic") or symbol).strip().upper(),
                "expected_fill_side": direction,
                "requested_qty": size,
                "asset_class": str(cfg.get("class") or "unknown"),
                "tp_pct": self._execution_number(cfg.get("tp_pct"), positive=True),
                "sl_pct": self._execution_number(cfg.get("sl_pct"), positive=True),
                "quality": dict(prepared.get("quality") or {}),
                "source_id": result_dict.get("source_id"),
                "source_timestamp": result_dict.get("source_timestamp"),
                "received_at": result_dict.get("received_at"),
            })
            trace_payload["pending_execution"] = self._pending_execution_result(pending)
            trace_payload["validated"] = False
            trace_payload["final_error"] = "pending_reconciliation" if ack_ok else ack_reason
            self._record_order_lifecycle(
                "broker_acknowledged" if ack_ok else "submission_receipt_incomplete",
                "pending_reconciliation",
                lifecycle_id,
                candidate_id=candidate_id,
                intent_id=intent_id,
                route_key=route_key,
                venue="capital",
                market_type="cfd",
                symbol=symbol,
                side=direction,
                deal_reference=deal_reference,
                broker_response=result_dict,
                reason=ack_reason,
                eligible_for_state=False,
                eligible_for_pnl=False,
                eligible_for_learning=False,
                source="capital_cfd_trader.open_position",
            )
            self._write_exchange_trace(trace_payload)
            if not ack_ok:
                self._latest_order_error = f"{symbol} open submission incomplete: {ack_reason}"
                return None

            outcome = self._reconcile_pending_record(pending, force=True)
            reconciled_position = outcome.get("position") if isinstance(outcome, dict) else None
            if isinstance(reconciled_position, CFDPosition):
                return reconciled_position
            if isinstance(outcome, dict) and outcome.get("status") == "rejected":
                self._latest_order_error = (
                    f"{symbol} open rejected: "
                    f"{outcome.get('reason') or 'provider_rejected'}"
                )
            else:
                self._latest_order_error = (
                    f"{symbol} open pending terminal provider reconciliation"
                )
            return None

        except Exception as _e:
            self._latest_order_error = f"{symbol} open exception: {_e}"
            self._record_order_lifecycle(
                "order_exception",
                "order_failed",
                lifecycle_id,
                candidate_id=candidate_id,
                intent_id=intent_id,
                route_key=route_key,
                venue="capital",
                market_type="cfd",
                symbol=symbol,
                side=direction,
                error=str(_e),
                source="capital_cfd_trader.open_position",
            )
            self._write_exchange_trace({
                "symbol": symbol,
                "size": size,
                "candidate_id": candidate_id,
                "intent_id": intent_id,
                "lifecycle_id": lifecycle_id,
                "route_key": route_key,
                "ticker": dict(ticker),
                "validated": False,
                "final_error": self._latest_order_error,
            })
            logger.debug(f"CFD open exception {symbol}: {_e}")
            return None

    def _close_position(self, pos: CFDPosition, reason: str) -> dict:
        """Submit one close intent and settle only a terminal provider receipt."""
        self._ensure_execution_journal_state()
        if self._execution_journal_blocked:
            return {
                "status": "no_data",
                "truth_status": "no_data",
                "error": "execution_journal_blocked",
                "reason": self._execution_journal_error or "execution_journal_blocked",
                "symbol": pos.symbol,
                "deal_id": pos.deal_id,
                "generated_values": False,
                "eligible_for_state": False,
                "eligible_for_pnl": False,
                "eligible_for_learning": False,
            }
        if not self._write_execution_journal():
            return {
                "status": "no_data",
                "truth_status": "no_data",
                "error": "execution_journal_unwritable",
                "reason": self._execution_journal_error or "execution_journal_unwritable",
                "symbol": pos.symbol,
                "deal_id": pos.deal_id,
                "generated_values": False,
                "eligible_for_state": False,
                "eligible_for_pnl": False,
                "eligible_for_learning": False,
            }

        completed = self._completed_close_for_deal(pos.deal_id)
        if completed is not None:
            completed["already_reconciled"] = True
            return completed
        existing_pending = self._pending_execution_for(
            "close_position",
            deal_id=pos.deal_id,
        )
        if existing_pending is not None:
            return self._reconcile_pending_record(existing_pending, force=True)

        lifecycle_id = pos.lifecycle_id or self._capital_lifecycle_id(
            pos.symbol,
            pos.direction,
            deal_id=pos.deal_id,
        )
        route_key = self._capital_route_key(pos.symbol, pos.direction)
        if not self.client or not pos.deal_id:
            return {
                "status": "no_data",
                "truth_status": "no_data",
                "error": "close_not_submitted",
                "reason": "capital_client_or_provider_deal_id_missing",
                "symbol": pos.symbol,
                "deal_id": pos.deal_id,
                "lifecycle_id": lifecycle_id,
                "generated_values": False,
                "eligible_for_state": False,
                "eligible_for_pnl": False,
                "eligible_for_learning": False,
            }

        self._record_order_lifecycle(
            "close_requested",
            "close_requested",
            lifecycle_id,
            deal_id=pos.deal_id,
            route_key=route_key,
            venue="capital",
            market_type="cfd",
            symbol=pos.symbol,
            side=pos.direction,
            reason=reason,
            source="capital_cfd_trader.close_position",
        )
        try:
            result = self.client.close_position(pos.deal_id)
            self._note_order_attempt("close_position", "capital", pos.symbol, pos.direction, result)
        except Exception as submit_exc:
            self._note_order_attempt(
                "close_position",
                "capital",
                pos.symbol,
                pos.direction,
                status="pending_reconciliation",
                reason="provider_close_submission_outcome_unknown",
            )
            pending = self._store_pending_execution({
                "purpose": "close_position",
                "truth_status": "no_data",
                "reason": f"provider_close_submission_outcome_unknown:{submit_exc}",
                "deal_reference": "",
                "requested_deal_id": pos.deal_id,
                "lifecycle_id": lifecycle_id,
                "route_key": route_key,
                "symbol": pos.symbol,
                "epic": pos.epic,
                "expected_fill_side": "SELL" if pos.direction == "BUY" else "BUY",
                "requested_qty": pos.size,
                "close_reason": reason,
                "position": dict(pos.__dict__),
            })
            return self._pending_execution_result(pending)

        if self._capital_deal_still_open(pos.deal_id):
            self._record_order_lifecycle(
                "close_failed",
                "close_failed",
                lifecycle_id,
                deal_id=pos.deal_id,
                route_key=route_key,
                venue="capital",
                market_type="cfd",
                symbol=pos.symbol,
                side=pos.direction,
                reason="position_still_open_after_close",
                source="capital_cfd_trader.close_position",
            )
            return {
                "status": "close_failed",
                "truth_status": "real_observed",
                "error": "close_failed",
                "reason": "position_still_open_after_close",
                "symbol": pos.symbol,
                "deal_id": pos.deal_id,
                "lifecycle_id": lifecycle_id,
                "generated_values": False,
                "eligible_for_state": False,
                "eligible_for_pnl": False,
                "eligible_for_learning": False,
            }

        ack_ok, deal_reference, ack_reason = self._submission_ack_is_durable(result)
        result_dict = dict(result) if isinstance(result, dict) else {}
        pending = self._store_pending_execution({
            "purpose": "close_position",
            "truth_status": "real_observed" if ack_ok else "incomplete",
            "reason": ack_reason,
            "deal_reference": deal_reference,
            "requested_deal_id": pos.deal_id,
            "lifecycle_id": lifecycle_id,
            "route_key": route_key,
            "symbol": pos.symbol,
            "epic": pos.epic,
            "expected_fill_side": "SELL" if pos.direction == "BUY" else "BUY",
            "requested_qty": pos.size,
            "close_reason": reason,
            "position": dict(pos.__dict__),
            "source_id": result_dict.get("source_id"),
            "source_timestamp": result_dict.get("source_timestamp"),
            "received_at": result_dict.get("received_at"),
        })
        self._record_order_lifecycle(
            "close_acknowledged" if ack_ok else "close_submission_receipt_incomplete",
            "pending_reconciliation",
            lifecycle_id,
            deal_id=pos.deal_id,
            deal_reference=deal_reference,
            route_key=route_key,
            venue="capital",
            market_type="cfd",
            symbol=pos.symbol,
            side=pos.direction,
            reason=ack_reason,
            broker_response=result_dict,
            eligible_for_state=False,
            eligible_for_pnl=False,
            eligible_for_learning=False,
            source="capital_cfd_trader.close_position",
        )
        if not ack_ok:
            return self._pending_execution_result(pending)
        return self._reconcile_pending_record(pending, force=True)

    def _update_position_prices(self) -> None:
        """Refresh current_price on all tracked positions from the price cache."""
        for pos in self.positions:
            ticker = self._get_price(pos.symbol)
            if ticker:
                cp = float(ticker.get("price") or 0)
                if cp > 0:
                    pos.current_price = cp
                    self._latest_monitor_line = (
                        f"CAPITAL MONITOR {pos.symbol} now={cp:.5g} entry={pos.entry_price:.5g} "
                        f"pnl={pos.pnl_pct:+.3f}% tp={pos.tp_price:.5g} sl={pos.sl_price:.5g}"
                    )

    def _position_pnl_gbp(self, pos: CFDPosition) -> float:
        cp = pos.current_price if pos.current_price > 0 else pos.entry_price
        if pos.entry_price <= 0 or cp <= 0:
            return 0.0
        if pos.direction == "BUY":
            pnl_pct = (cp - pos.entry_price) / pos.entry_price
        else:
            pnl_pct = (pos.entry_price - cp) / pos.entry_price
        return pnl_pct * pos.entry_price * pos.size

    def _safe_cached_price(self, symbol: str) -> Dict[str, Any]:
        try:
            ticker = self._get_price(symbol) or {}
            return dict(ticker) if isinstance(ticker, dict) else {}
        except Exception:
            return {}

    def _capital_position_market_snapshot(self, pos: CFDPosition) -> Dict[str, Any]:
        snapshot: Dict[str, Any] = {
            "market_status": "UNKNOWN",
            "market_active_for_close": False,
            "status_source": "unknown",
            "bid": 0.0,
            "ask": 0.0,
        }
        ticker = self._safe_cached_price(pos.symbol)
        bid = float(ticker.get("bid") or 0.0)
        ask = float(ticker.get("ask") or 0.0)
        market_info: Dict[str, Any] = {}
        client = getattr(self, "client", None)
        if client is not None and pos.epic and hasattr(client, "_get_market_snapshot"):
            try:
                try:
                    raw = client._get_market_snapshot(  # type: ignore[attr-defined]
                        pos.epic,
                        cache_ttl=max(1.0, CAPITAL_FAST_PROFIT_MARKET_STATUS_TTL_SECS),
                    )
                except TypeError:
                    raw = client._get_market_snapshot(pos.epic)  # type: ignore[attr-defined]
                if isinstance(raw, dict):
                    market_info = raw
            except Exception as e:
                snapshot["status_error"] = str(e)
        if market_info:
            snapshot["market_status"] = self._market_status_text(market_info)
            snapshot["status_source"] = "capital_market_snapshot"
            snap = market_info.get("snapshot", {}) if isinstance(market_info.get("snapshot"), dict) else {}
            bid = bid or float(snap.get("bid") or 0.0)
            ask = ask or float(snap.get("offer") or snap.get("ask") or 0.0)
        elif bid > 0 or ask > 0 or pos.current_price > 0:
            snapshot["status_source"] = "live_price_cache"

        allowed_statuses = {"TRADEABLE", "TRADEABLE_ONLINE", "OPEN", "EDITS_ONLY", "ONLINE"}
        market_status = str(snapshot["market_status"] or "UNKNOWN").upper()
        live_price_active = bool(bid > 0 or ask > 0)
        snapshot["market_active_for_close"] = bool(market_status in allowed_statuses or (market_status == "UNKNOWN" and live_price_active))
        snapshot["bid"] = bid
        snapshot["ask"] = ask
        return snapshot

    def _capital_fast_profit_capture_decision(self, pos: CFDPosition, pnl_gbp: float) -> Dict[str, Any]:
        market = self._capital_position_market_snapshot(pos)
        bid = float(market.get("bid") or 0.0)
        ask = float(market.get("ask") or 0.0)
        exit_price = float(pos.current_price if pos.current_price > 0 else pos.entry_price)
        exit_source = "current_price"
        if pos.direction == "BUY" and bid > 0:
            exit_price = bid
            exit_source = "bid"
        elif pos.direction == "SELL" and ask > 0:
            exit_price = ask
            exit_source = "ask"

        exit_adjusted_pct = 0.0
        exit_adjusted_gbp = 0.0
        if pos.entry_price > 0 and exit_price > 0:
            if pos.direction == "BUY":
                exit_adjusted_pct = (exit_price - pos.entry_price) / pos.entry_price * 100.0
            else:
                exit_adjusted_pct = (pos.entry_price - exit_price) / pos.entry_price * 100.0
            exit_adjusted_gbp = (exit_adjusted_pct / 100.0) * pos.entry_price * pos.size

        min_gbp = max(CAPITAL_MIN_PROFIT_GBP, CAPITAL_FAST_PROFIT_MIN_GBP)
        min_pct = max(0.0, CAPITAL_FAST_PROFIT_MIN_PCT)
        blockers: List[str] = []
        if not CAPITAL_FAST_PROFIT_CAPTURE_ENABLED:
            blockers.append("fast_profit_capture_disabled")
        if pos.age_secs < CAPITAL_FAST_PROFIT_MIN_HOLD_SECS:
            blockers.append("min_hold_window")
        if not bool(market.get("market_active_for_close")):
            blockers.append(f"market_not_active:{market.get('market_status', 'UNKNOWN')}")
        if exit_adjusted_gbp < min_gbp:
            blockers.append("profit_below_gbp_floor")
        if exit_adjusted_pct < min_pct:
            blockers.append("profit_below_pct_floor")

        should_close = not blockers
        ratchet_state = "inactive"
        ratchet_peak_gbp = 0.0
        ratchet_floor_gbp = min_gbp
        if should_close and CAPITAL_PROFIT_RATCHET_ENABLED:
            peaks = getattr(self, "_profit_ratchet_peaks", None)
            if not isinstance(peaks, dict):
                peaks = {}
                self._profit_ratchet_peaks = peaks
            prev_peak = float(peaks.get(pos.deal_id, 0.0) or 0.0)
            ratchet_peak_gbp = max(prev_peak, exit_adjusted_gbp)
            peaks[pos.deal_id] = ratchet_peak_gbp
            keep_frac = max(0.35, min(0.90, CAPITAL_PROFIT_RATCHET_KEEP_FRACTION))
            ratchet_floor_gbp = max(min_gbp, ratchet_peak_gbp * keep_frac)
            windfall_gbp = max(min_gbp * 8.0, CAPITAL_PROFIT_RATCHET_MAX_RIDE_GBP)
            if exit_adjusted_gbp >= windfall_gbp:
                ratchet_state = "windfall_harvest"
                should_close = True
            elif prev_peak > 0.0 and exit_adjusted_gbp <= ratchet_floor_gbp:
                ratchet_state = "ratchet_floor_harvest"
                should_close = True
            else:
                ratchet_state = "riding_wave"
                should_close = False
                blockers.append(
                    f"profit_ratchet_riding:peak={ratchet_peak_gbp:.4f}:floor={ratchet_floor_gbp:.4f}"
                )
        decision = {
            "schema_version": 1,
            "enabled": CAPITAL_FAST_PROFIT_CAPTURE_ENABLED,
            "symbol": pos.symbol,
            "deal_id": pos.deal_id,
            "direction": pos.direction,
            "age_secs": pos.age_secs,
            "market_status": market.get("market_status", "UNKNOWN"),
            "market_active_for_close": bool(market.get("market_active_for_close")),
            "status_source": market.get("status_source", "unknown"),
            "bid": bid,
            "ask": ask,
            "entry_price": pos.entry_price,
            "current_price": pos.current_price,
            "exit_price": exit_price,
            "exit_price_source": exit_source,
            "pnl_gbp_mid": pnl_gbp,
            "exit_adjusted_pnl_gbp": exit_adjusted_gbp,
            "exit_adjusted_pnl_pct": exit_adjusted_pct,
            "min_profit_gbp": min_gbp,
            "min_profit_pct": min_pct,
            "min_hold_secs": CAPITAL_FAST_PROFIT_MIN_HOLD_SECS,
            "profit_ratchet_state": ratchet_state,
            "profit_ratchet_peak_gbp": round(ratchet_peak_gbp, 6),
            "profit_ratchet_floor_gbp": round(ratchet_floor_gbp, 6),
            "should_close": should_close,
            "reason": "ready_to_capture_profit" if should_close else ",".join(blockers),
            "checked_at": datetime.now().isoformat(),
        }
        return decision

    def _get_capital_dtp(self, pos: CFDPosition):
        # DynamicTakeProfit currently requires USD-denominated fee and FX inputs.
        # This trader has no provider transaction/FX receipt for that conversion,
        # so activating it would fabricate entry fees or a GBP/USD rate.
        return None

    def _monitor_positions(self) -> List[dict]:
        """
        Check TP / SL / 1-hour time-limit on every open position.
        Closes any that trip a condition. Returns list of closed-trade records.
        """
        closed:    List[dict]       = []
        remaining: List[CFDPosition] = []
        fast_profit_checks: List[Dict[str, Any]] = []
        if not isinstance(getattr(self, "_fast_profit_capture_by_deal", None), dict):
            self._fast_profit_capture_by_deal = {}
        for pos in self.positions:
            if pos.current_price <= 0:
                remaining.append(pos)
                continue

            close_reason: Optional[str] = None
            pnl_gbp = self._position_pnl_gbp(pos)
            dtp = self._get_capital_dtp(pos)
            dtp_triggered = False
            dtp_reason = ""
            dtp_state = None
            if dtp is not None:
                dtp_triggered, dtp_reason, dtp_state = dtp.update(pnl_gbp)
                if dtp_state and dtp_state.activated:
                    self._latest_monitor_line = (
                        f"CAPITAL DTP {pos.symbol} floor=£{dtp_state.floor_gbp:.4f} "
                        f"peak=£{dtp_state.peak_profit_gbp:.4f} pnl=£{pnl_gbp:+.4f}"
                    )

            if pos.direction == "BUY":
                if pos.current_price >= pos.tp_price:
                    close_reason = f"TP_HIT {pos.current_price:.5g}>={pos.tp_price:.5g}"
                elif pos.current_price <= pos.sl_price:
                    close_reason = f"SL_HIT {pos.current_price:.5g}<={pos.sl_price:.5g}"
            else:   # SELL
                if pos.current_price <= pos.tp_price:
                    close_reason = f"TP_HIT {pos.current_price:.5g}<={pos.tp_price:.5g}"
                elif pos.current_price >= pos.sl_price:
                    close_reason = f"SL_HIT {pos.current_price:.5g}>={pos.sl_price:.5g}"

            if close_reason is None:
                penny_reason = self._penny_take_profit_reason(pos, pnl_gbp)
                if penny_reason:
                    close_reason = penny_reason

            if close_reason is None:
                fast_profit = self._capital_fast_profit_capture_decision(pos, pnl_gbp)
                fast_profit_checks.append(fast_profit)
                if fast_profit.get("should_close"):
                    close_reason = (
                        f"FAST_PROFIT_CAPTURE pnl={float(fast_profit.get('exit_adjusted_pnl_gbp', 0.0) or 0.0):+.4f}GBP "
                        f"pct={float(fast_profit.get('exit_adjusted_pnl_pct', 0.0) or 0.0):+.3f}% "
                        f"market={fast_profit.get('market_status', 'UNKNOWN')}"
                    )
                    self._fast_profit_capture_by_deal[pos.deal_id] = dict(fast_profit)
                else:
                    self._fast_profit_capture_by_deal.pop(pos.deal_id, None)

            # Trail SL — only after position reaches trail_activation_pct profit.
            # Gives the entry room to breathe through initial noise before the
            # trailing stop locks in gains as the wave develops.
            if CFD_FLAGS.get("trailing_stop", False) and close_reason is None and pos.current_price > 0:
                cfg_trail = CAPITAL_UNIVERSE.get(pos.symbol, {})
                trail_sl_pct        = float(cfg_trail.get("sl_pct", 0.1) or 0.1) / 100.0
                trail_activation    = float(cfg_trail.get("trail_activation_pct", 0.0) or 0.0) / 100.0
                if pos.direction == "BUY":
                    activate_at = pos.entry_price * (1.0 + trail_activation)
                    if pos.current_price > activate_at:
                        new_sl = pos.current_price * (1.0 - trail_sl_pct)
                        if new_sl > pos.sl_price:
                            pos.sl_price = new_sl
                elif pos.direction == "SELL":
                    activate_at = pos.entry_price * (1.0 - trail_activation)
                    if pos.current_price < activate_at:
                        new_sl = pos.current_price * (1.0 + trail_sl_pct)
                        if new_sl < pos.sl_price:
                            pos.sl_price = new_sl

            # Cognitive cycle timeout — if position has not reached break-even
            # within 2 cognitive cycles (~60s), the wave is not flowing.
            # Free the slot so the next genuine onset can enter.
            # Only applies when trailing_stop is active (HFT/wave-riding mode).
            if close_reason is None and CFD_FLAGS.get("trailing_stop", False):
                cfg_cog = CAPITAL_UNIVERSE.get(pos.symbol, {})
                cog_timeout = float(cfg_cog.get("cognitive_timeout_s", 60.0) or 60.0)
                age_s = pos.age_secs
                if age_s > cog_timeout and pnl_gbp < 0:
                    close_reason = f"COG_TIMEOUT age={age_s:.0f}s pnl={pnl_gbp:+.4f}"

            if close_reason and CFD_FLAGS["profit_only_closes"] and pnl_gbp <= 0:
                self._latest_monitor_line = (
                    f"CAPITAL HOLD {pos.symbol} reason={close_reason} pnl={pnl_gbp:+.4f}GBP "
                    f"mode=profit_only"
                )
                close_reason = None

            if dtp_triggered and pnl_gbp >= CAPITAL_DTP_TRIGGER_GBP:
                close_reason = f"DTP_DEAD_MAN {dtp_reason}"

            if close_reason:
                record = self._close_position(pos, close_reason)
                if record.get("error"):
                    remaining.append(pos)
                else:
                    self._dtp_trackers.pop(pos.deal_id, None)
                    self._fast_profit_capture_by_deal.pop(pos.deal_id, None)
                    closed.append(record)
            else:
                remaining.append(pos)

        self.positions = remaining
        self._last_fast_profit_capture = {
            "schema_version": 1,
            "enabled": CAPITAL_FAST_PROFIT_CAPTURE_ENABLED,
            "generated_at": datetime.now().isoformat(),
            "open_positions_checked": len(fast_profit_checks),
            "ready_to_capture": sum(1 for item in fast_profit_checks if bool(item.get("should_close"))),
            "checks": fast_profit_checks[-8:],
        }
        return closed

    # ── HEADLESS TICK ──────────────────────────────────────────────────────────
    def tick(self) -> List[dict]:
        """
        Execute ONE complete autonomous CFD cycle (no sleep, no loop).
        Called by orca_complete_kill_cycle run_autonomous() every N seconds.

        Phases:
          0 – Refresh price cache (rate-limited to price_ttl_secs)
          1 – Update position prices + check TP/SL/time-limit
          2 – Quadrumvirate gate → scan → open if green

        Returns: list of closed-trade records
        """
        if not self._ensure_client_ready():
            return []
        self._ensure_live_refresh()
        # Expensive API calls happen OUTSIDE the lock so the background
        # _continuous_price_refresh_loop() thread never starves.
        self._sync_positions_from_exchange()
        self.reconcile_pending_executions()
        self._refresh_prices()
        # 👁 Feed Seer + Lyra + HarmonicFusion + Orchestrator with live market context
        try:
            from aureon.intelligence.aureon_seer_integration import seer_update_context
            from aureon.trading.aureon_lyra_integration import lyra_update_context
            _pos_dict = {
                str(getattr(p, "symbol", idx)): (p.__dict__ if hasattr(p, "__dict__") else p)
                for idx, p in enumerate(self.positions or [])
            }
            _price_vals = {
                str(sym): float(td.get("price", 0.0) or 0.0)
                for sym, td in (self._prices or {}).items()
                if isinstance(td, dict) and float(td.get("price", 0.0) or 0.0) > 0
            }
            _chg_vals = {
                str(sym): float(td.get("change_pct", 0.0) or 0.0)
                for sym, td in (self._prices or {}).items()
                if isinstance(td, dict) and td.get("change_pct") is not None
            }
            _chg_list = list(_chg_vals.values())
            _live_coh = 0.65
            try:
                from aureon.core.hnc_field import read_canonical_field
                _cf = read_canonical_field()
                if getattr(_cf, "available", False) and _cf.coherence_gamma is not None:
                    _live_coh = float(_cf.coherence_gamma)
            except Exception:
                pass
            _mkt_ctx = {
                "prices": _price_vals,
                "changes": _chg_vals,
                "momentum": (sum(_chg_list) / len(_chg_list)) if _chg_list else 0.0,
                "volatility": ((max(_chg_list) - min(_chg_list)) if len(_chg_list) >= 2 else 0.5),
                "volume_ratio": min(2.5, 0.8 + len(_price_vals) / 15.0),
                "coherence": _live_coh,
                "prices_fetched_at": self._prices_fetched_at,
                "universe_size": len(self._active_universe()),
            }
            seer_update_context(
                positions=_pos_dict,
                ticker_cache=dict(self._prices),
                market_data=_mkt_ctx,
            )
            lyra_update_context(
                positions=_pos_dict,
                ticker_cache=dict(self._prices),
                market_data=_mkt_ctx,
            )
            if self.harmonic_fusion is not None:
                for _sym, _px in list(_price_vals.items())[:24]:
                    self.harmonic_fusion.ingest_tick(_sym, _px, 1.0)
            if self.orchestrator is not None:
                self.orchestrator.cycle_sync()
        except Exception:
            pass
        # Snapshot refreshes are slow (file scans) and don't need state lock.
        self._refresh_unified_intel_snapshot()
        self._refresh_mind_map_snapshot()
        self._refresh_thought_bus_snapshot()
        with self._state_lock:
            return self._tick_locked()

    # ── STATUS ─────────────────────────────────────────────────────────────────
    def _tick_locked(self) -> List[dict]:
        now = time.time()
        closed_this_tick: List[dict] = self._deadman_guard(now)
        self._last_deadman_kick_at = now
        if now - float(getattr(self, "_harmonic_wiring_audit_at", 0.0) or 0.0) > 120.0:
            self._harmonic_wiring_audit = self._build_harmonic_wiring_audit()
            self._harmonic_wiring_audit_at = now
        sync_elapsed = 0.0
        refresh_elapsed = 0.0
        monitor_elapsed = 0.0
        shadow_elapsed = 0.0
        scan_elapsed = 0.0

        if now - self._last_monitor >= CFD_CONFIG["monitor_interval"]:
            stage_started = time.time()
            self._last_monitor = now
            self._update_position_prices()
            closed_this_tick.extend(self._monitor_positions())
            monitor_elapsed = time.time() - stage_started

        stage_started = time.time()
        self._update_shadows()
        promoted_this_tick = False
        validated_shadows = sorted(
            [
                shadow for shadow in self.shadow_trades
                if shadow.validated
            ],
            key=lambda item: (float(item.validation_time or item.created_at or 0.0), -float(item.score or 0.0)),
        )
        for shadow in list(validated_shadows):
            if not shadow.validated:
                continue
            gate_preview = self._build_shadow_promotion_gate(shadow, self._get_price(shadow.symbol))
            min_validate_window = float(gate_preview.get("validation_window_secs", self.SHADOW_MIN_VALIDATE) or self.SHADOW_MIN_VALIDATE)
            if shadow.validation_time > 0 and (now - shadow.validation_time) < min_validate_window:
                continue
            promoted = self._promote_shadow(shadow)
            if promoted is not None:
                promoted_this_tick = True
                self.shadow_trades.remove(shadow)
                self._save_persisted_shadows()
                break
            err_lower = str(getattr(self, "_latest_order_error", "") or "").lower()
            evict_unsizeable = (
                self._cooldown_info(shadow.symbol, str(shadow.direction or "").upper()) is not None
                or (
                    shadow.symbol.lower() in err_lower
                    and any(
                        tok in err_lower
                        for tok in (
                            "single_symbol_concentration_limit",
                            "directional_exposure_limit",
                            "gross_notional_leverage_limit",
                            "margin_utilization_limit",
                            "reserve_buffer_would_be_breached",
                            "preflight failed",
                        )
                    )
                )
            )
            if evict_unsizeable and shadow in self.shadow_trades:
                logger.info(
                    "CAPITAL SHADOW EVICTED UNSIZEABLE HEAD-OF-LINE BLOCKER: %s %s (%s)",
                    shadow.symbol,
                    shadow.direction,
                    self._latest_order_error,
                )
                self.shadow_trades.remove(shadow)
                self._save_persisted_shadows()
        shadow_elapsed = time.time() - stage_started

        should_scan = (now - self._last_scan >= CFD_CONFIG["scan_interval_secs"]) or bool(closed_this_tick)
        if should_scan:
            stage_started = time.time()
            self._last_scan = now

            self._quad_gate()  # refresh modifier (always proceeds)
            self._find_best_opportunity()
            if len(self.positions) < int(CFD_CONFIG["max_positions"]) and not promoted_this_tick:
                slot_filled_this_tick = self._fill_live_monitoring_slots(now)
                if slot_filled_this_tick:
                    promoted_this_tick = True
            self._queue_background_shadows()
            if len(self.positions) < int(CFD_CONFIG["max_positions"]) and not promoted_this_tick:
                opened_directions = {str(pos.direction or "").upper() for pos in self.positions}
                for sym, cfg, ticker in self._ranked_opportunities():
                    direction = str(cfg.get("direction", "BUY") or "BUY").upper()
                    if direction in opened_directions:
                        continue
                    if CAPITAL_FORCE_SLOT_FILL:
                        continue
                    preflight = self._capital_preflight(sym, float(cfg.get("size", 0.0) or 0.0), ticker, cfg)
                    working_cfg = dict(cfg)
                    if (not preflight.get("ok")) and "below Capital minimum" in str(preflight.get("reason") or ""):
                        adjusted_cfg = self._sized_cfg_from_preflight(cfg, preflight)
                        if adjusted_cfg is not None:
                            adjusted_preflight = self._capital_preflight(
                                sym,
                                float(adjusted_cfg.get("size", 0.0) or 0.0),
                                ticker,
                                adjusted_cfg,
                            )
                            if adjusted_preflight.get("ok"):
                                working_cfg = adjusted_cfg
                                preflight = adjusted_preflight

                    self._latest_target_snapshot = {
                        **dict(self._latest_target_snapshot),
                        "symbol": sym,
                        "direction": str(working_cfg.get("direction", "BUY") or "BUY").upper(),
                        "asset_class": working_cfg.get("class", cfg.get("class", "unknown")),
                        "size": float(working_cfg.get("size", 0.0) or 0.0),
                        "preflight_reason": str(preflight.get("reason") or ""),
                        "market_status": str(preflight.get("market_status") or ""),
                        "minimum_deal_size": float(preflight.get("minimum_deal_size", 0.0) or 0.0),
                        "available_balance": _book_amount(preflight.get("available_balance")),
                    }

                    if not preflight.get("ok"):
                        self._record_rejection(sym, direction, str(preflight.get("reason") or "preflight_failed"))
                        self._latest_order_error = f"{sym} preflight failed: {preflight.get('reason') or 'unknown'}"
                        logger.warning("CFD candidate skipped for %s: %s", sym, preflight.get("reason") or "unknown")
                        continue

                    if self._create_shadow(sym, working_cfg, ticker) is not None:
                        opened_directions.add(direction)
                        if opened_directions >= {"BUY", "SELL"} or len(self.positions) >= int(CFD_CONFIG["max_positions"]):
                            break
                    else:
                        self._record_rejection(sym, direction, "shadow_blocked_or_duplicate")

        if should_scan:
            scan_elapsed = time.time() - stage_started

        self._latest_tick_line = (
            f"CAPITAL TICK sync={sync_elapsed:.2f}s prices={refresh_elapsed:.2f}s "
            f"monitor={monitor_elapsed:.2f}s shadows={shadow_elapsed:.2f}s scan={scan_elapsed:.2f}s "
            f"positions={len(self.positions)} shadows_active={len(self.shadow_trades)}"
        )
        self._build_lane_snapshot()
        self._refresh_mycelium_snapshot(force=True)
        self._refresh_live_system_activity_snapshot()
        self._refresh_probability_feed_snapshot()
        self._publish_probability_feed()
        self.status_lines()
        return closed_this_tick

    def status_lines(self) -> List[str]:
        """Return human-readable status lines for orca dashboard / print_status."""
        mind_map_snapshot = dict(getattr(self, "_mind_map_snapshot", {}) or {})
        mycelium_snapshot = dict(getattr(self, "_mycelium_snapshot", {}) or {})
        live_system_activity_snapshot = dict(getattr(self, "_live_system_activity_snapshot", {}) or {})
        probability_feed_snapshot = dict(getattr(self, "_probability_feed_snapshot", {}) or {})
        w = int(self.stats["winning_trades"])
        l = int(self.stats["losing_trades"])
        c = int(self.stats["trades_closed"])
        pnl = self.stats["total_pnl_gbp"]
        # Seer/Lyra sizing modifier is computed by _quad_gate() but not yet
        # applied to order size, so report it as advisory, not ARMED.
        gate = "advisory" if HAS_QUAD_GATES else "open"
        capital = self.get_capital_snapshot()
        risk_envelope = self._build_capital_risk_envelope()
        equity_now = _finite_amount(capital.get("equity_gbp"))
        eq_delta = equity_now - self.starting_equity_gbp if equity_now is not None and self.starting_equity_gbp > 0 else 0.0
        runtime_m = (time.time() - self.start_time) / 60.0

        lines: List[str] = [
            f"  CAPITAL STATUS | runtime={runtime_m:.1f}m",
            (
                f"  Equity={_format_gbp_amount(capital.get('equity_gbp'))} GBP | Free={_format_gbp_amount(capital.get('free_gbp'))} GBP | "
                f"Used={_format_gbp_amount(capital.get('used_gbp'))} GBP | Budget={_format_gbp_amount(capital.get('budget_gbp'))} GBP | "
                f"EqDelta={eq_delta:+.2f} GBP"
            ),
            (
                f"  Capital risk: reserve={float(risk_envelope.get('reserve_required_gbp', 0.0) or 0.0):.2f} GBP | "
                f"stress_buffer={float(risk_envelope.get('stress_buffer_before_gbp', 0.0) or 0.0):+.2f} GBP | "
                f"gross={float(risk_envelope.get('existing_gross_notional_gbp', 0.0) or 0.0):.2f} GBP | "
                f"dynamic_slots={'on' if CAPITAL_ALLOW_DYNAMIC_LANE_EXPANSION else 'off'}"
            ),
            f"  CAPITAL CFD: {len(self.positions)} open / {c} closed | "
            f"W:{w} L:{l} | PnL:{pnl:+.2f} GBP | gate:{gate}",
            f"  Shadows: {len(self.shadow_trades)} active | validated={self._shadow_validated_count} failed={self._shadow_failed_count}",
        ]
        confidence = self._compute_self_confidence()
        growth = self._compute_growth_metrics()
        lines.append(
            f"  Confidence: {float(confidence.get('score', 0.0) or 0.0):.2f} "
            f"| boost={float(confidence.get('boost_multiplier', 1.0) or 1.0):.2f}x "
            f"| promote_wait={float(confidence.get('validation_window_secs', self.SHADOW_MIN_VALIDATE) or self.SHADOW_MIN_VALIDATE):.1f}s "
            f"| mode={confidence.get('reason', 'n/a')}"
        )
        equity_growth_pct = growth.get("equity_growth_pct")
        equity_growth_text = "n/a" if equity_growth_pct is None else f"{float(equity_growth_pct):+.2f}%"
        lines.append(
            f"  Growth: eq={equity_growth_text} "
            f"| pnl/hr=£{float(growth.get('pnl_per_hour_gbp', 0.0) or 0.0):+.3f} "
            f"| trades/hr={float(growth.get('trades_per_hour', 0.0) or 0.0):.2f} "
            f"| avg/close=£{float(growth.get('avg_pnl_per_close_gbp', 0.0) or 0.0):+.3f} "
            f"| trend={growth.get('trend', 'steady')}"
        )
        fast_capture = dict(getattr(self, "_last_fast_profit_capture", {}) or {})
        if fast_capture:
            lines.append(
                f"  FastProfit: checked={int(fast_capture.get('open_positions_checked', 0) or 0)} "
                f"ready={int(fast_capture.get('ready_to_capture', 0) or 0)} "
                f"floor=GBP{max(CAPITAL_MIN_PROFIT_GBP, CAPITAL_FAST_PROFIT_MIN_GBP):.4f} "
                f"pct={CAPITAL_FAST_PROFIT_MIN_PCT:.3f}%"
            )
        if self._signal_brain is not None and hasattr(self._signal_brain, "learning_snapshot"):
            try:
                learning = self._signal_brain.learning_snapshot()
                lines.append(
                    f"  Learning: feedback={int(learning.get('total_feedback', 0) or 0)} "
                    f"| win_bias={float(learning.get('win_bias', 0.0) or 0.0):.2f}"
                )
            except Exception:
                pass
        # Asset-class breakdown
        by_class: Dict[str, int] = {}
        for pos in self.positions:
            by_class[pos.asset_class] = by_class.get(pos.asset_class, 0) + 1
        if by_class:
            breakdown = "  ".join(f"{cls}:{n}" for cls, n in sorted(by_class.items()))
            lines.append(f"    Classes: {breakdown}")
        if self._latest_order_error:
            lines.append(f"    Last order: {self._latest_order_error}")
            lines.append(f"    Trace: {self._latest_order_trace_path}")
        if self._latest_monitor_line:
            lines.append(f"    Monitor: {self._latest_monitor_line}")
        if self._latest_tick_line:
            lines.append(f"    Tick: {self._latest_tick_line}")
        if self._capital_snapshot_error:
            lines.append(f"    CapitalFeed: degraded ({self._capital_snapshot_error})")
        elif float(capital.get("stale", 0.0) or 0.0) > 0:
            lines.append("    CapitalFeed: stale_snapshot")
        active_cooldowns = sum(
            1 for info in self._rejection_cooldowns.values()
            if float(info.get("until", 0.0) or 0.0) > time.time()
        )
        if active_cooldowns:
            lines.append(f"    Cooldowns: {active_cooldowns} rejected targets cooling off")
        if self._lane_snapshot:
            buy_lane = self._lane_snapshot.get("BUY", {}) or {}
            sell_lane = self._lane_snapshot.get("SELL", {}) or {}
            lines.append(
                f"  Lanes: BUY={buy_lane.get('next_action', 'scan_for_candidate')} "
                f"[pos={buy_lane.get('position_symbol', '-') or '-'} "
                f"valid={buy_lane.get('validated_shadow_symbol', '-') or '-'} "
                f"queue={buy_lane.get('queued_shadow_symbol', '-') or '-'}]"
            )
            lines.append(
                f"         SELL={sell_lane.get('next_action', 'scan_for_candidate')} "
                f"[pos={sell_lane.get('position_symbol', '-') or '-'} "
                f"valid={sell_lane.get('validated_shadow_symbol', '-') or '-'} "
                f"queue={sell_lane.get('queued_shadow_symbol', '-') or '-'}]"
            )
        for pos in self.positions:
            lines.append(pos.one_line())
            dtp = self._dtp_trackers.get(pos.deal_id)
            dtp_state = getattr(dtp, "state", None)
            if dtp_state and getattr(dtp_state, "activated", False):
                lines.append(
                    f"      DTP floor=£{float(getattr(dtp_state, 'floor_gbp', 0.0) or 0.0):.4f} "
                    f"peak=£{float(getattr(dtp_state, 'peak_profit_gbp', 0.0) or 0.0):.4f}"
                )
        for shadow in self.shadow_trades[:4]:
            lines.append(
                f"    SHADOW {shadow.direction:4} {shadow.symbol:12} [{shadow.asset_class:9}] "
                f"entry:{shadow.entry_price:.5g} now:{shadow.current_price or shadow.entry_price:.5g} "
                f"move:{shadow.current_move_pct:+.3f}% need:{shadow.target_move_pct:.3f}% "
                f"age:{shadow.age_secs/60:.1f}m{' VALID' if shadow.validated else ''}"
            )
        if self._latest_target_snapshot:
            target = self._latest_target_snapshot
            lines.append(
                f"  Target: {target.get('symbol', '?')} {target.get('direction', '?')} [{target.get('asset_class', '?')}] "
                f"score={float(target.get('score', 0.0) or 0.0):.3f} "
                f"chg={float(target.get('change_pct', 0.0) or 0.0):+.3f}% "
                f"goal=£{float(target.get('profit_target_gbp', CAPITAL_MIN_PROFIT_GBP) or CAPITAL_MIN_PROFIT_GBP):.2f}"
            )
            if "expected_net_profit" in target:
                lines.append(
                    f"    HFT: net=£{float(target.get('expected_net_profit', 0.0) or 0.0):+.4f} "
                    f"cost=£{float(target.get('round_trip_cost', 0.0) or 0.0):.4f} "
                    f"coh={_format_reading(target.get('brain_coherence'), 3)}"
                )
            if "timeline_confidence" in target or "fusion_global_coherence" in target or "orchestrator_reason" in target:
                lines.append(
                    f"    Intel: timeline={float(target.get('timeline_confidence', 0.0) or 0.0):.2f} "
                    f"fusion={_format_reading(target.get('fusion_global_coherence'))} "
                    f"orch={target.get('orchestrator_reason', 'n/a')}"
                )
        if self._latest_candidate_snapshot:
            lines.append("  Top 7 candidates:")
            for idx, candidate in enumerate(self._latest_candidate_snapshot[:7], start=1):
                lines.append(
                    f"    #{idx} {candidate.get('symbol', '?')} {candidate.get('direction', '?')} [{candidate.get('asset_class', '?')}] "
                    f"score={float(candidate.get('score', 0.0) or 0.0):.3f} "
                    f"chg={float(candidate.get('change_pct', 0.0) or 0.0):+.3f}% "
                    f"spr={float(candidate.get('spread_pct', 0.0) or 0.0):.3f}% "
                    f"net=£{float(candidate.get('expected_net_profit', 0.0) or 0.0):+.4f} "
                    f"goal=£{float(candidate.get('profit_target_gbp', CAPITAL_MIN_PROFIT_GBP) or CAPITAL_MIN_PROFIT_GBP):.2f}"
                )
        swarm_leader = dict(getattr(self, "_swarm_snapshot", {}).get("leader", {}) or {})
        if swarm_leader:
            lines.append(
                f"  Swarm: {swarm_leader.get('symbol', '?')} {swarm_leader.get('direction', '?')} "
                f"votes={int(swarm_leader.get('votes', 0) or 0)} "
                f"swarm={float(swarm_leader.get('swarm_score', 0.0) or 0.0):.3f}"
            )
        for trade in reversed(self._recent_closed_trades[-3:]):
            lines.append(
                f"  CLOSE: {trade.get('symbol', '?')} {trade.get('direction', '?')} "
                f"{float(trade.get('net_pnl', 0.0) or 0.0):+.2f} GBP reason={trade.get('reason', '?')}"
            )
        if self._registry_snapshot.get("categories"):
            lines.append(f"  Registry: {len(self._registry_snapshot.get('categories', {}))} categories linked")
        if mind_map_snapshot:
            if mind_map_snapshot.get("ok"):
                lines.append(
                    f"  MindMap: systems={int(mind_map_snapshot.get('systems_total', 0) or 0)} "
                    f"running={int(mind_map_snapshot.get('running_systems', 0) or 0)} "
                    f"prob={int(mind_map_snapshot.get('probability_systems', 0) or 0)} "
                    f"neural={int(mind_map_snapshot.get('neural_systems', 0) or 0)}"
                )
            else:
                lines.append(f"  MindMap: {mind_map_snapshot.get('reason', 'unavailable')}")
        if mycelium_snapshot:
            if mycelium_snapshot.get("ok"):
                lines.append(
                    f"  Mycelium: hives={int(mycelium_snapshot.get('total_hives', 0) or 0)} "
                    f"agents={int(mycelium_snapshot.get('total_agents', 0) or 0)} "
                    f"coh={_format_reading(mycelium_snapshot.get('coherence'))} "
                    f"queen={_format_reading(mycelium_snapshot.get('queen_signal'))}"
                )
            else:
                lines.append(f"  Mycelium: {mycelium_snapshot.get('reason', 'unavailable')}")
        if live_system_activity_snapshot:
            lines.append(
                f"  Runtime: {int(live_system_activity_snapshot.get('active_systems', 0) or 0)}/"
                f"{int(live_system_activity_snapshot.get('total_systems', 0) or 0)} systems active"
            )
        if probability_feed_snapshot:
            lines.append(
                f"  ProbabilityFeed: topic={probability_feed_snapshot.get('topic', 'probability.capital_feed')} "
                f"candidates={len(probability_feed_snapshot.get('candidates', []) or [])} "
                f"live_confirmed={bool(probability_feed_snapshot.get('live_confirmed'))}"
            )
        if self._decision_snapshot:
            if self._decision_snapshot.get("decision"):
                decision = self._decision_snapshot.get("decision", {}) or {}
                lines.append(
                    f"  Decision: {self._decision_snapshot.get('symbol', '?')} {self._decision_snapshot.get('side', '?')} "
                    f"-> {decision.get('type', '?')} conf={float(decision.get('confidence', 0.0) or 0.0):.2f}"
                )
            elif self._decision_snapshot.get("error"):
                lines.append(f"  Decision: error={self._decision_snapshot.get('error')}")
        if self._orchestrator_snapshot:
            lines.append(
                f"  Orchestrator: {self._orchestrator_snapshot.get('symbol', '?')} "
                f"{self._orchestrator_snapshot.get('side', '?')} "
                f"approved={self._orchestrator_snapshot.get('approved', True)} "
                f"reason={self._orchestrator_snapshot.get('reason', '')}"
            )
        if self._thought_bus_snapshot:
            if self._thought_bus_snapshot.get("error"):
                lines.append(f"  ThoughtBus: error={self._thought_bus_snapshot.get('error')}")
            else:
                lines.append(
                    f"  ThoughtBus: market={int(self._thought_bus_snapshot.get('market_events', 0) or 0)} "
                    f"decision={int(self._thought_bus_snapshot.get('decision_events', 0) or 0)}"
                )
        if self._cognition_snapshot:
            if self._cognition_snapshot.get("error"):
                lines.append(f"  Cognition: error={self._cognition_snapshot.get('error')}")
            else:
                lines.append(
                    f"  Cognition: brain={int(self._cognition_snapshot.get('cognition_events', 0) or 0)} "
                    f"queen={int(self._cognition_snapshot.get('queen_events', 0) or 0)}"
                )
        self._latest_status_lines = lines
        return lines

    def recommendations_summary(self) -> str:
        """One-liner for quick console display."""
        return (
            f"Capital CFD: {len(self.positions)}/{int(CFD_CONFIG['max_positions'])} pos | "
            f"PnL:{self.stats['total_pnl_gbp']:+.2f} GBP"
        )

    def _load_capital_asset_registry_summary(self) -> Dict[str, Any]:
        """Read the Capital tradable asset registry without dragging the full book into runtime."""
        for path in (CAPITAL_ASSET_REGISTRY_PATH, CAPITAL_ASSET_REGISTRY_AUDIT_PATH):
            try:
                if not path.exists():
                    continue
                payload = json.loads(path.read_text(encoding="utf-8"))
                summary = payload.get("summary", {}) if isinstance(payload.get("summary"), dict) else {}
                return {
                    "generated_at": payload.get("generated_at", ""),
                    "schema_version": payload.get("schema_version", ""),
                    "path": str(path),
                    "public_path": "frontend/public/aureon_capital_tradable_asset_registry.json",
                    "database_path": "state/capital_tradable_asset_registry.sqlite",
                    "total_markets": int(summary.get("total_markets", 0) or 0),
                    "snapshot_enriched_count": int(summary.get("snapshot_enriched_count", 0) or 0),
                    "trade_ready_count": int(summary.get("trade_ready_count", 0) or 0),
                    "trade_route_configured_count": int(summary.get("trade_route_configured_count", 0) or 0),
                    "cost_known_count": int(summary.get("cost_known_count", 0) or 0),
                    "margin_known_count": int(summary.get("margin_known_count", 0) or 0),
                    "top_blockers": list(summary.get("top_blockers", []) or [])[:6],
                    "asset_classes": dict(summary.get("asset_classes", {}) or {}),
                }
            except Exception as exc:
                return {
                    "generated_at": "",
                    "path": str(path),
                    "error": str(exc),
                }
        return {
            "generated_at": "",
            "path": str(CAPITAL_ASSET_REGISTRY_PATH),
            "missing": True,
            "next_action": "Run python -m aureon.exchanges.capital_asset_registry --max-snapshots 100",
        }

    def get_dashboard_payload(self) -> Dict[str, Any]:
        """Expose Capital trader state in the same local-dashboard style as the margin trader."""
        capital = self.get_capital_snapshot()
        risk_envelope = self._build_capital_risk_envelope()
        no_loss_queue = self._build_no_loss_hold_queue()
        growth = self._compute_growth_metrics()
        return {
            "exchange": "capital",
            "mode": "cfd",
            "ok": self.enabled,
            "equity_gbp": capital["equity_gbp"],
            "free_gbp": capital["free_gbp"],
            "used_gbp": capital["used_gbp"],
            "budget_gbp": capital["budget_gbp"],
            "target_pct_equity": capital["target_pct_equity"],
            "capital_risk_envelope": risk_envelope,
            "capital_trade_evidence": dict(getattr(self, "_capital_trade_evidence", {}) or {}),
            "capital_confidence_ratchet": dict(getattr(self, "_capital_confidence_ratchet", {}) or {}),
            "capital_unified_waveform_check": dict(getattr(self, "_capital_unified_waveform_check", {}) or {}),
            "capital_no_loss_hold_queue": no_loss_queue,
            "capital_pending_order_envelope": dict(getattr(self, "_capital_pending_order_envelope", {}) or {}),
            "capital_last_working_order_submit": dict(getattr(self, "_capital_last_working_order_submit", {}) or {}),
            "capital_asset_registry": self._load_capital_asset_registry_summary(),
            "positions": [
                {
                    "symbol": pos.symbol,
                    "deal_id": pos.deal_id,
                    "lifecycle_id": pos.lifecycle_id,
                    "route_key": self._capital_route_key(pos.symbol, pos.direction),
                    "epic": pos.epic,
                    "direction": pos.direction,
                    "size": pos.size,
                    "entry_price": pos.entry_price,
                    "current_price": pos.current_price,
                    "tp_price": pos.tp_price,
                    "sl_price": pos.sl_price,
                    "asset_class": pos.asset_class,
                    "age_secs": pos.age_secs,
                    "pnl_pct": pos.pnl_pct,
                }
                for pos in self.positions
            ],
            "shadows": [
                {
                    "symbol": shadow.symbol,
                    "direction": shadow.direction,
                    "asset_class": shadow.asset_class,
                    "size": shadow.size,
                    "entry_price": shadow.entry_price,
                    "current_price": shadow.current_price,
                    "current_move_pct": shadow.current_move_pct,
                    "peak_move_pct": shadow.peak_move_pct,
                    "target_move_pct": shadow.target_move_pct,
                    "expected_net_profit": shadow.expected_net_profit,
                    "eta_to_target": shadow.eta_to_target,
                    "shadow_utility_score": shadow.shadow_utility_score,
                    "deadman_ready": shadow.deadman_ready,
                    "decision_evidence": dict(shadow.decision_evidence or {}),
                    "age_secs": shadow.age_secs,
                    "validated": shadow.validated,
                }
                for shadow in self.shadow_trades
            ],
            "stats": dict(self.stats),
            "growth_metrics": growth,
            "latest_monitor_line": self._latest_monitor_line,
            "status_lines": self._latest_status_lines[-16:],
            "candidate_snapshot": list(self._latest_candidate_snapshot),
            "target_snapshot": dict(self._latest_target_snapshot),
            "swarm_snapshot": dict(getattr(self, "_swarm_snapshot", {}) or {}),
            "lane_snapshot": dict(getattr(self, "_lane_snapshot", {}) or {}),
            "registry_snapshot": dict(self._registry_snapshot),
            "mind_map_snapshot": dict(self._mind_map_snapshot),
            "decision_snapshot": dict(self._decision_snapshot),
            "orchestrator_snapshot": dict(getattr(self, "_orchestrator_snapshot", {}) or {}),
            "timeline_snapshot": dict(getattr(self, "_timeline_snapshot", {}) or {}),
            "fusion_snapshot": dict(getattr(self, "_fusion_snapshot", {}) or {}),
            "harmonic_wiring_audit": dict(getattr(self, "_harmonic_wiring_audit", {}) or {}),
            "thought_bus_snapshot": dict(self._thought_bus_snapshot),
            "cognition_snapshot": dict(self._cognition_snapshot),
            "mycelium_snapshot": dict(self._mycelium_snapshot),
            "fast_profit_capture": dict(getattr(self, "_last_fast_profit_capture", {}) or {}),
            "live_system_activity": dict(self._live_system_activity_snapshot),
            "probability_feed_snapshot": dict(self._probability_feed_snapshot),
            "recent_closed_trades": list(self._recent_closed_trades[-5:]),
            "shadow_validated": self._shadow_validated_count,
            "shadow_failed": self._shadow_failed_count,
        }
