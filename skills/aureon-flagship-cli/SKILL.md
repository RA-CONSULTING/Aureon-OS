---
name: aureon-flagship-cli
description: >-
  Operate the unified 100% in-house Aureon-OS Flagship 32K CLI, Sovereign
  Self-Governance Engine (`aureon govern` — HNC + 9-Node Auris + QueenConscience +
  Heart Charter), UnifiedToolbox (112+ tools across 7 layers), self-governing
  multi-step orchestrator (`aureon do`), Borg-Replicator skill assimilation
  (`aureon assimilate`), and GitHub + Hugging Face OSS Hub (`aureon hub`).
license: MIT
---

# Aureon Flagship 32K CLI, Self-Governance, Unified Toolbox & Open-Source Skill Hub

Use this skill whenever operating, testing, extending, or orchestrating tools and
composable L1–L4 skills inside **Aureon-OS** without external cloud LLMs.

## Core Operational Entrypoints

```bash
# Boot, arm, or inspect the entire live Aureon-OS stack (LLM :11435, HNC live daemon, :8792 Harness, Master, 4 venues)
python -m aureon.cli up
python -m aureon.cli services
python -m aureon.cli sh pytest tests/test_self_governance.py -q
python -m aureon.cli down

# Full-terminal Sovereign Cockpit TUI, Live Watch HUD, Categorized Command Palette & Themes
python -m aureon.cli dashboard
python -m aureon.cli dashboard --watch
python -m aureon.cli palette
python -m aureon.cli chat --theme emerald   # Themes: zorza, emerald, solar, mono

# 10-organ operational readiness preflight (weights, GPU, 32K ctx, HNC gears, tools, skills, vault)
python -m aureon.cli doctor

# Intrinsic Self-Governance (HNC + 9-Node Auris + QueenConscience + Heart Charter)
python -m aureon.cli govern status
python -m aureon.cli govern prove
python -m aureon.cli govern evaluate "Stream active wildfire and solar telemetry to monitor planetary health" --deep
python -m aureon.cli govern heart

# Browse, search, inspect JSON schema, or execute ANY tool across all 7 Aureon-OS layers
python -m aureon.cli tools list
python -m aureon.cli tools search "ruff ast lint"
python -m aureon.cli tools run ruff_check_file --args path=aureon/cli/flagship_cli.py
python -m aureon.cli tools schema --filter github

# Run self-governing multi-step tool-use + skill-use plans (`aureon do`; constructive capacity unlocked by default)
python -m aureon.cli do "Outline aureon/cli/skill_engine.py, run ruff quality lint, and certify the HNC kernel"

# Borg–Replicator On-The-Fly Skill Assimilation (`aureon assimilate` / `aureon replicate`)
python -m aureon.cli assimilate "Compute Levenshtein edit distance between 'kitten' and 'sitting'"
python -m aureon.cli assimilate prove
python -m aureon.cli assimilate ledger

# Execute, test, dynamically forge, or compose L1-L4 skills & workflows
python -m aureon.cli skills list --operational
python -m aureon.cli skills test
python -m aureon.cli run skill_sovereign_chief_architect --args dim=64
python -m aureon.cli skills forge "Write a Python function..."
python -m aureon.cli skills compose my_wf skill_hnc_wavepacket_audit skill_python_ruff_quality_gate

# Discover, inspect, and safely adopt open-source GitHub & Hugging Face tools/datasets/Spaces/SKILL.md
python -m aureon.cli hub catalog
python -m aureon.cli hub github "mcp server python" --license mit
python -m aureon.cli hub hf datasets "function calling"
python -m aureon.cli hub hf spaces "gradio mcp"
python -m aureon.cli hub skills
python -m aureon.cli hub export-skill skill_hnc_full_kernel_certification
```

## Safety & Provenance Boundaries

- **Stage-0 Secret Guard**: `.env`, private keys, SSH dirs, and credential files are blocked across all file, diff, lint, search, and AST tools.
- **Zero Untrusted Remote Exec**: Adopting remote GitHub repos or `SKILL.md` files verifies permissive SPDX licenses and synthesizes a fresh `SkillValidator` + `SAFE_BUILTINS` sandboxed skill rather than executing remote code directly.
- **Layer 01 Provenance**: All external GitHub, Hugging Face, and open-world records carry pinned URLs, license metadata, and UTC timestamps (`orders=0`).
