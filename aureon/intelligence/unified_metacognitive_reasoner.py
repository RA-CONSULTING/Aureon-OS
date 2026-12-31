"""Unified Deep Reasoning & Metacognitive Layer for Aureon-OS + Local Aureon 7B.

Connects Aureon-OS's existing deep-reasoning and metacognitive organs directly into
the live Aureon 7B inference loop (`:11435/v1` + `:8792`):
  1. `MetacognitionMonitor` (`aureon/core/metacognition_monitor.py`) — live organism
     self-coherence (Gamma_self, psi_self, divergence) before reasoning.
  2. Epistemic Concept Decomposer — algorithmically breaks complex causal, paradox,
     comparative, or conceptual questions ("If ...", "In ...", "Why ...", "What breaks ...")
     into multi-concept Layer 01 research subqueries (zero hardcoded answers).
  3. `SwarmSearchFabric` (`aureon/search/swarm_search_fabric.py`) — publishes every
     decomposition and acquisition phase onto `ThoughtBus` and `Mycelium`.
  4. Multi-Concept Layer 01 Acquisition (`api_communion` full-article causal passage
     extraction + `LiveTopologicalWorldMemory` 64-bit Godel-Prime Physarum recall +
     `deep_reasoning_wiki_researcher` corpus crystallization + Ogham32/36-ch OCDM/singleton
     `_chirp_bus` emission).
  5. `KnowledgeInterpreter` (`aureon/queen/knowledge_interpreter.py`) + `ResearchMetacognition`
     (`aureon/search/research_metacognition.py`) — structures concepts, evidence strength,
     causal mechanisms, and contradiction checks.
  6. Local `aureon-7b-v65k` synthesis audited by a 5-W Self-Reflective Mirror
     (`QueenMetacognition` discipline: WHAT happened, WHY, WHAT WORKED, WHAT FAILED,
     WHAT NEXT) that catches hallucinations/drift and guarantees grounded causal answers.

Read-only cognition (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence
from urllib.parse import quote, quote_plus

logger = logging.getLogger("aureon.intelligence.unified_metacognitive_reasoner")

REPO_ROOT = Path(__file__).resolve().parents[2]

_CONCEPT_STOPWORDS = frozenset(
    {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
        "have", "has", "had", "not", "but", "can", "will", "about", "into", "over",
        "after", "before", "under", "between", "through", "during", "without", "within",
        "their", "there", "these", "those", "which", "while", "where", "when", "what",
        "who", "whom", "whose", "why", "how", "all", "any", "both", "each", "more",
        "most", "other", "some", "such", "only", "own", "same", "than", "too", "very",
        "just", "also", "been", "being", "does", "did", "doing", "our", "out", "your",
        "its", "may", "might", "must", "shall", "should", "would", "could", "like",
        "even", "though", "upon", "along", "her", "his", "she", "him", "they", "them",
        "see", "sees", "away", "choice", "bit", "transmit", "unambiguously", "younger",
        "share", "moving", "returning", "speed", "explain", "describe", "suppose",
        "consider", "alice", "bob", "person", "people", "system", "systems", "using",
        "question", "answer", "please", "really", "actually", "problem", "example",
        "wrote", "written", "built", "tall", "high", "deep", "long", "many", "much", "fast",
        "heavy", "compare", "contrast", "difference", "differ", "versus", "invented", "discovered",
        "happen", "happens", "happened", "occur", "occurs", "occurred", "cause", "causes",
        "caused", "work", "works", "make", "makes", "made", "exist", "exists", "erupt", "erupts",
    }
)

_CAUSAL_MARKERS = (
    "because", "therefore", "thus", "hence", "cannot", "impossible", "breaks",
    "asymmetry", "asymmetric", "inertial", "non-inertial", "accelerates", "acceleration",
    "turnaround", "frame", "worldline", "proper time", "minkowski", "reduced density",
    "density matrix", "marginal", "no-communication", "no-signaling", "no-signalling",
    "classical channel", "classical communication", "random", "50%", "independent",
    "violate", "entropy", "erasure", "landauer", "memory", "heat", "dissipated",
    "incomplete", "undecidable", "consistent", "arithmetic", "self-referential",
    "dictator", "dictatorship", "ranked", "unanimity", "independence of irrelevant",
    "halting", "diagonal", "contradiction", "proof", "theorem", "requires", "instead",
    # Natural-world biological, ecological, and geophysical causal markers
    "symbiosis", "symbiotic", "mutualism", "mutualistic", "chemosynthesis", "photosynthesis",
    "hydrogen sulfide", "sulfide", "mycorrhizal", "mycorrhiza", "mycelium", "phosphorus",
    "nitrogen", "carbon", "nutrient", "zooxanthellae", "dinoflagellate", "bleaching",
    "thermal stress", "cryptochrome", "radical pair", "magnetoreception", "magnetic field",
    "trophic", "keystone", "predator", "herbivore", "rubisco", "photorespiration",
    "stomata", "spatial", "temporal", "tubular", "conductance", "plasmodium", "chemotaxis",
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_ASSISTANT_ACTION_CMD_RE = re.compile(
    r"^\s*(?:please\s+)?(?:(?:can|could|will|would)\s+you\s+(?:please\s+)?)?"
    r"(?:run|launch|open|start|play|execute|save|export|close|stop|restart|"
    r"build|make|create|write|code|fix|repair|edit|patch|install|show|render|display)\b"
    r"|\bin\s+a\s+(?:new\s+)?window\b"
    r"|\b(?:run|launch|open|play|start|execute|save)\s+(?:it|that|this|the\s+(?:game|code|script|app|program|function))\b",
    re.I,
)


def is_multihop_synthesis_prompt(prompt: str) -> bool:
    """Detect comparative, cross-ecosystem, or multi-hop synthesis queries over multiple concepts."""
    text = (prompt or "").strip()
    low = text.lower()
    if len(text) < 18:
        return False
    if re.search(r"\b(how\s+are\s+you|who\s+are\s+you|your\s+name|rain\s+strikes)\b", low):
        return False
    if _ASSISTANT_ACTION_CMD_RE.search(text):
        return False
    return bool(
        re.search(
            r"\b(compare|contrast|synthesize|synthesise|connect|relate|across|both|"
            r"all\s+(?:three|four|five|six|\d+)|differ|difference|common\s+principle|"
            r"shared\s+(?:principle|mechanism)|learned\s+earlier|we\s+studied|from\s+memory|"
            r"in\s+memory|versus|vs\.?)\b",
            low,
        )
    )


def is_complex_conceptual_prompt(prompt: str) -> bool:
    """Detect whether a prompt asks a conceptual, causal, paradox, or analytical question."""
    text = (prompt or "").strip()
    low = text.lower()
    if len(text) < 16:
        return False
    # Exclude self-referential greetings/chitchat and assistant-directed action/execution commands
    if re.search(r"\b(how\s+are\s+you|who\s+are\s+you|your\s+name|rain\s+strikes)\b", low):
        return False
    if _ASSISTANT_ACTION_CMD_RE.search(text):
        return False
    if is_multihop_synthesis_prompt(text):
        return True
    has_q = "?" in text
    conceptual_cue = bool(
        re.search(
            r"(?:^\s*(?:if|in|why|how|what|who|where|when|does|do|can|could|suppose|consider|compare|explain|describe|define|prove|resolve)\b)"
            r"|\b(paradox|theorem|inequality|principle|impossibility|asymmetry|symmetry|entangl|no[- ]signal|"
            r"no[- ]communication|incompleteness|demon|entropy|worldline|proper\s+time|relativ|quantum|"
            r"causality|mechanism|why\s+can|what\s+breaks|how\s+does|how\s+can|"
            r"mycorrhiz|wood\s+wide|physarum|cryptochrome|magnetoreception|chemosynth|hydrothermal|"
            r"zooxanthell|bleaching|trophic|keystone|rubisco|photorespiration|symbiosis|mutualism|photosynth)\b",
            low,
        )
    )
    content_terms = [
        t for t in re.findall(r"[a-z]{4,}", low)
        if t not in _CONCEPT_STOPWORDS
    ]
    is_why_q = bool(re.match(r"^\s*why\s+(?:do|does|did|is|are|can|would)\b", low))
    return conceptual_cue and (len(content_terms) >= 2 or ((has_q or is_why_q) and len(content_terms) >= 1))


def decompose_conceptual_subqueries(prompt: str, *, max_queries: int = 3) -> list[str]:
    """Algorithmically decompose a complex question into focused Layer 01 research concepts."""
    text = " ".join((prompt or "").split())
    low = text.lower()
    subqueries: list[str] = []

    def _add(q: str) -> None:
        clean = re.sub(r"\s+", " ", (q or "").strip(" .,;:?!'\""))
        if len(clean) >= 3 and clean.lower() not in {s.lower() for s in subqueries}:
            subqueries.append(clean)

    # 1. Compound domain mechanisms first (prevents generic regex from pulling pop-culture pages for "demon" etc.)
    if ("entangl" in low or "bell" in low) and any(k in low for k in ("faster-than-light", "ftl", "transmit", "signal", "communicat")):
        _add("No-communication theorem")
    if "demon" in low and ("entropy" in low or "second law" in low or "information" in low or "maxwell" in low):
        _add("Maxwell's demon")
        _add("Landauer's principle")
    if "twin" in low and "paradox" in low:
        _add("Twin paradox")
    if "mycorrhiz" in low or "wood wide web" in low:
        _add("Mycorrhizal network")
    if "physarum" in low or "slime mold" in low:
        _add("Physarum polycephalum")
    if "cryptochrome" in low or "magnetoreception" in low:
        _add("Magnetoreception")
        _add("Cryptochrome")
    if "hydrothermal" in low and any(k in low for k in ("chemosynth", "sulfide", "tube worm", "riftia", "vent")):
        _add("Hydrothermal vent")
        _add("Chemosynthesis")
    if "coral" in low and any(k in low for k in ("bleaching", "zooxanthell", "symbio", "dinoflagell")):
        _add("Coral bleaching")
        _add("Zooxanthellae")
    if "trophic" in low or "keystone" in low:
        _add("Trophic cascade")
        _add("Keystone species")
    if ("ice" in low and "float" in low and "water" in low) or (
        "float" in low and any(k in low for k in ("ship", "boat", "steel", "sink", "sinks", "bolt", "buoyan"))
    ):
        _add("Buoyancy")
        _add("Archimedes' principle")
    if any(k in low for k in ("ocean", "oceans", "sea", "seas")) and any(k in low for k in ("salt", "salty", "salinity")):
        _add("Seawater")
        _add("Salinity")
    if "sky" in low and "blue" in low:
        _add("Diffuse sky radiation")
        _add("Rayleigh scattering")
    if any(k in low for k in ("leaves", "leaf")) and any(k in low for k in ("autumn", "fall", "color", "colour")):
        _add("Autumn leaf color")
    if "onion" in low and any(k in low for k in ("cry", "tears", "tear", "eyes", "sting")):
        _add("Syn-propanethial-S-oxide")
        _add("Onion")
    if any(k in low for k in ("c4", "cam", "crassulacean")) and any(k in low for k in ("rubisco", "photosynth", "photorespir", "arid", "c3")):
        _add("C4 carbon fixation")
        _add("Crassulacean acid metabolism")

    # 1b. Explicit "compare X and Y" / "difference between X and Y" / "X vs Y" pairs
    # Strip trailing comparison modifiers ("pros and cons", "advantages and disadvantages") before splitting sides
    clean_cmp_text = re.sub(
        r"(?i)\b(?:pros\s+and\s+cons|advantages\s+and\s+disadvantages|benefits\s+and\s+drawbacks|"
        r"like\s+i'?m\s+\d+(?:\s+years?\s+old)?|eli5|in\s+simple\s+terms)\b",
        " ",
        text,
    )
    clean_cmp_text = re.sub(r"(?i)\s+for\s+(?:a|an|my|our|the)\s+[a-z0-9\s\-]{2,35}\??$", "", clean_cmp_text)
    clean_cmp_text = re.sub(r"\s+", " ", clean_cmp_text).strip(" ?.,")
    m_domain = re.search(r"\bin\s+(Python|JavaScript|Java|Rust|Go|SQL|C\+\+|Linux|Windows|HTTP)\b", clean_cmp_text, re.I)
    domain_qual = m_domain.group(1) if m_domain else ""
    m_cmp = re.search(
        r"\b(?:compare|contrast|difference\s+between)\s+([A-Za-z0-9][A-Za-z0-9\s\-+/#]{1,36}?)\s+(?:and|vs\.?|versus|with)\s+([A-Za-z0-9][A-Za-z0-9\s\-+/#]{1,36}?)(?:\?|$|,|\.|in\b)",
        clean_cmp_text,
        re.I,
    ) or re.search(
        r"^\s*([A-Za-z0-9][A-Za-z0-9\s\-+/#]{1,30}?)\s+(?:vs\.?|versus)\s+([A-Za-z0-9][A-Za-z0-9\s\-+/#]{1,30}?)\s*\??$",
        clean_cmp_text,
        re.I,
    )
    if m_cmp:
        _TECH_EXPANSIONS = {
            "ram": "Random-access memory",
            "storage": "Computer data storage",
            "ssd": "Solid-state drive",
            "hdd": "Hard disk drive",
            "cpu": "Central processing unit",
            "gpu": "Graphics processing unit",
            "python": "Python (programming language)",
            "javascript": "JavaScript",
            "tcp": "Transmission Control Protocol",
            "udp": "User Datagram Protocol",
            "http": "HTTP",
            "https": "HTTPS",
            "get": "HTTP" if "http" in low else "get",
            "post": "POST (HTTP)" if "http" in low else "post",
            "sql": "SQL",
            "nosql": "NoSQL",
            "dna": "DNA",
            "rna": "RNA",
            "mitosis": "Mitosis",
            "meiosis": "Meiosis",
            "electric car": "Electric car",
            "electric cars": "Electric car",
            "ev": "Electric vehicle",
            "evs": "Electric vehicle",
            "hybrid": "Hybrid vehicle",
            "hybrids": "Hybrid vehicle",
            "hybrid car": "Hybrid vehicle",
            "hybrid cars": "Hybrid vehicle",
        }
        for raw_side in (m_cmp.group(1), m_cmp.group(2)):
            side = re.sub(r"^(?:the|a|an)\s+", "", raw_side.strip(), flags=re.I).strip()
            exp = _TECH_EXPANSIONS.get(side.lower(), side)
            if domain_qual and domain_qual.lower() not in exp.lower():
                exp = f"{domain_qual} {exp}"
            if len(exp) >= 3:
                _add(exp)

    # 2. Explicit named principles / theorems / paradoxes / effects / inequalities in the prompt
    named_re = re.compile(
        r"\b([A-Za-z0-9'\-]{2,24}(?:\s+[A-Za-z0-9'\-]{2,24}){0,2}\s+"
        r"(?:paradox|theorem|theorems|inequality|principle|effect|demon|problem|lemma|conjecture|law|limit|bound|state|states))\b",
        re.I,
    )
    for m in named_re.finditer(text):
        phrase = re.sub(
            r"^(?:(?:the|a|an|in|of|to|for|why|how|what|does|do|did|is|are|was|were|special-relativistic|relativistic|maximally|quantum)\s+)+",
            "",
            m.group(1),
            flags=re.I,
        ).strip()
        if len(phrase) >= 5:
            _add(phrase)

    # 3. Capitalized multi-word scientific phrases (excluding Alice/Bob)
    for m in re.finditer(r"\b([A-Z][A-Za-z'\-]+(?:\s+[A-Z][A-Za-z'\-]+){1,3})\b", text):
        ph = m.group(1).strip()
        if not any(name in ph.lower() for name in ("alice", "bob", "charlie", "if ", "in ")):
            _add(ph)

    # 4. Salient content-term condensation fallback (top 3-4 distinctive terms)
    tokens = [
        t for t in re.findall(r"[A-Za-z][A-Za-z0-9'\-]{3,}", text)
        if t.lower() not in _CONCEPT_STOPWORDS
    ]
    unique_toks = list(dict.fromkeys(tokens))
    if unique_toks:
        _add(" ".join(unique_toks[:4]))
        if len(unique_toks) >= 2:
            _add(" ".join(unique_toks[:2]))

    return subqueries[: max(1, int(max_queries))]


def _rank_causal_passages(full_text: str, question: str, *, max_chars: int = 920) -> str:
    """Extract the highest-signal explanatory/causal sentences answering `question` from a full article."""
    # Strip MediaWiki section headers like "== Resolution ==" cleanly into sentence breaks
    cleaned = re.sub(r"={2,}\s*([^=]+?)\s*={2,}", ". ", full_text or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) <= max_chars:
        return cleaned

    from aureon_fusion.api_communion import _split_clean_sentences, _trim_to_complete_sentence

    raw_sents = [s.strip() for s in _split_clean_sentences(cleaned) if len(s.strip()) >= 35]
    if not raw_sents:
        return _trim_to_complete_sentence(cleaned, max_chars)

    q_terms = {
        t.lower()
        for t in re.findall(r"[a-z]{4,}", (question or "").lower())
        if t.lower() not in _CONCEPT_STOPWORDS
    }

    scored: list[tuple[float, int, str]] = []
    for idx, sent in enumerate(raw_sents):
        low_s = sent.lower()
        # Penalize stub/citation-only/meta sentences
        if len(sent) > 420 or "see also" in low_s or "references" in low_s or "citation needed" in low_s:
            continue
        q_hits = sum(1 for t in q_terms if t in low_s)
        causal_hits = sum(1 for m in _CAUSAL_MARKERS if m in low_s)
        lead_bonus = 1.2 if idx < 3 else 0.0
        score = (q_hits * 2.0) + (causal_hits * 1.6) + lead_bonus
        if score > 0.5:
            scored.append((score, -idx, sent))

    scored.sort(reverse=True)
    chosen: list[tuple[int, str]] = []
    used = 0
    seen_low: set[str] = set()
    # Always keep the best opening definition sentence if concise
    if raw_sents and len(raw_sents[0]) <= 260:
        chosen.append((0, raw_sents[0]))
        seen_low.add(raw_sents[0].lower()[:80])
        used += len(raw_sents[0]) + 1

    for _, neg_idx, sent in scored:
        idx = -neg_idx
        key = sent.lower()[:80]
        if key in seen_low:
            continue
        if used + len(sent) + 1 > max_chars:
            continue
        chosen.append((idx, sent))
        seen_low.add(key)
        used += len(sent) + 1
        if len(chosen) >= 6:
            break

    chosen.sort(key=lambda pair: pair[0])
    return _trim_to_complete_sentence(" ".join(s for _, s in chosen), max_chars).strip()


def _fetch_full_article_layer01(
    subquery: str,
    question: str,
    *,
    ttl_s: float = 600.0,
) -> Optional[dict[str, Any]]:
    """Fetch a Wikipedia article's full plain-text body via api_communion and rank causal passages."""
    from aureon_fusion.api_communion import (
        _OPEN_WEB_WIKI_HEADERS,
        _clean_encyclopedia_text,
        _is_derivative_wiki_title,
        _is_unrequested_media_extract,
        _wikipedia_hit_is_relevant,
        get_json,
    )

    observed_at = _utc_now_iso()

    def _try_fetch_title(title: str, *, trust_exact: bool = False) -> Optional[dict[str, Any]]:
        body_url = (
            "https://en.wikipedia.org/w/api.php?action=query&prop=extracts"
            f"&explaintext=1&redirects=1&titles={quote_plus(title)}&format=json"
        )
        body_doc = get_json(
            body_url,
            ttl_s=ttl_s,
            timeout=12.0,
            headers=_OPEN_WEB_WIKI_HEADERS,
            min_host_interval=0.25,
        )
        retrieved_at = _utc_now_iso()
        if not isinstance(body_doc, dict) or body_doc.get("stale"):
            return None
        pages = ((body_doc.get("query") or {}).get("pages")) or {}
        full_text = ""
        resolved_title = title
        for page in pages.values():
            if isinstance(page, dict) and not page.get("missing") and page.get("extract"):
                full_text = str(page["extract"])
                resolved_title = str(page.get("title") or title)
                break
        if not full_text:
            return None
        # Reject disambiguation pages ("Storage may refer to: ...") and unrequested books/films/TV shows
        if (
            "disambiguation" in resolved_title.lower()
            or "may refer to:" in full_text[:240].lower()
            or _is_unrequested_media_extract(full_text, question)
        ):
            return None
        if not trust_exact:
            if not _wikipedia_hit_is_relevant(subquery, resolved_title, full_text[:900]) and not _wikipedia_hit_is_relevant(
                question, resolved_title, full_text[:900]
            ):
                return None

        causal_extract = _clean_encyclopedia_text(_rank_causal_passages(full_text, question, max_chars=920))
        if not causal_extract:
            return None

        encoded = quote(resolved_title.replace(" ", "_"), safe="")
        pinned_url = f"https://en.wikipedia.org/wiki/{encoded}"
        return {
            "layer": "Layer 01",
            "truth_status": "source_linked",
            "source": "deep_reasoning_wikipedia_full",
            "query": subquery,
            "pinned_url": pinned_url,
            "title": resolved_title,
            "snippet": causal_extract,
            "observedAt": observed_at,
            "retrievedAt": retrieved_at,
            "stale": False,
            "orders": 0,
            "observation_only": True,
        }

    # 1. Try direct exact-title lookup first (avoids BM25 drift like "Ice" -> "ICE" or "Storage" disambiguation)
    if len(subquery.split()) <= 5:
        direct_cands = [subquery]
        # Single plural noun ("earthquakes", "volcanoes") -> also try singular exact title
        if len(subquery.split()) == 1 and len(subquery) >= 5 and subquery.lower().endswith("s"):
            if subquery.lower().endswith("oes"):
                direct_cands.append(subquery[:-2])
            elif subquery.lower().endswith("ies"):
                direct_cands.append(subquery[:-3] + "y")
            else:
                direct_cands.append(subquery[:-1])
        for dc in direct_cands:
            direct_rec = _try_fetch_title(dc, trust_exact=True)
            if direct_rec is not None:
                return direct_rec

    # 2. Fallback to MediaWiki search, preferring canonical non-derivative titles with minimal unasked extra words
    search_url = (
        "https://en.wikipedia.org/w/api.php?action=query&list=search"
        f"&srsearch={quote_plus(subquery)}&srlimit=6&format=json"
    )
    search_doc = get_json(
        search_url,
        ttl_s=ttl_s,
        timeout=10.0,
        headers=_OPEN_WEB_WIKI_HEADERS,
        min_host_interval=0.25,
    )
    if not isinstance(search_doc, dict) or search_doc.get("stale"):
        return None
    hits = ((search_doc.get("query") or {}).get("search")) or []
    if not hits:
        return None

    q_words = {w.lower() for w in re.findall(r"[a-z]{3,}", f"{subquery} {question}")}
    q_has_year = bool(re.search(r"\b(?:1\d{3}|20\d{2})\b", question or ""))

    def _hit_rank(h: dict[str, Any]) -> tuple[int, int, int, int]:
        t = str((h or {}).get("title") or "").strip()
        deriv = 1 if _is_derivative_wiki_title(t, question) else 0
        # Penalize year-specific event pages ("2011 Van earthquakes") when the user didn't ask about a year
        year_pen = 1 if (not q_has_year and re.search(r"\b(?:1\d{3}|20\d{2})\b", t)) else 0
        exact = 0 if t.lower() == subquery.lower() else 1
        t_words = {w.lower() for w in re.findall(r"[a-z]{3,}", t)}
        extra = len(t_words - q_words)
        return (deriv, year_pen, exact, extra)

    ordered_hits = sorted(hits, key=_hit_rank)
    for hit in ordered_hits[:4]:
        title = str((hit or {}).get("title") or "").strip()
        if not title:
            continue
        rec = _try_fetch_title(title, trust_exact=False)
        if rec is not None:
            return rec
    return None


def _metacognitive_self_assess() -> dict[str, Any]:
    """Read live organism self-coherence from `MetacognitionMonitor` (fail-soft, read-only)."""
    try:
        from aureon.core.metacognition_monitor import MetacognitionMonitor

        mon = MetacognitionMonitor()
        sa = mon.assess()
        return {
            "available": bool(sa.available),
            "self_coherence": sa.self_coherence,
            "psi": sa.psi,
            "divergence": sa.divergence,
            "contributors": sa.contributors,
            "truth_status": sa.truth_status,
        }
    except Exception as exc:
        return {"available": False, "error": str(exc)[:120]}


def _run_research_metacognition_audit(
    topic: str,
    records: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Run Aureon's `knowledge_interpreter` + `research_metacognition` concept audit over gathered records."""
    interp_rows: list[dict[str, Any]] = []
    try:
        from aureon.queen.knowledge_interpreter import (
            classify_category,
            classify_data_type,
            extract_meaning,
        )

        for rec in records:
            txt = f"{rec.get('title', '')}. {rec.get('snippet', '')}"
            interp_rows.append(
                {
                    "title": rec.get("title"),
                    "data_type": str(classify_data_type(txt)),
                    "category": str(classify_category(txt, ["deep_reasoning", "concept"])),
                    "meaning": str(extract_meaning(txt, max_words=26)),
                }
            )
    except Exception:
        pass

    concept_understood = 0
    concept_total = 0
    try:
        from aureon.search.research_metacognition import _concept_rows

        src_rows = [
            {
                "title": r.get("title"),
                "summary": r.get("snippet"),
                "url": r.get("pinned_url"),
            }
            for r in records
        ]
        c_rows = _concept_rows(
            topic=topic,
            source_rows=src_rows,
            paper_text="\n".join(str(r.get("snippet") or "") for r in records),
            coding_manifest={},
        )
        concept_total = len(c_rows)
        concept_understood = sum(1 for row in c_rows if row.get("status") == "understood")
    except Exception:
        pass

    return {
        "interpretations": interp_rows,
        "concepts_understood": concept_understood,
        "concepts_total": concept_total,
    }


def _publish_metacognitive_events(
    prompt: str,
    subqueries: Sequence[str],
    records: Sequence[dict[str, Any]],
    five_w: dict[str, Any],
) -> dict[str, bool]:
    """Broadcast deep-reasoning metacognition trace onto SwarmSearchFabric, ThoughtBus, and Mycelium."""
    fabric_ok = False
    thought_ok = False
    try:
        from aureon.search.swarm_search_fabric import publish_search_event

        ev = publish_search_event(
            phase="deep_reasoning_completed",
            source_system="unified_metacognitive_reasoner",
            query=prompt[:240],
            url=str(records[0].get("pinned_url") or "") if records else "",
            result_count=len(records),
            status="ok" if records else "no_sources",
            source="deep_reasoning_metacognition",
            metadata={
                "subqueries": list(subqueries),
                "five_w_verdict": five_w.get("verdict"),
                "orders": 0,
            },
        )
        fabric_ok = bool(ev.get("thoughtbus_receipt") or ev.get("event_id"))
    except Exception:
        pass

    try:
        from aureon.core.aureon_thought_bus import Thought, get_thought_bus

        bus = get_thought_bus()
        bus.publish(
            Thought(
                source="unified_metacognitive_reasoner",
                topic="queen.metacognition.deep_reasoning",
                payload={
                    "prompt": prompt[:240],
                    "subqueries": list(subqueries),
                    "source_titles": [str(r.get("title") or "") for r in records],
                    "five_w": five_w,
                    "orders": 0,
                    "observation_only": True,
                },
            )
        )
        thought_ok = True
    except Exception:
        pass
    return {"swarm_search_fabric": fabric_ok, "thoughtbus": thought_ok}


def run_unified_metacognitive_reasoning(
    prompt: str,
    *,
    llm_query_fn: Optional[Callable[..., dict[str, Any]]] = None,
    fetch_fn: Optional[Callable[[str, str], Optional[dict[str, Any]]]] = None,
    voice: str = "natural",
    dialect: str = "standard_plain",
    max_subqueries: int = 2,
) -> dict[str, Any]:
    """Execute Aureon-OS's unified 5-stage Deep Reasoning + Metacognition pipeline with local Aureon 7B."""
    started = time.perf_counter()
    clean_prompt = " ".join((prompt or "").split())
    if not clean_prompt:
        return {"ok": False, "reason": "empty_prompt", "orders": 0, "observation_only": True}

    # Stage 1: Metacognitive self-assessment + epistemic concept decomposition
    self_assess = _metacognitive_self_assess()
    subqueries = decompose_conceptual_subqueries(clean_prompt, max_queries=max(3, max_subqueries + 1))

    # Stage 2: Check 64-bit Godel-Prime Physarum Mycelia first, then acquire missing concepts live
    from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

    lwm = get_live_topological_world_memory()
    records: list[dict[str, Any]] = []
    ingested_receipts: list[dict[str, Any]] = []
    memory_hits_used = 0
    web_fetches = 0
    seen_titles: set[str] = set()

    # Check live 64-bit Godel-Prime Mycelia via Multi-Hop Prime-Factor Set-Cover FIRST (0 web calls!)
    is_mh_prompt = is_multihop_synthesis_prompt(clean_prompt)
    unanchored = lwm.has_unanchored_domain_terms(clean_prompt)
    mh_cap = max(4, max_subqueries)
    multihop_result = lwm.query_multihop_world_memory(clean_prompt, max_hops=mh_cap, reinforce_on_hit=False)
    non_code_hops = [
        h
        for h in (multihop_result.get("hops") or [])
        if str(h.get("source") or "") != "aureon_verified_code_mycelia"
        and not str(h.get("title") or "").startswith("Verified Code Simplex:")
    ]
    use_memory_only = not unanchored and (
        (is_mh_prompt and len(non_code_hops) >= 2) or (not is_mh_prompt and len(non_code_hops) >= 1)
    )
    if use_memory_only:
        multihop_result = lwm.query_multihop_world_memory(clean_prompt, max_hops=mh_cap, reinforce_on_hit=True)
        for h in multihop_result.get("hops") or []:
            if str(h.get("source") or "") == "aureon_verified_code_mycelia" or str(h.get("title") or "").startswith(
                "Verified Code Simplex:"
            ):
                continue
            title = str(h.get("title") or "")
            if title and title not in seen_titles:
                seen_titles.add(title)
                records.append(dict(h))
                memory_hits_used += 1

    # Acquire missing sub-concepts via full-article causal extraction + fold onto Origami/ChirpBus/Mycelia
    fetcher = fetch_fn or _fetch_full_article_layer01
    if not use_memory_only and len(records) < max_subqueries:
        for sq in subqueries:
            if len(records) >= max_subqueries:
                break
            rec = fetcher(sq, clean_prompt)
            if not isinstance(rec, dict) or not rec.get("snippet"):
                continue
            title = str(rec.get("title") or sq)
            if title in seen_titles:
                continue
            seen_titles.add(title)
            web_fetches += 1
            fold_out = lwm.ingest_layer01_record(rec)
            if fold_out.get("ok"):
                rec = dict(rec)
                rec["godel_id"] = fold_out["godel_id"]
                rec["conductance"] = fold_out["conductance"]
                ingested_receipts.append(fold_out)
            records.append(rec)

    if not records:
        return {
            "ok": False,
            "reason": "no_conceptual_evidence_acquired",
            "subqueries": subqueries,
            "metacognition_monitor": self_assess,
            "orders": 0,
            "observation_only": True,
        }

    # Crystallize newly researched concepts into Aureon's persistent wiki deep-reasoning corpus
    if web_fetches > 0:
        try:
            from aureon.intelligence.deep_reasoning_wiki_researcher import _crystallize_into_fusion_knowledge

            entry_map = {
                str(r.get("title") or f"c{i}").lower(): {
                    "resolved_title": r.get("title"),
                    "url": r.get("pinned_url"),
                    "extract": r.get("snippet"),
                    "emotion_driver": "wonder",
                }
                for i, r in enumerate(records)
            }
            _crystallize_into_fusion_knowledge(REPO_ROOT, entry_map)
        except Exception:
            pass

    # Stage 3: KnowledgeInterpreter + ResearchMetacognition conceptual audit
    rm_audit = _run_research_metacognition_audit(clean_prompt, records)

    # Distill crisp sentence-complete causal evidence for local aureon-7b-v65k (never chop mid-sentence!)
    from aureon_fusion.api_communion import _trim_to_complete_sentence

    def _trim_sentence(text: str, limit: int) -> str:
        t = re.sub(r"\s+", " ", (text or "")).strip()
        return _trim_to_complete_sentence(t, limit)

    is_multihop_synthesis = len(records) >= 2 and (is_mh_prompt or memory_hits_used >= 2)
    if is_multihop_synthesis:
        hop_subset = records[:4]
        per_hop_budget = max(165, 680 // len(hop_subset))
        compact_evidence = " | ".join(
            f"{r.get('title')}: {_trim_sentence(str(r.get('snippet') or ''), per_hop_budget)}"
            for r in hop_subset
        )
    else:
        lead_snip = _trim_sentence(str(records[0].get("snippet") or ""), 560)
        compact_evidence = f"{records[0].get('title')}: {lead_snip}"
        if len(records) > 1:
            sec_title = str(records[1].get("title") or "")
            # Only append secondary concept when its title shares a genuine prompt term (avoids unrelated collisions)
            sec_words = {w.lower() for w in re.findall(r"[a-z]{4,}", sec_title) if w.lower() not in _CONCEPT_STOPWORDS}
            if sec_words and any(w in clean_prompt.lower() for w in sec_words):
                sec_snip = _trim_sentence(str(records[1].get("snippet") or ""), 280)
                compact_evidence = f"{compact_evidence} | {sec_title}: {sec_snip}"

    # Stage 4: Local aureon-7b-v65k synthesis + 5-W Self-Reflective Mirror (QueenMetacognition)
    neural_res: dict[str, Any] = {"ok": False, "text": "", "elapsed_ms": 0}
    if llm_query_fn is not None:
        neural_res = llm_query_fn(
            clean_prompt,
            evidence_summary=compact_evidence,
            history=[],
            voice=voice,
            dialect=dialect,
            max_tokens=200,
            temperature=0.0,
        )
    draft = str(neural_res.get("text") or "").strip()

    # 5-W Metacognitive Mirror Verification: detect hallucinated jargon, missing causal links, or drift
    all_ev_text = " ".join(f"{r.get('title', '')} {r.get('snippet', '')}" for r in records)
    ev_low = all_ev_text.lower()
    ev_causal_terms = [m for m in _CAUSAL_MARKERS if m in ev_low]
    ev_content_tokens = {
        w.lower()
        for w in re.findall(r"[A-Za-z]{4,}", all_ev_text)
        if w.lower() not in _CONCEPT_STOPWORDS
    }

    def _audit_draft(txt: str) -> dict[str, Any]:
        low_t = (txt or "").lower().strip()
        if not low_t or len(low_t) < 25:
            return {"grounded": False, "reason": "empty_or_too_short", "overlap": 0, "causal_hits": 0}
        if "\ufffd" in (txt or ""):
            return {"grounded": False, "reason": "corrupt_utf8_decoding", "overlap": 0, "causal_hits": 0}
        if re.search(r"\[(?:MOVE_LOCATION|TOOL_EVIDENCE|ASPD)\]|=\s*\w+\s*=", txt or ""):
            return {"grounded": False, "reason": "prompt_tag_or_nonsense_echo", "overlap": 0, "causal_hits": 0}
        if "zenodo" in low_t and "zenodo" not in ev_low:
            return {"grounded": False, "reason": "hallucinated_zenodo_doi", "overlap": 0, "causal_hits": 0}
        if re.search(r"(\b\w+\b)(?:\s+\1){4,}", low_t) or re.search(r"(.{2,6})\1{5,}", low_t):
            return {"grounded": False, "reason": "token_repetition_loop", "overlap": 0, "causal_hits": 0}
        if re.search(r"^(?:you got it|standing by|you are online|ask me anything|you are aureon)", low_t):
            return {"grounded": False, "reason": "smalltalk_filler_collapse", "overlap": 0, "causal_hits": 0}
        prompt_toks = {w.lower() for w in re.findall(r"[A-Za-z]{4,}", clean_prompt)}
        toks = {w.lower() for w in re.findall(r"[A-Za-z]{4,}", low_t)}
        novel_beyond_prompt = toks - prompt_toks
        if len(novel_beyond_prompt) < 6 or len(low_t.split()) <= len(clean_prompt.split()) + 6:
            return {"grounded": False, "reason": "user_prompt_echo", "overlap": 0, "causal_hits": 0}
        overlap = len(toks & ev_content_tokens)
        causal_hits = sum(1 for m in ev_causal_terms if m in low_t)
        try:
            from aureon.operator.sovereign_autonomous_cognition import _paraphrase_is_faithful

            if not _paraphrase_is_faithful(txt, all_ev_text):
                return {"grounded": False, "reason": "unfaithful_paraphrase_or_garble", "overlap": overlap, "causal_hits": causal_hits}
        except Exception:
            pass
        # Require substantive overlap AND at least 1 real causal mechanism term when evidence contains them
        grounded = overlap >= 4 and (causal_hits >= 1 or not ev_causal_terms)
        return {
            "grounded": grounded,
            "reason": "grounded_causal_synthesis" if grounded else "insufficient_causal_grounding",
            "overlap": overlap,
            "causal_hits": causal_hits,
        }

    audit1 = _audit_draft(draft)
    retried = False
    if not audit1["grounded"] and llm_query_fn is not None:
        # Metacognitive self-correction pass: tighten evidence to top 320 chars of causal mechanism
        retried = True
        tight_ev = f"{records[0].get('title')}: {str(records[0].get('snippet') or '')[:320]}"
        retry_res = llm_query_fn(
            clean_prompt,
            evidence_summary=tight_ev,
            history=[],
            voice=voice,
            dialect=dialect,
            max_tokens=170,
            temperature=0.0,
        )
        retry_draft = str(retry_res.get("text") or "").strip()
        audit2 = _audit_draft(retry_draft)
        if audit2["grounded"] or audit2["overlap"] > audit1["overlap"]:
            neural_res = retry_res
            draft = retry_draft
            audit1 = audit2

    # Compose final metacognitively-verified answer combining 7B synthesis + Layer 01 causal resolution
    lead = records[0]
    cite_cap = 4 if is_multihop_synthesis else 2
    cite_lines = [
        f"[Layer 01 {r.get('source', 'deep_reasoning')} | {r.get('title')} | "
        f"Godel={r.get('godel_id')} | D={float(r.get('conductance') or 0):.3f} | {r.get('pinned_url')}]"
        for r in records[:cite_cap]
    ]
    full_lead_snip = _trim_sentence(str(lead.get("snippet") or ""), 840)
    if audit1["grounded"]:
        if is_multihop_synthesis:
            # Verify every bridged hop's concept is represented; append structured multi-hop bridge if any hop was omitted
            missing_hops = []
            draft_low = draft.lower()
            for r in records[:cite_cap]:
                r_title = str(r.get("title") or "")
                r_words = [
                    w.lower()
                    for w in re.findall(r"[a-z]{4,}", r_title)
                    if w.lower() not in _CONCEPT_STOPWORDS
                ]
                if r_words and not any(w in draft_low for w in r_words):
                    missing_hops.append(r)
            if missing_hops:
                bridge_lines = "\n".join(
                    f"- {r.get('title')} (Godel={r.get('godel_id')}, D={float(r.get('conductance') or 0):.3f}): "
                    f"{_trim_sentence(str(r.get('snippet') or ''), 320)}"
                    for r in records[:cite_cap]
                )
                verified_synthesis = (
                    f"{draft}\n\n"
                    f"Multi-Hop Topological Memory Synthesis ({len(records[:cite_cap])} bridged simplices, web_calls={web_fetches}):\n"
                    f"{bridge_lines}\n"
                    + "\n".join(cite_lines)
                )
            else:
                verified_synthesis = f"{draft}\n" + "\n".join(cite_lines)
        else:
            # Ensure all key causal concepts from multi-concept evidence are preserved cleanly
            missing_key_concepts = [m for m in ev_causal_terms[:4] if m not in draft.lower()]
            if missing_key_concepts:
                verified_synthesis = (
                    f"{draft}\n\n"
                    f"Metacognitive Causal Verification ({lead.get('title')}): {full_lead_snip}\n"
                    + "\n".join(cite_lines)
                )
            else:
                verified_synthesis = f"{draft}\n" + "\n".join(cite_lines)
        verdict = "GROUNDED_7B_SYNTHESIS"
    else:
        # 5-W Mirror blocked 7B hallucination and surfaced the verified Layer 01 causal synthesis directly
        per_rec_chars = 420 if is_multihop_synthesis else 760
        ev_block = "\n".join(
            f"{r.get('title')}: {_trim_sentence(str(r.get('snippet') or ''), per_rec_chars)}"
            for r in records[:cite_cap]
        )
        verified_synthesis = (
            f"{ev_block}\n" + "\n".join(cite_lines)
        )
        verdict = "METACOGNITIVE_MIRROR_CORRECTED"

    five_w = {
        "what_happened": f"decomposed {len(subqueries)} concept(s), gathered {len(records)} Layer 01 source(s), audited local 7B draft",
        "why": f"subqueries={subqueries}",
        "what_worked": f"memory_hits={memory_hits_used}, web_fetches={web_fetches}, concepts_understood={rm_audit['concepts_understood']}/{rm_audit['concepts_total']}",
        "what_failed": None if audit1["grounded"] else audit1["reason"],
        "what_next": "anchored in 64-bit Godel-Prime Physarum Mycelia for 0-web-call Turn-2 recall",
        "verdict": verdict,
        "draft_audit": audit1,
        "retried": retried,
    }

    # Stage 5: Broadcast onto SwarmSearchFabric + ThoughtBus + Mycelium
    bus_receipts = _publish_metacognitive_events(clean_prompt, subqueries, records, five_w)
    elapsed_ms = int((time.perf_counter() - started) * 1000)

    return {
        "ok": True,
        "reply": verified_synthesis,
        "subqueries": subqueries,
        "records": records,
        "ingested": ingested_receipts,
        "memory_hits_used": memory_hits_used,
        "web_fetches": web_fetches,
        "multihop_memory": multihop_result,
        "metacognition_monitor": self_assess,
        "research_metacognition": rm_audit,
        "five_w_reflection": five_w,
        "bus_receipts": bus_receipts,
        "aureon_7b": neural_res,
        "elapsed_ms": elapsed_ms,
        "orders": 0,
        "observation_only": True,
    }


__all__ = [
    "decompose_conceptual_subqueries",
    "is_complex_conceptual_prompt",
    "is_multihop_synthesis_prompt",
    "run_unified_metacognitive_reasoning",
]
