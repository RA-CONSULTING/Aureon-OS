"""Pure-PyTorch in-house LoRA adapter engine for Aureon-OS (`aureon-7b-v65k`).

Zero external PEFT downloads: works directly on `nn.Linear` and `bitsandbytes`
`Linear4bit` / `Linear8bitLt` layers while leaving canonical base weights
(`runs/aureon-7b-v65k/hf/model.safetensors`) 100% immutable and SHA-256 intact.
"""

from __future__ import annotations

import contextlib
import contextvars
import json
import math
from pathlib import Path
from typing import Any, Iterable, Iterator

import torch
import torch.nn as nn
from safetensors.torch import load_file as safetensors_load_file
from safetensors.torch import save_file as safetensors_save_file

_ACTIVE_LORA_HAT: contextvars.ContextVar[str] = contextvars.ContextVar(
    "aureon_active_lora_hat", default="default"
)


def get_active_lora_hat() -> str:
    """Return the active Modular LoRA Knowledge Hat name for the current execution context."""
    return _ACTIVE_LORA_HAT.get()


@contextlib.contextmanager
def use_lora_hat(hat_name: str) -> Iterator[str]:
    """Temporarily switch active Modular LoRA Knowledge Hat (`default`, `coding`, `base_only`, etc.)."""
    token = _ACTIVE_LORA_HAT.set(str(hat_name or "default").strip().lower())
    try:
        yield _ACTIVE_LORA_HAT.get()
    finally:
        _ACTIVE_LORA_HAT.reset(token)

DEFAULT_TARGET_MODULES: tuple[str, ...] = (
    "q_proj",
    "k_proj",
    "v_proj",
    "o_proj",
    "gate_proj",
    "up_proj",
    "down_proj",
)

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

VOICE_SYSTEM_PREFIX = (
    "You are Aureon-OS speaking in the explicitly selected voice="
)


def _infer_linear_dims(layer: nn.Module) -> tuple[int, int]:
    in_features = getattr(layer, "in_features", None)
    out_features = getattr(layer, "out_features", None)
    if isinstance(in_features, int) and isinstance(out_features, int):
        return in_features, out_features
    weight = getattr(layer, "weight", None)
    if weight is not None and weight.ndim == 2:
        return int(weight.shape[1]), int(weight.shape[0])
    raise TypeError(f"Cannot infer linear dimensions for layer {type(layer).__name__}")


def _infer_layer_device(layer: nn.Module) -> torch.device:
    weight = getattr(layer, "weight", None)
    if weight is not None:
        return weight.device
    for p in layer.parameters():
        return p.device
    for b in layer.buffers():
        return b.device
    return torch.device("cpu")


class LoRALinear(nn.Module):
    """Low-rank adapter wrapping a frozen dense or 4-bit/8-bit quantized linear layer."""

    def __init__(
        self,
        base_layer: nn.Module,
        *,
        r: int = 16,
        alpha: float = 32.0,
        dropout: float = 0.05,
        dtype: torch.dtype = torch.bfloat16,
    ) -> None:
        super().__init__()
        if r <= 0:
            raise ValueError(f"LoRA rank r must be positive, got {r}")
        self.base_layer = base_layer
        for param in self.base_layer.parameters():
            param.requires_grad = False

        self.in_features, self.out_features = _infer_linear_dims(base_layer)
        self.r = int(r)
        self.alpha = float(alpha)
        self.scaling = self.alpha / float(self.r)
        self.dropout = nn.Dropout(p=float(dropout)) if dropout > 0.0 else nn.Identity()

        device = _infer_layer_device(base_layer)
        self.lora_A = nn.Parameter(
            torch.empty((self.r, self.in_features), dtype=dtype, device=device)
        )
        self.lora_B = nn.Parameter(
            torch.zeros((self.out_features, self.r), dtype=dtype, device=device)
        )
        nn.init.kaiming_uniform_(self.lora_A, a=math.sqrt(5))
        self.extra_hats_A = nn.ParameterDict()
        self.extra_hats_B = nn.ParameterDict()
        self.extra_hat_scalings: dict[str, float] = {}

    def register_hat(
        self,
        hat_name: str,
        weight_a: torch.Tensor,
        weight_b: torch.Tensor,
        *,
        r: int,
        alpha: float,
    ) -> None:
        key = str(hat_name).strip().lower()
        dev = self.lora_A.device
        dt = self.lora_A.dtype
        self.extra_hats_A[key] = nn.Parameter(
            weight_a.detach().to(device=dev, dtype=dt).contiguous(), requires_grad=False
        )
        self.extra_hats_B[key] = nn.Parameter(
            weight_b.detach().to(device=dev, dtype=dt).contiguous(), requires_grad=False
        )
        self.extra_hat_scalings[key] = float(alpha) / float(max(int(r), 1))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        base_out = self.base_layer(x)
        hat = get_active_lora_hat()
        if hat in ("none", "base_only"):
            return base_out
        if hat in self.extra_hats_A and hat in self.extra_hats_B:
            mat_a = self.extra_hats_A[hat]
            mat_b = self.extra_hats_B[hat]
            scale = self.extra_hat_scalings.get(hat, 1.0)
        else:
            mat_a = self.lora_A
            mat_b = self.lora_B
            scale = self.scaling
        x_cast = x if x.dtype == mat_a.dtype else x.to(mat_a.dtype)
        if self.training:
            x_cast = self.dropout(x_cast)
        delta = nn.functional.linear(nn.functional.linear(x_cast, mat_a), mat_b)
        if scale != 1.0:
            delta = delta * scale
        return base_out + (delta if delta.dtype == base_out.dtype else delta.to(base_out.dtype))


def inject_lora(
    model: nn.Module,
    *,
    r: int = 16,
    alpha: float = 32.0,
    dropout: float = 0.05,
    target_modules: Iterable[str] = DEFAULT_TARGET_MODULES,
    dtype: torch.dtype = torch.bfloat16,
) -> list[str]:
    """Freeze all base parameters and wrap matching transformer layer projections with LoRALinear."""
    targets = set(target_modules)
    for param in model.parameters():
        param.requires_grad = False

    replaced: list[str] = []
    layers_root = getattr(getattr(model, "model", model), "layers", None)
    search_root = layers_root if isinstance(layers_root, nn.Module) else model
    prefix = "model.layers." if search_root is layers_root else ""

    for mod_name, module in list(search_root.named_modules()):
        for child_name, child in list(module.named_children()):
            if child_name not in targets:
                continue
            if isinstance(child, LoRALinear):
                continue
            if not hasattr(child, "in_features") or not hasattr(child, "out_features"):
                continue
            wrapped = LoRALinear(
                child,
                r=r,
                alpha=alpha,
                dropout=dropout,
                dtype=dtype,
            )
            setattr(module, child_name, wrapped)
            full_path = f"{prefix}{mod_name}.{child_name}".lstrip(".")
            replaced.append(full_path)

    return replaced


def lora_parameters(model: nn.Module) -> list[nn.Parameter]:
    """Return all trainable LoRA A/B parameters in deterministic order."""
    params: list[nn.Parameter] = []
    for module in model.modules():
        if isinstance(module, LoRALinear):
            params.append(module.lora_A)
            params.append(module.lora_B)
    return params


def save_lora_adapter(
    model: nn.Module,
    out_dir: str | Path,
    config_meta: dict[str, Any] | None = None,
    *,
    max_shard_bytes: int | None = None,
) -> dict[str, Any]:
    """Save only LoRA A/B tensors as safetensors (single or sharded) alongside adapter_config.json."""
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    tensors: dict[str, torch.Tensor] = {}
    r_val: int | None = None
    alpha_val: float | None = None
    target_names: set[str] = set()

    for name, module in model.named_modules():
        if isinstance(module, LoRALinear):
            tensors[f"{name}.lora_A"] = module.lora_A.detach().to("cpu", dtype=torch.bfloat16).contiguous()
            tensors[f"{name}.lora_B"] = module.lora_B.detach().to("cpu", dtype=torch.bfloat16).contiguous()
            if r_val is None:
                r_val = module.r
                alpha_val = module.alpha
            target_names.add(name.rsplit(".", 1)[-1])

    if not tensors:
        raise RuntimeError("No LoRALinear modules found on model; nothing to save.")

    shards_meta: list[str] = []
    total_bytes = sum(t.numel() * t.element_size() for t in tensors.values())
    if max_shard_bytes and max_shard_bytes > 0 and total_bytes > max_shard_bytes:
        buckets: list[dict[str, torch.Tensor]] = []
        cur_bucket: dict[str, torch.Tensor] = {}
        cur_bytes = 0
        for k, t in tensors.items():
            t_bytes = t.numel() * t.element_size()
            if cur_bucket and (cur_bytes + t_bytes > max_shard_bytes):
                buckets.append(cur_bucket)
                cur_bucket = {}
                cur_bytes = 0
            cur_bucket[k] = t
            cur_bytes += t_bytes
        if cur_bucket:
            buckets.append(cur_bucket)
        num_shards = len(buckets)
        for idx, bucket in enumerate(buckets, 1):
            shard_name = f"adapter_model-{idx:05d}-of-{num_shards:05d}.safetensors"
            safetensors_save_file(bucket, str(target_dir / shard_name))
            shards_meta.append(shard_name)
    else:
        weights_path = target_dir / "adapter_model.safetensors"
        safetensors_save_file(tensors, str(weights_path))

    cfg: dict[str, Any] = {
        "format": "aureon-lora-v1",
        "r": r_val or 16,
        "alpha": alpha_val or 32.0,
        "dropout": 0.0,
        "target_modules": sorted(target_names),
        "adapter_module_count": len(tensors) // 2,
        "trainable_params": sum(t.numel() for t in tensors.values()),
    }
    if shards_meta:
        cfg["shards"] = shards_meta
    if config_meta:
        cfg.update(config_meta)

    cfg_path = target_dir / "adapter_config.json"
    cfg_path.write_text(json.dumps(cfg, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return cfg


def _load_adapter_safetensors(src_dir: Path, cfg: dict[str, Any]) -> tuple[dict[str, torch.Tensor], str]:
    """Load LoRA weights from either single-file or sharded safetensors in src_dir."""
    single_path = src_dir / "adapter_model.safetensors"
    if single_path.is_file():
        return safetensors_load_file(str(single_path), device="cpu"), str(single_path)

    shard_names = cfg.get("shards")
    if isinstance(shard_names, list) and shard_names:
        shard_paths = [src_dir / str(name) for name in shard_names]
    else:
        shard_paths = sorted(src_dir.glob("adapter_model-*-of-*.safetensors"))

    if not shard_paths or not all(p.is_file() for p in shard_paths):
        raise FileNotFoundError(f"Missing Aureon LoRA adapter weights in {src_dir}")

    merged: dict[str, torch.Tensor] = {}
    for sp in shard_paths:
        part = safetensors_load_file(str(sp), device="cpu")
        merged.update(part)
    return merged, f"{src_dir} ({len(shard_paths)} shards)"


def load_lora_adapter(
    model: nn.Module,
    adapter_dir: str | Path,
    *,
    trainable: bool = False,
    dropout: float = 0.0,
) -> dict[str, Any]:
    """Inject LoRA structure from adapter_config.json and load single or sharded safetensors."""
    src_dir = Path(adapter_dir).resolve()
    cfg_path = src_dir / "adapter_config.json"
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Missing Aureon LoRA adapter_config.json in {src_dir}")

    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    state, weights_label = _load_adapter_safetensors(src_dir, cfg)
    r = int(cfg.get("r", 16))
    alpha = float(cfg.get("alpha", 32.0))
    targets = tuple(cfg.get("target_modules") or DEFAULT_TARGET_MODULES)

    inject_lora(
        model,
        r=r,
        alpha=alpha,
        dropout=dropout if trainable else 0.0,
        target_modules=targets,
        dtype=torch.bfloat16,
    )

    loaded = 0
    with torch.no_grad():
        for name, module in model.named_modules():
            if not isinstance(module, LoRALinear):
                continue
            key_a = f"{name}.lora_A"
            key_b = f"{name}.lora_B"
            if key_a not in state or key_b not in state:
                raise KeyError(f"Missing LoRA tensors for module {name} in {weights_label}")
            dev = module.lora_A.device
            module.lora_A.copy_(state[key_a].to(device=dev, dtype=module.lora_A.dtype))
            module.lora_B.copy_(state[key_b].to(device=dev, dtype=module.lora_B.dtype))
            module.lora_A.requires_grad = bool(trainable)
            module.lora_B.requires_grad = bool(trainable)
            loaded += 1

    if loaded == 0:
        raise RuntimeError(f"Adapter {src_dir} matched 0 LoRA modules on model")

    if trainable:
        model.train()
    else:
        model.eval()
    return {
        "adapter_dir": str(src_dir),
        "format": cfg.get("format", "aureon-lora-v1"),
        "r": r,
        "alpha": alpha,
        "target_modules": list(targets),
        "loaded_modules": loaded,
        "trainable_params": int(cfg.get("trainable_params") or 0),
        "base_weight_sha256": cfg.get("base_weight_sha256"),
        "trained_rows": cfg.get("trained_rows"),
        "final_loss": cfg.get("final_loss"),
    }


def register_named_lora_hat(
    model: nn.Module,
    hat_name: str,
    adapter_dir: str | Path,
) -> dict[str, Any]:
    """Attach an additional read-only Modular LoRA Knowledge Hat onto an existing LoRA-wrapped model."""
    key = str(hat_name or "").strip().lower()
    if not key or key in ("default", "none", "base_only"):
        raise ValueError(f"Invalid named LoRA hat: {hat_name!r}")

    has_lora = any(isinstance(m, LoRALinear) for m in model.modules())
    if not has_lora:
        meta = load_lora_adapter(model, adapter_dir, trainable=False, dropout=0.0)
        return {"hat_name": key, "registered_as_default": True, **meta}

    src_dir = Path(adapter_dir).resolve()
    cfg_path = src_dir / "adapter_config.json"
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Missing Aureon LoRA adapter_config.json in {src_dir}")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    state, weights_label = _load_adapter_safetensors(src_dir, cfg)
    r = int(cfg.get("r", 16))
    alpha = float(cfg.get("alpha", 32.0))

    loaded = 0
    with torch.no_grad():
        for name, module in model.named_modules():
            if not isinstance(module, LoRALinear):
                continue
            key_a = f"{name}.lora_A"
            key_b = f"{name}.lora_B"
            if key_a not in state or key_b not in state:
                raise KeyError(f"Missing LoRA tensors for module {name} in {weights_label}")
            module.register_hat(key, state[key_a], state[key_b], r=r, alpha=alpha)
            loaded += 1

    if loaded == 0:
        raise RuntimeError(f"Named hat {key!r} from {src_dir} matched 0 LoRALinear modules")

    model.eval()
    return {
        "hat_name": key,
        "adapter_dir": str(src_dir),
        "format": cfg.get("format", "aureon-lora-v1"),
        "r": r,
        "alpha": alpha,
        "loaded_modules": loaded,
        "trainable_params": int(cfg.get("trainable_params") or 0),
        "base_weight_sha256": cfg.get("base_weight_sha256"),
        "trained_rows": cfg.get("trained_rows"),
        "final_loss": cfg.get("final_loss"),
    }


def initialize_gpnc_residual_lora(
    model: nn.Module,
    base_model_dir: str | Path,
    *,
    r: int = 16,
    alpha: float = 32.0,
    dropout: float = 0.0,
    target_modules: Iterable[str] = DEFAULT_TARGET_MODULES,
    prior_lora_dir: str | Path | None = None,
    svd_oversample: int = 8,
    svd_niter: int = 2,
    compute_device: str | torch.device = "cuda",
    dtype: torch.dtype = torch.bfloat16,
) -> dict[str, Any]:
    """Wrap GPNCPrimeSpiralLinear layers in LoRALinear and SVD-initialize on the exact quantization residual.

    For each targeted linear layer where ``W_gpnc`` is the 1.750-bit Vogel-Prime spiral base weight,
    computes ``R = W_target - W_gpnc`` (optionally folding a prior BF16/4-bit LoRA adapter's delta
    into ``W_target = W_bf16 + (B_prior @ A_prior) * scale_prior``), then assigns the top-r truncated
    randomized SVD of ``R`` directly into ``(lora_A, lora_B)``.

    Streams tensors one-by-one from ``base_model_dir/model.safetensors`` (read-only) so host RAM and
    RTX 5060 VRAM stay bounded well under 8 GiB.
    """
    from safetensors import safe_open

    base_dir = Path(base_model_dir).resolve()
    st_path = base_dir / "model.safetensors"
    if not st_path.is_file():
        raise FileNotFoundError(f"Missing canonical model.safetensors in {base_dir}")

    comp_dev = torch.device(compute_device)
    replaced = inject_lora(
        model,
        r=r,
        alpha=alpha,
        dropout=dropout,
        target_modules=target_modules,
        dtype=dtype,
    )
    if not replaced:
        raise RuntimeError("No target linear layers matched for GPNC-Residual LoRA injection")

    prior_state: dict[str, torch.Tensor] | None = None
    prior_scale = 1.0
    prior_folded = False
    if prior_lora_dir is not None and str(prior_lora_dir).strip():
        p_dir = Path(prior_lora_dir).resolve()
        p_cfg_path = p_dir / "adapter_config.json"
        if p_cfg_path.is_file():
            p_cfg = json.loads(p_cfg_path.read_text(encoding="utf-8"))
            prior_state, _ = _load_adapter_safetensors(p_dir, p_cfg)
            p_r = int(p_cfg.get("r", 16))
            p_alpha = float(p_cfg.get("alpha", 32.0))
            prior_scale = p_alpha / float(max(p_r, 1))
            prior_folded = True

    cos_before_vals: list[float] = []
    cos_after_vals: list[float] = []
    err_before_vals: list[float] = []
    err_after_vals: list[float] = []
    calibrated = 0

    with safe_open(str(st_path), framework="pt", device="cpu") as fh:
        key_set = set(fh.keys())
        for name, module in model.named_modules():
            if not isinstance(module, LoRALinear):
                continue
            w_key = f"{name}.weight"
            if w_key not in key_set:
                continue
            if not hasattr(module.base_layer, "dequantize_weight"):
                continue

            with torch.no_grad():
                w_target = fh.get_tensor(w_key).to(device=comp_dev, dtype=torch.float32)
                if prior_state is not None:
                    ka = f"{name}.lora_A"
                    kb = f"{name}.lora_B"
                    if ka in prior_state and kb in prior_state:
                        pa = prior_state[ka].to(device=comp_dev, dtype=torch.float32)
                        pb = prior_state[kb].to(device=comp_dev, dtype=torch.float32)
                        w_target = w_target + (pb @ pa) * prior_scale
                        del pa, pb

                w_gpnc = module.base_layer.dequantize_weight(dtype=torch.float32).to(comp_dev)
                residual = w_target - w_gpnc

                norm_t = float(torch.linalg.norm(w_target).item())
                norm_r0 = float(torch.linalg.norm(residual).item())
                err_before_vals.append(norm_r0 / max(norm_t, 1e-12))

                flat_t = w_target.reshape(-1)
                flat_g = w_gpnc.reshape(-1)
                cos0 = float(
                    torch.nn.functional.cosine_similarity(flat_t.unsqueeze(0), flat_g.unsqueeze(0)).item()
                )
                cos_before_vals.append(cos0)

                q_rank = min(module.r + int(svd_oversample), min(int(residual.shape[0]), int(residual.shape[1])))
                u_mat, s_vec, v_mat = torch.svd_lowrank(residual, q=q_rank, niter=int(svd_niter))
                u_r = u_mat[:, : module.r]
                s_r = torch.clamp(s_vec[: module.r], min=0.0)
                v_r = v_mat[:, : module.r]
                sqrt_s = torch.sqrt(s_r)
                inv_sqrt_scale = 1.0 / math.sqrt(max(module.scaling, 1e-12))

                lora_b_f32 = (u_r * sqrt_s.unsqueeze(0)) * inv_sqrt_scale
                lora_a_f32 = (sqrt_s.unsqueeze(1) * v_r.T) * inv_sqrt_scale

                dev = module.lora_A.device
                module.lora_B.copy_(lora_b_f32.to(device=dev, dtype=module.lora_B.dtype))
                module.lora_A.copy_(lora_a_f32.to(device=dev, dtype=module.lora_A.dtype))

                # Measure post-calibration reconstruction fidelity in exact BF16-stored adapter dtype
                delta = (module.lora_B.float().to(comp_dev) @ module.lora_A.float().to(comp_dev)) * module.scaling
                w_rec = w_gpnc + delta
                norm_r1 = float(torch.linalg.norm(w_target - w_rec).item())
                err_after_vals.append(norm_r1 / max(norm_t, 1e-12))
                cos1 = float(
                    torch.nn.functional.cosine_similarity(
                        flat_t.unsqueeze(0), w_rec.reshape(-1).unsqueeze(0)
                    ).item()
                )
                cos_after_vals.append(cos1)

                del w_target, w_gpnc, residual, u_mat, s_vec, v_mat, u_r, s_r, v_r, lora_b_f32, lora_a_f32, delta, w_rec
                calibrated += 1
                if comp_dev.type == "cuda" and calibrated % 14 == 0:
                    torch.cuda.empty_cache()

    if comp_dev.type == "cuda":
        torch.cuda.empty_cache()

    mean = lambda vals: round(sum(vals) / len(vals), 6) if vals else 0.0
    return {
        "layers_calibrated": calibrated,
        "lora_modules_total": len(replaced),
        "r": int(r),
        "alpha": float(alpha),
        "prior_lora_folded": prior_folded,
        "prior_lora_dir": str(prior_lora_dir) if prior_folded else None,
        "mean_cosine_before": mean(cos_before_vals),
        "mean_cosine_after": mean(cos_after_vals),
        "mean_rel_error_before": mean(err_before_vals),
        "mean_rel_error_after": mean(err_after_vals),
    }


__all__ = [
    "ASSISTANT_SYSTEM",
    "CODE_ASSISTANT_SYSTEM",
    "DEFAULT_TARGET_MODULES",
    "LoRALinear",
    "VOICE_SYSTEM_PREFIX",
    "get_active_lora_hat",
    "initialize_gpnc_residual_lora",
    "inject_lora",
    "load_lora_adapter",
    "lora_parameters",
    "register_named_lora_hat",
    "save_lora_adapter",
    "use_lora_hat",
]
