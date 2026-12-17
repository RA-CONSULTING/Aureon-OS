import fsSync from 'node:fs';
import fs from 'node:fs/promises';
import path from 'node:path';
import type { OrganismSnapshot } from './src/types.ts';

export type FusionTimeframe = '1m' | '5m' | '15m' | '1h' | '4h' | '1d';

export interface FusionCandle {
  time: number; // unix seconds
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  takerBuyVolume?: number;
}

export interface FusionOrderBookLevel {
  price: number;
  size: number;
  total: number;
  depthPct: number;
}

export interface FusionOrderBook {
  source: string;
  midPrice: number;
  spreadAbs: number;
  spreadBps: number;
  imbalance: number; // -1..+1
  bids: FusionOrderBookLevel[];
  asks: FusionOrderBookLevel[];
  updatedAt: string;
}

export interface FusionTradePrint {
  id: string;
  price: number;
  size: number;
  notionalUsd: number;
  side: 'BUY' | 'SELL';
  time: number; // unix ms
}

export interface FusionChartPredictionMarker {
  id: string;
  time: number; // unix seconds
  price: number;
  target: string;
  predictedDirection: string;
  hit: boolean;
  brier: number | null;
  reward: number | null;
  source: 'ENERGY_ENGINE' | 'VALIDATED_5W' | 'SHADOW_VERIFY' | 'TEMPORAL_PLAN';
  reason: string;
}

export interface FusionChartForecastOverlay {
  direction: 'UP' | 'DOWN' | 'NEUTRAL';
  probability: number;
  entryPrice: number;
  targetPrice: number;
  expectedMovePct: number;
  horizonLabel: string;
  fluidWaveBias: number | null;
  cycleHigh: number | null;
  cycleLow: number | null;
  waveState: string | null;
  positionInCycleRange: number | null;
  basis: string;
}

export interface FusionPhiLevel {
  ratio: number;
  label: string;
  price: number;
  kind: 'SUPPORT' | 'RESISTANCE' | 'GOLDEN_POCKET';
}

export interface FusionVolumeProfileBin {
  priceLow: number;
  priceHigh: number;
  priceMid: number;
  totalVol: number;
  buyVol: number;
  sellVol: number;
  pctOfMax: number;
  isPoc: boolean;
  inValueArea: boolean;
}

export interface FusionVolumeProfile {
  pocPrice: number | null;
  vahPrice: number | null;
  valPrice: number | null;
  bins: FusionVolumeProfileBin[];
}

export interface FusionLiquidityWall {
  side: 'BID' | 'ASK';
  price: number;
  size: number;
  notionalUsd: number;
  sharePct: number;
  label: string;
}

export interface FusionTimelineEvent {
  id: string;
  time: number; // unix seconds
  category: 'NEWS' | 'SOLAR' | 'WHALE' | 'COLLAPSE';
  severity: 'BULL' | 'BEAR' | 'INFO';
  label: string;
  detail: string;
}

export interface FusionSymbolSignalGate {
  overallBias: 'STRONG_BUY' | 'BUY' | 'NEUTRAL' | 'SELL' | 'STRONG_SELL';
  score: number; // -100..+100
  seerGrade: string;
  seerScore: number;
  seerAction: string;
  lyraGrade: string;
  lyraFreqHz: number;
  lyraZone: string;
  vetoClear: boolean;
  vetoReason: string;
  collapseAction: string | null;
  collapseCoherence: number | null;
  underwriterApproved: boolean | null;
  fullCycleFrictionBps: number;
  netEvBps: number | null;
  pFullCyclePct: number | null;
  enigmaGrade: string | null;
  dominantEmotion: string;
  emotionalFreqHz: number;
  boldnessMultiplier: number;
  botActivityIndex: number;
  manipulationRisk: number;
  kpIndex: number;
  newsSentiment: number;
  newsRiskLevel: string;
  multiTfConfluence: Array<{ label: string; bias: 'BULL' | 'BEAR' | 'NEUTRAL'; detail: string }>;
}

export interface FusionStrategyBacktestTrade {
  id: string;
  side: 'LONG' | 'SHORT';
  entryTime: number;
  exitTime: number;
  entryPrice: number;
  exitPrice: number;
  grossPct: number;
  feePct: number;
  netPct: number;
  netUsd: number;
  reason: string;
}

export interface FusionStrategyBacktestProfile {
  id: 'AUREON_HARMONIC_CONFLUENCE' | 'FLUID_WAVE_MEAN_REVERSION' | 'ENERGY_FLOW_CVD_BREAKOUT';
  name: string;
  description: string;
  frictionBps: number;
  metrics: {
    tradeCount: number;
    winCount: number;
    lossCount: number;
    winRatePct: number;
    grossReturnPct: number;
    totalFeesPct: number;
    netReturnPct: number;
    finalEquityUsd: number;
    profitFactor: number;
    maxDrawdownPct: number;
    sharpeProxy: number;
  };
  equityCurve: Array<{ time: number; equity: number }>;
  trades: FusionStrategyBacktestTrade[];
}

export interface FusionAureonOverlays {
  phiHarmonicLevels: FusionPhiLevel[];
  volumeProfile: FusionVolumeProfile;
  liquidityWalls: FusionLiquidityWall[];
  timelineEvents: FusionTimelineEvent[];
  symbolSignalGate: FusionSymbolSignalGate;
  strategyBacktests: FusionStrategyBacktestProfile[];
}

export interface FusionCandlesResponse {
  ok: boolean;
  symbol: string;
  venue: string;
  assetClass: string;
  interval: FusionTimeframe;
  source: string;
  updatedAt: string;
  candles: FusionCandle[];
  stats: {
    lastPrice: number;
    changePct: number;
    high24h: number;
    low24h: number;
    volume: number;
    ema9Last: number | null;
    ema21Last: number | null;
    vwapLast: number | null;
    rsi14Last: number | null;
    macdLast: number | null;
    macdSignalLast: number | null;
    macdHistLast: number | null;
    bbUpperLast: number | null;
    bbMidLast: number | null;
    bbLowerLast: number | null;
  };
  orderBook: FusionOrderBook;
  recentTrades: FusionTradePrint[];
  tradesSource: string;
  markers: FusionChartPredictionMarker[];
  forecast: FusionChartForecastOverlay | null;
  aureonOverlays: FusionAureonOverlays;
}

interface MarketSpec {
  symbol: string;
  displayName: string;
  venue: 'Kraken' | 'Binance' | 'Capital' | 'Alpaca';
  assetClass: 'Crypto' | 'Metals & Energy' | 'US Equities' | 'FX & Indices';
  binanceSymbol?: string;
  krakenPair?: string;
  yahooSymbol?: string;
  wsCacheKey?: string;
  cycleKey?: string;
  baseAsset: string;
}

export const FUSION_MARKET_CATALOG: MarketSpec[] = [
  { symbol: 'BTC/USD', displayName: 'Bitcoin', venue: 'Kraken', assetClass: 'Crypto', binanceSymbol: 'BTCUSDT', krakenPair: 'XBTUSD', wsCacheKey: 'BTC', cycleKey: 'BTCUSD', baseAsset: 'BTC' },
  { symbol: 'ETH/USD', displayName: 'Ethereum', venue: 'Kraken', assetClass: 'Crypto', binanceSymbol: 'ETHUSDT', krakenPair: 'ETHUSD', wsCacheKey: 'ETH', cycleKey: 'ETHUSD', baseAsset: 'ETH' },
  { symbol: 'SOL/USD', displayName: 'Solana', venue: 'Binance', assetClass: 'Crypto', binanceSymbol: 'SOLUSDT', krakenPair: 'SOLUSD', wsCacheKey: 'SOL', cycleKey: 'SOLUSD', baseAsset: 'SOL' },
  { symbol: 'XRP/USD', displayName: 'XRP', venue: 'Binance', assetClass: 'Crypto', binanceSymbol: 'XRPUSDT', krakenPair: 'XRPUSD', wsCacheKey: 'XRP', cycleKey: 'XRPUSD', baseAsset: 'XRP' },
  { symbol: 'ADA/USD', displayName: 'Cardano', venue: 'Binance', assetClass: 'Crypto', binanceSymbol: 'ADAUSDT', krakenPair: 'ADAUSD', wsCacheKey: 'ADA', cycleKey: 'ADAUSD', baseAsset: 'ADA' },
  { symbol: 'DOGE/USD', displayName: 'Dogecoin', venue: 'Kraken', assetClass: 'Crypto', binanceSymbol: 'DOGEUSDT', krakenPair: 'XDGUSD', wsCacheKey: 'DOGE', cycleKey: 'DOGEUSD', baseAsset: 'DOGE' },
  { symbol: 'LTC/USD', displayName: 'Litecoin', venue: 'Kraken', assetClass: 'Crypto', binanceSymbol: 'LTCUSDT', krakenPair: 'LTCUSD', wsCacheKey: 'LTC', cycleKey: 'LTCUSD', baseAsset: 'LTC' },
  { symbol: 'LINK/USD', displayName: 'Chainlink', venue: 'Binance', assetClass: 'Crypto', binanceSymbol: 'LINKUSDT', krakenPair: 'LINKUSD', wsCacheKey: 'LINK', baseAsset: 'LINK' },
  { symbol: 'AVAX/USD', displayName: 'Avalanche', venue: 'Binance', assetClass: 'Crypto', binanceSymbol: 'AVAXUSDT', krakenPair: 'AVAXUSD', wsCacheKey: 'AVAX', baseAsset: 'AVAX' },
  { symbol: 'XAU/USD', displayName: 'Gold Spot CFD', venue: 'Capital', assetClass: 'Metals & Energy', yahooSymbol: 'GC=F', wsCacheKey: 'GOLD', baseAsset: 'GOLD' },
  { symbol: 'XAG/USD', displayName: 'Silver Spot CFD', venue: 'Capital', assetClass: 'Metals & Energy', yahooSymbol: 'SI=F', wsCacheKey: 'SILVER', baseAsset: 'SILVER' },
  { symbol: 'OIL/USD', displayName: 'WTI Crude Oil', venue: 'Capital', assetClass: 'Metals & Energy', yahooSymbol: 'CL=F', wsCacheKey: 'OIL', baseAsset: 'OIL' },
  { symbol: 'NVDA', displayName: 'NVIDIA Corp', venue: 'Alpaca', assetClass: 'US Equities', yahooSymbol: 'NVDA', wsCacheKey: 'NVDA', baseAsset: 'NVDA' },
  { symbol: 'AAPL', displayName: 'Apple Inc', venue: 'Alpaca', assetClass: 'US Equities', yahooSymbol: 'AAPL', wsCacheKey: 'AAPL', baseAsset: 'AAPL' },
  { symbol: 'TSLA', displayName: 'Tesla Inc', venue: 'Alpaca', assetClass: 'US Equities', yahooSymbol: 'TSLA', wsCacheKey: 'TSLA', baseAsset: 'TSLA' },
  { symbol: 'SPY', displayName: 'S&P 500 ETF', venue: 'Alpaca', assetClass: 'US Equities', yahooSymbol: 'SPY', wsCacheKey: 'SPY', baseAsset: 'SPY' },
  { symbol: 'QQQ', displayName: 'Nasdaq 100 ETF', venue: 'Alpaca', assetClass: 'US Equities', yahooSymbol: 'QQQ', wsCacheKey: 'QQQ', baseAsset: 'QQQ' },
  { symbol: 'EUR/USD', displayName: 'Euro / US Dollar', venue: 'Capital', assetClass: 'FX & Indices', yahooSymbol: 'EURUSD=X', wsCacheKey: 'EUR', baseAsset: 'EUR' },
];

const CANDLE_CACHE_TTL_MS = 15_000;
const DEPTH_CACHE_TTL_MS = 6_000;
const TRADES_CACHE_TTL_MS = 5_000;

const candleCache = new Map<string, { fetchedAt: number; source: string; candles: FusionCandle[] }>();
const depthCache = new Map<string, { fetchedAt: number; book: FusionOrderBook }>();
const tradesCache = new Map<string, { fetchedAt: number; source: string; trades: FusionTradePrint[] }>();

async function readSafeJson(filePath: string): Promise<Record<string, unknown> | null> {
  try {
    if (!fsSync.existsSync(filePath)) return null;
    const raw = await fs.readFile(filePath, 'utf-8');
    const parsed = JSON.parse(raw) as unknown;
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed)
      ? (parsed as Record<string, unknown>)
      : null;
  } catch {
    return null;
  }
}

function num(v: unknown, fallback = 0): number {
  const n = Number(v);
  return Number.isFinite(n) ? n : fallback;
}

function findMarketSpec(rawSymbol: string): MarketSpec {
  const norm = rawSymbol.trim().toUpperCase().replace('-', '/');
  const exact = FUSION_MARKET_CATALOG.find(
    (m) =>
      m.symbol.toUpperCase() === norm ||
      m.symbol.replace('/', '') === norm ||
      m.baseAsset === norm ||
      m.binanceSymbol === norm
  );
  if (exact) return exact;
  return FUSION_MARKET_CATALOG[0];
}

function computeEma(values: number[], period: number): number | null {
  if (values.length === 0) return null;
  const k = 2 / (period + 1);
  let ema = values[0];
  for (let i = 1; i < values.length; i += 1) {
    ema = values[i] * k + ema * (1 - k);
  }
  return Number(ema.toFixed(6));
}

function computeRsi14(closes: number[]): number | null {
  const period = 14;
  if (closes.length <= period) return null;
  let avgGain = 0;
  let avgLoss = 0;
  for (let i = 1; i <= period; i += 1) {
    const diff = closes[i] - closes[i - 1];
    if (diff >= 0) avgGain += diff;
    else avgLoss -= diff;
  }
  avgGain /= period;
  avgLoss /= period;
  for (let i = period + 1; i < closes.length; i += 1) {
    const diff = closes[i] - closes[i - 1];
    const gain = diff > 0 ? diff : 0;
    const loss = diff < 0 ? -diff : 0;
    avgGain = (avgGain * (period - 1) + gain) / period;
    avgLoss = (avgLoss * (period - 1) + loss) / period;
  }
  if (avgLoss <= 1e-12) return 100;
  const rs = avgGain / avgLoss;
  return Number((100 - 100 / (1 + rs)).toFixed(2));
}

function computeMacdLast(closes: number[]): {
  macd: number | null;
  signal: number | null;
  hist: number | null;
} {
  if (closes.length < 28) return { macd: null, signal: null, hist: null };
  const k12 = 2 / 13;
  const k26 = 2 / 27;
  const k9 = 2 / 10;
  let e12 = closes[0];
  let e26 = closes[0];
  const macdSeries: number[] = [];
  for (let i = 0; i < closes.length; i += 1) {
    if (i > 0) {
      e12 = closes[i] * k12 + e12 * (1 - k12);
      e26 = closes[i] * k26 + e26 * (1 - k26);
    }
    macdSeries.push(e12 - e26);
  }
  let sig = macdSeries[0];
  for (let i = 1; i < macdSeries.length; i += 1) {
    sig = macdSeries[i] * k9 + sig * (1 - k9);
  }
  const mLast = macdSeries[macdSeries.length - 1];
  return {
    macd: Number(mLast.toFixed(6)),
    signal: Number(sig.toFixed(6)),
    hist: Number((mLast - sig).toFixed(6)),
  };
}

function computeBollinger20Last(closes: number[]): {
  upper: number | null;
  mid: number | null;
  lower: number | null;
} {
  if (closes.length < 20) return { upper: null, mid: null, lower: null };
  const slice = closes.slice(-20);
  const mean = slice.reduce((a, b) => a + b, 0) / slice.length;
  const variance = slice.reduce((a, b) => a + (b - mean) * (b - mean), 0) / slice.length;
  const sd = Math.sqrt(variance);
  return {
    upper: Number((mean + 2 * sd).toFixed(6)),
    mid: Number(mean.toFixed(6)),
    lower: Number((mean - 2 * sd).toFixed(6)),
  };
}

function computeVolumeProfile(candles: FusionCandle[], numBins = 24): FusionVolumeProfile {
  if (candles.length < 2) {
    return { pocPrice: null, vahPrice: null, valPrice: null, bins: [] };
  }
  const minP = Math.min(...candles.map((c) => c.low));
  const maxP = Math.max(...candles.map((c) => c.high));
  const span = maxP - minP;
  if (!Number.isFinite(span) || span <= 1e-12) {
    return { pocPrice: null, vahPrice: null, valPrice: null, bins: [] };
  }
  const step = span / numBins;
  const buckets = Array.from({ length: numBins }, (_, i) => ({
    priceLow: minP + i * step,
    priceHigh: minP + (i + 1) * step,
    priceMid: minP + (i + 0.5) * step,
    totalVol: 0,
    buyVol: 0,
    sellVol: 0,
  }));

  for (const c of candles) {
    const vol = Math.max(0, c.volume);
    if (vol <= 0) continue;
    const tp = (c.high + c.low + c.close) / 3;
    const idx = Math.min(numBins - 1, Math.max(0, Math.floor((tp - minP) / step)));
    const buyShare =
      typeof c.takerBuyVolume === 'number' && c.takerBuyVolume > 0 && c.takerBuyVolume <= vol
        ? c.takerBuyVolume / vol
        : c.close >= c.open
          ? 0.65
          : 0.35;
    buckets[idx].totalVol += vol;
    buckets[idx].buyVol += vol * buyShare;
    buckets[idx].sellVol += vol * (1 - buyShare);
  }

  let pocIdx = 0;
  let maxVol = 0;
  let grandTotal = 0;
  for (let i = 0; i < buckets.length; i += 1) {
    grandTotal += buckets[i].totalVol;
    if (buckets[i].totalVol > maxVol) {
      maxVol = buckets[i].totalVol;
      pocIdx = i;
    }
  }
  if (maxVol <= 0) {
    return { pocPrice: null, vahPrice: null, valPrice: null, bins: [] };
  }

  // Expand Value Area outward from POC until >= 70% of visible range volume is captured
  let lo = pocIdx;
  let hi = pocIdx;
  let vaVol = buckets[pocIdx].totalVol;
  const targetVa = grandTotal * 0.7;
  while (vaVol < targetVa && (lo > 0 || hi < numBins - 1)) {
    const belowVol = lo > 0 ? buckets[lo - 1].totalVol : -1;
    const aboveVol = hi < numBins - 1 ? buckets[hi + 1].totalVol : -1;
    if (aboveVol >= belowVol && hi < numBins - 1) {
      hi += 1;
      vaVol += buckets[hi].totalVol;
    } else if (lo > 0) {
      lo -= 1;
      vaVol += buckets[lo].totalVol;
    } else {
      break;
    }
  }

  const bins: FusionVolumeProfileBin[] = buckets.map((b, i) => ({
    priceLow: Number(b.priceLow.toFixed(6)),
    priceHigh: Number(b.priceHigh.toFixed(6)),
    priceMid: Number(b.priceMid.toFixed(6)),
    totalVol: Number(b.totalVol.toFixed(4)),
    buyVol: Number(b.buyVol.toFixed(4)),
    sellVol: Number(b.sellVol.toFixed(4)),
    pctOfMax: Number(((b.totalVol / maxVol) * 100).toFixed(1)),
    isPoc: i === pocIdx,
    inValueArea: i >= lo && i <= hi,
  }));

  return {
    pocPrice: Number(buckets[pocIdx].priceMid.toFixed(6)),
    vahPrice: Number(buckets[hi].priceHigh.toFixed(6)),
    valPrice: Number(buckets[lo].priceLow.toFixed(6)),
    bins,
  };
}

function computePhiHarmonicLevels(lowRef: number, highRef: number, lastPrice: number): FusionPhiLevel[] {
  if (!Number.isFinite(lowRef) || !Number.isFinite(highRef) || highRef <= lowRef) return [];
  const span = highRef - lowRef;
  const defs: Array<{ ratio: number; label: string }> = [
    { ratio: 0.236, label: 'φ 23.6%' },
    { ratio: 0.382, label: 'φ 38.2%' },
    { ratio: 0.5, label: '0.500 EQ' },
    { ratio: 0.618, label: 'φ 61.8% GOLDEN' },
    { ratio: 0.786, label: 'φ 78.6%' },
  ];
  return defs.map((d) => {
    const price = Number((lowRef + span * d.ratio).toFixed(lastPrice >= 10 ? 2 : 5));
    const kind: FusionPhiLevel['kind'] =
      d.ratio === 0.618 || d.ratio === 0.382
        ? 'GOLDEN_POCKET'
        : price <= lastPrice
          ? 'SUPPORT'
          : 'RESISTANCE';
    return { ratio: d.ratio, label: d.label, price, kind };
  });
}

function extractLiquidityWalls(book: FusionOrderBook): FusionLiquidityWall[] {
  // Only plot institutional L2 liquidity walls when a multi-level book is live (not NBBO 1-level quote)
  if (book.bids.length < 3 || book.asks.length < 3) return [];
  const totalBidVol = book.bids.reduce((a, b) => a + b.size, 0);
  const totalAskVol = book.asks.reduce((a, b) => a + b.size, 0);
  const topBids = [...book.bids]
    .sort((a, b) => b.size - a.size)
    .slice(0, 3)
    .map((lvl, idx) => ({
      side: 'BID' as const,
      price: lvl.price,
      size: Number(lvl.size.toFixed(4)),
      notionalUsd: Number((lvl.price * lvl.size).toFixed(2)),
      sharePct: totalBidVol > 0 ? Number(((lvl.size / totalBidVol) * 100).toFixed(1)) : 0,
      label: idx === 0 ? 'MAJOR BID WALL' : 'BID LIQUIDITY',
    }));
  const topAsks = [...book.asks]
    .sort((a, b) => b.size - a.size)
    .slice(0, 3)
    .map((lvl, idx) => ({
      side: 'ASK' as const,
      price: lvl.price,
      size: Number(lvl.size.toFixed(4)),
      notionalUsd: Number((lvl.price * lvl.size).toFixed(2)),
      sharePct: totalAskVol > 0 ? Number(((lvl.size / totalAskVol) * 100).toFixed(1)) : 0,
      label: idx === 0 ? 'MAJOR ASK WALL' : 'ASK LIQUIDITY',
    }));
  return [...topAsks, ...topBids];
}

function defaultVenueFrictionBps(venue: string): number {
  switch (venue.toLowerCase()) {
    case 'binance':
      return 20.0;
    case 'kraken':
      return 184.0;
    case 'capital':
      return 12.0;
    case 'alpaca':
      return 8.3;
    default:
      return 25.0;
  }
}

function runBarByBarStrategyBacktests(
  candles: FusionCandle[],
  frictionBps: number
): FusionStrategyBacktestProfile[] {
  const feePctPerRoundTrip = Math.max(0.01, frictionBps / 100); // e.g. 20 bps => 0.20%
  if (candles.length < 22) {
    return (
      [
        [
          'AUREON_HARMONIC_CONFLUENCE',
          'Aureon Harmonic Confluence',
          'EMA 9/21 crossover + session VWAP + RSI momentum filter (net of venue round-trip fees)',
        ],
        [
          'FLUID_WAVE_MEAN_REVERSION',
          'Fluid-Wave Bollinger & φ Reversion',
          'Bollinger (20, 2σ) band exhaustion + RSI wave-trough mean reversion to equilibrium',
        ],
        [
          'ENERGY_FLOW_CVD_BREAKOUT',
          'Energy Flow CVD Breakout',
          'Cumulative Volume Delta (CVD) buy/sell surge + 5-bar structural range breakout',
        ],
      ] as const
    ).map(([id, name, description]) => ({
      id,
      name,
      description,
      frictionBps,
      metrics: {
        tradeCount: 0,
        winCount: 0,
        lossCount: 0,
        winRatePct: 0,
        grossReturnPct: 0,
        totalFeesPct: 0,
        netReturnPct: 0,
        finalEquityUsd: 1000,
        profitFactor: 0,
        maxDrawdownPct: 0,
        sharpeProxy: 0,
      },
      equityCurve: candles.map((c) => ({ time: c.time, equity: 1000 })),
      trades: [],
    }));
  }

  // Precompute bar-by-bar series cleanly over observed candles
  const n = candles.length;
  const ema9: number[] = [candles[0].close];
  const ema21: number[] = [candles[0].close];
  const k9 = 2 / 10;
  const k21 = 2 / 22;
  const vwapArr: number[] = [];
  let pv = 0;
  let vv = 0;
  const barDelta: number[] = [];
  for (let i = 0; i < n; i += 1) {
    const c = candles[i];
    if (i > 0) {
      ema9.push(c.close * k9 + ema9[i - 1] * (1 - k9));
      ema21.push(c.close * k21 + ema21[i - 1] * (1 - k21));
    }
    const tp = (c.high + c.low + c.close) / 3;
    pv += tp * c.volume;
    vv += c.volume;
    vwapArr.push(vv > 0 ? pv / vv : tp);

    const vol = Math.max(0, c.volume);
    if (typeof c.takerBuyVolume === 'number' && c.takerBuyVolume > 0 && c.takerBuyVolume <= vol) {
      barDelta.push(2 * c.takerBuyVolume - vol);
    } else {
      const rng = Math.max(1e-9, c.high - c.low);
      barDelta.push(vol * Math.max(-1, Math.min(1, (c.close - c.open) / rng)));
    }
  }

  // RSI-14 series
  const rsiArr: number[] = new Array(n).fill(50);
  let avgG = 0;
  let avgL = 0;
  for (let i = 1; i <= 14 && i < n; i += 1) {
    const d = candles[i].close - candles[i - 1].close;
    if (d >= 0) avgG += d;
    else avgL -= d;
  }
  avgG /= 14;
  avgL /= 14;
  if (n > 14) {
    rsiArr[14] = avgL <= 1e-12 ? 100 : 100 - 100 / (1 + avgG / avgL);
    for (let i = 15; i < n; i += 1) {
      const d = candles[i].close - candles[i - 1].close;
      avgG = (avgG * 13 + (d > 0 ? d : 0)) / 14;
      avgL = (avgL * 13 + (d < 0 ? -d : 0)) / 14;
      rsiArr[i] = avgL <= 1e-12 ? 100 : 100 - 100 / (1 + avgG / avgL);
    }
  }

  // Bollinger 20 series
  const bbArr: Array<{ upper: number; mid: number; lower: number }> = candles.map((c, idx) => {
    const start = Math.max(0, idx - 19);
    const sl = candles.slice(start, idx + 1).map((x) => x.close);
    const mean = sl.reduce((a, b) => a + b, 0) / sl.length;
    const sd = Math.sqrt(sl.reduce((a, b) => a + (b - mean) * (b - mean), 0) / sl.length);
    return { upper: mean + 2 * sd, mid: mean, lower: mean - 2 * sd };
  });

  function simulate(
    id: FusionStrategyBacktestProfile['id'],
    name: string,
    description: string,
    signalFn: (idx: number, pos: 'LONG' | 'SHORT' | null, barsHeld: number) => {
      action: 'ENTER_LONG' | 'ENTER_SHORT' | 'EXIT' | 'HOLD';
      reason: string;
    }
  ): FusionStrategyBacktestProfile {
    let equity = 1000;
    let peakEquity = 1000;
    let maxDdPct = 0;
    let pos: { side: 'LONG' | 'SHORT'; entryTime: number; entryPrice: number; entryIdx: number; reason: string } | null =
      null;
    const equityCurve: Array<{ time: number; equity: number }> = [];
    const trades: FusionStrategyBacktestTrade[] = [];

    const closePosition = (exitIdx: number, exitReason: string) => {
      if (!pos) return;
      const exitC = candles[exitIdx];
      const rawMovePct =
        pos.side === 'LONG'
          ? ((exitC.close - pos.entryPrice) / Math.max(1e-9, pos.entryPrice)) * 100
          : ((pos.entryPrice - exitC.close) / Math.max(1e-9, pos.entryPrice)) * 100;
      const netPct = rawMovePct - feePctPerRoundTrip;
      const netUsd = equity * (netPct / 100);
      equity = Math.max(10, equity + netUsd);
      peakEquity = Math.max(peakEquity, equity);
      const dd = peakEquity > 0 ? ((peakEquity - equity) / peakEquity) * 100 : 0;
      maxDdPct = Math.max(maxDdPct, dd);

      trades.push({
        id: `${id}-${trades.length + 1}`,
        side: pos.side,
        entryTime: pos.entryTime,
        exitTime: exitC.time,
        entryPrice: pos.entryPrice,
        exitPrice: exitC.close,
        grossPct: Number(rawMovePct.toFixed(3)),
        feePct: Number(feePctPerRoundTrip.toFixed(3)),
        netPct: Number(netPct.toFixed(3)),
        netUsd: Number(netUsd.toFixed(2)),
        reason: `${pos.reason} → ${exitReason}`,
      });
      pos = null;
    };

    for (let i = 0; i < n; i += 1) {
      if (i >= 16) {
        const barsHeld = pos ? i - pos.entryIdx : 0;
        const sig = signalFn(i, pos ? pos.side : null, barsHeld);
        if (pos && (sig.action === 'EXIT' || (sig.action === 'ENTER_LONG' && pos.side === 'SHORT') || (sig.action === 'ENTER_SHORT' && pos.side === 'LONG'))) {
          closePosition(i, sig.reason);
        }
        if (!pos && (sig.action === 'ENTER_LONG' || sig.action === 'ENTER_SHORT') && i < n - 1) {
          pos = {
            side: sig.action === 'ENTER_LONG' ? 'LONG' : 'SHORT',
            entryTime: candles[i].time,
            entryPrice: candles[i].close,
            entryIdx: i,
            reason: sig.reason,
          };
        }
      }
      // Mark-to-market equity point
      let mtmEq = equity;
      if (pos) {
        const unrealPct =
          pos.side === 'LONG'
            ? ((candles[i].close - pos.entryPrice) / Math.max(1e-9, pos.entryPrice)) * 100
            : ((pos.entryPrice - candles[i].close) / Math.max(1e-9, pos.entryPrice)) * 100;
        mtmEq = equity * (1 + unrealPct / 100);
      }
      peakEquity = Math.max(peakEquity, mtmEq);
      maxDdPct = Math.max(maxDdPct, peakEquity > 0 ? ((peakEquity - mtmEq) / peakEquity) * 100 : 0);
      equityCurve.push({ time: candles[i].time, equity: Number(mtmEq.toFixed(2)) });
    }

    if (pos) {
      closePosition(n - 1, 'Window Close MTM');
      equityCurve[equityCurve.length - 1] = { time: candles[n - 1].time, equity: Number(equity.toFixed(2)) };
    }

    const wins = trades.filter((t) => t.netPct > 0);
    const losses = trades.filter((t) => t.netPct <= 0);
    const sumPos = wins.reduce((a, t) => a + t.netUsd, 0);
    const sumNegAbs = Math.abs(losses.reduce((a, t) => a + t.netUsd, 0));
    const grossRet = trades.reduce((a, t) => a + t.grossPct, 0);
    const feesRet = trades.reduce((a, t) => a + t.feePct, 0);
    const netRet = ((equity - 1000) / 1000) * 100;
    const meanTrade = trades.length > 0 ? trades.reduce((a, t) => a + t.netPct, 0) / trades.length : 0;
    const variance =
      trades.length > 1
        ? trades.reduce((a, t) => a + (t.netPct - meanTrade) * (t.netPct - meanTrade), 0) / (trades.length - 1)
        : 0;
    const sharpe = variance > 1e-9 ? (meanTrade / Math.sqrt(variance)) * Math.sqrt(trades.length) : 0;

    return {
      id,
      name,
      description,
      frictionBps,
      metrics: {
        tradeCount: trades.length,
        winCount: wins.length,
        lossCount: losses.length,
        winRatePct: trades.length > 0 ? Number(((wins.length / trades.length) * 100).toFixed(1)) : 0,
        grossReturnPct: Number(grossRet.toFixed(2)),
        totalFeesPct: Number(feesRet.toFixed(2)),
        netReturnPct: Number(netRet.toFixed(2)),
        finalEquityUsd: Number(equity.toFixed(2)),
        profitFactor: sumNegAbs > 1e-6 ? Number((sumPos / sumNegAbs).toFixed(2)) : sumPos > 0 ? 9.99 : 0,
        maxDrawdownPct: Number(maxDdPct.toFixed(2)),
        sharpeProxy: Number(sharpe.toFixed(2)),
      },
      equityCurve,
      trades: trades.slice(-24),
    };
  }

  // Strategy 1: Aureon Harmonic Confluence (EMA9/21 + VWAP + RSI)
  const s1 = simulate(
    'AUREON_HARMONIC_CONFLUENCE',
    'Aureon Harmonic Confluence',
    'EMA 9/21 crossover + session VWAP + RSI momentum filter (net of venue round-trip fees)',
    (i, pos, held) => {
      const bullCross = ema9[i] > ema21[i] && (ema9[i - 1] <= ema21[i - 1] || (candles[i].close > vwapArr[i] && rsiArr[i] > 53 && !pos));
      const bearCross = ema9[i] < ema21[i] && (ema9[i - 1] >= ema21[i - 1] || (candles[i].close < vwapArr[i] && rsiArr[i] < 47 && !pos));
      if (pos === 'LONG' && (ema9[i] < ema21[i] || rsiArr[i] > 74 || held >= 14)) {
        return { action: 'EXIT', reason: rsiArr[i] > 74 ? 'RSI Overbought Harvest' : 'EMA Wave Cross' };
      }
      if (pos === 'SHORT' && (ema9[i] > ema21[i] || rsiArr[i] < 26 || held >= 14)) {
        return { action: 'EXIT', reason: rsiArr[i] < 26 ? 'RSI Oversold Harvest' : 'EMA Wave Cross' };
      }
      if (!pos && bullCross && rsiArr[i] >= 48 && rsiArr[i] <= 70) {
        return { action: 'ENTER_LONG', reason: 'EMA9>21 + VWAP Bull Confluence' };
      }
      if (!pos && bearCross && rsiArr[i] <= 52 && rsiArr[i] >= 30) {
        return { action: 'ENTER_SHORT', reason: 'EMA9<21 + VWAP Bear Confluence' };
      }
      return { action: 'HOLD', reason: '' };
    }
  );

  // Strategy 2: Fluid-Wave Bollinger & φ Reversion
  const s2 = simulate(
    'FLUID_WAVE_MEAN_REVERSION',
    'Fluid-Wave Bollinger & φ Reversion',
    'Bollinger (20, 2σ) band exhaustion + RSI wave-trough mean reversion to equilibrium',
    (i, pos, held) => {
      const bb = bbArr[i];
      const c = candles[i];
      if (pos === 'LONG' && (c.close >= bb.mid || held >= 10)) {
        return { action: 'EXIT', reason: c.close >= bb.mid ? 'Equilibrium Mid-Band Reached' : 'Horizon Exit' };
      }
      if (pos === 'SHORT' && (c.close <= bb.mid || held >= 10)) {
        return { action: 'EXIT', reason: c.close <= bb.mid ? 'Equilibrium Mid-Band Reached' : 'Horizon Exit' };
      }
      if (!pos && (c.low <= bb.lower || rsiArr[i] <= 35) && c.close > c.open) {
        return { action: 'ENTER_LONG', reason: 'Lower 2σ Wave Trough Reversal' };
      }
      if (!pos && (c.high >= bb.upper || rsiArr[i] >= 65) && c.close < c.open) {
        return { action: 'ENTER_SHORT', reason: 'Upper 2σ Wave Crest Reversal' };
      }
      return { action: 'HOLD', reason: '' };
    }
  );

  // Strategy 3: Energy Flow CVD Breakout
  const s3 = simulate(
    'ENERGY_FLOW_CVD_BREAKOUT',
    'Energy Flow CVD Breakout',
    'Cumulative Volume Delta (CVD) buy/sell surge + 5-bar structural range breakout',
    (i, pos, held) => {
      const prev5 = candles.slice(Math.max(0, i - 5), i);
      const hi5 = Math.max(...prev5.map((x) => x.high));
      const lo5 = Math.min(...prev5.map((x) => x.low));
      const dFlow = barDelta[i] + (barDelta[i - 1] ?? 0);
      if (pos === 'LONG' && (dFlow < 0 && candles[i].close < ema9[i] || held >= 9)) {
        return { action: 'EXIT', reason: 'Flow Momentum Exhausted' };
      }
      if (pos === 'SHORT' && (dFlow > 0 && candles[i].close > ema9[i] || held >= 9)) {
        return { action: 'EXIT', reason: 'Flow Momentum Exhausted' };
      }
      if (!pos && candles[i].close > hi5 && dFlow > 0) {
        return { action: 'ENTER_LONG', reason: '5-Bar High + Positive CVD Surge' };
      }
      if (!pos && candles[i].close < lo5 && dFlow < 0) {
        return { action: 'ENTER_SHORT', reason: '5-Bar Low + Negative CVD Surge' };
      }
      return { action: 'HOLD', reason: '' };
    }
  );

  return [s1, s2, s3];
}

async function fetchRecentMarketTrades(spec: MarketSpec): Promise<{
  source: string;
  trades: FusionTradePrint[];
}> {
  const cached = tradesCache.get(spec.symbol);
  if (cached && Date.now() - cached.fetchedAt < TRADES_CACHE_TTL_MS) {
    return { source: cached.source, trades: cached.trades };
  }

  if (spec.binanceSymbol) {
    try {
      const url = `https://data-api.binance.vision/api/v3/trades?symbol=${encodeURIComponent(
        spec.binanceSymbol
      )}&limit=18`;
      const res = await fetch(url, {
        headers: { 'User-Agent': 'AureonFusionConsole/2.2' },
        signal: AbortSignal.timeout(3800),
      });
      if (res.ok) {
        const rows = (await res.json()) as Array<{
          id: number;
          price: string;
          qty: string;
          time: number;
          isBuyerMaker: boolean;
        }>;
        if (Array.isArray(rows) && rows.length > 0) {
          const trades: FusionTradePrint[] = rows
            .slice(-18)
            .reverse()
            .map((r) => {
              const price = Number(r.price);
              const size = Number(r.qty);
              return {
                id: String(r.id),
                price,
                size,
                notionalUsd: Number((price * size).toFixed(2)),
                side: r.isBuyerMaker ? 'SELL' : 'BUY',
                time: Number(r.time),
              };
            });
          const out = { source: `Binance Vision Live Tape (${spec.binanceSymbol})`, trades };
          tradesCache.set(spec.symbol, { fetchedAt: Date.now(), ...out });
          return out;
        }
      }
    } catch {
      // fall through to Kraken tape
    }
  }

  if (spec.krakenPair) {
    try {
      const url = `https://api.kraken.com/0/public/Trades?pair=${encodeURIComponent(
        spec.krakenPair
      )}&count=18`;
      const res = await fetch(url, {
        headers: { 'User-Agent': 'AureonFusionConsole/2.2' },
        signal: AbortSignal.timeout(3800),
      });
      if (res.ok) {
        const json = (await res.json()) as { result?: Record<string, unknown> };
        const result = json.result ?? {};
        const pairKey = Object.keys(result).find((k) => k !== 'last');
        const rows = pairKey ? (result[pairKey] as Array<Array<string | number>>) : [];
        if (Array.isArray(rows) && rows.length > 0) {
          const trades: FusionTradePrint[] = rows
            .slice(-18)
            .reverse()
            .map((r, idx) => {
              const price = Number(r[0]);
              const size = Number(r[1]);
              const tsMs = Math.round(Number(r[2]) * 1000);
              const side: 'BUY' | 'SELL' = String(r[3]) === 's' ? 'SELL' : 'BUY';
              return {
                id: `${tsMs}-${idx}`,
                price,
                size,
                notionalUsd: Number((price * size).toFixed(2)),
                side,
                time: tsMs,
              };
            });
          const out = { source: `Kraken Public Live Tape (${spec.krakenPair})`, trades };
          tradesCache.set(spec.symbol, { fetchedAt: Date.now(), ...out });
          return out;
        }
      }
    } catch {
      // fall through
    }
  }

  return { source: `${spec.venue} Bar-Aggregated Volume (tick tape requires exchange WS)`, trades: [] };
}

function buildBookLevels(raw: Array<[number, number]>): FusionOrderBookLevel[] {
  let running = 0;
  const rows = raw
    .filter(([p, s]) => Number.isFinite(p) && p > 0 && Number.isFinite(s) && s > 0)
    .slice(0, 12)
    .map(([price, size]) => {
      running += size;
      return { price, size, total: running, depthPct: 0 };
    });
  const maxTotal = rows.length > 0 ? rows[rows.length - 1].total : 1;
  return rows.map((r) => ({
    ...r,
    depthPct: Math.min(100, Math.round((r.total / Math.max(1e-9, maxTotal)) * 100)),
  }));
}

async function fetchCryptoCandles(
  spec: MarketSpec,
  interval: FusionTimeframe,
  limit: number
): Promise<{ source: string; candles: FusionCandle[] }> {
  // Primary: Binance Vision public klines (free, fast, globally reachable)
  if (spec.binanceSymbol) {
    try {
      const url = `https://data-api.binance.vision/api/v3/klines?symbol=${encodeURIComponent(
        spec.binanceSymbol
      )}&interval=${encodeURIComponent(interval)}&limit=${Math.min(180, Math.max(24, limit))}`;
      const res = await fetch(url, {
        headers: { 'User-Agent': 'AureonFusionConsole/2.2' },
        signal: AbortSignal.timeout(5500),
      });
      if (res.ok) {
        const rows = (await res.json()) as Array<Array<string | number>>;
        if (Array.isArray(rows) && rows.length > 0) {
          const candles: FusionCandle[] = rows
            .map((r) => ({
              time: Math.floor(Number(r[0]) / 1000),
              open: Number(r[1]),
              high: Number(r[2]),
              low: Number(r[3]),
              close: Number(r[4]),
              volume: Number(r[5]),
              takerBuyVolume: Number(r[9] ?? 0),
            }))
            .filter((c) => c.time > 0 && c.close > 0);
          if (candles.length > 0) {
            return { source: `Binance Vision Live OHLCV (${spec.binanceSymbol})`, candles };
          }
        }
      }
    } catch {
      // fall through to Kraken OHLC
    }
  }

  // Fallback: Kraken public OHLC
  if (spec.krakenPair) {
    const krakenIntervalMap: Record<FusionTimeframe, number> = {
      '1m': 1,
      '5m': 5,
      '15m': 15,
      '1h': 60,
      '4h': 240,
      '1d': 1440,
    };
    try {
      const url = `https://api.kraken.com/0/public/OHLC?pair=${encodeURIComponent(
        spec.krakenPair
      )}&interval=${krakenIntervalMap[interval]}`;
      const res = await fetch(url, {
        headers: { 'User-Agent': 'AureonFusionConsole/2.2' },
        signal: AbortSignal.timeout(5500),
      });
      if (res.ok) {
        const json = (await res.json()) as { result?: Record<string, unknown> };
        const result = json.result ?? {};
        const pairKey = Object.keys(result).find((k) => k !== 'last');
        const rows = pairKey ? (result[pairKey] as Array<Array<string | number>>) : [];
        if (Array.isArray(rows) && rows.length > 0) {
          const candles: FusionCandle[] = rows
            .slice(-limit)
            .map((r) => ({
              time: Number(r[0]),
              open: Number(r[1]),
              high: Number(r[2]),
              low: Number(r[3]),
              close: Number(r[4]),
              volume: Number(r[6]),
            }))
            .filter((c) => c.time > 0 && c.close > 0);
          if (candles.length > 0) {
            return { source: `Kraken Public Live OHLC (${spec.krakenPair})`, candles };
          }
        }
      }
    } catch {
      // fall through
    }
  }

  return { source: 'Unavailable', candles: [] };
}

async function fetchYahooCandles(
  spec: MarketSpec,
  interval: FusionTimeframe,
  limit: number
): Promise<{ source: string; candles: FusionCandle[] }> {
  if (!spec.yahooSymbol) return { source: 'Unavailable', candles: [] };
  const yahooMap: Record<FusionTimeframe, { interval: string; range: string }> = {
    '1m': { interval: '1m', range: '1d' },
    '5m': { interval: '5m', range: '5d' },
    '15m': { interval: '15m', range: '5d' },
    '1h': { interval: '60m', range: '1mo' },
    '4h': { interval: '60m', range: '3mo' },
    '1d': { interval: '1d', range: '6mo' },
  };
  const cfg = yahooMap[interval];
  try {
    const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(
      spec.yahooSymbol
    )}?interval=${cfg.interval}&range=${cfg.range}`;
    const res = await fetch(url, {
      headers: { 'User-Agent': 'Mozilla/5.0 AureonFusionConsole/2.2' },
      signal: AbortSignal.timeout(6000),
    });
    if (res.ok) {
      const json = (await res.json()) as {
        chart?: {
          result?: Array<{
            timestamp?: number[];
            indicators?: {
              quote?: Array<{
                open?: Array<number | null>;
                high?: Array<number | null>;
                low?: Array<number | null>;
                close?: Array<number | null>;
                volume?: Array<number | null>;
              }>;
            };
          }>;
        };
      };
      const first = json.chart?.result?.[0];
      const ts = first?.timestamp ?? [];
      const q = first?.indicators?.quote?.[0];
      if (ts.length > 0 && q) {
        const rawCandles: FusionCandle[] = [];
        for (let i = 0; i < ts.length; i += 1) {
          const o = q.open?.[i];
          const h = q.high?.[i];
          const l = q.low?.[i];
          const c = q.close?.[i];
          const v = q.volume?.[i] ?? 0;
          if (
            typeof o === 'number' &&
            typeof h === 'number' &&
            typeof l === 'number' &&
            typeof c === 'number' &&
            c > 0
          ) {
            rawCandles.push({ time: ts[i], open: o, high: h, low: l, close: c, volume: v ?? 0 });
          }
        }
        // Aggregate 60m -> 4h if requested
        let out = rawCandles;
        if (interval === '4h' && rawCandles.length > 8) {
          const grouped: FusionCandle[] = [];
          for (let i = 0; i < rawCandles.length; i += 4) {
            const slice = rawCandles.slice(i, i + 4);
            if (slice.length === 0) continue;
            grouped.push({
              time: slice[0].time,
              open: slice[0].open,
              high: Math.max(...slice.map((s) => s.high)),
              low: Math.min(...slice.map((s) => s.low)),
              close: slice[slice.length - 1].close,
              volume: slice.reduce((a, s) => a + s.volume, 0),
            });
          }
          out = grouped;
        }
        return {
          source: `Yahoo Finance v8 Live OHLCV (${spec.yahooSymbol})`,
          candles: out.slice(-limit),
        };
      }
    }
  } catch {
    // ignore transient upstream timeout
  }
  return { source: 'Unavailable', candles: [] };
}

async function fetchOrderBook(spec: MarketSpec, fallbackMid: number, fallbackSpreadBps: number): Promise<FusionOrderBook> {
  const cached = depthCache.get(spec.symbol);
  if (cached && Date.now() - cached.fetchedAt < DEPTH_CACHE_TTL_MS) {
    return cached.book;
  }

  const nowIso = new Date().toISOString();
  if (spec.binanceSymbol) {
    try {
      const url = `https://data-api.binance.vision/api/v3/depth?symbol=${encodeURIComponent(
        spec.binanceSymbol
      )}&limit=12`;
      const res = await fetch(url, {
        headers: { 'User-Agent': 'AureonFusionConsole/2.2' },
        signal: AbortSignal.timeout(4000),
      });
      if (res.ok) {
        const json = (await res.json()) as {
          bids?: Array<[string, string]>;
          asks?: Array<[string, string]>;
        };
        const bids = buildBookLevels((json.bids ?? []).map(([p, q]) => [Number(p), Number(q)]));
        const asks = buildBookLevels((json.asks ?? []).map(([p, q]) => [Number(p), Number(q)]));
        if (bids.length > 0 && asks.length > 0) {
          const bestBid = bids[0].price;
          const bestAsk = asks[0].price;
          const mid = (bestBid + bestAsk) / 2;
          const spreadAbs = Math.max(0, bestAsk - bestBid);
          const spreadBps = mid > 0 ? Number(((spreadAbs / mid) * 10000).toFixed(2)) : 0;
          const bidVol = bids.reduce((a, b) => a + b.size, 0);
          const askVol = asks.reduce((a, b) => a + b.size, 0);
          const imbalance =
            bidVol + askVol > 0 ? Number(((bidVol - askVol) / (bidVol + askVol)).toFixed(4)) : 0;
          const book: FusionOrderBook = {
            source: `Binance Vision L2 Depth (${spec.binanceSymbol})`,
            midPrice: mid,
            spreadAbs,
            spreadBps,
            imbalance,
            bids,
            asks,
            updatedAt: nowIso,
          };
          depthCache.set(spec.symbol, { fetchedAt: Date.now(), book });
          return book;
        }
      }
    } catch {
      // fall through to Kraken depth
    }
  }

  if (spec.krakenPair) {
    try {
      const url = `https://api.kraken.com/0/public/Depth?pair=${encodeURIComponent(
        spec.krakenPair
      )}&count=12`;
      const res = await fetch(url, {
        headers: { 'User-Agent': 'AureonFusionConsole/2.2' },
        signal: AbortSignal.timeout(4000),
      });
      if (res.ok) {
        const json = (await res.json()) as { result?: Record<string, { bids?: Array<[string, string]>; asks?: Array<[string, string]> }> };
        const result = json.result ?? {};
        const pairKey = Object.keys(result)[0];
        const entry = pairKey ? result[pairKey] : undefined;
        const bids = buildBookLevels((entry?.bids ?? []).map(([p, q]) => [Number(p), Number(q)]));
        const asks = buildBookLevels((entry?.asks ?? []).map(([p, q]) => [Number(p), Number(q)]));
        if (bids.length > 0 && asks.length > 0) {
          const bestBid = bids[0].price;
          const bestAsk = asks[0].price;
          const mid = (bestBid + bestAsk) / 2;
          const spreadAbs = Math.max(0, bestAsk - bestBid);
          const spreadBps = mid > 0 ? Number(((spreadAbs / mid) * 10000).toFixed(2)) : 0;
          const bidVol = bids.reduce((a, b) => a + b.size, 0);
          const askVol = asks.reduce((a, b) => a + b.size, 0);
          const imbalance =
            bidVol + askVol > 0 ? Number(((bidVol - askVol) / (bidVol + askVol)).toFixed(4)) : 0;
          const book: FusionOrderBook = {
            source: `Kraken Public L2 Depth (${spec.krakenPair})`,
            midPrice: mid,
            spreadAbs,
            spreadBps,
            imbalance,
            bids,
            asks,
            updatedAt: nowIso,
          };
          depthCache.set(spec.symbol, { fetchedAt: Date.now(), book });
          return book;
        }
      }
    } catch {
      // fall through
    }
  }

  // Non-L2 equities/CFD venues: return transparent NBBO quote summary without fabricating depth levels
  const spreadAbs = fallbackMid > 0 ? (fallbackMid * Math.max(1, fallbackSpreadBps)) / 10000 : 0;
  return {
    source: `${spec.venue} Public Quote Spread (L2 requires broker session)`,
    midPrice: fallbackMid,
    spreadAbs,
    spreadBps: fallbackSpreadBps,
    imbalance: 0,
    bids:
      fallbackMid > 0
        ? [{ price: Number((fallbackMid - spreadAbs / 2).toFixed(4)), size: 1, total: 1, depthPct: 100 }]
        : [],
    asks:
      fallbackMid > 0
        ? [{ price: Number((fallbackMid + spreadAbs / 2).toFixed(4)), size: 1, total: 1, depthPct: 100 }]
        : [],
    updatedAt: nowIso,
  };
}

function symbolMatchesTarget(spec: MarketSpec, rawTarget: string): boolean {
  const t = rawTarget.trim().toUpperCase().replace('/', '').replace('-', '');
  const base = spec.baseAsset.toUpperCase();
  const compact = spec.symbol.toUpperCase().replace('/', '');
  if (!t) return false;
  if (t === base || t === compact || t === spec.binanceSymbol || t === spec.cycleKey) return true;
  if (base === 'GOLD' && (t === 'XAUUSD' || t === 'XAU' || t === 'GOLD')) return true;
  if (base === 'SILVER' && (t === 'XAGUSD' || t === 'XAG' || t === 'SILVER')) return true;
  if (base === 'OIL' && (t === 'OIL_CRUDE' || t === 'WTI' || t === 'CL=F' || t === 'OIL')) return true;
  return t.startsWith(base) && (t.endsWith('USD') || t.endsWith('USDT'));
}

export async function getFusionCandlesAndDepth(
  rootDir: string,
  snap: OrganismSnapshot,
  rawSymbol: string,
  rawInterval: string,
  rawLimit: number
): Promise<FusionCandlesResponse> {
  const spec = findMarketSpec(rawSymbol);
  const validIntervals: FusionTimeframe[] = ['1m', '5m', '15m', '1h', '4h', '1d'];
  const interval: FusionTimeframe = validIntervals.includes(rawInterval as FusionTimeframe)
    ? (rawInterval as FusionTimeframe)
    : '15m';
  const limit = Math.min(180, Math.max(24, Number.isFinite(rawLimit) ? rawLimit : 96));
  const cacheKey = `${spec.symbol}:${interval}:${limit}`;

  let candleResult = candleCache.get(cacheKey);
  if (!candleResult || Date.now() - candleResult.fetchedAt >= CANDLE_CACHE_TTL_MS) {
    const fresh =
      spec.assetClass === 'Crypto'
        ? await fetchCryptoCandles(spec, interval, limit)
        : await fetchYahooCandles(spec, interval, limit);
    candleResult = { fetchedAt: Date.now(), ...fresh };
    if (fresh.candles.length > 0) {
      candleCache.set(cacheKey, candleResult);
    }
  }

  const candles = candleResult.candles;
  const liveTicker = snap.portfolio.tickers.find(
    (t) => t.symbol.toUpperCase() === spec.symbol.toUpperCase()
  );
  const lastPrice = candles.length > 0 ? candles[candles.length - 1].close : liveTicker?.price ?? 0;
  const firstOpen = candles.length > 0 ? candles[0].open : lastPrice;
  const changePct =
    firstOpen > 0 ? Number((((lastPrice - firstOpen) / firstOpen) * 100).toFixed(2)) : liveTicker?.change24hPct ?? 0;
  const high24h = candles.length > 0 ? Math.max(...candles.map((c) => c.high)) : lastPrice;
  const low24h = candles.length > 0 ? Math.min(...candles.map((c) => c.low)) : lastPrice;
  const volume = candles.reduce((a, c) => a + c.volume, 0);
  const closes = candles.map((c) => c.close);
  const ema9Last = computeEma(closes, 9);
  const ema21Last = computeEma(closes, 21);
  const rsi14Last = computeRsi14(closes);
  const macdVals = computeMacdLast(closes);
  const bbVals = computeBollinger20Last(closes);
  let pvSum = 0;
  let vSum = 0;
  for (const c of candles) {
    const tp = (c.high + c.low + c.close) / 3;
    pvSum += tp * c.volume;
    vSum += c.volume;
  }
  const vwapLast = vSum > 0 ? Number((pvSum / vSum).toFixed(6)) : null;

  const [
    orderBook,
    tapeResult,
    energyPred,
    validatedPred,
    fluidWave,
    temporalLedger,
    shadowReport,
    autonomousShadow,
    seerSnap,
    lyraSnap,
    vetoSnap,
    emotionSnap,
    collapseSnap,
    botRadarSnap,
    spaceWeatherSnap,
    newsSnap,
    underwriterSnap,
  ] = await Promise.all([
    fetchOrderBook(spec, lastPrice, liveTicker?.spreadBps ?? 2.0),
    fetchRecentMarketTrades(spec),
    readSafeJson(path.join(rootDir, 'state', 'aureon_global_energy_prediction_engine.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_validated_prediction_ledger.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_fluid_wave_cycle_forensics.json')),
    readSafeJson(path.join(rootDir, 'state', 'temporal_trade_forecast_ledger.json')),
    readSafeJson(path.join(rootDir, 'state', 'unified_shadow_trade_report.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_autonomous_shadow_ledger.json')),
    readSafeJson(path.join(rootDir, 'state', 'seer_vision_snapshot.json')),
    readSafeJson(path.join(rootDir, 'state', 'lyra_resonance_snapshot.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_veto_consensus_state.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_emotional_cognitive_state.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_observer_collapse_matrix.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_microstructure_bot_radar.json')),
    readSafeJson(path.join(rootDir, 'state', 'sero_space_weather.json')),
    readSafeJson(path.join(rootDir, 'state', 'world_news_signal.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_full_cycle_leapfrog_underwriter.json')),
  ]);

  // Match real graded right/wrong prediction markers to this chart's symbol
  const markers: FusionChartPredictionMarker[] = [];
  const energyGraded = Array.isArray(energyPred?.recent_graded_energy_forecasts)
    ? (energyPred.recent_graded_energy_forecasts as Array<Record<string, unknown>>)
    : [];
  for (const row of energyGraded) {
    const target = String(row.target ?? '');
    if (!symbolMatchesTarget(spec, target)) continue;
    const ts = Math.floor(num(row.graded_at || row.created_at, 0));
    const px = num(row.observed_value || row.entry_value, 0);
    if (ts > 0 && px > 0) {
      markers.push({
        id: String(row.id ?? `ep-${ts}`),
        time: ts,
        price: px,
        target,
        predictedDirection: String(row.predicted_direction ?? 'UP'),
        hit: Boolean(row.hit),
        brier: typeof row.brier === 'number' ? row.brier : null,
        reward: typeof row.reward === 'number' ? row.reward : null,
        source: 'ENERGY_ENGINE',
        reason: String(row.failure_mode && row.failure_mode !== 'NONE' ? row.failure_mode : row.basis ?? ''),
      });
    }
  }

  const valGraded = Array.isArray(validatedPred?.recent_graded)
    ? (validatedPred.recent_graded as Array<Record<string, unknown>>)
    : [];
  for (const row of valGraded) {
    const asset = String(row.asset ?? '');
    if (!symbolMatchesTarget(spec, asset)) continue;
    const obs = (row.observed_evidence as Record<string, unknown> | undefined) ?? {};
    const ts = Math.floor(num(row.graded_ts || row.issued_ts, 0));
    const px = num(obs.observed_price || row.entry_price, 0);
    if (ts > 0 && px > 0) {
      markers.push({
        id: String(row.prediction_id ?? `v5w-${ts}`),
        time: ts,
        price: px,
        target: asset,
        predictedDirection: String(row.predicted_direction ?? 'UP'),
        hit: Boolean(row.hit),
        brier: typeof row.brier === 'number' ? row.brier : null,
        reward: null,
        source: 'VALIDATED_5W',
        reason: String(row.basis ?? ''),
      });
    }
  }

  const mergedShadowPrior = [
    ...(Array.isArray(shadowReport?.prior_verifications)
      ? (shadowReport.prior_verifications as Array<Record<string, unknown>>)
      : []),
    ...(Array.isArray(autonomousShadow?.prior_verifications)
      ? (autonomousShadow.prior_verifications as Array<Record<string, unknown>>)
      : []),
  ];
  const seenShadowIds = new Set<string>();
  for (const sv of mergedShadowPrior) {
    const id = String(sv.id ?? '');
    if (id && seenShadowIds.has(id)) continue;
    if (id) seenShadowIds.add(id);
    const sym = String(sv.symbol ?? '');
    if (!symbolMatchesTarget(spec, sym)) continue;
    const st = String(sv.status ?? '').toLowerCase();
    if (!st.includes('valid') && !st.includes('miss')) continue;
    const ts = Math.floor(num(sv.resolved_epoch || sv.opened_at_epoch, 0));
    const px = num(sv.observed_price || sv.current_price || sv.entry_price, 0);
    if (ts > 0 && px > 0) {
      markers.push({
        id: id || `sh-${ts}`,
        time: ts,
        price: px,
        target: sym,
        predictedDirection: String(sv.side ?? 'BUY'),
        hit: st.includes('valid') || Boolean(sv.validated),
        brier: null,
        reward: null,
        source: 'SHADOW_VERIFY',
        reason: String(sv.verification_reason ?? sv.status ?? ''),
      });
    }
  }

  // Build active live forecast overlay for this symbol from real Fluid-Wave + Temporal + Energy engines
  let forecast: FusionChartForecastOverlay | null = null;
  const fwSymbols =
    ((fluidWave?.crypto_cycle_highs_lows_and_markers as Record<string, unknown> | undefined)?.symbols as
      | Record<string, Record<string, unknown>>
      | undefined) ?? {};
  const cycleRow = spec.cycleKey ? fwSymbols[spec.cycleKey] : undefined;
  const fwTargets = Array.isArray(fluidWave?.calibrated_consensus_targets)
    ? (fluidWave.calibrated_consensus_targets as Array<Record<string, unknown>>)
    : [];
  const matchedFwTarget = fwTargets.find((t) => symbolMatchesTarget(spec, String(t.symbol ?? '')));

  const activePlans = (temporalLedger?.active_plans as Record<string, Record<string, unknown>> | undefined) ?? {};
  const matchedTemporal = Object.values(activePlans).find((p) =>
    symbolMatchesTarget(spec, String(p.ticker_symbol ?? p.pair ?? ''))
  );

  const fwSummary = (fluidWave?.summary as Record<string, unknown> | undefined) ?? {};
  const fwBias = typeof fwSummary.fluid_wave_future_bias === 'number' ? fwSummary.fluid_wave_future_bias : null;

  if (lastPrice > 0) {
    if (matchedFwTarget) {
      const side = String(matchedFwTarget.side ?? 'BUY').toUpperCase();
      const movePct = num(matchedFwTarget.expected_move_pct, 1.2);
      const signedPct = side === 'SELL' ? -Math.abs(movePct) : Math.abs(movePct);
      forecast = {
        direction: side === 'SELL' ? 'DOWN' : 'UP',
        probability: num(matchedFwTarget.calibrated_confidence, 0.58),
        entryPrice: lastPrice,
        targetPrice: Number((lastPrice * (1 + signedPct / 100)).toFixed(lastPrice >= 10 ? 2 : 5)),
        expectedMovePct: Number(signedPct.toFixed(2)),
        horizonLabel: '1h–4h Fluid-Wave',
        fluidWaveBias: fwBias,
        cycleHigh: cycleRow ? num(cycleRow.cycle_high, 0) || null : null,
        cycleLow: cycleRow ? num(cycleRow.cycle_low, 0) || null : null,
        waveState: cycleRow ? String(cycleRow.wave_state ?? '') : String(matchedFwTarget.wave_state ?? ''),
        positionInCycleRange: cycleRow ? num(cycleRow.position_in_cycle_range, 0) : null,
        basis: `Fluid-Wave Re=${num(fwSummary.crypto_reynolds, 0).toFixed(1)} · ${String(fwSummary.cymatic_pattern ?? '')} · Net Edge +${num(matchedFwTarget.expected_net_edge_pct, 0).toFixed(2)}%`,
      };
    } else if (matchedTemporal) {
      const side = String(matchedTemporal.side ?? 'BUY').toUpperCase();
      const movePct = num(matchedTemporal.target_move_pct, 0.4);
      const signedPct = side === 'SELL' ? -Math.abs(movePct) : Math.abs(movePct);
      forecast = {
        direction: side === 'SELL' ? 'DOWN' : 'UP',
        probability: num(matchedTemporal.probability ?? matchedTemporal.confidence, 0.65),
        entryPrice: lastPrice,
        targetPrice: Number((lastPrice * (1 + signedPct / 100)).toFixed(lastPrice >= 10 ? 2 : 5)),
        expectedMovePct: Number(signedPct.toFixed(2)),
        horizonLabel: `${num(matchedTemporal.eta_minutes, 10).toFixed(0)}m Temporal Plan`,
        fluidWaveBias: fwBias,
        cycleHigh: high24h,
        cycleLow: low24h,
        waveState: side === 'SELL' ? 'FALLING' : 'RISING',
        positionInCycleRange: null,
        basis: `Temporal Forecast Plan ${String(matchedTemporal.pair ?? spec.symbol)} · Prob ${(num(matchedTemporal.probability, 0.65) * 100).toFixed(1)}%`,
      };
    } else if (spec.symbol === 'BTC/USD') {
      const pUp = snap.btcHydro.signal.pUp20s;
      const pDown = snap.btcHydro.signal.pDown20s;
      const dir: 'UP' | 'DOWN' | 'NEUTRAL' = pUp > pDown + 0.03 ? 'UP' : pDown > pUp + 0.03 ? 'DOWN' : 'NEUTRAL';
      const movePct = dir === 'UP' ? 0.35 : dir === 'DOWN' ? -0.35 : 0;
      forecast = {
        direction: dir,
        probability: Math.max(pUp, pDown),
        entryPrice: lastPrice,
        targetPrice: Number((lastPrice * (1 + movePct / 100)).toFixed(2)),
        expectedMovePct: movePct,
        horizonLabel: '20s Hydro Scanner',
        fluidWaveBias: fwBias,
        cycleHigh: cycleRow ? num(cycleRow.cycle_high, 0) || high24h : high24h,
        cycleLow: cycleRow ? num(cycleRow.cycle_low, 0) || low24h : low24h,
        waveState: cycleRow ? String(cycleRow.wave_state ?? '') : dir,
        positionInCycleRange: cycleRow ? num(cycleRow.position_in_cycle_range, 0) : null,
        basis: `BTC Hydro 528Hz · Brier20s=${snap.btcHydro.signal.rollingBrier20s.toFixed(4)} · OBI=${snap.btcHydro.orderbookImbalance.toFixed(3)}`,
      };
    }
  }

  // Build Aureon TradingView Overlays (VPVR Volume Profile, φ Harmonic Bands, L2 Liquidity Walls, Timeline Event Pins & Organism Gate)
  const volumeProfile = computeVolumeProfile(candles, 24);
  const phiHarmonicLevels = computePhiHarmonicLevels(low24h, high24h, lastPrice);
  const liquidityWalls = extractLiquidityWalls(orderBook);

  // Match real Observer Collapse & Full-Cycle Underwriter records for this symbol
  const collapsesArr = Array.isArray(collapseSnap?.collapses)
    ? (collapseSnap.collapses as Array<Record<string, unknown>>)
    : [];
  const matchedCollapse = collapsesArr.find((c) => symbolMatchesTarget(spec, String(c.symbol ?? '')));
  const underwrittenArr = Array.isArray(underwriterSnap?.underwritten_full_cycle_candidates)
    ? (underwriterSnap.underwritten_full_cycle_candidates as Array<Record<string, unknown>>)
    : [];
  const matchedUnderwritten = underwrittenArr.find((u) => symbolMatchesTarget(spec, String(u.symbol ?? '')));

  // Build interactive TradingView x-axis Event Pins (News, Solar Kp, Whale Proofs, Observer Collapse)
  const timelineEvents: FusionTimelineEvent[] = [];
  const lastCandleTs = candles.length > 0 ? candles[candles.length - 1].time : Math.floor(Date.now() / 1000);
  const firstCandleTs = candles.length > 0 ? candles[0].time : lastCandleTs - 3600;

  // 1) Matched Whale Sonar behavioral proofs on this symbol
  for (const w of snap.portfolio.whaleSignals.slice(0, 12)) {
    if (!symbolMatchesTarget(spec, w.symbol)) continue;
    const wTs = Math.floor(Date.parse(w.executedAt || w.timestamp) / 1000) || lastCandleTs;
    timelineEvents.push({
      id: `wh-${w.id}`,
      time: Math.max(firstCandleTs, Math.min(lastCandleTs, wTs)),
      category: 'WHALE',
      severity: w.side === 'BUY' ? 'BULL' : 'BEAR',
      label: `WHALE ${w.side} $${Math.round(w.impactUsd).toLocaleString()}`,
      detail: `${w.venue} ${w.pair} · ${w.pattern} (${w.firm}, ${(w.confidence * 100).toFixed(0)}% behavioral conf)`,
    });
  }

  // 2) Observer Wave-Function Collapse Pin
  if (matchedCollapse) {
    const cAct = String(matchedCollapse.action ?? 'NEUTRAL');
    const cTs = Math.floor(num(collapseSnap?.updated_at, lastCandleTs));
    timelineEvents.push({
      id: `col-${spec.symbol}`,
      time: Math.max(firstCandleTs, Math.min(lastCandleTs, cTs)),
      category: 'COLLAPSE',
      severity: cAct.includes('BUY') ? 'BULL' : cAct.includes('SELL') ? 'BEAR' : 'INFO',
      label: `COLLAPSE: ${cAct}`,
      detail: `Coherence ${(num(matchedCollapse.field_coherence, 0) * 100).toFixed(1)}% · Wave Agreement ${(num(matchedCollapse.wave_agreement, 0) * 100).toFixed(0)}% · ${String(matchedCollapse.microstructure_archetype ?? '')}`,
    });
  }

  // 3) NOAA Space Weather Kp Pin
  const swReading = (spaceWeatherSnap?.reading as Record<string, unknown> | undefined) ?? {};
  const kpIndex = num(swReading.kp_index, 0);
  if (swReading.time_tag || spaceWeatherSnap?.timestamp) {
    const swTs = Math.floor(Date.parse(String(spaceWeatherSnap?.timestamp ?? '')) / 1000) || lastCandleTs;
    timelineEvents.push({
      id: `solar-kp-${swTs}`,
      time: Math.max(firstCandleTs, Math.min(lastCandleTs, swTs)),
      category: 'SOLAR',
      severity: kpIndex >= 5 ? 'BEAR' : 'INFO',
      label: `NOAA Kp=${kpIndex.toFixed(1)}`,
      detail: `Space Weather (${String(swReading.source ?? 'noaa_swpc')}) · ${kpIndex >= 5 ? 'Geomagnetic Storm Volatility Alert' : 'Quiet Geomagnetic Harmonic Band'}`,
    });
  }

  // 4) Top Macro / Geopolitical News Pin
  const topHeadlines = Array.isArray(newsSnap?.top_headlines) ? (newsSnap.top_headlines as string[]) : [];
  if (topHeadlines.length > 0) {
    const nTs = Math.floor(Date.parse(String(newsSnap?.fetched_at ?? '')) / 1000) || lastCandleTs;
    const sent = num(newsSnap?.sentiment, 0);
    timelineEvents.push({
      id: `news-${nTs}`,
      time: Math.max(firstCandleTs, Math.min(lastCandleTs, nTs)),
      category: 'NEWS',
      severity: sent > 0.08 ? 'BULL' : sent < -0.08 ? 'BEAR' : 'INFO',
      label: `MACRO (${String(newsSnap?.risk_level ?? 'MODERATE')})`,
      detail: topHeadlines[0].slice(0, 140),
    });
  }

  // Compute Aureon Symbol Signal Gate & Multi-Timeframe Technical + Harmonic Confluence
  const vetoClear = !Boolean(vetoSnap?.hard_veto_active);
  const seerScore = num(seerSnap?.unified_score, 0.5);
  const lyraFreqHz = num(lyraSnap?.emotional_frequency, 432);
  const newsSentiment = num(newsSnap?.sentiment, 0);
  const botActivityIndex = num(botRadarSnap?.aggregate_bot_activity_index, 0);
  const manipulationRisk = num(botRadarSnap?.aggregate_manipulation_risk, 0);

  const trendBull = ema9Last !== null && ema21Last !== null ? ema9Last > ema21Last : changePct >= 0;
  const macdBull = (macdVals.hist ?? 0) >= 0;
  const vwapBull = vwapLast !== null ? lastPrice >= vwapLast : changePct >= 0;
  const rsiBias: 'BULL' | 'BEAR' | 'NEUTRAL' =
    rsi14Last === null ? 'NEUTRAL' : rsi14Last >= 54 ? 'BULL' : rsi14Last <= 46 ? 'BEAR' : 'NEUTRAL';
  const waveBias: 'BULL' | 'BEAR' | 'NEUTRAL' =
    forecast?.direction === 'UP' ? 'BULL' : forecast?.direction === 'DOWN' ? 'BEAR' : 'NEUTRAL';
  const collapseAct = matchedCollapse ? String(matchedCollapse.action ?? '') : null;
  const collapseBias: 'BULL' | 'BEAR' | 'NEUTRAL' = collapseAct?.includes('BUY')
    ? 'BULL'
    : collapseAct?.includes('SELL')
      ? 'BEAR'
      : 'NEUTRAL';

  let gateScore = 0;
  gateScore += trendBull ? 22 : -22;
  gateScore += macdBull ? 18 : -18;
  gateScore += vwapBull ? 12 : -12;
  gateScore += rsiBias === 'BULL' ? 10 : rsiBias === 'BEAR' ? -10 : 0;
  gateScore += waveBias === 'BULL' ? 20 : waveBias === 'BEAR' ? -20 : 0;
  gateScore += collapseBias === 'BULL' ? 18 : collapseBias === 'BEAR' ? -18 : 0;
  if (!vetoClear) gateScore = Math.min(gateScore, -20);
  gateScore = Math.max(-100, Math.min(100, Math.round(gateScore)));

  const overallBias: FusionSymbolSignalGate['overallBias'] =
    gateScore >= 50
      ? 'STRONG_BUY'
      : gateScore >= 18
        ? 'BUY'
        : gateScore <= -50
          ? 'STRONG_SELL'
          : gateScore <= -18
            ? 'SELL'
            : 'NEUTRAL';

  const symbolSignalGate: FusionSymbolSignalGate = {
    overallBias,
    score: gateScore,
    seerGrade: String(seerSnap?.grade ?? 'OBSERVING'),
    seerScore: Number(seerScore.toFixed(3)),
    seerAction: String(seerSnap?.action ?? 'HOLD'),
    lyraGrade: String(lyraSnap?.grade ?? 'OBSERVING'),
    lyraFreqHz: Number(lyraFreqHz.toFixed(1)),
    lyraZone: String(lyraSnap?.emotional_zone ?? 'BALANCED'),
    vetoClear,
    vetoReason: String(vetoSnap?.hard_veto_reason ?? 'veto_clear'),
    collapseAction: collapseAct,
    collapseCoherence: matchedCollapse ? Number((num(matchedCollapse.field_coherence, 0) * 100).toFixed(1)) : null,
    underwriterApproved: matchedUnderwritten ? Boolean(matchedUnderwritten.underwritten_approved) : null,
    fullCycleFrictionBps: matchedUnderwritten
      ? Number(num(matchedUnderwritten.full_cycle_friction_bps, defaultVenueFrictionBps(spec.venue)).toFixed(1))
      : defaultVenueFrictionBps(spec.venue),
    netEvBps: matchedUnderwritten ? Number(num(matchedUnderwritten.underwritten_ev_net_bps, 0).toFixed(1)) : null,
    pFullCyclePct: matchedUnderwritten ? Number((num(matchedUnderwritten.p_full_cycle, 0) * 100).toFixed(1)) : null,
    enigmaGrade: matchedUnderwritten ? String(matchedUnderwritten.enigma_grade ?? '') : null,
    dominantEmotion: String(emotionSnap?.dominant_emotion ?? 'awe'),
    emotionalFreqHz: Number(num(emotionSnap?.blended_emotional_frequency_hz, 432).toFixed(1)),
    boldnessMultiplier: Number(num(emotionSnap?.boldness_sizing_multiplier, 1.0).toFixed(3)),
    botActivityIndex: Number((botActivityIndex * 100).toFixed(1)),
    manipulationRisk: Number((manipulationRisk * 100).toFixed(1)),
    kpIndex: Number(kpIndex.toFixed(1)),
    newsSentiment: Number(newsSentiment.toFixed(3)),
    newsRiskLevel: String(newsSnap?.risk_level ?? 'MODERATE'),
    multiTfConfluence: [
      {
        label: 'EMA 9/21 Trend',
        bias: trendBull ? 'BULL' : 'BEAR',
        detail: ema9Last && ema21Last ? (trendBull ? 'EMA9 > EMA21' : 'EMA9 < EMA21') : 'Live',
      },
      {
        label: 'RSI / MACD',
        bias: macdBull && rsiBias !== 'BEAR' ? 'BULL' : !macdBull && rsiBias !== 'BULL' ? 'BEAR' : 'NEUTRAL',
        detail: `RSI ${rsi14Last !== null ? rsi14Last.toFixed(0) : '—'} · Hist ${(macdVals.hist ?? 0) >= 0 ? '+' : ''}${(macdVals.hist ?? 0).toFixed(2)}`,
      },
      {
        label: 'VWAP / Flow',
        bias: vwapBull ? 'BULL' : 'BEAR',
        detail: vwapLast ? (vwapBull ? 'Above VWAP' : 'Below VWAP') : 'Spot Flow',
      },
      {
        label: 'Fluid-Wave / Seer',
        bias: waveBias !== 'NEUTRAL' ? waveBias : collapseBias,
        detail: forecast?.waveState || String(seerSnap?.grade ?? 'OBSERVING'),
      },
    ],
  };

  const effectiveFrictionBps = matchedUnderwritten
    ? Number(num(matchedUnderwritten.full_cycle_friction_bps, defaultVenueFrictionBps(spec.venue)).toFixed(1))
    : defaultVenueFrictionBps(spec.venue);
  const strategyBacktests = runBarByBarStrategyBacktests(candles, effectiveFrictionBps);

  return {
    ok: true,
    symbol: spec.symbol,
    venue: spec.venue,
    assetClass: spec.assetClass,
    interval,
    source: candleResult.source,
    updatedAt: new Date().toISOString(),
    candles,
    stats: {
      lastPrice,
      changePct,
      high24h,
      low24h,
      volume,
      ema9Last,
      ema21Last,
      vwapLast,
      rsi14Last,
      macdLast: macdVals.macd,
      macdSignalLast: macdVals.signal,
      macdHistLast: macdVals.hist,
      bbUpperLast: bbVals.upper,
      bbMidLast: bbVals.mid,
      bbLowerLast: bbVals.lower,
    },
    orderBook,
    recentTrades: tapeResult.trades,
    tradesSource: tapeResult.source,
    markers: markers.slice(-30),
    forecast,
    aureonOverlays: {
      phiHarmonicLevels,
      volumeProfile,
      liquidityWalls,
      timelineEvents: timelineEvents.slice(0, 12),
      symbolSignalGate,
      strategyBacktests,
    },
  };
}

export async function getFusionTradingConsolePayload(
  rootDir: string,
  snap: OrganismSnapshot
): Promise<Record<string, unknown>> {
  const runtimeDir = process.env.AUREON_RUNTIME_DIR || path.join(rootDir, 'runtime');
  const [
    runtimeStatus,
    liveMirror,
    krakenSpotPos,
    shadowReport,
    autonomousShadow,
    capitalShadow,
    energyPred,
    validatedPred,
    temporalLedger,
    fluidWave,
    wsCache,
    underwriter,
    orderIntentsFile,
    orderLifecycleFile,
    signalFabricFile,
    leapfrogSwapFile,
    seerSnap,
    lyraSnap,
    vetoSnap,
    warBandSnap,
    collapseSnap,
    emotionSnap,
    botRadarSnap,
    spaceWeatherSnap,
    newsSnap,
    temporalGoalSnap,
    probBacktestSnap,
    parallelUnitySnap,
    categoryCorrSnap,
    crossAssetMapSnap,
    solarCmeSnap,
    hncCoreSnap,
    quackersSnap,
    legacyTandemSnap,
    energyPlaybookSnap,
  ] = await Promise.all([
    readSafeJson(path.join(rootDir, 'state', 'unified_runtime_status.json')),
    readSafeJson(path.join(runtimeDir, 'live_telemetry.json')),
    readSafeJson(path.join(rootDir, 'state', 'kraken_spot_fast_profit_positions.json')),
    readSafeJson(path.join(rootDir, 'state', 'unified_shadow_trade_report.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_autonomous_shadow_ledger.json')),
    readSafeJson(path.join(rootDir, 'state', 'capital_shadow_state.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_global_energy_prediction_engine.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_validated_prediction_ledger.json')),
    readSafeJson(path.join(rootDir, 'state', 'temporal_trade_forecast_ledger.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_fluid_wave_cycle_forensics.json')),
    readSafeJson(path.join(rootDir, 'ws_cache', 'ws_prices.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_full_cycle_leapfrog_underwriter.json')),
    readSafeJson(path.join(rootDir, 'state', 'unified_exchange_order_intents.json')),
    readSafeJson(path.join(rootDir, 'state', 'unified_order_lifecycle_latest.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_live_trade_signal_fabric_latest.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_leapfrog_swap_history.json')),
    readSafeJson(path.join(rootDir, 'state', 'seer_vision_snapshot.json')),
    readSafeJson(path.join(rootDir, 'state', 'lyra_resonance_snapshot.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_veto_consensus_state.json')),
    readSafeJson(path.join(rootDir, 'state', 'war_band_tactical_intel.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_observer_collapse_matrix.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_emotional_cognitive_state.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_microstructure_bot_radar.json')),
    readSafeJson(path.join(rootDir, 'state', 'sero_space_weather.json')),
    readSafeJson(path.join(rootDir, 'state', 'world_news_signal.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_temporal_now_goal_eta.json')),
    readSafeJson(path.join(rootDir, 'state', 'unified_probability_backtest.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_parallel_strategy_unity.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_category_correlation_matrix.json')),
    readSafeJson(path.join(rootDir, 'state', 'cross_asset_global_energy_map.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_solar_cme_harmonic_calibration.json')),
    readSafeJson(path.join(rootDir, 'state', 'hnc_core_state.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_quantum_quackers_mesh.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_legacy_payloads_tandem.json')),
    readSafeJson(path.join(rootDir, 'state', 'aureon_exchange_energy_playbook.json')),
  ]);
  const effectiveShadowReport = shadowReport ?? autonomousShadow;

  const collapsesList = Array.isArray(collapseSnap?.collapses)
    ? (collapseSnap.collapses as Array<Record<string, unknown>>)
    : [];
  const underwrittenAll = Array.isArray(underwriter?.underwritten_full_cycle_candidates)
    ? (underwriter.underwritten_full_cycle_candidates as Array<Record<string, unknown>>)
    : [];

  // 1. Build 18-market multi-venue watchlist enriched with real prices + Fluid-Wave cycle markers
  const wsPrices = (wsCache?.prices as Record<string, number> | undefined) ?? {};
  const wsTickerCache = (wsCache?.ticker_cache as Record<string, Record<string, unknown>> | undefined) ?? {};
  const fwSymbols =
    ((fluidWave?.crypto_cycle_highs_lows_and_markers as Record<string, unknown> | undefined)?.symbols as
      | Record<string, Record<string, unknown>>
      | undefined) ?? {};

  const watchlist = FUSION_MARKET_CATALOG.map((spec) => {
    const snapTk = snap.portfolio.tickers.find(
      (t) => t.symbol.toUpperCase() === spec.symbol.toUpperCase()
    );
    const wsKey = spec.binanceSymbol ? `binance:${spec.binanceSymbol}` : '';
    const wsRow = wsKey ? wsTickerCache[wsKey] : undefined;
    const price =
      (snapTk && snapTk.price > 0 ? snapTk.price : 0) ||
      num(wsRow?.price, 0) ||
      (spec.wsCacheKey ? num(wsPrices[spec.wsCacheKey], 0) : 0);
    const change24hPct =
      snapTk && snapTk.price > 0 ? snapTk.change24hPct : num(wsRow?.change24h, 0);
    const spreadBps = snapTk?.spreadBps ?? 1.8;
    const cycleRow = spec.cycleKey ? fwSymbols[spec.cycleKey] : undefined;
    const matchedCol = collapsesList.find((c) => symbolMatchesTarget(spec, String(c.symbol ?? '')));
    const matchedUw = underwrittenAll.find((u) => symbolMatchesTarget(spec, String(u.symbol ?? '')));
    return {
      symbol: spec.symbol,
      displayName: spec.displayName,
      venue: spec.venue,
      assetClass: spec.assetClass,
      price,
      change24hPct: Number(change24hPct.toFixed(2)),
      spreadBps,
      waveState: cycleRow ? String(cycleRow.wave_state ?? '') : null,
      cyclePosPct: cycleRow ? Number((num(cycleRow.position_in_cycle_range, 0) * 100).toFixed(1)) : null,
      drawdownPct: cycleRow ? Number(num(cycleRow.drawdown_from_high_pct, 0).toFixed(2)) : null,
      collapseAction: matchedCol ? String(matchedCol.action ?? '') : null,
      underwrittenApproved: matchedUw ? Boolean(matchedUw.underwritten_approved) : null,
      netEvBps: matchedUw ? Number(num(matchedUw.underwritten_ev_net_bps, 0).toFixed(1)) : null,
      enigmaGrade: matchedUw ? String(matchedUw.enigma_grade ?? '') : null,
    };
  });

  // 2. Build Real Live Open Trades & Balances across Capital, Kraken, Alpaca, Binance
  const combined = (runtimeStatus?.combined as Record<string, unknown> | undefined) ?? {};
  const mirrorPortfolio = (liveMirror?.portfolio_summary as Record<string, unknown> | undefined) ?? {};
  const liveOpenTrades: Array<Record<string, unknown>> = [];
  const seenTradeKeys = new Set<string>();

  // From OrganismSnapshot positions (live broker mirror + active paper)
  for (const pos of snap.portfolio.positions) {
    const isLive = pos.id.startsWith('live-');
    const key = `${pos.exchange}:${pos.symbol}:${pos.side}`;
    if (isLive) {
      seenTradeKeys.add(key);
      liveOpenTrades.push({
        id: pos.id,
        venue: pos.exchange,
        symbol: pos.symbol,
        side: pos.side,
        qty: pos.qty,
        entryPrice: pos.entryPrice,
        currentPrice: pos.currentPrice,
        notionalUsd: Number((pos.currentPrice * pos.qty).toFixed(2)),
        pnlUsd: pos.pnlUsd,
        pnlPct: pos.pnlPct,
        source: 'LIVE_BROKER_MIRROR',
        openedAt: pos.openedAt,
      });
    }
  }

  // From Kraken Spot Fast-Profit inventory positions
  const krakenOpen = Array.isArray(krakenSpotPos?.open_positions)
    ? (krakenSpotPos.open_positions as Array<Record<string, unknown>>)
    : [];
  for (const kp of krakenOpen) {
    const sym = String(kp.symbol ?? '');
    const key = `Kraken:${sym}:LONG`;
    if (seenTradeKeys.has(key)) continue;
    seenTradeKeys.add(key);
    const qty = num(kp.quantity, 0);
    const entry = num(kp.entry_price, 0);
    const base = String(kp.base_asset ?? '').toUpperCase();
    const mark = num(kp.current_price, 0) || num(wsPrices[base], 0) || entry;
    const entryVal = num(kp.entry_value_usd, entry * qty);
    const curVal = mark * qty;
    const pnlUsd = Number((curVal - entryVal).toFixed(4));
    const pnlPct = entryVal > 0 ? Number((((curVal - entryVal) / entryVal) * 100).toFixed(2)) : 0;
    liveOpenTrades.push({
      id: String(kp.id ?? `kraken-${sym}`),
      venue: 'Kraken',
      symbol: sym,
      side: 'LONG',
      qty,
      entryPrice: entry,
      currentPrice: mark,
      notionalUsd: Number(curVal.toFixed(2)),
      pnlUsd,
      pnlPct,
      entryFeeUsd: num(kp.entry_fee_usd, 0),
      source: 'KRAKEN_SPOT_INVENTORY',
      openedAt: String(kp.opened_at ?? ''),
    });
  }

  // Paper positions held in OrganismSnapshot
  const paperPositions = snap.portfolio.positions
    .filter((p) => !p.id.startsWith('live-'))
    .map((p) => ({
      id: p.id,
      venue: p.exchange,
      symbol: p.symbol,
      side: p.side,
      qty: p.qty,
      entryPrice: p.entryPrice,
      currentPrice: p.currentPrice,
      notionalUsd: Number((p.currentPrice * p.qty).toFixed(2)),
      pnlUsd: p.pnlUsd,
      pnlPct: p.pnlPct,
      openedAt: p.openedAt,
    }));

  // 3. Open Shadow Trades & Prior Shadow Verifications (Right vs Wrong)
  const rawShadows = Array.isArray(effectiveShadowReport?.shadows)
    ? (effectiveShadowReport.shadows as Array<Record<string, unknown>>)
    : [];
  const rawActiveShadows = Array.isArray(effectiveShadowReport?.active_shadows)
    ? (effectiveShadowReport.active_shadows as Array<Record<string, unknown>>)
    : [];
  const rawPriorShadows = [
    ...(Array.isArray(effectiveShadowReport?.prior_verifications)
      ? (effectiveShadowReport.prior_verifications as Array<Record<string, unknown>>)
      : []),
    ...(Array.isArray(autonomousShadow?.prior_verifications)
      ? (autonomousShadow.prior_verifications as Array<Record<string, unknown>>)
      : []),
  ];
  const capShadows = Array.isArray(capitalShadow?.shadows)
    ? (capitalShadow.shadows as Array<Record<string, unknown>>)
    : [];

  const openShadows: Array<Record<string, unknown>> = [];
  const seenShadowIds = new Set<string>();
  for (const s of [...rawActiveShadows, ...rawShadows]) {
    const id = String(s.id ?? s.route_signature ?? '');
    if (!id || seenShadowIds.has(id)) continue;
    seenShadowIds.add(id);
    const fmp = (s.fast_money_profile as Record<string, unknown> | undefined) ?? {};
    openShadows.push({
      id,
      venue: String(s.venue ?? '').toUpperCase(),
      marketType: String(s.market_type ?? 'spot'),
      symbol: String(s.symbol ?? s.route_symbol ?? ''),
      side: String(s.side ?? 'BUY'),
      status: String(s.status ?? 'shadow_opened'),
      confidence: num(s.confidence, 0),
      profitVelocityScore: num(s.profit_velocity_score, 0),
      fastMoneyScore: num(s.fast_money_score, 0),
      volatilityPct: num(fmp.volatility_pct, 0),
      momentumTier: String(fmp.momentum_tier ?? ''),
      entryPrice: num(s.entry_price, 0),
      targetPrice: num(s.target_price, 0),
      openedAt: String(s.generated_at ?? ''),
      expectedByEpoch: num(s.expected_by_epoch, 0),
    });
  }
  for (const cs of capShadows) {
    openShadows.push({
      id: `cap-shadow-${String(cs.symbol ?? 'CFD')}`,
      venue: 'CAPITAL',
      marketType: String(cs.asset_class ?? 'cfd'),
      symbol: String(cs.symbol ?? ''),
      side: String(cs.direction ?? 'BUY'),
      status: cs.validated ? 'shadow_validated' : 'shadow_active',
      confidence: Number(Math.min(1, num(cs.shadow_utility_score, 0.7)).toFixed(3)),
      profitVelocityScore: num(cs.shadow_utility_score, 0),
      fastMoneyScore: num(cs.score, 0),
      volatilityPct: num(cs.target_move_pct, 0),
      momentumTier: cs.deadman_ready ? 'deadman_ready' : 'monitoring',
      entryPrice: num(cs.entry_price, 0),
      targetPrice: num(cs.entry_price, 0) * (1 + num(cs.target_move_pct, 0.02) / 100),
      expectedNetProfit: num(cs.expected_net_profit, 0),
      openedAt: String(capitalShadow?.updated_at ?? ''),
      expectedByEpoch: 0,
    });
  }

  const shadowVerifications = rawPriorShadows.slice(0, 25).map((v) => {
    const st = String(v.status ?? '').toLowerCase();
    const isRight = st.includes('valid') || st.includes('hit') || st.includes('pass') || Boolean(v.validated);
    const isWrong = st.includes('miss') || st.includes('fail') || st.includes('expired');
    return {
      id: String(v.id ?? ''),
      venue: String(v.venue ?? '').toUpperCase(),
      symbol: String(v.symbol ?? v.route_symbol ?? ''),
      side: String(v.side ?? 'BUY'),
      status: String(v.status ?? ''),
      verdict: isRight ? 'RIGHT' : isWrong ? 'WRONG' : 'PENDING',
      confidence: num(v.confidence, 0),
      profitVelocityScore: num(v.profit_velocity_score, 0),
      openedAt: String(v.generated_at ?? ''),
      reason: String(v.verification_reason ?? v.reason ?? v.status ?? ''),
    };
  });

  // 4. Unified Prediction System Forensics — Right vs Wrong + Active Forecasts
  const epSummary = (energyPred?.summary as Record<string, unknown> | undefined) ?? {};
  const epSelfReward = (energyPred?.self_reward_system as Record<string, unknown> | undefined) ?? {};
  const epCog = (energyPred?.cognitive_self_understanding as Record<string, unknown> | undefined) ?? {};

  interface UnifiedGradedRow {
    id: string;
    system: 'ENERGY_ENGINE' | 'VALIDATED_5W' | 'TEMPORAL_PLAN' | 'SHADOW_ENGINE';
    domain: string;
    target: string;
    predictedDirection: string;
    probability: number;
    entryValue: number | null;
    observedValue: number | null;
    deltaPct: number | null;
    hit: boolean;
    brier: number | null;
    reward: number | null;
    failureMode: string;
    horizonLabel: string;
    gradedAt: string;
    explanation: string;
  }

  const gradedLedger: UnifiedGradedRow[] = [];

  const epGraded = Array.isArray(energyPred?.recent_graded_energy_forecasts)
    ? (energyPred.recent_graded_energy_forecasts as Array<Record<string, unknown>>)
    : [];
  for (const row of epGraded) {
    const hit = Boolean(row.hit);
    const fm = String(row.failure_mode ?? 'NONE');
    const basis = String(row.basis ?? '');
    gradedLedger.push({
      id: String(row.id ?? ''),
      system: 'ENERGY_ENGINE',
      domain: String(row.domain ?? 'energy_flow'),
      target: String(row.target ?? ''),
      predictedDirection: String(row.predicted_direction ?? ''),
      probability: num(row.predicted_prob, 0.5),
      entryValue: typeof row.entry_value === 'number' ? row.entry_value : null,
      observedValue: typeof row.observed_value === 'number' ? row.observed_value : null,
      deltaPct: typeof row.delta_value === 'number' ? Number(row.delta_value.toFixed(4)) : null,
      hit,
      brier: typeof row.brier === 'number' ? Number(row.brier.toFixed(4)) : null,
      reward: typeof row.reward === 'number' ? Number(row.reward.toFixed(4)) : null,
      failureMode: fm,
      horizonLabel: String(row.horizon_label ?? `${Math.round(num(row.horizon_sec, 300) / 60)}m`),
      gradedAt: String(row.graded_iso ?? ''),
      explanation: hit
        ? `RIGHT — Realized direction matched (${basis})`
        : `WRONG (${fm}) — ${basis}`,
    });
  }

  const v5wGraded = Array.isArray(validatedPred?.recent_graded)
    ? (validatedPred.recent_graded as Array<Record<string, unknown>>)
    : [];
  for (const row of v5wGraded) {
    const hit = Boolean(row.hit);
    const obs = (row.observed_evidence as Record<string, unknown> | undefined) ?? {};
    const target = String(row.asset ?? row.hypothesis_id ?? '');
    const ret = typeof obs.realized_return_pct === 'number' ? obs.realized_return_pct : null;
    gradedLedger.push({
      id: String(row.prediction_id ?? ''),
      system: 'VALIDATED_5W',
      domain: String(row.prediction_type ?? '5w_reasoning'),
      target,
      predictedDirection: String(row.predicted_direction ?? 'EVENT'),
      probability: num(row.predicted_probability, 0.5),
      entryValue: typeof row.entry_price === 'number' ? row.entry_price : null,
      observedValue: typeof obs.observed_price === 'number' ? obs.observed_price : null,
      deltaPct: ret !== null ? Number(ret.toFixed(4)) : null,
      hit,
      brier: typeof row.brier === 'number' ? Number(row.brier.toFixed(4)) : null,
      reward: typeof row.brier === 'number' ? Number((0.25 - row.brier).toFixed(4)) : null,
      failureMode: hit ? 'NONE' : 'PRECURSOR_OR_DIRECTION_MISS',
      horizonLabel: `${Math.round(num(row.horizon_sec, 900) / 60)}m`,
      gradedAt: String(row.graded_at ?? ''),
      explanation: hit
        ? `RIGHT — Confirmed ${String(row.basis ?? row.predicted_news_or_event ?? '')}`
        : `WRONG — Missed expected move/headline (${String(row.predicted_news_or_event ?? row.basis ?? '')})`,
    });
  }

  const tempVerified = Array.isArray(temporalLedger?.verified_history)
    ? (temporalLedger.verified_history as Array<Record<string, unknown>>)
    : [];
  for (const row of tempVerified.slice(-15).reverse()) {
    const st = String(row.status ?? '');
    const hit = st.includes('hit') || st.includes('target') || st.includes('win');
    gradedLedger.push({
      id: String(row.plan_id ?? ''),
      system: 'TEMPORAL_PLAN',
      domain: 'temporal_eta',
      target: String(row.route ?? ''),
      predictedDirection: String(row.side ?? 'BUY'),
      probability: 0.65,
      entryValue: null,
      observedValue: null,
      deltaPct: Number((num(row.price_progress, 0) * 100).toFixed(1)),
      hit,
      brier: null,
      reward: null,
      failureMode: hit ? 'NONE' : st.toUpperCase() || 'MISSED_ETA',
      horizonLabel: `${Math.round(num(row.eta_seconds, 600) / 60)}m ETA`,
      gradedAt: String(row.resolved_at ?? ''),
      explanation: hit
        ? `RIGHT — Reached target within ${Math.round(num(row.elapsed_seconds, 0))}s`
        : `WRONG (${st}) — Reached ${(num(row.price_progress, 0) * 100).toFixed(1)}% of target move before ETA expired`,
    });
  }

  for (const sv of rawPriorShadows.slice(0, 15)) {
    const st = String(sv.status ?? '').toLowerCase();
    if (!st.includes('valid') && !st.includes('miss')) continue;
    const hit = st.includes('valid') || Boolean(sv.validated);
    gradedLedger.push({
      id: String(sv.id ?? ''),
      system: 'SHADOW_ENGINE',
      domain: `${String(sv.venue ?? 'venue')}:${String(sv.market_type ?? 'spot')}`,
      target: String(sv.symbol ?? ''),
      predictedDirection: String(sv.side ?? 'BUY'),
      probability: num(sv.confidence, 0.58),
      entryValue: typeof sv.entry_price === 'number' ? sv.entry_price : null,
      observedValue: typeof sv.observed_price === 'number' ? sv.observed_price : null,
      deltaPct:
        typeof sv.realized_signed_move_pct === 'number'
          ? Number(sv.realized_signed_move_pct.toFixed(4))
          : null,
      hit,
      brier: null,
      reward: null,
      failureMode: hit ? 'NONE' : 'SHADOW_TARGET_NOT_REACHED',
      horizonLabel: '90s Shadow',
      gradedAt: String(sv.resolved_at ?? sv.generated_at ?? ''),
      explanation: String(sv.verification_reason ?? sv.status ?? ''),
    });
  }

  // Active Pending Forecasts across all 3 engines
  const activeForecasts: Array<Record<string, unknown>> = [];
  const epActive = Array.isArray(energyPred?.active_forecasts_sample)
    ? (energyPred.active_forecasts_sample as Array<Record<string, unknown>>)
    : [];
  for (const f of epActive.slice(0, 16)) {
    activeForecasts.push({
      id: String(f.id ?? ''),
      system: 'ENERGY_ENGINE',
      target: String(f.target ?? ''),
      domain: String(f.domain ?? ''),
      direction: String(f.predicted_direction ?? ''),
      probability: num(f.predicted_prob, 0.5),
      horizonLabel: String(f.horizon_label ?? '5m'),
      entryValue: typeof f.entry_value === 'number' ? f.entry_value : null,
      issuedAt: String(f.issued_iso ?? ''),
      basis: String(f.basis ?? ''),
    });
  }

  const tempActive = (temporalLedger?.active_plans as Record<string, Record<string, unknown>> | undefined) ?? {};
  for (const plan of Object.values(tempActive)) {
    activeForecasts.push({
      id: String(plan.plan_id ?? ''),
      system: 'TEMPORAL_PLAN',
      target: String(plan.pair ?? plan.ticker_symbol ?? ''),
      domain: 'trade_eta_plan',
      direction: String(plan.side ?? 'BUY'),
      probability: num(plan.probability ?? plan.confidence, 0.65),
      horizonLabel: `${num(plan.eta_minutes, 10).toFixed(0)}m ETA`,
      entryValue: num(plan.entry_price, 0),
      targetValue: num(plan.target_price, 0),
      expectedMovePct: num(plan.target_move_pct, 0),
      issuedAt: String(((plan.opened_at as Record<string, unknown> | undefined)?.iso) ?? ''),
      basis: `Required +${num(plan.required_move_pct, 0).toFixed(2)}% · Profit target $${num(plan.profit_target_usd, 0).toFixed(3)}`,
    });
  }

  const v5wPending = Array.isArray(validatedPred?.pending)
    ? (validatedPred.pending as Array<Record<string, unknown>>)
    : [];
  for (const p of v5wPending.slice(0, 10)) {
    activeForecasts.push({
      id: String(p.prediction_id ?? ''),
      system: 'VALIDATED_5W',
      target: String(p.asset ?? p.hypothesis_id ?? ''),
      domain: String(p.prediction_type ?? '5w_precursor'),
      direction: String(p.predicted_direction ?? 'EVENT'),
      probability: num(p.predicted_probability, 0.5),
      horizonLabel: `${Math.round(num(p.horizon_sec, 1800) / 60)}m`,
      entryValue: typeof p.entry_price === 'number' ? p.entry_price : null,
      issuedAt: String(p.issued_at ?? ''),
      basis: String(p.predicted_news_or_event ?? p.basis ?? ''),
    });
  }

  // Right vs Wrong statistics
  const sampleRight = gradedLedger.filter((r) => r.hit).length;
  const sampleWrong = gradedLedger.filter((r) => !r.hit).length;
  const failureModeCounts: Record<string, number> = {};
  for (const r of gradedLedger) {
    if (!r.hit) {
      const key = r.failureMode || 'DIRECTION_MISS';
      failureModeCounts[key] = (failureModeCounts[key] ?? 0) + 1;
    }
  }

  const actionVenues = ((runtimeStatus?.exchange_action_plan as Record<string, unknown> | undefined)?.venues as
    | Record<string, Record<string, unknown>>
    | undefined) ?? {};

  // Calibration curve bins & 12-domain bucket posteriors
  const calParams = (energyPred?.calibration_params as Record<string, unknown> | undefined) ?? {};
  const pavaBins = Array.isArray(calParams.pava_isotonic_bins)
    ? (calParams.pava_isotonic_bins as number[]).map((v) => Number(num(v, 0).toFixed(4)))
    : [];
  const rawBucketPosteriors = (calParams.bucket_posteriors as Record<string, Record<string, unknown>> | undefined) ?? {};
  const bucketPosteriors = Object.entries(rawBucketPosteriors)
    .map(([bucket, row]) => ({
      bucket,
      n: num(row.n, 0),
      hits: num(row.hits, 0),
      realizedHitRatePct: Number((num(row.realized_hit_rate, 0) * 100).toFixed(1)),
      directionHitRatePct: Number((num(row.direction_hit_rate, 0) * 100).toFixed(1)),
      bayesianPosteriorPct: Number((num(row.bayesian_posterior, 0) * 100).toFixed(1)),
      rawBrier: Number(num(row.raw_brier, 0.25).toFixed(4)),
      credibilityWeight: Number(num(row.credibility_weight, 1.0).toFixed(3)),
    }))
    .sort((a, b) => b.directionHitRatePct - a.directionHitRatePct);

  // Order Intents, Signal Fabric, Lifecycle & Full-Cycle Underwriter / Swaps
  const rawIntents = Array.isArray(orderIntentsFile?.intents)
    ? (orderIntentsFile.intents as Array<Record<string, unknown>>)
    : [];
  const rawLifecycleEvents = Array.isArray(orderLifecycleFile?.events)
    ? (orderLifecycleFile.events as Array<Record<string, unknown>>)
    : [];
  const sfSummary = (signalFabricFile?.summary as Record<string, unknown> | undefined) ?? {};
  const sfPhases = (signalFabricFile?.phase_counts as Record<string, number> | undefined) ?? {};
  const rawUnderwritten = Array.isArray(underwriter?.underwritten_full_cycle_candidates)
    ? (underwriter.underwritten_full_cycle_candidates as Array<Record<string, unknown>>)
    : [];
  const rawSwaps = Array.isArray(leapfrogSwapFile?.swaps)
    ? (leapfrogSwapFile.swaps as Array<Record<string, unknown>>)
    : [];
  const rawDirectives = Array.isArray(
    (underwriter?.leapfrog_enigma_swap_plan as Record<string, unknown> | undefined)?.directives
  )
    ? ((underwriter?.leapfrog_enigma_swap_plan as Record<string, unknown>).directives as Array<
        Record<string, unknown>
      >)
    : [];

  return {
    ok: true,
    timestamp_utc: new Date().toISOString(),
    public_read_only_mirror: process.env.AUREON_PUBLIC_READ_ONLY === '1',
    watchlist,
    balances: {
      capitalEquityGbp: num(mirrorPortfolio.capital_equity_gbp ?? combined.capital_equity_gbp, 0),
      alpacaEquityUsd: num(mirrorPortfolio.alpaca_equity_usd ?? combined.alpaca_equity, 0),
      krakenEquityUsd: num(combined.kraken_equity, 0),
      realized24hGbp: num(mirrorPortfolio.realized_24h_gbp, 0),
      combinedEquityUsd: snap.portfolio.totalEquityUsd,
      cashAvailableUsd: snap.portfolio.cashAvailableUsd,
      openUnrealizedPnlUsd: snap.portfolio.pnlTotalUsd,
      harvesterTreasuryUsd: snap.portfolio.harvesterTreasuryUsd,
    },
    liveOpenTrades,
    paperPositions,
    shadowTrading: {
      enabled: Boolean(effectiveShadowReport?.enabled ?? true),
      status: String(effectiveShadowReport?.status ?? 'shadow_reporting_active'),
      candidatesSeen: num(effectiveShadowReport?.candidates_seen, 0),
      shadowCount: num(effectiveShadowReport?.shadow_count, openShadows.length),
      shadowOpenedCount: num(effectiveShadowReport?.shadow_opened_count, 0),
      shadowHeldCount: num(effectiveShadowReport?.shadow_held_count, 0),
      activeShadowCount: num(effectiveShadowReport?.active_shadow_count, openShadows.length),
      validatedShadowCount:
        num(effectiveShadowReport?.validated_shadow_count, 0) ||
        num(autonomousShadow?.validated_shadow_count, 0),
      missedShadowCount:
        num(effectiveShadowReport?.missed_shadow_count, 0) ||
        num(autonomousShadow?.missed_shadow_count, 0),
      minConfidence: num(effectiveShadowReport?.min_confidence, 0.35),
      targetMovePct: num(effectiveShadowReport?.target_move_pct, 0.18),
      validationHorizonSec: num(effectiveShadowReport?.validation_horizon_sec, 90),
      selfMeasurement: effectiveShadowReport?.self_measurement ?? null,
      openShadows,
      priorVerifications: shadowVerifications,
    },
    predictions: {
      totalGradedTracked:
        num(epSummary.total_graded_predictions_tracked, 0) + snap.btcHydro.gradedCount || gradedLedger.length,
      unifiedProbabilityGraded: num(epSummary.unified_probability_graded, 0),
      validated5wGraded: num(epSummary.validated_5w_graded ?? validatedPred?.total_graded, 0),
      energyFlowGraded: num(epSummary.energy_flow_graded, 0),
      btcHydro20sGraded: snap.btcHydro.gradedCount,
      btcHydro20sBrier: Number(snap.btcHydro.signal.rollingBrier20s.toFixed(4)),
      btcHydro20sStatus: snap.btcHydro.validation.calibrationStatus,
      pendingCount: num(epSummary.energy_flow_pending, 0) + num(validatedPred?.pending_count, 0) + Object.keys(tempActive).length,
      recalibratedBrier: num(epSummary.recalibrated_brier_score, snap.btcHydro.signal.rollingBrier20s || 0.25),
      rawBrier: num(epSummary.raw_brier_score, 0.25),
      brierReductionPct: num(epSummary.brier_reduction_pct, 0),
      recalibratedEce: num(epSummary.recalibrated_ece, 0),
      cumulativeRewardScore: num(epSummary.cumulative_reward_score, 0),
      winStreak: num(epSummary.win_streak, 0),
      bestWinStreak: num(epSummary.best_win_streak, 0),
      validated5wHitRatePct: Number((num(validatedPred?.hit_rate, 0) * 100).toFixed(1)),
      sampleRightCount: sampleRight,
      sampleWrongCount: sampleWrong,
      sampleHitRatePct:
        sampleRight + sampleWrong > 0
          ? Number(((sampleRight / (sampleRight + sampleWrong)) * 100).toFixed(1))
          : 0,
      failureModeCounts,
      pavaIsotonicBins: pavaBins,
      bucketPosteriors,
      selfRewardSummary: epSelfReward,
      cognitiveSelfUnderstanding: epCog,
      gradedLedger: gradedLedger.slice(0, 75),
      activeForecasts: activeForecasts.slice(0, 32),
    },
    executionFabric: {
      signalFabric: {
        activeTraceCount: num(sfSummary.active_trace_count, 0),
        eventCount: num(sfSummary.event_count, 0),
        liveOrderSubmittedCount: num(sfSummary.live_order_submitted_count, 0),
        brokenTraceCount: num(sfSummary.broken_trace_count, 0),
        thoughtbusReceiving: Boolean(sfSummary.thoughtbus_receiving ?? true),
        myceliumReceiving: Boolean(sfSummary.mycelium_receiving ?? true),
        phaseCounts: sfPhases,
      },
      orderIntents: rawIntents.slice(0, 12).map((it) => ({
        id: String(it.id ?? ''),
        symbol: String(it.symbol ?? ''),
        side: String(it.side ?? 'BUY'),
        routeKey: String(it.route_key ?? ''),
        confidence: num(it.confidence, 0),
        profitVelocityScore: num(it.profit_velocity_score, 0),
        fastMoneyScore: num(it.fast_money_score, 0),
        generatedAt: String(it.generated_at ?? ''),
      })),
      lifecycleEvents: rawLifecycleEvents.slice(-16).reverse().map((ev) => ({
        eventId: String(ev.event_id ?? ''),
        eventType: String(ev.event_type ?? ''),
        venue: String(ev.venue ?? ''),
        marketType: String(ev.market_type ?? ''),
        symbol: String(ev.symbol ?? ev.route_symbol ?? ''),
        side: String(ev.side ?? ''),
        blockers: Array.isArray(ev.blockers) ? (ev.blockers as string[]) : [],
        generatedAt: String(ev.generated_at ?? ''),
      })),
      underwrittenCandidates: rawUnderwritten.slice(0, 14).map((u) => ({
        venue: String(u.venue ?? ''),
        marketType: String(u.market_type ?? ''),
        symbol: String(u.symbol ?? ''),
        side: String(u.side ?? 'BUY'),
        pFullCyclePct: Number((num(u.p_full_cycle, 0) * 100).toFixed(1)),
        frictionBps: Number(num(u.full_cycle_friction_bps, 0).toFixed(1)),
        netEvBps: Number(num(u.underwritten_ev_net_bps, 0).toFixed(1)),
        velocityUsdPerMin: Number(num(u.energy_velocity_usd_per_min, 0).toFixed(4)),
        enigmaGrade: String(u.enigma_grade ?? '—'),
        approved: Boolean(u.underwritten_approved),
      })),
      swapDirectives: rawDirectives.slice(0, 8).map((d) => ({
        positionId: String(d.position_id ?? ''),
        symbol: String(d.symbol ?? ''),
        currentValueUsd: num(d.current_value_usd, 0),
        targetSymbol: String(((d.target as Record<string, unknown> | undefined)?.symbol) ?? 'QUOTE'),
        action: String(d.action ?? ''),
        executableNow: Boolean(d.executable_now),
      })),
      swapHistory: rawSwaps.slice(-10).reverse().map((sw, idx) => ({
        id: `${String(sw.timestamp ?? idx)}-${idx}`,
        timestamp: String(sw.timestamp ?? ''),
        mode: String(sw.mode ?? ''),
        venue: String(sw.venue ?? ''),
        fromSymbol: String(sw.from_symbol ?? ''),
        toSymbol: String(sw.to_symbol ?? ''),
        fromValueUsd: num(sw.from_value_usd, 0),
        sellOk: Boolean(sw.sell_ok),
        buyOk: Boolean(sw.buy_ok),
        reason: String(sw.reason ?? sw.sell_reason ?? ''),
      })),
    },
    venueActionPlan: Object.entries(actionVenues).map(([k, v]) => ({
      routeKey: k,
      venue: String(v.venue ?? k),
      marketType: String(v.market_type ?? ''),
      ready: Boolean(v.ready),
      candidateCount: num(v.candidate_count, 0),
      readyCandidateCount: num(v.ready_candidate_count, 0),
      tradePathState: String(v.trade_path_state ?? ''),
      blockers: Array.isArray(v.blockers) ? v.blockers : [],
    })),
    exchangeLayerMatrix: (underwriter?.exchange_layer_matrix as Record<string, unknown> | undefined) ?? null,
    fluidWaveSummary: (fluidWave?.summary as Record<string, unknown> | undefined) ?? null,
    fluidWaveSixFactor: (fluidWave?.six_factor_energy_shaper_pct as Record<string, number> | undefined) ?? null,
    organismBrainStrip: {
      seerGrade: String(seerSnap?.grade ?? 'OBSERVING'),
      seerScore: Number(num(seerSnap?.unified_score, 0.5).toFixed(3)),
      seerAction: String(seerSnap?.action ?? 'HOLD'),
      seerTacticalMode: String(seerSnap?.tactical_mode ?? 'STANDARD'),
      lyraGrade: String(lyraSnap?.grade ?? 'OBSERVING'),
      lyraScore: Number(num(lyraSnap?.unified_score, 0.5).toFixed(3)),
      lyraFreqHz: Number(num(lyraSnap?.emotional_frequency, 432).toFixed(1)),
      lyraZone: String(lyraSnap?.emotional_zone ?? 'BALANCED'),
      lyraCymatics: String(lyraSnap?.cymatics_pattern ?? 'STAR'),
      vetoClear: !Boolean(vetoSnap?.hard_veto_active),
      vetoReason: String(vetoSnap?.hard_veto_reason ?? 'veto_clear'),
      queenAction: String(((vetoSnap?.queen_gate as Record<string, unknown> | undefined)?.action) ?? 'OBSERVING'),
      warBandTargets: num(warBandSnap?.approved_target_count, 0),
      warBandCoherence: Number(num(warBandSnap?.grid_coherence, 0).toFixed(3)),
      observerActionable: num(collapseSnap?.actionable_collapses, 0),
      observerDominantSymbol: String(collapseSnap?.dominant_symbol ?? '—'),
      observerDominantAction: String(collapseSnap?.dominant_action ?? 'NEUTRAL'),
      observerCoherence: Number((num(collapseSnap?.mean_field_coherence, 0) * 100).toFixed(1)),
      dominantEmotion: String(emotionSnap?.dominant_emotion ?? 'awe'),
      emotionalFreqHz: Number(num(emotionSnap?.blended_emotional_frequency_hz, 432).toFixed(1)),
      boldnessMultiplier: Number(num(emotionSnap?.boldness_sizing_multiplier, 1.0).toFixed(3)),
      botActivityPct: Number((num(botRadarSnap?.aggregate_bot_activity_index, 0) * 100).toFixed(1)),
      manipulationRiskPct: Number((num(botRadarSnap?.aggregate_manipulation_risk, 0) * 100).toFixed(1)),
      kpIndex: Number(num(((spaceWeatherSnap?.reading as Record<string, unknown> | undefined)?.kp_index), 0).toFixed(1)),
      newsSentiment: Number(num(newsSnap?.sentiment, 0).toFixed(3)),
      newsRiskLevel: String(newsSnap?.risk_level ?? 'MODERATE'),
      newsHeadlineCount: num(newsSnap?.headline_count, 0),
      temporalNowCoherence: Number((num(temporalGoalSnap?.temporal_now_coherence, 0) * 100).toFixed(1)),
    },
    venueFeeSchedule: (['Kraken', 'Binance', 'Capital', 'Alpaca'] as const).map((v) => {
      const vl = v.toLowerCase();
      const matrixVenues =
        ((underwriter?.exchange_layer_matrix as Record<string, unknown> | undefined)?.venues as
          | Record<string, Record<string, unknown>>
          | undefined) ?? {};
      const gtVenues =
        ((energyPlaybookSnap?.ground_truth_audit as Record<string, unknown> | undefined)?.venues as
          | Record<string, Record<string, unknown>>
          | undefined) ?? {};
      const mv = matrixVenues[vl];
      const gtv = gtVenues[vl];
      const layers = (mv?.layers as Record<string, Record<string, unknown>> | undefined) ?? {};
      const l2 = layers.L2_taxonomy_and_fee_physics ?? {};
      const l4 = layers.L4_full_cycle_underwriting ?? {};
      const uw = underwrittenAll.find((u) => String(u.venue ?? '').toLowerCase() === vl);
      const gtDeploy = gtv?.deployable_pressure_usd;
      return {
        venue: v,
        roundTripFrictionBps: uw
          ? Number(num(uw.full_cycle_friction_bps, num(gtv?.typical_round_trip_friction_bps, defaultVenueFrictionBps(v))).toFixed(1))
          : Number(num(gtv?.typical_round_trip_friction_bps, defaultVenueFrictionBps(v)).toFixed(1)),
        topNetEvBps: Number(num(l4.top_ev_net_bps, 0).toFixed(1)),
        deployableUsd: Number(num(gtDeploy !== undefined ? gtDeploy : l2.deployable_pressure_usd, 0).toFixed(2)),
        posture: String(mv?.posture ?? 'CONNECTED'),
        strategicRole: String(gtv?.strategic_role ?? ''),
        canOpenNewPositions: Boolean(gtv?.can_open_new_positions ?? true),
      };
    }),
    exchangeEnergyPlaybook: (energyPlaybookSnap?.energy_playbook as Record<string, unknown> | undefined) ?? null,
    exchangeGroundTruthAudit: (energyPlaybookSnap?.ground_truth_audit as Record<string, unknown> | undefined) ?? null,
    crossVenueSpreads: (() => {
      const rows: Array<Record<string, unknown>> = [];
      for (const spec of FUSION_MARKET_CATALOG.filter((m) => m.assetClass === 'Crypto')) {
        const base = spec.baseAsset.toUpperCase();
        const quotes: Array<{ venue: string; price: number; feeBps: number }> = [];
        const kRow =
          wsTickerCache[`kraken:${base}USD`] ||
          (spec.krakenPair ? wsTickerCache[`kraken:${spec.krakenPair}`] : undefined);
        const bRow = spec.binanceSymbol ? wsTickerCache[`binance:${spec.binanceSymbol}`] : undefined;
        const aRow = wsTickerCache[`alpaca:${base}USD`];

        if (num(kRow?.price, 0) > 0) quotes.push({ venue: 'Kraken', price: num(kRow?.price, 0), feeBps: 80 });
        if (num(bRow?.price, 0) > 0) quotes.push({ venue: 'Binance', price: num(bRow?.price, 0), feeBps: 10 });
        if (num(aRow?.price, 0) > 0) quotes.push({ venue: 'Alpaca', price: num(aRow?.price, 0), feeBps: 25 });

        // Enrich BTC/USD with live BTC Hydro multi-exchange WebSocket mid-quotes (works on HF Space too!)
        if (spec.symbol === 'BTC/USD' && Array.isArray((snap.btcHydro as unknown as Record<string, unknown>)?.venues)) {
          const hydroVenues = (snap.btcHydro as unknown as { venues: Array<{ venue: string; midUsd: number }> }).venues;
          for (const hv of hydroVenues) {
            if (hv.midUsd > 0 && !quotes.some((q) => q.venue.toLowerCase() === hv.venue.toLowerCase())) {
              quotes.push({ venue: hv.venue, price: hv.midUsd, feeBps: 18 });
            }
          }
        }

        if (quotes.length < 2) continue;
        const sorted = [...quotes].sort((x, y) => x.price - y.price);
        const low = sorted[0];
        const high = sorted[sorted.length - 1];
        const grossSpreadBps = low.price > 0 ? ((high.price - low.price) / low.price) * 10000 : 0;
        const feeHurdleBps = low.feeBps + high.feeBps;
        const netArbBps = grossSpreadBps - feeHurdleBps;
        rows.push({
          symbol: spec.symbol,
          venueCount: quotes.length,
          bestBuyVenue: low.venue,
          bestBuyPrice: Number(low.price.toFixed(low.price >= 10 ? 2 : 5)),
          bestSellVenue: high.venue,
          bestSellPrice: Number(high.price.toFixed(high.price >= 10 ? 2 : 5)),
          grossSpreadBps: Number(grossSpreadBps.toFixed(2)),
          feeHurdleBps,
          netArbBps: Number(netArbBps.toFixed(2)),
          actionable: netArbBps > 0,
        });
      }
      return rows.sort((a, b) => Number(b.grossSpreadBps) - Number(a.grossSpreadBps));
    })(),
    correlationAndHarmonics: (() => {
      const catMoves = (categoryCorrSnap?.category_moves as Record<string, number> | undefined) ?? {};
      const catCounts = (categoryCorrSnap?.category_counts as Record<string, number> | undefined) ?? {};
      const topPos = Array.isArray(crossAssetMapSnap?.top_positive_correlations)
        ? (crossAssetMapSnap.top_positive_correlations as Array<Record<string, unknown>>).slice(0, 8)
        : [];
      const topInv = Array.isArray(crossAssetMapSnap?.top_inverse_correlations)
        ? (crossAssetMapSnap.top_inverse_correlations as Array<Record<string, unknown>>).slice(0, 6)
        : [];
      const leadLag = Array.isArray(crossAssetMapSnap?.top_lead_lag_flows)
        ? (crossAssetMapSnap.top_lead_lag_flows as Array<Record<string, unknown>>).slice(0, 6)
        : [];

      const solarField = (solarCmeSnap?.live_probability_field_calibration as Record<string, unknown> | undefined) ?? {};
      const solarHarm = (solarCmeSnap?.harmonic_correlations as Record<string, unknown> | undefined) ?? {};
      const disturbedDict =
        (solarHarm.disturbed_solar_cme_regime_hourly as Record<string, Record<string, unknown>> | undefined) ?? {};
      const overallDict = (solarHarm.overall_7d_hourly as Record<string, Record<string, unknown>> | undefined) ?? {};
      const quietDict = (solarHarm.quiet_solar_regime_hourly as Record<string, Record<string, unknown>> | undefined) ?? {};
      const pairKeys = ['BTC_ETH', 'BTC_GOLD', 'BTC_SILVER', 'ETH_GOLD', 'ETH_SILVER', 'GOLD_SILVER'];
      const solarPairs = pairKeys.map((pk) => ({
        pair: pk.replace('_', ' ↔ '),
        disturbedCmeCorr:
          typeof disturbedDict[pk]?.corr === 'number' ? Number(num(disturbedDict[pk].corr).toFixed(3)) : null,
        quietSolarCorr:
          typeof quietDict[pk]?.corr === 'number' ? Number(num(quietDict[pk].corr).toFixed(3)) : null,
        overall7dCorr:
          typeof overallDict[pk]?.corr === 'number' ? Number(num(overallDict[pk].corr).toFixed(3)) : null,
      }));
      const bucketAdj = (solarField.bucket_probability_adjustments as Record<string, number> | undefined) ?? {};
      const hncIn = (hncCoreSnap?.inputs as Record<string, unknown> | undefined) ?? {};

      return {
        assetsMapped: num(crossAssetMapSnap?.assets_mapped, 0),
        pairCorrelationsCount: num(crossAssetMapSnap?.total_pair_correlations, 0),
        macroRegime: String(categoryCorrSnap?.macro_regime ?? 'BALANCED'),
        correlationRegime: String(categoryCorrSnap?.correlation_regime ?? 'OBSERVING'),
        categories: Object.entries(catMoves).map(([cat, movePct]) => ({
          category: cat,
          count: num(catCounts[cat], 0),
          avgMovePct: Number(num(movePct, 0).toFixed(2)),
        })),
        topPositive: topPos.map((r) => ({
          pair: `${String(r.asset_a ?? '')} ↔ ${String(r.asset_b ?? '')}`,
          classes: `${String(r.class_a ?? '')}/${String(r.class_b ?? '')}`,
          correlation: Number(num(r.correlation, 0).toFixed(3)),
          hours: num(r.overlap_hours, 0),
        })),
        topInverse: topInv.map((r) => ({
          pair: `${String(r.asset_a ?? '')} ↔ ${String(r.asset_b ?? '')}`,
          classes: `${String(r.class_a ?? '')}/${String(r.class_b ?? '')}`,
          correlation: Number(num(r.correlation, 0).toFixed(3)),
          hours: num(r.overlap_hours, 0),
        })),
        leadLagFlows: leadLag.map((r) => ({
          leader: String(r.leader ?? ''),
          follower: String(r.follower ?? ''),
          leadHours: num(r.lead_hours, 1),
          lagCorrelation: Number(num(r.lag_correlation, 0).toFixed(3)),
          samples: num(r.samples, 0),
        })),
        solarCmeMatrix: {
          regime: String(solarField.regime ?? 'QUIET_SOLAR'),
          geomagneticStressIndex: Number(num(solarCmeSnap?.geomagnetic_stress_index, 0).toFixed(2)),
          disturbedHoursN: num(solarHarm.disturbed_solar_cme_hours_n, 0),
          quietHoursN: num(solarHarm.quiet_hours_n, 0),
          pairs: solarPairs,
          bucketAdjustments: Object.entries(bucketAdj).map(([bucket, delta]) => ({
            bucket,
            deltaPct: Number((num(delta, 0) * 100).toFixed(2)),
          })),
        },
        hncField: {
          coherenceGamma: Number(num(hncCoreSnap?.coherence_gamma ?? snap.brain.coherence, 0).toFixed(4)),
          consciousnessPsi: Number(num(hncCoreSnap?.consciousness_psi, 0.75).toFixed(4)),
          lambdaT: Number(num(hncCoreSnap?.lambda_t ?? snap.brain.lambda, 0).toFixed(2)),
          schumannHz: Number(num(hncIn.schumann_hz ?? snap.brain.schumannHz, 7.83).toFixed(2)),
          solarWindKms: Number(num(hncIn.solar_wind_speed, 400).toFixed(0)),
          aurisNodesCount: snap.brain.aurisNodes.length,
        },
      };
    })(),
    strategySystemSummary: (() => {
      const qqSum = (quackersSnap?.summary as Record<string, unknown> | undefined) ?? {};
      const gd = (parallelUnitySnap?.ghost_dance as Record<string, unknown> | undefined) ?? {};
      const piano = (parallelUnitySnap?.harmonic_api_piano as Record<string, unknown> | undefined) ?? {};
      const legPayloads = (legacyTandemSnap?.payloads as Record<string, Record<string, unknown>> | undefined) ?? {};
      const payloadList = Object.entries(legPayloads).slice(0, 10).map(([k, v]) => ({
        name: k,
        active: Boolean(v?.active ?? true),
      }));
      return {
        probabilityBacktest: {
          totalGraded: num(probBacktestSnap?.total_graded, 0),
          pendingCount: num(probBacktestSnap?.pending_count, 0),
          directionHitRatePct: Number((num(probBacktestSnap?.direction_hit_rate, 0) * 100).toFixed(1)),
          brierScore: Number(num(probBacktestSnap?.brier_score, 0.25).toFixed(4)),
          ece: Number(num(probBacktestSnap?.ece, 0).toFixed(4)),
          horizonSec: num(probBacktestSnap?.horizon_sec, 900),
        },
        quantumQuackers: {
          layersOnline: num(qqSum.layers_online, 12),
          layersTotal: num(qqSum.layers_total, 12),
          coherence: Number(num(qqSum.quackers_coherence, 0.8).toFixed(3)),
          aurisLambda: Number(num(qqSum.auris_mean_lambda, 1).toFixed(3)),
          aurisConsensusCount: num(qqSum.auris_6of9_consensus_count, 0),
          prismHz: Number(num(qqSum.prism_output_hz, 432).toFixed(1)),
          rainbowBand: String(qqSum.rainbow_bridge_band ?? 'Hope'),
          fireStage: String(qqSum.fire_starter_stage ?? 'ACTIVE'),
          qgitaFlame: Number(num(qqSum.qgita_mean_Q_flame, 0).toFixed(3)),
        },
        parallelUnity: {
          collisionCount: num(gd.collision_count, 0),
          apiLockFamilies: num(gd.api_key_lock_family_count, 5),
          pianoCoherenceBlend: Number(num(piano.coherence_blend, 0.618).toFixed(4)),
          pianoKeyCount: num(piano.piano_key_count, 7),
        },
        legacyPayloadsOnline: Object.keys(legPayloads).length,
        legacyPayloadsSample: payloadList,
      };
    })(),
    metabolicGoalDesk: (() => {
      const nowObj = (temporalGoalSnap?.living_in_the_now as Record<string, unknown> | undefined) ?? {};
      const sessObj = (nowObj.active_global_session as Record<string, unknown> | undefined) ?? {};
      const ladder = (temporalGoalSnap?.stepped_goal_eta_ladder as Record<string, Record<string, unknown>> | undefined) ?? {};
      const meta = (temporalGoalSnap?.metabolic_sustainability as Record<string, unknown> | undefined) ?? {};
      const botSess = (botRadarSnap?.institutional_session as Record<string, unknown> | undefined) ?? {};
      const steps = ['minute_now', 'hour_intraday', 'week_midterm', 'month_longterm']
        .map((band) => {
          const row = ladder[band];
          if (!row) return null;
          return {
            band,
            title: String(row.title ?? band),
            currentGbp: Number(num(row.current_capital_gbp, 0).toFixed(2)),
            targetGbp: Number(num(row.target_capital_gbp, 0).toFixed(2)),
            progressPct: Number(num(row.progress_pct, 0).toFixed(2)),
            windowHours: num(row.target_window_hours, 1),
          };
        })
        .filter((x): x is NonNullable<typeof x> => x !== null);
      return {
        sessionBand: String(sessObj.session_band ?? botSess.window ?? 'GLOBAL_24X7_CRYPTO_SUBSTRATE'),
        liquidityMultiplier: Number(num(sessObj.liquidity_multiplier, 1.0).toFixed(2)),
        freshQuoteCount: num(nowObj.fresh_quote_count, 0),
        deskArchetypes: Array.isArray(botSess.desk_archetypes) ? (botSess.desk_archetypes as string[]) : [],
        cloudMonthlyCostGbp: Number(num(meta.cloud_monthly_cost_gbp, 15).toFixed(2)),
        dailyBurnGbp: Number(num(meta.daily_burn_rate_gbp, 0.5).toFixed(2)),
        dailySurplusTargetGbp: Number(num(meta.daily_surplus_target_gbp, 1.5).toFixed(2)),
        totalCapitalGbpEquiv: Number(num(meta.total_capital_gbp_equiv, 0).toFixed(2)),
        goalLadder: steps,
      };
    })(),
  };
}
