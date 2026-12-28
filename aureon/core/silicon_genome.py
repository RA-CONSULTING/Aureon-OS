from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, fields, is_dataclass
from pathlib import Path
from typing import Any, get_args, get_origin, get_type_hints

# Ensure direct CLI execution (`python3 aureon/core/silicon_genome.py ...`) resolves `aureon.*`
_REPO_ROOT_BOOTSTRAP = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT_BOOTSTRAP) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT_BOOTSTRAP))

from aureon.core.silicon_eeg_emitter import SiliconEEGEmitter, SiliconEEGFrame  # noqa: E402


@dataclass(frozen=True)
class GeneLocus:
    gene_id: str
    chromosome: str
    substrate: str           # "python_ast" | "typescript_module" | "vite_ribosome"
    rel_path: str
    nucleotide_sha256: str   # Raw byte hash (includes non-coding comments/introns)
    exon_ast_sha256: str     # Coding structure hash (invariant to silent Python comment/docstring edits)
    exported_symbols: tuple[str, ...]
    codon_count: int


@dataclass(frozen=True)
class EpigeneticMark:
    gene_id: str
    methylation_level: float
    histone_acetylation: float
    expression_rate: float
    mark_reason: str


@dataclass(frozen=True)
class GenomeKaryotypePacket:
    timestamp_utc: float
    karyotype_merkle_root: str
    codon_bridge_sha256: str
    p53_checkpoint_passed: bool
    frameshift_detected: bool
    total_genes_indexed: int
    active_euchromatin_genes: int
    silenced_heterochromatin_genes: int
    mean_epigenetic_expression: float
    immune_status: str
    loci: list[dict[str, Any]]
    epigenome: list[dict[str, Any]]
    prev_record_sha256: str
    record_sha256: str


class _DocstringStripper(ast.NodeTransformer):
    """Strips non-coding Python docstrings so only functional coding exons are hashed."""

    def _strip(self, node: ast.AST) -> ast.AST:
        self.generic_visit(node)
        body = getattr(node, "body", None)
        if isinstance(body, list) and body:
            first = body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                body.pop(0)
                if not body:
                    body.append(ast.Pass())
        return node

    def visit_Module(self, node: ast.Module) -> ast.AST:
        return self._strip(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
        return self._strip(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        return self._strip(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> ast.AST:
        return self._strip(node)


def _merkle_root(hashes: list[str]) -> str:
    if not hashes:
        return hashlib.sha256(b"EMPTY_KARYOTYPE").hexdigest()
    layer = sorted(hashes)
    while len(layer) > 1:
        nxt: list[str] = []
        for i in range(0, len(layer), 2):
            left = layer[i]
            right = layer[i + 1] if i + 1 < len(layer) else left
            nxt.append(hashlib.sha256(f"{left}:{right}".encode("utf-8")).hexdigest())
        layer = nxt
    return layer[0]


def transpile_contracts_to_typescript(contract_types: list[type[Any]]) -> tuple[str, str]:
    """
    mRNA Splicing Bridge: Transcribes Python @dataclass types into a Vite/TypeScript
    module with a deterministic CODON_PARITY_SHA256 reading-frame stamp.
    """
    def py_to_ts(tp: Any) -> str:
        if tp is int or tp is float:
            return "number"
        if tp is str:
            return "string"
        if tp is bool:
            return "boolean"
        if tp is Any:
            return "unknown"
        origin = get_origin(tp)
        args = get_args(tp)
        if origin is list:
            return f"ReadonlyArray<{py_to_ts(args[0]) if args else 'unknown'}>"
        if origin is tuple:
            if len(args) == 2 and args[1] is Ellipsis:
                return f"ReadonlyArray<{py_to_ts(args[0])}>"
            return "[" + ", ".join(py_to_ts(a) for a in args) + "]"
        if origin is dict:
            kt = py_to_ts(args[0]) if args else "string"
            vt = py_to_ts(args[1]) if len(args) > 1 else "unknown"
            return f"Readonly<Record<{kt}, {vt}>>"
        return "unknown"

    blocks: list[str] = []
    canonical_manifest: list[dict[str, Any]] = []

    for dc in contract_types:
        if not is_dataclass(dc):
            raise TypeError(f"{dc} must be a dataclass")
        hints = get_type_hints(dc)
        lines = [f"export interface {dc.__name__} {{"]
        field_pairs: list[tuple[str, str]] = []
        for f in fields(dc):
            ts_t = py_to_ts(hints.get(f.name, Any))
            lines.append(f"  readonly {f.name}: {ts_t};")
            field_pairs.append((f.name, ts_t))
        lines.append("}")
        blocks.append("\n".join(lines))
        canonical_manifest.append({"interface": dc.__name__, "fields": field_pairs})

    canonical_json = json.dumps(canonical_manifest, sort_keys=True, separators=(",", ":"))
    parity_sha = hashlib.sha256(canonical_json.encode("utf-8")).hexdigest()

    header = "\n".join([
        "// AUTO-TRANSCRIBED SILICON mRNA CONTRACT — DO NOT EDIT MANUALLY",
        f'export const CODON_PARITY_SHA256 = "{parity_sha}" as const;',
        "",
    ])
    return header + "\n\n".join(blocks) + "\n", parity_sha


class SiliconGenomeEngine:
    """
    Indexes Aureon-OS Python + Vite/TypeScript chromosomes, verifies AST exon integrity
    and cross-runtime codon parity (p53 guardian), and publishes live epigenetic expression
    onto ThoughtBus (`organism.genome.karyotype`).
    """

    ORGAN_NAME = "silicon_genome_engine"

    DEFAULT_CHROMOSOMES: tuple[tuple[str, str, str], ...] = (
        ("gene_silicon_eeg", "chr1_core_py", "aureon/core/silicon_eeg_emitter.py"),
        ("gene_silicon_genome", "chr1_core_py", "aureon/core/silicon_genome.py"),
        ("gene_thermo_fluid", "chr2_scanners_py", "aureon/scanners/aureon_thermo_fluid_nexus.py"),
        ("gene_btc_hydro", "chr2_scanners_py", "aureon/scanners/aureon_btc_hydro_scanner.py"),
        ("gene_vite_ribosome", "chr5_vite_ts", "website/vite.config.ts"),
        ("gene_ts_cortex_contract", "chr5_vite_ts", "website/src/generated/aureonGenomicContract.ts"),
        ("gene_ts_silicon_eeg", "chr5_vite_ts", "src/engines/siliconEegEngine.ts"),
        ("gene_ts_silicon_genome", "chr5_vite_ts", "src/engines/siliconGenomeEngine.ts"),
    )

    def __init__(
        self,
        repo_root: Path = Path("."),
        thought_bus: Any | None = None,
        log_path: Path | None = None,
    ) -> None:
        self.repo_root = repo_root
        self.thought_bus = thought_bus
        self.log_path = log_path
        self.prev_hash = "GENESIS"
        self.baseline_merkle_root: str | None = None

    def _resolve_rel_path(self, rel_path: str, for_write: bool = False) -> str:
        """
        Resolves both `website/...` and root-level Vite/TypeScript layouts transparently.
        """
        if (self.repo_root / rel_path).exists():
            return rel_path
        if rel_path.startswith("website/"):
            stripped = rel_path.removeprefix("website/")
            if (self.repo_root / stripped).exists():
                return stripped
            if for_write and not (self.repo_root / "website").is_dir() and (self.repo_root / "src").is_dir():
                return stripped
        return rel_path

    def _index_locus(self, gene_id: str, chromosome: str, rel_path: str) -> tuple[GeneLocus | None, bool]:
        resolved_rel = self._resolve_rel_path(rel_path, for_write=False)
        full = self.repo_root / resolved_rel
        if not full.exists():
            return None, True
        raw = full.read_text(encoding="utf-8")
        nuc_sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()

        if resolved_rel.endswith(".py"):
            try:
                parsed = ast.parse(raw, filename=resolved_rel)
                clean = _DocstringStripper().visit(ast.parse(raw, filename=resolved_rel))
            except SyntaxError:
                return None, False
            canonical = ast.dump(clean, annotate_fields=True, include_attributes=False)
            exon_sha = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            symbols = tuple(
                n.name
                for n in parsed.body
                if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                and not n.name.startswith("_")
            )
            codons = sum(1 for _ in ast.walk(clean))
            sub = "python_ast"
        else:
            # Strip non-coding /* ... */ block comments and pure single-line // comments
            without_blocks = re.sub(r"/\*[\s\S]*?\*/", "", raw)
            code_lines = [
                ln.strip()
                for ln in without_blocks.splitlines()
                if ln.strip() and not ln.strip().startswith("//")
            ]
            exon_sha = hashlib.sha256("\n".join(code_lines).encode("utf-8")).hexdigest()
            symbols = tuple(
                ln.split()[2].rstrip("{(:<=")
                for ln in code_lines
                if ln.startswith(
                    (
                        "export interface ",
                        "export const ",
                        "export function ",
                        "export class ",
                        "export type ",
                    )
                )
                and len(ln.split()) >= 3
            )
            codons = sum(len(ln.split()) for ln in code_lines)
            sub = "vite_ribosome" if "vite.config" in resolved_rel else "typescript_module"

        return (
            GeneLocus(
                gene_id=gene_id,
                chromosome=chromosome,
                substrate=sub,
                rel_path=resolved_rel,
                nucleotide_sha256=nuc_sha,
                exon_ast_sha256=exon_sha,
                exported_symbols=symbols,
                codon_count=codons,
            ),
            True,
        )

    def sync_typescript_mrna(
        self, ts_out_rel: str = "website/src/generated/aureonGenomicContract.ts"
    ) -> str:
        resolved_out = self._resolve_rel_path(ts_out_rel, for_write=True)
        ts_source, parity_sha = transpile_contracts_to_typescript(
            [EpigeneticMark, GenomeKaryotypePacket, SiliconEEGFrame]
        )
        target = self.repo_root / resolved_out
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(ts_source, encoding="utf-8")
        return parity_sha

    @staticmethod
    def mean_methylation(pkt: GenomeKaryotypePacket) -> float:
        if not pkt.epigenome:
            return 0.0
        return round(
            sum(float(m["methylation_level"]) for m in pkt.epigenome) / len(pkt.epigenome), 4
        )

    def sequence_and_express(
        self,
        *,
        surge_window_rho: float = 0.88,
        spgd_weights: dict[str, float] | None = None,
        ts_contract_rel: str = "website/src/generated/aureonGenomicContract.ts",
        timestamp_utc: float | None = None,
    ) -> GenomeKaryotypePacket:
        _, expected_parity_sha = transpile_contracts_to_typescript(
            [EpigeneticMark, GenomeKaryotypePacket, SiliconEEGFrame]
        )

        # Check Vite/TypeScript mRNA reading-frame parity
        resolved_contract_rel = self._resolve_rel_path(ts_contract_rel, for_write=False)
        ts_file = self.repo_root / resolved_contract_rel
        if ts_file.exists():
            ts_text = ts_file.read_text(encoding="utf-8")
            frameshift = f'CODON_PARITY_SHA256 = "{expected_parity_sha}"' not in ts_text
        else:
            frameshift = True

        loci: list[GeneLocus] = []
        syntax_healthy = True
        for gid, chrom, rpath in self.DEFAULT_CHROMOSOMES:
            locus, ok = self._index_locus(gid, chrom, rpath)
            if not ok:
                syntax_healthy = False
            if locus is not None:
                loci.append(locus)

        merkle = _merkle_root([loc.exon_ast_sha256 for loc in loci])
        if self.baseline_merkle_root is None:
            self.baseline_merkle_root = merkle

        non_self_tamper = merkle != self.baseline_merkle_root
        p53_ok = syntax_healthy and (not frameshift) and (not non_self_tamper)

        # Epigenetic methylation & histone acetylation across functional pathways
        hold_locked = os.environ.get("AUREON_DISABLE_REAL_ORDERS", "1") == "1"
        acetylation = min(0.99, max(0.0, surge_window_rho)) if surge_window_rho < 1.0 else 0.0
        weights = spgd_weights or {
            "channel_cross_asset_flow": 0.75,
            "channel_synthetic_pressure": -0.45,
            "channel_solar_cme_bath": 0.0,  # L1-ablated during quiet solar weather -> methylated!
        }

        marks: list[EpigeneticMark] = [
            EpigeneticMark(
                gene_id="motor_order_execution",
                methylation_level=1.0 if (hold_locked or not p53_ok) else 0.0,
                histone_acetylation=round(acetylation, 4),
                expression_rate=0.0 if (hold_locked or not p53_ok) else round(acetylation, 4),
                mark_reason=(
                    "Governance HOLD promoter methylation"
                    if hold_locked
                    else "p53 G1/S arrest silencing"
                    if not p53_ok
                    else "Motor euchromatin open"
                ),
            )
        ]
        for ch_name, w_val in weights.items():
            # Weight shrinkage near zero acts as dynamic CpG methylation silencing the gene
            meth = round(max(0.0, 1.0 - min(1.0, abs(w_val) / 0.25)), 4)
            expr = round((1.0 - meth) * acetylation, 4) if p53_ok else 0.0
            marks.append(
                EpigeneticMark(
                    gene_id=ch_name,
                    methylation_level=meth,
                    histone_acetylation=round(acetylation, 4),
                    expression_rate=expr,
                    mark_reason=(
                        "p53 G1/S arrest silencing"
                        if not p53_ok
                        else "L1-silenced heterochromatin"
                        if meth >= 0.85
                        else "CpG-attenuated heterochromatin"
                        if expr <= 0.15
                        else "Active euchromatin expression"
                    ),
                )
            )

        active_cnt = sum(1 for m in marks if m.expression_rate > 0.15)
        silenced_cnt = len(marks) - active_cnt
        mean_expr = sum(m.expression_rate for m in marks) / max(len(marks), 1)

        if not syntax_healthy or frameshift:
            status = "P53_G1_ARREST_FRAMESHIFT"
        elif non_self_tamper:
            status = "MHC_NON_SELF_TAMPER_ALERT"
        else:
            status = "SELF_TOLERANT_HOMEOSTASIS"

        ts_val = timestamp_utc if timestamp_utc is not None else time.time()
        body: dict[str, Any] = {
            "timestamp_utc": round(ts_val, 3),
            "karyotype_merkle_root": merkle,
            "codon_bridge_sha256": expected_parity_sha,
            "p53_checkpoint_passed": p53_ok,
            "frameshift_detected": frameshift,
            "total_genes_indexed": len(loci),
            "active_euchromatin_genes": active_cnt,
            "silenced_heterochromatin_genes": silenced_cnt,
            "mean_epigenetic_expression": round(mean_expr, 4),
            "immune_status": status,
            "loci": [
                {
                    **asdict(x),
                    "exported_symbols": list(x.exported_symbols),
                }
                for x in loci
            ],
            "epigenome": [asdict(m) for m in marks],
            "prev_record_sha256": self.prev_hash,
        }
        canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        rec_hash = hashlib.sha256(canonical).hexdigest()
        self.prev_hash = rec_hash

        pkt = GenomeKaryotypePacket(
            timestamp_utc=body["timestamp_utc"],
            karyotype_merkle_root=merkle,
            codon_bridge_sha256=expected_parity_sha,
            p53_checkpoint_passed=p53_ok,
            frameshift_detected=frameshift,
            total_genes_indexed=len(loci),
            active_euchromatin_genes=active_cnt,
            silenced_heterochromatin_genes=silenced_cnt,
            mean_epigenetic_expression=body["mean_epigenetic_expression"],
            immune_status=status,
            loci=body["loci"],
            epigenome=body["epigenome"],
            prev_record_sha256=body["prev_record_sha256"],
            record_sha256=rec_hash,
        )
        pkt_dict = {**body, "record_sha256": rec_hash}

        if self.log_path is not None:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(pkt_dict, sort_keys=True) + "\n")

        if self.thought_bus is not None:
            if hasattr(self.thought_bus, "publish"):
                self.thought_bus.publish("organism.genome.karyotype", pkt_dict)
            elif hasattr(self.thought_bus, "emit"):
                self.thought_bus.emit("organism.genome.karyotype", pkt_dict)

        return pkt


def verify_genome_hash_chain(log_path: Path) -> tuple[bool, int, str]:
    """Offline SHA-256 hash-chain auditor for GenomeKaryotypePacket JSONL ledgers."""
    if not log_path.exists():
        return False, 0, f"Ledger file not found: {log_path}"

    expected_prev = "GENESIS"
    count = 0
    with log_path.open("r", encoding="utf-8") as fh:
        for line_no, raw in enumerate(fh, start=1):
            stripped = raw.strip()
            if not stripped:
                continue
            rec = json.loads(stripped)
            prev_h = rec.get("prev_record_sha256")
            claimed_h = rec.get("record_sha256")
            if prev_h != expected_prev:
                return (
                    False,
                    count,
                    f"Broken prev_record_sha256 link at line {line_no}: expected {expected_prev}, got {prev_h}",
                )
            body = {k: v for k, v in rec.items() if k != "record_sha256"}
            canonical = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
            actual_h = hashlib.sha256(canonical).hexdigest()
            if actual_h != claimed_h:
                return (
                    False,
                    count,
                    f"Tampered record_sha256 at line {line_no}: expected {actual_h}, got {claimed_h}",
                )
            expected_prev = actual_h
            count += 1

    if count == 0:
        return False, 0, "Genome ledger is empty"
    return (
        True,
        count,
        f"VERIFIED {count} hash-chained GenomeKaryotypePacket records (HEAD={expected_prev[:16]}...)",
    )


def run_genomic_falsification_suite(
    repo_root: Path, log_path: Path | None = None
) -> dict[str, Any]:
    """
    Falsification Suite (§3):
    1. Silent Synonymous Intron Edit (comments/docstrings change nucleotide_sha256 while exon_ast_sha256 & Merkle root remain identical).
    2. Missense Exon AST Mutation (altering executable code triggers MHC_NON_SELF_TAMPER_ALERT + p53 arrest + 0.0 expression).
    3. Cross-Phylum mRNA Frameshift (corrupting CODON_PARITY_SHA256 triggers P53_G1_ARREST_FRAMESHIFT + SiliconEEGEmitter Beta=1.00 + N200_CONSCIENCE_VETO).
    """
    if log_path is not None and log_path.exists():
        log_path.unlink()

    with tempfile.TemporaryDirectory(prefix="aureon_genome_falsify_") as tmp_dir:
        sandbox = Path(tmp_dir)
        (sandbox / "src").mkdir(parents=True, exist_ok=True)
        for rel in (
            "aureon/core/silicon_eeg_emitter.py",
            "aureon/core/silicon_genome.py",
            "aureon/scanners/aureon_thermo_fluid_nexus.py",
            "aureon/scanners/aureon_btc_hydro_scanner.py",
            "vite.config.ts",
            "src/engines/siliconEegEngine.ts",
        ):
            src_f = repo_root / rel
            if src_f.exists():
                dst_f = sandbox / rel
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_f, dst_f)

        engine = SiliconGenomeEngine(repo_root=sandbox, log_path=log_path)
        parity_sha = engine.sync_typescript_mrna("src/generated/aureonGenomicContract.ts")
        t0 = 1796688200.0

        # 1. Baseline Homeostasis
        base_pkt = engine.sequence_and_express(
            surge_window_rho=0.93, ts_contract_rel="src/generated/aureonGenomicContract.ts", timestamp_utc=t0
        )
        base_eeg_locus = next(loc for loc in base_pkt.loci if loc["gene_id"] == "gene_silicon_eeg")

        # 2. Silent Synonymous Intron Edit (comment + module docstring edit)
        py_target = sandbox / "aureon/core/silicon_eeg_emitter.py"
        orig_py = py_target.read_text(encoding="utf-8")
        py_target.write_text(
            '"""Non-coding intron docstring added during falsification gate."""\n'
            + orig_py
            + "\n# Non-coding synonymous intron comment\n",
            encoding="utf-8",
        )
        intron_pkt = engine.sequence_and_express(
            surge_window_rho=0.93,
            ts_contract_rel="src/generated/aureonGenomicContract.ts",
            timestamp_utc=t0 + 1.0,
        )
        intron_eeg_locus = next(loc for loc in intron_pkt.loci if loc["gene_id"] == "gene_silicon_eeg")
        silent_intron_ok = (
            intron_eeg_locus["nucleotide_sha256"] != base_eeg_locus["nucleotide_sha256"]
            and intron_eeg_locus["exon_ast_sha256"] == base_eeg_locus["exon_ast_sha256"]
            and intron_pkt.karyotype_merkle_root == base_pkt.karyotype_merkle_root
            and intron_pkt.p53_checkpoint_passed is True
            and intron_pkt.immune_status == "SELF_TOLERANT_HOMEOSTASIS"
        )

        # 3. Missense Exon AST Mutation (modify executable numeric threshold)
        py_target.write_text(orig_py.replace("0.5889", "0.4222", 1), encoding="utf-8")
        missense_pkt = engine.sequence_and_express(
            surge_window_rho=0.93,
            ts_contract_rel="src/generated/aureonGenomicContract.ts",
            timestamp_utc=t0 + 2.0,
        )
        missense_eeg_locus = next(
            loc for loc in missense_pkt.loci if loc["gene_id"] == "gene_silicon_eeg"
        )
        missense_ok = (
            missense_eeg_locus["exon_ast_sha256"] != base_eeg_locus["exon_ast_sha256"]
            and missense_pkt.karyotype_merkle_root != base_pkt.karyotype_merkle_root
            and missense_pkt.immune_status == "MHC_NON_SELF_TAMPER_ALERT"
            and missense_pkt.p53_checkpoint_passed is False
            and missense_pkt.mean_epigenetic_expression == 0.0
        )

        # Restore clean Python DNA before testing mRNA frameshift
        py_target.write_text(orig_py, encoding="utf-8")

        # 4. Cross-Phylum mRNA Frameshift Mutation -> p53 G1/S Arrest -> SiliconEEGEmitter Beta=1.00 + N200
        contract_f = sandbox / "src/generated/aureonGenomicContract.ts"
        orig_ts = contract_f.read_text(encoding="utf-8")
        contract_f.write_text(
            orig_ts.replace(parity_sha, "0" * 64),
            encoding="utf-8",
        )
        frameshift_pkt = engine.sequence_and_express(
            surge_window_rho=0.93,
            ts_contract_rel="src/generated/aureonGenomicContract.ts",
            timestamp_utc=t0 + 3.0,
        )

        eeg = SiliconEEGEmitter(governance_hold=True)
        arrest_frame = eeg.emit_frame(
            timestamp_utc=t0 + 3.0,
            macro_stress_s=0.10,
            diffusivity_mult=1.01,
            micro_20s_probs=(0.64, 0.20, 0.16),
            macro_4h_probs=(0.60, 0.22, 0.18),
            tkb_recall_load=0.35,
            energy_flux_div=0.18,
            synthetic_pressure_pi=0.12,
            filter_rejected=False,
            l1_zeroed_fraction=0.25,
            surge_window_rho=0.93,
            organ_phases_rad=[0.02, -0.01, 0.03, -0.02, 0.01],
            climatological_bss=0.15,
            mean_genome_methylation=SiliconGenomeEngine.mean_methylation(frameshift_pkt),
            p53_checkpoint_passed=frameshift_pkt.p53_checkpoint_passed,
        )
        arrest_erps = [e["erp_code"] for e in arrest_frame.erp_events]
        frameshift_ok = (
            frameshift_pkt.frameshift_detected is True
            and frameshift_pkt.immune_status == "P53_G1_ARREST_FRAMESHIFT"
            and frameshift_pkt.p53_checkpoint_passed is False
            and arrest_frame.beta_motor_hold == 1.0
            and "N200_CONSCIENCE_VETO" in arrest_erps
        )

    passed = (
        base_pkt.p53_checkpoint_passed is True
        and base_pkt.frameshift_detected is False
        and silent_intron_ok
        and missense_ok
        and frameshift_ok
    )

    return {
        "passed": passed,
        "silent_intron_invariant_verified": silent_intron_ok,
        "missense_exon_tamper_arrest_verified": missense_ok,
        "mrna_frameshift_p53_eeg_clamp_verified": frameshift_ok,
        "baseline_karyotype_merkle_root": base_pkt.karyotype_merkle_root,
        "codon_bridge_sha256": parity_sha,
        "arrest_eeg_beta_motor_hold": arrest_frame.beta_motor_hold,
        "arrest_eeg_erps": arrest_erps,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Aureon-OS Silicon Genome, mRNA Splicing Bridge & p53 Karyotype Guardian"
    )
    parser.add_argument(
        "--sync-mrna",
        nargs="?",
        const="website/src/generated/aureonGenomicContract.ts",
        metavar="TS_OUT_REL",
        help="Auto-transcribe Python @dataclass schemas into TypeScript mRNA contract with CODON_PARITY_SHA256",
    )
    parser.add_argument(
        "--sequence",
        action="store_true",
        help="Sequence Python & Vite/TypeScript chromosomes and print GenomeKaryotypePacket JSON",
    )
    parser.add_argument(
        "--falsify-test",
        nargs="?",
        const="artifacts/silicon_genome_falsify.jsonl",
        metavar="LEDGER_PATH",
        help="Run Silent Intron vs. Missense Exon + mRNA Frameshift p53 falsification suite",
    )
    parser.add_argument(
        "--check",
        type=str,
        metavar="LEDGER_PATH",
        help="Offline SHA-256 hash-chain audit of a GenomeKaryotypePacket JSONL ledger",
    )
    args = parser.parse_args()

    repo_root = _REPO_ROOT_BOOTSTRAP

    if args.sync_mrna:
        engine = SiliconGenomeEngine(repo_root=repo_root)
        resolved_out = engine._resolve_rel_path(args.sync_mrna, for_write=True)
        parity_sha = engine.sync_typescript_mrna(resolved_out)
        print(
            json.dumps(
                {
                    "ok": True,
                    "output_ts_path": resolved_out,
                    "codon_parity_sha256": parity_sha,
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.sequence:
        engine = SiliconGenomeEngine(repo_root=repo_root)
        pkt = engine.sequence_and_express()
        print(json.dumps(asdict(pkt), indent=2, sort_keys=True))
        return 0 if pkt.p53_checkpoint_passed else 1

    if args.falsify_test:
        ledger_path = Path(args.falsify_test)
        report = run_genomic_falsification_suite(repo_root=repo_root, log_path=ledger_path)
        ok, count, msg = verify_genome_hash_chain(ledger_path)
        report["chain_audit"] = {"verified": ok, "records": count, "summary": msg}
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0 if (report["passed"] and ok) else 1

    if args.check:
        ok, _count, msg = verify_genome_hash_chain(Path(args.check))
        print(msg)
        return 0 if ok else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
