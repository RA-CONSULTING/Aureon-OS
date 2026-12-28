"""Local HNC Harmonic LLM (v2) Architecture — Ogham32 + 9-Head Auris GQA + mod-5 phi-RoPE + GPNC.

Implements the trainable sovereign v2 model family described in *The HNC Harmonic LLM (v2)*
and *5-Bit Ogham HNC LLM Integration* (December 2026):
  - Input: Ogham32 hybrid token IDs `0..287` (`0..31` 5-bit Ogham states, `32..287` raw UTF-8 escapes)
  - Layer-0 Phase Seeding: Deterministic isometric Clifford Torus `S^3` + Vogel-spiral additive
    residual priors on states `0..31` (mitigating FM-4/FM-5)
  - Local Wavepacket Encoder: Causal depthwise residual smoothing before global attention
  - Backbone: 9-Head Auris Grouped-Query Attention (`n_kv_heads=9`) + modulo-5 `phi`-RoPE +
    HNC Master Formula Causal Echo (`beta = 0.60 + 0.42 * sigmoid(beta_raw) in (0.60, 1.02)`) +
    saturating Observer `alpha * tanh(g * x)` + SwiGLU FFN
  - Compression: `compress_to_gpnc()` converts backbone linear projections into packed
    1.750-bit Vogel-Prime spiral `GPNCPrimeSpiralLinear` modules (9.14x smaller than BF16).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List

import torch
import torch.nn as nn
import torch.nn.functional as F

from aureon.core.gpnc_prime_compression import (
    GPNCPrimeSpiralLinear,
    apply_mod5_phi_rope,
)
from aureon.decoders.ogham_wavepacket import OghamWavepacketCodec


@dataclass
class HNCv2Config:
    vocab_size: int = 288
    d_model: int = 288
    n_layers: int = 6
    n_q_heads: int = 18
    n_kv_heads: int = 9  # 1-to-1 Auris 9-node symbolic taxonomy mapping
    d_ff: int = 768
    max_seq_len: int = 256
    rms_norm_eps: float = 1e-6


class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6) -> None:
        super().__init__()
        self.eps = eps
        self.weight = nn.Parameter(torch.ones(dim))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        norm = x.float().pow(2).mean(-1, keepdim=True).add(self.eps).rsqrt()
        return (x.float() * norm).to(x.dtype) * self.weight


class AurisGQAAttention(nn.Module):
    """9-Head Auris Grouped-Query Attention with modulo-5 phi-RoPE."""

    def __init__(self, cfg: HNCv2Config) -> None:
        super().__init__()
        assert cfg.d_model % cfg.n_q_heads == 0
        assert cfg.n_q_heads % cfg.n_kv_heads == 0
        self.n_q_heads = cfg.n_q_heads
        self.n_kv_heads = cfg.n_kv_heads
        self.n_rep = cfg.n_q_heads // cfg.n_kv_heads
        self.head_dim = cfg.d_model // cfg.n_q_heads
        self.q_proj = nn.Linear(cfg.d_model, cfg.n_q_heads * self.head_dim, bias=False)
        self.k_proj = nn.Linear(cfg.d_model, cfg.n_kv_heads * self.head_dim, bias=False)
        self.v_proj = nn.Linear(cfg.d_model, cfg.n_kv_heads * self.head_dim, bias=False)
        self.o_proj = nn.Linear(cfg.d_model, cfg.d_model, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seqlen, _ = x.shape
        q = self.q_proj(x).view(bsz, seqlen, self.n_q_heads, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(bsz, seqlen, self.n_kv_heads, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(bsz, seqlen, self.n_kv_heads, self.head_dim).transpose(1, 2)

        pos = torch.arange(seqlen, device=x.device)
        q, k = apply_mod5_phi_rope(q, k, pos)

        if self.n_rep > 1:
            k = k.repeat_interleave(self.n_rep, dim=1)
            v = v.repeat_interleave(self.n_rep, dim=1)

        out = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        out = out.transpose(1, 2).contiguous().view(bsz, seqlen, -1)
        return self.o_proj(out)


class HNCv2Block(nn.Module):
    """Transformer block coupled with bounded HNC Master Formula observer & causal echo."""

    def __init__(self, cfg: HNCv2Config) -> None:
        super().__init__()
        self.norm1 = RMSNorm(cfg.d_model, cfg.rms_norm_eps)
        self.attn = AurisGQAAttention(cfg)
        self.norm2 = RMSNorm(cfg.d_model, cfg.rms_norm_eps)
        self.gate_proj = nn.Linear(cfg.d_model, cfg.d_ff, bias=False)
        self.up_proj = nn.Linear(cfg.d_model, cfg.d_ff, bias=False)
        self.down_proj = nn.Linear(cfg.d_ff, cfg.d_model, bias=False)

        # Master Formula: alpha * tanh(g * x) + beta * x(t - tau), beta strictly inside (0.60, 1.02)
        self.alpha = nn.Parameter(torch.tensor(0.08))
        self.gain = nn.Parameter(torch.tensor(1.0))
        self.beta_raw = nn.Parameter(torch.tensor(0.0))
        self.echo_scale = nn.Parameter(torch.tensor(0.04))

    def beta_clamped(self) -> torch.Tensor:
        return 0.60 + 0.42 * torch.sigmoid(self.beta_raw)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = x + self.attn(self.norm1(x))
        # Causal 1-step delayed echo + saturating observer damping
        echo = F.pad(h[:, :-1, :], (0, 0, 1, 0))
        obs = self.alpha * torch.tanh(self.gain * h) + self.echo_scale * self.beta_clamped() * echo
        h = h + obs
        ff = self.down_proj(F.silu(self.gate_proj(self.norm2(h))) * self.up_proj(self.norm2(h)))
        return h + ff


class HNCHarmonicLLMv2(nn.Module):
    """Sovereign Ogham32 + 9-Head Auris GQA + mod-5 phi-RoPE + GPNC LLM (v2)."""

    def __init__(self, cfg: HNCv2Config | None = None) -> None:
        super().__init__()
        self.cfg = cfg or HNCv2Config()
        self.tok_emb = nn.Embedding(self.cfg.vocab_size, self.cfg.d_model)

        # Deterministic Vogel-spiral + Clifford Torus S^3 phase priors on Ogham32 states (0..31)
        z_vogel, q_s3 = OghamWavepacketCodec.build_vogel_clifford_tables()
        prior = torch.zeros((self.cfg.vocab_size, self.cfg.d_model), dtype=torch.float32)
        for s in range(32):
            vec6 = torch.tensor(
                [z_vogel[s].real, z_vogel[s].imag, q_s3[s, 0], q_s3[s, 1], q_s3[s, 2], q_s3[s, 3]],
                dtype=torch.float32,
            )
            reps = (self.cfg.d_model + 5) // 6
            prior[s] = vec6.repeat(reps)[: self.cfg.d_model]
        self.register_buffer("ogham_phase_prior", prior)
        self.prior_gate = nn.Parameter(torch.tensor(0.10))

        # Local causal wavepacket pooling convolution (kernel=3)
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

    def forward(
        self,
        input_ids: torch.Tensor,
        labels: torch.Tensor | None = None,
    ) -> Dict[str, torch.Tensor]:
        x = self.tok_emb(input_ids) + self.prior_gate * self.ogham_phase_prior[input_ids]
        # Causal depthwise conv preserving sequence causality
        xc = F.pad(x.transpose(1, 2), (2, 0))
        x = x + 0.1 * self.local_conv(xc).transpose(1, 2)
        for layer in self.layers:
            x = layer(x)
        logits = self.lm_head(self.norm_out(x))
        out: Dict[str, torch.Tensor] = {"logits": logits}
        if labels is not None:
            shift_logits = logits[:, :-1, :].contiguous()
            shift_labels = labels[:, 1:].contiguous()
            out["loss"] = F.cross_entropy(
                shift_logits.view(-1, shift_logits.size(-1)),
                shift_labels.view(-1),
                ignore_index=-100,
            )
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


__all__ = ["HNCv2Config", "HNCHarmonicLLMv2"]
