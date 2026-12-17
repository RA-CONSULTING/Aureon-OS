import { Fragment, useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import {
  Activity,
  ArrowDownRight,
  ArrowUpRight,
  Award,
  Brain,
  Check,
  CheckCircle2,
  Columns2,
  Copy,
  Flame,
  Ghost,
  GitMerge,
  Globe2,
  Layers,
  LayoutGrid,
  LineChart,
  Network,
  Plus,
  Radio,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Sun,
  Target,
  Waves,
  X,
  XCircle,
} from 'lucide-react';
import { COMPANY_METADATA } from '../companyMetadata';
import type { OrganismSnapshot, WhaleBotSignal } from '../types';
import type { FrontierFullCoveragePayload } from '../hooks/useFrontierFullCoverage';
import { BtcHydroPipelinePanel } from './BtcHydroPipelinePanel';
import {
  FusionCandlestickChart,
  type ChartOrderPreview,
  type FusionCandlesPayload,
  type FusionStrategyBacktestProfile,
  type FusionTimeframe,
} from './FusionCandlestickChart';

interface TradingOrcaViewProps {
  snapshot: OrganismSnapshot;
  coverage?: FrontierFullCoveragePayload | null;
  onPlacePaperOrder: (payload: {
    exchange: 'Kraken' | 'Binance' | 'Alpaca' | 'Capital';
    symbol: string;
    side: 'LONG' | 'SHORT';
    qty: number;
  }) => Promise<void>;
  onClosePosition: (id: string) => Promise<void>;
  onRefreshWhaleProofs: () => Promise<void>;
}

interface WatchlistRow {
  symbol: string;
  displayName: string;
  venue: 'Kraken' | 'Binance' | 'Capital' | 'Alpaca';
  assetClass: string;
  price: number;
  change24hPct: number;
  spreadBps: number;
  waveState: string | null;
  cyclePosPct: number | null;
  drawdownPct: number | null;
  collapseAction?: string | null;
  underwrittenApproved?: boolean | null;
  netEvBps?: number | null;
  enigmaGrade?: string | null;
}

interface OrganismBrainStrip {
  seerGrade: string;
  seerScore: number;
  seerAction: string;
  seerTacticalMode: string;
  lyraGrade: string;
  lyraScore: number;
  lyraFreqHz: number;
  lyraZone: string;
  lyraCymatics: string;
  vetoClear: boolean;
  vetoReason: string;
  queenAction: string;
  warBandTargets: number;
  warBandCoherence: number;
  observerActionable: number;
  observerDominantSymbol: string;
  observerDominantAction: string;
  observerCoherence: number;
  dominantEmotion: string;
  emotionalFreqHz: number;
  boldnessMultiplier: number;
  botActivityPct: number;
  manipulationRiskPct: number;
  kpIndex: number;
  newsSentiment: number;
  newsRiskLevel: string;
  newsHeadlineCount: number;
  temporalNowCoherence: number;
}

interface VenueFeeScheduleRow {
  venue: 'Kraken' | 'Binance' | 'Capital' | 'Alpaca';
  roundTripFrictionBps: number;
  topNetEvBps: number;
  deployableUsd: number;
  posture: string;
}

interface OrderBookLevel {
  price: number;
  size: number;
  total: number;
  depthPct: number;
}

interface FusionOrderBookData {
  source: string;
  midPrice: number;
  spreadAbs: number;
  spreadBps: number;
  imbalance: number;
  bids: OrderBookLevel[];
  asks: OrderBookLevel[];
  updatedAt: string;
}

interface LiveOpenTradeRow {
  id: string;
  venue: string;
  symbol: string;
  side: string;
  qty: number;
  entryPrice: number;
  currentPrice: number;
  notionalUsd: number;
  pnlUsd: number;
  pnlPct: number;
  entryFeeUsd?: number;
  source: string;
  openedAt: string;
}

interface ShadowTradeRow {
  id: string;
  venue: string;
  marketType: string;
  symbol: string;
  side: string;
  status: string;
  confidence: number;
  profitVelocityScore: number;
  fastMoneyScore: number;
  volatilityPct: number;
  momentumTier: string;
  entryPrice: number;
  targetPrice: number;
  expectedNetProfit?: number;
  openedAt: string;
}

interface ShadowVerificationRow {
  id: string;
  venue: string;
  symbol: string;
  side: string;
  status: string;
  verdict: 'RIGHT' | 'WRONG' | 'PENDING';
  confidence: number;
  profitVelocityScore: number;
  openedAt: string;
  reason: string;
}

interface GradedPredictionRow {
  id: string;
  system: string;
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

interface ActiveForecastRow {
  id: string;
  system: string;
  target: string;
  domain: string;
  direction: string;
  probability: number;
  horizonLabel: string;
  entryValue: number | null;
  targetValue?: number;
  expectedMovePct?: number;
  issuedAt: string;
  basis: string;
}

interface VenueActionRow {
  routeKey: string;
  venue: string;
  marketType: string;
  ready: boolean;
  candidateCount: number;
  readyCandidateCount: number;
  tradePathState: string;
  blockers: string[];
}

interface BucketPosteriorRow {
  bucket: string;
  n: number;
  hits: number;
  realizedHitRatePct: number;
  directionHitRatePct: number;
  bayesianPosteriorPct: number;
  rawBrier: number;
  credibilityWeight: number;
}

interface ExecutionFabricPayload {
  signalFabric: {
    activeTraceCount: number;
    eventCount: number;
    liveOrderSubmittedCount: number;
    brokenTraceCount: number;
    thoughtbusReceiving: boolean;
    myceliumReceiving: boolean;
    phaseCounts: Record<string, number>;
  };
  orderIntents: Array<{
    id: string;
    symbol: string;
    side: string;
    routeKey: string;
    confidence: number;
    profitVelocityScore: number;
    fastMoneyScore: number;
    generatedAt: string;
  }>;
  lifecycleEvents: Array<{
    eventId: string;
    eventType: string;
    venue: string;
    marketType: string;
    symbol: string;
    side: string;
    blockers: string[];
    generatedAt: string;
  }>;
  underwrittenCandidates: Array<{
    venue: string;
    marketType: string;
    symbol: string;
    side: string;
    pFullCyclePct: number;
    frictionBps: number;
    netEvBps: number;
    velocityUsdPerMin: number;
    enigmaGrade: string;
    approved: boolean;
  }>;
  swapDirectives: Array<{
    positionId: string;
    symbol: string;
    currentValueUsd: number;
    targetSymbol: string;
    action: string;
    executableNow: boolean;
  }>;
  swapHistory: Array<{
    id: string;
    timestamp: string;
    mode: string;
    venue: string;
    fromSymbol: string;
    toSymbol: string;
    fromValueUsd: number;
    sellOk: boolean;
    buyOk: boolean;
    reason: string;
  }>;
}

interface FusionConsoleApiPayload {
  ok: boolean;
  timestamp_utc: string;
  public_read_only_mirror: boolean;
  watchlist: WatchlistRow[];
  balances: {
    capitalEquityGbp: number;
    alpacaEquityUsd: number;
    krakenEquityUsd: number;
    realized24hGbp: number;
    combinedEquityUsd: number;
    cashAvailableUsd: number;
    openUnrealizedPnlUsd: number;
    harvesterTreasuryUsd: number;
  };
  liveOpenTrades: LiveOpenTradeRow[];
  paperPositions: LiveOpenTradeRow[];
  shadowTrading: {
    enabled: boolean;
    status: string;
    candidatesSeen: number;
    shadowCount: number;
    shadowOpenedCount: number;
    shadowHeldCount: number;
    activeShadowCount: number;
    validatedShadowCount: number;
    missedShadowCount: number;
    minConfidence: number;
    targetMovePct: number;
    validationHorizonSec: number;
    selfMeasurement: {
      agent_validated_count?: number;
      agent_average_score?: number;
      all_four_exchange_routes_seen?: boolean;
      real_exchange_mutation?: boolean;
    } | null;
    openShadows: ShadowTradeRow[];
    priorVerifications: ShadowVerificationRow[];
  };
  predictions: {
    totalGradedTracked: number;
    unifiedProbabilityGraded: number;
    validated5wGraded: number;
    energyFlowGraded: number;
    btcHydro20sGraded?: number;
    btcHydro20sBrier?: number;
    btcHydro20sStatus?: string;
    pendingCount: number;
    recalibratedBrier: number;
    rawBrier: number;
    brierReductionPct: number;
    recalibratedEce: number;
    cumulativeRewardScore: number;
    winStreak: number;
    bestWinStreak: number;
    validated5wHitRatePct: number;
    sampleRightCount: number;
    sampleWrongCount: number;
    sampleHitRatePct: number;
    failureModeCounts: Record<string, number>;
    pavaIsotonicBins?: number[];
    bucketPosteriors?: BucketPosteriorRow[];
    selfRewardSummary?: {
      cycle_hits?: number;
      cycle_misses?: number;
      total_reward_events?: number;
      total_calibration_corrections?: number;
      rewarded_this_cycle?: string[];
      lessons_this_cycle?: string[];
    } | null;
    cognitiveSelfUnderstanding: {
      self_awareness_statement?: string;
      calibration_posture?: string;
      what_i_am_predicting?: string;
      where_global_energy_is_flowing?: string;
      where_i_was_right_and_rewarded?: string;
      where_i_was_wrong_and_recalibrated?: string;
      calibration_improvement?: string;
      top_accurate_buckets?: string[];
      recalibrated_overconfident_buckets?: string[];
      recent_cognitive_lessons?: string[];
    } | null;
    gradedLedger: GradedPredictionRow[];
    activeForecasts: ActiveForecastRow[];
  };
  executionFabric?: ExecutionFabricPayload;
  venueActionPlan: VenueActionRow[];
  fluidWaveSummary: {
    crypto_reynolds?: number;
    fluid_regime?: string;
    cymatic_pattern?: string;
    live_cycle_phase?: string;
    dominant_energy_shaper?: string;
    dominant_energy_shaper_pct?: number;
    thinking_pathways_online?: string;
  } | null;
  fluidWaveSixFactor: Record<string, number> | null;
  organismBrainStrip?: OrganismBrainStrip;
  venueFeeSchedule?: VenueFeeScheduleRow[];
  crossVenueSpreads?: CrossVenueSpreadRow[];
  correlationAndHarmonics?: CorrelationAndHarmonicsPayload;
  strategySystemSummary?: StrategySystemSummaryPayload;
  metabolicGoalDesk?: MetabolicGoalDeskPayload;
}

interface CrossVenueSpreadRow {
  symbol: string;
  venueCount: number;
  bestBuyVenue: string;
  bestBuyPrice: number;
  bestSellVenue: string;
  bestSellPrice: number;
  grossSpreadBps: number;
  feeHurdleBps: number;
  netArbBps: number;
  actionable: boolean;
}

interface CorrelationAndHarmonicsPayload {
  assetsMapped: number;
  pairCorrelationsCount: number;
  macroRegime: string;
  correlationRegime: string;
  categories: Array<{ category: string; count: number; avgMovePct: number }>;
  topPositive: Array<{ pair: string; classes: string; correlation: number; hours: number }>;
  topInverse: Array<{ pair: string; classes: string; correlation: number; hours: number }>;
  leadLagFlows: Array<{ leader: string; follower: string; leadHours: number; lagCorrelation: number; samples: number }>;
  solarCmeMatrix: {
    regime: string;
    geomagneticStressIndex: number;
    disturbedHoursN: number;
    quietHoursN: number;
    pairs: Array<{
      pair: string;
      disturbedCmeCorr: number | null;
      quietSolarCorr: number | null;
      overall7dCorr: number | null;
    }>;
    bucketAdjustments: Array<{ bucket: string; deltaPct: number }>;
  };
  hncField: {
    coherenceGamma: number;
    consciousnessPsi: number;
    lambdaT: number;
    schumannHz: number;
    solarWindKms: number;
    aurisNodesCount: number;
  };
}

interface StrategySystemSummaryPayload {
  probabilityBacktest: {
    totalGraded: number;
    pendingCount: number;
    directionHitRatePct: number;
    brierScore: number;
    ece: number;
    horizonSec: number;
  };
  quantumQuackers: {
    layersOnline: number;
    layersTotal: number;
    coherence: number;
    aurisLambda: number;
    aurisConsensusCount: number;
    prismHz: number;
    rainbowBand: string;
    fireStage: string;
    qgitaFlame: number;
  };
  parallelUnity: {
    collisionCount: number;
    apiLockFamilies: number;
    pianoCoherenceBlend: number;
    pianoKeyCount: number;
  };
  legacyPayloadsOnline: number;
  legacyPayloadsSample: Array<{ name: string; active: boolean }>;
}

interface MetabolicGoalDeskPayload {
  sessionBand: string;
  liquidityMultiplier: number;
  freshQuoteCount: number;
  deskArchetypes: string[];
  cloudMonthlyCostGbp: number;
  dailyBurnGbp: number;
  dailySurplusTargetGbp: number;
  totalCapitalGbpEquiv: number;
  goalLadder: Array<{
    band: string;
    title: string;
    currentGbp: number;
    targetGbp: number;
    progressPct: number;
    windowHours: number;
  }>;
}

type ConsoleDrawerTab =
  | 'open_trades'
  | 'shadows'
  | 'predictions'
  | 'strategy_tester'
  | 'correlations_arb'
  | 'execution_fabric'
  | 'world_view';
type PredictionFilter = 'ALL' | 'RIGHT' | 'WRONG' | 'ENERGY_ENGINE' | 'VALIDATED_5W' | 'TEMPORAL_PLAN' | 'SHADOW_ENGINE';

function fmtPx(n: number | null | undefined): string {
  if (typeof n !== 'number' || !Number.isFinite(n) || n === 0) return '—';
  const abs = Math.abs(n);
  if (abs >= 1000) return `$${n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  if (abs >= 1) return `$${n.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 4 })}`;
  return `$${n.toFixed(6)}`;
}

const VENUE_STYLES: Record<string, string> = {
  Kraken: 'border-violet-400/35 bg-violet-500/10 text-violet-200',
  Binance: 'border-amber-400/35 bg-amber-500/10 text-amber-200',
  Capital: 'border-sky-400/35 bg-sky-500/10 text-sky-200',
  Alpaca: 'border-emerald-400/35 bg-emerald-500/10 text-emerald-200',
};

export function TradingOrcaView({
  snapshot,
  coverage,
  onPlacePaperOrder,
  onClosePosition,
  onRefreshWhaleProofs,
}: TradingOrcaViewProps) {
  const { portfolio } = snapshot;

  // Fusion Console live data state
  const [consoleData, setConsoleData] = useState<FusionConsoleApiPayload | null>(null);
  const [selectedSymbol, setSelectedSymbol] = useState<string>('BTC/USD');
  const [timeframe, setTimeframe] = useState<FusionTimeframe>('15m');
  const [candleData, setCandleData] = useState<(FusionCandlesPayload & { orderBook?: FusionOrderBookData }) | null>(null);
  const [loadingCandles, setLoadingCandles] = useState<boolean>(true);
  const [chartLayout, setChartLayout] = useState<'1x1' | '2x1' | '2x2'>('1x1');
  const [chartExpanded, setChartExpanded] = useState<boolean>(false);
  const [secondarySymbol, setSecondarySymbol] = useState<string>('ETH/USD');
  const [secondaryTimeframe, setSecondaryTimeframe] = useState<FusionTimeframe>('15m');
  const [secondaryCandleData, setSecondaryCandleData] = useState<FusionCandlesPayload | null>(null);
  const [loadingSecondary, setLoadingSecondary] = useState<boolean>(false);
  const [tertiarySymbol, setTertiarySymbol] = useState<string>('XAU/USD');
  const [tertiaryTimeframe, setTertiaryTimeframe] = useState<FusionTimeframe>('1h');
  const [tertiaryCandleData, setTertiaryCandleData] = useState<FusionCandlesPayload | null>(null);
  const [loadingTertiary, setLoadingTertiary] = useState<boolean>(false);
  const [quaternarySymbol, setQuaternarySymbol] = useState<string>('NVDA');
  const [quaternaryTimeframe, setQuaternaryTimeframe] = useState<FusionTimeframe>('15m');
  const [quaternaryCandleData, setQuaternaryCandleData] = useState<FusionCandlesPayload | null>(null);
  const [loadingQuaternary, setLoadingQuaternary] = useState<boolean>(false);
  const [activeStrategyId, setActiveStrategyId] =
    useState<FusionStrategyBacktestProfile['id']>('AUREON_HARMONIC_CONFLUENCE');
  const [watchlistCategory, setWatchlistCategory] = useState<string>('ALL');
  const [watchlistSearch, setWatchlistSearch] = useState<string>('');
  const [bookPanelMode, setBookPanelMode] = useState<'book' | 'tape'>('book');
  const [drawerTab, setDrawerTab] = useState<ConsoleDrawerTab>('predictions');
  const [predFilter, setPredFilter] = useState<PredictionFilter>('ALL');

  // Order ticket state (synced with selected watchlist symbol + TradingView Limit & TP/SL bracket simulator)
  const [exchange, setExchange] = useState<'Kraken' | 'Binance' | 'Alpaca' | 'Capital'>('Kraken');
  const [side, setSide] = useState<'LONG' | 'SHORT'>('LONG');
  const [orderType, setOrderType] = useState<'MARKET' | 'LIMIT'>('MARKET');
  const [limitPrice, setLimitPrice] = useState<string>('');
  const [enableTpSl, setEnableTpSl] = useState<boolean>(true);
  const [tpPct, setTpPct] = useState<number>(1.5);
  const [slPct, setSlPct] = useState<number>(0.75);
  const [qty, setQty] = useState('0.05');
  const [submitting, setSubmitting] = useState(false);

  // Orca sonar state
  const [sonarQuery, setSonarQuery] = useState('');
  const [refreshingProof, setRefreshingProof] = useState(false);
  const [expandedProofId, setExpandedProofId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const fetchConsole = useCallback(async () => {
    try {
      const res = await fetch('/api/frontier/fusion-trading-console', { cache: 'no-store' });
      if (res.ok) {
        setConsoleData((await res.json()) as FusionConsoleApiPayload);
      }
    } catch {
      // retain last live snapshot
    }
  }, []);

  const fetchCandles = useCallback(async (sym: string, tf: FusionTimeframe) => {
    setLoadingCandles(true);
    try {
      const res = await fetch(
        `/api/frontier/fusion-candles?symbol=${encodeURIComponent(sym)}&interval=${encodeURIComponent(tf)}&limit=96`,
        { cache: 'no-store' }
      );
      if (res.ok) {
        setCandleData((await res.json()) as FusionCandlesPayload & { orderBook?: FusionOrderBookData });
      }
    } catch {
      // retain previous bars on transient error
    } finally {
      setLoadingCandles(false);
    }
  }, []);

  const fetchSecondaryCandles = useCallback(async (sym: string, tf: FusionTimeframe) => {
    setLoadingSecondary(true);
    try {
      const res = await fetch(
        `/api/frontier/fusion-candles?symbol=${encodeURIComponent(sym)}&interval=${encodeURIComponent(tf)}&limit=96`,
        { cache: 'no-store' }
      );
      if (res.ok) {
        setSecondaryCandleData((await res.json()) as FusionCandlesPayload);
      }
    } catch {
      // retain previous secondary bars
    } finally {
      setLoadingSecondary(false);
    }
  }, []);

  useEffect(() => {
    void fetchConsole();
    const id = window.setInterval(() => void fetchConsole(), 12_000);
    return () => window.clearInterval(id);
  }, [fetchConsole]);

  useEffect(() => {
    void fetchCandles(selectedSymbol, timeframe);
    const id = window.setInterval(() => void fetchCandles(selectedSymbol, timeframe), 16_000);
    return () => window.clearInterval(id);
  }, [selectedSymbol, timeframe, fetchCandles]);

  useEffect(() => {
    if (chartLayout !== '2x1' && chartLayout !== '2x2') return;
    void fetchSecondaryCandles(secondarySymbol, secondaryTimeframe);
    const id = window.setInterval(() => void fetchSecondaryCandles(secondarySymbol, secondaryTimeframe), 18_000);
    return () => window.clearInterval(id);
  }, [chartLayout, secondarySymbol, secondaryTimeframe, fetchSecondaryCandles]);

  useEffect(() => {
    if (chartLayout !== '2x2') return;
    let cancelled = false;
    const loadQuad = async () => {
      setLoadingTertiary(true);
      setLoadingQuaternary(true);
      try {
        const [r3, r4] = await Promise.all([
          fetch(`/api/frontier/fusion-candles?symbol=${encodeURIComponent(tertiarySymbol)}&interval=${encodeURIComponent(tertiaryTimeframe)}&limit=96`, { cache: 'no-store' }),
          fetch(`/api/frontier/fusion-candles?symbol=${encodeURIComponent(quaternarySymbol)}&interval=${encodeURIComponent(quaternaryTimeframe)}&limit=96`, { cache: 'no-store' }),
        ]);
        if (!cancelled) {
          if (r3.ok) setTertiaryCandleData((await r3.json()) as FusionCandlesPayload);
          if (r4.ok) setQuaternaryCandleData((await r4.json()) as FusionCandlesPayload);
        }
      } catch {
        // retain last bars
      } finally {
        if (!cancelled) {
          setLoadingTertiary(false);
          setLoadingQuaternary(false);
        }
      }
    };
    void loadQuad();
    const id = window.setInterval(() => void loadQuad(), 20_000);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, [chartLayout, tertiarySymbol, tertiaryTimeframe, quaternarySymbol, quaternaryTimeframe]);

  const watchlist = useMemo<WatchlistRow[]>(() => {
    const raw = consoleData?.watchlist ?? [];
    if (raw.length > 0) return raw;
    return portfolio.tickers.map((t): WatchlistRow => ({
      symbol: t.symbol,
      displayName: t.symbol,
      venue: t.exchange as 'Kraken' | 'Binance' | 'Capital' | 'Alpaca',
      assetClass: t.symbol.includes('/') ? 'Crypto' : 'US Equities',
      price: t.price,
      change24hPct: t.change24hPct,
      spreadBps: t.spreadBps,
      waveState: null,
      cyclePosPct: null,
      drawdownPct: null,
      collapseAction: null,
      underwrittenApproved: null,
      netEvBps: null,
      enigmaGrade: null,
    }));
  }, [consoleData?.watchlist, portfolio.tickers]);

  const categories = useMemo(() => {
    const set = new Set<string>(['ALL']);
    for (const w of watchlist) set.add(w.assetClass);
    return Array.from(set);
  }, [watchlist]);

  const filteredWatchlist = useMemo(() => {
    const q = watchlistSearch.trim().toLowerCase();
    return watchlist.filter((w) => {
      if (watchlistCategory !== 'ALL' && w.assetClass !== watchlistCategory) return false;
      if (!q) return true;
      return (
        w.symbol.toLowerCase().includes(q) ||
        w.displayName.toLowerCase().includes(q) ||
        w.venue.toLowerCase().includes(q)
      );
    });
  }, [watchlist, watchlistCategory, watchlistSearch]);

  const activeWatchItem = useMemo(
    () => watchlist.find((w) => w.symbol === selectedSymbol) ?? watchlist[0],
    [watchlist, selectedSymbol]
  );

  const activePrice = candleData?.stats.lastPrice || activeWatchItem?.price || 0;
  const effectiveEntryPrice = useMemo(() => {
    const lp = Number(limitPrice);
    return orderType === 'LIMIT' && Number.isFinite(lp) && lp > 0 ? lp : activePrice;
  }, [orderType, limitPrice, activePrice]);

  const estNotional = useMemo(() => {
    const q = Number(qty);
    return Number.isFinite(q) && q > 0 && effectiveEntryPrice > 0 ? q * effectiveEntryPrice : 0;
  }, [qty, effectiveEntryPrice]);

  const activeVenueFee = useMemo(() => {
    const match = consoleData?.venueFeeSchedule?.find((v) => v.venue === exchange);
    const fallbackBps = candleData?.aureonOverlays?.symbolSignalGate?.fullCycleFrictionBps ?? 24;
    return {
      frictionBps: match?.roundTripFrictionBps ?? fallbackBps,
      deployableUsd: match?.deployableUsd ?? 0,
      posture: match?.posture ?? 'CONNECTED',
    };
  }, [consoleData?.venueFeeSchedule, exchange, candleData?.aureonOverlays?.symbolSignalGate?.fullCycleFrictionBps]);

  const orderPreview = useMemo<ChartOrderPreview | null>(() => {
    if (!enableTpSl || effectiveEntryPrice <= 0) return null;
    const isLong = side === 'LONG';
    const tpPrice = effectiveEntryPrice * (1 + (isLong ? tpPct : -tpPct) / 100);
    const slPrice = effectiveEntryPrice * (1 + (isLong ? -slPct : slPct) / 100);
    return { side, entryPrice: effectiveEntryPrice, tpPrice, slPrice };
  }, [enableTpSl, effectiveEntryPrice, side, tpPct, slPct]);

  const feeNetMetrics = useMemo(() => {
    const feeUsd = (estNotional * activeVenueFee.frictionBps) / 10000;
    const grossTpUsd = (estNotional * tpPct) / 100;
    const grossSlUsd = (estNotional * slPct) / 100;
    const netTpUsd = grossTpUsd - feeUsd;
    const maxLossUsd = grossSlUsd + feeUsd;
    const rr = maxLossUsd > 0 ? netTpUsd / maxLossUsd : 0;
    return { feeUsd, netTpUsd, maxLossUsd, rr };
  }, [estNotional, activeVenueFee.frictionBps, tpPct, slPct]);

  function handlePickLimitPrice(price: number) {
    if (!Number.isFinite(price) || price <= 0) return;
    setOrderType('LIMIT');
    setLimitPrice(price >= 100 ? price.toFixed(2) : price >= 1 ? price.toFixed(4) : price.toFixed(6));
  }

  function handleSelectMarket(item: WatchlistRow) {
    setSelectedSymbol(item.symbol);
    setExchange(item.venue);
    setLimitPrice('');
  }

  function applyNotionalPreset(usdTarget: number) {
    if (activePrice <= 0) return;
    const rawQty = usdTarget / activePrice;
    const decimals = activePrice >= 1000 ? 5 : activePrice >= 10 ? 3 : 1;
    setQty(Math.max(0.001, Number(rawQty.toFixed(decimals))).toString());
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const numericQty = Number(qty);
    if (!Number.isFinite(numericQty) || numericQty <= 0) return;
    setSubmitting(true);
    try {
      const supportedSymbol =
        portfolio.tickers.find((t) => t.symbol.toUpperCase() === selectedSymbol.toUpperCase())?.symbol ??
        portfolio.tickers[0]?.symbol ??
        'BTC/USD';
      await onPlacePaperOrder({ exchange, symbol: supportedSymbol, side, qty: numericQty });
      await fetchConsole();
    } finally {
      setSubmitting(false);
    }
  }

  const filteredPredictions = useMemo(() => {
    const list = consoleData?.predictions.gradedLedger ?? [];
    return list.filter((row) => {
      if (predFilter === 'RIGHT') return row.hit;
      if (predFilter === 'WRONG') return !row.hit;
      if (
        predFilter === 'ENERGY_ENGINE' ||
        predFilter === 'VALIDATED_5W' ||
        predFilter === 'TEMPORAL_PLAN' ||
        predFilter === 'SHADOW_ENGINE'
      ) {
        return row.system === predFilter;
      }
      return true;
    });
  }, [consoleData?.predictions.gradedLedger, predFilter]);

  const filteredSignals = useMemo(() => {
    const q = sonarQuery.trim().toLowerCase();
    if (!q) return portfolio.whaleSignals;
    return portfolio.whaleSignals.filter(
      (s) =>
        s.primaryTradeId.toLowerCase().includes(q) ||
        s.tradeIds.some((id) => id.toLowerCase().includes(q)) ||
        s.firm.toLowerCase().includes(q) ||
        s.symbol.toLowerCase().includes(q) ||
        s.receiptHash.toLowerCase().includes(q)
    );
  }, [portfolio.whaleSignals, sonarQuery]);

  async function handleRefreshProof() {
    setRefreshingProof(true);
    try {
      await onRefreshWhaleProofs();
    } finally {
      setRefreshingProof(false);
    }
  }

  async function handleCopyReceipt(sig: WhaleBotSignal) {
    const proofPayload = {
      venue: sig.venue,
      pair: sig.pair,
      symbol: sig.symbol,
      primary_trade_id: sig.primaryTradeId,
      verified_trade_ids: sig.tradeIds,
      receipt_sha256: sig.receiptHash,
      proof_source: sig.proofSource,
      proof_endpoint: sig.proofEndpoint,
      fills: sig.fills,
      behavioral_firm_attribution: {
        firm: sig.firm,
        office: sig.office,
        pattern: sig.pattern,
        confidence: sig.confidence,
        basis: sig.attributionBasis,
        exchange_identifies_counterparty: sig.exchangeIdentifiesFirm,
      },
    };
    try {
      await navigator.clipboard.writeText(JSON.stringify(proofPayload, null, 2));
      setCopiedId(sig.id);
      setTimeout(() => setCopiedId((curr) => (curr === sig.id ? null : curr)), 1800);
    } catch {
      // Clipboard unavailable
    }
  }

  const orderBook = candleData?.orderBook;
  const bal = consoleData?.balances;
  const sh = consoleData?.shadowTrading;
  const pr = consoleData?.predictions;
  const liveOpenTrades = consoleData?.liveOpenTrades ?? [];
  const paperPositions = consoleData?.paperPositions ?? portfolio.positions.filter((p) => !p.id.startsWith('live-'));

  return (
    <div className="space-y-5">
      {/* AUREON ZORZA GLASS HERO HEADER — Brand Identity, Official Logos & Multi-Exchange Telemetry */}
      <section className="relative overflow-hidden rounded-2xl border border-[#2b4c63]/80 bg-[#06131e] shadow-[0_18px_50px_rgba(0,0,0,0.5)]">
        {/* Official Brand Art Glass Backdrop */}
        <img
          src={COMPANY_METADATA.brandAssets.tradingOceanBackdropUrl}
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 h-full w-full object-cover object-center opacity-25 mix-blend-screen"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#051019]/95 via-[#071825]/85 to-[#06131d]/92"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-[#e5be67]/70 to-transparent"
        />

        <div className="relative z-10 p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#203c50]/70 pb-4">
            {/* Official Company Logos & Title */}
            <div className="flex flex-wrap items-center gap-4">
              <div className="relative flex h-14 w-24 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-[#e5be67]/40 bg-[#050d14]/90 p-1 shadow-[0_0_24px_rgba(79,209,181,0.18)] backdrop-blur-md">
                <img
                  src={COMPANY_METADATA.brandAssets.zorzaLogoUrl}
                  alt={COMPANY_METADATA.tradingName}
                  className="h-full w-full object-contain"
                />
              </div>

              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-[#e5be67]/40 bg-[#e5be67]/12 px-2.5 py-0.5 font-mono text-[10px] font-bold tracking-wider text-[#e5be67] backdrop-blur-sm">
                    <img
                      src={COMPANY_METADATA.brandAssets.phiSealUrl}
                      alt=""
                      className="h-3.5 w-3.5 rounded-full"
                    />
                    AUREON FUSION TRADING CONSOLE
                  </span>
                  <span className="rounded-full border border-[#4fd1b5]/35 bg-[#4fd1b5]/10 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-[#4fd1b5]">
                    {snapshot.tradingMode.startsWith('live/real-orders')
                      ? 'LIVE MULTI-EXCHANGE ARMED'
                      : snapshot.tradingMode.startsWith('live/')
                        ? 'LIVE TELEMETRY MIRROR'
                        : 'PAPER / SHADOW GOVERNANCE'}
                  </span>
                </div>

                <h1 className="mt-1.5 text-xl font-bold tracking-tight text-[#edf4f7] sm:text-2xl">
                  {COMPANY_METADATA.tradingName}{' '}
                  <span className="font-normal text-[#8ea6b5]">· Fusion Execution &amp; Forecast Desk</span>
                </h1>
                <p className="mt-0.5 text-xs text-[#9cb4c3]">
                  {COMPANY_METADATA.registeredName} · Co.{' '}
                  <span className="font-mono text-[#e5be67]">{COMPANY_METADATA.companyNumber}</span> ·{' '}
                  {COMPANY_METADATA.registeredOffice} · Director: {COMPANY_METADATA.director}
                </p>
              </div>
            </div>

            {/* R&A Crest + Innovate NI Silver Recognition Glass Pills */}
            <div className="flex flex-wrap items-center gap-2.5">
              <div className="flex items-center gap-2 rounded-xl border border-[#244359]/80 bg-[#071623]/75 px-3 py-1.5 backdrop-blur-md">
                <img
                  src={COMPANY_METADATA.brandAssets.raConsultingLogoUrl}
                  alt={COMPANY_METADATA.registeredName}
                  className="h-8 w-10 rounded object-cover ring-1 ring-[#e5be67]/35"
                />
                <div className="text-[10px]">
                  <div className="font-semibold text-[#edf4f7]">R&amp;A Consulting</div>
                  <div className="font-mono text-[#e5be67]">NI696693 · UK</div>
                </div>
              </div>

              <div className="flex items-center gap-2 rounded-xl border border-[#244359]/80 bg-[#071623]/75 px-3 py-1.5 backdrop-blur-md">
                <img
                  src={COMPANY_METADATA.brandAssets.innovateNiBadgeUrl}
                  alt="Innovate NI Silver Level Innovator"
                  className="h-8 w-11 rounded object-cover ring-1 ring-[#4fd1b5]/35"
                />
                <div className="text-[10px]">
                  <div className="flex items-center gap-1 font-semibold text-[#4fd1b5]">
                    <Award className="h-3 w-3 text-[#e5be67]" />
                    Innovate NI Silver
                  </div>
                  <div className="font-mono text-[#8ea6b5]">{COMPANY_METADATA.recognition.date}</div>
                </div>
              </div>
            </div>
          </div>

          {/* Glass Multi-Venue Equity, Shadow & Prediction Right/Wrong Ribbon */}
          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <div className="rounded-xl border border-[#234157]/70 bg-[#071522]/75 p-3 backdrop-blur-md">
              <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">
                Unified Portfolio
              </div>
              <div className="mt-1 font-mono text-lg font-bold tabular-nums text-[#edf4f7]">
                ${(bal?.combinedEquityUsd ?? portfolio.totalEquityUsd).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
              </div>
              <div className={`mt-0.5 font-mono text-[10px] tabular-nums ${(bal?.openUnrealizedPnlUsd ?? portfolio.pnlTotalUsd) >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}`}>
                Open P&amp;L {(bal?.openUnrealizedPnlUsd ?? portfolio.pnlTotalUsd) >= 0 ? '+' : ''}${(bal?.openUnrealizedPnlUsd ?? portfolio.pnlTotalUsd).toFixed(2)}
              </div>
            </div>

            <div className="rounded-xl border border-[#234157]/70 bg-[#071522]/75 p-3 backdrop-blur-md">
              <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">
                4-Venue Balances
              </div>
              <div className="mt-1 font-mono text-sm font-bold tabular-nums text-[#e5be67]">
                £{(bal?.capitalEquityGbp ?? 0).toFixed(2)} Cap · ${(bal?.krakenEquityUsd ?? 0).toFixed(2)} Krk
              </div>
              <div className="mt-0.5 font-mono text-[10px] tabular-nums text-[#8ea6b5]">
                Alpaca ${(bal?.alpacaEquityUsd ?? 0).toFixed(2)} · Harvester ${(bal?.harvesterTreasuryUsd ?? portfolio.harvesterTreasuryUsd).toFixed(2)}
              </div>
            </div>

            <div className="rounded-xl border border-[#234157]/70 bg-[#071522]/75 p-3 backdrop-blur-md">
              <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">
                Open Live / Paper
              </div>
              <div className="mt-1 font-mono text-lg font-bold tabular-nums text-[#4fd1b5]">
                {liveOpenTrades.length} Live · {paperPositions.length} Paper
              </div>
              <div className="mt-0.5 font-mono text-[10px] text-[#8ea6b5]">
                {portfolio.exchanges.filter((e) => e.credentials === 'configured_env').length}/4 Venues Verified
              </div>
            </div>

            <div className="rounded-xl border border-[#234157]/70 bg-[#071522]/75 p-3 backdrop-blur-md">
              <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">
                Open Shadow Trades
              </div>
              <div className="mt-1 font-mono text-lg font-bold tabular-nums text-sky-300">
                {sh?.openShadows.length ?? 0} Active
              </div>
              <div className="mt-0.5 font-mono text-[10px] text-[#8ea6b5]">
                <span className="text-[#4fd1b5]">{sh?.validatedShadowCount ?? 0}✓ Right</span> ·{' '}
                <span className="text-rose-300">{sh?.missedShadowCount ?? 0}✕ Missed</span>
              </div>
            </div>

            <div className="rounded-xl border border-[#234157]/70 bg-[#071522]/75 p-3 backdrop-blur-md">
              <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">
                Predictions Right / Wrong
              </div>
              <div className="mt-1 font-mono text-lg font-bold tabular-nums text-[#4fd1b5]">
                {pr ? `${pr.sampleHitRatePct.toFixed(1)}%` : '—'}{' '}
                <span className="text-xs font-normal text-[#8ea6b5]">
                  ({pr?.sampleRightCount ?? 0}✓/{pr?.sampleWrongCount ?? 0}✕)
                </span>
              </div>
              <div className="mt-0.5 font-mono text-[10px] text-[#8ea6b5]">
                {(pr?.totalGradedTracked ?? 0).toLocaleString()} Graded · {pr?.pendingCount ?? 0} Live Pending
              </div>
            </div>

            <div className="rounded-xl border border-[#234157]/70 bg-[#071522]/75 p-3 backdrop-blur-md">
              <div className="text-[10px] font-medium uppercase tracking-wider text-[#8ea6b5]">
                Brier &amp; Self-Reward
              </div>
              <div className="mt-1 font-mono text-lg font-bold tabular-nums text-[#e5be67]">
                {pr ? pr.recalibratedBrier.toFixed(4) : '—'}
              </div>
              <div className="mt-0.5 font-mono text-[10px] text-[#4fd1b5]">
                Reward {pr && pr.cumulativeRewardScore >= 0 ? '+' : ''}
                {pr?.cumulativeRewardScore.toFixed(1) ?? '0'} · Streak {pr?.winStreak ?? 0}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* LIVE AUREON ORGANISM INTELLIGENCE & TRADINGVIEW LAYOUT BAR */}
      {consoleData?.organismBrainStrip && (
        <section className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#224157]/80 bg-[#071522]/90 px-3.5 py-2 font-mono text-[10px] backdrop-blur-xl">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-md border border-[#e5be67]/35 bg-[#e5be67]/10 px-2 py-0.5 font-semibold text-[#e5be67]">
              <Brain className="h-3 w-3" />
              SEER {consoleData.organismBrainStrip.seerGrade} ({consoleData.organismBrainStrip.seerScore.toFixed(2)})
            </span>
            <span className="inline-flex items-center gap-1 rounded-md border border-[#4fd1b5]/35 bg-[#4fd1b5]/10 px-2 py-0.5 text-[#4fd1b5]">
              <Radio className="h-3 w-3" />
              LYRA {consoleData.organismBrainStrip.lyraFreqHz}Hz · {consoleData.organismBrainStrip.lyraZone}
            </span>
            <span
              className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 font-semibold ${
                consoleData.organismBrainStrip.vetoClear
                  ? 'border-emerald-400/35 bg-emerald-500/10 text-emerald-300'
                  : 'border-rose-400/45 bg-rose-500/15 text-rose-300'
              }`}
            >
              {consoleData.organismBrainStrip.vetoClear ? (
                <ShieldCheck className="h-3 w-3" />
              ) : (
                <ShieldAlert className="h-3 w-3" />
              )}
              {consoleData.organismBrainStrip.vetoClear ? 'VETO CLEAR' : 'VETO ACTIVE'} ·{' '}
              {consoleData.organismBrainStrip.queenAction}
            </span>
            <span className="rounded-md border border-violet-400/35 bg-violet-500/10 px-2 py-0.5 text-violet-200">
              Ψ COLLAPSE {consoleData.organismBrainStrip.observerActionable} ({consoleData.organismBrainStrip.observerDominantSymbol}{' '}
              {consoleData.organismBrainStrip.observerDominantAction})
            </span>
            <span className="hidden rounded-md border border-sky-400/30 bg-sky-500/10 px-2 py-0.5 text-sky-200 lg:inline-flex">
              AFFECT: {consoleData.organismBrainStrip.dominantEmotion.toUpperCase()} ({consoleData.organismBrainStrip.boldnessMultiplier.toFixed(2)}x)
            </span>
            <span className="hidden rounded-md border border-amber-400/30 bg-amber-500/10 px-2 py-0.5 text-amber-200 xl:inline-flex items-center gap-1">
              <Sun className="h-3 w-3" />
              Kp {consoleData.organismBrainStrip.kpIndex} · BOTS {consoleData.organismBrainStrip.botActivityPct}% · NEWS{' '}
              {consoleData.organismBrainStrip.newsRiskLevel}
            </span>
            {consoleData.metabolicGoalDesk && (
              <span className="hidden rounded-md border border-cyan-400/30 bg-cyan-500/10 px-2 py-0.5 text-cyan-200 2xl:inline-flex">
                {consoleData.metabolicGoalDesk.sessionBand.replace(/_/g, ' ')} ({consoleData.metabolicGoalDesk.liquidityMultiplier}x)
              </span>
            )}
          </div>

          <div className="flex items-center gap-1.5">
            <div className="flex items-center rounded-md border border-[#1d364a] bg-[#050f18] p-0.5">
              <button
                type="button"
                onClick={() => {
                  setChartLayout('1x1');
                  setChartExpanded(false);
                }}
                className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] font-semibold transition ${
                  chartLayout === '1x1' && !chartExpanded
                    ? 'bg-[#153549] text-[#4fd1b5]'
                    : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                }`}
                title="Standard 3-Column TradingView Desk"
              >
                <LayoutGrid className="h-3 w-3" />
                1×1 Desk
              </button>
              <button
                type="button"
                onClick={() => {
                  setChartLayout('2x1');
                  setChartExpanded(false);
                }}
                className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] font-semibold transition ${
                  chartLayout === '2x1'
                    ? 'bg-[#e5be67] text-[#061119]'
                    : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                }`}
                title="Dual Split-Screen TradingView Comparison"
              >
                <Columns2 className="h-3 w-3" />
                2×1 Split
              </button>
              <button
                type="button"
                onClick={() => {
                  setChartLayout('2x2');
                  setChartExpanded(false);
                }}
                className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[10px] font-semibold transition ${
                  chartLayout === '2x2'
                    ? 'bg-[#4fd1b5] text-[#061119]'
                    : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                }`}
                title="Institutional 4-Monitor 2×2 Quad TradingView Grid"
              >
                <LayoutGrid className="h-3 w-3" />
                2×2 Quad
              </button>
            </div>
          </div>
        </section>
      )}

      {/* PRO EXCHANGE 3-COLUMN WORKSTATION: Watchlist | Interactive TradingView Candles & Forecasts | L2 Depth + Fee-Net Ticket */}
      <section className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* LEFT COLUMN (Capital.com + Alpaca Multi-Asset Watchlist Rail) */}
        <div
          className={`flex flex-col overflow-hidden rounded-xl border border-[#24435a]/80 bg-[#071420]/85 backdrop-blur-xl ${
            chartExpanded || chartLayout === '2x2' ? 'hidden' : 'xl:col-span-3'
          }`}
        >
          <div className="border-b border-[#1c3548] bg-[#0a1b29]/90 px-3.5 py-3">
            <div className="flex items-center justify-between">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                Multi-Venue Markets ({filteredWatchlist.length})
              </h2>
              <span className="font-mono text-[10px] text-[#4fd1b5]">4 EXCHANGES</span>
            </div>
            <div className="relative mt-2">
              <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-[#6f8a9c]" />
              <input
                type="text"
                value={watchlistSearch}
                onChange={(e) => setWatchlistSearch(e.target.value)}
                placeholder="Filter pair, stock, venue..."
                className="w-full rounded-md border border-[#203b4f] bg-[#050f18] py-1.5 pl-8 pr-2.5 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none"
              />
            </div>
            <div className="mt-2 flex flex-wrap gap-1">
              {categories.map((cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => setWatchlistCategory(cat)}
                  className={`rounded border px-2 py-0.5 font-mono text-[10px] transition ${
                    watchlistCategory === cat
                      ? 'border-[#e5be67]/60 bg-[#e5be67]/15 text-[#e5be67]'
                      : 'border-[#1a3142] bg-[#061119] text-[#8ea6b5] hover:text-[#edf4f7]'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          <div className="max-h-[530px] flex-1 divide-y divide-[#122636] overflow-y-auto">
            {filteredWatchlist.map((item) => {
              const active = item.symbol === selectedSymbol;
              return (
                <button
                  key={item.symbol}
                  type="button"
                  onClick={() => handleSelectMarket(item)}
                  className={`flex w-full items-center justify-between gap-2 px-3.5 py-2.5 text-left transition ${
                    active
                      ? 'bg-gradient-to-r from-[#123144] to-[#0a1d2b] ring-1 ring-inset ring-[#4fd1b5]/40'
                      : 'hover:bg-[#0c1f2e]/70'
                  }`}
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span className="font-mono text-xs font-bold text-[#edf4f7]">{item.symbol}</span>
                      <span
                        className={`rounded border px-1 py-0.2 font-mono text-[9px] ${
                          VENUE_STYLES[item.venue] ?? 'border-[#25455c] text-[#8ea6b5]'
                        }`}
                      >
                        {item.venue}
                      </span>
                    </div>
                    <div className="mt-0.5 flex items-center gap-1.5 truncate text-[10px] text-[#6f8a9c]">
                      <span className="truncate">{item.displayName}</span>
                      {item.underwrittenApproved && item.netEvBps !== null && item.netEvBps !== undefined && (
                        <span className="rounded bg-[#4fd1b5]/15 px-1 font-mono text-[8.5px] font-bold text-[#4fd1b5]">
                          +{item.netEvBps.toFixed(0)}bp EV
                        </span>
                      )}
                      {item.collapseAction && (
                        <span className="rounded bg-violet-500/20 px-1 font-mono text-[8.5px] font-bold text-violet-200">
                          Ψ {item.collapseAction.replace('_', ' ')}
                        </span>
                      )}
                      {!item.underwrittenApproved && !item.collapseAction && item.waveState && (
                        <span className="font-mono text-[9px] text-[#4fd1b5]">· {item.waveState}</span>
                      )}
                    </div>
                  </div>

                  <div className="shrink-0 text-right font-mono tabular-nums">
                    <div className="text-xs font-semibold text-[#edf4f7]">
                      {item.price > 0 ? fmtPx(item.price) : 'Live WS'}
                    </div>
                    <div className="mt-0.5 flex items-center justify-end gap-1.5 text-[10px]">
                      <span className={item.change24hPct >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                        {item.change24hPct >= 0 ? '+' : ''}
                        {item.change24hPct.toFixed(2)}%
                      </span>
                      <span className="text-[#5d798c]">{item.spreadBps}bp</span>
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* CENTER COLUMN (TradingView × Aureon Interactive Chart Engine — Supports 1×1, 2×1 Split, 2×2 Quad & Fullscreen Focus) */}
        <div
          className={`flex flex-col space-y-4 ${
            chartExpanded ? 'xl:col-span-12' : chartLayout === '2x2' ? 'xl:col-span-9' : 'xl:col-span-6'
          }`}
        >
          {chartLayout === '2x2' && !chartExpanded ? (
            <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
              <FusionCandlestickChart
                data={candleData}
                symbol={selectedSymbol}
                interval={timeframe}
                loading={loadingCandles}
                onIntervalChange={setTimeframe}
                onRefresh={() => void fetchCandles(selectedSymbol, timeframe)}
                compact
                orderPreview={orderPreview}
                onPricePick={handlePickLimitPrice}
                symbolOptions={watchlist.map((w) => w.symbol)}
                onSymbolChange={setSelectedSymbol}
                activeStrategyId={activeStrategyId}
              />
              <FusionCandlestickChart
                data={secondaryCandleData}
                symbol={secondarySymbol}
                interval={secondaryTimeframe}
                loading={loadingSecondary}
                onIntervalChange={setSecondaryTimeframe}
                onRefresh={() => void fetchSecondaryCandles(secondarySymbol, secondaryTimeframe)}
                compact
                symbolOptions={watchlist.map((w) => w.symbol)}
                onSymbolChange={setSecondarySymbol}
                activeStrategyId={activeStrategyId}
              />
              <FusionCandlestickChart
                data={tertiaryCandleData}
                symbol={tertiarySymbol}
                interval={tertiaryTimeframe}
                loading={loadingTertiary}
                onIntervalChange={setTertiaryTimeframe}
                onRefresh={() => setTertiarySymbol((s) => s)}
                compact
                symbolOptions={watchlist.map((w) => w.symbol)}
                onSymbolChange={setTertiarySymbol}
                activeStrategyId={activeStrategyId}
              />
              <FusionCandlestickChart
                data={quaternaryCandleData}
                symbol={quaternarySymbol}
                interval={quaternaryTimeframe}
                loading={loadingQuaternary}
                onIntervalChange={setQuaternaryTimeframe}
                onRefresh={() => setQuaternarySymbol((s) => s)}
                compact
                symbolOptions={watchlist.map((w) => w.symbol)}
                onSymbolChange={setQuaternarySymbol}
                activeStrategyId={activeStrategyId}
              />
            </div>
          ) : chartLayout === '2x1' && !chartExpanded ? (
            <div className="grid grid-cols-1 gap-3">
              <FusionCandlestickChart
                data={candleData}
                symbol={selectedSymbol}
                interval={timeframe}
                loading={loadingCandles}
                onIntervalChange={setTimeframe}
                onRefresh={() => void fetchCandles(selectedSymbol, timeframe)}
                compact
                orderPreview={orderPreview}
                onPricePick={handlePickLimitPrice}
                isExpanded={chartExpanded}
                onToggleExpand={() => setChartExpanded((v) => !v)}
                activeStrategyId={activeStrategyId}
              />
              <FusionCandlestickChart
                data={secondaryCandleData}
                symbol={secondarySymbol}
                interval={secondaryTimeframe}
                loading={loadingSecondary}
                onIntervalChange={setSecondaryTimeframe}
                onRefresh={() => void fetchSecondaryCandles(secondarySymbol, secondaryTimeframe)}
                compact
                symbolOptions={watchlist.map((w) => w.symbol)}
                onSymbolChange={setSecondarySymbol}
                activeStrategyId={activeStrategyId}
              />
            </div>
          ) : (
            <FusionCandlestickChart
              data={candleData}
              symbol={selectedSymbol}
              interval={timeframe}
              loading={loadingCandles}
              onIntervalChange={setTimeframe}
              onRefresh={() => void fetchCandles(selectedSymbol, timeframe)}
              orderPreview={orderPreview}
              onPricePick={handlePickLimitPrice}
              isExpanded={chartExpanded}
              onToggleExpand={() => setChartExpanded((v) => !v)}
              activeStrategyId={activeStrategyId}
            />
          )}

          {/* Gary Leckey Fluid-Wave 6-Factor Energy Shaper Strip (Under Chart) */}
          {consoleData?.fluidWaveSixFactor && (
            <div className="rounded-xl border border-[#213f55]/80 bg-[#071420]/85 p-3.5 backdrop-blur-xl">
              <div className="flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono">
                <span className="inline-flex items-center gap-1.5 font-semibold uppercase tracking-wider text-[#4fd1b5]">
                  <Waves className="h-3.5 w-3.5 text-[#e5be67]" />
                  Inner Market Physics · 6-Factor Energy Shaper
                </span>
                <span className="text-[#e5be67]">
                  Re={consoleData.fluidWaveSummary?.crypto_reynolds?.toFixed(1) ?? '—'} (
                  {consoleData.fluidWaveSummary?.fluid_regime ?? '—'}) ·{' '}
                  {consoleData.fluidWaveSummary?.cymatic_pattern ?? '—'} ·{' '}
                  {consoleData.fluidWaveSummary?.thinking_pathways_online ?? '7/7'} Paths
                </span>
              </div>
              <div className="mt-2.5 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
                {Object.entries(consoleData.fluidWaveSixFactor).map(([k, pct]) => (
                  <div key={k} className="rounded-lg border border-[#183144] bg-[#06111a] p-2 font-mono">
                    <div className="truncate text-[9px] text-[#8ea6b5]">{k.replace(/_/g, ' ')}</div>
                    <div className="mt-0.5 text-xs font-bold text-[#edf4f7]">{Number(pct).toFixed(1)}%</div>
                    <div className="mt-1 h-1 w-full overflow-hidden rounded-full bg-[#132636]">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-[#4fd1b5] to-[#e5be67]"
                        style={{ width: `${Math.min(100, Math.round(Number(pct) * 2.4))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* RIGHT COLUMN (Kraken Pro L2 Depth Book + Alpaca/Binance Unified Execution Ticket) */}
        <div className={`flex flex-col space-y-4 ${chartExpanded ? 'hidden' : 'xl:col-span-3'}`}>
          {/* Live L2 Order Book Depth Ladder & Recent Market Trades Tape (Binance / Kraken Pro Toggle) */}
          <div className="overflow-hidden rounded-xl border border-[#24435a]/80 bg-[#071420]/85 backdrop-blur-xl">
            <div className="flex items-center justify-between border-b border-[#1c3548] bg-[#0a1b29]/90 px-3 py-2">
              <div className="flex items-center gap-1 rounded-md bg-[#061119] p-0.5 font-mono text-[10px]">
                <button
                  type="button"
                  onClick={() => setBookPanelMode('book')}
                  className={`rounded px-2 py-1 font-semibold transition ${
                    bookPanelMode === 'book'
                      ? 'bg-[#163449] text-[#edf4f7]'
                      : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                  }`}
                >
                  Order Book
                </button>
                <button
                  type="button"
                  onClick={() => setBookPanelMode('tape')}
                  className={`rounded px-2 py-1 font-semibold transition ${
                    bookPanelMode === 'tape'
                      ? 'bg-[#163449] text-[#4fd1b5]'
                      : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                  }`}
                >
                  Live Tape ({candleData?.recentTrades?.length ?? 0})
                </button>
              </div>
              <span className="font-mono text-[10px] text-[#4fd1b5]">
                {orderBook ? `${orderBook.spreadBps.toFixed(2)}bp` : 'Sync'}
              </span>
            </div>

            {bookPanelMode === 'book' ? (
              <div className="p-2.5 font-mono text-[10px] tabular-nums">
                <div className="grid grid-cols-3 pb-1 text-[9px] uppercase text-[#6f8a9c]">
                  <span>Price</span>
                  <span className="text-right">Size</span>
                  <span className="text-right">Total</span>
                </div>

                {/* Asks (Reversed so best ask sits above mid — click any level to populate Limit Price) */}
                <div className="space-y-0.5">
                  {(orderBook?.asks ?? []).slice(0, 6).reverse().map((lvl, idx) => (
                    <button
                      key={`a-${idx}`}
                      type="button"
                      onClick={() => handlePickLimitPrice(lvl.price)}
                      title="Click to populate Limit price"
                      className="relative grid w-full grid-cols-3 rounded px-1 py-0.5 text-left transition hover:bg-rose-500/15"
                    >
                      <div
                        className="pointer-events-none absolute inset-y-0 right-0 rounded bg-rose-500/15"
                        style={{ width: `${lvl.depthPct}%` }}
                      />
                      <span className="relative z-10 text-rose-300">{fmtPx(lvl.price).replace('$', '')}</span>
                      <span className="relative z-10 text-right text-[#cfe0e8]">{lvl.size.toFixed(4)}</span>
                      <span className="relative z-10 text-right text-[#8ea6b5]">{lvl.total.toFixed(3)}</span>
                    </button>
                  ))}
                </div>

                {/* Mid-Price & Orderbook Imbalance Bar */}
                <div className="my-1.5 flex items-center justify-between rounded border border-[#1d3a4e] bg-[#061119] px-2 py-1">
                  <span className="text-xs font-bold text-[#e5be67]">
                    {activePrice > 0 ? fmtPx(activePrice) : '—'}
                  </span>
                  <span
                    className={`text-[10px] font-semibold ${
                      (orderBook?.imbalance ?? 0) >= 0 ? 'text-[#4fd1b5]' : 'text-rose-300'
                    }`}
                  >
                    OBI {(orderBook?.imbalance ?? 0) >= 0 ? '+' : ''}
                    {((orderBook?.imbalance ?? 0) * 100).toFixed(1)}%
                  </span>
                </div>

                {/* Bids (Click any level to populate Limit Price) */}
                <div className="space-y-0.5">
                  {(orderBook?.bids ?? []).slice(0, 6).map((lvl, idx) => (
                    <button
                      key={`b-${idx}`}
                      type="button"
                      onClick={() => handlePickLimitPrice(lvl.price)}
                      title="Click to populate Limit price"
                      className="relative grid w-full grid-cols-3 rounded px-1 py-0.5 text-left transition hover:bg-emerald-500/15"
                    >
                      <div
                        className="pointer-events-none absolute inset-y-0 right-0 rounded bg-emerald-500/15"
                        style={{ width: `${lvl.depthPct}%` }}
                      />
                      <span className="relative z-10 text-[#4fd1b5]">{fmtPx(lvl.price).replace('$', '')}</span>
                      <span className="relative z-10 text-right text-[#cfe0e8]">{lvl.size.toFixed(4)}</span>
                      <span className="relative z-10 text-right text-[#8ea6b5]">{lvl.total.toFixed(3)}</span>
                    </button>
                  ))}
                </div>

                <div className="mt-1.5 truncate border-t border-[#152a3a] pt-1 text-[9px] text-[#6f8a9c]">
                  {orderBook?.source ?? 'Live exchange orderbook'}
                </div>
              </div>
            ) : (
              <div className="p-2.5 font-mono text-[10px] tabular-nums">
                <div className="grid grid-cols-3 pb-1 text-[9px] uppercase text-[#6f8a9c]">
                  <span>Price</span>
                  <span className="text-right">Size</span>
                  <span className="text-right">UTC</span>
                </div>
                {(candleData?.recentTrades?.length ?? 0) === 0 ? (
                  <div className="py-10 text-center text-[10px] text-[#8ea6b5]">
                    {candleData?.tradesSource ?? 'Select a crypto market for live public tick tape.'}
                  </div>
                ) : (
                  <div className="max-h-[225px] space-y-0.5 overflow-y-auto">
                    {(candleData?.recentTrades ?? []).map((tr) => (
                      <button
                        key={tr.id}
                        type="button"
                        onClick={() => handlePickLimitPrice(tr.price)}
                        title="Click print to populate Limit price"
                        className="grid w-full grid-cols-3 rounded px-1 py-0.5 text-left hover:bg-[#0d2130]"
                      >
                        <span className={tr.side === 'BUY' ? 'text-[#4fd1b5]' : 'text-rose-300'}>
                          {fmtPx(tr.price).replace('$', '')}
                        </span>
                        <span className="text-right text-[#cfe0e8]">{tr.size.toFixed(4)}</span>
                        <span className="text-right text-[#6f8a9c]">
                          {new Date(tr.time).toLocaleTimeString('en-GB', { hour12: false })}
                        </span>
                      </button>
                    ))}
                  </div>
                )}
                <div className="mt-1.5 truncate border-t border-[#152a3a] pt-1 text-[9px] text-[#6f8a9c]">
                  {candleData?.tradesSource ?? 'Live public execution tape'}
                </div>
              </div>
            )}
          </div>

          {/* Unified Paper / Shadow Execution Ticket (Alpaca + Kraken Pro Style) */}
          <div className="rounded-xl border border-[#24435a]/80 bg-[#071420]/85 p-3.5 backdrop-blur-xl">
            <div className="flex items-center justify-between border-b border-[#1c3548] pb-2.5">
              <span className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                Fusion Order Ticket
              </span>
              <span className="rounded border border-[#4fd1b5]/30 bg-[#4fd1b5]/10 px-1.5 py-0.5 font-mono text-[9px] text-[#4fd1b5]">
                SHADOW / PAPER SAFE
              </span>
            </div>

            <form onSubmit={handleSubmit} className="mt-3 space-y-2.5 text-xs">
              {/* Market vs Limit Type Switcher */}
              <div className="grid grid-cols-2 gap-1 rounded-md border border-[#1a3346] bg-[#050f18] p-0.5 font-mono text-[10px]">
                {(['MARKET', 'LIMIT'] as const).map((t) => (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setOrderType(t)}
                    className={`rounded py-1 font-semibold transition ${
                      orderType === t ? 'bg-[#163449] text-[#e5be67]' : 'text-[#7f99aa] hover:text-[#edf4f7]'
                    }`}
                  >
                    {t}
                  </button>
                ))}
              </div>

              <div className="grid grid-cols-2 gap-1.5">
                <button
                  type="button"
                  onClick={() => setSide('LONG')}
                  className={`rounded-lg border py-2 font-mono text-xs font-bold transition ${
                    side === 'LONG'
                      ? 'border-[#4fd1b5] bg-[#10383a] text-[#4fd1b5] shadow-[0_0_16px_rgba(79,209,181,0.2)]'
                      : 'border-[#1d3548] bg-[#061119] text-[#8ea6b5]'
                  }`}
                >
                  BUY / LONG
                </button>
                <button
                  type="button"
                  onClick={() => setSide('SHORT')}
                  className={`rounded-lg border py-2 font-mono text-xs font-bold transition ${
                    side === 'SHORT'
                      ? 'border-rose-400 bg-rose-500/20 text-rose-300 shadow-[0_0_16px_rgba(244,63,94,0.2)]'
                      : 'border-[#1d3548] bg-[#061119] text-[#8ea6b5]'
                  }`}
                >
                  SELL / SHORT
                </button>
              </div>

              {orderType === 'LIMIT' && (
                <label className="block">
                  <span className="text-[10px] text-[#8ea6b5]">
                    Limit Price (click Book/Tape or double-click chart)
                  </span>
                  <input
                    type="number"
                    step="any"
                    min="0"
                    value={limitPrice}
                    onChange={(e) => setLimitPrice(e.target.value)}
                    placeholder={activePrice > 0 ? activePrice.toString() : '0.00'}
                    className="mt-1 w-full rounded-md border border-[#2a4d66] bg-[#050f18] px-2.5 py-1.5 font-mono text-xs text-[#e5be67] focus:border-[#4fd1b5] focus:outline-none"
                  />
                </label>
              )}

              <div className="grid grid-cols-2 gap-2">
                <label className="block">
                  <span className="text-[10px] text-[#8ea6b5]">Venue</span>
                  <select
                    value={exchange}
                    onChange={(e) => setExchange(e.target.value as 'Kraken' | 'Binance' | 'Alpaca' | 'Capital')}
                    className="mt-1 w-full rounded-md border border-[#22394c] bg-[#050f18] px-2.5 py-1.5 font-mono text-xs text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
                  >
                    <option value="Kraken">Kraken</option>
                    <option value="Binance">Binance</option>
                    <option value="Capital">Capital.com</option>
                    <option value="Alpaca">Alpaca</option>
                  </select>
                </label>

                <label className="block">
                  <span className="text-[10px] text-[#8ea6b5]">Quantity ({selectedSymbol.split('/')[0]})</span>
                  <input
                    type="number"
                    step="any"
                    min="0.0001"
                    value={qty}
                    onChange={(e) => setQty(e.target.value)}
                    required
                    className="mt-1 w-full rounded-md border border-[#22394c] bg-[#050f18] px-2.5 py-1.5 font-mono text-xs text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
                  />
                </label>
              </div>

              {/* Quick Notional Presets (Binance / Kraken style) */}
              <div className="grid grid-cols-4 gap-1 font-mono text-[10px]">
                {[10, 25, 100, 500].map((amt) => (
                  <button
                    key={amt}
                    type="button"
                    onClick={() => applyNotionalPreset(amt)}
                    className="rounded border border-[#1d374a] bg-[#061119] py-1 text-[#9cb4c3] transition hover:border-[#e5be67] hover:text-[#e5be67]"
                  >
                    ${amt}
                  </button>
                ))}
              </div>

              {/* TP / SL Bracket Preview (Live-Plotted on TradingView Chart!) */}
              <div className="rounded-lg border border-[#193347] bg-[#050f18] p-2">
                <div className="flex items-center justify-between font-mono text-[10px]">
                  <label className="inline-flex cursor-pointer items-center gap-1.5 text-[#cfe0e8]">
                    <input
                      type="checkbox"
                      checked={enableTpSl}
                      onChange={(e) => setEnableTpSl(e.target.checked)}
                      className="accent-[#4fd1b5]"
                    />
                    Chart TP / SL Bracket
                  </label>
                  <span className="text-[#e5be67]">R:R {feeNetMetrics.rr.toFixed(2)}x</span>
                </div>
                {enableTpSl && (
                  <div className="mt-2 grid grid-cols-2 gap-1.5 font-mono text-[10px]">
                    <label className="block">
                      <span className="text-[9px] text-[#4fd1b5]">Take Profit %</span>
                      <input
                        type="number"
                        step="0.1"
                        min="0.1"
                        max="50"
                        value={tpPct}
                        onChange={(e) => setTpPct(Math.max(0.1, Number(e.target.value) || 0.5))}
                        className="mt-0.5 w-full rounded border border-[#1e3c4f] bg-[#071522] px-2 py-1 text-xs text-[#4fd1b5]"
                      />
                    </label>
                    <label className="block">
                      <span className="text-[9px] text-rose-300">Stop Loss %</span>
                      <input
                        type="number"
                        step="0.1"
                        min="0.1"
                        max="50"
                        value={slPct}
                        onChange={(e) => setSlPct(Math.max(0.1, Number(e.target.value) || 0.5))}
                        className="mt-0.5 w-full rounded border border-[#1e3c4f] bg-[#071522] px-2 py-1 text-xs text-rose-300"
                      />
                    </label>
                  </div>
                )}
              </div>

              {/* Real Exchange Fee-Net & Aureon Cognitive Gate Readout */}
              <div className="space-y-1 rounded-lg border border-[#172e40] bg-[#050f18] p-2.5 font-mono text-[10px]">
                <div className="flex justify-between">
                  <span className="text-[#6f8a9c]">Est. Notional</span>
                  <span className="text-[#edf4f7]">
                    ${estNotional.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#6f8a9c]">{exchange} RT Fee ({activeVenueFee.frictionBps}bp)</span>
                  <span className="text-amber-200">-${feeNetMetrics.feeUsd.toFixed(3)}</span>
                </div>
                {enableTpSl && (
                  <div className="flex justify-between">
                    <span className="text-[#6f8a9c]">Net TP / Max SL</span>
                    <span>
                      <span className="text-[#4fd1b5]">+${feeNetMetrics.netTpUsd.toFixed(2)}</span> /{' '}
                      <span className="text-rose-300">-${feeNetMetrics.maxLossUsd.toFixed(2)}</span>
                    </span>
                  </div>
                )}
                <div className="flex justify-between border-t border-[#14293a] pt-1">
                  <span className="text-[#6f8a9c]">Organism Gate</span>
                  <span
                    className={
                      candleData?.aureonOverlays?.symbolSignalGate?.vetoClear === false
                        ? 'text-rose-300'
                        : 'text-[#4fd1b5]'
                    }
                  >
                    {candleData?.aureonOverlays?.symbolSignalGate
                      ? `${candleData.aureonOverlays.symbolSignalGate.overallBias.replace('_', ' ')} · ${candleData.aureonOverlays.symbolSignalGate.boldnessMultiplier.toFixed(2)}x`
                      : pr
                        ? `Brier ${pr.recalibratedBrier.toFixed(4)}`
                        : 'SYNCING'}
                  </span>
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className={`inline-flex w-full items-center justify-center gap-1.5 rounded-lg px-4 py-2.5 font-mono text-xs font-bold transition disabled:opacity-50 ${
                  side === 'LONG'
                    ? 'bg-gradient-to-r from-[#4fd1b5] to-[#e5be67] text-[#061119] hover:brightness-110'
                    : 'bg-gradient-to-r from-rose-500 to-amber-400 text-[#061119] hover:brightness-110'
                }`}
              >
                <Plus className="h-3.5 w-3.5" />
                {submitting ? 'Routing Intent...' : `Submit ${side} ${orderType} Paper Intent`}
              </button>
            </form>
          </div>
        </div>
      </section>

      {/* BOTTOM TABBED CONSOLE DRAWER — Open Trades | Open Shadows | Predictions Right vs Wrong | Inner World View */}
      <section className="overflow-hidden rounded-2xl border border-[#24435a]/80 bg-[#071420]/90 backdrop-blur-xl shadow-[0_14px_45px_rgba(0,0,0,0.45)]">
        {/* Drawer Navigation Tabs */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1c3548] bg-[#0a1b29]/95 px-4 py-2.5">
          <div className="flex flex-wrap items-center gap-1.5">
            {[
              {
                id: 'predictions' as const,
                label: 'Predictions: Right vs Wrong',
                badge: `${pr?.sampleRightCount ?? 0}✓ / ${pr?.sampleWrongCount ?? 0}✕`,
                icon: Target,
              },
              {
                id: 'open_trades' as const,
                label: 'Open Live & Paper Trades',
                badge: `${liveOpenTrades.length + paperPositions.length}`,
                icon: Layers,
              },
              {
                id: 'shadows' as const,
                label: 'Open Shadows & Verifications',
                badge: `${sh?.openShadows.length ?? 0} Active`,
                icon: Ghost,
              },
              {
                id: 'strategy_tester' as const,
                label: 'Strategy Tester & Equity Curve',
                badge: `${candleData?.aureonOverlays?.strategyBacktests?.find((s) => s.id === activeStrategyId)?.trades.length ?? 0} Trades`,
                icon: LineChart,
              },
              {
                id: 'correlations_arb' as const,
                label: 'Correlations, Solar-CME & Arb',
                badge: `${consoleData?.correlationAndHarmonics?.assetsMapped ?? 91} Assets`,
                icon: Network,
              },
              {
                id: 'execution_fabric' as const,
                label: 'Execution Fabric, Intents & Swaps',
                badge: `${consoleData?.executionFabric?.underwrittenCandidates.length ?? 0} Routes`,
                icon: GitMerge,
              },
              {
                id: 'world_view' as const,
                label: 'Inner Trading World View & Orca Sonar',
                badge: `${portfolio.whaleSignals.length} Proofs`,
                icon: Globe2,
              },
            ].map((tab) => {
              const Icon = tab.icon;
              const active = drawerTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setDrawerTab(tab.id)}
                  className={`inline-flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                    active
                      ? 'bg-gradient-to-r from-[#163449] to-[#0e2638] text-[#edf4f7] ring-1 ring-[#e5be67]/50'
                      : 'text-[#8ea6b5] hover:bg-[#0c2030] hover:text-[#edf4f7]'
                  }`}
                >
                  <Icon className={`h-3.5 w-3.5 ${active ? 'text-[#e5be67]' : 'text-[#6f8a9c]'}`} />
                  <span>{tab.label}</span>
                  <span
                    className={`rounded-full px-1.5 py-0.5 font-mono text-[10px] ${
                      active ? 'bg-[#e5be67]/20 text-[#e5be67]' : 'bg-[#061119] text-[#8ea6b5]'
                    }`}
                  >
                    {tab.badge}
                  </span>
                </button>
              );
            })}
          </div>

          <button
            type="button"
            onClick={() => void fetchConsole()}
            className="inline-flex items-center gap-1 rounded-md border border-[#24435a] bg-[#071420] px-2.5 py-1 font-mono text-[10px] text-[#9cb4c3] hover:border-[#4fd1b5] hover:text-[#4fd1b5]"
          >
            <RefreshCw className="h-3 w-3" />
            Sync Desk
          </button>
        </div>

        {/* TAB 1: PREDICTION SYSTEM FORECASTS — RIGHT VS WRONG FORENSICS */}
        {drawerTab === 'predictions' && (
          <div className="space-y-5 p-5">
            {/* Right vs Wrong Scorecard + Failure Mode Forensics */}
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
              <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4 lg:col-span-5">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                    Self-Rewarding Prediction Accuracy
                  </span>
                  <span className="font-mono text-[11px] text-[#4fd1b5]">
                    {(pr?.totalGradedTracked ?? 0).toLocaleString()} Total Graded
                  </span>
                </div>

                {/* Right vs Wrong Visual Ratio Bar */}
                <div className="mt-3">
                  <div className="flex items-center justify-between font-mono text-xs">
                    <span className="flex items-center gap-1 font-bold text-[#4fd1b5]">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      RIGHT: {pr?.sampleRightCount ?? 0} ({pr?.sampleHitRatePct.toFixed(1) ?? '0.0'}%)
                    </span>
                    <span className="flex items-center gap-1 font-bold text-rose-300">
                      <XCircle className="h-3.5 w-3.5" />
                      WRONG: {pr?.sampleWrongCount ?? 0}
                    </span>
                  </div>
                  <div className="mt-1.5 flex h-2.5 w-full overflow-hidden rounded-full bg-rose-500/30">
                    <div
                      className="h-full bg-gradient-to-r from-[#4fd1b5] to-emerald-400 transition-all"
                      style={{ width: `${Math.min(100, Math.max(0, pr?.sampleHitRatePct ?? 0))}%` }}
                    />
                  </div>
                </div>

                <div className="mt-3 grid grid-cols-3 gap-2 font-mono text-[11px]">
                  <div className="rounded border border-[#172f40] bg-[#091825] p-2">
                    <div className="text-[9px] text-[#6f8a9c]">PAVA BRIER</div>
                    <div className="font-bold text-[#e5be67]">{pr?.recalibratedBrier.toFixed(4) ?? '—'}</div>
                    <div className="text-[9px] text-[#4fd1b5]">-{pr?.brierReductionPct.toFixed(1) ?? '0'}% err</div>
                  </div>
                  <div className="rounded border border-[#172f40] bg-[#091825] p-2">
                    <div className="text-[9px] text-[#6f8a9c]">SELF-REWARD</div>
                    <div className="font-bold text-[#4fd1b5]">
                      {pr && pr.cumulativeRewardScore >= 0 ? '+' : ''}
                      {pr?.cumulativeRewardScore.toFixed(1) ?? '0'}
                    </div>
                    <div className="text-[9px] text-[#8ea6b5]">Best streak {pr?.bestWinStreak ?? 0}</div>
                  </div>
                  <div className="rounded border border-[#172f40] bg-[#091825] p-2">
                    <div className="text-[9px] text-[#6f8a9c]">5-W LEDGER</div>
                    <div className="font-bold text-[#edf4f7]">{pr?.validated5wHitRatePct.toFixed(1) ?? '0'}%</div>
                    <div className="text-[9px] text-[#8ea6b5]">{pr?.validated5wGraded ?? 0} graded</div>
                  </div>
                </div>
              </div>

              {/* Cognitive Self-Understanding & Why Wrong Breakdown */}
              <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4 lg:col-span-7">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-[#4fd1b5]">
                    <Sparkles className="h-3.5 w-3.5 text-[#e5be67]" />
                    Why Predictions Were Right vs Wrong · Organism Self-Calibration
                  </span>
                  <span className="font-mono text-[10px] text-[#e5be67]">
                    {pr?.cognitiveSelfUnderstanding?.calibration_improvement ??
                      `+20s Hydro Brier ${(pr?.btcHydro20sBrier ?? snapshot.btcHydro.signal.rollingBrier20s).toFixed(4)} (${pr?.btcHydro20sGraded ?? snapshot.btcHydro.gradedCount} graded)`}
                  </span>
                </div>

                {pr?.cognitiveSelfUnderstanding?.what_i_am_predicting ? (
                  <div className="mt-2.5 grid grid-cols-1 gap-2 text-[11px] sm:grid-cols-2">
                    <div className="rounded border border-[#172f40] bg-[#091825] p-2">
                      <div className="font-mono text-[9px] uppercase text-[#8ea6b5]">What I Am Predicting</div>
                      <div className="mt-0.5 text-[#edf4f7]">{pr.cognitiveSelfUnderstanding.what_i_am_predicting}</div>
                    </div>
                    <div className="rounded border border-[#172f40] bg-[#091825] p-2">
                      <div className="font-mono text-[9px] uppercase text-[#8ea6b5]">Where Global Energy Flows</div>
                      <div className="mt-0.5 font-mono text-[#e5be67]">
                        {pr.cognitiveSelfUnderstanding.where_global_energy_is_flowing}
                      </div>
                    </div>
                    <div className="rounded border border-emerald-500/25 bg-emerald-500/5 p-2">
                      <div className="font-mono text-[9px] uppercase text-[#4fd1b5]">Where I Was Right &amp; Rewarded</div>
                      <div className="mt-0.5 font-mono text-[#cfe0e8]">
                        {pr.cognitiveSelfUnderstanding.where_i_was_right_and_rewarded}
                      </div>
                    </div>
                    <div className="rounded border border-rose-400/25 bg-rose-500/5 p-2">
                      <div className="font-mono text-[9px] uppercase text-rose-300">Where I Was Wrong &amp; Recalibrated</div>
                      <div className="mt-0.5 font-mono text-[#cfe0e8]">
                        {pr.cognitiveSelfUnderstanding.where_i_was_wrong_and_recalibrated}
                      </div>
                    </div>
                  </div>
                ) : (
                  <p className="mt-2 text-xs leading-relaxed text-[#cfe0e8]">
                    {pr?.cognitiveSelfUnderstanding?.self_awareness_statement ??
                      'Continuously grading every multi-horizon energy, harmonic, temporal, +20s BTC Hydro, and shadow forecast against observed exchange prices, rewarding accurate probability calibration and isolating failure modes.'}
                  </p>
                )}

                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <span className="font-mono text-[10px] text-[#6f8a9c]">Failure-Mode Audit:</span>
                  {Object.keys(pr?.failureModeCounts ?? {}).length === 0 ? (
                    <span className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 font-mono text-[10px] text-[#4fd1b5]">
                      0 Recent Failure Modes
                    </span>
                  ) : (
                    Object.entries(pr?.failureModeCounts ?? {}).map(([mode, count]) => (
                      <span
                        key={mode}
                        className="rounded border border-rose-400/30 bg-rose-500/10 px-2 py-0.5 font-mono text-[10px] text-rose-200"
                      >
                        {mode.replace(/_/g, ' ')}: {count}
                      </span>
                    ))
                  )}
                </div>

                {(pr?.selfRewardSummary?.lessons_this_cycle?.length ?? 0) > 0 && (
                  <div className="mt-2 truncate font-mono text-[10px] text-[#9cb4c3]">
                    Latest Recalibration: {pr?.selfRewardSummary?.lessons_this_cycle?.[0]}
                  </div>
                )}
              </div>
            </div>

            {/* PAVA Isotonic Reliability Curve + 12-Domain Bucket Posteriors */}
            {((pr?.pavaIsotonicBins?.length ?? 0) > 0 || (pr?.bucketPosteriors?.length ?? 0) > 0) && (
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
                {(pr?.pavaIsotonicBins?.length ?? 0) > 0 && (
                  <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4 lg:col-span-4">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                        PAVA Reliability Curve
                      </span>
                      <span className="font-mono text-[10px] text-[#4fd1b5]">
                        ECE {pr?.recalibratedEce.toFixed(4)}
                      </span>
                    </div>
                    <svg viewBox="0 0 260 155" className="mt-2 h-[145px] w-full">
                      <line x1="28" y1="132" x2="245" y2="14" stroke="#2c4b63" strokeDasharray="3 3" strokeWidth="1" />
                      <line x1="28" y1="132" x2="245" y2="132" stroke="#183042" strokeWidth="1" />
                      <line x1="28" y1="14" x2="28" y2="132" stroke="#183042" strokeWidth="1" />
                      <polyline
                        fill="none"
                        stroke="#4fd1b5"
                        strokeWidth="2"
                        points={(pr?.pavaIsotonicBins ?? [])
                          .map((val, idx, arr) => {
                            const x = 28 + (idx / Math.max(1, arr.length - 1)) * 217;
                            const y = 132 - Math.min(1, Math.max(0, val)) * 118;
                            return `${x.toFixed(1)},${y.toFixed(1)}`;
                          })
                          .join(' ')}
                      />
                      {(pr?.pavaIsotonicBins ?? []).map((val, idx, arr) => {
                        const x = 28 + (idx / Math.max(1, arr.length - 1)) * 217;
                        const y = 132 - Math.min(1, Math.max(0, val)) * 118;
                        return <circle key={idx} cx={x} cy={y} r="3" fill="#e5be67" />;
                      })}
                      <text x="30" y="146" fill="#6f8a9c" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                        Predicted Prob 10% → 100% (dashed = ideal y=x)
                      </text>
                    </svg>
                  </div>
                )}

                {(pr?.bucketPosteriors?.length ?? 0) > 0 && (
                  <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4 lg:col-span-8">
                    <div className="mb-2 flex items-center justify-between">
                      <span className="text-xs font-semibold uppercase tracking-wider text-[#4fd1b5]">
                        Domain &amp; Asset-Bucket Accuracy Matrix ({pr?.bucketPosteriors?.length ?? 0} Domains)
                      </span>
                      <span className="font-mono text-[10px] text-[#8ea6b5]">
                        Sorted by directional hit rate
                      </span>
                    </div>
                    <div className="max-h-[150px] overflow-auto">
                      <table className="w-full border-collapse text-left font-mono text-[10px] tabular-nums">
                        <thead className="sticky top-0 bg-[#091825] text-[#6f8a9c]">
                          <tr>
                            <th className="py-1 pr-2">Bucket</th>
                            <th className="py-1 pr-2 text-right">Samples</th>
                            <th className="py-1 pr-2 text-right">Dir Hit %</th>
                            <th className="py-1 pr-2 text-right">Hurdle Hit %</th>
                            <th className="py-1 pr-2 text-right">Raw Brier</th>
                            <th className="py-1 text-right">Credibility Wt</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#122636]">
                          {(pr?.bucketPosteriors ?? []).map((bp) => (
                            <tr key={bp.bucket} className="hover:bg-[#0d2130]/60">
                              <td className="py-1 pr-2 font-semibold text-[#edf4f7]">{bp.bucket}</td>
                              <td className="py-1 pr-2 text-right text-[#8ea6b5]">{bp.n}</td>
                              <td className={`py-1 pr-2 text-right font-semibold ${bp.directionHitRatePct >= 50 ? 'text-[#4fd1b5]' : 'text-[#e5be67]'}`}>
                                {bp.directionHitRatePct.toFixed(1)}%
                              </td>
                              <td className="py-1 pr-2 text-right text-[#cfe0e8]">{bp.realizedHitRatePct.toFixed(1)}%</td>
                              <td className="py-1 pr-2 text-right text-[#8ea6b5]">{bp.rawBrier.toFixed(4)}</td>
                              <td className="py-1 text-right text-[#4fd1b5]">{bp.credibilityWeight.toFixed(2)}x</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Active Live Pending Forecasts Strip */}
            {(pr?.activeForecasts.length ?? 0) > 0 && (
              <div>
                <div className="mb-2 flex items-center justify-between">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                    Live Pending Forecasts ({pr?.pendingCount ?? 0} Active Across Energy · Temporal · 5-W)
                  </h3>
                  <span className="font-mono text-[10px] text-[#8ea6b5]">Real-time ungraded queue</span>
                </div>
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
                  {(pr?.activeForecasts ?? []).slice(0, 8).map((af) => (
                    <div
                      key={`${af.system}-${af.id}`}
                      className="rounded-lg border border-[#1a3346] bg-[#06121c] p-2.5 font-mono text-[10px]"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="truncate font-bold text-[#edf4f7]">{af.target}</span>
                        <span className="shrink-0 rounded bg-[#10293a] px-1.5 py-0.5 text-[9px] text-[#4fd1b5]">
                          {af.direction} · {(af.probability * 100).toFixed(0)}%
                        </span>
                      </div>
                      <div className="mt-1 flex items-center justify-between text-[#8ea6b5]">
                        <span>{af.system.replace(/_/g, ' ')}</span>
                        <span className="text-[#e5be67]">{af.horizonLabel}</span>
                      </div>
                      <div className="mt-1 truncate text-[9px] text-[#6f8a9c]" title={af.basis}>
                        {af.basis}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Filterable Graded Right vs Wrong Ledger */}
            <div>
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#edf4f7]">
                  Graded Prediction Outcomes — Where Aureon Was Right vs Wrong ({filteredPredictions.length})
                </h3>
                <div className="flex flex-wrap items-center gap-1 font-mono text-[10px]">
                  {(
                    [
                      ['ALL', 'All'],
                      ['RIGHT', '✓ Right Only'],
                      ['WRONG', '✕ Wrong Only'],
                      ['ENERGY_ENGINE', 'Energy Engine'],
                      ['VALIDATED_5W', '5-W Validated'],
                      ['TEMPORAL_PLAN', 'Temporal ETA'],
                      ['SHADOW_ENGINE', 'Shadow Verify'],
                    ] as Array<[PredictionFilter, string]>
                  ).map(([id, label]) => (
                    <button
                      key={id}
                      type="button"
                      onClick={() => setPredFilter(id)}
                      className={`rounded border px-2 py-1 transition ${
                        predFilter === id
                          ? 'border-[#4fd1b5] bg-[#11313d] text-[#4fd1b5]'
                          : 'border-[#1a3142] bg-[#061119] text-[#8ea6b5] hover:text-[#edf4f7]'
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="max-h-[380px] overflow-auto rounded-lg border border-[#183042]">
                <table className="w-full min-w-[920px] border-collapse text-left font-mono text-[11px] tabular-nums">
                  <thead className="sticky top-0 bg-[#091825] text-[10px] text-[#8ea6b5]">
                    <tr className="border-b border-[#1c3548]">
                      <th className="py-2 pl-3 pr-2">Verdict</th>
                      <th className="py-2 pr-3">Engine</th>
                      <th className="py-2 pr-3">Target</th>
                      <th className="py-2 pr-3">Call / Prob</th>
                      <th className="py-2 pr-3 text-right">Entry → Observed</th>
                      <th className="py-2 pr-3 text-right">Delta / Progress</th>
                      <th className="py-2 pr-3 text-right">Brier / Reward</th>
                      <th className="py-2 pr-3">Why Right or Wrong</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#122636]">
                    {filteredPredictions.map((row, idx) => (
                      <tr key={`${row.id}-${idx}`} className="hover:bg-[#0d2130]/70">
                        <td className="py-2 pl-3 pr-2">
                          <span
                            className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-bold ${
                              row.hit
                                ? 'border-emerald-500/40 bg-emerald-500/15 text-[#4fd1b5]'
                                : 'border-rose-400/40 bg-rose-500/15 text-rose-300'
                            }`}
                          >
                            {row.hit ? '✓ RIGHT' : '✕ WRONG'}
                          </span>
                        </td>
                        <td className="py-2 pr-3 text-[10px] text-[#8ea6b5]">
                          {row.system.replace(/_/g, ' ')} · {row.horizonLabel}
                        </td>
                        <td className="py-2 pr-3 font-semibold text-[#edf4f7]">{row.target}</td>
                        <td className="py-2 pr-3 text-[#e5be67]">
                          {row.predictedDirection} ({(row.probability * 100).toFixed(0)}%)
                        </td>
                        <td className="py-2 pr-3 text-right text-[#cfe0e8]">
                          {row.entryValue !== null && row.observedValue !== null
                            ? `${row.entryValue.toFixed(row.entryValue >= 100 ? 2 : 4)} → ${row.observedValue.toFixed(
                                row.observedValue >= 100 ? 2 : 4
                              )}`
                            : '—'}
                        </td>
                        <td
                          className={`py-2 pr-3 text-right font-semibold ${
                            (row.deltaPct ?? 0) >= 0 ? 'text-[#4fd1b5]' : 'text-rose-300'
                          }`}
                        >
                          {row.deltaPct !== null
                            ? `${row.deltaPct >= 0 ? '+' : ''}${row.deltaPct.toFixed(2)}%`
                            : '—'}
                        </td>
                        <td className="py-2 pr-3 text-right">
                          <span className="text-[#cfe0e8]">{row.brier !== null ? row.brier.toFixed(3) : '—'}</span>
                          {row.reward !== null && (
                            <span className={row.reward >= 0 ? ' text-[#4fd1b5]' : ' text-rose-300'}>
                              {' '}
                              ({row.reward >= 0 ? '+' : ''}
                              {row.reward.toFixed(3)})
                            </span>
                          )}
                        </td>
                        <td className="max-w-[280px] truncate py-2 pr-3 text-[10px] text-[#9cb4c3]" title={row.explanation}>
                          {row.explanation}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* TAB 2: OPEN LIVE TRADES & PAPER POSITIONS */}
        {drawerTab === 'open_trades' && (
          <div className="space-y-5 p-5">
            <div>
              <div className="mb-2.5 flex items-center justify-between">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#4fd1b5]">
                  Open Live Exchange Trades &amp; Broker Inventory ({liveOpenTrades.length})
                </h3>
                <span className="font-mono text-[10px] text-[#8ea6b5]">
                  Live Capital.com · Kraken Spot Fast-Profit · Alpaca Mirror
                </span>
              </div>
              {liveOpenTrades.length === 0 ? (
                <div className="rounded-lg border border-[#183042] bg-[#06121c] py-8 text-center text-xs text-[#8ea6b5]">
                  No open live broker positions currently mirrored.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-lg border border-[#183042]">
                  <table className="w-full min-w-[780px] border-collapse text-left font-mono text-xs tabular-nums">
                    <thead className="bg-[#091825] text-[10px] text-[#8ea6b5]">
                      <tr className="border-b border-[#1c3548]">
                        <th className="py-2.5 pl-3 pr-3">Venue</th>
                        <th className="py-2.5 pr-3">Symbol</th>
                        <th className="py-2.5 pr-3">Side</th>
                        <th className="py-2.5 pr-3 text-right">Quantity</th>
                        <th className="py-2.5 pr-3 text-right">Entry</th>
                        <th className="py-2.5 pr-3 text-right">Current Mark</th>
                        <th className="py-2.5 pr-3 text-right">Notional</th>
                        <th className="py-2.5 pr-3 text-right">Unrealized P&amp;L</th>
                        <th className="py-2.5 pr-3 text-right">Authority</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#122636]">
                      {liveOpenTrades.map((pos) => (
                        <tr key={pos.id} className="hover:bg-[#0d2130]/70">
                          <td className="py-2.5 pl-3 pr-3 text-[#e5be67]">{pos.venue}</td>
                          <td className="py-2.5 pr-3 font-bold text-[#edf4f7]">{pos.symbol}</td>
                          <td className="py-2.5 pr-3">
                            <span
                              className={`inline-flex items-center gap-0.5 ${
                                pos.side === 'LONG' ? 'text-[#4fd1b5]' : 'text-rose-400'
                              }`}
                            >
                              {pos.side === 'LONG' ? (
                                <ArrowUpRight className="h-3.5 w-3.5" />
                              ) : (
                                <ArrowDownRight className="h-3.5 w-3.5" />
                              )}
                              {pos.side}
                            </span>
                          </td>
                          <td className="py-2.5 pr-3 text-right text-[#cfe0e8]">
                            {pos.qty >= 100 ? pos.qty.toLocaleString(undefined, { maximumFractionDigits: 2 }) : pos.qty}
                          </td>
                          <td className="py-2.5 pr-3 text-right text-[#8ea6b5]">{fmtPx(pos.entryPrice)}</td>
                          <td className="py-2.5 pr-3 text-right text-[#edf4f7]">{fmtPx(pos.currentPrice)}</td>
                          <td className="py-2.5 pr-3 text-right text-[#edf4f7]">${pos.notionalUsd.toFixed(2)}</td>
                          <td
                            className={`py-2.5 pr-3 text-right font-semibold ${
                              pos.pnlUsd >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'
                            }`}
                          >
                            {pos.pnlUsd >= 0 ? '+' : ''}${pos.pnlUsd.toFixed(2)} ({pos.pnlPct >= 0 ? '+' : ''}
                            {pos.pnlPct.toFixed(2)}%)
                          </td>
                          <td className="py-2.5 pr-3 text-right">
                            <span className="rounded border border-[#1e4d48] bg-[#0e2a29] px-2 py-0.5 text-[10px] font-semibold text-[#4fd1b5]">
                              {pos.source.replace(/_/g, ' ')}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            {/* Tracked Paper / Console Positions */}
            <div>
              <div className="mb-2.5 flex items-center justify-between">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                  Console Paper Positions ({paperPositions.length})
                </h3>
                <span className="font-mono text-[10px] text-[#8ea6b5]">COST BASIS TRACKER ACTIVE</span>
              </div>
              {paperPositions.length === 0 ? (
                <div className="rounded-lg border border-[#183042] bg-[#06121c] py-6 text-center text-xs text-[#8ea6b5]">
                  No manual console paper positions open. Use the Fusion Order Ticket above to route a live-priced paper intent.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-lg border border-[#183042]">
                  <table className="w-full min-w-[680px] border-collapse text-left font-mono text-xs tabular-nums">
                    <thead className="bg-[#091825] text-[10px] text-[#8ea6b5]">
                      <tr className="border-b border-[#1c3548]">
                        <th className="py-2 pl-3 pr-3">Venue</th>
                        <th className="py-2 pr-3">Symbol</th>
                        <th className="py-2 pr-3">Side</th>
                        <th className="py-2 pr-3 text-right">Qty</th>
                        <th className="py-2 pr-3 text-right">Entry</th>
                        <th className="py-2 pr-3 text-right">Mark</th>
                        <th className="py-2 pr-3 text-right">P&amp;L</th>
                        <th className="py-2 pr-3 text-right">Close</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#122636]">
                      {paperPositions.map((pos) => (
                        <tr key={pos.id} className="hover:bg-[#0d2130]/70">
                          <td className="py-2 pl-3 pr-3 text-[#8ea6b5]">{'venue' in pos ? pos.venue : pos.exchange}</td>
                          <td className="py-2 pr-3 font-semibold text-[#edf4f7]">{pos.symbol}</td>
                          <td className={`py-2 pr-3 ${pos.side === 'LONG' ? 'text-[#4fd1b5]' : 'text-rose-400'}`}>
                            {pos.side}
                          </td>
                          <td className="py-2 pr-3 text-right text-[#edf4f7]">{pos.qty}</td>
                          <td className="py-2 pr-3 text-right text-[#8ea6b5]">{fmtPx(pos.entryPrice)}</td>
                          <td className="py-2 pr-3 text-right text-[#edf4f7]">{fmtPx(pos.currentPrice)}</td>
                          <td
                            className={`py-2 pr-3 text-right ${
                              pos.pnlUsd >= 0 ? 'text-[#4fd1b5]' : 'text-rose-400'
                            }`}
                          >
                            {pos.pnlUsd >= 0 ? '+' : ''}${pos.pnlUsd.toFixed(2)} ({pos.pnlPct.toFixed(2)}%)
                          </td>
                          <td className="py-2 pr-3 text-right">
                            <button
                              type="button"
                              onClick={() => void onClosePosition(pos.id)}
                              className="inline-flex items-center gap-1 rounded border border-[#243d50] px-2 py-0.5 text-[10px] text-[#c2d4df] hover:border-rose-400 hover:text-rose-200"
                            >
                              <X className="h-3 w-3" />
                              Close
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}

        {/* TAB 3: OPEN SHADOW TRADES & PRIOR SHADOW VERIFICATIONS */}
        {drawerTab === 'shadows' && (
          <div className="space-y-5 p-5">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              <div className="rounded-lg border border-[#1a3346] bg-[#06121c] p-3 font-mono">
                <div className="text-[10px] text-[#8ea6b5]">Candidates Seen</div>
                <div className="mt-1 text-base font-bold text-[#edf4f7]">{sh?.candidatesSeen ?? 0}</div>
                <div className="text-[10px] text-[#6f8a9c]">Horizon {sh?.validationHorizonSec ?? 90}s</div>
              </div>
              <div className="rounded-lg border border-[#1a3346] bg-[#06121c] p-3 font-mono">
                <div className="text-[10px] text-[#8ea6b5]">Open Shadows</div>
                <div className="mt-1 text-base font-bold text-sky-300">{sh?.openShadows.length ?? 0}</div>
                <div className="text-[10px] text-[#6f8a9c]">{sh?.shadowOpenedCount ?? 0} opened · {sh?.shadowHeldCount ?? 0} held</div>
              </div>
              <div className="rounded-lg border border-[#1a3346] bg-[#06121c] p-3 font-mono">
                <div className="text-[10px] text-[#8ea6b5]">Validated (Right)</div>
                <div className="mt-1 text-base font-bold text-[#4fd1b5]">{sh?.validatedShadowCount ?? 0}</div>
                <div className="text-[10px] text-[#4fd1b5]">Target ≥ +{sh?.targetMovePct ?? 0.18}%</div>
              </div>
              <div className="rounded-lg border border-[#1a3346] bg-[#06121c] p-3 font-mono">
                <div className="text-[10px] text-[#8ea6b5]">Missed (Wrong)</div>
                <div className="mt-1 text-base font-bold text-rose-300">{sh?.missedShadowCount ?? 0}</div>
                <div className="text-[10px] text-[#8ea6b5]">Auto-calibrated</div>
              </div>
              <div className="rounded-lg border border-[#1a3346] bg-[#06121c] p-3 font-mono">
                <div className="text-[10px] text-[#8ea6b5]">Agent Avg Score</div>
                <div className="mt-1 text-base font-bold text-[#e5be67]">
                  {sh?.selfMeasurement?.agent_average_score
                    ? `${(sh.selfMeasurement.agent_average_score * 100).toFixed(1)}%`
                    : '—'}
                </div>
                <div className="text-[10px] text-[#8ea6b5]">
                  {sh?.selfMeasurement?.agent_validated_count ?? 0} agents verified
                </div>
              </div>
              <div className="rounded-lg border border-[#1a3346] bg-[#06121c] p-3 font-mono">
                <div className="text-[10px] text-[#8ea6b5]">4-Venue Routes</div>
                <div className="mt-1 text-base font-bold text-[#4fd1b5]">
                  {sh?.selfMeasurement?.all_four_exchange_routes_seen ? '4/4 SEEN' : 'SYNCING'}
                </div>
                <div className="text-[10px] text-[#6f8a9c]">Non-mutating proof</div>
              </div>
            </div>

            {/* Active Open Shadows Table */}
            <div>
              <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-sky-300">
                Active Open Shadow Trades ({sh?.openShadows.length ?? 0})
              </h3>
              <div className="overflow-x-auto rounded-lg border border-[#183042]">
                <table className="w-full min-w-[820px] border-collapse text-left font-mono text-[11px] tabular-nums">
                  <thead className="bg-[#091825] text-[10px] text-[#8ea6b5]">
                    <tr className="border-b border-[#1c3548]">
                      <th className="py-2 pl-3 pr-3">Venue / Market</th>
                      <th className="py-2 pr-3">Symbol</th>
                      <th className="py-2 pr-3">Side</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2 pr-3 text-right">Confidence</th>
                      <th className="py-2 pr-3 text-right">Velocity / Fast</th>
                      <th className="py-2 pr-3 text-right">Vol %</th>
                      <th className="py-2 pr-3">Momentum Tier</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#122636]">
                    {(sh?.openShadows ?? []).map((s) => (
                      <tr key={s.id} className="hover:bg-[#0d2130]/70">
                        <td className="py-2 pl-3 pr-3 text-[#e5be67]">
                          {s.venue} · {s.marketType}
                        </td>
                        <td className="py-2 pr-3 font-bold text-[#edf4f7]">{s.symbol}</td>
                        <td className={`py-2 pr-3 ${s.side === 'BUY' ? 'text-[#4fd1b5]' : 'text-rose-400'}`}>
                          {s.side}
                        </td>
                        <td className="py-2 pr-3">
                          <span className="rounded border border-sky-400/30 bg-sky-500/10 px-2 py-0.5 text-[10px] text-sky-200">
                            {s.status.replace(/_/g, ' ')}
                          </span>
                        </td>
                        <td className="py-2 pr-3 text-right text-[#4fd1b5]">{(s.confidence * 100).toFixed(0)}%</td>
                        <td className="py-2 pr-3 text-right text-[#cfe0e8]">
                          {s.profitVelocityScore.toFixed(3)} / {s.fastMoneyScore.toFixed(3)}
                        </td>
                        <td className="py-2 pr-3 text-right text-[#e5be67]">{s.volatilityPct.toFixed(2)}%</td>
                        <td className="py-2 pr-3 text-[#8ea6b5]">{s.momentumTier || 'standard'}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Prior Shadow Verifications (Right vs Wrong) */}
            {(sh?.priorVerifications.length ?? 0) > 0 && (
              <div>
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                  Prior Shadow Verifications ({sh?.priorVerifications.length ?? 0})
                </h3>
                <div className="overflow-x-auto rounded-lg border border-[#183042]">
                  <table className="w-full min-w-[740px] border-collapse text-left font-mono text-[11px] tabular-nums">
                    <thead className="bg-[#091825] text-[10px] text-[#8ea6b5]">
                      <tr className="border-b border-[#1c3548]">
                        <th className="py-2 pl-3 pr-3">Verdict</th>
                        <th className="py-2 pr-3">Venue</th>
                        <th className="py-2 pr-3">Symbol</th>
                        <th className="py-2 pr-3">Side</th>
                        <th className="py-2 pr-3 text-right">Conf / Velocity</th>
                        <th className="py-2 pr-3">Status / Reason</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#122636]">
                      {(sh?.priorVerifications ?? []).map((pv) => (
                        <tr key={pv.id} className="hover:bg-[#0d2130]/70">
                          <td className="py-2 pl-3 pr-3">
                            <span
                              className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${
                                pv.verdict === 'RIGHT'
                                  ? 'border-emerald-500/40 bg-emerald-500/15 text-[#4fd1b5]'
                                  : pv.verdict === 'WRONG'
                                    ? 'border-rose-400/40 bg-rose-500/15 text-rose-300'
                                    : 'border-amber-400/35 bg-amber-500/10 text-amber-200'
                              }`}
                            >
                              {pv.verdict === 'RIGHT' ? '✓ RIGHT' : pv.verdict === 'WRONG' ? '✕ WRONG' : 'PENDING'}
                            </span>
                          </td>
                          <td className="py-2 pr-3 text-[#e5be67]">{pv.venue}</td>
                          <td className="py-2 pr-3 font-semibold text-[#edf4f7]">{pv.symbol}</td>
                          <td className="py-2 pr-3 text-[#4fd1b5]">{pv.side}</td>
                          <td className="py-2 pr-3 text-right text-[#cfe0e8]">
                            {(pv.confidence * 100).toFixed(0)}% / {pv.profitVelocityScore.toFixed(3)}
                          </td>
                          <td className="py-2 pr-3 text-[#8ea6b5]">{pv.reason.replace(/_/g, ' ')}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}

        {/* TAB 4: EXECUTION SIGNAL FABRIC, LIVE ORDER INTENTS, LIFECYCLE GATES & FULL-CYCLE SWAPS */}
        {/* TAB 4: TRADINGVIEW STRATEGY TESTER, FEE-NET EQUITY CURVE & QUANTUM QUACKERS MESH */}
        {drawerTab === 'strategy_tester' && (() => {
          const profiles = candleData?.aureonOverlays?.strategyBacktests ?? [];
          const activeStrat = profiles.find((s) => s.id === activeStrategyId) ?? profiles[0] ?? null;
          const eqPts = activeStrat?.equityCurve ?? [];
          const minEq = eqPts.length > 0 ? Math.min(990, ...eqPts.map((p) => p.equity)) : 990;
          const maxEq = eqPts.length > 0 ? Math.max(1010, ...eqPts.map((p) => p.equity)) : 1010;
          const eqSpan = Math.max(1, maxEq - minEq);
          const svgW = 620;
          const svgH = 168;
          const eqPath =
            eqPts.length >= 2
              ? eqPts
                  .map((pt, idx) => {
                    const x = 16 + (idx / Math.max(1, eqPts.length - 1)) * (svgW - 32);
                    const y = 14 + (1 - (pt.equity - minEq) / eqSpan) * (svgH - 28);
                    return `${idx === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`;
                  })
                  .join(' ')
              : '';
          const baseY = 14 + (1 - (1000 - minEq) / eqSpan) * (svgH - 28);
          const sys = consoleData?.strategySystemSummary;

          return (
            <div className="space-y-5 p-5">
              {/* Strategy Profile Switcher synced directly with on-chart Strategy Arrows */}
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#1d394d] bg-[#06121c] p-3.5">
                <div className="flex flex-wrap items-center gap-2">
                  {profiles.map((p) => (
                    <button
                      key={p.id}
                      type="button"
                      onClick={() => setActiveStrategyId(p.id)}
                      className={`rounded-lg border px-3 py-1.5 font-mono text-xs font-semibold transition ${
                        p.id === activeStrategyId
                          ? 'border-[#e5be67] bg-[#e5be67]/15 text-[#e5be67]'
                          : 'border-[#1a3346] bg-[#050f18] text-[#8ea6b5] hover:text-[#edf4f7]'
                      }`}
                    >
                      {p.name} ({p.metrics.netReturnPct >= 0 ? '+' : ''}
                      {p.metrics.netReturnPct.toFixed(2)}%)
                    </button>
                  ))}
                </div>
                <span className="font-mono text-[10px] text-[#4fd1b5]">
                  {selectedSymbol} ({timeframe}) · Deducting {activeStrat?.frictionBps ?? 24}bp Real Venue Round-Trip Fee
                </span>
              </div>

              {/* Equity Curve SVG + Walk-Forward KPI Scorecard */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
                <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4 lg:col-span-7">
                  <div className="mb-2 flex items-center justify-between">
                    <div>
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                        Walk-Forward Net-of-Fee Strategy Equity Curve ($1,000 Base)
                      </h3>
                      <p className="mt-0.5 text-[11px] text-[#8ea6b5]">{activeStrat?.description}</p>
                    </div>
                    <span
                      className={`font-mono text-sm font-bold ${
                        (activeStrat?.metrics.netReturnPct ?? 0) >= 0 ? 'text-[#4fd1b5]' : 'text-rose-300'
                      }`}
                    >
                      ${activeStrat?.metrics.finalEquityUsd.toFixed(2) ?? '1000.00'}
                    </span>
                  </div>

                  <svg viewBox={`0 0 ${svgW} ${svgH}`} className="h-[175px] w-full rounded-lg bg-[#040d15]">
                    <line
                      x1={16}
                      y1={baseY}
                      x2={svgW - 16}
                      y2={baseY}
                      stroke="#64748b"
                      strokeOpacity="0.45"
                      strokeDasharray="4 4"
                    />
                    <text x={20} y={Math.max(12, baseY - 4)} fill="#6f8a9c" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                      $1,000.00 BREAKEVEN
                    </text>
                    {eqPath && (
                      <path
                        d={eqPath}
                        fill="none"
                        stroke={(activeStrat?.metrics.netReturnPct ?? 0) >= 0 ? '#4fd1b5' : '#fb7185'}
                        strokeWidth="2.1"
                      />
                    )}
                  </svg>

                  {activeStrat && (
                    <div className="mt-3 grid grid-cols-3 gap-2 font-mono text-[10px] sm:grid-cols-6">
                      {[
                        ['Net Return', `${activeStrat.metrics.netReturnPct >= 0 ? '+' : ''}${activeStrat.metrics.netReturnPct.toFixed(2)}%`, activeStrat.metrics.netReturnPct >= 0 ? 'text-[#4fd1b5]' : 'text-rose-300'],
                        ['Win Rate', `${activeStrat.metrics.winRatePct.toFixed(1)}% (${activeStrat.metrics.winCount}/${activeStrat.metrics.tradeCount})`, 'text-[#edf4f7]'],
                        ['Profit Factor', `${activeStrat.metrics.profitFactor.toFixed(2)}x`, 'text-[#e5be67]'],
                        ['Max Drawdown', `-${activeStrat.metrics.maxDrawdownPct.toFixed(2)}%`, 'text-rose-300'],
                        ['Fee Drag', `-${activeStrat.metrics.totalFeesPct.toFixed(2)}%`, 'text-amber-200'],
                        ['Sharpe Proxy', activeStrat.metrics.sharpeProxy.toFixed(2), 'text-sky-300'],
                      ].map(([lbl, val, cls]) => (
                        <div key={String(lbl)} className="rounded border border-[#162d3f] bg-[#081724] p-2">
                          <div className="text-[9px] text-[#6f8a9c]">{lbl}</div>
                          <div className={`mt-0.5 font-bold ${cls}`}>{val}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Organism Multi-Strategy Mesh (3,000-Sample Backtest + Quantum Quackers 12/12 + Parallel Unity) */}
                <div className="space-y-3 lg:col-span-5">
                  <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-3.5 font-mono text-[11px]">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-[#4fd1b5]">
                      Unified Probability Backtest ({sys?.probabilityBacktest.totalGraded.toLocaleString() ?? 0} Graded)
                    </div>
                    <div className="mt-2 grid grid-cols-3 gap-2 text-[10px]">
                      <div className="rounded bg-[#081724] p-2">
                        <div className="text-[#6f8a9c]">Brier Score</div>
                        <div className="mt-0.5 font-bold text-[#e5be67]">{sys?.probabilityBacktest.brierScore ?? '—'}</div>
                      </div>
                      <div className="rounded bg-[#081724] p-2">
                        <div className="text-[#6f8a9c]">Dir Hit Rate</div>
                        <div className="mt-0.5 font-bold text-[#4fd1b5]">{sys?.probabilityBacktest.directionHitRatePct ?? 0}%</div>
                      </div>
                      <div className="rounded bg-[#081724] p-2">
                        <div className="text-[#6f8a9c]">ECE / Horizon</div>
                        <div className="mt-0.5 font-bold text-[#edf4f7]">
                          {sys?.probabilityBacktest.ece ?? 0} · {(sys?.probabilityBacktest.horizonSec ?? 900) / 60}m
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-3.5 font-mono text-[11px]">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-semibold uppercase tracking-wider text-[#e5be67]">
                        Quantum Quackers Revival Mesh ({sys?.quantumQuackers.layersOnline ?? 12}/{sys?.quantumQuackers.layersTotal ?? 12})
                      </span>
                      <span className="rounded bg-[#e5be67]/15 px-1.5 py-0.5 text-[9px] text-[#e5be67]">
                        {sys?.quantumQuackers.fireStage ?? 'ACTIVE'}
                      </span>
                    </div>
                    <div className="mt-2 grid grid-cols-2 gap-2 text-[10px] text-[#cfe0e8]">
                      <div>Auris Λ: <strong>{sys?.quantumQuackers.aurisLambda ?? '—'}</strong> ({sys?.quantumQuackers.aurisConsensusCount ?? 0} 6-of-9)</div>
                      <div>Prism: <strong>{sys?.quantumQuackers.prismHz ?? 432}Hz</strong> ({sys?.quantumQuackers.rainbowBand ?? 'Hope'})</div>
                      <div>Q-GITA Flame: <strong className="text-[#4fd1b5]">{sys?.quantumQuackers.qgitaFlame ?? 0}</strong></div>
                      <div>API Piano φ: <strong className="text-[#e5be67]">{sys?.parallelUnity.pianoCoherenceBlend ?? 0.618}</strong> ({sys?.parallelUnity.collisionCount ?? 0} collisions)</div>
                    </div>
                  </div>

                  <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-3.5 font-mono text-[10px]">
                    <div className="text-[10px] font-semibold uppercase tracking-wider text-sky-300">
                      Tandem Legacy Payloads Online ({sys?.legacyPayloadsOnline ?? 20})
                    </div>
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {(sys?.legacyPayloadsSample ?? []).map((lp) => (
                        <span
                          key={lp.name}
                          className="rounded border border-[#1c384c] bg-[#081724] px-1.5 py-0.5 text-[9px] text-[#9cb4c3]"
                        >
                          {lp.name.replace(/_/g, ' ')}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Walk-Forward Strategy Trade-by-Trade Execution Table */}
              <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4">
                <div className="mb-2 flex items-center justify-between">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-[#edf4f7]">
                    Walk-Forward Backtest Trade Log ({activeStrat?.trades.length ?? 0} Executed Signals — Plotted on Chart)
                  </h3>
                  <span className="font-mono text-[10px] text-[#8ea6b5]">Toggle &ldquo;Strat&rdquo; pill on chart to show/hide arrows</span>
                </div>
                <div className="max-h-[220px] overflow-auto">
                  <table className="w-full border-collapse text-left font-mono text-[11px] tabular-nums">
                    <thead className="sticky top-0 bg-[#091825] text-[10px] text-[#6f8a9c]">
                      <tr>
                        <th className="py-1.5 pr-3">Side</th>
                        <th className="py-1.5 pr-3">Entry → Exit Price</th>
                        <th className="py-1.5 pr-3 text-right">Gross %</th>
                        <th className="py-1.5 pr-3 text-right">RT Fee</th>
                        <th className="py-1.5 pr-3 text-right">Net P&amp;L</th>
                        <th className="py-1.5">Signal &amp; Exit Reason</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#122636]">
                      {(activeStrat?.trades ?? []).length === 0 ? (
                        <tr>
                          <td colSpan={6} className="py-6 text-center text-xs text-[#6f8a9c]">
                            No completed crossover signals in current {selectedSymbol} ({timeframe}) window — switch strategy profile or timeframe above.
                          </td>
                        </tr>
                      ) : (
                        [...(activeStrat?.trades ?? [])].reverse().map((tr) => (
                          <tr key={tr.id} className="hover:bg-[#0d2130]/60">
                            <td className={tr.side === 'LONG' ? 'py-1.5 pr-3 font-bold text-[#4fd1b5]' : 'py-1.5 pr-3 font-bold text-rose-300'}>
                              {tr.side}
                            </td>
                            <td className="py-1.5 pr-3 text-[#edf4f7]">
                              {fmtPx(tr.entryPrice)} → {fmtPx(tr.exitPrice)}
                            </td>
                            <td className="py-1.5 pr-3 text-right text-[#cfe0e8]">
                              {tr.grossPct >= 0 ? '+' : ''}
                              {tr.grossPct.toFixed(2)}%
                            </td>
                            <td className="py-1.5 pr-3 text-right text-amber-200">-{tr.feePct.toFixed(2)}%</td>
                            <td className={`py-1.5 pr-3 text-right font-bold ${tr.netPct >= 0 ? 'text-[#4fd1b5]' : 'text-rose-300'}`}>
                              {tr.netPct >= 0 ? '+' : ''}
                              {tr.netPct.toFixed(2)}% ({tr.netUsd >= 0 ? '+' : ''}${tr.netUsd.toFixed(2)})
                            </td>
                            <td className="py-1.5 text-[10px] text-[#9cb4c3]">{tr.reason}</td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          );
        })()}

        {/* TAB 5: CROSS-VENUE ARBITRAGE, 91-ASSET CORRELATIONS, SOLAR/CME HARMONICS & £1M METABOLIC GOAL LADDER */}
        {drawerTab === 'correlations_arb' && (() => {
          const spreads = consoleData?.crossVenueSpreads ?? [];
          const ch = consoleData?.correlationAndHarmonics;
          const goal = consoleData?.metabolicGoalDesk;
          return (
            <div className="space-y-5 p-5">
              {/* Top Row: Cross-Venue Live Spread & Arbitrage Scanner + Solar/CME 4-Harmonic Bellwether Matrix */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
                <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4 lg:col-span-6">
                  <div className="mb-2.5 flex items-center justify-between">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                      Cross-Venue Spread &amp; Fee-Net Arbitrage Scanner
                    </h3>
                    <span className="font-mono text-[10px] text-[#4fd1b5]">Kraken · Binance · Alpaca · Hydro WS</span>
                  </div>
                  <div className="max-h-[230px] overflow-auto">
                    <table className="w-full border-collapse text-left font-mono text-[11px] tabular-nums">
                      <thead className="sticky top-0 bg-[#091825] text-[10px] text-[#6f8a9c]">
                        <tr>
                          <th className="py-1.5 pr-2">Market</th>
                          <th className="py-1.5 pr-2">Best Buy</th>
                          <th className="py-1.5 pr-2">Best Sell</th>
                          <th className="py-1.5 pr-2 text-right">Spread</th>
                          <th className="py-1.5 text-right">Net Arb</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#122636]">
                        {spreads.length === 0 ? (
                          <tr>
                            <td colSpan={5} className="py-6 text-center text-xs text-[#6f8a9c]">
                              Syncing concurrent multi-exchange ticker feeds...
                            </td>
                          </tr>
                        ) : (
                          spreads.map((sp) => (
                            <tr key={sp.symbol} className="hover:bg-[#0d2130]/60">
                              <td className="py-1.5 pr-2 font-bold text-[#edf4f7]">
                                {sp.symbol} <span className="text-[9px] font-normal text-[#6f8a9c]">({sp.venueCount}v)</span>
                              </td>
                              <td className="py-1.5 pr-2 text-[#4fd1b5]">
                                {sp.bestBuyVenue} {fmtPx(sp.bestBuyPrice)}
                              </td>
                              <td className="py-1.5 pr-2 text-[#e5be67]">
                                {sp.bestSellVenue} {fmtPx(sp.bestSellPrice)}
                              </td>
                              <td className="py-1.5 pr-2 text-right text-[#cfe0e8]">{sp.grossSpreadBps.toFixed(1)}bp</td>
                              <td className={`py-1.5 text-right font-semibold ${sp.actionable ? 'text-[#4fd1b5]' : 'text-[#8ea6b5]'}`}>
                                {sp.netArbBps >= 0 ? '+' : ''}
                                {sp.netArbBps.toFixed(1)}bp
                              </td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Gary Leckey Solar / CME vs Quiet 4-Harmonic Correlation Matrix (BTC, ETH, GOLD, SILVER) */}
                <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4 lg:col-span-6">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-amber-300">
                      Solar / CME Storm vs Quiet Harmonic Bellwethers (BTC · ETH · GOLD · SILVER)
                    </h3>
                    <span className="rounded bg-amber-500/15 px-2 py-0.5 font-mono text-[10px] text-amber-200">
                      {ch?.solarCmeMatrix.regime ?? 'SOLAR_CALIBRATED'} · Stress {ch?.solarCmeMatrix.geomagneticStressIndex ?? 0}
                    </span>
                  </div>
                  <div className="mb-2 flex flex-wrap gap-3 font-mono text-[10px] text-[#8ea6b5]">
                    <span>HNC Γ <strong className="text-[#4fd1b5]">{ch?.hncField.coherenceGamma ?? '—'}</strong></span>
                    <span>Schumann <strong className="text-[#e5be67]">{ch?.hncField.schumannHz ?? 7.83}Hz</strong></span>
                    <span>Solar Wind <strong className="text-sky-300">{ch?.hncField.solarWindKms ?? 400} km/s</strong></span>
                    <span>Λ(t) <strong className="text-violet-200">{ch?.hncField.lambdaT ?? 0}</strong></span>
                  </div>
                  <table className="w-full border-collapse text-left font-mono text-[11px] tabular-nums">
                    <thead className="bg-[#091825] text-[10px] text-[#6f8a9c]">
                      <tr>
                        <th className="px-2 py-1">Harmonic Pair</th>
                        <th className="px-2 py-1 text-right">CME Storm ({ch?.solarCmeMatrix.disturbedHoursN ?? 0}h)</th>
                        <th className="px-2 py-1 text-right">Quiet ({ch?.solarCmeMatrix.quietHoursN ?? 0}h)</th>
                        <th className="px-2 py-1 text-right">7d Overall</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#122636]">
                      {(ch?.solarCmeMatrix.pairs ?? []).map((p) => (
                        <tr key={p.pair}>
                          <td className="px-2 py-1 font-semibold text-[#edf4f7]">{p.pair}</td>
                          <td className="px-2 py-1 text-right text-amber-200">
                            {p.disturbedCmeCorr !== null ? p.disturbedCmeCorr.toFixed(3) : '—'}
                          </td>
                          <td className="px-2 py-1 text-right text-[#4fd1b5]">
                            {p.quietSolarCorr !== null ? p.quietSolarCorr.toFixed(3) : '—'}
                          </td>
                          <td className="px-2 py-1 text-right text-[#cfe0e8]">
                            {p.overall7dCorr !== null ? p.overall7dCorr.toFixed(3) : '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Second Row: 91-Asset Cross-Substrate Correlations + Lead-Lag Flows + £1M Metabolic Goal ETA Ladder */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
                <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4 lg:col-span-7">
                  <div className="mb-2 flex items-center justify-between">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-[#4fd1b5]">
                      Global Cross-Asset Correlation &amp; Lead-Lag Flow Map ({ch?.assetsMapped ?? 0} Assets · {ch?.pairCorrelationsCount ?? 0} Pairs)
                    </h3>
                    <span className="font-mono text-[10px] text-[#e5be67]">{ch?.correlationRegime ?? 'GLOBAL_FLOW'}</span>
                  </div>

                  <div className="grid grid-cols-1 gap-3 md:grid-cols-2 font-mono text-[10px]">
                    <div className="space-y-1">
                      <div className="text-[9.5px] uppercase text-[#6f8a9c]">Top Co-Moving &amp; Inverse Hedge Pairs</div>
                      {(ch?.topPositive ?? []).slice(0, 5).map((r) => (
                        <div key={r.pair} className="flex items-center justify-between rounded bg-[#081724] px-2 py-1">
                          <span className="text-[#edf4f7]">{r.pair}</span>
                          <span className="font-bold text-[#4fd1b5]">+{r.correlation.toFixed(3)}</span>
                        </div>
                      ))}
                      {(ch?.topInverse ?? []).slice(0, 3).map((r) => (
                        <div key={r.pair} className="flex items-center justify-between rounded bg-[#081724] px-2 py-1">
                          <span className="text-[#edf4f7]">{r.pair}</span>
                          <span className="font-bold text-rose-300">{r.correlation.toFixed(3)}</span>
                        </div>
                      ))}
                    </div>

                    <div className="space-y-1">
                      <div className="text-[9.5px] uppercase text-[#6f8a9c]">Predictive Lead-Lag Flows &amp; Sector Heat</div>
                      {(ch?.leadLagFlows ?? []).map((ll, i) => (
                        <div key={`${ll.leader}-${ll.follower}-${i}`} className="flex items-center justify-between rounded border border-[#183144] bg-[#081724] px-2 py-1">
                          <span className="text-[#e5be67]">
                            {ll.leader} → {ll.follower} (+{ll.leadHours}h)
                          </span>
                          <span className="text-sky-300">r={ll.lagCorrelation.toFixed(3)}</span>
                        </div>
                      ))}
                      {(ch?.categories ?? []).slice(0, 5).map((cat) => (
                        <div key={cat.category} className="flex items-center justify-between rounded bg-[#071420] px-2 py-1">
                          <span className="text-[#9cb4c3]">
                            {cat.category.replace(/_/g, ' ')} ({cat.count})
                          </span>
                          <span className={cat.avgMovePct >= 0 ? 'text-[#4fd1b5]' : 'text-rose-300'}>
                            {cat.avgMovePct >= 0 ? '+' : ''}
                            {cat.avgMovePct.toFixed(2)}%
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>

                {/* £1M Stepped Metabolic Goal ETA Ladder & Cloud Self-Sustainability */}
                <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4 lg:col-span-5 font-mono">
                  <div className="flex items-center justify-between">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                      Metabolic Sustainability &amp; Goal ETA Ladder
                    </h3>
                    <span className="text-[10px] text-[#4fd1b5]">
                      £{goal?.dailyBurnGbp.toFixed(2) ?? '0.50'}/d Burn · £{goal?.dailySurplusTargetGbp.toFixed(2) ?? '1.50'}/d Surplus
                    </span>
                  </div>
                  <div className="mt-2 text-[10px] text-[#8ea6b5]">
                    Session: <strong className="text-[#edf4f7]">{goal?.sessionBand.replace(/_/g, ' ') ?? '24/7'}</strong> ({goal?.freshQuoteCount ?? 0} fresh quotes)
                  </div>
                  <div className="mt-3 space-y-2">
                    {(goal?.goalLadder ?? []).map((st) => (
                      <div key={st.band} className="rounded-lg border border-[#173042] bg-[#081724] p-2.5 text-[10px]">
                        <div className="flex items-center justify-between">
                          <span className="truncate font-semibold text-[#edf4f7]">{st.title}</span>
                          <span className="ml-2 shrink-0 text-[#4fd1b5]">{st.progressPct.toFixed(1)}%</span>
                        </div>
                        <div className="mt-0.5 flex justify-between text-[9.5px] text-[#8ea6b5]">
                          <span>£{st.currentGbp.toLocaleString()} → £{st.targetGbp.toLocaleString()}</span>
                          <span>{st.band.replace(/_/g, ' ')}</span>
                        </div>
                        <div className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-[#102332]">
                          <div
                            className="h-full rounded-full bg-gradient-to-r from-[#4fd1b5] to-[#e5be67]"
                            style={{ width: `${Math.max(3, Math.min(100, st.progressPct))}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          );
        })()}

        {/* TAB 6: EXECUTION FABRIC, INTENTS & SWAPS */}
        {drawerTab === 'execution_fabric' && (
          <div className="space-y-5 p-5">
            {/* Signal-to-Execution Funnel Ribbon */}
            <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#162d3e] pb-2.5">
                <span className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                  Live Trade Signal-to-Execution Trace Fabric
                </span>
                <div className="flex flex-wrap items-center gap-2 font-mono text-[10px]">
                  <span className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[#4fd1b5]">
                    ThoughtBus: {consoleData?.executionFabric?.signalFabric.thoughtbusReceiving ? 'LIVE' : 'SYNC'}
                  </span>
                  <span className="rounded border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[#4fd1b5]">
                    Mycelium: {consoleData?.executionFabric?.signalFabric.myceliumReceiving ? 'LIVE' : 'SYNC'}
                  </span>
                  <span className="text-[#8ea6b5]">
                    {consoleData?.executionFabric?.signalFabric.activeTraceCount ?? 0} Active Traces ·{' '}
                    {(consoleData?.executionFabric?.signalFabric.eventCount ?? 0).toLocaleString()} Events
                  </span>
                </div>
              </div>

              <div className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-4 lg:grid-cols-7 font-mono text-[10px]">
                {[
                  ['Signals Gen', consoleData?.executionFabric?.signalFabric.phaseCounts?.signal_generated ?? 0, 'text-[#edf4f7]'],
                  ['Counter-Intel ✓', consoleData?.executionFabric?.signalFabric.phaseCounts?.counter_intel_passed ?? 0, 'text-[#4fd1b5]'],
                  ['Counter-Intel ✕', consoleData?.executionFabric?.signalFabric.phaseCounts?.counter_intel_blocked ?? 0, 'text-amber-300'],
                  ['Candidate Ready', consoleData?.executionFabric?.signalFabric.phaseCounts?.candidate_ready ?? 0, 'text-sky-300'],
                  ['Intents Pub', consoleData?.executionFabric?.signalFabric.phaseCounts?.intent_published ?? 0, 'text-[#e5be67]'],
                  ['Gate Blocked', consoleData?.executionFabric?.signalFabric.phaseCounts?.order_blocked ?? 0, 'text-rose-300'],
                  ['Orders Sent', consoleData?.executionFabric?.signalFabric.phaseCounts?.order_submitted ?? 0, 'text-[#4fd1b5]'],
                ].map(([lbl, val, cls]) => (
                  <div key={String(lbl)} className="rounded border border-[#172f40] bg-[#091825] p-2.5">
                    <div className="text-[9px] text-[#8ea6b5]">{lbl}</div>
                    <div className={`mt-1 text-sm font-bold ${cls}`}>{Number(val).toLocaleString()}</div>
                  </div>
                ))}
              </div>
            </div>

            {/* Full-Cycle Underwritten Candidates + Order Intents / Lifecycle Events */}
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
              <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4 lg:col-span-7">
                <div className="mb-2.5 flex items-center justify-between">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-[#4fd1b5]">
                    Full-Cycle Fee-Underwritten Trade Routes ({consoleData?.executionFabric?.underwrittenCandidates.length ?? 0})
                  </h3>
                  <span className="font-mono text-[10px] text-[#8ea6b5]">Round-trip fee + spread cleared</span>
                </div>
                <div className="max-h-[260px] overflow-auto">
                  <table className="w-full border-collapse text-left font-mono text-[11px] tabular-nums">
                    <thead className="sticky top-0 bg-[#091825] text-[10px] text-[#6f8a9c]">
                      <tr>
                        <th className="py-1.5 pr-2">Route</th>
                        <th className="py-1.5 pr-2">Side</th>
                        <th className="py-1.5 pr-2 text-right">P(Full)</th>
                        <th className="py-1.5 pr-2 text-right">Friction</th>
                        <th className="py-1.5 pr-2 text-right">Net EV</th>
                        <th className="py-1.5 text-right">Enigma / Gate</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#122636]">
                      {(consoleData?.executionFabric?.underwrittenCandidates ?? []).map((u, idx) => (
                        <tr key={`${u.venue}-${u.symbol}-${idx}`} className="hover:bg-[#0d2130]/60">
                          <td className="py-1.5 pr-2 text-[#edf4f7]">
                            <strong>{u.symbol}</strong>{' '}
                            <span className="text-[10px] text-[#8ea6b5]">
                              {u.venue}/{u.marketType}
                            </span>
                          </td>
                          <td className={u.side === 'BUY' ? 'py-1.5 pr-2 text-[#4fd1b5]' : 'py-1.5 pr-2 text-rose-300'}>
                            {u.side}
                          </td>
                          <td className="py-1.5 pr-2 text-right text-[#cfe0e8]">{u.pFullCyclePct.toFixed(1)}%</td>
                          <td className="py-1.5 pr-2 text-right text-[#8ea6b5]">{u.frictionBps.toFixed(0)}bp</td>
                          <td className={`py-1.5 pr-2 text-right font-semibold ${u.netEvBps >= 0 ? 'text-[#4fd1b5]' : 'text-rose-300'}`}>
                            {u.netEvBps >= 0 ? '+' : ''}
                            {u.netEvBps.toFixed(1)}bp
                          </td>
                          <td className="py-1.5 text-right">
                            <span className={`rounded border px-1.5 py-0.5 text-[9px] ${u.approved ? 'border-emerald-500/35 bg-emerald-500/10 text-[#4fd1b5]' : 'border-amber-400/35 bg-amber-500/10 text-amber-200'}`}>
                              {u.enigmaGrade} · {u.approved ? 'APPROVED' : 'GATED'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="space-y-4 lg:col-span-5">
                <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4">
                  <div className="mb-2 flex items-center justify-between">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-[#e5be67]">
                      Published Order Intents &amp; Gate Events
                    </h3>
                    <span className="font-mono text-[10px] text-[#8ea6b5]">
                      {consoleData?.executionFabric?.orderIntents.length ?? 0} intents
                    </span>
                  </div>
                  <div className="max-h-[120px] space-y-1.5 overflow-auto font-mono text-[10px]">
                    {(consoleData?.executionFabric?.orderIntents ?? []).length === 0 ? (
                      <div className="text-[#6f8a9c]">
                        {consoleData?.public_read_only_mirror
                          ? 'Public mirror: order intent publishing disabled (PAPER_ONLY).'
                          : 'Awaiting next execution.order.intent pulse...'}
                      </div>
                    ) : (
                      (consoleData?.executionFabric?.orderIntents ?? []).map((it) => (
                        <div key={it.id} className="flex items-center justify-between rounded border border-[#172f40] bg-[#091825] px-2.5 py-1">
                          <span className="text-[#edf4f7]">
                            <strong>{it.symbol}</strong> {it.side} · <span className="text-[#8ea6b5]">{it.routeKey}</span>
                          </span>
                          <span className="text-[#4fd1b5]">Vel {it.profitVelocityScore.toFixed(2)}</span>
                        </div>
                      ))
                    )}
                  </div>
                </div>

                <div className="rounded-xl border border-[#1d394d] bg-[#06121c] p-4">
                  <div className="mb-2 flex items-center justify-between">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-sky-300">
                      Leapfrog / Enigma Energy Swaps
                    </h3>
                    <span className="font-mono text-[10px] text-[#8ea6b5]">
                      {consoleData?.executionFabric?.swapDirectives.length ?? 0} directives
                    </span>
                  </div>
                  <div className="max-h-[120px] space-y-1.5 overflow-auto font-mono text-[10px]">
                    {(consoleData?.executionFabric?.swapDirectives ?? []).map((d) => (
                      <div key={d.positionId} className="flex items-center justify-between rounded border border-[#1a3448] bg-[#091825] px-2.5 py-1">
                        <span className="text-[#e5be67]">
                          {d.symbol} (${d.currentValueUsd.toFixed(2)}) → {d.targetSymbol}
                        </span>
                        <span className={d.executableNow ? 'text-[#4fd1b5]' : 'text-[#8ea6b5]'}>{d.action}</span>
                      </div>
                    ))}
                    {(consoleData?.executionFabric?.swapHistory ?? []).slice(0, 4).map((sw) => (
                      <div key={sw.id} className="flex items-center justify-between rounded border border-[#142736] bg-[#07131d] px-2.5 py-1 text-[#8ea6b5]">
                        <span>
                          {sw.venue}: {sw.fromSymbol} → {sw.toSymbol} (${sw.fromValueUsd.toFixed(2)})
                        </span>
                        <span className="truncate max-w-[150px] text-[9px]">{sw.reason}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* TAB 5: INNER TRADING WORLD VIEW, 4-EXCHANGE READINESS, BTC HYDRO & ORCA WHALE SONAR */}
        {drawerTab === 'world_view' && (
          <div className="space-y-6 p-5">
            {/* Branded Crypto Hive Glass Banner */}
            <div className="relative overflow-hidden rounded-xl border border-[#26475f] bg-[#06121d] p-5">
              <img
                src={COMPANY_METADATA.brandAssets.tradingHiveBackdropUrl}
                alt=""
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 h-full w-full object-cover opacity-25 mix-blend-screen"
              />
              <div
                aria-hidden="true"
                className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#051019]/92 via-[#071826]/82 to-[#051019]/92"
              />
              <div className="relative z-10">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#1d394d] pb-3">
                  <div className="flex items-center gap-2">
                    <Flame className="h-4 w-4 text-[#e5be67]" />
                    <h3 className="text-sm font-semibold text-[#edf4f7]">
                      Inner Trading World View — 4-Exchange Execution Matrix &amp; Route Readiness
                    </h3>
                  </div>
                  <span className="font-mono text-xs text-[#4fd1b5]">
                    {coverage?.full_cycle_underwriter?.summary?.exchange_layers_operational ?? 20}/
                    {coverage?.full_cycle_underwriter?.summary?.exchange_layers_total ?? 20} EXCHANGE LAYERS ONLINE
                  </span>
                </div>

                <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-4">
                  {portfolio.exchanges.map((ex) => {
                    const matchedPlan = (consoleData?.venueActionPlan ?? []).find(
                      (p) => p.venue.toLowerCase() === ex.exchange.toLowerCase()
                    );
                    return (
                      <div
                        key={ex.exchange}
                        className="rounded-xl border border-[#224156]/80 bg-[#06131e]/80 p-3.5 backdrop-blur-md"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-semibold text-[#edf4f7]">{ex.exchange}</span>
                          <span className="font-mono text-[10px] font-semibold text-[#4fd1b5]">
                            {ex.orderGate}
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] text-[#9cb4c3]">{ex.role}</p>
                        {matchedPlan && (
                          <div className="mt-2 flex items-center justify-between rounded border border-[#193346] bg-[#050f18] px-2 py-1 font-mono text-[10px]">
                            <span className="text-[#8ea6b5]">{matchedPlan.marketType.toUpperCase()}</span>
                            <span className={matchedPlan.ready ? 'text-[#4fd1b5]' : 'text-amber-300'}>
                              {matchedPlan.readyCandidateCount}/{matchedPlan.candidateCount} ready
                            </span>
                          </div>
                        )}
                        <div className="mt-2 font-mono text-[10px] text-[#6f8a9c]">
                          {ex.channels.join(' · ')}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Live BTC Hydrodynamic Flow & 20-Second Probability Pipeline */}
            <BtcHydroPipelinePanel hydro={snapshot.btcHydro} />

            {/* Orca Command Center: Whale & Firm Sonar with Verified Trade ID Proofs */}
            <div className="rounded-xl border border-[#1a2f40] bg-[#06121c] p-5">
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
                <div>
                  <h3 className="flex items-center gap-2 text-sm font-semibold text-[#edf4f7]">
                    <ShieldCheck className="h-4 w-4 text-[#4fd1b5]" />
                    Orca Command Center — Whale &amp; Firm Sonar (Verified Trade ID Ledger)
                  </h3>
                  <p className="mt-1 text-xs text-[#8ea6b5]">
                    Binds real Kraken, Coinbase, and Bitstamp public exchange <code className="text-[#4fd1b5]">trade_id</code> prints (with SHA-256 receipt hash) against behavioral firm attribution.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <div className="relative">
                    <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#6f8a9c]" />
                    <input
                      type="text"
                      value={sonarQuery}
                      onChange={(e) => setSonarQuery(e.target.value)}
                      placeholder="Search Trade ID or firm..."
                      className="w-48 rounded-md border border-[#22394c] bg-[#050f18] py-1.5 pl-8 pr-3 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none"
                    />
                  </div>
                  <button
                    type="button"
                    disabled={refreshingProof}
                    onClick={() => void handleRefreshProof()}
                    className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border border-[#2a4559] bg-[#0f202e] px-3 py-1.5 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${refreshingProof ? 'animate-spin' : ''}`} />
                    {refreshingProof ? 'Fetching Prints...' : 'Refresh Trade IDs'}
                  </button>
                </div>
              </div>

              {filteredSignals.length === 0 ? (
                <div className="py-8 text-center text-xs text-[#8ea6b5]">
                  {portfolio.whaleSignals.length === 0
                    ? 'Pulling live verified trade IDs from Kraken public Trades API...'
                    : 'No trade ID receipts match your filter.'}
                </div>
              ) : (
                <div className="mt-2 overflow-x-auto">
                  <table className="w-full min-w-[880px] border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                        <th className="py-2 pr-4 font-medium">Verified Trade ID(s)</th>
                        <th className="py-2 pr-4 font-medium">Venue / Pair</th>
                        <th className="py-2 pr-4 font-medium">Execution</th>
                        <th className="py-2 pr-4 text-right font-medium">Executed Value</th>
                        <th className="py-2 pr-4 font-medium">Attributed Firm</th>
                        <th className="py-2 pr-4 font-medium">Receipt Hash</th>
                        <th className="py-2 text-right font-medium">Proof</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#132433]">
                      {filteredSignals.map((sig) => {
                        const isExpanded = expandedProofId === sig.id;
                        return (
                          <Fragment key={sig.id}>
                            <tr className="hover:bg-[#0f202e]/60">
                              <td className="py-2.5 pr-4 font-mono tabular-nums">
                                <div className="font-semibold text-[#4fd1b5]">#{sig.primaryTradeId}</div>
                                {sig.tradeIds.length > 1 && (
                                  <div className="text-[10px] text-[#8ea6b5]">+{sig.tradeIds.length - 1} fills</div>
                                )}
                              </td>
                              <td className="py-2.5 pr-4">
                                <div className="font-semibold text-[#edf4f7]">{sig.symbol}</div>
                                <div className="font-mono text-[10px] text-[#6f8a9c]">
                                  {sig.venue} · {sig.pair}
                                </div>
                              </td>
                              <td className="py-2.5 pr-4 font-mono text-[11px]">
                                <span className={sig.side === 'BUY' ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                                  {sig.side} {sig.orderType}
                                </span>
                                <div className="text-[10px] text-[#8ea6b5]">
                                  {new Date(sig.executedAt).toLocaleTimeString('en-GB', { hour12: false })} UTC
                                </div>
                              </td>
                              <td className="py-2.5 pr-4 text-right font-mono tabular-nums">
                                <div className="font-semibold text-[#edf4f7]">
                                  ${sig.impactUsd.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                                </div>
                                <div className="text-[10px] text-[#8ea6b5]">
                                  {sig.totalVolume} @ ${sig.price.toLocaleString()}
                                </div>
                              </td>
                              <td className="py-2.5 pr-4">
                                <div className="font-medium text-[#e5be67]">
                                  {sig.firm}{' '}
                                  <span className="font-mono text-[10px] text-[#8ea6b5]">
                                    ({Math.round(sig.confidence * 100)}%)
                                  </span>
                                </div>
                                <div className="text-[10px] text-[#8ea6b5]">
                                  {sig.pattern} · {sig.office}
                                </div>
                              </td>
                              <td className="py-2.5 pr-4 font-mono text-[10px] text-[#8ea6b5]">{sig.receiptHash}</td>
                              <td className="py-2.5 text-right">
                                <button
                                  type="button"
                                  onClick={() => setExpandedProofId(isExpanded ? null : sig.id)}
                                  className="whitespace-nowrap rounded border border-[#243d50] bg-[#050f18] px-2 py-1 font-mono text-[10px] text-[#edf4f7] hover:border-[#4fd1b5]"
                                >
                                  {isExpanded ? 'Hide' : 'Inspect'}
                                </button>
                              </td>
                            </tr>

                            {isExpanded && (
                              <tr className="bg-[#050e17]">
                                <td colSpan={7} className="p-4">
                                  <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#142635] pb-3">
                                    <div className="space-y-1 text-xs">
                                      <div className="font-semibold text-[#edf4f7]">
                                        Provenance Receipt · SHA-256 <code className="text-[#4fd1b5]">{sig.receiptHash}</code>
                                      </div>
                                      <div className="font-mono text-[10px] text-[#8ea6b5]">
                                        Source: {sig.proofSource} · Trade IDs: {sig.tradeIds.map((id) => `#${id}`).join(', ')}
                                      </div>
                                    </div>
                                    <button
                                      type="button"
                                      onClick={() => void handleCopyReceipt(sig)}
                                      className="inline-flex items-center gap-1.5 rounded border border-[#2a4559] bg-[#0b1823] px-3 py-1 font-mono text-[10px] text-[#edf4f7] hover:border-[#4fd1b5]"
                                    >
                                      {copiedId === sig.id ? (
                                        <>
                                          <Check className="h-3 w-3 text-[#4fd1b5]" />
                                          Copied JSON
                                        </>
                                      ) : (
                                        <>
                                          <Copy className="h-3 w-3" />
                                          Copy Proof JSON
                                        </>
                                      )}
                                    </button>
                                  </div>

                                  <div className="mt-3 overflow-x-auto">
                                    <table className="w-full border-collapse text-left font-mono text-[11px]">
                                      <thead>
                                        <tr className="border-b border-[#142635] text-[#6f8a9c]">
                                          <th className="py-1 pr-4">{sig.venue} Trade ID</th>
                                          <th className="py-1 pr-4">Side</th>
                                          <th className="py-1 pr-4 text-right">Price</th>
                                          <th className="py-1 pr-4 text-right">Volume</th>
                                          <th className="py-1 pr-4 text-right">Notional USD</th>
                                          <th className="py-1 text-right">UTC</th>
                                        </tr>
                                      </thead>
                                      <tbody className="divide-y divide-[#10202e]">
                                        {sig.fills.map((fill) => (
                                          <tr key={fill.tradeId}>
                                            <td className="py-1 pr-4 text-[#4fd1b5]">#{fill.tradeId}</td>
                                            <td className="py-1 pr-4 text-[#edf4f7]">
                                              {fill.side} {fill.orderType}
                                            </td>
                                            <td className="py-1 pr-4 text-right text-[#edf4f7]">
                                              ${fill.price.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                                            </td>
                                            <td className="py-1 pr-4 text-right text-[#a9bfcd]">{fill.volume}</td>
                                            <td className="py-1 pr-4 text-right text-[#edf4f7]">
                                              ${fill.notionalUsd.toLocaleString(undefined, { minimumFractionDigits: 2 })}
                                            </td>
                                            <td className="py-1 text-right text-[#8ea6b5]">{fill.executedAt}</td>
                                          </tr>
                                        ))}
                                      </tbody>
                                    </table>
                                  </div>
                                </td>
                              </tr>
                            )}
                          </Fragment>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        )}
      </section>

      {/* Bottom Governance Watermark Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#172f40] bg-[#061119]/80 px-4 py-2 text-[10px] text-[#6f8a9c]">
        <div className="flex items-center gap-2">
          <Activity className="h-3 w-3 text-[#4fd1b5]" />
          <span>
            {COMPANY_METADATA.tradingName} · {COMPANY_METADATA.registeredName} (Co. {COMPANY_METADATA.companyNumber}) · {COMPANY_METADATA.researchIdentity}
          </span>
        </div>
        <span className="font-mono text-[#8ea6b5]">
          Zero Fabricated Prices · Live Public + Vault Telemetry · Release Boundary {COMPANY_METADATA.releaseBoundary}
        </span>
      </div>
    </div>
  );
}
