import type {
  ComponentHeartbeatStatus,
  ComponentNetworkHeartbeat,
  ComponentTransportKind,
  DataFlowContinuityStatus,
  NetworkIntegritySnapshot,
  OrganismComponent,
  TelemetryFreshnessSummary,
  WebSocketMeshChannel,
} from './src/types.ts';

export interface LatencyDistributionStats {
  latestMs: number | null;
  meanMs: number | null;
  p95Ms: number | null;
  maxMs: number | null;
  jitterMs: number | null;
}

export function computeLatencyStats(samples: number[]): LatencyDistributionStats {
  const clean = samples.filter((v) => Number.isFinite(v) && v > 0);
  if (clean.length === 0) {
    return {
      latestMs: null,
      meanMs: null,
      p95Ms: null,
      maxMs: null,
      jitterMs: null,
    };
  }
  const latestMs = Math.round(clean[clean.length - 1]);
  const sum = clean.reduce((acc, v) => acc + v, 0);
  const meanMs = Number((sum / clean.length).toFixed(1));
  const sorted = [...clean].sort((a, b) => a - b);
  const p95Idx = Math.min(sorted.length - 1, Math.ceil(sorted.length * 0.95) - 1);
  const p95Ms = Math.round(sorted[Math.max(0, p95Idx)]);
  const maxMs = Math.round(sorted[sorted.length - 1]);

  let jitterMs = 0;
  if (clean.length >= 2) {
    let diffSum = 0;
    for (let i = 1; i < clean.length; i += 1) {
      diffSum += Math.abs(clean[i] - clean[i - 1]);
    }
    jitterMs = Number((diffSum / (clean.length - 1)).toFixed(1));
  }

  return {
    latestMs,
    meanMs,
    p95Ms,
    maxMs,
    jitterMs,
  };
}

interface TransportBindingSpec {
  primaryTransport: ComponentTransportKind;
  boundStreams: string[];
  expectedCadenceMs?: number;
}

const EXPLICIT_COMPONENT_BINDINGS: Record<string, TransportBindingSpec> = {
  // Layer 1: Bootstrap (Host Runtime)
  'deps/env': { primaryTransport: 'HOST_RUNTIME', boundStreams: ['runtime:env-guard'] },
  'deps/python': { primaryTransport: 'HOST_RUNTIME', boundStreams: ['runtime:node22-orchestrator'] },
  'deps/node': { primaryTransport: 'HOST_RUNTIME', boundStreams: ['runtime:node22-vite6'] },
  'deps/docker': { primaryTransport: 'HOST_RUNTIME', boundStreams: ['runtime:native-container-shim'] },
  'stdio/windows': { primaryTransport: 'HOST_RUNTIME', boundStreams: ['runtime:posix-utf8-stdio'] },

  // Layer 2: Infrastructure
  'compose/postgres': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['ledger:sha256-append-store'] },
  'compose/redis': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['bus:ThoughtBus-ring'] },
  'compose/error_sink': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['bus:error-sink-8088'] },
  'compose/api_a': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['bus:seat-v5b-8765'] },
  'compose/api_b': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['bus:api-mirror-8766'] },
  'compose/frontend': { primaryTransport: 'SSE_BRIDGE', boundStreams: ['sse:/api/organism/stream'] },
  'compose/hnc_core': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['bus:hnc-core-seat'] },
  'compose/nginx': { primaryTransport: 'SSE_BRIDGE', boundStreams: ['sse:/api/organism/stream', 'http:port-3000'] },

  // Layer 3: Core Seats
  'seat/trading_world_v5b': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:ThoughtBus-ring', 'kraken_spot_ws'],
  },

  // Layer 6: Trading & Markets (Live WebSockets + Paper Ledger)
  'organ/market_stream_feeder': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['kraken_spot_ws', 'coinbase_exchange_ws', 'binance_stream_ws', 'bitstamp_live_ws'],
  },
  'organ/btc_hydro_scanner': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['kraken_spot_ws', 'coinbase_exchange_ws', 'mempool_space_valve'],
  },
  'organ/unified_market_trader': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['kraken_spot_ws', 'binance_stream_ws', 'yahoo_cross_asset_nymex'],
  },
  'organ/unified_market_status': {
    primaryTransport: 'SSE_BRIDGE',
    boundStreams: ['sse:/api/organism/stream', 'http:/api/terminal-state'],
  },
  'organ/trading_progress_monitor': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:scanner.btc.hydro', 'bus:position.update'],
  },
  'organ/_portfolio_writer_loop': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:market.tick', 'bus:position.update'],
  },
  'organ/orca_unified_kill_chain': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['gate:PAPER_ONLY_SAFETY_LOCK'],
  },
  'organ/animal_momentum_scanners': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['binance_stream_ws', 'kraken_spot_ws', 'bus:chirp.khz.bus'],
  },
  'organ/deep_money_flow_analyzer': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['coinbase_exchange_ws', 'kraken_spot_ws', 'bitstamp_live_ws'],
  },
  'organ/power_station_governor': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:power.station', 'kraken_spot_ws', 'binance_stream_ws'],
  },

  // Layer 7: Planetary & Data Ocean (Live WebSockets + Public HTTPS JSON/RSS)
  'organ/real_time_data_feeder': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['yahoo_cross_asset_nymex', 'mempool_space_valve', 'verified_trade_proofs'],
  },
  'organ/schumann_real_daemon': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['noaa_nasa_helio', 'usgs_global_seismic'],
  },
  'organ/planetary_monitor_daemon': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['usgs_global_seismic', 'noaa_nasa_helio'],
  },
  'organ/solar_system_collector': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['noaa_nasa_helio'],
  },
  'organ/sero_space_weather': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['noaa_nasa_helio'],
  },
  'organ/_world_digest_loop': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['geopolitical_rss_mesh', 'macro_sentiment_global'],
  },
  'organ/global_energy_aggregator': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['yahoo_cross_asset_nymex', 'noaa_nasa_helio', 'geopolitical_rss_mesh'],
  },
  'organ/thermo_fluid_nexus': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['kraken_futures_perps', 'yahoo_cross_asset_nymex', 'noaa_nasa_helio', 'bitstamp_live_ws'],
  },
  'organ/global_wave_scanner': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['coinbase_exchange_ws', 'bitstamp_live_ws'],
  },

  // Layer 8: Intelligence
  'organ/aureon_radar_bridge': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['verified_trade_proofs', 'geopolitical_rss_mesh'],
  },
  'organ/aureon_radar_suite': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['gate:PAPER_ONLY_SAFETY_LOCK'],
  },
  'organ/bot_shape_scanner': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['binance_stream_ws', 'kraken_spot_ws'],
  },
  'organ/moby_dick_whale_hunter': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['binance_stream_ws', 'bitstamp_live_ws', 'verified_trade_proofs'],
  },
  'organ/truth_prediction_engine': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:scanner.btc.hydro', 'bus:intelligence.matrix'],
  },

  // Layer 4: HNC Core
  'organ/hnc_core': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:validation.pass', 'kraken_spot_ws'],
  },
  'organ/soul_protection_daemon': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:metacognition.audit', 'gate:zero-synthetic-guard'],
  },
  'organ/grand_wheel': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:harvest.cycle', 'bus:validation.pass'],
  },
  'organ/_temporal_refresh_loop': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:scanner.btc.hydro', 'bus:scanner.thermo.fluid'],
  },
  'organ/_harmonic_seed_loop': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['kraken_spot_ws', 'noaa_nasa_helio'],
  },
  'organ/harmonic_affect_producer': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:validation.pass'],
  },
  'organ/hnc_live_daemon': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:validation.pass', 'sse:/api/organism/stream'],
  },
  'organ/timeline_anchor_validator': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['mempool_space_valve', 'bus:validation.pass'],
  },
  'organ/quantum_telescope': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:validation.pass', 'bus:mycelium.synapse'],
  },

  // Layer 5: Cognition & Queen
  'organ/sero_autonomous_expansion': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:scanner.thermo.fluid', 'bus:validation.pass'],
  },
  'organ/mind_thought_action_hub': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:ThoughtBus-ring', 'bus:aureon.llm.thought'],
  },
  'organ/self_questioning_ai': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:metacognition.audit', 'coinbase_exchange_ws'],
  },
  'organ/queen_mind': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['kraken_spot_ws', 'bus:validation.pass', 'bus:council.deliberation'],
  },
  'organ/knowledge_pulse_feeder': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['ledger:tkb-sha256', 'bus:scanner.btc.hydro'],
  },
  'organ/queen_neuron_v2': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:mycelium.synapse', 'bus:council.deliberation'],
  },
  'organ/wisdom_cognition_engine': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['ledger:11-civ-engrams', 'bus:council.deliberation'],
  },
  'organ/cognitive_council_ledger': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:council.deliberation', 'bus:aureon.llm.thought', 'ledger:council-sha256'],
  },

  // Layer 9: Control Plane
  'organ/operator_gateway': {
    primaryTransport: 'SSE_BRIDGE',
    boundStreams: ['http:/healthz', 'http:/readyz'],
  },
  'organ/heartbeat_daemon': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:system.heartbeat'],
  },
  'organ/unity_supervisor': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:system.heartbeat', 'bus:metacognition.audit'],
  },
  'organ/flight_recorder': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['ledger:11-faculty-sha256'],
  },
  'organ/bus_bridge': {
    primaryTransport: 'SSE_BRIDGE',
    boundStreams: ['sse:/api/organism/stream', 'bus:ThoughtBus-ring'],
  },
  'organ/assessment_snapshot_producer': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:metacognition.audit'],
  },
  'organ/chirp_khz_bus': {
    primaryTransport: 'INTERNAL_BUS',
    boundStreams: ['bus:chirp.khz.bus'],
  },
  'organ/mycelium_synapse_mesh': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['kraken_spot_ws', 'coinbase_exchange_ws', 'binance_stream_ws', 'bitstamp_live_ws', 'bus:mycelium.synapse'],
  },

  // Layer 10: Faculty Recorders
  'faculty/hnc_core': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['ledger:faculty-hnc-sha256'] },
  'faculty/real_time_data': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['yahoo_cross_asset_nymex', 'mempool_space_valve'],
  },
  'faculty/schumann': { primaryTransport: 'HTTPS_POLL', boundStreams: ['noaa_nasa_helio'] },
  'faculty/knowledge_pulse': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['ledger:faculty-tkb-sha256'] },
  'faculty/trading_progress': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['ledger:faculty-brier-sha256'] },
  'faculty/real_portfolio': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['ledger:faculty-paper-sha256'] },
  'faculty/temporal_outlook': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['ledger:faculty-horizon-sha256'] },
  'faculty/prophecy_summary': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['ledger:faculty-ablation-sha256'] },
  'faculty/news_geo_digest': {
    primaryTransport: 'HTTPS_POLL',
    boundStreams: ['geopolitical_rss_mesh', 'macro_sentiment_global'],
  },
  'faculty/heartbeat_last_results': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['bus:system.heartbeat'] },
  'faculty/organ_registry': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['ledger:80-organ-registry'] },

  // Layer 11: Autonomous Loops
  'loop/self_repair': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['bus:metacognition.audit'] },
  'loop/self_coder': { primaryTransport: 'INTERNAL_BUS', boundStreams: ['bus:aureon.llm.thought'] },

  // Layer 12: Dashboards
  'organ/frontend_vite': { primaryTransport: 'SSE_BRIDGE', boundStreams: ['sse:/api/organism/stream'] },
  'organ/mind_neural_canvas': { primaryTransport: 'SSE_BRIDGE', boundStreams: ['sse:/api/organism/stream'] },
  'organ/orca_command_center': {
    primaryTransport: 'WEBSOCKET_STREAM',
    boundStreams: ['bitstamp_live_ws', 'verified_trade_proofs'],
  },
  dashboards: { primaryTransport: 'SSE_BRIDGE', boundStreams: ['sse:/api/organism/stream'] },
};

export interface BuildNetworkIntegrityInput {
  organismActive: boolean;
  nowMs?: number;
  bootedAtMs: number;
  components: OrganismComponent[];
  wsChannels: WebSocketMeshChannel[];
  telemetryFreshness: TelemetryFreshnessSummary;
  httpFeedLatencyMs: Record<string, number>;
  internalBusLoopMs: number;
  sseSubscribersActive: number;
  probeCount: number;
  lastProbeAt: string;
}

export function resolveComponentTransportBinding(comp: OrganismComponent): TransportBindingSpec {
  const explicit = EXPLICIT_COMPONENT_BINDINGS[comp.name];
  if (explicit) return explicit;
  if (comp.layer === 'Bootstrap') {
    return { primaryTransport: 'HOST_RUNTIME', boundStreams: ['runtime:node22-host'] };
  }
  if (comp.layer === 'Dashboards') {
    return { primaryTransport: 'SSE_BRIDGE', boundStreams: ['sse:/api/organism/stream'] };
  }
  return { primaryTransport: 'INTERNAL_BUS', boundStreams: ['bus:ThoughtBus-ring'] };
}

export function buildNetworkIntegritySnapshot(
  input: BuildNetworkIntegrityInput
): NetworkIntegritySnapshot {
  const nowMs = input.nowMs ?? Date.now();
  const bootGrace = nowMs - input.bootedAtMs < 28_000;
  const loopMs = Number(Math.max(0.1, input.internalBusLoopMs).toFixed(2));

  const compByName = new Map<string, OrganismComponent>();
  const downstreamMap = new Map<string, string[]>();
  for (const comp of input.components) {
    compByName.set(comp.name, comp);
    downstreamMap.set(comp.name, []);
  }
  for (const comp of input.components) {
    for (const parent of comp.dependsOn) {
      const list = downstreamMap.get(parent);
      if (list && !list.includes(comp.name)) {
        list.push(comp.name);
      }
    }
  }

  const wsById = new Map<string, WebSocketMeshChannel>();
  for (const ch of input.wsChannels) {
    wsById.set(ch.id, ch);
  }

  const feedById = new Map(input.telemetryFreshness.feeds.map((f) => [f.id, f]));

  // Memoized transitive upstream fault check across dependsOn DAG
  const brokenMemo = new Map<string, string | null>();
  const visiting = new Set<string>();

  function findBrokenUpstream(name: string): string | null {
    if (brokenMemo.has(name)) return brokenMemo.get(name)!;
    if (visiting.has(name)) return null;
    visiting.add(name);
    const comp = compByName.get(name);
    let brokenReason: string | null = null;

    if (comp) {
      for (const depName of comp.dependsOn) {
        const dep = compByName.get(depName);
        if (!dep) {
          brokenReason = `Missing dependency ${depName}`;
          break;
        }
        if (dep.status === 'stopped' || dep.status === 'standby' || dep.health === 'down') {
          brokenReason = `Upstream ${depName} is ${dep.status}`;
          break;
        }
        const transitive = findBrokenUpstream(depName);
        if (transitive) {
          brokenReason = transitive;
          break;
        }
      }
    }

    visiting.delete(name);
    brokenMemo.set(name, brokenReason);
    return brokenReason;
  }

  // Memoized real effective latency (ms) propagating WS / HTTPS latency + internal bus step time
  const latencyMemo = new Map<string, number | null>();
  const latencyVisiting = new Set<string>();

  function computeEffectiveLatency(comp: OrganismComponent): number | null {
    if (latencyMemo.has(comp.name)) return latencyMemo.get(comp.name)!;
    if (!input.organismActive || comp.status === 'stopped' || comp.status === 'standby') {
      latencyMemo.set(comp.name, null);
      return null;
    }
    if (comp.status === 'blocked') {
      latencyMemo.set(comp.name, loopMs);
      return loopMs;
    }
    if (latencyVisiting.has(comp.name)) return loopMs;
    latencyVisiting.add(comp.name);

    const spec = resolveComponentTransportBinding(comp);
    const wsSamples: number[] = [];
    const httpSamples: number[] = [];

    for (const streamId of spec.boundStreams) {
      const ws = wsById.get(streamId);
      if (ws && ws.connected && ws.latencyMs !== null && ws.latencyMs > 0) {
        wsSamples.push(ws.latencyMs);
      }
      const httpLat = input.httpFeedLatencyMs[streamId];
      if (typeof httpLat === 'number' && Number.isFinite(httpLat) && httpLat > 0) {
        httpSamples.push(httpLat);
      }
    }

    const directSamples =
      spec.primaryTransport === 'WEBSOCKET_STREAM' && wsSamples.length > 0
        ? wsSamples
        : wsSamples.length > 0
          ? wsSamples
          : httpSamples;

    let result: number | null = null;
    if (directSamples.length > 0) {
      const avgDirect = directSamples.reduce((a, b) => a + b, 0) / directSamples.length;
      result = Number((avgDirect + loopMs).toFixed(1));
    } else if (spec.primaryTransport === 'HOST_RUNTIME' || spec.primaryTransport === 'SSE_BRIDGE') {
      result = Number(loopMs.toFixed(1));
    } else if (spec.primaryTransport === 'INTERNAL_BUS') {
      const parentLatencies: number[] = [];
      for (const depName of comp.dependsOn) {
        if (depName.startsWith('deps/')) continue;
        const dep = compByName.get(depName);
        if (dep) {
          const pLat = computeEffectiveLatency(dep);
          if (pLat !== null && pLat > 0) {
            parentLatencies.push(pLat);
          }
        }
      }
      if (parentLatencies.length > 0) {
        const avgParent = parentLatencies.reduce((a, b) => a + b, 0) / parentLatencies.length;
        result = Number((avgParent + loopMs).toFixed(1));
      } else {
        result = Number(loopMs.toFixed(1));
      }
    }

    latencyVisiting.delete(comp.name);
    latencyMemo.set(comp.name, result);
    return result;
  }

  const componentHeartbeats: ComponentNetworkHeartbeat[] = input.components.map((comp) => {
    const spec = resolveComponentTransportBinding(comp);
    const expectedCadenceMs = spec.expectedCadenceMs ?? 1000;
    const parsedHb = Date.parse(comp.lastHeartbeat);
    const heartbeatAgeMs = Number.isFinite(parsedHb) ? Math.max(0, nowMs - parsedHb) : 0;
    const downstreamConsumers = downstreamMap.get(comp.name) ?? [];
    const upstreamIssue = findBrokenUpstream(comp.name);

    // Check bound external stream health
    const staleFeed = spec.boundStreams
      .map((id) => feedById.get(id))
      .find((f) => f && f.status === 'STALE_WARNING');

    const boundWsIds = spec.boundStreams.filter((id) => wsById.has(id));
    const connectedBoundWs = boundWsIds.filter((id) => wsById.get(id)?.connected).length;
    const allBoundWsDownAfterBoot =
      !bootGrace &&
      spec.primaryTransport === 'WEBSOCKET_STREAM' &&
      boundWsIds.length > 0 &&
      connectedBoundWs === 0;

    let heartbeatStatus: ComponentHeartbeatStatus = 'HEARTBEAT_OK';
    let continuityStatus: DataFlowContinuityStatus = 'CONTINUOUS_FLOW';
    let statusDetail = `Continuous 1.0 Hz pulse · ${comp.cycles.toLocaleString()} cycles`;

    if (!input.organismActive || comp.status === 'stopped' || comp.status === 'standby' || comp.health === 'down') {
      heartbeatStatus = 'HALTED';
      continuityStatus = 'FLOW_INTERRUPTED';
      statusDetail = !input.organismActive
        ? 'Organism loop halted by operator'
        : `Component ${comp.status} — downstream flow paused`;
    } else if (comp.status === 'blocked') {
      heartbeatStatus = 'SAFETY_GATED';
      continuityStatus = 'GUARDED_HOLD';
      statusDetail = 'PAPER_ONLY safety boundary verified & locked';
    } else if (upstreamIssue) {
      heartbeatStatus = 'UPSTREAM_DEGRADED';
      continuityStatus = 'FLOW_INTERRUPTED';
      statusDetail = upstreamIssue;
    } else if (allBoundWsDownAfterBoot) {
      heartbeatStatus = 'UPSTREAM_DEGRADED';
      continuityStatus = 'FLOW_INTERRUPTED';
      statusDetail = `All ${boundWsIds.length} bound WebSocket stream(s) reconnecting`;
    } else if (staleFeed) {
      heartbeatStatus = 'UPSTREAM_DEGRADED';
      continuityStatus = 'FLOW_INTERRUPTED';
      statusDetail = `Stale upstream feed: ${staleFeed.name}`;
    } else if (heartbeatAgeMs > expectedCadenceMs * 4.5) {
      heartbeatStatus = 'HEARTBEAT_STALE';
      continuityStatus = 'FLOW_INTERRUPTED';
      statusDetail = `Heartbeat age ${heartbeatAgeMs}ms exceeds ${expectedCadenceMs * 4.5}ms window`;
    } else if (boundWsIds.length > 0) {
      statusDetail = `${connectedBoundWs}/${boundWsIds.length} WS streams live · ${comp.cycles.toLocaleString()} cycles`;
    }

    return {
      order: comp.order,
      name: comp.name,
      kind: comp.kind,
      layer: comp.layer,
      status: comp.status,
      dependsOn: comp.dependsOn,
      downstreamConsumers,
      primaryTransport: spec.primaryTransport,
      boundStreams: spec.boundStreams,
      heartbeatStatus,
      continuityStatus,
      lastHeartbeat: comp.lastHeartbeat,
      heartbeatAgeMs,
      expectedCadenceMs,
      effectiveLatencyMs: computeEffectiveLatency(comp),
      cycles: comp.cycles,
      port: comp.port,
      statusDetail,
    };
  });

  const wsConnectedCount = input.wsChannels.filter((w) => w.connected).length;
  const wsTotalCount = input.wsChannels.length;

  const activeWsLatencies = input.wsChannels
    .filter((w) => w.connected && w.latencyMs !== null && w.latencyMs > 0)
    .flatMap((w) => (w.recentLatenciesMs.length > 0 ? w.recentLatenciesMs : [w.latencyMs!]));

  const currentWsLatencies = input.wsChannels
    .filter((w) => w.connected && w.latencyMs !== null && w.latencyMs > 0)
    .map((w) => w.latencyMs!);

  const wsRollingStats = computeLatencyStats(activeWsLatencies);
  const wsCurrentStats = computeLatencyStats(currentWsLatencies);

  const perChannelJitters = input.wsChannels
    .map((w) => w.jitterMs)
    .filter((j): j is number => j !== null && Number.isFinite(j));
  const wsJitterMs =
    perChannelJitters.length > 0
      ? Number(
          (perChannelJitters.reduce((a, b) => a + b, 0) / perChannelJitters.length).toFixed(1)
        )
      : wsRollingStats.jitterMs;

  const totalComponents = componentHeartbeats.length;
  const heartbeatOkCount = componentHeartbeats.filter(
    (c) => c.heartbeatStatus === 'HEARTBEAT_OK'
  ).length;
  const safetyGatedCount = componentHeartbeats.filter(
    (c) => c.heartbeatStatus === 'SAFETY_GATED'
  ).length;
  const upstreamDegradedCount = componentHeartbeats.filter(
    (c) => c.heartbeatStatus === 'UPSTREAM_DEGRADED'
  ).length;
  const staleHeartbeatCount = componentHeartbeats.filter(
    (c) => c.heartbeatStatus === 'HEARTBEAT_STALE'
  ).length;
  const haltedCount = componentHeartbeats.filter((c) => c.heartbeatStatus === 'HALTED').length;

  const healthyComponents = heartbeatOkCount + safetyGatedCount;
  const componentRatio = totalComponents > 0 ? healthyComponents / totalComponents : 0;
  const wsPenalty = !bootGrace && wsConnectedCount === 0 ? 0.25 : 0;
  const overallScorePct = !input.organismActive
    ? 0
    : Math.max(0, Math.min(100, Math.round((componentRatio - wsPenalty) * 100)));

  const continuousFlowVerified =
    input.organismActive &&
    upstreamDegradedCount === 0 &&
    staleHeartbeatCount === 0 &&
    haltedCount === 0 &&
    (bootGrace || wsConnectedCount > 0);

  const status: NetworkIntegritySnapshot['status'] = !input.organismActive
    ? 'FLOW_HALTED'
    : continuousFlowVerified
      ? 'CONTINUOUS_OPTIMAL'
      : 'DEGRADED_FLOW';

  return {
    overallScorePct,
    continuousFlowVerified,
    status,
    wsConnectedCount,
    wsTotalCount,
    meanWsLatencyMs: wsCurrentStats.meanMs,
    p95WsLatencyMs: wsRollingStats.p95Ms ?? wsCurrentStats.p95Ms,
    maxWsLatencyMs: wsRollingStats.maxMs ?? wsCurrentStats.maxMs,
    wsJitterMs,
    internalBusLoopMs: loopMs,
    sseSubscribersActive: input.sseSubscribersActive,
    totalComponents,
    heartbeatOkCount,
    safetyGatedCount,
    upstreamDegradedCount,
    staleHeartbeatCount,
    haltedCount,
    probeCount: input.probeCount,
    lastProbeAt: input.lastProbeAt,
    evaluatedAt: new Date(nowMs).toISOString(),
    wsChannels: input.wsChannels,
    componentHeartbeats,
  };
}
