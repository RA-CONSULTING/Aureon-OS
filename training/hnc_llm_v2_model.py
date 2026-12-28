"""Local HNC Harmonic LLM (v2) Architecture — Ogham32 + Dynamic Wavepackets + 9-Head Auris GQA + GPNC.

Implements the sovereign v2 model family described in *The HNC Harmonic LLM (v2)*,
*5-Bit Ogham HNC LLM Integration*, and *hnc_ogham32_v2_preprint.pdf* (December 2026):
  - Input & Gate F5 Arms (`arm` in `{"T1", "B0", "B1", "B2", "B3"}`):
      * `T1` (Full Ogham32 + Clifford-S^3/Vogel Phase Seeding + Det-Cue Wavepackets)
      * `B0` (Raw UTF-8 BLT Baseline, vocab 256)
      * `B1` (Seed-42 Permuted 5-Bit Ogham Null destroying *aicme* vowel/consonant alignment)
      * `B2` (Phase-Ablated Ogham32 with isotropic Gaussian embeddings, `prior_gate=0`)
      * `B3` (Subword Tokenized Reference)
  - Local Wavepacket Hierarchy (`use_dynamic_wavepackets=True` for BLT dynamic-stride 32-bit
    Harmonic Wavepackets, or `False` for direct symbol-stream mode):
      * Rolling 3-gram hash n-gram embedding + causal depthwise conv Local Encoder
      * Segment pooling across `hybrid_wavepacket_boundaries` (entropy + `=`, `$`, `\\` cues)
      * Strictly causal patch-to-symbol Cross-Attention Local Decoder (symbol `i` in patch `p`
        attends only to completed wavepackets `0 .. p-1`, zero future leakage)
  - Backbone:
      * 9-Head Auris Grouped-Query Attention (`n_kv_heads=9`) with zero-parameter `KV-9`
        (Clownfish vocalic) and `KV-3` (Hummingbird raw-escape) structural bias masks
      * Modulo-5 `phi`-RoPE (`omega_m = 10000^(-2m/d) * phi^(-(m mod 5))`)
      * Multi-tap Fibonacci causal echo ring buffer (`(1, 2, 3, 5, 8, 13, 21, 34)`) with
        bounded per-layer echo gain `beta^(l) = 0.60 + 0.42 * sigmoid(beta_raw) in (0.60, 1.02)`
        and saturating HNC Observer `alpha * tanh(g * x)`
      * SwiGLU FFN + `HybridPolarQJLKVCache` export/scoring + `compress_to_gpnc()` (`1.750 b/param`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from aureon.core.gpnc_prime_compression import (
    GPNCPrimeSpiralLinear,
    HybridPolarQJLKVCache,
    apply_mod5_phi_rope,
)
from aureon.decoders.ogham_wavepacket import (
    OghamWavepacketCodec,
    estimate_causal_entropies,
    hybrid_wavepacket_boundaries,
)

FIBONACCI_ECHO_TAPS: Tuple[int, ...] = (1, 2, 3, 5, 8, 13, 21, 34)


def build_gate_f5_permuted_codec(seed: int = 42) -> Tuple[OghamWavepacketCodec, Dict[int, int]]:
    """Construct Gate F5 Arm B1: seed-42 permuted 5-bit Ogham codec preserving exact bit lengths.

    Permutes the 28 lexical 5-bit states (`R_20` + `F_8`, excluding control slot `c == 0`) so
    vowels, consonants, and bigrams keep 100% identical 5-bit widths and patch counts while
    destroying `aicme` (`g == 3` vocalic) phonological structure.
    """
    codec = OghamWavepacketCodec("english_forfeda")
    lex_states = sorted(codec.lex_table.keys())  # 28 non-control states
    rng = np.random.default_rng(seed)
    perm_states = list(rng.permutation(lex_states))
    state_map = {orig: int(new_s) for orig, new_s in zip(lex_states, perm_states)}
    new_lex = {state_map[orig]: val for orig, val in codec.lex_table.items()}
    codec.lex_table = new_lex
    codec.single_5bit = {0x20: codec.STEM_SPACE}
    codec.bigram_5bit = {}
    for st, val in codec.lex_table.items():
        if len(val) == 1:
            codec.single_5bit[val[0]] = st
        else:
            codec.bigram_5bit[val] = st
    return codec, state_map


@dataclass
class HNCv2Config:
    vocab_size: int = 288
    d_model: int = 288
    n_layers: int = 6
    n_q_heads: int = 18
    n_kv_heads: int = 9  # 1-to-1 Auris 9-node symbolic taxonomy mapping
    d_ff: int = 768
    max_seq_len: int = 512
    rms_norm_eps: float = 1e-6
    arm: str = "T1"  # "T1", "B0", "B1", "B2", "B3"
    use_dynamic_wavepackets: bool = False
    use_auris_kv_masks: bool = True
    fibonacci_echo_taps: int = 4  # number of causal Fibonacci delay taps per block (1..8)
    hash_ngram_buckets: int = 2048
    max_patch_bits: int = 48
    entropy_theta_r: float = 0.25

    @classmethod
    def aureon_hnc_7b_spec(cls) -> "HNCv2Config":
        """Target 7.255B Aureon-HNC-7B (v2) architecture specification from Table 1."""
        return cls(
            vocab_size=288,
            d_model=4608,
            n_layers=32,
            n_q_heads=36,
            n_kv_heads=9,
            d_ff=12288,
            max_seq_len=32768,
            arm="T1",
            use_dynamic_wavepackets=True,
            use_auris_kv_masks=True,
            fibonacci_echo_taps=8,
            hash_ngram_buckets=65536,
            max_patch_bits=32,
        )


class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6) -> None:
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        norm = x.float().pow(2).mean(-1, keepdim=True).add(self.eps).rsqrt()
        return (x.float() * norm).to(x.dtype) * self.weight


class AurisGQAAttention(nn.Module):
    """9-Head Auris Grouped-Query Attention with modulo-5 phi-RoPE and KV-9/KV-3 structural priors."""

    def __init__(self, cfg: HNCv2Config) -> None:
        super().__init__()
        assert cfg.d_model % cfg.n_q_heads == 0
        assert cfg.n_q_heads % cfg.n_kv_heads == 0
        self.n_q_heads = cfg.n_q_heads
        self.n_kv_heads = cfg.n_kv_heads
        self.n_rep = cfg.n_q_heads // cfg.n_kv_heads
        self.head_dim = cfg.d_model // cfg.n_q_heads
        self.use_auris_kv_masks = bool(cfg.use_auris_kv_masks and cfg.n_kv_heads >= 9)
        self.q_proj = nn.Linear(cfg.d_model, cfg.n_q_heads * self.head_dim, bias=False)
        self.k_proj = nn.Linear(cfg.d_model, cfg.n_kv_heads * self.head_dim, bias=False)
        self.v_proj = nn.Linear(cfg.d_model, cfg.n_kv_heads * self.head_dim, bias=False)
        self.o_proj = nn.Linear(cfg.d_model, cfg.d_model, bias=False)
        if self.use_auris_kv_masks:
            # Learnable scalar gates modulating zero-parameter KV-3 (escape) & KV-9 (vocalic) channel routing
            self.kv3_escape_gain = nn.Parameter(torch.tensor(0.05))
            self.kv9_vocalic_gain = nn.Parameter(torch.tensor(0.05))

    def forward(
        self,
        x: torch.Tensor,
        *,
        vocalic_mask: torch.Tensor | None = None,
        escape_mask: torch.Tensor | None = None,
        capture_kv: List[torch.Tensor] | None = None,
    ) -> torch.Tensor:
        bsz, seqlen, _ = x.shape
        q = self.q_proj(x).view(bsz, seqlen, self.n_q_heads, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(bsz, seqlen, self.n_kv_heads, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(bsz, seqlen, self.n_kv_heads, self.head_dim).transpose(1, 2)

        if self.use_auris_kv_masks and (vocalic_mask is not None or escape_mask is not None):
            # Modulate KV head 2 (Hummingbird KV-3, 0-indexed) on escaped math/code tokens
            # and KV head 8 (Clownfish KV-9, 0-indexed) on vocalic Ogham states (g == 3, c != 0)
            scale = torch.ones((bsz, self.n_kv_heads, seqlen, 1), dtype=v.dtype, device=v.device)
            if escape_mask is not None:
                scale[:, 2, :, 0] = 1.0 + self.kv3_escape_gain.to(v.dtype) * escape_mask.to(v.dtype)
            if vocalic_mask is not None:
                scale[:, 8, :, 0] = 1.0 + self.kv9_vocalic_gain.to(v.dtype) * vocalic_mask.to(v.dtype)
            v = v * scale

        pos = torch.arange(seqlen, device=x.device)
        q, k = apply_mod5_phi_rope(q, k, pos)

        if capture_kv is not None:
            capture_kv.append(k.detach())

        if self.n_rep > 1:
            k = k.repeat_interleave(self.n_rep, dim=1)
            v = v.repeat_interleave(self.n_rep, dim=1)

        out = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        out = out.transpose(1, 2).contiguous().view(bsz, seqlen, -1)
        return self.o_proj(out)


class HNCv2Block(nn.Module):
    """Transformer block coupled with bounded multi-tap Fibonacci HNC causal echo & observer."""

    def __init__(self, cfg: HNCv2Config) -> None:
        super().__init__()
        self.norm1 = RMSNorm(cfg.d_model, cfg.rms_norm_eps)
        self.attn = AurisGQAAttention(cfg)
        self.norm2 = RMSNorm(cfg.d_model, cfg.rms_norm_eps)
        self.gate_proj = nn.Linear(cfg.d_model, cfg.d_ff, bias=False)
        self.up_proj = nn.Linear(cfg.d_model, cfg.d_ff, bias=False)
        self.down_proj = nn.Linear(cfg.d_ff, cfg.d_model, bias=False)

        n_taps = max(1, min(int(cfg.fibonacci_echo_taps), len(FIBONACCI_ECHO_TAPS)))
        self.taps: Tuple[int, ...] = FIBONACCI_ECHO_TAPS[:n_taps]
        # Master Formula: alpha * tanh(g * x) + beta * sum_k w_k * x(t - tau_k), beta in (0.60, 1.02)
        self.alpha = nn.Parameter(torch.tensor(0.08))
        self.gain = nn.Parameter(torch.tensor(1.0))
        self.beta_raw = nn.Parameter(torch.tensor(0.0))
        self.echo_scale = nn.Parameter(torch.tensor(0.04))
        init_weights = torch.tensor([1.0 / (k + 1.0) for k in range(n_taps)], dtype=torch.float32)
        self.tap_logits = nn.Parameter(torch.log(init_weights))

    def beta_clamped(self) -> torch.Tensor:
        return 0.60 + 0.42 * torch.sigmoid(self.beta_raw)

    def _causal_fibonacci_echo(self, h: torch.Tensor) -> torch.Tensor:
        seqlen = h.shape[1]
        weights = torch.softmax(self.tap_logits, dim=0).to(h.dtype)
        echo = torch.zeros_like(h)
        for idx, lag in enumerate(self.taps):
            if lag < seqlen:
                delayed = F.pad(h[:, :-lag, :], (0, 0, lag, 0))
                echo = echo + weights[idx] * delayed
        return echo

    def forward(
        self,
        x: torch.Tensor,
        *,
        vocalic_mask: torch.Tensor | None = None,
        escape_mask: torch.Tensor | None = None,
        capture_kv: List[torch.Tensor] | None = None,
    ) -> torch.Tensor:
        h = x + self.attn(
            self.norm1(x),
            vocalic_mask=vocalic_mask,
            escape_mask=escape_mask,
            capture_kv=capture_kv,
        )
        echo = self._causal_fibonacci_echo(h)
        obs = self.alpha * torch.tanh(self.gain * h) + self.echo_scale * self.beta_clamped() * echo
        h = h + obs
        normed = self.norm2(h)
        ff = self.down_proj(F.silu(self.gate_proj(normed)) * self.up_proj(normed))
        return h + ff


class CausalWavepacketCrossDecoder(nn.Module):
    """Strictly causal BLT Local Decoder mapping completed wavepackets (0..p-1) back to symbols."""

    def __init__(self, cfg: HNCv2Config) -> None:
        super().__init__()
        self.norm_sym = RMSNorm(cfg.d_model, cfg.rms_norm_eps)
        self.norm_patch = RMSNorm(cfg.d_model, cfg.rms_norm_eps)
        self.q_proj = nn.Linear(cfg.d_model, cfg.d_model, bias=False)
        self.k_proj = nn.Linear(cfg.d_model, cfg.d_model, bias=False)
        self.v_proj = nn.Linear(cfg.d_model, cfg.d_model, bias=False)
        self.o_proj = nn.Linear(cfg.d_model, cfg.d_model, bias=False)
        self.n_heads = cfg.n_kv_heads
        self.head_dim = cfg.d_model // self.n_heads

    def forward(
        self,
        sym_hidden: torch.Tensor,
        patch_hidden: torch.Tensor,
        sym_patch_ids: torch.Tensor,
    ) -> torch.Tensor:
        """Symbol at index t in patch p attends ONLY to completed patches 0 .. p-1."""
        bsz, seq_len, d_m = sym_hidden.shape
        n_patches = patch_hidden.shape[1]
        if n_patches <= 1:
            return sym_hidden

        q = self.q_proj(self.norm_sym(sym_hidden)).view(bsz, seq_len, self.n_heads, self.head_dim).transpose(1, 2)
        k = self.k_proj(self.norm_patch(patch_hidden)).view(bsz, n_patches, self.n_heads, self.head_dim).transpose(1, 2)
        v = self.v_proj(self.norm_patch(patch_hidden)).view(bsz, n_patches, self.n_heads, self.head_dim).transpose(1, 2)

        p_idx = torch.arange(n_patches, device=sym_hidden.device)[None, None, :]  # (1, 1, P)
        # Strictly causal: completed patch index < current symbol's patch_id
        allowed = p_idx < sym_patch_ids[:, :, None]  # (B, T, P)
        has_any = allowed.any(dim=-1, keepdim=True)  # (B, T, 1)
        # Avoid all-False NaN rows for tokens inside patch 0 by pointing dummy attention to patch 0 and zeroing output
        safe_allowed = torch.where(has_any, allowed, p_idx == 0)
        attn_mask = torch.zeros((bsz, 1, seq_len, n_patches), dtype=q.dtype, device=q.device)
        attn_mask = attn_mask.masked_fill(~safe_allowed[:, None, :, :], float("-inf"))

        ctx = F.scaled_dot_product_attention(q, k, v, attn_mask=attn_mask)
        ctx = ctx.transpose(1, 2).contiguous().view(bsz, seq_len, d_m)
        ctx = self.o_proj(ctx) * has_any.to(ctx.dtype)
        return sym_hidden + ctx


class HNCHarmonicLLMv2(nn.Module):
    """Sovereign Ogham32 + Dynamic Wavepackets + 9-Head Auris GQA + mod-5 phi-RoPE + GPNC LLM (v2)."""

    def __init__(self, cfg: HNCv2Config | None = None) -> None:
        super().__init__()
        self.cfg = cfg or HNCv2Config()
        self.tok_emb = nn.Embedding(self.cfg.vocab_size, self.cfg.d_model)
        nn.init.normal_(self.tok_emb.weight, mean=0.0, std=0.02)

        # Deterministic Vogel-spiral + Clifford Torus S^3 phase priors on Ogham32 states (0..31)
        z_vogel, q_s3 = OghamWavepacketCodec.build_vogel_clifford_tables()
        prior = torch.zeros((self.cfg.vocab_size, self.cfg.d_model), dtype=torch.float32)
        if self.cfg.vocab_size >= 32 and self.cfg.arm in {"T1", "B1"}:
            for s in range(32):
                vec6 = torch.tensor(
                    [z_vogel[s].real, z_vogel[s].imag, q_s3[s, 0], q_s3[s, 1], q_s3[s, 2], q_s3[s, 3]],
                    dtype=torch.float32,
                )
                reps = (self.cfg.d_model + 5) // 6
                prior[s] = vec6.repeat(reps)[: self.cfg.d_model]
        self.register_buffer("ogham_phase_prior", prior)
        init_gate = 0.10 if self.cfg.arm in {"T1", "B1"} else 0.0
        self.prior_gate = nn.Parameter(
            torch.tensor(init_gate),
            requires_grad=(self.cfg.arm in {"T1", "B1"}),
        )

        # Local Wavepacket Encoder: rolling causal 3-gram hash embedding + causal depthwise conv
        self.use_dynamic_wavepackets = bool(self.cfg.use_dynamic_wavepackets)
        if self.use_dynamic_wavepackets:
            self.ngram_emb = nn.Embedding(self.cfg.hash_ngram_buckets, self.cfg.d_model)
            nn.init.normal_(self.ngram_emb.weight, mean=0.0, std=0.02)
            self.cross_decoder = CausalWavepacketCrossDecoder(self.cfg)
        self.local_conv = nn.Conv1d(
            self.cfg.d_model,
            self.cfg.d_model,
            kernel_size=3,
            padding=0,
            groups=self.cfg.d_model,
        )

        self.layers = nn.ModuleList([HNCv2Block(self.cfg) for _ in range(self.cfg.n_layers)])
        self.norm_out = RMSNorm(self.cfg.d_model, self.cfg.rms_norm_eps)
        self.lm_head = nn.Linear(self.cfg.d_model, self.cfg.vocab_size, bias=False)
        self.compressed = False

    def _causal_3gram_hash(self, input_ids: torch.Tensor) -> torch.Tensor:
        t0 = input_ids
        t1 = F.pad(input_ids[:, :-1], (1, 0), value=0)
        t2 = F.pad(input_ids[:, :-2], (2, 0), value=0)
        h = (t0 * 73856093 + t1 * 19349663 + t2 * 83492791) % int(self.cfg.hash_ngram_buckets)
        return h.long()

    def _segment_batch_wavepackets(
        self,
        input_ids: torch.Tensor,
        sym_x: torch.Tensor,
        vocalic_sym: torch.Tensor,
        escape_sym: torch.Tensor,
    ) -> Tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, Dict[str, float]]:
        """Pool variable-length symbol spans into dynamic-stride wavepacket tensors."""
        bsz, seqlen, d_m = sym_x.shape
        det_ops = (ord("="), ord("$"), ord("\\")) if self.cfg.arm in {"T1", "B1", "B2"} else ()
        patch_lists: List[torch.Tensor] = []
        voc_lists: List[torch.Tensor] = []
        esc_lists: List[torch.Tensor] = []
        sym_patch_ids = torch.zeros((bsz, seqlen), dtype=torch.long, device=sym_x.device)
        total_patches = 0

        for b in range(bsz):
            toks = input_ids[b].detach().cpu().tolist()
            if self.cfg.arm == "B0":
                # Raw UTF-8 baseline: entropy-only patching with 32-bit average target
                ents = estimate_causal_entropies(toks, vocab_size=max(self.cfg.vocab_size, 256))
                starts = [0]
                acc_b = 8
                for idx in range(1, len(toks)):
                    if (ents[idx] - ents[idx - 1] > self.cfg.entropy_theta_r) or (acc_b + 8 > self.cfg.max_patch_bits):
                        starts.append(idx)
                        acc_b = 8
                    else:
                        acc_b += 8
            else:
                ents = estimate_causal_entropies(toks, vocab_size=self.cfg.vocab_size)
                starts = hybrid_wavepacket_boundaries(
                    toks,
                    ents,
                    theta_r=self.cfg.entropy_theta_r,
                    max_patch_bits=self.cfg.max_patch_bits,
                    det_operator_bytes=det_ops,
                )
            if not starts:
                starts = [0]
            ends = starts[1:] + [seqlen]
            total_patches += len(starts)
            b_patches: List[torch.Tensor] = []
            b_voc: List[torch.Tensor] = []
            b_esc: List[torch.Tensor] = []
            for p_id, (s_i, e_i) in enumerate(zip(starts, ends)):
                sym_patch_ids[b, s_i:e_i] = p_id
                span = sym_x[b, s_i:e_i]
                b_patches.append(span.mean(dim=0))
                b_voc.append(vocalic_sym[b, s_i:e_i].max())
                b_esc.append(escape_sym[b, s_i:e_i].max())
            patch_lists.append(torch.stack(b_patches, dim=0))
            voc_lists.append(torch.stack(b_voc, dim=0))
            esc_lists.append(torch.stack(b_esc, dim=0))

        max_p = max(p.shape[0] for p in patch_lists)
        patch_x = torch.zeros((bsz, max_p, d_m), dtype=sym_x.dtype, device=sym_x.device)
        patch_voc = torch.zeros((bsz, max_p), dtype=vocalic_sym.dtype, device=sym_x.device)
        patch_esc = torch.zeros((bsz, max_p), dtype=escape_sym.dtype, device=sym_x.device)
        for b, (p_t, pv, pe) in enumerate(zip(patch_lists, voc_lists, esc_lists)):
            n_p = p_t.shape[0]
            patch_x[b, :n_p] = p_t
            patch_voc[b, :n_p] = pv
            patch_esc[b, :n_p] = pe

        stats = {
            "mean_patches": round(total_patches / max(bsz, 1), 2),
            "mean_symbols_per_patch": round((bsz * seqlen) / max(total_patches, 1), 3),
            "kv_sequence_reduction_ratio": round((bsz * seqlen) / max(total_patches, 1), 3),
        }
        return patch_x, patch_voc, patch_esc, sym_patch_ids, stats

    def forward(
        self,
        input_ids: torch.Tensor,
        labels: torch.Tensor | None = None,
        *,
        return_kv_cache_stats: bool = False,
    ) -> Dict[str, Any]:
        x = self.tok_emb(input_ids) + self.prior_gate * self.ogham_phase_prior[input_ids]
        if self.use_dynamic_wavepackets:
            x = x + 0.15 * self.ngram_emb(self._causal_3gram_hash(input_ids))

        xc = F.pad(x.transpose(1, 2), (2, 0))
        sym_local = x + 0.1 * self.local_conv(xc).transpose(1, 2)

        # Zero-parameter Auris KV-9 vocalic (g == 3 & c != 0 on 5-bit Ogham states) & KV-3 escape masks
        is_ogham5 = input_ids < 32
        vocalic_sym = (is_ogham5 & ((input_ids >> 3) == 3) & ((input_ids & 0x7) != 0)).float()
        escape_sym = ((input_ids == OghamWavepacketCodec.ESC_RAW) | (input_ids >= 32)).float()

        captured_k: List[torch.Tensor] | None = [] if return_kv_cache_stats else None
        wavepacket_stats: Dict[str, float] | None = None

        if self.use_dynamic_wavepackets:
            patch_x, patch_voc, patch_esc, sym_patch_ids, wavepacket_stats = self._segment_batch_wavepackets(
                input_ids, sym_local, vocalic_sym, escape_sym
            )
            h_backbone = patch_x
            for layer in self.layers:
                h_backbone = layer(
                    h_backbone,
                    vocalic_mask=patch_voc,
                    escape_mask=patch_esc,
                    capture_kv=captured_k,
                )
            decoded = self.cross_decoder(sym_local, h_backbone, sym_patch_ids)
        else:
            decoded = sym_local
            for layer in self.layers:
                decoded = layer(
                    decoded,
                    vocalic_mask=vocalic_sym,
                    escape_mask=escape_sym,
                    capture_kv=captured_k,
                )

        logits = self.lm_head(self.norm_out(decoded))
        out: Dict[str, Any] = {"logits": logits}
        if wavepacket_stats is not None:
            out["wavepacket_stats"] = wavepacket_stats
        if labels is not None:
            shift_logits = logits[:, :-1, :].contiguous()
            shift_labels = labels[:, 1:].contiguous()
            out["loss"] = F.cross_entropy(
                shift_logits.view(-1, shift_logits.size(-1)),
                shift_labels.view(-1),
                ignore_index=-100,
            )
        if return_kv_cache_stats and captured_k:
            head_dim = self.cfg.d_model // self.cfg.n_q_heads
            kv_engine = HybridPolarQJLKVCache(n_layers=max(self.cfg.n_layers, 8), head_dim=head_dim)
            k0 = captured_k[0][0, 0].detach().cpu().float().numpy()  # (seq, head_dim)
            comp = kv_engine.compress_keys(k0, layer_idx=1)
            out["kv_cache_stats"] = {
                "auris_kv_heads": self.cfg.n_kv_heads,
                "layer1_method": comp["method"],
                "effective_bits_per_element_80L": HybridPolarQJLKVCache(n_layers=80, head_dim=128).effective_bits_per_element(),
                "backbone_kv_steps": int(k0.shape[0]),
            }
        return out

    def count_params(self) -> int:
        return sum(p.numel() for p in self.parameters())

    def compress_to_gpnc(self) -> Dict[str, Any]:
        """Convert backbone linear projections into packed 1.750-bit GPNCPrimeSpiralLinear layers."""
        converted = 0
        bf16_bytes = 0
        gpnc_bytes = 0
        for layer_idx, block in enumerate(self.layers):
            for parent, attr in (
                (block.attn, "q_proj"),
                (block.attn, "k_proj"),
                (block.attn, "v_proj"),
                (block.attn, "o_proj"),
                (block, "gate_proj"),
                (block, "up_proj"),
                (block, "down_proj"),
            ):
                mod = getattr(parent, attr)
                if isinstance(mod, nn.Linear):
                    g_lin = GPNCPrimeSpiralLinear.from_linear(mod, layer_id=layer_idx * 10 + converted)
                    setattr(parent, attr, g_lin)
                    n_p = mod.out_features * mod.in_features
                    bf16_bytes += n_p * 2
                    gpnc_bytes += int(math.ceil(n_p * 1.75 / 8.0))
                    converted += 1
        self.compressed = True
        return {
            "converted_layers": converted,
            "backbone_bf16_bytes": bf16_bytes,
            "backbone_gpnc_1p75b_bytes": gpnc_bytes,
            "backbone_compression_ratio": round(bf16_bytes / max(gpnc_bytes, 1), 4),
            "bits_per_param": 1.75,
        }


__all__ = [
    "FIBONACCI_ECHO_TAPS",
    "HNCv2Config",
    "HNCHarmonicLLMv2",
    "build_gate_f5_permuted_codec",
]
