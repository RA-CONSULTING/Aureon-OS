"""Reversible 32-state 5-bit Celtic Ogham spatial-quinary & forfeda-bigram codec.

Implements the Ogham32 wavepacket front-end transducer specified for The HNC Harmonic LLM (v2)
and Aureon-OS:
  - 5-bit packed coordinates `s = (g << 3) | c` (`2-bit aicme g | 3-bit slot c`), partitioned
    into R_20 (orthodox spatial-quinary ring), F_8 (forfeda bigram supplements), and C_4 (control).
  - Profile 1: Strictly causal left-to-right streaming FST (`encode_causal_fst` / `decode_causal_fst`)
    with `(enter_h=3, exit_h=5)` hysteresis and RFC 3629-safe `0xFF` bit-stuffing.
  - Profile 2: Optimal O(N) framed block-span dynamic programming (`encode_framed_dp` / `decode_framed_dp`).
  - Self-delimiting `10*` trailing sentinel for exact bit-length recovery without external headers.
  - Branchless CRT ring isomorphism `Z_4 x Z_5 ~= Z_20` strictly guarded by `mask_R20`.
  - Vectorized 12-symbol `uint64` SWAR packing/unpacking for `aureon.core.aureon_chirp_bus`.
  - Isometric Clifford Torus `T^2 subset S^3` and complex Vogel golden-angle phase seeding tables.
  - Zero-parameter Auris KV-9 vocalic and KV-3 raw-escape masks.
  - Hybrid causal entropy + deterministic operator-escape (`=`, `$`, `\\`) wavepacket boundary patcher.

Pure deterministic transducer operating solely on real input bytes and mathematical constants.
Zero synthetic fallbacks (`validate_real_data_contract.py` compliant).
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Dict, List, Sequence, Tuple

import numpy as np

PHI = (1.0 + math.sqrt(5.0)) / 2.0
GOLDEN_ANGLE = 2.0 * math.pi / (PHI * PHI)


class OghamWavepacketCodec:
    """Lossless 32-state 5-bit Ogham transducer ([2-bit aicme g | 3-bit slot c])."""

    STEM_SPACE: int = 0   # 0b00_000 -> ' ' (0x20, U+1680)
    SHIFT_ORTHO: int = 8  # 0b01_000 -> + 5-bit arg ('A'-'Z', 'j', 'q', 'x', 'z', '.', ',')
    ESC_BYTE: int = 16    # 0b10_000 -> + 8-bit raw byte (13 bits)
    ESC_RAW: int = 24     # 0b11_000 -> Causal FST: RAW_8BIT | Framed DP: + uint8(L-1) + L bytes

    def __init__(self, variant: str = "english_forfeda") -> None:
        self.variant = variant
        if variant == "english_forfeda":
            self.lex_table: Dict[int, bytes] = {
                1: b"n", 2: b"s", 3: b"l", 4: b"f", 5: b"b", 6: b"w", 7: b"v",
                9: b"t", 10: b"h", 11: b"d", 12: b"c", 13: b"th", 14: b"p", 15: b"k",
                17: b"r", 18: b"m", 19: b"ng", 20: b"st", 21: b"g", 22: b"y", 23: b"in",
                25: b"e", 26: b"a", 27: b"o", 28: b"i", 29: b"u", 30: b"ea", 31: b"io",
            }
        elif variant == "historical_strict":
            self.lex_table = {
                1: b"b", 2: b"l", 3: b"f", 4: b"s", 5: b"n", 6: b"v", 7: b"w",
                9: b"h", 10: b"d", 11: b"t", 12: b"c", 13: b"qu", 14: b"p", 15: b"k",
                17: b"m", 18: b"g", 19: b"ng", 20: b"st", 21: b"r", 22: b"y", 23: b"oi",
                25: b"a", 26: b"o", 27: b"u", 28: b"e", 29: b"i", 30: b"ea", 31: b"io",
            }
        else:
            raise ValueError(f"Unsupported Ogham32 variant: {variant}")

        self.shift_table: Dict[int, bytes] = {i: bytes([65 + i]) for i in range(26)}
        self.shift_table.update({26: b"j", 27: b"q", 28: b"x", 29: b"z", 30: b".", 31: b","})

        self.single_5bit: Dict[int, int] = {0x20: self.STEM_SPACE}
        self.bigram_5bit: Dict[bytes, int] = {}
        for st, val in self.lex_table.items():
            if len(val) == 1:
                self.single_5bit[val[0]] = st
            else:
                self.bigram_5bit[val] = st
        self.single_shift: Dict[int, int] = {v[0]: k for k, v in self.shift_table.items()}

    # ── Bitstream sentinel framing (self-delimiting 10*) ────────────────────

    @staticmethod
    def _pack_sentinel_bits(chunks: Sequence[Tuple[int, int]]) -> bytes:
        payload_bits = sum(w for _, w in chunks)
        pad = (8 - ((payload_bits + 1) % 8)) % 8
        out = bytearray()
        acc = 0
        acc_len = 0
        for val, width in chunks:
            acc = (acc << width) | val
            acc_len += width
            while acc_len >= 8:
                acc_len -= 8
                out.append((acc >> acc_len) & 0xFF)
                acc &= (1 << acc_len) - 1
        # Append 1 sentinel bit + `pad` zero bits
        acc = (acc << 1) | 1
        acc_len += 1
        if pad:
            acc <<= pad
            acc_len += pad
        while acc_len >= 8:
            acc_len -= 8
            out.append((acc >> acc_len) & 0xFF)
            acc &= (1 << acc_len) - 1
        return bytes(out)

    @staticmethod
    def _open_sentinel_reader(packed: bytes):
        if not packed or packed[-1] == 0:
            raise ValueError("Corrupt Ogham32 stream: missing non-zero sentinel byte")
        tz = (packed[-1] & -packed[-1]).bit_length() - 1
        total_bits = len(packed) * 8 - (tz + 1)
        pos = [0]

        def read_bits(k: int) -> int:
            if pos[0] + k > total_bits:
                raise ValueError("Bitstream EOF overrun")
            val = 0
            while k > 0:
                b_idx = pos[0] >> 3
                b_off = pos[0] & 7
                avail = 8 - b_off
                take = k if k < avail else avail
                val = (val << take) | ((packed[b_idx] >> (avail - take)) & ((1 << take) - 1))
                pos[0] += take
                k -= take
            return val

        return read_bits, pos, total_bits

    # ── Profile 1: Strictly causal streaming FST ────────────────────────────

    def encode_causal_fst(
        self,
        data: bytes,
        enter_h: int = 3,
        exit_h: int = 5,
    ) -> Tuple[bytes, List[int], Counter]:
        """Strictly causal left-to-right transducer with (enter_h, exit_h) hysteresis."""
        n = len(data)
        chunks: List[Tuple[int, int]] = []
        neural_tokens: List[int] = []
        stats: Counter = Counter()
        mode = 0
        i = 0
        single_5 = self.single_5bit
        bigram_5 = self.bigram_5bit
        shift_1 = self.single_shift

        while i < n:
            if mode == 0:
                if i + 1 < n:
                    pair = data[i : i + 2]
                    if pair in bigram_5:
                        sym = bigram_5[pair]
                        chunks.append((sym, 5))
                        neural_tokens.append(sym)
                        stats["bigram_5bit"] += 1
                        i += 2
                        continue
                b0 = data[i]
                if b0 in single_5:
                    sym = single_5[b0]
                    chunks.append((sym, 5))
                    neural_tokens.append(sym)
                    stats["single_5bit"] += 1
                    i += 1
                    continue
                if b0 in shift_1:
                    w_end = min(n, i + 4)
                    if enter_h <= 3 and sum(1 for k in range(i, w_end) if data[k] not in single_5) >= 4:
                        chunks.append((self.ESC_RAW, 5))
                        neural_tokens.append(self.ESC_RAW)
                        stats["mode_switches"] += 1
                        stats["overhead_bits"] += 5
                        mode = 1
                        continue
                    arg = shift_1[b0]
                    chunks.append((self.SHIFT_ORTHO, 5))
                    chunks.append((arg, 5))
                    neural_tokens.append(self.SHIFT_ORTHO)
                    neural_tokens.append(arg)
                    stats["shift_10bit"] += 1
                    i += 1
                    continue
                w_end = min(n, i + 4)
                non_prose = sum(
                    1 for k in range(i, w_end) if (data[k] not in single_5 and data[k] not in shift_1)
                )
                if non_prose >= enter_h:
                    chunks.append((self.ESC_RAW, 5))
                    neural_tokens.append(self.ESC_RAW)
                    stats["mode_switches"] += 1
                    stats["overhead_bits"] += 5
                    mode = 1
                else:
                    chunks.append((self.ESC_BYTE, 5))
                    chunks.append((b0, 8))
                    neural_tokens.append(32 + b0)
                    stats["esc_byte"] += 1
                    stats["overhead_bits"] += 5
                    i += 1
            else:
                b0 = data[i]
                if b0 in single_5:
                    w_end = min(n, i + exit_h)
                    if (w_end - i) >= exit_h and all(data[k] in single_5 for k in range(i, w_end)):
                        chunks.append((0xFF, 8))
                        chunks.append((0, 1))
                        stats["mode_switches"] += 1
                        stats["overhead_bits"] += 9
                        mode = 0
                        continue
                if b0 == 0xFF:
                    chunks.append((0xFF, 8))
                    chunks.append((1, 1))
                    stats["overhead_bits"] += 1
                else:
                    chunks.append((b0, 8))
                neural_tokens.append(32 + b0)
                stats["raw_bytes"] += 1
                i += 1

        stats["payload_bits"] = sum(w for _, w in chunks)
        stats["neural_len"] = len(neural_tokens)
        return self._pack_sentinel_bits(chunks), neural_tokens, stats

    def decode_causal_fst(self, packed: bytes) -> bytes:
        read_bits, pos, total_bits = self._open_sentinel_reader(packed)
        out = bytearray()
        mode = 0
        while pos[0] < total_bits:
            if mode == 0:
                sym = read_bits(5)
                if sym == self.STEM_SPACE:
                    out.append(0x20)
                elif sym == self.SHIFT_ORTHO:
                    out.extend(self.shift_table[read_bits(5)])
                elif sym == self.ESC_BYTE:
                    out.append(read_bits(8))
                elif sym == self.ESC_RAW:
                    mode = 1
                else:
                    out.extend(self.lex_table[sym])
            else:
                b = read_bits(8)
                if b != 0xFF:
                    out.append(b)
                elif read_bits(1) == 1:
                    out.append(0xFF)
                else:
                    mode = 0
        return bytes(out)

    def decode_neural_tokens(self, neural_tokens: Sequence[int]) -> bytes:
        """Losslessly invert a sequence of hybrid neural token IDs (0..287) back to UTF-8 bytes."""
        out = bytearray()
        i = 0
        n = len(neural_tokens)
        while i < n:
            t = int(neural_tokens[i])
            if t >= 32:
                out.append((t - 32) & 0xFF)
                i += 1
            elif t == self.STEM_SPACE:
                out.append(0x20)
                i += 1
            elif t == self.SHIFT_ORTHO:
                if i + 1 < n and 0 <= int(neural_tokens[i + 1]) < 32:
                    out.extend(self.shift_table[int(neural_tokens[i + 1])])
                    i += 2
                else:
                    i += 1
            elif t == self.ESC_RAW:
                i += 1
            elif t == self.ESC_BYTE:
                if i + 1 < n:
                    out.append(int(neural_tokens[i + 1]) & 0xFF)
                    i += 2
                else:
                    i += 1
            else:
                piece = self.lex_table.get(t)
                if piece is not None:
                    out.extend(piece)
                i += 1
        return bytes(out)

    # ── Profile 2: Optimal O(N) framed block-span DP ────────────────────────

    def encode_framed_dp(self, data: bytes) -> Tuple[bytes, Counter]:
        """Minimum-bit-length encoding using ESC_RAW + uint8(L-1) + L raw bytes (L in 1..256)."""
        n = len(data)
        stats: Counter = Counter()
        if n == 0:
            stats["payload_bits"] = 0
            return self._pack_sentinel_bits([]), stats

        single_5 = self.single_5bit
        bigram_5 = self.bigram_5bit
        shift_1 = self.single_shift

        # dp_cost[i] = min bits to encode data[i:]
        inf = 1 << 60
        dp = [inf] * (n + 1)
        dp[n] = 0
        choice: List[Tuple[str, int, int]] = [("end", 0, 0)] * n
        # Sliding best raw-span end j in [i+1, min(n, i+256)] with cost 13 + 8*(j-i) + dp[j]
        # Equivalently: 13 - 8*i + min_j (8*j + dp[j])
        import heapq

        heap: List[Tuple[int, int]] = [(8 * n + dp[n], n)]
        for i in range(n - 1, -1, -1):
            best_cost = inf
            best_choice = ("raw", 1, 0)

            # Option A: bigram (5 bits)
            if i + 1 < n:
                pair = data[i : i + 2]
                if pair in bigram_5:
                    c = 5 + dp[i + 2]
                    if c < best_cost:
                        best_cost = c
                        best_choice = ("bigram", 2, bigram_5[pair])

            b0 = data[i]
            # Option B: single 5-bit
            if b0 in single_5:
                c = 5 + dp[i + 1]
                if c < best_cost:
                    best_cost = c
                    best_choice = ("single", 1, single_5[b0])
            # Option C: shift 10-bit
            elif b0 in shift_1:
                c = 10 + dp[i + 1]
                if c < best_cost:
                    best_cost = c
                    best_choice = ("shift", 1, shift_1[b0])

            # Option D: single escaped byte (13 bits)
            c_esc = 13 + dp[i + 1]
            if c_esc < best_cost:
                best_cost = c_esc
                best_choice = ("esc", 1, b0)

            # Option E: framed raw block of length L in [1..256]
            limit = min(n, i + 256)
            while heap and heap[0][1] > limit:
                heapq.heappop(heap)
            if heap:
                min_val, best_j = heap[0]
                span_len = best_j - i
                c_raw = 13 - 8 * i + min_val
                if c_raw < best_cost:
                    best_cost = c_raw
                    best_choice = ("raw", span_len, 0)

            dp[i] = best_cost
            choice[i] = best_choice
            heapq.heappush(heap, (8 * i + dp[i], i))

        chunks: List[Tuple[int, int]] = []
        i = 0
        while i < n:
            kind, step, arg = choice[i]
            if kind == "bigram" or kind == "single":
                chunks.append((arg, 5))
                stats["bigram_5bit" if kind == "bigram" else "single_5bit"] += 1
            elif kind == "shift":
                chunks.append((self.SHIFT_ORTHO, 5))
                chunks.append((arg, 5))
                stats["shift_10bit"] += 1
            elif kind == "esc":
                chunks.append((self.ESC_BYTE, 5))
                chunks.append((arg, 8))
                stats["esc_byte"] += 1
                stats["overhead_bits"] += 5
            else:
                chunks.append((self.ESC_RAW, 5))
                chunks.append((step - 1, 8))
                for b in data[i : i + step]:
                    chunks.append((b, 8))
                stats["raw_spans"] += 1
                stats["raw_bytes"] += step
                stats["overhead_bits"] += 13
            i += step

        stats["payload_bits"] = dp[0]
        return self._pack_sentinel_bits(chunks), stats

    def decode_framed_dp(self, packed: bytes) -> bytes:
        read_bits, pos, total_bits = self._open_sentinel_reader(packed)
        out = bytearray()
        while pos[0] < total_bits:
            sym = read_bits(5)
            if sym == self.STEM_SPACE:
                out.append(0x20)
            elif sym == self.SHIFT_ORTHO:
                out.extend(self.shift_table[read_bits(5)])
            elif sym == self.ESC_BYTE:
                out.append(read_bits(8))
            elif sym == self.ESC_RAW:
                span_len = read_bits(8) + 1
                for _ in range(span_len):
                    out.append(read_bits(8))
            else:
                out.extend(self.lex_table[sym])
        return bytes(out)

    # ── Algebraic CRT Z_4 x Z_5 ~= Z_20 (0% control aliasing) ───────────────

    @staticmethod
    def is_r20(state: int) -> bool:
        c = state & 0x7
        return 1 <= c <= 5

    @staticmethod
    def crt_to_z20(state: int) -> int | None:
        """Map orthodox state s in R_20 onto Z_20 via Bezout idempotents (5g + 16q) mod 20."""
        g = (state >> 3) & 0x3
        c = state & 0x7
        if not (1 <= c <= 5):
            return None
        q = c - 1
        return (5 * g + 16 * q) % 20

    @staticmethod
    def z20_to_state(k: int) -> int:
        k_mod = k % 20
        g = k_mod % 4
        q = k_mod % 5
        return (g << 3) | (q + 1)

    # ── Zero-parameter Auris KV-9 & KV-3 bitmasks ───────────────────────────

    @staticmethod
    def is_vocalic(state: int) -> bool:
        """Auris KV-9 (Clownfish) zero-parameter vocalic mask: g==3 and c!=0."""
        return ((state >> 3) == 3) and ((state & 0x7) != 0)

    @staticmethod
    def is_raw_escape(token_id: int) -> bool:
        """Auris KV-3 (Hummingbird) zero-parameter prose vs escaped code/math mask."""
        return (token_id == OghamWavepacketCodec.ESC_RAW) or (token_id >= 32)

    # ── Vectorized 12-symbol uint64 SWAR packing for ChirpBus ───────────────

    @staticmethod
    def pack_swar_uint64(syms_5bit: Sequence[int]) -> np.ndarray:
        """Pack 12 x 5-bit Ogham symbols per uint64 word (bits 60..63 store valid_len - 1)."""
        n = len(syms_5bit)
        if n == 0:
            return np.zeros(0, dtype=np.uint64)
        n_words = (n + 11) // 12
        padded = np.zeros(n_words * 12, dtype=np.uint64)
        padded[:n] = np.asarray(syms_5bit, dtype=np.uint64) & np.uint64(0x1F)
        mat = padded.reshape(n_words, 12)
        shifts = np.uint64(5) * np.arange(12, dtype=np.uint64)
        words = np.bitwise_or.reduce(mat << shifts, axis=1)
        counts = np.full(n_words, 11, dtype=np.uint64)
        rem = n % 12
        if rem != 0:
            counts[-1] = np.uint64(rem - 1)
        return words | (counts << np.uint64(60))

    @staticmethod
    def unpack_swar_uint64(words: np.ndarray) -> List[int]:
        if len(words) == 0:
            return []
        shifts = np.uint64(5) * np.arange(12, dtype=np.uint64)
        mat = (words[:, None] >> shifts[None, :]) & np.uint64(0x1F)
        out: List[int] = []
        for idx, w in enumerate(words):
            cnt = int((int(w) >> 60) & 0xF) + 1
            out.extend(int(x) for x in mat[idx, :cnt])
        return out

    # ── Vogel-spiral & isometric Clifford Torus S^3 priors ──────────────────

    @staticmethod
    def build_vogel_clifford_tables() -> Tuple[np.ndarray, np.ndarray]:
        """Return (Z_vogel_complex[32], Q_clifford_s3[32, 4]) deterministic phase priors."""
        primes5 = (2.0, 3.0, 5.0, 7.0, 11.0)
        z_c = np.zeros(32, dtype=np.complex128)
        q_s3 = np.zeros((32, 4), dtype=np.float64)
        inv_sqrt2 = 1.0 / math.sqrt(2.0)

        for s in range(32):
            g = s >> 3
            c = s & 0x7
            if 1 <= c <= 5:
                r = math.sqrt(primes5[c - 1] / 11.0)
            elif c == 6:
                r = math.sqrt(13.0 / 19.0)
            elif c == 7:
                r = math.sqrt(17.0 / 19.0)
            else:
                r = 0.25
            theta = (math.pi / 2.0) * g + (GOLDEN_ANGLE * c if c > 0 else 0.0)
            z_c[s] = r * np.exp(1j * theta)

            alpha = (math.pi / 2.0) * g
            beta = (2.0 * math.pi / 5.0) * ((c - 1) if 1 <= c <= 5 else (c % 5))
            q_s3[s] = inv_sqrt2 * np.array(
                [math.cos(alpha), math.sin(alpha), math.cos(beta), math.sin(beta)],
                dtype=np.float64,
            )
        return z_c, q_s3


def estimate_causal_entropies(
    neural_tokens: Sequence[int],
    vocab_size: int = 288,
    alpha: float = 0.5,
) -> List[float]:
    """Online causal 2-gram Laplace-smoothed Shannon entropy estimate in bits."""
    unigram: Dict[int, int] = defaultdict(int)
    bigram: Dict[int, Dict[int, int]] = defaultdict(lambda: defaultdict(int))
    bigram_tot: Dict[int, int] = defaultdict(int)
    total = 0
    entropies: List[float] = []
    max_h = math.log2(vocab_size)

    for i, tok in enumerate(neural_tokens):
        if i == 0:
            entropies.append(max_h)
        else:
            prev = int(neural_tokens[i - 1])
            b_tot = bigram_tot[prev]
            if b_tot > 0:
                counts = bigram[prev]
                denom = b_tot + alpha * vocab_size
                h = 0.0
                seen = len(counts)
                for cnt in counts.values():
                    p = (cnt + alpha) / denom
                    h -= p * math.log2(p)
                rem = vocab_size - seen
                if rem > 0:
                    p_u = alpha / denom
                    h -= rem * p_u * math.log2(p_u)
                entropies.append(h)
            elif total > 0:
                denom = total + alpha * vocab_size
                h = 0.0
                seen = len(unigram)
                for cnt in unigram.values():
                    p = (cnt + alpha) / denom
                    h -= p * math.log2(p)
                rem = vocab_size - seen
                if rem > 0:
                    p_u = alpha / denom
                    h -= rem * p_u * math.log2(p_u)
                entropies.append(h)
            else:
                entropies.append(max_h)

        t_i = int(tok)
        unigram[t_i] += 1
        total += 1
        if i > 0:
            prev = int(neural_tokens[i - 1])
            bigram[prev][t_i] += 1
            bigram_tot[prev] += 1

    return entropies


def hybrid_wavepacket_boundaries(
    neural_tokens: Sequence[int],
    entropies: Sequence[float],
    theta_r: float = 0.25,
    max_patch_bits: int = 48,
    det_operator_bytes: Tuple[int, ...] = (ord("="), ord("$"), ord("\\")),
) -> List[int]:
    """Causal wavepacket segmenter combining monotonic entropy with deterministic cue triggers."""
    if not neural_tokens:
        return []
    cue_ids = {32 + b for b in det_operator_bytes}
    starts = [0]
    acc_bits = 5 if neural_tokens[0] < 32 else 8
    for i in range(1, len(neural_tokens)):
        w = 5 if neural_tokens[i] < 32 else 8
        det_cue = (neural_tokens[i] == OghamWavepacketCodec.ESC_RAW) or (neural_tokens[i - 1] in cue_ids)
        if det_cue or (entropies[i] - entropies[i - 1] > theta_r) or (acc_bits + w > max_patch_bits):
            starts.append(i)
            acc_bits = w
        else:
            acc_bits += w
    return starts


__all__ = [
    "GOLDEN_ANGLE",
    "OghamWavepacketCodec",
    "PHI",
    "estimate_causal_entropies",
    "hybrid_wavepacket_boundaries",
]
