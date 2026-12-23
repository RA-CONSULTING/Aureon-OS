/**
 * Aggregated Planetary, Orbital, Hazard, Aviation & Read-Only Public Crypto Feeds Hook.
 *
 * Talks strictly to :8790 (/api/planetary/{globe,ovation,omm,stream}) for public
 * agency feeds so browser clients never hammer NOAA/USGS/EONET/CelesTrak/OpenSky
 * directly, plus optional read-only public Binance Spot & Kraken Spot v2 trade
 * ticks (orders=0) for live geodesic market arcs.
 *
 * Retains last-known-good geometry on network drops while rendering explicit
 * LIVE / DELAYED / STALE / PARTIAL / OFFLINE badges and observedAt/retrievedAt.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import type { OmmObject } from "./sgp4Worker";

export interface Layer01Meta {
  available?: boolean;
  evidence_layer?: string;
  source_url?: string;
  observedAt?: string | null;
  retrievedAt?: string | null;
  poll_cadence_s?: number;
  freshness?: "LIVE" | "DELAYED" | "STALE" | "PARTIAL" | "OFFLINE";
  orders?: number;
  release_boundary?: string;
}

export interface QuakeEvent {
  id: string;
  lon: number;
  lat: number;
  depth_km: number;
  mag: number;
  place: string;
  time_utc: string | null;
  pulse_radius: number;
  depth_tier: "shallow" | "intermediate" | "deep";
}

export interface EonetEvent {
  id: string;
  title: string;
  categories: string[];
  sources: string[];
  geometry_type: string;
  lon: number;
  lat: number;
  date_utc: string | null;
}

export interface AircraftState {
  icao24: string;
  callsign: string;
  origin_country: string;
  lon: number;
  lat: number;
  baro_altitude_m: number | null;
  on_ground: boolean;
  velocity_m_s: number | null;
  true_track_deg: number | null;
  vertical_rate_m_s: number | null;
}

export interface LiveCryptoTick {
  id: string;
  venue: "binance" | "kraken";
  symbol: string;
  side: "BUY" | "SELL";
  price: number;
  qty: number;
  notionalUsd: number;
  observedAt: string;
  orders: 0;
}

export interface AurisNodeStatus {
  name: string;
  status: "live" | "no_data";
  confidence: number | null;
  verdict: string;
  reasoning?: string | null;
}

export interface PlanetaryGlobeSnapshot {
  schema?: string;
  generated_at?: string;
  truth_status?: string;
  release_boundary?: string;
  orders?: number;
  layer_01_source_linked?: {
    swpc?: {
      solar_wind_plasma?: Layer01Meta & {
        proton_speed_km_s?: number | null;
        proton_density_cm3?: number | null;
        l1_transit_eta_min?: number | null;
        dynamic_pressure_npa?: number | null;
      };
      solar_wind_imf?: Layer01Meta & {
        bt_nt?: number | null;
        bz_gsm_nt?: number | null;
        southward_coupling?: boolean;
      };
      kp_and_scales?: Layer01Meta & {
        canonical_kp?: number | null;
        derived_g_scale?: string;
        forecast_72h_slots_count?: number;
      };
      xrays_and_alerts?: Layer01Meta & {
        flare_class?: string | null;
        active_alerts_count?: number;
      };
      ovation_aurora?: Layer01Meta & {
        width?: number;
        height?: number;
        max_aurora_pct?: number | null;
        peak_lon_deg?: number;
        peak_lat_deg?: number;
        grid_b64?: string | null;
      };
    };
    orbital?: {
      stations?: Layer01Meta & { count?: number; six_digit_norad_count?: number; objects?: OmmObject[] };
      active?: Layer01Meta & { count?: number; six_digit_norad_count?: number; objects?: OmmObject[] };
    };
    hazards?: {
      usgs_earthquakes?: Layer01Meta & { count?: number; max_mag?: number | null; events?: QuakeEvent[] };
      nasa_eonet?: Layer01Meta & { count?: number; events?: EonetEvent[] };
    };
    aviation?: Layer01Meta & { count?: number; aircraft?: AircraftState[] };
  };
  layer_02_company_recorded?: {
    evidence_layer?: string;
    caveat?: string;
    hnc_field?: {
      lambda_t?: number;
      coherence_gamma?: number;
      consciousness_psi?: number;
      symbolic_life_score?: number;
      rung?: string;
    } | null;
    auris_lattice?: {
      available?: boolean;
      nodes?: AurisNodeStatus[];
      hold_nodes?: string[];
    };
    rf_benchmark?: {
      available?: boolean;
      latest?: {
        gate_trail?: Array<{ gate_id?: string; metrics?: { z_lag_max?: number; z_fold_max?: number }; reason?: string }>;
      } | null;
    };
    wave_dwc_substrates?: {
      available?: boolean;
      dwc?: { live?: { residual?: number; coherence?: number } | null };
      wave?: { live?: { coherence?: number } | null };
    };
  };
  layer_03_authority_required?: {
    evidence_layer?: string;
    release_boundary?: string;
    default_approval?: boolean;
    conscience_veto?: {
      hard_veto_active?: boolean;
      hard_veto_reason?: string;
    } | null;
  };
}

export interface PlanetaryFeedsState {
  snapshot: PlanetaryGlobeSnapshot | null;
  ovationGrid: Uint8Array | null;
  ovationMeta: Layer01Meta & { max_aurora_pct?: number | null; peak_lon_deg?: number; peak_lat_deg?: number } | null;
  ommStations: OmmObject[];
  ommActive: OmmObject[];
  ommSixDigitCount: number;
  cryptoTicks: LiveCryptoTick[];
  cryptoStatus: "LIVE" | "OFFLINE";
  connectionState: "LIVE" | "DELAYED" | "STALE" | "PARTIAL" | "OFFLINE";
  lastFetchedAt: number | null;
  refreshNow: (liveNetwork?: boolean) => Promise<void>;
}

function decodeBase64Bytes(b64: string): Uint8Array | null {
  try {
    const bin = window.atob(b64);
    const arr = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i += 1) {
      arr[i] = bin.charCodeAt(i);
    }
    return arr;
  } catch {
    return null;
  }
}

export function usePlanetaryFeeds(enablePublicCryptoWs = true): PlanetaryFeedsState {
  const [snapshot, setSnapshot] = useState<PlanetaryGlobeSnapshot | null>(null);
  const [ovationGrid, setOvationGrid] = useState<Uint8Array | null>(null);
  const [ovationMeta, setOvationMeta] = useState<PlanetaryFeedsState["ovationMeta"]>(null);
  const [ommStations, setOmmStations] = useState<OmmObject[]>([]);
  const [ommActive, setOmmActive] = useState<OmmObject[]>([]);
  const [ommSixDigitCount, setOmmSixDigitCount] = useState(0);
  const [cryptoTicks, setCryptoTicks] = useState<LiveCryptoTick[]>([]);
  const [cryptoStatus, setCryptoStatus] = useState<"LIVE" | "OFFLINE">("OFFLINE");
  const [connectionState, setConnectionState] = useState<PlanetaryFeedsState["connectionState"]>("OFFLINE");
  const [lastFetchedAt, setLastFetchedAt] = useState<number | null>(null);

  const mountedRef = useRef(true);
  const lastGoodSnapshotRef = useRef<PlanetaryGlobeSnapshot | null>(null);

  const refreshNow = useCallback(async (liveNetwork = false) => {
    const q = liveNetwork ? "?refresh=1" : "";
    try {
      const [globeRes, ovationRes, ommRes] = await Promise.all([
        fetch(`/api/planetary/globe${q}`, { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
        fetch(`/api/planetary/ovation${q}`, { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
        fetch(`/api/planetary/omm${q}`, { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
      ]);
      if (!mountedRef.current) return;

      if (globeRes && typeof globeRes === "object") {
        lastGoodSnapshotRef.current = globeRes as PlanetaryGlobeSnapshot;
        setSnapshot(globeRes as PlanetaryGlobeSnapshot);
        setLastFetchedAt(Date.now());
        setConnectionState(globeRes.truth_status === "no_data" ? "PARTIAL" : "LIVE");
      } else if (lastGoodSnapshotRef.current) {
        setConnectionState("STALE");
      } else {
        setConnectionState("OFFLINE");
      }

      const ov = ovationRes?.ovation;
      if (ov && typeof ov === "object") {
        setOvationMeta(ov);
        if (typeof ov.grid_b64 === "string" && ov.grid_b64.length > 0) {
          const bytes = decodeBase64Bytes(ov.grid_b64);
          if (bytes && bytes.length === 360 * 181) {
            setOvationGrid(bytes);
          }
        }
      }

      if (ommRes && typeof ommRes === "object") {
        const stObjs: OmmObject[] = Array.isArray(ommRes.stations?.objects) ? ommRes.stations.objects : [];
        const acObjs: OmmObject[] = Array.isArray(ommRes.active?.objects) ? ommRes.active.objects : [];
        if (stObjs.length > 0 || acObjs.length > 0) {
          setOmmStations(stObjs);
          setOmmActive(acObjs);
          setOmmSixDigitCount(
            Number(ommRes.stations?.six_digit_norad_count || 0) + Number(ommRes.active?.six_digit_norad_count || 0)
          );
        }
      }
    } catch {
      if (mountedRef.current) {
        setConnectionState(lastGoodSnapshotRef.current ? "STALE" : "OFFLINE");
      }
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    // Initial cached read (instant offline-safe), followed by governed live refresh
    void refreshNow(false).then(() => {
      if (mountedRef.current) void refreshNow(true);
    });

    const pollTimer = window.setInterval(() => {
      void refreshNow(true);
    }, 65_000);

    // Subscribe to :8790 planetary SSE fan-out for live HNC / veto / FocusDirector ticks
    let es: EventSource | null = null;
    try {
      es = new EventSource("/api/planetary/stream");
      es.onmessage = (evt) => {
        if (!mountedRef.current) return;
        try {
          const tick = JSON.parse(evt.data);
          if (tick?.type === "planetary.globe.tick" && tick.hnc_field) {
            setSnapshot((prev) =>
              prev
                ? {
                    ...prev,
                    layer_02_company_recorded: {
                      ...prev.layer_02_company_recorded,
                      hnc_field: tick.hnc_field,
                    },
                    layer_03_authority_required: {
                      ...prev.layer_03_authority_required,
                      conscience_veto: tick.veto_state ?? prev.layer_03_authority_required?.conscience_veto,
                    },
                  }
                : prev
            );
          }
        } catch {
          // drop malformed SSE chunk fail-closed
        }
      };
    } catch {
      // SSE optional; polling still operates
    }

    return () => {
      mountedRef.current = false;
      window.clearInterval(pollTimer);
      es?.close();
    };
  }, [refreshNow]);

  // Read-only public Binance Spot & Kraken Spot v2 WebSockets (orders=0, <=5 client frames/s, 24h rotation)
  useEffect(() => {
    if (!enablePublicCryptoWs) return undefined;
    let binanceWs: WebSocket | null = null;
    let krakenWs: WebSocket | null = null;
    let binanceRotateTimer = 0;
    let lastTickPush = 0;
    let clientFramesWindowStart = performance.now();
    let clientFramesInWindow = 0;

    const sendGovernedFrame = (ws: WebSocket | null, payload: string): boolean => {
      if (!ws || ws.readyState !== WebSocket.OPEN) return false;
      const now = performance.now();
      if (now - clientFramesWindowStart >= 1000) {
        clientFramesWindowStart = now;
        clientFramesInWindow = 0;
      }
      if (clientFramesInWindow >= 4) return false; // strict <= 5 client frames/sec ceiling
      clientFramesInWindow += 1;
      ws.send(payload);
      return true;
    };

    const pushTick = (tick: LiveCryptoTick) => {
      const now = performance.now();
      if (now - lastTickPush < 180) return; // cap React UI updates cleanly (~5.5 Hz max)
      lastTickPush = now;
      if (!mountedRef.current) return;
      setCryptoStatus("LIVE");
      setCryptoTicks((prev) => [tick, ...prev].slice(0, 48));
    };

    const openBinanceStream = () => {
      try {
        binanceWs?.close();
      } catch {
        // ignore
      }
      try {
        // Lowercase symbols mandatory; rotate cleanly every 23.5h prior to Binance's 24h disconnect
        binanceWs = new WebSocket(
          "wss://stream.binance.com:9443/stream?streams=btcusdt@aggTrade/ethusdt@aggTrade/btcusdt@kline_1m"
        );
        binanceWs.onmessage = (evt) => {
          try {
            const msg = JSON.parse(String(evt.data));
            const d = msg?.data;
            if (d?.e === "aggTrade") {
              const price = Number(d.p);
              const qty = Number(d.q);
              if (!Number.isFinite(price) || !Number.isFinite(qty)) return;
              pushTick({
                id: `bn-${d.a}`,
                venue: "binance",
                symbol: String(d.s || "").toLowerCase(),
                side: d.m === true ? "SELL" : "BUY",
                price,
                qty,
                notionalUsd: Math.round(price * qty * 100) / 100,
                observedAt: new Date(Number(d.T || Date.now())).toISOString(),
                orders: 0,
              });
            } else if (d?.e === "kline" && d?.k) {
              // Note: Binance 1d kline boundaries align to UTC+8, while E, t, T are always UTC ms
              const closePrice = Number(d.k.c);
              const openPrice = Number(d.k.o);
              const vol = Number(d.k.v);
              if (Number.isFinite(closePrice) && Number.isFinite(vol) && d.k.x === true) {
                pushTick({
                  id: `bn-k1m-${d.k.t}`,
                  venue: "binance",
                  symbol: String(d.s || "btcusdt").toLowerCase(),
                  side: closePrice >= openPrice ? "BUY" : "SELL",
                  price: closePrice,
                  qty: vol,
                  notionalUsd: Math.round(closePrice * vol * 100) / 100,
                  observedAt: new Date(Number(d.E || d.k.T || Date.now())).toISOString(),
                  orders: 0,
                });
              }
            }
          } catch {
            // ignore
          }
        };
      } catch {
        // Offline-safe
      }
      binanceRotateTimer = window.setTimeout(openBinanceStream, 23.5 * 3600 * 1000);
    };

    openBinanceStream();

    try {
      krakenWs = new WebSocket("wss://ws.kraken.com/v2");
      krakenWs.onopen = () => {
        try {
          sendGovernedFrame(
            krakenWs,
            JSON.stringify({
              method: "subscribe",
              params: { channel: "trade", symbol: ["BTC/USD", "ETH/USD"], snapshot: true },
            })
          );
        } catch {
          // ignore
        }
      };
      krakenWs.onmessage = (evt) => {
        try {
          const msg = JSON.parse(String(evt.data));
          if (msg?.channel === "trade" && Array.isArray(msg.data) && msg.data.length > 0) {
            const row = msg.data[msg.data.length - 1];
            const price = Number(row.price);
            const qty = Number(row.qty);
            if (!Number.isFinite(price) || !Number.isFinite(qty)) return;
            pushTick({
              id: `kr-${row.trade_id}`,
              venue: "kraken",
              symbol: String(row.symbol || "BTC/USD"),
              side: String(row.side || "buy").toUpperCase() === "SELL" ? "SELL" : "BUY",
              price,
              qty,
              notionalUsd: Math.round(price * qty * 100) / 100,
              observedAt: String(row.timestamp || new Date().toISOString()),
              orders: 0,
            });
          }
        } catch {
          // ignore
        }
      };
    } catch {
      // Offline-safe
    }

    return () => {
      window.clearTimeout(binanceRotateTimer);
      try {
        binanceWs?.close();
      } catch {
        // ignore
      }
      try {
        krakenWs?.close();
      } catch {
        // ignore
      }
    };
  }, [enablePublicCryptoWs]);

  return {
    snapshot,
    ovationGrid,
    ovationMeta,
    ommStations,
    ommActive,
    ommSixDigitCount,
    cryptoTicks,
    cryptoStatus,
    connectionState,
    lastFetchedAt,
    refreshNow,
  };
}
