import { useMemo, useState } from 'react';
import { RefreshCw, Search, X } from 'lucide-react';
import type {
  IntelligenceAdapterNode,
  IntelligenceModuleCategory,
  OrganismSnapshot,
} from '../types';

interface GrandUnifiedMeshViewProps {
  snapshot: OrganismSnapshot;
  onToggleAdapter: (id: string) => Promise<void>;
  onRunMetacognitiveAudit: () => Promise<void>;
  onRefreshAllTelemetry: () => Promise<void>;
}

type CategoryFilter = 'ALL' | IntelligenceModuleCategory;

const CATEGORY_TABS: Array<{ id: CategoryFilter; shortLabel: string }> = [
  { id: 'ALL', shortLabel: 'All Modules' },
  { id: 'Core Trader Path', shortLabel: 'Core Trader' },
  { id: 'Unification & Brain', shortLabel: 'Unification' },
  { id: 'Market Scanners', shortLabel: 'Scanners' },
  { id: 'Forecast & Truth Engines', shortLabel: 'Forecast & Truth' },
  { id: 'Timeline, Harmonics & Flow', shortLabel: 'Timeline & Harmonics' },
  { id: 'Predictive Whale & Bot Suite', shortLabel: 'Predictive & Whales' },
];

export function GrandUnifiedMeshView({
  snapshot,
  onToggleAdapter,
  onRunMetacognitiveAudit,
  onRefreshAllTelemetry,
}: GrandUnifiedMeshViewProps) {
  const { grandUnified, metacognition, summary, telemetryFreshness, hncGears } = snapshot;
  const { wsMesh, chirpBus, mycelium, wiringMatrix, predictiveSuite, powerStation } =
    grandUnified;

  const [category, setCategory] = useState<CategoryFilter>('ALL');
  const [query, setQuery] = useState('');
  const [selectedId, setSelectedId] = useState<string>('bot_shape_scanner');
  const [togglingId, setTogglingId] = useState<string | null>(null);
  const [healing, setHealing] = useState(false);
  const [refreshingFeeds, setRefreshingFeeds] = useState(false);

  const categoryCounts = useMemo(() => {
    const counts: Record<string, number> = { ALL: wiringMatrix.modules.length };
    for (const mod of wiringMatrix.modules) {
      counts[mod.category] = (counts[mod.category] ?? 0) + 1;
    }
    return counts;
  }, [wiringMatrix.modules]);

  const filteredModules = useMemo(() => {
    const q = query.trim().toLowerCase();
    return wiringMatrix.modules.filter((mod) => {
      if (category !== 'ALL' && mod.category !== category) return false;
      if (!q) return true;
      return (
        mod.name.toLowerCase().includes(q) ||
        mod.repoFile.toLowerCase().includes(q) ||
        mod.id.toLowerCase().includes(q) ||
        mod.liveReadout.toLowerCase().includes(q)
      );
    });
  }, [wiringMatrix.modules, category, query]);

  const selectedModule: IntelligenceAdapterNode | undefined = useMemo(() => {
    return (
      wiringMatrix.modules.find((m) => m.id === selectedId) ??
      filteredModules[0] ??
      wiringMatrix.modules[0]
    );
  }, [wiringMatrix.modules, filteredModules, selectedId]);

  async function handleToggle(id: string) {
    setTogglingId(id);
    try {
      await onToggleAdapter(id);
    } finally {
      setTogglingId(null);
    }
  }

  async function handleHealAll() {
    setHealing(true);
    try {
      await onRunMetacognitiveAudit();
    } finally {
      setHealing(false);
    }
  }

  async function handleRefreshFeeds() {
    setRefreshingFeeds(true);
    try {
      await onRefreshAllTelemetry();
    } finally {
      setRefreshingFeeds(false);
    }
  }

  function formatAge(ageMs: number | null, ttlMs: number): string {
    if (ageMs === null) return `sync / ${(ttlMs / 1000).toFixed(0)}s TTL`;
    const sec = ageMs < 1000 ? `${ageMs}ms` : `${(ageMs / 1000).toFixed(1)}s`;
    return `${sec} / ${(ttlMs / 1000).toFixed(0)}s`;
  }

  return (
    <div className="space-y-6">
      {/* Top 4-KPI Brand Glass Interconnectivity & Conservation Summary Strip */}
      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div className="aureon-glass-card aureon-glass-card-mint p-5">
          <div className="text-xs text-[#8ea6b5]">Grand Unified Interconnectivity</div>
          <div
            className={`mt-2 font-mono text-2xl font-semibold tabular-nums ${
              grandUnified.interconnectivityScorePct === 100
                ? 'text-[#4fd1b5]'
                : 'text-amber-300'
            }`}
          >
            {grandUnified.interconnectivityScorePct}%
          </div>
          <div className="mt-1.5 font-mono text-xs tabular-nums text-[#8ea6b5]">
            {summary.running}/{summary.totalComponents} organs ·{' '}
            {wiringMatrix.onlineWiredCount}/{wiringMatrix.totalModules} adapters wired
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">4-Exchange Live WebSocket Mesh</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            {wsMesh.connectedStreams}
            <span className="text-base font-normal text-[#6f8a9c]">
              {' '}
              / {wsMesh.totalStreams} Streams
            </span>
          </div>
          <div className="mt-1.5 font-mono text-xs tabular-nums text-[#4fd1b5]">
            {wsMesh.totalFramesIngested.toLocaleString()} frames · {wsMesh.aggregateCadenceHz.toFixed(2)} Hz cadence
          </div>
        </div>

        <div className="aureon-glass-card aureon-glass-card-gold p-5">
          <div className="text-xs text-[#8ea6b5]">kHz Chirp Bus &amp; Mycelium Mesh</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#e5be67]">
            {chirpBus.totalChirpsEmitted.toLocaleString()}
            <span className="text-base font-normal text-[#6f8a9c]"> 8B Packets</span>
          </div>
          <div className="mt-1.5 font-mono text-xs tabular-nums text-[#8ea6b5]">
            {mycelium.activeSynapses}/{mycelium.totalSynapses} synapses · Γ_mesh{' '}
            {mycelium.meshCoherence.toFixed(4)}
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">Aureon Power Station (4 Relays)</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            ${powerStation.totalSystemEnergyUsd.toLocaleString(undefined, {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}
          </div>
          <div className="mt-1.5 font-mono text-xs tabular-nums text-[#4fd1b5]">
            Mobility {powerStation.systemMobilityPct.toFixed(1)}% · Conserved $
            {powerStation.totalConservedImpactUsd.toLocaleString(undefined, {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}
          </div>
        </div>
      </section>

      {/* 12-Feed Live Telemetry Freshness & Zero-Fake-Data Provenance Matrix */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div>
            <h2 className="text-base font-semibold text-[#edf4f7]">
              Live Telemetry Freshness &amp; Provenance Registry ({telemetryFreshness.freshLiveCount}/
              {telemetryFreshness.totalFeeds} Live Feeds Fresh)
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Freshness score{' '}
              <span className="font-mono tabular-nums text-[#4fd1b5]">
                {telemetryFreshness.freshnessScorePct}%
              </span>{' '}
              · Zero synthetic/fake data:{' '}
              <span className="font-mono text-[#4fd1b5]">
                {telemetryFreshness.zeroFakeDataVerified ? 'VERIFIED (0 MOCK)' : 'ATTENTION'}
              </span>{' '}
              · Stale feeds:{' '}
              <span className="font-mono tabular-nums text-[#edf4f7]">
                {telemetryFreshness.staleCount}
              </span>{' '}
              · HNC Transmission:{' '}
              <span className="font-mono tabular-nums text-[#e5be67]">
                {hncGears.gears.filter((g) => g.status === 'ENGAGED_LOCKED').length}/8 Gears Locked (Λ={hncGears.masterFormula.lambdaTotal.toFixed(4)})
              </span>
            </p>
          </div>

          <button
            type="button"
            disabled={refreshingFeeds}
            onClick={() => void handleRefreshFeeds()}
            className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md border border-[#2a4356] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshingFeeds ? 'animate-spin' : ''}`} />
            {refreshingFeeds ? 'Syncing 12 Live Feeds...' : 'Force Refresh All Live Feeds'}
          </button>
        </div>

        <div className="mt-3 overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                <th className="py-2 pr-3 font-medium">External Live Feed</th>
                <th className="whitespace-nowrap py-2 pr-3 font-medium">Transport</th>
                <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Age / TTL</th>
                <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Records</th>
                <th className="py-2 pr-3 font-medium">Downstream Consumers</th>
                <th className="py-2 pr-3 font-medium">Live Telemetry Proof</th>
                <th className="whitespace-nowrap py-2 text-right font-medium">Freshness</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433]">
              {telemetryFreshness.feeds.map((feed) => (
                <tr key={feed.id} className="hover:bg-[#0f202e]/50">
                  <td className="max-w-[215px] py-2.5 pr-3 align-top">
                    <div className="font-medium leading-snug text-[#edf4f7]">{feed.name}</div>
                    <div
                      className="mt-0.5 truncate font-mono text-[10px] text-[#6f8a9c]"
                      title={feed.endpoint}
                    >
                      {feed.endpoint.replace(/^https?:\/\//, '').replace(/^wss:\/\//, '')}
                    </div>
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 align-top font-mono text-[11px] text-[#8ea6b5]">
                    {feed.transport}
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 text-right align-top font-mono tabular-nums text-[#c2d4df]">
                    {formatAge(feed.ageMs, feed.ttlMs)}
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 text-right align-top font-mono tabular-nums text-[#edf4f7]">
                    {feed.recordsIngested.toLocaleString()}
                  </td>
                  <td className="max-w-[195px] py-2.5 pr-3 align-top font-mono text-[10px] leading-snug text-[#8ea6b5]">
                    {feed.consumers.map((c) => c.replace('organ/', '')).join(' · ')}
                  </td>
                  <td className="max-w-[235px] py-2.5 pr-3 align-top font-mono text-[11px] leading-snug text-[#a9bfcd]">
                    {feed.proofReadout}
                  </td>
                  <td className="whitespace-nowrap py-2.5 text-right align-top font-mono text-[11px]">
                    <span
                      className={
                        feed.status === 'FRESH_LIVE'
                          ? 'text-[#4fd1b5]'
                          : feed.status === 'SYNCING_BOOT'
                            ? 'text-[#e5be67]'
                            : 'text-amber-300'
                      }
                    >
                      {feed.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Section 1: 4-Exchange Real-Time WebSocket Mesh + 8-Byte kHz Chirp Bus & Mycelium Synapses */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-7">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-4">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                Multi-Exchange Real-Time WebSocket Mesh
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Concurrent outbound L2 orderbook and trade streams feeding scanners, flow analyzers, and metacognitive invariants
              </p>
            </div>
            <div className="font-mono text-xs tabular-nums text-[#8ea6b5]">
              Cross-venue BTC spread {predictiveSuite.crossExchangeSpreadBps.toFixed(2)} bps
            </div>
          </div>

          <div className="mt-3 overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2.5 pr-2 font-medium">Venue</th>
                  <th className="py-2.5 pr-2 font-medium">Channels &amp; Downstream Organs</th>
                  <th className="whitespace-nowrap py-2.5 pr-2 text-right font-medium">Frames</th>
                  <th className="whitespace-nowrap py-2.5 pr-2 text-right font-medium">Trades / L2</th>
                  <th className="whitespace-nowrap py-2.5 pr-2 text-right font-medium">Rate</th>
                  <th className="whitespace-nowrap py-2.5 text-right font-medium">State</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {wsMesh.channels.map((ch) => (
                  <tr key={ch.id} className="hover:bg-[#0f202e]/60">
                    <td className="py-3 pr-2 align-top">
                      <div className="whitespace-nowrap font-semibold text-[#edf4f7]">
                        {ch.venue}
                      </div>
                      <div className="mt-0.5 max-w-[108px] truncate font-mono text-[10px] text-[#6f8a9c]" title={ch.endpoint}>
                        {ch.endpoint.replace('wss://', '')}
                      </div>
                    </td>
                    <td className="py-3 pr-2 align-top text-[#8ea6b5]">
                      <div className="break-words text-[11px] leading-snug">{ch.subscribedChannels.join(' · ')}</div>
                      <div className="mt-0.5 break-words font-mono text-[10px] leading-snug text-[#6f8a9c]">
                        {ch.feedsOrgans.map((o) => o.replace('organ/', '')).join(' · ')}
                      </div>
                    </td>
                    <td className="whitespace-nowrap py-3 pr-2 text-right align-top font-mono tabular-nums text-[#edf4f7]">
                      {ch.framesReceived.toLocaleString()}
                    </td>
                    <td className="whitespace-nowrap py-3 pr-2 text-right align-top font-mono tabular-nums text-[#a9bfcd]">
                      {ch.tradesIngested.toLocaleString()} / {ch.bookUpdates.toLocaleString()}
                    </td>
                    <td className="whitespace-nowrap py-3 pr-2 text-right align-top font-mono tabular-nums text-[#e5be67]">
                      {ch.cadenceHz.toFixed(2)} Hz
                    </td>
                    <td className="whitespace-nowrap py-3 text-right align-top font-mono text-[11px]">
                      <span className={ch.connected ? 'text-[#4fd1b5]' : 'text-amber-300'}>
                        {ch.connected ? 'ONLINE' : 'SYNCING'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* 12 Mycelium Synapse Bridges */}
          <div className="mt-5 border-t border-[#1a2f40] pt-4">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <h3 className="text-sm font-semibold text-[#edf4f7]">
                Active Mycelium Neural Synapses ({mycelium.activeSynapses}/{mycelium.totalSynapses})
              </h3>
              <span className="font-mono text-xs tabular-nums text-[#8ea6b5]">
                {mycelium.totalPacketsRouted.toLocaleString()} packets bridged
              </span>
            </div>

            <div className="mt-2.5 max-h-56 overflow-y-auto pr-1">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                    <th className="py-2 pr-3 font-medium">Source → Target Organ</th>
                    <th className="py-2 pr-3 font-medium">Bus Layer</th>
                    <th className="py-2 pr-3 font-medium">Latest Telemetry Payload</th>
                    <th className="py-2 text-right font-medium">Strength</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#132433]">
                  {mycelium.synapses.map((syn) => (
                    <tr key={syn.id}>
                      <td className="py-2 pr-3 font-mono text-[11px] text-[#edf4f7]">
                        {syn.fromModule} → {syn.toModule}
                      </td>
                      <td className="py-2 pr-3 text-[11px] text-[#8ea6b5]">
                        {syn.busLayer} · <span className="font-mono tabular-nums">{syn.frequencyHz} Hz</span>
                      </td>
                      <td className="py-2 pr-3 font-mono text-[11px] text-[#a9bfcd]">
                        {syn.lastPayload}
                      </td>
                      <td className="py-2 text-right font-mono tabular-nums text-[#4fd1b5]">
                        {(syn.signalStrength * 100).toFixed(1)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Right Column: kHz Chirp Bus 8-Byte Hex Stream + Aureon Power Station 4-Relay Conservation */}
        <div className="flex flex-col gap-6 xl:col-span-5">
          <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
            <div className="flex items-start justify-between gap-3 border-b border-[#1a2f40] pb-3">
              <div>
                <h2 className="text-base font-semibold text-[#edf4f7]">
                  kHz Chirp Bus — 8-Byte Harmonic Stream
                </h2>
                <p className="mt-0.5 text-xs text-[#8ea6b5]">
                  Ultra-low-latency 8-byte hex packets (0xA5 magic header) across {chirpBus.activeChannels} channels
                </p>
              </div>
              <span className="whitespace-nowrap shrink-0 font-mono text-xs tabular-nums text-[#e5be67]">
                {chirpBus.chirpsPerSec.toFixed(1)} pkt/s
              </span>
            </div>

            <div className="mt-3 max-h-52 divide-y divide-[#132433] overflow-y-auto pr-1">
              {chirpBus.recentPackets.map((pkt) => (
                <div key={pkt.id} className="py-2 text-xs">
                  <div className="flex items-center justify-between gap-2 font-mono text-[11px] tabular-nums">
                    <span className="font-semibold text-[#4fd1b5]">0x{pkt.packetHex8B}</span>
                    <span className="text-[#e5be67]">
                      {pkt.chirpType} · {pkt.frequencyHz} Hz
                    </span>
                  </div>
                  <div className="mt-0.5 flex items-center justify-between gap-2 text-[11px] text-[#8ea6b5]">
                    <span className="truncate font-mono">
                      {pkt.sourceOrgan} → {pkt.targetOrgan}
                    </span>
                    <span className="shrink-0 font-mono tabular-nums text-[#a9bfcd]">
                      {pkt.symbol} · conf {(pkt.confidence * 100).toFixed(0)}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Aureon Power Station 4-Relay Distribution */}
          <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
            <div className="flex items-start justify-between gap-3 border-b border-[#1a2f40] pb-3">
              <div>
                <h2 className="text-base font-semibold text-[#edf4f7]">
                  Aureon Power Station — 4-Relay Energy Grid
                </h2>
                <p className="mt-0.5 text-xs text-[#8ea6b5]">
                  Energy conserved: generated ${powerStation.energyGeneratedUsd.toFixed(2)} · drains blocked ${powerStation.drainsBlockedUsd.toFixed(2)}
                </p>
              </div>
              <span className="whitespace-nowrap shrink-0 font-mono text-xs tabular-nums text-[#4fd1b5]">
                {powerStation.status} · Eff {powerStation.efficiencyPct.toFixed(1)}%
              </span>
            </div>

            <div className="mt-3 overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                    <th className="py-2 pr-2 font-medium">Relay</th>
                    <th className="py-2 pr-2 text-right font-medium">Total Energy</th>
                    <th className="py-2 pr-2 text-right font-medium">Deployed</th>
                    <th className="py-2 pr-2 text-right font-medium">Mobility</th>
                    <th className="py-2 text-right font-medium">Feed</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#132433]">
                  {powerStation.relays.map((r) => (
                    <tr key={r.relay}>
                      <td className="py-2 pr-2 font-mono text-[#edf4f7]">
                        {r.relay}{' '}
                        <span className="font-sans text-[#8ea6b5]">· {r.exchange}</span>
                      </td>
                      <td className="py-2 pr-2 text-right font-mono tabular-nums text-[#edf4f7]">
                        ${r.totalEnergyUsd.toLocaleString(undefined, {
                          minimumFractionDigits: 2,
                          maximumFractionDigits: 2,
                        })}
                      </td>
                      <td className="py-2 pr-2 text-right font-mono tabular-nums text-[#a9bfcd]">
                        ${r.deployedEnergyUsd.toLocaleString(undefined, {
                          minimumFractionDigits: 2,
                          maximumFractionDigits: 2,
                        })}
                      </td>
                      <td className="py-2 pr-2 text-right font-mono tabular-nums text-[#e5be67]">
                        {r.mobilityPct.toFixed(1)}% ({r.mobilityTier})
                      </td>
                      <td className="py-2 text-right font-mono text-[11px]">
                        <span className={r.feedConnected ? 'text-[#4fd1b5]' : 'text-amber-300'}>
                          {r.feedConnected ? 'LIVE' : 'SYNC'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      {/* Section 2: 48-Module Repository Intelligence & Daemon Wiring Matrix */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div>
            <h2 className="text-base font-semibold text-[#edf4f7]">
              Unified Repository Intelligence Wiring Matrix ({wiringMatrix.onlineWiredCount}/
              {wiringMatrix.totalModules} Wired Online)
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              {wiringMatrix.previouslyUnwiredFixedCount} previously unwired or partial repository modules brought online · Consensus:{' '}
              <span className="font-mono text-[#edf4f7]">
                {wiringMatrix.consensusDirection} ({wiringMatrix.consensusScore >= 0 ? '+' : ''}
                {wiringMatrix.consensusScore.toFixed(4)})
              </span>{' '}
              · Organism Integrity:{' '}
              <span
                className={`font-mono tabular-nums ${
                  metacognition.overallIntegrityPct === 100
                    ? 'text-[#4fd1b5]'
                    : 'text-amber-300'
                }`}
              >
                {metacognition.overallIntegrityPct}%
              </span>
            </p>
          </div>

          <button
            type="button"
            disabled={healing}
            onClick={() => void handleHealAll()}
            className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md bg-[#e5be67] px-3.5 py-2 text-xs font-semibold text-[#061119] transition hover:bg-[#f0ce81] disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${healing ? 'animate-spin' : ''}`} />
            {healing ? 'Running Mesh Diagnostic...' : 'Run Full Mesh Self-Test & Auto-Heal'}
          </button>
        </div>

        {/* Interactive Filter Toolbar: Segmented Category Controls + Live Search Input */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <div
            className="flex flex-wrap items-center gap-1 rounded-md border border-[#1a2f40] bg-[#07131d] p-1"
            role="tablist"
            aria-label="Filter intelligence modules by architectural layer"
          >
            {CATEGORY_TABS.map((tab) => {
              const active = category === tab.id;
              const cnt = categoryCounts[tab.id] ?? 0;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => setCategory(tab.id)}
                  className={`whitespace-nowrap shrink-0 rounded px-2.5 py-1.5 text-xs font-medium transition ${
                    active
                      ? 'bg-[#173042] text-[#edf4f7]'
                      : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                  }`}
                >
                  {tab.shortLabel}{' '}
                  <span className="font-mono tabular-nums text-[11px] opacity-80">({cnt})</span>
                </button>
              );
            })}
          </div>

          <div className="relative min-w-[240px] flex-1 sm:max-w-xs">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#6f8a9c]" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              aria-label="Search 48 repository intelligence modules"
              placeholder="Search module, repo path, or telemetry..."
              className="w-full rounded-md border border-[#22394c] bg-[#061119] py-1.5 pl-8 pr-8 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none"
            />
            {query && (
              <button
                type="button"
                aria-label="Clear search query"
                onClick={() => setQuery('')}
                className="absolute right-2 top-1/2 -translate-y-1/2 text-[#8ea6b5] hover:text-[#edf4f7]"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>

        {/* Selected Adapter Dependency & Signal Inspector Bar */}
        {selectedModule && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-4 border-y border-[#172b3b] py-3 text-xs">
            <div className="space-y-0.5">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-semibold text-[#edf4f7]">{selectedModule.name}</span>
                <span className="text-[#536c7d]">·</span>
                <span className="font-mono text-[#4fd1b5]">{selectedModule.repoFile}</span>
                <span className="text-[#536c7d]">·</span>
                <span className="text-[#8ea6b5]">
                  Legacy repo state: {selectedModule.previousRepoStatus} →{' '}
                  <span
                    className={
                      selectedModule.liveStatus === 'ONLINE_WIRED'
                        ? 'font-mono text-[#4fd1b5]'
                        : 'font-mono text-amber-300'
                    }
                  >
                    {selectedModule.liveStatus}
                  </span>
                </span>
              </div>
              <div className="text-[#8ea6b5]">
                Upstream ({selectedModule.activeUpstreamCount}/{selectedModule.upstreamFeeds.length} active · DAG input{' '}
                <span className="font-mono tabular-nums text-[#4fd1b5]">
                  {selectedModule.upstreamSignalInput >= 0 ? '+' : ''}
                  {selectedModule.upstreamSignalInput.toFixed(3)}
                </span>
                ):{' '}
                <span className="font-mono text-[#c2d4df]">
                  {selectedModule.upstreamFeeds.join(' · ')}
                </span>{' '}
                → Downstream:{' '}
                <span className="font-mono text-[#e5be67]">
                  {selectedModule.downstreamTargets.join(' · ')}
                </span>
              </div>
            </div>
            <div className="font-mono text-xs tabular-nums text-[#8ea6b5]">
              {selectedModule.frequencyHz} Hz · {selectedModule.packetsEmitted.toLocaleString()} packets
            </div>
          </div>
        )}

        {/* High-Density 48-Module Data Grid */}
        {filteredModules.length === 0 ? (
          <div className="mt-4 py-8 text-center text-xs text-[#8ea6b5]">
            <p>No intelligence adapters match the current category and search filter.</p>
            <button
              type="button"
              onClick={() => {
                setCategory('ALL');
                setQuery('');
              }}
              className="mt-3 rounded-md border border-[#2a4356] bg-[#0f202e] px-3.5 py-1.5 text-xs font-medium text-[#edf4f7] hover:border-[#4fd1b5]"
            >
              Clear Filters
            </button>
          </div>
        ) : (
          <div className="mt-3 max-h-[440px] overflow-auto">
            <table className="w-full min-w-[920px] border-collapse text-left text-xs">
              <thead className="sticky top-0 bg-[#0b1823]">
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2.5 pr-3 font-medium">Module &amp; Repository Path</th>
                  <th className="py-2.5 pr-3 font-medium">Layer</th>
                  <th className="py-2.5 pr-3 font-medium">Wiring Upgrade</th>
                  <th className="py-2.5 pr-3 font-medium">Live Telemetry Readout</th>
                  <th className="py-2.5 pr-3 text-right font-medium">Signal / Conf</th>
                  <th className="py-2.5 pr-3 text-right font-medium">Verdict</th>
                  <th className="py-2.5 text-right font-medium">Control</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {filteredModules.map((mod) => {
                  const isSelected = selectedModule?.id === mod.id;
                  const isBusy = togglingId === mod.id;
                  return (
                    <tr
                      key={mod.id}
                      onClick={() => setSelectedId(mod.id)}
                      className={`cursor-pointer transition ${
                        isSelected ? 'bg-[#112433]/80' : 'hover:bg-[#0f202e]/60'
                      }`}
                    >
                      <td className="py-2.5 pr-3">
                        <div className="font-medium text-[#edf4f7]">{mod.name}</div>
                        <div className="font-mono text-[10px] text-[#6f8a9c]">{mod.repoFile}</div>
                      </td>
                      <td className="py-2.5 pr-3 text-[#8ea6b5]">
                        {mod.category} ·{' '}
                        <span className="font-mono tabular-nums text-[11px]">
                          {mod.frequencyHz} Hz
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-[11px]">
                        <div>
                          <span className="text-[#6f8a9c]">{mod.previousRepoStatus}</span> →{' '}
                          <span
                            className={
                              mod.liveStatus === 'ONLINE_WIRED'
                                ? 'text-[#4fd1b5]'
                                : 'text-amber-300'
                            }
                          >
                            {mod.liveStatus}
                          </span>
                        </div>
                        <div className="text-[10px] tabular-nums text-[#8ea6b5]">
                          Up {mod.activeUpstreamCount}/{mod.upstreamFeeds.length} · in{' '}
                          {mod.upstreamSignalInput >= 0 ? '+' : ''}
                          {mod.upstreamSignalInput.toFixed(3)}
                        </div>
                      </td>
                      <td className="py-2.5 pr-3 font-mono text-[11px] text-[#c2d4df]">
                        {mod.liveReadout}
                      </td>
                      <td className="py-2.5 pr-3 text-right font-mono tabular-nums">
                        <span
                          className={
                            mod.signalScore > 0.05
                              ? 'text-[#4fd1b5]'
                              : mod.signalScore < -0.05
                                ? 'text-rose-300'
                                : 'text-[#edf4f7]'
                          }
                        >
                          {mod.signalScore >= 0 ? '+' : ''}
                          {mod.signalScore.toFixed(3)}
                        </span>{' '}
                        <span className="text-[#6f8a9c]">
                          / {(mod.confidence * 100).toFixed(0)}%
                        </span>
                      </td>
                      <td className="py-2.5 pr-3 text-right font-mono text-[11px] text-[#e5be67]">
                        {mod.verdict}
                      </td>
                      <td
                        className="py-2.5 text-right"
                        onClick={(e) => {
                          e.stopPropagation();
                        }}
                      >
                        <button
                          type="button"
                          disabled={isBusy}
                          aria-label={`${mod.liveStatus === 'ONLINE_WIRED' ? 'Pause' : 'Resume'} ${mod.name} adapter`}
                          onClick={() => void handleToggle(mod.id)}
                          className="whitespace-nowrap shrink-0 rounded border border-[#264055] bg-[#07131d] px-2.5 py-1 text-[11px] font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
                        >
                          {mod.liveStatus === 'ONLINE_WIRED' ? 'Pause Adapter' : 'Resume Adapter'}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Section 3: Predictive Bot Shape / Moby Dick 3-Harpoon Matrix + Animal Momentum Scanners */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-7">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                Bot Shape Classifier &amp; Moby Dick 3-Harpoon Gate
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Live 30s multi-exchange trade cadence classification and Batten Matrix 4th-pass execution readiness
              </p>
            </div>
            <span className="font-mono text-xs tabular-nums text-[#4fd1b5]">
              {predictiveSuite.threeHarpoonLockCount}/4 symbols at 3-Harpoon lock
            </span>
          </div>

          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[540px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2 pr-3 font-medium">Symbol / Venue</th>
                  <th className="py-2 pr-3 font-medium">Bot Classification</th>
                  <th className="py-2 pr-3 text-right font-medium">Cadence / Fills</th>
                  <th className="py-2 pr-3 text-right font-medium">Buy Ratio</th>
                  <th className="py-2 pr-3 text-right font-medium">Harpoons</th>
                  <th className="py-2 text-right font-medium">Batten 4th-Pass</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {predictiveSuite.botShapes.map((bot) => (
                  <tr key={bot.symbol}>
                    <td className="py-2.5 pr-3 font-mono text-[#edf4f7]">
                      {bot.symbol} <span className="text-[#6f8a9c]">· {bot.venue}</span>
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-[11px] text-[#e5be67]">
                      {bot.classification}
                    </td>
                    <td className="py-2.5 pr-3 text-right font-mono tabular-nums text-[#a9bfcd]">
                      {bot.measuredFreqHz.toFixed(2)} Hz ({bot.activityCount})
                    </td>
                    <td className="py-2.5 pr-3 text-right font-mono tabular-nums text-[#edf4f7]">
                      {(bot.buyRatio * 100).toFixed(1)}%
                    </td>
                    <td className="py-2.5 pr-3 text-right font-mono tabular-nums text-[#4fd1b5]">
                      {bot.harpoonCount}/3 · ETA {bot.nextWaveEtaSec.toFixed(1)}s
                    </td>
                    <td className="py-2.5 text-right font-mono text-[11px]">
                      <span
                        className={
                          bot.battenFourthPass === 'READY_EXECUTE'
                            ? 'text-[#4fd1b5]'
                            : 'text-[#8ea6b5]'
                        }
                      >
                        {bot.battenFourthPass}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-5">
          <div className="border-b border-[#1a2f40] pb-3">
            <h2 className="text-base font-semibold text-[#edf4f7]">
              Animal Momentum Scanners (741 Hz)
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Wolf Pack, Lion Hunt, Ant Colony, and Hummingbird microstructure detectors
            </p>
          </div>

          <div className="mt-2 divide-y divide-[#132433]">
            {predictiveSuite.animalScanners.map((anim) => (
              <div key={anim.scanner} className="py-3 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold text-[#edf4f7]">
                    {anim.scanner}{' '}
                    <span className="font-mono text-[11px] font-normal text-[#6f8a9c]">
                      · {anim.targetSymbol}
                    </span>
                  </span>
                  <span className="font-mono text-[11px] tabular-nums text-[#4fd1b5]">
                    {anim.state} · {(anim.intensity * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="mt-1 text-[#8ea6b5]">{anim.leadDetail}</div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
