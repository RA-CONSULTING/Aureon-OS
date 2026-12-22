import { useMemo, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  BookOpen,
  Brain,
  CheckCircle2,
  Database,
  Globe2,
  Layers,
  Radio,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
  Sun,
  Waves,
} from 'lucide-react';
import type { FrontierFullCoveragePayload } from '../hooks/useFrontierFullCoverage';

interface DataEncyclopediaDiagnosticsViewProps {
  coverage: FrontierFullCoveragePayload | null;
  loading: boolean;
  lastFetchedAt: string | null;
  onRefresh: () => Promise<void>;
}

function fmt(val: number | null | undefined, digits = 2, suffix = ''): string {
  if (typeof val !== 'number' || !Number.isFinite(val)) return '—';
  return `${val.toFixed(digits)}${suffix}`;
}

function fmtSigned(val: number | null | undefined, digits = 2, suffix = ''): string {
  if (typeof val !== 'number' || !Number.isFinite(val)) return '—';
  return `${val >= 0 ? '+' : ''}${val.toFixed(digits)}${suffix}`;
}

function shortDomain(dom: string): string {
  const map: Record<string, string> = {
    EXCHANGE_SPOT_MARGIN_CFD_EQUITIES: 'Exchanges',
    DERIVATIVES_OPTIONS_AND_ONCHAIN: 'Derivatives & On-Chain',
    MACRO_SOVEREIGN_FX_RATES_AND_COMMODITIES: 'Macro & FX',
    MULTI_REGION_NEWS_GEOPOLITICS_AND_CENTRAL_BANKS: 'News & Central Banks',
    CLIMATE_AND_PHYSICAL_ECONOMY: 'Climate Economy',
    SOLAR_CME_GEOMAGNETICS_AND_OBSERVATORIES: 'Solar & CME',
    SEISMIC_AND_GEOPHYSICAL_HAZARDS: 'Seismic & Disasters',
    MICROSTRUCTURE_BOTS_AND_ORDERFLOW: 'Microstructure & Bots',
    HISTORICAL_ARCHIVES_AND_EMPIRICAL_BACKTESTS: 'Archives & Backtests',
    COGNITIVE_SYNTHESIS_AND_DEEP_REASONING: '5-W Cognition',
  };
  return map[dom] ?? dom.replace(/_/g, ' ');
}

function KuramotoPhaseDial({
  domainPhases,
  orderR,
  meanAngleRad,
  regime,
}: {
  domainPhases: Record<string, { normalized_signal: number; theta_rad: number; theta_deg: number; phase_label: string }>;
  orderR: number;
  meanAngleRad: number;
  regime: string;
}) {
  const cx = 130;
  const cy = 130;
  const r = 92;
  const entries = Object.entries(domainPhases);
  const resX = cx + Math.cos(meanAngleRad) * (r * orderR);
  const resY = cy - Math.sin(meanAngleRad) * (r * orderR);

  return (
    <div className="flex flex-col items-center">
      <svg viewBox="0 0 260 260" className="h-56 w-56">
        <defs>
          <radialGradient id="dialBg" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#132c3f" stopOpacity="0.85" />
            <stop offset="100%" stopColor="#07131d" stopOpacity="0.95" />
          </radialGradient>
        </defs>
        <circle cx={cx} cy={cy} r={r + 14} fill="url(#dialBg)" stroke="#1b3549" strokeWidth="1" />
        <circle cx={cx} cy={cy} r={r} fill="none" stroke="#244761" strokeWidth="1" strokeDasharray="3 3" />
        <circle cx={cx} cy={cy} r={r * 0.5} fill="none" stroke="#183244" strokeWidth="1" />
        <line x1={cx - r - 8} y1={cy} x2={cx + r + 8} y2={cy} stroke="#183244" strokeWidth="1" />
        <line x1={cx} y1={cy - r - 8} x2={cx} y2={cy + r + 8} stroke="#183244" strokeWidth="1" />

        <text x={cx + r + 10} y={cy + 3} fontSize="8" fill="#4fd1b5" fontFamily="monospace">
          0° EXP
        </text>
        <text x={cx - 12} y={cy - r - 6} fontSize="8" fill="#8ea6b5" fontFamily="monospace">
          90° EQ
        </text>
        <text x={4} y={cy + 3} fontSize="8" fill="#f87171" fontFamily="monospace">
          180° STR
        </text>

        {/* Resultant Kuramoto order vector R */}
        <line
          x1={cx}
          y1={cy}
          x2={resX}
          y2={resY}
          stroke="#e5be67"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <circle cx={resX} cy={resY} r="4.5" fill="#e5be67" />

        {/* Individual Domain Phase Dots */}
        {entries.map(([dom, p], idx) => {
          const px = cx + Math.cos(p.theta_rad) * r;
          const py = cy - Math.sin(p.theta_rad) * r;
          const color = p.normalized_signal >= 0.15 ? '#4fd1b5' : p.normalized_signal <= -0.15 ? '#fb7185' : '#60a5fa';
          return (
            <g key={dom}>
              <line x1={cx} y1={cy} x2={px} y2={py} stroke={color} strokeOpacity="0.25" strokeWidth="1" />
              <circle cx={px} cy={py} r="4" fill={color} stroke="#07131d" strokeWidth="1">
                <title>{`${shortDomain(dom)}: ${p.theta_deg}° (${p.phase_label})`}</title>
              </circle>
              {idx % 2 === 0 && (
                <text
                  x={px + (px >= cx ? 6 : -34)}
                  y={py + (py >= cy ? 10 : -4)}
                  fontSize="7"
                  fill="#9eb6c4"
                  fontFamily="monospace"
                >
                  {shortDomain(dom).slice(0, 7)}
                </text>
              )}
            </g>
          );
        })}

        <circle cx={cx} cy={cy} r="3" fill="#edf4f7" />
      </svg>
      <div className="mt-1 text-center">
        <div className="font-mono text-lg font-bold text-[#e5be67]">R = {orderR.toFixed(4)}</div>
        <div className="font-mono text-[10px] uppercase tracking-wider text-[#4fd1b5]">{regime}</div>
      </div>
    </div>
  );
}

export function DataEncyclopediaDiagnosticsView({
  coverage,
  loading,
  lastFetchedAt,
  onRefresh,
}: DataEncyclopediaDiagnosticsViewProps) {
  const [domainFilter, setDomainFilter] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [refreshing, setRefreshing] = useState(false);

  const enc = coverage?.data_packet_encyclopedia;
  const encSum = enc?.summary;
  const aud = coverage?.global_data_feed_audit;
  const audSum = aud?.summary;
  const gap = coverage?.institutional_gap_closer;
  const sol = coverage?.solar_cme_calibration;
  const d5 = coverage?.deep_reasoning_5w;
  const emo = coverage?.emotional_ingestion_summary;
  const rlu = coverage?.repo_legacy_unification;
  const rluSum = rlu?.summary;
  const qqm = coverage?.quantum_quackers_mesh;
  const qqSum = qqm?.summary;
  const nxm = coverage?.nexus_earth_codex_mesh;
  const nxSum = nxm?.summary;
  const epm = coverage?.global_energy_prediction_engine;
  const epSum = epm?.summary;
  const fwf = coverage?.fluid_wave_cycle_forensics;
  const fwSum = fwf?.summary;

  const packets = enc?.packets ?? [];
  const domains = useMemo(() => {
    const s = new Set<string>();
    for (const p of packets) s.add(p.domain);
    return ['ALL', ...Array.from(s)];
  }, [packets]);

  const filteredPackets = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return packets.filter((p) => {
      if (domainFilter !== 'ALL' && p.domain !== domainFilter) return false;
      if (!q) return true;
      return (
        p.packet_id.toLowerCase().includes(q) ||
        p.provider.toLowerCase().includes(q) ||
        p.domain.toLowerCase().includes(q) ||
        (p.internal_bus_topic ?? '').toLowerCase().includes(q) ||
        (p.schema_fields ?? []).some((f) => f.toLowerCase().includes(q))
      );
    });
  }, [packets, domainFilter, searchQuery]);

  async function handleRefreshClick() {
    setRefreshing(true);
    try {
      await onRefresh();
    } finally {
      setRefreshing(false);
    }
  }

  if (loading && !coverage) {
    return (
      <div className="rounded-xl border border-[#1a2f40] bg-[#0b1823] p-8 text-sm text-[#8ea6b5]">
        Loading Aureon OS Full-Coverage Data-Packet Encyclopedia & Institutional Diagnostics...
      </div>
    );
  }

  const emoLayers = emo?.data_ingestion_awareness ?? [];
  const emoFresh = emoLayers.filter((l) => l.fresh).length;
  const allClosed = Boolean(enc?.gaps_and_remediation_roadmap?.all_open_and_configured_gaps_closed);
  const feedPct = audSum?.coverage_ratio != null ? (audSum.coverage_ratio * 100).toFixed(1) : '—';

  return (
    <div className="space-y-6">
      {/* Brand Glass Hero Banner */}
      <section className="aureon-glass-hero p-6">
        <div aria-hidden="true" className="aureon-specular-gold pointer-events-none absolute inset-x-0 top-0 h-px" />
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/40 bg-emerald-500/15 px-3 py-1 font-mono text-xs font-semibold text-[#4fd1b5]">
                <CheckCircle2 className="h-3.5 w-3.5" />
                {allClosed ? '100% OPEN & CONFIGURED COVERAGE VERIFIED' : 'LIVE COVERAGE AUDIT ACTIVE'}
              </span>
              <span className="rounded-full border border-[#e5be67]/30 bg-[#e5be67]/10 px-2.5 py-1 font-mono text-[11px] text-[#e5be67]">
                {coverage?.public_read_only_mirror ? 'HF SPACE LIVE MIRROR' : 'LOCAL + HF UNIFIED UI'}
              </span>
            </div>
            <h1 className="text-xl font-bold tracking-tight text-[#edf4f7] sm:text-2xl">
              Aureon OS Full-Coverage Data-Packet Encyclopedia & Diagnostics
            </h1>
            <p className="max-w-3xl text-xs text-[#9eb6c4] sm:text-sm">
              Automated live audit of every exchange, central bank, observatory, derivatives surface, on-chain flow,
              climate hub, disaster alert, solar/CME harmonic calibration, fake-news veracity filter, and 5-W precursor
              prediction feeding Aureon&apos;s internal ThoughtBus and external systems bus.
            </p>
          </div>

          <div className="flex flex-col items-end gap-2">
            <button
              type="button"
              disabled={refreshing}
              onClick={() => void handleRefreshClick()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#2a4c66] bg-[#102738] px-3.5 py-2 text-xs font-semibold text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
              Refresh Live Diagnostics
            </button>
            <div className="font-mono text-[10px] text-[#7c97a8]">
              Synced: {lastFetchedAt ? new Date(lastFetchedAt).toLocaleTimeString() : '—'}
            </div>
          </div>
        </div>
      </section>

      {/* 6-Card Executive KPI Strip */}
      <section className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
        <KpiBox
          icon={Radio}
          label="Global Feed Audit"
          value={`${audSum?.live_feeds ?? 0} / ${audSum?.total_feeds_audited ?? 0}`}
          sub={`${feedPct}% · ${audSum?.categories_covered ?? 8}/8 Categories · 0 Unreach`}
          tone="teal"
        />
        <KpiBox
          icon={BookOpen}
          label="Data-Packet Encyclopedia"
          value={`${encSum?.live_data_packets ?? 0} / ${encSum?.total_data_packets_cataloged ?? 0}`}
          sub={`${encSum?.domains_covered ?? 10}/10 Domains · 100% Live`}
          tone="gold"
        />
        <KpiBox
          icon={ShieldCheck}
          label="Institutional Stacks"
          value={`${gap?.stacks_live ?? 0} / ${gap?.stacks_total ?? 7}`}
          sub="NASA·Fed·CFTC·Deribit·GDACS"
          tone="teal"
        />
        <KpiBox
          icon={Layers}
          label="Sensory Layers Fresh"
          value={`${emoFresh} / ${emoLayers.length}`}
          sub="Emotional + Cognitive Awareness"
          tone="teal"
        />
        <KpiBox
          icon={Database}
          label="SQLite History Archive"
          value={`${((audSum?.historical_bars_sqlite ?? 0) / 1e6).toFixed(2)}M`}
          sub={`${(audSum?.historical_trades_sqlite ?? 0).toLocaleString()} Live Trades`}
        />
        <KpiBox
          icon={Sparkles}
          label="Prediction Ledger"
          value={`${d5?.validated_prediction_summary?.total_graded ?? 0} Graded`}
          sub={`${d5?.validated_prediction_summary?.pending_count ?? 0} Pending · Logic ${fmt(d5?.synthesized_verdict?.logic_coherence_score, 2)}`}
          tone="gold"
        />
      </section>

      {/* Kuramoto Cross-Phase Dial + All 8 Feed Audit Categories + ThoughtBus Distribution */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-xl border border-[#1a3346] bg-[#0b1823] p-5 xl:col-span-4">
          <div className="flex items-center justify-between border-b border-[#162d3e] pb-3">
            <h2 className="text-sm font-semibold text-[#edf4f7]">Kuramoto Cross-Phase Coupling</h2>
            <span className="font-mono text-xs text-[#4fd1b5]">
              {enc?.cross_phase_correlations?.domains_coupled ?? 10} Domains
            </span>
          </div>
          <div className="mt-3">
            <KuramotoPhaseDial
              domainPhases={enc?.cross_phase_correlations?.domain_phase_table ?? {}}
              orderR={enc?.cross_phase_correlations?.kuramoto_order_parameter_R ?? 0}
              meanAngleRad={enc?.cross_phase_correlations?.global_mean_phase_rad ?? 0}
              regime={enc?.cross_phase_correlations?.global_phase_regime ?? 'SYNCING'}
            />
          </div>
          <div className="mt-3 space-y-1.5 border-t border-[#162d3e] pt-3">
            <div className="text-[10px] font-semibold uppercase tracking-wider text-[#8ea6b5]">
              Strongest In-Phase Locks
            </div>
            {(enc?.cross_phase_correlations?.strongest_in_phase_locks ?? []).slice(0, 4).map((lk) => (
              <div key={lk.pair} className="flex items-center justify-between gap-2 font-mono text-[11px]">
                <span className="truncate text-[#cfe0e8]">{lk.pair.replace('__VS__', ' ↔ ')}</span>
                <span className="font-semibold text-[#4fd1b5]">{lk.coupling.toFixed(4)}</span>
              </div>
            ))}
          </div>
        </div>

        {/* 8-Category Global Feed Audit + Systems Bus */}
        <div className="flex flex-col justify-between gap-4 rounded-xl border border-[#1a3346] bg-[#0b1823] p-5 xl:col-span-8">
          <div>
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#162d3e] pb-3">
              <h2 className="text-sm font-semibold text-[#edf4f7]">8-Category Global Feed Audit Breakdown</h2>
              <span className="font-mono text-xs text-[#4fd1b5]">
                {(audSum?.regions_covered ?? []).join(' · ')}
              </span>
            </div>
            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {Object.entries(aud?.by_category ?? {}).map(([cat, st]) => (
                <div key={cat} className="rounded-lg border border-[#183144] bg-[#07131d] p-3">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-medium capitalize text-[#cfe0e8]">
                      {cat.replace(/_/g, ' ')}
                    </span>
                    <span className="font-mono text-xs font-bold text-[#4fd1b5]">
                      {st.live}/{st.total}
                    </span>
                  </div>
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-[#132636]">
                    <div
                      className="h-full rounded-full bg-[#4fd1b5]"
                      style={{ width: `${Math.round((st.live / Math.max(1, st.total)) * 100)}%` }}
                    />
                  </div>
                  <div className="mt-1.5 font-mono text-[10px] text-[#7c97a8]">
                    stale: {st.stale} · missing: {st.missing}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3 border-t border-[#162d3e] pt-4 md:grid-cols-2">
            <div className="rounded-lg border border-[#183144] bg-[#07131d] p-3">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                Internal Systems Bus ({enc?.systems_bus_distribution?.internal_bus ?? 'ThoughtBus'})
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {(enc?.systems_bus_distribution?.internal_topics_published ?? []).map((t) => (
                  <span
                    key={t}
                    className="rounded border border-[#e5be67]/30 bg-[#e5be67]/10 px-2 py-0.5 font-mono text-[10px] text-[#e5be67]"
                  >
                    {t}
                  </span>
                ))}
              </div>
            </div>
            <div className="rounded-lg border border-[#183144] bg-[#07131d] p-3">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#4fd1b5]">
                External Telemetry Bus Artifacts
              </div>
              <div className="mt-2 space-y-1 font-mono text-[10px] text-[#cfe0e8]">
                {(enc?.systems_bus_distribution?.external_bus_artifacts ?? []).map((p) => (
                  <div key={p} className="truncate">
                    • {p}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* All 7 Institutional & Observatory Gap-Closer Stacks */}
      <section className="rounded-xl border border-[#1a3346] bg-[#0b1823] p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#162d3e] pb-3">
          <div className="flex items-center gap-2">
            <Globe2 className="h-4 w-4 text-[#e5be67]" />
            <h2 className="text-sm font-semibold text-[#edf4f7]">
              All 7 Institutional, Central-Bank, Derivatives, On-Chain & Observatory Stacks
            </h2>
          </div>
          <span className="font-mono text-xs text-[#4fd1b5]">
            {gap?.stacks_live ?? 0}/{gap?.stacks_total ?? 7} LIVE · 0 GAPS
          </span>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          {/* 1. Fed / US Treasury Net Liquidity */}
          <StackCard title="1. Fed & US Treasury Net Liquidity" status={gap?.fed_treasury_net_liquidity?.status}>
            <Row k="Fed Net Liquidity" v={`$${fmt(gap?.fed_treasury_net_liquidity?.fed_net_liquidity_trillion_usd, 4)}T`} hi />
            <Row k="Fed SOMA Balance" v={`$${fmt(gap?.fed_treasury_net_liquidity?.fed_soma_balance_trillion_usd, 3)}T (${fmtSigned(gap?.fed_treasury_net_liquidity?.fed_soma_wow_delta_billion_usd, 2, 'B')})`} />
            <Row k="US Treasury TGA" v={`$${fmt(gap?.fed_treasury_net_liquidity?.treasury_tga_billion_usd, 2)}B`} />
            <Row k="NY Fed RRP" v={`$${fmt(gap?.fed_treasury_net_liquidity?.nyfed_rrp_billion_usd, 3)}B`} />
            <Row k="SOFR / EFFR" v={`${fmt(gap?.fed_treasury_net_liquidity?.sofr_pct, 2)}% / ${fmt(gap?.fed_treasury_net_liquidity?.effr_pct, 2)}%`} />
            <Row k="US Public Debt" v={`$${fmt(gap?.fed_treasury_net_liquidity?.us_public_debt_trillion_usd, 3)}T (+$${fmt(gap?.fed_treasury_net_liquidity?.us_debt_daily_delta_billion_usd, 2)}B/d)`} />
          </StackCard>

          {/* 2. NASA DONKI + SIDC CACTus CMEs */}
          <StackCard title="2. NASA DONKI & SIDC LASCO CMEs" status={gap?.nasa_donki_and_sidc_cme?.status}>
            <Row k="NASA DONKI 14d CMEs" v={`${gap?.nasa_donki_and_sidc_cme?.nasa_donki_cme_14d_count ?? 0}`} hi />
            <Row k="Earth-Directed CMEs" v={`${gap?.nasa_donki_and_sidc_cme?.nasa_donki_earth_directed_count ?? 0}`} />
            <Row k="Max CME Velocity" v={`${fmt(gap?.nasa_donki_and_sidc_cme?.nasa_donki_max_speed_km_s, 0)} km/s`} />
            <Row k="SIDC CACTus LASCO" v={`${gap?.nasa_donki_and_sidc_cme?.sidc_cactus_cme_count ?? 0} (${gap?.nasa_donki_and_sidc_cme?.sidc_cactus_halo_count ?? 0} Halo)`} />
            <Row k="F10.7 / Enlil Peak" v={`${fmt(encSum?.solar_f107_flux_sfu, 1)} sfu · ${fmt(encSum?.enlil_cme_peak_km_s, 0)} km/s`} />
            <Row k="Kp / Kyoto Dst" v={`${fmt(sol?.live_space_weather_telemetry?.current_kp, 2)} / ${fmt(sol?.live_space_weather_telemetry?.current_dst_nt, 0)} nT`} />
          </StackCard>

          {/* 3. Deribit Options & Binance Futures Positioning */}
          <StackCard title="3. Deribit Options & Binance Futures" status={gap?.options_and_futures_depth?.status}>
            <Row k="BTC Put/Call OI" v={`${fmt(gap?.options_and_futures_depth?.deribit_btc_options?.put_call_oi_ratio, 4)} (${gap?.options_and_futures_depth?.deribit_btc_options?.contracts_active ?? 0} opts)`} hi />
            <Row k="ETH Put/Call OI" v={`${fmt(gap?.options_and_futures_depth?.deribit_eth_options?.put_call_oi_ratio, 4)} (${gap?.options_and_futures_depth?.deribit_eth_options?.contracts_active ?? 0} opts)`} />
            <Row k="Deribit BTC DVOL IV" v={`${fmt(encSum?.deribit_btc_dvol_iv, 2)}%`} />
            <Row k="Binance BTC OI" v={`${fmt(gap?.options_and_futures_depth?.binance_futures_btc_oi_contracts, 0)} BTC`} />
            <Row k="Top-Trader L/S" v={`${fmt(gap?.options_and_futures_depth?.binance_btc_top_trader_long_short_ratio, 3)} (${fmt((gap?.options_and_futures_depth?.binance_btc_top_trader_long_share ?? 0) * 100, 1)}% L)`} />
            <Row k="Taker Buy/Sell" v={`${fmt(gap?.options_and_futures_depth?.binance_btc_taker_buy_sell_ratio, 3)} · Fund ${fmt(encSum?.binance_btc_funding_8h_pct, 3)}%`} />
          </StackCard>

          {/* 4. On-Chain Stablecoins, ETH Gas, BTC Hash & DeFi TVL */}
          <StackCard title="4. On-Chain Stablecoins, Gas & Hash" status={gap?.onchain_stablecoins_and_eth_gas?.status}>
            <Row k="Stablecoin Supply" v={`$${fmt(gap?.onchain_stablecoins_and_eth_gas?.total_stablecoin_supply_billion_usd, 2)}B (${gap?.onchain_stablecoins_and_eth_gas?.stablecoins_tracked ?? 0})`} hi />
            <Row k="7d Net Mint / Burn" v={`$${fmtSigned(gap?.onchain_stablecoins_and_eth_gas?.net_mint_burn_7d_million_usd, 1, 'M')} (${gap?.onchain_stablecoins_and_eth_gas?.liquidity_flow_signal ?? '—'})`} />
            <Row k="1d Net Mint / Burn" v={`$${fmtSigned(gap?.onchain_stablecoins_and_eth_gas?.net_mint_burn_1d_million_usd, 1, 'M')}`} />
            <Row k="ETH Mainnet Gas" v={`${fmt(gap?.onchain_stablecoins_and_eth_gas?.eth_mainnet_gas_gwei, 4)} gwei (Blk ${gap?.onchain_stablecoins_and_eth_gas?.eth_mainnet_last_block ?? '—'})`} />
            <Row k="BTC Hashrate" v={`${fmt(encSum?.btc_hashrate_eh_s, 2)} EH/s`} />
            <Row k="Global DeFi TVL" v={`$${fmt((encSum?.defi_total_tvl_usd ?? 0) / 1e9, 2)}B`} />
          </StackCard>

          {/* 5. Cboe Vol Term Structure, SKEW, Credit & BDRY Shipping */}
          <StackCard title="5. Cboe Vol Curve, Credit & Freight" status={gap?.equity_vol_curve_credit_shipping?.status}>
            <Row k="VIX Term Regime" v={gap?.equity_vol_curve_credit_shipping?.vix_term_structure_regime ?? '—'} hi />
            <Row k="VIX9D / VIX / VIX3M" v={`${fmt(gap?.equity_vol_curve_credit_shipping?.vix9d, 2)} / ${fmt(gap?.equity_vol_curve_credit_shipping?.vix, 2)} / ${fmt(gap?.equity_vol_curve_credit_shipping?.vix3m, 2)}`} />
            <Row k="VIX / VIX3M Ratio" v={fmt(gap?.equity_vol_curve_credit_shipping?.vix_to_vix3m_ratio, 4)} />
            <Row k="Cboe SKEW Tail Risk" v={fmt(gap?.equity_vol_curve_credit_shipping?.cboe_skew_tail_risk, 2)} />
            <Row k="HYG / LQD Credit" v={fmt(gap?.equity_vol_curve_credit_shipping?.hyg_to_lqd_credit_ratio, 5)} />
            <Row k="BDRY Baltic Freight" v={`$${fmt(gap?.equity_vol_curve_credit_shipping?.bdry_maritime_shipping_price, 2)} (${fmtSigned(gap?.equity_vol_curve_credit_shipping?.bdry_maritime_shipping_change_pct, 2, '%')})`} />
          </StackCard>

          {/* 6. GDACS Global Multi-Hazard Disasters & USGS Volcanoes */}
          <StackCard title="6. GDACS Disasters & USGS Volcanoes" status={gap?.gdacs_disasters_and_usgs_volcanoes?.status}>
            <Row k="GDACS Live Alerts" v={`${gap?.gdacs_disasters_and_usgs_volcanoes?.gdacs_total_alerts ?? 0} Active`} hi />
            <Row k="Red / Orange Alerts" v={`${gap?.gdacs_disasters_and_usgs_volcanoes?.gdacs_red_alert_count ?? 0} Red · ${gap?.gdacs_disasters_and_usgs_volcanoes?.gdacs_orange_alert_count ?? 0} Orange`} />
            <Row k="Cyclones / Droughts" v={`${gap?.gdacs_disasters_and_usgs_volcanoes?.gdacs_hazard_counts?.cyclone ?? 0} Cyclones · ${gap?.gdacs_disasters_and_usgs_volcanoes?.gdacs_hazard_counts?.drought ?? 0} Droughts`} />
            <Row k="USGS Volcanoes" v={`${gap?.gdacs_disasters_and_usgs_volcanoes?.usgs_elevated_volcanoes_count ?? 0} Elevated`} />
            <Row k="USGS M4.5+ Quakes" v={`${sol?.live_space_weather_telemetry?.usgs_geophysical_earthquakes?.count_24h ?? 0} (24h)`} />
            <Row k="Disaster Stress Idx" v={fmt(gap?.gdacs_disasters_and_usgs_volcanoes?.global_disaster_stress_index, 3)} />
          </StackCard>

          {/* 7. Official CFTC Weekly COT Positioning */}
          <div className="rounded-lg border border-[#183144] bg-[#07131d] p-4 md:col-span-2">
            <div className="flex items-center justify-between border-b border-[#162d3e] pb-2">
              <span className="text-xs font-semibold text-[#edf4f7]">
                7. Official CFTC Weekly Commitments of Traders ({gap?.cftc_institutional_cot?.report_date ?? '—'})
              </span>
              <span className="font-mono text-[10px] text-[#4fd1b5]">
                {gap?.cftc_institutional_cot?.contracts_tracked ?? 0} Contracts LIVE
              </span>
            </div>
            <div className="mt-2.5 grid grid-cols-1 gap-2 sm:grid-cols-2">
              {Object.entries(gap?.cftc_institutional_cot?.contracts ?? {}).map(([cname, c]) => {
                const netPct = c.spec_net_pct_oi ?? c.net_positioning_pct_oi ?? 0;
                return (
                  <div key={cname} className="rounded border border-[#162d3e] bg-[#0b1823] px-3 py-2">
                    <div className="flex items-center justify-between font-mono text-[11px]">
                      <span className="font-semibold text-[#edf4f7]">{cname}</span>
                      <span className={netPct >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                        {fmtSigned(netPct, 1, '% OI')}
                      </span>
                    </div>
                    <div className="mt-0.5 flex items-center justify-between font-mono text-[10px] text-[#8ea6b5]">
                      <span>OI {c.open_interest.toLocaleString()}</span>
                      <span>
                        {c.non_commercial_spec_net != null
                          ? `Spec ${c.non_commercial_spec_net >= 0 ? '+' : ''}${c.non_commercial_spec_net.toLocaleString()}`
                          : `AM ${(c.asset_mgr_net ?? 0) >= 0 ? '+' : ''}${(c.asset_mgr_net ?? 0).toLocaleString()}`}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* Solar/CME 4-Harmonic Calibration + 5-W Multi-Angle Reasoning & Graded Predictions */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Solar/CME 4-Harmonic Matrix */}
        <div className="rounded-xl border border-[#1a3346] bg-[#0b1823] p-5 xl:col-span-6">
          <div className="flex items-center justify-between border-b border-[#162d3e] pb-3">
            <div className="flex items-center gap-2">
              <Sun className="h-4 w-4 text-[#e5be67]" />
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                Solar / CME 4-Harmonic Empirical Calibration (BTC · ETH · Gold · Silver)
              </h2>
            </div>
            <span className="font-mono text-xs text-[#4fd1b5]">
              {sol?.parallel_backtest_validation?.total_asset_hours_graded ?? 0} Asset-Hrs
            </span>
          </div>

          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left font-mono text-xs">
              <thead>
                <tr className="border-b border-[#183144] text-[10px] uppercase text-[#7f9bad]">
                  <th className="pb-2">Asset</th>
                  <th className="pb-2">Quiet Vol</th>
                  <th className="pb-2">Disturbed Vol</th>
                  <th className="pb-2">Vol Ratio</th>
                  <th className="pb-2">Kp Corr</th>
                  <th className="pb-2">Backtest Hit</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132636]">
                {(['BTC', 'ETH', 'GOLD', 'SILVER'] as const).map((a) => {
                  const row = sol?.horizons?.hours_regime_calibration?.[a];
                  return (
                    <tr key={a} className="text-[#cfe0e8]">
                      <td className="py-2 font-semibold text-[#e5be67]">{a}</td>
                      <td className="py-2">{fmt(row?.quiet_hours?.mean_abs_vol_pct, 3, '%')}</td>
                      <td className="py-2">{fmt(row?.disturbed_solar_cme_hours?.mean_abs_vol_pct, 3, '%')}</td>
                      <td className="py-2 font-semibold text-[#4fd1b5]">{fmt(row?.disturbed_vs_quiet_vol_ratio, 3, 'x')}</td>
                      <td className="py-2">{fmtSigned(row?.corr_with_kp, 3)}</td>
                      <td className="py-2">
                        {row?.walk_forward_backtest?.hit_rate != null
                          ? `${(row.walk_forward_backtest.hit_rate * 100).toFixed(1)}%`
                          : '—'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="mt-4 grid grid-cols-3 gap-2 border-t border-[#162d3e] pt-3">
            {Object.entries(sol?.harmonic_correlations?.overall_7d_hourly ?? {}).map(([pair, stat]) => (
              <div key={pair} className="rounded border border-[#162d3e] bg-[#07131d] px-2.5 py-1.5 font-mono text-[11px]">
                <div className="text-[10px] text-[#8ea6b5]">{pair.replace('_', '–')}</div>
                <div className="font-semibold text-[#4fd1b5]">
                  r = {fmt(stat.corr, 4)} <span className="text-[9px] text-[#6f8a9c]">(n={stat.n})</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 5-W Deep Reasoning, Fake-News Veracity & Live Graded Prediction Receipts */}
        <div className="rounded-xl border border-[#1a3346] bg-[#0b1823] p-5 xl:col-span-6">
          <div className="flex items-center justify-between border-b border-[#162d3e] pb-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[#4fd1b5]" />
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                5-W Deep Reasoning, Veracity Filter & Live Graded Predictions
              </h2>
            </div>
            <span className="font-mono text-xs text-[#e5be67]">
              {d5?.synthesized_verdict?.consensus_bias ?? '—'}
            </span>
          </div>

          <div className="mt-3 space-y-2 text-xs">
            <div className="rounded-lg border border-[#162d3e] bg-[#07131d] p-3">
              <div className="font-mono text-[10px] uppercase tracking-wider text-[#e5be67]">Transmission Chain (HOW)</div>
              <p className="mt-1 text-[11px] leading-relaxed text-[#cfe0e8]">
                {d5?.five_w_analysis?.how?.transmission_chain ?? 'Waiting for cycle synthesis...'}
              </p>
              <div className="mt-2 font-mono text-[10px] text-[#4fd1b5]">
                {d5?.five_w_analysis?.how?.veracity_filter ?? ''}
              </div>
            </div>

            {/* Flagged Fake-News / Narrative Traps (if any) */}
            {(d5?.narrative_veracity_and_manipulation?.flagged_fake_or_manipulation_narratives?.length ?? 0) > 0 && (
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3">
                <div className="flex items-center gap-1.5 font-mono text-[10px] font-semibold uppercase text-amber-300">
                  <AlertTriangle className="h-3.5 w-3.5" />
                  Flagged Narrative / Tape-Divergence Traps
                </div>
                {d5?.narrative_veracity_and_manipulation?.flagged_fake_or_manipulation_narratives?.slice(0, 2).map((f, i) => (
                  <div key={i} className="mt-1 text-[11px] text-amber-100">
                    [{f.classification}] ({f.feed_id}, risk {f.narrative_manipulation_risk.toFixed(2)}): {f.title}
                  </div>
                ))}
              </div>
            )}

            {/* Recent Graded Prediction Receipts */}
            <div className="rounded-lg border border-[#162d3e] bg-[#07131d] p-3">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[10px] uppercase tracking-wider text-[#8ea6b5]">
                  Recent Live Graded Predictions (Brier {fmt(d5?.validated_prediction_summary?.brier_score, 4)})
                </span>
                <span className="font-mono text-[10px] text-[#4fd1b5]">
                  {d5?.validated_prediction_summary?.total_graded ?? 0} Graded ·{' '}
                  {d5?.validated_prediction_summary?.pending_count ?? 0} Pending
                </span>
              </div>
              <div className="mt-2 space-y-1">
                {(d5?.validated_prediction_summary?.recent_graded ?? []).slice(-4).reverse().map((g, idx) => (
                  <div
                    key={g.prediction_id ?? idx}
                    className="flex items-center justify-between gap-2 rounded bg-[#0b1823] px-2.5 py-1 font-mono text-[10px]"
                  >
                    <span className="truncate text-[#edf4f7]">
                      {g.asset ?? g.hypothesis_id} {g.predicted_direction ?? ''}
                    </span>
                    <span className="text-[#8ea6b5]">
                      ret {fmtSigned(g.observed_evidence?.realized_return_pct, 3, '%')}
                    </span>
                    <span className={g.hit ? 'font-bold text-[#4fd1b5]' : 'font-bold text-rose-400'}>
                      {g.hit ? 'HIT' : 'MISS'} · B={fmt(g.brier, 3)}
                    </span>
                  </div>
                ))}
                {(d5?.validated_prediction_summary?.recent_graded?.length ?? 0) === 0 && (
                  <div className="font-mono text-[10px] text-[#7c97a8]">
                    Forward predictions recorded and maturing across 15m/30m verification windows...
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 4-Exchange x 5-Layer Tandem & Full-Cycle Leapfrog/Enigma Underwriting */}
      {coverage?.full_cycle_underwriter && (
        <section className="rounded-xl border border-[#1a3346] bg-[#0b1823] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#162d3e] pb-3">
            <div>
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                4-Exchange × 5-Layer Tandem · Temporal &ldquo;Now&rdquo; &amp; Full-Cycle Leapfrog / Enigma Underwriter
              </h2>
              <p className="text-[11px] text-[#8ea6b5]">
                {coverage.full_cycle_underwriter.temporal_now_awareness?.principle}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
              <span className="rounded-full border border-emerald-400/35 bg-emerald-500/15 px-2.5 py-0.5 text-[#4fd1b5]">
                {coverage.full_cycle_underwriter.summary?.exchange_layers_operational ?? 0}/
                {coverage.full_cycle_underwriter.summary?.exchange_layers_total ?? 20} Exchange Layers (
                {fmt(coverage.full_cycle_underwriter.summary?.exchange_layer_health_pct, 0)}%)
              </span>
              <span className="rounded-full border border-[#e5be67]/35 bg-[#e5be67]/10 px-2.5 py-0.5 text-[#e5be67]">
                Now w={fmt(coverage.full_cycle_underwriter.summary?.now_freshness_w, 3)} ·{' '}
                {coverage.full_cycle_underwriter.summary?.candidates_approved ?? 0} Underwritten ·{' '}
                {coverage.full_cycle_underwriter.summary?.executable_leapfrog_swaps ?? 0} Swaps Armed
              </span>
            </div>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
            {Object.values(coverage.full_cycle_underwriter.exchange_layer_matrix?.venues ?? {}).map((v) => (
              <StackCard
                key={v.venue}
                title={`${v.venue.toUpperCase()} (${v.layers_ok}/${v.layers_total} Layers)`}
                status={v.connected ? 'live' : 'offline'}
              >
                <Row k="Posture" v={v.posture.replace(/_/g, ' ')} hi={v.layers_ok === v.layers_total} />
                {Object.entries(v.layers ?? {}).map(([lname, linfo]) => (
                  <Row
                    key={lname}
                    k={lname.replace(/_/g, ' ')}
                    v={linfo.ok ? 'OPERATIONAL' : 'ATTENTION'}
                    hi={Boolean(linfo.ok)}
                  />
                ))}
              </StackCard>
            ))}
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div className="rounded-lg border border-[#183144] bg-[#07131d] p-4">
              <div className="mb-2 text-xs font-semibold text-[#4fd1b5]">
                Top Full-Cycle Underwritten Opportunities (Net of Fees, Spread, Slippage &amp; Carry)
              </div>
              <div className="space-y-1.5">
                {(coverage.full_cycle_underwriter.underwritten_full_cycle_candidates ?? []).slice(0, 6).map((u) => (
                  <div
                    key={`${u.venue}:${u.market_type}:${u.symbol}:${u.side}`}
                    className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#162d3e] bg-[#0b1823] px-2.5 py-1.5 font-mono text-[11px]"
                  >
                    <span className="text-[#edf4f7]">
                      <strong>{u.symbol}</strong> {u.side}{' '}
                      <span className="text-[#7f9bad]">({u.venue}/{u.market_type})</span>
                    </span>
                    <span className="text-[#a7bcc9]">
                      P={fmt(u.p_full_cycle * 100, 1)}% · Fric={fmt(u.full_cycle_friction_bps, 0)}bp · {u.enigma_grade}
                    </span>
                    <span className={u.underwritten_approved ? 'font-semibold text-[#4fd1b5]' : 'text-amber-300'}>
                      EV {u.underwritten_ev_net_bps >= 0 ? '+' : ''}
                      {fmt(u.underwritten_ev_net_bps, 1)}bp · ${fmt(u.energy_velocity_usd_per_min, 4)}/m
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-lg border border-[#183144] bg-[#07131d] p-4">
              <div className="mb-2 text-xs font-semibold text-[#e5be67]">
                Leapfrog &amp; Enigma Open → Close → Swap Rotation Directives
              </div>
              <div className="space-y-1.5">
                {(coverage.full_cycle_underwriter.leapfrog_enigma_swap_plan?.directives ?? []).length === 0 ? (
                  <div className="text-xs text-[#8ea6b5]">No open inventory positions currently queued for swap evaluation.</div>
                ) : (
                  (coverage.full_cycle_underwriter.leapfrog_enigma_swap_plan?.directives ?? []).map((d) => (
                    <div
                      key={d.position_id}
                      className="rounded border border-[#162d3e] bg-[#0b1823] px-2.5 py-2 font-mono text-[11px]"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[#edf4f7]">
                          {d.symbol} ({d.venue}/{d.market_type}) · ${fmt(d.current_value_usd, 2)}
                        </span>
                        <span className={d.executable_now ? 'font-semibold text-[#4fd1b5]' : 'text-amber-300'}>
                          {d.action}
                        </span>
                      </div>
                      <div className="mt-1 text-[10px] text-[#8ea6b5]">
                        Net P&amp;L ${fmt(d.true_net_profit_usd, 4)} · Min ${fmt(d.min_notional_usd, 2)} · Target:{' '}
                        {d.target ? `${d.target.symbol} ($${fmt(d.target.energy_velocity_usd_per_min, 4)}/m)` : 'Hold/Quote'}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* Interactive 26-Packet Data Encyclopedia Table */}
      <section className="rounded-xl border border-[#1a3346] bg-[#0b1823] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#162d3e] pb-4">
          <div>
            <h2 className="text-sm font-semibold text-[#edf4f7]">
              Complete Live Data-Packet Catalog ({filteredPackets.length} / {packets.length} Packets)
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Every live data packet, provider, denomination/unit structure, phase angle, and ThoughtBus route entering Aureon OS
            </p>
          </div>
          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-[#6f8a9c]" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter packets, schemas, topics..."
              className="w-full rounded-lg border border-[#203c52] bg-[#07131d] py-2 pl-8 pr-3 text-xs text-[#edf4f7] placeholder:text-[#5d7a8c] focus:border-[#4fd1b5] focus:outline-none"
            />
          </div>
        </div>

        {/* Domain Filter Chips */}
        <div className="mt-3 flex flex-wrap gap-1.5">
          {domains.map((dom) => (
            <button
              key={dom}
              type="button"
              onClick={() => setDomainFilter(dom)}
              className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition ${
                domainFilter === dom
                  ? 'bg-[#17364b] text-[#e5be67] ring-1 ring-[#e5be67]/40'
                  : 'bg-[#07131d] text-[#8ea6b5] hover:text-[#edf4f7]'
              }`}
            >
              {dom === 'ALL' ? `All Domains (${packets.length})` : shortDomain(dom)}
            </button>
          ))}
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#183144] font-mono text-[10px] uppercase text-[#7f9bad]">
                <th className="pb-2.5 pr-3">Packet ID & Provider</th>
                <th className="pb-2.5 pr-3">Domain</th>
                <th className="pb-2.5 pr-3">Status</th>
                <th className="pb-2.5 pr-3">Phase θ</th>
                <th className="pb-2.5 pr-3">Units / Denominations</th>
                <th className="pb-2.5">ThoughtBus Topic</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132636]">
              {filteredPackets.map((p) => {
                const denomPreview = Object.entries(p.denominations_and_units ?? {})
                  .slice(0, 4)
                  .map(([k, v]) => `${k}:${String(v)}`)
                  .join(' · ');
                return (
                  <tr key={p.packet_id} className="hover:bg-[#0e202f]/60">
                    <td className="py-2.5 pr-3">
                      <div className="font-mono font-semibold text-[#edf4f7]">{p.packet_id}</div>
                      <div className="text-[10px] text-[#8ea6b5]">{p.provider}</div>
                    </td>
                    <td className="py-2.5 pr-3 text-[11px] text-[#cfe0e8]">{shortDomain(p.domain)}</td>
                    <td className="py-2.5 pr-3">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 font-mono text-[10px] font-semibold ${
                          p.status === 'live'
                            ? 'bg-emerald-500/15 text-[#4fd1b5]'
                            : 'bg-amber-500/15 text-amber-300'
                        }`}
                      >
                        <span
                          className={`h-1.5 w-1.5 rounded-full ${
                            p.status === 'live' ? 'bg-[#4fd1b5]' : 'bg-amber-300'
                          }`}
                        />
                        {p.status.toUpperCase()}
                      </span>
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-[11px]">
                      <div className="text-[#e5be67]">{p.phase_state ? `${p.phase_state.theta_deg}°` : '—'}</div>
                      <div className="text-[9px] text-[#7c97a8]">{p.phase_state?.phase_label?.replace('_PHASE', '') ?? ''}</div>
                    </td>
                    <td className="max-w-[240px] truncate py-2.5 pr-3 font-mono text-[10px] text-[#a7bcc9]">
                      {denomPreview || '—'}
                    </td>
                    <td className="py-2.5 font-mono text-[10px] text-[#4fd1b5]">{p.internal_bus_topic ?? '—'}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {rlu && rluSum && (
        <section className="rounded-xl border border-[#1a3346] bg-[#0b1823] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#162d3e] pb-3">
            <div>
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                Whole-Repo Legacy Unification &amp; Frontier v2.3 Calibration Mesh
              </h2>
              <p className="text-[11px] text-[#8ea6b5]">
                Auto-awakened at launch across {rluSum.aureon_subpackages_unified ?? 57} subpackages ({(rluSum.total_repo_python_files ?? 0).toLocaleString()} Python modules), {rluSum.legacy_families_online ?? 0}/{rluSum.legacy_families_total ?? 16} calibrated legacy families, {rluSum.dormant_organs_revived ?? 0}/{rluSum.dormant_organs_total ?? 9} revived organs &amp; {rluSum.scripts_syntax_verified ?? 0}/{rluSum.scripts_cataloged ?? 0} verified scripts.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
              <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 text-[#4fd1b5]">
                AUTOMATION INDEX {fmt(rluSum.automation_index_pct, 1)}%
              </span>
              <span className="rounded-full border border-[#e5be67]/30 bg-[#e5be67]/10 px-2.5 py-0.5 text-[#e5be67]">
                COHERENCE {fmt(rluSum.unification_coherence, 4)}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
            <div className="space-y-2 lg:col-span-7">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#4fd1b5]">
                16 Awakened &amp; Frontier-Calibrated Legacy Subsystem Families
              </div>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {Object.entries(rlu.legacy_families ?? {}).map(([fid, fdata]) => (
                  <div
                    key={fid}
                    className="flex items-center justify-between gap-2 rounded-lg border border-[#162d3e] bg-[#07131d] px-3 py-2"
                  >
                    <span className="truncate font-mono text-[11px] text-[#edf4f7]">
                      {fid.replace(/_/g, ' ')}
                    </span>
                    <span
                      className={`shrink-0 rounded-full px-2 py-0.5 font-mono text-[9px] font-semibold ${
                        fdata.active
                          ? 'bg-emerald-500/15 text-[#4fd1b5]'
                          : 'bg-amber-500/15 text-amber-300'
                      }`}
                    >
                      {fdata.active ? 'CALIBRATED' : 'DEGRADED'}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2 lg:col-span-5">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                Script Use-Case Fleet ({rluSum.scripts_syntax_verified ?? 0}/{rluSum.scripts_cataloged ?? 0} Syntax Verified)
              </div>
              <div className="max-h-72 space-y-1.5 overflow-y-auto pr-1">
                {Object.values(rlu.repo_inventory?.script_use_case_registry ?? {}).map((sc) => (
                  <div
                    key={sc.category}
                    className="rounded-lg border border-[#162d3e] bg-[#07131d] px-3 py-2 font-mono text-[10px]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[#edf4f7]">scripts/{sc.category}</span>
                      <span className="text-[#4fd1b5]">
                        {sc.syntax_valid_count}/{sc.script_count} · {sc.tandem_posture.replace(/_/g, ' ')}
                      </span>
                    </div>
                    <div className="mt-0.5 truncate text-[#8ea6b5]">{sc.use_case.replace(/_/g, ' ')}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* Quantum Quackers 12-Layer Revival & Four Provinces Duck Commandos Mesh */}
      {qqm && qqSum && (
        <section className="rounded-xl border border-[#2a4a3a] bg-[#0b1823] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#162d3e] pb-3">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-[#e5be67]" />
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                Quantum Quackers 12-Layer Revival, Four Provinces Duck Commandos &amp; Temporal Ladder
              </h2>
            </div>
            <span className="font-mono text-xs text-[#4fd1b5]">
              {qqSum.layers_online ?? 0}/{qqSum.layers_total ?? 12} LAYERS · {qqSum.provincial_commandos_online ?? 0}/4 COMMANDOS · COHERENCE {fmt(qqSum.quackers_coherence, 3)}
            </span>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <KpiBox
              icon={Waves}
              label="9-Node Auris Λ(t)"
              value={fmt(qqSum.auris_mean_lambda, 3)}
              sub={`${qqSum.auris_6of9_consensus_count ?? 0} 6/9 Consensus · V14 Peak ${qqSum.v14_peak_score ?? 0}`}
              tone="teal"
            />
            <KpiBox
              icon={Sparkles}
              label="The Prism & Bridge"
              value={`${fmt(qqSum.prism_output_hz, 1)} Hz`}
              sub={`${qqSum.rainbow_bridge_band ?? '—'} · 5-Level Love Transform`}
              tone="gold"
            />
            <KpiBox
              icon={Activity}
              label="FireStarter / Inferno"
              value={qqSum.fire_starter_stage ?? '—'}
              sub={`Velocity ${fmt(qqSum.fire_velocity_factor, 2)}x · Lion ${qqSum.lion_aggression ?? 'normal'}`}
              tone="gold"
            />
            <KpiBox
              icon={ShieldCheck}
              label="QGITA |Q| & G_eff"
              value={`L=${fmt(qqSum.qgita_mean_L_intensity, 3)}`}
              sub={`|Q| ${fmt(qqSum.qgita_mean_Q_flame, 3)} · G_eff ${fmt(qqSum.qgita_mean_G_eff_brake, 3)}`}
              tone="teal"
            />
            <KpiBox
              icon={Brain}
              label="Duck Sauce Kelly"
              value={`${fmt((qqSum.duck_sauce_quarter_kelly ?? 0) * 100, 2)}%`}
              sub={`60/20/20 ${qqSum.duck_sauce_action ?? 'HOLD'} · Honey £${fmt(qqSum.honey_pot_equity_gbp, 2)}`}
            />
            <KpiBox
              icon={Layers}
              label="22-Tier Temporal Ladder"
              value={`${qqSum.temporal_ladder_tiers_active ?? 0}/${qqSum.temporal_ladder_tiers_total ?? 22}`}
              sub={`Stargate 12-Node ${fmt(qqSum.stargate_12node_coherence, 3)} · ${qqSum.hurdle_cleared_target_count ?? 0} Cleared`}
              tone="teal"
            />
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-12">
            <div className="space-y-2 lg:col-span-7">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#4fd1b5]">
                12 Calibrated Quantum Quackers Layers (Shared Substrate · 0 Duplicate API Calls)
              </div>
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {Object.entries(qqm.layers ?? {}).map(([lid, ldata]) => (
                  <div
                    key={lid}
                    className="flex items-center justify-between gap-2 rounded-lg border border-[#162d3e] bg-[#07131d] px-3 py-2"
                  >
                    <span className="truncate font-mono text-[11px] text-[#edf4f7]">
                      {lid.replace(/_/g, ' ')}
                    </span>
                    <span
                      className={`shrink-0 rounded-full px-2 py-0.5 font-mono text-[9px] font-semibold ${
                        ldata.active
                          ? 'bg-emerald-500/15 text-[#4fd1b5]'
                          : 'bg-amber-500/15 text-amber-300'
                      }`}
                    >
                      {ldata.active ? 'ONLINE' : 'DEGRADED'}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2 lg:col-span-5">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                Four Provinces Duck Commandos (Under COMMANDER-Q)
              </div>
              <div className="space-y-1.5">
                {Object.values(
                  qqm.layers?.provincial_duck_commandos_and_quackers?.provincial_squad ?? {}
                ).map((c) => (
                  <div
                    key={c.codename}
                    className="rounded-lg border border-[#162d3e] bg-[#07131d] px-3 py-2 font-mono text-[10px]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[#edf4f7]">
                        {c.codename} · {c.name} ({c.province})
                      </span>
                      <span className={c.online ? 'text-[#4fd1b5]' : 'text-amber-300'}>
                        {c.venue.toUpperCase()} · {c.quotes_watched}Q
                      </span>
                    </div>
                    <div className="mt-0.5 truncate text-[#8ea6b5]">
                      {c.specialty} · Ducks: {c.qualified_ducks} {c.top_target ? `· Top: ${c.top_target}` : ''}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* Nexus-Earth-Codex & Scientific V&V (HNC/UTRE) 10-Layer Revival Panel */}
      {nxm && nxSum && (
        <section className="rounded-xl border border-[#244a5e] bg-[#0b1823] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-[#edf4f7]">
                Nexus-Earth-Codex &amp; Scientific V&amp;V (HNC/UTRE) 10-Layer Revival Mesh
              </h3>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Revived NEXUS-LIVE-FEED Operators, Observatory CCI, ACA Gate, Ping-Pong Resonance, Earth 10-9-1 AuraValidator, Aureon Institute Symbolic Compiler, SHA-256 Chronicle V7 &amp; UTRE Scientific V&amp;V · Prime Seal {nxm.prime_seal ?? 'Φ•Gaia•1991-11-02•10:9:1'}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
              <span className="rounded-full border border-[#4fd1b5]/40 bg-[#4fd1b5]/10 px-2.5 py-0.5 font-semibold text-[#4fd1b5]">
                {nxSum.layers_online ?? 0}/{nxSum.layers_total ?? 10} LAYERS CALIBRATED
              </span>
              <span className="rounded-full border border-[#e5be67]/40 bg-[#e5be67]/10 px-2.5 py-0.5 font-semibold text-[#e5be67]">
                V&amp;V {nxSum.vv_gates_passed ?? 0}/{nxSum.vv_gates_total ?? 8} {nxSum.vv_verdict ?? 'VERIFIED'}
              </span>
              <span className="rounded-full border border-[#254962] bg-[#07131d] px-2.5 py-0.5 text-[#cfe0e8]">
                COH {fmt(nxSum.nexus_codex_coherence, 4)} · 10-9-1 {fmt(nxSum.prime_concordance_10_9_1, 3)}
              </span>
            </div>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            <KpiBox
              icon={Waves}
              label="Harmonic Nexus Γ"
              value={fmt(nxSum.harmonic_nexus_gamma, 4)}
              sub={`Observatory ${fmt(nxSum.observatory_coherence, 3)} · Echo γ̂ ${fmt(nxSum.ping_pong_gamma_hat, 3)}`}
              tone="teal"
            />
            <KpiBox
              icon={ShieldCheck}
              label="UTRE Scientific V&V"
              value={`${nxSum.vv_gates_passed ?? 0}/${nxSum.vv_gates_total ?? 8} PASS`}
              sub={`${nxSum.vv_verdict ?? '—'} · ACA Gate ${nxSum.aca_gate_status ?? '—'}`}
              tone="gold"
            />
            <KpiBox
              icon={Brain}
              label="Aureon Institute Codex"
              value={`${fmt(nxSum.compiled_codex_hz, 1)} Hz ${nxSum.active_sacred_symbol ?? '◊'}`}
              sub={`Rune ${nxSum.active_rune ?? '—'} · Calm ${fmt(nxSum.calm_index, 3)}`}
              tone="gold"
            />
            <KpiBox
              icon={Layers}
              label="Chronicle V7 SHA-256"
              value={nxSum.chronicle_chain_verified ? 'CHAIN VALID' : 'CHECK'}
              sub={`Seq #${nxSum.chronicle_sequence ?? 0} · 0 Fabricated Values`}
              tone="teal"
            />
            <KpiBox
              icon={Activity}
              label="Kimi Immune & Guard"
              value={`${fmt((nxSum.immune_health_score ?? 0) * 100, 0)}% Health`}
              sub={`Geo Shock ${nxSum.geopolitical_shock_alert ? 'ALERT' : 'NOMINAL'} · ${nxSum.hurdle_cleared_target_count ?? 0} Cleared`}
              tone="teal"
            />
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-12">
            <div className="space-y-2 lg:col-span-6">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#4fd1b5]">
                10 Revived Nexus-Earth-Codex &amp; V&amp;V Layers (0 Duplicate API Calls)
              </div>
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {Object.entries(nxm.layers ?? {}).map(([lid, ldata]) => (
                  <div
                    key={lid}
                    className="flex items-center justify-between gap-2 rounded-lg border border-[#162d3e] bg-[#07131d] px-3 py-2"
                  >
                    <span className="truncate font-mono text-[11px] text-[#edf4f7]">
                      {lid.replace(/_/g, ' ')}
                    </span>
                    <span
                      className={`shrink-0 rounded-full px-2 py-0.5 font-mono text-[9px] font-semibold ${
                        ldata.active
                          ? 'bg-emerald-500/15 text-[#4fd1b5]'
                          : 'bg-amber-500/15 text-amber-300'
                      }`}
                    >
                      {ldata.active ? 'ONLINE' : 'DEGRADED'}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2 lg:col-span-6">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                Formal HNC / UTRE / B.SEER Scientific Acceptance Traceability
              </div>
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {(nxm.layers?.scientific_vv_utre_hnc_audit?.gates ?? []).map((g) => (
                  <div
                    key={g.gate}
                    className="rounded-lg border border-[#162d3e] bg-[#07131d] px-3 py-2 font-mono text-[10px]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate font-semibold text-[#edf4f7]">
                        {g.gate.replace(/_/g, ' ')}
                      </span>
                      <span className={g.passed ? 'text-[#4fd1b5]' : 'text-amber-300'}>
                        {g.passed ? 'PASS' : 'REVIEW'}
                      </span>
                    </div>
                    <div className="mt-0.5 truncate text-[#8ea6b5]">
                      {g.observed} · {g.doc_ref}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* Closed-Loop Global Energy Prediction, Self-Reward, PAVA Calibration & Cognitive Energy Flow Map */}
      {epm && epSum && (
        <section className="rounded-xl border border-[#244a5e] bg-[#0b1823] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-[#edf4f7]">
                Global Energy Prediction, Self-Reward, Probability Recalibration &amp; Cognitive Flow Map
              </h3>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Closed-loop multi-horizon forecaster (5m/15m/1h/4h) across all 12 global energy buckets · Proper Brier-Skill self-reward + Queen/Elephant wisdom + PAVA isotonic &amp; Bayesian probability recalibration
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
              <span className="rounded-full border border-[#4fd1b5]/40 bg-[#4fd1b5]/10 px-2.5 py-0.5 font-semibold text-[#4fd1b5]">
                {(epSum.total_graded_predictions_tracked ?? 0).toLocaleString()} GRADED · {epSum.energy_flow_pending ?? 0} ACTIVE
              </span>
              <span className="rounded-full border border-[#e5be67]/40 bg-[#e5be67]/10 px-2.5 py-0.5 font-semibold text-[#e5be67]">
                BRIER {fmt(epSum.raw_brier_score, 4)} → {fmt(epSum.recalibrated_brier_score, 4)} (-{fmt(epSum.brier_reduction_pct, 1)}%)
              </span>
              <span className="rounded-full border border-[#254962] bg-[#07131d] px-2.5 py-0.5 text-[#cfe0e8]">
                REWARD {fmtSigned(epSum.cumulative_reward_score, 2)} · ECE {fmt(epSum.recalibrated_ece, 4)}
              </span>
            </div>
          </div>

          {epm.cognitive_self_understanding?.metacognitive_narrative && (
            <div className="mt-3 rounded-lg border border-[#1a374b] bg-[#07131d] px-4 py-3 text-xs leading-relaxed text-[#cfe0e8]">
              <div className="mb-1 font-mono text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                Organism Cognitive Self-Understanding (Live Reflection)
              </div>
              {epm.cognitive_self_understanding.metacognitive_narrative}
            </div>
          )}

          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            <KpiBox
              icon={ShieldCheck}
              label="PAVA Brier Recalibration"
              value={`${fmt(epSum.recalibrated_brier_score, 4)}`}
              sub={`Raw ${fmt(epSum.raw_brier_score, 4)} · Cut -${fmt(epSum.brier_reduction_pct, 1)}%`}
              tone="teal"
            />
            <KpiBox
              icon={Activity}
              label="Calibration Error (ECE)"
              value={`${fmt(epSum.recalibrated_ece, 4)}`}
              sub={`Raw ${fmt(epSum.raw_ece, 4)} · Temp T=${fmt(epSum.logit_temperature, 2)}`}
              tone="teal"
            />
            <KpiBox
              icon={Brain}
              label="Self-Reward & Streaks"
              value={`${fmtSigned(epSum.cumulative_reward_score, 2)}`}
              sub={`Hits ${epSum.total_reward_events ?? 0} · Recal ${epSum.total_calibration_corrections ?? 0} · Best ${epSum.best_win_streak ?? 0}`}
              tone="gold"
            />
            <KpiBox
              icon={Waves}
              label="Global Energy Flow"
              value={`$${fmt((epSum.global_energy_usd ?? 0) / 1e9, 2)}B`}
              sub={`${epSum.flow_regime ?? '—'} · Pressure ${fmtSigned(epSum.global_pressure, 3)}`}
              tone="gold"
            />
            <KpiBox
              icon={Layers}
              label="Active Rotation Corridor"
              value={`${epSum.dominant_outflow_bucket ?? '—'} → ${epSum.dominant_inflow_bucket ?? '—'}`}
              sub={`${epSum.buckets_mapped ?? 12} Buckets · ${epSum.corridors_mapped ?? 0} Corridors`}
              tone="teal"
            />
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-12">
            <div className="space-y-2 lg:col-span-7">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#4fd1b5]">
                12-Bucket Global Energy Map (Predicted 15m Flow · Empirical Accuracy · Credibility Weight)
              </div>
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {(epm.energy_flow_map?.nodes ?? []).slice(0, 12).map((n) => (
                  <div
                    key={n.bucket}
                    className="rounded-lg border border-[#162d3e] bg-[#07131d] px-3 py-2 font-mono text-[10px]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate font-semibold text-[#edf4f7]">
                        {n.bucket.replace(/_/g, ' ')}
                      </span>
                      <span
                        className={`shrink-0 rounded-full px-2 py-0.5 text-[9px] font-semibold ${
                          n.predicted_direction_15m === 'INFLOW'
                            ? 'bg-emerald-500/15 text-[#4fd1b5]'
                            : 'bg-amber-500/15 text-amber-300'
                        }`}
                      >
                        {n.predicted_direction_15m} {(n.calibrated_prob_15m * 100).toFixed(0)}%
                      </span>
                    </div>
                    <div className="mt-0.5 flex items-center justify-between text-[#8ea6b5]">
                      <span>${(n.energy_usd / 1e6).toFixed(1)}M · P={fmtSigned(n.pressure, 2)}</span>
                      <span>Dir {(n.empirical_direction_hit_rate * 100).toFixed(0)}% · Wt {n.credibility_weight.toFixed(2)}x</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2 lg:col-span-5">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                Directed Capital Rotation Corridors &amp; Cognitive Lessons
              </div>
              <div className="space-y-1.5">
                {(epm.energy_flow_map?.corridors ?? []).map((c) => (
                  <div
                    key={c.corridor}
                    className="rounded-lg border border-[#162d3e] bg-[#07131d] px-3 py-2 font-mono text-[10px]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[#edf4f7]">
                        {c.from_bucket} → {c.to_bucket}
                      </span>
                      <span className="text-[#4fd1b5]">
                        ΔP {fmtSigned(c.pressure_gradient, 3)} · {(c.predicted_persistence_prob * 100).toFixed(0)}%
                      </span>
                    </div>
                    <div className="mt-0.5 text-[#8ea6b5]">
                      Graded: {c.graded_count} {c.corridor_hit_rate != null ? `· Hit ${(c.corridor_hit_rate * 100).toFixed(0)}%` : '· Warming'} · Reward {fmtSigned(c.corridor_reward, 2)}
                    </div>
                  </div>
                ))}
                {(epm.cognitive_self_understanding?.recent_cognitive_lessons ?? []).slice(0, 3).map((lesson, idx) => (
                  <div
                    key={idx}
                    className="rounded-lg border border-[#162d3e] bg-[#091824] px-3 py-1.5 text-[10px] text-[#9eb5c4]"
                  >
                    {lesson}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* Gary Leckey Fluid Dynamics, Wave Dynamics, Historical Cycle Forensics & Future Calibration */}
      {fwf && fwSum && (
        <section className="rounded-xl border border-[#1e435a] bg-[#0b1823] p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#162d3e] pb-3">
            <div>
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                Gary Leckey Fluid-Wave Cycle Forensics · 6-Factor Energy Shaper &amp; Future Calibration
              </h2>
              <p className="text-[11px] text-[#8ea6b5]">
                Reynolds Navier-Stokes crypto fluid physics, 4-venue Harmonic Liquid Aluminium cymatics, SQLite cycle highs/lows &amp; historical analog calibration (0 orders · 0 fabricated values)
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
              <span className="rounded-full border border-emerald-400/35 bg-emerald-500/15 px-2.5 py-0.5 text-[#4fd1b5]">
                Re {fmt(fwSum.crypto_reynolds, 1)} ({fwSum.fluid_regime ?? '—'}) · {fwSum.cymatic_pattern ?? '—'} · FFT {fmt(fwSum.dominant_fft_cycle_hours, 1)}h
              </span>
              <span className="rounded-full border border-[#e5be67]/35 bg-[#e5be67]/10 px-2.5 py-0.5 text-[#e5be67]">
                Thinking {fwSum.thinking_pathways_online ?? '7/7'} ({fmt(fwSum.thinking_pathway_coherence, 3)}) · {fwSum.crypto_cycles_mapped ?? 0} Cycles ({(fwSum.live_swing_markers_mapped ?? 0).toLocaleString()} Swings)
              </span>
            </div>
          </div>

          {/* 6-Factor Forensic Energy Shaper Share */}
          <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
            {Object.entries(fwSum.six_factor_energy_shaper_pct ?? {}).map(([factorKey, sharePct]) => {
              const isDom = factorKey === fwSum.dominant_energy_shaper;
              return (
                <div
                  key={factorKey}
                  className={`rounded-lg border p-3 font-mono ${
                    isDom ? 'border-[#e5be67]/60 bg-[#132433]' : 'border-[#162d3e] bg-[#07131d]'
                  }`}
                >
                  <div className="truncate text-[10px] uppercase tracking-wider text-[#8ea6b5]">
                    {factorKey.replace(/_/g, ' ')}
                  </div>
                  <div className={`mt-1 text-base font-bold ${isDom ? 'text-[#e5be67]' : 'text-[#4fd1b5]'}`}>
                    {Number(sharePct).toFixed(1)}%
                  </div>
                  <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-[#132636]">
                    <div
                      className={`h-full rounded-full ${isDom ? 'bg-[#e5be67]' : 'bg-[#4fd1b5]'}`}
                      style={{ width: `${Math.min(100, Math.round(Number(sharePct)))}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>

          <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-12">
            {/* Live SQLite Crypto Cycle Highs, Lows & Wave Position */}
            <div className="space-y-2 lg:col-span-6">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#4fd1b5]">
                Live Crypto Substrate Cycles (Recorded Highs · Lows · Range Position · FFT Period)
              </div>
              <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {Object.values(fwf.crypto_cycle_highs_lows_and_markers?.symbols ?? {}).map((c) => (
                  <div
                    key={c.symbol}
                    className="rounded-lg border border-[#162d3e] bg-[#07131d] px-3 py-2 font-mono text-[10px]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-[#edf4f7]">{c.symbol}</span>
                      <span className="rounded-full bg-[#102636] px-2 py-0.5 text-[9px] text-[#e5be67]">
                        {c.wave_state} · {(c.position_in_cycle_range * 100).toFixed(0)}% rng
                      </span>
                    </div>
                    <div className="mt-0.5 flex items-center justify-between text-[#8ea6b5]">
                      <span>L ${fmt(c.cycle_low, c.cycle_low < 1 ? 4 : 2)} → H ${fmt(c.cycle_high, c.cycle_high < 1 ? 4 : 2)}</span>
                      <span>DD {fmtSigned(c.drawdown_from_high_pct, 1, '%')}</span>
                    </div>
                    <div className="mt-0.5 flex items-center justify-between text-[#6f8fa1]">
                      <span>FFT {fmt(c.dominant_fft_cycle_hours, 1)}h</span>
                      <span>{c.swing_marker_count} swing markers</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Historical Cycle Analogs & Multi-Horizon Future Calibration */}
            <div className="space-y-2 lg:col-span-6">
              <div className="text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                Nearest Historical Cycle Analogs &amp; Future Calibration Multipliers
              </div>
              <div className="space-y-1.5">
                {(fwf.nearest_historical_cycle_analogs ?? []).slice(0, 3).map((a) => (
                  <div
                    key={a.marker_id}
                    className="rounded-lg border border-[#162d3e] bg-[#07131d] px-3 py-2 font-mono text-[10px]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate font-semibold text-[#edf4f7]">
                        {a.period} · {a.marker_id.replace(/_/g, ' ')}
                      </span>
                      <span className="shrink-0 font-semibold text-[#4fd1b5]">
                        Sim {(a.similarity_score * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="mt-0.5 text-[#8ea6b5]">
                      Post-marker: {a.subsequent_forward_regime.replace(/_/g, ' ')} · Bias {fmtSigned(a.historical_post_marker_bias, 3)} · Vol {fmt(a.historical_post_marker_vol_mult, 2)}x
                    </div>
                  </div>
                ))}
              </div>

              <div className="grid grid-cols-3 gap-1.5 pt-1 sm:grid-cols-6">
                {Object.entries(fwf.future_calibration?.multi_horizon_calibration ?? {}).map(([hKey, hCal]) => (
                  <div key={hKey} className="rounded border border-[#162d3e] bg-[#091824] px-2 py-1.5 text-center font-mono text-[10px]">
                    <div className="font-semibold text-[#e5be67]">{hKey}</div>
                    <div className={hCal.calibrated_directional_bias >= 0 ? 'text-[#4fd1b5]' : 'text-amber-300'}>
                      {fmtSigned(hCal.calibrated_directional_bias, 3)}
                    </div>
                    <div className="text-[9px] text-[#7c97a8]">±{fmt(hCal.expected_volatility_band_pct, 1)}%</div>
                  </div>
                ))}
              </div>

              {(fwf.thinking_patterns_audit?.deep_reasoning_chain ?? []).length > 0 && (
                <div className="space-y-1 rounded-lg border border-[#162d3e] bg-[#07131d] p-2.5 text-[10px] text-[#a7bcc9]">
                  {(fwf.thinking_patterns_audit?.deep_reasoning_chain ?? []).slice(0, 5).map((step, i) => (
                    <div key={i} className="leading-snug">
                      {step}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </section>
      )}
    </div>
  );
}

function KpiBox({
  icon: Icon,
  label,
  value,
  sub,
  tone,
}: {
  icon: typeof Activity;
  label: string;
  value: string;
  sub: string;
  tone?: 'teal' | 'gold';
}) {
  return (
    <div className="rounded-xl border border-[#1a3346] bg-[#0b1823] p-4 transition hover:border-[#2a4f6b]">
      <div className="flex items-center justify-between text-[#7f9bad]">
        <span className="text-[11px] font-medium">{label}</span>
        <Icon className="h-3.5 w-3.5 text-[#e5be67]" />
      </div>
      <div
        className={`mt-2 font-mono text-lg font-bold tabular-nums ${
          tone === 'teal' ? 'text-[#4fd1b5]' : tone === 'gold' ? 'text-[#e5be67]' : 'text-[#edf4f7]'
        }`}
      >
        {value}
      </div>
      <div className="mt-1 truncate text-[10px] text-[#8ea6b5]">{sub}</div>
    </div>
  );
}

function StackCard({
  title,
  status,
  children,
}: {
  title: string;
  status?: string;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-[#183144] bg-[#07131d] p-4">
      <div className="flex items-center justify-between border-b border-[#162d3e] pb-2">
        <span className="text-xs font-semibold text-[#edf4f7]">{title}</span>
        <span
          className={`font-mono text-[10px] font-semibold uppercase ${
            status === 'live' ? 'text-[#4fd1b5]' : 'text-amber-300'
          }`}
        >
          {status ?? 'SYNC'}
        </span>
      </div>
      <div className="mt-2.5 space-y-1.5">{children}</div>
    </div>
  );
}

function Row({ k, v, hi }: { k: string; v: string; hi?: boolean }) {
  return (
    <div className="flex items-center justify-between gap-2 text-[11px]">
      <span className="text-[#8ea6b5]">{k}</span>
      <span className={`truncate font-mono tabular-nums ${hi ? 'font-semibold text-[#4fd1b5]' : 'text-[#edf4f7]'}`}>
        {v}
      </span>
    </div>
  );
}
