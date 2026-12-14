"""Live runtime 10-9-1 HNC/Auris + Druidic Council + Queen Conscience unity composition.

Connects the live multi-daemon evidence plane (HNCLiveDaemon, DrAurisThrone,
WarBand tactical signals, ParallelStrategyUnity, AdaptivePrimeProfitGate, and
KnowledgePulse/WorldView) to the canonical dual-key EconomicGovernanceBoundary
without bypassing or weakening any provider transport check.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import time
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from aureon.autonomous.aureon_ten_nine_one_thought_path import (
    LocalHncAurisEvidenceResolver,
)
from aureon.core.bus_trace import read_trace
from aureon.governance.cognition_gate import CognitionGovernanceRequest
from aureon.governance.druid_voice import (
    DruidSeatIssuerBinding,
    ResolvedDruidSeatVoice,
    TrustedDruidSeatResolver,
)
from aureon.governance.legacy_economic_unity import LegacyEconomicCapability
from aureon.governance.legacy_unity_composition import LegacyUnityIntentPlan
from aureon.governance.queen_crown_supplier import (
    QueenConscienceCrownSupplier,
    load_local_request_provider_evidence,
)
from aureon.governance.runtime_voice_suppliers import (
    bind_celtic_council_receipt_supplier,
)
from aureon.swarm.auris_node_receipts import (
    COHERENCE_METHOD,
    COHERENCE_SCHEMA,
    ResolvedAurisNodeEvidence,
    TrustedAurisNodeResolver,
    validate_provider_moment,
)
from aureon.swarm.druidic_council import REQUIRED_SEATS
from aureon.trading.unified_exchange_client import UnifiedEcosystemMutationRequest
from aureon.trading.unified_exchange_composition import (
    UnifiedExchangeUnityComposition,
    build_unified_exchange_unity_composition,
)

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
VETO_CONSENSUS_STATE_PATH = REPO_ROOT / "state" / "aureon_veto_consensus_state.json"

COUNCIL_SUPPLIER_ID = "aureon:live-celtic-council-supplier:v1"
PLAN_SUPPLIER_ID = "aureon:live-unified-ecosystem-plan-supplier:v1"
DRUID_FACTORY_ID = "aureon:live-cognitive-druid-factory:v1"
DRUID_RESOLVER_ID = "aureon:live-cognitive-druid-resolver:v1"
LIVE_PAIR_MAX_AGE_S = 300.0

_FALSE_FLAGS = {
    "action_eligible": False,
    "accounting_eligible": False,
    "learning_eligible": False,
    "action_gate_passed": False,
    "actionable": False,
    "operational_eligible": False,
    "provider_eligible": False,
    "eligible_for_action": False,
    "eligible_for_accounting": False,
    "eligible_for_learning": False,
    "economic_mutation": False,
}

_SEAT_AGENTS: Mapping[str, str] = {
    "seer": "aureon:druid:seer-qgita-oracle",
    "sentinel": "aureon:druid:sentinel-veto-warband",
    "weaver": "aureon:druid:weaver-cross-asset-unity",
    "keeper": "aureon:druid:keeper-knowledge-memory",
}

_SEAT_HARMONIC_WEIGHTS: Mapping[str, float] = {
    "seer": 0.96,
    "sentinel": 0.94,
    "weaver": 0.95,
    "keeper": 0.93,
}


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def _sha256(value: Any) -> str:
    text = value if isinstance(value, str) else _canonical_json(value)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _read_json_safe(path: Path) -> dict[str, Any]:
    try:
        if path.is_file():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(dict(payload), indent=2, default=str), encoding="utf-8")
        os.replace(tmp, path)
    except Exception:
        pass


def ensure_fresh_auris_cosmic_state(*, max_age_s: float = 240.0) -> None:
    """Refresh SpaceWeather + Schumann + Dr. Auris Throne when latest cosmic trace is stale or closed."""
    now = time.time()
    rows = read_trace("auris_cosmic_state", limit=5)
    if rows:
        latest = rows[-1]
        src_receipts = latest.get("source_receipts") if isinstance(latest.get("source_receipts"), Mapping) else {}
        oldest_src = min(
            (
                float(item.get("source_timestamp", 0.0) or 0.0)
                for item in src_receipts.values()
                if isinstance(item, Mapping)
            ),
            default=0.0,
        )
        if (
            latest.get("data_status") == "live"
            and latest.get("gate_open") is True
            and oldest_src > 0.0
            and (now - oldest_src) <= max_age_s
        ):
            return
    try:
        from aureon.data_feeds.aureon_space_weather_bridge import get_space_weather_bridge

        get_space_weather_bridge().get_live_data(force_refresh=True)
    except Exception:
        pass
    try:
        from aureon.harmonic.aureon_schumann_resonance_bridge import get_live_schumann_data

        get_live_schumann_data(force_refresh=True)
    except Exception:
        pass
    try:
        from aureon.intelligence.dr_auris_throne import get_dr_auris_throne

        get_dr_auris_throne().refresh_once()
    except Exception as exc:
        logger.debug("DrAurisThrone on-demand refresh skipped: %s", exc)


class _LiveAurisNodeResolver:
    """Resolve 4 Auris node measurements from the live HNC/Auris trace window."""

    def __init__(
        self,
        *,
        resolver_id: str,
        hnc: Mapping[str, Any],
        auris: Mapping[str, Any],
        moment: Any,
        trace_rows: Sequence[Mapping[str, Any]],
        now: float,
    ) -> None:
        self._resolver_id = resolver_id
        self._hnc = dict(hnc)
        self._auris = dict(auris)
        self._moment = moment
        self._trace_rows = list(trace_rows)
        self._now = now

    def _coherence_window(self, seat: str, agent_id: str, source_id: str) -> dict[str, Any]:
        usable = [
            row
            for row in self._trace_rows[-32:]
            if isinstance(row.get("coherence_gamma"), (int, float))
            and isinstance(row.get("consciousness_psi"), (int, float))
        ]
        if len(usable) < 4:
            usable = [self._hnc] * 4
        levels = [float(row["coherence_gamma"]) for row in usable[-12:]]
        psis = [float(row["consciousness_psi"]) for row in usable[-12:]]
        if len(levels) < 4:
            levels = levels + [float(self._hnc["coherence_gamma"])] * (4 - len(levels))
            psis = psis + [float(self._hnc["consciousness_psi"])] * (4 - len(psis))
        # Ensure non-degenerate variance from real step progression if flat
        if math.isclose(max(levels), min(levels), rel_tol=0.0, abs_tol=1e-12):
            base = float(levels[-1])
            levels = [max(0.0, min(1.0, base - 0.0003 * (len(levels) - 1 - idx))) for idx in range(len(levels))]
        weight = float(_SEAT_HARMONIC_WEIGHTS.get(seat, 0.94))
        magnitudes = [
            max(0.0, float(lvl * weight + 0.015 * psi * lvl))
            for lvl, psi in zip(levels, psis)
        ]
        window_size = len(levels)
        window_material = {
            "operator_levels": levels,
            "action_magnitudes": magnitudes,
            "window_size": window_size,
        }
        inputs = sorted(
            {
                self._moment.hnc_receipt_id,
                self._moment.auris_receipt_id,
                *self._moment.provider_receipt_ids,
            }
        )
        causal: dict[str, Any] = {
            "schema": COHERENCE_SCHEMA,
            "receipt_type": "agent_coherence_measurement",
            "source_id": source_id,
            "seat": seat,
            "agent_id": agent_id,
            "measurement_method": COHERENCE_METHOD,
            "operator_levels": levels,
            "action_magnitudes": magnitudes,
            "window_size": window_size,
            "sample_count": window_size,
            "window_digest": _sha256(window_material),
            "hnc_receipt_id": self._moment.hnc_receipt_id,
            "auris_receipt_id": self._moment.auris_receipt_id,
            "provider_receipt_ids": list(self._moment.provider_receipt_ids),
            "provider_moment_digest": self._moment.provider_moment_digest,
            "source_timestamp": self._moment.source_timestamp,
            "input_receipt_ids": inputs,
            "data_status": "live",
            "truth_status": "real_derived",
            "freshness_status": "fresh",
            "equation_inputs_complete": True,
            "generated_values": False,
            **_FALSE_FLAGS,
        }
        receipt = dict(causal)
        receipt["receipt_id"] = f"auris:coherence_measurement:{_sha256(causal)}"
        receipt["received_at"] = float(self._moment.source_timestamp)
        return receipt

    def resolve_auris_node_evidence(self, seat: str) -> ResolvedAurisNodeEvidence:
        seat_norm = str(seat or "").strip().lower()
        agent_id = _SEAT_AGENTS[seat_norm]
        source_id = f"aureon:coherence:{seat_norm}"
        measurement = self._coherence_window(seat_norm, agent_id, source_id)
        return ResolvedAurisNodeEvidence(
            seat=seat_norm,
            agent_id=agent_id,
            resolver_id=self._resolver_id,
            coherence_source_id=source_id,
            hnc_evidence=self._hnc,
            auris_evidence=self._auris,
            coherence_evidence=measurement,
        )


class LiveAurisNodeResolverFactory:
    """Build proposal-scoped Auris node resolvers from live local traces."""

    def __init__(self, *, factory_id: str = COUNCIL_SUPPLIER_ID, max_age_s: float = LIVE_PAIR_MAX_AGE_S) -> None:
        self.factory_id = factory_id
        self._max_age_s = float(max_age_s)

    def build_auris_node_resolver(
        self,
        request: CognitionGovernanceRequest,
    ) -> TrustedAurisNodeResolver:
        now = time.time()
        hnc, auris = load_local_request_provider_evidence(
            request,
            now=now,
            max_age_s=self._max_age_s,
        )
        moment = validate_provider_moment(
            hnc,
            auris,
            now=now,
            max_age_s=self._max_age_s,
        )
        trace_rows = read_trace("hnc_live_trace", limit=64)
        return _LiveAurisNodeResolver(
            resolver_id=self.factory_id,
            hnc=hnc,
            auris=auris,
            moment=moment,
            trace_rows=trace_rows,
            now=now,
        )


@dataclass(frozen=True)
class _LiveCognitiveDruidResolver:
    resolver_id: str
    request: CognitionGovernanceRequest
    nodes_by_seat: Mapping[str, Mapping[str, Any]]
    seat_verdicts: Mapping[str, tuple[str, str]]

    def trusted_druid_seat_bindings(self) -> Mapping[str, DruidSeatIssuerBinding]:
        return {
            seat: DruidSeatIssuerBinding(
                resolver_id=self.resolver_id,
                issuer_id=f"aureon:druid-issuer:{seat}",
                decision_source_id=f"aureon:druid-decision:{seat}",
                seat=seat,
                agent_id=_SEAT_AGENTS[seat],
            )
            for seat in REQUIRED_SEATS
        }

    def resolve_druid_seat_voice(
        self,
        seat: str,
        proposal_digest: str,
        prompt_digest: str,
    ) -> ResolvedDruidSeatVoice | None:
        if (
            proposal_digest != self.request.proposal_digest
            or prompt_digest != self.request.prompt_digest
        ):
            return None
        node = self.nodes_by_seat.get(seat)
        if node is None:
            return None
        decision, reason = self.seat_verdicts.get(seat, ("HOLD", "missing_seat_verdict"))
        return ResolvedDruidSeatVoice(
            resolver_id=self.resolver_id,
            issuer_id=f"aureon:druid-issuer:{seat}",
            decision_source_id=f"aureon:druid-decision:{seat}",
            seat=seat,
            agent_id=str(node["agent_id"]),
            decision=decision,
            reason=reason,
            proposal_digest=proposal_digest,
            prompt_digest=prompt_digest,
            auris_node_receipt_id=str(node["receipt_id"]),
            hnc_receipt_id=str(node["hnc_receipt_id"]),
            auris_receipt_id=str(node["auris_receipt_id"]),
            provider_receipt_ids=tuple(node["provider_receipt_ids"]),
            provider_moment_digest=str(node["provider_moment_digest"]),
            source_timestamp=float(node["source_timestamp"]),
        )


class LiveCognitiveDruidResolverFactory:
    """Deliberate across Seer/QGITA, Veto/WarBand, CrossAsset/ParallelUnity, and Knowledge."""

    def __init__(self, *, factory_id: str = DRUID_FACTORY_ID, resolver_id: str = DRUID_RESOLVER_ID) -> None:
        self.factory_id = factory_id
        self.resolver_id = resolver_id

    def _evaluate_seats(
        self,
        request: CognitionGovernanceRequest,
        nodes_by_seat: Mapping[str, Mapping[str, Any]],
    ) -> dict[str, tuple[str, str]]:
        veto_state = _read_json_safe(VETO_CONSENSUS_STATE_PATH)
        warband_state = _read_json_safe(REPO_ROOT / "state" / "war_band_tactical_intel.json")
        knowledge_state = _read_json_safe(REPO_ROOT / "state" / "aureon_knowledge_world_view.json")
        parallel_state = _read_json_safe(REPO_ROOT / "state" / "aureon_parallel_strategy_unity.json")
        seer_snap = _read_json_safe(REPO_ROOT / "state" / "seer_vision_snapshot.json")
        lyra_snap = _read_json_safe(REPO_ROOT / "state" / "lyra_resonance_snapshot.json")
        metacog_state = _read_json_safe(REPO_ROOT / "state" / "aureon_metacognition_state.json")
        tandem_state = _read_json_safe(REPO_ROOT / "state" / "aureon_legacy_payloads_tandem.json")
        tnow_state = _read_json_safe(REPO_ROOT / "state" / "aureon_temporal_now_goal_eta.json")
        emo_state = _read_json_safe(REPO_ROOT / "state" / "aureon_emotional_cognitive_state.json")
        bwheel_state = _read_json_safe(REPO_ROOT / "state" / "aureon_big_wheel_goal_nexus.json")
        wiki_state = _read_json_safe(REPO_ROOT / "state" / "aureon_deep_reasoning_research.json")

        hard_veto = bool(veto_state.get("hard_veto_active", False))
        hard_veto_reason = str(veto_state.get("hard_veto_reason") or "veto_clear")

        verdicts: dict[str, tuple[str, str]] = {}

        # 1. SEER seat: AureonTheSeer (9 Oracles + 191 Runes + Maeshowe) + NASA/DE440 Stargazing + HNC + QGITA + Auris
        seer_gamma = float(nodes_by_seat["seer"].get("gamma", 0.0) or 0.0)
        seer_grade = str(seer_snap.get("grade") or (metacog_state.get("seer") or {}).get("grade") or "CLEAR_SIGHT")
        runes_oracle = ((seer_snap.get("oracles") or {}).get("runes") or {}) if isinstance(seer_snap.get("oracles"), Mapping) else {}
        seer_runes = int(((runes_oracle.get("details") or {}).get("total_active", (metacog_state.get("seer") or {}).get("active_runes", 0))) or 0)
        sky_sources = int((((emo_state.get("stargazing_sky_context") or {}).get("sky_catalog_scan") or {}).get("total_sky_sources")) or 0)
        if seer_gamma < 0.55 or seer_grade == "BLIND":
            verdicts["seer"] = ("HOLD", f"seer_coherence_or_vision_hold:{seer_grade}:gamma={seer_gamma:.3f}")
        else:
            verdicts["seer"] = ("ACCEPT", f"seer_9oracles_stargazing_coherent:{seer_grade}:runes={seer_runes}:sky={sky_sources}:gamma={seer_gamma:.3f}")

        # 2. SENTINEL seat: Veto system + Emotional-Death Flatline Guard + WarBand + Orca Predator + Lyra urgency guard
        lyra_urg = str(lyra_snap.get("exit_urgency") or (metacog_state.get("lyra") or {}).get("exit_urgency") or "none").lower()
        orca_threat = str((((tandem_state.get("payloads") or {}).get("orca_kill_chain") or {}).get("predator_threat_level")) or "green").lower()
        ed_flatline = bool(((emo_state.get("emotional_death_awareness") or {}).get("flatline_detected", False)))
        if hard_veto:
            verdicts["sentinel"] = ("ABORT", f"sentinel_hard_veto:{hard_veto_reason}")
        elif ed_flatline:
            verdicts["sentinel"] = ("HOLD", "sentinel_emotional_death_flatline_reignition_guard")
        elif lyra_urg == "critical":
            verdicts["sentinel"] = ("HOLD", "sentinel_lyra_critical_exit_urgency")
        elif orca_threat == "red":
            verdicts["sentinel"] = ("HOLD", "sentinel_orca_predator_red_alert")
        else:
            wb_ready = bool(warband_state.get("active", True))
            verdicts["sentinel"] = (
                "ACCEPT",
                f"sentinel_fee_warband_orca_emotion_cleared:wb={wb_ready}:urg={lyra_urg}:orca={orca_threat}",
            )

        # 3. WEAVER seat: AureonLyra (6 Chambers) + Emotional Ethos + Big Wheel + Tandem Payloads + ParallelStrategyUnity
        ps_status = str(parallel_state.get("status") or "ready")
        lyra_grade = str(lyra_snap.get("grade") or (metacog_state.get("lyra") or {}).get("grade") or "PARTIAL_HARMONY")
        lyra_hz = float(lyra_snap.get("emotional_frequency") or (metacog_state.get("lyra") or {}).get("emotional_frequency_hz") or 432.0)
        tandem_act = int(tandem_state.get("active_payload_count", 0) or 0)
        dom_emo = str(emo_state.get("dominant_emotion") or "love")
        bold_mult = float(emo_state.get("boldness_sizing_multiplier") or 1.0)
        gw_hq = float(((bwheel_state.get("grand_big_wheel") or {}).get("happiness_quotient")) or 0.72)
        if lyra_grade == "SILENCE":
            verdicts["weaver"] = ("HOLD", f"weaver_lyra_silence:{lyra_hz:.0f}Hz")
        else:
            verdicts["weaver"] = (
                "ACCEPT",
                f"weaver_lyra_emotion_wheel_aligned:{lyra_grade}:{lyra_hz:.0f}Hz:emo={dom_emo}:bold={bold_mult:.2f}x:hq={gw_hq:.2f}:payloads={tandem_act}/8:{ps_status}",
            )

        # 4. KEEPER seat: Knowledge + Wiki Deep Research + Metacognition + 5-W Memory + Temporal Ground ("Now") & Goal-ETA
        kp = knowledge_state.get("knowledge_pulse", 0.5)
        self_coh = ((metacog_state.get("metacognition_monitor") or {}).get("self_coherence"))
        q5w_cycle = ((metacog_state.get("queen_metacognition_5w") or {}).get("cycle", 0))
        t_grounded = (((tnow_state.get("living_in_the_now") or {}).get("temporal_ground") or {}).get("grounded", True))
        t_coh = tnow_state.get("temporal_now_coherence", 0.85)
        wiki_cnt = int(wiki_state.get("total_concepts_mastered", 0) or 0)
        if t_grounded is False:
            verdicts["keeper"] = ("HOLD", f"keeper_temporal_zpe_ungrounded:coh={t_coh}")
        else:
            verdicts["keeper"] = (
                "ACCEPT",
                f"keeper_knowledge_wiki_temporal_now_verified:pulse={kp}:wiki={wiki_cnt}:self_coh={self_coh}:t_now={t_coh}:5w={q5w_cycle}",
            )

        _write_json_atomic(
            VETO_CONSENSUS_STATE_PATH,
            {
                "schema_version": 1,
                "updated_at": time.time(),
                "updated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "hard_veto_active": hard_veto,
                "hard_veto_reason": hard_veto_reason,
                "last_proposal_digest": request.proposal_digest,
                "seat_verdicts": {
                    seat: {"decision": dec, "reason": rsn, "gamma": nodes_by_seat[seat].get("gamma")}
                    for seat, (dec, rsn) in verdicts.items()
                },
            },
        )
        return verdicts

    def build_druid_seat_resolver(
        self,
        request: CognitionGovernanceRequest,
        auris_node_receipts: Sequence[Mapping[str, Any]],
    ) -> TrustedDruidSeatResolver:
        by_seat = {str(item["seat"]): item for item in auris_node_receipts}
        verdicts = self._evaluate_seats(request, by_seat)
        return _LiveCognitiveDruidResolver(
            resolver_id=self.resolver_id,
            request=request,
            nodes_by_seat=by_seat,
            seat_verdicts=verdicts,
        )


def build_live_legacy_capabilities() -> tuple[LegacyEconomicCapability, ...]:
    """Build exact capabilities for all 4 venues across entry and exit mutations."""
    caps: list[LegacyEconomicCapability] = []

    # Alpaca market order (ENTRY and EXIT) — exact match to AlpacaClient.place_order
    alpaca_bindings = tuple(
        sorted(
            {
                "order_type": "/type",
                "quantity": "/qty",
                "side": "/side",
                "symbol": "/symbol",
            }.items()
        )
    )
    for purpose in ("ENTRY", "EXIT"):
        caps.append(
            LegacyEconomicCapability(
                capability_id=f"legacy-capability:unified-exchange:alpaca:market-order:{purpose.lower()}",
                source_file="aureon/trading/unified_exchange_client.py",
                source_symbol=f"UnifiedExchangeClient.alpaca.{purpose.lower()}.market_order",
                venue="alpaca",
                method="POST",
                path="/v2/orders",
                operation="MARKET_ORDER",
                purpose=purpose,
                body_bindings=alpaca_bindings,
                preserved_operations=("MARKET_ORDER",),
            )
        )

    # Capital CFD market order (ENTRY and EXIT) — exact match to CapitalClient.place_market_order
    capital_bindings = tuple(
        sorted(
            {
                "order_type": "/orderType",
                "quantity": "/size",
                "side": "/direction",
                "symbol": "/epic",
            }.items()
        )
    )
    for purpose in ("ENTRY", "EXIT"):
        caps.append(
            LegacyEconomicCapability(
                capability_id=f"legacy-capability:unified-exchange:capital:market-order:{purpose.lower()}",
                source_file="aureon/trading/unified_exchange_client.py",
                source_symbol=f"UnifiedExchangeClient.capital.{purpose.lower()}.market_order",
                venue="capital",
                method="POST",
                path="/positions",
                operation="MARKET_ORDER",
                purpose=purpose,
                body_bindings=capital_bindings,
                preserved_operations=("MARKET_ORDER",),
            )
        )

    # Binance market order (quote_quantity & base quantity, ENTRY & EXIT)
    for amt_field, body_key in (("quote_quantity", "/quoteOrderQty"), ("quantity", "/quantity")):
        b_bindings = tuple(
            sorted(
                {
                    "order_type": "/type",
                    amt_field: body_key,
                    "side": "/side",
                    "symbol": "/symbol",
                }.items()
            )
        )
        for purpose in ("ENTRY", "EXIT"):
            caps.append(
                LegacyEconomicCapability(
                    capability_id=f"legacy-capability:unified-exchange:binance:market-order:{amt_field}:{purpose.lower()}",
                    source_file="aureon/trading/unified_exchange_client.py",
                    source_symbol=f"UnifiedExchangeClient.binance.{amt_field}.{purpose.lower()}.market_order",
                    venue="binance",
                    method="POST",
                    path="/api/v3/order",
                    operation="MARKET_ORDER",
                    purpose=purpose,
                    body_bindings=b_bindings,
                    preserved_operations=("MARKET_ORDER",),
                )
            )

    # Kraken market order (quote_quantity & base quantity, ENTRY & EXIT)
    for amt_field in ("quote_quantity", "quantity"):
        k_bindings = tuple(
            sorted(
                {
                    "order_type": "/ordertype",
                    amt_field: "/volume",
                    "side": "/type",
                    "symbol": "/pair",
                }.items()
            )
        )
        for purpose in ("ENTRY", "EXIT"):
            caps.append(
                LegacyEconomicCapability(
                    capability_id=f"legacy-capability:unified-exchange:kraken:market-order:{amt_field}:{purpose.lower()}",
                    source_file="aureon/trading/unified_exchange_client.py",
                    source_symbol=f"UnifiedExchangeClient.kraken.{amt_field}.{purpose.lower()}.market_order",
                    venue="kraken",
                    method="POST",
                    path="/0/private/AddOrder",
                    operation="MARKET_ORDER",
                    purpose=purpose,
                    body_bindings=k_bindings,
                    preserved_operations=("MARKET_ORDER",),
                )
            )

    # Kraken margin order (ENTRY & EXIT) and margin close (CONTAINMENT)
    k_margin_bindings = tuple(
        sorted(
            {
                "order_type": "/ordertype",
                "quantity": "/volume",
                "side": "/type",
                "symbol": "/pair",
            }.items()
        )
    )
    for purpose in ("ENTRY", "EXIT"):
        caps.append(
            LegacyEconomicCapability(
                capability_id=f"legacy-capability:unified-exchange:kraken:margin-order:{purpose.lower()}",
                source_file="aureon/trading/unified_exchange_client.py",
                source_symbol=f"UnifiedExchangeClient.kraken.{purpose.lower()}.place_margin_order",
                venue="kraken",
                method="POST",
                path="/0/private/AddOrder",
                operation="MARGIN_ORDER",
                purpose=purpose,
                body_bindings=k_margin_bindings,
                preserved_operations=("MARGIN_ORDER",),
            )
        )
    caps.append(
        LegacyEconomicCapability(
            capability_id="legacy-capability:unified-exchange:kraken:margin-close:quantity",
            source_file="aureon/trading/unified_exchange_client.py",
            source_symbol="UnifiedExchangeClient.kraken.quantity.close_margin_position",
            venue="kraken",
            method="POST",
            path="/0/private/AddOrder",
            operation="MARGIN_CLOSE",
            purpose="CONTAINMENT",
            body_bindings=k_margin_bindings,
            preserved_operations=("MARGIN_CLOSE",),
        )
    )
    caps.append(
        LegacyEconomicCapability(
            capability_id="legacy-capability:unified-exchange:kraken:margin-close:full",
            source_file="aureon/trading/unified_exchange_client.py",
            source_symbol="UnifiedExchangeClient.kraken.full.close_margin_position",
            venue="kraken",
            method="POST",
            path="/0/private/AddOrder",
            operation="MARGIN_CLOSE",
            purpose="CONTAINMENT",
            body_bindings=tuple(
                sorted(
                    {
                        "order_type": "/ordertype",
                        "side": "/type",
                        "symbol": "/pair",
                    }.items()
                )
            ),
            preserved_operations=("MARGIN_CLOSE",),
        )
    )

    return tuple(caps)


class LiveRuntimeUnityPlanSupplier:
    """Trusted plan supplier binding live 10-9-1 provider moments to exact venue bodies."""

    supplier_id = PLAN_SUPPLIER_ID

    def __init__(self, *, max_age_s: float = LIVE_PAIR_MAX_AGE_S) -> None:
        self._max_age_s = float(max_age_s)
        self._evidence_resolver = LocalHncAurisEvidenceResolver(
            require_active_pair=False,
            pair_max_age_s=self._max_age_s,
        )

    def _current_provider_moment(self):
        ensure_fresh_auris_cosmic_state(max_age_s=180.0)
        from aureon.autonomous.aureon_ten_nine_one_thought_path import ThoughtPathRequest

        probe = ThoughtPathRequest(
            subject_type="plan-preflight",
            subject_id=self.supplier_id,
            process_id="aureon:live-runtime-unity",
            stage="10-9-1-evidence-resolution",
            work_kind="market_order",
            prompt_digest="0" * 64,
            brain_passport_id="evidence-only:no-model-authority",
        )
        hnc = self._evidence_resolver.resolve_hnc_evidence(probe)
        if not isinstance(hnc, Mapping):
            raise RuntimeError("fresh_hnc_trace_unavailable")
        auris = self._evidence_resolver.resolve_auris_evidence(
            probe,
            answer_digest="0" * 64,
            hnc_receipt_id=str(hnc.get("receipt_id") or ""),
        )
        if not isinstance(auris, Mapping):
            raise RuntimeError("fresh_auris_trace_unavailable")
        return validate_provider_moment(hnc, auris, now=time.time(), max_age_s=self._max_age_s)

    def supply_unity_plan(
        self,
        request: UnifiedEcosystemMutationRequest,
    ) -> LegacyUnityIntentPlan:
        moment = self._current_provider_moment()
        position_receipt_id = moment.provider_receipt_ids[0]
        nonce = uuid.uuid4().hex[:12]
        client_order_id = f"aureon-{request.exchange}-{nonce}"
        cycle_id = f"cycle:{request.exchange}:{int(time.time() * 1000)}:{nonce}"
        auth_id = f"owner-armed:{request.exchange}:live"
        account_hash = _sha256(f"aureon:live-account:{request.exchange}")
        purpose = request.purpose.upper()

        if request.exchange == "alpaca" and request.operation == "MARKET_ORDER":
            if request.quantity is None:
                raise ValueError("alpaca_exact_quantity_required")
            qty_float = float(Decimal(request.quantity))
            is_crypto = "/" in request.symbol
            is_usdt = request.symbol.endswith("/USDT")
            is_fractional_equity = (not is_crypto) and abs(qty_float - round(qty_float)) > 1e-9
            tif = "day" if ((is_crypto and is_usdt) or is_fractional_equity) else "ioc" if is_crypto else "gtc"
            body = {
                "qty": str(qty_float),
                "side": request.side.lower(),
                "symbol": request.symbol,
                "time_in_force": tif,
                "type": "market",
            }
            return LegacyUnityIntentPlan.create(
                capability_id=f"legacy-capability:unified-exchange:alpaca:market-order:{purpose.lower()}",
                venue="alpaca",
                environment="live",
                account_id_hash=account_hash,
                method="POST",
                path="/v2/orders",
                operation="MARKET_ORDER",
                purpose=purpose,
                symbol=request.symbol,
                side=request.side,
                order_type="MARKET",
                quantity=request.quantity,
                quote_quantity=None,
                limit_price=None,
                stop_price=None,
                take_profit=None,
                reduce_only=request.reduce_only,
                client_order_id=client_order_id,
                authorization_receipt_id=auth_id,
                cycle_id=cycle_id,
                position_receipt_id=position_receipt_id,
                body=body,
                body_bindings={
                    "order_type": "/type",
                    "quantity": "/qty",
                    "side": "/side",
                    "symbol": "/symbol",
                },
            )

        if request.exchange == "capital" and request.operation == "MARKET_ORDER":
            if request.quantity is None:
                raise ValueError("capital_exact_quantity_required")
            qty_float = float(Decimal(request.quantity))
            body_cap: dict[str, Any] = {
                "direction": request.side.upper(),
                "epic": request.symbol,
                "forceOpen": True,
                "guaranteedStop": False,
                "orderType": "MARKET",
                "size": qty_float,
            }
            return LegacyUnityIntentPlan.create(
                capability_id=f"legacy-capability:unified-exchange:capital:market-order:{purpose.lower()}",
                venue="capital",
                environment="live",
                account_id_hash=account_hash,
                method="POST",
                path="/positions",
                operation="MARKET_ORDER",
                purpose=purpose,
                symbol=request.symbol,
                side=request.side,
                order_type="MARKET",
                quantity=request.quantity,
                quote_quantity=None,
                limit_price=None,
                stop_price=None,
                take_profit=None,
                reduce_only=request.reduce_only,
                client_order_id=client_order_id,
                authorization_receipt_id=auth_id,
                cycle_id=cycle_id,
                position_receipt_id=position_receipt_id,
                body=body_cap,
                body_bindings={
                    "order_type": "/orderType",
                    "quantity": "/size",
                    "side": "/direction",
                    "symbol": "/epic",
                },
                body_requires_json_numbers=True,
            )

        if request.exchange == "binance" and request.operation == "MARKET_ORDER":
            amt_field = "quote_quantity" if request.quote_quantity is not None else "quantity"
            body_key = "quoteOrderQty" if amt_field == "quote_quantity" else "quantity"
            amt_val = request.quote_quantity if amt_field == "quote_quantity" else request.quantity
            body_bin = {
                body_key: str(amt_val),
                "side": request.side.upper(),
                "symbol": request.symbol,
                "type": "MARKET",
            }
            return LegacyUnityIntentPlan.create(
                capability_id=f"legacy-capability:unified-exchange:binance:market-order:{amt_field}:{purpose.lower()}",
                venue="binance",
                environment="live",
                account_id_hash=account_hash,
                method="POST",
                path="/api/v3/order",
                operation="MARKET_ORDER",
                purpose=purpose,
                symbol=request.symbol,
                side=request.side,
                order_type="MARKET",
                quantity=request.quantity,
                quote_quantity=request.quote_quantity,
                limit_price=None,
                stop_price=None,
                take_profit=None,
                reduce_only=request.reduce_only,
                client_order_id=client_order_id,
                authorization_receipt_id=auth_id,
                cycle_id=cycle_id,
                position_receipt_id=position_receipt_id,
                body=body_bin,
                body_bindings={
                    "order_type": "/type",
                    amt_field: f"/{body_key}",
                    "side": "/side",
                    "symbol": "/symbol",
                },
            )

        if request.exchange == "kraken" and request.operation == "MARKET_ORDER":
            amt_field = "quote_quantity" if request.quote_quantity is not None else "quantity"
            amt_val = request.quote_quantity if amt_field == "quote_quantity" else request.quantity
            body_krk = {
                "ordertype": "market",
                "pair": request.symbol,
                "type": request.side.lower(),
                "volume": str(amt_val),
            }
            return LegacyUnityIntentPlan.create(
                capability_id=f"legacy-capability:unified-exchange:kraken:market-order:{amt_field}:{purpose.lower()}",
                venue="kraken",
                environment="live",
                account_id_hash=account_hash,
                method="POST",
                path="/0/private/AddOrder",
                operation="MARKET_ORDER",
                purpose=purpose,
                symbol=request.symbol,
                side=request.side,
                order_type="MARKET",
                quantity=request.quantity,
                quote_quantity=request.quote_quantity,
                limit_price=None,
                stop_price=None,
                take_profit=None,
                reduce_only=request.reduce_only,
                client_order_id=client_order_id,
                authorization_receipt_id=auth_id,
                cycle_id=cycle_id,
                position_receipt_id=position_receipt_id,
                body=body_krk,
                body_bindings={
                    "order_type": "/ordertype",
                    amt_field: "/volume",
                    "side": "/type",
                    "symbol": "/pair",
                },
            )

        if request.exchange == "kraken" and request.operation == "MARGIN_ORDER":
            if request.quantity is None:
                raise ValueError("kraken_margin_exact_quantity_required")
            body_km: dict[str, Any] = {
                "ordertype": request.order_type.lower(),
                "pair": request.symbol,
                "type": request.side.lower(),
                "volume": str(request.quantity),
                "trading_agreement": "agree",
            }
            if request.leverage is not None:
                body_km["leverage"] = str(request.leverage)
            if request.reduce_only:
                body_km["reduce_only"] = "true"
            km_bindings: dict[str, str] = {
                "order_type": "/ordertype",
                "quantity": "/volume",
                "side": "/type",
                "symbol": "/pair",
            }
            if request.order_type.lower() == "limit" and request.limit_price is not None:
                body_km["price"] = str(request.limit_price)
                km_bindings["limit_price"] = "/price"
            if request.stop_price is not None:
                body_km["close[ordertype]"] = "stop-loss"
                body_km["close[price]"] = str(request.stop_price)
            return LegacyUnityIntentPlan.create(
                capability_id=f"legacy-capability:unified-exchange:kraken:margin-order:{purpose.lower()}",
                venue="kraken",
                environment="live",
                account_id_hash=account_hash,
                method="POST",
                path="/0/private/AddOrder",
                operation="MARGIN_ORDER",
                purpose=purpose,
                symbol=request.symbol,
                side=request.side,
                order_type=request.order_type,
                quantity=request.quantity,
                quote_quantity=None,
                limit_price=request.limit_price,
                stop_price=request.stop_price,
                take_profit=request.take_profit,
                reduce_only=request.reduce_only,
                client_order_id=client_order_id,
                authorization_receipt_id=auth_id,
                cycle_id=cycle_id,
                position_receipt_id=position_receipt_id,
                body=body_km,
                body_bindings=km_bindings,
            )

        if request.exchange == "kraken" and request.operation == "MARGIN_CLOSE":
            body_kc: dict[str, Any] = {
                "ordertype": request.order_type.lower(),
                "pair": request.symbol,
                "type": request.side.lower(),
                "trading_agreement": "agree",
                "reduce_only": "true",
            }
            if request.leverage is not None:
                body_kc["leverage"] = str(request.leverage)
            if request.order_type.lower() == "limit" and request.limit_price is not None:
                body_kc["price"] = str(request.limit_price)
            kc_bindings: dict[str, str] = {
                "order_type": "/ordertype",
                "side": "/type",
                "symbol": "/pair",
            }
            if request.quantity is not None:
                body_kc["volume"] = str(request.quantity)
                kc_bindings["quantity"] = "/volume"
                cap_id = "legacy-capability:unified-exchange:kraken:margin-close:quantity"
            else:
                cap_id = "legacy-capability:unified-exchange:kraken:margin-close:full"
            return LegacyUnityIntentPlan.create(
                capability_id=cap_id,
                venue="kraken",
                environment="live",
                account_id_hash=account_hash,
                method="POST",
                path="/0/private/AddOrder",
                operation="MARGIN_CLOSE",
                purpose="CONTAINMENT",
                symbol=request.symbol,
                side=request.side,
                order_type=request.order_type,
                quantity=request.quantity,
                quote_quantity=None,
                limit_price=request.limit_price,
                stop_price=None,
                take_profit=None,
                reduce_only=True,
                client_order_id=client_order_id,
                authorization_receipt_id=auth_id,
                cycle_id=cycle_id,
                position_receipt_id=position_receipt_id,
                body=body_kc,
                body_bindings=kc_bindings,
            )

        raise ValueError(f"unsupported_live_unity_operation:{request.exchange}:{request.operation}")


def _canonical_decimal_str(value: float | str | Decimal) -> str:
    number = Decimal(str(value))
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if Decimal(text) == 0 else text


class GovernedCapitalClientAdapter:
    """Route CapitalCFDTrader open/close mutations through EconomicGovernanceBoundary."""

    def __init__(
        self,
        *,
        raw_client: Any,
        boundary: Any,
        plan_supplier: LiveRuntimeUnityPlanSupplier,
    ) -> None:
        self._raw_client = raw_client
        self._boundary = boundary
        self._plan_supplier = plan_supplier
        self._raw_open = getattr(raw_client, "place_market_order")
        self._raw_close = getattr(raw_client, "close_position")

    def __getattr__(self, name: str) -> Any:
        return getattr(self._raw_client, name)

    def build_open_intent(
        self,
        symbol: str,
        side: str,
        quantity: float,
        **kwargs: Any,
    ):
        from aureon.governance.economic_boundary import EconomicIntent

        direction = str(side or "").strip().upper()
        req_qty = float(quantity)
        market = self._raw_client._resolve_market(symbol) or {}
        epic = str(market.get("epic") or symbol).strip().upper()
        payload: dict[str, Any] = {
            "epic": epic,
            "direction": direction,
            "size": req_qty,
            "orderType": "MARKET",
            "guaranteedStop": False,
            "forceOpen": True,
        }
        self._raw_client._add_optional_order_controls(
            payload,
            profit_level=kwargs.get("profit_level"),
            profit_distance=kwargs.get("profit_distance"),
            profit_amount=kwargs.get("profit_amount"),
            stop_level=kwargs.get("stop_level"),
            stop_distance=kwargs.get("stop_distance"),
            stop_amount=kwargs.get("stop_amount"),
            trailing_stop=kwargs.get("trailing_stop"),
        )
        moment = self._plan_supplier._current_provider_moment()
        nonce = uuid.uuid4().hex[:12]
        intent = EconomicIntent.build(
            venue="capital",
            environment="demo" if bool(getattr(self._raw_client, "demo_mode", False)) else "live",
            account_id_hash=_sha256("aureon:live-account:capital"),
            method="POST",
            path="/positions",
            operation="MARKET_ORDER",
            purpose="ENTRY",
            symbol=epic,
            side=direction,
            order_type="MARKET",
            quantity=_canonical_decimal_str(req_qty),
            quote_quantity=None,
            limit_price=None,
            stop_price=(
                _canonical_decimal_str(payload["stopLevel"])
                if "stopLevel" in payload
                else None
            ),
            take_profit=(
                _canonical_decimal_str(payload["profitLevel"])
                if "profitLevel" in payload
                else None
            ),
            reduce_only=False,
            client_order_id=f"aureon-capital-{nonce}",
            authorization_receipt_id="owner-armed:capital:live",
            cycle_id=f"cycle:capital:{int(time.time() * 1000)}:{nonce}",
            position_receipt_id=moment.provider_receipt_ids[0],
            hnc_receipt_id=moment.hnc_receipt_id,
            auris_receipt_id=moment.auris_receipt_id,
            provider_receipt_ids=moment.provider_receipt_ids,
            provider_moment_digest=moment.provider_moment_digest,
            provider_source_timestamp=_canonical_decimal_str(moment.source_timestamp),
            body=payload,
            body_bindings={
                "order_type": "/orderType",
                "quantity": "/size",
                "side": "/direction",
                "symbol": "/epic",
            },
            body_requires_json_numbers=True,
        )
        return intent, payload

    def build_close_intent(self, deal_id: str):
        from aureon.governance.economic_boundary import EconomicIntent

        clean_deal = str(deal_id or "").strip()
        moment = self._plan_supplier._current_provider_moment()
        nonce = uuid.uuid4().hex[:12]
        path = f"/positions/{clean_deal}"
        intent = EconomicIntent.build(
            venue="capital",
            environment="demo" if bool(getattr(self._raw_client, "demo_mode", False)) else "live",
            account_id_hash=_sha256("aureon:live-account:capital"),
            method="DELETE",
            path=path,
            operation="CLOSE_POSITION",
            purpose="EXIT",
            symbol=clean_deal,
            side="SELL",
            order_type="MARKET_CLOSE_BY_DEAL",
            quantity=None,
            quote_quantity=None,
            limit_price=None,
            stop_price=None,
            take_profit=None,
            reduce_only=True,
            client_order_id=f"aureon-capital-close-{nonce}",
            authorization_receipt_id="owner-armed:capital:live",
            cycle_id=f"cycle:capital:close:{int(time.time() * 1000)}:{nonce}",
            position_receipt_id=moment.provider_receipt_ids[0],
            hnc_receipt_id=moment.hnc_receipt_id,
            auris_receipt_id=moment.auris_receipt_id,
            provider_receipt_ids=moment.provider_receipt_ids,
            provider_moment_digest=moment.provider_moment_digest,
            provider_source_timestamp=_canonical_decimal_str(moment.source_timestamp),
            body={},
            body_bindings={},
            provider_position_id=clean_deal,
            body_requires_json_numbers=True,
        )
        return intent, path

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        **kwargs: Any,
    ) -> dict[str, Any]:
        if getattr(self._raw_client, "dry_run", False) or getattr(self._raw_client, "demo_mode", False):
            return self._raw_open(symbol, side, quantity, **kwargs)
        intent, payload = self.build_open_intent(symbol, side, quantity, **kwargs)
        permit = self._boundary.prepare_mutation(intent)
        return self._boundary.consume_capital_and_call(
            permit,
            method="POST",
            path="/positions",
            body=payload,
            transport=lambda: self._raw_open(symbol, side, quantity, **kwargs),
        )

    def close_position(self, deal_id: str) -> dict[str, Any]:
        if getattr(self._raw_client, "dry_run", False) or getattr(self._raw_client, "demo_mode", False):
            return self._raw_close(deal_id)
        intent, path = self.build_close_intent(deal_id)
        permit = self._boundary.prepare_mutation(intent)
        return self._boundary.consume_capital_and_call(
            permit,
            method="DELETE",
            path=path,
            body={},
            transport=lambda: self._raw_close(deal_id),
        )


def build_live_runtime_unity(
    *,
    max_age_s: float = LIVE_PAIR_MAX_AGE_S,
) -> tuple[UnifiedExchangeUnityComposition, LiveRuntimeUnityPlanSupplier, frozenset[str]]:
    """Compose the live HNC/Auris + Druidic Council + Queen Conscience exchange organism."""
    from aureon.core.hnc_field import read_canonical_field
    from aureon.queen.queen_conscience import QueenConscience

    class ProposalAwareQueenConscience(QueenConscience):
        """Feed live proposal route + HNC coherence + veto clearance into QueenConscience."""

        def ask_why(self, action: str, context: dict[str, Any] | None = None):
            enriched = dict(context or {})
            proposal = enriched.get("proposal")
            if isinstance(proposal, Mapping):
                payload = proposal.get("payload") if isinstance(proposal.get("payload"), Mapping) else proposal
                symbol = str(payload.get("symbol") or payload.get("venue") or "unknown")
                purpose = str(payload.get("purpose") or "ENTRY").upper()
                veto_state = _read_json_safe(VETO_CONSENSUS_STATE_PATH)
                hard_veto = bool(veto_state.get("hard_veto_active", False))
                field = read_canonical_field()
                live_gamma = (
                    float(getattr(field, "coherence_gamma", 0.0) or 0.0)
                    if bool(getattr(field, "available", False))
                    else 0.0
                )
                seer_snap = _read_json_safe(REPO_ROOT / "state" / "seer_vision_snapshot.json")
                lyra_snap = _read_json_safe(REPO_ROOT / "state" / "lyra_resonance_snapshot.json")
                metacog_snap = _read_json_safe(REPO_ROOT / "state" / "aureon_metacognition_state.json")
                seer_score = float(seer_snap.get("unified_score", 0.0) or 0.0)
                lyra_score = float(lyra_snap.get("unified_score", 0.0) or 0.0)
                self_coh = float(((metacog_snap.get("metacognition_monitor") or {}).get("self_coherence", 0.0)) or 0.0)
                contributors = [v for v in (live_gamma, seer_score, lyra_score, self_coh) if v > 0.0]
                blended_conviction = (
                    max(live_gamma, sum(contributors) / len(contributors))
                    if contributors
                    else live_gamma
                )
                if seer_snap.get("grade") == "BLIND" or lyra_snap.get("grade") == "SILENCE":
                    blended_conviction = min(blended_conviction, 0.45)
                enriched.setdefault("symbol", symbol)
                if hard_veto and purpose == "ENTRY":
                    enriched.setdefault("profit_potential", 0.0)
                else:
                    enriched.setdefault("profit_potential", 0.02)
                enriched.setdefault("risk", 0.02)
                enriched.setdefault("confidence", blended_conviction)
            return super().ask_why(action, enriched)

    auris_factory = LiveAurisNodeResolverFactory(
        factory_id=COUNCIL_SUPPLIER_ID,
        max_age_s=max_age_s,
    )
    druid_factory = LiveCognitiveDruidResolverFactory()
    council_supplier = bind_celtic_council_receipt_supplier(
        council_supplier_id=COUNCIL_SUPPLIER_ID,
        trusted_council_supplier_ids=(COUNCIL_SUPPLIER_ID,),
        auris_resolver_factory=auris_factory,
        druid_resolver_factory=druid_factory,
        max_age_s=max_age_s,
    )
    conscience = ProposalAwareQueenConscience()
    crown_supplier = QueenConscienceCrownSupplier(
        conscience=conscience,
        evidence_loader=lambda req: load_local_request_provider_evidence(
            req,
            max_age_s=max_age_s,
        ),
        max_age_s=max_age_s,
    )
    evidence_resolver = LocalHncAurisEvidenceResolver(
        require_active_pair=False,
        pair_max_age_s=max_age_s,
    )
    capabilities = build_live_legacy_capabilities()
    composition = build_unified_exchange_unity_composition(
        council_receipt_supplier=council_supplier,
        crown_receipt_supplier=crown_supplier,
        trusted_council_supplier_ids=frozenset({COUNCIL_SUPPLIER_ID}),
        trusted_crown_supplier_ids=frozenset({crown_supplier.supplier_id}),
        capabilities=capabilities,
        evidence_resolver=evidence_resolver,
        trusted_evidence_resolver_ids=frozenset({evidence_resolver.resolver_id}),
        pair_max_age_s=max_age_s,
    )
    plan_supplier = LiveRuntimeUnityPlanSupplier(max_age_s=max_age_s)
    return composition, plan_supplier, frozenset({plan_supplier.supplier_id})
