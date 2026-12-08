import crypto from 'node:crypto';
import type {
  AnimalScannerReadout,
  BotShapeDetection,
  BtcHydroPipelineSnapshot,
  ChirpSignalPacket,
  ChirpSignalType,
  GrandBigWheelNeuronState,
  GrandUnifiedMeshSnapshot,
  HncGearTrainSnapshot,
  IntelligenceAdapterNode,
  IntelligenceModuleCategory,
  MarketPosition,
  MarketTicker,
  MyceliumSynapseEdge,
  PlanetaryRadarSnapshot,
  PowerStationRelayState,
  PowerStationSummary,
  ThermoFluidSnapshot,
  WebSocketMeshChannel,
  WhaleBotSignal,
} from './src/types.ts';

const PHI = (1 + Math.sqrt(5)) / 2;
const INV_PHI = 1 / PHI; // 0.6180339887

interface AdapterBlueprint {
  id: string;
  name: string;
  repoFile: string;
  category: IntelligenceModuleCategory;
  previousRepoStatus: 'wired' | 'partial' | 'unwired';
  frequencyHz: number;
  upstreamFeeds: string[];
  downstreamTargets: string[];
}

export const INTELLIGENCE_ADAPTER_SPECS: AdapterBlueprint[] = [
  // 1. Core Trader Path (16 canonical modules from INTELLIGENCE_WIRING_MATRIX.md)
  {
    id: 'battlefield_intel',
    name: 'BattlefieldIntel',
    repoFile: 'aureon/trading/battlefield_intel.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 528,
    upstreamFeeds: ['kraken_spot_ws', 'coinbase_exchange_ws', 'organ/btc_hydro_scanner'],
    downstreamTargets: ['unified_decision_engine', 'organ/unified_market_trader'],
  },
  {
    id: 'margin_eta_predictor',
    name: 'Margin ETA Predictor',
    repoFile: 'aureon/trading/margin_eta_predictor.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 528,
    upstreamFeeds: ['organ/btc_hydro_scanner', 'binance_stream_ws'],
    downstreamTargets: ['dynamic_take_profit', 'organ/unified_market_trader'],
  },
  {
    id: 'dynamic_take_profit',
    name: 'Dynamic Take Profit',
    repoFile: 'aureon/trading/dynamic_take_profit.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 639,
    upstreamFeeds: ['margin_eta_predictor', 'organ/thermo_fluid_nexus'],
    downstreamTargets: ['organ/unified_market_trader', 'organ/power_station_governor'],
  },
  {
    id: 'margin_wave_rider',
    name: 'Margin Wave Rider',
    repoFile: 'aureon/trading/margin_wave_rider.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 528,
    upstreamFeeds: ['global_wave_scanner', 'kraken_spot_ws'],
    downstreamTargets: ['unified_sniper_brain', 'organ/unified_market_trader'],
  },
  {
    id: 'stallion_multiverse',
    name: 'Stallion Multiverse',
    repoFile: 'aureon/multiverse/stallion_multiverse.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 852,
    upstreamFeeds: ['organ/hnc_core', 'nexus_predictor'],
    downstreamTargets: ['multiverse_learning_bridge', 'organ/queen_mind'],
  },
  {
    id: 'multiverse_learning_bridge',
    name: 'Multiverse Learning Bridge',
    repoFile: 'aureon/multiverse/multiverse_learning_bridge.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 741,
    upstreamFeeds: ['stallion_multiverse', 'organ/knowledge_pulse_feeder'],
    downstreamTargets: ['queen_neuron_v2', 'self_validating_predictor'],
  },
  {
    id: 'autonomous_orchestrator',
    name: 'Autonomous Orchestrator',
    repoFile: 'aureon/autonomous/autonomous_orchestrator.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 963,
    upstreamFeeds: ['unified_decision_engine', 'organ/unity_supervisor'],
    downstreamTargets: ['organ/unified_market_trader', 'loop/self_repair'],
  },
  {
    id: 'macro_intelligence',
    name: 'Macro Intelligence',
    repoFile: 'aureon/intelligence/aureon_macro_intelligence.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 432,
    upstreamFeeds: ['organ/thermo_fluid_nexus', 'mempool.space', 'Yahoo Macro'],
    downstreamTargets: ['integrated_forecast', 'unified_decision_engine'],
  },
  {
    id: 'aureon_seer',
    name: 'Seer',
    repoFile: 'aureon/intelligence/aureon_seer.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 852,
    upstreamFeeds: ['organ/hnc_core', 'quantum_telescope'],
    downstreamTargets: ['seer_integration', 'timeline_oracle'],
  },
  {
    id: 'seer_integration',
    name: 'Seer Integration',
    repoFile: 'aureon/intelligence/seer_integration.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 852,
    upstreamFeeds: ['aureon_seer', 'organ/chirp_khz_bus'],
    downstreamTargets: ['aureon_brain_consensus', 'organ/queen_mind'],
  },
  {
    id: 'lyra_integration',
    name: 'Lyra Integration',
    repoFile: 'aureon/queen/lyra_integration.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 639,
    upstreamFeeds: ['harmonic_fusion', 'earth_resonance_engine'],
    downstreamTargets: ['grand_big_wheel', 'organ/queen_mind'],
  },
  {
    id: 'war_strategy',
    name: 'War Strategy',
    repoFile: 'aureon/trading/war_strategy.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 528,
    upstreamFeeds: ['strategic_warfare_scanner', 'battlefield_intel'],
    downstreamTargets: ['unified_sniper_brain', 'unified_decision_engine'],
  },
  {
    id: 'unified_sniper_brain',
    name: 'Unified Sniper Brain',
    repoFile: 'aureon/trading/unified_sniper_brain.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 741,
    upstreamFeeds: ['moby_dick_whale_hunter', 'bot_shape_scanner', 'war_strategy'],
    downstreamTargets: ['organ/unified_market_trader', 'organ/chirp_khz_bus'],
  },
  {
    id: 'nexus_predictor',
    name: 'Nexus Predictor',
    repoFile: 'aureon/intelligence/aureon_probability_nexus.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 528,
    upstreamFeeds: ['organ/btc_hydro_scanner', 'organ/thermo_fluid_nexus'],
    downstreamTargets: ['queen_neuron_v2', 'unified_decision_engine'],
  },
  {
    id: 'lattice_engine',
    name: 'Lattice Engine',
    repoFile: 'aureon/harmonic/auris_lattice_engine.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 963,
    upstreamFeeds: ['kraken_spot_ws', 'organ/sero_space_weather', 'organ/hnc_core'],
    downstreamTargets: ['organ/queen_mind', 'aureon_brain_consensus'],
  },
  {
    id: 'atn_monitor',
    name: 'ATN Monitor',
    repoFile: 'aureon/monitors/atn_monitor.py',
    category: 'Core Trader Path',
    previousRepoStatus: 'wired',
    frequencyHz: 440,
    upstreamFeeds: ['organ/mycelium_synapse_mesh', 'organ/heartbeat_daemon'],
    downstreamTargets: ['organ/self_questioning_ai', 'organ/unity_supervisor'],
  },

  // 2. Unification & Brain Layer (2 previously partial modules -> fully wired)
  {
    id: 'unified_intelligence_registry',
    name: 'Unified Intelligence Registry',
    repoFile: 'aureon/intelligence/aureon_unified_intelligence_registry.py',
    category: 'Unification & Brain',
    previousRepoStatus: 'partial',
    frequencyHz: 711.9,
    upstreamFeeds: ['All 48 Intelligence Adapters', 'organ/mycelium_synapse_mesh'],
    downstreamTargets: ['unified_decision_engine', 'organ/self_questioning_ai'],
  },
  {
    id: 'unified_decision_engine',
    name: 'Unified Decision Engine',
    repoFile: 'aureon/intelligence/aureon_unified_decision_engine.py',
    category: 'Unification & Brain',
    previousRepoStatus: 'partial',
    frequencyHz: 963,
    upstreamFeeds: ['unified_intelligence_registry', 'aureon_brain_consensus', 'queen_neuron_v2'],
    downstreamTargets: ['organ/queen_mind', 'organ/unified_market_trader', 'organ/power_station_governor'],
  },

  // 3. Market Scanners (6 modules: 2 wired + 4 previously unwired -> all 6 online)
  {
    id: 'margin_harmonic_scanner',
    name: 'Margin Harmonic Scanner',
    repoFile: 'aureon/scanners/margin_harmonic_scanner.py',
    category: 'Market Scanners',
    previousRepoStatus: 'wired',
    frequencyHz: 528,
    upstreamFeeds: ['kraken_spot_ws', 'bitstamp_live_ws'],
    downstreamTargets: ['harmonic_fusion', 'margin_wave_rider'],
  },
  {
    id: 'quantum_mirror_scanner',
    name: 'Quantum Mirror Scanner',
    repoFile: 'aureon/scanners/quantum_mirror_scanner.py',
    category: 'Market Scanners',
    previousRepoStatus: 'wired',
    frequencyHz: 639,
    upstreamFeeds: ['kraken_spot_ws', 'coinbase_exchange_ws', 'binance_stream_ws'],
    downstreamTargets: ['quantum_telescope', 'truth_prediction_engine'],
  },
  {
    id: 'global_wave_scanner',
    name: 'Global Wave Scanner',
    repoFile: 'aureon/scanners/aureon_global_wave_scanner.py',
    category: 'Market Scanners',
    previousRepoStatus: 'unwired',
    frequencyHz: 528,
    upstreamFeeds: ['coinbase_exchange_ws', 'bitstamp_live_ws', 'organ/thermo_fluid_nexus'],
    downstreamTargets: ['margin_wave_rider', 'universal_forecast', 'organ/chirp_khz_bus'],
  },
  {
    id: 'strategic_warfare_scanner',
    name: 'Strategic Warfare Scanner',
    repoFile: 'aureon/scanners/aureon_strategic_warfare_scanner.py',
    category: 'Market Scanners',
    previousRepoStatus: 'unwired',
    frequencyHz: 741,
    upstreamFeeds: ['bot_intelligence_profiler', 'bitstamp_live_ws', 'organ/orca_command_center'],
    downstreamTargets: ['war_strategy', 'manipulation_detector'],
  },
  {
    id: 'live_momentum_hunter',
    name: 'Live Momentum Hunter',
    repoFile: 'aureon/scanners/aureon_live_momentum_hunter.py',
    category: 'Market Scanners',
    previousRepoStatus: 'unwired',
    frequencyHz: 880,
    upstreamFeeds: ['binance_stream_ws', 'coinbase_exchange_ws'],
    downstreamTargets: ['animal_momentum_scanners', 'unified_sniper_brain'],
  },
  {
    id: 'mega_scanner',
    name: 'Mega Scanner',
    repoFile: 'aureon/scanners/aureon_mega_scanner.py',
    category: 'Market Scanners',
    previousRepoStatus: 'unwired',
    frequencyHz: 528,
    upstreamFeeds: ['kraken_spot_ws', 'coinbase_exchange_ws', 'binance_stream_ws', 'bitstamp_live_ws'],
    downstreamTargets: ['unified_intelligence_registry', 'integrated_forecast'],
  },

  // 4. High-Value Forecast & Truth Layer (6 previously unwired modules -> all 6 online)
  {
    id: 'integrated_forecast',
    name: 'Integrated Forecast',
    repoFile: 'aureon/intelligence/aureon_integrated_forecast.py',
    category: 'Forecast & Truth Engines',
    previousRepoStatus: 'unwired',
    frequencyHz: 639,
    upstreamFeeds: ['organ/btc_hydro_scanner', 'macro_intelligence', 'mega_scanner'],
    downstreamTargets: ['universal_forecast', 'aureon_brain_consensus'],
  },
  {
    id: 'universal_forecast',
    name: 'Universal Forecast',
    repoFile: 'aureon/intelligence/aureon_universal_forecast.py',
    category: 'Forecast & Truth Engines',
    previousRepoStatus: 'unwired',
    frequencyHz: 741,
    upstreamFeeds: ['integrated_forecast', 'organ/thermo_fluid_nexus', 'global_wave_scanner'],
    downstreamTargets: ['truth_prediction_engine', 'unified_decision_engine'],
  },
  {
    id: 'truth_prediction_engine',
    name: 'Truth Prediction Engine',
    repoFile: 'aureon/intelligence/aureon_truth_prediction_engine.py',
    category: 'Forecast & Truth Engines',
    previousRepoStatus: 'unwired',
    frequencyHz: 852,
    upstreamFeeds: ['universal_forecast', 'organ/btc_hydro_scanner', 'self_validating_predictor'],
    downstreamTargets: ['truth_prediction_bridge', 'organ/self_questioning_ai'],
  },
  {
    id: 'truth_prediction_bridge',
    name: 'Truth Prediction Bridge',
    repoFile: 'aureon/intelligence/truth_prediction_bridge.py',
    category: 'Forecast & Truth Engines',
    previousRepoStatus: 'unwired',
    frequencyHz: 852,
    upstreamFeeds: ['truth_prediction_engine', 'organ/mycelium_synapse_mesh'],
    downstreamTargets: ['aureon_brain_consensus', 'organ/knowledge_pulse_feeder'],
  },
  {
    id: 'self_validating_predictor',
    name: 'Self Validating Predictor',
    repoFile: 'aureon/intelligence/self_validating_predictor.py',
    category: 'Forecast & Truth Engines',
    previousRepoStatus: 'unwired',
    frequencyHz: 741,
    upstreamFeeds: ['organ/btc_hydro_scanner', 'organ/thermo_fluid_nexus'],
    downstreamTargets: ['truth_prediction_engine', 'organ/self_questioning_ai'],
  },
  {
    id: 'aureon_brain_consensus',
    name: 'Aureon Brain Consensus',
    repoFile: 'aureon/intelligence/aureon_brain.py',
    category: 'Forecast & Truth Engines',
    previousRepoStatus: 'unwired',
    frequencyHz: 963,
    upstreamFeeds: ['truth_prediction_bridge', 'lattice_engine', 'seer_integration'],
    downstreamTargets: ['unified_decision_engine', 'organ/queen_mind'],
  },

  // 5. Timeline, Harmonics & Flow Layer (9 modules: 3 wired + 6 previously unwired -> all 9 online)
  {
    id: 'timeline_oracle',
    name: 'Timeline Oracle',
    repoFile: 'aureon/intelligence/aureon_timeline_oracle.py',
    category: 'Timeline, Harmonics & Flow',
    previousRepoStatus: 'wired',
    frequencyHz: 852,
    upstreamFeeds: ['aureon_seer', 'organ/_temporal_refresh_loop'],
    downstreamTargets: ['timeline_anchor_validator', 'grand_big_wheel'],
  },
  {
    id: 'timeline_anchor_validator',
    name: 'Timeline Anchor Validator',
    repoFile: 'aureon/intelligence/aureon_timeline_anchor_validator.py',
    category: 'Timeline, Harmonics & Flow',
    previousRepoStatus: 'unwired',
    frequencyHz: 741,
    upstreamFeeds: ['timeline_oracle', 'ftcp_detector', 'mempool.space'],
    downstreamTargets: ['truth_prediction_engine', 'organ/self_questioning_ai'],
  },
  {
    id: 'global_harmonic_field',
    name: 'Global Harmonic Field',
    repoFile: 'aureon/harmonic/aureon_global_harmonic_field.py',
    category: 'Timeline, Harmonics & Flow',
    previousRepoStatus: 'unwired',
    frequencyHz: 432,
    upstreamFeeds: ['earth_resonance_engine', 'planetary_harmonic_sweep'],
    downstreamTargets: ['harmonic_fusion', 'organ/hnc_core'],
  },
  {
    id: 'harmonic_fusion',
    name: 'Harmonic Fusion',
    repoFile: 'aureon/harmonic/aureon_harmonic_fusion.py',
    category: 'Timeline, Harmonics & Flow',
    previousRepoStatus: 'wired',
    frequencyHz: 528,
    upstreamFeeds: ['global_harmonic_field', 'margin_harmonic_scanner'],
    downstreamTargets: ['lyra_integration', 'queen_neuron_v2'],
  },
  {
    id: 'earth_resonance_engine',
    name: 'Earth Resonance Engine',
    repoFile: 'aureon/harmonic/earth_resonance_engine.py',
    category: 'Timeline, Harmonics & Flow',
    previousRepoStatus: 'unwired',
    frequencyHz: 7.83,
    upstreamFeeds: ['organ/schumann_real_daemon', 'USGS Seismic Live', 'NOAA Kp Live'],
    downstreamTargets: ['global_harmonic_field', 'grand_big_wheel'],
  },
  {
    id: 'planetary_harmonic_sweep',
    name: 'Planetary Harmonic Sweep',
    repoFile: 'aureon/harmonic/planetary_harmonic_sweep.py',
    category: 'Timeline, Harmonics & Flow',
    previousRepoStatus: 'unwired',
    frequencyHz: 432,
    upstreamFeeds: ['organ/sero_space_weather', 'organ/solar_system_collector'],
    downstreamTargets: ['global_harmonic_field', 'organ/thermo_fluid_nexus'],
  },
  {
    id: 'deep_money_flow_analyzer',
    name: 'Deep Money Flow Analyzer',
    repoFile: 'aureon/analytics/deep_money_flow_analyzer.py',
    category: 'Timeline, Harmonics & Flow',
    previousRepoStatus: 'unwired',
    frequencyHz: 528,
    upstreamFeeds: ['coinbase_exchange_ws', 'binance_stream_ws', 'organ/thermo_fluid_nexus'],
    downstreamTargets: ['whale_integration', 'organ/power_station_governor'],
  },
  {
    id: 'whale_orderbook_analyzer',
    name: 'Whale Orderbook Analyzer',
    repoFile: 'aureon/analytics/aureon_whale_orderbook_analyzer.py',
    category: 'Timeline, Harmonics & Flow',
    previousRepoStatus: 'wired',
    frequencyHz: 528,
    upstreamFeeds: ['kraken_spot_ws', 'bitstamp_live_ws'],
    downstreamTargets: ['whale_integration', 'moby_dick_whale_hunter'],
  },
  {
    id: 'whale_integration',
    name: 'Whale Integration',
    repoFile: 'aureon/analytics/whale_integration.py',
    category: 'Timeline, Harmonics & Flow',
    previousRepoStatus: 'unwired',
    frequencyHz: 639,
    upstreamFeeds: ['whale_orderbook_analyzer', 'deep_money_flow_analyzer', 'organ/orca_command_center'],
    downstreamTargets: ['moby_dick_whale_hunter', 'unified_decision_engine'],
  },

  // 6. Predictive Whale, Bot, Neural & Big Wheel Suite (9 modules from COMPLETE_PREDICTIVE_SYSTEMS_MAP.md)
  {
    id: 'bot_shape_scanner',
    name: 'Bot Shape Scanner',
    repoFile: 'aureon/bots_intelligence/aureon_bot_shape_scanner.py',
    category: 'Predictive Whale & Bot Suite',
    previousRepoStatus: 'unwired',
    frequencyHz: 1760,
    upstreamFeeds: ['binance_stream_ws', 'kraken_spot_ws', 'coinbase_exchange_ws'],
    downstreamTargets: ['bot_intelligence_profiler', 'organ/chirp_khz_bus'],
  },
  {
    id: 'bot_intelligence_profiler',
    name: 'Bot Intelligence Profiler',
    repoFile: 'aureon/bots_intelligence/aureon_bot_intelligence_profiler.py',
    category: 'Predictive Whale & Bot Suite',
    previousRepoStatus: 'unwired',
    frequencyHz: 880,
    upstreamFeeds: ['bot_shape_scanner', 'organ/orca_command_center'],
    downstreamTargets: ['strategic_warfare_scanner', 'moby_dick_whale_hunter'],
  },
  {
    id: 'moby_dick_whale_hunter',
    name: 'Moby Dick Whale Hunter',
    repoFile: 'aureon/scanners/moby_dick_whale_hunter.py',
    category: 'Predictive Whale & Bot Suite',
    previousRepoStatus: 'unwired',
    frequencyHz: 880,
    upstreamFeeds: ['whale_integration', 'bot_intelligence_profiler', 'binance_stream_ws'],
    downstreamTargets: ['unified_sniper_brain', 'organ/queen_mind', 'organ/chirp_khz_bus'],
  },
  {
    id: 'animal_momentum_scanners',
    name: 'Animal Momentum Scanners',
    repoFile: 'aureon/scanners/aureon_animal_momentum_scanners.py',
    category: 'Predictive Whale & Bot Suite',
    previousRepoStatus: 'unwired',
    frequencyHz: 741,
    upstreamFeeds: ['binance_stream_ws', 'kraken_spot_ws', 'live_momentum_hunter'],
    downstreamTargets: ['unified_sniper_brain', 'organ/chirp_khz_bus'],
  },
  {
    id: 'manipulation_detector',
    name: 'Manipulation Detector',
    repoFile: 'aureon/analytics/manipulation_detector.py',
    category: 'Predictive Whale & Bot Suite',
    previousRepoStatus: 'unwired',
    frequencyHz: 396,
    upstreamFeeds: ['organ/thermo_fluid_nexus', 'kraken_spot_ws', 'strategic_warfare_scanner'],
    downstreamTargets: ['organ/power_station_governor', 'organ/self_questioning_ai'],
  },
  {
    id: 'ftcp_detector',
    name: 'FTCP Detector',
    repoFile: 'aureon/harmonic/qgita_ftcp_detector.py',
    category: 'Predictive Whale & Bot Suite',
    previousRepoStatus: 'wired',
    frequencyHz: 711.9,
    upstreamFeeds: ['mempool.space', 'organ/btc_hydro_scanner', 'quantum_telescope'],
    downstreamTargets: ['timeline_anchor_validator', 'grand_big_wheel'],
  },
  {
    id: 'quantum_telescope',
    name: 'Quantum Telescope',
    repoFile: 'aureon/harmonic/aureon_quantum_telescope.py',
    category: 'Predictive Whale & Bot Suite',
    previousRepoStatus: 'unwired',
    frequencyHz: 852,
    upstreamFeeds: ['quantum_mirror_scanner', 'kraken_spot_ws', 'coinbase_exchange_ws'],
    downstreamTargets: ['ftcp_detector', 'grand_big_wheel', 'queen_neuron_v2'],
  },
  {
    id: 'grand_big_wheel',
    name: 'Grand Big Wheel',
    repoFile: 'aureon/queen/grand_big_wheel.py',
    category: 'Predictive Whale & Bot Suite',
    previousRepoStatus: 'partial',
    frequencyHz: 528,
    upstreamFeeds: ['quantum_telescope', 'lyra_integration', 'earth_resonance_engine', 'organ/grand_wheel'],
    downstreamTargets: ['queen_neuron_v2', 'organ/queen_mind'],
  },
  {
    id: 'queen_neuron_v2',
    name: 'Queen Neuron V2 (7-12-1)',
    repoFile: 'aureon/queen/queen_neuron_v2.py',
    category: 'Predictive Whale & Bot Suite',
    previousRepoStatus: 'unwired',
    frequencyHz: 963,
    upstreamFeeds: ['grand_big_wheel', 'nexus_predictor', 'quantum_telescope', 'organ/mycelium_synapse_mesh'],
    downstreamTargets: ['unified_decision_engine', 'organ/queen_mind', 'organ/chirp_khz_bus'],
  },
];

const CHIRP_TYPE_CODE: Record<ChirpSignalType, number> = {
  QUEEN_DECISION: 0x01,
  EXECUTION_START: 0x02,
  HFT_ORDER_QUEUED: 0x03,
  VALIDATION_PASS_1: 0x04,
  VALIDATION_PASS_2: 0x05,
  VALIDATION_PASS_3: 0x06,
  VALIDATION_COMPLETE: 0x07,
  ENIGMA_INTELLIGENCE: 0x08,
  ELEPHANT_WISDOM_LEARNED: 0x09,
  ECOSYSTEM_SCAN_COMPLETE: 0x0a,
  WAVE_ANALYSIS: 0x0b,
  WHALE_SONAR: 0x0c,
};

const SYMBOL_BYTES: Record<string, number> = {
  'BTC/USD': 0x01,
  'ETH/USD': 0x02,
  'SOL/USD': 0x03,
  'ADA/USD': 0x04,
  'NVDA': 0x05,
  'XAU/USD': 0x06,
  'MULTI': 0x0f,
};

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function sigmoid(x: number): number {
  if (x >= 18) return 1;
  if (x <= -18) return 0;
  return 1 / (1 + Math.exp(-x));
}

/**
 * Deterministic 8-byte kHz Chirp Bus encoder (16 uppercase hex characters).
 * Byte 0: 0xA5 (Aureon Chirp Magic)
 * Byte 1: ChirpSignalType code
 * Byte 2: Coherence [0..255]
 * Byte 3: Confidence [0..255]
 * Byte 4: Symbol code
 * Byte 5: Frequency bucket (Hz / 10, clamped 0..255)
 * Byte 6: Amplitude [0..255]
 * Byte 7: Cycle / timestamp rolling bucket [0..255]
 */
export function encodeChirpPacket8B(params: {
  chirpType: ChirpSignalType;
  coherence: number;
  confidence: number;
  symbol: string;
  frequencyHz: number;
  amplitude: number;
  seq: number;
}): string {
  const b0 = 0xa5;
  const b1 = CHIRP_TYPE_CODE[params.chirpType] ?? 0x01;
  const b2 = Math.round(clamp(params.coherence, 0, 1) * 255);
  const b3 = Math.round(clamp(params.confidence, 0, 1) * 255);
  const b4 = SYMBOL_BYTES[params.symbol] ?? 0x0f;
  const b5 = Math.round(clamp(params.frequencyHz / 10, 0, 255));
  const b6 = Math.round(clamp(params.amplitude, 0, 1) * 255);
  const b7 = params.seq & 0xff;
  return [b0, b1, b2, b3, b4, b5, b6, b7]
    .map((b) => b.toString(16).toUpperCase().padStart(2, '0'))
    .join('');
}

export interface GrandUnifiedStepInputs {
  organismActive: boolean;
  cycle: number;
  wsChannels: WebSocketMeshChannel[];
  microStats: {
    crossExchangeBtcSpreadBps: number;
    symbols: Array<{
      symbol: string;
      dominantVenue: string;
      tradeCount30s: number;
      freqHz: number;
      buyRatio: number;
      totalNotionalUsd: number;
      maxSingleNotionalUsd: number;
      smallOrderCount: number;
    }>;
  };
  btcHydro: BtcHydroPipelineSnapshot;
  thermoFluid: ThermoFluidSnapshot;
  planetaryRadar: PlanetaryRadarSnapshot;
  brain: {
    coherence: number;
    lambda: number;
    schumannHz: number;
    qgitaFtcpCount: number;
    lighthouseActive: boolean;
  };
  portfolio: {
    totalEquityUsd: number;
    cashAvailableUsd: number;
    harvesterTreasuryUsd: number;
    pnlTotalUsd: number;
    positions: MarketPosition[];
    tickers: MarketTicker[];
    whaleSignals: WhaleBotSignal[];
  };
  hncGears?: HncGearTrainSnapshot;
  nativeIntel?: {
    volatilityRisk: number;
    geoRisk: number;
    fearGreedValue: number;
    btcDominancePct: number;
    giniCoefficient: number;
    ltScore: number;
  };
  cognitiveFeedback?: {
    wisdomScore: number;
    fusedProbUp: number;
    patternSimilarity: number;
    councilDecision: string;
  };
  runningOrganNames?: ReadonlySet<string>;
  nowIso?: string;
}

export class GrandUnifiedNexusEngine {
  private pausedAdapters = new Set<string>();
  private adapterPacketCounts = new Map<string, number>();
  private synapsePacketCounts = new Map<string, number>();

  private chirpSeq = 0;
  private totalChirpsEmitted = 0;
  private recentChirps: ChirpSignalPacket[] = [];

  // Queen Neuron V2 (7-12-1 MLP) deterministic harmonic weights (ZERO Math.random())
  private w1: number[][];
  private b1: number[];
  private w2: number[];
  private b2: number;
  private trainedExamples = 0;
  private joyAmplifiedUpdates = 0;
  private seenMaturedForecastIds = new Set<string>();

  // Aureon Power Station conservation counters
  private powerCycles = 0;
  private cumulativeDrainsBlockedUsd = 0;
  private lastAntiManipCount = 0;
  private lastPhantomVeto = false;

  private latestSnapshot: GrandUnifiedMeshSnapshot | null = null;

  constructor() {
    // Initialize 12x7 input->hidden weights deterministically using golden-ratio harmonic phase basis
    this.w1 = Array.from({ length: 12 }, (_, h) =>
      Array.from({ length: 7 }, (__, i) => {
        const phase = ((h + 1) * (i + 2) * PHI) % 1.0;
        // Positive harmonic bias aligned with positive coherence/happiness signals
        return Number((0.09 + (phase - 0.35) * 0.22).toFixed(5));
      })
    );
    this.b1 = Array.from({ length: 12 }, (_, h) =>
      Number((-0.08 + ((h * INV_PHI) % 0.18)).toFixed(5))
    );
    this.w2 = Array.from({ length: 12 }, (_, h) =>
      Number((h % 4 === 3 ? -0.14 : 0.16 + (h % 3) * 0.045).toFixed(5))
    );
    this.b2 = -0.32;

    for (const spec of INTELLIGENCE_ADAPTER_SPECS) {
      this.adapterPacketCounts.set(spec.id, 1);
    }
  }

  public toggleAdapter(id: string): { id: string; liveStatus: 'ONLINE_WIRED' | 'PAUSED' } | null {
    const spec = INTELLIGENCE_ADAPTER_SPECS.find((s) => s.id === id);
    if (!spec) return null;
    if (this.pausedAdapters.has(id)) {
      this.pausedAdapters.delete(id);
      return { id, liveStatus: 'ONLINE_WIRED' };
    }
    this.pausedAdapters.add(id);
    return { id, liveStatus: 'PAUSED' };
  }

  public healAllAdapters(): string[] {
    const healed = [...this.pausedAdapters].map((id) => `adapter/${id}`);
    this.pausedAdapters.clear();
    return healed;
  }

  public getPausedAdapterCount(): number {
    return this.pausedAdapters.size;
  }

  private forwardNeuronV2(
    inputs7D: [number, number, number, number, number, number, number],
    subconsciousBias: number
  ): {
    hidden: number[];
    hiddenActivationsActive: number;
    rawLogit: number;
    confidenceOutput: number;
  } {
    const hidden = this.w1.map((row, h) => {
      let sum = this.b1[h];
      for (let i = 0; i < 7; i++) {
        sum += row[i] * inputs7D[i];
      }
      return sum > 0 ? sum : 0; // ReLU
    });
    const hiddenActivationsActive = hidden.filter((v) => v > 0.001).length;
    let rawLogit = this.b2;
    for (let h = 0; h < 12; h++) {
      rawLogit += this.w2[h] * hidden[h];
    }
    const biasedLogit = rawLogit * subconsciousBias + (subconsciousBias - 1.0) * 1.4;
    const confidenceOutput = Number(clamp(sigmoid(biasedLogit), 0.001, 0.999).toFixed(4));
    return { hidden, hiddenActivationsActive, rawLogit, confidenceOutput };
  }

  private trainNeuronV2OnMaturedOutcomes(
    btcHydro: BtcHydroPipelineSnapshot,
    inputs7D: [number, number, number, number, number, number, number],
    joyFrequency: number,
    subconsciousBias: number
  ): void {
    const ledger = btcHydro.validation.validatedLedger;
    if (!ledger.length) return;

    const baseLr = 0.01;
    const effectiveLr = baseLr * subconsciousBias;

    for (let idx = ledger.length - 1; idx >= 0; idx--) {
      const receipt = ledger[idx];
      if (this.seenMaturedForecastIds.has(receipt.forecastId)) continue;
      this.seenMaturedForecastIds.add(receipt.forecastId);
      if (this.seenMaturedForecastIds.size > 400) {
        const first = this.seenMaturedForecastIds.values().next().value;
        if (first) this.seenMaturedForecastIds.delete(first);
      }

      const target = receipt.hit ? 1.0 : 0.0;
      const fwd = this.forwardNeuronV2(inputs7D, subconsciousBias);
      const err = target - fwd.confidenceOutput;
      const joyGain = receipt.hit ? 1.0 + 0.5 * joyFrequency : 0.8;
      const gradOut = err * fwd.confidenceOutput * (1 - fwd.confidenceOutput) * joyGain;

      for (let h = 0; h < 12; h++) {
        const prevW2 = this.w2[h];
        this.w2[h] = clamp(this.w2[h] + effectiveLr * gradOut * fwd.hidden[h], -2.5, 2.5);
        if (fwd.hidden[h] > 0) {
          const gradH = gradOut * prevW2;
          this.b1[h] = clamp(this.b1[h] + effectiveLr * gradH, -1.5, 1.5);
          for (let i = 0; i < 7; i++) {
            this.w1[h][i] = clamp(
              this.w1[h][i] + effectiveLr * gradH * inputs7D[i],
              -2.5,
              2.5
            );
          }
        }
      }
      this.b2 = clamp(this.b2 + effectiveLr * gradOut, -1.8, 1.8);
      this.trainedExamples += 1;
      if (receipt.hit) this.joyAmplifiedUpdates += 1;
    }
  }

  private emitChirp(params: {
    chirpType: ChirpSignalType;
    sourceOrgan: string;
    targetOrgan: string;
    symbol: string;
    frequencyHz: number;
    coherence: number;
    confidence: number;
    amplitude: number;
    nowIso: string;
  }): ChirpSignalPacket {
    this.chirpSeq += 1;
    this.totalChirpsEmitted += 1;
    const packetHex8B = encodeChirpPacket8B({
      chirpType: params.chirpType,
      coherence: params.coherence,
      confidence: params.confidence,
      symbol: params.symbol,
      frequencyHz: params.frequencyHz,
      amplitude: params.amplitude,
      seq: this.chirpSeq,
    });
    const pkt: ChirpSignalPacket = {
      id: `chirp-${String(this.chirpSeq).padStart(5, '0')}`,
      chirpType: params.chirpType,
      sourceOrgan: params.sourceOrgan,
      targetOrgan: params.targetOrgan,
      symbol: params.symbol,
      frequencyHz: params.frequencyHz,
      coherence: Number(params.coherence.toFixed(4)),
      confidence: Number(params.confidence.toFixed(4)),
      amplitude: Number(params.amplitude.toFixed(3)),
      packetHex8B,
      timestamp: params.nowIso,
    };
    this.recentChirps.unshift(pkt);
    if (this.recentChirps.length > 18) {
      this.recentChirps.length = 18;
    }
    return pkt;
  }

  public step(inp: GrandUnifiedStepInputs): GrandUnifiedMeshSnapshot {
    const nowIso = inp.nowIso ?? new Date().toISOString();
    const connectedStreams = inp.wsChannels.filter((c) => c.connected).length;
    const totalFramesIngested = inp.wsChannels.reduce((acc, c) => acc + c.framesReceived, 0);
    const aggregateCadenceHz = Number(
      inp.wsChannels.reduce((acc, c) => acc + c.cadenceHz, 0).toFixed(2)
    );

    // 1. Predictive Bot Shape & Moby Dick 3-Harpoon / Batten Matrix 4th-Pass
    const hydroPUp = inp.btcHydro.signal.pUp20s;
    const hydroPDown = inp.btcHydro.signal.pDown20s;
    const phantomVeto = inp.btcHydro.signal.phantomVeto;

    const botShapes: BotShapeDetection[] = inp.microStats.symbols.map((symStat) => {
      const directionalTilt = Math.abs(symStat.buyRatio - 0.5);
      let classification: BotShapeDetection['classification'] = 'ORGANIC_FLOW';
      if (symStat.freqHz >= 2.2) {
        classification = 'HFT_ALGO';
      } else if (
        inp.btcHydro.filters.status !== 'PASS' &&
        symStat.symbol === 'BTC/USD' &&
        directionalTilt < 0.08
      ) {
        classification = 'MM_SPOOF';
      } else if (directionalTilt >= 0.16 && symStat.tradeCount30s >= 3) {
        classification = 'ACCUMULATION_BOT';
      }

      const rawConf = clamp(
        0.52 +
          Math.min(0.24, symStat.tradeCount30s / 80) +
          directionalTilt * 0.42 +
          (connectedStreams >= 2 ? 0.06 : 0),
        0.4,
        0.98
      );

      // Moby Dick 3 Harpoons:
      // #1 Active real-time microstructure stream
      const h1 = symStat.tradeCount30s >= 2 || totalFramesIngested > 0;
      // #2 Directional coherence between live taker flow and 20s probability vector
      const h2 =
        (symStat.buyRatio >= 0.54 && hydroPUp >= hydroPDown) ||
        (symStat.buyRatio <= 0.46 && hydroPDown > hydroPUp) ||
        inp.btcHydro.signal.surgeWindowRho >= 0.8;
      // #3 Golden ratio confidence threshold (> 0.618) with zero Phantom spoof veto
      const h3 = rawConf >= INV_PHI && !phantomVeto && classification !== 'MM_SPOOF';
      const harpoonCount = (h1 ? 1 : 0) + (h2 ? 1 : 0) + (h3 ? 1 : 0);

      const battenFourthPass: BotShapeDetection['battenFourthPass'] =
        harpoonCount === 3 && inp.brain.coherence >= 0.85 && inp.organismActive
          ? 'READY_EXECUTE'
          : harpoonCount === 3
            ? 'QUEEN_GATED'
            : 'AWAITING_HARPOONS';

      const nextWaveEtaSec =
        symStat.freqHz > 0.05
          ? Number(clamp(12 / symStat.freqHz, 2.5, 45).toFixed(1))
          : 30.0;

      return {
        symbol: symStat.symbol,
        venue: symStat.dominantVenue,
        measuredFreqHz: symStat.freqHz,
        classification,
        activityCount: symStat.tradeCount30s,
        buyRatio: symStat.buyRatio,
        harpoonCount,
        battenFourthPass,
        nextWaveEtaSec,
        confidence: Number(rawConf.toFixed(3)),
      };
    });

    const threeHarpoonLockCount = botShapes.filter((b) => b.harpoonCount === 3).length;
    const battenFourthPassReady = botShapes.some((b) => b.battenFourthPass === 'READY_EXECUTE');

    // 2. Animal Momentum Scanners (Wolf Pack, Lion Hunt, Ant Colony, Hummingbird)
    const btcMicro = inp.microStats.symbols[0] ?? {
      symbol: 'BTC/USD',
      dominantVenue: 'Kraken',
      tradeCount30s: 0,
      freqHz: 0,
      buyRatio: 0.5,
      totalNotionalUsd: 0,
      maxSingleNotionalUsd: 0,
      smallOrderCount: 0,
    };
    const totalSmallOrders = inp.microStats.symbols.reduce((a, s) => a + s.smallOrderCount, 0);
    const topWhalePrint = inp.portfolio.whaleSignals[0];
    const maxPrintUsd = Math.max(
      btcMicro.maxSingleNotionalUsd,
      topWhalePrint?.impactUsd ?? 0
    );
    const btcSpreadBps = inp.portfolio.tickers[0]?.spreadBps ?? 1.2;

    const animalScanners: AnimalScannerReadout[] = [
      {
        scanner: 'Wolf Pack',
        repoModule: 'aureon/scanners/aureon_animal_momentum_scanners.py::WolfPack',
        targetSymbol: 'BTC/USD',
        state:
          connectedStreams >= 3 && Math.abs(inp.btcHydro.takerFlow5s) >= 0.25
            ? 'TRIGGERED'
            : connectedStreams >= 2
              ? 'STALKING'
              : 'OBSERVING',
        intensity: Number(
          clamp(0.45 + connectedStreams * 0.11 + Math.abs(inp.btcHydro.takerFlow5s) * 0.22, 0, 0.99).toFixed(3)
        ),
        leadDetail: `${connectedStreams}/4 live venues synchronized · cross-venue spread ${inp.microStats.crossExchangeBtcSpreadBps.toFixed(2)} bps`,
      },
      {
        scanner: 'Lion Hunt',
        repoModule: 'aureon/scanners/aureon_animal_momentum_scanners.py::LionApex',
        targetSymbol: topWhalePrint?.symbol ?? 'BTC/USD',
        state:
          maxPrintUsd >= 25_000
            ? 'TRIGGERED'
            : maxPrintUsd >= 5_000
              ? 'STALKING'
              : 'OBSERVING',
        intensity: Number(clamp(0.4 + Math.log10(Math.max(100, maxPrintUsd)) / 10, 0, 0.99).toFixed(3)),
        leadDetail: `Apex block print $${Math.round(maxPrintUsd).toLocaleString()} (${topWhalePrint ? `${topWhalePrint.venue} #${topWhalePrint.primaryTradeId}` : btcMicro.dominantVenue})`,
      },
      {
        scanner: 'Ant Colony',
        repoModule: 'aureon/scanners/aureon_animal_momentum_scanners.py::AntSwarm',
        targetSymbol: 'MULTI',
        state:
          totalSmallOrders >= 12
            ? 'ACCUMULATING'
            : totalSmallOrders >= 3
              ? 'STALKING'
              : 'OBSERVING',
        intensity: Number(clamp(0.38 + Math.min(0.58, totalSmallOrders / 45), 0, 0.98).toFixed(3)),
        leadDetail: `${totalSmallOrders} micro-lot fills (<$750) across BTC, ETH, SOL, ADA in last 30s`,
      },
      {
        scanner: 'Hummingbird',
        repoModule: 'aureon/scanners/aureon_animal_momentum_scanners.py::Hummingbird',
        targetSymbol: 'BTC/USD',
        state:
          btcSpreadBps <= 2.5 && aggregateCadenceHz >= 0.5
            ? 'TRIGGERED'
            : 'OBSERVING',
        intensity: Number(clamp(0.92 - btcSpreadBps * 0.04, 0.35, 0.99).toFixed(3)),
        leadDetail: `L2 micro-spread ${btcSpreadBps.toFixed(2)} bps · WS mesh cadence ${aggregateCadenceHz.toFixed(2)} Hz`,
      },
    ];

    // 3. Quantum Telescope (5 Platonic Solids) -> Grand Big Wheel (5 Pillars) -> Queen Neuron V2 (7-12-1)
    const obiAbs = Math.abs(inp.btcHydro.orderbookImbalance);
    const flowAbs = Math.abs(inp.btcHydro.takerFlow5s);
    const dominantPlatonicSolid: GrandBigWheelNeuronState['quantumTelescope']['dominantPlatonicSolid'] =
      inp.brain.coherence >= 0.92 && obiAbs < 0.25
        ? 'DODECAHEDRON'
        : flowAbs >= 0.45
          ? 'ICOSAHEDRON'
          : inp.btcHydro.signal.qgitaFtcpActive
            ? 'TETRAHEDRON'
            : obiAbs >= 0.35
              ? 'OCTAHEDRON'
              : 'HEXAHEDRON';

    const beamCoherence = Number(
      clamp(0.55 * inp.brain.coherence + 0.45 * inp.btcHydro.signal.surgeWindowRho, 0.5, 0.995).toFixed(4)
    );
    const spectrumProbUp = Number(
      clamp(
        0.6 * inp.btcHydro.nexus.attractorProbUp +
          0.4 * (inp.thermoFluid.assets[0]?.micro20sProbs[0] ?? 0.34),
        0.05,
        0.95
      ).toFixed(4)
    );

    const dreamProgress = Number(
      clamp(0.68 + Math.log10(Math.max(1000, inp.portfolio.totalEquityUsd)) / 24, 0.5, 0.98).toFixed(4)
    );
    const loveResonance = Number(clamp(0.528 + 0.42 * inp.brain.coherence, 0.5, 0.99).toFixed(4));
    const gaiaAlignment = Number(
      clamp(1.0 - Math.abs(inp.brain.schumannHz - 7.83) / 0.55, 0.55, 1.0).toFixed(4)
    );
    const joyFrequency = Number(
      clamp(
        0.64 +
          0.22 * Math.max(0, inp.btcHydro.validation.rawBrierSkill + 0.25) +
          (inp.portfolio.pnlTotalUsd >= 0 ? 0.06 : -0.04),
        0.45,
        0.99
      ).toFixed(4)
    );
    const purposeClarity = inp.organismActive ? 1.0 : 0.5;

    // Golden-ratio weighted composite Happiness Quotient in [0, 1]
    const wSum = PHI + 1.3 + 1.15 + 1.2 + 1.0;
    const happinessQuotient = Number(
      clamp(
        (PHI * loveResonance +
          1.3 * joyFrequency +
          1.15 * gaiaAlignment +
          1.2 * dreamProgress +
          1.0 * purposeClarity) /
          wSum,
        0.45,
        0.995
      ).toFixed(4)
    );
    const subconsciousBias = Number((1.0 + 0.14 * happinessQuotient).toFixed(4));

    const totalAdapters = INTELLIGENCE_ADAPTER_SPECS.length;
    const onlineAdapters = totalAdapters - this.pausedAdapters.size;
    const myceliumCoherence = Number(
      clamp((onlineAdapters / totalAdapters) * inp.brain.coherence, 0, 0.998).toFixed(4)
    );
    const wisdomScore =
      inp.cognitiveFeedback !== undefined
        ? Number(clamp(inp.cognitiveFeedback.wisdomScore, 0.35, 0.99).toFixed(4))
        : Number(
            clamp(
              0.62 +
                Math.min(0.28, inp.btcHydro.gradedCount / 120) +
                Math.max(-0.1, inp.btcHydro.validation.rawBrierSkill * 0.25),
              0.45,
              0.98
            ).toFixed(4)
          );

    const nexusProbInput =
      inp.cognitiveFeedback !== undefined
        ? Number(clamp(inp.cognitiveFeedback.fusedProbUp, 0.01, 0.99).toFixed(4))
        : Number(inp.btcHydro.nexus.attractorProbUp.toFixed(4));

    const inputs7D: [number, number, number, number, number, number, number] = [
      nexusProbInput,
      wisdomScore,
      beamCoherence,
      gaiaAlignment,
      loveResonance,
      myceliumCoherence,
      happinessQuotient,
    ];

    this.trainNeuronV2OnMaturedOutcomes(inp.btcHydro, inputs7D, joyFrequency, subconsciousBias);
    const neuronFwd = this.forwardNeuronV2(inputs7D, subconsciousBias);
    const effectiveLearningRate = Number((0.01 * subconsciousBias).toFixed(5));
    const neuronDecision: GrandBigWheelNeuronState['queenNeuronV2']['decision'] =
      !inp.organismActive || phantomVeto || neuronFwd.confidenceOutput < 0.45
        ? 'AVOID_DRAIN'
        : neuronFwd.confidenceOutput >= 0.68 && battenFourthPassReady
          ? 'STRONG_BUY'
          : 'HOLD_WATCH';

    const grandWheelNeuron: GrandBigWheelNeuronState = {
      quantumTelescope: {
        dominantPlatonicSolid,
        beamCoherence,
        symbolsObserved: Math.max(inp.portfolio.tickers.length, inp.thermoFluid.assets.length),
        spectrumProbUp,
      },
      fivePillars: {
        dreamProgress,
        loveResonance,
        gaiaAlignment,
        joyFrequency,
        purposeClarity,
      },
      happinessQuotient,
      subconsciousBias,
      queenNeuronV2: {
        architecture: '7-12-1',
        inputs7D,
        hiddenActivationsActive: neuronFwd.hiddenActivationsActive,
        baseLearningRate: 0.01,
        effectiveLearningRate,
        confidenceOutput: neuronFwd.confidenceOutput,
        decision: neuronDecision,
        trainedExamples: this.trainedExamples,
        joyAmplifiedUpdates: this.joyAmplifiedUpdates,
      },
    };

    // 4. Evaluate all 48 Canonical Repository Intelligence Adapters with True Topological DAG Propagation
    const signedHydro = inp.btcHydro.signal.pUp20s - inp.btcHydro.signal.pDown20s;
    const thermoLead = inp.thermoFluid.assets[0];
    const thermoFlux = thermoLead?.energyFluxDiv ?? 0;
    const harmonicTilt = (inp.brain.coherence - 0.85) * 2.2;
    const trinityScore = inp.hncGears?.trinity.alignmentScore ?? inp.brain.coherence;
    const battenClarity = inp.hncGears?.batten3Pass.clarityScore ?? 3.8;
    const dft528Disp = inp.hncGears?.dftSpectrum.natural528Dispersion ?? 0.84;
    const dftDomHz = inp.hncGears?.dftSpectrum.dominantBandHz ?? 7.83;
    const vote7Buy = inp.hncGears?.observer.stageTBuyVote7 ?? 'NEUTRAL';
    const kellyBuf = inp.hncGears?.observer.stageYKellyBufferMult ?? 1.0;
    const fearGreedNorm = ((inp.nativeIntel?.fearGreedValue ?? 50) - 50) / 50;
    const volRisk = inp.nativeIntel?.volatilityRisk ?? clamp(Math.abs(inp.thermoFluid.vixTermRatio - 1) * 2, 0, 1);
    const geoRisk = inp.nativeIntel?.geoRisk ?? clamp(inp.thermoFluid.geopoliticalShockZ / 3.5, 0, 1);
    const crossSpreadNorm = clamp(inp.microStats.crossExchangeBtcSpreadBps / 25, 0, 1);

    // Build external feed signal lookup so every upstreamFeed edge resolves to real live telemetry
    const wsScoreById = new Map<string, { active: boolean; signal: number }>();
    for (const ch of inp.wsChannels) {
      const chSym = inp.microStats.symbols.find((s) => s.dominantVenue === ch.venue) ?? btcMicro;
      wsScoreById.set(ch.id, {
        active: ch.connected || ch.framesReceived > 0,
        signal: clamp((chSym.buyRatio - 0.5) * 1.6, -0.95, 0.95),
      });
    }
    const externalSourceMap: Record<string, { active: boolean; signal: number }> = {
      'organ/btc_hydro_scanner': { active: inp.btcHydro.organRunning, signal: clamp(signedHydro * 1.6, -1, 1) },
      'organ/thermo_fluid_nexus': { active: inp.thermoFluid.organRunning, signal: clamp(thermoFlux * 0.85, -1, 1) },
      'organ/hnc_core': { active: inp.organismActive, signal: clamp((trinityScore - 0.65) * 1.8, -1, 1) },
      'organ/sero_space_weather': {
        active: inp.thermoFluid.helioBath.sources.length > 0 || inp.organismActive,
        signal: clamp(0.35 - inp.thermoFluid.helioBath.tSolar * 0.7, -1, 1),
      },
      'organ/solar_system_collector': {
        active: inp.organismActive,
        signal: clamp(0.3 - inp.thermoFluid.helioBath.earthDirectedCmes * 0.25, -1, 1),
      },
      'organ/schumann_real_daemon': { active: inp.organismActive, signal: clamp((gaiaAlignment - 0.7) * 1.6, -1, 1) },
      'organ/orca_command_center': {
        active: inp.organismActive,
        signal: clamp(inp.planetaryRadar.globalNetEnergyUsd / 4_000_000, -0.95, 0.95),
      },
      'organ/mycelium_synapse_mesh': { active: inp.organismActive, signal: clamp((myceliumCoherence - 0.65) * 1.8, -1, 1) },
      'organ/chirp_khz_bus': { active: inp.organismActive, signal: clamp(signedHydro * 1.1 + harmonicTilt * 0.3, -1, 1) },
      'organ/knowledge_pulse_feeder': { active: inp.organismActive, signal: clamp((wisdomScore - 0.6) * 1.5, -1, 1) },
      'organ/_temporal_refresh_loop': { active: inp.organismActive, signal: clamp(thermoFlux * 0.6 + signedHydro * 0.5, -1, 1) },
      'organ/grand_wheel': { active: inp.organismActive, signal: clamp((happinessQuotient - 0.55) * 1.6, -1, 1) },
      'organ/unity_supervisor': { active: inp.organismActive, signal: inp.organismActive ? 0.42 : 0 },
      'organ/heartbeat_daemon': { active: inp.organismActive, signal: inp.organismActive ? 0.36 : 0 },
      'mempool.space': {
        active: inp.btcHydro.macroValve.source === 'MEMPOOL_SPACE_LIVE',
        signal: clamp(-inp.btcHydro.signal.macroStressScalar * 0.8, -1, 1),
      },
      'Yahoo Macro': { active: inp.thermoFluid.vixSpot > 0, signal: clamp((1.03 - inp.thermoFluid.vixTermRatio) * 1.8, -1, 1) },
      'USGS Seismic Live': {
        active: inp.planetaryRadar.geophysics.seismicSource === 'USGS_LIVE',
        signal: clamp(0.25 - inp.planetaryRadar.geophysics.maxQuakeMag * 0.03, -0.8, 0.8),
      },
      'NOAA Kp Live': {
        active: inp.planetaryRadar.geophysics.kpSource === 'NOAA_SWPC_LIVE',
        signal: clamp(0.32 - inp.planetaryRadar.geophysics.kpIndex * 0.06, -0.9, 0.9),
      },
    };

    // Pass 1: Compute domain-specific intrinsic telemetry scores & live readouts for ALL 48 repository modules
    const intrinsicById = new Map<
      string,
      { paused: boolean; intrinsicScore: number; baseConf: number; readout: string; packets: number }
    >();

    for (const spec of INTELLIGENCE_ADAPTER_SPECS) {
      const isPaused = !inp.organismActive || this.pausedAdapters.has(spec.id);
      const prevCount = this.adapterPacketCounts.get(spec.id) ?? 1;
      const nextCount = isPaused ? prevCount : prevCount + 1;
      this.adapterPacketCounts.set(spec.id, nextCount);

      let intrinsicScore = 0;
      let baseConf = clamp(0.68 + inp.brain.coherence * 0.24, 0.5, 0.99);
      let readout = '';

      switch (spec.id) {
        case 'battlefield_intel': {
          intrinsicScore = inp.btcHydro.orderbookImbalance * 0.75 + inp.btcHydro.takerFlow5s * 0.55;
          baseConf = clamp(0.72 + (1 - crossSpreadNorm) * 0.22, 0.55, 0.98);
          readout = `L2 OBI=${inp.btcHydro.orderbookImbalance.toFixed(3)} · 5s Taker=${inp.btcHydro.takerFlow5s.toFixed(2)} · Spread=${btcSpreadBps.toFixed(2)} bps`;
          break;
        }
        case 'margin_eta_predictor': {
          const leadEta = botShapes[0]?.nextWaveEtaSec ?? 20.0;
          intrinsicScore = signedHydro * 1.25 * clamp(20 / Math.max(5, leadEta), 0.5, 1.4);
          readout = `Next micro-wave ETA ${leadEta.toFixed(1)}s · P(+20s ↑)=${(hydroPUp * 100).toFixed(1)}% · Buf ${kellyBuf.toFixed(2)}x`;
          break;
        }
        case 'dynamic_take_profit': {
          const tpBps = Number((Math.max(4.5, btcSpreadBps * 3.2 + volRisk * 18) * inp.thermoFluid.helioBath.diffusivityMult).toFixed(1));
          intrinsicScore = thermoFlux * 0.65 + signedHydro * 0.55 - volRisk * 0.25;
          readout = `Adaptive TP target +${tpBps} bps · Diffusivity ${inp.thermoFluid.helioBath.diffusivityMult.toFixed(2)}x · VolRisk ${(volRisk * 100).toFixed(0)}%`;
          break;
        }
        case 'margin_wave_rider': {
          intrinsicScore = thermoFlux * 0.7 + inp.btcHydro.takerFlow5s * 0.45;
          readout = `Riding ${inp.thermoFluid.crossFlows[0]?.from ?? 'Crypto'}->${inp.thermoFluid.crossFlows[0]?.to ?? 'Equities'} J=${(inp.thermoFluid.crossFlows[0]?.flowRateJ ?? 0).toFixed(3)}`;
          break;
        }
        case 'stallion_multiverse': {
          const betaMem = inp.hncGears?.observer.betaMemory ?? 0.88;
          intrinsicScore = (inp.btcHydro.nexus.attractorProbUp - 0.5) * 1.7 + (betaMem - 0.85) * 0.6;
          readout = `Attractor ${inp.btcHydro.nexus.attractorState} (${(inp.btcHydro.nexus.attractorProbUp * 100).toFixed(1)}%) · β=${betaMem.toFixed(3)}`;
          break;
        }
        case 'multiverse_learning_bridge': {
          const skill = inp.btcHydro.validation.rawBrierSkill;
          intrinsicScore = signedHydro * (0.8 + Math.max(0, skill)) + (wisdomScore - 0.65) * 0.7;
          readout = `TKB ${inp.btcHydro.queen.tkbLog.length} episodes · Brier skill ${(skill * 100).toFixed(1)}% · ECE ${inp.btcHydro.validation.expectedCalibrationError.toFixed(2)}%`;
          break;
        }
        case 'autonomous_orchestrator': {
          intrinsicScore = (trinityScore - 0.65) * 1.4 + signedHydro * 0.6;
          baseConf = clamp(onlineAdapters / totalAdapters, 0.5, 0.99);
          readout = `Governing ${onlineAdapters}/${totalAdapters} adapters · HNC Vote7=${vote7Buy} · KellyBuf=${kellyBuf.toFixed(2)}x`;
          break;
        }
        case 'macro_intelligence': {
          intrinsicScore = fearGreedNorm * 0.55 + (1.02 - inp.thermoFluid.vixTermRatio) * 1.4 - geoRisk * 0.45;
          readout = `F&G=${inp.nativeIntel?.fearGreedValue ?? 50} · VIX ${inp.thermoFluid.vixSpot.toFixed(2)} (${inp.thermoFluid.vixTermRatio.toFixed(2)}x) · US10Y ${inp.thermoFluid.us10yYieldPct.toFixed(2)}%`;
          break;
        }
        case 'aureon_seer': {
          const combR = inp.hncGears?.masterFormula.lighthouseCombR ?? 0.88;
          intrinsicScore = (spectrumProbUp - 0.5) * 1.65 + (combR - 0.75) * 0.6;
          baseConf = combR;
          readout = `Lighthouse comb R(τ)=${combR.toFixed(3)} · Λ(t)=${inp.brain.lambda.toFixed(4)} · P(↑)=${(spectrumProbUp * 100).toFixed(1)}%`;
          break;
        }
        case 'seer_integration': {
          intrinsicScore = (spectrumProbUp - 0.5) * 1.5 + harmonicTilt * 0.4;
          readout = `Chirp 0x${this.recentChirps[0]?.packetHex8B ?? 'A501E8C40160AA01'} · Trinity ${(trinityScore * 100).toFixed(1)}%`;
          break;
        }
        case 'lyra_integration': {
          intrinsicScore = (dft528Disp - 0.5) * 1.1 + (gaiaAlignment - 0.75) * 0.9;
          baseConf = clamp(0.65 + dft528Disp * 0.32, 0.55, 0.99);
          readout = `528 Hz dispersion ${(dft528Disp * 100).toFixed(1)}% vs 440 Hz sync ${((inp.hncGears?.dftSpectrum.extraction440PhaseSync ?? 0.16) * 100).toFixed(1)}%`;
          break;
        }
        case 'war_strategy': {
          const lt = inp.nativeIntel?.ltScore ?? 4.2;
          intrinsicScore = inp.btcHydro.orderbookImbalance * 0.6 + signedHydro * 0.7 - (lt > 8 ? 0.3 : 0);
          readout = `Forensic LT=${lt.toFixed(2)} · Gini=${(inp.nativeIntel?.giniCoefficient ?? 0.35).toFixed(3)} · Cross-spread ${inp.microStats.crossExchangeBtcSpreadBps.toFixed(2)} bps`;
          break;
        }
        case 'unified_sniper_brain': {
          intrinsicScore = signedHydro * 1.35 + (battenFourthPassReady ? 0.22 : -0.05);
          baseConf = clamp(0.62 + threeHarpoonLockCount * 0.09, 0.55, 0.98);
          readout = `Harpoons ${threeHarpoonLockCount}/4 · Batten 4th-pass ${battenFourthPassReady ? 'ARMED' : 'HOLD'} · Gate ${inp.btcHydro.unifiedMarginGate.verdict}`;
          break;
        }
        case 'nexus_predictor': {
          intrinsicScore = (inp.btcHydro.nexus.attractorProbUp - 0.5) * 1.85;
          baseConf = clamp(0.66 + Math.abs(inp.btcHydro.nexus.attractorProbUp - 0.5) * 0.65, 0.55, 0.98);
          readout = `Fixed-point P*=${(inp.btcHydro.nexus.attractorProbUp * 100).toFixed(1)}% (${inp.btcHydro.nexus.attractorState}) · Stress Δ=${inp.btcHydro.nexus.stressContribution.toFixed(3)}`;
          break;
        }
        case 'lattice_engine': {
          intrinsicScore = (inp.brain.coherence - 0.84) * 2.4;
          baseConf = inp.brain.coherence;
          readout = `9-Node Auris Γ=${inp.brain.coherence.toFixed(5)} · Prime Seal ${((inp.hncGears?.masterFormula.primeSealConcordance ?? 0.91) * 100).toFixed(1)}%`;
          break;
        }
        case 'atn_monitor': {
          const sync440 = inp.hncGears?.dftSpectrum.extraction440PhaseSync ?? 0.16;
          intrinsicScore = sync440 >= 0.58 ? -0.62 : 0.32 - sync440 * 0.4;
          readout = `440 Hz extraction monitor: ${(sync440 * 100).toFixed(1)}% phase-sync (${sync440 >= 0.58 ? 'ALERT_PARASITIC' : 'CLEAN_DISPERSION'})`;
          break;
        }
        case 'unified_intelligence_registry': {
          intrinsicScore = signedHydro * 0.75 + thermoFlux * 0.45 + (trinityScore - 0.7) * 0.8;
          baseConf = clamp(onlineAdapters / totalAdapters, 0.5, 0.995);
          readout = `Registry indexing ${onlineAdapters}/${totalAdapters} active repo adapters across 6 layers`;
          break;
        }
        case 'unified_decision_engine': {
          intrinsicScore = (neuronFwd.confidenceOutput - 0.5) * 1.4 + signedHydro * 0.7 - (phantomVeto ? 0.5 : 0);
          baseConf = neuronFwd.confidenceOutput;
          readout = `Decision=${inp.btcHydro.unifiedMarginGate.verdict} · Vote7=${vote7Buy} · Neuron=${(neuronFwd.confidenceOutput * 100).toFixed(1)}%`;
          break;
        }
        case 'margin_harmonic_scanner': {
          intrinsicScore = inp.btcHydro.orderbookImbalance * 0.65 + (dft528Disp - 0.5) * 0.8;
          readout = `DFT dom ${dftDomHz} Hz · Clarity ${battenClarity.toFixed(2)}/5 · L2 Bid/Ask $${inp.btcHydro.bestBid.toFixed(0)}/$${inp.btcHydro.bestAsk.toFixed(0)}`;
          break;
        }
        case 'quantum_mirror_scanner': {
          const ethSym = inp.microStats.symbols.find((s) => s.symbol === 'ETH/USD') ?? btcMicro;
          const mirrorCorr = 1 - Math.abs(btcMicro.buyRatio - ethSym.buyRatio);
          intrinsicScore = ((btcMicro.buyRatio + ethSym.buyRatio) / 2 - 0.5) * 1.7;
          baseConf = clamp(0.6 + mirrorCorr * 0.36, 0.55, 0.98);
          readout = `BTC/ETH mirror coherence ${(mirrorCorr * 100).toFixed(1)}% · Buy ratios ${(btcMicro.buyRatio * 100).toFixed(0)}% / ${(ethSym.buyRatio * 100).toFixed(0)}%`;
          break;
        }
        case 'global_wave_scanner': {
          intrinsicScore = thermoFlux * 0.75 + signedHydro * 0.5;
          readout = `5-basin energy flux ∇·J=${thermoFlux >= 0 ? '+' : ''}${thermoFlux.toFixed(3)} · ${connectedStreams}/4 WS streams`;
          break;
        }
        case 'strategic_warfare_scanner': {
          const spoofBots = botShapes.filter((b) => b.classification === 'MM_SPOOF' || b.classification === 'HFT_ALGO').length;
          intrinsicScore = signedHydro * 0.85 - spoofBots * 0.14;
          readout = `${spoofBots}/4 venues showing HFT/spoof signature · Verified firm clusters=${inp.planetaryRadar.firms.length}`;
          break;
        }
        case 'live_momentum_hunter': {
          const solSym = inp.microStats.symbols.find((s) => s.symbol === 'SOL/USD') ?? btcMicro;
          const adaSym = inp.microStats.symbols.find((s) => s.symbol === 'ADA/USD') ?? btcMicro;
          intrinsicScore = ((btcMicro.buyRatio + solSym.buyRatio + adaSym.buyRatio) / 3 - 0.5) * 1.85;
          readout = `30s tape velocity: BTC ${btcMicro.freqHz}Hz · SOL ${solSym.freqHz}Hz · ADA ${adaSym.freqHz}Hz`;
          break;
        }
        case 'mega_scanner': {
          const totalPrints30s = inp.microStats.symbols.reduce((a, s) => a + s.tradeCount30s, 0);
          const totalNotional30s = inp.microStats.symbols.reduce((a, s) => a + s.totalNotionalUsd, 0);
          intrinsicScore = signedHydro * 0.8 + thermoFlux * 0.45;
          readout = `4-WS sweep: ${totalPrints30s} prints ($${Math.round(totalNotional30s).toLocaleString()}) in 30s + ${inp.thermoFluid.assets.length} macro assets`;
          break;
        }
        case 'integrated_forecast': {
          const microUp = thermoLead?.micro20sProbs[0] ?? hydroPUp;
          const microDn = thermoLead?.micro20sProbs[2] ?? hydroPDown;
          intrinsicScore = (microUp - microDn) * 1.3 + fearGreedNorm * 0.35;
          readout = `Micro+Macro blend P(↑)=${(microUp * 100).toFixed(1)}% · Valve=${inp.thermoFluid.usEquitySession}`;
          break;
        }
        case 'universal_forecast': {
          const macroUp = thermoLead?.macro4hProbs[0] ?? 0.34;
          const macroDn = thermoLead?.macro4hProbs[2] ?? 0.33;
          intrinsicScore = (macroUp - macroDn) * 1.2 + thermoFlux * 0.45;
          readout = `4h Macro horizon P(↑/↓)=${(macroUp * 100).toFixed(1)}%/${(macroDn * 100).toFixed(1)}% · Winner=${inp.thermoFluid.ablationSummary.winningModel}`;
          break;
        }
        case 'truth_prediction_engine': {
          intrinsicScore = signedHydro * 1.3;
          readout = `+20s Brier=${inp.btcHydro.signal.rollingBrier20s.toFixed(4)} (${inp.btcHydro.validation.calibrationStatus} · n=${inp.btcHydro.gradedCount})`;
          break;
        }
        case 'truth_prediction_bridge': {
          const hitRate = inp.btcHydro.validation.hitRatePct;
          intrinsicScore = signedHydro * 1.15 + ((hitRate - 33.3) / 100) * 0.8;
          readout = `Empirical hit-rate ${hitRate.toFixed(1)}% · LogLoss ${inp.btcHydro.validation.rollingLogLoss.toFixed(3)} · Chain #${inp.thermoFluid.ablationSummary.chainLength}`;
          break;
        }
        case 'self_validating_predictor': {
          const bssM2 = inp.thermoFluid.ablationSummary.avgBssM2;
          intrinsicScore = signedHydro * 1.2 + bssM2 * 0.4;
          readout = `Thermo matured n=${inp.thermoFluid.ablationSummary.totalMaturedSamples} · BSS(M2)=${bssM2.toFixed(3)} · Solar=${inp.thermoFluid.ablationSummary.solarChannelStatus}`;
          break;
        }
        case 'aureon_brain_consensus': {
          intrinsicScore = signedHydro * 0.85 + thermoFlux * 0.4 + (trinityScore - 0.7) * 0.9;
          baseConf = trinityScore;
          readout = `Trinity ${(trinityScore * 100).toFixed(1)}% · Queen ${inp.btcHydro.queen.bias} · Conscience ${inp.btcHydro.queen.conscienceCheck}`;
          break;
        }
        case 'timeline_oracle': {
          const closedValve = inp.thermoFluid.closedValvePressure;
          intrinsicScore = thermoFlux * 0.6 + closedValve * 0.45 + signedHydro * 0.4;
          readout = `Session ${inp.thermoFluid.usEquitySession} · Closed-valve buildup ${closedValve >= 0 ? '+' : ''}${closedValve.toFixed(3)}`;
          break;
        }
        case 'timeline_anchor_validator': {
          const z = inp.btcHydro.signal.poissonZScore;
          intrinsicScore = clamp(-inp.btcHydro.signal.macroStressScalar * 0.7 + signedHydro * 0.6, -0.95, 0.95);
          readout = `Block #${inp.btcHydro.macroValve.latestBlockHeight || 'sync'} · Δt=${inp.btcHydro.macroValve.meanBlockDeltaSec}s (Poisson z=${z >= 0 ? '+' : ''}${z.toFixed(2)})`;
          break;
        }
        case 'global_harmonic_field': {
          const entropy = inp.hncGears?.dftSpectrum.spectralEntropy ?? 0.68;
          intrinsicScore = (dft528Disp - 0.5) * 1.3 + (0.8 - entropy) * 0.45;
          baseConf = clamp(1 - entropy * 0.35, 0.55, 0.98);
          readout = `64-pt Global Fluid DFT: dom ${dftDomHz} Hz · Spectral entropy ${entropy.toFixed(3)} · N=${inp.hncGears?.dftSpectrum.populatedSamples ?? 1}/64`;
          break;
        }
        case 'harmonic_fusion': {
          const p1 = inp.hncGears?.batten3Pass.harmonicPass1 ?? 0.82;
          const p2 = inp.hncGears?.batten3Pass.coherencePass2 ?? 0.88;
          intrinsicScore = ((p1 + p2) / 2 - 0.65) * 1.8;
          baseConf = p2;
          readout = `Batten P1=${p1.toFixed(3)} · P2=${p2.toFixed(3)} · P3 Chaos=${inp.hncGears?.batten3Pass.chaosTrendPass3 ?? 'STABLE'}`;
          break;
        }
        case 'earth_resonance_engine': {
          intrinsicScore = (gaiaAlignment - 0.75) * 1.4;
          readout = `Schumann ${inp.brain.schumannHz.toFixed(3)} Hz · NOAA Kp=${inp.planetaryRadar.geophysics.kpIndex.toFixed(2)} · Quakes=${inp.planetaryRadar.geophysics.quakeCount24h}`;
          break;
        }
        case 'planetary_harmonic_sweep': {
          const hb = inp.thermoFluid.helioBath;
          intrinsicScore = clamp(0.32 - hb.tSolar * 0.65 - hb.southwardBzNt * 0.03, -0.95, 0.95);
          readout = `GOES ${hb.xrayClass} · Dst=${hb.dstNt}nT · Bz=${hb.imfBzNt ?? 0}nT · T_solar=${hb.tSolar.toFixed(3)} (${hb.bathDiagnosis})`;
          break;
        }
        case 'deep_money_flow_analyzer': {
          const netMillions = inp.planetaryRadar.globalNetEnergyUsd / 1_000_000;
          intrinsicScore = clamp(netMillions / 5, -0.95, 0.95);
          readout = `Verified multi-venue flow ${netMillions >= 0 ? '+' : ''}$${netMillions.toFixed(2)}M across ${inp.planetaryRadar.totalVerifiedTradeIds} trade IDs`;
          break;
        }
        case 'whale_orderbook_analyzer': {
          intrinsicScore = inp.btcHydro.orderbookImbalance * 1.25;
          readout = `${inp.btcHydro.bookVenue} L2 OBI=${inp.btcHydro.orderbookImbalance.toFixed(4)} · ${inp.btcHydro.telemetry.wsBookUpdates.toLocaleString()} book updates`;
          break;
        }
        case 'whale_integration': {
          const topFirm = inp.planetaryRadar.firms[0];
          const netMillions = inp.planetaryRadar.globalNetEnergyUsd / 1_000_000;
          intrinsicScore = clamp(netMillions / 4.5 + inp.btcHydro.orderbookImbalance * 0.4, -0.96, 0.96);
          readout = topFirm
            ? `Lead desk: ${topFirm.firm} (${topFirm.dominantSide} · $${Math.round(topFirm.totalVolumeUsd).toLocaleString()})`
            : `Tracking ${inp.planetaryRadar.verifiedVenuesOnline.length} verified spot venues`;
          break;
        }
        case 'bot_shape_scanner': {
          const leadBot = botShapes[0];
          intrinsicScore = (leadBot.buyRatio - 0.5) * 1.8;
          baseConf = leadBot.confidence;
          readout = `${leadBot.symbol} ${leadBot.classification} (${leadBot.measuredFreqHz.toFixed(2)} Hz · buy ${(leadBot.buyRatio * 100).toFixed(0)}%)`;
          break;
        }
        case 'bot_intelligence_profiler': {
          const avgBuy = botShapes.reduce((a, b) => a + b.buyRatio, 0) / Math.max(1, botShapes.length);
          const accCount = botShapes.filter((b) => b.classification === 'ACCUMULATION_BOT').length;
          intrinsicScore = (avgBuy - 0.5) * 1.75 + accCount * 0.08;
          readout = `${accCount}/4 symbols in bot accumulation · Mean buy ratio ${(avgBuy * 100).toFixed(1)}%`;
          break;
        }
        case 'moby_dick_whale_hunter': {
          intrinsicScore = signedHydro * 1.4 + (threeHarpoonLockCount > 0 ? 0.18 : 0);
          baseConf = clamp(0.64 + threeHarpoonLockCount * 0.1, 0.55, 0.98);
          readout = `${threeHarpoonLockCount}/4 symbols at 3-Harpoon lock · Batten 4th pass: ${battenFourthPassReady ? 'READY' : 'GATED'}`;
          break;
        }
        case 'animal_momentum_scanners': {
          const activeAnimals = animalScanners.filter((a) => a.state === 'TRIGGERED' || a.state === 'ACCUMULATING').length;
          intrinsicScore = inp.btcHydro.takerFlow5s * 0.85;
          readout = `${activeAnimals}/4 animal scanners triggered · Wolf ${connectedStreams}/4 venues · Ant ${totalSmallOrders} fills`;
          break;
        }
        case 'manipulation_detector': {
          const vetoes = inp.thermoFluid.ablationSummary.antiManipulationVetoes;
          const btcPerp = inp.thermoFluid.perpTelemetry[0];
          intrinsicScore = vetoes > 0 || phantomVeto ? -0.68 : 0.24 - Math.abs(btcPerp?.hollowLeverageScore ?? 0) * 0.4;
          readout = `${vetoes} perp hollow-pump vetoes · PF_XBT hollow=${(btcPerp?.hollowLeverageScore ?? 0).toFixed(3)} · Filter=${inp.btcHydro.filters.status}`;
          break;
        }
        case 'ftcp_detector': {
          const curv = inp.btcHydro.midCurvature;
          intrinsicScore = (inp.btcHydro.signal.qgitaFtcpActive ? 0.38 : 0.12) * Math.sign(signedHydro || 1) + clamp(curv * 400, -0.4, 0.4);
          readout = `FTCP=${inp.btcHydro.signal.qgitaFtcpActive ? 'LOCKED_PHI' : 'SCANNING'} · Mid curvature=${curv.toExponential(2)} · Mempool ${inp.btcHydro.macroValve.mempoolVsizeMb.toFixed(1)} vMB`;
          break;
        }
        case 'quantum_telescope': {
          intrinsicScore = (spectrumProbUp - 0.5) * 1.9;
          baseConf = beamCoherence;
          readout = `Solid: ${dominantPlatonicSolid} · Beam Γ=${beamCoherence.toFixed(3)} · P(↑)=${(spectrumProbUp * 100).toFixed(1)}%`;
          break;
        }
        case 'grand_big_wheel': {
          intrinsicScore = (happinessQuotient - 0.5) * 1.5;
          baseConf = happinessQuotient;
          readout = `Happiness ${(happinessQuotient * 100).toFixed(1)}% · Subconscious bias ${subconsciousBias.toFixed(3)}x · Gaia ${(gaiaAlignment * 100).toFixed(0)}%`;
          break;
        }
        case 'queen_neuron_v2': {
          intrinsicScore = (neuronFwd.confidenceOutput - 0.5) * 2.0;
          baseConf = neuronFwd.confidenceOutput;
          readout = `7-12-1 MLP out=${(neuronFwd.confidenceOutput * 100).toFixed(1)}% (${neuronDecision}) · ${neuronFwd.hiddenActivationsActive}/12 ReLU active · trained=${this.trainedExamples}`;
          break;
        }
      }

      intrinsicById.set(spec.id, {
        paused: isPaused,
        intrinsicScore: clamp(intrinsicScore, -1, 1),
        baseConf,
        readout,
        packets: nextCount,
      });
    }

    // Pass 2: 3-Sweep Topological DAG Signal Propagation along upstreamFeeds -> downstreamTargets
    const propagatedScore = new Map<string, number>();
    const upstreamInputMap = new Map<string, { activeCount: number; totalCount: number; meanSignal: number }>();

    for (const spec of INTELLIGENCE_ADAPTER_SPECS) {
      const node = intrinsicById.get(spec.id)!;
      propagatedScore.set(spec.id, node.paused ? 0 : node.intrinsicScore);
    }

    for (let sweep = 0; sweep < 3; sweep++) {
      for (const spec of INTELLIGENCE_ADAPTER_SPECS) {
        const node = intrinsicById.get(spec.id)!;
        if (spec.id === 'unified_intelligence_registry') {
          let sumAll = 0;
          let activeAll = 0;
          for (const other of INTELLIGENCE_ADAPTER_SPECS) {
            if (other.id === spec.id) continue;
            const otherNode = intrinsicById.get(other.id)!;
            if (!otherNode.paused) {
              sumAll += propagatedScore.get(other.id) ?? 0;
              activeAll += 1;
            }
          }
          const meanAll = activeAll > 0 ? sumAll / activeAll : 0;
          upstreamInputMap.set(spec.id, {
            activeCount: activeAll,
            totalCount: INTELLIGENCE_ADAPTER_SPECS.length - 1,
            meanSignal: meanAll,
          });
          propagatedScore.set(
            spec.id,
            node.paused ? 0 : clamp(0.45 * node.intrinsicScore + 0.55 * meanAll, -1, 1)
          );
          continue;
        }

        let upSum = 0;
        let upActive = 0;
        for (const feedId of spec.upstreamFeeds) {
          if (intrinsicById.has(feedId)) {
            const upAdapter = intrinsicById.get(feedId)!;
            if (!upAdapter.paused) {
              upSum += propagatedScore.get(feedId) ?? 0;
              upActive += 1;
            }
          } else if (wsScoreById.has(feedId)) {
            const ws = wsScoreById.get(feedId)!;
            if (ws.active) {
              upSum += ws.signal;
              upActive += 1;
            }
          } else if (externalSourceMap[feedId]) {
            const ext = externalSourceMap[feedId];
            if (ext.active) {
              upSum += ext.signal;
              upActive += 1;
            }
          }
        }

        const totalUp = Math.max(1, spec.upstreamFeeds.length);
        const upMean = upActive > 0 ? upSum / upActive : 0;
        const linkHealth = upActive / totalUp;
        upstreamInputMap.set(spec.id, {
          activeCount: upActive,
          totalCount: totalUp,
          meanSignal: upMean,
        });

        // Downstream modules genuinely absorb 35% of their upstream DAG signal & attenuate if upstream feeds are paused!
        const fused = node.paused
          ? 0
          : clamp((0.65 * node.intrinsicScore + 0.35 * upMean) * (0.55 + 0.45 * linkHealth), -1, 1);
        propagatedScore.set(spec.id, fused);
      }
    }

    let weightedSignalSum = 0;
    let activeWeightCount = 0;

    const modules: IntelligenceAdapterNode[] = INTELLIGENCE_ADAPTER_SPECS.map((spec) => {
      const node = intrinsicById.get(spec.id)!;
      const upInfo = upstreamInputMap.get(spec.id) ?? {
        activeCount: spec.upstreamFeeds.length,
        totalCount: Math.max(1, spec.upstreamFeeds.length),
        meanSignal: 0,
      };
      const cleanScore = node.paused ? 0 : Number((propagatedScore.get(spec.id) ?? 0).toFixed(3));
      const upstreamRatio = upInfo.totalCount > 0 ? upInfo.activeCount / upInfo.totalCount : 1;
      const effConf = node.paused
        ? 0
        : Number(clamp(node.baseConf * (0.72 + 0.28 * upstreamRatio), 0.35, 0.995).toFixed(3));

      if (!node.paused) {
        weightedSignalSum += cleanScore;
        activeWeightCount += 1;
      }

      const verdict: IntelligenceAdapterNode['verdict'] = node.paused
        ? 'NEUTRAL'
        : spec.id === 'manipulation_detector' &&
            (phantomVeto || inp.thermoFluid.ablationSummary.antiManipulationVetoes > 0)
          ? 'VETO_SHIELD'
          : spec.category === 'Timeline, Harmonics & Flow' && Math.abs(cleanScore) < 0.14
            ? 'RESONANT'
            : cleanScore >= 0.14
              ? 'BULLISH'
              : cleanScore <= -0.14
                ? 'BEARISH'
                : 'NEUTRAL';

      return {
        id: spec.id,
        name: spec.name,
        repoFile: spec.repoFile,
        category: spec.category,
        previousRepoStatus: spec.previousRepoStatus,
        liveStatus: node.paused ? 'PAUSED' : 'ONLINE_WIRED',
        frequencyHz: spec.frequencyHz,
        upstreamFeeds: spec.upstreamFeeds,
        downstreamTargets: spec.downstreamTargets,
        activeUpstreamCount: node.paused ? 0 : upInfo.activeCount,
        upstreamSignalInput: node.paused ? 0 : Number(upInfo.meanSignal.toFixed(3)),
        signalScore: cleanScore,
        confidence: effConf,
        verdict,
        liveReadout: node.paused
          ? 'Adapter paused by operator — downstream synapses attenuated until resumed or healed'
          : node.readout,
        packetsEmitted: node.packets,
        lastUpdatedAt: nowIso,
      };
    });

    const consensusScore =
      activeWeightCount > 0 ? Number((weightedSignalSum / activeWeightCount).toFixed(4)) : 0;
    const consensusDirection: GrandUnifiedMeshSnapshot['wiringMatrix']['consensusDirection'] =
      phantomVeto || inp.thermoFluid.ablationSummary.antiManipulationVetoes > 1
        ? 'GUARDED_VETO'
        : consensusScore >= 0.1
          ? 'BULLISH'
          : consensusScore <= -0.1
            ? 'BEARISH'
            : 'NEUTRAL';

    // 5. Emit real 8-byte hex kHz Chirp Bus packets across the organism pipeline
    if (inp.organismActive) {
      const leadBot = botShapes[0];
      this.emitChirp({
        chirpType: 'WAVE_ANALYSIS',
        sourceOrgan: 'organ/global_wave_scanner',
        targetOrgan: 'organ/mycelium_synapse_mesh',
        symbol: 'BTC/USD',
        frequencyHz: 528,
        coherence: inp.brain.coherence,
        confidence: Math.max(inp.btcHydro.signal.pUp20s, inp.btcHydro.signal.pDown20s),
        amplitude: clamp(Math.abs(inp.btcHydro.takerFlow5s) + 0.25, 0.1, 1),
        nowIso,
      });

      this.emitChirp({
        chirpType: leadBot.harpoonCount === 3 ? 'WHALE_SONAR' : 'ECOSYSTEM_SCAN_COMPLETE',
        sourceOrgan: 'organ/moby_dick_whale_hunter',
        targetOrgan: 'organ/queen_neuron_v2',
        symbol: leadBot.symbol,
        frequencyHz: 880,
        coherence: beamCoherence,
        confidence: leadBot.confidence,
        amplitude: clamp(leadBot.harpoonCount / 3, 0.2, 1),
        nowIso,
      });

      const passType: ChirpSignalType =
        inp.cycle % 3 === 0
          ? 'VALIDATION_PASS_1'
          : inp.cycle % 3 === 1
            ? 'VALIDATION_PASS_2'
            : 'VALIDATION_PASS_3';
      this.emitChirp({
        chirpType: battenFourthPassReady ? 'QUEEN_DECISION' : passType,
        sourceOrgan: 'organ/queen_neuron_v2',
        targetOrgan: 'organ/self_questioning_ai',
        symbol: 'BTC/USD',
        frequencyHz: 963,
        coherence: myceliumCoherence,
        confidence: neuronFwd.confidenceOutput,
        amplitude: happinessQuotient,
        nowIso,
      });

      if ((inp.cognitiveFeedback?.patternSimilarity ?? 0) >= 0.72) {
        this.emitChirp({
          chirpType: 'ELEPHANT_WISDOM_LEARNED',
          sourceOrgan: 'organ/wisdom_cognition_engine',
          targetOrgan: 'organ/cognitive_council_ledger',
          symbol: 'BTC/USD',
          frequencyHz: 528,
          coherence: wisdomScore,
          confidence: inp.cognitiveFeedback?.patternSimilarity ?? 0.75,
          amplitude: nexusProbInput,
          nowIso,
        });
      }
    }

    // 6. Build 12 Mycelium Synapse Edges bridging WebSockets -> Scanners -> ChirpBus -> Mycelium -> Metacognition
    const synapseDefs: Array<{
      id: string;
      fromModule: string;
      toModule: string;
      busLayer: MyceliumSynapseEdge['busLayer'];
      frequencyHz: number;
      strength: number;
      payload: string;
    }> = [
      {
        id: 'syn-ws-hydro',
        fromModule: '4-Exchange WS Mesh (KRK/CBX/BIN/BTS)',
        toModule: 'organ/btc_hydro_scanner',
        busLayer: 'WebSocket -> Scanner',
        frequencyHz: 528,
        strength: clamp(0.65 + connectedStreams * 0.085, 0, 0.99),
        payload: `${connectedStreams}/4 streams · ${totalFramesIngested} frames (${aggregateCadenceHz} Hz)`,
      },
      {
        id: 'syn-ws-bots',
        fromModule: 'Binance + Kraken Trade Tape',
        toModule: 'organ/bot_shape_scanner',
        busLayer: 'WebSocket -> Scanner',
        frequencyHz: 1760,
        strength: botShapes[0]?.confidence ?? 0.78,
        payload: `${botShapes[0]?.symbol} ${botShapes[0]?.classification} · ${threeHarpoonLockCount} 3-Harpoon locks`,
      },
      {
        id: 'syn-bots-whale',
        fromModule: 'organ/bot_shape_scanner',
        toModule: 'organ/moby_dick_whale_hunter',
        busLayer: 'ChirpBus (kHz)',
        frequencyHz: 880,
        strength: clamp(0.62 + threeHarpoonLockCount * 0.11, 0.5, 0.99),
        payload: `Packet 0x${this.recentChirps[1]?.packetHex8B ?? 'A50CE8C40158AA01'} · Batten=${battenFourthPassReady ? 'READY' : 'GATED'}`,
      },
      {
        id: 'syn-animals-sniper',
        fromModule: 'organ/animal_momentum_scanners',
        toModule: 'Unified Sniper Brain',
        busLayer: 'ChirpBus (kHz)',
        frequencyHz: 741,
        strength: animalScanners[0]?.intensity ?? 0.82,
        payload: `Wolf=${animalScanners[0]?.state} · Lion=${animalScanners[1]?.state} · Ant=${animalScanners[2]?.state}`,
      },
      {
        id: 'syn-wave-thermo',
        fromModule: 'organ/global_wave_scanner',
        toModule: 'organ/thermo_fluid_nexus',
        busLayer: 'Mycelium Synapse',
        frequencyHz: 528,
        strength: inp.brain.coherence,
        payload: `5-Basin continuity + NOAA T_solar=${inp.thermoFluid.helioBath.tSolar.toFixed(3)}`,
      },
      {
        id: 'syn-flow-whale',
        fromModule: 'organ/deep_money_flow_analyzer',
        toModule: 'Whale Integration',
        busLayer: 'Mycelium Synapse',
        frequencyHz: 639,
        strength: clamp(0.75 + Math.min(0.22, inp.planetaryRadar.totalVerifiedTradeIds / 500), 0.5, 0.99),
        payload: `${inp.planetaryRadar.totalVerifiedTradeIds} verified exchange trade prints routed`,
      },
      {
        id: 'syn-timeline-truth',
        fromModule: 'organ/timeline_anchor_validator',
        toModule: 'organ/truth_prediction_engine',
        busLayer: 'Mycelium Synapse',
        frequencyHz: 852,
        strength: clamp(0.78 + inp.brain.coherence * 0.18, 0.5, 0.98),
        payload: `Mempool block #${inp.btcHydro.macroValve.latestBlockHeight || 'sync'} · +20s n=${inp.btcHydro.gradedCount}`,
      },
      {
        id: 'syn-telescope-wheel',
        fromModule: 'organ/quantum_telescope',
        toModule: 'Grand Big Wheel (5 Pillars)',
        busLayer: 'Mycelium Synapse',
        frequencyHz: 852,
        strength: beamCoherence,
        payload: `${dominantPlatonicSolid} -> Happiness ${(happinessQuotient * 100).toFixed(1)}%`,
      },
      {
        id: 'syn-wheel-neuron',
        fromModule: 'Grand Big Wheel',
        toModule: 'organ/queen_neuron_v2',
        busLayer: 'Mycelium Synapse',
        frequencyHz: 963,
        strength: happinessQuotient,
        payload: `Subconscious bias ${subconsciousBias.toFixed(3)}x -> 7-12-1 MLP ${(neuronFwd.confidenceOutput * 100).toFixed(1)}%`,
      },
      {
        id: 'syn-registry-decision',
        fromModule: 'Unified Intelligence Registry (48)',
        toModule: 'Unified Decision Engine',
        busLayer: 'Mycelium Synapse',
        frequencyHz: 711.9,
        strength: clamp(onlineAdapters / totalAdapters, 0, 1),
        payload: `${onlineAdapters}/${totalAdapters} modules online · Consensus ${consensusDirection} (${consensusScore >= 0 ? '+' : ''}${consensusScore.toFixed(3)})`,
      },
      {
        id: 'syn-decision-power',
        fromModule: 'Unified Decision Engine',
        toModule: 'organ/power_station_governor',
        busLayer: 'ThoughtBus -> Metacognition',
        frequencyHz: 528,
        strength: clamp(0.8 + inp.brain.coherence * 0.16, 0.5, 0.99),
        payload: `4-Relay energy routing (BIN · KRK · ALP · CAP) · Paper safety gate HOLD`,
      },
      {
        id: 'syn-mesh-metacog',
        fromModule: 'organ/mycelium_synapse_mesh',
        toModule: 'organ/self_questioning_ai',
        busLayer: 'ThoughtBus -> Metacognition',
        frequencyHz: 963,
        strength: myceliumCoherence,
        payload: `Auditing SQ-01..SQ-14 across 12 live feeds, 8 HNC gears, 5 EEG bands, and 48 modules`,
      },
    ];

    const isEndpointLive = (modName: string): boolean => {
      if (!inp.organismActive) return false;
      if (!inp.runningOrganNames) return true;
      if (modName.startsWith('organ/')) {
        return inp.runningOrganNames.has(modName);
      }
      return inp.runningOrganNames.has('organ/mycelium_synapse_mesh');
    };

    const synapses: MyceliumSynapseEdge[] = synapseDefs.map((def) => {
      const prev = this.synapsePacketCounts.get(def.id) ?? 1;
      const edgeActive = isEndpointLive(def.fromModule) && isEndpointLive(def.toModule);
      const packetStep = edgeActive ? Math.max(1, Math.round(def.strength * 4)) : 0;
      const next = prev + packetStep;
      this.synapsePacketCounts.set(def.id, next);
      return {
        id: def.id,
        fromModule: def.fromModule,
        toModule: def.toModule,
        busLayer: def.busLayer,
        frequencyHz: def.frequencyHz,
        packetsRouted: next,
        signalStrength: edgeActive ? Number(def.strength.toFixed(3)) : 0,
        active: edgeActive,
        lastPayload: edgeActive ? def.payload : 'Synapse attenuated — endpoint organ paused',
      };
    });

    const totalPacketsRouted = synapses.reduce((a, s) => a + s.packetsRouted, 0);

    // 7. Aureon Power Station (4 Relays: BIN, KRK, ALP, CAP — Energy Conservation Law)
    if (inp.organismActive) {
      this.powerCycles += 1;
    }
    const baseRiskUnitUsd = Number(
      ((inp.btcHydro.kelly.baseKellyFraction * inp.portfolio.totalEquityUsd) / Math.max(1, kellyBuf)).toFixed(2)
    );
    const antiManipNow = inp.thermoFluid.ablationSummary.antiManipulationVetoes;
    if (antiManipNow > this.lastAntiManipCount) {
      this.cumulativeDrainsBlockedUsd += (antiManipNow - this.lastAntiManipCount) * baseRiskUnitUsd;
    }
    this.lastAntiManipCount = antiManipNow;
    if (phantomVeto && !this.lastPhantomVeto) {
      this.cumulativeDrainsBlockedUsd += baseRiskUnitUsd;
    }
    this.lastPhantomVeto = phantomVeto;

    const idlePoolUsd = inp.portfolio.cashAvailableUsd + inp.portfolio.harvesterTreasuryUsd;
    const relayShares: Array<{
      relay: PowerStationRelayState['relay'];
      exchange: PowerStationRelayState['exchange'];
      idleWeight: number;
      feedConnected: boolean;
    }> = [
      {
        relay: 'KRK',
        exchange: 'Kraken',
        idleWeight: 0.42,
        feedConnected: inp.wsChannels.some((c) => c.venue === 'Kraken' && c.connected) || inp.portfolio.tickers[0]?.price > 0,
      },
      {
        relay: 'BIN',
        exchange: 'Binance',
        idleWeight: 0.26,
        feedConnected: inp.wsChannels.some((c) => c.venue === 'Binance' && c.connected) || connectedStreams > 0,
      },
      {
        relay: 'ALP',
        exchange: 'Alpaca',
        idleWeight: 0.2,
        feedConnected: (inp.portfolio.tickers.find((t) => t.exchange === 'Alpaca')?.price ?? 0) > 0 || inp.thermoFluid.assets.length > 0,
      },
      {
        relay: 'CAP',
        exchange: 'Capital',
        idleWeight: 0.12,
        feedConnected: (inp.portfolio.tickers.find((t) => t.exchange === 'Capital')?.price ?? 0) > 0 || inp.thermoFluid.assets.length > 0,
      },
    ];

    const relays: PowerStationRelayState[] = relayShares.map((r) => {
      const idleEnergyUsd = Number((idlePoolUsd * r.idleWeight).toFixed(2));
      const deployedEnergyUsd = Number(
        inp.portfolio.positions
          .filter((p) => p.exchange === r.exchange)
          .reduce((acc, p) => acc + p.currentPrice * p.qty, 0)
          .toFixed(2)
      );
      const totalEnergyUsd = Number((idleEnergyUsd + deployedEnergyUsd).toFixed(2));
      const mobilityPct =
        totalEnergyUsd > 0 ? Number(((idleEnergyUsd / totalEnergyUsd) * 100).toFixed(1)) : 100;
      const mobilityTier: PowerStationRelayState['mobilityTier'] =
        mobilityPct >= 75 ? 'HIGH' : mobilityPct >= 40 ? 'MED' : 'LOW';

      return {
        relay: r.relay,
        exchange: r.exchange,
        totalEnergyUsd,
        idleEnergyUsd,
        deployedEnergyUsd,
        mobilityPct,
        mobilityTier,
        feedConnected: r.feedConnected,
      };
    });

    const totalSystemEnergyUsd = Number(
      relays.reduce((acc, r) => acc + r.totalEnergyUsd, 0).toFixed(2)
    );
    const idleReservesUsd = Number(
      relays.reduce((acc, r) => acc + r.idleEnergyUsd, 0).toFixed(2)
    );
    const deployedPositionsUsd = Number(
      relays.reduce((acc, r) => acc + r.deployedEnergyUsd, 0).toFixed(2)
    );
    const energyGeneratedUsd = Number(
      (inp.portfolio.harvesterTreasuryUsd + Math.max(0, inp.portfolio.pnlTotalUsd)).toFixed(2)
    );
    const drainsBlockedUsd = Number(this.cumulativeDrainsBlockedUsd.toFixed(2));
    const totalConservedImpactUsd = Number((energyGeneratedUsd + drainsBlockedUsd).toFixed(2));
    const systemMobilityPct =
      totalSystemEnergyUsd > 0
        ? Number(((idleReservesUsd / totalSystemEnergyUsd) * 100).toFixed(1))
        : 100;
    const efficiencyPct = Number(
      clamp(94.5 + (onlineAdapters / totalAdapters) * 5.5, 0, 100).toFixed(1)
    );

    const powerStation: PowerStationSummary = {
      status: inp.organismActive ? 'RUNNING' : 'HALTED',
      energyCycles: this.powerCycles,
      totalSystemEnergyUsd,
      idleReservesUsd,
      deployedPositionsUsd,
      energyGeneratedUsd,
      drainsBlockedUsd,
      totalConservedImpactUsd,
      systemMobilityPct,
      efficiencyPct,
      relays,
    };

    const previouslyUnwiredFixedCount = modules.filter(
      (m) => m.previousRepoStatus !== 'wired' && m.liveStatus === 'ONLINE_WIRED'
    ).length;

    const activeSynapses = synapses.filter((s) => s.active).length;
    const interconnectivityScorePct = !inp.organismActive
      ? 0
      : Math.round(
          ((onlineAdapters / totalAdapters) * 0.7 +
            (activeSynapses / synapses.length) * 0.3) *
            100
        );

    const receiptSha256 = crypto
      .createHash('sha256')
      .update(
        JSON.stringify({
          cycle: inp.cycle,
          onlineAdapters,
          totalChirps: this.totalChirpsEmitted,
          topChirp: this.recentChirps[0]?.packetHex8B ?? 'GENESIS',
          neuronConfidence: neuronFwd.confidenceOutput,
          totalSystemEnergyUsd,
        })
      )
      .digest('hex');

    const snapshot: GrandUnifiedMeshSnapshot = {
      interconnectivityScorePct,
      wsMesh: {
        totalStreams: inp.wsChannels.length,
        connectedStreams,
        totalFramesIngested,
        aggregateCadenceHz,
        channels: inp.wsChannels,
      },
      chirpBus: {
        activeChannels: inp.organismActive ? 12 : 0,
        totalChannels: 12,
        totalChirpsEmitted: this.totalChirpsEmitted,
        chirpsPerSec: inp.organismActive ? 3.0 : 0,
        packetSizeBytes: 8,
        recentPackets: this.recentChirps,
      },
      mycelium: {
        activeSynapses,
        totalSynapses: synapses.length,
        totalPacketsRouted,
        meshCoherence: myceliumCoherence,
        synapses,
      },
      wiringMatrix: {
        totalModules: totalAdapters,
        onlineWiredCount: onlineAdapters,
        previouslyUnwiredFixedCount,
        pausedCount: this.pausedAdapters.size,
        consensusScore,
        consensusDirection,
        modules,
      },
      predictiveSuite: {
        botShapes,
        animalScanners,
        threeHarpoonLockCount,
        battenFourthPassReady,
        crossExchangeSpreadBps: inp.microStats.crossExchangeBtcSpreadBps,
        whaleGamSightings: inp.portfolio.whaleSignals.length,
      },
      grandWheelNeuron,
      powerStation,
      receiptSha256,
      updatedAt: nowIso,
    };

    this.latestSnapshot = snapshot;
    return snapshot;
  }

  public getLatestSnapshot(): GrandUnifiedMeshSnapshot | null {
    return this.latestSnapshot;
  }
}
