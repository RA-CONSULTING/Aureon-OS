---
name: aureon-total-cli-unification-and-benchmark
description: Access, inspect, probe, and invoke all 62+ Aureon-OS packages through `aureon.cmd organs`, and run the 16-Squad closed-loop Pass-1 Audit -> Self-Repair -> Pass-2 Retest & 8-Axis CLI Agent Benchmark via `aureon.cmd unify` / `aureon.cmd cli-bench`.
---

# Aureon Total CLI Unification, 62-Package Organ Bridge & 16-Squad Benchmark

## 1. Universal 62-Package CLI Organ Bridge (`aureon.cmd organs` / `/organs`)
- `aureon.cmd organs list` — Lists all 62+ `aureon/*` packages with their owning Autonomous Agent Squad (`S01`..`S16`) and Canonical Domain (`D01`..`D12`).
- `aureon.cmd organs inspect <package_or_module>` — AST-inspects every module, public class, public function signature, and ready-to-run `aureon.cmd organs call` command.
- `aureon.cmd organs probe [all | <package>]` — Verifies 100% `.py` AST syntax and live package importability across all 62 packages.
- `aureon.cmd organs call <aureon.pkg.mod:symbol> [--args '{...}'] [--dry-run]` — Stage-0 self-governed universal CLI symbol invoker (`orders=0`, `observation_only=True`).

## 2. Closed-Loop 16-Squad Audit, Self-Repair, Retest & Benchmark (`aureon.cmd unify` / `aureon.cmd cli-bench`)
- `aureon.cmd unify` — Runs Pass-1 Validation across all 62 packages, all 51 CLI subcommands, all 437+ tools, 44 skills, and 5-stage Deep Audit -> triggers Autonomous Self-Repair if needed -> runs Pass-2 Full Retest + 8-Axis Quantitative Agent Benchmark and mints the signed 2-page PDF report.
- `aureon.cmd cli-bench` — Runs the fast 8-Axis CLI & Autonomous Agent Benchmark against 8 global CLI platforms.
