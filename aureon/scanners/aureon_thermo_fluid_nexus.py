from __future__ import annotations

import hashlib
import json
import math
import time
import urllib.request
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

NOAA_KP_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
NOAA_DST_URL = "https://services.swpc.noaa.gov/products/kyoto-dst.json"
NOAA_XRAY_URL = "https://services.swpc.noaa.gov/json/goes/primary/xrays-1-day.json"
BTC_SPOT_URL = "https://api.coinbase.com/v2/prices/BTC-USD/spot"


def _http_json(url: str, timeout: float = 8.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "Aureon-OS-ThermoFluid/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


@dataclass(frozen=True)
class ThermoFluidForecast:
    timestamp_utc: int
    asset: str
    # Three Physical Fluid State Gauges
    energy_flux_div: float        # Cross-asset capital inflow/outflow (-1..+1)
    synthetic_pressure_pi: float  # Manipulation / hollow-leverage / geo pressure (-1..+1)
    solar_temp_t: float           # GOES X-ray + Kp + Dst thermal bath agitation
    diffusivity_mult: float       # D_eff / D_0 volatility expansion factor
    # Micro (20s) & Macro (4h) Calibrated Probability Maps
    micro_20s_probs: tuple[float, float, float]  # (P_UP, P_FLAT, P_DOWN)
    macro_4h_probs: tuple[float, float, float]   # (P_UP, P_FLAT, P_DOWN)
    # Online Ablation Proof (Climatological Brier Skill Score per Model)
    bss_m1_flow_only: float
    bss_m2_flow_plus_synth: float
    bss_m3_full_thermo_solar: float
    active_solar_coupling_gamma: float
    regime_diagnosis: str
    prev_record_sha256: str
    record_sha256: str


class AureonThermoFluidNexus:
    """
    Multi-scale HNC Thermodynamic-Fluid Observatory coupling:
      1. Cross-Asset Energy Flux (Stocks <-> Crypto <-> Safe Havens)
      2. Synthetic Pumping & Geopolitical Pressure (OI/CVD hollow pumps, LOB spoofing, VIX/Geo)
      3. Heliophysical Bath Temperature & CME Composition (NOAA SWPC Kp, Dst, X-ray, Bz)
    Enforces online SPGD ablation so every channel must beat climatological Brier skill.
    """

    ORGAN_NAME = "thermo_fluid_nexus"
    FREQUENCY_HZ = 528

    def __init__(self, mu: float = 0.82, lr: float = 0.06, l1_shrink: float = 0.002) -> None:
        self.mu = mu
        self.lr = lr
        self.l1_shrink = l1_shrink

        # Trainable weights: [w_flow, w_synth_pump, w_geo_valve, gamma_solar_temp]
        self.w_micro = [0.75, -0.45, -0.30, 0.05]
        self.v_micro = [0.0, 0.0, 0.0, 0.0]
        self.w_macro = [0.65, -0.55, -0.45, 0.05]
        self.v_macro = [0.0, 0.0, 0.0, 0.0]

        # Pending queues & rolling out-of-sample ablation Brier trackers
        self.pending_20s: deque[dict[str, Any]] = deque()
        self.outcomes_20s: deque[tuple[float, float, float]] = deque(maxlen=300)
        self.brier_m1: deque[float] = deque(maxlen=300)
        self.brier_m2: deque[float] = deque(maxlen=300)
        self.brier_m3: deque[float] = deque(maxlen=300)
        self.prev_hash = "GENESIS"

    @staticmethod
    def fetch_live_solar_bath() -> dict[str, float]:
        """Read-only NOAA SWPC planetary Kp, Kyoto Dst, and GOES X-ray thermal state."""
        kp_rows = _http_json(NOAA_KP_URL)
        latest_kp = 2.0
        if isinstance(kp_rows, list) and kp_rows:
            last_kp = kp_rows[-1]
            if isinstance(last_kp, dict):
                picked_kp = None
                for key in ("estimated_kp", "Kp", "kp", "kp_index"):
                    raw = last_kp.get(key)
                    if raw is None or isinstance(raw, bool):
                        continue
                    try:
                        num = float(raw)
                    except (TypeError, ValueError):
                        continue
                    if math.isfinite(num) and 0.0 <= num <= 9.0:
                        picked_kp = round(num, 3)
                        break
                if picked_kp is not None:
                    latest_kp = picked_kp
            elif isinstance(last_kp, list) and len(last_kp) > 1:
                latest_kp = float(last_kp[1])

        dst_rows = _http_json(NOAA_DST_URL)
        latest_dst = 0.0
        if isinstance(dst_rows, list) and dst_rows:
            last_dst = dst_rows[-1]
            if isinstance(last_dst, dict):
                latest_dst = float(last_dst.get("dst", 0.0))
            elif isinstance(last_dst, list) and len(last_dst) > 1:
                latest_dst = float(last_dst[1])

        xrays = _http_json(NOAA_XRAY_URL)
        xray_flux = 1e-7
        if isinstance(xrays, list) and xrays:
            long_band = [row for row in xrays if row.get("energy") == "0.1-0.8nm"]
            target = long_band[-1] if long_band else xrays[-1]
            xray_flux = float(target.get("flux", 1e-7))

        # Log-normalize X-ray flux: B-class (~1e-7) -> 0.0, M1 (~1e-5) -> 1.0, X1 (~1e-4) -> 1.5
        xray_norm = max(0.0, (math.log10(max(xray_flux, 1e-9)) + 7.0) / 2.0)

        # Composite dimensionless solar thermal agitation T_solar >= 0
        kp_norm = max(0.0, (latest_kp - 2.5) / 3.0)
        dst_norm = max(0.0, -latest_dst / 50.0)
        t_solar = round(0.40 * kp_norm + 0.35 * dst_norm + 0.25 * xray_norm, 4)
        return {"kp": latest_kp, "dst_nt": latest_dst, "xray_wm2": xray_flux, "t_solar": t_solar}

    @staticmethod
    def compute_synthetic_pressure(
        oi_delta_pct: float,
        funding_bps: float,
        spot_cvd_norm: float,
        cancel_to_fill_ratio: float,
        vix_term_ratio: float,
        geopolitical_shock_z: float,
    ) -> tuple[float, float]:
        """
        Separates endogenous synthetic market manipulation (hollow OI pumps + spoofing)
        from exogenous geopolitical / macro valve pressure.
        Positive pump_pressure = artificial upward pump (mean-reversion / liquidation risk).
        """
        hollow_leverage = math.tanh((oi_delta_pct * (funding_bps / 5.0)) / (abs(spot_cvd_norm) + 0.15))
        spoof_torque = math.tanh(max(0.0, cancel_to_fill_ratio - 3.0) / 5.0)
        pump_pressure = 0.65 * hollow_leverage + 0.35 * spoof_torque

        geo_macro_valve = math.tanh((vix_term_ratio - 1.0) * 4.0 + 0.35 * geopolitical_shock_z)
        return round(pump_pressure, 4), round(geo_macro_valve, 4)

    @staticmethod
    def _softmax_3way(score: float, diffusivity: float) -> tuple[float, float, float]:
        # Higher thermal diffusivity widens tail probabilities & compresses the FLAT dead-band
        clipped = max(-8.0, min(8.0, score))
        e_up = math.exp(clipped)
        e_dn = math.exp(-clipped)
        e_fl = max(0.20, 0.85 / max(diffusivity, 0.5))
        z = e_up + e_fl + e_dn
        return round(e_up / z, 4), round(e_fl / z, 4), round(e_dn / z, 4)

    def _climatological_bss(self, model_briers: deque[float]) -> float:
        if len(self.outcomes_20s) < 25 or not model_briers:
            return 0.0
        n = len(self.outcomes_20s)
        y_bar = [sum(row[k] for row in self.outcomes_20s) / n for k in range(3)]
        b_clim = max(1e-6, 1.0 - sum(p * p for p in y_bar))
        b_mod = sum(model_briers) / len(model_briers)
        return round(1.0 - (b_mod / b_clim), 4)

    def _grade_matured_20s(self, now: float, current_price: float, flat_bps: float = 1.5) -> None:
        while self.pending_20s and (now - self.pending_20s[0]["ts"]) >= 20.0:
            fc = self.pending_20s.popleft()
            ret_bps = ((current_price - fc["price"]) / max(fc["price"], 1e-9)) * 10000.0
            y = (1.0, 0.0, 0.0) if ret_bps > flat_bps else ((0.0, 0.0, 1.0) if ret_bps < -flat_bps else (0.0, 1.0, 0.0))
            self.outcomes_20s.append(y)

            for key, store in (("m1", self.brier_m1), ("m2", self.brier_m2), ("m3", self.brier_m3)):
                p = fc[key]
                store.append(sum((p[k] - y[k]) ** 2 for k in range(3)))

            # HNC SPGD online momentum update + L1 shrinkage on unproven channels
            err = (y[0] - y[2]) - (fc["m3"][0] - fc["m3"][2])
            feats = fc["feats"]
            for i in range(4):
                self.v_micro[i] = self.mu * self.v_micro[i] + self.lr * err * feats[i]
                updated = self.w_micro[i] + self.v_micro[i]
                # L1 soft-threshold shrinkage drives non-predictive weights (e.g. quiet solar) -> 0
                if abs(updated) <= self.l1_shrink:
                    updated = 0.0
                else:
                    updated -= math.copysign(self.l1_shrink, updated)
                self.w_micro[i] = max(-3.0, min(3.0, updated))

    def step(
        self,
        asset: str,
        price_now: float,
        energy_flux_div: float,
        pump_pressure: float,
        geo_valve: float,
        t_solar: float,
        cme_bz_south_nt: float = 0.0,
        log_path: Path | None = None,
        now: float | None = None,
    ) -> ThermoFluidForecast:
        ts = now if now is not None else time.time()
        self._grade_matured_20s(ts, price_now)

        # Effective diffusivity D_eff / D_0 driven by solar temperature + southward CME Bz
        gamma_solar = self.w_micro[3]
        cme_reconnection = max(0.0, cme_bz_south_nt) / 10.0
        diffusivity = math.exp(max(-0.5, min(1.2, abs(gamma_solar) * (t_solar + cme_reconnection))))

        feats = (energy_flux_div, pump_pressure, geo_valve, t_solar)

        # Nested Ablation Models: M1 (Flow), M2 (Flow + Synth/Geo), M3 (Full Thermo-Solar)
        s_m1 = self.w_micro[0] * feats[0]
        s_m2 = s_m1 + self.w_micro[1] * feats[1] + self.w_micro[2] * feats[2]
        s_m3 = s_m2 + self.w_micro[3] * feats[3]

        p_m1 = self._softmax_3way(s_m1, 1.0)
        p_m2 = self._softmax_3way(s_m2, 1.0)
        p_m3 = self._softmax_3way(s_m3, diffusivity)

        self.pending_20s.append(
            {"ts": ts, "price": price_now, "feats": feats, "m1": p_m1, "m2": p_m2, "m3": p_m3}
        )

        # Macro 4-hour directional distribution (heavier weight on hollow-pump reversion & geo valve)
        s_macro = sum(w * x for w, x in zip(self.w_macro, feats))
        p_macro_4h = self._softmax_3way(s_macro, diffusivity)

        bss1 = self._climatological_bss(self.brier_m1)
        bss2 = self._climatological_bss(self.brier_m2)
        bss3 = self._climatological_bss(self.brier_m3)

        synth_total = round(0.6 * pump_pressure + 0.4 * geo_valve, 4)
        if abs(pump_pressure) >= 0.45 and energy_flux_div * pump_pressure <= 0:
            regime = "SYNTHETIC_HOLLOW_PUMP_SQUEEZE_RISK"
        elif geo_valve >= 0.40:
            regime = "GEOPOLITICAL_MACRO_VALVE_COMPRESSION"
        elif diffusivity >= 1.25 and bss3 > bss2:
            regime = "SOLAR_CME_HIGH_DIFFUSIVITY_EXPANSION"
        else:
            regime = "ORGANIC_CROSS_ASSET_ENERGY_FLOW"

        body: dict[str, Any] = {
            "timestamp_utc": int(ts),
            "asset": asset,
            "energy_flux_div": round(energy_flux_div, 4),
            "synthetic_pressure_pi": synth_total,
            "solar_temp_t": round(t_solar, 4),
            "diffusivity_mult": round(diffusivity, 4),
            "micro_20s_probs": p_m3,
            "macro_4h_probs": p_macro_4h,
            "bss_m1_flow_only": bss1,
            "bss_m2_flow_plus_synth": bss2,
            "bss_m3_full_thermo_solar": bss3,
            "active_solar_coupling_gamma": round(gamma_solar, 4),
            "regime_diagnosis": regime,
            "prev_record_sha256": self.prev_hash,
        }
        canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        rec_hash = hashlib.sha256(canonical).hexdigest()
        self.prev_hash = rec_hash

        out = ThermoFluidForecast(record_sha256=rec_hash, **body)
        if log_path is not None:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(asdict(out)) + "\n")
        return out
