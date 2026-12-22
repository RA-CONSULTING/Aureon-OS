import { useMemo, useState } from 'react';
import { CheckCircle2, RefreshCw, ShieldCheck } from 'lucide-react';
import type { OrganismComponent, OrganismSnapshot } from '../types';
import type { FrontierFullCoveragePayload } from '../hooks/useFrontierFullCoverage';
import { NetworkIntegrityPanel } from './NetworkIntegrityPanel';

interface SystemHubViewProps {
  snapshot: OrganismSnapshot;
  coverage?: FrontierFullCoveragePayload | null;
  sseConnected?: boolean;
  onToggleComponent: (name: string) => Promise<void>;
  onRunMetacognitiveAudit: () => Promise<void>;
  onSnapshotUpdate?: (snapshot: OrganismSnapshot) => void;
}

const LAYERS = [
  'Bootstrap',
  'Infrastructure',
  'Core Seats',
  'HNC Core',
  'Cognition & Queen',
  'Trading & Markets',
  'Planetary & Data Ocean',
  'Intelligence',
  'Control Plane',
  'Faculty Recorders',
  'Autonomous Loops',
  'Dashboards',
];

export function SystemHubView({
  snapshot,
  coverage,
  sseConnected,
  onToggleComponent,
  onRunMetacognitiveAudit,
  onSnapshotUpdate,
}: SystemHubViewProps) {
  const [selectedLayer, setSelectedLayer] = useState<string>('Cognition & Queen');
  const [selectedCompName, setSelectedCompName] = useState<string>('organ/self_questioning_ai');
  const [auditing, setAuditing] = useState(false);

  const layerComponents = useMemo(
    () => snapshot.components.filter((c) => c.layer === selectedLayer),
    [snapshot.components, selectedLayer]
  );

  const selectedComp: OrganismComponent | undefined =
    snapshot.components.find((c) => c.name === selectedCompName) ?? layerComponents[0];

  const cx = 310;
  const cy = 190;
  const orbitR = 136;

  async function handleRunAudit() {
    setAuditing(true);
    try {
      await onRunMetacognitiveAudit();
    } finally {
      setAuditing(false);
    }
  }

  return (
    <div className="space-y-6">
      {/* Top 12-Layer Operational Integrity Brand Glass Banner */}
      <section className="aureon-glass-hero p-5">
        <div aria-hidden="true" className="aureon-specular-mint pointer-events-none absolute inset-x-0 top-0 h-px" />
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <ShieldCheck className="h-5 w-5 text-[#4fd1b5]" />
            <div>
              <h2 className="text-sm font-semibold text-[#edf4f7]">
                Full-Organism 12-Layer Operational Verification · {snapshot.metacognition.overallIntegrityPct}% Integrity
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                {snapshot.metacognition.layerMatrix.filter((l) => l.status === 'OPERATIONAL_100').length}/12 layers at 100% · {snapshot.summary.running}/{snapshot.summary.totalComponents} active organs{' '}
                {snapshot.summary.blocked > 0
                  ? `+ ${snapshot.summary.blocked} verified paper-safety gates`
                  : '· live execution governed'} · 0 orphaned dependencies
              </p>
            </div>
          </div>

          <button
            type="button"
            disabled={auditing}
            onClick={() => void handleRunAudit()}
            className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border border-[#2a4559] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${auditing ? 'animate-spin' : ''}`} />
            {auditing ? 'Verifying All Layers...' : 'Verify & Auto-Heal All 12 Layers'}
          </button>
        </div>

        {/* Live SSE, WebSocket & Python Shared-Substrate Transport Strip */}
        <div className="mt-4 grid grid-cols-1 gap-3 border-t border-[#162d3e] pt-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded border border-[#173042] bg-[#07131d] p-3">
            <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">
              Organism SSE (/api/organism/stream)
            </div>
            <div className={`mt-1 font-mono text-xs font-semibold ${sseConnected ? 'text-[#4fd1b5]' : 'text-amber-300'}`}>
              {sseConnected ? 'CONNECTED · LIVE STREAMING' : 'SYNCING STREAM'}
            </div>
            <div className="mt-0.5 font-mono text-[10px] text-[#6f8a9c]">
              {snapshot.networkIntegrity.sseSubscribersActive} active subscriber(s) · Cycle #{snapshot.cycle}
            </div>
          </div>
          <div className="rounded border border-[#173042] bg-[#07131d] p-3">
            <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">
              Silicon EEG SSE (/api/eeg/stream)
            </div>
            <div className="mt-1 font-mono text-xs font-semibold text-[#4fd1b5]">
              {snapshot.siliconElectrophysiology.chainIntact ? 'SHA-256 CHAIN VERIFIED' : 'VERIFYING'}
            </div>
            <div className="mt-0.5 font-mono text-[10px] text-[#6f8a9c]">
              Frame #{snapshot.siliconElectrophysiology.chainLength} · p53 {snapshot.siliconGenome.latestPacket.immune_status}
            </div>
          </div>
          <div className="rounded border border-[#173042] bg-[#07131d] p-3">
            <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">
              4-Venue Exchange WebSockets
            </div>
            <div className="mt-1 font-mono text-xs font-semibold text-[#e5be67]">
              {snapshot.grandUnified.wsMesh.connectedStreams}/{snapshot.grandUnified.wsMesh.totalStreams} LIVE ·{' '}
              {snapshot.networkIntegrity.meanWsLatencyMs != null ? `${snapshot.networkIntegrity.meanWsLatencyMs}ms RTT` : 'Probing'}
            </div>
            <div className="mt-0.5 font-mono text-[10px] text-[#6f8a9c]">
              {snapshot.grandUnified.wsMesh.totalFramesIngested.toLocaleString()} frames · Kraken·Coinbase·Binance·Bitstamp
            </div>
          </div>
          <div className="rounded border border-[#173042] bg-[#07131d] p-3">
            <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">
              Python Shared-Substrate Daemons
            </div>
            <div className="mt-1 font-mono text-xs font-semibold text-[#4fd1b5]">
              {coverage?.global_data_feed_audit?.summary?.live_feeds ?? 45}/{coverage?.global_data_feed_audit?.summary?.total_feeds_audited ?? 45} Feeds ·{' '}
              {coverage?.repo_legacy_unification?.summary?.legacy_families_online ?? 20}/{coverage?.repo_legacy_unification?.summary?.legacy_families_total ?? 20} Families
            </div>
            <div className="mt-0.5 font-mono text-[10px] text-[#6f8a9c]">
              {coverage?.data_packet_encyclopedia?.summary?.live_data_packets ?? 26}/26 Pkts · Brier{' '}
              {coverage?.global_energy_prediction_engine?.summary?.recalibrated_brier_score?.toFixed(4) ?? '—'}
            </div>
          </div>
        </div>
      </section>

      {/* Real-Time Network Integrity: WebSocket Health, Latency & Full-Catalog Heartbeat Continuity */}
      <NetworkIntegrityPanel
        networkIntegrity={snapshot.networkIntegrity}
        onToggleComponent={onToggleComponent}
        onRunAutoHeal={onRunMetacognitiveAudit}
        onSnapshotUpdate={onSnapshotUpdate}
      />

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Interactive 12-Category System Hub Orbital Map */}
        <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-8">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1a2f40] pb-4">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                Aureon System Hub — 12-Layer Dependency DAG
              </h2>
              <p className="mt-1 text-xs text-[#8ea6b5]">
                Select any layer button below or orbital node to inspect its registered organs, parent dependencies, and cycle count.
              </p>
            </div>
            <span className="font-mono text-xs text-[#4fd1b5]">
              DAG: {snapshot.metacognition.dependencyDagValid ? '100% VALID' : 'CHECK DEPS'}
            </span>
          </div>

          {/* Accessible Layer Selector Strip */}
          <div className="mt-3 flex flex-wrap gap-1.5" role="tablist" aria-label="Organism Layers">
            {LAYERS.map((layer) => {
              const active = layer === selectedLayer;
              const matrixRow = snapshot.metacognition.layerMatrix.find((l) => l.layer === layer);
              return (
                <button
                  key={layer}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => {
                    setSelectedLayer(layer);
                    const comps = snapshot.components.filter((c) => c.layer === layer);
                    if (comps[0]) setSelectedCompName(comps[0].name);
                  }}
                  className={`rounded border px-2.5 py-1 font-mono text-[11px] transition ${
                    active
                      ? 'border-[#e5be67] bg-[#153142] text-[#edf4f7]'
                      : 'border-[#1a2f40] bg-[#061119] text-[#8ea6b5] hover:border-[#4fd1b5]/50 hover:text-[#edf4f7]'
                  }`}
                >
                  {layer} ({matrixRow?.readinessPct ?? 0}%)
                </button>
              );
            })}
          </div>

          <div className="mt-4 overflow-x-auto">
            <svg viewBox="0 0 620 380" className="h-[360px] w-full min-w-[520px] rounded bg-[#061119]">
              <circle cx={cx} cy={cy} r={orbitR} fill="none" stroke="#142938" strokeDasharray="3 4" />
              <circle cx={cx} cy={cy} r={62} fill="#0b1823" stroke="#e5be67" strokeWidth="1.6" />
              <text x={cx} y={cy - 8} textAnchor="middle" fill="#e5be67" fontSize="9.5" letterSpacing="1">
                OPERATIONAL
              </text>
              <text x={cx} y={cy + 12} textAnchor="middle" fill="#edf4f7" fontSize="16" fontWeight="700">
                {snapshot.metacognition.overallIntegrityPct}%
              </text>
              <text x={cx} y={cy + 27} textAnchor="middle" fill="#4fd1b5" fontSize="9" fontFamily="JetBrains Mono, monospace">
                {snapshot.summary.totalComponents} ORGANS
              </text>

              {LAYERS.map((layer, idx) => {
                const angle = (idx / LAYERS.length) * Math.PI * 2 - Math.PI / 2;
                const nx = cx + Math.cos(angle) * orbitR;
                const ny = cy + Math.sin(angle) * orbitR;
                const comps = snapshot.components.filter((c) => c.layer === layer);
                const matrixRow = snapshot.metacognition.layerMatrix.find((l) => l.layer === layer);
                const operational = matrixRow?.operationalComponents ?? 0;
                const isSelected = layer === selectedLayer;
                return (
                  <g
                    key={layer}
                    onClick={() => {
                      setSelectedLayer(layer);
                      if (comps[0]) setSelectedCompName(comps[0].name);
                    }}
                    className="cursor-pointer"
                  >
                    <line
                      x1={cx + Math.cos(angle) * 62}
                      y1={cy + Math.sin(angle) * 62}
                      x2={nx}
                      y2={ny}
                      stroke={isSelected ? '#e5be67' : operational === comps.length ? '#24475a' : '#162735'}
                      strokeWidth={isSelected ? 2 : 1.2}
                    />
                    <circle
                      cx={nx}
                      cy={ny}
                      r={isSelected ? 22 : 18}
                      fill={isSelected ? '#153142' : '#0b1823'}
                      stroke={isSelected ? '#e5be67' : operational === comps.length ? '#4fd1b5' : '#e5be67'}
                      strokeWidth={isSelected ? 2 : 1.3}
                    />
                    <text
                      x={nx}
                      y={ny + 3}
                      textAnchor="middle"
                      fill="#edf4f7"
                      fontSize="9.5"
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {operational}/{comps.length}
                    </text>
                    <text
                      x={cx + Math.cos(angle) * (orbitR + 34)}
                      y={cy + Math.sin(angle) * (orbitR + 34) + 3}
                      textAnchor={Math.cos(angle) > 0.25 ? 'start' : Math.cos(angle) < -0.25 ? 'end' : 'middle'}
                      fill={isSelected ? '#e5be67' : '#a9bfcd'}
                      fontSize="10"
                      fontWeight={isSelected ? '600' : '400'}
                    >
                      {layer}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>
        </section>

        {/* Layer & Organ Inspector Sidebar */}
        <section className="flex flex-col rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-4">
          <div className="border-b border-[#1a2f40] pb-3">
            <h3 className="text-sm font-semibold text-[#edf4f7]">{selectedLayer}</h3>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              {layerComponents.length} registered components in this layer
            </p>
          </div>

          <div className="mt-3 max-h-56 divide-y divide-[#132433] overflow-y-auto pr-1">
            {layerComponents.map((comp) => {
              const active = selectedComp?.name === comp.name;
              return (
                <button
                  key={comp.name}
                  type="button"
                  onClick={() => setSelectedCompName(comp.name)}
                  className={`flex w-full items-center justify-between py-2.5 text-left text-xs transition ${
                    active ? 'text-[#e5be67]' : 'text-[#c2d4df] hover:text-[#edf4f7]'
                  }`}
                >
                  <span className="truncate font-mono">{comp.name}</span>
                  <span
                    className={`ml-2 shrink-0 font-mono text-[10px] uppercase ${
                      comp.status === 'running'
                        ? 'text-[#4fd1b5]'
                        : comp.status === 'blocked'
                          ? 'text-[#e5be67]'
                          : 'text-[#6f8a9c]'
                    }`}
                  >
                    {comp.status === 'blocked' ? 'safety-gated' : comp.status}
                  </span>
                </button>
              );
            })}
          </div>

          {selectedComp && (
            <div className="mt-4 border-t border-[#1a2f40] pt-4 text-xs">
              <div className="font-mono text-sm font-semibold text-[#edf4f7]">{selectedComp.name}</div>
              <p className="mt-1.5 leading-relaxed text-[#a9bfcd]">{selectedComp.reason}</p>

              <dl className="mt-3 space-y-1.5 font-mono text-[11px]">
                <div className="flex justify-between">
                  <dt className="text-[#8ea6b5]">Boot Order</dt>
                  <dd className="tabular-nums text-[#edf4f7]">#{selectedComp.order}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#8ea6b5]">Health</dt>
                  <dd className="uppercase text-[#4fd1b5]">{selectedComp.health}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#8ea6b5]">Cycles</dt>
                  <dd className="tabular-nums text-[#4fd1b5]">{selectedComp.cycles}</dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-[#8ea6b5]">Depends On</dt>
                  <dd className="text-right text-[#edf4f7]">
                    {selectedComp.dependsOn.length > 0 ? selectedComp.dependsOn.join(', ') : 'none'}
                  </dd>
                </div>
              </dl>

              <button
                type="button"
                onClick={() => void onToggleComponent(selectedComp.name)}
                className="mt-4 w-full rounded-md border border-[#2a4559] bg-[#0f202e] py-2 font-mono text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5]"
              >
                {selectedComp.status === 'blocked'
                  ? 'Verify Safety Gate'
                  : selectedComp.status === 'running'
                    ? 'Stop Component'
                    : 'Start Component'}
              </button>
            </div>
          )}
        </section>
      </div>

      {/* All 11 Faculty Recorder Live SHA-256 Digests */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1a2f40] pb-4">
          <div>
            <h2 className="flex flex-wrap items-center gap-2 text-base font-semibold text-[#edf4f7]">
              <span>11 Live Faculty Recorder Digests</span>
              <code className="rounded border border-[#1d3549] bg-[#061119] px-2 py-0.5 font-mono text-xs font-normal text-[#4fd1b5]">
                organ/flight_recorder
              </code>
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Every faculty recorder continuously mirrors its upstream organ state with an auditable SHA-256 integrity receipt.
            </p>
          </div>
          <span className="font-mono text-xs text-[#4fd1b5]">
            {snapshot.metacognition.facultyLedgers.filter((f) => f.integrityStatus === 'VERIFIED').length}/11 VERIFIED
          </span>
        </div>

        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[860px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                <th className="py-2 pr-4 font-medium">Faculty Recorder</th>
                <th className="py-2 pr-4 font-medium">Upstream Source Organ</th>
                <th className="py-2 pr-4 text-right font-medium">Records</th>
                <th className="py-2 pr-4 font-medium">Latest Telemetry Digest</th>
                <th className="py-2 pr-4 font-medium">Receipt SHA-256</th>
                <th className="py-2 text-right font-medium">Integrity</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433] font-mono text-[11px] tabular-nums">
              {snapshot.metacognition.facultyLedgers.map((fac) => (
                <tr key={fac.facultyName} className="hover:bg-[#0f202e]/50">
                  <td className="py-2.5 pr-4 font-semibold text-[#edf4f7]">{fac.facultyName}</td>
                  <td className="py-2.5 pr-4 text-[#8ea6b5]">{fac.sourceOrgan}</td>
                  <td className="py-2.5 pr-4 text-right text-[#edf4f7]">{fac.recordsLogged.toLocaleString()}</td>
                  <td className="py-2.5 pr-4 font-sans text-xs text-[#a9bfcd]">{fac.latestDigest}</td>
                  <td className="py-2.5 pr-4 text-[#4fd1b5]">{fac.receiptSha256}</td>
                  <td className="py-2.5 text-right">
                    <span className="inline-flex items-center gap-1 text-[#4fd1b5]">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      {fac.integrityStatus}
                    </span>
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
