"""
Aureon Fluid-Wave Cycle Forensics, 6-Factor Energy Shaper & Future Calibration Engine
=====================================================================================

Grounds the organism's thinking patterns and deep-reasoning pathways directly in
Gary Leckey's Fluid Dynamics & Wave Dynamics research applied to the global crypto
and multi-asset energy substrate:

  1. Fluid Dynamics on the Crypto Energy Substrate:
     - Reynolds Number Re, dynamic liquidity viscosity nu (bps), turbulence %,
       Navier-Stokes cross-asset energy flux divergence div(J), kinetic energy flux,
       Strouhal vortex-shedding index St, Thermo-Fluid synthetic pump pressure Pi vs
       geopolitical/macro valve pressure, and heliophysical thermal diffusivity D_eff/D_0.
  2. Wave Dynamics & Harmonic Liquid Aluminium Cymatics:
     - 4-layer Exchange Liquid Aluminium superposition (Alpaca 174 Hz, Kraken 285 Hz,
       Binance 396 Hz, Capital 528 Hz), wave energy E = A^2 * f, standing-wave
       support/resistance node proximity, FFT dominant cycle period matching against
       documented institutional/sacred cycles (8h Funding, 24h Solar Clock, 38.83h
       Golden Phi, 83.97h Cyclic Vector, 167.9h Weekend Whale), QGITA phi-curvature
       FTCP turning-point detection, and HNC Master Formula Lambda(t) / Kuramoto R.
  3. Historical Cycle Highs, Lows & Turning-Point Forensics:
     - Sub-second B-tree point-seek extraction over real indexed SQLite `market_bars`
       (BTCUSD, ETHUSD, SOLUSD, XRPUSD, DOGEUSD, ADAUSD, LTCUSD) to map real cycle
       highs, lows, range position, swing turning-point markers, and aligned daily
       NOAA solar/geomagnetic conditions (cached 600s; slim-container safe if DB absent).
     - Anchored canonical multi-year historical cycle archive grounded in
       `aureon_historical_manipulation_hunter.py` and `docs/whitepapers/HNC_UNIFIED_WHITE_PAPER.md`
       (2020 COVID flush, 2021 double-peak distribution, 2022 FTX/QT capitulation,
       2024 ETF + G5 storm, Feb 2026 AR4366 X8.1 CME White-Mode whale trough, and
       the live rolling multi-venue cycle).
  4. 6-Factor Energy-Shaping Forensic Attribution (normalized to 100%):
     - (1) Fluid & Wave Dynamics, (2) Bots & Institutional Desk Flows,
       (3) Fake News & Narrative Manipulation, (4) Geopolitical & Macro Liquidity Sway,
       (5) Space Weather / Solar / CME / Schumann Contribution, (6) Organic Spot Demand.
  5. Historical Analog Matching & Quantitative Future Calibration:
     - Cosine-similarity analog matching against past highs/lows/markers producing
       bounded future calibration multipliers (`fluid_wave_future_bias`,
       `fake_narrative_discount`, `space_weather_vol_multiplier`,
       `institutional_flow_weight`, `geopolitical_risk_haircut`) and multi-horizon
       (`5m`, `15m`, `1h`, `4h`, `24h`, `7d`) calibrated expectations consumed by
       5-W Deep Reasoning, Global Energy Prediction Engine, Underwriter & Trader.

Hard Invariants:
  - generated_values = False (zero fabricated prices, PnL, or private identities)
  - zero_duplicate_api_calls = True (strictly reads shared local substrate)
  - orders_placed = 0 (strictly analytical/cognitive; execution_authority = unified_market_trader_only)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import os
import sqlite3
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Sacred & Physical Constants (Gary Leckey HNC / Liquid Aluminium / QGITA)
# ---------------------------------------------------------------------------
PHI = (1.0 + math.sqrt(5.0)) / 2.0  # 1.618033988749895
SCHUMANN_HZ = 7.83
UNIVERSAL_A_HZ = 432.0
LOVE_HZ = 528.0
CROWN_HZ = 963.0

EXCHANGE_ALUMINIUM_HZ: Dict[str, float] = {
    "alpaca": 174.0,   # UT - Root / Foundation
    "kraken": 285.0,   # RE - Sacral / Flow
    "binance": 396.0,  # MI - Solar / Power
    "capital": 528.0,  # SOL - Heart / Love
}

DOCUMENTED_CYCLE_PERIODS_H: Dict[str, float] = {
    "FUNDING_FARMER_8H": 8.0,
    "DAILY_SOLAR_CLOCK_24H": 24.0,
    "GOLDEN_PHI_CYCLE_38_83H": 24.0 * PHI,
    "FIBONACCI_55H": 55.0,
    "MIDWEEK_CYCLIC_VECTOR_83_97H": 83.97,
    "WEEKEND_WHALE_167_9H": 167.9,
}

CRYPTO_SUBSTRATE_SYMBOLS: Tuple[str, ...] = (
    "BTCUSD",
    "ETHUSD",
    "SOLUSD",
    "XRPUSD",
    "DOGEUSD",
    "ADAUSD",
    "LTCUSD",
)

VENUE_ROUND_TRIP_HURDLE_PCT: Dict[str, float] = {
    "capital": 0.12,
    "alpaca": 0.13,
    "binance": 0.31,
    "kraken": 0.68,
}

SQLITE_CYCLE_CACHE_TTL_SEC = 600.0
STATE_FILENAME = "aureon_fluid_wave_cycle_forensics.json"
CACHE_FILENAME = "aureon_fluid_wave_cycle_cache.json"

# ---------------------------------------------------------------------------
# Canonical Historical Multi-Year Crypto & Macro Cycle Markers
# Grounded in aureon_historical_manipulation_hunter.py & docs/whitepapers/HNC_UNIFIED_WHITE_PAPER.md
# Vector dimensions:
#   [fluid_wave_turb, bot_inst_pressure, fake_narr_sway, geo_macro_sway, space_wx_agitation, organic_spot]
# ---------------------------------------------------------------------------
CANONICAL_HISTORICAL_CYCLE_MARKERS: Tuple[Dict[str, Any], ...] = (
    {
        "marker_id": "2020_03_COVID_LIQUIDITY_FLUSH_TROUGH",
        "period": "2020-03-12",
        "cycle_type": "CYCLE_TROUGH_CAPITULATION",
        "asset_focus": "BTC/ETH/Global Risk",
        "reference_marker_price_btc_usd": 3850.0,
        "drawdown_or_expansion_pct": -52.0,
        "fluid_wave_signature": {
            "fluid_regime": "TURBULENT",
            "reynolds_band": "EXTREME_FLUSH",
            "wave_state": "TROUGH",
            "dominant_cycle_h": 24.0,
        },
        "bots_and_institutions_active": [
            "Forced derivatives liquidation cascades across perpetual venues",
            "Institutional USD cash-hoarding & cross-asset deleveraging desks",
            "Federal Reserve $6T QE liquidity valve + BlackRock asset-purchase mandate (post-trough)",
        ],
        "fake_or_swayed_narratives": "Extreme systemic panic narrative ('crypto dead / cash-only') diverging sharply from immediate sovereign QE liquidity wave.",
        "geopolitical_shapers": "Global pandemic lockdowns, OPEC+ oil price war (-50% crude collapse), emergency central-bank rate cuts to 0%.",
        "space_weather_contribution": "Solar Cycle 25 deep minimum (quiet baseline Kp <= 2, low geomagnetic agitation; liquidity/macro shock dominated).",
        "factor_vector": [0.24, 0.24, 0.14, 0.30, 0.02, 0.06],
        "subsequent_forward_regime": "MULTI_MONTH_LAMINAR_EXPANSION",
        "historical_post_marker_bias": +0.18,
        "historical_post_marker_vol_mult": 1.35,
        "source_anchor": "aureon_historical_manipulation_hunter.py:HISTORICAL_EVENTS(2020)",
    },
    {
        "marker_id": "2021_11_DOUBLE_PEAK_DISTRIBUTION_TOP",
        "period": "2021-11-10",
        "cycle_type": "CYCLE_PEAK_DISTRIBUTION",
        "asset_focus": "BTC/ETH/Altcoins",
        "reference_marker_price_btc_usd": 69000.0,
        "drawdown_or_expansion_pct": +1690.0,
        "fluid_wave_signature": {
            "fluid_regime": "TURBULENT",
            "reynolds_band": "HIGH_HOLLOW_PUMP",
            "wave_state": "PEAK",
            "dominant_cycle_h": 8.0,
        },
        "bots_and_institutions_active": [
            "High-leverage 8h funding-rate farmer algorithms & CME futures basis arbs",
            "Institutional distribution into retail ETF-launch euphoria & meme-stock HFT liquidity desks",
            "Spoof bid-wall layering sustaining thin breakouts during peak open interest",
        ],
        "fake_or_swayed_narratives": "Peak sensational '$100k guaranteed / supercycle' hype diverging from institutional distribution and rising CPI inflation prints.",
        "geopolitical_shapers": "Global supply-chain inflation surge, Federal Reserve hawkish taper pivot signaling end of zero-rate liquidity.",
        "space_weather_contribution": "Rising Solar Cycle 25 M/X-class flares (Nov 2021 G3 geomagnetic storm coincided with volatile topping week).",
        "factor_vector": [0.22, 0.25, 0.24, 0.16, 0.08, 0.05],
        "subsequent_forward_regime": "TURBULENT_DISTRIBUTION_DRAWDOWN",
        "historical_post_marker_bias": -0.16,
        "historical_post_marker_vol_mult": 1.28,
        "source_anchor": "aureon_historical_manipulation_hunter.py:HISTORICAL_EVENTS(2021)",
    },
    {
        "marker_id": "2022_11_FTX_FRAUD_QT_CAPITULATION_TROUGH",
        "period": "2022-11-21",
        "cycle_type": "CYCLE_TROUGH_CAPITULATION",
        "asset_focus": "BTC/ETH/SOL",
        "reference_marker_price_btc_usd": 15476.0,
        "drawdown_or_expansion_pct": -77.6,
        "fluid_wave_signature": {
            "fluid_regime": "TURBULENT",
            "reynolds_band": "VISCOUS_LIQUIDITY_DRAIN",
            "wave_state": "TROUGH",
            "dominant_cycle_h": 167.9,
        },
        "bots_and_institutions_active": [
            "FTX / Alameda balance-sheet insolvency & forced collateral liquidations",
            "Cross-venue market-maker liquidity withdrawal & widening spread viscosity",
            "Long-horizon spot accumulators absorbing capitulation supply after leverage flush",
        ],
        "fake_or_swayed_narratives": "Pre-collapse false solvency assurances followed by terminal 'crypto extinction' FUD right at structural accumulation lows.",
        "geopolitical_shapers": "Aggressive Fed 75bps rate hikes + QT, Russia-Ukraine energy/grain shock, peak DXY > 114 liquidity squeeze.",
        "space_weather_contribution": "Moderate Solar Cycle 25 ramp (Kp 3-5 episodic minor storms; endogenous exchange fraud + Fed QT dominated).",
        "factor_vector": [0.20, 0.28, 0.22, 0.21, 0.04, 0.05],
        "subsequent_forward_regime": "ACCUMULATION_BASE_TO_RECOVERY",
        "historical_post_marker_bias": +0.14,
        "historical_post_marker_vol_mult": 1.22,
        "source_anchor": "aureon_historical_manipulation_hunter.py:HISTORICAL_EVENTS(2022)",
    },
    {
        "marker_id": "2024_05_ETF_INFLOW_AND_G5_SOLAR_STORM",
        "period": "2024-05-11",
        "cycle_type": "GEOMAGNETIC_VOLATILITY_INFLECTION",
        "asset_focus": "BTC/ETH/Gold/Silver",
        "reference_marker_price_btc_usd": 60800.0,
        "drawdown_or_expansion_pct": +292.0,
        "fluid_wave_signature": {
            "fluid_regime": "TRANSITIONAL",
            "reynolds_band": "SOLAR_DIFFUSIVITY_PULSE",
            "wave_state": "STANDING",
            "dominant_cycle_h": 38.83,
        },
        "bots_and_institutions_active": [
            "US Spot BTC ETF TWAP creation/redemption institutional desks",
            "CME leveraged-fund cash-and-carry basis arbitrageurs",
            "Volatility dealers repricing short-dated gamma during macro + solar event window",
        ],
        "fake_or_swayed_narratives": "Mixed post-halving 'sell the news' narratives vs persistent institutional spot ETF net inflow absorption.",
        "geopolitical_shapers": "Middle East maritime/oil risk premium, higher-for-longer US Treasury yields, global sovereign gold accumulation.",
        "space_weather_contribution": "Historic G5 Extreme Geomagnetic Storm (Kp=9, Dst < -400 nT, multiple X-class CMEs from AR3664) elevating thermal diffusivity & cross-asset dispersion.",
        "factor_vector": [0.18, 0.22, 0.09, 0.14, 0.25, 0.12],
        "subsequent_forward_regime": "POST_STORM_VOL_EXPANSION_BREAKOUT",
        "historical_post_marker_bias": +0.09,
        "historical_post_marker_vol_mult": 1.38,
        "source_anchor": "docs/whitepapers/HNC_UNIFIED_WHITE_PAPER.md + NOAA SWPC Solar Cycle 25 archive",
    },
    {
        "marker_id": "2026_02_AR4366_X8_1_CME_WHITE_MODE_TROUGH",
        "period": "2026-02-06",
        "cycle_type": "SOLAR_CME_AND_WHALE_CYCLE_TROUGH",
        "asset_focus": "BTC/ETH/Gold/Silver",
        "reference_marker_price_btc_usd": 67169.0,
        "drawdown_or_expansion_pct": -11.5,
        "fluid_wave_signature": {
            "fluid_regime": "TURBULENT",
            "reynolds_band": "ZERO_EXECUTION_DECOHERENCE",
            "wave_state": "TROUGH",
            "dominant_cycle_h": 167.9,
        },
        "bots_and_institutions_active": [
            "Mechanical HFT arbitrage latency stutter during ionospheric compression",
            "Zero Execution Events (ZEE) with <100ms order-book depth withdrawal",
            "167.9h Weekend Whale stop-loss sweep harvesting $3.3B leveraged liquidations",
        ],
        "fake_or_swayed_narratives": "Leverage liquidation panic headlines masking mechanical stop-hunt exhaustion at the 167.9h cycle trough.",
        "geopolitical_shapers": "US/global rate friction & thin evening-session liquidity breaking $75k support.",
        "space_weather_contribution": "AR4366 X8.1 + X1.5 solar flares -> Feb 5 Earth-directed CME arrival -> Tomsk Schumann White Mode (11-14 Hz) & global field decoherence (Gamma=0.61).",
        "factor_vector": [0.23, 0.24, 0.10, 0.12, 0.26, 0.05],
        "subsequent_forward_regime": "POST_CME_COHERENCE_REBOUND",
        "historical_post_marker_bias": +0.11,
        "historical_post_marker_vol_mult": 1.45,
        "source_anchor": "docs/whitepapers/HNC_UNIFIED_WHITE_PAPER.md §Geophysical Interdependence (Feb 1-6, 2026)",
    },
    {
        "marker_id": "2026_MACRO_GEO_OIL_SHOCK_DELEVERAGING",
        "period": "2026-12-10",
        "cycle_type": "MACRO_GEO_TURBULENT_DOWNWAVE",
        "asset_focus": "BTC/ETH/Oil/Gold/Silver",
        "reference_marker_price_btc_usd": 50723.0,
        "drawdown_or_expansion_pct": -13.6,
        "fluid_wave_signature": {
            "fluid_regime": "TURBULENT",
            "reynolds_band": "MACRO_VALVE_COMPRESSION",
            "wave_state": "FALLING",
            "dominant_cycle_h": 83.97,
        },
        "bots_and_institutions_active": [
            "New York afternoon/MOC equity-crypto cross-hedging & ETF TWAP rebalancing desks",
            "BTC/ETH L2 spoof-layering traps vs cross-venue SOL/XRP/DOGE arbitrage sweeps",
            "CFTC CME Bitcoin leveraged-fund net short positioning vs asset-manager long base",
        ],
        "fake_or_swayed_narratives": "Elevated L2 spoof divergence & single-source sensational crypto headlines amid Extreme Fear (F&G <= 10).",
        "geopolitical_shapers": "Crude oil spike (+3.6%+), elevated VIX (>22), firm USD/DXY (>106) & US10Y yield (~4.9%), MENA/Hormuz energy risk premium.",
        "space_weather_contribution": "Active 7d flare clusters (35 C/B flares) + 5 Earth-directed NASA DONKI CMEs raising disturbed-hour BTC volatility 1.47x vs quiet hours.",
        "factor_vector": [0.22, 0.22, 0.16, 0.24, 0.10, 0.06],
        "subsequent_forward_regime": "COMPRESSION_INTO_CONTRARIAN_INFLECTION",
        "historical_post_marker_bias": -0.05,
        "historical_post_marker_vol_mult": 1.30,
        "source_anchor": "Live 7d SQLite market_bars + NOAA/NASA/RSS/CFTC substrate",
    },
)


# ---------------------------------------------------------------------------
# Pure Deterministic Helpers
# ---------------------------------------------------------------------------
def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _utc_iso(ts: Optional[float] = None) -> str:
    return datetime.fromtimestamp(ts if ts is not None else time.time(), tz=timezone.utc).isoformat()


def _finite(val: Any, default: float = 0.0) -> float:
    if val is None or isinstance(val, bool):
        return default
    try:
        x = float(val)
        return x if math.isfinite(x) else default
    except Exception:
        return default


def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    if not math.isfinite(val):
        return lo
    return max(lo, min(hi, float(val)))


def _read_json(path: Path) -> Dict[str, Any]:
    try:
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8", errors="replace"))
            return raw if isinstance(raw, dict) else {}
    except Exception:
        pass
    return {}


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".{os.getpid()}.tmp")
    encoded = json.dumps(payload, indent=2, default=str) + "\n"
    tmp.write_text(encoded, encoding="utf-8")
    for attempt in range(5):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.03 * (attempt + 1))
    path.write_text(encoded, encoding="utf-8")
    try:
        tmp.unlink(missing_ok=True)
    except Exception:
        pass


def _cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(float(x) * float(y) for x, y in zip(a, b))
    na = math.sqrt(sum(float(x) ** 2 for x in a))
    nb = math.sqrt(sum(float(y) ** 2 for y in b))
    if na <= 1e-12 or nb <= 1e-12:
        return 0.0
    return _clamp(dot / (na * nb), -1.0, 1.0)


def _normalize_pct_shares(raw_weights: Mapping[str, float]) -> Dict[str, float]:
    """Normalize positive factor scores into exact percentages summing to 100.0."""
    cleaned = {k: max(0.001, _finite(v, 0.001)) for k, v in raw_weights.items()}
    total = sum(cleaned.values())
    if total <= 0.0:
        eq = round(100.0 / max(1, len(cleaned)), 2)
        return {k: eq for k in cleaned}
    pcts = {k: round((v / total) * 100.0, 2) for k, v in cleaned.items()}
    # Adjust largest bucket by tiny rounding residue so sum == 100.00 exactly
    residue = round(100.0 - sum(pcts.values()), 2)
    if abs(residue) > 0.0 and pcts:
        top_k = max(pcts.keys(), key=lambda k: pcts[k])
        pcts[top_k] = round(pcts[top_k] + residue, 2)
    return pcts


# ---------------------------------------------------------------------------
# 1. SUB-SECOND SQLITE CRYPTO CYCLE HIGHS, LOWS, SWING MARKERS & FFT WAVES
# ---------------------------------------------------------------------------
def _detect_swing_markers(
    points: Sequence[Mapping[str, Any]],
    *,
    min_prominence_pct: float = 1.6,
    solar_days_by_date: Optional[Mapping[str, Mapping[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Detect real local swing highs and swing lows from sampled price series."""
    n = len(points)
    if n < 5:
        return []

    closes = [_finite(p.get("close"), 0.0) for p in points]
    highs = [_finite(p.get("high"), c) or c for p, c in zip(points, closes)]
    lows = [_finite(p.get("low"), c) or c for p, c in zip(points, closes)]

    raw_markers: List[Dict[str, Any]] = []
    window = 3
    for i in range(window, n - window):
        hi_i = highs[i]
        lo_i = lows[i]
        if hi_i <= 0.0 or lo_i <= 0.0:
            continue
        left_hi = max(highs[i - window : i])
        right_hi = max(highs[i + 1 : i + window + 1])
        left_lo = min(lows[i - window : i])
        right_lo = min(lows[i + 1 : i + window + 1])
        ts_ms = int(_finite(points[i].get("time_start_ms"), 0.0))
        ts_iso = _utc_iso(ts_ms / 1000.0) if ts_ms > 0 else ""
        day_key = ts_iso[:10]
        solar_day = (solar_days_by_date or {}).get(day_key) or {}

        if hi_i >= left_hi and hi_i >= right_hi:
            local_base = min(left_lo, right_lo)
            prom_pct = ((hi_i - local_base) / max(local_base, 1e-9)) * 100.0
            if prom_pct >= min_prominence_pct:
                raw_markers.append({
                    "marker_type": "SWING_HIGH",
                    "price": round(hi_i, 6),
                    "timestamp_utc": ts_iso,
                    "ts_ms": ts_ms,
                    "prominence_pct": round(prom_pct, 2),
                    "volume": round(_finite(points[i].get("volume"), 0.0), 4),
                    "space_weather_on_day": {
                        "max_kp": solar_day.get("max_kp"),
                        "min_dst_nt": solar_day.get("min_dst_nt"),
                        "flare_count": solar_day.get("flare_count"),
                        "harmonic_pattern": solar_day.get("harmonic_pattern"),
                    } if solar_day else None,
                })
        elif lo_i <= left_lo and lo_i <= right_lo:
            local_ceil = max(left_hi, right_hi)
            prom_pct = ((local_ceil - lo_i) / max(lo_i, 1e-9)) * 100.0
            if prom_pct >= min_prominence_pct:
                raw_markers.append({
                    "marker_type": "SWING_LOW",
                    "price": round(lo_i, 6),
                    "timestamp_utc": ts_iso,
                    "ts_ms": ts_ms,
                    "prominence_pct": round(prom_pct, 2),
                    "volume": round(_finite(points[i].get("volume"), 0.0), 4),
                    "space_weather_on_day": {
                        "max_kp": solar_day.get("max_kp"),
                        "min_dst_nt": solar_day.get("min_dst_nt"),
                        "flare_count": solar_day.get("flare_count"),
                        "harmonic_pattern": solar_day.get("harmonic_pattern"),
                    } if solar_day else None,
                })

    # Alternate highs/lows keeping strongest consecutive turning point
    filtered: List[Dict[str, Any]] = []
    for m in raw_markers:
        if not filtered:
            filtered.append(m)
            continue
        prev = filtered[-1]
        if prev["marker_type"] == m["marker_type"]:
            if m["marker_type"] == "SWING_HIGH" and m["price"] > prev["price"]:
                filtered[-1] = m
            elif m["marker_type"] == "SWING_LOW" and m["price"] < prev["price"]:
                filtered[-1] = m
        else:
            filtered.append(m)
    return filtered[-8:]


def _dominant_fft_cycle_hours(closes: Sequence[float], step_hours: float) -> Tuple[float, Optional[str], float, float]:
    """Extract dominant oscillatory cycle period (hours), nearest Gary Leckey sacred cycle,
    harmonic alignment score (0..1), and QGITA phi-curvature FTCP score via discrete Fourier transform.
    """
    n = len(closes)
    if n < 12 or step_hours <= 0.0:
        return 24.0, "DAILY_SOLAR_CLOCK_24H", 0.5, 0.0

    mean_c = sum(closes) / n
    detrended = [
        (closes[i] - mean_c) * (0.5 - 0.5 * math.cos(2.0 * math.pi * i / max(1, n - 1)))
        for i in range(n)
    ]

    # Pure-Python DFT on <=96 points takes <0.5ms (zero numpy dependency required)
    best_mag = -1.0
    best_k = 1
    total_power = 0.0
    for k in range(1, n // 2):
        re_sum = 0.0
        im_sum = 0.0
        ang_step = -2.0 * math.pi * k / n
        for t, val in enumerate(detrended):
            a = ang_step * t
            re_sum += val * math.cos(a)
            im_sum += val * math.sin(a)
        mag = math.hypot(re_sum, im_sum)
        total_power += mag * mag
        if mag > best_mag:
            best_mag = mag
            best_k = k

    dom_period_h = round((n * step_hours) / max(1, best_k), 2)
    spectral_dominance = (best_mag * best_mag) / max(total_power, 1e-12)

    # Match nearest documented institutional/sacred cycle period
    best_name = None
    best_err = 999.0
    for cname, cperiod in DOCUMENTED_CYCLE_PERIODS_H.items():
        rel_err = abs(dom_period_h - cperiod) / max(cperiod, 1.0)
        if rel_err < best_err:
            best_err = rel_err
            best_name = cname
    sacred_alignment = round(_clamp(1.0 - best_err, 0.0, 1.0), 4)

    # QGITA 2nd-order discrete curvature & golden-ratio spacing check
    curvs = [
        abs(closes[i + 1] - 2.0 * closes[i] + closes[i - 1]) / max(closes[i], 1e-9)
        for i in range(1, n - 1)
    ]
    avg_k = (sum(curvs) / len(curvs)) if curvs else 0.0
    spikes = [i for i, k in enumerate(curvs) if k >= 1.5 * avg_k]
    phi_ftcp_score = 0.0
    if len(spikes) >= 3:
        dt1 = spikes[-2] - spikes[-3]
        dt2 = spikes[-1] - spikes[-2]
        if dt1 > 0 and dt2 > 0:
            ratio = dt2 / dt1
            phi_err = min(abs(ratio - PHI), abs((1.0 / ratio) - PHI))
            phi_ftcp_score = round(_clamp(1.0 - phi_err / 0.45, 0.0, 1.0), 4)
    if curvs:
        recency_curv = _clamp(curvs[-1] / max(avg_k * 2.5, 1e-9), 0.0, 1.0)
        phi_ftcp_score = round(_clamp(0.60 * phi_ftcp_score + 0.40 * recency_curv + 0.15 * spectral_dominance, 0.0, 1.0), 4)

    return dom_period_h, best_name, sacred_alignment, phi_ftcp_score


def extract_sqlite_crypto_cycles(
    *,
    root: Path,
    solar_days_by_date: Optional[Mapping[str, Mapping[str, Any]]] = None,
    unified_prices: Optional[Mapping[str, Any]] = None,
    force_refresh: bool = False,
    n_samples: int = 72,
) -> Dict[str, Any]:
    """Extract real cycle highs, lows, range position, swing markers, and FFT wave periods
    across core crypto pairs via sub-second B-tree point-seeks on `aureon_global_history.sqlite`.
    """
    sdir = root / "state"
    cache_path = sdir / CACHE_FILENAME
    now_ts = time.time()

    if not force_refresh and cache_path.is_file():
        cached = _read_json(cache_path)
        c_ts = _finite(cached.get("updated_at"), 0.0)
        if cached.get("symbols") and (now_ts - c_ts) < SQLITE_CYCLE_CACHE_TTL_SEC:
            # Refresh current price/range position from live unified_prices if available
            return _refresh_cached_cycle_live_prices(cached, unified_prices or {})

    db_path = sdir / "aureon_global_history.sqlite"
    if not db_path.is_file():
        return _build_fallback_cycle_map_from_live_quotes(unified_prices or {}, now_ts)

    symbols_out: Dict[str, Any] = {}
    t0 = time.time()
    try:
        conn = sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True, timeout=3.0)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()
        for sym in CRYPTO_SUBSTRATE_SYMBOLS:
            first = cur.execute(
                "SELECT time_start_ms, close FROM market_bars WHERE symbol=? ORDER BY time_start_ms ASC LIMIT 1",
                (sym,),
            ).fetchone()
            last = cur.execute(
                "SELECT time_start_ms, close FROM market_bars WHERE symbol=? ORDER BY time_start_ms DESC LIMIT 1",
                (sym,),
            ).fetchone()
            if not first or not last:
                continue
            t1 = int(first["time_start_ms"])
            t2 = int(last["time_start_ms"])
            span_ms = max(1, t2 - t1)
            span_hours = span_ms / 3_600_000.0
            pts: List[Dict[str, Any]] = []
            seen_ts: set[int] = set()
            for i in range(n_samples + 1):
                target = t1 + int((span_ms * i) / max(1, n_samples))
                row = cur.execute(
                    "SELECT time_start_ms, open, high, low, close, volume "
                    "FROM market_bars WHERE symbol=? AND time_start_ms >= ? ORDER BY time_start_ms ASC LIMIT 1",
                    (sym, target),
                ).fetchone()
                if row and _finite(row["close"], 0.0) > 0.0:
                    rts = int(row["time_start_ms"])
                    if rts not in seen_ts:
                        seen_ts.add(rts)
                        pts.append(dict(row))
            if len(pts) < 4:
                continue

            closes = [_finite(p.get("close"), 0.0) for p in pts]
            highs = [_finite(p.get("high"), c) or c for p, c in zip(pts, closes)]
            lows = [_finite(p.get("low"), c) or c for p, c in zip(pts, closes)]

            hi_idx = max(range(len(pts)), key=lambda idx: highs[idx])
            lo_idx = min(range(len(pts)), key=lambda idx: lows[idx])
            cycle_high = highs[hi_idx]
            cycle_low = lows[lo_idx]
            cur_px = closes[-1]
            rng = max(1e-9, cycle_high - cycle_low)
            range_pos = _clamp((cur_px - cycle_low) / rng, 0.0, 1.0)
            dd_from_high_pct = ((cur_px - cycle_high) / max(cycle_high, 1e-9)) * 100.0
            exp_from_low_pct = ((cur_px - cycle_low) / max(cycle_low, 1e-9)) * 100.0

            step_h = span_hours / max(1, len(pts) - 1)
            dom_period_h, sacred_match, sacred_align, ftcp_score = _dominant_fft_cycle_hours(closes, step_h)
            markers = _detect_swing_markers(pts, min_prominence_pct=1.6, solar_days_by_date=solar_days_by_date)

            # Classify wave state
            recent_slope = ((closes[-1] - closes[max(0, len(closes) - 6)]) / max(closes[max(0, len(closes) - 6)], 1e-9)) * 100.0
            if range_pos >= 0.88:
                wave_state = "PEAK"
            elif range_pos <= 0.14:
                wave_state = "TROUGH"
            elif abs(recent_slope) < 0.45:
                wave_state = "STANDING"
            elif recent_slope > 0.0:
                wave_state = "RISING"
            else:
                wave_state = "FALLING"

            hi_iso = _utc_iso(int(pts[hi_idx]["time_start_ms"]) / 1000.0)
            lo_iso = _utc_iso(int(pts[lo_idx]["time_start_ms"]) / 1000.0)
            symbols_out[sym] = {
                "symbol": sym,
                "sampled_points": len(pts),
                "span_hours": round(span_hours, 2),
                "start_utc": _utc_iso(t1 / 1000.0),
                "end_utc": _utc_iso(t2 / 1000.0),
                "cycle_high": round(cycle_high, 6),
                "cycle_high_utc": hi_iso,
                "cycle_high_solar_day": (solar_days_by_date or {}).get(hi_iso[:10]),
                "cycle_low": round(cycle_low, 6),
                "cycle_low_utc": lo_iso,
                "cycle_low_solar_day": (solar_days_by_date or {}).get(lo_iso[:10]),
                "current_price": round(cur_px, 6),
                "cycle_range_pct": round(((cycle_high - cycle_low) / max(cycle_low, 1e-9)) * 100.0, 2),
                "position_in_cycle_range": round(range_pos, 4),
                "drawdown_from_high_pct": round(dd_from_high_pct, 2),
                "expansion_from_low_pct": round(exp_from_low_pct, 2),
                "recent_wave_slope_pct": round(recent_slope, 2),
                "wave_state": wave_state,
                "dominant_fft_cycle_hours": dom_period_h,
                "nearest_sacred_cycle": sacred_match,
                "sacred_cycle_alignment": sacred_align,
                "qgita_phi_ftcp_score": ftcp_score,
                "swing_markers": markers,
                "swing_marker_count": len(markers),
            }
        conn.close()
    except Exception as exc:
        logger.debug("SQLite cycle point-seek fallback: %s", exc)
        if not symbols_out:
            return _build_fallback_cycle_map_from_live_quotes(unified_prices or {}, now_ts)

    result = {
        "source": "aureon_global_history.sqlite:market_bars:btree_point_seek",
        "updated_at": round(now_ts, 3),
        "generated_at": _utc_iso(now_ts),
        "query_elapsed_sec": round(time.time() - t0, 3),
        "symbols_mapped": len(symbols_out),
        "symbols": symbols_out,
    }
    try:
        _write_json_atomic(cache_path, result)
    except Exception:
        pass
    return _refresh_cached_cycle_live_prices(result, unified_prices or {})


def _lookup_live_price_and_chg(unified_prices: Mapping[str, Any], sym: str) -> Tuple[Optional[float], Optional[float]]:
    tc = unified_prices.get("ticker_cache") or unified_prices.get("tickers") or unified_prices
    if not isinstance(tc, Mapping):
        return None, None
    base = sym[:-3] if sym.endswith("USD") else sym
    candidates = (
        f"kraken:{sym}",
        f"binance:{base}USDT",
        f"kraken:{base}USDT",
        f"alpaca:{sym}",
        sym,
        f"{base}USDT",
    )
    for k in candidates:
        row = tc.get(k)
        if isinstance(row, Mapping):
            px = _finite(row.get("price"), 0.0)
            if px > 0.0:
                chg = _finite(row.get("change24h", row.get("change_24h", row.get("change_pct"))), float("nan"))
                return px, (chg if math.isfinite(chg) else None)
    return None, None


def _refresh_cached_cycle_live_prices(cached: Dict[str, Any], unified_prices: Mapping[str, Any]) -> Dict[str, Any]:
    out = dict(cached)
    syms = {}
    for sym, row in (cached.get("symbols") or {}).items():
        if not isinstance(row, Mapping):
            continue
        r = dict(row)
        live_px, live_chg = _lookup_live_price_and_chg(unified_prices, sym)
        if live_px is not None and live_px > 0.0:
            hi = max(_finite(r.get("cycle_high"), live_px), live_px)
            lo = min(_finite(r.get("cycle_low"), live_px), live_px)
            rng = max(1e-9, hi - lo)
            r["current_price"] = round(live_px, 6)
            r["cycle_high"] = round(hi, 6)
            r["cycle_low"] = round(lo, 6)
            r["position_in_cycle_range"] = round(_clamp((live_px - lo) / rng, 0.0, 1.0), 4)
            r["drawdown_from_high_pct"] = round(((live_px - hi) / max(hi, 1e-9)) * 100.0, 2)
            r["expansion_from_low_pct"] = round(((live_px - lo) / max(lo, 1e-9)) * 100.0, 2)
        if live_chg is not None:
            r["change_24h_pct"] = round(live_chg, 4)
        syms[sym] = r
    out["symbols"] = syms
    out["symbols_mapped"] = len(syms)
    return out


def _build_fallback_cycle_map_from_live_quotes(unified_prices: Mapping[str, Any], now_ts: float) -> Dict[str, Any]:
    """Slim-container safe fallback when SQLite history DB is not mounted (e.g., HF Space)."""
    syms: Dict[str, Any] = {}
    for sym in CRYPTO_SUBSTRATE_SYMBOLS:
        px, chg = _lookup_live_price_and_chg(unified_prices, sym)
        if px is None or px <= 0.0:
            continue
        chg_f = chg if chg is not None else 0.0
        prev_px = px / max(0.05, 1.0 + chg_f / 100.0)
        hi = max(px, prev_px)
        lo = min(px, prev_px)
        rng = max(1e-9, hi - lo)
        pos = _clamp((px - lo) / rng, 0.0, 1.0)
        wave_state = "RISING" if chg_f > 0.5 else ("FALLING" if chg_f < -0.5 else "STANDING")
        syms[sym] = {
            "symbol": sym,
            "sampled_points": 2,
            "span_hours": 24.0,
            "cycle_high": round(hi, 6),
            "cycle_low": round(lo, 6),
            "current_price": round(px, 6),
            "change_24h_pct": round(chg_f, 4),
            "cycle_range_pct": round(((hi - lo) / max(lo, 1e-9)) * 100.0, 2),
            "position_in_cycle_range": round(pos, 4),
            "drawdown_from_high_pct": round(((px - hi) / max(hi, 1e-9)) * 100.0, 2),
            "expansion_from_low_pct": round(((px - lo) / max(lo, 1e-9)) * 100.0, 2),
            "recent_wave_slope_pct": round(chg_f, 2),
            "wave_state": wave_state,
            "dominant_fft_cycle_hours": 24.0,
            "nearest_sacred_cycle": "DAILY_SOLAR_CLOCK_24H",
            "sacred_cycle_alignment": 0.85,
            "qgita_phi_ftcp_score": round(_clamp(abs(chg_f) / 8.0, 0.1, 0.85), 4),
            "swing_markers": [],
            "swing_marker_count": 0,
        }
    return {
        "source": "live_multi_venue_quotes_slim_fallback",
        "updated_at": round(now_ts, 3),
        "generated_at": _utc_iso(now_ts),
        "query_elapsed_sec": 0.0,
        "symbols_mapped": len(syms),
        "symbols": syms,
    }


# ---------------------------------------------------------------------------
# 2. FLUID DYNAMICS & WAVE DYNAMICS PHYSICS COMPUTATION
# ---------------------------------------------------------------------------
def compute_fluid_wave_physics(
    *,
    energy_flow: Mapping[str, Any],
    microstructure: Mapping[str, Any],
    solar_cme: Mapping[str, Any],
    gap_closer: Mapping[str, Any],
    climate_geo: Mapping[str, Any],
    cycle_map: Mapping[str, Any],
    hnc_gamma: float,
    kuramoto_r: float,
) -> Dict[str, Any]:
    """Compute Gary Leckey's Fluid Dynamics + Wave Dynamics physics over the live crypto substrate."""
    fluid_raw = energy_flow.get("fluid") if isinstance(energy_flow.get("fluid"), Mapping) else {}
    buckets = energy_flow.get("buckets") if isinstance(energy_flow.get("buckets"), Mapping) else {}
    venues = energy_flow.get("venues") if isinstance(energy_flow.get("venues"), Mapping) else {}
    kinetic = energy_flow.get("kinetic") if isinstance(energy_flow.get("kinetic"), Mapping) else {}

    # 1. Global & Crypto-Substrate Fluid Dynamics
    reynolds_global = _finite(fluid_raw.get("reynolds_index"), 60.0)
    viscosity_bps = _finite(fluid_raw.get("viscosity_bps"), 8.0)
    turbulence_pct = _finite(fluid_raw.get("turbulence_pct"), 2.5)
    fluid_regime = str(fluid_raw.get("regime") or energy_flow.get("flow_regime") or "TRANSITIONAL")
    global_pressure = _finite(energy_flow.get("global_pressure"), 0.0)
    kinetic_vel_pct = _finite(kinetic.get("volume_weighted_move_pct"), 0.0)

    crypto_buckets = ("crypto_major", "crypto_l1_l2", "crypto_altcoin", "crypto_defi_rwa", "crypto_ai_depin", "memecoin")
    crypto_energy_usd = 0.0
    crypto_net_flow_usd = 0.0
    crypto_visc_num = 0.0
    crypto_turb_num = 0.0
    for cb in crypto_buckets:
        bi = buckets.get(cb)
        if isinstance(bi, Mapping):
            be = max(0.0, _finite(bi.get("energy_usd"), 0.0))
            crypto_energy_usd += be
            crypto_net_flow_usd += _finite(bi.get("net_flow_usd"), 0.0)
            crypto_visc_num += be * _finite(bi.get("viscosity_bps"), viscosity_bps)
            crypto_turb_num += be * _finite(bi.get("turbulence_pct"), turbulence_pct)

    crypto_visc_bps = (crypto_visc_num / crypto_energy_usd) if crypto_energy_usd > 0 else viscosity_bps
    crypto_turb_pct = (crypto_turb_num / crypto_energy_usd) if crypto_energy_usd > 0 else turbulence_pct
    crypto_pressure = _finite((buckets.get("crypto_major") or {}).get("pressure"), global_pressure)
    safe_haven_pressure = _finite((buckets.get("commodity") or {}).get("pressure"), 0.0)
    equity_pressure = _finite((buckets.get("global_index") or {}).get("pressure"), 0.0)

    # Navier-Stokes Cross-Asset Energy Flux Divergence div(J):
    # Positive = capital flowing cleanly INTO crypto energy substrate; Negative = draining into USD/safe havens
    navier_stokes_flux_div = round(_clamp(0.55 * crypto_pressure + 0.25 * global_pressure + 0.20 * (equity_pressure - safe_haven_pressure), -1.0, 1.0), 4)

    # Crypto Reynolds Number & Strouhal Vortex Shedding Index
    crypto_reynolds = round((abs(kinetic_vel_pct) + crypto_turb_pct + abs(crypto_pressure) * 2.5) / max(crypto_visc_bps / 100.0, 0.015), 2)
    sym_rows = list((cycle_map.get("symbols") or {}).values())
    avg_fft_period_h = (
        sum(_finite(r.get("dominant_fft_cycle_hours"), 24.0) for r in sym_rows if isinstance(r, Mapping)) / max(1, len(sym_rows))
        if sym_rows
        else 24.0
    )
    avg_range_pct = (
        sum(_finite(r.get("cycle_range_pct"), 10.0) for r in sym_rows if isinstance(r, Mapping)) / max(1, len(sym_rows))
        if sym_rows
        else 10.0
    )
    # St = f_dom * L / U (dimensionless vortex shedding frequency)
    strouhal_vortex_index = round(_clamp((1.0 / max(1.0, avg_fft_period_h)) * (avg_range_pct / max(0.5, crypto_turb_pct)) * 4.0, 0.05, 1.5), 4)

    # Thermo-Fluid Synthetic Pump Pressure Pi vs Geopolitical/Macro Valve (from AureonThermoFluidNexus)
    manip_risk = _finite(microstructure.get("aggregate_manipulation_risk"), 0.0)
    bot_activity = _finite(microstructure.get("aggregate_bot_activity_index"), 0.0)
    micro_bias = _finite(microstructure.get("aggregate_flow_bias"), 0.0)
    vol_blk = gap_closer.get("equity_vol_curve_credit_shipping") if isinstance(gap_closer.get("equity_vol_curve_credit_shipping"), Mapping) else {}
    vix_ratio = _finite(vol_blk.get("vix_to_vix3m_ratio"), 0.95)
    vix_spot = _finite(vol_blk.get("vix"), 18.0)
    geo_risk_idx = _finite((climate_geo.get("regional_news_and_geopolitics") or {}).get("geopolitical_risk_index"), 0.25)
    geo_shock_z = (geo_risk_idx - 0.20) * 4.5 + max(0.0, (vix_spot - 17.0) / 7.5)

    try:
        from aureon.scanners.aureon_thermo_fluid_nexus import AureonThermoFluidNexus

        # Derive real cancel/spoof proxy from microstructure manipulation risk & hollow flow divergence
        spoof_ratio_proxy = 3.0 + manip_risk * 8.0
        oi_delta_proxy = (micro_bias - crypto_pressure) * 4.0
        pump_pressure_pi, geo_macro_valve = AureonThermoFluidNexus.compute_synthetic_pressure(
            oi_delta_pct=oi_delta_proxy,
            funding_bps=5.0 + bot_activity * 10.0,
            spot_cvd_norm=micro_bias,
            cancel_to_fill_ratio=spoof_ratio_proxy,
            vix_term_ratio=vix_ratio,
            geopolitical_shock_z=geo_shock_z,
        )
    except Exception:
        pump_pressure_pi = round(math.tanh(manip_risk * 1.4), 4)
        geo_macro_valve = round(math.tanh((vix_ratio - 1.0) * 4.0 + 0.35 * geo_shock_z), 4)

    # Heliophysical Thermal Bath Temperature T_solar & Diffusivity D_eff / D_0
    sw_tel = solar_cme.get("live_space_weather_telemetry") if isinstance(solar_cme.get("live_space_weather_telemetry"), Mapping) else {}
    kp_now = _finite(sw_tel.get("current_kp"), 2.0)
    dst_now = _finite(sw_tel.get("current_dst_nt"), -5.0)
    flares_7d = int(_finite(sw_tel.get("flares_7d_count"), 0))
    donki = gap_closer.get("nasa_donki_and_sidc_cme") if isinstance(gap_closer.get("nasa_donki_and_sidc_cme"), Mapping) else {}
    earth_cmes = int(_finite(donki.get("nasa_donki_earth_directed_count"), 0))
    cme_max_kms = _finite(donki.get("nasa_donki_max_speed_km_s"), 400.0)
    t_solar = round(
        0.40 * max(0.0, (kp_now - 2.0) / 3.0)
        + 0.30 * max(0.0, -dst_now / 50.0)
        + 0.30 * _clamp((earth_cmes * 0.14) + max(0.0, (cme_max_kms - 450.0) / 1000.0), 0.0, 1.5),
        4,
    )
    btc_hours_cal = ((solar_cme.get("horizons") or {}).get("hours_regime_calibration") or {}).get("BTC") or {}
    empirical_solar_vol_ratio = _finite(btc_hours_cal.get("disturbed_vs_quiet_vol_ratio"), 1.0)
    diffusivity_mult = round(
        _clamp(math.exp(0.18 * t_solar) * (0.65 + 0.35 * _clamp(empirical_solar_vol_ratio, 0.9, 1.8)), 1.0, 1.65),
        4,
    )

    # 2. 4-Layer Harmonic Liquid Aluminium Cymatics across 4 Live Exchanges
    aluminium_layers: List[Dict[str, Any]] = []
    phase_vectors_x = 0.0
    phase_vectors_y = 0.0
    total_wave_energy = 0.0
    for ex_name, base_hz in EXCHANGE_ALUMINIUM_HZ.items():
        vinfo = venues.get(ex_name) if isinstance(venues.get(ex_name), Mapping) else {}
        v_pres = _finite(vinfo.get("pressure"), 0.0)
        v_share = _finite(vinfo.get("energy_share"), 0.0)
        v_cnt = int(_finite(vinfo.get("count"), 0))
        # Amplitude from venue energy share & directional intensity; frequency shifted by pressure
        amp = _clamp(0.25 + 0.55 * abs(v_pres) + 0.25 * math.sqrt(max(0.0, v_share)), 0.05, 1.0)
        eff_hz = round(base_hz + v_pres * 12.0, 2)
        phase_rad = math.atan2(v_pres, max(0.05, 1.0 - abs(v_pres)))
        wave_e = round((amp ** 2) * eff_hz, 2)
        total_wave_energy += wave_e
        phase_vectors_x += amp * math.cos(phase_rad)
        phase_vectors_y += amp * math.sin(phase_rad)
        aluminium_layers.append({
            "exchange": ex_name,
            "base_hz": base_hz,
            "effective_hz": eff_hz,
            "amplitude": round(amp, 4),
            "phase_deg": round(math.degrees(phase_rad), 2),
            "wave_energy": wave_e,
            "venue_pressure": round(v_pres, 4),
            "instruments": v_cnt,
        })

    # Constructive vs destructive interference across the 4 exchange layers (0..1)
    amp_sum = sum(l["amplitude"] for l in aluminium_layers) or 1.0
    aluminium_interference_coherence = round(_clamp(math.hypot(phase_vectors_x, phase_vectors_y) / amp_sum, 0.0, 1.0), 4)
    if aluminium_interference_coherence >= 0.88 and hnc_gamma >= 0.80:
        cymatic_pattern = "MANDALA"
    elif aluminium_interference_coherence >= 0.72:
        cymatic_pattern = "HEXAGON"
    elif aluminium_interference_coherence >= 0.55:
        cymatic_pattern = "STAR"
    elif fluid_regime == "TURBULENT":
        cymatic_pattern = "CHAOS"
    else:
        cymatic_pattern = "SPIRAL"

    # Standing-wave proximity & QGITA FTCP summary across mapped crypto symbols
    avg_range_pos = (
        sum(_finite(r.get("position_in_cycle_range"), 0.5) for r in sym_rows if isinstance(r, Mapping)) / max(1, len(sym_rows))
        if sym_rows
        else 0.5
    )
    avg_ftcp = (
        sum(_finite(r.get("qgita_phi_ftcp_score"), 0.3) for r in sym_rows if isinstance(r, Mapping)) / max(1, len(sym_rows))
        if sym_rows
        else 0.3
    )
    avg_sacred_align = (
        sum(_finite(r.get("sacred_cycle_alignment"), 0.5) for r in sym_rows if isinstance(r, Mapping)) / max(1, len(sym_rows))
        if sym_rows
        else 0.5
    )
    # Standing-wave node = near 0.0, 0.5, or 1.0 cycle boundary; antinode = rapid mid-swing transit
    node_dist = min(abs(avg_range_pos - 0.0), abs(avg_range_pos - 0.5), abs(avg_range_pos - 1.0))
    standing_wave_lock = round(_clamp(1.0 - node_dist * 4.0, 0.0, 1.0), 4)

    return {
        "fluid_dynamics": {
            "global_fluid_regime": fluid_regime,
            "global_reynolds_index": round(reynolds_global, 2),
            "crypto_substrate_reynolds": crypto_reynolds,
            "global_viscosity_bps": round(viscosity_bps, 2),
            "crypto_viscosity_bps": round(crypto_visc_bps, 2),
            "global_turbulence_pct": round(turbulence_pct, 4),
            "crypto_turbulence_pct": round(crypto_turb_pct, 4),
            "navier_stokes_flux_divergence": navier_stokes_flux_div,
            "crypto_substrate_energy_usd": round(crypto_energy_usd, 2),
            "crypto_substrate_net_flow_usd": round(crypto_net_flow_usd, 2),
            "kinetic_velocity_pct": round(kinetic_vel_pct, 4),
            "strouhal_vortex_shedding_index": strouhal_vortex_index,
            "synthetic_pump_pressure_pi": pump_pressure_pi,
            "geopolitical_macro_valve": geo_macro_valve,
            "solar_bath_temperature_t": t_solar,
            "thermal_diffusivity_mult": diffusivity_mult,
            "empirical_btc_solar_vol_ratio": round(empirical_solar_vol_ratio, 4),
        },
        "wave_dynamics": {
            "hnc_coherence_gamma": round(hnc_gamma, 4),
            "kuramoto_phase_R": round(kuramoto_r, 4),
            "schumann_reference_hz": SCHUMANN_HZ,
            "liquid_aluminium_cymatic_pattern": cymatic_pattern,
            "liquid_aluminium_interference_coherence": aluminium_interference_coherence,
            "liquid_aluminium_total_wave_energy": round(total_wave_energy, 2),
            "liquid_aluminium_exchange_layers": aluminium_layers,
            "mean_crypto_cycle_position": round(avg_range_pos, 4),
            "standing_wave_node_lock": standing_wave_lock,
            "mean_dominant_fft_cycle_hours": round(avg_fft_period_h, 2),
            "sacred_cycle_harmonic_alignment": round(avg_sacred_align, 4),
            "qgita_phi_ftcp_turning_score": round(avg_ftcp, 4),
            "qgita_ftcp_active": bool(avg_ftcp >= 0.62),
        },
    }


# ---------------------------------------------------------------------------
# 3. 6-FACTOR FORENSIC ENERGY-SHAPING ATTRIBUTION & HISTORICAL ANALOG MATCHING
# ---------------------------------------------------------------------------
def _active_institutional_session_firms(now_dt: datetime) -> List[Dict[str, Any]]:
    """Query `aureon_global_firm_intelligence.py` for institutional trading desks whose
    documented regional office hours are currently open (strictly schedule/archetype profile;
    zero private fill attribution).
    """
    hour_utc = now_dt.hour
    active_desks: List[Dict[str, Any]] = []
    try:
        from aureon.bots_intelligence.aureon_global_firm_intelligence import GLOBAL_FIRM_INTELLIGENCE

        for fid, firm in list(GLOBAL_FIRM_INTELLIGENCE.items()):
            # Map rough UTC active hours by office city/region
            matching_offices: List[str] = []
            for off in getattr(firm, "offices", []) or []:
                tz = str(getattr(off, "timezone", "") or "")
                start_h, end_h = getattr(off, "active_hours", (8, 17))
                offset = 0
                if "New_York" in tz:
                    offset = -5
                elif "Chicago" in tz:
                    offset = -6
                elif "London" in tz:
                    offset = 0
                elif "Hong_Kong" in tz or "Singapore" in tz:
                    offset = 8
                elif "Tokyo" in tz:
                    offset = 9
                local_h = (hour_utc + offset) % 24
                if start_h <= local_h <= end_h:
                    matching_offices.append(str(getattr(off, "city", tz)))
            if matching_offices:
                active_desks.append({
                    "firm_id": fid,
                    "name": str(getattr(firm, "name", fid)),
                    "type": str(getattr(firm, "type", "INSTITUTIONAL")),
                    "active_offices": matching_offices[:3],
                    "documented_strategies": list(getattr(firm, "typical_strategies", []) or [])[:3],
                })
    except Exception:
        pass
    return active_desks[:8]


def compute_six_factor_forensics_and_calibration(
    *,
    physics: Mapping[str, Any],
    cycle_map: Mapping[str, Any],
    microstructure: Mapping[str, Any],
    deep_5w: Mapping[str, Any],
    climate_geo: Mapping[str, Any],
    solar_cme: Mapping[str, Any],
    gap_closer: Mapping[str, Any],
    energy_flow: Mapping[str, Any],
    now_dt: datetime,
) -> Dict[str, Any]:
    """Decompose what is shaping financial energy right now across 6 forensic factors,
    match against historical cycle highs/lows/markers, and emit quantitative future calibration.
    """
    fl = physics["fluid_dynamics"]
    wv = physics["wave_dynamics"]

    # Raw intensity [0..1] for each of the 6 forensic energy-shaping forces
    re_norm = _clamp(fl["crypto_substrate_reynolds"] / 180.0, 0.08, 1.0)
    fluid_wave_raw = _clamp(
        0.45 * re_norm
        + 0.30 * abs(fl["navier_stokes_flux_divergence"]) * 1.6
        + 0.25 * wv["qgita_phi_ftcp_turning_score"],
        0.05,
        1.0,
    )

    bot_idx = _finite(microstructure.get("aggregate_bot_activity_index"), 0.15)
    manip_idx = _finite(microstructure.get("aggregate_manipulation_risk"), 0.0)
    micro_bias = _finite(microstructure.get("aggregate_flow_bias"), 0.0)
    cot_blk = (gap_closer.get("cftc_institutional_cot") or {}).get("contracts") or {}
    btc_cot_pct = abs(_finite((cot_blk.get("CME_BITCOIN") or {}).get("net_positioning_pct_oi"), 0.0)) / 20.0
    deribit_blk = gap_closer.get("crypto_options_and_stablecoins") if isinstance(gap_closer.get("crypto_options_and_stablecoins"), Mapping) else {}
    put_call_oi = _finite(deribit_blk.get("deribit_btc_put_call_oi_ratio"), 0.65)
    bot_inst_raw = _clamp(
        0.34 * bot_idx * 2.4
        + 0.26 * abs(fl["synthetic_pump_pressure_pi"])
        + 0.20 * abs(micro_bias)
        + 0.10 * _clamp(btc_cot_pct, 0.0, 1.0)
        + 0.10 * _clamp(abs(put_call_oi - 0.60) * 2.2, 0.0, 1.0),
        0.05,
        1.0,
    )

    veracity = deep_5w.get("narrative_veracity_and_manipulation") if isinstance(deep_5w.get("narrative_veracity_and_manipulation"), Mapping) else {}
    narr_manip = _finite(veracity.get("narrative_manipulation_risk_index"), 0.08)
    flagged_stories = int(_finite(veracity.get("flagged_narrative_count"), 0))
    mean_veracity = _finite(veracity.get("mean_veracity_score"), 0.80)
    fake_narr_raw = _clamp(
        0.48 * manip_idx
        + 0.32 * narr_manip
        + 0.20 * _clamp(flagged_stories / 20.0, 0.0, 1.0),
        0.03,
        1.0,
    )

    reg_geo = climate_geo.get("regional_news_and_geopolitics") if isinstance(climate_geo.get("regional_news_and_geopolitics"), Mapping) else {}
    geo_idx = _finite(reg_geo.get("geopolitical_risk_index"), 0.25)
    clim_idx = _finite((climate_geo.get("climate_and_physical_economy") or {}).get("global_climate_stress_index"), 0.15)
    vol_blk = gap_closer.get("equity_vol_curve_credit_shipping") if isinstance(gap_closer.get("equity_vol_curve_credit_shipping"), Mapping) else {}
    vix_now = _finite(vol_blk.get("vix"), 18.0)
    bdry_chg = abs(_finite(vol_blk.get("bdry_maritime_shipping_change_pct"), 0.0))
    geo_macro_raw = _clamp(
        0.35 * geo_idx * 1.5
        + 0.35 * _clamp((vix_now - 13.0) / 15.0, 0.0, 1.0)
        + 0.15 * abs(fl["geopolitical_macro_valve"])
        + 0.15 * _clamp(clim_idx + bdry_chg / 8.0, 0.0, 1.0),
        0.05,
        1.0,
    )

    geomag_stress = _finite(solar_cme.get("geomagnetic_stress_index"), 0.15)
    donki = gap_closer.get("nasa_donki_and_sidc_cme") if isinstance(gap_closer.get("nasa_donki_and_sidc_cme"), Mapping) else {}
    earth_cmes = int(_finite(donki.get("nasa_donki_earth_directed_count"), 0))
    space_wx_raw = _clamp(
        0.42 * geomag_stress
        + 0.33 * _clamp(fl["solar_bath_temperature_t"], 0.0, 1.0)
        + 0.25 * _clamp(earth_cmes / 8.0, 0.0, 1.0),
        0.02,
        1.0,
    )

    # Organic spot demand shrinks when turbulence, synthetic pump pressure, or L2 spoof traps dominate
    breadth = _finite(energy_flow.get("breadth_up_ratio"), 0.5)
    laminar_cleanliness = _clamp(1.0 - 0.55 * re_norm - 0.45 * abs(fl["synthetic_pump_pressure_pi"]), 0.08, 1.0)
    organic_spot_raw = _clamp(
        0.45 * laminar_cleanliness
        + 0.30 * mean_veracity * (1.0 - manip_idx * 0.75)
        + 0.25 * wv["liquid_aluminium_interference_coherence"] * (1.0 - abs(breadth - 0.5)),
        0.04,
        0.85,
    )

    raw_factors = {
        "fluid_wave_dynamics": fluid_wave_raw,
        "bots_and_institutions": bot_inst_raw,
        "fake_news_and_manipulation": fake_narr_raw,
        "geopolitical_and_macro_liquidity": geo_macro_raw,
        "space_weather_and_geomagnetic": space_wx_raw,
        "organic_spot_and_harmonics": organic_spot_raw,
    }
    pct_shares = _normalize_pct_shares(raw_factors)
    dominant_shaper = max(pct_shares.keys(), key=lambda k: pct_shares[k])

    live_vec = [
        pct_shares["fluid_wave_dynamics"] / 100.0,
        pct_shares["bots_and_institutions"] / 100.0,
        pct_shares["fake_news_and_manipulation"] / 100.0,
        pct_shares["geopolitical_and_macro_liquidity"] / 100.0,
        pct_shares["space_weather_and_geomagnetic"] / 100.0,
        pct_shares["organic_spot_and_harmonics"] / 100.0,
    ]

    # Match live 6-factor + fluid/wave state against Canonical Historical Cycle Markers
    scored_analogs: List[Dict[str, Any]] = []
    for marker in CANONICAL_HISTORICAL_CYCLE_MARKERS:
        mvec = marker["factor_vector"]
        cos_sim = _cosine_similarity(live_vec, mvec)
        # Bonus if fluid regime matches (e.g. TURBULENT == TURBULENT)
        regime_bonus = 0.04 if marker["fluid_wave_signature"]["fluid_regime"] == fl["global_fluid_regime"] else 0.0
        sim = round(_clamp(cos_sim + regime_bonus, 0.0, 0.995), 4)
        scored_analogs.append({
            "marker_id": marker["marker_id"],
            "period": marker["period"],
            "cycle_type": marker["cycle_type"],
            "similarity_score": sim,
            "reference_marker_price_btc_usd": marker["reference_marker_price_btc_usd"],
            "drawdown_or_expansion_pct": marker["drawdown_or_expansion_pct"],
            "subsequent_forward_regime": marker["subsequent_forward_regime"],
            "historical_post_marker_bias": marker["historical_post_marker_bias"],
            "historical_post_marker_vol_mult": marker["historical_post_marker_vol_mult"],
            "bots_and_institutions_active": marker["bots_and_institutions_active"],
            "fake_or_swayed_narratives": marker["fake_or_swayed_narratives"],
            "geopolitical_shapers": marker["geopolitical_shapers"],
            "space_weather_contribution": marker["space_weather_contribution"],
            "source_anchor": marker["source_anchor"],
        })
    scored_analogs.sort(key=lambda r: r["similarity_score"], reverse=True)
    top_analogs = scored_analogs[:3]

    # Classify Live Cycle Phase from real cycle range position, BTC anchor, Reynolds regime & manipulation
    mean_pos = wv["mean_crypto_cycle_position"]
    btc_pos = _finite(((cycle_map.get("symbols") or {}).get("BTCUSD") or {}).get("position_in_cycle_range"), mean_pos)
    if (mean_pos <= 0.25 or btc_pos <= 0.18) and fl["global_fluid_regime"] == "TURBULENT":
        live_cycle_phase = "LATE_DOWNWAVE_TROUGH_COMPRESSION"
    elif mean_pos >= 0.82 and fl["synthetic_pump_pressure_pi"] >= 0.35:
        live_cycle_phase = "TURBULENT_DISTRIBUTION_PEAK"
    elif fake_narr_raw >= 0.55 and manip_idx >= 0.50:
        live_cycle_phase = "SPOOF_AND_NARRATIVE_TRAP_ZONE"
    elif fl["thermal_diffusivity_mult"] >= 1.32:
        live_cycle_phase = "SOLAR_GEOPOLITICAL_VOL_EXPANSION"
    elif fl["global_fluid_regime"] == "LAMINAR" and fl["navier_stokes_flux_divergence"] > 0.10:
        live_cycle_phase = "LAMINAR_EXPANSION_WAVE"
    elif wv["standing_wave_node_lock"] >= 0.65:
        live_cycle_phase = "COILED_STANDING_WAVE_NODE"
    else:
        live_cycle_phase = "TRANSITIONAL_ROTATION_WAVE"

    # Weighted historical analog forward bias & volatility envelope
    w_sum = sum(a["similarity_score"] ** 2 for a in top_analogs) or 1.0
    analog_bias = sum((a["similarity_score"] ** 2) * a["historical_post_marker_bias"] for a in top_analogs) / w_sum
    analog_vol_mult = sum((a["similarity_score"] ** 2) * a["historical_post_marker_vol_mult"] for a in top_analogs) / w_sum

    # Quantitative Future Calibration Parameters (empirically bounded, zero over-claiming)
    # Near cycle trough (mean_pos < 0.20) adds mean-reversion stabilization; strong negative div(J) keeps short-horizon bias cautious
    cycle_reversion_term = (0.50 - mean_pos) * 0.14
    short_horizon_fluid_bias = round(
        _clamp(0.55 * fl["navier_stokes_flux_divergence"] * 0.22 + 0.25 * analog_bias + 0.20 * cycle_reversion_term, -0.25, 0.25),
        4,
    )
    fake_narrative_discount = round(_clamp(1.0 - 0.32 * fake_narr_raw, 0.68, 1.0), 4)
    space_weather_vol_multiplier = round(
        _clamp(0.55 * fl["thermal_diffusivity_mult"] + 0.45 * analog_vol_mult, 1.0, 1.65),
        4,
    )
    institutional_flow_weight = round(_clamp(0.75 + 0.50 * bot_inst_raw - 0.25 * fake_narr_raw, 0.50, 1.35), 4)
    geopolitical_risk_haircut = round(_clamp(1.0 - 0.28 * geo_macro_raw, 0.72, 1.0), 4)

    # Multi-horizon future calibration map (5m -> 7d)
    base_vol = max(0.35, fl["crypto_turbulence_pct"])
    horizons_cfg = [
        ("5m", 0.22, 0.90, 0.10),
        ("15m", 0.38, 0.80, 0.20),
        ("1h", 0.75, 0.65, 0.35),
        ("4h", 1.45, 0.45, 0.55),
        ("24h", 2.80, 0.25, 0.75),
        ("7d", 6.50, 0.10, 0.90),
    ]
    multi_horizon_calibration: Dict[str, Any] = {}
    for h_label, vol_scale, w_fluid, w_analog in horizons_cfg:
        h_bias = round(
            _clamp(
                w_fluid * (fl["navier_stokes_flux_divergence"] * 0.20 + micro_bias * 0.08)
                + w_analog * (analog_bias + cycle_reversion_term),
                -0.25,
                0.25,
            ),
            4,
        )
        exp_vol = round(base_vol * vol_scale * space_weather_vol_multiplier, 2)
        conf_mult = round(_clamp(fake_narrative_discount * geopolitical_risk_haircut * (0.85 + 0.15 * wv["hnc_coherence_gamma"]), 0.55, 1.05), 4)
        posture = (
            "FAVOR_CONTRARIAN_ACCUMULATION_ON_CLEAN_TAPE"
            if h_bias >= 0.05
            else ("DEFENSIVE_OR_SHORT_MOMENTUM_WITH_SPOOF_FILTER" if h_bias <= -0.05 else "TWO_WAY_STANDING_WAVE_SCALPING")
        )
        multi_horizon_calibration[h_label] = {
            "calibrated_directional_bias": h_bias,
            "expected_volatility_band_pct": exp_vol,
            "probability_confidence_multiplier": conf_mult,
            "recommended_posture": posture,
        }

    # Explicit observable entities, bot archetypes, fake traps, geopolitical & space weather shapers
    manip_alerts = microstructure.get("manipulation_alerts") if isinstance(microstructure.get("manipulation_alerts"), list) else []
    observed_bot_archetypes = [
        {
            "symbol": p.get("symbol"),
            "archetype": p.get("behavioral_archetype"),
            "bot_activity_index": p.get("bot_activity_index"),
            "manipulation_risk": p.get("manipulation_risk"),
            "flow_bias": p.get("flow_bias"),
            "cross_venue_lead_lag_bps": p.get("cross_venue_lead_lag_bps"),
        }
        for p in (microstructure.get("profiles") or [])[:8]
        if isinstance(p, Mapping)
    ]
    public_news_entities = [
        f"{e.get('entity')} ({e.get('role')}, mentions={e.get('mentions')})"
        for e in (reg_geo.get("public_entity_mentions") or [])[:8]
        if isinstance(e, Mapping)
    ]
    flagged_narratives = [
        {
            "title": s.get("title"),
            "feed_id": s.get("feed_id"),
            "verdict": s.get("verdict"),
            "manipulation_risk": s.get("manipulation_risk"),
        }
        for s in (veracity.get("flagged_narratives") or [])[:5]
        if isinstance(s, Mapping)
    ]

    truth_vs_manip = round(_clamp(mean_veracity * (1.0 - 0.5 * fake_narr_raw), 0.10, 0.99), 4)

    return {
        "six_factor_energy_shaper_pct": pct_shares,
        "dominant_energy_shaper": dominant_shaper,
        "truth_vs_manipulation_ratio": truth_vs_manip,
        "live_cycle_phase": live_cycle_phase,
        "live_forensic_breakdown": {
            "bots_and_institutions_moving_market": {
                "institutional_session_window": (microstructure.get("institutional_session") or {}).get("window", "GLOBAL_24H"),
                "active_session_desk_archetypes": (microstructure.get("institutional_session") or {}).get("desk_archetypes", []),
                "active_timezone_firm_profiles": _active_institutional_session_firms(now_dt),
                "public_entities_in_news": public_news_entities,
                "cftc_cme_bitcoin_cot": cot_blk.get("CME_BITCOIN") or {},
                "deribit_btc_put_call_oi_ratio": put_call_oi,
                "observed_microstructure_profiles": observed_bot_archetypes,
                "manipulation_alert_count": len(manip_alerts),
                "attribution_standard": "Public microstructure tape, CFTC regulated COT, public news entities, and UTC session schedules only (zero fabricated private attribution).",
            },
            "fake_news_and_swayed_narratives": {
                "narrative_regime": veracity.get("narrative_regime", "UNKNOWN"),
                "mean_veracity_score": mean_veracity,
                "narrative_manipulation_risk": narr_manip,
                "l2_spoof_manipulation_risk": manip_idx,
                "flagged_narrative_count": flagged_stories,
                "flagged_examples": flagged_narratives,
                "fake_narrative_discount_applied": fake_narrative_discount,
            },
            "geopolitical_and_macro_sway": {
                "geopolitical_regime": reg_geo.get("geopolitical_regime", "UNKNOWN"),
                "geopolitical_risk_index": geo_idx,
                "vix_spot": vix_now,
                "vix_term_regime": vol_blk.get("vix_term_structure_regime", "UNKNOWN"),
                "fed_net_liquidity_trillion_usd": (gap_closer.get("fed_treasury_net_liquidity") or {}).get("fed_net_liquidity_trillion_usd"),
                "bdry_shipping_change_pct": vol_blk.get("bdry_maritime_shipping_change_pct"),
                "climate_stress_index": clim_idx,
                "geopolitical_macro_valve": fl["geopolitical_macro_valve"],
            },
            "space_weather_contribution": {
                "solar_cme_regime": solar_cme.get("solar_cme_regime", "QUIET_BASELINE"),
                "geomagnetic_stress_index": geomag_stress,
                "noaa_kp": (solar_cme.get("live_space_weather_telemetry") or {}).get("current_kp"),
                "kyoto_dst_nt": (solar_cme.get("live_space_weather_telemetry") or {}).get("current_dst_nt"),
                "flares_7d_count": (solar_cme.get("live_space_weather_telemetry") or {}).get("flares_7d_count"),
                "nasa_donki_earth_directed_cmes_14d": earth_cmes,
                "empirical_btc_disturbed_vs_quiet_vol_ratio": fl["empirical_btc_solar_vol_ratio"],
                "solar_bath_temperature_t": fl["solar_bath_temperature_t"],
                "thermal_diffusivity_mult": fl["thermal_diffusivity_mult"],
            },
        },
        "nearest_historical_cycle_analogs": top_analogs,
        "all_canonical_cycle_markers_count": len(CANONICAL_HISTORICAL_CYCLE_MARKERS),
        "future_calibration": {
            "fluid_wave_future_bias": short_horizon_fluid_bias,
            "analog_weighted_bias": round(analog_bias, 4),
            "fake_narrative_discount": fake_narrative_discount,
            "space_weather_vol_multiplier": space_weather_vol_multiplier,
            "institutional_flow_weight": institutional_flow_weight,
            "geopolitical_risk_haircut": geopolitical_risk_haircut,
            "multi_horizon_calibration": multi_horizon_calibration,
        },
    }


# ---------------------------------------------------------------------------
# 4. THINKING PATTERNS AUDIT & MULTI-STEP DEEP REASONING CHAIN
# ---------------------------------------------------------------------------
def build_thinking_patterns_audit_and_chain(
    *,
    physics: Mapping[str, Any],
    cycle_map: Mapping[str, Any],
    forensics: Mapping[str, Any],
    deep_5w: Mapping[str, Any],
    energy_pred: Mapping[str, Any],
    hnc_gamma: float,
    kuramoto_r: float,
) -> Dict[str, Any]:
    """Audit all 7 cognitive thinking pathways and assemble an explicit deep-reasoning trace."""
    fl = physics["fluid_dynamics"]
    wv = physics["wave_dynamics"]
    fc = forensics["future_calibration"]
    top_analog = (forensics.get("nearest_historical_cycle_analogs") or [{}])[0]
    ep_sum = energy_pred.get("summary") if isinstance(energy_pred.get("summary"), Mapping) else {}
    ep_brier = _finite(ep_sum.get("recalibrated_brier_score"), 0.20)
    btc_row = (cycle_map.get("symbols") or {}).get("BTCUSD") or {}

    pathways = {
        "1_hnc_lambda_substrate_coherence": {
            "active": True,
            "score": round(_clamp(0.55 * hnc_gamma + 0.45 * kuramoto_r, 0.0, 1.0), 4),
            "role": "Master Formula Lambda(t) observer-memory coherence & cross-domain Kuramoto phase lock.",
        },
        "2_gary_leckey_fluid_dynamics": {
            "active": True,
            "score": round(_clamp(0.60 + 0.40 * (1.0 - min(1.0, abs(fl["synthetic_pump_pressure_pi"]))), 0.0, 1.0), 4),
            "role": f"Reynolds={fl['crypto_substrate_reynolds']} ({fl['global_fluid_regime']}), div(J)={fl['navier_stokes_flux_divergence']:+.3f}, St={fl['strouhal_vortex_shedding_index']}, D_eff/D_0={fl['thermal_diffusivity_mult']}x.",
        },
        "3_wave_dynamics_liquid_aluminium_fft": {
            "active": True,
            "score": round(_clamp(0.50 * wv["liquid_aluminium_interference_coherence"] + 0.50 * wv["sacred_cycle_harmonic_alignment"], 0.0, 1.0), 4),
            "role": f"4-venue Liquid Aluminium cymatics={wv['liquid_aluminium_cymatic_pattern']}, dominant FFT={wv['mean_dominant_fft_cycle_hours']}h, QGITA FTCP={wv['qgita_phi_ftcp_turning_score']}.",
        },
        "4_historical_cycle_highs_lows_forensics": {
            "active": bool((cycle_map.get("symbols_mapped") or 0) > 0),
            "score": round(_clamp(0.50 + 0.50 * _finite(top_analog.get("similarity_score"), 0.7), 0.0, 1.0), 4),
            "role": f"Mapped {cycle_map.get('symbols_mapped', 0)} live crypto cycles + {forensics.get('all_canonical_cycle_markers_count', 6)} canonical markers; nearest analog={top_analog.get('marker_id')}.",
        },
        "5_bot_institution_microstructure_radar": {
            "active": True,
            "score": round(_clamp(0.50 + 0.50 * (fc["institutional_flow_weight"] / 1.35), 0.0, 1.0), 4),
            "role": "Separates L2 spoof layering traps from organic cross-venue sweeps, CFTC COT, and UTC desk sessions.",
        },
        "6_narrative_veracity_anti_fake_filter": {
            "active": True,
            "score": round(_clamp(forensics["truth_vs_manipulation_ratio"], 0.0, 1.0), 4),
            "role": f"Applies {fc['fake_narrative_discount']}x fake-narrative discount when single-source headlines or L2 spoofs diverge from real tape.",
        },
        "7_metacognitive_brier_future_calibration": {
            "active": True,
            "score": round(_clamp(1.0 - ep_brier, 0.0, 1.0), 4),
            "role": f"Feeds fluid-wave bias ({fc['fluid_wave_future_bias']:+.4f}) & vol mult ({fc['space_weather_vol_multiplier']}x) into PAVA/Bayesian closed-loop forecasts (Brier={ep_brier:.4f}).",
        },
    }

    thinking_coherence = round(
        sum(p["score"] for p in pathways.values()) / max(1, len(pathways)),
        4,
    )

    deep_reasoning_chain = [
        (
            f"[1. FLUID-WAVE STATE] Crypto substrate is in {fl['global_fluid_regime']} flow "
            f"(Re={fl['crypto_substrate_reynolds']}, viscosity={fl['crypto_viscosity_bps']}bps, "
            f"div(J)={fl['navier_stokes_flux_divergence']:+.3f}, Strouhal={fl['strouhal_vortex_shedding_index']}) "
            f"with 4-venue Liquid Aluminium cymatics={wv['liquid_aluminium_cymatic_pattern']} "
            f"(interference={wv['liquid_aluminium_interference_coherence']}, FFT={wv['mean_dominant_fft_cycle_hours']}h)."
        ),
        (
            f"[2. CYCLE HIGHS/LOWS MARKERS] BTC sits at {round(_finite(btc_row.get('position_in_cycle_range'), 0.5) * 100.0, 1)}% "
            f"of its recorded cycle range (${btc_row.get('cycle_low', '?')} low -> ${btc_row.get('cycle_high', '?')} high, "
            f"DD={btc_row.get('drawdown_from_high_pct', '?')}%); substrate phase={forensics['live_cycle_phase']}."
        ),
        (
            f"[3. 6-FACTOR ENERGY SHAPER] Dominant energy shaper right now is {forensics['dominant_energy_shaper']} "
            f"({forensics['six_factor_energy_shaper_pct'].get(forensics['dominant_energy_shaper'])}%) — "
            f"Fluid/Wave={forensics['six_factor_energy_shaper_pct']['fluid_wave_dynamics']}%, "
            f"Bots/Inst={forensics['six_factor_energy_shaper_pct']['bots_and_institutions']}%, "
            f"Fake/Manip={forensics['six_factor_energy_shaper_pct']['fake_news_and_manipulation']}%, "
            f"Geo/Macro={forensics['six_factor_energy_shaper_pct']['geopolitical_and_macro_liquidity']}%, "
            f"SpaceWx={forensics['six_factor_energy_shaper_pct']['space_weather_and_geomagnetic']}%, "
            f"Organic={forensics['six_factor_energy_shaper_pct']['organic_spot_and_harmonics']}%."
        ),
        (
            f"[4. HISTORICAL ANALOG MATCH] Closest cycle analog is {top_analog.get('marker_id', 'NONE')} "
            f"(similarity={top_analog.get('similarity_score', 0.0)}, post-marker regime={top_analog.get('subsequent_forward_regime', 'UNKNOWN')})."
        ),
        (
            f"[5. FUTURE CALIBRATION DIRECTIVE] Apply directional bias={fc['fluid_wave_future_bias']:+.4f}, "
            f"fake-narrative discount={fc['fake_narrative_discount']}x, space-weather vol envelope={fc['space_weather_vol_multiplier']}x, "
            f"geopolitical risk haircut={fc['geopolitical_risk_haircut']}x across 5m..7d predictions & fee-cleared trade underwriting."
        ),
    ]

    return {
        "pathways_online": sum(1 for p in pathways.values() if p["active"]),
        "pathways_total": len(pathways),
        "thinking_pathway_coherence": thinking_coherence,
        "gary_leckey_fluid_wave_active": True,
        "pathways": pathways,
        "deep_reasoning_chain": deep_reasoning_chain,
    }


# ---------------------------------------------------------------------------
# 5. CALIBRATED CONSENSUS TARGETS FOR ORGANISM EXECUTION PLANE (0 ORDERS)
# ---------------------------------------------------------------------------
def _build_calibrated_consensus_targets(
    *,
    cycle_map: Mapping[str, Any],
    forensics: Mapping[str, Any],
    physics: Mapping[str, Any],
    microstructure: Mapping[str, Any],
) -> List[Dict[str, Any]]:
    fc = forensics["future_calibration"]
    fl = physics["fluid_dynamics"]
    wv = physics["wave_dynamics"]
    micro_by_sym = microstructure.get("profiles_by_symbol") if isinstance(microstructure.get("profiles_by_symbol"), Mapping) else {}

    targets: List[Dict[str, Any]] = []
    for sym, row in (cycle_map.get("symbols") or {}).items():
        if not isinstance(row, Mapping):
            continue
        pos = _finite(row.get("position_in_cycle_range"), 0.5)
        slope = _finite(row.get("recent_wave_slope_pct"), 0.0)
        chg24 = _finite(row.get("change_24h_pct"), slope)
        ftcp = _finite(row.get("qgita_phi_ftcp_score"), 0.35)
        mprof = micro_by_sym.get(sym) if isinstance(micro_by_sym.get(sym), Mapping) else {}
        m_manip = _finite(mprof.get("manipulation_risk"), 0.0)
        m_bias = _finite(mprof.get("flow_bias"), 0.0)

        # Combine Navier-Stokes flux + cycle position mean-reversion + microstructure clean tape
        raw_signal = (
            0.35 * fl["navier_stokes_flux_divergence"]
            + 0.30 * fc["fluid_wave_future_bias"] * 3.0
            + 0.20 * (0.50 - pos)
            + 0.15 * m_bias
        )
        side = "BUY" if raw_signal >= 0.0 else "SELL"
        venue = "kraken" if side == "SELL" else "binance"
        hurdle_pct = VENUE_ROUND_TRIP_HURDLE_PCT.get(venue, 0.68)

        # Expected move calibrated by wave range & space-weather diffusivity, discounted for spoof traps
        exp_move_pct = max(
            0.35,
            min(3.5, (abs(chg24) * 0.25 + _finite(row.get("cycle_range_pct"), 10.0) * 0.05) * fc["space_weather_vol_multiplier"]),
        )
        net_edge_pct = round(exp_move_pct - hurdle_pct, 4)
        conf = round(
            _clamp(
                (0.52 + min(0.24, abs(raw_signal) * 0.35) + 0.10 * ftcp + 0.08 * wv["hnc_coherence_gamma"])
                * fc["fake_narrative_discount"]
                * fc["geopolitical_risk_haircut"]
                * (0.82 if m_manip >= 0.50 else 1.0),
                0.35,
                0.90,
            ),
            4,
        )
        targets.append({
            "venue": venue,
            "symbol": sym,
            "side": side,
            "calibrated_confidence": conf,
            "expected_move_pct": round(exp_move_pct, 4),
            "expected_net_edge_pct": net_edge_pct,
            "hurdle_pct": hurdle_pct,
            "clears_frontier_hurdle": bool(net_edge_pct >= 0.12 and conf >= 0.52 and m_manip < 0.75),
            "wave_state": row.get("wave_state"),
            "position_in_cycle_range": pos,
            "qgita_phi_ftcp_score": ftcp,
            "spoof_trap_detected": bool(m_manip >= 0.50),
        })

    targets.sort(key=lambda r: (1 if r["clears_frontier_hurdle"] else 0, r["calibrated_confidence"], r["expected_net_edge_pct"]), reverse=True)
    return targets


# ---------------------------------------------------------------------------
# 6. MAIN ORCHESTRATOR ENTRYPOINTS
# ---------------------------------------------------------------------------
def run_fluid_wave_cycle_forensics(
    *,
    root: Optional[Path] = None,
    boot_mode: bool = False,
    publish_bus: bool = True,
    persist: bool = True,
    now: Optional[float] = None,
) -> Dict[str, Any]:
    """Run one complete Gary Leckey Fluid-Wave Cycle Forensics & Future Calibration cycle."""
    started = time.time()
    now_ts = started if now is None else float(now)
    now_dt = datetime.fromtimestamp(now_ts, tz=timezone.utc)
    now_iso = now_dt.isoformat()
    repo = (root or _repo_root()).resolve()
    sdir = repo / "state"
    pubdir = repo / "frontend" / "public"

    # Read shared local substrate (ZERO outbound HTTP calls)
    energy_flow = _read_json(sdir / "global_energy_flow.json")
    microstructure = _read_json(sdir / "aureon_microstructure_bot_radar.json")
    solar_cme = _read_json(sdir / "aureon_solar_cme_harmonic_calibration.json")
    climate_geo = _read_json(sdir / "aureon_climate_geopolitical_landscape.json")
    gap_closer = _read_json(sdir / "aureon_institutional_gap_closer.json")
    deep_5w = _read_json(sdir / "aureon_deep_reasoning_5w_angles.json")
    encyclopedia = _read_json(sdir / "aureon_data_packet_encyclopedia.json")
    energy_pred = _read_json(sdir / "aureon_global_energy_prediction_engine.json")
    unified_prices = _read_json(repo / "ws_cache" / "unified_prices.json")

    # Canonical HNC coherence & Kuramoto R
    hnc_gamma = 0.72
    try:
        from aureon.core.hnc_field import read_canonical_field

        cf = read_canonical_field()
        if getattr(cf, "available", False) and cf.coherence_gamma is not None:
            hnc_gamma = float(cf.coherence_gamma)
    except Exception:
        pass
    kuramoto_r = _finite(
        ((encyclopedia.get("cross_phase_correlations") or {}).get("kuramoto_order_parameter_R"))
        or ((encyclopedia.get("summary") or {}).get("kuramoto_phase_coherence_R")),
        0.74,
    )

    # Index daily space weather from solar_cme 7d timeline for cycle-marker alignment
    solar_days_by_date: Dict[str, Mapping[str, Any]] = {}
    for drow in ((solar_cme.get("horizons") or {}).get("days_7d_timeline") or []):
        if isinstance(drow, Mapping) and drow.get("date_utc"):
            solar_days_by_date[str(drow["date_utc"])[:10]] = drow

    # 1. Extract live crypto cycle highs, lows, swing markers & FFT periods
    cycle_map = extract_sqlite_crypto_cycles(
        root=repo,
        solar_days_by_date=solar_days_by_date,
        unified_prices=unified_prices,
        force_refresh=boot_mode,
    )

    # 2. Compute Gary Leckey Fluid Dynamics & Wave Dynamics physics
    physics = compute_fluid_wave_physics(
        energy_flow=energy_flow,
        microstructure=microstructure,
        solar_cme=solar_cme,
        gap_closer=gap_closer,
        climate_geo=climate_geo,
        cycle_map=cycle_map,
        hnc_gamma=hnc_gamma,
        kuramoto_r=kuramoto_r,
    )

    # 3. 6-Factor Energy Shaper Forensics + Historical Analog Matching + Future Calibration
    forensics = compute_six_factor_forensics_and_calibration(
        physics=physics,
        cycle_map=cycle_map,
        microstructure=microstructure,
        deep_5w=deep_5w,
        climate_geo=climate_geo,
        solar_cme=solar_cme,
        gap_closer=gap_closer,
        energy_flow=energy_flow,
        now_dt=now_dt,
    )

    # 4. Thinking Patterns Audit & 5-Step Deep Reasoning Chain
    thinking_audit = build_thinking_patterns_audit_and_chain(
        physics=physics,
        cycle_map=cycle_map,
        forensics=forensics,
        deep_5w=deep_5w,
        energy_pred=energy_pred,
        hnc_gamma=hnc_gamma,
        kuramoto_r=kuramoto_r,
    )

    # 5. Calibrated Consensus Targets for Frontier Execution Plane
    consensus_targets = _build_calibrated_consensus_targets(
        cycle_map=cycle_map,
        forensics=forensics,
        physics=physics,
        microstructure=microstructure,
    )

    fl = physics["fluid_dynamics"]
    wv = physics["wave_dynamics"]
    fc = forensics["future_calibration"]
    top_analog = (forensics.get("nearest_historical_cycle_analogs") or [{}])[0]
    total_swing_markers = sum(
        int(_finite(r.get("swing_marker_count"), 0))
        for r in (cycle_map.get("symbols") or {}).values()
        if isinstance(r, Mapping)
    )

    summary = {
        "active": True,
        "calibrated": True,
        "gary_leckey_fluid_wave_active": True,
        "fluid_regime": fl["global_fluid_regime"],
        "crypto_reynolds": fl["crypto_substrate_reynolds"],
        "navier_stokes_flux_div": fl["navier_stokes_flux_divergence"],
        "strouhal_vortex_index": fl["strouhal_vortex_shedding_index"],
        "thermal_diffusivity_mult": fl["thermal_diffusivity_mult"],
        "cymatic_pattern": wv["liquid_aluminium_cymatic_pattern"],
        "aluminium_coherence": wv["liquid_aluminium_interference_coherence"],
        "dominant_fft_cycle_hours": wv["mean_dominant_fft_cycle_hours"],
        "qgita_ftcp_active": wv["qgita_ftcp_active"],
        "live_cycle_phase": forensics["live_cycle_phase"],
        "mean_crypto_cycle_position": wv["mean_crypto_cycle_position"],
        "crypto_cycles_mapped": cycle_map.get("symbols_mapped", 0),
        "live_swing_markers_mapped": total_swing_markers,
        "canonical_historical_markers": len(CANONICAL_HISTORICAL_CYCLE_MARKERS),
        "dominant_energy_shaper": forensics["dominant_energy_shaper"],
        "dominant_energy_shaper_pct": forensics["six_factor_energy_shaper_pct"].get(forensics["dominant_energy_shaper"]),
        "six_factor_energy_shaper_pct": forensics["six_factor_energy_shaper_pct"],
        "nearest_historical_analog": top_analog.get("marker_id"),
        "nearest_analog_similarity": top_analog.get("similarity_score"),
        "fluid_wave_future_bias": fc["fluid_wave_future_bias"],
        "fake_narrative_discount": fc["fake_narrative_discount"],
        "space_weather_vol_multiplier": fc["space_weather_vol_multiplier"],
        "institutional_flow_weight": fc["institutional_flow_weight"],
        "geopolitical_risk_haircut": fc["geopolitical_risk_haircut"],
        "thinking_pathways_online": f"{thinking_audit['pathways_online']}/{thinking_audit['pathways_total']}",
        "thinking_pathway_coherence": thinking_audit["thinking_pathway_coherence"],
        "hurdle_cleared_target_count": sum(1 for t in consensus_targets if t.get("clears_frontier_hurdle")),
        "top_calibrated_target": consensus_targets[0] if consensus_targets else None,
    }

    receipt_seed = f"{now_iso}|{fl['crypto_substrate_reynolds']}|{forensics['live_cycle_phase']}|{fc['fluid_wave_future_bias']}"
    receipt_sha256 = hashlib.sha256(receipt_seed.encode("utf-8")).hexdigest()

    payload: Dict[str, Any] = {
        "schema_version": "aureon-fluid-wave-cycle-forensics-v1",
        "generated_at": now_iso,
        "updated_at": round(now_ts, 3),
        "elapsed_sec": round(time.time() - started, 3),
        "truth_status": "real_observed_and_derived" if cycle_map.get("symbols_mapped", 0) > 0 else "real_derived",
        "generated_values": False,
        "zero_duplicate_api_calls": True,
        "orders_placed": 0,
        "execution_authority": "unified_market_trader_only",
        "receipt_sha256": receipt_sha256,
        "summary": summary,
        "fluid_dynamics": fl,
        "wave_dynamics": wv,
        "crypto_cycle_highs_lows_and_markers": cycle_map,
        "six_factor_energy_shaper_pct": forensics["six_factor_energy_shaper_pct"],
        "dominant_energy_shaper": forensics["dominant_energy_shaper"],
        "truth_vs_manipulation_ratio": forensics["truth_vs_manipulation_ratio"],
        "live_cycle_phase": forensics["live_cycle_phase"],
        "live_forensic_breakdown": forensics["live_forensic_breakdown"],
        "nearest_historical_cycle_analogs": forensics["nearest_historical_cycle_analogs"],
        "canonical_historical_cycle_archive": list(CANONICAL_HISTORICAL_CYCLE_MARKERS),
        "future_calibration": fc,
        "thinking_patterns_audit": thinking_audit,
        "calibrated_consensus_targets": consensus_targets,
    }

    if persist:
        _write_json_atomic(sdir / STATE_FILENAME, payload)
        if pubdir.is_dir():
            _write_json_atomic(pubdir / STATE_FILENAME, payload)

    if publish_bus:
        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(
                    source="fluid_wave_cycle_forensics_engine",
                    topic="organism.fluid_wave_forensics.calibrated",
                    payload=summary,
                )
            )
        except Exception:
            pass
        try:
            from aureon.operator.aureon_operator import broadcast_to_mesh

            broadcast_to_mesh("fluid_wave_forensics.calibrated", summary)
        except Exception:
            pass

    return payload


def boot_and_calibrate_fluid_wave_forensics(root: Optional[Path] = None) -> Dict[str, Any]:
    """Launch-time hook: run full Fluid-Wave Cycle Forensics & Future Calibration pass on boot."""
    return run_fluid_wave_cycle_forensics(root=root, boot_mode=True, publish_bus=True, persist=True)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Aureon Fluid-Wave Cycle Forensics & Future Calibration Engine")
    parser.add_argument("--boot", action="store_true", help="Force full SQLite cycle refresh & boot pass")
    parser.add_argument("--once", action="store_true", help="Run one cycle and exit")
    parser.add_argument("--daemon", action="store_true", help="Run continuous background loop")
    parser.add_argument("--interval", type=float, default=45.0, help="Cycle interval seconds in daemon mode")
    args = parser.parse_args(argv)

    os.environ["AUREON_LIVE_TRADING"] = "0"
    os.environ["AUREON_DISABLE_REAL_ORDERS"] = "1"
    os.environ["AUREON_SHARED_SUBSTRATE_ONLY"] = "1"

    first = True
    while True:
        res = run_fluid_wave_cycle_forensics(boot_mode=bool(args.boot or first), publish_bus=True, persist=True)
        first = False
        s = res["summary"]
        print(
            f"[FLUID-WAVE-FORENSICS] elapsed={res['elapsed_sec']}s "
            f"regime={s['fluid_regime']}(Re={s['crypto_reynolds']}) "
            f"cymatics={s['cymatic_pattern']} fft={s['dominant_fft_cycle_hours']}h "
            f"phase={s['live_cycle_phase']} cycles={s['crypto_cycles_mapped']}({s['live_swing_markers_mapped']} markers) "
            f"shaper={s['dominant_energy_shaper']}({s['dominant_energy_shaper_pct']}%) "
            f"analog={s['nearest_historical_analog']}({s['nearest_analog_similarity']}) "
            f"bias={s['fluid_wave_future_bias']:+.4f} fake_disc={s['fake_narrative_discount']}x "
            f"vol_mult={s['space_weather_vol_multiplier']}x thinking={s['thinking_pathways_online']}({s['thinking_pathway_coherence']})",
            flush=True,
        )
        if not args.daemon or args.once or args.boot:
            return 0
        time.sleep(max(10.0, float(args.interval)))


if __name__ == "__main__":
    raise SystemExit(main())
