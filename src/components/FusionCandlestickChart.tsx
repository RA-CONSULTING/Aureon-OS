import { useEffect, useMemo, useRef, useState, type MouseEvent, type WheelEvent } from 'react';
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  BarChart3,
  Bell,
  CheckCircle2,
  Crosshair,
  Eye,
  Flame,
  GitBranch,
  Layers,
  Maximize2,
  Minimize2,
  Minus,
  RefreshCw,
  Ruler,
  RotateCcw,
  Sparkles,
  Target,
  Trash2,
  TrendingDown,
  TrendingUp,
  Undo2,
  XCircle,
  ZoomIn,
  ZoomOut,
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
  time: number;
  category: 'NEWS' | 'SOLAR' | 'WHALE' | 'COLLAPSE';
  severity: 'BULL' | 'BEAR' | 'INFO';
  label: string;
  detail: string;
}

export interface FusionSymbolSignalGate {
  overallBias: 'STRONG_BUY' | 'BUY' | 'NEUTRAL' | 'SELL' | 'STRONG_SELL';
  score: number;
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
  strategyBacktests?: FusionStrategyBacktestProfile[];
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
  aureonOverlays?: FusionAureonOverlays;
}

export interface ChartOrderPreview {
  side: 'LONG' | 'SHORT';
  entryPrice: number;
  tpPrice: number | null;
  slPrice: number | null;
}

type DrawingTool = 'crosshair' | 'trendline' | 'hline' | 'fib' | 'measure' | 'long_rr' | 'short_rr' | 'alert';
type ChartStyleMode = 'candles' | 'heikin' | 'hollow' | 'area' | 'depth';
type OscillatorMode = 'RSI' | 'MACD' | 'FLOW' | 'OFF';

interface DrawingPoint {
  time: number;
  price: number;
}

interface ChartDrawing {
  id: string;
  kind: 'trendline' | 'hline' | 'fib' | 'measure' | 'long_rr' | 'short_rr';
  p1: DrawingPoint;
  p2?: DrawingPoint;
}

export interface ChartPriceAlert {
  id: string;
  price: number;
  direction: 'ABOVE' | 'BELOW';
  triggered: boolean;
}

interface FusionCandlestickChartProps {
  data: FusionCandlesPayload | null;
  symbol: string;
  interval: FusionTimeframe;
  loading: boolean;
  onIntervalChange: (tf: FusionTimeframe) => void;
  onRefresh: () => void;
  compact?: boolean;
  orderPreview?: ChartOrderPreview | null;
  onPricePick?: (price: number) => void;
  isExpanded?: boolean;
  onToggleExpand?: () => void;
  symbolOptions?: string[];
  onSymbolChange?: (sym: string) => void;
  activeStrategyId?: FusionStrategyBacktestProfile['id'];
}

const COMPARE_CANDIDATES = ['OFF', 'BTC/USD', 'ETH/USD', 'SOL/USD', 'XAU/USD', 'SPY', 'NVDA'];

const TIMEFRAMES: FusionTimeframe[] = ['1m', '5m', '15m', '1h', '4h', '1d'];
const FIB_RATIOS = [0, 0.236, 0.382, 0.5, 0.618, 0.786, 1];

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

function computeHeikinAshi(candles: FusionCandlePoint[]): FusionCandlePoint[] {
  if (candles.length === 0) return [];
  const out: FusionCandlePoint[] = [];
  for (let i = 0; i < candles.length; i += 1) {
    const c = candles[i];
    const haClose = (c.open + c.high + c.low + c.close) / 4;
    const haOpen = i === 0 ? (c.open + c.close) / 2 : (out[i - 1].open + out[i - 1].close) / 2;
    const haHigh = Math.max(c.high, haOpen, haClose);
    const haLow = Math.min(c.low, haOpen, haClose);
    out.push({ ...c, open: haOpen, high: haHigh, low: haLow, close: haClose });
  }
  return out;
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

function computeVwapSeries(candles: FusionCandlePoint[]): number[] {
  const out: number[] = [];
  let pv = 0;
  let v = 0;
  for (const c of candles) {
    const tp = (c.high + c.low + c.close) / 3;
    pv += tp * c.volume;
    v += c.volume;
    out.push(v > 0 ? pv / v : tp);
  }
  return out;
}

function computeBollingerSeries(
  candles: FusionCandlePoint[],
  period = 20
): Array<{ upper: number; mid: number; lower: number } | null> {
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

function computeEnergyFlowDeltaSeries(candles: FusionCandlePoint[]): {
  barDelta: number[];
  cumFlow: number[];
} {
  const barDelta: number[] = [];
  const cumFlow: number[] = [];
  let running = 0;
  for (const c of candles) {
    const vol = Math.max(0, c.volume);
    let delta: number;
    if (typeof c.takerBuyVolume === 'number' && c.takerBuyVolume > 0 && c.takerBuyVolume <= vol) {
      delta = 2 * c.takerBuyVolume - vol;
    } else {
      const range = Math.max(1e-9, c.high - c.low);
      const bodyBias = (c.close - c.open) / range;
      delta = vol * Math.max(-1, Math.min(1, bodyBias));
    }
    running += delta;
    barDelta.push(delta);
    cumFlow.push(running);
  }
  return { barDelta, cumFlow };
}

function loadDrawings(symbol: string): ChartDrawing[] {
  try {
    const raw = window.localStorage.getItem(`aureon_fusion_drawings_v1:${symbol}`);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as unknown;
    return Array.isArray(parsed) ? (parsed as ChartDrawing[]) : [];
  } catch {
    return [];
  }
}

function saveDrawings(symbol: string, drawings: ChartDrawing[]): void {
  try {
    window.localStorage.setItem(`aureon_fusion_drawings_v1:${symbol}`, JSON.stringify(drawings.slice(-24)));
  } catch {
    // ignore quota errors
  }
}

function loadAlerts(symbol: string): ChartPriceAlert[] {
  try {
    const raw = window.localStorage.getItem(`aureon_fusion_alerts_v1:${symbol}`);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as unknown;
    return Array.isArray(parsed) ? (parsed as ChartPriceAlert[]) : [];
  } catch {
    return [];
  }
}

function saveAlerts(symbol: string, alerts: ChartPriceAlert[]): void {
  try {
    window.localStorage.setItem(`aureon_fusion_alerts_v1:${symbol}`, JSON.stringify(alerts.slice(-12)));
  } catch {
    // ignore quota errors
  }
}

export function FusionCandlestickChart({
  data,
  symbol,
  interval,
  loading,
  onIntervalChange,
  onRefresh,
  compact = false,
  orderPreview = null,
  onPricePick,
  isExpanded = false,
  onToggleExpand,
  symbolOptions,
  onSymbolChange,
  activeStrategyId = 'AUREON_HARMONIC_CONFLUENCE',
}: FusionCandlestickChartProps) {
  const [chartMode, setChartMode] = useState<ChartStyleMode>('candles');
  const [oscillator, setOscillator] = useState<OscillatorMode>(compact ? 'OFF' : 'RSI');
  const [activeTool, setActiveTool] = useState<DrawingTool>('crosshair');
  const [showEma, setShowEma] = useState(true);
  const [showVwap, setShowVwap] = useState(true);
  const [showBollinger, setShowBollinger] = useState(!compact);
  const [showVpvr, setShowVpvr] = useState(!compact);
  const [showPhiBands, setShowPhiBands] = useState(false);
  const [showLiquidityWalls, setShowLiquidityWalls] = useState(!compact);
  const [showForecast, setShowForecast] = useState(true);
  const [showMarkers, setShowMarkers] = useState(true);
  const [showStratSignals, setShowStratSignals] = useState(!compact);
  const [showEvents, setShowEvents] = useState(!compact);
  const [showCycleBands, setShowCycleBands] = useState(true);
  const [compareSymbol, setCompareSymbol] = useState<string>('OFF');
  const [compareCandles, setCompareCandles] = useState<FusionCandlePoint[]>([]);

  // Interactive Zoom & Pan viewport state (windowSize candles ending at candles.length - panOffset)
  const [windowSize, setWindowSize] = useState<number>(compact ? 64 : 96);
  const [panOffset, setPanOffset] = useState<number>(0);
  const dragRef = useRef<{ startClientX: number; startPan: number } | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  // Interactive Cursor & Drawings
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);
  const [hoverPriceY, setHoverPriceY] = useState<number | null>(null);
  const [hoveredMarker, setHoveredMarker] = useState<FusionChartMarker | null>(null);
  const [hoveredEvent, setHoveredEvent] = useState<FusionTimelineEvent | null>(null);
  const [hoveredStratTrade, setHoveredStratTrade] = useState<FusionStrategyBacktestTrade | null>(null);
  const [drawings, setDrawings] = useState<ChartDrawing[]>([]);
  const [priceAlerts, setPriceAlerts] = useState<ChartPriceAlert[]>([]);
  const [pendingPoint, setPendingPoint] = useState<DrawingPoint | null>(null);

  useEffect(() => {
    setDrawings(loadDrawings(symbol));
    setPriceAlerts(loadAlerts(symbol));
    setPendingPoint(null);
    setPanOffset(0);
    if (compareSymbol === symbol) setCompareSymbol('OFF');
  }, [symbol]);

  useEffect(() => {
    saveDrawings(symbol, drawings);
  }, [symbol, drawings]);

  useEffect(() => {
    saveAlerts(symbol, priceAlerts);
  }, [symbol, priceAlerts]);

  // Check live price against active crossing alerts
  useEffect(() => {
    const curPx = data?.stats.lastPrice ?? 0;
    if (curPx <= 0 || priceAlerts.length === 0) return;
    let changed = false;
    const next = priceAlerts.map((al) => {
      if (al.triggered) return al;
      if ((al.direction === 'ABOVE' && curPx >= al.price) || (al.direction === 'BELOW' && curPx <= al.price)) {
        changed = true;
        return { ...al, triggered: true };
      }
      return al;
    });
    if (changed) setPriceAlerts(next);
  }, [data?.stats.lastPrice, priceAlerts]);

  // Fetch relative comparison symbol OHLCV when selected
  useEffect(() => {
    if (compareSymbol === 'OFF' || compareSymbol === symbol) {
      setCompareCandles([]);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const res = await fetch(
          `/api/frontier/fusion-candles?symbol=${encodeURIComponent(compareSymbol)}&interval=${encodeURIComponent(interval)}&limit=96`,
          { cache: 'no-store' }
        );
        if (res.ok && !cancelled) {
          const j = (await res.json()) as FusionCandlesPayload;
          setCompareCandles(j.candles ?? []);
        }
      } catch {
        // ignore transient fetch failure
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [compareSymbol, symbol, interval]);

  // Keyboard Escape cancels pending drawing or exits tool back to crosshair
  useEffect(() => {
    const onKey = (ev: KeyboardEvent) => {
      if (ev.key === 'Escape') {
        if (pendingPoint) {
          setPendingPoint(null);
        } else if (activeTool !== 'crosshair') {
          setActiveTool('crosshair');
        }
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [pendingPoint, activeTool]);

  const rawCandles = data?.candles ?? [];
  const fullDisplayCandles = useMemo(
    () => (chartMode === 'heikin' ? computeHeikinAshi(rawCandles) : rawCandles),
    [rawCandles, chartMode]
  );

  // Compute full-length indicator series BEFORE slicing viewport so EMA/BB/RSI/MACD stay accurate while zoomed/panned!
  const fullEma9 = useMemo(() => computeEmaSeries(rawCandles, 9), [rawCandles]);
  const fullEma21 = useMemo(() => computeEmaSeries(rawCandles, 21), [rawCandles]);
  const fullVwap = useMemo(() => computeVwapSeries(rawCandles), [rawCandles]);
  const fullBb20 = useMemo(() => computeBollingerSeries(rawCandles, 20), [rawCandles]);
  const fullRsi14 = useMemo(() => computeRsiSeries(rawCandles, 14), [rawCandles]);
  const fullMacd = useMemo(() => computeMacdSeries(rawCandles), [rawCandles]);
  const fullFlow = useMemo(() => computeEnergyFlowDeltaSeries(rawCandles), [rawCandles]);

  // Slice visible window cleanly according to zoom & pan
  const totalLen = rawCandles.length;
  const effWin = Math.min(Math.max(20, windowSize), Math.max(20, totalLen));
  const maxPan = Math.max(0, totalLen - effWin);
  const clampedPan = Math.min(maxPan, Math.max(0, panOffset));
  const sliceEnd = Math.max(0, totalLen - clampedPan);
  const sliceStart = Math.max(0, sliceEnd - effWin);

  const candles = useMemo(() => fullDisplayCandles.slice(sliceStart, sliceEnd), [fullDisplayCandles, sliceStart, sliceEnd]);
  const rawSlice = useMemo(() => rawCandles.slice(sliceStart, sliceEnd), [rawCandles, sliceStart, sliceEnd]);
  const ema9 = useMemo(() => fullEma9.slice(sliceStart, sliceEnd), [fullEma9, sliceStart, sliceEnd]);
  const ema21 = useMemo(() => fullEma21.slice(sliceStart, sliceEnd), [fullEma21, sliceStart, sliceEnd]);
  const vwap = useMemo(() => fullVwap.slice(sliceStart, sliceEnd), [fullVwap, sliceStart, sliceEnd]);
  const bb20 = useMemo(() => fullBb20.slice(sliceStart, sliceEnd), [fullBb20, sliceStart, sliceEnd]);
  const rsi14 = useMemo(() => fullRsi14.slice(sliceStart, sliceEnd), [fullRsi14, sliceStart, sliceEnd]);
  const macdData = useMemo(
    () => ({
      macd: fullMacd.macd.slice(sliceStart, sliceEnd),
      signal: fullMacd.signal.slice(sliceStart, sliceEnd),
      hist: fullMacd.hist.slice(sliceStart, sliceEnd),
    }),
    [fullMacd, sliceStart, sliceEnd]
  );
  const flowData = useMemo(
    () => ({
      barDelta: fullFlow.barDelta.slice(sliceStart, sliceEnd),
      cumFlow: fullFlow.cumFlow.slice(sliceStart, sliceEnd),
    }),
    [fullFlow, sliceStart, sliceEnd]
  );

  const markers = data?.markers ?? [];
  const forecast = data?.forecast ?? null;
  const orderBook = data?.orderBook;
  const overlays = data?.aureonOverlays;
  const signalGate = overlays?.symbolSignalGate;

  const hasOsc = oscillator !== 'OFF' && chartMode !== 'depth';
  const W = 940;
  const priceH = isExpanded ? 320 : compact ? 195 : 252;
  const padL = 12;
  const padR = 82;
  const padT = 16;
  const volTop = padT + priceH + 10;
  const volH = compact ? 38 : 50;
  const oscTop = volTop + volH + 12;
  const oscH = compact ? 62 : 76;
  const eventStripH = showEvents && !compact && (overlays?.timelineEvents?.length ?? 0) > 0 ? 22 : 0;
  const H = (hasOsc ? oscTop + oscH : volTop + volH) + eventStripH + 22;
  const forecastSlots = showForecast && forecast && clampedPan === 0 ? 10 : 0;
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
    if (showForecast && forecast && forecast.targetPrice > 0 && clampedPan === 0) {
      minP = Math.min(minP, forecast.targetPrice);
      maxP = Math.max(maxP, forecast.targetPrice);
    }
    if (orderPreview && orderPreview.entryPrice > 0) {
      if (orderPreview.tpPrice && orderPreview.tpPrice > minP * 0.7 && orderPreview.tpPrice < maxP * 1.35) {
        minP = Math.min(minP, orderPreview.tpPrice);
        maxP = Math.max(maxP, orderPreview.tpPrice);
      }
      if (orderPreview.slPrice && orderPreview.slPrice > minP * 0.7 && orderPreview.slPrice < maxP * 1.35) {
        minP = Math.min(minP, orderPreview.slPrice);
        maxP = Math.max(maxP, orderPreview.slPrice);
      }
    }
    if (showCycleBands && forecast) {
      if (forecast.cycleHigh && forecast.cycleHigh < maxP * 1.15) {
        maxP = Math.max(maxP, forecast.cycleHigh);
      }
      if (forecast.cycleLow && forecast.cycleLow > minP * 0.85) {
        minP = Math.min(minP, forecast.cycleLow);
      }
    }
    const span = Math.max(maxP - minP, maxP * 0.002, 1e-6);
    minP -= span * 0.08;
    maxP += span * 0.08;
    const maxV = Math.max(1e-6, ...candles.map((c) => c.volume));
    return { minP, maxP, maxV };
  }, [candles, bb20, showBollinger, forecast, showForecast, showCycleBands, clampedPan, orderPreview]);

  const totalSlots = Math.max(1, candles.length + forecastSlots);
  const stepX = plotW / totalSlots;
  const bodyW = Math.max(2.4, Math.min(13, stepX * 0.66));

  const xForIdx = (idx: number) => padL + (idx + 0.5) * stepX;
  const yForPrice = (p: number) =>
    padT + (1 - (p - bounds.minP) / Math.max(1e-9, bounds.maxP - bounds.minP)) * priceH;
  const priceForY = (y: number) =>
    bounds.minP + (1 - Math.max(0, Math.min(1, (y - padT) / priceH))) * (bounds.maxP - bounds.minP);
  const yForVol = (v: number) => volTop + volH - (v / bounds.maxV) * volH;

  const xForTime = (ts: number): number => {
    if (candles.length === 0) return padL;
    let bestIdx = 0;
    let bestDiff = Infinity;
    for (let i = 0; i < candles.length; i += 1) {
      const d = Math.abs(candles[i].time - ts);
      if (d < bestDiff) {
        bestDiff = d;
        bestIdx = i;
      }
    }
    return xForIdx(bestIdx);
  };

  const ema9Path = useMemo(() => {
    if (ema9.length < 2) return '';
    return ema9.map((val, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yForPrice(val).toFixed(1)}`).join(' ');
  }, [ema9, bounds, totalSlots, priceH]);

  const ema21Path = useMemo(() => {
    if (ema21.length < 2) return '';
    return ema21.map((val, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yForPrice(val).toFixed(1)}`).join(' ');
  }, [ema21, bounds, totalSlots, priceH]);

  const vwapPath = useMemo(() => {
    if (vwap.length < 2) return '';
    return vwap.map((val, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yForPrice(val).toFixed(1)}`).join(' ');
  }, [vwap, bounds, totalSlots, priceH]);

  const bbPaths = useMemo(() => {
    const valid = bb20
      .map((b, i) => (b ? { i, ...b } : null))
      .filter((x): x is { i: number; upper: number; mid: number; lower: number } => x !== null);
    if (valid.length < 2) return { upper: '', lower: '', fill: '' };
    const upper = valid.map((pt, idx) => `${idx === 0 ? 'M' : 'L'}${xForIdx(pt.i).toFixed(1)},${yForPrice(pt.upper).toFixed(1)}`).join(' ');
    const lower = valid.map((pt, idx) => `${idx === 0 ? 'M' : 'L'}${xForIdx(pt.i).toFixed(1)},${yForPrice(pt.lower).toFixed(1)}`).join(' ');
    const revLower = [...valid]
      .reverse()
      .map((pt) => `L${xForIdx(pt.i).toFixed(1)},${yForPrice(pt.lower).toFixed(1)}`)
      .join(' ');
    return { upper, lower, fill: `${upper} ${revLower} Z` };
  }, [bb20, bounds, totalSlots, priceH]);

  const areaPath = useMemo(() => {
    if (candles.length < 2) return '';
    const topPts = candles.map((c, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yForPrice(c.close).toFixed(1)}`).join(' ');
    const lastX = xForIdx(candles.length - 1).toFixed(1);
    const firstX = xForIdx(0).toFixed(1);
    const baseY = (padT + priceH).toFixed(1);
    return `${topPts} L${lastX},${baseY} L${firstX},${baseY} Z`;
  }, [candles, bounds, totalSlots, priceH]);

  const linePath = useMemo(() => {
    if (candles.length < 2) return '';
    return candles.map((c, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yForPrice(c.close).toFixed(1)}`).join(' ');
  }, [candles, bounds, totalSlots, priceH]);

  const rsiPath = useMemo(() => {
    const pts = rsi14
      .map((val, i) => (val !== null ? { i, val } : null))
      .filter((x): x is { i: number; val: number } => x !== null);
    if (pts.length < 2) return '';
    return pts
      .map((pt, idx) => `${idx === 0 ? 'M' : 'L'}${xForIdx(pt.i).toFixed(1)},${(oscTop + (1 - pt.val / 100) * oscH).toFixed(1)}`)
      .join(' ');
  }, [rsi14, totalSlots, oscTop, oscH]);

  const macdGeom = useMemo(() => {
    const { macd, signal, hist } = macdData;
    if (macd.length < 2) return { macdPath: '', sigPath: '', maxAbs: 1 };
    const maxAbs = Math.max(1e-8, ...macd.map(Math.abs), ...signal.map(Math.abs), ...hist.map(Math.abs));
    const yM = (v: number) => oscTop + oscH / 2 - (v / maxAbs) * (oscH * 0.44);
    const macdPath = macd.map((v, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yM(v).toFixed(1)}`).join(' ');
    const sigPath = signal.map((v, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${yM(v).toFixed(1)}`).join(' ');
    return { macdPath, sigPath, maxAbs };
  }, [macdData, totalSlots, oscTop, oscH]);

  const flowGeom = useMemo(() => {
    const { barDelta, cumFlow } = flowData;
    if (barDelta.length < 2) return { cumPath: '', maxBar: 1 };
    const maxBar = Math.max(1e-8, ...barDelta.map(Math.abs));
    const minC = Math.min(...cumFlow);
    const maxC = Math.max(...cumFlow);
    const spanC = Math.max(1e-8, maxC - minC);
    const cumPath = cumFlow
      .map((v, i) => `${i === 0 ? 'M' : 'L'}${xForIdx(i).toFixed(1)},${(oscTop + (1 - (v - minC) / spanC) * (oscH - 8) + 4).toFixed(1)}`)
      .join(' ');
    return { cumPath, maxBar };
  }, [flowData, totalSlots, oscTop, oscH]);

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
  }, [showMarkers, candles, markers, bounds, totalSlots, priceH]);

  const plottedEvents = useMemo(() => {
    const evs = overlays?.timelineEvents ?? [];
    if (!showEvents || compact || candles.length === 0 || evs.length === 0) return [];
    return evs.slice(0, 10).map((ev, idx) => {
      // Spread events cleanly across the right side if multiple share the same latest timestamp
      const rawX = xForTime(ev.time);
      const cx = Math.max(padL + 18, Math.min(W - padR - 16, rawX - (idx % 4) * 26));
      return { event: ev, cx };
    });
  }, [overlays?.timelineEvents, showEvents, compact, candles, totalSlots]);

  const activeStrategyProfile = useMemo(() => {
    const list = overlays?.strategyBacktests ?? [];
    return list.find((s) => s.id === activeStrategyId) ?? list[0] ?? null;
  }, [overlays?.strategyBacktests, activeStrategyId]);

  const plottedStratTrades = useMemo(() => {
    if (!showStratSignals || !activeStrategyProfile || candles.length === 0) return [];
    const minTs = candles[0].time;
    const maxTs = candles[candles.length - 1].time;
    return activeStrategyProfile.trades
      .filter((tr) => tr.entryTime >= minTs && tr.entryTime <= maxTs)
      .map((tr) => ({
        trade: tr,
        entryX: xForTime(tr.entryTime),
        entryY: yForPrice(Math.min(bounds.maxP, Math.max(bounds.minP, tr.entryPrice))),
        exitX: xForTime(tr.exitTime),
        exitY: yForPrice(Math.min(bounds.maxP, Math.max(bounds.minP, tr.exitPrice))),
      }));
  }, [showStratSignals, activeStrategyProfile, candles, bounds, totalSlots, priceH]);

  const compareOverlay = useMemo(() => {
    if (compareSymbol === 'OFF' || compareCandles.length < 2 || candles.length < 2) return null;
    const slicedCmp = compareCandles.slice(-candles.length);
    if (slicedCmp.length < 2) return null;
    const baseMain = candles[0].close;
    const baseCmp = slicedCmp[0].close;
    if (baseMain <= 0 || baseCmp <= 0) return null;
    const pts = slicedCmp.map((cc, i) => {
      const idx = Math.min(candles.length - 1, i);
      const normPrice = baseMain * (cc.close / baseCmp);
      const clamped = Math.min(bounds.maxP, Math.max(bounds.minP, normPrice));
      return `${i === 0 ? 'M' : 'L'}${xForIdx(idx).toFixed(1)},${yForPrice(clamped).toFixed(1)}`;
    });
    const relPct = ((slicedCmp[slicedCmp.length - 1].close - baseCmp) / baseCmp) * 100;
    return { path: pts.join(' '), relPct };
  }, [compareSymbol, compareCandles, candles, bounds, totalSlots, priceH]);

  const activeIdx = hoverIdx !== null && rawSlice[hoverIdx] ? hoverIdx : rawSlice.length - 1;
  const activeCandle = rawSlice[activeIdx];
  const activeRsi = activeIdx >= 0 ? rsi14[activeIdx] : data?.stats.rsi14Last ?? null;
  const activeMacdHist = activeIdx >= 0 ? macdData.hist[activeIdx] : data?.stats.macdHistLast ?? null;
  const rightMarkersCount = markers.filter((m) => m.hit).length;
  const wrongMarkersCount = markers.filter((m) => !m.hit).length;

  const yGridTicks = useMemo(() => {
    const ticks: number[] = [];
    const steps = compact ? 4 : 5;
    for (let i = 0; i <= steps; i += 1) {
      ticks.push(bounds.minP + ((bounds.maxP - bounds.minP) * i) / steps);
    }
    return ticks;
  }, [bounds, compact]);

  const xLabelIndices = useMemo(() => {
    if (candles.length === 0) return [];
    const count = compact ? 4 : 6;
    const idxs: number[] = [];
    for (let i = 0; i < count; i += 1) {
      const idx = Math.min(candles.length - 1, Math.round((i / Math.max(1, count - 1)) * (candles.length - 1)));
      if (!idxs.includes(idx)) idxs.push(idx);
    }
    return idxs;
  }, [candles.length, compact]);

  // L2 Cumulative Depth Mountain SVG geometry
  const depthSvg = useMemo(() => {
    const bids = orderBook?.bids ?? [];
    const asks = orderBook?.asks ?? [];
    if (bids.length < 2 || asks.length < 2) return null;
    const sortedBids = [...bids].sort((a, b) => a.price - b.price);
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

  // SVG Mouse Handlers (Zoom, Pan, Crosshair, Interactive Drawing Tools)
  function getSvgCoords(e: MouseEvent<SVGSVGElement>): { x: number; y: number; idx: number; price: number } {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * W;
    const y = ((e.clientY - rect.top) / rect.height) * H;
    const rawIdx = Math.floor((x - padL) / stepX);
    const idx = Math.max(0, Math.min(candles.length - 1, rawIdx));
    const price = priceForY(y);
    return { x, y, idx, price };
  }

  function handleWheelZoom(e: WheelEvent<SVGSVGElement>) {
    if (chartMode === 'depth' || totalLen <= 24) return;
    e.preventDefault();
    const delta = e.deltaY > 0 ? 10 : -10;
    setWindowSize((prev) => Math.max(24, Math.min(Math.max(24, totalLen), prev + delta)));
  }

  function handleMouseDown(e: MouseEvent<SVGSVGElement>) {
    if (chartMode === 'depth' || candles.length === 0) return;
    const { y, idx, price } = getSvgCoords(e);
    if (activeTool === 'crosshair') {
      dragRef.current = { startClientX: e.clientX, startPan: clampedPan };
      setIsDragging(true);
      return;
    }
    if (y < padT || y > padT + priceH) return;
    const pt: DrawingPoint = { time: candles[idx].time, price };
    if (activeTool === 'hline') {
      setDrawings((prev) => [...prev, { id: `hl-${Date.now()}`, kind: 'hline', p1: pt }]);
      setActiveTool('crosshair');
      return;
    }
    if (activeTool === 'alert') {
      const curPx = data?.stats.lastPrice ?? candles[candles.length - 1].close;
      setPriceAlerts((prev) => [
        ...prev,
        {
          id: `al-${Date.now()}`,
          price: Number(price.toFixed(price >= 100 ? 2 : price >= 1 ? 4 : 6)),
          direction: price >= curPx ? 'ABOVE' : 'BELOW',
          triggered: false,
        },
      ]);
      setActiveTool('crosshair');
      return;
    }
    if (activeTool === 'long_rr' || activeTool === 'short_rr') {
      const endIdx = Math.min(candles.length - 1, idx + 10);
      setDrawings((prev) => [
        ...prev,
        {
          id: `${activeTool}-${Date.now()}`,
          kind: activeTool,
          p1: pt,
          p2: { time: candles[endIdx].time, price: pt.price },
        },
      ]);
      setActiveTool('crosshair');
      return;
    }
    if (!pendingPoint) {
      setPendingPoint(pt);
    } else {
      setDrawings((prev) => [
        ...prev,
        {
          id: `${activeTool}-${Date.now()}`,
          kind: activeTool,
          p1: pendingPoint,
          p2: pt,
        },
      ]);
      setPendingPoint(null);
      setActiveTool('crosshair');
    }
  }

  function handleMouseMove(e: MouseEvent<SVGSVGElement>) {
    if (chartMode === 'depth' || candles.length === 0) return;
    if (dragRef.current && activeTool === 'crosshair') {
      const dxPx = e.clientX - dragRef.current.startClientX;
      const barShift = Math.round(dxPx / Math.max(4, stepX));
      const nextPan = Math.max(0, Math.min(maxPan, dragRef.current.startPan + barShift));
      setPanOffset(nextPan);
    }
    const { x, y, idx } = getSvgCoords(e);
    if (x >= padL && x <= W - padR && idx >= 0 && idx < candles.length) {
      setHoverIdx(idx);
    } else {
      setHoverIdx(null);
    }
    if (y >= padT && y <= padT + priceH) {
      setHoverPriceY(y);
    } else {
      setHoverPriceY(null);
    }
  }

  function handleMouseUp() {
    dragRef.current = null;
    setIsDragging(false);
  }

  function handleDoubleClick(e: MouseEvent<SVGSVGElement>) {
    if (!onPricePick || chartMode === 'depth' || candles.length === 0) return;
    const { y, price } = getSvgCoords(e);
    if (y >= padT && y <= padT + priceH && price > 0) {
      onPricePick(Number(price.toFixed(price >= 100 ? 2 : price >= 1 ? 4 : 6)));
    }
  }

  const biasBadgeClass =
    signalGate?.overallBias === 'STRONG_BUY' || signalGate?.overallBias === 'BUY'
      ? 'border-[#4fd1b5]/45 bg-[#4fd1b5]/15 text-[#4fd1b5]'
      : signalGate?.overallBias === 'STRONG_SELL' || signalGate?.overallBias === 'SELL'
        ? 'border-rose-400/45 bg-rose-500/15 text-rose-300'
        : 'border-[#e5be67]/40 bg-[#e5be67]/12 text-[#e5be67]';

  return (
    <div className="relative overflow-hidden rounded-xl border border-[#24435a]/85 bg-[#06121d]/90 backdrop-blur-xl shadow-[0_14px_45px_rgba(0,0,0,0.48)]">
      {/* TRADINGVIEW PRO TOP INSTRUMENT, TIMEFRAME, STYLE & ZOOM BAR */}
      <div className="flex flex-wrap items-center justify-between gap-2.5 border-b border-[#1c3548] bg-[#0a1b29]/95 px-3.5 py-2.5">
        <div className="flex flex-wrap items-center gap-3">
          <div>
            <div className="flex items-center gap-2">
              {symbolOptions && onSymbolChange ? (
                <select
                  value={symbol}
                  onChange={(e) => onSymbolChange(e.target.value)}
                  className="rounded border border-[#2a4d66] bg-[#061119] px-2 py-0.5 font-mono text-sm font-bold text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
                >
                  {symbolOptions.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              ) : (
                <span className="font-mono text-base font-bold tracking-tight text-[#edf4f7]">{symbol}</span>
              )}
              <span className="rounded border border-[#e5be67]/35 bg-[#e5be67]/10 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#e5be67]">
                {data?.venue ?? 'Multi-Venue'}
              </span>
              {signalGate && (
                <span className={`rounded border px-1.5 py-0.5 font-mono text-[10px] font-bold ${biasBadgeClass}`}>
                  {signalGate.overallBias.replace('_', ' ')} ({signalGate.score >= 0 ? '+' : ''}
                  {signalGate.score})
                </span>
              )}
            </div>
            <div className="mt-0.5 font-mono text-[10px] text-[#6f8a9c]">
              {chartMode === 'depth'
                ? orderBook?.source ?? 'Live L2 Depth'
                : data?.source ?? 'Syncing live OHLCV feed...'}
              {clampedPan > 0 && <span className="ml-2 text-[#e5be67]">· Panned -{clampedPan} bars</span>}
            </div>
          </div>

          {data && data.stats.lastPrice > 0 && (
            <div className="flex flex-wrap items-center gap-3.5 border-l border-[#1c3548] pl-3 font-mono tabular-nums">
              <div>
                <div className="text-base font-bold text-[#edf4f7]">${formatPriceAdaptive(data.stats.lastPrice)}</div>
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
              {!compact && (
                <>
                  <div className="hidden text-[10px] sm:block">
                    <div className="text-[#6f8a9c]">High / Low</div>
                    <div className="text-[#cfe0e8]">
                      ${formatPriceAdaptive(data.stats.high24h)} / ${formatPriceAdaptive(data.stats.low24h)}
                    </div>
                  </div>
                  <div className="hidden text-[10px] md:block">
                    <div className="text-[#6f8a9c]">Vol / POC</div>
                    <div className="text-[#cfe0e8]">
                      {formatCompactVol(data.stats.volume)} ·{' '}
                      <span className="text-[#e5be67]">
                        {overlays?.volumeProfile.pocPrice
                          ? `$${formatPriceAdaptive(overlays.volumeProfile.pocPrice)}`
                          : data.stats.vwapLast
                            ? `$${formatPriceAdaptive(data.stats.vwapLast)}`
                            : '—'}
                      </span>
                    </div>
                  </div>
                </>
              )}
            </div>
          )}
        </div>

        {/* Timeframe + 5 Chart Styles + Zoom / Reset / Fullscreen */}
        <div className="flex flex-wrap items-center gap-1.5">
          <div className="flex items-center rounded-md border border-[#1d364a] bg-[#061119] p-0.5 font-mono text-[10px]">
            {TIMEFRAMES.map((tf) => (
              <button
                key={tf}
                type="button"
                onClick={() => onIntervalChange(tf)}
                className={`rounded px-1.5 py-1 font-semibold transition ${
                  interval === tf ? 'bg-[#e5be67] text-[#061119]' : 'text-[#8ea6b5] hover:text-[#edf4f7]'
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
                ['heikin', 'HA', Flame],
                ['hollow', 'Hollow', Sparkles],
                ['area', 'Area', Activity],
                ['depth', 'Depth', Layers],
              ] as const
            ).map(([id, label, Icon]) => (
              <button
                key={id}
                type="button"
                onClick={() => setChartMode(id)}
                className={`inline-flex items-center gap-1 rounded px-1.5 py-1 font-medium transition ${
                  chartMode === id ? 'bg-[#153549] text-[#4fd1b5]' : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                }`}
              >
                <Icon className="h-3 w-3" />
                <span className={compact && id !== 'candles' && id !== 'depth' ? 'hidden sm:inline' : ''}>{label}</span>
              </button>
            ))}
          </div>

          {!compact && chartMode !== 'depth' && (
            <select
              value={compareSymbol}
              onChange={(e) => setCompareSymbol(e.target.value)}
              title="TradingView Relative % Symbol Compare Overlay"
              className="rounded-md border border-[#24435a] bg-[#061119] px-2 py-1 font-mono text-[10px] text-[#cfe0e8] focus:border-[#e5be67] focus:outline-none"
            >
              {COMPARE_CANDIDATES.filter((c) => c === 'OFF' || c !== symbol).map((c) => (
                <option key={c} value={c}>
                  {c === 'OFF' ? '+ Compare' : `vs ${c}`}
                </option>
              ))}
            </select>
          )}

          {chartMode !== 'depth' && (
            <div className="flex items-center rounded-md border border-[#1d364a] bg-[#061119] p-0.5">
              <button
                type="button"
                onClick={() => setWindowSize((w) => Math.max(24, w - 16))}
                className="rounded p-1 text-[#8ea6b5] hover:bg-[#132c3d] hover:text-[#edf4f7]"
                title="Zoom In (Mouse Wheel Up)"
              >
                <ZoomIn className="h-3 w-3" />
              </button>
              <button
                type="button"
                onClick={() => setWindowSize((w) => Math.min(Math.max(24, totalLen), w + 16))}
                className="rounded p-1 text-[#8ea6b5] hover:bg-[#132c3d] hover:text-[#edf4f7]"
                title="Zoom Out (Mouse Wheel Down)"
              >
                <ZoomOut className="h-3 w-3" />
              </button>
              <button
                type="button"
                onClick={() => {
                  setWindowSize(Math.max(24, totalLen));
                  setPanOffset(0);
                }}
                className="rounded p-1 text-[#8ea6b5] hover:bg-[#132c3d] hover:text-[#e5be67]"
                title="Fit All Candles"
              >
                <RotateCcw className="h-3 w-3" />
              </button>
            </div>
          )}

          {onToggleExpand && (
            <button
              type="button"
              onClick={onToggleExpand}
              className="rounded-md border border-[#24435a] bg-[#0a1c2a] p-1.5 text-[#cfe0e8] transition hover:border-[#4fd1b5] hover:text-[#4fd1b5]"
              title={isExpanded ? 'Exit Fullscreen TradingView' : 'Expand Fullscreen TradingView'}
            >
              {isExpanded ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
            </button>
          )}

          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            className="rounded-md border border-[#24435a] bg-[#0a1c2a] p-1.5 text-[#cfe0e8] transition hover:border-[#e5be67] disabled:opacity-50"
            title="Refresh live candles, depth & Aureon overlays"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin text-[#e5be67]' : 'text-[#8ea6b5]'}`} />
          </button>
        </div>
      </div>

      {/* LIVE OHLCV CROSSHAIR + AUREON PROPRIETARY INDICATOR OVERLAYS BAR */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#162d3e] bg-[#061119]/85 px-3.5 py-1.5 font-mono text-[10px] tabular-nums">
        <div className="flex flex-wrap items-center gap-2 text-[#8ea6b5]">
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
                  RSI <strong>{activeRsi.toFixed(1)}</strong>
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
              { label: 'VWAP', active: showVwap, toggle: () => setShowVwap(!showVwap) },
              { label: 'BB 20,2σ', active: showBollinger, toggle: () => setShowBollinger(!showBollinger) },
              { label: 'VPVR', active: showVpvr, toggle: () => setShowVpvr(!showVpvr) },
              { label: 'φ Bands', active: showPhiBands, toggle: () => setShowPhiBands(!showPhiBands) },
              { label: 'Whale Walls', active: showLiquidityWalls, toggle: () => setShowLiquidityWalls(!showLiquidityWalls) },
              { label: 'Forecast', active: showForecast, toggle: () => setShowForecast(!showForecast) },
              {
                label: `Hits (${rightMarkersCount}✓/${wrongMarkersCount}✕)`,
                active: showMarkers,
                toggle: () => setShowMarkers(!showMarkers),
              },
              {
                label: `Strat (${activeStrategyProfile?.trades.length ?? 0})`,
                active: showStratSignals,
                toggle: () => setShowStratSignals(!showStratSignals),
              },
              { label: 'Events', active: showEvents, toggle: () => setShowEvents(!showEvents) },
              { label: 'Cycle H/L', active: showCycleBands, toggle: () => setShowCycleBands(!showCycleBands) },
              {
                label: `Osc: ${oscillator}`,
                active: oscillator !== 'OFF',
                toggle: () =>
                  setOscillator(
                    oscillator === 'RSI'
                      ? 'MACD'
                      : oscillator === 'MACD'
                        ? 'FLOW'
                        : oscillator === 'FLOW'
                          ? 'OFF'
                          : 'RSI'
                  ),
              },
            ].map((btn) => (
              <button
                key={btn.label}
                type="button"
                onClick={btn.toggle}
                className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-[9.5px] transition ${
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

      {/* MAIN WORKSPACE BODY: TRADINGVIEW LEFT DRAWING RAIL + INTERACTIVE SVG CANVAS */}
      <div className="flex bg-[#050f18]">
        {/* Classic TradingView Left Vertical Drawing Tools Rail */}
        {!compact && chartMode !== 'depth' && (
          <div className="flex w-10 shrink-0 flex-col items-center justify-between border-r border-[#162d3e] bg-[#071420]/95 py-2">
            <div className="flex flex-col items-center gap-1.5">
              {(
                [
                  ['crosshair', 'Crosshair / Drag Pan (Esc)', Crosshair],
                  ['trendline', 'Trendline (Click 2 Points)', TrendingUp],
                  ['hline', 'Horizontal S/R Line (Click Price)', Minus],
                  ['fib', 'Aureon φ Fibonacci Retracement (2 Points)', GitBranch],
                  ['long_rr', 'TradingView Long Position R:R Box (Click Entry)', ArrowUpRight],
                  ['short_rr', 'TradingView Short Position R:R Box (Click Entry)', ArrowDownRight],
                  ['alert', 'Set Crossing Price Alert Line (Click Price)', Bell],
                  ['measure', 'Price & Bar Ruler (2 Points)', Ruler],
                ] as const
              ).map(([id, title, Icon]) => (
                <button
                  key={id}
                  type="button"
                  onClick={() => {
                    setActiveTool(id);
                    setPendingPoint(null);
                  }}
                  title={title}
                  className={`flex h-7 w-7 items-center justify-center rounded-md border transition ${
                    activeTool === id
                      ? 'border-[#e5be67]/70 bg-[#e5be67]/15 text-[#e5be67] shadow-[0_0_12px_rgba(229,190,103,0.2)]'
                      : 'border-transparent text-[#7d97a8] hover:border-[#24435a] hover:bg-[#0d2232] hover:text-[#edf4f7]'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                </button>
              ))}
            </div>

            <div className="flex flex-col items-center gap-1 border-t border-[#162d3e] pt-2">
              <button
                type="button"
                disabled={drawings.length === 0}
                onClick={() => setDrawings((prev) => prev.slice(0, -1))}
                title="Undo Last Drawing"
                className="flex h-7 w-7 items-center justify-center rounded-md text-[#7d97a8] transition hover:bg-[#0d2232] hover:text-[#edf4f7] disabled:opacity-30"
              >
                <Undo2 className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                disabled={drawings.length === 0 && priceAlerts.length === 0}
                onClick={() => {
                  setDrawings([]);
                  setPriceAlerts([]);
                  setPendingPoint(null);
                }}
                title={`Clear All Drawings (${drawings.length}) & Alerts (${priceAlerts.length})`}
                className="flex h-7 w-7 items-center justify-center rounded-md text-[#7d97a8] transition hover:bg-rose-500/15 hover:text-rose-300 disabled:opacity-30"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}

        {/* INTERACTIVE CHART CANVAS */}
        <div className="relative min-w-0 flex-1 p-1.5">
          {activeTool !== 'crosshair' && chartMode !== 'depth' && (
            <div className="pointer-events-none absolute left-3 top-2.5 z-20 rounded border border-[#e5be67]/50 bg-[#081724]/95 px-2.5 py-1 font-mono text-[10px] text-[#e5be67] shadow-lg">
              TOOL: <strong>{activeTool.toUpperCase()}</strong> —{' '}
              {activeTool === 'hline' || activeTool === 'alert'
                ? 'Click any price level on chart'
                : activeTool === 'long_rr' || activeTool === 'short_rr'
                  ? 'Click entry candle to drop 2.0R Position Box'
                  : pendingPoint
                    ? 'Click second anchor point (Esc to cancel)'
                    : 'Click first anchor point on chart'}
            </div>
          )}

          {priceAlerts.some((a) => a.triggered) && (
            <div className="absolute right-24 top-2.5 z-20 flex items-center gap-2 rounded-md border border-cyan-400/60 bg-[#062235]/95 px-2.5 py-1 font-mono text-[10px] text-cyan-200 shadow-lg">
              <Bell className="h-3 w-3 animate-pulse text-cyan-300" />
              <span>
                PRICE ALERT TRIGGERED ({priceAlerts.filter((a) => a.triggered).map((a) => `$${formatPriceAdaptive(a.price)}`).join(', ')})
              </span>
              <button
                type="button"
                onClick={() => setPriceAlerts((prev) => prev.filter((a) => !a.triggered))}
                className="rounded bg-cyan-500/20 px-1.5 py-0.5 text-[9px] text-cyan-100 hover:bg-cyan-500/35"
              >
                Dismiss
              </button>
            </div>
          )}

          {compareOverlay && chartMode !== 'depth' && (
            <div className="pointer-events-none absolute right-24 top-2.5 z-10 rounded border border-amber-400/40 bg-[#081724]/90 px-2 py-0.5 font-mono text-[10px] text-amber-200">
              COMPARE vs {compareSymbol}: {compareOverlay.relPct >= 0 ? '+' : ''}
              {compareOverlay.relPct.toFixed(2)}%
            </div>
          )}

          {chartMode === 'depth' ? (
            depthSvg ? (
              <svg viewBox={`0 0 ${W} 300`} className={`${compact ? 'h-[260px]' : 'h-[330px]'} w-full select-none`}>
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
              className={`${
                isExpanded
                  ? hasOsc
                    ? 'h-[540px]'
                    : 'h-[470px]'
                  : compact
                    ? hasOsc
                      ? 'h-[325px]'
                      : 'h-[270px]'
                    : hasOsc
                      ? 'h-[430px]'
                      : 'h-[365px]'
              } w-full select-none ${
                activeTool !== 'crosshair'
                  ? 'cursor-crosshair'
                  : isDragging
                    ? 'cursor-grabbing'
                    : 'cursor-crosshair'
              }`}
              onWheel={handleWheelZoom}
              onMouseDown={handleMouseDown}
              onMouseUp={handleMouseUp}
              onDoubleClick={handleDoubleClick}
              onMouseLeave={() => {
                handleMouseUp();
                setHoverIdx(null);
                setHoverPriceY(null);
                setHoveredMarker(null);
                setHoveredEvent(null);
              }}
              onMouseMove={handleMouseMove}
            >
              <defs>
                <linearGradient id={`fusionAreaFill-${symbol}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#4fd1b5" stopOpacity="0.32" />
                  <stop offset="100%" stopColor="#4fd1b5" stopOpacity="0.01" />
                </linearGradient>
                <linearGradient id={`forecastConeUp-${symbol}`} x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stopColor="#4fd1b5" stopOpacity="0.34" />
                  <stop offset="100%" stopColor="#e5be67" stopOpacity="0.08" />
                </linearGradient>
                <linearGradient id={`forecastConeDown-${symbol}`} x1="0" y1="0" x2="1" y2="0">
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

              {/* VISIBLE RANGE VOLUME PROFILE (VPVR) — Right Edge Institutional Volume Histogram + POC */}
              {showVpvr && overlays?.volumeProfile && overlays.volumeProfile.bins.length > 0 && (
                <g pointerEvents="none">
                  {overlays.volumeProfile.bins.map((bin, bIdx) => {
                    if (bin.priceHigh < bounds.minP || bin.priceLow > bounds.maxP) return null;
                    const yTop = Math.max(padT, yForPrice(bin.priceHigh));
                    const yBot = Math.min(padT + priceH, yForPrice(bin.priceLow));
                    const h = Math.max(1.5, yBot - yTop - 0.8);
                    const maxBarW = plotW * 0.14;
                    const totalW = (bin.pctOfMax / 100) * maxBarW;
                    const buyW = bin.totalVol > 0 ? totalW * (bin.buyVol / bin.totalVol) : totalW * 0.5;
                    const sellW = Math.max(0, totalW - buyW);
                    const rightX = W - padR;
                    return (
                      <g key={`vp-${bIdx}`}>
                        <rect
                          x={rightX - totalW}
                          y={yTop}
                          width={sellW}
                          height={h}
                          fill={bin.isPoc ? '#e5be67' : '#f43f5e'}
                          fillOpacity={bin.isPoc ? 0.52 : bin.inValueArea ? 0.24 : 0.11}
                        />
                        <rect
                          x={rightX - buyW}
                          y={yTop}
                          width={buyW}
                          height={h}
                          fill={bin.isPoc ? '#e5be67' : '#4fd1b5'}
                          fillOpacity={bin.isPoc ? 0.62 : bin.inValueArea ? 0.28 : 0.12}
                        />
                      </g>
                    );
                  })}
                  {overlays.volumeProfile.pocPrice &&
                    overlays.volumeProfile.pocPrice >= bounds.minP &&
                    overlays.volumeProfile.pocPrice <= bounds.maxP && (
                      <g>
                        <line
                          x1={padL}
                          y1={yForPrice(overlays.volumeProfile.pocPrice)}
                          x2={W - padR}
                          y2={yForPrice(overlays.volumeProfile.pocPrice)}
                          stroke="#e5be67"
                          strokeOpacity="0.65"
                          strokeWidth="1.1"
                          strokeDasharray="6 3"
                        />
                        <text
                          x={W - padR - 4}
                          y={yForPrice(overlays.volumeProfile.pocPrice) - 3}
                          textAnchor="end"
                          fill="#e5be67"
                          fontSize="8.2"
                          fontWeight="700"
                          fontFamily="JetBrains Mono, monospace"
                        >
                          VPVR POC ${formatPriceAdaptive(overlays.volumeProfile.pocPrice)}
                        </text>
                      </g>
                    )}
                </g>
              )}

              {/* AUREON φ GOLDEN RATIO HARMONIC BANDS */}
              {showPhiBands && overlays?.phiHarmonicLevels && overlays.phiHarmonicLevels.length > 0 && (
                <g pointerEvents="none">
                  {overlays.phiHarmonicLevels.map((lvl) => {
                    if (lvl.price < bounds.minP || lvl.price > bounds.maxP) return null;
                    const y = yForPrice(lvl.price);
                    const stroke =
                      lvl.kind === 'GOLDEN_POCKET'
                        ? '#e5be67'
                        : lvl.kind === 'SUPPORT'
                          ? '#4fd1b5'
                          : '#a78bfa';
                    return (
                      <g key={`phi-${lvl.ratio}`}>
                        <line
                          x1={padL}
                          y1={y}
                          x2={W - padR}
                          y2={y}
                          stroke={stroke}
                          strokeOpacity={lvl.kind === 'GOLDEN_POCKET' ? 0.55 : 0.3}
                          strokeWidth={lvl.kind === 'GOLDEN_POCKET' ? 1.15 : 0.85}
                          strokeDasharray="5 4"
                        />
                        <text
                          x={padL + 6}
                          y={y - 3}
                          fill={stroke}
                          fontSize="8.2"
                          fontFamily="JetBrains Mono, monospace"
                        >
                          {lvl.label} · ${formatPriceAdaptive(lvl.price)}
                        </text>
                      </g>
                    );
                  })}
                </g>
              )}

              {/* BOOKMAP / KRAKEN PRO L2 INSTITUTIONAL LIQUIDITY WALLS */}
              {showLiquidityWalls && overlays?.liquidityWalls && overlays.liquidityWalls.length > 0 && (
                <g pointerEvents="none">
                  {overlays.liquidityWalls.map((wall, wIdx) => {
                    if (wall.price < bounds.minP || wall.price > bounds.maxP) return null;
                    const y = yForPrice(wall.price);
                    const wallW = Math.min(plotW * 0.34, Math.max(48, (wall.sharePct / 100) * plotW * 0.75));
                    const isBid = wall.side === 'BID';
                    return (
                      <g key={`lw-${wIdx}`}>
                        <rect
                          x={W - padR - wallW}
                          y={y - 3.5}
                          width={wallW}
                          height={7}
                          rx="2"
                          fill={isBid ? '#4fd1b5' : '#f43f5e'}
                          fillOpacity="0.22"
                          stroke={isBid ? '#4fd1b5' : '#fb7185'}
                          strokeOpacity="0.45"
                          strokeWidth="0.6"
                        />
                        <text
                          x={W - padR - wallW - 4}
                          y={y + 2.5}
                          textAnchor="end"
                          fill={isBid ? '#4fd1b5' : '#fda4af'}
                          fontSize="7.8"
                          fontFamily="JetBrains Mono, monospace"
                        >
                          {isBid ? 'BID WALL' : 'ASK WALL'} ${formatCompactVol(wall.notionalUsd)} ({wall.sharePct}%)
                        </text>
                      </g>
                    );
                  })}
                </g>
              )}

              {/* Bollinger Bands (20, 2σ) Channel */}
              {showBollinger && bbPaths.fill && (
                <g>
                  <path d={bbPaths.fill} fill="#38bdf8" fillOpacity="0.06" />
                  <path d={bbPaths.upper} fill="none" stroke="#38bdf8" strokeOpacity="0.42" strokeWidth="1" strokeDasharray="3 3" />
                  <path d={bbPaths.lower} fill="none" stroke="#38bdf8" strokeOpacity="0.42" strokeWidth="1" strokeDasharray="3 3" />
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
                    strokeOpacity="0.4"
                    strokeWidth="1"
                    strokeDasharray="4 4"
                  />
                  <text x={padL + 6} y={yForPrice(forecast.cycleHigh) - 4} fill="#e5be67" fontSize="8.2" fontFamily="JetBrains Mono, monospace">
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
                    strokeOpacity="0.4"
                    strokeWidth="1"
                    strokeDasharray="4 4"
                  />
                  <text x={padL + 6} y={yForPrice(forecast.cycleLow) - 4} fill="#4fd1b5" fontSize="8.2" fontFamily="JetBrains Mono, monospace">
                    CYCLE LOW ${formatPriceAdaptive(forecast.cycleLow)}
                  </text>
                </g>
              )}

              {/* ORDER TICKET TP / SL / ENTRY RISK-REWARD BRACKET ZONES ON CHART */}
              {orderPreview && orderPreview.entryPrice >= bounds.minP && orderPreview.entryPrice <= bounds.maxP && (() => {
                const yEnt = yForPrice(orderPreview.entryPrice);
                const yTp =
                  orderPreview.tpPrice && orderPreview.tpPrice >= bounds.minP && orderPreview.tpPrice <= bounds.maxP
                    ? yForPrice(orderPreview.tpPrice)
                    : null;
                const ySl =
                  orderPreview.slPrice && orderPreview.slPrice >= bounds.minP && orderPreview.slPrice <= bounds.maxP
                    ? yForPrice(orderPreview.slPrice)
                    : null;
                const zoneX = padL + plotW * 0.56;
                const zoneW = W - padR - zoneX;
                return (
                  <g pointerEvents="none">
                    {yTp !== null && (
                      <>
                        <rect
                          x={zoneX}
                          y={Math.min(yEnt, yTp)}
                          width={zoneW}
                          height={Math.max(2, Math.abs(yTp - yEnt))}
                          fill="#4fd1b5"
                          fillOpacity="0.09"
                        />
                        <line x1={padL} y1={yTp} x2={W - padR} y2={yTp} stroke="#4fd1b5" strokeWidth="1.2" strokeDasharray="5 3" />
                        <rect x={W - padR + 2} y={yTp - 8} width={padR - 5} height={15} rx="3" fill="#065f46" stroke="#4fd1b5" strokeWidth="0.7" />
                        <text x={W - padR + 6} y={yTp + 2.5} fill="#a7f3d0" fontSize="8" fontWeight="700" fontFamily="JetBrains Mono, monospace">
                          TP {formatPriceAdaptive(orderPreview.tpPrice!)}
                        </text>
                      </>
                    )}
                    {ySl !== null && (
                      <>
                        <rect
                          x={zoneX}
                          y={Math.min(yEnt, ySl)}
                          width={zoneW}
                          height={Math.max(2, Math.abs(ySl - yEnt))}
                          fill="#f43f5e"
                          fillOpacity="0.09"
                        />
                        <line x1={padL} y1={ySl} x2={W - padR} y2={ySl} stroke="#fb7185" strokeWidth="1.2" strokeDasharray="5 3" />
                        <rect x={W - padR + 2} y={ySl - 8} width={padR - 5} height={15} rx="3" fill="#881337" stroke="#fb7185" strokeWidth="0.7" />
                        <text x={W - padR + 6} y={ySl + 2.5} fill="#fecdd3" fontSize="8" fontWeight="700" fontFamily="JetBrains Mono, monospace">
                          SL {formatPriceAdaptive(orderPreview.slPrice!)}
                        </text>
                      </>
                    )}
                    <line x1={padL} y1={yEnt} x2={W - padR} y2={yEnt} stroke="#38bdf8" strokeWidth="1" strokeDasharray="3 3" />
                  </g>
                );
              })()}

              {/* Area Mode OR Candlesticks (Standard / Heikin-Ashi / Hollow) */}
              {chartMode === 'area' ? (
                <>
                  <path d={areaPath} fill={`url(#fusionAreaFill-${symbol})`} />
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
                  const isHollowUp = chartMode === 'hollow' && isUp;
                  return (
                    <g key={c.time}>
                      <line x1={cx} y1={yHigh} x2={cx} y2={yLow} stroke={color} strokeWidth="1.2" opacity="0.92" />
                      <rect
                        x={cx - bodyW / 2}
                        y={bodyTop}
                        width={bodyW}
                        height={bodyHeight}
                        fill={isHollowUp ? '#050f18' : color}
                        stroke={color}
                        strokeWidth={isHollowUp ? 1.25 : 0.4}
                        fillOpacity={isHollowUp ? 1 : 0.88}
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

              {/* EMA 9, EMA 21 & Session VWAP Curves */}
              {showEma && ema9Path && (
                <path d={ema9Path} fill="none" stroke="#4fd1b5" strokeWidth="1.35" strokeOpacity="0.88" />
              )}
              {showEma && ema21Path && (
                <path d={ema21Path} fill="none" stroke="#e5be67" strokeWidth="1.35" strokeOpacity="0.88" />
              )}
              {showVwap && vwapPath && (
                <path d={vwapPath} fill="none" stroke="#c084fc" strokeWidth="1.25" strokeOpacity="0.82" strokeDasharray="4 2" />
              )}
              {compareOverlay && (
                <path d={compareOverlay.path} fill="none" stroke="#f59e0b" strokeWidth="1.6" strokeOpacity="0.88" strokeDasharray="6 3" />
              )}

              {/* ACTIVE CROSSING PRICE ALERTS ON CHART */}
              {priceAlerts.map((al) => {
                if (al.price < bounds.minP || al.price > bounds.maxP) return null;
                const y = yForPrice(al.price);
                return (
                  <g key={al.id} pointerEvents="none">
                    <line
                      x1={padL}
                      y1={y}
                      x2={W - padR}
                      y2={y}
                      stroke={al.triggered ? '#22d3ee' : '#38bdf8'}
                      strokeWidth="1.25"
                      strokeDasharray="3 3"
                    />
                    <rect
                      x={W - padR + 2}
                      y={y - 8}
                      width={padR - 5}
                      height={15}
                      rx="3"
                      fill={al.triggered ? '#155e75' : '#0c4a6e'}
                      stroke="#22d3ee"
                      strokeWidth="0.7"
                    />
                    <text
                      x={W - padR + 5}
                      y={y + 2.5}
                      fill="#cffafe"
                      fontSize="7.8"
                      fontWeight="700"
                      fontFamily="JetBrains Mono, monospace"
                    >
                      🔔 {formatPriceAdaptive(al.price)}
                    </text>
                  </g>
                );
              })}

              {/* USER-DRAWN TRADINGVIEW ANNOTATIONS (Trendlines, H-Lines, φ Fib Retracements, Measure Boxes) */}
              {drawings.map((dr) => {
                if (dr.kind === 'hline') {
                  if (dr.p1.price < bounds.minP || dr.p1.price > bounds.maxP) return null;
                  const y = yForPrice(dr.p1.price);
                  return (
                    <g key={dr.id}>
                      <line x1={padL} y1={y} x2={W - padR} y2={y} stroke="#f59e0b" strokeWidth="1.4" strokeDasharray="5 3" />
                      <rect x={W - padR + 2} y={y - 8} width={padR - 5} height={15} rx="3" fill="#92400e" stroke="#fbbf24" strokeWidth="0.7" />
                      <text x={W - padR + 6} y={y + 2.5} fill="#fef3c7" fontSize="8" fontWeight="700" fontFamily="JetBrains Mono, monospace">
                        {formatPriceAdaptive(dr.p1.price)}
                      </text>
                    </g>
                  );
                }
                if (!dr.p2) return null;
                const x1 = xForTime(dr.p1.time);
                const y1 = yForPrice(dr.p1.price);
                const x2 = xForTime(dr.p2.time);
                const y2 = yForPrice(dr.p2.price);

                if (dr.kind === 'trendline') {
                  return (
                    <g key={dr.id}>
                      <line x1={x1} y1={y1} x2={x2} y2={y2} stroke="#38bdf8" strokeWidth="1.8" />
                      <circle cx={x1} cy={y1} r="3" fill="#38bdf8" />
                      <circle cx={x2} cy={y2} r="3" fill="#38bdf8" />
                    </g>
                  );
                }
                if (dr.kind === 'fib') {
                  const leftX = Math.min(x1, x2);
                  const rightX = Math.max(x1, x2, leftX + 60);
                  const spanP = dr.p2.price - dr.p1.price;
                  const y382 = yForPrice(dr.p1.price + spanP * 0.382);
                  const y618 = yForPrice(dr.p1.price + spanP * 0.618);
                  return (
                    <g key={dr.id}>
                      <rect
                        x={leftX}
                        y={Math.min(y382, y618)}
                        width={rightX - leftX}
                        height={Math.abs(y618 - y382)}
                        fill="#e5be67"
                        fillOpacity="0.1"
                      />
                      {FIB_RATIOS.map((r) => {
                        const lvlP = dr.p1.price + spanP * r;
                        const y = yForPrice(lvlP);
                        const isPhi = r === 0.618 || r === 0.382;
                        return (
                          <g key={r}>
                            <line
                              x1={leftX}
                              y1={y}
                              x2={rightX}
                              y2={y}
                              stroke={isPhi ? '#e5be67' : '#64748b'}
                              strokeWidth={isPhi ? 1.25 : 0.85}
                              strokeDasharray={isPhi ? '4 2' : '2 3'}
                            />
                            <text
                              x={rightX + 3}
                              y={y + 3}
                              fill={isPhi ? '#e5be67' : '#94a3b8'}
                              fontSize="8"
                              fontFamily="JetBrains Mono, monospace"
                            >
                              {(r * 100).toFixed(1)}%{r === 0.618 ? ' φ' : ''} ({formatPriceAdaptive(lvlP)})
                            </text>
                          </g>
                        );
                      })}
                    </g>
                  );
                }
                if (dr.kind === 'long_rr' || dr.kind === 'short_rr') {
                  const isLong = dr.kind === 'long_rr';
                  const tpPrice = dr.p1.price * (isLong ? 1.016 : 0.984);
                  const slPrice = dr.p1.price * (isLong ? 0.992 : 1.008);
                  const yEnt = yForPrice(dr.p1.price);
                  const yTp = Math.max(padT, Math.min(padT + priceH, yForPrice(tpPrice)));
                  const ySl = Math.max(padT, Math.min(padT + priceH, yForPrice(slPrice)));
                  const boxLeft = x1;
                  const boxW = Math.max(66, Math.min(W - padR - boxLeft, Math.abs(x2 - x1) || 88));
                  return (
                    <g key={dr.id}>
                      <rect
                        x={boxLeft}
                        y={Math.min(yEnt, yTp)}
                        width={boxW}
                        height={Math.max(4, Math.abs(yTp - yEnt))}
                        fill="#4fd1b5"
                        fillOpacity="0.2"
                        stroke="#4fd1b5"
                        strokeWidth="1"
                      />
                      <rect
                        x={boxLeft}
                        y={Math.min(yEnt, ySl)}
                        width={boxW}
                        height={Math.max(4, Math.abs(ySl - yEnt))}
                        fill="#f43f5e"
                        fillOpacity="0.2"
                        stroke="#fb7185"
                        strokeWidth="1"
                      />
                      <line x1={boxLeft} y1={yEnt} x2={boxLeft + boxW} y2={yEnt} stroke="#edf4f7" strokeWidth="1.3" />
                      <text
                        x={boxLeft + 4}
                        y={Math.min(yEnt, yTp) + 10}
                        fill="#a7f3d0"
                        fontSize="8"
                        fontWeight="700"
                        fontFamily="JetBrains Mono, monospace"
                      >
                        {isLong ? 'LONG' : 'SHORT'} 2.0R (+1.6% / -0.8%)
                      </text>
                    </g>
                  );
                }

                // Measure / Price Range Box
                const diffP = dr.p2.price - dr.p1.price;
                const diffPct = dr.p1.price > 0 ? (diffP / dr.p1.price) * 100 : 0;
                const isGain = diffP >= 0;
                const rx = Math.min(x1, x2);
                const ry = Math.min(y1, y2);
                const rw = Math.max(8, Math.abs(x2 - x1));
                const rh = Math.max(8, Math.abs(y2 - y1));
                const bars = Math.max(1, Math.round(rw / Math.max(2, stepX)));
                return (
                  <g key={dr.id}>
                    <rect
                      x={rx}
                      y={ry}
                      width={rw}
                      height={rh}
                      fill={isGain ? '#4fd1b5' : '#f43f5e'}
                      fillOpacity="0.16"
                      stroke={isGain ? '#4fd1b5' : '#fb7185'}
                      strokeWidth="1.2"
                    />
                    <rect
                      x={rx + rw / 2 - 58}
                      y={ry - 18}
                      width={116}
                      height={16}
                      rx="3"
                      fill={isGain ? '#065f46' : '#881337'}
                      stroke={isGain ? '#4fd1b5' : '#fb7185'}
                      strokeWidth="0.8"
                    />
                    <text
                      x={rx + rw / 2}
                      y={ry - 7}
                      textAnchor="middle"
                      fill="#edf4f7"
                      fontSize="8.5"
                      fontWeight="700"
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {diffPct >= 0 ? '+' : ''}
                      {diffPct.toFixed(2)}% · {bars} bars
                    </text>
                  </g>
                );
              })}

              {/* LIVE RUBBER-BAND PREVIEW WHILE DRAWING SECOND POINT */}
              {pendingPoint && hoverIdx !== null && hoverPriceY !== null && candles[hoverIdx] && (
                <line
                  x1={xForTime(pendingPoint.time)}
                  y1={yForPrice(pendingPoint.price)}
                  x2={xForIdx(hoverIdx)}
                  y2={hoverPriceY}
                  stroke="#e5be67"
                  strokeWidth="1.4"
                  strokeDasharray="4 3"
                  pointerEvents="none"
                />
              )}

              {/* DEDICATED OSCILLATOR SUB-PANE (RSI-14 | MACD 12,26,9 | AUREON ENERGY FLOW DELTA) */}
              {hasOsc && (
                <g>
                  <line x1={padL} y1={oscTop - 6} x2={W - padR} y2={oscTop - 6} stroke="#162e40" strokeWidth="1" />
                  {oscillator === 'RSI' ? (
                    <>
                      <rect
                        x={padL}
                        y={oscTop + 0.3 * oscH}
                        width={plotW}
                        height={0.4 * oscH}
                        fill="#38bdf8"
                        fillOpacity="0.04"
                      />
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
                  ) : oscillator === 'MACD' ? (
                    <>
                      <text x={padL + 4} y={oscTop + 7} fill="#e5be67" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                        MACD (12, 26, 9)
                      </text>
                      <line x1={padL} y1={oscTop + oscH / 2} x2={W - padR} y2={oscTop + oscH / 2} stroke="#1d3548" strokeWidth="1" />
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
                            fillOpacity="0.52"
                          />
                        );
                      })}
                      {macdGeom.macdPath && <path d={macdGeom.macdPath} fill="none" stroke="#4fd1b5" strokeWidth="1.3" />}
                      {macdGeom.sigPath && <path d={macdGeom.sigPath} fill="none" stroke="#e5be67" strokeWidth="1.2" />}
                    </>
                  ) : (
                    <>
                      <text x={padL + 4} y={oscTop + 7} fill="#4fd1b5" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                        AUREON ENERGY FLOW DELTA (CVD + BUY/SELL IMBALANCE)
                      </text>
                      <line x1={padL} y1={oscTop + oscH / 2} x2={W - padR} y2={oscTop + oscH / 2} stroke="#1d3548" strokeWidth="1" />
                      {flowData.barDelta.map((dVal, idx) => {
                        const cx = xForIdx(idx);
                        const midY = oscTop + oscH / 2;
                        const barLen = (Math.abs(dVal) / flowGeom.maxBar) * (oscH * 0.42);
                        return (
                          <rect
                            key={`fl-${idx}`}
                            x={cx - bodyW / 2}
                            y={dVal >= 0 ? midY - barLen : midY}
                            width={bodyW}
                            height={Math.max(1, barLen)}
                            fill={dVal >= 0 ? '#4fd1b5' : '#f43f5e'}
                            fillOpacity="0.45"
                          />
                        );
                      })}
                      {flowGeom.cumPath && <path d={flowGeom.cumPath} fill="none" stroke="#e5be67" strokeWidth="1.45" />}
                    </>
                  )}
                </g>
              )}

              {/* Live Prediction Forecast Cone (Forward Projection) */}
              {showForecast && forecast && clampedPan === 0 && candles.length > 0 && (() => {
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
                    <path
                      d={conePath}
                      fill={isBull ? `url(#forecastConeUp-${symbol})` : `url(#forecastConeDown-${symbol})`}
                    />
                    <line
                      x1={startX}
                      y1={startY}
                      x2={endX}
                      y2={targetY}
                      stroke={isBull ? '#e5be67' : '#f43f5e'}
                      strokeWidth="1.8"
                      strokeDasharray="4 3"
                    />
                    <circle cx={endX} cy={targetY} r="4" fill={isBull ? '#e5be67' : '#f43f5e'} stroke="#061119" strokeWidth="1.5" />
                    <rect x={W - padR + 2} y={targetY - 9} width={padR - 5} height={17} rx="3" fill={isBull ? '#e5be67' : '#f43f5e'} />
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
                      strokeOpacity="0.45"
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
                      strokeWidth="0.9"
                    />
                    <text
                      x={W - padR + 6}
                      y={yLast + 3}
                      fill="#edf4f7"
                      fontSize="8.8"
                      fontWeight="700"
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {formatPriceAdaptive(lastC.close)}
                    </text>
                  </g>
                );
              })()}

              {/* WALK-FORWARD STRATEGY TESTER BACKTEST ENTRY (▲/▼) & EXIT (◆) SIGNALS */}
              {plottedStratTrades.map(({ trade, entryX, entryY, exitX, exitY }) => {
                const isLong = trade.side === 'LONG';
                const isWin = trade.netPct > 0;
                return (
                  <g
                    key={trade.id}
                    className="cursor-pointer"
                    onMouseEnter={() => setHoveredStratTrade(trade)}
                    onMouseLeave={() => setHoveredStratTrade(null)}
                  >
                    <line
                      x1={entryX}
                      y1={entryY}
                      x2={exitX}
                      y2={exitY}
                      stroke={isWin ? '#4fd1b5' : '#fb7185'}
                      strokeOpacity="0.55"
                      strokeWidth="1.1"
                      strokeDasharray="2 2"
                    />
                    <polygon
                      points={
                        isLong
                          ? `${entryX},${entryY + 4} ${entryX - 5},${entryY + 13} ${entryX + 5},${entryY + 13}`
                          : `${entryX},${entryY - 4} ${entryX - 5},${entryY - 13} ${entryX + 5},${entryY - 13}`
                      }
                      fill={isLong ? '#38bdf8' : '#f59e0b'}
                      stroke="#061119"
                      strokeWidth="0.9"
                    />
                    <rect
                      x={exitX - 3}
                      y={exitY - 3}
                      width={6}
                      height={6}
                      transform={`rotate(45 ${exitX} ${exitY})`}
                      fill={isWin ? '#4fd1b5' : '#f43f5e'}
                      stroke="#061119"
                      strokeWidth="0.8"
                    />
                  </g>
                );
              })}

              {/* Plotted Historical Right (✓) & Wrong (✕) Prediction Markers */}
              {plottedMarkers.map(({ marker, cx, cy }) => (
                <g key={marker.id} className="cursor-pointer" onMouseEnter={() => setHoveredMarker(marker)}>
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

              {/* TRADINGVIEW BOTTOM-AXIS EVENT PINS (Macro News, Solar Kp, Whale Proofs, Observer Collapse) */}
              {plottedEvents.length > 0 && (() => {
                const evY = (hasOsc ? oscTop + oscH : volTop + volH) + 12;
                return (
                  <g>
                    {plottedEvents.map(({ event, cx }) => {
                      const fill =
                        event.category === 'WHALE'
                          ? '#0c4a6e'
                          : event.category === 'COLLAPSE'
                            ? '#3b0764'
                            : event.category === 'SOLAR'
                              ? '#78350f'
                              : '#1e293b';
                      const stroke =
                        event.severity === 'BULL'
                          ? '#4fd1b5'
                          : event.severity === 'BEAR'
                            ? '#fb7185'
                            : '#e5be67';
                      const glyph =
                        event.category === 'WHALE'
                          ? 'W'
                          : event.category === 'COLLAPSE'
                            ? 'Ψ'
                            : event.category === 'SOLAR'
                              ? '☀'
                              : 'N';
                      return (
                        <g key={event.id} className="cursor-pointer" onMouseEnter={() => setHoveredEvent(event)}>
                          <circle cx={cx} cy={evY} r="7.5" fill={fill} stroke={stroke} strokeWidth="1.3" />
                          <text
                            x={cx}
                            y={evY + 3}
                            textAnchor="middle"
                            fill="#edf4f7"
                            fontSize="8.5"
                            fontWeight="700"
                            fontFamily="JetBrains Mono, monospace"
                          >
                            {glyph}
                          </text>
                        </g>
                      );
                    })}
                  </g>
                );
              })()}

              {/* TRADINGVIEW DYNAMIC CROSSHAIR + FLOATING RIGHT-AXIS PRICE TAG & BOTTOM TIME TAG */}
              {hoverIdx !== null && candles[hoverIdx] && (
                <g pointerEvents="none">
                  <line
                    x1={xForIdx(hoverIdx)}
                    y1={padT}
                    x2={xForIdx(hoverIdx)}
                    y2={hasOsc ? oscTop + oscH : volTop + volH}
                    stroke="#8ea6b5"
                    strokeOpacity="0.4"
                    strokeDasharray="3 3"
                  />
                  {hoverPriceY !== null && (
                    <>
                      <line
                        x1={padL}
                        y1={hoverPriceY}
                        x2={W - padR}
                        y2={hoverPriceY}
                        stroke="#8ea6b5"
                        strokeOpacity="0.35"
                        strokeDasharray="3 3"
                      />
                      <rect x={W - padR + 2} y={hoverPriceY - 8} width={padR - 5} height={16} rx="3" fill="#1e3a50" stroke="#7ea2b8" strokeWidth="0.7" />
                      <text x={W - padR + 6} y={hoverPriceY + 3} fill="#edf4f7" fontSize="8.4" fontFamily="JetBrains Mono, monospace">
                        {formatPriceAdaptive(priceForY(hoverPriceY))}
                      </text>
                    </>
                  )}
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

          {/* Hovered Strategy Backtest Trade Tooltip */}
          {hoveredStratTrade && (
            <div className="pointer-events-none absolute right-24 top-10 z-30 max-w-xs rounded-lg border border-sky-400/50 bg-[#071521]/95 p-2.5 font-mono text-[10px] shadow-xl backdrop-blur-md">
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-sky-300">STRATEGY {hoveredStratTrade.side}</span>
                <span className={hoveredStratTrade.netPct >= 0 ? 'font-bold text-[#4fd1b5]' : 'font-bold text-rose-300'}>
                  Net {hoveredStratTrade.netPct >= 0 ? '+' : ''}
                  {hoveredStratTrade.netPct.toFixed(2)}% ({hoveredStratTrade.netUsd >= 0 ? '+' : ''}${hoveredStratTrade.netUsd.toFixed(2)})
                </span>
              </div>
              <div className="mt-1 text-[#cfe0e8]">
                ${formatPriceAdaptive(hoveredStratTrade.entryPrice)} → ${formatPriceAdaptive(hoveredStratTrade.exitPrice)} (Fee -{hoveredStratTrade.feePct}%)
              </div>
              <div className="mt-0.5 truncate text-[9.5px] text-[#e5be67]">{hoveredStratTrade.reason}</div>
            </div>
          )}

          {/* Hovered Right/Wrong Marker Glass Tooltip */}
          {hoveredMarker && (
            <div className="pointer-events-none absolute left-4 top-4 z-30 max-w-sm rounded-lg border border-[#2a4d66] bg-[#071521]/95 p-3 font-mono text-[11px] shadow-xl backdrop-blur-md">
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

          {/* Hovered Timeline Event Pin Tooltip (News / Solar / Whale / Collapse) */}
          {hoveredEvent && (
            <div className="pointer-events-none absolute bottom-10 left-4 z-30 max-w-md rounded-lg border border-[#e5be67]/50 bg-[#071521]/95 p-3 font-mono text-[11px] shadow-xl backdrop-blur-md">
              <div className="flex items-center gap-2">
                <span className="rounded bg-[#e5be67]/15 px-1.5 py-0.5 text-[9px] font-bold text-[#e5be67]">
                  {hoveredEvent.category}
                </span>
                <span className="font-bold text-[#edf4f7]">{hoveredEvent.label}</span>
              </div>
              <div className="mt-1 text-[10px] text-[#cfe0e8]">{hoveredEvent.detail}</div>
            </div>
          )}
        </div>
      </div>

      {/* MULTI-SIGNAL TECHNICAL + HARMONIC CONFLUENCE BAR (TradingView Technicals × Aureon Gate) */}
      {!compact && signalGate && (
        <div className="grid grid-cols-2 gap-2 border-t border-[#162d3e] bg-[#071622]/90 px-3.5 py-2 font-mono text-[10px] sm:grid-cols-4">
          {signalGate.multiTfConfluence.map((c) => (
            <div
              key={c.label}
              className="flex items-center justify-between rounded-md border border-[#1a3346] bg-[#050f18] px-2.5 py-1.5"
            >
              <div className="min-w-0">
                <div className="truncate text-[9px] text-[#6f8a9c]">{c.label}</div>
                <div className="truncate text-[10px] text-[#cfe0e8]">{c.detail}</div>
              </div>
              <span
                className={`ml-2 shrink-0 rounded px-1.5 py-0.5 text-[9px] font-bold ${
                  c.bias === 'BULL'
                    ? 'bg-[#4fd1b5]/15 text-[#4fd1b5]'
                    : c.bias === 'BEAR'
                      ? 'bg-rose-500/15 text-rose-300'
                      : 'bg-[#e5be67]/15 text-[#e5be67]'
                }`}
              >
                {c.bias}
              </span>
            </div>
          ))}
        </div>
      )}

      {/* Live Active Forecast & Fluid-Wave Trajectory Footer Ribbon */}
      {forecast && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[#193346] bg-[#081724]/95 px-3.5 py-2 text-xs">
          <div className="flex flex-wrap items-center gap-2">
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
          <div className="truncate font-mono text-[10px] text-[#8ea6b5]">
            {forecast.basis}
            {!compact && onPricePick ? ' · Double-click chart to set Limit price' : ''}
          </div>
        </div>
      )}
    </div>
  );
}
