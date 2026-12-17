from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aureon.autonomous.aureon_autonomy_hub import adapt_harmonic_field
from aureon.harmonic.global_harmonic_field import GlobalHarmonicField, get_global_field
from aureon.trading.full_cycle_now_leapfrog_underwriter import (
    compute_enigma_rotor_alignment,
    compute_full_cycle_underwriting,
    evaluate_leapfrog_enigma_swap,
    now_freshness_weight,
    run_full_cycle_underwriter,
)
from aureon.trading.order_lifecycle import (
    append_event,
    is_active_route,
    reconcile_stale_lifecycles,
)


def test_now_freshness_exponential_decay() -> None:
    assert now_freshness_weight(0.0) == 1.0
    w_45 = now_freshness_weight(45.0)
    assert math.isclose(w_45, math.exp(-1.0), rel_tol=1e-3)
    assert now_freshness_weight(180.0) < 0.05
    assert now_freshness_weight(None) == 0.5


def test_full_cycle_underwriting_approves_net_positive_and_blocks_high_friction() -> None:
    enigma = compute_enigma_rotor_alignment(
        symbol="ETHUSD",
        side="BUY",
        hnc_coherence=0.84,
        kuramoto_r=0.90,
        seer_score=0.72,
        lyra_score=0.74,
        tandem_coherence=0.88,
        observer_collapse_by_symbol={"ETHUSD": {"action": "BUY", "field_coherence": 0.85}},
        legacy_tandem={"top_tandem_target": {"symbol": "ETHUSD", "side": "BUY"}},
    )
    assert enigma["enigma_grade"] in {"CLEAR", "ULTRA_CLEAR"}

    good = compute_full_cycle_underwriting(
        venue="capital",
        market_type="cfd",
        symbol="NATURALGAS",
        side="BUY",
        notional_usd=40.0,
        raw_confidence=0.82,
        expected_move_pct=1.40,
        spread_pct=0.08,
        age_sec=4.0,
        expected_eta_min=8.0,
        enigma_alignment=enigma,
    )
    assert good["underwritten_approved"] is True
    assert good["underwritten_ev_net_pct"] > 0.04
    assert good["underwritten_ev_net_usd"] >= 0.01
    assert good["energy_velocity_usd_per_min"] > 0.0

    # High-friction / tiny expected move must be rejected
    bad_friction = compute_full_cycle_underwriting(
        venue="kraken",
        market_type="spot",
        symbol="TINYUSD",
        side="BUY",
        notional_usd=6.0,
        raw_confidence=0.58,
        expected_move_pct=0.25,
        spread_pct=0.20,
        age_sec=5.0,
        expected_eta_min=10.0,
        enigma_alignment=enigma,
    )
    assert bad_friction["underwritten_approved"] is False
    assert "full_cycle_net_ev_non_positive_after_friction" in bad_friction["blockers"]

    # Stale quote outside the NOW window must be rejected
    stale = compute_full_cycle_underwriting(
        venue="capital",
        market_type="cfd",
        symbol="GOLD",
        side="BUY",
        notional_usd=40.0,
        raw_confidence=0.85,
        expected_move_pct=1.50,
        age_sec=180.0,
        expected_eta_min=10.0,
        enigma_alignment=enigma,
    )
    assert stale["underwritten_approved"] is False
    assert "stale_outside_now_window" in stale["blockers"]


def test_leapfrog_and_enigma_swap_respects_min_notional_and_profit_modes() -> None:
    target_b = {
        "venue": "kraken",
        "market_type": "spot",
        "symbol": "SOLUSD",
        "side": "BUY",
        "p_full_cycle": 0.78,
        "underwritten_ev_net_usd": 0.22,
        "energy_velocity_usd_per_min": 0.022,
        "underwritten_approved": True,
    }

    # Sub-minimum Kraken lot ($4.91 < $5.00 costmin) must NOT attempt an order
    sub_min = evaluate_leapfrog_enigma_swap(
        position={
            "id": "kraken-spot-TRUMP",
            "venue": "kraken",
            "market_type": "spot",
            "symbol": "TRUMPUSD",
            "base_asset": "TRUMP",
            "current_value_usd": 4.91,
            "entry_value_usd": 25.75,
            "true_net_profit_usd": -20.90,
            "hold_seconds": 120000.0,
        },
        same_venue_targets=[target_b],
        cross_venue_targets=[target_b],
        observer_collapse_by_symbol={"TRUMPUSD": {"action": "SELL", "net_collapse_vector": -0.4}},
        tandem_coherence=0.90,
        recovery_swap_enabled=True,
    )
    assert sub_min["action"] == "HOLD_SUB_MIN_NOTIONAL"
    assert sub_min["executable_now"] is False

    # Profitable position A triggers PROFIT_LEAPFROG_SWAP into faster B
    profit_swap = evaluate_leapfrog_enigma_swap(
        position={
            "id": "kraken-spot-ETH",
            "venue": "kraken",
            "market_type": "spot",
            "symbol": "ETHUSD",
            "base_asset": "ETH",
            "current_value_usd": 8.50,
            "entry_value_usd": 8.00,
            "true_net_profit_usd": 0.42,
            "hold_seconds": 420.0,
        },
        same_venue_targets=[target_b],
        cross_venue_targets=[target_b],
        observer_collapse_by_symbol={"ETHUSD": {"action": "HOLD", "net_collapse_vector": 0.02}},
        tandem_coherence=0.88,
        recovery_swap_enabled=True,
    )
    assert profit_swap["action"] == "PROFIT_LEAPFROG_SWAP"
    assert profit_swap["executable_now"] is True
    assert profit_swap["target"]["symbol"] == "SOLUSD"

    # High-fee Kraken Spot loss churn is blocked by default (KRAKEN_SPOT_ALLOW_LOSS_SWAP=0)
    enigma_blocked = evaluate_leapfrog_enigma_swap(
        position={
            "id": "kraken-spot-CRO",
            "venue": "kraken",
            "market_type": "spot",
            "symbol": "CROUSD",
            "base_asset": "CRO",
            "current_value_usd": 5.87,
            "entry_value_usd": 10.87,
            "true_net_profit_usd": -5.11,
            "hold_seconds": 122000.0,
        },
        same_venue_targets=[target_b],
        cross_venue_targets=[target_b],
        observer_collapse_by_symbol={"CROUSD": {"action": "SELL", "net_collapse_vector": -0.5}},
        tandem_coherence=0.92,
        recovery_swap_enabled=True,
    )
    assert enigma_blocked["action"] == "HOLD_WAIT_NOW"
    assert enigma_blocked["executable_now"] is False

    # Low-fee venue stagnant lot >= $5.00 triggers ENIGMA_ENERGY_SWAP when target EV clears 2.0x switching cost
    binance_target = dict(target_b, venue="binance", underwritten_ev_net_usd=0.22)
    enigma_swap = evaluate_leapfrog_enigma_swap(
        position={
            "id": "binance-spot-CRO",
            "venue": "binance",
            "market_type": "spot",
            "symbol": "CROUSD",
            "base_asset": "CRO",
            "current_value_usd": 5.87,
            "entry_value_usd": 10.87,
            "true_net_profit_usd": -5.11,
            "hold_seconds": 122000.0,
        },
        same_venue_targets=[binance_target],
        cross_venue_targets=[binance_target],
        observer_collapse_by_symbol={"CROUSD": {"action": "SELL", "net_collapse_vector": -0.5}},
        tandem_coherence=0.92,
        recovery_swap_enabled=True,
    )
    assert enigma_swap["action"] == "ENIGMA_ENERGY_SWAP"
    assert enigma_swap["executable_now"] is True


def test_stale_zombie_order_lifecycle_reconciliation(tmp_path: Path) -> None:
    old_ts = (datetime.now(timezone.utc) - timedelta(hours=6)).isoformat()
    append_event(
        event_type="broker_acknowledged",
        status="broker_acknowledged",
        lifecycle_id="olife-zombie-eth",
        root=tmp_path,
        generated_at=old_ts,
        route_key="kraken:margin:ETHUSDT:SELL",
        venue="kraken",
        market_type="margin",
        symbol="ETHUSDT",
        side="SELL",
        broker_order_id="OPLQBW-ZOMBIE",
        client_order_id="cid-zombie",
        venue_status="open",
        verification_source="test",
    )
    # Expired ack must NOT block live route even before explicit reconciliation
    assert is_active_route("kraken:margin:ETHUSDT:SELL", root=tmp_path) is False
    rec = reconcile_stale_lifecycles(live_open_route_keys=set(), live_open_order_ids=set(), root=tmp_path)
    assert rec["reconciled_count"] == 1
    assert rec["active_lifecycle_count"] == 0


def test_global_harmonic_field_wisdom_layer_coercion_and_adapter() -> None:
    field = get_global_field()
    # Passing a GlobalHarmonicField instance accidentally must no longer raise TypeError
    layer = field.update_wisdom_layer(fear_greed=field)  # type: ignore[arg-type]
    assert 0.0 <= layer.value <= 1.0
    sig = adapt_harmonic_field({}, "BTCUSD")
    assert sig is not None
    assert sig.direction in {"BULLISH", "BEARISH", "NEUTRAL"}
    assert 0.0 <= float(sig.payload["omega"]) <= 1.0


def test_run_full_cycle_underwriter_end_to_end(tmp_path: Path) -> None:
    (tmp_path / "shared_market_feed.json").write_text(
        json.dumps(
            {
                "quotes": [
                    {"venue": "kraken", "pair": "SOLUSD", "base": "SOL", "price": 150.0, "bid": 149.95, "ask": 150.05, "change_24h_pct": 3.2, "age_sec": 3.0},
                    {"venue": "capital", "pair": "NATURALGAS", "base": "NATURALGAS", "price": 3.10, "bid": 3.098, "ask": 3.102, "change_24h_pct": 2.4, "age_sec": 2.0},
                    {"venue": "binance", "pair": "BTCUSDC", "base": "BTC", "price": 90000.0, "bid": 89995.0, "ask": 90005.0, "change_24h_pct": 1.8, "age_sec": 4.0},
                    {"venue": "alpaca", "pair": "NVDA", "base": "NVDA", "price": 135.0, "bid": 134.98, "ask": 135.02, "change_24h_pct": 1.5, "age_sec": 5.0},
                ]
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "aureon_equity_energy_pressure.json").write_text(
        json.dumps(
            {
                "venues": {
                    "kraken": {"equity_usd": 23.69, "free_usd": 12.88, "deployable_pressure_usd": 9.88},
                    "capital": {"equity_usd": 34.12, "free_usd": 34.12, "deployable_pressure_usd": 18.77},
                    "alpaca": {"equity_usd": 6.94, "free_usd": 6.94, "deployable_pressure_usd": 4.94},
                    "binance": {"equity_usd": 0.0, "free_usd": 0.0, "deployable_pressure_usd": 0.0},
                }
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "aureon_legacy_payloads_tandem.json").write_text(
        json.dumps(
            {
                "active_payload_count": 8,
                "total_payload_count": 8,
                "tandem_coherence": 0.91,
            }
        ),
        encoding="utf-8",
    )
    out = run_full_cycle_underwriter(state_dir=tmp_path, publish_bus=False)
    assert out["generated_values"] is False
    assert out["zero_http_calls"] is True
    assert out["orders_placed"] == 0
    assert out["summary"]["exchanges_total"] == 4
    assert out["summary"]["candidates_underwritten"] >= 3
    assert (tmp_path / "aureon_full_cycle_leapfrog_underwriter.json").is_file()


def test_run_full_cycle_underwriter_reads_nested_venues_shared_feed(tmp_path: Path) -> None:
    now_iso = datetime.now(timezone.utc).isoformat()
    (tmp_path / "shared_market_feed.json").write_text(
        json.dumps(
            {
                "schema": "aureon.shared_market_feed.v1",
                "updated_at": now_iso,
                "venues": {
                    "kraken": {
                        "fetched_at": now_iso,
                        "quotes": {
                            "SOL": {"pair": "SOLUSD", "price": 150.0, "bid": 149.95, "ask": 150.05, "change_24h_pct": 3.4, "provider_ts": now_iso},
                        },
                    },
                    "binance": {
                        "fetched_at": now_iso,
                        "quotes": {
                            "BTC": {"pair": "BTCUSDC", "price": 90000.0, "bid": 89995.0, "ask": 90005.0, "change_24h_pct": 2.1, "provider_ts": now_iso},
                        },
                    },
                    "capital": {
                        "fetched_at": now_iso,
                        "quotes": {
                            "NATURALGAS": {"pair": "NATURALGAS", "price": 3.10, "bid": 3.098, "ask": 3.102, "change_24h_pct": 2.6, "provider_ts": now_iso},
                        },
                    },
                    "alpaca": {
                        "fetched_at": now_iso,
                        "quotes": {
                            "NVDA": {"pair": "NVDA", "price": 135.0, "bid": 134.98, "ask": 135.02, "change_24h_pct": 1.8, "provider_ts": now_iso},
                        },
                    },
                },
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "aureon_legacy_payloads_tandem.json").write_text(
        json.dumps(
            {
                "active_payload_count": 8,
                "total_payload_count": 8,
                "tandem_coherence": 0.91,
            }
        ),
        encoding="utf-8",
    )
    out = run_full_cycle_underwriter(state_dir=tmp_path, publish_bus=False)
    assert out["summary"]["now_freshness_w"] > 0.85
    assert out["summary"]["exchange_layers_operational"] == 20
    assert out["summary"]["exchange_layers_total"] == 20
    assert out["summary"]["candidates_underwritten"] >= 4
