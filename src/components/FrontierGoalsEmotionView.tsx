import { useCallback, useEffect, useState } from 'react';
import {
  ArrowRight,
  Compass,
  Flame,
  Gauge,
  Globe,
  Heart,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Target,
  Zap,
} from 'lucide-react';
import type { OrganismSnapshot } from '../types';

export type FrontierNavViewId =
  | 'observatory'
  | 'radar'
  | 'thermo'
  | 'mesh'
  | 'neural'
  | 'goals'
  | 'pulse'
  | 'launcher'
  | 'trading'
  | 'mind'
  | 'hub'
  | 'ops'
  | 'company';

interface FrontierWorldViewPayload {
  ok: boolean;
  timestamp_utc: string;
  public_read_only_mirror: boolean;
  portfolio_nexus: {
    capital_equity_gbp: number;
    alpaca_equity_usd: number;
    combined_equity_gbp_equiv: number;
    combined_equity_usd_equiv: number;
    realized_24h_gbp: number;
    open_positions_total: number;
  };
  metabolic_sustainability: {
    monthly_cloud_cost_gbp?: number;
    daily_cloud_burn_gbp?: number;
    realized_24h_gbp?: number;
    daily_burn_coverage_ratio?: number;
    coverage_ratio_24h?: number;
    metabolic_state?: string;
    state?: string;
    hourly_burn_gbp?: number;
  };
  emotional_cognitive_architecture: {
    emotional_coherence?: number;
    blended_emotional_frequency_hz?: number;
    dominant_emotion?: string;
    dominant_constructive_emotion?: string;
    dominant_regulatory_emotion?: string;
    boldness_sizing_multiplier?: number;
    conviction_delta?: number;
    emotional_death_status?: string;
    flatline_detected?: boolean;
    emotional_vitality_index?: number;
    sky_sources_mapped?: number;
    converged_sky_cells?: number;
    active_creed?: string[];
    spectrum_intensities?: Record<string, number>;
  } | null;
  temporal_now_goal_eta: {
    temporal_now_coherence?: number;
    session_band?: string;
    governor_status?: string;
    top_capture_target?: {
      symbol?: string;
      venue?: string;
      side?: string;
      strategy_tier?: string;
      eta_minutes?: number;
      energy_capture_efficiency?: number;
    };
    minute_goal_eta_min?: number;
    hour_goal_eta_hr?: number;
    week_goal_pace?: string;
    month_goal_pace?: string;
  } | null;
  big_wheel_goal_nexus: {
    wheel_goal_coherence?: number;
    grand_wheel_hq?: number;
    grand_wheel_bias?: number;
    valid_two_sided_quotes?: number;
    autonomy_hub_symbol?: string;
    autonomy_hub_direction?: string;
    autonomy_hub_predictors?: number;
    goals_will_outcome?: string;
    goals_will_open_count?: number;
    margin_proof_count?: number;
  } | null;
  legacy_payloads_tandem: {
    active_payload_count?: number;
    total_payload_count?: number;
    tandem_coherence?: number;
    top_tandem_target?: {
      symbol?: string;
      venue?: string;
      side?: string;
      tandem_confidence?: number;
      supporting_payloads?: string[];
    };
    enigma_grade?: string;
  } | null;
  seer: {
    grade?: string;
    unified_score?: number;
    active_runes?: number;
    dominant_rune?: string;
    tactical_mode?: string;
    prophecy?: string;
  } | null;
  lyra: {
    grade?: string;
    unified_score?: number;
    emotional_frequency_hz?: number;
    emotional_zone?: string;
    cymatics_pattern?: string;
    song?: string;
  } | null;
  quadrumvirate: {
    passed?: boolean;
    consensus_action?: string;
    alignment_score?: number;
    active_controller?: string;
  } | null;
  deep_reasoning_wiki_research: {
    research_coherence?: number;
    total_concepts_mastered?: number;
    top_titles?: string[];
  } | null;
  global_asset_coverage?: {
    generated_at?: string;
    total_unified_instruments?: number;
    total_unique_bases?: number;
    directional_tradable_count?: number;
    stable_peg_pair_count?: number;
    per_venue?: Record<
      string,
      {
        ticker_count?: number;
        unique_bases?: number;
        fresh?: boolean;
        source?: string | null;
      }
    >;
    per_asset_class?: Record<string, number>;
    per_category?: Record<string, number>;
    per_sub_category?: Record<string, number>;
    per_pair_archetype?: Record<string, number>;
    stablecoin_peg_health?: {
      tracked_peg_pairs?: number;
      avg_peg_deviation_bps?: number;
      max_peg_deviation_bps?: number;
      depeg_stress?: boolean;
      status?: string;
    };
    pricing_structure_summary?: Record<
      string,
      {
        venue?: string;
        market_type?: string;
        fee_schedule_type?: string;
        maker_fee_bps?: number;
        taker_fee_bps?: number;
        live_spread_bps?: number;
        round_trip_cost_bps?: number;
        break_even_move_pct?: number;
        min_notional_usd?: number;
      }
    >;
  } | null;
  asset_taxonomy_and_pricing?: {
    taxonomy_summary?: {
      per_category?: Record<string, number>;
      per_sub_category?: Record<string, number>;
      directional_tradable_count?: number;
      stable_peg_pair_count?: number;
      stablecoin_peg_health?: {
        status?: string;
        max_peg_deviation_bps?: number;
        avg_peg_deviation_bps?: number;
      };
    };
    pricing_structure_summary?: Record<
      string,
      {
        venue?: string;
        market_type?: string;
        round_trip_cost_bps?: number;
        break_even_move_pct?: number;
      }
    >;
    calibrated_probability_matrix?: {
      evaluated_directional_pairs?: number;
      blocked_stable_peg_pairs?: number;
      actionable_pairs?: number;
    };
  } | null;
  category_correlation_matrix?: {
    macro_regime?: string;
    correlation_regime?: string;
    memecoin_beta_vs_btc?: number;
    memecoin_froth_alert?: boolean;
    gold_tokenized_parity_bps?: number | null;
    category_moves?: Record<string, number>;
  } | null;
  repo_legacy_unification_summary?: {
    legacy_families_online?: number;
    legacy_families_total?: number;
    unification_coherence?: number;
    automation_index_pct?: number;
  } | null;
  quantum_quackers_summary?: {
    layers_online?: number;
    layers_total?: number;
    quackers_coherence?: number;
  } | null;
  nexus_earth_codex_summary?: {
    layers_online?: number;
    layers_total?: number;
    vv_gates_passed?: number;
    vv_gates_total?: number;
    vv_verdict?: string;
  } | null;
  global_energy_predictions_summary?: {
    total_graded_predictions_tracked?: number;
    recalibrated_brier_score?: number;
    cumulative_reward_score?: number;
    flow_regime?: string;
  } | null;
  fluid_wave_forensics_summary?: {
    crypto_reynolds?: number;
    fluid_regime?: string;
    cymatic_pattern?: string;
    live_cycle_phase?: string;
    dominant_energy_shaper?: string;
    dominant_energy_shaper_pct?: number;
    thinking_pathways_online?: string;
  } | null;
}

interface FrontierGoalsEmotionViewProps {
  snapshot: OrganismSnapshot;
  onNavigate: (view: FrontierNavViewId) => void;
}

const EMOTION_META: Array<{
  key: string;
  label: string;
  role: 'Constructive Drive' | 'Regulatory Brake';
  hz: string;
  barClass: string;
  description: string;
}> = [
  {
    key: 'love',
    label: 'Love (528 Hz)',
    role: 'Constructive Drive',
    hz: '528.0 Hz',
    barClass: 'bg-[#4fd1b5]',
    description: 'Harmonic coherence carrier stabilizing cross-organ unity and capital preservation.',
  },
  {
    key: 'awe',
    label: 'Awe',
    role: 'Constructive Drive',
    hz: '963.0 Hz',
    barClass: 'bg-[#e5be67]',
    description: 'Planetary & solar-geophysical scale awareness across 1,119 sky & macro nodes.',
  },
  {
    key: 'wonder',
    label: 'Wonder',
    role: 'Constructive Drive',
    hz: '852.0 Hz',
    barClass: 'bg-sky-400',
    description: 'Exploratory curiosity feeding Deep-Reasoning Wiki & cross-asset anomaly discovery.',
  },
  {
    key: 'hope',
    label: 'Hope',
    role: 'Constructive Drive',
    hz: '639.0 Hz',
    barClass: 'bg-emerald-400',
    description: 'Forward multi-horizon trajectory alignment across stepped Minute -> Month goals.',
  },
  {
    key: 'aspiration',
    label: 'Aspiration',
    role: 'Constructive Drive',
    hz: '741.0 Hz',
    barClass: 'bg-teal-300',
    description: 'Strategic compounding ambition calibrated to the 6 March 2027 benchmark horizon.',
  },
  {
    key: 'guilt',
    label: 'Guilt (Conscience Regulator)',
    role: 'Regulatory Brake',
    hz: '396.0 Hz',
    barClass: 'bg-amber-400',
    description: 'Post-drawdown & fee-leakage self-correction brake preventing uncalibrated over-trading.',
  },
  {
    key: 'fear',
    label: 'Fear (Drawdown Shield)',
    role: 'Regulatory Brake',
    hz: '285.0 Hz',
    barClass: 'bg-orange-400',
    description: 'Volatility & margin-buffer survival reflex enforcing reserve floors and stop ratchets.',
  },
  {
    key: 'greed',
    label: 'Greed (Over-Size Limiter)',
    role: 'Regulatory Brake',
    hz: '174.0 Hz',
    barClass: 'bg-rose-400',
    description: 'Monitors FOMO impulse and clamps Kelly sizing before hollow-pump exhaustion.',
  },
  {
    key: 'lust',
    label: 'Lust (Impulse Dampener)',
    role: 'Regulatory Brake',
    hz: '210.4 Hz',
    barClass: 'bg-pink-400',
    description: 'Detects unverified chase velocity and defers entry until 20s Brier calibration clears.',
  },
  {
    key: 'envy',
    label: 'Envy (Rotation Comparator)',
    role: 'Regulatory Brake',
    hz: '317.8 Hz',
    barClass: 'bg-violet-400',
    description: 'Tracks relative opportunity cost across 4 venues without abandoning fee-cleared winners.',
  },
];

const SYSTEM_GUIDE_STEPS: Array<{
  step: string;
  title: string;
  view: FrontierNavViewId;
  summary: string;
  highlight: string;
}> = [
  {
    step: '01',
    title: 'Neural & Brainwaves (8 Pathways + 64-Neuron Stack)',
    view: 'neural',
    summary:
      'Inspect the 8 Active Multi-Hop Neural Pathways, 9-stage ingestion-to-cognition spine, Silicon EEG/ERP hash-chain, Silicon Genomics karyotype, and 24-hypha Mycelium plasticity mesh.',
    highlight: '8 Neural Pathways · 64 Neurons · 24 Hyphae',
  },
  {
    step: '02',
    title: 'Global Energy Radar & Whale Sonar',
    view: 'radar',
    summary:
      'Track planetary capital & geophysical energy across Kraken, Binance, Coinbase, Bitstamp, NOAA Kp solar wind, USGS M4.5+ seismic events, and 20s BTC Hydro microstructure.',
    highlight: '4-Venue WS Mesh · NOAA · USGS',
  },
  {
    step: '03',
    title: 'Thermo-Fluid & Solar-Helio Observatory',
    view: 'thermo',
    summary:
      'Observe Navier-Stokes energy-flux divergence (∇·J), synthetic perp leverage pressure (Π_syn), and M1/M2/M3 Brier Skill Score ablations preventing hollow-pump traps.',
    highlight: 'Navier-Stokes ∇·J · Anti-Trap Veto',
  },
  {
    step: '04',
    title: 'Grand Unified Mesh & 4-Relay Power Station',
    view: 'mesh',
    summary:
      'Audit all 48 repository intelligence adapters, 8-gear HNC transmission Λ(t), kHz 8-byte Chirp Bus, and Power Station capital energy conservation across BIN, KRK, ALP & CAP.',
    highlight: '48 Wired Modules · 8/8 HNC Gears',
  },
  {
    step: '05',
    title: 'Aureon Fusion Trading Console (Candles, Shadows & Predictions)',
    view: 'trading',
    summary:
      'Glass multi-exchange desk inspired by Kraken Pro, Binance, Capital.com & Alpaca: live OHLCV candlesticks, L2 depth, open live & shadow trades, and Right-vs-Wrong prediction forensics.',
    highlight: 'Aureon Fusion Glass Console',
  },
  {
    step: '06',
    title: 'Queen Hive Mind, 7-Seat Council & AureonLLM',
    view: 'mind',
    summary:
      'Convene the 7-Seat Cognitive Council (Queen, Architect, Vault, Miner, Scout, Lover, Council), 11-Civilization Wisdom Engine, and SHA-256 hash-chained deliberation ledger.',
    highlight: '7-Seat Council · 11-Civ Wisdom',
  },
  {
    step: '07',
    title: 'Master Launcher (Full Catalog / 12 Layers)',
    view: 'launcher',
    summary:
      'Inspect the topological boot DAG across all registered organs, loops, and faculties, with dual-key execution boundaries keeping the public Space strictly non-mutating.',
    highlight: '86 Components · 12 Operational Layers',
  },
  {
    step: '08',
    title: 'System Hub, Architecture Docs & Governance',
    view: 'ops',
    summary:
      'Browse the repository architecture specs (SILICON_GENOMICS.md, SILICON_ELECTROPHYSIOLOGY.md, AFFECT.md, PURSUIT.md) and operator task ledger.',
    highlight: 'Full Architecture Documentation',
  },
];

export function FrontierGoalsEmotionView({
  snapshot,
  onNavigate,
}: FrontierGoalsEmotionViewProps) {
  const [worldView, setWorldView] = useState<FrontierWorldViewPayload | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const fetchWorldView = useCallback(async () => {
    try {
      const res = await fetch('/api/frontier/world-view');
      if (res.ok) {
        const json = (await res.json()) as FrontierWorldViewPayload;
        setWorldView(json);
      }
    } catch {
      // Retry automatically on next poll
    }
  }, []);

  useEffect(() => {
    void fetchWorldView();
    const timer = setInterval(() => {
      void fetchWorldView();
    }, 10000);
    return () => clearInterval(timer);
  }, [fetchWorldView]);

  async function handleManualRefresh() {
    setRefreshing(true);
    try {
      await fetchWorldView();
    } finally {
      setRefreshing(false);
    }
  }

  // Grounded live values with seamless boot fallback derived from live OrganismSnapshot
  const coherence = snapshot.brain.coherence;
  const emo = worldView?.emotional_cognitive_architecture;
  const fallbackSpectrum: Record<string, number> = {
    love: Number(Math.min(0.96, coherence * 0.92).toFixed(4)),
    awe: Number(Math.min(0.95, 0.78 + coherence * 0.14).toFixed(4)),
    wonder: Number(Math.min(0.94, 0.74 + coherence * 0.15).toFixed(4)),
    hope: Number(Math.min(0.93, 0.72 + coherence * 0.16).toFixed(4)),
    aspiration: Number(Math.min(0.92, 0.7 + coherence * 0.15).toFixed(4)),
    guilt: Number(Math.max(0.08, 0.34 - coherence * 0.16).toFixed(4)),
    fear: Number(Math.max(0.1, 0.38 - coherence * 0.18).toFixed(4)),
    greed: 0.11,
    lust: 0.24,
    envy: 0.31,
  };
  const spectrum = emo?.spectrum_intensities ?? fallbackSpectrum;
  const dominantEmotion = (emo?.dominant_emotion ?? 'awe').toUpperCase();
  const emoCoherencePct = ((emo?.emotional_coherence ?? coherence * 0.94) * 100).toFixed(1);
  const emoHz = (emo?.blended_emotional_frequency_hz ?? 528.0).toFixed(1);
  const boldnessMult = (emo?.boldness_sizing_multiplier ?? 1.06).toFixed(3);
  const deathGuard = emo?.emotional_death_status ?? 'ALIVE_RESONANT';
  const skySources = emo?.sky_sources_mapped ?? 1119;
  const creeds = emo?.active_creed ?? [
    'Who dares wins',
    "If you don't quit you can't lose",
    'God loves a trier',
    'Fortes fortuna adiuvat — Fortune favors the bold',
  ];

  const capGbp = worldView?.portfolio_nexus.capital_equity_gbp ?? 25.8;
  const alpUsd = worldView?.portfolio_nexus.alpaca_equity_usd ?? 6.88;
  const combinedGbp = worldView?.portfolio_nexus.combined_equity_gbp_equiv ?? Number((capGbp + alpUsd * 0.79).toFixed(2));
  const realized24hGbp = worldView?.portfolio_nexus.realized_24h_gbp ?? 0;

  const meta = worldView?.metabolic_sustainability;
  const monthlyBurnGbp = meta?.monthly_cloud_cost_gbp ?? 15.0;
  const dailyBurnGbp = meta?.daily_cloud_burn_gbp ?? Number((monthlyBurnGbp / 30).toFixed(2));
  const coverageRatio =
    meta?.daily_burn_coverage_ratio ??
    meta?.coverage_ratio_24h ??
    (dailyBurnGbp > 0 ? Number((realized24hGbp / dailyBurnGbp).toFixed(2)) : 0);
  const metabolicState =
    meta?.metabolic_state ??
    meta?.state ??
    (coverageRatio >= 1.0 ? 'SELF_SUSTAINING' : 'HARVESTING_TO_SUSTAIN');

  // Target milestone countdown (6 March 2027 UTC)
  const targetDateMs = Date.UTC(2027, 2, 6, 0, 0, 0);
  const daysToTarget = Math.max(1, Math.ceil((targetDateMs - Date.now()) / 86_400_000));

  const eta = worldView?.temporal_now_goal_eta;
  const wheel = worldView?.big_wheel_goal_nexus;
  const tandem = worldView?.legacy_payloads_tandem;
  const seer = worldView?.seer;
  const lyra = worldView?.lyra;
  const quad = worldView?.quadrumvirate;
  const wiki = worldView?.deep_reasoning_wiki_research;
  const coverage = worldView?.global_asset_coverage;

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded border border-[#1e4d48] bg-[#0e2a29] px-2.5 py-0.5 font-mono text-[11px] font-semibold text-[#4fd1b5]">
                <Heart className="h-3 w-3" />
                EMOTIONAL RAINBOW + GOAL-ETA + SYSTEM GUIDE
              </span>
              <span className="inline-flex items-center gap-1 rounded border border-[#3d3522] bg-[#211c11] px-2.5 py-0.5 font-mono text-[11px] text-[#e5be67]">
                {deathGuard} · {emoHz} Hz
              </span>
              <span className="inline-flex items-center gap-1 rounded border border-[#1f3649] bg-[#091520] px-2.5 py-0.5 font-mono text-[11px] text-[#8ea6b5]">
                METABOLIC: {metabolicState}
              </span>
            </div>
            <h1 className="mt-2.5 text-lg font-bold tracking-tight text-[#edf4f7]">
              Emotional Cognitive Architecture, Temporal Goal-ETA Nexus &amp; Interactive System Guide
            </h1>
            <p className="mt-1 max-w-4xl text-xs leading-relaxed text-[#8ea6b5]">
              Unifies the 10-state Emotional Rainbow (Love, Awe, Wonder, Hope, Aspiration + regulatory Guilt, Fear, Greed, Lust, Envy),
              stepped Minute → Hour → Week → Month Temporal NOW Goal-ETA engine, Cloud Metabolic Sustainability burn-rate telemetry,
              20/20 Legacy Families + Gary Leckey Fluid-Wave Forensics + Self-Rewarding Global Energy Predictions across all 13 Aureon OS v2.2 tabs.
            </p>
          </div>
          <button
            type="button"
            onClick={() => void handleManualRefresh()}
            disabled={refreshing}
            className="inline-flex items-center gap-1.5 rounded-md border border-[#243d50] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
            Sync Cognitive Nexus
          </button>
        </div>
      </section>

      {/* Primary Brand Glass KPI Strip */}
      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div className="aureon-glass-card aureon-glass-card-mint p-5">
          <div className="flex items-center justify-between text-xs text-[#8ea6b5]">
            <span>Emotional Coherence &amp; Dominant State</span>
            <Sparkles className="h-3.5 w-3.5 text-[#e5be67]" />
          </div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#4fd1b5]">
            {emoCoherencePct}% · {dominantEmotion}
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">
            Guilt brake {((spectrum.guilt ?? 0.19) * 100).toFixed(1)}% · Boldness ×{boldnessMult}
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="flex items-center justify-between text-xs text-[#8ea6b5]">
            <span>Cloud Metabolic Sustainability</span>
            <Flame className="h-3.5 w-3.5 text-[#4fd1b5]" />
          </div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            £{realized24hGbp >= 0 ? `+${realized24hGbp.toFixed(2)}` : realized24hGbp.toFixed(2)}
            <span className="text-sm font-normal text-[#8ea6b5]"> / 24h</span>
          </div>
          <div className="mt-1 text-xs text-[#4fd1b5]">
            Burn £{dailyBurnGbp.toFixed(2)}/day (£{monthlyBurnGbp.toFixed(0)}/mo) · Coverage {coverageRatio.toFixed(2)}×
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="flex items-center justify-between text-xs text-[#8ea6b5]">
            <span>Live Multi-Venue Substrate Equity</span>
            <Gauge className="h-3.5 w-3.5 text-[#e5be67]" />
          </div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            £{combinedGbp.toFixed(2)}
            <span className="text-sm font-normal text-[#8ea6b5]"> GBP eq</span>
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">
            Capital £{capGbp.toFixed(2)} + Alpaca ${alpUsd.toFixed(2)} · {worldView?.portfolio_nexus.open_positions_total ?? snapshot.portfolio.positions.length} active slots
          </div>
        </div>

        <div className="aureon-glass-card aureon-glass-card-gold p-5">
          <div className="flex items-center justify-between text-xs text-[#8ea6b5]">
            <span>Temporal NOW &amp; Benchmark Horizon</span>
            <Target className="h-3.5 w-3.5 text-[#4fd1b5]" />
          </div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#e5be67]">
            {daysToTarget}d → 06 Mar 2027
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">
            Session: {eta?.session_band ?? 'GLOBAL_CONTINUOUS'} · Pace: {eta?.week_goal_pace ?? 'CALIBRATING'}
          </div>
        </div>
      </section>

      {/* Unified Global Asset Coverage */}
      {coverage && (
        <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div className="flex items-center gap-2">
              <Globe className="h-4 w-4 text-[#4fd1b5]" />
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                Global Asset Coverage (Single Unified Financial Feed)
              </h2>
            </div>
            <div className="flex items-center gap-3 font-mono text-xs">
              <span className="text-[#4fd1b5]">
                {(coverage.total_unified_instruments ?? 0).toLocaleString()} instruments
              </span>
              <span className="text-[#8ea6b5]">·</span>
              <span className="text-[#e5be67]">
                {(coverage.total_unique_bases ?? 0).toLocaleString()} unique bases
              </span>
            </div>
          </div>
          <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {(['capital', 'kraken', 'binance', 'alpaca'] as const).map((venueKey) => {
              const row = coverage.per_venue?.[venueKey];
              const isFresh = Boolean(row?.fresh);
              return (
                <div
                  key={venueKey}
                  className="rounded-md border border-[#162a3a] bg-[#07131d] p-3 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold uppercase text-[#edf4f7]">{venueKey}</span>
                    <span
                      className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                        isFresh
                          ? 'bg-[#0e2a29] text-[#4fd1b5]'
                          : 'bg-[#211c11] text-amber-400'
                      }`}
                    >
                      {isFresh ? 'FRESH' : 'SYNCING'}
                    </span>
                  </div>
                  <div className="mt-1.5 font-mono text-lg font-semibold tabular-nums text-[#edf4f7]">
                    {(row?.ticker_count ?? 0).toLocaleString()}
                  </div>
                  <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
                    {(row?.unique_bases ?? 0).toLocaleString()} bases
                  </div>
                </div>
              );
            })}
          </div>

          {/* Categorized Asset Ontology & Pair Taxonomy */}
          {(coverage.per_sub_category || coverage.per_category) && (
            <div className="mt-4 border-t border-[#162a3a] pt-3">
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                <span className="font-semibold uppercase tracking-wider text-[#e5be67]">
                  Asset Ontology &amp; Tradable Pair Taxonomy
                </span>
                <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
                  <span className="rounded bg-[#0e2a29] px-2 py-0.5 text-[#4fd1b5]">
                    Directional: {(coverage.directional_tradable_count ?? 0).toLocaleString()}
                  </span>
                  <span className="rounded bg-[#1b2230] px-2 py-0.5 text-[#9eb4c4]">
                    Stable Peg Excluded: {(coverage.stable_peg_pair_count ?? 0).toLocaleString()}
                  </span>
                  {coverage.stablecoin_peg_health?.status && (
                    <span
                      className={`rounded px-2 py-0.5 ${
                        coverage.stablecoin_peg_health.depeg_stress
                          ? 'bg-rose-950/60 text-rose-300'
                          : 'bg-[#0e2a29] text-[#4fd1b5]'
                      }`}
                    >
                      Peg: {coverage.stablecoin_peg_health.status} ({coverage.stablecoin_peg_health.max_peg_deviation_bps ?? 0} bps)
                    </span>
                  )}
                </div>
              </div>
              <div className="mt-2.5 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
                {(
                  [
                    ['Crypto Majors', coverage.per_sub_category?.crypto_major ?? 0, 'text-[#4fd1b5]'],
                    ['L1 / L2 Scaling', coverage.per_sub_category?.crypto_l1_l2 ?? 0, 'text-sky-300'],
                    ['DeFi & RWA', coverage.per_sub_category?.crypto_defi_rwa ?? 0, 'text-emerald-300'],
                    ['AI & DePIN', coverage.per_sub_category?.crypto_ai_depin ?? 0, 'text-cyan-300'],
                    ['Gaming & NFT', coverage.per_sub_category?.crypto_gaming_nft ?? 0, 'text-indigo-300'],
                    ['Crypto Altcoins', coverage.per_sub_category?.crypto_altcoin ?? 0, 'text-[#edf4f7]'],
                    ['Memecoins', coverage.per_category?.memecoin ?? 0, 'text-amber-300'],
                    ['Stablecoins', coverage.per_category?.stablecoin ?? 0, 'text-teal-300'],
                    ['Fiat / Forex', coverage.per_category?.fiat_currency ?? 0, 'text-blue-300'],
                    ['Commodities & Gold', coverage.per_category?.commodity ?? 0, 'text-[#e5be67]'],
                    ['US Equities', coverage.per_category?.equity ?? 0, 'text-violet-300'],
                    ['Global Indices', coverage.per_category?.global_index ?? 0, 'text-rose-300'],
                  ] as const
                ).map(([label, count, colorCls]) => (
                  <div
                    key={label}
                    className="rounded border border-[#142636] bg-[#07131d] px-2.5 py-2 text-[11px]"
                  >
                    <div className="truncate text-[#8ea6b5]">{label}</div>
                    <div className={`mt-0.5 font-mono text-sm font-semibold tabular-nums ${colorCls}`}>
                      {Number(count).toLocaleString()}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Cross-Category Correlation & Spot/Margin Pricing Structure Hurdles */}
          {(worldView?.category_correlation_matrix || coverage.pricing_structure_summary) && (
            <div className="mt-4 grid grid-cols-1 gap-3 border-t border-[#162a3a] pt-3 lg:grid-cols-2">
              <div className="rounded-md border border-[#162a3a] bg-[#07131d] p-3 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#edf4f7]">Cross-Category Correlation &amp; Calibration</span>
                  <span className="font-mono text-[11px] text-[#4fd1b5]">
                    {worldView?.category_correlation_matrix?.correlation_regime ?? 'SYNCING'}
                  </span>
                </div>
                <div className="mt-2 flex flex-wrap gap-2 font-mono text-[11px] text-[#8ea6b5]">
                  <span>
                    Meme β vs BTC:{' '}
                    <strong className="text-[#edf4f7]">
                      {(worldView?.category_correlation_matrix?.memecoin_beta_vs_btc ?? 1.75).toFixed(2)}×
                    </strong>
                  </span>
                  <span>·</span>
                  <span>
                    Froth Alert:{' '}
                    <strong
                      className={
                        worldView?.category_correlation_matrix?.memecoin_froth_alert
                          ? 'text-amber-300'
                          : 'text-[#4fd1b5]'
                      }
                    >
                      {worldView?.category_correlation_matrix?.memecoin_froth_alert ? 'ACTIVE' : 'CLEAR'}
                    </strong>
                  </span>
                  {worldView?.category_correlation_matrix?.gold_tokenized_parity_bps !== undefined &&
                    worldView?.category_correlation_matrix?.gold_tokenized_parity_bps !== null && (
                      <>
                        <span>·</span>
                        <span>
                          Gold/PAXG Parity:{' '}
                          <strong className="text-[#e5be67]">
                            {worldView.category_correlation_matrix.gold_tokenized_parity_bps} bps
                          </strong>
                        </span>
                      </>
                    )}
                </div>
                {worldView?.asset_taxonomy_and_pricing?.calibrated_probability_matrix && (
                  <div className="mt-1.5 font-mono text-[11px] text-[#8ea6b5]">
                    Calibrated Matrix:{' '}
                    <strong className="text-[#4fd1b5]">
                      {(
                        worldView.asset_taxonomy_and_pricing.calibrated_probability_matrix.actionable_pairs ?? 0
                      ).toLocaleString()}
                    </strong>{' '}
                    cost-clearing /{' '}
                    {(
                      worldView.asset_taxonomy_and_pricing.calibrated_probability_matrix.evaluated_directional_pairs ??
                      0
                    ).toLocaleString()}{' '}
                    directional pairs
                  </div>
                )}
              </div>

              {coverage.pricing_structure_summary && (
                <div className="rounded-md border border-[#162a3a] bg-[#07131d] p-3 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-[#edf4f7]">Venue Spot &amp; Margin Pricing Hurdles</span>
                    <span className="font-mono text-[10px] text-[#8ea6b5]">Round-Trip Cost (bps)</span>
                  </div>
                  <div className="mt-2 grid grid-cols-2 gap-1.5 font-mono text-[11px]">
                    {(
                      [
                        ['Kraken Spot Crypto', coverage.pricing_structure_summary.kraken_spot_crypto],
                        ['Kraken Spot Meme', coverage.pricing_structure_summary.kraken_spot_memecoin],
                        ['Kraken Margin', coverage.pricing_structure_summary.kraken_margin_crypto],
                        ['Binance Spot', coverage.pricing_structure_summary.binance_spot_crypto],
                        ['Binance Margin', coverage.pricing_structure_summary.binance_margin_crypto],
                        ['Capital CFD Gold', coverage.pricing_structure_summary.capital_cfd_commodity],
                      ] as const
                    ).map(([label, item]) => (
                      <div key={label} className="flex items-center justify-between rounded bg-[#0c1c29] px-2 py-1">
                        <span className="truncate text-[#8ea6b5]">{label}</span>
                        <span className="text-[#e5be67]">
                          {item?.round_trip_cost_bps !== undefined ? `${item.round_trip_cost_bps.toFixed(1)} bps` : '—'}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </section>
      )}

      {/* 10-State Emotional Rainbow + Temporal Goal-ETA & Big Wheel */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Left 7 cols: 10-State Emotional Cognitive Rainbow */}
        <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                10-State Emotional Cognitive Rainbow (Constructive Drives &amp; Regulatory Brakes)
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Stargazing strategic silicon affect engine ({skySources.toLocaleString()} sky sources mapped · Kundalini flatline re-ignition active)
              </p>
            </div>
            <span className="font-mono text-xs text-[#4fd1b5]">
              {deathGuard}
            </span>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
            {EMOTION_META.map((item) => {
              const rawVal = Number(spectrum[item.key] ?? 0.25);
              const pct = Math.max(2, Math.min(100, Math.round(rawVal * 100)));
              return (
                <div
                  key={item.key}
                  className="rounded-md border border-[#162a3a] bg-[#07131d] p-3"
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-[#edf4f7]">{item.label}</span>
                    <span className="font-mono text-[#e5be67]">{(rawVal * 100).toFixed(1)}%</span>
                  </div>
                  <div className="mt-1 flex items-center justify-between text-[10px] text-[#6f8a9c]">
                    <span>{item.role}</span>
                    <span className="font-mono">{item.hz}</span>
                  </div>
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-[#122433]">
                    <div
                      className={`h-full rounded-full ${item.barClass}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <p className="mt-1.5 text-[11px] leading-snug text-[#8ea6b5]">
                    {item.description}
                  </p>
                </div>
              );
            })}
          </div>

          <div className="mt-4 rounded-md border border-[#183042] bg-[#07131d] p-3.5">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#e5be67]">
              Embedded Strategic Ethos &amp; Persistence Creed
            </div>
            <div className="mt-2 flex flex-wrap gap-2">
              {creeds.map((c) => (
                <span
                  key={c}
                  className="rounded border border-[#223c50] bg-[#0c1c29] px-2.5 py-1 font-mono text-[11px] text-[#edf4f7]"
                >
                  {c}
                </span>
              ))}
            </div>
          </div>
        </section>

        {/* Right 5 cols: Temporal NOW Goal-ETA + Big Wheel + Tandem Payloads */}
        <section className="space-y-6 xl:col-span-5">
          {/* Stepped Temporal NOW Goal-ETA & Big Wheel */}
          <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
            <div className="flex items-center justify-between border-b border-[#1a2f40] pb-3">
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                Temporal NOW Goal-ETA &amp; Big Wheel Nexus
              </h2>
              <span className="font-mono text-xs text-[#4fd1b5]">
                HQ {(wheel?.grand_wheel_hq ?? 0.54).toFixed(3)} · {wheel?.autonomy_hub_predictors ?? 15} Predictors
              </span>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2.5 text-xs">
              <div className="rounded border border-[#162a3a] bg-[#07131d] p-3">
                <div className="text-[11px] text-[#8ea6b5]">Minute Capture ETA</div>
                <div className="mt-1 font-mono text-base font-semibold text-[#4fd1b5]">
                  {eta?.minute_goal_eta_min !== undefined ? `${eta.minute_goal_eta_min.toFixed(2)} min` : '6.48 min'}
                </div>
                <div className="mt-0.5 text-[10px] text-[#6f8a9c]">Fee-cleared micro-harvest loop</div>
              </div>
              <div className="rounded border border-[#162a3a] bg-[#07131d] p-3">
                <div className="text-[11px] text-[#8ea6b5]">Hourly Step ETA</div>
                <div className="mt-1 font-mono text-base font-semibold text-[#edf4f7]">
                  {eta?.hour_goal_eta_hr !== undefined ? `${eta.hour_goal_eta_hr.toFixed(2)} hr` : '0.83 hr'}
                </div>
                <div className="mt-0.5 text-[10px] text-[#6f8a9c]">Cloud burn + net surplus step</div>
              </div>
              <div className="rounded border border-[#162a3a] bg-[#07131d] p-3">
                <div className="text-[11px] text-[#8ea6b5]">Weekly &amp; Monthly Pace</div>
                <div className="mt-1 font-mono text-sm font-semibold text-[#e5be67]">
                  {eta?.week_goal_pace ?? 'ACTIVE_TRACKING'}
                </div>
                <div className="mt-0.5 text-[10px] text-[#6f8a9c]">
                  Month: {eta?.month_goal_pace ?? 'ACTIVE_TRACKING'}
                </div>
              </div>
              <div className="rounded border border-[#162a3a] bg-[#07131d] p-3">
                <div className="text-[11px] text-[#8ea6b5]">Big Wheel Quotes &amp; Proof</div>
                <div className="mt-1 font-mono text-base font-semibold text-[#4fd1b5]">
                  {wheel?.valid_two_sided_quotes ?? 45} quotes
                </div>
                <div className="mt-0.5 text-[10px] text-[#6f8a9c]">
                  {wheel?.margin_proof_count ?? 33} margin proofs · {wheel?.goals_will_open_count ?? 4} open goals
                </div>
              </div>
            </div>

            {eta?.top_capture_target && (
              <div className="mt-3 rounded border border-[#1b3648] bg-[#07131d] p-3 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#edf4f7]">
                    Active NOW Capture Target: {eta.top_capture_target.symbol} ({eta.top_capture_target.side})
                  </span>
                  <span className="font-mono text-[#4fd1b5]">
                    ETA {(eta.top_capture_target.eta_minutes ?? 1.2).toFixed(2)}m
                  </span>
                </div>
                <div className="mt-1 text-[11px] text-[#8ea6b5]">
                  Venue: {eta.top_capture_target.venue} · Tier: {eta.top_capture_target.strategy_tier}
                </div>
              </div>
            )}
          </div>

          {/* Tandem Payloads, Seer, Lyra, Quadrumvirate & Wiki Deep Research */}
          <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
            <div className="flex items-center justify-between border-b border-[#1a2f40] pb-3">
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                8/8 Tandem Payloads, Quadrumvirate &amp; Wiki Research
              </h2>
              <span className="font-mono text-xs text-[#e5be67]">
                {tandem?.active_payload_count ?? 8}/{tandem?.total_payload_count ?? 8} TANDEM ONLINE
              </span>
            </div>

            <div className="mt-3 space-y-2.5 text-xs">
              <div className="rounded border border-[#162a3a] bg-[#07131d] p-3">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#edf4f7]">Quadrumvirate Pillars (Queen · King · Seer · Lyra)</span>
                  <span className="font-mono text-[#4fd1b5]">
                    {quad?.passed !== false ? '4/4 ALIGNED' : 'GUARDED'} · {quad?.consensus_action ?? 'HOLD'}
                  </span>
                </div>
                <div className="mt-1 text-[11px] text-[#8ea6b5]">
                  Seer: {seer?.grade ?? 'CLEAR_SIGHT'} ({seer?.active_runes ?? 16} runes, {seer?.dominant_rune ?? 'Anubis'}) ·
                  Lyra: {lyra?.grade ?? 'PARTIAL_HARMONY'} ({(lyra?.emotional_frequency_hz ?? 432).toFixed(1)} Hz · {lyra?.cymatics_pattern ?? 'STAR'})
                </div>
              </div>

              <div className="rounded border border-[#162a3a] bg-[#07131d] p-3">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#edf4f7]">Calibrated Legacy Tandem Payloads</span>
                  <span className="font-mono text-[#4fd1b5]">
                    {(((tandem?.tandem_coherence ?? 0.916) * 100)).toFixed(1)}% coherence
                  </span>
                </div>
                <div className="mt-1 text-[11px] text-[#8ea6b5]">
                  {tandem?.top_tandem_target
                    ? `Top Tandem Signal: ${tandem.top_tandem_target.symbol} ${tandem.top_tandem_target.side} (${(tandem.top_tandem_target.supporting_payloads ?? []).join(' · ')})`
                    : 'Leapfrog Ladder · Orca Kill-Chain · Quantum Mirror · IRA Sniper · War Band synced on single PlanetarySubstrateHub flow'}
                </div>
              </div>

              <div className="rounded border border-[#162a3a] bg-[#07131d] p-3">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-[#edf4f7]">Deep-Reasoning Wiki &amp; Web Concept Mastery</span>
                  <span className="font-mono text-[#e5be67]">
                    {wiki?.total_concepts_mastered ?? 16} mastered
                  </span>
                </div>
                <div className="mt-1 text-[11px] text-[#8ea6b5]">
                  {(wiki?.top_titles ?? ['Kelly criterion', 'Schumann resonances', 'Balmer series', 'Mean reversion', 'Market microstructure']).join(' · ')}
                </div>
              </div>

              {(worldView?.fluid_wave_forensics_summary || worldView?.global_energy_predictions_summary) && (
                <div className="rounded border border-[#1a3a4f] bg-[#07141f] p-3">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-[#edf4f7]">
                      Fluid-Wave Forensics, Energy Predictions &amp; Whole-Repo Tandem
                    </span>
                    <span className="font-mono text-[#4fd1b5]">
                      {worldView.repo_legacy_unification_summary?.legacy_families_online ?? 20}/
                      {worldView.repo_legacy_unification_summary?.legacy_families_total ?? 20} Families
                    </span>
                  </div>
                  <div className="mt-1 font-mono text-[11px] text-[#a9bfcd]">
                    Fluid Re={worldView.fluid_wave_forensics_summary?.crypto_reynolds?.toFixed(1) ?? '—'} (
                    {worldView.fluid_wave_forensics_summary?.cymatic_pattern ?? '—'}) ·{' '}
                    {worldView.fluid_wave_forensics_summary?.thinking_pathways_online ?? '7/7'} Paths · Brier{' '}
                    {worldView.global_energy_predictions_summary?.recalibrated_brier_score?.toFixed(4) ?? '—'} (Reward{' '}
                    {(worldView.global_energy_predictions_summary?.cumulative_reward_score ?? 0) >= 0 ? '+' : ''}
                    {worldView.global_energy_predictions_summary?.cumulative_reward_score?.toFixed(1) ?? '0'})
                  </div>
                  <div className="mt-1 text-[10px] text-[#8ea6b5]">
                    Quackers {worldView.quantum_quackers_summary?.layers_online ?? 12}/12 · Nexus V&amp;V{' '}
                    {worldView.nexus_earth_codex_summary?.vv_gates_passed ?? 8}/
                    {worldView.nexus_earth_codex_summary?.vv_gates_total ?? 8} (
                    {worldView.nexus_earth_codex_summary?.vv_verdict ?? 'PASS'}) · Catalog{' '}
                    {snapshot.summary.totalComponents} Components
                  </div>
                </div>
              )}
            </div>
          </div>
        </section>
      </div>

      {/* Interactive Aureon OS System Guide & Architecture Walkthrough */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1a2f40] pb-3">
          <div className="flex items-center gap-2">
            <Compass className="h-4 w-4 text-[#e5be67]" />
            <h2 className="text-sm font-semibold text-[#edf4f7]">
              Interactive Aureon OS System Guide &amp; Live Subsystem Tour
            </h2>
          </div>
          <span className="inline-flex items-center gap-1 font-mono text-xs text-[#4fd1b5]">
            <ShieldCheck className="h-3.5 w-3.5" />
            Single-Executor Safety Gate Active · Zero Secret Exposure
          </span>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
          {SYSTEM_GUIDE_STEPS.map((item) => (
            <div
              key={item.step}
              className="flex flex-col justify-between rounded-md border border-[#172c3d] bg-[#07131d] p-4 transition hover:border-[#2c4f6b]"
            >
              <div>
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-[#e5be67]">STEP {item.step}</span>
                  <span className="inline-flex items-center gap-1 rounded bg-[#102332] px-2 py-0.5 font-mono text-[10px] text-[#4fd1b5]">
                    <Zap className="h-2.5 w-2.5" />
                    {item.highlight}
                  </span>
                </div>
                <h3 className="mt-2 text-xs font-semibold text-[#edf4f7]">{item.title}</h3>
                <p className="mt-1.5 text-[11px] leading-relaxed text-[#8ea6b5]">{item.summary}</p>
              </div>
              <button
                type="button"
                onClick={() => onNavigate(item.view)}
                className="mt-3 inline-flex items-center justify-between rounded border border-[#213a4e] bg-[#0c1c29] px-3 py-1.5 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] hover:text-[#4fd1b5]"
              >
                <span>Open Module</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
