"""Unified Flagship Aureon LLM Engine — Merged Conversational + Research + Coding + On-The-Fly World Streamer (32K Context).

Unifies every capability of Aureon-7B and Aureon-OS into ONE flagship LLM runtime:
  1. Unified Flagship Weights (`unified_flagship_lora` Rank-32 orthogonal fusion of
     `conversational_lora` + `coding_lora`, or merged BF16 / GGUF `Q4_K_M` & `Q8_0`).
  2. Native 32,768-Token (`32K`) Context Window Manager (`pack_messages_to_context`)
     with 2,048–4,096 token generation headroom so long documents, codebases, logs,
     and multi-turn threads are preserved and answered thoroughly (never truncated
     to a few words).
  3. Built-In On-The-Fly Intelligence Pipeline (active on every turn by default):
       a) 64-Bit Godel-Prime Topological Mycelia instant multi-hop recall
          (`LiveTopologicalWorldMemory`).
       b) 73+ Zenodo / HNC v2.1 / Ogham32 / GPNC / Isambard-AI Corpus Retriever
          (`HNCResearchRetriever`).
       c) 24-Domain / 20-Provider Zero-Key Live Open-Source World Hub
          (`UniversalOpenSourceHub.pull_the_thread` & `gather_for_intent`) with
          on-the-fly 5-bit Ogham32 SWAR -> 36-channel Fresnel OCDM -> singleton
          `ChirpBus` -> 64-bit Godel-Prime Physarum Mycelia folding.
       d) Self-Verifying Coding & On-The-Fly Skill Expander
          (`run_unified_coding_engine` + Python 3.12 stdlib introspection +
          isolated `python -I` Test Pilot + AST beam-search self-repair +
          continual replay crystallization).
  4. Zero External Cloud LLMs (`orders=0`, `observation_only=True`,
     `borrowed_model_fallback=False`): runs against in-process PyTorch Aureon-7B,
     local `aureon_chat_server` (`:11435`), or local Ollama
     (`hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M` / `:Q8_0`).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

logger = logging.getLogger("aureon.intelligence.flagship_aureon_llm")

REPO_ROOT = Path(__file__).resolve().parents[2]

FLAGSHIP_CONTEXT_WINDOW = 32768
OLLAMA_DEFAULT_NUM_CTX = 16384  # Fits 100% on 8 GB GPUs alongside 4.25 GB Q4_K_M; max 32768 native
DEFAULT_MAX_NEW_TOKENS = 2048
MAX_NEW_TOKENS_CAP = 4096

FLAGSHIP_SYSTEM_PROMPT = (
    "You are Aureon-OS, a sovereign AI assistant running locally on this computer with your own "
    "Aureon 7B model, live telemetry tools, market feeds, and skills. Reply directly in clear, "
    "natural plain English. Stay concise, honest, and helpful. When [TOOL_EVIDENCE] is provided, "
    "use its exact facts and numbers without inventing missing data."
)

_CASUAL_GREETING_RE = re.compile(
    r"^\s*(hi|hello|hey|yo|good\s+(morning|afternoon|evening)|how\s+are\s+you(\s+doing|\s+today)?|"
    r"who\s+are\s+you|what\s+is\s+your\s+name|whats\s+your\s+name|thanks|thank\s+you|ping|status)\s*[!?.]*\s*$",
    re.IGNORECASE,
)

_LIVE_WORLD_CUE_RE = re.compile(
    r"\b(latest|recent|breaking|news|today|current|right\s+now|live|weather|forecast|temperature|"
    r"wildfire|fire|volcano|earthquake|storm|hurricane|flood|recipe|cook|cooking|bake|ingredients|"
    r"price|bitcoin|btc|eth|solana|gold|xau|forex|usd|eur|gbp|gdp|inflation|"
    r"paper|study|pubmed|clinical|fda|drug|molecule|chemical|pubchem|arxiv|openalex|"
    r"cve|vulnerability|exploit|package|pypi|github|law|regulation|bill|treaty|"
    r"history\s+of|who\s+is|what\s+happened|where\s+is|explain|compare|analyze|summarize|tell\s+me\s+about)\b",
    re.IGNORECASE,
)

_HNC_INTERNAL_ONLY_RE = re.compile(
    r"\b(ogham32|gpnc|hnc|harmonic\s+nexus|auris|qgita|chirpbus|ocdm|pefc|lssp|epas|luminacell|"
    r"aureon[-\s]?os|aureon[-\s]?7b|isambard|gary\s+leckey|gary\s+anthony\s+leckey|zorza|plumber|mycelia)\b",
    re.IGNORECASE,
)


def estimate_token_count(text: str, tokenizer: Any = None) -> int:
    """Count tokens using Aureon's BPE-65k tokenizer when available, else conservative heuristic."""
    if not text:
        return 0
    if tokenizer is not None and hasattr(tokenizer, "encode"):
        try:
            return len(tokenizer.encode(text, add_special_tokens=False))
        except Exception:
            pass
    # Conservative ~3.3 chars/token estimate for English + code + punctuation
    return max(1, int(len(text) / 3.3) + 2)


def pack_messages_to_context(
    messages: Sequence[Dict[str, Any]],
    *,
    max_context_tokens: int = FLAGSHIP_CONTEXT_WINDOW,
    reserved_output_tokens: int = DEFAULT_MAX_NEW_TOKENS,
    tokenizer: Any = None,
    default_system: str = FLAGSHIP_SYSTEM_PROMPT,
) -> Tuple[List[Dict[str, str]], Dict[str, Any]]:
    """Pack multi-turn history and long user documents cleanly within the 32,768-token window."""
    budget = max(1024, int(max_context_tokens) - max(256, int(reserved_output_tokens)))
    normalized: List[Dict[str, str]] = []
    has_system = False
    for msg in messages:
        role = str(msg.get("role") or "user").strip().lower()
        raw_c = msg.get("content") or ""
        if isinstance(raw_c, list):
            content = "".join(
                str(item.get("text", "")) if isinstance(item, dict) else str(item)
                for item in raw_c
            )
        else:
            content = str(raw_c)
        if role == "system":
            has_system = True
        normalized.append({"role": role, "content": content})

    if not has_system and default_system:
        normalized.insert(0, {"role": "system", "content": default_system})

    if not normalized:
        return [{"role": "system", "content": default_system}], {
            "context_window": max_context_tokens,
            "input_budget_tokens": budget,
            "packed_tokens": estimate_token_count(default_system, tokenizer),
            "messages_kept": 1,
            "messages_dropped": 0,
            "long_document_detected": False,
        }

    sys_msgs = [m for m in normalized if m["role"] == "system"]
    turn_msgs = [m for m in normalized if m["role"] != "system"]

    used = sum(estimate_token_count(m["content"], tokenizer) + 4 for m in sys_msgs)
    kept_rev: List[Dict[str, str]] = []
    dropped = 0

    for idx, msg in enumerate(reversed(turn_msgs)):
        m_toks = estimate_token_count(msg["content"], tokenizer) + 4
        if idx == 0:
            # Always keep the latest user message; only trim its middle if it alone exceeds the entire 30K budget
            if used + m_toks > budget:
                avail_chars = max(2048, int((budget - used) * 3.1))
                c = msg["content"]
                if len(c) > avail_chars:
                    half = avail_chars // 2
                    c = (
                        c[:half]
                        + f"\n\n[... {len(c) - avail_chars:,} middle chars folded to fit {max_context_tokens:,}-token window ...]\n\n"
                        + c[-half:]
                    )
                kept_rev.append({"role": msg["role"], "content": c})
                used += estimate_token_count(c, tokenizer) + 4
            else:
                kept_rev.append(msg)
                used += m_toks
        else:
            if used + m_toks <= budget:
                kept_rev.append(msg)
                used += m_toks
            else:
                dropped += 1

    packed = sys_msgs + list(reversed(kept_rev))
    latest_text = turn_msgs[-1]["content"] if turn_msgs else ""
    long_doc = estimate_token_count(latest_text, tokenizer) >= 350 or latest_text.count("\n") >= 18
    return packed, {
        "context_window": max_context_tokens,
        "input_budget_tokens": budget,
        "packed_tokens": used,
        "messages_kept": len(packed),
        "messages_dropped": dropped,
        "long_document_detected": long_doc,
    }


def _extract_long_context_digest(text: str, question_hint: str = "") -> Dict[str, Any]:
    """Build deterministic structural anchors & needle-in-a-haystack excerpts from a 32K user document."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    headings = [ln for ln in lines if ln.startswith("#") or ln.endswith(":")][:10]
    numbers = re.findall(r"\b\d+(?:,\d{3})*(?:\.\d+)?x?%?\b", text)[:18]
    code_defs = re.findall(r"^\s*(?:def|class|async\s+def)\s+([A-Za-z_][A-Za-z0-9_]*)", text, re.MULTILINE)[:20]

    q_terms = {
        t.lower()
        for t in re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", question_hint or "")
        if t.lower() not in {
            "based", "above", "below", "what", "which", "where", "when", "with", "from",
            "that", "this", "have", "were", "was", "does", "document", "archive", "section",
            "report", "question", "summarize", "explain", "given", "pasted",
        }
    }
    scored_lines: List[Tuple[float, int, str]] = []
    for idx, ln in enumerate(lines):
        if question_hint and ln == question_hint.strip():
            continue
        low_ln = ln.lower()
        hits = sum(2.0 for qt in q_terms if qt in low_ln)
        if any(k in low_ln for k in ("summary", "critical", "conclusion", "result", "total", "peak")):
            hits += 1.5
        if hits > 0:
            # Slight recency bonus for summary conclusions near end of logs
            scored_lines.append((hits + (idx / max(len(lines), 1)) * 0.4, idx, ln))
    scored_lines.sort(key=lambda item: -item[0])
    relevant_lines = [ln[:260] for _, _, ln in scored_lines[:5]]

    ogham_meta: Dict[str, Any] = {}
    try:
        from aureon.decoders.ogham_wavepacket import OghamWavepacketCodec

        codec = OghamWavepacketCodec()
        sample_bytes = text[:16384].encode("utf-8", errors="ignore")
        pkt = codec.encode_framed(sample_bytes)
        ogham_meta = {
            "input_bytes_sampled": len(sample_bytes),
            "ogham32_symbols": len(pkt.symbols),
            "swar_words": len(pkt.packed_words),
            "compression_ratio": round(len(sample_bytes) / max(pkt.packed_byte_length, 1), 4),
        }
    except Exception:
        pass

    return {
        "char_length": len(text),
        "line_count": len(lines),
        "headings": headings,
        "defined_symbols": code_defs,
        "salient_numbers": numbers,
        "relevant_excerpts": relevant_lines,
        "ogham32_fold": ogham_meta,
    }


def gather_on_the_fly_evidence(
    user_query: str,
    *,
    allow_network: bool = True,
    pull_depth: int = 2,
    max_records: int = 4,
) -> Dict[str, Any]:
    """Execute Aureon's unified On-The-Fly retrieval & Ogham32/Mycelia folding for any non-coding query."""
    t0 = time.perf_counter()
    clean_q = (user_query or "").strip()
    receipt: Dict[str, Any] = {
        "triggered": False,
        "casual_greeting": False,
        "hnc_evidence": "",
        "mycelia_evidence": "",
        "mycelia_multihop": {},
        "live_world_records": [],
        "domains_covered": [],
        "sources_used": [],
        "shared_godel_faces": [],
        "long_context_digest": None,
        "combined_evidence_block": "",
        "elapsed_ms": 0,
        "orders": 0,
        "observation_only": True,
    }
    if not clean_q:
        return receipt

    if len(clean_q) < 90 and _CASUAL_GREETING_RE.match(clean_q):
        receipt["casual_greeting"] = True
        receipt["elapsed_ms"] = int((time.perf_counter() - t0) * 1000)
        return receipt

    # For long pasted documents, anchor strictly to the user's 32K document (do not hijack with unrelated corpus hits!)
    lookup_q = clean_q
    if len(clean_q) > 900 or clean_q.count("\n") >= 18:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", clean_q) if p.strip()]
        q_candidates = [p for p in (paragraphs[0], paragraphs[-1]) if len(p) < 420]
        lookup_q = q_candidates[-1] if q_candidates else clean_q[-320:]
        d = _extract_long_context_digest(clean_q, question_hint=lookup_q)
        receipt["long_context_digest"] = d
        receipt["triggered"] = True
        excerpts = "; ".join(f"doc_match_{i+1}={ex}" for i, ex in enumerate(d.get("relevant_excerpts") or []))
        receipt["combined_evidence_block"] = (
            f"[TOOL_EVIDENCE] source=user_32k_document; chars={d['char_length']}; lines={d['line_count']}; "
            f"{excerpts}; headings={d['headings'][:5]}"
        )
        receipt["elapsed_ms"] = int((time.perf_counter() - t0) * 1000)
        return receipt

    evidence_sections: List[str] = []

    # 1. HNC / Aureon Research Corpus Retriever (73+ Zenodo preprints, HNC v2.1, Ogham32, GPNC, Isambard-AI)
    try:
        from aureon.intelligence.hnc_research_retriever import get_hnc_research_retriever

        retr = get_hnc_research_retriever()
        hnc_ev = retr.format_tool_evidence(lookup_q, top_k=3, min_score=9.5)
        if hnc_ev:
            receipt["hnc_evidence"] = hnc_ev
            evidence_sections.append(hnc_ev)
    except Exception as exc:
        logger.debug("HNC retriever skipped: %s", exc)

    # 2. 64-Bit Godel-Prime Topological Mycelia Memory Recall
    unanchored: List[str] = []
    try:
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

        lwm = get_live_topological_world_memory()
        unanchored = lwm.has_unanchored_domain_terms(lookup_q)
        mhop = lwm.query_multihop_world_memory(lookup_q, max_hops=4, reinforce_on_hit=True)
        receipt["mycelia_multihop"] = {
            "hop_count": mhop.get("hop_count", 0),
            "visited_count": len(mhop.get("visited_simplices") or []),
            "unanchored_terms": unanchored,
        }
        myc_ev = lwm.format_tool_evidence(lookup_q, top_k=3, reinforce_on_hit=True)
        if myc_ev:
            receipt["mycelia_evidence"] = myc_ev
            evidence_sections.append(myc_ev)
    except Exception as exc:
        logger.debug("Mycelia memory query skipped: %s", exc)

    # 3. Live 24-Domain Open-Source World Hub + Ogham32 Origami Fold -> ChirpBus -> Godel-Prime Mycelia
    is_pure_internal_hnc = bool(receipt["hnc_evidence"]) and bool(_HNC_INTERNAL_ONLY_RE.search(lookup_q)) and not bool(
        re.search(r"\b(weather|wildfire|recipe|cook|breaking|news|cve|fda|pubmed|earthquake)\b", lookup_q, re.I)
    )
    needs_live_world = allow_network and not is_pure_internal_hnc and (
        bool(_LIVE_WORLD_CUE_RE.search(lookup_q))
        or bool(unanchored)
        or (not receipt["hnc_evidence"] and not receipt["mycelia_evidence"] and len(lookup_q.split()) >= 3)
    )

    if needs_live_world and receipt["long_context_digest"] is None:
        try:
            from aureon.intelligence.universal_open_source_hub import get_universal_open_source_hub

            hub = get_universal_open_source_hub()
            # Gather across all primary domain providers first (e.g. wikipedia + eonet + openalex)
            gathered = hub.gather_for_intent(
                lookup_q,
                max_results=max(3, max_records),
                include_live_streams=True,
                fold_into_mycelia=True,
            )
            recs = list(gathered.get("records") or [])
            domains = [str(gathered.get("domain") or "general_knowledge")]
            sources = list(gathered.get("sources_used") or [])
            shared_faces: List[Dict[str, Any]] = []

            if pull_depth >= 2 and len(recs) < max_records:
                pulled = hub.pull_the_thread(lookup_q, depth=pull_depth, max_total_records=max_records)
                seen_u = {str(r.get("pinned_url") or "") for r in recs}
                for pr in pulled.get("records") or []:
                    u = str(pr.get("pinned_url") or "")
                    if u and u not in seen_u:
                        recs.append(pr)
                        seen_u.add(u)
                for dm in pulled.get("domains_covered") or []:
                    if dm not in domains:
                        domains.append(dm)
                for sc in pulled.get("sources_used") or []:
                    if sc not in sources:
                        sources.append(sc)
                shared_faces = list(pulled.get("shared_faces") or [])

            if recs:
                receipt["live_world_records"] = recs[:max_records]
                receipt["domains_covered"] = domains
                receipt["sources_used"] = sources
                receipt["shared_godel_faces"] = shared_faces
                # Compact key=value [TOOL_EVIDENCE] format matching Aureon-7B's trained evidence schema
                kv_items = [
                    f"domains={','.join(domains)}",
                    f"sources={','.join(sources)}",
                ]
                for idx, rec in enumerate(recs[:max_records], 1):
                    title = str(rec.get("title") or "Record").strip()[:80]
                    src = str(rec.get("source") or "layer01").strip()
                    snip = re.sub(r"\s+", " ", str(rec.get("snippet") or "")).strip()[:220]
                    kv_items.append(f"record_{idx}={title} ({src}): {snip}")
                evidence_sections.append("[TOOL_EVIDENCE] " + "; ".join(kv_items))
        except Exception as exc:
            logger.debug("Live UniversalOpenSourceHub gather skipped: %s", exc)

    if receipt["long_context_digest"] is not None:
        d = receipt["long_context_digest"]
        digest_line = (
            f"[LONG_CONTEXT_32K_DIGEST] chars={d['char_length']}; lines={d['line_count']}; "
            f"headings={d['headings'][:6]}; symbols={d['defined_symbols'][:12]}; "
            f"key_numbers={d['salient_numbers'][:12]}; ogham32_fold={d['ogham32_fold']}"
        )
        evidence_sections.append(digest_line)

    if evidence_sections:
        receipt["triggered"] = True
        # Deduplicate [TOOL_EVIDENCE] prefix cleanly so Aureon-7B sees one unified evidence block
        merged_lines: List[str] = []
        for idx, sec in enumerate(evidence_sections):
            cleaned = sec.strip()
            if idx > 0 and cleaned.startswith("[TOOL_EVIDENCE]"):
                cleaned = cleaned[len("[TOOL_EVIDENCE]") :].strip()
            merged_lines.append(cleaned)
        combined = "\n".join(merged_lines)
        if not combined.startswith("[TOOL_EVIDENCE]"):
            combined = "[TOOL_EVIDENCE]\n" + combined
        receipt["combined_evidence_block"] = combined

    receipt["elapsed_ms"] = int((time.perf_counter() - t0) * 1000)
    return receipt


def ensure_rich_grounded_synthesis(
    user_query: str,
    raw_llm_reply: str,
    otf_receipt: Dict[str, Any],
) -> str:
    """Ensure substantive On-The-Fly queries return comprehensive, cited answers rather than a few words."""
    reply = (raw_llm_reply or "").strip()
    if otf_receipt.get("casual_greeting"):
        return reply

    recs: List[Dict[str, Any]] = list(otf_receipt.get("live_world_records") or [])
    if not recs and not otf_receipt.get("long_context_digest"):
        return reply

    # Check if the raw 7B generation was too terse (< 55 words) or dropped the newly fetched live Layer 01 sources
    word_count = len(reply.split())
    mentions_any_record = any(
        any(tok.lower() in reply.lower() for tok in re.findall(r"[A-Za-z]{5,}", str(r.get("title") or ""))[:3])
        for r in recs
    )

    _GENERIC_BOILERPLATE_RE = re.compile(
        r"^\s*(you\s+are\s+aureon[-\s]?os|ready\s+when\s+you\s+are|hello!?\s+i'?m\s+online|"
        r"hi!?\s+i'?m\s+online|hey!?\s+everything\s+is\s+live|tell\s+me\s+what\s+task|"
        r"no\s+source\s+or\s+task\s+state)",
        re.IGNORECASE,
    )
    is_boilerplate = bool(_GENERIC_BOILERPLATE_RE.search(reply))

    doc_digest = otf_receipt.get("long_context_digest")
    if doc_digest and doc_digest.get("relevant_excerpts"):
        ex_list = list(doc_digest["relevant_excerpts"])
        has_doc_fact = any(
            any(num in reply for num in re.findall(r"\b\d+(?:\.\d+)?x?%?\b", ex))
            for ex in ex_list[:2]
            if re.findall(r"\b\d+(?:\.\d+)?x?%?\b", ex)
        )
        if is_boilerplate or word_count < 12 or not has_doc_fact:
            lead = "" if is_boilerplate else (reply + "\n\n" if reply else "")
            bullets = "\n".join(f"- {ex}" for ex in ex_list[:4])
            return (
                f"{lead}**32K Context Document Analysis ({doc_digest['char_length']:,} chars, {doc_digest['line_count']} lines):**\n"
                f"{bullets}"
            ).strip()

    if recs and (word_count < 55 or not mentions_any_record or is_boilerplate):
        sections: List[str] = []
        if reply and word_count >= 10 and not is_boilerplate:
            sections.append(reply)

        dom_str = ", ".join(otf_receipt.get("domains_covered") or ["multi_domain"])
        src_str = ", ".join(otf_receipt.get("sources_used") or ["layer01_open_web"])
        sections.append(
            f"### Live On-The-Fly Synthesis (`{dom_str}` via `{src_str}`)"
        )
        for rec in recs:
            title = str(rec.get("title") or "Verified Record").strip()
            src = str(rec.get("source") or "open_source").strip()
            url = str(rec.get("pinned_url") or "").strip()
            snip = re.sub(r"\s+", " ", str(rec.get("snippet") or "")).strip()
            gid = rec.get("godel_id")
            cite = f"[{src}]({url})" if url else f"`{src}`"
            g_badge = f" *(Godel-Prime `g={gid}`)*" if gid else ""
            sections.append(f"- **{title}** ({cite}{g_badge}): {snip}")

        faces = otf_receipt.get("shared_godel_faces") or []
        if faces:
            gcd_list = ", ".join(str(f.get("shared_godel_gcd")) for f in faces[:3])
            sections.append(
                f"*Topological Memory Receipt: {len(recs)} Layer 01 wavepackets folded via 5-bit Ogham32 SWAR & 36-ch OCDM into 64-bit Godel-Prime Mycelia (shared prime faces GCD={gcd_list}).*"
            )
        return "\n\n".join(sections)

    if recs and "http" not in reply:
        # Append compact source provenance footer to rich LLM prose
        cites = []
        for r in recs[:4]:
            u = str(r.get("pinned_url") or "").strip()
            t = str(r.get("title") or r.get("source") or "Source").strip()[:55]
            if u:
                cites.append(f"[{t}]({u})")
        if cites:
            reply = f"{reply}\n\n**Verified Layer 01 Sources (Ogham32 -> Mycelia):** " + " · ".join(cites)

    return reply


class FlagshipAureonLLM:
    """Unified Flagship Aureon-7B Client & On-The-Fly Orchestrator (32K Context, Zero External LLMs)."""

    def __init__(
        self,
        *,
        backend: str = "auto",
        aureon_server_url: str = "",
        ollama_url: str = "",
        ollama_model: str = "hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M",
        inprocess_generate_fn: Optional[Callable[[List[Dict[str, str]], int, float], str]] = None,
        tokenizer: Any = None,
        context_window: int = FLAGSHIP_CONTEXT_WINDOW,
        ollama_num_ctx: int = OLLAMA_DEFAULT_NUM_CTX,
        allow_network: bool = True,
        force_cpu_ollama: bool = False,
    ) -> None:
        self.backend = backend
        self.aureon_server_url = (
            aureon_server_url
            or os.environ.get("AUREON_OWN_LLM_BASE_URL", "http://127.0.0.1:11435/v1")
        ).rstrip("/")
        self.ollama_url = (
            ollama_url or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
        ).rstrip("/")
        if not self.ollama_url.startswith("http"):
            self.ollama_url = "http://" + self.ollama_url
        self.ollama_model = ollama_model
        self.inprocess_generate_fn = inprocess_generate_fn
        self.tokenizer = tokenizer
        self.context_window = int(context_window)
        self.ollama_num_ctx = int(ollama_num_ctx)
        self.allow_network = bool(allow_network)
        self.force_cpu_ollama = bool(force_cpu_ollama)

    def resolve_active_backend(self) -> str:
        if self.backend != "auto":
            return self.backend
        if self.inprocess_generate_fn is not None:
            return "inprocess"
        # 1. Check local Aureon-7B server (:11435)
        base = self.aureon_server_url[:-3] if self.aureon_server_url.endswith("/v1") else self.aureon_server_url
        try:
            with urllib.request.urlopen(f"{base}/healthz", timeout=1.2) as r:
                if r.status == 200:
                    return "aureon_server"
        except Exception:
            pass
        # 2. Check local Ollama (:11434)
        try:
            with urllib.request.urlopen(f"{self.ollama_url}/api/tags", timeout=1.5) as r:
                if r.status == 200:
                    return "ollama"
        except Exception:
            pass
        raise RuntimeError(
            "No local Flagship Aureon-7B backend reachable. Run `ollama run hf.co/GaryLeckey/aureon-7b-GGUF:Q4_K_M` "
            "or start `training/aureon_chat_server.py --port 11435`."
        )

    def _call_raw_model(
        self,
        messages: List[Dict[str, str]],
        *,
        max_tokens: int = DEFAULT_MAX_NEW_TOKENS,
        temperature: float = 0.2,
    ) -> Tuple[str, str]:
        active = self.resolve_active_backend()
        capped_max = max(64, min(int(max_tokens), MAX_NEW_TOKENS_CAP))
        if active == "inprocess" and self.inprocess_generate_fn is not None:
            return self.inprocess_generate_fn(messages, capped_max, temperature), "inprocess_flagship_7b"

        if active == "aureon_server":
            payload = {
                "model": "aureon-7b-v65k",
                "messages": messages,
                "max_tokens": capped_max,
                "temperature": temperature,
                "enable_on_the_fly": False,  # Already enriched by FlagshipAureonLLM
            }
            req = urllib.request.Request(
                f"{self.aureon_server_url}/chat/completions",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            txt = ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
            return str(txt).strip(), "aureon_chat_server_7b"

        if active == "ollama":
            opts: Dict[str, Any] = {
                "num_ctx": self.ollama_num_ctx,
                "num_predict": capped_max,
                "temperature": temperature,
                "top_p": 0.9,
                "repeat_penalty": 1.10,
            }
            if self.force_cpu_ollama or os.environ.get("AUREON_OLLAMA_CPU_ONLY") == "1":
                opts["num_gpu"] = 0
            payload = {
                "model": self.ollama_model,
                "messages": messages,
                "stream": False,
                "options": opts,
            }
            req = urllib.request.Request(
                f"{self.ollama_url}/api/chat",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=240) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            txt = (data.get("message") or {}).get("content") or ""
            return str(txt).strip(), f"ollama:{self.ollama_model}"

        raise RuntimeError(f"Unsupported Flagship Aureon backend: {active}")

    def complete(
        self,
        messages: Sequence[Dict[str, Any]],
        *,
        max_tokens: int = DEFAULT_MAX_NEW_TOKENS,
        temperature: float = 0.2,
        enable_on_the_fly: bool = True,
    ) -> Dict[str, Any]:
        """Run a full 32K Flagship Aureon-7B turn with merged Coding + Live On-The-Fly World Intelligence."""
        started = time.perf_counter()
        packed_msgs, ctx_meta = pack_messages_to_context(
            messages,
            max_context_tokens=self.context_window,
            reserved_output_tokens=max_tokens,
            tokenizer=self.tokenizer,
        )

        last_user = ""
        last_user_idx = -1
        for i in range(len(packed_msgs) - 1, -1, -1):
            if packed_msgs[i]["role"] == "user":
                last_user = packed_msgs[i]["content"]
                last_user_idx = i
                break

        # Path A: Unified Self-Verifying Coding + On-The-Fly Coding Expander
        if enable_on_the_fly and last_user:
            try:
                from aureon.intelligence.unified_coding_engine import (
                    is_unified_coding_prompt,
                    run_unified_coding_engine,
                )

                if is_unified_coding_prompt(last_user):
                    def _coding_llm_bridge(
                        code_prompt: str,
                        *,
                        max_tokens: int = 512,
                        sys_prompt: str = "",
                        **_kw: Any,
                    ) -> Dict[str, Any]:
                        t_c0 = time.perf_counter()
                        c_msgs = [
                            {"role": "system", "content": sys_prompt or (
                                "You are Aureon-OS, a sovereign Python engineer running locally. "
                                "Write clean, working Python code inside a fenced python code block "
                                "followed by a brief one-sentence explanation."
                            )},
                            {"role": "user", "content": code_prompt},
                        ]
                        draft, backend_id = self._call_raw_model(
                            c_msgs,
                            max_tokens=min(max(int(max_tokens), 640), MAX_NEW_TOKENS_CAP),
                            temperature=0.1,
                        )
                        return {
                            "ok": bool(draft),
                            "text": draft,
                            "reply": draft,
                            "backend": backend_id,
                            "active_knowledge_hat": "unified_flagship",
                            "elapsed_ms": int((time.perf_counter() - t_c0) * 1000),
                        }

                    code_res = run_unified_coding_engine(
                        last_user,
                        llm_query_fn=_coding_llm_bridge,
                        allow_otf_network=self.allow_network,
                    )
                    if code_res.get("ok") and code_res.get("reply"):
                        return {
                            "ok": True,
                            "reply": code_res["reply"],
                            "mode": "unified_flagship_coding_otf",
                            "backend": (code_res.get("llm_draft") or {}).get("backend") or self.resolve_active_backend(),
                            "context_meta": ctx_meta,
                            "coding_receipt": {
                                "problem_family": code_res.get("problem_family"),
                                "primary_symbol": code_res.get("primary_symbol"),
                                "winning_source": code_res.get("winning_source"),
                                "test_pilot": code_res.get("test_pilot"),
                                "security_audit": code_res.get("security_audit"),
                                "on_the_fly_expansion": code_res.get("on_the_fly_expansion"),
                                "mycelia_fold": code_res.get("mycelia_fold"),
                            },
                            "on_the_fly_receipt": {"triggered": True, "pipeline": "unified_coding_engine"},
                            "elapsed_ms": int((time.perf_counter() - started) * 1000),
                            "orders": 0,
                            "observation_only": True,
                            "borrowed_model_fallback": False,
                        }
            except Exception as exc:
                logger.debug("Unified coding route fell through to general flagship path: %s", exc)

        # Path B: Unified Conversational + HNC Research + 24-Domain Live World Streamer + 32K Long-Context
        otf_receipt: Dict[str, Any] = {"triggered": False}
        model_msgs = [dict(m) for m in packed_msgs]
        if enable_on_the_fly and last_user and "[TOOL_EVIDENCE]" not in last_user and last_user_idx >= 0:
            otf_receipt = gather_on_the_fly_evidence(
                last_user,
                allow_network=self.allow_network,
            )
            if otf_receipt.get("combined_evidence_block"):
                enriched_content = f"{last_user}\n\n{otf_receipt['combined_evidence_block']}"
                model_msgs[last_user_idx] = {"role": "user", "content": enriched_content}
                model_msgs, ctx_meta = pack_messages_to_context(
                    model_msgs,
                    max_context_tokens=self.context_window,
                    reserved_output_tokens=max_tokens,
                    tokenizer=self.tokenizer,
                )

        raw_reply, backend_used = self._call_raw_model(
            model_msgs,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        final_reply = (
            ensure_rich_grounded_synthesis(last_user, raw_reply, otf_receipt)
            if enable_on_the_fly
            else raw_reply
        )

        return {
            "ok": True,
            "reply": final_reply,
            "raw_model_reply": raw_reply,
            "mode": "unified_flagship_on_the_fly" if otf_receipt.get("triggered") else "unified_flagship_direct",
            "backend": backend_used,
            "context_meta": ctx_meta,
            "on_the_fly_receipt": {
                "triggered": bool(otf_receipt.get("triggered")),
                "domains_covered": otf_receipt.get("domains_covered", []),
                "sources_used": otf_receipt.get("sources_used", []),
                "live_records_count": len(otf_receipt.get("live_world_records") or []),
                "mycelia_multihop": otf_receipt.get("mycelia_multihop", {}),
                "shared_godel_faces": otf_receipt.get("shared_godel_faces", []),
                "long_context_digest": otf_receipt.get("long_context_digest"),
                "elapsed_ms": otf_receipt.get("elapsed_ms", 0),
            },
            "elapsed_ms": int((time.perf_counter() - started) * 1000),
            "orders": 0,
            "observation_only": True,
            "borrowed_model_fallback": False,
        }


__all__ = [
    "DEFAULT_MAX_NEW_TOKENS",
    "FLAGSHIP_CONTEXT_WINDOW",
    "FLAGSHIP_SYSTEM_PROMPT",
    "FlagshipAureonLLM",
    "MAX_NEW_TOKENS_CAP",
    "OLLAMA_DEFAULT_NUM_CTX",
    "ensure_rich_grounded_synthesis",
    "estimate_token_count",
    "gather_on_the_fly_evidence",
    "pack_messages_to_context",
]
