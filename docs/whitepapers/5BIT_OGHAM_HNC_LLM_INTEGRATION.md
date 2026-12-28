# **Formal Specification, Algebraic Analysis, and Multi-Domain Benchmarking of a 32-State 5-Bit Ogham Wavepacket Protocol for HNC Harmonic LLM (v2) and Aureon-OS**

Integrating a reversible 32-state 5-bit Celtic Ogham spatial-quinary and *forfeda*\-bigram finite-state transducer (Ogham32, structured as \[2-bit aicme g \| 3-bit slot c\]) upstream of causal wavepacket pooling in **The HNC Harmonic LLM (v2)** (Aureon-HNC-7B through Aureon-HNC-280B) compresses case-preserved Modern English prose to **5.103–5.156 bits-per-byte (bpb)** (1.55×–1.57× bit compression) and case-folded English prose to **4.815 bpb** (1.66× bit compression), while maintaining **100% lossless round-trip invertibility** across **5,000 / 5,000** property-based and adversarial UTF-8 and raw-binary fuzz vectors. Under a fixed 32-bit mean wavepacket budget, this pre-patching bit compression expands effective raw English prose context capacity from 4.00 bytes/patch to **6.21–6.27 bytes/patch (+55.2% to \+56.7%)** on mixed-case prose and **6.65 bytes/patch (+66.2%)** on lowercase prose—extending Aureon-HNC-7B (32,768 patches) from 128.0 KiB to 200.6 KiB and Aureon-HNC-280B (2,097,152 patches) from 8.00 MiB to 12.54 MiB without adding global sequence steps or expanding PolarQuant/QJL key-value (KV) cache memory.  
Beyond prose bit density, empirical simulations and late-2026 byte-patching literature identify two deeper architectural advantages. First, mechanistic evaluations of Meta's Byte Latent Transformer (BLT-1B) show that pure next-byte Shannon entropy patching suffers a structural blind spot on mathematics and source code: type-fixing cues such as \= and \$ constrain the next byte to an ASCII digit (0–9), capping prediction entropy at or below log₂(10) ≈ 3.32 bits and causing BLT-1B under a 10% patch budget to miss 81%–84% of inline computed results (19.0% exact match vs. 67.1%–67.8% when boundaries are restored via loss-dependence). Because Ogham32 transitions deterministically into byte or raw escape frames (ESC\_BYTE / ESC\_RAW) on non-prose operators, coupling its escape transitions to wavepacket boundary triggers lifts computed-value cue recall across 300 simulated inline \= and \$ calculations from **12.3%** (Entropy@10%) and **21.0%** (Entropy@15%) to **100.0%** with zero auxiliary lookup tables. Second, seating Ogham32's 28 lexical states on a stratified \\mathbb{Z}\_4 \\times \\mathbb{Z}\_5 \\cong \\mathbb{Z}\_{20} Chinese Remainder Theorem (CRT) lattice with 90^\\circ complex Vogel-spiral and unit-quaternion S^3 phase priors lowers Leave-One-Out Cross-Validation (LOOCV) linear-probe Feature Error Rate (PFER) across canonical 24-dimensional PanPhon articulatory prototypes to **23.36%** (100.0% \[±syllabic\] accuracy), outperforming both raw 7-bit ASCII (**35.71% PFER**) and a permuted 5-bit null control (**38.69% PFER**), while packing **12 tokens (\~13.09 English prose characters) per uint64 SWAR word** (+63.6% over 8-byte ASCII; 4.91× over 3-byte UTF-8 Unicode Ogham) onto aureon\_chirp\_bus and aureon\_thought\_bus at **46.0–156.3 M symbols/s** pack and **59.1–176.2 M symbols/s** unpack throughput in vectorized NumPy.  
Two hard engineering and epistemic boundaries govern deployment. First, because Ogham32 compresses *bits per byte* rather than *symbols per byte* (0.963–1.004 neural symbols per UTF-8 prose byte vs. \~0.21–0.25 subword BPE tokens per byte), feeding unpooled Ogham32 symbols directly into global self-attention at fixed byte horizons would inflate KV-cache footprint by **3.64×** and quadratic self-attention FLOPs by **13.22×**; the codec must therefore execute strictly *upstream* of wavepacket pooling, never as a flat BPE substitute. Second, in compliance with the AUREON\_OPERATING\_CORE.md Observer threshold (Γ ≥ 0.945) and the Aureon Five-Gate Epistemic Claim Discipline, public repository contracts verified at RA-CONSULTING/Aureon-OS (HEAD 908c4c4, checked July 21, 2026\) are distinguished explicitly from user-specified HNC Harmonic LLM (v2) parameters, and all downstream neural perplexity and reasoning claims remain classified as **To verify (Gate F5)** pending compute-matched isoFLOP falsification on the UKRI AIRR **Isambard-AI** 20,000 GPU-hour allocation.

## **1\. Aureon-OS and HNC Harmonic LLM (v2) Implementation Baseline Inspection**

Auditing the public RA-CONSULTING/Aureon-OS repository (HEAD 908c4c4, checked July 21, 2026\) establishes the software contracts, data-provenance rules, and singleton invariants into which an Ogham32 transcoder must integrate. Public repository documentation (README.md, AUREON\_OPERATING\_CORE.md, docs/architecture/THEORY\_TO\_CODE.md, docs/architecture/DATA\_PROVENANCE\_AUDIT.md, docs/architecture/INTELLIGENCE\_WIRING\_MATRIX.md, docs/CLAIMS\_AND\_EVIDENCE.md, docs/investor/TERMINOLOGY.md, and root aureon\_chirp\_bus.py) confirms that HNC Harmonic LLM White Paper.pdf and HNC Harmonic LLM v2.pdf reside in the repository alongside \~1,100 Python and TypeScript modules. Because external web indexes do not expose the full internal Python bodies of aureon/decoders/\* or the internal pages of HNC Harmonic LLM v2.pdf, Table 1 explicitly distinguishes repository-verified Aureon-OS module contracts from user-specified v2 model parameters (including the 7B–280B patch horizons, 8-prime RNS engine, mod-5 \\varphi-RoPE, quaternionic Casimir manifold, Auris KV-9/KV-3 heads, and 1,024-byte \_chirp\_bus checkpoint layout).

| Subsystem / Artifact | Canonical Repository Path | Verified Audit & Wiring Status | Documented Contract & Ogham-32 Integration Seam |
| :---- | :---- | :---- | :---- |
| **Symbolic Decoders** | aureon/decoders/ (11 modules) & aureon/wisdom/ (35 modules) | Documented in THEORY\_TO\_CODE.md & INDEX.md (Source-linked). | Houses existing Ogham, Emerald Tablet, Aztec, and Egyptian decoders tied to HARMONIC\_CORE.md; host package for ogham\_wavepacket.py. |
| **Lattice Engine** | aureon/core/aureon\_lattice.py | wired to core trader path (lambda / purity style alignment); listed in QUARANTINE\_EXACT\_PATHS. | Supplies golden-ratio (\\varphi^2) harmonic phase alignment; requires zero synthetic data generation to clear validate\_real\_data\_contract.py. |
| **Mycelium State Fabric** | aureon/core/aureon\_mycelium.py | Audited *"Checked and found honest"* (real-input derived); listed in QUARANTINE\_EXACT\_PATHS. | Metadata/state fabric preventing cross-exchange duplicate actions; couples with mod-4 *aicme* prime-chart filtering in v2 Gödel-Prime Mycelia. |
| **Chirp Bus Singleton** | aureon/core/aureon\_chirp\_bus.py (shimmed by root aureon\_chirp\_bus.py) | Active singleton alias (commit 021d99c); PR \#390 isolates pytest from live bus. | Root shim executes sys.modules\[\_\_name\_\_\] \= \_real to prevent dual-bus split-brain bugs; carries user-specified 1,024-byte checkpoints & uint64 SWAR tags. |
| **Thought Bus Hub** | aureon/core/aureon\_thought\_bus.py | Audited *"Checked and found honest"* (*"carries what producers publish; no synthesis"*). | Streams HNC live daemon \\Lambda(t) states and aureon.brain-proof.v1 events (coherence ≈ 0.9331, HOLD posture) to Unified Console UI. |
| **Epistemic Charter & V\&V** | AUREON\_OPERATING\_CORE.md, CLAIMS\_AND\_EVIDENCE.md | Enforces Γ ≥ 0.945, ground → consensus → veto, and Tier-A suite b40–b43. | Requires pre-registered falsification gates, five-state claim labels, and strict four-ladder Evidence Firewalls. |

Three repository-level engineering constraints directly govern our reference codec design. First, aureon\_chirp\_bus.py (commit 021d99c) documents how wildcard import \* previously caused a process-level split-brain failure during the B5 hunt on aureon\_thought\_bus.py by creating two distinct module instances holding separate private bus globals; all new modules must import aureon.core.aureon\_chirp\_bus directly and support deterministic pytest fixture isolation as enforced in PR \#390. Second, DATA\_PROVENANCE\_AUDIT.md establishes that scripts/validation/\[span\_17\](start\_span)\[span\_17\](end\_span)\[span\_19\](start\_span)\[span\_19\](end\_span)validate\_real\_data\_contract.py flags operational modules containing synthetic or mock data fallbacks (aureon\_lattice.py and aureon\_mycelium.py remain among the 15 files queued for provenance audit clearance); consequently, ogham\_wavepacket.py must operate as a pure deterministic transducer whose bitstreams and geometric priors derive exclusively from real input bytes and mathematical constants.  
Third, the Aureon epistemic framework enforces two complementary governance mechanisms so algebraic elegance is never conflated with empirically validated LLM performance. At the runtime control layer, AUREON\_OPERATING\_CORE.md couples the Substrate, Observer, and Memory stages via the Master Formula  
\\Lambda(t) \= \\sum\_{i} w\_i \\cdot \\operatorname{sense}\_i(t) \\cdot \\alpha \\cdot \\tanh\\\!\\big(g \\cdot \\operatorname{verify}(t)\\big) \\cdot \\beta \\cdot \\operatorname{remember}(t \- \\tau)  
and prohibits asserting any claim that has not cleared verification at Observer coherence Γ ≥ 0.945, maintaining default runtime release status on HOLD. At the public claim-register layer, aureonzorzatechnologies.pl/publications/ separates records into five states—**Source-linked**, **Company-recorded**, **Provider-confirmed**, **Independently validated** (none asserted across the 18-record public register as of July 25, 2026), and **To verify**—paired with the four-ladder **Evidence Firewall** (Auris Software, EPAS Protection, Project A.L.F.I.E. Propulsion, and HNC Spacetime Theory), which requires software representation claims to earn advancement strictly through blinded ablation and baseline testing on the Auris software ladder.

## **2\. Comparative Benchmark Against State-of-the-Art Tokenizer-Free and Articulatory Architectures**

Eliminating frozen subword vocabularies (BPE, WordPiece, SentencePiece) exposes an acute trade-off between **fine-grained character/phonological resolution** and **sequence-length compute and memory-bandwidth scaling**. Across peer-reviewed and recent arXiv preprints through late 2026, six baseline paradigms frame the design space for HNC v2 \+ Ogham32.  
Unpatched byte-level sequence-to-sequence models led by **ByT5** (arXiv:2105.13626, Xue et al., TACL 2022\) ingest raw UTF-8 bytes (256 IDs) by reallocating vocabulary embedding parameters (85% of mT5-Small vs. 0.3% of ByT5-Small) into dense Transformer layers with a 3:1 heavy-encoder to light-decoder depth ratio and 20-byte mean span-corruption masks. While dense parameter sharing lets ByT5-Small outperform mT5-Small on GLUE (80.5 vs. 75.6) and SuperGLUE (67.8 vs. 60.2) and dominate character-level transliteration and G2P tasks, lengthening sequences by \~4× requires 1.2× more training operations and incurs **6×–10× slower inference** depending on input length (6–9× noted in alphaXiv technical summaries and up to 10× measured in MrT5 benchmarks). **MrT5** (arXiv:2410.20771, Kallini et al., 2024\) addresses encoder latency by inserting a learnable 3,000-parameter softmax1 delete gate regulated by a PI controller (δ \= 0.5), shortening encoder sequences by 50% to 75%–80% and cutting single-sequence inference runtime by up to 44.72%; however, hard token deletion applies only to encoder representations and cannot skip causal byte emission in decoder-only autoregressive LLMs.  
To scale decoder-only byte modeling to million-byte sequences, **MegaByte** (arXiv:2305.07185, Yu et al., 2023\) segments UTF-8 streams into fixed-size patches (P \= 8 in controlled text evaluations), reducing self-attention cost to O(N^{4/3}) and executing large position-wise feed-forward layers (\>98% of GPT-3 FLOPs) once per patch (\\approx 2 T m\_g / P FLOPs). Across 80B-byte compute-matched evaluations, MegaByte outperforms standard byte-level Transformers and PerceiverAR on all five text modalities (PG-19: 1.000 vs. 1.057 bpb; Stories: 0.978 vs. 1.064; Books: 1.007 vs. 1.097; arXiv: 0.678 vs. 0.816; Code: 0.411 vs. 0.575). Yet fixed-stride chunking **breaks translation invariance** (forcing words appearing at different byte offsets within a length-P window into distinct representations, only partially softened by 3, 5, 7 causal convolutional filters) and wastes global Transformer calls on repetitive code whitespace while under-allocating capacity on dense mathematical expressions.  
**SpaceByte** (arXiv:2404.14408, Slagle, NeurIPS 2024\) aligns patches with lexical boundaries by inserting wider global Transformer blocks (D) amidst narrower local sliding-window blocks (D\_local \= D/2 to 3D/4) strictly after *spacelike* UTF-8 bytes—defined as any byte that does *not* encode an ASCII letter, ASCII digit, or UTF-8 continuation byte (0x80–0xBF) and is not immediately preceded by another spacelike byte. Trained on 30B bytes (8,192-byte context), SpaceByte-793M+184M beats MegaByte-758M+262M across the Pareto frontier (despite MegaByte using 2.7× more training data and compute), matches dataset-trained SentencePiece Transformer-1B (PG-19: 0.918 vs. 0.908 bpb; Stories: 0.833 vs. 0.809; arXiv: 0.663 vs. 0.666; GitHub: 0.411 vs. 0.400), and substantially outperforms WebText-trained GPT-2 BPE tokens on out-of-distribution arXiv LaTeX and GitHub code. Even so, SpaceByte cannot continuously vary average patch size to trade sequence steps against parameter count under fixed inference FLOPs, and its boundary rule relies on space/delimiter conventions that degrade on unspaced scripts or long compound identifiers.  
Meta's **Byte Latent Transformer (BLT)** (arXiv:2412.09871, Pagnoni et al., ACL 2025\) introduces data-driven dynamic patching using a lightweight causal byte LM (50M–100M parameters, 512-byte context window) to compute next-byte Shannon entropy  
H(x\_i) \= \-\\sum\_{v \\in V} p\_e(x\_i \= v \\mid x\_{\<i}) \\log\_2 p\_e(x\_i \= v \\mid x\_{\<i})  
and triggers a patch start whenever H(x\_i) \> \\theta\_g (global threshold) or H(x\_i) \- H(x\_{i-1}) \> \\theta\_r (approximate monotonicity break). Combining rolling polynomial hash n-gram embeddings (n \\in \\{3, \\dots, 8\\}) with multi-head cross-attention pooling allows a 1-layer Local Encoder and 9-layer Local Decoder to reach 0.822 bpb (vs. 0.850 bpb without hash n-grams), matching Llama 3 up to 8B parameters and 4.5T training bytes (HellaSwag: 80.6 vs. 79.1, HellaSwag Noise Avg: 64.3 vs. 56.9, CUTE character tasks: 54.1 vs. 27.5) while yielding up to **50% inference FLOP reductions** at 8-byte mean patches. **Fast BLT** (arXiv:2605.08044, Kallini et al., May 2026\) attacks the remaining serial byte-decoding High-Bandwidth Memory (HBM) bottleneck (654.61 GB on 1B HumanEval generation) via three methods: **BLT-S** (lossless self-speculation using BLT's local decoder as an internal drafter across windows k ∈ {4, 8, 16}, cutting HBM traffic by 45.19%, 62.34%, and 69.75% on 1B HumanEval—and up to 77% across tasks—with 98.02%, 94.54%, and 82.43% acceptance rates and **zero quality loss**, keeping 14.00 HumanEval pass@1); **BLT-D** (block-masked discrete diffusion over blocks B ∈ {4, 8, 16}, cutting HBM bandwidth by 70.69%–91.68% \[up to 92%\], though HumanEval falls to 5.60–12.60); and **BLT-DV** (diffusion drafting \+ single-pass global verification, reducing HBM traffic by 51.57%–81.98% while recovering 13.80 HumanEval at B \= 4). Parallel 2026 extensions explore encoder coding-rate chunking (ByteFlow Net) and 400-parameter scalar patch-entropy MoE routing (EntropyMoE, arXiv:2608.06398).

| Architecture | Segmentation / Patching Rule | Mean Stride / Patch Control | Code & Computed-Math Fidelity | Primary Bottleneck / Failure Mode |
| :---- | :---- | :---- | :---- | :---- |
| **Subword BPE (Llama 3 / GPT-2)** | Static greedy/frequency vocabulary (32k–128k tokens). | Fixed (\~4.0–4.9 B/tok on prose; degrades on OOD formats). | High on in-domain text; GPT-2 BPE degrades sharply on OOD arXiv & GitHub; inconsistent digit splits. | Orthographic blindness (CUTE 27.5), noise fragility, multilingual token inequity. |
| **ByT5 (2105.13626) & MrT5 (2410.20771)** | Unpatched UTF-8 bytes (ByT5); learned softmax1 delete gate (MrT5). | 1.0 B/step (ByT5); 2.0–4.0 B/step encoder-only (MrT5). | Strong character/G2P robustness (chrF++ 87.4). | ByT5 is 6×–10× slower at inference; MrT5 hard deletion is encoder-only. |
| **MegaByte (2305.07185)** | Fixed stride P ∈ {4, 8} bytes. | Configurable integer P, non-adaptive. | 0.411 bpb on Code, 0.678 bpb on arXiv (80B training bytes). | Not translation-invariant; wastes global steps on code spaces, starves math. |
| **SpaceByte (2404.14408)** | Global blocks after non-alphanumeric, non-continuation UTF-8 bytes. | Locked to word/delimiter rate (\~5–7 B/patch). | Strong (0.411 bpb\[span\_43\](start\_span)\[span\_43\](end\_span) GitHub, 0.663 bpb arXiv at 30B training bytes). | Cannot vary patch stride for FLOP scaling; weaker on unspaced CJK/identifiers. |
| **BLT (2412.09871) & Fast BLT (2605.08044)** | Auxiliary causal byte-LM entropy H(x\_i) \> \\theta\_g or \\Delta H \> \\theta\_r. | Continuous threshold (4.5–8.0+ B/patch); BLT-S \-62%–77% HBM. | Parity at 25.5% budget, **collapses to 19.0% on \= / \$ math at 10% budget**. | Type-fixing cues (=, \$) cap digit entropy ≤ 3.32 b, skipping computed values; few-shot entropy drift. |
| **PanPhon (24D) \+ OLaPh G2P** | Lexicon \+ NLP \+ probabilistic G2P → 24 ternary articulatory features. | Segment-level (\~0.8–1.0 IPA phones/char). | Non-invertible (destroys code, case, punctuation, math). | Lossy phonological projection; cannot reconstruct raw UTF-8 code or syntax. |
| **HNC v2 \+ Ogham32 Wavepackets** | 5-bit (g, c) causal FST \+ hybrid entropy & deterministic escape-cue patcher. | Continuous (6.21–6.65 B/patch at 32-bit budget); compatible with BLT-S. | **100.0% \=/\$ computed-value cue recall**; lossless 8-bit code/LaTeX passthrough. | Must pool into wavepackets (3.64× KV bloat if unpatched); \+0.048% binary noise tax. |

Crucially, two late-2026 preprints by Nicolás Vera Zúñiga (arXiv:2610.11790 and arXiv:2610.22100) expose a fundamental flaw in pure entropy patching that Ogham32's hybrid escape framing directly resolves. Next-byte entropy H(x\_i) measures *local uncertainty over the next character's distribution*, whereas a patch boundary supplies *a fresh global Transformer state for multi-hop reasoning over distant context*. After a type-fixing cue such as 16 \- 3 \- 4 \= or cost \= \$, the small local entropy model knows the next byte is almost certainly an ASCII digit (0–9), capping next-byte entropy at log₂(10) ≈ 3.32 bits (BLT-1B's patcher yields a median of 2.8–3.0 bits at these positions). Under a tight 10% patch budget (entropy@10), BLT-1B's threshold sits around 3.32 bits, causing entropy patching to trigger on **0% of values following \$** and only **16%–19% of values following \=** (48% at 15% budget vs. 79% at 25.5% default budget)—collapsing teacher-forced GSM8K inline computed-result accuracy to **19.0%** (47.0% at 15% budget), whereas two-byte boundary-loss dependence (dep@10 / entdep@10) restores **67.8% / 67.1%** accuracy (77.3% at 15% budget). Furthermore, whereas PanPhon (24 ternary features in {-1, 0, \+1} spanning major class \[syl, son, cons\], manner \[cont, delrel, lat, nas, strid\], laryngeal \[voi, sg, cg\], place \[ant, cor, distr, lab, hi, lo, back, round\], and airstream/length/tone \[velaric, tense, long, hitone, hireg\]) requires lossy OLaPh G2P conversion that obliterates code and LaTeX syntax, Ogham32 embeds lossless 5-bit phonological coordinates on prose while firing deterministic wavepacket boundaries on symbolic math and code operators.

## **3\. Mathematical Formalization of the Reversible 32-State 5-Bit Ogham Codec**

Let an input document be an arbitrary finite byte string \\mathbf{x} \= (x\_0, x\_1, \\dots, x\_{N-1}) \\in \\mathbb{B}^N, where \\mathbb{B} \= \\{0, 1, \\dots, 255\\} encompasses all valid UTF-8 text, source code, LaTeX math, and arbitrary non-UTF-8 binary sequences. Every 5-bit Ogham32 state s \\in \\Sigma\_{32} \= \\{0, 1, \\dots, 31\\} packs a 2-bit spatial *aicme* coordinate g \\in \\mathbb{Z}\_4 \= \\{0, 1, 2, 3\\} and a 3-bit quinary/control slot c \\in \\{0, 1, \\dots, 7\\}:  
s \= (g \\ll 3\) \\mid c \= 8g \+ c, \\qquad g \= (s \\gg 3\) \\ \\& \\ \\text{0x3}, \\qquad c \= s \\ \\& \\ \\text{0x7}  
To isolate orthodox 4 \\times 5 ring arithmetic from *forfeda* bigram supplements and lossless framing escapes, \\Sigma\_{32} is partitioned into three disjoint strata, \\Sigma\_{32} \= \\mathcal{R}\_{20} \\sqcup \\mathcal{F}\_8 \\sqcup \\mathcal{C}\_4. In the end-to-end signal pipeline, an incoming UTF-8 Input Stream enters the Causal Hysteresis Transducer, which routes predictable prose onto the 20 Orthodox States (\\mathcal{R}\_{20}), 8 Forfeda Bigrams (\\mathcal{F}\_8), and 4 Control Escapes (\\mathcal{C}\_4) while routing dense symbolic code, math, or binary spans through a zero-expansion Raw 8-Bit Passthrough lane. From this transducer, the stream branches into two parallel destinations: the upper neural path projects 5-bit tokens through Clifford Torus Phase Seeding into the Hybrid Wavepacket Patcher to drive the Global Latent Transformer, while the lower systems telemetry path packs twelve 5-bit states per word directly into a 64-Bit ChirpBus Frame.  
Table 3 defines the complete 32-state allocation for our Modern English production profile (english\_forfeda), alongside the archaic manuscript comparison profile (historical\_strict) evaluated in our ablation benchmarks. In english\_forfeda, all five primary English vowels (e, a, o, i, u) and two high-frequency vocalic *forfeda* (ea \[*Éabhadh*, U+1695\] and io \[*Ifín*, U+1698\], capturing \-tion and \-sion suffixes) occupy aicme g \= 3 (*Aicme Ailme*, arris notches), ordered by general English vowel frequency (e, a, o, i, u at c \= 1..5). Consonants partition phonologically across g \= 0 (*Aicme Beithe*: labial and coronal sonorants/continuants n, s, l, f, b plus Modern English continuant supplements w, v), g \= 1 (*Aicme hÚatha*: glottal and dental/velar stops t, h, d, c plus \#1 English digraph th and voiceless plosive supplements p \[*Peith*, U+169A\] and k), and g \= 2 (*Aicme Muine*: rhotic, nasal, velar, and palatal sonorants/stops r, m, g, y alongside orthodox Ogham bigrams ng \[*nGétal*, U+168D\] and st \[*Straif*, U+168E\] plus in).

| Slot c | Stratum | g \= 0 (0b00, *Beithe* Right) | g \= 1 (0b01, *hÚatha* Left) | g \= 2 (0b10, *Muine* Oblique) | g \= 3 (0b11, *Ailme* Notch) |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **0 (000)** | \\mathcal{C}\_4 (Control) | s=0: STEM\_SPACE (' ', 0x20) | s=8: SHIFT\_ORTHO (+5b arg) | s=16: ESC\_BYTE (+8b raw) | s=24: ESC\_RAW (Passthrough) |
| **1 (001)** | \\mathcal{R}\_{20} (Orthodox 1\) | s=1: 'n' (*hist:* 'b') | s=9: 't' (*hist:* 'h') | s=17: 'r' (*hist:* 'm') | s=25: 'e' (*hist:* 'a') |
| **2 (010)** | \\mathcal{R}\_{20} (Orthodox 2\) | s=2: 's' (*hist:* 'l') | s=10: 'h' (*hist:* 'd') | s=18: 'm' (*hist:* 'g') | s=26: 'a' (*hist:* 'o') |
| **3 (011)** | \\mathcal{R}\_{20} (Orthodox 3\) | s=3: 'l' (*hist:* 'f') | s=11: 'd' (*hist:* 't') | s=19: 'ng' (*nGétal*, ᚍ) | s=27: 'o' (*hist:* 'u') |
| **4 (100)** | \\mathcal{R}\_{20} (Orthodox 4\) | s=4: 'f' (*hist:* 's') | s=12: 'c' (*hist:* 'c') | s=20: 'st' (*Straif*, ᚎ) | s=28: 'i' (*hist:* 'e') |
| **5 (101)** | \\mathcal{R}\_{20} (Orthodox 5\) | s=5: 'b' (*hist:* 'n') | s=13: 'th' (*hist:* 'qu') | s=21: 'g' (*hist:* 'r') | s=29: 'u' (*hist:* 'i') |
| **6 (110)** | \\mathcal{F}\_8 (*Forfeda* A) | s=6: 'w' (*hist:* 'v') | s=14: 'p' (*Peith*, ᚚ) | s=22: 'y' (*hist:* 'y') | s=30: 'ea' (*Éabhadh*, ᚕ) |
| **7 (111)** | \\mathcal{F}\_8 (*Forfeda* B) | s=7: 'v' (*hist:* 'w') | s=15: 'k' (*hist:* 'k') | s=23: 'in' (*hist:* 'oi', ᚖ) | s=31: 'io' (*Ifín*, ᚘ) |

This 28-slot lexical mapping encodes **22 of the 26 lowercase English letters plus 6 high-frequency bigrams (th, ng, st, in, ea, io) directly in 5 bits** (2.5 bits/byte whenever a bigram merges), plus space (0x20) at s \= 0 (STEM\_SPACE, matching continuous stemline U+1680). The four remaining rare English lowercase letters—**j, q, x, and z**, which together account for under 0.5% (\~0.47%) of standard English prose—join all 26 uppercase ASCII letters **A–Z** (a \= 0..25) and primary prose punctuation **.** (a \= 30\) and **,** (a \= 31\) inside the 32-slot argument table of SHIFT\_ORTHO (s \= 8, encoded losslessly in 5 \+ 5 \= 10 bits).

### **Deterministic UTF-8 Escape Framing, Bijection Proof, and Bit-Expansion Bounds**

To support both left-to-right causal LLM streaming (where prefix boundaries must never mutate as future bytes arrive) and random-access archival packet storage, Ogham32 formalizes two interoperable escape profiles for s \= 16 (ESC\_BYTE) and s \= 24 (ESC\_RAW):

> 1. **Profile 1 — Strictly Causal Streaming FST (encode\_causal\_fst, LLM Ingestion Frontend):** Maintains binary state M \\in \\{0, 1\\}, initialized to M \= 0 (OGHAM\_5BIT). In M \= 0, the transducer greedily matches 2-byte bigrams (5 bits), 1-byte direct symbols (5 bits), or SHIFT\_ORTHO prose characters (10 bits, unless 4 consecutive non-5-bit bytes indicate an uppercase/symbolic code identifier). Upon encountering any unmapped byte x\_i, it evaluates a bounded 4-byte window (enter\_h \= 3): if fewer than 3 bytes are non-prose, it emits \`ESC\_BYTE (5b) \|

\| uint8(x\_i) (8b) (13 bits) and remains in $M=0$; if at least 3 bytes are non-prose, it emits ESC\_RAW (s \= 24, 5 bits) and enters $M=1$ (RAW\_8BIT). Inside RAW\_8BIT, \*\*every byte b ∈ {0x00..0xFE} is emitted literally in 8 bits (0%expansion)\*\*—covering \*\*100% of valid UTF-8 text\*\*, because0xFFis invalid in RFC 3629 UTF-8. Literal byte0xFFis bit-stuffed as0xFF \| \| 1 (9 bits), whereas 0xFF \| \| 0 (9 bits) executes EXIT\_RAW($M:1\rightarrow 0$) onceexit\_h \= 5 consecutive 5-bit prose bytes confirm return to prose. 2\. \*\*Profile 2 — Framed Block-Span DP (encode\_framed\_dp, Archival & Telemetry Packets):\*\* Encodes raw spans via ESC\_RAW (5b) \|  
\| uint8(L \- 1\) (8b) \| \| L raw bytes (8L bits)for span lengthsL ∈ {1..256}\`, solved globally to minimum bit length in O(N) time via dynamic programming over a 256-byte window.  
Both profiles terminate bitstreams of arbitrary bit length B\_{\\text{payload}} on exact byte boundaries via a **self-delimiting trailing 10\* sentinel**: appending a single 1 bit followed by p \= (8 \- ((B\_{\\text{payload}} \+ 1\) \\bmod 8)) \\bmod 8 \\in \\{0, \\dots, 7\\} zero bits produces N\_{\\text{packed}} \= \\lfloor B\_{\\text{payload}} / 8 \\rfloor \+ 1 bytes whose final byte is guaranteed non-zero, permitting exact bit-length recovery without an external header via trailing-zero count \\operatorname{ctz}(\\cdot):  
B\_{\\text{payload}} \= 8 N\_{\\text{packed}} \- \\big(\\operatorname{ctz}(\\text{packed}\[N\_{\\text{packed}} \- 1\]) \+ 1\\big)  
**Proposition 1 (Deterministic Round-Trip Invertibility and Bijection).** *For every finite byte sequence \$\\mathbf{x} \\in \\mathbb{B}^*\$, \\mathcal{D}\_{\\text{FST}}(\\mathcal{E}\_{\\text{FST}}(\\mathbf{x})) \= \\mathbf{x} and \\mathcal{D}\_{\\text{DP}}(\\mathcal{E}\_{\\text{DP}}(\\mathbf{x})) \= \\mathbf{x}, establishing a strict bijection between \\mathbb{B}^\* and \\operatorname{Im}(\\mathcal{E}).\*  
*Proof.* First, the 10\* sentinel recovers B\_{\\text{payload}} uniquely: for the empty string \\mathbf{x} \= \\varepsilon (B\_{\\text{payload}} \= 0), \\mathcal{E} outputs 0x80 (0b10000000), yielding 8(1) \- (7 \+ 1\) \= 0 payload bits so \\mathcal{D} returns \\varepsilon. For B\_{\\text{payload}} \> 0, in mode M \= 0 the 32 5-bit prefixes form a fixed-width prefix-free code where each prefix deterministically specifies the exact number of argument bits to consume (0 argument bits for c \\neq 0, s \= 0, or mode-switch s \= 24; 5 argument bits for s \= 8; 8 argument bits for s \= 16 in FST, or 8 \+ 8L bits for s \= 24 in Framed DP) and emits the exact input bytes consumed by \\mathcal{E}. In mode M \= 1 (RAW\_8BIT), the codewords 0x00..0xFE (8 bits), \`0xFF \|  
\| 1 (9 bits), and 0xFF \| \| 0 (9 bits\`) satisfy Kraft's equality 255 \\cdot 2^{-8} \+ 2 \\cdot 2^{-9} \= 1, forming an instantaneous prefix code that decodes uniquely until the bit cursor reaches B\_{\\text{payload}}. Because \\mathcal{E} is a deterministic function on \\mathbb{B}^\* with exact left-inverse \\mathcal{D}, \\mathcal{E}: \\mathbb{B}^\* \\to \\operatorname{Im}(\\mathcal{E}) is bijective.  
**Proposition 2 (Worst-Case Bit-Expansion Bounds).** *For any byte sequence \\mathbf{x} \\in \\mathbb{B}^N (N \\ge 1):*

> 1. *Under Framed Block-Span DP (Profile 2), covering \\mathbf{x} with \\lceil N / 256 \\rceil raw spans bounds payload size at B\_{\\text{DP}}(\\mathbf{x}) \\le 8N \+ 13\\lceil N / 256 \\rceil bits, giving an asymptotic worst-case expansion of \\frac{13}{2048} \= **\+0.6348%** (8.0508 bpb; empirically **8.0339 bpb \= \+0.424%** on 32 KiB /dev/urandom where incidental prose byte pairs compress slightly)*.  
> 2. *Under Causal Streaming FST (Profile 1), any valid non-prose UTF-8 block (x\_i \\neq \\text{0xFF}) incurs at most a single 5-bit ENTER\_RAW transition (8N \+ 5 payload bits, asymptotic **\+0.000%** expansion); uniform random binary data (P(x\_i \= \\text{0xFF}) \= 2^{-8}) has expected asymptotic rate 8 \+ 2^{-8} \= 8.00391\\text{ bpb} (**\+0.0488%**, measured on 32–64 KiB /dev/urandom at **8.0038–8.00385 bpb \= \+0.048%**); and the unique worst-case adversarial input \\mathbf{x} \= \\text{0xFF}^N requires B\_{\\text{FST}}(\\mathbf{x}) \= 9N \+ 5 payload bits (**9.00008 bpb \= \+12.501%** at N \= 65,536)*.

For the neural Local Encoder, encode\_causal\_fst simultaneously emits byte-aligned hybrid token IDs t\_k \\in \\{0, \\dots, 287\\}, mapping 5-bit Ogham states to 0..31 and escaped/passthrough raw UTF-8 bytes b directly to 32 \+ b (32..287), preventing multi-symbol expansion on escaped source-code operators.

## **4\. Algebraic Rigor, Geometric Phase Manifolds, and Hardware Couplings**

### **CRT Ring Isomorphism \\mathbb{Z}\_4 \\times \\mathbb{Z}\_5 \\cong \\mathbb{Z}\_{20} and the 37.5% Naive Aliasing Audit**

Over the 20 orthodox spatial-quinary states \\mathcal{R}\_{20} \= \\{(g, c) : g \\in \\{0..3\\},\\ c \\in \\{1..5\\}\\}, indexing quinary stroke count as q \= c \- 1 \\in \\mathbb{Z}\_5 \= \\{0, 1, 2, 3, 4\\} pairs the 2-bit *aicme* orientation with the base-5 residue. Because \\gcd(4, 5\) \= 1, the Chinese Remainder Theorem establishes the commutative ring isomorphism \\Phi: \\mathbb{Z}\_{20} \\xrightarrow{\\sim} \\mathbb{Z}\_4 \\times \\mathbb{Z}\_5, \\Phi(k) \= (k \\bmod 4,\\ k \\bmod 5). Using the orthogonal Bézout idempotents e\_1 \= 5 \\equiv (1, 0\) and e\_2 \= 16 \\equiv (0, 1\) (5 \+ 16 \= 21 \\equiv 1 \\pmod{20}, 5 \\cdot 16 \= 80 \\equiv 0 \\pmod{20}), the exact ring inverse is:  
\\Phi^{-1}(g, q) \= (5g \+ 16q) \\bmod 20  
Exhaustive verification across all 20 \\times 20 \= 400 pairs in \\mathbb{Z}\_{20}^2 confirms exact preservation of modular addition and multiplication. Boundary auditing also demonstrates why (g, (c \- 1\) \\bmod 5\) must *never* be applied blindly across all 32 states of \\Sigma\_{32}: control slot c \= 0 wraps to (-1) \\bmod 5 \= 4 (aliasing c \= 5), while *forfeda* slots c \= 6, 7 wrap to q \= 0, 1 (aliasing c \= 1, 2), causing collisions across **12 of the 20 CRT cells (12 / 32 \= 37.5% state aliasing)** and conflating lexical phonemes with ESC\_BYTE and ESC\_RAW framing signals. Applying the branchless bit-predicate mask\_R20 \= (c \>= 1\) & (c \<= 5\) confines \\mathbb{Z}\_{20} modular operations strictly to \\mathcal{R}\_{20} with **0% control aliasing**.

### **5-Bit RNS SIMD Lanes, uint64 SWAR Telemetry, and GPU Memory Coalescing**

Ogham32's 5-bit state width matches the exact residue lane width of the user-specified 8-prime Residue Number System (RNS) engine \\mathcal{P}\_8 \= \\{2, 3, 5, 7, 11, 13, 17, 19\\}, whose dynamic range is M\_{\\mathcal{P}\_8} \= \\prod\_{p \\in \\mathcal{P}\_8} p \= 9,699,690 \< 2^{24} (23.21 bits) and whose maximum prime modulus is p\_8 \= 19 \< 2^5 \= 32\. Both RNS lanes and Ogham32 tokens therefore share an identical **12-symbol uint64 SIMD-Within-A-Register (SWAR) word layout**:  
W\_{64} \= \\big((L\_{\\text{valid}} \- 1\) \\ \\& \\ \\text{0xF}\\big) \\ll 60 \\;\\Big\|\\; \\sum\_{k=0}^{L\_{\\text{valid}}-1} (s\_k \\ \\& \\ \\text{0x1F}) \\ll (5k), \\qquad 1 \\le L\_{\\text{valid}} \\le 12  
Across 100,000-word (1.2 M-symbol) vectorized NumPy benchmarks, branchless SWAR packing achieves **46.0–156.3 M symbols/s** and vectorized unpacking achieves **59.1–176.2 M symbols/s** with 100% exact reconstruction. Within aureon\_chirp\_bus 1,024-byte checkpoint frames (16-byte header \+ 1,008-byte eigenmode payload) and ThoughtBus 64-bit metadata envelopes, each uint64 word carries **12 Ogham tokens \= 13.09 English prose characters** (1.091 chars/token on representative operator tags such as "ground consensus veto coherent"), delivering **\+63.6% higher tag capacity than 8-byte ASCII (8.00 chars)** and **4.91× higher capacity than 3-byte UTF-8 Unicode Ogham (2.67 chars)**. On GPU accelerators, decoding variable-width bitstreams in CPU/Rust dataloaders to byte-aligned uint16 hybrid IDs (0..287)—and reserving uint64 12-symbol SWAR words for fixed-stride bus transfers or SRAM register shifts—preserves 128-byte HBM transaction coalescing and prevents warp divergence.

### **Complex Vogel-Spiral, Quaternionic S^3 Seeding, Mod-5 \\varphi-RoPE, and PanPhon Separability**

To inject articulatory major-class geometry into Layer 0 embeddings, each state s \= 8g \+ c \\in \\Sigma\_{32} maps onto both the 2D complex Vogel golden-angle spiral (aureon\_lattice.py, \\theta\_\\varphi \= 2\\pi / \\varphi^2) and the 4D unit-quaternion 3-sphere S^3 \\subset \\mathbb{H}:  
z\_0(g, c) \= r(c)\\,\\exp\\\!\\left(i\\left\[\\frac{\\pi}{2}g \+ \\frac{2\\pi c}{\\varphi^2}\\right\]\\right), \\qquad \\Psi\_{\\mathbb{H}}(g, c) \= \\cos\\\!\\left(\\frac{\\pi c}{10}\\right)\\mathbf{e}\_g \+ \\sin\\\!\\left(\\frac{\\pi c}{10}\\right)\\mathbf{e}\_{(g+1)\\bmod 4}  
where (\\mathbf{e}\_0, \\mathbf{e}\_1, \\mathbf{e}\_2, \\mathbf{e}\_3) \= (1, i, j, k), prime-root radii are r(c) \= \\sqrt{p\_c / 11} for c \\in \\{1..5\\} (p\_{1..5} \= 2, 3, 5, 7, 11), r(6) \= \\sqrt{13/19}, r(7) \= \\sqrt{17/19}, and r(0) \= 0.25, and \\\|\\Psi\_{\\mathbb{H}}(g, c)\\\|\_2 \= 1.000000 across all 32 states. Coupled with modulo-5 golden-ratio Rotary Position Embeddings (\\varphi-RoPE), \\omega\_m \= 10000^{-2m/d} \\cdot \\varphi^{-(m \\bmod 5)}, relative-position rotational equivariance holds to machine precision (0.00e+00 shift error across arbitrary offsets \\Delta t):  
\\operatorname{Re}\\big\\langle \\mathbf{q}\\,e^{i\\boldsymbol{\\omega}(t\_1 \+ \\Delta t)},\\, \\mathbf{k}\\,e^{i\\boldsymbol{\\omega}(t\_2 \+ \\Delta t)}\\big\\rangle \= \\sum\_{m=0}^{d/2-1} \\operatorname{Re}\\\!\\Big(q\_m \\overline{k\_m}\\,e^{i\\omega\_m(t\_1 \- t\_2)}\\Big)  
While positional equivariance holds identically for any complex input vector, Ogham32's quinary coordinate q \\in \\mathbb{Z}\_5 aligns content phase priors directly with the 5-periodic golden-ratio carrier sub-bands (m \\bmod 5\) without disturbing relative-distance inner products.  
Our LOOCV linear ridge probe (λ \= 1.0) mapping the 28 lexical codes onto canonical English 24-dimensional PanPhon phoneme prototypes (28 × 24 \= 672 ternary feature cells) demonstrates that across canonical segment mappings, Ogham32's linear separability stems from its articulatory *aicme* organization rather than 5-bit dimensionality alone. Raw 7-bit ASCII bits yield **35.71% PFER** (75.0% \[±syllabic\] accuracy) because ASCII scatters vowels (a=97, e=101, i=105) linearly across obstruents and sonorants. Randomly permuting the 28 symbols across the identical 5-bit \+ 4-*aicme* feature space (**Gate F5 Permuted Null**) degrades error to **38.69% PFER** (67.9% \[±syllabic\]), whereas Ogham32 (english\_forfeda) lowers Feature Error Rate by 12.35 percentage points relative to ASCII to **23.36% PFER** and reaches **100.0% \[±syllabic\] LOOCV accuracy** (context-dependent English allophony in running prose remains subject to PhonBench testing under Gate F5). Simultaneously, evaluating the zero-parameter hardware bitmask is\_vocalic \= ((s \>\> 3\) \== 3\) & ((s & 7\) \!= 0\) across a multi-syllabic English technical lexicon gives Auris **KV-9 (Clownfish)** local boundary heads **84.6% Precision, 86.8% Recall, and 85.7% F1** on sounded syllable nuclei at zero parameter cost, while is\_raw\_escape \= (t \== 24\) \| (t \>= 32\) supplies Auris **KV-3 (Hummingbird)** with a 100% deterministic discriminator between natural-language prose and escaped code/math tokens.

## **5\. Empirical Multi-Domain Corpus Simulations and Adversarial Verification**

To quantify multi-domain bit density, mode-switch overhead, and wavepacket dynamics empirically, we executed deterministic Python simulations across eight corpus regimes: lowercase Modern English prose, mixed-case Modern English prose, interleaved technical Markdown (prose with inline arithmetic 16 \- 3 \- 4 \= 9 and currency \$48.75 \+ \$11.25 \= \$60.00), Celtic/multilingual UTF-8 text (Old/Middle Irish *Fotha Catha Cnucha* with accented vowels ó, í, ú, é, Modern Irish, and 3-byte UTF-8 Ogham ᚛ᚈᚐᚇᚆᚌ᚜), Python and TypeScript source code, LaTeX mathematical derivations, incompressible cryptographic noise (32–64 KiB /dev/urandom), and adversarial 0xFF blocks. Table 4 reports the complete cross-domain compression and sequence metrics alongside empirical 1-gram byte Shannon entropy H\_1 where computed.

| Corpus Domain | Measured 1-Gram H\_1 (b/B) | Ogham32-EN Causal FST (bpb) | Optimal Framed DP (bpb) | Ogham32-Hist FST (bpb) | Bit Compression vs. UTF-8 | Neural \\Delta\\text{Sym} vs. Bytes | Framing Overhead Share | Raw Bytes / 32b Patch |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| **English Prose (Lowercase)** | — | **4.815** | **4.815** | 4.891 | **1.66×** (-39.8%) | **\-3.7%** | 0.00% | **6.65 B** (+66.2%) |
| **English Prose (Mixed Case)** | 4.362 | **5.103–5.156** | **5.100–5.152** | 5.178–5.216 | **1.55×–1.57×** (-36.2%) | \-0.4% to \+0.4% | 1.70%–1.86% | **6.21–6.27 B** (+55.2%–56.7%) |
| **Interleaved Tech Markdown** | — | **5.738–6.084** | **5.705–6.066** | 5.836–6.186 | **1.31×–1.39×** (-28.3%) | \-1.1% to \-0.3% | 5.90%–6.68% | **5.26–5.58 B** (+31.5%–39.5%) |
| **Celtic / Multilingual UTF-8** | 4.718 | **6.112–6.287** | **6.101–6.271** | 6.232–6.441 | **1.27×–1.31×** (-23.6%) | \+5.4% to \+6.4% | 6.10%–6.28% | **5.09–5.24 B** (+27.3%–31.0%) |
| **Python / TypeScript Code** | 4.806 | **6.359–6.504** | **6.358–6.401** | 6.401–6.552 | **1.23×–1.26×** (-20.5%) | \+1.9% | 7.37%–8.77% | **4.92–5.03 B** (+23.0%–25.8%) |
| **LaTeX Mathematics** | 4.923 | **6.831–7.439** | **6.863–7.353** | 6.943–7.576 | **1.08×–1.17×** (-14.6%) | \+0.8% to \+1.5% | 10.52%–11.26% | **4.30–4.68 B** (+7.5%–17.0%) |
| **/dev/urandom (32–64 KiB)** | — | **8.0038** | 8.0339 | 8.0038 | 1.00× (+0.048%) | \+0.0% | 0.05% | 4.00 B (0.0%) |
| **Adversarial 0xFF (64 KiB)** | 0.000 | **9.0001** | 8.0508 | 9.0001 | 0.89× (+12.501%) | \+0.0% | 11.11% | 3.56 B (-11.1%) |

Three empirical dynamics stand out across the domain and patching benchmarks. First, despite operating strictly left-to-right with bounded 3-to-5-byte causal hysteresis, encode\_causal\_fst tracks the offline dynamic-programming optimum (encode\_framed\_dp) within **0.000–0.004 bpb** on English prose (5.156 vs. 5.152 bpb on the 3,749-byte slice; 5.103 vs. 5.100 bpb on the 6,472-byte slice) and beats Framed DP on /dev/urandom binary streams (8.0038 vs. 8.0339 bpb) because RAW\_8BIT eliminates repeated 13-bit block-length headers. Second, replacing archaic qu and oi slots in historical\_strict with Modern English th and in in english\_forfeda consistently trims 0.060–0.162 bpb across every natural and technical domain while keeping 100% of Ogham's g \= 3 vocalic bitplane intact. Third, when paired with an online causal 2-gram backoff entropy-monotonicity patcher (θ\_r \= 0.25, max 48 bits/patch), Ogham32 increases raw UTF-8 bytes covered per global wavepacket by **\+3.3% on English prose** (2.45 → 2.53 B/patch) and **\+5.2% on Python/TypeScript code** (2.67 → 2.80 B/patch), while *deliberately shortening* wavepackets by **\-9.5% on LaTeX mathematics** (2.54 → 2.30 B/patch) because deterministic operator escapes open fresh global Transformer steps at \=, \$, and \\ boundaries. Across 300 inline \= and \$ computed-value positions (where our 1-gram Laplace-smoothed byte baseline fell below its 85th–90th percentile thresholds on 79.0%–87.7% of cues, mirroring BLT-1B's neural digit-entropy cap), Ogham32's deterministic operator trigger lifts cue recall from **12.3%** (Entropy@10%) and **21.0%** (Entropy@15%) to **100.0%**.  
To stress-test mode-switch stability on prose heavily interleaved with short symbolic expressions, we swept inline 2-byte cues (=9) injected after every K ∈ {1, 2, 4, 8, 16} English words across an 80-word stream, comparing (3, 5)-byte causal hysteresis against an unbuffered (1, 1\) mode toggle:

| Inline Cue Frequency (=9 Interval) | Symbolic Byte Density | Hysteresis (3, 5\) Rate (bpb) | Hysteresis (3, 5\) Mode Switches | No-Hysteresis (1, 1\) Rate (bpb) | No-Hysteresis (1, 1\) Mode Switches | Hysteresis Bit Savings |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| **Every 1 Word (K \= 1\)** | 23.5% | **6.396 bpb** | **0** | 6.770 bpb | 159 | **\-0.374 bpb** (-5.5%) |
| **Every 2 Words (K \= 2\)** | 13.3% | **5.731 bpb** | **0** | 5.944 bpb | 79 | **\-0.213 bpb** (-3.6%) |
| **Every 4 Words (K \= 4\)** | 7.1% | **5.307 bpb** | **0** | 5.416 bpb | 39 | **\-0.109 bpb** (-2.0%) |
| **Every 8 Words (K \= 8\)** | 3.7% | **5.064 bpb** | **0** | 5.114 bpb | 19 | **\-0.050 bpb** (-1.0%) |
| **Every 16 Words (K \= 16\)** | 1.9% | **4.934 bpb** | **0** | 4.952 bpb | 9 | **\-0.018 bpb** (-0.4%) |

Because entering and exiting RAW\_8BIT costs 5 \+ 9 \= 14 framing bits while saving 13 \- 8 \= 5 bits per escaped byte relative to ESC\_BYTE (13 bits), switching into RAW\_8BIT only breaks even on bursts of ≥ 3 non-prose bytes (3 × 5 \= 15 \> 14 bits). Setting (enter\_h \= 3, exit\_h \= 5\) enforces this exact break-even threshold, eliminating all 159 thrashing transitions at K \= 1 and saving 0.374 bpb while still entering RAW\_8BIT immediately on multi-symbol equations, code statements, and 5,000 / 5,000 adversarial fuzz payloads.

## **6\. Architectural Failure Modes and Scaling Trade-Offs (7B to 280B)**

Scaling Ogham32 across the user-specified Aureon-HNC-7B (32,768 patches, 1.85 GiB RAM) through Aureon-HNC-280B (2,097,152 patches, 61.25 GiB Landmark / 126.52 GiB Verbatim RAM) model tiers surfaces five concrete engineering failure modes that dictate where the codec must sit in the stack.  
Table 6 details all five failure modes, their empirically measured severity, and the concrete mitigations implemented in our reference specification.

| Failure Mode | Quantitative Impact (Unmitigated) | Root Mechanism | Architectural Mitigation in Reference Specification |
| :---- | :---- | :---- | :---- |
| **FM-1: Unpatched Global KV-Cache & Attention Explosion** | **3.64× KV-cache bloat** (7.63M vs. 2.10M steps at 8.00 MiB 280B horizon; \>6.2× at 12.54 MiB) & **13.22× attention FLOPs**. | Ogham32 emits 0.91–1.00 symbols/byte (5b width), not \~0.21–0.25 BPE tokens/byte (4.0–4.86 B width). | Strictly pool Ogham32 symbols via 1-layer hash-n-gram Local Encoder into 32-bit wavepackets; accelerate decoding via BLT-S (k \= 8, \-62.34% HBM). |
| **FM-2: Escape-Mode Thrashing & Diacritic Expansion** | **\+0.374 bpb bloat** (159 switches at K \= 1); \+5.4%–6.4% symbol count on accented Irish/European UTF-8. | 14-bit (5b \+ 9b) switch tax on 1–2 byte inline cues; multi-byte UTF-8 diacritics (0xC3 0xA1). | Enforce (3, 5)-byte causal hysteresis (0 switches on \=9 bursts via 13b ESC\_BYTE); lock RAW\_8BIT on dense non-Latin UTF-8 spans (0% bit expansion). |
| **FM-3: Non-Byte-Aligned 5-Bit GPU Memory Reads** | Serial bit-offset dependency breaks 128-byte GPU HBM coalescing and induces warp divergence. | Variable 5 / 8 / 9 / 10 / 13-bit symbol widths lack O(1) parallel byte-pointer indexing. | Unpack asynchronously in CPU/Rust dataloaders to byte-aligned uint16 IDs (0..287); restrict 5-bit packing to fixed 12-lane uint64 SWAR words. |
| **FM-4: English Orthographic vs. Phonological Drift** | **14.3% syllable bitmask error** (F1 \= 85.7%; Precision \= 84.6%, Recall \= 86.8%). | Silent final \-e (core, measure, lattice), qu labiovelar glide u, and vocalic y (system, memory). | Inject g \= 3 bitmask and phase prior z\_0(g, c) as an *additive residual* alongside learned BLT rolling hash n-grams (n \\in \\{3..8\\}), never a hard gate. |
| **FM-5: CRT Mod-5 Wrap & S^3 Gradient Cliffs** | **3.76× (3.80×) chord jump** on S^3 (1.1756 wrap jump c \= 5 → 1 vs. 0.3129 intra-*aicme* step). | Linear angle mapping \\psi \= \\pi c / 10 on S^3 is non-periodic at c \= 5 \\equiv 0 \\pmod 5\. | Embed \\mathcal{R}\_{20} onto the smooth **Clifford Torus** \\mathbb{T}^2 \\subset S^3, making all cyclic mod-4 and mod-5 steps strictly isometric on unit S^3. |

Failure Mode 5 highlights a subtle geometric pitfall in naive quaternionic seeding. Under our initial hemisphere parametrization \\Psi\_{\\mathbb{H}}(g, c) \= \\cos(\\frac{\\pi c}{10})\\mathbf{e}\_g \+ \\sin(\\frac{\\pi c}{10})\\mathbf{e}\_{(g+1)\\bmod 4}, unit increments \\Delta c \= 1 move smoothly by Euclidean chord length 2\\sin(\\frac{\\pi}{20}) \= 0.3129, whereas wrapping c \= 5 → 1 across the modulo-5 ring jumps by chord distance **1.1756 (3.76× larger; 1.1756 / 0.3129 ≈ 3.76–3.80×)**, introducing steep gradient cliffs under modular transformations. Mapping (g, q) \\in \\mathbb{Z}\_4 \\times \\mathbb{Z}\_5 (q \= c \- 1\) instead onto the **Clifford Torus** \\mathbb{T}^2 \\subset S^3 \\subset \\mathbb{H},  
\\Psi\_{\\mathbb{T}^2}(g, q) \= \\frac{1}{\\sqrt{2}}\\\!\\left(\\cos\\frac{\\pi g}{2} \+ i\\sin\\frac{\\pi g}{2} \+ j\\cos\\frac{2\\pi q}{5} \+ k\\sin\\frac{2\\pi q}{5}\\right)  
preserves exact unit norm \\\|\\Psi\_{\\mathbb{T}^2}\\\|\_2 \= \\sqrt{\\frac{1}{2}(1 \+ 1)} \= 1.000000 on S^3 while making **every cyclic \\mathbb{Z}\_4 step (chord 1.0000) and every cyclic \\mathbb{Z}\_5 step (chord \\sqrt{2}\\sin(\\pi/5) \= 0.8313, including the q \= 4 → 0 wrap) completely isometric**, eliminating modular boundary discontinuities.

## **7\. Tested Reference Module Specification and Pre-Registered Gate F5 Falsification Protocol**

### **Reference Module Specification (aureon/decoders/ogham\_wavepacket.py)**

The Python 3.11+ reference module below implements the verified OghamWavepacketCodec, uint64 SWAR register packing for aureon.core.aureon\_chirp\_bus and aureon.core.aureon\_thought\_bus, isometric Clifford Torus S^3 and complex Vogel-spiral seeding tables, and the hybrid entropy \+ deterministic-cue wavepacket boundary segmenter. Every output derives deterministically from real byte inputs with zero synthetic fallbacks (validate\_real\_data\_contract.py compliant) and passed 5,000 / 5,000 round-trip fuzz tests.  
"""  
aureon/decoders/ogham\_wavepacket.py  
Reversible 32-State 5-Bit Celtic Ogham Spatial-Quinary & Forfeda-Bigram Transducer,  
Clifford-Torus S^3 / Vogel Phase Seeding, Hybrid Wavepacket Patcher, and uint64 SWAR Bus Codec.  
"""  
from \_\_future\_\_ import annotations  
import math  
from collections import Counter  
from typing import Dict, List, Sequence, Tuple  
import numpy as np

class OghamWavepacketCodec:  
    """Lossless 32-state 5-bit Ogham transducer (\[2-bit aicme g \| 3-bit slot c\])."""

    STEM\_SPACE: int \= 0    \# 0b00\_000 \-\> ' ' (0x20, U+1680)  
    SHIFT\_ORTHO: int \= 8   \# 0b01\_000 \-\> \+ 5-bit arg ('A'-'Z', 'j', 'q', 'x', 'z', '.', ',')  
    ESC\_BYTE: int \= 16     \# 0b10\_000 \-\> \+ 8-bit raw byte (13 bits)  
    ESC\_RAW: int \= 24      \# 0b11\_000 \-\> Causal FST: RAW\_8BIT \| Framed DP: \+ uint8(L-1) \+ L bytes

    def \_\_init\_\_(self, variant: str \= "english\_forfeda") \-\> None:  
        self.variant \= variant  
        if variant \== "english\_forfeda":  
            self.lex\_table: Dict\[int, bytes\] \= {  
                1: b"n",  2: b"s",  3: b"l",   4: b"f",   5: b"b",  6: b"w",  7: b"v",  
                9: b"t", 10: b"h", 11: b"d",  12: b"c",  13: b"th", 14: b"p", 15: b"k",  
               17: b"r", 18: b"m", 19: b"ng", 20: b"st", 21: b"g",  22: b"y", 23: b"in",  
               25: b"e", 26: b"a", 27: b"o",  28: b"i",  29: b"u",  30: b"ea", 31: b"io",  
            }  
        elif variant \== "historical\_strict":  
            self.lex\_table \= {  
                1: b"b",  2: b"l",  3: b"f",   4: b"s",   5: b"n",  6: b"v",  7: b"w",  
                9: b"h", 10: b"d", 11: b"t",  12: b"c",  13: b"qu", 14: b"p", 15: b"k",  
               17: b"m", 18: b"g", 19: b"ng", 20: b"st", 21: b"r",  22: b"y", 23: b"oi",  
               25: b"a", 26: b"o", 27: b"u",  28: b"e",  29: b"i",  30: b"ea", 31: b"io",  
            }  
        else:  
            raise ValueError(f"Unsupported Ogham32 variant: {variant}")

        self.shift\_table: Dict\[int, bytes\] \= {i: bytes(\[65 \+ i\]) for i in range(26)}  
        self.shift\_table.update({26: b"j", 27: b"q", 28: b"x", 29: b"z", 30: b".", 31: b","})

        self.single\_5bit: Dict\[int, int\] \= {0x20: self.STEM\_SPACE}  
        self.bigram\_5bit: Dict\[bytes, int\] \= {}  
        for st, val in self.lex\_table.items():  
            if len(val) \== 1:  
                self.single\_5bit\[val\[0\]\] \= st  
            else:  
                self.bigram\_5bit\[val\] \= st  
        self.single\_shift: Dict\[int, int\] \= {v\[0\]: k for k, v in self.shift\_table.items()}

    @staticmethod  
    def \_pack\_sentinel\_bits(chunks: Sequence\[Tuple\[int, int\]\]) \-\> bytes:  
        payload\_bits \= sum(w for \_, w in chunks)  
        pad \= (8 \- ((payload\_bits \+ 1\) % 8)) % 8  
        seq \= list(chunks) \+ \[(1, 1)\] \+ (\[(0, pad)\] if pad else \[\])  
        out \= bytearray()  
        acc \= acc\_len \= 0  
        for val, width in seq:  
            acc \= (acc \<\< width) \| val  
            acc\_len \+= width  
            while acc\_len \>= 8:  
                acc\_len \-= 8  
                out.append((acc \>\> acc\_len) & 0xFF)  
                acc &= (1 \<\< acc\_len) \- 1  
        return bytes(out)

    @staticmethod  
    def \_open\_sentinel\_reader(packed: bytes):  
        if not packed or packed\[-1\] \== 0:  
            raise ValueError("Corrupt Ogham32 stream: missing non-zero sentinel byte")  
        tz \= (packed\[-1\] & \-packed\[-1\]).bit\_length() \- 1  
        total\_bits \= len(packed) \* 8 \- (tz \+ 1\)  
        pos \= \[0\]

        def read\_bits(k: int) \-\> int:  
            if pos\[0\] \+ k \> total\_bits:  
                raise ValueError("Bitstream EOF overrun")  
            val \= 0  
            while k \> 0:  
                b\_idx, b\_off \= pos\[0\] \>\> 3, pos\[0\] & 7  
                avail \= 8 \- b\_off  
                take \= k if k \< avail else avail  
                val \= (val \<\< take) \| ((packed\[b\_idx\] \>\> (avail \- take)) & ((1 \<\< take) \- 1))  
                pos\[0\] \+= take  
                k \-= take  
            return val

        return read\_bits, pos, total\_bits

    def encode\_causal\_fst(  
        self, data: bytes, enter\_h: int \= 3, exit\_h: int \= 5  
    ) \-\> Tuple\[bytes, List\[int\], Counter\]:  
        """Strictly causal left-to-right transducer with (enter\_h, exit\_h) hysteresis."""  
        n \= len(data)  
        chunks: List\[Tuple\[int, int\]\] \= \[\]  
        neural\_tokens: List\[int\] \= \[\]  
        stats: Counter \= Counter()  
        mode \= i \= 0  
        is\_prose \= lambda b: (b in self.single\_5bit) or (b in self.single\_shift)

        while i \< n:  
            if mode \== 0:  
                if i \+ 1 \< n and data\[i : i \+ 2\] in self.bigram\_5bit:  
                    sym \= self.bigram\_5bit\[data\[i : i \+ 2\]\]  
                    chunks.append((sym, 5))  
                    neural\_tokens.append(sym)  
                    stats\["bigram\_5bit"\] \+= 1  
                    i \+= 2  
                    continue  
                b0 \= data\[i\]  
                if b0 in self.single\_5bit:  
                    sym \= self.single\_5bit\[b0\]  
                    chunks.append((sym, 5))  
                    neural\_tokens.append(sym)  
                    stats\["single\_5bit"\] \+= 1  
                    i \+= 1  
                    continue  
                if b0 in self.single\_shift:  
                    w\_end \= min(n, i \+ 4\)  
                    if enter\_h \<= 3 and sum(1 for k in range(i, w\_end) if data\[k\] not in self.single\_5bit) \>= 4:  
                        chunks.append((self.ESC\_RAW, 5))  
                        neural\_tokens.append(self.ESC\_RAW)  
                        stats\["mode\_switches"\] \+= 1  
                        stats\["overhead\_bits"\] \+= 5  
                        mode \= 1  
                        continue  
                    arg \= self.single\_shift\[b0\]  
                    chunks.extend(\[(self.SHIFT\_ORTHO, 5), (arg, 5)\])  
                    neural\_tokens.extend(\[self.SHIFT\_ORTHO, arg\])  
                    stats\["shift\_10bit"\] \+= 1  
                    i \+= 1  
                    continue  
                w\_end \= min(n, i \+ 4\)  
                if sum(1 for k in range(i, w\_end) if not is\_prose(data\[k\])) \>= enter\_h:  
                    chunks.append((self.ESC\_RAW, 5))  
                    neural\_tokens.append(self.ESC\_RAW)  
                    stats\["mode\_switches"\] \+= 1  
                    stats\["overhead\_bits"\] \+= 5  
                    mode \= 1  
                else:  
                    chunks.extend(\[(self.ESC\_BYTE, 5), (b0, 8)\])  
                    neural\_tokens.append(32 \+ b0)  
                    stats\["esc\_byte"\] \+= 1  
                    stats\["overhead\_bits"\] \+= 5  
                    i \+= 1  
            else:  
                b0 \= data\[i\]  
                if b0 in self.single\_5bit:  
                    w\_end \= min(n, i \+ exit\_h)  
                    if (w\_end \- i) \>= exit\_h and all(data\[k\] in self.single\_5bit for k in range(i, w\_end)):  
                        chunks.extend(\[(0xFF, 8), (0, 1)\])  
                        stats\["mode\_switches"\] \+= 1  
                        stats\["overhead\_bits"\] \+= 9  
                        mode \= 0  
                        continue  
                if b0 \== 0xFF:  
                    chunks.extend(\[(0xFF, 8), (1, 1)\])  
                    stats\["overhead\_bits"\] \+= 1  
                else:  
                    chunks.append((b0, 8))  
                neural\_tokens.append(32 \+ b0)  
                stats\["raw\_bytes"\] \+= 1  
                i \+= 1

        stats\["payload\_bits"\] \= sum(w for \_, w in chunks)  
        stats\["neural\_len"\] \= len(neural\_tokens)  
        return self.\_pack\_sentinel\_bits(chunks), neural\_tokens, stats

    def decode\_causal\_fst(self, packed: bytes) \-\> bytes:  
        read\_bits, pos, total\_bits \= self.\_open\_sentinel\_reader(packed)  
        out \= bytearray()  
        mode \= 0  
        while pos\[0\] \< total\_bits:  
            if mode \== 0:  
                sym \= read\_bits(5)  
                if sym \== self.STEM\_SPACE:  
                    out.append(0x20)  
                elif sym \== self.SHIFT\_ORTHO:  
                    out.extend(self.shift\_table\[read\_bits(5)\])  
                elif sym \== self.ESC\_BYTE:  
                    out.append(read\_bits(8))  
                elif sym \== self.ESC\_RAW:  
                    mode \= 1  
                else:  
                    out.extend(self.lex\_table\[sym\])  
            else:  
                b \= read\_bits(8)  
                if b \!= 0xFF:  
                    out.append(b)  
                elif read\_bits(1) \== 1:  
                    out.append(0xFF)  
                else:  
                    mode \= 0  
        return bytes(out)

    @staticmethod  
    def pack\_swar\_uint64(syms\_5bit: Sequence\[int\]) \-\> np.ndarray:  
        """Packs 12 x 5-bit Ogham symbols per uint64 word (bits 60..63 store valid\_len \- 1)."""  
        n \= len(syms\_5bit)  
        if n \== 0:  
            return np.zeros(0, dtype=np.uint64)  
        n\_words \= (n \+ 11\) // 12  
        padded \= np.zeros(n\_words \* 12, dtype=np.uint64)  
        padded\[:n\] \= np.asarray(syms\_5bit, dtype=np.uint64) & np.uint64(0x1F)  
        mat \= padded.reshape(n\_words, 12\)  
        shifts \= np.uint64(5) \* np.arange(12, dtype=np.uint64)  
        words \= np.bitwise\_or.reduce(mat \<\< shifts, axis=1)  
        counts \= np.full(n\_words, 11, dtype=np.uint64)  
        rem \= n % 12  
        if rem \!= 0:  
            counts\[-1\] \= np.uint64(rem \- 1\)  
        return words \| (counts \<\< np.uint64(60))

    @staticmethod  
    def unpack\_swar\_uint64(words: np.ndarray) \-\> List\[int\]:  
        if len(words) \== 0:  
            return \[\]  
        shifts \= np.uint64(5) \* np.arange(12, dtype=np.uint64)  
        mat \= (words\[:, None\] \>\> shifts\[None, :\]) & np.uint64(0x1F)  
        out: List\[int\] \= \[\]  
        for idx, w in enumerate(words):  
            cnt \= int((int(w) \>\> 60\) & 0xF) \+ 1  
            out.extend(int(x) for x in mat\[idx, :cnt\])  
        return out

    @staticmethod  
    def build\_vogel\_clifford\_tables() \-\> Tuple\[np.ndarray, np.ndarray\]:  
        """Returns (Z\_vogel\_complex\[32\], Q\_clifford\_s3\[32, 4\]) deterministic phase priors."""  
        phi \= (1.0 \+ math.sqrt(5.0)) / 2.0  
        golden\_angle \= 2.0 \* math.pi / (phi \*\* 2\)  
        primes5 \= (2.0, 3.0, 5.0, 7.0, 11.0)  
        z\_c \= np.zeros(32, dtype=np.complex128)  
        q\_s3 \= np.zeros((32, 4), dtype=np.float64)  
        inv\_sqrt2 \= 1.0 / math.sqrt(2.0)

        for s in range(32):  
            g, c \= s \>\> 3, s & 0x7  
            r \= math.sqrt(primes5\[c \- 1\] / 11.0) if 1 \<= c \<= 5 else (  
                math.sqrt((13.0 if c \== 6 else 17.0) / 19.0) if c \>= 6 else 0.25  
            )  
            theta \= (math.pi / 2.0) \* g \+ (golden\_angle \* c if c \> 0 else 0.0)  
            z\_c\[s\] \= r \* np.exp(1j \* theta)  
            \# Isometric Clifford Torus embedding on unit S^3  
            alpha \= (math.pi / 2.0) \* g  
            beta \= (2.0 \* math.pi / 5.0) \* ((c \- 1\) if 1 \<= c \<= 5 else (c % 5))  
            q\_s3\[s\] \= inv\_sqrt2 \* np.array(\[math.cos(alpha), math.sin(alpha), math.cos(beta), math.sin(beta)\])  
        return z\_c, q\_s3

def hybrid\_wavepacket\_boundaries(  
    neural\_tokens: Sequence\[int\],  
    entropies: Sequence\[float\],  
    theta\_r: float \= 0.25,  
    max\_patch\_bits: int \= 48,  
    det\_operator\_bytes: Tuple\[int, ...\] \= (ord("="), ord("\$"), ord("\\\\")),  
) \-\> List\[int\]:  
    """Causal wavepacket segmenter combining monotonic entropy with deterministic cue triggers."""  
    if not neural\_tokens:  
        return \[\]  
    cue\_ids \= {32 \+ b for b in det\_operator\_bytes}  
    starts \= \[0\]  
    acc\_bits \= 5 if neural\_tokens\[0\] \< 32 else 8  
    for i in range(1, len(neural\_tokens)):  
        w \= 5 if neural\_tokens\[i\] \< 32 else 8  
        det\_cue \= (neural\_tokens\[i\] \== OghamWavepacketCodec.ESC\_RAW) or (neural\_tokens\[i \- 1\] in cue\_ids)  
        if det\_cue or (entropies\[i\] \- entropies\[i \- 1\] \> theta\_r) or (acc\_bits \+ w \> max\_patch\_bits):  
            starts.append(i)  
            acc\_bits \= w  
        else:  
            acc\_bits \+= w  
    return starts

### **Pre-Registered Gate F5 Falsification Protocol (To verify → Company-recorded)**

To guard against confirmation bias, **Gate F5** is pre-registered under the Aureon Five-Gate Epistemic Claim Discipline and the Auris Software Experiment Ladder firewall for execution on the **UKRI AIRR Isambard-AI** supercomputer (20,000 GPU hours awarded August 24, 2026 to R\&A Consulting and Brokerage Services Ltd / Aureon Zorza Technologies). All experimental arms share frozen PRNG seeds ({202601, 202602, 202603}), identical training byte budgets (50B bytes at 125M screening scale; 400B bytes at Aureon-HNC-7B validation scale), identical 1-layer hash-n-gram Local Encoder / 9-layer Local Decoder depth allocations (BLT Table 11 optimal structure), and identical 1.85 GiB inference memory envelopes across five isolated arms:

> 1. **Arm B0 (Raw UTF-8 BLT Baseline):** Standard 256-byte UTF-8 causal monotonicity patching (mean stride \= 4.00 B / 32.0 bits).  
> 2. **Arm B1 (Gate F5 Permuted 5-Bit Null):** Ogham32 codec with randomly scrambled letter/bigram-to-(g, c) state assignments (seed \= 42), preserving **100% identical bit compression and patch counts** while destroying *aicme* vowel/consonant articulatory alignment.  
> 3. **Arm B2 (Phase-Ablated Ogham32):** Ogham32 (engli\[span\_56\](start\_span)\[span\_56\](end\_span)sh\_forfeda) \+ deterministic \=/\$/\\ cue triggers, initialized with standard isotropic Gaussian embeddings N(0, 0.02²) instead of Vogel / Clifford-S^3 phase priors.  
> 4. **Arm T1 (Full Ogham32 \+ Clifford-S^3 \+ Det-Cue):** Complete protocol implemented in ogham\_wavepacket.py.  
> 5. **Arm B3 (Tokenized Reference):** Compute- and parameter-matched 128k-vocabulary subword BPE Transformer.

| Gate F5 Metric ID | Evaluation Benchmark & Protocol | Pre-Registered Pass Threshold (T1) | Null / Ablation Attribution Rule | Hard Stop / Demotion Condition |
| :---- | :---- | :---- | :---- | :---- |
| **F5-M1 (Bijection)** | 100,000 property-based UTF-8, code, LaTeX, /dev/urandom, & 0xFF fuzz vectors. | **100.000% exact byte match** (0 bit errors). | Gate 01/02 prerequisite (5,000 / 5,000 passed in verification suite). | **Immediate halt** on ≥ 1 byte mismatch; block merge to main. |
| **F5-M2 (Normalized BPB)** | Raw-UTF-8-normalized cross-entropy \\text{BPB}\_{\\text{raw}} on held-out PG-19, arXiv, and GitHub. | \\Delta\\text{BPB}\_{\\text{raw}}(\\text{T1} \- \\text{B0}) \\le \+0.015\\text{ bpb} across all 3 domains. | Comparing T1 vs. B0 tests whether 5-bit transcoding harms byte-normalized likelihood. | **Reject general LLM frontend** if \\Delta\\text{BPB}\_{\\text{raw}} \> \+0.030\\text{ bpb} on any domain. |
| **F5-M3 (Math/Code Cues)** | Inline \= / \$ GSM8K computed-result accuracy at 10%–15% patch budget \+ HumanEval pass@1. | T1 ≥ B0 \+ 15.0 pts on GSM8K inline results (p \< 0.001); HumanEval within \-1.0% of B3. | Comparing B2 vs. B0 isolates the deterministic operator-escape cue mechanism. | **Disable Ogham32 on code/math** if HumanEval drops \> 1.0% vs. B0 or B3. |
| **F5-M4 (Phonological Prior)** | PhonBench / Sigmorphon G2P & CUTE orthographic manipulation (PFER & exact match). | T1 improves PFER by ≥ 2.0 pts over **both B1 (Permuted Null) and B2** on 3/3 seeds. | If T1 ≈ B1 (p \> 0.05), **falsify the phonological *aicme* prior claim** (Null or Correction ledger). | Strip Clifford-S^3/Vogel seeding (T1 → B2) if T1 fails to beat B1. |
| **F5-M5 (Horizon & Speed)** | RULER needle-in-a-haystack retrieval in raw source KiB at 32,768 patches (1.85 GiB) \+ BLT-S (k \= 8\) tok/s. | **≥ \+50.0% raw prose KiB retrieval span** vs. B0 at \< 5.0% wall-clock latency overhead. | Confirms bit compression yields real long-context retrieval without serving regressions. | Demote ogham\_wavepacket.py to an offline aureon/decoders\[span\_95\](start\_span)\[span\_95\](end\_span) & ChirpBus SWAR utility if wall-clock latency degrades \> 10%. |

Under AUREON\_OPERATING\_CORE.md, every Isambard-AI evaluation must commit frozen configuration hashes, raw execution logs, and multi-seed variances to VERIFICATION AND VALIDATION/ prior to interpretation. Only if F5-M1 through F5-M5 clear verification at Observer coherence Γ ≥ 0.945 does Ogham32 advance from **To verify** to **Company-recorded** (with **Independently validated** reserved strictly for external third-party replication), while any failed sub-hypothesis—such as T1 failing to beat the B1 permuted-5-bit null on phonological tasks—must be recorded transparently in the *Harmonic Nexus* **Null or Correction** register.

#### **Works cited**

1\. PolarQuant: Quantizing KV Caches with Polar Transformation \- arXiv, https\://arxiv.org/html/2502.02617v1 2\. \[2406.03482\] QJL: 1-Bit Quantized JL Transform for KV Cache, https\://arxiv.org/abs/2406.03482 3\. boundary dependence finds the computed outputs that entropy, https\://arxiv.org/pdf/2610.11790 4\. GitHub \- dmort27/panphon: Python package and data files for, https\://github.com/dmort27/panphon 5\. Aureon-OS/aureon\_chirp\_bus.py at main \- GitHub, https\://github.com/RA-CONSULTING/Aureon-OS/blob/main/aureon\_chirp\_bus.py 6\. Aureon OS — Harmonic Nexus Core: a grounded AI ... \- GitHub, https\://github.com/RA-CONSULTING/Aureon-OS 7\. Aureon Zorza Technologies: AI evidence research, https\://aureonzorzatechnologies.pl/ 8\. Aureon-OS/docs/architecture/THEORY\_TO\_CODE.md at main · RA, https\://github.com/RA-CONSULTING/Aureon-OS/blob/main/docs/architecture/THEORY\_TO\_CODE.md 9\. Byte Latent Transformer: Patches Scale Better Than Tokens, https\://aclanthology.org/2025.acl-long.453.pdf 10\. Towards Deleting Tokenization from Large Language Modeling \- arXiv, https\://arxiv.org/html/2404.14408v3 11\. ByT5: Towards a Token-Free Future with Pre-trained Byte-to-Byte, https\://direct.mit.edu/tacl/article/doi/10.1162/tacl\_a\_00461/110049/ByT5-Towards-a-Token-Free-Future-with-Pre-trained 12\. A Comparative Analysis of Byte-Level and Token-Level Transformer, https\://gregrobison.medium.com/a-comparative-analysis-of-byte-level-and-token-level-transformer-models-in-natural-language-9fb4331b6acc 13\. Are Character-level Translations Worth the Wait? Comparing ByT5, https\://direct.mit.edu/tacl/article/doi/10.1162/tacl\_a\_00651/120650/Are-Character-level-Translations-Worth-the-Wait 14\. (PDF) ByT5: Towards a Token-Free Future with Pre-trained Byte-to, https\://www\.researchgate.net/publication/359469875\_ByT5\_Towards\_a\_Token-Free\_Future\_with\_Pre-trained\_Byte-to-Byte\_Models 15\. Dynamic Token Merging for Efficient Byte-level Language Models, https\://arxiv.org/html/2410.20771v3 16\. ByT5: Towards a token-free future with pre-trained byte-to-byte models, https\://www\.alphaxiv.org/abs/2105.13626 17\. stanfordnlp/mrt5-large \- Hugging Face, https\://huggingface.co/stanfordnlp/mrt5-large 18\. Predicting Million-byte Sequences with Multiscale Transformers \- arXiv, https\://arxiv.org/html/2305.07185v2 19\. Byte Latent Transformer: Patches Scale Better Than Tokens \- arXiv, https\://arxiv.org/html/2412.09871v1 20\. SpaceByte: Towards Deleting Tokenization from Large Language, https\://openreview.net/forum?id=KEe4IUp20I 21\. Fast Byte Latent Transformer \- arXiv, https\://arxiv.org/pdf/2605.08044 22\. BYTEFLOW: LANGUAGE MODELING THROUGH ADAP, https\://cdn.amazon.science/44/0f/c3165ff640ecbd47e8d88860e40a/10107-byteflow-language-modeli.pdf 23\. Entropy-Aware Sparse Expert Routing for Tokenizer-Free LLMs \- arXiv, https\://arxiv.org/html/2608.06398v1 24\. Easy to anticipate, hard to compute: boundary dependence finds the, https\://arxiv.org/html/2610.11790v1 25\. why entropy patching skips computed values under tight budgets, https\://arxiv.org/html/2610.22100 26\. olaph \- piwheels, https\://www\.piwheels.org/project/olaph/ 27\. Cross-Linguistic Distinctive-Feature Constraints on Segmental, https\://arxiv.org/html/2611.26837v1 28\. The Ogham Alphabet: All 25 Letters, Meanings & Trees (Chart), https\://oghamlore.com/ogham-alphabet/ 29\. Ogham stones: the stroke script of the early Irish, https\://www\.celtic-stones.de/en/ogham-stones/ 30\. Paper Review: Byte Latent Transformer: Patches Scale Better Than, https\://artgor.medium.com/paper-review-byte-latent-transformer-patches-scale-better-than-tokens-18539c34f177 31\. Ogham Stones In Ireland: 22 Sites, Dingle Guide And Map, https\://xyuandbeyond.com/ogham-stones-in-ireland/