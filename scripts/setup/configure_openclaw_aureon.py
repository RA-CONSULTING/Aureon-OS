"""Configure OpenClaw (~/.openclaw/openclaw.json + skills) to run 100% locally on Aureon 7B & Aureon-OS.

Wires two local OpenAI-compatible sovereign providers into OpenClaw:
  1. ``aureon/aureon-7b-v65k``             -> http://127.0.0.1:11435/v1 (Direct GPU 7B + Conversational LoRA / GPNC + HNC v2)
  2. ``aureon-os/aureon-sovereign-harness`` -> http://127.0.0.1:8792/v1  (Full Aureon-OS HNC + Connectome + Swarm + Live APIs + 7B)

Usage:
    python scripts/setup/configure_openclaw_aureon.py
    python scripts/setup/configure_openclaw_aureon.py --primary aureon/aureon-7b-v65k
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]


def _deep_merge(base: dict[str, Any], patch: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in patch.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def build_aureon_openclaw_patch(
    *,
    primary_model: str = "aureon-os/aureon-sovereign-harness",
    aureon_7b_url: str = "http://127.0.0.1:11435/v1",
    aureon_harness_url: str = "http://127.0.0.1:8792/v1",
    workspace_dir: Path | None = None,
) -> dict[str, Any]:
    fallback = (
        "aureon/aureon-7b-v65k"
        if primary_model != "aureon/aureon-7b-v65k"
        else "aureon-os/aureon-sovereign-harness"
    )
    ws = str((workspace_dir or REPO_ROOT).resolve()).replace("\\", "/")
    return {
        "gateway": {
            "mode": "local",
            "bind": "loopback",
            "port": 18789,
            "http": {
                "endpoints": {
                    "chatCompletions": {
                        "enabled": True,
                    }
                }
            },
        },
        "models": {
            "mode": "merge",
            "providers": {
                "aureon": {
                    "baseUrl": aureon_7b_url,
                    "apiKey": "aureon-local-sovereign",
                    "api": "openai-completions",
                    "models": [
                        {
                            "id": "aureon-7b-v65k",
                            "name": "Aureon 7B Sovereign (Local GPU + HNC v2)",
                            "reasoning": False,
                            "input": ["text"],
                            "cost": {
                                "input": 0,
                                "output": 0,
                                "cacheRead": 0,
                                "cacheWrite": 0,
                            },
                            "contextWindow": 65536,
                            "maxTokens": 4096,
                        }
                    ],
                },
                "aureon-os": {
                    "baseUrl": aureon_harness_url,
                    "apiKey": "aureon-os-local-sovereign",
                    "api": "openai-completions",
                    "models": [
                        {
                            "id": "aureon-sovereign-harness",
                            "name": "Aureon-OS Full Sovereign Cognition (HNC + Connectome + 7B)",
                            "reasoning": False,
                            "input": ["text"],
                            "cost": {
                                "input": 0,
                                "output": 0,
                                "cacheRead": 0,
                                "cacheWrite": 0,
                            },
                            "contextWindow": 65536,
                            "maxTokens": 4096,
                        }
                    ],
                },
            },
        },
        "agents": {
            "entries": {
                "main": {
                    "workspace": ws,
                    "identity": {
                        "name": "Aureon",
                        "theme": "sovereign local HNC autonomous assistant",
                        "emoji": "⚡",
                    },
                }
            },
            "defaults": {
                "workspace": ws,
                "models": {
                    "aureon/aureon-7b-v65k": {"alias": "aureon7b"},
                    "aureon-os/aureon-sovereign-harness": {"alias": "aureon"},
                },
                "model": {
                    "primary": primary_model,
                    "fallbacks": [fallback],
                },
            }
        },
    }


def configure_openclaw(
    *,
    state_dir: Path | None = None,
    primary_model: str = "aureon-os/aureon-sovereign-harness",
) -> dict[str, Any]:
    oc_dir = state_dir or Path(os.environ.get("OPENCLAW_STATE_DIR") or (Path.home() / ".openclaw"))
    oc_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = oc_dir / "openclaw.json"

    existing: dict[str, Any] = {}
    if cfg_path.is_file():
        raw = cfg_path.read_text(encoding="utf-8").strip()
        if raw:
            existing = json.loads(raw)

    patch = build_aureon_openclaw_patch(primary_model=primary_model)
    merged = _deep_merge(existing, patch)
    cfg_path.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Install Aureon-OS skill into ~/.openclaw/skills/aureon-os/SKILL.md
    skills_root = oc_dir / "skills"
    skills_root.mkdir(parents=True, exist_ok=True)
    src_skill = REPO_ROOT / "skills" / "openclaw-aureon-os" / "SKILL.md"
    installed_skills: list[str] = []
    if src_skill.is_file():
        dst_dir = skills_root / "aureon-os"
        dst_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_skill, dst_dir / "SKILL.md")
        installed_skills.append(str(dst_dir / "SKILL.md"))

    molt_src = REPO_ROOT / "aureon-trading" / "skills" / "moltbook-interact"
    if (molt_src / "SKILL.md").is_file():
        molt_dst = skills_root / "moltbook-interact"
        if molt_dst.exists():
            shutil.rmtree(molt_dst)
        shutil.copytree(molt_src, molt_dst)
        installed_skills.append(str(molt_dst / "SKILL.md"))

    return {
        "ok": True,
        "config_path": str(cfg_path),
        "primary_model": primary_model,
        "providers": list(merged["models"]["providers"].keys()),
        "installed_skills": installed_skills,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Configure OpenClaw to run Aureon 7B and Aureon-OS locally.")
    parser.add_argument(
        "--primary",
        default="aureon-os/aureon-sovereign-harness",
        choices=("aureon/aureon-7b-v65k", "aureon-os/aureon-sovereign-harness"),
        help="Default primary model for OpenClaw agents.",
    )
    args = parser.parse_args()
    report = configure_openclaw(primary_model=args.primary)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
