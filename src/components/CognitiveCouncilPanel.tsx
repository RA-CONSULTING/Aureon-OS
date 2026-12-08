import { useState, type FormEvent } from 'react';
import { CheckCircle2, RefreshCw, Send, ShieldCheck } from 'lucide-react';
import type {
  AureonCouncilVoiceId,
  CanonicalMarketRegime,
  CognitiveCouncilSnapshot,
  CouncilLedgerEntry,
  OrganismSnapshot,
} from '../types';

interface CognitiveCouncilPanelProps {
  cognitiveCouncil: CognitiveCouncilSnapshot;
  onSnapshotUpdate?: (snap: OrganismSnapshot) => void;
  onThoughtsChanged?: () => Promise<void>;
}

const REGIME_SHORT_LABELS: Record<CanonicalMarketRegime, string> = {
  ACCUMULATION_SURGE: 'SURGE',
  HARMONIC_TREND: 'TREND',
  EQUILIBRIUM_QUIET: 'QUIET',
  HOLLOW_PUMP_MANIPULATION: 'HOLLOW',
  MACRO_SOLAR_TURBULENCE: 'SOLAR',
};

const VOICE_OPTIONS: Array<{ id: AureonCouncilVoiceId; label: string }> = [
  { id: 'council', label: 'Council Arbiter (852 Hz)' },
  { id: 'queen', label: 'Queen Sero Conscience (963 Hz)' },
  { id: 'architect', label: 'HNC 8-Gear Architect (741 Hz)' },
  { id: 'vault', label: 'Elephant Memory Vault (432 Hz)' },
  { id: 'miner', label: 'Emergent Miner QVEE (639 Hz)' },
  { id: 'scout', label: 'Whale & Fluid Scout (880 Hz)' },
  { id: 'lover', label: '528 Hz Wisdom Elder (528 Hz)' },
];

const QUICK_PROBES: Array<{ label: string; prompt: string; voice: AureonCouncilVoiceId }> = [
  {
    label: 'Explain Council Verdict',
    prompt: 'Explain current Council decision logic, 7-seat quorum votes, and Batten 4th-pass gate',
    voice: 'council',
  },
  {
    label: 'Audit Probability Matrices',
    prompt: 'Audit 5x5 Markov regime transition matrix and 9-channel Bayesian log-odds posterior',
    voice: 'architect',
  },
  {
    label: 'Match Patterns & 11 Civs',
    prompt: 'Correlate live 10D historical pattern recognition with all 11 civilization wisdom pillars',
    voice: 'lover',
  },
];

export function CognitiveCouncilPanel({
  cognitiveCouncil,
  onSnapshotUpdate,
  onThoughtsChanged,
}: CognitiveCouncilPanelProps) {
  const [selectedVoice, setSelectedVoice] = useState<AureonCouncilVoiceId>('council');
  const [llmPrompt, setLlmPrompt] = useState('');
  const [convening, setConvening] = useState(false);
  const [querying, setQuerying] = useState(false);
  const [selectedLedgerId, setSelectedLedgerId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { historicalPatterns, probabilityMatrix, wisdom, ledger, latestDeliberation } =
    cognitiveCouncil;

  const inspectedEntry: CouncilLedgerEntry =
    (selectedLedgerId ? ledger.find((e) => e.ledgerId === selectedLedgerId) : undefined) ??
    latestDeliberation;

  async function handleConveneNow() {
    setConvening(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/council/deliberate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ voice: selectedVoice }),
      });
      if (!res.ok) {
        setErrorMsg('Failed to convene Council deliberation.');
        return;
      }
      const data = await res.json();
      if (data.entry?.ledgerId) {
        setSelectedLedgerId(data.entry.ledgerId);
      }
      if (data.snapshot && onSnapshotUpdate) {
        onSnapshotUpdate(data.snapshot);
      }
      if (onThoughtsChanged) {
        await onThoughtsChanged();
      }
    } catch {
      setErrorMsg('Network error while convening Cognitive Council.');
    } finally {
      setConvening(false);
    }
  }

  async function runInHouseLlmQuery(promptText: string, voiceOverride?: AureonCouncilVoiceId) {
    const clean = promptText.trim();
    if (!clean) return;
    setQuerying(true);
    setErrorMsg(null);
    try {
      const res = await fetch('/api/council/llm', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          prompt: clean,
          voice: voiceOverride ?? selectedVoice,
        }),
      });
      if (!res.ok) {
        setErrorMsg('In-House Aureon LLM rejected empty or malformed query.');
        return;
      }
      const data = await res.json();
      setLlmPrompt('');
      if (data.entry?.ledgerId) {
        setSelectedLedgerId(data.entry.ledgerId);
      }
      if (data.snapshot && onSnapshotUpdate) {
        onSnapshotUpdate(data.snapshot);
      }
      if (onThoughtsChanged) {
        await onThoughtsChanged();
      }
    } catch {
      setErrorMsg('Network error while querying In-House Aureon LLM.');
    } finally {
      setQuerying(false);
    }
  }

  function handleFormSubmit(e: FormEvent) {
    e.preventDefault();
    void runInHouseLlmQuery(llmPrompt);
  }

  const verdictColor =
    latestDeliberation.finalDecision === 'CONSCIENCE_VETO'
      ? 'text-amber-300'
      : latestDeliberation.finalDecision === 'HOLD_OBSERVE'
        ? 'text-[#edf4f7]'
        : 'text-[#4fd1b5]';

  return (
    <div className="space-y-6">
      {/* 1. Real-Time 7-Seat Cognitive Council Deliberation & Batten 4th-Pass Gate */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#1a2f40] pb-4">
          <div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-xs tabular-nums text-[#8ea6b5]">
              <span className="text-[#4fd1b5]">{cognitiveCouncil.engineId}</span>
              <span>·</span>
              <span>{cognitiveCouncil.externalApiDependency}</span>
              <span>·</span>
              <span>
                SHA-256 Chain {cognitiveCouncil.ledgerChainIntact ? 'VERIFIED' : 'FAULT'} (#
                {cognitiveCouncil.deliberationCount} · {cognitiveCouncil.ledgerHeadSha256.slice(0, 12)}…)
              </span>
            </div>
            <h2 className="mt-1 text-base font-semibold text-[#edf4f7]">
              01. Real-Time 7-Seat Cognitive Council Decision Logic &amp; Batten 4th-Pass Conscience Gate
            </h2>
            <p className="mt-0.5 text-xs text-[#8ea6b5]">
              Live syllogistic quorum across Historical Pattern Engrams, 5×5 Markov &amp; 9-Channel Bayesian Probability Matrices, 11-Civilization Wisdom, and HNC 8-Gear Transmission.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <span className="inline-flex items-center gap-1.5 font-mono text-xs font-semibold text-[#4fd1b5]">
              <ShieldCheck className="h-3.5 w-3.5" />
              100% In-House Reasoning
            </span>
            <button
              type="button"
              disabled={convening}
              onClick={() => void handleConveneNow()}
              className="inline-flex items-center gap-1.5 whitespace-nowrap shrink-0 rounded-md bg-[#e5be67] px-3.5 py-2 text-xs font-semibold text-[#061119] transition hover:bg-[#f0ce81] disabled:opacity-50"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${convening ? 'animate-spin' : ''}`} />
              {convening ? 'Convening Council...' : 'Convene Council Deliberation'}
            </button>
          </div>
        </div>

        {/* Council Summary Metrics Strip */}
        <div className="mt-4 grid grid-cols-2 gap-4 border-b border-[#142635] pb-4 sm:grid-cols-3 lg:grid-cols-6">
          <div>
            <div className="text-xs text-[#8ea6b5]">Council Verdict</div>
            <div className={`mt-1 font-mono text-sm font-semibold tabular-nums ${verdictColor}`}>
              {latestDeliberation.finalDecision}
            </div>
            <div className="mt-0.5 font-mono text-[11px] text-[#6f8a9c]">
              Block #{latestDeliberation.seq} · {latestDeliberation.trigger}
            </div>
          </div>

          <div>
            <div className="text-xs text-[#8ea6b5]">Quorum (Bull / Bear / Hold)</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-[#edf4f7]">
              {latestDeliberation.quorumBullScore.toFixed(2)} /{' '}
              {latestDeliberation.quorumBearScore.toFixed(2)} /{' '}
              {latestDeliberation.quorumHoldScore.toFixed(2)}
            </div>
            <div className="mt-0.5 font-mono text-[11px] text-[#6f8a9c]">
              Active vetoes: {latestDeliberation.vetoCount}
            </div>
          </div>

          <div>
            <div className="text-xs text-[#8ea6b5]">9-Ch Bayesian Posterior</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-[#4fd1b5]">
              {(probabilityMatrix.fusedPosterior[0] * 100).toFixed(1)} /{' '}
              {(probabilityMatrix.fusedPosterior[1] * 100).toFixed(1)} /{' '}
              {(probabilityMatrix.fusedPosterior[2] * 100).toFixed(1)}%
            </div>
            <div className="mt-0.5 font-mono text-[11px] text-[#6f8a9c]">
              P(↑ / = / ↓) · Σ={probabilityMatrix.posteriorSum.toFixed(3)}
            </div>
          </div>

          <div>
            <div className="text-xs text-[#8ea6b5]">Top 10D Pattern Match</div>
            <div className="mt-1 truncate font-mono text-sm font-semibold tabular-nums text-[#e5be67]">
              {(historicalPatterns.topMatch.cosineSimilarity * 100).toFixed(1)}% Cosine
            </div>
            <div className="mt-0.5 truncate font-mono text-[11px] text-[#6f8a9c]">
              {historicalPatterns.topMatch.patternId}
            </div>
          </div>

          <div>
            <div className="text-xs text-[#8ea6b5]">11-Civ Wisdom Consensus</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-[#4fd1b5]">
              {(wisdom.overallWisdomScore * 100).toFixed(1)}% ({wisdom.scoreAdjustmentPct >= 0 ? '+' : ''}
              {wisdom.scoreAdjustmentPct}%)
            </div>
            <div className="mt-0.5 truncate font-mono text-[11px] text-[#6f8a9c]">
              Lead: {wisdom.dominantCivilization}
            </div>
          </div>

          <div>
            <div className="text-xs text-[#8ea6b5]">Batten 4-Pass &amp; Kelly</div>
            <div className="mt-1 font-mono text-sm font-semibold tabular-nums text-[#edf4f7]">
              {probabilityMatrix.battenMatrix.fourPassLocked ? '4-PASS LOCKED' : 'GUARDED HOLD'}
            </div>
            <div className="mt-0.5 font-mono text-[11px] text-[#6f8a9c]">
              Kelly Mult: {latestDeliberation.kellyAuthorizedMultiplier.toFixed(3)}x ·{' '}
              {probabilityMatrix.imperialCosmic.phase}
            </div>
          </div>
        </div>

        {/* 7-Seat Council Vote & Syllogism Table */}
        <div className="mt-4 overflow-x-auto">
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                <th className="py-2 pr-3 font-medium">Council Seat &amp; Persona</th>
                <th className="whitespace-nowrap py-2 pr-3 text-right font-medium">Freq / Wt</th>
                <th className="py-2 pr-3 font-medium">Quantitative Telemetry Premise</th>
                <th className="py-2 pr-3 font-medium">Formal Syllogistic Rule Trace</th>
                <th className="whitespace-nowrap py-2 text-right font-medium">Seat Vote</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433]">
              {inspectedEntry.seatVotes.map((seat) => (
                <tr key={seat.seatId} className="hover:bg-[#0f202e]/50">
                  <td className="py-2.5 pr-3 align-top">
                    <div className="font-medium text-[#edf4f7]">{seat.seatTitle}</div>
                    <div className="font-mono text-[10px] text-[#6f8a9c]">{seat.repoPersona}</div>
                  </td>
                  <td className="whitespace-nowrap py-2.5 pr-3 text-right align-top font-mono tabular-nums text-[#c2d4df]">
                    <div>{seat.frequencyHz} Hz</div>
                    <div className="text-[10px] text-[#6f8a9c]">
                      w={(seat.weight * 100).toFixed(0)}% · c={(seat.confidence * 100).toFixed(0)}%
                    </div>
                  </td>
                  <td className="py-2.5 pr-3 align-top font-mono text-[11px] tabular-nums text-[#a9bfcd]">
                    {seat.quantitativePremise}
                  </td>
                  <td className="py-2.5 pr-3 align-top font-mono text-[11px] text-[#8ea6b5]">
                    {seat.syllogism}
                  </td>
                  <td className="whitespace-nowrap py-2.5 text-right align-top font-mono text-[11px] tabular-nums">
                    <span
                      className={
                        seat.vote === 'VETO_PROTECT'
                          ? 'font-semibold text-amber-300'
                          : seat.vote === 'APPROVE_LONG'
                            ? 'font-semibold text-[#4fd1b5]'
                            : seat.vote === 'APPROVE_SHORT'
                              ? 'font-semibold text-rose-300'
                              : 'text-[#e5be67]'
                      }
                    >
                      {seat.vote}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* 2. In-House Aureon LLM Reasoning Engine & SHA-256 Decision Ledger */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-7">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                02. In-House Aureon LLM Reasoning Pipeline (6-Stage Symbolic-Probabilistic Proof)
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Zero external cloud LLM dependency — every thought is deduced directly from live organism telemetry, probability matrices, and 11-civilization wisdom.
              </p>
            </div>
            <span className="font-mono text-xs tabular-nums text-[#e5be67]">
              Inspecting #{inspectedEntry.seq} · {inspectedEntry.voice} · {inspectedEntry.thoughtType}
            </span>
          </div>

          {/* Interactive In-House Aureon LLM Query Form */}
          <form onSubmit={handleFormSubmit} className="mt-4 space-y-2.5 border-b border-[#142635] pb-4">
            <div className="flex flex-col gap-2 sm:flex-row">
              <label className="sr-only" htmlFor="aureon-voice-select">
                Select Aureon Council Voice
              </label>
              <select
                id="aureon-voice-select"
                aria-label="Select Aureon Council Voice"
                value={selectedVoice}
                onChange={(e) => setSelectedVoice(e.target.value as AureonCouncilVoiceId)}
                className="rounded-md border border-[#22394c] bg-[#061119] px-2.5 py-2 text-xs text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
              >
                {VOICE_OPTIONS.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.label}
                  </option>
                ))}
              </select>

              <label className="sr-only" htmlFor="aureon-llm-input">
                In-House Aureon LLM reasoning prompt
              </label>
              <input
                id="aureon-llm-input"
                type="text"
                value={llmPrompt}
                onChange={(e) => setLlmPrompt(e.target.value)}
                placeholder="Ask In-House Aureon LLM to reason over patterns, matrices, wisdom, or vetoes..."
                className="min-w-0 flex-1 rounded-md border border-[#22394c] bg-[#061119] px-3 py-2 text-xs text-[#edf4f7] placeholder-[#6f8a9c] focus:border-[#4fd1b5] focus:outline-none"
              />

              <button
                type="submit"
                disabled={querying || !llmPrompt.trim()}
                className="inline-flex items-center justify-center gap-1.5 whitespace-nowrap shrink-0 rounded-md bg-[#e5be67] px-3.5 py-2 text-xs font-semibold text-[#061119] transition hover:bg-[#f0ce81] disabled:opacity-50"
              >
                <Send className="h-3.5 w-3.5" />
                {querying ? 'Reasoning...' : 'Reason & Seal Ledger'}
              </button>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[11px] text-[#6f8a9c]">Direct reasoning probes:</span>
              {QUICK_PROBES.map((probe) => (
                <button
                  key={probe.label}
                  type="button"
                  disabled={querying}
                  onClick={() => {
                    setSelectedVoice(probe.voice);
                    void runInHouseLlmQuery(probe.prompt, probe.voice);
                  }}
                  className="whitespace-nowrap shrink-0 rounded border border-[#203749] bg-[#061119] px-2.5 py-1 text-[11px] font-medium text-[#c2d4df] transition hover:border-[#4fd1b5] hover:text-[#edf4f7] disabled:opacity-50"
                >
                  {probe.label}
                </button>
              ))}
            </div>

            {errorMsg && (
              <div role="alert" className="text-xs text-amber-300">
                {errorMsg}
              </div>
            )}
          </form>

          {/* Synthesized Ledgered Thought Output */}
          <div className="mt-4 border-b border-[#142635] pb-4">
            <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] tabular-nums text-[#8ea6b5]">
              <span>
                Ledger Receipt: <span className="text-[#4fd1b5]">{inspectedEntry.entrySha256.slice(0, 20)}…</span>
              </span>
              <span>
                Prev: {inspectedEntry.prevHash.slice(0, 16)}… · {new Date(inspectedEntry.timestamp).toLocaleTimeString('en-GB', { hour12: false })}
              </span>
            </div>
            {inspectedEntry.queryPrompt && (
              <div className="mt-1.5 font-mono text-xs text-[#e5be67]">
                Operator Query: “{inspectedEntry.queryPrompt}”
              </div>
            )}
            <p className="mt-2 text-xs leading-relaxed text-[#edf4f7]">
              {inspectedEntry.synthesizedThought}
            </p>
          </div>

          {/* 6-Stage Causal Reasoning Trace */}
          <div className="mt-3 divide-y divide-[#132433] text-xs">
            {inspectedEntry.reasoningSteps.map((step) => (
              <div key={step.stepNumber} className="py-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px]">
                  <span className="font-semibold text-[#e5be67]">
                    {step.stepNumber}. {step.stage}
                  </span>
                  <span className="text-[#6f8a9c]">{step.moduleRef}</span>
                </div>
                <div className="mt-1 font-mono text-[11px] tabular-nums text-[#a9bfcd]">
                  Premise: {step.inputEvidence}
                </div>
                <div className="mt-0.5 text-[11px] text-[#8ea6b5]">
                  Inference: {step.logicalInference}
                </div>
                <div className="mt-0.5 font-mono text-[11px] text-[#4fd1b5]">
                  → {step.outputConclusion}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Append-Only SHA-256 Council & Thought Ledger */}
        <div className="flex flex-col rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                Append-Only SHA-256 Council &amp; Thought Ledger
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Select any hash-chained block to inspect its 7-seat votes and 6-step Aureon LLM proof
              </p>
            </div>
            <span className="inline-flex items-center gap-1 font-mono text-xs tabular-nums text-[#4fd1b5]">
              <CheckCircle2 className="h-3.5 w-3.5" />
              {ledger.length} Sealed
            </span>
          </div>

          <div className="mt-3 max-h-[540px] flex-1 divide-y divide-[#132433] overflow-y-auto pr-1">
            {ledger.map((item) => {
              const selected = item.ledgerId === inspectedEntry.ledgerId;
              return (
                <button
                  key={item.ledgerId}
                  type="button"
                  onClick={() => setSelectedLedgerId(item.ledgerId)}
                  className={`block w-full px-3 py-3 text-left text-xs transition ${
                    selected ? 'bg-[#102332]' : 'hover:bg-[#0d1d2a]'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] tabular-nums">
                    <span className="font-semibold text-[#e5be67]">
                      #{item.seq} · {item.trigger} · {item.voice}
                    </span>
                    <span
                      className={
                        item.finalDecision === 'CONSCIENCE_VETO'
                          ? 'text-amber-300'
                          : item.finalDecision === 'HOLD_OBSERVE'
                            ? 'text-[#c2d4df]'
                            : 'text-[#4fd1b5]'
                      }
                    >
                      {item.finalDecision}
                    </span>
                  </div>
                  <div className="mt-1 truncate font-mono text-[10px] tabular-nums text-[#6f8a9c]">
                    SHA-256 {item.entrySha256.slice(0, 22)}… ← {item.prevHash.slice(0, 12)}…
                  </div>
                  <div className="mt-1 font-mono text-[11px] tabular-nums text-[#8ea6b5]">
                    {item.matchedPatternId} ({(item.matchedPatternSimilarity * 100).toFixed(0)}%) · P*{' '}
                    {(item.posteriorProbs[0] * 100).toFixed(0)}/
                    {(item.posteriorProbs[1] * 100).toFixed(0)}/
                    {(item.posteriorProbs[2] * 100).toFixed(0)}% · Wisdom{' '}
                    {(item.wisdomScore * 100).toFixed(0)}%
                  </div>
                  <p className="mt-1 line-clamp-2 text-[11px] leading-relaxed text-[#d7e5ec]">
                    {item.synthesizedThought}
                  </p>
                </button>
              );
            })}
          </div>
        </div>
      </section>

      {/* 3. Probability Metrics & Matrices (5x5 Stochastic Markov + 9-Channel Bayesian Log-Odds Fusion) */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                03. 5×5 Row-Stochastic Regime Markov Matrix (P_ij)
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Online Dirichlet-updated regime transitions · Active:{' '}
                <span className="font-mono text-[#e5be67]">{probabilityMatrix.markov.currentRegime}</span>
              </p>
            </div>
            <span className="font-mono text-xs tabular-nums text-[#4fd1b5]">
              H={probabilityMatrix.markov.matrixEntropyBits.toFixed(3)}b · Transitions={probabilityMatrix.markov.observedTransitionsCount}
            </span>
          </div>

          <div className="mt-4 overflow-x-auto">
            <table className="w-full border-collapse text-right font-mono text-[11px] tabular-nums">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2 pr-1.5 text-left font-medium">From \ To</th>
                  {probabilityMatrix.markov.states.map((st) => (
                    <th key={st} title={st} className="px-1 py-2 font-medium">
                      {REGIME_SHORT_LABELS[st]}
                    </th>
                  ))}
                  <th className="py-2 pl-1.5 font-medium text-[#e5be67]">Σ Row</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {probabilityMatrix.markov.transitionMatrix.map((row, rIdx) => {
                  const stateName = probabilityMatrix.markov.states[rIdx];
                  const isActiveRow = rIdx === probabilityMatrix.markov.currentRegimeIndex;
                  return (
                    <tr
                      key={stateName}
                      className={isActiveRow ? 'bg-[#112536] text-[#edf4f7]' : 'text-[#a9bfcd]'}
                    >
                      <td className="whitespace-nowrap py-2 pr-2 text-left font-medium">
                        <span className={isActiveRow ? 'text-[#e5be67]' : 'text-[#c2d4df]'}>
                          {REGIME_SHORT_LABELS[stateName]}
                        </span>
                      </td>
                      {row.map((val, cIdx) => (
                        <td
                          key={`${stateName}-${cIdx}`}
                          className={`px-1.5 py-2 ${
                            isActiveRow && val === probabilityMatrix.markov.nextRegimeProbability
                              ? 'font-semibold text-[#4fd1b5]'
                              : ''
                          }`}
                        >
                          {val.toFixed(3)}
                        </td>
                      ))}
                      <td className="py-2 pl-2 font-semibold text-[#4fd1b5]">
                        {probabilityMatrix.markov.rowSums[rIdx].toFixed(3)}
                      </td>
                    </tr>
                  );
                })}
                <tr className="border-t border-[#1a2f40] text-[#8ea6b5]">
                  <td className="py-2 pr-2 text-left font-medium text-[#e5be67]">Stationary π*</td>
                  {probabilityMatrix.markov.stationaryDistribution.map((val, idx) => (
                    <td key={`pi-${idx}`} className="px-1.5 py-2 text-[#edf4f7]">
                      {val.toFixed(3)}
                    </td>
                  ))}
                  <td className="py-2 pl-2 text-[#4fd1b5]">1.000</td>
                </tr>
              </tbody>
            </table>
          </div>

          {/* 10-World Internal Multiverse & Imperial Cosmic Phase */}
          <div className="mt-4 border-t border-[#142635] pt-3 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] tabular-nums">
              <span className="text-[#c2d4df]">
                10-World Multiverse:{' '}
                <span className="text-[#4fd1b5]">
                  {probabilityMatrix.multiverse10Worlds.consensusBias}
                </span>{' '}
                ({Math.round(probabilityMatrix.multiverse10Worlds.agreementRatio * 10)}/10 worlds · Lead:{' '}
                {probabilityMatrix.multiverse10Worlds.dominantWorld})
              </span>
              <span className="text-[#e5be67]">
                Cosmic: {probabilityMatrix.imperialCosmic.phase} (E={probabilityMatrix.imperialCosmic.imperialYieldNorm.toFixed(3)} ·{' '}
                {probabilityMatrix.imperialCosmic.positionModifier.toFixed(2)}x)
              </span>
            </div>
            <div className="mt-2 grid grid-cols-5 gap-1.5 font-mono text-[10px] tabular-nums">
              {probabilityMatrix.multiverse10Worlds.worlds.map((w) => (
                <div
                  key={w.world}
                  className="rounded border border-[#172b3b] bg-[#061119] px-2 py-1.5 text-center"
                >
                  <div className="truncate text-[#8ea6b5]">{w.world}</div>
                  <div
                    className={
                      w.bias === 'BULLISH'
                        ? 'text-[#4fd1b5]'
                        : w.bias === 'BEARISH'
                          ? 'text-rose-300'
                          : 'text-[#e5be67]'
                    }
                  >
                    {w.bias.slice(0, 4)} {(w.conviction * 100).toFixed(0)}%
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* 9-Channel Bayesian Log-Odds Probability Fusion Matrix */}
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                9-Channel Bayesian Log-Odds Probability Fusion Matrix
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Reliability-weighted product of experts feeding Queen Neuron V2 inputs7D[0]
              </p>
            </div>
            <span className="font-mono text-xs tabular-nums text-[#8ea6b5]">
              H={probabilityMatrix.shannonEntropyBits.toFixed(3)}/{probabilityMatrix.maxEntropyBits.toFixed(3)}b · KL={probabilityMatrix.klDivergenceVsUniform.toFixed(4)}
            </span>
          </div>

          <div className="mt-4 overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-2 pr-2 font-medium">Probability Channel</th>
                  <th className="py-2 pr-2 text-right font-medium">Wt</th>
                  <th className="py-2 pr-2 text-right font-medium">P(↑)</th>
                  <th className="py-2 pr-2 text-right font-medium">P(=)</th>
                  <th className="py-2 pr-2 text-right font-medium">P(↓)</th>
                  <th className="py-2 text-right font-medium">LogOdds</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433] font-mono text-[11px] tabular-nums">
                {probabilityMatrix.channels.map((ch) => (
                  <tr key={ch.id} className="hover:bg-[#0f202e]/50">
                    <td className="py-2 pr-2 font-sans">
                      <div className="font-medium text-[#edf4f7]">{ch.name}</div>
                      <div className="font-mono text-[10px] text-[#6f8a9c]">{ch.sourceSubsystem}</div>
                    </td>
                    <td className="py-2 pr-2 text-right text-[#c2d4df]">
                      {(ch.weight * 100).toFixed(1)}%
                    </td>
                    <td className="py-2 pr-2 text-right text-[#4fd1b5]">
                      {(ch.pUp * 100).toFixed(1)}%
                    </td>
                    <td className="py-2 pr-2 text-right text-[#8ea6b5]">
                      {(ch.pFlat * 100).toFixed(1)}%
                    </td>
                    <td className="py-2 pr-2 text-right text-rose-300">
                      {(ch.pDown * 100).toFixed(1)}%
                    </td>
                    <td
                      className={`py-2 text-right ${
                        ch.signedLogOdds >= 0 ? 'text-[#4fd1b5]' : 'text-rose-300'
                      }`}
                    >
                      {ch.signedLogOdds >= 0 ? '+' : ''}
                      {ch.signedLogOdds.toFixed(3)}
                    </td>
                  </tr>
                ))}
                <tr className="border-t border-[#1a2f40] bg-[#0e202e] font-semibold text-[#edf4f7]">
                  <td className="py-2.5 pr-2 font-sans text-xs text-[#e5be67]">
                    Fused Joint Posterior P*(↑ / = / ↓)
                  </td>
                  <td className="py-2.5 pr-2 text-right">100%</td>
                  <td className="py-2.5 pr-2 text-right text-[#4fd1b5]">
                    {(probabilityMatrix.fusedPosterior[0] * 100).toFixed(2)}%
                  </td>
                  <td className="py-2.5 pr-2 text-right text-[#edf4f7]">
                    {(probabilityMatrix.fusedPosterior[1] * 100).toFixed(2)}%
                  </td>
                  <td className="py-2.5 pr-2 text-right text-rose-300">
                    {(probabilityMatrix.fusedPosterior[2] * 100).toFixed(2)}%
                  </td>
                  <td className="py-2.5 text-right text-[#e5be67]">
                    Σ={probabilityMatrix.posteriorSum.toFixed(3)}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* 4. Historical Pattern Recognition (10D State Vector + Repo Archetypes & Live Engrams) + Multi-Layer Wisdom Engine */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                04. Historical Pattern Recognition &amp; Episodic Engram Memory
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                10D live telemetry cosine similarity against Kp-2025 Vote-7 benchmarks &amp; live +20s graded engrams
              </p>
            </div>
            <span className="font-mono text-xs tabular-nums text-[#4fd1b5]">
              Engrams {historicalPatterns.liveEngramsStored} ({historicalPatterns.liveEngramsGraded} graded) · Mirrors {(historicalPatterns.memoryCoherenceMirrors * 100).toFixed(1)}%
            </span>
          </div>

          {/* 10D Live Normalized State Vector */}
          <div className="mt-3 grid grid-cols-2 gap-2 border-b border-[#142635] pb-4 sm:grid-cols-5 xl:grid-cols-2 2xl:grid-cols-5">
            {historicalPatterns.featureVector10D.map((feat) => (
              <div
                key={feat.key}
                className="flex items-center justify-between gap-2 rounded border border-[#172b3b] bg-[#061119] px-2.5 py-1.5 font-mono text-[10px] tabular-nums 2xl:block"
              >
                <div className="min-w-0">
                  <div className="truncate text-[#8ea6b5]" title={feat.label}>
                    {feat.label}
                  </div>
                  <div className="truncate text-[#6f8a9c]">{feat.rawReadout}</div>
                </div>
                <div className="shrink-0 text-xs font-semibold text-[#edf4f7] 2xl:mt-0.5">
                  {feat.value >= 0 ? '+' : ''}
                  {feat.value.toFixed(3)}
                </div>
              </div>
            ))}
          </div>

          {/* Top 6 Matched Historical Regimes & Live Session Engrams */}
          <div className="mt-3 divide-y divide-[#132433] text-xs">
            {historicalPatterns.matches.map((m, idx) => (
              <div key={m.patternId} className="py-2.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-medium text-[#edf4f7]">
                    <span className="font-mono text-[#e5be67]">0{idx + 1}.</span> {m.name}
                  </div>
                  <div className="font-mono text-[11px] tabular-nums">
                    <span className="font-semibold text-[#4fd1b5]">
                      {(m.cosineSimilarity * 100).toFixed(1)}% cos
                    </span>
                    <span className="text-[#536c7d]"> · </span>
                    <span className="text-[#c2d4df]">{m.outcomeBias}</span>
                  </div>
                </div>
                <div className="mt-0.5 flex flex-wrap items-center justify-between gap-2 font-mono text-[10px] tabular-nums text-[#8ea6b5]">
                  <span>
                    {m.patternId} · Win {(m.historicalWinRate * 100).toFixed(1)}% · E[Δ]={m.expectedMoveBps >= 0 ? '+' : ''}
                    {m.expectedMoveBps} bps ({m.horizonLabel})
                  </span>
                  <span className="text-[#6f8a9c]">n={m.sampleSupport}</span>
                </div>
                <div className="mt-0.5 text-[11px] text-[#6f8a9c]">
                  Closest telemetry anchors: {m.matchedFeatures.join(' · ')}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Multi-Layer Wisdom Systems, 6 Subsystem Layers & 11 Civilizations */}
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-[#1a2f40] pb-3">
            <div>
              <h2 className="text-base font-semibold text-[#edf4f7]">
                05. Multi-Layer Wisdom Engine (6 Layers · 7 Miner Organs · 11 Civilizations)
              </h2>
              <p className="mt-0.5 text-xs text-[#8ea6b5]">
                Actively feeding Queen Neuron V2 inputs7D[1] &amp; Council Elder seat
              </p>
            </div>
            <span className="font-mono text-xs tabular-nums text-[#e5be67]">
              Aggregate {(wisdom.overallWisdomScore * 100).toFixed(1)}% · Modifier{' '}
              {wisdom.scoreAdjustmentPct >= 0 ? '+' : ''}
              {wisdom.scoreAdjustmentPct}%
            </span>
          </div>

          {/* 6 Wisdom Subsystem Layers */}
          <div className="mt-3 grid grid-cols-1 gap-2 border-b border-[#142635] pb-4 sm:grid-cols-2">
            {wisdom.layers.map((layer) => (
              <div
                key={layer.layerId}
                className="rounded border border-[#172b3b] bg-[#061119] p-2.5 text-xs"
              >
                <div className="flex items-center justify-between font-mono text-[10px] tabular-nums">
                  <span className="text-[#e5be67]">
                    {layer.layerId} · {layer.frequencyHz} Hz
                  </span>
                  <span className="text-[#4fd1b5]">{(layer.score * 100).toFixed(1)}%</span>
                </div>
                <div className="mt-0.5 font-medium text-[#edf4f7]">{layer.name}</div>
                <div className="mt-0.5 font-mono text-[10px] text-[#8ea6b5]">{layer.activeAxiom}</div>
              </div>
            ))}
          </div>

          {/* 11 Civilizational Wisdom Matrix */}
          <div className="mt-3 max-h-[340px] overflow-y-auto pr-1">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                  <th className="py-1.5 pr-2 font-medium">Civilization &amp; Domain</th>
                  <th className="py-1.5 pr-2 font-medium">Live Telemetry Anchor</th>
                  <th className="whitespace-nowrap py-1.5 text-right font-medium">Score / Mod</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#132433]">
                {wisdom.civilizations.map((civ) => (
                  <tr key={civ.civilization} className="hover:bg-[#0f202e]/50">
                    <td className="py-2 pr-2 align-top">
                      <div className="font-medium text-[#edf4f7]">{civ.civilization}</div>
                      <div className="text-[11px] text-[#6f8a9c]">{civ.activePattern}</div>
                    </td>
                    <td className="py-2 pr-2 align-top font-mono text-[10px] tabular-nums text-[#a9bfcd]">
                      {civ.telemetryAnchor}
                    </td>
                    <td className="whitespace-nowrap py-2 text-right align-top font-mono text-[11px] tabular-nums">
                      <div className="text-[#4fd1b5]">{(civ.score * 100).toFixed(1)}%</div>
                      <div className="text-[10px] text-[#e5be67]">
                        {civ.influenceDeltaPct >= 0 ? '+' : ''}
                        {civ.influenceDeltaPct}%
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
}
