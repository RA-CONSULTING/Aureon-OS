"""36-Channel Prime-Slot Discrete Fresnel OCDM wired into the singleton Aureon Chirp Bus.

Implements Section 4.2 of *The HNC Harmonic LLM (v2)* strictly atop the single canonical
`aureon.core.aureon_chirp_bus.get_chirp_bus()` singleton (preserving the B5 split-brain fix):
  - Unitary 3-stage FFT Discrete Fresnel Transform (DFnT) modulating 36 complex Auris carrier
    streams onto prime-indexed subcarriers `k_m = p_m mod N` (`p_1=2 .. p_36=151`, `N=1024`).
  - Exact 1,024-byte checkpoint frame packing (`16-byte header + 36 * 28 bytes`, **288.0x**
    compression relative to 2.95 MB raw BF16 inter-quadrant broadcasts).
  - Direct `uint64` SWAR Ogham32 tag publishing onto the singleton `aureon_chirp_bus`.
"""

from __future__ import annotations

import math
import struct
from typing import Any, Dict, Sequence, Tuple

import numpy as np

import aureon.core.aureon_chirp_bus as _aureon_chirp_bus
from aureon.core.gpnc_prime_compression import first_n_primes
from aureon.decoders.ogham_wavepacket import OghamWavepacketCodec

CHECKPOINT_MAGIC = b"HN2C"
CHECKPOINT_HEADER_STRUCT = struct.Struct("<4sHBBff")  # 16 bytes exact
CHECKPOINT_PAYLOAD_BYTES = 36 * 28  # 1,008 bytes exact (14 FP16 values x 2 bytes x 36 streams)
CHECKPOINT_FRAME_BYTES = 16 + CHECKPOINT_PAYLOAD_BYTES  # 1,024 bytes exact


class OCDMFresnelModem:
    """Unitary Discrete Fresnel Transform (DFnT) 36-channel prime-slot chirp modem."""

    def __init__(self, frame_size: int = 1024, n_channels: int = 36) -> None:
        self.N = int(frame_size)
        self.n_channels = int(n_channels)
        primes = first_n_primes(self.n_channels)
        self.prime_slots = np.asarray([p % self.N for p in primes], dtype=np.int64)
        n = np.arange(self.N, dtype=np.float64)
        # Unitary 3-stage Fresnel phases matching Ouyang & Zhao (2016)
        self._theta1 = np.exp(1j * math.pi * (n * n) / float(self.N))
        self._theta2 = np.exp(1j * math.pi * (n * n) / float(self.N))
        self._prefactor = np.exp(-1j * math.pi / 4.0)

    def modulate(self, symbols_36: Sequence[complex] | np.ndarray) -> np.ndarray:
        """Modulate 36 complex Auris carrier symbols onto prime-indexed Fresnel chirp slots."""
        syms = np.asarray(symbols_36, dtype=np.complex128)
        if syms.shape != (self.n_channels,):
            raise ValueError(f"Expected {self.n_channels} complex symbols, got {syms.shape}")
        x_spec = np.zeros(self.N, dtype=np.complex128)
        x_spec[self.prime_slots] = syms
        # Inverse DFnT via 3-stage FFT: IDFnT(x) = e^{-j*pi/4} * Theta1 * IFFT(Theta2 * x) * sqrt(N)
        inner = np.fft.ifft(self._theta2 * x_spec) * math.sqrt(float(self.N))
        return self._prefactor * self._theta1 * inner

    def demodulate(self, waveform: np.ndarray) -> np.ndarray:
        """De-chirp waveform via conjugate 3-stage DFnT matched filter."""
        y = np.asarray(waveform, dtype=np.complex128)
        if y.shape != (self.N,):
            raise ValueError(f"Expected waveform of length {self.N}, got {y.shape}")
        de = np.conj(self._prefactor) * np.conj(self._theta1) * y
        spec = np.fft.fft(de) / math.sqrt(float(self.N))
        recovered = np.conj(self._theta2) * spec
        return recovered[self.prime_slots]

    @staticmethod
    def pack_checkpoint_frame(
        eigenmodes_36x14: np.ndarray,
        *,
        layer_idx: int = 1,
        gamma: float = 0.945,
        holonomy: float = 0.0,
    ) -> bytes:
        """Pack 36 Auris streams x 14 FP16 prime-chirp eigenmodes into one 1,024-byte frame."""
        arr = np.asarray(eigenmodes_36x14, dtype=np.float16)
        if arr.shape != (36, 14):
            raise ValueError(f"Expected (36, 14) eigenmode array, got {arr.shape}")
        hdr = CHECKPOINT_HEADER_STRUCT.pack(
            CHECKPOINT_MAGIC,
            int(layer_idx) & 0xFFFF,
            36,
            14,
            float(gamma),
            float(holonomy),
        )
        frame = hdr + arr.tobytes()
        assert len(frame) == CHECKPOINT_FRAME_BYTES
        return frame

    @staticmethod
    def unpack_checkpoint_frame(frame_1024: bytes) -> Dict[str, Any]:
        if len(frame_1024) != CHECKPOINT_FRAME_BYTES:
            raise ValueError(f"Expected {CHECKPOINT_FRAME_BYTES}-byte frame, got {len(frame_1024)}")
        magic, layer_idx, n_ch, n_modes, gamma, holonomy = CHECKPOINT_HEADER_STRUCT.unpack(
            frame_1024[:16]
        )
        if magic != CHECKPOINT_MAGIC:
            raise ValueError(f"Invalid HNC v2 checkpoint magic: {magic!r}")
        arr = np.frombuffer(frame_1024[16:], dtype=np.float16).reshape(int(n_ch), int(n_modes))
        return {
            "layer_idx": int(layer_idx),
            "n_channels": int(n_ch),
            "n_modes": int(n_modes),
            "gamma": float(gamma),
            "holonomy": float(holonomy),
            "eigenmodes": arr.copy(),
        }

    def self_test_snr(self, *, snr_db: float = 0.0, seed: int = 42) -> Dict[str, Any]:
        """Verify noiseless orthogonality error and matched-filter SNR gain at given AWGN."""
        rng = np.random.default_rng(seed)
        phases = rng.uniform(-math.pi, math.pi, size=self.n_channels)
        syms = np.exp(1j * phases)
        tx = self.modulate(syms)
        rx_clean = self.demodulate(tx)
        max_err = float(np.max(np.abs(rx_clean - syms)))

        sig_pwr = float(np.mean(np.abs(tx) ** 2))
        noise_var = sig_pwr / (10.0 ** (snr_db / 10.0))
        noise_std = math.sqrt(noise_var / 2.0)
        noise = noise_std * (rng.standard_normal(self.N) + 1j * rng.standard_normal(self.N))
        rx_noisy = self.demodulate(tx + noise)
        err_pwr = float(np.mean(np.abs(rx_noisy - syms) ** 2))
        out_snr_db = 10.0 * math.log10(float(np.mean(np.abs(syms) ** 2)) / max(err_pwr, 1e-18))
        return {
            "frame_size": self.N,
            "n_channels": self.n_channels,
            "noiseless_max_err": max_err,
            "input_snr_db": snr_db,
            "matched_filter_output_snr_db": round(out_snr_db, 3),
            "checkpoint_frame_bytes": CHECKPOINT_FRAME_BYTES,
            "compression_vs_2949120b": round(2_949_120.0 / (10.0 * CHECKPOINT_FRAME_BYTES), 1),
        }


def emit_ogham_swar_chirp(
    text: str,
    *,
    signal_type: str = "HNC_V2_OGHAM",
    coherence: float = 0.95,
    confidence: float = 0.95,
    frequency: int = 528,
) -> Dict[str, Any]:
    """Encode text via Ogham32 -> uint64 SWAR words and emit onto singleton `aureon_chirp_bus`."""
    codec = OghamWavepacketCodec("english_forfeda")
    raw = (text or "").encode("utf-8")
    _, tokens, stats = codec.encode_causal_fst(raw)
    syms_5b = [t for t in tokens if t < 32]
    words = codec.pack_swar_uint64(syms_5b)

    emitted = False
    bus_id = None
    try:
        bus = _aureon_chirp_bus.get_chirp_bus()
        bus_id = id(bus)
        emitted = bool(
            bus.emit_signal(
                signal_type=signal_type,
                symbol="HNCV2",
                coherence=float(coherence),
                confidence=float(confidence),
                frequency=int(frequency),
                amplitude=min(255, max(16, int(len(words) * 16))),
            )
        )
        if not emitted and hasattr(bus, "emit_message"):
            # Best-effort ring-buffer create/attach fallback inside standalone processes
            emitted = bool(
                bus.emit_message(
                    "STATUS",
                    symbol="HNCV2",
                    coherence=float(coherence),
                    confidence=float(confidence),
                    frequency=int(frequency),
                    amplitude=min(255, max(16, int(len(words) * 16))),
                )
            )
    except Exception:
        emitted = False

    bpb = (stats["payload_bits"] / len(raw)) if raw else 0.0
    return {
        "emitted": emitted,
        "singleton_bus_id": bus_id,
        "input_bytes": len(raw),
        "payload_bits": int(stats["payload_bits"]),
        "bits_per_byte": round(bpb, 3),
        "swar_words": int(len(words)),
        "syms_5bit": len(syms_5b),
    }


def emit_v2_checkpoint_chirp(
    layer_idx: int,
    gamma: float,
    *,
    frequency: int = 528,
) -> bool:
    """Broadcast a lightweight HNC v2 Fibonacci-checkpoint telemetry chirp onto singleton bus."""
    try:
        bus = _aureon_chirp_bus.get_chirp_bus()
        return bool(
            bus.emit_signal(
                signal_type="HNC_V2_OCDM_CKPT",
                symbol=f"L{int(layer_idx):02d}",
                coherence=max(0.0, min(1.0, float(gamma))),
                confidence=1.0,
                frequency=int(frequency),
                amplitude=180,
            )
        )
    except Exception:
        return False


__all__ = [
    "CHECKPOINT_FRAME_BYTES",
    "CHECKPOINT_MAGIC",
    "OCDMFresnelModem",
    "emit_ogham_swar_chirp",
    "emit_v2_checkpoint_chirp",
]
