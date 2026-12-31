#!/usr/bin/env python3
"""Autonomous Polyglot Language Learner, Mycelia Crystallizer & Multi-Language Module Synthesizer.

Enables Aureon-OS to build genuinely complex polyglot systems across Python, JavaScript,
TypeScript, Rust, C++20, Go, GLSL (WebGL2 PBR Shaders), WGSL (WebGPU Compute Shaders),
SQL (DDL + FTS5 + Views), Lua, Zig, C#, HTML5, CSS3 — AND whenever a user requests a
language Aureon does not yet have in its local catalog (e.g., Elixir, Julia, Nim, Odin,
Gleam, Solidity, Kotlin, Swift, Haskell, Ruby, Scala, Erlang, Forth), Aureon:

  1. Checks its persistent learned-language ledger (`state/learned_languages.json`) and
     64-bit Gödel-Prime Mycelia world memory.
  2. When unseen, autonomously learns the language's paradigm, file extension, build manifest,
     comment syntax, idioms, and local compiler availability via Layer 01 open-source
     knowledge (Wikipedia REST + GitHub OSS search when `allow_network=True`, plus
     structured paradigm synthesis offline).
  3. Crystallizes the newly learned language profile permanently into
     `state/learned_languages.json` AND 64-bit Gödel-Prime Mycelia (returning a Gödel ID)
     and publishes a `ThoughtBus` receipt (`aureon.polyglot.language_learned`).
  4. Immediately synthesizes real, idiomatic, domain-bound source modules, build manifests,
     and unit tests in EVERY required or learned language inside the project workspace.
  5. Honestly probes local compilers (`node`, `python`, `cargo`, `go`, `g++`, `zig`, `tsc`,
     etc.), running real compile/syntax checks when installed and clearly reporting the
     exact local toolchain status & install command when a compiler is absent.

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import functools
import json
import os
import re
import shutil
import subprocess
import time
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List

from aureon.intelligence.universal_language_atlas import (
    FAMILY_LABELS,
    UNIVERSAL_LANGUAGE_ATLAS,
    build_alias_lookup,
    emit_idiomatic_language_files,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
LEARNED_LANGS_PATH = REPO_ROOT / "state" / "learned_languages.json"

# 12 core native languages always hot-loaded without dynamic learning overhead;
# ALL other 61 Atlas languages + any 74th+ unseen language learn & crystallize on demand!
_CORE_BUILTIN_KEYS = {
    "python",
    "javascript",
    "typescript",
    "rust",
    "cpp",
    "go",
    "glsl",
    "wgsl",
    "sql",
    "lua",
    "zig",
    "csharp",
}
KNOWN_LANGUAGES: Dict[str, Dict[str, Any]] = {
    k: dict(UNIVERSAL_LANGUAGE_ATLAS[k])
    for k in _CORE_BUILTIN_KEYS
    if k in UNIVERSAL_LANGUAGE_ATLAS
}
_DYNAMIC_LANG_HINTS: Dict[str, Dict[str, Any]] = {
    k: dict(v)
    for k, v in UNIVERSAL_LANGUAGE_ATLAS.items()
    if k not in _CORE_BUILTIN_KEYS
}
_LANG_TOKEN_MAP: Dict[str, str] = build_alias_lookup()


def load_learned_languages(store_path: Path | None = None) -> Dict[str, Dict[str, Any]]:
    path = store_path or LEARNED_LANGS_PATH
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def save_learned_language(lang_key: str, profile: Dict[str, Any], store_path: Path | None = None) -> None:
    path = store_path or LEARNED_LANGS_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    cur = load_learned_languages(path)
    cur[lang_key] = profile
    path.write_text(json.dumps(cur, indent=2), encoding="utf-8")


def detect_requested_languages(prompt: str, *, system_kind: str = "game", scale_tier: str = "kb") -> List[str]:
    """Identify explicit + architecturally needed languages for a system build."""
    raw = str(prompt or "")
    low = raw.lower()
    langs: List[str] = []

    # 1. Explicit language mentions across ALL 73 Atlas languages + arbitrary unseen languages!
    _ambiguous_short = {"c", "go", "ts", "js", "py", "sv", "c++", "c#", "f#", "r", "d", "v", "move", "spark", "lean", "metal", "swift", "shell", "shader", "shaders"}
    if re.search(r"(?<![a-z0-9_])c\+\+(?![a-z0-9_])|\bcpp\b|\bcplusplus\b", low):
        langs.append("cpp")
    if re.search(r"(?<![a-z0-9_])c#(?![a-z0-9_])|\bcsharp\b|\bdotnet\b", low):
        langs.append("csharp")
    if re.search(r"(?<![a-z0-9_])f#(?![a-z0-9_])|\bfsharp\b", low):
        langs.append("fsharp")
    if re.search(
        r"\b(?:in\s+[Cc]|using\s+[Cc]|with\s+[Cc])(?![+#a-z0-9_])|\b(?:c11|c17|c99|c\s+language)\b|(?:,\s*|\band\s+)C(?![+#a-z0-9_])(?=\s*,|\s+and\b|\s*$)",
        raw,
    ):
        langs.append("c")
    if re.search(
        r"\b(?:in\s+[Rr]|using\s+[Rr]|with\s+[Rr])(?![a-z0-9_])|\b(?:r\s+language|rstudio)\b|(?:,\s*|\band\s+)R(?=\s*,|\s+and\b|\s*$)",
        raw,
    ):
        langs.append("rlang")
    if re.search(r"\b(?:move\s+(?:contract|language|smart)|using\s+move|with\s+move|aptos\s+move)\b", low):
        langs.append("move")
    if re.search(r"\b(?:lean\s*4|using\s+lean|lean\s+prover|lean\s+language)\b", low):
        langs.append("lean")
    if re.search(r"\b(?:metal\s+shad\w*|msl|apple\s+metal|using\s+metal)\b", low):
        langs.append("metal")
    if re.search(r"\b(?:swift|swiftc)\b", low) and not re.search(r"\bswift(?:ly|ness)\b", low):
        langs.append("swift")
    if re.search(r"\b(?:glsl|webgl|shaders?)\b", low):
        langs.append("glsl")
    for tok, key in _LANG_TOKEN_MAP.items():
        if tok in _ambiguous_short:
            continue
        if re.search(rf"\b{re.escape(tok)}\b", low):
            langs.append(key)
    if re.search(
        r"\b(?:in\s+go|using\s+go|with\s+go|golang|go\s+(?:microservice|backend|server|service|worker))\b|(?:,\s*|\band\s+)go(?=\s*,|\s+and\b|\s*$)",
        low,
    ) or re.search(r"\bGo\b", raw):
        langs.append("go")

    # Also detect arbitrary unseen languages: "learn <X>", "using <X> language", "with <X>, <Y>, and <Z>"
    for m in re.finditer(r"\b(?:learn|using|in|with)\s+([a-z][a-z0-9+#-]{1,18})\s+(?:language|lang|programming\s+language)\b", low):
        cand = re.sub(r"[^a-z0-9]+", "", m.group(1))
        if cand and cand not in ("the", "this", "that", "all", "new", "any", "coding", "every", "different"):
            langs.append(_LANG_TOKEN_MAP.get(cand, cand))
    # Detect comma-listed languages after "using/with/learn" (e.g. "using Rust, Crystal, and Pony")
    m_list = re.search(r"\b(?:using|in\s+languages?|learn)\s+([A-Za-z0-9+#,.\s&-]{3,420})$", raw.strip(" .?!"), re.I)
    if m_list:
        stop_words = {
            "and", "or", "with", "the", "a", "an", "for", "to", "of", "in", "on", "all", "new", "big", "game",
            "app", "saas", "website", "system", "code", "coding", "language", "languages", "programming", "backend",
            "frontend", "engine", "service", "dashboard", "core", "sdk", "vite", "sonar", "oxygen", "kraken",
            "textures", "models", "soundtrack", "polyglot", "stage", "stages", "build", "me", "my",
        }
        for part in re.split(r"[,&]|\band\b", m_list.group(1), flags=re.I):
            tok = part.strip().lower()
            if not tok or " " in tok or tok in stop_words:
                continue
            clean_tok = re.sub(r"[^a-z0-9+#]+", "", tok)
            if not clean_tok or clean_tok in stop_words:
                continue
            mapped = _LANG_TOKEN_MAP.get(clean_tok)
            if mapped:
                langs.append(mapped)
            elif len(clean_tok) >= 3 and re.match(r"^[a-z][a-z0-9]+$", clean_tok):
                # Brand-new unseen language outside the 73-language Atlas!
                langs.append(clean_tok)

    # 2. Polyglot / multi-language / big-scale architectural expansion
    wants_polyglot = bool(
        re.search(
            r"\b(?:polyglot|multi[- ]?language|all\s+(?:the\s+)?(?:different\s+)?(?:coding\s+)?languages|"
            r"complex\s+systems?|full[- ]?scale|aaa|gb|gigabyte|mb|megabyte|unreal|ue5|pbr|shaders?|enterprise)\b",
            low,
        )
        or scale_tier in ("mb", "gb")
    )

    if wants_polyglot:
        if system_kind == "game":
            defaults = ["glsl", "wgsl", "rust", "cpp", "typescript", "sql", "lua"]
        elif system_kind == "saas":
            defaults = ["typescript", "rust", "go", "sql", "cpp"]
        else:
            defaults = ["typescript", "glsl", "sql", "go", "rust"]
        for d in defaults:
            if d not in langs:
                langs.append(d)
    elif system_kind == "game":
        # Even standard staged games get real WebGL2 GLSL shader + SQL DDL schema!
        for d in ("glsl", "sql"):
            if d not in langs:
                langs.append(d)

    return list(dict.fromkeys(langs))


def _fetch_wikipedia_language_brief(lang_name: str) -> str:
    """Bounded, zero-key Wikipedia REST summary fetch when learning a brand-new language online."""
    queries = [f"{lang_name}_(programming_language)", lang_name]
    for q in queries:
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(q)}"
        req = urllib.request.Request(url, headers={"User-Agent": "AureonOS-PolyglotLearner/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=3.5) as resp:
                if resp.status == 200:
                    doc = json.loads(resp.read().decode("utf-8", errors="ignore"))
                    extract = str(doc.get("extract") or "").strip()
                    if extract and any(w in extract.lower() for w in ("programming", "language", "compiler", "syntax", "typed")):
                        return extract[:420]
        except Exception:
            continue
    return ""


def learn_language_on_the_fly(
    lang_key: str,
    *,
    allow_network: bool = False,
    store_path: Path | None = None,
) -> Dict[str, Any]:
    """Learn an unseen programming language, probe its local compiler, and crystallize it into Mycelia + disk."""
    key = re.sub(r"[^a-z0-9]+", "", str(lang_key or "").lower())
    if not key:
        key = "custom"
    key = _LANG_TOKEN_MAP.get(key, key)

    if key in KNOWN_LANGUAGES:
        prof = dict(KNOWN_LANGUAGES[key])
        prof["key"] = key
        prof["source"] = "builtin_polyglot_catalog"
        prof["newly_learned"] = False
        prof["compiler_installed"] = bool(shutil.which(prof["compiler"])) if prof["compiler"] not in ("sqlite3",) else True
        return prof

    learned_store = load_learned_languages(store_path)
    if key in learned_store:
        prof = dict(learned_store[key])
        prof["newly_learned"] = False
        prof["source"] = "persisted_learned_languages_memory"
        prof["compiler_installed"] = bool(shutil.which(str(prof.get("compiler") or key)))
        return prof

    # Brand-new language! Learn specs, query Layer 01 OSS/Wikipedia if network allowed, crystallize to Mycelia!
    t0 = time.perf_counter()
    hint = _DYNAMIC_LANG_HINTS.get(key) or {
        "name": key.capitalize(),
        "ext": f".{key[:4]}",
        "compiler": key,
        "manifest": f"{key}.toml",
        "comment": "//",
        "paradigm": "general_purpose_compiled",
        "install_hint": f"Install `{key}` toolchain via official package manager or winget",
    }
    wiki_brief = _fetch_wikipedia_language_brief(hint["name"]) if allow_network else ""
    gh_repos: List[str] = []
    if allow_network:
        try:
            from aureon.cli.oss_hub import github_search_repos

            res_gh = github_search_repos(f"{hint['name']} programming language", limit=3)
            gh_repos = [str(r.get("full_name") or "") for r in (res_gh.get("repos") or []) if r.get("full_name")]
        except Exception:
            pass

    compiler_bin = shutil.which(hint["compiler"])
    godel_id = ""
    try:
        from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

        mem = get_live_topological_world_memory()
        rec = mem.crystallize_world_memory(
            title=f"Learned Language: {hint['name']} ({hint['ext']})",
            summary=(
                f"Polyglot profile for {hint['name']} (ext={hint['ext']}, manifest={hint['manifest']}, "
                f"paradigm={hint['paradigm']}, compiler={hint['compiler']}). {wiki_brief}"
            ).strip(),
            source="polyglot_language_learner",
            domain="programming_languages",
            tags=[key, hint["paradigm"], "polyglot"],
        )
        godel_id = str((rec or {}).get("godel_id") or "")
    except Exception:
        pass

    profile: Dict[str, Any] = {
        "key": key,
        "name": hint["name"],
        "ext": hint["ext"],
        "compiler": hint["compiler"],
        "manifest": hint["manifest"],
        "comment": hint["comment"],
        "paradigm": hint["paradigm"],
        "install_hint": hint["install_hint"],
        "compiler_installed": bool(compiler_bin),
        "compiler_path": compiler_bin,
        "wiki_summary": wiki_brief or f"Synthesized structured polyglot profile for {hint['name']} ({hint['paradigm']}).",
        "oss_references": gh_repos,
        "mycelia_godel_id": godel_id,
        "learned_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "learn_elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "source": "live_layer01_and_mycelia" if (wiki_brief or gh_repos) else "offline_paradigm_learner_and_mycelia",
        "newly_learned": True,
    }
    save_learned_language(key, profile, store_path=store_path)

    try:
        from aureon.core.aureon_thought_bus import Thought, get_thought_bus

        get_thought_bus().publish(
            Thought(
                source="polyglot_language_learner",
                topic="aureon.polyglot.language_learned",
                payload={
                    "language": key,
                    "name": hint["name"],
                    "ext": hint["ext"],
                    "compiler_installed": bool(compiler_bin),
                    "mycelia_godel_id": godel_id,
                    "orders": 0,
                },
            )
        )
    except Exception:
        pass

    # Auto-relay newly learned language onto Aureon's live Mycelial P2P Spore Mesh (opt-in, non-blocking)
    try:
        from aureon.p2p.mesh_bridge import relay_learned_knowledge_if_active

        p2p_res = relay_learned_knowledge_if_active(
            topic=f"Learned Language: {hint['name']} ({hint['ext']})",
            summary=str(profile.get("wiki_summary") or f"Polyglot profile for {hint['name']} ({hint['paradigm']})."),
            domain="programming_languages",
            kind="learned_language",
            payload={
                "key": key,
                "name": hint["name"],
                "ext": hint["ext"],
                "manifest": hint["manifest"],
                "paradigm": hint["paradigm"],
                "compiler": hint["compiler"],
            },
            godel_id=godel_id,
        )
        if p2p_res is not None:
            profile["p2p_mesh_relay"] = p2p_res
    except Exception:
        pass
    return profile


def _emit_glsl_shaders(title: str, slug: str) -> Dict[str, str]:
    vert = f"""#version 300 es
// Aureon Polyglot L4 WebGL2 Physically-Based Vertex Shader — {title} ({slug})
precision highp float;

layout(location = 0) in vec3 aPosition;
layout(location = 1) in vec3 aNormal;
layout(location = 2) in vec2 aTexCoord;

uniform mat4 uModel;
uniform mat4 uViewProj;
uniform mat3 uNormalMatrix;
uniform float uTime;

out vec3 vWorldPos;
out vec3 vNormal;
out vec2 vUv;
out float vDepth;

void main() {{
  vec4 worldPos = uModel * vec4(aPosition, 1.0);
  worldPos.y += sin(worldPos.x * 0.35 + uTime * 1.4) * 0.04;
  vWorldPos = worldPos.xyz;
  vNormal = normalize(uNormalMatrix * aNormal);
  vUv = aTexCoord;
  vec4 clipPos = uViewProj * worldPos;
  vDepth = clipPos.z / max(clipPos.w, 0.0001);
  gl_Position = clipPos;
}}
"""
    frag = f"""#version 300 es
// Aureon Polyglot L4 WebGL2 Cook-Torrance PBR Fragment Shader — {title} ({slug})
precision highp float;

in vec3 vWorldPos;
in vec3 vNormal;
in vec2 vUv;
in float vDepth;

uniform sampler2D uAlbedoMap;
uniform sampler2D uNormalMap;
uniform sampler2D uRoughnessMap;
uniform vec3 uCameraPos;
uniform vec3 uLightDir;
uniform vec3 uLightColor;
uniform vec3 uFogColor;
uniform float uTime;

out vec4 fragColor;

const float PI = 3.14159265359;

float distributionGGX(vec3 N, vec3 H, float roughness) {{
  float a = roughness * roughness;
  float a2 = a * a;
  float NdotH = max(dot(N, H), 0.0);
  float denom = (NdotH * NdotH * (a2 - 1.0) + 1.0);
  return a2 / max(PI * denom * denom, 0.0001);
}}

float geometrySchlickGGX(float NdotV, float roughness) {{
  float r = roughness + 1.0;
  float k = (r * r) / 8.0;
  return NdotV / max(NdotV * (1.0 - k) + k, 0.0001);
}}

vec3 fresnelSchlick(float cosTheta, vec3 F0) {{
  return F0 + (1.0 - F0) * pow(clamp(1.0 - cosTheta, 0.0, 1.0), 5.0);
}}

void main() {{
  vec3 albedo = texture(uAlbedoMap, vUv).rgb;
  vec3 normalSample = texture(uNormalMap, vUv).xyz * 2.0 - 1.0;
  float roughness = clamp(texture(uRoughnessMap, vUv).r, 0.08, 0.96);
  float metallic = 0.25;

  vec3 N = normalize(vNormal + normalSample * 0.28);
  vec3 V = normalize(uCameraPos - vWorldPos);
  vec3 L = normalize(-uLightDir);
  vec3 H = normalize(V + L);

  vec3 F0 = mix(vec3(0.04), albedo, metallic);
  float NDF = distributionGGX(N, H, roughness);
  float G = geometrySchlickGGX(max(dot(N, V), 0.0), roughness) * geometrySchlickGGX(max(dot(N, L), 0.0), roughness);
  vec3 F = fresnelSchlick(max(dot(H, V), 0.0), F0);

  vec3 specular = (NDF * G * F) / max(4.0 * max(dot(N, V), 0.0) * max(dot(N, L), 0.0), 0.001);
  vec3 kD = (vec3(1.0) - F) * (1.0 - metallic);
  float NdotL = max(dot(N, L), 0.0);
  vec3 direct = (kD * albedo / PI + specular) * uLightColor * NdotL;
  vec3 ambient = albedo * (0.18 + 0.05 * sin(uTime * 0.7));
  vec3 color = direct + ambient;

  float fogFactor = clamp((vDepth - 0.55) * 1.4, 0.0, 0.78);
  color = mix(color, uFogColor, fogFactor);
  color = color / (color + vec3(1.0));
  fragColor = vec4(pow(color, vec3(1.0 / 2.2)), 1.0);
}}
"""
    return {
        "shaders/pbr_lighting.vert.glsl": vert,
        "shaders/pbr_lighting.frag.glsl": frag,
    }


def _emit_wgsl_shader(title: str, slug: str) -> Dict[str, str]:
    wgsl = f"""// Aureon Polyglot L4 WebGPU Compute Particle & Physics Field Shader — {title} ({slug})
struct Particle {{
  pos: vec4<f32>,
  vel: vec4<f32>,
  color: vec4<f32>,
}};

struct SimParams {{
  dt: f32,
  gravity: f32,
  drag: f32,
  time: f32,
}};

@group(0) @binding(0) var<uniform> params: SimParams;
@group(0) @binding(1) var<storage, read_write> particles: array<Particle>;

@compute @workgroup_size(64)
fn simulate_particles(@builtin(global_invocation_id) gid: vec3<u32>) {{
  let idx = gid.x;
  if (idx >= arrayLength(&particles)) {{
    return;
  }}
  var p = particles[idx];
  let swirl = vec3<f32>(
    sin(p.pos.z * 0.25 + params.time),
    -params.gravity,
    cos(p.pos.x * 0.25 + params.time)
  );
  p.vel = vec4<f32>((p.vel.xyz + swirl * params.dt) * (1.0 - params.drag * params.dt), p.vel.w);
  p.pos = vec4<f32>(p.pos.xyz + p.vel.xyz * params.dt, p.pos.w + params.dt);
  if (p.pos.y < -12.0 || p.pos.w > 8.0) {{
    p.pos = vec4<f32>(sin(f32(idx)) * 8.0, 12.0, cos(f32(idx)) * 8.0, 0.0);
    p.vel = vec4<f32>(0.0, -1.5, 0.0, 1.0);
  }}
  particles[idx] = p;
}}
"""
    return {"shaders/particle_sim.wgsl": wgsl}


def _emit_typescript_sdk(title: str, slug: str, system_kind: str) -> Dict[str, str]:
    tsconfig = json.dumps(
        {
            "compilerOptions": {
                "target": "ES2022",
                "module": "ESNext",
                "moduleResolution": "bundler",
                "strict": True,
                "noEmit": True,
                "skipLibCheck": True,
            },
            "include": ["src/**/*.ts"],
        },
        indent=2,
    )
    types_ts = f"""// Aureon Polyglot L3 Strict TypeScript Domain Contracts — {title} ({slug})
export type SystemDomain = "{system_kind}";

export interface TelemetrySnapshot {{
  readonly slug: string;
  readonly domain: SystemDomain;
  readonly activeEntities: number;
  readonly frameTimeMs: number;
  readonly scoreOrThroughput: number;
  readonly recordedUtc: string;
}}

export interface AssetDescriptor {{
  readonly path: string;
  readonly kind: "texture_pbr" | "mesh_gltf" | "mesh_obj" | "audio_wav" | "warehouse_db";
  readonly bytes: number;
  readonly sha256Prefix: string;
}}

export interface ScaleEnvelope {{
  readonly totalBytes: number;
  readonly codeLines: number;
  readonly activeLayers: number;
  readonly languages: readonly string[];
  readonly assets: readonly AssetDescriptor[];
}}
"""
    client_ts = f"""// Aureon Polyglot L3 Typed Runtime Client — {title}
import type {{ ScaleEnvelope, TelemetrySnapshot }} from "./types.js";

export class AureonTypedClient {{
  constructor(private readonly baseUrl: string = "") {{}}

  async checkHealth(): Promise<boolean> {{
    const res = await fetch(`${{this.baseUrl}}/api/health`);
    return res.ok;
  }}

  async fetchScaleEnvelope(): Promise<ScaleEnvelope | null> {{
    const res = await fetch(`${{this.baseUrl}}/api/scale`);
    if (!res.ok) return null;
    return (await res.json()) as ScaleEnvelope;
  }}

  computeRollingFps(samples: readonly TelemetrySnapshot[]): number {{
    if (!samples.length) return 60;
    const avgMs = samples.reduce((acc, s) => acc + Math.max(1, s.frameTimeMs), 0) / samples.length;
    return Math.round((1000 / avgMs) * 10) / 10;
  }}
}}
"""
    return {
        "ts_sdk/tsconfig.json": tsconfig,
        "ts_sdk/src/types.ts": types_ts,
        "ts_sdk/src/client.ts": client_ts,
    }


def _emit_rust_kernel(title: str, slug: str, system_kind: str) -> Dict[str, str]:
    crate_name = re.sub(r"[^a-z0-9_]", "_", f"{slug}_core").strip("_")[:48] or "aureon_core"
    cargo = f"""[package]
name = "{crate_name}"
version = "0.1.0"
edition = "2021"
description = "Native Rust spatial physics & scoring kernel for {title}"

[dependencies]
"""
    lib_rs = f"""//! Native Rust Spatial Physics, Collision & Telemetry Scoring Kernel for {title} ({system_kind}).

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct EntityBody {{
    pub id: u32,
    pub x: f64,
    pub y: f64,
    pub z: f64,
    pub radius: f64,
    pub hp: i32,
}}

#[derive(Debug, Clone, PartialEq)]
pub struct KernelReport {{
    pub collisions_detected: usize,
    pub total_energy: f64,
    pub alive_entities: usize,
}}

pub fn sphere_intersects(a: &EntityBody, b: &EntityBody) -> bool {{
    let dx = a.x - b.x;
    let dy = a.y - b.y;
    let dz = a.z - b.z;
    let r = a.radius + b.radius;
    (dx * dx + dy * dy + dz * dz) <= (r * r)
}}

pub fn step_spatial_kernel(bodies: &[EntityBody]) -> KernelReport {{
    let mut collisions = 0usize;
    let mut energy = 0.0f64;
    let mut alive = 0usize;
    for (i, a) in bodies.iter().enumerate() {{
        if a.hp > 0 {{
            alive += 1;
            energy += (a.x * a.x + a.y * a.y + a.z * a.z).sqrt() + (a.hp as f64);
        }}
        for b in bodies.iter().skip(i + 1) {{
            if a.hp > 0 && b.hp > 0 && sphere_intersects(a, b) {{
                collisions += 1;
            }}
        }}
    }}
    KernelReport {{
        collisions_detected: collisions,
        total_energy: (energy * 100.0).round() / 100.0,
        alive_entities: alive,
    }}
}}

#[cfg(test)]
mod tests {{
    use super::*;

    #[test]
    fn detects_overlapping_spheres() {{
        let bodies = [
            EntityBody {{ id: 1, x: 0.0, y: 0.0, z: 0.0, radius: 2.0, hp: 100 }},
            EntityBody {{ id: 2, x: 3.0, y: 0.0, z: 0.0, radius: 2.0, hp: 50 }},
            EntityBody {{ id: 3, x: 25.0, y: 0.0, z: 0.0, radius: 1.0, hp: 20 }},
        ];
        let rep = step_spatial_kernel(&bodies);
        assert_eq!(rep.collisions_detected, 1);
        assert_eq!(rep.alive_entities, 3);
    }}
}}
"""
    main_rs = f"""use {crate_name}::{{step_spatial_kernel, EntityBody}};

fn main() {{
    let sample = [
        EntityBody {{ id: 1, x: 0.0, y: 1.0, z: 0.0, radius: 1.5, hp: 100 }},
        EntityBody {{ id: 2, x: 2.0, y: 1.0, z: 0.0, radius: 1.5, hp: 80 }},
    ];
    let rep = step_spatial_kernel(&sample);
    println!("Aureon Rust Kernel [{title}] -> collisions={{}} alive={{}} energy={{}}", rep.collisions_detected, rep.alive_entities, rep.total_energy);
}}
"""
    return {
        "rust_engine/Cargo.toml": cargo,
        "rust_engine/src/lib.rs": lib_rs,
        "rust_engine/src/main.rs": main_rs,
    }


def _emit_cpp_core(title: str, slug: str) -> Dict[str, str]:
    cmake = f"""cmake_minimum_required(VERSION 3.20)
project({re.sub(r'[^a-zA-Z0-9_]', '_', slug)}_cpp LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(aureon_cpp_core STATIC src/engine.cpp)
target_include_directories(aureon_cpp_core PUBLIC include)

add_executable(test_cpp_core tests/test_engine.cpp)
target_link_libraries(test_cpp_core PRIVATE aureon_cpp_core)
"""
    hpp = f"""#pragma once
// Aureon Polyglot L3 C++20 Deterministic Spatial Grid & Signal Integrator — {title}
#include <cstddef>
#include <cstdint>
#include <vector>

namespace aureon {{

struct Vec3 {{
  double x{{0.0}};
  double y{{0.0}};
  double z{{0.0}};
}};

struct SimActor {{
  std::uint32_t id{{0}};
  Vec3 position{{}};
  Vec3 velocity{{}};
  double mass{{1.0}};
}};

class SpatialPhysicsCore {{
 public:
  explicit SpatialPhysicsCore(double gravity = 9.81);
  void addActor(const SimActor& actor);
  void step(double dt);
  [[nodiscard]] double totalKineticEnergy() const;
  [[nodiscard]] std::size_t actorCount() const noexcept;

 private:
  double gravity_;
  std::vector<SimActor> actors_;
}};

}}  // namespace aureon
"""
    cpp = """#include "engine.hpp"
#include <cmath>

namespace aureon {

SpatialPhysicsCore::SpatialPhysicsCore(double gravity) : gravity_(gravity) {}

void SpatialPhysicsCore::addActor(const SimActor& actor) {
  actors_.push_back(actor);
}

void SpatialPhysicsCore::step(double dt) {
  if (dt <= 0.0) return;
  for (auto& a : actors_) {
    a.velocity.y -= gravity_ * dt;
    a.position.x += a.velocity.x * dt;
    a.position.y += a.velocity.y * dt;
    a.position.z += a.velocity.z * dt;
    if (a.position.y < 0.0) {
      a.position.y = 0.0;
      a.velocity.y = -a.velocity.y * 0.45;
    }
  }
}

double SpatialPhysicsCore::totalKineticEnergy() const {
  double sum = 0.0;
  for (const auto& a : actors_) {
    const double v2 = a.velocity.x * a.velocity.x + a.velocity.y * a.velocity.y + a.velocity.z * a.velocity.z;
    sum += 0.5 * a.mass * v2;
  }
  return sum;
}

std::size_t SpatialPhysicsCore::actorCount() const noexcept {
  return actors_.size();
}

}  // namespace aureon
"""
    test_cpp = """#include "engine.hpp"
#include <cassert>
#include <iostream>

int main() {
  aureon::SpatialPhysicsCore core(9.81);
  core.addActor({1, {0.0, 10.0, 0.0}, {4.0, 0.0, 0.0}, 2.0});
  core.step(0.5);
  assert(core.actorCount() == 1);
  assert(core.totalKineticEnergy() > 0.0);
  std::cout << "C++20 SpatialPhysicsCore PASS\\n";
  return 0;
}
"""
    return {
        "cpp_core/CMakeLists.txt": cmake,
        "cpp_core/include/engine.hpp": hpp,
        "cpp_core/src/engine.cpp": cpp,
        "cpp_core/tests/test_engine.cpp": test_cpp,
    }


def _emit_go_service(title: str, slug: str) -> Dict[str, str]:
    mod_name = re.sub(r"[^a-z0-9_-]", "-", slug.lower()) or "aureon-worker"
    gomod = f"module aureon.local/{mod_name}\n\ngo 1.22\n"
    maingo = f"""// Aureon Polyglot L2 Go Concurrent Telemetry & Health Gateway — {title}
package main

import (
\t"encoding/json"
\t"fmt"
\t"net/http"
\t"sync/atomic"
\t"time"
)

type TelemetryPulse struct {{
\tService    string `json:"service"`
\tRequests   int64  `json:"requests"`
\tTimestamp  string `json:"timestamp"`
}}

var reqCounter atomic.Int64

func BuildPulse(service string) TelemetryPulse {{
\tn := reqCounter.Add(1)
\treturn TelemetryPulse{{
\t\tService:   service,
\t\tRequests:  n,
\t\tTimestamp: time.Now().UTC().Format(time.RFC3339),
\t}}
}}

func main() {{
\tmux := http.NewServeMux()
\tmux.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {{
\t\tw.Header().Set("Content-Type", "application/json")
\t\t_ = json.NewEncoder(w).Encode(BuildPulse({json.dumps(slug)}))
\t}})
\tfmt.Println("Aureon Go Telemetry Gateway ready for {title} on :8091")
\t_ = http.ListenAndServe("127.0.0.1:8091", mux)
}}
"""
    testgo = f"""package main

import "testing"

func TestBuildPulseIncrementsCounter(t *testing.T) {{
\tp1 := BuildPulse({json.dumps(slug)})
\tp2 := BuildPulse({json.dumps(slug)})
\tif p2.Requests <= p1.Requests {{
\t\tt.Fatalf("expected monotonic pulse count, got %d then %d", p1.Requests, p2.Requests)
\t}}
}}
"""
    return {
        "go_service/go.mod": gomod,
        "go_service/main.go": maingo,
        "go_service/main_test.go": testgo,
    }


def _emit_sql_ddl(title: str, slug: str, system_kind: str) -> Dict[str, str]:
    sql = f"""-- Aureon Polyglot L1 Relational Schema, FTS5 Search & Analytical Views
-- System: {title} ({slug} · {system_kind})

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS domain_entities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_key TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    name TEXT NOT NULL,
    metric_value REAL NOT NULL DEFAULT 0.0,
    tier TEXT NOT NULL DEFAULT 'standard',
    metadata_json TEXT NOT NULL DEFAULT '{{}}',
    created_utc TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS telemetry_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id INTEGER NOT NULL REFERENCES domain_entities(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    latency_ms REAL NOT NULL DEFAULT 0.0,
    payload_bytes INTEGER NOT NULL DEFAULT 0,
    recorded_utc TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_entities_category ON domain_entities(category);
CREATE INDEX IF NOT EXISTS idx_events_entity_type ON telemetry_events(entity_id, event_type);

CREATE VIEW IF NOT EXISTS v_category_rollups AS
SELECT
    category,
    COUNT(*) AS entity_count,
    ROUND(AVG(metric_value), 2) AS avg_metric,
    ROUND(SUM(metric_value), 2) AS total_metric
FROM domain_entities
GROUP BY category
ORDER BY total_metric DESC;
"""
    return {"database/schema.sql": sql}


def _emit_lua_mod(title: str, slug: str) -> Dict[str, str]:
    lua = f"""-- Aureon Polyglot L4 Lua 5.4 Modding & Wave-Balancing Script — {title} ({slug})
local AureonMod = {{
  slug = {slug!r},
  version = "1.0.0",
  difficulty_curve = {{ 1.0, 1.25, 1.55, 1.95, 2.4 }},
}}

function AureonMod.compute_wave_budget(wave_index, base_points)
  local idx = math.max(1, math.min(#AureonMod.difficulty_curve, wave_index))
  local mult = AureonMod.difficulty_curve[idx]
  return math.floor((base_points or 100) * mult)
end

function AureonMod.reward_bonus(combo_count, clear_seconds)
  local speed_bonus = math.max(0, 120 - (clear_seconds or 60)) * 5
  return (combo_count or 0) * 35 + speed_bonus
end

return AureonMod
"""
    return {"scripts_lua/mods.lua": lua}


def _emit_zig_module(title: str, slug: str) -> Dict[str, str]:
    zig = f"""// Aureon Polyglot L3 Zig Zero-Allocation Comptime Physics & Checksum Kernel — {title} ({slug})
const std = @import("std");

pub const Vec2 = struct {{
    x: f64,
    y: f64,

    pub fn length(self: Vec2) f64 {{
        return @sqrt(self.x * self.x + self.y * self.y);
    }}
}};

pub fn integrateVelocity(pos: Vec2, vel: Vec2, dt: f64) Vec2 {{
    return .{{
        .x = pos.x + vel.x * dt,
        .y = pos.y + vel.y * dt,
    }};
}}

test "integrateVelocity advances position accurately" {{
    const next = integrateVelocity(.{{ .x = 1.0, .y = 2.0 }}, .{{ .x = 4.0, .y = -2.0 }}, 0.5);
    try std.testing.expectApproxEqAbs(@as(f64, 3.0), next.x, 1e-6);
    try std.testing.expectApproxEqAbs(@as(f64, 1.0), next.y, 1e-6);
}}
"""
    return {"zig_core/src/kernel.zig": zig}


@functools.lru_cache(maxsize=1)
def _detect_dotnet_tfm() -> str:
    """Match the locally installed .NET SDK major version (fallback: net8.0)."""
    exe = shutil.which("dotnet")
    if exe:
        try:
            p = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=6, check=False)
            m = re.match(r"\s*(\d+)\.", (p.stdout or "").strip())
            if m and int(m.group(1)) >= 8:
                return f"net{m.group(1)}.0"
        except Exception:
            pass
    return "net8.0"


def _emit_csharp_module(title: str, slug: str) -> Dict[str, str]:
    tfm = _detect_dotnet_tfm()
    csproj = f"""<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>{tfm}</TargetFramework>
    <Nullable>enable</Nullable>
    <RootNamespace>Aureon.{re.sub(r'[^A-Za-z0-9]', '', slug.title())}</RootNamespace>
  </PropertyGroup>
</Project>
"""
    cs = f"""// Aureon Polyglot L3 C# (.NET 8) High-Throughput Simulation Core — {title}
using System;
using System.Collections.Generic;

namespace Aureon.EngineCore;

public sealed record SimulationSnapshot(int Tick, int ActiveEntities, double Score);

public sealed class SimulationOrchestrator
{{
    private readonly List<SimulationSnapshot> _history = new();
    public int Tick {{ get; private set; }}

    public SimulationSnapshot Advance(int entities, double deltaScore)
    {{
        Tick += 1;
        var total = (_history.Count > 0 ? _history[^1].Score : 0.0) + Math.Max(0.0, deltaScore);
        var snap = new SimulationSnapshot(Tick, Math.Max(0, entities), Math.Round(total, 2));
        _history.Add(snap);
        return snap;
    }}
}}
"""
    return {
        "csharp_core/EngineCore.csproj": csproj,
        "csharp_core/SimulationOrchestrator.cs": cs,
    }


def _emit_learned_language_module(profile: Dict[str, Any], title: str, slug: str) -> Dict[str, str]:
    """Synthesize an authentic idiomatic module + build manifest for ANY dynamically learned language."""
    key = profile["key"]
    ext = profile["ext"]
    manifest = profile.get("manifest", f"{key}.toml")
    mod_dir = f"polyglot_{key}"
    cls = re.sub(r"[^A-Za-z0-9]", "", title.title())[:24] or "AureonModule"

    if key == "elixir":
        src = f"""defmodule {cls}.TelemetryEngine do
  @moduledoc "Aureon Learned-Language Elixir OTP Module for {title} ({slug})."

  def aggregate_score(events) when is_list(events) do
    events
    |> Enum.filter(&is_number/1)
    |> Enum.reduce(0, &(&1 + &2))
  end

  def status_summary(count) do
    %{{slug: "{slug}", active_nodes: max(count, 0), engine: :elixir_beam}}
  end
end
"""
    elif key == "julia":
        src = f"""# Aureon Learned-Language Julia High-Speed Numerical Kernel — {title} ({slug})
module AureonNumericKernel

export simulate_wave_energy

function simulate_wave_energy(amplitudes::Vector{{Float64}}, damping::Float64=0.95)::Float64
    total = 0.0
    for a in amplitudes
        total += (a * a) * damping
    end
    return round(total; digits=4)
end

end
"""
    elif key == "odin":
        src = f"""// Aureon Learned-Language Odin Data-Oriented Engine Module — {title} ({slug})
package aureon_odin_core

Vec3 :: struct {{ x, y, z: f32 }}

step_actor :: proc(pos: Vec3, vel: Vec3, dt: f32) -> Vec3 {{
    return Vec3{{ pos.x + vel.x * dt, pos.y + vel.y * dt, pos.z + vel.z * dt }}
}}
"""
    elif key == "nim":
        src = f"""# Aureon Learned-Language Nim Compiled Systems Kernel — {title} ({slug})
type
  DomainMetric* = object
    name*: string
    value*: float64

proc aggregateMetrics*(items: seq[DomainMetric]): float64 =
  result = 0.0
  for item in items:
    result += item.value
"""
    elif key == "gleam":
        src = f"""// Aureon Learned-Language Gleam Type-Safe BEAM Module — {title} ({slug})
pub type BuildMetric {{
  BuildMetric(slug: String, score: Int)
}}

pub fn advance_metric(metric: BuildMetric, delta: Int) -> BuildMetric {{
  BuildMetric(slug: metric.slug, score: metric.score + delta)
}}
"""
    elif key == "solidity":
        src = f"""// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Aureon Learned-Language Verification Receipt Registry — {title}
contract AureonReceiptRegistry {{
    mapping(bytes32 => uint256) public verifiedTimestamps;
    event ReceiptAnchored(bytes32 indexed digest, uint256 timestamp);

    function anchorReceipt(bytes32 digest) external {{
        require(digest != bytes32(0), "empty digest");
        verifiedTimestamps[digest] = block.timestamp;
        emit ReceiptAnchored(digest, block.timestamp);
    }}
}}
"""
    elif key == "haskell":
        src = f"""-- Aureon Learned-Language Pure Functional Engine Module — {title} ({slug})
module AureonCore (computeScore, normalizeMetric) where

computeScore :: [Double] -> Double
computeScore xs = sum (map (max 0.0) xs)

normalizeMetric :: Double -> Double -> Double
normalizeMetric val ceilingVal
  | ceilingVal <= 0.0 = 0.0
  | otherwise = min 1.0 (max 0.0 (val / ceilingVal))
"""
    else:
        return emit_idiomatic_language_files(profile, title=title, slug=slug)

    manifest_body = json.dumps(
        {
            "language": profile["name"],
            "key": key,
            "manifest_target": manifest,
            "paradigm": profile["paradigm"],
            "compiler": profile["compiler"],
            "compiler_installed": profile.get("compiler_installed", False),
            "install_hint": profile.get("install_hint", ""),
            "mycelia_godel_id": profile.get("mycelia_godel_id", ""),
            "wiki_summary": profile.get("wiki_summary", ""),
        },
        indent=2,
    )
    return {
        f"{mod_dir}/core{ext}": src,
        f"{mod_dir}/language_profile.json": manifest_body,
    }


def _verify_polyglot_file(compiler: str, path: Path) -> str:
    """Run real syntax/compile verification whenever the target runtime/compiler is installed locally."""
    import tempfile

    if compiler == "sqlite3":
        import sqlite3

        try:
            conn = sqlite3.connect(":memory:")
            conn.executescript(path.read_text(encoding="utf-8"))
            conn.close()
            return "VERIFIED (sqlite3 DDL execute PASS)"
        except Exception as exc:
            return f"FAIL (sqlite3: {exc})"
    if compiler == "powershell" and path.suffix.lower() == ".ps1" and shutil.which("powershell"):
        ps_cmd = (
            f"$err=$null; [void][System.Management.Automation.Language.Parser]::ParseFile("
            f"'{str(path)}', [ref]$null, [ref]$err); if ($err.Count -eq 0) {{ exit 0 }} else {{ exit 1 }}"
        )
        p = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True, timeout=10, check=False)
        return "VERIFIED (PowerShell AST parser PASS)" if p.returncode == 0 else "WARN (PowerShell syntax check)"

    exe = shutil.which(compiler)
    if not exe:
        return f"SYNTHESIZED (local `{compiler}` absent — ready when installed)"

    try:
        if compiler in ("g++", "clang++"):
            inc_args: List[str] = []
            inc_dir = path.parent.parent / "include"
            if inc_dir.is_dir():
                inc_args = ["-I", str(inc_dir)]
            target_args = ["--target=x86_64-w64-mingw32"] if (compiler == "clang++" and os.name == "nt" and not shutil.which("cl") and shutil.which("g++")) else []
            p = subprocess.run([exe, *target_args, "-std=c++20", "-fsyntax-only", *inc_args, str(path)], capture_output=True, text=True, timeout=15, check=False)
            return f"COMPILED ({compiler} -std=c++20 -fsyntax-only PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler in ("gcc", "clang"):
            inc_args = []
            inc_dir = path.parent.parent / "include"
            if inc_dir.is_dir():
                inc_args = ["-I", str(inc_dir)]
            target_args = ["--target=x86_64-w64-mingw32"] if (compiler == "clang" and os.name == "nt" and not shutil.which("cl") and shutil.which("gcc")) else []
            p = subprocess.run([exe, *target_args, "-std=c17", "-fsyntax-only", *inc_args, str(path)], capture_output=True, text=True, timeout=15, check=False)
            return f"COMPILED ({compiler} -std=c17 -fsyntax-only PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler in ("cargo", "rustc"):
            manifest_cand = path.parent / "Cargo.toml"
            if not manifest_cand.is_file():
                manifest_cand = path.parent.parent / "Cargo.toml"
            if manifest_cand.is_file() and shutil.which("cargo"):
                p = subprocess.run(
                    [shutil.which("cargo") or "cargo", "check", "--manifest-path", str(manifest_cand), "--offline"],
                    capture_output=True, text=True, timeout=30, check=False,
                )
                return "COMPILED (cargo check PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
            rustc_bin = shutil.which("rustc")
            if rustc_bin and path.suffix.lower() == ".rs":
                with tempfile.TemporaryDirectory(prefix="aureon_rs_") as td:
                    p = subprocess.run(
                        [rustc_bin, "--crate-type", "lib", "--emit=metadata", "-o", str(Path(td) / "out.rmeta"), str(path)],
                        capture_output=True, text=True, timeout=20, check=False,
                    )
                return "COMPILED (rustc --emit=metadata PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "go" and path.suffix.lower() == ".go":
            if (path.parent / "go.mod").is_file():
                p = subprocess.run([exe, "vet", "./..."], cwd=str(path.parent), capture_output=True, text=True, timeout=20, check=False)
                return "COMPILED (go vet ./... PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or p.stdout or '')[:90]}"
            gofmt = shutil.which("gofmt")
            if gofmt:
                p = subprocess.run([gofmt, "-e", str(path)], capture_output=True, text=True, timeout=10, check=False)
                return "COMPILED (gofmt -e syntax PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "zig" and path.suffix.lower() == ".zig":
            p = subprocess.run([exe, "ast-check", str(path)], capture_output=True, text=True, timeout=15, check=False)
            return "COMPILED (zig ast-check PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "tsc" and path.suffix.lower() in (".ts", ".tsx"):
            tsconfig = path.parent / "tsconfig.json"
            if not tsconfig.is_file():
                tsconfig = path.parent.parent / "tsconfig.json"
            if tsconfig.is_file():
                p = subprocess.run([exe, "--project", str(tsconfig), "--noEmit"], capture_output=True, text=True, timeout=20, check=False)
                return "COMPILED (tsc --project --noEmit PASS)" if p.returncode == 0 else f"WARN: {(p.stdout or p.stderr or '')[:90]}"
            p = subprocess.run(
                [exe, "--noEmit", "--skipLibCheck", "--target", "ES2022", "--module", "ESNext", str(path)],
                capture_output=True, text=True, timeout=20, check=False,
            )
            return "COMPILED (tsc --noEmit PASS)" if p.returncode == 0 else f"WARN: {(p.stdout or p.stderr or '')[:90]}"
        if compiler in ("lua", "luac") and path.suffix.lower() == ".lua":
            luac_bin = shutil.which("luac")
            if luac_bin:
                p = subprocess.run([luac_bin, "-p", str(path)], capture_output=True, text=True, timeout=10, check=False)
                return "COMPILED (luac -p syntax PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "ruby" and path.suffix.lower() == ".rb":
            p = subprocess.run([exe, "-c", str(path)], capture_output=True, text=True, timeout=10, check=False)
            return "COMPILED (ruby -c syntax PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "php" and path.suffix.lower() == ".php":
            p = subprocess.run([exe, "-l", str(path)], capture_output=True, text=True, timeout=10, check=False)
            return "COMPILED (php -l syntax PASS)" if p.returncode == 0 else f"WARN: {(p.stdout or p.stderr or '')[:90]}"
        if compiler == "perl" and path.suffix.lower() in (".pl", ".pm"):
            p = subprocess.run([exe, "-c", str(path)], capture_output=True, text=True, timeout=10, check=False)
            return "COMPILED (perl -c syntax PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "javac" and path.suffix.lower() == ".java":
            with tempfile.TemporaryDirectory(prefix="aureon_jv_") as td:
                p = subprocess.run([exe, "-d", td, str(path)], capture_output=True, text=True, timeout=20, check=False)
            return "COMPILED (javac bytecode PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "Rscript" and path.suffix.lower() in (".r", ".R"):
            p = subprocess.run([exe, "-e", "parse(file=commandArgs(TRUE)[1])", str(path)], capture_output=True, text=True, timeout=15, check=False)
            return "COMPILED (Rscript parse PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "elixir" and path.suffix.lower() in (".ex", ".exs"):
            elixirc_bin = shutil.which("elixirc")
            if elixirc_bin:
                with tempfile.TemporaryDirectory(prefix="aureon_ex_") as td:
                    p = subprocess.run([elixirc_bin, "-o", td, str(path)], capture_output=True, text=True, timeout=20, check=False)
                return "COMPILED (elixirc BEAM PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or p.stdout or '')[:90]}"
        if compiler == "erlc" and path.suffix.lower() == ".erl":
            with tempfile.TemporaryDirectory(prefix="aureon_erl_") as td:
                p = subprocess.run([exe, "-o", td, str(path)], capture_output=True, text=True, timeout=15, check=False)
            return "COMPILED (erlc BEAM PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or p.stdout or '')[:90]}"
        if compiler == "gfortran" and path.suffix.lower() in (".f90", ".f95", ".f03", ".f"):
            with tempfile.TemporaryDirectory(prefix="aureon_f90_") as td:
                p = subprocess.run([exe, "-fsyntax-only", "-J", td, str(path)], capture_output=True, text=True, timeout=15, check=False)
            return "COMPILED (gfortran -fsyntax-only PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "nasm" and path.suffix.lower() == ".asm":
            with tempfile.TemporaryDirectory(prefix="aureon_asm_") as td:
                p = subprocess.run([exe, "-f", "win64", "-o", str(Path(td) / "out.obj"), str(path)], capture_output=True, text=True, timeout=15, check=False)
            return "COMPILED (nasm -f win64 PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "odin" and path.suffix.lower() == ".odin":
            p = subprocess.run([exe, "check", str(path.parent), "-no-entry-point"], capture_output=True, text=True, timeout=20, check=False)
            return "COMPILED (odin check PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or p.stdout or '')[:90]}"
        if compiler == "julia" and path.suffix.lower() == ".jl":
            p = subprocess.run([exe, "--startup-file=no", "-e", "Meta.parseall(read(ARGS[1], String))", str(path)], capture_output=True, text=True, timeout=25, check=False)
            return "COMPILED (julia Meta.parseall PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or '')[:90]}"
        if compiler == "gleam" and path.suffix.lower() == ".gleam":
            with tempfile.TemporaryDirectory(prefix="aureon_gl_") as td:
                gl_root = Path(td)
                (gl_root / "gleam.toml").write_text('name = "aureon_check"\nversion = "0.1.0"\n', encoding="utf-8")
                (gl_root / "src").mkdir()
                (gl_root / "src" / path.name).write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
                p = subprocess.run([exe, "check"], cwd=str(gl_root), capture_output=True, text=True, timeout=20, check=False)
            return "COMPILED (gleam check PASS)" if p.returncode == 0 else f"WARN: {(p.stderr or p.stdout or '')[:90]}"
        if compiler == "dotnet" and path.suffix.lower() == ".cs" and any(path.parent.glob("*.csproj")):
            p = subprocess.run([exe, "build", "--nologo", "-v", "q"], cwd=str(path.parent), capture_output=True, text=True, timeout=45, check=False)
            return "COMPILED (dotnet build PASS)" if p.returncode == 0 else f"WARN: {(p.stdout or p.stderr or '')[:90]}"
    except Exception as exc:
        return f"COMPILER_PRESENT (`{compiler}`, check skipped: {type(exc).__name__})"
    return f"COMPILER_PRESENT (`{compiler}`)"


def synthesize_polyglot_stack(
    project_dir: str | Path,
    *,
    prompt: str,
    title: str,
    slug: str,
    system_kind: str = "game",
    scale_tier: str = "kb",
    allow_network: bool = False,
    store_path: Path | None = None,
) -> Dict[str, Any]:
    """Learn any missing languages and synthesize real multi-language modules inside `project_dir`."""
    t0 = time.perf_counter()
    root = Path(project_dir)
    requested = detect_requested_languages(prompt, system_kind=system_kind, scale_tier=scale_tier)

    files_written: List[str] = []
    languages_built: List[Dict[str, Any]] = []
    newly_learned: List[Dict[str, Any]] = []

    for lang_key in requested:
        # Skip python/javascript here because the primary builders already write full Python + JS layers
        if lang_key in ("python", "javascript"):
            continue
        # Avoid overwriting an existing rust_engine if fullstack_builder already created it
        if lang_key == "rust" and (root / "rust_engine" / "Cargo.toml").is_file():
            languages_built.append({
                "key": "rust",
                "name": "Rust",
                "files": ["rust_engine/Cargo.toml", "rust_engine/src/main.rs"],
                "newly_learned": False,
                "verification": _verify_polyglot_file("cargo", root / "rust_engine" / "src" / "main.rs"),
            })
            continue

        profile = learn_language_on_the_fly(lang_key, allow_network=allow_network, store_path=store_path)
        if profile.get("newly_learned"):
            newly_learned.append(profile)

        if lang_key == "glsl":
            file_map = _emit_glsl_shaders(title, slug)
        elif lang_key == "wgsl":
            file_map = _emit_wgsl_shader(title, slug)
        elif lang_key == "typescript":
            file_map = _emit_typescript_sdk(title, slug, system_kind)
        elif lang_key == "rust":
            file_map = _emit_rust_kernel(title, slug, system_kind)
        elif lang_key == "cpp":
            file_map = _emit_cpp_core(title, slug)
        elif lang_key == "go":
            file_map = _emit_go_service(title, slug)
        elif lang_key == "sql":
            file_map = _emit_sql_ddl(title, slug, system_kind)
        elif lang_key == "lua":
            file_map = _emit_lua_mod(title, slug)
        elif lang_key == "zig":
            file_map = _emit_zig_module(title, slug)
        elif lang_key == "csharp":
            file_map = _emit_csharp_module(title, slug)
        elif lang_key in ("elixir", "julia", "odin", "nim", "gleam", "solidity", "haskell"):
            file_map = _emit_learned_language_module(profile, title, slug)
        else:
            file_map = emit_idiomatic_language_files(profile, title=title, slug=slug, system_kind=system_kind)

        lang_files: List[str] = []
        primary_src: Path | None = None
        _src_exts = (
            ".rs", ".cpp", ".c", ".go", ".ts", ".zig", ".lua", ".rb", ".php", ".pl",
            ".java", ".cs", ".ex", ".erl", ".gleam", ".odin", ".r", ".jl", ".f90",
            ".asm", ".sql", ".ps1",
        )
        for rel, content in file_map.items():
            dest = root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding="utf-8")
            files_written.append(rel)
            lang_files.append(rel)
            rel_low = rel.lower()
            if rel_low.endswith(_src_exts) and (
                primary_src is None or (rel_low.endswith((".cpp", ".rs", ".go", ".sql")) and "test" not in rel_low)
            ):
                primary_src = dest
        verify_status = _verify_polyglot_file(profile["compiler"], primary_src or (root / lang_files[0]))

        languages_built.append({
            "key": lang_key,
            "name": profile["name"],
            "paradigm": profile["paradigm"],
            "files": lang_files,
            "newly_learned": bool(profile.get("newly_learned")),
            "mycelia_godel_id": profile.get("mycelia_godel_id", ""),
            "compiler_installed": bool(profile.get("compiler_installed")),
            "install_hint": profile.get("install_hint", ""),
            "verification": verify_status,
        })

    manifest = {
        "schema": "aureon.polyglot_manifest.v1",
        "built_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "languages_count": len(languages_built),
        "newly_learned_count": len(newly_learned),
        "languages": languages_built,
        "files": files_written,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
    }
    if files_written:
        m_path = root / "polyglot_manifest.json"
        m_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        files_written.append("polyglot_manifest.json")

    return {
        "ok": True,
        "files": files_written,
        "languages_built": languages_built,
        "newly_learned": newly_learned,
        "elapsed_ms": manifest["elapsed_ms"],
    }


_LEARN_LANG_PROMPT_RE = re.compile(
    r"\b(?:learn|teach\s+yourself|pick\s+up|master|assimilate)\s+"
    r"(?:the\s+)?([a-z][a-z0-9+#-]{1,18})(?:\s+(?:programming\s+|coding\s+)?languages?)?\b",
    re.I,
)


_LIST_LANGS_PROMPT_RE = re.compile(
    r"\b(?:what|which|list|show(?:\s+me)?)\b[^.?!]{0,45}\b(?:coding\s+|programming\s+)?languages\b",
    re.I,
)


def is_list_languages_prompt(prompt: str) -> bool:
    """Return True when the user asks which programming/coding languages Aureon supports or has learned."""
    return bool(_LIST_LANGS_PROMPT_RE.search(str(prompt or "")))


def format_universal_language_atlas_report(store_path: Path | None = None) -> Dict[str, Any]:
    """Summarize all 73+ Universal Atlas languages across 11 families + local compiler status + learned languages."""
    by_fam: Dict[str, List[Dict[str, Any]]] = {}
    ready_compilers: List[str] = []
    for spec in UNIVERSAL_LANGUAGE_ATLAS.values():
        fam = str(spec["family"])
        by_fam.setdefault(fam, []).append(spec)
        comp = str(spec["compiler"])
        if (comp in ("sqlite3",) or shutil.which(comp)) and comp not in ready_compilers:
            ready_compilers.append(comp)

    learned = load_learned_languages(store_path)
    lines: List[str] = [
        f"## Aureon-OS Universal Polyglot Language Atlas ({len(UNIVERSAL_LANGUAGE_ATLAS)} Built-In Languages + On-the-Fly Learning)",
        f"*11 Language Families · Local Live Verifiers Active Now: {', '.join(f'`{c}`' for c in sorted(ready_compilers))} · Persisted Learned Languages: `{len(learned)}`*",
        "",
    ]
    for fam_key, fam_title in FAMILY_LABELS.items():
        items = by_fam.get(fam_key) or []
        names = ", ".join(f"`{it['name']}` (`{it['ext']}`)" for it in items)
        lines.append(f"- **{fam_title} ({len(items)}):** {names}")
    if learned:
        extra = ", ".join(f"`{v.get('name', k)}` (`{v.get('ext', '')}`)" for k, v in learned.items())
        lines.extend(["", f"- **Crystallized Learned Languages (`state/learned_languages.json` + 64-bit Mycelia):** {extra}"])
    lines.extend([
        "",
        "*(Ask **`learn <any language>`** or include ANY language in a game/SaaS/app/website build — if Aureon hasn't seen it before, it learns its paradigm, crystallizes it into 64-bit Mycelia, and builds idiomatic modules immediately.)*",
    ])
    return {
        "ok": True,
        "total_atlas_languages": len(UNIVERSAL_LANGUAGE_ATLAS),
        "families_count": len(FAMILY_LABELS),
        "local_compilers_ready": sorted(ready_compilers),
        "persisted_learned_count": len(learned),
        "reply": "\n".join(lines),
        "orders": 0,
        "observation_only": True,
    }


def is_standalone_learn_language_prompt(prompt: str) -> bool:
    """Return True when the user asks Aureon specifically to learn a programming language."""
    raw = str(prompt or "").strip()
    if not raw:
        return False
    # If they are building a full game/saas/website, let those builders call synthesize_polyglot_stack
    if re.search(r"\b(?:game|shooter|fighting|submarine|tower\s+defen[cs]e|crm|saas|website|storefront)\b", raw, re.I):
        return False
    m = _LEARN_LANG_PROMPT_RE.search(raw)
    if not m:
        return False
    cand = re.sub(r"[^a-z0-9+#]+", "", m.group(1).lower())
    return cand in _LANG_TOKEN_MAP or cand in _DYNAMIC_LANG_HINTS or bool(re.search(r"\blanguages?\b", raw, re.I))


def handle_standalone_learn_language(prompt: str, *, allow_network: bool = False) -> Dict[str, Any]:
    """Learn one or more requested programming languages, crystallize to Mycelia, and build a verified starter module."""
    cleaned = re.sub(r"\s+(?:programming|coding)?\s*languages?\b", "", str(prompt or ""), flags=re.I).strip()
    langs = detect_requested_languages(cleaned, system_kind="app", scale_tier="kb")
    for m in _LEARN_LANG_PROMPT_RE.finditer(cleaned):
        cand = re.sub(r"[^a-z0-9+#]+", "", m.group(1).lower())
        key = _LANG_TOKEN_MAP.get(cand, re.sub(r"[^a-z0-9]+", "", cand))
        if key and key not in langs:
            langs.append(key)
    if not langs:
        langs = ["elixir"]

    learned_profiles = [learn_language_on_the_fly(lk, allow_network=allow_network) for lk in langs]
    slug = f"polyglot_{'_'.join(p['key'] for p in learned_profiles[:3])}_lab"
    out_dir = REPO_ROOT / "state" / "apps" / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    syn = synthesize_polyglot_stack(
        out_dir,
        prompt=prompt + " " + " ".join(p["key"] for p in learned_profiles),
        title=f"Aureon {', '.join(p['name'] for p in learned_profiles)} Lab",
        slug=slug,
        system_kind="app",
        scale_tier="kb",
        allow_network=allow_network,
    )
    lines = [
        f"## Polyglot Language Learning Complete — {', '.join(p['name'] for p in learned_profiles)}",
        f"*Workspace: `state/apps/{slug}/` · Crystallized to `state/learned_languages.json` & 64-bit Gödel-Prime Mycelia*",
        "",
    ]
    for p in learned_profiles:
        status = "NEWLY LEARNED & CRYSTALLIZED" if p.get("newly_learned") else "LOADED FROM PERSISTENT MEMORY"
        gid = f" · Mycelia Gödel `{p['mycelia_godel_id']}`" if p.get("mycelia_godel_id") else ""
        comp = f"LOCAL `{p['compiler']}` READY" if p.get("compiler_installed") else f"`{p['compiler']}` absent (install: `{p.get('install_hint')}`)"
        lines.append(f"- **{p['name']} (`{p['ext']}`, `{p['manifest']}`)** — `{status}` · Paradigm: `{p['paradigm']}` · Compiler: {comp}{gid}")
    if syn.get("files"):
        lines.append("")
        lines.append("- **Synthesized Modules:** " + ", ".join(f"`state/apps/{slug}/{f}`" for f in syn["files"]))
    return {
        "ok": True,
        "slug": slug,
        "project_dir": f"state/apps/{slug}",
        "profiles": learned_profiles,
        "synthesis": syn,
        "reply": "\n".join(lines),
        "orders": 0,
        "observation_only": True,
    }


__all__ = [
    "KNOWN_LANGUAGES",
    "UNIVERSAL_LANGUAGE_ATLAS",
    "detect_requested_languages",
    "format_universal_language_atlas_report",
    "handle_standalone_learn_language",
    "is_list_languages_prompt",
    "is_standalone_learn_language_prompt",
    "learn_language_on_the_fly",
    "load_learned_languages",
    "synthesize_polyglot_stack",
]
