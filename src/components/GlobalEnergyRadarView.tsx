import { useMemo, useState } from 'react';
import {
  Activity,
  Check,
  Copy,
  ExternalLink,
  Globe,
  Radio,
  RefreshCw,
  Search,
  ShieldCheck,
  X,
} from 'lucide-react';
import type { OrganismSnapshot, VerifiedVenue, WhaleBotSignal } from '../types';
import { GeopoliticalRiskScorePanel } from './GeopoliticalRiskScorePanel';
import { PlanetaryGoogleMap, type RadarSelection } from './PlanetaryGoogleMap';
import { UnifiedGlobalEnergyFlowPanel } from './UnifiedGlobalEnergyFlowPanel';

interface GlobalEnergyRadarViewProps {
  snapshot: OrganismSnapshot;
  onRefreshRadar: () => Promise<void>;
}

function formatUsdCompact(n: number): string {
  const abs = Math.abs(n);
  const sign = n < 0 ? '-' : '';
  if (abs >= 1_000_000) return `${sign}$${(abs / 1_000_000).toFixed(2)}M`;
  if (abs >= 1_000) return `${sign}$${(abs / 1_000).toFixed(1)}K`;
  return `${sign}$${abs.toFixed(0)}`;
}

export function GlobalEnergyRadarView({
  snapshot,
  onRefreshRadar,
}: GlobalEnergyRadarViewProps) {
  const radar = snapshot.planetaryRadar;
  const allSignals = snapshot.portfolio.whaleSignals;

  const [refreshing, setRefreshing] = useState(false);
  const [venueFilter, setVenueFilter] = useState<'ALL' | VerifiedVenue>('ALL');
  const [sideFilter, setSideFilter] = useState<'ALL' | 'BUY' | 'SELL'>('ALL');
  const [firmFilter, setFirmFilter] = useState<string | null>(null);
  const [geoRegionFilter, setGeoRegionFilter] = useState<string>('ALL');
  const [ledgerSearch, setLedgerSearch] = useState('');

  const [showVectors, setShowVectors] = useState(true);
  const [showGeoShocks, setShowGeoShocks] = useState(true);
  const [showGeophysics, setShowGeophysics] = useState(true);

  const [selection, setSelection] = useState<RadarSelection | null>(null);
  const [hoverReadout, setHoverReadout] = useState<string>(
    'Hover or click any geodesic trade corridor, global financial hub, or geopolitical shock epicenter to inspect provenance.'
  );
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const filteredSignals = useMemo(() => {
    return allSignals.filter((sig) => {
      if (venueFilter !== 'ALL' && sig.venue !== venueFilter) return false;
      if (sideFilter !== 'ALL' && sig.side !== sideFilter) return false;
      if (firmFilter && sig.firm !== firmFilter) return false;
      return true;
    });
  }, [allSignals, venueFilter, sideFilter, firmFilter]);

  const filteredGeoEvents = useMemo(() => {
    if (geoRegionFilter === 'ALL') return radar.geopoliticalEvents;
    return radar.geopoliticalEvents.filter((e) => e.region === geoRegionFilter);
  }, [radar.geopoliticalEvents, geoRegionFilter]);

  const ledgerSignals = useMemo(() => {
    const q = ledgerSearch.trim().toLowerCase();
    if (!q) return filteredSignals;
    return filteredSignals.filter(
      (s) =>
        s.primaryTradeId.toLowerCase().includes(q) ||
        s.tradeIds.some((id) => id.toLowerCase().includes(q)) ||
        s.firm.toLowerCase().includes(q) ||
        s.venue.toLowerCase().includes(q) ||
        s.symbol.toLowerCase().includes(q) ||
        s.originHub.city.toLowerCase().includes(q) ||
        s.venueHub.city.toLowerCase().includes(q) ||
        s.receiptHash.toLowerCase().includes(q)
    );
  }, [filteredSignals, ledgerSearch]);

  // Resolve active dossier entity (selected explicitly, or default to highest-energy live trade)
  const resolvedSelection = useMemo(() => {
    if (selection?.kind === 'trade') {
      const found = allSignals.find((s) => s.id === selection.id);
      if (found) return { trade: found, geo: undefined, hub: undefined };
    }
    if (selection?.kind === 'geo') {
      const found = radar.geopoliticalEvents.find((g) => g.id === selection.id);
      if (found) return { trade: undefined, geo: found, hub: undefined };
    }
    if (selection?.kind === 'hub') {
      const found = radar.hubs.find((h) => h.id === selection.id);
      if (found) return { trade: undefined, geo: undefined, hub: found };
    }
    if (filteredSignals[0]) return { trade: filteredSignals[0], geo: undefined, hub: undefined };
    if (radar.geopoliticalEvents[0]) return { trade: undefined, geo: radar.geopoliticalEvents[0], hub: undefined };
    return { trade: undefined, geo: undefined, hub: undefined };
  }, [selection, allSignals, filteredSignals, radar.geopoliticalEvents, radar.hubs]);

  async function handleSyncAll() {
    setRefreshing(true);
    try {
      await onRefreshRadar();
    } finally {
      setRefreshing(false);
    }
  }

  async function handleCopyTradeProof(sig: WhaleBotSignal) {
    const linkedGeos = radar.geopoliticalEvents
      .filter((g) => sig.correlatedGeoEventIds.includes(g.id))
      .map((g) => ({
        id: g.id,
        title: g.title,
        source: g.source,
        region: g.region,
        category: g.category,
        correlationScore: g.correlationScore,
      }));

    const payload = {
      venue: sig.venue,
      pair: sig.pair,
      symbol: sig.symbol,
      primary_trade_id: sig.primaryTradeId,
      verified_trade_ids: sig.tradeIds,
      receipt_sha256: sig.receiptHash,
      proof_source: sig.proofSource,
      proof_endpoint: sig.proofEndpoint,
      corridor: {
        origin_desk: sig.originHub,
        execution_venue: sig.venueHub,
        energy_score: sig.energyScore,
        energy_direction: sig.energyDirection,
      },
      behavioral_firm_attribution: {
        firm: sig.firm,
        office: sig.office,
        pattern: sig.pattern,
        confidence: sig.confidence,
        basis: sig.attributionBasis,
        exchange_identifies_counterparty: sig.exchangeIdentifiesFirm,
      },
      correlated_geopolitical_events: linkedGeos,
      fills: sig.fills,
    };

    try {
      await navigator.clipboard.writeText(JSON.stringify(payload, null, 2));
      setCopiedId(sig.id);
      setTimeout(() => setCopiedId((curr) => (curr === sig.id ? null : curr)), 1800);
    } catch {
      // Clipboard blocked in restricted context
    }
  }

  const vectorLabel =
    radar.dominantVector === 'RISK_ON_EXPANSION'
      ? 'Risk-On Capital Expansion'
      : radar.dominantVector === 'DEFENSIVE_EXTRACTION'
        ? 'Defensive Liquidity Extraction'
        : 'Cross-Corridor Rotation';

  return (
    <div className="space-y-6">
      {/* Unified Global Energy Flow — category-level, all venues, real volume only */}
      <UnifiedGlobalEnergyFlowPanel />

      {/* Top 4-Column Brand Glass Quantitative Planetary Energy Strip */}
      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">Sampled Venue Print Flow</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            {formatUsdCompact(radar.totalTrackedFlowUsd)}
          </div>
          <div
            className={`mt-1 font-mono text-xs tabular-nums ${
              radar.globalNetEnergyUsd >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'
            }`}
          >
            Net {radar.globalNetEnergyUsd >= 0 ? '+' : ''}
            {formatUsdCompact(radar.globalNetEnergyUsd)} · {vectorLabel}
          </div>
        </div>

        <div className="aureon-glass-card aureon-glass-card-mint p-5">
          <div className="text-xs text-[#8ea6b5]">Sampled Venue Trade Prints</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#4fd1b5]">
            {radar.totalVerifiedTradeIds}
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">
            {allSignals.length} clusters ·{' '}
            {radar.verifiedVenuesOnline.length > 0
              ? radar.verifiedVenuesOnline.join(' / ')
              : 'Connecting venues...'}
          </div>
        </div>

        <div className="aureon-glass-card aureon-glass-card-gold p-5">
          <div className="text-xs text-[#8ea6b5]">Geopolitical Tension &amp; Correlation</div>
          <div className="mt-2 flex items-baseline gap-2 font-mono tabular-nums">
            <span className="text-2xl font-semibold text-[#e5be67]">{radar.geopoliticalTensionIndex}</span>
            <span className="text-xs text-[#8ea6b5]">/ 100</span>
            <span className="ml-auto text-sm font-medium text-[#edf4f7]">
              r = {radar.geoFinanceCorrelationR >= 0 ? '+' : ''}
              {radar.geoFinanceCorrelationR.toFixed(2)}
            </span>
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">
            {radar.geopoliticalEvents.length} live dispatches mapped to trade corridors
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">Planetary Energy &amp; Geophysics</div>
          <div className="mt-2 flex items-baseline gap-2 font-mono tabular-nums">
            <span className="text-2xl font-semibold text-[#edf4f7]">{radar.planetaryEnergyIndex}</span>
            <span className="text-xs text-[#8ea6b5]">/ 100</span>
            <span className="ml-auto text-xs text-[#4fd1b5]">
              Kp {radar.geophysics.kpIndex} ({radar.geophysics.kpScale})
            </span>
          </div>
          <div className="mt-1 font-mono text-xs tabular-nums text-[#8ea6b5]">
            Schumann {radar.geophysics.schumannHz} Hz · USGS M4.5+ ({radar.geophysics.quakeCount24h})
          </div>
        </div>
      </section>

      {/* Main Focal Stage: Planetary Financial Energy Radar + Live Dossier Inspector */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Left 8 Columns: Interactive World Radar Map */}
        <div className="flex flex-col rounded-lg border border-[#1a2f40] bg-[#0b1823] xl:col-span-8">
          {/* Control Toolbar */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1a2f40] px-5 py-3.5">
            <div>
              <h2 className="flex items-center gap-2 text-sm font-semibold text-[#edf4f7]">
                <Globe className="h-4 w-4 text-[#e5be67]" />
                Planetary Financial Energy &amp; Geopolitical Radar
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Live Kraken, Coinbase &amp; Bitstamp trade vectors routed from inferred firm desks and correlated with global geopolitical shocks.
              </p>
            </div>

            <button
              type="button"
              disabled={refreshing}
              onClick={() => void handleSyncAll()}
              className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md border border-[#2a4559] bg-[#0f202e] px-3 py-1.5 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
              {refreshing ? 'Syncing Feeds...' : 'Sync All Live Feeds'}
            </button>
          </div>

          {/* Interactive Filters & Layer Toggles */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#142635] bg-[#08141e] px-5 py-2.5 text-xs">
            <div className="flex flex-wrap items-center gap-1.5">
              {(['ALL', 'Kraken', 'Coinbase', 'Bitstamp'] as const).map((v) => (
                <button
                  key={v}
                  type="button"
                  onClick={() => setVenueFilter(v)}
                  className={`whitespace-nowrap rounded px-2.5 py-1 font-medium transition ${
                    venueFilter === v
                      ? 'bg-[#173042] text-[#edf4f7]'
                      : 'text-[#8ea6b5] hover:bg-[#0e1f2d] hover:text-[#edf4f7]'
                  }`}
                >
                  {v === 'ALL' ? 'All Venues' : v}
                </button>
              ))}
              <span className="mx-1 text-[#243d50]">|</span>
              {(['ALL', 'BUY', 'SELL'] as const).map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => setSideFilter(s)}
                  className={`whitespace-nowrap rounded px-2.5 py-1 font-mono text-[11px] transition ${
                    sideFilter === s
                      ? s === 'BUY'
                        ? 'bg-[#123036] text-[#4fd1b5]'
                        : s === 'SELL'
                          ? 'bg-rose-500/20 text-rose-300'
                          : 'bg-[#173042] text-[#edf4f7]'
                      : 'text-[#8ea6b5] hover:bg-[#0e1f2d]'
                  }`}
                >
                  {s === 'ALL' ? 'All Flows' : s === 'BUY' ? 'BUY Inflow' : 'SELL Outflow'}
                </button>
              ))}
              {firmFilter && (
                <button
                  type="button"
                  onClick={() => setFirmFilter(null)}
                  className="ml-1 inline-flex items-center gap-1 whitespace-nowrap rounded border border-[#e5be67]/40 bg-[#e5be67]/10 px-2 py-0.5 font-mono text-[11px] text-[#e5be67]"
                >
                  Firm: {firmFilter}
                  <X className="h-3 w-3" />
                </button>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-2 text-[11px]">
              <button
                type="button"
                onClick={() => setShowVectors((v) => !v)}
                className={`whitespace-nowrap rounded border px-2 py-1 transition ${
                  showVectors
                    ? 'border-[#4fd1b5]/50 bg-[#0e2630] text-[#4fd1b5]'
                    : 'border-[#1d3446] text-[#6f8a9c]'
                }`}
              >
                Trade Vectors
              </button>
              <button
                type="button"
                onClick={() => setShowGeoShocks((v) => !v)}
                className={`whitespace-nowrap rounded border px-2 py-1 transition ${
                  showGeoShocks
                    ? 'border-[#e5be67]/50 bg-[#241f14] text-[#e5be67]'
                    : 'border-[#1d3446] text-[#6f8a9c]'
                }`}
              >
                Geo Shocks
              </button>
              <button
                type="button"
                onClick={() => setShowGeophysics((v) => !v)}
                className={`whitespace-nowrap rounded border px-2 py-1 transition ${
                  showGeophysics
                    ? 'border-sky-400/50 bg-sky-500/10 text-sky-300'
                    : 'border-[#1d3446] text-[#6f8a9c]'
                }`}
              >
                NOAA / USGS
              </button>
            </div>
          </div>

          {/* Real Interactive Google Maps Platform Telemetry Canvas */}
          <PlanetaryGoogleMap
            radar={radar}
            filteredSignals={filteredSignals}
            selectedTradeId={resolvedSelection.trade?.id}
            selectedGeoId={resolvedSelection.geo?.id}
            selectedHubId={resolvedSelection.hub?.id}
            showVectors={showVectors}
            showGeoShocks={showGeoShocks}
            showGeophysics={showGeophysics}
            onSelect={setSelection}
            onHoverReadout={setHoverReadout}
          />

          {/* Map Legend & Live Coordinate Hover Readout */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#1a2f40] bg-[#08141e] px-5 py-2.5 text-[11px]">
            <div className="truncate font-mono text-[#a9bfcd]">{hoverReadout}</div>
            <div className="flex flex-wrap items-center gap-4 shrink-0 font-mono text-[#8ea6b5]">
              <span className="text-[#4fd1b5]">━ BUY Inflow Arc</span>
              <span className="text-rose-400">━ SELL Outflow Arc</span>
              <span className="text-[#e5be67]">◆ Geopolitical Shock</span>
              <span className="text-sky-300">○ USGS Seismic</span>
            </div>
          </div>
        </div>

        {/* Right 4 Columns: Live Dossier Inspector */}
        <div className="flex flex-col rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-4">
          <div className="flex items-center justify-between border-b border-[#1a2f40] pb-3">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-[#edf4f7]">
              <Radio className="h-4 w-4 text-[#4fd1b5]" />
              Radar Target Dossier
            </h3>
            <span className="font-mono text-[11px] text-[#8ea6b5]">
              {resolvedSelection.trade
                ? 'VERIFIED TRADE VECTOR'
                : resolvedSelection.geo
                  ? 'GEOPOLITICAL EVENT'
                  : resolvedSelection.hub
                    ? 'FINANCIAL HUB'
                    : 'STANDBY'}
            </span>
          </div>

          {resolvedSelection.trade && (() => {
            const sig = resolvedSelection.trade;
            const linkedGeos = radar.geopoliticalEvents.filter((g) =>
              sig.correlatedGeoEventIds.includes(g.id)
            );
            return (
              <div className="mt-4 flex flex-1 flex-col space-y-4 text-xs">
                <div>
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-sm font-semibold text-[#4fd1b5]">
                      {sig.venue} #{sig.primaryTradeId}
                    </span>
                    <span
                      className={`font-mono font-semibold ${
                        sig.side === 'BUY' ? 'text-[#4fd1b5]' : 'text-rose-400'
                      }`}
                    >
                      {sig.side} {sig.orderType}
                    </span>
                  </div>
                  <div className="mt-1 font-mono text-[11px] text-[#8ea6b5]">
                    {sig.symbol} · ${sig.impactUsd.toLocaleString(undefined, { minimumFractionDigits: 2 })} · Energy {sig.energyScore}/100
                  </div>
                </div>

                <div className="space-y-1.5 border-y border-[#142635] py-3">
                  <div className="flex justify-between">
                    <span className="text-[#8ea6b5]">Energy Corridor</span>
                    <span className="font-mono text-[#edf4f7]">
                      {sig.originHub.city} → {sig.venueHub.city}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8ea6b5]">Behavioral Firm</span>
                    <span className="font-medium text-[#e5be67]">
                      {sig.firm} ({Math.round(sig.confidence * 100)}%)
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8ea6b5]">Receipt SHA-256</span>
                    <span className="font-mono text-[#a9bfcd]">{sig.receiptHash}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8ea6b5]">Verified Fills</span>
                    <span className="font-mono text-[#edf4f7]">
                      {sig.tradeIds.length} ({sig.totalVolume} @ ${sig.price.toLocaleString()})
                    </span>
                  </div>
                </div>

                <div className="text-[11px] leading-relaxed text-amber-300/90">
                  Provenance split: Trade IDs are verified live {sig.venue} prints; firm desk attribution (“{sig.firm}”) is behavioral inference because public venues do not expose legal counterparty names.
                </div>

                {/* Linked Geopolitical Correlations */}
                <div className="flex-1">
                  <div className="text-[11px] font-medium text-[#8ea6b5]">
                    Correlated Geopolitical Drivers ({linkedGeos.length})
                  </div>
                  {linkedGeos.length === 0 ? (
                    <div className="mt-2 text-[11px] text-[#6f8a9c]">
                      No direct regional shock overlapping this corridor in the current window.
                    </div>
                  ) : (
                    <div className="mt-2 space-y-2">
                      {linkedGeos.map((ev) => (
                        <button
                          key={ev.id}
                          type="button"
                          onClick={() => setSelection({ kind: 'geo', id: ev.id })}
                          className="block w-full rounded border border-[#182e3f] bg-[#061119] p-2.5 text-left transition hover:border-[#e5be67]/60"
                        >
                          <div className="flex items-center justify-between font-mono text-[10px] text-[#e5be67]">
                            <span>
                              {ev.region} · {ev.category}
                            </span>
                            <span>r={ev.correlationScore}</span>
                          </div>
                          <div className="mt-1 line-clamp-2 text-[11px] text-[#edf4f7]">{ev.title}</div>
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                <div className="flex items-center gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => void handleCopyTradeProof(sig)}
                    className="inline-flex flex-1 items-center justify-center gap-1.5 rounded border border-[#2a4559] bg-[#061119] px-3 py-2 font-mono text-[11px] text-[#edf4f7] transition hover:border-[#4fd1b5]"
                  >
                    {copiedId === sig.id ? (
                      <>
                        <Check className="h-3.5 w-3.5 text-[#4fd1b5]" />
                        Copied Receipt JSON
                      </>
                    ) : (
                      <>
                        <Copy className="h-3.5 w-3.5" />
                        Copy Proof JSON
                      </>
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={() => setFirmFilter(firmFilter === sig.firm ? null : sig.firm)}
                    className="whitespace-nowrap rounded border border-[#2a4559] bg-[#0f202e] px-3 py-2 text-[11px] text-[#e5be67] hover:border-[#e5be67]"
                  >
                    {firmFilter === sig.firm ? 'Clear Firm' : 'Filter Firm'}
                  </button>
                </div>
              </div>
            );
          })()}

          {resolvedSelection.geo && (() => {
            const ev = resolvedSelection.geo;
            const linkedTrades = allSignals.filter((s) => s.correlatedGeoEventIds.includes(ev.id));
            return (
              <div className="mt-4 flex flex-1 flex-col space-y-4 text-xs">
                <div>
                  <div className="font-mono text-[11px] text-[#e5be67]">
                    {ev.region} · {ev.category} · {ev.source}
                  </div>
                  <h4 className="mt-1.5 text-sm font-semibold leading-snug text-[#edf4f7]">{ev.title}</h4>
                </div>

                <div className="space-y-1.5 border-y border-[#142635] py-3">
                  <div className="flex justify-between">
                    <span className="text-[#8ea6b5]">Market Bias</span>
                    <span
                      className={`font-mono font-semibold ${
                        ev.marketBias === 'RISK_OFF'
                          ? 'text-rose-400'
                          : ev.marketBias === 'RISK_ON'
                            ? 'text-[#4fd1b5]'
                            : 'text-[#e5be67]'
                      }`}
                    >
                      {ev.marketBias.replace('_', ' ')}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8ea6b5]">Impact / Correlation r</span>
                    <span className="font-mono tabular-nums text-[#edf4f7]">
                      {ev.impactScore}/100 · r = {ev.correlationScore}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#8ea6b5]">Correlated Trade Flow</span>
                    <span className="font-mono tabular-nums text-[#4fd1b5]">
                      {ev.correlatedTradeCount} clusters ({formatUsdCompact(ev.correlatedFlowUsd)})
                    </span>
                  </div>
                </div>

                <p className="text-[11px] leading-relaxed text-[#a9bfcd]">{ev.correlationRationale}</p>

                <div className="flex-1">
                  <div className="text-[11px] font-medium text-[#8ea6b5]">
                    Correlated Verified Trades ({linkedTrades.length})
                  </div>
                  <div className="mt-2 max-h-48 space-y-1.5 overflow-y-auto">
                    {linkedTrades.slice(0, 6).map((sig) => (
                      <button
                        key={sig.id}
                        type="button"
                        onClick={() => setSelection({ kind: 'trade', id: sig.id })}
                        className="flex w-full items-center justify-between rounded border border-[#182e3f] bg-[#061119] px-2.5 py-2 text-left font-mono text-[11px] hover:border-[#4fd1b5]"
                      >
                        <span className="text-[#4fd1b5]">
                          {sig.venue} #{sig.primaryTradeId}
                        </span>
                        <span className="text-[#e5be67]">{sig.firm}</span>
                        <span className="tabular-nums text-[#edf4f7]">{formatUsdCompact(sig.impactUsd)}</span>
                      </button>
                    ))}
                  </div>
                </div>

                {ev.link && (
                  <a
                    href={ev.link}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center justify-center gap-1.5 rounded border border-[#2a4559] bg-[#061119] px-3 py-2 text-[11px] font-medium text-[#edf4f7] hover:border-[#e5be67]"
                  >
                    Open Source Dispatch ({ev.source})
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                )}
              </div>
            );
          })()}

          {resolvedSelection.hub && (() => {
            const hub = resolvedSelection.hub;
            const hubTrades = allSignals.filter(
              (s) => s.originHub.id === hub.id || s.venueHub.id === hub.id
            );
            return (
              <div className="mt-4 flex flex-1 flex-col space-y-4 text-xs">
                <div>
                  <div className="font-mono text-[11px] text-[#4fd1b5]">
                    {hub.role.replace(/_/g, ' ')} · {hub.region}
                  </div>
                  <h4 className="mt-1 text-sm font-semibold text-[#edf4f7]">{hub.name}</h4>
                  <div className="mt-0.5 font-mono text-[11px] text-[#8ea6b5]">
                    {hub.city} ({hub.lat}°, {hub.lon}°)
                  </div>
                </div>

                <div className="space-y-1.5 border-y border-[#142635] py-3 font-mono tabular-nums">
                  <div className="flex justify-between">
                    <span className="font-sans text-[#8ea6b5]">Net Financial Energy</span>
                    <span className={hub.netFlowUsd >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                      {hub.netFlowUsd >= 0 ? '+' : ''}
                      {formatUsdCompact(hub.netFlowUsd)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="font-sans text-[#8ea6b5]">Buy Inflow / Sell Outflow</span>
                    <span className="text-[#edf4f7]">
                      {formatUsdCompact(hub.buyFlowUsd)} / {formatUsdCompact(hub.sellFlowUsd)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="font-sans text-[#8ea6b5]">Dominant Firm Desk</span>
                    <span className="font-sans text-[#e5be67]">{hub.dominantFirm}</span>
                  </div>
                </div>

                <div className="flex-1">
                  <div className="text-[11px] font-medium text-[#8ea6b5]">
                    Trades Passing Through Hub ({hubTrades.length})
                  </div>
                  <div className="mt-2 max-h-56 space-y-1.5 overflow-y-auto">
                    {hubTrades.map((sig) => (
                      <button
                        key={sig.id}
                        type="button"
                        onClick={() => setSelection({ kind: 'trade', id: sig.id })}
                        className="flex w-full items-center justify-between rounded border border-[#182e3f] bg-[#061119] px-2.5 py-2 text-left font-mono text-[11px] hover:border-[#4fd1b5]"
                      >
                        <span className="text-[#4fd1b5]">#{sig.primaryTradeId}</span>
                        <span className="text-[#a9bfcd]">{sig.symbol}</span>
                        <span className="tabular-nums text-[#edf4f7]">{formatUsdCompact(sig.impactUsd)}</span>
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            );
          })()}
        </div>
      </section>

      {/* Search-Grounded Geopolitical Risk Score & Energy Price Volatility Correlation */}
      <GeopoliticalRiskScorePanel />

      {/* Venue Print Forensics drawer: sampled prints & behavioral attribution (evidence only) */}
      <details className="rounded-lg border border-[#1a2f40] bg-[#0b1823]">
        <summary className="cursor-pointer px-5 py-3 text-sm font-semibold text-[#8ea6b5]">
          Venue Print Forensics — sampled exchange prints &amp; behavioral attribution (evidence only, not the global view)
        </summary>
        <div className="space-y-6 p-5">
      {/* Middle 2-Column Split: Who Is Moving the Energy (Firms) + Geopolitical Correlations */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Who Is Moving the Global Financial Energy */}
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-6">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h3 className="flex items-center gap-2 text-sm font-semibold text-[#edf4f7]">
                <Activity className="h-4 w-4 text-[#e5be67]" />
                Who Is Moving the Global Energy (Firm Dominance)
              </h3>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Click any firm desk to isolate its verified trade ID vectors on the planetary map.
              </p>
            </div>
            <span className="font-mono text-[11px] text-[#8ea6b5]">BEHAVIORAL INFERENCE</span>
          </div>

          {radar.firms.length === 0 ? (
            <div className="py-10 text-center text-xs text-[#8ea6b5]">
              Aggregating live multi-exchange trade IDs across institutional desks...
            </div>
          ) : (
            <div className="mt-3 divide-y divide-[#132433]">
              {radar.firms.map((firm) => {
                const isActive = firmFilter === firm.firm;
                const buyPct =
                  firm.totalVolumeUsd > 0 ? Math.round((firm.buyUsd / firm.totalVolumeUsd) * 100) : 50;
                return (
                  <button
                    key={firm.firm}
                    type="button"
                    onClick={() => setFirmFilter(isActive ? null : firm.firm)}
                    className={`block w-full py-3 text-left transition ${
                      isActive ? 'bg-[#122636] px-2.5 rounded' : 'hover:bg-[#0e1e2c]/60'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div>
                        <span className="font-semibold text-[#edf4f7]">{firm.firm}</span>
                        <span className="ml-2 text-[11px] text-[#8ea6b5]">
                          {firm.city} · {firm.venues.join(' / ')}
                        </span>
                      </div>
                      <div className="font-mono tabular-nums">
                        <span className="font-semibold text-[#edf4f7]">
                          {formatUsdCompact(firm.totalVolumeUsd)}
                        </span>
                        <span className="ml-2 text-[11px] text-[#e5be67]">{firm.energySharePct}% share</span>
                      </div>
                    </div>

                    {/* Buy vs Sell Directional Energy Bar */}
                    <div className="mt-2 flex h-1.5 w-full overflow-hidden rounded-full bg-[#142635]">
                      <div className="bg-[#4fd1b5]" style={{ width: `${buyPct}%` }} />
                      <div className="bg-rose-500" style={{ width: `${100 - buyPct}%` }} />
                    </div>

                    <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] tabular-nums text-[#8ea6b5]">
                      <span>
                        {firm.verifiedTradeIdCount} Trade IDs · Top #{firm.topTradeId} ({firm.topSymbol})
                      </span>
                      <span
                        className={
                          firm.dominantSide === 'ACCUMULATING'
                            ? 'text-[#4fd1b5]'
                            : firm.dominantSide === 'DISTRIBUTING'
                              ? 'text-rose-400'
                              : 'text-[#e5be67]'
                        }
                      >
                        {firm.dominantSide} ({firm.netEnergyUsd >= 0 ? '+' : ''}
                        {formatUsdCompact(firm.netEnergyUsd)})
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Live Geopolitical Correlations */}
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-6">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h3 className="text-sm font-semibold text-[#edf4f7]">
                Live Geopolitical Intelligence &amp; Market Correlations
              </h3>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Real-time dispatches from BBC, Al Jazeera, The Guardian &amp; CNBC matched against live trade corridors.
              </p>
            </div>
          </div>

          <div className="mt-3 flex flex-wrap gap-1 border-b border-[#142635] pb-2.5 text-[11px]">
            {['ALL', 'North America', 'Europe', 'Asia-Pacific', 'Middle East', 'Global Macro'].map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => setGeoRegionFilter(r)}
                className={`whitespace-nowrap rounded px-2.5 py-1 transition ${
                  geoRegionFilter === r
                    ? 'bg-[#173042] text-[#edf4f7]'
                    : 'text-[#8ea6b5] hover:bg-[#0e1f2d]'
                }`}
              >
                {r === 'ALL' ? 'All Regions' : r}
              </button>
            ))}
          </div>

          {filteredGeoEvents.length === 0 ? (
            <div className="py-10 text-center text-xs text-[#8ea6b5]">
              Syncing live global geopolitical feeds...
            </div>
          ) : (
            <div className="mt-2 max-h-[430px] divide-y divide-[#132433] overflow-y-auto pr-1">
              {filteredGeoEvents.map((ev) => {
                const isSelected = resolvedSelection.geo?.id === ev.id;
                return (
                  <div
                    key={ev.id}
                    className={`py-3 transition ${isSelected ? 'rounded bg-[#112433] px-2.5' : ''}`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px]">
                      <span className="text-[#e5be67]">
                        {ev.region} · {ev.category} · {ev.source}
                      </span>
                      <span
                        className={
                          ev.marketBias === 'RISK_OFF'
                            ? 'text-rose-400'
                            : ev.marketBias === 'RISK_ON'
                              ? 'text-[#4fd1b5]'
                              : 'text-[#e5be67]'
                        }
                      >
                        {ev.marketBias.replace('_', ' ')} · r={ev.correlationScore}
                      </span>
                    </div>

                    <button
                      type="button"
                      onClick={() => setSelection({ kind: 'geo', id: ev.id })}
                      className="mt-1 block text-left text-xs font-medium leading-snug text-[#edf4f7] hover:text-[#4fd1b5]"
                    >
                      {ev.title}
                    </button>

                    <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#8ea6b5]">
                      <span>{ev.correlationRationale}</span>
                      {ev.link && (
                        <a
                          href={ev.link}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 whitespace-nowrap font-mono text-[#a9bfcd] hover:text-[#edf4f7]"
                        >
                          Source <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </section>

      {/* Complete Energy-Moving Trade Ledger (Every Mapped Verified Trade ID) */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1a2f40] pb-4">
          <div>
            <h3 className="flex items-center gap-2 text-sm font-semibold text-[#edf4f7]">
              <ShieldCheck className="h-4 w-4 text-[#4fd1b5]" />
              Every Energy-Moving Trade Mapped (Multi-Exchange Verified Trade IDs)
            </h3>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Real public exchange trade prints across Kraken, Coinbase &amp; Bitstamp linked to geographic corridors, behavioral firm desks, and geopolitical drivers.
            </p>
          </div>

          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#6f8a9c]" />
            <input
              type="text"
              value={ledgerSearch}
              onChange={(e) => setLedgerSearch(e.target.value)}
              placeholder="Search Trade ID, firm, city..."
              className="w-60 rounded-md border border-[#22394c] bg-[#061119] py-2 pl-8 pr-3 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none"
            />
          </div>
        </div>

        {ledgerSignals.length === 0 ? (
          <div className="py-10 text-center text-xs text-[#8ea6b5]">
            No live trade vectors match the current filter.
          </div>
        ) : (
          <div className="mt-2 overflow-x-auto">
            <table className="w-full min-w-[960px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2.5 pr-4 font-medium">Verified Trade ID</th>
                  <th className="py-2.5 pr-4 font-medium">Venue / Pair</th>
                  <th className="py-2.5 pr-4 font-medium">Planetary Corridor</th>
                  <th className="py-2.5 pr-4 font-medium">Mover (Behavioral Firm)</th>
                  <th className="py-2.5 pr-4 text-right font-medium">Energy Moved</th>
                  <th className="py-2.5 pr-4 text-right font-medium">Geo Links</th>
                  <th className="py-2.5 text-right font-medium">Radar</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {ledgerSignals.map((sig) => {
                  const isSelected = resolvedSelection.trade?.id === sig.id;
                  return (
                    <tr
                      key={sig.id}
                      className={isSelected ? 'bg-[#112433]' : 'hover:bg-[#0f202e]/60'}
                    >
                      <td className="py-2.5 pr-4 font-mono tabular-nums">
                        <div className="font-semibold text-[#4fd1b5]">#{sig.primaryTradeId}</div>
                        <div className="text-[11px] text-[#6f8a9c]">
                          {sig.tradeIds.length} {sig.tradeIds.length === 1 ? 'fill' : 'fills'} · {sig.receiptHash.slice(0, 10)}
                        </div>
                      </td>
                      <td className="py-2.5 pr-4">
                        <div className="font-semibold text-[#edf4f7]">{sig.symbol}</div>
                        <div className="font-mono text-[11px] text-[#8ea6b5]">
                          {sig.venue} ·{' '}
                          <span className={sig.side === 'BUY' ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                            {sig.side}
                          </span>
                        </div>
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-[11px] text-[#cfe0ea]">
                        {sig.originHub.city} → {sig.venueHub.city}
                      </td>
                      <td className="py-2.5 pr-4">
                        <div className="font-medium text-[#e5be67]">{sig.firm}</div>
                        <div className="text-[11px] text-[#8ea6b5]">
                          {Math.round(sig.confidence * 100)}% behavioral · {sig.office}
                        </div>
                      </td>
                      <td className="py-2.5 pr-4 text-right font-mono tabular-nums">
                        <div className="font-semibold text-[#edf4f7]">
                          ${sig.impactUsd.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                        </div>
                        <div className="text-[11px] text-[#8ea6b5]">Score {sig.energyScore}/100</div>
                      </td>
                      <td className="py-2.5 pr-4 text-right font-mono tabular-nums text-[#e5be67]">
                        {sig.correlatedGeoEventIds.length} events
                      </td>
                      <td className="py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => setSelection({ kind: 'trade', id: sig.id })}
                          className="whitespace-nowrap rounded border border-[#243d50] bg-[#061119] px-2.5 py-1 font-mono text-[11px] text-[#edf4f7] transition hover:border-[#4fd1b5]"
                        >
                          Track Vector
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
        </div>
      </details>
    </div>
  );
}
