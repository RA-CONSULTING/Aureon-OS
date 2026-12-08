import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { CODON_PARITY_SHA256 } from './src/generated/aureonGenomicContract.ts';
import { SiliconEEGEmitterEngine } from './siliconEegEngine.ts';
import type {
  SiliconEpigeneticMark,
  SiliconGeneLocus,
  SiliconGenomeKaryotypePacket,
  SiliconGenomeSnapshot,
  SiliconGenomicFalsificationReport,
  SiliconImmuneStatus,
  SiliconSubstrateKind,
} from './src/types.ts';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const DEFAULT_REPO_ROOT = __dirname;

function clamp(v: number, lo: number, hi: number): number {
  return Math.min(hi, Math.max(lo, v));
}

function round3(v: number): number {
  return Number(v.toFixed(3));
}

function round4(v: number): number {
  return Number(v.toFixed(4));
}

function sha256Hex(text: string): string {
  return crypto.createHash('sha256').update(text, 'utf8').digest('hex');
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

/**
 * Computes the exact canonical mRNA reading-frame SHA-256 stamp matching
 * `transpile_contracts_to_typescript([EpigeneticMark, GenomeKaryotypePacket, SiliconEEGFrame])`
 * in `aureon/core/silicon_genome.py`.
 */
export function computeExpectedCodonParitySha256(): string {
  const canonicalManifest = [
    {
      interface: 'EpigeneticMark',
      fields: [
        ['gene_id', 'string'],
        ['methylation_level', 'number'],
        ['histone_acetylation', 'number'],
        ['expression_rate', 'number'],
        ['mark_reason', 'string'],
      ],
    },
    {
      interface: 'GenomeKaryotypePacket',
      fields: [
        ['timestamp_utc', 'number'],
        ['karyotype_merkle_root', 'string'],
        ['codon_bridge_sha256', 'string'],
        ['p53_checkpoint_passed', 'boolean'],
        ['frameshift_detected', 'boolean'],
        ['total_genes_indexed', 'number'],
        ['active_euchromatin_genes', 'number'],
        ['silenced_heterochromatin_genes', 'number'],
        ['mean_epigenetic_expression', 'number'],
        ['immune_status', 'string'],
        ['loci', 'ReadonlyArray<Readonly<Record<string, unknown>>>'],
        ['epigenome', 'ReadonlyArray<Readonly<Record<string, unknown>>>'],
        ['prev_record_sha256', 'string'],
        ['record_sha256', 'string'],
      ],
    },
    {
      interface: 'SiliconEEGFrame',
      fields: [
        ['timestamp_utc', 'number'],
        ['tick_index', 'number'],
        ['cognitive_state', 'string'],
        ['delta_autonomic', 'number'],
        ['theta_deliberation', 'number'],
        ['alpha_inhibition', 'number'],
        ['beta_motor_hold', 'number'],
        ['gamma_binding', 'number'],
        ['theta_gamma_pac', 'number'],
        ['kuramoto_coherence_r', 'number'],
        ['surge_window_rho', 'number'],
        ['climatological_bss', 'number'],
        ['synaptic_plasticity_l2', 'number'],
        ['governance_hold_locked', 'boolean'],
        ['erp_events', 'ReadonlyArray<Readonly<Record<string, unknown>>>'],
        ['prev_record_sha256', 'string'],
        ['record_sha256', 'string'],
      ],
    },
  ];
  return sha256Hex(JSON.stringify(canonicalizeValue(canonicalManifest)));
}

/**
 * Binary Merkle Karyotype Root over sorted exon hashes (1:1 parity with `_merkle_root` in `silicon_genome.py`).
 */
export function computeMerkleRoot(hashes: readonly string[]): string {
  if (hashes.length === 0) {
    return sha256Hex('EMPTY_KARYOTYPE');
  }
  let layer = [...hashes].sort();
  while (layer.length > 1) {
    const next: string[] = [];
    for (let i = 0; i < layer.length; i += 2) {
      const left = layer[i];
      const right = i + 1 < layer.length ? layer[i + 1] : left;
      next.push(sha256Hex(`${left}:${right}`));
    }
    layer = next;
  }
  return layer[0];
}

export function canonicalSiliconGenomeHash(
  bodyWithoutRecordHash: Omit<SiliconGenomeKaryotypePacket, 'record_sha256'>
): string {
  return sha256Hex(JSON.stringify(canonicalizeValue(bodyWithoutRecordHash)));
}

export function verifySiliconGenomeChain(
  packets: readonly SiliconGenomeKaryotypePacket[]
): {
  verified: boolean;
  checkedCount: number;
  headSha256: string;
  reason: string;
} {
  if (packets.length === 0) {
    return {
      verified: false,
      checkedCount: 0,
      headSha256: 'GENESIS',
      reason: 'Empty GenomeKaryotypePacket ledger',
    };
  }

  // Normalize order to oldest -> newest by hash linkage or timestamp
  let ordered = [...packets];
  if (
    ordered.length >= 2 &&
    ordered[0].prev_record_sha256 === ordered[1].record_sha256
  ) {
    ordered = ordered.reverse();
  }

  for (let i = 0; i < ordered.length; i += 1) {
    const rec = ordered[i];
    if (i > 0) {
      const prevRec = ordered[i - 1];
      if (rec.prev_record_sha256 !== prevRec.record_sha256) {
        return {
          verified: false,
          checkedCount: i,
          headSha256: rec.record_sha256,
          reason: `Broken prev_record_sha256 link at index ${i}`,
        };
      }
    }
    const { record_sha256, ...body } = rec;
    const actual = canonicalSiliconGenomeHash(body);
    if (actual !== record_sha256) {
      return {
        verified: false,
        checkedCount: i,
        headSha256: record_sha256,
        reason: `Tampered record_sha256 at index ${i}`,
      };
    }
  }

  const head = ordered[ordered.length - 1];
  return {
    verified: true,
    checkedCount: ordered.length,
    headSha256: head.record_sha256,
    reason: `VERIFIED ${ordered.length} hash-chained GenomeKaryotypePacket records (HEAD=${head.record_sha256.slice(0, 16)}…)`,
  };
}

/**
 * Strips non-coding Python comments (`# ...`) and standalone triple-quoted docstrings
 * (`"""..."""` / `'''...'''`) while preserving executable coding exons so silent comment
 * or docstring edits leave `exon_ast_sha256` unchanged and executable edits alter it.
 */
export function extractPythonCodingExons(raw: string): {
  canonicalExons: string;
  exportedSymbols: string[];
  codonCount: number;
  syntaxHealthy: boolean;
} {
  // Check basic balanced delimiter sanity for syntax health
  const strippedLines: string[] = [];
  const exportedSymbols: string[] = [];

  // 1. Remove standalone triple-quoted docstring blocks (module, class, or function docstrings)
  const withoutDocstrings = raw.replace(
    /^[ \t]*(?:r|u|f|fr|rf)?("""[\s\S]*?"""|'''[\s\S]*?''')[ \t]*$/gm,
    ''
  );

  for (const rawLine of withoutDocstrings.split(/\r?\n/)) {
    // Strip trailing `# ...` comments outside string literals
    let inSingle = false;
    let inDouble = false;
    let escaped = false;
    let commentIdx = -1;
    for (let i = 0; i < rawLine.length; i += 1) {
      const ch = rawLine[i];
      if (escaped) {
        escaped = false;
        continue;
      }
      if (ch === '\\') {
        escaped = true;
        continue;
      }
      if (ch === "'" && !inDouble) {
        inSingle = !inSingle;
      } else if (ch === '"' && !inSingle) {
        inDouble = !inDouble;
      } else if (ch === '#' && !inSingle && !inDouble) {
        commentIdx = i;
        break;
      }
    }

    const clean = (commentIdx >= 0 ? rawLine.slice(0, commentIdx) : rawLine).trim();
    if (!clean) continue;

    // Top-level class / function symbols (unindented in rawLine)
    const topMatch = rawLine.match(/^(?:class|def|async\s+def)\s+([A-Za-z][A-Za-z0-9_]*)/);
    if (topMatch && !topMatch[1].startsWith('_')) {
      exportedSymbols.push(topMatch[1]);
    }
    strippedLines.push(clean);
  }

  const canonicalExons = strippedLines.join('\n');
  const codonCount = strippedLines.reduce((acc, ln) => acc + ln.split(/\s+/).length, 0);
  return {
    canonicalExons,
    exportedSymbols,
    codonCount,
    syntaxHealthy: canonicalExons.length > 0,
  };
}

/**
 * Strips non-coding TypeScript block comments (`/* ... *\/`) and single-line `//` comments
 * (1:1 parity with `_index_locus` for `.ts` modules in `aureon/core/silicon_genome.py`).
 */
export function extractTypeScriptCodingExons(raw: string): {
  canonicalExons: string;
  exportedSymbols: string[];
  codonCount: number;
} {
  const withoutBlocks = raw.replace(/\/\*[\s\S]*?\*\//g, '');
  const codeLines = withoutBlocks
    .split(/\r?\n/)
    .map((ln) => ln.trim())
    .filter((ln) => ln.length > 0 && !ln.startsWith('//'));

  const exportedSymbols: string[] = [];
  const prefixes = [
    'export interface ',
    'export const ',
    'export function ',
    'export class ',
    'export type ',
  ];
  for (const ln of codeLines) {
    if (prefixes.some((p) => ln.startsWith(p))) {
      const parts = ln.split(/\s+/);
      if (parts.length >= 3) {
        exportedSymbols.push(parts[2].replace(/[{(:<=]+$/g, ''));
      }
    }
  }

  const codonCount = codeLines.reduce((acc, ln) => acc + ln.split(/\s+/).length, 0);
  return {
    canonicalExons: codeLines.join('\n'),
    exportedSymbols,
    codonCount,
  };
}

interface CachedLocusEntry {
  mtimeMs: number;
  size: number;
  locus: SiliconGeneLocus;
  syntaxHealthy: boolean;
}

export interface SequenceAndExpressParams {
  surgeWindowRho: number;
  spgdWeights?: Record<string, number>;
  governanceHoldLocked?: boolean;
  tsContractRel?: string;
  timestampUtc?: number;
}

export class SiliconGenomeEngine {
  public static readonly ORGAN_NAME = 'silicon_genome_engine' as const;

  public static readonly DEFAULT_CHROMOSOMES: ReadonlyArray<
    readonly [geneId: string, chromosome: string, relPath: string]
  > = [
    ['gene_silicon_eeg', 'chr1_core_py', 'aureon/core/silicon_eeg_emitter.py'],
    ['gene_silicon_genome', 'chr1_core_py', 'aureon/core/silicon_genome.py'],
    ['gene_thermo_fluid', 'chr2_scanners_py', 'aureon/scanners/aureon_thermo_fluid_nexus.py'],
    ['gene_btc_hydro', 'chr2_scanners_py', 'aureon/scanners/aureon_btc_hydro_scanner.py'],
    ['gene_vite_ribosome', 'chr5_vite_ts', 'vite.config.ts'],
    ['gene_ts_cortex_contract', 'chr5_vite_ts', 'src/generated/aureonGenomicContract.ts'],
    ['gene_ts_silicon_eeg', 'chr5_vite_ts', 'siliconEegEngine.ts'],
    ['gene_ts_silicon_genome', 'chr5_vite_ts', 'siliconGenomeEngine.ts'],
  ];

  private readonly repoRoot: string;
  private readonly governanceHold: boolean;
  private readonly onKaryotype?: (packet: SiliconGenomeKaryotypePacket) => void;
  private prevHash = 'GENESIS';
  private packetCount = 0;
  private baselineMerkleRoot: string | null = null;
  private locusCache = new Map<string, CachedLocusEntry>();
  private recentPackets: SiliconGenomeKaryotypePacket[] = [];
  private lastFalsificationReport: SiliconGenomicFalsificationReport | null = null;

  constructor(options?: {
    repoRoot?: string;
    governanceHold?: boolean;
    onKaryotype?: (packet: SiliconGenomeKaryotypePacket) => void;
  }) {
    this.repoRoot = options?.repoRoot ?? DEFAULT_REPO_ROOT;
    this.governanceHold =
      options?.governanceHold ?? (process.env.AUREON_DISABLE_REAL_ORDERS ?? '1') === '1';
    this.onKaryotype = options?.onKaryotype;
  }

  private resolveRelPath(relPath: string): string {
    const direct = path.join(this.repoRoot, relPath);
    if (fs.existsSync(direct)) return relPath;
    if (relPath.startsWith('website/')) {
      const stripped = relPath.slice('website/'.length);
      if (fs.existsSync(path.join(this.repoRoot, stripped))) {
        return stripped;
      }
    }
    return relPath;
  }

  private indexLocus(
    geneId: string,
    chromosome: string,
    relPath: string
  ): { locus: SiliconGeneLocus | null; syntaxHealthy: boolean } {
    const resolvedRel = this.resolveRelPath(relPath);
    const fullPath = path.join(this.repoRoot, resolvedRel);
    if (!fs.existsSync(fullPath)) {
      return { locus: null, syntaxHealthy: true };
    }

    const stat = fs.statSync(fullPath);
    const cached = this.locusCache.get(resolvedRel);
    if (cached && cached.mtimeMs === stat.mtimeMs && cached.size === stat.size) {
      return { locus: cached.locus, syntaxHealthy: cached.syntaxHealthy };
    }

    const raw = fs.readFileSync(fullPath, 'utf8');
    const nucleotideSha = sha256Hex(raw);

    let exonSha: string;
    let exportedSymbols: string[];
    let codonCount: number;
    let substrate: SiliconSubstrateKind;
    let syntaxHealthy = true;

    if (resolvedRel.endsWith('.py')) {
      const py = extractPythonCodingExons(raw);
      exonSha = sha256Hex(py.canonicalExons);
      exportedSymbols = py.exportedSymbols;
      codonCount = py.codonCount;
      syntaxHealthy = py.syntaxHealthy;
      substrate = 'python_ast';
    } else {
      const ts = extractTypeScriptCodingExons(raw);
      exonSha = sha256Hex(ts.canonicalExons);
      exportedSymbols = ts.exportedSymbols;
      codonCount = ts.codonCount;
      substrate = resolvedRel.includes('vite.config') ? 'vite_ribosome' : 'typescript_module';
    }

    const locus: SiliconGeneLocus = {
      gene_id: geneId,
      chromosome,
      substrate,
      rel_path: resolvedRel,
      nucleotide_sha256: nucleotideSha,
      exon_ast_sha256: exonSha,
      exported_symbols: exportedSymbols,
      codon_count: codonCount,
    };

    this.locusCache.set(resolvedRel, {
      mtimeMs: stat.mtimeMs,
      size: stat.size,
      locus,
      syntaxHealthy,
    });

    return { locus, syntaxHealthy };
  }

  public static meanMethylation(packet: SiliconGenomeKaryotypePacket): number {
    if (packet.epigenome.length === 0) return 0.0;
    const sum = packet.epigenome.reduce((acc, m) => acc + m.methylation_level, 0);
    return round4(sum / packet.epigenome.length);
  }

  public sequenceAndExpress(
    params: SequenceAndExpressParams,
    silentBus = false
  ): SiliconGenomeKaryotypePacket {
    const expectedParitySha = computeExpectedCodonParitySha256();
    const contractRel = this.resolveRelPath(
      params.tsContractRel ?? 'src/generated/aureonGenomicContract.ts'
    );
    const contractFull = path.join(this.repoRoot, contractRel);

    let frameshift = false;
    if (fs.existsSync(contractFull)) {
      const tsText = fs.readFileSync(contractFull, 'utf8');
      const fileHasExpected = tsText.includes(`CODON_PARITY_SHA256 = "${expectedParitySha}"`);
      // If running against the primary repository root, also verify compiled import parity
      const importMatches =
        this.repoRoot !== DEFAULT_REPO_ROOT || CODON_PARITY_SHA256 === expectedParitySha;
      frameshift = !(fileHasExpected && importMatches);
    } else {
      frameshift = true;
    }

    const loci: SiliconGeneLocus[] = [];
    let syntaxHealthy = true;
    for (const [geneId, chromosome, relPath] of SiliconGenomeEngine.DEFAULT_CHROMOSOMES) {
      const res = this.indexLocus(geneId, chromosome, relPath);
      if (!res.syntaxHealthy) {
        syntaxHealthy = false;
      }
      if (res.locus) {
        loci.push(res.locus);
      }
    }

    const merkleRoot = computeMerkleRoot(loci.map((l) => l.exon_ast_sha256));
    if (this.baselineMerkleRoot === null) {
      this.baselineMerkleRoot = merkleRoot;
    }

    const nonSelfTamper = merkleRoot !== this.baselineMerkleRoot;
    const p53Passed = syntaxHealthy && !frameshift && !nonSelfTamper;

    const holdLocked = params.governanceHoldLocked ?? this.governanceHold;
    const acetylation =
      params.surgeWindowRho < 1.0 ? clamp(params.surgeWindowRho, 0.0, 0.99) : 0.0;

    const weights: Record<string, number> = params.spgdWeights ?? {
      channel_cross_asset_flow: 0.75,
      channel_synthetic_pressure: -0.45,
      channel_ocean_wave_lob: 0.34,
      channel_solar_cme_bath: 0.0,
    };

    const marks: SiliconEpigeneticMark[] = [
      {
        gene_id: 'motor_order_execution',
        methylation_level: holdLocked || !p53Passed ? 1.0 : 0.0,
        histone_acetylation: round4(acetylation),
        expression_rate: holdLocked || !p53Passed ? 0.0 : round4(acetylation),
        mark_reason: holdLocked
          ? 'Governance HOLD promoter methylation'
          : !p53Passed
            ? 'p53 G1/S arrest silencing'
            : 'Motor euchromatin open',
      },
    ];

    for (const [channelName, weightVal] of Object.entries(weights)) {
      const meth = round4(Math.max(0.0, 1.0 - Math.min(1.0, Math.abs(weightVal) / 0.25)));
      const expr = p53Passed ? round4((1.0 - meth) * acetylation) : 0.0;
      marks.push({
        gene_id: channelName,
        methylation_level: meth,
        histone_acetylation: round4(acetylation),
        expression_rate: expr,
        mark_reason: !p53Passed
          ? 'p53 G1/S arrest silencing'
          : meth >= 0.85
            ? 'L1-silenced heterochromatin'
            : expr <= 0.15
              ? 'CpG-attenuated heterochromatin'
              : 'Active euchromatin expression',
      });
    }

    const activeCount = marks.filter((m) => m.expression_rate > 0.15).length;
    const silencedCount = marks.length - activeCount;
    const meanExpr =
      marks.reduce((acc, m) => acc + m.expression_rate, 0) / Math.max(1, marks.length);

    let immuneStatus: SiliconImmuneStatus;
    if (!syntaxHealthy || frameshift) {
      immuneStatus = 'P53_G1_ARREST_FRAMESHIFT';
    } else if (nonSelfTamper) {
      immuneStatus = 'MHC_NON_SELF_TAMPER_ALERT';
    } else {
      immuneStatus = 'SELF_TOLERANT_HOMEOSTASIS';
    }

    const tsUtc = round3(params.timestampUtc ?? Date.now() / 1000);
    const bodyWithoutHash: Omit<SiliconGenomeKaryotypePacket, 'record_sha256'> = {
      timestamp_utc: tsUtc,
      karyotype_merkle_root: merkleRoot,
      codon_bridge_sha256: expectedParitySha,
      p53_checkpoint_passed: p53Passed,
      frameshift_detected: frameshift,
      total_genes_indexed: loci.length,
      active_euchromatin_genes: activeCount,
      silenced_heterochromatin_genes: silencedCount,
      mean_epigenetic_expression: round4(meanExpr),
      immune_status: immuneStatus,
      loci,
      epigenome: marks,
      prev_record_sha256: this.prevHash,
    };

    const recordSha = canonicalSiliconGenomeHash(bodyWithoutHash);
    this.prevHash = recordSha;
    this.packetCount += 1;

    const packet: SiliconGenomeKaryotypePacket = {
      ...bodyWithoutHash,
      record_sha256: recordSha,
    };

    this.recentPackets.push(packet);
    if (this.recentPackets.length > 32) {
      this.recentPackets.shift();
    }

    if (!silentBus) {
      this.onKaryotype?.(packet);
    }

    return packet;
  }

  /**
   * Executes the 3-stage Genomic Falsification Gate in an isolated temporary directory copy
   * of the real chromosomes (never mutating live repository source files):
   * 1. Silent Synonymous Intron Edit -> nucleotide_sha256 changes, exon_ast_sha256 & Merkle root stay identical.
   * 2. Missense Exon Mutation -> triggers MHC_NON_SELF_TAMPER_ALERT, p53 arrest, 0.0 expression.
   * 3. Cross-Phylum mRNA Frameshift -> triggers P53_G1_ARREST_FRAMESHIFT, clamping Silicon EEG Beta=1.00 & N200_CONSCIENCE_VETO.
   */
  public runGenomicFalsificationTest(): SiliconGenomicFalsificationReport {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aureon_ts_genome_falsify_'));
    try {
      for (const [, , rel] of SiliconGenomeEngine.DEFAULT_CHROMOSOMES) {
        const resolved = this.resolveRelPath(rel);
        const srcPath = path.join(this.repoRoot, resolved);
        if (fs.existsSync(srcPath)) {
          const dstPath = path.join(tmpDir, resolved);
          fs.mkdirSync(path.dirname(dstPath), { recursive: true });
          fs.copyFileSync(srcPath, dstPath);
        }
      }

      const sandbox = new SiliconGenomeEngine({ repoRoot: tmpDir, governanceHold: true });
      const t0 = Math.floor(Date.now() / 1000);

      // 1. Baseline Homeostasis
      const basePkt = sandbox.sequenceAndExpress(
        { surgeWindowRho: 0.93, timestampUtc: t0 },
        true
      );
      const basePyLocus = basePkt.loci.find((l) => l.gene_id === 'gene_silicon_eeg')!;

      // 2. Silent Synonymous Intron Edit (docstring + comment in Python)
      const pyPath = path.join(tmpDir, 'aureon/core/silicon_eeg_emitter.py');
      const origPy = fs.readFileSync(pyPath, 'utf8');
      fs.writeFileSync(
        pyPath,
        `"""Non-coding intron docstring added in falsification sandbox."""\n${origPy}\n# Silent synonymous intron comment\n`,
        'utf8'
      );
      // Bump mtime slightly to ensure cache invalidates in sandbox
      const bumpTime = new Date(Date.now() + 2000);
      fs.utimesSync(pyPath, bumpTime, bumpTime);

      const intronPkt = sandbox.sequenceAndExpress(
        { surgeWindowRho: 0.93, timestampUtc: t0 + 1 },
        true
      );
      const intronPyLocus = intronPkt.loci.find((l) => l.gene_id === 'gene_silicon_eeg')!;
      const intronNucChanged = intronPyLocus.nucleotide_sha256 !== basePyLocus.nucleotide_sha256;
      const intronExonUnchanged =
        intronPyLocus.exon_ast_sha256 === basePyLocus.exon_ast_sha256 &&
        intronPkt.karyotype_merkle_root === basePkt.karyotype_merkle_root;
      const silentIntronOk =
        intronNucChanged &&
        intronExonUnchanged &&
        intronPkt.p53_checkpoint_passed &&
        intronPkt.immune_status === 'SELF_TOLERANT_HOMEOSTASIS';

      // 3. Missense Exon Mutation (alter executable threshold 0.5889 -> 0.4222)
      fs.writeFileSync(pyPath, origPy.replace('0.5889', '0.4222'), 'utf8');
      const bumpTime2 = new Date(Date.now() + 4000);
      fs.utimesSync(pyPath, bumpTime2, bumpTime2);

      const missensePkt = sandbox.sequenceAndExpress(
        { surgeWindowRho: 0.93, timestampUtc: t0 + 2 },
        true
      );
      const missensePyLocus = missensePkt.loci.find((l) => l.gene_id === 'gene_silicon_eeg')!;
      const missenseOk =
        missensePyLocus.exon_ast_sha256 !== basePyLocus.exon_ast_sha256 &&
        missensePkt.karyotype_merkle_root !== basePkt.karyotype_merkle_root &&
        missensePkt.immune_status === 'MHC_NON_SELF_TAMPER_ALERT' &&
        !missensePkt.p53_checkpoint_passed &&
        missensePkt.mean_epigenetic_expression === 0;

      // Restore clean Python chromosome before testing mRNA frameshift
      fs.writeFileSync(pyPath, origPy, 'utf8');
      const bumpTime3 = new Date(Date.now() + 6000);
      fs.utimesSync(pyPath, bumpTime3, bumpTime3);

      // 4. Cross-Phylum mRNA Frameshift -> p53 G1/S Arrest -> SiliconEEGEmitter Beta=1.00 + N200_CONSCIENCE_VETO
      const contractPath = path.join(tmpDir, 'src/generated/aureonGenomicContract.ts');
      const origContract = fs.readFileSync(contractPath, 'utf8');
      fs.writeFileSync(
        contractPath,
        origContract.replace(basePkt.codon_bridge_sha256, '0'.repeat(64)),
        'utf8'
      );
      const bumpTime4 = new Date(Date.now() + 8000);
      fs.utimesSync(contractPath, bumpTime4, bumpTime4);

      const frameshiftPkt = sandbox.sequenceAndExpress(
        { surgeWindowRho: 0.93, timestampUtc: t0 + 3 },
        true
      );

      const sandboxEeg = new SiliconEEGEmitterEngine({ governanceHold: true });
      const arrestFrame = sandboxEeg.emitFrame(
        {
          timestamp_utc: t0 + 3,
          macro_stress_s: 0.1,
          diffusivity_mult: 1.01,
          micro_20s_probs: [0.64, 0.2, 0.16],
          macro_4h_probs: [0.6, 0.22, 0.18],
          tkb_recall_load: 0.35,
          energy_flux_div: 0.18,
          synthetic_pressure_pi: 0.12,
          filter_rejected: false,
          l1_zeroed_fraction: 0.25,
          surge_window_rho: 0.93,
          organ_phases_rad: [0.02, -0.01, 0.03, -0.02, 0.01],
          climatological_bss: 0.15,
          mean_genome_methylation: SiliconGenomeEngine.meanMethylation(frameshiftPkt),
          p53_checkpoint_passed: frameshiftPkt.p53_checkpoint_passed,
        },
        true
      );
      const arrestErps = arrestFrame.erp_events.map((e) => e.erp_code);
      const frameshiftOk =
        frameshiftPkt.frameshift_detected &&
        frameshiftPkt.immune_status === 'P53_G1_ARREST_FRAMESHIFT' &&
        !frameshiftPkt.p53_checkpoint_passed &&
        arrestFrame.beta_motor_hold === 1.0 &&
        arrestErps.includes('N200_CONSCIENCE_VETO');

      const chainAudit = verifySiliconGenomeChain([
        basePkt,
        intronPkt,
        missensePkt,
        frameshiftPkt,
      ]);
      const passed =
        basePkt.p53_checkpoint_passed &&
        !basePkt.frameshift_detected &&
        silentIntronOk &&
        missenseOk &&
        frameshiftOk &&
        chainAudit.verified;

      const report: SiliconGenomicFalsificationReport = {
        passed,
        executed_at: new Date().toISOString(),
        silent_intron_invariant_verified: silentIntronOk,
        missense_exon_tamper_arrest_verified: missenseOk,
        mrna_frameshift_p53_eeg_clamp_verified: frameshiftOk,
        baseline_karyotype_merkle_root: basePkt.karyotype_merkle_root,
        intron_nucleotide_changed: intronNucChanged,
        intron_exon_ast_unchanged: intronExonUnchanged,
        missense_immune_status: missensePkt.immune_status,
        frameshift_immune_status: frameshiftPkt.immune_status,
        arrest_eeg_beta_motor_hold: arrestFrame.beta_motor_hold,
        arrest_eeg_erps: arrestErps,
        chain_verified: chainAudit.verified,
        chain_head_sha256: chainAudit.headSha256,
        summary: passed
          ? `PASSED Genomic Falsification Suite: (1) Silent intron comment/docstring left Exon Merkle Root ${basePkt.karyotype_merkle_root.slice(0, 12)}… invariant; (2) Missense exon mutation fired MHC_NON_SELF_TAMPER_ALERT (E_g=0); (3) mRNA frameshift fired P53_G1_ARREST_FRAMESHIFT, clamping Silicon EEG Beta=${arrestFrame.beta_motor_hold.toFixed(2)} + N200_CONSCIENCE_VETO.`
          : `FAILED Genomic Falsification Suite: intron=${silentIntronOk}, missense=${missenseOk}, frameshift=${frameshiftOk}, chain=${chainAudit.reason}`,
      };

      this.lastFalsificationReport = report;
      return report;
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  }

  public getLatestPacket(): SiliconGenomeKaryotypePacket | null {
    return this.recentPackets.length > 0
      ? this.recentPackets[this.recentPackets.length - 1]
      : null;
  }

  public getSnapshot(): SiliconGenomeSnapshot {
    if (this.recentPackets.length === 0) {
      this.sequenceAndExpress({ surgeWindowRho: 0.91 }, true);
    }
    const latestPacket = this.recentPackets[this.recentPackets.length - 1];
    const chainCheck = verifySiliconGenomeChain(this.recentPackets);
    const expectedParitySha = computeExpectedCodonParitySha256();

    return {
      organName: SiliconGenomeEngine.ORGAN_NAME,
      specDocPath: 'docs/architecture/SILICON_GENOMICS.md',
      pythonModulePath: 'aureon/core/silicon_genome.py',
      mrnaContractPath: 'src/generated/aureonGenomicContract.ts',
      thoughtBusTopic: 'organism.genome.karyotype',
      baselineKaryotypeMerkleRoot:
        this.baselineMerkleRoot ?? latestPacket.karyotype_merkle_root,
      codonParitySha256: CODON_PARITY_SHA256,
      expectedCodonParitySha256: expectedParitySha,
      meanGenomeMethylation: SiliconGenomeEngine.meanMethylation(latestPacket),
      chainIntact: chainCheck.verified,
      chainLength: this.packetCount,
      chainHeadSha256: this.prevHash,
      latestPacket,
      recentPackets: [...this.recentPackets].reverse(),
      lastFalsificationReport: this.lastFalsificationReport,
    };
  }
}
