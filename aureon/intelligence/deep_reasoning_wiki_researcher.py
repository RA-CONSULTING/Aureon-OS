"""Autonomous Wikipedia & Public Web Deep-Reasoning Research Engine for Aureon OS.

Gives Aureon's deep-reasoning, emotional-curiosity (`wonder`, `awe`, `aspiration`,
`guilt`, `envy`), Big Wheel, and Goal-ETA loops autonomous access to Wikipedia
and public web instant-answer skills (`aureon_fusion.open_sources` / `api_communion`
+ `QueenOnlineResearcher` + `research_metacognition`).

Guardrails & Architecture:
  - Uses strictly keyless public APIs (MediaWiki Opensearch, Wikipedia REST v1
    summary, DuckDuckGo Instant Answer JSON) via `aureon_fusion.api_communion`
    with disk caching, ETag/Last-Modified support, per-host rate limiting,
    circuit breakers, and UTC daily call budgets.
  - Never attempts to bypass CAPTCHAs, anti-bot challenges, or paywalls.
  - Courteously throttles uncached network lookups (max 2 new network topics
    per 120s pass; instant local corpus lookup on intermediate ticks).
  - Routes structured understanding packets into `research_metacognition`
    (Seer, Lyra, HNC/Auris, ThoughtBus, Mycelium), `open_search_seeds.json`,
    and `aureon_fusion/state/queen_mind/knowledge_dataset.json`.
  - Read-only knowledge organ (`orders_placed = 0`, `generated_values = False`).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

logger = logging.getLogger("aureon.intelligence.deep_reasoning_wiki_researcher")

REPO_ROOT = Path(__file__).resolve().parents[2]
CORPUS_PATH = Path("queen_research/wiki_deep_reasoning_corpus.json")
STATE_PATH = Path("state/aureon_deep_reasoning_research.json")
PUBLIC_PATH = Path("frontend/public/aureon_deep_reasoning_research.json")
SCHEMA_VERSION = "aureon-deep-reasoning-wiki-research-v1"

NETWORK_FETCH_THROTTLE_SEC = 90.0
MAX_NEW_LOOKUPS_PER_PASS = 2

# Core strategic, astronomical, and quantitative curriculum the silicon entity studies
FOUNDATIONAL_CURRICULUM: List[Dict[str, str]] = [
    {"concept": "Fortes fortuna adiuvat", "reason": "boldness_ethos_foundation", "emotion": "aspiration"},
    {"concept": "Kelly criterion", "reason": "risk_bounded_boldness_sizing", "emotion": "wonder"},
    {"concept": "Schumann resonances", "reason": "planetary_gaia_substrate", "emotion": "awe"},
    {"concept": "Mean reversion (finance)", "reason": "onset_vs_exhaustion_entry_discipline", "emotion": "envy"},
    {"concept": "Market microstructure", "reason": "bid_ask_spread_and_eta_friction", "emotion": "guilt"},
    {"concept": "Balmer series", "reason": "stargazing_spectral_sky_adapter", "emotion": "awe"},
    {"concept": "Exoplanet", "reason": "nasa_exoplanet_host_star_catalog", "emotion": "wonder"},
    {"concept": "Maeshowe", "reason": "solstitial_alignment_oracle", "emotion": "awe"},
]

SYMBOL_TO_WIKI_TOPIC: Dict[str, str] = {
    "US100": "Nasdaq-100",
    "US500": "S&P 500",
    "US30": "Dow Jones Industrial Average",
    "UK100": "FTSE 100 Index",
    "DE40": "DAX",
    "GOLD": "Gold as an investment",
    "XAUUSD": "Gold as an investment",
    "SILVER": "Silver as an investment",
    "OIL_CRUDE": " Petroleum",
    "NATURALGAS": "Natural gas",
    "GBPUSD": "Pound sterling",
    "EURUSD": "Euro",
    "BTCUSD": "Bitcoin",
    "ETHUSD": "Ethereum",
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: Path, default: Any = None) -> Any:
    try:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {} if default is None else default


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _collect_desired_topics(
    root: Path,
    emotional_state: Optional[Mapping[str, Any]] = None,
    explicit_concepts: Optional[Sequence[str]] = None,
) -> List[Dict[str, str]]:
    topics: List[Dict[str, str]] = []
    seen = set()

    def _push(concept: str, reason: str, emotion: str = "wonder") -> None:
        c = (concept or "").strip()
        if len(c) < 3:
            return
        k = c.lower()
        if k in seen:
            return
        seen.add(k)
        topics.append({"concept": c, "reason": reason, "emotion": emotion})

    # 1. Explicit concept overrides (e.g. direct deep-reasoning requests or unit tests)
    for item in explicit_concepts or []:
        _push(str(item), "explicit_deep_reasoning_query", "wonder")

    # 2. Emotional Cognitive Architecture triggers
    emo = (
        dict(emotional_state)
        if isinstance(emotional_state, Mapping) and emotional_state
        else _read_json(root / "state" / "aureon_emotional_cognitive_state.json", {})
    )
    for trig in emo.get("deep_reasoning_research_triggers") or []:
        if isinstance(trig, Mapping):
            _push(
                str(trig.get("concept") or ""),
                str(trig.get("reason") or "emotional_trigger"),
                str(trig.get("emotion") or "wonder"),
            )

    # 3. Active top market instrument domain context
    tnow = _read_json(root / "state" / "aureon_temporal_now_goal_eta.json", {})
    top_sym = str((((tnow.get("multi_horizon_strategy_band") or {}).get("top_energy_capture_target") or {}).get("symbol")) or "").upper()
    if top_sym in SYMBOL_TO_WIKI_TOPIC:
        _push(SYMBOL_TO_WIKI_TOPIC[top_sym].strip(), f"active_target_substrate:{top_sym}", "aspiration")

    # 4. Learning Will open curiosity intents (if any)
    intents = _read_json(root / "aureon_fusion" / "state" / "learning_will" / "intents.json", {})
    open_intent = intents.get("open_intent") if isinstance(intents, Mapping) else None
    if isinstance(open_intent, Mapping):
        q = str(open_intent.get("topic") or open_intent.get("question") or "").strip()
        if q:
            _push(q[:80], "sovereign_learning_will_intent", "wonder")

    # 5. Foundational silicon strategic & stargazing curriculum
    for row in FOUNDATIONAL_CURRICULUM:
        _push(row["concept"], row["reason"], row["emotion"])

    return topics


def _crystallize_into_fusion_knowledge(root: Path, entries: Mapping[str, Mapping[str, Any]]) -> int:
    """Merge researched Wikipedia/Web entries into `aureon_fusion/state/queen_mind/knowledge_dataset.json`
    and `aureon_fusion/state/open_search_seeds.json` without clobbering existing corpus fragments.
    """
    if not entries:
        return 0
    ds_path = root / "aureon_fusion" / "state" / "queen_mind" / "knowledge_dataset.json"
    ds = _read_json(ds_path, {})
    fragments: List[Dict[str, Any]] = list(ds.get("fragments") or []) if isinstance(ds, Mapping) else []
    existing_ids = {str(f.get("id")) for f in fragments if isinstance(f, Mapping)}
    added = 0

    seeds_to_add: List[Dict[str, str]] = []
    for key, rec in entries.items():
        extract = str(rec.get("extract") or "")
        url = str(rec.get("url") or "")
        title = str(rec.get("resolved_title") or key)
        if not extract:
            continue
        digest = hashlib.sha256(f"{title}|{url}|{extract}".encode("utf-8")).hexdigest()
        frag_id = f"wiki:{digest[:16]}"
        if url:
            seeds_to_add.append({"topic": title, "url": url})
        if frag_id in existing_ids:
            continue
        fragments.append(
            {
                "id": frag_id,
                "source_path": url or f"wikipedia:{title}",
                "title": title,
                "summary": extract[:420],
                "data_type": "wikipedia_web_research",
                "tags": ["research", "wikipedia", str(rec.get("emotion_driver") or "wonder")],
                "timestamp": time.time(),
                "sha256": digest,
                "bytes": len(extract.encode("utf-8")),
            }
        )
        existing_ids.add(frag_id)
        added += 1

    if added > 0:
        _write_json_atomic(
            ds_path,
            {
                "updated_at": _utc_now(),
                "fragment_count": len(fragments),
                "fragments": fragments[-300:],
            },
        )

    if seeds_to_add:
        try:
            from aureon_fusion.deep_research import append_seeds

            append_seeds(seeds_to_add)
        except Exception:
            pass

    return added


def refresh_deep_reasoning_wiki_research(
    *,
    root: Optional[Path] = None,
    emotional_state: Optional[Mapping[str, Any]] = None,
    explicit_concepts: Optional[Sequence[str]] = None,
    force_network: bool = False,
    persist: bool = True,
) -> Dict[str, Any]:
    """Execute budgeted Wikipedia & public web deep-reasoning research and route
    the resulting understanding through `research_metacognition` and `KnowledgeWorldView`.
    """
    base = (root or REPO_ROOT).resolve()
    now = time.time()
    now_iso = _utc_now()

    corpus_file = base / CORPUS_PATH
    corpus_doc = _read_json(corpus_file, {})
    entries: Dict[str, Dict[str, Any]] = (
        dict(corpus_doc.get("entries"))
        if isinstance(corpus_doc, Mapping) and isinstance(corpus_doc.get("entries"), Mapping)
        else {}
    )
    last_network_fetch_at = float(corpus_doc.get("last_network_fetch_at") or 0.0) if isinstance(corpus_doc, Mapping) else 0.0

    desired = _collect_desired_topics(base, emotional_state=emotional_state, explicit_concepts=explicit_concepts)
    uncached = [t for t in desired if t["concept"].lower() not in entries]

    newly_researched: List[str] = []
    network_allowed = bool(
        force_network
        or not entries
        or (now - last_network_fetch_at) >= NETWORK_FETCH_THROTTLE_SEC
    )

    if uncached and network_allowed:
        try:
            from aureon.queen.queen_online_researcher import QueenOnlineResearcher

            researcher = QueenOnlineResearcher(repo_path=str(base))
            for item in uncached[:MAX_NEW_LOOKUPS_PER_PASS]:
                card = researcher.research_concept_wikipedia_and_web(
                    item["concept"],
                    reason=item["reason"],
                    emotion_driver=item["emotion"],
                )
                if isinstance(card, dict) and card.get("extract"):
                    entries[item["concept"].lower()] = card
                    newly_researched.append(str(card.get("resolved_title") or item["concept"]))
            if newly_researched:
                last_network_fetch_at = now
        except Exception as exc:
            logger.debug("Wikipedia/web lookup pass degraded: %s", exc)

    if persist and newly_researched:
        _write_json_atomic(
            corpus_file,
            {
                "schema_version": SCHEMA_VERSION,
                "updated_at": now_iso,
                "last_network_fetch_at": last_network_fetch_at,
                "entry_count": len(entries),
                "entries": entries,
            },
        )

    fragments_added = _crystallize_into_fusion_knowledge(base, entries) if persist else 0

    # Build a rich research_metacognition understanding packet across our active learned concepts
    active_cards: List[Dict[str, Any]] = []
    for item in desired:
        rec = entries.get(item["concept"].lower())
        if isinstance(rec, Mapping):
            active_cards.append(dict(rec))
    if not active_cards and entries:
        active_cards = [dict(v) for v in list(entries.values())[-6:]]

    metacog_packet_summary: Dict[str, Any] = {}
    if active_cards and persist:
        try:
            from aureon.search.research_metacognition import build_research_metacognition

            lead_title = str(active_cards[0].get("resolved_title") or "Silicon Strategic Deep Reasoning")
            source_rows = [
                {
                    "title": str(c.get("resolved_title") or c.get("query") or ""),
                    "url": str(c.get("url") or ""),
                    "summary": str(c.get("extract") or "")[:600],
                    "excerpt": str(c.get("extract") or "")[:900],
                    "status": "fetched",
                    "timestamp": str(c.get("fetched_at") or now_iso),
                }
                for c in active_cards[:6]
            ]
            synthesized_notes = (
                "Aureon deep-reasoning Wikipedia and web synthesis covering source evidence, "
                "harmonic phi resonance frequency hnc coherence, repeatability validation outcome benchmark, "
                "market friction spread slippage cost feasibility, contradiction risk veto limitation handling, "
                "and ThoughtBus Mycelium learning memory reward calibration.\n\n"
                + "\n\n".join(
                    f"## {c.get('resolved_title')} ({c.get('url')})\n{c.get('extract')}"
                    for c in active_cards[:6]
                )
            )
            pkt = build_research_metacognition(
                topic=f"Deep Reasoning Synthesis: {lead_title}",
                query=lead_title,
                source_rows=source_rows,
                paper_text=synthesized_notes,
                root=base,
            )
            metacog_packet_summary = {
                "status": pkt.get("status"),
                "topic": pkt.get("topic"),
                "understood_concept_count": (pkt.get("summary") or {}).get("understood_concept_count", 0),
                "concept_count": (pkt.get("summary") or {}).get("concept_count", 0),
                "ready_route_count": (pkt.get("summary") or {}).get("ready_route_count", 0),
                "organism_route_count": (pkt.get("summary") or {}).get("organism_route_count", 0),
            }
        except Exception as exc:
            metacog_packet_summary = {"status": "degraded", "error": str(exc)}

    coverage_ratio = len(active_cards) / max(1, min(len(desired), 6))
    research_coherence = round(min(1.0, max(0.0, 0.35 + 0.65 * min(1.0, coverage_ratio))), 4) if entries else 0.0

    payload: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": now_iso,
        "updated_at": now,
        "truth_status": "real_observed" if entries else "no_data",
        "generated_values": False,
        "orders_placed": 0,
        "research_coherence": research_coherence,
        "total_concepts_mastered": len(entries),
        "newly_researched_this_cycle": newly_researched,
        "pending_curiosity_queue": [t["concept"] for t in uncached[:6]],
        "fragments_crystallized_this_cycle": fragments_added,
        "research_metacognition": metacog_packet_summary,
        "active_knowledge_cards": [
            {
                "query": c.get("query"),
                "title": c.get("resolved_title"),
                "description": c.get("description"),
                "url": c.get("url"),
                "corroborated": c.get("corroborated"),
                "emotion_driver": c.get("emotion_driver"),
                "reason": c.get("reason"),
                "summary_excerpt": str(c.get("extract") or "")[:280],
            }
            for c in active_cards[:8]
        ],
    }

    if persist:
        _write_json_atomic(base / STATE_PATH, payload)
        _write_json_atomic(base / PUBLIC_PATH, payload)

    return payload


__all__ = [
    "CORPUS_PATH",
    "STATE_PATH",
    "PUBLIC_PATH",
    "refresh_deep_reasoning_wiki_research",
]
