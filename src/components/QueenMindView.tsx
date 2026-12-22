import { useEffect, useState, type FormEvent } from 'react';
import { CheckCircle2, Orbit, RefreshCw, Send, ShieldCheck, Sparkles } from 'lucide-react';
import type { OrganismSnapshot, ThoughtEntry } from '../types';
import type { FrontierFullCoveragePayload } from '../hooks/useFrontierFullCoverage';
import { CognitiveCouncilPanel } from './CognitiveCouncilPanel';

interface QueenMindViewProps {
  snapshot: OrganismSnapshot;
  coverage?: FrontierFullCoveragePayload | null;
  onToggleMultiverse: (enabled: boolean) => Promise<void>;
  onRunMetacognitiveAudit: () => Promise<void>;
  onSnapshotUpdate?: (snap: OrganismSnapshot) => void;
  onOpenNeuralObservatory?: () => void;
  onOpenObservatory?: () => void;
}

export function QueenMindView({
  snapshot,
  coverage,
  onToggleMultiverse,
  onRunMetacognitiveAudit,
  onSnapshotUpdate,
  onOpenNeuralObservatory,
  onOpenObservatory,
}: QueenMindViewProps) {
  const { brain, metacognition, grandUnified, hncGears, cognitiveCouncil, neuralCognition } = snapshot;
  const { grandWheelNeuron } = grandUnified;
  const [thoughts, setThoughts] = useState<ThoughtEntry[]>([]);
  const [prompt, setPrompt] = useState('');
  const [sending, setSending] = useState(false);
  const [auditing, setAuditing] = useState(false);

  async function loadThoughts() {
    try {
      const res = await fetch('/api/thoughts');
      if (res.ok) {
        const data = await res.json();
        setThoughts(data.thoughts ?? []);
      }
    } catch {
      // ignore transient error
    }
  }

  useEffect(() => {
    void loadThoughts();
  }, []);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!prompt.trim()) return;
    setSending(true);
    try {
      const res = await fetch('/api/thoughts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: prompt.trim() }),
      });
      if (res.ok) {
        const data = await res.json();
        setPrompt('');
        if (data.snapshot && onSnapshotUpdate) {
          onSnapshotUpdate(data.snapshot);
        }
        await loadThoughts();
      }
    } finally {
      setSending(false);
    }
  }

  async function handleAuditClick() {
    setAuditing(true);
    try {
      await onRunMetacognitiveAudit();
      await loadThoughts();
    } finally {
      setAuditing(false);
    }
  }

  // Live HNC waveform SVG path
  const pts = brain.history;
  const W = 640;
  const H = 200;
  const pad = 26;

  const cohPath =
    pts.length > 1
      ? pts
          .map((pt, idx) => {
            const x = pad + (idx / (pts.length - 1)) * (W - pad * 2);
            const norm = Math.max(0, Math.min(1, (pt.coherence - 0.7) / 0.3));
            const y = H - pad - norm * (H - pad * 2);
            return `${idx === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`;
          })
          .join(' ')
      : '';

  const lambdaVals = pts.map((p) => p.lambda);
  const minLambda = lambdaVals.length > 0 ? Math.min(1.05, ...lambdaVals) - 0.06 : 1.05;
  const maxLambda = lambdaVals.length > 0 ? Math.max(1.75, ...lambdaVals) + 0.06 : 1.8;
  const lambdaSpan = Math.max(0.25, maxLambda - minLambda);

  const lambdaPath =
    pts.length > 1
      ? pts
          .map((pt, idx) => {
            const x = pad + (idx / (pts.length - 1)) * (W - pad * 2);
            const norm = Math.max(0, Math.min(1, (pt.lambda - minLambda) / lambdaSpan));
            const y = H - pad - norm * (H - pad * 2);
            return `${idx === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`;
          })
          .join(' ')
      : '';

  // Auris 9-Node Mandala polygon coordinates
  const cx = 150;
  const cy = 140;
  const maxR = 96;
  const radarPoints = brain.aurisNodes
    .map((node, idx) => {
      const angle = (idx / brain.aurisNodes.length) * Math.PI * 2 - Math.PI / 2;
      const r = maxR * Math.max(0.15, node.coherence);
      return `${(cx + Math.cos(angle) * r).toFixed(1)},${(cy + Math.sin(angle) * r).toFixed(1)}`;
    })
    .join(' ');

  const auris7b = coverage?.dr_auris_7b_state ?? null;
  const tandem = coverage?.tandem_cognitive_nexus ?? null;
  const metaCal = coverage?.metacognition_calibration ?? null;
  const kpParity = coverage?.unified_kp_parity ?? null;

  return (
    <div className="space-y-6">
      {/* Live HNC Core & Metacognitive Integrity Glass Strip */}
      <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div className="aureon-glass-card aureon-glass-card-mint p-5">
          <div className="text-xs text-[#8ea6b5]">Coherence Γ(t)</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#4fd1b5]">
            {brain.coherence.toFixed(6)}
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">Field state: {brain.fieldState}</div>
        </div>

        <div className="aureon-glass-card aureon-glass-card-gold p-5">
          <div className="text-xs text-[#8ea6b5]">Master Equation Λ(t)</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#e5be67]">
            {brain.lambda.toFixed(6)}
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">
            CASCADE {brain.cascade.toFixed(2)} · κt {brain.kappa.toFixed(3)}
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">Schumann Fundamental</div>
          <div className="mt-2 font-mono text-2xl font-semibold tabular-nums text-[#edf4f7]">
            {brain.schumannHz.toFixed(3)} Hz
          </div>
          <div className="mt-1 text-xs text-[#8ea6b5]">Earth resonance daemon active</div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">Lighthouse &amp; QGITA</div>
          <div
            className={`mt-2 whitespace-nowrap font-mono text-xl font-semibold leading-8 ${
              brain.lighthouseActive ? 'text-[#e5be67]' : 'text-[#edf4f7]'
            }`}
          >
            {brain.lighthouseActive ? 'LIGHTHOUSE LIT' : 'TRACKING'}
          </div>
          <div className="mt-1 font-mono text-xs tabular-nums text-[#8ea6b5]">
            QGITA FTCP count: {brain.qgitaFtcpCount}
          </div>
        </div>

        <div className="aureon-glass-card p-5">
          <div className="text-xs text-[#8ea6b5]">Metacognitive Integrity</div>
          <div
            className={`mt-2 font-mono text-2xl font-semibold tabular-nums ${
              metacognition.overallIntegrityPct === 100 ? 'text-[#4fd1b5]' : 'text-amber-300'
            }`}
          >
            {metacognition.overallIntegrityPct}%
          </div>
          <div className="mt-1 font-mono text-xs text-[#8ea6b5]">
            {metacognition.layerMatrix.filter((l) => l.status === 'OPERATIONAL_100').length}/12 layers · DAG {metacognition.dependencyDagValid ? 'VALID' : 'FAULT'}
          </div>
        </div>
      </section>

      {/* Live Dr. Auris 7B Throne, Tandem Cognitive Nexus & Queen 5-W Solar Calibration Glass Banner */}
      {(auris7b || tandem || metaCal) && (
        <section className="aureon-glass-card aureon-glass-card-gold overflow-hidden p-5">
          <div aria-hidden="true" className="aureon-specular-gold pointer-events-none absolute inset-x-0 top-0 h-px" />
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#24435a]/50 pb-3">
            <div>
              <div className="flex items-center gap-2 font-mono text-[11px] text-[#e5be67]">
                <Orbit className="h-4 w-4 text-[#4fd1b5]" />
                <span>DR. AURIS THRONE ↔ AUREON 7B · TANDEM COGNITIVE NEXUS · QUEEN 5-W CALIBRATION</span>
              </div>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Grounded S1–S5 synthesis, 28-organ 4-tier tandem coupling, and unified fractional NOAA 1m / GFZ Kp calibration feeding Queen Metacognition.
              </p>
            </div>
            {onOpenObservatory && (
              <button
                type="button"
                onClick={onOpenObservatory}
                className="aureon-glass-btn inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium text-[#e5be67]"
              >
                <Orbit className="h-3.5 w-3.5" />
                Open Solar &amp; Auris 7B Deck
              </button>
            )}
          </div>
          <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 font-mono text-xs">
            <div className="aureon-glass-sub p-3">
              <div className="text-[10px] uppercase text-[#8ea6b5]">Dr. Auris Throne</div>
              <div className={`mt-1 text-sm font-semibold ${auris7b?.throne_state?.gate_open ? 'text-[#4fd1b5]' : 'text-amber-300'}`}>
                {auris7b?.throne_state?.gate_open ? 'GATE OPEN' : 'GATED'} · {auris7b?.throne_state?.advisory ?? '—'}
              </div>
              <div className="mt-0.5 text-[10px] text-[#8ea6b5]">
                {auris7b?.cited_source_ids?.length ?? 0}/5 S1–S5 cited · Blessing{' '}
                {auris7b?.throne_state?.earth_blessing != null ? auris7b.throne_state.earth_blessing.toFixed(3) : '—'}
              </div>
            </div>
            <div className="aureon-glass-sub p-3">
              <div className="text-[10px] uppercase text-[#8ea6b5]">Aureon 7B Passport</div>
              <div className="mt-1 text-sm font-semibold text-[#e5be67]">
                {auris7b?.aureon_7b_checkpoint?.vocab_size?.toLocaleString() ?? '65,536'} BPE ·{' '}
                {auris7b?.aureon_7b_checkpoint?.weight_size_gb?.toFixed(2) ?? '13.03'} GiB
              </div>
              <div className="mt-0.5 text-[10px] text-[#8ea6b5]">
                {auris7b?.inference_status ?? 'standby'} · fallback=false
              </div>
            </div>
            <div className="aureon-glass-sub p-3">
              <div className="text-[10px] uppercase text-[#8ea6b5]">Tandem Cognitive Nexus</div>
              <div className="mt-1 text-sm font-semibold text-sky-300">
                {tandem?.active_organs_count ?? 0}/{tandem?.total_organs_evaluated ?? 28} Organs · R=
                {tandem?.kuramoto_r != null ? tandem.kuramoto_r.toFixed(3) : '—'}
              </div>
              <div className="mt-0.5 text-[10px] text-[#8ea6b5]">
                {tandem?.field_producers?.live_count ?? 0}/{tandem?.field_producers?.intended_count ?? 18} HNC producers · Γ{' '}
                {tandem?.tandem_coherence != null ? tandem.tandem_coherence.toFixed(3) : '—'}
              </div>
            </div>
            <div className="aureon-glass-sub p-3">
              <div className="text-[10px] uppercase text-[#8ea6b5]">Queen 5-W &amp; Unified Kp</div>
              <div className="mt-1 text-sm font-semibold text-[#4fd1b5]">
                Cycle #{metaCal?.queen_metacognition_5w?.cycle ?? '—'} · Kp{' '}
                {kpParity?.canonical_noaa_kp != null ? kpParity.canonical_noaa_kp.toFixed(2) : '—'}
              </div>
              <div className="mt-0.5 text-[10px] text-[#8ea6b5]">
                GFZ {kpParity?.canonical_gfz_kp != null ? kpParity.canonical_gfz_kp.toFixed(2) : '—'} · Seer{' '}
                {metaCal?.seer?.dominant_rune ?? '—'} · Lyra {metaCal?.lyra?.cymatics_pattern ?? '—'}
              </div>
            </div>
          </div>
        </section>
      )}

      {/* Live Organism Brainwaves, 64-Neuron Deep Cortical Stack & Mycelium Plasticity Summary */}
      <section className="aureon-glass-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 font-mono text-xs tabular-nums text-[#8ea6b5]">
              <span className="font-semibold text-[#4fd1b5]">
                EEG {neuralCognition.brainwaves.dominantBand} ({neuralCognition.brainwaves.dominantFrequencyHz.toFixed(2)} Hz · PLV {neuralCognition.brainwaves.globalPhaseLockingPlv.toFixed(3)})
              </span>
              <span>·</span>
              <span>
                Awakening {neuralCognition.consciousness.awakeningIndexPct.toFixed(1)}% ({neuralCognition.consciousness.level})
              </span>
              <span>·</span>
              <span>
                Deep Stack {neuralCognition.deepIntelligence.activeNeurons}/{neuralCognition.deepIntelligence.totalNeurons}N (MSE {neuralCognition.deepIntelligence.currentLossMse.toFixed(4)})
              </span>
              <span>·</span>
              <span>
                Mycelium {neuralCognition.myceliumNetwork.activeHyphae}/{neuralCognition.myceliumNetwork.totalHyphae} hyphae ({neuralCognition.myceliumNetwork.crossHiveReachabilityPct}% reach)
              </span>
            </div>
            <p className="mt-1 text-xs text-[#c2d4df]">
              {neuralCognition.consciousness.emergentThought}
            </p>
          </div>
          {onOpenNeuralObservatory && (
            <button
              type="button"
              onClick={onOpenNeuralObservatory}
              className="whitespace-nowrap shrink-0 rounded-md border border-[#2a4356] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5]"
            >
              Open Neural &amp; Brainwave Observatory
            </button>
          )}
        </div>
      </section>

      {/* Real-Time 7-Seat Cognitive Council, In-House Aureon LLM, SHA-256 Ledger, Probability Matrices, Historical Patterns & 11-Civilization Wisdom */}
      <CognitiveCouncilPanel
        cognitiveCouncil={cognitiveCouncil}
        onSnapshotUpdate={onSnapshotUpdate}
        onThoughtsChanged={loadThoughts}
      />

      {/* Metacognitive Self-Verification & Soul Protection Command Bar */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div>
            <div className="flex items-center gap-2 font-mono text-xs text-[#e5be67]">
              <Sparkles className="h-4 w-4 text-[#4fd1b5]" />
              <span>METACOGNITIVE ARCHITECTURE · 8 EXECUTIVE ORGANS · SHA-256 RECEIPT {metacognition.diagnosticReceiptSha256.slice(0, 14)}…</span>
            </div>
            <h2 className="mt-1 text-base font-semibold text-[#edf4f7]">
              Epistemic Self-Questioning, Soul Protection &amp; Self-Repair Governor
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Continuously audits {metacognition.hypotheses.length} falsifiable invariants across 9 ingestion-to-cognition stages, 5 brainwave bands, 64 deep cortical neurons, 24 Hebbian Mycelium hyphae, 8 HNC gears, and the SHA-256 In-House Aureon LLM Council ledger.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-4">
            <span
              className={`inline-flex items-center gap-1.5 font-mono text-xs font-semibold ${
                metacognition.soulProtection.invariantPass
                  ? 'text-[#4fd1b5]'
                  : 'text-amber-300'
              }`}
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              {metacognition.soulProtection.verdict}
            </span>
            <button
              type="button"
              disabled={auditing}
              onClick={() => void handleAuditClick()}
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md bg-[#e5be67] px-3.5 py-1.5 text-xs font-semibold text-[#061119] transition hover:bg-[#f0ce81] disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${auditing ? 'animate-spin' : ''}`} />
              {auditing ? 'Running Sweep...' : 'Run Metacognitive Self-Test & Repair'}
            </button>
          </div>
        </div>

        {/* 8 Metacognitive Executive Subsystems */}
        <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
          {metacognition.subsystems.map((sub) => (
            <div key={sub.organName} className="rounded border border-[#172b3b] bg-[#061119] p-3.5 text-xs">
              <div className="flex items-center justify-between gap-2 font-mono text-[10px]">
                <span className="text-[#8ea6b5]">{sub.frequencyHz} Hz</span>
                <span className={sub.status === 'OPERATIONAL' ? 'font-semibold text-[#4fd1b5]' : 'font-semibold text-amber-300'}>
                  {sub.status}
                </span>
              </div>
              <div className="mt-1 break-all font-mono text-xs font-semibold text-[#edf4f7]">
                {sub.organName}
              </div>
              <div className="mt-0.5 font-medium text-[#e5be67]">{sub.role}</div>
              <p className="mt-1.5 leading-relaxed text-[#8ea6b5]">{sub.proofSummary}</p>
            </div>
          ))}
        </div>

        {/* 5 Live Falsifiable Epistemic Hypotheses (organ/self_questioning_ai) */}
        <div className="mt-5 border-t border-[#1a2f40] pt-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="flex flex-wrap items-center gap-2 text-sm font-semibold text-[#edf4f7]">
              <span>Epistemic Self-Questioning Audit</span>
              <span className="text-[#536c7d]">·</span>
              <span className="font-mono text-xs font-normal text-[#4fd1b5]">
                organ/self_questioning_ai
              </span>
            </h3>
            <span className="font-mono text-xs text-[#8ea6b5]">
              Self-Repair Sweeps: {metacognition.selfRepairSweepCount} · Auto-Healed: {metacognition.autoHealedCount}
            </span>
          </div>

          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[880px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2 pr-3 font-medium">ID</th>
                  <th className="py-2 pr-4 font-medium">Falsifiable Metacognitive Question</th>
                  <th className="py-2 pr-4 font-medium">Live Observed Telemetry</th>
                  <th className="py-2 pr-4 font-medium">Required Invariant</th>
                  <th className="py-2 text-right font-medium">Verdict</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {metacognition.hypotheses.map((hyp) => (
                  <tr key={hyp.id} className="hover:bg-[#0f202e]/50">
                    <td className="whitespace-nowrap py-2.5 pr-3 font-mono text-[#e5be67]">{hyp.id}</td>
                    <td className="py-2.5 pr-4 font-medium text-[#edf4f7]">{hyp.question}</td>
                    <td className="py-2.5 pr-4 font-mono text-[11px] text-[#a9bfcd]">{hyp.observedValue}</td>
                    <td className="py-2.5 pr-4 font-mono text-[11px] text-[#6f8a9c]">{hyp.expectedInvariant}</td>
                    <td className="whitespace-nowrap py-2.5 text-right font-mono text-[11px]">
                      <span
                        className={`inline-flex items-center gap-1 ${
                          hyp.verdict === 'VERIFIED'
                            ? 'text-[#4fd1b5]'
                            : 'text-amber-300'
                        }`}
                      >
                        <CheckCircle2 className="h-3 w-3" />
                        {hyp.verdict}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* HNC 8-Gear Transmission, 3-Term Master Equation Λ(t) & 64-Sample Global Fluid DFT */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-baseline justify-between gap-3 border-b border-[#1a2f40] pb-4">
          <div>
            <h2 className="text-base font-semibold text-[#edf4f7]">
              HNC 8-Gear Transmission, Master Equation Λ(t) &amp; Global Fluid DFT
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Λ(t) = S(t) + α·tanh(g·Λ_Δt) + β·Λ(t−τ) · Hann-tapered 64-sample Discrete Fourier Transform feeding HarmonicObserver Vote 7 &amp; Kelly Buffer
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 font-mono text-xs tabular-nums">
            <span className={hncGears.allGearsLocked ? 'text-[#4fd1b5]' : 'text-amber-300'}>
              {hncGears.gears.filter((g) => g.status === 'ENGAGED_LOCKED').length}/8 GEARS LOCKED
            </span>
            <span className="text-[#536c7d]">·</span>
            <span className="text-[#e5be67]">
              {hncGears.trinity.verdict} ({(hncGears.trinity.alignmentScore * 100).toFixed(1)}%)
            </span>
            <span className="text-[#536c7d]">·</span>
            <span className="text-[#c2d4df]">
              Prime Seal {hncGears.masterFormula.primeSealRatio} ({(hncGears.masterFormula.primeSealConcordance * 100).toFixed(1)}%)
            </span>
          </div>
        </div>

        {/* 3-Term Master Equation Decomposition + β Island of Stability + HarmonicObserver Stages */}
        <div className="mt-4 grid grid-cols-1 gap-6 border-b border-[#142635] pb-5 lg:grid-cols-12">
          <div className="space-y-3 lg:col-span-7">
            <div className="flex flex-wrap items-baseline justify-between gap-2 text-xs">
              <span className="font-medium text-[#edf4f7]">
                Master Formula 3-Term Decomposition &amp; HarmonicObserver Gate
              </span>
              <span className="font-mono tabular-nums text-[#8ea6b5]">
                α={hncGears.observer.alpha} · g={hncGears.observer.gainG} · τ={hncGears.observer.tauTicks} ticks · Comb R(τ)={hncGears.masterFormula.lighthouseCombR >= 0 ? '+' : ''}
                {hncGears.masterFormula.lighthouseCombR.toFixed(3)}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-4 pt-1 sm:grid-cols-4">
              <div>
                <div className="text-xs text-[#8ea6b5]">Substrate S(t)</div>
                <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-[#edf4f7]">
                  {hncGears.masterFormula.substrateTermS.toFixed(4)}
                </div>
                <div className="mt-0.5 text-[11px] text-[#6f8a9c]">9-Node Auris field</div>
              </div>
              <div>
                <div className="text-xs text-[#8ea6b5]">Observer α·tanh(gΛ_Δt)</div>
                <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-[#4fd1b5]">
                  {hncGears.masterFormula.observerTermNonlinear >= 0 ? '+' : ''}
                  {hncGears.masterFormula.observerTermNonlinear.toFixed(4)}
                </div>
                <div className="mt-0.5 text-[11px] text-[#6f8a9c]">
                  Λ_Δt={hncGears.masterFormula.deltaWindowMean >= 0 ? '+' : ''}
                  {hncGears.masterFormula.deltaWindowMean.toFixed(4)}
                </div>
              </div>
              <div>
                <div className="text-xs text-[#8ea6b5]">Memory β·Λ(t−τ)</div>
                <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-[#e5be67]">
                  +{hncGears.masterFormula.memoryTermDelayed.toFixed(4)}
                </div>
                <div className="mt-0.5 font-mono text-[11px] tabular-nums text-[#6f8a9c]">
                  β={hncGears.observer.betaMemory.toFixed(3)} ∈ [{hncGears.observer.islandOfStabilityBounds[0]}, {hncGears.observer.islandOfStabilityBounds[1]}]
                </div>
              </div>
              <div>
                <div className="text-xs text-[#8ea6b5]">Stage Y Kelly Buffer</div>
                <div className="mt-1 font-mono text-lg font-semibold tabular-nums text-[#edf4f7]">
                  {hncGears.observer.stageYKellyBufferMult.toFixed(3)}x
                </div>
                <div className="mt-0.5 font-mono text-[11px] text-[#4fd1b5]">
                  Vote7 B:{hncGears.observer.stageTBuyVote7} / S:{hncGears.observer.stageVSellVote7}
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 pt-1 font-mono text-[11px] tabular-nums text-[#8ea6b5]">
              <span>
                Batten 3-Pass: P1={hncGears.batten3Pass.harmonicPass1.toFixed(3)} · P2={hncGears.batten3Pass.coherencePass2.toFixed(3)} · P3 Chaos={hncGears.batten3Pass.chaosTrendPass3}
              </span>
              <span>·</span>
              <span>
                Stability Cliff Margin: +{hncGears.observer.stabilityCliffMargin.toFixed(3)} ({hncGears.observer.withinIslandOfStability ? 'ISLAND_STABLE' : 'DRIFT_ALERT'})
              </span>
            </div>
          </div>

          {/* 5-Band Schumann/Fibonacci Global Fluid DFT Spectrum */}
          <div className="border-t border-[#142635] pt-4 lg:col-span-5 lg:border-l lg:border-t-0 lg:pl-6 lg:pt-0">
            <div className="flex flex-wrap items-baseline justify-between gap-2 text-xs">
              <span className="font-medium text-[#edf4f7]">
                Global Fluid DFT ({hncGears.dftSpectrum.populatedSamples}/{hncGears.dftSpectrum.sampleWindowSize} samples)
              </span>
              <span className="font-mono tabular-nums text-[#8ea6b5]">
                Dom {hncGears.dftSpectrum.dominantBandHz} Hz · Entropy {(hncGears.dftSpectrum.spectralEntropy * 100).toFixed(1)}%
              </span>
            </div>

            <div className="mt-2.5 divide-y divide-[#132433] text-xs">
              {hncGears.dftSpectrum.harmonics.map((bin) => (
                <div key={bin.targetHz} className="flex items-center justify-between gap-3 py-1.5">
                  <div className="min-w-0">
                    <span className="font-mono text-[#e5be67]">{bin.targetHz.toFixed(2).replace(/\.00$/, '')} Hz</span>{' '}
                    <span className="text-[#8ea6b5]">· {bin.bandLabel}</span>
                  </div>
                  <div className="whitespace-nowrap shrink-0 font-mono text-[11px] tabular-nums text-[#edf4f7]">
                    {bin.powerSharePct.toFixed(1)}%{' '}
                    <span className="text-[#6f8a9c]">(k={bin.dftBinK}, φ={bin.phaseRad.toFixed(2)})</span>
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-2 flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] tabular-nums text-[#8ea6b5]">
              <span>
                528 Hz Natural Dispersion: {(hncGears.dftSpectrum.natural528Dispersion * 100).toFixed(1)}%
              </span>
              <span className={hncGears.dftSpectrum.parasitic440Alert ? 'text-amber-300' : 'text-[#4fd1b5]'}>
                440 Hz Extraction: {(hncGears.dftSpectrum.extraction440PhaseSync * 100).toFixed(1)}% ({hncGears.dftSpectrum.parasitic440Alert ? 'SHIELD_ALERT' : 'CLEAN'})
              </span>
            </div>
          </div>
        </div>

        {/* 8 Interlocking HNC Transmission Gears Table */}
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[900px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                <th className="py-2 pr-3 font-medium">Gear</th>
                <th className="py-2 pr-3 font-medium">HNC Transmission Stage &amp; Repo Organ</th>
                <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Freq / Ratio</th>
                <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Torque</th>
                <th className="py-2 pr-3 font-medium">Upstream → Downstream Coupling</th>
                <th className="py-2 pr-3 font-medium">Live Telemetry Readout</th>
                <th className="whitespace-nowrap py-2 text-right font-medium">State</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433]">
              {hncGears.gears.map((gear) => (
                <tr key={gear.gearId} className="hover:bg-[#0f202e]/50">
                  <td className="whitespace-nowrap py-2.5 pr-3 font-mono font-semibold text-[#e5be67]">
                    {gear.gearId}
                  </td>
                  <td className="py-2.5 pr-3">
                    <div className="font-medium text-[#edf4f7]">{gear.name}</div>
                    <div className="font-mono text-[10px] text-[#6f8a9c]">{gear.repoSystem}</div>
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#c2d4df]">
                    <div>{gear.frequencyHz} Hz</div>
                    <div className="text-[10px] text-[#6f8a9c]">{gear.gearRatio}</div>
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 text-right font-mono tabular-nums text-[#4fd1b5]">
                    {(gear.torqueCoupling * 100).toFixed(1)}%
                  </td>
                  <td className="py-2.5 pr-3 font-mono text-[10px] text-[#8ea6b5]">
                    <div>{gear.upstreamFeed}</div>
                    <div className="text-[#e5be67]">→ {gear.downstreamTarget}</div>
                  </td>
                  <td className="py-2.5 pr-3 font-mono text-[11px] text-[#a9bfcd]">
                    {gear.liveTelemetry}
                  </td>
                  <td className="whitespace-nowrap py-2.5 text-right font-mono text-[11px]">
                    <span
                      className={
                        gear.status === 'ENGAGED_LOCKED' ? 'text-[#4fd1b5]' : 'text-amber-300'
                      }
                    >
                      {gear.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Grand Big Wheel (5 Pillars) + Quantum Telescope + Queen Neuron V2 (7-12-1 MLP) */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                Quantum Telescope &amp; Grand Big Wheel (5 Pillars)
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Geometric Platonic beam feeding golden-ratio Happiness Quotient and subconscious neural bias
              </p>
            </div>
            <span className="font-mono text-xs tabular-nums text-[#e5be67]">
              {grandWheelNeuron.quantumTelescope.dominantPlatonicSolid} · Beam{' '}
              {grandWheelNeuron.quantumTelescope.beamCoherence.toFixed(4)}
            </span>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-4 border-b border-[#142635] pb-4 sm:grid-cols-3">
            <div>
              <div className="text-xs text-[#8ea6b5]">Happiness Quotient</div>
              <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-[#4fd1b5]">
                {(grandWheelNeuron.happinessQuotient * 100).toFixed(2)}%
              </div>
            </div>
            <div>
              <div className="text-xs text-[#8ea6b5]">Subconscious Bias</div>
              <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-[#e5be67]">
                {grandWheelNeuron.subconsciousBias.toFixed(4)}x
              </div>
            </div>
            <div>
              <div className="text-xs text-[#8ea6b5]">Telescope P(↑)</div>
              <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-[#edf4f7]">
                {(grandWheelNeuron.quantumTelescope.spectrumProbUp * 100).toFixed(1)}%
              </div>
            </div>
          </div>

          <div className="mt-3 divide-y divide-[#132433] text-xs">
            {[
              { label: 'Love Resonance (528 Hz)', val: grandWheelNeuron.fivePillars.loveResonance },
              { label: 'Joy Frequency (+20s Skill)', val: grandWheelNeuron.fivePillars.joyFrequency },
              { label: 'Gaia Alignment (7.83 Hz)', val: grandWheelNeuron.fivePillars.gaiaAlignment },
              { label: 'Dream Equity Progress', val: grandWheelNeuron.fivePillars.dreamProgress },
              { label: 'Purpose Clarity', val: grandWheelNeuron.fivePillars.purposeClarity },
            ].map((p) => (
              <div key={p.label} className="flex items-center justify-between py-2">
                <span className="text-[#c2d4df]">{p.label}</span>
                <span className="font-mono tabular-nums text-[#4fd1b5]">
                  {(p.val * 100).toFixed(1)}%
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                Queen Neuron V2 ({grandWheelNeuron.queenNeuronV2.architecture} MLP)
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                7D Mycelium &amp; Big Wheel input vector → 12 ReLU hidden units → joy-amplified online backpropagation
              </p>
            </div>
            <span className="font-mono text-xs tabular-nums text-[#4fd1b5]">
              {grandWheelNeuron.queenNeuronV2.decision}
            </span>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-4 border-b border-[#142635] pb-4 sm:grid-cols-3">
            <div>
              <div className="text-xs text-[#8ea6b5]">Confidence Output</div>
              <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-[#4fd1b5]">
                {(grandWheelNeuron.queenNeuronV2.confidenceOutput * 100).toFixed(2)}%
              </div>
            </div>
            <div>
              <div className="text-xs text-[#8ea6b5]">Active ReLU Units</div>
              <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-[#edf4f7]">
                {grandWheelNeuron.queenNeuronV2.hiddenActivationsActive} / 12
              </div>
            </div>
            <div>
              <div className="text-xs text-[#8ea6b5]">Effective LR (η)</div>
              <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-[#e5be67]">
                {grandWheelNeuron.queenNeuronV2.effectiveLearningRate.toFixed(5)}
              </div>
            </div>
          </div>

          <div className="mt-3 space-y-1.5 text-xs">
            <div className="flex items-center justify-between text-[#8ea6b5]">
              <span>7D Input Vector [Nexus, Wisdom, Beam, Gaia, Love, Mycelium, Happiness]</span>
              <span className="font-mono tabular-nums">
                Trained {grandWheelNeuron.queenNeuronV2.trainedExamples} · Joy+{grandWheelNeuron.queenNeuronV2.joyAmplifiedUpdates}
              </span>
            </div>
            <div className="grid grid-cols-7 gap-1.5 pt-1 font-mono text-[11px] tabular-nums">
              {[
                { k: 'Nexus', v: grandWheelNeuron.queenNeuronV2.inputs7D[0] },
                { k: 'Wisdom', v: grandWheelNeuron.queenNeuronV2.inputs7D[1] },
                { k: 'Beam', v: grandWheelNeuron.queenNeuronV2.inputs7D[2] },
                { k: 'Gaia', v: grandWheelNeuron.queenNeuronV2.inputs7D[3] },
                { k: 'Love', v: grandWheelNeuron.queenNeuronV2.inputs7D[4] },
                { k: 'Mesh', v: grandWheelNeuron.queenNeuronV2.inputs7D[5] },
                { k: 'Happy', v: grandWheelNeuron.queenNeuronV2.inputs7D[6] },
              ].map((item) => (
                <div
                  key={item.k}
                  className="rounded border border-[#172b3b] bg-[#061119] px-1.5 py-2 text-center"
                >
                  <div className="text-[10px] text-[#8ea6b5]">{item.k}</div>
                  <div className="mt-0.5 text-[#edf4f7]">{item.v.toFixed(2)}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Live HNC Waveform + Auris 9-Node Mandala */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1a2f40] pb-4">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                Harmonic Reality Field — Live Stream
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">{brain.queenState}</p>
            </div>
            <label className="flex cursor-pointer items-center gap-2 text-xs text-[#c2d4df]">
              <input
                type="checkbox"
                checked={brain.multiverseEnabled}
                onChange={(e) => void onToggleMultiverse(e.target.checked)}
                className="h-4 w-4 accent-[#e5be67]"
              />
              <span>Multiverse Extension ({brain.multiverseEnabled ? 'LOCKED' : 'UNIFIED'})</span>
            </label>
          </div>

          <div className="mt-4 overflow-x-auto">
            <div className="mb-2 flex items-center justify-between text-xs text-[#8ea6b5]">
              <span>Last {pts.length} live cycles (1s cadence)</span>
              <span className="font-mono">
                <span className="text-[#4fd1b5]">Γ(t) Coherence</span> ·{' '}
                <span className="text-[#e5be67]">Λ(t) Master</span>
              </span>
            </div>
            <svg viewBox={`0 0 ${W} ${H}`} className="h-56 w-full min-w-[460px] rounded bg-[#061119]">
              {[0.75, 0.85, 0.95].map((tick) => {
                const norm = (tick - 0.7) / 0.3;
                const y = H - pad - norm * (H - pad * 2);
                return (
                  <g key={tick}>
                    <line x1={pad} y1={y} x2={W - pad} y2={y} stroke="#132535" strokeDasharray="3 3" />
                    <text x={4} y={y + 3} fill="#6f8a9c" fontSize="9" fontFamily="JetBrains Mono, monospace">
                      {tick.toFixed(2)}
                    </text>
                  </g>
                );
              })}
              {lambdaPath && <path d={lambdaPath} fill="none" stroke="#e5be67" strokeWidth="1.8" opacity="0.85" />}
              {cohPath && <path d={cohPath} fill="none" stroke="#4fd1b5" strokeWidth="2.4" />}
            </svg>
          </div>
        </div>

        {/* Auris 9-Node Harmonic Mandala */}
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-5">
          <div className="border-b border-[#1a2f40] pb-4">
            <h2 className="text-base font-semibold text-[#edf4f7]">Auris 9-Node Telemetry Lattice</h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Pure physical modulation from live WS orderbook, spread, VIX term, and NOAA solar bath
            </p>
          </div>

          <div className="mt-3 flex justify-center">
            <svg viewBox="0 0 300 280" className="h-64 w-full max-w-[300px]">
              {[0.35, 0.65, 0.95].map((ring) => (
                <circle
                  key={ring}
                  cx={cx}
                  cy={cy}
                  r={maxR * ring}
                  fill="none"
                  stroke="#182d3e"
                  strokeWidth="1"
                />
              ))}
              {brain.aurisNodes.map((node, idx) => {
                const angle = (idx / brain.aurisNodes.length) * Math.PI * 2 - Math.PI / 2;
                const x2 = cx + Math.cos(angle) * maxR;
                const y2 = cy + Math.sin(angle) * maxR;
                const lx = cx + Math.cos(angle) * (maxR + 22);
                const ly = cy + Math.sin(angle) * (maxR + 22);
                return (
                  <g key={node.name}>
                    <line x1={cx} y1={cy} x2={x2} y2={y2} stroke="#142736" strokeWidth="1" />
                    <text
                      x={lx}
                      y={ly + 3}
                      textAnchor="middle"
                      fill="#a9bfcd"
                      fontSize="9.5"
                    >
                      {node.name}
                    </text>
                  </g>
                );
              })}
              {radarPoints && (
                <polygon
                  points={radarPoints}
                  fill="#4fd1b5"
                  fillOpacity="0.16"
                  stroke="#4fd1b5"
                  strokeWidth="1.8"
                />
              )}
              <circle cx={cx} cy={cy} r="4" fill="#e5be67" />
            </svg>
          </div>
        </div>
      </section>

      {/* Auris Node Table + Mind Hub Command Interface */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-7">
          <h3 className="border-b border-[#1a2f40] pb-3 text-sm font-semibold text-[#edf4f7]">
            Auris Node Telemetry &amp; Physical Channel Bindings
          </h3>
          <div className="mt-2 overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2 pr-3 font-medium">Node</th>
                  <th className="py-2 pr-3 font-medium">Physical Channel</th>
                  <th className="py-2 pr-3 text-right font-medium">Freq</th>
                  <th className="py-2 pr-3 text-right font-medium">Coherence</th>
                  <th className="py-2 text-right font-medium">State</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {brain.aurisNodes.map((node) => (
                  <tr key={node.name}>
                    <td className="py-2 pr-3 font-medium text-[#edf4f7]">{node.name}</td>
                    <td className="py-2 pr-3 text-[#8ea6b5]">
                      <div>{node.role}</div>
                      <div className="font-mono text-[10px] text-[#6f8a9c]">{node.signal}</div>
                    </td>
                    <td className="py-2 pr-3 text-right font-mono tabular-nums text-[#8ea6b5]">
                      {node.frequencyHz.toFixed(0)} Hz
                    </td>
                    <td className="py-2 pr-3 text-right font-mono tabular-nums text-[#4fd1b5]">
                      {node.coherence.toFixed(4)}
                    </td>
                    <td className="py-2 text-right font-mono text-[11px] text-[#e5be67]">
                      {node.state}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="flex flex-col rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5 xl:col-span-5">
          <h3 className="border-b border-[#1a2f40] pb-3 text-sm font-semibold text-[#edf4f7]">
            Mind Hub Command Console
          </h3>
          <p className="mt-2 text-xs text-[#8ea6b5]">
            Send direct commands to AureonBrain (try “audit”, “mesh”, “neuron”, “thermo”, “hnc”, or “trade”).
          </p>

          <form onSubmit={handleSubmit} className="mt-3 flex gap-2">
            <input
              type="text"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              aria-label="Mind Hub command input"
              placeholder="Query Queen Mind or issue diagnostic command..."
              className="flex-1 rounded-md border border-[#22394c] bg-[#061119] px-3 py-2 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none"
            />
            <button
              type="submit"
              disabled={sending}
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md bg-[#e5be67] px-3.5 py-2 text-xs font-semibold text-[#061119] hover:bg-[#f0ce81] disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              Send
            </button>
          </form>

          <div className="mt-4 max-h-64 flex-1 divide-y divide-[#132433] overflow-y-auto pr-1">
            {thoughts.map((entry) => (
              <div key={entry.id} className="py-2.5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px]">
                  <span className="text-[#4fd1b5]">
                    {entry.author} · {entry.route}
                  </span>
                  <span className="text-[#e5be67]">{entry.verdict}</span>
                </div>
                {entry.ledgerSha256 && (
                  <div className="mt-0.5 font-mono text-[10px] tabular-nums text-[#6f8a9c]">
                    Ledger SHA-256: {entry.ledgerSha256.slice(0, 18)}…
                    {entry.councilDecision ? ` · ${entry.councilDecision}` : ''}
                    {entry.matchedPattern ? ` · ${entry.matchedPattern}` : ''}
                  </div>
                )}
                <p className="mt-1 leading-relaxed text-[#d7e5ec]">{entry.message}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
