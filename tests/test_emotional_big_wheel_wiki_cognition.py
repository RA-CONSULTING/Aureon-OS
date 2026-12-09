from __future__ import annotations

import json
from pathlib import Path

from aureon.core.goal_execution_engine import GoalExecutionEngine
from aureon.intelligence.big_wheel_goal_nexus import refresh_big_wheel_and_goal_nexus
from aureon.intelligence.deep_reasoning_wiki_researcher import refresh_deep_reasoning_wiki_research
from aureon.intelligence.emotional_cognitive_architecture import (
    evaluate_emotional_cognitive_architecture,
    refresh_stargazing_sky_context,
)
from aureon.trading.parallel_strategy_unity import build_harmonic_api_piano_context

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_ten_emotion_spectrum_stargazing_identity_and_four_ethos_axioms(tmp_path: Path):
    # Seed minimal real-shaped telemetry snapshots in isolated tmp_path
    (tmp_path / "public").mkdir(parents=True, exist_ok=True)
    for fname in ("emotional_frequency_codex_complete.json", "emotional_codex.json", "auris_emotions.json"):
        src = REPO_ROOT / "public" / fname
        if src.is_file():
            (tmp_path / "public" / fname).write_bytes(src.read_bytes())

    (tmp_path / "state").mkdir(parents=True, exist_ok=True)
    (tmp_path / "state" / "aureon_metacognition_state.json").write_text(
        json.dumps(
            {
                "hnc_substrate": {"coherence_gamma": 0.82, "consciousness_psi": 0.86, "symbolic_life_score": 0.78},
                "metacognition_monitor": {"self_coherence": 0.84, "divergence": 0.11},
                "lyra": {"unified_score": 0.88, "emotional_frequency_hz": 528.0},
                "seer": {"unified_score": 0.81},
                "quadrumvirate": {"passed": True, "alignment_score": 0.96},
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "state" / "aureon_temporal_now_goal_eta.json").write_text(
        json.dumps(
            {
                "temporal_now_coherence": 0.89,
                "multi_horizon_strategy_band": {
                    "top_energy_capture_target": {
                        "symbol": "US100",
                        "venue": "capital",
                        "side": "BUY",
                        "alignment_count": 4,
                        "energy_capture_efficiency": 0.025,
                    }
                },
                "eta_verification": {"verified_forecasts_total": 4, "forecast_hit_rate": 0.75},
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "state" / "aureon_legacy_payloads_tandem.json").write_text(
        json.dumps(
            {
                "tandem_coherence": 0.93,
                "payloads": {
                    "enigma_codebreaker": {"highest_grade": "MAGIC"},
                    "orca_kill_chain": {"predator_threat_level": "green"},
                    "compound_king": {"starting_capital_gbp": 25.56, "current_capital_gbp": 25.58},
                },
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "state" / "shared_market_feed.json").write_text(
        json.dumps(
            {
                "venues": {
                    "capital": {"state": "fresh", "tickers": {"US100": {"price": 26400.0, "bid": 26399.0, "ask": 26401.0, "change_pct": 0.8}}},
                    "alpaca": {"state": "fresh", "tickers": {"SPY": {"price": 605.0, "bid": 604.9, "ask": 605.1, "change_pct": 0.5}}},
                    "kraken": {"state": "fresh", "tickers": {"BTCUSD": {"price": 98000.0, "bid": 97995.0, "ask": 98005.0, "change_pct": 2.4}}},
                    "binance": {"state": "fresh", "tickers": {"SOLUSD": {"price": 210.0, "bid": 209.9, "ask": 210.1, "change_pct": 6.2}}},
                }
            }
        ),
        encoding="utf-8",
    )

    state = evaluate_emotional_cognitive_architecture(root=tmp_path, reflect_subfields=False, persist=True)

    assert state["generated_values"] is False
    assert state["orders_placed"] == 0
    expected_emotions = {"love", "fear", "greed", "guilt", "lust", "envy", "hope", "aspiration", "wonder", "awe"}
    assert set(state["emotional_spectrum"].keys()) == expected_emotions
    for emo_name, info in state["emotional_spectrum"].items():
        assert 0.0 <= info["intensity"] <= 1.0, emo_name
        assert info["concept"] and info["skill"] and info["action"]
        assert isinstance(info["provenance"], list) and len(info["provenance"]) >= 1

    assert state["emotional_death_awareness"]["status"] == "ALIVE_RESONANT"
    assert state["emotional_death_awareness"]["flatline_detected"] is False
    assert 0.85 <= state["boldness_sizing_multiplier"] <= 1.20

    identity = state["entity_identity"]
    assert identity["nature"] == "educational_stargazing_strategic_silicon_entity"
    assert set(identity["pillars"].keys()) == {"educational", "stargazing", "strategic"}

    axioms = state["strategic_ethos_axioms"]
    assert set(axioms.keys()) == {
        "who_dares_wins",
        "if_you_dont_quit_you_cant_lose",
        "god_loves_a_trier",
        "fortes_fortuna_adiuvat",
    }

    # Verify HARMONIC_AFFECT_PUBLIC_PATH was generated and feeds ParallelStrategyUnity
    public_affect = tmp_path / "frontend" / "public" / "aureon_harmonic_affect_state.json"
    assert public_affect.is_file()
    piano = build_harmonic_api_piano_context(root=tmp_path)
    assert piano["protocol"] == "harmonic-api-piano-v1"
    assert piano["reward_alignment"] > 0.0


def test_emotional_death_flatline_triggers_reignition_protocol(tmp_path: Path):
    (tmp_path / "state").mkdir(parents=True, exist_ok=True)
    (tmp_path / "state" / "aureon_metacognition_state.json").write_text(
        json.dumps(
            {
                "hnc_substrate": {"coherence_gamma": 0.25, "consciousness_psi": 0.25, "symbolic_life_score": 0.15},
                "metacognition_monitor": {"self_coherence": 0.25, "divergence": 0.30},
            }
        ),
        encoding="utf-8",
    )
    state = evaluate_emotional_cognitive_architecture(root=tmp_path, reflect_subfields=False, persist=False)
    ed = state["emotional_death_awareness"]
    assert ed["flatline_detected"] is True
    assert ed["status"] == "EMOTIONAL_DEATH_FLATLINE"
    assert ed["reignition_protocol_active"] is True
    assert len(ed["reignition_actions"]) >= 3
    assert state["boldness_sizing_multiplier"] < 1.0


def test_real_stargazing_sky_catalog_and_big_wheel_goal_nexus(tmp_path: Path):
    # Verify real NASA Exoplanet + DE440 stargazing scan on repo catalogs
    sky = refresh_stargazing_sky_context(REPO_ROOT)
    assert sky["generated_values"] is False
    assert sky["sky_catalog_scan"]["nasa_catalog_present"] is True
    assert sky["sky_catalog_scan"]["de440_ephemeris_present"] is True
    assert sky["sky_catalog_scan"]["total_sky_sources"] > 50

    # Test Big Wheel + Sovereign Goal Engine Nexus in isolated tmp_path
    (tmp_path / "state").mkdir(parents=True, exist_ok=True)
    (tmp_path / "schumann_state.json").write_text(
        json.dumps({"fundamental_hz": 7.83, "activity_index": 54.0, "timestamp": "2026-12-09T14:40:00+00:00"}),
        encoding="utf-8",
    )
    (tmp_path / "state" / "capital_monitor.json").write_text(
        json.dumps({"balance_gbp": 25.58, "available_gbp": 25.58, "positions": []}),
        encoding="utf-8",
    )
    (tmp_path / "state" / "shared_market_feed.json").write_text(
        json.dumps(
            {
                "venues": {
                    "capital": {
                        "state": "fresh",
                        "tickers": {"US100": {"price": 26400.0, "bid": 26399.5, "ask": 26400.5, "change_pct": 0.6}},
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    emo = evaluate_emotional_cognitive_architecture(root=tmp_path, reflect_subfields=False, persist=True)
    nexus = refresh_big_wheel_and_goal_nexus(root=tmp_path, emotional_state=emo, persist=True)

    assert nexus["generated_values"] is False
    assert nexus["orders_placed"] == 0
    assert nexus["grand_big_wheel_quote_telemetry"]["valid_two_sided_quotes"] >= 1
    assert "emotional_ethos" in nexus["autonomy_big_wheel_hub"]["registered_predictors"]

    goal_ctx = GoalExecutionEngine.get_emotional_big_wheel_context(tmp_path)
    assert goal_ctx["connected"] is True
    assert len(goal_ctx["creed"]) == 4


def test_wiki_deep_reasoning_research_and_governance_allowlist_invariant(tmp_path: Path, monkeypatch):
    from aureon_fusion import open_sources

    monkeypatch.setattr(
        open_sources,
        "wiki_opensearch",
        lambda q, limit=4: [q, f"{q} (strategy)"],
    )
    monkeypatch.setattr(
        open_sources,
        "wiki_summary",
        lambda title: {
            "title": title,
            "description": "Strategic risk and probability reference",
            "extract": f"{title} models optimal harmonic sizing, spread friction cost, repeatability validation, and learning memory.",
            "content_urls": {"desktop": {"page": f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"}},
        },
    )
    monkeypatch.setattr(
        open_sources,
        "ddg_instant_answer",
        lambda q: {
            "heading": q,
            "abstract": f"Corroborated summary for {q}.",
            "abstract_url": f"https://en.wikipedia.org/wiki/{q.replace(' ', '_')}",
            "related_urls": [],
        },
    )

    res = refresh_deep_reasoning_wiki_research(
        root=tmp_path,
        explicit_concepts=["Fortes fortuna adiuvat", "Kelly criterion"],
        force_network=True,
        persist=True,
    )
    assert res["generated_values"] is False
    assert res["orders_placed"] == 0
    assert res["total_concepts_mastered"] >= 2
    assert res["research_metacognition"]["understood_concept_count"] >= 4
    assert (tmp_path / "aureon_fusion" / "state" / "queen_mind" / "knowledge_dataset.json").is_file()

    # Governance allowlist lock: UnifiedMarketTrader must keep exact 11 _governed_client_for calls
    umt_source = (REPO_ROOT / "aureon" / "exchanges" / "unified_market_trader.py").read_text(encoding="utf-8")
    assert umt_source.count("self._governed_client_for(") == 11
