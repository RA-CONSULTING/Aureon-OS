#!/usr/bin/env python3
"""Unified HNC 5W+H Closed-Loop Cognitive Feedback Spine for Aureon-OS.

Interprets every user prompt across WHO / WHAT / WHERE / WHEN / WHY / HOW
before dispatch, builds dynamic theme & organ plans, audits candidate outputs
against the user's actual 5W+H intent (catching cold bio-on-greeting dumps,
wrong-theme game templates, unverified code, and scramble/deflection drift),
and emits closed-loop telemetry onto Aureon's ThoughtBus grounded in live HNC
coherence (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence


@dataclass
class FiveWHIntent:
    """Structured WHO / WHAT / WHERE / WHEN / WHY / HOW decomposition of one user turn."""

    raw_prompt: str
    who_speaker: str = ""
    who_is_self_intro: bool = False
    who_is_personal_greeting: bool = False
    who_asks_how_are_you: bool = False
    who_is_third_person_bio_query: bool = False
    who_protagonist: str = ""
    who_antagonists: str = ""
    what_intent_kind: str = "general_conversation"
    what_theme: str = ""
    what_required_concepts: List[str] = field(default_factory=list)
    where_setting: str = ""
    where_surface: str = "terminal"
    when_temporal: str = "timeless"
    why_goal: str = "direct_answer"
    how_organs: List[str] = field(default_factory=list)
    theme_spec: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "who": {
                "speaker": self.who_speaker,
                "self_intro": self.who_is_self_intro,
                "personal_greeting": self.who_is_personal_greeting,
                "asks_how_are_you": self.who_asks_how_are_you,
                "third_person_bio_query": self.who_is_third_person_bio_query,
                "protagonist": self.who_protagonist,
                "antagonists": self.who_antagonists,
            },
            "what": {
                "intent_kind": self.what_intent_kind,
                "theme": self.what_theme,
                "required_concepts": list(self.what_required_concepts),
            },
            "where": {
                "setting": self.where_setting,
                "surface": self.where_surface,
            },
            "when": self.when_temporal,
            "why": self.why_goal,
            "how_organs": list(self.how_organs),
        }


# Authentic theme blueprints for playable 60 FPS tkinter + headless arcade games
THEME_BLUEPRINTS: Dict[str, Dict[str, Any]] = {
    "cowboy": {
        "key": "cowboy",
        "title": "Wild West Cowboy Showdown",
        "class_name": "CowboyShooterGame",
        "slug": "cowboy_shooter_game",
        "protagonist": "Sheriff",
        "enemy_singular": "Outlaw",
        "enemy_plural": "Outlaws",
        "projectile": "RevolverShot",
        "setting": "wild_west",
        "sky_bg": "#2b140d",
        "horizon_bg": "#7c2d12",
        "ground_bg": "#b4692e",
        "accent": "#fbbf24",
        "player_color": "#d97706",
        "enemy_color": "#b91c1c",
        "bullet_color": "#fde047",
        "spark_color": "#fb923c",
        "hud_label": "BOUNTY",
        "life_glyph": "★ ",
        "game_over_title": "OUTDRAWN AT HIGH NOON — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Shoot · R: Restart · Esc: Quit",
        "match_keywords": (
            "cowboy",
            "western",
            "sheriff",
            "outlaw",
            "bandit",
            "saloon",
            "wild west",
            "revolver",
            "gunslinger",
            "frontier",
            "high noon",
        ),
        "expected_terms": ("cowboy", "sheriff", "outlaw", "wild west"),
    },
    "pirate": {
        "key": "pirate",
        "title": "Pirate Broadside — High Seas Cannon Battle",
        "class_name": "PirateShooterGame",
        "slug": "pirate_shooter_game",
        "protagonist": "Pirate Captain",
        "enemy_singular": "Corsair",
        "enemy_plural": "Corsairs",
        "projectile": "Cannonball",
        "setting": "ocean",
        "sky_bg": "#0c1f3a",
        "horizon_bg": "#155e75",
        "ground_bg": "#0e4f6e",
        "accent": "#fbbf24",
        "player_color": "#92400e",
        "enemy_color": "#dc2626",
        "bullet_color": "#f8fafc",
        "spark_color": "#fb923c",
        "hud_label": "GOLD",
        "life_glyph": "⚓ ",
        "game_over_title": "SHIP SUNK — DAVY JONES' LOCKER",
        "controls_hint": "WASD/Arrows · Space or Click: Fire Cannons · R: Restart · Esc: Quit",
        "match_keywords": ("pirate", "buccaneer", "corsair", "galleon", "cannon", "high seas"),
        "expected_terms": ("pirate", "cannon", "corsair"),
    },
    "zombie": {
        "key": "zombie",
        "title": "Zombie Outbreak Survival Shooter",
        "class_name": "ZombieShooterGame",
        "slug": "zombie_shooter_game",
        "protagonist": "Survivor",
        "enemy_singular": "Zombie",
        "enemy_plural": "Zombies",
        "projectile": "PulseRound",
        "setting": "apocalypse",
        "sky_bg": "#0c130f",
        "horizon_bg": "#1a2e22",
        "ground_bg": "#1f2937",
        "accent": "#84cc16",
        "player_color": "#38bdf8",
        "enemy_color": "#4ade80",
        "bullet_color": "#fde047",
        "spark_color": "#a3e635",
        "hud_label": "KILLS",
        "life_glyph": "♥ ",
        "game_over_title": "OVERRUN BY THE HORDE — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Fire · R: Restart · Esc: Quit",
        "match_keywords": ("zombie", "undead", "horde", "apocalypse"),
        "expected_terms": ("zombie", "survivor"),
    },
    "knight": {
        "key": "knight",
        "title": "Castle Siege — Knight vs. Dragons",
        "class_name": "KnightShooterGame",
        "slug": "knight_shooter_game",
        "protagonist": "Knight",
        "enemy_singular": "Dragon",
        "enemy_plural": "Dragons",
        "projectile": "FlameArrow",
        "setting": "castle",
        "sky_bg": "#141126",
        "horizon_bg": "#312e81",
        "ground_bg": "#374151",
        "accent": "#f59e0b",
        "player_color": "#cbd5e1",
        "enemy_color": "#ef4444",
        "bullet_color": "#f97316",
        "spark_color": "#fde047",
        "hud_label": "HONOR",
        "life_glyph": "⚔ ",
        "game_over_title": "CASTLE FALLEN — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Fire Arrows · R: Restart · Esc: Quit",
        "match_keywords": ("knight", "medieval", "dragon", "castle", "archer", "paladin"),
        "expected_terms": ("knight", "dragon", "castle"),
    },
    "tank": {
        "key": "tank",
        "title": "Armored Tank Battle Arena",
        "class_name": "TankShooterGame",
        "slug": "tank_shooter_game",
        "protagonist": "Commander Tank",
        "enemy_singular": "EnemyTank",
        "enemy_plural": "Enemy Tanks",
        "projectile": "TankShell",
        "setting": "battlefield",
        "sky_bg": "#1c1917",
        "horizon_bg": "#3f3f46",
        "ground_bg": "#44403c",
        "accent": "#f59e0b",
        "player_color": "#65a30d",
        "enemy_color": "#dc2626",
        "bullet_color": "#fde047",
        "spark_color": "#f97316",
        "hud_label": "SCORE",
        "life_glyph": "■ ",
        "game_over_title": "ARMOR DESTROYED — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Fire Shell · R: Restart · Esc: Quit",
        "match_keywords": ("tank", "panzer", "artillery", "armored"),
        "expected_terms": ("tank", "shell"),
    },
    "wizard": {
        "key": "wizard",
        "title": "Arcane Wizard Spell Duel",
        "class_name": "WizardShooterGame",
        "slug": "wizard_shooter_game",
        "protagonist": "Wizard",
        "enemy_singular": "Wraith",
        "enemy_plural": "Wraiths",
        "projectile": "Fireball",
        "setting": "arcane_tower",
        "sky_bg": "#140b29",
        "horizon_bg": "#3b0764",
        "ground_bg": "#1e1b4b",
        "accent": "#c084fc",
        "player_color": "#a855f7",
        "enemy_color": "#f43f5e",
        "bullet_color": "#38bdf8",
        "spark_color": "#e879f9",
        "hud_label": "MANA",
        "life_glyph": "✦ ",
        "game_over_title": "TOWER BREACHED — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Cast Spell · R: Restart · Esc: Quit",
        "match_keywords": ("wizard", "mage", "sorcerer", "magic", "spell", "fireball"),
        "expected_terms": ("wizard", "spell", "fireball"),
    },
    "ninja": {
        "key": "ninja",
        "title": "Shadow Ninja Shuriken Showdown",
        "class_name": "NinjaShooterGame",
        "slug": "ninja_shooter_game",
        "protagonist": "Ninja",
        "enemy_singular": "Ronin",
        "enemy_plural": "Ronin",
        "projectile": "Shuriken",
        "setting": "dojo_night",
        "sky_bg": "#090d16",
        "horizon_bg": "#1e1b4b",
        "ground_bg": "#1f2937",
        "accent": "#f43f5e",
        "player_color": "#e2e8f0",
        "enemy_color": "#ef4444",
        "bullet_color": "#cbd5e1",
        "spark_color": "#fb7185",
        "hud_label": "SCORE",
        "life_glyph": "❖ ",
        "game_over_title": "DOJO FALLEN — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Throw Shuriken · R: Restart · Esc: Quit",
        "match_keywords": ("ninja", "samurai", "shuriken", "shinobi", "dojo"),
        "expected_terms": ("ninja", "shuriken"),
    },
    "space": {
        "key": "space",
        "title": "Rocket Ship vs. Asteroids",
        "class_name": "SpaceShooterGame",
        "slug": "rocket_asteroids_game",
        "protagonist": "Rocket Ship",
        "enemy_singular": "Asteroid",
        "enemy_plural": "Asteroids",
        "projectile": "PlasmaLaser",
        "setting": "deep_space",
        "sky_bg": "#070b19",
        "horizon_bg": "#0f172a",
        "ground_bg": "#070b19",
        "accent": "#38bdf8",
        "player_color": "#e2e8f0",
        "enemy_color": "#94a3b8",
        "bullet_color": "#38bdf8",
        "spark_color": "#fb923c",
        "hud_label": "SCORE",
        "life_glyph": "▲ ",
        "game_over_title": "HULL BREACHED — GAME OVER",
        "controls_hint": "WASD/Arrows · Space: Fire · R: Restart · Esc: Quit",
        "match_keywords": ("space", "rocket", "asteroid", "astriod", "spaceship", "invader", "galaga", "alien", "starship"),
        "expected_terms": ("rocket", "asteroid", "space"),
    },
}

_GENERIC_THEME_STOP = frozenset(
    {
        "a",
        "an",
        "the",
        "simple",
        "basic",
        "fun",
        "cool",
        "nice",
        "good",
        "small",
        "mini",
        "quick",
        "playable",
        "interactive",
        "python",
        "2d",
        "3d",
        "ascii",
        "gui",
        "desktop",
        "window",
        "new",
        "arcade",
        "video",
        "shooter",
        "shotter",
        "shooting",
        "game",
        "me",
        "my",
        "that",
        "for",
        "with",
        "in",
        "to",
        "can",
        "play",
    }
)

_GREET_LEAD_RE = re.compile(
    r"^\s*(?:hi|hello|hey|hiya|howdy|yo|alright|morning|good\s+(?:morning|afternoon|evening))\b",
    re.I,
)
_SELF_INTRO_RE = re.compile(
    r"\b(?:it'?s|its|this\s+is|my\s+name\s+is|my\s+name'?s|i\s+am|i'?m|im|call\s+me)\s+"
    r"([A-Za-z][A-Za-z'\-]{1,22}(?:\s+[A-Za-z][A-Za-z'\-]{1,22}){0,2})\b",
    re.I,
)
_SELF_INTRO_STOP = frozenset(
    {
        "how",
        "what",
        "whats",
        "who",
        "where",
        "when",
        "why",
        "and",
        "are",
        "you",
        "today",
        "here",
        "aureon",
        "a",
        "an",
        "the",
        "not",
        "very",
        "so",
        "good",
        "fine",
        "great",
        "back",
        "ready",
        "online",
        "working",
        "testing",
        "trying",
        "looking",
        "building",
        "making",
        "going",
        "just",
    }
)
_BIO_ASK_RE = re.compile(
    r"\b(?:who\s+(?:is|was|created|made|built|founded|authored|designed|developed)|"
    r"tell\s+me\s+about|biography\s+of|bio\s+of|what\s+is\s+(?:gary'?s|his)\s+orcid|"
    r"0009-0004-2792-4649|ni696693|r\s*&\s*a\s+consulting|aureon\s+zorza|aureon\s+institute)\b",
    re.I,
)
_HOW_ARE_YOU_RE = re.compile(
    r"\b(?:how\s+are\s+you(?:\s+(?:doing|today|mate|feeling))?|how'?s\s+it\s+going|how\s+are\s+things|you\s+alright)\b",
    re.I,
)
_GAME_BUILD_RE = re.compile(
    r"\b(?:build|make|create|write|code|develop|design|generate|give\s+me)\b[^.?!]{0,70}"
    r"\b(?:game|shooter|shotter|arcade|snake|tic[- ]?tac[- ]?toe|pong|breakout)\b",
    re.I,
)
_LAUNCH_WINDOW_RE = re.compile(
    r"\b(?:run|launch|open|start|play|execute|pop\s+open)\b[^.?!]{0,40}\b(?:it|that|this|game|code|script|app|program|window)\b"
    r"|\bin\s+a\s+(?:new\s+)?window\b",
    re.I,
)


def build_custom_theme_spec(theme_noun: str) -> Dict[str, Any]:
    """Build an authentic dynamic theme specification for any arbitrary user-requested game theme."""
    clean = re.sub(r"[^a-zA-Z0-9]+", "", (theme_noun or "").strip()).lower()
    if clean in THEME_BLUEPRINTS:
        return dict(THEME_BLUEPRINTS[clean])
    if not clean or clean in _GENERIC_THEME_STOP:
        return dict(THEME_BLUEPRINTS["space"])
    cap = clean.capitalize()
    return {
        "key": clean,
        "title": f"{cap} Showdown Arcade",
        "class_name": f"{cap}ShooterGame",
        "slug": f"{clean}_shooter_game",
        "protagonist": cap,
        "enemy_singular": "Invader",
        "enemy_plural": "Invaders",
        "projectile": f"{cap}Shot",
        "setting": f"{clean}_arena",
        "sky_bg": "#111827",
        "horizon_bg": "#1f2937",
        "ground_bg": "#27272a",
        "accent": "#f59e0b",
        "player_color": "#38bdf8",
        "enemy_color": "#ef4444",
        "bullet_color": "#fde047",
        "spark_color": "#fb923c",
        "hud_label": "SCORE",
        "life_glyph": "♦ ",
        "game_over_title": f"{cap.upper()} OVERRUN — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Fire · R: Restart · Esc: Quit",
        "match_keywords": (clean,),
        "expected_terms": (clean,),
    }


def detect_game_theme(prompt: str) -> Dict[str, Any]:
    """Extract the exact user-requested game theme blueprint from natural language."""
    low = (prompt or "").lower()
    # 1. Explicit non-space themed blueprints take priority over generic "shooter"
    for key, bp in THEME_BLUEPRINTS.items():
        if key == "space":
            continue
        if any(kw in low for kw in bp["match_keywords"]):
            return dict(bp)
    # 2. Explicit space/rocket/asteroid keywords
    if any(kw in low for kw in THEME_BLUEPRINTS["space"]["match_keywords"]):
        return dict(THEME_BLUEPRINTS["space"])
    # 3. Dynamic noun extraction before "shooter" / "game" (e.g. "dinosaur shooter game", "viking battle game")
    m_dyn = re.search(
        r"\b([a-z]{3,18})\s+(?:shooter|shotter|shooting|battle|combat|defender|survival|arcade)\s*(?:game)?\b",
        low,
    )
    if m_dyn and m_dyn.group(1) not in _GENERIC_THEME_STOP:
        return build_custom_theme_spec(m_dyn.group(1))
    m_dyn2 = re.search(r"\b(?:a|an)\s+([a-z]{3,18})\s+game\b", low)
    if m_dyn2 and m_dyn2.group(1) not in _GENERIC_THEME_STOP and m_dyn2.group(1) not in {"snake", "tic"}:
        return build_custom_theme_spec(m_dyn2.group(1))
    return dict(THEME_BLUEPRINTS["space"])


def _extract_speaker_name(prompt: str) -> str:
    m = _SELF_INTRO_RE.search(prompt or "")
    if not m:
        return ""
    raw_words = m.group(1).strip().split()
    kept: List[str] = []
    for w in raw_words:
        wl = w.lower().strip(".,!?")
        if not wl or wl in _SELF_INTRO_STOP:
            break
        kept.append(w.capitalize() if w.islower() else w)
    return " ".join(kept)


def parse_5wh_intent(prompt: str, history: Sequence[Dict[str, str]] | None = None) -> FiveWHIntent:
    """Decompose a user prompt + prior turns into structured WHO / WHAT / WHERE / WHEN / WHY / HOW."""
    raw = str(prompt or "").strip()
    low = raw.lower()
    _ = history  # reserved for multi-turn disambiguation

    intent = FiveWHIntent(raw_prompt=raw)

    # ── WHO ──────────────────────────────────────────────────────────────────
    has_greet_lead = bool(_GREET_LEAD_RE.match(raw))
    asks_how_are_you = bool(_HOW_ARE_YOU_RE.search(raw))
    speaker_name = _extract_speaker_name(raw)
    is_bio_ask = bool(_BIO_ASK_RE.search(raw))

    intent.who_speaker = speaker_name
    intent.who_is_self_intro = bool(speaker_name)
    intent.who_is_personal_greeting = has_greet_lead
    intent.who_asks_how_are_you = asks_how_are_you
    intent.who_is_third_person_bio_query = is_bio_ask and not (has_greet_lead and bool(speaker_name))

    # ── WHEN ─────────────────────────────────────────────────────────────────
    if re.search(r"\b(?:today|right\s+now|currently|live|latest|now)\b", low):
        intent.when_temporal = "live_now"
    elif re.search(r"\b(?:202[89]|203\d|next\s+year|future)\b", low):
        intent.when_temporal = "future"
    elif re.search(r"\b(?:1\d{3}|history|when\s+did|was\s+built|ancient)\b", low):
        intent.when_temporal = "historical"

    # ── WHERE ────────────────────────────────────────────────────────────────
    if re.search(r"\bin\s+a\s+(?:new\s+)?window\b|\bdesktop\s+window\b|\bplayable\b", low):
        intent.where_surface = "gui_window"
    elif re.search(r"\b(?:aureon|scripts|tests)/[A-Za-z0-9_./-]+\.py\b|\bcodebase\b|\brepo\b", low):
        intent.where_surface = "repo_file"

    # ── WHAT / WHY / HOW ─────────────────────────────────────────────────────
    if has_greet_lead and (asks_how_are_you or speaker_name) and not _GAME_BUILD_RE.search(raw) and not is_bio_ask:
        intent.what_intent_kind = "personal_greeting_checkin"
        intent.why_goal = "warm_personal_greeting_and_status"
        intent.how_organs = ["hnc_field", "self_governance", "session_profile_memory", "aureon_7b"]
        if speaker_name:
            intent.what_required_concepts = [speaker_name.split()[0].lower()]
        return intent

    if intent.who_is_third_person_bio_query:
        intent.what_intent_kind = "biography_query"
        intent.why_goal = "grounded_creator_biography"
        intent.how_organs = ["self_governance", "sovereign_identity"]
        return intent

    if _GAME_BUILD_RE.search(raw):
        intent.what_intent_kind = "build_playable_game"
        intent.why_goal = "playable_interactive_experience"
        intent.where_surface = "gui_window"
        if "snake" in low and "snake_case" not in low:
            intent.what_theme = "snake"
            intent.where_setting = "arcade_grid"
            intent.who_protagonist = "Snake"
            intent.what_required_concepts = ["snake"]
        elif any(k in low for k in ("tic tac toe", "tic-tac-toe", "tictactoe")):
            intent.what_theme = "tic_tac_toe"
            intent.where_setting = "board_3x3"
            intent.who_protagonist = "Player X"
            intent.who_antagonists = "Minimax AI"
            intent.what_required_concepts = ["tic", "minimax"]
        else:
            bp = detect_game_theme(raw)
            intent.theme_spec = bp
            intent.what_theme = str(bp["key"])
            intent.where_setting = str(bp["setting"])
            intent.who_protagonist = str(bp["protagonist"])
            intent.who_antagonists = str(bp["enemy_plural"])
            intent.what_required_concepts = list(bp.get("expected_terms") or [bp["key"]])
        intent.how_organs = [
            "hnc_field",
            "self_governance",
            "coding_workforce",
            "aureon_7b_coding_hat",
            "code_security_auditor",
            "isolated_test_pilot",
            "godel_prime_mycelia",
        ]
        return intent

    if _LAUNCH_WINDOW_RE.search(raw) and not re.search(r"\b(?:how\s+do\s+i|how\s+to|what\s+is)\b", low):
        intent.what_intent_kind = "launch_or_run_code"
        intent.where_surface = "gui_window"
        intent.why_goal = "execute_verified_artifact"
        intent.how_organs = ["self_governance", "code_security_auditor", "window_launcher"]
        return intent

    if re.search(r"\b(?:fix|repair|debug)\b", low) and ("```" in raw or ".py" in low):
        intent.what_intent_kind = "repair_code"
        intent.why_goal = "verified_code_repair"
        intent.how_organs = ["hnc_field", "self_governance", "ast_beam_self_repair", "isolated_test_pilot"]
        return intent

    if re.search(r"\b(?:write|implement|create|build|code)\b[^.?!]{0,40}\b(?:python|function|class|algorithm|script)\b", low):
        intent.what_intent_kind = "build_code_or_algorithm"
        intent.why_goal = "verified_code_artifact"
        intent.how_organs = ["hnc_field", "self_governance", "coding_workforce", "isolated_test_pilot"]
        return intent

    if re.search(r"\b(?:audit|selftest|self-test|pytest|ruff|git\s+(?:status|diff)|outline)\b", low):
        intent.what_intent_kind = "tool_or_repo_action"
        intent.why_goal = "verified_tool_execution"
        intent.how_organs = ["self_governance", "unified_toolbox", "tool_use_orchestrator"]
        return intent

    intent.how_organs = ["hnc_field", "self_governance", "sovereign_cognition", "aureon_7b"]
    return intent


def audit_output_against_5wh(
    intent: FiveWHIntent,
    reply: str,
    *,
    mode: str = "",
    coding_receipt: Dict[str, Any] | None = None,
    tools_executed: Sequence[str] = (),
) -> Dict[str, Any]:
    """Closed-loop HNC 5W+H verification monitor checking whether the output truly satisfies the user's request."""
    from aureon.cli.production_selftest import has_scramble_or_deflection

    rep = str(reply or "").strip()
    rep_low = rep.lower()
    reasons: List[str] = []
    repair_directive = ""

    # 1. Anti-scramble & anti-deflection check
    scram, scram_reason = has_scramble_or_deflection(intent.raw_prompt, rep)
    scramble_ok = not scram
    if scram:
        reasons.append(f"scramble_or_deflection:{scram_reason}")

    # 2. WHO check: personal greeting must NOT dump a cold third-person ORCID biography or call user "Aureon"
    who_ok = True
    if intent.what_intent_kind == "personal_greeting_checkin":
        if "orcid" in rep_low and "ni696693" in rep_low and "is the creator of" in rep_low:
            who_ok = False
            reasons.append("who_mismatch:dumped_third_person_bio_on_personal_greeting")
            repair_directive = "Greet the speaker personally by name and answer how Aureon is doing today."
        if re.match(r"^\s*(?:hi|hello|hey),?\s+aureon\b", rep_low):
            who_ok = False
            reasons.append("who_mismatch:called_user_aureon")
            repair_directive = "Greet the user warmly as Aureon without calling the user 'Aureon'."

    # 3. WHAT / THEME check: themed playable game MUST actually match the requested theme!
    what_theme_ok = True
    if intent.what_intent_kind == "build_playable_game" and intent.what_theme not in {"", "space", "snake", "tic_tac_toe"}:
        bp = intent.theme_spec or build_custom_theme_spec(intent.what_theme)
        expected_terms = tuple(bp.get("expected_terms") or (intent.what_theme,))
        has_requested_theme = any(t.lower() in rep_low for t in expected_terms)
        wrong_space_stamp = ("rocket ship vs. asteroids" in rep_low) or ("class spaceshootergame" in rep_low)
        if wrong_space_stamp or not has_requested_theme:
            what_theme_ok = False
            reasons.append(f"what_theme_mismatch:requested={intent.what_theme}")
            repair_directive = (
                f"Re-synthesize playable game faithfully matching theme `{intent.what_theme}` "
                f"(`{bp.get('class_name')}`, `{bp.get('title')}`) instead of generic space shooter."
            )

    # 4. Action vs Wikipedia hijack check
    action_ok = True
    if intent.what_intent_kind == "launch_or_run_code" and (
        "microsoft windows" in rep_low or "wikipedia_rest_api" in rep_low or "deep_reasoning_wikipedia_full" in rep_low
    ):
        action_ok = False
        reasons.append("where_action_mismatch:wikipedia_hijack_on_launch")
        repair_directive = "Execute the governed window launcher on the recent verified code block."

    # 5. Verification / Test Pilot check for coding outputs
    verification_ok = True
    if coding_receipt is not None and isinstance(coding_receipt, dict):
        sec_ok = bool((coding_receipt.get("security_audit") or {}).get("ok", True))
        tp_ok = bool((coding_receipt.get("test_pilot") or {}).get("ok", True))
        if not (sec_ok and tp_ok):
            verification_ok = False
            reasons.append(f"verification_incomplete:sec={sec_ok},tp={tp_ok}")

    checks = [scramble_ok, who_ok, what_theme_ok, action_ok, verification_ok]
    score = round(sum(1 for c in checks if c) / len(checks), 3)
    aligned = all(checks)
    return {
        "aligned": aligned,
        "alignment_score": score,
        "who_ok": who_ok,
        "what_theme_ok": what_theme_ok,
        "action_ok": action_ok,
        "verification_ok": verification_ok,
        "scramble_ok": scramble_ok,
        "mismatch_reasons": reasons,
        "repair_directive": repair_directive,
        "mode": mode,
        "tools_count": len(tools_executed),
    }


def emit_hnc_feedback_thought(
    intent: FiveWHIntent,
    audit: Dict[str, Any],
    *,
    iterations: int = 1,
    repairs_triggered: Sequence[str] = (),
) -> Dict[str, Any]:
    """Capture lightweight HNC coherence and publish closed-loop 5W+H feedback receipt on ThoughtBus."""
    hnc_gamma: float | None = None
    try:
        from aureon.core.hnc_llm_gears import capture_organism

        org = capture_organism()
        for g in org.get("gears") or []:
            if isinstance(g, dict) and g.get("name") == "field":
                val = g.get("coherence_gamma")
                if isinstance(val, (int, float)):
                    hnc_gamma = float(val)
                break
    except Exception:
        pass

    receipt: Dict[str, Any] = {
        "schema": "aureon.hnc_5wh_feedback.v1",
        "five_wh": intent.to_dict(),
        "iterations": int(iterations),
        "repairs_triggered": list(repairs_triggered),
        "aligned": bool(audit.get("aligned")),
        "alignment_score": float(audit.get("alignment_score") or 0.0),
        "mismatch_reasons": list(audit.get("mismatch_reasons") or []),
        "hnc_gamma": hnc_gamma,
        "verdict": "ALIGNED_VERIFIED" if audit.get("aligned") else "NEEDS_REVIEW",
        "orders": 0,
        "observation_only": True,
    }
    try:
        from aureon.core.aureon_thought_bus import Thought, get_thought_bus

        get_thought_bus().publish(
            Thought(
                source="hnc_feedback_loop",
                topic="hnc.feedback.verified",
                payload=receipt,
            )
        )
    except Exception:
        pass
    return receipt


__all__ = [
    "FiveWHIntent",
    "THEME_BLUEPRINTS",
    "audit_output_against_5wh",
    "build_custom_theme_spec",
    "detect_game_theme",
    "emit_hnc_feedback_thought",
    "parse_5wh_intent",
]
