import { useState } from 'react';
import {
  Activity,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Cpu,
  Gauge,
  Radio,
  RefreshCw,
  ShieldAlert,
  Waves,
  Zap,
} from 'lucide-react';
import type { BtcHydroPipelineSnapshot } from '../types';

interface BtcHydroPipelinePanelProps {
  hydro: BtcHydroPipelineSnapshot;
}

function shortTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString('en-GB', { hour12: false });
  } catch {
    return iso;
  }
}

export function BtcHydroPipelinePanel({ hydro }: BtcHydroPipelinePanelProps) {
  const [syncing, setSyncing] = useState(false);
  const [executing, setExecuting] = useState(false);
  const [execMessage, setExecMessage] = useState<string | null>(null);

  const {
    signal,
    macroValve,
    filters,
    nexus,
    queen,
    kelly,
    unifiedMarginGate,
    telemetry,
    validation,
  } = hydro;

  const pUpPct = Math.max(0, Math.min(100, signal.pUp20s * 100));
  const pFlatPct = Math.max(0, Math.min(100, signal.pFlat20s * 100));
  const pDownPct = Math.max(0, Math.min(100, 100 - pUpPct - pFlatPct));

  const stages = [
    {
      step: '1',
      name: 'Scanner(528)',
      module: 'btc_hydro_scanner',
      value: hydro.organRunning ? `${hydro.tickCount}s live` : 'PAUSED',
      tone: hydro.organRunning
        ? 'text-[#4fd1b5] border-[#4fd1b5]/35 bg-[#0d2630]'
        : 'text-rose-400 border-rose-500/35 bg-rose-950/30',
    },
    {
      step: '2',
      name: 'ThoughtBus',
      module: hydro.thoughtBusTopic,
      value: telemetry.transport === 'LIVE_WEBSOCKET' ? 'WS STREAM' : telemetry.transport,
      tone: 'text-[#4fd1b5] border-[#1f3b4f] bg-[#081520]',
    },
    {
      step: '3',
      name: 'Obsidian / Phantom',
      module: 'Noise & Calibration',
      value:
        filters.status === 'VETO_PHANTOM'
          ? 'VETO'
          : filters.status === 'CAUTION_POISSON'
            ? '|z|<1.5 NOISE'
            : 'PASS',
      tone:
        filters.status === 'VETO_PHANTOM'
          ? 'text-rose-400 border-rose-500/40 bg-rose-950/30'
          : filters.status === 'CAUTION_POISSON'
            ? 'text-[#e5be67] border-[#e5be67]/40 bg-[#231d12]'
            : 'text-[#4fd1b5] border-[#4fd1b5]/35 bg-[#0d2630]',
    },
    {
      step: '4',
      name: 'Prob. Nexus',
      module: 'Attractor Fusion',
      value: `P=${(nexus.attractorProbUp * 100).toFixed(1)}%`,
      tone:
        nexus.attractorState === 'BULL_ATTRACTOR'
          ? 'text-[#4fd1b5] border-[#4fd1b5]/35 bg-[#0d2630]'
          : nexus.attractorState === 'BEAR_ATTRACTOR'
            ? 'text-rose-400 border-rose-500/35 bg-rose-950/30'
            : 'text-[#e5be67] border-[#1f3b4f] bg-[#081520]',
    },
    {
      step: '5',
      name: 'Queen(963)',
      module: 'TKB + Conscience',
      value: queen.bias,
      tone:
        queen.bias === 'BULLISH'
          ? 'text-[#4fd1b5] border-[#4fd1b5]/35 bg-[#0d2630]'
          : queen.bias === 'BEARISH'
            ? 'text-rose-400 border-rose-500/35 bg-rose-950/30'
            : 'text-[#e5be67] border-[#1f3b4f] bg-[#081520]',
    },
    {
      step: '6',
      name: 'Compound Kelly',
      module: 'Γ_hydro Scaler',
      value: `Γ=${kelly.gammaHydroScale.toFixed(3)}`,
      tone:
        kelly.gammaHydroScale > 0
          ? 'text-[#e5be67] border-[#e5be67]/35 bg-[#231d12]'
          : 'text-[#8ea6b5] border-[#1f3b4f] bg-[#081520]',
    },
    {
      step: '7',
      name: 'Unified Margin',
      module: 'Entry Gate',
      value: unifiedMarginGate.verdict,
      tone:
        unifiedMarginGate.verdict === 'ENTER_LONG'
          ? 'text-[#4fd1b5] border-[#4fd1b5]/50 bg-[#0d2630]'
          : unifiedMarginGate.verdict === 'ENTER_SHORT'
            ? 'text-rose-400 border-rose-500/50 bg-rose-950/30'
            : unifiedMarginGate.verdict === 'VETOED'
              ? 'text-rose-400 border-rose-500/40 bg-rose-950/30'
              : 'text-[#a9bfcd] border-[#1f3b4f] bg-[#081520]',
    },
  ];

  async function handleRefresh() {
    setSyncing(true);
    try {
      await fetch('/api/hydro/refresh', { method: 'POST' });
    } finally {
      setSyncing(false);
    }
  }

  async function handleExecutePaper(side?: 'LONG' | 'SHORT') {
    setExecuting(true);
    setExecMessage(null);
    try {
      const res = await fetch('/api/hydro/execute-paper', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(side ? { side } : {}),
      });
      const body = (await res.json().catch(() => ({}))) as {
        position?: { side: string; qty: number; entryPrice: number };
        message?: string;
      };
      if (!res.ok) {
        setExecMessage(body.message ?? 'Order blocked by safety gate.');
      } else if (body.position) {
        setExecMessage(
          `Paper ${body.position.side} ${body.position.qty} BTC @ $${body.position.entryPrice.toLocaleString()} routed via live quote.`
        );
      }
    } finally {
      setExecuting(false);
    }
  }

  const calBadgeStyle =
    validation.calibrationStatus === 'VALIDATED_LIVE'
      ? 'border-[#4fd1b5]/40 bg-[#0d2730] text-[#4fd1b5]'
      : validation.calibrationStatus === 'DEGRADED_NO_SKILL'
        ? 'border-rose-500/40 bg-rose-950/30 text-rose-300'
        : 'border-[#e5be67]/40 bg-[#231d12] text-[#e5be67]';

  return (
    <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823]">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1a2f40] px-5 py-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="flex items-center gap-2 text-sm font-semibold text-[#edf4f7]">
              <Waves className="h-4 w-4 text-[#4fd1b5]" />
              BTC Hydrodynamic Flow &amp; Live Validated 20-Second Probability Pipeline
            </h2>
            <span className="rounded border border-[#4fd1b5]/35 bg-[#0d2730] px-2 py-0.5 font-mono text-[10px] text-[#4fd1b5]">
              organ/btc_hydro_scanner · 528 Hz
            </span>
            <span className={`rounded border px-2 py-0.5 font-mono text-[10px] ${calBadgeStyle}`}>
              {validation.calibrationStatus === 'WARMING_UP'
                ? `WARMING UP (${hydro.gradedCount}/${hydro.warmupTarget} REAL RECEIPTS)`
                : validation.calibrationStatus.replace(/_/g, ' ')}
            </span>
          </div>
          <p className="mt-0.5 text-xs text-[#8ea6b5]">
            Zero simulation: live Kraken WS v2 + Coinbase WS order book &amp; trades + mempool.space blocks, graded online every second against actual realized T+20s prices.
          </p>
        </div>

        <button
          type="button"
          disabled={syncing}
          onClick={() => void handleRefresh()}
          className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md border border-[#2a4559] bg-[#0f202e] px-3 py-1.5 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${syncing ? 'animate-spin' : ''}`} />
          {syncing ? 'Syncing Valve...' : 'Force Sync Macro Valve'}
        </button>
      </div>

      {/* Live WebSocket Transport Provenance Strip */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#142635] bg-[#061119] px-5 py-2.5 font-mono text-[11px] tabular-nums">
        <div className="flex flex-wrap items-center gap-3">
          <span
            className={`inline-flex items-center gap-1.5 font-semibold ${
              telemetry.transport === 'LIVE_WEBSOCKET'
                ? 'text-[#4fd1b5]'
                : 'text-[#e5be67]'
            }`}
          >
            <Radio className="h-3.5 w-3.5" />
            {telemetry.transport === 'LIVE_WEBSOCKET'
              ? `LIVE WEBSOCKET (${telemetry.connectedVenues.join(' + ')})`
              : telemetry.transport}
          </span>
          <span className="text-[#243d50]">|</span>
          <span className="text-[#a9bfcd]">
            Frames: <strong className="text-[#edf4f7]">{telemetry.wsMessagesReceived.toLocaleString()}</strong>
          </span>
          <span className="text-[#a9bfcd]">
            Trades: <strong className="text-[#edf4f7]">{telemetry.wsTradesIngested.toLocaleString()}</strong>
          </span>
          <span className="text-[#a9bfcd]">
            L2 Deltas: <strong className="text-[#edf4f7]">{telemetry.wsBookUpdates.toLocaleString()}</strong>
          </span>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-[10px] text-[#8ea6b5]">
          <span>
            Last Print: <strong className="text-[#4fd1b5]">{telemetry.lastTradeId}</strong>
          </span>
          <span>
            Feed Age: <strong className="text-[#edf4f7]">{telemetry.avgFeedAgeMs} ms</strong>
          </span>
        </div>
      </div>

      {/* 7-Stage Pipeline Status Chain */}
      <div className="border-b border-[#142635] bg-[#07121b] px-5 py-3">
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 xl:grid-cols-7">
          {stages.map((st, idx) => (
            <div key={st.name} className="relative flex items-center">
              <div className={`w-full rounded border px-2.5 py-2 ${st.tone}`}>
                <div className="flex items-center justify-between font-mono text-[10px] opacity-80">
                  <span>
                    {st.step}. {st.name}
                  </span>
                  {idx < stages.length - 1 && (
                    <ArrowRight className="hidden h-3 w-3 opacity-60 xl:inline" />
                  )}
                </div>
                <div className="mt-1 truncate font-mono text-xs font-semibold tabular-nums">
                  {st.value}
                </div>
                <div className="truncate font-mono text-[9px] text-[#8ea6b5]">
                  {st.module}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* 3-Column Operational Body */}
      <div className="grid grid-cols-1 gap-5 p-5 xl:grid-cols-12">
        {/* Column 1 (4/12): 20-Second Microstructure Probability Map */}
        <div className="flex flex-col justify-between space-y-4 rounded-md border border-[#142635] bg-[#07121b] p-4 xl:col-span-4">
          <div>
            <div className="flex items-center justify-between border-b border-[#142635] pb-2.5">
              <span className="flex items-center gap-1.5 text-xs font-semibold text-[#edf4f7]">
                <Activity className="h-3.5 w-3.5 text-[#4fd1b5]" />
                20-Second Live Probability Map
              </span>
              <span className="font-mono text-xs font-semibold tabular-nums text-[#edf4f7]">
                {signal.btcMidUsd > 0
                  ? `$${signal.btcMidUsd.toLocaleString(undefined, { minimumFractionDigits: 2 })}`
                  : 'Connecting...'}
              </span>
            </div>

            <div className="mt-3">
              <div className="flex items-center justify-between font-mono text-[11px] tabular-nums">
                <span className="text-[#4fd1b5]">P(↑) {pUpPct.toFixed(1)}%</span>
                <span className="text-[#a9bfcd]">P(=) {pFlatPct.toFixed(1)}%</span>
                <span className="text-rose-400">P(↓) {pDownPct.toFixed(1)}%</span>
              </div>
              <svg
                viewBox="0 0 100 8"
                preserveAspectRatio="none"
                className="mt-1.5 h-2.5 w-full overflow-hidden rounded-full"
              >
                <rect x="0" y="0" width={pUpPct} height="8" fill="#4fd1b5" />
                <rect x={pUpPct} y="0" width={pFlatPct} height="8" fill="#476275" />
                <rect x={pUpPct + pFlatPct} y="0" width={pDownPct} height="8" fill="#fb7185" />
              </svg>
            </div>

            <div className="mt-3 grid grid-cols-3 gap-2 font-mono text-[11px] tabular-nums">
              <div className="rounded border border-[#142635] bg-[#0b1823] p-2">
                <div className="text-[10px] text-[#8ea6b5]">OBI (L2)</div>
                <div className={hydro.orderbookImbalance >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                  {hydro.orderbookImbalance >= 0 ? '+' : ''}
                  {hydro.orderbookImbalance.toFixed(3)}
                </div>
              </div>
              <div className="rounded border border-[#142635] bg-[#0b1823] p-2">
                <div className="text-[10px] text-[#8ea6b5]">Flow 5s</div>
                <div className={hydro.takerFlow5s >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                  {hydro.takerFlow5s >= 0 ? '+' : ''}
                  {hydro.takerFlow5s.toFixed(3)}
                </div>
              </div>
              <div className="rounded border border-[#142635] bg-[#0b1823] p-2">
                <div className="text-[10px] text-[#8ea6b5]">Curvature</div>
                <div className="text-[#edf4f7]">{hydro.midCurvature.toFixed(3)}</div>
              </div>
            </div>

            <div className="mt-2 font-mono text-[10px] text-[#8ea6b5]">
              SPGD Weights: [{hydro.spgdWeights.join(', ')}] · Bid ${hydro.bestBid.toLocaleString()} / Ask ${hydro.bestAsk.toLocaleString()}
            </div>
          </div>

          <div className="rounded border border-[#182e3f] bg-[#0b1823] p-3">
            <div className="flex items-center justify-between text-[11px]">
              <span className="font-medium text-[#edf4f7]">Online Out-of-Sample Brier</span>
              <span className="font-mono text-[10px] text-[#8ea6b5]">
                Graded: {hydro.gradedCount} · Queue: {hydro.pendingCount}
              </span>
            </div>
            <div className="mt-1.5 flex items-baseline justify-between font-mono tabular-nums">
              <span
                className={`text-lg font-semibold ${
                  hydro.gradedCount === 0
                    ? 'text-[#8ea6b5]'
                    : signal.rollingBrier20s < 0.6
                      ? 'text-[#4fd1b5]'
                      : signal.rollingBrier20s < hydro.brierNullBaseline
                        ? 'text-[#e5be67]'
                        : 'text-rose-400'
                }`}
              >
                {signal.rollingBrier20s.toFixed(4)}
              </span>
              <span className="text-[11px] text-[#8ea6b5]">
                Raw BSS:{' '}
                <strong
                  className={
                    validation.rawBrierSkill > 0
                      ? 'text-[#4fd1b5]'
                      : validation.rawBrierSkill < 0
                        ? 'text-rose-400'
                        : 'text-[#edf4f7]'
                  }
                >
                  {validation.rawBrierSkill >= 0 ? '+' : ''}
                  {(validation.rawBrierSkill * 100).toFixed(1)}%
                </strong>
              </span>
            </div>
            <div className="mt-1 font-mono text-[10px] text-[#6f8a9c]">
              Null 0.6667 · Log-Loss {validation.rollingLogLoss.toFixed(4)} (null {validation.logLossNullBaseline})
            </div>
          </div>
        </div>

        {/* Column 2 (4/12): 10-Minute Macro Stress Valve (mempool.space LIVE) */}
        <div className="flex flex-col justify-between space-y-4 rounded-md border border-[#142635] bg-[#07121b] p-4 xl:col-span-4">
          <div>
            <div className="flex items-center justify-between border-b border-[#142635] pb-2.5">
              <span className="flex items-center gap-1.5 text-xs font-semibold text-[#edf4f7]">
                <Gauge className="h-3.5 w-3.5 text-[#e5be67]" />
                10-Min Macro Stress Valve
              </span>
              <span className="font-mono text-[10px] text-[#4fd1b5]">
                {macroValve.source === 'MEMPOOL_SPACE_LIVE'
                  ? `BLK #${macroValve.latestBlockHeight}`
                  : 'SYNCING'}
              </span>
            </div>

            <div className="mt-3 space-y-2 text-xs">
              <div className="flex items-center justify-between font-mono tabular-nums">
                <span className="font-sans text-[#8ea6b5]">Flow Velocity (v_flow)</span>
                <span className="text-[#edf4f7]">
                  {signal.macroFlowVelocity.toFixed(3)}x ({macroValve.meanBlockDeltaSec}s / 600s)
                </span>
              </div>
              <div className="flex items-center justify-between font-mono tabular-nums">
                <span className="font-sans text-[#8ea6b5]">Poisson Drift z-Score</span>
                <span
                  className={
                    Math.abs(signal.poissonZScore) < 1.5 ? 'text-[#e5be67]' : 'text-[#4fd1b5]'
                  }
                >
                  z = {signal.poissonZScore >= 0 ? '+' : ''}
                  {signal.poissonZScore.toFixed(3)}{' '}
                  {Math.abs(signal.poissonZScore) < 1.5 ? '(Noise)' : '(Signal)'}
                </span>
              </div>
              <div className="flex items-center justify-between font-mono tabular-nums">
                <span className="font-sans text-[#8ea6b5]">Mempool Congestion</span>
                <span className="text-[#edf4f7]">
                  {macroValve.mempoolVsizeMb.toFixed(2)} vMB ({macroValve.mempoolTxCount.toLocaleString()} txs)
                </span>
              </div>
              <div className="flex items-center justify-between font-mono tabular-nums">
                <span className="font-sans text-[#8ea6b5]">Difficulty Retarget</span>
                <span
                  className={
                    macroValve.difficultyChangePct <= -3
                      ? 'font-semibold text-rose-400'
                      : 'text-[#4fd1b5]'
                  }
                >
                  {macroValve.difficultyChangePct >= 0 ? '+' : ''}
                  {macroValve.difficultyChangePct.toFixed(2)}%
                  {macroValve.minerCapitulationFlag ? ' · CAPITULATION' : ''}
                </span>
              </div>
              <div className="flex items-center justify-between font-mono tabular-nums">
                <span className="font-sans text-[#8ea6b5]">Macro Stress S(n)</span>
                <span
                  className={
                    signal.macroStressScalar >= 0.45 ? 'text-rose-400' : 'text-[#e5be67]'
                  }
                >
                  {signal.macroStressScalar.toFixed(4)}
                </span>
              </div>
              <div className="flex items-center justify-between font-mono tabular-nums">
                <span className="font-sans text-[#8ea6b5]">QGITA Φ-FTCP / Surge ρ</span>
                <span className="text-[#edf4f7]">
                  {signal.qgitaFtcpActive ? 'FTCP ACTIVE' : 'QUIET'} · ρ={signal.surgeWindowRho.toFixed(3)}
                </span>
              </div>
            </div>
          </div>

          <div className="rounded border border-[#182e3f] bg-[#0b1823] p-3">
            <div className="flex items-center justify-between text-[11px]">
              <span className="flex items-center gap-1 font-medium text-[#edf4f7]">
                <Cpu className="h-3 w-3 text-[#e5be67]" />
                Queen(963) TKB Transitions
              </span>
              <span className="font-mono text-[10px] text-[#8ea6b5]">
                Γ={queen.coherence.toFixed(4)}
              </span>
            </div>
            {queen.tkbLog.length === 0 ? (
              <div className="mt-1.5 text-[11px] text-[#6f8a9c]">
                Monitoring mempool capitulation (&le;-3%) &amp; Surge Window (&rho;&ge;0.82) regime transitions.
              </div>
            ) : (
              <div className="mt-1.5 max-h-20 space-y-1 overflow-y-auto text-[10px]">
                {queen.tkbLog.slice(0, 3).map((entry) => (
                  <div key={entry.id} className="leading-snug text-[#a9bfcd]">
                    <span className="font-mono text-[#e5be67]">[{entry.eventType}]</span>{' '}
                    {entry.detail}
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Column 3 (4/12): Compound Kelly Γ_hydro & Unified Margin Gate */}
        <div className="flex flex-col justify-between space-y-4 rounded-md border border-[#142635] bg-[#07121b] p-4 xl:col-span-4">
          <div>
            <div className="flex items-center justify-between border-b border-[#142635] pb-2.5">
              <span className="flex items-center gap-1.5 text-xs font-semibold text-[#edf4f7]">
                <Zap className="h-3.5 w-3.5 text-[#4fd1b5]" />
                Self-Policing Kelly Γ_hydro Gate
              </span>
              <span
                className={`font-mono text-[11px] font-semibold ${
                  unifiedMarginGate.verdict === 'ENTER_LONG'
                    ? 'text-[#4fd1b5]'
                    : unifiedMarginGate.verdict === 'ENTER_SHORT' ||
                        unifiedMarginGate.verdict === 'VETOED'
                      ? 'text-rose-400'
                      : 'text-[#e5be67]'
                }`}
              >
                {unifiedMarginGate.verdict}
              </span>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2 font-mono tabular-nums">
              <div className="rounded border border-[#182e3f] bg-[#0b1823] p-2.5">
                <div className="text-[10px] text-[#8ea6b5]">Validated Γ_hydro</div>
                <div className="mt-1 text-base font-semibold text-[#e5be67]">
                  {kelly.gammaHydroScale.toFixed(4)}x
                </div>
                <div className="text-[10px] text-[#6f8a9c]">
                  Eff. Kelly {(kelly.effectiveKellyFraction * 100).toFixed(2)}%
                </div>
              </div>
              <div className="rounded border border-[#182e3f] bg-[#0b1823] p-2.5">
                <div className="text-[10px] text-[#8ea6b5]">Kelly Sized Order</div>
                <div className="mt-1 text-base font-semibold text-[#4fd1b5]">
                  ${kelly.recommendedNotionalUsd.toLocaleString()}
                </div>
                <div className="text-[10px] text-[#6f8a9c]">
                  {kelly.recommendedBtcQty} BTC
                </div>
              </div>
            </div>

            <div className="mt-3 space-y-1.5 text-[11px]">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-1.5 text-[#a9bfcd]">
                  {validation.calibrationStatus === 'VALIDATED_LIVE' ? (
                    <CheckCircle2 className="h-3.5 w-3.5 text-[#4fd1b5]" />
                  ) : (
                    <ShieldAlert className="h-3.5 w-3.5 text-[#e5be67]" />
                  )}
                  Empirical Calibration ({hydro.gradedCount}/{hydro.warmupTarget})
                </span>
                <span className="font-mono text-[10px] text-[#edf4f7]">
                  {validation.calibrationStatus}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[#a9bfcd]">Long Gate (Queen Bull &amp; P↑&ge;56%)</span>
                <span className={unifiedMarginGate.longGateOpen ? 'font-mono text-[#4fd1b5]' : 'font-mono text-[#6f8a9c]'}>
                  {unifiedMarginGate.longGateOpen ? 'ARMED' : 'HOLD'}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[#a9bfcd]">Short/Hedge Gate (Bear/Cap &amp; P↓&ge;56%)</span>
                <span className={unifiedMarginGate.shortGateOpen ? 'font-mono text-rose-400' : 'font-mono text-[#6f8a9c]'}>
                  {unifiedMarginGate.shortGateOpen ? 'ARMED' : 'HOLD'}
                </span>
              </div>
            </div>
          </div>

          <div className="space-y-2">
            {validation.calibrationStatus !== 'VALIDATED_LIVE' && (
              <div className="rounded border border-[#1d3446] bg-[#0b1823] px-2.5 py-1.5 font-mono text-[10px] text-[#8ea6b5]">
                Kelly auto-throttled to $0 until &ge;{hydro.warmupTarget} real +20s forecasts prove positive Brier skill (&lt;0.6667).
              </div>
            )}
            {execMessage && (
              <div className="rounded border border-[#4fd1b5]/30 bg-[#0d2630] px-2.5 py-1.5 font-mono text-[10px] text-[#4fd1b5]">
                {execMessage}
              </div>
            )}
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={
                  executing ||
                  signal.phantomVeto ||
                  validation.calibrationStatus !== 'VALIDATED_LIVE' ||
                  kelly.recommendedBtcQty <= 0
                }
                onClick={() => void handleExecutePaper('LONG')}
                className="flex-1 rounded border border-[#4fd1b5]/50 bg-[#0e2a33] px-2.5 py-2 font-mono text-[11px] font-medium text-[#4fd1b5] transition hover:bg-[#143945] disabled:opacity-40"
              >
                Paper LONG ({kelly.recommendedBtcQty} BTC)
              </button>
              <button
                type="button"
                disabled={
                  executing ||
                  signal.phantomVeto ||
                  validation.calibrationStatus !== 'VALIDATED_LIVE' ||
                  kelly.recommendedBtcQty <= 0
                }
                onClick={() => void handleExecutePaper('SHORT')}
                className="flex-1 rounded border border-rose-500/45 bg-rose-950/35 px-2.5 py-2 font-mono text-[11px] font-medium text-rose-300 transition hover:bg-rose-950/60 disabled:opacity-40"
              >
                Paper SHORT ({kelly.recommendedBtcQty} BTC)
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Live Out-of-Sample Empirical Probability Validation Suite & Auditable Receipt Ledger */}
      <div className="border-t border-[#1a2f40] bg-[#08141e] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#142635] pb-3">
          <div>
            <h3 className="flex items-center gap-2 text-xs font-semibold text-[#edf4f7]">
              <BarChart3 className="h-4 w-4 text-[#4fd1b5]" />
              Live Out-of-Sample +20s Probability Validation &amp; Reliability Audit
            </h3>
            <p className="mt-0.5 text-[11px] text-[#8ea6b5]">
              Every matured 20-second prediction is graded strictly against realized Kraken/Coinbase WebSocket prices — no retroactive fitting, no simulated scores.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-4 font-mono text-[11px] tabular-nums">
            <span className="text-[#a9bfcd]">
              3-Class Hit: <strong className="text-[#edf4f7]">{validation.hitRatePct.toFixed(1)}%</strong>
            </span>
            <span className="text-[#a9bfcd]">
              Directional:{' '}
              <strong className="text-[#4fd1b5]">
                {validation.directionalHitRatePct !== null
                  ? `${validation.directionalHitRatePct.toFixed(1)}% (${validation.directionalCalls})`
                  : 'n/a'}
              </strong>
            </span>
            <span className="text-[#a9bfcd]">
              ECE: <strong className="text-[#e5be67]">{validation.expectedCalibrationError.toFixed(2)}%</strong>
            </span>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-5 xl:grid-cols-12">
          {/* 5-Bin Reliability Diagram (Predicted vs Empirical Frequency) */}
          <div className="rounded-md border border-[#142635] bg-[#07121b] p-4 xl:col-span-4">
            <div className="flex items-center justify-between text-[11px]">
              <span className="font-semibold text-[#edf4f7]">5-Bin Reliability Calibration</span>
              <span className="font-mono text-[10px] text-[#8ea6b5]">PRED vs EMPIRICAL</span>
            </div>
            <div className="mt-3 space-y-2.5">
              {validation.reliabilityBins.map((bin) => (
                <div key={bin.label} className="text-[10px]">
                  <div className="flex items-center justify-between font-mono tabular-nums">
                    <span className="text-[#a9bfcd]">{bin.label}</span>
                    <span className="text-[#8ea6b5]">
                      n={bin.count} · pred {bin.avgPredicted}% / obs{' '}
                      <strong className="text-[#4fd1b5]">{bin.empiricalFreq}%</strong>
                    </span>
                  </div>
                  <svg
                    viewBox="0 0 100 8"
                    preserveAspectRatio="none"
                    className="mt-1 h-2 w-full overflow-hidden rounded bg-[#132433]"
                  >
                    <rect
                      x="0"
                      y="0"
                      width={Math.min(100, bin.avgPredicted)}
                      height="4"
                      fill="#e5be67"
                    />
                    <rect
                      x="0"
                      y="4"
                      width={Math.min(100, bin.empiricalFreq)}
                      height="4"
                      fill="#4fd1b5"
                    />
                  </svg>
                </div>
              ))}
            </div>
            <div className="mt-3 flex items-center gap-4 font-mono text-[10px] text-[#8ea6b5]">
              <span className="text-[#e5be67]">━ Avg Predicted Prob</span>
              <span className="text-[#4fd1b5]">━ Realized Empirical Freq</span>
            </div>
          </div>

          {/* Real-Time Auditable Matured +20s Receipts Table */}
          <div className="rounded-md border border-[#142635] bg-[#07121b] p-4 xl:col-span-8">
            <div className="flex items-center justify-between text-[11px]">
              <span className="font-semibold text-[#edf4f7]">
                Auditable Matured +20s Forecast Receipts ({validation.validatedLedger.length} shown)
              </span>
              <span className="font-mono text-[10px] text-[#4fd1b5]">
                LIVE STREAMING EVERY 1s
              </span>
            </div>

            {validation.validatedLedger.length === 0 ? (
              <div className="py-8 text-center font-mono text-xs text-[#8ea6b5]">
                Pending 20-second horizon ({hydro.pendingCount} live forecasts queued) — first real out-of-sample receipt grades automatically at T+20s.
              </div>
            ) : (
              <div className="mt-2 max-h-56 overflow-x-auto overflow-y-auto">
                <table className="w-full min-w-[680px] border-collapse text-left font-mono text-[10px] tabular-nums">
                  <thead>
                    <tr className="border-b border-[#142635] text-[#8ea6b5]">
                      <th className="py-1.5 pr-2 font-medium">ID / Time</th>
                      <th className="py-1.5 pr-2 font-medium">Entry &rarr; Exit</th>
                      <th className="py-1.5 pr-2 text-right font-medium">Realized</th>
                      <th className="py-1.5 pr-2 text-right font-medium">P(↑/=/↓)</th>
                      <th className="py-1.5 pr-2 text-center font-medium">Pred / Act</th>
                      <th className="py-1.5 pr-2 text-right font-medium">Brier</th>
                      <th className="py-1.5 text-right font-medium">Outcome</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#112230]">
                    {validation.validatedLedger.slice(0, 12).map((row) => (
                      <tr key={row.forecastId} className="hover:bg-[#0e1f2d]/60">
                        <td className="py-1.5 pr-2 text-[#a9bfcd]">
                          <div className="text-[#edf4f7]">{row.forecastId}</div>
                          <div className="text-[9px] text-[#6f8a9c]">
                            {shortTime(row.issuedAt)} &rarr; {shortTime(row.maturedAt)}
                          </div>
                        </td>
                        <td className="py-1.5 pr-2 text-[#cfe0ea]">
                          ${row.entryPrice.toLocaleString()} &rarr; ${row.exitPrice.toLocaleString()}
                        </td>
                        <td
                          className={`py-1.5 pr-2 text-right ${
                            row.realizedRetBps > 1.5
                              ? 'text-[#4fd1b5]'
                              : row.realizedRetBps < -1.5
                                ? 'text-rose-400'
                                : 'text-[#a9bfcd]'
                          }`}
                        >
                          {row.realizedRetBps >= 0 ? '+' : ''}
                          {row.realizedRetBps.toFixed(2)} bps
                        </td>
                        <td className="py-1.5 pr-2 text-right text-[#8ea6b5]">
                          {Math.round(row.pUp * 100)}/{Math.round(row.pFlat * 100)}/
                          {Math.round(row.pDown * 100)}%
                        </td>
                        <td className="py-1.5 pr-2 text-center">
                          <span className="text-[#e5be67]">{row.predictedClass}</span>
                          <span className="mx-1 text-[#476275]">/</span>
                          <span className="text-[#edf4f7]">{row.actualClass}</span>
                        </td>
                        <td
                          className={`py-1.5 pr-2 text-right ${
                            row.brierScore < 0.5 ? 'text-[#4fd1b5]' : 'text-[#e5be67]'
                          }`}
                        >
                          {row.brierScore.toFixed(4)}
                        </td>
                        <td className="py-1.5 text-right">
                          <span
                            className={`rounded px-1.5 py-0.5 font-semibold ${
                              row.hit
                                ? 'bg-[#0e2d34] text-[#4fd1b5]'
                                : 'bg-rose-950/50 text-rose-400'
                            }`}
                          >
                            {row.hit ? 'HIT' : 'MISS'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
