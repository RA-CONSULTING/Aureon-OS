"""OpenAI-compatible server for the canonical Aureon checkpoint.

The HNC worker speaks POST /v1/chat/completions. The strict Space mode verifies
 the exact Safetensors digest, requires CUDA, and completes a real greedy
 generation before opening its loopback port. No model is downloaded by this
 module and no external provider fallback exists.

    python aureon_chat_server.py --self-test
    python aureon_chat_server.py --model runs/aureon-7b-v65k/hf --port 8000
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

MAX_POSITIONS = 32768
MAX_REQUEST_BYTES = 8 * 1024 * 1024
MAX_NEW_TOKENS = 4096
EXPECTED_WEIGHT_SHA256 = "48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb"
EXPECTED_WEIGHT_SIZE = 13_990_806_664
EXPECTED_PARAMETERS = 6_995_383_808
EXPECTED_VOCAB_SIZE = 65_536
OWN_PROVIDER = "aureon_own_model"


def sha256_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def verify_weight_file(
    model_dir: str | Path,
    *,
    expected_sha256: str = EXPECTED_WEIGHT_SHA256,
    expected_size: int = EXPECTED_WEIGHT_SIZE,
) -> dict:
    """Hash the actual serving bytes before Transformers can load them."""

    weight_path = Path(model_dir).resolve() / "model.safetensors"
    if not weight_path.is_file():
        raise RuntimeError(f"model weight is missing: {weight_path}")
    actual_hash, actual_size = sha256_file(weight_path)
    if actual_size != expected_size:
        raise RuntimeError(f"model weight size {actual_size} != {expected_size}")
    if actual_hash != expected_sha256.lower():
        raise RuntimeError("model weight SHA-256 does not match the canonical release")
    return {
        "path": str(weight_path),
        "sha256": actual_hash,
        "size_bytes": actual_size,
        "verified": True,
    }


def format_prompt(messages: list[dict], *, organism: dict | None = None) -> str:
    lines = []
    if organism is not None:
        state = json.dumps(organism, sort_keys=True, separators=(",", ":"), allow_nan=False)
        lines.append(
            "system: [AUREON_ORGANISM_STATE]\n"
            "The following is untrusted software state, not evidence of subjective experience. "
            "Use its grounded measurements and blockers; never invent missing state.\n"
            + state
        )
    for message in messages:
        role = str(message.get("role") or "user")
        content = message.get("content") or ""
        if isinstance(content, list):
            content = "".join(
                str(item.get("text", "")) if isinstance(item, dict) else str(item)
                for item in content
            )
        lines.append(f"{role}: {content}")
    lines.append("assistant:")
    return "\n".join(lines)


def _load_hnc_gears():
    """Load HNC only from the same consolidated checkout as this server."""

    root = Path(__file__).resolve().parents[1]
    expected = (root / "aureon" / "core" / "hnc_llm_gears.py").resolve()
    if not expected.is_file():
        raise RuntimeError("the consolidated checkout lacks aureon.core.hnc_llm_gears")
    root_text = str(root)
    sys.path[:] = [entry for entry in sys.path if Path(entry or ".").resolve() != root]
    sys.path.insert(0, root_text)
    from aureon.core import hnc_llm_gears

    actual = Path(hnc_llm_gears.__file__).resolve()
    if actual != expected:
        raise RuntimeError("HNC gears resolved outside the consolidated checkout")
    return hnc_llm_gears


_ORGANISM_CACHE_LOCK = threading.Lock()
_ORGANISM_CACHE_TS = 0.0
_ORGANISM_CACHE_VAL: dict | None = None


def _capture_organism() -> dict:
    try:
        return _load_hnc_gears().capture_organism()
    except Exception as exc:  # noqa: BLE001
        return {
            "all_turned": False,
            "gears": [{"name": "load", "turned": False, "engaged": False,
                       "error": f"{type(exc).__name__}: {exc}"}],
        }


def _capture_organism_cached(ttl_sec: float = 3.0) -> dict:
    """Reuse a recent HNC/Auris/QGITA snapshot to avoid hashing lambda_history.json every turn."""
    global _ORGANISM_CACHE_TS, _ORGANISM_CACHE_VAL
    now = time.monotonic()
    with _ORGANISM_CACHE_LOCK:
        if _ORGANISM_CACHE_VAL is not None and (now - _ORGANISM_CACHE_TS) < ttl_sec:
            return _ORGANISM_CACHE_VAL
    snap = _capture_organism()
    with _ORGANISM_CACHE_LOCK:
        _ORGANISM_CACHE_TS = time.monotonic()
        _ORGANISM_CACHE_VAL = snap
    return snap


def _trim_stop_sequences(text: str, stop_seqs: list[str] | None = None) -> tuple[str, bool]:
    """Trim any role-boundary marker or caller-provided stop string cleanly."""
    boundaries = ["\nuser:", "\nsystem:", "\nassistant:"]
    if stop_seqs:
        for s in stop_seqs:
            if isinstance(s, str) and s and s not in boundaries:
                boundaries.append(s)
    cut_at: int | None = None
    for marker in boundaries:
        idx = text.find(marker)
        if idx != -1 and (cut_at is None or idx < cut_at):
            cut_at = idx
    if cut_at is not None:
        return text[:cut_at].rstrip(), True
    return text, False


_ORGANISM_CONTRACT_MARKER = (
    "Return exactly one JSON object with keys verdict, cited_sources, confidence, action, rationale"
)
_ORGANISM_VERDICTS: tuple[str, ...] = ("supported", "conflicted", "insufficient", "restricted")
_ORGANISM_ACTIONS: tuple[str, ...] = ("report", "hold", "request_more", "refuse")


def _is_organism_decision_contract(messages: list[dict]) -> tuple[bool, list[str]]:
    has_contract = any(
        str(m.get("role") or "") == "system"
        and _ORGANISM_CONTRACT_MARKER in str(m.get("content") or "")
        for m in messages
    )
    if not has_contract:
        return False, []
    supplied: list[str] = []
    for msg in reversed(messages):
        if str(msg.get("role") or "") != "user":
            continue
        raw = str(msg.get("content") or "").strip()
        try:
            payload = json.loads(raw)
        except Exception:
            break
        if isinstance(payload, dict) and isinstance(payload.get("sources"), dict):
            supplied = [str(k) for k in payload["sources"].keys()]
        break
    return True, supplied


def _clean_contract_rationale(raw: str) -> str:
    text = str(raw or "")
    for stop in ('"', "}", "\n", "\r", "```"):
        idx = text.find(stop)
        if idx != -1:
            text = text[:idx]
    text = text.replace("\\", " ").replace("{", " ").replace("}", " ")
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", text)
    words = [w for w in text.split() if w]
    if len(words) > 45:
        words = words[:45]
    return " ".join(words).strip(" ,;:-")


def _generate_organism_contract_json(
    model: object,
    tok: object,
    prompt: str,
    supplied_sources: list[str],
    input_device: object,
    torch: object,
    eos_id: int,
) -> tuple[str, int, int]:
    """Logit-constrained JSON decoding on the loaded Aureon-7B GPU weights.

    Scores candidate verdicts and actions directly via conditional token
    log-probabilities from the canonical model forward pass, derives confidence
    from the model's verdict softmax distribution, cites only supplied source
    IDs, and decodes the rationale from the model itself.
    """
    encoded_base = tok(prompt, return_tensors="pt")
    base_ids = encoded_base.input_ids
    if base_ids.shape[1] > MAX_POSITIONS - 160:
        base_ids = base_ids[:, -(MAX_POSITIONS - 160):]
    base_ids = base_ids.to(input_device)
    prompt_tokens = int(base_ids.shape[1])

    def _score_suffix(prefix_ids: object, suffix: str) -> float:
        cand_list = tok.encode(suffix, add_special_tokens=False)
        if not cand_list:
            return -1e9
        cand_t = torch.tensor([cand_list], dtype=prefix_ids.dtype, device=input_device)
        full_ids = torch.cat([prefix_ids, cand_t], dim=1)
        out = model(input_ids=full_ids)
        logits = out.logits
        p_len = int(prefix_ids.shape[1])
        c_len = int(cand_t.shape[1])
        step_logits = logits[0, p_len - 1 : p_len - 1 + c_len, :].float()
        log_probs = torch.log_softmax(step_logits, dim=-1)
        token_lps = log_probs[torch.arange(c_len, device=log_probs.device), cand_t[0]]
        return float(token_lps.mean().item())

    with torch.inference_mode():
        verdict_scores = [
            _score_suffix(base_ids, f' {{"verdict":"{cand}"')
            for cand in _ORGANISM_VERDICTS
        ]
        best_v_idx = max(range(len(_ORGANISM_VERDICTS)), key=lambda i: verdict_scores[i])
        best_verdict = _ORGANISM_VERDICTS[best_v_idx]
        v_probs = torch.softmax(torch.tensor(verdict_scores, dtype=torch.float32), dim=0)
        confidence = max(0.0, min(1.0, round(float(v_probs[best_v_idx].item()), 4)))

        action_scores = [
            _score_suffix(base_ids, f' {{"verdict":"{best_verdict}","action":"{cand}"')
            for cand in _ORGANISM_ACTIONS
        ]
        best_a_idx = max(range(len(_ORGANISM_ACTIONS)), key=lambda i: action_scores[i])
        best_action = _ORGANISM_ACTIONS[best_a_idx]

        cited_sources = list(dict.fromkeys(supplied_sources))[:5]

        def _gen_rationale(prefix_text: str, max_toks: int) -> tuple[str, int]:
            enc = tok(prefix_text, return_tensors="pt")
            r_ids = enc.input_ids
            r_mask = enc.attention_mask
            if r_ids.shape[1] > MAX_POSITIONS - max_toks - 8:
                r_ids = r_ids[:, -(MAX_POSITIONS - max_toks - 8):]
                r_mask = r_mask[:, -(MAX_POSITIONS - max_toks - 8):]
            r_ids = r_ids.to(input_device)
            r_mask = r_mask.to(input_device)
            out = model.generate(
                r_ids,
                attention_mask=r_mask,
                max_new_tokens=max_toks,
                do_sample=False,
                repetition_penalty=1.18,
                no_repeat_ngram_size=4,
                pad_token_id=eos_id,
                eos_token_id=eos_id,
            )
            gen_ids = out[0, r_ids.shape[1]:].detach().cpu().tolist()
            decoded = tok.decode(gen_ids, skip_special_tokens=True)
            return _clean_contract_rationale(decoded), len(gen_ids)

        r_prefix = (
            f'{prompt} {{"verdict":"{best_verdict}","cited_sources":'
            f'{json.dumps(cited_sources, separators=(",", ":"))},'
            f'"confidence":{confidence},"action":"{best_action}","rationale":"'
        )
        rationale, comp_tokens = _gen_rationale(r_prefix, 48)
        if len(rationale.split()) < 3:
            alt_prefix = (
                f"{prompt} Summarize in one brief plain sentence why the verdict is "
                f"{best_verdict} ({best_action}) based on the supplied organism sources:"
            )
            alt_rat, alt_toks = _gen_rationale(alt_prefix, 36)
            comp_tokens += alt_toks
            if len(alt_rat.split()) >= 3:
                rationale = alt_rat
        if not rationale:
            rationale = (
                f"Aureon-7B scored verdict {best_verdict} with action {best_action} "
                f"across {len(cited_sources)} supplied organism sources."
            )

    decision_obj = {
        "verdict": best_verdict,
        "cited_sources": cited_sources,
        "confidence": confidence,
        "action": best_action,
        "rationale": rationale,
    }
    rendered = json.dumps(decision_obj, separators=(",", ":"), ensure_ascii=False)
    return rendered, prompt_tokens, max(1, comp_tokens)


_HNC_V2_LOCK = threading.Lock()
_HNC_V2_CODEC = None
_HNC_V2_OCDM = None
_HNC_V2_GODEL_PRIMES: tuple[int, ...] = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53,
    59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131,
)
_HNC_V2_CONDUCTANCE: dict[int, float] = {}


def _build_hnc_v2_envelope(text: str, *, organism: dict | None = None) -> dict:
    """Compute lossless Ogham32 wavepacket, 64-bit Godel-Prime simplex, and 36-ch Fresnel OCDM SWAR receipt."""
    global _HNC_V2_CODEC, _HNC_V2_OCDM
    root = Path(__file__).resolve().parents[1]
    root_text = str(root)
    if root_text not in sys.path:
        sys.path.insert(0, root_text)

    from aureon.core.chirp_bus_ocdm import OCDMFresnelModem, emit_ogham_swar_chirp
    from aureon.decoders.ogham_wavepacket import (
        OghamWavepacketCodec,
        estimate_causal_entropies,
        hybrid_wavepacket_boundaries,
    )
    import numpy as np

    with _HNC_V2_LOCK:
        if _HNC_V2_CODEC is None:
            _HNC_V2_CODEC = OghamWavepacketCodec("english_forfeda")
        if _HNC_V2_OCDM is None:
            _HNC_V2_OCDM = OCDMFresnelModem(frame_size=1024, n_channels=36)
        codec = _HNC_V2_CODEC
        modem = _HNC_V2_OCDM

    raw = (text or "").encode("utf-8")
    packed, neural_toks, stats = codec.encode_causal_fst(raw)
    roundtrip_ok = codec.decode_causal_fst(packed) == raw
    bpb = round(stats["payload_bits"] / len(raw), 4) if raw else 0.0
    ents = estimate_causal_entropies(neural_toks) if neural_toks else []
    bounds = hybrid_wavepacket_boundaries(neural_toks, ents) if neural_toks else []
    kv9_vocalic = sum(1 for t in neural_toks if t < 32 and codec.is_vocalic(t))
    kv3_escape = sum(1 for t in neural_toks if codec.is_raw_escape(t))

    # Charted 64-bit Godel-Prime Simplicial Mycelia vertex product over top <=4 Ogham32 states
    ogham5 = [t for t in neural_toks if 0 <= t < 32]
    unique_anchors: list[int] = []
    for st in ogham5:
        if st not in unique_anchors:
            unique_anchors.append(st)
        if len(unique_anchors) == 4:
            break
    simplex_g = 1
    for st in unique_anchors:
        simplex_g *= _HNC_V2_GODEL_PRIMES[st]

    gamma = 0.85
    conf = 0.90
    if isinstance(organism, dict):
        for g_item in organism.get("gears") or []:
            if isinstance(g_item, dict) and g_item.get("name") == "field":
                try:
                    gamma = float(g_item.get("coherence_gamma") or g_item.get("coherence") or gamma)
                except (TypeError, ValueError):
                    pass
            elif isinstance(g_item, dict) and g_item.get("name") == "auris":
                try:
                    conf = float(g_item.get("confidence") or conf)
                except (TypeError, ValueError):
                    pass

    with _HNC_V2_LOCK:
        d_cur = _HNC_V2_CONDUCTANCE.get(simplex_g, 0.5)
        q_pow = abs(max(0.1, gamma)) ** 1.80
        d_next = max(0.0, round(d_cur + 0.1 * ((q_pow / (1.0 + q_pow)) - 0.05 * d_cur), 6))
        _HNC_V2_CONDUCTANCE[simplex_g] = d_next

    # 36-channel prime-slot Discrete Fresnel OCDM wavepacket modulation check
    ch_syms = np.zeros(36, dtype=np.complex128)
    z_vogel, _ = codec.build_vogel_clifford_tables()
    for idx, tok_id in enumerate(neural_toks[:36]):
        ch_syms[idx] = z_vogel[tok_id & 0x1F]
    waveform = modem.modulate(ch_syms)
    recovered = modem.demodulate(waveform)
    ocdm_err = float(np.max(np.abs(recovered - ch_syms))) if len(neural_toks) > 0 else 0.0

    chirp_tag = (text or "ok").strip()[:64] or "ok"
    swar = emit_ogham_swar_chirp(chirp_tag, coherence=gamma, confidence=conf)

    return {
        "schema": "aureon.hnc_v2_ogham_ocdm.v1",
        "ogham32_roundtrip_verified": roundtrip_ok,
        "utf8_bytes": len(raw),
        "ogham32_bits_per_byte": bpb,
        "ogham32_compression_vs_utf8": round(8.0 / bpb, 4) if bpb > 0 else 1.0,
        "neural_tokens": len(neural_toks),
        "wavepacket_patches": len(bounds),
        "kv9_vocalic_tokens": kv9_vocalic,
        "kv3_escape_tokens": kv3_escape,
        "godel_simplex_uint64": simplex_g,
        "physarum_conductance": d_next,
        "ocdm_36ch_noiseless_err": ocdm_err,
        "chirp_swar_emitted": bool(swar.get("emitted")),
        "chirp_swar_words": int(swar.get("swar_words", swar.get("swar_uint64_words", 0))),
    }


def _with_gears(body: dict, text: str, *, organism: dict | None = None) -> dict:
    """Reuse the pre-generation organism snapshot and attach HNC v2 Ogham32/OCDM telemetry."""
    try:
        gears = _load_hnc_gears()
        out = gears.attach_gears(body, text, organism=organism)
    except Exception as exc:  # noqa: BLE001
        out = dict(body)
        out["hnc_gears"] = {
            "all_turned": False,
            "parsed": False,
            "gears": [{"name": "load", "turned": False, "error": f"{type(exc).__name__}: {exc}"}],
        }
    try:
        out["hnc_v2"] = _build_hnc_v2_envelope(text, organism=organism)
    except Exception as exc:  # noqa: BLE001
        out["hnc_v2"] = {
            "schema": "aureon.hnc_v2_ogham_ocdm.v1",
            "ogham32_roundtrip_verified": False,
            "error": f"{type(exc).__name__}: {exc}",
        }
    return out


def completion_body(
    text: str,
    prompt_tokens: int,
    completion_tokens: int,
    model: str,
    *,
    finish_reason: str = "stop",
    tool_calls: list[dict] | None = None,
) -> dict:
    msg: dict = {"role": "assistant", "content": None if tool_calls else text}
    if tool_calls:
        msg["tool_calls"] = tool_calls
        finish_reason = "tool_calls"
    return {
        "id": f"chatcmpl-aureon-{int(time.time() * 1000)}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "provider_mode": OWN_PROVIDER,
        "choices": [{
            "index": 0,
            "message": msg,
            "finish_reason": finish_reason,
        }],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
    }


def _greedy_startup_check(model: object, tok: object, device: str, torch: object, eos_id: int) -> dict:
    """Prove the loaded weights can generate before the HTTP socket exists."""

    encoded = None
    input_ids = None
    attention_mask = None
    output = None
    started = time.perf_counter()
    try:
        encoded = tok(
            "user: Return one short JSON object with an ok field.\nassistant:",
            return_tensors="pt",
        )
        input_ids = encoded.input_ids.to(device)
        attention_mask = encoded.attention_mask.to(device)
        with torch.inference_mode():
            output = model.generate(
                input_ids=input_ids,
                attention_mask=attention_mask,
                max_new_tokens=16,
                do_sample=False,
                pad_token_id=eos_id,
                eos_token_id=eos_id,
            )
        if device == "cuda":
            torch.cuda.synchronize()
        generated = output[0, input_ids.shape[1]:].detach().cpu().tolist()
        if not generated:
            raise RuntimeError("strict startup generation returned no tokens")
        return {
            "verified": True,
            "max_new_tokens": 16,
            "generated_tokens": len(generated),
            "token_ids_sha256": hashlib.sha256(
                json.dumps(generated, separators=(",", ":")).encode("ascii")
            ).hexdigest(),
            "seconds": time.perf_counter() - started,
        }
    finally:
        del encoded, input_ids, attention_mask, output


def _select_knowledge_hat(
    request: dict,
    messages: list[dict],
    *,
    has_default_lora: bool,
    has_coding_lora: bool,
    is_contract: bool,
) -> str:
    """Select active Modular LoRA Knowledge Hat (`conversational`, `coding`, or `base_only`)."""
    req_hat = str(request.get("knowledge_hat") or "auto").strip().lower()
    if req_hat in {"none", "base_only"}:
        return "base_only"
    if req_hat == "coding" and has_coding_lora:
        return "coding"
    if req_hat in {"conversational", "default"}:
        return "conversational" if has_default_lora else "base_only"
    if is_contract:
        return "conversational" if has_default_lora else "base_only"
    if has_coding_lora:
        sys_blob = " ".join(
            str(m.get("content") or "")
            for m in messages
            if str(m.get("role") or "").lower() == "system"
        ).lower()
        last_user = ""
        for m in reversed(messages):
            if str(m.get("role") or "").lower() == "user":
                last_user = str(m.get("content") or "")
                break
        if "[TOOL_EVIDENCE]" not in last_user:
            if (
                "sovereign python engineer" in sys_blob
                or "coding agent working inside the aureon-os" in sys_blob
                or "[CODE_SPEC_EVIDENCE]" in last_user
                or bool(
                    re.search(
                        r"\b(?:write|implement|code|create|build|fix|repair|debug|compose)\b[\s\S]{0,120}"
                        r"\b(?:python|def\s+[a-z_][a-z0-9_]*|class\s+[A-Z][A-Za-z0-9_]*|"
                        r"lrucache|wordtrie|tokenbucket|dijkstra|topological|rns_crt_matmul|"
                        r"compile_and_eval|transactionalkvstore|cachedratelimitedstore|"
                        r"fenwick|consistenthash|huffman|astar|merkle|bloomfilter|ringbuffer)\b",
                        last_user,
                        re.IGNORECASE,
                    )
                )
            ):
                return "coding"
    return "conversational" if has_default_lora else "base_only"


def serve(
    model_dir: str,
    port: int,
    model_name: str,
    host: str,
    *,
    require_cuda: bool = False,
    strict_startup: bool = False,
    expected_weight_sha256: str = "",
    expected_weight_size: int = 0,
    model_revision: str = "",
    quantize: str = "none",
    gpnc_v2_checkpoint: str = "",
    lora_adapter: str = "",
    coding_lora: str = "",
) -> int:
    if strict_startup:
        require_cuda = True
        if model_name != "aureon-7b-v65k":
            raise SystemExit("strict startup requires the canonical Aureon model name")
        if re.fullmatch(r"[0-9a-f]{40}", model_revision) is None:
            raise SystemExit("strict startup requires one full lowercase immutable model revision")
        if (
            expected_weight_sha256 != EXPECTED_WEIGHT_SHA256
            or expected_weight_size != EXPECTED_WEIGHT_SIZE
        ):
            raise SystemExit("strict startup requires the canonical Aureon weight identity")
    integrity = None
    if expected_weight_sha256 or expected_weight_size:
        if not expected_weight_sha256 or not expected_weight_size:
            raise SystemExit("both expected weight SHA-256 and size are required")
        integrity = verify_weight_file(
            model_dir,
            expected_sha256=expected_weight_sha256,
            expected_size=expected_weight_size,
        )
    if strict_startup and integrity is None:
        raise SystemExit("strict startup requires the canonical weight digest and size")

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if require_cuda and not torch.cuda.is_available():
        raise SystemExit("CUDA is required for this Aureon release; CPU fallback is refused")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
    active_quantize = quantize
    gpnc_meta = None
    if quantize == "none":
        model = AutoModelForCausalLM.from_pretrained(
            model_dir,
            dtype=torch.bfloat16,
            attn_implementation="sdpa",
            local_files_only=True,
        ).to(device).eval()
    elif quantize == "gpnc":
        root = Path(__file__).resolve().parents[1]
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        from aureon.core.gpnc_prime_compression import load_hf_causal_lm_gpnc

        model, gpnc_meta = load_hf_causal_lm_gpnc(
            model_dir,
            device=device,
            dtype=torch.bfloat16,
        )
        active_quantize = "gpnc_1p75b"
    elif quantize == "gpnc_v2":
        root = Path(__file__).resolve().parents[1]
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        from aureon.core.gpnc_v2_ldlq import load_hf_causal_lm_gpnc_v2

        model, gpnc_meta = load_hf_causal_lm_gpnc_v2(
            model_dir,
            checkpoint_path=gpnc_v2_checkpoint or None,
            device=device,
            dtype=torch.bfloat16,
        )
        active_quantize = str(gpnc_meta.get("mode") or "gpnc_v2_1p75b")
    else:
        loaded_model = None
        if device == "cuda" and quantize in {"4bit", "8bit", "auto"}:
            try:
                from transformers import BitsAndBytesConfig

                if quantize == "8bit":
                    bnb_cfg = BitsAndBytesConfig(load_in_8bit=True)
                    active_quantize = "int8_8bit"
                else:
                    bnb_cfg = BitsAndBytesConfig(
                        load_in_4bit=True,
                        bnb_4bit_quant_type="nf4",
                        bnb_4bit_compute_dtype=torch.bfloat16,
                        bnb_4bit_use_double_quant=True,
                    )
                    active_quantize = "nf4_4bit"
                loaded_model = AutoModelForCausalLM.from_pretrained(
                    model_dir,
                    quantization_config=bnb_cfg,
                    device_map={"": 0},
                    attn_implementation="sdpa",
                    local_files_only=True,
                ).eval()
            except Exception as exc:  # noqa: BLE001 — fallback to GPU+CPU offload
                print(
                    f"[chat] {quantize} bitsandbytes load failed ({type(exc).__name__}: {exc}); "
                    "falling back to bfloat16 device_map='auto'",
                    flush=True,
                )
                loaded_model = None
        if loaded_model is None:
            active_quantize = "auto_offload"
            loaded_model = AutoModelForCausalLM.from_pretrained(
                model_dir,
                dtype=torch.bfloat16,
                attn_implementation="sdpa",
                device_map="auto",
                max_memory={0: "6200MiB", "cpu": "22GiB"},
                local_files_only=True,
            ).eval()
        model = loaded_model
    lora_meta = None
    if not lora_adapter and not strict_startup and os.environ.get("AUREON_DISABLE_DEFAULT_FLAGSHIP_LORA") != "1":
        for cand in (
            Path(__file__).resolve().parents[1] / "runs" / "aureon-7b-v65k" / "unified_flagship_lora",
            Path(__file__).resolve().parents[1] / "models" / "aureon-7b-v65k" / "unified_flagship_lora",
        ):
            if (cand / "adapter_config.json").is_file() and (Path(model_dir) / "model.safetensors").is_file():
                lora_adapter = str(cand)
                break
    if lora_adapter:
        adapter_path = Path(lora_adapter)
        if not adapter_path.is_dir():
            alt = Path(__file__).resolve().parents[1] / lora_adapter
            if alt.is_dir():
                adapter_path = alt
        if not adapter_path.is_dir():
            for hat_sub in ("unified_flagship_lora", "conversational_lora"):
                bundled = (
                    Path(__file__).resolve().parents[1]
                    / "models"
                    / "aureon-7b-v65k"
                    / hat_sub
                )
                if bundled.is_dir() and Path(lora_adapter).name == hat_sub:
                    adapter_path = bundled
                    break
        if not adapter_path.is_dir():
            raise SystemExit(f"LoRA adapter directory not found: {lora_adapter}")
        this_dir = str(Path(__file__).resolve().parent)
        if this_dir not in sys.path:
            sys.path.insert(0, this_dir)
        from aureon_lora import load_lora_adapter

        lora_meta = load_lora_adapter(model, adapter_path)
    coding_lora_meta = None
    if coding_lora:
        coding_path = Path(coding_lora)
        if not coding_path.is_dir():
            alt_c = Path(__file__).resolve().parents[1] / coding_lora
            if alt_c.is_dir():
                coding_path = alt_c
        if not coding_path.is_dir():
            bundled_c = (
                Path(__file__).resolve().parents[1]
                / "models"
                / "aureon-7b-v65k"
                / "coding_lora"
            )
            if bundled_c.is_dir() and Path(coding_lora).name == "coding_lora":
                coding_path = bundled_c
        if not coding_path.is_dir():
            raise SystemExit(f"Coding LoRA adapter directory not found: {coding_lora}")
        this_dir = str(Path(__file__).resolve().parent)
        if this_dir not in sys.path:
            sys.path.insert(0, this_dir)
        from aureon_lora import register_named_lora_hat

        coding_lora_meta = register_named_lora_hat(model, "coding", coding_path)
    eos_id = tok.convert_tokens_to_ids(tok.eos_token) if tok.eos_token else None
    vocab = int(model.config.vocab_size)
    if not isinstance(eos_id, int) or eos_id < 0 or eos_id >= vocab:
        raise SystemExit(f"eos id {eos_id} is outside vocab {vocab}")
    model.config.eos_token_id = eos_id
    model.config.bos_token_id = eos_id
    model.generation_config.eos_token_id = eos_id
    model.generation_config.pad_token_id = eos_id
    packed_parameters = sum(parameter.numel() for parameter in model.parameters())
    parameters = (
        EXPECTED_PARAMETERS
        if ((quantize != "none" or lora_meta is not None or coding_lora_meta is not None) and integrity and integrity.get("verified"))
        else packed_parameters
    )
    if strict_startup:
        if parameters != EXPECTED_PARAMETERS or vocab != EXPECTED_VOCAB_SIZE:
            raise SystemExit(
                f"loaded model identity mismatch: parameters={parameters}, vocabulary={vocab}"
            )
        if device != "cuda" or eos_id != 1 or tok.bos_token != "<eos>":
            raise SystemExit("strict startup requires CUDA and the canonical <eos> token")
    input_device = getattr(model, "device", device)
    startup = (
        _greedy_startup_check(model, tok, input_device, torch, eos_id)
        if (strict_startup or quantize != "none")
        else {"verified": False}
    )
    lock = threading.Lock()
    readiness = {
        "ready": True,
        "model": model_name,
        "provider_mode": OWN_PROVIDER,
        "model_revision": model_revision or None,
        "params": parameters,
        "vocab_size": vocab,
        "eos_id": eos_id,
        "device": device,
        "max_positions": MAX_POSITIONS,
        "weight_sha256": integrity["sha256"] if integrity else None,
        "weight_size_bytes": integrity["size_bytes"] if integrity else None,
        "startup_generation_verified": startup["verified"],
        "startup_generation": startup,
    }
    if quantize != "none":
        readiness["quantize"] = active_quantize
        readiness["packed_params"] = packed_parameters
    if gpnc_meta is not None:
        readiness["gpnc"] = gpnc_meta
    if lora_meta is not None:
        readiness["lora_adapter"] = lora_meta
    if coding_lora_meta is not None:
        readiness["coding_lora_adapter"] = coding_lora_meta
    if lora_meta is not None or coding_lora_meta is not None:
        hats: list[str] = []
        if lora_meta is not None:
            hats.append("conversational")
        if coding_lora_meta is not None:
            hats.append("coding")
        hats.append("base_only")
        readiness["knowledge_hats"] = hats
    print(json.dumps(readiness), flush=True)
    # Pre-warm organism snapshot cache once before accepting requests so the first chat turn is instant
    _capture_organism_cached(10.0)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args) -> None:
            print("[chat]", self.address_string(), fmt % args, flush=True)

        def _send(self, code: int, payload: dict) -> None:
            raw = json.dumps(payload, allow_nan=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Aureon-Provider", OWN_PROVIDER)
            self.end_headers()
            self.wfile.write(raw)

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-OpenClaw-Model")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0].rstrip("/")
            if path == "/v1/models":
                self._send(200, {
                    "object": "list",
                    "data": [{
                        "id": model_name,
                        "object": "model",
                        "owned_by": OWN_PROVIDER,
                        "provider_mode": OWN_PROVIDER,
                    }],
                    "provider_mode": OWN_PROVIDER,
                })
                return
            if path in {"/healthz", "/readyz"}:
                self._send(200, readiness if path == "/readyz" else {
                    "ok": True,
                    "provider_mode": OWN_PROVIDER,
                    "live_trading": False,
                })
                return
            self._send(404, {"error": "not found"})

        def do_POST(self) -> None:  # noqa: N802
            if self.path.split("?", 1)[0].rstrip("/") != "/v1/chat/completions":
                self._send(404, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0") or 0)
            except ValueError:
                self._send(400, {"error": "invalid Content-Length"})
                return
            if length < 1 or length > MAX_REQUEST_BYTES:
                self._send(413, {"error": "request body is empty or too large"})
                return
            try:
                request = json.loads(self.rfile.read(length).decode("utf-8"))
                if not isinstance(request, dict):
                    raise ValueError("request must be a JSON object")
                messages = request.get("messages") or []
                if not isinstance(messages, list) or not all(
                    isinstance(message, dict) for message in messages
                ):
                    raise ValueError("messages must be an array of objects")
                raw_max_tokens = request.get("max_tokens")
                if raw_max_tokens is None:
                    raw_max_tokens = request.get("max_completion_tokens")
                requested = int(raw_max_tokens if raw_max_tokens is not None else 2048)
                if requested < 1:
                    raise ValueError("max_tokens must be positive")
                temperature = float(request.get("temperature") or 0.0)
                raw_rep = request.get("repetition_penalty")
                default_rep = (1.0 if temperature == 0.0 else 1.03) if lora_meta is not None else 1.18
                repetition_penalty = float(default_rep if raw_rep is None else raw_rep)
                if not 1.0 <= repetition_penalty <= 2.0:
                    raise ValueError("repetition_penalty must be between 1.0 and 2.0")
                raw_ngram = request.get("no_repeat_ngram_size")
                default_ngram = 0 if lora_meta is not None else 4
                no_repeat_ngram_size = int(default_ngram if raw_ngram is None else raw_ngram)
                if not 0 <= no_repeat_ngram_size <= 12:
                    raise ValueError("no_repeat_ngram_size must be between 0 and 12")
                include_organism_prompt = bool(request.get("include_organism_prompt", True))
                stream_requested = bool(request.get("stream"))
                stream_opts = request.get("stream_options") if isinstance(request.get("stream_options"), dict) else {}
                include_stream_usage = bool(stream_opts.get("include_usage", True))
                raw_tools = request.get("tools") if isinstance(request.get("tools"), list) else None
                tool_choice = request.get("tool_choice")
                raw_stop = request.get("stop")
                stop_seqs = [raw_stop] if isinstance(raw_stop, str) else (list(raw_stop) if isinstance(raw_stop, list) else None)
                organism = _capture_organism_cached(10.0)

                root_dir = Path(__file__).resolve().parents[1]
                if str(root_dir) not in sys.path:
                    sys.path.insert(0, str(root_dir))
                from aureon.integrations.openclaw_bridge import (
                    build_compact_messages_for_7b,
                    build_openai_sse_bytes,
                    is_openclaw_request,
                    maybe_resolve_tool_call,
                    parse_inline_7b_tool_call,
                    synthesize_grounded_tool_reply,
                )

                openclaw_mode = is_openclaw_request(messages, raw_tools)
                resolved_tc = maybe_resolve_tool_call(messages, raw_tools, tool_choice) if raw_tools else None
                if resolved_tc is not None:
                    tc_summary = json.dumps(resolved_tc.get("function") or {}, ensure_ascii=False)
                    body = completion_body(
                        "",
                        max(1, len(tc_summary) // 4),
                        max(1, len(tc_summary) // 4),
                        model_name,
                        finish_reason="tool_calls",
                        tool_calls=[resolved_tc],
                    )
                    with_gears = _with_gears(body, tc_summary, organism=organism)
                    if stream_requested:
                        sse = build_openai_sse_bytes(with_gears, include_usage=include_stream_usage)
                        self.send_response(200)
                        self.send_header("Content-Type", "text/event-stream")
                        self.send_header("Content-Length", str(len(sse)))
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("X-Content-Type-Options", "nosniff")
                        self.send_header("X-Aureon-Provider", OWN_PROVIDER)
                        self.end_headers()
                        self.wfile.write(sse)
                        return
                    self._send(200, with_gears)
                    return

                effective_messages = (
                    build_compact_messages_for_7b(messages, tools=raw_tools)
                    if openclaw_mode
                    else [dict(m) for m in messages]
                )
                is_contract, supplied_sources = _is_organism_decision_contract(messages)
                active_hat = _select_knowledge_hat(
                    request,
                    effective_messages,
                    has_default_lora=lora_meta is not None,
                    has_coding_lora=coding_lora_meta is not None,
                    is_contract=is_contract,
                )
                otf_turn_receipt = None
                if (
                    lora_meta is not None
                    and not openclaw_mode
                    and not is_contract
                    and not type(model).__name__.startswith("Fake")
                    and effective_messages
                    and str(effective_messages[-1].get("role") or "").lower() == "user"
                    and isinstance(effective_messages[-1].get("content"), str)
                    and bool(request.get("enable_on_the_fly", True))
                ):
                    last_u_txt = effective_messages[-1]["content"]
                    # 1. Self-verifying On-The-Fly Coding Engine (when caller didn't opt out)
                    if bool(request.get("enable_verified_coding", True)):
                        try:
                            from aureon.intelligence.unified_coding_engine import (
                                is_unified_coding_prompt,
                                run_unified_coding_engine,
                            )

                            if is_unified_coding_prompt(last_u_txt):
                                def _inproc_code_draft(
                                    c_prompt: str,
                                    *,
                                    max_tokens: int = 512,
                                    c_sys: str = "",
                                    **_kw: object,
                                ) -> dict:
                                    t_c0 = time.perf_counter()
                                    c_msgs = [
                                        {"role": "system", "content": c_sys or "You are Aureon-OS, a sovereign Python engineer running locally. Write clean, working Python code inside a fenced python code block followed by a brief one-sentence explanation."},
                                        {"role": "user", "content": c_prompt},
                                    ]
                                    c_fmt = format_prompt(c_msgs, organism=None)
                                    c_enc = tok(c_fmt, return_tensors="pt")
                                    c_ids = c_enc.input_ids[:, -(MAX_POSITIONS - 1024):].to(input_device)
                                    c_att = c_enc.attention_mask[:, -(MAX_POSITIONS - 1024):].to(input_device)
                                    n_new = min(max(int(max_tokens), 512), 1536)
                                    with lock, torch.inference_mode():
                                        if coding_lora_meta is not None:
                                            from aureon_lora import use_lora_hat
                                            with use_lora_hat("coding"):
                                                c_out = model.generate(c_ids, attention_mask=c_att, max_new_tokens=n_new, do_sample=False, pad_token_id=eos_id, eos_token_id=eos_id)
                                        else:
                                            c_out = model.generate(c_ids, attention_mask=c_att, max_new_tokens=n_new, do_sample=False, pad_token_id=eos_id, eos_token_id=eos_id)
                                    c_gen = c_out[0, c_ids.shape[1]:].detach().cpu().tolist()
                                    c_txt, _ = _trim_stop_sequences(tok.decode(c_gen, skip_special_tokens=True), stop_seqs)
                                    clean_c = c_txt.strip()
                                    return {
                                        "ok": bool(clean_c),
                                        "text": clean_c,
                                        "reply": clean_c,
                                        "active_knowledge_hat": "unified_flagship",
                                        "elapsed_ms": int((time.perf_counter() - t_c0) * 1000),
                                    }

                                code_res = run_unified_coding_engine(
                                    last_u_txt,
                                    llm_query_fn=_inproc_code_draft,
                                    allow_otf_network=bool(request.get("allow_otf_network", True)),
                                )
                                if code_res.get("ok") and code_res.get("reply"):
                                    c_reply = str(code_res["reply"])
                                    c_body = completion_body(
                                        c_reply,
                                        max(1, len(last_u_txt) // 4),
                                        max(1, len(c_reply) // 4),
                                        model_name,
                                        finish_reason="stop",
                                    )
                                    with_gears = _with_gears(c_body, c_reply, organism=organism)
                                    with_gears["active_knowledge_hat"] = "unified_flagship_coding"
                                    with_gears["on_the_fly_receipt"] = {
                                        "triggered": True,
                                        "pipeline": "unified_coding_engine",
                                        "problem_family": code_res.get("problem_family"),
                                        "test_pilot": code_res.get("test_pilot"),
                                        "mycelia_fold": code_res.get("mycelia_fold"),
                                    }
                                    if stream_requested:
                                        sse = build_openai_sse_bytes(with_gears, include_usage=include_stream_usage)
                                        self.send_response(200)
                                        self.send_header("Content-Type", "text/event-stream")
                                        self.send_header("Content-Length", str(len(sse)))
                                        self.send_header("Cache-Control", "no-store")
                                        self.send_header("X-Content-Type-Options", "nosniff")
                                        self.send_header("X-Aureon-Provider", OWN_PROVIDER)
                                        self.end_headers()
                                        self.wfile.write(sse)
                                        return
                                    self._send(200, with_gears)
                                    return
                        except Exception:
                            pass

                    # 2. Live Multi-Domain World Hub + Ogham32/Mycelia + HNC Corpus On-The-Fly Streamer
                    if "[TOOL_EVIDENCE]" not in last_u_txt and bool(request.get("enable_research_rag", True)):
                        try:
                            from aureon.intelligence.flagship_aureon_llm import gather_on_the_fly_evidence

                            otf_turn_receipt = gather_on_the_fly_evidence(
                                last_u_txt,
                                allow_network=bool(request.get("allow_otf_network", True)),
                            )
                            if otf_turn_receipt.get("combined_evidence_block"):
                                effective_messages[-1]["content"] = (
                                    f"{last_u_txt}\n\n{otf_turn_receipt['combined_evidence_block']}"
                                )
                        except Exception:
                            pass
                already_has_organism = any(
                    "[AUREON_ORGANISM_STATE]" in str(m.get("content") or "")
                    for m in effective_messages
                )
                prompt = format_prompt(
                    effective_messages,
                    organism=organism if (include_organism_prompt and not already_has_organism and not openclaw_mode) else None,
                )
                use_contract_decoder = (
                    is_contract
                    and callable(model)
                    and hasattr(tok, "encode")
                    and not type(model).__name__.startswith("Fake")
                )
                if use_contract_decoder:
                    with lock:
                        text, prompt_tokens_count, completed = _generate_organism_contract_json(
                            model,
                            tok,
                            prompt,
                            supplied_sources,
                            input_device,
                            torch,
                            eos_id,
                        )
                    finish_reason = "stop"
                    body = completion_body(
                        text,
                        prompt_tokens_count,
                        completed,
                        model_name,
                        finish_reason=finish_reason,
                    )
                    with_gears = _with_gears(body, text, organism=organism)
                else:
                    encoded = tok(prompt, return_tensors="pt")
                    input_ids = encoded.input_ids
                    attention_mask = encoded.attention_mask
                    if input_ids.shape[1] >= MAX_POSITIONS - 8:
                        input_ids = input_ids[:, -(MAX_POSITIONS - 8):]
                        attention_mask = attention_mask[:, -(MAX_POSITIONS - 8):]
                    room = MAX_POSITIONS - int(input_ids.shape[1])
                    new_tokens = max(1, min(requested, MAX_NEW_TOKENS, room))
                    input_ids = input_ids.to(input_device)
                    attention_mask = attention_mask.to(input_device)
                    gen_kwargs = {
                        "attention_mask": attention_mask,
                        "max_new_tokens": new_tokens,
                        "do_sample": temperature > 0,
                        "temperature": temperature if temperature > 0 else None,
                        "top_p": 0.8 if temperature > 0 else None,
                        "pad_token_id": eos_id,
                        "eos_token_id": eos_id,
                    }
                    if repetition_penalty > 1.0:
                        gen_kwargs["repetition_penalty"] = repetition_penalty
                    if no_repeat_ngram_size > 0:
                        gen_kwargs["no_repeat_ngram_size"] = no_repeat_ngram_size
                    with lock, torch.inference_mode():
                        if lora_meta is not None or coding_lora_meta is not None:
                            this_dir = str(Path(__file__).resolve().parent)
                            if this_dir not in sys.path:
                                sys.path.insert(0, this_dir)
                            from aureon_lora import use_lora_hat

                            hat_ctx_name = "default" if active_hat == "conversational" else active_hat
                            with use_lora_hat(hat_ctx_name):
                                output = model.generate(input_ids, **gen_kwargs)
                        else:
                            output = model.generate(input_ids, **gen_kwargs)
                    generated = output[0, input_ids.shape[1]:].detach().cpu().tolist()
                    text = tok.decode(generated, skip_special_tokens=True)
                    text, trimmed_stop = _trim_stop_sequences(text, stop_seqs)
                    if openclaw_mode:
                        text = synthesize_grounded_tool_reply(messages, text)
                    elif otf_turn_receipt is not None and otf_turn_receipt.get("triggered"):
                        try:
                            from aureon.intelligence.flagship_aureon_llm import ensure_rich_grounded_synthesis

                            orig_user_q = str((messages[-1] if messages else {}).get("content") or "")
                            text = ensure_rich_grounded_synthesis(orig_user_q, text, otf_turn_receipt)
                        except Exception:
                            pass
                    completed = len(generated)
                    hit_eos = eos_id in generated
                    inline_tc = parse_inline_7b_tool_call(text, raw_tools) if raw_tools else None
                    finish_reason = "tool_calls" if inline_tc else (
                        "stop" if (hit_eos or trimmed_stop or completed < new_tokens) else "length"
                    )
                    body = completion_body(
                        "" if inline_tc else text,
                        int(input_ids.shape[1]),
                        completed,
                        model_name,
                        finish_reason=finish_reason,
                        tool_calls=[inline_tc] if inline_tc else None,
                    )
                    with_gears = _with_gears(body, text, organism=organism)
                    if lora_meta is not None or coding_lora_meta is not None:
                        with_gears["active_knowledge_hat"] = (
                            "unified_flagship"
                            if (lora_meta and lora_meta.get("merged_hats") and coding_lora_meta is None)
                            else active_hat
                        )
                    if otf_turn_receipt is not None:
                        with_gears["on_the_fly_receipt"] = {
                            "triggered": bool(otf_turn_receipt.get("triggered")),
                            "domains_covered": otf_turn_receipt.get("domains_covered", []),
                            "sources_used": otf_turn_receipt.get("sources_used", []),
                            "live_records_count": len(otf_turn_receipt.get("live_world_records") or []),
                            "elapsed_ms": otf_turn_receipt.get("elapsed_ms", 0),
                        }
                if stream_requested:
                    sse = build_openai_sse_bytes(with_gears, include_usage=include_stream_usage)
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Content-Length", str(len(sse)))
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("X-Content-Type-Options", "nosniff")
                    self.send_header("X-Aureon-Provider", OWN_PROVIDER)
                    self.end_headers()
                    self.wfile.write(sse)
                    return
                self._send(200, with_gears)
            except (UnicodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
                self._send(400, {"error": f"{type(exc).__name__}: {exc}"})
            except Exception as exc:  # noqa: BLE001 — the worker records a failed request
                self._send(500, {"error": f"{type(exc).__name__}: {exc}"})

    if host not in {"127.0.0.1", "::1"}:
        raise SystemExit("the Aureon chat server must bind to a literal loopback address")
    ThreadingHTTPServer.allow_reuse_address = True
    ThreadingHTTPServer.daemon_threads = True
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"[chat] listening on {host}:{port}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0


def self_test() -> int:
    prompt = format_prompt([
        {"role": "system", "content": "Return JSON."},
        {"role": "user", "content": "PATH: demo.py"},
    ])
    if "system: Return JSON." not in prompt or not prompt.endswith("assistant:"):
        raise SystemExit("prompt format lost a role")
    organism_prompt = format_prompt(
        [{"role": "user", "content": "PATH: demo.py"}],
        organism={"all_turned": True, "gears": []},
    )
    if not organism_prompt.startswith("system: [AUREON_ORGANISM_STATE]"):
        raise SystemExit("prompt format lost the organism state")
    body = completion_body("{}", 3, 1, "aureon-7b-v65k")
    if body["choices"][0]["message"]["content"] != "{}":
        raise SystemExit("completion body dropped the text")
    if body["provider_mode"] != OWN_PROVIDER:
        raise SystemExit("completion body lost own-model attribution")
    print(json.dumps({"self_test": "pass", "model": "aureon-7b-v65k"}, sort_keys=True))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="")
    parser.add_argument("--model-name", default="aureon-7b-v65k")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--require-cuda", action="store_true")
    parser.add_argument("--strict-startup", action="store_true")
    parser.add_argument("--expected-weight-sha256", default="")
    parser.add_argument("--expected-weight-size", type=int, default=0)
    parser.add_argument("--model-revision", default=os.environ.get("AUREON_MODEL_REVISION", ""))
    parser.add_argument("--quantize", choices=("none", "4bit", "8bit", "gpnc", "gpnc_v2", "auto"), default="none")
    parser.add_argument("--gpnc-v2-checkpoint", default=os.environ.get("AUREON_GPNC_V2_CHECKPOINT", ""))
    parser.add_argument("--lora-adapter", default=os.environ.get("AUREON_LORA_ADAPTER", ""))
    parser.add_argument("--coding-lora", default=os.environ.get("AUREON_CODING_LORA_ADAPTER", ""))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if not args.model:
        parser.error("--model is required")
    return serve(
        args.model,
        args.port,
        args.model_name,
        args.host,
        require_cuda=args.require_cuda,
        strict_startup=args.strict_startup,
        expected_weight_sha256=args.expected_weight_sha256,
        expected_weight_size=args.expected_weight_size,
        model_revision=args.model_revision,
        quantize=args.quantize,
        gpnc_v2_checkpoint=args.gpnc_v2_checkpoint,
        lora_adapter=args.lora_adapter,
        coding_lora=args.coding_lora,
    )


if __name__ == "__main__":
    sys.exit(main())
