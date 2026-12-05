"""
The Wave Relay — every thought travels the wave system.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

How all thoughts are processed in the wave system:

1. **Carrier.** Every thought published on the ThoughtBus is tapped (one ``"*"``
   subscription) and encoded as a wave carrier:
   - frequency: the topic family's band on the Solfeggio plan already used by
     ``aureon.core.aureon_lattice`` (396 … 963 Hz), plus a family channel
     (16 channels, 0.6 Hz apart, so a band spans 9 Hz);
   - amplitude: vitality. 1.0 for vital thoughts (alerts, errors, concerns,
     recalibration, risk, execution, the field pulse, metacognition and the wave
     swarm), 0.5 normal, 0.25 for ``priority: low``;
   - coherence: the organism's blended field Γ at that moment (refreshed at most
     once a second), so every thought carries the wave state it was thought in.
2. **Receiver nodes.** A bank of tuned receivers, one per band plus a broadband
   vital monitor, picks each carrier up by resonance:
   ``strength = amplitude / (1 + ((f − f0) / bandwidth)²)``. A receiver picks up
   when strength ≥ its threshold. Bands are spaced so that neighbours never cross
   talk (worst case 0.12 < 0.25). Organs add their own receivers with
   ``add_receiver``, either with a handler or by draining the receiver's inbox.
3. **Baton relay.** The baton passes along the receivers that picked the thought
   up, strongest first, so each receiver hands to the next. Vital handoffs are
   written to the existing baton relay log (``state/baton_relay.jsonl``, the file
   ``baton_relay_monitor`` and ``baton_trace_viewer`` read), throttled to
   AUREON_WAVE_BATON_PER_S (default 50) per second, with the rest counted.
4. **Chirp bus.** Every vital thought is condensed to an 8-byte chirp (type,
   direction UP, Γ, confidence, family symbol, carrier Hz, amplitude) on the
   shared-memory chirp bus. A chirp pump thread (every AUREON_CHIRP_PUMP_MS,
   default 5 ms) reads each new chirp, from any process, hands it to in-process
   chirp handlers, and then advances the ring's shared read index.

   Before this module, nothing in Aureon-OS read that ring, so it filled after
   511 chirps and every later emit was undelivered. ``ChirpListener`` gives any
   process its own cursor, so every process can hear every chirp without
   stealing it from the others.

The wave layer runs alongside the ThoughtBus's own topic delivery and never
replaces or reorders it. A thought's content stays on the bus. A chirp is only
the signal that it happened, and its 8-bit symbol can collide by design.

Opt-out: AUREON_WAVE_RELAY=0.

Gary Leckey · Aureon Institute
"""

from __future__ import annotations

import logging
import os
import threading
import time
import zlib
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable

logger = logging.getLogger("aureon.swarm.wave_relay")

__all__ = ["BANDS", "CarrierWave", "ReceiverNode", "WaveRelay", "ChirpListener", "encode_carrier",
           "install_wave_relay", "get_wave_relay", "read_latest_relay_status", "STATUS_TRACE"]

#: band plan: Solfeggio carriers (aureon.core.aureon_lattice.SOLFEGGIO) → organ families
BANDS: dict[str, tuple[float, tuple[str, ...]]] = {
    "UT": (396.0, ("risk", "system", "validation", "alert", "error", "safety", "guard")),
    "RE": (417.0, ("execution", "orca", "opportunity", "miner", "order", "trade", "harvest")),
    "MI": (528.0, ("symbolic", "hnc", "harmonic", "love", "auris", "lattice", "phi_bridge", "wave")),
    "FA": (639.0, ("mycelium", "bridge", "hive", "chain", "human", "persona", "mirror", "baton")),
    "SOL": (741.0, ("market", "probability", "timeline", "intelligence", "research", "stargate",
                    "planet", "rising_star")),
    "LA": (852.0, ("meta", "metacognition", "queen", "goal", "organism", "organ", "skill", "task")),
    "SI": (963.0, ("vault", "accounting", "memory", "standing", "pillar", "runtime")),
}
BAND_ORDER = tuple(BANDS)
CHANNELS = 16
CHANNEL_SPACING_HZ = 0.6
BAND_SPAN_HZ = (CHANNELS - 1) * CHANNEL_SPACING_HZ          # 9 Hz
BAND_RECEIVER_BW_HZ = 6.0
PICKUP_THRESHOLD = 0.25
VITAL_MONITOR = ("vital_monitor", 680.0, 2000.0, 0.9)    # broadband, hears only amplitude 1.0

_FAMILY_TO_BAND = {fam: b for b, (_, fams) in BANDS.items() for fam in fams}
_VITAL_WORDS = frozenset(("alert", "error", "errors", "recalibrate", "concern", "concerns", "halt", "kill",
                          "critical", "emergency", "veto", "breach"))
_ALERT_WORDS = _VITAL_WORDS
_VITAL_FAMILIES = {"risk", "execution", "metacognition"}
_VITAL_PREFIXES = ("symbolic.life.pulse", "hnc.wave_swarm.", "meta.", "queen.decision")
_SKIP_PREFIXES = ("wave.relay.",)
STATUS_TRACE = "wave_relay_status"
_MAX_DEPTH = 8


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


# ── carrier encoding ────────────────────────────────────────────────────────
@dataclass(frozen=True)
class CarrierWave:
    topic: str
    family: str
    band: str
    frequency: float
    amplitude: float
    coherence: float | None
    confidence: float
    vital: bool


_carrier_cache: dict[str, tuple[str, str, float]] = {}


def _family_band_freq(topic: str) -> tuple[str, str, float]:
    fam = (topic or "thought").split(".", 1)[0].lower()
    hit = _carrier_cache.get(fam)
    if hit is None:
        h = zlib.crc32(fam.encode("utf-8"))
        band = _FAMILY_TO_BAND.get(fam) or BAND_ORDER[h % len(BAND_ORDER)]
        freq = BANDS[band][0] + (h % CHANNELS) * CHANNEL_SPACING_HZ
        hit = _carrier_cache[fam] = (fam, band, freq)
    return hit


def _words(topic: str) -> set[str]:
    """Whole words of a topic ("risk.alert_raised" → {risk, alert, raised}); no substrings."""
    return set(topic.lower().replace("_", ".").replace("-", ".").split("."))


def _is_vital(topic: str, family: str, payload: dict) -> bool:
    t = topic.lower()
    if family in _VITAL_FAMILIES or t.startswith(_VITAL_PREFIXES):
        return True
    if _words(t) & _VITAL_WORDS:
        return True
    pr = str(payload.get("priority", "")).lower() if isinstance(payload, dict) else ""
    return pr in ("critical", "high", "vital")


def _confidence(payload: Any) -> float:
    if not isinstance(payload, dict):
        return 0.5
    c = payload.get("confidence")
    if isinstance(c, (int, float)) and 0.0 <= c <= 1.0:
        return float(c)
    return {"real_derived": 1.0, "real": 1.0, "cached_real": 0.8, "no_data": 0.0}.get(
        str(payload.get("truth_status", "")), 0.5)


def encode_carrier(topic: str, payload: Any = None, coherence: float | None = None) -> CarrierWave:
    """Encode one thought as a carrier wave. Pure and deterministic."""
    payload = payload if isinstance(payload, dict) else {}
    fam, band, freq = _family_band_freq(topic)
    vital = _is_vital(topic, fam, payload)
    low = str(payload.get("priority", "")).lower() == "low"
    amp = 1.0 if vital else (0.25 if low else 0.5)
    return CarrierWave(topic, fam, band, freq, amp, coherence, _confidence(payload), vital)


# ── receiver nodes ──────────────────────────────────────────────────────────
@dataclass
class ReceiverNode:
    """A tuned receiver. Picks up carriers that resonate with it."""

    name: str
    f0: float
    bandwidth: float
    threshold: float = PICKUP_THRESHOLD
    handler: Callable[[Any, CarrierWave, float], None] | None = None
    inbox: deque = field(default_factory=lambda: deque(maxlen=256))
    picked: int = 0
    handler_errors: int = 0

    def response(self, f: float) -> float:
        return 1.0 / (1.0 + ((f - self.f0) / self.bandwidth) ** 2)

    def strength(self, c: CarrierWave) -> float:
        return c.amplitude * self.response(c.frequency)

    def drain(self) -> list[tuple[Any, CarrierWave, float]]:
        out = list(self.inbox)
        self.inbox.clear()
        return out


def default_receivers() -> list[ReceiverNode]:
    rs = [ReceiverNode(f"band_{b}", BANDS[b][0] + BAND_SPAN_HZ / 2, BAND_RECEIVER_BW_HZ) for b in BAND_ORDER]
    n, f0, bw, thr = VITAL_MONITOR
    rs.append(ReceiverNode(n, f0, bw, thr))
    return rs


# ── chirp broadcast listener (private cursor) ───────────────────────────────
class ChirpListener:
    """Hears every chirp on a ring without consuming it (its own cursor).

    Any number of listeners, in any process, each see every chirp. Only the
    pump advances the ring's shared read index. A listener that falls more than
    a full ring (511 chirps) behind the writers loses the overwritten chirps.
    """

    def __init__(self, ring: Any, from_start: bool = False) -> None:
        self.ring = ring
        self._size = ring.slots * 8
        self.cursor = 0 if from_start else (ring._write_idx() if ring._initialized else 0)
        self.heard = 0

    def poll(self, limit: int = 4096) -> list[Any]:
        from aureon.core.aureon_chirp_bus import HEADER_SIZE, ChirpPacket

        r = self.ring
        if not getattr(r, "_initialized", False) or r.buf is None:
            return []
        w = r._write_idx()
        out = []
        while self.cursor != w and len(out) < limit:
            off = HEADER_SIZE + self.cursor
            try:
                out.append(ChirpPacket.from_bytes(bytes(r.buf[off:off + 8])))
            except ValueError:
                pass
            self.cursor = (self.cursor + 8) % self._size
        self.heard += len(out)
        return out


# ── the relay ───────────────────────────────────────────────────────────────
class WaveRelay:
    """Taps every thought; receivers pick up; baton relays; vital thoughts chirp."""

    def __init__(self, bus: Any = None, chirp_bus: Any = None, receivers: list[ReceiverNode] | None = None,
                 baton_per_s: float | None = None) -> None:
        self.bus = bus
        self.chirp_bus = chirp_bus
        self.receivers: list[ReceiverNode] = receivers if receivers is not None else default_receivers()
        self.baton_per_s = baton_per_s if baton_per_s is not None else _env_float("AUREON_WAVE_BATON_PER_S", 50)
        self._lock = threading.Lock()
        self._local = threading.local()
        self._field: tuple[float, float | None] = (0.0, None)
        self._baton_window: tuple[int, int] = (0, 0)
        self._lat_us: deque[float] = deque(maxlen=4096)
        self._chirp_handlers: list[Callable[[Any], None]] = []
        self._pump_thread: threading.Thread | None = None
        self._pump_stop = threading.Event()
        self._pump_listener: ChirpListener | None = None
        self.recent_chirps: deque = deque(maxlen=256)
        self.stats: dict[str, Any] = {
            "tapped": 0, "picked_up": 0, "unheard": 0, "vital": 0, "chirped": 0, "chirp_undelivered": 0,
            "baton_handoffs": 0, "baton_logged": 0, "baton_suppressed": 0, "depth_capped": 0,
            "chirps_heard": 0, "chirps_by_type": {}, "by_band": {b: 0 for b in BAND_ORDER},
        }
        self._installed = False

    # receivers ---------------------------------------------------------------
    def add_receiver(self, name: str, f0: float, bandwidth: float, threshold: float = PICKUP_THRESHOLD,
                     handler: Callable | None = None) -> ReceiverNode:
        node = ReceiverNode(name, f0, bandwidth, threshold, handler)
        with self._lock:
            self.receivers = [r for r in self.receivers if r.name != name] + [node]
        return node

    def receiver(self, name: str) -> ReceiverNode | None:
        return next((r for r in self.receivers if r.name == name), None)

    def tune_to(self, topic_family: str) -> tuple[float, float]:
        """(f0, bandwidth) that hears exactly one topic family's channel."""
        _, _, f = _family_band_freq(topic_family)
        return f, CHANNEL_SPACING_HZ / 4

    # field coherence -------------------------------------------------------------
    def _coherence(self) -> float | None:
        ts, g = self._field
        now = time.monotonic()
        if now - ts < 1.0:
            return g
        self._field = (now, g)          # claim the refresh before reading (no reentry)
        try:
            from aureon.core.hnc_field import blend_field

            bf = blend_field(self.bus)
            g = bf.coherence_gamma if bf.available else None
        except Exception:  # noqa: BLE001
            g = None
        self._field = (now, g)
        return g

    # the tap (called for every thought) --------------------------------------------
    def tap(self, thought: Any) -> None:
        t0 = time.perf_counter()
        topic = str(getattr(thought, "topic", "") or "")
        if topic.startswith(_SKIP_PREFIXES):
            return
        depth = getattr(self._local, "depth", 0)
        if depth >= _MAX_DEPTH:
            with self._lock:
                self.stats["tapped"] += 1
                self.stats["depth_capped"] += 1
            return
        self._local.depth = depth + 1
        try:
            payload = getattr(thought, "payload", None)
            c = encode_carrier(topic, payload, self._coherence())
            hits = [(r.strength(c), r) for r in self.receivers]
            hits = sorted(((s, r) for s, r in hits if s >= r.threshold), key=lambda x: -x[0])
            with self._lock:
                st = self.stats
                st["tapped"] += 1
                st["by_band"][c.band] += 1
                if hits:
                    st["picked_up"] += 1
                else:
                    st["unheard"] += 1
                if c.vital:
                    st["vital"] += 1
                st["baton_handoffs"] += max(0, len(hits) - 1)
            prev = "thought_bus"
            for s, r in hits:                               # the baton, strongest first
                r.picked += 1
                r.inbox.append((thought, c, s))
                if r.handler is not None:
                    try:
                        r.handler(thought, c, s)
                    except Exception:  # noqa: BLE001 — a receiver fault never breaks the relay
                        r.handler_errors += 1
                if c.vital:
                    self._log_handoff(prev, r.name, thought, c, s)
                prev = r.name
            if c.vital:
                self._chirp(c)
        finally:
            self._local.depth = depth
            self._lat_us.append((time.perf_counter() - t0) * 1e6)

    def _log_handoff(self, frm: str, to: str, thought: Any, c: CarrierWave, s: float) -> None:
        sec = int(time.time())
        with self._lock:
            w_sec, n = self._baton_window
            if w_sec != sec:
                w_sec, n = sec, 0
            if n >= self.baton_per_s:
                self.stats["baton_suppressed"] += 1
                self._baton_window = (w_sec, n)
                return
            self._baton_window = (w_sec, n + 1)
            self.stats["baton_logged"] += 1
        try:
            from aureon.core import aureon_baton_link as bl

            bl._log_baton_event({"type": "handoff", "relay": "wave", "from_system": frm, "to_system": to,
                                 "topic": c.topic, "thought_id": getattr(thought, "id", None),
                                 "carrier_hz": round(c.frequency, 2), "band": c.band,
                                 "strength": round(s, 3), "coherence": c.coherence, "ts": time.time()})
        except Exception:  # noqa: BLE001
            pass

    def _chirp(self, c: CarrierWave) -> None:
        cb = self.chirp_bus
        if cb is None:
            with self._lock:
                self.stats["chirp_undelivered"] += 1
            return
        try:
            from aureon.core.aureon_chirp_bus import ChirpDirection, ChirpPacket, ChirpType, _timestamp_bucket, get_symbol_id

            words = _words(c.topic)
            if words & _ALERT_WORDS or c.family == "risk":
                kind = ChirpType.ALERT
            elif c.family == "execution":
                kind = ChirpType.EXECUTE
            elif words & {"outcome", "result", "fill"}:
                kind = ChirpType.OUTCOME
            else:
                kind = ChirpType.STATUS
            ok = cb.emit(ChirpPacket(kind, ChirpDirection.UP,
                                     coherence=c.coherence if c.coherence is not None else 0.0,
                                     confidence=c.confidence, symbol_id=get_symbol_id(c.family),
                                     frequency=int(round(c.frequency)), amplitude=int(round(c.amplitude * 255)),
                                     timestamp_bucket=_timestamp_bucket()))
        except Exception:  # noqa: BLE001
            ok = False
        with self._lock:
            self.stats["chirped" if ok else "chirp_undelivered"] += 1

    # chirp pump (keeps the ring flowing, hears every process) --------------------
    def on_chirp(self, handler: Callable[[Any], None]) -> None:
        self._chirp_handlers.append(handler)

    def pump_once(self) -> int:
        """Hear every new chirp, hand it on, then free the ring for writers."""
        ring = getattr(self.chirp_bus, "ring", None)
        if ring is None or not getattr(ring, "_initialized", False):
            return 0
        if self._pump_listener is None:
            self._pump_listener = ChirpListener(ring, from_start=True)
            self._pump_listener.cursor = ring._read_idx()
        pkts = self._pump_listener.poll()
        if pkts:
            ring._set_read_idx(self._pump_listener.cursor)     # shared read index catches up
            with self._lock:
                self.stats["chirps_heard"] += len(pkts)
                by = self.stats["chirps_by_type"]
                for p in pkts:
                    k = p.message_type.name
                    by[k] = by.get(k, 0) + 1
            self.recent_chirps.extend(pkts)
            for h in list(self._chirp_handlers):
                for p in pkts:
                    try:
                        h(p)
                    except Exception:  # noqa: BLE001
                        pass
        return len(pkts)

    def start_pump(self, interval_ms: float | None = None) -> None:
        if self._pump_thread is not None and self._pump_thread.is_alive():
            return
        iv = (interval_ms if interval_ms is not None else _env_float("AUREON_CHIRP_PUMP_MS", 5.0)) / 1000.0
        self._pump_stop.clear()

        def _loop() -> None:
            while not self._pump_stop.is_set():
                try:
                    self.pump_once()
                except Exception:  # noqa: BLE001
                    pass
                self._pump_stop.wait(iv)

        self._pump_thread = threading.Thread(target=_loop, name="aureon-chirp-pump", daemon=True)
        self._pump_thread.start()

    def stop_pump(self) -> None:
        self._pump_stop.set()
        if self._pump_thread is not None:
            self._pump_thread.join(timeout=1.0)
        self._pump_thread = None

    # install / status ----------------------------------------------------------------
    def install(self) -> WaveRelay:
        if self._installed or self.bus is None:
            return self
        self.bus.subscribe("*", self.tap)
        self._installed = True
        try:
            from aureon.core.aureon_baton_link import relay_state

            relay_state("aureon.swarm.wave_relay", "building",
                        {"wave_relay": "installed", "receivers": [r.name for r in self.receivers]})
        except Exception:  # noqa: BLE001
            pass
        return self

    def status(self) -> dict[str, Any]:
        with self._lock:
            st = {k: (dict(v) if isinstance(v, dict) else v) for k, v in self.stats.items()}
            lat = sorted(self._lat_us)
        vital = st["vital"]
        st.update({
            "available": st["tapped"] > 0,
            "truth_status": "real_derived" if st["tapped"] else "no_data",
            "installed": self._installed,
            "chirp_bus": "online" if getattr(getattr(self.chirp_bus, "ring", None), "_initialized", False) else "offline",
            "pump_running": bool(self._pump_thread and self._pump_thread.is_alive()),
            "vital_chirp_delivery": round(st["chirped"] / vital, 4) if vital else None,
            "tap_us_p50": round(lat[len(lat) // 2], 1) if lat else None,
            "tap_us_p99": round(lat[int(len(lat) * 0.99)], 1) if lat else None,
            "field_coherence": self._field[1],
            "receivers": [{"name": r.name, "f0": round(r.f0, 2), "bandwidth": r.bandwidth, "picked": r.picked,
                           "inbox": len(r.inbox), "handler_errors": r.handler_errors} for r in self.receivers],
            "ts": time.time(),
        })
        return st

    def publish_status(self) -> dict[str, Any]:
        """One status row to the cross-process trace (the breath calls this)."""
        row = self.status()
        try:
            from aureon.core.bus_trace import append_trace

            append_trace(STATUS_TRACE, row)
        except Exception as exc:  # noqa: BLE001
            logger.debug("wave relay status trace skipped: %s", exc)
        return row


def read_latest_relay_status(max_age_s: float = 3600.0) -> dict[str, Any] | None:
    try:
        from aureon.core.bus_trace import read_trace_latest

        row = read_trace_latest(STATUS_TRACE)
    except Exception:  # noqa: BLE001
        return None
    if not row or not isinstance(row.get("ts"), (int, float)) or time.time() - row["ts"] > max_age_s:
        return None
    return row


_relay: WaveRelay | None = None


def install_wave_relay(bus: Any = None, chirp_bus: Any = None, start_pump: bool = True) -> WaveRelay | None:
    """Install the process's wave relay on the ThoughtBus (idempotent, guarded)."""
    global _relay
    if os.environ.get("AUREON_WAVE_RELAY", "1") == "0":
        return None
    if bus is None:
        from aureon.core.aureon_thought_bus import get_thought_bus

        bus = get_thought_bus()
    if _relay is not None:
        if _relay.bus is bus:
            return _relay
        _relay.stop_pump()                                  # the bus was replaced: follow it
        try:
            bus_old = _relay.bus
            if hasattr(bus_old, "unsubscribe"):
                bus_old.unsubscribe("*", _relay.tap)
        except Exception:  # noqa: BLE001
            pass
        chirp_bus = chirp_bus or _relay.chirp_bus
        _relay = None
    if chirp_bus is None:
        try:
            from aureon.core.aureon_chirp_bus import get_chirp_bus

            chirp_bus = get_chirp_bus()
        except Exception:  # noqa: BLE001
            chirp_bus = None
    _relay = WaveRelay(bus=bus, chirp_bus=chirp_bus).install()
    if start_pump:
        _relay.start_pump()
    return _relay


def get_wave_relay() -> WaveRelay:
    """The process's relay (an uninstalled, empty one if none is installed yet)."""
    return _relay if _relay is not None else WaveRelay()
