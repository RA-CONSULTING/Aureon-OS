import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Cpu,
  ExternalLink,
  Flame,
  GitCommit,
  RefreshCw,
  Search,
  ShieldAlert,
  TrendingUp,
} from 'lucide-react';
import type {
  EnergyBenchmarkVolatility,
  GeopoliticalRiskAnalysis,
  GroundedRiskHeadline,
  NativeAureonIntelligenceSnapshot,
} from '../types';

const FOCUS_REGIONS = [
  'Global',
  'Middle East',
  'Europe',
  'North America',
  'Asia-Pacific',
] as const;

type FocusRegion = (typeof FOCUS_REGIONS)[number];

function tierColorClasses(
  tier: NativeAureonIntelligenceSnapshot['riskTier']
): {
  text: string;
  border: string;
  bg: string;
  stroke: string;
} {
  switch (tier) {
    case 'CRITICAL':
      return {
        text: 'text-rose-400',
        border: 'border-rose-500/40',
        bg: 'bg-rose-500/10',
        stroke: '#fb7185',
      };
    case 'HIGH':
      return {
        text: 'text-orange-400',
        border: 'border-orange-500/40',
        bg: 'bg-orange-500/10',
        stroke: '#fb923c',
      };
    case 'ELEVATED':
      return {
        text: 'text-[#e5be67]',
        border: 'border-[#e5be67]/40',
        bg: 'bg-[#e5be67]/10',
        stroke: '#e5be67',
      };
    case 'GUARDED':
      return {
        text: 'text-sky-300',
        border: 'border-sky-400/40',
        bg: 'bg-sky-500/10',
        stroke: '#7dd3fc',
      };
    default:
      return {
        text: 'text-[#4fd1b5]',
        border: 'border-[#4fd1b5]/40',
        bg: 'bg-[#4fd1b5]/10',
        stroke: '#4fd1b5',
      };
  }
}

function volatilityClasses(level: EnergyBenchmarkVolatility['volatilityLevel']): string {
  switch (level) {
    case 'EXTREME':
      return 'border-rose-500/40 bg-rose-500/10 text-rose-300';
    case 'HIGH':
      return 'border-orange-500/40 bg-orange-500/10 text-orange-300';
    case 'MODERATE':
      return 'border-[#e5be67]/40 bg-[#e5be67]/10 text-[#e5be67]';
    default:
      return 'border-[#4fd1b5]/40 bg-[#4fd1b5]/10 text-[#4fd1b5]';
  }
}

function directionMeta(dir: GroundedRiskHeadline['priceDirection']): {
  label: string;
  className: string;
} {
  switch (dir) {
    case 'UPWARD_PRESSURE':
      return { label: 'UPWARD PRESSURE', className: 'text-rose-400' };
    case 'DOWNWARD_PRESSURE':
      return { label: 'DOWNWARD PRESSURE', className: 'text-[#4fd1b5]' };
    default:
      return { label: 'TWO-WAY WHIPSAW', className: 'text-[#e5be67]' };
  }
}

function scoreBarStroke(score: number): string {
  if (score >= 80) return '#fb7185';
  if (score >= 65) return '#fb923c';
  if (score >= 45) return '#e5be67';
  return '#4fd1b5';
}

function formatUtcTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      timeZoneName: 'short',
    });
  } catch {
    return iso;
  }
}

export function GeopoliticalRiskScorePanel() {
  const [focusRegion, setFocusRegion] = useState<FocusRegion>('Global');
  const [nativeData, setNativeData] =
    useState<NativeAureonIntelligenceSnapshot | null>(null);
  const [groundedData, setGroundedData] =
    useState<GeopoliticalRiskAnalysis | null>(null);
  const [activeLayer, setActiveLayer] = useState<'native' | 'grounded'>('native');

  const [nativeLoading, setNativeLoading] = useState<boolean>(false);
  const [groundingLoading, setGroundingLoading] = useState<boolean>(false);
  const [nativeError, setNativeError] = useState<string | null>(null);
  const [groundingError, setGroundingError] = useState<{
    message: string;
    code?: string;
  } | null>(null);

  const nativeAbortRef = useRef<AbortController | null>(null);
  const groundingAbortRef = useRef<AbortController | null>(null);

  const runSearchGrounding = useCallback(
    async (region: FocusRegion, forceRefresh = false) => {
      groundingAbortRef.current?.abort();
      const controller = new AbortController();
      groundingAbortRef.current = controller;

      setGroundingLoading(true);
      setGroundingError(null);

      try {
        const res = await fetch('/api/radar/geopolitical-risk', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ focusRegion: region, forceRefresh }),
          signal: controller.signal,
        });
        const body = (await res.json().catch(() => ({}))) as {
          data?: GeopoliticalRiskAnalysis;
          error?: string;
          code?: string;
        };

        if (!res.ok || !body.data) {
          throw {
            message:
              body.error ??
              `Search grounding failed with HTTP ${res.status}.`,
            code: body.code,
          };
        }

        if (!controller.signal.aborted) {
          setGroundedData(body.data);
          setActiveLayer('grounded');
        }
      } catch (err: unknown) {
        if (controller.signal.aborted) return;
        const parsed = err as { message?: string; code?: string };
        setGroundingError({
          message:
            parsed?.message ??
            'Unable to reach Gemini Search Grounding service.',
          code: parsed?.code,
        });
      } finally {
        if (!controller.signal.aborted) {
          setGroundingLoading(false);
        }
      }
    },
    []
  );

  const fetchNativeIntelligence = useCallback(
    async (region: FocusRegion, forceRefresh = false) => {
      nativeAbortRef.current?.abort();
      const controller = new AbortController();
      nativeAbortRef.current = controller;

      setNativeLoading(true);
      setNativeError(null);

      try {
        const res = await fetch('/api/radar/native-intelligence', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ focusRegion: region, forceRefresh }),
          signal: controller.signal,
        });
        const body = (await res.json().catch(() => ({}))) as {
          data?: NativeAureonIntelligenceSnapshot;
          error?: string;
        };

        if (!res.ok || !body.data) {
          throw new Error(
            body.error ?? `Native intelligence request failed (${res.status})`
          );
        }

        if (!controller.signal.aborted) {
          setNativeData(body.data);
          // Automatically layer Google Search Grounding if GEMINI_API_KEY is configured
          if (body.data.searchGroundingAvailable && !forceRefresh) {
            void runSearchGrounding(region, false);
          }
        }
      } catch (err: unknown) {
        if (controller.signal.aborted) return;
        setNativeError(
          err instanceof Error
            ? err.message
            : 'Unable to load native Aureon intelligence systems.'
        );
      } finally {
        if (!controller.signal.aborted) {
          setNativeLoading(false);
        }
      }
    },
    [runSearchGrounding]
  );

  useEffect(() => {
    setGroundedData(null);
    setActiveLayer('native');
    setGroundingError(null);
    void fetchNativeIntelligence(focusRegion, false);

    return () => {
      nativeAbortRef.current?.abort();
      groundingAbortRef.current?.abort();
    };
  }, [focusRegion, fetchNativeIntelligence]);

  // Active risk model displayed in the main gauge & volatility matrix
  const showingGrounded = activeLayer === 'grounded' && groundedData !== null;
  const activeScore = showingGrounded
    ? groundedData.overallScore
    : nativeData?.overallScore ?? 0;
  const activeTier = showingGrounded
    ? groundedData.riskTier
    : nativeData?.riskTier ?? 'ELEVATED';
  const activeCorrelationR = showingGrounded
    ? groundedData.volatilityCorrelationR
    : nativeData?.volatilityCorrelationR ?? 0;
  const activeCorrelationLabel = showingGrounded
    ? groundedData.correlationLabel
    : nativeData?.correlationLabel ?? 'Evaluating...';
  const activeSummary = showingGrounded
    ? groundedData.executiveSummary
    : nativeData?.executiveSummary ?? '';
  const activeBenchmarks = showingGrounded
    ? groundedData.energyBenchmarks
    : nativeData?.energyBenchmarks ?? [];
  const activeHeadlines = showingGrounded
    ? groundedData.correlatedHeadlines
    : nativeData?.correlatedHeadlines ?? [];
  const activeRegions = showingGrounded
    ? groundedData.regionalRiskBreakdown
    : nativeData?.regionalRiskBreakdown ?? [];
  const activeGeneratedAt = showingGrounded
    ? groundedData.generatedAt
    : nativeData?.generatedAt ?? '';

  const tierStyle = tierColorClasses(activeTier);
  const arcLength = 245.04;
  const dashOffset =
    arcLength * (1 - Math.max(0, Math.min(100, activeScore)) / 100);

  return (
    <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823]">
      {/* Header Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1a2f40] px-5 py-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-[#edf4f7]">
              <ShieldAlert className="h-4 w-4 text-[#e5be67]" />
              Geopolitical Risk Score — Aureon Native Stack + Search Grounding
            </h3>
            {nativeData && (
              <span className="inline-flex items-center gap-1 rounded border border-[#4fd1b5]/35 bg-[#0d2730] px-2 py-0.5 font-mono text-[10px] text-[#4fd1b5]">
                <GitCommit className="h-3 w-3" />
                {nativeData.repoSync.repository} @ {nativeData.repoSync.commitSha}
              </span>
            )}
          </div>
          <p className="mt-0.5 text-xs text-[#8ea6b5]">
            Live NYM Brent, WTI, Henry Hub &amp; ULSD volatility fused with Aureon&apos;s VolatilitySentinel, NewsSignal, MacroIntelligence, GeopoliticalForensics &amp; 20s HNC Forecast — plus optional Google Search grounding.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex flex-wrap items-center gap-1 rounded-md border border-[#1a2f40] bg-[#07121b] p-1 text-[11px]">
            {FOCUS_REGIONS.map((region) => (
              <button
                key={region}
                type="button"
                disabled={nativeLoading}
                onClick={() => setFocusRegion(region)}
                className={`whitespace-nowrap rounded px-2.5 py-1 transition ${
                  focusRegion === region
                    ? 'bg-[#173042] font-medium text-[#edf4f7]'
                    : 'text-[#8ea6b5] hover:bg-[#0e1f2d] hover:text-[#edf4f7]'
                }`}
              >
                {region}
              </button>
            ))}
          </div>

          <button
            type="button"
            disabled={nativeLoading}
            onClick={() => void fetchNativeIntelligence(focusRegion, true)}
            className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md border border-[#2a4559] bg-[#0f202e] px-3 py-1.5 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${nativeLoading ? 'animate-spin' : ''}`} />
            {nativeLoading ? 'Syncing Systems...' : 'Refresh Native'}
          </button>

          <button
            type="button"
            disabled={groundingLoading}
            onClick={() => void runSearchGrounding(focusRegion, true)}
            className="inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md border border-[#e5be67]/50 bg-[#221c10] px-3 py-1.5 text-xs font-medium text-[#e5be67] transition hover:bg-[#2c2414] disabled:opacity-50"
          >
            <Search className={`h-3.5 w-3.5 ${groundingLoading ? 'animate-pulse' : ''}`} />
            {groundingLoading ? 'Grounding Web...' : 'Search Grounding'}
          </button>
        </div>
      </div>

      {/* Layer Switcher Strip (when Gemini Search Grounding is loaded) */}
      {groundedData && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#142635] bg-[#08141e] px-5 py-2 text-[11px]">
          <div className="flex items-center gap-1.5 font-mono">
            <button
              type="button"
              onClick={() => setActiveLayer('grounded')}
              className={`rounded px-2.5 py-1 transition ${
                activeLayer === 'grounded'
                  ? 'bg-[#241f14] text-[#e5be67] border border-[#e5be67]/40'
                  : 'text-[#8ea6b5] hover:text-[#edf4f7]'
              }`}
            >
              Google Search Grounded ({groundedData.groundingSources.length} citations)
            </button>
            <button
              type="button"
              onClick={() => setActiveLayer('native')}
              className={`rounded px-2.5 py-1 transition ${
                activeLayer === 'native'
                  ? 'bg-[#0e2630] text-[#4fd1b5] border border-[#4fd1b5]/40'
                  : 'text-[#8ea6b5] hover:text-[#edf4f7]'
              }`}
            >
              Aureon Native 5-System Stack ({nativeData?.repoSync.commitSha ?? '6421b59'})
            </button>
          </div>
          <span className="font-mono text-[10px] text-[#6f8a9c]">
            Dual-layer verification active
          </span>
        </div>
      )}

      {/* Non-blocking inline Search Grounding status if user explicitly clicked it without a key */}
      {groundingError && (
        <div className="mx-5 mt-4 flex flex-wrap items-center justify-between gap-3 rounded-md border border-amber-500/35 bg-amber-950/20 px-4 py-2.5 text-xs">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" />
            <span className="text-amber-200/90">
              <strong className="text-amber-300">Google Search Grounding Layer:</strong>{' '}
              {groundingError.message} — Aureon&apos;s native 5-system risk engine remains live below.
            </span>
          </div>
          <button
            type="button"
            onClick={() => setGroundingError(null)}
            className="font-mono text-[10px] text-amber-300 hover:underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Native error fallback */}
      {nativeError && !nativeData && (
        <div className="m-5 flex items-center justify-between gap-4 rounded-md border border-rose-500/40 bg-rose-950/25 p-4 text-xs text-rose-200">
          <span>{nativeError}</span>
          <button
            type="button"
            onClick={() => void fetchNativeIntelligence(focusRegion, true)}
            className="rounded border border-rose-400/50 bg-rose-500/15 px-3 py-1 font-mono text-[11px]"
          >
            Retry
          </button>
        </div>
      )}

      {/* Initial Loading Skeleton */}
      {nativeLoading && !nativeData && !nativeError && (
        <div className="grid grid-cols-1 gap-6 p-5 xl:grid-cols-12">
          <div className="flex flex-col items-center justify-center rounded-md border border-[#142635] bg-[#08141e] p-8 xl:col-span-4">
            <RefreshCw className="h-6 w-6 animate-spin text-[#4fd1b5]" />
            <div className="mt-3 text-xs font-medium text-[#edf4f7]">
              Synchronizing Native Aureon Intelligence Stack ({focusRegion})
            </div>
            <p className="mt-1 text-center text-[11px] text-[#8ea6b5]">
              Fetching live NYM Brent/WTI/NatGas futures, VolatilitySentinel EWMA, NewsSignal RSS, and MacroIntelligence...
            </p>
          </div>
          <div className="space-y-3 xl:col-span-8">
            <div className="h-16 animate-pulse rounded-md border border-[#142635] bg-[#08141e]" />
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {[0, 1, 2, 3].map((k) => (
                <div
                  key={k}
                  className="h-24 animate-pulse rounded-md border border-[#142635] bg-[#08141e]"
                />
              ))}
            </div>
            <div className="h-44 animate-pulse rounded-md border border-[#142635] bg-[#08141e]" />
          </div>
        </div>
      )}

      {/* Main Risk Score & Volatility Content */}
      {(nativeData || groundedData) && (
        <div className={nativeLoading ? 'opacity-70 transition-opacity' : ''}>
          <div className="grid grid-cols-1 gap-6 p-5 xl:grid-cols-12">
            {/* Left 4 Columns: Gauge + Correlation + Regional Breakdown */}
            <div className="flex flex-col justify-between space-y-5 xl:col-span-4">
              <div className="rounded-md border border-[#142635] bg-[#07121b] p-5">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="font-mono uppercase tracking-wider text-[#8ea6b5]">
                    {showingGrounded ? 'Search-Grounded' : 'Native Composite'} · {focusRegion}
                  </span>
                  <span
                    className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${tierStyle.border} ${tierStyle.bg} ${tierStyle.text}`}
                  >
                    {activeTier}
                  </span>
                </div>

                {/* Semi-Circular Gauge */}
                <div className="relative mx-auto mt-3 flex max-w-[240px] flex-col items-center">
                  <svg
                    viewBox="0 0 200 116"
                    className="h-32 w-full overflow-visible"
                    aria-label={`Geopolitical Risk Score ${activeScore} out of 100`}
                  >
                    <path
                      d="M 22 100 A 78 78 0 0 1 178 100"
                      fill="none"
                      stroke="#142635"
                      strokeWidth="14"
                      strokeLinecap="round"
                    />
                    <path
                      d="M 22 100 A 78 78 0 0 1 178 100"
                      fill="none"
                      stroke={tierStyle.stroke}
                      strokeWidth="14"
                      strokeLinecap="round"
                      strokeDasharray={arcLength}
                      strokeDashoffset={dashOffset}
                    />
                    <text
                      x="100"
                      y="82"
                      textAnchor="middle"
                      fill="#edf4f7"
                      fontSize="34"
                      fontWeight="700"
                      fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                    >
                      {activeScore}
                    </text>
                    <text
                      x="100"
                      y="102"
                      textAnchor="middle"
                      fill="#8ea6b5"
                      fontSize="10"
                      fontFamily="ui-monospace, SFMono-Regular, Menlo, monospace"
                    >
                      OUT OF 100
                    </text>
                  </svg>
                </div>

                {/* Volatility <-> Headlines Correlation */}
                <div className="mt-2 rounded border border-[#182e3f] bg-[#0b1823] px-3.5 py-2.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-1.5 text-[#8ea6b5]">
                      <TrendingUp className="h-3.5 w-3.5 text-[#4fd1b5]" />
                      Volatility–News Correlation
                    </span>
                    <span className="font-mono text-sm font-semibold tabular-nums text-[#edf4f7]">
                      r = {activeCorrelationR >= 0 ? '+' : ''}
                      {activeCorrelationR.toFixed(2)}
                    </span>
                  </div>
                  <div className="mt-1 text-[11px] text-[#e5be67]">
                    {activeCorrelationLabel}
                  </div>
                </div>
              </div>

              {/* Regional Breakdown */}
              <div className="rounded-md border border-[#142635] bg-[#07121b] p-4">
                <div className="flex items-center justify-between border-b border-[#142635] pb-2 text-xs">
                  <span className="font-semibold text-[#edf4f7]">
                    Regional Energy-Risk Breakdown
                  </span>
                  <span className="font-mono text-[10px] text-[#8ea6b5]">CLICK TO FOCUS</span>
                </div>
                <div className="mt-3 space-y-3">
                  {activeRegions.map((item) => {
                    const matchedFocus = FOCUS_REGIONS.find(
                      (r) => r.toLowerCase() === item.region.toLowerCase()
                    );
                    const pct = Math.max(4, Math.min(100, item.score));
                    return (
                      <button
                        key={item.region}
                        type="button"
                        disabled={!matchedFocus || nativeLoading}
                        onClick={() => matchedFocus && setFocusRegion(matchedFocus)}
                        className="block w-full text-left transition hover:opacity-90 disabled:cursor-default"
                      >
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-medium text-[#edf4f7]">{item.region}</span>
                          <span className="font-mono text-[11px] tabular-nums text-[#e5be67]">
                            {item.score}/100
                          </span>
                        </div>
                        <svg
                          viewBox="0 0 100 5"
                          preserveAspectRatio="none"
                          className="mt-1.5 h-1.5 w-full overflow-hidden rounded-full"
                        >
                          <rect x="0" y="0" width="100" height="5" fill="#142635" />
                          <rect
                            x="0"
                            y="0"
                            width={pct}
                            height="5"
                            fill={scoreBarStroke(item.score)}
                          />
                        </svg>
                        <p className="mt-1 line-clamp-1 text-[11px] text-[#8ea6b5]">
                          {item.driver}
                        </p>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Right 8 Columns: Synthesis + Live Energy Futures + Headlines */}
            <div className="flex flex-col space-y-4 xl:col-span-8">
              <div className="rounded-md border border-[#182e3f] bg-[#07121b] p-4">
                <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] text-[#8ea6b5]">
                  <span className="flex items-center gap-1.5 text-[#4fd1b5]">
                    <Flame className="h-3.5 w-3.5 text-[#e5be67]" />
                    {showingGrounded
                      ? 'GOOGLE SEARCH GROUNDED SYNTHESIS'
                      : 'AUREON NATIVE INTELLIGENCE SYNTHESIS'}
                  </span>
                  <span>Updated {formatUtcTime(activeGeneratedAt)}</span>
                </div>
                <p className="mt-2 text-xs leading-relaxed text-[#dbe7ee]">
                  {activeSummary}
                </p>
              </div>

              {/* Live Energy Price Volatility Matrix */}
              {activeBenchmarks.length > 0 && (
                <div>
                  <div className="mb-2 flex items-center justify-between text-[11px]">
                    <span className="font-mono uppercase tracking-wider text-[#8ea6b5]">
                      Live Energy Price Volatility Benchmarks
                    </span>
                    <span className="font-mono text-[#6f8a9c]">
                      {showingGrounded ? 'SEARCH GROUNDED' : 'LIVE NYM FUTURES + EWMA λ=0.94/0.997'}
                    </span>
                  </div>
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    {activeBenchmarks.map((bm) => {
                      const isUp = bm.changePct.trim().startsWith('+');
                      const isDown = bm.changePct.trim().startsWith('-');
                      return (
                        <div
                          key={bm.benchmark}
                          className="flex flex-col justify-between rounded-md border border-[#182e3f] bg-[#07121b] p-3"
                        >
                          <div>
                            <div className="flex items-center justify-between gap-1">
                              <span className="truncate text-[11px] font-medium text-[#a9bfcd]">
                                {bm.benchmark}
                              </span>
                              <span
                                className={`rounded border px-1.5 py-0.5 font-mono text-[9px] font-semibold ${volatilityClasses(bm.volatilityLevel)}`}
                              >
                                {bm.volatilityLevel}
                              </span>
                            </div>
                            <div className="mt-2 flex items-baseline justify-between gap-2 font-mono tabular-nums">
                              <span className="text-sm font-semibold text-[#edf4f7]">
                                {bm.priceReadout}
                              </span>
                              <span
                                className={`inline-flex items-center text-[11px] font-semibold ${
                                  isUp
                                    ? 'text-rose-400'
                                    : isDown
                                      ? 'text-[#4fd1b5]'
                                      : 'text-[#e5be67]'
                                }`}
                              >
                                {isUp && <ArrowUpRight className="h-3 w-3" />}
                                {isDown && <ArrowDownRight className="h-3 w-3" />}
                                {bm.changePct}
                              </span>
                            </div>
                          </div>
                          <p className="mt-2 line-clamp-2 text-[11px] leading-snug text-[#8ea6b5]">
                            {bm.volatilityDriver}
                          </p>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Ranked Correlated Headlines */}
              <div className="flex-1 rounded-md border border-[#142635] bg-[#07121b] p-4">
                <div className="flex items-center justify-between border-b border-[#142635] pb-2.5">
                  <span className="text-xs font-semibold text-[#edf4f7]">
                    Real-Time News Headlines Correlated to Energy Volatility ({activeHeadlines.length})
                  </span>
                  <span className="font-mono text-[10px] text-[#8ea6b5]">
                    {showingGrounded ? 'SEARCH GROUNDED' : 'NEWSSIGNAL KEYWORD_MAP'}
                  </span>
                </div>

                {activeHeadlines.length === 0 ? (
                  <div className="py-6 text-center text-xs text-[#8ea6b5]">
                    No high-impact geopolitical trigger matches in the current headline cycle.
                  </div>
                ) : (
                  <div className="mt-2 divide-y divide-[#132433]">
                    {activeHeadlines.map((item) => {
                      const dir = directionMeta(item.priceDirection);
                      return (
                        <div key={item.id} className="py-3 first:pt-2 last:pb-1">
                          <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px]">
                            <span className="text-[#e5be67]">
                              {item.region} · {item.publisher}
                            </span>
                            <div className="flex items-center gap-3 tabular-nums">
                              <span className={`font-semibold ${dir.className}`}>
                                {dir.label}
                              </span>
                              <span className="rounded bg-[#112433] px-1.5 py-0.5 text-[#edf4f7]">
                                Impact {item.volatilityImpactScore}/100
                              </span>
                            </div>
                          </div>

                          <div className="mt-1 flex items-start justify-between gap-3">
                            <h4 className="text-xs font-semibold leading-snug text-[#edf4f7]">
                              {item.headline}
                            </h4>
                            {item.sourceUrl && (
                              <a
                                href={item.sourceUrl}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="inline-flex shrink-0 items-center gap-1 font-mono text-[10px] text-[#4fd1b5] hover:underline"
                              >
                                Source <ExternalLink className="h-3 w-3" />
                              </a>
                            )}
                          </div>

                          <p className="mt-1 text-[11px] leading-relaxed text-[#a9bfcd]">
                            {item.correlationMechanism}
                          </p>

                          <div className="mt-1.5 flex flex-wrap items-center gap-1.5 font-mono text-[10px] text-[#8ea6b5]">
                            {item.affectedCommodities.map((c) => (
                              <span
                                key={c}
                                className="rounded border border-[#1d3446] bg-[#0b1823] px-1.5 py-0.5 text-[#cfe0ea]"
                              >
                                {c}
                              </span>
                            ))}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* 5 Synced Native Aureon OS Repository Systems Telemetry Strip */}
          {nativeData && (
            <div className="border-t border-[#1a2f40] bg-[#08141e] px-5 py-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs font-semibold text-[#edf4f7]">
                  <Cpu className="h-4 w-4 text-[#4fd1b5]" />
                  Synced Native Aureon OS Intelligence Systems ({nativeData.repoSync.commitSha})
                </div>
                <span className="font-mono text-[10px] text-[#8ea6b5]">
                  Latest upstream: {nativeData.repoSync.commitMessage}
                </span>
              </div>

              <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-5">
                {/* 1. VolatilitySentinel */}
                <div className="rounded-md border border-[#182e3f] bg-[#0b1823] p-3 text-[11px]">
                  <div className="flex items-center justify-between font-mono">
                    <span className="font-semibold text-[#edf4f7]">VolatilitySentinel</span>
                    <span
                      className={
                        nativeData.volatilitySentinel.signalGateVeto
                          ? 'text-rose-400'
                          : 'text-[#4fd1b5]'
                      }
                    >
                      {nativeData.volatilitySentinel.status}
                    </span>
                  </div>
                  <div className="mt-1.5 font-mono text-base font-semibold tabular-nums text-[#e5be67]">
                    {(nativeData.volatilitySentinel.volatilityRisk * 100).toFixed(1)}%
                    <span className="ml-1.5 text-[10px] font-normal text-[#8ea6b5]">
                      EWMA {nativeData.volatilitySentinel.volRatio}x
                    </span>
                  </div>
                  <div className="mt-1.5 space-y-0.5 font-mono text-[10px] text-[#8ea6b5]">
                    <div>
                      SignalGate:{' '}
                      <span className="text-[#edf4f7]">
                        {nativeData.volatilitySentinel.signalGateVeto ? 'VETO' : 'CLEAR'}
                      </span>{' '}
                      · Kelly {nativeData.volatilitySentinel.kellyScale}x
                    </div>
                    <div>
                      Fast {nativeData.volatilitySentinel.ewmaFastVolPct}% / Slow{' '}
                      {nativeData.volatilitySentinel.ewmaSlowVolPct}%
                    </div>
                  </div>
                </div>

                {/* 2. NewsSignalFetcher */}
                <div className="rounded-md border border-[#182e3f] bg-[#0b1823] p-3 text-[11px]">
                  <div className="flex items-center justify-between font-mono">
                    <span className="font-semibold text-[#edf4f7]">NewsSignal</span>
                    <span className="text-[#e5be67]">{nativeData.newsSignal.riskLevel}</span>
                  </div>
                  <div className="mt-1.5 font-mono text-base font-semibold tabular-nums text-[#edf4f7]">
                    geo {nativeData.newsSignal.geoRisk.toFixed(2)}
                    <span className="ml-1.5 text-[10px] font-normal text-[#8ea6b5]">
                      {nativeData.newsSignal.headlineCount} wires
                    </span>
                  </div>
                  <div className="mt-1.5 flex flex-wrap gap-1 font-mono text-[10px] text-[#8ea6b5]">
                    <span>CMDTY {nativeData.newsSignal.sentiment.commodity >= 0 ? '+' : ''}{nativeData.newsSignal.sentiment.commodity}</span>
                    <span>·</span>
                    <span>MACRO {nativeData.newsSignal.sentiment.macro >= 0 ? '+' : ''}{nativeData.newsSignal.sentiment.macro}</span>
                  </div>
                  {nativeData.newsSignal.themes.length > 0 && (
                    <div className="mt-1 truncate font-mono text-[10px] text-[#4fd1b5]">
                      {nativeData.newsSignal.themes.slice(0, 3).join(', ')}
                    </div>
                  )}
                </div>

                {/* 3. MacroIntelligence */}
                <div className="rounded-md border border-[#182e3f] bg-[#0b1823] p-3 text-[11px]">
                  <div className="flex items-center justify-between font-mono">
                    <span className="font-semibold text-[#edf4f7]">MacroIntelligence</span>
                    <span
                      className={
                        nativeData.macroIntelligence.fearGreedValue <= 25
                          ? 'text-rose-400'
                          : 'text-[#4fd1b5]'
                      }
                    >
                      {nativeData.macroIntelligence.regime.replace('_', ' ')}
                    </span>
                  </div>
                  <div className="mt-1.5 font-mono text-base font-semibold tabular-nums text-[#edf4f7]">
                    F&amp;G {nativeData.macroIntelligence.fearGreedValue}
                    <span className="ml-1.5 text-[10px] font-normal text-[#e5be67]">
                      {nativeData.macroIntelligence.fearGreedLabel}
                    </span>
                  </div>
                  <div className="mt-1.5 space-y-0.5 font-mono text-[10px] text-[#8ea6b5]">
                    <div>
                      Score {nativeData.macroIntelligence.macroScore >= 0 ? '+' : ''}
                      {nativeData.macroIntelligence.macroScore} · BTC Dom{' '}
                      {nativeData.macroIntelligence.btcDominancePct}%
                    </div>
                    <div>
                      24h Global {nativeData.macroIntelligence.globalMarket24hPct >= 0 ? '+' : ''}
                      {nativeData.macroIntelligence.globalMarket24hPct}%
                    </div>
                  </div>
                </div>

                {/* 4. GeopoliticalForensics */}
                <div className="rounded-md border border-[#182e3f] bg-[#0b1823] p-3 text-[11px]">
                  <div className="flex items-center justify-between font-mono">
                    <span className="font-semibold text-[#edf4f7]">GeoForensics</span>
                    <span className="text-[#e5be67]">
                      LT {nativeData.geopoliticalForensics.ltClassification}
                    </span>
                  </div>
                  <div className="mt-1.5 font-mono text-base font-semibold tabular-nums text-[#edf4f7]">
                    {nativeData.geopoliticalForensics.ltScore.toFixed(2)}
                    <span className="ml-1.5 text-[10px] font-normal text-[#8ea6b5]">
                      {nativeData.geopoliticalForensics.activeFirmClusters} desks
                    </span>
                  </div>
                  <div className="mt-1.5 space-y-0.5 font-mono text-[10px] text-[#8ea6b5]">
                    <div>
                      Gini {nativeData.geopoliticalForensics.giniCoefficient} · HHI{' '}
                      {nativeData.geopoliticalForensics.herfindahlIndex}
                    </div>
                    <div className="truncate">Court-neutral concentration ledger</div>
                  </div>
                </div>

                {/* 5. 20-Second HNC Forecast (Commit 6421b59) */}
                <div className="rounded-md border border-[#182e3f] bg-[#0b1823] p-3 text-[11px]">
                  <div className="flex items-center justify-between font-mono">
                    <span className="flex items-center gap-1 font-semibold text-[#edf4f7]">
                      <Activity className="h-3 w-3 text-[#4fd1b5]" />
                      20s HNC Forecast
                    </span>
                    <span className="text-[#e5be67]">
                      {nativeData.shortHorizonForecast.calibrationGate}
                    </span>
                  </div>
                  <div className="mt-1.5 space-y-1 font-mono text-[10px] tabular-nums">
                    {nativeData.shortHorizonForecast.items.slice(0, 3).map((item) => (
                      <div key={item.symbol} className="flex items-center justify-between">
                        <span className="text-[#a9bfcd]">{item.symbol}</span>
                        <span
                          className={
                            item.direction === 'UP'
                              ? 'text-[#4fd1b5]'
                              : item.direction === 'DOWN'
                                ? 'text-rose-400'
                                : 'text-[#e5be67]'
                          }
                        >
                          P(↑) {(item.rawHncProbUp * 100).toFixed(1)}% · {item.direction}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Grounding Citations Footer (when Search Grounding has been run) */}
          {showingGrounded && groundedData && (
            <div className="border-t border-[#1a2f40] bg-[#07121b] px-5 py-3 text-[11px]">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 font-mono text-[#4fd1b5]">
                  <Search className="h-3.5 w-3.5" />
                  <span>
                    Google Search Grounding Citations ({groundedData.groundingSources.length})
                  </span>
                </div>
                {groundedData.searchQueries.length > 0 && (
                  <div className="truncate font-mono text-[10px] text-[#6f8a9c]">
                    Queries: {groundedData.searchQueries.slice(0, 3).join(' · ')}
                  </div>
                )}
              </div>

              {groundedData.groundingSources.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {groundedData.groundingSources.map((src) => (
                    <a
                      key={src.uri}
                      href={src.uri}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex max-w-[260px] items-center gap-1.5 rounded border border-[#1d3446] bg-[#0b1823] px-2.5 py-1 font-mono text-[10px] text-[#cfe0ea] transition hover:border-[#4fd1b5] hover:text-[#edf4f7]"
                      title={src.title}
                    >
                      <span className="truncate">{src.title}</span>
                      <ExternalLink className="h-2.5 w-2.5 shrink-0 text-[#4fd1b5]" />
                    </a>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
