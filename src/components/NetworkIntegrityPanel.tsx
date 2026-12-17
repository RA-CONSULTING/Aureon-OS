import { useMemo, useState } from 'react';
import { Activity, ArrowRight, RefreshCw, Search } from 'lucide-react';
import type {
  ComponentHeartbeatStatus,
  ComponentNetworkHeartbeat,
  ComponentTransportKind,
  NetworkIntegritySnapshot,
  OrganismSnapshot,
  WebSocketLatencyMethod,
  WebSocketMeshChannel,
} from '../types';

interface NetworkIntegrityPanelProps {
  networkIntegrity: NetworkIntegritySnapshot;
  onToggleComponent: (name: string) => Promise<void>;
  onRunAutoHeal: () => Promise<void>;
  onSnapshotUpdate?: (snapshot: OrganismSnapshot) => void;
}

type SegmentFilter =
  | 'ALL'
  | 'WEBSOCKET'
  | 'HTTPS'
  | 'INTERNAL_SSE'
  | 'SAFETY_GATED'
  | 'INTERRUPTED';

const ALL_LAYERS = [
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

function formatAgeMs(ageMs: number | null): string {
  if (ageMs === null || !Number.isFinite(ageMs)) return '—';
  if (ageMs < 1000) return `${Math.round(ageMs)} ms`;
  if (ageMs < 60_000) return `${(ageMs / 1000).toFixed(1)} s`;
  return `${(ageMs / 60_000).toFixed(1)} m`;
}

function formatIsoClock(iso: string | null): string {
  if (!iso) return '—';
  const parsed = Date.parse(iso);
  if (!Number.isFinite(parsed)) return '—';
  return new Date(parsed).toLocaleTimeString('en-GB', { hour12: false });
}

function formatLatencyMethod(method: WebSocketLatencyMethod): string {
  switch (method) {
    case 'PING_PONG_RTT':
      return 'Ping-Pong RTT';
    case 'EXCHANGE_FRAME_TRANSIT':
      return 'Wire Frame Transit';
    case 'HANDSHAKE_RTT':
      return 'TLS Handshake RTT';
    default:
      return 'Awaiting Frame';
  }
}

function formatTransportLabel(kind: ComponentTransportKind): string {
  switch (kind) {
    case 'WEBSOCKET_STREAM':
      return 'WebSocket Stream';
    case 'HTTPS_POLL':
      return 'HTTPS Live Poll';
    case 'SSE_BRIDGE':
      return 'SSE Stream Bridge';
    case 'HOST_RUNTIME':
      return 'Host Runtime';
    default:
      return 'Internal Bus';
  }
}

function formatHeartbeatStatus(status: ComponentHeartbeatStatus): {
  label: string;
  flowLabel: string;
  colorClass: string;
} {
  switch (status) {
    case 'HEARTBEAT_OK':
      return {
        label: 'HEARTBEAT OK',
        flowLabel: 'Continuous',
        colorClass: 'text-[#4fd1b5]',
      };
    case 'SAFETY_GATED':
      return {
        label: 'SAFETY GATED',
        flowLabel: 'Guarded Hold',
        colorClass: 'text-[#e5be67]',
      };
    case 'UPSTREAM_DEGRADED':
      return {
        label: 'UPSTREAM DEGRADED',
        flowLabel: 'Interrupted',
        colorClass: 'text-amber-400',
      };
    case 'HEARTBEAT_STALE':
      return {
        label: 'HEARTBEAT STALE',
        flowLabel: 'Interrupted',
        colorClass: 'text-amber-400',
      };
    default:
      return {
        label: 'HALTED',
        flowLabel: 'Interrupted',
        colorClass: 'text-rose-400',
      };
  }
}

function LatencySparkline({ samples, connected }: { samples: number[]; connected: boolean }) {
  if (samples.length === 0) {
    return (
      <svg
        viewBox="0 0 120 26"
        className="h-6 w-28 shrink-0"
        aria-label="Awaiting latency samples"
      >
        <line
          x1="2"
          y1="13"
          x2="118"
          y2="13"
          stroke="#1f3749"
          strokeWidth="1.2"
          strokeDasharray="3 3"
        />
      </svg>
    );
  }

  const pts = samples.length === 1 ? [samples[0], samples[0]] : samples;
  const minVal = Math.min(...pts);
  const maxVal = Math.max(...pts);
  const span = Math.max(4, maxVal - minVal);

  const coords = pts.map((val, idx) => {
    const x = 3 + (idx / (pts.length - 1)) * 114;
    const norm = (val - minVal) / span;
    const y = 22 - norm * 17;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  });

  const lastCoord = coords[coords.length - 1].split(',');
  const strokeColor = connected ? '#4fd1b5' : '#e5be67';

  return (
    <svg
      viewBox="0 0 120 26"
      className="h-6 w-28 shrink-0"
      aria-label={`Rolling latency sparkline (${samples.length} samples)`}
    >
      <polyline
        fill="none"
        stroke={strokeColor}
        strokeWidth="1.6"
        strokeLinejoin="round"
        strokeLinecap="round"
        points={coords.join(' ')}
      />
      <circle
        cx={Number(lastCoord[0])}
        cy={Number(lastCoord[1])}
        r="2.2"
        fill={strokeColor}
      />
    </svg>
  );
}

export function NetworkIntegrityPanel({
  networkIntegrity,
  onToggleComponent,
  onRunAutoHeal,
  onSnapshotUpdate,
}: NetworkIntegrityPanelProps) {
  const [segment, setSegment] = useState<SegmentFilter>('ALL');
  const [layerFilter, setLayerFilter] = useState<string>('ALL');
  const [streamFilter, setStreamFilter] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedName, setSelectedName] = useState<string>('organ/market_stream_feeder');
  const [probing, setProbing] = useState<boolean>(false);
  const [healing, setHealing] = useState<boolean>(false);
  const [togglingName, setTogglingName] = useState<string | null>(null);

  const counts = useMemo(() => {
    const list = networkIntegrity.componentHeartbeats;
    let ws = 0;
    let https = 0;
    let internalSse = 0;
    let interrupted = 0;
    for (const item of list) {
      if (item.primaryTransport === 'WEBSOCKET_STREAM') ws += 1;
      else if (item.primaryTransport === 'HTTPS_POLL') https += 1;
      else internalSse += 1;

      if (item.continuityStatus === 'FLOW_INTERRUPTED') {
        interrupted += 1;
      }
    }
    return { ws, https, internalSse, interrupted };
  }, [networkIntegrity.componentHeartbeats]);

  const filteredComponents = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return networkIntegrity.componentHeartbeats.filter((comp) => {
      if (segment === 'WEBSOCKET' && comp.primaryTransport !== 'WEBSOCKET_STREAM') return false;
      if (segment === 'HTTPS' && comp.primaryTransport !== 'HTTPS_POLL') return false;
      if (
        segment === 'INTERNAL_SSE' &&
        comp.primaryTransport !== 'INTERNAL_BUS' &&
        comp.primaryTransport !== 'SSE_BRIDGE' &&
        comp.primaryTransport !== 'HOST_RUNTIME'
      ) {
        return false;
      }
      if (segment === 'SAFETY_GATED' && comp.heartbeatStatus !== 'SAFETY_GATED') return false;
      if (segment === 'INTERRUPTED' && comp.continuityStatus !== 'FLOW_INTERRUPTED') return false;

      if (layerFilter !== 'ALL' && comp.layer !== layerFilter) return false;
      if (streamFilter && !comp.boundStreams.includes(streamFilter)) return false;

      if (q) {
        const hay = `${comp.order} ${comp.name} ${comp.layer} ${comp.primaryTransport} ${comp.boundStreams.join(' ')} ${comp.statusDetail}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [networkIntegrity.componentHeartbeats, segment, layerFilter, streamFilter, searchQuery]);

  const selectedComponent: ComponentNetworkHeartbeat | undefined = useMemo(
    () =>
      networkIntegrity.componentHeartbeats.find((c) => c.name === selectedName) ??
      filteredComponents[0] ??
      networkIntegrity.componentHeartbeats[0],
    [networkIntegrity.componentHeartbeats, filteredComponents, selectedName]
  );

  async function handleProbeLatency() {
    setProbing(true);
    try {
      const res = await fetch('/api/network/probe', { method: 'POST' });
      if (res.ok) {
        const data = (await res.json()) as { snapshot?: OrganismSnapshot };
        if (data.snapshot && onSnapshotUpdate) {
          onSnapshotUpdate(data.snapshot);
        }
      }
    } finally {
      setProbing(false);
    }
  }

  async function handleAutoHealFlow() {
    setHealing(true);
    try {
      await onRunAutoHeal();
    } finally {
      setHealing(false);
    }
  }

  async function handleRowToggle(name: string) {
    setTogglingName(name);
    try {
      await onToggleComponent(name);
    } finally {
      setTogglingName(null);
    }
  }

  function resetAllFilters() {
    setSegment('ALL');
    setLayerFilter('ALL');
    setStreamFilter(null);
    setSearchQuery('');
  }

  const hasInterrupted = counts.interrupted > 0 || !networkIntegrity.continuousFlowVerified;

  return (
    <section
      aria-labelledby="network-integrity-heading"
      className="rounded-lg border border-[#1a2f40] bg-[#0b1823]"
    >
      {/* Section Header & Primary Actions */}
      <div className="flex flex-col justify-between gap-4 border-b border-[#1a2f40] px-5 py-4 sm:px-6 lg:flex-row lg:items-center">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2.5">
            <Activity className="h-4 w-4 shrink-0 text-[#4fd1b5]" />
            <h2
              id="network-integrity-heading"
              className="text-base font-semibold tracking-tight text-[#edf4f7]"
            >
              Network Integrity
            </h2>
            <span className="text-xs text-[#536c7d]" aria-hidden="true">
              ·
            </span>
            <span
              className={`font-mono text-xs tabular-nums ${
                networkIntegrity.status === 'CONTINUOUS_OPTIMAL'
                  ? 'text-[#4fd1b5]'
                  : networkIntegrity.status === 'DEGRADED_FLOW'
                    ? 'text-amber-400'
                    : 'text-rose-400'
              }`}
            >
              {networkIntegrity.status === 'CONTINUOUS_OPTIMAL'
                ? 'Continuous Data Flow Verified'
                : networkIntegrity.status === 'DEGRADED_FLOW'
                  ? 'Degraded Upstream Flow Detected'
                  : 'Organism Data Flow Halted'}
            </span>
          </div>
          <p className="mt-1 max-w-3xl text-xs text-[#8ea6b5]">
            Real-time WebSocket connection health, measured round-trip latency, and 1.0 Hz heartbeat continuity across all {networkIntegrity.totalComponents} Master Launcher components.
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2.5">
          <button
            type="button"
            disabled={probing}
            onClick={() => void handleProbeLatency()}
            className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md border border-[#2a4559] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${probing ? 'animate-spin' : ''}`} />
            {probing ? 'Probing RTT...' : 'Probe Latency'}
          </button>

          <button
            type="button"
            disabled={healing}
            onClick={() => void handleAutoHealFlow()}
            className={`inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md px-3.5 py-2 text-xs font-medium transition disabled:opacity-50 ${
              hasInterrupted
                ? 'bg-[#e5be67] font-semibold text-[#061119] hover:bg-[#f0ce81]'
                : 'border border-[#2a4559] bg-[#0f202e] text-[#edf4f7] hover:border-[#4fd1b5]'
            }`}
          >
            {healing ? 'Healing Flow...' : 'Auto-Heal Flow'}
          </button>
        </div>
      </div>

      {/* High-Density Network KPI Strip */}
      <div className="grid grid-cols-1 divide-y divide-[#1a2f40] border-b border-[#1a2f40] sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-5 lg:divide-x">
        <div className="px-5 py-3.5">
          <div className="text-xs text-[#8ea6b5]">Network Continuity</div>
          <div className="mt-0.5 font-mono text-lg font-semibold tabular-nums text-[#edf4f7]">
            {networkIntegrity.overallScorePct}%
          </div>
          <div className="mt-0.5 whitespace-nowrap font-mono text-[11px] tabular-nums text-[#4fd1b5]">
            {networkIntegrity.heartbeatOkCount + networkIntegrity.safetyGatedCount}/{networkIntegrity.totalComponents} verified paths
          </div>
        </div>

        <div className="px-5 py-3.5">
          <div className="text-xs text-[#8ea6b5]">WebSocket Mesh</div>
          <div className="mt-0.5 font-mono text-lg font-semibold tabular-nums text-[#edf4f7]">
            {networkIntegrity.wsConnectedCount}/{networkIntegrity.wsTotalCount} Live
          </div>
          <div className="mt-0.5 whitespace-nowrap font-mono text-[11px] tabular-nums text-[#8ea6b5]">
            SSE stream clients: {networkIntegrity.sseSubscribersActive}
          </div>
        </div>

        <div className="px-5 py-3.5">
          <div className="text-xs text-[#8ea6b5]">Mean / P95 WS Latency</div>
          <div className="mt-0.5 font-mono text-lg font-semibold tabular-nums text-[#4fd1b5]">
            {networkIntegrity.meanWsLatencyMs !== null
              ? `${networkIntegrity.meanWsLatencyMs} ms`
              : 'Syncing'}
          </div>
          <div className="mt-0.5 whitespace-nowrap font-mono text-[11px] tabular-nums text-[#8ea6b5]">
            P95 {networkIntegrity.p95WsLatencyMs !== null ? `${networkIntegrity.p95WsLatencyMs}ms` : '—'} · ±{networkIntegrity.wsJitterMs ?? 0}ms jitter
          </div>
        </div>

        <div className="px-5 py-3.5">
          <div className="text-xs text-[#8ea6b5]">Component Heartbeats</div>
          <div className="mt-0.5 font-mono text-lg font-semibold tabular-nums text-[#edf4f7]">
            {networkIntegrity.heartbeatOkCount} OK
          </div>
          <div className="mt-0.5 whitespace-nowrap font-mono text-[11px] tabular-nums text-[#8ea6b5]">
            {networkIntegrity.safetyGatedCount} safety-gated · {counts.interrupted} interrupted
          </div>
        </div>

        <div className="px-5 py-3.5">
          <div className="text-xs text-[#8ea6b5]">Bus Loop & Probe</div>
          <div className="mt-0.5 font-mono text-lg font-semibold tabular-nums text-[#edf4f7]">
            {networkIntegrity.internalBusLoopMs.toFixed(2)} ms
          </div>
          <div className="mt-0.5 whitespace-nowrap font-mono text-[11px] tabular-nums text-[#8ea6b5]">
            Probe #{networkIntegrity.probeCount} · {formatIsoClock(networkIntegrity.lastProbeAt)}
          </div>
        </div>
      </div>

      {/* 4 Live Exchange WebSocket Channels */}
      <div className="grid grid-cols-1 divide-y divide-[#1a2f40] border-b border-[#1a2f40] md:grid-cols-2 md:divide-y-0 xl:grid-cols-4 xl:divide-x">
        {networkIntegrity.wsChannels.map((ch: WebSocketMeshChannel) => {
          const isFiltered = streamFilter === ch.id;
          const boundCount = networkIntegrity.componentHeartbeats.filter((c) =>
            c.boundStreams.includes(ch.id)
          ).length;

          return (
            <div key={ch.id} className="flex flex-col justify-between p-4 sm:px-5">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span
                      className={`h-2 w-2 shrink-0 rounded-full ${
                        ch.connected ? 'bg-[#4fd1b5]' : 'bg-amber-400'
                      }`}
                      aria-hidden="true"
                    />
                    <span className="text-sm font-semibold text-[#edf4f7]">{ch.venue}</span>
                  </div>
                  <span
                    className={`font-mono text-[11px] tabular-nums ${
                      ch.connected ? 'text-[#4fd1b5]' : 'text-amber-400'
                    }`}
                  >
                    {ch.connected ? 'CONNECTED' : 'RECONNECTING'}
                  </span>
                </div>

                <div className="mt-0.5 truncate font-mono text-[11px] text-[#6f8a9c]">
                  {ch.endpoint}
                </div>

                <div className="mt-3 flex items-end justify-between gap-3">
                  <div>
                    <div className="font-mono text-xl font-semibold tabular-nums text-[#edf4f7]">
                      {ch.latencyMs !== null ? `${ch.latencyMs} ms` : 'Syncing'}
                    </div>
                    <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
                      {formatLatencyMethod(ch.latencyMethod)}
                    </div>
                  </div>
                  <LatencySparkline
                    samples={ch.recentLatenciesMs}
                    connected={ch.connected}
                  />
                </div>
              </div>

              <div className="mt-2.5 border-t border-[#132433] pt-2 font-mono text-[11px] tabular-nums text-[#8ea6b5]">
                <div className="flex items-center justify-between gap-2 whitespace-nowrap">
                  <span>P95 {ch.p95LatencyMs !== null ? `${ch.p95LatencyMs}ms` : '—'}</span>
                  <span>±{ch.jitterMs ?? 0}ms</span>
                  <span>{ch.cadenceHz.toFixed(1)} Hz</span>
                </div>
                <div className="mt-1 flex items-center justify-between gap-2 whitespace-nowrap text-[#6f8a9c]">
                  <span>{ch.framesReceived.toLocaleString()} frames</span>
                  <span>Age {formatAgeMs(ch.frameAgeMs)}</span>
                  <span>RC {ch.reconnectCount}</span>
                </div>
                <div className="mt-1.5 flex items-center justify-between gap-2">
                  <span className="truncate text-[10px] text-[#8ea6b5]">
                    {ch.subscribedChannels.join(' · ')}
                  </span>
                  <button
                    type="button"
                    onClick={() =>
                      setStreamFilter((prev) => (prev === ch.id ? null : ch.id))
                    }
                    className={`whitespace-nowrap shrink-0 text-[11px] font-medium underline-offset-4 hover:underline ${
                      isFiltered ? 'text-[#e5be67]' : 'text-[#4fd1b5]'
                    }`}
                  >
                    {isFiltered ? 'Clear Filter' : `${boundCount} organs`}
                  </button>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Filter & Search Toolbar for All 80 Master Launcher Components */}
      <div className="space-y-2.5 border-b border-[#1a2f40] bg-[#08131d] px-4 py-3 sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-2.5">
          <div
            className="flex flex-wrap items-center gap-1 rounded-md border border-[#1a2f40] bg-[#061119] p-1"
            role="tablist"
            aria-label="Filter components by transport or heartbeat status"
          >
            {(
              [
                { id: 'ALL', label: `All (${networkIntegrity.totalComponents})` },
                { id: 'WEBSOCKET', label: `WS Fed (${counts.ws})` },
                { id: 'HTTPS', label: `HTTPS (${counts.https})` },
                { id: 'INTERNAL_SSE', label: `Bus & SSE (${counts.internalSse})` },
                { id: 'SAFETY_GATED', label: `Safety-Gated (${networkIntegrity.safetyGatedCount})` },
                { id: 'INTERRUPTED', label: `Interrupted (${counts.interrupted})` },
              ] as Array<{ id: SegmentFilter; label: string }>
            ).map((tab) => {
              const active = segment === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => setSegment(tab.id)}
                  className={`whitespace-nowrap shrink-0 rounded px-2.5 py-1 text-[11px] font-medium transition ${
                    active
                      ? 'bg-[#153142] text-[#edf4f7]'
                      : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                  }`}
                >
                  {tab.label}
                </button>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div>
              <label htmlFor="network-layer-filter" className="sr-only">
                Filter components by layer
              </label>
              <select
                id="network-layer-filter"
                value={layerFilter}
                onChange={(e) => setLayerFilter(e.target.value)}
                className="rounded-md border border-[#1f3649] bg-[#061119] px-3 py-1.5 text-xs text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
              >
                <option value="ALL">All 12 Layers</option>
                {ALL_LAYERS.map((layer) => (
                  <option key={layer} value={layer}>
                    {layer}
                  </option>
                ))}
              </select>
            </div>

            <div className="relative">
              <label htmlFor="network-component-search" className="sr-only">
                Search Master Launcher components
              </label>
              <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-[#6f8a9c]" />
              <input
                id="network-component-search"
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={`Search ${networkIntegrity.totalComponents} components or streams...`}
                className="w-56 rounded-md border border-[#1f3649] bg-[#061119] py-1.5 pl-8 pr-3 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none sm:w-64"
              />
            </div>

            {streamFilter && (
              <button
                type="button"
                onClick={() => setStreamFilter(null)}
                className="whitespace-nowrap shrink-0 rounded-md border border-[#e5be67]/50 bg-[#152836] px-2.5 py-1.5 font-mono text-xs text-[#e5be67] hover:border-[#e5be67]"
              >
                Stream: {streamFilter} ×
              </button>
            )}
          </div>
        </div>

        {/* Selected Component Data-Flow Continuity Lineage Inspector */}
        {selectedComponent && (
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#142636] pt-3 text-xs">
            <div className="flex flex-wrap items-center gap-2 text-[#8ea6b5]">
              <span className="font-medium text-[#a9bfcd]">Lineage:</span>
              <span>
                Upstream:{' '}
                {selectedComponent.dependsOn.length > 0 ? (
                  selectedComponent.dependsOn.map((dep, idx) => (
                    <span key={dep}>
                      {idx > 0 && ' · '}
                      <button
                        type="button"
                        onClick={() => setSelectedName(dep)}
                        className="font-mono text-[#4fd1b5] hover:underline"
                      >
                        {dep}
                      </button>
                    </span>
                  ))
                ) : (
                  <span className="font-mono text-[#6f8a9c]">root bootstrap</span>
                )}
              </span>
              <ArrowRight className="h-3.5 w-3.5 shrink-0 text-[#536c7d]" />
              <span className="font-mono font-semibold text-[#edf4f7]">
                #{selectedComponent.order} {selectedComponent.name}
              </span>
              <ArrowRight className="h-3.5 w-3.5 shrink-0 text-[#536c7d]" />
              <span>
                Downstream ({selectedComponent.downstreamConsumers.length}):{' '}
                {selectedComponent.downstreamConsumers.length > 0 ? (
                  selectedComponent.downstreamConsumers.slice(0, 4).map((child, idx) => (
                    <span key={child}>
                      {idx > 0 && ' · '}
                      <button
                        type="button"
                        onClick={() => setSelectedName(child)}
                        className="font-mono text-[#c2d4df] hover:text-[#4fd1b5] hover:underline"
                      >
                        {child}
                      </button>
                    </span>
                  ))
                ) : (
                  <span className="font-mono text-[#6f8a9c]">terminal sink</span>
                )}
                {selectedComponent.downstreamConsumers.length > 4 && (
                  <span className="font-mono text-[#6f8a9c]">
                    {' '}
                    +{selectedComponent.downstreamConsumers.length - 4} more
                  </span>
                )}
              </span>
            </div>

            <div className="font-mono text-[11px] tabular-nums text-[#8ea6b5]">
              Showing {filteredComponents.length} of {networkIntegrity.totalComponents} registered components
            </div>
          </div>
        )}
      </div>

      {/* Master Launcher Full-Catalog Heartbeat & Data-Flow Table */}
      {filteredComponents.length === 0 ? (
        <div className="p-8 text-center">
          <p className="text-sm font-medium text-[#edf4f7]">
            No Master Launcher components match the current filter criteria.
          </p>
          <p className="mt-1 text-xs text-[#8ea6b5]">
            Clear the active transport, layer, or stream filter to inspect all {networkIntegrity.totalComponents} registered components.
          </p>
          <button
            type="button"
            onClick={resetAllFilters}
            className="mt-4 inline-flex items-center whitespace-nowrap shrink-0 rounded-md border border-[#2a4559] bg-[#0f202e] px-4 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5]"
          >
            Reset Filters
          </button>
        </div>
      ) : (
        <div className="max-h-[460px] overflow-auto">
          <table className="w-full min-w-[920px] border-collapse text-left text-xs">
            <thead className="sticky top-0 z-10 bg-[#0b1823] shadow-[inset_0_-1px_0_#1a2f40]">
              <tr className="text-[#8ea6b5]">
                <th className="py-2.5 pl-5 pr-3 font-medium">#</th>
                <th className="py-2.5 pr-4 font-medium">Master Launcher Component</th>
                <th className="py-2.5 pr-4 font-medium">Layer</th>
                <th className="py-2.5 pr-4 font-medium">Transport & Bound Streams</th>
                <th className="py-2.5 pr-4 text-right font-medium">Eff. Latency</th>
                <th className="py-2.5 pr-4 text-right font-medium">Heartbeat Age</th>
                <th className="py-2.5 pr-4 font-medium">Heartbeat & Flow</th>
                <th className="py-2.5 pr-5 text-right font-medium">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433] font-mono text-[11px] tabular-nums">
              {filteredComponents.map((comp) => {
                const hbMeta = formatHeartbeatStatus(comp.heartbeatStatus);
                const isSelected = selectedComponent?.name === comp.name;
                const isBusy = togglingName === comp.name;

                return (
                  <tr
                    key={comp.name}
                    onClick={() => setSelectedName(comp.name)}
                    className={`cursor-pointer transition ${
                      isSelected ? 'bg-[#12283a]' : 'hover:bg-[#0f202e]/60'
                    }`}
                  >
                    <td className="py-2.5 pl-5 pr-3 text-[#6f8a9c]">{comp.order}</td>
                    <td className="py-2.5 pr-4">
                      <div className="font-semibold text-[#edf4f7]">
                        {comp.name}
                        {comp.port ? (
                          <span className="ml-1.5 font-normal text-[#6f8a9c]">:{comp.port}</span>
                        ) : null}
                      </div>
                      <div className="mt-0.5 font-sans text-[11px] text-[#8ea6b5]">
                        {comp.statusDetail}
                      </div>
                    </td>
                    <td className="py-2.5 pr-4 font-sans text-xs text-[#a9bfcd] whitespace-nowrap">
                      {comp.layer}
                    </td>
                    <td className="py-2.5 pr-4">
                      <div className="font-sans text-xs text-[#edf4f7]">
                        {formatTransportLabel(comp.primaryTransport)}
                      </div>
                      <div className="mt-0.5 max-w-[240px] truncate text-[10px] text-[#6f8a9c]">
                        {comp.boundStreams.join(' · ')}
                      </div>
                    </td>
                    <td className="py-2.5 pr-4 text-right text-[#edf4f7] whitespace-nowrap">
                      {comp.effectiveLatencyMs !== null
                        ? `${comp.effectiveLatencyMs.toFixed(1)} ms`
                        : '—'}
                    </td>
                    <td className="py-2.5 pr-4 text-right whitespace-nowrap">
                      <div className="text-[#edf4f7]">{formatAgeMs(comp.heartbeatAgeMs)}</div>
                      <div className="text-[10px] text-[#6f8a9c]">
                        {comp.cycles.toLocaleString()} cyc
                      </div>
                    </td>
                    <td className="py-2.5 pr-4 whitespace-nowrap">
                      <div className={`font-semibold ${hbMeta.colorClass}`}>{hbMeta.label}</div>
                      <div className="font-sans text-[11px] text-[#8ea6b5]">
                        {hbMeta.flowLabel} · {formatIsoClock(comp.lastHeartbeat)}
                      </div>
                    </td>
                    <td
                      className="py-2.5 pr-5 text-right whitespace-nowrap"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <button
                        type="button"
                        disabled={isBusy}
                        aria-label={`${
                          comp.status === 'blocked'
                            ? 'Verify safety gate for'
                            : comp.status === 'running'
                              ? 'Stop component'
                              : 'Start component'
                        } ${comp.name}`}
                        onClick={() => void handleRowToggle(comp.name)}
                        className={`whitespace-nowrap shrink-0 rounded border px-2.5 py-1 font-sans text-[11px] font-medium transition disabled:opacity-50 ${
                          comp.status === 'blocked'
                            ? 'border-[#e5be67]/40 bg-[#172632] text-[#e5be67] hover:border-[#e5be67]'
                            : comp.status === 'running'
                              ? 'border-[#2a4559] bg-[#0f202e] text-[#c2d4df] hover:border-rose-400/60 hover:text-rose-200'
                              : 'border-[#4fd1b5]/60 bg-[#112a36] text-[#4fd1b5] hover:border-[#4fd1b5]'
                        }`}
                      >
                        {isBusy
                          ? 'Updating...'
                          : comp.status === 'blocked'
                            ? 'Paper Gate'
                            : comp.status === 'running'
                              ? 'Stop'
                              : 'Start'}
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
  );
}
