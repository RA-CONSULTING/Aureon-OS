#!/usr/bin/env python3
"""Build crisp, zero-PDF-noise HNC Research + Peer-Reviewed Scientific Parallels + Conversational SFT dataset.

Covers:
  1. 11 Core HNC Research Flagship Pillars (2x-weighted multi-phrasing mastery).
  2. 13 Peer-Reviewed Scientific Parallel Pillars across 100+ peer-reviewed journal/conference citations
     from Compendium Vol 7 (2x-weighted multi-phrasing mastery).
  3. 44 `[TOOL_EVIDENCE]` RAG Peer-Reviewed Citation Parallel rows (`peer_cite:L01..L12`).
  4. 75 `[TOOL_EVIDENCE]` RAG HNC/Zenodo/Monograph Corpus citation rows (Volumes 1-6).
  5. 250 Conversational, greeting, identity, multi-turn, market `[TOOL_EVIDENCE]`, and AST-valid Python coding rows.
"""

from __future__ import annotations

import html
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
TRAINING_DIR = REPO_ROOT / "training"
for _p in (str(REPO_ROOT), str(TRAINING_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from aureon.intelligence.aureon_anti_slop_gate import audit_prose
from aureon.intelligence.hnc_research_retriever import get_hnc_research_retriever
from aureon_lora import ASSISTANT_SYSTEM

OUT_PATH = TRAINING_DIR / "sft" / "aureon_hnc_full_research_sft.jsonl"
BASE_CONV_PATH = TRAINING_DIR / "sft" / "aureon_assistant_sft.jsonl"


def _clean_prose(s: str) -> str:
    txt = html.unescape(s or "")
    txt = re.sub(r"<[^>]+>", " ", txt)
    swaps = [
        (r"\bnot just\b", "beyond"),
        (r"\bit's not about\b", "the focus is beyond"),
        (r"\bdelve(?:s|d)?\s+into\b", "examine"),
        (r"\btapestry\b", "structure"),
        (r"\btestament to\b", "evidence of"),
        (r"\bparadigm shift\b", "architectural transition"),
        (r"\bgame[- ]changer\b", "key advance"),
        (r"\blet's dive in\b", ""),
        (r"\bin conclusion,\s*", ""),
        (r"\bimportantly,\s*", ""),
        (r"\bcrucially,\s*", ""),
    ]
    for pat, repl in swaps:
        txt = re.sub(pat, repl, txt, flags=re.IGNORECASE)
    txt = re.sub(r"[ \t]+", " ", txt)
    txt = re.sub(r"\n{3,}", "\n\n", txt)
    return txt.strip()


def _row(rid: str, category: str, user_prompt: str, response: str) -> dict[str, Any] | None:
    resp = _clean_prose(response)
    verdict = audit_prose(resp)
    if getattr(verdict, "violation_count", 0) > 0:
        return None
    return {
        "id": rid,
        "category": category,
        "messages": [
            {"role": "system", "content": ASSISTANT_SYSTEM},
            {"role": "user", "content": user_prompt.strip()},
        ],
        "response": resp,
    }


def build_flagship_mastery_rows() -> list[dict[str, Any]]:
    """Multi-phrasing precision mastery across all 11 core HNC pillars."""
    pillars: list[tuple[str, list[str], str]] = [
        (
            "hnc_llm_v2_1_overview",
            [
                "Explain The HNC Harmonic LLM v2.1, Ogham32 wavepackets, and 1.75-bit GPNC compression results on Aureon 7B.",
                "What is The HNC Harmonic LLM v2.1 and what did its benchmarks prove?",
                "Summarize Gary Leckey's HNC Harmonic LLM Version 2.1 preprint (10.5281/zenodo.25732746).",
                "How does HNC Harmonic LLM v2.1 work on Aureon 7B?",
                "Tell me about The HNC Harmonic LLM v2.1 with Ogham32 and GPNC.",
                "What are the main empirical results of HNC Harmonic LLM v2.1 on the RTX 5060?",
                "Did the HNC Harmonic LLM v2 research hypotheses work in benchmarks?",
                "Give me the benchmark numbers for Ogham32, Gate F5, and 1.75-bit GPNC on Aureon 7B.",
            ],
            "The HNC Harmonic LLM v2.1 (Gary Anthony Leckey, DOI: 10.5281/zenodo.25732746) combines four verified modules: (1) reversible 5-bit Ogham32 wavepacket transduction (100.0% lossless UTF-8 bijection across 10,000 FST and 1,000 DP vectors with 6.40x sequence reduction); (2) complex-quaternionic oscillatory blocks beating a matched 5.65M byte baseline B0 in Gate F5 ablations by -0.0649 bpb on prose and +15.87 points on inline cue recall; (3) GPU-native 1.750-bit Geometric Prime Number Compression (GPNC), compressing 6.995B aureon-7b-v65k from 13.03 GiB BF16 to 1.33 GiB linear CUDA buffers (9.14x compression, 2.32 GiB total VRAM on RTX 5060, 0.8948 cosine similarity) with 0-error RNS/CRT integer matmul; and (4) 36-channel Fresnel OCDM ChirpBus telemetry (1.96e-16 noiseless error, +14.91 dB SNR at 0 dB AWGN).",
        ),
        (
            "ogham32_codec",
            [
                "What is Ogham32 and how does the 5-bit Ogham wavepacket transducer work?",
                "Explain the 5-bit Ogham32 spatial-quinary codec in HNC Harmonic LLM v2.1.",
                "How does Ogham32 replace standard BPE subword tokenization?",
                "Is Ogham32 lossless across arbitrary UTF-8 bytes?",
                "Tell me about the Ogham32 FST and Viterbi DP wavepacket encoder.",
                "Why use a 32-state 5-bit Ogham alphabet for token-free language modeling?",
            ],
            "Ogham32 is a reversible 32-state (5-bit) spatial-quinary transducer that replaces static BPE subword tables with four 5-score Ogham aicmi, five Forfeda digraphs, and explicit shift and escape markers. Both its causal 6-state, 135-edge Finite-State Transducer (FST) and framed Viterbi dynamic-programming codec guarantee exact lossless UTF-8 round-trip bijection (100.0% across 10,000 FST and 1,000 DP fuzz vectors) while grouping codes into dynamic entropy-bounded wavepackets averaging 6.40 bytes per patch.",
        ),
        (
            "gpnc_compression",
            [
                "How does 1.750-bit Geometric Prime Number Compression (GPNC) work?",
                "Explain GPNC prime compression, Walsh-Hadamard rotation, and RNS arithmetic.",
                "How did GPNC compress Aureon 7B onto an 8 GB RTX 5060?",
                "What is the compression ratio and VRAM footprint of Aureon 7B under 1.75-bit GPNC?",
                "How does GPNC pack 26-bit blocks into CUDA uint8 buffers?",
                "What are charted 64-bit Godel-Prime Simplicial Mycelia in GPNC?",
            ],
            "Geometric Prime Number Compression (GPNC) applies a fast O(d log d) Walsh-Hadamard Transform to make weight rows incoherent and near-Gaussian, then quantizes 4-weight blocks onto a 32-point golden-angle Vogel-prime spiral (4 x 5 bits) with a 6-bit logarithmic scale (26 bits per 4 weights, packed bit-tight into 13 bytes per 16 weights = 1.750 physical bits/weight). On canonical 6.995B aureon-7b-v65k, GPNC shrinks linear weights from 13.03 GiB BF16 to 1.3296 GiB (9.1412x compression, 2.3236 GiB total RTX 5060 VRAM, 0.8948 mean cosine similarity), pairs with exact 0-error carry-free 8-/12-prime RNS/CRT matmul, and uses charted 64-bit Godel-Prime Simplicial Mycelia (0.012903 Baker log-prime gap) to avoid uint64 overflow.",
        ),
        (
            "chirpbus_ocdm",
            [
                "What is the ChirpBus OCDM system in Aureon OS?",
                "Explain 36-channel Discrete Fresnel OCDM and SWAR tag scanning.",
                "How do subsystems communicate over the ChirpBus in HNC v2.1?",
                "What SNR gain does the 36-channel Fresnel OCDM modem achieve?",
            ],
            "ChirpBus OCDM (aureon/core/chirp_bus_ocdm.py) multiplexes inter-organ telemetry across 36 prime-indexed Discrete Fresnel Orthogonal Chirp Division Multiplexing channels paired with single-cycle uint64 SWAR zero-byte tag scanning. In HNC v2.1 benchmarks, it achieves 1.96e-16 noiseless round-trip reconstruction error and +14.91 dB SNR gain under 0 dB additive white Gaussian noise while circulating low-latency coherence pulses across Aureon OS.",
        ),
        (
            "hnc_master_formula",
            [
                "What is the canonical HNC master equation and what do its terms represent?",
                "Write and explain the Harmonic Nexus Core (HNC) master formula.",
                "How is Lambda(t) defined in the Harmonic Nexus Core framework?",
                "Explain the delay-differential equation behind the HNC field.",
                "What are Lambda(t), Gamma(t), tanh observer saturation, and tau memory echo in HNC?",
                "Tell me about The HNC Matrix Framework v2 (10.5281/zenodo.21539997) and the Doorbell Hypothesis.",
            ],
            "In the Harmonic Nexus Core (HNC), the reality field Lambda(t) evolves via the coupled nonlinear delay-differential equation: Lambda(t) = sum_i w_i * sin(2*pi*f_i*t + phi_i) + alpha * tanh(g * Lambda_dt(t)) + beta * Lambda(t - tau). Here sum_i w_i * sin(2*pi*f_i*t + phi_i) is the multi-frequency harmonic substrate drive, alpha * tanh(g * Lambda_dt(t)) enforces bounded nonlinear observer response and gain saturation, and beta * Lambda(t - tau) provides causal delay-memory echo across lag tau. Field stability is tracked by phase coherence Gamma(t) and consciousness index Psi(t), audited algebraically in The HNC Matrix Framework v2 (DOI: 10.5281/zenodo.21539997) and modeled near threshold bifurcations in The Doorbell Hypothesis (DOI: 10.5281/zenodo.21526470).",
        ),
        (
            "qgita_auris_five_gate",
            [
                "What is QGITA and how does two-stage Lighthouse event detection work?",
                "Explain Quantum Gravity in the Act (QGITA), FTCPs, and Lighthouse Events.",
                "Explain QGITA, the 9-node Auris Conscience Council, and the Aureon Five-Gate Epistemic Discipline.",
                "How do the 9-node Auris Council and Five-Gate Epistemic Discipline work in Aureon OS?",
                "What is the Aureon Five-Gate Epistemic Claim Discipline?",
                "What did the QGITA Noise Validation study test?",
            ],
            "Quantum Gravity in the Act (QGITA, DOI: 10.5281/zenodo.17531133) is a two-stage structural event detector: Stage 1 scans signals on a phi-spaced Fibonacci grid for Phase-Transition Candidate Points (FTCPs), and Stage 2 requires cross-metric consensus across linear coherence c_linear, nonlinear coherence c_nonlinear, golden-phase alignment c_phi, and global order R above colored-noise surrogate thresholds before emitting a Lighthouse Event (LHE). In Aureon OS, QGITA feeds the 9-node Auris Conscience Council and 12-tick Kuramoto Fleadh Swarm Council under the Aureon Five-Gate Epistemic Discipline (F1 well-posedness, F2 provenance, F3 code reproducibility, F4 surrogate null falsification, F5 matched-baseline ablation).",
        ),
        (
            "pefcphis_and_lssp",
            [
                "What are PEFCphiS and the Leckey Substrate Scaling Protocol (LSSP) in computational neuroscience?",
                "Explain PEFCphiS (10.5281/zenodo.21530780) and LSSP (10.5281/zenodo.21530644).",
                "How does Gary Leckey test golden-ratio phase coherence in EEG and MEG data?",
                "What is the pre-registered LSSP OpenNeuro EEG/MEG protocol?",
                "Summarize the HNC computational neuroscience and BioMolecule research.",
                "Tell me about PEFCphiS, LSSP, BioMolecules, and Weed-Blackthorn Phenolic Redox.",
            ],
            "The Position of Echo-Feedback Cognitive phi-Substrate (PEFCphiS, DOI: 10.5281/zenodo.21530780) specifies a four-layer oscillatory cognitive architecture linking sensory phase encoding, tau-delayed echo memory, golden-ratio (phi) cross-frequency isolation, and consensus gating. The pre-registered Leckey Substrate Scaling Protocol (LSSP v1.0 DOI: 10.5281/zenodo.21530644; v1.1 DOI: 10.5281/zenodo.23977992) tests whether Inter-Trial Phase Coherence (ITPC) peaks in open MNE/OpenNeuro EEG and MEG datasets cluster at powers of phi^n above 1/f phase-randomized surrogates. Companion biophysics studies include HNC BioMolecule Adjacent Frequency Packet v1 (DOI: 10.5281/zenodo.21530783) and the Weed and Blackthorn Phenolic Redox white paper.",
        ),
        (
            "epas_and_luminacell",
            [
                "Summarize EPAS Unified Architecture v2 and LuminaCell / Diffractive Wave Computing.",
                "What are EPAS v2, Project Druid, and Project Alfie?",
                "Explain Feedback-Trained Diffractive Wave Computing (DWC) and LuminaCell v2.",
                "What is Experimental Protocol v2: Illumination Chip (10.5281/zenodo.21540072)?",
                "Tell me about Project Druid spacecraft defense and the C/X-Band RF Falsification Pipeline.",
                "How do DWC optical computing and HNC Harmonic LiDAR v2 work?",
            ],
            "EPAS Unified Architecture v2 (DOI: 10.5281/zenodo.21540051, Project Druid, accepted speaker topic at SysTechDev 2026) models a multi-shell electromagnetic, cold-plasma, four-wave-mixing optical phase-conjugation, and acoustic spacecraft defense architecture against orbital debris and EM threats, paired with Project Alfie (hybrid EM-acoustic drive feasibility) and the C/X-Band RF Falsification Pipeline. In photonics, Feedback-Trained Diffractive Wave Computing (DWC, DOI: 10.5281/zenodo.24781297) trains diffractive wave layers via sub-threshold HNC delay-feedback control, alongside LuminaCell v2 (DOI: 10.5281/zenodo.17573586), the Illumination Chip bench-test protocol (DOI: 10.5281/zenodo.21540072), and HNC Harmonic LiDAR v2.",
        ),
        (
            "epigraphy_and_books",
            [
                "Summarize Gary Leckey's Atlantic Seaboard Ogham-Futhork epigraphy research and his published books.",
                "Summarize Gary Leckey's Atlantic Seaboard, Ogham-Futhork, and Maeshowe epigraphy research.",
                "What are The Atlantic Seaboard Substrate, Maeshowe Seer Decode, and The phi^2 Chain?",
                "Tell me about A Song of Space and Time, The Barons' Banner, and HNC Film Reel.",
                "What are The Arctic Threshold, People of the Threshold, and Dun Dealgan LiDAR?",
            ],
            "Across 12 open-access monographs—including The Atlantic Seaboard Substrate, Pattern Recognition Archaeology, Maeshowe Seer Decode Report (Rev 2), The Arctic Threshold, The People of the Threshold, From A to B, Validation Metrics Ledger, Dun Dealgan LiDAR, and The phi^2 Chain—Gary Leckey tests geometric, acoustic, and base-5 structural invariances across megalithic chambers and Ogham-Futhork inscriptions with explicit provenance ledgers and statistical null controls. That base-5 Ogham score geometry directly inspired the reversible 5-bit Ogham32 LLM codec. Longer syntheses include his book A Song of Space and Time, The Barons' Banner, HNC Film Reel, and FIPAM MTP-001.",
        ),
        (
            "compute_awards_and_corpus",
            [
                "What national supercomputing compute awards and Zenodo corpus back Gary Leckey's Aureon research?",
                "Tell me about Gary Leckey's UKRI AIRR Isambard-AI GPU awards, ORCID, and Zenodo publications.",
                "How many GPU hours on Isambard-AI and how many Zenodo papers has Gary Leckey published?",
                "Who is Gary Anthony Leckey and what is the Aureon Institute?",
                "List Aureon's compute awards, grant numbers, and public research repositories.",
                "What is Gary Leckey's ORCID and research portfolio?",
            ],
            "Gary Anthony Leckey (ORCID: 0009-0004-2792-4649), Founder and Research Director of R&A Consulting and Brokerage Services Ltd (NI696693, trading as Aureon Zorza Technologies) and Principal Investigator of the Aureon Institute in Belfast, Northern Ireland, has been awarded 40,000 GPU hours on the Isambard-AI UK national AI supercomputer (Bristol Centre for Supercomputing) across two competitive UKRI AIRR Rapid Access awards: Phase 1 Project 0261-1607-9572-1 (20,000 GPUh, GBP 42,800 official compute valuation, August 2026) and Phase 2 Project 0261-0823-6285-1 (20,000 GPUh, GBP 47,000 official compute valuation, November 2026; GBP 89,800 combined), plus AMD Developer Cloud GPU credits and Innovate NI Silver Level Innovator recognition. His open-access corpus spans 81 published Zenodo records (zenodo.org/communities/aureon-institute), 32 Substack essays (garyleckey.substack.com), aureon-7b on Hugging Face, and Aureon OS (github.com/RA-CONSULTING/Aureon-OS).",
        ),
        (
            "aureon_os_and_openclaw",
            [
                "How does Aureon OS work with Aureon 7B, the Connectome, Obsidian, and OpenClaw?",
                "Explain the local architecture of Aureon OS and OpenClaw on this PC.",
                "What ports and subsystems run inside Aureon OS?",
                "Can Aureon 7B run inside OpenClaw without any external cloud LLMs?",
            ],
            "Aureon OS runs 100% in-house with zero external cloud LLMs: canonical 6.995B aureon-7b-v65k serves OpenAI-compatible chat and tool_calls on 127.0.0.1:11435/v1 (in 4-bit NF4 or 1.75-bit GPNC with pure-PyTorch LoRA adapters and HNC v2 Ogham32/OCDM telemetry), while the Sovereign Autonomous Harness on 127.0.0.1:8792 coordinates 1,562 Connectome nodes across 63 domains, the 1,666-note Obsidian knowledge vault, the 7-volume HNC Research Retriever, Kokoro-82M/Piper neural voice, live Kraken/Capital.com/Binance/Alpaca and NOAA/NASA feeds, and dual local OpenClaw providers (aureon/aureon-7b-v65k and aureon-os/aureon-sovereign-harness on gateway port 18789).",
        ),
    ]

    rows: list[dict[str, Any]] = []
    idx = 0
    for cat, prompts, answer in pillars:
        for q in prompts:
            idx += 1
            r = _row(f"mastery_{idx:03d}", f"mastery_{cat}", q, answer)
            if r:
                rows.append(r)
    return rows


def build_peer_reviewed_parallel_mastery_rows() -> list[dict[str, Any]]:
    """Multi-phrasing precision mastery across all 12 peer-reviewed scientific lineages paralleled by HNC."""
    peer_pillars: list[tuple[str, list[str], str]] = [
        (
            "peer_overview_12_lineages",
            [
                "What peer-reviewed scientific citations and literature does Gary Leckey's HNC research parallel?",
                "Summarize the peer-reviewed academic papers that parallel the HNC framework and Aureon OS.",
                "Which peer-reviewed journals, theorems, and papers back or parallel Gary Leckey's research?",
                "Give me an overview of the peer-reviewed scientific lineages paralleled across the HNC corpus.",
                "How does HNC connect to peer-reviewed literature across AI, physics, photonics, and neuroscience?",
                "Map Gary Leckey's HNC modules to their closest peer-reviewed scientific parallels.",
            ],
            "Gary Leckey's HNC corpus parallels 12 peer-reviewed scientific lineages (100+ citations in Compendium Vol 7): (1) token-free byte-patch LLMs and articulatory phonology (Pagnoni et al. ACL 2025 BLT, Xue et al. 2022 ByT5, Fant 1960, Mortensen 2016) -> Ogham32; (2) oscillatory, quaternionic, and simplicial networks (Miyato et al. ICLR 2025 AKOrN, Parcollet ICLR 2019, Su 2024 RoFormer, Bodnar ICML 2021) -> HNC LLM v2.1; (3) sub-2-bit quantization, number theory, and RNS (Tseng ICML 2024 QuIP#, Ma 2024 BitNet b1.58, Vogel 1979, Baker 1966, Garner 1959, Zandieh AAAI 2025 QJL) -> 1.75-bit GPNC; (4) Fresnel OCDM (Ouyang & Zhao 2016, Klauder 1960, Almeida 1994) -> ChirpBus; (5) Kuramoto oscillators, quasicrystals, and E8 criticality (Kuramoto 1984, Shechtman 1984, Coldea Science 2010) -> HNC & QGITA; (6) diffractive photonics, FWM, and diamond masers (Lin & Ozcan Science 2018, Yariv & Pepper 1977, Breeze Nature 2018) -> DWC, EPAS & LuminaCell; plus Physarum/fungal meshes (Tero Science 2010, Adamatzky 2022), MNE/GNW neuroscience (Gramfort 2013, Dehaene 2011), Zurek einselection (2003), Schumann/hydrogen RF (1952, Ewen & Purcell 1951), phenolic Raman spectroscopy, and pre-registration metascience (Nosek PNAS 2018).",
        ),
        (
            "peer_l01_token_free_ogham32",
            [
                "Which peer-reviewed papers parallel the 5-bit Ogham32 wavepacket transducer?",
                "How does Ogham32 compare to Pagnoni et al. (ACL 2025) Byte Latent Transformer and ByT5?",
                "What peer-reviewed tokenization and phonology citations parallel Ogham32?",
                "Explain the parallel between Byte Latent Transformer (BLT), PanPhon, Fant (1960), and Ogham32.",
                "How does Ogham32 build on and differ from peer-reviewed token-free LLM literature?",
            ],
            "Ogham32 parallels four peer-reviewed works: Sennrich, Haddow & Birch (ACL 2016, DOI: 10.18653/v1/P16-1162, BPE subwords), Xue et al. (TACL 2022, DOI: 10.1162/tacl_a_00461, ByT5 raw byte Transformers), Pagnoni et al. (ACL 2025 Outstanding Paper, DOI: 10.18653/v1/2025.acl-long.453, Byte Latent Transformer / BLT), and articulatory phonology (Fant 1960; Mortensen et al. COLING 2016 PanPhon). Like BLT, Ogham32 eliminates static 128k-256k BPE embedding tables and groups UTF-8 bytes into ~6.40-byte dynamic patches (beating ByT5 Baseline B1 by -1.1271 bpb in Gate F5), but replaces BLT's auxiliary neural entropy patcher with a zero-parameter, reversible 32-state 5-bit FST/DP codec factored over a 4x5 articulatory-typographic score lattice (Z_4 x Z_5 ~= Z_20) with 100.0% lossless UTF-8 bijection.",
        ),
        (
            "peer_l02_oscillatory_quaternionic_simplicial",
            [
                "What peer-reviewed oscillatory, quaternionic, and topological deep learning papers parallel HNC Harmonic LLM v2.1?",
                "How does HNC Harmonic LLM v2.1 parallel Miyato et al. (ICLR 2025) AKOrN, Parcollet (ICLR 2019), and Bodnar (ICML 2021)?",
                "Which peer-reviewed citations back HNC v2.1's Clifford torus oscillators and Simplicial Mycelia?",
                "Explain the peer-reviewed parallels behind HNC v2.1's Kuramoto neurons, quaternions, RoPE, and DiLoCo scaling.",
                "How do Artificial Kuramoto Oscillatory Neurons (AKOrN) and Message Passing Simplicial Networks relate to HNC LLM v2.1?",
            ],
            "HNC Harmonic LLM v2.1 parallels Miyato, Lowe, Geiger & Welling (ICLR 2025 Oral, arXiv:2410.13821, Artificial Kuramoto Oscillatory Neurons / AKOrN), Parcollet, Ravanelli & Bengio et al. (ICLR 2019, arXiv:1806.04418, Quaternion Recurrent Neural Networks), Su et al. (Neurocomputing 2024, DOI: 10.1016/j.neucom.2023.127063, RoFormer rotary phase embeddings), and Bodnar, Bronstein et al. (ICML 2021, arXiv:2103.03212, Message Passing Simplicial Networks). HNC v2.1 lifts AKOrN's phase-synchronized neurons onto the quaternionic Clifford torus T^2 subset S^3 subset H with phi-spaced rotary phases and tau-delay echo, routes higher-order concept triangles via 2-simplex Godel-Prime Simplicial Mycelia, and aligns distributed Gate 05 pretraining with Chinchilla (Hoffmann et al., NeurIPS 2022) and DiLoCo (Douillard et al., arXiv:2311.08105) on Isambard-AI (McIntosh-Smith et al., arXiv:2410.11199).",
        ),
        (
            "peer_l03_quantization_number_theory_rns",
            [
                "How does 1.750-bit GPNC parallel QuIP#, BitNet b1.58, Vogel (1979), Baker (1966), and Garner (1959)?",
                "Which peer-reviewed quantization, number theory, and RNS hardware papers parallel GPNC?",
                "Explain the peer-reviewed mathematics and LLM compression papers behind 1.75-bit GPNC and Hybrid PolarQuant-QJL.",
                "How do Alan Baker's 1966 Fields Medal theorem, QuIP#, and Res-DNN parallel GPNC?",
                "What peer-reviewed KV cache and sub-2-bit weight quantization papers parallel HNC v2.1?",
            ],
            "GPNC synthesizes six peer-reviewed lineages: (1) Tseng, De Sa et al. (ICML 2024, arXiv:2402.04396, QuIP#) for fast O(d log d) Walsh-Hadamard incoherence preprocessing; (2) Ma et al. (arXiv:2402.17764, BitNet b1.58) and Egiazarian, Alistarh et al. (ICML 2024, arXiv:2401.06118, AQLM) for sub-2-bit LLM compression, achieving 1.750 bits/param (9.14x vs BF16, 1.33 GiB on 6.995B aureon-7b-v65k, 0.8948 cosine) without large learned codebook tables; (3) Vogel (Mathematical Biosciences 1979, DOI: 10.1016/0025-5564(79)90080-4) for golden-angle 2*pi/phi^2 spiral lattice packing; (4) Baker (Mathematika 1966, DOI: 10.1112/S0025579300003971) and Besicovitch (JLMS 1940) for linear independence of prime logarithms (verified spectral gap 0.012903); (5) Garner (IRE 1959) and Samimi et al. (IEEE TCAS-I 2020, Res-DNN) for 0-error carry-free 8-/12-prime RNS/CRT matmul; and (6) Han et al. (arXiv:2502.02617, PolarQuant) plus Zandieh et al. (AAAI 2025, arXiv:2406.03482, QJL) for 1.25 b/el Hybrid PolarQuant-QJL KV caching.",
        ),
        (
            "peer_l04_chirp_ocdm_frft",
            [
                "Which peer-reviewed signal-processing papers parallel Aureon's 36-channel Fresnel OCDM ChirpBus?",
                "How does ChirpBus parallel Ouyang & Zhao (2016), Klauder (1960), and Almeida (1994)?",
                "What peer-reviewed communications and radar literature backs the Discrete Fresnel OCDM ChirpBus?",
                "Explain the parallel between IEEE TCOMM Orthogonal Chirp Division Multiplexing and Aureon's ChirpBus.",
            ],
            "Aureon's 36-channel ChirpBus (`aureon/core/chirp_bus_ocdm.py`) directly parallels Ouyang & Zhao (IEEE Transactions on Communications 2016, DOI: 10.1109/TCOMM.2016.2594792, Orthogonal Chirp Division Multiplexing / OCDM), Klauder, Price, Darlington & Albersheim (Bell System Technical Journal 1960, DOI: 10.1002/j.1538-7305.1960.tb03942.x, chirp radar pulse compression), and Almeida (IEEE Transactions on Signal Processing 1994, DOI: 10.1109/78.330368, Fractional Fourier Transform). Using the unitary Discrete Fresnel Transform across N=36 orthogonal quadratic-phase chirp channels with conjugate matched filtering, ChirpBus achieves 1.96e-16 noiseless error and +14.91 dB SNR gain under 0 dB AWGN.",
        ),
        (
            "peer_l05_kuramoto_quasicrystals_e8",
            [
                "What peer-reviewed nonlinear dynamics, quasicrystal, and condensed-matter papers parallel the HNC Master Equation and QGITA?",
                "How do Kuramoto (1984), Shechtman (1984), Levine & Steinhardt (1984), and Coldea et al. (Science 2010) parallel HNC?",
                "Which peer-reviewed physics papers justify golden-ratio phi scaling in HNC Matrix v2 and QGITA?",
                "Explain the scientific parallels between Kuramoto synchronization, quasicrystals, E8 quantum criticality, and HNC.",
                "What peer-reviewed dynamical systems literature parallels Lambda(t), Gamma(t), and The Doorbell Hypothesis?",
            ],
            "The HNC Master Equation and QGITA parallel five peer-reviewed physics foundations: (1) Kuramoto (Springer 1984) and Strogatz (Physica D 2000; Westview 2018) for coupled-oscillator phase coherence R*e^{i*psi}, directly implemented in HNC Gamma(t), QGITA global_R, and the 12-tick Fleadh Swarm Council; (2) Shechtman et al. (Phys. Rev. Lett. 1984, DOI: 10.1103/PhysRevLett.53.1951) and Levine & Steinhardt (PRL 1984, DOI: 10.1103/PhysRevLett.53.2477) for aperiodic phi-scaled quasicrystal diffraction order, paralleled by QGITA's Fibonacci quasiperiodic FTCP time-lattice; (3) Coldea et al. (Science 2010, DOI: 10.1126/science.1180085), experimentally measuring the golden-ratio spin-quasiparticle mass ratio m_2/m_1 = phi at CoNb2O6 E8 Ising quantum criticality; (4) Binet (1843) and Vajda (1989) for KAM-optimal golden-ratio irrationality resisting resonant mode-locking; and (5) Haken (1977, Synergetics) and Kauffman (1993) for delayed nonlinear threshold bifurcations in The Doorbell Hypothesis.",
        ),
        (
            "peer_l06_photonics_dwc_fwm_maser",
            [
                "Which peer-reviewed photonics, nonlinear optics, and maser papers parallel HNC-DWC, LuminaCell v2, Illumination Chip, and EPAS v2?",
                "How does HNC Diffractive Wave Computing parallel Ozcan's Science 2018 D2NN, Clements (2016), and Wright et al. (Nature 2022)?",
                "What peer-reviewed optical phase conjugation, diamond maser, and Casimir papers are cited in EPAS v2 and LuminaCell?",
                "Explain the parallels between Yariv & Pepper (1977), Breeze et al. (Nature 2018), Ozcan (2018), and Gary Leckey's photonics papers.",
                "How do peer-reviewed diffractive neural networks and four-wave mixing relate to DWC and Project Druid?",
            ],
            "Leckey's photonics and directed-field papers parallel six peer-reviewed optics benchmarks: (1) Lin, Rivenson & Ozcan et al. (Science 2018, DOI: 10.1126/science.aat8084, D2NN) and Qian et al. (2020), extended from passive diffractive plates into active HNC delay-feedback wave processors in DWC (10.5281/zenodo.24781297); (2) Reck et al. (PRL 1994), Clements et al. (Optica 2016), and Shen et al. (Nature Photonics 2017) for universal unitary Mach-Zehnder meshes; (3) Hughes & Fan (Sci. Adv. 2019) and Wright & McMahon (Nature 2022) for wave-physics RNNs and physical backpropagation; (4) Vellekoop & Mosk (Opt. Lett. 2007) and Rotter & Gigan (RMP 2017) for scattering wavefront control in Harmonic LiDAR v2; (5) Yariv & Pepper (Opt. Lett. 1977), Boyd (2020), and Zhang et al. (PRL 2007) for four-wave-mixing phase conjugation in EPAS v2 (10.5281/zenodo.21540051); and (6) Jin et al. (2015) and Breeze et al. (Nature 2018) for room-temperature NV-diamond masers in LuminaCell v2, plus Lamoreaux (PRL 1997) and Decca (PRD 2007) Casimir bounds in Illumination Chip v2.",
        ),
        (
            "peer_l07_mycelium_physarum_fungi",
            [
                "What peer-reviewed bio-computing and fungal electrophysiology papers parallel the Aureon Mycelium Network?",
                "How do Tero et al. (Science 2010) and Andrew Adamatzky's fungal spiking papers parallel Aureon OS?",
                "Which peer-reviewed slime-mold and mycelium electronics papers back Aureon's Mycelium architecture?",
                "Explain the parallel between Physarum adaptive network design, MycelioTronics, and the Aureon Connectome.",
            ],
            "Aureon's 1,562-node Mycelium Network and bio-electrical fungi whitepapers parallel Tero, Nakagaki et al. (Science 2010, DOI: 10.1126/science.1177894, Physarum polycephalum adaptive conductance reinforcement dD_ij/dt = f(|Q_ij|) - mu*D_ij for fault-tolerant near-Steiner routing), Olsson & Hansson (Mycological Research 1995, action-potential-like fungal spiking), Adamatzky (Royal Society Open Science 2022, DOI: 10.1098/rsos.211926, fungal electrical spike vocabularies; BioSystems 2023), Beasley, Adamatzky et al. (Bioinspiration & Biomimetics 2022, mem-fractive mushroom hysteresis), Danninger et al. (Science Advances 2022, eadd7118, MycelioTronics sustainable electronics), and Buffi et al. (FEMS Microbiology Reviews 2025).",
        ),
        (
            "peer_l08_neuroscience_pefcphis_lssp",
            [
                "Which peer-reviewed neuroscience and neuroimaging papers parallel PEFCphiS and LSSP?",
                "How do Dehaene & Changeux (2011), Tononi (2004), Libet (1985), Polich (2007), and Gramfort (2013) relate to PEFCphiS and LSSP?",
                "What peer-reviewed EEG/MEG datasets, BIDS standards, and consciousness theories parallel Gary Leckey's neuroscience work?",
                "Explain the peer-reviewed cognitive neuroscience citations behind PEFCphiS (10.5281/zenodo.21530780) and LSSP (10.5281/zenodo.21530644).",
                "How does LSSP use MNE-Python, EEG-BIDS, and Wakeman & Henson (2015)?",
            ],
            "PEFCphiS (10.5281/zenodo.21530780) and LSSP (10.5281/zenodo.21530644, 10.5281/zenodo.23977992) parallel three peer-reviewed neuroscience pillars: (1) reproducible open neuroimaging via Gramfort et al. (Frontiers in Neuroscience 2013, DOI: 10.3389/fnins.2013.00267, MNE-Python), Wakeman & Henson (Scientific Data 2015, DOI: 10.1038/sdata.2015.1), Pernet et al. (Scientific Data 2019, EEG-BIDS), and Delorme's OpenNeuro datasets (ds003061, ds002680) for Morlet Inter-Trial Phase Coherence (ITPC) testing against 1/f phase-randomized surrogates; (2) conscious access and grounding via Dehaene & Changeux (Neuron 2011, Global Neuronal Workspace ignition), Tononi (BMC Neuroscience 2004, IIT), Penrose & Hameroff (Phys. Life Rev. 2014), Harnad (Physica D 1990, Symbol Grounding), and Fields, Hoffman et al. (2018, Conscious Agent Networks); and (3) readiness/P300 timing via Libet (BBS 1985), Soon et al. (Nature Neuroscience 2008), and Polich (Clin. Neurophysiol. 2007, P3a/P3b), bridged to LLM deliberation (Wei et al. NeurIPS 2022 CoT; Yao et al. 2023 Tree of Thoughts).",
        ),
        (
            "peer_l09_decoherence_coherence_spacetime",
            [
                "What peer-reviewed quantum decoherence, coherence resource theory, and time-physics papers parallel HNC and The HNC Film Reel?",
                "How do Wojciech Zurek (2003), Baumgratz, Cramer & Plenio (2014), Julian Barbour (2000), and Koditschek & Rimon (1990) parallel HNC?",
                "Explain the peer-reviewed quantum foundations and relativistic block-universe citations in The HNC Film Reel.",
                "How does Zurek's einselection parallel the HNC observer saturation term?",
            ],
            "HNC's observer stabilization term `alpha * tanh(g * Lambda_dt)` and The HNC Film Reel monograph parallel Zurek (Reviews of Modern Physics 2003, DOI: 10.1103/RevModPhys.75.715, decoherence and pointer-state einselection) and Everett (Rev. Mod. Phys. 1957), quantifying off-diagonal state coherence alongside Baumgratz, Cramer & Plenio (Phys. Rev. Lett. 2014, DOI: 10.1103/PhysRevLett.113.140401, resource theory of quantum coherence), von Neumann (1932), and Fuchs & Schack (Rev. Mod. Phys. 2013, QBism). For spacetime foliation, Film Reel synthesizes Rietdijk (1966) and Putnam (1967) relativistic block-universe arguments with Barbour (2000, The End of Time; arXiv:0903.3489), Cameron (2015, Moving Spotlight), and Koditschek & Rimon (Advances in Applied Mathematics 1990, manifold navigation functions).",
        ),
        (
            "peer_l10_schumann_hydrogen_rf",
            [
                "Which peer-reviewed radio-astronomy, atomic metrology, and ionospheric papers parallel the Aureon Observatory and C/X-Band RF Pipeline?",
                "How do Schumann (1952), Balser & Wagner (1960), Ewen & Purcell (1951), and Breakthrough Listen parallel Aureon's RF and planetary feeds?",
                "What peer-reviewed astrophysical and ephemeris citations back the C/X-Band RF Falsification Pipeline?",
                "Explain the parallels between 21-cm hydrogen hyperfine metrology, Schumann resonances, JPL DE440, and Aureon OS.",
            ],
            "Aureon's Planetary Observatory and C/X-Band (5-10 GHz) Multi-Gate RF Falsification Pipeline parallel: (1) Schumann (Z. Naturforsch. A 1952) and Balser & Wagner (Nature 1960, DOI: 10.1038/188638a0) establishing the 7.83, 14.3, 20.8, 27.3, and 33.8 Hz Earth-ionosphere cavity eigenmodes tracked live by `aureon_schumann_resonance_bridge.py`; (2) van de Hulst (1945), Ewen & Purcell (Nature 1951, DOI: 10.1038/168356a0, 21-cm 1,420.405751 MHz hydrogen hyperfine line), Crampton, Kleppner & Ramsey (PRL 1963), and Hellwig et al. (IEEE TIM 1970, hydrogen maser standard); and (3) Enriquez et al. (ApJ 2017) and Lebofsky et al. (PASP 2019, Breakthrough Listen archival baseband/filterbank pipelines), Park et al. (AJ 2021, JPL DE440/DE441 ephemerides), Meech et al. (Nature 2017, 1I/'Oumuamua), Guzik et al. (Nature Astronomy 2020, 2I/Borisov), and Vazza & Feletti (Frontiers in Physics 2020, cosmic-web vs neuronal power spectra).",
        ),
        (
            "peer_l11_phenolic_redox_photobiomodulation",
            [
                "What peer-reviewed phytochemistry, spectroscopy, and photobiomodulation papers parallel HNC BioMolecule and Weed-Blackthorn Phenolic Redox?",
                "How do Lee & Scagel (2013), Vershinina et al. (2025), de Freitas & Hamblin (2016), and DepMap parallel Gary Leckey's biophysics papers?",
                "Which peer-reviewed citations back the Weed & Blackthorn Phenolic Redox v3.1 white paper and BioMolecule Packet v1?",
                "Explain the peer-reviewed Raman spectroscopy, Taraxacum/Prunus spinosa phenolic, and photobiomodulation parallels in HNC biophysics.",
            ],
            "Weed-Blackthorn Phenolic Redox Combination v3.1 and HNC BioMolecule Adjacent Frequency Packet v1 (10.5281/zenodo.21530783) parallel peer-reviewed hydroxycinnamic/flavonoid chemistry and optical biophysics: Lee & Scagel (Frontiers in Chemistry 2013, DOI: 10.3389/fchem.2013.00040, chicoric acid), Vershinina et al. (Frontiers in Chemistry 2025, DOI: 10.3389/fchem.2025.1543663, non-destructive Raman/FTIR spectroscopy of chlorogenic acid), Tanasa et al. (IJMS 2025) and Masciulli et al. (Food & Function 2025) on Taraxacum officinale bioactives, Prunus spinosa (blackthorn) condensed-tannin and ROS assays (Antioxidants 2025, DOI: 10.3390/antiox14121408; Plants 2025), Broad Institute DepMap cell-line baselines for falsifiable in-vitro combination testing, and de Freitas & Hamblin (IEEE JSTQE 2016, PMC5215870) plus Feng et al. (Antioxidants 2024) on red/NIR cytochrome-c-oxidase photobiomodulation.",
        ),
        (
            "peer_l12_genomics_archaeoacoustics_metascience",
            [
                "Which peer-reviewed ancient genomics, archaeoacoustics, Khipu/Runic, and metascience papers parallel the Atlantic Seaboard Substrate and Five-Gate Discipline?",
                "How do Cassidy et al. (Nature 2020), Barnes (1994), Urton & Brezine (Science 2005), Ioannidis (2005), and Nosek et al. (PNAS 2018) parallel Aureon research?",
                "What peer-reviewed archaeology, ancient DNA, and scientific replicability citations back Maeshowe Decode and Aureon's Five-Gate Epistemic Discipline?",
                "Explain how peer-reviewed pre-registration metascience and Atlantic ancient genomics connect to Gary Leckey's monographs.",
            ],
            "Leckey's Atlantic Seaboard and Maeshowe monographs parallel Cassidy et al. (PNAS 2016, DOI: 10.1073/pnas.1518445113; Nature 2020, DOI: 10.1038/s41586-020-2378-6), Olalde et al. (Science 2019), and Margaryan et al. (Nature 2020, DOI: 10.1038/s41586-020-2688-8) proving maritime Neolithic and Viking genomic continuity across Iberia, Brittany, Ireland, and Orkney; Barnes (Runron 8, 1994) and Smith et al. (Internet Archaeology 47, 2018, RTI imaging of Maeshowe runes); Jahn, Devereux & Ibison (J. Acoust. Soc. Am. 1996, ~95-110 Hz passage-chamber acoustic resonances); and Urton & Brezine (Science 2005, DOI: 10.1126/science.1109446, non-alphabetic Khipu positional/binary accounting paralleling base-5 Ogham score geometry). Methodologically, Aureon's Five-Gate Epistemic Discipline (F1-F5) directly operationalizes Popper (1959), Ioannidis (PLOS Medicine 2005), Open Science Collaboration (Science 2015), Camerer et al. (Nature Human Behaviour 2018), and Nosek et al. (PNAS 2018, DOI: 10.1073/pnas.1708274114, The Preregistration Revolution).",
        ),
    ]

    rows: list[dict[str, Any]] = []
    idx = 0
    for cat, prompts, answer in peer_pillars:
        for q in prompts:
            idx += 1
            r = _row(f"peer_mastery_{idx:03d}", f"peer_{cat}", q, answer)
            if r:
                rows.append(r)
    return rows


def build_rag_peer_citation_rows() -> list[dict[str, Any]]:
    """Teach Aureon 7B to synthesize exact peer-reviewed venue, finding, and HNC structural parallel from Vol 7 [TOOL_EVIDENCE]."""
    retriever = get_hnc_research_retriever()
    rows: list[dict[str, Any]] = []
    peer_chunks = [c for c in retriever.chunks if str(c.get("id") or "").startswith("peer_cite:")]
    for idx, ch in enumerate(peer_chunks, 1):
        title = ch["title"]
        if len(title) > 110:
            title = title[:107].rsplit(" ", 1)[0] + "..."
        ext_id = (ch.get("doi") or "").split("|")[0].strip()
        raw_sum = _clean_prose(ch["summary"])
        # Extract concise finding + HNC parallel so total tokenized sequence stays <= 700 tokens
        par_idx = raw_sum.find("HNC Parallel:")
        if par_idx != -1:
            head_words = raw_sum[:par_idx].split()[:28]
            tail_words = raw_sum[par_idx:].split()[:36]
            summary = " ".join(head_words) + (" " if head_words else "") + " ".join(tail_words)
        else:
            summary = " ".join(raw_sum.split()[:58])
        if not summary.endswith("."):
            summary = summary.rstrip(".,;:") + "."
        q = (
            f"How does {title} parallel HNC research?"
            if idx % 2 == 1
            else f"Explain the HNC parallel for {title}."
        )
        ev = (
            f"[TOOL_EVIDENCE] hnc_research_corpus_matches:\n"
            f"1. \"{title}\""
            + (f" | DOI: {ext_id}" if ext_id else "")
            + f" [peer_reviewed_parallel]: {summary}"
        )
        ans = (
            f"Peer-reviewed reference: {title}"
            + (f" ({ext_id})" if ext_id else "")
            + f". {summary}"
        )
        r = _row(f"rag_peer_{idx:03d}", "rag_peer_reviewed_parallel", f"{q}\n\n{ev}", ans)
        if r:
            rows.append(r)
    return rows


def build_rag_grounded_research_rows(rng: random.Random, max_rows: int = 75) -> list[dict[str, Any]]:
    """Teach Aureon 7B to cite exact DOIs, dates, and facts from [TOOL_EVIDENCE] across all 81 Zenodo & Vol 5-6 items."""
    retriever = get_hnc_research_retriever()
    rows: list[dict[str, Any]] = []
    chunks = [c for c in retriever.chunks if not str(c.get("id") or "").startswith("peer_")]
    rng.shuffle(chunks)

    for idx, ch in enumerate(chunks[:max_rows], 1):
        title = ch["title"]
        doi = ch.get("doi") or ""
        pdate = ch.get("publication_date") or ""
        cluster = ch.get("cluster") or ch.get("source") or "hnc_research"
        clean_sum = re.sub(r"[^\x20-\x7E\u0391-\u03C9\u2013\u2014\u00B2\u00B3\u00D7\u00A3]", " ", ch["summary"])
        clean_sum = _clean_prose(clean_sum)
        words = clean_sum.split()
        short_sum = " ".join(words[:55])
        if not short_sum.endswith("."):
            last_p = short_sum.rfind(". ")
            short_sum = (short_sum[: last_p + 1] if last_p > 35 else short_sum + ".").strip()

        q = (
            f"Summarize \"{title}\"."
            if idx % 2 == 1
            else (f"What is Zenodo record {ch['record_id']} ({doi})?" if doi else f"What does \"{title}\" cover?")
        )
        ev = (
            f"[TOOL_EVIDENCE] hnc_research_corpus_matches:\n"
            f"1. \"{title}\""
            + (f" ({pdate})" if pdate else "")
            + (f" | DOI: {doi}" if doi else "")
            + f" [{cluster}]: {short_sum}"
        )
        ans = (
            f"\"{title}\""
            + (f" (published {pdate}, DOI: {doi})" if doi and pdate else (f" (DOI: {doi})" if doi else ""))
            + f" is part of Aureon's {cluster} research corpus. {short_sum}"
        )
        r = _row(f"rag_research_{idx:03d}", "rag_hnc_research", f"{q}\n\n{ev}", ans)
        if r:
            rows.append(r)
    return rows


def load_clean_conversational_replay(rng: random.Random, max_rows: int = 250) -> list[dict[str, Any]]:
    """Keep greetings, identity, multi-turn chat, comma-formatted market [TOOL_EVIDENCE], and Python coding 100% intact."""
    extra_comma_market: list[dict[str, Any]] = []
    sample_markets = [
        ("tell me about bitcoin right now", "$94,850.25", "$3,210.40", "$192.10", "calm", "8.5", "$1,250.00"),
        ("what is bitcoin trading at right now?", "$98,420.10", "$3,415.80", "$204.55", "laminar", "7.2", "$4,810.50"),
        ("check my live crypto prices and exchange readiness", "$89,115.60", "$2,980.25", "$176.40", "transitional", "12.4", "$9,340.00"),
        ("how are BTC and ETH looking?", "$102,340.00", "$3,690.15", "$228.90", "calm", "6.1", "$15,200.75"),
    ]
    for m_idx, (mq, btc, eth, sol, reg, turb, eq) in enumerate(sample_markets, 1):
        ev_u = (
            f"{mq}\n\n"
            f"[TOOL_EVIDENCE] spot_prices_usd={{'BTC': '{btc}', 'ETH': '{eth}', 'SOL': '{sol}'}}; "
            f"fluid_regime={reg}; turbulence_pct={turb}; kraken_ready=True; kraken_margin_ready=True; "
            f"binance_ready=True; alpaca_status=ACTIVE; alpaca_equity_usd={eq}"
        )
        ans_m = (
            f"Bitcoin (BTC) is trading at {btc} on your live spot feeds right now "
            f"(with ETH at {eth} and SOL at {sol}). Market flow is in a {reg} regime at {turb}% turbulence, "
            f"and Kraken (margin live), Binance, and Alpaca (equity {eq}) are all ready."
        )
        r = _row(f"market_comma_{m_idx:02d}", "tool_synthesis", ev_u, ans_m)
        if r:
            extra_comma_market.append(r)

    if not BASE_CONV_PATH.is_file():
        return extra_comma_market
    all_base: list[dict[str, Any]] = []
    must_keep: list[dict[str, Any]] = list(extra_comma_market)
    for line in BASE_CONV_PATH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        msgs = rec.get("messages") or []
        u_txt = str(msgs[-1].get("content") or "").strip().lower() if msgs else ""
        if (
            u_txt in {"hello", "hi", "hey", "how are you?", "how are you today?", "who are you?", "what are you?"}
            or "fibonacci" in u_txt
            or "why did you say that" in u_txt
        ):
            must_keep.append(rec)
        else:
            all_base.append(rec)

    rng.shuffle(all_base)
    combined = must_keep + all_base[: max(0, max_rows - len(must_keep))]
    return combined[:max_rows]


def main() -> int:
    rng = random.Random(20261229)
    hnc_mastery = build_flagship_mastery_rows()
    peer_mastery = build_peer_reviewed_parallel_mastery_rows()
    rag_peer = build_rag_peer_citation_rows()
    rag_hnc = build_rag_grounded_research_rows(rng, max_rows=75)
    conv_replay = load_clean_conversational_replay(rng, max_rows=250)

    # Double-weight both HNC flagship mastery and Peer-Reviewed Parallel mastery for crisp citation recall
    all_rows = (
        hnc_mastery
        + hnc_mastery
        + peer_mastery
        + peer_mastery
        + rag_peer
        + rag_hnc
        + conv_replay
    )
    rng.shuffle(all_rows)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        for row in all_rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    report = {
        "ok": True,
        "output": str(OUT_PATH),
        "total_rows": len(all_rows),
        "breakdown": {
            "hnc_flagship_mastery_2x": len(hnc_mastery) * 2,
            "peer_reviewed_parallels_mastery_2x": len(peer_mastery) * 2,
            "rag_peer_reviewed_citations": len(rag_peer),
            "rag_hnc_zenodo_citations": len(rag_hnc),
            "conversational_coding_tool_replay": len(conv_replay),
        },
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
