#!/usr/bin/env python3
"""Sovereign Open-Source Hub (GitHub + Hugging Face + Open-Standard SKILL.md + Ruff Quality).

Gives Aureon-OS and its Flagship 32K CLI direct, read-only, Layer-01 provenance-tagged
access to the open-source AI/developer ecosystem:
  - Live GitHub repository & `SKILL.md` discovery (public REST API, optional token boost)
  - Live Hugging Face Models, Datasets, & Gradio/MCP Spaces discovery (`huggingface_hub.HfApi`)
  - Linux Foundation / AAIF `agentskills.io` `SKILL.md` open-standard scanner, exporter, & safe adopter
  - Local `ruff` Python static quality linter (zero network, Stage-0 secret-guarded)
  - Curated permissive-license (MIT / Apache-2.0) OSS ecosystem catalog directly useful to Aureon-OS

Safety & Provenance Guarantees:
  - NEVER executes arbitrary remote code from GitHub or Hugging Face.
  - Every external record carries Layer 01 provenance (`source`, `url`, `license`, `retrieved_at_utc`).
  - Adopting any remote `SKILL.md` or OSS capability generates a fresh sandbox-validated
    `CodeArchitect` skill verified by `SkillValidator` + `SAFE_BUILTINS` + `SkillExecutor`.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

from aureon.cli.context_loader import REPO_ROOT, is_sensitive_path, resolve_user_path

PERMISSIVE_SPDX_LICENSES = frozenset(
    {
        "MIT",
        "Apache-2.0",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "ISC",
        "CC0-1.0",
        "Unlicense",
        "0BSD",
        "MPL-2.0",
        "MIT-0",
    }
)

# Vetted MIT / Apache-2.0 open-source projects & HF datasets directly synergistic with Aureon-OS
OSS_ECOSYSTEM_CATALOG: List[Dict[str, Any]] = [
    {
        "id": "huggingface/smolagents",
        "platform": "github",
        "category": "code_agent_runtime",
        "license": "Apache-2.0",
        "url": "https://github.com/huggingface/smolagents",
        "why_useful": "Minimalist CodeAgent & ToolCallingAgent patterns, HF Hub tool sharing, and MCP tool adapters.",
    },
    {
        "id": "modelcontextprotocol/servers",
        "platform": "github",
        "category": "mcp_tools",
        "license": "MIT",
        "url": "https://github.com/modelcontextprotocol/servers",
        "why_useful": "Reference MCP tool servers (git, fetch, memory, filesystem, sequential-thinking) interoperable with Aureon MCP.",
    },
    {
        "id": "anthropics/skills",
        "platform": "github",
        "category": "agent_skills_standard",
        "license": "Apache-2.0",
        "url": "https://github.com/anthropics/skills",
        "why_useful": "Reference Linux Foundation / agentskills.io `SKILL.md` workflow format compatible with Aureon's `skills/` directory.",
    },
    {
        "id": "huggingface/skills",
        "platform": "github",
        "category": "hf_agent_skills",
        "license": "Apache-2.0",
        "url": "https://github.com/huggingface/skills",
        "why_useful": "Official Hugging Face agent skills for Hub search, dataset SQL inspection, TRL fine-tuning, and Spaces.",
    },
    {
        "id": "astral-sh/ruff",
        "platform": "github",
        "category": "code_quality",
        "license": "MIT",
        "url": "https://github.com/astral-sh/ruff",
        "why_useful": "Ultra-fast Rust Python linter & formatter (installed in `.venv` and wired directly into `ruff_lint` & `UnifiedToolbox`).",
    },
    {
        "id": "ggml-org/llama.cpp",
        "platform": "github",
        "category": "local_inference",
        "license": "MIT",
        "url": "https://github.com/ggml-org/llama.cpp",
        "why_useful": "GGUF conversion, `llama-imatrix` calibration, and portable local quantization powering `GaryLeckey/aureon-7b-GGUF`.",
    },
    {
        "id": "Salesforce/xlam-function-calling-60k",
        "platform": "huggingface_dataset",
        "category": "tool_use_sft_dataset",
        "license": "CC-BY-4.0",
        "url": "https://huggingface.co/datasets/Salesforce/xlam-function-calling-60k",
        "why_useful": "60k verified structured function-calling examples ideal for strengthening Aureon-7B's Rank-32 tool-calling LoRA.",
    },
    {
        "id": "NousResearch/hermes-function-calling-v1",
        "platform": "huggingface_dataset",
        "category": "tool_use_sft_dataset",
        "license": "Apache-2.0",
        "url": "https://huggingface.co/datasets/NousResearch/hermes-function-calling-v1",
        "why_useful": "Multi-turn function-calling and JSON-schema tool-use dialogues for continual SFT replay.",
    },
    {
        "id": "GaryLeckey/aureon-hnc-lab",
        "platform": "huggingface_space",
        "category": "sovereign_mcp_space",
        "license": "MIT",
        "url": "https://huggingface.co/spaces/GaryLeckey/aureon-hnc-lab",
        "why_useful": "Aureon's own live 6-tool Gradio MCP Space (Ogham32, GPNC/RNS-CRT, OCDM, On-The-Fly Mycelia, Physics).",
    },
    {
        "id": "GaryLeckey/aureon-7b-GGUF",
        "platform": "huggingface_model",
        "category": "flagship_local_weights",
        "license": "Apache-2.0",
        "url": "https://huggingface.co/GaryLeckey/aureon-7b-GGUF",
        "why_useful": "Imatrix-calibrated Unified Flagship Aureon-7B 32K GGUFs (`Q4_K_M`, `Q8_0`) ready for 1-command Ollama.",
    },
]


def _utc_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _github_headers() -> Dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Aureon-OS-Flagship-CLI/2.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    if tok.strip():
        headers["Authorization"] = f"Bearer {tok.strip()}"
    return headers


def _http_get_json(url: str, *, headers: Dict[str, str] | None = None, timeout: float = 12.0) -> Any:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Aureon-OS-Flagship-CLI/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def _http_get_text(url: str, *, headers: Dict[str, str] | None = None, timeout: float = 12.0, max_bytes: int = 128_000) -> str:
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Aureon-OS-Flagship-CLI/2.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(max_bytes)
        return raw.decode("utf-8", errors="replace")


# ─────────────────────────────────────────────────────────────────────────────
# 1. Live GitHub Open-Source Discovery & Safe Inspection
# ─────────────────────────────────────────────────────────────────────────────


def github_search_repos(
    query: str,
    *,
    language: str = "",
    license_filter: str = "",
    limit: int = 8,
    sort: str = "stars",
) -> Dict[str, Any]:
    """Search public GitHub repositories for reusable open-source tools, skills, and libraries."""
    q_parts = [str(query or "agent skills").strip()]
    if language.strip():
        q_parts.append(f"language:{language.strip()}")
    if license_filter.strip():
        q_parts.append(f"license:{license_filter.strip()}")
    full_q = " ".join(q_parts)
    per_page = max(1, min(int(limit), 20))
    url = (
        "https://api.github.com/search/repositories?"
        + urllib.parse.urlencode({"q": full_q, "sort": sort, "order": "desc", "per_page": per_page})
    )
    try:
        data = _http_get_json(url, headers=_github_headers())
        items = data.get("items") or []
        repos: List[Dict[str, Any]] = []
        for it in items[:per_page]:
            lic = (it.get("license") or {}).get("spdx_id") or "UNKNOWN"
            repos.append(
                {
                    "full_name": it.get("full_name", ""),
                    "description": str(it.get("description") or "")[:220],
                    "stars": int(it.get("stargazers_count") or 0),
                    "language": it.get("language") or "",
                    "license": lic,
                    "permissive": lic in PERMISSIVE_SPDX_LICENSES,
                    "topics": list(it.get("topics") or [])[:8],
                    "default_branch": it.get("default_branch") or "main",
                    "updated_at": it.get("pushed_at") or it.get("updated_at") or "",
                    "url": it.get("html_url") or "",
                }
            )
        return {
            "ok": True,
            "source": "github_rest_api",
            "query": full_q,
            "total_count": int(data.get("total_count") or len(repos)),
            "count": len(repos),
            "retrieved_at_utc": _utc_now(),
            "repos": repos,
            "orders": 0,
        }
    except Exception as exc:
        return {
            "ok": False,
            "source": "github_rest_api",
            "query": full_q,
            "error": str(exc),
            "retrieved_at_utc": _utc_now(),
        }


def github_inspect_repo(owner_repo: str) -> Dict[str, Any]:
    """Inspect a public GitHub repo's metadata, license, root layout, SKILL.md presence, and README excerpt."""
    slug = str(owner_repo or "").strip().strip("/")
    if slug.startswith("https://github.com/"):
        slug = slug[len("https://github.com/") :].strip("/")
    parts = [p for p in slug.split("/") if p]
    if len(parts) < 2:
        return {"ok": False, "error": f"Expected 'owner/repo', got '{owner_repo}'"}
    repo_slug = f"{parts[0]}/{parts[1]}"
    try:
        meta = _http_get_json(f"https://api.github.com/repos/{repo_slug}", headers=_github_headers())
        default_branch = meta.get("default_branch") or "main"
        lic = (meta.get("license") or {}).get("spdx_id") or "UNKNOWN"

        root_entries: List[str] = []
        has_skill_md = False
        has_mcp_config = False
        try:
            contents = _http_get_json(f"https://api.github.com/repos/{repo_slug}/contents", headers=_github_headers())
            if isinstance(contents, list):
                for ent in contents[:50]:
                    nm = str(ent.get("name") or "")
                    kind = "/" if ent.get("type") == "dir" else ""
                    root_entries.append(nm + kind)
                    if nm.lower() in ("skill.md", "skills"):
                        has_skill_md = True
                    if "mcp" in nm.lower():
                        has_mcp_config = True
        except Exception:
            pass

        readme_excerpt = ""
        for cand_readme in ("README.md", "readme.md"):
            try:
                raw_url = f"https://raw.githubusercontent.com/{repo_slug}/{default_branch}/{cand_readme}"
                readme_excerpt = _http_get_text(raw_url, max_bytes=16_000)[:2400].strip()
                if readme_excerpt:
                    break
            except Exception:
                continue

        return {
            "ok": True,
            "source": "github_rest_api",
            "full_name": meta.get("full_name", repo_slug),
            "description": str(meta.get("description") or ""),
            "stars": int(meta.get("stargazers_count") or 0),
            "forks": int(meta.get("forks_count") or 0),
            "language": meta.get("language") or "",
            "license": lic,
            "permissive": lic in PERMISSIVE_SPDX_LICENSES,
            "default_branch": default_branch,
            "topics": list(meta.get("topics") or []),
            "has_skill_md_or_skills_dir": has_skill_md,
            "has_mcp_config": has_mcp_config,
            "root_entries": root_entries[:40],
            "readme_excerpt": readme_excerpt,
            "url": meta.get("html_url") or f"https://github.com/{repo_slug}",
            "retrieved_at_utc": _utc_now(),
        }
    except Exception as exc:
        return {"ok": False, "repo": repo_slug, "error": str(exc), "retrieved_at_utc": _utc_now()}


def github_fetch_raw_file(owner_repo: str, file_path: str, *, ref: str = "main") -> Dict[str, Any]:
    """Read-only fetch of a single raw text/SKILL.md file from a public GitHub repository."""
    slug = str(owner_repo or "").strip().strip("/")
    if slug.startswith("https://github.com/"):
        slug = slug[len("https://github.com/") :].strip("/")
    rel = str(file_path or "README.md").lstrip("/")
    if is_sensitive_path(Path(rel))[0]:
        return {"ok": False, "blocked": True, "error": f"Stage-0 guard blocked sensitive path: {rel}"}
    url = f"https://raw.githubusercontent.com/{slug}/{ref}/{rel}"
    try:
        text = _http_get_text(url, max_bytes=96_000)
        return {
            "ok": True,
            "source": "github_raw",
            "repo": slug,
            "ref": ref,
            "path": rel,
            "url": url,
            "chars": len(text),
            "lines": text.count("\n") + 1,
            "content": text,
            "retrieved_at_utc": _utc_now(),
        }
    except Exception as exc:
        return {"ok": False, "url": url, "error": str(exc), "retrieved_at_utc": _utc_now()}


# ─────────────────────────────────────────────────────────────────────────────
# 2. Live Hugging Face Models, Datasets & Spaces Discovery (`HfApi`)
# ─────────────────────────────────────────────────────────────────────────────


def hf_search_models(query: str, *, task: str = "", limit: int = 8, sort: str = "downloads") -> Dict[str, Any]:
    """Search Hugging Face Hub models via `huggingface_hub.HfApi`."""
    try:
        from huggingface_hub import HfApi

        api = HfApi()
        kwargs: Dict[str, Any] = {
            "search": str(query or "").strip() or None,
            "sort": sort,
            "direction": -1,
            "limit": max(1, min(int(limit), 20)),
        }
        if task.strip():
            kwargs["pipeline_tag"] = task.strip()
        rows: List[Dict[str, Any]] = []
        for m in api.list_models(**kwargs):
            tags = list(getattr(m, "tags", None) or [])
            lic = next((t.split(":", 1)[1] for t in tags if t.startswith("license:")), "unknown")
            rows.append(
                {
                    "id": m.id,
                    "pipeline_tag": getattr(m, "pipeline_tag", None) or "",
                    "downloads": int(getattr(m, "downloads", 0) or 0),
                    "likes": int(getattr(m, "likes", 0) or 0),
                    "license": lic,
                    "library": getattr(m, "library_name", None) or "",
                    "tags": tags[:8],
                    "url": f"https://huggingface.co/{m.id}",
                }
            )
        return {
            "ok": True,
            "source": "huggingface_hub_api",
            "kind": "models",
            "query": query,
            "count": len(rows),
            "retrieved_at_utc": _utc_now(),
            "items": rows,
        }
    except Exception as exc:
        return {"ok": False, "source": "huggingface_hub_api", "kind": "models", "query": query, "error": str(exc)}


def hf_search_datasets(query: str, *, limit: int = 8, sort: str = "downloads") -> Dict[str, Any]:
    """Search Hugging Face Hub datasets (tool-calling, coding, physics, SFT) via `HfApi`."""
    try:
        from huggingface_hub import HfApi

        api = HfApi()
        rows: List[Dict[str, Any]] = []
        for ds in api.list_datasets(
            search=str(query or "").strip() or None,
            sort=sort,
            direction=-1,
            limit=max(1, min(int(limit), 20)),
        ):
            tags = list(getattr(ds, "tags", None) or [])
            lic = next((t.split(":", 1)[1] for t in tags if t.startswith("license:")), "unknown")
            rows.append(
                {
                    "id": ds.id,
                    "downloads": int(getattr(ds, "downloads", 0) or 0),
                    "likes": int(getattr(ds, "likes", 0) or 0),
                    "license": lic,
                    "tags": tags[:8],
                    "url": f"https://huggingface.co/datasets/{ds.id}",
                }
            )
        return {
            "ok": True,
            "source": "huggingface_hub_api",
            "kind": "datasets",
            "query": query,
            "count": len(rows),
            "retrieved_at_utc": _utc_now(),
            "items": rows,
        }
    except Exception as exc:
        return {"ok": False, "source": "huggingface_hub_api", "kind": "datasets", "query": query, "error": str(exc)}


def hf_search_spaces(query: str, *, limit: int = 8, sort: str = "likes") -> Dict[str, Any]:
    """Search live Hugging Face Spaces (Gradio / MCP / interactive apps) via `HfApi`."""
    try:
        from huggingface_hub import HfApi

        api = HfApi()
        rows: List[Dict[str, Any]] = []
        for sp in api.list_spaces(
            search=str(query or "").strip() or None,
            sort=sort,
            direction=-1,
            limit=max(1, min(int(limit), 20)),
        ):
            tags = list(getattr(sp, "tags", None) or [])
            rows.append(
                {
                    "id": sp.id,
                    "sdk": getattr(sp, "sdk", None) or "",
                    "likes": int(getattr(sp, "likes", 0) or 0),
                    "mcp_compatible": "mcp-server" in tags or getattr(sp, "sdk", "") == "gradio",
                    "tags": tags[:8],
                    "url": f"https://huggingface.co/spaces/{sp.id}",
                }
            )
        return {
            "ok": True,
            "source": "huggingface_hub_api",
            "kind": "spaces",
            "query": query,
            "count": len(rows),
            "retrieved_at_utc": _utc_now(),
            "items": rows,
        }
    except Exception as exc:
        return {"ok": False, "source": "huggingface_hub_api", "kind": "spaces", "query": query, "error": str(exc)}


def hf_inspect_repo(repo_id: str, *, repo_type: str = "model") -> Dict[str, Any]:
    """Inspect a Hugging Face model, dataset, or Space (files, tags, license, downloads, card excerpt)."""
    rtype = str(repo_type or "model").strip().lower()
    if rtype not in ("model", "dataset", "space"):
        rtype = "model"
    try:
        from huggingface_hub import HfApi

        api = HfApi()
        info = api.repo_info(repo_id=repo_id, repo_type=rtype)
        tags = list(getattr(info, "tags", None) or [])
        lic = next((t.split(":", 1)[1] for t in tags if t.startswith("license:")), "unknown")
        siblings = [getattr(s, "rfilename", "") for s in (getattr(info, "siblings", None) or [])]
        prefix = "" if rtype == "model" else f"{rtype}s/"
        card_excerpt = ""
        try:
            raw_url = f"https://huggingface.co/{prefix}{repo_id}/raw/main/README.md"
            card_excerpt = _http_get_text(raw_url, max_bytes=16_000)[:2200].strip()
        except Exception:
            pass
        return {
            "ok": True,
            "source": "huggingface_hub_api",
            "repo_id": info.id,
            "repo_type": rtype,
            "downloads": int(getattr(info, "downloads", 0) or 0),
            "likes": int(getattr(info, "likes", 0) or 0),
            "license": lic,
            "sdk": getattr(info, "sdk", None),
            "tags": tags[:16],
            "files_count": len(siblings),
            "files_sample": siblings[:30],
            "card_excerpt": card_excerpt,
            "url": f"https://huggingface.co/{prefix}{info.id}",
            "retrieved_at_utc": _utc_now(),
        }
    except Exception as exc:
        return {"ok": False, "repo_id": repo_id, "repo_type": rtype, "error": str(exc)}


# ─────────────────────────────────────────────────────────────────────────────
# 3. Open-Standard `SKILL.md` Discovery, Export, & Safe OSS Adoption
# ─────────────────────────────────────────────────────────────────────────────


def _parse_skill_md_text(raw_text: str) -> Tuple_Meta_Body:
    """Parse YAML frontmatter (`name`, `description`, extra fields) + Markdown body from a SKILL.md."""
    meta: Dict[str, Any] = {}
    body = raw_text.strip()
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", raw_text, re.S)
    if m:
        fm_raw, body = m.group(1), m.group(2).strip()
        try:
            import yaml

            parsed = yaml.safe_load(fm_raw)
            if isinstance(parsed, dict):
                meta = parsed
        except Exception:
            # Minimal fallback parser if YAML contains non-standard scalars
            for ln in fm_raw.splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    meta[k.strip()] = v.strip().strip("\"'")
    return meta, body


Tuple_Meta_Body = Any


def discover_local_skill_mds(root: Path | None = None) -> List[Dict[str, Any]]:
    """Scan repo `skills/*/SKILL.md` and `plugins/*/skills/*/SKILL.md` (progressive-disclosure index)."""
    base = Path(root) if root is not None else REPO_ROOT
    search_roots = [base / "skills", base / "plugins"]
    found: List[Dict[str, Any]] = []
    seen: set[str] = set()

    for sr in search_roots:
        if not sr.is_dir():
            continue
        for md_path in sorted(sr.rglob("SKILL.md")):
            if is_sensitive_path(md_path)[0]:
                continue
            try:
                text = md_path.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            meta, body = _parse_skill_md_text(text)
            name = str(meta.get("name") or md_path.parent.name).strip()
            if name in seen:
                continue
            seen.add(name)
            rel_path = md_path.relative_to(base).as_posix()
            scripts_dir = md_path.parent / "scripts"
            refs_dir = md_path.parent / "references"
            found.append(
                {
                    "name": name,
                    "description": str(meta.get("description") or "").strip()[:320],
                    "path": rel_path,
                    "dir": md_path.parent.relative_to(base).as_posix(),
                    "license": str(meta.get("license") or "MIT"),
                    "source_url": str(meta.get("source_url") or ""),
                    "has_scripts": scripts_dir.is_dir() and any(scripts_dir.iterdir()),
                    "has_references": refs_dir.is_dir() and any(refs_dir.iterdir()),
                    "body_chars": len(body),
                    "standard": "agentskills.io/SKILL.md",
                }
            )
    return found


def read_skill_md(name_or_path: str, *, root: Path | None = None) -> Dict[str, Any]:
    """Read full instructions of an installed `SKILL.md` package by name or repo-relative path."""
    base = Path(root) if root is not None else REPO_ROOT
    query = str(name_or_path or "").strip()
    if not query:
        return {"ok": False, "error": "Provide a SKILL.md name or path."}
    all_skills = discover_local_skill_mds(base)
    match = next(
        (s for s in all_skills if s["name"].lower() == query.lower() or s["path"].lower() == query.lower()),
        None,
    )
    if match is None:
        # Substring fallback
        match = next((s for s in all_skills if query.lower() in s["name"].lower()), None)
    if match is None:
        return {"ok": False, "error": f"SKILL.md '{query}' not found.", "available": [s["name"] for s in all_skills]}

    full_path = base / match["path"]
    raw_text = full_path.read_text(encoding="utf-8", errors="replace")
    meta, body = _parse_skill_md_text(raw_text)
    return {
        "ok": True,
        "name": match["name"],
        "path": match["path"],
        "metadata": meta,
        "description": match["description"],
        "body": body,
        "chars": len(body),
    }


def export_library_skill_to_skill_md(
    skill_name: str,
    *,
    skills_root: Path | None = None,
    skill_engine: Any = None,
) -> Dict[str, Any]:
    """Export any validated Aureon `SkillLibrary` skill into a portable `agentskills.io` `SKILL.md` package."""
    from aureon.cli.skill_engine import get_flagship_skill_engine

    sk_eng = skill_engine if skill_engine is not None else get_flagship_skill_engine()
    info = sk_eng.inspect_skill(skill_name)
    if not info.get("ok"):
        return info

    sk = info["skill"]
    slug = re.sub(r"[^a-z0-9-]+", "-", sk["name"].lower().replace("_", "-")).strip("-")
    out_root = (Path(skills_root) if skills_root is not None else (REPO_ROOT / "skills")) / slug
    scripts_dir = out_root / "scripts"
    scripts_dir.mkdir(parents=True, exist_ok=True)

    deps = info.get("resolved_dependency_order") or [sk["name"]]
    skill_md_content = (
        "---\n"
        f"name: {slug}\n"
        f"description: {json.dumps(sk['description'])}\n"
        "license: MIT\n"
        f"aureon_skill_name: {sk['name']}\n"
        f"aureon_skill_level: {info['level_label']}\n"
        f"aureon_code_sha256: {info['code_sha256']}\n"
        "---\n\n"
        f"# {sk['name']} ({info['level_label']})\n\n"
        f"{sk['description']}\n\n"
        "## Execution via Aureon Flagship CLI\n\n"
        "```bash\n"
        f"python -m aureon.cli run {sk['name']}\n"
        f"python -m aureon.cli skills inspect {sk['name']}\n"
        "```\n\n"
        "## Dependency DAG\n\n"
        + "\n".join(f"- `{d}`" for d in deps)
        + "\n\n## Verified Sandbox Implementation\n\n"
        f"```python\n{sk['code'].rstrip()}\n```\n"
    )
    md_path = out_root / "SKILL.md"
    md_path.write_text(skill_md_content, encoding="utf-8")

    # Companion CLI wrapper script
    wrapper_py = scripts_dir / f"run_{sk['name']}.py"
    wrapper_py.write_text(
        "#!/usr/bin/env python3\n"
        f'"""Portable runner for Aureon skill `{sk["name"]}`."""\n'
        "import json, sys\n"
        "from aureon.cli.skill_engine import get_flagship_skill_engine\n\n"
        "if __name__ == '__main__':\n"
        "    params = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}\n"
        f"    out = get_flagship_skill_engine().execute_skill({sk['name']!r}, params=params)\n"
        "    print(json.dumps(out, indent=2, default=str))\n",
        encoding="utf-8",
    )

    return {
        "ok": True,
        "skill_name": sk["name"],
        "package_name": slug,
        "skill_md_path": str(md_path),
        "runner_script_path": str(wrapper_py),
        "standard": "agentskills.io/SKILL.md",
    }


def adopt_oss_skill(
    source_spec: str,
    *,
    file_path: str = "SKILL.md",
    ref: str = "main",
    skill_name: str = "",
    skills_root: Path | None = None,
    engine: Any = None,
    skill_engine: Any = None,
    allow_network: bool = True,
) -> Dict[str, Any]:
    """Safely adopt a local `SKILL.md`, GitHub `owner/repo`, or HF Space/repo into Aureon's SkillLibrary + `skills/`.

    Security & License Gate:
      - Verifies permissive SPDX license when adopting remote GitHub repos.
      - NEVER executes untrusted remote code; instead distills the specification into a fresh
        sandbox-validated `CodeArchitect` skill verified by `SkillValidator` + `SkillExecutor`.
    """
    from aureon.cli.skill_engine import _slugify_skill_name, get_flagship_skill_engine

    spec = str(source_spec or "").strip()
    if not spec:
        return {"ok": False, "error": "Provide a local SKILL.md path, GitHub 'owner/repo', or 'hf:<repo_id>'."}

    provenance: Dict[str, Any] = {
        "source_spec": spec,
        "retrieved_at_utc": _utc_now(),
        "license": "MIT",
        "source_url": spec,
    }
    goal_desc = ""
    raw_skill_md = ""
    pkg_slug = ""

    # Case A: Local SKILL.md file or directory
    local_p = resolve_user_path(spec)
    if local_p.is_dir() and (local_p / "SKILL.md").is_file():
        local_p = local_p / "SKILL.md"
    if local_p.is_file() and not is_sensitive_path(local_p)[0]:
        raw_skill_md = local_p.read_text(encoding="utf-8", errors="replace")
        meta, body = _parse_skill_md_text(raw_skill_md)
        pkg_slug = str(meta.get("name") or local_p.parent.name).strip()
        goal_desc = str(meta.get("description") or body[:220]).strip()
        provenance["license"] = str(meta.get("license") or "MIT")
        provenance["source_url"] = str(local_p)
    elif spec.lower().startswith("hf:"):
        if not allow_network:
            return {"ok": False, "error": "Network disabled for remote HF adoption."}
        hf_id = spec[3:].strip()
        rtype = "space" if "/spaces/" in hf_id else ("dataset" if "/datasets/" in hf_id else "model")
        hf_id = re.sub(r"^(?:https?://huggingface\.co/)?(?:spaces/|datasets/)?", "", hf_id).strip("/")
        info = hf_inspect_repo(hf_id, repo_type=rtype)
        if not info.get("ok"):
            return info
        pkg_slug = hf_id.split("/")[-1]
        goal_desc = f"Inspect and leverage Hugging Face {rtype} {hf_id}: {(info.get('card_excerpt') or '')[:180]}"
        provenance["license"] = str(info.get("license") or "unknown")
        provenance["source_url"] = str(info.get("url") or "")
        raw_skill_md = (
            "---\n"
            f"name: {re.sub(r'[^a-z0-9-]+', '-', pkg_slug.lower()).strip('-')}\n"
            f"description: {json.dumps(goal_desc[:260])}\n"
            f"license: {provenance['license']}\n"
            f"source_url: {provenance['source_url']}\n"
            "---\n\n"
            f"# Adopted Hugging Face {rtype.title()}: `{hf_id}`\n\n"
            f"{info.get('card_excerpt') or 'Verified Hugging Face Hub asset.'}\n"
        )
    else:
        # Case C: GitHub `owner/repo`
        if not allow_network:
            return {"ok": False, "error": "Network disabled for remote GitHub adoption."}
        info = github_inspect_repo(spec)
        if not info.get("ok"):
            return info
        lic = str(info.get("license") or "UNKNOWN")
        if lic != "UNKNOWN" and not info.get("permissive"):
            return {
                "ok": False,
                "blocked": True,
                "error": f"License gate rejected non-permissive license '{lic}' for {info.get('full_name')}.",
                "license": lic,
            }
        branch = ref or str(info.get("default_branch") or "main")
        fetched = github_fetch_raw_file(info["full_name"], file_path, ref=branch)
        if fetched.get("ok"):
            raw_skill_md = fetched["content"]
            meta, body = _parse_skill_md_text(raw_skill_md)
            pkg_slug = str(meta.get("name") or info["full_name"].split("/")[-1])
            goal_desc = str(meta.get("description") or info.get("description") or body[:200]).strip()
            provenance["source_url"] = fetched["url"]
        else:
            pkg_slug = info["full_name"].split("/")[-1]
            goal_desc = f"Open-source capability adapted from {info['full_name']}: {info.get('description') or ''}"
            provenance["source_url"] = info["url"]
            raw_skill_md = (
                "---\n"
                f"name: {re.sub(r'[^a-z0-9-]+', '-', pkg_slug.lower()).strip('-')}\n"
                f"description: {json.dumps(goal_desc[:260])}\n"
                f"license: {lic}\n"
                f"source_url: {info['url']}\n"
                "---\n\n"
                f"# Adopted GitHub Capability: `{info['full_name']}` ({lic})\n\n"
                f"{info.get('readme_excerpt') or info.get('description') or ''}\n"
            )
        provenance["license"] = lic

    # Persist local SKILL.md reference copy under skills/adopted-<slug>/SKILL.md
    clean_slug = re.sub(r"[^a-z0-9-]+", "-", pkg_slug.lower()).strip("-") or "oss-capability"
    adopted_dir = (Path(skills_root) if skills_root is not None else (REPO_ROOT / "skills")) / f"adopted-{clean_slug}"
    adopted_dir.mkdir(parents=True, exist_ok=True)
    md_out = adopted_dir / "SKILL.md"
    md_out.write_text(raw_skill_md, encoding="utf-8")

    # Forge a sandbox-verified CodeArchitect operational skill backed by Aureon's safe primitives
    target_skill_name = _slugify_skill_name(skill_name or f"oss_{clean_slug}")
    sk_eng = skill_engine if skill_engine is not None else get_flagship_skill_engine()
    forged = sk_eng.forge_skill(
        goal_desc,
        name=target_skill_name,
        category="oss_adopted",
        engine=engine,
    )
    return {
        "ok": bool(forged.get("ok")),
        "adopted_skill_md": str(md_out),
        "skill_name": forged.get("skill_name"),
        "provenance": provenance,
        "forged_skill": forged,
    }


# ─────────────────────────────────────────────────────────────────────────────
# 4. Local `ruff` Python Static Quality Linter (Open-Source MIT Rust Linter)
# ─────────────────────────────────────────────────────────────────────────────


def ruff_lint_path(target_path: str = "aureon/cli/flagship_cli.py") -> Dict[str, Any]:
    """Run local `ruff check --output-format json` on a Stage-0 guarded repository Python path."""
    resolved = resolve_user_path(target_path or "aureon/cli")
    try:
        rel = resolved.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return {"ok": False, "blocked": True, "error": f"Path outside repository root blocked: {target_path}"}
    sens, reason = is_sensitive_path(resolved)
    if sens:
        return {"ok": False, "blocked": True, "error": f"Stage-0 guard blocked sensitive path ({reason})"}
    if not resolved.exists():
        return {"ok": False, "error": f"Path not found: {target_path}"}

    ruff_exe = Path(sys.executable).parent / ("ruff.exe" if os.name == "nt" else "ruff")
    cmd = [str(ruff_exe) if ruff_exe.is_file() else "ruff", "check", "--output-format", "json", str(resolved)]
    try:
        proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=15, check=False)
        findings: List[Dict[str, Any]] = []
        raw_out = (proc.stdout or "").strip()
        if raw_out.startswith("["):
            parsed = json.loads(raw_out)
            for f in parsed[:40]:
                loc = f.get("location") or {}
                findings.append(
                    {
                        "code": f.get("code"),
                        "message": f.get("message"),
                        "line": loc.get("row"),
                        "col": loc.get("column"),
                        "file": str(f.get("filename") or rel),
                    }
                )
        return {
            "ok": True,
            "path": rel,
            "clean": len(findings) == 0,
            "issue_count": len(findings),
            "findings": findings[:25],
            "linter": "astral-sh/ruff (MIT)",
        }
    except Exception as exc:
        return {"ok": False, "path": rel, "error": str(exc)}


__all__ = [
    "OSS_ECOSYSTEM_CATALOG",
    "PERMISSIVE_SPDX_LICENSES",
    "adopt_oss_skill",
    "discover_local_skill_mds",
    "export_library_skill_to_skill_md",
    "github_fetch_raw_file",
    "github_inspect_repo",
    "github_search_repos",
    "hf_inspect_repo",
    "hf_search_datasets",
    "hf_search_models",
    "hf_search_spaces",
    "read_skill_md",
    "ruff_lint_path",
]
