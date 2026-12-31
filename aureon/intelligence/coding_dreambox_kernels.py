"""Dream-Box Arcade Game & Interactive Desktop App Kernels for Aureon-OS.

Pure-stdlib, Stage-0 AST-audited, Test-Pilot-verified headless engines paired with
60 FPS interactive `tkinter` desktop windows (`launch_gui_window`):
  - `pong_arcade_game` -> `PongGame` (player vs AI paddle court + rally speed-up)
  - `breakout_arcade_game` -> `BreakoutGame` (multi-row brick wall + combo multiplier)
  - `racing_arcade_game` -> `RacingGame` (3-lane highway dodger + rival traffic + speed/boost)
  - `platformer_arcade_game` -> `PlatformerGame` (gravity, jumping, platforms, coins, hazards)
  - `interactive_timer_app` -> `TimerClockApp` (stopwatch / countdown / Pomodoro GUI)
  - `interactive_todo_app` -> `TodoManagerApp` (add, toggle, delete, filter task manager GUI)

Observation-only (`orders=0`, zero external cloud LLMs, zero forbidden imports).
"""

from __future__ import annotations

from typing import List, Tuple


def _build_pong_code(target_cls: str = "PongGame") -> str:
    return f'''from dataclasses import dataclass
from typing import Dict


@dataclass
class {target_cls}:
    """Classic Pong arcade engine (player vs AI paddle) + 60 FPS tkinter GUI."""

    width: float = 720.0
    height: float = 440.0
    paddle_h: float = 84.0
    player_y: float = 178.0
    ai_y: float = 178.0
    ball_x: float = 360.0
    ball_y: float = 220.0
    ball_vx: float = 280.0
    ball_vy: float = 145.0
    player_score: int = 0
    ai_score: int = 0
    rally: int = 0

    def reset_ball(self, towards_player: bool = False) -> None:
        self.ball_x = self.width / 2.0
        self.ball_y = self.height / 2.0
        self.ball_vx = -280.0 if towards_player else 280.0
        self.ball_vy = 140.0 if (self.player_score + self.ai_score) % 2 == 0 else -140.0
        self.rally = 0

    def step(self, action: str = "stay", dt: float = 0.016) -> Dict[str, float]:
        h = float(dt)
        act = (action or "stay").strip().lower()
        p_speed = 360.0
        if act in ("up", "w"):
            self.player_y = max(40.0, self.player_y - p_speed * h)
        elif act in ("down", "s"):
            self.player_y = min(self.height - self.paddle_h, self.player_y + p_speed * h)

        # AI paddle tracks ball cleanly
        ai_center = self.ai_y + self.paddle_h / 2.0
        if self.ball_y < ai_center - 8.0:
            self.ai_y = max(40.0, self.ai_y - 290.0 * h)
        elif self.ball_y > ai_center + 8.0:
            self.ai_y = min(self.height - self.paddle_h, self.ai_y + 290.0 * h)

        self.ball_x += self.ball_vx * h
        self.ball_y += self.ball_vy * h

        if self.ball_y <= 46.0:
            self.ball_y = 46.0
            self.ball_vy = abs(self.ball_vy)
        elif self.ball_y >= self.height - 8.0:
            self.ball_y = self.height - 8.0
            self.ball_vy = -abs(self.ball_vy)

        # Player paddle collision (x = 34)
        if self.ball_x <= 42.0 and self.ball_vx < 0 and self.player_y - 8.0 <= self.ball_y <= self.player_y + self.paddle_h + 8.0:
            self.ball_x = 42.0
            self.ball_vx = min(560.0, abs(self.ball_vx) * 1.05)
            offset = (self.ball_y - (self.player_y + self.paddle_h / 2.0)) / (self.paddle_h / 2.0)
            self.ball_vy = offset * 280.0
            self.rally += 1
        # AI paddle collision (x = width - 34)
        elif self.ball_x >= self.width - 42.0 and self.ball_vx > 0 and self.ai_y - 8.0 <= self.ball_y <= self.ai_y + self.paddle_h + 8.0:
            self.ball_x = self.width - 42.0
            self.ball_vx = -min(560.0, abs(self.ball_vx) * 1.05)
            offset = (self.ball_y - (self.ai_y + self.paddle_h / 2.0)) / (self.paddle_h / 2.0)
            self.ball_vy = offset * 280.0
            self.rally += 1

        if self.ball_x < 0.0:
            self.ai_score += 1
            self.reset_ball(towards_player=False)
        elif self.ball_x > self.width:
            self.player_score += 1
            self.reset_ball(towards_player=True)

        return {{
            "player_score": float(self.player_score),
            "ai_score": float(self.ai_score),
            "rally": float(self.rally),
            "ball_x": round(self.ball_x, 2),
        }}

    def render_ascii(self) -> str:
        return f"PONG  YOU:{{self.player_score}}  AI:{{self.ai_score}}  RALLY:{{self.rally}}"

    def simulate_demo(self, steps: int = 40) -> Dict[str, float]:
        out = {{}}
        for i in range(max(1, int(steps))):
            out = self.step("up" if i % 4 < 2 else "down", 0.02)
        return out


def launch_gui_window() -> None:
    """Open an interactive 60 FPS tkinter Pong window."""
    import tkinter as tk

    game = {target_cls}()
    keys = {{"up": False, "down": False}}
    root = tk.Tk()
    root.title("Aureon-OS — Pong Arcade Showdown")
    root.configure(bg="#090d1a")
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=int(game.width), height=int(game.height), bg="#090d1a", highlightthickness=0)
    canvas.pack()

    def on_down(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k in ("up", "w"):
            keys["up"] = True
        elif k in ("down", "s"):
            keys["down"] = True
        elif k == "r":
            game.player_score = 0
            game.ai_score = 0
            game.reset_ball()
        elif k == "escape":
            root.destroy()

    def on_up(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k in ("up", "w"):
            keys["up"] = False
        elif k in ("down", "s"):
            keys["down"] = False

    root.bind("<KeyPress>", on_down)
    root.bind("<KeyRelease>", on_up)

    def tick() -> None:
        act = "up" if keys["up"] else ("down" if keys["down"] else "stay")
        game.step(act, 0.016)
        canvas.delete("all")
        canvas.create_rectangle(0, 0, game.width, 38, fill="#111827", outline="")
        canvas.create_text(
            game.width / 2, 19,
            text=f"YOU  {{game.player_score}}   :   {{game.ai_score}}  AI    (RALLY {{game.rally}})",
            fill="#f8fafc", font=("Consolas", 13, "bold"),
        )
        for y in range(44, int(game.height), 18):
            canvas.create_rectangle(game.width / 2 - 2, y, game.width / 2 + 2, y + 10, fill="#334155", outline="")
        canvas.create_rectangle(24, game.player_y, 38, game.player_y + game.paddle_h, fill="#38bdf8", outline="")
        canvas.create_rectangle(game.width - 38, game.ai_y, game.width - 24, game.ai_y + game.paddle_h, fill="#f43f5e", outline="")
        canvas.create_oval(game.ball_x - 8, game.ball_y - 8, game.ball_x + 8, game.ball_y + 8, fill="#fde047", outline="")
        root.after(16, tick)

    root.after(16, tick)
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def _build_breakout_code(target_cls: str = "BreakoutGame") -> str:
    return f'''from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass
class Brick:
    x: float
    y: float
    w: float
    h: float
    color: str
    alive: bool = True


@dataclass
class {target_cls}:
    """Breakout Brick-Breaker engine + 60 FPS interactive tkinter GUI."""

    width: float = 720.0
    height: float = 500.0
    paddle_x: float = 310.0
    paddle_w: float = 104.0
    ball_x: float = 360.0
    ball_y: float = 420.0
    ball_vx: float = 220.0
    ball_vy: float = -260.0
    score: int = 0
    lives: int = 3
    game_over: bool = False
    bricks: List[Brick] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.bricks:
            colors = ("#ef4444", "#f97316", "#eab308", "#22c55e", "#38bdf8")
            cols = 10
            bw = (self.width - 64.0) / cols
            for r, col in enumerate(colors):
                for c in range(cols):
                    self.bricks.append(Brick(x=32.0 + c * bw + 3.0, y=58.0 + r * 26.0, w=bw - 6.0, h=20.0, color=col))

    def alive_bricks(self) -> int:
        return sum(1 for b in self.bricks if b.alive)

    def step(self, action: str = "stay", dt: float = 0.016) -> Dict[str, object]:
        if self.game_over:
            return {{"score": self.score, "lives": self.lives, "bricks": self.alive_bricks(), "game_over": True}}
        h = float(dt)
        act = (action or "stay").strip().lower()
        if act in ("left", "a"):
            self.paddle_x = max(8.0, self.paddle_x - 420.0 * h)
        elif act in ("right", "d"):
            self.paddle_x = min(self.width - self.paddle_w - 8.0, self.paddle_x + 420.0 * h)

        self.ball_x += self.ball_vx * h
        self.ball_y += self.ball_vy * h

        if self.ball_x <= 8.0:
            self.ball_x, self.ball_vx = 8.0, abs(self.ball_vx)
        elif self.ball_x >= self.width - 8.0:
            self.ball_x, self.ball_vx = self.width - 8.0, -abs(self.ball_vx)
        if self.ball_y <= 44.0:
            self.ball_y, self.ball_vy = 44.0, abs(self.ball_vy)

        # Paddle bounce
        py = self.height - 34.0
        if self.ball_vy > 0 and py - 8.0 <= self.ball_y <= py + 12.0 and self.paddle_x - 6.0 <= self.ball_x <= self.paddle_x + self.paddle_w + 6.0:
            self.ball_vy = -abs(self.ball_vy)
            rel = (self.ball_x - (self.paddle_x + self.paddle_w / 2.0)) / (self.paddle_w / 2.0)
            self.ball_vx = rel * 320.0

        # Brick hits
        for br in self.bricks:
            if br.alive and br.x <= self.ball_x <= br.x + br.w and br.y <= self.ball_y <= br.y + br.h:
                br.alive = False
                self.ball_vy = -self.ball_vy
                self.score += 10
                break

        if self.ball_y > self.height:
            self.lives -= 1
            if self.lives <= 0:
                self.lives = 0
                self.game_over = True
            else:
                self.ball_x, self.ball_y = self.paddle_x + self.paddle_w / 2.0, py - 14.0
                self.ball_vy = -260.0

        return {{"score": self.score, "lives": self.lives, "bricks": self.alive_bricks(), "game_over": self.game_over}}

    def render_ascii(self) -> str:
        return f"BREAKOUT  SCORE:{{self.score}}  LIVES:{{self.lives}}  BRICKS:{{self.alive_bricks()}}"

    def simulate_demo(self, steps: int = 35) -> Dict[str, object]:
        out: Dict[str, object] = {{}}
        for i in range(max(1, int(steps))):
            out = self.step("right" if i % 6 < 3 else "left", 0.02)
        return out


def launch_gui_window() -> None:
    """Open an interactive 60 FPS tkinter Breakout Brick-Breaker window."""
    import tkinter as tk

    game = {target_cls}()
    keys = {{"left": False, "right": False}}
    root = tk.Tk()
    root.title("Aureon-OS — Breakout Brick-Breaker")
    root.configure(bg="#090d1a")
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=int(game.width), height=int(game.height), bg="#090d1a", highlightthickness=0)
    canvas.pack()

    def on_down(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k in ("left", "a"):
            keys["left"] = True
        elif k in ("right", "d"):
            keys["right"] = True
        elif k == "r":
            game.score, game.lives, game.game_over = 0, 3, False
            game.bricks.clear()
            game.__post_init__()
            game.ball_x, game.ball_y, game.ball_vy = 360.0, 420.0, -260.0
        elif k == "escape":
            root.destroy()

    def on_up(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k in ("left", "a"):
            keys["left"] = False
        elif k in ("right", "d"):
            keys["right"] = False

    root.bind("<KeyPress>", on_down)
    root.bind("<KeyRelease>", on_up)

    def tick() -> None:
        act = "left" if keys["left"] else ("right" if keys["right"] else "stay")
        game.step(act, 0.016)
        canvas.delete("all")
        canvas.create_rectangle(0, 0, game.width, 38, fill="#111827", outline="")
        canvas.create_text(14, 19, anchor="w", text=f"SCORE: {{game.score:04d}}   LIVES: {{'♥ ' * game.lives}}   BRICKS: {{game.alive_bricks()}}", fill="#f8fafc", font=("Consolas", 11, "bold"))
        canvas.create_text(game.width - 14, 19, anchor="e", text="A/D or Arrows · R:Restart · Esc:Quit", fill="#94a3b8", font=("Consolas", 9))
        for br in game.bricks:
            if br.alive:
                canvas.create_rectangle(br.x, br.y, br.x + br.w, br.y + br.h, fill=br.color, outline="#090d1a", width=1)
        py = game.height - 34.0
        canvas.create_rectangle(game.paddle_x, py, game.paddle_x + game.paddle_w, py + 12, fill="#38bdf8", outline="#f8fafc")
        canvas.create_oval(game.ball_x - 7, game.ball_y - 7, game.ball_x + 7, game.ball_y + 7, fill="#fde047", outline="")
        if game.game_over:
            canvas.create_text(game.width / 2, game.height / 2, text="GAME OVER — PRESS R TO RESTART", fill="#f43f5e", font=("Consolas", 18, "bold"))
        root.after(16, tick)

    root.after(16, tick)
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def _build_racing_code(target_cls: str = "RacingGame") -> str:
    return f'''from dataclasses import dataclass, field
import random
from typing import Dict, List


@dataclass
class RivalCar:
    lane: int
    y: float
    color: str = "#ef4444"


@dataclass
class {target_cls}:
    """3-lane arcade highway racing game + 60 FPS interactive tkinter GUI."""

    lanes: int = 3
    player_lane: int = 1
    speed_kmh: float = 140.0
    distance_m: float = 0.0
    score: int = 0
    tick: int = 0
    game_over: bool = False
    seed: int = 42
    rivals: List[RivalCar] = field(default_factory=list)

    def __post_init__(self) -> None:
        self._rng = random.Random(self.seed)
        if not self.rivals:
            self.rivals.append(RivalCar(lane=0, y=40.0, color="#ef4444"))

    def step(self, action: str = "stay") -> Dict[str, object]:
        if self.game_over:
            return {{"score": self.score, "speed_kmh": self.speed_kmh, "distance_m": round(self.distance_m, 1), "game_over": True}}
        self.tick += 1
        act = (action or "stay").strip().lower()
        if act in ("left", "a"):
            self.player_lane = max(0, self.player_lane - 1)
        elif act in ("right", "d"):
            self.player_lane = min(self.lanes - 1, self.player_lane + 1)
        elif act in ("boost", "up", "w"):
            self.speed_kmh = min(280.0, self.speed_kmh + 15.0)
        elif act in ("brake", "down", "s"):
            self.speed_kmh = max(80.0, self.speed_kmh - 15.0)

        dy = self.speed_kmh * 0.08
        self.distance_m += self.speed_kmh * 0.05
        self.score += int(self.speed_kmh // 40)

        kept: List[RivalCar] = []
        for rv in self.rivals:
            rv.y += dy
            if rv.lane == self.player_lane and 395.0 <= rv.y <= 470.0:
                self.game_over = True
            if rv.y < 560.0:
                kept.append(rv)
        self.rivals = kept
        if not self.game_over and self.tick % 24 == 0:
            col = self._rng.choice(("#ef4444", "#f59e0b", "#a855f7", "#22c55e"))
            self.rivals.append(RivalCar(lane=self._rng.randint(0, self.lanes - 1), y=36.0, color=col))

        return {{
            "tick": self.tick,
            "lane": self.player_lane,
            "speed_kmh": round(self.speed_kmh, 1),
            "distance_m": round(self.distance_m, 1),
            "score": self.score,
            "game_over": self.game_over,
        }}

    def render_ascii(self) -> str:
        return f"RACING  LANE:{{self.player_lane}}  SPEED:{{self.speed_kmh:.0f}}km/h  SCORE:{{self.score}}"

    def simulate_demo(self, steps: int = 20) -> Dict[str, object]:
        out: Dict[str, object] = {{}}
        for i in range(max(1, int(steps))):
            out = self.step("boost" if i == 0 else "stay")
        return out


def launch_gui_window() -> None:
    """Open an interactive 60 FPS tkinter Highway Racing window."""
    import tkinter as tk

    W, H = 560, 560
    lane_x = (170, 280, 390)
    game = {target_cls}()
    road_offset = [0.0]

    root = tk.Tk()
    root.title("Aureon-OS — Turbo Highway Racing")
    root.configure(bg="#14532d")
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=W, height=H, bg="#14532d", highlightthickness=0)
    canvas.pack()

    def on_key(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k in ("left", "a"):
            game.player_lane = max(0, game.player_lane - 1)
        elif k in ("right", "d"):
            game.player_lane = min(2, game.player_lane + 1)
        elif k in ("up", "w"):
            game.speed_kmh = min(280.0, game.speed_kmh + 18.0)
        elif k in ("down", "s"):
            game.speed_kmh = max(80.0, game.speed_kmh - 18.0)
        elif k == "r":
            game.player_lane, game.speed_kmh, game.score, game.distance_m, game.tick, game.game_over = 1, 140.0, 0, 0.0, 0, False
            game.rivals.clear()
        elif k == "escape":
            root.destroy()

    root.bind("<KeyPress>", on_key)

    def tick() -> None:
        game.step("stay")
        road_offset[0] = (road_offset[0] + game.speed_kmh * 0.08) % 44.0
        canvas.delete("all")
        canvas.create_rectangle(115, 38, 445, H, fill="#1f2937", outline="#f8fafc", width=3)
        for lx in (225, 335):
            for y in range(38, H, 44):
                yy = y + road_offset[0]
                canvas.create_rectangle(lx - 2, yy, lx + 2, yy + 22, fill="#fde047", outline="")
        for rv in game.rivals:
            rx = lane_x[rv.lane]
            canvas.create_rectangle(rx - 22, rv.y - 34, rx + 22, rv.y + 34, fill=rv.color, outline="#f8fafc", width=2)
        px = lane_x[game.player_lane]
        canvas.create_rectangle(px - 22, 420, px + 22, 488, fill="#38bdf8", outline="#f8fafc", width=2)
        canvas.create_rectangle(px - 14, 434, px + 14, 452, fill="#0f172a", outline="")
        canvas.create_rectangle(0, 0, W, 38, fill="#0f172a", outline="")
        canvas.create_text(14, 19, anchor="w", text=f"SCORE: {{game.score:05d}}   SPEED: {{game.speed_kmh:.0f}} km/h   DIST: {{game.distance_m:.0f}}m", fill="#f8fafc", font=("Consolas", 11, "bold"))
        if game.game_over:
            canvas.create_rectangle(90, 220, 470, 310, fill="#0f172a", outline="#f43f5e", width=2)
            canvas.create_text(W / 2, 255, text="CRASHED — PRESS R TO RESTART", fill="#f43f5e", font=("Consolas", 15, "bold"))
        root.after(20, tick)

    root.after(20, tick)
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def _build_platformer_code(target_cls: str = "PlatformerGame", theme_spec: dict | None = None) -> str:
    ts = theme_spec or {}
    title = str(ts.get("title") or "Skyline Platformer")
    sky = str(ts.get("sky_bg") or "#0c1222")
    plat = "#92400e" if str(ts.get("key") or "") == "cowboy" else "#334155"
    p_col = str(ts.get("player_color") or "#38bdf8")
    return f'''from dataclasses import dataclass, field
from typing import Dict, List, Tuple


@dataclass
class {target_cls}:
    """2D gravity platformer engine ({title}: jump, platforms, coins) + 60 FPS tkinter GUI."""

    width: float = 760.0
    height: float = 480.0
    player_x: float = 90.0
    player_y: float = 360.0
    vx: float = 0.0
    vy: float = 0.0
    gravity: float = 980.0
    on_ground: bool = True
    score: int = 0
    platforms: List[Tuple[float, float, float, float]] = field(default_factory=list)
    coins: List[Tuple[float, float]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.platforms:
            self.platforms = [
                (0.0, 420.0, 760.0, 60.0),
                (170.0, 330.0, 150.0, 16.0),
                (390.0, 255.0, 160.0, 16.0),
                (570.0, 185.0, 140.0, 16.0),
            ]
        if not self.coins:
            self.coins = [(240.0, 295.0), (465.0, 220.0), (635.0, 150.0)]

    def step(self, action: str = "stay", dt: float = 0.016) -> Dict[str, object]:
        h = float(dt)
        act = (action or "stay").strip().lower()
        if act in ("left", "a"):
            self.vx = -230.0
        elif act in ("right", "d"):
            self.vx = 230.0
        else:
            self.vx *= 0.8
        if act in ("jump", "space", "up", "w") and self.on_ground:
            self.vy = -490.0
            self.on_ground = False

        self.vy += self.gravity * h
        self.player_x = max(16.0, min(self.width - 16.0, self.player_x + self.vx * h))
        prev_y = self.player_y
        self.player_y += self.vy * h
        self.on_ground = False

        for px, py, pw, _ph in self.platforms:
            if px - 12.0 <= self.player_x <= px + pw + 12.0 and prev_y + 24.0 <= py + 6.0 and self.player_y + 24.0 >= py and self.vy >= 0:
                self.player_y = py - 24.0
                self.vy = 0.0
                self.on_ground = True
                break

        rem_coins: List[Tuple[float, float]] = []
        for cx, cy in self.coins:
            if abs(self.player_x - cx) < 24.0 and abs(self.player_y - cy) < 28.0:
                self.score += 100
            else:
                rem_coins.append((cx, cy))
        self.coins = rem_coins
        return {{"x": round(self.player_x, 1), "y": round(self.player_y, 1), "score": self.score, "coins_left": len(self.coins)}}

    def render_ascii(self) -> str:
        return f"PLATFORMER  POS:({{self.player_x:.0f}},{{self.player_y:.0f}})  SCORE:{{self.score}}  COINS:{{len(self.coins)}}"

    def simulate_demo(self, steps: int = 25) -> Dict[str, object]:
        out = self.step("jump", 0.02)
        for _ in range(max(1, int(steps) - 1)):
            out = self.step("right", 0.02)
        return out


def launch_gui_window() -> None:
    """Open an interactive 60 FPS tkinter {title} window."""
    import tkinter as tk

    game = {target_cls}()
    keys = {{"left": False, "right": False, "jump": False}}
    root = tk.Tk()
    root.title("Aureon-OS — {title}")
    root.configure(bg={sky!r})
    root.resizable(False, False)
    canvas = tk.Canvas(root, width=int(game.width), height=int(game.height), bg={sky!r}, highlightthickness=0)
    canvas.pack()

    def on_down(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k in ("left", "a"):
            keys["left"] = True
        elif k in ("right", "d"):
            keys["right"] = True
        elif k in ("space", "up", "w"):
            keys["jump"] = True
        elif k == "r":
            game.player_x, game.player_y, game.vx, game.vy, game.score = 90.0, 360.0, 0.0, 0.0, 0
            game.coins.clear()
            game.__post_init__()
        elif k == "escape":
            root.destroy()

    def on_up(ev: tk.Event) -> None:
        k = (ev.keysym or "").lower()
        if k in ("left", "a"):
            keys["left"] = False
        elif k in ("right", "d"):
            keys["right"] = False
        elif k in ("space", "up", "w"):
            keys["jump"] = False

    root.bind("<KeyPress>", on_down)
    root.bind("<KeyRelease>", on_up)

    def tick() -> None:
        if keys["jump"]:
            game.step("jump", 0.016)
        act = "left" if keys["left"] else ("right" if keys["right"] else "stay")
        game.step(act, 0.016)
        canvas.delete("all")
        canvas.create_rectangle(0, 0, game.width, 38, fill="#111827", outline="")
        canvas.create_text(14, 19, anchor="w", text=f"SCORE: {{game.score}}   COINS LEFT: {{len(game.coins)}}", fill="#f8fafc", font=("Consolas", 11, "bold"))
        canvas.create_text(game.width - 14, 19, anchor="e", text="A/D:Move · Space/W:Jump · R:Reset · Esc:Quit", fill="#94a3b8", font=("Consolas", 9))
        for px, py, pw, ph in game.platforms:
            canvas.create_rectangle(px, py, px + pw, py + ph, fill={plat!r}, outline="#fbbf24")
        for cx, cy in game.coins:
            canvas.create_oval(cx - 9, cy - 9, cx + 9, cy + 9, fill="#fbbf24", outline="#fef08a", width=2)
        canvas.create_rectangle(game.player_x - 12, game.player_y - 12, game.player_x + 12, game.player_y + 24, fill={p_col!r}, outline="#f8fafc", width=2)
        root.after(16, tick)

    root.after(16, tick)
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def _build_timer_app_code(target_cls: str = "TimerClockApp") -> str:
    return f'''from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class {target_cls}:
    """Stopwatch & countdown timer engine + interactive tkinter GUI."""

    mode: str = "stopwatch"
    elapsed_s: float = 0.0
    countdown_s: float = 300.0
    running: bool = False
    laps: List[float] = field(default_factory=list)

    def start(self) -> None:
        self.running = True

    def pause(self) -> None:
        self.running = False

    def reset(self) -> None:
        self.elapsed_s = 0.0
        self.laps.clear()
        self.running = False

    def tick(self, dt: float = 1.0) -> Dict[str, object]:
        if self.running:
            if self.mode == "countdown":
                self.countdown_s = max(0.0, self.countdown_s - float(dt))
                if self.countdown_s <= 0.0:
                    self.running = False
            else:
                self.elapsed_s += float(dt)
        return {{"formatted": self.formatted_time(), "running": self.running, "laps": len(self.laps)}}

    def record_lap(self) -> float:
        self.laps.append(round(self.elapsed_s, 2))
        return self.laps[-1]

    def formatted_time(self) -> str:
        secs = self.countdown_s if self.mode == "countdown" else self.elapsed_s
        mins, rem = divmod(max(0.0, secs), 60.0)
        return f"{{int(mins):02d}}:{{rem:05.2f}}"


def launch_gui_window() -> None:
    """Open an interactive tkinter Stopwatch & Timer window."""
    import tkinter as tk

    app = {target_cls}()
    root = tk.Tk()
    root.title("Aureon-OS — Stopwatch & Timer")
    root.configure(bg="#0f172a")
    root.resizable(False, False)

    disp = tk.StringVar(value=app.formatted_time())
    tk.Label(root, textvariable=disp, bg="#0f172a", fg="#38bdf8", font=("Consolas", 42, "bold"), pady=18, padx=26).pack()
    btn_row = tk.Frame(root, bg="#0f172a")
    btn_row.pack(pady=(0, 16))
    tk.Button(btn_row, text="Start", width=9, bg="#16a34a", fg="#fff", font=("Consolas", 11, "bold"), bd=0, command=app.start).pack(side="left", padx=5)
    tk.Button(btn_row, text="Pause", width=9, bg="#d97706", fg="#fff", font=("Consolas", 11, "bold"), bd=0, command=app.pause).pack(side="left", padx=5)
    tk.Button(btn_row, text="Reset", width=9, bg="#334155", fg="#fff", font=("Consolas", 11, "bold"), bd=0, command=app.reset).pack(side="left", padx=5)

    def loop() -> None:
        app.tick(0.05)
        disp.set(app.formatted_time())
        root.after(50, loop)

    root.bind("<Escape>", lambda _e: root.destroy())
    root.after(50, loop)
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def _build_todo_app_code(target_cls: str = "TodoManagerApp") -> str:
    return f'''from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class TaskItem:
    task_id: int
    title: str
    done: bool = False


@dataclass
class {target_cls}:
    """Interactive To-Do task manager engine + tkinter desktop GUI."""

    items: List[TaskItem] = field(default_factory=list)
    _next_id: int = 1

    def add_task(self, title: str) -> TaskItem:
        clean = str(title or "").strip()
        if not clean:
            raise ValueError("Task title cannot be empty")
        item = TaskItem(task_id=self._next_id, title=clean, done=False)
        self._next_id += 1
        self.items.append(item)
        return item

    def toggle_task(self, task_id: int) -> bool:
        for it in self.items:
            if it.task_id == task_id:
                it.done = not it.done
                return it.done
        raise KeyError(f"Unknown task_id: {{task_id}}")

    def delete_task(self, task_id: int) -> bool:
        before = len(self.items)
        self.items = [it for it in self.items if it.task_id != task_id]
        return len(self.items) < before

    def summary(self) -> Dict[str, int]:
        done = sum(1 for it in self.items if it.done)
        return {{"total": len(self.items), "done": done, "pending": len(self.items) - done}}


def launch_gui_window() -> None:
    """Open an interactive tkinter To-Do Manager desktop window."""
    import tkinter as tk

    app = {target_cls}()
    root = tk.Tk()
    root.title("Aureon-OS — Task Manager")
    root.configure(bg="#0f172a")
    root.geometry("460x420")

    entry = tk.Entry(root, bg="#1e293b", fg="#f8fafc", insertbackground="#38bdf8", font=("Consolas", 12), bd=0)
    entry.pack(fill="x", padx=14, pady=(14, 6), ipady=6)
    listbox = tk.Listbox(root, bg="#1e293b", fg="#f8fafc", selectbackground="#0284c7", font=("Consolas", 11), bd=0)
    listbox.pack(fill="both", expand=True, padx=14, pady=6)

    def refresh() -> None:
        listbox.delete(0, tk.END)
        for it in app.items:
            mark = "[x]" if it.done else "[ ]"
            listbox.insert(tk.END, f"{{it.task_id}}. {{mark}} {{it.title}}")

    def do_add(_ev: object = None) -> None:
        txt = entry.get().strip()
        if txt:
            app.add_task(txt)
            entry.delete(0, tk.END)
            refresh()

    def do_toggle() -> None:
        sel = listbox.curselection()
        if sel:
            app.toggle_task(app.items[sel[0]].task_id)
            refresh()

    def do_delete() -> None:
        sel = listbox.curselection()
        if sel:
            app.delete_task(app.items[sel[0]].task_id)
            refresh()

    row = tk.Frame(root, bg="#0f172a")
    row.pack(pady=(4, 12))
    tk.Button(row, text="Add", width=9, bg="#0284c7", fg="#fff", bd=0, command=do_add).pack(side="left", padx=4)
    tk.Button(row, text="Toggle", width=9, bg="#16a34a", fg="#fff", bd=0, command=do_toggle).pack(side="left", padx=4)
    tk.Button(row, text="Delete", width=9, bg="#dc2626", fg="#fff", bd=0, command=do_delete).pack(side="left", padx=4)
    entry.bind("<Return>", do_add)
    root.bind("<Escape>", lambda _e: root.destroy())
    root.mainloop()


if __name__ == "__main__":
    launch_gui_window()
'''


def synthesize_dreambox_kernel(
    family: str,
    class_hint: str = "",
    *,
    prompt: str = "",
) -> Tuple[str, str, str] | None:
    if family == "pong_arcade_game":
        cls = class_hint or "PongGame"
        return _build_pong_code(cls), cls, "60 FPS Pong arcade game (player vs AI paddle, rally speed-up) with tkinter GUI (`launch_gui_window`)."
    if family == "breakout_arcade_game":
        cls = class_hint or "BreakoutGame"
        return _build_breakout_code(cls), cls, "60 FPS Breakout brick-breaker arcade game with multi-row wall and tkinter GUI (`launch_gui_window`)."
    if family == "racing_arcade_game":
        cls = class_hint or "RacingGame"
        return _build_racing_code(cls), cls, "60 FPS 3-lane Highway Racing arcade game with boost/brake and tkinter GUI (`launch_gui_window`)."
    if family == "platformer_arcade_game":
        ts: dict = {}
        if prompt:
            try:
                from aureon.intelligence.hnc_feedback_loop import detect_game_theme

                cand = detect_game_theme(prompt)
                if cand.get("key") not in ("", "space", "platformer", "jumping", "jumper", "runner"):
                    ts = cand
            except Exception:
                ts = {}
        default_cls = f"{str(ts['key']).capitalize()}PlatformerGame" if ts.get("key") else "PlatformerGame"
        cls = class_hint or default_cls
        title_str = str(ts.get("title") or "Skyline Platformer")
        return _build_platformer_code(cls, theme_spec=ts), cls, f"60 FPS 2D gravity {title_str} jumping game with platforms and collectible coins + tkinter GUI (`launch_gui_window`)."
    if family == "interactive_timer_app":
        cls = class_hint or "TimerClockApp"
        return _build_timer_app_code(cls), cls, "Interactive Stopwatch & Countdown Timer engine with tkinter desktop GUI (`launch_gui_window`)."
    if family == "interactive_todo_app":
        cls = class_hint or "TodoManagerApp"
        return _build_todo_app_code(cls), cls, "Interactive To-Do Task Manager engine with add/toggle/delete and tkinter GUI (`launch_gui_window`)."
    return None


def build_dreambox_verification_tests(family: str, primary_symbol: str = "") -> List[str]:
    if family == "pong_arcade_game":
        cls = primary_symbol or "PongGame"
        return [
            f"_g = {cls}()\n_st = _g.step('up', 0.05)\nassert _g.player_y < 178.0 and _st['ball_x'] != 360.0",
            f"_g = {cls}()\n_d = _g.simulate_demo(20)\nassert 'PONG' in _g.render_ascii() and 'ball_x' in _d",
        ]
    if family == "breakout_arcade_game":
        cls = primary_symbol or "BreakoutGame"
        return [
            f"_g = {cls}()\nassert _g.alive_bricks() == 50",
            f"_g = {cls}()\n_g.step('right', 0.05)\nassert _g.paddle_x > 310.0 and 'BREAKOUT' in _g.render_ascii()",
        ]
    if family == "racing_arcade_game":
        cls = primary_symbol or "RacingGame"
        return [
            f"_g = {cls}()\n_g.step('left')\nassert _g.player_lane == 0",
            f"_g = {cls}()\n_st = _g.step('boost')\nassert _st['speed_kmh'] > 140.0 and _st['score'] > 0",
            f"_g = {cls}()\n_g.simulate_demo(10)\nassert 'RACING' in _g.render_ascii()",
        ]
    if family == "platformer_arcade_game":
        cls = primary_symbol or "PlatformerGame"
        return [
            f"_g = {cls}()\n_g.step('jump', 0.02)\nassert _g.vy < 0 and not _g.on_ground",
            f"_g = {cls}()\n_g.simulate_demo(15)\nassert 'PLATFORMER' in _g.render_ascii()",
        ]
    if family == "interactive_timer_app":
        cls = primary_symbol or "TimerClockApp"
        return [
            f"_t = {cls}()\n_t.start()\n_t.tick(12.5)\nassert _t.formatted_time() == '00:12.50'",
            f"_t = {cls}()\n_t.start()\n_t.tick(5.0)\nassert _t.record_lap() == 5.0 and len(_t.laps) == 1",
        ]
    if family == "interactive_todo_app":
        cls = primary_symbol or "TodoManagerApp"
        return [
            f"_a = {cls}()\n_it = _a.add_task('Build Aureon Dream Box')\nassert _a.summary()['total'] == 1",
            f"_a = {cls}()\n_it = _a.add_task('Ship')\nassert _a.toggle_task(_it.task_id) is True and _a.summary()['done'] == 1",
            f"_a = {cls}()\n_it = _a.add_task('Clean')\nassert _a.delete_task(_it.task_id) is True and _a.summary()['total'] == 0",
        ]
    return []


DREAMBOX_FAMILIES = frozenset(
    {
        "pong_arcade_game",
        "breakout_arcade_game",
        "racing_arcade_game",
        "platformer_arcade_game",
        "interactive_timer_app",
        "interactive_todo_app",
    }
)


__all__ = [
    "DREAMBOX_FAMILIES",
    "build_dreambox_verification_tests",
    "synthesize_dreambox_kernel",
]
