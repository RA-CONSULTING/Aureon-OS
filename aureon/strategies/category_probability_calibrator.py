"""Category-, Correlation-, and Pricing-Hurdle-Calibrated Probability Matrix.

Calibrates raw directional confidence scores across all Aureon asset classes
(stablecoins, fiat/FX, memecoins, commodities/tokenized metals, crypto majors,
L1/L2, DeFi/RWA, AI/DePIN, gaming/NFT, altcoins, equities, and global indices)
against each venue's exact spot/margin/CFD pricing structure and cross-category
correlation regime.

Zero outbound HTTP calls; deterministic pure Python stdlib.
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Mapping

from aureon.data_feeds.asset_pair_taxonomy import (
    classify_instrument,
    compute_pair_pricing_structure,
    taxonomy_bucket,
)


def _clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    if not math.isfinite(value):
        return lo
    return max(lo, min(hi, float(value)))


def _finite(value: Any, default: float = 0.0) -> float:
    if value is None or isinstance(value, bool):
        return default
    try:
        num = float(value)
        return num if math.isfinite(num) else default
    except (TypeError, ValueError):
        return default


def calibrate_candidate_probability(
    *,
    symbol: str,
    venue: str = "kraken",
    market_type: str = "spot",
    side: str = "BUY",
    raw_confidence: float = 0.50,
    change_pct: float = 0.0,
    volume_24h_usd: float = 0.0,
    bid: float = 0.0,
    ask: float = 0.0,
    price: float = 0.0,
    quote_usd: float = 10.0,
    leverage: int = 1,
    taxonomy: Mapping[str, Any] | None = None,
    pricing_structure: Mapping[str, Any] | None = None,
    correlation_context: Mapping[str, Any] | None = None,
    orderbook_alignment: str = "not_sampled",
    history_validation_score: float = 0.50,
    energy_flow_context: Mapping[str, Any] | None = None,
    solar_cme_context: Mapping[str, Any] | None = None,
    narrative_context: Mapping[str, Any] | None = None,
    calibration_params: Mapping[str, Any] | None = None,
    qgita_hnc_context: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Calibrate directional probability against category volatility, pricing hurdles, and correlation."""
    tax = dict(taxonomy) if isinstance(taxonomy, Mapping) else classify_instrument(symbol, venue=venue)
    pricing = (
        dict(pricing_structure)
        if isinstance(pricing_structure, Mapping)
        else compute_pair_pricing_structure(
            venue=venue,
            market_type=market_type,
            pair=symbol,
            price=price,
            bid=bid,
            ask=ask,
            quote_usd=quote_usd,
            leverage=leverage,
            taxonomy=tax,
        )
    )

    raw_prob = _clamp(_finite(raw_confidence, 0.50), 0.0, 0.99)
    archetype = str(tax.get("pair_archetype") or "crypto_alt_pair")
    directional = bool(tax.get("directional_tradable", True))
    asset_cat = str(tax.get("asset_category") or "crypto")
    sub_cat = str(tax.get("sub_category") or asset_cat)

    # Hard block for stablecoin-to-stablecoin / same-peg pairs
    if archetype == "stable_peg_pair" or not directional:
        return {
            "schema_version": 1,
            "symbol": symbol,
            "venue": str(venue).lower(),
            "market_type": str(market_type).lower(),
            "side": str(side or "HOLD").upper(),
            "asset_category": asset_cat,
            "sub_category": sub_cat,
            "pair_archetype": archetype,
            "directional_tradable": False,
            "actionable": False,
            "reason": "stable_peg_non_directional",
            "raw_probability": round(raw_prob, 6),
            "calibrated_probability": 0.0,
            "net_profit_probability": 0.0,
            "expected_move_pct": 0.0,
            "break_even_move_pct": round(_finite(pricing.get("break_even_move_pct"), 0.0), 6),
            "net_edge_pct": round(-_finite(pricing.get("break_even_move_pct"), 0.0), 6),
            "cost_efficiency_ratio": 0.0,
            "hurdle_z": 99.0,
            "recommended_sizing_multiplier": 0.0,
            "factors": {"stable_peg_block": -1.0},
        }

    sigma_15m_pct = max(0.02, _finite(tax.get("sigma_15m_pct"), 0.65))
    break_even_pct = max(0.01, _finite(pricing.get("break_even_move_pct"), 0.25))
    abs_chg = abs(_finite(change_pct, 0.0))
    vol_usd = max(0.0, _finite(volume_24h_usd, 0.0))
    side_norm = str(side or "BUY").upper().strip()

    # Expected 15m horizon move blends category sigma with bounded intraday velocity.
    # Avoid extrapolating overextended 24h blow-offs linearly into the next 15m bar.
    sigma_24h_pct = max(0.5, sigma_15m_pct * math.sqrt(96.0))
    extension_24h_z = abs_chg / sigma_24h_pct
    velocity_leg_pct = min(sigma_15m_pct * 1.15, abs_chg / 12.0)
    expected_move_pct = max(sigma_15m_pct * 0.45, (sigma_15m_pct * 0.65) + (velocity_leg_pct * 0.35))

    # 24h blow-off / exhaustion penalty when chasing an already-overextended move
    signed_chg = _finite(change_pct, 0.0)
    chasing_24h = (side_norm == "BUY" and signed_chg > 0.0) or (side_norm == "SELL" and signed_chg < 0.0)
    exhaustion_adj = 0.0
    if chasing_24h and extension_24h_z > 1.35:
        exhaustion_adj = -min(0.22, (extension_24h_z - 1.35) * 0.10)

    # Hurdle z-score: how many 15m standard deviations are needed solely to break even
    hurdle_z = break_even_pct / sigma_15m_pct
    net_edge_pct = expected_move_pct - break_even_pct
    cost_efficiency_ratio = expected_move_pct / max(break_even_pct, 0.01)

    # 1. Hurdle clearance adjustment (penalize sub-hurdle noise; reward clean cost clearance)
    if cost_efficiency_ratio >= 2.2:
        hurdle_adj = +0.08
    elif cost_efficiency_ratio >= 1.4:
        hurdle_adj = +0.04
    elif cost_efficiency_ratio >= 1.0:
        hurdle_adj = 0.0
    elif cost_efficiency_ratio >= 0.70:
        hurdle_adj = -0.09
    else:
        hurdle_adj = -0.18

    # High fee/spread hurdle relative to 15m sigma drags win probability
    if hurdle_z > 1.8:
        hurdle_adj -= min(0.14, (hurdle_z - 1.8) * 0.06)

    # 2. Liquidity / spread sanity factor
    spread_bps = _finite(pricing.get("live_spread_bps"), 10.0)
    if spread_bps > 60.0:
        liquidity_adj = -0.12
    elif spread_bps > 30.0:
        liquidity_adj = -0.06
    elif spread_bps <= 8.0:
        liquidity_adj = +0.03
    else:
        liquidity_adj = 0.0

    if vol_usd > 0.0 and vol_usd < 50_000.0 and asset_cat in {"crypto", "memecoin"}:
        liquidity_adj -= 0.06

    # 3. Orderbook alignment adjustment
    ob_norm = str(orderbook_alignment or "not_sampled").lower().strip()
    if ob_norm == "aligned":
        ob_adj = +0.05
    elif ob_norm == "opposed":
        ob_adj = -0.10
    else:
        ob_adj = 0.0

    # 4. Cross-category correlation & regime adjustment
    corr = correlation_context if isinstance(correlation_context, Mapping) else {}
    corr_adj = 0.0
    leader_align = str(corr.get("leader_alignment") or "").lower().strip()
    if leader_align == "aligned":
        corr_adj += min(0.07, 0.03 + abs(_finite(corr.get("leader_correlation"), 0.7)) * 0.05)
    elif leader_align == "opposed":
        corr_adj -= 0.09
    if bool(corr.get("memecoin_froth_alert")) and asset_cat == "memecoin" and side_norm == "BUY":
        corr_adj -= 0.12
    if bool(corr.get("depeg_stress")) and asset_cat in {"crypto", "memecoin"} and side_norm == "BUY":
        corr_adj -= 0.08

    # 5. Category structural prior adjustment (memecoins have fat-tail reversal risk)
    cat_adj = -0.04 if asset_cat == "memecoin" else (+0.02 if asset_cat in {"fiat_currency", "commodity"} else 0.0)

    # 6. Empirical shadow/fill validation Brier blend (when history differs from neutral 0.5)
    hist_score = _clamp(_finite(history_validation_score, 0.50), 0.05, 0.95)
    hist_adj = (hist_score - 0.50) * 0.25

    # 7. Unified global energy-flow bucket pressure alignment
    ef_ctx = energy_flow_context if isinstance(energy_flow_context, Mapping) else {}
    energy_adj = 0.0
    if "bucket_pressure" in ef_ctx and ef_ctx.get("bucket_pressure") is not None:
        bp = _clamp(_finite(ef_ctx.get("bucket_pressure"), 0.0), -1.0, 1.0)
        if side_norm == "BUY":
            if bp > 0.05:
                energy_adj = +min(0.05, bp * 0.15)
            elif bp < -0.05:
                energy_adj = -min(0.07, abs(bp) * 0.20)
        elif side_norm == "SELL":
            if bp < -0.05:
                energy_adj = +min(0.05, abs(bp) * 0.15)
            elif bp > 0.05:
                energy_adj = -min(0.07, bp * 0.20)

    # 8. Solar/CME empirical harmonic regime calibration + HNC Gate G5 ionospheric guard (strictly bounded)
    solar_cme_adj = 0.0
    hnc_g5_iono_adj = 0.0
    if isinstance(solar_cme_context, Mapping):
        b_adjs = solar_cme_context.get("bucket_probability_adjustments")
        if isinstance(b_adjs, Mapping):
            bkey = taxonomy_bucket(tax)
            solar_cme_adj = _clamp(_finite(b_adjs.get(bkey), 0.0), -0.05, 0.03)
        g5_verdict = str(solar_cme_context.get("hnc_g5_verdict") or "").upper()
        roti_raw = solar_cme_context.get("gnss_roti_tecu_min")
        roti_val = _finite(roti_raw, -1.0) if roti_raw is not None else -1.0
        burst_flag = bool(solar_cme_context.get("rstn_radio_burst_active", False))
        if g5_verdict == "VETO" or roti_val >= 0.142 or burst_flag:
            penalty = -0.015
            if int(leverage or 1) > 1 or asset_cat in {"crypto", "memecoin"}:
                penalty -= 0.010
            hnc_g5_iono_adj = _clamp(penalty, -0.03, 0.0)

    # 9. Narrative veracity / fake-news manipulation guard (strictly bounded)
    narrative_adj = 0.0
    if isinstance(narrative_context, Mapping):
        narrative_adj = _clamp(_finite(narrative_context.get("recommended_confidence_delta"), 0.0), -0.05, 0.02)

    # 10. Fixed HNC + QGITA Lighthouse + 9-Node Auris resonance lock (strictly bounded)
    qgita_hnc_adj = 0.0
    qgita_hnc_distortion_block = False
    qgita_hnc_aligned = False
    if isinstance(qgita_hnc_context, Mapping):
        qh_dir = str(qgita_hnc_context.get("direction") or "NEUTRAL").upper().strip()
        qh_state = str(qgita_hnc_context.get("hnc_harmonic_state") or "").upper().strip()
        qh_lhe = int(_finite(qgita_hnc_context.get("lhe_count"), 0))
        qh_lh_int = _clamp(_finite(qgita_hnc_context.get("lighthouse_intensity"), 0.0), 0.0, 1.0)
        qh_gamma = _clamp(_finite(qgita_hnc_context.get("hnc_coherence_gamma"), 0.65), 0.0, 1.0)
        qh_synapse = _clamp(_finite(qgita_hnc_context.get("auris_synapse"), 0.60), 0.0, 1.0)
        qh_tiger_cut = bool(qgita_hnc_context.get("auris_tiger_cut", False))
        qh_side = "BUY" if qh_dir in {"BUY", "BULLISH", "LONG"} else ("SELL" if qh_dir in {"SELL", "BEARISH", "SHORT"} else "NEUTRAL")
        if qh_state == "DISTORTION" or qh_tiger_cut:
            qgita_hnc_adj = -0.08
            if qh_state == "DISTORTION":
                qgita_hnc_distortion_block = True
        elif qh_side == side_norm and (qh_lhe > 0 or qh_lh_int >= 0.30):
            qgita_hnc_aligned = True
            qgita_hnc_adj = _clamp(0.03 + 0.05 * qh_gamma * qh_synapse + (0.02 if qh_lhe > 0 else 0.0), 0.0, 0.10)
        elif qh_side in {"BUY", "SELL"} and qh_side != side_norm and (qh_lhe > 0 or qh_lh_int >= 0.35):
            qgita_hnc_adj = -0.08

    calibrated_prob = _clamp(
        raw_prob + hurdle_adj + exhaustion_adj + liquidity_adj + ob_adj + corr_adj + cat_adj + hist_adj + energy_adj + solar_cme_adj + hnc_g5_iono_adj + narrative_adj + qgita_hnc_adj,
        0.02,
        0.94,
    )

    # Net-profit probability scales directional calibrated_prob by the half-normal 15m hurdle
    # clearance probability erfc(break_even / (sqrt(2) * sigma_eff)) calibrated to typical
    # median 15m dispersion (~0.65x taxonomy burst sigma) so raw probabilities aren't 3x inflated.
    sigma_eff_15m = max(0.02, min(sigma_15m_pct * 0.85, max(sigma_15m_pct * 0.65, expected_move_pct * 0.65)))
    hurdle_clearance_prob = math.erfc(break_even_pct / (math.sqrt(2.0) * sigma_eff_15m))
    raw_net_profit_prob = _clamp(calibrated_prob * hurdle_clearance_prob, 0.01, 0.92)

    # 10. Closed-loop empirical PAVA isotonic + temperature + Bayesian recalibration
    bkey_for_cal = taxonomy_bucket(tax)
    empirical_applied = False
    bucket_cred_wt = 1.0
    net_profit_prob = raw_net_profit_prob
    if isinstance(calibration_params, Mapping) and int(_finite(calibration_params.get("total_graded_samples"), 0)) >= 15:
        try:
            from aureon.autonomous.global_energy_prediction_engine import apply_empirical_probability_calibration

            net_profit_prob = apply_empirical_probability_calibration(
                raw_net_profit_prob,
                calibration_params,
                bucket=bkey_for_cal,
                venue=str(venue).lower(),
            )
            b_wts = calibration_params.get("bucket_credibility_weights")
            if isinstance(b_wts, Mapping) and bkey_for_cal in b_wts:
                bucket_cred_wt = _clamp(_finite(b_wts.get(bkey_for_cal), 1.0), 0.35, 1.50)
            empirical_applied = True
        except Exception:
            net_profit_prob = raw_net_profit_prob

    # Sizing multiplier combines category weight with calibrated edge and empirical credibility
    cat_weight = _finite(tax.get("category_sizing_weight"), 0.85)
    edge_scale = 0.65 + (net_profit_prob * 0.65)
    sizing_mult = _clamp(cat_weight * edge_scale * (0.75 + 0.25 * bucket_cred_wt), 0.40, 1.25)

    if hurdle_z > 3.0 or asset_cat == "stablecoin" or (chasing_24h and extension_24h_z > 1.8) or qgita_hnc_distortion_block:
        actionable = False
    elif empirical_applied:
        global_rate = max(0.08, _finite(calibration_params.get("global_realized_rate"), 0.20))
        actionable = bool(
            (net_profit_prob >= max(0.18, global_rate * 0.95) and cost_efficiency_ratio >= 1.0)
            or (net_profit_prob >= 0.42 and cost_efficiency_ratio >= 0.75)
        )
    else:
        actionable = bool(net_profit_prob >= 0.42 and cost_efficiency_ratio >= 0.75)

    factors_out: dict[str, float] = {
        "hurdle_adj": round(hurdle_adj, 4),
        "exhaustion_adj": round(exhaustion_adj, 4),
        "liquidity_adj": round(liquidity_adj, 4),
        "orderbook_adj": round(ob_adj, 4),
        "correlation_adj": round(corr_adj, 4),
        "category_adj": round(cat_adj, 4),
        "history_adj": round(hist_adj, 4),
        "energy_adj": round(energy_adj, 4),
        "solar_cme_adj": round(solar_cme_adj, 4),
        "narrative_adj": round(narrative_adj, 4),
    }
    if hnc_g5_iono_adj != 0.0:
        factors_out["hnc_g5_iono_adj"] = round(hnc_g5_iono_adj, 6)
    if qgita_hnc_adj != 0.0:
        factors_out["qgita_hnc_adj"] = round(qgita_hnc_adj, 4)

    return {
        "schema_version": 1,
        "symbol": symbol,
        "venue": str(venue).lower(),
        "market_type": str(market_type).lower(),
        "side": side_norm,
        "asset_category": asset_cat,
        "sub_category": sub_cat,
        "pair_archetype": archetype,
        "directional_tradable": True,
        "actionable": actionable,
        "qgita_hnc_aligned": qgita_hnc_aligned,
        "reason": "calibrated_cost_clearing" if actionable else "below_calibrated_cost_hurdle",
        "raw_probability": round(raw_prob, 6),
        "calibrated_probability": round(calibrated_prob, 6),
        "uncalibrated_net_profit_probability": round(raw_net_profit_prob, 6),
        "net_profit_probability": round(net_profit_prob, 6),
        "empirical_recalibration_applied": empirical_applied,
        "bucket_credibility_weight": round(bucket_cred_wt, 4),
        "expected_move_pct": round(expected_move_pct, 6),
        "break_even_move_pct": round(break_even_pct, 6),
        "net_edge_pct": round(net_edge_pct, 6),
        "cost_efficiency_ratio": round(cost_efficiency_ratio, 4),
        "hurdle_z": round(hurdle_z, 4),
        "recommended_sizing_multiplier": round(sizing_mult, 4),
        "factors": factors_out,
    }


def build_calibrated_probability_matrix(
    ticker_cache: Mapping[str, Any],
    *,
    correlation_snapshot: Mapping[str, Any] | None = None,
    top_n: int = 24,
    history_scores: Mapping[str, float] | None = None,
    energy_flow: Mapping[str, Any] | None = None,
    solar_cme_context: Mapping[str, Any] | None = None,
    narrative_context: Mapping[str, Any] | None = None,
    calibration_params: Mapping[str, Any] | None = None,
    qgita_hnc_signals: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a zero-HTTP calibrated probability matrix across all unified instruments."""
    corr_snap = correlation_snapshot if isinstance(correlation_snapshot, Mapping) else {}
    froth_alert = bool(corr_snap.get("memecoin_froth_alert", False))
    depeg_stress = bool(corr_snap.get("depeg_stress", False))
    cat_moves = corr_snap.get("category_moves") if isinstance(corr_snap.get("category_moves"), Mapping) else {}
    hist_map = history_scores if isinstance(history_scores, Mapping) else {}
    ef_buckets = (
        energy_flow.get("buckets")
        if isinstance(energy_flow, Mapping) and isinstance(energy_flow.get("buckets"), Mapping)
        else {}
    )

    rows: list[dict[str, Any]] = []
    by_category: dict[str, dict[str, Any]] = {}
    seen: set[str] = set()
    blocked_stable_pegs = 0

    for key, entry in (ticker_cache or {}).items():
        if not isinstance(entry, Mapping):
            continue
        k_str = str(key)
        if ":" not in k_str:
            continue
        venue = str(entry.get("exchange") or k_str.split(":", 1)[0]).lower().strip()
        pair = str(entry.get("pair") or k_str.split(":", 1)[-1]).upper().strip()
        dedup = f"{venue}:{pair}"
        if dedup in seen:
            continue
        seen.add(dedup)

        price = _finite(entry.get("price"), 0.0)
        if price <= 0.0:
            continue
        bid = _finite(entry.get("bid"), 0.0)
        ask = _finite(entry.get("ask"), 0.0)
        chg = _finite(entry.get("change24h", entry.get("change_24h", entry.get("change_pct"))), 0.0)
        vol = max(0.0, _finite(entry.get("volume", entry.get("volume_24h")), 0.0))

        tax = classify_instrument(
            pair,
            base=str(entry.get("base") or ""),
            quote=str(entry.get("quote") or ""),
            venue=venue,
        )
        if tax["pair_archetype"] == "stable_peg_pair":
            blocked_stable_pegs += 1
            continue

        market_type = "cfd" if venue == "capital" else "spot"
        cat = str(tax["asset_category"])
        bucket = taxonomy_bucket(tax)
        sigma = max(0.05, float(tax.get("sigma_15m_pct", 0.65)))
        ef_bucket_info = ef_buckets.get(bucket)
        bp = (
            _clamp(_finite(ef_bucket_info.get("pressure"), 0.0), -1.0, 1.0)
            if isinstance(ef_bucket_info, Mapping) and "pressure" in ef_bucket_info
            else 0.0
        )

        # Lookup optional fixed HNC + QGITA + Auris signal for this venue:pair or bare symbol
        qh_map = qgita_hnc_signals if isinstance(qgita_hnc_signals, Mapping) else {}
        qh_ctx = qh_map.get(dedup) or qh_map.get(pair)
        qh_locked_side = ""
        if isinstance(qh_ctx, Mapping) and not bool(qh_ctx.get("auris_tiger_cut", False)) and str(qh_ctx.get("hnc_harmonic_state") or "").upper() != "DISTORTION":
            qdir = str(qh_ctx.get("direction") or "").upper().strip()
            if qdir in {"BUY", "BULLISH", "LONG"} and (int(_finite(qh_ctx.get("lhe_count"), 0)) > 0 or _finite(qh_ctx.get("confidence"), 0.0) >= 0.55):
                qh_locked_side = "BUY"
            elif qdir in {"SELL", "BEARISH", "SHORT"} and (int(_finite(qh_ctx.get("lhe_count"), 0)) > 0 or _finite(qh_ctx.get("confidence"), 0.0) >= 0.55):
                qh_locked_side = "SELL"

        # Orient direction using locked HNC+QGITA+Auris confluence first, then 24h trend / energy pressure
        if qh_locked_side:
            side = qh_locked_side
        elif abs(chg) < sigma * 0.35 and abs(bp) >= 0.10:
            side = "BUY" if bp >= 0.0 else "SELL"
        else:
            side = "BUY" if chg >= 0.0 else "SELL"

        # Humped momentum confidence: peaks at healthy 24h extension (~0.75 sigma_24h)
        # and decays on overextended blow-off tops (>1.35 sigma_24h) instead of chasing exhaustion.
        sigma_24h = max(0.5, sigma * math.sqrt(96.0))
        ext_z = abs(chg) / sigma_24h
        if ext_z <= 0.75:
            trend_boost = 0.14 * (ext_z / 0.75)
        elif ext_z <= 1.35:
            trend_boost = 0.14 * (1.0 - 0.35 * ((ext_z - 0.75) / 0.60))
        else:
            trend_boost = max(-0.08, 0.091 - 0.09 * (ext_z - 1.35))
        raw_conf = _clamp(0.46 + trend_boost, 0.34, 0.66)

        # Infer simple leader alignment from category moves
        leader_chg = _finite(cat_moves.get("crypto_major" if cat in {"crypto", "memecoin"} else bucket), 0.0)
        leader_align = (
            "aligned"
            if (leader_chg > 0.15 and side == "BUY") or (leader_chg < -0.15 and side == "SELL")
            else "opposed"
            if (leader_chg < -0.25 and side == "BUY") or (leader_chg > 0.25 and side == "SELL")
            else "neutral"
        )
        hist_score = _finite(hist_map.get(bucket), 0.50)
        ef_ctx = (
            {"bucket_pressure": bp}
            if isinstance(ef_bucket_info, Mapping) and "pressure" in ef_bucket_info
            else None
        )

        cal = calibrate_candidate_probability(
            symbol=pair,
            venue=venue,
            market_type=market_type,
            side=side,
            raw_confidence=raw_conf,
            change_pct=chg,
            volume_24h_usd=vol,
            bid=bid,
            ask=ask,
            price=price,
            quote_usd=10.0,
            taxonomy=tax,
            correlation_context={
                "leader_alignment": leader_align,
                "leader_correlation": 0.78,
                "memecoin_froth_alert": froth_alert,
                "depeg_stress": depeg_stress,
            },
            history_validation_score=hist_score,
            energy_flow_context=ef_ctx,
            solar_cme_context=solar_cme_context,
            narrative_context=narrative_context,
            calibration_params=calibration_params,
            qgita_hnc_context=qh_ctx if isinstance(qh_ctx, Mapping) else None,
        )
        b_stat = by_category.setdefault(
            bucket,
            {
                "evaluated": 0,
                "actionable": 0,
                "prob_sum": 0.0,
                "net_prob_sum": 0.0,
                "hurdle_bps_sum": 0.0,
            },
        )
        b_stat["evaluated"] += 1
        if cal["actionable"]:
            b_stat["actionable"] += 1
        b_stat["prob_sum"] += float(cal["calibrated_probability"])
        b_stat["net_prob_sum"] += float(cal["net_profit_probability"])
        b_stat["hurdle_bps_sum"] += float(cal["break_even_move_pct"]) * 100.0
        rows.append(cal)

    rows.sort(
        key=lambda item: (
            1.0 if item["actionable"] else 0.0,
            float(item["net_profit_probability"]),
            float(item["cost_efficiency_ratio"]),
        ),
        reverse=True,
    )

    bucket_top_opportunities: list[dict[str, Any]] = []
    seen_top_buckets: set[str] = set()
    for r in rows:
        b = taxonomy_bucket(r)
        if b not in seen_top_buckets:
            seen_top_buckets.add(b)
            bucket_top_opportunities.append(r)

    category_calibration: dict[str, dict[str, Any]] = {}
    for bucket, stat in sorted(by_category.items()):
        n = max(1, int(stat["evaluated"]))
        category_calibration[bucket] = {
            "evaluated": int(stat["evaluated"]),
            "actionable": int(stat["actionable"]),
            "avg_calibrated_probability": round(stat["prob_sum"] / n, 4),
            "avg_net_profit_probability": round(stat["net_prob_sum"] / n, 4),
            "avg_break_even_bps": round(stat["hurdle_bps_sum"] / n, 2),
        }

    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "truth_status": "real_derived" if rows else "no_data",
        "generated_values": False,
        "evaluated_directional_pairs": len(rows),
        "blocked_stable_peg_pairs": blocked_stable_pegs,
        "actionable_pairs": sum(1 for r in rows if r["actionable"]),
        "per_category_calibration": category_calibration,
        "top_calibrated_opportunities": rows[: max(1, int(top_n))],
        "bucket_top_opportunities": bucket_top_opportunities,
    }
