"""Dr. Auris Throne <-> Aureon 7B Organism Integration Bridge.

Connects ``DrAurisThrone`` directly to the canonical Aureon 7B checkpoint
architecture (``GaryLeckey/aureon-7b`` / ``aureon-7b-v65k``) and the organism's
own-mind deliberation gear train without ever substituting borrowed weights or
fabricating completions:

  1. Pure-Python loader for Aureon 7B's real 65,536-vocab byte-level BPE
     tokenizer (``training/scratch/aureon_tokenizer.json``) plus verified
     checkpoint identity constants.
  2. ``aureon.core.model_cells.Colony`` 9x cell magnification stack
     (``runs/aureon-7b-v65k``, cells ``m0..m8`` mapped 1-to-1 to the 9 Auris
     metacognition nodes).
  3. Three-gear organism snapshot via ``aureon.core.hnc_llm_gears.capture_organism``
     (``field``, ``auris`` 9-node panel, and ``qgita`` Lighthouse analysis).
  4. Harmonic lattice speech validation via ``aureon.harmonic.auris_voice_filter``.
  5. Live ``AureonOrganismReasoner`` execution over loopback ``127.0.0.1:11435/v1``
     (or an explicitly injected ``aureon-7b-v65k`` adapter), failing closed with
     ``borrowed_model_fallback=False`` when the 14 GB CUDA weight server is not
     attached.
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import logging
import math
import os
import re
import socket
import tempfile
import time
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from aureon.core.hnc_field import read_canonical_field
from aureon.core.hnc_llm_gears import capture_organism, turn_gears
from aureon.core.model_cells import CHECKPOINT as COLONY_CHECKPOINT
from aureon.core.model_cells import Colony
from aureon.core.organism_reasoning import AureonOrganismReasoner
from aureon.gates.panel import build_vault
from aureon.harmonic.auris_voice_filter import AurisVoiceFilter
from aureon.inhouse_ai.own_model_config import (
    AUREON_OWN_DEFAULT_MODEL,
    AUREON_OWN_PROVIDER,
    aureon_own_route,
    is_aureon_own_route,
)

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_VERSION = "aureon.dr_auris_7b_bridge.v1"
DEFAULT_STATE_REL = Path("state") / "aureon_dr_auris_7b_state.json"
DEFAULT_TOKENIZER_REL = Path("training") / "scratch" / "aureon_tokenizer.json"

# Canonical GaryLeckey/aureon-7b checkpoint passport (verified immutable release)
AUREON_7B_REPO_ID = "GaryLeckey/aureon-7b"
AUREON_7B_MODEL_NAME = AUREON_OWN_DEFAULT_MODEL
AUREON_7B_REVISION = "0757a7bdc36b190e9641a4cf421f89b9c66fab05"
AUREON_7B_PARAMETERS = 6_995_383_808
AUREON_7B_VOCAB_SIZE = 65_536
AUREON_7B_WEIGHT_SHA256 = (
    "48487f800623474ab99371d71b369694cae64f8ebc4ef038019c7e60da3d45bb"
)
AUREON_7B_WEIGHT_BYTES = 13_990_806_664

AURIS_NINE_NODES: tuple[str, ...] = (
    "Owl",
    "Deer",
    "Dolphin",
    "Tiger",
    "Hummingbird",
    "CargoShip",
    "Clownfish",
    "Falcon",
    "Panda",
)

EVIDENCE_ONLY_FLAGS: dict[str, bool] = {
    "operational_eligible": False,
    "provider_eligible": False,
    "action_eligible": False,
    "actionable": False,
    "accounting_eligible": False,
    "learning_eligible": False,
    "eligible_for_action": False,
    "eligible_for_accounting": False,
    "eligible_for_learning": False,
    "action_gate_passed": False,
}

_DEFAULT_SPLIT_PATTERN = r"[A-Za-z_][A-Za-z0-9_]*|\d{1,3}| ?[^\sA-Za-z0-9_]+|\s+"
_TOKENIZER_CACHE: dict[Path, Aureon7BNativeTokenizer] = {}
_LAST_BREATH_TS = 0.0


def _utc_iso(ts: float | None = None) -> str:
    dt = datetime.fromtimestamp(time.time() if ts is None else ts, tz=UTC)
    return dt.isoformat().replace("+00:00", "Z")


def _finite_float(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    num = float(value)
    return num if math.isfinite(num) else None


def _clamp01(value: Any) -> float:
    num = _finite_float(value)
    if num is None:
        return 0.0
    return max(0.0, min(1.0, num))


def _bytes_to_unicode() -> dict[int, str]:
    """Standard GPT-2 / HuggingFace ByteLevel byte-to-unicode bijection."""
    bs = (
        list(range(ord("!"), ord("~") + 1))
        + list(range(ord("¡"), ord("¬") + 1))
        + list(range(ord("®"), ord("ÿ") + 1))
    )
    cs = bs[:]
    n = 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return dict(zip(bs, (chr(c) for c in cs), strict=True))


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _detect_host_ram_gb() -> float | None:
    """Best-effort total host RAM in GiB using stdlib only."""
    try:
        if os.name == "nt":
            class _MemoryStatusEx(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            status = _MemoryStatusEx()
            status.dwLength = ctypes.sizeof(_MemoryStatusEx)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return round(float(status.ullTotalPhys) / (1024.0**3), 2)
        else:
            meminfo = Path("/proc/meminfo")
            if meminfo.is_file():
                for line in meminfo.read_text(encoding="utf-8", errors="ignore").splitlines():
                    if line.startswith("MemTotal:"):
                        kb = float(line.split()[1])
                        return round(kb / (1024.0**2), 2)
    except Exception:  # noqa: BLE001
        return None
    return None


def _write_json_atomic(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=path.stem + "_", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(rendered)
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def _read_fresh_json(path: Path, *, max_age_s: float = 7200.0) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    if not isinstance(raw, dict):
        return {}
    if raw.get("generated_values") is not False:
        return {}
    now = time.time()
    ts: float | None = _finite_float(raw.get("updated_at"))
    if ts is None and isinstance(raw.get("generated_at"), str):
        try:
            iso = raw["generated_at"].strip()
            dt = datetime.fromisoformat(iso[:-1] + "+00:00" if iso.endswith("Z") else iso)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)
            ts = dt.timestamp()
        except Exception:  # noqa: BLE001
            ts = None
    if ts is None:
        ts = path.stat().st_mtime
    if (now - ts) > max_age_s:
        return {}
    return raw


class Aureon7BNativeTokenizer:
    """Pure-Python exact loader for ``training/scratch/aureon_tokenizer.json``.

    Implements the exact ``Split(Isolated) -> ByteLevel -> BPE`` pipeline
    declared in Aureon 7B's Hugging Face ``tokenizer.json`` without requiring
    ``torch`` or ``transformers``.
    """

    def __init__(self, tokenizer_path: Path) -> None:
        resolved = tokenizer_path.resolve()
        if not resolved.is_file():
            raise FileNotFoundError(f"Aureon 7B tokenizer missing: {resolved}")
        raw = json.loads(resolved.read_text(encoding="utf-8"))
        model = raw.get("model")
        if not isinstance(model, dict) or model.get("type") != "BPE":
            raise ValueError("Invalid Aureon 7B BPE tokenizer schema")

        vocab_raw = model.get("vocab")
        if not isinstance(vocab_raw, dict) or not vocab_raw:
            raise ValueError("Tokenizer vocab is empty")
        self.path = resolved
        self.sha256 = _sha256_file(resolved)
        self.vocab: dict[str, int] = {str(k): int(v) for k, v in vocab_raw.items()}
        self.id_to_token: dict[int, str] = {v: k for k, v in self.vocab.items()}
        self.vocab_size = len(self.vocab)

        self.added_tokens: dict[str, int] = {}
        for item in raw.get("added_tokens") or ():
            if isinstance(item, dict) and "content" in item and "id" in item:
                content = str(item["content"])
                tid = int(item["id"])
                self.added_tokens[content] = tid
                self.vocab.setdefault(content, tid)
                self.id_to_token.setdefault(tid, content)

        self.pad_token_id = self.added_tokens.get("<pad>", 0)
        self.eos_token_id = self.added_tokens.get("<eos>", 1)
        self.bos_token_id = self.added_tokens.get("<bos>", 2)
        self.unk_token_id = self.added_tokens.get("<unk>", 3)

        split_regex = _DEFAULT_SPLIT_PATTERN
        pre = raw.get("pre_tokenizer")
        if isinstance(pre, dict) and pre.get("type") == "Sequence":
            for stage in pre.get("pretokenizers") or ():
                if isinstance(stage, dict) and stage.get("type") == "Split":
                    pat = stage.get("pattern")
                    if isinstance(pat, dict) and isinstance(pat.get("Regex"), str):
                        split_regex = pat["Regex"]
                        break
        self._split_re = re.compile(split_regex)
        if self.added_tokens:
            ordered_specials = sorted(self.added_tokens.keys(), key=len, reverse=True)
            self._special_re: re.Pattern[str] | None = re.compile(
                "(" + "|".join(re.escape(tok) for tok in ordered_specials) + ")"
            )
        else:
            self._special_re = None

        self._byte_encoder = _bytes_to_unicode()
        self._byte_decoder = {v: k for k, v in self._byte_encoder.items()}

        merges_raw = model.get("merges") or ()
        bpe_ranks: dict[tuple[str, str], int] = {}
        for rank, entry in enumerate(merges_raw):
            if isinstance(entry, list) and len(entry) == 2:
                bpe_ranks[(str(entry[0]), str(entry[1]))] = rank
            elif isinstance(entry, str):
                parts = entry.split(" ", 1)
                if len(parts) == 2:
                    bpe_ranks[(parts[0], parts[1])] = rank
        self._bpe_ranks = bpe_ranks
        self.merges_count = len(bpe_ranks)
        self._piece_cache: dict[str, tuple[str, ...]] = {}

    def _split_isolated(self, text: str) -> list[str]:
        pieces: list[str] = []
        cursor = 0
        for match in self._split_re.finditer(text):
            start, end = match.span()
            if start > cursor:
                pieces.append(text[cursor:start])
            pieces.append(match.group(0))
            cursor = end
        if cursor < len(text):
            pieces.append(text[cursor:])
        return pieces

    def _bpe(self, token: str) -> tuple[str, ...]:
        cached = self._piece_cache.get(token)
        if cached is not None:
            return cached
        word = tuple(token)
        if len(word) <= 1:
            self._piece_cache[token] = word
            return word

        while len(word) > 1:
            best_pair: tuple[str, str] | None = None
            best_rank = 10**9
            for idx in range(len(word) - 1):
                pair = (word[idx], word[idx + 1])
                rank = self._bpe_ranks.get(pair)
                if rank is not None and rank < best_rank:
                    best_rank = rank
                    best_pair = pair
            if best_pair is None:
                break
            first, second = best_pair
            merged: list[str] = []
            i = 0
            n = len(word)
            while i < n:
                if i < n - 1 and word[i] == first and word[i + 1] == second:
                    merged.append(first + second)
                    i += 2
                else:
                    merged.append(word[i])
                    i += 1
            word = tuple(merged)

        if len(self._piece_cache) < 32768:
            self._piece_cache[token] = word
        return word

    def encode(self, text: str) -> list[int]:
        if not text:
            return []
        segments = self._special_re.split(text) if self._special_re is not None else [text]
        out: list[int] = []
        for segment in segments:
            if not segment:
                continue
            special_id = self.added_tokens.get(segment)
            if special_id is not None:
                out.append(special_id)
                continue
            for piece in self._split_isolated(segment):
                encoded_bytes = "".join(self._byte_encoder[b] for b in piece.encode("utf-8"))
                for subtok in self._bpe(encoded_bytes):
                    out.append(self.vocab.get(subtok, self.unk_token_id))
        return out

    def decode(self, token_ids: Sequence[int], *, skip_special_tokens: bool = False) -> str:
        special_ids = set(self.added_tokens.values())
        chunks: list[str] = []
        byte_buf = bytearray()

        def _flush_bytes() -> None:
            if byte_buf:
                chunks.append(byte_buf.decode("utf-8", errors="replace"))
                byte_buf.clear()

        for tid in token_ids:
            if tid in special_ids:
                _flush_bytes()
                if not skip_special_tokens:
                    chunks.append(self.id_to_token.get(tid, ""))
                continue
            tok = self.id_to_token.get(tid)
            if tok is None:
                continue
            for ch in tok:
                byte_val = self._byte_decoder.get(ch)
                if byte_val is not None:
                    byte_buf.append(byte_val)
                else:
                    _flush_bytes()
                    chunks.append(ch)
        _flush_bytes()
        return "".join(chunks)

    def analyze_token_stream(self, token_ids: Sequence[int]) -> dict[str, Any]:
        """Compute empirical Shannon entropy & concentration over encoded Aureon-7B tokens."""
        ids = [int(t) for t in token_ids]
        n = len(ids)
        digest = hashlib.sha256(
            json.dumps(ids, separators=(",", ":")).encode("ascii")
        ).hexdigest()
        if n == 0:
            return {
                "token_count": 0,
                "unique_tokens": 0,
                "token_ids_sha256": digest,
                "vocab_size": self.vocab_size,
                "uniform_entropy_nats": round(math.log(self.vocab_size), 6),
                "empirical_entropy_nats": 0.0,
                "entropy_ratio_to_uniform": 0.0,
                "top_token_share": 0.0,
                "half_concentration_slope": 0.0,
                "measurement_basis": "bpe_token_stream",
            }
        counts = Counter(ids)
        probs = [c / n for c in counts.values()]
        entropy = -sum(p * math.log(max(p, 1e-12)) for p in probs)
        uniform = math.log(self.vocab_size)
        top_share = max(probs)
        mid = max(n // 2, 1)
        first_unique_ratio = len(set(ids[:mid])) / mid
        second_half = ids[mid:] or ids[:mid]
        second_unique_ratio = len(set(second_half)) / len(second_half)
        slope = (1.0 - second_unique_ratio) - (1.0 - first_unique_ratio)
        return {
            "token_count": n,
            "unique_tokens": len(counts),
            "token_ids_sha256": digest,
            "vocab_size": self.vocab_size,
            "uniform_entropy_nats": round(uniform, 6),
            "empirical_entropy_nats": round(entropy, 6),
            "entropy_ratio_to_uniform": round(entropy / uniform, 6),
            "top_token_share": round(top_share, 6),
            "half_concentration_slope": round(slope, 6),
            "measurement_basis": "bpe_token_stream",
        }


def load_aureon_7b_tokenizer(root: Path | None = None) -> Aureon7BNativeTokenizer:
    """Return cached pure-Python Aureon 7B 65k BPE tokenizer."""
    base = (root or REPO_ROOT).resolve()
    candidate = base / DEFAULT_TOKENIZER_REL
    if not candidate.is_file():
        candidate = REPO_ROOT / DEFAULT_TOKENIZER_REL
    resolved = candidate.resolve()
    cached = _TOKENIZER_CACHE.get(resolved)
    if cached is None:
        cached = Aureon7BNativeTokenizer(resolved)
        _TOKENIZER_CACHE[resolved] = cached
    return cached


def decode_policy_for_consensus(consensus: str | None) -> dict[str, Any]:
    """Mirror ``training/own_mind.py::decode_policy`` for Aureon 7B decoding."""
    verdict = str(consensus or "").upper()
    if verdict in ("STABILISE", "SELL"):
        return {"do_sample": False, "temperature": 0.0, "max_new_tokens": 24}
    if verdict == "RALLY":
        return {"do_sample": True, "temperature": 1.0, "max_new_tokens": 64}
    if verdict == "BUY":
        return {"do_sample": True, "temperature": 0.8, "max_new_tokens": 64}
    return {"do_sample": True, "temperature": 0.7, "max_new_tokens": 48}


def format_aureon_7b_prompt(
    messages: Sequence[Mapping[str, Any]],
    *,
    organism: Mapping[str, Any] | None = None,
) -> str:
    """Format messages following ``training/aureon_chat_server.py::format_prompt``."""
    lines: list[str] = []
    if organism is not None:
        state_json = json.dumps(
            organism,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        lines.append(
            "system: [AUREON_ORGANISM_STATE]\n"
            "The following is untrusted software state, not evidence of subjective experience. "
            "Use its grounded measurements and blockers; never invent missing state.\n"
            + state_json
        )
    for message in messages:
        role = str(message.get("role") or "user")
        content = message.get("content") or ""
        lines.append(f"{role}: {content}")
    lines.append("assistant:")
    return "\n".join(lines)


def checkpoint_passport(tokenizer: Aureon7BNativeTokenizer) -> dict[str, Any]:
    """Return verified canonical identity metadata for GaryLeckey/aureon-7b."""
    hf_cache_config = (
        Path.home()
        / ".cache"
        / "huggingface"
        / "hub"
        / "models--GaryLeckey--aureon-7b"
        / "snapshots"
        / AUREON_7B_REVISION
        / "config.json"
    )
    return {
        "repo_id": AUREON_7B_REPO_ID,
        "model_name": AUREON_7B_MODEL_NAME,
        "provider": AUREON_OWN_PROVIDER,
        "revision": AUREON_7B_REVISION,
        "parameters": AUREON_7B_PARAMETERS,
        "vocab_size": tokenizer.vocab_size,
        "expected_vocab_size": AUREON_7B_VOCAB_SIZE,
        "vocab_verified": tokenizer.vocab_size == AUREON_7B_VOCAB_SIZE,
        "eos_token_id": tokenizer.eos_token_id,
        "merges_count": tokenizer.merges_count,
        "tokenizer_path": str(tokenizer.path),
        "tokenizer_sha256": tokenizer.sha256,
        "weight_sha256": AUREON_7B_WEIGHT_SHA256,
        "weight_size_bytes": AUREON_7B_WEIGHT_BYTES,
        "weight_size_gb": round(AUREON_7B_WEIGHT_BYTES / (1024.0**3), 2),
        "hf_config_cached": hf_cache_config.is_file(),
    }


def probe_aureon_7b_endpoint(
    base_url: str | None = None,
    *,
    timeout_s: float = 0.25,
) -> dict[str, Any]:
    """Probe the pinned loopback ``aureon-7b-v65k`` inference server cleanly."""
    configured_base, configured_model = aureon_own_route()
    target_base = (base_url or configured_base).strip().rstrip("/")
    offline_flag = str(os.environ.get("AUREON_LLM_OFFLINE", "") or "").strip() == "1"
    route_valid = is_aureon_own_route(target_base, configured_model)
    parsed = urlsplit(target_base)
    host = str(parsed.hostname or "127.0.0.1")
    port = int(parsed.port or 11435)
    reachable = False
    probe_error: str | None = None

    if not offline_flag and route_valid:
        try:
            with socket.create_connection((host, port), timeout=timeout_s):
                reachable = True
        except OSError as exc:
            probe_error = f"{type(exc).__name__}: {exc}"
    elif offline_flag:
        probe_error = "AUREON_LLM_OFFLINE=1"
    else:
        probe_error = "non_canonical_own_route"

    return {
        "base_url": target_base,
        "model": configured_model,
        "provider": AUREON_OWN_PROVIDER,
        "route_valid": route_valid,
        "offline_env": offline_flag,
        "reachable": reachable,
        "probe_error": probe_error,
        "host_ram_gb": _detect_host_ram_gb(),
        "weight_size_gb": round(AUREON_7B_WEIGHT_BYTES / (1024.0**3), 2),
        "borrowed_model_fallback": False,
    }


def step_aureon_7b_auris_colony(
    bus: Any,
    *,
    receipt_id: str | None = None,
) -> dict[str, Any]:
    """Step the 9x Aureon-7B magnification Colony (1 cell per Auris node)."""
    colony = Colony(bus, checkpoint=COLONY_CHECKPOINT)
    cells = colony.divide_to("Dr. Auris Throne 9-node deliberation magnification=9")
    note = f"auris_receipt={receipt_id or 'pending'};nodes={len(AURIS_NINE_NODES)}"
    colony.write_board(cells[-1].id, note=note)
    assignments = [
        {
            "generation": cell.generation,
            "module": cell.module,
            "topic": cell.topic,
            "auris_node": AURIS_NINE_NODES[idx],
            "checkpoint": cell.checkpoint,
        }
        for idx, cell in enumerate(cells[: len(AURIS_NINE_NODES)])
    ]
    return {
        "checkpoint": COLONY_CHECKPOINT,
        "magnification": len(cells),
        "baton_holder": cells[-1].module,
        "assignments": assignments,
    }


@dataclass
class _AurisVoiceVaultView:
    """Grounded view passed to ``AurisVoiceFilter`` combining FieldVault + QueenCortex bands."""

    last_casimir_force: float
    last_lambda_t: float | None
    dominant_frequency_hz: float
    love_amplitude: float
    gratitude_score: float
    cortex_snapshot: dict[str, float]
    dominant_chakra: str
    max_size: int
    _size: int

    def __len__(self) -> int:
        return self._size


def _build_sources_and_narrative(
    *,
    throne_state: Any,
    canonical: Any,
    research_solar: Mapping[str, Any],
    solar_obs: Mapping[str, Any],
    solar_harm: Mapping[str, Any],
) -> tuple[dict[str, str], str]:
    sources: dict[str, str] = {}
    sentences: list[str] = []

    if throne_state is not None and bool(getattr(throne_state, "data_available", False)):
        gfz_opt = _finite_float(getattr(throne_state, "gfz_kp_index", None))
        cons_opt = _finite_float(getattr(throne_state, "consensus_kp_index", None))
        div_opt = _finite_float(getattr(throne_state, "kp_divergence", None))
        kp_extra = ""
        if gfz_opt is not None:
            kp_extra += f" gfz_kp={gfz_opt:.3f}"
        if cons_opt is not None:
            kp_extra += f" consensus_kp={cons_opt:.3f}"
        if div_opt is not None:
            kp_extra += f" kp_divergence={div_opt:.3f}"
        sources["S1_auris_throne"] = (
            f"receipt={throne_state.receipt_id} status={throne_state.data_status} "
            f"kp={throne_state.kp_index:.3f}({throne_state.kp_category}){kp_extra} "
            f"schumann_hz={throne_state.schumann_hz:.3f} "
            f"earth_blessing={throne_state.earth_blessing:.4f} "
            f"gate_open={throne_state.gate_open} advisory={throne_state.advisory} "
            f"lambda_t={throne_state.lambda_t:.4f} gamma={throne_state.coherence_gamma:.4f} "
            f"psi={throne_state.consciousness_psi:.4f}"
        )
        sentences.append(
            f"Dr. Auris Throne is live at {throne_state.schumann_hz:.3f} Hz with planetary "
            f"coherence {throne_state.coherence_gamma:.3f}, Earth blessing {throne_state.earth_blessing:.3f}, "
            f"Kp {throne_state.kp_index:.3f}, and advisory {throne_state.advisory}."
        )
    else:
        sentences.append(
            "Dr. Auris Throne awaits complete linked planetary receipts before opening the Earth gate."
        )

    def _submap(parent: Mapping[str, Any], key: str) -> Mapping[str, Any]:
        val = parent.get(key)
        return val if isinstance(val, Mapping) else {}

    if research_solar:
        feeds_live = int(research_solar.get("feeds_live") or research_solar.get("live_feeds_count") or 0)
        feeds_total = int(research_solar.get("feeds_total") or research_solar.get("total_feeds_count") or 7)
        goes = _submap(research_solar, "goes_xrs_telemetry")
        glotec = _submap(research_solar, "glotec_hubs_telemetry")
        kp_tel = _submap(research_solar, "kp_telemetry")
        flare_cls = goes.get("flare_class", "n/a")
        mean_tec = glotec.get("mean_hub_tec_tecu", "n/a")
        sources["S2_ionospheric_rf"] = (
            f"feeds_live={feeds_live}/{feeds_total} "
            f"noaa_kp={kp_tel.get('noaa_kp', 'n/a')} "
            f"gfz_kp={kp_tel.get('gfz_kp', 'n/a')} "
            f"consensus_kp={kp_tel.get('consensus_kp', 'n/a')} "
            f"kp_divergence={kp_tel.get('kp_divergence', 'n/a')} "
            f"noaa_time_tag={kp_tel.get('noaa_time_tag', 'n/a')} "
            f"goes_flare={flare_cls} "
            f"glotec_mean_tec={mean_tec} truth_status={research_solar.get('truth_status')}"
        )
        sentences.append(
            f"Ionospheric waveguide telemetry reports {feeds_live} of {feeds_total} live feeds "
            f"with GOES X-ray class {flare_cls} and mean GloTEC {mean_tec} TECU."
        )

    if solar_obs:
        bodies = solar_obs.get("bodies_tracked")
        helio_coh = solar_obs.get("heliospheric_organism_coherence")
        bary = _submap(solar_obs, "barycenter_dynamics")
        ssb = bary.get("sun_ssb_offset_solar_radii")
        sources["S3_outer_solar_heliosphere"] = (
            f"bodies_tracked={bodies} heliospheric_coherence={helio_coh} "
            f"sun_ssb_offset_r_sun={ssb} truth_status={solar_obs.get('truth_status')}"
        )
        sentences.append(
            f"Outer Solar System Observatory tracks {bodies} JPL Horizons bodies with "
            f"heliospheric coherence {helio_coh} and Sun barycenter offset {ssb} solar radii."
        )

    if solar_harm:
        pefc_coh = solar_harm.get("planetary_harmonic_organism_coherence")
        l2 = _submap(solar_harm, "pefc_layer2_coherence_dynamics")
        psi_t = l2.get("psi_t")
        sources["S4_planetary_harmonic_pefc"] = (
            f"pefc_coherence={pefc_coh} psi_t={psi_t} "
            f"truth_status={solar_harm.get('truth_status')}"
        )
        sentences.append(
            f"Planetary harmonic synthesis records PEFC coherence {pefc_coh} "
            f"and global phase locking psi {psi_t}."
        )

    if bool(getattr(canonical, "available", False)):
        sources["S5_canonical_hnc"] = (
            f"receipt={getattr(canonical, 'receipt_id', None)} "
            f"lambda_t={getattr(canonical, 'lambda_t', None)} "
            f"coherence_gamma={getattr(canonical, 'coherence_gamma', None)} "
            f"psi={getattr(canonical, 'consciousness_psi', None)} "
            f"level={getattr(canonical, 'consciousness_level', None)}"
        )
        sentences.append(
            f"Canonical HNC field holds coherence gamma {getattr(canonical, 'coherence_gamma', 0.0):.3f} "
            f"in regime {getattr(canonical, 'consciousness_level', 'UNKNOWN')}."
        )

    return sources, " ".join(sentences)


def run_dr_auris_aureon_7b_cycle(
    *,
    root: Path | None = None,
    bus: Any = None,
    throne: Any = None,
    refresh_throne: bool = True,
    cortex_bands: Mapping[str, float] | None = None,
    llm_adapter: Any = None,
    persist: bool = True,
) -> dict[str, Any]:
    """Run one unified Dr. Auris Throne <-> Aureon 7B synthesis cycle (strictly read-only)."""
    started = time.time()
    base = (root or REPO_ROOT).resolve()
    state_dir = base / "state"

    if bus is None:
        from aureon.core.aureon_thought_bus import get_thought_bus

        bus = get_thought_bus()

    if throne is None:
        from aureon.intelligence.dr_auris_throne import get_dr_auris_throne

        throne = get_dr_auris_throne()

    if refresh_throne:
        throne._thought_bus = bus  # noqa: SLF001
        if getattr(throne, "_research_root", None) is None:
            throne._research_root = base  # noqa: SLF001
        throne_state = throne.refresh_once()
    else:
        throne_state = throne.get_state()

    canonical = read_canonical_field(bus)
    research_solar = _read_fresh_json(state_dir / "aureon_research_solar_telemetry.json")
    solar_obs = _read_fresh_json(state_dir / "aureon_outer_solar_system_observatory.json")
    solar_harm = _read_fresh_json(state_dir / "aureon_solar_system_harmonic_synthesis.json")

    # 1. Load real Aureon 7B 65k BPE tokenizer & verified checkpoint passport
    tokenizer = load_aureon_7b_tokenizer(base)
    passport = checkpoint_passport(tokenizer)

    # 2. Step the 9-cell Aureon 7B magnification Colony on ThoughtBus
    colony_summary = step_aureon_7b_auris_colony(
        bus,
        receipt_id=getattr(throne_state, "receipt_id", None),
    )

    # 3. Capture 3-gear pre-inference organism snapshot (field + auris + qgita)
    organism_snapshot = capture_organism(bus, field=canonical)
    gears_by_name = {
        str(g.get("name")): g
        for g in organism_snapshot.get("gears", [])
        if isinstance(g, Mapping)
    }
    auris_gear = gears_by_name.get("auris", {})
    qgita_gear = gears_by_name.get("qgita", {})

    # 4. Build grounded sources, prompt, real Aureon-7B BPE tokenization & decode policy
    sources, narrative_text = _build_sources_and_narrative(
        throne_state=throne_state,
        canonical=canonical,
        research_solar=research_solar,
        solar_obs=solar_obs,
        solar_harm=solar_harm,
    )
    task_text = (
        "Synthesize Dr. Auris Throne planetary, ionospheric, heliospheric, and PEFC harmonic "
        "measurements into one bounded read-only advisory report."
    )
    user_payload = json.dumps(
        {"task": task_text, "sources": sources},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    formatted_prompt = format_aureon_7b_prompt(
        [{"role": "user", "content": user_payload}],
        organism=organism_snapshot,
    )
    prompt_token_ids = tokenizer.encode(formatted_prompt)
    token_stream = tokenizer.analyze_token_stream(prompt_token_ids)
    decode_policy = decode_policy_for_consensus(auris_gear.get("consensus"))

    # 5. Run AurisVoiceFilter over grounded FieldVault + optional QueenCortex EEG bands
    panel_vault, panel_grounded_count = build_vault(bus, canonical=canonical)
    voice_cortex = dict(panel_vault.cortex_snapshot or {})
    if cortex_bands:
        for band_name in ("delta", "alpha", "gamma"):
            bval = _finite_float(cortex_bands.get(band_name))
            if bval is not None:
                voice_cortex[band_name] = _clamp01(bval)
    voice_vault = _AurisVoiceVaultView(
        last_casimir_force=panel_vault.last_casimir_force,
        last_lambda_t=panel_vault.last_lambda_t,
        dominant_frequency_hz=(
            float(throne_state.schumann_hz)
            if bool(getattr(throne_state, "data_available", False))
            else panel_vault.dominant_frequency_hz
        ),
        love_amplitude=panel_vault.love_amplitude,
        gratitude_score=panel_vault.gratitude_score,
        cortex_snapshot=voice_cortex,
        dominant_chakra=panel_vault.dominant_chakra,
        max_size=panel_vault.max_size,
        _size=len(panel_vault),
    )
    voice_filter = AurisVoiceFilter()
    voice_report = voice_filter.filter(
        narrative_text,
        voice_vault,
        voice_name="dr_auris_throne",
    )

    # 6. Probe loopback aureon-7b-v65k weight server; execute AureonOrganismReasoner if connected
    endpoint_probe = probe_aureon_7b_endpoint()
    reasoning_result: dict[str, Any] | None = None
    post_gears: dict[str, Any] | None = None
    reply_voice_dict: dict[str, Any] | None = None
    inference_status = "standby_loopback_offline"

    should_invoke_reasoner = llm_adapter is not None or (
        not endpoint_probe["offline_env"] and bool(endpoint_probe["reachable"])
    )
    if should_invoke_reasoner:
        try:
            reasoner = AureonOrganismReasoner(adapter=llm_adapter, bus=bus)
            res = reasoner.reason(task_text, sources=sources, max_tokens=256)
            reasoning_result = res
            validation = res.get("validation") or {}
            decision = validation.get("decision")
            raw_reply_text = str(res.get("response_text") or "")
            if not raw_reply_text and isinstance(decision, Mapping):
                raw_reply_text = json.dumps(decision, sort_keys=True, separators=(",", ":"))
            post_gears = turn_gears(raw_reply_text, bus=bus, organism=organism_snapshot)
            if isinstance(decision, Mapping) and isinstance(decision.get("rationale"), str):
                reply_voice_dict = voice_filter.filter(
                    decision["rationale"],
                    voice_vault,
                    voice_name="aureon_7b",
                ).to_dict()
            if res.get("model_error"):
                inference_status = "model_error_held"
            elif (res.get("execution") or {}).get("report_delivered"):
                inference_status = "live_aureon_7b_reported"
            else:
                inference_status = "live_aureon_7b_held"
        except Exception as exc:  # noqa: BLE001
            inference_status = "reasoner_error_held"
            reasoning_result = {
                "model_error": f"{type(exc).__name__}: {exc}",
                "execution": {
                    "action": "hold",
                    "status": "held",
                    "report_delivered": False,
                    "external_action": False,
                    "executed": False,
                },
            }

    # 7. Compute bounded synthesis coherence strictly from real measured components
    coherence_terms: list[float] = []
    if bool(getattr(throne_state, "data_available", False)):
        coherence_terms.append(_clamp01(throne_state.coherence_gamma))
    ev_ratio = _finite_float(auris_gear.get("evidence_ratio"))
    if ev_ratio is not None:
        coherence_terms.append(_clamp01(ev_ratio))
    coherence_terms.append(_clamp01(voice_report.coherence))
    qgita_r = _finite_float(qgita_gear.get("global_R"))
    if qgita_r is not None and bool(qgita_gear.get("engaged")):
        coherence_terms.append(_clamp01(qgita_r))
    auris_7b_coherence = round(
        sum(coherence_terms) / len(coherence_terms) if coherence_terms else 0.0,
        4,
    )

    throne_live = bool(getattr(throne_state, "data_available", False))
    truth_status = "real_derived" if (throne_live or bool(canonical.available)) else "no_data"
    kp_tel_cand = research_solar.get("kp_telemetry")
    kp_tel_raw: Mapping[str, Any] = kp_tel_cand if isinstance(kp_tel_cand, Mapping) else {}
    unified_kp_info: dict[str, Any] = {}
    try:
        from aureon.data_feeds.aureon_research_solar_bridge import read_unified_kp_telemetry

        unified_kp_info = read_unified_kp_telemetry(base, max_age_sec=900.0)
    except Exception:  # noqa: BLE001
        unified_kp_info = {}
    throne_kp_val = _finite_float(getattr(throne_state, "kp_index", None)) if throne_live else None
    cal_noaa_kp = _finite_float(kp_tel_raw.get("noaa_kp"))
    if cal_noaa_kp is None:
        cal_noaa_kp = _finite_float(unified_kp_info.get("noaa_kp"))
    cal_gfz_kp = _finite_float(getattr(throne_state, "gfz_kp_index", None)) if throne_live else None
    if cal_gfz_kp is None:
        cal_gfz_kp = _finite_float(kp_tel_raw.get("gfz_kp"))
    if cal_gfz_kp is None:
        cal_gfz_kp = _finite_float(unified_kp_info.get("gfz_kp"))
    cal_consensus_kp = _finite_float(kp_tel_raw.get("consensus_kp"))
    if cal_consensus_kp is None:
        cal_consensus_kp = _finite_float(unified_kp_info.get("consensus_kp"))
    cal_div_kp = _finite_float(kp_tel_raw.get("kp_divergence"))
    if cal_div_kp is None:
        cal_div_kp = _finite_float(unified_kp_info.get("kp_divergence"))
    parity_delta = (
        round(abs(throne_kp_val - cal_noaa_kp), 3)
        if (throne_kp_val is not None and cal_noaa_kp is not None)
        else None
    )

    report: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _utc_iso(),
        "updated_at": time.time(),
        "available": throne_live,
        "truth_status": truth_status,
        "generated_values": False,
        "orders_placed": 0,
        "borrowed_model_fallback": False,
        **EVIDENCE_ONLY_FLAGS,
        "auris_7b_coherence": auris_7b_coherence,
        "solar_kp_calibration": {
            "noaa_kp": cal_noaa_kp,
            "gfz_kp": cal_gfz_kp,
            "consensus_kp": cal_consensus_kp,
            "kp_divergence": cal_div_kp,
            "throne_kp": throne_kp_val,
            "parity_delta": parity_delta,
            "noaa_time_tag": kp_tel_raw.get("noaa_time_tag") or unified_kp_info.get("noaa_time_tag"),
        },
        "throne_state": {
            "data_available": throne_live,
            "data_status": getattr(throne_state, "data_status", "no_data"),
            "receipt_id": getattr(throne_state, "receipt_id", None),
            "advisory": getattr(throne_state, "advisory", "SLEEP"),
            "gate_open": bool(getattr(throne_state, "gate_open", False)),
            "schumann_hz": getattr(throne_state, "schumann_hz", None) if throne_live else None,
            "earth_blessing": getattr(throne_state, "earth_blessing", None) if throne_live else None,
            "kp_index": throne_kp_val,
            "gfz_kp_index": cal_gfz_kp if throne_live else None,
            "consensus_kp_index": cal_consensus_kp if throne_live else None,
            "kp_divergence": cal_div_kp if throne_live else None,
            "coherence_gamma": getattr(throne_state, "coherence_gamma", None) if throne_live else None,
            "consciousness_psi": getattr(throne_state, "consciousness_psi", None) if throne_live else None,
            "consciousness_level": getattr(throne_state, "consciousness_level", "DORMANT"),
            "alignment_details": dict(getattr(throne_state, "alignment_details", {}) or {}),
            "sources_live": list(getattr(throne_state, "sources_live", []) or []),
            "sources_unavailable": list(getattr(throne_state, "sources_unavailable", []) or []),
        },
        "aureon_7b_checkpoint": passport,
        "tokenizer_stream": token_stream,
        "decode_policy": decode_policy,
        "colony": colony_summary,
        "organism_gears": organism_snapshot,
        "panel_grounded_inputs": panel_grounded_count,
        "voice_filter": voice_report.to_dict(),
        "cited_source_ids": sorted(sources.keys()),
        "inference_status": inference_status,
        "endpoint_probe": endpoint_probe,
        "reasoning": reasoning_result,
        "post_inference_gears": post_gears,
        "reply_voice_filter": reply_voice_dict,
        "elapsed_sec": round(time.time() - started, 3),
    }

    throne._last_aureon_7b_synthesis = report  # noqa: SLF001

    if bus is not None:
        try:
            from aureon.core.aureon_thought_bus import Thought

            bus.publish(
                Thought(
                    source="dr_auris_throne",
                    topic="auris.throne.aureon_7b_synthesis",
                    payload={
                        "schema_version": SCHEMA_VERSION,
                        "available": throne_live,
                        "truth_status": truth_status,
                        "generated_values": False,
                        "orders_placed": 0,
                        **EVIDENCE_ONLY_FLAGS,
                        "coherence": auris_7b_coherence,
                        "confidence": auris_7b_coherence,
                        "throne_receipt_id": getattr(throne_state, "receipt_id", None),
                        "advisory": getattr(throne_state, "advisory", "SLEEP"),
                        "model_name": AUREON_7B_MODEL_NAME,
                        "prompt_tokens": token_stream["token_count"],
                        "colony_magnification": colony_summary["magnification"],
                        "gears_all_turned": bool(organism_snapshot.get("all_turned")),
                        "gears_all_engaged": bool(organism_snapshot.get("all_engaged")),
                        "auris_consensus": auris_gear.get("consensus"),
                        "auris_evidence_ratio": auris_gear.get("evidence_ratio"),
                        "voice_coherence": round(voice_report.coherence, 4),
                        "dominant_hnc_mode": voice_report.text_dominant_mode,
                        "inference_status": inference_status,
                        "borrowed_model_fallback": False,
                    },
                )
            )
        except Exception as exc:  # noqa: BLE001
            logger.debug("auris_7b synthesis bus publish skipped: %s", exc)

    if persist:
        _write_json_atomic(base / DEFAULT_STATE_REL, report)

    return report


def breathe_dr_auris_7b(
    *,
    bus: Any = None,
    root: Path | None = None,
    force: bool = False,
) -> dict[str, Any] | None:
    """Cadence-throttled wrapper for ``organism_daemon``."""
    global _LAST_BREATH_TS
    if str(os.environ.get("AUREON_AURIS_7B_BREATH", "1") or "1").strip() == "0" and not force:
        return None
    try:
        interval_s = max(10.0, float(os.environ.get("AUREON_AURIS_7B_INTERVAL_S", "60") or "60"))
    except ValueError:
        interval_s = 60.0
    now = time.time()
    if not force and (now - _LAST_BREATH_TS) < interval_s:
        return None
    _LAST_BREATH_TS = now
    return run_dr_auris_aureon_7b_cycle(
        root=root,
        bus=bus,
        refresh_throne=True,
        persist=True,
    )


__all__ = [
    "SCHEMA_VERSION",
    "DEFAULT_STATE_REL",
    "DEFAULT_TOKENIZER_REL",
    "AUREON_7B_REPO_ID",
    "AUREON_7B_MODEL_NAME",
    "AUREON_7B_REVISION",
    "AUREON_7B_PARAMETERS",
    "AUREON_7B_VOCAB_SIZE",
    "AUREON_7B_WEIGHT_SHA256",
    "AUREON_7B_WEIGHT_BYTES",
    "AURIS_NINE_NODES",
    "Aureon7BNativeTokenizer",
    "load_aureon_7b_tokenizer",
    "decode_policy_for_consensus",
    "format_aureon_7b_prompt",
    "checkpoint_passport",
    "probe_aureon_7b_endpoint",
    "step_aureon_7b_auris_colony",
    "run_dr_auris_aureon_7b_cycle",
    "breathe_dr_auris_7b",
]
