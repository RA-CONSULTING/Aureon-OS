#!/usr/bin/env python3
"""Composable Atomic ECS Game Systems & Parametric Vector-Rig Synthesizer for Aureon-OS.

Instead of stamping fixed monolithic templates, Aureon's Prompt-Time Compositional Compiler
selects and wires ONLY the orthogonal ECS modules required by the user's exact request:

  World Topologies (5 genuinely distinct spatial engines):
    - `underwater_abyss`  : 360-degree fluid buoyancy, depth pressure, dark ocean trench, air vents, Kraken boss
    - `tower_defense`     : Pathfinding siege lanes, buildable grid tiles, gold economy, Castle/Core HP, siege waves
    - `stealth_facility`  : Multi-room walled facility, security cameras, rotating guard vision cones, hackable terminals
    - `side_rooftop`      : Multi-level side-view gravity rooftops/platforms, grapple anchors, melee/jump combat, Boss
    - `perspective_3d`    : True `project3D(wx, wy, wz)` depth-sorted 3D campaign with cover & multi-phase Boss

  Composable Atomic Mechanic Modules (each an independent ES module):
    - `system_sonar_darkness.js`    : Darkness spotlight + expanding sonar echolocation ping revealing hidden threats
    - `system_oxygen_pressure.js`   : Depth-scaled oxygen drain + hydrothermal air vents & O2 cells
    - `system_stealth_vision.js`    : Ray-angle vision cones, laser tripwires, shadow cloak (`Shift`) & terminal hacking (`E`)
    - `system_tower_economy.js`     : Gold economy + click-to-place Archer/Catapult/Frost towers (`1`/`2`/`3`) + range targeting
    - `system_web_pendulum.js`      : Real pendulum grapple/web-swing rope physics (`E`) + acrobatic launch release
    - `system_melee_combos.js`      : 3-hit melee combo chain (`J`), heavy kick (`K`), web/dash-zip (`L`), hitstop & counter alert
    - `system_ballistics_3d.js`     : 3D-projected aimed weapons, multi-barrel volleys & reload/spread physics
    - `system_sonic_shockwave.js`   : Expanding radial shockwave (`E` — Sonic Bark / EMP / Dynamite Blast) knocking back foes
    - `system_platform_springs.js`  : Double-jump, coyote time, air-dash (`Shift`), moving bridges, spring pads & stomp combos
    - `system_upgrade_atmosphere.js`: Live weather/lighting particle shader + 5-tier score Upgrade Tree + live Boss bar

  Parametric Vector-Rig Synthesizer (`synthesize_rig_js`):
    - Dynamically generates bespoke Canvas rendering code for ANY actor anatomy (`submarine_hull`,
      `quadruped_mech`, `spider_acrobat`, `frontier_sheriff`, `stealth_agent`, `castle_commander`,
      `winged_dragon`, `armored_mech`) with zero dead cross-theme `if/else` branches.

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

import json
from typing import Any, Dict

# ─────────────────────────────────────────────────────────────────────────────
# Parametric Vector-Rig Synthesizer (Zero Dead Cross-Theme Branches!)
# ─────────────────────────────────────────────────────────────────────────────


def synthesize_rig_js(rig_spec: Dict[str, Any], tag: str) -> str:
    """Emit a bespoke ES module rendering the exact protagonist & enemies designed for this prompt."""
    anatomy = str(rig_spec.get("anatomy") or "armored_mech")
    primary = str(rig_spec.get("primary_color") or "#38bdf8")
    secondary = str(rig_spec.get("secondary_color") or "#1e3a8a")
    accent = str(rig_spec.get("accent_color") or "#fde047")
    enemy_col = str(rig_spec.get("enemy_color") or "#ef4444")
    boss_col = str(rig_spec.get("boss_color") or "#a855f7")

    if anatomy == "submarine_hull":
        hero_body = f'''  // Parametric Deep-Sea Pressure Submarine Hull ({tag})
  const propSpin = Math.sin(frame * 0.55) * 10;
  // Headlamp volumetric light cone in front of nose
  const cone = ctx.createRadialGradient(26, 0, 4, 150, 0, 175);
  cone.addColorStop(0, "rgba(254, 240, 138, 0.36)");
  cone.addColorStop(1, "rgba(254, 240, 138, 0)");
  ctx.fillStyle = cone;
  ctx.beginPath(); ctx.moveTo(24, -6); ctx.lineTo(195, -62); ctx.lineTo(195, 62); ctx.lineTo(24, 6); ctx.closePath(); ctx.fill();
  // Spinning stern propeller
  ctx.strokeStyle = {accent!r}; ctx.lineWidth = 4;
  ctx.beginPath(); ctx.moveTo(-34, -propSpin); ctx.lineTo(-34, propSpin); ctx.stroke();
  // Conning tower + periscope
  ctx.fillStyle = {secondary!r}; ctx.strokeStyle = {accent!r}; ctx.lineWidth = 2;
  ctx.fillRect(-10, -24, 18, 12); ctx.strokeRect(-10, -24, 18, 12);
  ctx.beginPath(); ctx.moveTo(2, -24); ctx.lineTo(2, -33); ctx.lineTo(10, -33); ctx.stroke();
  // Streamlined steel hull + brass portholes
  ctx.fillStyle = {primary!r};
  ctx.beginPath(); ctx.ellipse(0, 0, 32, 15, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  for (const px of [-12, 2, 16]) {{
    ctx.fillStyle = "#fef08a";
    ctx.beginPath(); ctx.arc(px, 0, 4.5, 0, Math.PI * 2); ctx.fill();
  }}'''
    elif anatomy == "quadruped_mech":
        hero_body = f'''  // Parametric Articulated 4-Legged Quadruped Cyber-Hound Rig ({tag})
  const gait = Math.sin(frame * 0.28) * 6;
  ctx.strokeStyle = "#94a3b8"; ctx.lineWidth = 5.5; ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(-20, 8); ctx.lineTo(-26, 29 + gait); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(-9, 10); ctx.lineTo(-11, 29 - gait); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(9, 10); ctx.lineTo(11, 29 + gait); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(20, 8); ctx.lineTo(26, 29 - gait); ctx.stroke();
  // Wagging thruster tail
  ctx.strokeStyle = {accent!r}; ctx.lineWidth = 3.5;
  ctx.beginPath(); ctx.moveTo(-22, -4); ctx.lineTo(-36, -20 + Math.sin(frame * 0.35) * 9); ctx.stroke();
  // Armored torso + spine core
  ctx.fillStyle = {primary!r}; ctx.strokeStyle = {accent!r}; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.roundRect(-24, -13, 48, 24, 8); ctx.fill(); ctx.stroke();
  ctx.fillStyle = {secondary!r}; ctx.fillRect(-14, -7, 28, 8);
  // Canine head + glowing snout visor + twin ear turrets
  ctx.fillStyle = "#cbd5e1";
  ctx.beginPath(); ctx.roundRect(-13, -34, 26, 21, 6); ctx.fill(); ctx.stroke();
  ctx.fillStyle = {accent!r}; ctx.fillRect(-9, -27, 18, 5);
  ctx.fillStyle = {primary!r}; ctx.fillRect(-15, -46, 5, 13); ctx.fillRect(10, -46, 5, 13);'''
    elif anatomy == "spider_acrobat":
        hero_body = f'''  // Parametric Web-Slinger Acrobatic Hero Rig ({tag})
  const stride = Math.abs(actor.vx || 0) > 0.7 ? Math.sin(frame * 0.35) * 8 : 0;
  ctx.strokeStyle = {secondary!r}; ctx.lineWidth = 5.5; ctx.lineCap = "round";
  ctx.beginPath(); ctx.moveTo(-4, 10); ctx.lineTo(-8 - stride, 32); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(4, 10); ctx.lineTo(8 + stride, 32); ctx.stroke();
  ctx.strokeStyle = {primary!r};
  ctx.beginPath(); ctx.moveTo(-8 - stride, 24); ctx.lineTo(-8 - stride, 33); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(8 + stride, 24); ctx.lineTo(8 + stride, 33); ctx.stroke();
  ctx.fillStyle = {secondary!r}; ctx.fillRect(-11, -12, 22, 24);
  ctx.fillStyle = {primary!r}; ctx.fillRect(-8, -12, 16, 17);
  // Combat arm + punch shockwave
  const punching = (actor.attackTimer || 0) > 3;
  ctx.strokeStyle = {primary!r}; ctx.lineWidth = 5;
  ctx.beginPath(); ctx.moveTo(6, -6); ctx.lineTo(punching ? 32 : 14, punching && actor.attackKind === "uppercut" ? -24 : (punching ? -6 : 6)); ctx.stroke();
  if (punching) {{
    ctx.strokeStyle = {accent!r}; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.arc(24, -4, 24, -0.9, 0.9); ctx.stroke();
  }}
  ctx.fillStyle = {primary!r}; ctx.beginPath(); ctx.arc(0, -22, 11, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = "#ffffff";
  ctx.beginPath(); ctx.moveTo(2, -25); ctx.lineTo(10, -27); ctx.lineTo(8, -20); ctx.closePath(); ctx.fill();'''
    elif anatomy == "frontier_sheriff":
        hero_body = f'''  // Parametric Wild West Frontier Gunslinger Rig ({tag})
  const step = Math.sin(frame * 0.25) * 4;
  ctx.fillStyle = "#451a03";
  ctx.fillRect(-12, 8 + step * 0.4, 9, 22); ctx.fillRect(3, 8 - step * 0.4, 9, 22);
  ctx.fillStyle = {primary!r}; ctx.strokeStyle = {accent!r}; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(-16, 14); ctx.lineTo(-12, -16); ctx.lineTo(12, -16); ctx.lineTo(16, 14); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.fillStyle = "#dc2626";
  ctx.beginPath(); ctx.moveTo(-10, -14); ctx.lineTo(10, -14); ctx.lineTo(0, -3); ctx.closePath(); ctx.fill();
  ctx.fillStyle = "#78350f";
  ctx.beginPath(); ctx.ellipse(0, -26, 24, 6.5, 0, 0, Math.PI * 2); ctx.fill();
  ctx.fillRect(-12, -41, 24, 15);
  ctx.fillStyle = {accent!r}; ctx.fillRect(-12, -30, 24, 3);
  ctx.fillStyle = "#e2e8f0"; ctx.fillRect(-22, -20, 5, 16); ctx.fillRect(17, -20, 5, 16);'''
    elif anatomy == "stealth_agent":
        hero_body = f'''  // Parametric Cyberpunk Stealth Infiltrator Rig ({tag})
  ctx.globalAlpha = actor.cloaked ? 0.32 : 1.0;
  ctx.fillStyle = {secondary!r}; ctx.strokeStyle = {accent!r}; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.arc(0, 0, 15, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  // Directional cyber-visor pointing along movement heading
  ctx.fillStyle = {primary!r};
  ctx.beginPath(); ctx.moveTo(18, 0); ctx.lineTo(4, -9); ctx.lineTo(4, 9); ctx.closePath(); ctx.fill();
  ctx.fillStyle = {accent!r}; ctx.fillRect(5, -4, 6, 8);
  ctx.globalAlpha = 1.0;'''
    elif anatomy == "castle_commander":
        hero_body = f'''  // Parametric Siege Fortress Keep & Crown Banner ({tag})
  ctx.fillStyle = "#475569"; ctx.strokeStyle = {accent!r}; ctx.lineWidth = 2;
  ctx.fillRect(-24, -26, 48, 52); ctx.strokeRect(-24, -26, 48, 52);
  for (let b = -24; b < 24; b += 12) ctx.fillRect(b, -34, 8, 9);
  ctx.fillStyle = {primary!r}; ctx.fillRect(-10, -4, 20, 30);
  ctx.strokeStyle = {accent!r}; ctx.beginPath(); ctx.moveTo(0, -34); ctx.lineTo(0, -54); ctx.stroke();
  ctx.fillStyle = {primary!r}; ctx.beginPath(); ctx.moveTo(0, -54); ctx.lineTo(18, -47); ctx.lineTo(0, -40); ctx.closePath(); ctx.fill();'''
    elif anatomy == "winged_dragon":
        hero_body = f'''  // Parametric Articulated Winged Dragon / Beast Rig ({tag})
  const flap = Math.sin(frame * 0.25) * 16;
  ctx.fillStyle = {secondary!r}; ctx.strokeStyle = {accent!r}; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(-8, -4); ctx.lineTo(-42, -22 + flap); ctx.lineTo(-26, 12); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(8, -4); ctx.lineTo(42, -22 + flap); ctx.lineTo(26, 12); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.fillStyle = {primary!r};
  ctx.beginPath(); ctx.ellipse(0, 0, 16, 22, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
  ctx.fillStyle = {accent!r}; ctx.beginPath(); ctx.arc(-5, -14, 3, 0, Math.PI * 2); ctx.arc(5, -14, 3, 0, Math.PI * 2); ctx.fill();'''
    else:
        hero_body = f'''  // Parametric Armored Combat Chassis ({anatomy} · {tag})
  ctx.fillStyle = {primary!r}; ctx.strokeStyle = {accent!r}; ctx.lineWidth = 2;
  ctx.beginPath(); ctx.moveTo(0, -28); ctx.lineTo(22, -4); ctx.lineTo(16, 22); ctx.lineTo(-16, 22); ctx.lineTo(-22, -4); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.fillStyle = {secondary!r}; ctx.fillRect(-10, -10, 20, 18);
  ctx.fillStyle = {accent!r}; ctx.fillRect(-9, -15, 18, 5);'''

    return f'''// Parametric Vector-Rig Module — Synthesized at Prompt Time ({anatomy} · {tag})
export const RIG_META = {json.dumps(rig_spec, indent=2)};

export function drawHeroActor(ctx, actor, sx, sy, scaleVal, frame) {{
  ctx.save();
  ctx.translate(sx, sy);
  const flip = actor.facing && actor.facing < 0 ? -1 : 1;
  ctx.scale(flip * scaleVal, scaleVal);
  if (actor.angle !== undefined && RIG_META.rotateToHeading) ctx.rotate(actor.angle);
{hero_body}
  ctx.restore();
}}

export function drawEnemyActor(ctx, en, sx, sy, rad, frame) {{
  ctx.save();
  ctx.translate(sx, sy);
  if (en.boss) {{
    // Multi-segment Boss Silhouette (Kraken tentacles / Dreadnought / Glider / Siege Colossus)
    ctx.strokeStyle = {boss_col!r}; ctx.lineWidth = 4;
    for (let t = 0; t < 6; t++) {{
      const a = (Math.PI * 2 * t) / 6 + Math.sin(frame * 0.08 + t) * 0.25;
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * rad * 1.75, Math.sin(a) * rad * 1.75); ctx.stroke();
    }}
    ctx.fillStyle = {boss_col!r}; ctx.strokeStyle = {accent!r}; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.arc(0, 0, rad, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#fde047";
    ctx.beginPath(); ctx.arc(-rad * 0.3, -rad * 0.15, rad * 0.18, 0, Math.PI * 2);
    ctx.arc(rad * 0.3, -rad * 0.15, rad * 0.18, 0, Math.PI * 2); ctx.fill();
  }} else {{
    ctx.fillStyle = en.stunTimer > 0 ? "#fef08a" : {enemy_col!r};
    ctx.strokeStyle = "#f8fafc"; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.arc(0, 0, rad, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#0f172a";
    ctx.beginPath(); ctx.arc(0, 0, rad * 0.35, 0, Math.PI * 2); ctx.fill();
  }}
  if (en.hp < en.maxHp || en.boss) {{
    const bw = rad * 2.4;
    ctx.fillStyle = "#0f172a"; ctx.fillRect(-bw / 2, -rad - 12, bw, 5);
    ctx.fillStyle = en.boss ? "#ef4444" : "#34d399";
    ctx.fillRect(-bw / 2, -rad - 12, bw * Math.max(0, en.hp / en.maxHp), 5);
  }}
  ctx.restore();
}}
'''


# ─────────────────────────────────────────────────────────────────────────────
# Independent Composable ECS Mechanic Modules (Snapped Together Dynamically!)
# ─────────────────────────────────────────────────────────────────────────────


def emit_system_sonar_darkness_js(tag: str) -> str:
    return f'''// ECS System: Deep-Sea Darkness Mask & Expanding Sonar Echolocation Ping ({tag})
export class SonarDarknessSystem {{
  constructor() {{
    this.pings = [];
    this.cooldown = 0;
  }}
  triggerPing(x, y, audio) {{
    if (this.cooldown > 0) return false;
    this.cooldown = 95;
    this.pings.push({{ x, y, r: 12, maxR: 540, alpha: 1.0 }});
    if (audio) audio.tone(1180, 0.32, "sine", 0.1, 640);
    return true;
  }}
  update(state, keys, audio) {{
    if (this.cooldown > 0) this.cooldown--;
    if ((keys.has("e") || keys.has(" ")) && this.cooldown <= 0) {{
      this.triggerPing(state.hero.x, state.hero.y, audio);
    }}
    this.pings = this.pings.filter((p) => {{
      p.r += 8.5;
      p.alpha = Math.max(0, 1.0 - p.r / p.maxR);
      // Mark hidden enemies and relics revealed as sonar ring sweeps over them!
      for (const en of state.enemies) {{
        if (en.alive && Math.abs(Math.hypot(en.x - p.x, en.y - p.y) - p.r) < 34) {{
          en.revealedTimer = 180;
        }}
      }}
      for (const item of (state.collectibles || [])) {{
        if (!item.collected && Math.abs(Math.hypot(item.x - p.x, item.y - p.y) - p.r) < 34) {{
          item.revealedTimer = 220;
        }}
      }}
      return p.r < p.maxR;
    }});
  }}
  render(ctx, W, H, state) {{
    // Expanding glowing sonar rings
    for (const p of this.pings) {{
      ctx.save();
      ctx.strokeStyle = `rgba(34, 211, 238, ${{p.alpha.toFixed(2)}})`;
      ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
    }}
    // Abyssal ambient darkness vignette centered around hero's headlamp
    const mask = ctx.createRadialGradient(state.hero.x, state.hero.y, 85, state.hero.x, state.hero.y, 440);
    mask.addColorStop(0, "rgba(0, 0, 0, 0)");
    mask.addColorStop(0.55, "rgba(2, 8, 22, 0.42)");
    mask.addColorStop(1, "rgba(1, 5, 16, 0.86)");
    ctx.fillStyle = mask;
    ctx.fillRect(0, 0, W, H);
  }}
}}
'''


def emit_system_oxygen_pressure_js(tag: str) -> str:
    return f'''// ECS System: Depth-Scaled Oxygen Gauge, Hull Pressure & Air Vent Replenishment ({tag})
export class OxygenPressureSystem {{
  constructor() {{
    this.oxygen = 100.0;
    this.depthMeters = 120;
  }}
  update(state, _keys, audio) {{
    const depthRatio = Math.max(0.1, state.hero.y / 640);
    this.depthMeters = Math.round(80 + depthRatio * 920 + state.levelIdx * 450);
    this.oxygen = Math.max(0, this.oxygen - (0.045 + depthRatio * 0.045));
    // Thermal air vents replenish O2 when hero hovers over them
    for (const vent of (state.airVents || [])) {{
      if (Math.hypot(state.hero.x - vent.x, state.hero.y - vent.y) < 58) {{
        this.oxygen = Math.min(100, this.oxygen + 0.85);
        if (state.frame % 18 === 0 && audio) audio.tone(520, 0.08, "sine", 0.04, 780);
      }}
    }}
    if (this.oxygen <= 0 && state.frame % 25 === 0) {{
      state.hero.hp = Math.max(0, state.hero.hp - 4);
      if (state.hero.hp <= 0) state.gameOver = true;
    }}
    state.hero.oxygen = this.oxygen;
    state.depthMeters = this.depthMeters;
  }}
  render(ctx, W, H, state) {{
    for (const vent of (state.airVents || [])) {{
      ctx.fillStyle = "rgba(56, 189, 248, 0.35)";
      for (let b = 0; b < 4; b++) {{
        const by = vent.y - ((state.frame * 1.4 + b * 24) % 90);
        ctx.beginPath(); ctx.arc(vent.x + Math.sin(state.frame * 0.08 + b) * 6, by, 4 + b, 0, Math.PI * 2); ctx.fill();
      }}
      ctx.fillStyle = "#0ea5e9"; ctx.fillRect(vent.x - 16, vent.y, 32, 12);
    }}
    // O2 Bar & Depth Readout
    ctx.fillStyle = "rgba(2, 6, 23, 0.84)"; ctx.fillRect(16, H - 62, 220, 20);
    ctx.fillStyle = this.oxygen > 30 ? "#38bdf8" : "#f43f5e";
    ctx.fillRect(18, H - 60, 216 * (this.oxygen / 100), 16);
    ctx.fillStyle = "#e0f2fe"; ctx.font = "bold 12px Consolas"; ctx.textAlign = "left";
    ctx.fillText(`O2 ${{Math.round(this.oxygen)}}% · DEPTH ${{this.depthMeters}}m`, 246, H - 48);
  }}
}}
'''


def emit_system_stealth_vision_js(tag: str) -> str:
    return f'''// ECS System: Rotating Camera Vision Cones, Laser Tripwires, Shadow Cloak & Terminal Hacking ({tag})
export class StealthHackingSystem {{
  constructor() {{
    this.alarmLevel = 0;
    this.cloakEnergy = 100;
    this.hackedCount = 0;
  }}
  update(state, keys, audio) {{
    const h = state.hero;
    // Shadow Cloak on Shift
    if (keys.has("shift") && this.cloakEnergy > 2) {{
      h.cloaked = true;
      this.cloakEnergy = Math.max(0, this.cloakEnergy - 0.75);
    }} else {{
      h.cloaked = false;
      this.cloakEnergy = Math.min(100, this.cloakEnergy + 0.35);
    }}

    // Rotating security cameras & guard vision cone detection
    let spotted = false;
    for (const cam of (state.cameras || [])) {{
      cam.angle = cam.baseAngle + Math.sin(state.frame * cam.speed + cam.phase) * cam.sweep;
      if (!h.cloaked) {{
        const dx = h.x - cam.x, dy = h.y - cam.y;
        const d = Math.hypot(dx, dy);
        if (d < cam.range) {{
          let diff = Math.atan2(dy, dx) - cam.angle;
          while (diff > Math.PI) diff -= Math.PI * 2;
          while (diff < -Math.PI) diff += Math.PI * 2;
          if (Math.abs(diff) < cam.fov * 0.5) spotted = true;
        }}
      }}
    }}
    // Pulsing laser tripwires
    for (const lz of (state.lasers || [])) {{
      lz.active = Math.floor(state.frame / 90 + lz.phase) % 2 === 0;
      if (lz.active && !h.cloaked) {{
        const dLine = Math.abs((lz.y2 - lz.y1) * h.x - (lz.x2 - lz.x1) * h.y + lz.x2 * lz.y1 - lz.y2 * lz.x1) / (Math.hypot(lz.y2 - lz.y1, lz.x2 - lz.x1) || 1);
        const withinBox = h.x >= Math.min(lz.x1, lz.x2) - 10 && h.x <= Math.max(lz.x1, lz.x2) + 10 && h.y >= Math.min(lz.y1, lz.y2) - 10 && h.y <= Math.max(lz.y1, lz.y2) + 10;
        if (withinBox && dLine < 14) spotted = true;
      }}
    }}
    if (spotted) {{
      this.alarmLevel = Math.min(100, this.alarmLevel + 1.8);
      if (state.frame % 15 === 0 && audio) audio.tone(880, 0.08, "sawtooth", 0.06, 440);
      if (this.alarmLevel >= 100) {{
        h.hp = Math.max(0, h.hp - 1.5);
        if (h.hp <= 0) state.gameOver = true;
      }}
    }} else {{
      this.alarmLevel = Math.max(0, this.alarmLevel - 0.45);
    }}

    // Hold E near encrypted server terminals to hack!
    let done = 0;
    for (const term of (state.terminals || [])) {{
      if (term.hacked) {{ done++; continue; }}
      if (Math.hypot(h.x - term.x, h.y - term.y) < 52 && (keys.has("e") || keys.has(" "))) {{
        term.progress = Math.min(100, term.progress + 1.6);
        if (state.frame % 10 === 0 && audio) audio.tone(620 + term.progress * 5, 0.06, "square", 0.04);
        if (term.progress >= 100) {{
          term.hacked = true;
          state.score += 500;
          state.popups.push({{ x: term.x, y: term.y - 24, text: "NODE DECRYPTED +500", life: 48, color: "#34d399" }});
          if (audio) audio.tone(980, 0.16, "triangle", 0.09, 1320);
          done++;
        }}
      }}
    }}
    this.hackedCount = done;
    state.allTerminalsHacked = (state.terminals || []).length > 0 && done >= state.terminals.length;
  }}
  render(ctx, W, H, state) {{
    // Render camera vision cones
    for (const cam of (state.cameras || [])) {{
      ctx.save();
      ctx.fillStyle = this.alarmLevel > 25 ? "rgba(239, 68, 68, 0.28)" : "rgba(250, 204, 21, 0.18)";
      ctx.beginPath();
      ctx.moveTo(cam.x, cam.y);
      ctx.arc(cam.x, cam.y, cam.range, cam.angle - cam.fov * 0.5, cam.angle + cam.fov * 0.5);
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = "#facc15"; ctx.beginPath(); ctx.arc(cam.x, cam.y, 7, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }}
    // Render laser tripwires
    for (const lz of (state.lasers || [])) {{
      ctx.strokeStyle = lz.active ? "#ef4444" : "rgba(239, 68, 68, 0.22)";
      ctx.lineWidth = lz.active ? 3 : 1;
      ctx.beginPath(); ctx.moveTo(lz.x1, lz.y1); ctx.lineTo(lz.x2, lz.y2); ctx.stroke();
    }}
    // Render hackable terminals + decryption ring
    for (const term of (state.terminals || [])) {{
      ctx.fillStyle = term.hacked ? "#10b981" : "#0284c7";
      ctx.strokeStyle = "#e0f2fe"; ctx.lineWidth = 2;
      ctx.fillRect(term.x - 16, term.y - 16, 32, 32); ctx.strokeRect(term.x - 16, term.y - 16, 32, 32);
      ctx.fillStyle = "#ffffff"; ctx.font = "bold 10px Consolas"; ctx.textAlign = "center";
      ctx.fillText(term.hacked ? "OK" : `${{Math.round(term.progress)}}%`, term.x, term.y + 4);
    }}
    // Cloak & Alarm HUD
    ctx.fillStyle = "rgba(2, 6, 23, 0.85)"; ctx.fillRect(16, H - 62, 230, 20);
    ctx.fillStyle = "#a855f7"; ctx.fillRect(18, H - 60, 226 * (this.cloakEnergy / 100), 16);
    ctx.fillStyle = this.alarmLevel > 40 ? "#ef4444" : "#34d399";
    ctx.font = "bold 12px Consolas"; ctx.textAlign = "left";
    ctx.fillText(`CLOAK ${{Math.round(this.cloakEnergy)}}% · ALERT ${{Math.round(this.alarmLevel)}}% · NODES ${{this.hackedCount}}/${{(state.terminals || []).length}}`, 256, H - 48);
  }}
}}
'''


def emit_system_tower_economy_js(tag: str) -> str:
    return f'''// ECS System: Gold Economy, Click-to-Build Siege/Defense Towers & Range Targeting ({tag})
export const TOWER_BLUEPRINTS = {{
  "1": {{ name: "Archer / Pulse Tower", cost: 60, range: 175, fireCd: 22, dmg: 14, splash: 0, slow: 0, color: "#38bdf8" }},
  "2": {{ name: "Catapult / Mortar", cost: 110, range: 230, fireCd: 54, dmg: 38, splash: 62, slow: 0, color: "#f59e0b" }},
  "3": {{ name: "Frost / EMP Ballista", cost: 85, range: 165, fireCd: 30, dmg: 10, splash: 0, slow: 70, color: "#a855f7" }},
}};

export class TowerDefenseSystem {{
  constructor() {{
    this.gold = 220;
    this.selectedType = "1";
    this.towers = [];
    this.shots = [];
  }}
  placeTowerAt(x, y, state, audio) {{
    const bp = TOWER_BLUEPRINTS[this.selectedType] || TOWER_BLUEPRINTS["1"];
    if (this.gold < bp.cost) {{
      state.popups.push({{ x, y: y - 14, text: `NEED ${{bp.cost}} GOLD`, life: 36, color: "#f43f5e" }});
      return false;
    }}
    // Prevent placing directly on another tower
    if (this.towers.some((t) => Math.hypot(t.x - x, t.y - y) < 38)) return false;
    this.gold -= bp.cost;
    this.towers.push({{ x, y, type: this.selectedType, cd: 0, ...bp }});
    state.popups.push({{ x, y: y - 18, text: `${{bp.name}} BUILT`, life: 40, color: bp.color }});
    if (audio) audio.tone(440, 0.12, "triangle", 0.08, 660);
    return true;
  }}
  update(state, keys, audio) {{
    if (keys.has("1")) this.selectedType = "1";
    if (keys.has("2")) this.selectedType = "2";
    if (keys.has("3")) this.selectedType = "3";
    state.gold = this.gold;
    for (const tw of this.towers) {{
      if (tw.cd > 0) {{ tw.cd--; continue; }}
      let target = null, bestProg = -1;
      for (const en of state.enemies) {{
        if (!en.alive) continue;
        if (Math.hypot(en.x - tw.x, en.y - tw.y) <= tw.range && (en.pathProg || 0) > bestProg) {{
          bestProg = en.pathProg || 0;
          target = en;
        }}
      }}
      if (target) {{
        tw.cd = tw.fireCd;
        const a = Math.atan2(target.y - tw.y, target.x - tw.x);
        this.shots.push({{ x: tw.x, y: tw.y, vx: Math.cos(a) * 11, vy: Math.sin(a) * 11, dmg: tw.dmg, splash: tw.splash, slow: tw.slow, color: tw.color, life: 48 }});
        if (audio) audio.tone(tw.splash ? 170 : 520, 0.07, tw.splash ? "sawtooth" : "triangle", 0.05, 120);
      }}
    }}
    this.shots = this.shots.filter((sh) => {{
      sh.x += sh.vx; sh.y += sh.vy; sh.life--;
      for (const en of state.enemies) {{
        if (!en.alive) continue;
        if (Math.hypot(en.x - sh.x, en.y - sh.y) < (en.boss ? 28 : 18)) {{
          if (sh.splash > 0) {{
            for (const oe of state.enemies) {{
              if (oe.alive && Math.hypot(oe.x - sh.x, oe.y - sh.y) <= sh.splash) {{
                oe.hp -= sh.dmg;
                if (oe.hp <= 0) {{ oe.alive = false; this.gold += oe.boss ? 180 : 28; state.score += oe.boss ? 1500 : 120; }}
              }}
            }}
          }} else {{
            en.hp -= sh.dmg;
            if (sh.slow > 0) en.slowTimer = sh.slow;
            if (en.hp <= 0) {{ en.alive = false; this.gold += en.boss ? 180 : 28; state.score += en.boss ? 1500 : 120; }}
          }}
          for (let k = 0; k < 7; k++) state.particles.push({{ x: sh.x, y: sh.y, vx: (Math.random() - 0.5) * 4, vy: (Math.random() - 0.5) * 4, r: 3, life: 16, color: sh.color }});
          return false;
        }}
      }}
      return sh.life > 0;
    }});
  }}
  render(ctx, W, H, _state) {{
    for (const tw of this.towers) {{
      ctx.save();
      ctx.strokeStyle = "rgba(148, 163, 184, 0.14)"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(tw.x, tw.y, tw.range, 0, Math.PI * 2); ctx.stroke();
      ctx.fillStyle = "#1e293b"; ctx.strokeStyle = tw.color; ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.roundRect(tw.x - 16, tw.y - 16, 32, 32, 6); ctx.fill(); ctx.stroke();
      ctx.fillStyle = tw.color; ctx.beginPath(); ctx.arc(tw.x, tw.y, 7, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }}
    for (const sh of this.shots) {{
      ctx.fillStyle = sh.color;
      ctx.beginPath(); ctx.arc(sh.x, sh.y, sh.splash ? 6.5 : 4, 0, Math.PI * 2); ctx.fill();
    }}
    const sel = TOWER_BLUEPRINTS[this.selectedType];
    ctx.fillStyle = "rgba(2, 6, 23, 0.86)"; ctx.fillRect(16, H - 62, 510, 22);
    ctx.fillStyle = "#fde047"; ctx.font = "bold 12px Consolas"; ctx.textAlign = "left";
    ctx.fillText(`GOLD: ${{this.gold}} · [1] Archer(60) [2] Catapult(110) [3] Frost(85) · ACTIVE: ${{sel.name}} (Click to build!)`, 24, H - 47);
  }}
}}
'''


def emit_system_web_pendulum_js(tag: str) -> str:
    return f'''// ECS System: Pendulum Web-Swing / Grapple Rope Physics ({tag})
export class WebPendulumSystem {{
  toggleWeb(hero, anchors, audio) {{
    if (hero.web) {{
      hero.vx *= 1.22;
      hero.vy = Math.min(hero.vy - 4.0, -9.5);
      hero.web = null;
      hero.jumpsLeft = 1;
      if (audio) audio.tone(860, 0.11, "triangle", 0.08, 280);
      return;
    }}
    let best = null, bestD = 470;
    for (const an of (anchors || [])) {{
      const d = Math.hypot(an.x - hero.x, an.y - hero.y);
      if (d < bestD && d > 44 && an.y < hero.y + 30) {{ bestD = d; best = an; }}
    }}
    if (best) {{
      hero.web = {{ ax: best.x, ay: best.y, len: Math.max(95, Math.min(265, bestD * 0.92)) }};
      hero.onGround = false;
      hero.vx += (hero.facing || 1) * 3.8;
      if (audio) audio.tone(880, 0.11, "triangle", 0.08, 300);
    }}
  }}
  applyConstraint(hero) {{
    if (!hero.web) return;
    const dx = hero.x - hero.web.ax, dy = hero.y - hero.web.ay;
    const dist = Math.hypot(dx, dy) || 1;
    if (dist > hero.web.len) {{
      const nx = dx / dist, ny = dy / dist;
      hero.x = hero.web.ax + nx * hero.web.len;
      hero.y = hero.web.ay + ny * hero.web.len;
      const rv = hero.vx * nx + hero.vy * ny;
      if (rv > 0) {{ hero.vx -= rv * nx; hero.vy -= rv * ny; }}
    }}
    hero.vx *= 0.994;
  }}
  render(ctx, hero, anchors) {{
    for (const an of (anchors || [])) {{
      ctx.strokeStyle = "rgba(248, 250, 252, 0.32)"; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(an.x, an.y, 7, 0, Math.PI * 2); ctx.stroke();
    }}
    if (hero.web) {{
      ctx.strokeStyle = "#f8fafc"; ctx.lineWidth = 2.5;
      ctx.beginPath(); ctx.moveTo(hero.x, hero.y - 12); ctx.lineTo(hero.web.ax, hero.web.ay); ctx.stroke();
    }}
  }}
}}
'''


def emit_system_melee_combos_js(tag: str) -> str:
    return f'''// ECS System: 3-Hit Melee Combo Chain, Heavy Launcher, Zip-Strike & Spider-Sense Counter ({tag})
export class MeleeComboSystem {{
  trigger(hero, kind, enemies, state, audio) {{
    if (hero.attackTimer > 0) return;
    hero.hitIds = new Set();
    if (kind === "light") {{
      hero.comboStep = hero.comboTimer > 0 ? ((hero.comboStep % 3) + 1) : 1;
      hero.comboTimer = 32;
      hero.attackKind = hero.comboStep === 3 ? "uppercut" : `punch_${{hero.comboStep}}`;
      hero.attackTimer = hero.comboStep === 3 ? 16 : 11;
      hero.vx += hero.facing * 3.0;
      if (audio) audio.tone(180 + hero.comboStep * 75, 0.09, "square", 0.09, 70);
    }} else if (kind === "heavy") {{
      hero.attackKind = "heavy_kick";
      hero.attackTimer = 18;
      hero.vx += hero.facing * 5.0;
      if (audio) audio.tone(130, 0.16, "sawtooth", 0.11, 45);
    }} else if (kind === "zip") {{
      let tgt = null, bestD = 540;
      for (const en of enemies) {{
        if (!en.alive) continue;
        const d = Math.hypot(en.x - hero.x, en.y - hero.y);
        if (d < bestD) {{ bestD = d; tgt = en; }}
      }}
      if (tgt) {{
        hero.facing = tgt.x >= hero.x ? 1 : -1;
        hero.zipTarget = tgt;
        hero.zipTimer = 14;
        hero.attackKind = "web_zip_strike";
        hero.attackTimer = 18;
        hero.web = null;
        if (audio) audio.tone(440, 0.16, "sine", 0.09, 1180);
        state.popups.push({{ x: hero.x, y: hero.y - 38, text: "ZIP STRIKE!", life: 32, color: "#38bdf8" }});
      }}
    }}
  }}
  resolveHits(hero, enemies, state, audio) {{
    if (hero.attackTimer <= 3) return;
    const reach = hero.attackKind === "heavy_kick" || hero.attackKind === "web_zip_strike" ? 76 : 60;
    const hx = hero.x + hero.facing * (reach * 0.55);
    const dmg = hero.attackKind === "uppercut" ? 28 : (hero.attackKind === "heavy_kick" || hero.attackKind === "web_zip_strike" ? 34 : 18);
    for (const en of enemies) {{
      if (!en.alive || (hero.hitIds && hero.hitIds.has(en.id))) continue;
      if (Math.abs(en.x - hx) < reach * 0.75 && Math.abs(en.y - hero.y) < 58) {{
        if (hero.hitIds) hero.hitIds.add(en.id);
        en.hp -= dmg;
        en.stunTimer = 18;
        en.vx = hero.facing * 7.5;
        state.comboCount = (state.comboCount || 0) + 1;
        state.comboDecay = 150;
        state.score += dmg * 10 * Math.min(8, Math.max(1, state.comboCount));
        state.hitstop = 3;
        state.shake = 7;
        state.popups.push({{ x: en.x, y: en.y - 32, text: `${{dmg}}!`, life: 30, color: "#fde047" }});
        if (en.hp <= 0) {{
          en.alive = false;
          state.score += en.boss ? 2500 : 350;
          state.popups.push({{ x: en.x, y: en.y - 50, text: en.boss ? "BOSS K.O.!" : "K.O.!", life: 48, color: "#34d399" }});
          if (audio) audio.tone(110, 0.22, "sawtooth", 0.1, 40);
        }}
      }}
    }}
  }}
}}
'''


def emit_system_sonic_shockwave_js(label: str, color: str, tag: str) -> str:
    return f'''// ECS System: Radial Shockwave Special — {label} ({tag})
export class RadialShockwaveSystem {{
  constructor() {{ this.cooldown = 0; this.pulse = 0; this.label = {label!r}; this.color = {color!r}; }}
  trigger(state, audio) {{
    if (this.cooldown > 0 || state.gameOver) return false;
    this.cooldown = 200;
    this.pulse = 38;
    state.shake = 12;
    if (state.enemyBullets) state.enemyBullets = [];
    if (audio) audio.tone(210, 0.26, "triangle", 0.11, 780);
    for (const en of (state.enemies || [])) {{
      if (!en.alive) continue;
      const hx = state.hero.wx !== undefined ? state.hero.wx : state.hero.x;
      const hy = state.hero.wz !== undefined ? state.hero.wz : state.hero.y;
      const ex = en.wx !== undefined ? en.wx : en.x;
      const ey = en.wz !== undefined ? en.wz : en.y;
      const rad = state.hero.wz !== undefined ? 64 : 260;
      if (Math.hypot(ex - hx, ey - hy) < rad) {{
        en.hp -= 4;
        if (en.hp <= 0) {{ en.alive = false; state.score += en.boss ? 2500 : 220; }}
      }}
    }}
    state.popups.push({{ x: state.hero.x || 560, y: (state.hero.y || 420) - 34, text: `${{this.label.toUpperCase()}}!`, life: 42, color: this.color }});
    return true;
  }}
  update(state, keys, audio) {{
    if (this.cooldown > 0) this.cooldown--;
    if (this.pulse > 0) this.pulse--;
    if (keys.has("e") && this.cooldown <= 0) this.trigger(state, audio);
    state.hero.specialPulse = this.pulse;
    state.hero.specialCd = this.cooldown;
  }}
  render(ctx, W, H, state) {{
    if (this.pulse > 0 && state.hero.x !== undefined) {{
      ctx.save();
      ctx.strokeStyle = this.color;
      ctx.globalAlpha = this.pulse / 38;
      ctx.lineWidth = 4;
      ctx.beginPath(); ctx.arc(state.hero.x, state.hero.y, (38 - this.pulse) * 7.5, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
    }}
    ctx.fillStyle = this.color; ctx.font = "bold 12px Consolas"; ctx.textAlign = "right";
    const rdy = this.cooldown <= 0 ? `${{this.label}} [E]: READY` : `${{this.label}} [E]: ${{Math.ceil(this.cooldown / 60)}}s`;
    ctx.fillText(rdy, W - 16, H - 48);
  }}
}}
'''


def emit_system_upgrade_atmosphere_js(weather: str, accent: str, edition: int, seed: int, tag: str) -> str:
    zones = [f"Sector-{chr(65 + ((seed + i * 5) % 26))}{i + edition}" for i in range(16)]
    upgrades = [
        {"id": f"u_{tag}_{k}", "name": nm, "cost": 450 + k * 400, "mult": round(1.15 + k * 0.2, 2)}
        for k, nm in enumerate(("Overclock Core", "Kinetic Amplifier", "Aegis Matrix", "Reflex Thrusters", "Apex Protocol"))
    ]
    return f'''// ECS System: Atmospheric Weather Shader, Live 5-Tier Upgrade Tree & Boss HUD ({weather} · {tag})
export class UpgradeAtmosphereSystem {{
  constructor() {{
    this.weather = {weather!r};
    this.accent = {accent!r};
    this.edition = {edition};
    this.seed = {seed};
    this.sectors = {json.dumps(zones)};
    this.upgrades = {json.dumps(upgrades)};
    this.unlocked = new Set();
    this.motes = Array.from({{ length: 44 }}, (_, i) => ({{
      x: (i * 97 + {seed}) % 1120,
      y: (i * 53 + {seed}) % 640,
      vx: this.weather === "sand_squall" ? -4.0 : (this.weather === "neon_rain" ? -1.2 : 0.45),
      vy: this.weather === "bioluminescent_spores" || this.weather === "ember_ash" ? -1.1 : 3.8,
      r: 1.5 + (i % 3),
    }}));
  }}
  update(state) {{
    for (const u of this.upgrades) {{
      if (state.score >= u.cost && !this.unlocked.has(u.id)) {{
        this.unlocked.add(u.id);
        state.popups.push({{ x: 560, y: 120, text: `UNLOCKED: ${{u.name}}`, life: 56, color: this.accent }});
      }}
    }}
  }}
  render(ctx, W, H, state) {{
    ctx.save();
    ctx.fillStyle = this.accent;
    ctx.strokeStyle = this.accent;
    ctx.globalAlpha = 0.26;
    for (const m of this.motes) {{
      m.x = (m.x + m.vx + W) % W;
      m.y = (m.y + m.vy + H) % H;
      if (this.weather === "neon_rain") {{
        ctx.beginPath(); ctx.moveTo(m.x, m.y); ctx.lineTo(m.x + m.vx * 3, m.y + m.vy * 3); ctx.stroke();
      }} else {{
        ctx.beginPath(); ctx.arc(m.x, m.y, m.r, 0, Math.PI * 2); ctx.fill();
      }}
    }}
    ctx.globalAlpha = 0.9;
    ctx.font = "bold 11px Consolas"; ctx.textAlign = "right";
    ctx.fillText(`ED.v${{this.edition}} · ${{this.weather.toUpperCase()}} · UPGRADES ${{this.unlocked.size}}/${{this.upgrades.length}}`, W - 16, 20);
    // Active Boss Bar if any Boss entity is alive
    const boss = (state.enemies || []).find((e) => e.boss && e.alive);
    if (boss) {{
      ctx.fillStyle = "rgba(15, 23, 42, 0.85)"; ctx.fillRect(W * 0.25, 16, W * 0.5, 24);
      ctx.fillStyle = "#ef4444"; ctx.fillRect(W * 0.25 + 3, 19, (W * 0.5 - 6) * Math.max(0, boss.hp / boss.maxHp), 18);
      ctx.fillStyle = "#ffffff"; ctx.font = "bold 12px Consolas"; ctx.textAlign = "center";
      ctx.fillText(`BOSS: ${{boss.name || "APEX GUARDIAN"}}`, W * 0.5, 32);
    }}
    ctx.restore();
  }}
}}
'''


__all__ = [
    "emit_system_melee_combos_js",
    "emit_system_oxygen_pressure_js",
    "emit_system_sonar_darkness_js",
    "emit_system_sonic_shockwave_js",
    "emit_system_stealth_vision_js",
    "emit_system_tower_economy_js",
    "emit_system_upgrade_atmosphere_js",
    "emit_system_web_pendulum_js",
    "synthesize_rig_js",
]
