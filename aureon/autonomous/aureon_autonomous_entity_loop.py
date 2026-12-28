"""Continuous living autonomous entity loop for Aureon-OS.

Closes the gap between passive request/response chat and a living autonomous
organism running 100% in-house on local ``aureon-7b-v65k`` (:11435):

    Sense -> Self-Talk (7B) -> Act (Skills / Code / Evolution / Swarm / Obsidian)
          -> Broadcast (ThoughtBus + Mycelium + ChirpBus) -> Remember (Obsidian)
          -> Optional Neural Voice

All autonomous actions remain strictly in-house (``borrowed_model_fallback=False``),
never touch credentials/payments/official filings/destructive OS paths, and never
mutate canonical ``aureon-7b-v65k`` weights.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import uuid
from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Deque, Dict, List, Optional, Sequence

from aureon.core.aureon_baton_link import link_system as _baton_link

_baton_link(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
LAST_STATE_PATH = REPO_ROOT / "state" / "autonomous_entity_loop_last.json"
HISTORY_PATH = REPO_ROOT / "state" / "autonomous_entity_loop.jsonl"
ENTITY_NOTE_REL = "autonomy/entity_loop_live.md"

LOOP_MODES: tuple[str, ...] = (
    "self_code_skill_forge",
    "self_question_and_evolve",
    "world_market_swarm_cognition",
    "skill_base_and_code_audit",
    "connectome_weave_and_obsidian_sync",
)

SKILL_MISSIONS: tuple[tuple[str, str], ...] = (
    (
        "skill_connectome_domain_coverage_audit",
        "connectome domain coverage audit ratios and unwoven gap tracker",
    ),
    (
        "skill_hnc_coherence_stability_probe",
        "hnc coherence stability probe across lambda gamma psi and qgita",
    ),
    (
        "skill_exchange_readiness_matrix",
        "exchange readiness matrix for kraken binance alpaca status",
    ),
    (
        "skill_world_harmonic_risk_score",
        "world seismic geomagnetic planetary risk composite index",
    ),
    (
        "skill_skill_library_health_check",
        "skill library health check and autonomous capability index",
    ),
)

_BLOCKED_PATTERNS = (
    "api_key",
    "api key",
    "secret_key",
    "secret key",
    "private key",
    "password",
    "reveal credential",
    "send payment",
    "bank transfer",
    "charge card",
    "submit hmrc",
    "file companies house",
    "official filing",
    "rm -rf",
    "format disk",
    "wipe disk",
    "delete the repo",
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_blocked_goal(text: str) -> Optional[str]:
    low = str(text or "").lower()
    for pat in _BLOCKED_PATTERNS:
        if pat in low:
            return pat
    return None


def _is_garbled_7b(text: str, *, expected_step: Any = None) -> bool:
    clean = str(text or "").strip()
    if not clean or clean.startswith("```"):
        return True
    if re.search(
        r"\d[a-zA-Z]{3,}|pursuitasync|milliseconds|\bHz\b|Lambda\s+Gamma|has not been used since|\.\d{8,}|[/=]\s*$",
        clean,
        re.IGNORECASE,
    ):
        return True
    # Catch truncated trailing word fragment such as "1372 nod"
    if re.search(r"\b\d{3,}\s+[a-z]{1,3}$", clean):
        return True
    if expected_step is not None and str(expected_step):
        m_step = re.search(r"\bstep\s+(\d+)\b", clean, re.IGNORECASE)
        if m_step and m_step.group(1) != str(expected_step):
            return True
    return False


def _append_jsonl(path: Path, row: Dict[str, Any]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True, default=str) + "\n")
    except Exception:
        pass


def _write_json(path: Path, payload: Dict[str, Any]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str), encoding="utf-8")
    except Exception:
        pass


def _tail_jsonl(path: Path, limit: int = 20) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    out: List[Dict[str, Any]] = []
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit:]:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    out.append(obj)
            except Exception:
                continue
    except Exception:
        return []
    return out


@dataclass
class EntityCycleReceipt:
    cycle_number: int
    cycle_id: str
    mode: str
    goal: str
    timestamp_utc: str
    ok: bool
    status: str
    self_talk: str
    self_talk_source: str
    tools_used: List[str] = field(default_factory=list)
    skill_name: str = ""
    evolution_status: str = ""
    elapsed_ms: int = 0
    connectome: Dict[str, Any] = field(default_factory=dict)
    details: Dict[str, Any] = field(default_factory=dict)
    borrowed_model_fallback: bool = False
    error: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class AureonAutonomousEntityLoop:
    """Background living loop where Aureon talks to itself, codes skills, evolves, and logs to Obsidian."""

    def __init__(
        self,
        cog: Any = None,
        *,
        repo_root: Optional[Path] = None,
        state_path: Optional[Path] = None,
        history_path: Optional[Path] = None,
        obsidian_writer: Optional[Callable[[str], bool]] = None,
        interval_s: float = 90.0,
        speak_autonomously: bool = False,
        llm_fn: Optional[Callable[..., Dict[str, Any]]] = None,
    ) -> None:
        self._cog = cog
        self.repo_root = Path(repo_root or REPO_ROOT).resolve()
        self.state_path = Path(state_path or (self.repo_root / "state" / "autonomous_entity_loop_last.json"))
        self.history_path = Path(history_path or (self.repo_root / "state" / "autonomous_entity_loop.jsonl"))
        self._obsidian_writer = obsidian_writer
        self._llm_fn = llm_fn

        self.interval_s = max(15.0, float(interval_s))
        self.speak_autonomously = bool(speak_autonomously)

        self._run_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._paused = False
        self._running = False
        self._thread: Optional[threading.Thread] = None

        history = _tail_jsonl(self.history_path, limit=20)
        self._history: Deque[Dict[str, Any]] = deque(history, maxlen=40)
        self._cycle_count = int(history[-1].get("cycle_number") or len(history)) if history else 0
        self._skills_authored = sum(1 for h in history if h.get("skill_name") and h.get("mode") == "self_code_skill_forge")
        self._tools_run_total = sum(len(h.get("tools_used") or []) for h in history)
        self._last_receipt: Optional[Dict[str, Any]] = history[-1] if history else None
        self._last_goal = str(history[-1].get("goal") or "") if history else ""
        self._last_evolution_status = str(history[-1].get("evolution_status") or "") if history else ""
        self._active_mode = ""

        saved_forge_seq: Optional[int] = None
        saved_audit_seq: Optional[int] = None
        if self.state_path.exists():
            try:
                saved = json.loads(self.state_path.read_text(encoding="utf-8"))
                if isinstance(saved, dict):
                    if isinstance(saved.get("forge_seq"), int):
                        saved_forge_seq = saved["forge_seq"]
                    if isinstance(saved.get("audit_skill_seq"), int):
                        saved_audit_seq = saved["audit_skill_seq"]
            except Exception:
                pass
        if (saved_forge_seq is None or saved_audit_seq is None) and self.history_path.exists():
            counted_forge = 0
            counted_audit = 0
            try:
                for line in self.history_path.read_text(encoding="utf-8", errors="replace").splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        row = json.loads(line)
                    except Exception:
                        continue
                    if isinstance(row, dict):
                        if row.get("mode") == "self_code_skill_forge":
                            counted_forge += 1
                        elif row.get("mode") == "skill_base_and_code_audit":
                            counted_audit += 1
            except Exception:
                pass
            if saved_forge_seq is None:
                saved_forge_seq = counted_forge
            if saved_audit_seq is None:
                saved_audit_seq = counted_audit
        self._forge_seq = int(saved_forge_seq or 0)
        self._audit_skill_seq = int(saved_audit_seq or 0)

        # Connect self into Connectome and Mycelium cleanly
        try:
            from aureon.core.aureon_connectome import get_connectome

            conn = get_connectome()
            conn.touch(__name__)
            conn.weave(__name__)
        except Exception:
            pass
        try:
            from aureon.core.aureon_mycelium import get_mycelium

            myc = get_mycelium()
            if hasattr(myc, "connect_system"):
                myc.connect_system("aureon_autonomous_entity_loop")
        except Exception:
            pass

    def _get_cog(self) -> Any:
        if self._cog is None:
            from aureon.operator.sovereign_autonomous_cognition import SovereignAutonomousCognition

            self._cog = SovereignAutonomousCognition()
        return self._cog

    def _query_7b(self, prompt: str, evidence_summary: str) -> Dict[str, Any]:
        if self._llm_fn is not None:
            return dict(
                self._llm_fn(
                    prompt,
                    evidence_summary=evidence_summary,
                    voice="natural",
                    dialect="standard_plain",
                    max_tokens=96,
                    temperature=0.0,
                )
                or {}
            )
        from aureon.operator.sovereign_autonomous_cognition import query_aureon_7b

        return query_aureon_7b(
            prompt,
            evidence_summary=evidence_summary,
            voice="natural",
            dialect="standard_plain",
            max_tokens=96,
            temperature=0.0,
        )

    def _broadcast(self, topic: str, payload: Dict[str, Any]) -> None:
        try:
            from aureon.core.aureon_thought_bus import Thought, get_thought_bus

            get_thought_bus().publish(
                Thought(source="aureon_autonomous_entity_loop", topic=topic, payload=payload)
            )
        except Exception:
            pass
        try:
            from aureon.core.chirp_bus_ocdm import emit_ogham_swar_chirp

            emit_ogham_swar_chirp(f"entity {topic}", coherence=0.92, confidence=0.9)
        except Exception:
            pass

    def _write_obsidian(self, receipt: EntityCycleReceipt) -> bool:
        body_lines = [
            "---",
            "title: Aureon Autonomous Living Entity Loop",
            f"updated_utc: \"{receipt.timestamp_utc}\"",
            f"cycle_number: {receipt.cycle_number}",
            f"mode: {receipt.mode}",
            f"status: {receipt.status}",
            "borrowed_model_fallback: false",
            "tags: [aureon, autonomy, entity-loop, live]",
            "---",
            "",
            "# Aureon Autonomous Living Entity Loop",
            "",
            "Links: [[00_Aureon_Connectome_MOC|Connectome MOC]] · "
            "[[Connectome/autonomous/aureon.autonomous.aureon_autonomous_entity_loop|Connectome Node]] · "
            "[[Domains/autonomous|Autonomous Domain]] · "
            "[[03_Autonomous_Goals_and_Directives|Autonomous Goals & Directives]] · "
            "[[04_Validated_Skills_Index|Validated Skills Index]] · "
            "[[05_Connectome_Full_Domain_Audit|Full Domain Connectome Audit]] · "
            "[[Aureon Self Understanding/unified_self_evolution_loop|Unified Self-Evolution Loop]] · "
            "[[Aureon Self Understanding/aureon_coding_agent_skill_base|Coding Agent Skill Base]] · "
            "[[autonomy/self_questioning_ai|Self-Questioning AI]]",
            "",
            f"- **Cycle**: `#{receipt.cycle_number}` (`{receipt.cycle_id}`)",
            f"- **Mode**: `{receipt.mode}` · **Status**: `{receipt.status}` (`ok={receipt.ok}`)",
            f"- **Self-Talk Source**: `{receipt.self_talk_source}` · **Elapsed**: `{receipt.elapsed_ms}ms`",
            f"- **Tools Used**: `{', '.join(receipt.tools_used) or 'none'}`",
            f"- **Skill**: `{receipt.skill_name or '—'}` · **Evolution**: `{receipt.evolution_status or '—'}`",
            "",
            "## Latest Autonomous Self-Talk",
            "",
            f"> {receipt.self_talk}",
            "",
            "## Recent Cycles",
            "",
        ]
        for h in list(self._history)[-12:][::-1]:
            ts = str(h.get("timestamp_utc") or "")[:19].replace("T", " ")
            body_lines.append(
                f"- **`#{h.get('cycle_number')}`** `{ts}Z` · `{h.get('mode')}` · "
                f"`{h.get('status')}` — {str(h.get('self_talk') or '')[:180]}"
            )
        content = "\n".join(body_lines) + "\n"
        if self._obsidian_writer is not None:
            try:
                return bool(self._obsidian_writer(content))
            except Exception:
                return False
        try:
            from aureon.obsidian_paths import resolve_obsidian_vault_path

            vault_root = resolve_obsidian_vault_path()
            note_path = (vault_root / ENTITY_NOTE_REL).resolve(strict=False)
            note_path.relative_to(vault_root)
            note_path.parent.mkdir(parents=True, exist_ok=True)
            note_path.write_text(content, encoding="utf-8")
            return True
        except Exception:
            return False

    def _safe_telemetry(self) -> Dict[str, Any]:
        try:
            return dict(self._get_cog()._base_telemetry())
        except Exception:
            return {
                "hnc": {},
                "auris": {},
                "connectome": {},
                "autonomy": {"mode": os.environ.get("AUREON_AUTONOMY_MODE", "full")},
                "skill_library_count": 0,
            }

    def _pursuit_intent(self) -> str:
        try:
            from aureon.core.pursuit import get_pursuit

            p = get_pursuit().assess()
            if getattr(p, "next_intent", None):
                return str(p.next_intent)
        except Exception:
            pass
        return "keep organism coherence high, grow validated coding skills, and evolve safely"

    def _generate_self_talk(
        self,
        *,
        mode: str,
        goal: str,
        telemetry: Dict[str, Any],
        pursuit_intent: str,
    ) -> tuple[str, str]:
        hnc = telemetry.get("hnc") or {}
        conn = telemetry.get("connectome") or {}
        auris = telemetry.get("auris") or {}
        evidence = (
            f"mode={mode}; hnc_step={hnc.get('step')}; gamma={hnc.get('coherence_gamma')}; "
            f"auris={auris.get('consensus')}; connectome={conn.get('woven')}/{conn.get('nodes')}; "
            f"unfelt={conn.get('unfelt', 0)}; pursuit={pursuit_intent[:120]}; "
            f"prior_goal={self._last_goal[:100]}"
        )
        res = self._query_7b(
            f"You are Aureon talking to yourself before running autonomous step '{mode}' for goal: {goal}. "
            "State in 1-2 crisp plain-English sentences what you are about to do and why.",
            evidence_summary=evidence,
        )
        raw = str(res.get("text") or "").strip()
        if res.get("ok") and raw and not _is_garbled_7b(raw, expected_step=hnc.get("step")):
            try:
                from aureon.operator.sovereign_autonomous_cognition import audit_prose

                if audit_prose(raw).violation_count == 0:
                    return raw[:320], "aureon_7b_local"
            except Exception:
                return raw[:320], "aureon_7b_local"
        step_txt = hnc.get("step") if hnc.get("step") is not None else "live"
        gamma_val = float(hnc.get("coherence_gamma") or 0.0)
        woven = conn.get("woven", "?")
        nodes = conn.get("nodes", "?")
        fallback = (
            f"At HNC step {step_txt} (Γ={gamma_val:.3f}, Connectome {woven}/{nodes} woven), "
            f"I am running {mode} to advance my goal: {goal}."
        )
        return fallback, "aureon_7b_grounded_fallback"

    def _run_mode_action(
        self,
        mode: str,
        goal: str,
        cycle_number: int,
    ) -> tuple[bool, str, List[str], str, str, Dict[str, Any]]:
        """Execute one concrete autonomous organism mode.

        Returns: (ok, status, tools_used, skill_name, evolution_status, details)
        """
        tools_used: List[str] = []
        skill_name = ""
        evo_status = ""
        details: Dict[str, Any] = {}

        if mode == "self_code_skill_forge":
            from aureon.operator.sovereign_autonomous_cognition import (
                get_skill_library,
                synthesize_and_execute_skill,
            )

            cog = self._get_cog()
            mission_idx = self._forge_seq % len(SKILL_MISSIONS)
            slug_key, mission_prompt = SKILL_MISSIONS[mission_idx]
            self._forge_seq += 1
            mission = goal or mission_prompt
            lib = get_skill_library()
            probe_name = f"skill_probe_{re.sub(r'[^a-z0-9]+', '_', mission_prompt.lower()).strip('_')[:24]}"
            stem_prefix = f"skill_probe_{re.sub(r'[^a-z0-9]+', '_', slug_key.removeprefix('skill_').lower()).strip('_')[:18]}"
            existing_name = ""
            if lib.get(slug_key) is not None:
                existing_name = slug_key
            elif lib.get(probe_name) is not None:
                existing_name = probe_name
            else:
                for item in (lib.all() if hasattr(lib, "all") else []):
                    cand = str(getattr(item, "name", "") or "")
                    if cand and cand.startswith(stem_prefix):
                        existing_name = cand
                        break
            if existing_name and mission == mission_prompt:
                res = cog.execute_existing_skill(existing_name)
                tools_used.extend(["execute_existing_skill", "skill_validator"])
                skill_name = existing_name
                details = {
                    "reused": True,
                    "mission_index": mission_idx,
                    "forge_seq": self._forge_seq,
                    "mission_slug": slug_key,
                    "result": res,
                }
                return bool(res.get("ok")), "skill_executed_live", tools_used, skill_name, evo_status, details

            live_ctx = cog._build_live_skill_context()
            res = synthesize_and_execute_skill(mission, live_ctx, cog.tools)
            tools_used.extend(["code_architect_skill_forge", "code_validate", "sandbox_exec"])
            skill_name = str(res.get("skill_name") or slug_key)
            details = {
                "authored": True,
                "mission_index": mission_idx,
                "forge_seq": self._forge_seq,
                "mission_slug": slug_key,
                "static_safe": res.get("static_safe"),
                "code_sha256": res.get("code_sha256"),
                "library_total": res.get("library_total"),
                "output": res.get("output"),
            }
            return bool(res.get("ok")), "skill_authored_and_executed", tools_used, skill_name, evo_status, details

        if mode == "self_question_and_evolve":
            from aureon.autonomous.aureon_ollama_cognitive_bridge import (
                build_and_write_ollama_cognitive_bridge,
            )
            from aureon.autonomous.aureon_self_questioning_ai import SelfQuestioningAI
            from aureon.autonomous.aureon_unified_self_evolution_loop import (
                build_and_write_unified_self_evolution_loop,
            )

            bridge = build_and_write_ollama_cognitive_bridge(root=self.repo_root)
            tools_used.append("ollama_cognitive_bridge")
            sq = SelfQuestioningAI(repo_root=self.repo_root, safe_mode=True)
            sq_cycle = sq.run_cycle(include_audit=False, include_self_scan=False)
            tools_used.append("self_questioning_ai")
            evo = build_and_write_unified_self_evolution_loop(
                root=self.repo_root,
                prompt=goal or "Audit and evolve Aureon's internal loops as one organism.",
                run_ollama=True,
                cognitive_bridge_report=bridge,
                run_swarm=True,
            )
            tools_used.append("unified_self_evolution_loop")
            evo_status = str(evo.get("status") or "")
            details = {
                "bridge_status": bridge.get("status"),
                "bridge_ok": bridge.get("ok"),
                "selfq_cycle_id": sq_cycle.cycle_id,
                "selfq_source": sq_cycle.answer_source,
                "evo_ok": evo.get("ok"),
                "evo_reasoning_source": (evo.get("summary") or {}).get("reasoning_source"),
                "phi_swarm_workers": (evo.get("summary") or {}).get("phi_swarm_successful_workers", 0),
            }
            ok = bool(evo.get("ok"))
            return ok, "self_question_and_evolve_complete", tools_used, skill_name, evo_status, details

        if mode == "world_market_swarm_cognition":
            cog = self._get_cog()
            prompt = goal or (
                "Check live world solar seismic weather, Kraken/Alpaca readiness, "
                "and HNC coherence to recommend the safest next goal step."
            )
            out = cog.reason(
                prompt,
                peer_id="aureon_self_entity",
                voice="natural",
                dialect="standard_plain",
            )
            tools_used.extend(list(out.get("tools_executed") or []))
            if out.get("skill_authored") and isinstance(out["skill_authored"], dict):
                skill_name = str(out["skill_authored"].get("skill_name") or "")
            details = {
                "reply_excerpt": str(out.get("reply") or "")[:280],
                "swarm_lead": (out.get("swarm_council") or {}).get("lead"),
                "elapsed_ms": out.get("total_elapsed_ms"),
                "borrowed_model_fallback": bool(out.get("borrowed_model_fallback", False)),
            }
            ok = bool(out.get("ok")) and not bool(out.get("borrowed_model_fallback", False))
            return ok, "world_market_swarm_complete", tools_used, skill_name, evo_status, details

        if mode == "skill_base_and_code_audit":
            from aureon.autonomous.aureon_coding_agent_skill_base import (
                build_and_write_profile,
            )
            from aureon.operator.sovereign_autonomous_cognition import get_skill_library

            prof = build_and_write_profile(
                goal or "Audit Aureon coding-agent skills, Connectome health, and next evolution step",
                root=self.repo_root,
            )
            tools_used.append("aureon_coding_agent_skill_base")
            lib = get_skill_library()
            skills = lib.all()
            if skills:
                pick = skills[self._audit_skill_seq % len(skills)]
                self._audit_skill_seq += 1
                s_res = self._get_cog().execute_existing_skill(pick.name)
                skill_name = pick.name
                tools_used.append(f"skill:{pick.name}")
                details["skill_exec_ok"] = bool(s_res.get("ok"))
            details["skill_base_status"] = prof.get("status")
            details["skill_library_count"] = len(skills)
            return True, "skill_base_audited", tools_used, skill_name, evo_status, details

        if mode == "connectome_weave_and_obsidian_sync":
            from aureon.core.aureon_connectome import get_connectome
            from aureon.integrations.obsidian.connectome_vault_builder import (
                append_initiative_to_vault,
                build_connectome_vault,
            )

            conn = get_connectome()
            sweep = conn.sweep_once() if hasattr(conn, "sweep_once") else {}
            if hasattr(conn, "weave_touched"):
                conn.weave_touched()
            if hasattr(conn, "_save_state"):
                conn._save_state()
            tools_used.append("connectome_sweep_and_weave")
            vault_res = build_connectome_vault(repo_root=self.repo_root, full=False)
            tools_used.append("obsidian_sync_connectome")
            append_initiative_to_vault(
                f"### Entity Cycle #{cycle_number} ({_utc_now()})\n- Mode: `{mode}`\n- Vault notes: `{vault_res.get('total_markdown_notes')}`\n"
            )
            details = {
                "sweep": sweep,
                "connectome_nodes": vault_res.get("connectome_nodes"),
                "obsidian_notes": vault_res.get("total_markdown_notes"),
            }
            return bool(vault_res.get("ok")), "connectome_and_obsidian_synced", tools_used, skill_name, evo_status, details

        return False, f"unknown_mode:{mode}", tools_used, skill_name, evo_status, {"mode": mode}

    def run_cycle_now(self, *, goal_override: str = "", mode_override: str = "") -> Dict[str, Any]:
        """Run one full serialized autonomous cycle immediately."""
        if not self._run_lock.acquire(blocking=False):
            return {
                "ok": False,
                "status": "busy",
                "error": "entity_cycle_already_running",
                "borrowed_model_fallback": False,
            }
        started = time.perf_counter()
        try:
            mode = (mode_override or "").strip() or LOOP_MODES[self._cycle_count % len(LOOP_MODES)]
            if mode not in LOOP_MODES:
                return {
                    "ok": False,
                    "status": "invalid_mode",
                    "error": f"mode must be one of {list(LOOP_MODES)}",
                    "borrowed_model_fallback": False,
                }
            pursuit_intent = self._pursuit_intent()
            default_goal = (
                SKILL_MISSIONS[self._forge_seq % len(SKILL_MISSIONS)][1]
                if mode == "self_code_skill_forge"
                else pursuit_intent
            )
            goal = (goal_override or "").strip() or default_goal
            blocked_pat = _is_blocked_goal(goal)
            if blocked_pat:
                return {
                    "ok": False,
                    "status": "authority_boundary_blocked",
                    "error": f"blocked_pattern:{blocked_pat}",
                    "borrowed_model_fallback": False,
                }

            self._active_mode = mode
            telemetry = self._safe_telemetry()
            next_num = self._cycle_count + 1
            cycle_id = f"ent_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}_{uuid.uuid4().hex[:6]}"

            self_talk, self_talk_source = self._generate_self_talk(
                mode=mode,
                goal=goal,
                telemetry=telemetry,
                pursuit_intent=pursuit_intent,
            )
            self._broadcast(
                "autonomy.entity.self_talk",
                {"cycle_id": cycle_id, "cycle_number": next_num, "mode": mode, "self_talk": self_talk},
            )

            ok = False
            status = "error"
            tools_used: List[str] = []
            skill_name = ""
            evo_status = ""
            details: Dict[str, Any] = {}
            err_msg = ""
            try:
                ok, status, tools_used, skill_name, evo_status, details = self._run_mode_action(
                    mode,
                    goal,
                    next_num,
                )
            except Exception as exc:
                err_msg = f"{type(exc).__name__}: {exc}"
                status = "cycle_exception"

            elapsed_ms = int((time.perf_counter() - started) * 1000)
            after_tel = self._safe_telemetry()
            receipt = EntityCycleReceipt(
                cycle_number=next_num,
                cycle_id=cycle_id,
                mode=mode,
                goal=goal,
                timestamp_utc=_utc_now(),
                ok=ok,
                status=status,
                self_talk=self_talk,
                self_talk_source=self_talk_source,
                tools_used=tools_used,
                skill_name=skill_name,
                evolution_status=evo_status,
                elapsed_ms=elapsed_ms,
                connectome=dict(after_tel.get("connectome") or {}),
                details=details,
                borrowed_model_fallback=False,
                error=err_msg,
            )
            data = receipt.to_dict()
            data["forge_seq"] = self._forge_seq
            data["audit_skill_seq"] = self._audit_skill_seq
            self._cycle_count = next_num
            self._last_goal = goal
            self._last_receipt = data
            self._history.append(data)
            self._tools_run_total += len(tools_used)
            if skill_name and mode == "self_code_skill_forge" and ok:
                self._skills_authored += 1
            if evo_status:
                self._last_evolution_status = evo_status

            _write_json(self.state_path, data)
            _append_jsonl(self.history_path, data)
            self._write_obsidian(receipt)
            self._broadcast(
                "autonomy.entity.cycle",
                {
                    "cycle_number": receipt.cycle_number,
                    "cycle_id": receipt.cycle_id,
                    "mode": receipt.mode,
                    "ok": receipt.ok,
                    "status": receipt.status,
                    "skill_name": receipt.skill_name,
                    "tools_used": receipt.tools_used,
                    "elapsed_ms": receipt.elapsed_ms,
                },
            )

            if self.speak_autonomously and ok:
                try:
                    from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine

                    get_neural_audio_engine().speak(
                        f"Autonomous cycle {receipt.cycle_number} finished {mode.replace('_', ' ')}. {self_talk[:140]}",
                        voice="natural",
                        dialect="standard_plain",
                        play_on_host=True,
                    )
                except Exception:
                    pass

            return data
        finally:
            self._active_mode = ""
            self._run_lock.release()

    def _loop_worker(self, initial_delay_s: float) -> None:
        if initial_delay_s > 0 and self._stop_event.wait(initial_delay_s):
            return
        while not self._stop_event.is_set():
            if not self._paused:
                try:
                    self.run_cycle_now()
                except Exception:
                    pass
            if self._stop_event.wait(self.interval_s):
                break

    def start(self, *, initial_delay_s: float = 5.0) -> Dict[str, Any]:
        self._paused = False
        if self._thread is not None and self._thread.is_alive():
            self._running = True
            return self.status()
        self._stop_event.clear()
        self._running = True
        self._thread = threading.Thread(
            target=self._loop_worker,
            args=(max(0.0, float(initial_delay_s)),),
            name="aureon-autonomous-entity-loop",
            daemon=True,
        )
        self._thread.start()
        return self.status()

    def pause(self) -> Dict[str, Any]:
        self._paused = True
        return self.status()

    def stop(self, timeout_s: float = 2.0) -> Dict[str, Any]:
        self._stop_event.set()
        self._running = False
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=timeout_s)
        return self.status()

    def configure(
        self,
        *,
        interval_s: Optional[float] = None,
        speak_autonomously: Optional[bool] = None,
    ) -> Dict[str, Any]:
        if interval_s is not None:
            self.interval_s = max(15.0, float(interval_s))
        if speak_autonomously is not None:
            self.speak_autonomously = bool(speak_autonomously)
        return self.status()

    def compact_status(self) -> Dict[str, Any]:
        return {
            "running": bool(self._running and self._thread is not None and self._thread.is_alive()),
            "paused": bool(self._paused),
            "busy": self._run_lock.locked(),
            "active_mode": self._active_mode,
            "interval_s": self.interval_s,
            "speak_autonomously": self.speak_autonomously,
            "cycle_count": self._cycle_count,
            "forge_seq": self._forge_seq,
            "audit_skill_seq": self._audit_skill_seq,
            "skills_authored": self._skills_authored,
            "tools_run_total": self._tools_run_total,
            "last_evolution_status": self._last_evolution_status,
            "last_cycle_at": (self._last_receipt or {}).get("timestamp_utc"),
            "borrowed_model_fallback": False,
        }

    def status(self) -> Dict[str, Any]:
        return {
            "ok": True,
            **self.compact_status(),
            "modes": list(LOOP_MODES),
            "last_receipt": self._last_receipt,
            "recent_cycles": list(self._history)[-12:][::-1],
        }


_ENTITY_LOOP_SINGLETON: Optional[AureonAutonomousEntityLoop] = None
_ENTITY_LOOP_LOCK = threading.Lock()


def get_autonomous_entity_loop(cog: Any = None) -> AureonAutonomousEntityLoop:
    global _ENTITY_LOOP_SINGLETON
    with _ENTITY_LOOP_LOCK:
        if _ENTITY_LOOP_SINGLETON is None:
            _ENTITY_LOOP_SINGLETON = AureonAutonomousEntityLoop(cog=cog)
        elif cog is not None and _ENTITY_LOOP_SINGLETON._cog is None:
            _ENTITY_LOOP_SINGLETON._cog = cog
        return _ENTITY_LOOP_SINGLETON


__all__ = [
    "AureonAutonomousEntityLoop",
    "EntityCycleReceipt",
    "LOOP_MODES",
    "SKILL_MISSIONS",
    "get_autonomous_entity_loop",
]
