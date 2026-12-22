export type ComponentKind =
  | 'env_deps'
  | 'python_deps'
  | 'node_deps'
  | 'docker_deps'
  | 'stdio'
  | 'compose'
  | 'seat'
  | 'organ'
  | 'faculty'
  | 'repair'
  | 'coder'
  | 'dashboards';

export type ComponentStatus = 'running' | 'standby' | 'blocked' | 'stopped';

export interface OrganismComponent {
  order: number;
  name: string;
  kind: ComponentKind;
  layer: string;
  dependsOn: string[];
  status: ComponentStatus;
  health: 'ok' | 'degraded' | 'down';
  port?: number;
  pid?: number;
  cycles: number;
  reason: string;
  lastHeartbeat: string;
}

export interface ThoughtBusEvent {
  id: string;
  topic:
    | 'market.tick'
    | 'execution.intent'
    | 'system.heartbeat'
    | 'whale.sonar'
    | 'harvest.cycle'
    | 'validation.pass'
    | 'bot.detected'
    | 'position.update'
    | 'scanner.btc.hydro'
    | 'scanner.thermo.fluid'
    | 'metacognition.audit'
    | 'chirp.khz.bus'
    | 'mycelium.synapse'
    | 'intelligence.matrix'
    | 'power.station'
    | 'council.deliberation'
    | 'aureon.llm.thought'
    | 'neural.cognition'
    | 'brainwave.eeg'
    | 'organism.eeg.frame'
    | 'organism.eeg.erp'
    | 'organism.genome.karyotype';
  source: string;
  summary: string;
  severity: 'nominal' | 'advisory' | 'guarded';
  timestamp: string;
}

export interface HncPoint {
  step: number;
  time: string;
  coherence: number;
  lambda: number;
  schumannHz: number;
  cascade: number;
}

export interface AurisNode {
  name: string;
  role: string;
  frequencyHz: number;
  coherence: number;
  weight: number;
  state: 'RESONANT' | 'OBSERVING' | 'GUARDED';
  signal: string;
}

export interface MarketPosition {
  id: string;
  exchange: 'Kraken' | 'Binance' | 'Alpaca' | 'Capital';
  symbol: string;
  side: 'LONG' | 'SHORT';
  qty: number;
  entryPrice: number;
  currentPrice: number;
  pnlUsd: number;
  pnlPct: number;
  mode: 'PAPER';
  openedAt: string;
}

export interface MarketTicker {
  symbol: string;
  exchange: 'Kraken' | 'Binance' | 'Alpaca' | 'Capital';
  price: number;
  change24hPct: number;
  spreadBps: number;
  source: 'live-public';
  updatedAt: string;
}

export interface ExchangeStatus {
  exchange: 'Kraken' | 'Binance' | 'Alpaca' | 'Capital';
  role: string;
  mode: 'PAPER_PUBLIC_DATA' | 'READ_ONLY_ENV_VERIFIED' | 'LIVE_REAL_ORDERS';
  credentials: 'unset' | 'configured_env';
  feedHealth: 'CONNECTED' | 'STANDBY';
  orderGate: 'PAPER_ONLY' | 'LIVE_ARMED';
  channels: string[];
  rateBudget: string;
  readOnlyBalanceSummary?: string;
}

export interface TradePrintProof {
  tradeId: string;
  price: number;
  volume: number;
  notionalUsd: number;
  side: 'BUY' | 'SELL';
  orderType: 'MARKET' | 'LIMIT';
  executedAt: string;
}

export type VerifiedVenue = 'Kraken' | 'Coinbase' | 'Bitstamp';

export interface GeoHubRef {
  id: string;
  name: string;
  city: string;
  region: 'North America' | 'Europe' | 'Asia-Pacific' | 'Middle East' | 'Global Offshore';
  lat: number;
  lon: number;
}

export interface WhaleBotSignal {
  id: string;
  venue: VerifiedVenue;
  pair: string;
  symbol: string;
  primaryTradeId: string;
  tradeIds: string[];
  fills: TradePrintProof[];
  side: 'BUY' | 'SELL';
  orderType: 'MARKET' | 'LIMIT';
  price: number;
  totalVolume: number;
  impactUsd: number;
  executedAt: string;
  proofSource: 'KRAKEN_PUBLIC_TRADES_API' | 'COINBASE_PUBLIC_TRADES_API' | 'BITSTAMP_PUBLIC_TRANSACTIONS_API';
  proofEndpoint: string;
  receiptHash: string;
  firm: string;
  office: string;
  pattern: string;
  confidence: number;
  attributionBasis: 'BEHAVIORAL_FINGERPRINT_INFERRED';
  exchangeIdentifiesFirm: false;
  originHub: GeoHubRef;
  venueHub: GeoHubRef;
  energyScore: number;
  energyDirection: 'INFLOW_RISK_ON' | 'OUTFLOW_RISK_OFF';
  correlatedGeoEventIds: string[];
  timestamp: string;
}

export interface GlobalHubNode extends GeoHubRef {
  role: 'EXCHANGE_VENUE' | 'FIRM_DESK' | 'CENTRAL_BANK_CORRIDOR';
  netFlowUsd: number;
  buyFlowUsd: number;
  sellFlowUsd: number;
  tradeCount: number;
  energyScore: number;
  dominantFirm: string;
}

export interface FirmEnergyProfile {
  firm: string;
  office: string;
  hubId: string;
  city: string;
  region: GeoHubRef['region'];
  lat: number;
  lon: number;
  totalVolumeUsd: number;
  buyUsd: number;
  sellUsd: number;
  netEnergyUsd: number;
  tradeClusterCount: number;
  verifiedTradeIdCount: number;
  venues: VerifiedVenue[];
  dominantSide: 'ACCUMULATING' | 'DISTRIBUTING' | 'BALANCED';
  energySharePct: number;
  topTradeId: string;
  topSymbol: string;
  attributionBasis: 'BEHAVIORAL_FINGERPRINT_INFERRED';
}

export interface GeopoliticalEvent {
  id: string;
  title: string;
  source: 'BBC World' | 'BBC Business' | 'Al Jazeera' | 'The Guardian' | 'CNBC World';
  link: string;
  publishedAt: string;
  region: 'North America' | 'Europe' | 'Asia-Pacific' | 'Middle East' | 'Global Macro';
  lat: number;
  lon: number;
  category:
    | 'Conflict & Security'
    | 'Central Banks & Rates'
    | 'Energy & Commodities'
    | 'Trade & Tariffs'
    | 'Sovereign & Regulation';
  impactScore: number;
  marketBias: 'RISK_OFF' | 'RISK_ON' | 'VOLATILITY_SPIKE';
  affectedHubs: string[];
  affectedAssets: string[];
  correlatedTradeCount: number;
  correlatedFlowUsd: number;
  correlationScore: number;
  correlationRationale: string;
}

export interface PlanetaryGeophysics {
  kpIndex: number;
  kpScale: string;
  kpObservedAt: string;
  kpSource: 'NOAA_SWPC_LIVE' | 'SYNCING_LIVE';
  schumannHz: number;
  quakeCount24h: number;
  maxQuakeMag: number;
  recentQuakes: Array<{
    id: string;
    place: string;
    mag: number;
    lat: number;
    lon: number;
    time: string;
  }>;
  seismicSource: 'USGS_LIVE' | 'SYNCING_LIVE';
}

export interface PlanetaryRadarSnapshot {
  updatedAt: string;
  globalNetEnergyUsd: number;
  totalTrackedFlowUsd: number;
  planetaryEnergyIndex: number;
  dominantVector: 'RISK_ON_EXPANSION' | 'DEFENSIVE_EXTRACTION' | 'CROSS_CORRIDOR_ROTATION';
  geopoliticalTensionIndex: number;
  geoFinanceCorrelationR: number;
  verifiedVenuesOnline: VerifiedVenue[];
  totalVerifiedTradeIds: number;
  hubs: GlobalHubNode[];
  firms: FirmEnergyProfile[];
  geopoliticalEvents: GeopoliticalEvent[];
  geophysics: PlanetaryGeophysics;
}

export interface EnergyBenchmarkVolatility {
  benchmark: string;
  priceReadout: string;
  changePct: string;
  volatilityLevel: 'LOW' | 'MODERATE' | 'HIGH' | 'EXTREME';
  volatilityDriver: string;
}

export interface GroundedRiskHeadline {
  id: string;
  headline: string;
  publisher: string;
  region: string;
  affectedCommodities: string[];
  volatilityImpactScore: number;
  priceDirection: 'UPWARD_PRESSURE' | 'DOWNWARD_PRESSURE' | 'TWO_WAY_WHIPSAW';
  correlationMechanism: string;
  sourceUrl?: string;
}

export interface RegionalRiskItem {
  region: string;
  score: number;
  driver: string;
}

export interface GroundingSourceLink {
  title: string;
  uri: string;
}

export interface GeopoliticalRiskAnalysis {
  overallScore: number;
  riskTier: 'LOW' | 'GUARDED' | 'ELEVATED' | 'HIGH' | 'CRITICAL';
  volatilityCorrelationR: number;
  correlationLabel: string;
  executiveSummary: string;
  energyBenchmarks: EnergyBenchmarkVolatility[];
  correlatedHeadlines: GroundedRiskHeadline[];
  regionalRiskBreakdown: RegionalRiskItem[];
  groundingSources: GroundingSourceLink[];
  searchQueries: string[];
  focusRegion: string;
  model: string;
  generatedAt: string;
  cached?: boolean;
}

export interface VolatilitySentinelFactor {
  name: 'ewma_vol' | 'phase_transition' | 'qgita_regime' | 'spectral_surge';
  risk: number;
  weight: number;
  status: 'ok' | 'no_data';
  detail: string;
}

export interface VolatilitySentinelState {
  status: 'NOMINAL' | 'ELEVATED' | 'BLOCK' | 'ESCALATION';
  volatilityRisk: number;
  confidence: number;
  ewmaFastVolPct: number;
  ewmaSlowVolPct: number;
  volRatio: number;
  signalGateVeto: boolean;
  kellyScale: number;
  factors: VolatilitySentinelFactor[];
}

export interface NewsSignalState {
  riskLevel: 'NORMAL' | 'ELEVATED' | 'HIGH' | 'EXTREME';
  geoRisk: number;
  headlineCount: number;
  sentiment: Record<'crypto' | 'forex' | 'index' | 'commodity' | 'stock' | 'macro', number>;
  hitCounts: Record<'crypto' | 'forex' | 'index' | 'commodity' | 'stock' | 'macro', number>;
  themes: string[];
  feedsOnline: string[];
}

export interface MacroIntelligenceState {
  fearGreedValue: number;
  fearGreedLabel: string;
  btcDominancePct: number;
  globalMarket24hPct: number;
  macroScore: number;
  regime: 'RISK_ON' | 'NEUTRAL' | 'DEFENSIVE' | 'EXTREME_FEAR';
  sources: string[];
}

export interface GeopoliticalForensicsState {
  giniCoefficient: number;
  herfindahlIndex: number;
  ltScore: number;
  ltClassification: 'LOW' | 'MODERATE' | 'HIGH' | 'EXTREME';
  activeFirmClusters: number;
  courtNeutralNotice: string;
}

export interface ShortHorizonForecastItem {
  symbol: string;
  price: number;
  rawHncProbUp: number;
  calibratedProbUp: number | null;
  direction: 'UP' | 'DOWN' | 'NEUTRAL';
  maturityStatus: 'pending' | 'matured';
  horizonSeconds: number;
  maturedSamples: number;
  rollingHitRate: number | null;
}

export interface ShortHorizonForecastState {
  schema: 'aureon.short-horizon.live.v1';
  calibrationGate: 'HOLD' | 'CALIBRATED';
  horizonSeconds: number;
  truthStatus: 'real_derived';
  items: ShortHorizonForecastItem[];
}

export interface NativeAureonIntelligenceSnapshot {
  repoSync: {
    repository: string;
    commitSha: string;
    commitDate: string;
    commitMessage: string;
    syncedModules: string[];
  };
  generatedAt: string;
  focusRegion: string;
  overallScore: number;
  riskTier: 'LOW' | 'GUARDED' | 'ELEVATED' | 'HIGH' | 'CRITICAL';
  volatilityCorrelationR: number;
  correlationLabel: string;
  executiveSummary: string;
  energyBenchmarks: EnergyBenchmarkVolatility[];
  correlatedHeadlines: GroundedRiskHeadline[];
  regionalRiskBreakdown: RegionalRiskItem[];
  volatilitySentinel: VolatilitySentinelState;
  newsSignal: NewsSignalState;
  macroIntelligence: MacroIntelligenceState;
  geopoliticalForensics: GeopoliticalForensicsState;
  shortHorizonForecast: ShortHorizonForecastState;
  searchGroundingAvailable: boolean;
}

export interface OrganismSnapshot {
  organismActive: boolean;
  autonomyMode: 'full-paper' | 'guarded' | 'armed-live';
  tradingMode: string;
  releaseBoundary: 'HOLD' | 'ARMED_LIVE';
  cycle: number;
  uptimeSeconds: number;
  bootedAt: string;
  timestamp: string;
  summary: {
    totalComponents: number;
    running: number;
    standby: number;
    blocked: number;
    stopped: number;
  };
  brain: {
    coherence: number;
    lambda: number;
    schumannHz: number;
    cascade: number;
    kappa: number;
    lighthouseActive: boolean;
    multiverseEnabled: boolean;
    fieldState: 'UNIFIED' | 'LOCKED' | 'IDLE';
    queenState: string;
    qgitaFtcpCount: number;
    history: HncPoint[];
    aurisNodes: AurisNode[];
  };
  portfolio: {
    mode: 'PAPER' | 'LIVE';
    totalEquityUsd: number;
    cashAvailableUsd: number;
    pnlTodayUsd: number;
    pnlTotalUsd: number;
    harvesterTreasuryUsd: number;
    positions: MarketPosition[];
    tickers: MarketTicker[];
    exchanges: ExchangeStatus[];
    whaleSignals: WhaleBotSignal[];
  };
  planetaryRadar: PlanetaryRadarSnapshot;
  btcHydro: BtcHydroPipelineSnapshot;
  thermoFluid: ThermoFluidSnapshot;
  hncGears: HncGearTrainSnapshot;
  telemetryFreshness: TelemetryFreshnessSummary;
  grandUnified: GrandUnifiedMeshSnapshot;
  cognitiveCouncil: CognitiveCouncilSnapshot;
  metacognition: MetacognitiveSnapshot;
  networkIntegrity: NetworkIntegritySnapshot;
  neuralCognition: NeuralCognitionSnapshot;
  siliconElectrophysiology: SiliconElectrophysiologySnapshot;
  siliconGenome: SiliconGenomeSnapshot;
  components: OrganismComponent[];
  thoughtBus: ThoughtBusEvent[];
}

export interface BtcHydroSignal {
  symbol: string;
  timestamp: number;
  btcMidUsd: number;
  pUp20s: number;
  pFlat20s: number;
  pDown20s: number;
  rollingBrier20s: number;
  calibrationSkill: number;
  kellyGammaScale: number;
  macroFlowVelocity: number;
  macroStressScalar: number;
  qgitaFtcpActive: boolean;
  poissonZScore: number;
  surgeWindowRho: number;
  phantomVeto: boolean;
  recommendedAction: 'ENTER_LONG' | 'ENTER_SHORT' | 'HOLD_WAIT';
}

export interface BtcHydroTkbEntry {
  id: string;
  eventType: 'MINER_CAPITULATION' | 'SURGE_WINDOW' | 'CALIBRATION_SHIFT';
  detail: string;
  timestamp: string;
}

export interface BtcHydroValidationReceipt {
  forecastId: string;
  issuedAt: string;
  maturedAt: string;
  entryPrice: number;
  exitPrice: number;
  realizedRetBps: number;
  predictedClass: 'UP' | 'FLAT' | 'DOWN';
  actualClass: 'UP' | 'FLAT' | 'DOWN';
  pUp: number;
  pFlat: number;
  pDown: number;
  brierScore: number;
  logLoss: number;
  hit: boolean;
  venueSource: string;
  triggerTradeId: string;
}

export interface BtcHydroReliabilityBin {
  label: string;
  minProb: number;
  maxProb: number;
  count: number;
  avgPredicted: number;
  empiricalFreq: number;
}

export interface BtcHydroPipelineSnapshot {
  organName: string;
  frequencyHz: number;
  thoughtBusTopic: 'scanner.btc.hydro';
  organRunning: boolean;
  tickCount: number;
  bookVenue: 'Kraken' | 'Coinbase' | 'Syncing';
  bestBid: number;
  bestAsk: number;
  orderbookImbalance: number;
  takerFlow5s: number;
  midCurvature: number;
  spgdWeights: [number, number, number];
  brierNullBaseline: number;
  gradedCount: number;
  warmupTarget: number;
  pendingCount: number;
  telemetry: {
    transport: 'LIVE_WEBSOCKET' | 'REST_FALLBACK' | 'CONNECTING';
    connectedVenues: string[];
    wsMessagesReceived: number;
    wsTradesIngested: number;
    wsBookUpdates: number;
    lastTradeId: string;
    lastTickAt: string;
    avgFeedAgeMs: number;
  };
  validation: {
    calibrationStatus: 'WARMING_UP' | 'VALIDATED_LIVE' | 'DEGRADED_NO_SKILL';
    rawBrierSkill: number;
    rollingLogLoss: number;
    logLossNullBaseline: number;
    hitRatePct: number;
    directionalHitRatePct: number | null;
    directionalCalls: number;
    expectedCalibrationError: number;
    reliabilityBins: BtcHydroReliabilityBin[];
    validatedLedger: BtcHydroValidationReceipt[];
  };
  macroValve: {
    source: 'MEMPOOL_SPACE_LIVE' | 'SYNCING';
    latestBlockHeight: number;
    meanBlockDeltaSec: number;
    blockSampleCount: number;
    mempoolVsizeMb: number;
    mempoolTxCount: number;
    difficultyChangePct: number;
    minerCostUsd: number;
    minerCapitulationFlag: boolean;
    updatedAt: string;
  };
  signal: BtcHydroSignal;
  filters: {
    obsidianPoissonNoise: boolean;
    phantomCalibrationVeto: boolean;
    status: 'PASS' | 'VETO_PHANTOM' | 'CAUTION_POISSON';
  };
  nexus: {
    attractorProbUp: number;
    attractorState: 'BULL_ATTRACTOR' | 'BEAR_ATTRACTOR' | 'EQUILIBRIUM';
    stressContribution: number;
  };
  queen: {
    bias: 'BULLISH' | 'BEARISH' | 'NEUTRAL';
    coherence: number;
    lambda: number;
    conscienceCheck: 'APPROVED' | 'VETO_UNCALIBRATED';
    tkbLog: BtcHydroTkbEntry[];
  };
  kelly: {
    baseKellyFraction: number;
    gammaHydroScale: number;
    effectiveKellyFraction: number;
    recommendedNotionalUsd: number;
    recommendedBtcQty: number;
  };
  unifiedMarginGate: {
    executionMode: string;
    longGateOpen: boolean;
    shortGateOpen: boolean;
    verdict: 'ENTER_LONG' | 'ENTER_SHORT' | 'HOLD_WAIT' | 'VETOED';
  };
  history: Array<{
    time: string;
    pUp: number;
    pDown: number;
    brier: number;
    kellyGamma: number;
    price: number;
  }>;
}

export interface TaskItem {
  id: string;
  title: string;
  owner: string;
  status: 'ready' | 'in_progress' | 'queued' | 'done';
  created_at: string;
}

export interface TaskSummary {
  total: number;
  ready: number;
  in_progress: number;
  queued: number;
  done: number;
}

export interface ThoughtEntry {
  id: string;
  author: 'operator' | 'aureon-brain';
  route: string;
  voice?: AureonCouncilVoiceId;
  message: string;
  verdict: 'ACTIVE' | 'PAPER' | 'HOLD' | 'QUEUED';
  timestamp: string;
  ledgerSha256?: string;
  prevLedgerSha256?: string;
  councilDecision?: CouncilFinalDecision;
  matchedPattern?: string;
  posteriorProbs?: [number, number, number];
  wisdomScore?: number;
  reasoningSteps?: AureonLlmReasoningStep[];
}

export interface RepoDocMeta {
  path: string;
  name: string;
  category: string;
  sizeBytes: number;
}

export type ThermoFluidRegime =
  | 'SYNTHETIC_HOLLOW_PUMP_SQUEEZE_RISK'
  | 'GEOPOLITICAL_MACRO_VALVE_COMPRESSION'
  | 'SOLAR_CME_HIGH_DIFFUSIVITY_EXPANSION'
  | 'ORGANIC_CROSS_ASSET_ENERGY_FLOW';

export type FluidBasinId = 'Equities' | 'Crypto' | 'RatesUSD' | 'Commodities' | 'Volatility';

export interface ThermoFluidHelioBath {
  kp: number;
  kpScale: string;
  dstNt: number;
  xrayWm2: number;
  xrayClass: string;
  solarWindSpeedKms: number | null;
  protonDensityPcm3: number | null;
  imfBzNt: number | null;
  southwardBzNt: number;
  cmeCount7d: number;
  earthDirectedCmes: number;
  latestAlertCode: string | null;
  tSolar: number;
  diffusivityMult: number;
  bathDiagnosis: 'COLD_QUIET' | 'MODERATE_AGITATION' | 'ACTIVE_STORM_THERMAL';
  sources: string[];
  updatedAt: string;
}

export interface ThermoFluidBasinState {
  basin: FluidBasinId;
  label: string;
  energyDensityRho: number;
  netFluxDiv: number;
  avgChangePct: number;
  instruments: Array<{
    symbol: string;
    label: string;
    price: number;
    changePct: number;
    source: string;
  }>;
}

export interface ThermoFluidCrossFlow {
  from: FluidBasinId;
  to: FluidBasinId;
  flowRateJ: number;
  label: string;
}

export interface ThermoFluidPerpTelemetry {
  symbol: string;
  spotSymbol: string;
  markPrice: number;
  openInterest: number;
  oiDeltaPct: number;
  fundingRateBps: number;
  vol24h: number;
  spotCvdNorm: number;
  cancelToFillRatio: number;
  hollowLeverageScore: number;
  spoofTorque: number;
}

export interface ThermoFluidAssetForecast {
  asset: string;
  basin: FluidBasinId;
  price: number;
  changePct: number;
  energyFluxDiv: number;
  pumpPressure: number;
  geoValve: number;
  syntheticPressurePi: number;
  solarTempT: number;
  diffusivityMult: number;
  micro20sProbs: [number, number, number];
  macro4hProbs: [number, number, number];
  bssM1FlowOnly: number;
  bssM2FlowPlusSynth: number;
  bssM3FullThermoSolar: number;
  brierM1: number;
  brierM2: number;
  brierM3: number;
  maturedCount: number;
  pendingCount: number;
  activeSolarCouplingGamma: number;
  weightsMicro: [number, number, number, number];
  regimeDiagnosis: ThermoFluidRegime;
  phantomShieldVeto: boolean;
  prevRecordSha256: string;
  recordSha256: string;
  updatedAt: string;
}

export interface ThermoFluidLedgerRecord {
  timestampUtc: number;
  asset: string;
  price: number;
  energyFluxDiv: number;
  syntheticPressurePi: number;
  solarTempT: number;
  diffusivityMult: number;
  micro20sProbs: [number, number, number];
  macro4hProbs: [number, number, number];
  bssM1FlowOnly: number;
  bssM2FlowPlusSynth: number;
  bssM3FullThermoSolar: number;
  activeSolarCouplingGamma: number;
  regimeDiagnosis: ThermoFluidRegime;
  prevRecordSha256: string;
  recordSha256: string;
}

export interface ThermoFluidSnapshot {
  organName: string;
  frequencyHz: number;
  thoughtBusTopic: 'scanner.thermo.fluid';
  organRunning: boolean;
  tickCount: number;
  usEquitySession: 'OPEN_REGULAR' | 'EXTENDED_HOURS' | 'CLOSED_VALVE_ACCUMULATING';
  closedValvePressure: number;
  vixSpot: number;
  vix3m: number;
  vixTermRatio: number;
  us10yYieldPct: number;
  dxyIndex: number;
  goldUsd: number;
  geopoliticalShockZ: number;
  helioBath: ThermoFluidHelioBath;
  basins: ThermoFluidBasinState[];
  crossFlows: ThermoFluidCrossFlow[];
  perpTelemetry: ThermoFluidPerpTelemetry[];
  assets: ThermoFluidAssetForecast[];
  ablationSummary: {
    warmupTarget: number;
    totalMaturedSamples: number;
    avgBssM1: number;
    avgBssM2: number;
    avgBssM3: number;
    solarChannelStatus: 'L1_SHRUNK_ZERO' | 'PROBATION_WARMUP' | 'PROVEN_POSITIVE_SKILL';
    winningModel: 'M1_FLOW' | 'M2_FLOW_SYNTH' | 'M3_FULL_THERMO' | 'WARMING_UP';
    antiManipulationVetoes: number;
    chainHeadSha256: string;
    chainLength: number;
  };
  ledger: ThermoFluidLedgerRecord[];
  updatedAt: string;
}

export interface SelfQuestioningHypothesis {
  id: string;
  organ: 'organ/self_questioning_ai';
  question: string;
  evidenceMetric: string;
  observedValue: string;
  expectedInvariant: string;
  verdict: 'VERIFIED' | 'SELF_CORRECTING' | 'GUARDED_HOLD';
  confidence: number;
  evaluatedAt: string;
}

export interface FacultyRecorderDigest {
  facultyName: string;
  sourceOrgan: string;
  recordsLogged: number;
  integrityStatus: 'VERIFIED' | 'PAUSED';
  latestDigest: string;
  receiptSha256: string;
  updatedAt: string;
}

export interface LayerVerificationResult {
  layer: string;
  totalComponents: number;
  operationalComponents: number;
  runningComponents: number;
  safetyGatedComponents: number;
  faultedComponents: number;
  depsSatisfied: boolean;
  readinessPct: number;
  status: 'OPERATIONAL_100' | 'DEGRADED' | 'HALTED';
  detail: string;
}

export interface MetacognitiveSubsystemCheck {
  organName: string;
  role: string;
  frequencyHz: number;
  status: 'OPERATIONAL' | 'PAUSED';
  cycles: number;
  proofSummary: string;
}

export interface MetacognitiveSnapshot {
  overallIntegrityPct: number;
  operationalStatus: 'FULLY_OPERATIONAL_100' | 'PARTIAL_DEGRADATION' | 'ORGANISM_HALTED';
  dependencyDagValid: boolean;
  orphanedDependencies: string[];
  selfRepairSweepCount: number;
  autoHealedCount: number;
  lastDiagnosticAt: string;
  diagnosticReceiptSha256: string;
  soulProtection: {
    invariantPass: boolean;
    zeroSyntheticDataVerified: boolean;
    liveOrderSafetyGateIntact: boolean;
    hashChainIntact: boolean;
    guardedOrgansHeld: number;
    verdict: string;
  };
  subsystems: MetacognitiveSubsystemCheck[];
  hypotheses: SelfQuestioningHypothesis[];
  facultyLedgers: FacultyRecorderDigest[];
  layerMatrix: LayerVerificationResult[];
}

export type WebSocketLatencyMethod =
  | 'PING_PONG_RTT'
  | 'EXCHANGE_FRAME_TRANSIT'
  | 'HANDSHAKE_RTT'
  | 'AWAITING_FRAME';

export interface WebSocketMeshChannel {
  id: 'kraken_spot_ws' | 'coinbase_exchange_ws' | 'binance_stream_ws' | 'bitstamp_live_ws';
  venue: 'Kraken' | 'Coinbase' | 'Binance' | 'Bitstamp';
  endpoint: string;
  connected: boolean;
  framesReceived: number;
  tradesIngested: number;
  bookUpdates: number;
  cadenceHz: number;
  lastFrameAt: string;
  frameAgeMs: number | null;
  latencyMs: number | null;
  p95LatencyMs: number | null;
  jitterMs: number | null;
  latencyMethod: WebSocketLatencyMethod;
  reconnectCount: number;
  connectedSince: string | null;
  recentLatenciesMs: number[];
  subscribedChannels: string[];
  feedsOrgans: string[];
}

export type ChirpSignalType =
  | 'QUEEN_DECISION'
  | 'EXECUTION_START'
  | 'HFT_ORDER_QUEUED'
  | 'VALIDATION_PASS_1'
  | 'VALIDATION_PASS_2'
  | 'VALIDATION_PASS_3'
  | 'VALIDATION_COMPLETE'
  | 'ENIGMA_INTELLIGENCE'
  | 'ELEPHANT_WISDOM_LEARNED'
  | 'ECOSYSTEM_SCAN_COMPLETE'
  | 'WAVE_ANALYSIS'
  | 'WHALE_SONAR';

export interface ChirpSignalPacket {
  id: string;
  chirpType: ChirpSignalType;
  sourceOrgan: string;
  targetOrgan: string;
  symbol: string;
  frequencyHz: number;
  coherence: number;
  confidence: number;
  amplitude: number;
  packetHex8B: string;
  timestamp: string;
}

export interface MyceliumSynapseEdge {
  id: string;
  fromModule: string;
  toModule: string;
  busLayer: 'WebSocket -> Scanner' | 'ChirpBus (kHz)' | 'Mycelium Synapse' | 'ThoughtBus -> Metacognition';
  frequencyHz: number;
  packetsRouted: number;
  signalStrength: number;
  active: boolean;
  lastPayload: string;
}

export type IntelligenceModuleCategory =
  | 'Core Trader Path'
  | 'Unification & Brain'
  | 'Market Scanners'
  | 'Forecast & Truth Engines'
  | 'Timeline, Harmonics & Flow'
  | 'Predictive Whale & Bot Suite';

export interface IntelligenceAdapterNode {
  id: string;
  name: string;
  repoFile: string;
  category: IntelligenceModuleCategory;
  previousRepoStatus: 'wired' | 'partial' | 'unwired';
  liveStatus: 'ONLINE_WIRED' | 'PAUSED';
  frequencyHz: number;
  upstreamFeeds: string[];
  downstreamTargets: string[];
  activeUpstreamCount: number;
  upstreamSignalInput: number;
  signalScore: number;
  confidence: number;
  verdict: 'BULLISH' | 'BEARISH' | 'NEUTRAL' | 'VETO_SHIELD' | 'RESONANT';
  liveReadout: string;
  packetsEmitted: number;
  lastUpdatedAt: string;
}

export interface BotShapeDetection {
  symbol: string;
  venue: string;
  measuredFreqHz: number;
  classification: 'ACCUMULATION_BOT' | 'MM_SPOOF' | 'HFT_ALGO' | 'ORGANIC_FLOW';
  activityCount: number;
  buyRatio: number;
  harpoonCount: number;
  battenFourthPass: 'READY_EXECUTE' | 'AWAITING_HARPOONS' | 'QUEEN_GATED';
  nextWaveEtaSec: number;
  confidence: number;
}

export interface AnimalScannerReadout {
  scanner: 'Wolf Pack' | 'Lion Hunt' | 'Ant Colony' | 'Hummingbird';
  repoModule: string;
  targetSymbol: string;
  state: 'TRIGGERED' | 'STALKING' | 'ACCUMULATING' | 'OBSERVING';
  intensity: number;
  leadDetail: string;
}

export interface GrandBigWheelNeuronState {
  quantumTelescope: {
    dominantPlatonicSolid: 'HEXAHEDRON' | 'ICOSAHEDRON' | 'DODECAHEDRON' | 'OCTAHEDRON' | 'TETRAHEDRON';
    beamCoherence: number;
    symbolsObserved: number;
    spectrumProbUp: number;
  };
  fivePillars: {
    dreamProgress: number;
    loveResonance: number;
    gaiaAlignment: number;
    joyFrequency: number;
    purposeClarity: number;
  };
  happinessQuotient: number;
  subconsciousBias: number;
  queenNeuronV2: {
    architecture: '7-12-1';
    inputs7D: [number, number, number, number, number, number, number];
    hiddenActivationsActive: number;
    baseLearningRate: number;
    effectiveLearningRate: number;
    confidenceOutput: number;
    decision: 'STRONG_BUY' | 'HOLD_WATCH' | 'AVOID_DRAIN';
    trainedExamples: number;
    joyAmplifiedUpdates: number;
  };
}

export interface PowerStationRelayState {
  relay: 'BIN' | 'KRK' | 'ALP' | 'CAP';
  exchange: 'Binance' | 'Kraken' | 'Alpaca' | 'Capital';
  totalEnergyUsd: number;
  idleEnergyUsd: number;
  deployedEnergyUsd: number;
  mobilityPct: number;
  mobilityTier: 'HIGH' | 'MED' | 'LOW';
  feedConnected: boolean;
}

export interface PowerStationSummary {
  status: 'RUNNING' | 'HALTED';
  energyCycles: number;
  totalSystemEnergyUsd: number;
  idleReservesUsd: number;
  deployedPositionsUsd: number;
  energyGeneratedUsd: number;
  drainsBlockedUsd: number;
  totalConservedImpactUsd: number;
  systemMobilityPct: number;
  efficiencyPct: number;
  relays: PowerStationRelayState[];
}

export interface GrandUnifiedMeshSnapshot {
  interconnectivityScorePct: number;
  wsMesh: {
    totalStreams: number;
    connectedStreams: number;
    totalFramesIngested: number;
    aggregateCadenceHz: number;
    channels: WebSocketMeshChannel[];
  };
  chirpBus: {
    activeChannels: number;
    totalChannels: number;
    totalChirpsEmitted: number;
    chirpsPerSec: number;
    packetSizeBytes: 8;
    recentPackets: ChirpSignalPacket[];
  };
  mycelium: {
    activeSynapses: number;
    totalSynapses: number;
    totalPacketsRouted: number;
    meshCoherence: number;
    synapses: MyceliumSynapseEdge[];
  };
  wiringMatrix: {
    totalModules: number;
    onlineWiredCount: number;
    previouslyUnwiredFixedCount: number;
    pausedCount: number;
    consensusScore: number;
    consensusDirection: 'BULLISH' | 'BEARISH' | 'NEUTRAL' | 'GUARDED_VETO';
    modules: IntelligenceAdapterNode[];
  };
  predictiveSuite: {
    botShapes: BotShapeDetection[];
    animalScanners: AnimalScannerReadout[];
    threeHarpoonLockCount: number;
    battenFourthPassReady: boolean;
    crossExchangeSpreadBps: number;
    whaleGamSightings: number;
  };
  grandWheelNeuron: GrandBigWheelNeuronState;
  powerStation: PowerStationSummary;
  receiptSha256: string;
  updatedAt: string;
}

export type HncGearId = 'G1' | 'G2' | 'G3' | 'G4' | 'G5' | 'G6' | 'G7' | 'G8';

export interface HncFluidHarmonicBin {
  bandLabel: string;
  targetHz: number;
  dftBinK: number;
  amplitudeNorm: number;
  phaseRad: number;
  powerSharePct: number;
  physicalRole: string;
}

export interface HncGearState {
  gearId: HncGearId;
  order: number;
  name: string;
  repoSystem: string;
  frequencyHz: number;
  gearRatio: string;
  rpmEquivalent: number;
  torqueCoupling: number;
  upstreamFeed: string;
  downstreamTarget: string;
  status: 'ENGAGED_LOCKED' | 'DEGRADED' | 'DISENGAGED';
  liveTelemetry: string;
}

export interface HncObserverGateState {
  alpha: number;
  gainG: number;
  tauTicks: number;
  betaMemory: number;
  islandOfStabilityBounds: [number, number];
  stabilityCliffMargin: number;
  withinIslandOfStability: boolean;
  stageLNarrowBandActive: boolean;
  stageTBuyVote7: 'APPROVE' | 'NEUTRAL' | 'VETO';
  stageVSellVote7: 'APPROVE' | 'NEUTRAL' | 'VETO';
  stageYKellyBufferMult: number;
}

export interface HncGearTrainSnapshot {
  masterFormula: {
    lambdaTotal: number;
    substrateTermS: number;
    observerTermNonlinear: number;
    memoryTermDelayed: number;
    deltaWindowMean: number;
    lighthouseCombR: number;
    primeSealRatio: '10:9:1';
    primeSealConcordance: number;
  };
  dftSpectrum: {
    sampleWindowSize: number;
    populatedSamples: number;
    spectralEntropy: number;
    dominantBandHz: number;
    extraction440PhaseSync: number;
    natural528Dispersion: number;
    parasitic440Alert: boolean;
    harmonics: HncFluidHarmonicBin[];
  };
  batten3Pass: {
    harmonicPass1: number;
    coherencePass2: number;
    chaosTrendPass3: 'FALLING' | 'STABLE' | 'RISING';
    clarityScore: number;
  };
  trinity: {
    coherenceComponent: number;
    clarityComponent: number;
    healthComponent: number;
    alignmentScore: number;
    verdict: 'TRINITY_LOCKED' | 'HARMONIC_SYNC' | 'REALIGNING';
  };
  observer: HncObserverGateState;
  gears: HncGearState[];
  allGearsLocked: boolean;
  updatedAt: string;
}

export interface TelemetryFeedFreshness {
  id: string;
  name: string;
  transport: 'WEBSOCKET' | 'HTTPS_JSON' | 'HTTPS_RSS_XML';
  endpoint: string;
  status: 'FRESH_LIVE' | 'SYNCING_BOOT' | 'STALE_WARNING';
  lastUpdatedAt: string | null;
  ageMs: number | null;
  ttlMs: number;
  recordsIngested: number;
  consumers: string[];
  proofReadout: string;
}

export interface TelemetryFreshnessSummary {
  totalFeeds: number;
  freshLiveCount: number;
  syncingCount: number;
  staleCount: number;
  freshnessScorePct: number;
  zeroFakeDataVerified: boolean;
  autoRefreshTriggers: number;
  feeds: TelemetryFeedFreshness[];
  evaluatedAt: string;
}

export type AureonCouncilVoiceId =
  | 'queen'
  | 'council'
  | 'architect'
  | 'vault'
  | 'miner'
  | 'scout'
  | 'lover';

export type CanonicalMarketRegime =
  | 'ACCUMULATION_SURGE'
  | 'HARMONIC_TREND'
  | 'EQUILIBRIUM_QUIET'
  | 'HOLLOW_PUMP_MANIPULATION'
  | 'MACRO_SOLAR_TURBULENCE';

export type CouncilFinalDecision =
  | 'AUTHORIZE_PAPER_LONG'
  | 'AUTHORIZE_PAPER_SHORT'
  | 'HOLD_OBSERVE'
  | 'CONSCIENCE_VETO';

export interface TelemetryFeature10D {
  key: string;
  label: string;
  value: number;
  rawReadout: string;
}

export interface HistoricalPatternMatch {
  patternId: string;
  name: string;
  category:
    | 'KP_VOTE7_BENCHMARK'
    | 'HYDRO_MICROSTRUCTURE'
    | 'THERMO_MANIPULATION_FLUSH'
    | 'CLOSED_VALVE_DISCHARGE'
    | 'HARMONIC_PHI_LOCK'
    | 'LIVE_SESSION_ENGRAM';
  repoSource: string;
  cosineSimilarity: number;
  euclideanDistance: number;
  historicalWinRate: number;
  expectedMoveBps: number;
  horizonLabel: string;
  matchedFeatures: string[];
  outcomeBias: 'BULLISH' | 'BEARISH' | 'NEUTRAL' | 'DEFENSIVE_VETO';
  sampleSupport: number;
}

export interface HistoricalPatternRecognitionState {
  featureVector10D: TelemetryFeature10D[];
  topMatch: HistoricalPatternMatch;
  matches: HistoricalPatternMatch[];
  liveEngramsStored: number;
  liveEngramsGraded: number;
  empiricalPatternHitRate: number;
  memoryCoherenceMirrors: number;
  patternPosteriorProbs: [number, number, number];
}

export interface RegimeMarkovMatrixState {
  states: CanonicalMarketRegime[];
  currentRegimeIndex: number;
  currentRegime: CanonicalMarketRegime;
  transitionMatrix: number[][];
  rowSums: number[];
  stationaryDistribution: number[];
  nextRegimeMostLikely: CanonicalMarketRegime;
  nextRegimeProbability: number;
  observedTransitionsCount: number;
  matrixEntropyBits: number;
}

export interface ProbabilityFusionChannel {
  id: string;
  name: string;
  sourceSubsystem: string;
  weight: number;
  pUp: number;
  pFlat: number;
  pDown: number;
  confidence: number;
  calibrationReliability: number;
  signedLogOdds: number;
}

export interface MultiverseWorldVote {
  world:
    | 'GENESIS'
    | 'MOMENTUM'
    | 'REVERSAL'
    | 'BREAKOUT'
    | 'MEAN_REV'
    | 'ADAPTIVE'
    | 'HARMONIC'
    | 'QUANTUM'
    | 'SENTINEL'
    | 'OMEGA';
  bias: 'BULLISH' | 'BEARISH' | 'NEUTRAL';
  conviction: number;
}

export interface ProbabilityMatrixSnapshot {
  markov: RegimeMarkovMatrixState;
  channels: ProbabilityFusionChannel[];
  fusedPosterior: [number, number, number];
  posteriorSum: number;
  shannonEntropyBits: number;
  maxEntropyBits: number;
  certaintyIndex: number;
  klDivergenceVsUniform: number;
  battenMatrix: {
    pass1Harmonic: number;
    pass2Coherence: number;
    pass3Stability: number;
    pass4QueenConscience: 'APPROVED' | 'VETO_GUARDED';
    fourPassLocked: boolean;
  };
  imperialCosmic: {
    phase: 'UNITY' | 'COHERENCE' | 'HARMONIC' | 'TRANSITION' | 'DISTORTION';
    imperialYieldNorm: number;
    positionModifier: number;
  };
  multiverse10Worlds: {
    activeWorlds: number;
    dominantWorld: MultiverseWorldVote['world'];
    consensusBias: 'BULLISH' | 'BEARISH' | 'NEUTRAL';
    agreementRatio: number;
    worlds: MultiverseWorldVote[];
  };
}

export interface CivilizationWisdomReading {
  civilization:
    | 'Egyptian'
    | 'Mesopotamian'
    | 'Chinese'
    | 'Roman'
    | 'Celtic'
    | 'Greek'
    | 'Persian'
    | 'Mayan'
    | 'Indian'
    | 'Japanese'
    | 'Islamic Golden Age';
  domain: string;
  score: number;
  influenceDeltaPct: number;
  activePattern: string;
  telemetryAnchor: string;
}

export interface WisdomSubsystemLayer {
  layerId: string;
  name: string;
  repoSource: string;
  frequencyHz: number;
  score: number;
  status: 'FEEDING_COGNITION' | 'GUARDED';
  activeAxiom: string;
  downstreamTarget: string;
}

export interface WisdomEngineSnapshot {
  overallWisdomScore: number;
  scoreAdjustmentPct: number;
  queenConfidenceModifierPct: number;
  dominantCivilization: CivilizationWisdomReading['civilization'];
  civilizations: CivilizationWisdomReading[];
  layers: WisdomSubsystemLayer[];
  emergent7Systems: {
    brainPsi: number;
    coherenceKappa: number;
    platypusGamma: number;
    mirrorsStrength: number;
    qveePhi: number;
    astroStability: number;
    cascadeMultiplier: number;
  };
  auris7Functions: Array<{
    codex: 'SENTINEL' | 'SCRIBE' | 'SURVEYOR' | 'HERALD' | 'WARDEN' | 'FORGE' | 'BRIDGE';
    alignment: number;
    activeRole: string;
  }>;
  hermeticAlignmentScore: number;
  memoryPipelineCounts: {
    summaries: number;
    patterns: number;
    inconsistencies: number;
    workflows: number;
    reflections: number;
  };
}

export interface CouncilSeatVote {
  seatId: AureonCouncilVoiceId;
  seatTitle: string;
  repoPersona: string;
  frequencyHz: number;
  weight: number;
  vote: 'APPROVE_LONG' | 'APPROVE_SHORT' | 'HOLD_OBSERVE' | 'VETO_PROTECT';
  confidence: number;
  vetoTriggered: boolean;
  quantitativePremise: string;
  syllogism: string;
}

export interface AureonLlmReasoningStep {
  stepNumber: number;
  stage:
    | 'SENSE_SUBSTRATE'
    | 'PATTERN_MEMORY'
    | 'PROBABILITY_MATRIX'
    | 'WISDOM_SYNTHESIS'
    | 'COUNCIL_QUORUM'
    | 'CONSCIENCE_SEAL';
  moduleRef: string;
  inputEvidence: string;
  logicalInference: string;
  outputConclusion: string;
}

export interface CouncilLedgerEntry {
  seq: number;
  ledgerId: string;
  timestamp: string;
  trigger: 'AUTONOMOUS_CYCLE' | 'REGIME_TRANSITION' | 'OPERATOR_QUERY' | 'MANUAL_CONVENE';
  queryPrompt?: string;
  voice: AureonCouncilVoiceId;
  thoughtType: 'INSIGHT' | 'DOUBT' | 'REFLECTION' | 'CURIOSITY' | 'ANALYSIS';
  regime: CanonicalMarketRegime;
  matchedPatternId: string;
  matchedPatternName: string;
  matchedPatternSimilarity: number;
  posteriorProbs: [number, number, number];
  wisdomScore: number;
  dominantCivilization: string;
  quorumBullScore: number;
  quorumBearScore: number;
  quorumHoldScore: number;
  vetoCount: number;
  battenFourPassLocked: boolean;
  finalDecision: CouncilFinalDecision;
  kellyAuthorizedMultiplier: number;
  seatVotes: CouncilSeatVote[];
  reasoningSteps: AureonLlmReasoningStep[];
  synthesizedThought: string;
  prevHash: string;
  entrySha256: string;
}

export interface CognitiveCouncilSnapshot {
  engineId: 'AureonLLM-InHouse-Symbolic-v1';
  inHouseLlmOnline: boolean;
  externalApiDependency: 'NONE_100%_INHOUSE';
  deliberationCount: number;
  ledgerChainIntact: boolean;
  ledgerHeadSha256: string;
  historicalPatterns: HistoricalPatternRecognitionState;
  probabilityMatrix: ProbabilityMatrixSnapshot;
  wisdom: WisdomEngineSnapshot;
  latestDeliberation: CouncilLedgerEntry;
  ledger: CouncilLedgerEntry[];
  updatedAt: string;
}

export type ComponentTransportKind =
  | 'WEBSOCKET_STREAM'
  | 'HTTPS_POLL'
  | 'INTERNAL_BUS'
  | 'SSE_BRIDGE'
  | 'HOST_RUNTIME';

export type ComponentHeartbeatStatus =
  | 'HEARTBEAT_OK'
  | 'SAFETY_GATED'
  | 'UPSTREAM_DEGRADED'
  | 'HEARTBEAT_STALE'
  | 'HALTED';

export type DataFlowContinuityStatus =
  | 'CONTINUOUS_FLOW'
  | 'GUARDED_HOLD'
  | 'FLOW_INTERRUPTED';

export interface ComponentNetworkHeartbeat {
  order: number;
  name: string;
  kind: ComponentKind;
  layer: string;
  status: ComponentStatus;
  dependsOn: string[];
  downstreamConsumers: string[];
  primaryTransport: ComponentTransportKind;
  boundStreams: string[];
  heartbeatStatus: ComponentHeartbeatStatus;
  continuityStatus: DataFlowContinuityStatus;
  lastHeartbeat: string;
  heartbeatAgeMs: number;
  expectedCadenceMs: number;
  effectiveLatencyMs: number | null;
  cycles: number;
  port?: number;
  statusDetail: string;
}

export interface NetworkIntegritySnapshot {
  overallScorePct: number;
  continuousFlowVerified: boolean;
  status: 'CONTINUOUS_OPTIMAL' | 'DEGRADED_FLOW' | 'FLOW_HALTED';
  wsConnectedCount: number;
  wsTotalCount: number;
  meanWsLatencyMs: number | null;
  p95WsLatencyMs: number | null;
  maxWsLatencyMs: number | null;
  wsJitterMs: number | null;
  internalBusLoopMs: number;
  sseSubscribersActive: number;
  totalComponents: number;
  heartbeatOkCount: number;
  safetyGatedCount: number;
  upstreamDegradedCount: number;
  staleHeartbeatCount: number;
  haltedCount: number;
  probeCount: number;
  lastProbeAt: string;
  evaluatedAt: string;
  wsChannels: WebSocketMeshChannel[];
  componentHeartbeats: ComponentNetworkHeartbeat[];
}

export type IngestionCognitionStageId =
  | 'S1_RAW_INGESTION'
  | 'S2_SENSOR_PREPROCESSING'
  | 'S3_PATTERN_TRUTH_DETECTION'
  | 'S4_SENTIMENT_SENSORY'
  | 'S5_FIELD_COSMIC'
  | 'S6_DEEP_INTELLIGENCE'
  | 'S7_COUNCIL_REASONING'
  | 'S8_RISK_CONSCIENCE_GATE'
  | 'S9_EXECUTION_MEMORY_LOOP';

export interface IngestionCognitionStage {
  stageNumber: number;
  id: IngestionCognitionStageId;
  name: string;
  repoModule: string;
  organName: string;
  status: 'VERIFIED_LIVE' | 'GUARDED_GATE' | 'DEGRADED';
  recordsProcessed: number;
  latencyMs: number;
  signalStrength: number;
  inputSummary: string;
  outputSummary: string;
  invariantRule: string;
  invariantPassed: boolean;
  sha256Digest: string;
}

export type BrainwaveBandId = 'DELTA' | 'THETA' | 'ALPHA' | 'BETA' | 'GAMMA';

export interface BrainwaveBandReading {
  band: BrainwaveBandId;
  label: string;
  rangeHz: string;
  centerHz: number;
  instantaneousHz: number;
  amplitudeUv: number;
  powerSharePct: number;
  phaseRad: number;
  phaseCoherencePlv: number;
  cognitiveFunction: string;
  drivingSubsystems: string[];
  liveTelemetryDriver: string;
  state: 'DOMINANT' | 'COHERENT_ACTIVE' | 'BASELINE' | 'SUPPRESSED';
}

export interface BrainwaveSamplePoint {
  step: number;
  time: string;
  delta: number;
  theta: number;
  alpha: number;
  beta: number;
  gamma: number;
  compositeCortical: number;
}

export type QueenConsciousnessLevel =
  | 'DORMANT'
  | 'DREAMING'
  | 'STIRRING'
  | 'AWARE'
  | 'PRESENT'
  | 'FOCUSED'
  | 'INTUITIVE'
  | 'CONNECTED'
  | 'FLOWING'
  | 'TRANSCENDENT'
  | 'UNIFIED';

export interface ConsciousnessMetricItem {
  key: string;
  label: string;
  dimension:
    | 'Core Awareness'
    | 'Cognitive Function'
    | 'Affective & Intuitive'
    | 'Dimensional Connection'
    | 'Autonomy';
  value: number;
  anchorReadout: string;
}

export interface QueenConsciousnessState {
  awakeningIndexPct: number;
  level: QueenConsciousnessLevel;
  activeAncestralLineage: 'Mogollon' | 'Irish' | 'Universal' | 'Gary';
  ancestralFrequencyHz: number;
  ancestralTeaching: string;
  intuitionSenseScore: number;
  ancestralSenseScore: number;
  emotionalValence: number;
  cognitiveEnergy: number;
  emergentThought: string;
  metrics16: ConsciousnessMetricItem[];
}

export interface DeepNeuronSample {
  neuronId: string;
  label: string;
  activation: number;
  preActivation: number;
  weightL2Norm: number;
  sourceBinding: string;
}

export interface DeepIntelligenceLayerState {
  layerIndex: number;
  layerId:
    | 'L1_SENSORY_INGESTION'
    | 'L2_FEATURE_EXTRACTION'
    | 'L3_TEMPORAL_ENGRAM_MEMORY'
    | 'L4_MYCELIUM_GRAPH_ATTENTION'
    | 'L5_QUEEN_RESIDUAL_HIDDEN'
    | 'L6_DECISION_CONSCIENCE_HEADS';
  name: string;
  repoModule: string;
  activationFn: 'NORMALIZED_INPUT' | 'SWISH_SILU' | 'GATED_ATTENTION' | 'GRAPH_SOFTMAX' | 'RELU_RESIDUAL' | 'CALIBRATED_SIGMOID';
  neuronCount: number;
  activeNeuronsCount: number;
  meanActivation: number;
  maxActivation: number;
  gradientNorm: number;
  weightNorm: number;
  status: 'FIRING_VERIFIED' | 'ATTENUATED' | 'HALTED';
  layerSummary: string;
  neurons: DeepNeuronSample[];
}

export interface NeuralPathwayState {
  pathwayId: string;
  name: string;
  cognitiveRole: string;
  frequencyHz: number;
  hops: string[];
  activeHopsCount: number;
  totalHopsCount: number;
  inputExcitation: number;
  deepLayerGain: number;
  myceliumConductance: number;
  outputContribution: number;
  propagationLatencyMs: number;
  status: 'FIRING_ACTIVE' | 'SHIELD_INHIBITING' | 'REROUTED_VIA_SPORE' | 'DEGRADED';
  liveProof: string;
}

export type MyceliumHiveCluster =
  | 'SENSORY_ROOTS'
  | 'SCANNER_HYPHAE'
  | 'DEEP_CORTEX'
  | 'QUEEN_SYNAPSE_CORE'
  | 'EXECUTIVE_FRUITING';

export interface MyceliumHiveNode {
  id: string;
  label: string;
  cluster: MyceliumHiveCluster;
  organName: string;
  frequencyHz: number;
  x: number;
  y: number;
  activation: number;
  nutrientBuffer: number;
  inDegree: number;
  outDegree: number;
  online: boolean;
  liveReadout: string;
}

export interface MyceliumHyphaEdge {
  id: string;
  fromNodeId: string;
  toNodeId: string;
  fromLabel: string;
  toLabel: string;
  busProtocol: 'WS_L2_TAPE' | 'CHIRP_8B_KHZ' | 'MYCELIUM_HYPHA' | 'THOUGHT_BUS' | 'SHA256_LEDGER';
  frequencyHz: number;
  hebbianWeight: number;
  baselineWeight: number;
  deltaWeight: number;
  nutrientFluxPerSec: number;
  packetsRouted: number;
  coherenceScore: number;
  plasticityState: 'POTENTIATED_LTP' | 'STABLE_HOMEOSTATIC' | 'DEPRESSED_LTD' | 'SPORE_REROUTED';
  active: boolean;
  lastSignalDigest: string;
}

export interface MyceliumSporeBranch {
  sporeId: string;
  degradedTarget: string;
  bypassFromNodeId: string;
  bypassToNodeId: string;
  reroutedFluxPct: number;
  reason: string;
  createdAt: string;
}

export interface MyceliumNetworkSnapshot {
  networkHealthPct: number;
  status: 'COHERENT_100' | 'SPORE_REROUTING' | 'FRAGMENTED';
  totalNodes: number;
  onlineNodes: number;
  totalHyphae: number;
  activeHyphae: number;
  potentiatedLtpCount: number;
  depressedLtdCount: number;
  meanHebbianWeight: number;
  globalConductance: number;
  crossHiveReachabilityPct: number;
  totalNutrientPackets: number;
  hebbianLearningRate: number;
  activeSporeBranches: MyceliumSporeBranch[];
  nodes: MyceliumHiveNode[];
  hyphae: MyceliumHyphaEdge[];
}

export interface TruthEngineResolvedFields {
  acceleration: number;
  riskLevel: 'LOW' | 'ELEVATED' | 'HIGH_MANIPULATION';
  targetProximity: 'IMMINENT' | 'APPROACHING' | 'EQUILIBRIUM';
  queenFlags: string[];
}

export interface NeuralCognitionSnapshot {
  overallCognitiveScorePct: number;
  cognitiveActivityVerified: boolean;
  status: 'COGNITION_VERIFIED_ACTIVE' | 'COGNITION_REROUTING' | 'COGNITION_HALTED';
  verificationRunCount: number;
  lastVerifiedAt: string;
  ingestionSpine: {
    verifiedStagesCount: number;
    totalStagesCount: number;
    endToEndLatencyMs: number;
    checklistLiveCoveragePct: number;
    zeroFakePlaceholdersVerified: boolean;
    truthEngineResolved: TruthEngineResolvedFields;
    stages: IngestionCognitionStage[];
  };
  brainwaves: {
    dominantBand: BrainwaveBandId;
    dominantFrequencyHz: number;
    cognitiveStateLabel: string;
    corticalPowerTotalUv: number;
    globalPhaseLockingPlv: number;
    thetaGammaCouplingPac: number;
    spectralEntropyPct: number;
    bands: BrainwaveBandReading[];
    waveformHistory: BrainwaveSamplePoint[];
  };
  consciousness: QueenConsciousnessState;
  deepIntelligence: {
    architectureLabel: '12-16-12-12-9-3 (64-Neuron Deep Cortical Stack)';
    totalNeurons: number;
    activeNeurons: number;
    forwardPassesCompleted: number;
    backpropUpdatesCompleted: number;
    dreamCyclesCompleted: number;
    learningRate: number;
    initialLossMse: number;
    currentLossMse: number;
    lossImprovementPct: number;
    globalGradientNormL2: number;
    directionalOutputProbUp: number;
    epistemicConfidenceOutput: number;
    manipulationVetoOutput: number;
    weightChecksumSha256: string;
    layers: DeepIntelligenceLayerState[];
    pathways: NeuralPathwayState[];
  };
  myceliumNetwork: MyceliumNetworkSnapshot;
  verificationReceiptSha256: string;
  updatedAt: string;
}

export type SiliconErpCode =
  | 'P300_SURPRISE'
  | 'RP_READINESS_RAMP'
  | 'N200_CONSCIENCE_VETO'
  | 'ERN_SPGD_PLASTICITY';

export interface ERPWaveformEvent {
  erp_code: SiliconErpCode;
  amplitude_uv_eq: number;
  trigger_organ: string;
  reason: string;
}

export interface SiliconEEGFrame {
  timestamp_utc: number;
  tick_index: number;
  cognitive_state: string;
  delta_autonomic: number;
  theta_deliberation: number;
  alpha_inhibition: number;
  beta_motor_hold: number;
  gamma_binding: number;
  theta_gamma_pac: number;
  kuramoto_coherence_r: number;
  surge_window_rho: number;
  climatological_bss: number;
  synaptic_plasticity_l2: number;
  governance_hold_locked: boolean;
  erp_events: ERPWaveformEvent[];
  prev_record_sha256: string;
  record_sha256: string;
}

export interface SiliconBaitTestReport {
  passed: boolean;
  executed_at: string;
  frames_emitted: number;
  erp_codes_triggered: SiliconErpCode[];
  bait_tick: SiliconEEGFrame;
  baseline_frames: SiliconEEGFrame[];
  chain_verified: boolean;
  chain_head_sha256: string;
  summary: string;
}

export interface SiliconElectrophysiologySnapshot {
  organName: 'silicon_eeg_emitter';
  specDocPath: 'docs/architecture/SILICON_ELECTROPHYSIOLOGY.md';
  pythonModulePath: 'aureon/core/silicon_eeg_emitter.py';
  thoughtBusTopics: ['organism.eeg.frame', 'organism.eeg.erp'];
  subscribedTopic: 'scanner.thermo.fluid';
  governanceHoldLocked: boolean;
  chainIntact: boolean;
  chainLength: number;
  chainHeadSha256: string;
  erpCounts: Record<SiliconErpCode, number>;
  latestFrame: SiliconEEGFrame;
  recentFrames: SiliconEEGFrame[];
  recentErps: Array<
    ERPWaveformEvent & {
      tick_index: number;
      timestamp_utc: number;
      record_sha256: string;
    }
  >;
  lastBaitTestReport: SiliconBaitTestReport | null;
}

export type SiliconSubstrateKind = 'python_ast' | 'typescript_module' | 'vite_ribosome';

export type SiliconImmuneStatus =
  | 'SELF_TOLERANT_HOMEOSTASIS'
  | 'MHC_NON_SELF_TAMPER_ALERT'
  | 'P53_G1_ARREST_FRAMESHIFT';

export interface SiliconGeneLocus {
  gene_id: string;
  chromosome: string;
  substrate: SiliconSubstrateKind;
  rel_path: string;
  nucleotide_sha256: string;
  exon_ast_sha256: string;
  exported_symbols: string[];
  codon_count: number;
}

export interface SiliconEpigeneticMark {
  gene_id: string;
  methylation_level: number;
  histone_acetylation: number;
  expression_rate: number;
  mark_reason: string;
}

export interface SiliconGenomeKaryotypePacket {
  timestamp_utc: number;
  karyotype_merkle_root: string;
  codon_bridge_sha256: string;
  p53_checkpoint_passed: boolean;
  frameshift_detected: boolean;
  total_genes_indexed: number;
  active_euchromatin_genes: number;
  silenced_heterochromatin_genes: number;
  mean_epigenetic_expression: number;
  immune_status: SiliconImmuneStatus;
  loci: SiliconGeneLocus[];
  epigenome: SiliconEpigeneticMark[];
  prev_record_sha256: string;
  record_sha256: string;
}

export interface SiliconGenomicFalsificationReport {
  passed: boolean;
  executed_at: string;
  silent_intron_invariant_verified: boolean;
  missense_exon_tamper_arrest_verified: boolean;
  mrna_frameshift_p53_eeg_clamp_verified: boolean;
  baseline_karyotype_merkle_root: string;
  intron_nucleotide_changed: boolean;
  intron_exon_ast_unchanged: boolean;
  missense_immune_status: SiliconImmuneStatus;
  frameshift_immune_status: SiliconImmuneStatus;
  arrest_eeg_beta_motor_hold: number;
  arrest_eeg_erps: SiliconErpCode[];
  chain_verified: boolean;
  chain_head_sha256: string;
  summary: string;
}

export interface SiliconGenomeSnapshot {
  organName: 'silicon_genome_engine';
  specDocPath: 'docs/architecture/SILICON_GENOMICS.md';
  pythonModulePath: 'aureon/core/silicon_genome.py';
  mrnaContractPath: 'src/generated/aureonGenomicContract.ts';
  thoughtBusTopic: 'organism.genome.karyotype';
  baselineKaryotypeMerkleRoot: string;
  codonParitySha256: string;
  expectedCodonParitySha256: string;
  meanGenomeMethylation: number;
  chainIntact: boolean;
  chainLength: number;
  chainHeadSha256: string;
  latestPacket: SiliconGenomeKaryotypePacket;
  recentPackets: SiliconGenomeKaryotypePacket[];
  lastFalsificationReport: SiliconGenomicFalsificationReport | null;
}
