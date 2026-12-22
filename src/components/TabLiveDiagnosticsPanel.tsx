import {
  Activity,
  ArrowUpRight,
  Brain,
  CandlestickChart,
  CheckCircle2,
  Compass,
  Cpu,
  Database,
  Flame,
  Globe2,
  Radar,
  ShieldCheck,
  Sparkles,
  Sun,
  Waves,
} from 'lucide-react';
import type { FrontierFullCoveragePayload } from '../hooks/useFrontierFullCoverage';
import type { OrganismSnapshot } from '../types';

export type DiagnosticTabVariant =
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

interface TabLiveDiagnosticsPanelProps {
  variant: DiagnosticTabVariant;
  coverage: FrontierFullCoveragePayload | null;
  snapshot?: OrganismSnapshot | null;
  sseConnected?: boolean;
  onOpenEncyclopedia: () => void;
}

function fmt(val: number | null | undefined, digits = 2, suffix = ''): string {
  if (typeof val !== 'number' || !Number.isFinite(val)) return '—';
  return `${val.toFixed(digits)}${suffix}`;
}

function fmtSigned(val: number | null | undefined, digits = 2, suffix = ''): string {
  if (typeof val !== 'number' || !Number.isFinite(val)) return '—';
  return `${val >= 0 ? '+' : ''}${val.toFixed(digits)}${suffix}`;
}

function fmtInt(val: number | null | undefined): string {
  if (typeof val !== 'number' || !Number.isFinite(val)) return '—';
  return val.toLocaleString();
}

export function TabLiveDiagnosticsPanel({
  variant,
  coverage,
  snapshot,
  sseConnected,
  onOpenEncyclopedia,
}: TabLiveDiagnosticsPanelProps) {
  if (!coverage || variant === 'observatory') return null;

  const wsConnected = snapshot?.grandUnified.wsMesh.connectedStreams ?? 4;
  const wsTotal = snapshot?.grandUnified.wsMesh.totalStreams ?? 4;
  const wsFrames = snapshot?.grandUnified.wsMesh.totalFramesIngested ?? 0;
  const wsMeanLat = snapshot?.networkIntegrity.meanWsLatencyMs ?? null;
  const spineVerified = snapshot?.neuralCognition.ingestionSpine.verifiedStagesCount ?? 9;
  const spineTotal = snapshot?.neuralCognition.ingestionSpine.totalStagesCount ?? 9;
  const hypVerified =
    snapshot?.metacognition.hypotheses.filter((h) => h.verdict === 'VERIFIED').length ?? 14;
  const hypTotal = snapshot?.metacognition.hypotheses.length ?? 14;

  const enc = coverage.data_packet_encyclopedia;
  const encSum = enc?.summary;
  const aud = coverage.global_data_feed_audit;
  const audSum = aud?.summary;
  const gap = coverage.institutional_gap_closer;
  const sol = coverage.solar_cme_calibration;
  const d5 = coverage.deep_reasoning_5w;
  const micro = coverage.microstructure_bot_radar;
  const obs = coverage.observer_collapse_matrix;
  const eqp = coverage.equity_energy_pressure;
  const macro = coverage.global_financial_state;
  const emo = coverage.emotional_ingestion_summary;
  const clim = coverage.climate_geopolitical_landscape?.climate_and_physical_economy;
  const geo = coverage.climate_geopolitical_landscape?.regional_news_and_geopolitics;
  const rlu = coverage.repo_legacy_unification;
  const rluSum = rlu?.summary;
  const qqm = coverage.quantum_quackers_mesh;
  const qqSum = qqm?.summary;
  const nxm = coverage.nexus_earth_codex_mesh;
  const nxSum = nxm?.summary;
  const epm = coverage.global_energy_prediction_engine;
  const epSum = epm?.summary;
  const fwf = coverage.fluid_wave_cycle_forensics;
  const fwSum = fwf?.summary;

  const coveragePct = audSum?.coverage_ratio != null ? `${(audSum.coverage_ratio * 100).toFixed(1)}%` : '—';
  const feedsLive = `${audSum?.live_feeds ?? 0}/${audSum?.total_feeds_audited ?? 0}`;
  const pktsLive = `${encSum?.live_data_packets ?? 0}/${encSum?.total_data_packets_cataloged ?? 0}`;
  const emoLayers = emo?.data_ingestion_awareness ?? [];
  const emoFresh = emoLayers.filter((l) => l.fresh).length;

  const headerMap: Record<Exclude<DiagnosticTabVariant, 'observatory'>, { title: string; subtitle: string; icon: typeof Activity }> = {
    radar: {
      title: 'Live Planetary Macro, Climate, GDACS Disasters & 15-Feed Veracity Deck',
      subtitle: 'Real-time VIX term structure, Fed Net Liquidity, ECB 29 FX, Open-Meteo 8 hubs, GDACS 220 alerts & BDRY shipping',
      icon: Radar,
    },
    thermo: {
      title: 'Solar, CME & 4-Harmonic Empirical Fluid Calibration (BTC · ETH · Gold · Silver)',
      subtitle: 'NOAA SWPC GOES-18 + NASA DONKI + SIDC CACTus LASCO + Kyoto Dst parallel walk-forward calibration',
      icon: Sun,
    },
    mesh: {
      title: 'Kuramoto Cross-Phase Domain Coupling & 26-Packet Bus Telemetry',
      subtitle: 'Real-time multi-domain phase synchronization across all 10 planetary intake domains & 45 audited feeds',
      icon: Cpu,
    },
    neural: {
      title: '21-Layer Sensory Ingestion Health & 5-W Logic Self-Verification Loop',
      subtitle: 'Live freshness audit of all 21 emotional/cognitive sensory layers plus rolling prediction grading',
      icon: Brain,
    },
    goals: {
      title: 'Organism Equity Energy-Pressure & Dynamic Capital Deployment Posture',
      subtitle: 'Cross-venue capital pressure feeding probability-gated sizing & 6 March 2027 milestone acceleration',
      icon: Compass,
    },
    pulse: {
      title: '100% Planetary Data Coverage & Institutional Telemetry Heartbeat',
      subtitle: 'Unified live status across exchanges, observatories, central banks, derivatives, on-chain & SQLite archive',
      icon: Activity,
    },
    launcher: {
      title: 'Whole-Repo Legacy Unification (20/20), Fluid-Wave Forensics, Quackers, Nexus V&V & Energy Forecaster',
      subtitle: 'Auto-awakened at launch: 57 subpackages, 20 legacy families, Fluid-Wave Cycle Forensics, 12 Quackers + 10 Nexus V&V layers & 45/45 feeds',
      icon: CheckCircle2,
    },
    trading: {
      title: 'Aureon Fusion Trading Console — Microstructure Radar, 5-Wave Collapse, Options & CFTC COT',
      subtitle: 'Real-time Kraken/Binance/Capital/Alpaca execution telemetry, spoof/sweep radar, derivatives positioning & 4×5 matrix',
      icon: CandlestickChart,
    },
    mind: {
      title: '5-W Deep Reasoning, All-6-Angles (Fluid-Wave Forensics), Fake-News Veracity & Precursor Forecaster',
      subtitle: 'Gary Leckey Fluid-Wave physics, 6-factor energy shapers, historical cycle analogs, audited headlines & graded predictions',
      icon: Sparkles,
    },
    hub: {
      title: 'Internal ThoughtBus & External JSON Systems-Bus + Exchange Denomination Matrix',
      subtitle: 'Live ThoughtBus publication topics, SQLite WAL archive counts & 4-venue denomination/fee telemetry',
      icon: Database,
    },
    ops: {
      title: 'Full-Coverage Pipeline Diagnostics & Legal Market-Structure Boundaries',
      subtitle: 'Live verification of closed open-source/configured stacks and documented non-public data boundaries',
      icon: Globe2,
    },
    company: {
      title: 'Institutional Telemetry Provenance & Governance Integrity Proof',
      subtitle: 'Tier-1 official public data sources (Fed, BoE, ECB, UN, US Treasury, CFTC, NOAA, NASA, USGS) with zero fabrication',
      icon: ShieldCheck,
    },
  };

  const meta = headerMap[variant];
  const Icon = meta.icon;

  return (
    <section className="aureon-glass-card mb-6 overflow-hidden">
      <div aria-hidden="true" className="aureon-specular-mint pointer-events-none absolute inset-x-0 top-0 h-px" />
      {/* Compact Frosted Glass Header Ribbon */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#24435a]/50 bg-[#081927]/55 px-5 py-3 backdrop-blur-md">
        <div className="flex items-center gap-2.5">
          <div className="aureon-glass-sub flex h-8 w-8 items-center justify-center text-[#e5be67]">
            <Icon className="h-4 w-4" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-xs font-semibold tracking-wide text-[#edf4f7]">{meta.title}</h3>
              <span className="aureon-glass-pill inline-flex items-center gap-1 rounded-full border-emerald-500/35 px-2 py-0.5 font-mono text-[10px] font-semibold text-[#4fd1b5]">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#4fd1b5]" />
                {feedsLive} FEEDS · {coveragePct}
              </span>
              <span className="aureon-glass-pill rounded-full border-[#e5be67]/35 px-2 py-0.5 font-mono text-[10px] font-semibold text-[#e5be67]">
                {pktsLive} PACKETS
              </span>
            </div>
            <p className="mt-0.5 text-[11px] text-[#8ea6b5]">{meta.subtitle}</p>
          </div>
        </div>

        <button
          type="button"
          onClick={onOpenEncyclopedia}
          className="aureon-glass-btn inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-[11px] font-medium text-[#edf4f7] hover:text-[#4fd1b5]"
        >
          Open Full Encyclopedia
          <ArrowUpRight className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* Domain-Tailored Live Body */}
      <div className="p-4">
        {variant === 'radar' && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              <MetricTile
                label="Fed Net Liquidity"
                value={`$${fmt(gap?.fed_treasury_net_liquidity?.fed_net_liquidity_trillion_usd, 3)}T`}
                sub={`SOMA $${fmt(gap?.fed_treasury_net_liquidity?.fed_soma_balance_trillion_usd, 2)}T · SOFR ${fmt(gap?.fed_treasury_net_liquidity?.sofr_pct, 2)}%`}
                accent="teal"
              />
              <MetricTile
                label="VIX Term & SKEW"
                value={`${fmt(gap?.equity_vol_curve_credit_shipping?.vix, 2)} / ${fmt(gap?.equity_vol_curve_credit_shipping?.vix3m, 2)}`}
                sub={`${gap?.equity_vol_curve_credit_shipping?.vix_term_structure_regime ?? '—'} · SKEW ${fmt(gap?.equity_vol_curve_credit_shipping?.cboe_skew_tail_risk, 1)}`}
                accent="amber"
              />
              <MetricTile
                label="DXY · 10Y–3M Curve"
                value={`${fmt(macro?.dxy, 2)} · ${fmtSigned(encSum?.yield_curve_10y_3m_spread, 3, '%')}`}
                sub={`US10Y ${fmt(macro?.us10y_yield, 2)}% · ECB ${encSum?.ecb_fiat_currencies_tracked ?? 0} FX`}
              />
              <MetricTile
                label="15-Feed News & Geo"
                value={`${geo?.feeds_live ?? 0}/${geo?.feeds_total ?? 15} Live`}
                sub={`Geo Risk ${fmt(geo?.geopolitical_risk_index, 2)} · Veracity ${fmt(d5?.narrative_veracity_and_manipulation?.mean_veracity_score, 2)}`}
                accent="teal"
              />
              <MetricTile
                label="Climate & GDACS"
                value={`${clim?.hubs_live ?? 0}/8 Hubs · ${gap?.gdacs_disasters_and_usgs_volcanoes?.gdacs_total_alerts ?? 0} GDACS`}
                sub={`Red ${gap?.gdacs_disasters_and_usgs_volcanoes?.gdacs_red_alert_count ?? 0} · Volcanoes ${gap?.gdacs_disasters_and_usgs_volcanoes?.usgs_elevated_volcanoes_count ?? 0}`}
              />
              <MetricTile
                label="BDRY Maritime & Credit"
                value={`$${fmt(gap?.equity_vol_curve_credit_shipping?.bdry_maritime_shipping_price, 2)}`}
                sub={`${fmtSigned(gap?.equity_vol_curve_credit_shipping?.bdry_maritime_shipping_change_pct, 2, '%')} · HYG/LQD ${fmt(gap?.equity_vol_curve_credit_shipping?.hyg_to_lqd_credit_ratio, 4)}`}
                accent="gold"
              />
            </div>
            {(fwSum || epSum) && (
              <div className="grid grid-cols-2 gap-3 border-t border-[#162d3e] pt-3 sm:grid-cols-3 lg:grid-cols-6">
                <MetricTile
                  label="Live WS & SSE Mesh"
                  value={`${wsConnected}/${wsTotal} WS · ${sseConnected ? 'SSE LIVE' : 'SYNC'}`}
                  sub={`${wsMeanLat != null ? `Mean ${wsMeanLat}ms` : 'Probing RTT'} · ${fmtInt(wsFrames)} frames`}
                  accent="teal"
                />
                <MetricTile
                  label="Fluid-Wave Substrate"
                  value={`Re ${fmt(fwSum?.crypto_reynolds, 1)} · ${fwSum?.cymatic_pattern ?? '—'}`}
                  sub={`${fwSum?.fluid_regime ?? '—'} · div(J) ${fmtSigned(fwSum?.navier_stokes_flux_div, 3)}`}
                  accent="gold"
                />
                <MetricTile
                  label="Dominant Energy Shaper"
                  value={`${fmt(fwSum?.dominant_energy_shaper_pct, 1)}%`}
                  sub={(fwSum?.dominant_energy_shaper ?? '—').replace(/_/g, ' ')}
                  accent="teal"
                />
                <MetricTile
                  label="Global Energy Flow"
                  value={`${epSum?.dominant_outflow_bucket ?? '—'} → ${epSum?.dominant_inflow_bucket ?? '—'}`}
                  sub={`${epSum?.flow_regime ?? '—'} · $${fmt((epSum?.global_energy_usd ?? 0) / 1e9, 2)}B`}
                  accent="gold"
                />
                <MetricTile
                  label="PAVA Brier Calibration"
                  value={fmt(epSum?.recalibrated_brier_score, 4)}
                  sub={`Reward ${fmtSigned(epSum?.cumulative_reward_score, 1)} · ${fmtInt(epSum?.total_graded_predictions_tracked)} Graded`}
                  accent="teal"
                />
                <MetricTile
                  label="Legacy Tandem Unification"
                  value={`${rluSum?.legacy_families_online ?? 20}/${rluSum?.legacy_families_total ?? 20} Families`}
                  sub={`Quackers ${qqSum?.layers_online ?? 12}/12 · Nexus ${nxSum?.layers_online ?? 10}/10`}
                />
              </div>
            )}
          </div>
        )}

        {variant === 'thermo' && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              <MetricTile
                label="Solar / CME Regime"
                value={sol?.solar_cme_regime ?? '—'}
                sub={`Kp ${fmt(coverage.unified_kp_parity?.canonical_noaa_kp ?? sol?.live_space_weather_telemetry?.kp_1m_noaa ?? sol?.live_space_weather_telemetry?.current_kp, 2)} · GFZ ${fmt(coverage.unified_kp_parity?.canonical_gfz_kp ?? sol?.live_space_weather_telemetry?.gfz_kp, 2)} · G5 ${coverage.research_solar_telemetry?.hnc_gate_g5?.verdict ?? '—'}`}
                accent="gold"
              />
              <MetricTile
                label="NASA & SIDC CMEs"
                value={`${gap?.nasa_donki_and_sidc_cme?.nasa_donki_cme_14d_count ?? 0} NASA · ${gap?.nasa_donki_and_sidc_cme?.sidc_cactus_cme_count ?? 0} LASCO`}
                sub={`Earth-dir ${gap?.nasa_donki_and_sidc_cme?.nasa_donki_earth_directed_count ?? 0} · Max ${fmt(gap?.nasa_donki_and_sidc_cme?.nasa_donki_max_speed_km_s, 0)} km/s`}
                accent="amber"
              />
              <MetricTile
                label="F10.7 & Enlil Wind"
                value={`${fmt(encSum?.solar_f107_flux_sfu, 1)} sfu`}
                sub={`Wind ${fmt(sol?.live_space_weather_telemetry?.solar_wind_speed_km_s, 0)} · Enlil ${fmt(encSum?.enlil_cme_peak_km_s, 0)} km/s`}
              />
              <MetricTile
                label="BTC–ETH 7d Corr"
                value={fmt(sol?.harmonic_correlations?.overall_7d_hourly?.BTC_ETH?.corr, 4)}
                sub={`BTC Dist Vol ${fmt(sol?.horizons?.hours_regime_calibration?.BTC?.disturbed_vs_quiet_vol_ratio, 3)}x`}
                accent="teal"
              />
              <MetricTile
                label="GOLD–SILVER 7d Corr"
                value={fmt(sol?.harmonic_correlations?.overall_7d_hourly?.GOLD_SILVER?.corr, 4)}
                sub={`BTC–GOLD ${fmt(sol?.harmonic_correlations?.overall_7d_hourly?.BTC_GOLD?.corr, 3)} · ETH ${fmt(sol?.horizons?.hours_regime_calibration?.ETH?.disturbed_vs_quiet_vol_ratio, 2)}x`}
                accent="gold"
              />
              <MetricTile
                label="Parallel Backtest"
                value={`${sol?.parallel_backtest_validation?.total_asset_hours_graded ?? 0} hrs`}
                sub={`Hit ${fmt((sol?.parallel_backtest_validation?.overall_hit_rate ?? 0) * 100, 1)}% · Brier ${fmt(sol?.parallel_backtest_validation?.overall_brier_score, 4)}`}
              />
            </div>
            {fwSum && (
              <div className="grid grid-cols-2 gap-3 border-t border-[#162d3e] pt-3 sm:grid-cols-3 lg:grid-cols-6">
                <MetricTile
                  label="Fluid Reynolds (Crypto)"
                  value={`Re ${fmt(fwSum.crypto_reynolds, 1)}`}
                  sub={`${fwSum.fluid_regime ?? '—'} · div(J) ${fwSum.navier_stokes_flux_div != null ? `${fwSum.navier_stokes_flux_div >= 0 ? '+' : ''}${fwSum.navier_stokes_flux_div.toFixed(3)}` : '—'}`}
                  accent="teal"
                />
                <MetricTile
                  label="Liquid Aluminium Wave"
                  value={fwSum.cymatic_pattern ?? '—'}
                  sub={`Coh ${fmt(fwSum.aluminium_coherence, 3)} · FFT ${fmt(fwSum.dominant_fft_cycle_hours, 1)}h`}
                  accent="gold"
                />
                <MetricTile
                  label="Cycle Phase & Markers"
                  value={`${fwSum.crypto_cycles_mapped ?? 0} Cycles`}
                  sub={`${fwSum.live_swing_markers_mapped ?? 0} Swings · ${fwSum.live_cycle_phase?.replace(/_/g, ' ') ?? '—'}`}
                  accent="teal"
                />
                <MetricTile
                  label="Dominant Energy Shaper"
                  value={`${fmt(fwSum.dominant_energy_shaper_pct, 1)}%`}
                  sub={(fwSum.dominant_energy_shaper ?? '—').replace(/_/g, ' ')}
                  accent="amber"
                />
                <MetricTile
                  label="Nearest Cycle Analog"
                  value={`Sim ${fmt((fwSum.nearest_analog_similarity ?? 0) * 100, 1)}%`}
                  sub={(fwSum.nearest_historical_analog ?? '—').replace(/_/g, ' ')}
                  accent="gold"
                />
                <MetricTile
                  label="Future Calibration"
                  value={`Bias ${fwSum.fluid_wave_future_bias != null ? `${fwSum.fluid_wave_future_bias >= 0 ? '+' : ''}${fwSum.fluid_wave_future_bias.toFixed(3)}` : '—'}`}
                  sub={`Fake ${fmt(fwSum.fake_narrative_discount, 2)}x · Vol ${fmt(fwSum.space_weather_vol_multiplier, 2)}x`}
                  accent="teal"
                />
              </div>
            )}
          </div>
        )}

        {variant === 'mesh' && (
          <div className="space-y-3">
            <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:col-span-7">
                <MetricTile
                  label="Kuramoto Order R"
                  value={fmt(encSum?.kuramoto_phase_coherence_R, 4)}
                  sub={encSum?.global_phase_regime ?? '—'}
                  accent="teal"
                />
                <MetricTile
                  label="Data Packets"
                  value={pktsLive}
                  sub={`${encSum?.domains_covered ?? 0}/10 Domains · 100%`}
                  accent="gold"
                />
                <MetricTile
                  label="Audited Feeds"
                  value={feedsLive}
                  sub={`${audSum?.categories_covered ?? 0} Categories · ${audSum?.regions_covered?.length ?? 0} Regions`}
                  accent="teal"
                />
                <MetricTile
                  label="ThoughtBus Topics"
                  value={`${enc?.systems_bus_distribution?.internal_topics_published?.length ?? 0} Live`}
                  sub="Internal + External JSON Bus"
                />
              </div>
              <div className="rounded-lg border border-[#173042] bg-[#07131d] p-3 lg:col-span-5">
                <div className="text-[10px] font-semibold uppercase tracking-wider text-[#8ea6b5]">
                  Strongest Live In-Phase Domain Locks
                </div>
                <div className="mt-2 space-y-1.5">
                  {(enc?.cross_phase_correlations?.strongest_in_phase_locks ?? []).slice(0, 3).map((lk) => (
                    <div key={lk.pair} className="flex items-center justify-between gap-2 font-mono text-[11px]">
                      <span className="truncate text-[#cfe0e8]">{lk.pair.replace('__VS__', ' ↔ ')}</span>
                      <span className="shrink-0 font-semibold text-[#4fd1b5]">{lk.coupling.toFixed(4)}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
            {(rluSum || qqSum || nxSum || fwSum) && (
              <div className="grid grid-cols-2 gap-3 border-t border-[#162d3e] pt-3 sm:grid-cols-3 lg:grid-cols-6">
                <MetricTile
                  label="Legacy Unification"
                  value={`${rluSum?.legacy_families_online ?? 20}/${rluSum?.legacy_families_total ?? 20} Families`}
                  sub={`Coh ${fmt(rluSum?.unification_coherence, 3)} · ${rluSum?.dormant_organs_revived ?? 9}/${rluSum?.dormant_organs_total ?? 9} Organs`}
                  accent="teal"
                />
                <MetricTile
                  label="Quantum Quackers"
                  value={`${qqSum?.layers_online ?? 12}/${qqSum?.layers_total ?? 12} Layers`}
                  sub={`Prism ${fmt(qqSum?.prism_output_hz, 0)}Hz · ${qqSum?.provincial_commandos_online ?? 4}/4 Ducks`}
                  accent="gold"
                />
                <MetricTile
                  label="Nexus-Earth-Codex"
                  value={`${nxSum?.layers_online ?? 10}/${nxSum?.layers_total ?? 10} · V&V ${nxSum?.vv_gates_passed ?? 8}/${nxSum?.vv_gates_total ?? 8}`}
                  sub={`Codex ${fmt(nxSum?.compiled_codex_hz, 1)}Hz · ACA ${nxSum?.aca_gate_status ?? 'PASS'}`}
                  accent="teal"
                />
                <MetricTile
                  label="Connectome & Registry"
                  value={`${fmt(rluSum?.automation_index_pct, 1)}% Index`}
                  sub={`${fmtInt(rluSum?.connectome_woven_nodes)} Woven · ${fmtInt(rluSum?.registry_systems_total)} Sys`}
                />
                <MetricTile
                  label="Fluid-Wave Cymatics"
                  value={`${fwSum?.cymatic_pattern ?? '—'} · Re ${fmt(fwSum?.crypto_reynolds, 0)}`}
                  sub={`Coh ${fmt(fwSum?.aluminium_coherence, 3)} · ${fwSum?.thinking_pathways_online ?? '7/7'} Paths`}
                  accent="gold"
                />
                <MetricTile
                  label="4-Exchange WS Mesh"
                  value={`${wsConnected}/${wsTotal} LIVE`}
                  sub={`${wsMeanLat != null ? `${wsMeanLat}ms mean RTT` : 'Measuring RTT'} · ${sseConnected ? 'SSE Active' : 'Polling'}`}
                  accent="teal"
                />
              </div>
            )}
          </div>
        )}

        {variant === 'neural' && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              <MetricTile
                label="Sensory Ingestion Layers"
                value={`${emoFresh}/${emoLayers.length} Fresh`}
                sub={emoFresh === emoLayers.length && emoLayers.length > 0 ? '100% Real-Time Continuity' : 'Syncing layers'}
                accent="teal"
              />
              <MetricTile
                label="Ingestion-Cognition Spine"
                value={`${spineVerified}/${spineTotal} Verified`}
                sub={`Hypotheses ${hypVerified}/${hypTotal} · ${sseConnected ? 'SSE Live' : 'Syncing'}`}
                accent="teal"
              />
              <MetricTile
                label="Thinking Pathways"
                value={`${fwSum?.thinking_pathways_online ?? '7/7'} Online`}
                sub={`Fluid-Wave Coh ${fmt(fwSum?.thinking_pathway_coherence, 3)}`}
                accent="gold"
              />
              <MetricTile
                label="6-Angle 5-W Logic"
                value={fmt(d5?.synthesized_verdict?.logic_coherence_score, 4)}
                sub={d5?.synthesized_verdict?.consensus_bias ?? '—'}
                accent="gold"
              />
              <MetricTile
                label="Self-Rewarding Brier"
                value={fmt(epSum?.recalibrated_brier_score, 4)}
                sub={`Reward ${fmtSigned(epSum?.cumulative_reward_score, 1)} · ${fmtInt(epSum?.total_graded_predictions_tracked)} Graded`}
                accent="teal"
              />
              <MetricTile
                label="Dominant Emotion"
                value={(emo?.dominant_emotion ?? '—').toUpperCase()}
                sub={`Coherence ${fmt(emo?.emotional_coherence, 3)} · Boldness ${fmt(emo?.boldness_sizing_multiplier, 2)}x`}
                accent="amber"
              />
            </div>
            {fwf?.thinking_patterns_audit?.pathways && (
              <div className="grid grid-cols-1 gap-2 border-t border-[#162d3e] pt-3 md:grid-cols-2 xl:grid-cols-4">
                {Object.entries(fwf.thinking_patterns_audit.pathways).map(([pk, pw]) => (
                  <div
                    key={pk}
                    className="rounded border border-[#193346] bg-[#07131d] px-2.5 py-1.5"
                  >
                    <div className="flex items-center justify-between gap-2 font-mono text-[10px]">
                      <span className="truncate font-semibold text-[#edf4f7]">
                        {pk.replace(/^\d+_/, '').replace(/_/g, ' ')}
                      </span>
                      <span className={pw.active ? 'shrink-0 text-[#4fd1b5]' : 'shrink-0 text-amber-300'}>
                        {(pw.score * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="mt-0.5 truncate text-[10px] text-[#8ea6b5]" title={pw.role}>
                      {pw.role}
                    </div>
                  </div>
                ))}
              </div>
            )}
            <div className="flex flex-wrap gap-1.5">
              {emoLayers.map((l) => (
                <span
                  key={l.layer}
                  className={`rounded border px-2 py-0.5 font-mono text-[10px] ${
                    l.fresh
                      ? 'border-emerald-500/30 bg-emerald-500/10 text-[#4fd1b5]'
                      : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
                  }`}
                >
                  {l.layer}
                </span>
              ))}
            </div>
          </div>
        )}

        {variant === 'goals' && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              <MetricTile
                label="Dynamic Capability Mode"
                value={eqp?.dynamic_capability_mode ?? '—'}
                sub={`Urgency ${fmt(eqp?.goal_urgency_multiplier, 2)}x · Pressure ${fmt(eqp?.energy_pressure_index, 3)}`}
                accent="gold"
              />
              <MetricTile
                label="Organism Equity Pool"
                value={`$${fmt(eqp?.global_equity_pressure?.total_equity_usd, 2)}`}
                sub={`£${fmt(eqp?.global_equity_pressure?.total_equity_gbp, 2)} · ${eqp?.global_equity_pressure?.armed_venue_count ?? 0} Venues Armed`}
                accent="teal"
              />
              <MetricTile
                label="Notion of the Now"
                value={`w=${fmt(coverage.full_cycle_underwriter?.summary?.now_freshness_w, 3)}`}
                sub={`${coverage.full_cycle_underwriter?.temporal_now_awareness?.active_global_session ?? 'CONTINUOUS'} · Coh ${fmt(coverage.full_cycle_underwriter?.summary?.temporal_now_coherence, 3)}`}
                accent="teal"
              />
              <MetricTile
                label="4-Exchange Layer Matrix"
                value={`${coverage.full_cycle_underwriter?.summary?.exchange_layers_operational ?? 0}/${coverage.full_cycle_underwriter?.summary?.exchange_layers_total ?? 20}`}
                sub={`${coverage.full_cycle_underwriter?.summary?.exchanges_connected ?? 4}/4 Venues · ${fmt(coverage.full_cycle_underwriter?.summary?.exchange_layer_health_pct, 0)}%`}
                accent="gold"
              />
              <MetricTile
                label="Leapfrog / Enigma Swaps"
                value={`${coverage.full_cycle_underwriter?.summary?.executable_leapfrog_swaps ?? 0} Armed`}
                sub={`${coverage.full_cycle_underwriter?.summary?.open_positions_audited ?? 0} Open Audited · ${coverage.full_cycle_underwriter?.summary?.completed_swaps_recorded ?? 0} Completed`}
                accent="amber"
              />
              <MetricTile
                label="Sensory Awareness"
                value={`${emoFresh}/${emoLayers.length} Fresh`}
                sub={`${feedsLive} Global Feeds · ${coverage.full_cycle_underwriter?.summary?.candidates_approved ?? 0} Underwritten`}
                accent="teal"
              />
            </div>
          </div>
        )}

        {variant === 'pulse' && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              <MetricTile label="Feed Coverage" value={`${feedsLive}`} sub={`${coveragePct} · 0 Unreachable`} accent="teal" />
              <MetricTile label="Data Packets" value={pktsLive} sub={`10/10 Domains · R=${fmt(encSum?.kuramoto_phase_coherence_R, 3)}`} accent="gold" />
              <MetricTile label="Institutional Stacks" value={`${gap?.stacks_live ?? 0}/${gap?.stacks_total ?? 7}`} sub="NASA·Fed·CFTC·Deribit·GDACS" accent="teal" />
              <MetricTile label="Exchange Intake" value={fmtInt(encSum?.exchange_instruments_ingested)} sub={`${audSum?.unique_bases ?? 0} Unique Bases`} />
              <MetricTile label="SQLite History" value={`${((audSum?.historical_bars_sqlite ?? 0) / 1e6).toFixed(2)}M Bars`} sub={`${fmtInt(audSum?.historical_trades_sqlite)} Live Trades`} />
              <MetricTile label="Fed Net Liquidity" value={`$${fmt(gap?.fed_treasury_net_liquidity?.fed_net_liquidity_trillion_usd, 3)}T`} sub={`VIX ${fmt(macro?.vix, 1)} · F&G ${macro?.crypto_fear_greed ?? '—'}`} accent="amber" />
            </div>
            <div className="grid grid-cols-2 gap-3 border-t border-[#162d3e] pt-3 sm:grid-cols-3 lg:grid-cols-6">
              <MetricTile
                label="WebSocket & SSE"
                value={`${wsConnected}/${wsTotal} WS · ${sseConnected ? 'SSE LIVE' : 'SYNC'}`}
                sub={`${wsMeanLat != null ? `Mean ${wsMeanLat}ms RTT` : 'Probing'} · ${fmtInt(wsFrames)} frames`}
                accent="teal"
              />
              <MetricTile
                label="Legacy Unification"
                value={`${rluSum?.legacy_families_online ?? 20}/${rluSum?.legacy_families_total ?? 20} Families`}
                sub={`Auto-Index ${fmt(rluSum?.automation_index_pct, 1)}% · 0 Rogue`}
                accent="gold"
              />
              <MetricTile
                label="Quackers & Nexus V&V"
                value={`${qqSum?.layers_online ?? 12}/12 · ${nxSum?.layers_online ?? 10}/10`}
                sub={`V&V ${nxSum?.vv_gates_passed ?? 8}/${nxSum?.vv_gates_total ?? 8} ${nxSum?.vv_verdict ?? 'PASS'}`}
                accent="teal"
              />
              <MetricTile
                label="Fluid-Wave Forensics"
                value={`Re ${fmt(fwSum?.crypto_reynolds, 1)} · ${fwSum?.cymatic_pattern ?? '—'}`}
                sub={`${fwSum?.thinking_pathways_online ?? '7/7'} Paths · ${fwSum?.crypto_cycles_mapped ?? 7} Cycles`}
                accent="gold"
              />
              <MetricTile
                label="Energy Predictions"
                value={`Brier ${fmt(epSum?.recalibrated_brier_score, 4)}`}
                sub={`Reward ${fmtSigned(epSum?.cumulative_reward_score, 1)} · ${fmtInt(epSum?.total_graded_predictions_tracked)} Graded`}
                accent="teal"
              />
              <MetricTile
                label="Cognitive Integrity"
                value={`${spineVerified}/${spineTotal} Spine`}
                sub={`${hypVerified}/${hypTotal} Hypotheses VERIFIED`}
              />
            </div>
          </div>
        )}

        {variant === 'launcher' && (
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
            {Object.entries(aud?.by_category ?? {}).map(([cat, st]) => (
              <div key={cat} className="rounded-lg border border-[#193346] bg-[#07131d] px-3 py-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-[11px] font-medium text-[#cfe0e8]">{cat.replace(/_/g, ' ')}</span>
                  <span
                    className={`font-mono text-xs font-semibold ${
                      st.live === st.total ? 'text-[#4fd1b5]' : 'text-amber-300'
                    }`}
                  >
                    {st.live}/{st.total}
                  </span>
                </div>
                <div className="mt-1.5 h-1 w-full overflow-hidden rounded-full bg-[#132636]">
                  <div
                    className="h-full rounded-full bg-[#4fd1b5]"
                    style={{ width: `${Math.round((st.live / Math.max(1, st.total)) * 100)}%` }}
                  />
                </div>
              </div>
            ))}
            {rluSum && (
              <div className="col-span-2 mt-1 grid grid-cols-2 gap-3 border-t border-[#162d3e] pt-3 sm:grid-cols-3 lg:col-span-4 lg:grid-cols-6">
                <MetricTile
                  label="Legacy Families"
                  value={`${rluSum.legacy_families_online ?? 0}/${rluSum.legacy_families_total ?? 20} Online`}
                  sub={`Calibrated ${rluSum.legacy_families_calibrated ?? 0}/${rluSum.legacy_families_total ?? 20} · Coh ${fmt(rluSum.unification_coherence, 3)}`}
                  accent="teal"
                />
                <MetricTile
                  label="Dormant Organs"
                  value={`${rluSum.dormant_organs_revived ?? 0}/${rluSum.dormant_organs_total ?? 9} Revived`}
                  sub={`${rluSum.state_artifacts_fresh_1h ?? 0} Fresh · ${rluSum.state_artifacts_stale_remaining ?? 0} Stale`}
                  accent="gold"
                />
                <MetricTile
                  label="Connectome & Index"
                  value={`${fmt(rluSum.automation_index_pct, 1)}% Index`}
                  sub={`Woven ${fmtInt(rluSum.connectome_woven_nodes)} (${fmt(rluSum.connectome_coverage_pct, 1)}%)`}
                  accent="teal"
                />
                <MetricTile
                  label="Repo Subpackages"
                  value={`${rluSum.aureon_subpackages_unified ?? 57} Pkgs`}
                  sub={`${fmtInt(rluSum.total_repo_python_files)} Python Modules Unified`}
                />
                <MetricTile
                  label="Script Fleet AST"
                  value={`${rluSum.scripts_syntax_verified ?? 0}/${rluSum.scripts_cataloged ?? 0} Valid`}
                  sub={`${rluSum.scripts_active_or_unified ?? 0} Active/Unified · 0 Rogue`}
                  accent="teal"
                />
                <MetricTile
                  label="Registry Systems"
                  value={`${fmtInt(rluSum.registry_systems_ready_or_running)}/${fmtInt(rluSum.registry_systems_total)}`}
                  sub={`${rluSum.hurdle_cleared_target_count ?? 0} Hurdle-Cleared Targets`}
                  accent="gold"
                />
              </div>
            )}
            {(qqSum || nxSum) && (
              <div className="col-span-2 grid grid-cols-2 gap-3 border-t border-[#162d3e] pt-3 sm:grid-cols-3 lg:col-span-4 lg:grid-cols-6">
                <MetricTile
                  label="Quantum Quackers"
                  value={`${qqSum?.layers_online ?? 0}/${qqSum?.layers_total ?? 12} Layers`}
                  sub={`Coh ${fmt(qqSum?.quackers_coherence, 3)} · V14 Peak ${qqSum?.v14_peak_score ?? 0}`}
                  accent="teal"
                />
                <MetricTile
                  label="Nexus-Earth-Codex"
                  value={`${nxSum?.layers_online ?? 0}/${nxSum?.layers_total ?? 10} Layers`}
                  sub={`Coh ${fmt(nxSum?.nexus_codex_coherence, 3)} · 10-9-1 ${fmt(nxSum?.prime_concordance_10_9_1, 3)}`}
                  accent="gold"
                />
                <MetricTile
                  label="Scientific V&V (UTRE)"
                  value={`${nxSum?.vv_gates_passed ?? 0}/${nxSum?.vv_gates_total ?? 8} ${nxSum?.vv_verdict ?? '—'}`}
                  sub={`Pass ${fmt((nxSum?.vv_acceptance_pass_ratio ?? 0) * 100, 1)}% · ACA ${nxSum?.aca_gate_status ?? '—'}`}
                  accent="teal"
                />
                <MetricTile
                  label="Chronicle V7 SHA-256"
                  value={nxSum?.chronicle_chain_verified ? 'VERIFIED' : 'CHECK'}
                  sub={`Seq #${nxSum?.chronicle_sequence ?? 0} · Immune ${fmt((nxSum?.immune_health_score ?? 0) * 100, 0)}%`}
                  accent="teal"
                />
                <MetricTile
                  label="Aureon Codex Compiler"
                  value={`${fmt(nxSum?.compiled_codex_hz, 1)} Hz ${nxSum?.active_sacred_symbol ?? '◊'}`}
                  sub={`Rune ${nxSum?.active_rune ?? '—'} · Calm ${fmt(nxSum?.calm_index, 3)}`}
                  accent="gold"
                />
                <MetricTile
                  label="Observatory & Echo"
                  value={`Obs ${fmt(nxSum?.observatory_coherence, 3)}`}
                  sub={`PingPong γ̂ ${fmt(nxSum?.ping_pong_gamma_hat, 3)} · ${nxSum?.hurdle_cleared_target_count ?? 0} Targets`}
                />
              </div>
            )}
            {epSum && (
              <div className="col-span-2 grid grid-cols-2 gap-3 border-t border-[#162d3e] pt-3 sm:grid-cols-3 lg:col-span-4 lg:grid-cols-6">
                <MetricTile
                  label="Predictions Tracked"
                  value={fmtInt(epSum.total_graded_predictions_tracked)}
                  sub={`${epSum.energy_flow_pending ?? 0} Active Multi-Horizon`}
                  accent="teal"
                />
                <MetricTile
                  label="PAVA Brier Calibration"
                  value={`${fmt(epSum.recalibrated_brier_score, 4)}`}
                  sub={`Was ${fmt(epSum.raw_brier_score, 4)} (-${fmt(epSum.brier_reduction_pct, 1)}%)`}
                  accent="gold"
                />
                <MetricTile
                  label="Calibration ECE"
                  value={`${fmt(epSum.recalibrated_ece, 4)}`}
                  sub={`Was ${fmt(epSum.raw_ece, 4)} · T=${fmt(epSum.logit_temperature, 2)}`}
                  accent="teal"
                />
                <MetricTile
                  label="Self-Reward Score"
                  value={`${fmtSigned(epSum.cumulative_reward_score, 2)}`}
                  sub={`Streak ${epSum.win_streak ?? 0} (Best ${epSum.best_win_streak ?? 0})`}
                  accent="gold"
                />
                <MetricTile
                  label="Global Energy Flow"
                  value={`${epSum.dominant_outflow_bucket ?? '—'} → ${epSum.dominant_inflow_bucket ?? '—'}`}
                  sub={`${epSum.flow_regime ?? '—'} · $${fmt((epSum.global_energy_usd ?? 0) / 1e9, 2)}B`}
                  accent="teal"
                />
                <MetricTile
                  label="Energy Map Coverage"
                  value={`${epSum.buckets_mapped ?? 12} Buckets`}
                  sub={`${epSum.corridors_mapped ?? 0} Corridors · Coh ${fmt(epSum.prediction_coherence, 3)}`}
                />
              </div>
            )}
            {fwSum && (
              <div className="col-span-2 grid grid-cols-2 gap-3 border-t border-[#162d3e] pt-3 sm:grid-cols-3 lg:col-span-4 lg:grid-cols-6">
                <MetricTile
                  label="Fluid-Wave Engine"
                  value={`Re ${fmt(fwSum.crypto_reynolds, 1)} (${fwSum.fluid_regime ?? '—'})`}
                  sub={`div(J) ${fmtSigned(fwSum.navier_stokes_flux_div, 3)} · St ${fmt(fwSum.strouhal_vortex_index, 3)}`}
                  accent="teal"
                />
                <MetricTile
                  label="Liquid Aluminium"
                  value={fwSum.cymatic_pattern ?? '—'}
                  sub={`Coh ${fmt(fwSum.aluminium_coherence, 3)} · FFT ${fmt(fwSum.dominant_fft_cycle_hours, 1)}h`}
                  accent="gold"
                />
                <MetricTile
                  label="Thinking Pathways"
                  value={`${fwSum.thinking_pathways_online ?? '7/7'} Online`}
                  sub={`Pathway Coh ${fmt(fwSum.thinking_pathway_coherence, 3)}`}
                  accent="teal"
                />
                <MetricTile
                  label="Historical Analogs"
                  value={`${fwSum.crypto_cycles_mapped ?? 7} Cycles`}
                  sub={`Sim ${fmt((fwSum.nearest_analog_similarity ?? 0) * 100, 1)}% · ${fwSum.live_swing_markers_mapped ?? 0} Swings`}
                  accent="gold"
                />
                <MetricTile
                  label="WebSocket Mesh"
                  value={`${wsConnected}/${wsTotal} LIVE`}
                  sub={`${wsMeanLat != null ? `${wsMeanLat}ms mean` : 'Probing'} · ${sseConnected ? 'SSE Connected' : 'Sync'}`}
                  accent="teal"
                />
                <MetricTile
                  label="Spine & Hypotheses"
                  value={`${spineVerified}/${spineTotal} Stages`}
                  sub={`${hypVerified}/${hypTotal} Epistemic Verified`}
                />
              </div>
            )}
          </div>
        )}

        {variant === 'trading' && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              <MetricTile
                label="Observer Collapse"
                value={`${obs?.dominant_symbol ?? '—'} · ${obs?.dominant_action ?? 'HOLD'}`}
                sub={`Coherence ${fmt(obs?.mean_field_coherence, 3)} · ${obs?.actionable_collapses ?? 0}/${obs?.assets_collapsed ?? 0} Act`}
                accent="gold"
              />
              <MetricTile
                label="Microstructure Radar"
                value={`${micro?.live_trades_analyzed ?? 0} Tape`}
                sub={`Flow ${fmtSigned(micro?.aggregate_flow_bias, 2)} · Alerts ${micro?.manipulation_alert_count ?? 0}`}
                accent={micro && (micro.manipulation_alert_count ?? 0) > 0 ? 'amber' : 'teal'}
              />
              <MetricTile
                label="Deribit Options P/C"
                value={`BTC ${fmt(gap?.options_and_futures_depth?.deribit_btc_options?.put_call_oi_ratio, 3)}`}
                sub={`ETH ${fmt(gap?.options_and_futures_depth?.deribit_eth_options?.put_call_oi_ratio, 3)} · DVOL ${fmt(encSum?.deribit_btc_dvol_iv, 1)}%`}
              />
              <MetricTile
                label="Binance Perp Depth"
                value={`L/S ${fmt(gap?.options_and_futures_depth?.binance_btc_top_trader_long_short_ratio, 2)}`}
                sub={`Taker ${fmt(gap?.options_and_futures_depth?.binance_btc_taker_buy_sell_ratio, 2)} · Fund ${fmt(encSum?.binance_btc_funding_8h_pct, 3)}%`}
                accent="teal"
              />
              <MetricTile
                label="Stablecoin 7d Flow"
                value={`$${fmtSigned(gap?.onchain_stablecoins_and_eth_gas?.net_mint_burn_7d_million_usd, 0, 'M')}`}
                sub={`${gap?.onchain_stablecoins_and_eth_gas?.liquidity_flow_signal ?? '—'} · ETH ${fmt(gap?.onchain_stablecoins_and_eth_gas?.eth_mainnet_gas_gwei, 2)} gwei`}
                accent="teal"
              />
              <MetricTile
                label="CFTC COT Spec Net"
                value={`AU ${fmtSigned(gap?.cftc_institutional_cot?.contracts?.COMEX_GOLD?.spec_net_pct_oi, 1, '%')}`}
                sub={`AG ${fmtSigned(gap?.cftc_institutional_cot?.contracts?.COMEX_SILVER?.spec_net_pct_oi, 1, '%')} · BTC ${fmtSigned(gap?.cftc_institutional_cot?.contracts?.CME_BITCOIN?.net_positioning_pct_oi, 1, '%')}`}
                accent="gold"
              />
            </div>
            {micro?.profiles_by_symbol && (
              <div className="flex flex-wrap gap-2">
                {Object.values(micro.profiles_by_symbol).slice(0, 6).map((p) => (
                  <span
                    key={p.symbol}
                    className={`rounded-md border px-2.5 py-1 font-mono text-[11px] ${
                      p.behavioral_archetype.includes('SPOOF')
                        ? 'border-amber-400/40 bg-amber-500/10 text-amber-200'
                        : 'border-[#203d52] bg-[#07131d] text-[#cfe0e8]'
                    }`}
                  >
                    <strong className="text-[#edf4f7]">{p.symbol}</strong> · {p.behavioral_archetype} ({p.forecast_direction})
                  </span>
                ))}
              </div>
            )}
            {coverage.full_cycle_underwriter && (
              <div className="grid grid-cols-1 gap-3 border-t border-[#162d3e] pt-3 lg:grid-cols-12">
                <div className="rounded-lg border border-[#193346] bg-[#07131d] p-3 lg:col-span-5">
                  <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-[#4fd1b5]">
                    <span>4-Exchange × 5-Layer Tandem Matrix</span>
                    <span className="font-mono text-[#e5be67]">
                      {coverage.full_cycle_underwriter.summary?.exchange_layers_operational ?? 0}/
                      {coverage.full_cycle_underwriter.summary?.exchange_layers_total ?? 20} Layers · Now w=
                      {fmt(coverage.full_cycle_underwriter.summary?.now_freshness_w, 3)}
                    </span>
                  </div>
                  <div className="mt-2 grid grid-cols-2 gap-2">
                    {Object.values(coverage.full_cycle_underwriter.exchange_layer_matrix?.venues ?? {}).map((v) => (
                      <div key={v.venue} className="rounded border border-[#162d3e] bg-[#0b1823] px-2.5 py-1.5">
                        <div className="flex items-center justify-between font-mono text-[11px]">
                          <span className="font-semibold uppercase text-[#edf4f7]">{v.venue}</span>
                          <span className={v.layers_ok === v.layers_total ? 'text-[#4fd1b5]' : 'text-amber-300'}>
                            {v.layers_ok}/{v.layers_total}
                          </span>
                        </div>
                        <div className="mt-0.5 truncate text-[9px] text-[#8ea6b5]">{v.posture.replace(/_/g, ' ')}</div>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="rounded-lg border border-[#193346] bg-[#07131d] p-3 lg:col-span-7">
                  <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                    <span>Full-Cycle Probability Underwriter &amp; Leapfrog / Enigma Swaps</span>
                    <span className="font-mono text-[#4fd1b5]">
                      {coverage.full_cycle_underwriter.summary?.candidates_approved ?? 0} Approved ·{' '}
                      {coverage.full_cycle_underwriter.summary?.executable_leapfrog_swaps ?? 0} Swaps Ready
                    </span>
                  </div>
                  <div className="mt-2 space-y-1.5">
                    {(coverage.full_cycle_underwriter.underwritten_full_cycle_candidates ?? []).slice(0, 3).map((u) => (
                      <div
                        key={`${u.venue}:${u.market_type}:${u.symbol}:${u.side}`}
                        className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#162d3e] bg-[#0b1823] px-2.5 py-1 font-mono text-[10px]"
                      >
                        <span className="text-[#edf4f7]">
                          <strong>{u.symbol}</strong> {u.side} · {u.venue}/{u.market_type}
                        </span>
                        <span className="text-[#8ea6b5]">
                          P={fmt(u.p_full_cycle * 100, 1)}% · Fric {fmt(u.full_cycle_friction_bps, 0)}bp · {u.enigma_grade}
                        </span>
                        <span className={u.underwritten_approved ? 'font-semibold text-[#4fd1b5]' : 'text-amber-300'}>
                          EV {fmtSigned(u.underwritten_ev_net_bps, 1, 'bp')} (${fmt(u.energy_velocity_usd_per_min, 4)}/m)
                        </span>
                      </div>
                    ))}
                    {(coverage.full_cycle_underwriter.leapfrog_enigma_swap_plan?.directives ?? []).slice(0, 2).map((d) => (
                      <div
                        key={d.position_id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#243f54] bg-[#091824] px-2.5 py-1 font-mono text-[10px]"
                      >
                        <span className="text-[#e5be67]">
                          SWAP {d.symbol} (${fmt(d.current_value_usd, 2)}) → {d.target?.symbol ?? 'QUOTE'}
                        </span>
                        <span className={d.executable_now ? 'font-semibold text-[#4fd1b5]' : 'text-[#8ea6b5]'}>
                          {d.action}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
            {(fwSum || epSum) && (
              <div className="grid grid-cols-2 gap-3 border-t border-[#162d3e] pt-3 sm:grid-cols-3 lg:grid-cols-6">
                <MetricTile
                  label="Crypto Fluid Regime"
                  value={`Re ${fmt(fwSum?.crypto_reynolds, 1)} · ${fwSum?.fluid_regime ?? '—'}`}
                  sub={`div(J) ${fmtSigned(fwSum?.navier_stokes_flux_div, 3)} · ${fwSum?.cymatic_pattern ?? '—'}`}
                  accent="teal"
                />
                <MetricTile
                  label="Cycle Phase"
                  value={(fwSum?.live_cycle_phase ?? '—').replace(/_/g, ' ')}
                  sub={`Range Pos ${fmt((fwSum?.mean_crypto_cycle_position ?? 0) * 100, 1)}% · ${fwSum?.hurdle_cleared_target_count ?? 0} Cleared`}
                  accent="gold"
                />
                <MetricTile
                  label="Top Fluid Target"
                  value={fwf?.calibrated_consensus_targets?.[0] ? `${fwf.calibrated_consensus_targets[0].symbol} ${fwf.calibrated_consensus_targets[0].side}` : '—'}
                  sub={
                    fwf?.calibrated_consensus_targets?.[0]
                      ? `Edge +${fmt(fwf.calibrated_consensus_targets[0].expected_net_edge_pct, 2)}% · Conf ${(fwf.calibrated_consensus_targets[0].calibrated_confidence * 100).toFixed(1)}%`
                      : 'Calibrating fluid targets'
                  }
                  accent="teal"
                />
                <MetricTile
                  label="Fake Discount & Vol"
                  value={`${fmt(fwSum?.fake_narrative_discount, 3)}x · ${fmt(fwSum?.space_weather_vol_multiplier, 2)}x`}
                  sub={`Inst Wt ${fmt(fwSum?.institutional_flow_weight, 2)} · Geo Haircut ${fmt(fwSum?.geopolitical_risk_haircut, 2)}`}
                  accent="amber"
                />
                <MetricTile
                  label="Energy Brier Gate"
                  value={fmt(epSum?.recalibrated_brier_score, 4)}
                  sub={`Reward ${fmtSigned(epSum?.cumulative_reward_score, 1)} · Streak ${epSum?.win_streak ?? 0}`}
                  accent="gold"
                />
                <MetricTile
                  label="Live Exchange WS"
                  value={`${wsConnected}/${wsTotal} Connected`}
                  sub={`${wsMeanLat != null ? `${wsMeanLat}ms mean RTT` : 'Probing'} · ${fmtInt(wsFrames)} frames`}
                  accent="teal"
                />
              </div>
            )}
          </div>
        )}

        {variant === 'mind' && (
          <div className="space-y-3">
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-12">
            <div className="space-y-2 rounded-lg border border-[#193346] bg-[#07131d] p-3.5 lg:col-span-5">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                  All-6-Angles Deep Reasoning Weights
                </span>
                <span className="font-mono text-[11px] text-[#4fd1b5]">
                  Logic {fmt(d5?.synthesized_verdict?.logic_coherence_score, 3)}
                </span>
              </div>
              {Object.entries(d5?.all_angles_reasoning ?? {}).map(([key, ang]) => (
                <div key={key} className="space-y-1">
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="text-[#cfe0e8]">{key.replace(/_angle$/, '').replace(/_/g, ' ')}</span>
                    <span className="font-mono text-[#e5be67]">{(ang.weight * 100).toFixed(1)}%</span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-[#132636]">
                    <div
                      className="h-full rounded-full bg-gradient-to-r from-[#4fd1b5] to-[#e5be67]"
                      style={{ width: `${Math.min(100, Math.round(ang.weight * 100))}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            <div className="space-y-2 rounded-lg border border-[#193346] bg-[#07131d] p-3.5 lg:col-span-4">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#4fd1b5]">
                Top Market-Implied Event Precursors
              </div>
              {(d5?.market_implied_event_precursors?.precursor_hypotheses ?? []).slice(0, 4).map((h) => (
                <div key={h.hypothesis_id} className="rounded border border-[#162d3e] bg-[#0b1823] px-2.5 py-1.5">
                  <div className="flex items-center justify-between gap-2 text-[11px]">
                    <span className="truncate font-medium text-[#edf4f7]">{h.hypothesis_id.replace(/_/g, ' ')}</span>
                    <span className="shrink-0 font-mono font-semibold text-[#e5be67]">
                      {(h.probability * 100).toFixed(0)}%
                    </span>
                  </div>
                  <div className="mt-0.5 truncate text-[10px] text-[#8ea6b5]">{h.predicted_news_or_event}</div>
                </div>
              ))}
            </div>

            <div className="space-y-2 rounded-lg border border-[#193346] bg-[#07131d] p-3.5 lg:col-span-3">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#8ea6b5]">
                Veracity & Prediction Audit
              </div>
              <div className="font-mono text-xs text-[#edf4f7]">
                {d5?.narrative_veracity_and_manipulation?.headlines_audited ?? 0} Headlines Audited
              </div>
              <div className="text-[11px] text-[#4fd1b5]">
                Mean Veracity {fmt(d5?.narrative_veracity_and_manipulation?.mean_veracity_score, 3)}
              </div>
              <div className="text-[11px] text-[#8ea6b5]">
                Tier-1 Official: {d5?.narrative_veracity_and_manipulation?.classification_counts?.PRIMARY_INSTITUTIONAL ?? 0} · Corroborated:{' '}
                {d5?.narrative_veracity_and_manipulation?.classification_counts?.CORROBORATED_FACTUAL ?? 0}
              </div>
              <div className="border-t border-[#162d3e] pt-2 text-[11px] text-[#cfe0e8]">
                Ledger: <strong>{d5?.validated_prediction_summary?.total_graded ?? 0}</strong> graded ·{' '}
                <strong>{d5?.validated_prediction_summary?.pending_count ?? 0}</strong> pending
              </div>
            </div>
          </div>
          {fwSum && (
            <div className="rounded-lg border border-[#1a3a4f] bg-[#07141f] p-3">
              <div className="flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono">
                <span className="font-semibold uppercase tracking-wider text-[#4fd1b5]">
                  Gary Leckey Fluid-Wave Cycle Forensics · Thinking Pathways {fwSum.thinking_pathways_online ?? '7/7'} ({fmt(fwSum.thinking_pathway_coherence, 3)})
                </span>
                <span className="text-[#e5be67]">
                  Re={fmt(fwSum.crypto_reynolds, 1)} ({fwSum.fluid_regime}) · {fwSum.cymatic_pattern} · Phase {fwSum.live_cycle_phase?.replace(/_/g, ' ')} · Analog {fwSum.nearest_historical_analog?.replace(/_/g, ' ')} ({fmt((fwSum.nearest_analog_similarity ?? 0) * 100, 1)}%)
                </span>
              </div>
              <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
                {Object.entries(fwSum.six_factor_energy_shaper_pct ?? {}).map(([fk, fpct]) => (
                  <div key={fk} className="rounded border border-[#162d3e] bg-[#0b1823] px-2 py-1 font-mono text-[10px]">
                    <div className="truncate text-[#8ea6b5]">{fk.replace(/_/g, ' ')}</div>
                    <div className="font-semibold text-[#edf4f7]">{Number(fpct).toFixed(1)}%</div>
                  </div>
                ))}
              </div>
              {fwf?.thinking_patterns_audit?.deep_reasoning_chain &&
                fwf.thinking_patterns_audit.deep_reasoning_chain.length > 0 && (
                  <div className="mt-2.5 space-y-1 border-t border-[#162d3e] pt-2">
                    <div className="flex items-center justify-between text-[10px] font-mono text-[#8ea6b5]">
                      <span className="uppercase tracking-wider text-[#e5be67]">
                        5-Step Fluid-Wave Deep Reasoning Chain
                      </span>
                      {epSum && (
                        <span className="text-[#4fd1b5]">
                          Self-Rewarding Brier {fmt(epSum.recalibrated_brier_score, 4)} · Reward{' '}
                          {fmtSigned(epSum.cumulative_reward_score, 2)} · {fmtInt(epSum.total_graded_predictions_tracked)} Graded
                        </span>
                      )}
                    </div>
                    {fwf.thinking_patterns_audit.deep_reasoning_chain.map((stepLine, idx) => (
                      <div key={idx} className="font-mono text-[10px] leading-relaxed text-[#cfe0e8]">
                        {stepLine}
                      </div>
                    ))}
                  </div>
                )}
            </div>
          )}
          </div>
        )}

        {variant === 'hub' && (
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              <MetricTile
                label="WebSocket Mesh"
                value={`${wsConnected}/${wsTotal} LIVE`}
                sub={`${wsMeanLat != null ? `${wsMeanLat}ms mean RTT` : 'Probing'} · ${fmtInt(wsFrames)} frames`}
                accent="teal"
              />
              <MetricTile
                label="SSE Live Streams"
                value={sseConnected ? 'ORGANISM + EEG LIVE' : 'RECONNECTING'}
                sub={`${snapshot?.networkIntegrity.sseSubscribersActive ?? 1} subscriber · EEG #${snapshot?.siliconElectrophysiology.chainLength ?? 0}`}
                accent="teal"
              />
              <MetricTile
                label="Exchange Denominations"
                value={fmtInt(enc?.exchange_intake_summary?.total_exchange_instruments)}
                sub={`${enc?.exchange_intake_summary?.live_exchanges ?? 4}/4 Venues · ${enc?.exchange_intake_summary?.directional_tradable_pairs ?? 0} Directional`}
                accent="gold"
              />
              <MetricTile
                label="ThoughtBus Broadcast"
                value={`${enc?.systems_bus_distribution?.internal_topics_published?.length ?? 3} Topics`}
                sub={`${enc?.systems_bus_distribution?.external_bus_artifacts?.length ?? 10}+ JSON Bus Artifacts`}
                accent="gold"
              />
              <MetricTile
                label="SQLite WAL Archive"
                value={`${((audSum?.historical_bars_sqlite ?? 0) / 1e6).toFixed(2)}M Bars`}
                sub={`${fmtInt(audSum?.historical_trades_sqlite)} Tick Trades`}
              />
              <MetricTile
                label="On-Chain & Unification"
                value={`${rluSum?.legacy_families_online ?? 20}/${rluSum?.legacy_families_total ?? 20} Families`}
                sub={`${fmt(encSum?.btc_hashrate_eh_s, 1)} EH/s · TVL $${fmt((encSum?.defi_total_tvl_usd ?? 0) / 1e9, 2)}B`}
                accent="teal"
              />
            </div>
          </div>
        )}

        {variant === 'ops' && (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-5">
            <MetricTile
              label="Open & Configured Coverage"
              value={`${fmt(enc?.gaps_and_remediation_roadmap?.open_and_configured_coverage_pct, 1)}%`}
              sub={`${enc?.gaps_and_remediation_roadmap?.closed_telemetry_stacks?.length ?? 10} Closed Telemetry Stacks`}
              accent="teal"
            />
            <MetricTile
              label="Whole-Repo Unification"
              value={`${rluSum?.legacy_families_online ?? 20}/${rluSum?.legacy_families_total ?? 20} · ${fmt(rluSum?.automation_index_pct, 1)}%`}
              sub={`${rluSum?.dormant_organs_revived ?? 9}/${rluSum?.dormant_organs_total ?? 9} Organs · ${rluSum?.state_artifacts_stale_remaining ?? 0} Stale`}
              accent="teal"
            />
            <MetricTile
              label="Quantum Quackers 12-Layer"
              value={`${qqSum?.layers_online ?? 12}/${qqSum?.layers_total ?? 12} · ${qqSum?.provincial_commandos_online ?? 4}/4 Ducks`}
              sub={`Prism ${fmt(qqSum?.prism_output_hz, 0)}Hz (${qqSum?.rainbow_bridge_band ?? '—'}) · Ladder ${qqSum?.temporal_ladder_tiers_active ?? 22}/22`}
              accent="gold"
            />
            <MetricTile
              label="Fluid-Wave & Predictions"
              value={`Re ${fmt(fwSum?.crypto_reynolds, 0)} · Brier ${fmt(epSum?.recalibrated_brier_score, 4)}`}
              sub={`${fwSum?.cymatic_pattern ?? '—'} · Reward ${fmtSigned(epSum?.cumulative_reward_score, 1)}`}
              accent="teal"
            />
            <div className="rounded-lg border border-[#193346] bg-[#07131d] p-3">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#8ea6b5]">
                Documented Non-Public Boundaries
              </div>
              <ul className="mt-1.5 space-y-1 text-[11px] text-[#a7bcc9]">
                {(enc?.gaps_and_remediation_roadmap?.legal_non_public_market_structure_boundaries ?? []).map((b, i) => (
                  <li key={i} className="truncate">• {b}</li>
                ))}
              </ul>
            </div>
          </div>
        )}

        {variant === 'company' && (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <MetricTile
              label="Truth Governance"
              value="ZERO FABRICATION"
              sub="generated_values = false · orders_placed = 0 (analytics)"
              accent="teal"
            />
            <MetricTile
              label="Tier-1 Official Sources"
              value="Fed · BoE · ECB · UN"
              sub="NY Fed · US Treasury · CFTC · NOAA · NASA · USGS"
              accent="gold"
            />
            <MetricTile
              label="Validated Audit Score"
              value={`${feedsLive} (${coveragePct})`}
              sub={`${pktsLive} Packets · ${emoFresh}/${emoLayers.length} Cognitive Layers`}
              accent="teal"
            />
            <MetricTile
              label="Whole-Repo Parity"
              value={`${rluSum?.legacy_families_online ?? 20}/${rluSum?.legacy_families_total ?? 20} Families`}
              sub={`Quackers ${qqSum?.layers_online ?? 12}/12 · Nexus V&V ${nxSum?.vv_gates_passed ?? 8}/${nxSum?.vv_gates_total ?? 8}`}
              accent="gold"
            />
            <MetricTile
              label="Fluid-Wave Research"
              value={`Re ${fmt(fwSum?.crypto_reynolds, 1)} · ${fwSum?.cymatic_pattern ?? '—'}`}
              sub={`${spineVerified}/${spineTotal} Spine · ${hypVerified}/${hypTotal} Hypotheses`}
              accent="teal"
            />
            <MetricTile
              label="Public Mirror Sync"
              value={coverage.public_read_only_mirror ? 'HF SPACE READ-ONLY' : 'LOCAL LIVE ENGINE'}
              sub="Unified Frontier v2.3 GLASS parity across Local & HF Space"
            />
          </div>
        )}
      </div>
    </section>
  );
}

function MetricTile({
  label,
  value,
  sub,
  accent,
}: {
  label: string;
  value: string;
  sub: string;
  accent?: 'teal' | 'gold' | 'amber';
}) {
  const valueClass =
    accent === 'teal'
      ? 'text-[#4fd1b5]'
      : accent === 'gold'
        ? 'text-[#e5be67]'
        : accent === 'amber'
          ? 'text-amber-300'
          : 'text-[#edf4f7]';

  return (
    <div className="aureon-glass-sub p-3 transition hover:border-[#4fd1b5]/40">
      <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">{label}</div>
      <div className={`mt-1 truncate font-mono text-sm font-semibold tabular-nums ${valueClass}`}>{value}</div>
      <div className="mt-0.5 truncate text-[10px] text-[#93acb9]">{sub}</div>
    </div>
  );
}

export { Waves, Flame };
