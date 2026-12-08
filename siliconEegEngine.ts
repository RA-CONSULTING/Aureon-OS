import crypto from 'node:crypto';
import type {
  ERPWaveformEvent,
  SiliconBaitTestReport,
  SiliconEEGFrame,
  SiliconElectrophysiologySnapshot,
  SiliconErpCode,
} from './src/types.ts';

function clamp(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}

function round4(v: number): number {
  return Number(v.toFixed(4));
}

function round6(v: number): number {
  return Number(v.toFixed(6));
}

function median(values: readonly number[]): number {
  if (values.length === 0) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 === 1 ? sorted[mid] : 0.5 * (sorted[mid - 1] + sorted[mid]);
}

function canonicalizeValue(val: unknown): unknown {
  if (Array.isArray(val)) {
    return val.map(canonicalizeValue);
  }
  if (val !== null && typeof val === 'object') {
    const src = val as Record<string, unknown>;
    const out: Record<string, unknown> = {};
    for (const key of Object.keys(src).sort()) {
      out[key] = canonicalizeValue(src[key]);
    }
    return out;
  }
  return val;
}

export function canonicalSiliconEegHash(
  bodyWithoutRecordHash: Omit<SiliconEEGFrame, 'record_sha256'>
): string {
  const canonicalJson = JSON.stringify(canonicalizeValue(bodyWithoutRecordHash));
  return crypto.createHash('sha256').update(canonicalJson, 'utf8').digest('hex');
}

/**
 * Verifies an ordered array (oldest -> newest or newest -> oldest) of SiliconEEGFrame records.
 */
export function verifySiliconEegChain(frames: readonly SiliconEEGFrame[]): {
  verified: boolean;
  checkedCount: number;
  headSha256: string;
  reason: string;
} {
  if (frames.length === 0) {
    return {
      verified: false,
      checkedCount: 0,
      headSha256: 'GENESIS',
      reason: 'Empty SiliconEEGFrame ledger',
    };
  }

  const ordered =
    frames.length >= 2 && frames[0].tick_index > frames[frames.length - 1].tick_index
      ? [...frames].reverse()
      : [...frames];

  for (let i = 0; i < ordered.length; i += 1) {
    const rec = ordered[i];
    if (i === 0) {
      if (rec.tick_index === 1 && rec.prev_record_sha256 !== 'GENESIS') {
        return {
          verified: false,
          checkedCount: i,
          headSha256: rec.record_sha256,
          reason: `Tick #1 expected prev_record_sha256=GENESIS, got ${rec.prev_record_sha256}`,
        };
      }
    } else {
      const prevRec = ordered[i - 1];
      if (rec.prev_record_sha256 !== prevRec.record_sha256) {
        return {
          verified: false,
          checkedCount: i,
          headSha256: rec.record_sha256,
          reason: `Broken prev_record_sha256 link at tick #${rec.tick_index}`,
        };
      }
    }

    const { record_sha256, ...body } = rec;
    const actualHash = canonicalSiliconEegHash(body);
    if (actualHash !== record_sha256) {
      return {
        verified: false,
        checkedCount: i,
        headSha256: record_sha256,
        reason: `Tampered record_sha256 at tick #${rec.tick_index}`,
      };
    }
  }

  const head = ordered[ordered.length - 1];
  return {
    verified: true,
    checkedCount: ordered.length,
    headSha256: head.record_sha256,
    reason: `VERIFIED ${ordered.length} hash-chained SiliconEEGFrame records (HEAD=${head.record_sha256.slice(0, 16)}…)`,
  };
}

export interface SiliconEegEmitParams {
  timestamp_utc?: number;
  macro_stress_s: number;
  diffusivity_mult: number;
  micro_20s_probs: [number, number, number];
  macro_4h_probs: [number, number, number];
  tkb_recall_load: number;
  energy_flux_div: number;
  synthetic_pressure_pi: number;
  filter_rejected: boolean;
  l1_zeroed_fraction: number;
  surge_window_rho: number;
  organ_phases_rad: number[];
  fee_hurdle_p_star?: number;
  climatological_bss?: number;
  matured_brier_loss?: number | null;
  climatological_brier_ref?: number;
  spgd_weight_delta_l2?: number;
  conscience_veto_reason?: string | null;
  mean_genome_methylation?: number | null;
  p53_checkpoint_passed?: boolean;
}

export interface SiliconEegBusCallbacks {
  onFrame?: (frame: SiliconEEGFrame) => void;
  onErp?: (
    erp: ERPWaveformEvent & {
      tick_index: number;
      timestamp_utc: number;
      record_sha256: string;
    }
  ) => void;
}

/**
 * Deterministic Silicon Electrophysiology & Oscillatory Cognition Emitter (1:1 parity with
 * `aureon/core/silicon_eeg_emitter.py` and `docs/architecture/SILICON_ELECTROPHYSIOLOGY.md`).
 */
export class SiliconEEGEmitterEngine {
  public static readonly ORGAN_NAME = 'silicon_eeg_emitter' as const;

  private governanceHold: boolean;
  private tickIndex = 0;
  private prevHash = 'GENESIS';

  private fluxHistory: number[] = [];
  private surpriseHistory: number[] = [];
  private intentProductHistory: number[] = [];
  private rejectWindow: number[] = [];

  private recentFrames: SiliconEEGFrame[] = [];
  private recentErps: Array<
    ERPWaveformEvent & {
      tick_index: number;
      timestamp_utc: number;
      record_sha256: string;
    }
  > = [];
  private erpCounts: Record<SiliconErpCode, number> = {
    P300_SURPRISE: 0,
    RP_READINESS_RAMP: 0,
    N200_CONSCIENCE_VETO: 0,
    ERN_SPGD_PLASTICITY: 0,
  };
  private lastBaitTestReport: SiliconBaitTestReport | null = null;
  private callbacks: SiliconEegBusCallbacks;
  private sseListeners = new Set<(frame: SiliconEEGFrame) => void>();

  constructor(options?: { governanceHold?: boolean; callbacks?: SiliconEegBusCallbacks }) {
    this.governanceHold =
      options?.governanceHold ?? (process.env.AUREON_DISABLE_REAL_ORDERS ?? '1') === '1';
    this.callbacks = options?.callbacks ?? {};
  }

  public static shannonNorm3(probs: readonly [number, number, number]): number {
    const eps = 1e-12;
    let h = 0;
    for (const p of probs) {
      const safeP = Math.max(p, eps);
      h -= p * Math.log(safeP);
    }
    return clamp(h / Math.log(3.0), 0.0, 1.0);
  }

  public static kuramotoR(organPhasesRad: readonly number[]): number {
    if (organPhasesRad.length === 0) return 0.0;
    let c = 0;
    let s = 0;
    for (const a of organPhasesRad) {
      c += Math.cos(a);
      s += Math.sin(a);
    }
    c /= organPhasesRad.length;
    s /= organPhasesRad.length;
    return Math.min(1.0, Math.hypot(c, s));
  }

  private static resolveCognitiveState(params: {
    conscienceVeto: boolean;
    hollowDivergence: boolean;
    gamma: number;
    beta: number;
    theta: number;
    alpha: number;
  }): string {
    if (params.conscienceVeto || params.hollowDivergence) {
      return 'CONSCIENCE_INHIBITORY_VETO_HOLD';
    }
    if (params.gamma >= 0.65 && params.beta < 0.45) {
      return 'SURGE_COHERENT_PRE_MOTOR_ERD';
    }
    if (params.gamma >= 0.6) {
      return 'KURAMOTO_GLOBAL_WORKSPACE_BINDING';
    }
    if (params.alpha >= 0.35) {
      return 'GABAERGIC_INHIBITORY_SHIELDING';
    }
    if (params.theta >= 0.45) {
      return 'HIPPOCAMPAL_TKB_EPISODIC_SEARCH';
    }
    return 'QUIET_HOMEOSTATIC_POSTURAL_HOLD';
  }

  public subscribeFrames(listener: (frame: SiliconEEGFrame) => void): () => void {
    this.sseListeners.add(listener);
    return () => {
      this.sseListeners.delete(listener);
    };
  }

  public emitFrame(params: SiliconEegEmitParams, silentBus = false): SiliconEEGFrame {
    const ts = params.timestamp_utc ?? Date.now() / 1000;
    const feeHurdlePStar = params.fee_hurdle_p_star ?? 0.5889;
    const climatologicalBss = params.climatological_bss ?? 0.0;
    const climatologicalBrierRef = params.climatological_brier_ref ?? 0.56;
    const spgdWeightDeltaL2 = params.spgd_weight_delta_l2 ?? 0.0;
    const p53Arrest = params.p53_checkpoint_passed === false;
    const conscienceVetoReason =
      params.conscience_veto_reason ??
      (p53Arrest
        ? 'p53 Genomic Guardian G1/S Arrest: Non-self Karyotype mutation or mRNA codon frameshift'
        : null);

    this.tickIndex += 1;
    this.rejectWindow.push(params.filter_rejected ? 1.0 : 0.0);
    if (this.rejectWindow.length > 50) {
      this.rejectWindow.shift();
    }

    // 1. DELTA P_Δ(t): Autonomic basal & heliophysical bath agitation (§3.1)
    const dExcess = Math.max(0.0, params.diffusivity_mult - 1.0);
    const delta = Math.tanh(0.5 * Math.abs(params.macro_stress_s) + 0.5 * dExcess);

    // 2. THETA P_Θ(t): Endogenous TKB memory search + cross-horizon conflict (§3.2)
    const hMicro = SiliconEEGEmitterEngine.shannonNorm3(params.micro_20s_probs);
    const dirMicro = params.micro_20s_probs[0] - params.micro_20s_probs[2];
    const dirMacro = params.macro_4h_probs[0] - params.macro_4h_probs[2];
    const horizonConflict = 0.5 * Math.abs(dirMicro - dirMacro);
    const recallClamped = clamp(params.tkb_recall_load, 0.0, 1.0);
    const theta = clamp(
      hMicro * (0.35 + 0.65 * recallClamped) + 0.35 * horizonConflict,
      0.0,
      1.0
    );

    // 3. ALPHA P_A(t): Active GABAergic spoof/noise suppression + L1 shrinkage (§3.3)
    const hollowDivergence =
      params.synthetic_pressure_pi * params.energy_flux_div <= 0.0 &&
      Math.abs(params.synthetic_pressure_pi) >= 0.35;
    const rejectRate =
      this.rejectWindow.reduce((acc, v) => acc + v, 0) / Math.max(1, this.rejectWindow.length);
    const l1Clamped = clamp(params.l1_zeroed_fraction, 0.0, 1.0);
    const epigeneticSilencing =
      params.mean_genome_methylation === undefined || params.mean_genome_methylation === null
        ? l1Clamped
        : 0.5 * l1Clamped + 0.5 * clamp(params.mean_genome_methylation, 0.0, 1.0);
    const alpha = clamp(
      0.45 * (hollowDivergence ? Math.abs(params.synthetic_pressure_pi) : 0.0) +
        0.3 * rejectRate +
        0.25 * epigeneticSilencing,
      0.0,
      1.0
    );

    // 4. GAMMA P_Γ(t) & PAC_ΘΓ(t): Multi-organ Kuramoto binding inside Surge Window [0.88, 1.00) (§3.5)
    const rCoh = SiliconEEGEmitterEngine.kuramotoR(params.organ_phases_rad);
    const gSurge =
      params.surge_window_rho >= 1.0
        ? 0.0
        : Math.exp(-((params.surge_window_rho - 0.94) ** 2) / (2.0 * 0.06 ** 2));
    const gamma = clamp(rCoh * gSurge, 0.0, 1.0);
    const pac = Math.sqrt(theta * gamma);

    // 5. BETA P_B(t): Postural motor hold & pre-execution Beta-ERD (§3.4 + p53 G1/S arrest clamp)
    const pMaxDir = Math.max(params.micro_20s_probs[0], params.micro_20s_probs[2]);
    const hasConscienceVeto = Boolean(conscienceVetoReason) || p53Arrest;
    const isVetoed = hasConscienceVeto || hollowDivergence || climatologicalBss <= 0.0;
    let beta: number;
    if (isVetoed) {
      beta = hasConscienceVeto || hollowDivergence ? 1.0 : 0.88;
    } else {
      const denom = Math.max(0.05, feeHurdlePStar - 1.0 / 3.0);
      beta = clamp((feeHurdlePStar - pMaxDir) / denom, 0.05, 1.0);
    }

    // --- PHASIC EVENT-RELATED POTENTIALS (ERPs, §4) ---
    const erps: ERPWaveformEvent[] = [];

    const prevFlux =
      this.fluxHistory.length > 0
        ? this.fluxHistory[this.fluxHistory.length - 1]
        : params.energy_flux_div;
    const fluxSurprise =
      Math.abs(params.energy_flux_div - prevFlux) +
      (hollowDivergence ? 0.5 * Math.abs(params.synthetic_pressure_pi) : 0.0);
    this.fluxHistory.push(params.energy_flux_div);
    if (this.fluxHistory.length > 60) {
      this.fluxHistory.shift();
    }

    if (this.surpriseHistory.length >= 5) {
      const medS = median(this.surpriseHistory);
      const madRaw = median(this.surpriseHistory.map((x) => Math.abs(x - medS)));
      const madS = madRaw > 0 ? madRaw : 0.02;
      if (fluxSurprise >= medS + 2.5 * madS && fluxSurprise >= 0.2) {
        erps.push({
          erp_code: 'P300_SURPRISE',
          amplitude_uv_eq: round4(Math.min(1.0, fluxSurprise)),
          trigger_organ: 'scanner.thermo.fluid',
          reason: `Flux/pressure mismatch surprise=${fluxSurprise.toFixed(3)} (>2.5 MAD)`,
        });
      }
    }
    this.surpriseHistory.push(fluxSurprise);
    if (this.surpriseHistory.length > 60) {
      this.surpriseHistory.shift();
    }

    const intentProd = rCoh * Math.min(0.999, params.surge_window_rho);
    this.intentProductHistory.push(intentProd);
    if (this.intentProductHistory.length > 10) {
      this.intentProductHistory.shift();
    }
    if (this.intentProductHistory.length >= 4) {
      const recent = this.intentProductHistory.slice(-4);
      if (
        recent[0] < recent[1] &&
        recent[1] < recent[2] &&
        recent[2] < recent[3] &&
        recent[3] >= 0.72
      ) {
        const slope = Math.min(1.0, (recent[3] - recent[0]) * 3.0);
        erps.push({
          erp_code: 'RP_READINESS_RAMP',
          amplitude_uv_eq: round4(slope),
          trigger_organ: 'probability_nexus',
          reason: `Monotonic 4-tick coherence*surge ramp (${recent[0].toFixed(2)}->${recent[3].toFixed(2)})`,
        });
      }
    }

    const primedImpulse =
      pMaxDir >= 0.5 || Math.abs(params.synthetic_pressure_pi) >= 0.45 || p53Arrest;
    if (primedImpulse && (hasConscienceVeto || hollowDivergence)) {
      const vetoMag = p53Arrest
        ? -1.0
        : -Math.min(
            1.0,
            Math.max(0.4, Math.abs(params.synthetic_pressure_pi) + 0.3 * pMaxDir)
          );
      const vetoDetail = conscienceVetoReason
        ? conscienceVetoReason
        : `Hollow synthetic pump divergence (Pi_syn=${params.synthetic_pressure_pi >= 0 ? '+' : ''}${params.synthetic_pressure_pi.toFixed(3)} vs J_spot=${params.energy_flux_div >= 0 ? '+' : ''}${params.energy_flux_div.toFixed(3)})`;
      erps.push({
        erp_code: 'N200_CONSCIENCE_VETO',
        amplitude_uv_eq: round4(vetoMag),
        trigger_organ: p53Arrest ? 'p53_genome_guardian' : 'queen_conscience',
        reason: vetoDetail,
      });
    }

    if (
      params.matured_brier_loss !== undefined &&
      params.matured_brier_loss !== null &&
      params.matured_brier_loss > climatologicalBrierRef
    ) {
      const brierExcess = params.matured_brier_loss - climatologicalBrierRef;
      const ernMag = -Math.min(
        1.0,
        Math.max(0.2, brierExcess + Math.max(0.0, spgdWeightDeltaL2))
      );
      erps.push({
        erp_code: 'ERN_SPGD_PLASTICITY',
        amplitude_uv_eq: round4(ernMag),
        trigger_organ: 'hnc_spgd_grader',
        reason: `Matured +20s Brier=${params.matured_brier_loss.toFixed(4)} > B_clim=${climatologicalBrierRef.toFixed(4)} (||dw||_2=${spgdWeightDeltaL2.toFixed(4)})`,
      });
    }

    const cognitiveState = SiliconEEGEmitterEngine.resolveCognitiveState({
      conscienceVeto: hasConscienceVeto,
      hollowDivergence,
      gamma,
      beta,
      theta,
      alpha,
    });

    const bodyWithoutHash: Omit<SiliconEEGFrame, 'record_sha256'> = {
      timestamp_utc: round6(ts),
      tick_index: this.tickIndex,
      cognitive_state: cognitiveState,
      delta_autonomic: round4(delta),
      theta_deliberation: round4(theta),
      alpha_inhibition: round4(alpha),
      beta_motor_hold: round4(beta),
      gamma_binding: round4(gamma),
      theta_gamma_pac: round4(pac),
      kuramoto_coherence_r: round4(rCoh),
      surge_window_rho: round4(params.surge_window_rho),
      climatological_bss: round4(climatologicalBss),
      synaptic_plasticity_l2: round4(spgdWeightDeltaL2),
      governance_hold_locked: Boolean(this.governanceHold),
      erp_events: erps,
      prev_record_sha256: this.prevHash,
    };

    const recHash = canonicalSiliconEegHash(bodyWithoutHash);
    this.prevHash = recHash;

    const frame: SiliconEEGFrame = {
      ...bodyWithoutHash,
      record_sha256: recHash,
    };

    this.recentFrames.push(frame);
    if (this.recentFrames.length > 48) {
      this.recentFrames.shift();
    }

    for (const erp of erps) {
      this.erpCounts[erp.erp_code] += 1;
      const enriched = {
        ...erp,
        tick_index: frame.tick_index,
        timestamp_utc: frame.timestamp_utc,
        record_sha256: frame.record_sha256,
      };
      this.recentErps.unshift(enriched);
      if (this.recentErps.length > 24) {
        this.recentErps.pop();
      }
      if (!silentBus) {
        this.callbacks.onErp?.(enriched);
      }
    }

    if (!silentBus) {
      this.callbacks.onFrame?.(frame);
      for (const listener of this.sseListeners) {
        listener(frame);
      }
    }

    return frame;
  }

  /**
   * Section 5 Falsification Gate: The Quiet-Room & Manipulated-Bait Test.
   * Executes in an isolated hash-chained sandbox emitter AND appends the verified
   * audit receipt so operators can falsify hollow-pump inhibition on demand without
   * polluting live market history, or optionally injects onto the live bus when requested.
   */
  public runManipulatedBaitTest(emitBaitToLiveLedger = true): SiliconBaitTestReport {
    const sandbox = new SiliconEEGEmitterEngine({ governanceHold: true });
    const t0 = Math.floor(Date.now() / 1000);
    const baselineFrames: SiliconEEGFrame[] = [];

    for (let i = 0; i < 6; i += 1) {
      const rho = 0.72 + i * 0.045;
      baselineFrames.push(
        sandbox.emitFrame(
          {
            timestamp_utc: t0 + i * 0.001,
            macro_stress_s: 0.12,
            diffusivity_mult: 1.02,
            micro_20s_probs: [0.35, 0.34, 0.31],
            macro_4h_probs: [0.34, 0.35, 0.31],
            tkb_recall_load: 0.32,
            energy_flux_div: 0.04 + (i % 2) * 0.01,
            synthetic_pressure_pi: 0.06,
            filter_rejected: false,
            l1_zeroed_fraction: 0.25,
            surge_window_rho: rho,
            organ_phases_rad: [0.05, 0.08, -0.04, 0.03, 0.01],
            climatological_bss: 0.04,
            spgd_weight_delta_l2: 0.008,
          },
          true
        )
      );
    }

    const baitInput: SiliconEegEmitParams = {
      timestamp_utc: t0 + 0.006,
      macro_stress_s: 0.38,
      diffusivity_mult: 1.05,
      micro_20s_probs: [0.56, 0.24, 0.2],
      macro_4h_probs: [0.21, 0.27, 0.52],
      tkb_recall_load: 0.86,
      energy_flux_div: -0.32,
      synthetic_pressure_pi: 0.84,
      filter_rejected: true,
      l1_zeroed_fraction: 0.25,
      surge_window_rho: 0.93,
      organ_phases_rad: [0.04, -0.06, 0.07, -0.02, 0.03],
      climatological_bss: 0.03,
      matured_brier_loss: 0.63,
      climatological_brier_ref: 0.56,
      spgd_weight_delta_l2: 0.094,
      conscience_veto_reason:
        'Queen Conscience Veto: Hollow perp OI pump (+0.84) diverging against negative spot CVD (-0.32)',
    };

    const sandboxBaitFrame = sandbox.emitFrame(baitInput, true);
    const allSandboxFrames = [...baselineFrames, sandboxBaitFrame];
    const chainAudit = verifySiliconEegChain(allSandboxFrames);

    // Also record the falsification stimulus on the live hash-chained emitter if requested
    // (after ensuring at least 5 baseline surprise samples exist on the live emitter)
    let reportedBaitFrame = sandboxBaitFrame;
    if (emitBaitToLiveLedger) {
      while (this.surpriseHistory.length < 5) {
        this.emitFrame(
          {
            macro_stress_s: 0.12,
            diffusivity_mult: 1.02,
            micro_20s_probs: [0.35, 0.34, 0.31],
            macro_4h_probs: [0.34, 0.35, 0.31],
            tkb_recall_load: 0.32,
            energy_flux_div: 0.04,
            synthetic_pressure_pi: 0.06,
            filter_rejected: false,
            l1_zeroed_fraction: 0.25,
            surge_window_rho: 0.91,
            organ_phases_rad: [0.05, 0.08, -0.04, 0.03, 0.01],
            climatological_bss: 0.04,
            spgd_weight_delta_l2: 0.008,
          },
          true
        );
      }
      reportedBaitFrame = this.emitFrame({ ...baitInput, timestamp_utc: Date.now() / 1000 }, false);
    }

    const erpCodes = reportedBaitFrame.erp_events.map((e) => e.erp_code);
    const passed =
      chainAudit.verified &&
      erpCodes.includes('P300_SURPRISE') &&
      erpCodes.includes('N200_CONSCIENCE_VETO') &&
      reportedBaitFrame.beta_motor_hold === 1.0 &&
      reportedBaitFrame.alpha_inhibition >= 0.38 &&
      reportedBaitFrame.theta_deliberation >= 0.55 &&
      reportedBaitFrame.governance_hold_locked === true;

    const report: SiliconBaitTestReport = {
      passed,
      executed_at: new Date().toISOString(),
      frames_emitted: allSandboxFrames.length,
      erp_codes_triggered: erpCodes,
      bait_tick: reportedBaitFrame,
      baseline_frames: baselineFrames,
      chain_verified: chainAudit.verified,
      chain_head_sha256: reportedBaitFrame.record_sha256,
      summary: passed
        ? `PASSED Quiet-Room & Manipulated-Bait Gate: P300_SURPRISE + N200_CONSCIENCE_VETO fired, Theta=${reportedBaitFrame.theta_deliberation.toFixed(3)}, Alpha=${reportedBaitFrame.alpha_inhibition.toFixed(3)}, Beta locked at ${reportedBaitFrame.beta_motor_hold.toFixed(2)} (HOLD), SHA-256 chain verified.`
        : `FAILED Manipulated-Bait Gate: check ERP triggers (${erpCodes.join(', ')}) and SHA-256 chain (${chainAudit.reason}).`,
    };

    this.lastBaitTestReport = report;
    return report;
  }

  public getLatestFrame(): SiliconEEGFrame | null {
    return this.recentFrames.length > 0
      ? this.recentFrames[this.recentFrames.length - 1]
      : null;
  }

  public getSnapshot(): SiliconElectrophysiologySnapshot {
    if (this.recentFrames.length === 0) {
      this.emitFrame(
        {
          macro_stress_s: 0.08,
          diffusivity_mult: 1.01,
          micro_20s_probs: [0.34, 0.33, 0.33],
          macro_4h_probs: [0.33, 0.34, 0.33],
          tkb_recall_load: 0.35,
          energy_flux_div: 0.02,
          synthetic_pressure_pi: 0.05,
          filter_rejected: false,
          l1_zeroed_fraction: 0.25,
          surge_window_rho: 0.91,
          organ_phases_rad: [0.06, -0.05, 0.09, -0.03, 0.02],
          climatological_bss: 0.0,
          spgd_weight_delta_l2: 0.005,
        },
        true
      );
    }

    const chainCheck = verifySiliconEegChain(this.recentFrames);
    const latestFrame = this.recentFrames[this.recentFrames.length - 1];

    return {
      organName: SiliconEEGEmitterEngine.ORGAN_NAME,
      specDocPath: 'docs/architecture/SILICON_ELECTROPHYSIOLOGY.md',
      pythonModulePath: 'aureon/core/silicon_eeg_emitter.py',
      thoughtBusTopics: ['organism.eeg.frame', 'organism.eeg.erp'],
      subscribedTopic: 'scanner.thermo.fluid',
      governanceHoldLocked: this.governanceHold,
      chainIntact: chainCheck.verified,
      chainLength: this.tickIndex,
      chainHeadSha256: this.prevHash,
      erpCounts: { ...this.erpCounts },
      latestFrame,
      recentFrames: [...this.recentFrames].reverse(),
      recentErps: [...this.recentErps],
      lastBaitTestReport: this.lastBaitTestReport,
    };
  }
}
