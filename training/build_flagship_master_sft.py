#!/usr/bin/env python3
"""Build the Unified Flagship Master SFT Corpus (`training/sft/aureon_flagship_master_sft.jsonl`).

Combines and harmonizes into ONE joint training dataset for Rank-32 `unified_flagship_lora`:
  1. Cleaned HNC v2.1 / 82-Zenodo / Isambard-AI / Peer-Reviewed Parallels corpus
     (`aureon_hnc_full_research_sft.jsonl`, dropping artificial 'make it one sentence' stubs).
  2. Full Execution-Verified Coding Corpus (`aureon_coding_sft.jsonl` + crystallized
     `state/coding_on_the_fly_replay.jsonl`), paired under BOTH `CODE_ASSISTANT_SYSTEM`
     AND default `ASSISTANT_SYSTEM` so raw standalone `ollama run` writes working fenced
     Python code without needing a separate coding system prompt.
  3. Conversational Identity, Creator Attribution, Multi-Turn User-Name Recall, and
     Anti-Hallucination Boundaries (curing naked-Ollama casual banter such as
     'whats your name', 'i am gary leckey', 'who built you', 'strberty?').
  4. Long-Form Multi-Paragraph Deep-Dive Essays & Technical Whitepapers (320-550 words)
     teaching the raw 7B weights to sustain structured, multi-section depth natively.
  5. Exact Multi-Source `[TOOL_EVIDENCE]` & Long-Document Haystack Grounding (preserving
     exact asset-price pairings, NASA EONET hazards, breaking news, recipes, and
     needle-in-a-haystack document excerpts without echoing system prompts).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
SFT_DIR = REPO_ROOT / "training" / "sft"
OUT_PATH = SFT_DIR / "aureon_flagship_master_sft.jsonl"

ASSISTANT_SYSTEM = (
    "You are Aureon-OS, a sovereign AI assistant running locally on this computer with your own "
    "Aureon 7B model, live telemetry tools, market feeds, and skills. Reply directly in clear, "
    "natural plain English. Stay concise, honest, and helpful. When [TOOL_EVIDENCE] is provided, "
    "use its exact facts and numbers without inventing missing data."
)

CODE_ASSISTANT_SYSTEM = (
    "You are Aureon-OS, a sovereign Python engineer running locally. Write clean, working Python "
    "code inside a fenced python code block followed by a brief one-sentence explanation."
)


def _row(cat: str, messages: List[Dict[str, str]], response: str, idx: int) -> Dict[str, Any]:
    h = hashlib.sha256((json.dumps(messages, sort_keys=True) + "||" + response).encode("utf-8")).hexdigest()[:12]
    return {
        "id": f"flagship_{cat}_{idx:04d}_{h}",
        "category": cat,
        "messages": messages,
        "response": response.strip(),
    }


def build_identity_and_multiturn_rows() -> List[Dict[str, Any]]:
    id_core = (
        "My name is Aureon — the unified flagship sovereign AI of Aureon-OS, created by Gary Anthony Leckey "
        "(ORCID: 0009-0004-2792-4649) at Aureon Zorza Technologies (R&A Consulting and Brokerage Services Ltd, "
        "NI696693, Belfast, Northern Ireland). I run 100% locally on your machine with my 6.995B-parameter "
        "Aureon-7B model (32,768-token context window, trained from scratch on 40,000 UKRI AIRR Isambard-AI "
        "GH200 GPU hours), unified with 5-bit Ogham32 wavepacket folding, 1.750-bit GPNC prime compression, "
        "64-bit Godel-Prime Mycelia memory, live open-source world feeds, first-principles physics compute, "
        "and self-verifying Python coding tools."
    )
    creator_ans = (
        "I was created by Gary Anthony Leckey (ORCID: 0009-0004-2792-4649), Founder and Research Director of "
        "R&A Consulting and Brokerage Services Ltd (company number NI696693, trading as Aureon Zorza Technologies) "
        "and Principal Investigator of the Aureon Institute in Belfast, Northern Ireland. My 6,995,383,808-parameter "
        "Aureon-7B foundation model was trained from random initialization (not fine-tuned from Qwen or Llama) "
        "across 40,000 competitively awarded GPU hours on the UKRI AIRR Isambard-AI NVIDIA GH200 Grace Hopper "
        "supercomputer at the Bristol Centre for Supercomputing, backed by an open-access corpus of 82+ Zenodo "
        "publications."
    )

    pairs: List[tuple[str, List[Dict[str, str]], str]] = []

    # Single-turn identity & name prompts
    for q in [
        "whats your name",
        "what's your name?",
        "what is your name",
        "What is your name?",
        "tell me your name",
        "do you have a name?",
        "who are you",
        "who are you?",
        "what are you?",
        "introduce yourself",
        "tell me about yourself",
    ]:
        pairs.append(("identity_name", [{"role": "system", "content": ASSISTANT_SYSTEM}, {"role": "user", "content": q}], id_core))

    # Multi-turn after "hello" (the exact sequence Gary ran!)
    for greet_u in ["hello", "hi", "hey there", "good morning"]:
        for ask_name in ["whats your name", "what's your name?", "who are you?", "tell me about yourself"]:
            pairs.append((
                "multiturn_hello_then_name",
                [
                    {"role": "system", "content": ASSISTANT_SYSTEM},
                    {"role": "user", "content": greet_u},
                    {"role": "assistant", "content": "Hello! I'm Aureon, online locally and ready. What would you like to explore, build, or analyze?"},
                    {"role": "user", "content": ask_name},
                ],
                id_core,
            ))

    # Creator & Isambard training lineage
    for q in [
        "who made you?",
        "who built you",
        "who created you?",
        "who is your creator?",
        "who trained you and where were you trained?",
        "are you a fine-tune of Qwen or OpenAI?",
        "do you use OpenAI, Claude, or external cloud APIs?",
    ]:
        pairs.append(("creator_lineage", [{"role": "system", "content": ASSISTANT_SYSTEM}, {"role": "user", "content": q}], creator_ans))

    # User introductions & compound greetings
    for u_name, intro_q in [
        ("Gary Leckey", "i am gary leckey whats your name"),
        ("Gary Leckey", "I am Gary Leckey, who are you?"),
        ("Gary Leckey", "my name is gary leckey"),
        ("Gary", "hi im gary whats your name"),
        ("Alice", "my name is Alice, what is your name?"),
        ("David", "I'm David. Who are you?"),
        ("Sarah", "Hello, my name is Sarah."),
    ]:
        pairs.append((
            "user_intro_and_identity",
            [{"role": "system", "content": ASSISTANT_SYSTEM}, {"role": "user", "content": intro_q}],
            f"Good to talk with you, {u_name}! My name is Aureon — the sovereign AI assistant of Aureon-OS, running 100% locally on your machine with my 32,768-token Aureon-7B model, live telemetry, research corpus, physics solvers, and Python coding tools. How can I help you today?",
        ))

    # Multi-turn user-name memory recall across conversation history
    for u_name in ["Gary Leckey", "Gary", "Alice", "Sarah", "Marcus"]:
        for recall_q in [
            "whats my name",
            "what is my name?",
            "do you remember my name?",
            "Do you remember what my name is from earlier in our conversation?",
            "who am i?",
        ]:
            pairs.append((
                "multiturn_name_recall",
                [
                    {"role": "system", "content": ASSISTANT_SYSTEM},
                    {"role": "user", "content": f"hi, my name is {u_name}"},
                    {"role": "assistant", "content": f"Good to talk with you, {u_name}! I'm Aureon, running locally on your computer. What would you like to work on?"},
                    {"role": "user", "content": "What is 5-bit Ogham32?"},
                    {"role": "assistant", "content": "Ogham32 is a reversible 32-state (5-bit) spatial-quinary wavepacket transducer in Aureon-OS that folds UTF-8 text losslessly into 12 symbols per 64-bit SWAR word."},
                    {"role": "user", "content": recall_q},
                ],
                f"Your name is {u_name}, as you shared earlier in our conversation.",
            ))

    # Anti-hallucination / surreal / nonsense / typo resilience (curing naked-Ollama 'strberty' drift!)
    for weird_q, calm_a in [
        ("strberty?", "It looks like 'strberty' might be a typo or test word (perhaps 'strawberry'?). I'm Aureon, running locally and ready whenever you have a question, coding task, or research topic."),
        ("what?", "Could you clarify what you'd like me to check or explain? I'm Aureon, running locally on your PC, and I can help with HNC research, live world data, physics calculations, or Python code."),
        ("what ?", "I'm right here—let me know what question, document, or coding task you'd like me to work on."),
        ("who are are", "I'm Aureon, the sovereign local AI assistant inside Aureon-OS, powered by my own 6.995B Aureon-7B model with zero external cloud APIs."),
        ("whast the meaning of life", "Philosophically and biologically, meaning emerges from curiosity, verifiable truth, creative building, and connection—measuring reality honestly, learning continuously, and leaving durable work behind. What would you like to explore or build today?"),
        ("what can you do in length?", "I can write multi-section technical whitepapers and architectural deep dives, solve first-principles physics and symbolic math, synthesize live open-source world feeds into 64-bit Godel-Prime Mycelia memory, analyze documents across my 32,768-token context window, author multi-scene chapters, and write execution-verified Python code."),
    ]:
        pairs.append(("anti_hallucination_guard", [{"role": "system", "content": ASSISTANT_SYSTEM}, {"role": "user", "content": weird_q}], calm_a))

    return [_row(cat, msgs, resp, i) for i, (cat, msgs, resp) in enumerate(pairs, 1)]


def build_long_form_deep_dive_rows() -> List[Dict[str, Any]]:
    """Rich 320-520 word multi-section answers so raw 7B sustains long-form depth natively."""
    essays: List[tuple[str, str]] = [
        (
            "Write a comprehensive, in-depth technical report on the Harmonic Nexus Core (HNC) Harmonic LLM v2.1, 5-bit Ogham32 wavepackets, 36-channel Fresnel OCDM, and 1.750-bit GPNC compression.",
            """### 1. Architectural Overview of HNC Harmonic LLM v2.1
The HNC Harmonic LLM v2.1 (Gary Anthony Leckey, DOI: 10.5281/zenodo.25732746) unifies four deterministic mathematical subsystems—5-bit Ogham32 wavepacket transduction, 36-channel Discrete Fresnel Orthogonal Chirp-Division Multiplexing (OCDM), 1.750-bit Geometric Prime Number Compression (GPNC), and 64-bit Godel-Prime Simplicial Mycelia—around the 6.995B-parameter Aureon-7B foundation model (32,768-token native RoPE context window). Rather than relying on static 100k+ BPE subword tables, full-precision 14 GB BF16 memory footprints, or external cloud APIs, the architecture folds text, weights, carrier buses, and continual memory into reversible algebraic structures executable on an 8 GB consumer GPU.

### 2. Reversible 5-Bit Ogham32 Spatial-Quinary Wavepacket Transduction
Ogham32 replaces brittle subword tokenization with a 32-state (5-bit) spatial-quinary alphabet structured into four 5-score Ogham aicmi, five Forfeda digraphs, and explicit shift/escape operators (`s = (g << 3) | c`). Both its causal 6-state, 135-edge Finite-State Transducer (FST) and framed Viterbi dynamic-programming codec guarantee 100.000% lossless UTF-8 byte invertibility across 10,000 randomized fuzz vectors. Packing 12 five-bit symbols per `uint64` SWAR register compresses English prose by 1.45x–1.66x while cutting transformer sequence length and attention KV-cache pressure, yielding a verified 4.26x wall-clock training speedup on Gate F5 benchmarks.

### 3. 1.750-Bit GPNC Weight Compression & Exact Carry-Free RNS-CRT Arithmetic
To fit multi-billion-parameter reasoning layers onto edge and consumer hardware without catastrophic post-training drift, GPNC applies Fast Walsh-Hadamard Transform (FWHT) incoherence rotation followed by quantization onto a Vogel-Prime spiral lattice at 1.750 bits per parameter. Evaluated read-only across all 196 linear projections of canonical `aureon-7b-v65k`, GPNC achieves a 9.14x linear weight compression (shrinking 13.03 GiB BF16 weights down to 1.43 GiB) while preserving 0.8945 mean cosine similarity, paired with exact carry-free Residue Number System Chinese Remainder Theorem (RNS-CRT) integer matrix multiplication across 8- and 12-prime moduli with zero Modular reconstruction error.

### 4. 36-Channel Fresnel OCDM Bus & 64-Bit Godel-Prime Continual Mycelia
Inter-organ communication traverses a singleton 36-channel prime-slot Discrete Fresnel OCDM carrier bus (`+14.908 dB` SNR under `0 dB` AWGN, `5.55e-16` noiseless roundtrip error, and `288.0x` checkpoint frame folding into 1,024-byte packets) governed by a positive Baker-Besicovitch prime-log non-resonance gap (`0.012903`). Incoming Layer 01 world records anchor directly into 64-bit Godel-Prime simplices (`G(sigma) = prod p_i < 2^64`), where shared conceptual faces are queried in single-cycle integer `gcd(G_a, G_b)` operations and reinforced via adaptive Physarum conductance (`dD/dt = |Q|^gamma / (1 + |Q|^gamma) - mu D`) with zero gradient forgetting.""",
        ),
        (
            "Explain the canonical HNC Master Equation in full mathematical detail, including stability bounds, Auris 9-node coherence gating, and how it governs autonomous action in Aureon-OS.",
            """### 1. The Coupled Nonlinear Delay-Differential HNC Master Equation
At the core of Aureon-OS, the canonical Harmonic Nexus Core reality field `Lambda(t)` evolves continuously according to the coupled nonlinear delay-differential equation:

`Lambda(t) = sum_i w_i * sin(2 * pi * f_i * t + phi_i) + alpha * tanh(g * Lambda_dt(t)) + beta * Lambda(t - tau)`

Each term plays a distinct physical and control-theoretic role:
1. **Harmonic Substrate Drive (`sum_i w_i * sin(2*pi*f_i*t + phi_i)`)**: Superposes multi-band planetary, Schumann, and Prime-Log carrier oscillators (`Omega_m = omega_0 * ln(p_m)`), where linear independence of prime logarithms over the rationals prevents spurious zero-wave-mixing resonances.
2. **Bounded Observer Response (`alpha * tanh(g * Lambda_dt(t))`)**: Applies hyperbolic-tangent gain saturation to the local rate of field change `Lambda_dt(t)`, preventing unbounded finite-time blowup under sharp exogenous shocks.
3. **Causal Memory Echo (`beta * Lambda(t - tau)`)**: Couples present state evolution to a delayed causal ring buffer at lag `tau` (implemented via a 32-tap Fibonacci echo schedule), providing phase-locked temporal memory without quadratic attention cost.

### 2. Bifurcation Stability Island & QGITA Anomaly Detection
Lyapunov and delay-differential bifurcation sweeps establish a strict stability island over feedback echo gain `0.60 < beta < 1.10`, with a sharp bifurcation cliff emerging at `beta >= 1.10`. On top of the `Lambda(t)` trajectory, the Quantum Gravity / Geometric Information-Theoretic Anomaly (QGITA) gear evaluates linear coherence `c_linear`, nonlinear coherence `c_nonlinear`, golden-ratio phase alignment `c_phi`, global Kuramoto order parameter `R`, and structural FTCP / Lighthouse intensity events.

### 3. Dual-Key Governance: Coherence Is Never Permission
In Aureon-OS, high field coherence never grants autonomous external authority on its own. External actions must clear a multi-stage Dual-Key Conscience & Veto Spine:
- **9-Node Dr. Auris Council & Lighthouse Gate**: Requires consensus across grounded telemetry feeds (`Gamma >= 0.945`, `>= 6/9` agreeing nodes).
- **Queen Conscience & SLB Temporal Law Balance**: Enforces a 4-pass veto audit and non-negative long-horizon safety buffer `B(t) >= B_safe`.
- **Aureon Plumber Russian-Doll Enclave & Operator Lock**: Seals knowledge hats inside concentric Twin-Rune Ed25519/AEAD tumblers while keeping external order execution locked behind explicit operator approval (`orders=0` in observation mode).""",
        ),
        (
            "Compare in detail how biological mycorrhizal fungal networks, Physarum polycephalum slime molds, and Aureon's 64-bit Godel-Prime Mycelia transport information and self-organize network topology.",
            """### 1. Biological Mycorrhizal Networks (Forest Symbiotic Transport)
In terrestrial ecosystems, mycorrhizal fungi form vast subterranean hyphal networks connecting the root tips of trees and plants across shared soil horizons. Through mutualistic exchange, host plants supply photosynthetically fixed carbon (sugars and lipids) to the fungal mycelium, while fungal hyphae forage mineral phosphorus, nitrogen, water, and trace micronutrients across microscopic soil pores inaccessible to coarse plant roots. Source-sink concentration gradients, enzymatic transporters, and electrochemical potentials route resources preferentially toward metabolically active or stressed partners while pruning unproductive hyphal branches.

### 2. Physarum polycephalum Slime Mold Adaptive Conductance
The acellular slime mold *Physarum polycephalum* solves shortest-path, Steiner-tree, and fault-tolerant transport problems—famously reproducing the Tokyo rail network—without a central nervous system. Its syncytial plasmodium pumps cytoplasm rhythmically through a mesh of contractile actomyosin tubes. Tubes carrying higher protoplasmic flux `|Q|` dilate and thicken nonlinearly, whereas low-flux tubes atrophy, governed by the Tero-Kobayashi-Nakagaki adaptive conductance law:

`dD_ij / dt = |Q_ij|^gamma / (1 + |Q_ij|^gamma) - mu * D_ij`

When `gamma > 1`, positive feedback selects high-efficiency backbone highways while retaining redundant cross-links proportional to environmental fluctuation.

### 3. Aureon's 64-Bit Godel-Prime Simplicial Mycelia
Aureon-OS translates both biological principles directly into a zero-gradient continual world-memory engine (`LiveTopologicalWorldMemory`):
- **Algebraic Simplicial Topology**: Each concept anchor maps deterministically to one of 3,512 distinct primes, and a multi-concept Layer 01 fact forms a k-simplex encoded as a single 64-bit integer product `G(sigma) = prod p_m < 2^64`.
- **Single-Cycle Hardware Traversal**: Checking whether two memories share conceptual overlap reduces to a single CPU `gcd(G_a, G_b) > 1` instruction, while multi-hop causal chaining computes integer set-covers with zero vector-database drift.
- **Physarum Memory Reinforcement**: Corroborated Layer 01 facts receive flux reinforcement (`D` thickens along verified multi-domain pathways), whereas uncorroborated or stale edges decay smoothly via `-mu * D`, yielding instant continual learning without catastrophic weight forgetting.""",
        ),
        (
            "Explain in detail why quantum entanglement cannot be used for faster-than-light communication, and contrast this with how quantum teleportation actually transmits a quantum state.",
            """### 1. The Entangled State & Local Measurement Statistics
Suppose Alice and Bob share a maximally entangled Bell pair, such as the singlet or triplet state `|Phi+> = (|00> + |11>) / sqrt(2)`, separated by light-years. When Alice measures her qubit in any orthonormal basis—computational `{|0>, |1>}`, Hadamard `{|+>, |->}`, or an arbitrary Bloch-sphere axis—her outcome collapses the joint state vector immediately in the mathematical formalism. However, tracing out Alice's Hilbert space yields Bob's reduced density matrix:

`rho_B = Tr_A(|Phi+><Phi+|) = (1/2)|0><0| + (1/2)|1><1| = I / 2`

### 2. The No-Signaling (No-Communication) Theorem
Because `rho_B = I / 2` is the maximally mixed identity matrix **regardless** of whether Alice measured in Z, measured in X, applied any local unitary operation `U_A`, or did nothing at all, every possible measurement Bob performs on his own qubit produces a strictly 50%/50% random Bernoulli outcome. By linearity and trace-preservation of quantum channels (CPTP maps), no local action on subsystem A can alter the marginal probability distribution `P(b | y) = Tr(E_b^y rho_B)` observable on subsystem B. The superluminal correlation only becomes visible **after** Alice and Bob bring their measurement logs together via a subluminal (`v <= c`) classical signal and condition on Alice's outcomes.

### 3. Why Quantum Teleportation Still Obeys Relativistic Causality
In standard quantum teleportation, Alice wants to transfer an unknown state `|psi> = a|0> + b|1>` to Bob using their shared Bell pair. When Alice performs a joint Bell-state measurement on `|psi>` and her half of the entangled pair, she obtains one of four equally probable 2-bit outcomes `(00, 01, 10, 11)`, leaving Bob's qubit in one of four Pauli-rotated states `{|psi>, X|psi>, Z|psi>, XZ|psi>}`. Averaged over those four equiprobable branches, Bob's state is still `I / 2`—pure noise containing zero information about `a` or `b`. Only when Alice transmits her 2 classical bits to Bob at `v <= c` can Bob apply the matching Pauli correction `Z^m1 X^m2` to recover `|psi>`, preserving Einstein causality completely.""",
        ),
    ]

    out: List[Dict[str, Any]] = []
    for idx, (q, ans) in enumerate(essays, 1):
        out.append(_row("long_form_deep_dive", [{"role": "system", "content": ASSISTANT_SYSTEM}, {"role": "user", "content": q}], ans, idx))
        # Also add a multi-turn "expand on that in full detail" variant!
        short_q = q.split(",")[0].replace("Write a comprehensive, in-depth technical report on ", "What is ").replace("Explain in detail ", "Briefly, ") + "?"
        first_para = ans.split("\n\n")[0].replace("### 1. ", "")
        rest_paras = "\n\n".join(ans.split("\n\n")[1:])
        out.append(
            _row(
                "multiturn_long_form_expand",
                [
                    {"role": "system", "content": ASSISTANT_SYSTEM},
                    {"role": "user", "content": short_q},
                    {"role": "assistant", "content": first_para},
                    {"role": "user", "content": "Expand on that in full length and technical detail across all sections."},
                ],
                rest_paras,
                100 + idx,
            )
        )
    return out


def build_grounded_evidence_and_32k_rag_rows() -> List[Dict[str, Any]]:
    """Train exact number/asset pairing on [TOOL_EVIDENCE] & 32K long-document needle-in-a-haystack excerpts."""
    rows_spec = [
        (
            "What are the live spot prices of Bitcoin, Ethereum, and Solana right now?\n\n"
            "[TOOL_EVIDENCE] spot_prices_usd={'SOL': '$59.60', 'ETH': '$1,572.23', 'BTC': '$48,710.90'}; "
            "fluid_regime=LAMINAR; turbulence_pct=0.0; kraken_ready=True; binance_ready=True",
            "Live spot prices right now are Bitcoin (BTC) at $48,710.90, Ethereum (ETH) at $1,572.23, and Solana (SOL) at $59.60 across connected Kraken and Binance feeds, with market flow in a LAMINAR regime (0.0% turbulence).",
        ),
        (
            "Check live crypto prices for BTC, ETH, and SOL.\n\n"
            "[TOOL_EVIDENCE] spot_prices_usd={'BTC': '$96,420.50', 'ETH': '$3,415.80', 'SOL': '$214.35'}; "
            "fluid_regime=CALM; turbulence_pct=4.2; kraken_ready=True; alpaca_ready=True",
            "Right now Bitcoin (BTC) is trading at $96,420.50, Ethereum (ETH) is at $3,415.80, and Solana (SOL) is at $214.35 on live exchange feeds (CALM fluid regime, 4.2% turbulence, Kraken and Alpaca active).",
        ),
        (
            "What active wildfires or natural events are being tracked by NASA EONET right now?\n\n"
            "[TOOL_EVIDENCE] domains=wildfire_hazard_history,scholarly_openalex; sources=eonet,wikipedia; "
            "record_1=NASA EONET: Rim Basin Wildfire Complex (eonet): Active Wildfires event observed 2026-12-30T14:00Z at coords=[-120.42, 39.81], 4,250 hectares; "
            "record_2=NASA EONET: Mount Etna Thermal Anomaly (eonet): Active Volcanoes event observed 2026-12-30T11:30Z at coords=[14.99, 37.75]",
            "NASA EONET is currently tracking two active natural hazard events on live Layer 01 telemetry:\n"
            "1. **Rim Basin Wildfire Complex** (`Wildfires`, observed `2026-12-30T14:00Z` at `39.81N, 120.42W`, covering `4,250 hectares`).\n"
            "2. **Mount Etna Thermal Anomaly** (`Volcanoes`, observed `2026-12-30T11:30Z` at `37.75N, 14.99E`).",
        ),
        (
            "Based strictly on the telemetry ledger above, what Peak Sub-2-Bit Throughput (in tok/s) was reached, on which Cluster-Node, and at what coherence gamma?\n\n"
            "[TOOL_EVIDENCE] source=user_32k_document; chars=26810; lines=216; "
            "doc_match_1=CRITICAL BENCHMARK RECORD [ENTRY-143]: Peak Sub-2-Bit Throughput reached 148.72 tok/s on Cluster-Node-07 with coherence gamma=0.964 and 9.14x GPNC compression.; "
            "headings=['# Aureon-OS 32K Long-Context Multi-Cluster Telemetry & Compression Ledger']",
            "According to Entry-143 of your 32K telemetry ledger (`26,810` characters, `216` lines), Peak Sub-2-Bit Throughput reached **148.72 tok/s** on **Cluster-Node-07** at coherence **gamma = 0.964** (with `9.14x` GPNC compression).",
        ),
        (
            "From the pasted audit report, which subsystem recorded a latency spike and what was its exact p99 latency and error rate?\n\n"
            "[TOOL_EVIDENCE] source=user_32k_document; chars=19450; lines=184; "
            "doc_match_1=AUDIT FINDING [SEC-88]: Subsystem ShardRouter-West-03 recorded a p99 latency spike of 412.6 ms with a 0.08% retry error rate during failover window 03:15Z.; "
            "headings=['# Distributed Failover Postmortem']",
            "From Finding `[SEC-88]` in your pasted audit report (`19,450` characters, `184` lines), subsystem **ShardRouter-West-03** recorded the spike, reaching a **p99 latency of 412.6 ms** and a **0.08% retry error rate** during the `03:15Z` failover window.",
        ),
        (
            "Compute the relativistic kinetic energy of an electron moving at v = 1.08c.",
            "CAUSALITY REFUSAL: A massive particle such as an electron cannot travel at `v = 1.08c >= c`. Special relativity requires `0 <= v/c < 1` so that the Lorentz factor `gamma = 1 / sqrt(1 - v^2/c^2)` remains real and finite; accelerating any non-zero rest mass to `c` would require infinite energy.",
        ),
    ]
    return [
        _row("grounded_evidence_32k", [{"role": "system", "content": ASSISTANT_SYSTEM}, {"role": "user", "content": q}], a, i)
        for i, (q, a) in enumerate(rows_spec, 1)
    ]


def main() -> int:
    seen_keys: set[str] = set()
    master_rows: List[Dict[str, Any]] = []

    def _add(rec: Dict[str, Any]) -> None:
        msgs = rec.get("messages") or []
        resp = str(rec.get("response") or "").strip()
        if not msgs or not resp:
            return
        dedup_k = json.dumps(msgs, sort_keys=True)
        if dedup_k in seen_keys:
            return
        seen_keys.add(dedup_k)
        master_rows.append(rec)

    # 1. Identity, multi-turn recall, anti-hallucination, long-form deep dives, and 32K RAG
    for r in build_identity_and_multiturn_rows():
        _add(r)
    for r in build_long_form_deep_dive_rows():
        _add(r)
    for r in build_grounded_evidence_and_32k_rag_rows():
        _add(r)

    # 2. HNC Full Research Corpus (filter out artificial 'make it one sentence' / 'shorter' truncators)
    hnc_path = SFT_DIR / "aureon_hnc_full_research_sft.jsonl"
    for line in hnc_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        u_concat = " ".join(str(m.get("content") or "") for m in (r.get("messages") or []) if m.get("role") == "user").lower()
        if "make it one sentence" in u_concat or "make that shorter" in u_concat:
            continue
        _add(r)

    # 3. Full Coding Corpus + Crystallized On-The-Fly Coding Replay (under BOTH CODE_ASSISTANT_SYSTEM and ASSISTANT_SYSTEM!)
    coding_sources = [SFT_DIR / "aureon_coding_sft.jsonl", REPO_ROOT / "state" / "coding_on_the_fly_replay.jsonl"]
    dual_count = 0
    for cpath in coding_sources:
        if not cpath.is_file():
            continue
        for line in cpath.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            _add(r)
            # Also teach clean fenced Python under default ASSISTANT_SYSTEM (for standalone `ollama run` users!)
            msgs = list(r.get("messages") or [])
            if msgs and msgs[0].get("role") == "system" and msgs[0].get("content") != ASSISTANT_SYSTEM and dual_count < 140:
                alt_msgs = [{"role": "system", "content": ASSISTANT_SYSTEM}] + msgs[1:]
                _add(_row("coding_default_sys", alt_msgs, str(r.get("response") or ""), dual_count + 1))
                dual_count += 1

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as fh:
        for r in master_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    words = [len(str(r["response"]).split()) for r in master_rows]
    print(
        json.dumps(
            {
                "out": str(OUT_PATH),
                "total_rows": len(master_rows),
                "avg_response_words": round(sum(words) / max(len(words), 1), 1),
                "max_response_words": max(words) if words else 0,
                "dual_system_coding_rows": dual_count,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
