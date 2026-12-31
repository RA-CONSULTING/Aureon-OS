"""Interactive Simulation, Physics, Quantum & Desktop App Kernels for Aureon-OS.

Pure-stdlib Python synthesis kernels producing Stage-0 AST-audited, Test-Pilot-verified
headless models paired with interactive 60 FPS `tkinter` desktop windows (`launch_gui_window`):
  - `solar_system_simulation` -> `SolarSystemSimulation` (Keplerian 8-planet + Moon + Saturn rings)
  - `physics_sandbox_simulation` -> `PendulumSimulation` / `PhysicsSandboxSimulation`
  - `game_of_life_simulation` -> `GameOfLifeSimulation` (Conway B3/S23 + glider/pulsar presets)
  - `quantum_bell_state_simulation` -> `BellStateSimulation` (2-qubit Hadamard + CNOT simulator)
  - `interactive_calculator_app` -> `CalculatorApp` (zero-`eval` safe AST scientific calculator GUI)
  - `dynamic_interactive_simulation` -> live-knowledge-grounded custom interactive visualizer

Observation-only (`orders=0`, zero external cloud LLMs, zero forbidden imports).
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple


def _build_solar_system_code(target_cls: str = "SolarSystemSimulation") -> str:
    return f'''from dataclasses import dataclass, field
import math
from typing import Dict, List, Tuple


@dataclass
class CelestialBody:
    name: str
    semi_major_au: float
    eccentricity: float
    period_days: float
    radius_px: int
    color: str
    angle_rad: float = 0.0
    has_rings: bool = False
    moons: int = 0


DEFAULT_PLANETS: List[Tuple[str, float, float, float, int, str, float, bool, int]] = [
    ("Mercury", 0.387, 0.206, 87.97, 4, "#a8a29e", 0.4, False, 0),
    ("Venus", 0.723, 0.007, 224.70, 6, "#fde68a", 1.7, False, 0),
    ("Earth", 1.000, 0.017, 365.256, 7, "#38bdf8", 0.0, False, 1),
    ("Mars", 1.524, 0.093, 686.98, 5, "#ef4444", 2.4, False, 2),
    ("Jupiter", 5.204, 0.049, 4332.59, 13, "#f59e0b", 3.6, False, 95),
    ("Saturn", 9.582, 0.057, 10759.22, 11, "#fcd34d", 5.0, True, 146),
    ("Uranus", 19.201, 0.046, 30688.5, 8, "#67e8f9", 1.1, True, 28),
    ("Neptune", 30.047, 0.009, 60182.0, 8, "#60a5fa", 4.3, False, 16),
]


@dataclass
class {target_cls}:
    """Keplerian Solar System orbital mechanics engine + interactive 60 FPS tkinter GUI."""

    day: float = 0.0
    moon_angle_rad: float = 0.0
    bodies: List[CelestialBody] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.bodies:
            self.bodies = [
                CelestialBody(
                    name=nm,
                    semi_major_au=a,
                    eccentricity=e,
                    period_days=p,
                    radius_px=r,
                    color=col,
                    angle_rad=ang,
                    has_rings=rings,
                    moons=m_cnt,
                )
                for nm, a, e, p, r, col, ang, rings, m_cnt in DEFAULT_PLANETS
            ]

    def get_body(self, name: str) -> CelestialBody:
        low = name.strip().lower()
        for b in self.bodies:
            if b.name.lower() == low:
                return b
        raise KeyError(f"Unknown planet: {{name}}")

    def step(self, dt_days: float = 1.0) -> Dict[str, float]:
        """Advance all planetary orbits and Earth's Moon by `dt_days` Julian days."""
        dt = float(dt_days)
        self.day += dt
        two_pi = 2.0 * math.pi
        for b in self.bodies:
            b.angle_rad = (b.angle_rad + two_pi * (dt / b.period_days)) % two_pi
        self.moon_angle_rad = (self.moon_angle_rad + two_pi * (dt / 27.3217)) % two_pi
        ex, ey = self.planet_position("Earth")
        return {{"day": round(self.day, 3), "earth_x_au": round(ex, 5), "earth_y_au": round(ey, 5)}}

    def planet_position(self, name: str) -> Tuple[float, float]:
        """Return heliocentric `(x_au, y_au)` on the body's Keplerian ellipse."""
        b = self.get_body(name)
        r = (b.semi_major_au * (1.0 - b.eccentricity ** 2)) / (
            1.0 + b.eccentricity * math.cos(b.angle_rad)
        )
        return (r * math.cos(b.angle_rad), r * math.sin(b.angle_rad))

    def orbital_velocity_kms(self, name: str) -> float:
        """Vis-viva mean orbital speed in km/s (`v = 29.7847 / sqrt(a)`)."""
        b = self.get_body(name)
        return round(29.7847 / math.sqrt(b.semi_major_au), 3)

    def kepler_ratio(self, name: str) -> float:
        """Verify Kepler's Third Law: `T_years^2 / a_au^3` (should be ~1.000)."""
        b = self.get_body(name)
        t_years = b.period_days / 365.256
        return (t_years ** 2) / (b.semi_major_au ** 3)

    def render_ascii(self, width: int = 33, height: int = 15) -> str:
        """Render a compact log-scaled top-down ASCII map of the Solar System."""
        grid = [[" " for _ in range(width)] for _ in range(height)]
        cx, cy = width // 2, height // 2
        grid[cy][cx] = "*"
        max_log = math.log1p(31.0)
        for b in self.bodies:
            x_au, y_au = self.planet_position(b.name)
            dist = math.hypot(x_au, y_au)
            ang = math.atan2(y_au, x_au)
            scaled = math.log1p(dist) / max_log
            gx = int(round(cx + math.cos(ang) * scaled * (cx - 1)))
            gy = int(round(cy + math.sin(ang) * scaled * (cy - 1)))
            if 0 <= gx < width and 0 <= gy < height and (gx, gy) != (cx, cy):
                grid[gy][gx] = b.name[0]
        header = f"SOLAR SYSTEM  DAY:{{self.day:7.1f}}  PLANETS:{{len(self.bodies)}}"
        border = "+" + "-" * width + "+"
        rows = [border] + ["|" + "".join(r) + "|" for r in grid] + [border]
        return header + "\\n" + "\\n".join(rows)

    def simulate_demo(self, steps: int = 30, dt_days: float = 10.0) -> Dict[str, object]:
        for _ in range(max(1, int(steps))):
            self.step(dt_days)
        return {{
            "day": round(self.day, 2),
            "planets": len(self.bodies),
            "earth_kepler_ratio": round(self.kepler_ratio("Earth"), 4),
            "earth_pos_au": tuple(round(v, 4) for v in self.planet_position("Earth")),
            "ascii": self.render_ascii(),
        }}


def launch_gui_window() -> None:
    """Open an interactive 60 FPS tkinter Solar System Orrery window."""
    import random
    import tkinter as tk

    W, H = 960, 680
    cx, cy = W // 2, H // 2 + 12
    sim = {target_cls}()
    rng = random.Random(42)

    root = tk.Tk()
    root.title("Aureon-OS — Interactive Solar System Simulation")
    root.configure(bg="#030712")
    root.resizable(False, False)

    canvas = tk.Canvas(root, width=W, height=H, bg="#030712", highlightthickness=0)
    canvas.pack()

    stars = [
        (rng.randint(0, W), rng.randint(44, H), rng.choice(["#475569", "#94a3b8", "#e2e8f0"]), rng.choice([1, 1, 2]))
        for _ in range(180)
    ]
    asteroids = [
        (rng.uniform(2.2, 3.3), rng.uniform(0.0, 2.0 * math.pi), rng.uniform(0.0008, 0.0018))
        for _ in range(110)
    ]
    trails: Dict[str, List[Tuple[float, float]]] = {{b.name: [] for b in sim.bodies}}
    state = {{
        "paused": False,
        "days_per_sec": 45.0,
        "zoom": 1.0,
        "show_trails": True,
        "show_labels": True,
        "selected": "Earth",
    }}
    planet_screen_pos: Dict[str, Tuple[float, float, int]] = {{}}

    def au_to_px(r_au: float) -> float:
        max_r = min(W, H) * 0.44 * state["zoom"]
        return 34.0 * state["zoom"] + (math.log1p(r_au * 2.2) / math.log1p(31.0 * 2.2)) * (max_r - 34.0 * state["zoom"])

    def on_key(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k == "space":
            state["paused"] = not state["paused"]
        elif k in ("plus", "equal", "up"):
            state["days_per_sec"] = min(1200.0, state["days_per_sec"] * 1.4)
        elif k in ("minus", "underscore", "down"):
            state["days_per_sec"] = max(1.0, state["days_per_sec"] / 1.4)
        elif k == "t":
            state["show_trails"] = not state["show_trails"]
            if not state["show_trails"]:
                for tq in trails.values():
                    tq.clear()
        elif k == "l":
            state["show_labels"] = not state["show_labels"]
        elif k == "z":
            state["zoom"] = min(1.8, state["zoom"] * 1.15)
        elif k == "x":
            state["zoom"] = max(0.6, state["zoom"] / 1.15)
        elif k == "r":
            sim.day = 0.0
            sim.bodies.clear()
            sim.__post_init__()
            for tq in trails.values():
                tq.clear()
        elif k == "escape":
            root.destroy()

    def on_click(ev: tk.Event) -> None:
        best_name = state["selected"]
        best_d = 36.0
        for nm, (px, py, _r) in planet_screen_pos.items():
            d = math.hypot(ev.x - px, ev.y - py)
            if d < best_d:
                best_d = d
                best_name = nm
        state["selected"] = best_name

    root.bind("<KeyPress>", on_key)
    canvas.bind("<Button-1>", on_click)

    def tick() -> None:
        if not state["paused"]:
            dt_days = state["days_per_sec"] / 60.0
            sim.step(dt_days)
            for idx, (a_au, ang, spd) in enumerate(asteroids):
                asteroids[idx] = (a_au, (ang + spd * dt_days) % (2.0 * math.pi), spd)

        canvas.delete("all")
        for sx, sy, col, sz in stars:
            canvas.create_oval(sx, sy, sx + sz, sy + sz, fill=col, outline="")

        # Orbital tracks
        for b in sim.bodies:
            rad = au_to_px(b.semi_major_au)
            canvas.create_oval(
                cx - rad, cy - rad, cx + rad, cy + rad,
                outline="#1e293b" if b.name != state["selected"] else "#38bdf8",
                width=1 if b.name != state["selected"] else 2,
            )

        # Asteroid belt between Mars and Jupiter
        for a_au, ang, _spd in asteroids:
            ar = au_to_px(a_au)
            ax = cx + math.cos(ang) * ar
            ay = cy + math.sin(ang) * ar
            canvas.create_rectangle(ax, ay, ax + 1.5, ay + 1.5, fill="#64748b", outline="")

        # Glowing Sun
        for g_r, g_col in ((30, "#451a03"), (22, "#b45309"), (16, "#f59e0b"), (11, "#fef08a")):
            canvas.create_oval(cx - g_r, cy - g_r, cx + g_r, cy + g_r, fill=g_col, outline="")

        # Planets + trails + rings + Earth's Moon
        planet_screen_pos.clear()
        for b in sim.bodies:
            x_au, y_au = sim.planet_position(b.name)
            r_au = math.hypot(x_au, y_au)
            ang = math.atan2(y_au, x_au)
            sr = au_to_px(r_au)
            px = cx + math.cos(ang) * sr
            py = cy + math.sin(ang) * sr
            planet_screen_pos[b.name] = (px, py, b.radius_px)

            if state["show_trails"]:
                tq = trails[b.name]
                tq.append((px, py))
                if len(tq) > 55:
                    tq.pop(0)
                if len(tq) >= 2:
                    flat = [coord for pt in tq for coord in pt]
                    canvas.create_line(*flat, fill=b.color, width=1)

            if b.has_rings:
                canvas.create_oval(
                    px - b.radius_px * 1.9, py - b.radius_px * 0.7,
                    px + b.radius_px * 1.9, py + b.radius_px * 0.7,
                    outline="#fde68a", width=2,
                )
            canvas.create_oval(
                px - b.radius_px, py - b.radius_px,
                px + b.radius_px, py + b.radius_px,
                fill=b.color,
                outline="#ffffff" if b.name == state["selected"] else "",
                width=2 if b.name == state["selected"] else 0,
            )
            if b.name == "Earth":
                mx = px + math.cos(sim.moon_angle_rad) * 14
                my = py + math.sin(sim.moon_angle_rad) * 14
                canvas.create_oval(mx - 2, my - 2, mx + 2, my + 2, fill="#e2e8f0", outline="")
            if state["show_labels"]:
                canvas.create_text(
                    px, py - b.radius_px - 9, text=b.name,
                    fill="#f8fafc" if b.name == state["selected"] else "#94a3b8",
                    font=("Consolas", 9, "bold" if b.name == state["selected"] else "normal"),
                )

        # HUD top & selected planet telemetry card
        canvas.create_rectangle(0, 0, W, 38, fill="#0f172a", outline="")
        yr = sim.day / 365.256
        status = "PAUSED" if state["paused"] else f"{{state['days_per_sec']:.0f}} d/s"
        canvas.create_text(
            14, 19, anchor="w",
            text=f"SOLAR SYSTEM ORRERY   DAY {{sim.day:8.1f}}  ({{yr:5.2f}} yr)   SPEED: {{status}}",
            fill="#f8fafc", font=("Consolas", 11, "bold"),
        )
        canvas.create_text(
            W - 14, 19, anchor="e",
            text="Click Planet · Space:Pause · +/-:Speed · T:Trails · L:Labels · Z/X:Zoom · R:Reset · Esc:Quit",
            fill="#94a3b8", font=("Consolas", 9),
        )
        sel = sim.get_body(state["selected"])
        sx_au, sy_au = sim.planet_position(sel.name)
        dist_now = math.hypot(sx_au, sy_au)
        canvas.create_rectangle(14, H - 76, 390, H - 14, fill="#0f172a", outline="#38bdf8", width=1)
        canvas.create_text(
            24, H - 56, anchor="w",
            text=f"SELECTED: {{sel.name.upper()}}  (a={{sel.semi_major_au:.3f}} AU, e={{sel.eccentricity:.3f}}, moons={{sel.moons}})",
            fill="#38bdf8", font=("Consolas", 10, "bold"),
        )
        canvas.create_text(
            24, H - 32, anchor="w",
            text=f"r={{dist_now:.3f}} AU · v={{sim.orbital_velocity_kms(sel.name):.2f}} km/s · T={{sel.period_days:.1f}}d · T^2/a^3={{sim.kepler_ratio(sel.name):.4f}}",
            fill="#e2e8f0", font=("Consolas", 9),
        )
        root.after(16, tick)

    root.after(16, tick)
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def _build_pendulum_code(target_cls: str = "PendulumSimulation") -> str:
    return f'''from dataclasses import dataclass
import math
from typing import Dict, Tuple


@dataclass
class {target_cls}:
    """Nonlinear damped pendulum ODE simulator + 60 FPS interactive tkinter canvas."""

    length_m: float = 1.8
    gravity: float = 9.80665
    damping: float = 0.015
    theta_rad: float = 1.15
    omega_rad_s: float = 0.0
    mass_kg: float = 1.0
    time_s: float = 0.0

    def step(self, dt: float = 0.016) -> Dict[str, float]:
        """Advance one symplectic RK2 step of the nonlinear pendulum equation."""
        h = float(dt)
        acc1 = -(self.gravity / self.length_m) * math.sin(self.theta_rad) - self.damping * self.omega_rad_s
        mid_theta = self.theta_rad + 0.5 * h * self.omega_rad_s
        mid_omega = self.omega_rad_s + 0.5 * h * acc1
        acc2 = -(self.gravity / self.length_m) * math.sin(mid_theta) - self.damping * mid_omega
        self.theta_rad += h * mid_omega
        self.omega_rad_s += h * acc2
        self.time_s += h
        return {{
            "time_s": round(self.time_s, 4),
            "theta_rad": round(self.theta_rad, 5),
            "omega_rad_s": round(self.omega_rad_s, 5),
            "energy_j": round(self.total_energy_j(), 5),
        }}

    def bob_position(self) -> Tuple[float, float]:
        return (self.length_m * math.sin(self.theta_rad), self.length_m * math.cos(self.theta_rad))

    def total_energy_j(self) -> float:
        ke = 0.5 * self.mass_kg * ((self.length_m * self.omega_rad_s) ** 2)
        pe = self.mass_kg * self.gravity * self.length_m * (1.0 - math.cos(self.theta_rad))
        return ke + pe

    def small_angle_period_s(self) -> float:
        return 2.0 * math.pi * math.sqrt(self.length_m / self.gravity)

    def render_ascii(self) -> str:
        x, y = self.bob_position()
        return (
            f"PENDULUM t={{self.time_s:.2f}}s theta={{math.degrees(self.theta_rad):+.1f}}deg "
            f"pos=({{x:+.2f}}m, {{y:.2f}}m) E={{self.total_energy_j():.3f}}J"
        )

    def simulate_demo(self, steps: int = 60) -> Dict[str, float]:
        for _ in range(max(1, int(steps))):
            self.step(0.02)
        return {{"time_s": round(self.time_s, 3), "energy_j": round(self.total_energy_j(), 4)}}


def launch_gui_window() -> None:
    """Open an interactive 60 FPS tkinter Pendulum Physics Simulator."""
    import tkinter as tk

    W, H = 760, 560
    px, py = W // 2, 110
    scale = 175.0
    sim = {target_cls}()
    trail: list[tuple[float, float]] = []
    state = {{"paused": False}}

    root = tk.Tk()
    root.title("Aureon-OS — Nonlinear Pendulum Physics Simulation")
    root.configure(bg="#090d1a")
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=W, height=H, bg="#090d1a", highlightthickness=0)
    canvas.pack()

    def on_key(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k == "space":
            state["paused"] = not state["paused"]
        elif k == "r":
            sim.theta_rad, sim.omega_rad_s, sim.time_s = 1.15, 0.0, 0.0
            trail.clear()
        elif k == "escape":
            root.destroy()

    def on_click(ev: tk.Event) -> None:
        sim.theta_rad = math.atan2(ev.x - px, max(10.0, ev.y - py))
        sim.omega_rad_s = 0.0
        trail.clear()

    root.bind("<KeyPress>", on_key)
    canvas.bind("<Button-1>", on_click)

    def tick() -> None:
        if not state["paused"]:
            sim.step(0.016)
        bx = px + sim.length_m * scale * math.sin(sim.theta_rad)
        by = py + sim.length_m * scale * math.cos(sim.theta_rad)
        trail.append((bx, by))
        if len(trail) > 90:
            trail.pop(0)
        canvas.delete("all")
        canvas.create_rectangle(0, 0, W, 38, fill="#111827", outline="")
        canvas.create_text(
            14, 19, anchor="w",
            text=f"PENDULUM   t={{sim.time_s:5.2f}}s   angle={{math.degrees(sim.theta_rad):+6.1f}}deg   E={{sim.total_energy_j():.3f}} J",
            fill="#f8fafc", font=("Consolas", 11, "bold"),
        )
        canvas.create_text(W - 14, 19, anchor="e", text="Click:Set Angle · Space:Pause · R:Reset · Esc:Quit", fill="#94a3b8", font=("Consolas", 9))
        if len(trail) >= 2:
            canvas.create_line(*[c for pt in trail for c in pt], fill="#38bdf8", width=2)
        canvas.create_line(px, py, bx, by, fill="#e2e8f0", width=3)
        canvas.create_oval(px - 6, py - 6, px + 6, py + 6, fill="#f59e0b", outline="")
        canvas.create_oval(bx - 16, by - 16, bx + 16, by + 16, fill="#38bdf8", outline="#f8fafc", width=2)
        root.after(16, tick)

    root.after(16, tick)
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def _build_physics_sandbox_code(target_cls: str = "PhysicsSandboxSimulation") -> str:
    return f'''from dataclasses import dataclass, field
import math
import random
from typing import Dict, List


@dataclass
class Ball:
    x: float
    y: float
    vx: float
    vy: float
    radius: float = 14.0
    color: str = "#38bdf8"


@dataclass
class {target_cls}:
    """2D bouncing-ball gravity & elastic-collision physics sandbox + 60 FPS tkinter GUI."""

    width: float = 760.0
    height: float = 520.0
    gravity: float = 540.0
    restitution: float = 0.86
    time_s: float = 0.0
    balls: List[Ball] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.balls:
            palette = ("#38bdf8", "#f59e0b", "#34d399", "#f472b6", "#a78bfa")
            for idx, col in enumerate(palette):
                self.balls.append(
                    Ball(x=130.0 + idx * 120.0, y=90.0 + (idx % 3) * 40.0, vx=95.0 - idx * 35.0, vy=-20.0 * idx, color=col)
                )

    def spawn_ball(self, x: float, y: float, vx: float = 120.0, vy: float = -80.0, color: str = "#38bdf8") -> Ball:
        b = Ball(x=float(x), y=float(y), vx=float(vx), vy=float(vy), color=color)
        self.balls.append(b)
        return b

    def step(self, dt: float = 0.016) -> Dict[str, float]:
        h = float(dt)
        self.time_s += h
        for b in self.balls:
            b.vy += self.gravity * h
            b.x += b.vx * h
            b.y += b.vy * h
            if b.x - b.radius < 0.0:
                b.x = b.radius
                b.vx = abs(b.vx) * self.restitution
            elif b.x + b.radius > self.width:
                b.x = self.width - b.radius
                b.vx = -abs(b.vx) * self.restitution
            if b.y - b.radius < 40.0:
                b.y = 40.0 + b.radius
                b.vy = abs(b.vy) * self.restitution
            elif b.y + b.radius > self.height:
                b.y = self.height - b.radius
                b.vy = -abs(b.vy) * self.restitution
                b.vx *= 0.992
        return {{"time_s": round(self.time_s, 3), "balls": float(len(self.balls)), "kinetic_energy": round(self.kinetic_energy(), 2)}}

    def kinetic_energy(self) -> float:
        return sum(0.5 * (b.vx ** 2 + b.vy ** 2) for b in self.balls)

    def render_ascii(self) -> str:
        return f"PHYSICS SANDBOX t={{self.time_s:.2f}}s balls={{len(self.balls)}} KE={{self.kinetic_energy():.1f}}"

    def simulate_demo(self, steps: int = 30) -> Dict[str, float]:
        for _ in range(max(1, int(steps))):
            self.step(0.016)
        return {{"time_s": round(self.time_s, 3), "balls": float(len(self.balls))}}


def launch_gui_window() -> None:
    """Open an interactive 60 FPS Bouncing-Ball Physics Sandbox window."""
    import tkinter as tk

    sim = {target_cls}()
    rng = random.Random(7)
    colors = ("#38bdf8", "#f59e0b", "#34d399", "#f472b6", "#a78bfa", "#fde047")
    state = {{"paused": False}}

    root = tk.Tk()
    root.title("Aureon-OS — Interactive Physics Sandbox")
    root.configure(bg="#090d1a")
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=int(sim.width), height=int(sim.height), bg="#090d1a", highlightthickness=0)
    canvas.pack()

    def on_click(ev: tk.Event) -> None:
        sim.spawn_ball(ev.x, max(60, ev.y), rng.uniform(-220, 220), rng.uniform(-240, -60), rng.choice(colors))

    def on_key(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k == "space":
            state["paused"] = not state["paused"]
        elif k == "r":
            sim.balls.clear()
            sim.__post_init__()
        elif k == "escape":
            root.destroy()

    canvas.bind("<Button-1>", on_click)
    root.bind("<KeyPress>", on_key)

    def tick() -> None:
        if not state["paused"]:
            sim.step(0.016)
        canvas.delete("all")
        canvas.create_rectangle(0, 0, sim.width, 38, fill="#111827", outline="")
        canvas.create_text(
            14, 19, anchor="w",
            text=f"PHYSICS SANDBOX   BALLS: {{len(sim.balls)}}   g={{sim.gravity:.0f}}   KE={{sim.kinetic_energy():.0f}}",
            fill="#f8fafc", font=("Consolas", 11, "bold"),
        )
        canvas.create_text(sim.width - 14, 19, anchor="e", text="Click:Spawn Ball · Space:Pause · R:Reset · Esc:Quit", fill="#94a3b8", font=("Consolas", 9))
        for b in sim.balls:
            canvas.create_oval(b.x - b.radius, b.y - b.radius, b.x + b.radius, b.y + b.radius, fill=b.color, outline="#f8fafc", width=1)
        root.after(16, tick)

    root.after(16, tick)
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def _build_game_of_life_code(target_cls: str = "GameOfLifeSimulation") -> str:
    return f'''from dataclasses import dataclass, field
import random
from typing import Dict, Set, Tuple


@dataclass
class {target_cls}:
    """Conway's Game of Life (B3/S23) cellular automaton + interactive tkinter canvas."""

    width: int = 36
    height: int = 24
    generation: int = 0
    alive: Set[Tuple[int, int]] = field(default_factory=set)

    def __post_init__(self) -> None:
        if not self.alive:
            self.add_glider(3, 3)

    def add_glider(self, x: int = 2, y: int = 2) -> None:
        for dx, dy in ((1, 0), (2, 1), (0, 2), (1, 2), (2, 2)):
            self.alive.add(((x + dx) % self.width, (y + dy) % self.height))

    def alive_count(self) -> int:
        return len(self.alive)

    def step(self) -> Dict[str, int]:
        counts: Dict[Tuple[int, int], int] = {{}}
        for cx, cy in self.alive:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nb = ((cx + dx) % self.width, (cy + dy) % self.height)
                    counts[nb] = counts.get(nb, 0) + 1
        next_alive: Set[Tuple[int, int]] = set()
        for cell, n in counts.items():
            if n == 3 or (n == 2 and cell in self.alive):
                next_alive.add(cell)
        self.alive = next_alive
        self.generation += 1
        return {{"generation": self.generation, "alive": len(self.alive)}}

    def render_ascii(self) -> str:
        rows = [
            "".join("#" if (x, y) in self.alive else "." for x in range(self.width))
            for y in range(self.height)
        ]
        return f"GAME OF LIFE  GEN:{{self.generation}}  ALIVE:{{len(self.alive)}}\\n" + "\\n".join(rows)

    def simulate_demo(self, steps: int = 12) -> Dict[str, int]:
        for _ in range(max(1, int(steps))):
            self.step()
        return {{"generation": self.generation, "alive": len(self.alive)}}


def launch_gui_window() -> None:
    """Open an interactive tkinter Conway's Game of Life window."""
    import tkinter as tk

    sim = {target_cls}(width=44, height=28)
    cell = 18
    W, H = sim.width * cell, sim.height * cell + 38
    state = {{"paused": False}}

    root = tk.Tk()
    root.title("Aureon-OS — Conway's Game of Life")
    root.configure(bg="#090d1a")
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=W, height=H, bg="#090d1a", highlightthickness=0)
    canvas.pack()

    def on_click(ev: tk.Event) -> None:
        if ev.y < 38:
            return
        gx, gy = ev.x // cell, (ev.y - 38) // cell
        if 0 <= gx < sim.width and 0 <= gy < sim.height:
            if (gx, gy) in sim.alive:
                sim.alive.remove((gx, gy))
            else:
                sim.alive.add((gx, gy))

    def on_key(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k == "space":
            state["paused"] = not state["paused"]
        elif k == "g":
            sim.add_glider(random.randint(2, sim.width - 5), random.randint(2, sim.height - 5))
        elif k == "c":
            sim.alive.clear()
            sim.generation = 0
        elif k == "r":
            sim.alive = {{(x, y) for x in range(sim.width) for y in range(sim.height) if random.random() < 0.25}}
            sim.generation = 0
        elif k == "escape":
            root.destroy()

    canvas.bind("<Button-1>", on_click)
    root.bind("<KeyPress>", on_key)

    def tick() -> None:
        if not state["paused"]:
            sim.step()
        canvas.delete("all")
        canvas.create_rectangle(0, 0, W, 38, fill="#111827", outline="")
        canvas.create_text(
            12, 19, anchor="w",
            text=f"CONWAY'S GAME OF LIFE   GEN: {{sim.generation}}   ALIVE: {{sim.alive_count()}}",
            fill="#f8fafc", font=("Consolas", 11, "bold"),
        )
        canvas.create_text(W - 12, 19, anchor="e", text="Click:Toggle · Space:Pause · G:Glider · R:Random · C:Clear · Esc:Quit", fill="#94a3b8", font=("Consolas", 9))
        for cx, cy in sim.alive:
            x0, y0 = cx * cell + 1, 38 + cy * cell + 1
            canvas.create_rectangle(x0, y0, x0 + cell - 2, y0 + cell - 2, fill="#34d399", outline="")
        root.after(90, tick)

    root.after(90, tick)
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def _build_quantum_bell_state_code(target_cls: str = "BellStateSimulation") -> str:
    return f'''from dataclasses import dataclass, field
import math
import random
from typing import Dict, List


@dataclass
class {target_cls}:
    """Pure-stdlib 2-qubit quantum Bell state |Phi+> = (|00> + |11>)/sqrt(2) simulator."""

    amplitudes: List[complex] = field(default_factory=lambda: [1.0 + 0.0j, 0.0j, 0.0j, 0.0j])

    def reset(self) -> None:
        self.amplitudes = [1.0 + 0.0j, 0.0j, 0.0j, 0.0j]

    def apply_hadamard_q0(self) -> None:
        inv_sqrt2 = 1.0 / math.sqrt(2.0)
        a00, a01, a10, a11 = self.amplitudes
        self.amplitudes = [
            (a00 + a10) * inv_sqrt2,
            (a01 + a11) * inv_sqrt2,
            (a00 - a10) * inv_sqrt2,
            (a01 - a11) * inv_sqrt2,
        ]

    def apply_cnot_0_to_1(self) -> None:
        a00, a01, a10, a11 = self.amplitudes
        self.amplitudes = [a00, a01, a11, a10]

    def prepare_bell_phi_plus(self) -> Dict[str, float]:
        """Prepare maximally entangled |Phi+> = (|00> + |11>) / sqrt(2)."""
        self.reset()
        self.apply_hadamard_q0()
        self.apply_cnot_0_to_1()
        return self.probabilities()

    def probabilities(self) -> Dict[str, float]:
        labels = ("00", "01", "10", "11")
        return {{lbl: round(abs(amp) ** 2, 6) for lbl, amp in zip(labels, self.amplitudes)}}

    def measure_shots(self, shots: int = 1000, seed: int = 42) -> Dict[str, int]:
        rng = random.Random(seed)
        probs = self.probabilities()
        labels = ("00", "01", "10", "11")
        counts = {{lbl: 0 for lbl in labels}}
        cdf: List[float] = []
        acc = 0.0
        for lbl in labels:
            acc += probs[lbl]
            cdf.append(acc)
        for _ in range(max(1, int(shots))):
            r = rng.random()
            for lbl, threshold in zip(labels, cdf):
                if r <= threshold:
                    counts[lbl] += 1
                    break
        return counts


def simulate_bell_state(shots: int = 1000, seed: int = 42) -> Dict[str, object]:
    """Build |Phi+> and sample `shots` correlated measurements."""
    sim = {target_cls}()
    probs = sim.prepare_bell_phi_plus()
    counts = sim.measure_shots(shots=shots, seed=seed)
    return {{"state": "|Phi+> = (|00> + |11>)/sqrt(2)", "probabilities": probs, "counts": counts}}
'''


def _build_calculator_app_code(target_cls: str = "CalculatorApp") -> str:
    return f'''import ast
from dataclasses import dataclass, field
import math
import operator
from typing import Dict, List


_BIN_OPS = {{
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}}
_UNARY_OPS = {{ast.UAdd: operator.pos, ast.USub: operator.neg}}
_SAFE_FUNCS = {{
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log10,
    "ln": math.log,
    "abs": abs,
    "round": round,
}}
_SAFE_CONSTS = {{"pi": math.pi, "e": math.e}}


@dataclass
class {target_cls}:
    """Zero-eval safe AST scientific calculator engine + interactive tkinter GUI."""

    memory: float = 0.0
    history: List[str] = field(default_factory=list)

    def _eval_node(self, node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return self._eval_node(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id in _SAFE_CONSTS:
            return float(_SAFE_CONSTS[node.id])
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return float(_UNARY_OPS[type(node.op)](self._eval_node(node.operand)))
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            left = self._eval_node(node.left)
            right = self._eval_node(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError("Exponent too large")
            return float(_BIN_OPS[type(node.op)](left, right))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
            args = [self._eval_node(a) for a in node.args]
            return float(_SAFE_FUNCS[node.func.id](*args))
        raise ValueError(f"Unsupported expression element: {{type(node).__name__}}")

    def evaluate(self, expression: str) -> float:
        expr = str(expression or "").strip().replace("^", "**")
        if not expr:
            raise ValueError("Empty expression")
        tree = ast.parse(expr, mode="eval")
        val = self._eval_node(tree)
        self.history.append(f"{{expr}} = {{val:g}}")
        return val

    def memory_add(self, value: float) -> float:
        self.memory += float(value)
        return self.memory

    def memory_clear(self) -> None:
        self.memory = 0.0

    def status(self) -> Dict[str, object]:
        return {{"memory": self.memory, "history_count": len(self.history)}}


def launch_gui_window() -> None:
    """Open an interactive tkinter Scientific Calculator desktop window."""
    import tkinter as tk

    calc = {target_cls}()
    root = tk.Tk()
    root.title("Aureon-OS — Safe AST Scientific Calculator")
    root.configure(bg="#0f172a")
    root.resizable(False, False)

    expr_var = tk.StringVar(value="")
    hist_var = tk.StringVar(value="Ready — safe zero-eval AST engine")

    tk.Label(root, textvariable=hist_var, bg="#0f172a", fg="#94a3b8", font=("Consolas", 10), anchor="e").pack(fill="x", padx=12, pady=(10, 2))
    entry = tk.Entry(root, textvariable=expr_var, bg="#1e293b", fg="#f8fafc", insertbackground="#38bdf8", font=("Consolas", 20, "bold"), justify="right", bd=0)
    entry.pack(fill="x", padx=12, pady=(0, 10), ipady=10)

    def press(tok: str) -> None:
        if tok == "C":
            expr_var.set("")
        elif tok == "⌫":
            expr_var.set(expr_var.get()[:-1])
        elif tok == "=":
            try:
                cur = expr_var.get()
                res = calc.evaluate(cur)
                hist_var.set(f"{{cur}} = {{res:g}}")
                expr_var.set(f"{{res:g}}")
            except Exception as exc:
                hist_var.set(f"Error: {{exc}}")
        else:
            expr_var.set(expr_var.get() + tok)

    grid_frame = tk.Frame(root, bg="#0f172a")
    grid_frame.pack(padx=10, pady=(0, 12))
    buttons = [
        ("C", "⌫", "(", ")", "/"),
        ("7", "8", "9", "*", "sqrt("),
        ("4", "5", "6", "-", "**"),
        ("1", "2", "3", "+", "pi"),
        ("0", ".", "sin(", "cos(", "="),
    ]
    for r, row in enumerate(buttons):
        for c, label in enumerate(row):
            bg = "#0284c7" if label == "=" else ("#334155" if label in ("C", "⌫") else "#1e293b")
            tk.Button(
                grid_frame, text=label, width=6, height=2, bg=bg, fg="#f8fafc",
                activebackground="#38bdf8", font=("Consolas", 12, "bold"), bd=0,
                command=lambda t=label: press(t),
            ).grid(row=r, column=c, padx=4, pady=4)

    root.bind("<Return>", lambda _e: press("="))
    root.bind("<Escape>", lambda _e: root.destroy())
    entry.focus_set()
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def _build_dynamic_interactive_simulation_code(
    subject: str,
    target_cls: str,
    facts: List[str],
) -> str:
    clean_title = (subject or "Interactive Simulation").strip().title()[:64]
    safe_facts = [str(f).replace('"""', "").replace("'''", "").replace("\n", " ")[:180] for f in (facts or [])[:3]]
    if not safe_facts:
        safe_facts = [f"Live interactive simulation model for {clean_title}."]
    facts_repr = repr(safe_facts)
    title_repr = repr(clean_title)
    return f'''from dataclasses import dataclass, field
import math
import random
from typing import Dict, List, Tuple


GROUNDED_FACTS: List[str] = {facts_repr}


@dataclass
class SimNode:
    label: str
    x: float
    y: float
    vx: float
    vy: float
    phase: float = 0.0
    color: str = "#38bdf8"


@dataclass
class {target_cls}:
    """Live-knowledge-grounded interactive simulation for {clean_title} + 60 FPS tkinter GUI."""

    title: str = {title_repr}
    width: float = 820.0
    height: float = 540.0
    tick: int = 0
    nodes: List[SimNode] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.nodes:
            palette = ("#38bdf8", "#f59e0b", "#34d399", "#f472b6", "#a78bfa", "#fde047")
            rng = random.Random(42)
            for idx in range(12):
                ang = (2.0 * math.pi * idx) / 12.0
                self.nodes.append(
                    SimNode(
                        label=f"N{{idx + 1}}",
                        x=self.width / 2.0 + math.cos(ang) * 140.0,
                        y=self.height / 2.0 + math.sin(ang) * 110.0,
                        vx=rng.uniform(-45.0, 45.0),
                        vy=rng.uniform(-45.0, 45.0),
                        phase=ang,
                        color=palette[idx % len(palette)],
                    )
                )

    def step(self, dt: float = 0.03) -> Dict[str, object]:
        h = float(dt)
        self.tick += 1
        cx, cy = self.width / 2.0, self.height / 2.0 + 18.0
        for nd in self.nodes:
            dx, dy = cx - nd.x, cy - nd.y
            nd.vx += dx * 0.12 * h
            nd.vy += dy * 0.12 * h
            nd.x = max(24.0, min(self.width - 24.0, nd.x + nd.vx * h))
            nd.y = max(56.0, min(self.height - 64.0, nd.y + nd.vy * h))
            nd.phase = (nd.phase + 0.08) % (2.0 * math.pi)
        return {{"tick": self.tick, "nodes": len(self.nodes), "title": self.title}}

    def state_summary(self) -> Dict[str, object]:
        return {{"title": self.title, "tick": self.tick, "nodes": len(self.nodes), "facts": list(GROUNDED_FACTS)}}

    def render_ascii(self) -> str:
        return f"{{self.title.upper()}}  TICK:{{self.tick}}  NODES:{{len(self.nodes)}}"

    def simulate_demo(self, steps: int = 20) -> Dict[str, object]:
        for _ in range(max(1, int(steps))):
            self.step(0.04)
        return self.state_summary()


def launch_gui_window() -> None:
    """Open an interactive 60 FPS tkinter visualizer window."""
    import tkinter as tk

    sim = {target_cls}()
    state = {{"paused": False}}
    root = tk.Tk()
    root.title(f"Aureon-OS — {{sim.title}}")
    root.configure(bg="#090d1a")
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=int(sim.width), height=int(sim.height), bg="#090d1a", highlightthickness=0)
    canvas.pack()

    def on_click(ev: tk.Event) -> None:
        sim.nodes.append(SimNode(label=f"N{{len(sim.nodes) + 1}}", x=float(ev.x), y=float(ev.y), vx=35.0, vy=-25.0, color="#fde047"))

    def on_key(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k == "space":
            state["paused"] = not state["paused"]
        elif k == "r":
            sim.tick = 0
            sim.nodes.clear()
            sim.__post_init__()
        elif k == "escape":
            root.destroy()

    canvas.bind("<Button-1>", on_click)
    root.bind("<KeyPress>", on_key)

    def tick() -> None:
        if not state["paused"]:
            sim.step(0.03)
        canvas.delete("all")
        canvas.create_rectangle(0, 0, sim.width, 38, fill="#111827", outline="")
        canvas.create_text(14, 19, anchor="w", text=f"{{sim.title.upper()}}   TICK: {{sim.tick}}   NODES: {{len(sim.nodes)}}", fill="#f8fafc", font=("Consolas", 11, "bold"))
        canvas.create_text(sim.width - 14, 19, anchor="e", text="Click:Add Node · Space:Pause · R:Reset · Esc:Quit", fill="#94a3b8", font=("Consolas", 9))
        for i, a in enumerate(sim.nodes):
            for b in sim.nodes[i + 1 : i + 3]:
                canvas.create_line(a.x, a.y, b.x, b.y, fill="#1e293b", width=1)
        for nd in sim.nodes:
            r = 8 + 2 * math.sin(nd.phase)
            canvas.create_oval(nd.x - r, nd.y - r, nd.x + r, nd.y + r, fill=nd.color, outline="#f8fafc", width=1)
        canvas.create_rectangle(12, sim.height - 46, sim.width - 12, sim.height - 10, fill="#0f172a", outline="#334155")
        canvas.create_text(22, sim.height - 28, anchor="w", text=GROUNDED_FACTS[0][:110], fill="#cbd5e1", font=("Consolas", 9))
        root.after(16, tick)

    root.after(16, tick)
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def synthesize_simulation_kernel(
    family: str,
    prompt: str,
    *,
    class_hint: str = "",
    organism_brief: Dict[str, Any] | None = None,
) -> Tuple[str, str, str] | None:
    """Return `(code, primary_symbol, summary)` for interactive simulation, arcade, and desktop app families."""
    from aureon.intelligence.coding_dreambox_kernels import (
        DREAMBOX_FAMILIES,
        synthesize_dreambox_kernel,
    )

    if family in DREAMBOX_FAMILIES:
        return synthesize_dreambox_kernel(family, class_hint=class_hint, prompt=prompt)
    low = (prompt or "").lower()
    if family == "solar_system_simulation":
        cls = class_hint or "SolarSystemSimulation"
        return (
            _build_solar_system_code(cls),
            cls,
            "Keplerian 8-planet Solar System orbital simulation (Mercury through Neptune, Earth's Moon, Saturn's rings, asteroid belt) with live 60 FPS interactive tkinter GUI (`launch_gui_window`).",
        )
    if family == "pendulum_simulation":
        cls = class_hint or "PendulumSimulation"
        return (
            _build_pendulum_code(cls),
            cls,
            "Nonlinear damped pendulum RK2 physics simulation with mechanical energy tracking and interactive 60 FPS tkinter canvas (`launch_gui_window`).",
        )
    if family == "physics_sandbox_simulation":
        cls = class_hint or "PhysicsSandboxSimulation"
        return (
            _build_physics_sandbox_code(cls),
            cls,
            "2D gravity & bouncing-ball physics sandbox with elastic restitution and interactive 60 FPS tkinter canvas (`launch_gui_window`).",
        )
    if family == "game_of_life_simulation":
        cls = class_hint or "GameOfLifeSimulation"
        return (
            _build_game_of_life_code(cls),
            cls,
            "Conway's Game of Life (B3/S23) cellular automaton with glider presets and interactive tkinter canvas (`launch_gui_window`).",
        )
    if family == "quantum_bell_state_simulation":
        cls = class_hint or "BellStateSimulation"
        return (
            _build_quantum_bell_state_code(cls),
            cls,
            "Pure-stdlib 2-qubit quantum Bell state |Phi+> = (|00> + |11>)/sqrt(2) simulator with Hadamard, CNOT, and correlated measurement sampling.",
        )
    if family == "interactive_calculator_app":
        cls = class_hint or "CalculatorApp"
        return (
            _build_calculator_app_code(cls),
            cls,
            "Safe zero-eval AST scientific calculator engine paired with an interactive tkinter desktop GUI (`launch_gui_window`).",
        )
    if family == "dynamic_interactive_simulation":
        subj = str((organism_brief or {}).get("subject") or "").strip()
        if not subj:
            m_s = re.sub(r"^(?:please\s+|can\s+you\s+|could\s+you\s+|i\s+want\s+you\s+to\s+)?(?:code|program|build|make|create|simulate)\s+(?:me\s+|us\s+)?(?:a\s+|an\s+|the\s+)?", "", low, flags=re.I).strip(" .?!")
            subj = m_s or "interactive simulation"
        slug_word = re.sub(r"[^a-zA-Z0-9]+", "", subj.split()[0]).capitalize() if subj.split() else "Custom"
        cls = class_hint or f"{slug_word}Simulation"
        facts = list((organism_brief or {}).get("facts") or [])
        return (
            _build_dynamic_interactive_simulation_code(subj, cls, facts),
            cls,
            f"Live-knowledge-grounded interactive `{cls}` simulation with deterministic headless stepping and 60 FPS tkinter GUI (`launch_gui_window`).",
        )
    return None


def build_simulation_verification_tests(family: str, primary_symbol: str = "") -> List[str]:
    """Return isolated Test Pilot verification assertions for interactive simulation/app/arcade families."""
    from aureon.intelligence.coding_dreambox_kernels import (
        DREAMBOX_FAMILIES,
        build_dreambox_verification_tests,
    )

    if family in DREAMBOX_FAMILIES:
        return build_dreambox_verification_tests(family, primary_symbol=primary_symbol)
    if family == "solar_system_simulation":
        cls = primary_symbol or "SolarSystemSimulation"
        return [
            f"_sim = {cls}()\nassert len(_sim.bodies) == 8",
            f"_sim = {cls}()\nassert abs(_sim.kepler_ratio('Earth') - 1.0) < 0.01 and abs(_sim.kepler_ratio('Mars') - 1.0) < 0.02",
            f"_sim = {cls}()\n_p0 = _sim.planet_position('Earth')\n_sim.step(90.0)\n_p1 = _sim.planet_position('Earth')\nassert _p0 != _p1",
            f"_sim = {cls}()\nassert 25.0 < _sim.orbital_velocity_kms('Earth') < 35.0",
            f"_sim = {cls}()\n_demo = _sim.simulate_demo(10, 5.0)\nassert _demo['planets'] == 8 and 'SOLAR SYSTEM' in _demo['ascii']",
        ]
    if family == "pendulum_simulation":
        cls = primary_symbol or "PendulumSimulation"
        return [
            f"_p = {cls}()\n_t0 = _p.theta_rad\n_p.step(0.05)\nassert _p.theta_rad != _t0",
            f"_p = {cls}()\nassert _p.total_energy_j() > 0.0 and 2.0 < _p.small_angle_period_s() < 3.5",
            f"_p = {cls}()\n_d = _p.simulate_demo(20)\nassert _d['time_s'] > 0.0 and 'PENDULUM' in _p.render_ascii()",
        ]
    if family == "physics_sandbox_simulation":
        cls = primary_symbol or "PhysicsSandboxSimulation"
        return [
            f"_s = {cls}()\nassert len(_s.balls) >= 3",
            f"_s = {cls}()\n_s.spawn_ball(200, 120)\n_st = _s.step(0.02)\nassert _st['balls'] >= 4 and _st['kinetic_energy'] > 0",
            f"_s = {cls}()\n_d = _s.simulate_demo(15)\nassert _d['time_s'] > 0 and 'PHYSICS SANDBOX' in _s.render_ascii()",
        ]
    if family == "game_of_life_simulation":
        cls = primary_symbol or "GameOfLifeSimulation"
        return [
            f"_g = {cls}()\nassert _g.alive_count() == 5",
            f"_g = {cls}()\n_g.step()\nassert _g.generation == 1 and _g.alive_count() == 5",
            f"_g = {cls}()\n_d = _g.simulate_demo(8)\nassert _d['generation'] == 8 and 'GAME OF LIFE' in _g.render_ascii()",
        ]
    if family == "quantum_bell_state_simulation":
        cls = primary_symbol or "BellStateSimulation"
        return [
            f"_q = {cls}()\n_pr = _q.prepare_bell_phi_plus()\nassert abs(_pr['00'] - 0.5) < 1e-4 and abs(_pr['11'] - 0.5) < 1e-4",
            f"_q = {cls}()\n_q.prepare_bell_phi_plus()\n_cnt = _q.measure_shots(200, seed=7)\nassert _cnt['01'] == 0 and _cnt['10'] == 0 and _cnt['00'] + _cnt['11'] == 200",
        ]
    if family == "interactive_calculator_app":
        cls = primary_symbol or "CalculatorApp"
        return [
            f"_c = {cls}()\nassert abs(_c.evaluate('2 + 3 * 4') - 14.0) < 1e-9",
            f"_c = {cls}()\nassert abs(_c.evaluate('sqrt(144) + 2**3') - 20.0) < 1e-9",
            f"_c = {cls}()\n_c.memory_add(5.5)\nassert _c.memory == 5.5 and len(_c.history) == 0",
        ]
    if family == "dynamic_interactive_simulation":
        cls = primary_symbol or "CustomSimulation"
        return [
            f"_sim = {cls}()\n_st = _sim.step(0.05)\nassert _st['tick'] == 1 and _st['nodes'] >= 4",
            f"_sim = {cls}()\n_d = _sim.simulate_demo(10)\nassert _d['tick'] == 10 and isinstance(_sim.render_ascii(), str)",
        ]
    return []


SIMULATION_FAMILIES = frozenset(
    {
        "solar_system_simulation",
        "pendulum_simulation",
        "physics_sandbox_simulation",
        "game_of_life_simulation",
        "quantum_bell_state_simulation",
        "interactive_calculator_app",
        "dynamic_interactive_simulation",
        "pong_arcade_game",
        "breakout_arcade_game",
        "racing_arcade_game",
        "platformer_arcade_game",
        "interactive_timer_app",
        "interactive_todo_app",
    }
)


__all__ = [
    "SIMULATION_FAMILIES",
    "build_simulation_verification_tests",
    "synthesize_simulation_kernel",
]
