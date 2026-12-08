import crypto from 'node:crypto';
import type {
  FluidBasinId,
  ThermoFluidAssetForecast,
  ThermoFluidBasinState,
  ThermoFluidCrossFlow,
  ThermoFluidHelioBath,
  ThermoFluidLedgerRecord,
  ThermoFluidPerpTelemetry,
  ThermoFluidRegime,
  ThermoFluidSnapshot,
} from './src/types.ts';

interface LiveQuote {
  symbol: string;
  label: string;
  basin: FluidBasinId;
  price: number;
  prevClose: number;
  changePct: number;
  source: string;
  updatedAt: string;
}

interface PendingForecast20s {
  tsSec: number;
  price: number;
  feats: [number, number, number, number];
  m1: [number, number, number];
  m2: [number, number, number];
  m3: [number, number, number];
}

interface AssetAblationState {
  asset: string;
  basin: FluidBasinId;
  wMicro: [number, number, number, number]; // [w_flow, w_synth_pump, w_geo_valve, gamma_solar_temp]
  vMicro: [number, number, number, number];
  wMacro: [number, number, number, number];
  pending20s: PendingForecast20s[];
  outcomes20s: Array<[number, number, number]>;
  brierM1: number[];
  brierM2: number[];
  brierM3: number[];
  lastForecast: ThermoFluidAssetForecast | null;
  lastStepPrice: number;
}

interface KrakenPerpRaw {
  symbol: string;
  spotSymbol: string;
  markPrice: number;
  openInterest: number;
  initialOi: number;
  prevOi: number;
  fundingRateBps: number;
  vol24h: number;
}

const NOAA_KP_URL = 'https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json';
const NOAA_DST_URL = 'https://services.swpc.noaa.gov/products/kyoto-dst.json';
const NOAA_XRAY_URL = 'https://services.swpc.noaa.gov/json/goes/primary/xrays-1-day.json';
const NOAA_RTSW_MAG_URL = 'https://services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json';
const NOAA_RTSW_WIND_URL = 'https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json';
const NOAA_ALERTS_URL = 'https://services.swpc.noaa.gov/products/alerts.json';
const KRAKEN_FUTURES_URL = 'https://futures.kraken.com/derivatives/api/v3/tickers';

const YAHOO_BASKET: Array<{ symbol: string; label: string; basin: FluidBasinId }> = [
  { symbol: 'SPY', label: 'S&P 500 ETF', basin: 'Equities' },
  { symbol: 'QQQ', label: 'Nasdaq 100 ETF', basin: 'Equities' },
  { symbol: 'XLK', label: 'Tech / AI Sector', basin: 'Equities' },
  { symbol: 'NVDA', label: 'NVIDIA Corp', basin: 'Equities' },
  { symbol: '^VIX', label: 'Cboe VIX Spot', basin: 'Volatility' },
  { symbol: '^VIX3M', label: 'Cboe VIX 3M', basin: 'Volatility' },
  { symbol: '^TNX', label: 'US 10Y Yield', basin: 'RatesUSD' },
  { symbol: 'DX-Y.NYB', label: 'US Dollar DXY', basin: 'RatesUSD' },
  { symbol: 'GC=F', label: 'COMEX Gold', basin: 'Commodities' },
  { symbol: 'BZ=F', label: 'ICE Brent Crude', basin: 'Commodities' },
  { symbol: 'CL=F', label: 'NYMEX WTI Crude', basin: 'Commodities' },
];

const WATCHED_FORECAST_ASSETS: Array<{ asset: string; basin: FluidBasinId }> = [
  { asset: 'BTC/USD', basin: 'Crypto' },
  { asset: 'ETH/USD', basin: 'Crypto' },
  { asset: 'SOL/USD', basin: 'Crypto' },
  { asset: 'SPY', basin: 'Equities' },
  { asset: 'QQQ', basin: 'Equities' },
  { asset: 'NVDA', basin: 'Equities' },
];

const MU = 0.82;
const LR = 0.06;
const L1_SHRINK = 0.002;
const WARMUP_TARGET = 25;
const MAX_OUTCOME_WINDOW = 300;
const FLAT_BPS = 1.5;

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function round4(v: number): number {
  return Number(v.toFixed(4));
}

function classifyXray(flux: number): string {
  if (flux >= 1e-4) return `X${(flux / 1e-4).toFixed(1)}`;
  if (flux >= 1e-5) return `M${(flux / 1e-5).toFixed(1)}`;
  if (flux >= 1e-6) return `C${(flux / 1e-6).toFixed(1)}`;
  if (flux >= 1e-7) return `B${(flux / 1e-7).toFixed(1)}`;
  return `A${Math.max(1, flux / 1e-8).toFixed(1)}`;
}

function classifyKpScale(kp: number): string {
  if (kp >= 9) return 'Extreme Storm (G5)';
  if (kp >= 8) return 'Severe Storm (G4)';
  if (kp >= 7) return 'Strong Storm (G3)';
  if (kp >= 6) return 'Moderate Storm (G2)';
  if (kp >= 5) return 'Minor Storm (G1)';
  if (kp >= 4) return 'Active (G0+)';
  return 'Quiet (G0)';
}

function detectUsEquitySession(nowDate = new Date()): 'OPEN_REGULAR' | 'EXTENDED_HOURS' | 'CLOSED_VALVE_ACCUMULATING' {
  try {
    const parts = new Intl.DateTimeFormat('en-US', {
      timeZone: 'America/New_York',
      weekday: 'short',
      hour: '2-digit',
      minute: '2-digit',
      hour12: false,
    }).formatToParts(nowDate);
    const weekday = parts.find((p) => p.type === 'weekday')?.value ?? 'Mon';
    const hour = Number(parts.find((p) => p.type === 'hour')?.value ?? '12');
    const minute = Number(parts.find((p) => p.type === 'minute')?.value ?? '0');
    if (weekday === 'Sat' || weekday === 'Sun') return 'CLOSED_VALVE_ACCUMULATING';
    const mins = hour * 60 + minute;
    if (mins >= 9 * 60 + 30 && mins < 16 * 60) return 'OPEN_REGULAR';
    if ((mins >= 4 * 60 && mins < 9 * 60 + 30) || (mins >= 16 * 60 && mins < 20 * 60)) {
      return 'EXTENDED_HOURS';
    }
    return 'CLOSED_VALVE_ACCUMULATING';
  } catch {
    return 'CLOSED_VALVE_ACCUMULATING';
  }
}

async function fetchJsonSafe<T>(url: string, timeoutMs = 6500): Promise<T | null> {
  try {
    const res = await fetch(url, {
      headers: { 'User-Agent': 'Aureon-OS-ThermoFluid/1.0' },
      signal: AbortSignal.timeout(timeoutMs),
    });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

export interface LiveCryptoContext {
  prices: Record<string, { price: number; change24hPct: number; updatedAt: string }>;
  btcTakerFlow5s: number;
  btcOrderbookImbalance: number;
  wsBookUpdates: number;
  wsTradesIngested: number;
  geopoliticalShockZ: number;
}

export class ThermoFluidNexusEngine {
  private tickCount = 0;
  private organRunning = true;
  private prevHash = 'GENESIS';
  private chainLength = 0;
  private ledger: ThermoFluidLedgerRecord[] = [];
  private quotes = new Map<string, LiveQuote>();
  private perps = new Map<string, KrakenPerpRaw>();
  private assetStates = new Map<string, AssetAblationState>();

  private lastHelioFetchMs = 0;
  private lastYahooFetchMs = 0;
  private lastPerpFetchMs = 0;
  private helioFetchInFlight = false;
  private yahooFetchInFlight = false;
  private perpFetchInFlight = false;

  private helioBath: ThermoFluidHelioBath = {
    kp: 0,
    kpScale: 'Syncing...',
    dstNt: 0,
    xrayWm2: 1e-7,
    xrayClass: 'B1.0',
    solarWindSpeedKms: null,
    protonDensityPcm3: null,
    imfBzNt: null,
    southwardBzNt: 0,
    cmeCount7d: 0,
    earthDirectedCmes: 0,
    latestAlertCode: null,
    tSolar: 0,
    diffusivityMult: 1,
    bathDiagnosis: 'COLD_QUIET',
    sources: [],
    updatedAt: new Date().toISOString(),
  };

  private onThoughtEvent?: (record: ThermoFluidLedgerRecord) => void;

  constructor(onThoughtEvent?: (record: ThermoFluidLedgerRecord) => void) {
    this.onThoughtEvent = onThoughtEvent;

    for (const item of YAHOO_BASKET) {
      this.quotes.set(item.symbol, {
        symbol: item.symbol,
        label: item.label,
        basin: item.basin,
        price: 0,
        prevClose: 0,
        changePct: 0,
        source: 'Yahoo Finance',
        updatedAt: new Date().toISOString(),
      });
    }

    for (const sym of ['BTC/USD', 'ETH/USD', 'SOL/USD']) {
      this.quotes.set(sym, {
        symbol: sym,
        label: sym === 'BTC/USD' ? 'Bitcoin Spot' : sym === 'ETH/USD' ? 'Ethereum Spot' : 'Solana Spot',
        basin: 'Crypto',
        price: 0,
        prevClose: 0,
        changePct: 0,
        source: 'Kraken/Coinbase WS',
        updatedAt: new Date().toISOString(),
      });
    }

    for (const entry of WATCHED_FORECAST_ASSETS) {
      this.assetStates.set(entry.asset, {
        asset: entry.asset,
        basin: entry.basin,
        wMicro: [0.75, -0.45, -0.3, 0.05],
        vMicro: [0, 0, 0, 0],
        wMacro: [0.65, -0.55, -0.45, 0.05],
        pending20s: [],
        outcomes20s: [],
        brierM1: [],
        brierM2: [],
        brierM3: [],
        lastForecast: null,
        lastStepPrice: 0,
      });
    }

    // Boot live public feeds immediately
    void this.refreshAllLiveFeeds(true);
  }

  public setOrganRunning(running: boolean) {
    this.organRunning = running;
  }

  public async refreshAllLiveFeeds(force = false): Promise<void> {
    await Promise.all([
      this.refreshHelioBath(force),
      this.refreshYahooCrossAssets(force),
      this.refreshKrakenPerpetuals(force),
    ]);
  }

  public getFreshnessDiagnostics(): {
    lastHelioFetchMs: number;
    helioUpdatedAt: string;
    helioSourcesCount: number;
    lastYahooFetchMs: number;
    yahooLiveQuotesCount: number;
    yahooTotalSymbols: number;
    lastPerpFetchMs: number;
    perpLiveCount: number;
  } {
    let yahooLive = 0;
    for (const item of YAHOO_BASKET) {
      const q = this.quotes.get(item.symbol);
      if (q && q.price > 0) yahooLive += 1;
    }
    return {
      lastHelioFetchMs: this.lastHelioFetchMs,
      helioUpdatedAt: this.helioBath.updatedAt,
      helioSourcesCount: this.helioBath.sources.length,
      lastYahooFetchMs: this.lastYahooFetchMs,
      yahooLiveQuotesCount: yahooLive,
      yahooTotalSymbols: YAHOO_BASKET.length,
      lastPerpFetchMs: this.lastPerpFetchMs,
      perpLiveCount: this.perps.size,
    };
  }

  private async refreshHelioBath(force = false): Promise<void> {
    const now = Date.now();
    if (this.helioFetchInFlight || (!force && now - this.lastHelioFetchMs < 60_000)) return;
    this.helioFetchInFlight = true;
    this.lastHelioFetchMs = now;

    try {
      const startDate = new Date(now - 7 * 86_400_000).toISOString().slice(0, 10);
      const nasaKey = process.env.NASA_API_KEY?.trim() || 'DEMO_KEY';
      const donkiUrl = `https://api.nasa.gov/DONKI/CME?startDate=${startDate}&api_key=${encodeURIComponent(nasaKey)}`;

      const [kpData, dstData, xrayData, magData, windData, alertsData, donkiData] = await Promise.all([
        fetchJsonSafe<unknown[]>(NOAA_KP_URL),
        fetchJsonSafe<unknown[]>(NOAA_DST_URL),
        fetchJsonSafe<Array<{ energy?: string; flux?: number }>>(NOAA_XRAY_URL, 8000),
        fetchJsonSafe<Array<{ bz_gsm?: number | null; active?: boolean }>>(NOAA_RTSW_MAG_URL, 8000),
        fetchJsonSafe<Array<{ proton_speed?: number | null; proton_density?: number | null; active?: boolean }>>(NOAA_RTSW_WIND_URL, 8000),
        fetchJsonSafe<Array<{ product_id?: string; message?: string }>>(NOAA_ALERTS_URL),
        fetchJsonSafe<Array<{ cmeAnalyses?: Array<{ isMostAccurate?: boolean; enlilList?: Array<{ isEarthGB?: boolean; impactList?: unknown[] }> }> }>>(donkiUrl, 7000),
      ]);

      const sources: string[] = [];

      let latestKp = this.helioBath.kp;
      if (Array.isArray(kpData) && kpData.length > 0) {
        const last = kpData[kpData.length - 1] as Record<string, unknown> | unknown[];
        const parsed = Array.isArray(last)
          ? Number(last[1])
          : Number((last as Record<string, unknown>).Kp ?? (last as Record<string, unknown>).kp_index);
        if (Number.isFinite(parsed)) {
          latestKp = parsed;
          sources.push('NOAA SWPC Kp');
        }
      }

      let latestDst = this.helioBath.dstNt;
      if (Array.isArray(dstData) && dstData.length > 0) {
        const last = dstData[dstData.length - 1] as Record<string, unknown> | unknown[];
        const parsed = Array.isArray(last) ? Number(last[1]) : Number((last as Record<string, unknown>).dst);
        if (Number.isFinite(parsed)) {
          latestDst = parsed;
          sources.push('Kyoto Dst');
        }
      }

      let xrayFlux = this.helioBath.xrayWm2;
      if (Array.isArray(xrayData) && xrayData.length > 0) {
        for (let i = xrayData.length - 1; i >= 0; i -= 1) {
          const row = xrayData[i];
          if (row && row.energy === '0.1-0.8nm' && typeof row.flux === 'number' && row.flux > 0) {
            xrayFlux = row.flux;
            sources.push('GOES 1-8Å X-ray');
            break;
          }
        }
      }

      let imfBzNt = this.helioBath.imfBzNt;
      if (Array.isArray(magData) && magData.length > 0) {
        for (let i = magData.length - 1; i >= 0; i -= 1) {
          const bz = magData[i]?.bz_gsm;
          if (typeof bz === 'number' && Number.isFinite(bz)) {
            imfBzNt = Number(bz.toFixed(2));
            sources.push('RTSW L1 Mag Bz');
            break;
          }
        }
      }

      let solarWindSpeedKms = this.helioBath.solarWindSpeedKms;
      let protonDensityPcm3 = this.helioBath.protonDensityPcm3;
      if (Array.isArray(windData) && windData.length > 0) {
        for (let i = windData.length - 1; i >= 0; i -= 1) {
          const spd = windData[i]?.proton_speed;
          const den = windData[i]?.proton_density;
          if (typeof spd === 'number' && Number.isFinite(spd) && spd > 0) {
            solarWindSpeedKms = Number(spd.toFixed(1));
            if (typeof den === 'number' && Number.isFinite(den) && den >= 0) {
              protonDensityPcm3 = Number(den.toFixed(2));
            }
            sources.push('RTSW L1 Solar Wind');
            break;
          }
        }
      }

      let latestAlertCode = this.helioBath.latestAlertCode;
      if (Array.isArray(alertsData) && alertsData.length > 0) {
        latestAlertCode = alertsData[0]?.product_id ?? null;
        sources.push('SWPC Alerts');
      }

      let cmeCount7d = this.helioBath.cmeCount7d;
      let earthDirectedCmes = this.helioBath.earthDirectedCmes;
      if (Array.isArray(donkiData)) {
        cmeCount7d = donkiData.length;
        earthDirectedCmes = donkiData.filter((cme) =>
          (cme.cmeAnalyses ?? []).some((a) =>
            (a.enlilList ?? []).some((e) => e.isEarthGB === true || (Array.isArray(e.impactList) && e.impactList.length > 0))
          )
        ).length;
        sources.push('NASA DONKI CME');
      }

      const xrayNorm = Math.max(0, (Math.log10(Math.max(xrayFlux, 1e-9)) + 7.0) / 2.0);
      const kpNorm = Math.max(0, (latestKp - 2.5) / 3.0);
      const dstNorm = Math.max(0, -latestDst / 50.0);
      const tSolar = round4(0.4 * kpNorm + 0.35 * dstNorm + 0.25 * xrayNorm);
      const southwardBzNt = imfBzNt !== null ? Number(Math.max(0, -imfBzNt).toFixed(2)) : 0;

      const bathDiagnosis: ThermoFluidHelioBath['bathDiagnosis'] =
        tSolar >= 0.75 || latestKp >= 5
          ? 'ACTIVE_STORM_THERMAL'
          : tSolar >= 0.25 || latestKp >= 4
            ? 'MODERATE_AGITATION'
            : 'COLD_QUIET';

      this.helioBath = {
        kp: Number(latestKp.toFixed(2)),
        kpScale: classifyKpScale(latestKp),
        dstNt: Math.round(latestDst),
        xrayWm2: xrayFlux,
        xrayClass: classifyXray(xrayFlux),
        solarWindSpeedKms,
        protonDensityPcm3,
        imfBzNt,
        southwardBzNt,
        cmeCount7d,
        earthDirectedCmes,
        latestAlertCode,
        tSolar,
        diffusivityMult: this.helioBath.diffusivityMult,
        bathDiagnosis,
        sources,
        updatedAt: new Date().toISOString(),
      };
    } finally {
      this.helioFetchInFlight = false;
    }
  }

  private async refreshYahooCrossAssets(force = false): Promise<void> {
    const now = Date.now();
    if (this.yahooFetchInFlight || (!force && now - this.lastYahooFetchMs < 25_000)) return;
    this.yahooFetchInFlight = true;
    this.lastYahooFetchMs = now;

    try {
      await Promise.all(
        YAHOO_BASKET.map(async (item) => {
          const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(item.symbol)}?interval=5m&range=1d`;
          const data = await fetchJsonSafe<{
            chart?: {
              result?: Array<{
                meta?: {
                  regularMarketPrice?: number;
                  chartPreviousClose?: number;
                  previousClose?: number;
                };
              }>;
            };
          }>(url, 6000);
          const meta = data?.chart?.result?.[0]?.meta;
          if (meta && typeof meta.regularMarketPrice === 'number' && meta.regularMarketPrice > 0) {
            const price = Number(meta.regularMarketPrice.toFixed(2));
            const prevClose = Number((meta.chartPreviousClose ?? meta.previousClose ?? price).toFixed(2));
            const changePct = prevClose > 0 ? Number((((price - prevClose) / prevClose) * 100).toFixed(2)) : 0;
            this.quotes.set(item.symbol, {
              symbol: item.symbol,
              label: item.label,
              basin: item.basin,
              price,
              prevClose,
              changePct,
              source: 'Yahoo Finance Live',
              updatedAt: new Date().toISOString(),
            });
          }
        })
      );
    } finally {
      this.yahooFetchInFlight = false;
    }
  }

  private async refreshKrakenPerpetuals(force = false): Promise<void> {
    const now = Date.now();
    if (this.perpFetchInFlight || (!force && now - this.lastPerpFetchMs < 15_000)) return;
    this.perpFetchInFlight = true;
    this.lastPerpFetchMs = now;

    try {
      const data = await fetchJsonSafe<{
        tickers?: Array<{
          symbol?: string;
          markPrice?: number;
          last?: number;
          openInterest?: number;
          fundingRate?: number;
          vol24h?: number;
        }>;
      }>(KRAKEN_FUTURES_URL, 6000);
      if (!data?.tickers) return;

      const mapPairs: Array<[string, string]> = [
        ['PF_XBTUSD', 'BTC/USD'],
        ['PF_ETHUSD', 'ETH/USD'],
        ['PF_SOLUSD', 'SOL/USD'],
      ];

      for (const [perpSym, spotSym] of mapPairs) {
        const row = data.tickers.find((t) => t.symbol === perpSym);
        if (!row || typeof row.openInterest !== 'number') continue;
        const existing = this.perps.get(perpSym);
        const oi = Number(row.openInterest);
        const markPrice = Number(row.markPrice ?? row.last ?? 0);
        // Kraken Futures fundingRate is an absolute rate per 1h/4h relative to price or fractional rate depending on contract;
        // normalize safely to basis points per 8h window bounded to [-100, +100] bps.
        const rawFunding = typeof row.fundingRate === 'number' ? row.fundingRate : 0;
        const fundingBps = markPrice > 0 && Math.abs(rawFunding) > 0.005
          ? clamp((rawFunding / markPrice) * 10_000 * 8, -100, 100)
          : clamp(rawFunding * 10_000 * 8, -100, 100);

        this.perps.set(perpSym, {
          symbol: perpSym,
          spotSymbol: spotSym,
          markPrice: Number(markPrice.toFixed(2)),
          openInterest: Number(oi.toFixed(2)),
          initialOi: existing ? existing.initialOi : oi,
          prevOi: existing ? existing.openInterest : oi,
          fundingRateBps: Number(fundingBps.toFixed(3)),
          vol24h: Number((row.vol24h ?? 0).toFixed(2)),
        });
      }
    } finally {
      this.perpFetchInFlight = false;
    }
  }

  private static softmax3Way(score: number, diffusivity: number): [number, number, number] {
    const clipped = clamp(score, -8.0, 8.0);
    const eUp = Math.exp(clipped);
    const eDn = Math.exp(-clipped);
    const eFl = Math.max(0.2, 0.85 / Math.max(diffusivity, 0.5));
    const z = eUp + eFl + eDn;
    return [round4(eUp / z), round4(eFl / z), round4(eDn / z)];
  }

  private static computeSyntheticPressure(
    oiDeltaPct: number,
    fundingBps: number,
    spotCvdNorm: number,
    cancelToFillRatio: number,
    vixTermRatio: number,
    geopoliticalShockZ: number
  ): { pumpPressure: number; geoValve: number; hollowLeverage: number; spoofTorque: number } {
    const hollowLeverage = Math.tanh((oiDeltaPct * (fundingBps / 5.0)) / (Math.abs(spotCvdNorm) + 0.15));
    const spoofTorque = Math.tanh(Math.max(0, cancelToFillRatio - 3.0) / 5.0);
    const pumpPressure = 0.65 * hollowLeverage + 0.35 * spoofTorque;
    const geoValve = Math.tanh((vixTermRatio - 1.0) * 4.0 + 0.35 * geopoliticalShockZ);
    return {
      pumpPressure: round4(pumpPressure),
      geoValve: round4(geoValve),
      hollowLeverage: round4(hollowLeverage),
      spoofTorque: round4(spoofTorque),
    };
  }

  public static climatologicalBss(
    outcomes: Array<[number, number, number]>,
    modelBriers: number[]
  ): number {
    if (outcomes.length < WARMUP_TARGET || modelBriers.length === 0) return 0;
    const n = outcomes.length;
    let y0 = 0;
    let y1 = 0;
    let y2 = 0;
    for (const row of outcomes) {
      y0 += row[0];
      y1 += row[1];
      y2 += row[2];
    }
    // Dirichlet(alpha=1.5) prior prevents zero-entropy singularity during flat/closed-valve intervals
    const alpha = 1.5;
    const denom = n + 3 * alpha;
    const p0 = (y0 + alpha) / denom;
    const p1 = (y1 + alpha) / denom;
    const p2 = (y2 + alpha) / denom;
    const bRef = Math.max(0.12, 1.0 - (p0 * p0 + p1 * p1 + p2 * p2));
    const bMod = modelBriers.reduce((acc, v) => acc + v, 0) / modelBriers.length;
    // Exact standard BSS when bMod <= bRef, symmetrically bounded in [-1, 1] when bMod > bRef
    const rawSkill = (bRef - bMod) / Math.max(bRef, bMod, 0.12);
    return round4(clamp(rawSkill, -1.0, 1.0));
  }

  private gradeMatured20s(state: AssetAblationState, nowSec: number, currentPrice: number): void {
    while (state.pending20s.length > 0 && nowSec - state.pending20s[0].tsSec >= 20.0) {
      const fc = state.pending20s.shift()!;
      const retBps = ((currentPrice - fc.price) / Math.max(fc.price, 1e-9)) * 10_000.0;
      const y: [number, number, number] =
        retBps > FLAT_BPS ? [1, 0, 0] : retBps < -FLAT_BPS ? [0, 0, 1] : [0, 1, 0];

      state.outcomes20s.push(y);
      if (state.outcomes20s.length > MAX_OUTCOME_WINDOW) state.outcomes20s.shift();

      const calcBrier = (p: [number, number, number]) =>
        (p[0] - y[0]) ** 2 + (p[1] - y[1]) ** 2 + (p[2] - y[2]) ** 2;

      state.brierM1.push(calcBrier(fc.m1));
      state.brierM2.push(calcBrier(fc.m2));
      state.brierM3.push(calcBrier(fc.m3));
      if (state.brierM1.length > MAX_OUTCOME_WINDOW) state.brierM1.shift();
      if (state.brierM2.length > MAX_OUTCOME_WINDOW) state.brierM2.shift();
      if (state.brierM3.length > MAX_OUTCOME_WINDOW) state.brierM3.shift();

      // HNC SPGD online momentum update + L1 soft-threshold shrinkage on unproven channels
      const err = y[0] - y[2] - (fc.m3[0] - fc.m3[2]);
      for (let i = 0; i < 4; i += 1) {
        state.vMicro[i] = MU * state.vMicro[i] + LR * err * fc.feats[i];
        let updated = state.wMicro[i] + state.vMicro[i];
        if (Math.abs(updated) <= L1_SHRINK) {
          updated = 0;
        } else {
          updated -= Math.sign(updated) * L1_SHRINK;
        }
        state.wMicro[i] = clamp(updated, -3.0, 3.0);
      }
    }
  }

  public tick(ctx: LiveCryptoContext): ThermoFluidSnapshot {
    // Opportunistic async background refresh of live public feeds
    void this.refreshAllLiveFeeds(false);

    // Sync live crypto WS prices
    for (const sym of ['BTC/USD', 'ETH/USD', 'SOL/USD']) {
      const incoming = ctx.prices[sym];
      if (incoming && incoming.price > 0) {
        const existing = this.quotes.get(sym);
        this.quotes.set(sym, {
          symbol: sym,
          label: existing?.label ?? sym,
          basin: 'Crypto',
          price: incoming.price,
          prevClose: existing?.prevClose || incoming.price,
          changePct: Number(incoming.change24hPct.toFixed(2)),
          source: 'Kraken/Coinbase WS',
          updatedAt: incoming.updatedAt,
        });
      }
    }

    const nowSec = Date.now() / 1000;
    const nowIso = new Date().toISOString();
    const usEquitySession = detectUsEquitySession();

    const vixSpot = this.quotes.get('^VIX')?.price ?? 0;
    const vix3m = this.quotes.get('^VIX3M')?.price ?? 0;
    const vixTermRatio = vixSpot > 0 && vix3m > 0 ? round4(vixSpot / vix3m) : 1.0;
    const us10yYieldPct = this.quotes.get('^TNX')?.price ?? 0;
    const dxyIndex = this.quotes.get('DX-Y.NYB')?.price ?? 0;
    const goldUsd = this.quotes.get('GC=F')?.price ?? 0;

    // Build 5 fluid basins from real live quotes
    const basinMeta: Array<{ basin: FluidBasinId; label: string }> = [
      { basin: 'Equities', label: 'US Equities & AI Tech' },
      { basin: 'Crypto', label: '24/7 Crypto Spot' },
      { basin: 'RatesUSD', label: 'Rates & USD Sink' },
      { basin: 'Commodities', label: 'Safe-Haven Commodities' },
      { basin: 'Volatility', label: 'Cboe Volatility Surface' },
    ];

    const basins: ThermoFluidBasinState[] = basinMeta.map(({ basin, label }) => {
      const items = [...this.quotes.values()].filter((q) => q.basin === basin);
      const valid = items.filter((q) => q.price > 0);
      const avgChangePct =
        valid.length > 0
          ? Number((valid.reduce((acc, q) => acc + q.changePct, 0) / valid.length).toFixed(2))
          : 0;
      const netFluxDiv = round4(Math.tanh(avgChangePct / 2.5));
      const energyDensityRho = round4(clamp(0.5 + netFluxDiv * 0.45, 0.05, 0.99));
      return {
        basin,
        label,
        energyDensityRho,
        netFluxDiv,
        avgChangePct,
        instruments: items.map((q) => ({
          symbol: q.symbol,
          label: q.label,
          price: q.price,
          changePct: q.changePct,
          source: q.source,
        })),
      };
    });

    const getBasinFlux = (id: FluidBasinId) => basins.find((b) => b.basin === id)?.netFluxDiv ?? 0;
    const eqFlux = getBasinFlux('Equities');
    const crFlux = getBasinFlux('Crypto');
    const ratesFlux = getBasinFlux('RatesUSD');
    const goldFlux = getBasinFlux('Commodities');
    const volFlux = getBasinFlux('Volatility');

    // Closed-market valve buildup: when NYSE is closed, 24/7 crypto absorbs macro pressure
    const closedValvePressure =
      usEquitySession === 'OPEN_REGULAR'
        ? 0
        : round4(Math.tanh((crFlux - eqFlux) * 1.15 + (vixTermRatio - 1.0) * 1.8));

    const crossFlows: ThermoFluidCrossFlow[] = [
      {
        from: 'Equities',
        to: 'Crypto',
        flowRateJ: round4(Math.tanh((crFlux - eqFlux) * 1.1)),
        label: 'Risk-On Equity ↔ 24/7 Crypto Rotation',
      },
      {
        from: 'Equities',
        to: 'RatesUSD',
        flowRateJ: round4(Math.tanh((ratesFlux - eqFlux) * 1.1)),
        label: 'Equity Outflow → Front-End Yield / USD Sink',
      },
      {
        from: 'Crypto',
        to: 'Commodities',
        flowRateJ: round4(Math.tanh((goldFlux - crFlux) * 1.0)),
        label: 'Digital Risk ↔ Gold Safe-Haven Transfer',
      },
      {
        from: 'Equities',
        to: 'Volatility',
        flowRateJ: round4(Math.tanh((volFlux - eqFlux) * 1.0)),
        label: 'Equity Stress → Cboe VIX Convexity Bid',
      },
    ];

    const cancelToFillRatio = Number(
      clamp(ctx.wsBookUpdates / Math.max(1, ctx.wsTradesIngested), 0.5, 20.0).toFixed(2)
    );

    const perpTelemetry: ThermoFluidPerpTelemetry[] = [];
    const perpBySpot = new Map<string, ThermoFluidPerpTelemetry>();

    for (const raw of this.perps.values()) {
      const oiDeltaPct =
        raw.initialOi > 0 ? Number((((raw.openInterest - raw.initialOi) / raw.initialOi) * 100).toFixed(3)) : 0;
      const spotCvdNorm =
        raw.spotSymbol === 'BTC/USD'
          ? round4(ctx.btcTakerFlow5s)
          : round4(Math.tanh((this.quotes.get(raw.spotSymbol)?.changePct ?? 0) / 3.0));
      const { hollowLeverage, spoofTorque } = ThermoFluidNexusEngine.computeSyntheticPressure(
        oiDeltaPct,
        raw.fundingRateBps,
        spotCvdNorm,
        cancelToFillRatio,
        vixTermRatio,
        ctx.geopoliticalShockZ
      );
      const item: ThermoFluidPerpTelemetry = {
        symbol: raw.symbol,
        spotSymbol: raw.spotSymbol,
        markPrice: raw.markPrice,
        openInterest: raw.openInterest,
        oiDeltaPct,
        fundingRateBps: raw.fundingRateBps,
        vol24h: raw.vol24h,
        spotCvdNorm,
        cancelToFillRatio,
        hollowLeverageScore: hollowLeverage,
        spoofTorque,
      };
      perpTelemetry.push(item);
      perpBySpot.set(raw.spotSymbol, item);
    }

    if (this.organRunning) {
      this.tickCount += 1;
    }

    const assetForecasts: ThermoFluidAssetForecast[] = [];
    let latestDiffusivity = 1.0;

    for (const { asset, basin } of WATCHED_FORECAST_ASSETS) {
      const q = this.quotes.get(asset);
      const state = this.assetStates.get(asset)!;
      const priceNow = q?.price ?? 0;

      // Skip stepping until a real live non-zero quote arrives
      if (priceNow <= 0) {
        if (state.lastForecast) assetForecasts.push(state.lastForecast);
        continue;
      }

      const isMicroMarketOpen =
        basin === 'Crypto' || usEquitySession !== 'CLOSED_VALVE_ACCUMULATING';

      if (this.organRunning && isMicroMarketOpen) {
        this.gradeMatured20s(state, nowSec, priceNow);
      }

      // Compute asset-specific Energy Flux Divergence
      const liveMicroMove =
        state.lastStepPrice > 0 ? ((priceNow - state.lastStepPrice) / state.lastStepPrice) * 10_000 : 0;
      state.lastStepPrice = priceNow;

      const assetChangeTerm = Math.tanh((q?.changePct ?? 0) / 3.0);
      const microTerm =
        asset === 'BTC/USD'
          ? 0.55 * ctx.btcTakerFlow5s + 0.45 * ctx.btcOrderbookImbalance
          : Math.tanh(liveMicroMove / 4.0);
      const basinCarry = basin === 'Crypto' ? crFlux - 0.25 * ratesFlux : eqFlux - 0.35 * ratesFlux + 0.2 * closedValvePressure;
      const energyFluxDiv = round4(clamp(0.45 * microTerm + 0.35 * assetChangeTerm + 0.2 * basinCarry, -1, 1));

      // Synthetic & geopolitical pressure
      const perp = perpBySpot.get(asset);
      const { pumpPressure, geoValve } = ThermoFluidNexusEngine.computeSyntheticPressure(
        perp?.oiDeltaPct ?? 0,
        perp?.fundingRateBps ?? 0,
        perp?.spotCvdNorm ?? assetChangeTerm,
        perp ? perp.cancelToFillRatio : 1.0,
        vixTermRatio,
        ctx.geopoliticalShockZ
      );

      const tSolar = this.helioBath.tSolar;
      const gammaSolar = state.wMicro[3];
      const cmeReconnection = Math.max(0, this.helioBath.southwardBzNt) / 10.0;
      const diffusivity = round4(Math.exp(clamp(Math.abs(gammaSolar) * (tSolar + cmeReconnection), -0.5, 1.2)));
      if (asset === 'BTC/USD') latestDiffusivity = diffusivity;

      const feats: [number, number, number, number] = [energyFluxDiv, pumpPressure, geoValve, tSolar];
      const sM1 = state.wMicro[0] * feats[0];
      const sM2 = sM1 + state.wMicro[1] * feats[1] + state.wMicro[2] * feats[2];
      const sM3 = sM2 + state.wMicro[3] * feats[3];

      const pM1 = ThermoFluidNexusEngine.softmax3Way(sM1, 1.0);
      const pM2 = ThermoFluidNexusEngine.softmax3Way(sM2, 1.0);
      const pM3 = ThermoFluidNexusEngine.softmax3Way(sM3, diffusivity);

      if (this.organRunning && isMicroMarketOpen) {
        state.pending20s.push({
          tsSec: nowSec,
          price: priceNow,
          feats,
          m1: pM1,
          m2: pM2,
          m3: pM3,
        });
      }

      const sMacro =
        state.wMacro[0] * feats[0] +
        state.wMacro[1] * feats[1] +
        state.wMacro[2] * feats[2] +
        state.wMacro[3] * feats[3];
      const pMacro4h = ThermoFluidNexusEngine.softmax3Way(sMacro, diffusivity);

      const bss1 = ThermoFluidNexusEngine.climatologicalBss(state.outcomes20s, state.brierM1);
      const bss2 = ThermoFluidNexusEngine.climatologicalBss(state.outcomes20s, state.brierM2);
      const bss3 = ThermoFluidNexusEngine.climatologicalBss(state.outcomes20s, state.brierM3);

      const meanOrNull = (arr: number[]) =>
        arr.length > 0 ? round4(arr.reduce((a, b) => a + b, 0) / arr.length) : 0.6667;

      const synthTotal = round4(0.6 * pumpPressure + 0.4 * geoValve);
      let regime: ThermoFluidRegime = 'ORGANIC_CROSS_ASSET_ENERGY_FLOW';
      if (Math.abs(pumpPressure) >= 0.45 && energyFluxDiv * pumpPressure <= 0) {
        regime = 'SYNTHETIC_HOLLOW_PUMP_SQUEEZE_RISK';
      } else if (geoValve >= 0.4) {
        regime = 'GEOPOLITICAL_MACRO_VALVE_COMPRESSION';
      } else if (diffusivity >= 1.25 && bss3 > bss2) {
        regime = 'SOLAR_CME_HIGH_DIFFUSIVITY_EXPANSION';
      }

      // Hash-chain every tick for BTC/USD and every 5th tick for secondary assets to keep chain lean and verifiable
      let prevRecordSha256 = state.lastForecast?.prevRecordSha256 ?? this.prevHash;
      let recordSha256 = state.lastForecast?.recordSha256 ?? this.prevHash;

      if (this.organRunning && (asset === 'BTC/USD' || this.tickCount % 5 === 0)) {
        const tsUtc = Math.floor(nowSec);
        const body = {
          active_solar_coupling_gamma: round4(gammaSolar),
          asset,
          bss_m1_flow_only: bss1,
          bss_m2_flow_plus_synth: bss2,
          bss_m3_full_thermo_solar: bss3,
          diffusivity_mult: diffusivity,
          energy_flux_div: energyFluxDiv,
          macro_4h_probs: pMacro4h,
          micro_20s_probs: pM3,
          prev_record_sha256: this.prevHash,
          regime_diagnosis: regime,
          solar_temp_t: tSolar,
          synthetic_pressure_pi: synthTotal,
          timestamp_utc: tsUtc,
        };
        const canonical = JSON.stringify(body);
        const recHash = crypto.createHash('sha256').update(canonical).digest('hex');
        prevRecordSha256 = this.prevHash;
        recordSha256 = recHash;
        this.prevHash = recHash;
        this.chainLength += 1;

        const ledgerRec: ThermoFluidLedgerRecord = {
          timestampUtc: tsUtc,
          asset,
          price: priceNow,
          energyFluxDiv,
          syntheticPressurePi: synthTotal,
          solarTempT: tSolar,
          diffusivityMult: diffusivity,
          micro20sProbs: pM3,
          macro4hProbs: pMacro4h,
          bssM1FlowOnly: bss1,
          bssM2FlowPlusSynth: bss2,
          bssM3FullThermoSolar: bss3,
          activeSolarCouplingGamma: round4(gammaSolar),
          regimeDiagnosis: regime,
          prevRecordSha256,
          recordSha256,
        };
        this.ledger.unshift(ledgerRec);
        if (this.ledger.length > 40) this.ledger.pop();

        if (asset === 'BTC/USD' && this.tickCount % 6 === 0 && this.onThoughtEvent) {
          this.onThoughtEvent(ledgerRec);
        }
      }

      const fc: ThermoFluidAssetForecast = {
        asset,
        basin,
        price: priceNow,
        changePct: q?.changePct ?? 0,
        energyFluxDiv,
        pumpPressure,
        geoValve,
        syntheticPressurePi: synthTotal,
        solarTempT: tSolar,
        diffusivityMult: diffusivity,
        micro20sProbs: pM3,
        macro4hProbs: pMacro4h,
        bssM1FlowOnly: bss1,
        bssM2FlowPlusSynth: bss2,
        bssM3FullThermoSolar: bss3,
        brierM1: meanOrNull(state.brierM1),
        brierM2: meanOrNull(state.brierM2),
        brierM3: meanOrNull(state.brierM3),
        maturedCount: state.outcomes20s.length,
        pendingCount: state.pending20s.length,
        activeSolarCouplingGamma: round4(gammaSolar),
        weightsMicro: [
          round4(state.wMicro[0]),
          round4(state.wMicro[1]),
          round4(state.wMicro[2]),
          round4(state.wMicro[3]),
        ],
        regimeDiagnosis: regime,
        phantomShieldVeto: regime === 'SYNTHETIC_HOLLOW_PUMP_SQUEEZE_RISK',
        prevRecordSha256,
        recordSha256,
        updatedAt: nowIso,
      };
      state.lastForecast = fc;
      assetForecasts.push(fc);
    }

    this.helioBath = { ...this.helioBath, diffusivityMult: latestDiffusivity };

    // Aggregate ablation summary across matured assets
    const maturedAssets = assetForecasts.filter((a) => a.maturedCount >= WARMUP_TARGET);
    const totalMaturedSamples = assetForecasts.reduce((acc, a) => acc + a.maturedCount, 0);
    const avgBssM1 =
      maturedAssets.length > 0
        ? round4(maturedAssets.reduce((acc, a) => acc + a.bssM1FlowOnly, 0) / maturedAssets.length)
        : 0;
    const avgBssM2 =
      maturedAssets.length > 0
        ? round4(maturedAssets.reduce((acc, a) => acc + a.bssM2FlowPlusSynth, 0) / maturedAssets.length)
        : 0;
    const avgBssM3 =
      maturedAssets.length > 0
        ? round4(maturedAssets.reduce((acc, a) => acc + a.bssM3FullThermoSolar, 0) / maturedAssets.length)
        : 0;

    const avgAbsGamma =
      assetForecasts.length > 0
        ? assetForecasts.reduce((acc, a) => acc + Math.abs(a.activeSolarCouplingGamma), 0) / assetForecasts.length
        : 0;

    const solarChannelStatus: ThermoFluidSnapshot['ablationSummary']['solarChannelStatus'] =
      maturedAssets.length === 0
        ? 'PROBATION_WARMUP'
        : avgAbsGamma < 0.005 || avgBssM3 <= avgBssM2
          ? 'L1_SHRUNK_ZERO'
          : 'PROVEN_POSITIVE_SKILL';

    let winningModel: ThermoFluidSnapshot['ablationSummary']['winningModel'] = 'WARMING_UP';
    if (maturedAssets.length > 0) {
      if (avgBssM3 > avgBssM2 && avgBssM3 >= avgBssM1) winningModel = 'M3_FULL_THERMO';
      else if (avgBssM2 >= avgBssM1) winningModel = 'M2_FLOW_SYNTH';
      else winningModel = 'M1_FLOW';
    }

    return {
      organName: 'organ/thermo_fluid_nexus',
      frequencyHz: 528,
      thoughtBusTopic: 'scanner.thermo.fluid',
      organRunning: this.organRunning,
      tickCount: this.tickCount,
      usEquitySession,
      closedValvePressure,
      vixSpot,
      vix3m,
      vixTermRatio,
      us10yYieldPct,
      dxyIndex,
      goldUsd,
      geopoliticalShockZ: round4(ctx.geopoliticalShockZ),
      helioBath: this.helioBath,
      basins,
      crossFlows,
      perpTelemetry,
      assets: assetForecasts,
      ablationSummary: {
        warmupTarget: WARMUP_TARGET,
        totalMaturedSamples,
        avgBssM1,
        avgBssM2,
        avgBssM3,
        solarChannelStatus,
        winningModel,
        antiManipulationVetoes: assetForecasts.filter((a) => a.phantomShieldVeto).length,
        chainHeadSha256: this.prevHash,
        chainLength: this.chainLength,
      },
      ledger: this.ledger.slice(0, 24),
      updatedAt: nowIso,
    };
  }
}
