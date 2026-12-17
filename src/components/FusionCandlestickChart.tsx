import { useMemo, useState } from 'react';
import {
  Activity,
  BarChart3,
  CheckCircle2,
  Eye,
  Layers,
  RefreshCw,
  Target,
  TrendingDown,
  TrendingUp,
  XCircle,
} from 'lucide-react';

export type FusionTimeframe = '1m' | '5m' | '15m' | '1h' | '4h' | '1d';

export interface FusionCandlePoint {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  takerBuyVolume?: number;
}

export interface FusionDepthLevel {
  price: number;
  size: number;
  total: number;
  depthPct: number;
}

export interface FusionChartOrderBook {
  source: string;
  midPrice: number;
  spreadAbs: number;
  spreadBps: number;
  imbalance: number;
  bids: FusionDepthLevel[];
  asks: FusionDepthLevel[];
  updatedAt: string;
}

export interface FusionTradeTapeItem {
  id: string;
  price: number;
  size: number;
  notionalUsd: number;
  side: 'BUY' | 'SELL';
  time: number;
}

export interface FusionChartMarker {
  id: string;
  time: number;
  price: number;
  target: string;
  predictedDirection: string;
  hit: boolean;
  brier: number | null;
  reward: number | null;
  source: string;
  reason: string;
}

export interface FusionForecastOverlay {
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

export interface FusionCandlesPayload {
  ok: boolean;
  symbol: string;
  venue: string;
  assetClass: string;
  interval: FusionTimeframe;
  source: string;
  updatedAt: string;
  candles: FusionCandlePoint[];
  stats: {
    lastPrice: number;
    changePct: number;
    high24h: number;
    low24h: number;
    volume: number;
    ema9Last: number | null;
    ema21Last: number | null;
    vwapLast: number | null;
    rsi14Last?: number | null;
    macdLast?: number | null;
    macdSignalLast?: number | null;
    macdHistLast?: number | null;
    bbUpperLast?: number | null;
    bbMidLast?: number | null;
    bbLowerLast?: number | null;
  };
  orderBook?: FusionChartOrderBook;
  recentTrades?: FusionTradeTapeItem[];
  tradesSource?: string;
  markers: FusionChartMarker[];
  forecast: FusionForecastOverlay | null;
}

interface FusionCandlestickChartProps {
  data: FusionCandlesPayload | null;
  symbol: string;
  interval: FusionTimeframe;
  loading: boolean;
  onIntervalChange: (tf: FusionTimeframe) => void;
  onRefresh: () => void;
}

const TIMEFRAMES: FusionTimeframe[] = ['1m', '5m', '15m', '1h', '4h', '1d'];

function formatPriceAdaptive(p: number): string {
  if (!Number.isFinite(p) || p === 0) return '—';
  const abs = Math.abs(p);
  if (abs >= 1000) return p.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  if (abs >= 1) return p.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 4 });
  return p.toFixed(6);
}

function formatCompactVol(v: number): string {
  if (!Number.isFinite(v)) return '—';
  if (v >= 1_000_000_000) return `${(v / 1_000_000_000).toFixed(2)}B`;
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(2)}M`;
  if (v >= 1_000) return `${(v / 1_000).toFixed(1)}K`;
  return v.toFixed(1);
}

function formatTimeLabel(sec: number, tf: FusionTimeframe): string {
  const d = new Date(sec * 1000);
  if (tf === '1d') {
    return d.toLocaleDateString('en-GB', { day: '2-digit', month: 'short' });
  }
  if (tf === '4h' || tf === '1h') {
    return d.toLocaleString('en-GB', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false });
  }
  return d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', hour12: false });
}

function computeEmaSeries(candles: FusionCandlePoint[], period: number): number[] {
  if (candles.length === 0) return [];
  const k = 2 / (period + 1);
  const out: number[] = [candles[0].close];
  for (let i = 1; i < candles.length; i += 1) {
    out.push(candles[i].close * k + out[i - 1] * (1 - k));
  }
  return out;
}

function computeBollingerSeries(candles: FusionCandlePoint[], period = 20): Array<{ upper: number; mid: number; lower: number } | null> {
  return candles.map((_, idx) => {
    if (idx < period - 1) return null;
    const slice = candles.slice(idx - period + 1, idx + 1).map((c) => c.close);
    const mean = slice.reduce((a, b) => a + b, 0) / period;
    const variance = slice.reduce((a, b) => a + (b - mean) * (b - mean), 0) / period;
    const sd = Math.sqrt(variance);
    return { upper: mean + 2 * sd, mid: mean, lower: mean - 2 * sd };
  });
}

function computeRsiSeries(candles: FusionCandlePoint[], period = 14): Array<number | null> {
  if (candles.length <= period) return candles.map(() => null);
  const out: Array<number | null> = new Array(candles.length).fill(null);
  let avgGain = 0;
  let avgLoss = 0;
  for (let i = 1; i <= period; i += 1) {
    const d = candles[i].close - candles[i - 1].close;
    if (d >= 0) avgGain += d;
    else avgLoss -= d;
  }
  avgGain /= period;
  avgLoss /= period;
  out[period] = avgLoss <= 1e-12 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  for (let i = period + 1; i < candles.length; i += 1) {
    const d = candles[i].close - candles[i - 1].close;
    const g = d > 0 ? d : 0;
    const l = d < 0 ? -d : 0;
    avgGain = (avgGain * (period - 1) + g) / period;
    avgLoss = (avgLoss * (period - 1) + l) / period;
    out[i] = avgLoss <= 1e-12 ? 100 : 100 - 100 / (1 + avgGain / avgLoss);
  }
  return out;
}

function computeMacdSeries(candles: FusionCandlePoint[]): {
  macd: number[];
  signal: number[];
  hist: number[];
} {
  if (candles.length === 0) return { macd: [], signal: [], hist: [] };
  const k12 = 2 / 13;
  const k26 = 2 / 27;
  const k9 = 2 / 10;
  let e12 = candles[0].close;
  let e26 = candles[0].close;
  const macd: number[] = [];
  for (let i = 0; i < candles.length; i += 1) {
    if (i > 0) {
      e12 = candles[i].close * k12 + e12 * (1 - k12);
      e26 = candles[i].close * k26 + e26 * (1 - k26);
    }
    macd.push(e12 - e26);
  }
  const signal: number[] = [macd[0]];
  for (let i = 1; i < macd.length; i += 1) {
    signal.push(macd[i] * k9 + signal[i - 1] * (1 - k9));
  }
  const hist = macd.map((m, i) => m - signal[i]);
  return { macd, signal, hist };
}

export function FusionCandlestickChart({
  data,
  symbol,
  interval,
  loading,
  onIntervalChange,
  onRefresh,
}: FusionCandlestickChartProps) {
  const [chartMode, setChartMode] = useState<'candles' | 'area' | 'depth'>('candles');
  const [oscillator, setOscillator] = useState<'RSI' | 'MACD' | 'OFF'>('RSI');
  const [showEma, setShowEma] = useState(true);
  const [showBollinger, setShowBollinger] = useState(true);
  const [showForecast, setShowForecast] = useState(true);
  const [showMarkers, setShowMarkers] = useState(true);
  const [showCycleBands, setShowCycleBands] = useState(true);
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const [hoveredMarker, setHoveredMarker] = useState<FusionChartMarker | null>(null);

  const candles = data?.candles ?? [];
  const markers = data?.markers ?? [];
  const forecast = data?.forecast ?? null;
  const orderBook = data?.orderBook;

  const ema9 = useMemo(() => computeEmaSeries(candles, 9), [candles]);
  const ema21 = useMemo(() => computeEmaSeries(candles, 21), [candles]);
  const bb20 = useMemo(() => computeBollingerSeries(candles, 20), [candles]);
  const rsi14 = useMemo(() => computeRsiSeries(candles, 14), [candles]);
  const macdData = useMemo(() => computeMacdSeries(candles), [candles]);

  const hasOsc = oscillator !== 'OFF' && chartMode !== 'depth';
  const W = 920;
  const H = hasOsc ? 428 : 362;
  const padL = 14;
  const padR = 76;
  const padT = 16;
  const priceH = 236;
  const volTop = padT + priceH + 10;
  const volH = 52;
  const oscTop = volTop + volH + 12;
  const oscH = 74;
  const forecastSlots = showForecast && forecast ? 10 : 0;
  const plotW = W - padL - padR;

  const bounds = useMemo(() => {
    if (candles.length === 0) return { minP: 0, maxP: 1, maxV: 1 };
    let minP = Math.min(...candles.map((c) => c.low));
    let maxP = Math.max(...candles.map((c) => c.high));
    if (showBollinger) {
      for (const b of bb20) {
        if (b) {
          minP = Math.min(minP, b.lower);
          maxP = Math.max(maxP, b.upper);
        }
      }
    }
    if (showForecast && forecast && forecast.targetPrice > 0) {
      minP = Math.min(minP, forecast.targetPrice);
      maxP = Math.max(maxP, forecast.targetPrice);
    }
    if (showCycleBands && forecast) {
      if (forecast.cycleHigh && forecast.cycleHigh < maxP * 1.18) {
        maxP = Math.max(maxP, forecast.cycleHigh);
      }
      if (forecast.cycleLow && forecast.cycleLow > minP * 0.82) {
        minP = Math.min(minP, forecast.cycleLow);
      }
    }
    const span = Math.max(maxP - minP, maxP * 0.002, 1e-6);
    minP -= span * 0.08;
    maxP += span * 0.08;
    const maxV = Math.max(1e-6, ...candles.map((c) => c.volume));
    return { minP, maxP, maxV };
  }, [candles, bb20, showBollinger, forecast, showForecast, showCycleBands]);

  const totalSlots = Math.max(1, candles.length + forecastSlots);
  const stepX = plotW / totalSlots;
  const bodyW = Math.max(2.5, Math.min(10, stepX * 0.64));

  const xForIdx = (idx: number) => padL + (idx + 0.5) * stepX;
  const yForPrice = (p: number) =>
    padT + (1 - (p - bounds.minP) / Math.max(1e-9, bounds.maxP - bounds.minP)) * priceH;
  const yForVol = (v: number) => volTop + volH - (v / bounds.maxV) * volH;

  const ema9Path = useMemo(() => {
    if (ema9.length < 2) return '';
    return ema9
      .map((val, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yForPrice(val).toFixed(1)}`)
      .join(' ');
  }, [ema9, bounds, totalSlots]);

  const ema21Path = useMemo(() => {
    if (ema21.length < 2) return '';
    return ema21
      .map((val, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yForPrice(val).toFixed(1)}`)
      .join(' ');
  }, [ema21, bounds, totalSlots]);

  const bbPaths = useMemo(() => {
    const valid = bb20
      .map((b, i) => (b ? { i, ...b } : null))
      .filter((x): x is { i: number; upper: number; mid: number; lower: number } => x !== null);
    if (valid.length < 2) return { upper: '', lower: '', fill: '' };
    const upper = valid
      .map((pt, idx) => `${idx === 0 ? 'M' : 'L'}${xForIdx(pt.i).toFixed(1)},${yForPrice(pt.upper).toFixed(1)}`)
      .join(' ');
    const lower = valid
      .map((pt, idx) => `${idx === 0 ? 'M' : 'L'}${xForIdx(pt.i).toFixed(1)},${yForPrice(pt.lower).toFixed(1)}`)
      .join(' ');
    const revLower = [...valid]
      .reverse()
      .map((pt) => `L${xForIdx(pt.i).toFixed(1)},${yForPrice(pt.lower).toFixed(1)}`)
      .join(' ');
    return { upper, lower, fill: `${upper} ${revLower} Z` };
  }, [bb20, bounds, totalSlots]);

  const areaPath = useMemo(() => {
    if (candles.length < 2) return '';
    const topPts = candles
      .map((c, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yForPrice(c.close).toFixed(1)}`)
      .join(' ');
    const lastX = xForIdx(candles.length - 1).toFixed(1);
    const firstX = xForIdx(0).toFixed(1);
    const baseY = (padT + priceH).toFixed(1);
    return `${topPts} L${lastX},${baseY} L${firstX},${baseY} Z`;
  }, [candles, bounds, totalSlots]);

  const linePath = useMemo(() => {
    if (candles.length < 2) return '';
    return candles
      .map((c, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yForPrice(c.close).toFixed(1)}`)
      .join(' ');
  }, [candles, bounds, totalSlots]);

  // RSI & MACD SVG geometry
  const rsiPath = useMemo(() => {
    const pts = rsi14
      .map((val, i) => (val !== null ? { i, val } : null))
      .filter((x): x is { i: number; val: number } => x !== null);
    if (pts.length < 2) return '';
    return pts
      .map((pt, idx) => {
        const y = oscTop + (1 - pt.val / 100) * oscH;
        return `${idx === 0 ? 'M' : 'L'}${xForIdx(pt.i).toFixed(1)},${y.toFixed(1)}`;
      })
      .join(' ');
  }, [rsi14, totalSlots, oscTop]);

  const macdGeom = useMemo(() => {
    const { macd, signal, hist } = macdData;
    if (macd.length < 2) return { macdPath: '', sigPath: '', maxAbs: 1 };
    const maxAbs = Math.max(1e-8, ...macd.map(Math.abs), ...signal.map(Math.abs), ...hist.map(Math.abs));
    const yM = (v: number) => oscTop + oscH / 2 - (v / maxAbs) * (oscH * 0.44);
    const macdPath = macd.map((v, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yM(v).toFixed(1)}`).join(' ');
    const sigPath = signal.map((v, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yM(v).toFixed(1)}`).join(' ');
    return { macdPath, sigPath, maxAbs };
  }, [macdData, totalSlots, oscTop]);

  // Project graded Right/Wrong prediction markers onto the nearest candle x coordinate
  const plottedMarkers = useMemo(() => {
    if (!showMarkers || candles.length === 0 || markers.length === 0) return [];
    const minTs = candles[0].time;
    const maxTs = candles[candles.length - 1].time;
    const spanSec = Math.max(60, maxTs - minTs);
    return markers
      .map((m) => {
        let bestIdx = candles.length - 1;
        if (m.time >= minTs && m.time <= maxTs + spanSec * 0.15) {
          let bestDiff = Infinity;
          for (let i = 0; i < candles.length; i += 1) {
            const diff = Math.abs(candles[i].time - m.time);
            if (diff < bestDiff) {
              bestDiff = diff;
              bestIdx = i;
            }
          }
        }
        const cx = xForIdx(bestIdx);
        const clampedPrice = Math.min(bounds.maxP, Math.max(bounds.minP, m.price || candles[bestIdx].close));
        const cy = yForPrice(clampedPrice);
        return { marker: m, cx, cy };
      })
      .slice(-20);
  }, [showMarkers, candles, markers, bounds, totalSlots]);

  const activeIdx = hoverIdx !== null && candles[hoverIdx] ? hoverIdx : candles.length - 1;
  const activeCandle = candles[activeIdx];
  const activeRsi = activeIdx >= 0 ? rsi14[activeIdx] : data?.stats.rsi14Last ?? null;
  const activeMacdHist = activeIdx >= 0 ? macdData.hist[activeIdx] : data?.stats.macdHistLast ?? null;
  const rightMarkersCount = markers.filter((m) => m.hit).length;
  const wrongMarkersCount = markers.filter((m) => !m.hit).length;

  const yGridTicks = useMemo(() => {
    const ticks: number[] = [];
    const steps = 5;
    for (let i = 0; i <= steps; i += 1) {
      ticks.push(bounds.minP + ((bounds.maxP - bounds.minP) * i) / steps);
    }
    return ticks;
  }, [bounds]);

  const xLabelIndices = useMemo(() => {
    if (candles.length === 0) return [];
    const count = 6;
    const idxs: number[] = [];
    for (let i = 0; i < count; i += 1) {
      const idx = Math.min(candles.length - 1, Math.round((i / (count - 1)) * (candles.length - 1)));
      if (!idxs.includes(idx)) idxs.push(idx);
    }
    return idxs;
  }, [candles.length]);

  // L2 Cumulative Depth Mountain SVG geometry (Kraken Pro / Binance style)
  const depthSvg = useMemo(() => {
    const bids = orderBook?.bids ?? [];
    const asks = orderBook?.asks ?? [];
    if (bids.length < 2 || asks.length < 2) return null;
    const sortedBids = [...bids].sort((a, b) => a.price - b.price);
    // Recompute cumulative from best bid outwards
    const descBids = [...bids].sort((a, b) => b.price - a.price);
    let cumB = 0;
    const bidCumMap = new Map<number, number>();
    for (const b of descBids) {
      cumB += b.size;
      bidCumMap.set(b.price, cumB);
    }
    const ascAsks = [...asks].sort((a, b) => a.price - b.price);
    let cumA = 0;
    const askCumMap = new Map<number, number>();
    for (const a of ascAsks) {
      cumA += a.size;
      askCumMap.set(a.price, cumA);
    }
    const minPx = sortedBids[0].price;
    const maxPx = ascAsks[ascAsks.length - 1].price;
    const maxCum = Math.max(1e-9, cumB, cumA);
    const dPadL = 24;
    const dPadR = 24;
    const dPadT = 26;
    const dPadB = 34;
    const dW = W - dPadL - dPadR;
    const dH = 300 - dPadT - dPadB;
    const xPx = (p: number) => dPadL + ((p - minPx) / Math.max(1e-9, maxPx - minPx)) * dW;
    const yCum = (c: number) => dPadT + dH - (c / maxCum) * dH;
    const baseY = dPadT + dH;

    // Step-function mountain paths
    let bidLine = '';
    sortedBids.forEach((b, idx) => {
      const x = xPx(b.price).toFixed(1);
      const y = yCum(bidCumMap.get(b.price) ?? b.total).toFixed(1);
      bidLine += idx === 0 ? `M${x},${y}` : ` L${x},${y}`;
    });
    const bidArea = `${bidLine} L${xPx(sortedBids[sortedBids.length - 1].price).toFixed(1)},${baseY} L${xPx(sortedBids[0].price).toFixed(1)},${baseY} Z`;

    let askLine = '';
    ascAsks.forEach((a, idx) => {
      const x = xPx(a.price).toFixed(1);
      const y = yCum(askCumMap.get(a.price) ?? a.total).toFixed(1);
      askLine += idx === 0 ? `M${x},${y}` : ` L${x},${y}`;
    });
    const askArea = `${askLine} L${xPx(ascAsks[ascAsks.length - 1].price).toFixed(1)},${baseY} L${xPx(ascAsks[0].price).toFixed(1)},${baseY} Z`;

    return {
      bidLine,
      bidArea,
      askLine,
      askArea,
      midX: xPx(orderBook?.midPrice ?? (minPx + maxPx) / 2),
      minPx,
      maxPx,
      maxCum,
      cumB,
      cumA,
      dPadT,
      baseY,
    };
  }, [orderBook]);

  return (
    <div className="relative overflow-hidden rounded-xl border border-[#24435a]/80 bg-[#071420]/85 backdrop-blur-xl shadow-[0_12px_40px_rgba(0,0,0,0.45)]">
      {/* Pro Exchange Top Instrument & Timeframe Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1c3548] bg-[#0a1b29]/90 px-4 py-3">
        <div className="flex flex-wrap items-center gap-3">
          <div>
            <div className="flex items-center gap-2">
              <span className="font-mono text-base font-bold tracking-tight text-[#edf4f7]">{symbol}</span>
              <span className="rounded border border-[#e5be67]/35 bg-[#e5be67]/10 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#e5be67]">
                {data?.venue ?? 'Multi-Venue'}
              </span>
              <span className="rounded border border-[#24435a] bg-[#07131d] px-1.5 py-0.5 font-mono text-[10px] text-[#8ea6b5]">
                {data?.assetClass ?? 'Market'}
              </span>
            </div>
            <div className="mt-0.5 font-mono text-[10px] text-[#6f8a9c]">
              {chartMode === 'depth'
                ? orderBook?.source ?? 'Live L2 Depth'
                : data?.source ?? 'Syncing live OHLCV feed...'}
            </div>
          </div>

          {data && data.stats.lastPrice > 0 && (
            <div className="flex flex-wrap items-center gap-4 border-l border-[#1c3548] pl-3 font-mono tabular-nums">
              <div>
                <div className="text-lg font-bold text-[#edf4f7]">${formatPriceAdaptive(data.stats.lastPrice)}</div>
                <div
                  className={`flex items-center gap-1 text-[11px] font-semibold ${
                    data.stats.changePct >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'
                  }`}
                >
                  {data.stats.changePct >= 0 ? (
                    <TrendingUp className="h-3 w-3" />
                  ) : (
                    <TrendingDown className="h-3 w-3" />
                  )}
                  {data.stats.changePct >= 0 ? '+' : ''}
                  {data.stats.changePct.toFixed(2)}% ({interval})
                </div>
              </div>
              <div className="hidden text-[11px] sm:block">
                <div className="text-[#6f8a9c]">High / Low</div>
                <div className="text-[#cfe0e8]">
                  ${formatPriceAdaptive(data.stats.high24h)} / ${formatPriceAdaptive(data.stats.low24h)}
                </div>
              </div>
              <div className="hidden text-[11px] md:block">
                <div className="text-[#6f8a9c]">Vol / VWAP</div>
                <div className="text-[#cfe0e8]">
                  {formatCompactVol(data.stats.volume)} ·{' '}
                  <span className="text-[#e5be67]">
                    {data.stats.vwapLast ? `$${formatPriceAdaptive(data.stats.vwapLast)}` : '—'}
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Timeframe & Chart Mode Controls (Candles | Area | Depth) */}
        <div className="flex flex-wrap items-center gap-1.5">
          <div className="flex items-center rounded-md border border-[#1d364a] bg-[#061119] p-0.5 font-mono text-[11px]">
            {TIMEFRAMES.map((tf) => (
              <button
                key={tf}
                type="button"
                onClick={() => onIntervalChange(tf)}
                className={`rounded px-2 py-1 font-semibold transition ${
                  interval === tf
                    ? 'bg-[#e5be67] text-[#061119]'
                    : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                }`}
              >
                {tf}
              </button>
            ))}
          </div>

          <div className="flex items-center rounded-md border border-[#24435a] bg-[#061119] p-0.5 font-mono text-[10px]">
            {(
              [
                ['candles', 'Candles', BarChart3],
                ['area', 'Area', Activity],
                ['depth', 'Depth', Layers],
              ] as const
            ).map(([id, label, Icon]) => (
              <button
                key={id}
                type="button"
                onClick={() => setChartMode(id)}
                className={`inline-flex items-center gap-1 rounded px-2 py-1 font-medium transition ${
                  chartMode === id
                    ? 'bg-[#153549] text-[#4fd1b5]'
                    : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                }`}
              >
                <Icon className="h-3 w-3" />
                {label}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            className="inline-flex items-center gap-1 rounded-md border border-[#24435a] bg-[#0a1c2a] px-2 py-1.5 font-mono text-[10px] text-[#cfe0e8] transition hover:border-[#e5be67] disabled:opacity-50"
            title="Refresh live candles & depth"
          >
            <RefreshCw className={`h-3 w-3 ${loading ? 'animate-spin text-[#e5be67]' : 'text-[#8ea6b5]'}`} />
          </button>
        </div>
      </div>

      {/* Live OHLCV + RSI/MACD Crosshair & Overlay Toggle Strip */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#162d3e] bg-[#061119]/80 px-4 py-1.5 font-mono text-[10px] tabular-nums">
        <div className="flex flex-wrap items-center gap-2.5 text-[#8ea6b5]">
          {activeCandle ? (
            <>
              <span className="text-[#e5be67]">{formatTimeLabel(activeCandle.time, interval)}</span>
              <span>
                O <strong className="text-[#edf4f7]">{formatPriceAdaptive(activeCandle.open)}</strong>
              </span>
              <span>
                H <strong className="text-[#4fd1b5]">{formatPriceAdaptive(activeCandle.high)}</strong>
              </span>
              <span>
                L <strong className="text-rose-300">{formatPriceAdaptive(activeCandle.low)}</strong>
              </span>
              <span>
                C{' '}
                <strong className={activeCandle.close >= activeCandle.open ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                  {formatPriceAdaptive(activeCandle.close)}
                </strong>
              </span>
              {activeRsi != null && (
                <span className={activeRsi >= 70 ? 'text-rose-300' : activeRsi <= 30 ? 'text-[#4fd1b5]' : 'text-sky-300'}>
                  RSI14 <strong>{activeRsi.toFixed(1)}</strong>
                </span>
              )}
              {activeMacdHist != null && (
                <span className={activeMacdHist >= 0 ? 'text-[#4fd1b5]' : 'text-rose-300'}>
                  MACD {activeMacdHist >= 0 ? '+' : ''}
                  {activeMacdHist.toFixed(Math.abs(activeMacdHist) >= 1 ? 2 : 4)}
                </span>
              )}
            </>
          ) : (
            <span>Loading real-time OHLCV bars...</span>
          )}
        </div>

        {chartMode !== 'depth' && (
          <div className="flex flex-wrap items-center gap-1">
            {[
              { label: 'EMA 9/21', active: showEma, toggle: () => setShowEma(!showEma) },
              { label: 'BB 20,2σ', active: showBollinger, toggle: () => setShowBollinger(!showBollinger) },
              { label: 'Forecast', active: showForecast, toggle: () => setShowForecast(!showForecast) },
              {
                label: `Hits (${rightMarkersCount}✓/${wrongMarkersCount}✕)`,
                active: showMarkers,
                toggle: () => setShowMarkers(!showMarkers),
              },
              { label: 'Cycle H/L', active: showCycleBands, toggle: () => setShowCycleBands(!showCycleBands) },
              {
                label: `Osc: ${oscillator}`,
                active: oscillator !== 'OFF',
                toggle: () =>
                  setOscillator(oscillator === 'RSI' ? 'MACD' : oscillator === 'MACD' ? 'OFF' : 'RSI'),
              },
            ].map((btn) => (
              <button
                key={btn.label}
                type="button"
                onClick={btn.toggle}
                className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[10px] transition ${
                  btn.active
                    ? 'border-[#4fd1b5]/40 bg-[#4fd1b5]/10 text-[#4fd1b5]'
                    : 'border-[#1b3345] bg-[#07131d] text-[#6f8a9c]'
                }`}
              >
                <Eye className="h-2.5 w-2.5" />
                {btn.label}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Main Interactive Canvas: Depth Mountain OR Candlestick + Volume + RSI/MACD */}
      <div className="relative bg-[#050f18] p-2">
        {chartMode === 'depth' ? (
          depthSvg ? (
            <svg viewBox={`0 0 ${W} 300`} className="h-[310px] w-full select-none">
              <defs>
                <linearGradient id="bidDepthFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#4fd1b5" stopOpacity="0.42" />
                  <stop offset="100%" stopColor="#4fd1b5" stopOpacity="0.04" />
                </linearGradient>
                <linearGradient id="askDepthFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#f43f5e" stopOpacity="0.42" />
                  <stop offset="100%" stopColor="#f43f5e" stopOpacity="0.04" />
                </linearGradient>
              </defs>

              <path d={depthSvg.bidArea} fill="url(#bidDepthFill)" />
              <path d={depthSvg.bidLine} fill="none" stroke="#4fd1b5" strokeWidth="2" />

              <path d={depthSvg.askArea} fill="url(#askDepthFill)" />
              <path d={depthSvg.askLine} fill="none" stroke="#f43f5e" strokeWidth="2" />

              <line
                x1={depthSvg.midX}
                y1={depthSvg.dPadT}
                x2={depthSvg.midX}
                y2={depthSvg.baseY}
                stroke="#e5be67"
                strokeWidth="1.4"
                strokeDasharray="4 4"
              />
              <text
                x={depthSvg.midX}
                y={depthSvg.dPadT - 7}
                textAnchor="middle"
                fill="#e5be67"
                fontSize="10"
                fontWeight="700"
                fontFamily="JetBrains Mono, monospace"
              >
                MID ${formatPriceAdaptive(orderBook?.midPrice ?? 0)} · SPREAD {orderBook?.spreadBps.toFixed(2)}bp · OBI{' '}
                {((orderBook?.imbalance ?? 0) * 100).toFixed(1)}%
              </text>

              <text x={32} y={44} fill="#4fd1b5" fontSize="10" fontFamily="JetBrains Mono, monospace">
                CUMULATIVE BIDS: {depthSvg.cumB.toFixed(4)}
              </text>
              <text x={W - 32} y={44} textAnchor="end" fill="#fda4af" fontSize="10" fontFamily="JetBrains Mono, monospace">
                CUMULATIVE ASKS: {depthSvg.cumA.toFixed(4)}
              </text>

              <text x={28} y={288} fill="#6f8a9c" fontSize="9.5" fontFamily="JetBrains Mono, monospace">
                ${formatPriceAdaptive(depthSvg.minPx)}
              </text>
              <text x={W - 28} y={288} textAnchor="end" fill="#6f8a9c" fontSize="9.5" fontFamily="JetBrains Mono, monospace">
                ${formatPriceAdaptive(depthSvg.maxPx)}
              </text>
            </svg>
          ) : (
            <div className="flex h-[310px] items-center justify-center font-mono text-xs text-[#8ea6b5]">
              Full L2 Depth Mountain is available on live crypto books (Kraken / Binance); {symbol} currently exposes NBBO top-of-book spread ({orderBook?.spreadBps ?? 0} bps).
            </div>
          )
        ) : candles.length === 0 ? (
          <div className="flex h-[350px] items-center justify-center font-mono text-xs text-[#8ea6b5]">
            {loading ? `Streaming live ${symbol} ${interval} candles...` : `No OHLCV bars currently returned for ${symbol}.`}
          </div>
        ) : (
          <svg
            viewBox={`0 0 ${W} ${H}`}
            className={`${hasOsc ? 'h-[405px]' : 'h-[345px]'} w-full select-none`}
            onMouseLeave={() => {
              setHoverIdx(null);
              setHoveredMarker(null);
            }}
            onMouseMove={(e) => {
              const rect = e.currentTarget.getBoundingClientRect();
              const relX = ((e.clientX - rect.left) / rect.width) * W;
              const idx = Math.floor((relX - padL) / stepX);
              if (idx >= 0 && idx < candles.length) {
                setHoverIdx(idx);
              } else {
                setHoverIdx(null);
              }
            }}
          >
            <defs>
              <linearGradient id="fusionAreaFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#4fd1b5" stopOpacity="0.32" />
                <stop offset="100%" stopColor="#4fd1b5" stopOpacity="0.01" />
              </linearGradient>
              <linearGradient id="forecastConeUp" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="#4fd1b5" stopOpacity="0.34" />
                <stop offset="100%" stopColor="#e5be67" stopOpacity="0.08" />
              </linearGradient>
              <linearGradient id="forecastConeDown" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="#f43f5e" stopOpacity="0.34" />
                <stop offset="100%" stopColor="#f43f5e" stopOpacity="0.06" />
              </linearGradient>
            </defs>

            {/* Price Horizontal Gridlines & Right Price Axis */}
            {yGridTicks.map((tick, idx) => {
              const y = yForPrice(tick);
              return (
                <g key={idx}>
                  <line
                    x1={padL}
                    y1={y}
                    x2={W - padR}
                    y2={y}
                    stroke="#112433"
                    strokeWidth="1"
                    strokeDasharray="2 4"
                  />
                  <text
                    x={W - padR + 6}
                    y={y + 3}
                    fill="#6f8a9c"
                    fontSize="9.5"
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {formatPriceAdaptive(tick)}
                  </text>
                </g>
              );
            })}

            {/* Bollinger Bands (20, 2σ) Channel */}
            {showBollinger && bbPaths.fill && (
              <g>
                <path d={bbPaths.fill} fill="#38bdf8" fillOpacity="0.06" />
                <path d={bbPaths.upper} fill="none" stroke="#38bdf8" strokeOpacity="0.45" strokeWidth="1" strokeDasharray="3 3" />
                <path d={bbPaths.lower} fill="none" stroke="#38bdf8" strokeOpacity="0.45" strokeWidth="1" strokeDasharray="3 3" />
              </g>
            )}

            {/* Divider between Price Pane and Volume Pane */}
            <line x1={padL} y1={volTop - 5} x2={W - padR} y2={volTop - 5} stroke="#162e40" strokeWidth="1" />
            <text x={padL + 4} y={volTop + 7} fill="#536c7d" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
              VOLUME
            </text>

            {/* Fluid-Wave Cycle High & Cycle Low Reference Lines */}
            {showCycleBands && forecast?.cycleHigh && forecast.cycleHigh >= bounds.minP && forecast.cycleHigh <= bounds.maxP && (
              <g>
                <line
                  x1={padL}
                  y1={yForPrice(forecast.cycleHigh)}
                  x2={W - padR}
                  y2={yForPrice(forecast.cycleHigh)}
                  stroke="#e5be67"
                  strokeOpacity="0.45"
                  strokeWidth="1"
                  strokeDasharray="4 4"
                />
                <text x={padL + 6} y={yForPrice(forecast.cycleHigh) - 4} fill="#e5be67" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                  CYCLE HIGH ${formatPriceAdaptive(forecast.cycleHigh)}
                </text>
              </g>
            )}
            {showCycleBands && forecast?.cycleLow && forecast.cycleLow >= bounds.minP && forecast.cycleLow <= bounds.maxP && (
              <g>
                <line
                  x1={padL}
                  y1={yForPrice(forecast.cycleLow)}
                  x2={W - padR}
                  y2={yForPrice(forecast.cycleLow)}
                  stroke="#4fd1b5"
                  strokeOpacity="0.45"
                  strokeWidth="1"
                  strokeDasharray="4 4"
                />
                <text x={padL + 6} y={yForPrice(forecast.cycleLow) - 4} fill="#4fd1b5" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                  CYCLE LOW ${formatPriceAdaptive(forecast.cycleLow)}
                </text>
              </g>
            )}

            {/* Area Mode or Candlestick Mode */}
            {chartMode === 'area' ? (
              <>
                <path d={areaPath} fill="url(#fusionAreaFill)" />
                <path d={linePath} fill="none" stroke="#4fd1b5" strokeWidth="2" />
              </>
            ) : (
              candles.map((c, idx) => {
                const cx = xForIdx(idx);
                const isUp = c.close >= c.open;
                const color = isUp ? '#4fd1b5' : '#f43f5e';
                const yHigh = yForPrice(c.high);
                const yLow = yForPrice(c.low);
                const yOpen = yForPrice(c.open);
                const yClose = yForPrice(c.close);
                const bodyTop = Math.min(yOpen, yClose);
                const bodyHeight = Math.max(1.5, Math.abs(yClose - yOpen));
                return (
                  <g key={c.time}>
                    <line x1={cx} y1={yHigh} x2={cx} y2={yLow} stroke={color} strokeWidth="1.2" opacity="0.9" />
                    <rect
                      x={cx - bodyW / 2}
                      y={bodyTop}
                      width={bodyW}
                      height={bodyHeight}
                      fill={color}
                      fillOpacity={isUp ? 0.88 : 0.86}
                      rx="0.8"
                    />
                  </g>
                );
              })
            )}

            {/* Volume Histogram Bars */}
            {candles.map((c, idx) => {
              const cx = xForIdx(idx);
              const isUp = c.close >= c.open;
              const topY = yForVol(c.volume);
              const barH = Math.max(1, volTop + volH - topY);
              return (
                <rect
                  key={`v-${c.time}`}
                  x={cx - bodyW / 2}
                  y={topY}
                  width={bodyW}
                  height={barH}
                  fill={isUp ? '#4fd1b5' : '#f43f5e'}
                  fillOpacity="0.32"
                />
              );
            })}

            {/* EMA 9 & EMA 21 Curves */}
            {showEma && ema9Path && (
              <path d={ema9Path} fill="none" stroke="#4fd1b5" strokeWidth="1.35" strokeOpacity="0.85" />
            )}
            {showEma && ema21Path && (
              <path d={ema21Path} fill="none" stroke="#e5be67" strokeWidth="1.35" strokeOpacity="0.85" />
            )}

            {/* Dedicated Oscillator Sub-Pane (RSI-14 or MACD 12,26,9) */}
            {hasOsc && (
              <g>
                <line x1={padL} y1={oscTop - 6} x2={W - padR} y2={oscTop - 6} stroke="#162e40" strokeWidth="1" />
                {oscillator === 'RSI' ? (
                  <>
                    <text x={padL + 4} y={oscTop + 7} fill="#38bdf8" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                      RSI (14) · 70 / 30
                    </text>
                    {[70, 50, 30].map((lvl) => {
                      const y = oscTop + (1 - lvl / 100) * oscH;
                      return (
                        <g key={lvl}>
                          <line
                            x1={padL}
                            y1={y}
                            x2={W - padR}
                            y2={y}
                            stroke={lvl === 50 ? '#15293a' : '#25455d'}
                            strokeDasharray="3 3"
                            strokeWidth="0.9"
                          />
                          <text x={W - padR + 6} y={y + 3} fill="#5d798c" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                            {lvl}
                          </text>
                        </g>
                      );
                    })}
                    {rsiPath && <path d={rsiPath} fill="none" stroke="#38bdf8" strokeWidth="1.5" />}
                  </>
                ) : (
                  <>
                    <text x={padL + 4} y={oscTop + 7} fill="#e5be67" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                      MACD (12, 26, 9)
                    </text>
                    <line
                      x1={padL}
                      y1={oscTop + oscH / 2}
                      x2={W - padR}
                      y2={oscTop + oscH / 2}
                      stroke="#1d3548"
                      strokeWidth="1"
                    />
                    {macdData.hist.map((hVal, idx) => {
                      const cx = xForIdx(idx);
                      const midY = oscTop + oscH / 2;
                      const barLen = (Math.abs(hVal) / macdGeom.maxAbs) * (oscH * 0.44);
                      return (
                        <rect
                          key={`mh-${idx}`}
                          x={cx - bodyW / 2}
                          y={hVal >= 0 ? midY - barLen : midY}
                          width={bodyW}
                          height={Math.max(1, barLen)}
                          fill={hVal >= 0 ? '#4fd1b5' : '#f43f5e'}
                          fillOpacity="0.5"
                        />
                      );
                    })}
                    {macdGeom.macdPath && (
                      <path d={macdGeom.macdPath} fill="none" stroke="#4fd1b5" strokeWidth="1.3" />
                    )}
                    {macdGeom.sigPath && (
                      <path d={macdGeom.sigPath} fill="none" stroke="#e5be67" strokeWidth="1.2" />
                    )}
                  </>
                )}
              </g>
            )}

            {/* Live Prediction Forecast Cone (Forward Projection) */}
            {showForecast && forecast && candles.length > 0 && (() => {
              const startX = xForIdx(candles.length - 1);
              const startY = yForPrice(candles[candles.length - 1].close);
              const endX = xForIdx(candles.length + forecastSlots - 1);
              const targetY = yForPrice(forecast.targetPrice);
              const bandPx = Math.max(14, Math.min(44, Math.abs(targetY - startY) * 0.65 + 14));
              const isBull = forecast.direction !== 'DOWN';
              const conePath = `M${startX.toFixed(1)},${startY.toFixed(1)} L${endX.toFixed(1)},${(
                targetY - bandPx
              ).toFixed(1)} L${endX.toFixed(1)},${(targetY + bandPx).toFixed(1)} Z`;
              return (
                <g>
                  <path d={conePath} fill={isBull ? 'url(#forecastConeUp)' : 'url(#forecastConeDown)'} />
                  <line
                    x1={startX}
                    y1={startY}
                    x2={endX}
                    y2={targetY}
                    stroke={isBull ? '#e5be67' : '#f43f5e'}
                    strokeWidth="1.8"
                    strokeDasharray="4 3"
                  />
                  <circle
                    cx={endX}
                    cy={targetY}
                    r="4"
                    fill={isBull ? '#e5be67' : '#f43f5e'}
                    stroke="#061119"
                    strokeWidth="1.5"
                  />
                  <rect
                    x={W - padR + 2}
                    y={targetY - 9}
                    width={padR - 5}
                    height={17}
                    rx="3"
                    fill={isBull ? '#e5be67' : '#f43f5e'}
                  />
                  <text
                    x={W - padR + 6}
                    y={targetY + 3}
                    fill="#061119"
                    fontSize="8.8"
                    fontWeight="700"
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {formatPriceAdaptive(forecast.targetPrice)}
                  </text>
                </g>
              );
            })()}

            {/* Live Last-Price Horizontal Line + Right Pill */}
            {candles.length > 0 && (() => {
              const lastC = candles[candles.length - 1];
              const yLast = yForPrice(lastC.close);
              const isUp = lastC.close >= lastC.open;
              return (
                <g>
                  <line
                    x1={padL}
                    y1={yLast}
                    x2={W - padR}
                    y2={yLast}
                    stroke={isUp ? '#4fd1b5' : '#f43f5e'}
                    strokeOpacity="0.4"
                    strokeDasharray="2 3"
                  />
                  <rect
                    x={W - padR + 2}
                    y={yLast - 8.5}
                    width={padR - 5}
                    height={17}
                    rx="3"
                    fill={isUp ? '#134e4a' : '#881337'}
                    stroke={isUp ? '#4fd1b5' : '#fb7185'}
                    strokeWidth="0.8"
                  />
                  <text
                    x={W - padR + 6}
                    y={yLast + 3}
                    fill="#edf4f7"
                    fontSize="8.8"
                    fontWeight="600"
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {formatPriceAdaptive(lastC.close)}
                  </text>
                </g>
              );
            })()}

            {/* Plotted Historical Right (✓) & Wrong (✕) Prediction Markers */}
            {plottedMarkers.map(({ marker, cx, cy }) => (
              <g
                key={marker.id}
                className="cursor-pointer"
                onMouseEnter={() => setHoveredMarker(marker)}
              >
                <circle
                  cx={cx}
                  cy={cy}
                  r="6.5"
                  fill={marker.hit ? '#064e3b' : '#4c0519'}
                  stroke={marker.hit ? '#4fd1b5' : '#fb7185'}
                  strokeWidth="1.6"
                />
                <text
                  x={cx}
                  y={cy + 3}
                  textAnchor="middle"
                  fill={marker.hit ? '#4fd1b5' : '#fda4af'}
                  fontSize="8.5"
                  fontWeight="700"
                  fontFamily="JetBrains Mono, monospace"
                >
                  {marker.hit ? '✓' : '✕'}
                </text>
              </g>
            ))}

            {/* Hover Crosshair */}
            {hoverIdx !== null && candles[hoverIdx] && (
              <g pointerEvents="none">
                <line
                  x1={xForIdx(hoverIdx)}
                  y1={padT}
                  x2={xForIdx(hoverIdx)}
                  y2={hasOsc ? oscTop + oscH : volTop + volH}
                  stroke="#8ea6b5"
                  strokeOpacity="0.35"
                  strokeDasharray="3 3"
                />
                <line
                  x1={padL}
                  y1={yForPrice(candles[hoverIdx].close)}
                  x2={W - padR}
                  y2={yForPrice(candles[hoverIdx].close)}
                  stroke="#8ea6b5"
                  strokeOpacity="0.3"
                  strokeDasharray="3 3"
                />
              </g>
            )}

            {/* Bottom Time Axis Labels */}
            {xLabelIndices.map((idx) => (
              <text
                key={`t-${idx}`}
                x={xForIdx(idx)}
                y={H - 5}
                textAnchor="middle"
                fill="#6f8a9c"
                fontSize="9"
                fontFamily="JetBrains Mono, monospace"
              >
                {formatTimeLabel(candles[idx].time, interval)}
              </text>
            ))}
          </svg>
        )}

        {/* Hovered Right/Wrong Marker Glass Tooltip */}
        {hoveredMarker && (
          <div className="pointer-events-none absolute left-4 top-4 max-w-sm rounded-lg border border-[#2a4d66] bg-[#071521]/95 p-3 font-mono text-[11px] shadow-xl backdrop-blur-md">
            <div className="flex items-center gap-2">
              {hoveredMarker.hit ? (
                <CheckCircle2 className="h-3.5 w-3.5 text-[#4fd1b5]" />
              ) : (
                <XCircle className="h-3.5 w-3.5 text-rose-400" />
              )}
              <span className={hoveredMarker.hit ? 'font-bold text-[#4fd1b5]' : 'font-bold text-rose-300'}>
                {hoveredMarker.hit ? 'PREDICTION RIGHT (HIT)' : 'PREDICTION WRONG (MISS)'}
              </span>
              <span className="text-[#6f8a9c]">{hoveredMarker.source}</span>
            </div>
            <div className="mt-1 text-[#edf4f7]">
              {hoveredMarker.target} · Predicted <strong>{hoveredMarker.predictedDirection}</strong> @ $
              {formatPriceAdaptive(hoveredMarker.price)}
            </div>
            <div className="mt-0.5 text-[10px] text-[#8ea6b5]">
              {hoveredMarker.brier !== null ? `Brier ${hoveredMarker.brier.toFixed(4)}` : ''}{' '}
              {hoveredMarker.reward !== null
                ? `· Reward ${hoveredMarker.reward >= 0 ? '+' : ''}${hoveredMarker.reward.toFixed(3)}`
                : ''}
            </div>
            {hoveredMarker.reason && (
              <div className="mt-1 truncate text-[10px] text-[#e5be67]">{hoveredMarker.reason}</div>
            )}
          </div>
        )}
      </div>

      {/* Live Active Forecast & Fluid-Wave Trajectory Footer Ribbon */}
      {forecast && (
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#193346] bg-[#081724]/90 px-4 py-2.5 text-xs">
          <div className="flex flex-wrap items-center gap-2.5">
            <span
              className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-bold ${
                forecast.direction === 'UP'
                  ? 'border-[#4fd1b5]/40 bg-[#4fd1b5]/10 text-[#4fd1b5]'
                  : forecast.direction === 'DOWN'
                    ? 'border-rose-400/40 bg-rose-500/10 text-rose-300'
                    : 'border-[#e5be67]/40 bg-[#e5be67]/10 text-[#e5be67]'
              }`}
            >
              <Target className="h-3 w-3" />
              LIVE FORECAST: {forecast.direction} ({(forecast.probability * 100).toFixed(1)}%)
            </span>
            <span className="font-mono text-[11px] text-[#edf4f7]">
              Target <strong className="text-[#e5be67]">${formatPriceAdaptive(forecast.targetPrice)}</strong> (
              {forecast.expectedMovePct >= 0 ? '+' : ''}
              {forecast.expectedMovePct.toFixed(2)}%) · {forecast.horizonLabel}
            </span>
            {forecast.waveState && (
              <span className="inline-flex items-center gap-1 rounded border border-[#1f3b4f] bg-[#061119] px-2 py-0.5 font-mono text-[10px] text-[#4fd1b5]">
                <Activity className="h-2.5 w-2.5" />
                Wave: {forecast.waveState}
                {forecast.positionInCycleRange !== null
                  ? ` (${(forecast.positionInCycleRange * 100).toFixed(0)}% range)`
                  : ''}
              </span>
            )}
          </div>
          <div className="truncate font-mono text-[10px] text-[#8ea6b5]">{forecast.basis}</div>
        </div>
      )}
    </div>
  );
}
