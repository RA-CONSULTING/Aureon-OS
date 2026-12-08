import { GoogleGenAI, ThinkingLevel } from '@google/genai';
import type {
  EnergyBenchmarkVolatility,
  GeopoliticalRiskAnalysis,
  GroundedRiskHeadline,
  GroundingSourceLink,
  NativeAureonIntelligenceSnapshot,
  OrganismSnapshot,
  RegionalRiskItem,
} from './src/types.ts';

const MODEL_NAME = 'gemini-4-hydrogen';
const CACHE_TTL_MS = 5 * 60 * 1000; // 5 minutes per focus region

const ALLOWED_REGIONS = [
  'Global',
  'Middle East',
  'Europe',
  'North America',
  'Asia-Pacific',
] as const;

export type RiskFocusRegion = (typeof ALLOWED_REGIONS)[number];

interface CacheEntry {
  data: GeopoliticalRiskAnalysis;
  expiresAt: number;
}

const analysisCache = new Map<string, CacheEntry>();

export class GeminiRiskServiceError extends Error {
  statusCode: number;
  code: string;

  constructor(message: string, statusCode: number, code: string) {
    super(message);
    this.name = 'GeminiRiskServiceError';
    this.statusCode = statusCode;
    this.code = code;
  }
}

function getGeminiClient(): GoogleGenAI {
  const apiKey = process.env.GEMINI_API_KEY?.trim();
  if (!apiKey) {
    throw new GeminiRiskServiceError(
      'GEMINI_API_KEY is not configured. Please add or select a Gemini API key in Settings > Secrets.',
      503,
      'API_KEY_MISSING'
    );
  }
  return new GoogleGenAI({
    apiKey,
    httpOptions: {
      headers: {
        'User-Agent': 'aistudio-build',
      },
    },
  });
}

export function normalizeFocusRegion(input?: string): RiskFocusRegion {
  if (!input) return 'Global';
  const found = ALLOWED_REGIONS.find(
    (r) => r.toLowerCase() === input.trim().toLowerCase()
  );
  return found ?? 'Global';
}

export function getCachedGeopoliticalRisk(
  focusRegion?: string
): GeopoliticalRiskAnalysis | null {
  const region = normalizeFocusRegion(focusRegion);
  const entry = analysisCache.get(region);
  if (!entry) return null;
  if (Date.now() > entry.expiresAt) {
    analysisCache.delete(region);
    return null;
  }
  return { ...entry.data, cached: true };
}

function clamp(n: number, min: number, max: number): number {
  if (!Number.isFinite(n)) return min;
  return Math.max(min, Math.min(max, n));
}

function deriveRiskTier(score: number): GeopoliticalRiskAnalysis['riskTier'] {
  if (score >= 80) return 'CRITICAL';
  if (score >= 65) return 'HIGH';
  if (score >= 45) return 'ELEVATED';
  if (score >= 25) return 'GUARDED';
  return 'LOW';
}

function extractJsonObject(rawText: string): Record<string, unknown> {
  const trimmed = rawText.trim();
  const fencedMatch = trimmed.match(/```(?:json)?\s*([\s\S]*?)```/i);
  const candidate = fencedMatch ? fencedMatch[1].trim() : trimmed;

  const firstBrace = candidate.indexOf('{');
  const lastBrace = candidate.lastIndexOf('}');
  if (firstBrace === -1 || lastBrace === -1 || lastBrace <= firstBrace) {
    throw new GeminiRiskServiceError(
      'Model returned an unreadable response structure while grounding energy risk telemetry.',
      502,
      'INVALID_MODEL_JSON'
    );
  }

  try {
    return JSON.parse(candidate.slice(firstBrace, lastBrace + 1)) as Record<
      string,
      unknown
    >;
  } catch {
    throw new GeminiRiskServiceError(
      'Failed to parse grounded JSON risk assessment from model output.',
      502,
      'JSON_PARSE_FAILED'
    );
  }
}

function normalizeVolatilityLevel(
  val: unknown
): EnergyBenchmarkVolatility['volatilityLevel'] {
  const s = String(val ?? '').toUpperCase();
  if (s === 'EXTREME' || s === 'HIGH' || s === 'MODERATE' || s === 'LOW') {
    return s;
  }
  return 'MODERATE';
}

function normalizePriceDirection(
  val: unknown
): GroundedRiskHeadline['priceDirection'] {
  const s = String(val ?? '').toUpperCase();
  if (
    s === 'UPWARD_PRESSURE' ||
    s === 'DOWNWARD_PRESSURE' ||
    s === 'TWO_WAY_WHIPSAW'
  ) {
    return s;
  }
  if (s.includes('UP') || s.includes('BULL') || s.includes('SPIKE')) {
    return 'UPWARD_PRESSURE';
  }
  if (s.includes('DOWN') || s.includes('BEAR') || s.includes('DROP')) {
    return 'DOWNWARD_PRESSURE';
  }
  return 'TWO_WAY_WHIPSAW';
}

function isSafeHttpUrl(url?: unknown): string | undefined {
  if (typeof url !== 'string') return undefined;
  const trimmed = url.trim();
  if (!trimmed) return undefined;
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol === 'https:' || parsed.protocol === 'http:') {
      return parsed.toString();
    }
  } catch {
    return undefined;
  }
  return undefined;
}

function classifyGeminiError(err: unknown): GeminiRiskServiceError {
  if (err instanceof GeminiRiskServiceError) return err;

  const rawMessage =
    err instanceof Error ? err.message : String(err ?? 'Unknown Gemini API error');
  const lower = rawMessage.toLowerCase();

  if (
    lower.includes('api_key_invalid') ||
    lower.includes('api key not valid') ||
    lower.includes('permission_denied') ||
    lower.includes('403')
  ) {
    return new GeminiRiskServiceError(
      'Gemini API authentication failed. Please verify your API key in Settings > Secrets.',
      403,
      'API_KEY_INVALID'
    );
  }
  if (
    lower.includes('resource_exhausted') ||
    lower.includes('quota') ||
    lower.includes('429')
  ) {
    return new GeminiRiskServiceError(
      'Gemini API rate or quota limit reached. Please retry shortly or check billing/quota in Settings > Secrets.',
      429,
      'RESOURCE_EXHAUSTED'
    );
  }
  if (lower.includes('not_found') || lower.includes('404')) {
    return new GeminiRiskServiceError(
      `Requested Gemini model (${MODEL_NAME}) was not found or is unavailable in this environment.`,
      404,
      'MODEL_NOT_FOUND'
    );
  }

  return new GeminiRiskServiceError(
    `Search-grounded geopolitical risk analysis failed: ${rawMessage}`,
    502,
    'UPSTREAM_GEMINI_ERROR'
  );
}

async function generateWithRetry<T>(fn: () => Promise<T>, maxRetries = 2): Promise<T> {
  let lastError: unknown;
  for (let attempt = 0; attempt <= maxRetries; attempt++) {
    try {
      return await fn();
    } catch (err) {
      lastError = err;
      const msg = err instanceof Error ? err.message.toLowerCase() : '';
      const isTransient =
        msg.includes('503') ||
        msg.includes('500') ||
        msg.includes('unavailable') ||
        msg.includes('timeout') ||
        msg.includes('fetch failed') ||
        msg.includes('econnreset');
      if (!isTransient || attempt === maxRetries) {
        throw err;
      }
      await new Promise((resolve) => setTimeout(resolve, 600 * Math.pow(2, attempt)));
    }
  }
  throw lastError;
}

export async function runGeopoliticalRiskAnalysis(
  snapshot: OrganismSnapshot,
  options?: {
    focusRegion?: string;
    forceRefresh?: boolean;
    nativeContext?: NativeAureonIntelligenceSnapshot;
  }
): Promise<GeopoliticalRiskAnalysis> {
  const focusRegion = normalizeFocusRegion(options?.focusRegion);
  if (!options?.forceRefresh) {
    const cached = getCachedGeopoliticalRisk(focusRegion);
    if (cached) return cached;
  }

  const ai = getGeminiClient();
  const radar = snapshot.planetaryRadar;
  const nowIso = new Date().toISOString();

  const liveHeadlineHints = radar.geopoliticalEvents
    .slice(0, 6)
    .map((e) => `- [${e.region} | ${e.source}] ${e.title}`)
    .join('\n');

  const systemInstruction = [
    'You are the Aureon OS Geopolitical Energy Volatility Analyst.',
    'Use Google Search grounding to retrieve TODAYS latest real-time global energy commodity prices and intraday volatility (Brent Crude, WTI Crude, Henry Hub Natural Gas, European TTF Natural Gas / LNG) and the most impactful real-time geopolitical news headlines driving energy supply, shipping chokepoints, OPEC+ policy, sanctions, tariffs, or regional conflict.',
    'Correlate real-time energy price volatility directly against those breaking geopolitical headlines and synthesize a quantitative Geopolitical Risk Score (0-100) and correlation coefficient r (-1.00 to +1.00).',
    'Never fabricate prices or headlines: only report figures and headlines grounded in live search results. If an exact spot price is unavailable from search results, set priceReadout to "Live Quote N/A".',
    'Output ONLY a single valid JSON object (no surrounding prose) matching this exact schema:',
    '{',
    '  "overallScore": number (integer 0 to 100),',
    '  "riskTier": "LOW" | "GUARDED" | "ELEVATED" | "HIGH" | "CRITICAL",',
    '  "volatilityCorrelationR": number (-1.00 to 1.00, 2 decimal places),',
    '  "correlationLabel": string (short 3-6 word descriptor, e.g. "Supply-Shock Volatility Amplification"),',
    '  "executiveSummary": string (concise 2-3 sentences correlating current energy volatility with real-time geopolitical catalysts),',
    '  "energyBenchmarks": [',
    '    {',
    '      "benchmark": string ("Brent Crude" | "WTI Crude" | "Henry Hub NatGas" | "EU TTF Gas"),',
    '      "priceReadout": string (e.g. "$73.40/bbl" or "€39.80/MWh"),',
    '      "changePct": string (e.g. "+1.8%" or "-0.9%"),',
    '      "volatilityLevel": "LOW" | "MODERATE" | "HIGH" | "EXTREME",',
    '      "volatilityDriver": string (1 short sentence linking this benchmark volatility to a live geopolitical factor)',
    '    }',
    '  ],',
    '  "correlatedHeadlines": [',
    '    {',
    '      "headline": string (concise real news headline grounded via search),',
    '      "publisher": string (news outlet name),',
    '      "region": "Middle East" | "Europe" | "North America" | "Asia-Pacific" | "Global Macro",',
    '      "affectedCommodities": string[] (e.g. ["Brent Crude", "LNG"]),',
    '      "volatilityImpactScore": number (integer 0 to 100),',
    '      "priceDirection": "UPWARD_PRESSURE" | "DOWNWARD_PRESSURE" | "TWO_WAY_WHIPSAW",',
    '      "correlationMechanism": string (1-2 concise sentences explaining how this headline moves energy price volatility),',
    '      "sourceUrl": string (exact article URL if known, otherwise empty string)',
    '    }',
    '  ],',
    '  "regionalRiskBreakdown": [',
    '    { "region": "Middle East", "score": number, "driver": string },',
    '    { "region": "Europe", "score": number, "driver": string },',
    '    { "region": "North America", "score": number, "driver": string },',
    '    { "region": "Asia-Pacific", "score": number, "driver": string }',
    '  ]',
    '}',
  ].join('\n');

  const nativeSummaryBlock = options?.nativeContext
    ? [
        `Native Aureon OS Intelligence Stack (synced to ${options.nativeContext.repoSync.repository} @ ${options.nativeContext.repoSync.commitSha}):`,
        `- Native Composite Risk Score: ${options.nativeContext.overallScore}/100 (${options.nativeContext.riskTier})`,
        `- VolatilitySentinel (EWMA λ=0.94/0.997): ${(options.nativeContext.volatilitySentinel.volatilityRisk * 100).toFixed(1)}% (${options.nativeContext.volatilitySentinel.status}, SignalGate veto: ${options.nativeContext.volatilitySentinel.signalGateVeto ? 'ACTIVE' : 'CLEAR'})`,
        `- NewsSignalFetcher: risk ${options.nativeContext.newsSignal.riskLevel}, geo_risk ${options.nativeContext.newsSignal.geoRisk}, themes [${options.nativeContext.newsSignal.themes.join(', ')}]`,
        `- MacroIntelligence: Fear & Greed ${options.nativeContext.macroIntelligence.fearGreedValue} (${options.nativeContext.macroIntelligence.fearGreedLabel}), BTC Dom ${options.nativeContext.macroIntelligence.btcDominancePct}%, macro_score ${options.nativeContext.macroIntelligence.macroScore}`,
        `- Live NYM Futures Captured: ${options.nativeContext.energyBenchmarks.map((b) => `${b.benchmark} ${b.priceReadout} (${b.changePct}, ${b.volatilityLevel})`).join(' | ')}`,
      ].join('\n')
    : '';

  const userPrompt = [
    `Timestamp (UTC): ${nowIso}`,
    `Focus Region: ${focusRegion}`,
    `Current Aureon Planetary Radar Telemetry Context:`,
    `- Tracked Live Financial Flow: $${Math.round(radar.totalTrackedFlowUsd).toLocaleString()} (Net ${radar.globalNetEnergyUsd >= 0 ? '+' : '-'}$${Math.abs(Math.round(radar.globalNetEnergyUsd)).toLocaleString()})`,
    `- Dominant Flow Vector: ${radar.dominantVector}`,
    `- Existing RSS Geopolitical Tension Index: ${radar.geopoliticalTensionIndex}/100 (r=${radar.geoFinanceCorrelationR})`,
    `- Planetary Geophysics: NOAA Kp ${radar.geophysics.kpIndex} (${radar.geophysics.kpScale}), USGS M4.5+ 24h quakes: ${radar.geophysics.quakeCount24h}`,
    nativeSummaryBlock,
    liveHeadlineHints
      ? `Recent RSS Dispatches Already On Radar:\n${liveHeadlineHints}`
      : '',
    '',
    `Run real-time Google Search queries for current Brent crude, WTI crude, Henry Hub natural gas, and European TTF gas price volatility AND the latest geopolitical news headlines${focusRegion !== 'Global' ? ` with special depth on ${focusRegion}` : ''}. Provide 4 energyBenchmarks, 5 correlatedHeadlines ranked by volatilityImpactScore descending, and all 4 regionalRiskBreakdown entries.`,
  ]
    .filter(Boolean)
    .join('\n');

  try {
    const response = await generateWithRetry(() =>
      ai.models.generateContent({
        model: MODEL_NAME,
        contents: userPrompt,
        config: {
          systemInstruction,
          tools: [{ googleSearch: {} }],
          thinkingConfig: { thinkingLevel: ThinkingLevel.LOW },
        },
      })
    );

    const text = response.text ?? '';
    const parsed = extractJsonObject(text);

    // Extract Google Search grounding sources and search queries
    const groundingMeta = response.candidates?.[0]?.groundingMetadata;
    const rawChunks = groundingMeta?.groundingChunks ?? [];
    const seenUris = new Set<string>();
    const groundingSources: GroundingSourceLink[] = [];

    for (const chunk of rawChunks) {
      const uri = isSafeHttpUrl(chunk?.web?.uri);
      if (uri && !seenUris.has(uri)) {
        seenUris.add(uri);
        groundingSources.push({
          uri,
          title:
            typeof chunk?.web?.title === 'string' && chunk.web.title.trim()
              ? chunk.web.title.trim()
              : new URL(uri).hostname.replace(/^www\./, ''),
        });
      }
    }

    const searchQueries = Array.isArray(groundingMeta?.webSearchQueries)
      ? groundingMeta.webSearchQueries
          .filter((q): q is string => typeof q === 'string' && q.trim().length > 0)
          .slice(0, 8)
      : [];

    const overallScore = Math.round(
      clamp(Number(parsed.overallScore ?? 50), 0, 100)
    );
    const volatilityCorrelationR = Number(
      clamp(Number(parsed.volatilityCorrelationR ?? 0.5), -1, 1).toFixed(2)
    );

    const energyBenchmarks: EnergyBenchmarkVolatility[] = Array.isArray(
      parsed.energyBenchmarks
    )
      ? parsed.energyBenchmarks.slice(0, 6).map((item) => {
          const rec = (item ?? {}) as Record<string, unknown>;
          return {
            benchmark: String(rec.benchmark ?? 'Energy Benchmark').slice(0, 48),
            priceReadout: String(rec.priceReadout ?? 'Live Quote N/A').slice(0, 32),
            changePct: String(rec.changePct ?? '0.0%').slice(0, 20),
            volatilityLevel: normalizeVolatilityLevel(rec.volatilityLevel),
            volatilityDriver: String(
              rec.volatilityDriver ?? 'Monitoring intraday supply-demand balance.'
            ).slice(0, 200),
          };
        })
      : [];

    const correlatedHeadlines: GroundedRiskHeadline[] = Array.isArray(
      parsed.correlatedHeadlines
    )
      ? parsed.correlatedHeadlines.slice(0, 6).map((item, idx) => {
          const rec = (item ?? {}) as Record<string, unknown>;
          const commodities = Array.isArray(rec.affectedCommodities)
            ? rec.affectedCommodities
                .map((c) => String(c).trim())
                .filter(Boolean)
                .slice(0, 4)
            : ['Crude Oil'];
          return {
            id: `grh-${Date.now()}-${idx}`,
            headline: String(rec.headline ?? 'Geopolitical energy development').slice(
              0,
              220
            ),
            publisher: String(rec.publisher ?? 'Verified Wire').slice(0, 64),
            region: String(rec.region ?? focusRegion).slice(0, 36),
            affectedCommodities: commodities,
            volatilityImpactScore: Math.round(
              clamp(Number(rec.volatilityImpactScore ?? 55), 0, 100)
            ),
            priceDirection: normalizePriceDirection(rec.priceDirection),
            correlationMechanism: String(
              rec.correlationMechanism ??
                'Direct transmission to energy futures risk premium.'
            ).slice(0, 320),
            sourceUrl: isSafeHttpUrl(rec.sourceUrl),
          };
        })
      : [];

    correlatedHeadlines.sort(
      (a, b) => b.volatilityImpactScore - a.volatilityImpactScore
    );

    const regionalRiskBreakdown: RegionalRiskItem[] = Array.isArray(
      parsed.regionalRiskBreakdown
    )
      ? parsed.regionalRiskBreakdown.slice(0, 6).map((item) => {
          const rec = (item ?? {}) as Record<string, unknown>;
          return {
            region: String(rec.region ?? 'Global').slice(0, 36),
            score: Math.round(clamp(Number(rec.score ?? 50), 0, 100)),
            driver: String(rec.driver ?? 'Active energy corridor monitoring.').slice(
              0,
              140
            ),
          };
        })
      : [];

    const result: GeopoliticalRiskAnalysis = {
      overallScore,
      riskTier: deriveRiskTier(overallScore),
      volatilityCorrelationR,
      correlationLabel: String(
        parsed.correlationLabel ?? 'Geopolitical-Energy Volatility Coupling'
      ).slice(0, 80),
      executiveSummary: String(
        parsed.executiveSummary ??
          'Live search-grounded assessment correlating global energy benchmark volatility with breaking geopolitical headlines.'
      ).slice(0, 600),
      energyBenchmarks,
      correlatedHeadlines,
      regionalRiskBreakdown,
      groundingSources,
      searchQueries,
      focusRegion,
      model: MODEL_NAME,
      generatedAt: nowIso,
      cached: false,
    };

    analysisCache.set(focusRegion, {
      data: result,
      expiresAt: Date.now() + CACHE_TTL_MS,
    });

    return result;
  } catch (err) {
    throw classifyGeminiError(err);
  }
}
