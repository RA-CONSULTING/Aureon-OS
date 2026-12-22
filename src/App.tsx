import { useCallback, useEffect, useState } from 'react';
import {
  Activity,
  BookOpen,
  Brain,
  Building2,
  CandlestickChart,
  Compass,
  Cpu,
  FolderKanban,
  GitBranch,
  Network,
  Orbit,
  Play,
  Radar,
  Rocket,
  Satellite,
  Square,
  Waves,
} from 'lucide-react';
import type { OrganismSnapshot } from './types';
import { COMPANY_METADATA } from './companyMetadata';
import { useFrontierFullCoverage } from './hooks/useFrontierFullCoverage';
import { DataEncyclopediaDiagnosticsView } from './components/DataEncyclopediaDiagnosticsView';
import { TabLiveDiagnosticsPanel } from './components/TabLiveDiagnosticsPanel';
import { SolarHarmonicsAurisView } from './components/SolarHarmonicsAurisView';
import { OrganismPulseView } from './components/OrganismPulseView';
import { GlobalEnergyRadarView } from './components/GlobalEnergyRadarView';
import { ThermoFluidObservatoryView } from './components/ThermoFluidObservatoryView';
import { GrandUnifiedMeshView } from './components/GrandUnifiedMeshView';
import { MasterLauncherView } from './components/MasterLauncherView';
import { TradingOrcaView } from './components/TradingOrcaView';
import { QueenMindView } from './components/QueenMindView';
import { NeuralBrainwaveObservatoryView } from './components/NeuralBrainwaveObservatoryView';
import { FrontierGoalsEmotionView } from './components/FrontierGoalsEmotionView';
import { SystemHubView } from './components/SystemHubView';
import { OperationsDocsView } from './components/OperationsDocsView';
import { CompanyCredentialsView } from './components/CompanyCredentialsView';

type ViewId =
  | 'observatory'
  | 'encyclopedia'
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

const NAV_ITEMS: Array<{ id: ViewId; label: string; icon: typeof Activity; badge?: string }> = [
  { id: 'observatory', label: 'Solar, Harmonics & Auris 7B', icon: Orbit, badge: '7B LIVE' },
  { id: 'radar', label: 'Global Energy Radar', icon: Radar },
  { id: 'encyclopedia', label: 'Encyclopedia & 100% Audit', icon: BookOpen, badge: '100%' },
  { id: 'thermo', label: 'Thermo-Fluid Observatory', icon: Waves },
  { id: 'mesh', label: 'Grand Unified Mesh', icon: Cpu },
  { id: 'neural', label: 'Neural & Brainwaves', icon: GitBranch },
  { id: 'goals', label: 'Emotional, Goals & Guide', icon: Compass },
  { id: 'pulse', label: 'Organism Pulse', icon: Activity },
  { id: 'launcher', label: 'Master Launcher', icon: Rocket },
  { id: 'trading', label: 'Aureon Fusion Trading Console', icon: CandlestickChart, badge: 'FUSION' },
  { id: 'mind', label: 'Queen & HNC Mind', icon: Brain },
  { id: 'hub', label: 'System Hub', icon: Network },
  { id: 'ops', label: 'Operations & Docs', icon: FolderKanban },
  { id: 'company', label: 'Company & Governance', icon: Building2 },
];

export default function App() {
  const [view, setView] = useState<ViewId>('observatory');
  const [snapshot, setSnapshot] = useState<OrganismSnapshot | null>(null);
  const [sseConnected, setSseConnected] = useState(false);
  const [busy, setBusy] = useState(false);
  const [gmpQuotaExceeded, setGmpQuotaExceeded] = useState(false);
  const {
    data: fullCoverage,
    loading: coverageLoading,
    lastFetchedAt: coverageFetchedAt,
    refresh: refreshCoverage,
  } = useFrontierFullCoverage(15000);

  useEffect(() => {
    const onQuota = () => setGmpQuotaExceeded(true);
    window.addEventListener('gmp-quota-exceeded', onQuota);
    return () => window.removeEventListener('gmp-quota-exceeded', onQuota);
  }, []);

  const fetchState = useCallback(async () => {
    try {
      const res = await fetch('/api/organism/state');
      if (res.ok) {
        setSnapshot(await res.json());
      }
    } catch {
      // retry on next stream tick
    }
  }, []);

  useEffect(() => {
    void fetchState();
    const es = new EventSource('/api/organism/stream');
    es.onopen = () => {
      setSseConnected(true);
    };
    es.onmessage = (event) => {
      setSseConnected(true);
      try {
        const parsed: OrganismSnapshot = JSON.parse(event.data);
        setSnapshot(parsed);
      } catch {
        // ignore malformed chunk
      }
    };
    es.onerror = () => {
      setSseConnected(false);
      // EventSource automatically reconnects
    };
    return () => {
      es.close();
      setSseConnected(false);
    };
  }, [fetchState]);

  async function handleLaunch(mode: 'full-paper' | 'guarded') {
    setBusy(true);
    try {
      const res = await fetch('/api/launcher/launch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mode }),
      });
      if (res.ok) setSnapshot(await res.json());
    } finally {
      setBusy(false);
    }
  }

  async function handleStop() {
    setBusy(true);
    try {
      const res = await fetch('/api/launcher/stop', { method: 'POST' });
      if (res.ok) setSnapshot(await res.json());
    } finally {
      setBusy(false);
    }
  }

  async function handleToggleComponent(name: string) {
    const res = await fetch('/api/launcher/component/toggle', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    });
    if (res.ok) {
      const data = await res.json();
      if (data.snapshot) setSnapshot(data.snapshot);
    }
  }

  async function handleToggleMultiverse(enabled: boolean) {
    const res = await fetch('/api/brain/multiverse', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
    });
    if (res.ok) setSnapshot(await res.json());
  }

  async function handlePlacePaperOrder(payload: {
    exchange: 'Kraken' | 'Binance' | 'Alpaca' | 'Capital';
    symbol: string;
    side: 'LONG' | 'SHORT';
    qty: number;
  }) {
    const res = await fetch('/api/paper/orders', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      const data = await res.json();
      if (data.snapshot) setSnapshot(data.snapshot);
    }
  }

  async function handleClosePosition(id: string) {
    const res = await fetch(`/api/paper/positions/${encodeURIComponent(id)}`, { method: 'DELETE' });
    if (res.ok) {
      const data = await res.json();
      if (data.snapshot) setSnapshot(data.snapshot);
    }
  }

  async function handleRefreshWhaleProofs() {
    const res = await fetch('/api/orca/refresh-proof', { method: 'POST' });
    if (res.ok) {
      setSnapshot(await res.json());
    }
  }

  async function handleRefreshRadar() {
    const res = await fetch('/api/radar/refresh', { method: 'POST' });
    if (res.ok) {
      setSnapshot(await res.json());
    }
  }

  async function handleRefreshThermoFluid() {
    const res = await fetch('/api/thermo-fluid/refresh', { method: 'POST' });
    if (res.ok) {
      await fetchState();
    }
  }

  async function handleRunMetacognitiveAudit() {
    const res = await fetch('/api/metacognition/self-test', { method: 'POST' });
    if (res.ok) {
      const data = await res.json();
      if (data.snapshot) setSnapshot(data.snapshot);
    }
  }

  async function handleToggleAdapter(id: string) {
    const res = await fetch('/api/grand-unified/adapter/toggle', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id }),
    });
    if (res.ok) {
      const data = await res.json();
      if (data.snapshot) setSnapshot(data.snapshot);
    }
  }

  async function handleRefreshAllTelemetry() {
    const res = await fetch('/api/telemetry/refresh-all', { method: 'POST' });
    if (res.ok) {
      const data = await res.json();
      if (data.snapshot) setSnapshot(data.snapshot);
    }
  }

  const currentNav = NAV_ITEMS.find((n) => n.id === view) ?? NAV_ITEMS[0];
  const audSum = fullCoverage?.global_data_feed_audit?.summary;
  const encSum = fullCoverage?.data_packet_encyclopedia?.summary;
  const fwSum = fullCoverage?.fluid_wave_cycle_forensics?.summary;
  const epSum = fullCoverage?.global_energy_prediction_engine?.summary;
  const emoLayers = fullCoverage?.emotional_ingestion_summary?.data_ingestion_awareness ?? [];
  const emoFreshCount = emoLayers.filter((l) => l.fresh).length;
  const kpParity = fullCoverage?.unified_kp_parity ?? null;
  const resSolar = fullCoverage?.research_solar_telemetry ?? null;
  const auris7b = fullCoverage?.dr_auris_7b_state ?? null;
  const tandem = fullCoverage?.tandem_cognitive_nexus ?? null;
  const g5Verdict = resSolar?.hnc_gate_g5?.verdict ?? null;
  const throneOpen = Boolean(auris7b?.throne_state?.gate_open);
  const wsConnectedCount = snapshot?.grandUnified.wsMesh.connectedStreams ?? 0;
  const wsTotalCount = snapshot?.grandUnified.wsMesh.totalStreams ?? 4;
  const wsMeanLatency = snapshot?.networkIntegrity.meanWsLatencyMs ?? null;
  const layersOperationalCount =
    snapshot?.metacognition.layerMatrix.filter((l) => l.status === 'OPERATIONAL_100').length ?? 0;

  return (
    <div data-aureon-glass="true" className="relative flex min-h-screen text-[#edf4f7]">
      <div className="aureon-ambient-backdrop" aria-hidden="true" />
      {/* Frosted Brand Glass Workspace Sidebar */}
      <aside className="aureon-glass-sidebar relative z-20 hidden w-[292px] shrink-0 flex-col lg:flex">
        <div aria-hidden="true" className="aureon-specular-gold pointer-events-none absolute inset-x-0 top-0 h-px" />
        <div className="flex h-16 items-center justify-between border-b border-[#24435a]/45 px-5">
          <div className="flex items-center gap-2.5">
            <img
              src={COMPANY_METADATA.brandAssets.phiSealUrl}
              alt="Aureon"
              className="h-7 w-7 rounded-lg ring-1 ring-[#e5be67]/50 shadow-[0_0_16px_rgba(229,190,103,0.22)]"
            />
            <div>
              <div className="text-sm font-bold tracking-tight text-[#edf4f7]">Aureon OS</div>
              <div className="font-mono text-[9px] tracking-wider text-[#8ea6b5]">ZORZA LIQUID GLASS</div>
            </div>
          </div>
          <span className="aureon-glass-pill rounded-full border-[#e5be67]/40 px-2 py-0.5 font-mono text-[10px] font-semibold text-[#e5be67]">
            v2.3 GLASS
          </span>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto p-3.5" aria-label="Primary Workspace">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = view === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setView(item.id)}
                className={`flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-sm font-medium transition ${
                  active
                    ? 'aureon-glass-nav-active text-[#edf4f7]'
                    : 'border border-transparent text-[#8ea6b5] hover:border-[#24435a]/50 hover:bg-[#0d2233]/55 hover:text-[#edf4f7]'
                }`}
              >
                <span className="flex min-w-0 items-center gap-2.5">
                  <Icon className={`h-4 w-4 shrink-0 ${active ? 'text-[#e5be67]' : 'text-[#6f8a9c]'}`} />
                  <span className="truncate">{item.label}</span>
                </span>
                {item.badge && (
                  <span
                    className={`shrink-0 rounded-full px-1.5 py-0.5 font-mono text-[9px] font-bold ${
                      item.id === 'trading' || item.id === 'observatory'
                        ? 'border border-[#e5be67]/40 bg-[#e5be67]/15 text-[#e5be67]'
                        : 'border border-emerald-400/30 bg-emerald-500/15 text-[#4fd1b5]'
                    }`}
                  >
                    {item.id === 'encyclopedia' && audSum?.coverage_ratio != null
                      ? `${(audSum.coverage_ratio * 100).toFixed(0)}%`
                      : item.badge}
                  </span>
                )}
              </button>
            );
          })}
          <a
            href="/app/bridge"
            className="mt-2 flex w-full items-center justify-between gap-2 rounded-xl border border-[#e5be67]/40 bg-[#e5be67]/10 px-3 py-2 text-left text-sm font-semibold text-[#e5be67] transition hover:border-[#4fd1b5]/60 hover:bg-[#4fd1b5]/15 hover:text-[#edf4f7]"
          >
            <span className="flex min-w-0 items-center gap-2.5">
              <Satellite className="h-4 w-4 shrink-0 text-[#4fd1b5]" />
              <span className="truncate">Launch Ship Bridge v2.3</span>
            </span>
            <span className="shrink-0 rounded-full border border-[#4fd1b5]/40 bg-[#4fd1b5]/15 px-1.5 py-0.5 font-mono text-[9px] font-bold text-[#4fd1b5]">
              3D BRIDGE
            </span>
          </a>
        </nav>

        <div className="border-t border-[#24435a]/45 bg-[#05101b]/70 p-4 text-xs text-[#8ea6b5] backdrop-blur-md">
          <div className="flex items-center justify-between">
            <span>Organism</span>
            <span className={snapshot?.organismActive ? 'font-mono text-[#4fd1b5]' : 'font-mono text-amber-400'}>
              {snapshot?.organismActive ? 'ACTIVE' : 'HALTED'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>Kp (1m / GFZ)</span>
            <span className="text-[#e5be67]">
              {kpParity?.canonical_noaa_kp != null
                ? `${kpParity.canonical_noaa_kp.toFixed(2)} / ${kpParity.canonical_gfz_kp != null ? kpParity.canonical_gfz_kp.toFixed(2) : '—'}${g5Verdict ? ` · G5 ${g5Verdict}` : ''}`
                : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>Dr. Auris 7B</span>
            <span className={throneOpen ? 'text-[#4fd1b5]' : 'text-amber-400'}>
              {auris7b?.throne_state
                ? `${throneOpen ? 'OPEN' : 'GATE'} · ${auris7b.throne_state.advisory ?? '—'} · ${auris7b.cited_source_ids?.length ?? 0}/5`
                : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>Tandem Nexus</span>
            <span className="text-sky-300">
              {tandem
                ? `${tandem.active_organs_count ?? 0}/${tandem.total_organs_evaluated ?? 28} · R=${(tandem.kuramoto_r ?? 0).toFixed(3)}`
                : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>Feed Audit</span>
            <span className="text-[#4fd1b5]">
              {audSum ? `${audSum.live_feeds}/${audSum.total_feeds_audited} (${((audSum.coverage_ratio ?? 0) * 100).toFixed(0)}%)` : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>Encyclopedia</span>
            <span className="text-[#e5be67]">
              {encSum ? `${encSum.live_data_packets}/${encSum.total_data_packets_cataloged} · R=${(encSum.kuramoto_phase_coherence_R ?? 0).toFixed(3)}` : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>Fed Liq / VIX</span>
            <span className="text-[#edf4f7]">
              {encSum?.fed_net_liquidity_trillion_usd != null
                ? `$${encSum.fed_net_liquidity_trillion_usd.toFixed(2)}T · ${fullCoverage?.global_financial_state?.vix?.toFixed(1) ?? '—'}`
                : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>Coherence Γ</span>
            <span className="text-[#4fd1b5]">
              {snapshot ? snapshot.brain.coherence.toFixed(4) : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>HNC Gears</span>
            <span className={snapshot?.hncGears.allGearsLocked ? 'text-[#4fd1b5]' : 'text-amber-400'}>
              {snapshot
                ? `${snapshot.hncGears.gears.filter((g) => g.status === 'ENGAGED_LOCKED').length}/8 LOCKED`
                : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>WS &amp; SSE</span>
            <span className={wsConnectedCount === wsTotalCount && sseConnected ? 'text-[#4fd1b5]' : 'text-amber-400'}>
              {snapshot
                ? `${wsConnectedCount}/${wsTotalCount} WS${wsMeanLatency != null ? ` (${wsMeanLatency}ms)` : ''} · ${sseConnected ? 'SSE' : 'POLL'}`
                : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>Fluid-Wave</span>
            <span className="text-[#4fd1b5]">
              {fwSum ? `Re ${fwSum.crypto_reynolds?.toFixed(0) ?? '—'} · ${fwSum.cymatic_pattern ?? '—'}` : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>Energy Brier</span>
            <span className="text-[#e5be67]">
              {epSum?.recalibrated_brier_score != null
                ? `${epSum.recalibrated_brier_score.toFixed(4)} (${(epSum.cumulative_reward_score ?? 0) >= 0 ? '+' : ''}${(epSum.cumulative_reward_score ?? 0).toFixed(0)})`
                : '—'}
            </span>
          </div>
          <div className="mt-1.5 flex items-center justify-between font-mono tabular-nums">
            <span>Integrity</span>
            <span className={snapshot?.metacognition.overallIntegrityPct === 100 ? 'text-[#4fd1b5]' : 'text-amber-400'}>
              {snapshot ? `${snapshot.metacognition.overallIntegrityPct}% (${layersOperationalCount}/12)` : '—'}
            </span>
          </div>
          <button
            type="button"
            onClick={() => setView('company')}
            className="mt-3 block w-full border-t border-[#24435a]/45 pt-3 text-left transition hover:text-[#edf4f7]"
          >
            <div className="font-semibold text-[#e5be67]">{COMPANY_METADATA.tradingName}</div>
            <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
              {COMPANY_METADATA.registeredName}
            </div>
            <div className="mt-0.5 font-mono text-[10px] text-[#6f8a9c]">
              Co. {COMPANY_METADATA.companyNumber} · Belfast, UK · Innovate NI Silver
            </div>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="relative z-10 flex min-w-0 flex-1 flex-col">
        {gmpQuotaExceeded && (
          <div className="sticky top-0 z-50 border-b border-amber-200 bg-amber-50 px-4 py-2.5 text-center text-xs text-amber-900 shadow-sm md:text-sm">
            <span>
              Google Maps Platform quota reached. If you are the app owner, visit{' '}
              <a
                href="https://developers.google.com/maps/ai/ai-studio?utm_campaign=gmp_mcp_codeassist_v1_aistudio#quota_exceeded_errors"
                target="_blank"
                rel="noopener noreferrer"
                className="font-semibold text-amber-950 underline hover:text-amber-800"
              >
                maps developer site
              </a>{' '}
              for instructions to update your account.
            </span>
          </div>
        )}
        {/* Sticky Frosted Brand Glass Top Bar */}
        <header className="aureon-glass-topbar sticky top-0 z-30 flex h-16 items-center justify-between gap-4 px-5 sm:px-6">
          <div className="flex items-center gap-2 text-sm whitespace-nowrap shrink-0">
            <img
              src={COMPANY_METADATA.brandAssets.phiSealUrl}
              alt=""
              className="h-5 w-5 rounded ring-1 ring-[#e5be67]/40 lg:hidden"
            />
            <span className="font-semibold text-[#edf4f7] lg:hidden">Aureon OS</span>
            <span className="text-[#6f8a9c] lg:hidden">/</span>
            <span className="hidden text-[#8ea6b5] lg:inline">Aureon OS</span>
            <span className="hidden text-[#536c7d] lg:inline">/</span>
            <span className="font-semibold text-[#edf4f7]">{currentNav.label}</span>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            {kpParity?.available && (
              <button
                type="button"
                onClick={() => setView('observatory')}
                title="Open Solar Observatory, Unified Fractional Kp Parity & Dr. Auris 7B"
                className="aureon-glass-pill hidden items-center gap-1.5 rounded-full border-[#e5be67]/35 px-2.5 py-1 font-mono text-[11px] text-[#e5be67] transition hover:border-[#e5be67] md:inline-flex"
              >
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#e5be67]" />
                Kp {kpParity.canonical_noaa_kp != null ? kpParity.canonical_noaa_kp.toFixed(2) : '—'}
                {kpParity.canonical_noaa_label ? ` (${kpParity.canonical_noaa_label})` : ''}
                {kpParity.canonical_gfz_kp != null ? ` · GFZ ${kpParity.canonical_gfz_kp.toFixed(2)}` : ''}
                {g5Verdict ? ` · G5 ${g5Verdict}` : ''}
              </button>
            )}
            {auris7b?.throne_state && (
              <button
                type="button"
                onClick={() => setView('observatory')}
                title="Dr. Auris Throne <-> Aureon 7B Grounded Status"
                className={`aureon-glass-pill hidden items-center gap-1.5 rounded-full px-2.5 py-1 font-mono text-[11px] transition xl:inline-flex ${
                  throneOpen
                    ? 'border-[#4fd1b5]/40 text-[#4fd1b5] hover:border-[#4fd1b5]'
                    : 'border-amber-400/40 text-amber-300 hover:border-amber-300'
                }`}
              >
                Auris 7B · {auris7b.throne_state.advisory ?? 'SYNC'} ({auris7b.cited_source_ids?.length ?? 0}/5)
              </button>
            )}
            {snapshot && (
              <button
                type="button"
                onClick={() => setView('hub')}
                title="Inspect live WebSocket RTT & SSE transport health in System Hub"
                className={`aureon-glass-pill hidden items-center gap-1.5 rounded-full px-2.5 py-1 font-mono text-[11px] transition 2xl:inline-flex ${
                  wsConnectedCount === wsTotalCount && sseConnected
                    ? 'border-emerald-500/35 text-[#4fd1b5] hover:border-[#4fd1b5]'
                    : 'border-amber-400/35 text-amber-300 hover:border-amber-300'
                }`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    wsConnectedCount === wsTotalCount && sseConnected
                      ? 'animate-pulse bg-[#4fd1b5]'
                      : 'bg-amber-400'
                  }`}
                />
                WS {wsConnectedCount}/{wsTotalCount}
                {wsMeanLatency != null ? ` (${wsMeanLatency}ms)` : ''} · SSE {sseConnected ? 'LIVE' : 'SYNC'}
              </button>
            )}
            {audSum && (
              <button
                type="button"
                onClick={() => setView('encyclopedia')}
                className="aureon-glass-pill hidden items-center gap-1.5 rounded-full border-emerald-500/30 px-2.5 py-1 font-mono text-[11px] text-[#4fd1b5] transition hover:border-[#4fd1b5] 2xl:inline-flex"
              >
                {audSum.live_feeds}/{audSum.total_feeds_audited} Feeds · {emoFreshCount}/{emoLayers.length} Layers
              </button>
            )}
            {snapshot && (
              <span className="hidden font-mono text-xs tabular-nums text-[#8ea6b5] sm:inline whitespace-nowrap">
                {snapshot.metacognition.overallIntegrityPct}% · Cycle #{snapshot.cycle}
              </span>
            )}
            {snapshot?.organismActive ? (
              <button
                type="button"
                disabled={busy}
                onClick={() => void handleStop()}
                className="aureon-glass-btn inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-lg px-3.5 py-2 text-xs font-medium text-[#edf4f7] hover:border-rose-400/60 hover:text-rose-200 disabled:opacity-50"
              >
                <Square className="h-3.5 w-3.5" />
                Stop Organism
              </button>
            ) : (
              <button
                type="button"
                disabled={busy}
                onClick={() => void handleLaunch('full-paper')}
                className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-lg bg-gradient-to-r from-[#e5be67] to-[#f1d187] px-4 py-2 text-xs font-semibold text-[#040d16] shadow-[0_6px_20px_-6px_rgba(229,190,103,0.55)] transition hover:brightness-105 disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5" />
                Launch Full Organism
              </button>
            )}
          </div>
        </header>

        {/* Mobile / Tablet Frosted Glass Navigation Bar */}
        <nav className="aureon-glass-topbar flex gap-1.5 overflow-x-auto px-4 py-2 lg:hidden">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setView(item.id)}
              className={`whitespace-nowrap shrink-0 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                view === item.id
                  ? 'aureon-glass-nav-active text-[#edf4f7]'
                  : 'text-[#8ea6b5] hover:bg-[#0d2233]/60 hover:text-[#edf4f7]'
              }`}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <main className="mx-auto w-full max-w-[1480px] flex-1 p-5 sm:p-6 lg:p-8">
          {view === 'encyclopedia' ? (
            <DataEncyclopediaDiagnosticsView
              coverage={fullCoverage}
              loading={coverageLoading}
              lastFetchedAt={coverageFetchedAt}
              onRefresh={refreshCoverage}
            />
          ) : !snapshot ? (
            <div className="aureon-glass-card p-8 text-sm text-[#8ea6b5]">
              Connecting to Aureon OS Master Launcher stream...
            </div>
          ) : (
            <>
              <TabLiveDiagnosticsPanel
                variant={view}
                coverage={fullCoverage}
                snapshot={snapshot}
                sseConnected={sseConnected}
                onOpenEncyclopedia={() => setView('encyclopedia')}
              />
              {view === 'observatory' && (
                <SolarHarmonicsAurisView
                  snapshot={snapshot}
                  coverage={fullCoverage}
                  onRefreshCoverage={refreshCoverage}
                />
              )}
              {view === 'radar' && (
                <GlobalEnergyRadarView
                  snapshot={snapshot}
                  onRefreshRadar={handleRefreshRadar}
                />
              )}
              {view === 'thermo' && (
                <ThermoFluidObservatoryView
                  snapshot={snapshot}
                  coverage={fullCoverage}
                  onRefreshThermoFluid={handleRefreshThermoFluid}
                />
              )}
              {view === 'mesh' && (
                <GrandUnifiedMeshView
                  snapshot={snapshot}
                  onToggleAdapter={handleToggleAdapter}
                  onRunMetacognitiveAudit={handleRunMetacognitiveAudit}
                  onRefreshAllTelemetry={handleRefreshAllTelemetry}
                />
              )}
              {view === 'neural' && (
                <NeuralBrainwaveObservatoryView
                  snapshot={snapshot}
                  onToggleComponent={handleToggleComponent}
                  onSnapshotUpdate={setSnapshot}
                />
              )}
              {view === 'goals' && (
                <FrontierGoalsEmotionView
                  snapshot={snapshot}
                  onNavigate={setView}
                />
              )}
              {view === 'pulse' && (
                <OrganismPulseView
                  snapshot={snapshot}
                  busy={busy}
                  onLaunch={handleLaunch}
                  onStop={handleStop}
                  onNavigate={setView}
                />
              )}
              {view === 'launcher' && (
                <MasterLauncherView
                  snapshot={snapshot}
                  busy={busy}
                  onLaunch={handleLaunch}
                  onStop={handleStop}
                  onToggleComponent={handleToggleComponent}
                />
              )}
              {view === 'trading' && (
                <TradingOrcaView
                  snapshot={snapshot}
                  coverage={fullCoverage}
                  onPlacePaperOrder={handlePlacePaperOrder}
                  onClosePosition={handleClosePosition}
                  onRefreshWhaleProofs={handleRefreshWhaleProofs}
                />
              )}
              {view === 'mind' && (
                <QueenMindView
                  snapshot={snapshot}
                  coverage={fullCoverage}
                  onToggleMultiverse={handleToggleMultiverse}
                  onRunMetacognitiveAudit={handleRunMetacognitiveAudit}
                  onSnapshotUpdate={setSnapshot}
                  onOpenNeuralObservatory={() => setView('neural')}
                  onOpenObservatory={() => setView('observatory')}
                />
              )}
              {view === 'hub' && (
                <SystemHubView
                  snapshot={snapshot}
                  coverage={fullCoverage}
                  sseConnected={sseConnected}
                  onToggleComponent={handleToggleComponent}
                  onRunMetacognitiveAudit={handleRunMetacognitiveAudit}
                  onSnapshotUpdate={setSnapshot}
                />
              )}
              {view === 'ops' && <OperationsDocsView />}
              {view === 'company' && <CompanyCredentialsView />}
            </>
          )}
        </main>
      </div>
    </div>
  );
}
