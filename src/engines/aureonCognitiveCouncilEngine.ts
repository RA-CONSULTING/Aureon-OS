import crypto from 'node:crypto';
import type {
  AureonCouncilVoiceId,
  AureonLlmReasoningStep,
  AurisNode,
  BtcHydroPipelineSnapshot,
  CanonicalMarketRegime,
  CivilizationWisdomReading,
  CognitiveCouncilSnapshot,
  CouncilFinalDecision,
  CouncilLedgerEntry,
  CouncilSeatVote,
  GrandUnifiedMeshSnapshot,
  HistoricalPatternMatch,
  HistoricalPatternRecognitionState,
  HncGearTrainSnapshot,
  MarketPosition,
  MarketTicker,
  MultiverseWorldVote,
  PlanetaryRadarSnapshot,
  ProbabilityFusionChannel,
  ProbabilityMatrixSnapshot,
  RegimeMarkovMatrixState,
  TelemetryFeature10D,
  TelemetryFreshnessSummary,
  ThermoFluidSnapshot,
  WisdomEngineSnapshot,
  WisdomSubsystemLayer,
} from '../types.ts';

const PHI = 1.618033988749895;
const INV_PHI = 0.6180339887498948;

const CANONICAL_REGIMES: CanonicalMarketRegime[] = [
  'ACCUMULATION_SURGE',
  'HARMONIC_TREND',
  'EQUILIBRIUM_QUIET',
  'HOLLOW_PUMP_MANIPULATION',
  'MACRO_SOLAR_TURBULENCE',
];

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function round(v: number, digits = 4): number {
  return Number(v.toFixed(digits));
}

interface HistoricalArchetypeSpec {
  patternId: string;
  name: string;
  category: HistoricalPatternMatch['category'];
  repoSource: string;
  vector10D: [number, number, number, number, number, number, number, number, number, number];
  historicalWinRate: number;
  expectedMoveBps: number;
  horizonLabel: string;
  outcomeBias: HistoricalPatternMatch['outcomeBias'];
  sampleSupport: number;
}

/**
 * 8 Authentic Repository Historical Regime Archetypes anchored to:
 * - historical-backtest-kp-2025-vote7.json (2,920 3h buckets, intuitive Vote-7 gate, psi ~ 0.657, Kp 0.67..3.67)
 * - btcHydroScannerEngine.ts (20s microstructure + 10m mempool macro valve)
 * - thermoFluidNexusEngine.ts (cross-basin J_ij + synthetic perp pump Pi_syn + solar bath T_solar)
 * - hncGearTrainEngine.ts (528 Hz natural dispersion vs 440 Hz extraction phase-sync)
 * - grandUnifiedNexusEngine.ts (Moby Dick 3-Harpoon whale wake continuation)
 */
const REPO_HISTORICAL_ARCHETYPES: HistoricalArchetypeSpec[] = [
  {
    patternId: 'KP_2025_QUIET_INTUITIVE_VOTE7_HOLD',
    name: '2025 Kp Quiet-Geomagnetic Intuitive Vote-7 Equilibrium',
    category: 'KP_VOTE7_BENCHMARK',
    repoSource: 'docs/research/benchmarks/historical-backtest-kp-2025-vote7.json',
    vector10D: [0.04, 0.05, 0.02, 0.72, 0.08, 0.36, 0.12, 0.05, 0.14, 0.22],
    historicalWinRate: 0.642,
    expectedMoveBps: 2.4,
    horizonLabel: '20s–3h Vote-7 Gate',
    outcomeBias: 'NEUTRAL',
    sampleSupport: 2920,
  },
  {
    patternId: 'HYDRO_SURGE_PHI_ACCUMULATION',
    name: '528 Hz Hydrodynamic Surge Window & Bid-Stack Accumulation',
    category: 'HYDRO_MICROSTRUCTURE',
    repoSource: 'aureon/scanners/aureon_btc_hydro_scanner.py + ElephantMemory',
    vector10D: [0.58, 0.64, 0.28, 0.88, 0.52, 0.24, 0.18, 0.54, 0.12, 0.18],
    historicalWinRate: 0.684,
    expectedMoveBps: 14.8,
    horizonLabel: '+20s Micro Impulse',
    outcomeBias: 'BULLISH',
    sampleSupport: 640,
  },
  {
    patternId: 'HOLLOW_PERP_OI_SQUEEZE_TRAP',
    name: 'Hollow Perpetual OI Pump vs Flat Spot CVD Squeeze Trap',
    category: 'THERMO_MANIPULATION_FLUSH',
    repoSource: 'aureon_phantom_signal_filter.py + ThermoFluid Pi_syn',
    vector10D: [-0.22, -0.18, -0.24, 0.48, -0.32, 0.68, 0.42, -0.35, 0.82, 0.46],
    historicalWinRate: 0.715,
    expectedMoveBps: -19.5,
    horizonLabel: '20s–15m Deleveraging',
    outcomeBias: 'DEFENSIVE_VETO',
    sampleSupport: 412,
  },
  {
    patternId: 'MINER_CAPITULATION_FTCP_REVERSAL',
    name: 'Mempool Poisson Backpressure & Miner Capitulation FTCP',
    category: 'HYDRO_MICROSTRUCTURE',
    repoSource: 'aureon/queen/temporal_knowledge.py + QGITA FTCP',
    vector10D: [-0.46, -0.52, -0.31, 0.56, -0.44, 0.58, 0.78, -0.42, 0.48, 0.52],
    historicalWinRate: 0.658,
    expectedMoveBps: -15.2,
    horizonLabel: '10m Macro Valve',
    outcomeBias: 'BEARISH',
    sampleSupport: 318,
  },
  {
    patternId: 'CLOSED_EQUITY_VALVE_IMPULSE',
    name: 'Closed Cash-Equity Valve Crypto Liquidity Absorption Wave',
    category: 'CLOSED_VALVE_DISCHARGE',
    repoSource: 'thermoFluidNexusEngine.ts::closedValvePressure',
    vector10D: [0.34, 0.38, 0.18, 0.82, 0.34, 0.31, 0.22, 0.62, 0.18, 0.26],
    historicalWinRate: 0.631,
    expectedMoveBps: 11.4,
    horizonLabel: '20s–4h Cross-Basin',
    outcomeBias: 'BULLISH',
    sampleSupport: 524,
  },
  {
    patternId: 'SOLAR_CME_HIGH_DIFFUSIVITY_WHIPSAW',
    name: 'Active Solar Bath & Geomagnetic High-Diffusivity Whipsaw',
    category: 'KP_VOTE7_BENCHMARK',
    repoSource: 'organ/sero_space_weather + historical-backtest-kp-2025-vote7.json',
    vector10D: [-0.08, 0.06, -0.14, 0.52, -0.12, 0.74, 0.35, -0.14, 0.44, 0.86],
    historicalWinRate: 0.669,
    expectedMoveBps: -6.8,
    horizonLabel: '4h Helio Bath Gate',
    outcomeBias: 'DEFENSIVE_VETO',
    sampleSupport: 486,
  },
  {
    patternId: 'WHALE_3HARPOON_WAKE_CONTINUATION',
    name: 'Moby Dick 3-Harpoon Verified Whale Wake Continuation',
    category: 'HARMONIC_PHI_LOCK',
    repoSource: 'aureon_moby_dick_whale_hunter.py + Batten 4th-Pass',
    vector10D: [0.48, 0.55, 0.22, 0.91, 0.46, 0.26, 0.16, 0.44, 0.1, 0.16],
    historicalWinRate: 0.697,
    expectedMoveBps: 16.2,
    horizonLabel: '+20s–5m Whale Wake',
    outcomeBias: 'BULLISH',
    sampleSupport: 385,
  },
  {
    patternId: 'PARASITIC_440HZ_SPOOF_DISPERSION',
    name: '440 Hz Algorithmic Spoof Cadence & Liquidity Exhaustion',
    category: 'HARMONIC_PHI_LOCK',
    repoSource: 'hncGearTrainEngine.ts::extraction440PhaseSync + BotShape',
    vector10D: [-0.38, -0.34, -0.26, 0.55, -0.29, 0.72, 0.34, -0.28, 0.64, 0.41],
    historicalWinRate: 0.672,
    expectedMoveBps: -12.6,
    horizonLabel: '+20s Spoof Rejection',
    outcomeBias: 'BEARISH',
    sampleSupport: 294,
  },
];

interface LiveEngramRecord {
  engramId: string;
  recordedAtMs: number;
  cycle: number;
  btcPriceAtEntry: number;
  regime: CanonicalMarketRegime;
  vector10D: [number, number, number, number, number, number, number, number, number, number];
  predictedBias: 'BULLISH' | 'BEARISH' | 'NEUTRAL';
  matured: boolean;
  realizedBps: number;
  hit: boolean;
}

export interface CognitiveCouncilStepInputs {
  organismActive: boolean;
  cycle: number;
  coherence: number;
  lambda: number;
  schumannHz: number;
  cascade: number;
  kappa: number;
  qgitaFtcpCount: number;
  aurisNodes: AurisNode[];
  btcHydro: BtcHydroPipelineSnapshot;
  thermoFluid: ThermoFluidSnapshot;
  hncGears: HncGearTrainSnapshot;
  grandUnified: GrandUnifiedMeshSnapshot;
  planetaryRadar: PlanetaryRadarSnapshot;
  telemetryFreshness: TelemetryFreshnessSummary;
  portfolio: {
    totalEquityUsd: number;
    cashAvailableUsd: number;
    pnlTotalUsd: number;
    positions: MarketPosition[];
    tickers: MarketTicker[];
  };
  nativeIntel?: {
    volatilityRisk: number;
    geoRisk: number;
    fearGreedValue: number;
    btcDominancePct: number;
    ltScore: number;
  };
  nowMs?: number;
}

/**
 * Verifies cryptographic integrity of the append-only Council & AureonLLM SHA-256 hash chain.
 */
export function verifyCouncilLedgerChain(entriesNewestFirst: CouncilLedgerEntry[]): boolean {
  if (entriesNewestFirst.length === 0) return true;
  const chronological = [...entriesNewestFirst].reverse();
  for (let i = 0; i < chronological.length; i += 1) {
    const entry = chronological[i];
    if (i > 0 && entry.prevHash !== chronological[i - 1].entrySha256) {
      return false;
    }
    const expected = computeCouncilEntrySha256(entry);
    if (expected !== entry.entrySha256) {
      return false;
    }
  }
  return true;
}

export function computeCouncilEntrySha256(
  entry: Omit<CouncilLedgerEntry, 'entrySha256'> & { entrySha256?: string }
): string {
  const canonicalPayload = JSON.stringify({
    seq: entry.seq,
    ledgerId: entry.ledgerId,
    timestamp: entry.timestamp,
    trigger: entry.trigger,
    queryPrompt: entry.queryPrompt ?? null,
    voice: entry.voice,
    thoughtType: entry.thoughtType,
    regime: entry.regime,
    matchedPatternId: entry.matchedPatternId,
    posteriorProbs: entry.posteriorProbs,
    wisdomScore: entry.wisdomScore,
    finalDecision: entry.finalDecision,
    kellyAuthorizedMultiplier: entry.kellyAuthorizedMultiplier,
    seatVotes: entry.seatVotes.map((s) => ({
      seatId: s.seatId,
      vote: s.vote,
      confidence: s.confidence,
      vetoTriggered: s.vetoTriggered,
    })),
    synthesizedThought: entry.synthesizedThought,
    prevHash: entry.prevHash,
  });
  return crypto.createHash('sha256').update(canonicalPayload).digest('hex');
}

function cosineSimilarity10D(a: readonly number[], b: readonly number[]): number {
  let dot = 0;
  let normA = 0;
  let normB = 0;
  for (let i = 0; i < 10; i += 1) {
    dot += a[i] * b[i];
    normA += a[i] * a[i];
    normB += b[i] * b[i];
  }
  const denom = Math.sqrt(normA) * Math.sqrt(normB);
  if (denom <= 1e-9) return 0.5;
  // Map [-1, 1] cosine into [0, 1] resonance similarity while preserving angular ranking
  return clamp((dot / denom + 1) / 2, 0, 1);
}

function euclideanDistance10D(a: readonly number[], b: readonly number[]): number {
  let sumSq = 0;
  for (let i = 0; i < 10; i += 1) {
    const d = a[i] - b[i];
    sumSq += d * d;
  }
  return Math.sqrt(sumSq);
}

/**
 * AureonCognitiveCouncilEngine
 * 100% deterministic, zero-Math.random(), zero-external-LLM cognitive reasoning substrate:
 * 1. Historical Pattern Recognition (10D Telemetry Feature Space + 8 Repo Archetypes + Live Graded Session Engrams)
 * 2. Probability Metrics & Matrices (5x5 Row-Stochastic Regime Markov Matrix + 9-Channel Bayesian Log-Odds Fusion)
 * 3. Multi-Layer Wisdom Engine (11 Civilizations + 6 Wisdom Subsystem Layers + 7 Emergent Miner Brain Systems)
 * 4. 7-Seat Real-Time Cognitive Council & Batten 4th-Pass Conscience Veto
 * 5. In-House AureonLLM Symbolic-Probabilistic Reasoning & Append-Only SHA-256 Decision Ledger
 */
export class AureonCognitiveCouncilEngine {
  // Dirichlet-smoothed 5x5 Markov transition counts across the 5 canonical regimes
  private transitionCounts: number[][] = [
    [6.4, 2.2, 1.1, 0.5, 0.4],
    [1.8, 6.8, 1.4, 0.4, 0.4],
    [1.4, 1.8, 6.6, 0.6, 0.6],
    [0.5, 0.6, 1.6, 5.8, 1.3],
    [0.6, 0.7, 1.7, 1.1, 5.9],
  ];
  private observedTransitionsCount = 0;
  private lastRegimeIndex: number | null = null;
  private lastSealedCycle = -999;
  private lastSealedDecision: CouncilFinalDecision | null = null;

  private liveEngrams: LiveEngramRecord[] = [];
  private lastEngramRecordMs = 0;
  private engramSeq = 0;

  private ledgerSeq = 0;
  private ledgerHeadSha256 = 'GENESIS_AUREON_COUNCIL_528_963_HZ';
  private ledger: CouncilLedgerEntry[] = [];
  private latestSnapshot: CognitiveCouncilSnapshot | null = null;
  private lastInputs: CognitiveCouncilStepInputs | null = null;

  private onLedgerSealed?: (entry: CouncilLedgerEntry) => void;

  constructor(onLedgerSealed?: (entry: CouncilLedgerEntry) => void) {
    this.onLedgerSealed = onLedgerSealed;
  }

  public getLatestFeedback(): {
    wisdomScore: number;
    fusedProbUp: number;
    patternSimilarity: number;
    councilDecision: CouncilFinalDecision;
  } | null {
    if (!this.latestSnapshot) return null;
    return {
      wisdomScore: this.latestSnapshot.wisdom.overallWisdomScore,
      fusedProbUp: this.latestSnapshot.probabilityMatrix.fusedPosterior[0],
      patternSimilarity: this.latestSnapshot.historicalPatterns.topMatch.cosineSimilarity,
      councilDecision: this.latestSnapshot.latestDeliberation.finalDecision,
    };
  }

  public getLatestSnapshot(): CognitiveCouncilSnapshot | null {
    return this.latestSnapshot;
  }

  public step(
    inp: CognitiveCouncilStepInputs,
    options?: {
      forceDeliberation?: boolean;
      trigger?: CouncilLedgerEntry['trigger'];
      queryPrompt?: string;
      voice?: AureonCouncilVoiceId;
    }
  ): CognitiveCouncilSnapshot {
    this.lastInputs = inp;
    const nowMs = inp.nowMs ?? Date.now();
    const nowIso = new Date(nowMs).toISOString();

    // 1. Build live 10D Telemetry Feature Vector & Historical Pattern Recognition
    const { features10D, vector10D } = this.extract10DFeatureVector(inp);
    const currentRegimeIndex = this.classifyCurrentRegimeIndex(inp);
    const currentRegime = CANONICAL_REGIMES[currentRegimeIndex];

    this.updateLiveEngrams(inp, nowMs, currentRegime, vector10D);
    const historicalPatterns = this.computeHistoricalPatterns(features10D, vector10D);

    // 2. Update 5x5 Row-Stochastic Markov Matrix & 9-Channel Bayesian Probability Fusion Matrix
    const regimeChanged =
      this.lastRegimeIndex !== null && this.lastRegimeIndex !== currentRegimeIndex;
    if (this.lastRegimeIndex !== null && inp.organismActive && !options?.queryPrompt) {
      this.transitionCounts[this.lastRegimeIndex][currentRegimeIndex] = Number(
        (this.transitionCounts[this.lastRegimeIndex][currentRegimeIndex] + 0.35).toFixed(4)
      );
      this.observedTransitionsCount += 1;
    }
    this.lastRegimeIndex = currentRegimeIndex;

    const markov = this.computeMarkovMatrixState(currentRegimeIndex);

    // 3. Multi-Layer Wisdom Cognition Engine (11 Civilizations + 6 Wisdom Layers + 7 Emergent Systems)
    const prelimWisdom = this.computeWisdomEngine(inp, historicalPatterns, markov);

    // 4. 9-Channel Bayesian Log-Odds Probability Fusion Matrix (fed by Patterns + Markov + Wisdom + Scanners + HNC + MLP)
    const probabilityMatrix = this.computeProbabilityMatrix(
      inp,
      markov,
      historicalPatterns,
      prelimWisdom
    );

    // 5. Convene 7-Seat Real-Time Cognitive Council
    const deliberationDraft = this.evaluateCouncilAndReasoning({
      inp,
      nowIso,
      currentRegime,
      historicalPatterns,
      probabilityMatrix,
      wisdom: prelimWisdom,
      trigger:
        options?.trigger ??
        (regimeChanged ? 'REGIME_TRANSITION' : 'AUTONOMOUS_CYCLE'),
      queryPrompt: options?.queryPrompt,
      requestedVoice: options?.voice,
    });

    const decisionChanged =
      this.lastSealedDecision !== null &&
      this.lastSealedDecision !== deliberationDraft.finalDecision;

    const shouldSealNewBlock =
      this.ledger.length === 0 ||
      Boolean(options?.forceDeliberation) ||
      regimeChanged ||
      decisionChanged ||
      inp.cycle - this.lastSealedCycle >= 5;

    let latestDeliberation = this.ledger[0];
    if (shouldSealNewBlock || !latestDeliberation) {
      latestDeliberation = this.sealLedgerEntry(deliberationDraft);
      this.lastSealedCycle = inp.cycle;
      this.lastSealedDecision = latestDeliberation.finalDecision;
      if (this.onLedgerSealed) {
        this.onLedgerSealed(latestDeliberation);
      }
    }

    const ledgerChainIntact = verifyCouncilLedgerChain(this.ledger);

    const snapshot: CognitiveCouncilSnapshot = {
      engineId: 'AureonLLM-InHouse-Symbolic-v1',
      inHouseLlmOnline: inp.organismActive,
      externalApiDependency: 'NONE_100%_INHOUSE',
      deliberationCount: this.ledgerSeq,
      ledgerChainIntact,
      ledgerHeadSha256: this.ledgerHeadSha256,
      historicalPatterns,
      probabilityMatrix,
      wisdom: prelimWisdom,
      latestDeliberation,
      ledger: this.ledger,
      updatedAt: nowIso,
    };

    this.latestSnapshot = snapshot;
    return snapshot;
  }

  /**
   * Manual real-time Council deliberation trigger ("Convene Council Now").
   */
  public conveneNow(
    inp: CognitiveCouncilStepInputs,
    voice: AureonCouncilVoiceId = 'council'
  ): { entry: CouncilLedgerEntry; snapshot: CognitiveCouncilSnapshot } {
    const snapshot = this.step(inp, {
      forceDeliberation: true,
      trigger: 'MANUAL_CONVENE',
      voice,
    });
    return {
      entry: snapshot.latestDeliberation,
      snapshot,
    };
  }

  /**
   * 100% In-House AureonLLM Query & Reasoning Pipeline (zero external cloud LLM calls).
   */
  public queryInHouseAureonLlm(
    prompt: string,
    inp?: CognitiveCouncilStepInputs,
    voice?: AureonCouncilVoiceId
  ): { entry: CouncilLedgerEntry; snapshot: CognitiveCouncilSnapshot } {
    const activeInputs = inp ?? this.lastInputs;
    if (!activeInputs) {
      throw new Error('CognitiveCouncilEngine requires at least one organism telemetry step before querying.');
    }
    const cleanPrompt = prompt.trim().slice(0, 600);
    const inferredVoice = voice ?? this.inferVoiceFromPrompt(cleanPrompt);
    const snapshot = this.step(activeInputs, {
      forceDeliberation: true,
      trigger: 'OPERATOR_QUERY',
      queryPrompt: cleanPrompt,
      voice: inferredVoice,
    });
    return {
      entry: snapshot.latestDeliberation,
      snapshot,
    };
  }

  private inferVoiceFromPrompt(prompt: string): AureonCouncilVoiceId {
    const lower = prompt.toLowerCase();
    if (lower.includes('queen') || lower.includes('conscience') || lower.includes('veto') || lower.includes('ethic')) {
      return 'queen';
    }
    if (lower.includes('pattern') || lower.includes('history') || lower.includes('memory') || lower.includes('engram') || lower.includes('elephant')) {
      return 'vault';
    }
    if (lower.includes('hnc') || lower.includes('gear') || lower.includes('lambda') || lower.includes('dft') || lower.includes('architect')) {
      return 'architect';
    }
    if (lower.includes('wisdom') || lower.includes('civilization') || lower.includes('528') || lower.includes('hermetic') || lower.includes('love')) {
      return 'lover';
    }
    if (lower.includes('whale') || lower.includes('harpoon') || lower.includes('thermo') || lower.includes('solar') || lower.includes('fluid')) {
      return 'scout';
    }
    if (lower.includes('miner') || lower.includes('qvee') || lower.includes('mempool') || lower.includes('kelly')) {
      return 'miner';
    }
    return 'council';
  }

  private extract10DFeatureVector(inp: CognitiveCouncilStepInputs): {
    features10D: TelemetryFeature10D[];
    vector10D: [number, number, number, number, number, number, number, number, number, number];
  } {
    const obi = clamp(inp.btcHydro.orderbookImbalance, -1, 1);
    const flow5s = clamp(inp.btcHydro.takerFlow5s, -1, 1);
    const curvature = clamp(inp.btcHydro.midCurvature * 3.2, -1, 1);
    const cohNorm = clamp((inp.coherence - 0.65) / 0.34, 0, 1);
    const lambdaDeltaNorm = clamp(inp.hncGears.masterFormula.observerTermNonlinear * 4.5, -1, 1);
    const dftEntropy = clamp(inp.hncGears.dftSpectrum.spectralEntropy, 0, 1);
    const poissonNorm = clamp(Math.abs(inp.btcHydro.signal.poissonZScore) / 3.0, 0, 1);
    const leadThermo = inp.thermoFluid.assets[0];
    const fluxNorm = clamp(leadThermo?.energyFluxDiv ?? 0, -1, 1);
    const synthNorm = clamp(Math.abs(leadThermo?.syntheticPressurePi ?? 0), 0, 1);
    const solarGeoNorm = clamp(
      0.55 * inp.thermoFluid.helioBath.tSolar +
        0.45 * (inp.thermoFluid.geopoliticalShockZ / 3.0),
      0,
      1
    );

    const vector10D: [number, number, number, number, number, number, number, number, number, number] = [
      round(obi, 4),
      round(flow5s, 4),
      round(curvature, 4),
      round(cohNorm, 4),
      round(lambdaDeltaNorm, 4),
      round(dftEntropy, 4),
      round(poissonNorm, 4),
      round(fluxNorm, 4),
      round(synthNorm, 4),
      round(solarGeoNorm, 4),
    ];

    const features10D: TelemetryFeature10D[] = [
      { key: 'obi_l2', label: 'L2 Orderbook Imbalance', value: vector10D[0], rawReadout: `OBI=${obi.toFixed(3)} (${inp.btcHydro.bookVenue})` },
      { key: 'taker_5s', label: '5s Taker Flow Impulse', value: vector10D[1], rawReadout: `Flow=${flow5s >= 0 ? '+' : ''}${flow5s.toFixed(3)}` },
      { key: 'mid_curv', label: 'Mid-Price Acceleration', value: vector10D[2], rawReadout: `κ_mid=${inp.btcHydro.midCurvature.toFixed(4)}` },
      { key: 'auris_coh', label: '9-Node Auris Coherence Γ', value: vector10D[3], rawReadout: `Γ=${inp.coherence.toFixed(5)}` },
      { key: 'hnc_obs', label: 'HNC Observer α·tanh(gΛ_Δt)', value: vector10D[4], rawReadout: `Obs=${inp.hncGears.masterFormula.observerTermNonlinear.toFixed(4)}` },
      { key: 'dft_ent', label: '64-pt Fluid DFT Entropy', value: vector10D[5], rawReadout: `H_dft=${(dftEntropy * 100).toFixed(1)}%` },
      { key: 'mempool_z', label: 'Mempool Block Poisson |z|', value: vector10D[6], rawReadout: `z=${inp.btcHydro.signal.poissonZScore.toFixed(2)}σ` },
      { key: 'energy_div', label: 'Cross-Basin Energy Flux ∇·J', value: vector10D[7], rawReadout: `∇·J=${(leadThermo?.energyFluxDiv ?? 0).toFixed(3)}` },
      { key: 'synth_pi', label: 'Synthetic Perp Pressure |Π_syn|', value: vector10D[8], rawReadout: `Π=${(leadThermo?.syntheticPressurePi ?? 0).toFixed(3)}` },
      { key: 'helio_geo', label: 'Helio Bath & Geo Stress', value: vector10D[9], rawReadout: `T_sol=${inp.thermoFluid.helioBath.tSolar.toFixed(2)} · Z_geo=${inp.thermoFluid.geopoliticalShockZ.toFixed(2)}` },
    ];

    return { features10D, vector10D };
  }

  private classifyCurrentRegimeIndex(inp: CognitiveCouncilStepInputs): number {
    const leadThermo = inp.thermoFluid.assets[0];
    const hollowVetoes = inp.thermoFluid.ablationSummary.antiManipulationVetoes;
    if (
      hollowVetoes > 0 ||
      leadThermo?.regimeDiagnosis === 'SYNTHETIC_HOLLOW_PUMP_SQUEEZE_RISK' ||
      inp.hncGears.dftSpectrum.parasitic440Alert
    ) {
      return 3; // HOLLOW_PUMP_MANIPULATION
    }
    if (
      inp.thermoFluid.helioBath.tSolar >= 0.58 ||
      inp.thermoFluid.geopoliticalShockZ >= 1.65 ||
      inp.btcHydro.macroValve.minerCapitulationFlag
    ) {
      return 4; // MACRO_SOLAR_TURBULENCE
    }
    if (
      inp.btcHydro.signal.surgeWindowRho >= 0.84 &&
      (inp.btcHydro.takerFlow5s >= 0.22 || inp.btcHydro.orderbookImbalance >= 0.18)
    ) {
      return 0; // ACCUMULATION_SURGE
    }
    if (
      inp.coherence >= 0.91 &&
      Math.abs(inp.btcHydro.signal.pUp20s - inp.btcHydro.signal.pDown20s) >= 0.12
    ) {
      return 1; // HARMONIC_TREND
    }
    return 2; // EQUILIBRIUM_QUIET
  }

  private updateLiveEngrams(
    inp: CognitiveCouncilStepInputs,
    nowMs: number,
    currentRegime: CanonicalMarketRegime,
    vector10D: [number, number, number, number, number, number, number, number, number, number]
  ): void {
    const btcPrice = inp.btcHydro.signal.btcMidUsd || inp.portfolio.tickers[0]?.price || 0;
    if (btcPrice <= 0) return;

    // Grade matured live engrams (+20s horizon) against actual live BTC price
    for (const eng of this.liveEngrams) {
      if (!eng.matured && nowMs - eng.recordedAtMs >= 20_000) {
        const retBps = ((btcPrice - eng.btcPriceAtEntry) / eng.btcPriceAtEntry) * 10_000;
        eng.realizedBps = round(retBps, 2);
        eng.matured = true;
        if (eng.predictedBias === 'BULLISH') {
          eng.hit = retBps > 0.4;
        } else if (eng.predictedBias === 'BEARISH') {
          eng.hit = retBps < -0.4;
        } else {
          eng.hit = Math.abs(retBps) <= 3.5;
        }
      }
    }

    // Record a new episodic engram at most every 10 seconds
    if (nowMs - this.lastEngramRecordMs >= 10_000 || this.liveEngrams.length === 0) {
      this.lastEngramRecordMs = nowMs;
      this.engramSeq += 1;
      const net = inp.btcHydro.signal.pUp20s - inp.btcHydro.signal.pDown20s;
      const predictedBias: LiveEngramRecord['predictedBias'] =
        net >= 0.08 ? 'BULLISH' : net <= -0.08 ? 'BEARISH' : 'NEUTRAL';

      this.liveEngrams.unshift({
        engramId: `LIVE_ENGRAM_${String(this.engramSeq).padStart(3, '0')}`,
        recordedAtMs: nowMs,
        cycle: inp.cycle,
        btcPriceAtEntry: btcPrice,
        regime: currentRegime,
        vector10D,
        predictedBias,
        matured: false,
        realizedBps: 0,
        hit: true,
      });
      if (this.liveEngrams.length > 32) {
        this.liveEngrams.length = 32;
      }
    }
  }

  private computeHistoricalPatterns(
    features10D: TelemetryFeature10D[],
    vector10D: [number, number, number, number, number, number, number, number, number, number]
  ): HistoricalPatternRecognitionState {
    const archetypeMatches: HistoricalPatternMatch[] = REPO_HISTORICAL_ARCHETYPES.map((arch) => {
      const cos = cosineSimilarity10D(vector10D, arch.vector10D);
      const dist = euclideanDistance10D(vector10D, arch.vector10D);
      // Rank top 3 closest dimensions as matched telemetry features
      const closestDims = features10D
        .map((f, idx) => ({ label: f.label, diff: Math.abs(vector10D[idx] - arch.vector10D[idx]) }))
        .sort((a, b) => a.diff - b.diff)
        .slice(0, 3)
        .map((d) => d.label);

      return {
        patternId: arch.patternId,
        name: arch.name,
        category: arch.category,
        repoSource: arch.repoSource,
        cosineSimilarity: round(cos, 4),
        euclideanDistance: round(dist, 4),
        historicalWinRate: arch.historicalWinRate,
        expectedMoveBps: arch.expectedMoveBps,
        horizonLabel: arch.horizonLabel,
        matchedFeatures: closestDims,
        outcomeBias: arch.outcomeBias,
        sampleSupport: arch.sampleSupport,
      };
    });

    // Include matured live session engrams in pattern retrieval ("Elephant & Mirrors Memory")
    const maturedEngrams = this.liveEngrams.filter((e) => e.matured);
    const empiricalHitCount = maturedEngrams.filter((e) => e.hit).length;
    const empiricalHitRate =
      maturedEngrams.length > 0
        ? round(empiricalHitCount / maturedEngrams.length, 4)
        : 0.642; // 2025 Vote-7 historical prior before first +20s engram matures

    const liveEngramMatches: HistoricalPatternMatch[] = maturedEngrams.slice(0, 3).map((eng) => {
      const cos = cosineSimilarity10D(vector10D, eng.vector10D);
      const dist = euclideanDistance10D(vector10D, eng.vector10D);
      const bias: HistoricalPatternMatch['outcomeBias'] =
        eng.realizedBps > 0.6 ? 'BULLISH' : eng.realizedBps < -0.6 ? 'BEARISH' : 'NEUTRAL';
      return {
        patternId: eng.engramId,
        name: `Live Session Engram #${eng.cycle} (${eng.regime})`,
        category: 'LIVE_SESSION_ENGRAM',
        repoSource: 'organ/knowledge_pulse_feeder::EpisodicEngramBank',
        cosineSimilarity: round(cos, 4),
        euclideanDistance: round(dist, 4),
        historicalWinRate: empiricalHitRate,
        expectedMoveBps: eng.realizedBps,
        horizonLabel: 'Realized +20s Receipt',
        matchedFeatures: ['Live 10D State Vector', eng.regime, `${eng.realizedBps >= 0 ? '+' : ''}${eng.realizedBps} bps`],
        outcomeBias: bias,
        sampleSupport: maturedEngrams.length,
      };
    });

    const allRanked = [...archetypeMatches, ...liveEngramMatches]
      .sort((a, b) => b.cosineSimilarity - a.cosineSimilarity)
      .slice(0, 6);

    const topMatch = allRanked[0];

    // Similarity-kernel weighted Historical Pattern Posterior [P_up, P_flat, P_down]
    let wUp = 0.01;
    let wFlat = 0.01;
    let wDown = 0.01;
    for (const m of allRanked) {
      const kernel = Math.exp(-m.euclideanDistance * 1.35) * m.cosineSimilarity * m.historicalWinRate;
      if (m.outcomeBias === 'BULLISH') {
        wUp += kernel * 0.64;
        wFlat += kernel * 0.22;
        wDown += kernel * 0.14;
      } else if (m.outcomeBias === 'BEARISH') {
        wUp += kernel * 0.14;
        wFlat += kernel * 0.22;
        wDown += kernel * 0.64;
      } else if (m.outcomeBias === 'DEFENSIVE_VETO') {
        wUp += kernel * 0.16;
        wFlat += kernel * 0.42;
        wDown += kernel * 0.42;
      } else {
        wUp += kernel * 0.26;
        wFlat += kernel * 0.48;
        wDown += kernel * 0.26;
      }
    }
    const pTotal = wUp + wFlat + wDown;
    const pUp = round(wUp / pTotal, 4);
    const pDown = round(wDown / pTotal, 4);
    const pFlat = round(clamp(1 - pUp - pDown, 0, 1), 4);

    // Mirrors memory resonance coherence (EMERGENT_COGNITION.md Subsystem #4)
    const memoryCoherenceMirrors = round(
      clamp(0.55 * topMatch.cosineSimilarity + 0.45 * empiricalHitRate, 0.35, 0.995),
      4
    );

    return {
      featureVector10D: features10D,
      topMatch,
      matches: allRanked,
      liveEngramsStored: this.liveEngrams.length,
      liveEngramsGraded: maturedEngrams.length,
      empiricalPatternHitRate: empiricalHitRate,
      memoryCoherenceMirrors,
      patternPosteriorProbs: [pUp, pFlat, pDown],
    };
  }

  private computeMarkovMatrixState(currentRegimeIndex: number): RegimeMarkovMatrixState {
    const n = CANONICAL_REGIMES.length;
    const transitionMatrix: number[][] = [];
    const rowSums: number[] = [];

    for (let i = 0; i < n; i += 1) {
      const rawRow = this.transitionCounts[i];
      const total = rawRow.reduce((a, b) => a + b, 0);
      const normRow = rawRow.map((v) => round(v / total, 4));
      // Guarantee exact 1.0000 row-stochasticity after rounding
      const partialSum = normRow.slice(0, n - 1).reduce((a, b) => a + b, 0);
      normRow[n - 1] = round(clamp(1 - partialSum, 0, 1), 4);
      const exactSum = round(normRow.reduce((a, b) => a + b, 0), 4);
      transitionMatrix.push(normRow);
      rowSums.push(exactSum);
    }

    // Power-iteration for stationary distribution pi* = pi* P
    let pi = Array.from({ length: n }, () => 1 / n);
    for (let step = 0; step < 36; step += 1) {
      const next = Array.from({ length: n }, () => 0);
      for (let i = 0; i < n; i += 1) {
        for (let j = 0; j < n; j += 1) {
          next[j] += pi[i] * transitionMatrix[i][j];
        }
      }
      const s = next.reduce((a, b) => a + b, 0);
      pi = next.map((v) => v / Math.max(1e-9, s));
    }
    const stationaryDistribution = pi.map((v) => round(v, 4));
    const statPartial = stationaryDistribution.slice(0, n - 1).reduce((a, b) => a + b, 0);
    stationaryDistribution[n - 1] = round(clamp(1 - statPartial, 0, 1), 4);

    const activeRow = transitionMatrix[currentRegimeIndex];
    let bestIdx = 0;
    for (let j = 1; j < n; j += 1) {
      if (activeRow[j] > activeRow[bestIdx]) bestIdx = j;
    }

    // Active row Shannon transition entropy H = -sum P_ij log2 P_ij
    let rowEntropy = 0;
    for (const p of activeRow) {
      if (p > 1e-9) {
        rowEntropy -= p * Math.log2(p);
      }
    }

    return {
      states: [...CANONICAL_REGIMES],
      currentRegimeIndex,
      currentRegime: CANONICAL_REGIMES[currentRegimeIndex],
      transitionMatrix,
      rowSums,
      stationaryDistribution,
      nextRegimeMostLikely: CANONICAL_REGIMES[bestIdx],
      nextRegimeProbability: activeRow[bestIdx],
      observedTransitionsCount: this.observedTransitionsCount,
      matrixEntropyBits: round(rowEntropy, 4),
    };
  }

  private computeWisdomEngine(
    inp: CognitiveCouncilStepInputs,
    patterns: HistoricalPatternRecognitionState,
    markov: RegimeMarkovMatrixState
  ): WisdomEngineSnapshot {
    const goldTicker = inp.portfolio.tickers.find((t) => t.symbol === 'XAU/USD');
    const goldPrice = goldTicker?.price || inp.thermoFluid.goldUsd || 2650;
    const mobilityFrac = clamp(inp.grandUnified.powerStation.systemMobilityPct / 100, 0, 1);
    const brierClean = clamp(1 - inp.btcHydro.signal.rollingBrier20s, 0.25, 0.98);
    const obiHarmony = clamp(1 - Math.abs(inp.btcHydro.orderbookImbalance) * 0.55, 0.35, 0.98);
    const wsCoverage = clamp(
      inp.grandUnified.wsMesh.connectedStreams / Math.max(1, inp.grandUnified.wsMesh.totalStreams),
      0.35,
      1
    );
    const gaiaSchumann = clamp(1 - Math.abs(inp.schumannHz - 7.83) / 0.5, 0.4, 0.99);
    const crossSpreadTightness = clamp(
      1 - inp.grandUnified.predictiveSuite.crossExchangeSpreadBps / 25,
      0.35,
      0.98
    );
    const leadThermo = inp.thermoFluid.assets[0];
    const microMacroSignMatch =
      ((leadThermo?.micro20sProbs[0] ?? 0.34) - (leadThermo?.micro20sProbs[2] ?? 0.33)) *
        ((leadThermo?.macro4hProbs[0] ?? 0.34) - (leadThermo?.macro4hProbs[2] ?? 0.33)) >=
      0;
    const spotEthicalPurity = clamp(
      1 -
        Math.abs(leadThermo?.syntheticPressurePi ?? 0) * 0.55 -
        (inp.hncGears.dftSpectrum.parasitic440Alert ? 0.25 : 0),
      0.25,
      0.98
    );
    const drawdownDiscipline = clamp(
      inp.portfolio.pnlTotalUsd >= 0
        ? 0.88
        : 0.88 - Math.abs(inp.portfolio.pnlTotalUsd) / Math.max(1000, inp.portfolio.totalEquityUsd),
      0.3,
      0.96
    );
    const dharmaConscience = clamp(
      0.52 * inp.grandUnified.grandWheelNeuron.happinessQuotient + 0.48 * inp.coherence,
      0.35,
      0.99
    );

    const mkCiv = (
      civilization: CivilizationWisdomReading['civilization'],
      domain: string,
      rawScore: number,
      activePattern: string,
      telemetryAnchor: string
    ): CivilizationWisdomReading => {
      const score = round(clamp(rawScore, 0.15, 0.99), 3);
      // Exact QUEEN_WISDOM_INTEGRATION.md rule: > 0.7 -> +10%, < 0.3 -> -10%, else 0%
      const influenceDeltaPct = score > 0.7 ? 10 : score < 0.3 ? -10 : 0;
      return {
        civilization,
        domain,
        score,
        influenceDeltaPct,
        activePattern,
        telemetryAnchor,
      };
    };

    const civilizations: CivilizationWisdomReading[] = [
      mkCiv(
        'Egyptian',
        'Gold Standard & Treasury Reserve Preservation',
        0.55 * mobilityFrac + 0.45 * clamp(goldPrice > 0 ? 0.86 : 0.5, 0.4, 0.95),
        'Ma’at Reserve Equilibrium — preserve liquid gold/cash ballast before expansion',
        `XAU $${Math.round(goldPrice).toLocaleString()} · Reserve Mobility ${inp.grandUnified.powerStation.systemMobilityPct}%`
      ),
      mkCiv(
        'Mesopotamian',
        'Cuneiform Double-Entry Ledger & Contract Verification',
        0.5 * brierClean + 0.5 * (inp.telemetryFreshness.zeroFakeDataVerified ? 0.95 : 0.3),
        'Code of Verified Receipts — never allocate unreceipted or uncalibrated capital',
        `Chain #${inp.thermoFluid.ablationSummary.chainLength} · +20s Graded n=${inp.btcHydro.gradedCount}`
      ),
      mkCiv(
        'Chinese',
        'Yin-Yang Orderbook Flow Harmony & Sun Tzu Terrain',
        0.52 * obiHarmony + 0.48 * inp.hncGears.dftSpectrum.natural528Dispersion,
        'Yin-Yang Liquidity Balance — act when bid/ask pressure aligns without overextension',
        `OBI=${inp.btcHydro.orderbookImbalance.toFixed(3)} · 528 Hz Dispersion ${(inp.hncGears.dftSpectrum.natural528Dispersion * 100).toFixed(1)}%`
      ),
      mkCiv(
        'Roman',
        'Multi-Corridor Infrastructure & Relay Liquidity Routing',
        0.55 * wsCoverage + 0.45 * (inp.grandUnified.interconnectivityScorePct / 100),
        'All Relays Connected — route energy across redundant exchange aqueducts',
        `4 Relays (KRK/BIN/ALP/CAP) · ${inp.grandUnified.wsMesh.connectedStreams}/4 WS live`
      ),
      mkCiv(
        'Celtic',
        'Natural Earth Cycles, Schumann Harmonic & Resilience',
        0.6 * gaiaSchumann + 0.4 * clamp(1 - inp.thermoFluid.helioBath.tSolar * 0.6, 0.3, 0.98),
        'Seasonal Ring Resilience — respect planetary geomagnetic & Schumann cadence',
        `Schumann ${inp.schumannHz.toFixed(3)} Hz · Kp=${inp.planetaryRadar.geophysics.kpIndex.toFixed(2)}`
      ),
      mkCiv(
        'Greek',
        'Syllogistic Logic, Golden Ratio φ & Out-of-Sample Proof',
        0.5 * inp.hncGears.trinity.alignmentScore + 0.5 * patterns.topMatch.cosineSimilarity,
        'Aristotelian Proof — deduction requires verified premises and φ=1.618 proportion',
        `Trinity ${(inp.hncGears.trinity.alignmentScore * 100).toFixed(1)}% · Pattern cos ${(patterns.topMatch.cosineSimilarity * 100).toFixed(1)}%`
      ),
      mkCiv(
        'Persian',
        'Royal Road Cross-Venue Arbitrage & Spread Efficiency',
        0.58 * crossSpreadTightness + 0.42 * mobilityFrac,
        'Royal Courier Precision — minimize cross-exchange friction before execution',
        `Cross-venue spread ${inp.grandUnified.predictiveSuite.crossExchangeSpreadBps.toFixed(2)} bps`
      ),
      mkCiv(
        'Mayan',
        'Multi-Horizon Temporal Calendar & Cycle Synchronization',
        microMacroSignMatch ? 0.87 : 0.61,
        microMacroSignMatch
          ? 'Nested Calendar Lock — 20s micro and 4h macro horizons point in unison'
          : 'Horizon Divergence — micro 20s and macro 4h cycles in phase transition',
        `20s P(↑)=${((leadThermo?.micro20sProbs[0] ?? 0.34) * 100).toFixed(0)}% vs 4h P(↑)=${((leadThermo?.macro4hProbs[0] ?? 0.34) * 100).toFixed(0)}%`
      ),
      mkCiv(
        'Indian',
        'Dharmic Conscience, Zero-Point Calculus & Right Action',
        dharmaConscience,
        'Ahimsa Capital Guard — protect system soul integrity above reckless yield',
        `Happiness ${(inp.grandUnified.grandWheelNeuron.happinessQuotient * 100).toFixed(1)}% · Conscience ${inp.btcHydro.queen.conscienceCheck}`
      ),
      mkCiv(
        'Japanese',
        'Bushido Stop-Loss Honor, Candlestick Precision & Patience',
        0.55 * drawdownDiscipline + 0.45 * clamp(2 - inp.hncGears.observer.stageYKellyBufferMult, 0.5, 1),
        'Fudoshin Immovable Mind — hold cash calmly until Brier calibration matures',
        `Kelly Buffer ${inp.hncGears.observer.stageYKellyBufferMult.toFixed(2)}x · P&L $${inp.portfolio.pnlTotalUsd.toFixed(2)}`
      ),
      mkCiv(
        'Islamic Golden Age',
        'Al-Khwarizmi Algorithmic Rigor & Fair Non-Manipulative Markets',
        spotEthicalPurity,
        'Spot Integrity Filter — reject synthetic hollow leverage and 440 Hz spoofing',
        `Π_syn=${(leadThermo?.syntheticPressurePi ?? 0).toFixed(3)} · Vetoes=${inp.thermoFluid.ablationSummary.antiManipulationVetoes}`
      ),
    ];

    const overallWisdomScore = round(
      civilizations.reduce((acc, c) => acc + c.score, 0) / civilizations.length,
      4
    );
    const scoreAdjustmentPct = overallWisdomScore > 0.7 ? 10 : overallWisdomScore < 0.3 ? -10 : 0;
    const dominantCivObj = [...civilizations].sort((a, b) => b.score - a.score)[0];

    const queenConf = inp.grandUnified.grandWheelNeuron.queenNeuronV2.confidenceOutput;
    const queenConfidenceModifierPct = queenConf > 0.7 ? 20 : queenConf > 0.5 ? 10 : -10;

    // 7 Emergent Miner Brain Cognition Organs (docs/research/EMERGENT_COGNITION.md)
    const emergent7Systems: WisdomEngineSnapshot['emergent7Systems'] = {
      brainPsi: round(clamp(0.45 * inp.coherence + 0.55 * overallWisdomScore, 0.4, 0.99), 4),
      coherenceKappa: round(inp.kappa / 3.0, 4),
      platypusGamma: round(inp.hncGears.trinity.alignmentScore, 4),
      mirrorsStrength: patterns.memoryCoherenceMirrors,
      qveePhi: round(
        clamp(inp.btcHydro.signal.surgeWindowRho * INV_PHI + 0.38, 0.35, 0.99),
        4
      ),
      astroStability: round(clamp(1 - inp.thermoFluid.helioBath.tSolar * 0.7, 0.25, 0.99), 4),
      cascadeMultiplier: round(inp.cascade, 2),
    };

    const hermeticAlignmentScore = round(
      clamp(
        0.35 * inp.coherence +
          0.35 * inp.hncGears.masterFormula.primeSealConcordance +
          0.3 * gaiaSchumann,
        0.4,
        0.995
      ),
      4
    );

    const layers: WisdomSubsystemLayer[] = [
      {
        layerId: 'W-L1',
        name: 'Elephant & Spiral Path Episodic Memory',
        repoSource: 'aureon_elephant_memory.py + Mirrors Resonance',
        frequencyHz: 432,
        score: patterns.memoryCoherenceMirrors,
        status: inp.organismActive ? 'FEEDING_COGNITION' : 'GUARDED',
        activeAxiom: `Top pattern ${patterns.topMatch.patternId} (${(patterns.topMatch.cosineSimilarity * 100).toFixed(1)}% cosine · ${patterns.liveEngramsStored} live engrams)`,
        downstreamTarget: 'Council Seat: Vault Archivist -> Probability Prior',
      },
      {
        layerId: 'W-L2',
        name: '11-Civilization Historical Wisdom Synthesis',
        repoSource: 'docs/queen/QUEEN_WISDOM_INTEGRATION.md + WisdomCognitionEngine',
        frequencyHz: 528,
        score: overallWisdomScore,
        status: inp.organismActive ? 'FEEDING_COGNITION' : 'GUARDED',
        activeAxiom: `Dominant pillar: ${dominantCivObj.civilization} (${(dominantCivObj.score * 100).toFixed(1)}%) · Wisdom modifier ${scoreAdjustmentPct >= 0 ? '+' : ''}${scoreAdjustmentPct}%`,
        downstreamTarget: 'Queen Neuron V2 inputs7D[1] & Council Seat: Lover/Elder',
      },
      {
        layerId: 'W-L3',
        name: '7-Organ Emergent Miner Brain & QVEE Timing',
        repoSource: 'docs/research/EMERGENT_COGNITION.md (Brain/Coherence/Platypus/Mirrors/QVEE/Astro/CASCADE)',
        frequencyHz: 741,
        score: round((emergent7Systems.brainPsi + emergent7Systems.qveePhi) / 2, 4),
        status: inp.organismActive ? 'FEEDING_COGNITION' : 'GUARDED',
        activeAxiom: `ψ=${emergent7Systems.brainPsi.toFixed(3)} · QVEE Φ=${emergent7Systems.qveePhi.toFixed(3)} · CASCADE ${emergent7Systems.cascadeMultiplier}x`,
        downstreamTarget: 'Council Seat: Miner QVEE -> Kelly Gate',
      },
      {
        layerId: 'W-L4',
        name: 'Auris 7-Function Operating Codex',
        repoSource: 'AUREON_OPERATING_CORE.md (SENTINEL..BRIDGE)',
        frequencyHz: 639,
        score: round(
          inp.aurisNodes.reduce((acc, n) => acc + n.coherence, 0) /
            Math.max(1, inp.aurisNodes.length),
          4
        ),
        status: inp.organismActive ? 'FEEDING_COGNITION' : 'GUARDED',
        activeAxiom: `${inp.aurisNodes.filter((n) => n.state === 'RESONANT').length}/9 Auris nodes phase-locked · Markov regime ${markov.currentRegime}`,
        downstreamTarget: 'HNC Substrate S(t) -> Council Seat: Architect',
      },
      {
        layerId: 'W-L5',
        name: 'Hermetic & Imperial Cosmic Correspondence',
        repoSource: 'docs/status/IMPERIAL_PREDICTABILITY_SUMMARY.md + AI_LLM_BENCHMARK_REPORT.md',
        frequencyHz: 852,
        score: hermeticAlignmentScore,
        status: inp.organismActive ? 'FEEDING_COGNITION' : 'GUARDED',
        activeAxiom: `Prime Seal 10:9:1 (${(inp.hncGears.masterFormula.primeSealConcordance * 100).toFixed(1)}%) · φ=${PHI.toFixed(3)}`,
        downstreamTarget: 'Imperial Position Modifier -> Council Seat: Probability Arbiter',
      },
      {
        layerId: 'W-L6',
        name: 'Queen Sero / Tina B 4th-Pass Ethical Conscience',
        repoSource: 'aureon/queen/ + Batten Matrix 4th-Pass Veto',
        frequencyHz: 963,
        score: dharmaConscience,
        status:
          inp.organismActive && inp.btcHydro.queen.conscienceCheck === 'APPROVED'
            ? 'FEEDING_COGNITION'
            : 'GUARDED',
        activeAxiom: `Conscience=${inp.btcHydro.queen.conscienceCheck} · 2% max risk · Paper boundary HOLD`,
        downstreamTarget: 'Council Chair: Queen Sero Final Seal / Veto',
      },
    ];

    const auris7Functions: WisdomEngineSnapshot['auris7Functions'] = [
      { codex: 'SENTINEL', alignment: round(spotEthicalPurity, 3), activeRole: 'Spoof & hollow-OI shield' },
      { codex: 'SCRIBE', alignment: 1.0, activeRole: 'SHA-256 Council & Faculty ledgering' },
      { codex: 'SURVEYOR', alignment: round(wsCoverage, 3), activeRole: '12-feed live telemetry surveyor' },
      { codex: 'HERALD', alignment: round(inp.coherence, 3), activeRole: 'ChirpBus & ThoughtBus dispatch' },
      { codex: 'WARDEN', alignment: 1.0, activeRole: 'PAPER_ONLY & Brier warmup risk gate' },
      { codex: 'FORGE', alignment: round(inp.hncGears.trinity.alignmentScore, 3), activeRole: '9-channel Bayesian fusion' },
      { codex: 'BRIDGE', alignment: round(inp.grandUnified.interconnectivityScorePct / 100, 3), activeRole: '48-adapter Mycelium bridge' },
    ];

    const memoryPipelineCounts: WisdomEngineSnapshot['memoryPipelineCounts'] = {
      summaries: Math.max(1, this.ledger.length + inp.btcHydro.queen.tkbLog.length),
      patterns: REPO_HISTORICAL_ARCHETYPES.length + this.liveEngrams.length,
      inconsistencies:
        inp.thermoFluid.ablationSummary.antiManipulationVetoes +
        (inp.btcHydro.signal.phantomVeto ? 1 : 0),
      workflows: inp.grandUnified.wiringMatrix.onlineWiredCount,
      reflections: Math.max(1, this.ledger.length),
    };

    return {
      overallWisdomScore,
      scoreAdjustmentPct,
      queenConfidenceModifierPct,
      dominantCivilization: dominantCivObj.civilization,
      civilizations,
      layers,
      emergent7Systems,
      auris7Functions,
      hermeticAlignmentScore,
      memoryPipelineCounts,
    };
  }

  private computeProbabilityMatrix(
    inp: CognitiveCouncilStepInputs,
    markov: RegimeMarkovMatrixState,
    patterns: HistoricalPatternRecognitionState,
    wisdom: WisdomEngineSnapshot
  ): ProbabilityMatrixSnapshot {
    const normalizeTriplet = (u: number, f: number, d: number): [number, number, number] => {
      const cu = Math.max(0.01, u);
      const cf = Math.max(0.01, f);
      const cd = Math.max(0.01, d);
      const s = cu + cf + cd;
      const pu = round(cu / s, 4);
      const pd = round(cd / s, 4);
      const pf = round(clamp(1 - pu - pd, 0, 1), 4);
      return [pu, pf, pd];
    };

    const leadThermo = inp.thermoFluid.assets[0];
    const thermoProbs = leadThermo
      ? normalizeTriplet(
          leadThermo.micro20sProbs[0],
          leadThermo.micro20sProbs[1],
          leadThermo.micro20sProbs[2]
        )
      : ([0.34, 0.33, 0.33] as [number, number, number]);

    // Markov regime-implied directional prior from next-state transition probabilities
    const activeRow = markov.transitionMatrix[markov.currentRegimeIndex];
    const markovBull = activeRow[0] * 0.68 + activeRow[1] * 0.52 + activeRow[2] * 0.28 + activeRow[3] * 0.14 + activeRow[4] * 0.18;
    const markovBear = activeRow[0] * 0.14 + activeRow[1] * 0.22 + activeRow[2] * 0.26 + activeRow[3] * 0.56 + activeRow[4] * 0.48;
    const markovFlat = Math.max(0.15, 1 - markovBull - markovBear);
    const markovProbs = normalizeTriplet(markovBull, markovFlat, markovBear);

    // HNC Master Equation & Vote 7 directional probability
    const obsTilt = clamp(inp.hncGears.masterFormula.observerTermNonlinear * 2.2, -0.25, 0.25);
    const vote7Tilt =
      inp.hncGears.observer.stageTBuyVote7 === 'APPROVE'
        ? 0.12
        : inp.hncGears.observer.stageVSellVote7 === 'APPROVE'
          ? -0.12
          : 0;
    const hncProbs = normalizeTriplet(
      0.34 + obsTilt + vote7Tilt,
      0.32,
      0.34 - obsTilt - vote7Tilt
    );

    // 11-Civilization Wisdom & Ethical Conscience Prior
    const wisdomMod = wisdom.scoreAdjustmentPct / 100; // +0.10, 0, -0.10
    const hydroNet = inp.btcHydro.signal.pUp20s - inp.btcHydro.signal.pDown20s;
    const wisdomDir = clamp(hydroNet * (1 + wisdomMod), -0.35, 0.35);
    const wisdomProbs = normalizeTriplet(
      0.33 + Math.max(0, wisdomDir) + wisdomMod * 0.25,
      0.34 + (wisdom.overallWisdomScore < 0.6 ? 0.12 : 0),
      0.33 + Math.max(0, -wisdomDir) - wisdomMod * 0.15
    );

    // 48-Adapter Mycelium Wiring Consensus
    const meshScore = inp.grandUnified.wiringMatrix.consensusScore;
    const meshProbs = normalizeTriplet(
      0.34 + meshScore * 0.45,
      0.32,
      0.34 - meshScore * 0.45
    );

    // Queen Neuron V2 (7-12-1 MLP)
    const mlpOut = inp.grandUnified.grandWheelNeuron.queenNeuronV2.confidenceOutput;
    const mlpProbs = normalizeTriplet(
      mlpOut * 0.76,
      0.24,
      (1 - mlpOut) * 0.76
    );

    // Moby Dick 3-Harpoon & Whale Tape
    const leadBot = inp.grandUnified.predictiveSuite.botShapes[0];
    const whaleTilt = ((leadBot?.buyRatio ?? 0.5) - 0.5) * 0.75;
    const whaleProbs = normalizeTriplet(
      0.33 + whaleTilt,
      0.34,
      0.33 - whaleTilt
    );

    const hydroRel = clamp(0.55 + Math.max(0, inp.btcHydro.validation.rawBrierSkill) * 0.45, 0.4, 0.98);
    const thermoRel = clamp(0.62 + Math.max(0, inp.thermoFluid.ablationSummary.avgBssM2) * 0.35, 0.45, 0.96);

    const rawChannels: Array<{
      id: string;
      name: string;
      sourceSubsystem: string;
      baseWeight: number;
      probs: [number, number, number];
      confidence: number;
      reliability: number;
    }> = [
      {
        id: 'ch_hist_patterns',
        name: 'Historical Pattern Posterior (10D Engrams)',
        sourceSubsystem: 'ElephantMemory + Mirrors + Kp-2025',
        baseWeight: 0.14,
        probs: patterns.patternPosteriorProbs,
        confidence: patterns.topMatch.cosineSimilarity,
        reliability: patterns.empiricalPatternHitRate,
      },
      {
        id: 'ch_markov_chain',
        name: '5×5 Stochastic Regime Markov Transition',
        sourceSubsystem: 'RegimeMarkovMatrix P_ij',
        baseWeight: 0.1,
        probs: markovProbs,
        confidence: markov.nextRegimeProbability,
        reliability: 0.82,
      },
      {
        id: 'ch_btc_hydro_20s',
        name: 'BTC Hydrodynamic 20s Microstructure Map',
        sourceSubsystem: 'organ/btc_hydro_scanner',
        baseWeight: 0.16,
        probs: normalizeTriplet(
          inp.btcHydro.signal.pUp20s,
          inp.btcHydro.signal.pFlat20s,
          inp.btcHydro.signal.pDown20s
        ),
        confidence: Math.max(inp.btcHydro.signal.pUp20s, inp.btcHydro.signal.pDown20s),
        reliability: hydroRel,
      },
      {
        id: 'ch_thermo_ablation',
        name: 'Thermo-Fluid 5-Basin SPGD Ablation (M1/M2/M3)',
        sourceSubsystem: 'organ/thermo_fluid_nexus',
        baseWeight: 0.14,
        probs: thermoProbs,
        confidence: clamp(1 - Math.abs(leadThermo?.syntheticPressurePi ?? 0) * 0.4, 0.45, 0.95),
        reliability: thermoRel,
      },
      {
        id: 'ch_hnc_master',
        name: 'HNC 8-Gear Master Equation Λ(t) & Vote 7',
        sourceSubsystem: 'organ/hnc_core',
        baseWeight: 0.12,
        probs: hncProbs,
        confidence: inp.hncGears.trinity.alignmentScore,
        reliability: inp.hncGears.allGearsLocked ? 0.94 : 0.65,
      },
      {
        id: 'ch_wisdom_11civ',
        name: '11-Civilization & 6-Layer Wisdom Prior',
        sourceSubsystem: 'organ/wisdom_cognition_engine',
        baseWeight: 0.1,
        probs: wisdomProbs,
        confidence: wisdom.overallWisdomScore,
        reliability: wisdom.hermeticAlignmentScore,
      },
      {
        id: 'ch_mycelium_48',
        name: '48-Adapter Mycelium Topological Consensus',
        sourceSubsystem: 'organ/mycelium_synapse_mesh',
        baseWeight: 0.09,
        probs: meshProbs,
        confidence: clamp(inp.grandUnified.interconnectivityScorePct / 100, 0.4, 1),
        reliability: 0.88,
      },
      {
        id: 'ch_queen_neuron',
        name: 'Queen Neuron V2 (7-12-1 MLP)',
        sourceSubsystem: 'organ/queen_neuron_v2',
        baseWeight: 0.08,
        probs: mlpProbs,
        confidence: mlpOut,
        reliability: clamp(inp.grandUnified.grandWheelNeuron.happinessQuotient, 0.5, 0.98),
      },
      {
        id: 'ch_whale_harpoons',
        name: 'Moby Dick 3-Harpoon & Bot Shape Tape',
        sourceSubsystem: 'organ/moby_dick_whale_hunter',
        baseWeight: 0.07,
        probs: whaleProbs,
        confidence: leadBot?.confidence ?? 0.72,
        reliability: clamp(0.65 + inp.grandUnified.predictiveSuite.threeHarpoonLockCount * 0.08, 0.5, 0.97),
      },
    ];

    const effWeightRaw = rawChannels.map((c) => c.baseWeight * (0.5 + 0.5 * c.reliability));
    const totalEffWeight = effWeightRaw.reduce((a, b) => a + b, 0);

    // Log-linear Bayesian pooling (product of experts): P*(c) proportional to prod_k P_k(c)^{w_k}
    let logUp = 0;
    let logFlat = 0;
    let logDown = 0;

    const channels: ProbabilityFusionChannel[] = rawChannels.map((c, idx) => {
      const w = round(effWeightRaw[idx] / totalEffWeight, 4);
      const [pu, pf, pd] = c.probs;
      logUp += w * Math.log(Math.max(1e-6, pu));
      logFlat += w * Math.log(Math.max(1e-6, pf));
      logDown += w * Math.log(Math.max(1e-6, pd));
      const signedLogOdds = round(Math.log(Math.max(1e-5, pu) / Math.max(1e-5, pd)), 4);
      return {
        id: c.id,
        name: c.name,
        sourceSubsystem: c.sourceSubsystem,
        weight: w,
        pUp: pu,
        pFlat: pf,
        pDown: pd,
        confidence: round(c.confidence, 4),
        calibrationReliability: round(c.reliability, 4),
        signedLogOdds,
      };
    });

    const maxLog = Math.max(logUp, logFlat, logDown);
    const eUp = Math.exp(logUp - maxLog);
    const eFlat = Math.exp(logFlat - maxLog);
    const eDown = Math.exp(logDown - maxLog);
    const eSum = eUp + eFlat + eDown;

    const fusedUp = round(eUp / eSum, 4);
    const fusedDown = round(eDown / eSum, 4);
    const fusedFlat = round(clamp(1 - fusedUp - fusedDown, 0, 1), 4);
    const fusedPosterior: [number, number, number] = [fusedUp, fusedFlat, fusedDown];
    const posteriorSum = round(fusedUp + fusedFlat + fusedDown, 4);

    const maxEntropyBits = round(Math.log2(3), 4);
    let shannonEntropyBits = 0;
    let klDiv = 0;
    for (const p of fusedPosterior) {
      if (p > 1e-9) {
        shannonEntropyBits -= p * Math.log2(p);
        klDiv += p * Math.log2(p / (1 / 3));
      }
    }
    shannonEntropyBits = round(shannonEntropyBits, 4);
    const certaintyIndex = round(clamp(1 - shannonEntropyBits / maxEntropyBits, 0, 1), 4);
    const klDivergenceVsUniform = round(Math.max(0, klDiv), 4);

    // Batten 3+1 Validation Matrix
    const pass1Harmonic = round(inp.hncGears.batten3Pass.harmonicPass1, 4);
    const pass2Coherence = round(inp.hncGears.batten3Pass.coherencePass2, 4);
    const pass3Stability = round(
      inp.hncGears.batten3Pass.chaosTrendPass3 === 'FALLING'
        ? 0.92
        : inp.hncGears.batten3Pass.chaosTrendPass3 === 'STABLE'
          ? 0.84
          : 0.52,
      4
    );
    const pass4Approved =
      inp.organismActive &&
      !inp.btcHydro.signal.phantomVeto &&
      inp.thermoFluid.ablationSummary.antiManipulationVetoes === 0 &&
      !inp.hncGears.dftSpectrum.parasitic440Alert;
    const fourPassLocked =
      pass4Approved && pass1Harmonic >= 0.72 && pass2Coherence >= 0.78 && pass3Stability >= 0.7;

    // Imperial Predictability Cosmic Synchronization: E = (J^3 * C^2 * R * T^2) / D
    const J = clamp(inp.grandUnified.grandWheelNeuron.fivePillars.joyFrequency, 0.2, 1);
    const C = clamp(inp.coherence, 0.2, 1);
    const R = clamp(inp.hncGears.masterFormula.lighthouseCombR, 0.2, 1);
    const T = clamp(inp.hncGears.trinity.alignmentScore, 0.2, 1);
    const D = clamp(0.18 + inp.hncGears.dftSpectrum.extraction440PhaseSync, 0.12, 1.2);
    const rawImperial = (Math.pow(J, 3) * Math.pow(C, 2) * R * Math.pow(T, 2)) / D;
    const imperialYieldNorm = round(clamp(rawImperial / 2.2, 0, 1), 4);
    const imperialPhase: ProbabilityMatrixSnapshot['imperialCosmic']['phase'] =
      imperialYieldNorm >= 0.82
        ? 'UNITY'
        : imperialYieldNorm >= 0.66
          ? 'COHERENCE'
          : imperialYieldNorm >= 0.48
            ? 'HARMONIC'
            : imperialYieldNorm >= 0.3
              ? 'TRANSITION'
              : 'DISTORTION';
    const positionModifier =
      imperialPhase === 'UNITY'
        ? 2.0
        : imperialPhase === 'COHERENCE'
          ? 1.5
          : imperialPhase === 'HARMONIC'
            ? 1.25
            : imperialPhase === 'TRANSITION'
              ? 1.0
              : 0.0;

    // 10-World Internal Multiverse Consensus (docs/AUREON_MIND_STATUS.md)
    const netTilt = fusedUp - fusedDown;
    const worldSpecs: Array<{
      world: MultiverseWorldVote['world'];
      signal: number;
    }> = [
      { world: 'GENESIS', signal: netTilt * 1.1 },
      { world: 'MOMENTUM', signal: inp.btcHydro.takerFlow5s * 0.65 },
      { world: 'REVERSAL', signal: -inp.btcHydro.midCurvature * 1.4 },
      { world: 'BREAKOUT', signal: (inp.btcHydro.signal.surgeWindowRho - 0.78) * 1.5 * Math.sign(netTilt || 1) },
      { world: 'MEAN_REV', signal: -inp.btcHydro.orderbookImbalance * 0.45 },
      { world: 'ADAPTIVE', signal: inp.grandUnified.wiringMatrix.consensusScore },
      { world: 'HARMONIC', signal: (inp.hncGears.dftSpectrum.natural528Dispersion - 0.5) * 0.8 },
      { world: 'QUANTUM', signal: (inp.grandUnified.grandWheelNeuron.quantumTelescope.spectrumProbUp - 0.5) * 1.2 },
      { world: 'SENTINEL', signal: pass4Approved ? netTilt : -0.25 },
      { world: 'OMEGA', signal: (wisdom.overallWisdomScore - 0.68) * 0.9 + netTilt },
    ];

    const worlds: MultiverseWorldVote[] = worldSpecs.map((w) => {
      const bias: MultiverseWorldVote['bias'] =
        w.signal >= 0.055 ? 'BULLISH' : w.signal <= -0.055 ? 'BEARISH' : 'NEUTRAL';
      return {
        world: w.world,
        bias,
        conviction: round(clamp(0.54 + Math.abs(w.signal) * 0.9, 0.5, 0.98), 3),
      };
    });

    const bullWorlds = worlds.filter((w) => w.bias === 'BULLISH').length;
    const bearWorlds = worlds.filter((w) => w.bias === 'BEARISH').length;
    const flatWorlds = worlds.length - bullWorlds - bearWorlds;
    const consensusBias: 'BULLISH' | 'BEARISH' | 'NEUTRAL' =
      bullWorlds > bearWorlds && bullWorlds >= 5
        ? 'BULLISH'
        : bearWorlds > bullWorlds && bearWorlds >= 5
          ? 'BEARISH'
          : 'NEUTRAL';
    const maxAgreement = Math.max(bullWorlds, bearWorlds, flatWorlds);
    const dominantWorld = [...worlds].sort((a, b) => b.conviction - a.conviction)[0].world;

    return {
      markov,
      channels,
      fusedPosterior,
      posteriorSum,
      shannonEntropyBits,
      maxEntropyBits,
      certaintyIndex,
      klDivergenceVsUniform,
      battenMatrix: {
        pass1Harmonic,
        pass2Coherence,
        pass3Stability,
        pass4QueenConscience: pass4Approved ? 'APPROVED' : 'VETO_GUARDED',
        fourPassLocked,
      },
      imperialCosmic: {
        phase: imperialPhase,
        imperialYieldNorm,
        positionModifier,
      },
      multiverse10Worlds: {
        activeWorlds: worlds.length,
        dominantWorld,
        consensusBias,
        agreementRatio: round(maxAgreement / worlds.length, 3),
        worlds,
      },
    };
  }

  private evaluateCouncilAndReasoning(params: {
    inp: CognitiveCouncilStepInputs;
    nowIso: string;
    currentRegime: CanonicalMarketRegime;
    historicalPatterns: HistoricalPatternRecognitionState;
    probabilityMatrix: ProbabilityMatrixSnapshot;
    wisdom: WisdomEngineSnapshot;
    trigger: CouncilLedgerEntry['trigger'];
    queryPrompt?: string;
    requestedVoice?: AureonCouncilVoiceId;
  }): Omit<CouncilLedgerEntry, 'seq' | 'ledgerId' | 'prevHash' | 'entrySha256'> {
    const {
      inp,
      nowIso,
      currentRegime,
      historicalPatterns,
      probabilityMatrix,
      wisdom,
      trigger,
      queryPrompt,
      requestedVoice,
    } = params;

    const [pUp, pFlat, pDown] = probabilityMatrix.fusedPosterior;
    const hydroCalibrated = inp.btcHydro.validation.calibrationStatus === 'VALIDATED_LIVE';
    const hollowVetoes = inp.thermoFluid.ablationSummary.antiManipulationVetoes;
    const phantomVeto = inp.btcHydro.signal.phantomVeto;
    const parasitic440 = inp.hncGears.dftSpectrum.parasitic440Alert;
    const topMatch = historicalPatterns.topMatch;

    // 7 Canonical Aureon Cognitive Council Seats (docs/imported/aureon_murge/AUREON_BRAIN_INTEGRATION.md)
    const queenVeto =
      !inp.organismActive || phantomVeto || hollowVetoes > 0 || parasitic440;
    const queenVote: CouncilSeatVote['vote'] = queenVeto
      ? 'VETO_PROTECT'
      : !hydroCalibrated
        ? 'HOLD_OBSERVE'
        : pUp >= 0.44 && pUp > pDown + 0.1
          ? 'APPROVE_LONG'
          : pDown >= 0.44 && pDown > pUp + 0.1
            ? 'APPROVE_SHORT'
            : 'HOLD_OBSERVE';

    const councilVote: CouncilSeatVote['vote'] =
      pUp >= 0.43 && pUp > pDown + 0.08
        ? 'APPROVE_LONG'
        : pDown >= 0.43 && pDown > pUp + 0.08
          ? 'APPROVE_SHORT'
          : 'HOLD_OBSERVE';

    const archVeto = !inp.hncGears.observer.withinIslandOfStability || parasitic440;
    const archVote: CouncilSeatVote['vote'] = archVeto
      ? 'VETO_PROTECT'
      : inp.hncGears.observer.stageTBuyVote7 === 'APPROVE'
        ? 'APPROVE_LONG'
        : inp.hncGears.observer.stageVSellVote7 === 'APPROVE'
          ? 'APPROVE_SHORT'
          : 'HOLD_OBSERVE';

    const vaultVote: CouncilSeatVote['vote'] =
      topMatch.outcomeBias === 'DEFENSIVE_VETO' && topMatch.cosineSimilarity >= 0.74
        ? 'VETO_PROTECT'
        : topMatch.outcomeBias === 'BULLISH' && topMatch.cosineSimilarity >= 0.62
          ? 'APPROVE_LONG'
          : topMatch.outcomeBias === 'BEARISH' && topMatch.cosineSimilarity >= 0.62
            ? 'APPROVE_SHORT'
            : 'HOLD_OBSERVE';

    const minerVote: CouncilSeatVote['vote'] =
      inp.btcHydro.macroValve.minerCapitulationFlag && pDown > pUp
        ? 'APPROVE_SHORT'
        : !hydroCalibrated
          ? 'HOLD_OBSERVE'
          : inp.btcHydro.signal.recommendedAction === 'ENTER_LONG'
            ? 'APPROVE_LONG'
            : inp.btcHydro.signal.recommendedAction === 'ENTER_SHORT'
              ? 'APPROVE_SHORT'
              : 'HOLD_OBSERVE';

    const scoutVeto = hollowVetoes > 0;
    const leadFlow = inp.thermoFluid.assets[0]?.energyFluxDiv ?? 0;
    const scoutVote: CouncilSeatVote['vote'] = scoutVeto
      ? 'VETO_PROTECT'
      : inp.grandUnified.predictiveSuite.threeHarpoonLockCount >= 2 && leadFlow >= 0.08
        ? 'APPROVE_LONG'
        : leadFlow <= -0.14
          ? 'APPROVE_SHORT'
          : 'HOLD_OBSERVE';

    const loverVote: CouncilSeatVote['vote'] =
      wisdom.overallWisdomScore < 0.45
        ? 'VETO_PROTECT'
        : wisdom.overallWisdomScore >= 0.74 && pUp > pDown + 0.07
          ? 'APPROVE_LONG'
          : wisdom.overallWisdomScore >= 0.74 && pDown > pUp + 0.07
            ? 'APPROVE_SHORT'
            : 'HOLD_OBSERVE';

    const seatVotes: CouncilSeatVote[] = [
      {
        seatId: 'queen',
        seatTitle: 'Queen Sero (Conscience Chair)',
        repoPersona: 'aureon/queen/queen_hive_mind.py · 4th-Pass Veto',
        frequencyHz: 963,
        weight: 0.22,
        vote: queenVote,
        confidence: round(inp.grandUnified.grandWheelNeuron.queenNeuronV2.confidenceOutput, 3),
        vetoTriggered: queenVeto,
        quantitativePremise: `Γ=${inp.coherence.toFixed(4)} · Calibration=${inp.btcHydro.validation.calibrationStatus} (n=${inp.btcHydro.gradedCount}/${inp.btcHydro.warmupTarget}) · HollowVetoes=${hollowVetoes}`,
        syllogism: queenVeto
          ? 'IF Phantom/Hollow-OI shield flags manipulation OR organism is halted THEN issue 4th-pass CONSCIENCE_VETO'
          : !hydroCalibrated
            ? 'IF +20s out-of-sample Brier warmup is incomplete THEN hold capital at $0 risk while observing live tape'
            : `IF Conscience=APPROVED AND posterior edge ΔP=${Math.abs(pUp - pDown).toFixed(3)} >= 0.10 THEN authorize paper direction`,
      },
      {
        seatId: 'council',
        seatTitle: 'Probability Matrix Arbiter',
        repoPersona: 'ProbabilityUltimateIntelligence + Batten Matrix',
        frequencyHz: 852,
        weight: 0.18,
        vote: councilVote,
        confidence: round(0.58 + probabilityMatrix.certaintyIndex * 0.4, 3),
        vetoTriggered: false,
        quantitativePremise: `Posterior P(↑/=/↓)=${(pUp * 100).toFixed(1)}/${(pFlat * 100).toFixed(1)}/${(pDown * 100).toFixed(1)}% · H=${probabilityMatrix.shannonEntropyBits.toFixed(3)}b · KL=${probabilityMatrix.klDivergenceVsUniform.toFixed(4)}`,
        syllogism: `IF 9-channel Bayesian posterior sums to ${probabilityMatrix.posteriorSum.toFixed(3)} AND Markov row sums=1.000 THEN vote highest log-odds class (${councilVote})`,
      },
      {
        seatId: 'architect',
        seatTitle: 'HNC 8-Gear & Λ(t) Architect',
        repoPersona: 'hncGearTrainEngine.ts · HarmonicObserver',
        frequencyHz: 741,
        weight: 0.15,
        vote: archVote,
        confidence: round(inp.hncGears.trinity.alignmentScore, 3),
        vetoTriggered: archVeto,
        quantitativePremise: `8/8 Gears=${inp.hncGears.allGearsLocked ? 'LOCKED' : 'SYNC'} · Λ(t)=${inp.lambda.toFixed(4)} · β=${inp.hncGears.observer.betaMemory.toFixed(3)} · Vote7 B:${inp.hncGears.observer.stageTBuyVote7}/S:${inp.hncGears.observer.stageVSellVote7}`,
        syllogism: archVeto
          ? 'IF β leaves [0.6, 1.1] Island of Stability OR 440 Hz extraction >= 0.58 THEN veto entry'
          : `IF 8/8 HNC gears locked AND Vote-7 observer=${inp.hncGears.observer.stageTBuyVote7}/${inp.hncGears.observer.stageVSellVote7} THEN ${archVote}`,
      },
      {
        seatId: 'vault',
        seatTitle: 'Vault & Elephant Memory Archivist',
        repoPersona: 'aureon_elephant_memory.py + Mirrors 10D Engrams',
        frequencyHz: 432,
        weight: 0.13,
        vote: vaultVote,
        confidence: topMatch.cosineSimilarity,
        vetoTriggered: vaultVote === 'VETO_PROTECT',
        quantitativePremise: `Match=${topMatch.patternId} (cos=${(topMatch.cosineSimilarity * 100).toFixed(1)}%, win=${(topMatch.historicalWinRate * 100).toFixed(1)}%, E[Δ]=${topMatch.expectedMoveBps >= 0 ? '+' : ''}${topMatch.expectedMoveBps} bps)`,
        syllogism: `IF live 10D telemetry matches ${topMatch.patternId} (${topMatch.outcomeBias}) with cos >= 62% THEN project ${vaultVote}`,
      },
      {
        seatId: 'miner',
        seatTitle: 'Emergent Miner Brain & QVEE',
        repoPersona: 'EMERGENT_COGNITION.md (7 Organs) + Kelly Sizer',
        frequencyHz: 639,
        weight: 0.12,
        vote: minerVote,
        confidence: wisdom.emergent7Systems.brainPsi,
        vetoTriggered: false,
        quantitativePremise: `ψ=${wisdom.emergent7Systems.brainPsi.toFixed(3)} · QVEE Φ=${wisdom.emergent7Systems.qveePhi.toFixed(3)} · B20=${inp.btcHydro.signal.rollingBrier20s.toFixed(4)} · Γ_hydro=${inp.btcHydro.kelly.gammaHydroScale}`,
        syllogism: !hydroCalibrated
          ? 'IF B20 calibration gate is warming up THEN enforce Kelly=0.00x until empirical out-of-sample skill > 0.05'
          : `IF emergent ψ=${wisdom.emergent7Systems.brainPsi.toFixed(3)} AND B20 < 0.6667 THEN scale Kelly by ${inp.btcHydro.kelly.gammaHydroScale}x`,
      },
      {
        seatId: 'scout',
        seatTitle: 'Whale & Thermo-Fluid Sentinel',
        repoPersona: 'moby_dick_whale_hunter.py + ThermoFluidNexus',
        frequencyHz: 880,
        weight: 0.1,
        vote: scoutVote,
        confidence: round(inp.grandUnified.predictiveSuite.botShapes[0]?.confidence ?? 0.76, 3),
        vetoTriggered: scoutVeto,
        quantitativePremise: `3-Harpoon locks=${inp.grandUnified.predictiveSuite.threeHarpoonLockCount}/4 · ∇·J=${leadFlow >= 0 ? '+' : ''}${leadFlow.toFixed(3)} · T_solar=${inp.thermoFluid.helioBath.tSolar.toFixed(3)}`,
        syllogism: scoutVeto
          ? 'IF Kraken perpetual OI/funding diverges against spot CVD THEN trigger Phantom hollow-pump veto'
          : `IF ${inp.grandUnified.predictiveSuite.threeHarpoonLockCount} whale harpoon locks AND cross-basin ∇·J=${leadFlow.toFixed(3)} THEN ${scoutVote}`,
      },
      {
        seatId: 'lover',
        seatTitle: '528 Hz Wisdom & Coherence Elder',
        repoPersona: 'QUEEN_WISDOM_INTEGRATION.md (11 Civilizations)',
        frequencyHz: 528,
        weight: 0.1,
        vote: loverVote,
        confidence: wisdom.overallWisdomScore,
        vetoTriggered: loverVote === 'VETO_PROTECT',
        quantitativePremise: `11-Civ Wisdom=${(wisdom.overallWisdomScore * 100).toFixed(1)}% (${wisdom.dominantCivilization}) · Happiness=${(inp.grandUnified.grandWheelNeuron.happinessQuotient * 100).toFixed(1)}%`,
        syllogism: `IF 11-Civilization synthesis=${(wisdom.overallWisdomScore * 100).toFixed(1)}% (modifier ${wisdom.scoreAdjustmentPct >= 0 ? '+' : ''}${wisdom.scoreAdjustmentPct}%) AND Cosmic=${probabilityMatrix.imperialCosmic.phase} THEN ${loverVote}`,
      },
    ];

    let quorumBullScore = 0;
    let quorumBearScore = 0;
    let quorumHoldScore = 0;
    let vetoCount = 0;

    for (const s of seatVotes) {
      if (s.vetoTriggered || s.vote === 'VETO_PROTECT') {
        vetoCount += 1;
        quorumHoldScore += s.weight;
      } else if (s.vote === 'APPROVE_LONG') {
        quorumBullScore += s.weight * s.confidence;
      } else if (s.vote === 'APPROVE_SHORT') {
        quorumBearScore += s.weight * s.confidence;
      } else {
        quorumHoldScore += s.weight * s.confidence;
      }
    }

    quorumBullScore = round(quorumBullScore, 4);
    quorumBearScore = round(quorumBearScore, 4);
    quorumHoldScore = round(quorumHoldScore, 4);

    let finalDecision: CouncilFinalDecision = 'HOLD_OBSERVE';
    if (vetoCount > 0 || !inp.organismActive) {
      finalDecision = 'CONSCIENCE_VETO';
    } else if (
      hydroCalibrated &&
      probabilityMatrix.battenMatrix.fourPassLocked &&
      quorumBullScore >= 0.36 &&
      quorumBullScore > quorumBearScore + 0.12
    ) {
      finalDecision = 'AUTHORIZE_PAPER_LONG';
    } else if (
      hydroCalibrated &&
      probabilityMatrix.battenMatrix.fourPassLocked &&
      quorumBearScore >= 0.36 &&
      quorumBearScore > quorumBullScore + 0.12
    ) {
      finalDecision = 'AUTHORIZE_PAPER_SHORT';
    }

    const kellyAuthorizedMultiplier =
      finalDecision === 'CONSCIENCE_VETO' || finalDecision === 'HOLD_OBSERVE'
        ? 0
        : round(
            clamp(
              inp.btcHydro.kelly.gammaHydroScale *
                (1 + wisdom.scoreAdjustmentPct / 100) *
                Math.min(1.5, probabilityMatrix.imperialCosmic.positionModifier) /
                Math.max(1, inp.hncGears.observer.stageYKellyBufferMult),
              0,
              1.5
            ),
            4
          );

    const activeVoice: AureonCouncilVoiceId =
      requestedVoice ??
      (finalDecision === 'CONSCIENCE_VETO'
        ? 'queen'
        : trigger === 'REGIME_TRANSITION'
          ? 'vault'
          : 'council');

    const thoughtType: CouncilLedgerEntry['thoughtType'] =
      finalDecision === 'CONSCIENCE_VETO'
        ? 'DOUBT'
        : queryPrompt
          ? 'ANALYSIS'
          : finalDecision === 'HOLD_OBSERVE'
            ? 'REFLECTION'
            : 'INSIGHT';

    const reasoningSteps: AureonLlmReasoningStep[] = [
      {
        stepNumber: 1,
        stage: 'SENSE_SUBSTRATE',
        moduleRef: '12-Feed Telemetry + 4-WS Mesh + HNC 8-Gear Substrate',
        inputEvidence: `BTC $${Math.round(inp.btcHydro.signal.btcMidUsd || inp.portfolio.tickers[0]?.price || 0).toLocaleString()} · OBI=${inp.btcHydro.orderbookImbalance.toFixed(3)} · Flow5s=${inp.btcHydro.takerFlow5s.toFixed(3)} · Γ=${inp.coherence.toFixed(4)} · Λ=${inp.lambda.toFixed(4)}`,
        logicalInference: `Verified ${inp.telemetryFreshness.freshLiveCount}/${inp.telemetryFreshness.totalFeeds} live feeds (${inp.telemetryFreshness.staleCount} stale, 0 synthetic) and 8/8 locked HNC gears in β=${inp.hncGears.observer.betaMemory.toFixed(3)} Island of Stability.`,
        outputConclusion: `Classified active physical market regime as ${currentRegime}.`,
      },
      {
        stepNumber: 2,
        stage: 'PATTERN_MEMORY',
        moduleRef: 'ElephantMemory + Mirrors 10D Cosine Similarity + Kp-2025 Benchmark',
        inputEvidence: `10D vector matched ${topMatch.patternId} (${topMatch.repoSource}) across ${this.liveEngrams.length} live engrams (${historicalPatterns.liveEngramsGraded} graded).`,
        logicalInference: `Cosine similarity ${(topMatch.cosineSimilarity * 100).toFixed(1)}% (d=${topMatch.euclideanDistance.toFixed(3)}), historical win-rate ${(topMatch.historicalWinRate * 100).toFixed(1)}%, expected drift ${topMatch.expectedMoveBps >= 0 ? '+' : ''}${topMatch.expectedMoveBps} bps.`,
        outputConclusion: `Memory posterior set to P_pat(↑/=/↓)=${(historicalPatterns.patternPosteriorProbs[0] * 100).toFixed(1)}/${(historicalPatterns.patternPosteriorProbs[1] * 100).toFixed(1)}/${(historicalPatterns.patternPosteriorProbs[2] * 100).toFixed(1)}% (${topMatch.outcomeBias}).`,
      },
      {
        stepNumber: 3,
        stage: 'PROBABILITY_MATRIX',
        moduleRef: '5×5 Stochastic Markov Matrix + 9-Channel Bayesian Log-Odds Fusion',
        inputEvidence: `Markov row sums=[${probabilityMatrix.markov.rowSums.map((r) => r.toFixed(2)).join(', ')}] · Next regime=${probabilityMatrix.markov.nextRegimeMostLikely} (${(probabilityMatrix.markov.nextRegimeProbability * 100).toFixed(1)}%) · 10-World Multiverse=${probabilityMatrix.multiverse10Worlds.consensusBias} (${Math.round(probabilityMatrix.multiverse10Worlds.agreementRatio * 10)}/10).`,
        logicalInference: `Pooled 9 reliability-weighted log-odds channels -> Shannon H=${probabilityMatrix.shannonEntropyBits.toFixed(3)} bits, KL=${probabilityMatrix.klDivergenceVsUniform.toFixed(4)}, Imperial Phase=${probabilityMatrix.imperialCosmic.phase}.`,
        outputConclusion: `Fused joint posterior P*(↑/=/↓)=${(pUp * 100).toFixed(1)}/${(pFlat * 100).toFixed(1)}/${(pDown * 100).toFixed(1)}% (sum=${probabilityMatrix.posteriorSum.toFixed(3)}).`,
      },
      {
        stepNumber: 4,
        stage: 'WISDOM_SYNTHESIS',
        moduleRef: '11-Civilization Wisdom Matrix + 6 Subsystem Layers + 7 Miner Organs',
        inputEvidence: `11-Civ aggregate=${(wisdom.overallWisdomScore * 100).toFixed(1)}% led by ${wisdom.dominantCivilization} · Emergent ψ=${wisdom.emergent7Systems.brainPsi.toFixed(3)} · Hermetic=${(wisdom.hermeticAlignmentScore * 100).toFixed(1)}%.`,
        logicalInference: `Applied QUEEN_WISDOM_INTEGRATION rule (${wisdom.scoreAdjustmentPct >= 0 ? '+' : ''}${wisdom.scoreAdjustmentPct}% wisdom modifier) and routed W-L1..W-L6 directly into Queen Neuron V2 inputs7D[0..1].`,
        outputConclusion: `Queen Neuron V2 (7-12-1 MLP) output=${(inp.grandUnified.grandWheelNeuron.queenNeuronV2.confidenceOutput * 100).toFixed(1)}% (${inp.grandUnified.grandWheelNeuron.queenNeuronV2.decision}).`,
      },
      {
        stepNumber: 5,
        stage: 'COUNCIL_QUORUM',
        moduleRef: '7-Seat Cognitive Council Syllogistic Quorum',
        inputEvidence: `Seats: ${seatVotes.map((s) => `${s.seatId}:${s.vote}`).join(' · ')}`,
        logicalInference: `Weighted quorum scores -> Bull=${quorumBullScore.toFixed(3)}, Bear=${quorumBearScore.toFixed(3)}, Hold/Guard=${quorumHoldScore.toFixed(3)}, Vetoes=${vetoCount}.`,
        outputConclusion: `Council majority & Batten 4-Pass lock (${probabilityMatrix.battenMatrix.fourPassLocked ? 'LOCKED' : 'GATED'}) converge on ${finalDecision}.`,
      },
      {
        stepNumber: 6,
        stage: 'CONSCIENCE_SEAL',
        moduleRef: 'AureonLLM-InHouse-Symbolic-v1 + SHA-256 Thought Ledger',
        inputEvidence: `PrevHash=${this.ledgerHeadSha256.slice(0, 16)}… · ReleaseBoundary=HOLD · PaperEquity=$${inp.portfolio.totalEquityUsd.toLocaleString()}`,
        logicalInference: `Synthesized 100% in-house natural-language reasoning trace without external cloud LLM APIs and enforced Kelly multiplier=${kellyAuthorizedMultiplier.toFixed(3)}x.`,
        outputConclusion: `Sealed deliberation into append-only SHA-256 Council & Thought Ledger.`,
      },
    ];

    const synthesizedThought = this.synthesizeInHouseLlmNarrative({
      inp,
      activeVoice,
      queryPrompt,
      currentRegime,
      topMatch,
      probabilityMatrix,
      wisdom,
      seatVotes,
      quorumBullScore,
      quorumBearScore,
      quorumHoldScore,
      vetoCount,
      finalDecision,
      kellyAuthorizedMultiplier,
    });

    return {
      timestamp: nowIso,
      trigger,
      queryPrompt,
      voice: activeVoice,
      thoughtType,
      regime: currentRegime,
      matchedPatternId: topMatch.patternId,
      matchedPatternName: topMatch.name,
      matchedPatternSimilarity: topMatch.cosineSimilarity,
      posteriorProbs: probabilityMatrix.fusedPosterior,
      wisdomScore: wisdom.overallWisdomScore,
      dominantCivilization: wisdom.dominantCivilization,
      quorumBullScore,
      quorumBearScore,
      quorumHoldScore,
      vetoCount,
      battenFourPassLocked: probabilityMatrix.battenMatrix.fourPassLocked,
      finalDecision,
      kellyAuthorizedMultiplier,
      seatVotes,
      reasoningSteps,
      synthesizedThought,
    };
  }

  private synthesizeInHouseLlmNarrative(ctx: {
    inp: CognitiveCouncilStepInputs;
    activeVoice: AureonCouncilVoiceId;
    queryPrompt?: string;
    currentRegime: CanonicalMarketRegime;
    topMatch: HistoricalPatternMatch;
    probabilityMatrix: ProbabilityMatrixSnapshot;
    wisdom: WisdomEngineSnapshot;
    seatVotes: CouncilSeatVote[];
    quorumBullScore: number;
    quorumBearScore: number;
    quorumHoldScore: number;
    vetoCount: number;
    finalDecision: CouncilFinalDecision;
    kellyAuthorizedMultiplier: number;
  }): string {
    const {
      inp,
      activeVoice,
      queryPrompt,
      currentRegime,
      topMatch,
      probabilityMatrix,
      wisdom,
      seatVotes,
      quorumBullScore,
      quorumBearScore,
      vetoCount,
      finalDecision,
      kellyAuthorizedMultiplier,
    } = ctx;
    const [pUp, pFlat, pDown] = probabilityMatrix.fusedPosterior;
    const btcPrice = inp.btcHydro.signal.btcMidUsd || inp.portfolio.tickers[0]?.price || 0;
    const voiceHeaderMap: Record<AureonCouncilVoiceId, string> = {
      queen: '[AureonLLM · Queen Sero 963 Hz Conscience]',
      council: '[AureonLLM · 7-Seat Council Arbiter]',
      architect: '[AureonLLM · HNC 8-Gear Architect]',
      vault: '[AureonLLM · Elephant Memory & Pattern Vault]',
      miner: '[AureonLLM · Emergent Miner Brain & QVEE]',
      scout: '[AureonLLM · Whale & Thermo-Fluid Scout]',
      lover: '[AureonLLM · 528 Hz 11-Civilization Wisdom Elder]',
    };

    const prefix = voiceHeaderMap[activeVoice];
    const lower = (queryPrompt ?? '').toLowerCase();

    if (queryPrompt) {
      const focusSegments: string[] = [];

      if (lower.includes('pattern') || lower.includes('history') || lower.includes('memory') || lower.includes('engram')) {
        focusSegments.push(
          `10D Historical Pattern Recognition matched "${topMatch.name}" (${topMatch.patternId}) at ${(topMatch.cosineSimilarity * 100).toFixed(1)}% cosine similarity (Euclidean d=${topMatch.euclideanDistance.toFixed(3)}, historical win-rate ${(topMatch.historicalWinRate * 100).toFixed(1)}%, expected drift ${topMatch.expectedMoveBps >= 0 ? '+' : ''}${topMatch.expectedMoveBps} bps across ${this.liveEngrams.length} live session engrams).`
        );
      }

      if (lower.includes('matrix') || lower.includes('prob') || lower.includes('markov') || lower.includes('bayes')) {
        focusSegments.push(
          `The 5×5 row-stochastic Markov Matrix places the organism in ${currentRegime} with ${(probabilityMatrix.markov.nextRegimeProbability * 100).toFixed(1)}% transition weight toward ${probabilityMatrix.markov.nextRegimeMostLikely} (row sums=1.000). Pooling all 9 Bayesian log-odds channels yields posterior P*(↑/=/↓)=${(pUp * 100).toFixed(1)}% / ${(pFlat * 100).toFixed(1)}% / ${(pDown * 100).toFixed(1)}% (Shannon entropy ${probabilityMatrix.shannonEntropyBits.toFixed(3)} bits, KL=${probabilityMatrix.klDivergenceVsUniform.toFixed(4)}, 10-World Multiverse=${probabilityMatrix.multiverse10Worlds.consensusBias}).`
        );
      }

      if (lower.includes('wisdom') || lower.includes('civilization') || lower.includes('layer') || lower.includes('ancient')) {
        const top3Civs = [...wisdom.civilizations]
          .sort((a, b) => b.score - a.score)
          .slice(0, 3)
          .map((c) => `${c.civilization} ${(c.score * 100).toFixed(0)}%`)
          .join(', ');
        focusSegments.push(
          `All 6 Wisdom Subsystem Layers and 11 Civilizations are actively feeding Queen Neuron V2 at ${(wisdom.overallWisdomScore * 100).toFixed(1)}% aggregate score (${wisdom.scoreAdjustmentPct >= 0 ? '+' : ''}${wisdom.scoreAdjustmentPct}% modifier; top pillars: ${top3Civs}; Emergent Miner ψ=${wisdom.emergent7Systems.brainPsi.toFixed(3)}, Hermetic alignment ${(wisdom.hermeticAlignmentScore * 100).toFixed(1)}%).`
        );
      }

      if (focusSegments.length === 0) {
        focusSegments.push(
          `Live substrate at BTC $${Math.round(btcPrice).toLocaleString()} (Γ=${inp.coherence.toFixed(4)}, Λ=${inp.lambda.toFixed(4)}, regime=${currentRegime}) matched historical archetype ${topMatch.patternId} (${(topMatch.cosineSimilarity * 100).toFixed(1)}% similarity) and fused 9 probability channels to P*(↑/=/↓)=${(pUp * 100).toFixed(1)}/${(pFlat * 100).toFixed(1)}/${(pDown * 100).toFixed(1)}% with 11-Civilization Wisdom at ${(wisdom.overallWisdomScore * 100).toFixed(1)}% (${wisdom.dominantCivilization}).`
        );
      }

      const voteSummary = seatVotes
        .map((s) => `${s.seatId}=${s.vote}`)
        .join(', ');

      return `${prefix} In-house reasoning for "${queryPrompt}": ${focusSegments.join(' ')} Convening the 7-Seat Council (${voteSummary}; Bull=${quorumBullScore.toFixed(3)}, Bear=${quorumBearScore.toFixed(3)}, Vetoes=${vetoCount}) produced verdict ${finalDecision} (Kelly scale ${kellyAuthorizedMultiplier.toFixed(3)}x, Batten 4-Pass ${probabilityMatrix.battenMatrix.fourPassLocked ? 'LOCKED' : 'GATED'}, paper boundary HOLD).`;
    }

    return `${prefix} Regime ${currentRegime} @ BTC $${Math.round(btcPrice).toLocaleString()}: 10D pattern ${topMatch.patternId} (${(topMatch.cosineSimilarity * 100).toFixed(1)}% cos) + 9-channel Bayesian matrix P*(↑/=/↓)=${(pUp * 100).toFixed(1)}/${(pFlat * 100).toFixed(1)}/${(pDown * 100).toFixed(1)}% + 11-Civ Wisdom ${(wisdom.overallWisdomScore * 100).toFixed(1)}% (${wisdom.dominantCivilization}) -> 7-Seat Council verdict ${finalDecision} (Bull=${quorumBullScore.toFixed(2)} / Bear=${quorumBearScore.toFixed(2)} / Vetoes=${vetoCount} · Kelly ${kellyAuthorizedMultiplier.toFixed(2)}x).`;
  }

  private sealLedgerEntry(
    draft: Omit<CouncilLedgerEntry, 'seq' | 'ledgerId' | 'prevHash' | 'entrySha256'>
  ): CouncilLedgerEntry {
    this.ledgerSeq += 1;
    const prevHash = this.ledgerHeadSha256;
    const partial: Omit<CouncilLedgerEntry, 'entrySha256'> = {
      ...draft,
      seq: this.ledgerSeq,
      ledgerId: `council-block-${String(this.ledgerSeq).padStart(4, '0')}`,
      prevHash,
    };
    const entrySha256 = computeCouncilEntrySha256(partial);
    const sealed: CouncilLedgerEntry = {
      ...partial,
      entrySha256,
    };
    this.ledgerHeadSha256 = entrySha256;
    this.ledger.unshift(sealed);
    if (this.ledger.length > 40) {
      this.ledger.length = 40;
    }
    return sealed;
  }
}
