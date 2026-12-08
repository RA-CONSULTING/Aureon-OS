from __future__ import annotations

import logging
import math
import time
from collections import deque
from dataclasses import asdict, dataclass
from typing import Any, Callable

PHI = (1.0 + math.sqrt(5.0)) / 2.0
HORIZON_SEC = 20.0
FLAT_BAND_BPS = 1.5
BRIER_NULL = 2.0 / 3.0  # 3-class uniform no-skill Brier baseline (0.6667)


@dataclass(frozen=True)
class HydroTradingSignal:
    symbol: str
    timestamp: float
    btc_mid_usd: float
    # 20s Microstructure Probability Map
    p_up_20s: float
    p_flat_20s: float
    p_down_20s: float
    # Live Out-of-Sample Calibration & Kelly Scaling
    rolling_brier_20s: float
    calibration_skill: float
    kelly_gamma_scale: float
    # Macro Layer 1-4 Hydrodynamic State
    macro_flow_velocity: float
    macro_stress_scalar: float
    qgita_ftcp_active: bool
    poisson_z_score: float
    surge_window_rho: float
    # Direct Trading Gates for Nexus / Queen / Unified Margin Trader
    phantom_veto: bool
    recommended_action: str  # "ENTER_LONG" | "ENTER_SHORT" | "HOLD_WAIT"


@dataclass
class _Pending20s:
    ts: float
    price: float
    feats: tuple[float, float, float]
    p_up: float
    p_flat: float
    p_down: float


class AureonBTCHydroScanner:
    """
    Scanner(528) organ coupling 10-min BTC macro flow valve + 20s order-flow
    probability map into ThoughtBus, Probability Nexus, Kelly Trader, and Unified Margin Trader.
    """

    ORGAN_NAME = "btc_hydro_scanner"
    FREQUENCY_HZ = 528

    def __init__(
        self,
        thought_bus: Any | None = None,
        symbol: str = "BTC/USDT",
        mu: float = 0.82,
        lr: float = 0.08,
    ) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.symbol = symbol
        self.thought_bus = thought_bus
        self.mu = mu
        self.lr = lr

        # HNC SPGD adaptive weights: [orderbook_imbalance, taker_flow_5s, mid_curvature]
        self.weights = [0.65, 0.85, 0.30]
        self.velocity = [0.0, 0.0, 0.0]

        self.mid_price = 0.0
        self.obi = 0.0
        self.trades: deque[tuple[float, float]] = deque()
        self.mid_series: deque[float] = deque(maxlen=60)
        self.pending: deque[_Pending20s] = deque()
        self.brier_window: deque[float] = deque(maxlen=200)

        # Latest 10-minute macro valve snapshot (updated every 30s from mempool.space)
        self.macro_v_flow = 1.0
        self.macro_stress = 0.0
        self.macro_diff_pct = 0.0
        self.qgita_ftcp = False
        self.poisson_z = 0.0
        self.macro_coherence_r = 0.5

        if self.thought_bus is not None:
            self.logger.info("   Wired to ThoughtBus (topic=scanner.btc.hydro)")

    def update_macro_valve(
        self,
        block_deltas_sec: list[float],
        mempool_vsize_mb: float,
        difficulty_change_pct: float,
        miner_cost_usd: float = 62862.0,
    ) -> None:
        """Ingests Layer 1-2 macro block/mempool/difficulty telemetry."""
        if not block_deltas_sec:
            return
        mean_dt = sum(block_deltas_sec) / len(block_deltas_sec)
        self.macro_v_flow = 600.0 / max(mean_dt, 1.0)
        self.macro_diff_pct = difficulty_change_pct
        self.poisson_z = (mean_dt - 600.0) / (600.0 / math.sqrt(len(block_deltas_sec)))

        margin_gap = max(0.0, 1.0 - (self.mid_price / miner_cost_usd)) if self.mid_price > 0 else 0.0
        stress_series = [
            0.40 * ((dt - 600.0) / 600.0)
            + 0.25 * min(2.0, mempool_vsize_mb / 150.0)
            + 0.35 * (margin_gap + max(0.0, -difficulty_change_pct / 20.0))
            for dt in block_deltas_sec
        ]
        self.macro_stress = stress_series[-1]

        # QGITA curvature + phi interval check
        if len(stress_series) >= 5:
            curv = [
                abs(stress_series[i + 1] - 2.0 * stress_series[i] + stress_series[i - 1])
                for i in range(1, len(stress_series) - 1)
            ]
            avg_k = sum(curv) / len(curv)
            spikes = [i for i, k in enumerate(curv) if k >= 1.5 * avg_k]
            if len(spikes) >= 3 and spikes[-1] == len(curv) - 1:
                dt1, dt2 = spikes[-2] - spikes[-3], spikes[-1] - spikes[-2]
                if dt1 > 0 and dt2 > 0:
                    r = dt2 / dt1
                    self.qgita_ftcp = abs(r - PHI) <= 0.30 or abs((1.0 / r) - PHI) <= 0.30
            else:
                self.qgita_ftcp = False

    def ingest_book_ticker(self, bid_p: float, bid_q: float, ask_p: float, ask_q: float) -> None:
        self.mid_price = 0.5 * (bid_p + ask_p)
        denom = bid_q + ask_q
        self.obi = (bid_q - ask_q) / denom if denom > 0 else 0.0

    def ingest_agg_trade(self, price: float, qty: float, buyer_is_maker: bool, now: float | None = None) -> None:
        ts = now if now is not None else time.time()
        sign = -1.0 if buyer_is_maker else 1.0
        self.trades.append((ts, sign * price * qty))
        self.mid_price = price

    def _grade_matured_forecasts(self, now: float) -> None:
        while self.pending and (now - self.pending[0].ts) >= HORIZON_SEC:
            fc = self.pending.popleft()
            ret_bps = ((self.mid_price - fc.price) / fc.price) * 10000.0
            y_up = 1.0 if ret_bps > FLAT_BAND_BPS else 0.0
            y_dn = 1.0 if ret_bps < -FLAT_BAND_BPS else 0.0
            y_fl = 1.0 - y_up - y_dn

            brier = (fc.p_up - y_up) ** 2 + (fc.p_flat - y_fl) ** 2 + (fc.p_down - y_dn) ** 2
            self.brier_window.append(brier)

            # Online HNC momentum update against realized +20s signed outcome
            err = (y_up - y_dn) - (fc.p_up - fc.p_down)
            for i in range(3):
                self.velocity[i] = self.mu * self.velocity[i] + self.lr * err * fc.feats[i]
                self.weights[i] = max(-3.0, min(3.0, self.weights[i] + self.velocity[i]))

    def tick_1s(
        self,
        now: float | None = None,
        nexus_callback: Callable[[dict[str, Any]], None] | None = None,
    ) -> HydroTradingSignal | None:
        """Evaluates 20s probability map, updates Kelly gamma, and publishes to ThoughtBus."""
        if self.mid_price <= 0:
            return None
        ts = now if now is not None else time.time()
        self.mid_series.append(self.mid_price)

        while self.trades and ts - self.trades[0][0] > 10.0:
            self.trades.popleft()

        net_5s = sum(v for t, v in self.trades if ts - t <= 5.0)
        abs_5s = sum(abs(v) for t, v in self.trades if ts - t <= 5.0) + 1e-9
        f_flow = net_5s / abs_5s

        f_curv = 0.0
        if len(self.mid_series) >= 3:
            p0, p1, p2 = self.mid_series[-3], self.mid_series[-2], self.mid_series[-1]
            f_curv = math.tanh(((p2 - 2.0 * p1 + p0) / max(p1, 1.0)) * 5000.0)

        self._grade_matured_forecasts(ts)

        # 20s Directional Softmax
        score = self.weights[0] * self.obi + self.weights[1] * f_flow + self.weights[2] * f_curv
        e_up = math.exp(max(-10.0, min(10.0, score)))
        e_dn = math.exp(max(-10.0, min(10.0, -score)))
        e_fl = 0.75
        z = e_up + e_fl + e_dn
        p_up, p_flat, p_down = e_up / z, e_fl / z, e_dn / z

        self.pending.append(_Pending20s(ts, self.mid_price, (self.obi, f_flow, f_curv), p_up, p_flat, p_down))

        # Surge Window coherence rho in [0.64, 0.99]
        micro_align = 0.5 * abs(self.obi + f_flow)
        rho = min(0.99, max(0.64, 0.68 + 0.22 * micro_align + (0.08 if self.qgita_ftcp else 0.0)))

        # Live calibration skill & Kelly risk scaling
        mean_brier = (sum(self.brier_window) / len(self.brier_window)) if self.brier_window else BRIER_NULL
        # Warm-up floor of 0.15 until 30 predictions (~50s) are graded out-of-sample
        skill = (
            max(0.0, (BRIER_NULL - mean_brier) / BRIER_NULL)
            if len(self.brier_window) >= 30
            else 0.15
        )
        stress_damp = max(0.25, min(1.0, 1.0 - 0.25 * max(0.0, self.macro_stress)))
        kelly_gamma = round(skill * rho * stress_damp, 4)

        # Obsidian / Phantom veto if model has lost calibration after warm-up
        phantom_veto = len(self.brier_window) >= 30 and skill <= 0.02

        action = "HOLD_WAIT"
        if not phantom_veto and rho >= 0.82:
            if p_up >= 0.56 and (p_up - p_down) >= 0.18:
                action = "ENTER_LONG"
            elif p_down >= 0.56 and (p_down - p_up) >= 0.18:
                action = "ENTER_SHORT"

        sig = HydroTradingSignal(
            symbol=self.symbol,
            timestamp=ts,
            btc_mid_usd=round(self.mid_price, 2),
            p_up_20s=round(p_up, 4),
            p_flat_20s=round(p_flat, 4),
            p_down_20s=round(p_down, 4),
            rolling_brier_20s=round(mean_brier, 4),
            calibration_skill=round(skill, 4),
            kelly_gamma_scale=kelly_gamma,
            macro_flow_velocity=round(self.macro_v_flow, 4),
            macro_stress_scalar=round(self.macro_stress, 4),
            qgita_ftcp_active=self.qgita_ftcp,
            poisson_z_score=round(self.poisson_z, 3),
            surge_window_rho=round(rho, 4),
            phantom_veto=phantom_veto,
            recommended_action=action,
        )

        payload = asdict(sig)
        self._publish_to_bus(payload)
        if nexus_callback is not None:
            nexus_callback(payload)
        return sig

    def _publish_to_bus(self, payload: dict[str, Any]) -> None:
        if self.thought_bus is None:
            return
        # Compatible with ThoughtBus publish/emit conventions across Aureon-OS scanners
        if hasattr(self.thought_bus, "publish"):
            self.thought_bus.publish("scanner.btc.hydro", payload)
        elif hasattr(self.thought_bus, "emit"):
            self.thought_bus.emit("scanner.btc.hydro", payload)
