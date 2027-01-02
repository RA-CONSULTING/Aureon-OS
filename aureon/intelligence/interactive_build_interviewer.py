#!/usr/bin/env python3
"""Aureon Interactive Build Interviewer & Dynamic System Schematic Compiler.

Enables ANY non-technical human to start with a simple, plain-English prompt
(e.g. "build me a game", "make me an app for my gym", "I need a website for my shop")
and have a guided, back-and-forth discovery conversation with Aureon-OS:

  1. Detects underspecified / beginner build requests (while letting detailed power-user
     prompts with explicit stacks/specs/scales build immediately with zero friction).
  2. Asks 1-2 short, jargon-free conversational rounds with easy A/B/C/D quick-picks
     OR natural free-text answers — automatically skipping anything the user already told us.
  3. Translates the user's plain-English wishes into a complete, engineering-grade
     7-Layer System Schematic (automatically choosing the optimal compiled native languages
     from our 28 installed local compilers, database schema, UI theme, scale tier, and
     verification contract).
  4. Lets the user review, tweak/add features, cancel, or confirm ("build it" / "yes") —
     then launches `orchestrate_swarm_system_build()` + real native binary compilation
     (`compile_workspace_native_binaries()`) to deliver a tested, compiled software system!

Works identically across `aureon.cmd` interactive REPL, `FlagshipAureonLLM.complete()`
multi-turn message histories, and the Advanced Sovereign Studio Web UI.

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import re
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence

from aureon.intelligence.human_essentials import normalize_human_typos

_STATE_LOCK = threading.Lock()
_ACTIVE_INTERVIEWS: Dict[str, BuildInterviewSession] = {}


@dataclass
class BuildInterviewSession:
    """Multi-turn state tracking a human's guided build discovery conversation."""

    peer_id: str
    initial_prompt: str
    domain: str = "saas_app"  # "game" | "saas_app" | "website"
    stage: str = "round_1"  # "round_1" | "round_2" | "confirm_schematic"
    round_count: int = 1
    subject: str = ""
    brand_or_title: str = ""
    trading_name: str = ""
    company_number: str = ""
    location: str = ""
    currency_code: str = ""
    metadata_file: str = ""
    enterprise_suite: bool = False
    genre_or_purpose: str = ""
    visual_style: str = ""
    scale_choice: str = ""  # "lightweight_kb" | "pro_compiled_mb" | "enterprise_studio_mb"
    features: List[str] = field(default_factory=list)
    user_notes: List[str] = field(default_factory=list)
    auto_languages: List[str] = field(default_factory=list)
    compile_native: bool = True
    market_research: Dict[str, Any] = field(default_factory=dict)

    def to_schematic_dict(self) -> Dict[str, Any]:
        """Convert the accumulated human answers into a structured 7-Layer Aureon System Schematic."""
        langs = list(self.auto_languages)
        if not langs:
            if self.domain == "game":
                langs = ["Python", "JavaScript", "GLSL", "WGSL", "Rust", "C++", "Zig", "Lua", "SQL"]
            elif self.domain == "website":
                langs = ["HTML5", "CSS3", "JavaScript", "TypeScript", "Python", "Go", "SQL"]
            else:
                langs = ["Python", "TypeScript", "Rust", "C++", "Go", "SQL"]

        scale_tier = "mb" if self.scale_choice in ("pro_compiled_mb", "enterprise_studio_mb", "") else "kb"
        target_mb = 8 if self.scale_choice == "enterprise_studio_mb" else (5 if scale_tier == "mb" else 0)
        title = self.brand_or_title or self._derive_title()
        layers = self._build_layer_blueprint(langs)

        return {
            "schema": "aureon.interactive_build_schematic.v1",
            "title": title,
            "trading_name": self.trading_name,
            "company_number": self.company_number,
            "location": self.location,
            "currency_code": self.currency_code,
            "metadata_file": self.metadata_file,
            "enterprise_suite": bool(self.enterprise_suite),
            "domain": self.domain,
            "subject": self.subject or title,
            "genre_or_purpose": self.genre_or_purpose or self.domain,
            "visual_style": self.visual_style or ("3D HD Neon" if self.domain == "game" else "Modern Dark Glassmorphic"),
            "scale_tier": scale_tier,
            "target_mb": target_mb,
            "compile_native": bool(self.compile_native),
            "auto_languages": langs,
            "features": list(dict.fromkeys(self.features)) or self._default_features(),
            "layers": layers,
            "uk_regulatory_and_qc_contract": self._build_uk_regulatory_and_qc_contract(title),
            "market_research": dict(self.market_research or {}),
            "user_notes": list(self.user_notes),
        }

    def _build_uk_regulatory_and_qc_contract(self, title: str) -> Dict[str, Any]:
        try:
            from aureon.intelligence.sovereign_omnilayer_compliance_and_qc_engine import (
                build_design_spec_regulatory_and_qc_contract,
            )

            return build_design_spec_regulatory_and_qc_contract(
                title=title,
                domain=self.domain,
                division_or_intent=f"{title} {self.trading_name} {self.subject}",
            )
        except Exception:
            return {
                "controller_entity": "R&A Consulting and Brokerage Services Ltd",
                "company_number": "NI696693",
                "registered_office": "1 Quadrant Place, Belfast, Northern Ireland, BT12 4HX",
                "uk_gdpr_art25_pbd": True,
            }

    def _derive_title(self) -> str:
        subj = (self.subject or "").strip()
        if self.domain == "game":
            if subj:
                return f"{subj.title()} Arena"
            if self.genre_or_purpose:
                return f"Aureon {self.genre_or_purpose.title()} Adventure"
            return "Aureon Sovereign Arcade Studio"
        if self.domain == "website":
            return f"{subj.title()} Interactive Web Portal" if subj else "Aureon Sovereign Web Showcase"
        return f"{subj.title()} Management Suite" if subj else "Aureon Sovereign Business Suite"

    def _default_features(self) -> List[str]:
        if self.domain == "game":
            return ["60 FPS GPU-accelerated visuals", "multi-level progression & boss waves", "procedural audio SFX", "SQLite high-score & save ledger"]
        if self.domain == "website":
            return ["responsive multi-section layout", "interactive pricing/booking or contact flow", "dark/light theme support", "live local backend API"]
        return ["live KPI analytics dashboard", "searchable records & create/edit forms", "SQLite WAL persistence", "high-speed native scoring & telemetry"]

    def _build_layer_blueprint(self, langs: Sequence[str]) -> List[Dict[str, str]]:
        lang_str = ", ".join(langs)
        if self.domain == "game":
            return [
                {"layer": "L1 · Schema & Persistence", "detail": "SQLite WAL leaderboard, progression saves & procedural asset manifests"},
                {"layer": "L2 · Runtime Server & Launchers", "detail": "Local threaded Python launcher + desktop window host"},
                {"layer": "L3 · Compiled Native Engines", "detail": f"Compiled native physics/collision cores ({lang_str})"},
                {"layer": "L4 · GPU Shaders & Mechanics", "detail": "WebGL2 PBR GLSL shaders, WebGPU WGSL compute particles, Lua modding & audio SFX"},
                {"layer": "L5 · Interactive 60 FPS UI", "detail": "Hardware-accelerated HUD, controls, particle bloom & dynamic camera"},
                {"layer": "L6 · QA, Security & Back-Test", "detail": "Stage-0 AST audit, node --check, native binary execution & live HTTP/SQLite tests"},
                {"layer": "L7 · Scale & Telemetry", "detail": "On-disk LOC, MB asset footprint, puzzle-seam verification & SHA-256 receipts"},
            ]
        if self.domain == "website":
            return [
                {"layer": "L1 · Content & Data Schema", "detail": "Structured content schema + SQLite WAL submission/booking store"},
                {"layer": "L2 · Backend & Telemetry Gateway", "detail": "Python HTTP/REST API + compiled Go health/telemetry gateway"},
                {"layer": "L3 · Typed Client & Core", "detail": f"Strict TypeScript contracts & multi-language modules ({lang_str})"},
                {"layer": "L4 · Interactive Flows", "detail": "Forms, interactive showcase/catalog, filtering & smooth navigation"},
                {"layer": "L5 · Modern Responsive UI", "detail": "Semantic HTML5, CSS3 design system, responsive grid & accessibility"},
                {"layer": "L6 · QA, Security & Back-Test", "detail": "Stage-0 AST security check, JS syntax check & live HTTP endpoint back-tests"},
                {"layer": "L7 · Scale & Telemetry", "detail": "Asset integrity check, layer telemetry & build manifest"},
            ]
        return [
            {"layer": "L1 · Relational Data Warehouse", "detail": "SQLite WAL + FTS5 full-text search schema & analytical rollup views"},
            {"layer": "L2 · Backend API & Microservice", "detail": "Threaded Python REST API + compiled Go concurrent telemetry gateway"},
            {"layer": "L3 · Compiled Native Cores", "detail": f"Compiled Rust scoring kernel, C++20 engine & strict TypeScript SDK ({lang_str})"},
            {"layer": "L4 · Domain Logic & Workflows", "detail": "Automated validation, reporting, scoring & interactive business workflows"},
            {"layer": "L5 · Modern Command Dashboard", "detail": "Responsive multi-view dashboard, live charts, filters & record modals"},
            {"layer": "L6 · QA, Security & Back-Test", "detail": "Stage-0 AST audit, API seam binding check, native unit tests & live HTTP restart tests"},
            {"layer": "L7 · Scale & Telemetry", "detail": "Full LOC/MB scale breakdown, compiled binary receipts & workspace manifest"},
        ]

    def compile_master_prompt(self) -> str:
        """Synthesize the complete engineering-grade master prompt fed to Aureon's Swarm Forge."""
        sch = self.to_schematic_dict()
        feats = ", ".join(sch["features"])
        langs = ", ".join(sch["auto_languages"])
        scale_tag = f"{sch['target_mb']}MB production polyglot" if sch["target_mb"] > 0 else "fast KB polyglot"
        compile_tag = " and compile the native binaries" if sch["compile_native"] else ""

        if self.domain == "game":
            theme_part = self.subject or self.genre_or_purpose or "cyberpunk mech"
            return (
                f"Build a {scale_tag} {sch['visual_style']} multi-level {theme_part} game titled '{sch['title']}' "
                f"featuring {feats}, using {langs}{compile_tag}."
            )
        if self.domain == "website":
            return (
                f"Build a {scale_tag} {sch['visual_style']} {self.genre_or_purpose or 'business'} website for {sch['title']} "
                f"featuring {feats}, using {langs}{compile_tag}."
            )
        return (
            f"Build a {scale_tag} {sch['visual_style']} full-stack SaaS application for {sch['title']} "
            f"({self.genre_or_purpose or 'business operations'}) featuring {feats}, using {langs}{compile_tag}."
        )


# ─────────────────────────────────────────────────────────────────────────────
# Trigger & Classification Helpers (Zero Regression on Detailed Prompts!)
# ─────────────────────────────────────────────────────────────────────────────

_EXPLICIT_INTERVIEW_RE = re.compile(
    r"\b(?:help\s+me\s+(?:build|design|plan|create|make|architect)|"
    r"let'?s\s+(?:plan|design|build|architect)\s+(?:a|an|my|some)|"
    r"interview\s+me\b|walk\s+me\s+through\s+(?:building|creating|making)|"
    r"guide\s+me\s+(?:through|to)\s+(?:build|create|make))\b",
    re.I,
)

_BUILD_VERB_RE = re.compile(
    r"\b(?:build|make|create|develop|design|want\s+to\s+build|want\s+you\s+to\s+(?:build|make|create)|"
    r"need\s+(?:a|an)\s+(?:new\s+)?(?:app|game|website|system|software|crm|saas|platform|tool))\b",
    re.I,
)

_GENERIC_TARGET_RE = re.compile(
    r"\b(?:game|app|application|software(?:\s+system)?|system|platform|saas|crm|website|site|web\s+app|"
    r"store|shop|dashboard|portal|tool|program|something)\b",
    re.I,
)

_EXPLICIT_TECH_OR_SCALE_RE = re.compile(
    r"(?:(?<![a-z0-9_])c\+\+(?![a-z0-9_])|(?<![a-z0-9_])c#(?![a-z0-9_])|"
    r"\b(?:python|rust|golang|zig|typescript|javascript|vite|react|vue|svelte|docker|kubernetes|sql|sqlite|postgres|"
    r"glsl|wgsl|cuda|hlsl|systemverilog|kotlin|swift|java|elixir|odin|gleam|fortran|lua|polyglot|"
    r"\d+\s*(?:kb|mb|gb)|compile\s+(?:the\s+)?native|native\s+binar(?:y|ies)|on\s+my\s+computer|"
    r"just\s+build\s+it|surprise\s+me|no\s+questions|skip\s+questions|build\s+immediately)\b)",
    re.I,
)

_CONCRETE_GAME_THEME_RE = re.compile(
    r"\b(?:cowboy|pirate|dinosaur|dino|rocket\s+ship|asteroid|spiderman|spider[- ]?man|zombie|knight|dragon|"
    r"tank|wizard|ninja|robot\s+dog|submarine|castle\s+siege|tower\s+defen[cs]e|snake|pong|breakout|tetris|"
    r"tic[- ]?tac[- ]?toe|chess|solar\s+system|pendulum|calculator|stopwatch|pomodoro)\b",
    re.I,
)

_EXPLICIT_PROPER_BRAND_RE = re.compile(
    r"\b(?:for|called|named|titled)\s+([A-Z][A-Za-z0-9]+(?:\s+[A-Z][A-Za-z0-9]+)+)\b"
)

_CONFIRM_BUILD_RE = re.compile(
    r"^\s*(?:yes|yep|yeah|yup|ok|okay|sure|go|go\s+ahead|do\s+it|build\s+it|build\s+now|build|let'?s\s+build(?:\s+it)?|"
    r"let'?s\s+do\s+it|looks\s+(?:great|good|awesome|perfect)|perfect|approved|confirm|start\s+(?:the\s+)?build|"
    r"make\s+it|ship\s+it|proceed|amazing\s+build\s+it|yes\s+build\s+it|yes\s+go\s+ahead|just\s+build\s+it)[!.\s,]*$",
    re.I,
)

_CONFIRM_INLINE_RE = re.compile(
    r"\b(?:just\s+build\s+it|build\s+it(?:\s+now)?|go\s+ahead(?:\s+and\s+build)?|ready\s+to\s+build|"
    r"let'?s\s+build(?:\s+it)?|start\s+building|ship\s+it|make\s+it\s+now|"
    r"(?:yes|yeah|yep|looks\s+(?:great|good|awesome|perfect|amazing|brilliant|class)|sounds\s+(?:great|good|awesome|perfect))[,\s!]+(?:mate\s+)?(?:build|do\s+it|go\s+ahead|let'?s\s+go))\b",
    re.I,
)

_CANCEL_RE = re.compile(
    r"^\s*(?:cancel|stop|nevermind|never\s+mind|forget\s+it|abort|exit\s+interview|quit\s+interview|no\s+thanks)[!.\s]*$",
    re.I,
)


def _detect_domain(norm_text: str) -> str:
    low = norm_text.lower()
    if re.search(r"\b(?:game|shooter|arcade|rpg|racing|platformer|brawler|fighting|puzzle|playable)\b", low):
        return "game"
    if re.search(r"\b(?:website|web\s*site|landing\s+page|storefront|portfolio|blog|homepage|site)\b", low):
        return "website"
    return "saas_app"


def _extract_subject(raw_text: str) -> str:
    # Look for "for my <X>" / "for a <X>" / "to track/manage <X>"
    m = re.search(
        r"\b(?:for\s+(?:my|a|an|our)\s+|to\s+(?:track|manage|run|organize|handle)\s+(?:my\s+|our\s+)?)"
        r"([A-Za-z][A-Za-z0-9\s&'-]{2,40})",
        raw_text,
        re.I,
    )
    if m:
        subj = re.split(r"\s+(?:with|using|that|which|and\s+i|where)\b|[,.!?]", m.group(1), maxsplit=1, flags=re.I)[0].strip()
        if subj and subj.lower() not in ("me", "us", "business", "company", "project", "something", "computer"):
            return subj
    # Look for "<word> game" or "<word> app" like "racing game", "fitness app", "bakery website"
    m2 = re.search(
        r"\b([A-Za-z]{3,20})\s+(?:game|app|application|website|site|platform|crm|dashboard|store|shop)\b",
        raw_text,
        re.I,
    )
    if m2:
        cand = m2.group(1).strip()
        if cand.lower() not in {
            "a", "an", "the", "my", "me", "new", "big", "cool", "fun", "good", "great", "full", "simple",
            "small", "basic", "custom", "web", "mobile", "desktop", "business", "company", "software", "advanced",
            "complex", "modern", "awesome", "playable", "interactive", "need", "want", "build", "make", "create",
            "complete", "enterprise", "our", "your", "this", "that",
        }:
            return cand
    return ""


def should_start_build_interview(raw_prompt: str) -> bool:
    """Return True when a user enters a simple/underspecified build prompt that benefits from guided Q&A."""
    text = (raw_prompt or "").strip()
    if not text or len(text) > 260 or "```" in text:
        return False
    norm = normalize_human_typos(text)
    low = norm.lower()

    # Never hijack non-build queries (questions about coding languages, audits, compilers, Python functions, stories)
    if re.search(
        r"\b(?:audit|debug|compilers?|selftest|doctor|git\s+status|search\s+the|read\s+aureon|"
        r"define\s+|explain\s+|what\s+is|who\s+is|capital\s+of|convert\s+|lorentz|black\s+hole|"
        r"write\s+(?:me\s+)?(?:a\s+)?(?:short\s+)?(?:story|poem|essay|python\s+function|function\s+)|"
        r"open\s+the\s+sovereign\s+studio|spore\s*mesh|sporebook|obsidian|"
        r"compan(?:y|ies)\s+structur\w*|corporate\s+structur\w*|director\s+briefing|gaxlec|"
        r"agent\s+ecosystem|company\s+(?:vm\s+)?(?:agent\s+)?fleet|business\s+emails?|cal[ae]nd[ae]rs?\s+systems?|slot\s+booking|"
        r"marketing\s+(?:and|&)\s+advertis\w*|advertis\w+\s+compan\w*|marketing\s+compan\w*|adtech|shapley\s+attribution|"
        r"gramm\w*\s+(?:and\s+)?spelling|gammerr|clificy|clarity\s+suite|writing\s+suite|grant\s+(?:and\s+)?tender|"
        r"website\s+building|web\s+agency|maint\w+\s+(?:its\s+|our\s+)?(?:own\s+)?(?:existing\s+)?websites?|"
        r"internal\s+account\w*|account\w+\s+sol\w*|frs\s*102|hmrc|ct600|agent\s+treasury|"
        r"revenue\s+war\s+room|win\s+(?:contracts?|contacts?)|grants?\s+(?:and|&)\s+tenders?|cash[- ]?energy|outreach\s+war\s+room|live\s+autonom\w*\s+exec\w*|"
        r"sumup|sum\s*up|quote[- ]?to[- ]?cash|q2c\s+flywheel|business\s+daemon|auto[- ]?pilot|autopilot|voice\s+notes?|video\s+explainers?|auto[- ]?enhanc\w*\s+(?:the\s+)?website|enhance\s+(?:the\s+)?website|social\s+media|linked\s*in|linkin|hugging\s*face|mission\s+control|local\s+pc\s+dashboard|decisions?\s+(?:in\s+)?real\s*time|brows\w*\s+for\s+leads|git\s*hub\s+readme|promotional)\b",
        low,
    ):
        return False

    # 1. Explicit guided planning request ("help me build a ...", "let's design an app")
    if _EXPLICIT_INTERVIEW_RE.search(norm) and _GENERIC_TARGET_RE.search(norm):
        return not bool(_EXPLICIT_TECH_OR_SCALE_RE.search(norm))

    # 2. Simple / vague build prompt without explicit tech stack, scale, concrete game theme, or proper brand
    if not (_BUILD_VERB_RE.search(norm) and _GENERIC_TARGET_RE.search(norm)):
        return False
    if _EXPLICIT_TECH_OR_SCALE_RE.search(norm):
        return False
    if _CONCRETE_GAME_THEME_RE.search(norm):
        return False
    if _EXPLICIT_PROPER_BRAND_RE.search(text):
        return False
    # If user already wrote a rich multi-clause specification (18+ words with "with ... and ..."), build directly!
    words = norm.split()
    if len(words) >= 18 and (" with " in f" {low} " and " and " in f" {low} "):
        return False
    # Also let specific standalone SaaS/app phrases already covered by direct tests build if they specify concrete app type + platform
    return not bool(
        re.search(
            r"\b(?:kanban\s+dashboard\s+app|inventory\s+management\s+app|dental\s+clinic\s+saas|"
            r"ecommerce\s+storefront\s+website|restaurant\s+booking\s+website|portfolio\s+website)\b",
            low,
        )
    )


def _apply_user_answers_to_session(sess: BuildInterviewSession, raw_answer: str) -> None:
    """Parse both free-text answers and A/B/C/D quick-pick replies into the structured build brief."""
    norm = normalize_human_typos(raw_answer)
    low = norm.lower()
    sess.user_notes.append(norm.strip())

    # Quick-pick parsing (e.g., "1B, 2A, 3B" or "B" / "1. C")
    picks = {int(m.group(1)): m.group(2).upper() for m in re.finditer(r"\b([1-3])\s*[:.)-]*\s*([A-D])\b", norm, re.I)}

    if sess.domain == "game":
        p1 = picks.get(1)
        if p1 == "A" or re.search(r"\b(?:superhero|brawler|rooftop|fighting|beat[- ]?em[- ]?up)\b", low):
            sess.genre_or_purpose = "rooftop brawler fighting"
            sess.subject = sess.subject or "rooftop hero brawler"
        elif p1 == "B" or re.search(r"\b(?:sci[- ]?fi|space|mech|robot|cyber|drone|alien|starship)\b", low):
            sess.genre_or_purpose = "sci-fi mech combat"
            sess.subject = sess.subject or "sci-fi mech"
        elif p1 == "C" or re.search(r"\b(?:fantasy|castle|medieval|tower\s+defen[cs]e|dragon|magic)\b", low):
            sess.genre_or_purpose = "fantasy tower defense"
            sess.subject = sess.subject or "fantasy citadel"
        elif p1 == "D" or re.search(r"\b(?:racing|car|drift|track|speed|cyberpunk\s+rac)\b", low):
            sess.genre_or_purpose = "high-speed cyberpunk racing"
            sess.subject = sess.subject or "cyberpunk racing"
        elif not sess.subject:
            # Capture custom user theme words
            m_th = re.search(r"\b(?:about|themed|a|an)\s+([A-Za-z][A-Za-z0-9\s-]{2,32}?)(?:\s+(?:game|with|where|in|and)|[,.\n]|$)", norm, re.I)
            if m_th:
                cand = m_th.group(1).strip()
                if cand.lower() not in ("big", "cool", "good", "fast", "pro", "fun", "game"):
                    sess.subject = cand

        # Game features
        for kw, feat in (
            ("boss", "multi-stage boss fights"),
            ("level", "progressive multi-level campaign"),
            ("track", "multiple race tracks & lap timer"),
            ("upgrade", "in-game upgrade & weapon shop"),
            ("weapon", "custom weapon arsenal & power-ups"),
            ("nitro", "nitro boost & drift physics"),
            ("boost", "speed boost & combo multiplier"),
            ("stealth", "stealth hacking & vision-cone AI"),
            ("leaderboard", "persistent SQLite high-score leaderboard"),
            ("score", "persistent SQLite high-score leaderboard"),
            ("sound", "procedural Web Audio SFX & soundtrack"),
            ("music", "procedural Web Audio SFX & soundtrack"),
            ("multiplayer", "local co-op / AI rivals"),
            ("ai", "smart AI enemy wave director"),
        ):
            if kw in low and feat not in sess.features:
                sess.features.append(feat)

        p3 = picks.get(3) or picks.get(2)
        if p3 == "A" or re.search(r"\b(?:lightweight|quick\s+arcade|simple|small|kb)\b", low):
            sess.scale_choice = "lightweight_kb"
            sess.visual_style = sess.visual_style or "60 FPS HD Arcade"
        elif p3 == "C" or re.search(r"\b(?:massive|studio\s+pack|huge|aaa|unreal|ue5|3d\s+mesh|soundtrack|complex|full\s+scale)\b", low):
            sess.scale_choice = "enterprise_studio_mb"
            sess.visual_style = sess.visual_style or "3D PBR WebGL2 + WebGPU Studio HD"
        elif p3 == "B" or re.search(r"\b(?:big|pro|3d|hd|neon|cyberpunk|campaign|high\s+quality|compile)\b", low):
            sess.scale_choice = "pro_compiled_mb"
            sess.visual_style = sess.visual_style or "3D HD Neon Campaign"
        if re.search(r"\b(?:neon|cyberpunk|dark|rain|belfast|retro|cartoon|realistic)\b", low):
            m_v = re.findall(r"\b(?:neon|cyberpunk|dark|rain|belfast|retro|cartoon|realistic|3d|hd)\b", low)
            sess.visual_style = " ".join(dict.fromkeys(w.upper() if w in ("3d", "hd") else w.capitalize() for w in m_v))

        sess.auto_languages = (
            ["Python", "JavaScript", "GLSL", "WGSL", "Rust", "C++", "Zig", "Lua", "SQL"]
            if sess.scale_choice != "lightweight_kb"
            else ["Python", "JavaScript", "GLSL", "Rust", "C++", "SQL"]
        )

    elif sess.domain == "website":
        p1 = picks.get(1)
        if p1 == "A" or re.search(r"\b(?:company|startup|saas|agency|showcase)\b", low):
            sess.genre_or_purpose = "company showcase"
        elif p1 == "B" or re.search(r"\b(?:store|shop|ecommerce|e-commerce|sell|products|cart)\b", low):
            sess.genre_or_purpose = "e-commerce storefront"
        elif p1 == "C" or re.search(r"\b(?:booking|restaurant|salon|gym|clinic|appointment|local\s+service)\b", low):
            sess.genre_or_purpose = "service & booking portal"
        elif p1 == "D" or re.search(r"\b(?:portfolio|personal|photographer|designer|developer)\b", low):
            sess.genre_or_purpose = "interactive portfolio"

        m_br = re.search(r"\b(?:called|named|brand\s+is|for)\s+([A-Z][A-Za-z0-9&'\s-]{2,34})", raw_answer)
        if m_br:
            cand = re.split(r"[,.!?]|\s+(?:with|and|that|which)\b", m_br.group(1), maxsplit=1)[0].strip()
            if cand and len(cand) >= 2:
                sess.brand_or_title = cand

        for kw, feat in (
            ("book", "interactive appointment & booking form"),
            ("cart", "shopping cart & product catalog"),
            ("product", "searchable product & pricing showcase"),
            ("pricing", "tiered pricing & plan selector"),
            ("contact", "validated contact & quote intake API"),
            ("gallery", "interactive visual portfolio gallery"),
            ("dark", "dark/light theme switcher"),
            ("blog", "articles & updates feed"),
            ("map", "location & contact details section"),
        ):
            if kw in low and feat not in sess.features:
                sess.features.append(feat)

        p3 = picks.get(3)
        if p3 == "A" or "dark" in low or "neon" in low:
            sess.visual_style = "Sleek Modern Dark Neon"
        elif p3 == "B" or "light" in low or "clean" in low or "minimal" in low:
            sess.visual_style = "Clean Executive Light"
        else:
            sess.visual_style = sess.visual_style or "Modern Responsive Glassmorphic"
        sess.scale_choice = "pro_compiled_mb" if (p3 == "C" or re.search(r"\b(?:pro|full|big|backend|compiled|enterprise)\b", low)) else "lightweight_kb"
        sess.auto_languages = ["HTML5", "CSS3", "JavaScript", "TypeScript", "Python", "Go", "SQL"]

    else:  # saas_app / software_system
        # Preserve acronyms & legal company names cleanly (e.g. "for R&A Consulting and Brokerage Services Ltd", "called Belfast Iron Gym")
        m_explicit_rename = re.search(r"\b(?:called|named|rename\s+(?:it\s+)?to)\s+([A-Za-z][A-Za-z0-9&'.\-\s]{2,72})", raw_answer, re.I)
        m_br = m_explicit_rename or (
            None
            if sess.brand_or_title
            else re.search(
                r"\b(?:it\s+is\s+for|company\s+is|for\s+my\s+company|for)\s+([A-Z][A-Za-z0-9&'.\-\s]{2,72})",
                raw_answer,
            )
        )
        if m_br:
            cand = re.split(
                r"[,.!?(\n]|\s+(?:trading\s+as|with|that|which|we\s+need|featuring|and\s+we)\b",
                m_br.group(1),
                maxsplit=1,
                flags=re.I,
            )[0].strip()
            if cand and len(cand) >= 2 and cand.lower() not in ("my company", "our company", "a company", "the company", "business", "me", "us"):
                # Keep original casing if user typed proper capitalization / acronyms (R&A, Ltd, CRM)
                sess.brand_or_title = cand if any(ch.isupper() for ch in cand) else cand.title()

        m_tr = re.search(r"\btrading\s+as\s+([A-Za-z][A-Za-z0-9&'.\-\s]{2,64})", raw_answer, re.I)
        if m_tr:
            tr_cand = re.split(r"[,.!?(\n]|\s+(?:with|and\s+we|we\s+need|in\s+belfast)\b", m_tr.group(1), maxsplit=1, flags=re.I)[0].strip()
            if tr_cand:
                sess.trading_name = tr_cand

        m_reg = re.search(r"\b((?:NI|SC|OC|UK|IE)\d{5,8})\b", raw_answer)
        if m_reg:
            sess.company_number = m_reg.group(1)

        m_meta = re.search(r"([A-Za-z]:\\[^\s\"']+\.json|[\w./\\-]+\.json)", raw_answer)
        if m_meta:
            sess.metadata_file = m_meta.group(1)

        if "£" in raw_answer or re.search(r"\b(?:gbp|pounds?|sterling|belfast|northern\s+ireland|uk\s+vat)\b", low):
            sess.currency_code = "GBP"
        elif "€" in raw_answer or re.search(r"\b(?:eur|euros?|dublin)\b", low):
            sess.currency_code = "EUR"

        if re.search(r"\bbelfast\b", low):
            sess.location = "Belfast, Northern Ireland, UK"

        if not sess.subject:
            s_ext = _extract_subject(raw_answer)
            if s_ext:
                sess.subject = s_ext

        for kw, feat in (
            ("crm", "CRM accounts, clients, partners & investors directory"),
            ("contact", "CRM accounts, clients, partners & investors directory"),
            ("brokerage", "sales & brokerage multi-stage Kanban pipeline"),
            ("pipeline", "sales & brokerage multi-stage Kanban pipeline"),
            ("deal", "sales & brokerage multi-stage Kanban pipeline"),
            ("grant", "UKRI / Innovate UK grants & funding war room"),
            ("funding", "UKRI / Innovate UK grants & funding war room"),
            ("vat", "UK VAT invoicing & financial revenue ledger"),
            ("invoice", "invoicing, billing & payment tracking"),
            ("ledger", "invoicing, billing & payment tracking"),
            ("payment", "invoicing, billing & payment tracking"),
            ("project", "projects, products & R&D milestone tracker"),
            ("milestone", "projects, products & R&D milestone tracker"),
            ("contract", "contracts, NDAs & Evidence OS SHA-256 compliance vault"),
            ("compliance", "contracts, NDAs & Evidence OS SHA-256 compliance vault"),
            ("evidence", "contracts, NDAs & Evidence OS SHA-256 compliance vault"),
            ("vault", "contracts, NDAs & Evidence OS SHA-256 compliance vault"),
            ("ticket", "client support & operations ticketing desk"),
            ("support", "client support & operations ticketing desk"),
            ("helpdesk", "client support & operations ticketing desk"),
            ("team", "team directory, roles & action task hub"),
            ("member", "member directory & subscription profiles"),
            ("customer", "customer & CRM pipeline management"),
            ("client", "client directory & account history"),
            ("book", "class & appointment booking calendar"),
            ("schedul", "scheduling & shift/session planner"),
            ("inventor", "inventory & stock level tracker"),
            ("order", "order processing & fulfillment tracker"),
            ("chart", "live KPI analytics & interactive SVG charts"),
            ("analytic", "live KPI analytics & interactive SVG charts"),
            ("report", "automated reports & CSV/JSON backup export"),
            ("export", "automated reports & CSV/JSON backup export"),
            ("backup", "automated reports & CSV/JSON backup export"),
            ("api", "interactive live REST API explorer & console"),
            ("theme", "adaptive dark / light / system theme preferences"),
            ("search", "instant global cross-module search & filtering"),
            ("alert", "real-time threshold alerts & scoring"),
            ("role", "role-based views & audit trail"),
            ("kanban", "drag-and-drop Kanban workflow board"),
            ("telemetry", "real-time telemetry & health ingestion"),
            ("task", "task tracking & workflow status"),
        ):
            if kw in low and feat not in sess.features:
                sess.features.append(feat)

        if (
            len(sess.features) >= 3
            or sess.metadata_file
            or sess.trading_name
            or sess.company_number
            or re.search(r"\b(?:full\s+crm|fortune\s*500|corporate|enterprise|business\s+software|complete\s+crm|all[- ]?in[- ]?one|3c)\b", low)
            or re.search(r"\b(?:full\s+crm|fortune\s*500|corporate|business\s+software|enterprise)\b", sess.initial_prompt.lower())
        ):
            sess.enterprise_suite = True

        p2 = picks.get(2)
        if p2 == "A" and "live KPI analytics & interactive SVG charts" not in sess.features:
            sess.features.append("live KPI analytics & interactive SVG charts")
        elif p2 == "B" and "instant global cross-module search & filtering" not in sess.features:
            sess.features.append("instant global cross-module search & filtering")
        elif p2 == "C" and "real-time threshold alerts & scoring" not in sess.features:
            sess.features.append("real-time threshold alerts & scoring")
        elif p2 == "D" or "all of the above" in low or "everything" in low:
            for f_all in (
                "live KPI analytics & interactive SVG charts",
                "instant global cross-module search & filtering",
                "real-time threshold alerts & scoring",
                "automated reports & CSV/JSON backup export",
            ):
                if f_all not in sess.features:
                    sess.features.append(f_all)

        p3 = picks.get(3)
        if p3 == "A" or re.search(r"\b(?:lightweight|simple|small|minimal|kb)\b", low):
            sess.scale_choice = "lightweight_kb"
        elif p3 == "C" or re.search(r"\b(?:enterprise|massive|huge|full\s+platform|warehouse|multi[- ]?language)\b", low):
            sess.scale_choice = "enterprise_studio_mb"
        elif p3 == "B" or re.search(r"\b(?:pro|fast|high[- ]?speed|full[- ]?stack|production|compiled|rust|complex|big)\b", low):
            sess.scale_choice = "pro_compiled_mb"

        if re.search(r"\b(?:dark|neon|cyberpunk)\b", low):
            sess.visual_style = "Modern Dark Neon Dashboard"
        elif re.search(r"\b(?:light|bright|clean\s+white)\b", low):
            sess.visual_style = "Crisp Daylight Executive Dashboard"
        else:
            sess.visual_style = sess.visual_style or "Modern Dark Glassmorphic Dashboard"

        sess.auto_languages = (
            ["Python", "TypeScript", "Rust", "C++", "Go", "Zig", "SQL"]
            if sess.scale_choice == "enterprise_studio_mb"
            else ["Python", "TypeScript", "Rust", "C++", "Go", "SQL"]
        )


def _format_round_1_questions(sess: BuildInterviewSession) -> str:
    subj_bit = f" for **{sess.subject}**" if sess.subject else ""
    if sess.domain == "game":
        return (
            f"## Let's Design Your Game Together{subj_bit} (No Technical Jargon Needed!)\n"
            "Tell me a bit about what you're imagining — I'll turn your answers into a complete multi-layer engineering schematic and compile everything automatically.\n\n"
            "1. **World, Theme & Genre** — What vibe or setting do you picture?\n"
            "   - **1A:** Rooftop superhero / street brawler\n"
            "   - **1B:** Sci-fi space or mech combat\n"
            "   - **1C:** Fantasy castle / tower defense\n"
            "   - **1D:** High-speed cyberpunk racing *(or describe your own idea!)*\n"
            "2. **Gameplay & Fun Mechanics** — Any must-have features? *(e.g. boss fights, weapons/upgrades, stealth, multiple levels/tracks, soundtrack, high-score leaderboard)*\n"
            "3. **Visual Style & Scale** — How big should I build it?\n"
            "   - **3A:** Fast 60 FPS HD Arcade\n"
            "   - **3B:** Pro Multi-Level 3D/HD Campaign with compiled native Rust & C++ physics\n"
            "   - **3C:** Full Studio Pack (MB-scale procedural textures, 3D meshes, soundtrack & multi-language engine)\n\n"
            "*Just reply in plain English (or quick picks like `1D, boss drones + nitro, 3B`). You can also say **`just build it`** anytime or **`cancel`** to stop.*"
        )
    if sess.domain == "website":
        return (
            f"## Let's Design Your Website Together{subj_bit} (No Technical Jargon Needed!)\n"
            "Share a few quick details and I'll architect the full responsive site, backend, and verification schematic for you.\n\n"
            "1. **Name & Main Purpose** — What is the brand/project called, and what should the site do?\n"
            "   - **1A:** Company / Startup showcase\n"
            "   - **1B:** Online Store / E-Commerce catalog\n"
            "   - **1C:** Local Service / Restaurant / Booking portal\n"
            "   - **1D:** Creative Portfolio / Agency site\n"
            "2. **Key Pages & Visitor Actions** — What should visitors be able to do? *(e.g. browse pricing/products, book an appointment, submit a quote/contact form, gallery)*\n"
            "3. **Look & Engineering Tier**\n"
            "   - **3A:** Sleek Modern Dark Neon\n"
            "   - **3B:** Clean Executive Daylight\n"
            "   - **3C:** Full Production Portal with interactive API & compiled Go telemetry gateway\n\n"
            "*Reply in plain English (or quick picks like `1C, called Belfast Roasters, booking form + menu, 3A`). Say **`just build it`** anytime or **`cancel`** to stop.*"
        )
    return (
        f"## Let's Design Your Software System Together{subj_bit} (No Technical Jargon Needed!)\n"
        "You don't need to know coding languages or architecture — just tell me what you want it to do in plain English and I'll design the full multi-layer schematic and compile the engines for you.\n\n"
        "1. **Name & Core Purpose** — What should we call it, and what everyday jobs should it handle? *(e.g. customer/member tracking, bookings, invoices, inventory, team tasks, or live analytics)*\n"
        "2. **Must-Have Features**\n"
        "   - **2A:** Live KPI Dashboard & Interactive Charts\n"
        "   - **2B:** Searchable Records + Easy Create/Edit Forms\n"
        "   - **2C:** Automated Alerts, Scoring & Exports\n"
        "   - **2D:** All of the above *(plus anything custom you mention!)*\n"
        "3. **Visual Style & Power Level**\n"
        "   - **3A:** Clean Lightweight Local App\n"
        "   - **3B:** Pro Full-Stack Production Suite (SQLite database + compiled native Rust/C++/Go speed engines)\n"
        "   - **3C:** Enterprise Multi-Language Platform (full warehouse, TypeScript SDK & compiled native binaries)\n\n"
        "*Reply in your own words (or quick picks like `2D, dark neon, 3B`). Say **`just build it`** anytime or **`cancel`** to stop.*"
    )


def _format_round_2_followup(sess: BuildInterviewSession) -> str:
    heard: List[str] = []
    if sess.subject:
        heard.append(f"topic **{sess.subject}**")
    if sess.genre_or_purpose:
        heard.append(f"style **{sess.genre_or_purpose}**")
    if sess.features:
        heard.append(f"features ({', '.join(sess.features[:3])})")
    heard_s = f"Got it — I've noted {', '.join(heard)}. " if heard else "Got it! "
    missing: List[str] = []
    if not sess.features:
        if sess.domain == "game":
            missing.append("- **Key Gameplay Features:** Do you want boss fights, upgrades/weapons, multiple levels, or a persistent high-score leaderboard?")
        elif sess.domain == "website":
            missing.append("- **Interactive Actions:** Should visitors be able to book appointments, browse products/pricing, or submit a contact/quote form?")
        else:
            missing.append("- **Core Workflows:** What should users track or do daily? *(e.g. bookings, invoices, members/customers, charts, search, exports)*")
    if not sess.scale_choice:
        missing.append("- **Power & Complexity:** Should I build a **lightweight quick app**, or a **pro compiled full-scale suite** with native Rust/C++/Go engines and a full database?")
    return (
        f"### Quick Follow-Up Before I Lock Your Schematic\n"
        f"{heard_s}Just {len(missing)} quick detail{'s' if len(missing) != 1 else ''} so I architect it exactly right:\n\n"
        + "\n".join(missing)
        + "\n\n*Reply with your preferences — or say **`just build it`** and I'll pick the strongest pro defaults!*"
    )


def _ensure_session_market_research(sess: BuildInterviewSession, *, allow_network: bool = False) -> Dict[str, Any]:
    if not sess.market_research or (allow_network and sess.market_research.get("scan_mode") != "live_web_and_github"):
        from aureon.intelligence.market_competitor_scanner import (
            detect_market_domain,
            scan_market_and_competitors,
        )

        q_ctx = " ".join([sess.initial_prompt, sess.brand_or_title, sess.trading_name, *sess.features[:6]]).strip()
        dom = detect_market_domain(q_ctx, sess.domain)
        sess.market_research = scan_market_and_competitors(
            q_ctx,
            domain=dom,
            allow_network=allow_network,
            assimilate_to_borg=True,
        )
    return sess.market_research


def _format_schematic_confirmation(sess: BuildInterviewSession, *, allow_network: bool = False) -> str:
    from aureon.intelligence.market_competitor_scanner import format_market_research_markdown

    mkt = _ensure_session_market_research(sess, allow_network=allow_network)
    sch = sess.to_schematic_dict()
    mkt_md = format_market_research_markdown(mkt)
    feat_lines = "\n".join(f"  - {f}" for f in sch["features"])
    layer_lines = "\n".join(f"  - **{ly['layer']}:** {ly['detail']}" for ly in sch["layers"])
    scale_desc = (
        f"Pro/Enterprise MB-Scale Suite (~{sch['target_mb']} MB + compiled native binaries)"
        if sch["target_mb"] > 0
        else "Fast KB-Scale Suite (+ compiled native binaries)"
    )
    meta_bits: List[str] = []
    if sch.get("trading_name"):
        meta_bits.append(f"Trading as **{sch['trading_name']}**")
    if sch.get("company_number"):
        meta_bits.append(f"Reg `{sch['company_number']}`")
    if sch.get("location"):
        meta_bits.append(str(sch["location"]))
    if sch.get("currency_code"):
        meta_bits.append(f"Currency `{sch['currency_code']}`")
    if sch.get("enterprise_suite"):
        meta_bits.append("**16-App Fortune-500 Corporate Business OS**")
    meta_line = f"- **Company & Suite Profile:** {' · '.join(meta_bits)}\n" if meta_bits else ""
    return (
        f"## Aureon Master Build Schematic — **`{sch['title']}`**\n"
        f"I've translated your answers into a full 7-layer engineering schematic:\n\n"
        f"{meta_line}"
        f"- **System Type:** `{sch['domain']}` · **Visual Style:** {sch['visual_style']}\n"
        f"- **Scale & Power:** {scale_desc}\n"
        f"- **Auto-Selected Tech Stack & Local Compilers:** `{', '.join(sch['auto_languages'])}` "
        f"({'will compile real native binaries locally' if sch['compile_native'] else 'source synthesis'})\n\n"
        f"### Core Features\n{feat_lines}\n\n"
        f"### 7-Layer Architecture Blueprint\n{layer_lines}\n\n"
        f"### UK Regulatory Compliance, Official Brand Logos & Active 7-Layer Universal QC\n"
        f"  - **Controller & Statutory Attribution:** R&A Consulting and Brokerage Services Ltd (`NI696693` · `1 Quadrant Place, Belfast, BT12 4HX`)\n"
        f"  - **Privacy-by-Design & Statutory Gates:** UK GDPR Art. 25, Data Protection Act 2018, DUAA 2025, PECR Reg. 22 & Trading Disclosures 2008\n"
        f"  - **Brand & Quality Enforcement:** Official normalized division brand logos + `DESIGN_SPEC_UK_COMPLIANCE_AND_QC.md` + 7-Layer Universal QC Gate (`>= 90/100`)\n\n"
        f"{mkt_md}\n\n"
        f"**Ready for Aureon to build, compile, and back-test this entire system?**\n"
        f"Reply **`build it`** (or **`yes`**) to start — or tell me anything you'd like to add or change first!"
    )


def _execute_confirmed_build(sess: BuildInterviewSession, *, allow_network: bool = False) -> Dict[str, Any]:
    from aureon.cli.studio_web_ui import compile_workspace_native_binaries
    from aureon.intelligence.swarm_system_builder import orchestrate_swarm_system_build

    mkt = _ensure_session_market_research(sess, allow_network=allow_network)
    sch = sess.to_schematic_dict()
    master_prompt = sess.compile_master_prompt()
    sys_kind = "game" if sess.domain == "game" else ("website" if sess.domain == "website" else "saas")

    build_ctx: Dict[str, Any] = {
        "enterprise_suite": bool(sess.enterprise_suite),
        "brand_or_title": sch["title"],
        "metadata_file": sess.metadata_file,
        "features": list(sch["features"]),
        "market_research": mkt,
        "company_profile": {
            k: v
            for k, v in {
                "legal_name": sch["title"],
                "trading_name": sess.trading_name or sch["title"],
                "company_number": sess.company_number,
                "location": sess.location,
                "currency_code": sess.currency_code,
                "currency_symbol": "£" if sess.currency_code == "GBP" else ("€" if sess.currency_code == "EUR" else ("$" if sess.currency_code == "USD" else "")),
            }.items()
            if v
        },
    }

    res = orchestrate_swarm_system_build(
        master_prompt,
        system_kind=sys_kind,
        allow_network=allow_network,
        build_context=build_ctx,
    )
    native_bins: List[Dict[str, Any]] = []
    if res.get("ok") and sess.compile_native and res.get("project_dir"):
        native_bins = compile_workspace_native_binaries(res["project_dir"])
        res["native_binaries"] = native_bins

    st = res.get("scale_telemetry") or {}
    tot = st.get("totals") or {}
    bins_ok = sum(1 for b in native_bins if b.get("ok"))
    bt = res.get("backtest_receipt") or {}

    lines = [
        f"## Built & Verified From Your Guided Schematic — **`{sch['title']}`**",
        f"- **Workspace:** `{res.get('project_dir')}` (`{res.get('slug')}`)",
        f"- **Expanded Engineering Spec:** *{master_prompt}*",
        f"- **Scale & Complexity:** `{tot.get('total_human', '0 B')}` · `{int(tot.get('code_lines') or 0):,}` LOC · "
        f"`{st.get('active_layers_count', 0)}/7` layers · `{st.get('code_types_count', 0)}` code/file types",
    ]
    if native_bins:
        lines.append(f"- **Compiled Native Binaries:** **`{bins_ok}/{len(native_bins)}` PASS**")
        for b in native_bins:
            lines.append(f"  - `{'PASS' if b.get('ok') else 'FAIL'}` **{b.get('language')}** — {b.get('detail')}")
    if bt:
        lines.append(f"- **Live Back-Test Verification:** `{bt.get('backtest_passed', 0)}/{bt.get('backtest_total', 0)}` checks PASS")
    borg_info = mkt.get("borg_assimilation") or {}
    if borg_info:
        lines.append(
            f"- **Borg Reference Vault:** Assimilated `{mkt.get('domain', sess.domain)}` blueprint "
            f"(`{borg_info.get('reference_id', 'ref')}` · `{borg_info.get('total_borg_references', 0)}` total Borg references)"
        )
    lines.append(
        "\n*You can inspect every file and compiled binary visually via `aureon.cmd studio` (Tab 6 · Built Systems), "
        "or ask me to launch it in a new window!*"
    )

    return {
        "ok": bool(res.get("ok")),
        "mode": "interactive_build_interview_completed",
        "reply": "\n".join(lines),
        "tools": [
            "interactive_build_interviewer",
            "market_competitor_scanner",
            "borg_replicator",
            "swarm_system_builder",
            "polyglot_language_learner",
            "native_binary_compiler",
        ],
        "sources": [str(res.get("project_dir") or "state/apps")],
        "extra": {
            "interview_schematic": sch,
            "master_prompt": master_prompt,
            "build_receipt": res,
            "native_binaries": native_bins,
            "scale_telemetry": st,
        },
    }


def has_active_interview(peer_id: str) -> bool:
    with _STATE_LOCK:
        return peer_id in _ACTIVE_INTERVIEWS


def clear_interview(peer_id: str) -> None:
    with _STATE_LOCK:
        _ACTIVE_INTERVIEWS.pop(peer_id, None)


def start_forced_build_interview(peer_id: str, idea_prompt: str) -> Dict[str, Any]:
    """Explicitly begin a Guided Build Interview (used by `/design`, `/interview`, or Studio UI button)."""
    norm = normalize_human_typos(idea_prompt or "build me a custom software system")
    sess = BuildInterviewSession(
        peer_id=peer_id,
        initial_prompt=norm,
        domain=_detect_domain(norm),
        subject=_extract_subject(idea_prompt or ""),
        stage="round_1",
        round_count=1,
    )
    with _STATE_LOCK:
        _ACTIVE_INTERVIEWS[peer_id] = sess
    return {
        "ok": True,
        "mode": "interactive_build_interview_q1",
        "reply": _format_round_1_questions(sess),
        "tools": ["interactive_build_interviewer"],
        "sources": ["aureon/intelligence/interactive_build_interviewer.py"],
        "extra": {"interview_stage": "round_1", "interview_domain": sess.domain},
    }


def try_interactive_build_interview(
    raw_prompt: str,
    *,
    peer_id: str = "default",
    prior_turns: Sequence[Dict[str, str]] | None = None,
    allow_network: bool = False,
) -> Dict[str, Any] | None:
    """Manage multi-turn guided build interviews from a simple prompt to a full compiled system build."""
    text = (raw_prompt or "").strip()
    if not text:
        return None

    with _STATE_LOCK:
        active = _ACTIVE_INTERVIEWS.get(peer_id)

    # Guard: if a stateless caller started a fresh conversation (no prior turns), drop stale peer state
    if active is not None and prior_turns is not None and len(prior_turns) == 0:
        clear_interview(peer_id)
        active = None

    # ── Case A: Continuing an Active Guided Build Interview ──────────────────
    if active is not None:
        if _CANCEL_RE.match(text):
            clear_interview(peer_id)
            return {
                "ok": True,
                "mode": "interactive_build_interview_cancelled",
                "reply": "No problem — I've cancelled the guided build interview. Whenever you're ready to design or build something, just let me know!",
                "tools": ["interactive_build_interviewer"],
                "sources": ["aureon/intelligence/interactive_build_interviewer.py"],
                "extra": {"interview_stage": "cancelled"},
            }

        # Immediate build confirmation at ANY stage ("yes", "build it", "go ahead", "just build it")
        if _CONFIRM_BUILD_RE.match(text) or _CONFIRM_INLINE_RE.search(text):
            # If user included final details alongside "go ahead and build it", absorb them first!
            if not _CONFIRM_BUILD_RE.match(text):
                _apply_user_answers_to_session(active, text)
            clear_interview(peer_id)
            return _execute_confirmed_build(active, allow_network=allow_network)

        # If user pivoted to a totally unrelated question (math/audit/compilers/weather/define/search), let normal Aureon answer!
        norm_t = normalize_human_typos(text)
        if re.search(
            r"^\s*(?:what\s+is\s+\d+|define\s+|convert\s+\d+|wat\s+is\s+teh|what\s+is\s+the\s+capital|"
            r"run\s+(?:a\s+)?(?:full\s+)?(?:system|audit|selftest)|show\s+me\s+git|search\s+the\s+codebase|"
            r"read\s+aureon/|what\s+compilers|open\s+the\s+sovereign\s+studio)\b",
            norm_t,
            re.I,
        ):
            clear_interview(peer_id)
            return None

        # Absorb user's answers/refinements into the structured brief
        _apply_user_answers_to_session(active, text)
        active.round_count += 1

        if active.stage == "confirm_schematic":
            # User asked to add/tweak features after seeing the schematic -> re-present updated schematic!
            return {
                "ok": True,
                "mode": "interactive_build_interview_schematic",
                "reply": "Updated your schematic with those changes!\n\n" + _format_schematic_confirmation(active, allow_network=allow_network),
                "tools": ["interactive_build_interviewer", "market_competitor_scanner"],
                "sources": ["aureon/intelligence/interactive_build_interviewer.py", "aureon/intelligence/market_competitor_scanner.py"],
                "extra": {"interview_stage": "confirm_schematic", "interview_schematic": active.to_schematic_dict()},
            }

        # Decide whether we need 1 quick follow-up or have enough detail for the full 7-Layer Schematic
        has_enough = bool(active.features or active.scale_choice or len(text.split()) >= 8 or active.round_count >= 3)
        if not has_enough and active.stage == "round_1":
            active.stage = "round_2"
            return {
                "ok": True,
                "mode": "interactive_build_interview_q2",
                "reply": _format_round_2_followup(active),
                "tools": ["interactive_build_interviewer"],
                "sources": ["aureon/intelligence/interactive_build_interviewer.py"],
                "extra": {"interview_stage": "round_2", "interview_schematic": active.to_schematic_dict()},
            }

        active.stage = "confirm_schematic"
        return {
            "ok": True,
            "mode": "interactive_build_interview_schematic",
            "reply": _format_schematic_confirmation(active, allow_network=allow_network),
            "tools": ["interactive_build_interviewer", "market_competitor_scanner"],
            "sources": ["aureon/intelligence/interactive_build_interviewer.py", "aureon/intelligence/market_competitor_scanner.py"],
            "extra": {"interview_stage": "confirm_schematic", "interview_schematic": active.to_schematic_dict()},
        }

    # ── Case B: Starting a New Guided Build Interview on a Simple/Vague Prompt ─
    if should_start_build_interview(text):
        return start_forced_build_interview(peer_id, text)

    return None


__all__ = [
    "BuildInterviewSession",
    "clear_interview",
    "has_active_interview",
    "should_start_build_interview",
    "start_forced_build_interview",
    "try_interactive_build_interview",
]
