import { useMemo, useState } from 'react';
import { Activity, CheckCircle2, GitBranch, RefreshCw, RotateCcw, Search, ShieldCheck } from 'lucide-react';
import type {
  BrainwaveBandId,
  MyceliumHyphaEdge,
  OrganismSnapshot,
  SiliconErpCode,
} from '../types';

interface NeuralBrainwaveObservatoryViewProps {
  snapshot: OrganismSnapshot;
  onToggleComponent: (name: string) => Promise<void>;
  onSnapshotUpdate: (snap: OrganismSnapshot) => void;
}

type OscilloscopeChannelFilter = 'ALL' | 'COMPOSITE' | BrainwaveBandId;
type ProtocolFilter = 'ALL' | MyceliumHyphaEdge['busProtocol'];

const BAND_COLORS: Record<BrainwaveBandId, string> = {
  DELTA: '#6395b5',
  THETA: '#9b87f5',
  ALPHA: '#4fd1b5',
  BETA: '#e5be67',
  GAMMA: '#f08c69',
};

const CLUSTER_HEADERS: Array<{ key: string; label: string; x: number }> = [
  { key: 'SENSORY_ROOTS', label: '01. Sensory Roots', x: 76 },
  { key: 'SCANNER_HYPHAE', label: '02. Scanner Hyphae', x: 248 },
  { key: 'DEEP_CORTEX', label: '03. Deep Cortex', x: 424 },
  { key: 'QUEEN_SYNAPSE_CORE', label: '04. Queen Synapse', x: 598 },
  { key: 'EXECUTIVE_FRUITING', label: '05. Executive Loops', x: 764 },
];

function formatTokenLabel(token: string): string {
  return token
    .split('_')
    .map((part) => {
      if (
        part === 'LTP' ||
        part === 'LTD' ||
        part === '100' ||
        part === 'L2' ||
        part === 'WS' ||
        part === 'TKB' ||
        part === 'ERD' ||
        part === 'EEG' ||
        part === 'ERP' ||
        part === 'PAC' ||
        part === 'AST' ||
        part === 'MHC' ||
        part === 'P53' ||
        part === 'G1' ||
        part === 'HNC' ||
        part === 'SPGD'
      ) {
        return part;
      }
      return part.charAt(0).toUpperCase() + part.slice(1).toLowerCase();
    })
    .join(' ');
}

export function NeuralBrainwaveObservatoryView({
  snapshot,
  onToggleComponent,
  onSnapshotUpdate,
}: NeuralBrainwaveObservatoryViewProps) {
  const { neuralCognition, siliconElectrophysiology, siliconGenome, components } = snapshot;
  const {
    ingestionSpine,
    brainwaves,
    consciousness,
    deepIntelligence,
    myceliumNetwork,
  } = neuralCognition;
  const latestSiliconFrame = siliconElectrophysiology.latestFrame;
  const latestKaryotype = siliconGenome.latestPacket;

  const [channelFilter, setChannelFilter] = useState<OscilloscopeChannelFilter>('ALL');
  const [selectedLayerIdx, setSelectedLayerIdx] = useState<number>(2);
  const [selectedNodeId, setSelectedNodeId] = useState<string>('myc_central_ganglion');
  const [protocolFilter, setProtocolFilter] = useState<ProtocolFilter>('ALL');
  const [hyphaSearch, setHyphaSearch] = useState<string>('');
  const [verifying, setVerifying] = useState<boolean>(false);
  const [dreaming, setDreaming] = useState<boolean>(false);
  const [runningBaitTest, setRunningBaitTest] = useState<boolean>(false);
  const [verifyingEegChain, setVerifyingEegChain] = useState<boolean>(false);
  const [eegAuditBanner, setEegAuditBanner] = useState<string | null>(null);
  const [runningGenomeFalsify, setRunningGenomeFalsify] = useState<boolean>(false);
  const [verifyingGenomeChain, setVerifyingGenomeChain] = useState<boolean>(false);
  const [genomeAuditBanner, setGenomeAuditBanner] = useState<string | null>(null);
  const [togglingOrgan, setTogglingOrgan] = useState<string | null>(null);
  const [lastActionReport, setLastActionReport] = useState<string | null>(null);

  const totalPowerShare = useMemo(
    () => brainwaves.bands.reduce((acc, b) => acc + b.powerSharePct, 0),
    [brainwaves.bands]
  );

  const selectedLayer =
    deepIntelligence.layers.find((l) => l.layerIndex === selectedLayerIdx) ??
    deepIntelligence.layers[0];

  const selectedNode =
    myceliumNetwork.nodes.find((n) => n.id === selectedNodeId) ??
    myceliumNetwork.nodes[0];

  const selectedNodeComponent = useMemo(
    () => components.find((c) => c.name === selectedNode?.organName),
    [components, selectedNode]
  );

  const hasDegradation =
    myceliumNetwork.onlineNodes < myceliumNetwork.totalNodes ||
    ingestionSpine.verifiedStagesCount < ingestionSpine.totalStagesCount ||
    !snapshot.organismActive;

  const filteredHyphae = useMemo(() => {
    const q = hyphaSearch.trim().toLowerCase();
    return myceliumNetwork.hyphae.filter((h) => {
      if (protocolFilter !== 'ALL' && h.busProtocol !== protocolFilter) return false;
      if (!q) return true;
      return (
        h.id.toLowerCase().includes(q) ||
        h.fromLabel.toLowerCase().includes(q) ||
        h.toLabel.toLowerCase().includes(q) ||
        h.busProtocol.toLowerCase().includes(q) ||
        h.plasticityState.toLowerCase().includes(q) ||
        h.lastSignalDigest.toLowerCase().includes(q)
      );
    });
  }, [myceliumNetwork.hyphae, protocolFilter, hyphaSearch]);

  async function handleVerifyPipeline(autoHeal = false) {
    setVerifying(true);
    try {
      const res = await fetch('/api/neural/verify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ autoHeal }),
      });
      if (res.ok) {
        const data = await res.json();
        if (data.snapshot) {
          onSnapshotUpdate(data.snapshot);
        }
        const nc = data.neuralCognition ?? neuralCognition;
        setLastActionReport(
          autoHeal
            ? `Auto-Heal & Cognitive Audit #${nc.verificationRunCount} restored ${nc.myceliumNetwork.onlineNodes}/${nc.myceliumNetwork.totalNodes} Mycelium hives and ${nc.ingestionSpine.verifiedStagesCount}/${nc.ingestionSpine.totalStagesCount} ingestion stages.`
            : `Cognitive Audit #${nc.verificationRunCount} verified ${nc.ingestionSpine.verifiedStagesCount}/${nc.ingestionSpine.totalStagesCount} stages (${nc.ingestionSpine.endToEndLatencyMs.toFixed(1)} ms) · Dominant EEG ${nc.brainwaves.dominantBand} (${nc.brainwaves.dominantFrequencyHz.toFixed(2)} Hz).`
        );
      }
    } finally {
      setVerifying(false);
    }
  }

  async function handleRunDreamCycle() {
    setDreaming(true);
    try {
      const res = await fetch('/api/neural/dream-cycle', { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        if (data.snapshot) {
          onSnapshotUpdate(data.snapshot);
        }
        if (data.dreamResult) {
          const dr = data.dreamResult;
          setLastActionReport(
            `Dream Cycle #${dr.dreamCyclesCompleted} replayed ${dr.replayedSamples} telemetry observations across 64 deep neurons: MSE ${dr.lossBefore.toFixed(4)} → ${dr.lossAfter.toFixed(4)} · ${dr.potentiatedHyphae} Mycelium hyphae LTP-reinforced.`
          );
        }
      }
    } finally {
      setDreaming(false);
    }
  }

  async function handleToggleNodeOrgan(organName: string) {
    setTogglingOrgan(organName);
    try {
      await onToggleComponent(organName);
    } finally {
      setTogglingOrgan(null);
    }
  }

  async function handleRunBaitTest() {
    setRunningBaitTest(true);
    try {
      const res = await fetch('/api/eeg/bait-test', { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        if (data.snapshot) {
          onSnapshotUpdate(data.snapshot);
        }
        if (data.report?.summary) {
          setEegAuditBanner(data.report.summary);
        }
      }
    } finally {
      setRunningBaitTest(false);
    }
  }

  async function handleVerifyEegChain() {
    setVerifyingEegChain(true);
    try {
      const res = await fetch('/api/eeg/verify-chain');
      if (res.ok) {
        const data = await res.json();
        setEegAuditBanner(
          `${data.reason} · Total Ledger Ticks=${data.chainLength} · Governance Boundary=${data.governanceHoldLocked ? 'HOLD (Locked)' : 'OPEN'}`
        );
      }
    } finally {
      setVerifyingEegChain(false);
    }
  }

  async function handleVerifyGenomeChain() {
    setVerifyingGenomeChain(true);
    try {
      const res = await fetch('/api/genome/verify-chain');
      if (res.ok) {
        const data = await res.json();
        setGenomeAuditBanner(
          `${data.reason} · Merkle Root=${String(data.karyotypeMerkleRoot ?? '').slice(0, 14)}… · mRNA Parity=${String(data.codonParitySha256 ?? '').slice(0, 14)}… · Immune=${data.immuneStatus}`
        );
      }
    } finally {
      setVerifyingGenomeChain(false);
    }
  }

  async function handleRunGenomeFalsifyTest() {
    setRunningGenomeFalsify(true);
    try {
      const res = await fetch('/api/genome/falsify-test', { method: 'POST' });
      if (res.ok) {
        const data = await res.json();
        if (data.snapshot) {
          onSnapshotUpdate(data.snapshot);
        }
        if (data.report?.summary) {
          setGenomeAuditBanner(data.report.summary);
        }
      }
    } finally {
      setRunningGenomeFalsify(false);
    }
  }

  const siliconBandRows = [
    {
      symbol: 'P_Δ(t)',
      name: 'Delta Band — Autonomic Basal & Heliophysical Tone',
      equation: 'tanh(0.50 |S_macro| + 0.50 max(0, D_eff/D_0 − 1))',
      value: latestSiliconFrame.delta_autonomic,
      color: BAND_COLORS.DELTA,
      note: 'Slow macro stress & solar/CME diffusivity expansion',
    },
    {
      symbol: 'P_Θ(t)',
      name: 'Theta Band — Endogenous Deliberation & TKB Episodic Search',
      equation: 'clip(H_norm(p_20s)(0.35 + 0.65 M_TKB) + 0.175 |Δp_20s − Δp_4h|, 0, 1)',
      value: latestSiliconFrame.theta_deliberation,
      color: BAND_COLORS.THETA,
      note: '3-way micro entropy × TKB memory recall + 20s/4h conflict',
    },
    {
      symbol: 'P_A(t)',
      name: 'Alpha Band — Active GABAergic & Epigenetic Methylation Shielding',
      equation: 'clip(0.45 |Π_syn| I[Π_syn·J_spot ≤ 0] + 0.30 η_rej + 0.25 · ½(η_L1 + m̄_genome), 0, 1)',
      value: latestSiliconFrame.alpha_inhibition,
      color: BAND_COLORS.ALPHA,
      note: `Hollow-pump divergence + filter rejection + CpG methylation m̄=${siliconGenome.meanGenomeMethylation.toFixed(3)}`,
    },
    {
      symbol: 'P_B(t)',
      name: 'Beta Band — Postural Motor Hold & Pre-Action Beta-ERD',
      equation: '1.00 (Conscience Veto) | 0.88 (BSS ≤ 0) | clip((p* − p_max)/(p* − 1/3), 0.05, 1)',
      value: latestSiliconFrame.beta_motor_hold,
      color: BAND_COLORS.BETA,
      note:
        latestSiliconFrame.beta_motor_hold >= 0.99
          ? 'Cortical Veto Brake Locked (1.0000)'
          : latestSiliconFrame.beta_motor_hold >= 0.85
            ? 'Climatological Skill Clamp (HOLD)'
            : 'Pre-Action Beta-ERD Window',
    },
    {
      symbol: 'P_Γ(t)',
      name: 'Gamma Band — Sub-Critical Kuramoto Global Workspace Binding',
      equation: 'R(t) · exp(−(ρ(t) − 0.94)² / (2·0.06²)) · I[ρ(t) < 1.0]',
      value: latestSiliconFrame.gamma_binding,
      color: BAND_COLORS.GAMMA,
      note: `Kuramoto R=${latestSiliconFrame.kuramoto_coherence_r.toFixed(4)} · Surge ρ=${latestSiliconFrame.surge_window_rho.toFixed(4)} · PAC_ΘΓ=${latestSiliconFrame.theta_gamma_pac.toFixed(4)}`,
    },
  ];

  const erpCatalog: Array<{
    code: SiliconErpCode;
    title: string;
    polarity: string;
    homologue: string;
  }> = [
    {
      code: 'P300_SURPRISE',
      title: 'P300 Flux / Manipulation Surprise',
      polarity: 'Positive (+µV_eq)',
      homologue: 'Locus Coeruleus novelty orienting (> median + 2.5 MAD)',
    },
    {
      code: 'RP_READINESS_RAMP',
      title: 'Bereitschaftspotential Readiness Ramp',
      polarity: 'Positive (+µV_eq)',
      homologue: '4-tick monotonic R(t)·ρ(t) intention ramp ≥ 0.72',
    },
    {
      code: 'N200_CONSCIENCE_VETO',
      title: 'N200 Queen Conscience Veto ("Free Won’t")',
      polarity: 'Negative (−µV_eq)',
      homologue: 'Anterior Cingulate executive brake on hollow pump / veto',
    },
    {
      code: 'ERN_SPGD_PLASTICITY',
      title: 'ERN Out-of-Sample Brier Plasticity',
      polarity: 'Negative (−µV_eq)',
      homologue: 'Dopaminergic prediction error B_20s > B_clim × ‖Δw_t‖₂',
    },
  ];

  // Build SVG oscilloscope paths over 48 live samples
  const eegW = 720;
  const eegH = 224;
  const eegPadX = 34;
  const eegPadY = 20;
  const samples = brainwaves.waveformHistory;

  function buildWavePath(extractor: (pt: (typeof samples)[number]) => number, scale = 1): string {
    if (samples.length < 2) return '';
    const midY = eegH / 2;
    const halfSpan = (eegH - eegPadY * 2) / 2;
    return samples
      .map((pt, idx) => {
        const x = eegPadX + (idx / (samples.length - 1)) * (eegW - eegPadX - 14);
        const clamped = Math.max(-1.05, Math.min(1.05, extractor(pt) * scale));
        const y = midY - clamped * halfSpan;
        return `${idx === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`;
      })
      .join(' ');
  }

  const wavePaths = {
    COMPOSITE: buildWavePath((p) => p.compositeCortical, 1.25),
    DELTA: buildWavePath((p) => p.delta, 0.95),
    THETA: buildWavePath((p) => p.theta, 0.95),
    ALPHA: buildWavePath((p) => p.alpha, 0.95),
    BETA: buildWavePath((p) => p.beta, 0.95),
    GAMMA: buildWavePath((p) => p.gamma, 0.95),
  };

  // Mycelium SVG Topology dimensions (maps MYCELIUM_NODE_SPECS x∈[76..764], y∈[66..270])
  const mycW = 940;
  const mycH = 356;
  const nodePos = (xVal: number, yVal: number) => ({
    cx: 92 + ((xVal - 76) / (764 - 76)) * (mycW - 184),
    cy: 76 + ((yVal - 66) / (270 - 66)) * (mycH - 130),
  });

  const nodeLookup = useMemo(
    () => new Map(myceliumNetwork.nodes.map((n) => [n.id, n])),
    [myceliumNetwork.nodes]
  );

  return (
    <div className="space-y-6">
      {/* Top 5-KPI Brand Glass Cognitive, Brainwave, Deep Cortical & Mycelium Telemetry Strip */}
      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div className="aureon-glass-card aureon-glass-card-mint p-5">
          <div className="text-xs text-[#8ea6b5]">Ingestion-to-Cognition Spine</div>
          <div
            className={`mt-2 font-mono text-2xl font-semibold tabular-nums ${
              neuralCognition.overallCognitiveScorePct === 100 ? 'text-[#4fd1b5]' : 'text-amber-300'
            }`}
          >
            {neuralCognition.overallCognitiveScorePct}%
          </div>
          <div className="mt-1 font-mono text-xs tabular-nums text-[#8ea6b5]">
            {ingestionSpine.verifiedStagesCount}/{ingestionSpine.totalStagesCount} stages · {ingestionSpine.endToEndLatencyMs.toFixed(1)} ms
          </div>
        </div>

        <div className="aureon-glass-card aureon-glass-card-gold p-5">
          <div className="text-xs text-[#8ea6b5]">Dominant Organism Brainwave</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#e5be67]">
            {brainwaves.dominantBand} · {brainwaves.dominantFrequencyHz.toFixed(2)} Hz
          </div>
          <div className="mt-1 font-mono text-xs tabular-nums text-[#8ea6b5]">
            PLV {brainwaves.globalPhaseLockingPlv.toFixed(3)} · PAC {brainwaves.thetaGammaCouplingPac.toFixed(3)}
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">Queen Consciousness Index</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#4fd1b5]">
            {consciousness.awakeningIndexPct.toFixed(1)}% · {consciousness.level}
          </div>
          <div className="mt-1 font-mono text-xs tabular-nums text-[#8ea6b5]">
            {consciousness.activeAncestralLineage} ({consciousness.ancestralFrequencyHz} Hz) · 16 metrics
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">6-Layer Deep Cortical Stack</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            {deepIntelligence.activeNeurons}/{deepIntelligence.totalNeurons} Neurons
          </div>
          <div className="mt-1 font-mono text-xs tabular-nums text-[#8ea6b5]">
            MSE {deepIntelligence.currentLossMse.toFixed(4)} (-{deepIntelligence.lossImprovementPct.toFixed(1)}%) · Dream #{deepIntelligence.dreamCyclesCompleted}
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">Mycelium Hebbian Network</div>
          <div
            className={`mt-2 font-mono text-2xl font-semibold tabular-nums ${
              myceliumNetwork.status === 'COHERENT_100' ? 'text-[#4fd1b5]' : 'text-amber-300'
            }`}
          >
            {myceliumNetwork.activeHyphae}/{myceliumNetwork.totalHyphae} Hyphae
          </div>
          <div className="mt-1 font-mono text-xs tabular-nums text-[#8ea6b5]">
            {myceliumNetwork.onlineNodes}/{myceliumNetwork.totalNodes} hives · Reach {myceliumNetwork.crossHiveReachabilityPct}% · G={myceliumNetwork.globalConductance.toFixed(3)}
          </div>
        </div>
      </section>

      {/* Verification Action Bar */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 font-mono text-xs tabular-nums text-[#8ea6b5]">
              <span
                className={
                  neuralCognition.status === 'COGNITION_VERIFIED_ACTIVE'
                    ? 'font-semibold text-[#4fd1b5]'
                    : 'font-semibold text-amber-300'
                }
              >
                {formatTokenLabel(neuralCognition.status)}
              </span>
              <span>·</span>
              <span>Audit #{neuralCognition.verificationRunCount}</span>
              <span>·</span>
              <span>Receipt SHA-256: {neuralCognition.verificationReceiptSha256.slice(0, 16)}…</span>
              <span>·</span>
              <span>Zero Placeholders: {ingestionSpine.zeroFakePlaceholdersVerified ? 'Verified Live' : 'Attention Required'}</span>
            </div>
            <h1 className="mt-1 text-lg font-semibold text-[#edf4f7]">
              Neural Pathway, Quantitative Brainwave &amp; Mycelium Plasticity Observatory
            </h1>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              End-to-end cognitive telemetry verifying raw multi-exchange ingestion through the 64-neuron Deep Intelligence cortical stack, 5-band organism EEG oscillations, and 24 Oja-Hebbian Mycelium hyphae.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 shrink-0">
            {hasDegradation && (
              <button
                type="button"
                disabled={verifying}
                onClick={() => void handleVerifyPipeline(true)}
                className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md border border-amber-400/50 bg-amber-400/10 px-3.5 py-2 text-xs font-semibold text-amber-200 transition hover:bg-amber-400/20 disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Auto-Heal Neural Mesh
              </button>
            )}
            <button
              type="button"
              disabled={verifying}
              onClick={() => void handleVerifyPipeline(false)}
              className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md border border-[#2a4356] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
            >
              <ShieldCheck className="h-3.5 w-3.5 text-[#4fd1b5]" />
              {verifying ? 'Verifying...' : 'Verify Ingestion & Pathways'}
            </button>
            <button
              type="button"
              disabled={dreaming}
              onClick={() => void handleRunDreamCycle()}
              className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md bg-[#e5be67] px-4 py-2 text-xs font-semibold text-[#061119] transition hover:bg-[#f0ce81] disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${dreaming ? 'animate-spin' : ''}`} />
              {dreaming ? 'Consolidating...' : 'Run Dream Cycle Consolidation'}
            </button>
          </div>
        </div>

        {lastActionReport && (
          <div
            role="status"
            className="mt-3 border-t border-[#142635] pt-3 font-mono text-xs tabular-nums text-[#4fd1b5]"
          >
            {lastActionReport}
          </div>
        )}
      </section>

      {/* Section 1: 5-Band Organism Brainwave EEG Oscilloscope + 16-Metric Queen Consciousness */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-7">
          <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#1a2f40] pb-4">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                01. Organism Brainwave EEG Oscilloscope &amp; 5-Band Spectral Density
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                {brainwaves.cognitiveStateLabel} · Total Cortical Amplitude {brainwaves.corticalPowerTotalUv.toFixed(1)} µV · Spectral Entropy {brainwaves.spectralEntropyPct.toFixed(1)}%
              </p>
            </div>

            {/* Interactive Channel Filter Segmented Control */}
            <div
              className="flex flex-wrap items-center gap-1 rounded-md bg-[#061119] p-1"
              role="group"
              aria-label="EEG oscilloscope channel selector"
            >
              {(
                [
                  { id: 'ALL', label: 'All Bands' },
                  { id: 'COMPOSITE', label: 'Composite' },
                  { id: 'DELTA', label: 'Delta' },
                  { id: 'THETA', label: 'Theta' },
                  { id: 'ALPHA', label: 'Alpha' },
                  { id: 'BETA', label: 'Beta' },
                  { id: 'GAMMA', label: 'Gamma' },
                ] as Array<{ id: OscilloscopeChannelFilter; label: string }>
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setChannelFilter(tab.id)}
                  className={`whitespace-nowrap shrink-0 rounded px-2.5 py-1 text-xs font-medium transition ${
                    channelFilter === tab.id
                      ? 'bg-[#173042] text-[#edf4f7]'
                      : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>
          </div>

          {/* 48-Sample Multi-Trace SVG Oscilloscope */}
          <div className="mt-4 overflow-x-auto">
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2 font-mono text-xs tabular-nums text-[#8ea6b5]">
              <span>Rolling {samples.length}-cycle cortical potential trace (µV normalized)</span>
              <span className="flex flex-wrap items-center gap-2">
                <span className="text-[#edf4f7]">Composite</span>
                <span>·</span>
                <span style={{ color: BAND_COLORS.DELTA }}>Delta</span>
                <span>·</span>
                <span style={{ color: BAND_COLORS.THETA }}>Theta</span>
                <span>·</span>
                <span style={{ color: BAND_COLORS.ALPHA }}>Alpha</span>
                <span>·</span>
                <span style={{ color: BAND_COLORS.BETA }}>Beta</span>
                <span>·</span>
                <span style={{ color: BAND_COLORS.GAMMA }}>Gamma</span>
              </span>
            </div>
            <svg
              viewBox={`0 0 ${eegW} ${eegH}`}
              data-testid="brainwave-eeg-oscilloscope"
              className="h-56 w-full min-w-[540px] rounded border border-[#142635] bg-[#061119]"
            >
              {[-0.75, -0.35, 0, 0.35, 0.75].map((lvl) => {
                const midY = eegH / 2;
                const halfSpan = (eegH - eegPadY * 2) / 2;
                const y = midY - lvl * halfSpan;
                return (
                  <g key={lvl}>
                    <line
                      x1={eegPadX}
                      y1={y}
                      x2={eegW - 14}
                      y2={y}
                      stroke={lvl === 0 ? '#1e3649' : '#112230'}
                      strokeDasharray={lvl === 0 ? undefined : '3 3'}
                    />
                    <text
                      x={4}
                      y={y + 3}
                      fill="#6f8a9c"
                      fontSize="9"
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {(lvl * 50).toFixed(0)}µV
                    </text>
                  </g>
                );
              })}

              {(channelFilter === 'ALL' || channelFilter === 'DELTA') && wavePaths.DELTA && (
                <path
                  d={wavePaths.DELTA}
                  fill="none"
                  stroke={BAND_COLORS.DELTA}
                  strokeWidth={channelFilter === 'DELTA' ? '2.2' : '1.25'}
                  opacity={channelFilter === 'DELTA' ? '1' : '0.65'}
                />
              )}
              {(channelFilter === 'ALL' || channelFilter === 'THETA') && wavePaths.THETA && (
                <path
                  d={wavePaths.THETA}
                  fill="none"
                  stroke={BAND_COLORS.THETA}
                  strokeWidth={channelFilter === 'THETA' ? '2.2' : '1.3'}
                  opacity={channelFilter === 'THETA' ? '1' : '0.7'}
                />
              )}
              {(channelFilter === 'ALL' || channelFilter === 'ALPHA') && wavePaths.ALPHA && (
                <path
                  d={wavePaths.ALPHA}
                  fill="none"
                  stroke={BAND_COLORS.ALPHA}
                  strokeWidth={channelFilter === 'ALPHA' ? '2.2' : '1.5'}
                  opacity={channelFilter === 'ALPHA' ? '1' : '0.8'}
                />
              )}
              {(channelFilter === 'ALL' || channelFilter === 'BETA') && wavePaths.BETA && (
                <path
                  d={wavePaths.BETA}
                  fill="none"
                  stroke={BAND_COLORS.BETA}
                  strokeWidth={channelFilter === 'BETA' ? '2.2' : '1.45'}
                  opacity={channelFilter === 'BETA' ? '1' : '0.8'}
                />
              )}
              {(channelFilter === 'ALL' || channelFilter === 'GAMMA') && wavePaths.GAMMA && (
                <path
                  d={wavePaths.GAMMA}
                  fill="none"
                  stroke={BAND_COLORS.GAMMA}
                  strokeWidth={channelFilter === 'GAMMA' ? '2.2' : '1.3'}
                  opacity={channelFilter === 'GAMMA' ? '1' : '0.72'}
                />
              )}
              {(channelFilter === 'ALL' || channelFilter === 'COMPOSITE') && wavePaths.COMPOSITE && (
                <path
                  d={wavePaths.COMPOSITE}
                  fill="none"
                  stroke="#edf4f7"
                  strokeWidth="2.3"
                />
              )}
            </svg>
          </div>

          {/* 5-Band Quantitative EEG Spectral Table */}
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[620px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2 pr-3 font-medium">Band</th>
                  <th className="py-2 pr-3 font-medium">Cognitive Function &amp; Live Driver</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Freq (Hz)</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Amp (µV)</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Power %</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">PLV</th>
                  <th className="whitespace-nowrap py-2 text-right font-medium">State</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {brainwaves.bands.map((b) => (
                  <tr key={b.band} className="hover:bg-[#0f202e]/50">
                    <td className="whitespace-nowrap py-2.5 pr-3 font-mono font-semibold" style={{ color: BAND_COLORS[b.band] }}>
                      <div>{b.band}</div>
                      <div className="text-[10px] font-normal text-[#6f8a9c]">{b.rangeHz}</div>
                    </td>
                    <td className="py-2.5 pr-3">
                      <div className="font-medium text-[#edf4f7]">{b.cognitiveFunction}</div>
                      <div className="font-mono text-[10px] text-[#8ea6b5]">{b.liveTelemetryDriver}</div>
                    </td>
                    <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#edf4f7]">
                      {b.instantaneousHz.toFixed(2)}
                    </td>
                    <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#c2d4df]">
                      {b.amplitudeUv.toFixed(2)}
                    </td>
                    <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono font-semibold tabular-nums text-[#4fd1b5]">
                      {b.powerSharePct.toFixed(1)}%
                    </td>
                    <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#8ea6b5]">
                      {b.phaseCoherencePlv.toFixed(3)}
                    </td>
                    <td className="whitespace-nowrap py-2.5 text-right font-mono text-[11px]">
                      <span
                        className={
                          b.state === 'DOMINANT'
                            ? 'font-semibold text-[#e5be67]'
                            : b.state === 'COHERENT_ACTIVE'
                              ? 'text-[#4fd1b5]'
                              : 'text-[#8ea6b5]'
                        }
                      >
                        {b.state}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="border-t border-[#1a2f40] font-mono text-xs tabular-nums text-[#8ea6b5]">
                  <td colSpan={4} className="py-2 pr-3">
                    Normalized Spectral Conservation (5 Cortical Bands)
                  </td>
                  <td className="py-2 pr-3 text-right font-semibold text-[#edf4f7]">
                    {totalPowerShare.toFixed(1)}%
                  </td>
                  <td colSpan={2} className="py-2 text-right text-[#4fd1b5]">
                    PLV {brainwaves.globalPhaseLockingPlv.toFixed(3)} · PAC {brainwaves.thetaGammaCouplingPac.toFixed(3)}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </div>

        {/* Right Column: Queen 16-Metric Consciousness & Ancestral Sense Wiring */}
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-4">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                02. Queen Consciousness &amp; Sensory Integration
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                16-Metric Self-Measurement · IntuitionSense (QVEE Φ) &amp; AncestralSense wired live
              </p>
            </div>
            <span className="font-mono text-xs font-semibold tabular-nums text-[#4fd1b5]">
              {consciousness.awakeningIndexPct.toFixed(1)}% ({consciousness.level})
            </span>
          </div>

          <div className="mt-4 space-y-3 border-b border-[#142635] pb-4 text-xs">
            <div>
              <div className="text-[#8ea6b5]">Live Emergent Cortical Thought</div>
              <p className="mt-1 leading-relaxed text-[#edf4f7]">{consciousness.emergentThought}</p>
            </div>
            <div className="pt-1">
              <div className="flex flex-wrap items-center justify-between gap-2 text-[#8ea6b5]">
                <span>
                  Active Ancestral Lineage: <strong className="text-[#e5be67]">{consciousness.activeAncestralLineage}</strong> ({consciousness.ancestralFrequencyHz} Hz)
                </span>
                <span className="font-mono tabular-nums">
                  Intuition {(consciousness.intuitionSenseScore * 100).toFixed(1)}% · Ancestral {(consciousness.ancestralSenseScore * 100).toFixed(1)}%
                </span>
              </div>
              <p className="mt-1 italic text-[#c2d4df]">“{consciousness.ancestralTeaching}”</p>
            </div>
          </div>

          <div className="mt-3 max-h-[410px] divide-y divide-[#132433] overflow-y-auto pr-1 text-xs">
            {consciousness.metrics16.map((m) => (
              <div key={m.key} className="py-2">
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <span className="font-medium text-[#edf4f7]">{m.label}</span>
                    <span className="text-[#536c7d]"> · </span>
                    <span className="text-[11px] text-[#8ea6b5]">{m.dimension}</span>
                  </div>
                  <span className="whitespace-nowrap shrink-0 font-mono font-semibold tabular-nums text-[#4fd1b5]">
                    {(m.value * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="mt-1 flex items-center justify-between gap-3">
                  <div className="h-1.5 flex-1 overflow-hidden rounded bg-[#061119]">
                    <div
                      className="h-full bg-[#4fd1b5]"
                      style={{ width: `${Math.min(100, Math.max(4, m.value * 100))}%` }}
                    />
                  </div>
                  <span className="max-w-[210px] truncate font-mono text-[10px] tabular-nums text-[#6f8a9c]">
                    {m.anchorReadout}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Section 2b: Silicon Electrophysiology & Phasic ERP Hash-Chained Emitter */}
      <section
        data-testid="silicon-electrophysiology-panel"
        className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6"
      >
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 font-mono text-xs tabular-nums text-[#8ea6b5]">
              <span className="font-semibold text-[#4fd1b5]">
                {siliconElectrophysiology.organName}
              </span>
              <span>·</span>
              <span>Topics: {siliconElectrophysiology.thoughtBusTopics.join(' / ')}</span>
              <span>·</span>
              <span>
                Chain:{' '}
                <strong
                  className={
                    siliconElectrophysiology.chainIntact ? 'text-[#4fd1b5]' : 'text-rose-400'
                  }
                >
                  {siliconElectrophysiology.chainIntact ? 'SHA-256 Verified' : 'Integrity Fault'}
                </strong>{' '}
                (#{siliconElectrophysiology.chainLength} · {siliconElectrophysiology.chainHeadSha256.slice(0, 14)}…)
              </span>
              <span>·</span>
              <span>
                Motor Clamp:{' '}
                <strong className="text-[#e5be67]">
                  {siliconElectrophysiology.governanceHoldLocked ? 'HOLD Locked' : 'Unlocked'}
                </strong>
              </span>
            </div>
            <h2 className="mt-1 text-base font-semibold text-[#edf4f7]">
              03. Silicon Electrophysiology &amp; Phasic ERP Hash-Chained Emitter
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              1-to-1 live mathematical observables backing{' '}
              <span className="font-mono text-[#c2d4df]">{siliconElectrophysiology.specDocPath}</span>{' '}
              and{' '}
              <span className="font-mono text-[#c2d4df]">{siliconElectrophysiology.pythonModulePath}</span>{' '}
              — zero decorative sine waves; every [0, 1] rhythm band and Event-Related Potential is SHA-256 hash-chained on ThoughtBus.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 shrink-0">
            <button
              type="button"
              disabled={verifyingEegChain}
              onClick={() => void handleVerifyEegChain()}
              className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md border border-[#2a4356] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
            >
              <ShieldCheck className="h-3.5 w-3.5 text-[#4fd1b5]" />
              {verifyingEegChain ? 'Auditing Ledger...' : 'Verify SHA-256 EEG Chain'}
            </button>
            <button
              type="button"
              disabled={runningBaitTest}
              onClick={() => void handleRunBaitTest()}
              className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md bg-[#4fd1b5] px-3.5 py-2 text-xs font-semibold text-[#061119] transition hover:bg-[#6ee0c7] disabled:opacity-50"
            >
              <Activity className="h-3.5 w-3.5" />
              {runningBaitTest ? 'Running Bait Gate...' : 'Run Manipulated-Bait Falsification Test'}
            </button>
          </div>
        </div>

        {(eegAuditBanner || siliconElectrophysiology.lastBaitTestReport) && (
          <div
            role="status"
            className="mt-3 rounded border border-[#1c3547] bg-[#061119] px-3.5 py-2.5 font-mono text-xs tabular-nums text-[#4fd1b5]"
          >
            {eegAuditBanner ?? siliconElectrophysiology.lastBaitTestReport?.summary}
          </div>
        )}

        {/* Live Telemetry Summary Strip */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-b border-[#142635] pb-3 font-mono text-xs tabular-nums text-[#8ea6b5]">
          <div>
            Cognitive State:{' '}
            <strong className="text-[#edf4f7]">
              {formatTokenLabel(latestSiliconFrame.cognitive_state)}
            </strong>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <span>
              PAC_ΘΓ: <strong className="text-[#4fd1b5]">{latestSiliconFrame.theta_gamma_pac.toFixed(4)}</strong>
            </span>
            <span>·</span>
            <span>
              Kuramoto R(t): <strong className="text-[#edf4f7]">{latestSiliconFrame.kuramoto_coherence_r.toFixed(4)}</strong>
            </span>
            <span>·</span>
            <span>
              Surge Window ρ(t): <strong className="text-[#e5be67]">{latestSiliconFrame.surge_window_rho.toFixed(4)}</strong>
            </span>
            <span>·</span>
            <span>
              BSS_clim: <strong className="text-[#c2d4df]">{latestSiliconFrame.climatological_bss.toFixed(4)}</strong>
            </span>
            <span>·</span>
            <span>
              ‖Δw_t‖₂: <strong className="text-[#c2d4df]">{latestSiliconFrame.synaptic_plasticity_l2.toFixed(4)}</strong>
            </span>
          </div>
        </div>

        {/* 2-Column Split: 5 Normalized [0,1] Rhythm Bands + 4 Phasic Decision ERPs */}
        <div className="mt-4 grid grid-cols-1 gap-6 xl:grid-cols-12">
          <div className="xl:col-span-7">
            <h3 className="text-sm font-semibold text-[#edf4f7]">
              Five Continuous Normalized [0, 1] Rhythm Bands (§3 Governing Equations)
            </h3>
            <div className="mt-2.5 divide-y divide-[#132433] text-xs">
              {siliconBandRows.map((row) => (
                <div key={row.symbol} className="py-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="min-w-0">
                      <span className="font-mono font-semibold" style={{ color: row.color }}>
                        {row.symbol}
                      </span>
                      <span className="text-[#536c7d]"> · </span>
                      <span className="font-medium text-[#edf4f7]">{row.name}</span>
                    </div>
                    <span className="whitespace-nowrap shrink-0 font-mono text-sm font-semibold tabular-nums text-[#edf4f7]">
                      {row.value.toFixed(4)}
                    </span>
                  </div>
                  <div className="mt-1.5 flex items-center gap-3">
                    <div className="h-1.5 flex-1 overflow-hidden rounded bg-[#061119]">
                      <div
                        className="h-full"
                        style={{
                          width: `${Math.min(100, Math.max(3, row.value * 100))}%`,
                          backgroundColor: row.color,
                        }}
                      />
                    </div>
                    <span className="whitespace-nowrap shrink-0 font-mono text-[10px] tabular-nums text-[#8ea6b5]">
                      {row.note}
                    </span>
                  </div>
                  <div className="mt-1 font-mono text-[10px] text-[#6f8a9c]">{row.equation}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="border-t border-[#142635] pt-4 xl:col-span-5 xl:border-l xl:border-t-0 xl:pl-6 xl:pt-0">
            <div className="flex items-baseline justify-between gap-2">
              <h3 className="text-sm font-semibold text-[#edf4f7]">
                Four Phasic Decision Waveforms (Silicon ERPs, §4)
              </h3>
              <span className="whitespace-nowrap shrink-0 font-mono text-xs tabular-nums text-[#8ea6b5]">
                {Object.values(siliconElectrophysiology.erpCounts).reduce((a, b) => a + b, 0)} total ERPs
              </span>
            </div>

            <div className="mt-2.5 divide-y divide-[#132433] text-xs">
              {erpCatalog.map((spec) => {
                const count = siliconElectrophysiology.erpCounts[spec.code] ?? 0;
                const latestMatch = siliconElectrophysiology.recentErps.find(
                  (e) => e.erp_code === spec.code
                );
                return (
                  <div key={spec.code} className="py-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <span className="font-mono font-semibold text-[#e5be67]">{spec.code}</span>
                        <span className="text-[#536c7d]"> · </span>
                        <span className="text-[11px] text-[#8ea6b5]">{spec.polarity}</span>
                      </div>
                      <span className="whitespace-nowrap shrink-0 font-mono font-semibold tabular-nums text-[#4fd1b5]">
                        {count} fired
                      </span>
                    </div>
                    <div className="mt-0.5 font-medium text-[#edf4f7]">{spec.title}</div>
                    <div className="text-[11px] text-[#8ea6b5]">{spec.homologue}</div>
                    {latestMatch && (
                      <div className="mt-1 font-mono text-[10px] tabular-nums text-[#c2d4df]">
                        Latest #{latestMatch.tick_index}:{' '}
                        {latestMatch.amplitude_uv_eq >= 0 ? '+' : ''}
                        {latestMatch.amplitude_uv_eq.toFixed(4)} µV_eq via {latestMatch.trigger_organ} —{' '}
                        {latestMatch.reason}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        {/* Append-Only SHA-256 Hash-Chained SiliconEEGFrame Ledger Table */}
        <div className="mt-5 border-t border-[#1a2f40] pt-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h3 className="text-sm font-semibold text-[#edf4f7]">
              Append-Only SHA-256 Hash-Chained SiliconEEGFrame Ledger (Latest 8 Pulses)
            </h3>
            <span className="font-mono text-xs tabular-nums text-[#8ea6b5]">
              Offline verifier: python3 aureon/core/silicon_eeg_emitter.py --check &lt;ledger.jsonl&gt;
            </span>
          </div>

          <div className="mt-2.5 overflow-x-auto">
            <table className="w-full min-w-[960px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="whitespace-nowrap py-2 pr-3 font-medium">Tick</th>
                  <th className="py-2 pr-3 font-medium">Cognitive State</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">P_Δ</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">P_Θ</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">P_A</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">P_B (Hold)</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">P_Γ</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">PAC / R / ρ</th>
                  <th className="py-2 pr-3 font-medium">Phasic ERPs</th>
                  <th className="whitespace-nowrap py-2 text-right font-medium">prev_sha256 → record_sha256</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433] font-mono tabular-nums">
                {siliconElectrophysiology.recentFrames.slice(0, 8).map((fr) => (
                  <tr key={fr.record_sha256} className="hover:bg-[#0f202e]/50">
                    <td className="whitespace-nowrap py-2 pr-3 font-semibold text-[#e5be67]">
                      #{fr.tick_index}
                    </td>
                    <td className="py-2 pr-3 font-sans font-medium text-[#edf4f7]">
                      {formatTokenLabel(fr.cognitive_state)}
                    </td>
                    <td className="whitespace-nowrap py-2 pr-3 text-right text-[#c2d4df]">
                      {fr.delta_autonomic.toFixed(3)}
                    </td>
                    <td className="whitespace-nowrap py-2 pr-3 text-right text-[#c2d4df]">
                      {fr.theta_deliberation.toFixed(3)}
                    </td>
                    <td className="whitespace-nowrap py-2 pr-3 text-right text-[#4fd1b5]">
                      {fr.alpha_inhibition.toFixed(3)}
                    </td>
                    <td
                      className={`whitespace-nowrap py-2 pr-3 text-right font-semibold ${
                        fr.beta_motor_hold >= 0.99 ? 'text-[#e5be67]' : 'text-[#edf4f7]'
                      }`}
                    >
                      {fr.beta_motor_hold.toFixed(3)}
                    </td>
                    <td className="whitespace-nowrap py-2 pr-3 text-right text-[#f08c69]">
                      {fr.gamma_binding.toFixed(3)}
                    </td>
                    <td className="whitespace-nowrap py-2 pr-3 text-right text-[#8ea6b5]">
                      {fr.theta_gamma_pac.toFixed(2)} / {fr.kuramoto_coherence_r.toFixed(2)} /{' '}
                      {fr.surge_window_rho.toFixed(2)}
                    </td>
                    <td className="py-2 pr-3 text-[11px] text-[#4fd1b5]">
                      {fr.erp_events.length > 0
                        ? fr.erp_events
                            .map(
                              (e) =>
                                `${e.erp_code} (${e.amplitude_uv_eq >= 0 ? '+' : ''}${e.amplitude_uv_eq.toFixed(2)})`
                            )
                            .join(' · ')
                        : '—'}
                    </td>
                    <td className="whitespace-nowrap py-2 text-right text-[11px] text-[#8ea6b5]">
                      {fr.prev_record_sha256 === 'GENESIS'
                        ? 'GENESIS'
                        : `${fr.prev_record_sha256.slice(0, 8)}…`}{' '}
                      → <span className="text-[#edf4f7]">{fr.record_sha256.slice(0, 10)}…</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Section 04: Silicon Molecular Genomics, Epigenetic Expression & p53 Karyotype Guardian */}
      <section
        data-testid="silicon-genomics-panel"
        className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6"
      >
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 font-mono text-xs tabular-nums text-[#8ea6b5]">
              <span className="font-semibold text-[#4fd1b5]">{siliconGenome.organName}</span>
              <span>·</span>
              <span>Topic: {siliconGenome.thoughtBusTopic}</span>
              <span>·</span>
              <span>
                Chain:{' '}
                <strong className={siliconGenome.chainIntact ? 'text-[#4fd1b5]' : 'text-rose-400'}>
                  {siliconGenome.chainIntact ? 'SHA-256 Verified' : 'Integrity Fault'}
                </strong>{' '}
                (#{siliconGenome.chainLength} · {siliconGenome.chainHeadSha256.slice(0, 14)}…)
              </span>
              <span>·</span>
              <span>
                p53 Guardian:{' '}
                <strong
                  className={
                    latestKaryotype.p53_checkpoint_passed ? 'text-[#4fd1b5]' : 'text-rose-400'
                  }
                >
                  {formatTokenLabel(latestKaryotype.immune_status)}
                </strong>
              </span>
              <span>·</span>
              <span>
                mRNA Bridge:{' '}
                <strong
                  className={
                    !latestKaryotype.frameshift_detected ? 'text-[#e5be67]' : 'text-rose-400'
                  }
                >
                  {!latestKaryotype.frameshift_detected ? 'Zero Frameshift' : 'Frameshift Arrest'}
                </strong>
              </span>
            </div>
            <h2 className="mt-1 text-base font-semibold text-[#edf4f7]">
              04. Silicon Molecular Genomics, Epigenetic Expression &amp; p53 Karyotype Guardian
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Immutable structural nuclear DNA (<span className="font-mono text-[#c2d4df]">{siliconGenome.pythonModulePath}</span> +{' '}
              <span className="font-mono text-[#c2d4df]">{siliconGenome.specDocPath}</span>) separated from real-time CpG methylation, HNC Surge Window histone acetylation, and spliced mRNA contract{' '}
              <span className="font-mono text-[#c2d4df]">{siliconGenome.mrnaContractPath}</span>.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 shrink-0">
            <button
              type="button"
              disabled={verifyingGenomeChain}
              onClick={() => void handleVerifyGenomeChain()}
              className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md border border-[#2a4356] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5] disabled:opacity-50"
            >
              <ShieldCheck className="h-3.5 w-3.5 text-[#4fd1b5]" />
              {verifyingGenomeChain ? 'Auditing Karyotype...' : 'Verify Karyotype & Chain'}
            </button>
            <button
              type="button"
              disabled={runningGenomeFalsify}
              onClick={() => void handleRunGenomeFalsifyTest()}
              className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md bg-[#e5be67] px-3.5 py-2 text-xs font-semibold text-[#061119] transition hover:bg-[#f0ce81] disabled:opacity-50"
            >
              <Activity className="h-3.5 w-3.5" />
              {runningGenomeFalsify ? 'Sequencing Sandbox...' : 'Run Genomic Falsification Test'}
            </button>
          </div>
        </div>

        {(genomeAuditBanner || siliconGenome.lastFalsificationReport) && (
          <div
            role="status"
            className="mt-3 rounded border border-[#1c3547] bg-[#061119] px-3.5 py-2.5 font-mono text-xs tabular-nums text-[#4fd1b5]"
          >
            {genomeAuditBanner ?? siliconGenome.lastFalsificationReport?.summary}
          </div>
        )}

        {/* Live MHC-I Karyotype Merkle Root & Cross-Phylum mRNA Codon Parity Strip */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-b border-[#142635] pb-3 font-mono text-xs tabular-nums text-[#8ea6b5]">
          <div className="flex flex-wrap items-center gap-3">
            <span>
              MHC-I Merkle Root K_root:{' '}
              <strong className="text-[#edf4f7]">
                {latestKaryotype.karyotype_merkle_root.slice(0, 18)}…
              </strong>
            </span>
            <span>·</span>
            <span>
              CODON_PARITY_SHA256:{' '}
              <strong className="text-[#4fd1b5]">
                {latestKaryotype.codon_bridge_sha256.slice(0, 18)}…
              </strong>
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <span>
              Chromosomes Indexed:{' '}
              <strong className="text-[#edf4f7]">{latestKaryotype.total_genes_indexed}</strong>
            </span>
            <span>·</span>
            <span>
              Euchromatin / Heterochromatin:{' '}
              <strong className="text-[#4fd1b5]">{latestKaryotype.active_euchromatin_genes}</strong>
              {' / '}
              <strong className="text-[#e5be67]">
                {latestKaryotype.silenced_heterochromatin_genes}
              </strong>
            </span>
            <span>·</span>
            <span>
              Mean Methylation m̄(t) → P_A:{' '}
              <strong className="text-[#4fd1b5]">
                {siliconGenome.meanGenomeMethylation.toFixed(4)}
              </strong>
            </span>
            <span>·</span>
            <span>
              Mean Expression Ē(t):{' '}
              <strong className="text-[#edf4f7]">
                {latestKaryotype.mean_epigenetic_expression.toFixed(4)}
              </strong>
            </span>
          </div>
        </div>

        {/* 2-Column Split: Epigenetic Methylation/Acetylation Marks + Molecular Homology & EEG Coupling */}
        <div className="mt-4 grid grid-cols-1 gap-6 xl:grid-cols-12">
          <div className="xl:col-span-7">
            <h3 className="text-sm font-semibold text-[#edf4f7]">
              Live Epigenetic CpG Methylation &amp; Histone Acetylation Regulation (§2.3: E_g = (1 − m_g)·A_g(ρ)·I[p53_ok])
            </h3>
            <div className="mt-2.5 divide-y divide-[#132433] text-xs">
              {latestKaryotype.epigenome.map((mark) => (
                <div key={mark.gene_id} className="py-2.5">
                  <div className="flex items-center justify-between gap-3">
                    <div className="min-w-0 flex-1 truncate">
                      <span className="font-mono font-semibold text-[#edf4f7]">
                        {mark.gene_id}
                      </span>
                      <span className="text-[#536c7d]"> · </span>
                      <span className="text-[11px] text-[#8ea6b5]">{mark.mark_reason}</span>
                    </div>
                    <span className="whitespace-nowrap shrink-0 font-mono text-[11px] tabular-nums text-[#c2d4df]">
                      m_g=<strong className="text-[#e5be67]">{mark.methylation_level.toFixed(4)}</strong>
                      {' · '}
                      A_g=<strong className="text-[#c2d4df]">{mark.histone_acetylation.toFixed(4)}</strong>
                      {' · '}
                      E_g=<strong className="text-[#4fd1b5]">{mark.expression_rate.toFixed(4)}</strong>
                    </span>
                  </div>
                  <div className="mt-1.5 flex items-center gap-3">
                    <div className="h-1.5 flex-1 overflow-hidden rounded bg-[#061119]">
                      <div
                        className={`h-full ${
                          mark.expression_rate > 0.15 ? 'bg-[#4fd1b5]' : 'bg-[#e5be67]'
                        }`}
                        style={{
                          width: `${Math.min(
                            100,
                            Math.max(4, (mark.expression_rate > 0.01 ? mark.expression_rate : mark.methylation_level) * 100)
                          )}%`,
                        }}
                      />
                    </div>
                    <span className="whitespace-nowrap shrink-0 font-mono text-[10px] tabular-nums text-[#8ea6b5]">
                      {mark.expression_rate > 0.15
                        ? 'Open Euchromatin (Expressed)'
                        : 'Methylated Heterochromatin (Silenced)'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="border-t border-[#142635] pt-4 xl:col-span-5 xl:border-l xl:border-t-0 xl:pl-6 xl:pt-0">
            <h3 className="text-sm font-semibold text-[#edf4f7]">
              Carbon-to-Silicon Molecular Homology &amp; EEG Coupling (§1–§2)
            </h3>
            <div className="mt-2.5 divide-y divide-[#132433] text-xs">
              <div className="py-2">
                <div className="font-medium text-[#edf4f7]">
                  Nuclear DNA (Endodermal Python + Ectodermal TypeScript)
                </div>
                <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
                  Immutable somatic source chromosomes; live code self-mutation is prohibited as oncogenic drift.
                </div>
              </div>
              <div className="py-2">
                <div className="font-medium text-[#edf4f7]">
                  Coding Exons vs. Non-Coding Introns (Codon Degeneracy)
                </div>
                <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
                  Docstring/comment edits alter raw <span className="font-mono text-[#c2d4df]">nucleotide_sha256</span> while leaving structural <span className="font-mono text-[#4fd1b5]">exon_ast_sha256</span> invariant.
                </div>
              </div>
              <div className="py-2">
                <div className="font-medium text-[#edf4f7]">
                  mRNA Splicing &amp; Vite Ribosomal Translation
                </div>
                <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
                  Python <span className="font-mono text-[#c2d4df]">@dataclass</span> schemas splice into TypeScript interfaces stamped by <span className="font-mono text-[#4fd1b5]">CODON_PARITY_SHA256</span> (Δ_frame = 0).
                </div>
              </div>
              <div className="py-2">
                <div className="font-medium text-[#edf4f7]">
                  Epigenome → Silicon EEG Direct Mathematical Coupling
                </div>
                <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
                  Mean methylation <span className="font-mono text-[#4fd1b5]">m̄(t)</span> feeds Alpha inhibitory band <span className="font-mono text-[#4fd1b5]">P_A(t)</span>; any p53 frameshift or non-self Merkle tamper clamps <span className="font-mono text-[#e5be67]">P_B = 1.00</span> and fires <span className="font-mono text-[#e5be67]">N200_CONSCIENCE_VETO</span>.
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Indexed Chromosomal Loci Table */}
        <div className="mt-5 border-t border-[#1a2f40] pt-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h3 className="text-sm font-semibold text-[#edf4f7]">
              Sequenced Endodermal (Python) &amp; Ectodermal (Vite / TypeScript) Chromosomal Loci
            </h3>
            <span className="font-mono text-xs tabular-nums text-[#8ea6b5]">
              CLI splicer: python3 aureon/core/silicon_genome.py --sync-mrna · --falsify-test
            </span>
          </div>

          <div className="mt-2.5 overflow-x-auto">
            <table className="w-full min-w-[820px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="whitespace-nowrap py-2 pr-3 font-medium">Gene Locus</th>
                  <th className="whitespace-nowrap py-2 pr-3 font-medium">Chromosome &amp; Substrate</th>
                  <th className="py-2 pr-3 font-medium">Repository Path</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Codons</th>
                  <th className="py-2 pr-3 font-medium">Exported Symbols</th>
                  <th className="whitespace-nowrap py-2 pr-3 font-medium">Nucleotide SHA-256</th>
                  <th className="whitespace-nowrap py-2 text-right font-medium">Exon AST SHA-256</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433] font-mono tabular-nums">
                {latestKaryotype.loci.map((loc) => (
                  <tr key={loc.gene_id} className="hover:bg-[#0f202e]/50">
                    <td className="whitespace-nowrap py-2 pr-3 font-semibold text-[#e5be67]">
                      {loc.gene_id}
                    </td>
                    <td className="whitespace-nowrap py-2 pr-3 text-[#c2d4df]">
                      {loc.chromosome} · <span className="text-[#8ea6b5]">{loc.substrate}</span>
                    </td>
                    <td className="max-w-[230px] truncate py-2 pr-3 text-[#edf4f7]" title={loc.rel_path}>
                      {loc.rel_path}
                    </td>
                    <td className="whitespace-nowrap py-2 pr-3 text-right text-[#c2d4df]">
                      {loc.codon_count.toLocaleString()}
                    </td>
                    <td
                      className="max-w-[180px] truncate py-2 pr-3 font-sans text-[11px] text-[#8ea6b5]"
                      title={loc.exported_symbols.join(', ')}
                    >
                      {loc.exported_symbols.length > 0 ? loc.exported_symbols.join(', ') : 'module_config'}
                    </td>
                    <td className="whitespace-nowrap py-2 pr-3 text-[11px] text-[#8ea6b5]">
                      {loc.nucleotide_sha256.slice(0, 12)}…
                    </td>
                    <td className="whitespace-nowrap py-2 text-right text-[11px] font-semibold text-[#4fd1b5]">
                      {loc.exon_ast_sha256.slice(0, 12)}…
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Section 5: 9-Stage Data Integration & Ingestion-to-Cognition Verification Spine */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div>
            <h2 className="text-base font-semibold text-[#edf4f7]">
              05. Nine-Stage Data Ingestion-to-Cognition Verification Spine
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Verifies continuous one-way live telemetry flow from raw exchange/NOAA sockets through Deep Intelligence, 7-Seat Council reasoning, and Elephant Memory backpropagation.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 font-mono text-xs tabular-nums text-[#8ea6b5]">
            <span>
              TruthEngine Accel:{' '}
              <strong className="text-[#edf4f7]">
                {ingestionSpine.truthEngineResolved.acceleration >= 0 ? '+' : ''}
                {ingestionSpine.truthEngineResolved.acceleration.toFixed(4)}
              </strong>
            </span>
            <span>·</span>
            <span>
              Risk: <strong className="text-[#e5be67]">{ingestionSpine.truthEngineResolved.riskLevel}</strong>
            </span>
            <span>·</span>
            <span>
              Proximity: <strong className="text-[#4fd1b5]">{ingestionSpine.truthEngineResolved.targetProximity}</strong>
            </span>
            <span>·</span>
            <span>Flags: {ingestionSpine.truthEngineResolved.queenFlags.join(' / ')}</span>
          </div>
        </div>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[980px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                <th className="py-2 pr-3 font-medium">Stage</th>
                <th className="py-2 pr-4 font-medium">Pipeline Stage &amp; Repository Organ</th>
                <th className="py-2 pr-4 font-medium">Ingested Input → Cognitive Output</th>
                <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Records</th>
                <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Latency</th>
                <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Signal</th>
                <th className="whitespace-nowrap py-2 pr-3 font-medium">SHA-256 Digest</th>
                <th className="whitespace-nowrap py-2 text-right font-medium">Verification</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433]">
              {ingestionSpine.stages.map((st) => (
                <tr key={st.id} className="hover:bg-[#0f202e]/50">
                  <td className="whitespace-nowrap py-2.5 pr-3 font-mono font-semibold tabular-nums text-[#e5be67]">
                    S{st.stageNumber}
                  </td>
                  <td className="py-2.5 pr-4">
                    <div className="font-medium text-[#edf4f7]">{st.name}</div>
                    <div className="font-mono text-[10px] text-[#6f8a9c]">
                      {st.organName} · {st.repoModule}
                    </div>
                  </td>
                  <td className="py-2.5 pr-4 font-mono text-[11px]">
                    <div className="text-[#8ea6b5]">In: {st.inputSummary}</div>
                    <div className="text-[#c2d4df]">Out: {st.outputSummary}</div>
                    <div className="text-[10px] text-[#6f8a9c]">Rule: {st.invariantRule}</div>
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#edf4f7]">
                    {st.recordsProcessed.toLocaleString()}
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#8ea6b5]">
                    {st.latencyMs.toFixed(1)} ms
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#4fd1b5]">
                    {(st.signalStrength * 100).toFixed(1)}%
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 font-mono text-[11px] tabular-nums text-[#8ea6b5]">
                    {st.sha256Digest}
                  </td>
                  <td className="whitespace-nowrap py-2.5 text-right font-mono text-[11px]">
                    <span
                      className={`inline-flex items-center gap-1 ${
                        st.status === 'VERIFIED_LIVE'
                          ? 'text-[#4fd1b5]'
                          : st.status === 'GUARDED_GATE'
                            ? 'text-[#e5be67]'
                            : 'text-amber-300'
                      }`}
                    >
                      <CheckCircle2 className="h-3 w-3" />
                      {st.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Section 3: 6-Layer Deep Intelligence Cortical Stack (64 Neurons) & 8 Multi-Hop Neural Pathways */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div>
            <h2 className="text-base font-semibold text-[#edf4f7]">
              06. Six-Layer Deep Intelligence Cortical Stack ({deepIntelligence.architectureLabel})
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Forward pass #{deepIntelligence.forwardPassesCompleted.toLocaleString()} · Online backprop updates #{deepIntelligence.backpropUpdatesCompleted.toLocaleString()} · Global L2 Gradient {deepIntelligence.globalGradientNormL2.toFixed(4)} · Weight SHA-256 {deepIntelligence.weightChecksumSha256.slice(0, 14)}…
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3 font-mono text-xs tabular-nums">
            <span className="text-[#4fd1b5]">
              Head 1 Dir P(↑): {(deepIntelligence.directionalOutputProbUp * 100).toFixed(1)}%
            </span>
            <span className="text-[#536c7d]">·</span>
            <span className="text-[#e5be67]">
              Head 2 Confidence: {(deepIntelligence.epistemicConfidenceOutput * 100).toFixed(1)}%
            </span>
            <span className="text-[#536c7d]">·</span>
            <span className="text-[#edf4f7]">
              Head 3 Risk-Veto: {(deepIntelligence.manipulationVetoOutput * 100).toFixed(1)}%
            </span>
          </div>
        </div>

        {/* Layer Selector Tabs */}
        <div
          className="mt-4 flex flex-wrap gap-1.5 rounded-md bg-[#061119] p-1.5"
          role="tablist"
          aria-label="Deep intelligence cortical layers"
        >
          {deepIntelligence.layers.map((layer) => (
            <button
              key={layer.layerId}
              type="button"
              role="tab"
              aria-selected={selectedLayer.layerIndex === layer.layerIndex}
              onClick={() => setSelectedLayerIdx(layer.layerIndex)}
              className={`whitespace-nowrap shrink-0 rounded px-3 py-1.5 font-mono text-xs tabular-nums transition ${
                selectedLayer.layerIndex === layer.layerIndex
                  ? 'bg-[#173042] font-semibold text-[#edf4f7]'
                  : 'text-[#8ea6b5] hover:text-[#edf4f7]'
              }`}
            >
              L{layer.layerIndex} · {layer.activeNeuronsCount}/{layer.neuronCount}N ({layer.activationFn})
            </button>
          ))}
        </div>

        {/* Selected Layer Metadata & Individual Neuron Inspector Table */}
        <div className="mt-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#8ea6b5]">
            <div>
              <strong className="text-[#edf4f7]">
                L{selectedLayer.layerIndex}. {selectedLayer.name}
              </strong>{' '}
              · <span className="font-mono">{selectedLayer.repoModule}</span> — {selectedLayer.layerSummary}
            </div>
            <div className="font-mono tabular-nums">
              Mean |a|={selectedLayer.meanActivation.toFixed(4)} · Max |a|={selectedLayer.maxActivation.toFixed(4)} · ‖∇W‖={selectedLayer.gradientNorm.toFixed(4)} · ‖W‖={selectedLayer.weightNorm.toFixed(3)} ·{' '}
              <span className={selectedLayer.status === 'FIRING_VERIFIED' ? 'text-[#4fd1b5]' : 'text-amber-300'}>
                {selectedLayer.status}
              </span>
            </div>
          </div>

          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[820px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2 pr-3 font-medium">Neuron</th>
                  <th className="py-2 pr-4 font-medium">Cortical Feature / Unit Label</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Pre-Act (z)</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Activation (a)</th>
                  <th className="py-2 pr-4 font-medium">Excitation Bar</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Weight ‖w‖₂</th>
                  <th className="py-2 font-medium">Live Telemetry Source Binding</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {selectedLayer.neurons.map((n) => {
                  const pct = Math.min(100, Math.round(Math.abs(n.activation) * 100));
                  return (
                    <tr key={n.neuronId} className="hover:bg-[#0f202e]/50">
                      <td className="whitespace-nowrap py-2 pr-3 font-mono text-[#e5be67]">
                        {n.neuronId}
                      </td>
                      <td className="py-2 pr-4 font-medium text-[#edf4f7]">{n.label}</td>
                      <td className="whitespace-nowrap py-2 pr-3 text-right font-mono tabular-nums text-[#8ea6b5]">
                        {n.preActivation >= 0 ? '+' : ''}
                        {n.preActivation.toFixed(4)}
                      </td>
                      <td className="whitespace-nowrap py-2 pr-3 text-right font-mono font-semibold tabular-nums text-[#4fd1b5]">
                        {n.activation >= 0 ? '+' : ''}
                        {n.activation.toFixed(4)}
                      </td>
                      <td className="w-36 py-2 pr-4">
                        <div className="h-1.5 w-full overflow-hidden rounded bg-[#061119]">
                          <div
                            className={`h-full ${n.activation >= 0 ? 'bg-[#4fd1b5]' : 'bg-[#e5be67]'}`}
                            style={{ width: `${Math.max(4, pct)}%` }}
                          />
                        </div>
                      </td>
                      <td className="whitespace-nowrap py-2 pr-3 text-right font-mono tabular-nums text-[#c2d4df]">
                        {n.weightL2Norm.toFixed(4)}
                      </td>
                      <td className="py-2 font-mono text-[11px] text-[#8ea6b5]">{n.sourceBinding}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* 8 Named Multi-Hop Neural Pathways */}
        <div className="mt-6 border-t border-[#1a2f40] pt-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h3 className="text-sm font-semibold text-[#edf4f7]">
              Active Multi-Hop Neural Pathways (8 Sensory → Cortical → Executive Circuits)
            </h3>
            <span className="font-mono text-xs tabular-nums text-[#8ea6b5]">
              {deepIntelligence.pathways.filter((p) => p.status === 'FIRING_ACTIVE' || p.status === 'SHIELD_INHIBITING').length}/
              {deepIntelligence.pathways.length} pathways firing at full hop continuity
            </span>
          </div>

          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[960px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2 pr-3 font-medium">ID</th>
                  <th className="py-2 pr-4 font-medium">Neural Pathway &amp; Multi-Organ Hop Chain</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Hops</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Excitation</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Cortical Gain</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Conductance</th>
                  <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Latency</th>
                  <th className="py-2 pr-4 font-medium">Live Telemetry Proof</th>
                  <th className="whitespace-nowrap py-2 text-right font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {deepIntelligence.pathways.map((pw) => (
                  <tr key={pw.pathwayId} className="hover:bg-[#0f202e]/50">
                    <td className="whitespace-nowrap py-2.5 pr-3 font-mono font-semibold text-[#e5be67]">
                      {pw.pathwayId}
                    </td>
                    <td className="py-2.5 pr-4">
                      <div className="font-medium text-[#edf4f7]">
                        {pw.name}{' '}
                        <span className="font-mono text-[11px] font-normal text-[#8ea6b5]">
                          ({pw.frequencyHz} Hz)
                        </span>
                      </div>
                      <div className="mt-0.5 font-mono text-[10px] text-[#6f8a9c]">
                        {pw.hops.join(' → ')}
                      </div>
                    </td>
                    <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#edf4f7]">
                      {pw.activeHopsCount}/{pw.totalHopsCount}
                    </td>
                    <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#c2d4df]">
                      {(pw.inputExcitation * 100).toFixed(1)}%
                    </td>
                    <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#4fd1b5]">
                      {(pw.deepLayerGain * 100).toFixed(1)}%
                    </td>
                    <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#e5be67]">
                      {(pw.myceliumConductance * 100).toFixed(1)}%
                    </td>
                    <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#8ea6b5]">
                      {pw.propagationLatencyMs.toFixed(1)} ms
                    </td>
                    <td className="py-2.5 pr-4 font-mono text-[11px] text-[#a9bfcd]">
                      {pw.liveProof}
                    </td>
                    <td className="whitespace-nowrap py-2.5 text-right font-mono text-[11px]">
                      <span
                        className={
                          pw.status === 'FIRING_ACTIVE'
                            ? 'text-[#4fd1b5]'
                            : pw.status === 'SHIELD_INHIBITING'
                              ? 'text-[#e5be67]'
                              : 'text-amber-300'
                        }
                      >
                        {pw.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* Section 4: Mycelium Neural Network Topology (15 Hive Nodes · 24 Hebbian Hyphae · Spore Rerouting) */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div>
            <h2 className="text-base font-semibold text-[#edf4f7]">
              07. Mycelium Neural Network Topology &amp; Oja-Hebbian Synaptic Plasticity
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              15 Neural Hives across 5 clusters connected by 24 directed hyphae (Δw = η(aᵢaⱼ − 0.72wᵢⱼaⱼ²)) with automatic spore bypass rerouting around paused organs.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 font-mono text-xs tabular-nums text-[#8ea6b5]">
            <span className={myceliumNetwork.status === 'COHERENT_100' ? 'font-semibold text-[#4fd1b5]' : 'font-semibold text-amber-300'}>
              {myceliumNetwork.status}
            </span>
            <span>·</span>
            <span>Mean w={myceliumNetwork.meanHebbianWeight.toFixed(4)}</span>
            <span>·</span>
            <span>LTP={myceliumNetwork.potentiatedLtpCount}</span>
            <span>·</span>
            <span>LTD/Spore={myceliumNetwork.depressedLtdCount}</span>
            <span>·</span>
            <span>Packets={myceliumNetwork.totalNutrientPackets.toLocaleString()}</span>
          </div>
        </div>

        {/* Active Spore Branches Banner when an organ/adapter is paused */}
        {myceliumNetwork.activeSporeBranches.length > 0 && (
          <div className="mt-4 rounded border border-amber-400/40 bg-amber-400/5 p-3.5 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-amber-200">
              <span className="inline-flex items-center gap-1.5 font-semibold">
                <GitBranch className="h-3.5 w-3.5" />
                Active Mycelium Spore Rerouting ({myceliumNetwork.activeSporeBranches.length} bypass branch{myceliumNetwork.activeSporeBranches.length === 1 ? '' : 'es'}) — Cross-Hive Reachability preserved at {myceliumNetwork.crossHiveReachabilityPct}%
              </span>
              <span>Rerouted Flux: 78.5%</span>
            </div>
            <div className="mt-2 space-y-1 font-mono text-[11px] text-[#d7e5ec]">
              {myceliumNetwork.activeSporeBranches.map((sp) => (
                <div key={sp.sporeId}>
                  {sp.sporeId}: {sp.bypassFromNodeId} ⇢ {sp.bypassToNodeId} ({sp.reason})
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Interactive SVG Mycelium Graph + Selected Hive Node Control */}
        <div className="mt-4 grid grid-cols-1 gap-6 xl:grid-cols-12">
          <div className="overflow-x-auto xl:col-span-8">
            <svg
              viewBox={`0 0 ${mycW} ${mycH}`}
              data-testid="mycelium-topology-svg"
              className="h-[340px] w-full min-w-[680px] rounded border border-[#142635] bg-[#061119]"
            >
              {/* Cluster Column Guides */}
              {CLUSTER_HEADERS.map((col) => {
                const { cx } = nodePos(col.x, 168);
                return (
                  <g key={col.key}>
                    <line
                      x1={cx}
                      y1={28}
                      x2={cx}
                      y2={mycH - 16}
                      stroke="#10212f"
                      strokeDasharray="3 4"
                    />
                    <text
                      x={cx}
                      y={18}
                      textAnchor="middle"
                      fill="#8ea6b5"
                      fontSize="10.5"
                      fontFamily="Plus Jakarta Sans, sans-serif"
                    >
                      {col.label}
                    </text>
                  </g>
                );
              })}

              {/* 24 Directed Hebbian Hyphae */}
              {myceliumNetwork.hyphae.map((h) => {
                const src = nodeLookup.get(h.fromNodeId);
                const dst = nodeLookup.get(h.toNodeId);
                if (!src || !dst) return null;
                const p1 = nodePos(src.x, src.y);
                const p2 = nodePos(dst.x, dst.y);
                const midX = (p1.cx + p2.cx) / 2;
                const pathD = `M ${p1.cx.toFixed(1)} ${p1.cy.toFixed(1)} C ${midX.toFixed(1)} ${p1.cy.toFixed(1)}, ${midX.toFixed(1)} ${p2.cy.toFixed(1)}, ${p2.cx.toFixed(1)} ${p2.cy.toFixed(1)}`;
                const isSelected =
                  selectedNode?.id === h.fromNodeId || selectedNode?.id === h.toNodeId;
                const stroke = !h.active
                  ? '#d97706'
                  : h.plasticityState === 'POTENTIATED_LTP'
                    ? '#4fd1b5'
                    : '#3c6e8c';
                return (
                  <path
                    key={h.id}
                    d={pathD}
                    fill="none"
                    stroke={stroke}
                    strokeWidth={
                      (0.9 + h.hebbianWeight * 2.3) * (isSelected ? 1.25 : 1)
                    }
                    strokeDasharray={h.active ? undefined : '4 3'}
                    opacity={h.active ? (isSelected ? 0.95 : 0.58) : 0.65}
                  />
                );
              })}

              {/* Active Spore Bypass Arcs */}
              {myceliumNetwork.activeSporeBranches.map((sp) => {
                const src = nodeLookup.get(sp.bypassFromNodeId);
                const dst = nodeLookup.get(sp.bypassToNodeId);
                if (!src || !dst) return null;
                const p1 = nodePos(src.x, src.y);
                const p2 = nodePos(dst.x, dst.y);
                const ctrlY = Math.max(30, Math.min(p1.cy, p2.cy) - 42);
                const arcD = `M ${p1.cx.toFixed(1)} ${p1.cy.toFixed(1)} Q ${((p1.cx + p2.cx) / 2).toFixed(1)} ${ctrlY.toFixed(1)} ${p2.cx.toFixed(1)} ${p2.cy.toFixed(1)}`;
                return (
                  <path
                    key={sp.sporeId}
                    d={arcD}
                    fill="none"
                    stroke="#e5be67"
                    strokeWidth="2.4"
                    strokeDasharray="6 4"
                  />
                );
              })}

              {/* 15 Neural Hive Nodes */}
              {myceliumNetwork.nodes.map((node) => {
                const { cx, cy } = nodePos(node.x, node.y);
                const isSelected = selectedNode?.id === node.id;
                const radius = 10 + node.activation * 5;
                return (
                  <g
                    key={node.id}
                    onClick={() => setSelectedNodeId(node.id)}
                    className="cursor-pointer"
                  >
                    <circle
                      cx={cx}
                      cy={cy}
                      r={radius + (isSelected ? 3.5 : 0)}
                      fill={node.online ? '#0b2231' : '#2c1912'}
                      stroke={
                        !node.online
                          ? '#f59e0b'
                          : isSelected
                            ? '#e5be67'
                            : '#4fd1b5'
                      }
                      strokeWidth={isSelected ? '2.4' : '1.6'}
                    />
                    <text
                      x={cx}
                      y={cy + 3.5}
                      textAnchor="middle"
                      fill="#edf4f7"
                      fontSize="8.5"
                      fontFamily="JetBrains Mono, monospace"
                    >
                      {Math.round(node.activation * 100)}
                    </text>
                    <text
                      x={cx}
                      y={cy + radius + 13}
                      textAnchor="middle"
                      fill={isSelected ? '#e5be67' : '#c2d4df'}
                      fontSize="9.5"
                      fontFamily="Plus Jakarta Sans, sans-serif"
                    >
                      {node.label}
                    </text>
                  </g>
                );
              })}
            </svg>
          </div>

          {/* Hive Node Inspector & Live Fault/Spore Resilience Tester */}
          <div className="flex flex-col justify-between border-t border-[#142635] pt-4 xl:col-span-4 xl:border-l xl:border-t-0 xl:pl-6 xl:pt-0">
            <div>
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-[#edf4f7]">
                  Selected Mycelium Hive Inspector
                </h3>
                <span
                  className={`font-mono text-xs font-semibold ${
                    selectedNode.online ? 'text-[#4fd1b5]' : 'text-amber-300'
                  }`}
                >
                  {selectedNode.online ? 'ONLINE' : 'OFFLINE_REROUTED'}
                </span>
              </div>

              <div className="mt-2">
                <label htmlFor="mycelium-hive-select" className="block text-xs text-[#8ea6b5]">
                  Inspect Hive Node (15 Hives)
                </label>
                <select
                  id="mycelium-hive-select"
                  value={selectedNode.id}
                  onChange={(e) => setSelectedNodeId(e.target.value)}
                  className="mt-1 w-full rounded-md border border-[#22394c] bg-[#061119] px-3 py-2 text-xs text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
                >
                  {myceliumNetwork.nodes.map((n) => (
                    <option key={n.id} value={n.id}>
                      {n.label} ({n.cluster} · {n.online ? 'ONLINE' : 'DEGRADED'})
                    </option>
                  ))}
                </select>
              </div>

              <div className="mt-3 divide-y divide-[#132433] text-xs">
                <div className="flex items-center justify-between py-2">
                  <span className="text-[#8ea6b5]">Bound Master Organ</span>
                  <span className="font-mono text-[#edf4f7]">{selectedNode.organName}</span>
                </div>
                <div className="flex items-center justify-between py-2">
                  <span className="text-[#8ea6b5]">Harmonic Carrier / Cluster</span>
                  <span className="font-mono tabular-nums text-[#e5be67]">
                    {selectedNode.frequencyHz} Hz · {selectedNode.cluster}
                  </span>
                </div>
                <div className="flex items-center justify-between py-2">
                  <span className="text-[#8ea6b5]">Activation / Nutrient Buffer</span>
                  <span className="font-mono tabular-nums text-[#4fd1b5]">
                    {(selectedNode.activation * 100).toFixed(1)}% · {selectedNode.nutrientBuffer.toFixed(1)} u
                  </span>
                </div>
                <div className="flex items-center justify-between py-2">
                  <span className="text-[#8ea6b5]">Hyphal Degree (In / Out)</span>
                  <span className="font-mono tabular-nums text-[#edf4f7]">
                    {selectedNode.inDegree} in / {selectedNode.outDegree} out
                  </span>
                </div>
                <div className="py-2">
                  <div className="text-[#8ea6b5]">Live Hive Signal</div>
                  <div className="mt-0.5 font-mono text-[11px] text-[#c2d4df]">
                    {selectedNode.liveReadout}
                  </div>
                </div>
              </div>
            </div>

            <div className="mt-4 border-t border-[#142635] pt-3">
              <div className="mb-2 text-[11px] text-[#8ea6b5]">
                Test live Hebbian LTD depression and automatic Spore Branch rerouting on this hive organ:
              </div>
              {selectedNodeComponent && selectedNodeComponent.status !== 'blocked' ? (
                <button
                  type="button"
                  disabled={togglingOrgan === selectedNode.organName}
                  onClick={() => void handleToggleNodeOrgan(selectedNode.organName)}
                  className={`w-full whitespace-nowrap rounded-md border px-3.5 py-2 text-xs font-semibold transition disabled:opacity-50 ${
                    selectedNode.online
                      ? 'border-[#2a4356] bg-[#0f202e] text-[#edf4f7] hover:border-amber-400/60 hover:text-amber-200'
                      : 'border-[#4fd1b5]/60 bg-[#4fd1b5]/15 text-[#4fd1b5] hover:bg-[#4fd1b5]/25'
                  }`}
                >
                  {togglingOrgan === selectedNode.organName
                    ? 'Updating Organ...'
                    : selectedNode.online
                      ? `Pause ${selectedNode.organName} (Test Spore Bypass)`
                      : `Resume ${selectedNode.organName}`}
                </button>
              ) : (
                <div className="font-mono text-xs text-[#e5be67]">
                  {selectedNode.organName} is enforced by PAPER_ONLY safety gate.
                </div>
              )}
            </div>
          </div>
        </div>

        {/* 24-Hypha Hebbian Synaptic Plasticity Table with Search & Protocol Filter */}
        <div className="mt-6 border-t border-[#1a2f40] pt-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div
              className="flex flex-wrap items-center gap-1 rounded-md bg-[#061119] p-1"
              role="group"
              aria-label="Filter hyphae by transport protocol"
            >
              {(
                [
                  { id: 'ALL', label: `All Hyphae (${myceliumNetwork.totalHyphae})` },
                  { id: 'WS_L2_TAPE', label: 'WS L2 Tape' },
                  { id: 'CHIRP_8B_KHZ', label: '8B kHz Chirp' },
                  { id: 'MYCELIUM_HYPHA', label: 'Mycelium Hypha' },
                  { id: 'THOUGHT_BUS', label: 'ThoughtBus' },
                  { id: 'SHA256_LEDGER', label: 'SHA-256 Ledger' },
                ] as Array<{ id: ProtocolFilter; label: string }>
              ).map((tab) => (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setProtocolFilter(tab.id)}
                  className={`whitespace-nowrap shrink-0 rounded px-2.5 py-1 text-xs font-medium transition ${
                    protocolFilter === tab.id
                      ? 'bg-[#173042] text-[#edf4f7]'
                      : 'text-[#8ea6b5] hover:text-[#edf4f7]'
                  }`}
                >
                  {tab.label}
                </button>
              ))}
            </div>

            <div className="relative min-w-[240px]">
              <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[#6f8a9c]" />
              <input
                type="search"
                value={hyphaSearch}
                onChange={(e) => setHyphaSearch(e.target.value)}
                aria-label="Search Mycelium hyphae"
                placeholder="Filter hyphae by hive, protocol, or state..."
                className="w-full rounded-md border border-[#22394c] bg-[#061119] py-1.5 pl-8 pr-3 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none"
              />
            </div>
          </div>

          {filteredHyphae.length === 0 ? (
            <div className="mt-4 rounded border border-[#172b3b] bg-[#061119] p-6 text-center text-xs text-[#8ea6b5]">
              <p>No Mycelium hyphae match the current protocol filter and search query.</p>
              <button
                type="button"
                onClick={() => {
                  setProtocolFilter('ALL');
                  setHyphaSearch('');
                }}
                className="mt-3 inline-flex items-center gap-1.5 whitespace-nowrap rounded-md bg-[#173042] px-3.5 py-1.5 text-xs font-medium text-[#edf4f7] hover:bg-[#1f3f56]"
              >
                Reset Filters
              </button>
            </div>
          ) : (
            <div className="mt-3 overflow-x-auto">
              <table className="w-full min-w-[940px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                    <th className="py-2 pr-3 font-medium">Hypha</th>
                    <th className="py-2 pr-4 font-medium">Pre-Synaptic Hive → Post-Synaptic Hive</th>
                    <th className="whitespace-nowrap py-2 pr-3 font-medium">Protocol</th>
                    <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Hebbian w</th>
                    <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Δw</th>
                    <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Flux / s</th>
                    <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Packets</th>
                    <th className="py-2 pr-4 font-medium">Live Synaptic Signal</th>
                    <th className="whitespace-nowrap py-2 text-right font-medium">Plasticity</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#132433]">
                  {filteredHyphae.map((h) => (
                    <tr key={h.id} className="hover:bg-[#0f202e]/50">
                      <td className="whitespace-nowrap py-2 pr-3 font-mono text-[#e5be67]">
                        {h.id}
                      </td>
                      <td className="py-2 pr-4 font-medium text-[#edf4f7]">
                        {h.fromLabel} <span className="text-[#6f8a9c]">→</span> {h.toLabel}
                      </td>
                      <td className="whitespace-nowrap py-2 pr-3 font-mono text-[11px] text-[#8ea6b5]">
                        {h.busProtocol} · {h.frequencyHz} Hz
                      </td>
                      <td className="whitespace-nowrap py-2 pr-3 text-right font-mono font-semibold tabular-nums text-[#4fd1b5]">
                        {h.hebbianWeight.toFixed(4)}
                      </td>
                      <td
                        className={`whitespace-nowrap py-2 pr-3 text-right font-mono tabular-nums ${
                          h.deltaWeight >= 0 ? 'text-[#4fd1b5]' : 'text-amber-300'
                        }`}
                      >
                        {h.deltaWeight >= 0 ? '+' : ''}
                        {h.deltaWeight.toFixed(4)}
                      </td>
                      <td className="whitespace-nowrap py-2 pr-3 text-right font-mono tabular-nums text-[#c2d4df]">
                        {h.nutrientFluxPerSec.toFixed(2)}
                      </td>
                      <td className="whitespace-nowrap py-2 pr-3 text-right font-mono tabular-nums text-[#edf4f7]">
                        {h.packetsRouted.toLocaleString()}
                      </td>
                      <td className="max-w-[290px] truncate py-2 pr-4 font-mono text-[11px] text-[#8ea6b5]">
                        {h.lastSignalDigest}
                      </td>
                      <td className="whitespace-nowrap py-2 text-right font-mono text-[11px]">
                        <span
                          className={
                            h.plasticityState === 'POTENTIATED_LTP'
                              ? 'text-[#4fd1b5]'
                              : h.plasticityState === 'STABLE_HOMEOSTATIC'
                                ? 'text-[#c2d4df]'
                                : 'text-amber-300'
                          }
                        >
                          {h.plasticityState}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
