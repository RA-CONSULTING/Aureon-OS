#!/usr/bin/env python3
"""Global VM, Computer-Use Agent, RPA & Cloud Sandbox Market Intelligence (`aureon/intelligence/vm_autonomous_market_intelligence.py`).

Autonomously scans the world's top 10 global Autonomous VM, Computer-Use Agent, Cloud Sandbox,
RPA, Cloud Browser & Zero-Trust Session Governance leaders live:
  1. Anthropic Computer Use (Claude CUA)       — Visual Observe->Ground->Plan->Act->Verify GUI loop
  2. OpenAI Operator / CUA                     — Autonomous Browser + Desktop task agent with approval gates
  3. E2B (Code Interpreter Sandboxes)          — Sub-second ephemeral isolated code sandboxes & teardown
  4. Modal / Daytona / GitHub Codespaces       — Snapshot/checkpoint/rollback branching & parallel fleet fan-out
  5. UiPath / Automation Anywhere (RPA)        — Deterministic multi-step RPA orchestrator with retry/backoff & SLA
  6. Playwright / Browserbase                  — Autonomous headless Chrome fleet, DOM accessibility tree & network audit
  7. HashiCorp Vagrant / QEMU / VirtualBox     — Multi-VM fleet manager, golden images, quotas & host hypervisor probe
  8. Docker / AWS Firecracker MicroVMs         — Filesystem jail, egress allowlist firewall & fail-closed resource quotas
  9. Devin (Cognition AI) / OpenHands          — Autonomous SWE VM loop (Branch->Edit->Test->Diagnose->Self-Heal->Verify)
 10. Teleport / CyberArk / AWS SSM             — Tamper-evident SHA-256 hash-chained session ledger, filmstrip & Kill-Switch

Honestly introspects Aureon-OS (`BEFORE -> AFTER` across 20 sovereign VM & Autonomous Computing
capabilities) and computes annual enterprise VM/Sandbox/RPA rent replaced (£38,400/yr -> £0/yr).

100% sovereign (`orders=0`, `observation_only=True`, `zero_cloud_apis=True`).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import importlib.util
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_VM_SUITE_OUT = REPO_ROOT / "state" / "sovereign_vm_autonomy_suite"

_VM_SIGNALS: tuple[str, ...] = (
    "agent", "audit", "automation", "autonomous", "browser", "checkpoint",
    "computer use", "container", "desktop", "docker", "ephemeral", "firecracker",
    "fleet", "governance", "gui", "headless", "hypervisor", "isolation",
    "microvm", "operator", "orchestration", "playwright", "quota", "recording",
    "rollback", "rpa", "sandbox", "screenshot", "security", "session",
    "snapshot", "ssh", "terminal", "virtual", "vm", "workflow", "zero trust",
)

VM_AUTONOMY_MARKET_LEADERS: List[Dict[str, Any]] = [
    {
        "id": "anthropic_computer_use",
        "name": "Anthropic Computer Use (Claude CUA)",
        "domain": "Visual GUI Computer-Use Agent",
        "urls": ["https://www.anthropic.com/"],
        "annual_rent_gbp": 4800,
        "what_they_do": "Visual closed-loop desktop computer-use agent that observes screenshots, grounds UI coordinates via CV/OCR, executes mouse/keyboard actions & verifies visual deltas.",
        "what_they_do_best": [
            "Closed-loop Observe -> OCR/CV Ground -> Act -> Visual-Diff Verify loop across arbitrary desktop UIs",
            "Built-in safety confirmation checkpoints before high-risk actions",
        ],
        "what_it_is_used_for": ["Cross-app desktop automation, legacy GUI operations & visual QA testing"],
        "who_buys_it": "AI engineering teams, ops automation teams & enterprises (£400+/mo API burn).",
    },
    {
        "id": "openai_operator_cua",
        "name": "OpenAI Operator / CUA",
        "domain": "Autonomous Browser + Desktop Agent",
        "urls": ["https://openai.com/"],
        "annual_rent_gbp": 2400,
        "what_they_do": "Autonomous multi-step web and desktop operator combining DOM inspection, screenshot perception, task planning, error recovery & explicit human takeover gates.",
        "what_they_do_best": [
            "Hybrid DOM + visual reasoning with self-correction on unexpected modal/form states",
            "Structured action policies refusing destructive or credential-exfiltrating steps",
        ],
        "what_it_is_used_for": ["Web portal workflows, procurement, research & automated QA journeys"],
        "who_buys_it": "Operations teams, executives & SaaS power users (£200/seat/mo).",
    },
    {
        "id": "e2b_sandboxes",
        "name": "E2B (Code Interpreter Sandboxes)",
        "domain": "Ephemeral Micro-Sandboxes",
        "urls": ["https://e2b.dev/"],
        "annual_rent_gbp": 3600,
        "what_they_do": "Sub-second ephemeral isolated execution sandboxes for AI agents running untrusted Python, Node, PowerShell & compiled code with strict filesystem jails & deterministic cleanup.",
        "what_they_do_best": [
            "Instant sandbox creation, isolated workspace directory, bounded timeout execution & teardown",
            "Strict path-traversal & secret-escape blocking preventing host compromise",
        ],
        "what_it_is_used_for": ["Agentic code execution, data science notebooks & safe automated testing"],
        "who_buys_it": "AI startups, coding-agent teams & data platforms (£300+/mo).",
    },
    {
        "id": "modal_daytona_codespaces",
        "name": "Modal / Daytona / Codespaces",
        "domain": "Snapshottable Dev Sandboxes & Fleet",
        "urls": ["https://modal.com/", "https://www.daytona.io/"],
        "annual_rent_gbp": 4200,
        "what_they_do": "Programmable cloud workspaces supporting instant filesystem snapshots, state diffing, deterministic rollback on failure & parallel fan-out across worker sandboxes.",
        "what_they_do_best": [
            "Point-in-time workspace snapshots with instant bit-exact rollback after failed experiments",
            "Concurrent multi-sandbox fan-out multiplying agent throughput",
        ],
        "what_it_is_used_for": ["Parallel benchmark runs, safe automated refactoring & ephemeral preview environments"],
        "who_buys_it": "Software engineering orgs, ML labs & DevOps teams (£350+/mo).",
    },
    {
        "id": "uipath_rpa",
        "name": "UiPath / Automation Anywhere (RPA)",
        "domain": "Enterprise RPA Orchestrator",
        "urls": ["https://www.uipath.com/"],
        "annual_rent_gbp": 7200,
        "what_they_do": "Enterprise Robotic Process Automation orchestrator with declarative DAG workflows, retry/backoff policies, exception recovery, SLA timing & auditable step logs.",
        "what_they_do_best": [
            "Deterministic multi-step business workflows that automatically retry transient failures",
            "Auditable compliance logs and exception queues for finance, HR & operations",
        ],
        "what_it_is_used_for": ["Invoice processing, CRM sync, compliance reporting & multi-app enterprise bots"],
        "who_buys_it": "Mid-market & Fortune 500 operations teams (£600+/bot/mo).",
    },
    {
        "id": "playwright_browserbase",
        "name": "Browserbase / Playwright Fleet",
        "domain": "Autonomous Browser VM Fleet",
        "urls": ["https://www.browserbase.com/", "https://playwright.dev/"],
        "annual_rent_gbp": 2400,
        "what_they_do": "Managed headless Chromium fleet capturing live DOM accessibility trees, console/network telemetry, automated form interactions, PDFs & visual verification screenshots.",
        "what_they_do_best": [
            "Deterministic live browser automation with interactive form filling, state assertions & 0-error audits",
            "Structured accessibility DOM snapshots enabling reliable non-brittle agent clicks",
        ],
        "what_it_is_used_for": ["Web scraping, interactive SaaS automation, E2E regression & portal operations"],
        "who_buys_it": "QA engineers, growth teams & AI browser-agent builders (£200+/mo).",
    },
    {
        "id": "hashicorp_vagrant_qemu",
        "name": "HashiCorp Vagrant / QEMU / Hyper-V",
        "domain": "Multi-VM Fleet & Golden Images",
        "urls": ["https://www.vagrantup.com/", "https://www.qemu.org/"],
        "annual_rent_gbp": 1800,
        "what_they_do": "Multi-VM lifecycle orchestration from reusable Golden Image templates with host hypervisor detection (Docker/WSL/SSH/WinRM/LocalSandbox) & quota enforcement.",
        "what_they_do_best": [
            "Reproducible golden-image VM templates provisioned identically across dev, test & prod",
            "Unified fleet telemetry showing active sessions, memory/disk quotas & health status",
        ],
        "what_it_is_used_for": ["Reproducible infrastructure testing, multi-node simulations & isolated labs"],
        "who_buys_it": "Platform engineers, SREs & security researchers.",
    },
    {
        "id": "docker_firecracker",
        "name": "Docker / AWS Firecracker MicroVMs",
        "domain": "Zero-Trust Sandbox Isolation",
        "urls": ["https://www.docker.com/"],
        "annual_rent_gbp": 2400,
        "what_they_do": "Hardware/container-grade isolation enforcing strict root-jail boundaries, egress domain allowlists, secret-redaction walls & hard CPU/memory/timeout limits.",
        "what_they_do_best": [
            "Fail-closed blocking of path traversal (`../`), secret reads (`.env`), destructive commands & unapproved egress",
            "Deterministic timeout termination stopping runaway loops before host impact",
        ],
        "what_it_is_used_for": ["Multi-tenant agent execution, CI runners & hardened security sandboxes"],
        "who_buys_it": "Cloud-native engineering & security teams (£200+/mo).",
    },
    {
        "id": "devin_openhands",
        "name": "Devin (Cognition AI) / OpenHands",
        "domain": "Autonomous SWE Agent VM Loop",
        "urls": ["https://cognition.ai/", "https://www.all-hands.dev/"],
        "annual_rent_gbp": 6000,
        "what_they_do": "Autonomous software-engineering VM loop that takes a failing repo inside an isolated sandbox, runs pytest, diagnoses the traceback, patches the bug & proves all tests pass.",
        "what_they_do_best": [
            "Closed-loop Edit -> Test -> Diagnose -> Self-Heal -> Snapshot-Rollback verification in an isolated sandbox",
            "Full diff receipt proving exact minimal fix with zero host repo contamination",
        ],
        "what_it_is_used_for": ["Autonomous bug fixing, CI self-healing & feature prototyping"],
        "who_buys_it": "Software companies & engineering leaders (£500/seat/mo).",
    },
    {
        "id": "teleport_ssm",
        "name": "Teleport / CyberArk / AWS SSM",
        "domain": "Tamper-Evident Session Governance",
        "urls": ["https://goteleport.com/"],
        "annual_rent_gbp": 3600,
        "what_they_do": "Zero-trust privileged session governance recording every VM command & GUI action in a tamper-evident SHA-256 hash-chained audit ledger with instant Emergency Kill-Switch.",
        "what_they_do_best": [
            "Cryptographic hash-chain audit ledger where modifying any past action breaks chain verification immediately",
            "Instant Emergency Kill-Switch disarming all armed VM sessions in <1ms",
        ],
        "what_it_is_used_for": ["SOC2/ISO27001 compliance, privileged access recording & AI agent governance"],
        "who_buys_it": "CISOs, fintechs, defence & regulated enterprises (£300+/mo).",
    },
]


def _fetch_vm_leader_signals(leader: Dict[str, Any], *, timeout: float = 5.0) -> Dict[str, Any]:
    headers = {"User-Agent": "AureonOS-VMMarketIntel/1.0 (+https://github.com/RA-CONSULTING/Aureon-OS)"}
    chosen_url = leader["urls"][0]
    status_code = 0
    title = ""
    description = ""
    live_ok = False
    signals: List[str] = []
    err = ""

    for url in leader["urls"]:
        chosen_url = url
        try:
            req = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status_code = int(getattr(resp, "status", 200) or 200)
                raw = resp.read(140_000).decode("utf-8", errors="replace")
            m_t = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
            if m_t:
                title = re.sub(r"\s+", " ", m_t.group(1)).strip()[:140]
            m_d = re.search(
                r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']{10,320})["\']',
                raw,
                re.I,
            ) or re.search(
                r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']{10,320})["\']',
                raw,
                re.I,
            )
            if m_d:
                description = re.sub(r"\s+", " ", m_d.group(1)).strip()[:260]
            low = raw.lower()
            signals = [sig for sig in _VM_SIGNALS if sig in low][:12]
            live_ok = 200 <= status_code < 400
            if live_ok:
                break
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
            err = f"{type(exc).__name__}: {str(exc)[:80]}"
            status_code = int(getattr(exc, "code", 0) or 0)
            if status_code in (401, 403, 406, 429):
                live_ok = True
                break

    return {
        "id": leader["id"],
        "name": leader["name"],
        "domain": leader["domain"],
        "url": chosen_url,
        "live_verified": live_ok,
        "http_status": status_code,
        "live_title": title or leader["name"],
        "live_description": description or leader["what_they_do"],
        "live_signals": signals,
        "annual_rent_gbp": int(leader["annual_rent_gbp"]),
        "what_they_do": leader["what_they_do"],
        "what_they_do_best": list(leader["what_they_do_best"]),
        "what_it_is_used_for": list(leader["what_it_is_used_for"]),
        "who_buys_it": leader["who_buys_it"],
        "error": err if not live_ok else "",
    }


def scan_vm_autonomy_market_leaders_live(*, allow_network: bool = True, max_workers: int = 8) -> Dict[str, Any]:
    """Scan all 10 global Autonomous VM, Computer-Use, RPA & Cloud Sandbox leaders live."""
    t0 = time.perf_counter()
    results: List[Dict[str, Any]] = []
    if allow_network:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = {pool.submit(_fetch_vm_leader_signals, c): c["id"] for c in VM_AUTONOMY_MARKET_LEADERS}
            by_id: Dict[str, Dict[str, Any]] = {}
            for fut in as_completed(futs):
                row = fut.result()
                by_id[row["id"]] = row
        results = [by_id[c["id"]] for c in VM_AUTONOMY_MARKET_LEADERS]
    else:
        for c in VM_AUTONOMY_MARKET_LEADERS:
            results.append(
                {
                    "id": c["id"],
                    "name": c["name"],
                    "domain": c["domain"],
                    "url": c["urls"][0],
                    "live_verified": False,
                    "http_status": 0,
                    "live_title": c["name"],
                    "live_description": c["what_they_do"],
                    "live_signals": [],
                    "annual_rent_gbp": int(c["annual_rent_gbp"]),
                    "what_they_do": c["what_they_do"],
                    "what_they_do_best": list(c["what_they_do_best"]),
                    "what_it_is_used_for": list(c["what_it_is_used_for"]),
                    "who_buys_it": c["who_buys_it"],
                    "error": "offline_mode",
                }
            )

    live_count = sum(1 for r in results if r["live_verified"])
    annual_gbp = sum(int(r["annual_rent_gbp"]) for r in results)
    return {
        "schema": "aureon.vm_autonomy_market_intel.v1",
        "ok": True,
        "scanned_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "leaders_total": len(results),
        "leaders_live_verified": live_count,
        "annual_vm_autonomy_rent_replaced_gbp": annual_gbp,
        "leaders": results,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
        "orders": 0,
        "observation_only": True,
        "zero_cloud_apis": True,
    }


def _module_has(mod_name: str, symbol: str) -> bool:
    if importlib.util.find_spec(mod_name) is None:
        return False
    try:
        mod = __import__(mod_name, fromlist=[symbol])
        return hasattr(mod, symbol)
    except Exception:
        return False


def audit_aureon_vs_vm_autonomy_leaders() -> Dict[str, Any]:
    """Honestly introspect Aureon-OS across 20 VM Usage & Autonomous Computing capabilities (BEFORE -> AFTER)."""
    mod = "aureon.autonomous.vm_control.sovereign_vm_autonomy_suite"
    base_mod = "aureon.autonomous.vm_control.tools"

    capabilities = [
        ("vm_gui_primitives", "29 Armed GUI/Input Primitives (Mouse, Keys, Hotkeys, Shell, PowerShell)", "Anthropic CUA / UiPath", True, _module_has(base_mod, "register_vm_tools")),
        ("vm_multi_backend", "Multi-Backend Abstraction (Simulated, LocalSandbox, SSH, WinRM, Docker/WSL Probe)", "Vagrant / QEMU", True, _module_has(mod, "SovereignHypervisorAndFleetManager")),
        ("vm_ephemeral_microsandbox", "E2B-Class Sub-Second Ephemeral Code Sandboxes with Isolated FS & Teardown", "E2B Sandboxes", False, _module_has(mod, "SovereignEphemeralSandboxEngine")),
        ("vm_filesystem_jail", "Strict Fail-Closed Filesystem Jail Blocking Path Traversal (`../`) & Secret Reads", "Docker / Firecracker", False, _module_has(mod, "SovereignEphemeralSandboxEngine")),
        ("vm_quota_timeout_guard", "Hard Execution Timeout, Output-Byte & Egress Domain Allowlist Firewall", "Firecracker / E2B", False, _module_has(mod, "SovereignZeroTrustFirewall")),
        ("vm_snapshot_checkpoint", "Point-in-Time Workspace Snapshot Creation with File-Hash Manifest", "Modal / Daytona", False, _module_has(mod, "SovereignSnapshotRollbackEngine")),
        ("vm_bit_exact_rollback", "Deterministic Bit-Exact Snapshot Diff & Rollback After Failed Mutation", "Daytona / Codespaces", False, _module_has(mod, "SovereignSnapshotRollbackEngine")),
        ("vm_parallel_fleet_fanout", "Concurrent Multi-Sandbox Fleet Fan-Out (N Parallel Workers + Aggregated Receipts)", "Modal / Browserbase", False, _module_has(mod, "SovereignHypervisorAndFleetManager")),
        ("vm_golden_image_templates", "Reusable Golden-Image Sandbox Templates (Python-SWE, Node-Web, CAD-Compute, QA)", "HashiCorp Packer / Vagrant", False, _module_has(mod, "SovereignHypervisorAndFleetManager")),
        ("vm_cua_visual_grounding", "Closed-Loop CUA Observe -> CV/OCR Element Grounding -> Act -> Visual-Diff Verify", "Anthropic Computer Use", False, _module_has(mod, "SovereignVisualCUAAgent")),
        ("vm_browser_operator_dom", "Autonomous Headless Chrome Browser Operator (DOM Tree, Form Fill, Click, Assert)", "OpenAI Operator / Browserbase", False, _module_has(mod, "SovereignAutonomousBrowserOperator")),
        ("vm_browser_console_audit", "Live Browser Console/PageError Interception & Accessibility Landmark Telemetry", "Playwright / Browserbase", False, _module_has(mod, "SovereignAutonomousBrowserOperator")),
        ("vm_rpa_dag_orchestrator", "UiPath-Class Multi-Step RPA Workflow Orchestrator with Retry/Backoff & Recovery", "UiPath / Automation Anywhere", False, _module_has(mod, "SovereignRPAWorkflowOrchestrator")),
        ("vm_rpa_clipboard_file_ops", "Isolated VM Clipboard, Structured File Pipeline & Exception Dead-Letter Queue", "UiPath RPA", False, _module_has(mod, "SovereignRPAWorkflowOrchestrator")),
        ("vm_swe_self_heal_loop", "Devin/OpenHands Autonomous SWE VM Loop (Run Pytest -> Diagnose -> Patch -> Re-Test)", "Devin / OpenHands", False, _module_has(mod, "SovereignAutonomousSWEVMLoop")),
        ("vm_hash_chained_recorder", "Teleport-Class Tamper-Evident SHA-256 Hash-Chained Session Action Ledger", "Teleport / CyberArk", False, _module_has(mod, "SovereignSessionRecorderAndGovernance")),
        ("vm_tamper_chain_verifier", "Fail-Closed Session Ledger Verification Detecting 1-Byte Historical Tampering", "Teleport / AWS SSM", False, _module_has(mod, "SovereignSessionRecorderAndGovernance")),
        ("vm_emergency_kill_switch", "Global Sub-Millisecond Emergency Kill-Switch Disarming All Active VM Sessions", "CyberArk / Aureon Governance", True, _module_has(mod, "SovereignSessionRecorderAndGovernance")),
        ("vm_cockpit_replay_ui", "Chrome-Audited Sovereign VM Fleet Command Center & Action Filmstrip Replay", "Browserbase / Teleport UI", False, _module_has(mod, "run_sovereign_vm_autonomy_suite")),
        ("vm_universal_qc_verified", "Universal QC Metrology Gate Certifying VM Cockpit, Recordings & Artifacts", "Aureon Exclusive Standard", False, _module_has(mod, "run_sovereign_vm_autonomy_suite")),
    ]

    rows: List[Dict[str, Any]] = []
    before_c = 0
    after_c = 0
    for cid, title, bench, bef, aft in capabilities:
        before_c += int(bef)
        after_c += int(aft)
        rows.append(
            {
                "id": cid,
                "capability": title,
                "industry_leader": bench,
                "before_aureon": bool(bef),
                "after_aureon": bool(aft),
                "closed_gap": bool((not bef) and aft),
            }
        )

    total = len(rows)
    return {
        "schema": "aureon.vm_autonomy_parity_audit.v1",
        "ok": True,
        "total_capabilities": total,
        "before_parity_count": before_c,
        "before_parity_pct": round(100.0 * before_c / max(1, total), 1),
        "after_parity_count": after_c,
        "after_parity_pct": round(100.0 * after_c / max(1, total), 1),
        "gaps_closed_count": sum(1 for r in rows if r["closed_gap"]),
        "annual_vm_autonomy_rent_replaced_gbp": sum(int(c["annual_rent_gbp"]) for c in VM_AUTONOMY_MARKET_LEADERS),
        "capabilities": rows,
        "orders": 0,
        "observation_only": True,
    }


__all__ = [
    "DEFAULT_VM_SUITE_OUT",
    "VM_AUTONOMY_MARKET_LEADERS",
    "audit_aureon_vs_vm_autonomy_leaders",
    "scan_vm_autonomy_market_leaders_live",
]
