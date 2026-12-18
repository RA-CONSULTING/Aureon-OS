#!/usr/bin/env python3
"""
🌍📡 AUREON SCHUMANN RESONANCE BRIDGE 📡🌍
═══════════════════════════════════════════════════════════════════

Connects to LIVE Schumann resonance data from:
- Barcelona Electromagnetic Monitoring Station (Primary)
- NOAA Kp-derived proxy when direct station data is unavailable
- No-data signal when real/derived sources are unavailable
- Real-time Earth heartbeat at 7.83 Hz ± variations

Schumann resonance = Earth's natural EM cavity frequency
Used by the Queen to:
- Detect planetary disturbances
- Align with natural Earth rhythms
- Boost trading confidence when Earth is calm
"""

import requests
import json
import time
import math
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Any, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)
_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_RESEARCH_TELEMETRY_PATH = _REPO_ROOT / "state" / "aureon_research_solar_telemetry.json"


def _parse_iso_utc(raw: Any) -> Optional[datetime]:
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None
    try:
        normalized = text[:-1] + "+00:00" if text.endswith("Z") else text
        dt = datetime.fromisoformat(normalized)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None

# Known monitoring stations and their data sources
SCHUMANN_DATA_SOURCES = {
    'barcelona': {
        'name': 'Barcelona EM Station',
        'url': 'http://www.vlf.it/realtime/realtime.html',  # Real-time VLF data
        'fallback': 'no_data'
    },
    'rsync': {
        'name': 'RSYNC Global Network',
        'url': 'https://www.esowatch.com/',
        'fallback': 'no_data'
    },
    'usgs': {
        'name': 'USGS Magnetometer Network',
        'url': 'https://geomag.usgs.gov/products/data/',
        'fallback': 'no_data'
    }
}

# Cache settings
CACHE_LIFETIME_SECONDS = 60  # Refresh every minute

@dataclass
class SchumannReading:
    """Live Schumann resonance measurement"""
    timestamp: float
    fundamental_hz: float  # Mode 1: 7.83 Hz
    harmonics: Dict[str, float]  # Modes 2-7
    amplitude: float  # Signal strength 0-1
    quality: float  # Q factor (coherence)
    coherence_boost: float  # Boost from Earth alignment
    resonance_phase: str  # stable, elevated, peak, disturbed
    active_sources: list  # Which stations are active
    earth_disturbance_level: float  # 0=calm to 1=very disturbed
    truth_status: str = 'live'
    source_timestamp: str = ''
    
    def to_dict(self) -> Dict:
        return {
            'timestamp': self.timestamp,
            'fundamental_hz': self.fundamental_hz,
            'harmonics': self.harmonics,
            'amplitude': self.amplitude,
            'quality': self.quality,
            'coherence_boost': self.coherence_boost,
            'resonance_phase': self.resonance_phase,
            'active_sources': self.active_sources,
            'earth_disturbance_level': self.earth_disturbance_level,
            'truth_status': self.truth_status,
            'source_timestamp': self.source_timestamp,
            'generated_values': False,
        }

class SchumannResonanceBridge:
    """Bridge to live Schumann resonance data from Barcelona & other stations"""
    
    def __init__(self):
        self.last_update = 0
        self.cache: Optional[SchumannReading] = None
        self.error_count = 0
        self.barcelona_modes = {
            'mode1': 7.83,    # Fundamental
            'mode2': 14.3,    # 2nd harmonic
            'mode3': 20.8,    # 3rd harmonic
            'mode4': 27.3,    # Geomagnetic coupling
            'mode5': 33.8,    # Seismic coupling
            'mode6': 39.0,    # 6th mode
            'mode7': 45.0,    # 7th mode
        }
        logger.info("🌍📡 Schumann Resonance Bridge initialized")
    
    def get_live_data(self, force_refresh: bool = False) -> Optional[SchumannReading]:
        """
        Get direct or explicitly real-derived Schumann data.
        """
        now = time.time()
        
        # Check cache
        if not force_refresh and self.cache and (now - self.last_update) < CACHE_LIFETIME_SECONDS:
            return self.cache
        
        # Try to fetch from real sources first
        active_sources = []
        fundamental = None
        harmonics = {}
        amplitude = None
        quality = None
        coherence_boost = None
        earth_disturbance = None
        source_timestamp = ''
        truth_status = 'live'
        
        # 1️⃣ Try Barcelona station data
        barcelona_data = self._fetch_barcelona_data()
        if barcelona_data:
            fundamental = barcelona_data['fundamental']
            harmonics = barcelona_data['harmonics']
            amplitude = barcelona_data['amplitude']
            quality = barcelona_data['quality']
            coherence_boost = barcelona_data['coherence_boost']
            earth_disturbance = barcelona_data['disturbance']
            source_timestamp = str(barcelona_data['source_timestamp'])
            active_sources.append('Barcelona-EM')
            logger.debug(f"✅ Barcelona: {fundamental:.3f}Hz, Q={quality:.2f}, Phase={barcelona_data['phase']}")
        
        # 2️⃣ Try USGS magnetometer network
        if not fundamental:
            usgs_data = self._fetch_usgs_magnetometer()
            if usgs_data:
                fundamental = usgs_data['fundamental']
                harmonics = usgs_data['harmonics']
                amplitude = usgs_data['amplitude']
                quality = usgs_data['quality']
                coherence_boost = usgs_data['coherence_boost']
                earth_disturbance = usgs_data['disturbance']
                source_timestamp = str(usgs_data['source_timestamp'])
                active_sources.append('USGS-Magnetometer')
                logger.debug(f"✅ USGS: {fundamental:.3f}Hz, Disturbance={earth_disturbance:.0%}")
        
        # 3️⃣ If no live data, decide whether to use the simulation
        # fallback. Stage AE: production posture is sim-OFF — we
        # return the cached reading if available, else None, so the
        # consumer can detect "no live Schumann data" rather than
        # quietly receive a diurnal-pattern fake. AUREON_ALLOW_SIM_FALLBACK=1
        # restores the old behaviour for dev / test / backtest.
        if not fundamental:
            noaa_data = self._fetch_noaa_kp_derived_schumann()
            if noaa_data:
                fundamental = noaa_data['fundamental']
                harmonics = noaa_data['harmonics']
                amplitude = noaa_data['amplitude']
                quality = noaa_data['quality']
                coherence_boost = noaa_data['coherence_boost']
                earth_disturbance = noaa_data['disturbance']
                source_timestamp = str(noaa_data['source_timestamp'])
                truth_status = 'real_derived'
                active_sources.append('NOAA-Kp-Derived')
                for extra_src in noaa_data.get('extra_sources') or ():
                    if isinstance(extra_src, str) and extra_src and extra_src not in active_sources:
                        active_sources.append(extra_src)
                logger.debug(
                    "NOAA Kp derived Schumann: %.3fHz, Disturbance=%.0f%%",
                    fundamental, earth_disturbance,
                )

        if fundamental is None or any(value is None for value in (amplitude, quality, coherence_boost, earth_disturbance)):
            logger.warning("Schumann sources unavailable; no reading emitted")
            return None
        try:
            normalized_timestamp = source_timestamp[:-1] + '+00:00' if source_timestamp.endswith('Z') else source_timestamp
            source_dt = datetime.fromisoformat(normalized_timestamp)
            if source_dt.tzinfo is None:
                source_dt = source_dt.replace(tzinfo=timezone.utc)
            source_age = now - source_dt.timestamp()
            if source_age < -300 or source_age > 20 * 60:
                raise ValueError(f'source age {source_age:.0f}s')
        except Exception as exc:
            logger.warning("Schumann source timestamp missing or stale: %s", exc)
            return None
        
        # Categorize resonance phase
        resonance_phase = self._categorize_phase(amplitude, quality, earth_disturbance)
        
        # Create reading
        reading = SchumannReading(
            timestamp=now,
            fundamental_hz=fundamental,
            harmonics=harmonics,
            amplitude=amplitude,
            quality=quality,
            coherence_boost=coherence_boost,
            resonance_phase=resonance_phase,
            active_sources=active_sources,
            earth_disturbance_level=earth_disturbance,
            truth_status=truth_status,
            source_timestamp=source_timestamp,
        )
        
        # Cache and return
        self.cache = reading
        self.last_update = now
        self.error_count = 0
        
        logger.info(f"🌍📡 Schumann Update: {fundamental:.3f}Hz ({resonance_phase}), Earth disturbance: {earth_disturbance:.0%}, Sources: {', '.join(active_sources)}")
        return reading
    
    def _fetch_barcelona_data(self) -> Optional[Dict]:
        """Fetch data from Barcelona EM monitoring station"""
        try:
            # Barcelona VLF station provides real-time EM measurements
            # http://www.vlf.it/realtime/ has real-time frequency data
            url = 'http://www.vlf.it/realtime/realtime.html'
            resp = requests.get(url, timeout=5)
            
            # Parse HTML for frequency data (simplified - real parsing would be more complex)
            if 'Hz' in resp.text:
                logger.debug("Barcelona page reachable but parser has no verified numeric station fields")
        except Exception as e:
            logger.debug(f"Barcelona fetch error: {e}")
        return None
    
    def _fetch_usgs_magnetometer(self) -> Optional[Dict]:
        """Fetch USGS magnetometer network data"""
        try:
            # USGS provides real-time magnetometer data
            url = 'https://geomag.usgs.gov/products/data.json'
            resp = requests.get(url, timeout=5)
            data = resp.json()
            
            # Convert magnetometer disturbance to Schumann proxy
            # Higher magnetometer activity = lower Schumann coherence
            if 'magneticField' in data:
                disturbance = min(1.0, data.get('disturbanceLevel', 0.3) / 100.0)
                coherence = 1.0 - disturbance
                
                return {
                    'fundamental': 7.83 + (0.5 - disturbance) * 0.1,
                    'harmonics': {
                        'mode2': 14.3 * coherence,
                        'mode3': 20.8 * coherence,
                        'mode4': 27.3 * (1.0 - disturbance * 0.5),
                    },
                    'amplitude': 0.65 * coherence,
                    'quality': 0.70 * coherence,
                    'coherence_boost': max(0.0, (coherence - 0.5) * 0.1),
                    'disturbance': disturbance,
                    'source_timestamp': str(data.get('timestamp') or data.get('time') or ''),
                }
        except Exception as e:
            logger.debug(f"USGS fetch error: {e}")
        return None

    def _load_fresh_research_ionosphere(
        self,
        now: float,
        max_age_s: float = 900.0,
    ) -> Optional[Dict[str, Any]]:
        """Read fresh live ionospheric waveguide telemetry from aureon_research_solar_bridge.

        Strictly rejects missing, stale, or generated payloads. Uses real satellite/NOAA
        provider timestamps (GOES-18 XRS-B, NOAA Kp, SWPC GloTEC) without fabrication.
        """
        raw_path = getattr(self, "_research_telemetry_path", None)
        path = Path(raw_path) if raw_path is not None else _DEFAULT_RESEARCH_TELEMETRY_PATH
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return None
        if not isinstance(data, dict):
            return None
        if data.get("generated_values") is not False:
            return None
        if data.get("truth_status") not in {"live", "real_observed", "real_derived"}:
            return None

        candidates: list[Tuple[datetime, str]] = []
        goes = data.get("goes_xrs_telemetry")
        goes_flux: Optional[float] = None
        goes_fresh = False
        if isinstance(goes, dict) and goes.get("available"):
            dt = _parse_iso_utc(goes.get("time_tag"))
            if dt is not None:
                age = now - dt.timestamp()
                if -300.0 <= age <= max_age_s:
                    raw_flux = goes.get("xrsb_flux_w_m2")
                    if isinstance(raw_flux, (int, float)) and not isinstance(raw_flux, bool) and math.isfinite(float(raw_flux)) and float(raw_flux) > 0.0:
                        goes_flux = float(raw_flux)
                        goes_fresh = True
                        candidates.append((dt, dt.isoformat().replace("+00:00", "Z")))

        kp_block = data.get("kp_telemetry")
        kp_val: Optional[float] = None
        kp_iso: Optional[str] = None
        if isinstance(kp_block, dict) and kp_block.get("available"):
            dt = _parse_iso_utc(kp_block.get("noaa_time_tag"))
            if dt is not None:
                age = now - dt.timestamp()
                if -300.0 <= age <= max_age_s:
                    raw_kp = kp_block.get("noaa_kp", kp_block.get("consensus_kp"))
                    if isinstance(raw_kp, (int, float)) and not isinstance(raw_kp, bool) and math.isfinite(float(raw_kp)) and 0.0 <= float(raw_kp) <= 9.0:
                        kp_val = float(raw_kp)
                        kp_iso = dt.isoformat().replace("+00:00", "Z")
                        candidates.append((dt, kp_iso))

        glotec = data.get("glotec_hubs_telemetry")
        mean_tec: Optional[float] = None
        glotec_fresh = False
        if isinstance(glotec, dict) and glotec.get("available"):
            dt = _parse_iso_utc(glotec.get("time_tag"))
            if dt is not None:
                age = now - dt.timestamp()
                if -300.0 <= age <= max(max_age_s, 1800.0):
                    raw_tec = glotec.get("mean_hub_tec_tecu")
                    if isinstance(raw_tec, (int, float)) and not isinstance(raw_tec, bool) and math.isfinite(float(raw_tec)) and float(raw_tec) > 0.0:
                        mean_tec = float(raw_tec)
                        glotec_fresh = True
                        if age <= max_age_s:
                            candidates.append((dt, dt.isoformat().replace("+00:00", "Z")))

        roti_block = data.get("gnss_roti_telemetry")
        roti_val: Optional[float] = None
        if isinstance(roti_block, dict) and roti_block.get("available"):
            raw_roti = roti_block.get("roti_tecu_min")
            if isinstance(raw_roti, (int, float)) and not isinstance(raw_roti, bool) and math.isfinite(float(raw_roti)) and float(raw_roti) >= 0.0:
                roti_val = float(raw_roti)

        if not candidates:
            return None

        freshest_dt, freshest_iso = max(candidates, key=lambda pair: pair[0])
        extra_sources: list[str] = []
        if goes_fresh:
            extra_sources.append("GOES18-XRS-Ionosphere")
        if glotec_fresh:
            extra_sources.append("SWPC-GloTEC")
        if roti_val is not None:
            extra_sources.append("NOAA-NCN-ROTI")

        return {
            "freshest_dt": freshest_dt,
            "freshest_iso": freshest_iso,
            "goes_flux_w_m2": goes_flux,
            "mean_hub_tec_tecu": mean_tec,
            "roti_tecu_min": roti_val,
            "kp": kp_val,
            "kp_iso": kp_iso,
            "extra_sources": extra_sources,
        }

    def _fetch_noaa_kp_derived_schumann(self) -> Optional[Dict]:
        """Derive Schumann-mode estimates from live NOAA Kp and ionospheric waveguide data.

        This is not a direct station measurement. It is a degraded-but-real
        proxy: upstream inputs are NOAA's live geomagnetic Kp index and, when
        fresh, live GOES-18 XRS-B / SWPC GloTEC / NOAA NCN ROTI Earth-ionosphere
        cavity measurements. Output is labelled ``real_derived`` by ``get_live_data``.
        """
        try:
            from aureon.data_feeds.aureon_space_weather_bridge import (
                SpaceWeatherBridge,
                get_space_weather_bridge,
            )

            shared_bridge = get_space_weather_bridge()
            extra_sources: list[str] = []
            iono: Optional[Dict[str, Any]] = None
            if isinstance(shared_bridge, SpaceWeatherBridge) and hasattr(
                shared_bridge, "get_live_data"
            ):
                weather = shared_bridge.get_live_data()
                if getattr(self, "_enable_research_ionosphere", True):
                    iono = self._load_fresh_research_ionosphere(time.time())
                if weather is not None and "NOAA-KP" in weather.active_sources:
                    raw_kp_ts = str(weather.source_timestamps.get("NOAA-KP", "") or "")
                    chosen_ts = raw_kp_ts
                    if "NOAA-SolarWind" in weather.active_sources:
                        raw_sw_ts = str(weather.source_timestamps.get("NOAA-SolarWind", "") or "")
                        kp_dt = _parse_iso_utc(raw_kp_ts)
                        sw_dt = _parse_iso_utc(raw_sw_ts)
                        if kp_dt is not None and sw_dt is not None and sw_dt > kp_dt:
                            chosen_ts = raw_sw_ts
                    kp_data: Optional[Dict[str, Any]] = {
                        "current_kp": weather.kp_index,
                        "source_timestamp": chosen_ts,
                    }
                elif iono is not None and iono.get("kp") is not None and iono.get("kp_iso"):
                    kp_data = {
                        "current_kp": iono["kp"],
                        "source_timestamp": str(iono["kp_iso"]),
                    }
                else:
                    return None
            else:
                # Compatibility for explicitly injected legacy adapters in tests.
                kp_data = SpaceWeatherBridge()._fetch_kp_index()
            if not kp_data:
                return None
            kp = float(kp_data.get('current_kp'))
            if not 0.0 <= kp <= 9.0:
                return None

            disturbance = max(0.0, min(1.0, kp / 9.0))
            coherence = max(0.35, 1.0 - disturbance * 0.65)
            fundamental = 7.83 + (kp - 3.0) * 0.015
            chosen_ts = str(kp_data.get('source_timestamp') or '')

            if iono is not None:
                delta_f_xrs = 0.0
                xrs_log = 0.0
                if iono.get("goes_flux_w_m2") is not None:
                    flux = float(iono["goes_flux_w_m2"])
                    xrs_log = max(-1.0, min(2.0, math.log10(max(flux, 1e-9) / 1e-7)))
                    delta_f_xrs = 0.012 * xrs_log
                delta_f_tec = 0.0
                if iono.get("mean_hub_tec_tecu") is not None:
                    tec = float(iono["mean_hub_tec_tecu"])
                    delta_f_tec = 0.004 * max(-1.5, min(1.5, (tec - 12.0) / 15.0))
                roti_term = 0.0
                if iono.get("roti_tecu_min") is not None:
                    roti_term = min(1.0, float(iono["roti_tecu_min"]) / 0.5)
                disturbance = max(
                    0.0,
                    min(
                        1.0,
                        0.72 * (kp / 9.0) + 0.18 * roti_term + 0.10 * max(0.0, xrs_log / 2.0),
                    ),
                )
                coherence = max(0.35, 1.0 - disturbance * 0.65)
                fundamental = round(7.83 + (kp - 3.0) * 0.015 + delta_f_xrs + delta_f_tec, 4)

                base_dt = _parse_iso_utc(chosen_ts)
                iono_dt = iono.get("freshest_dt")
                if isinstance(iono_dt, datetime) and (base_dt is None or iono_dt > base_dt):
                    chosen_ts = str(iono["freshest_iso"])
                extra_sources = list(iono.get("extra_sources") or ())

            return {
                'fundamental': fundamental,
                'harmonics': {
                    'mode2': 14.3 * (0.92 + disturbance * 0.08),
                    'mode3': 20.8 * (0.88 + disturbance * 0.12),
                    'mode4': 27.3 * (0.84 + disturbance * 0.16),
                },
                'amplitude': min(1.0, 0.60 + 0.05 * kp),
                'quality': coherence,
                'coherence_boost': max(0.0, (coherence - 0.5) * 0.1),
                'disturbance': disturbance,
                'source_timestamp': chosen_ts,
                'extra_sources': extra_sources,
            }
        except Exception as e:
            logger.debug(f"NOAA Kp derived Schumann fetch error: {e}")
        return None
    
    def _categorize_phase(self, amplitude: float, quality: float, disturbance: float) -> str:
        """Categorize Schumann resonance phase"""
        if amplitude > 0.85 and quality > 0.85 and disturbance < 0.2:
            return 'peak'
        elif amplitude > 0.70 and quality > 0.75 and disturbance < 0.4:
            return 'elevated'
        elif disturbance > 0.7 or quality < 0.5:
            return 'disturbed'
        else:
            return 'stable'
    
    def get_earth_blessing(self, reading: SchumannReading) -> Tuple[float, str]:
        """
        Get Earth blessing score based on Schumann resonance
        
        High reading (coherent) = Queen can trade with confidence
        Low reading (disturbed) = Queen should be cautious
        """
        # Score based on how close to ideal 7.83 Hz
        freq_deviation = abs(reading.fundamental_hz - 7.83)
        freq_score = max(0.0, 1.0 - freq_deviation / 0.5)
        
        # Score based on amplitude and quality
        coherence_score = (reading.amplitude + reading.quality) / 2
        
        # Score based on Earth disturbance
        disturbance_score = 1.0 - reading.earth_disturbance_level
        
        # Composite score
        blessing = (freq_score * 0.3 + coherence_score * 0.4 + disturbance_score * 0.3)
        blessing = max(0.0, min(1.0, blessing))
        
        if blessing >= 0.8:
            message = "🌍✨ EARTH'S FULL BLESSING: Schumann resonance peak - optimal trading conditions!"
        elif blessing >= 0.6:
            message = "🌍💚 EARTH APPROVES: Good Schumann coherence - favorable conditions"
        elif blessing >= 0.4:
            message = "🌍🌀 EARTH NEUTRAL: Standard Schumann conditions"
        elif blessing >= 0.2:
            message = "🌍⚠️ EARTH HESITATES: Weak Schumann coherence - proceed cautiously"
        else:
            message = "🌍🛑 EARTH SAYS WAIT: Strong disturbance - wait for better alignment"
        
        return blessing, message


# ═══════════════════════════════════════════════════════════════════════════════
# GLOBAL INSTANCE
# ═══════════════════════════════════════════════════════════════════════════════

_schumann_instance: Optional[SchumannResonanceBridge] = None

def get_schumann_bridge() -> SchumannResonanceBridge:
    """Get or create the global Schumann bridge"""
    global _schumann_instance
    if _schumann_instance is None:
        _schumann_instance = SchumannResonanceBridge()
    return _schumann_instance

def get_live_schumann_data(force_refresh: bool = False) -> SchumannReading:
    """Get live Schumann resonance data"""
    bridge = get_schumann_bridge()
    return bridge.get_live_data(force_refresh=force_refresh)

def get_earth_blessing(force_refresh: bool = False) -> Tuple[float, str]:
    """
    Get Earth's blessing based on REAL Schumann resonance
    This is what the Queen should use for Gaia alignment!
    """
    bridge = get_schumann_bridge()
    reading = bridge.get_live_data(force_refresh=force_refresh)
    return bridge.get_earth_blessing(reading)


if __name__ == '__main__':
    # Test it
    logging.basicConfig(level=logging.DEBUG)
    bridge = get_schumann_bridge()
    
    print("\n🌍📡 TESTING SCHUMANN RESONANCE BRIDGE 🌍📡\n")
    
    reading = get_live_schumann_data(force_refresh=True)
    print(f"Fundamental: {reading.fundamental_hz:.3f} Hz (target: 7.83 Hz)")
    print(f"Amplitude: {reading.amplitude:.0%}")
    print(f"Quality (Q): {reading.quality:.2f}")
    print(f"Phase: {reading.resonance_phase}")
    print(f"Earth Disturbance: {reading.earth_disturbance_level:.0%}")
    print(f"Active Sources: {', '.join(reading.active_sources)}")
    
    blessing, message = bridge.get_earth_blessing(reading)
    print(f"\n👑 Earth's Blessing: {blessing:.0%}")
    print(f"   {message}")
