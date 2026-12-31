"""Live Geometric Knowledge Streamer: Layer 01 Open-Web -> Ogham32 Origami Fold -> Singleton ChirpBus -> 64-Bit Godel-Prime Physarum Mycelia.

Implements Phases 1 and 2 of the Aureon-OS & HNC v2.1 Live-Streaming Blueprint:
  1. Accepts ONLY verified Layer 01 (Source-linked) records carrying pinned URL,
     `observedAt`, `retrievedAt` UTC, `stale=False`, and `orders=0` (observation-only).
  2. Folds incoming UTF-8 text on-the-fly with `OghamWavepacketCodec` (zero disk staging)
     and packs 12 5-bit symbols per `uint64` SWAR word.
  3. Modulates a 36-channel prime-slot Discrete Fresnel OCDM carrier frame (`1,024` bytes)
     and emits onto the singleton `aureon.core.aureon_chirp_bus` module directly
     (NEVER `from aureon.core.aureon_chirp_bus import *`).
  4. Anchors extracted entities into a charted 3,512-anchor 64-bit Godel-Prime Simplicial
     Index (`G(sigma) = prod p_local(v_m) < 2^64`) with branchless divisibility, GCD, and LCM
     queries plus adaptive Physarum conductance reinforcement and decay (no gradient retraining).
  5. Publishes normalized events onto `aureon.core.aureon_thought_bus` and supports
     deterministic snapshot export/import for Phase 4 Aureon Plumber Russian-Doll sealing.

Zero synthetic fallbacks (`validate_real_data_contract.py` compliant).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np

import aureon.core.aureon_chirp_bus as _chirp_bus_mod
from aureon.core.chirp_bus_ocdm import CHECKPOINT_FRAME_BYTES, OCDMFresnelModem
from aureon.core.gpnc_prime_compression import GodelPrimeSimplicialIndex
from aureon.decoders.ogham_wavepacket import OghamWavepacketCodec

try:
    from aureon.core.aureon_thought_bus import Thought, get_thought_bus

    _HAS_THOUGHT_BUS = True
except Exception:  # pragma: no cover - optional runtime hook
    Thought = None  # type: ignore[assignment]
    get_thought_bus = None  # type: ignore[assignment]
    _HAS_THOUGHT_BUS = False

OBSERVATION_ENV_LOCKS: dict[str, str] = {
    "AUREON_LIVE_TRADING": "0",
    "AUREON_DISABLE_REAL_ORDERS": "1",
    "AUREON_SHARED_SUBSTRATE_ONLY": "1",
}

_STOPWORDS = frozenset(
    {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
        "have", "has", "had", "not", "but", "can", "will", "about", "into", "over",
        "after", "before", "under", "between", "through", "during", "without", "within",
        "their", "there", "these", "those", "which", "while", "where", "when", "what",
        "who", "whom", "whose", "why", "how", "all", "any", "both", "each", "more",
        "most", "other", "some", "such", "only", "own", "same", "than", "too", "very",
        "just", "also", "been", "being", "does", "did", "doing", "our", "out", "your",
        "its", "may", "might", "must", "shall", "should", "would", "could", "like",
        "http", "https", "www", "com", "org", "net", "html", "page", "site", "view",
        # Generic glue words excluded from 64-bit Godel-Prime concept anchors
        "event", "events", "history", "system", "systems", "state", "states", "world",
        "live", "feed", "feeds", "present", "different", "day", "days", "time", "year",
        "years", "first", "major", "based", "using", "make", "makes", "made", "found",
        "known", "used", "called", "produce", "produced", "cause", "caused", "locate",
        "located", "animal", "animals", "science", "paper", "papers", "study", "cosmic",
        "extreme", "environment", "environments", "survive", "million", "billion",
        "space", "light", "orbit", "wavelength", "wavelengths", "collision", "remarkable",
        "microscopic", "captured", "learned", "linked", "developed", "developing",
        "scientist", "scientists", "won", "prize", "chemistry", "summarize", "title",
        "topic", "find", "latest", "recent", "current", "strongest", "last", "hour",
        "hours", "recorded", "many", "index", "speed", "planetary", "right", "now",
        "today", "tell", "explain", "describe", "define", "really", "actually", "just",
        "add", "area", "closed", "open", "review", "change", "group", "comparative",
        "rapid", "systematic", "synthesis", "nov", "dec", "jan", "feb", "mar", "apr",
        "jun", "jul", "aug", "sep", "oct", "report", "reports", "tracked", "active",
        "american", "latin", "city", "cities", "citie", "effect", "effects", "impact", "impacts",
    }
)

_TOKEN_RE = re.compile(r"[a-z][a-z0-9_.-]{2,28}")
_ISO_TIME_FRAGMENT_RE = re.compile(r"^t\d{2}$")


def _normalize_term(tok: str) -> str:
    """Gentle canonical term normalization (singularizes simple English plurals)."""
    t = (tok or "").lower().strip().strip(".")
    if len(t) >= 5 and t.endswith("s") and not t.endswith(("ss", "us", "is")):
        return t[:-1]
    return t


def _extract_entities(title: str, snippet: str, *, max_entities: int = 4) -> list[str]:
    """Deterministic entity/concept extractor favoring title tokens and longer domain nouns."""
    title_toks = [
        _normalize_term(t)
        for t in _TOKEN_RE.findall((title or "").lower())
        if t not in _STOPWORDS and not _ISO_TIME_FRAGMENT_RE.match(t)
    ]
    body_toks = [
        _normalize_term(t)
        for t in _TOKEN_RE.findall((snippet or "").lower())
        if t not in _STOPWORDS and not _ISO_TIME_FRAGMENT_RE.match(t)
    ]
    counts: Counter[str] = Counter()
    for t in title_toks:
        if t and t not in _STOPWORDS and not _ISO_TIME_FRAGMENT_RE.match(t):
            counts[t] += 3
    for t in body_toks:
        if t and t not in _STOPWORDS and not _ISO_TIME_FRAGMENT_RE.match(t):
            counts[t] += 1
    if not counts:
        return []
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))
    return [term for term, _ in ranked[: max(1, min(4, int(max_entities)))]]


def _validate_layer01_record(record: dict[str, Any]) -> tuple[bool, str]:
    """Fail-closed provenance check for Layer 01 (Source-linked) records."""
    if not isinstance(record, dict):
        return False, "record_not_dict"
    if record.get("stale") is not False:
        return False, "stale_record_refused"
    if record.get("orders", 0) != 0:
        return False, "non_zero_orders_refused"
    if record.get("observation_only", True) is not True:
        return False, "non_observation_record_refused"
    pinned_url = str(record.get("pinned_url") or "").strip()
    if not pinned_url.startswith(("http://", "https://")):
        return False, "missing_pinned_url"
    if not str(record.get("observedAt") or "").strip():
        return False, "missing_observedAt"
    if not str(record.get("retrievedAt") or "").strip():
        return False, "missing_retrievedAt"
    text = f"{record.get('title') or ''} {record.get('snippet') or ''}".strip()
    if not text:
        return False, "empty_text"
    return True, "ok"


class LiveTopologicalWorldMemory:
    """Charted 64-bit Godel-Prime Simplicial Memory updated via Physarum conductance dynamics."""

    SNAPSHOT_SCHEMA = "aureon.live_world_memory.godel_physarum.v1"

    def __init__(
        self,
        *,
        n_anchors: int = GodelPrimeSimplicialIndex.MAX_CHART_ANCHORS,
        prune_threshold: float = 0.05,
        codec_variant: str = "english_forfeda",
        persist_path: Optional[Path | str] = None,
    ) -> None:
        self._lock = threading.RLock()
        self.index = GodelPrimeSimplicialIndex(n_anchors=n_anchors)
        self.prune_threshold = float(prune_threshold)
        self.codec = OghamWavepacketCodec(codec_variant)
        self.modem = OCDMFresnelModem(frame_size=1024, n_channels=36)
        self.persist_path: Optional[Path] = Path(persist_path) if persist_path is not None else None
        self.entity_to_anchor: dict[str, int] = {}
        self.anchor_to_entity: dict[int, str] = {}
        self.records_by_godel: dict[int, dict[str, Any]] = {}
        self.entities_by_godel: dict[int, tuple[str, ...]] = {}
        self.ingested_count: int = 0
        self.pruned_count: int = 0
        self.last_chirp_bus_id: Optional[int] = None
        self.last_ocdm_frame_bytes: int = 0
        if self.persist_path is not None and self.persist_path.exists():
            try:
                self.load_from_disk(self.persist_path)
            except Exception:
                pass

    def _assign_anchor(self, entity: str) -> int:
        if entity in self.entity_to_anchor:
            return self.entity_to_anchor[entity]
        cap = len(self.index.primes)
        if len(self.entity_to_anchor) < cap:
            aid = len(self.entity_to_anchor)
        else:
            # Recycle anchor attached only to lowest-conductance record (or deterministic slot)
            aid = int.from_bytes(hashlib.blake2b(entity.encode("utf-8"), digest_size=4).digest(), "big") % cap
            old = self.anchor_to_entity.get(aid)
            if old and old != entity:
                self.entity_to_anchor.pop(old, None)
        self.entity_to_anchor[entity] = aid
        self.anchor_to_entity[aid] = entity
        return aid

    def _fold_and_emit(
        self,
        text: str,
        *,
        godel_id: int,
        coherence: float,
        signal_type: str = "HNC_LAYER01_FOLD",
    ) -> dict[str, Any]:
        raw = text.encode("utf-8")
        packed_bytes, tokens, stats = self.codec.encode_causal_fst(raw)
        syms_5b = [t for t in tokens if t < 32]
        swar_words = self.codec.pack_swar_uint64(syms_5b)

        # Deterministic 36-channel complex phase carrier from SWAR wavepacket + Godel ID
        phases = np.zeros(36, dtype=np.float64)
        for ch in range(36):
            if len(swar_words) > 0:
                word = int(swar_words[ch % len(swar_words)])
                phases[ch] = ((word ^ (godel_id + ch * 2654435761)) & 0xFFFF) / 65535.0 * (2.0 * math.pi) - math.pi
            else:
                phases[ch] = ((godel_id + ch) % 360) * math.pi / 180.0
        carrier_tx = self.modem.modulate(np.exp(1j * phases))
        carrier_rx = self.modem.demodulate(carrier_tx)
        ocdm_err = float(np.max(np.abs(carrier_rx - np.exp(1j * phases))))

        eigenmodes = np.zeros((36, 14), dtype=np.float16)
        eigenmodes[:, 0] = np.cos(phases).astype(np.float16)
        eigenmodes[:, 1] = np.sin(phases).astype(np.float16)
        ckpt_frame = self.modem.pack_checkpoint_frame(
            eigenmodes,
            layer_idx=1,
            gamma=max(0.0, min(1.0, float(coherence))),
            holonomy=ocdm_err,
        )

        emitted = False
        bus_id: Optional[int] = None
        try:
            bus = _chirp_bus_mod.get_chirp_bus(create_if_missing=True)
            if bus is not None:
                bus_id = id(bus)
                direction = getattr(_chirp_bus_mod, "ChirpDirection", None)
                dir_val = getattr(direction, "UP", None) if direction is not None else None
                sym = f"G{godel_id & 0xFFF:03X}"
                amp = min(255, max(16, int(len(swar_words) * 16)))
                coh = max(0.0, min(1.0, float(coherence)))
                if dir_val is not None and hasattr(bus, "emit_signal"):
                    emitted = bool(
                        bus.emit_signal(
                            message=signal_type,
                            direction=dir_val,
                            coherence=coh,
                            confidence=1.0,
                            symbol=sym,
                            frequency=528,
                            amplitude=amp,
                        )
                    )
                if not emitted and hasattr(bus, "emit_message"):
                    emitted = bool(
                        bus.emit_message(
                            signal_type,
                            coherence=coh,
                            confidence=1.0,
                            symbol=sym,
                            frequency=528,
                            amplitude=amp,
                        )
                    )
        except Exception:
            emitted = False

        self.last_chirp_bus_id = bus_id
        self.last_ocdm_frame_bytes = len(ckpt_frame)

        cue_counts = {
            "equals": text.count("="),
            "dollar": text.count("$"),
            "backslash": text.count("\\"),
        }
        payload_bits = int(stats["payload_bits"])
        bpb = (payload_bits / len(raw)) if raw else 0.0
        comp_ratio = (len(raw) / max(len(packed_bytes), 1)) if raw else 1.0
        return {
            "input_bytes": len(raw),
            "packed_bytes": len(packed_bytes),
            "payload_bits": payload_bits,
            "bits_per_byte": round(bpb, 3),
            "compression_ratio": round(comp_ratio, 3),
            "syms_5bit": len(syms_5b),
            "swar_words_u64": int(len(swar_words)),
            "cue_counts": cue_counts,
            "ocdm_frame_bytes": len(ckpt_frame),
            "ocdm_noiseless_max_err": ocdm_err,
            "ocdm_frame_sha256": hashlib.sha256(ckpt_frame).hexdigest(),
            "singleton_bus_id": bus_id,
            "chirp_emitted": emitted,
        }

    def ingest_layer01_record(
        self,
        record: dict[str, Any],
        *,
        flux: float = 1.5,
        dt: float = 0.25,
        gamma: float = 1.80,
        decay: float = 0.05,
        coherence: float = 0.90,
        publish_bus: bool = True,
    ) -> dict[str, Any]:
        """Validate, Origami-fold, chirp-broadcast, and anchor a Layer 01 record."""
        ok, reason = _validate_layer01_record(record)
        if not ok:
            return {
                "ok": False,
                "reason": reason,
                "orders": 0,
                "observation_only": True,
            }

        title = str(record.get("title") or "").strip()
        snippet = str(record.get("snippet") or "").strip()
        entities = _extract_entities(title, snippet, max_entities=4)
        if not entities:
            return {
                "ok": False,
                "reason": "no_extractable_entities",
                "orders": 0,
                "observation_only": True,
            }

        combined_text = f"{title}. {snippet}".strip()
        with self._lock:
            anchor_ids = [self._assign_anchor(ent) for ent in entities]
            godel_id = self.index.encode_simplex(anchor_ids)
            fold = self._fold_and_emit(combined_text, godel_id=godel_id, coherence=coherence)

            # Reinforce active simplex while decaying uncorroborated simplices
            flux_map: dict[int, float] = {g: 0.0 for g in list(self.index.conductance.keys())}
            flux_map[godel_id] = float(flux)
            updated = self.index.physarum_step(flux_map, dt=dt, gamma=gamma, decay=decay)
            conductance = float(updated[godel_id])

            stored_record = {
                "layer": "Layer 01",
                "truth_status": "source_linked",
                "source": str(record.get("source") or "open_web"),
                "pinned_url": str(record["pinned_url"]),
                "title": title,
                "snippet": snippet,
                "observedAt": str(record["observedAt"]),
                "retrievedAt": str(record["retrievedAt"]),
                "stale": False,
                "orders": 0,
                "observation_only": True,
                "godel_id": int(godel_id),
                "entities": list(entities),
                "anchor_ids": list(anchor_ids),
                "conductance": round(conductance, 6),
                "ogham_bpb": fold["bits_per_byte"],
                "swar_words_u64": fold["swar_words_u64"],
                "ocdm_frame_sha256": fold["ocdm_frame_sha256"],
                "updated_at": time.time(),
            }
            self.records_by_godel[godel_id] = stored_record
            self.entities_by_godel[godel_id] = tuple(entities)
            self.ingested_count += 1

            pruned = self._prune_dead_locked()
            self._autosave_locked()

        thought_published = False
        if publish_bus and _HAS_THOUGHT_BUS and get_thought_bus is not None and Thought is not None:
            try:
                bus = get_thought_bus()
                bus.publish(
                    Thought(
                        source="live_knowledge_streamer",
                        topic="open_web.layer01.folded",
                        payload={
                            "godel_id": int(godel_id),
                            "entities": list(entities),
                            "pinned_url": stored_record["pinned_url"],
                            "observedAt": stored_record["observedAt"],
                            "retrievedAt": stored_record["retrievedAt"],
                            "conductance": round(conductance, 6),
                            "ogham_bpb": fold["bits_per_byte"],
                            "compression_ratio": fold["compression_ratio"],
                            "swar_words_u64": fold["swar_words_u64"],
                            "ocdm_frame_bytes": fold["ocdm_frame_bytes"],
                            "singleton_bus_id": fold["singleton_bus_id"],
                            "orders": 0,
                            "observation_only": True,
                        },
                    )
                )
                thought_published = True
            except Exception:
                thought_published = False

        return {
            "ok": True,
            "reason": "ok",
            "godel_id": int(godel_id),
            "entities": list(entities),
            "anchor_ids": list(anchor_ids),
            "conductance": round(conductance, 6),
            "pruned": pruned,
            "fold": fold,
            "thought_published": thought_published,
            "orders": 0,
            "observation_only": True,
            "env_locks": dict(OBSERVATION_ENV_LOCKS),
        }

    def decay_step(self, *, dt: float = 1.0, decay: float = 0.15) -> dict[str, Any]:
        """Advance background Physarum decay without reinforcement, pruning dead facts."""
        with self._lock:
            if not self.index.conductance:
                return {"remaining": 0, "pruned": 0}
            flux_map = {g: 0.0 for g in list(self.index.conductance.keys())}
            self.index.physarum_step(flux_map, dt=dt, decay=decay)
            for g, rec in self.records_by_godel.items():
                if g in self.index.conductance:
                    rec["conductance"] = round(float(self.index.conductance[g]), 6)
            pruned = self._prune_dead_locked()
            self._autosave_locked()
            return {"remaining": len(self.records_by_godel), "pruned": pruned}

    def _autosave_locked(self) -> None:
        if self.persist_path is not None:
            try:
                self.save_to_disk(self.persist_path)
            except Exception:
                pass

    def save_to_disk(self, path: Optional[Path | str] = None) -> dict[str, Any]:
        """Atomically persist the deterministic Layer 01 topological world-memory snapshot."""
        target = Path(path) if path is not None else self.persist_path
        if target is None:
            return {"ok": False, "reason": "no_persist_path"}
        raw = self.export_snapshot_bytes()
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_suffix(target.suffix + ".tmp")
        tmp.write_bytes(raw)
        os.replace(tmp, target)
        return {
            "ok": True,
            "path": str(target),
            "bytes": len(raw),
            "active_simplices": len(self.records_by_godel),
            "orders": 0,
            "observation_only": True,
        }

    def load_from_disk(self, path: Optional[Path | str] = None) -> dict[str, Any]:
        """Reload a validated Layer 01 topological world-memory snapshot from disk."""
        target = Path(path) if path is not None else self.persist_path
        if target is None or not target.exists():
            return {"ok": False, "reason": "snapshot_not_found"}
        raw = target.read_bytes()
        stats = self.import_snapshot_bytes(raw)
        return {"ok": True, "path": str(target), **stats}

    def clear_memory(self) -> dict[str, Any]:
        """Reset all in-memory anchors and simplices (and update persisted snapshot if configured)."""
        with self._lock:
            self.entity_to_anchor.clear()
            self.anchor_to_entity.clear()
            self.index.conductance.clear()
            self.records_by_godel.clear()
            self.entities_by_godel.clear()
            self.ingested_count = 0
            self.pruned_count = 0
            self._autosave_locked()
        return self.stats()

    def _prune_dead_locked(self) -> int:
        dead = [g for g, d in list(self.index.conductance.items()) if d < self.prune_threshold]
        for g in dead:
            self.index.conductance.pop(g, None)
            self.records_by_godel.pop(g, None)
            self.entities_by_godel.pop(g, None)
        self.pruned_count += len(dead)
        return len(dead)

    def _prime_count(self, g: int) -> int:
        if g <= 1:
            return 0
        count = 0
        rem = g
        for p in self.index.primes:
            if p * p > rem:
                break
            if rem % p == 0:
                count += 1
                while rem % p == 0:
                    rem //= p
        if rem > 1:
            count += 1
        return count

    def has_unanchored_domain_terms(self, query: str) -> list[str]:
        """Return distinctive domain terms in `query` that have never been anchored yet."""
        terms = [
            _normalize_term(t)
            for t in _TOKEN_RE.findall((query or "").lower())
            if t not in _STOPWORDS and _normalize_term(t) not in _STOPWORDS
        ]
        with self._lock:
            return [t for t in dict.fromkeys(terms) if len(t) >= 4 and t not in self.entity_to_anchor]

    def query_world_memory(
        self,
        query: str,
        *,
        top_k: int = 3,
        reinforce_on_hit: bool = False,
        flux: float = 0.85,
        dt: float = 0.25,
    ) -> list[dict[str, Any]]:
        """Query live simplices using single-register divisibility, GCD intersection, and LCM join."""
        terms = [
            _normalize_term(t)
            for t in _TOKEN_RE.findall((query or "").lower())
            if t not in _STOPWORDS and _normalize_term(t) not in _STOPWORDS
        ]
        if not terms:
            return []
        with self._lock:
            if not self.records_by_godel:
                return []
            known_ids = [self.entity_to_anchor[t] for t in terms if t in self.entity_to_anchor]
            if not known_ids:
                return []
            # Build query simplex product over unique matched primes
            q_godel = 1
            for aid in sorted(set(known_ids)):
                q_godel *= self.index.primes[aid]

            unique_terms = list(dict.fromkeys(terms))
            q_years = re.findall(r"\b(?:1[5-9]\d{2}|20\d{2})\b", query or "")
            scored: list[tuple[float, int, dict[str, Any]]] = []
            for g, rec in self.records_by_godel.items():
                shared_g = self.index.shared_face(q_godel, g)
                if shared_g <= 1:
                    continue
                is_exact_face = self.index.is_face(g, q_godel) or self.index.is_face(q_godel, g)
                shared_n = self._prime_count(shared_g)
                # Prevent 1-word drift collisions (e.g. "world" matching unrelated novels) on multi-term queries
                if len(unique_terms) >= 2 and shared_n < 2 and not is_exact_face:
                    continue
                # Never return a simplex for a different year when the user explicitly specified a 4-digit year
                if q_years:
                    rec_blob = f"{rec.get('title', '')} {rec.get('snippet', '')}"
                    if not all(y in rec_blob for y in q_years):
                        continue
                cond_before = float(self.index.conductance.get(g, 0.0))
                score = (shared_n + (0.5 if is_exact_face else 0.0)) * cond_before
                out = dict(rec)
                out["conductance_before"] = round(cond_before, 6)
                out["conductance"] = round(cond_before, 6)
                out["shared_godel_gcd"] = int(shared_g)
                out["simplicial_join_lcm"] = int(self.index.simplicial_join(q_godel, g))
                out["exact_face_match"] = bool(is_exact_face)
                out["shared_entity_count"] = int(shared_n)
                out["score"] = round(score, 6)
                scored.append((score, shared_n, out))

            scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
            top_hits = [item[2] for item in scored[: max(1, int(top_k))]]
            if reinforce_on_hit and top_hits:
                flux_map = {int(h["godel_id"]): float(flux) for h in top_hits}
                updated = self.index.physarum_step(flux_map, dt=dt, gamma=1.80, decay=0.0)
                for h in top_hits:
                    gid = int(h["godel_id"])
                    new_d = float(updated.get(gid, h["conductance"]))
                    h["conductance"] = round(new_d, 6)
                    if gid in self.records_by_godel:
                        self.records_by_godel[gid]["conductance"] = round(new_d, 6)
                self._autosave_locked()
            return top_hits

    def _resolve_query_anchor_ids_locked(self, query: str) -> dict[str, int]:
        """Map query terms to known anchor IDs using exact normalization plus 6-char stem matching."""
        terms = [
            _normalize_term(t)
            for t in _TOKEN_RE.findall((query or "").lower())
            if t not in _STOPWORDS and _normalize_term(t) not in _STOPWORDS
        ]
        matched: dict[str, int] = {}
        for t in dict.fromkeys(terms):
            if t in self.entity_to_anchor:
                matched[t] = self.entity_to_anchor[t]
                continue
            if len(t) >= 5:
                prefix = t[:5]
                for ent, aid in self.entity_to_anchor.items():
                    if len(ent) >= 5 and ent[:5] == prefix:
                        matched[ent] = aid
                        break
        return matched

    def query_multihop_world_memory(
        self,
        query: str,
        *,
        max_hops: int = 4,
        reinforce_on_hit: bool = False,
        flux: float = 0.85,
        dt: float = 0.25,
    ) -> dict[str, Any]:
        """Multi-hop greedy prime-factor set-cover over live 64-bit Godel-Prime simplices (0 web calls).

        Covers distinct anchored concepts mentioned in `query` across separate simplices via
        exact integer prime divisibility (`g % p == 0`), computes the joint simplicial LCM join,
        reports whether the multi-hop join still fits inside a single 64-bit register, and
        optionally thickens Physarum conductance across every bridged hop simultaneously.
        """
        t0 = time.perf_counter()
        cap_hops = max(1, min(12, int(max_hops)))
        with self._lock:
            if not self.records_by_godel:
                return {
                    "ok": False,
                    "query": query,
                    "web_calls": 0,
                    "hop_count": 0,
                    "matched_query_anchors": [],
                    "covered_query_anchors": [],
                    "uncovered_query_anchors": [],
                    "joint_simplicial_lcm": "1",
                    "joint_lcm_int_bits": 1,
                    "fits_uint64_register": True,
                    "pairwise_shared_faces": [],
                    "hops": [],
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
                    "orders": 0,
                    "observation_only": True,
                }

            matched_map = self._resolve_query_anchor_ids_locked(query)
            if not matched_map:
                return {
                    "ok": False,
                    "query": query,
                    "web_calls": 0,
                    "hop_count": 0,
                    "matched_query_anchors": [],
                    "covered_query_anchors": [],
                    "uncovered_query_anchors": [],
                    "joint_simplicial_lcm": "1",
                    "joint_lcm_int_bits": 1,
                    "fits_uint64_register": True,
                    "pairwise_shared_faces": [],
                    "hops": [],
                    "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
                    "orders": 0,
                    "observation_only": True,
                }

            prime_to_term: dict[int, str] = {
                int(self.index.primes[aid]): term for term, aid in matched_map.items()
            }
            all_q_primes = set(prime_to_term.keys())
            uncovered_primes = set(all_q_primes)

            q_godel = 1
            for p in sorted(all_q_primes):
                q_godel *= p

            selected_godels: list[int] = []
            covered_by_hop: dict[int, list[str]] = {}
            for _ in range(cap_hops):
                if not uncovered_primes:
                    break
                best_g: Optional[int] = None
                best_new: set[int] = set()
                best_key: tuple[int, int, float] = (0, 0, -1.0)
                for g in self.records_by_godel.keys():
                    if g in selected_godels:
                        continue
                    cov_new = {p for p in uncovered_primes if g % p == 0}
                    if not cov_new:
                        continue
                    cov_all = sum(1 for p in all_q_primes if g % p == 0)
                    cond_val = float(self.index.conductance.get(g, 0.0))
                    cand_key = (len(cov_new), cov_all, cond_val)
                    if cand_key > best_key:
                        best_key = cand_key
                        best_g = g
                        best_new = cov_new
                if best_g is None:
                    break
                selected_godels.append(best_g)
                covered_by_hop[best_g] = sorted(prime_to_term[p] for p in best_new)
                uncovered_primes -= best_new

            # Stage 2: Shared-Prime-Face Simplicial Neighbor Expansion (traverse gcd(g_sel, g_cand) > 1
            # when remaining query terms are not yet represented in selected hops' text)
            if selected_godels and len(selected_godels) < cap_hops:
                raw_q_terms = {
                    _normalize_term(t)
                    for t in _TOKEN_RE.findall((query or "").lower())
                    if _normalize_term(t) and _normalize_term(t) not in _STOPWORDS
                }
                selected_txt = " ".join(
                    f"{self.records_by_godel[g].get('title', '')} {self.records_by_godel[g].get('snippet', '')}".lower()
                    for g in selected_godels
                )
                unrep_terms = {
                    t for t in raw_q_terms
                    if len(t) >= 4 and t not in selected_txt and (len(t) < 5 or t[:5] not in selected_txt)
                }
                while selected_godels and len(selected_godels) < cap_hops and unrep_terms:
                    best_nb: Optional[int] = None
                    best_nb_hits: set[str] = set()
                    best_nb_key: tuple[int, int, float] = (0, 0, -1.0)
                    for g, rec in self.records_by_godel.items():
                        if g in selected_godels:
                            continue
                        max_face = max(self.index.shared_face(gs, g) for gs in selected_godels)
                        if max_face <= 1:
                            continue
                        cand_txt = f"{rec.get('title', '')} {rec.get('snippet', '')}".lower()
                        hit_terms = {
                            t for t in unrep_terms
                            if t in cand_txt or (len(t) >= 5 and t[:5] in cand_txt)
                        }
                        if not hit_terms:
                            continue
                        cand_key = (
                            len(hit_terms),
                            self._prime_count(max_face),
                            float(self.index.conductance.get(g, 0.0)),
                        )
                        if cand_key > best_nb_key:
                            best_nb_key = cand_key
                            best_nb = g
                            best_nb_hits = hit_terms
                    if best_nb is None:
                        break
                    selected_godels.append(best_nb)
                    covered_by_hop[best_nb] = sorted(best_nb_hits)
                    unrep_terms -= best_nb_hits

            cond_before_map: dict[int, float] = {
                g: float(self.index.conductance.get(g, 0.0)) for g in selected_godels
            }
            if reinforce_on_hit and selected_godels:
                flux_map = {int(g): float(flux) for g in selected_godels}
                updated = self.index.physarum_step(flux_map, dt=dt, gamma=1.80, decay=0.0)
                for g in selected_godels:
                    new_d = float(updated.get(g, cond_before_map[g]))
                    if g in self.records_by_godel:
                        self.records_by_godel[g]["conductance"] = round(new_d, 6)
                self._autosave_locked()

            hops: list[dict[str, Any]] = []
            joint_lcm = 1
            for g in selected_godels:
                joint_lcm = self.index.simplicial_join(joint_lcm, g)
                rec = dict(self.records_by_godel[g])
                d_before = cond_before_map[g]
                d_after = float(self.index.conductance.get(g, d_before))
                shared_g = self.index.shared_face(q_godel, g)
                rec["conductance_before"] = round(d_before, 6)
                rec["conductance_after"] = round(d_after, 6)
                rec["conductance"] = round(d_after, 6)
                rec["covered_anchors"] = covered_by_hop.get(g, [])
                rec["shared_godel_gcd"] = int(shared_g)
                rec["shared_entity_count"] = int(self._prime_count(shared_g))
                hops.append(rec)

            pairwise_faces: list[dict[str, Any]] = []
            for i in range(len(selected_godels)):
                for j in range(i + 1, len(selected_godels)):
                    ga, gb = selected_godels[i], selected_godels[j]
                    face_gcd = self.index.shared_face(ga, gb)
                    shared_ents: list[str] = []
                    if face_gcd > 1:
                        for ent in self.entities_by_godel.get(ga, ()):
                            aid = self.entity_to_anchor.get(ent)
                            if aid is not None and face_gcd % self.index.primes[aid] == 0:
                                shared_ents.append(ent)
                    pairwise_faces.append(
                        {
                            "hop_a": i,
                            "hop_b": j,
                            "godel_a": int(ga),
                            "godel_b": int(gb),
                            "shared_godel_gcd": int(face_gcd),
                            "shared_entities": shared_ents,
                        }
                    )

            covered_terms = sorted(prime_to_term[p] for p in (all_q_primes - uncovered_primes))
            uncovered_terms = sorted(prime_to_term[p] for p in uncovered_primes)
            return {
                "ok": bool(hops),
                "query": query,
                "web_calls": 0,
                "hop_count": len(hops),
                "matched_query_anchors": sorted(matched_map.keys()),
                "covered_query_anchors": covered_terms,
                "uncovered_query_anchors": uncovered_terms,
                "joint_simplicial_lcm": str(joint_lcm),
                "joint_lcm_int_bits": int(joint_lcm.bit_length()),
                "fits_uint64_register": bool(joint_lcm < (1 << 64)),
                "pairwise_shared_faces": pairwise_faces,
                "hops": hops,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
                "orders": 0,
                "observation_only": True,
            }

    def list_simplices(self, *, limit: int = 25) -> list[dict[str, Any]]:
        """Return active 64-bit Godel-Prime simplices sorted by Physarum conductance."""
        with self._lock:
            items = []
            for g, rec in self.records_by_godel.items():
                d = float(self.index.conductance.get(g, rec.get("conductance") or 0.0))
                items.append(
                    {
                        "godel_id": int(g),
                        "title": rec.get("title"),
                        "source": rec.get("source"),
                        "pinned_url": rec.get("pinned_url"),
                        "observedAt": rec.get("observedAt"),
                        "entities": list(rec.get("entities") or []),
                        "conductance": round(d, 6),
                        "ogham_bpb": rec.get("ogham_bpb"),
                        "swar_words_u64": rec.get("swar_words_u64"),
                        "snippet_preview": str(rec.get("snippet") or "")[:200],
                    }
                )
            items.sort(key=lambda item: float(item["conductance"]), reverse=True)
            return items[: max(1, int(limit))]

    def format_tool_evidence(
        self,
        query: str,
        *,
        top_k: int = 2,
        reinforce_on_hit: bool = False,
    ) -> str:
        """Render corroborated Layer 01 live world-memory facts as `[TOOL_EVIDENCE]` for Aureon 7B."""
        hits = self.query_world_memory(query, top_k=top_k, reinforce_on_hit=reinforce_on_hit)
        if not hits:
            return ""
        lines = ["[TOOL_EVIDENCE] live_topological_world_memory (Layer 01, orders=0):"]
        for i, h in enumerate(hits, 1):
            snip = str(h.get("snippet") or "")[:480]
            lines.append(
                f"{i}. \"{h['title']}\" | URL: {h['pinned_url']} "
                f"| observedAt={h['observedAt']} | godel={h['godel_id']} | D={h['conductance']:.3f}: {snip}"
            )
        return "\n".join(lines)

    def stats(self) -> dict[str, Any]:
        with self._lock:
            return {
                "schema": self.SNAPSHOT_SCHEMA,
                "anchors_used": len(self.entity_to_anchor),
                "anchor_capacity": len(self.index.primes),
                "active_simplices": len(self.records_by_godel),
                "ingested_total": self.ingested_count,
                "pruned_total": self.pruned_count,
                "last_chirp_bus_id": self.last_chirp_bus_id,
                "last_ocdm_frame_bytes": self.last_ocdm_frame_bytes,
                "checkpoint_frame_target_bytes": CHECKPOINT_FRAME_BYTES,
                "persist_path": str(self.persist_path) if self.persist_path is not None else None,
                "orders": 0,
                "observation_only": True,
            }

    def export_snapshot_bytes(self) -> bytes:
        """Serialize deterministic canonical JSON snapshot suitable for Plumber sealing."""
        with self._lock:
            payload = {
                "schema": self.SNAPSHOT_SCHEMA,
                "observation_only": True,
                "orders": 0,
                "entities": dict(sorted(self.entity_to_anchor.items())),
                "conductance": {
                    str(g): round(float(d), 8)
                    for g, d in sorted(self.index.conductance.items())
                },
                "records": {
                    str(g): self.records_by_godel[g]
                    for g in sorted(self.records_by_godel.keys())
                },
                "ingested_count": self.ingested_count,
                "pruned_count": self.pruned_count,
            }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

    def import_snapshot_bytes(self, raw: bytes) -> dict[str, Any]:
        """Load and validate a deterministic snapshot inside a trusted boundary (e.g. Plumber enclave)."""
        doc = json.loads(raw.decode("utf-8"))
        if not isinstance(doc, dict) or doc.get("schema") != self.SNAPSHOT_SCHEMA:
            raise ValueError("Invalid topological world-memory snapshot schema")
        if doc.get("orders", 0) != 0 or doc.get("observation_only") is not True:
            raise ValueError("Snapshot violates observation-only orders=0 invariant")
        with self._lock:
            self.entity_to_anchor.clear()
            self.anchor_to_entity.clear()
            self.index.conductance.clear()
            self.records_by_godel.clear()
            self.entities_by_godel.clear()

            for ent, aid in (doc.get("entities") or {}).items():
                aid_i = int(aid)
                self.entity_to_anchor[str(ent)] = aid_i
                self.anchor_to_entity[aid_i] = str(ent)
            for g_str, d_val in (doc.get("conductance") or {}).items():
                self.index.conductance[int(g_str)] = float(d_val)
            for g_str, rec in (doc.get("records") or {}).items():
                ok, reason = _validate_layer01_record(rec)
                if not ok:
                    raise ValueError(f"Snapshot record failed Layer 01 provenance: {reason}")
                g_i = int(g_str)
                self.records_by_godel[g_i] = dict(rec)
                self.entities_by_godel[g_i] = tuple(rec.get("entities") or ())
            self.ingested_count = int(doc.get("ingested_count") or len(self.records_by_godel))
            self.pruned_count = int(doc.get("pruned_count") or 0)
        return self.stats()


class LiveGeometricKnowledgeStreamer:
    """End-to-end Phase 1 -> Phase 2 streaming coordinator (observation-only, orders=0)."""

    def __init__(self, world_memory: Optional[LiveTopologicalWorldMemory] = None) -> None:
        self.world_memory = world_memory or get_live_topological_world_memory()

    def capture_unseen_knowledge(
        self,
        query: str,
        *,
        max_results: int = 2,
        ttl_s: float = 300.0,
        sources: Optional[tuple[str, ...]] = None,
        acquire_fn: Optional[Callable[..., dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Acquire unseen Layer 01 facts via zero-key open APIs, Origami-fold, chirp, and anchor in Mycelia."""
        if acquire_fn is None:
            from aureon_fusion.api_communion import acquire_open_web_layer01

            acquire_fn = acquire_open_web_layer01
        res = acquire_fn(query, max_results=max_results, ttl_s=ttl_s, sources=sources)
        if not res.get("ok"):
            return {
                "ok": False,
                "reason": res.get("reason", "acquire_failed"),
                "stale": bool(res.get("stale", False)),
                "query": query,
                "sources_tried": list(res.get("sources_tried") or []),
                "ingested_count": 0,
                "ingested": [],
                "records": [],
                "evidence_text": "",
                "orders": 0,
                "observation_only": True,
                "env_locks": dict(OBSERVATION_ENV_LOCKS),
            }
        ingested: list[dict[str, Any]] = []
        stored_records: list[dict[str, Any]] = []
        evidence_bits: list[str] = []
        for rec in res.get("records") or []:
            out = self.world_memory.ingest_layer01_record(rec)
            if out.get("ok"):
                ingested.append(out)
                stored_records.append(rec)
                clean_snip = re.sub(r"\(\s*[;, ]*\)", "", str(rec.get("snippet") or "")).strip()
                clean_snip = re.sub(r"\s+", " ", clean_snip)
                evidence_bits.append(f"{rec.get('title')}: {clean_snip[:1100]}")
        return {
            "ok": bool(ingested),
            "reason": "ok" if ingested else "no_records_ingested",
            "query": query,
            "sources_tried": list(res.get("sources_tried") or []),
            "ingested_count": len(ingested),
            "ingested": ingested,
            "records": stored_records,
            "evidence_text": " | ".join(evidence_bits),
            "memory_stats": self.world_memory.stats(),
            "orders": 0,
            "observation_only": True,
            "env_locks": dict(OBSERVATION_ENV_LOCKS),
        }

    def stream_open_web_query(
        self,
        query: str,
        *,
        max_results: int = 3,
        ttl_s: float = 300.0,
        search_fn: Optional[Callable[..., dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Fetch Layer 01 snippets via api_communion, fold via Ogham32+OCDM, and anchor in Mycelia."""
        if search_fn is None:
            from aureon_fusion.api_communion import search_open_web

            search_fn = search_open_web
        res = search_fn(query, max_results=max_results, ttl_s=ttl_s)
        if not res.get("ok"):
            return {
                "ok": False,
                "reason": res.get("reason", "search_failed"),
                "stale": bool(res.get("stale", False)),
                "query": query,
                "ingested": [],
                "orders": 0,
                "observation_only": True,
                "env_locks": dict(OBSERVATION_ENV_LOCKS),
            }
        ingested: list[dict[str, Any]] = []
        for rec in res.get("records") or []:
            out = self.world_memory.ingest_layer01_record(rec)
            if out.get("ok"):
                ingested.append(out)
        return {
            "ok": bool(ingested),
            "reason": "ok" if ingested else "no_records_ingested",
            "query": query,
            "ingested_count": len(ingested),
            "ingested": ingested,
            "memory_stats": self.world_memory.stats(),
            "orders": 0,
            "observation_only": True,
            "env_locks": dict(OBSERVATION_ENV_LOCKS),
        }

    def stream_url(
        self,
        url: str,
        *,
        ttl_s: float = 300.0,
        fetch_fn: Optional[Callable[..., dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Fetch a single pinned URL via api_communion, fold, chirp, and anchor in Mycelia."""
        if fetch_fn is None:
            from aureon_fusion.api_communion import fetch_open_web_snippet

            fetch_fn = fetch_open_web_snippet
        res = fetch_fn(url, ttl_s=ttl_s)
        if not res.get("ok"):
            return {
                "ok": False,
                "reason": res.get("reason", "fetch_failed"),
                "stale": bool(res.get("stale", False)),
                "pinned_url": url,
                "ingested": [],
                "orders": 0,
                "observation_only": True,
            }
        ingested: list[dict[str, Any]] = []
        for rec in res.get("records") or []:
            out = self.world_memory.ingest_layer01_record(rec)
            if out.get("ok"):
                ingested.append(out)
        return {
            "ok": bool(ingested),
            "reason": "ok" if ingested else "no_records_ingested",
            "pinned_url": url,
            "ingested": ingested,
            "memory_stats": self.world_memory.stats(),
            "orders": 0,
            "observation_only": True,
        }

    def seal_and_unwrap_world_memory_via_plumber(
        self,
        *,
        coherence_gamma: float,
        temporal_counter: int,
        balance_status: Any = None,
        target_memory: Optional[LiveTopologicalWorldMemory] = None,
        fragment_size: int = 1024,
    ) -> dict[str, Any]:
        """End-to-end Phase 1 -> 2 -> 4 Russian-Doll Spore seal + shuffled enclave unwrap."""
        import random
        from datetime import UTC, datetime, timedelta

        from aureon.intelligence.plumber_knowledge_hat_bridge import (
            KnowledgeHatPlumberSession,
            QuarantineVerdict,
        )

        now = datetime.now(UTC).replace(microsecond=0)
        snap = self.world_memory.export_snapshot_bytes()
        session = KnowledgeHatPlumberSession()
        sealed = session.seal_knowledge_hat(
            snap,
            hat_kind="mycelia_snapshot",
            packet_identity=f"world-mem-t{int(temporal_counter)}",
            coherence_gamma=coherence_gamma,
            temporal_counter=temporal_counter,
            now=now,
            balance_status=balance_status,
            fragment_size=fragment_size,
        )
        if isinstance(sealed, QuarantineVerdict):
            return {"ok": False, "stage": "seal", "quarantine": sealed.public_summary()}
        envelope, fragments = sealed
        shuffled = list(fragments)
        random.Random(int(temporal_counter)).shuffle(shuffled)
        dst = target_memory if target_memory is not None else LiveTopologicalWorldMemory()
        outcome = session.unwrap_knowledge_hat(
            envelope,
            shuffled,
            processor_id="live_world_memory_enclave_loader",
            consumer=lambda pt: {
                "active_simplices": str(dst.import_snapshot_bytes(pt)["active_simplices"]),
            },
            now=now + timedelta(seconds=1),
        )
        return {
            "ok": outcome.ok,
            "envelope": envelope.public_summary(),
            "outcome": outcome.public_summary(),
            "restored_stats": dst.stats() if outcome.ok else None,
            "orders": 0,
            "observation_only": True,
        }


_MEM_LOCK = threading.Lock()
_WORLD_MEMORY_SINGLETON: Optional[LiveTopologicalWorldMemory] = None
_STREAMER_SINGLETON: Optional[LiveGeometricKnowledgeStreamer] = None


def get_live_topological_world_memory() -> LiveTopologicalWorldMemory:
    global _WORLD_MEMORY_SINGLETON
    if _WORLD_MEMORY_SINGLETON is None:
        with _MEM_LOCK:
            if _WORLD_MEMORY_SINGLETON is None:
                ephemeral = (
                    os.environ.get("AUREON_EPHEMERAL_WORLD_MEMORY") == "1"
                    or "PYTEST_CURRENT_TEST" in os.environ
                )
                default_persist: Optional[Path] = (
                    None
                    if ephemeral
                    else Path(__file__).resolve().parents[2] / "state" / "live_topological_world_memory.json"
                )
                _WORLD_MEMORY_SINGLETON = LiveTopologicalWorldMemory(persist_path=default_persist)
    return _WORLD_MEMORY_SINGLETON


def get_live_knowledge_streamer() -> LiveGeometricKnowledgeStreamer:
    global _STREAMER_SINGLETON
    if _STREAMER_SINGLETON is None:
        with _MEM_LOCK:
            if _STREAMER_SINGLETON is None:
                _STREAMER_SINGLETON = LiveGeometricKnowledgeStreamer(get_live_topological_world_memory())
    return _STREAMER_SINGLETON


__all__ = [
    "LiveGeometricKnowledgeStreamer",
    "LiveTopologicalWorldMemory",
    "OBSERVATION_ENV_LOCKS",
    "get_live_knowledge_streamer",
    "get_live_topological_world_memory",
]
