import { useEffect, useRef, useState } from 'react';
import {
  APIProvider,
  APILoadingStatus,
  AdvancedMarker,
  Map as GoogleMap,
  useApiLoadingStatus,
  useMap,
} from '@vis.gl/react-google-maps';
import type {
  GeopoliticalEvent,
  GlobalHubNode,
  PlanetaryRadarSnapshot,
  WhaleBotSignal,
} from '../types';
import { COMPANY_METADATA } from '../companyMetadata';

export type RadarSelection =
  | { kind: 'trade'; id: string }
  | { kind: 'geo'; id: string }
  | { kind: 'hub'; id: string };

interface PlanetaryGoogleMapProps {
  radar: PlanetaryRadarSnapshot;
  filteredSignals: WhaleBotSignal[];
  selectedTradeId?: string;
  selectedGeoId?: string;
  selectedHubId?: string;
  showVectors: boolean;
  showGeoShocks: boolean;
  showGeophysics: boolean;
  onSelect: (sel: RadarSelection) => void;
  onHoverReadout: (text: string) => void;
}

const CAMERA_PRESETS: Array<{
  id: string;
  label: string;
  center: { lat: number; lng: number };
  zoom: number;
}> = [
  { id: 'global', label: 'Global', center: { lat: 28, lng: 8 }, zoom: 2.2 },
  { id: 'atlantic', label: 'US / Atlantic', center: { lat: 41, lng: -68 }, zoom: 3.6 },
  { id: 'europe', label: 'Europe / UK', center: { lat: 51, lng: 6 }, zoom: 4.5 },
  { id: 'mena', label: 'Middle East', center: { lat: 28, lng: 45 }, zoom: 4.4 },
  { id: 'apac', label: 'Asia-Pacific', center: { lat: 22, lng: 118 }, zoom: 3.6 },
  {
    id: 'hq',
    label: 'Belfast HQ',
    center: COMPANY_METADATA.headquartersCoords,
    zoom: 6.2,
  },
];

function formatUsdCompact(n: number): string {
  const abs = Math.abs(n);
  const sign = n < 0 ? '-' : '';
  if (abs >= 1_000_000) return `${sign}$${(abs / 1_000_000).toFixed(2)}M`;
  if (abs >= 1_000) return `${sign}$${(abs / 1_000).toFixed(1)}K`;
  return `${sign}$${abs.toFixed(0)}`;
}

interface VectorOverlaysProps {
  radar: PlanetaryRadarSnapshot;
  filteredSignals: WhaleBotSignal[];
  selectedTradeId?: string;
  selectedGeoId?: string;
  showVectors: boolean;
  showGeoShocks: boolean;
  showGeophysics: boolean;
  onSelect: (sel: RadarSelection) => void;
  onHoverReadout: (text: string) => void;
}

function GeodesicOverlays({
  radar,
  filteredSignals,
  selectedTradeId,
  selectedGeoId,
  showVectors,
  showGeoShocks,
  showGeophysics,
  onSelect,
  onHoverReadout,
}: VectorOverlaysProps) {
  const map = useMap();
  const polylinesRef = useRef<google.maps.Polyline[]>([]);
  const circlesRef = useRef<google.maps.Circle[]>([]);
  const selectRef = useRef(onSelect);
  const hoverRef = useRef(onHoverReadout);

  selectRef.current = onSelect;
  hoverRef.current = onHoverReadout;

  // Imperatively manage real geodesic Polylines & USGS seismic Circles in refs
  useEffect(() => {
    if (!map) return;

    // Clear previous overlays cleanly
    for (const line of polylinesRef.current) {
      line.setMap(null);
    }
    for (const circle of circlesRef.current) {
      circle.setMap(null);
    }
    polylinesRef.current = [];
    circlesRef.current = [];

    const createdLines: google.maps.Polyline[] = [];
    const createdCircles: google.maps.Circle[] = [];

    // 1. Live Geodesic Trade Energy Corridors (Firm Desk -> Verified Execution Venue)
    if (showVectors) {
      for (const sig of filteredSignals) {
        const isSelected = selectedTradeId === sig.id;
        const color = sig.side === 'BUY' ? '#4fd1b5' : '#f43f5e';
        const sameCity =
          Math.abs(sig.originHub.lat - sig.venueHub.lat) < 0.2 &&
          Math.abs(sig.originHub.lon - sig.venueHub.lon) < 0.2;

        const path: google.maps.LatLngLiteral[] = sameCity
          ? [
              { lat: sig.originHub.lat, lng: sig.originHub.lon },
              { lat: sig.originHub.lat + 2.4, lng: sig.originHub.lon + 3.2 },
              { lat: sig.venueHub.lat, lng: sig.venueHub.lon },
            ]
          : [
              { lat: sig.originHub.lat, lng: sig.originHub.lon },
              { lat: sig.venueHub.lat, lng: sig.venueHub.lon },
            ];

        const line = new google.maps.Polyline({
          map,
          path,
          geodesic: true,
          strokeColor: color,
          strokeOpacity: isSelected ? 0.98 : 0.62,
          strokeWeight: isSelected ? 3.8 : Math.max(1.8, Math.min(3.2, sig.energyScore / 32)),
          zIndex: isSelected ? 40 : 20,
          icons: [
            {
              icon: {
                path: google.maps.SymbolPath.FORWARD_CLOSED_ARROW,
                scale: isSelected ? 3.2 : 2.3,
                fillColor: color,
                fillOpacity: 0.95,
                strokeColor: '#061119',
                strokeWeight: 0.8,
              },
              offset: '55%',
            },
          ],
        });

        line.addListener('click', () => {
          selectRef.current({ kind: 'trade', id: sig.id });
        });
        line.addListener('mouseover', () => {
          hoverRef.current(
            `Verified ${sig.venue} #${sig.primaryTradeId} · ${sig.symbol} ${sig.side} $${sig.impactUsd.toLocaleString()} · ${sig.originHub.city} → ${sig.venueHub.city} · Behavioral: ${sig.firm}`
          );
        });

        createdLines.push(line);
      }
    }

    // 2. Geopolitical Shock Correlation Vectors (Geopolitical Epicenter -> Financial Hub)
    if (showGeoShocks) {
      const dashSymbol: google.maps.Symbol = {
        path: 'M 0,-1 0,1',
        strokeOpacity: 0.7,
        scale: 2.5,
      };
      for (const ev of radar.geopoliticalEvents.slice(0, 8)) {
        const isGeoSelected = selectedGeoId === ev.id;
        for (const hubId of ev.affectedHubs.slice(0, 2)) {
          const hub = radar.hubs.find((h) => h.id === hubId);
          if (!hub) continue;
          const line = new google.maps.Polyline({
            map,
            path: [
              { lat: ev.lat, lng: ev.lon },
              { lat: hub.lat, lng: hub.lon },
            ],
            geodesic: true,
            strokeColor: '#e5be67',
            strokeOpacity: isGeoSelected ? 0.9 : 0,
            strokeWeight: isGeoSelected ? 2 : 1.2,
            zIndex: isGeoSelected ? 35 : 10,
            icons: isGeoSelected
              ? undefined
              : [
                  {
                    icon: dashSymbol,
                    offset: '0',
                    repeat: '14px',
                  },
                ],
          });
          line.addListener('click', () => {
            selectRef.current({ kind: 'geo', id: ev.id });
          });
          createdLines.push(line);
        }
      }
    }

    // 3. Live USGS Global Seismic Rings
    if (showGeophysics) {
      for (const q of radar.geophysics.recentQuakes.slice(0, 12)) {
        const radiusMeters = Math.max(140_000, Math.round((q.mag - 3.5) * 165_000));
        const circle = new google.maps.Circle({
          map,
          center: { lat: q.lat, lng: q.lon },
          radius: radiusMeters,
          strokeColor: '#38bdf8',
          strokeOpacity: 0.72,
          strokeWeight: 1.2,
          fillColor: '#38bdf8',
          fillOpacity: 0.14,
          zIndex: 8,
        });
        circle.addListener('mouseover', () => {
          hoverRef.current(
            `USGS Live Seismic M${q.mag} · ${q.place} (${q.lat}°, ${q.lon}°) · ${new Date(q.time).toLocaleTimeString('en-GB', { hour12: false })} UTC`
          );
        });
        createdCircles.push(circle);
      }
    }

    polylinesRef.current = createdLines;
    circlesRef.current = createdCircles;

    return () => {
      for (const line of createdLines) line.setMap(null);
      for (const circle of createdCircles) circle.setMap(null);
    };
  }, [
    map,
    radar,
    filteredSignals,
    selectedTradeId,
    selectedGeoId,
    showVectors,
    showGeoShocks,
    showGeophysics,
  ]);

  // Subtle live arrow pulse animation along active trade corridors
  useEffect(() => {
    if (!showVectors) return;
    let offset = 15;
    const timer = window.setInterval(() => {
      offset = (offset + 6) % 92;
      for (const line of polylinesRef.current) {
        const icons = line.get('icons') as google.maps.IconSequence[] | undefined;
        if (icons && icons.length === 1 && !icons[0].repeat) {
          icons[0].offset = `${offset}%`;
          line.set('icons', icons);
        }
      }
    }, 260);
    return () => window.clearInterval(timer);
  }, [showVectors, filteredSignals]);

  return null;
}

function CameraController({
  targetCamera,
}: {
  targetCamera: { center: { lat: number; lng: number }; zoom: number; seq: number } | null;
}) {
  const map = useMap();
  useEffect(() => {
    if (!map || !targetCamera) return;
    map.panTo(targetCamera.center);
    map.setZoom(targetCamera.zoom);
  }, [map, targetCamera]);
  return null;
}

function RadarMapInner({
  radar,
  filteredSignals,
  selectedTradeId,
  selectedGeoId,
  selectedHubId,
  showVectors,
  showGeoShocks,
  showGeophysics,
  onSelect,
  onHoverReadout,
}: PlanetaryGoogleMapProps) {
  const status = useApiLoadingStatus();
  const [mapTypeId, setMapTypeId] = useState<'roadmap' | 'hybrid' | 'terrain'>('roadmap');
  const [activePreset, setActivePreset] = useState<string>('global');
  const [targetCamera, setTargetCamera] = useState<{
    center: { lat: number; lng: number };
    zoom: number;
    seq: number;
  } | null>(null);

  function jumpToPreset(preset: (typeof CAMERA_PRESETS)[number]) {
    setActivePreset(preset.id);
    setTargetCamera((prev) => ({
      center: preset.center,
      zoom: preset.zoom,
      seq: (prev?.seq ?? 0) + 1,
    }));
  }

  if (status === APILoadingStatus.FAILED || status === APILoadingStatus.AUTH_FAILURE) {
    return (
      <div className="flex h-[520px] items-center justify-center bg-[#061018] p-6 text-center text-xs text-[#8ea6b5]">
        Unable to initialize Google Maps JavaScript SDK. Verify network connectivity or API key configuration.
      </div>
    );
  }

  return (
    <div className="flex flex-col">
      {/* Camera Region Presets & Map Type Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#142635] bg-[#07131d] px-4 py-2 text-[11px]">
        <div className="flex flex-wrap items-center gap-1">
          {CAMERA_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              onClick={() => jumpToPreset(preset)}
              className={`whitespace-nowrap rounded px-2.5 py-1 font-medium transition ${
                activePreset === preset.id
                  ? 'bg-[#173042] text-[#edf4f7]'
                  : 'text-[#8ea6b5] hover:bg-[#0e1f2d] hover:text-[#edf4f7]'
              }`}
            >
              {preset.label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-1">
          {(
            [
              { id: 'roadmap', label: 'Dark Vector' },
              { id: 'hybrid', label: 'Satellite' },
              { id: 'terrain', label: 'Terrain' },
            ] as const
          ).map((mode) => (
            <button
              key={mode.id}
              type="button"
              onClick={() => setMapTypeId(mode.id)}
              className={`whitespace-nowrap rounded border px-2 py-0.5 font-mono transition ${
                mapTypeId === mode.id
                  ? 'border-[#4fd1b5]/60 bg-[#0e2630] text-[#4fd1b5]'
                  : 'border-[#1d3446] text-[#8ea6b5] hover:text-[#edf4f7]'
              }`}
            >
              {mode.label}
            </button>
          ))}
        </div>
      </div>

      {/* Real Interactive Google Map Canvas (explicit height prevents 0x0 collapse) */}
      <div className="relative h-[520px] w-full bg-[#061018]">
        <GoogleMap
          mapId="DEMO_MAP_ID"
          colorScheme="DARK"
          mapTypeId={mapTypeId}
          defaultCenter={{ lat: 28, lng: 8 }}
          defaultZoom={2.2}
          minZoom={2}
          maxZoom={14}
          gestureHandling="greedy"
          disableDefaultUI={false}
          streetViewControl={false}
          mapTypeControl={false}
          fullscreenControl={true}
          zoomControl={true}
          internalUsageAttributionIds={['gmp_mcp_codeassist_v1_aistudio']}
          style={{ width: '100%', height: '100%' }}
        >
          <CameraController targetCamera={targetCamera} />

          <GeodesicOverlays
            radar={radar}
            filteredSignals={filteredSignals}
            selectedTradeId={selectedTradeId}
            selectedGeoId={selectedGeoId}
            showVectors={showVectors}
            showGeoShocks={showGeoShocks}
            showGeophysics={showGeophysics}
            onSelect={onSelect}
            onHoverReadout={onHoverReadout}
          />

          {/* Corporate Headquarters Anchor: R&A Consulting / Aureon Zorza Technologies (Belfast, UK) */}
          <AdvancedMarker
            position={COMPANY_METADATA.headquartersCoords}
            title={`${COMPANY_METADATA.tradingName} — ${COMPANY_METADATA.registeredName} (${COMPANY_METADATA.companyNumber})`}
            zIndex={260}
            onMouseEnter={() =>
              onHoverReadout(
                `HQ: ${COMPANY_METADATA.registeredName} (${COMPANY_METADATA.companyNumber}) · Trading as ${COMPANY_METADATA.tradingName} · ${COMPANY_METADATA.registeredOffice}`
              )
            }
          >
            <div className="flex items-center gap-1.5 rounded border border-[#e5be67] bg-[#061119]/95 px-2 py-1 font-mono text-[10px] font-semibold text-[#e5be67] shadow-md">
              <span className="inline-block h-2 w-2 rotate-45 bg-[#e5be67]" />
              <span>BELFAST HQ · {COMPANY_METADATA.companyNumber}</span>
            </div>
          </AdvancedMarker>

          {/* Global Financial & Exchange Hub Advanced Markers */}
          {radar.hubs.map((hub: GlobalHubNode) => {
            const isSelected = selectedHubId === hub.id;
            const accentClass =
              hub.role === 'EXCHANGE_VENUE'
                ? 'border-[#4fd1b5] text-[#4fd1b5]'
                : hub.netFlowUsd < 0
                  ? 'border-rose-400 text-rose-300'
                  : 'border-[#e5be67] text-[#e5be67]';
            const dotColor =
              hub.role === 'EXCHANGE_VENUE'
                ? 'bg-[#4fd1b5]'
                : hub.netFlowUsd < 0
                  ? 'bg-rose-400'
                  : 'bg-[#e5be67]';

            return (
              <AdvancedMarker
                key={hub.id}
                position={{ lat: hub.lat, lng: hub.lon }}
                title={`${hub.name} (${hub.city})`}
                zIndex={isSelected ? 400 : 180}
                onClick={() => onSelect({ kind: 'hub', id: hub.id })}
                onMouseEnter={() =>
                  onHoverReadout(
                    `${hub.name} (${hub.city}) · Net ${formatUsdCompact(hub.netFlowUsd)} · ${hub.tradeCount} trade vectors · Lead: ${hub.dominantFirm}`
                  )
                }
              >
                <div
                  className={`flex cursor-pointer items-center gap-1.5 rounded border bg-[#061119]/90 px-2 py-0.5 font-mono text-[10px] transition ${
                    isSelected ? 'scale-110 ring-1 ring-white/60 ' : ''
                  }${accentClass}`}
                >
                  <span className={`inline-block h-2 w-2 rounded-full ${dotColor}`} />
                  <span className="font-semibold text-[#edf4f7]">{hub.city.split(' / ')[0]}</span>
                  {hub.tradeCount > 0 && (
                    <span className="tabular-nums opacity-90">{formatUsdCompact(hub.netFlowUsd)}</span>
                  )}
                </div>
              </AdvancedMarker>
            );
          })}

          {/* Live Geopolitical Shock Epicenter Advanced Markers */}
          {showGeoShocks &&
            radar.geopoliticalEvents.slice(0, 10).map((ev: GeopoliticalEvent) => {
              const isSelected = selectedGeoId === ev.id;
              const biasColor =
                ev.marketBias === 'RISK_OFF'
                  ? 'border-rose-400 bg-rose-950/90 text-rose-200'
                  : ev.marketBias === 'RISK_ON'
                    ? 'border-[#4fd1b5] bg-[#0a262c]/90 text-[#4fd1b5]'
                    : 'border-[#e5be67] bg-[#241d0f]/90 text-[#e5be67]';

              return (
                <AdvancedMarker
                  key={ev.id}
                  position={{ lat: ev.lat, lng: ev.lon }}
                  title={`[${ev.region}] ${ev.title}`}
                  zIndex={isSelected ? 450 : 140}
                  onClick={() => onSelect({ kind: 'geo', id: ev.id })}
                  onMouseEnter={() =>
                    onHoverReadout(
                      `[${ev.region} · ${ev.category}] ${ev.title} · Impact ${ev.impactScore}/100 · r=${ev.correlationScore}`
                    )
                  }
                >
                  <div
                    className={`flex cursor-pointer items-center gap-1 rounded border px-1.5 py-0.5 font-mono text-[10px] shadow transition ${
                      isSelected ? 'scale-110 ring-1 ring-[#e5be67] ' : ''
                    }${biasColor}`}
                  >
                    <span className="inline-block h-1.5 w-1.5 rotate-45 bg-current" />
                    <span>{ev.category.split(' ')[0]}</span>
                    <span className="tabular-nums opacity-85">r={ev.correlationScore}</span>
                  </div>
                </AdvancedMarker>
              );
            })}
        </GoogleMap>
      </div>
    </div>
  );
}

export function PlanetaryGoogleMap(props: PlanetaryGoogleMapProps) {
  const apiKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY as string | undefined;

  if (!apiKey) {
    return (
      <div className="flex h-[520px] items-center justify-center bg-[#061018] p-6 text-center text-xs text-[#8ea6b5]">
        Google Maps API key (`VITE_GOOGLE_MAPS_API_KEY`) is not yet configured in the environment.
      </div>
    );
  }

  return (
    <APIProvider apiKey={apiKey} libraries={['marker']} language="en" region="GB">
      <RadarMapInner {...props} />
    </APIProvider>
  );
}
