import { Play, Square, ArrowRight } from 'lucide-react';
import type { OrganismSnapshot } from '../types';

interface OrganismPulseViewProps {
  snapshot: OrganismSnapshot;
  busy: boolean;
  onLaunch: (mode: 'full-paper' | 'guarded') => Promise<void>;
  onStop: () => Promise<void>;
  onNavigate: (view: 'observatory' | 'radar' | 'thermo' | 'mesh' | 'neural' | 'goals' | 'pulse' | 'launcher' | 'trading' | 'mind' | 'hub' | 'ops' | 'company') => void;
}

const LAYER_META = [
  { key: 'HNC Core', x: 340, y: 150, target: 'observatory' as const, sub: 'Λ(t) · Γ(t) · Dr. Auris 7B · Solar' },
  { key: 'Cognition & Queen', x: 135, y: 74, target: 'mind' as const, sub: 'Queen Mind · Auris 9-Node' },
  { key: 'Trading & Markets', x: 545, y: 74, target: 'trading' as const, sub: 'Kraken · Binance · Alpaca · Capital' },
  { key: 'Planetary & Data Ocean', x: 135, y: 226, target: 'radar' as const, sub: 'Global Energy Radar · Geo · NOAA' },
  { key: 'Control Plane', x: 545, y: 226, target: 'launcher' as const, sub: 'Unity Supervisor · ThoughtBus' },
  { key: 'Faculty Recorders', x: 340, y: 274, target: 'launcher' as const, sub: '11 Live Faculty Ledgers' },
];

export function OrganismPulseView({
  snapshot,
  busy,
  onLaunch,
  onStop,
  onNavigate,
}: OrganismPulseViewProps) {
  const { summary, brain, portfolio, components, thoughtBus } = snapshot;

  function layerCounts(layerName: string) {
    const matches = components.filter((c) => c.layer === layerName);
    const active = matches.filter((c) => c.status === 'running').length;
    return { active, total: matches.length };
  }

  return (
    <div className="space-y-8">
      {/* Primary Brand Glass KPI Strip */}
      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">Active Organism Components</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            {summary.running}
            <span className="text-base font-normal text-[#6f8a9c]"> / {summary.totalComponents}</span>
          </div>
          <div className="mt-1.5 text-xs text-[#4fd1b5]">
            {snapshot.metacognition.overallIntegrityPct}% operational ·{' '}
            {summary.blocked > 0
              ? `${summary.blocked} safety-gated`
              : snapshot.tradingMode.startsWith('live/real-orders')
                ? 'live execution governed'
                : '0 halted'}
          </div>
        </div>

        <div className="aureon-glass-card aureon-glass-card-mint p-5">
          <div className="text-xs text-[#8ea6b5]">Harmonic Coherence Γ(t)</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#4fd1b5]">
            {brain.coherence.toFixed(6)}
          </div>
          <div className="mt-1.5 text-xs text-[#8ea6b5]">
            State: {brain.fieldState} · Λ(t) {brain.lambda.toFixed(4)}
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">
            {snapshot.tradingMode.startsWith('live/') ? 'Unified Organism Equity' : 'Unified Paper Portfolio'}
          </div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            ${portfolio.totalEquityUsd.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
          <div
            className={`mt-1.5 font-mono text-xs tabular-nums ${
              portfolio.pnlTotalUsd >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'
            }`}
          >
            {portfolio.pnlTotalUsd >= 0 ? '+' : ''}${portfolio.pnlTotalUsd.toFixed(2)} open P&amp;L · {portfolio.positions.length} positions
          </div>
        </div>

        <div className="aureon-glass-card aureon-glass-card-gold p-5">
          <div className="text-xs text-[#8ea6b5]">Organism Heartbeat</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#e5be67]">
            Cycle #{snapshot.cycle}
          </div>
          <div className="mt-1.5 text-xs text-[#8ea6b5]">
            Schumann {brain.schumannHz.toFixed(3)} Hz · {brain.lighthouseActive ? 'Lighthouse Lit' : 'Tracking'}
          </div>
        </div>
      </section>

      {/* Main Focal Anchor: Live Organism Architecture Map + Master Launcher Controls */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-8">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
            <div>
              <h2 className="text-lg font-semibold text-[#edf4f7]">
                Live Aureon Organism Topology
              </h2>
              <p className="mt-1 text-xs text-[#8ea6b5]">
                Unified orchestration across Harmonic Nexus Core, Queen Hive Mind, multi-exchange paper feeds, and planetary telemetry. Click any subsystem to inspect.
              </p>
            </div>
            <div className="flex items-center gap-2">
              {snapshot.organismActive ? (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void onStop()}
                  className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border border-[#2d4558] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-rose-400/60 hover:text-rose-200 disabled:opacity-50"
                >
                  <Square className="h-3.5 w-3.5" />
                  Halt Loops
                </button>
              ) : (
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => void onLaunch('full-paper')}
                  className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md bg-[#e5be67] px-3.5 py-2 text-xs font-semibold text-[#061119] transition hover:bg-[#efcd80] disabled:opacity-50"
                >
                  <Play className="h-3.5 w-3.5" />
                  Wake Full Organism
                </button>
              )}
              <button
                type="button"
                onClick={() => onNavigate('launcher')}
                className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border border-[#1a2f40] px-3 py-2 text-xs font-medium text-[#4fd1b5] transition hover:border-[#4fd1b5]/50"
              >
                All {summary.totalComponents} Components
                <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>

          <div className="mt-4 overflow-x-auto">
            <svg
              viewBox="0 0 680 320"
              className="h-[310px] w-full min-w-[560px]"
              role="img"
              aria-label="Live Aureon OS Organism Architecture Map"
            >
              <defs>
                <radialGradient id="hncGlow" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor="#4fd1b5" stopOpacity="0.22" />
                  <stop offset="65%" stopColor="#e5be67" stopOpacity="0.08" />
                  <stop offset="100%" stopColor="#061119" stopOpacity="0" />
                </radialGradient>
              </defs>

              {/* Subtle architectural grid */}
              <rect x="0" y="0" width="680" height="320" fill="#061119" rx="6" />
              {[80, 160, 240].map((y) => (
                <line key={y} x1="0" y1={y} x2="680" y2={y} stroke="#10212f" strokeWidth="1" />
              ))}
              {[136, 272, 408, 544].map((x) => (
                <line key={x} x1={x} y1="0" x2={x} y2="320" stroke="#10212f" strokeWidth="1" />
              ))}

              {/* Central glow */}
              <circle cx="340" cy="150" r="108" fill="url(#hncGlow)" />

              {/* Spokes from central HNC core to surrounding organs */}
              {LAYER_META.slice(1).map((node) => (
                <line
                  key={node.key}
                  x1={340}
                  y1={150}
                  x2={node.x}
                  y2={node.y}
                  stroke={snapshot.organismActive ? '#264b5e' : '#182836'}
                  strokeWidth="1.5"
                  strokeDasharray={snapshot.organismActive ? '4 4' : 'none'}
                />
              ))}

              {/* Outer subsystem cards */}
              {LAYER_META.slice(1).map((node) => {
                const counts = layerCounts(node.key);
                const active = counts.active > 0;
                return (
                  <g
                    key={node.key}
                    onClick={() => onNavigate(node.target)}
                    className="cursor-pointer"
                  >
                    <rect
                      x={node.x - 102}
                      y={node.y - 30}
                      width="204"
                      height="60"
                      rx="5"
                      fill="#0b1823"
                      stroke={active ? '#2b4b5f' : '#1a2d3d'}
                      strokeWidth="1.2"
                    />
                    <text x={node.x - 88} y={node.y - 8} fill="#edf4f7" fontSize="12" fontWeight="600">
                      {node.key}
                    </text>
                    <text x={node.x - 88} y={node.y + 10} fill="#8ea6b5" fontSize="10">
                      {node.sub}
                    </text>
                    <text
                      x={node.x + 88}
                      y={node.y - 8}
                      textAnchor="end"
                      fill={active ? '#4fd1b5' : '#8ea6b5'}
                      fontSize="10"
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {counts.active}/{counts.total}
                    </text>
                  </g>
                );
              })}

              {/* Central HNC Core Medallion */}
              <g onClick={() => onNavigate('mind')} className="cursor-pointer">
                <circle
                  cx="340"
                  cy="150"
                  r="58"
                  fill="#0b1823"
                  stroke={snapshot.organismActive ? '#e5be67' : '#3a4f5e'}
                  strokeWidth="2"
                />
                <circle
                  cx="340"
                  cy="150"
                  r="50"
                  fill="none"
                  stroke="#4fd1b5"
                  strokeOpacity={snapshot.organismActive ? '0.45' : '0.12'}
                  strokeWidth="1"
                />
                <text x="340" y="137" textAnchor="middle" fill="#e5be67" fontSize="9.5" letterSpacing="1.2">
                  HARMONIC CORE
                </text>
                <text x="340" y="159" textAnchor="middle" fill="#edf4f7" fontSize="20" fontWeight="700">
                  HNC
                </text>
                <text
                  x="340"
                  y="177"
                  textAnchor="middle"
                  fill="#4fd1b5"
                  fontSize="10.5"
                  fontFamily="JetBrains Mono, monospace"
                >
                  Γ {brain.coherence.toFixed(4)}
                </text>
              </g>
            </svg>
          </div>
        </div>

        {/* Live ThoughtBus Circulation Feed */}
        <div className="flex flex-col rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-4">
          <div className="flex items-center justify-between border-b border-[#1a2f40] pb-4">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">ThoughtBus Circulation</h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Live broadcast across 15 organism topics
              </p>
            </div>
            <span className="font-mono text-xs tabular-nums text-[#4fd1b5]">
              {snapshot.organismActive ? 'STREAMING' : 'PAUSED'}
            </span>
          </div>

          <div className="mt-3 max-h-[310px] flex-1 divide-y divide-[#142635] overflow-y-auto pr-1">
            {thoughtBus.slice(0, 14).map((ev) => (
              <div key={ev.id} className="py-2.5 text-xs">
                <div className="flex items-center justify-between gap-2 font-mono text-[11px]">
                  <span
                    className={
                      ev.severity === 'guarded'
                        ? 'text-amber-400'
                        : ev.severity === 'advisory'
                          ? 'text-[#e5be67]'
                          : 'text-[#4fd1b5]'
                    }
                  >
                    {ev.topic}
                  </span>
                  <span className="tabular-nums text-[#6f8a9c]">
                    {new Date(ev.timestamp).toLocaleTimeString('en-GB', { hour12: false })}
                  </span>
                </div>
                <div className="mt-1 leading-relaxed text-[#d7e5ec]">{ev.summary}</div>
                <div className="mt-0.5 font-mono text-[10px] text-[#6f8a9c]">{ev.source}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Operating Posture & Layer Summary Table */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1a2f40] pb-4">
          <div>
            <h2 className="text-base font-semibold text-[#edf4f7]">Organism Layer Readiness</h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Trading posture: {snapshot.tradingMode} · Release boundary: {snapshot.releaseBoundary}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => void onLaunch('full-paper')}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                snapshot.autonomyMode === 'full-paper' && snapshot.organismActive
                  ? 'bg-[#173042] text-[#edf4f7]'
                  : 'text-[#8ea6b5] hover:text-[#edf4f7]'
              }`}
            >
              Full Organism (Paper)
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => void onLaunch('guarded')}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition ${
                snapshot.autonomyMode === 'guarded' && snapshot.organismActive
                  ? 'bg-[#173042] text-[#edf4f7]'
                  : 'text-[#8ea6b5] hover:text-[#edf4f7]'
              }`}
            >
              Guarded Standby
            </button>
          </div>
        </div>

        <div className="mt-2 overflow-x-auto">
          <table className="w-full min-w-[640px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                <th className="py-2.5 pr-4 font-medium">Organism Layer</th>
                <th className="py-2.5 pr-4 font-medium">Key Subsystems</th>
                <th className="py-2.5 pr-4 text-right font-medium">Running</th>
                <th className="py-2.5 text-right font-medium">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433]">
              {snapshot.metacognition.layerMatrix.map((row) => {
                const items = components.filter((c) => c.layer === row.layer);
                return (
                  <tr key={row.layer} className="hover:bg-[#0f202e]/60">
                    <td className="py-2.5 pr-4 font-medium text-[#edf4f7]">{row.layer}</td>
                    <td className="py-2.5 pr-4 font-mono text-[11px] text-[#8ea6b5]">
                      {items
                        .slice(0, 3)
                        .map((i) => i.name)
                        .join(', ')}
                      {items.length > 3 ? ` +${items.length - 3} more` : ''}
                    </td>
                    <td className="py-2.5 pr-4 text-right font-mono tabular-nums text-[#edf4f7]">
                      {row.operationalComponents} / {row.totalComponents} ({row.readinessPct}%)
                    </td>
                    <td className="py-2.5 text-right font-mono text-[11px]">
                      {row.status === 'OPERATIONAL_100' ? (
                        <span className="text-[#4fd1b5]">
                          100% OPERATIONAL{row.safetyGatedComponents > 0 ? ` (${row.safetyGatedComponents} SAFETY GATE)` : ''}
                        </span>
                      ) : row.status === 'DEGRADED' ? (
                        <span className="text-amber-400">{row.readinessPct}% DEGRADED</span>
                      ) : (
                        <span className="text-[#6f8a9c]">HALTED</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
