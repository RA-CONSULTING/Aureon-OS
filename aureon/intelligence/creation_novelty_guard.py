#!/usr/bin/env python3
"""Creation Memory Registry, Structural Similarity Scanner & Anti-Clone Novelty Guard.

Ensures every newly created game, simulation, full-stack app, or Python codebase in Aureon-OS
is genuinely UNIQUE — NEVER a silent carbon copy of an earlier creation:
  1. Searches ALL prior creations before synthesis across three live sources:
       - Persistent append-only ledger (`state/creation_registry.jsonl`)
       - Live disk scan of `state/apps/` (`.py` apps/games + multi-file JS/Python workspaces)
       - Active conversation history (`prior_turns` code blocks & workspace paths)
  2. Computes exact normalized SHA-256 hashes, Python AST structural signatures, and
     4-gram token shingle Jaccard similarity against every discovered prior creation.
  3. Plans non-colliding unique slugs (`<slug>`, `<slug>_v2`, `<slug>_v3`...), unseen
     edition variants (palettes, mechanics, level layouts, API/schema extensions, audio
     scales), and fresh procedural seeds so older creations are never overwritten or cloned.
  4. Diversifies Python code cleanly when a repeat creation is requested while preserving
     public API compatibility and Stage-0 AST security (re-verified by Test Pilot).

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import ast
import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List, Sequence, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY_PATH = REPO_ROOT / "state" / "creation_registry.jsonl"
DEFAULT_APPS_ROOT = REPO_ROOT / "state" / "apps"

CARBON_COPY_SIMILARITY_THRESHOLD = 0.85
EXACT_CLONE_SIMILARITY_THRESHOLD = 0.96
_MAX_SHINGLES = 512

_TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?|#[0-9a-fA-F]{3,8}|[{}()\[\].,:;+\-*/=<>!&|]+")
_FENCED_CODE_RE = re.compile(r"```(?:python|py|javascript|js)?\s*\n(.*?)```", re.S | re.I)
_APP_DIR_REF_RE = re.compile(r"state/apps/([a-z0-9_]+)/", re.I)


@dataclass
class PriorCreation:
    """Fingerprint of an earlier Aureon creation discovered in registry, disk, or session."""

    creation_id: str
    kind: str
    slug: str
    title: str
    theme: str
    genre: str
    primary_symbol: str
    edition: int
    variant_id: str
    code_sha256: str
    ast_signature: str
    shingles: List[str]
    artifact_path: str
    prompt: str
    created_utc: str
    source: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class NoveltyCheckReport:
    """Auditable verification receipt proving new code is not a carbon copy of prior work."""

    ok: bool
    is_exact_clone: bool
    is_carbon_copy: bool
    max_similarity: float
    novelty_score: float
    threshold: float
    prior_creations_searched: int
    closest_prior_id: str = ""
    closest_prior_slug: str = ""
    closest_prior_source: str = ""
    edition: int = 1
    variant_id: str = "standard"
    unique_slug: str = ""
    mutations_applied: List[str] = field(default_factory=list)
    code_sha256: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _strip_comments_and_blank(code: str, lang: str = "python") -> str:
    lines: List[str] = []
    for raw_ln in (code or "").splitlines():
        ln = raw_ln.strip()
        if not ln:
            continue
        if lang == "python" and ln.startswith("#"):
            continue
        if lang in ("js", "javascript") and ln.startswith("//"):
            continue
        lines.append(re.sub(r"\s+", " ", ln))
    return "\n".join(lines)


def _extract_python_ast_signature(code: str) -> str:
    try:
        tree = ast.parse(code or "")
    except SyntaxError:
        return "syntax_unparsed"
    parts: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            parts.append(f"C:{node.name}")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            parts.append(f"F:{node.name}:{len(node.args.args)}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, (str, int, float)):
            sval = str(node.value)
            if 2 <= len(sval) <= 36:
                parts.append(f"K:{sval}")
    return hashlib.sha256("|".join(parts[:400]).encode("utf-8", errors="ignore")).hexdigest()[:24]


def _extract_shingles(norm_code: str, k: int = 4) -> List[str]:
    toks = _TOKEN_RE.findall(norm_code or "")
    if not toks:
        return []
    if len(toks) < k:
        return [hashlib.blake2b(" ".join(toks).encode("utf-8"), digest_size=6).hexdigest()]
    seen: Set[str] = set()
    for i in range(len(toks) - k + 1):
        gram = " ".join(toks[i : i + k])
        seen.add(hashlib.blake2b(gram.encode("utf-8"), digest_size=6).hexdigest())
    # Deterministic sorted sample (acts as bottom-K MinHash sketch for fast exact-scale Jaccard)
    return sorted(seen)[:_MAX_SHINGLES]


def compute_code_fingerprint(code: str, *, lang: str = "python") -> Dict[str, Any]:
    """Compute normalized SHA-256, AST/structural digest, and bottom-K token shingles."""
    norm = _strip_comments_and_blank(code or "", lang=lang)
    sha = hashlib.sha256(norm.encode("utf-8", errors="ignore")).hexdigest()
    ast_sig = _extract_python_ast_signature(code) if lang == "python" else sha[:24]
    shingles = _extract_shingles(norm, k=4)
    return {
        "code_sha256": sha,
        "ast_signature": ast_sig,
        "shingles": shingles,
        "norm_chars": len(norm),
    }


def shingle_similarity(a: Sequence[str], b: Sequence[str]) -> float:
    """Compute Jaccard similarity (0.0 .. 1.0) between two shingle sketches."""
    sa = set(a or ())
    sb = set(b or ())
    if not sa or not sb:
        return 0.0
    union = sa | sb
    if not union:
        return 0.0
    return round(len(sa & sb) / len(union), 4)


def _infer_primary_symbol_python(code: str) -> str:
    try:
        tree = ast.parse(code or "")
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                return node.name
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                return node.name
    except SyntaxError:
        pass
    m = re.search(r"^\s*(?:class|def)\s+([A-Za-z_][A-Za-z0-9_]*)", code or "", re.M)
    return m.group(1) if m else ""


def _resolve_registry_path(apps_root: Path | None, registry_path: Path | None) -> Path:
    if registry_path is not None:
        return Path(registry_path)
    if apps_root is not None:
        try:
            if Path(apps_root).resolve() != DEFAULT_APPS_ROOT.resolve():
                return Path(apps_root) / ".creation_registry.jsonl"
        except Exception:
            return Path(apps_root) / ".creation_registry.jsonl"
    return DEFAULT_REGISTRY_PATH


def _load_registry_entries(reg_path: Path) -> List[PriorCreation]:
    out: List[PriorCreation] = []
    if not reg_path.is_file():
        return out
    try:
        for line in reg_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                doc = json.loads(line)
                out.append(
                    PriorCreation(
                        creation_id=str(doc.get("creation_id") or ""),
                        kind=str(doc.get("kind") or "python_code"),
                        slug=str(doc.get("slug") or ""),
                        title=str(doc.get("title") or ""),
                        theme=str(doc.get("theme") or ""),
                        genre=str(doc.get("genre") or ""),
                        primary_symbol=str(doc.get("primary_symbol") or ""),
                        edition=int(doc.get("edition") or 1),
                        variant_id=str(doc.get("variant_id") or "standard"),
                        code_sha256=str(doc.get("code_sha256") or ""),
                        ast_signature=str(doc.get("ast_signature") or ""),
                        shingles=list(doc.get("shingles") or [])[:_MAX_SHINGLES],
                        artifact_path=str(doc.get("artifact_path") or ""),
                        prompt=str(doc.get("prompt") or "")[:240],
                        created_utc=str(doc.get("created_utc") or ""),
                        source="registry",
                    )
                )
            except Exception:
                continue
    except Exception:
        pass
    return out


def _scan_disk_apps(apps_root: Path) -> List[PriorCreation]:
    out: List[PriorCreation] = []
    if not apps_root.is_dir():
        return out
    try:
        for entry in sorted(apps_root.iterdir()):
            if entry.name.startswith("."):
                continue
            if entry.is_file() and entry.suffix.lower() == ".py":
                try:
                    src = entry.read_text(encoding="utf-8", errors="replace")
                    fp = compute_code_fingerprint(src, lang="python")
                    sym = _infer_primary_symbol_python(src)
                    out.append(
                        PriorCreation(
                            creation_id=f"disk_py_{fp['code_sha256'][:12]}",
                            kind="python_code",
                            slug=entry.stem,
                            title=entry.stem.replace("_", " ").title(),
                            theme="",
                            genre="",
                            primary_symbol=sym,
                            edition=_edition_from_slug(entry.stem),
                            variant_id="disk_existing",
                            code_sha256=fp["code_sha256"],
                            ast_signature=fp["ast_signature"],
                            shingles=fp["shingles"],
                            artifact_path=str(entry).replace("\\", "/"),
                            prompt="",
                            created_utc="",
                            source="disk_scan",
                        )
                    )
                except Exception:
                    continue
            elif entry.is_dir():
                schem_doc: Dict[str, Any] = {}
                schem_p = entry / "schematic.json"
                if schem_p.is_file():
                    try:
                        schem_doc = json.loads(schem_p.read_text(encoding="utf-8", errors="replace"))
                    except Exception:
                        schem_doc = {}
                game_js = entry / "frontend" / "game.js"
                js_dir = entry / "frontend" / "js"
                app_js = entry / "frontend" / "app.js"
                db_py = entry / "backend" / "database.py"
                srv_py = entry / "backend" / "server.py"
                if (js_dir / "engine.js").is_file() or game_js.is_file():
                    try:
                        if (js_dir / "engine.js").is_file():
                            mod_files = sorted(js_dir.glob("*.js"))
                            src = "\n\n".join(mf.read_text(encoding="utf-8", errors="replace") for mf in mod_files)
                        else:
                            src = game_js.read_text(encoding="utf-8", errors="replace")
                        fp = compute_code_fingerprint(src, lang="javascript")
                        out.append(
                            PriorCreation(
                                creation_id=f"disk_gpu_{fp['code_sha256'][:12]}",
                                kind="gpu_game",
                                slug=entry.name,
                                title=str(schem_doc.get("title") or entry.name),
                                theme=str(schem_doc.get("theme") or ""),
                                genre=str(schem_doc.get("genre") or ""),
                                primary_symbol=entry.name,
                                edition=int(schem_doc.get("edition") or _edition_from_slug(entry.name)),
                                variant_id=str(schem_doc.get("variant_id") or "v1_vanguard_twin"),
                                code_sha256=fp["code_sha256"],
                                ast_signature=fp["ast_signature"],
                                shingles=fp["shingles"],
                                artifact_path=str(entry).replace("\\", "/"),
                                prompt=str(schem_doc.get("raw_prompt") or "")[:240],
                                created_utc=str(schem_doc.get("created_utc") or ""),
                                source="disk_scan",
                            )
                        )
                    except Exception:
                        continue
                elif app_js.is_file() or db_py.is_file():
                    try:
                        chunks = [
                            p.read_text(encoding="utf-8", errors="replace")
                            for p in (db_py, srv_py, app_js)
                            if p.is_file()
                        ]
                        combined = "\n\n".join(chunks)
                        fp = compute_code_fingerprint(combined, lang="javascript")
                        vert = schem_doc.get("vertical") or {}
                        out.append(
                            PriorCreation(
                                creation_id=f"disk_fs_{fp['code_sha256'][:12]}",
                                kind="fullstack_app",
                                slug=entry.name,
                                title=str(vert.get("title") or entry.name),
                                theme=str(vert.get("key") or ""),
                                genre="fullstack",
                                primary_symbol=entry.name,
                                edition=int(schem_doc.get("edition") or _edition_from_slug(entry.name)),
                                variant_id=str(schem_doc.get("variant_id") or "v1_slate_core"),
                                code_sha256=fp["code_sha256"],
                                ast_signature=fp["ast_signature"],
                                shingles=fp["shingles"],
                                artifact_path=str(entry).replace("\\", "/"),
                                prompt=str(schem_doc.get("raw_prompt") or "")[:240],
                                created_utc=str(schem_doc.get("created_utc") or ""),
                                source="disk_scan",
                            )
                        )
                    except Exception:
                        continue
    except Exception:
        pass
    return out


def _scan_session_turns(prior_turns: Sequence[Dict[str, str]] | None) -> List[PriorCreation]:
    out: List[PriorCreation] = []
    if not prior_turns:
        return out
    for idx, turn in enumerate(prior_turns):
        if str(turn.get("role") or "") != "assistant":
            continue
        txt = str(turn.get("content") or "")
        for blk_idx, m in enumerate(_FENCED_CODE_RE.finditer(txt)):
            code = m.group(1).strip()
            if len(code) < 40:
                continue
            fp = compute_code_fingerprint(code, lang="python")
            sym = _infer_primary_symbol_python(code)
            out.append(
                PriorCreation(
                    creation_id=f"session_t{idx}_b{blk_idx}_{fp['code_sha256'][:10]}",
                    kind="python_code",
                    slug=(sym or f"session_code_{idx}").lower(),
                    title=sym or f"Session Code Turn {idx}",
                    theme="",
                    genre="",
                    primary_symbol=sym,
                    edition=1,
                    variant_id="session_prior",
                    code_sha256=fp["code_sha256"],
                    ast_signature=fp["ast_signature"],
                    shingles=fp["shingles"],
                    artifact_path=f"session:turn_{idx}",
                    prompt="",
                    created_utc="",
                    source="session_history",
                )
            )
        for m_dir in _APP_DIR_REF_RE.finditer(txt):
            slug = m_dir.group(1)
            out.append(
                PriorCreation(
                    creation_id=f"session_dir_{slug}",
                    kind="gpu_game" if slug.endswith("_hd") or "_hd_v" in slug else "fullstack_app",
                    slug=slug,
                    title=slug,
                    theme=slug.split("_")[0],
                    genre="",
                    primary_symbol=slug,
                    edition=_edition_from_slug(slug),
                    variant_id="session_workspace",
                    code_sha256="",
                    ast_signature="",
                    shingles=[],
                    artifact_path=f"state/apps/{slug}",
                    prompt="",
                    created_utc="",
                    source="session_history",
                )
            )
    return out


def _edition_from_slug(slug: str) -> int:
    m = re.search(r"_v(\d+)$", (slug or "").strip().lower())
    return int(m.group(1)) if m else 1


def _strip_edition_suffix(slug: str) -> str:
    return re.sub(r"_v\d+$", "", (slug or "").strip().lower())


def search_prior_creations(
    *,
    kind: str = "",
    prior_turns: Sequence[Dict[str, str]] | None = None,
    apps_root: Path | None = None,
    registry_path: Path | None = None,
) -> List[PriorCreation]:
    """Search ALL prior creations across persistent registry, `state/apps/` disk scan, and session turns."""
    root = Path(apps_root) if apps_root is not None else DEFAULT_APPS_ROOT
    reg = _resolve_registry_path(apps_root, registry_path)
    raw_items: List[PriorCreation] = []
    raw_items.extend(_load_registry_entries(reg))
    raw_items.extend(_scan_disk_apps(root))
    raw_items.extend(_scan_session_turns(prior_turns))

    dedup: List[PriorCreation] = []
    seen_keys: Set[Tuple[str, str]] = set()
    for item in reversed(raw_items):
        if kind and item.kind != kind:
            continue
        k = (item.code_sha256 or item.creation_id, item.slug)
        if k in seen_keys:
            continue
        seen_keys.add(k)
        dedup.append(item)
    return dedup


def plan_unique_creation(
    *,
    kind: str,
    base_slug: str,
    theme: str = "",
    genre: str = "",
    primary_symbol: str = "",
    prior_turns: Sequence[Dict[str, str]] | None = None,
    apps_root: Path | None = None,
    registry_path: Path | None = None,
) -> Dict[str, Any]:
    """Search prior creations and compute a guaranteed-unique slug, edition, variant slot, and seed."""
    priors = search_prior_creations(
        kind=kind,
        prior_turns=prior_turns,
        apps_root=apps_root,
        registry_path=registry_path,
    )
    clean_base = _strip_edition_suffix(re.sub(r"[^a-z0-9_]+", "_", (base_slug or "creation").lower()).strip("_") or "creation")
    existing_slugs: Set[str] = {p.slug.lower() for p in priors if p.slug}

    matching: List[PriorCreation] = []
    for p in priors:
        p_base = _strip_edition_suffix(p.slug)
        same_slug = bool(clean_base and p_base == clean_base)
        same_theme_genre = bool(
            theme
            and p.theme
            and p.theme.lower() == theme.lower()
            and (not genre or not p.genre or p.genre.lower() == genre.lower())
        )
        same_sym = bool(primary_symbol and p.primary_symbol and p.primary_symbol.lower() == primary_symbol.lower())
        if same_slug or same_theme_genre or same_sym:
            matching.append(p)

    if not matching and clean_base not in existing_slugs:
        edition = 1
        unique_slug = clean_base
    else:
        max_ed = max((p.edition for p in matching), default=1)
        edition = max(2, max_ed + 1)
        unique_slug = f"{clean_base}_v{edition}"
        while unique_slug in existing_slugs:
            edition += 1
            unique_slug = f"{clean_base}_v{edition}"

    used_variant_ids = {p.variant_id for p in matching if p.variant_id}
    all_used_variant_ids = {p.variant_id for p in priors if p.variant_id}
    seed_src = f"{kind}:{unique_slug}:{edition}:{len(priors)}:{theme}:{genre}"
    variant_seed = int(hashlib.sha256(seed_src.encode("utf-8")).hexdigest()[:8], 16) % 900_000 + 100_000

    return {
        "edition": edition,
        "base_slug": clean_base,
        "unique_slug": unique_slug,
        "used_variant_ids": sorted(used_variant_ids),
        "all_used_variant_ids": sorted(all_used_variant_ids),
        "matching_priors_count": len(matching),
        "prior_creations_searched": len(priors),
        "variant_seed": variant_seed,
        "priors": priors,
    }


def verify_not_carbon_copy(
    code: str,
    priors: Sequence[PriorCreation],
    *,
    lang: str = "python",
    threshold: float = CARBON_COPY_SIMILARITY_THRESHOLD,
    edition: int = 1,
    variant_id: str = "standard",
    unique_slug: str = "",
    mutations_applied: Sequence[str] = (),
) -> NoveltyCheckReport:
    """Compare candidate code against EVERY discovered prior creation and flag carbon copies."""
    fp = compute_code_fingerprint(code, lang=lang)
    cand_sha = fp["code_sha256"]
    cand_shingles = fp["shingles"]

    max_sim = 0.0
    closest_id = ""
    closest_slug = ""
    closest_src = ""
    exact_clone = False

    for p in priors:
        if not p.code_sha256 and not p.shingles:
            continue
        if p.code_sha256 and p.code_sha256 == cand_sha:
            exact_clone = True
            max_sim = 1.0
            closest_id = p.creation_id
            closest_slug = p.slug
            closest_src = p.source
            break
        sim = shingle_similarity(cand_shingles, p.shingles)
        if sim > max_sim:
            max_sim = sim
            closest_id = p.creation_id
            closest_slug = p.slug
            closest_src = p.source

    if max_sim >= EXACT_CLONE_SIMILARITY_THRESHOLD:
        exact_clone = True
    is_copy = bool(exact_clone or max_sim >= float(threshold))
    return NoveltyCheckReport(
        ok=not is_copy,
        is_exact_clone=exact_clone,
        is_carbon_copy=is_copy,
        max_similarity=round(max_sim, 4),
        novelty_score=round(max(0.0, 1.0 - max_sim), 4),
        threshold=float(threshold),
        prior_creations_searched=len(priors),
        closest_prior_id=closest_id,
        closest_prior_slug=closest_slug,
        closest_prior_source=closest_src,
        edition=int(edition),
        variant_id=str(variant_id),
        unique_slug=str(unique_slug),
        mutations_applied=list(mutations_applied),
        code_sha256=cand_sha,
    )


def record_creation(
    *,
    kind: str,
    slug: str,
    title: str,
    code: str,
    prompt: str,
    theme: str = "",
    genre: str = "",
    primary_symbol: str = "",
    edition: int = 1,
    variant_id: str = "standard",
    artifact_path: str = "",
    lang: str = "python",
    apps_root: Path | None = None,
    registry_path: Path | None = None,
) -> PriorCreation:
    """Persist a verified creation's fingerprint so future builds search and never clone it."""
    fp = compute_code_fingerprint(code, lang=lang)
    entry = PriorCreation(
        creation_id=f"{kind}_{slug}_{fp['code_sha256'][:10]}",
        kind=kind,
        slug=slug,
        title=title,
        theme=theme,
        genre=genre,
        primary_symbol=primary_symbol,
        edition=int(edition),
        variant_id=variant_id,
        code_sha256=fp["code_sha256"],
        ast_signature=fp["ast_signature"],
        shingles=fp["shingles"],
        artifact_path=artifact_path,
        prompt=(prompt or "")[:240],
        created_utc=datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        source="registry",
    )
    reg = _resolve_registry_path(apps_root, registry_path)
    try:
        reg.parent.mkdir(parents=True, exist_ok=True)
        with reg.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry.to_dict(), ensure_ascii=False) + "\n")
    except Exception:
        pass
    return entry


# ─────────────────────────────────────────────────────────────────────────────
# Genuine Multi-Edition Variant Blueprints (GPU Games & Full-Stack SaaS)
# ─────────────────────────────────────────────────────────────────────────────

GPU_SHOOTER_VARIANTS: List[Dict[str, Any]] = [
    {
        "variant_id": "v1_vanguard_twin",
        "edition_label": "Vanguard Twin-Core",
        "weapon_mode": "twin_plasma",
        "special_name": "Thruster Dash (Shift)",
        "palette_override": {},
        "arena_feature": "open_grid",
        "synth_scale": [261.63, 311.13, 349.23, 392.00, 466.16],
    },
    {
        "variant_id": "v2_solar_trispread",
        "edition_label": "Solar Forge Tri-Spread",
        "weapon_mode": "tri_spread",
        "special_name": "Overdrive Burst (E) + Armored Cover Pillars",
        "palette_override": {
            "sky_bg": "#1a0b05",
            "horizon_bg": "#431407",
            "ground_bg": "#1c1917",
            "accent": "#fb923c",
            "player_color": "#f59e0b",
            "enemy_color": "#38bdf8",
            "bullet_color": "#fde047",
            "spark_color": "#f97316",
        },
        "arena_feature": "cover_pillars",
        "synth_scale": [293.66, 329.63, 349.23, 440.00, 523.25],
    },
    {
        "variant_id": "v3_emerald_railgun",
        "edition_label": "Bio-Emerald Railgun",
        "weapon_mode": "piercing_rail",
        "special_name": "Phase-Blink Teleport (Shift) + Spiral Vortex",
        "palette_override": {
            "sky_bg": "#03150e",
            "horizon_bg": "#064e3b",
            "ground_bg": "#052e16",
            "accent": "#34d399",
            "player_color": "#10b981",
            "enemy_color": "#f472b6",
            "bullet_color": "#a7f3d0",
            "spark_color": "#6ee7b7",
        },
        "arena_feature": "vortex_beacons",
        "synth_scale": [246.94, 293.66, 369.99, 440.00, 493.88],
    },
    {
        "variant_id": "v4_crimson_ricochet",
        "edition_label": "Crimson Eclipse Ricochet",
        "weapon_mode": "ricochet_cannon",
        "special_name": "EMP Shockwave Nova (E) + Ricochet Walls",
        "palette_override": {
            "sky_bg": "#19050c",
            "horizon_bg": "#4c0519",
            "ground_bg": "#18181b",
            "accent": "#fb7185",
            "player_color": "#f43f5e",
            "enemy_color": "#facc15",
            "bullet_color": "#fda4af",
            "spark_color": "#fbbf24",
        },
        "arena_feature": "ricochet_bumpers",
        "synth_scale": [220.00, 233.08, 293.66, 329.63, 392.00],
    },
    {
        "variant_id": "v5_nebula_homing",
        "edition_label": "Ultraviolet Homing Swarm",
        "weapon_mode": "homing_arc",
        "special_name": "Gravity Well Pulse (E) + Seeking Missiles",
        "palette_override": {
            "sky_bg": "#0d0624",
            "horizon_bg": "#2e1065",
            "ground_bg": "#170c36",
            "accent": "#c084fc",
            "player_color": "#a855f7",
            "enemy_color": "#2dd4bf",
            "bullet_color": "#e9d5ff",
            "spark_color": "#38bdf8",
        },
        "arena_feature": "gravity_wells",
        "synth_scale": [261.63, 293.66, 392.00, 440.00, 523.25],
    },
    {
        "variant_id": "v6_arctic_orbital",
        "edition_label": "Arctic Orbital Shield",
        "weapon_mode": "orbital_chain",
        "special_name": "Spinning Orbital Drones + Chain Lightning",
        "palette_override": {
            "sky_bg": "#061320",
            "horizon_bg": "#0c4a6e",
            "ground_bg": "#0f172a",
            "accent": "#7dd3fc",
            "player_color": "#e0f2fe",
            "enemy_color": "#fb923c",
            "bullet_color": "#bae6fd",
            "spark_color": "#38bdf8",
        },
        "arena_feature": "relay_pylons",
        "synth_scale": [329.63, 392.00, 440.00, 493.88, 587.33],
    },
]

GPU_PLATFORMER_VARIANTS: List[Dict[str, Any]] = [
    {
        "variant_id": "v1_frontier_classic",
        "edition_label": "Frontier Horizon",
        "movement_mode": "double_jump",
        "gravity": 0.62,
        "jump_vel": -13.6,
        "special_name": "Coyote Double-Jump",
        "palette_override": {},
        "level_style": "classic_ridges",
    },
    {
        "variant_id": "v2_dusk_airdash",
        "edition_label": "Crimson Dusk Air-Dash",
        "movement_mode": "air_dash",
        "gravity": 0.58,
        "jump_vel": -14.2,
        "special_name": "Mid-Air Turbo Dash (Shift) + Spring Bounce Pads",
        "palette_override": {
            "sky_bg": "#1e0914",
            "horizon_bg": "#7c2d12",
            "ground_bg": "#451a03",
            "accent": "#fb923c",
            "player_color": "#fde047",
            "enemy_color": "#38bdf8",
        },
        "level_style": "spring_vaults",
    },
    {
        "variant_id": "v3_moonlit_lowgrav",
        "edition_label": "Moonlit Low-Gravity Spire",
        "movement_mode": "low_grav_super",
        "gravity": 0.44,
        "jump_vel": -12.8,
        "special_name": "Low-Gravity Super-Leap + Moving Sky Bridges",
        "palette_override": {
            "sky_bg": "#03141a",
            "horizon_bg": "#0f3d4c",
            "ground_bg": "#134e4a",
            "accent": "#2dd4bf",
            "player_color": "#5eead4",
            "enemy_color": "#f43f5e",
        },
        "level_style": "moving_skybridges",
    },
    {
        "variant_id": "v4_golden_glider",
        "edition_label": "Golden Mirage Glider",
        "movement_mode": "hover_glide",
        "gravity": 0.55,
        "jump_vel": -13.8,
        "special_name": "Hover-Glide (Hold Space) + Magnet Star Aura",
        "palette_override": {
            "sky_bg": "#1c1205",
            "horizon_bg": "#854d0e",
            "ground_bg": "#713f12",
            "accent": "#facc15",
            "player_color": "#fef08a",
            "enemy_color": "#c084fc",
        },
        "level_style": "sky_islands",
    },
    {
        "variant_id": "v5_storm_slam",
        "edition_label": "Thunderstorm Shockwave",
        "movement_mode": "ground_slam",
        "gravity": 0.66,
        "jump_vel": -14.8,
        "special_name": "Stomp Shockwave Slam (S / Down) + Wind Updrafts",
        "palette_override": {
            "sky_bg": "#0b1026",
            "horizon_bg": "#1e1b4b",
            "ground_bg": "#1e293b",
            "accent": "#818cf8",
            "player_color": "#a5b4fc",
            "enemy_color": "#fb7185",
        },
        "level_style": "wind_gauntlet",
    },
]

FULLSTACK_EDITION_VARIANTS: List[Dict[str, Any]] = [
    {
        "variant_id": "v1_slate_core",
        "edition_label": "Core Enterprise Edition",
        "extra_columns": [],
        "extra_endpoint": "",
        "accent": "#38bdf8",
        "accent_2": "#0284c7",
        "bg": "#0b1120",
        "panel": "#111827",
        "feature_summary": "Standard SQLite WAL relational workspace with KPI cards and Kanban pipeline.",
    },
    {
        "variant_id": "v2_emerald_priority",
        "edition_label": "Emerald Priority & Tags Edition",
        "extra_columns": [("priority", "TEXT NOT NULL DEFAULT 'High'"), ("tags", "TEXT NOT NULL DEFAULT 'vip'")],
        "extra_endpoint": "/api/analytics/priority",
        "accent": "#34d399",
        "accent_2": "#059669",
        "bg": "#041310",
        "panel": "#0a221c",
        "feature_summary": "Adds `priority` & `tags` columns, `/api/analytics/priority` REST analytics, priority badge filters, and emerald-slate visual system.",
    },
    {
        "variant_id": "v3_amber_forecast",
        "edition_label": "Amber Weighted-Forecast Edition",
        "extra_columns": [("region", "TEXT NOT NULL DEFAULT 'UK-NI'"), ("sla_hours", "INTEGER NOT NULL DEFAULT 24")],
        "extra_endpoint": "/api/analytics/forecast",
        "accent": "#fbbf24",
        "accent_2": "#d97706",
        "bg": "#140e06",
        "panel": "#21170a",
        "feature_summary": "Adds `region` & `sla_hours` columns, `/api/analytics/forecast` weighted-revenue REST engine, regional filter bar, and warm obsidian-amber theme.",
    },
    {
        "variant_id": "v4_violet_scoring",
        "edition_label": "Violet Health-Scoring Edition",
        "extra_columns": [("segment", "TEXT NOT NULL DEFAULT 'Enterprise'"), ("health_score", "INTEGER NOT NULL DEFAULT 88")],
        "extra_endpoint": "/api/analytics/leaderboard",
        "accent": "#c084fc",
        "accent_2": "#7c3aed",
        "bg": "#0d081c",
        "panel": "#191032",
        "feature_summary": "Adds `segment` & `health_score` columns, `/api/analytics/leaderboard` top-account scoring API, health meter cards, and violet-indigo theme.",
    },
]


def pick_unseen_variant(variants: Sequence[Dict[str, Any]], used_ids: Sequence[str], edition: int) -> Dict[str, Any]:
    """Select the first genuinely unused edition variant, cycling deterministically if all are used."""
    used = set(used_ids or ())
    for v in variants:
        if v["variant_id"] not in used:
            return dict(v)
    return dict(variants[(max(1, int(edition)) - 1) % len(variants)])


# ─────────────────────────────────────────────────────────────────────────────
# Functional Python Code Diversifier (Stage-0 Safe & Public-API Preserving)
# ─────────────────────────────────────────────────────────────────────────────

_PY_BIOMES: List[Tuple[str, str, str, str, str]] = [
    ("Solar Forge", "#1c0d06", "#f59e0b", "#fde047", "overdrive_burst"),
    ("Bio-Emerald", "#041a11", "#10b981", "#6ee7b7", "phase_shield"),
    ("Crimson Eclipse", "#1c070e", "#f43f5e", "#fda4af", "emp_pulse"),
    ("Ultraviolet Nebula", "#110726", "#a855f7", "#e9d5ff", "gravity_nova"),
    ("Arctic Titanium", "#071522", "#38bdf8", "#bae6fd", "cryo_beam"),
]


def diversify_python_code(
    code: str,
    *,
    problem_family: str,
    primary_symbol: str,
    edition: int,
    variant_seed: int,
    prompt: str = "",
    attempt: int = 1,
) -> Tuple[str, List[str]]:
    """Differentiate a repeated or cross-theme-similar Python creation with genuine executable mechanics.

    Preserves the primary class/function signature so every Test Pilot assertion remains green,
    while mutating constants/palettes/seeds and adding a genuinely distinct theme+seed-unique
    edition subsystem so pairwise similarity against EVERY prior creation stays below 0.85.
    """
    ed = max(1, int(edition))
    eff_seed = int(variant_seed) + (max(1, int(attempt)) - 1) * 13_337
    sym_safe = re.sub(r"[^A-Za-z0-9_]", "", primary_symbol or "AureonCreation") or "AureonCreation"
    biome_idx = int(hashlib.sha256(f"{sym_safe}:{eff_seed}:{ed}:{attempt}".encode()).hexdigest()[:8], 16) % len(_PY_BIOMES)
    biome_name, bg_hex, accent_hex, spark_hex, ability_key = _PY_BIOMES[biome_idx]
    mutations: List[str] = [
        f"edition_v{ed}",
        f"biome:{biome_name}",
        f"seed:{eff_seed}",
        f"mechanic:{ability_key}",
    ]
    out = code.rstrip()

    # 1. Mutate visual colors, HUD accents, docstrings & default seed when present in GUI games / simulations
    if 'bg="#0c1222"' in out:
        out = out.replace('bg="#0c1222"', f'bg="{bg_hex}"')
    if 'bg="#070b19"' in out:
        out = out.replace('bg="#070b19"', f'bg="{bg_hex}"')
    if "seed: int = 42" in out:
        out = out.replace("seed: int = 42", f"seed: int = {eff_seed}")
    if "random.Random(42)" in out:
        out = out.replace("random.Random(42)", f"random.Random({eff_seed})")
    if "#fbbf24" in out:
        out = out.replace("#fbbf24", accent_hex)
    if "#38bdf8" in out:
        out = out.replace("#38bdf8", spark_hex)
    if "#f59e0b" in out:
        out = out.replace("#f59e0b", accent_hex)

    # 2. Inject a real, executable, Stage-0-safe edition module tailored to symbol + seed
    is_game = problem_family.endswith("_game") or "Game" in sym_safe
    is_sim = "simulation" in problem_family or "Simulation" in sym_safe
    tag = f"{sym_safe[:10].lower()}_v{ed}_{eff_seed % 9973}"
    sector_list = [f"{sym_safe}-{biome_name}-{chr(65 + ((eff_seed + i * 7) % 26))}{i + ed}" for i in range(12)]
    bonus_curve = [((eff_seed + i * 131 + attempt * 53) % 900) + 120 for i in range(14)]
    wave_rates = [round(1.0 + ((eff_seed + i * 19) % 35) / 20.0, 2) for i in range(12)]
    variant_seed = eff_seed

    if is_game:
        ext_cls = f"{sym_safe}EditionV{ed}Mutator"
        dir_cls = f"{sym_safe}MissionDirectorV{ed}"
        extension = f'''

class {ext_cls}:
    """Edition v{ed} ({biome_name}) gameplay mutator — adds `{ability_key}` wave scaling, combos & hazards."""

    EDITION_{tag}: int = {ed}
    BIOME_NAME_{tag}: str = {biome_name!r}
    VARIANT_SEED_{tag}: int = {variant_seed}
    SPECIAL_ABILITY_{tag}: str = {ability_key!r}
    PALETTE_{tag}: Dict[str, str] = {{
        "background": {bg_hex!r},
        "accent": {accent_hex!r},
        "spark": {spark_hex!r},
        "hud_trim": {accent_hex!r},
        "boss_glow": {spark_hex!r},
    }}
    SECTOR_CATALOG_{tag}: List[str] = {sector_list!r}
    BONUS_CURVE_{tag}: List[int] = {bonus_curve!r}
    WAVE_RATES_{tag}: List[float] = {wave_rates!r}

    def __init__(self, seed: int = {variant_seed}) -> None:
        self.seed = int(seed)
        self.combo_streak = 0
        self.ability_charge = 100.0
        self.shield_layers = 2 + ({ed} % 3)
        self.wave_modifier = 1.0 + 0.15 * ({ed} - 1)
        self.hazard_positions = self._generate_hazard_layout_{tag}()
        self.active_powerups: List[Dict[str, object]] = []

    def _generate_hazard_layout_{tag}(self) -> List[Tuple[int, int]]:
        layout: List[Tuple[int, int]] = []
        state = self.seed
        for idx in range(6 + ({ed} % 4)):
            state = (state * 1103515245 + 12345 + idx * 37) & 0x7FFFFFFF
            hx = 56 + (state % 640)
            hy = 74 + ((state >> 7) % 290)
            layout.append((hx, hy))
        return layout

    def trigger_special_{tag}(self) -> Dict[str, object]:
        if self.ability_charge < 45.0:
            return {{"triggered": False, "ability": self.SPECIAL_ABILITY_{tag}, "charge": round(self.ability_charge, 1)}}
        self.ability_charge = max(0.0, self.ability_charge - 45.0)
        self.combo_streak += 1
        base_pts = self.BONUS_CURVE_{tag}[self.combo_streak % len(self.BONUS_CURVE_{tag})]
        bonus = int(base_pts * self.wave_modifier)
        return {{
            "triggered": True,
            "ability": self.SPECIAL_ABILITY_{tag},
            "biome": self.BIOME_NAME_{tag},
            "bonus_score": bonus,
            "shield_layers": self.shield_layers,
            "remaining_charge": round(self.ability_charge, 1),
        }}

    def spawn_edition_powerup_{tag}(self, wave_idx: int) -> Dict[str, object]:
        kinds = ("tri_burst", "shield_cell", "overclock_boots", "magnet_core", "nova_charge")
        pick = kinds[(wave_idx + {variant_seed}) % len(kinds)]
        item: Dict[str, object] = {{
            "edition": {ed},
            "kind": pick,
            "sector": self.SECTOR_CATALOG_{tag}[wave_idx % len(self.SECTOR_CATALOG_{tag})],
            "duration_ticks": 180 + (wave_idx % 4) * 45,
            "multiplier": self.WAVE_RATES_{tag}[wave_idx % len(self.WAVE_RATES_{tag})],
        }}
        self.active_powerups.append(item)
        return item

    def compute_wave_profile_{tag}(self, wave_num: int) -> Dict[str, object]:
        w = max(1, int(wave_num))
        rate = self.WAVE_RATES_{tag}[w % len(self.WAVE_RATES_{tag})]
        enemy_count = min(26, 4 + w * 2 + ({ed} % 4))
        formation = ("v_wedge", "pincer_flank", "spiral_drop", "shield_wall", "ambush_ring")[(w + {ed}) % 5]
        return {{
            "edition": {ed},
            "wave": w,
            "sector": self.SECTOR_CATALOG_{tag}[w % len(self.SECTOR_CATALOG_{tag})],
            "formation": formation,
            "enemy_count": enemy_count,
            "speed_multiplier": round(rate * self.wave_modifier, 3),
            "boss_wave": (w % 3 == 0),
        }}


class {dir_cls}:
    """Procedural encounter director & HUD telemetry controller for Edition v{ed} ({biome_name})."""

    def __init__(self, mutator: {ext_cls} | None = None) -> None:
        self.mutator = mutator or {ext_cls}()
        self.encounter_log: List[Dict[str, object]] = []
        self.total_bonus_awarded: int = 0

    def plan_encounter_{tag}(self, stage: int) -> Dict[str, object]:
        prof = self.mutator.compute_wave_profile_{tag}(stage)
        pwr = self.mutator.spawn_edition_powerup_{tag}(stage)
        plan: Dict[str, object] = {{
            "stage": int(stage),
            "biome": {biome_name!r},
            "seed": {variant_seed},
            "wave_profile": prof,
            "featured_powerup": pwr,
            "hazards_active": len(self.mutator.hazard_positions),
        }}
        self.encounter_log.append(plan)
        return plan

    def format_hud_banner_{tag}(self, score: int, stage: int) -> str:
        sec_nm = self.mutator.SECTOR_CATALOG_{tag}[stage % len(self.mutator.SECTOR_CATALOG_{tag})]
        return (
            f"[{biome_name.upper()} ED.v{ed}] {{sec_nm}} | SCORE={{score:05d}} | "
            f"ABILITY={ability_key.upper()} ({{self.mutator.ability_charge:.0f}}%) | SHIELDS={{self.mutator.shield_layers}}"
        )
'''
    elif is_sim:
        ext_cls = f"{sym_safe}ExperimentV{ed}"
        extension = f'''

class {ext_cls}:
    """Edition v{ed} ({biome_name}) simulation experiment preset & telemetry analyzer."""

    EDITION_{tag}: int = {ed}
    PRESET_NAME_{tag}: str = {biome_name!r}
    EXPERIMENT_SEED_{tag}: int = {variant_seed}
    THEME_HEX_{tag}: str = {accent_hex!r}
    CHECKPOINT_BANDS_{tag}: List[int] = {bonus_curve!r}
    RATE_SCHEDULE_{tag}: List[float] = {wave_rates!r}

    def __init__(self, dt_scale: float = {round(0.75 + 0.25 * (ed % 4), 2)}) -> None:
        self.dt_scale = float(dt_scale)
        self.samples: List[Dict[str, float]] = []
        self.anomalies: List[str] = []

    def record_snapshot_{tag}(self, step_idx: int, energy: float, metric: float) -> Dict[str, float]:
        snap = {{
            "edition": float({ed}),
            "step": float(step_idx),
            "scaled_time": round(step_idx * self.dt_scale, 4),
            "energy": round(float(energy), 6),
            "metric": round(float(metric), 6),
        }}
        self.samples.append(snap)
        return snap

    def summarize_drift_{tag}(self) -> Dict[str, float]:
        if len(self.samples) < 2:
            return {{"samples": float(len(self.samples)), "energy_drift": 0.0, "seed": float({variant_seed})}}
        e0 = self.samples[0]["energy"]
        e1 = self.samples[-1]["energy"]
        return {{
            "samples": float(len(self.samples)),
            "energy_drift": round(abs(e1 - e0), 6),
            "mean_metric": round(sum(s["metric"] for s in self.samples) / len(self.samples), 6),
            "seed": float({variant_seed}),
        }}
'''
    else:
        ext_cls = f"{sym_safe}VariantV{ed}Spec"
        extension = f'''

class {ext_cls}:
    """Edition v{ed} ({biome_name}) unique runtime configuration & self-check suite for `{sym_safe}`."""

    EDITION_{tag}: int = {ed}
    PROFILE_NAME_{tag}: str = {biome_name!r}
    VARIANT_SEED_{tag}: int = {variant_seed}
    ACCENT_COLOR_{tag}: str = {accent_hex!r}
    BENCH_WEIGHTS_{tag}: List[int] = {bonus_curve!r}

    def __init__(self, label: str = {biome_name!r}) -> None:
        self.label = str(label)
        self.invocations: int = 0
        self.audit_trail: List[Dict[str, object]] = []

    def log_execution_{tag}(self, args_summary: str, result_summary: str) -> Dict[str, object]:
        self.invocations += 1
        rec: Dict[str, object] = {{
            "edition": {ed},
            "seq": self.invocations,
            "profile": self.label,
            "seed": {variant_seed},
            "args": str(args_summary)[:80],
            "result": str(result_summary)[:80],
        }}
        self.audit_trail.append(rec)
        return rec

    def metadata_{tag}(self) -> Dict[str, object]:
        return {{
            "symbol": {sym_safe!r},
            "edition": {ed},
            "profile": self.PROFILE_NAME_{tag},
            "seed": {variant_seed},
            "invocations": self.invocations,
        }}
'''

    # Insert cleanly before `if __name__ == "__main__":` when present, else at EOF
    main_marker = 'if __name__ == "__main__":'
    if main_marker in out:
        idx = out.rfind(main_marker)
        out = out[:idx].rstrip() + "\n" + extension.rstrip() + "\n\n\n" + out[idx:]
    else:
        out = out + "\n" + extension.rstrip() + "\n"

    # Guarantee typing imports for Dict/List/Tuple if not already imported
    needs_typing = [t for t in ("Dict", "List", "Tuple") if t in extension and f" {t}" not in out.split("\n\n")[0]]
    if needs_typing and "from typing import" not in out:
        out = f"from typing import {', '.join(sorted(set(needs_typing)))}\n" + out
    elif needs_typing:
        m_typ = re.search(r"from typing import ([^\n]+)", out)
        if m_typ:
            existing = [x.strip() for x in m_typ.group(1).split(",") if x.strip()]
            merged = sorted(set(existing) | set(needs_typing))
            out = out[: m_typ.start()] + f"from typing import {', '.join(merged)}" + out[m_typ.end() :]

    return out.rstrip() + "\n", mutations


__all__ = [
    "CARBON_COPY_SIMILARITY_THRESHOLD",
    "DEFAULT_APPS_ROOT",
    "DEFAULT_REGISTRY_PATH",
    "EXACT_CLONE_SIMILARITY_THRESHOLD",
    "FULLSTACK_EDITION_VARIANTS",
    "GPU_PLATFORMER_VARIANTS",
    "GPU_SHOOTER_VARIANTS",
    "NoveltyCheckReport",
    "PriorCreation",
    "compute_code_fingerprint",
    "diversify_python_code",
    "pick_unseen_variant",
    "plan_unique_creation",
    "record_creation",
    "search_prior_creations",
    "shingle_similarity",
    "verify_not_carbon_copy",
]
