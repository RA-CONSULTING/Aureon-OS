import { useState } from 'react';
import {
  ArrowRight,
  Check,
  Copy,
  Flame,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sun,
  Waves,
} from 'lucide-react';
import type { OrganismSnapshot, ThermoFluidLedgerRecord, ThermoFluidRegime } from '../types';
import type { FrontierFullCoveragePayload } from '../hooks/useFrontierFullCoverage';

interface ThermoFluidObservatoryViewProps {
  snapshot: OrganismSnapshot;
  coverage?: FrontierFullCoveragePayload | null;
  onRefreshThermoFluid: () => Promise<void>;
}

function regimeLabel(regime: ThermoFluidRegime): { text: string; tone: string } {
  switch (regime) {
    case 'SYNTHETIC_HOLLOW_PUMP_SQUEEZE_RISK':
      return { text: 'HOLLOW PUMP VETO', tone: 'text-rose-300 border-rose-500/40 bg-rose-500/10' };
    case 'GEOPOLITICAL_MACRO_VALVE_COMPRESSION':
      return { text: 'GEO/MACRO VALVE', tone: 'text-amber-300 border-amber-500/40 bg-amber-500/10' };
    case 'SOLAR_CME_HIGH_DIFFUSIVITY_EXPANSION':
      return { text: 'SOLAR DIFFUSIVITY', tone: 'text-purple-300 border-purple-500/40 bg-purple-500/10' };
    default:
      return { text: 'ORGANIC FLOW', tone: 'text-[#4fd1b5] border-[#4fd1b5]/30 bg-[#0d272b]' };
  }
}

function formatPrice(symbol: string, price: number): string {
  if (price <= 0) return 'Syncing...';
  if (symbol === '^TNX') return `${price.toFixed(2)}%`;
  if (symbol === '^VIX' || symbol === '^VIX3M' || symbol === 'DX-Y.NYB') return price.toFixed(2);
  return `$${price.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export function ThermoFluidObservatoryView({
  snapshot,
  coverage,
  onRefreshThermoFluid,
}: ThermoFluidObservatoryViewProps) {
  const tf = snapshot.thermoFluid;
  const fwf = coverage?.fluid_wave_cycle_forensics ?? null;
  const resSolar = coverage?.research_solar_telemetry ?? null;
  const kpParity = coverage?.unified_kp_parity ?? null;
  const liveNoaaKp = kpParity?.canonical_noaa_kp ?? resSolar?.kp_telemetry?.noaa_kp ?? tf.helioBath.kp;
  const liveGfzKp = kpParity?.canonical_gfz_kp ?? resSolar?.kp_telemetry?.gfz_kp ?? null;
  const liveFlare = resSolar?.goes_xrs_telemetry?.flare_class ?? tf.helioBath.xrayClass;
  const liveG5 = resSolar?.hnc_gate_g5?.verdict ?? null;
  const [refreshing, setRefreshing] = useState(false);
  const [copiedHash, setCopiedHash] = useState<string | null>(null);

  async function handleRefresh() {
    setRefreshing(true);
    try {
      await onRefreshThermoFluid();
    } finally {
      setRefreshing(false);
    }
  }

  async function handleCopyRecord(rec: ThermoFluidLedgerRecord) {
    try {
      await navigator.clipboard.writeText(JSON.stringify(rec, null, 2));
      setCopiedHash(rec.recordSha256);
      setTimeout(() => setCopiedHash((curr) => (curr === rec.recordSha256 ? null : curr)), 1800);
    } catch {
      // clipboard unavailable
    }
  }

  const bathTone =
    tf.helioBath.bathDiagnosis === 'ACTIVE_STORM_THERMAL'
      ? 'text-rose-300'
      : tf.helioBath.bathDiagnosis === 'MODERATE_AGITATION'
        ? 'text-amber-300'
        : 'text-[#4fd1b5]';

  const solarStatusMeta =
    tf.ablationSummary.solarChannelStatus === 'PROVEN_POSITIVE_SKILL'
      ? { label: 'PROVEN POSITIVE SKILL (M3 > M2)', tone: 'text-[#4fd1b5]' }
      : tf.ablationSummary.solarChannelStatus === 'L1_SHRUNK_ZERO'
        ? { label: 'L1 SHRUNK → 0 (UNPROVEN / QUIET SOLAR)', tone: 'text-[#e5be67]' }
        : { label: 'WARMING UP (PROBATION)', tone: 'text-[#8ea6b5]' };

  return (
    <div className="space-y-6">
      {/* Header & Live Telemetry Provenance Bar */}
      <section className="aureon-glass-hero p-6">
        <div aria-hidden="true" className="aureon-specular-gold pointer-events-none absolute inset-x-0 top-0 h-px" />
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#24435a]/50 pb-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-mono text-[#e5be67]">
              <Waves className="h-4 w-4 text-[#4fd1b5]" />
              <span>{tf.organName} · {tf.frequencyHz} Hz · topic: {tf.thoughtBusTopic}</span>
            </div>
            <h1 className="mt-1 text-lg font-semibold text-[#edf4f7]">
              Multi-Asset HNC Thermodynamic-Fluid Observatory
            </h1>
            <p className="mt-1 max-w-3xl text-xs text-[#8ea6b5]">
              Couples live cross-asset capital rotation (SPY, QQQ, XLK, NVDA, DXY, US10Y, Gold ↔ BTC, ETH, SOL), Kraken Futures perpetual OI/funding hollow-pump detection, Cboe VIX term-structure stress, and dual-authority NOAA SWPC 1m + GFZ Potsdam + NASA DONKI + SWPC GloTEC space weather under an online 3-model SPGD ablation gate.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {liveG5 && (
              <div className="aureon-glass-pill rounded-lg px-3 py-1.5 font-mono text-[11px] text-[#4fd1b5]">
                HNC Gate G5: <span className="font-semibold">{liveG5}</span>
              </div>
            )}
            <div className="aureon-glass-pill rounded-lg px-3 py-1.5 font-mono text-[11px] text-[#a9bfcd]">
              US Equity Valve:{' '}
              <span className={tf.usEquitySession === 'OPEN_REGULAR' ? 'text-[#4fd1b5]' : 'text-[#e5be67]'}>
                {tf.usEquitySession.replace(/_/g, ' ')}
              </span>
            </div>
            <button
              type="button"
              disabled={refreshing}
              onClick={() => void handleRefresh()}
              className="aureon-glass-btn inline-flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-medium text-[#edf4f7] disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
              {refreshing ? 'Syncing Feeds...' : 'Sync All Live Feeds'}
            </button>
          </div>
        </div>

        {/* Three Physical Channel Gauges */}
        <div className="mt-4 grid grid-cols-1 gap-4 lg:grid-cols-3">
          {/* Channel 1: Cross-Asset Energy Flow */}
          <div className="aureon-glass-sub p-4">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-[#edf4f7]">1. Cross-Asset Energy Flow (∇·J)</span>
              <span className="font-mono text-[11px] text-[#4fd1b5]">CAPITAL ROTATION</span>
            </div>
            <div className="mt-3 grid grid-cols-2 gap-3 font-mono text-xs tabular-nums">
              <div>
                <div className="text-[11px] text-[#6f8a9c]">US 10Y Yield (^TNX)</div>
                <div className="mt-0.5 text-sm font-semibold text-[#edf4f7]">
                  {formatPrice('^TNX', tf.us10yYieldPct)}
                </div>
              </div>
              <div>
                <div className="text-[11px] text-[#6f8a9c]">US Dollar (DXY)</div>
                <div className="mt-0.5 text-sm font-semibold text-[#edf4f7]">
                  {formatPrice('DX-Y.NYB', tf.dxyIndex)}
                </div>
              </div>
              <div>
                <div className="text-[11px] text-[#6f8a9c]">COMEX Gold (GC=F)</div>
                <div className="mt-0.5 text-sm font-semibold text-[#e5be67]">
                  {formatPrice('GC=F', tf.goldUsd)}
                </div>
              </div>
              <div>
                <div className="text-[11px] text-[#6f8a9c]">Closed-Valve Pressure</div>
                <div className="mt-0.5 text-sm font-semibold text-[#4fd1b5]">
                  {tf.closedValvePressure >= 0 ? '+' : ''}{tf.closedValvePressure.toFixed(3)}
                </div>
              </div>
            </div>
          </div>

          {/* Channel 2: Synthetic Pumping & Geopolitical Pressure */}
          <div className="aureon-glass-sub p-4">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-[#edf4f7]">2. Synthetic &amp; Geo Pressure (Π_syn)</span>
              <span className="font-mono text-[11px] text-[#e5be67]">MANIPULATION VALVE</span>
            </div>
            <div className="mt-3 grid grid-cols-2 gap-3 font-mono text-xs tabular-nums">
              <div>
                <div className="text-[11px] text-[#6f8a9c]">Cboe VIX / VIX3M</div>
                <div className="mt-0.5 text-sm font-semibold text-[#edf4f7]">
                  {tf.vixSpot > 0 ? tf.vixSpot.toFixed(2) : '—'} / {tf.vix3m > 0 ? tf.vix3m.toFixed(2) : '—'}
                </div>
              </div>
              <div>
                <div className="text-[11px] text-[#6f8a9c]">Term Ratio (Stress &gt; 1.0)</div>
                <div className={`mt-0.5 text-sm font-semibold ${tf.vixTermRatio > 1.02 ? 'text-rose-300' : 'text-[#4fd1b5]'}`}>
                  {tf.vixTermRatio.toFixed(4)}x
                </div>
              </div>
              <div>
                <div className="text-[11px] text-[#6f8a9c]">Geo Shock Z-Score</div>
                <div className="mt-0.5 text-sm font-semibold text-amber-300">
                  {tf.geopoliticalShockZ >= 0 ? '+' : ''}{tf.geopoliticalShockZ.toFixed(2)}σ
                </div>
              </div>
              <div>
                <div className="text-[11px] text-[#6f8a9c]">Phantom Shield Vetoes</div>
                <div className={`mt-0.5 text-sm font-semibold ${tf.ablationSummary.antiManipulationVetoes > 0 ? 'text-rose-300' : 'text-[#4fd1b5]'}`}>
                  {tf.ablationSummary.antiManipulationVetoes} active
                </div>
              </div>
            </div>
          </div>

          {/* Channel 3: Heliophysical Thermal Bath */}
          <div className="aureon-glass-sub p-4">
            <div className="flex items-center justify-between text-xs">
              <span className="flex items-center gap-1.5 font-semibold text-[#edf4f7]">
                <Sun className="h-3.5 w-3.5 text-[#e5be67]" />
                3. Heliophysical Bath (T_solar, CME)
              </span>
              <span className={`font-mono text-[11px] ${bathTone}`}>
                {tf.helioBath.bathDiagnosis.replace(/_/g, ' ')}
              </span>
            </div>
            <div className="mt-3 grid grid-cols-3 gap-2.5 font-mono text-xs tabular-nums">
              <div>
                <div className="text-[10px] text-[#6f8a9c]">NOAA 1m / GFZ</div>
                <div className="mt-0.5 font-semibold text-[#edf4f7]">
                  {liveNoaaKp.toFixed(2)} / {liveGfzKp != null ? liveGfzKp.toFixed(2) : '—'}
                </div>
              </div>
              <div>
                <div className="text-[10px] text-[#6f8a9c]">Kyoto Dst</div>
                <div className="mt-0.5 font-semibold text-[#edf4f7]">{tf.helioBath.dstNt} nT</div>
              </div>
              <div>
                <div className="text-[10px] text-[#6f8a9c]">GOES X-Ray</div>
                <div className="mt-0.5 font-semibold text-[#e5be67]">{liveFlare}</div>
              </div>
              <div>
                <div className="text-[10px] text-[#6f8a9c]">L1 Wind / Bz</div>
                <div className="mt-0.5 font-semibold text-[#edf4f7]">
                  {tf.helioBath.solarWindSpeedKms ? `${Math.round(tf.helioBath.solarWindSpeedKms)}` : '—'} km/s · {tf.helioBath.imfBzNt !== null ? `${tf.helioBath.imfBzNt}` : '—'} nT
                </div>
              </div>
              <div>
                <div className="text-[10px] text-[#6f8a9c]">ROTI / GloTEC</div>
                <div className="mt-0.5 font-semibold text-sky-300">
                  {resSolar?.gnss_roti_telemetry?.roti_tecu_min != null
                    ? `${resSolar.gnss_roti_telemetry.roti_tecu_min.toFixed(3)}`
                    : '—'}{' '}
                  · {resSolar?.glotec_hubs_telemetry?.max_hub_delay_skew_ns != null
                    ? `${resSolar.glotec_hubs_telemetry.max_hub_delay_skew_ns.toFixed(2)}ns`
                    : '—'}
                </div>
              </div>
              <div>
                <div className="text-[10px] text-[#6f8a9c]">T_solar / D_eff</div>
                <div className="mt-0.5 font-semibold text-[#4fd1b5]">
                  {tf.helioBath.tSolar.toFixed(3)} · {tf.helioBath.diffusivityMult.toFixed(3)}x
                </div>
              </div>
            </div>
            <div className="mt-2 truncate font-mono text-[10px] text-[#6f8a9c]">
              {resSolar
                ? `7/7 Research Feeds · RSTN 8.45G ${resSolar.rstn_radio_telemetry?.cx_interp_8450_sfu?.toFixed(1) ?? '—'} SFU · DONKI ${resSolar.cme_donki_telemetry?.donki_cme_7d_count ?? 0} CME (${resSolar.cme_donki_telemetry?.earth_directed_cme_count ?? 0} Earth)`
                : tf.helioBath.sources.length > 0
                  ? `Live feeds: ${tf.helioBath.sources.join(' · ')}`
                  : 'Connecting to NOAA SWPC & NASA DONKI...'}
            </div>
          </div>
        </div>
      </section>

      {/* Online 3-Model SPGD Ablation Gate (M1 vs M2 vs M3) */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div>
            <h2 className="flex items-center gap-2 text-base font-semibold text-[#edf4f7]">
              <Flame className="h-4 w-4 text-[#e5be67]" />
              Live Out-of-Sample SPGD Ablation Race (μ = 0.82 · L1 Self-Zeroing)
            </h2>
            <p className="mt-1 text-xs text-[#8ea6b5]">
              Every forcing channel must lower purged out-of-sample +20s Brier error against climatological baseline (BSS_clim). If solar temperature adds no skill over M2, L1 shrinkage drives γ_T → 0 automatically.
            </p>
          </div>
          <div className="text-right font-mono text-xs tabular-nums">
            <div className={solarStatusMeta.tone}>{solarStatusMeta.label}</div>
            <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
              Matured +20s receipts: {tf.ablationSummary.totalMaturedSamples} · Warm-up: {tf.ablationSummary.warmupTarget}/asset · Winner: <span className="text-[#edf4f7]">{tf.ablationSummary.winningModel}</span>
            </div>
          </div>
        </div>

        {/* 3 Model Scoreboard Cards */}
        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="rounded border border-[#172b3b] bg-[#061119] p-4">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="font-semibold text-[#edf4f7]">M1 · Pure Energy Flow</span>
              <span className="text-[#6f8a9c]">J_i→j only</span>
            </div>
            <div className={`mt-2 font-mono text-2xl font-semibold tabular-nums ${tf.ablationSummary.avgBssM1 > 0 ? 'text-[#4fd1b5]' : 'text-[#a9bfcd]'}`}>
              {tf.ablationSummary.avgBssM1 >= 0 ? '+' : ''}{(tf.ablationSummary.avgBssM1 * 100).toFixed(2)}%
            </div>
            <div className="mt-1 text-[11px] text-[#8ea6b5]">Mean Climatological BSS_clim</div>
          </div>

          <div className="rounded border border-[#172b3b] bg-[#061119] p-4">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="font-semibold text-[#edf4f7]">M2 · Flow + Synthetic/Geo</span>
              <span className="text-[#e5be67]">J + Π_syn</span>
            </div>
            <div className={`mt-2 font-mono text-2xl font-semibold tabular-nums ${tf.ablationSummary.avgBssM2 > 0 ? 'text-[#4fd1b5]' : 'text-[#a9bfcd]'}`}>
              {tf.ablationSummary.avgBssM2 >= 0 ? '+' : ''}{(tf.ablationSummary.avgBssM2 * 100).toFixed(2)}%
            </div>
            <div className="mt-1 text-[11px] text-[#8ea6b5]">
              Δ vs M1: {((tf.ablationSummary.avgBssM2 - tf.ablationSummary.avgBssM1) * 100 >= 0 ? '+' : '')}
              {((tf.ablationSummary.avgBssM2 - tf.ablationSummary.avgBssM1) * 100).toFixed(2)} bps_skill
            </div>
          </div>

          <div className="rounded border border-[#172b3b] bg-[#061119] p-4">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="font-semibold text-[#edf4f7]">M3 · Full Thermo-Solar</span>
              <span className="text-[#4fd1b5]">J + Π_syn + T_solar</span>
            </div>
            <div className={`mt-2 font-mono text-2xl font-semibold tabular-nums ${tf.ablationSummary.avgBssM3 > tf.ablationSummary.avgBssM2 && tf.ablationSummary.avgBssM3 > 0 ? 'text-[#4fd1b5]' : 'text-[#a9bfcd]'}`}>
              {tf.ablationSummary.avgBssM3 >= 0 ? '+' : ''}{(tf.ablationSummary.avgBssM3 * 100).toFixed(2)}%
            </div>
            <div className="mt-1 text-[11px] text-[#8ea6b5]">
              Δ vs M2: {((tf.ablationSummary.avgBssM3 - tf.ablationSummary.avgBssM2) * 100 >= 0 ? '+' : '')}
              {((tf.ablationSummary.avgBssM3 - tf.ablationSummary.avgBssM2) * 100).toFixed(2)} bps_skill
            </div>
          </div>
        </div>

        {/* Multi-Asset Probability & Ablation Matrix */}
        <div className="mt-5 overflow-x-auto">
          <table className="w-full min-w-[960px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                <th className="py-2.5 pr-4 font-medium">Asset / Basin</th>
                <th className="py-2.5 pr-4 text-right font-medium">Live Price</th>
                <th className="py-2.5 pr-4 text-right font-medium">∇·J / Π_syn</th>
                <th className="py-2.5 pr-4 font-medium">Micro 20s P(↑ / = / ↓)</th>
                <th className="py-2.5 pr-4 font-medium">Macro 4h P(↑ / = / ↓)</th>
                <th className="py-2.5 pr-4 text-right font-medium">BSS (M1 / M2 / M3)</th>
                <th className="py-2.5 pr-4 text-right font-medium">γ_solar (L1)</th>
                <th className="py-2.5 text-right font-medium">Regime / Shield</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433] font-mono tabular-nums">
              {tf.assets.map((row) => {
                const badge = regimeLabel(row.regimeDiagnosis);
                return (
                  <tr key={row.asset} className="hover:bg-[#0f202e]/60">
                    <td className="py-3 pr-4">
                      <div className="font-semibold text-[#edf4f7]">{row.asset}</div>
                      <div className="text-[11px] text-[#6f8a9c]">
                        {row.basin} · n={row.maturedCount}/{tf.ablationSummary.warmupTarget}
                      </div>
                    </td>
                    <td className="py-3 pr-4 text-right">
                      <div className="font-semibold text-[#edf4f7]">{formatPrice(row.asset, row.price)}</div>
                      <div className={`text-[11px] ${row.changePct >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}`}>
                        {row.changePct >= 0 ? '+' : ''}{row.changePct.toFixed(2)}%
                      </div>
                    </td>
                    <td className="py-3 pr-4 text-right text-[11px]">
                      <div className={row.energyFluxDiv >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                        J: {row.energyFluxDiv >= 0 ? '+' : ''}{row.energyFluxDiv.toFixed(3)}
                      </div>
                      <div className={Math.abs(row.syntheticPressurePi) >= 0.4 ? 'text-amber-300' : 'text-[#8ea6b5]'}>
                        Π: {row.syntheticPressurePi >= 0 ? '+' : ''}{row.syntheticPressurePi.toFixed(3)}
                      </div>
                    </td>
                    <td className="py-3 pr-4">
                      <div className="text-[11px] text-[#edf4f7]">
                        <span className="text-[#4fd1b5]">{(row.micro20sProbs[0] * 100).toFixed(0)}%</span> /{' '}
                        <span className="text-[#8ea6b5]">{(row.micro20sProbs[1] * 100).toFixed(0)}%</span> /{' '}
                        <span className="text-rose-400">{(row.micro20sProbs[2] * 100).toFixed(0)}%</span>
                      </div>
                      <div className="mt-1 flex h-1.5 w-32 overflow-hidden rounded bg-[#132433]">
                        <div style={{ width: `${row.micro20sProbs[0] * 100}%` }} className="bg-[#4fd1b5]" />
                        <div style={{ width: `${row.micro20sProbs[1] * 100}%` }} className="bg-[#516d7e]" />
                        <div style={{ width: `${row.micro20sProbs[2] * 100}%` }} className="bg-rose-400" />
                      </div>
                    </td>
                    <td className="py-3 pr-4">
                      <div className="text-[11px] text-[#edf4f7]">
                        <span className="text-[#4fd1b5]">{(row.macro4hProbs[0] * 100).toFixed(0)}%</span> /{' '}
                        <span className="text-[#8ea6b5]">{(row.macro4hProbs[1] * 100).toFixed(0)}%</span> /{' '}
                        <span className="text-rose-400">{(row.macro4hProbs[2] * 100).toFixed(0)}%</span>
                      </div>
                      <div className="mt-1 flex h-1.5 w-32 overflow-hidden rounded bg-[#132433]">
                        <div style={{ width: `${row.macro4hProbs[0] * 100}%` }} className="bg-[#4fd1b5]" />
                        <div style={{ width: `${row.macro4hProbs[1] * 100}%` }} className="bg-[#516d7e]" />
                        <div style={{ width: `${row.macro4hProbs[2] * 100}%` }} className="bg-rose-400" />
                      </div>
                    </td>
                    <td className="py-3 pr-4 text-right text-[11px]">
                      {row.maturedCount < tf.ablationSummary.warmupTarget ? (
                        <span className="text-[#6f8a9c]">
                          Brier {row.brierM1.toFixed(2)}/{row.brierM2.toFixed(2)}/{row.brierM3.toFixed(2)}
                        </span>
                      ) : (
                        <span className="text-[#edf4f7]">
                          {row.bssM1FlowOnly.toFixed(2)} / {row.bssM2FlowPlusSynth.toFixed(2)} / {row.bssM3FullThermoSolar.toFixed(2)}
                        </span>
                      )}
                    </td>
                    <td className="py-3 pr-4 text-right text-[11px]">
                      <span className={Math.abs(row.activeSolarCouplingGamma) < 0.005 ? 'text-[#6f8a9c]' : 'text-[#e5be67]'}>
                        {row.activeSolarCouplingGamma.toFixed(4)}
                      </span>
                    </td>
                    <td className="py-3 text-right">
                      <span className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[10px] font-semibold ${badge.tone}`}>
                        {row.phantomShieldVeto ? (
                          <ShieldAlert className="h-3 w-3" />
                        ) : (
                          <ShieldCheck className="h-3 w-3" />
                        )}
                        {badge.text}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* Cross-Asset Fluid Basins & Directed Rotation Matrix */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-7">
          <div className="flex items-center justify-between border-b border-[#1a2f40] pb-3">
            <h2 className="text-sm font-semibold text-[#edf4f7]">
              5-Basin Compressible Fluid Reservoirs (ρ_i)
            </h2>
            <span className="font-mono text-[11px] text-[#8ea6b5]">LIVE YAHOO + KRAKEN/COINBASE WS</span>
          </div>
          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
            {tf.basins.map((basin) => (
              <div key={basin.basin} className="rounded border border-[#172b3b] bg-[#061119] p-3.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-[#edf4f7]">{basin.label}</span>
                  <span className={`font-mono tabular-nums ${basin.avgChangePct >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}`}>
                    {basin.avgChangePct >= 0 ? '+' : ''}{basin.avgChangePct.toFixed(2)}%
                  </span>
                </div>
                <div className="mt-1.5 flex items-center justify-between font-mono text-[11px] text-[#8ea6b5]">
                  <span>ρ = {basin.energyDensityRho.toFixed(3)}</span>
                  <span>∇·J = {basin.netFluxDiv >= 0 ? '+' : ''}{basin.netFluxDiv.toFixed(3)}</span>
                </div>
                <div className="mt-2 space-y-1 border-t border-[#122433] pt-2 font-mono text-[11px] tabular-nums">
                  {basin.instruments.map((inst) => (
                    <div key={inst.symbol} className="flex items-center justify-between">
                      <span className="text-[#a9bfcd]">{inst.symbol}</span>
                      <div className="flex items-center gap-2">
                        <span className="text-[#edf4f7]">{formatPrice(inst.symbol, inst.price)}</span>
                        <span className={inst.changePct >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                          {inst.changePct >= 0 ? '+' : ''}{inst.changePct.toFixed(2)}%
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Directed Capital Rotation + Kraken Perpetuals Hollow-Pump Monitor */}
        <div className="space-y-6 xl:col-span-5">
          <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
            <h2 className="border-b border-[#1a2f40] pb-3 text-sm font-semibold text-[#edf4f7]">
              Directed Transfer Momentum (J_i→j)
            </h2>
            <div className="mt-3 space-y-3">
              {tf.crossFlows.map((flow) => {
                const pct = Math.min(100, Math.abs(flow.flowRateJ) * 100);
                const forward = flow.flowRateJ >= 0;
                return (
                  <div key={`${flow.from}-${flow.to}`} className="rounded border border-[#172b3b] bg-[#061119] p-3 text-xs">
                    <div className="flex items-center justify-between font-mono">
                      <span className="flex items-center gap-1.5 text-[#edf4f7]">
                        {flow.from} <ArrowRight className="h-3 w-3 text-[#6f8a9c]" /> {flow.to}
                      </span>
                      <span className={forward ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                        {forward ? '+' : ''}{flow.flowRateJ.toFixed(3)}
                      </span>
                    </div>
                    <div className="mt-1 text-[11px] text-[#8ea6b5]">{flow.label}</div>
                    <div className="mt-2 h-1.5 w-full overflow-hidden rounded bg-[#132433]">
                      <div
                        style={{ width: `${pct}%` }}
                        className={forward ? 'h-full bg-[#4fd1b5]' : 'h-full bg-rose-400'}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
            <div className="flex items-center justify-between border-b border-[#1a2f40] pb-3">
              <h2 className="text-sm font-semibold text-[#edf4f7]">Kraken Futures Perp vs Spot CVD</h2>
              <span className="font-mono text-[11px] text-[#e5be67]">HOLLOW-PUMP GAUGE</span>
            </div>
            {tf.perpTelemetry.length === 0 ? (
              <div className="py-6 text-center text-xs text-[#8ea6b5]">
                Syncing live Kraken Futures perpetual OI &amp; funding rates...
              </div>
            ) : (
              <div className="mt-3 space-y-2.5 font-mono text-[11px] tabular-nums">
                {tf.perpTelemetry.map((p) => (
                  <div key={p.symbol} className="rounded border border-[#172b3b] bg-[#061119] p-3">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-[#edf4f7]">
                        {p.symbol} <span className="text-[#6f8a9c]">({p.spotSymbol})</span>
                      </span>
                      <span className="text-[#edf4f7]">${p.markPrice.toLocaleString()}</span>
                    </div>
                    <div className="mt-1.5 grid grid-cols-3 gap-2 text-[#8ea6b5]">
                      <div>OI: {p.openInterest.toLocaleString()} ({p.oiDeltaPct >= 0 ? '+' : ''}{p.oiDeltaPct}%)</div>
                      <div>Fund 8h: {p.fundingRateBps >= 0 ? '+' : ''}{p.fundingRateBps} bps</div>
                      <div>Spot CVD: {p.spotCvdNorm >= 0 ? '+' : ''}{p.spotCvdNorm.toFixed(2)}</div>
                    </div>
                    <div className="mt-1 flex items-center justify-between border-t border-[#122433] pt-1.5 text-[10px]">
                      <span>LOB Churn: {p.cancelToFillRatio}x · Spoof Torque: {p.spoofTorque.toFixed(3)}</span>
                      <span className={Math.abs(p.hollowLeverageScore) >= 0.45 ? 'text-rose-300' : 'text-[#4fd1b5]'}>
                        Hollow OI: {p.hollowLeverageScore.toFixed(3)}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Gary Leckey Fluid-Wave Crypto Substrate, Liquid Aluminium Exchange Interference & Cycle Highs/Lows */}
      {fwf && (
        <section className="rounded-lg border border-[#1a3a4f] bg-[#0b1823] p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                Gary Leckey Fluid-Wave Crypto Substrate &amp; Historical Cycle Forensics
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Navier-Stokes crypto Reynolds turbulence, 4-venue Liquid Aluminium cymatics (174–528 Hz), live SQLite cycle highs/lows, and 5m→7d calibrated horizons.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
              <span className="rounded border border-[#4fd1b5]/30 bg-[#0d272b] px-2.5 py-0.5 text-[#4fd1b5]">
                Re {fwf.summary?.crypto_reynolds?.toFixed(2) ?? '—'} · {fwf.summary?.fluid_regime ?? '—'}
              </span>
              <span className="rounded border border-[#e5be67]/30 bg-[#211c11] px-2.5 py-0.5 text-[#e5be67]">
                {fwf.summary?.cymatic_pattern ?? '—'} (Coh {fwf.summary?.aluminium_coherence?.toFixed(3) ?? '—'})
              </span>
            </div>
          </div>

          {/* 4-Venue Liquid Aluminium Exchange Wave Layers */}
          {fwf.wave_dynamics?.liquid_aluminium_exchange_layers &&
            fwf.wave_dynamics.liquid_aluminium_exchange_layers.length > 0 && (
              <div>
                <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[#e5be67]">
                  4-Venue Liquid Aluminium Exchange Interference Field
                </div>
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  {fwf.wave_dynamics.liquid_aluminium_exchange_layers.map((layer) => (
                    <div
                      key={layer.exchange}
                      className="rounded border border-[#162d3e] bg-[#07131d] p-3 font-mono text-[11px]"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold uppercase text-[#edf4f7]">{layer.exchange}</span>
                        <span className="text-[#4fd1b5]">{layer.effective_hz.toFixed(1)} Hz</span>
                      </div>
                      <div className="mt-1.5 flex items-center justify-between text-[#8ea6b5]">
                        <span>Base {layer.base_hz.toFixed(0)}Hz · φ {layer.phase_deg.toFixed(1)}°</span>
                        <span className="text-[#e5be67]">E={layer.wave_energy.toFixed(1)}</span>
                      </div>
                      <div className="mt-1 text-[10px] text-[#6f8a9c]">
                        Amp {layer.amplitude.toFixed(3)} · Press {layer.venue_pressure.toFixed(3)} · {layer.instruments.toLocaleString()} inst
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

          {/* SQLite Crypto Cycle Highs/Lows & Multi-Horizon Future Calibration */}
          <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
            {fwf.crypto_cycle_highs_lows_and_markers?.symbols && (
              <div className="overflow-x-auto xl:col-span-8">
                <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[#4fd1b5]">
                  Live SQLite Crypto Cycle Highs, Lows &amp; Swing Markers ({fwf.crypto_cycle_highs_lows_and_markers.symbols_mapped ?? 0} Assets)
                </div>
                <table className="w-full min-w-[600px] border-collapse text-left font-mono text-[11px] tabular-nums">
                  <thead>
                    <tr className="border-b border-[#1a2f40] text-[#6f8a9c]">
                      <th className="py-1.5 pr-3">Symbol</th>
                      <th className="py-1.5 pr-3 text-right">Live</th>
                      <th className="py-1.5 pr-3 text-right">Cycle Low → High</th>
                      <th className="py-1.5 pr-3 text-right">Range Pos</th>
                      <th className="py-1.5 pr-3 text-right">DD High</th>
                      <th className="py-1.5 pr-3">Wave / FFT</th>
                      <th className="py-1.5 text-right">Swings</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#132433]">
                    {Object.values(fwf.crypto_cycle_highs_lows_and_markers.symbols).map((row) => (
                      <tr key={row.symbol} className="hover:bg-[#0f202e]/60">
                        <td className="py-1.5 pr-3 font-semibold text-[#edf4f7]">{row.symbol}</td>
                        <td className="py-1.5 pr-3 text-right text-[#edf4f7]">
                          ${row.current_price >= 100 ? row.current_price.toLocaleString(undefined, { maximumFractionDigits: 2 }) : row.current_price.toFixed(4)}
                        </td>
                        <td className="py-1.5 pr-3 text-right text-[#8ea6b5]">
                          ${row.cycle_low >= 100 ? row.cycle_low.toLocaleString(undefined, { maximumFractionDigits: 0 }) : row.cycle_low.toFixed(3)} → $
                          {row.cycle_high >= 100 ? row.cycle_high.toLocaleString(undefined, { maximumFractionDigits: 0 }) : row.cycle_high.toFixed(3)}
                        </td>
                        <td className="py-1.5 pr-3 text-right text-[#4fd1b5]">
                          {(row.position_in_cycle_range * 100).toFixed(1)}%
                        </td>
                        <td className="py-1.5 pr-3 text-right text-amber-300">
                          {row.drawdown_from_high_pct.toFixed(2)}%
                        </td>
                        <td className="py-1.5 pr-3 text-[#e5be67]">
                          {row.wave_state} ({row.dominant_fft_cycle_hours.toFixed(0)}h)
                        </td>
                        <td className="py-1.5 text-right text-[#cfe0e8]">{row.swing_marker_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {fwf.future_calibration?.multi_horizon_calibration && (
              <div className="xl:col-span-4">
                <div className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-[#e5be67]">
                  Multi-Horizon Future Calibration (5m → 7d)
                </div>
                <div className="space-y-1.5">
                  {Object.entries(fwf.future_calibration.multi_horizon_calibration).map(([horizon, cal]) => (
                    <div
                      key={horizon}
                      className="flex items-center justify-between gap-2 rounded border border-[#162d3e] bg-[#07131d] px-3 py-1.5 font-mono text-[11px]"
                    >
                      <span className="font-semibold text-[#edf4f7]">{horizon}</span>
                      <span className={cal.calibrated_directional_bias >= 0 ? 'text-[#4fd1b5]' : 'text-rose-300'}>
                        {cal.calibrated_directional_bias >= 0 ? '+' : ''}
                        {cal.calibrated_directional_bias.toFixed(4)}
                      </span>
                      <span className="text-[#8ea6b5]">±{cal.expected_volatility_band_pct.toFixed(2)}%</span>
                      <span className="truncate text-[10px] text-[#e5be67]">
                        {cal.recommended_posture.replace(/_/g, ' ')}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </section>
      )}

      {/* Append-Only SHA-256 Hash Chain Audit Ledger */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1a2f40] pb-3">
          <div>
            <h2 className="text-sm font-semibold text-[#edf4f7]">
              Append-Only SHA-256 Thermodynamic Forecast Chain
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Tamper-evident hash chain ({tf.ablationSummary.chainLength} records) binding M1/M2/M3 climatological Brier skill and solar coupling γ_T to every forecast tick.
            </p>
          </div>
          <div className="font-mono text-[11px] text-[#4fd1b5]">
            HEAD: {tf.ablationSummary.chainHeadSha256.slice(0, 16)}…
          </div>
        </div>

        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[920px] border-collapse text-left font-mono text-[11px] tabular-nums">
            <thead>
              <tr className="border-b border-[#1a2f40] text-[#6f8a9c]">
                <th className="py-2 pr-3 font-medium">UTC</th>
                <th className="py-2 pr-3 font-medium">Asset</th>
                <th className="py-2 pr-3 text-right font-medium">∇·J / Π / T</th>
                <th className="py-2 pr-3 text-right font-medium">Micro 20s (↑/=/↓)</th>
                <th className="py-2 pr-3 text-right font-medium">BSS (M1/M2/M3)</th>
                <th className="py-2 pr-3 font-medium">Regime</th>
                <th className="py-2 pr-3 font-medium">SHA-256 Chain</th>
                <th className="py-2 text-right font-medium">Proof</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433]">
              {tf.ledger.slice(0, 12).map((rec) => (
                <tr key={rec.recordSha256} className="hover:bg-[#0f202e]/60">
                  <td className="py-2 pr-3 text-[#8ea6b5]">
                    {new Date(rec.timestampUtc * 1000).toLocaleTimeString('en-GB', { hour12: false })}
                  </td>
                  <td className="py-2 pr-3 font-semibold text-[#edf4f7]">{rec.asset}</td>
                  <td className="py-2 pr-3 text-right text-[#a9bfcd]">
                    {rec.energyFluxDiv.toFixed(2)} / {rec.syntheticPressurePi.toFixed(2)} / {rec.solarTempT.toFixed(2)}
                  </td>
                  <td className="py-2 pr-3 text-right text-[#edf4f7]">
                    {(rec.micro20sProbs[0] * 100).toFixed(0)}/{(rec.micro20sProbs[1] * 100).toFixed(0)}/{(rec.micro20sProbs[2] * 100).toFixed(0)}%
                  </td>
                  <td className="py-2 pr-3 text-right text-[#4fd1b5]">
                    {rec.bssM1FlowOnly.toFixed(2)} / {rec.bssM2FlowPlusSynth.toFixed(2)} / {rec.bssM3FullThermoSolar.toFixed(2)}
                  </td>
                  <td className="py-2 pr-3 text-[#e5be67]">{rec.regimeDiagnosis}</td>
                  <td className="py-2 pr-3 text-[#6f8a9c]">
                    {rec.prevRecordSha256.slice(0, 8)} → <span className="text-[#4fd1b5]">{rec.recordSha256.slice(0, 10)}</span>
                  </td>
                  <td className="py-2 text-right">
                    <button
                      type="button"
                      onClick={() => void handleCopyRecord(rec)}
                      className="inline-flex items-center gap-1 rounded border border-[#243d50] bg-[#061119] px-2 py-0.5 text-[10px] text-[#edf4f7] hover:border-[#4fd1b5]"
                    >
                      {copiedHash === rec.recordSha256 ? (
                        <>
                          <Check className="h-3 w-3 text-[#4fd1b5]" />
                          Copied
                        </>
                      ) : (
                        <>
                          <Copy className="h-3 w-3" />
                          JSON
                        </>
                      )}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
