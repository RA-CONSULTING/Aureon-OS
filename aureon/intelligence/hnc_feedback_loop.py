#!/usr/bin/env python3
"""Unified HNC 5W+H Closed-Loop Cognitive Decomposition, Live-Organ Grounding & Feedback Spine.

Runs EVERY user prompt through a unified organism loop before and after execution:
  1. **Decompose (5W+H)**: WHO (speaker, protagonist, audience), WHAT (deliverable kind,
     subject, theme, required concepts), WHERE (setting & execution surface), WHEN
     (temporal context & atmosphere), WHY (user goal), and HOW ("how do I do/make this?"
     — selecting the exact Aureon organs, tools, skills, live knowledge streams,
     grammatical/dictionary systems, physics compute, and coding/narrative studios).
  2. **Ground (`gather_organism_brief_for_5wh`)**: Pulls concise real facts, definitions,
     sensory vocabulary, matching validated skills/tools, and domain constants from
     Aureon's live streaming knowledge stack, Dynamic Lexicon & Encyclopedia, 64-bit
     Godel-Prime Mycelia, and 7-Layer Unified Toolbox BEFORE creating the artifact.
  3. **Audit (`audit_output_against_5wh`)**: Monitors candidate outputs against the 5W+H
     contract — catching ready-deflections, cold bio-on-greeting dumps, wrong-theme game
     templates, telemetry leaks in fiction, missing code deliverables, Wikipedia hijacks,
     unverified code, and grammatical/slop defects.
  4. **Emit (`emit_hnc_feedback_thought`)**: Captures live HNC coherence (`Gamma`) and
     publishes a structured `hnc.feedback.verified` Thought onto `ThoughtBus`
     (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence, Tuple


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
    what_deliverable_kind: str = "natural_language"
    what_subject: str = ""
    what_compound_subject: str = ""
    what_theme: str = ""
    what_game_genre: str = ""
    what_required_concepts: List[str] = field(default_factory=list)
    where_setting: str = ""
    where_surface: str = "terminal"
    when_temporal: str = "timeless"
    when_atmosphere: str = ""
    why_goal: str = "direct_answer"
    how_organs: List[str] = field(default_factory=list)
    how_execution_plan: List[str] = field(default_factory=list)
    needs_live_knowledge: bool = False
    needs_lexicon_grammar: bool = False
    needs_physics_compute: bool = False
    needs_coding_engine: bool = False
    needs_creative_studio: bool = False
    needs_gui_window: bool = False
    wants_high_graphics: bool = False
    wants_multilevel: bool = False
    wants_staged_studio: bool = False
    wants_immediate_launch: bool = False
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
                "deliverable_kind": self.what_deliverable_kind,
                "subject": self.what_subject,
                "theme": self.what_theme,
                "required_concepts": list(self.what_required_concepts),
            },
            "where": {
                "setting": self.where_setting,
                "surface": self.where_surface,
            },
            "when": {
                "temporal": self.when_temporal,
                "atmosphere": self.when_atmosphere,
            },
            "why": self.why_goal,
            "how_organs": list(self.how_organs),
            "how_execution_plan": list(self.how_execution_plan),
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
        "setting": "high_seas",
        "sky_bg": "#0b1e38",
        "horizon_bg": "#154360",
        "ground_bg": "#0f2c4c",
        "accent": "#f59e0b",
        "player_color": "#92400e",
        "enemy_color": "#7f1d1d",
        "bullet_color": "#fbbf24",
        "spark_color": "#f97316",
        "hud_label": "PLUNDER",
        "life_glyph": "⚓ ",
        "game_over_title": "SHIP SUNK — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Fire Cannon · R: Restart · Esc: Quit",
        "match_keywords": ("pirate", "buccaneer", "corsair", "cannon", "galleon", "high seas", "ship battle"),
        "expected_terms": ("pirate", "cannon", "corsair"),
    },
    "zombie": {
        "key": "zombie",
        "title": "Zombie Outbreak — Last Stand",
        "class_name": "ZombieShooterGame",
        "slug": "zombie_shooter_game",
        "protagonist": "Survivor",
        "enemy_singular": "Zombie",
        "enemy_plural": "Zombies",
        "projectile": "Slug",
        "setting": "ruined_city",
        "sky_bg": "#0f1a12",
        "horizon_bg": "#1c2e1f",
        "ground_bg": "#27272a",
        "accent": "#84cc16",
        "player_color": "#38bdf8",
        "enemy_color": "#65a30d",
        "bullet_color": "#fef08a",
        "spark_color": "#a3e635",
        "hud_label": "SURVIVAL",
        "life_glyph": "✚ ",
        "game_over_title": "OVERRUN BY THE HORDE — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Fire · R: Restart · Esc: Quit",
        "match_keywords": ("zombie", "undead", "apocalypse", "horde", "infected"),
        "expected_terms": ("zombie", "survivor", "horde"),
    },
    "knight": {
        "key": "knight",
        "title": "Citadel Siege — Knight vs. Dragons",
        "class_name": "KnightShooterGame",
        "slug": "knight_shooter_game",
        "protagonist": "Knight",
        "enemy_singular": "Dragon",
        "enemy_plural": "Dragons",
        "projectile": "CrossbowBolt",
        "setting": "medieval_citadel",
        "sky_bg": "#1b1429",
        "horizon_bg": "#312e81",
        "ground_bg": "#44403c",
        "accent": "#eab308",
        "player_color": "#cbd5e1",
        "enemy_color": "#dc2626",
        "bullet_color": "#fde047",
        "spark_color": "#f97316",
        "hud_label": "HONOR",
        "life_glyph": "⚔ ",
        "game_over_title": "CITADEL BREACHED — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Fire Bolt · R: Restart · Esc: Quit",
        "match_keywords": ("knight", "medieval", "castle", "dragon", "archer", "crossbow", "citadel"),
        "expected_terms": ("knight", "dragon", "citadel"),
    },
    "tank": {
        "key": "tank",
        "title": "Armored Frontline — Tank Battle",
        "class_name": "TankShooterGame",
        "slug": "tank_shooter_game",
        "protagonist": "Tank Commander",
        "enemy_singular": "Enemy Tank",
        "enemy_plural": "Enemy Tanks",
        "projectile": "ArmorShell",
        "setting": "battlefield",
        "sky_bg": "#1c1917",
        "horizon_bg": "#44403c",
        "ground_bg": "#57534e",
        "accent": "#f59e0b",
        "player_color": "#4d7c0f",
        "enemy_color": "#991b1b",
        "bullet_color": "#fde047",
        "spark_color": "#fb923c",
        "hud_label": "SCORE",
        "life_glyph": "■ ",
        "game_over_title": "ARMOR DESTROYED — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Fire Shell · R: Restart · Esc: Quit",
        "match_keywords": ("tank", "armored", "artillery", "battlefield", "panzer"),
        "expected_terms": ("tank", "shell", "armored"),
    },
    "wizard": {
        "key": "wizard",
        "title": "Arcane Spire — Wizard Spell Duel",
        "class_name": "WizardShooterGame",
        "slug": "wizard_shooter_game",
        "protagonist": "Wizard",
        "enemy_singular": "Shadow Wraith",
        "enemy_plural": "Shadow Wraiths",
        "projectile": "ArcaneBolt",
        "setting": "arcane_spire",
        "sky_bg": "#130b2e",
        "horizon_bg": "#3b0764",
        "ground_bg": "#1e1b4b",
        "accent": "#c084fc",
        "player_color": "#818cf8",
        "enemy_color": "#e11d48",
        "bullet_color": "#67e8f9",
        "spark_color": "#e879f9",
        "hud_label": "MANA SCORE",
        "life_glyph": "✦ ",
        "game_over_title": "SPIRE SHATTERED — GAME OVER",
        "controls_hint": "WASD/Arrows · Space or Click: Cast Bolt · R: Restart · Esc: Quit",
        "match_keywords": ("wizard", "mage", "magic", "spell", "sorcerer", "witch", "arcane"),
        "expected_terms": ("wizard", "arcane", "spell"),
    },
    "ninja": {
        "key": "ninja",
        "title": "Shadow Dojo — Ninja Shuriken Defense",
        "class_name": "NinjaShooterGame",
        "slug": "ninja_shooter_game",
        "protagonist": "Ninja",
        "enemy_singular": "Ronin",
        "enemy_plural": "Ronin",
        "projectile": "Shuriken",
        "setting": "moonlit_dojo",
        "sky_bg": "#090d1a",
        "horizon_bg": "#1e293b",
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
    "robot": {
        "key": "robot",
        "title": "Cyber-Mech Arena — Robot Showdown",
        "class_name": "RobotShooterGame",
        "slug": "robot_shooter_game",
        "protagonist": "Battle Mech",
        "enemy_singular": "Rogue Drone",
        "enemy_plural": "Rogue Drones",
        "projectile": "PulseBeam",
        "setting": "neon_cyber_arena",
        "sky_bg": "#050816",
        "horizon_bg": "#0f172a",
        "ground_bg": "#111827",
        "accent": "#22d3ee",
        "player_color": "#38bdf8",
        "enemy_color": "#f43f5e",
        "bullet_color": "#67e8f9",
        "spark_color": "#f97316",
        "hud_label": "SCORE",
        "life_glyph": "◆ ",
        "game_over_title": "MECH CORE OVERLOAD — GAME OVER",
        "controls_hint": "WASD/Arrows · Mouse Aim + Click/Space: Fire · Shift: Dash · R: Restart · Esc: Quit",
        "match_keywords": (
            "robot",
            "robots",
            "mech",
            "mecha",
            "cyborg",
            "android",
            "drone",
            "cyberpunk",
            "cyber",
            "automaton",
            "terminator",
        ),
        "expected_terms": ("robot", "mech", "drone", "cyber"),
    },
    "spiderman": {
        "key": "spiderman",
        "title": "Web-Slinger Rooftop Rampage",
        "class_name": "SpiderHeroFightingGame",
        "slug": "spiderman_fighting_3d",
        "protagonist": "Web-Slinger Hero",
        "enemy_singular": "Syndicate Thug",
        "enemy_plural": "City Villains",
        "projectile": "WebLine",
        "setting": "manhattan_rooftops",
        "sky_bg": "#0b1126",
        "horizon_bg": "#312e81",
        "ground_bg": "#1e293b",
        "accent": "#ef4444",
        "player_color": "#dc2626",
        "enemy_color": "#22c55e",
        "bullet_color": "#f8fafc",
        "spark_color": "#38bdf8",
        "hud_label": "COMBO",
        "life_glyph": "🕷 ",
        "game_over_title": "KNOCKED OUT — CITY FALLEN",
        "controls_hint": "A/D: Move · Space: Jump/Wall-Kick · E: Web-Swing · J: Punch Combo · K: Heavy Kick · L: Web-Zip Strike · Shift: Spider-Sense Dodge",
        "match_keywords": ("spiderman", "spider-man", "spider man", "spidey", "web slinger", "web-slinger", "webslinger"),
        "expected_terms": ("spider", "web", "combo", "rooftop"),
    },
    "robot_dog": {
        "key": "robot_dog",
        "title": "Cyber K9 — Autonomous Mech-Hound Assault",
        "class_name": "RobotDogShooterGame",
        "slug": "robot_dog_shooter_3d",
        "protagonist": "Cyber K9 Mech-Hound",
        "enemy_singular": "Rogue Drone",
        "enemy_plural": "Security Drones",
        "projectile": "SonicPlasmaBolt",
        "setting": "cyber_kennel_foundry",
        "sky_bg": "#040814",
        "horizon_bg": "#0f2942",
        "ground_bg": "#111827",
        "accent": "#22d3ee",
        "player_color": "#38bdf8",
        "enemy_color": "#f43f5e",
        "bullet_color": "#67e8f9",
        "spark_color": "#fb923c",
        "hud_label": "SCORE",
        "life_glyph": "◆ ",
        "game_over_title": "K9 CHASSIS OFFLINE — GAME OVER",
        "controls_hint": "WASD/Arrows: Strafe/Run · Mouse Aim + Click/Space: Twin Ear-Turrets · E: Sonic Bark Shockwave · Shift: Pounce Dash · R: Restart",
        "match_keywords": ("robot dog", "robo dog", "robodog", "cyber dog", "mech dog", "cyber hound", "mech hound", "robotic dog"),
        "expected_terms": ("robot dog", "k9", "hound", "bark"),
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
        "a", "an", "the", "simple", "basic", "fun", "cool", "nice", "good", "small", "mini",
        "quick", "playable", "interactive", "python", "2d", "3d", "ascii", "gui", "desktop",
        "window", "new", "arcade", "video", "shooter", "shoter", "shotter", "shootr", "shooting",
        "fighting", "fight", "fighter", "brawler", "combat", "battle", "beat", "multi", "level",
        "levels", "multilevel", "stage", "stages", "top", "best", "high", "quality", "graphics",
        "like", "style", "themed", "platformer", "jumping", "jumper", "runner", "racing", "pong",
        "breakout", "arkanoid", "tetris", "chess", "puzzle", "game", "me", "we", "us",
        "my", "that", "for", "with", "in", "to", "can", "play", "build", "make", "code", "create",
        "write", "simulate", "simulation", "simulator", "app", "application", "program", "script",
        "working", "real", "live", "full", "complete", "short", "story", "tale", "poem", "about",
        "of", "on", "during", "using", "from", "into", "over", "under", "through", "and", "or",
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
        "how", "what", "whats", "who", "where", "when", "why", "and", "are", "you", "today",
        "here", "aureon", "a", "an", "the", "not", "very", "so", "good", "fine", "great",
        "back", "ready", "online", "working", "testing", "trying", "looking", "building",
        "making", "going", "just",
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
_CREATIVE_WRITE_RE = re.compile(
    r"\b(?:write|tell|author|compose|draft|create|narrate)\b[^.?!]{0,55}"
    r"\b(?:story|short\s+story|tale|fable|book|chapter|novel|screenplay|scene|poem|sonnet|haiku|essay|prose|narrative|monologue)\b",
    re.I,
)
_HYBRID_EXPLAIN_RE = re.compile(
    r"\b(?:explain|describe|what\s+is|how\s+does|teach\s+me)\b",
    re.I,
)
_CODE_SIGNAL_RE = re.compile(
    r"\b(?:code|python|script|function|class|program|implement|simulate|simulation|simulator)\b",
    re.I,
)
_SIMULATION_BUILD_RE = re.compile(
    r"\b(?:code|program|build|make|create|write|develop|design|simulate|model|visualize|animate)\b[^.?!]{0,85}"
    r"\b(?:solar\s+system|planetary\s+system|orbits?|orbital\s+sim\w*|planets?|pendulum|double\s+pendulum|"
    r"bouncing\s+balls?|physics\s+(?:sim\w*|sandbox|engine)|gravity\s+(?:sim\w*|sandbox)|n[- ]?body|"
    r"game\s+of\s+life|conway(?:'?s)?|cellular\s+automaton|mandelbrot|fractal|particle\s+(?:sim\w*|system|sandbox)|"
    r"wave\s+(?:sim\w*|interference)|ecosystem|boids|flocking|bell\s+state|simulation|simulator|visualizer)\b",
    re.I,
)
_APP_BUILD_RE = re.compile(
    r"\b(?:code|program|build|make|create|write|develop|design)\b[^.?!]{0,75}"
    r"\b(?:calculator(?:\s+app)?|stopwatch|timer|countdown|analog(?:ue)?\s+clock|digital\s+clock|clock\s+app|"
    r"todo(?:\s+app)?|to-do(?:\s+app)?|drawing\s+app|paint\s+app|sketchpad|unit\s+converter\s+app|pomodoro|desktop\s+app)\b",
    re.I,
)
_GAME_BUILD_RE = re.compile(
    r"\b(?:build|make|create|write|code|develop|design|generate|give\s+me)\b[^.?!]{0,95}"
    r"\b(?:game|shooter|shoter|shotter|shootr|arcade|snake|tic[- ]?tac[- ]?toe|pong|breakout|brick\s*breaker|arkanoid|"
    r"racing|car\s+game|driving\s+game|platformer|jumping\s+game|jumper\s+game|runner\s+game|side[- ]?scroller|jump\s+game|"
    r"fighting\s+game|brawler|beat[- ]?em[- ]?up|martial\s+arts|superhero|spiderman|web[- ]?slinger|"
    r"tower\s+defen[cs]e|castle\s+siege|submarine|stealth\s+(?:game|hacking|infiltration)|hacking\s+game)\b",
    re.I,
)
_HIGH_GRAPHICS_RE = re.compile(
    r"\b(?:unreal(?:\s+engine\s*\d*)?|ue5|3d|full\s+graphics|high[- ]?(?:end|quality)?\s+graphics|"
    r"top\s+(?:quality\s+)?graphics|hd\s+graphics|best\s+graphics|cinematic\s+graphics|modern\s+graphics|"
    r"awesome\s+graphics|great\s+graphics|realistic\s+graphics|advanced\s+graphics|next[- ]?gen\s+graphics|"
    r"rtx|ray[- ]?trac\w*|webgl|shaders?|3d\s+graphics|quality\s+graphics)\b",
    re.I,
)
_MULTILEVEL_RE = re.compile(
    r"\b(?:multi[- ]?level|multilevel|multiple\s+levels?|multi[- ]?stage|with\s+levels|campaign|boss\s+fights?|"
    r"progressive\s+levels?|big\s+(?:game|system)|large\s+(?:game|system)|full[- ]?scale|to\s+scale|"
    r"in\s+stages|swarm\s+(?:build|built|game)|complex\s+layers)\b",
    re.I,
)
_FIGHTING_GAME_RE = re.compile(
    r"\b(?:fighting\s+game|fight\s+game|brawler|beat[- ]?em[- ]?up|street\s+fighter|martial\s+arts|karate|kung\s+fu|boxing\s+game|superhero\s+fight|spiderman|web[- ]?swing)\b",
    re.I,
)
_IMMEDIATE_LAUNCH_RE = re.compile(
    r"\b(?:and\s+)?(?:open|launch|run|start|pop\s+open|show)\s+(?:it(?:\s+up)?|that|the\s+(?:game|app|sim\w*))?"
    r"(?:\s+up)?\s*(?:in\s+(?:(?:a|an)\s+)?(?:new\s+)?window|live|now|on\s+(?:my\s+)?desktop)\b",
    re.I,
)
_CREATION_VERB_GUARD_RE = re.compile(
    r"\b(?:make|build|create|code|program|write|develop|design|generate|craft)\s+"
    r"(?:(?:me|us|we)\s+(?!(?:it|this|that)\b)|(?:a|an|some|another|a\s+new|the\s+new|new)\s+)"
    r"(?!(?:pytest|unit\s+tests?|test\s+cases?)\b)[a-z0-9]",
    re.I,
)
_OPEN_CODE_ME_RE = re.compile(
    r"^\s*(?:please\s+|can\s+you\s+|could\s+you\s+|i\s+want\s+you\s+to\s+)?"
    r"(?:code|program)\s+(?:me\s+|us\s+)?(?:a\s+|an\s+|the\s+)?([A-Za-z0-9][^.?!]{2,110})",
    re.I,
)
_LAUNCH_WINDOW_RE = re.compile(
    r"\b(?:run|launch|open|start|play|execute|pop\s+open)\b[^.?!]{0,40}\b(?:it|that|this|game|sim\w*|app|code|script|program|window|solar\s+system|calculator)\b"
    r"|\bin\s+a\s+(?:new\s+)?window\b",
    re.I,
)
_LEXICAL_QUERY_RE = re.compile(
    r"\b(?:define|definition\s+of|etymology|synonyms?\s+(?:for|of)|antonyms?\s+(?:for|of)|"
    r"rhymes?\s+with|spell|spelling\s+of|meaning\s+of|grammar|difference\s+between)\b",
    re.I,
)
_READY_DEFLECTION_RE = re.compile(
    r"(?:local\s+aureon\s+7b\s+and\s+all\s+harness\s+tools\s+are\s+online|"
    r"i'?m\s+online\s+and\s+ready(?:\s+whenever\s+you\s+are)?\.?\s*what\s+can\s+i\s+(?:do\s+for|help)\s+you|"
    r"what\s+can\s+i\s+help\s+you\s+with\s*\?\s*$)",
    re.I,
)
_UNSOLICITED_STORY_TELEMETRY_RE = re.compile(
    r"(?:coherence\s+gamma\s+anchored|lambda\s+steady\s+at|thirty-two\s+notched\s+wavepacket|"
    r"thirty-six\s+carrier\s+slots|prime-indexed\s+memory\s+graph|aureon'?s\s+console\s+kept\s+quiet\s+time)",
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
    """Extract the exact user-requested game theme blueprint from natural language (typo-tolerant)."""
    try:
        from aureon.intelligence.human_essentials import normalize_human_typos

        norm_p = normalize_human_typos(prompt or "")
    except Exception:
        norm_p = prompt or ""
    low = norm_p.lower()
    # Check multi-word compound themes FIRST (e.g. "robot dog" BEFORE "robot", "spiderman" BEFORE generic!)
    for priority_key in ("robot_dog", "spiderman"):
        bp_p = THEME_BLUEPRINTS.get(priority_key)
        if bp_p and any(kw in low for kw in bp_p["match_keywords"]):
            return dict(bp_p)
    # Check "like <hero>" (e.g. "fighting game like spiderman", "game like batman")
    m_like = re.search(r"\blike\s+([a-z][a-z0-9_-]{2,20})\b", low)
    if m_like and m_like.group(1) not in _GENERIC_THEME_STOP:
        cand_like = m_like.group(1)
        for key, bp in THEME_BLUEPRINTS.items():
            if key == cand_like or any(kw == cand_like for kw in bp["match_keywords"]):
                return dict(bp)
        return build_custom_theme_spec(cand_like)
    # Check compound "<adj> <animal/entity> <genre>" (e.g. "cyber wolf shooter", "mech dragon fighting")
    m_comp = re.search(
        r"\b(robot|cyber|mech|neon|laser|shadow|fire|ice|steel|iron|space|mutant|turbo)\s+([a-z]{3,14})\s+"
        r"(?:shooter|fighting|brawler|platformer|jumping|racing|game)\b",
        low,
    )
    if m_comp and m_comp.group(2) not in _GENERIC_THEME_STOP:
        comp_slug = f"{m_comp.group(1)}_{m_comp.group(2)}"
        comp_title = f"{m_comp.group(1).capitalize()} {m_comp.group(2).capitalize()}"
        spec_c = build_custom_theme_spec(comp_slug)
        spec_c["key"] = comp_slug
        spec_c["title"] = f"{comp_title} — Cybernetic Showdown"
        spec_c["protagonist"] = comp_title
        spec_c["expected_terms"] = (m_comp.group(1), m_comp.group(2))
        return spec_c
    for key, bp in THEME_BLUEPRINTS.items():
        if key in ("space", "robot_dog", "spiderman"):
            continue
        if any(kw in low for kw in bp["match_keywords"]):
            return dict(bp)
    if any(kw in low for kw in THEME_BLUEPRINTS["space"]["match_keywords"]):
        return dict(THEME_BLUEPRINTS["space"])
    m_dyn = re.search(
        r"\b([a-z]{3,18})\s+(?:shooter|shoter|shotter|shooting|jumping|jumper|platformer|runner|racing|battle|combat|defender|survival|arcade)\s*(?:game)?\b",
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


def _extract_content_concepts(text: str, limit: int = 6) -> List[str]:
    words = re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", text or "")
    out: List[str] = []
    for w in words:
        wl = w.lower()
        if wl in _GENERIC_THEME_STOP or wl in _SELF_INTRO_STOP or wl in {"please", "could", "would", "want", "need", "give", "show"}:
            continue
        if wl not in out:
            out.append(wl)
        if len(out) >= limit:
            break
    return out


def _extract_story_5wh(raw: str) -> Tuple[str, str, str, str, str, List[str]]:
    """Extract (format, subject, protagonist, setting, atmosphere, required_concepts) for creative writing."""
    low = (raw or "").lower()
    if "screenplay" in low or "scene" in low:
        fmt = "screenplay_scene"
    elif "book" in low or "chapter" in low or "novel" in low:
        fmt = "book_chapter"
    elif "essay" in low or "about yourself" in low:
        fmt = "living_self_essay"
    elif "poem" in low or "sonnet" in low or "haiku" in low:
        fmt = "poem"
    else:
        fmt = "short_story"

    m_about = re.search(
        r"\b(?:about|featuring|set\s+in|titled|called|of)\s+(.+?)\s*$",
        raw.strip(" .?!"),
        re.I,
    )
    subject = m_about.group(1).strip(" .?!\"'") if m_about else ""

    setting = ""
    m_in = re.search(r"\b(?:in|at|on|across|aboard)\s+([A-Za-z][A-Za-z'\-]+(?:\s+[A-Za-z][A-Za-z'\-]+){0,2})", subject or raw, re.I)
    if m_in:
        cand_loc = re.sub(r"\b(?:during|while|with|who|that|where|after|before)\b.*$", "", m_in.group(1), flags=re.I).strip(" ,.")
        if cand_loc and cand_loc.lower() not in _GENERIC_THEME_STOP:
            setting = cand_loc

    atmosphere = ""
    m_when = re.search(r"\b(during\s+[^,.;!?]{3,36}|at\s+(?:dawn|dusk|midnight|night|sunset)|in\s+(?:winter|autumn|1\d{3}|20\d{2}))", raw, re.I)
    if m_when:
        atmosphere = m_when.group(1).strip()

    protagonist = ""
    if subject:
        lead = re.split(r"\b(?:in|at|on|during|while|who|under|across|aboard)\b", subject, maxsplit=1, flags=re.I)[0].strip(" ,.")
        lead = re.sub(r"^(?:a|an|the)\s+", "", lead, flags=re.I).strip()
        if lead and len(lead.split()) <= 5:
            protagonist = lead

    concepts = _extract_content_concepts(subject, limit=6) if subject else []
    return fmt, subject, protagonist, setting, atmosphere, concepts


def _detect_simulation_kind(raw: str) -> Tuple[str, str, List[str]]:
    """Classify interactive simulation type -> (sim_key, class_name, required_concepts)."""
    low = (raw or "").lower()
    if any(k in low for k in ("solar system", "planetary system", "planets", "orbital sim")):
        return "solar_system", "SolarSystemSimulation", ["sun", "earth", "mars", "orbit"]
    if "pendulum" in low:
        return "pendulum", "PendulumSimulation", ["pendulum", "gravity", "angle"]
    if any(k in low for k in ("bouncing ball", "physics sandbox", "gravity sim", "gravity sandbox", "particle")):
        return "physics_sandbox", "PhysicsSandboxSimulation", ["gravity", "velocity", "bounce"]
    if any(k in low for k in ("game of life", "conway", "cellular automaton")):
        return "game_of_life", "GameOfLifeSimulation", ["grid", "cell", "generation"]
    if any(k in low for k in ("bell state", "quantum", "qubit")):
        return "quantum_bell_state", "BellStateSimulation", ["quantum", "bell", "state"]
    if any(k in low for k in ("fractal", "mandelbrot")):
        return "fractal", "MandelbrotVisualizer", ["mandelbrot", "fractal", "complex"]
    if any(k in low for k in ("wave", "interference")):
        return "wave_interference", "WaveSimulation", ["wave", "amplitude", "frequency"]
    concepts = _extract_content_concepts(raw, limit=5)
    slug = concepts[0] if concepts else "interactive"
    return slug, f"{slug.capitalize()}Simulation", concepts or ["simulation"]


def parse_5wh_intent(prompt: str, history: Sequence[Dict[str, str]] | None = None) -> FiveWHIntent:
    """Decompose ANY user prompt + prior turns into structured WHO / WHAT / WHERE / WHEN / WHY / HOW."""
    raw_orig = str(prompt or "").strip()
    try:
        from aureon.intelligence.human_essentials import normalize_human_typos

        raw = normalize_human_typos(raw_orig)
    except Exception:
        raw = raw_orig
    low = raw.lower()
    _ = history

    intent = FiveWHIntent(raw_prompt=raw_orig)
    intent.wants_high_graphics = bool(_HIGH_GRAPHICS_RE.search(raw))
    intent.wants_multilevel = bool(_MULTILEVEL_RE.search(raw))
    intent.wants_immediate_launch = bool(_IMMEDIATE_LAUNCH_RE.search(raw))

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

    # ── WHERE (surface baseline) ─────────────────────────────────────────────
    if re.search(r"\bin\s+a\s+(?:new\s+)?window\b|\bdesktop\s+window\b|\bplayable\b|\binteractive\b|\bgui\b", low):
        intent.where_surface = "gui_window"
    elif re.search(r"\b(?:aureon|scripts|tests)/[A-Za-z0-9_./-]+\.py\b|\bcodebase\b|\brepo\b", low):
        intent.where_surface = "repo_file"

    # ── WHAT / WHY / HOW ─────────────────────────────────────────────────────
    # 1. Personal greeting & self-intro check-in
    if (
        has_greet_lead
        and (asks_how_are_you or speaker_name)
        and not _GAME_BUILD_RE.search(raw)
        and not _SIMULATION_BUILD_RE.search(raw)
        and not _APP_BUILD_RE.search(raw)
        and not _CREATIVE_WRITE_RE.search(raw)
        and not _OPEN_CODE_ME_RE.match(raw)
        and not is_bio_ask
    ):
        intent.what_intent_kind = "personal_greeting_checkin"
        intent.what_deliverable_kind = "natural_language"
        intent.why_goal = "warm_personal_greeting_and_status"
        intent.how_organs = ["hnc_field", "self_governance", "session_profile_memory", "aureon_7b"]
        intent.how_execution_plan = [
            "Recognize speaker identity and retain in session memory",
            "Answer personal check-in directly with live HNC readiness",
            "Suppress third-person biography boilerplate",
        ]
        if speaker_name:
            intent.what_required_concepts = [speaker_name.split()[0].lower()]
        return intent

    # 2. Third-person biography query
    if intent.who_is_third_person_bio_query:
        intent.what_intent_kind = "biography_query"
        intent.what_deliverable_kind = "natural_language"
        intent.what_subject = raw
        intent.why_goal = "grounded_creator_biography"
        intent.how_organs = ["self_governance", "sovereign_identity"]
        intent.how_execution_plan = ["Return verified creator biography with ORCID and company identifiers"]
        return intent

    # 3. Launch / run existing artifact in a new window (NEVER hijack a brand-new creation request!)
    if (
        _LAUNCH_WINDOW_RE.search(raw)
        and not _CREATION_VERB_GUARD_RE.search(raw)
        and not re.search(r"\b(?:how\s+do\s+i|how\s+to|what\s+is)\b", low)
    ):
        intent.what_intent_kind = "launch_or_run_code"
        intent.what_deliverable_kind = "window_launch"
        intent.where_surface = "gui_window"
        intent.why_goal = "execute_verified_artifact"
        intent.needs_gui_window = True
        intent.how_organs = ["self_governance", "code_security_auditor", "window_launcher"]
        intent.how_execution_plan = [
            "Extract latest verified Python artifact from 32K session context",
            "Pass Stage-0 AST security audit and materialize under state/apps/",
            "Launch interactive desktop window via governed launcher",
        ]
        return intent

    # 4. Creative storytelling, poems, screenplays, chapters
    if _CREATIVE_WRITE_RE.search(raw) and not re.search(r"\b(?:python|code|function|class|script|algorithm)\b", low):
        fmt, subj, protag, setting, atmo, concepts = _extract_story_5wh(raw)
        intent.what_intent_kind = "creative_writing"
        intent.what_deliverable_kind = "creative_narrative"
        intent.what_theme = fmt
        intent.what_subject = subj or "an original story"
        intent.who_protagonist = protag
        intent.where_setting = setting
        intent.where_surface = "story_artifact"
        intent.when_atmosphere = atmo
        intent.what_required_concepts = concepts
        intent.why_goal = "original_creative_narrative"
        intent.needs_live_knowledge = bool(subj)
        intent.needs_lexicon_grammar = True
        intent.needs_creative_studio = True
        intent.how_organs = [
            "hnc_field",
            "self_governance",
            "universal_open_source_hub",
            "dynamic_lexicon_encyclopedia",
            "aureon_7b_narrative_writer",
            "aureon_anti_slop_gate",
            "neural_audio_tts",
        ]
        intent.how_execution_plan = [
            f"Decompose 5W+H story elements (format={fmt}, who={protag or 'protagonist'}, where={setting or 'scene'})",
            "Ground setting & vocabulary via live streaming knowledge and dynamic lexicon",
            "Author original narrative cleanly without unsolicited telemetry leakage",
            "Audit prose through anti-slop, grammar, and 5-gate acoustic-prosodic verifier",
        ]
        return intent

    # 5. Hybrid explain + code request (e.g. "explain quantum entanglement and give me python code to simulate a bell state")
    if _HYBRID_EXPLAIN_RE.search(raw) and _CODE_SIGNAL_RE.search(raw) and re.search(r"\band\b", low):
        sim_key, _sim_cls, sim_concepts = _detect_simulation_kind(raw)
        concepts = list(dict.fromkeys([*_extract_content_concepts(raw, limit=5), *sim_concepts]))[:6]
        intent.what_intent_kind = "hybrid_explain_and_code"
        intent.what_deliverable_kind = "hybrid_explanation_and_code"
        intent.what_theme = sim_key
        intent.what_subject = raw
        intent.what_required_concepts = concepts
        intent.why_goal = "grounded_explanation_and_verified_code"
        intent.needs_live_knowledge = True
        intent.needs_lexicon_grammar = True
        intent.needs_coding_engine = True
        intent.how_organs = [
            "hnc_field",
            "self_governance",
            "universal_open_source_hub",
            "dynamic_lexicon_encyclopedia",
            "coding_workforce",
            "code_security_auditor",
            "isolated_test_pilot",
        ]
        intent.how_execution_plan = [
            "Pull live verified explanation from knowledge hub and dynamic lexicon",
            "Synthesize matching Python implementation via coding organism",
            "Verify code in Stage-0 AST security auditor and isolated Test Pilot",
            "Fuse clear explanation + verified executable code into one coherent response",
        ]
        return intent

    # 5a. Multi-Layer Interactive Swarm Website Build (startup, ecommerce, portfolio, hospitality, custom website)
    try:
        from aureon.intelligence.website_swarm_builder import (
            detect_website_archetype,
            is_website_prompt,
        )

        is_web = is_website_prompt(raw) and not re.search(
            r"\b(?:crm|kanban|erp|inventory\s+management|saas\s+(?:app|dashboard|platform))\b",
            low,
        )
    except Exception:
        is_web = False
    if is_web:
        w_spec = detect_website_archetype(raw)
        intent.what_intent_kind = "build_website"
        intent.what_deliverable_kind = "multi_layer_website"
        intent.what_theme = str(w_spec["key"])
        intent.what_subject = str(w_spec["title"])
        intent.where_surface = "local_web_app_and_api"
        intent.what_required_concepts = [str(w_spec["key"]), "html", "css", "sqlite"]
        intent.why_goal = "production_runnable_multi_layer_website"
        intent.needs_live_knowledge = True
        intent.needs_coding_engine = True
        intent.needs_gui_window = True
        intent.wants_staged_studio = True
        intent.how_organs = [
            "hnc_field",
            "self_governance",
            "swarm_system_builder",
            "website_swarm_builder",
            "build_scale_telemetry",
            "creation_novelty_guard",
            "code_security_auditor",
            "live_backtest_runner",
        ]
        intent.how_execution_plan = [
            f"Decompose 5W+H schematic & archetype (`{w_spec['key']}`) for `{w_spec['title']}`",
            "Dispatch 6 Specialist Swarm Builder Drones across 3 staged parallel waves (L1–L6)",
            "Verify every cross-layer HTML/JS/API puzzle seam, Stage-0 AST, 7 ES modules & 8/8 HTTP restart back-test",
            "Compute exact on-disk Build-Scale, Code Types & Complex Layer Stack telemetry (`scale_manifest.json`)",
        ]
        return intent

    # 5b. Multi-stack Full-Stack / SaaS Application Build (CRM, Inventory, Kanban, Billing, Python+Rust+Vite)
    try:
        from aureon.intelligence.fullstack_schematic import (
            detect_fullstack_vertical,
            is_fullstack_app_prompt,
        )

        is_fs = is_fullstack_app_prompt(raw)
    except Exception:
        is_fs = False
    if is_fs:
        v_spec = detect_fullstack_vertical(raw)
        intent.what_intent_kind = "build_fullstack_app"
        intent.what_deliverable_kind = "fullstack_saas_application"
        intent.what_theme = str(v_spec["key"])
        intent.what_subject = str(v_spec["title"])
        intent.where_surface = "local_web_app_and_api"
        intent.what_required_concepts = [str(v_spec["key"]), "sqlite", "backend", "frontend"]
        intent.why_goal = "production_runnable_local_saas_app"
        intent.needs_live_knowledge = True
        intent.needs_lexicon_grammar = True
        intent.needs_coding_engine = True
        intent.needs_gui_window = True
        intent.how_organs = [
            "hnc_field",
            "self_governance",
            "toolchain_probe",
            "dynamic_lexicon_encyclopedia",
            "universal_open_source_hub",
            "borg_replicator",
            "fullstack_architect",
            "code_security_auditor",
            "live_backtest_runner",
            "godel_prime_mycelia",
        ]
        intent.how_execution_plan = [
            "Probe local toolchains (Python, SQLite, Node/Vite, Rust/Cargo) and self-audit knowledge gaps",
            "Assimilate domain patterns via Layer 01 / Lexicon / Borg -> 64-bit Godel-Prime Mycelia",
            f"Materialize multi-file `{v_spec['slug']}` backend (SQLite WAL + REST), Vite-ready SPA UI, and optional Rust crate",
            "Run Stage-0 AST audit, JS syntax check, live HTTP CRUD + restart persistence back-test",
        ]
        return intent

    # 6. Interactive physics / astronomy / math / visual simulation (e.g. "code me a solar system")
    if _SIMULATION_BUILD_RE.search(raw):
        sim_key, sim_cls, sim_concepts = _detect_simulation_kind(raw)
        intent.what_intent_kind = "build_interactive_simulation"
        intent.what_deliverable_kind = "interactive_simulation"
        intent.what_theme = sim_key
        intent.what_subject = sim_key.replace("_", " ")
        intent.where_setting = sim_key
        intent.where_surface = "gui_window"
        intent.what_required_concepts = sim_concepts
        intent.why_goal = "verified_interactive_simulation"
        intent.needs_live_knowledge = True
        intent.needs_physics_compute = True
        intent.needs_coding_engine = True
        intent.needs_gui_window = True
        intent.theme_spec = {"key": sim_key, "class_name": sim_cls, "expected_terms": tuple(sim_concepts)}
        intent.how_organs = [
            "hnc_field",
            "self_governance",
            "universal_open_source_hub",
            "sovereign_physics_compute",
            "coding_workforce",
            "code_security_auditor",
            "isolated_test_pilot",
            "window_launcher",
        ]
        intent.how_execution_plan = [
            f"Ground real physical parameters for `{intent.what_subject}` from live knowledge & physics constants",
            f"Synthesize headless model + 60 FPS interactive tkinter GUI (`{sim_cls}`)",
            "Verify physics invariants and safety via Stage-0 AST + isolated Test Pilot",
            "Return launchable artifact ready for `/play` or new desktop window",
        ]
        return intent

    # 7. Playable arcade / themed game
    if _GAME_BUILD_RE.search(raw):
        intent.what_intent_kind = "build_playable_game"
        intent.what_deliverable_kind = "playable_game"
        intent.why_goal = "playable_interactive_experience"
        intent.where_surface = "gui_window"
        intent.needs_coding_engine = True
        intent.needs_gui_window = True
        if "snake" in low and "snake_case" not in low:
            intent.what_game_genre = "snake"
            intent.what_theme = "snake"
            intent.what_subject = "snake arcade game"
            intent.where_setting = "arcade_grid"
            intent.who_protagonist = "Snake"
            intent.what_required_concepts = ["snake"]
        elif any(k in low for k in ("tic tac toe", "tic-tac-toe", "tictactoe")):
            intent.what_game_genre = "tic_tac_toe"
            intent.what_theme = "tic_tac_toe"
            intent.what_subject = "tic tac toe"
            intent.where_setting = "board_3x3"
            intent.who_protagonist = "Player X"
            intent.who_antagonists = "Minimax AI"
            intent.what_required_concepts = ["tic", "minimax"]
        elif any(k in low for k in ("pong", "table tennis", "paddle ball")):
            intent.what_game_genre = "pong"
            intent.what_theme = "pong"
            intent.what_subject = "pong arcade game"
            intent.where_setting = "arcade_court"
            intent.who_protagonist = "Player Paddle"
            intent.who_antagonists = "AI Paddle"
            intent.what_required_concepts = ["pong", "paddle", "ball"]
            intent.theme_spec = {"key": "pong", "class_name": "PongGame", "title": "Pong Arcade Showdown", "expected_terms": ("pong", "paddle", "ball")}
        elif any(k in low for k in ("breakout", "brick breaker", "brick-breaker", "arkanoid")):
            intent.what_game_genre = "breakout"
            intent.what_theme = "breakout"
            intent.what_subject = "breakout brick breaker"
            intent.where_setting = "brick_wall"
            intent.who_protagonist = "Paddle"
            intent.who_antagonists = "Bricks"
            intent.what_required_concepts = ["breakout", "brick", "paddle"]
            intent.theme_spec = {"key": "breakout", "class_name": "BreakoutGame", "title": "Breakout Brick-Breaker", "expected_terms": ("breakout", "brick", "paddle")}
        elif any(k in low for k in ("racing", "race car", "car game", "driving game", "f1", "grand prix")):
            bp_r = detect_game_theme(raw)
            intent.what_game_genre = "racing"
            intent.what_theme = str(bp_r["key"]) if bp_r["key"] != "space" else "racing"
            intent.what_subject = f"{intent.what_theme.capitalize()} Racing Game" if intent.what_theme != "racing" else "Turbo Highway Racing"
            intent.where_setting = str(bp_r.get("setting") or "highway_circuit")
            intent.who_protagonist = "Race Car"
            intent.who_antagonists = "Rival Traffic"
            intent.what_required_concepts = ["racing", "car", "lane"]
            intent.theme_spec = {**bp_r, "key": intent.what_theme, "genre": "racing", "class_name": "RacingGame", "title": intent.what_subject, "expected_terms": ("racing", "car", "lane")}
        elif re.search(r"\b(?:submarine|deep[- ]?sea|underwater|kraken|sonar|abyss)\b", low):
            intent.what_game_genre = "submarine_exploration"
            intent.what_theme = "submarine_abyss"
            intent.what_subject = "Abyssal Nautilus — Deep-Sea Sonar & Kraken Expedition"
            intent.where_setting = "deep_ocean_trench"
            intent.who_protagonist = "Nautilus Explorer Sub"
            intent.who_antagonists = "Abyssal Kraken & Trench Predators"
            intent.what_required_concepts = ["submarine", "sonar", "oxygen"]
            intent.wants_staged_studio = True
            intent.theme_spec = {"key": "submarine_abyss", "genre": "submarine_exploration", "title": intent.what_subject, "expected_terms": ("submarine", "sonar", "oxygen", "abyss")}
        elif re.search(r"\b(?:tower\s+defen[cs]e|castle\s+siege|catapults?|archer\s+towers?|defend\s+the\s+castle|base\s+defen[cs]e)\b", low):
            intent.what_game_genre = "tower_defense"
            intent.what_theme = "castle_siege" if ("castle" in low or "medieval" in low) else "fortress_td"
            intent.what_subject = "Iron Battlements — Medieval Castle Siege Tower Defense"
            intent.where_setting = "fortress_siege_lane"
            intent.who_protagonist = "Citadel Commander"
            intent.who_antagonists = "Siege Waves & Colossus Boss"
            intent.what_required_concepts = ["tower", "gold", "siege"]
            intent.wants_staged_studio = True
            intent.theme_spec = {"key": intent.what_theme, "genre": "tower_defense", "title": intent.what_subject, "expected_terms": ("tower", "siege", "gold", "castle")}
        elif re.search(r"\b(?:stealth|hacking\s+game|infiltration|security\s+cameras?|vision\s+cones?|laser\s+tripwires?|terminal\s+hacking|heist)\b", low):
            intent.what_game_genre = "stealth_hacking"
            intent.what_theme = "cyber_stealth"
            intent.what_subject = "Neon Ghost — Cyberpunk Stealth & Terminal Hacking Ops"
            intent.where_setting = "high_security_facility"
            intent.who_protagonist = "Ghost Infiltrator"
            intent.who_antagonists = "Security Cameras & Laser Grid"
            intent.what_required_concepts = ["stealth", "camera", "hack"]
            intent.wants_staged_studio = True
            intent.theme_spec = {"key": "cyber_stealth", "genre": "stealth_hacking", "title": intent.what_subject, "expected_terms": ("stealth", "hack", "camera", "cloak")}
        elif _FIGHTING_GAME_RE.search(raw) and not any(
            k in low for k in ("platformer", "jumping game", "jumper game", "side scroller", "side-scroller")
        ):
            bp_f = detect_game_theme(raw)
            t_key = str(bp_f["key"]) if bp_f["key"] != "space" else "street_fighter"
            title_f = str(bp_f.get("title") or f"{t_key.replace('_', ' ').title()} Rooftop Brawler")
            intent.what_game_genre = "fighting"
            intent.what_theme = t_key
            intent.what_compound_subject = t_key.replace("_", " ")
            intent.what_subject = title_f
            intent.where_setting = str(bp_f.get("setting") or "city_rooftops")
            intent.who_protagonist = str(bp_f.get("protagonist") or "Acrobatic Fighter")
            intent.who_antagonists = str(bp_f.get("enemy_plural") or "Syndicate Villains & Bosses")
            exp_f = tuple(dict.fromkeys([*tuple(bp_f.get("expected_terms") or (t_key,)), "combo", "fighting"]))
            intent.what_required_concepts = list(exp_f)
            intent.wants_staged_studio = True
            intent.theme_spec = {**bp_f, "key": t_key, "genre": "fighting", "title": title_f, "expected_terms": exp_f}
        elif any(k in low for k in ("platformer", "jumping game", "jumper game", "jump game", "jump and run", "mario", "runner game", "side scroller", "side-scroller")):
            bp_p = detect_game_theme(raw)
            t_key = str(bp_p["key"]) if bp_p["key"] != "space" else "platformer"
            t_cap = t_key.capitalize()
            cls_p = f"{t_cap}PlatformerGame" if t_key != "platformer" else "PlatformerGame"
            title_p = f"{bp_p['title'].split('—')[0].strip()} Jumping Adventure" if t_key != "platformer" else "Skyline Platformer"
            intent.what_game_genre = "platformer"
            intent.what_theme = t_key
            intent.what_subject = title_p
            intent.where_setting = str(bp_p.get("setting") or "sky_platforms")
            intent.who_protagonist = str(bp_p.get("protagonist") or "Runner")
            intent.who_antagonists = str(bp_p.get("enemy_plural") or "Hazards")
            exp_p = tuple(dict.fromkeys([*tuple(bp_p.get("expected_terms") or ()), "platform", "jump"])) if t_key != "platformer" else ("platform", "jump", "gravity")
            intent.what_required_concepts = list(exp_p)
            intent.wants_staged_studio = bool(intent.wants_high_graphics or intent.wants_multilevel)
            intent.theme_spec = {**bp_p, "key": t_key, "genre": "platformer", "class_name": cls_p, "title": title_p, "expected_terms": exp_p}
        else:
            bp = detect_game_theme(raw)
            intent.what_game_genre = "shooter"
            intent.theme_spec = {**bp, "genre": "shooter"}
            intent.what_theme = str(bp["key"])
            if "_" in intent.what_theme:
                intent.what_compound_subject = intent.what_theme.replace("_", " ")
            intent.what_subject = str(bp["title"])
            intent.where_setting = str(bp["setting"])
            intent.who_protagonist = str(bp["protagonist"])
            intent.who_antagonists = str(bp["enemy_plural"])
            intent.what_required_concepts = list(bp.get("expected_terms") or [bp["key"]])
            intent.wants_staged_studio = bool(intent.wants_high_graphics or intent.wants_multilevel or bool(intent.what_compound_subject))
        intent.how_organs = [
            "hnc_field",
            "self_governance",
            "coding_workforce",
            "aureon_7b_coding_hat",
            "code_security_auditor",
            "isolated_test_pilot",
            "godel_prime_mycelia",
        ]
        intent.how_execution_plan = [
            f"Map game theme `{intent.what_theme}` to protagonist/setting/mechanics",
            "Synthesize 60 FPS interactive tkinter + headless Python engine",
            "Verify gameplay & safety via Stage-0 AST + isolated Test Pilot",
        ]
        return intent

    # 8. Interactive desktop app / utility (calculator, clock, timer, todo, etc.)
    if _APP_BUILD_RE.search(raw):
        app_key = (
            "calculator"
            if "calculator" in low
            else (
                "todo"
                if any(k in low for k in ("todo", "to-do", "task manager", "checklist"))
                else (
                    "timer"
                    if any(k in low for k in ("stopwatch", "timer", "countdown", "pomodoro", "clock"))
                    else "app"
                )
            )
        )
        concepts = _extract_content_concepts(raw, limit=5) or [app_key]
        intent.what_intent_kind = "build_interactive_app"
        intent.what_deliverable_kind = "interactive_app"
        intent.what_theme = app_key
        intent.what_subject = app_key
        intent.where_surface = "gui_window"
        intent.what_required_concepts = concepts
        intent.why_goal = "verified_interactive_app"
        intent.needs_coding_engine = True
        intent.needs_gui_window = True
        intent.how_organs = [
            "hnc_field",
            "self_governance",
            "coding_workforce",
            "code_security_auditor",
            "isolated_test_pilot",
            "window_launcher",
        ]
        intent.how_execution_plan = [
            f"Design safe zero-eval `{app_key}` backend + interactive tkinter GUI",
            "Verify behavior via Stage-0 AST security audit + isolated Test Pilot",
        ]
        return intent

    # 9. Code repair / debugging
    if re.search(r"\b(?:fix|repair|debug)\b", low) and ("```" in raw or ".py" in low):
        intent.what_intent_kind = "repair_code"
        intent.what_deliverable_kind = "verified_code"
        intent.why_goal = "verified_code_repair"
        intent.needs_coding_engine = True
        intent.how_organs = ["hnc_field", "self_governance", "ast_beam_self_repair", "isolated_test_pilot"]
        intent.how_execution_plan = [
            "Isolate failing assertions and run bounded AST beam-search self-repair",
            "Verify repaired code passes all assertions without altering tests",
        ]
        return intent

    # 10. Open-ended "code me <X>" or Python function/class/script/algorithm build
    m_open_code = _OPEN_CODE_ME_RE.match(raw)
    if m_open_code or re.search(
        r"\b(?:write|implement|create|build|code|program|develop)\b[^.?!]{0,65}\b(?:python|function|class|algorithm|script|module)\b",
        low,
    ):
        subj = m_open_code.group(1).strip(" .?!") if m_open_code else raw
        concepts = _extract_content_concepts(subj, limit=6)
        intent.what_intent_kind = "build_code_or_algorithm"
        intent.what_deliverable_kind = "verified_code"
        intent.what_subject = subj
        intent.what_required_concepts = concepts
        intent.why_goal = "verified_code_artifact"
        intent.needs_live_knowledge = bool(m_open_code)
        intent.needs_coding_engine = True
        intent.how_organs = [
            "hnc_field",
            "self_governance",
            "universal_open_source_hub",
            "coding_workforce",
            "aureon_7b_coding_hat",
            "code_security_auditor",
            "isolated_test_pilot",
        ]
        intent.how_execution_plan = [
            f"Decompose requirements for `{subj[:64]}` and gather live domain grounding",
            "Generate Python artifact and audit through Stage-0 AST + Test Pilot",
        ]
        return intent

    # 11. Repo / tool / selftest orchestration
    if re.search(r"\b(?:audit|selftest|self-test|pytest|ruff|git\s+(?:status|diff)|outline)\b", low):
        intent.what_intent_kind = "tool_or_repo_action"
        intent.what_deliverable_kind = "tool_execution"
        intent.why_goal = "verified_tool_execution"
        intent.how_organs = ["self_governance", "unified_toolbox", "tool_use_orchestrator"]
        intent.how_execution_plan = ["Select matching governed tools from 7-Layer Unified Toolbox and execute"]
        return intent

    # 12. Grammatical / dictionary / lexical query
    if _LEXICAL_QUERY_RE.search(raw):
        intent.what_intent_kind = "lexical_or_grammar_query"
        intent.what_deliverable_kind = "natural_language"
        intent.what_subject = raw
        intent.why_goal = "precise_lexical_and_grammatical_answer"
        intent.needs_lexicon_grammar = True
        intent.how_organs = ["hnc_field", "dynamic_lexicon_encyclopedia", "live_topological_world_memory"]
        intent.how_execution_plan = ["Query Dynamic Dictionary, Wiktionary, and Datamuse lexical graph"]
        return intent

    # 13. General knowledge / live streaming world data
    if re.search(r"^\s*(?:who|what|where|when|why|how)\b|\b(?:weather|forecast|news|earthquake|capital|formula)\b", low):
        intent.what_intent_kind = "knowledge_or_live_data"
        intent.what_deliverable_kind = "natural_language"
        intent.what_subject = raw
        intent.what_required_concepts = _extract_content_concepts(raw, limit=5)
        intent.why_goal = "grounded_factual_answer"
        intent.needs_live_knowledge = True
        intent.needs_lexicon_grammar = True
        intent.how_organs = [
            "hnc_field",
            "self_governance",
            "universal_open_source_hub",
            "dynamic_lexicon_encyclopedia",
            "live_topological_world_memory",
            "aureon_7b",
        ]
        intent.how_execution_plan = [
            "Query live Layer 01 streaming knowledge and 64-bit Godel-Prime Mycelia",
            "Verify terminology via Dynamic Lexicon and synthesize concise grounded answer",
        ]
        return intent

    intent.how_organs = ["hnc_field", "self_governance", "sovereign_cognition", "aureon_7b"]
    intent.how_execution_plan = ["Evaluate through Sovereign Cognition and HNC coherence loop"]
    return intent


# ─────────────────────────────────────────────────────────────────────────────
# Live Organism Grounding Brief (Knowledge Hub + Lexicon + Skills + Physics)
# ─────────────────────────────────────────────────────────────────────────────

_DOMAIN_PHYSICS_FACTS: Dict[str, List[str]] = {
    "solar_system": [
        "Kepler's Third Law: orbital period T (years) = sqrt(a^3) where a is semi-major axis in AU (1 AU = 149,597,870.7 km).",
        "8 planets in order from the Sun: Mercury (0.387 AU, 88.0d), Venus (0.723 AU, 224.7d), Earth (1.000 AU, 365.25d + Moon), Mars (1.524 AU, 687.0d), Jupiter (5.204 AU, 11.86y), Saturn (9.582 AU, 29.45y, rings), Uranus (19.201 AU, 84.02y), Neptune (30.047 AU, 164.8y).",
    ],
    "pendulum": [
        "Nonlinear simple pendulum ODE: d^2(theta)/dt^2 = -(g / L) * sin(theta) - damping * omega, with g = 9.80665 m/s^2.",
        "Small-angle period: T = 2 * pi * sqrt(L / g); total mechanical energy E = 0.5*m*(L*omega)^2 + m*g*L*(1 - cos(theta)).",
    ],
    "physics_sandbox": [
        "Symplectic Euler kinematics: v(t+dt) = v(t) + g*dt, x(t+dt) = x(t) + v(t+dt)*dt with elastic restitution e in (0, 1].",
    ],
    "game_of_life": [
        "Conway's Game of Life (B3/S23): live cell survives with 2 or 3 live neighbors; dead cell becomes alive with exactly 3 live neighbors.",
    ],
    "quantum_bell_state": [
        "Maximally entangled Bell state |Phi+> = (|00> + |11>) / sqrt(2) created via Hadamard on qubit 0 followed by CNOT(0->1).",
    ],
}


def gather_organism_brief_for_5wh(
    intent: FiveWHIntent,
    *,
    allow_network: bool = True,
) -> Dict[str, Any]:
    """Engage Aureon's live knowledge, grammatical lexicon, skills, toolbox & physics BEFORE creation."""
    t0 = time.perf_counter()
    facts: List[str] = []
    lexical_notes: List[str] = []
    matched_skills: List[str] = []
    matched_tools: List[str] = []
    sources_used: List[str] = []

    # 1. Domain physics / mathematical invariants (instant, exact)
    if intent.what_theme in _DOMAIN_PHYSICS_FACTS:
        facts.extend(_DOMAIN_PHYSICS_FACTS[intent.what_theme])
        sources_used.append("sovereign_physics_constants")

    # 2. 64-bit Godel-Prime Topological World Memory (instant, 0 network)
    query_topic = (intent.where_setting or intent.what_subject or intent.raw_prompt)[:120]
    if query_topic and (intent.needs_live_knowledge or intent.needs_creative_studio):
        try:
            from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

            hits = get_live_topological_world_memory().query_world_memory(query_topic, top_k=2, reinforce_on_hit=False)
            for h in hits:
                snip = str(h.get("snippet") or "").strip()
                if snip and len(snip) >= 24:
                    facts.append(snip[:260])
                    src = str(h.get("source") or "godel_prime_mycelia")
                    if src not in sources_used:
                        sources_used.append(src)
        except Exception:
            pass

    # 3. Dynamic Dictionary, Grammar & Encyclopedia (disk cache always; live Layer 01 when allow_network=True)
    if intent.needs_lexicon_grammar or intent.needs_live_knowledge:
        try:
            from aureon.intelligence.dynamic_lexicon_encyclopedia import get_dynamic_lexicon

            lex = get_dynamic_lexicon()
            # Vocabulary / definition grounding for top 2 subject concepts
            for kw in intent.what_required_concepts[:2]:
                if len(kw) < 4:
                    continue
                entry = lex._cache.get("words", {}).get(kw.lower())
                if entry is None and allow_network:
                    entry = lex.lookup_word(kw)
                if isinstance(entry, dict):
                    meanings = entry.get("meanings") or []
                    if meanings and isinstance(meanings[0], dict):
                        pos = meanings[0].get("pos") or "term"
                        defs = meanings[0].get("definitions") or []
                        syns = meanings[0].get("synonyms") or []
                        if defs:
                            syn_txt = f" (synonyms: {', '.join(syns[:3])})" if syns else ""
                            lexical_notes.append(f"{kw} ({pos}): {str(defs[0])[:140]}{syn_txt}")
                            if "dynamic_lexicon" not in sources_used:
                                sources_used.append("dynamic_lexicon")

            # Live encyclopedia grounding for setting / primary subject when allowed
            enc_target = intent.where_setting or intent.what_subject
            if enc_target and allow_network and len(facts) < 3:
                enc = lex.lookup_encyclopedia(enc_target, deep=False)
                if isinstance(enc, dict) and enc.get("extract"):
                    facts.append(str(enc["extract"])[:320])
                    sources_used.append(f"encyclopedia:{enc.get('title', enc_target)}")
        except Exception:
            pass

    # 4. Match validated Skills & 7-Layer Unified Toolbox capabilities relevant to 5W+H
    match_tokens = set(intent.what_required_concepts) | {intent.what_theme, intent.what_deliverable_kind}
    match_tokens = {t.lower() for t in match_tokens if t and len(t) >= 3}
    if match_tokens:
        try:
            from aureon.cli.skill_engine import get_flagship_skill_engine

            sk_info = get_flagship_skill_engine().list_skills()
            for sk in (sk_info.get("skills") or [])[:60]:
                nm = str(sk.get("name") or "")
                desc = str(sk.get("description") or "").lower()
                if any(tok in nm.lower() or tok in desc for tok in match_tokens):
                    matched_skills.append(nm)
                    if len(matched_skills) >= 3:
                        break
        except Exception:
            pass
        try:
            from aureon.cli.unified_toolbox import get_unified_toolbox

            tb = get_unified_toolbox(refresh_skills=False)
            for item in tb.list_tools()[:130]:
                tn = str(item.get("name") or "")
                td = str(item.get("description") or "").lower()
                if any(tok in tn.lower() or tok in td for tok in match_tokens):
                    matched_tools.append(tn)
                    if len(matched_tools) >= 4:
                        break
        except Exception:
            pass

    summary_lines: List[str] = []
    if facts:
        summary_lines.append("Grounded Facts: " + " | ".join(facts[:3]))
    if lexical_notes:
        summary_lines.append("Lexical Precision: " + " ; ".join(lexical_notes[:2]))
    if matched_skills:
        summary_lines.append("Matched Skills: " + ", ".join(matched_skills))
    if matched_tools:
        summary_lines.append("Matched Tools: " + ", ".join(matched_tools))

    return {
        "subject": intent.what_subject,
        "facts": facts[:4],
        "lexical_notes": lexical_notes[:3],
        "matched_skills": matched_skills,
        "matched_tools": matched_tools,
        "sources_used": sources_used[:6],
        "grounding_summary": "\n".join(summary_lines),
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Dream-Box Prompt Expander -> Full System Schematic
# ─────────────────────────────────────────────────────────────────────────────

_ACTION_VERB_SET = frozenset(
    {
        "build", "make", "create", "code", "program", "write", "implement", "design", "develop",
        "simulate", "model", "visualize", "animate", "run", "launch", "open", "play", "execute",
        "fix", "repair", "debug", "refactor", "test", "audit", "explain", "describe", "define",
        "compare", "convert", "calculate", "compute", "summarize", "compose", "author", "tell",
    }
)


@dataclass
class SystemSchematic:
    """Full expanded system schematic synthesized from a raw user prompt."""

    raw_prompt: str
    expanded_specification: str
    five_wh: Dict[str, Any]
    parsed_grammar: Dict[str, Any]
    knowledge_plan: Dict[str, Any]
    organ_wiring: Dict[str, Any]
    architecture_blueprint: Dict[str, Any]
    verification_contract: List[str]
    market_research: Dict[str, Any] = field(default_factory=dict)
    borg_references: Dict[str, Any] = field(default_factory=dict)
    elapsed_ms: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": "aureon.dreambox_system_schematic.v1",
            "raw_prompt": self.raw_prompt,
            "expanded_specification": self.expanded_specification,
            "five_wh": self.five_wh,
            "parsed_grammar": self.parsed_grammar,
            "knowledge_plan": self.knowledge_plan,
            "organ_wiring": self.organ_wiring,
            "architecture_blueprint": self.architecture_blueprint,
            "verification_contract": list(self.verification_contract),
            "market_research": dict(self.market_research),
            "borg_references": dict(self.borg_references),
            "elapsed_ms": self.elapsed_ms,
        }


def _extract_grammar_tokens(prompt: str, lexical_notes: Sequence[str] = ()) -> Dict[str, Any]:
    """Parse action verbs, key nouns/concepts, and lexical definitions from the user prompt."""
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9'\-]{1,}", prompt or "")
    verbs: List[str] = []
    nouns: List[str] = []
    for tok in tokens:
        tl = tok.lower()
        if tl in _ACTION_VERB_SET and tl not in verbs:
            verbs.append(tl)
        elif (
            len(tl) >= 3
            and tl not in _GENERIC_THEME_STOP
            and tl not in _SELF_INTRO_STOP
            and tl not in _ACTION_VERB_SET
            and tl not in {"please", "could", "would", "want", "need", "give", "show", "using", "into"}
            and tl not in nouns
        ):
            nouns.append(tl)
    return {
        "action_verbs": verbs[:6],
        "key_nouns": nouns[:8],
        "lexical_definitions": list(lexical_notes)[:3],
    }


def expand_prompt_to_system_schematic(
    prompt: str,
    history: Sequence[Dict[str, str]] | None = None,
    *,
    allow_network: bool = True,
    intent: FiveWHIntent | None = None,
    knowledge_brief: Dict[str, Any] | None = None,
) -> SystemSchematic:
    """Dream-Box Prompt Expander: expand ANY user prompt into a complete System Schematic.

    Unifies 5W+H intent decomposition, grammatical/dictionary noun extraction, live knowledge
    grounding, 7-layer tool & skill matching, architectural blueprinting, and back-test contract.
    """
    t0 = time.perf_counter()
    w5 = intent or parse_5wh_intent(prompt, history)
    brief = knowledge_brief
    if brief is None and (
        w5.needs_live_knowledge
        or w5.needs_lexicon_grammar
        or w5.needs_creative_studio
        or w5.needs_coding_engine
    ):
        try:
            brief = gather_organism_brief_for_5wh(w5, allow_network=allow_network)
        except Exception:
            brief = {}
    brief = brief or {}

    grammar = _extract_grammar_tokens(w5.raw_prompt, brief.get("lexical_notes") or ())

    # Target symbol & architectural blueprint
    target_sym = str((w5.theme_spec or {}).get("class_name") or "")
    if not target_sym and w5.needs_coding_engine:
        subj_tok = (w5.what_theme or (grammar["key_nouns"][0] if grammar["key_nouns"] else "Aureon")).capitalize()
        target_sym = f"{re.sub(r'[^A-Za-z0-9]', '', subj_tok)}Engine"

    core_components: List[str] = []
    user_controls = "Terminal / Natural Language"
    if w5.what_intent_kind == "build_playable_game":
        core_components = [
            f"Headless game state engine (`{target_sym or 'GameEngine'}`)",
            "Deterministic `step()` physics, scoring & collision resolution",
            "60 FPS `tkinter` Canvas desktop window (`launch_gui_window`)",
            "ASCII fallback renderer (`render_ascii`) + demo loop (`simulate_demo`)",
        ]
        user_controls = str((w5.theme_spec or {}).get("controls_hint") or "WASD/Arrows · Space/Click · R:Restart · Esc:Quit")
    elif w5.what_intent_kind == "build_interactive_simulation":
        core_components = [
            f"First-principles simulation model (`{target_sym or 'Simulation'}`)",
            "Verified physical/mathematical step integrator & telemetry invariants",
            "60 FPS interactive `tkinter` Canvas visualizer (`launch_gui_window`)",
            "ASCII summary renderer + deterministic demo check",
        ]
        user_controls = "Mouse Click: Inspect/Interact · Space: Pause · +/-: Speed · R: Reset · Esc: Quit"
    elif w5.what_intent_kind == "build_interactive_app":
        core_components = [
            f"Zero-eval safe backend engine (`{target_sym or 'AppEngine'}`)",
            "Interactive `tkinter` desktop GUI (`launch_gui_window`)",
            "Structured state/history tracking",
        ]
        user_controls = "GUI buttons + keyboard shortcuts · Esc: Quit"
    elif w5.what_intent_kind == "creative_writing":
        core_components = [
            f"5W+H story structure (WHO={w5.who_protagonist or 'protagonist'}, WHERE={w5.where_setting or 'setting'}, WHEN={w5.when_atmosphere or 'atmosphere'})",
            "Live knowledge & dynamic lexicon sensory grounding",
            "5-Gate Real Acoustic-Prosodic & anti-slop verifier + optional neural TTS",
        ]
        user_controls = "Readable prose + saved markdown manuscript under state/authored_stories/"
    elif w5.what_intent_kind == "hybrid_explain_and_code":
        core_components = [
            "Concise grounded concept explanation",
            f"Verified executable Python implementation (`{target_sym or 'Simulation'}`)",
            "Stage-0 AST security + Test Pilot back-test",
        ]
    else:
        core_components = list(w5.how_execution_plan or ["Direct grounded response via Sovereign Cognition"])

    # Verification & back-test contract
    verification_contract: List[str] = [
        "Zero scramble, zero gibberish, zero ready-deflection",
        "Strict WHO/WHAT/WHERE/WHEN/WHY/HOW intent alignment (`aligned == True`)",
    ]
    if w5.needs_coding_engine:
        verification_contract.extend([
            "Stage-0 AST security audit PASS (zero forbidden imports, zero eval/exec)",
            "Isolated Subprocess Test Pilot 100% assertion PASS",
        ])
    if w5.needs_gui_window:
        verification_contract.append("Contains runnable `def launch_gui_window` compatible with `/play` and window launcher")
    if w5.needs_creative_studio:
        verification_contract.extend([
            "Zero unsolicited HNC/Aureon telemetry leakage in creative prose",
            "Anti-slop (`slop_violations == 0`) & grammatical coherence PASS",
        ])

    # System-builds-wide Market Intelligence + Borg Collective Reference Assimilation
    mkt_summary: Dict[str, Any] = {}
    borg_refs: Dict[str, Any] = {}
    sources_q = list(brief.get("sources_used") or [])
    active_organs = list(w5.how_organs)
    if w5.needs_coding_engine or w5.what_intent_kind.startswith(("build_", "create_", "code_", "generate_")):
        try:
            from aureon.intelligence.market_competitor_scanner import (
                detect_market_domain,
                scan_market_and_competitors,
            )

            dom = detect_market_domain(w5.raw_prompt, w5.what_deliverable_kind or "")
            mkt_full = scan_market_and_competitors(
                w5.raw_prompt,
                domain=dom,
                allow_network=False,
                assimilate_to_borg=True,
            )
            mkt_summary = {
                "domain": mkt_full.get("domain"),
                "scan_mode": mkt_full.get("scan_mode"),
                "competitors_total": int(mkt_full.get("competitors_total") or 0),
                "aggregate_market_signals": list(mkt_full.get("aggregate_market_signals") or [])[:8],
                "beat_the_competition_plan": list(mkt_full.get("beat_the_competition_plan") or [])[:5],
            }
            borg_refs = dict(mkt_full.get("borg_assimilation") or {})
            if "borg_reference_vault" not in sources_q:
                sources_q.append("borg_reference_vault")
            if "market_competitor_scanner" not in active_organs:
                active_organs.append("market_competitor_scanner")
            if "borg_replicator" not in active_organs:
                active_organs.append("borg_replicator")
        except Exception:
            pass

    expanded_spec = (
        f"[DREAM-BOX SYSTEM SCHEMATIC] "
        f"INTENT={w5.what_intent_kind} | DELIVERABLE={w5.what_deliverable_kind} | "
        f"SUBJECT={w5.what_subject or w5.raw_prompt[:64]} | "
        f"VERBS={','.join(grammar['action_verbs']) or 'assist'} | "
        f"NOUNS={','.join(grammar['key_nouns'][:5]) or 'general'} | "
        f"SURFACE={w5.where_surface} | "
        f"MARKET_DOMAIN={mkt_summary.get('domain', 'n/a')} | "
        f"BORG_REFS={borg_refs.get('total_borg_references', 0)} | "
        f"ORGANS={','.join(active_organs[:7])} | "
        f"KNOWLEDGE_SOURCES={','.join(sources_q or ['local_organism'])}"
    )

    return SystemSchematic(
        raw_prompt=w5.raw_prompt,
        expanded_specification=expanded_spec,
        five_wh=w5.to_dict(),
        parsed_grammar=grammar,
        knowledge_plan={
            "sources_queried": sources_q,
            "facts_grounded": list(brief.get("facts") or []),
            "lexical_notes": list(brief.get("lexical_notes") or []),
        },
        organ_wiring={
            "active_organs": active_organs,
            "matched_skills": list(brief.get("matched_skills") or []),
            "matched_tools": list(brief.get("matched_tools") or []),
            "execution_steps": list(w5.how_execution_plan),
        },
        architecture_blueprint={
            "deliverable_kind": w5.what_deliverable_kind,
            "target_symbol": target_sym,
            "rendering_surface": w5.where_surface,
            "core_components": core_components,
            "user_controls": user_controls,
        },
        verification_contract=verification_contract,
        market_research=mkt_summary,
        borg_references=borg_refs,
        elapsed_ms=int((time.perf_counter() - t0) * 1000),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Closed-Loop Output Verification & Grammatical / Anti-Slop Audit
# ─────────────────────────────────────────────────────────────────────────────


def audit_grammar_and_prose_quality(text: str, *, is_code: bool = False) -> Tuple[bool, List[str]]:
    """Fast deterministic grammar, coherence, entropy, and fence-hygiene check."""
    rep = str(text or "").strip()
    issues: List[str] = []
    if not rep:
        return False, ["empty_output"]
    if "\ufffd" in rep:
        issues.append("corrupted_unicode_replacement_char")
    if rep.count("```") % 2 != 0:
        issues.append("unclosed_markdown_code_fence")
    if not is_code:
        if re.search(r"\b([a-zA-Z]{2,})\s+\1\s+\1\b", rep, re.I):
            issues.append("word_stutter_repetition")
        if re.search(r"\b(\w+\s+\w+)(?:[\s,]+\1){2,}\b", rep, re.I):
            issues.append("phrase_stutter_repetition")
        words = re.findall(r"[A-Za-z']+", rep.lower())
        if len(words) >= 40 and (len(set(words)) / len(words)) < 0.38:
            issues.append("degenerate_low_lexical_diversity")
    return len(issues) == 0, issues


def audit_output_against_5wh(
    intent: FiveWHIntent,
    reply: str,
    *,
    mode: str = "",
    coding_receipt: Dict[str, Any] | None = None,
    tools_executed: Sequence[str] = (),
    novelty_receipt: Dict[str, Any] | None = None,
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

    # 2. WHO check: personal greeting must NOT dump cold third-person ORCID bio or call user "Aureon"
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

    # 3. WHAT / THEME / DELIVERABLE check across ALL creation types
    what_theme_ok = True
    action_ok = True

    creation_kinds = {
        "build_playable_game",
        "build_interactive_simulation",
        "build_interactive_app",
        "build_fullstack_app",
        "build_website",
        "build_code_or_algorithm",
        "hybrid_explain_and_code",
        "creative_writing",
        "repair_code",
    }
    if intent.what_intent_kind in creation_kinds and _READY_DEFLECTION_RE.search(rep) and len(rep) < 220:
        action_ok = False
        what_theme_ok = False
        reasons.append(f"action_deflection:ready_stub_on_{intent.what_intent_kind}")
        repair_directive = f"Execute full creation pipeline for `{intent.what_intent_kind}` instead of a ready deflection."

    # 3a. Playable game theme fidelity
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

    # 3b. Code / simulation / interactive app MUST actually contain executable Python matching the subject
    if intent.what_intent_kind in {
        "build_interactive_simulation",
        "build_interactive_app",
        "build_code_or_algorithm",
        "hybrid_explain_and_code",
    }:
        has_python_code = bool(re.search(r"\b(?:def\s+[A-Za-z_]\w*\s*\(|class\s+[A-Z]\w*)", rep))
        if not has_python_code:
            what_theme_ok = False
            action_ok = False
            reasons.append(f"missing_code_deliverable:{intent.what_intent_kind}")
            repair_directive = f"Run unified coding organism to synthesize and verify Python code for `{intent.what_subject}`."
        elif intent.what_intent_kind == "build_interactive_simulation" and intent.what_required_concepts:
            matched_c = sum(1 for c in intent.what_required_concepts if c.lower() in rep_low)
            if matched_c == 0 or ("class spaceshootergame" in rep_low and intent.what_theme != "space"):
                what_theme_ok = False
                reasons.append(f"simulation_theme_mismatch:{intent.what_theme}")
                repair_directive = f"Synthesize verified interactive simulation faithfully modeling `{intent.what_subject}`."

    # 3c. Creative writing: must honor the user's subject/setting and NEVER leak unsolicited HNC telemetry!
    if intent.what_intent_kind == "creative_writing":
        user_asked_hnc = any(k in intent.raw_prompt.lower() for k in ("hnc", "aureon", "crane", "gamma", "lambda", "ogham", "yourself"))
        if not user_asked_hnc and _UNSOLICITED_STORY_TELEMETRY_RE.search(rep):
            what_theme_ok = False
            reasons.append("creative_telemetry_leak:unsolicited_hnc_template")
            repair_directive = "Re-author original story grounded strictly in the user's WHO/WHERE/WHAT with zero HNC telemetry."
        if intent.what_required_concepts:
            matched_story_c = sum(1 for c in intent.what_required_concepts if c.lower() in rep_low)
            if matched_story_c == 0:
                what_theme_ok = False
                reasons.append(f"creative_subject_missing:{','.join(intent.what_required_concepts[:3])}")
                repair_directive = f"Re-author story genuinely featuring `{intent.what_subject}`."

    # 3d. Full-stack SaaS / Website build MUST produce a real workspace + verified back-test
    if intent.what_intent_kind in ("build_fullstack_app", "build_website") and (
        "state/apps/" not in rep_low or "back-test" not in rep_low
    ):
        what_theme_ok = False
        action_ok = False
        reasons.append(f"{intent.what_intent_kind}_deliverable_missing:workspace_or_backtest")
        repair_directive = "Materialize multi-layer workspace under state/apps/ and execute automated HTTP + restart back-test."

    # 4. Action vs Wikipedia hijack check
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

    # 6. Grammatical & structural quality check
    grammar_ok, g_issues = audit_grammar_and_prose_quality(
        rep,
        is_code=intent.needs_coding_engine or ("```python" in rep_low),
    )
    if not grammar_ok:
        reasons.extend(f"grammar_or_structure:{gi}" for gi in g_issues)

    # 7. Anti-Clone Novelty Check (never deliver a carbon copy of an earlier creation)
    novelty_ok = True
    if isinstance(novelty_receipt, dict) and bool(novelty_receipt.get("is_carbon_copy")):
            novelty_ok = False
            sim_val = float(novelty_receipt.get("max_similarity") or 0.0)
            c_slug = str(novelty_receipt.get("closest_prior_slug") or "prior")
            reasons.append(f"carbon_copy_detected:prior={c_slug}:sim={sim_val:.3f}")
            repair_directive = (
                f"Diversify architecture, mechanics, palette, and seed so the new creation is genuinely "
                f"unique and not a carbon copy of `{c_slug}`."
            )

    checks = [scramble_ok, who_ok, what_theme_ok, action_ok, verification_ok, grammar_ok, novelty_ok]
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
        "grammar_ok": grammar_ok,
        "novelty_ok": novelty_ok,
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
    knowledge_brief: Dict[str, Any] | None = None,
    schematic: SystemSchematic | Dict[str, Any] | None = None,
    novelty_audit: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Capture lightweight HNC coherence and publish closed-loop 5W+H schematic receipt on ThoughtBus."""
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

    schem_dict = schematic.to_dict() if isinstance(schematic, SystemSchematic) else (dict(schematic) if isinstance(schematic, dict) else None)
    if schem_dict is None:
        schem_dict = expand_prompt_to_system_schematic(
            intent.raw_prompt,
            allow_network=False,
            intent=intent,
            knowledge_brief=knowledge_brief or {},
        ).to_dict()

    receipt: Dict[str, Any] = {
        "schema": "aureon.hnc_5wh_feedback.v2",
        "five_wh": intent.to_dict(),
        "system_schematic": schem_dict,
        "iterations": int(iterations),
        "repairs_triggered": list(repairs_triggered),
        "aligned": bool(audit.get("aligned")),
        "alignment_score": float(audit.get("alignment_score") or 0.0),
        "mismatch_reasons": list(audit.get("mismatch_reasons") or []),
        "knowledge_sources": list((knowledge_brief or {}).get("sources_used") or []),
        "matched_skills": list((knowledge_brief or {}).get("matched_skills") or []),
        "matched_tools": list((knowledge_brief or {}).get("matched_tools") or []),
        "novelty_audit": dict(novelty_audit) if isinstance(novelty_audit, dict) else None,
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
    "SystemSchematic",
    "THEME_BLUEPRINTS",
    "audit_grammar_and_prose_quality",
    "audit_output_against_5wh",
    "build_custom_theme_spec",
    "detect_game_theme",
    "emit_hnc_feedback_thought",
    "expand_prompt_to_system_schematic",
    "gather_organism_brief_for_5wh",
    "parse_5wh_intent",
]
