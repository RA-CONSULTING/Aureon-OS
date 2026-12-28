import test from 'node:test';
import assert from 'node:assert/strict';
import {
  CANONICAL_LAYERS,
  computeTelemetryAurisNodes,
  evaluateLayerReadinessMatrix,
  validateDependencyDag,
} from '../engines/metacognitionEngine';
import {
  encodeChirpPacket8B,
  INTELLIGENCE_ADAPTER_SPECS,
} from '../engines/grandUnifiedNexusEngine';
import { AureonOrganismEngine } from '../engines/organismEngine';
import { verifyCouncilLedgerChain } from '../engines/aureonCognitiveCouncilEngine';

test('telemetry-driven Auris 9-node lattice produces deterministic resonant/observing states without synthetic drift', () => {
  const nodes = computeTelemetryAurisNodes({
    organismActive: true,
    baseCoherence: 0.935,
    lambda: 1.38,
    takerFlow5s: 0.62,
    orderbookImbalance: 0.15,
    btcSpreadBps: 1.2,
    surgeWindowRho: 0.86,
    macroStressScalar: 0.12,
    vixTermRatio: 0.98,
    tSolar: 0.14,
    wsOnlineCount: 4,
    phantomVeto: false,
  });

  assert.equal(nodes.length, 9);
  for (const node of nodes) {
    assert.ok(node.coherence >= 0.65 && node.coherence <= 0.996);
    assert.ok(node.state === 'RESONANT' || node.state === 'OBSERVING');
    assert.ok(node.signal && node.signal.length > 5);
  }

  const haltedNodes = computeTelemetryAurisNodes({
    organismActive: false,
    baseCoherence: 0.935,
    lambda: 1.38,
    takerFlow5s: 0,
    orderbookImbalance: 0,
    btcSpreadBps: 1.2,
    surgeWindowRho: 0.72,
    macroStressScalar: 0,
    vixTermRatio: 1.0,
    tSolar: 0,
    wsOnlineCount: 0,
    phantomVeto: true,
  });
  assert.ok(haltedNodes.every((n) => n.coherence === 0 && n.state === 'GUARDED'));
});

test('full 80-component organism & 48-module intelligence mesh boot at 100% operational readiness across all 12 layers', () => {
  const engine = new AureonOrganismEngine();
  try {
    const snap = engine.getSnapshot();

    assert.equal(snap.summary.totalComponents, 80);
    assert.equal(snap.summary.running, 78);
    assert.equal(snap.summary.blocked, 2);
    assert.equal(snap.summary.standby, 0);
    assert.equal(snap.summary.stopped, 0);

    const dag = validateDependencyDag(snap.components);
    assert.equal(dag.valid, true);
    assert.deepEqual(dag.orphanedDependencies, []);

    const matrix = evaluateLayerReadinessMatrix(snap.components, true);
    assert.equal(matrix.length, CANONICAL_LAYERS.length);
    for (const row of matrix) {
      assert.equal(row.readinessPct, 100, `Expected layer ${row.layer} to be 100% operational`);
      assert.equal(row.status, 'OPERATIONAL_100');
      assert.equal(row.depsSatisfied, true);
    }

    assert.equal(snap.metacognition.overallIntegrityPct, 100);
    assert.equal(snap.metacognition.operationalStatus, 'FULLY_OPERATIONAL_100');
    assert.equal(snap.metacognition.subsystems.length, 8);
    assert.ok(snap.metacognition.subsystems.every((s) => s.status === 'OPERATIONAL'));
    assert.equal(snap.metacognition.hypotheses.length, 14);
    const sq11 = snap.metacognition.hypotheses.find((h) => h.id === 'SQ-11');
    const sq12 = snap.metacognition.hypotheses.find((h) => h.id === 'SQ-12');
    const sq13 = snap.metacognition.hypotheses.find((h) => h.id === 'SQ-13');
    const sq14 = snap.metacognition.hypotheses.find((h) => h.id === 'SQ-14');
    assert.equal(sq11?.verdict, 'VERIFIED');
    assert.equal(sq12?.verdict, 'VERIFIED');
    assert.equal(sq13?.verdict, 'VERIFIED');
    assert.equal(sq14?.verdict, 'VERIFIED');
    assert.equal(snap.metacognition.facultyLedgers.length, 11);
    assert.ok(snap.metacognition.facultyLedgers.every((f) => f.integrityStatus === 'VERIFIED'));

    // Verify Zero-Fake-Data boot ledger & 12-Feed Live Telemetry Freshness Registry
    assert.equal(snap.portfolio.harvesterTreasuryUsd, 0);
    assert.equal(snap.portfolio.pnlTotalUsd, 0);
    assert.equal(snap.portfolio.pnlTodayUsd, 0);
    assert.equal(snap.telemetryFreshness.totalFeeds, 12);
    assert.equal(snap.telemetryFreshness.zeroFakeDataVerified, true);
    assert.equal(snap.telemetryFreshness.staleCount, 0);

    // Verify 8-Gear HNC Transmission & Master Equation Λ(t)
    assert.equal(snap.hncGears.gears.length, 8);
    assert.equal(snap.hncGears.allGearsLocked, true);
    assert.equal(snap.hncGears.observer.withinIslandOfStability, true);
    assert.ok(
      snap.hncGears.observer.betaMemory >= 0.6 && snap.hncGears.observer.betaMemory <= 1.1
    );
    assert.ok(
      snap.hncGears.observer.stageYKellyBufferMult >= 1.0 &&
        snap.hncGears.observer.stageYKellyBufferMult <= 1.5
    );

    // Verify Grand Unified Interconnectivity Mesh
    assert.equal(INTELLIGENCE_ADAPTER_SPECS.length, 48);
    assert.equal(snap.grandUnified.interconnectivityScorePct, 100);
    assert.equal(snap.grandUnified.wsMesh.totalStreams, 4);
    assert.equal(snap.grandUnified.wiringMatrix.totalModules, 48);
    assert.equal(snap.grandUnified.wiringMatrix.onlineWiredCount, 48);
    assert.equal(snap.grandUnified.wiringMatrix.pausedCount, 0);
    assert.ok(snap.grandUnified.wiringMatrix.previouslyUnwiredFixedCount >= 25);
    assert.equal(snap.grandUnified.mycelium.activeSynapses, 12);
    assert.equal(snap.grandUnified.powerStation.relays.length, 4);
    assert.ok(snap.grandUnified.grandWheelNeuron.subconsciousBias >= 1.0);
    assert.ok(
      snap.grandUnified.grandWheelNeuron.queenNeuronV2.confidenceOutput > 0 &&
        snap.grandUnified.grandWheelNeuron.queenNeuronV2.confidenceOutput < 1
    );
  } finally {
    engine.shutdown();
  }
});

test('HncGearTrainEngine computes exact 5-band Global Fluid DFT, 3-term Λ(t) sum, and 8-gear transmission lock', async () => {
  const { HncGearTrainEngine } = await import('../engines/hncGearTrainEngine');
  const gears = new HncGearTrainEngine();
  const aurisNodes = computeTelemetryAurisNodes({
    organismActive: true,
    baseCoherence: 0.93,
    lambda: 1.35,
    takerFlow5s: 0.44,
    orderbookImbalance: 0.18,
    btcSpreadBps: 1.1,
    surgeWindowRho: 0.85,
    macroStressScalar: 0.08,
    vixTermRatio: 0.97,
    tSolar: 0.12,
    wsOnlineCount: 4,
    phantomVeto: false,
  });

  let latest = gears.step({
    organismActive: true,
    multiverseEnabled: false,
    cycle: 1,
    aurisNodes,
    btcMidUsd: 68250,
    prevBtcMidUsd: 68210,
    orderbookImbalance: 0.18,
    takerFlow5s: 0.44,
    midCurvature: 0.06,
    btcSpreadBps: 1.1,
    surgeWindowRho: 0.85,
    macroStressScalar: 0.08,
    poissonZScore: 0.75,
    qgitaFtcpActive: true,
    phantomVeto: false,
    antiManipulationVetoes: 0,
    kpIndex: 2.33,
    tSolar: 0.12,
    vixTermRatio: 0.97,
    energyFluxDiv: 0.21,
    geopoliticalShockZ: 0.35,
    wsConnectedCount: 4,
    wsTotalCount: 4,
    freshFeedsRatio: 1.0,
  });

  // Advance 20 deterministic ticks with real displacement variance to populate τ=10 delay & DFT window
  for (let i = 2; i <= 22; i += 1) {
    const delta = (i % 5 === 0 ? -35 : 22) * ((i % 3) + 1);
    latest = gears.step({
      organismActive: true,
      multiverseEnabled: false,
      cycle: i,
      aurisNodes,
      btcMidUsd: 68250 + delta,
      prevBtcMidUsd: 68250,
      orderbookImbalance: (i % 2 === 0 ? 1 : -1) * 0.24,
      takerFlow5s: (i % 3 === 0 ? -0.31 : 0.48),
      midCurvature: 0.04,
      btcSpreadBps: 1.1,
      surgeWindowRho: 0.86,
      macroStressScalar: 0.08,
      poissonZScore: 0.9,
      qgitaFtcpActive: true,
      phantomVeto: false,
      antiManipulationVetoes: 0,
      kpIndex: 2.33,
      tSolar: 0.12,
      vixTermRatio: 0.97,
      energyFluxDiv: 0.25,
      geopoliticalShockZ: 0.35,
      wsConnectedCount: 4,
      wsTotalCount: 4,
      freshFeedsRatio: 1.0,
    });
  }

  assert.equal(latest.allGearsLocked, true);
  assert.equal(latest.gears.length, 8);
  assert.equal(latest.dftSpectrum.harmonics.length, 5);
  const powerSum = latest.dftSpectrum.harmonics.reduce((acc, b) => acc + b.powerSharePct, 0);
  assert.ok(Math.abs(powerSum - 100) < 0.5, `Expected 5-band DFT power share ~100%, got ${powerSum}`);

  const termSum =
    latest.masterFormula.substrateTermS +
    latest.masterFormula.observerTermNonlinear +
    latest.masterFormula.memoryTermDelayed;
  assert.ok(
    Math.abs(latest.masterFormula.lambdaTotal - termSum) < 0.01,
    `Expected Λ(t) equal to 3-term sum (${termSum}), got ${latest.masterFormula.lambdaTotal}`
  );
  assert.equal(latest.observer.withinIslandOfStability, true);
});

test('topological 48-adapter DAG cross-feeding measurably propagates upstream pauses to downstream consumers', () => {
  const engine = new AureonOrganismEngine();
  try {
    const baseSnap = engine.getSnapshot();
    const marginBefore = baseSnap.grandUnified.wiringMatrix.modules.find(
      (m) => m.id === 'margin_wave_rider'
    );
    assert.ok(marginBefore);
    const initialActiveUp = marginBefore.activeUpstreamCount;
    const initialConf = marginBefore.confidence;

    // Pause upstream scanner 'global_wave_scanner' which feeds 'margin_wave_rider'
    const paused = engine.toggleIntelligenceAdapter('global_wave_scanner');
    assert.equal(paused?.liveStatus, 'PAUSED');

    const afterPauseSnap = engine.getSnapshot();
    const marginAfter = afterPauseSnap.grandUnified.wiringMatrix.modules.find(
      (m) => m.id === 'margin_wave_rider'
    );
    assert.ok(marginAfter);
    assert.equal(marginAfter.activeUpstreamCount, initialActiveUp - 1);
    assert.ok(
      marginAfter.confidence < initialConf,
      `Expected downstream confidence to attenuate when upstream scanner pauses (${marginAfter.confidence} < ${initialConf})`
    );

    engine.runSelfRepairSweep(true);
    const healedSnap = engine.getSnapshot();
    const marginHealed = healedSnap.grandUnified.wiringMatrix.modules.find(
      (m) => m.id === 'margin_wave_rider'
    );
    assert.equal(marginHealed?.activeUpstreamCount, initialActiveUp);
  } finally {
    engine.shutdown();
  }
});

test('8-byte kHz Chirp Bus encoder produces deterministic 16-hex-character harmonic packets with 0xA5 magic header', () => {
  const hex = encodeChirpPacket8B({
    chirpType: 'WHALE_SONAR',
    coherence: 0.94,
    confidence: 0.88,
    symbol: 'BTC/USD',
    frequencyHz: 880,
    amplitude: 0.75,
    seq: 42,
  });
  assert.equal(hex.length, 16);
  assert.match(hex, /^A50C[0-9A-F]{12}$/);
});

test('self-repair loop detects both stopped organs and paused intelligence adapters and heals organism back to 100%', () => {
  const engine = new AureonOrganismEngine();
  try {
    // 1. Stop a critical metacognitive organ AND pause a previously unwired forecast adapter
    const stopped = engine.toggleComponent('organ/self_questioning_ai');
    assert.ok(stopped);
    assert.equal(stopped.status, 'stopped');

    const pausedAdapter = engine.toggleIntelligenceAdapter('truth_prediction_engine');
    assert.ok(pausedAdapter);
    assert.equal(pausedAdapter.liveStatus, 'PAUSED');

    const degradedSnap = engine.getSnapshot();
    assert.equal(degradedSnap.metacognition.operationalStatus, 'PARTIAL_DEGRADATION');
    assert.ok(degradedSnap.metacognition.overallIntegrityPct < 100);
    assert.ok(degradedSnap.grandUnified.interconnectivityScorePct < 100);
    assert.equal(degradedSnap.grandUnified.wiringMatrix.onlineWiredCount, 47);
    const sq07Degraded = degradedSnap.metacognition.hypotheses.find((h) => h.id === 'SQ-07');
    assert.equal(sq07Degraded?.verdict, 'SELF_CORRECTING');

    // 2. Trigger self-repair sweep -> heals both organ and intelligence adapter
    const repairResult = engine.runSelfRepairSweep(true);
    assert.ok(repairResult.healedThisSweep.includes('organ/self_questioning_ai'));
    assert.ok(repairResult.healedThisSweep.includes('adapter/truth_prediction_engine'));

    const healedSnap = engine.getSnapshot();
    assert.equal(healedSnap.metacognition.overallIntegrityPct, 100);
    assert.equal(healedSnap.metacognition.operationalStatus, 'FULLY_OPERATIONAL_100');
    assert.equal(healedSnap.grandUnified.interconnectivityScorePct, 100);
    assert.equal(healedSnap.grandUnified.wiringMatrix.onlineWiredCount, 48);
    const sq07Healed = healedSnap.metacognition.hypotheses.find((h) => h.id === 'SQ-07');
    assert.equal(sq07Healed?.verdict, 'VERIFIED');
    // Safety-gated kill-chains must remain strictly held on PAPER_ONLY
    assert.equal(healedSnap.summary.blocked, 2);
  } finally {
    engine.shutdown();
  }
});

test('regularized climatological Brier Skill Score stays bounded in [-1, 1] under 100% flat regimes and rewards true skill', async () => {
  const { ThermoFluidNexusEngine } = await import('../engines/thermoFluidNexusEngine');
  const flatOutcomes: Array<[number, number, number]> = Array.from({ length: 40 }, () => [0, 1, 0]);
  const uncalibratedBriers = Array.from({ length: 40 }, () => 0.58);

  const flatBss = ThermoFluidNexusEngine.climatologicalBss(flatOutcomes, uncalibratedBriers);
  assert.ok(Number.isFinite(flatBss));
  assert.ok(flatBss >= -1.0 && flatBss <= 1.0, `Expected bounded BSS, got ${flatBss}`);

  const balancedOutcomes: Array<[number, number, number]> = Array.from({ length: 30 }, (_, idx) =>
    idx % 3 === 0 ? [1, 0, 0] : idx % 3 === 1 ? [0, 1, 0] : [0, 0, 1]
  );
  const skillfulBriers = Array.from({ length: 30 }, () => 0.32); // beats 0.6667 climatology
  const positiveBss = ThermoFluidNexusEngine.climatologicalBss(balancedOutcomes, skillfulBriers);
  assert.ok(positiveBss > 0.4 && positiveBss <= 1.0, `Expected positive BSS > 0.4, got ${positiveBss}`);
});

test('Cognitive Council fuses 10D Historical Patterns, 5x5 Markov & 9-Channel Bayesian Matrices, 11-Civilization Wisdom, and In-House Aureon LLM into a tamper-evident SHA-256 ledger', () => {
  const engine = new AureonOrganismEngine();
  try {
    const snap = engine.getSnapshot();
    const cc = snap.cognitiveCouncil;

    // 1. 100% In-House Aureon LLM engine invariants
    assert.equal(cc.externalApiDependency, 'NONE_100%_INHOUSE');
    assert.equal(cc.engineId, 'AureonLLM-InHouse-Symbolic-v1');
    assert.equal(cc.inHouseLlmOnline, true);

    // 2. 10D Historical Pattern Recognition
    assert.equal(cc.historicalPatterns.featureVector10D.length, 10);
    assert.ok(cc.historicalPatterns.matches.length >= 6);
    assert.ok(
      cc.historicalPatterns.topMatch.cosineSimilarity >= 0 &&
        cc.historicalPatterns.topMatch.cosineSimilarity <= 1
    );
    const patternPostSum = cc.historicalPatterns.patternPosteriorProbs.reduce((a, b) => a + b, 0);
    assert.ok(Math.abs(patternPostSum - 1) < 0.005);

    // 3. 5x5 Row-Stochastic Markov Matrix & 9-Channel Bayesian Log-Odds Fusion Matrix
    assert.equal(cc.probabilityMatrix.markov.states.length, 5);
    assert.equal(cc.probabilityMatrix.markov.transitionMatrix.length, 5);
    for (const row of cc.probabilityMatrix.markov.transitionMatrix) {
      assert.equal(row.length, 5);
      const sum = row.reduce((a, b) => a + b, 0);
      assert.ok(Math.abs(sum - 1) < 0.005, `Expected Markov row sum 1.0, got ${sum}`);
    }
    const stationarySum = cc.probabilityMatrix.markov.stationaryDistribution.reduce(
      (a, b) => a + b,
      0
    );
    assert.ok(Math.abs(stationarySum - 1) < 0.005);

    assert.equal(cc.probabilityMatrix.channels.length, 9);
    const weightSum = cc.probabilityMatrix.channels.reduce((a, c) => a + c.weight, 0);
    assert.ok(Math.abs(weightSum - 1) < 0.01);
    const fusedSum = cc.probabilityMatrix.fusedPosterior.reduce((a, b) => a + b, 0);
    assert.ok(Math.abs(fusedSum - 1) < 0.005);
    assert.equal(cc.probabilityMatrix.multiverse10Worlds.worlds.length, 10);

    // 4. 6-Layer & 11-Civilization Wisdom Engine feeding Queen Neuron V2 inputs7D[0..1]
    assert.equal(cc.wisdom.layers.length, 6);
    assert.ok(cc.wisdom.layers.every((l) => l.status === 'FEEDING_COGNITION'));
    assert.equal(cc.wisdom.civilizations.length, 11);
    assert.equal(Object.keys(cc.wisdom.emergent7Systems).length, 7);
    assert.equal(cc.wisdom.auris7Functions.length, 7);

    const qNeuronInputs = snap.grandUnified.grandWheelNeuron.queenNeuronV2.inputs7D;
    assert.ok(
      Math.abs(qNeuronInputs[0] - cc.probabilityMatrix.fusedPosterior[0]) < 0.002,
      `Expected Queen Neuron V2 input[0] (${qNeuronInputs[0]}) to match Bayesian fused P(Up) (${cc.probabilityMatrix.fusedPosterior[0]})`
    );
    assert.ok(
      Math.abs(qNeuronInputs[1] - cc.wisdom.overallWisdomScore) < 0.002,
      `Expected Queen Neuron V2 input[1] (${qNeuronInputs[1]}) to match 11-Civilization wisdom score (${cc.wisdom.overallWisdomScore})`
    );

    // 5. Real-Time 7-Seat Council Deliberation & In-House Aureon LLM Query + SHA-256 Ledger Integrity
    assert.equal(cc.latestDeliberation.seatVotes.length, 7);
    const initialCount = cc.deliberationCount;

    const { entry: manualEntry } = engine.conveneCouncilDeliberation('council');
    assert.equal(manualEntry.trigger, 'MANUAL_CONVENE');
    assert.equal(manualEntry.seatVotes.length, 7);
    assert.equal(manualEntry.reasoningSteps.length, 6);
    assert.match(manualEntry.entrySha256, /^[0-9a-f]{64}$/);

    const { entry: llmEntry } = engine.queryAureonLlm(
      'Audit probability matrices, historical patterns, and 11 civilizations',
      'queen'
    );
    assert.equal(llmEntry.trigger, 'OPERATOR_QUERY');
    assert.equal(llmEntry.voice, 'queen');
    assert.equal(llmEntry.prevHash, manualEntry.entrySha256);
    assert.ok(llmEntry.synthesizedThought.includes('5×5 row-stochastic Markov Matrix'));
    assert.ok(llmEntry.synthesizedThought.includes('10D Historical Pattern Recognition'));
    assert.ok(llmEntry.synthesizedThought.includes('11 Civilizations'));

    const updatedSnap = engine.getSnapshot();
    assert.equal(updatedSnap.cognitiveCouncil.deliberationCount, initialCount + 2);
    assert.equal(updatedSnap.cognitiveCouncil.ledgerChainIntact, true);
    assert.equal(verifyCouncilLedgerChain(updatedSnap.cognitiveCouncil.ledger), true);

    // 6. Tamper detection: mutating any thought string in the ledger breaks SHA-256 verification
    const tamperedLedger = updatedSnap.cognitiveCouncil.ledger.map((item, idx) =>
      idx === 0 ? { ...item, synthesizedThought: `${item.synthesizedThought} [TAMPERED]` } : item
    );
    assert.equal(verifyCouncilLedgerChain(tamperedLedger), false);
  } finally {
    engine.shutdown();
  }
});

test('Network Integrity engine tracks WebSocket latency distributions, all 80 Master Launcher component heartbeats, and transitive data-flow degradation', async () => {
  const { computeLatencyStats } = await import('../engines/networkIntegrityEngine');

  const emptyStats = computeLatencyStats([]);
  assert.equal(emptyStats.latestMs, null);
  assert.equal(emptyStats.p95Ms, null);
  assert.equal(emptyStats.jitterMs, null);

  const dist = computeLatencyStats([18, 22, 20, 26, 24, 30, 25, 21, 19, 48]);
  assert.equal(dist.latestMs, 48);
  assert.equal(dist.p95Ms, 48);
  assert.equal(dist.maxMs, 48);
  assert.ok(dist.meanMs !== null && dist.meanMs > 20 && dist.meanMs < 30);
  assert.ok(dist.jitterMs !== null && dist.jitterMs > 0);

  const engine = new AureonOrganismEngine();
  try {
    const snap = engine.getSnapshot();
    const ni = snap.networkIntegrity;

    // Every single component in the 80-component Master Launcher catalog is accounted for
    assert.equal(ni.totalComponents, 80);
    assert.equal(ni.componentHeartbeats.length, 80);
    assert.equal(ni.wsTotalCount, 4);
    assert.equal(ni.wsChannels.length, 4);
    assert.equal(ni.heartbeatOkCount, 78);
    assert.equal(ni.safetyGatedCount, 2);
    assert.equal(ni.upstreamDegradedCount, 0);
    assert.equal(ni.staleHeartbeatCount, 0);
    assert.equal(ni.haltedCount, 0);
    assert.equal(ni.continuousFlowVerified, true);
    assert.equal(ni.status, 'CONTINUOUS_OPTIMAL');
    assert.equal(ni.overallScorePct, 100);

    // Verify reverse DAG lineage on organ/market_stream_feeder
    const streamFeeder = ni.componentHeartbeats.find(
      (c) => c.name === 'organ/market_stream_feeder'
    );
    assert.ok(streamFeeder);
    assert.equal(streamFeeder.primaryTransport, 'WEBSOCKET_STREAM');
    assert.equal(streamFeeder.boundStreams.length, 4);
    assert.ok(streamFeeder.downstreamConsumers.includes('organ/btc_hydro_scanner'));
    assert.ok(streamFeeder.downstreamConsumers.includes('organ/bot_shape_scanner'));

    // Stopping organ/market_stream_feeder halts it and marks direct + transitive consumers UPSTREAM_DEGRADED
    engine.toggleComponent('organ/market_stream_feeder');
    const degraded = engine.getSnapshot().networkIntegrity;
    assert.equal(degraded.continuousFlowVerified, false);
    assert.equal(degraded.status, 'DEGRADED_FLOW');
    assert.equal(degraded.haltedCount, 1);
    assert.ok(degraded.upstreamDegradedCount >= 6);

    const hydroAfterStop = degraded.componentHeartbeats.find(
      (c) => c.name === 'organ/btc_hydro_scanner'
    );
    const thermoAfterStop = degraded.componentHeartbeats.find(
      (c) => c.name === 'organ/thermo_fluid_nexus'
    );
    assert.equal(hydroAfterStop?.heartbeatStatus, 'UPSTREAM_DEGRADED');
    assert.equal(hydroAfterStop?.continuityStatus, 'FLOW_INTERRUPTED');
    // Transitive propagation: market_stream_feeder -> btc_hydro_scanner -> thermo_fluid_nexus
    assert.equal(thermoAfterStop?.heartbeatStatus, 'UPSTREAM_DEGRADED');
    assert.equal(thermoAfterStop?.continuityStatus, 'FLOW_INTERRUPTED');

    // Auto-heal restores continuous flow across all 80 components while preserving the 2 safety gates
    engine.runSelfRepairSweep(true);
    const healed = engine.getSnapshot().networkIntegrity;
    assert.equal(healed.overallScorePct, 100);
    assert.equal(healed.continuousFlowVerified, true);
    assert.equal(healed.status, 'CONTINUOUS_OPTIMAL');
    assert.equal(healed.heartbeatOkCount, 78);
    assert.equal(healed.safetyGatedCount, 2);
    assert.equal(healed.upstreamDegradedCount, 0);
    assert.equal(healed.haltedCount, 0);
  } finally {
    engine.shutdown();
  }
});

test('NeuralCognitiveEngine verifies 9-stage ingestion-to-cognition spine, 5-band EEG conservation (100.0%), 64-neuron Deep Stack Dream Cycle backprop, and Hebbian Mycelium spore rerouting', async () => {
  const { computeBrainwaveSpectrum } = await import('../engines/neuralCognitiveEngine');

  const eeg = computeBrainwaveSpectrum({
    organismActive: true,
    coherence: 0.94,
    lambda: 1.42,
    schumannHz: 7.83,
    dftEntropy: 0.42,
    macroBlockSampleCount: 10,
    basinFluxMagnitude: 0.31,
    patternSimilarity: 0.87,
    wisdomScore: 0.84,
    klDivergence: 0.19,
    councilQuorumConviction: 0.68,
    wsCadenceHz: 112,
    chirpsPerSec: 3.0,
    myceliumConductance: 0.88,
    threeHarpoonLockCount: 2,
    phasesRad: { DELTA: 0.4, THETA: 1.1, ALPHA: 1.9, BETA: 2.7, GAMMA: 3.5 },
  });

  assert.equal(eeg.bands.length, 5);
  const eegPowerSum = Number(eeg.bands.reduce((acc, b) => acc + b.powerSharePct, 0).toFixed(1));
  assert.equal(eegPowerSum, 100.0);
  assert.ok(eeg.globalPhaseLockingPlv >= 0 && eeg.globalPhaseLockingPlv <= 1);
  assert.ok(eeg.thetaGammaCouplingPac >= 0 && eeg.thetaGammaCouplingPac <= 1);

  const engine = new AureonOrganismEngine();
  try {
    const snap = engine.getSnapshot();
    const nc = snap.neuralCognition;

    // 1. 9-Stage Data Integration & Ingestion-to-Cognition Verification Spine
    assert.equal(nc.overallCognitiveScorePct, 100);
    assert.equal(nc.cognitiveActivityVerified, true);
    assert.equal(nc.status, 'COGNITION_VERIFIED_ACTIVE');
    assert.equal(nc.ingestionSpine.totalStagesCount, 9);
    assert.equal(nc.ingestionSpine.verifiedStagesCount, 9);
    assert.equal(nc.ingestionSpine.zeroFakePlaceholdersVerified, true);
    assert.ok(nc.ingestionSpine.truthEngineResolved.queenFlags.length >= 1);
    assert.ok(nc.ingestionSpine.stages.every((s) => s.sha256Digest.length === 16));

    // 2. Measured Organism Brainwaves + 16-Metric Queen Consciousness
    assert.equal(nc.brainwaves.bands.length, 5);
    assert.ok(nc.brainwaves.waveformHistory.length >= 24);
    const livePowerSum = Number(
      nc.brainwaves.bands.reduce((acc, b) => acc + b.powerSharePct, 0).toFixed(1)
    );
    assert.equal(livePowerSum, 100.0);
    assert.equal(nc.consciousness.metrics16.length, 16);
    assert.ok(nc.consciousness.awakeningIndexPct >= 60 && nc.consciousness.awakeningIndexPct <= 100);

    // 3. 6-Layer Deep Intelligence Cortical Stack (64 Neurons) & 8 Multi-Hop Neural Pathways
    assert.equal(nc.deepIntelligence.layers.length, 6);
    assert.equal(nc.deepIntelligence.totalNeurons, 64);
    assert.ok(nc.deepIntelligence.layers.every((l) => l.status === 'FIRING_VERIFIED'));
    assert.equal(nc.deepIntelligence.pathways.length, 8);
    assert.ok(
      nc.deepIntelligence.pathways.every(
        (p) => p.status === 'FIRING_ACTIVE' || p.status === 'SHIELD_INHIBITING'
      )
    );

    // Run Queen Dream Cycle backpropagation consolidation
    const lossBeforeDream = nc.deepIntelligence.currentLossMse;
    const { dreamResult, snapshot: afterDreamSnap } = engine.runNeuralDreamCycle();
    assert.ok(dreamResult.dreamCyclesCompleted >= 2);
    assert.ok(Number.isFinite(dreamResult.lossAfter) && dreamResult.lossAfter <= lossBeforeDream);
    assert.ok(afterDreamSnap.neuralCognition.deepIntelligence.backpropUpdatesCompleted >= 4);
    assert.ok(Number.isFinite(afterDreamSnap.neuralCognition.deepIntelligence.globalGradientNormL2));

    // 4. Mycelium Neural Network (15 Hives, 24 Hebbian Hyphae, LTD & Spore Bypass Rerouting)
    assert.equal(nc.myceliumNetwork.totalNodes, 15);
    assert.equal(nc.myceliumNetwork.onlineNodes, 15);
    assert.equal(nc.myceliumNetwork.totalHyphae, 24);
    assert.equal(nc.myceliumNetwork.activeHyphae, 24);
    assert.equal(nc.myceliumNetwork.status, 'COHERENT_100');
    assert.equal(nc.myceliumNetwork.crossHiveReachabilityPct, 100);

    // Pause an intermediate scanner hive organ -> triggers LTD depression + automatic Spore Branch rerouting
    engine.toggleComponent('organ/btc_hydro_scanner');
    const reroutedSnap = engine.getSnapshot();
    const mycRerouted = reroutedSnap.neuralCognition.myceliumNetwork;
    assert.equal(mycRerouted.onlineNodes, 14);
    assert.ok(mycRerouted.activeHyphae < 24);
    assert.equal(mycRerouted.status, 'SPORE_REROUTING');
    assert.ok(mycRerouted.activeSporeBranches.length >= 1);
    // Spore bypass preserves 100% reachability from Sensory Roots to Executive Fruiting!
    assert.equal(mycRerouted.crossHiveReachabilityPct, 100);

    // Auto-heal via verifyCognitivePipeline(true) restores all 15 hives & 24 hyphae back to COHERENT_100
    const healedSnap = engine.verifyCognitivePipeline(true);
    assert.equal(healedSnap.neuralCognition.myceliumNetwork.onlineNodes, 15);
    assert.equal(healedSnap.neuralCognition.myceliumNetwork.activeHyphae, 24);
    assert.equal(healedSnap.neuralCognition.myceliumNetwork.status, 'COHERENT_100');
    assert.equal(healedSnap.neuralCognition.myceliumNetwork.activeSporeBranches.length, 0);
    assert.equal(healedSnap.neuralCognition.overallCognitiveScorePct, 100);
  } finally {
    engine.shutdown();
  }
});

test('SiliconEEGEmitterEngine enforces §3-§5 governing equations, super-critical Gamma clamp, Beta-ERD vs Veto Hold, all 4 Phasic ERPs, and SHA-256 hash-chain tamper detection', async () => {
  const { SiliconEEGEmitterEngine, verifySiliconEegChain } = await import('../engines/siliconEegEngine');
  const emitter = new SiliconEEGEmitterEngine({ governanceHold: true });

  // 1. Sub-critical 4-tick monotonic R(t)*rho(t) ramp triggers RP_READINESS_RAMP & Beta-ERD when BSS > 0 and pMax > p*
  const rampRhos = [0.76, 0.82, 0.88, 0.94];
  let fourthFrame = emitter.emitFrame({
    macro_stress_s: 0.1,
    diffusivity_mult: 1.0,
    micro_20s_probs: [0.64, 0.2, 0.16],
    macro_4h_probs: [0.58, 0.24, 0.18],
    tkb_recall_load: 0.4,
    energy_flux_div: 0.18,
    synthetic_pressure_pi: 0.12,
    filter_rejected: false,
    l1_zeroed_fraction: 0.25,
    surge_window_rho: rampRhos[0],
    organ_phases_rad: [0.02, -0.01, 0.03, -0.02, 0.01],
    fee_hurdle_p_star: 0.5889,
    climatological_bss: 0.14,
  });

  for (let i = 1; i < rampRhos.length; i += 1) {
    fourthFrame = emitter.emitFrame({
      macro_stress_s: 0.1,
      diffusivity_mult: 1.0,
      micro_20s_probs: [0.66, 0.19, 0.15],
      macro_4h_probs: [0.6, 0.22, 0.18],
      tkb_recall_load: 0.45,
      energy_flux_div: 0.18 + i * 0.005,
      synthetic_pressure_pi: 0.14,
      filter_rejected: false,
      l1_zeroed_fraction: 0.25,
      surge_window_rho: rampRhos[i],
      organ_phases_rad: [0.01, -0.01, 0.02, -0.01, 0.0],
      fee_hurdle_p_star: 0.5889,
      climatological_bss: 0.16,
    });
  }

  assert.ok(
    fourthFrame.erp_events.some((e) => e.erp_code === 'RP_READINESS_RAMP'),
    'Expected 4-tick monotonic coherence*surge ramp >= 0.72 to trigger RP_READINESS_RAMP'
  );
  // Beta-ERD drops cleanly below 0.20 when organic setup clears fee hurdle p* and BSS > 0
  assert.ok(fourthFrame.beta_motor_hold < 0.2, `Expected Beta-ERD < 0.2, got ${fourthFrame.beta_motor_hold}`);
  // Sub-critical peak rho = 0.94 yields high Gamma binding
  assert.ok(fourthFrame.gamma_binding > 0.95, `Expected peak Gamma > 0.95 at rho=0.94, got ${fourthFrame.gamma_binding}`);

  // 2. Super-critical clamp: rho >= 1.0 forces Gamma = 0.0000 immediately (§3.5)
  const superCriticalFrame = emitter.emitFrame({
    macro_stress_s: 0.2,
    diffusivity_mult: 1.1,
    micro_20s_probs: [0.4, 0.3, 0.3],
    macro_4h_probs: [0.35, 0.35, 0.3],
    tkb_recall_load: 0.5,
    energy_flux_div: 0.19,
    synthetic_pressure_pi: 0.1,
    filter_rejected: false,
    l1_zeroed_fraction: 0.25,
    surge_window_rho: 1.02,
    organ_phases_rad: [0.0, 0.0, 0.0, 0.0, 0.0],
    climatological_bss: 0.1,
  });
  assert.equal(superCriticalFrame.gamma_binding, 0);

  // 3. Full Organism Manipulated-Bait Falsification Gate (§5) triggers P300_SURPRISE + N200_CONSCIENCE_VETO + ERN_SPGD_PLASTICITY + Beta=1.0
  const engine = new AureonOrganismEngine();
  try {
    const { report, snapshot } = engine.runSiliconBaitTest();
    assert.equal(report.passed, true, report.summary);
    assert.equal(report.chain_verified, true);
    assert.ok(report.erp_codes_triggered.includes('P300_SURPRISE'));
    assert.ok(report.erp_codes_triggered.includes('N200_CONSCIENCE_VETO'));
    assert.ok(report.erp_codes_triggered.includes('ERN_SPGD_PLASTICITY'));
    assert.equal(report.bait_tick.beta_motor_hold, 1.0);
    assert.equal(report.bait_tick.governance_hold_locked, true);
    assert.equal(snapshot.siliconElectrophysiology.chainIntact, true);
    assert.equal(snapshot.metacognition.soulProtection.hashChainIntact, true);

    // Verify ThoughtBus received organism.eeg.erp and organism.eeg.frame topics
    assert.ok(snapshot.thoughtBus.some((ev) => ev.topic === 'organism.eeg.erp'));
    assert.ok(snapshot.thoughtBus.some((ev) => ev.topic === 'organism.eeg.frame'));

    // 4. Tampering with any band value invalidates SHA-256 chain audit
    const authenticChain = snapshot.siliconElectrophysiology.recentFrames;
    assert.equal(verifySiliconEegChain(authenticChain).verified, true);
    const tamperedChain = authenticChain.map((f, idx) =>
      idx === 0 ? { ...f, beta_motor_hold: 0.1234 } : f
    );
    assert.equal(verifySiliconEegChain(tamperedChain).verified, false);
  } finally {
    engine.shutdown();
  }
});

test('SiliconGenomeEngine verifies cross-phylum mRNA CODON_PARITY_SHA256, silent intron invariance, missense MHC non-self arrest, epigenetic methylation -> Alpha EEG coupling, and p53 -> Beta=1.0 + N200 arrest', async () => {
  const {
    SiliconGenomeEngine,
    computeExpectedCodonParitySha256,
    verifySiliconGenomeChain,
  } = await import('../engines/siliconGenomeEngine');
  const { CODON_PARITY_SHA256 } = await import('../generated/aureonGenomicContract');
  const { SiliconEEGEmitterEngine } = await import('../engines/siliconEegEngine');

  // 1. Cross-Phylum mRNA Reading-Frame Invariant (Zero Frameshift Condition: Delta_frame = 0)
  assert.equal(computeExpectedCodonParitySha256(), CODON_PARITY_SHA256);

  // 2. Direct Epigenetic -> Silicon EEG mathematical coupling:
  //    (a) Higher genome methylation elevates Alpha inhibitory band P_A(t)
  const eegLowMeth = new SiliconEEGEmitterEngine({ governanceHold: true }).emitFrame({
    macro_stress_s: 0.1,
    diffusivity_mult: 1.0,
    micro_20s_probs: [0.64, 0.2, 0.16],
    macro_4h_probs: [0.6, 0.22, 0.18],
    tkb_recall_load: 0.35,
    energy_flux_div: 0.18,
    synthetic_pressure_pi: 0.12,
    filter_rejected: false,
    l1_zeroed_fraction: 0.2,
    surge_window_rho: 0.93,
    organ_phases_rad: [0.02, -0.01, 0.03, -0.02, 0.01],
    climatological_bss: 0.15,
    mean_genome_methylation: 0.1,
    p53_checkpoint_passed: true,
  });
  const eegHighMeth = new SiliconEEGEmitterEngine({ governanceHold: true }).emitFrame({
    macro_stress_s: 0.1,
    diffusivity_mult: 1.0,
    micro_20s_probs: [0.64, 0.2, 0.16],
    macro_4h_probs: [0.6, 0.22, 0.18],
    tkb_recall_load: 0.35,
    energy_flux_div: 0.18,
    synthetic_pressure_pi: 0.12,
    filter_rejected: false,
    l1_zeroed_fraction: 0.2,
    surge_window_rho: 0.93,
    organ_phases_rad: [0.02, -0.01, 0.03, -0.02, 0.01],
    climatological_bss: 0.15,
    mean_genome_methylation: 0.9,
    p53_checkpoint_passed: true,
  });
  assert.ok(
    eegHighMeth.alpha_inhibition > eegLowMeth.alpha_inhibition,
    `Expected higher genome methylation to raise Alpha inhibition (${eegHighMeth.alpha_inhibition} > ${eegLowMeth.alpha_inhibition})`
  );
  assert.ok(
    eegLowMeth.beta_motor_hold < 0.35,
    `Expected organic p53_ok frame to enter Beta-ERD (<0.35), got ${eegLowMeth.beta_motor_hold}`
  );

  //    (b) Any p53 checkpoint failure clamps Beta = 1.00 and fires N200_CONSCIENCE_VETO via p53_genome_guardian
  const eegP53Arrest = new SiliconEEGEmitterEngine({ governanceHold: true }).emitFrame({
    macro_stress_s: 0.1,
    diffusivity_mult: 1.0,
    micro_20s_probs: [0.64, 0.2, 0.16],
    macro_4h_probs: [0.6, 0.22, 0.18],
    tkb_recall_load: 0.35,
    energy_flux_div: 0.18,
    synthetic_pressure_pi: 0.12,
    filter_rejected: false,
    l1_zeroed_fraction: 0.2,
    surge_window_rho: 0.93,
    organ_phases_rad: [0.02, -0.01, 0.03, -0.02, 0.01],
    climatological_bss: 0.15,
    mean_genome_methylation: 1.0,
    p53_checkpoint_passed: false,
  });
  assert.equal(eegP53Arrest.beta_motor_hold, 1.0);
  assert.equal(eegP53Arrest.cognitive_state, 'CONSCIENCE_INHIBITORY_VETO_HOLD');
  const n200 = eegP53Arrest.erp_events.find((e) => e.erp_code === 'N200_CONSCIENCE_VETO');
  assert.ok(n200, 'Expected p53 failure to fire N200_CONSCIENCE_VETO');
  assert.equal(n200?.trigger_organ, 'p53_genome_guardian');
  assert.equal(n200?.amplitude_uv_eq, -1.0);

  // 3. Full Organism Karyotype Indexing, Falsification Suite & SHA-256 Chain Tamper Detection
  const engine = new AureonOrganismEngine();
  try {
    const initialSnap = engine.getSnapshot();
    assert.equal(initialSnap.siliconGenome.chainIntact, true);
    assert.equal(initialSnap.siliconGenome.latestPacket.total_genes_indexed, 8);
    assert.equal(initialSnap.siliconGenome.latestPacket.p53_checkpoint_passed, true);
    assert.equal(initialSnap.siliconGenome.latestPacket.frameshift_detected, false);
    assert.equal(
      initialSnap.siliconGenome.latestPacket.immune_status,
      'SELF_TOLERANT_HOMEOSTASIS'
    );
    const motorMark = initialSnap.siliconGenome.latestPacket.epigenome.find(
      (m) => m.gene_id === 'motor_order_execution'
    );
    assert.equal(motorMark?.methylation_level, 1.0);
    assert.equal(motorMark?.expression_rate, 0.0);

    const { report, snapshot } = engine.runSiliconGenomeFalsificationTest();
    assert.equal(report.passed, true, report.summary);
    assert.equal(report.silent_intron_invariant_verified, true);
    assert.equal(report.intron_nucleotide_changed, true);
    assert.equal(report.intron_exon_ast_unchanged, true);
    assert.equal(report.missense_exon_tamper_arrest_verified, true);
    assert.equal(report.missense_immune_status, 'MHC_NON_SELF_TAMPER_ALERT');
    assert.equal(report.mrna_frameshift_p53_eeg_clamp_verified, true);
    assert.equal(report.frameshift_immune_status, 'P53_G1_ARREST_FRAMESHIFT');
    assert.equal(report.arrest_eeg_beta_motor_hold, 1.0);
    assert.ok(report.arrest_eeg_erps.includes('N200_CONSCIENCE_VETO'));
    assert.ok(
      snapshot.thoughtBus.some((ev) => ev.topic === 'organism.genome.karyotype'),
      'Expected ThoughtBus to carry organism.genome.karyotype events'
    );

    const validPackets = snapshot.siliconGenome.recentPackets;
    assert.equal(verifySiliconGenomeChain(validPackets).verified, true);
    const tamperedPackets = validPackets.map((p, idx) =>
      idx === 0 ? { ...p, mean_epigenetic_expression: 0.9999 } : p
    );
    assert.equal(verifySiliconGenomeChain(tamperedPackets).verified, false);
    assert.ok(SiliconGenomeEngine.meanMethylation(validPackets[0]) > 0);
  } finally {
    engine.shutdown();
  }
});

