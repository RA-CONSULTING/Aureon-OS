import { useState } from "react";
import { GUARDED_MUTATIONS } from "../bridgeConfig";
import {
  FailClosedState,
  GlassPanel,
  HashPill,
  MetricTile,
  TwoStepArmControl,
  fmtNum,
  shortSha,
} from "../BridgePrimitives";
import { OrbitalObservatory3D } from "../OrbitalObservatory3D";

const EEG_BANDS = [
  { key: "delta_anchor", fallback: "delta", label: "Delta", color: "#60a5fa" },
  { key: "theta_deliberation", fallback: "theta", label: "Theta", color: "#a78bfa" },
  { key: "alpha_inhibition", fallback: "alpha", label: "Alpha", color: "#4fd1b5" },
  { key: "beta_motor_hold", fallback: "beta", label: "Beta", color: "#e5be67" },
  { key: "gamma_binding", fallback: "gamma", label: "Gamma", color: "#f472b6" },
];

export function Station02Cognition({ workspace, telemetry, onOpenAudit, hideInlineObservatory = false }) {
  const { ledger, organism, fullCoverage, sseEeg, mcpState, executeGuardedAction } = telemetry;
  const [councilPrompt, setCouncilPrompt] = useState("Assess planetary coherence and HNC Gate G5 posture.");

  // Workspace 04: Neural & Brainwaves (Silicon EEG SSE + 64-Neuron + Genome p53 + :8790 Wave Relay)
  if (workspace === "04") {
    const eegState = ledger.f_eeg_state?.data ?? organism?.siliconElectrophysiology ?? null;
    const eegVerify = ledger.f_eeg_verify?.data ?? null;
    const neuralState = ledger.f_neural_state?.data ?? organism?.neuralCognition ?? null;
    const genomeState = ledger.f_genome_state?.data ?? organism?.siliconGenome ?? null;
    const genomeVerify = ledger.f_genome_verify?.data ?? null;
    const waveRelay = ledger.o_wave_relay?.data ?? null;

    const frames =
      sseEeg.frames.length > 0
        ? sseEeg.frames
        : Array.isArray(eegState?.recentFrames)
          ? eegState.recentFrames
          : eegState?.latestFrame
            ? [eegState.latestFrame]
            : [];

    const latestFrame = frames.length > 0 ? frames[frames.length - 1] : null;
    const W = 440;
    const H = 148;

    return (
      <div className="grid h-full min-h-0 grid-cols-1 gap-2.5 lg:grid-cols-12">
        {/* 5-Band Silicon EEG Oscilloscope (ONLY real SSE frames) */}
        <GlassPanel
          title="04 · Silicon EEG 5-Band Oscilloscope (Live SSE)"
          subtitle="Real frames from /api/eeg/stream — zero synthetic waveforms"
          port="SSE"
          path="/api/eeg/stream"
          status={sseEeg.connected ? "live" : "offline"}
          accent="mint"
          className="lg:col-span-6"
          rightSlot={
            <TwoStepArmControl
              compact
              label="Bait Test"
              confirmLabel="RUN BAIT"
              onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.eegBaitTest)}
            />
          }
        >
          {frames.length === 0 ? (
            <FailClosedState title="AWAITING SILICON EEG SSE FRAMES" source=":3000 /api/eeg/stream" />
          ) : (
            <div className="space-y-2">
              <svg viewBox={`0 0 ${W} ${H}`} className="h-[155px] w-full rounded-lg border border-[#1a3548] bg-[#030b12]">
                {[0.25, 0.5, 0.75].map((yFrac) => (
                  <line
                    key={yFrac}
                    x1={8}
                    y1={yFrac * H}
                    x2={W - 8}
                    y2={yFrac * H}
                    stroke="rgba(148,163,184,0.12)"
                    strokeDasharray="3 3"
                  />
                ))}
                {EEG_BANDS.map((band) => {
                  if (frames.length < 2) return null;
                  const pts = frames
                    .map((fr, idx) => {
                      const raw = fr[band.key] ?? fr[band.fallback];
                      const val = typeof raw === "number" && Number.isFinite(raw) ? Math.max(0, Math.min(1, raw)) : 0;
                      const x = 10 + (idx / Math.max(1, frames.length - 1)) * (W - 20);
                      const y = H - 12 - val * (H - 24);
                      return `${x.toFixed(1)},${y.toFixed(1)}`;
                    })
                    .join(" ");
                  return <polyline key={band.key} points={pts} fill="none" stroke={band.color} strokeWidth="1.6" />;
                })}
                <text x="10" y="13" fill="#8ea6b5" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                  LIVE FRAMES: {frames.length} · SSE COUNT: {sseEeg.count} · KURAMOTO R={fmtNum(latestFrame?.kuramoto_coherence_r, 4)}
                </text>
              </svg>

              <div className="grid grid-cols-5 gap-1.5">
                {EEG_BANDS.map((b) => {
                  const val = latestFrame ? latestFrame[b.key] ?? latestFrame[b.fallback] : null;
                  return (
                    <div key={b.key} className="rounded-lg border border-[#1b364a] bg-[#05111b]/85 p-1.5 font-mono text-[9.5px]">
                      <div className="flex items-center gap-1 text-[#8ea6b5]">
                        <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: b.color }} />
                        <span>{b.label}</span>
                      </div>
                      <div className="mt-0.5 font-bold tabular-nums text-[#edf4f7]">{fmtNum(val, 3)}</div>
                    </div>
                  );
                })}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                <HashPill
                  label="EEG SHA-256 Chain"
                  hash={eegVerify?.latestHash || eegVerify?.headHash || latestFrame?.frameHash}
                  valid={eegVerify?.chainIntact}
                  onInspect={onOpenAudit}
                />
                <span className="font-mono text-[9.5px] text-[#8ea6b5]">
                  Chain len: {eegVerify?.chainLength ?? eegState?.chainLength ?? "—"}
                </span>
              </div>
            </div>
          )}
        </GlassPanel>

        {/* 64-Neuron Deep Cortical Stack & Silicon Genome p53 Merkle */}
        <GlassPanel
          title="64-Neuron Cortical Stack & Genome p53 Merkle"
          subtitle="Deep intelligence layers, Hebbian mycelium & karyotype proof"
          port="3000"
          path="/api/neural/state"
          status={ledger.f_neural_state?.status}
          accent="gold"
          className="lg:col-span-3"
          rightSlot={
            <TwoStepArmControl
              compact
              label="Dream"
              confirmLabel="RUN"
              onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.neuralDreamCycle)}
            />
          }
        >
          {!neuralState && !genomeState ? (
            <FailClosedState title="NEURAL / GENOME OFFLINE" source=":3000 /api/neural/state & /api/genome/state" />
          ) : (
            <div className="space-y-2">
              <MetricTile
                label="Deep Cortical Stack"
                value={`${neuralState?.deepIntelligence?.activeNeurons ?? "—"}/${neuralState?.deepIntelligence?.totalNeurons ?? 64} Neurons`}
                sub={`MSE ${fmtNum(neuralState?.deepIntelligence?.currentLossMse, 4)} · Dream #${neuralState?.deepIntelligence?.dreamCyclesCompleted ?? "—"}`}
                accent="gold"
              />
              <MetricTile
                label="Dominant Brainwave"
                value={`${neuralState?.brainwaves?.dominantBand || "—"} · ${fmtNum(neuralState?.brainwaves?.dominantFrequencyHz, 2, " Hz")}`}
                sub={`PLV ${fmtNum(neuralState?.brainwaves?.globalPhaseLockingPlv, 3)} · PAC ${fmtNum(neuralState?.brainwaves?.thetaGammaCouplingPac, 3)}`}
                accent="mint"
              />
              <MetricTile
                label="Silicon Genome p53"
                value={genomeVerify?.immuneStatus || genomeState?.latestPacket?.immune_status || "—"}
                sub={`Methylation ${fmtNum(genomeState?.meanGenomeMethylation, 3)} · Chain ${genomeVerify?.chainIntact ? "VERIFIED" : "—"}`}
                accent="cyan"
              />
              <div className="flex flex-wrap items-center gap-1.5 pt-1">
                <HashPill
                  label="Merkle Root"
                  hash={genomeVerify?.karyotypeMerkleRoot}
                  valid={genomeVerify?.chainIntact}
                  onInspect={onOpenAudit}
                />
                <TwoStepArmControl
                  compact
                  label="Falsify"
                  confirmLabel="TEST"
                  onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.genomeFalsifyTest)}
                />
              </div>
            </div>
          )}
        </GlassPanel>

        {/* :8790 Wave Relay & Swarm */}
        <GlassPanel
          title="Operator Wave Relay & Swarm"
          subtitle="Live :8790 wave-relay & wave-swarm telemetry"
          port="8790"
          path="/api/wave-relay"
          status={ledger.o_wave_relay?.status}
          accent="cyan"
          className="lg:col-span-3"
        >
          {!waveRelay ? (
            <FailClosedState title="WAVE RELAY OFFLINE" source=":8790 /api/wave-relay" />
          ) : (
            <pre className="whitespace-pre-wrap break-all rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px] text-[#9cb4c3]">
              {JSON.stringify(waveRelay, null, 2).slice(0, 2200)}
            </pre>
          )}
        </GlassPanel>
      </div>
    );
  }

  // Workspace 05: Organism Pulse (Organism SSE, Tandem Cognitive Nexus, Metacognition Cal, :8790 pulse/soul/affect)
  if (workspace === "05") {
    const tandem = fullCoverage?.tandem_cognitive_nexus ?? null;
    const metaCal = fullCoverage?.metacognition_calibration ?? null;
    const opPulse = ledger.o_pulse?.data ?? null;
    const opSoul = ledger.o_soul?.data ?? null;
    const opAffect = ledger.o_affect?.data ?? null;

    return (
      <div className="grid h-full min-h-0 grid-cols-1 gap-2.5 lg:grid-cols-12">
        {/* Tandem Cognitive Nexus (28 Organs / 4 Tiers / 18 Field Producers) */}
        <GlassPanel
          title="05 · Unified Tandem Cognitive Nexus (4 Tiers · 28 Organs)"
          subtitle="Live synchronized cross-tier coherence & HNC field producer coverage"
          port="3000"
          path="state/aureon_tandem_cognitive_nexus.json"
          status={tandem ? "live" : "offline"}
          accent="mint"
          className="lg:col-span-6"
        >
          {!tandem ? (
            <FailClosedState title="TANDEM NEXUS STANDBY" source="state/aureon_tandem_cognitive_nexus.json" />
          ) : (
            <div className="space-y-2">
              <div className="grid grid-cols-4 gap-1.5">
                <MetricTile label="Active Organs" value={`${tandem.active_organs_count ?? 0}/${tandem.total_organs_evaluated ?? 28}`} sub={`${tandem.active_tiers_count ?? 4}/4 tiers`} accent="mint" />
                <MetricTile label="Kuramoto R" value={fmtNum(tandem.kuramoto_r, 4)} sub={`Disp ${fmtNum(tandem.phase_dispersion_rad, 3, " rad")}`} accent="gold" />
                <MetricTile label="Tandem Γ" value={fmtNum(tandem.tandem_coherence, 4)} sub={`Mean ${fmtNum(tandem.mean_organ_coherence, 3)}`} accent="cyan" />
                <MetricTile
                  label="HNC Producers"
                  value={`${tandem.field_producers?.live_count ?? 0}/${tandem.field_producers?.intended_count ?? 18}`}
                  sub={`Dark: ${(tandem.field_producers?.dark_sources || []).join(", ") || "none"}`}
                  accent="mint"
                />
              </div>

              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                {Object.entries(tandem.tiers || {}).map(([tierKey, organs]) => (
                  <div key={tierKey} className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px]">
                    <div className="mb-1 flex justify-between border-b border-[#142b3c] pb-1">
                      <span className="font-semibold text-[#e5be67]">{tierKey.replace(/_/g, " ")}</span>
                      <span className="tabular-nums text-[#4fd1b5]">{fmtNum(tandem.tier_coherences?.[tierKey], 3)}</span>
                    </div>
                    <div className="space-y-0.5">
                      {Object.entries(organs).map(([ok, ov]) => {
                        const c = tandem.organ_coherences?.[ok];
                        return (
                          <div key={ok} className="flex items-center justify-between gap-2">
                            <span className={ov?.available ? "truncate text-[#dbe9f0]" : "truncate text-[#5c7688]"}>{ok.replace(/_/g, " ")}</span>
                            <span className={ov?.available ? "tabular-nums text-[#4fd1b5]" : "text-amber-300"}>
                              {typeof c === "number" ? c.toFixed(3) : ov?.available ? "LIVE" : "IDLE"}
                            </span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </GlassPanel>

        {/* Metacognition Calibration (Seer / Lyra / Quadrumvirate) + Organism SSE */}
        <GlassPanel
          title="Organism SSE & Metacognition Calibration"
          subtitle="Seer, Lyra, Quadrumvirate & 1s live organism heartbeat"
          port="SSE"
          path="/api/organism/stream"
          status={organism ? "live" : "offline"}
          accent="gold"
          className="lg:col-span-3"
        >
          <div className="space-y-2">
            <MetricTile label="Organism Heartbeat" value={organism ? `Cycle #${organism.cycle}` : "—"} sub={organism ? `Γ ${fmtNum(organism.brain?.coherence, 4)} · Λ ${fmtNum(organism.brain?.lambda, 4)}` : "Awaiting SSE"} accent="gold" />
            {!metaCal ? (
              <FailClosedState title="METACOGNITION STANDBY" source="state/aureon_metacognition_state.json" />
            ) : (
              <>
                <MetricTile label="Quadrumvirate" value={metaCal.quadrumvirate?.active_controller || "—"} sub={`${metaCal.quadrumvirate?.consensus_action || "—"} · Align ${fmtNum(metaCal.quadrumvirate?.alignment_score, 3)}`} accent="mint" />
                <MetricTile label="Seer Vision" value={metaCal.seer?.grade || "—"} sub={`Rune ${metaCal.seer?.dominant_rune || "—"} · ${metaCal.seer?.action || "—"} · Γ ${fmtNum(metaCal.seer?.maeshowe_gamma, 3)}`} accent="cyan" />
                <MetricTile label="Lyra Resonance" value={metaCal.lyra?.grade || "—"} sub={`${fmtNum(metaCal.lyra?.emotional_frequency_hz, 1, "Hz")} · ${metaCal.lyra?.cymatics_pattern || "—"}`} accent="gold" />
                <MetricTile label="Queen 5-W Cycle" value={`#${metaCal.queen_metacognition_5w?.cycle ?? "—"} · ${metaCal.queen_metacognition_5w?.what_action || "—"}`} sub={`ψ ${fmtNum(metaCal.queen_metacognition_5w?.consciousness_psi, 3)} · Γ ${fmtNum(metaCal.queen_metacognition_5w?.coherence_gamma, 3)}`} />
              </>
            )}
          </div>
        </GlassPanel>

        {/* :8790 Pulse, Soul & Affect */}
        <GlassPanel
          title="Operator Pulse, Soul & Affect"
          subtitle="Live :8790 gateway vitals"
          port="8790"
          path="/api/pulse"
          status={ledger.o_pulse?.status}
          accent="cyan"
          className="lg:col-span-3"
        >
          {!opPulse && !opSoul && !opAffect ? (
            <FailClosedState title="OPERATOR VITALS OFFLINE" source=":8790 /api/pulse, /api/soul, /api/affect" />
          ) : (
            <div className="space-y-2 font-mono text-[9.5px]">
              <MetricTile
                label="Operator Pulse"
                value={
                  typeof opPulse?.status === "string"
                    ? opPulse.status
                    : opPulse?.status?.status || (opPulse?.ok ? "HEALTHY" : opPulse ? "LIVE" : "—")
                }
                sub={`${opPulse?.service || "aureon-operator"} · ${Array.isArray(opPulse?.providers) ? opPulse.providers.length : 0} providers`}
                accent="mint"
              />
              <MetricTile
                label="Soul Deliberation"
                value={opSoul?.stance || opSoul?.determination || opSoul?.mood || (opSoul ? "LIVE" : "—")}
                sub={
                  opSoul
                    ? `Agree ${fmtNum(opSoul.agreement, 2)} · Coh ${fmtNum(opSoul.self_coherence, 3)} · ${opSoul.mood || "—"}`
                    : "—"
                }
                accent="gold"
              />
              <MetricTile
                label="Affect Monitor"
                value={opAffect?.dominant_feeling || opAffect?.affect_phase || opAffect?.mood || (opAffect ? "LIVE" : "—")}
                sub={
                  opAffect
                    ? `Val ${fmtNum(opAffect.valence, 2)} · Arous ${fmtNum(opAffect.arousal, 2)} · Coh ${fmtNum(opAffect.self_coherence, 3)}`
                    : "—"
                }
                accent="cyan"
              />
            </div>
          )}
        </GlassPanel>
      </div>
    );
  }

  // Workspace 08: Queen & HNC Mind Council (7-Seat Council + SHA-256 Ledger + 2-Step Deliberate, Dr. Auris 7B Bridge, Queen 5W, MCP auris_nodes)
  const councilState = ledger.f_council_state?.data ?? organism?.cognitiveCouncil ?? null;
  const councilLedger = ledger.f_council_ledger?.data ?? null;
  const auris7b = fullCoverage?.dr_auris_7b_state ?? null;
  const throne = auris7b?.throne_state ?? null;
  const ckpt = auris7b?.aureon_7b_checkpoint ?? null;
  const tok = auris7b?.tokenizer_stream ?? null;
  const mcpNodes = mcpState?.aurisNodes ?? null;

  return (
    <div className="grid h-full min-h-0 grid-cols-1 gap-2.5 lg:grid-cols-12">
      {/* Col 1 (5 cols): Dr. Auris 7B Bridge */}
      <GlassPanel
        title="08 · Dr. Auris Throne ↔ Aureon 7B Grounded Bridge"
        subtitle="Checkpoint SHA-256, Throne Gate/Schumann/Kp, 9x Colony, 3-Gear & VoiceFilter"
        port="3000"
        path="state/aureon_dr_auris_7b_state.json"
        status={auris7b ? "live" : "offline"}
        accent="gold"
        className="lg:col-span-5"
      >
        {!auris7b ? (
          <FailClosedState title="DR. AURIS 7B STANDBY" source="state/aureon_dr_auris_7b_state.json" />
        ) : (
          <div className="space-y-2">
            <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
              <MetricTile
                label="Throne Gate"
                value={throne?.gate_open ? `OPEN · ${throne.advisory}` : `GATED · ${throne?.advisory || "—"}`}
                sub={`Schumann ${fmtNum(throne?.schumann_hz, 3, "Hz")}`}
                accent={throne?.gate_open ? "mint" : "amber"}
              />
              <MetricTile label="Throne Kp / Γ" value={`${fmtNum(throne?.kp_index, 2)} · ${fmtNum(throne?.coherence_gamma, 3)}`} sub={`Blessing ${fmtNum(throne?.earth_blessing, 3)}`} accent="gold" />
              <MetricTile label="Aureon 7B Vocab" value={`${ckpt?.vocab_size?.toLocaleString() ?? "—"} BPE`} sub={`${fmtNum(ckpt?.weight_size_gb, 2, " GiB")} · fallback=${String(auris7b.borrowed_model_fallback)}`} accent="cyan" />
              <MetricTile label="Inference Mode" value={auris7b.inference_status || "—"} sub={`Cited ${auris7b.cited_source_ids?.length ?? 0}/5 S1–S5`} />
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              <HashPill label="Weight SHA" hash={ckpt?.weight_sha256} valid={ckpt?.vocab_verified} onInspect={onOpenAudit} />
              <HashPill label="Token Stream" hash={tok?.token_ids_sha256} valid={Boolean(tok?.token_count)} onInspect={onOpenAudit} />
            </div>

            {/* 3-Gear Pipeline */}
            <div className="grid grid-cols-3 gap-1.5 font-mono text-[9.5px]">
              {(auris7b.organism_gears?.gears || []).map((g) => (
                <div key={g.name} className="rounded-lg border border-[#1a3448] bg-[#04101a]/85 p-1.5">
                  <div className="flex items-center justify-between">
                    <span className="font-bold uppercase text-[#edf4f7]">{g.name}</span>
                    <span className={g.engaged ? "text-[#4fd1b5]" : "text-amber-300"}>{g.engaged ? "ENGAGED" : "TURNED"}</span>
                  </div>
                  <div className="mt-0.5 truncate text-[9px] text-[#7390a3]">{g.coherence_verdict || g.consensus || g.blocker || "ready"}</div>
                </div>
              ))}
            </div>

            {/* 9x Colony & VoiceFilter Votes */}
            <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px]">
              <div className="mb-1 flex items-center justify-between text-[9px] text-[#e5be67]">
                <span>9-NODE AURIS COLONY · VOICE FILTER ({auris7b.voice_filter?.auris?.consensus || "—"})</span>
                <span className="text-[#8ea6b5]">Baton: {auris7b.colony?.baton_holder || "—"}</span>
              </div>
              <div className="grid grid-cols-3 gap-1">
                {(auris7b.voice_filter?.auris?.votes || []).map((v) => (
                  <div key={v.node} className="rounded border border-[#1b364a] bg-[#061420] px-1.5 py-1">
                    <div className="flex justify-between">
                      <span className="font-semibold text-[#edf4f7]">{v.node}</span>
                      <span className={v.verdict === "BUY" ? "text-[#4fd1b5]" : v.verdict === "STABILISE" ? "text-cyan-300" : "text-[#8ea6b5]"}>{v.verdict}</span>
                    </div>
                    <div className="truncate text-[8.5px] text-[#7390a3]" title={v.reasoning}>{v.reasoning}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </GlassPanel>

      {/* Col 2 (4 cols): 7-Seat Council + SHA-256 Ledger + 2-Step Deliberate */}
      <GlassPanel
        title="7-Seat Cognitive Council & SHA-256 Ledger"
        subtitle="2-step armed deliberation & verified chain receipts"
        port="3000"
        path="/api/council/state"
        status={ledger.f_council_state?.status}
        accent="mint"
        className="lg:col-span-4"
      >
        {!councilState ? (
          <FailClosedState title="COUNCIL OFFLINE" source=":3000 /api/council/state" />
        ) : (
          <div className="space-y-2">
            <div className="flex flex-col gap-1.5 rounded-lg border border-[#1c394e] bg-[#04101a]/85 p-2">
              <input
                type="text"
                value={councilPrompt}
                onChange={(e) => setCouncilPrompt(e.target.value)}
                aria-label="Council deliberation prompt"
                className="w-full rounded border border-[#24435a] bg-[#061420] px-2 py-1 font-mono text-[10px] text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
              />
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[9.5px] text-[#8ea6b5]">
                  Deliberations #{councilState.deliberationCount ?? "—"} · Chain {councilLedger?.chainIntact ? "OK" : "—"}
                </span>
                <TwoStepArmControl
                  compact
                  label="Deliberate"
                  confirmLabel="DISPATCH"
                  onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.councilDeliberate, { prompt: councilPrompt })}
                />
              </div>
            </div>

            <div className="space-y-1 font-mono text-[9.5px]">
              {(councilState.voices || councilState.seats || []).slice(0, 7).map((seat, i) => (
                <div key={seat.id || seat.name || i} className="flex items-center justify-between rounded border border-[#1a3448]/80 bg-[#05121d]/80 px-2 py-1">
                  <span className="font-semibold text-[#edf4f7]">{seat.name || seat.voice || seat.id}</span>
                  <span className="text-[#4fd1b5]">{seat.stance || seat.verdict || seat.role || "ACTIVE"}</span>
                </div>
              ))}
            </div>

            {Array.isArray(councilLedger?.entries) && councilLedger.entries.length > 0 && (
              <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9px] text-[#8ea6b5]">
                <div className="text-[#e5be67]">LATEST COUNCIL SHA-256 RECEIPT</div>
                <div className="mt-0.5 truncate text-cyan-300">
                  {shortSha(councilLedger.entries[councilLedger.entries.length - 1]?.entryHash || councilLedger.entries[councilLedger.entries.length - 1]?.hash, 14, 10)}
                </div>
              </div>
            )}
          </div>
        )}
      </GlassPanel>

      {/* Col 3 (3 cols): MCP :8077 auris_nodes */}
      <GlassPanel
        title="MCP :8077 Auris 9-Node Observatory"
        subtitle={
          hideInlineObservatory
            ? "Live JSON-RPC auris_nodes telemetry (rendered in persistent 3D deck)"
            : "Live JSON-RPC auris_nodes tool & 3D Auris ring"
        }
        port="8077"
        path="auris_nodes"
        status={ledger.mcp_auris_nodes?.status}
        accent="cyan"
        className="lg:col-span-3"
      >
        {!hideInlineObservatory ? (
          <OrbitalObservatory3D
            outerSolar={fullCoverage?.outer_solar_system_observatory}
            harmonics={fullCoverage?.solar_system_harmonic_synthesis}
            mcpAurisNodes={mcpNodes}
            auris7b={auris7b}
            organism={organism}
            defaultMode="AURIS"
          />
        ) : null}
        {mcpNodes ? (
          <div className="space-y-1.5 font-mono text-[9.5px]">
            <div className="rounded-lg border border-cyan-500/30 bg-cyan-950/20 p-2">
              <div className="font-semibold text-cyan-300">MCP auris_nodes LIVE</div>
              <div className="text-[#9cb4c3]">
                Nodes: {Object.keys(mcpNodes.nodes || {}).length} · Missing: {(mcpNodes.missing_nodes || []).length}
              </div>
            </div>
            {hideInlineObservatory && mcpNodes.nodes && (
              <div className="space-y-1">
                {Object.entries(mcpNodes.nodes).map(([name, info]) => (
                  <div
                    key={name}
                    className="flex items-center justify-between rounded border border-[#1a3448] bg-[#04101a]/80 px-2 py-1 text-[9px]"
                  >
                    <span className="font-semibold text-[#edf4f7]">{name}</span>
                    <span className="tabular-nums text-[#4fd1b5]">
                      {typeof info?.value === "number" ? info.value.toFixed(3) : info?.status || "—"}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        ) : hideInlineObservatory ? (
          <FailClosedState title="MCP AURIS STANDBY" source=":8077 auris_nodes" />
        ) : null}
      </GlassPanel>
    </div>
  );
}
