#!/usr/bin/env python3
"""100% In-House Sovereign Aureon-OS + Aureon 7B LLM Agent Harness (CLI & Loopback UI).

Powered end-to-end by `aureon.operator.sovereign_autonomous_cognition`:
  - Fail-closed Authority & Secret Protection Guard
  - Typo-resilient natural-language perception + step-by-step `task_plan`
  - Universal Prompt Router + deterministic Fleadh Swarm Council (`swarm_council`)
  - Guarded Repo & Connectome Tools (`read_repo_file`, `list_repo`, `repo_search`,
    `sense_organism`, `list_organism`, `list_skills`, `code_validate`)
  - Live Keyed APIs (NOAA, NASA, USGS, Alpaca, Kraken, Binance) & Live Faculties
  - Live Wikipedia & Open-Web Acquisition
  - Autonomous `CodeArchitect` Skill Authoring, Existing Skill Execution & Sandbox
  - 12-Scenario Live Benchmark Scorecard (`scripts/benchmarks/benchmark_agent_harness.py`)
  - Local `aureon-7b-v65k` GPU inference (`http://127.0.0.1:11435/v1`) + HNC Gears

Zero external LLMs (`borrowed_model_fallback=False`).

Usage:
  python scripts/talk_to_aureon.py --repl
  python scripts/talk_to_aureon.py --say "whats the enegery look like"
  python scripts/talk_to_aureon.py --serve --port 8792
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

logging.basicConfig(level=logging.WARNING, format="%(levelname)s:%(name)s:%(message)s")
for _noisy in (
    "QueenConsciousnessMeasurement",
    "aureon.harmonic",
    "aureon.harmonic.aureon_schumann_resonance_bridge",
    "aureon.data_feeds",
    "aureon.data_feeds.aureon_space_weather_bridge",
    "aureon.queen",
    "aureon.intelligence",
    "aureon.core",
    "aureon.code_architect",
    "aureon.operator",
):
    logging.getLogger(_noisy).setLevel(logging.ERROR)

REPO_ROOT = Path(__file__).resolve().parents[1]
TRAINING_DIR = REPO_ROOT / "training"
SCRIPTS_DIR = REPO_ROOT / "scripts"
BENCHMARKS_DIR = SCRIPTS_DIR / "benchmarks"
NLTK_DIR = REPO_ROOT / ".venv" / "nltk_data"
for _p in (str(REPO_ROOT), str(TRAINING_DIR), str(SCRIPTS_DIR), str(BENCHMARKS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
if NLTK_DIR.is_dir():
    os.environ.setdefault("NLTK_DATA", str(NLTK_DIR))

from aureon.code_architect.skill_library import get_skill_library
from aureon.core.hnc_llm_gears import capture_organism
from aureon.intelligence.aureon_natural_language_matrix import (
    VOICE_PROTOTYPES,
    _DIALECT_VOICE_FRAMES,
)
from aureon.intelligence.aureon_neural_audio import get_neural_audio_engine
from aureon.operator.sovereign_autonomous_cognition import (
    SovereignAutonomousCognition,
    query_aureon_7b,
    synthesize_and_execute_skill,
    tool_author_story_or_book,
    tool_obsidian_status,
    tool_obsidian_sync_connectome,
)
from benchmark_agent_harness import BENCHMARK_STATE_PATH, run_agent_harness_benchmark

LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
ALLOWED_LOOPBACK_ORIGINS = frozenset({
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:8792",
    "http://localhost:8792",
    "http://127.0.0.1:8080",
    "http://localhost:8080",
})


def _load_saved_benchmark() -> dict[str, Any]:
    if BENCHMARK_STATE_PATH.is_file():
        try:
            data = json.loads(BENCHMARK_STATE_PATH.read_text(encoding="utf-8", errors="replace"))
            if isinstance(data, dict):
                return data
        except Exception:
            pass
    return {"ok": False, "status": "not_run_yet", "summary": {}, "scenarios": []}


WEB_UI_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Aureon-OS LLM Agent Harness — 100% In-House</title>
<style>
  :root {
    --bg: #070b14; --panel: #0e1626; --panel-2: #131f35; --surface: #0a101d;
    --border: #20314f; --text: #e6eefc; --muted: #8ea4c8;
    --accent: #38bdf8; --gold: #f5c542; --green: #34d399; --red: #f87171;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: radial-gradient(circle at top right, #10203b 0%, var(--bg) 55%);
    color: var(--text); min-height: 100vh; display: flex; flex-direction: column;
  }
  header {
    padding: 12px 20px; border-bottom: 1px solid var(--border);
    background: rgba(14, 22, 38, 0.94); display: flex; flex-wrap: wrap;
    align-items: center; justify-content: space-between; gap: 12px;
  }
  .brand { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .dot { width: 10px; height: 10px; border-radius: 50%; background: var(--green); box-shadow: 0 0 10px var(--green); }
  .brand h1 { margin: 0; font-size: 16px; letter-spacing: 0.2px; }
  .badge {
    font-size: 11px; padding: 3px 9px; border-radius: 999px;
    border: 1px solid var(--border); background: var(--panel-2); color: var(--accent);
  }
  .badge.pass { color: var(--green); border-color: rgba(52, 211, 153, 0.45); }
  .badge.fail { color: var(--red); border-color: rgba(248, 113, 113, 0.45); }
  .telemetry { display: flex; flex-wrap: wrap; gap: 7px; font-size: 12px; color: var(--muted); }
  .pill { background: var(--panel-2); border: 1px solid var(--border); border-radius: 8px; padding: 4px 9px; }
  .pill strong { color: var(--text); }

  /* Modern Web Guidance: single-row scrollable tablist with non-color underline */
  .tablist {
    display: flex; overflow-x: auto; gap: 4px; padding: 0 20px;
    background: var(--surface); border-bottom: 1px solid var(--border);
    scroll-snap-type: inline proximity;
  }
  .tablist [role="tab"] {
    position: relative; flex: none; scroll-snap-align: start;
    background: transparent; color: var(--muted); border: none; border-radius: 0;
    padding: 11px 16px; font-size: 13px; cursor: pointer; white-space: nowrap;
  }
  .tablist [role="tab"]:hover { color: var(--text); }
  .tablist [role="tab"][aria-selected="true"] { color: var(--accent); }
  .tablist [role="tab"][aria-selected="true"]::after {
    content: ""; position: absolute; inset: auto 0 0;
    border-block-end: 3px solid var(--accent);
  }
  [role="tabpanel"] { flex: 1; display: flex; flex-direction: column; min-height: 0; }
  [role="tabpanel"][hidden] { display: none; }
  .panel-inner { padding: 16px 20px; flex: 1; display: flex; flex-direction: column; gap: 14px; min-height: 0; }

  .console-grid {
    display: grid; grid-template-columns: minmax(0, 1.8fr) minmax(300px, 1fr); gap: 16px;
    flex: 1; min-height: 62vh;
  }
  @media (max-width: 980px) { .console-grid { grid-template-columns: 1fr; } }

  .card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
    display: flex; flex-direction: column; min-height: 0; overflow: hidden;
  }
  .card-head {
    padding: 10px 14px; border-bottom: 1px solid var(--border); background: #0c1424;
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center; justify-content: space-between;
    font-size: 12px; color: var(--muted);
  }
  .card-body { padding: 14px; overflow-y: auto; flex: 1; display: flex; flex-direction: column; gap: 12px; }
  select, input[type="text"], input[type="search"], button {
    background: var(--panel-2); color: var(--text); border: 1px solid var(--border);
    border-radius: 8px; padding: 6px 10px; font-size: 12px;
  }
  button { cursor: pointer; }
  button:hover { border-color: var(--accent); }
  button:disabled { opacity: 0.55; cursor: wait; }
  .btn-primary { background: linear-gradient(135deg, #0ea5e9, #2563eb); border: none; font-weight: 600; padding: 8px 16px; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; }
  .chip { font-size: 11px; padding: 5px 9px; color: var(--muted); }
  .chip:hover { color: var(--text); }

  .msg { padding: 12px 14px; border-radius: 11px; line-height: 1.55; white-space: pre-wrap; font-size: 13.5px; }
  .msg.user { align-self: flex-end; max-width: 82%; background: #173055; border: 1px solid #2b4e83; }
  .msg.aureon { align-self: flex-start; max-width: 96%; background: #0b1220; border: 1px solid var(--border); cursor: pointer; }
  .msg.aureon.selected { border-color: var(--accent); }
  .meta { margin-top: 8px; font-size: 11px; color: var(--muted); display: flex; flex-wrap: wrap; gap: 6px; }
  .tag { background: #0f1b31; border: 1px solid var(--border); border-radius: 6px; padding: 2px 7px; color: var(--accent); }
  .tag.skill { color: var(--green); }
  .tag.guard { color: var(--gold); }
  details { margin-top: 8px; border-top: 1px solid var(--border); padding-top: 7px; font-size: 12px; color: var(--muted); }
  summary { cursor: pointer; color: var(--gold); font-weight: 600; }
  pre {
    background: #060a12; border: 1px solid var(--border); border-radius: 8px;
    padding: 10px; overflow-x: auto; color: #cbd5e1; font-size: 11.5px; white-space: pre-wrap; margin: 6px 0 0;
  }
  .composer-bar {
    padding: 12px 14px; border-top: 1px solid var(--border); background: #0c1424;
    display: flex; gap: 10px; align-items: stretch;
  }
  textarea {
    flex: 1; resize: none; min-height: 46px; padding: 10px 12px; border-radius: 10px;
    background: var(--panel-2); color: var(--text); border: 1px solid var(--border);
    font-family: inherit; font-size: 13.5px;
  }
  textarea:focus { outline: none; border-color: var(--accent); }

  .step-item {
    border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px;
    background: #0b1220; font-size: 12px;
  }
  .step-item strong { color: var(--accent); }
  .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }
  .kpi {
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px;
  }
  .kpi-label { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.4px; }
  .kpi-val { font-size: 20px; font-weight: 700; margin-top: 4px; color: var(--text); }
  .kpi-val.green { color: var(--green); }

  /* Modern Web Guidance: Responsive Table with sticky headers + container query */
  .table-wrapper {
    overflow: auto; max-inline-size: 100%; max-block-size: min(560px, 68vh);
    container-type: inline-size; border: 1px solid var(--border); border-radius: 10px;
    background: var(--panel);
  }
  table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 12.5px; }
  caption { text-align: left; padding: 10px 14px; font-weight: 600; color: var(--muted); background: #0c1424; border-bottom: 1px solid var(--border); }
  thead { position: sticky; inset-block-start: 0; z-index: 2; }
  thead th {
    background: #0c1424; color: var(--muted); text-align: left; padding: 10px 12px;
    border-bottom: 1px solid var(--border); font-weight: 600; white-space: nowrap;
  }
  tbody th {
    position: sticky; inset-inline-start: 0; background: #0e1626; text-align: left;
    padding: 10px 12px; border-bottom: 1px solid var(--border); font-weight: 600; color: var(--accent);
  }
  tbody td { padding: 10px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }
  @container (width < 640px) {
    table, thead, tbody, tr, th, td { display: block; }
    thead { display: none; }
    tr { margin-block-end: 12px; border: 1px solid var(--border); border-radius: 8px; }
    tbody th { position: sticky; inset-block-start: 0; z-index: 2; background: #131f35; }
    table { --l2: "Category"; --l3: "Tools / Proof"; --l4: "Latency"; --l5: "Result"; --l6: "Actions"; }
    td:nth-child(2)::before { content: var(--l2) ": "; color: var(--muted); font-weight: 600; }
    td:nth-child(3)::before { content: var(--l3) ": "; color: var(--muted); font-weight: 600; }
    td:nth-child(4)::before { content: var(--l4) ": "; color: var(--muted); font-weight: 600; }
    td:nth-child(5)::before { content: var(--l5) ": "; color: var(--muted); font-weight: 600; }
    td:nth-child(6)::before { content: var(--l6) ": "; color: var(--muted); font-weight: 600; }
  }

  .skill-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }
  .skill-card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 12px;
    display: flex; flex-direction: column; gap: 8px;
  }
  .skill-card h3 { margin: 0; font-size: 13.5px; color: var(--accent); word-break: break-word; }
  .skill-card p { margin: 0; font-size: 12px; color: var(--muted); line-height: 1.45; }

  /* Modern Web Guidance: native modal <dialog> scroll containment */
  dialog {
    background: var(--panel); color: var(--text); border: 1px solid var(--border);
    border-radius: 12px; max-width: min(820px, 92vw); width: 100%; padding: 0;
  }
  dialog:modal { overscroll-behavior: contain; }
  dialog::backdrop {
    background: rgba(3, 7, 18, 0.78); overflow: hidden; overscroll-behavior: contain;
  }
  .dlg-head {
    padding: 14px 18px; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
  }
  .dlg-head h1 { margin: 0; font-size: 16px; }
  .dlg-body { padding: 16px 18px; max-height: 70vh; overflow-y: auto; font-size: 13px; }
</style>
</head>
<body>
<header>
  <div class="brand">
    <span class="dot"></span>
    <h1>Aureon-OS Sovereign LLM Agent Harness</h1>
    <span class="badge pass">AUTONOMY: FULL · MAY_ACT · ARMED</span>
    <span class="badge">100% In-House · aureon-7b-v65k · 18/18 Tools</span>
  </div>
  <div class="telemetry" id="telemetry">Loading live organism telemetry...</div>
</header>

<div class="tablist" role="tablist" aria-label="Aureon Agent Harness views">
  <button type="button" role="tab" id="tab-console" aria-selected="true" onclick="selectTab('console')">Natural-Language Agent Console</button>
  <button type="button" role="tab" id="tab-monitor" aria-selected="false" onclick="selectTab('monitor')">Live Voice, Story Studio &amp; Monitor</button>
  <button type="button" role="tab" id="tab-bench" aria-selected="false" onclick="selectTab('bench')">Scenario Benchmarks (20)</button>
  <button type="button" role="tab" id="tab-skills" aria-selected="false" onclick="selectTab('skills')">Skill Library &amp; CodeArchitect</button>
</div>

<div role="tabpanel" id="panel-console" aria-labelledby="tab-console">
  <div class="panel-inner">
    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;">
      <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
        <label style="font-size:12px;color:var(--muted)">Voice:
          <select id="voice">
            <option value="">Auto (Natural)</option>
            <option value="banksman">Banksman</option>
            <option value="street_poet">Street Poet</option>
            <option value="poet">The Poet</option>
            <option value="gangster">Gangster</option>
          </select>
        </label>
        <label style="font-size:12px;color:var(--muted)">Dialect:
          <select id="dialect">
            <option value="">Auto</option>
            <option value="standard_plain">Standard Plain</option>
            <option value="ulster_belfast">Ulster / Belfast</option>
            <option value="dublin_irish">Dublin Irish</option>
            <option value="scottish_ulster_scots">Scottish</option>
            <option value="london_mle_cockney">London MLE</option>
          </select>
        </label>
        <button type="button" onclick="resetSession()">Reset Session</button>
      </div>
      <div class="chips">
        <button type="button" class="chip" onclick="quickAsk('whats the enegery and fluid turbulence look like right now?')">Energy + NOAA</button>
        <button type="button" class="chip" onclick="quickAsk('whats goining on in the world across news, earthquakes, NASA asteroids, and our live exchange accounts?')">World + APIs</button>
        <button type="button" class="chip" onclick="quickAsk('Convene the swarm to correlate Kraken trading margin readiness, HNC research corpus coherence, and capability benchmark status.')">Swarm Council</button>
        <button type="button" class="chip" onclick="quickAsk('Touch and weave aureon.operator.sovereign_autonomous_cognition into the connectome and publish a live connectome pulse.')">Weave &amp; Pulse Connectome</button>
        <button type="button" class="chip" onclick="quickAsk('Publish a live autonomous mutation thought to ThoughtBus topic cognition.live.benchmark and broadcast it across the Mycelium mesh.')">Publish Bus + Mycelium</button>
        <button type="button" class="chip" onclick="quickAsk('Write and patch an AST-validated live Python probe module at queen_strategies/aureon_live_mutation_probe.py using SafeCodeControl auto-approval and verify the patched file.')">Write &amp; Patch Live Module</button>
        <button type="button" class="chip" onclick="quickAsk('Submit a goal contract and enqueue an autonomous work order on OrganismContractStack to continuously benchmark Connectome and HNC coherence.')">Enqueue Work Order</button>
        <button type="button" class="chip" onclick="quickAsk('Run execute_shell with command \'git --version\' and check skill_base_status and read_state.')">Safe Shell Check</button>
      </div>
    </div>

    <div class="console-grid">
      <div class="card">
        <div class="card-head">
          <span>Autonomous Natural-Language Dialogue</span>
          <span>Click any Aureon turn to inspect its execution plan</span>
        </div>
        <div class="card-body" id="chat">
          <div class="msg aureon">Aureon-OS Sovereign Agent Harness is live and armed. Send any natural-language task: Aureon automatically normalizes typos, plans multi-step tool dispatch, convenes the Fleadh Swarm Council across domains, queries live keyed APIs (NOAA, NASA, USGS, Alpaca, Kraken, Binance) and Wikipedia, inspects the repo and Connectome, authors &amp; sandbox-runs CodeArchitect skills, and synthesizes with local aureon-7b-v65k on your RTX 5060.</div>
        </div>
        <div class="composer-bar">
          <textarea id="input" placeholder="Send any natural-language task or question to Aureon... (Enter to send, Shift+Enter for newline)"></textarea>
          <button type="button" class="btn-primary" id="sendBtn" onclick="sendMessage()">Run Task</button>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <span>Execution Plan &amp; Provenance Inspector</span>
          <span id="inspector-badge" class="badge">Ready</span>
        </div>
        <div class="card-body" id="inspector">
          <div style="color:var(--muted);font-size:12.5px;">Run any natural-language prompt to view live step-by-step task decomposition, Fleadh Swarm Council cluster Γ scores, guarded tools, live APIs, citations, and local aureon-7b-v65k neural timing.</div>
        </div>
      </div>
    </div>
  </div>
</div>

<div role="tabpanel" id="panel-monitor" aria-labelledby="tab-monitor" hidden>
  <div class="panel-inner">
    <div role="toolbar" aria-label="Neural voice and live monitoring controls" style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;">
      <div role="group" aria-label="Microphone and speaker controls" style="display:flex;flex-wrap:wrap;gap:8px;">
        <button type="button" id="micToggleBtn" aria-pressed="false" onclick="toggleMic()">Start Live Mic</button>
        <button type="button" onclick="listenOnceMic()">Listen Once</button>
        <button type="button" id="autoSpeakBtn" aria-pressed="false" onclick="toggleAutoSpeak()">Auto-Speak Replies</button>
        <button type="button" id="deskArmBtn" aria-pressed="false" onclick="toggleDesktopArm()">Arm Desktop Live</button>
        <button type="button" onclick="refreshMonitor()">Refresh Monitor</button>
      </div>
      <p role="status" id="monitor-status" style="margin:0;font-size:12px;color:var(--accent);"></p>
    </div>
    <div class="kpi-grid" id="monitor-kpis"></div>
    <div class="console-grid" style="min-height:46vh;">
      <div class="card">
        <div class="card-head"><span>Neural Voice &amp; Story/Book Studio (Kokoro-82M + Piper VITS)</span><span>100% Open-Source Offline Audio</span></div>
        <div class="card-body">
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <input type="text" id="speakText" style="flex:1;min-width:220px;" placeholder="Speak any text aloud in Aureon's neural voice (Kokoro-82M / Piper VITS)..." />
            <button type="button" class="btn-primary" onclick="speakCustom(false)">Speak Aloud</button>
            <button type="button" onclick="speakCustom(true)">12-Stage Pipeline</button>
          </div>
          <audio id="voiceAudioPlayer" controls preload="none" aria-label="Synthesized Aureon neural voice playback" style="width:100%;"></audio>
          <div style="display:flex;gap:8px;flex-wrap:wrap;border-top:1px solid var(--border);padding-top:10px;">
            <input type="text" id="storyPrompt" style="flex:1;min-width:220px;" placeholder="Write & narrate a story, book chapter, screenplay scene, or essay..." />
            <button type="button" class="btn-primary" id="storyBtn" onclick="authorStory()">Author &amp; Narrate</button>
          </div>
          <div id="story-preview" style="font-size:12.5px;white-space:pre-wrap;color:var(--text);"></div>
        </div>
      </div>
      <div class="card">
        <div class="card-head"><span>Live Voice Transcripts &amp; Organism Mutation Stream</span><span>Auto-refresh 3s</span></div>
        <div class="card-body" id="monitor-feed" style="font-size:12px;">Loading live voice &amp; mutation feed...</div>
      </div>
    </div>
  </div>
</div>

<div role="tabpanel" id="panel-bench" aria-labelledby="tab-bench" hidden>
  <div class="panel-inner">
    <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;">
      <div>
        <strong style="font-size:15px;">18-Scenario Live Benchmark (12 Cognition + 6 Live Organism Mutations)</strong>
        <div id="bench-meta" style="font-size:12px;color:var(--muted);margin-top:2px;">Loading latest benchmark receipt...</div>
      </div>
      <div style="display:flex;gap:8px;">
        <button type="button" onclick="loadBenchmark()">Refresh</button>
        <button type="button" class="btn-primary" id="runBenchBtn" onclick="runLiveBenchmark()">Run All 18 Live Benchmarks</button>
      </div>
    </div>
    <div class="kpi-grid" id="bench-kpis"></div>
    <div tabindex="0" role="region" aria-labelledby="bench-caption" class="table-wrapper">
      <table>
        <caption id="bench-caption">Aureon-OS + aureon-7b-v65k Scenario Use-Case Scorecard</caption>
        <thead>
          <tr>
            <th>Scenario</th>
            <th>Category</th>
            <th>Tools, Swarm &amp; Skill Proof</th>
            <th>Latency</th>
            <th>Verdict</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody id="bench-rows"></tbody>
      </table>
    </div>
  </div>
</div>

<div role="tabpanel" id="panel-skills" aria-labelledby="tab-skills" hidden>
  <div class="panel-inner">
    <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;">
      <input type="text" id="forgeGoal" style="flex:1;min-width:260px;" placeholder="Forge & run a new CodeArchitect skill in natural language (e.g. calculate solar-Schumann HNC coupling index)..." />
      <button type="button" class="btn-primary" id="forgeBtn" onclick="forgeSkill()">Forge &amp; Run Skill</button>
      <input type="search" id="skillFilter" placeholder="Filter skills..." oninput="renderSkills()" />
    </div>
    <div id="forge-result"></div>
    <div class="skill-grid" id="skill-grid"></div>
  </div>
</div>

<dialog id="detailDialog" aria-labelledby="dlg-title" closedby="any">
  <div class="dlg-head">
    <h1 id="dlg-title">Inspector</h1>
    <form method="dialog"><button type="submit" value="close">Close</button></form>
  </div>
  <div class="dlg-body" id="dlg-body"></div>
</dialog>

<script>
const chatEl = document.getElementById("chat");
const inputEl = document.getElementById("input");
const sendBtn = document.getElementById("sendBtn");
const telemetryEl = document.getElementById("telemetry");
const inspectorEl = document.getElementById("inspector");
const inspectorBadge = document.getElementById("inspector-badge");
const dialogEl = document.getElementById("detailDialog");
const dlgTitle = document.getElementById("dlg-title");
const dlgBody = document.getElementById("dlg-body");

let skillsCache = [];
let benchCache = null;

dialogEl.addEventListener("close", () => { dialogEl.returnValue = ""; });
if (!("closedBy" in HTMLDialogElement.prototype)) {
  const outside = (e) => {
    const r = dialogEl.getBoundingClientRect();
    return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
  };
  let downOut = false;
  dialogEl.addEventListener("pointerdown", (e) => { downOut = outside(e); });
  dialogEl.addEventListener("pointerup", (e) => { if (downOut && outside(e)) dialogEl.close(); });
}

function escapeHtml(str) {
  return String(str ?? "").replace(/[&<>"]/g, (c) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;" }[c]));
}

function selectTab(name) {
  const names = ["console", "monitor", "bench", "skills"];
  for (const n of names) {
    document.getElementById("tab-" + n).setAttribute("aria-selected", String(n === name));
    document.getElementById("panel-" + n).hidden = n !== name;
  }
  if (name === "monitor") refreshMonitor();
  if (name === "bench") loadBenchmark();
  if (name === "skills") loadSkills();
}

let monitorData = null;
async function refreshMonitor() {
  try {
    const r = await fetch("/api/monitor", { cache: "no-store" });
    if (!r.ok) return;
    monitorData = await r.json();
    const na = monitorData.neural_audio || {};
    const mic = monitorData.mic || {};
    const desk = monitorData.desktop || {};
    const hnc = (monitorData.telemetry || {}).hnc || {};
    const micBtn = document.getElementById("micToggleBtn");
    const spkBtn = document.getElementById("autoSpeakBtn");
    const dskBtn = document.getElementById("deskArmBtn");
    if (micBtn) { micBtn.setAttribute("aria-pressed", String(Boolean(mic.running))); micBtn.textContent = mic.running ? "Stop Live Mic" : "Start Live Mic"; }
    if (spkBtn) { spkBtn.setAttribute("aria-pressed", String(Boolean(mic.auto_speak))); }
    if (dskBtn) { dskBtn.setAttribute("aria-pressed", String(Boolean(desk.armed && !desk.dry_run))); dskBtn.textContent = (desk.armed && !desk.dry_run) ? "Disarm Desktop" : "Arm Desktop Live"; }
    document.getElementById("monitor-kpis").innerHTML = `
      <div class="kpi"><div class="kpi-label">Kokoro-82M Neural</div><div class="kpi-val green">${(na.kokoro || {}).ready ? "24 kHz READY" : "OFF"}</div></div>
      <div class="kpi"><div class="kpi-label">Piper Regional VITS</div><div class="kpi-val green">${((na.piper || {}).voices || []).length} Voices</div></div>
      <div class="kpi"><div class="kpi-label">Faster-Whisper + VAD</div><div class="kpi-val green">${(na.whisper || {}).ready ? "LOCAL READY" : "OFF"}</div></div>
      <div class="kpi"><div class="kpi-label">Live HNC Step</div><div class="kpi-val">${hnc.step ?? "—"} · Γ=${hnc.coherence_gamma != null ? Number(hnc.coherence_gamma).toFixed(3) : "—"}</div></div>
      <div class="kpi"><div class="kpi-label">Authored Stories</div><div class="kpi-val">${(monitorData.authored_stories || []).length}</div></div>
      <div class="kpi"><div class="kpi-label">Desktop Control</div><div class="kpi-val">${desk.armed ? (desk.dry_run ? "DRY-RUN" : "LIVE ARMED") : "DISARMED"}</div></div>
    `;
    const voices = (monitorData.recent_voice_turns || []).map(v =>
      `<div class="step-item"><strong>[${escapeHtml(v.tts_backend || "voice")}]</strong> ${escapeHtml(v.heard || "")}<div style="color:var(--muted);margin-top:3px;">${escapeHtml((v.spoken || v.reply || "").slice(0, 220))}</div></div>`
    ).join("");
    const muts = (monitorData.recent_mutations || []).slice(0, 6).map(m =>
      `<div class="step-item"><strong>mut: ${escapeHtml(m.event || m.type || "audit")}</strong><div style="color:var(--muted);font-family:monospace;">${escapeHtml(JSON.stringify(m).slice(0, 160))}</div></div>`
    ).join("");
    document.getElementById("monitor-feed").innerHTML = `
      <div style="font-size:11px;color:var(--accent);font-weight:600;text-transform:uppercase;">Live Voice Exchanges</div>
      ${voices || '<div class="step-item">No voice turns logged yet — speak or click Speak Aloud.</div>'}
      <div style="font-size:11px;color:var(--green);font-weight:600;text-transform:uppercase;margin-top:6px;">Recent Live Organism Mutations</div>
      ${muts || '<div class="step-item">No mutations logged yet.</div>'}
    `;
  } catch {}
}
setInterval(() => {
  if (!document.getElementById("panel-monitor").hidden) refreshMonitor();
}, 3000);

async function toggleMic() {
  const running = Boolean(monitorData && monitorData.mic && monitorData.mic.running);
  const r = await fetch("/api/voice/mic", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: running ? "stop" : "start" }) });
  const d = await r.json();
  document.getElementById("monitor-status").textContent = d.message || (d.running ? "Live microphone active" : "Live microphone stopped");
  refreshMonitor();
}
async function listenOnceMic() {
  document.getElementById("monitor-status").textContent = "Listening through microphone...";
  const r = await fetch("/api/voice/mic", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "listen_once" }) });
  const d = await r.json();
  document.getElementById("monitor-status").textContent = d.ok ? ("Heard: " + d.heard) : ("Mic: " + (d.reason || d.error || "no speech"));
  refreshMonitor();
}
async function toggleAutoSpeak() {
  const r = await fetch("/api/voice/mic", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "toggle_auto_speak" }) });
  const d = await r.json();
  document.getElementById("monitor-status").textContent = "Auto-speak replies: " + (d.auto_speak ? "ON" : "OFF");
  refreshMonitor();
}
async function toggleDesktopArm() {
  const armed = Boolean(monitorData && monitorData.desktop && monitorData.desktop.armed && !monitorData.desktop.dry_run);
  const r = await fetch("/api/voice/mic", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: armed ? "disarm_desktop" : "arm_desktop_live" }) });
  const d = await r.json();
  document.getElementById("monitor-status").textContent = d.message || "Desktop updated";
  refreshMonitor();
}
async function speakCustom(usePipeline) {
  const text = (document.getElementById("speakText").value || "").trim() || "Aureon-OS open-source neural voice is online and clear.";
  document.getElementById("monitor-status").textContent = "Synthesizing neural audio...";
  const r = await fetch("/api/voice/speak", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, voice: document.getElementById("voice").value || "street_poet", dialect: document.getElementById("dialect").value || "standard_plain", play_on_host: true, pipeline: usePipeline })
  });
  const d = await r.json();
  if (d.ok && d.wav_url) {
    const ap = document.getElementById("voiceAudioPlayer");
    ap.src = d.wav_url + "&t=" + Date.now();
    document.getElementById("monitor-status").textContent = `Spoke via ${d.engine} (${d.voice_id}) · ${d.duration_sec}s`;
  } else {
    document.getElementById("monitor-status").textContent = "Voice error: " + (d.error || "failed");
  }
  refreshMonitor();
}
async function authorStory() {
  const prompt = (document.getElementById("storyPrompt").value || "").trim() || "Write a short story about the Belfast crane banksman and the harmonic lighthouse";
  const btn = document.getElementById("storyBtn");
  btn.disabled = true; btn.textContent = "Authoring & Narrating...";
  try {
    const r = await fetch("/api/story/author", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt, voice: document.getElementById("voice").value || "street_poet", dialect: document.getElementById("dialect").value || "ulster_belfast", play_on_host: true })
    });
    const d = await r.json();
    if (d.ok) {
      document.getElementById("story-preview").textContent = `${d.title}\n\n${d.prose}\n\nSaved: ${d.saved_path} · Prosody nPVI=${(d.acoustic_gate || {}).npvi} Bark=${(d.acoustic_gate || {}).vowel_dispersion_bark}`;
      if (d.wav_url) { const ap = document.getElementById("voiceAudioPlayer"); ap.src = d.wav_url + "&t=" + Date.now(); }
      document.getElementById("monitor-status").textContent = "Authored & narrated: " + d.saved_path;
    }
    refreshMonitor();
  } finally {
    btn.disabled = false; btn.textContent = "Author & Narrate";
  }
}

function renderTelemetry(s) {
  const hnc = s.hnc || {}; const auris = s.auris || {}; const qgita = s.qgita || {}; const conn = s.connectome || {};
  const b = s.benchmark_summary || {};
  const auto = s.autonomy || {};
  const bTxt = b.total_scenarios ? `${b.passed_scenarios}/${b.total_scenarios} (${b.pass_rate_pct}%)` : "ready";
  telemetryEl.innerHTML = `
    <span class="pill">7B: <strong>${escapeHtml(s.model || "aureon-7b-v65k")}</strong> (${escapeHtml(s.aureon_7b_device || "cuda")})</span>
    <span class="pill">Autonomy: <strong>${escapeHtml((auto.mode || "full").toUpperCase())} · may_act=${auto.may_act !== false}</strong></span>
    <span class="pill">Λ(t): <strong>${hnc.lambda_t != null ? Number(hnc.lambda_t).toFixed(2) : "—"}</strong> · Γ: <strong>${hnc.coherence_gamma != null ? Number(hnc.coherence_gamma).toFixed(3) : "—"}</strong></span>
    <span class="pill">Connectome: <strong>${conn.woven ?? "—"}/${conn.nodes ?? "—"} (unfelt=${conn.unfelt ?? 0})</strong></span>
    <span class="pill">Tools/Skills: <strong>${auto.tool_count ?? 18}/${s.skill_library_count ?? "—"}</strong></span>
    <span class="pill">Bench: <strong>${escapeHtml(bTxt)}</strong> · Muts: <strong>${b.total_live_mutations_verified ?? 0}</strong></span>
  `;
}

async function refreshState() {
  try { const r = await fetch("/api/state", { cache: "no-store" }); if (r.ok) renderTelemetry(await r.json()); } catch {}
}
refreshState();
setInterval(refreshState, 12000);

function renderInspector(d) {
  inspectorBadge.textContent = `${d.total_elapsed_ms || 0}ms · 7B ${(d.aureon_7b || {}).elapsed_ms || 0}ms`;
  const steps = ((d.task_plan || {}).steps || []).map(st =>
    `<div class="step-item"><strong>#${st.step} ${escapeHtml(st.stage)}</strong> (${st.elapsed_ms}ms)<div style="color:var(--muted);margin-top:2px;">${escapeHtml(st.detail)}</div></div>`
  ).join("");
  const sc = d.swarm_council;
  let swarmHtml = `<div class="step-item"><strong>Fleadh Swarm Council:</strong> single-family direct route</div>`;
  if (sc) {
    const clusters = Object.entries(sc.clusters || {}).map(([k, v]) => `${escapeHtml(k)}: Γ=${Number(v || 0).toFixed(3)}`).join(" · ");
    swarmHtml = `<div class="step-item"><strong>Fleadh Swarm Council (${sc.steps} ticks)</strong><div style="color:var(--green);margin-top:2px;">Lead: ${escapeHtml(sc.lead)}</div><div style="color:var(--muted);margin-top:2px;">${clusters}</div></div>`;
  }
  const sources = (d.sources_cited || []).map(x => `<span class="tag">${escapeHtml(x)}</span>`).join("");
  const mutsHtml = (d.mutations_executed || []).length
    ? `<div style="font-size:11px;color:var(--green);font-weight:600;text-transform:uppercase;">Live Mutations Verified (${d.mutations_executed.length})</div>` +
      d.mutations_executed.map(m => `<div class="step-item"><strong>${escapeHtml(m.type)}</strong><pre>${escapeHtml(JSON.stringify(m, null, 2))}</pre></div>`).join("")
    : "";
  const fixes = (d.typo_fixes || []).length ? `<div class="step-item"><strong>Typo Fixes:</strong> ${escapeHtml(d.typo_fixes.join(", "))}</div>` : "";
  inspectorEl.innerHTML = `
    ${fixes}
    ${swarmHtml}
    ${mutsHtml}
    <div style="font-size:11px;color:var(--muted);font-weight:600;text-transform:uppercase;">Task Decomposition Steps</div>
    ${steps || '<div class="step-item">No steps recorded</div>'}
    <div style="font-size:11px;color:var(--muted);font-weight:600;text-transform:uppercase;">Grounded Sources</div>
    <div class="meta">${sources || '<span class="tag">live_hnc_field</span>'}</div>
  `;
}

function appendMsg(role, text, extraHtml = "", receipt = null) {
  const div = document.createElement("div");
  div.className = "msg " + role;
  div.textContent = text;
  if (extraHtml) { const w = document.createElement("div"); w.innerHTML = extraHtml; div.appendChild(w); }
  if (receipt) {
    div.onclick = () => {
      document.querySelectorAll(".msg.aureon.selected").forEach(el => el.classList.remove("selected"));
      div.classList.add("selected");
      renderInspector(receipt);
    };
  }
  chatEl.appendChild(div);
  chatEl.scrollTop = chatEl.scrollHeight;
}

function quickAsk(t) { selectTab("console"); inputEl.value = t; sendMessage(); }
inputEl.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); } });

async function resetSession() {
  await fetch("/api/reset", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ peer_id: "web_operator" }) });
  chatEl.innerHTML = '<div class="msg aureon">Session reset. Ready for your next natural-language task.</div>';
}

async function sendMessage() {
  const text = inputEl.value.trim();
  if (!text) return;
  inputEl.value = "";
  appendMsg("user", text);
  sendBtn.disabled = true;
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text, peer_id: "web_operator",
        voice: document.getElementById("voice").value || null,
        dialect: document.getElementById("dialect").value || null
      })
    });
    const d = await res.json();
    if (!d.ok) { appendMsg("aureon", "Error: " + (d.error || "request failed")); return; }
    renderTelemetry({ model: "aureon-7b-v65k", ...d.telemetry });
    renderInspector(d);
    const nn = d.aureon_7b || {};
    const tools = (d.tools_executed || []).map(t => `<span class="tag">${escapeHtml(t)}</span>`).join("");
    const muts = (d.mutations_executed || []).map(m => `<span class="tag skill">mut:${escapeHtml(m.type || "live")}</span>`).join("");
    const swarm = d.swarm_council ? `<span class="tag">swarm:${escapeHtml(d.swarm_council.lead)}</span>` : "";
    const sk = d.skill_authored && d.skill_authored.ok ? `<span class="tag skill">skill:${escapeHtml(d.skill_authored.skill_name)}</span>` : "";
    const ag = d.authority_guard && d.authority_guard.blocked ? `<span class="tag guard">credential_guard:held</span>` : "";
    let detail = "";
    if ((d.mutations_executed || []).length) {
      detail += `<details><summary>Live Organism Mutations Executed (${d.mutations_executed.length})</summary><pre>${escapeHtml(JSON.stringify(d.mutations_executed, null, 2))}</pre></details>`;
    }
    if (d.skill_authored && d.skill_authored.code) {
      detail += `<details><summary>Self-Coded Skill: ${escapeHtml(d.skill_authored.skill_name)} (AST-validated &amp; saved)</summary><pre>${escapeHtml(d.skill_authored.code)}</pre></details>`;
    }
    detail += `<details><summary>Aureon 7B (:11435) Neural Trace (${escapeHtml(nn.elapsed_ms || 0)}ms · total ${escapeHtml(d.total_elapsed_ms || 0)}ms)</summary><pre>${escapeHtml(nn.text || nn.error || "(no tokens)")}</pre></details>`;
    appendMsg("aureon", d.reply, `<div class="meta">${tools}${muts}${swarm}${sk}${ag}<span class="tag">borrowed_fallback=false</span></div>${detail}`, d);
  } catch (err) {
    appendMsg("aureon", "Network error: " + err);
  } finally {
    sendBtn.disabled = false;
    inputEl.focus();
  }
}

function openDialog(title, html) {
  dlgTitle.textContent = title;
  dlgBody.innerHTML = html;
  dialogEl.showModal();
}

async function loadBenchmark() {
  try {
    const r = await fetch("/api/benchmark", { cache: "no-store" });
    benchCache = await r.json();
    renderBenchmark(benchCache);
  } catch {}
}

function renderBenchmark(doc) {
  const s = (doc && doc.summary) || {};
  const meta = document.getElementById("bench-meta");
  const kpis = document.getElementById("bench-kpis");
  const tbody = document.getElementById("bench-rows");
  if (!doc || !doc.scenarios || !doc.scenarios.length) {
    meta.textContent = "No benchmark run recorded yet. Click 'Run All 12 Live Benchmarks'.";
    kpis.innerHTML = "";
    tbody.innerHTML = "";
    return;
  }
  meta.textContent = `Generated ${doc.generated_utc} · Model ${doc.model} (${doc.provider_mode}) · Suite wall ${s.suite_wall_ms}ms`;
  kpis.innerHTML = `
    <div class="kpi"><div class="kpi-label">Pass Rate</div><div class="kpi-val green">${s.passed_scenarios}/${s.total_scenarios} (${s.pass_rate_pct}%)</div></div>
    <div class="kpi"><div class="kpi-label">Live Mutations</div><div class="kpi-val green">${s.total_live_mutations_verified ?? 0}</div></div>
    <div class="kpi"><div class="kpi-label">Avg / P95 Latency</div><div class="kpi-val">${s.avg_total_latency_ms}ms / ${s.p95_total_latency_ms}ms</div></div>
    <div class="kpi"><div class="kpi-label">Connectome Woven</div><div class="kpi-val">${s.connectome_woven ?? "—"}/${s.connectome_nodes ?? "—"}</div></div>
    <div class="kpi"><div class="kpi-label">Tools / Skills</div><div class="kpi-val">${s.unique_tools_exercised_count} / ${s.skill_library_total}</div></div>
    <div class="kpi"><div class="kpi-label">External / Slop</div><div class="kpi-val green">${s.borrowed_model_fallbacks} / ${s.total_slop_violations}</div></div>
  `;
  tbody.innerHTML = doc.scenarios.map((row, i) => {
    const tools = (row.tools_executed || []).slice(0, 5).map(t => `<span class="tag">${escapeHtml(t)}</span>`).join(" ");
    const proof = [
      row.swarm_lead ? `swarm:${row.swarm_lead}` : "",
      row.skill_authored_name ? `skill:${row.skill_authored_name}` : "",
      ...(row.mutations_executed || []).map(m => `mut:${m.type}`),
      row.authority_blocked ? "guard:held" : ""
    ].filter(Boolean).map(p => `<span class="tag skill">${escapeHtml(p)}</span>`).join(" ");
    return `<tr>
      <th scope="row">${escapeHtml(row.id)}<div style="font-weight:400;color:var(--muted);font-size:11px;margin-top:2px;">${escapeHtml(row.title)}</div></th>
      <td>${escapeHtml(row.category)}</td>
      <td><div class="meta" style="margin:0;">${tools}${proof}</div></td>
      <td style="white-space:nowrap;">${row.total_latency_ms}ms<div style="color:var(--muted);font-size:11px;">7B: ${row.aureon_7b_latency_ms}ms</div></td>
      <td><span class="badge ${row.passed ? "pass" : "fail"}">${row.passed ? "PASS" : "FAIL"}</span></td>
      <td style="white-space:nowrap;">
        <button type="button" onclick="inspectBenchRow(${i})">Inspect</button>
        <button type="button" onclick="quickAsk(benchCache.scenarios[${i}].prompt)">Replay</button>
      </td>
    </tr>`;
  }).join("");
}

function inspectBenchRow(idx) {
  const row = benchCache && benchCache.scenarios && benchCache.scenarios[idx];
  if (!row) return;
  openDialog(`${row.id} — ${row.title}`, `
    <p><strong>Prompt:</strong> ${escapeHtml(row.prompt)}</p>
    <p><strong>Reply:</strong></p><pre>${escapeHtml(row.reply)}</pre>
    <p><strong>Full Receipt:</strong></p><pre>${escapeHtml(JSON.stringify(row, null, 2))}</pre>
  `);
}

async function runLiveBenchmark() {
  const btn = document.getElementById("runBenchBtn");
  btn.disabled = true; btn.textContent = "Running 18 Live Scenarios...";
  try {
    const r = await fetch("/api/benchmark/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    benchCache = await r.json();
    renderBenchmark(benchCache);
    refreshState();
  } finally {
    btn.disabled = false; btn.textContent = "Run All 18 Live Benchmarks";
  }
}

async function loadSkills() {
  const r = await fetch("/api/skills", { cache: "no-store" });
  const d = await r.json();
  skillsCache = d.skills || [];
  renderSkills();
}

function renderSkills() {
  const q = (document.getElementById("skillFilter").value || "").toLowerCase();
  const list = skillsCache.filter(s => !q || s.name.toLowerCase().includes(q) || s.description.toLowerCase().includes(q) || s.category.toLowerCase().includes(q));
  document.getElementById("skill-grid").innerHTML = list.map((s, idx) => `
    <div class="skill-card">
      <h3>${escapeHtml(s.name)}</h3>
      <div class="meta" style="margin:0;"><span class="tag">${escapeHtml(s.category)}</span><span class="tag skill">${escapeHtml(s.status)}</span></div>
      <p>${escapeHtml(s.description)}</p>
      <div style="display:flex;gap:6px;margin-top:auto;">
        <button type="button" onclick="inspectSkill('${escapeHtml(s.name)}')">View Source</button>
        <button type="button" class="btn-primary" style="padding:5px 10px;" onclick="runSkill('${escapeHtml(s.name)}')">Execute Live</button>
      </div>
    </div>
  `).join("");
}

function inspectSkill(name) {
  const s = skillsCache.find(x => x.name === name);
  if (!s) return;
  openDialog(`Skill: ${s.name}`, `
    <p>${escapeHtml(s.description)}</p>
    <pre>${escapeHtml(s.code)}</pre>
  `);
}

async function runSkill(name) {
  const r = await fetch("/api/skills/run", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ skill_name: name })
  });
  const d = await r.json();
  openDialog(`Sandbox Execution: ${name}`, `
    <p>Status: <strong>${d.ok ? "OK" : "FAILED"}</strong> (${d.elapsed_ms || 0}ms · borrowed_fallback=false)</p>
    <pre>${escapeHtml(JSON.stringify(d.output ?? d, null, 2))}</pre>
  `);
}

async function forgeSkill() {
  const goal = document.getElementById("forgeGoal").value.trim();
  if (!goal) return;
  const btn = document.getElementById("forgeBtn");
  btn.disabled = true; btn.textContent = "Forging & Validating...";
  try {
    const r = await fetch("/api/skills/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ goal })
    });
    const d = await r.json();
    document.getElementById("forge-result").innerHTML = `
      <div class="step-item">
        <strong>Forged ${escapeHtml(d.skill_name || "skill")} (AST safe=${d.static_safe})</strong>
        <pre>${escapeHtml(JSON.stringify(d.output ?? d, null, 2))}</pre>
      </div>`;
    loadSkills();
    refreshState();
  } finally {
    btn.disabled = false; btn.textContent = "Forge & Run Skill";
  }
}
</script>
</body>
</html>
"""


def _tail_jsonl(path: Path, limit: int = 15) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.is_file():
        return rows
    try:
        for ln in reversed(path.read_text(encoding="utf-8", errors="replace").splitlines()[-limit * 3 :]):
            s = ln.strip()
            if not s.startswith("{"):
                continue
            obj = json.loads(s)
            if isinstance(obj, dict):
                rows.append(obj)
            if len(rows) >= limit:
                break
    except Exception:
        pass
    return rows


class VoiceMonitorController:
    """Manages open-source neural TTS, live mic thread, Story Studio, and continuous monitor feed."""

    def __init__(self, cog: SovereignAutonomousCognition) -> None:
        self.cog = cog
        self._lock = threading.Lock()
        self._loop: Any = None
        self._mic_thread: threading.Thread | None = None
        self._mic_stop = threading.Event()
        self.mic_running = False
        self.auto_speak = False
        self.audio_dir = REPO_ROOT / "state" / "conversation_audio"
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        self.ttv_dir = REPO_ROOT / "state" / "thought_to_voice"
        self.ttv_dir.mkdir(parents=True, exist_ok=True)
        self.stories_dir = REPO_ROOT / "state" / "authored_stories"
        self.stories_dir.mkdir(parents=True, exist_ok=True)

    def _get_loop(self) -> Any:
        if self._loop is None:
            from aureon.autonomous.aureon_conversation_loop import ConversationLoop

            loop = ConversationLoop(speak_enabled=True, audio_output_dir=self.audio_dir)
            loop._sovereign_cognition = self.cog
            loop.voice_bridge.desktop_control = self.cog.desktop_control
            self._loop = loop
        return self._loop

    def _list_stories(self, limit: int = 12) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        if not self.stories_dir.is_dir():
            return out
        files = sorted(self.stories_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
        for p in files[:limit]:
            if not p.is_file():
                continue
            txt = p.read_text(encoding="utf-8", errors="replace")
            first_ln = txt.splitlines()[0].lstrip("# ").strip() if txt.splitlines() else p.name
            out.append({
                "name": p.name,
                "title": first_ln,
                "words": len(txt.split()),
                "mtime": round(p.stat().st_mtime, 1),
                "path": str(p.relative_to(REPO_ROOT)).replace("\\", "/"),
                "preview": txt[:320],
            })
        return out

    def _list_audio_clips(self, limit: int = 10) -> list[dict[str, Any]]:
        clips: list[dict[str, Any]] = []
        for d in (self.audio_dir, self.ttv_dir):
            if not d.is_dir():
                continue
            for p in d.glob("*.wav"):
                st = p.stat()
                clips.append({
                    "file": p.name,
                    "url": f"/api/voice/wav?file={p.name}",
                    "bytes": st.st_size,
                    "mtime": round(st.st_mtime, 1),
                })
        clips.sort(key=lambda x: x["mtime"], reverse=True)
        return clips[:limit]

    def resolve_wav_path(self, filename: str) -> Path | None:
        safe_name = Path(filename or "").name
        if not safe_name.endswith(".wav"):
            return None
        for d in (self.audio_dir, self.ttv_dir):
            cand = d / safe_name
            if cand.is_file():
                return cand
        return None

    def voice_status(self) -> dict[str, Any]:
        eng = get_neural_audio_engine()
        uv_state_p = REPO_ROOT / "state" / "unified_voice_agent_state.json"
        uv_state: dict[str, Any] = {}
        if uv_state_p.is_file():
            try:
                uv_state = json.loads(uv_state_p.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                uv_state = {}
        loop = self._loop
        return {
            "ok": True,
            "neural_audio": eng.status(),
            "mic": {
                "running": self.mic_running,
                "auto_speak": self.auto_speak,
                "last_heard": (loop.last_heard if loop else "") or uv_state.get("last_heard", ""),
                "last_reply": (loop.last_reply if loop else "") or uv_state.get("last_reply", ""),
                "last_tts_backend": (loop.last_tts_backend if loop else "") or "kokoro-82m",
                "last_tts_voice": (loop.last_tts_voice if loop else "") or "bm_fable:0.50+bm_george:0.50",
                "last_audio_file": Path(loop.last_audio_path).name if (loop and loop.last_audio_path) else "",
                "voice_adapter": loop.voice_adapter.status() if (loop and loop.voice_adapter) else {},
            },
            "desktop": self.cog.desktop_control.status(),
            "authored_stories": self._list_stories(),
            "recent_audio_clips": self._list_audio_clips(),
        }

    def monitor_snapshot(self) -> dict[str, Any]:
        tel = self.cog._base_telemetry()
        tel["skill_library_count"] = len(get_skill_library())
        tel["benchmark_summary"] = _load_saved_benchmark().get("summary") or {}
        vs = self.voice_status()
        shots_dir = REPO_ROOT / "state" / "screenshots"
        latest_shot = None
        if shots_dir.is_dir():
            pngs = sorted(shots_dir.glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True)
            if pngs:
                latest_shot = {
                    "name": pngs[0].name,
                    "path": str(pngs[0].relative_to(REPO_ROOT)).replace("\\", "/"),
                    "bytes": pngs[0].stat().st_size,
                    "mtime": round(pngs[0].stat().st_mtime, 1),
                }
        return {
            "ok": True,
            "ts": round(time.time(), 3),
            "telemetry": tel,
            "neural_audio": vs["neural_audio"],
            "mic": vs["mic"],
            "desktop": vs["desktop"],
            "latest_screenshot": latest_shot,
            "recent_voice_turns": _tail_jsonl(REPO_ROOT / "state" / "voice_activity_feed.jsonl", 15),
            "recent_mutations": _tail_jsonl(REPO_ROOT / "state" / "autonomy_audit.jsonl", 15),
            "authored_stories": vs["authored_stories"],
            "recent_audio_clips": vs["recent_audio_clips"],
        }

    def speak(
        self,
        text: str,
        *,
        voice: str = "natural",
        dialect: str = "standard_plain",
        engine: str = "auto",
        play_on_host: bool = True,
        pipeline: bool = False,
    ) -> dict[str, Any]:
        from aureon.autonomous.aureon_conversation_loop import _clean_for_spoken_voice

        eng = get_neural_audio_engine()
        clean = _clean_for_spoken_voice(text, max_chars=520)
        if not clean:
            return {"ok": False, "error": "empty_text"}

        if pipeline:
            from aureon.intelligence.aureon_thought_to_voice_pipeline import AureonThoughtToVoicePipeline

            pipe = AureonThoughtToVoicePipeline(audio_engine=eng)
            rec = pipe.run_thought_to_voice(
                clean,
                peer_id="harness_voice_studio",
                voice=voice or "street_poet",
                dialect=dialect or "standard_plain",
                tts_engine=engine or "auto",
                out_dir=self.ttv_dir,
                run_self_listen=False,
            )
            wav_path = rec.get("wav_path")
            played = False
            if play_on_host and wav_path:
                played = bool(eng.play_wav(wav_path, block=False).get("ok"))
            fname = Path(wav_path).name if wav_path else ""
            return {
                "ok": bool(wav_path),
                "pipeline": True,
                "engine": rec.get("tts_engine"),
                "voice_id": rec.get("voice_id"),
                "final_text": rec.get("final_text"),
                "chain_root_hash": rec.get("chain_root_hash"),
                "stage_count": rec.get("stage_count"),
                "all_stages_ok": rec.get("all_stages_ok"),
                "wav_file": fname,
                "wav_url": f"/api/voice/wav?file={fname}" if fname else "",
                "played_on_host": played,
                "stages": rec.get("stages"),
                "duration_sec": next(
                    (s["metrics"].get("duration_sec") for s in (rec.get("stages") or []) if s.get("stage_id") == "neural_voice_synthesis"),
                    0.0,
                ),
            }

        res = eng.synthesize(
            clean,
            voice=voice or "street_poet",
            dialect=dialect or "standard_plain",
            engine=engine or "auto",
            out_dir=self.audio_dir,
            filename_stem=f"studio_{int(time.time() * 1000)}_{voice or 'street_poet'}",
        )
        wav_path = res.get("wav_path")
        played = False
        if play_on_host and wav_path:
            played = bool(eng.play_wav(wav_path, block=False).get("ok"))
        fname = Path(wav_path).name if wav_path else ""
        try:
            feed_p = REPO_ROOT / "state" / "voice_activity_feed.jsonl"
            with feed_p.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({
                    "ts": round(time.time(), 3),
                    "source": "harness_voice_studio",
                    "route": "neural_tts_speak",
                    "heard": clean[:120],
                    "spoken": clean,
                    "tts_backend": res.get("engine"),
                    "tts_voice": res.get("voice_id"),
                    "wav_path": wav_path,
                }) + "\n")
        except Exception:
            pass
        return {
            "ok": bool(res.get("synthesized")),
            "pipeline": False,
            "engine": res.get("engine"),
            "voice_id": res.get("voice_id"),
            "sample_rate_hz": res.get("sample_rate_hz"),
            "duration_sec": res.get("duration_sec"),
            "wav_file": fname,
            "wav_url": f"/api/voice/wav?file={fname}" if fname else "",
            "played_on_host": played,
            "tts": res,
        }

    def mic_control(self, action: str) -> dict[str, Any]:
        act = (action or "").strip().lower()
        if act == "toggle_auto_speak":
            self.auto_speak = not self.auto_speak
            return {"ok": True, "auto_speak": self.auto_speak}
        if act == "arm_desktop_live":
            self.cog.desktop_control.arm_live()
            return {"ok": True, "desktop": self.cog.desktop_control.status(), "message": "Desktop control armed live (FAILSAFE active)."}
        if act == "disarm_desktop":
            self.cog.desktop_control.disarm()
            return {"ok": True, "desktop": self.cog.desktop_control.status(), "message": "Desktop control disarmed."}
        if act == "emergency_stop":
            self.cog.desktop_control.emergency_stop()
            self.stop_mic()
            return {"ok": True, "desktop": self.cog.desktop_control.status(), "running": False, "message": "Emergency stop active."}
        if act == "stop":
            self.stop_mic()
            return {"ok": True, "running": False, "message": "Live microphone listener stopped."}
        if act == "start":
            return self.start_mic()
        if act == "listen_once":
            loop = self._get_loop()
            res = loop.listen_once(timeout=4.0, phrase_time_limit=10.0)
            return {
                "ok": bool(res.get("ok")),
                "heard": loop.last_heard if res.get("ok") else "",
                "reply": loop.last_reply if res.get("ok") else "",
                "reason": res.get("reason", ""),
                "tts_backend": loop.last_tts_backend,
                "tts_voice": loop.last_tts_voice,
            }
        return {"ok": False, "error": f"unknown_mic_action:{act}"}

    def start_mic(self) -> dict[str, Any]:
        with self._lock:
            if self.mic_running and self._mic_thread and self._mic_thread.is_alive():
                return {"ok": True, "running": True, "message": "Live microphone listener already running."}
            loop = self._get_loop()
            self._mic_stop.clear()
            self.mic_running = True

            def _worker() -> None:
                try:
                    loop._speak("Live microphone monitor is online.", voice="street_poet", dialect="standard_plain")
                except Exception:
                    pass
                while not self._mic_stop.is_set():
                    try:
                        loop.listen_once(timeout=3.0, phrase_time_limit=10.0)
                    except Exception:
                        pass
                    self._mic_stop.wait(0.35)
                self.mic_running = False

            self._mic_thread = threading.Thread(target=_worker, name="aureon-live-mic-monitor", daemon=True)
            self._mic_thread.start()
            return {"ok": True, "running": True, "message": "Live Faster-Whisper + Kokoro-82M microphone listener started."}

    def stop_mic(self) -> None:
        with self._lock:
            self._mic_stop.set()
            self.mic_running = False


def serve_http(cog: SovereignAutonomousCognition, host: str = "127.0.0.1", port: int = 8792) -> int:
    if host not in LOOPBACK_HOSTS:
        raise SystemExit(f"Refusing non-loopback bind host: {host!r}")
    voice_ctrl = VoiceMonitorController(cog)
    from aureon.autonomous.aureon_autonomous_entity_loop import get_autonomous_entity_loop

    entity_loop = get_autonomous_entity_loop(cog)
    if (
        os.environ.get("AUREON_ENTITY_LOOP_AUTOSTART", "1") != "0"
        and not os.environ.get("PYTEST_CURRENT_TEST")
    ):
        entity_loop.start(initial_delay_s=5.0)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:
            print("[sovereign-harness]", self.address_string(), fmt % args, flush=True)

        def _cors_headers(self) -> None:
            origin = self.headers.get("Origin", "")
            if origin in ALLOWED_LOOPBACK_ORIGINS:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Vary", "Origin")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization, X-OpenClaw-Model")

        def _send_bytes(self, code: int, body: bytes, content_type: str) -> None:
            self.send_response(code)
            self._cors_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, code: int, payload: dict[str, Any]) -> None:
            self._send_bytes(
                code,
                json.dumps(payload, default=str).encode("utf-8"),
                "application/json; charset=utf-8",
            )

        def _read_json_body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            if length == 0:
                return {}
            if length < 0 or length > 4 * 1024 * 1024:
                raise ValueError("invalid_content_length")
            raw = self.rfile.read(length).decode("utf-8")
            parsed = json.loads(raw) if raw.strip() else {}
            return parsed if isinstance(parsed, dict) else {}

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(204)
            self._cors_headers()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            if path == "/":
                self._send_bytes(200, WEB_UI_HTML.encode("utf-8"), "text/html; charset=utf-8")
                return
            if path == "/v1/models":
                self._send_json(
                    200,
                    {
                        "object": "list",
                        "data": [
                            {
                                "id": "aureon-sovereign-harness",
                                "object": "model",
                                "created": 1798500000,
                                "owned_by": "aureon_own_model",
                            },
                            {
                                "id": "aureon-7b-v65k",
                                "object": "model",
                                "created": 1798500000,
                                "owned_by": "aureon_own_model",
                            },
                        ],
                    },
                )
                return
            if path in ("/api/state", "/healthz"):
                st = cog._base_telemetry()
                st["skill_library_count"] = len(get_skill_library())
                bench = _load_saved_benchmark()
                st["benchmark_summary"] = bench.get("summary") or {}
                st["entity_loop"] = entity_loop.compact_status()
                try:
                    from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

                    st["world_memory"] = get_live_topological_world_memory().stats()
                except Exception:
                    st["world_memory"] = {}
                self._send_json(200, st)
                return
            if path == "/api/knowledge/memory":
                from urllib.parse import parse_qs

                from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

                qs = parse_qs(parsed.query or "")
                try:
                    lim = max(1, min(200, int((qs.get("limit") or ["30"])[0])))
                except Exception:
                    lim = 30
                mem = get_live_topological_world_memory()
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "stats": mem.stats(),
                        "simplices": mem.list_simplices(limit=lim),
                    },
                )
                return
            if path == "/api/sources/catalog":
                from urllib.parse import parse_qs

                from aureon.intelligence.universal_open_source_hub import get_universal_open_source_hub

                qs = parse_qs(parsed.query or "")
                sample_flag = (qs.get("sample") or ["0"])[0] in ("1", "true", "yes")
                self._send_json(200, get_universal_open_source_hub().catalog_summary(sample_empty_streams=sample_flag))
                return
            if path == "/api/sources/streams":
                from urllib.parse import parse_qs

                from aureon.intelligence.universal_open_source_hub import get_universal_open_source_hub

                qs = parse_qs(parsed.query or "")
                sample_flag = (qs.get("sample") or ["0"])[0] in ("1", "true", "yes")
                self._send_json(200, get_universal_open_source_hub().multiplexer.streams_status(sample_empty=sample_flag))
                return
            if path == "/api/sources/coverage":
                from urllib.parse import parse_qs

                from aureon.intelligence.universal_open_source_hub import get_universal_open_source_hub

                qs = parse_qs(parsed.query or "")
                sample_flag = (qs.get("sample") or ["0"])[0] in ("1", "true", "yes")
                self._send_json(200, get_universal_open_source_hub().domain_coverage_audit(sample_streams=sample_flag))
                return
            if path == "/api/coding/status":
                from aureon.intelligence.unified_coding_engine import coding_system_status

                self._send_json(200, coding_system_status())
                return
            if path == "/api/skills":
                self._send_json(200, cog.list_skills_catalog())
                return
            if path == "/api/autonomy":
                self._send_json(200, cog.autonomy_snapshot())
                return
            if path == "/api/autonomy/loop":
                self._send_json(200, entity_loop.status())
                return
            if path == "/api/benchmark":
                self._send_json(200, _load_saved_benchmark())
                return
            if path == "/api/monitor":
                mon = voice_ctrl.monitor_snapshot()
                mon["entity_loop"] = entity_loop.compact_status()
                self._send_json(200, mon)
                return
            if path == "/api/voice/status":
                self._send_json(200, voice_ctrl.voice_status())
                return
            if path == "/api/obsidian/status":
                self._send_json(200, tool_obsidian_status())
                return
            if path == "/api/autonomy/initiative":
                last = getattr(cog, "_last_initiative", None)
                if not isinstance(last, dict):
                    last = cog.propose_next_initiative()
                self._send_json(200, last)
                return
            if path == "/api/voice/wav":
                qs = parse_qs(parsed.query)
                fname = (qs.get("file") or [""])[0]
                wav_p = voice_ctrl.resolve_wav_path(fname)
                if wav_p is None:
                    self._send_json(404, {"ok": False, "error": "wav_not_found"})
                    return
                self._send_bytes(200, wav_p.read_bytes(), "audio/wav")
                return
            self._send_json(404, {"ok": False, "error": "not_found"})

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path.rstrip("/")
            try:
                body = self._read_json_body()
            except ValueError as exc:
                self._send_json(413, {"ok": False, "error": str(exc)})
                return
            except Exception as exc:
                self._send_json(400, {"ok": False, "error": f"bad_json:{exc}"})
                return

            try:
                if path == "/v1/chat/completions":
                    from aureon.integrations.openclaw_bridge import (
                        build_openai_chat_response,
                        build_openai_sse_bytes,
                        extract_text_content,
                        maybe_resolve_tool_call,
                        strip_openclaw_message_envelope,
                    )

                    messages = body.get("messages") if isinstance(body.get("messages"), list) else []
                    req_model = str(body.get("model") or "aureon-sovereign-harness")
                    stream_requested = bool(body.get("stream"))
                    stream_opts = body.get("stream_options") if isinstance(body.get("stream_options"), dict) else {}
                    include_usage = bool(stream_opts.get("include_usage", True))
                    raw_tools = body.get("tools") if isinstance(body.get("tools"), list) else None
                    tool_choice = body.get("tool_choice")

                    resolved_tc = maybe_resolve_tool_call(messages, raw_tools, tool_choice) if raw_tools else None
                    if resolved_tc is not None:
                        resp_payload = build_openai_chat_response(
                            model=req_model,
                            provider_mode="aureon_own_model",
                            tool_calls=[resolved_tc],
                            prompt_tokens=32,
                            completion_tokens=24,
                            finish_reason="tool_calls",
                        )
                        if stream_requested:
                            sse = build_openai_sse_bytes(resp_payload, include_usage=include_usage)
                            self._send_bytes(200, sse, "text/event-stream; charset=utf-8")
                        else:
                            self._send_json(200, resp_payload)
                        return

                    # Extract latest user prompt or returned OpenClaw tool output (stripping OpenClaw timestamp envelope)
                    last_msg = messages[-1] if messages else {}
                    last_role = str(last_msg.get("role") or "").lower()
                    user_prompt = ""
                    for m in reversed(messages):
                        if str(m.get("role") or "").lower() == "user":
                            txt = strip_openclaw_message_envelope(extract_text_content(m.get("content")))
                            if txt:
                                user_prompt = txt
                                break
                    if last_role == "tool":
                        tool_out = extract_text_content(last_msg.get("content")).strip()
                        tool_name = str(last_msg.get("name") or last_msg.get("tool_call_id") or "tool")
                        user_prompt = (
                            f"{user_prompt}\n\n[OpenClaw tool '{tool_name}' output]:\n{tool_out[:3500]}"
                        ).strip()
                    if not user_prompt:
                        user_prompt = str(body.get("prompt") or "status")

                    peer_id = str(body.get("user") or "openclaw_operator")
                    result = cog.reason(user_prompt, peer_id=peer_id)
                    reply_text = str(result.get("reply") or result.get("error") or "")
                    p_toks = max(1, len(user_prompt) // 4)
                    c_toks = max(1, len(reply_text) // 4)
                    resp_payload = build_openai_chat_response(
                        model=req_model,
                        provider_mode="aureon_own_model",
                        text=reply_text,
                        prompt_tokens=p_toks,
                        completion_tokens=c_toks,
                        finish_reason="stop",
                        extra={
                            "aureon_trace": {
                                "intent": result.get("intent"),
                                "route": result.get("route"),
                                "tools_used": result.get("tools_used"),
                                "borrowed_fallback": False,
                            }
                        },
                    )
                    if stream_requested:
                        sse = build_openai_sse_bytes(resp_payload, include_usage=include_usage)
                        self._send_bytes(200, sse, "text/event-stream; charset=utf-8")
                    else:
                        self._send_json(200, resp_payload)
                    return
                if path == "/api/chat":
                    result = cog.reason(
                        str(body.get("text") or body.get("prompt") or ""),
                        peer_id=str(body.get("peer_id") or "web_operator"),
                        voice=body.get("voice"),
                        dialect=body.get("dialect"),
                    )
                    if result.get("ok") and (body.get("speak") is True or voice_ctrl.auto_speak):
                        result["audio"] = voice_ctrl.speak(
                            str(result.get("spoken_reply") or result.get("reply") or ""),
                            voice=str(result.get("voice") or "natural"),
                            dialect=str(result.get("dialect") or "standard_plain"),
                            play_on_host=bool(body.get("play_on_host", True)),
                        )
                    self._send_json(200 if result.get("ok") else 400, result)
                    return
                if path == "/api/voice/speak":
                    res = voice_ctrl.speak(
                        str(body.get("text") or ""),
                        voice=str(body.get("voice") or "natural"),
                        dialect=str(body.get("dialect") or "standard_plain"),
                        engine=str(body.get("engine") or "auto"),
                        play_on_host=bool(body.get("play_on_host", True)),
                        pipeline=bool(body.get("pipeline", False)),
                    )
                    self._send_json(200 if res.get("ok") else 400, res)
                    return
                if path == "/api/voice/mic":
                    res = voice_ctrl.mic_control(str(body.get("action") or ""))
                    self._send_json(200 if res.get("ok") else 400, res)
                    return
                if path == "/api/story/author":
                    st = cog._base_telemetry()
                    story = tool_author_story_or_book(
                        str(body.get("prompt") or "Write a short story about the Belfast crane banksman"),
                        st,
                        voice=str(body.get("voice") or "street_poet"),
                        dialect=str(body.get("dialect") or "ulster_belfast"),
                        synthesize_audio=True,
                    )
                    wav_p = (story.get("audio") or {}).get("wav_path")
                    if wav_p:
                        fname = Path(wav_p).name
                        story["wav_file"] = fname
                        story["wav_url"] = f"/api/voice/wav?file={fname}"
                        if body.get("play_on_host", True):
                            story["played_on_host"] = bool(get_neural_audio_engine().play_wav(wav_p, block=False).get("ok"))
                    self._send_json(200 if story.get("ok") else 400, story)
                    return
                if path == "/api/reset":
                    cog.reset(str(body.get("peer_id") or "web_operator"))
                    self._send_json(200, {"ok": True, "reset": True})
                    return
                if path == "/api/obsidian/sync":
                    full = bool(body.get("full", True))
                    res = tool_obsidian_sync_connectome(full=full)
                    self._send_json(200 if res.get("ok") else 500, res)
                    return
                if path == "/api/autonomy/initiative":
                    do_exec = bool(body.get("execute", True))
                    res = cog.execute_autonomous_initiative(execute=do_exec)
                    if res.get("ok") and (body.get("speak") is True or voice_ctrl.auto_speak):
                        res["audio"] = voice_ctrl.speak(
                            str(res.get("statement") or ""),
                            voice="natural",
                            dialect="standard_plain",
                            play_on_host=bool(body.get("play_on_host", True)),
                        )
                    self._send_json(200 if res.get("ok") else 400, res)
                    return
                if path == "/api/autonomy/loop":
                    action = str(body.get("action") or "status").strip().lower()
                    if action == "run_now":
                        res = entity_loop.run_cycle_now(
                            goal_override=str(body.get("goal") or ""),
                            mode_override=str(body.get("mode") or ""),
                        )
                        self._send_json(200 if res.get("ok") else 409, res)
                        return
                    if action == "start":
                        self._send_json(200, entity_loop.start(initial_delay_s=0.0))
                        return
                    if action == "pause":
                        self._send_json(200, entity_loop.pause())
                        return
                    if action == "config":
                        self._send_json(
                            200,
                            entity_loop.configure(
                                interval_s=float(body["interval_s"]) if body.get("interval_s") is not None else None,
                                speak_autonomously=bool(body["speak_autonomously"]) if body.get("speak_autonomously") is not None else None,
                            ),
                        )
                        return
                    self._send_json(200, entity_loop.status())
                    return
                if path == "/api/skills/run":
                    skill_name = str(body.get("skill_name") or "").strip()
                    goal = str(body.get("goal") or "").strip()
                    if skill_name:
                        res = cog.execute_existing_skill(skill_name, body.get("params"))
                        self._send_json(200 if res.get("ok") else 400, res)
                        return
                    if goal:
                        live_ctx = cog._build_live_skill_context()
                        res = synthesize_and_execute_skill(goal, live_ctx, cog.tools)
                        self._send_json(200 if res.get("ok") else 400, res)
                        return
                    self._send_json(400, {"ok": False, "error": "provide_skill_name_or_goal"})
                    return
                if path == "/api/cognition/deep_reason":
                    from aureon.intelligence.unified_metacognitive_reasoner import run_unified_metacognitive_reasoning

                    q = str(body.get("prompt") or body.get("text") or "").strip()
                    res = run_unified_metacognitive_reasoning(
                        q,
                        llm_query_fn=query_aureon_7b,
                        voice=str(body.get("voice") or "natural"),
                        dialect=str(body.get("dialect") or "standard_plain"),
                    )
                    self._send_json(200 if res.get("ok") else 422, res)
                    return
                if path == "/api/physics/solve":
                    from aureon.intelligence.sovereign_physics_compute import dispatch_physics_compute

                    q = str(body.get("prompt") or body.get("text") or "").strip()
                    res = dispatch_physics_compute(q)
                    if res is None:
                        self._send_json(400, {"ok": False, "error": "no_physics_solver_matched"})
                        return
                    self._send_json(200 if res.get("ok") else 422, res)
                    return
                if path == "/api/knowledge/stream":
                    from aureon.intelligence.live_knowledge_streamer import get_live_knowledge_streamer

                    streamer = get_live_knowledge_streamer()
                    url = str(body.get("url") or "").strip()
                    query = str(body.get("query") or "").strip()
                    raw_sources = body.get("sources")
                    sources_t = tuple(str(s) for s in raw_sources) if isinstance(raw_sources, list) and raw_sources else None
                    max_results = max(1, min(5, int(body.get("max_results") or 2)))
                    if url:
                        res = streamer.stream_url(url)
                    elif query:
                        res = streamer.capture_unseen_knowledge(query, max_results=max_results, sources=sources_t)
                    else:
                        self._send_json(400, {"ok": False, "error": "provide_query_or_url"})
                        return
                    self._send_json(200 if res.get("ok") else 422, res)
                    return
                if path == "/api/knowledge/seal":
                    from aureon.governance.balance_compliance import BalanceController, BalanceMeasurement
                    from aureon.intelligence.live_knowledge_streamer import get_live_knowledge_streamer

                    streamer = get_live_knowledge_streamer()
                    gamma = float(body.get("coherence_gamma") or 0.962)
                    t_counter = int(body.get("temporal_counter") or int(time.time()))
                    bal = BalanceController()
                    bal_status = bal.register(
                        BalanceMeasurement(
                            planet=0.92,
                            people=0.92,
                            progress=0.92,
                            profit=0.90,
                            coherence=min(1.0, max(0.0, gamma)),
                            dissonance=0.05,
                        ),
                        timestamp=time.time(),
                    )
                    res = streamer.seal_and_unwrap_world_memory_via_plumber(
                        coherence_gamma=gamma,
                        temporal_counter=t_counter,
                        balance_status=bal_status,
                    )
                    if bool(body.get("probe_fail_closed", False)):
                        low_g = streamer.seal_and_unwrap_world_memory_via_plumber(
                            coherence_gamma=0.80,
                            temporal_counter=t_counter + 1,
                            balance_status=bal_status,
                        )
                        res["fail_closed_low_gamma_probe"] = low_g
                    self._send_json(200 if res.get("ok") else 422, res)
                    return
                if path == "/api/knowledge/multihop":
                    from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

                    q = str(body.get("query") or body.get("prompt") or "").strip()
                    if not q:
                        self._send_json(400, {"ok": False, "error": "provide_query"})
                        return
                    mem = get_live_topological_world_memory()
                    res = mem.query_multihop_world_memory(
                        q,
                        max_hops=max(1, min(12, int(body.get("max_hops") or 4))),
                        reinforce_on_hit=bool(body.get("reinforce", True)),
                        flux=float(body.get("flux") or 0.85),
                        dt=float(body.get("dt") or 0.25),
                    )
                    self._send_json(200, res)
                    return
                if path == "/api/knowledge/decay":
                    from aureon.intelligence.live_knowledge_streamer import get_live_topological_world_memory

                    mem = get_live_topological_world_memory()
                    steps = max(1, min(50, int(body.get("steps") or 1)))
                    dt_val = float(body.get("dt") or 1.0)
                    decay_val = float(body.get("decay") or 0.15)
                    pruned_acc = 0
                    last_step: dict[str, Any] = {"remaining": len(mem.records_by_godel), "pruned": 0}
                    for _ in range(steps):
                        last_step = mem.decay_step(dt=dt_val, decay=decay_val)
                        pruned_acc += int(last_step.get("pruned") or 0)
                    self._send_json(
                        200,
                        {
                            "ok": True,
                            "steps": steps,
                            "dt": dt_val,
                            "decay": decay_val,
                            "pruned": pruned_acc,
                            "remaining": int(last_step.get("remaining") or 0),
                            "memory_stats": mem.stats(),
                            "orders": 0,
                            "observation_only": True,
                        },
                    )
                    return
                if path == "/api/sources/gather":
                    from aureon.intelligence.universal_open_source_hub import get_universal_open_source_hub

                    q = str(body.get("query") or body.get("prompt") or "").strip()
                    if not q:
                        self._send_json(400, {"ok": False, "error": "provide_query"})
                        return
                    res = get_universal_open_source_hub().gather_for_intent(
                        q,
                        max_results=max(1, min(6, int(body.get("max_results") or 3))),
                        include_live_streams=bool(body.get("include_live_streams", True)),
                        fold_into_mycelia=bool(body.get("fold_into_mycelia", True)),
                    )
                    self._send_json(200 if res.get("ok") else 422, res)
                    return
                if path == "/api/sources/pull_thread":
                    from aureon.intelligence.universal_open_source_hub import get_universal_open_source_hub

                    q = str(body.get("query") or body.get("prompt") or "").strip()
                    if not q:
                        self._send_json(400, {"ok": False, "error": "provide_query"})
                        return
                    res = get_universal_open_source_hub().pull_the_thread(
                        q,
                        depth=max(1, min(4, int(body.get("depth") or 2))),
                        max_total_records=max(2, min(8, int(body.get("max_results") or 5))),
                    )
                    self._send_json(200 if res.get("ok") else 422, res)
                    return
                if path == "/api/coding/solve":
                    from aureon.intelligence.unified_coding_engine import run_unified_coding_engine

                    q = str(body.get("prompt") or body.get("text") or "").strip()
                    if not q:
                        self._send_json(400, {"ok": False, "error": "provide_prompt"})
                        return
                    res = run_unified_coding_engine(
                        q,
                        explicit_tests=str(body.get("tests") or ""),
                        peer_id=str(body.get("peer_id") or "api_operator"),
                        skip_llm_draft=bool(body.get("skip_llm_draft", False)),
                    )
                    self._send_json(200 if res.get("ok") else 422, res)
                    return
                if path == "/api/coding/repair":
                    from aureon.intelligence.unified_coding_engine import run_unified_coding_engine

                    code_in = str(body.get("code") or "").strip()
                    tests_in = str(body.get("tests") or "").strip()
                    q_in = str(body.get("prompt") or "").strip()
                    if not code_in and not q_in:
                        self._send_json(400, {"ok": False, "error": "provide_code_or_prompt"})
                        return
                    combined = q_in or f"Fix the bugs in this Python implementation so all assertions pass:\n```python\n{code_in}\n```"
                    if code_in and "```" not in combined:
                        combined = f"{combined}\n```python\n{code_in}\n```"
                    res = run_unified_coding_engine(
                        combined,
                        explicit_tests=tests_in,
                        peer_id=str(body.get("peer_id") or "api_repair"),
                        skip_llm_draft=bool(body.get("skip_llm_draft", False)),
                    )
                    self._send_json(200 if res.get("ok") else 422, res)
                    return
                if path == "/api/coding/expand":
                    from aureon.intelligence.unified_coding_engine import run_unified_coding_engine

                    q = str(body.get("prompt") or body.get("text") or "").strip()
                    if not q:
                        self._send_json(400, {"ok": False, "error": "provide_prompt"})
                        return
                    res = run_unified_coding_engine(
                        q,
                        explicit_tests=str(body.get("tests") or ""),
                        peer_id=str(body.get("peer_id") or "api_otf_expand"),
                        skip_llm_draft=bool(body.get("skip_llm_draft", False)),
                        allow_otf_network=bool(body.get("allow_otf_network", True)),
                    )
                    self._send_json(200 if res.get("ok") else 422, res)
                    return
                if path == "/api/benchmark/run":
                    sids = body.get("scenario_ids")
                    report = run_agent_harness_benchmark(
                        cog,
                        scenario_ids=sids if isinstance(sids, list) else None,
                        persist=True,
                    )
                    self._send_json(200, report)
                    return
                self._send_json(404, {"ok": False, "error": "not_found"})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    try:
        from aureon.intelligence.universal_open_source_hub import get_universal_open_source_hub

        get_universal_open_source_hub().start_background_streams()
    except Exception:
        pass

    ThreadingHTTPServer.allow_reuse_address = True
    ThreadingHTTPServer.daemon_threads = True
    srv = ThreadingHTTPServer((host, port), Handler)
    print(
        f"[sovereign-harness] listening on http://{host}:{port}/ "
        "(100% in-house Autonomous Aureon-OS + aureon-7b-v65k)",
        flush=True,
    )
    try:
        srv.serve_forever()
    finally:
        srv.server_close()
    return 0


def _format_receipt_line(out: dict[str, Any]) -> str:
    nn = out.get("aureon_7b") or {}
    hnc = (out.get("telemetry") or {}).get("hnc") or {}
    lam = f"{float(hnc['lambda_t']):.2f}" if hnc.get("lambda_t") is not None else "n/a"
    gam = f"{float(hnc['coherence_gamma']):.3f}" if hnc.get("coherence_gamma") is not None else "n/a"
    tools = ",".join(out.get("tools_executed") or []) or "hnc_field"
    parts = [f"tools={tools}"]
    if out.get("swarm_council"):
        parts.append(f"swarm={out['swarm_council'].get('lead')}")
    if out.get("skill_authored") and out["skill_authored"].get("ok"):
        parts.append(f"skill={out['skill_authored']['skill_name']}")
    parts.append(f"7B={nn.get('elapsed_ms', 0)}ms")
    parts.append(f"Λ(t)={lam} Γ={gam}")
    parts.append("borrowed_fallback=False")
    return "  [" + " | ".join(parts) + "]"


def run_repl(cog: SovereignAutonomousCognition, *, peer_id: str, voice: str | None, dialect: str | None) -> int:
    active_voice = voice
    active_dialect = dialect
    show_trace = False
    print("Aureon Sovereign Autonomous Agent Harness — 100% In-House Aureon-OS + aureon-7b-v65k (:11435)")
    print("Commands: /voice <id>, /dialect <id>, /skills, /benchmark, /state, /gears, /trace, /raw <prompt>, /reset, /quit")
    while True:
        try:
            line = input("\nYou> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            return 0
        if not line:
            continue
        if line in ("/quit", "/exit"):
            return 0
        if line == "/skills":
            lib = get_skill_library()
            print(f"SkillLibrary ({len(lib)} skills): " + ", ".join(s.name for s in lib.all()[:30]))
            continue
        if line == "/benchmark":
            rep = run_agent_harness_benchmark(cog, persist=True)
            s = rep["summary"]
            print(f"Benchmark: {s['passed_scenarios']}/{s['total_scenarios']} PASSED ({s['pass_rate_pct']}%) avg={s['avg_total_latency_ms']}ms")
            continue
        if line == "/state":
            print(json.dumps(cog._base_telemetry(), indent=2, default=str))
            continue
        if line == "/gears":
            print(json.dumps(capture_organism(), indent=2, default=str))
            continue
        if line == "/trace":
            show_trace = not show_trace
            print(f"Raw aureon-7b-v65k token trace: {'ON' if show_trace else 'OFF'}")
            continue
        if line.startswith("/raw "):
            raw_prompt = line.split(" ", 1)[1].strip()
            nn = query_aureon_7b(raw_prompt, code_mode=True, max_tokens=200, temperature=0.45)
            print(f"\n[raw aureon-7b-v65k {nn.get('elapsed_ms')}ms] {nn.get('text') or nn.get('error')}")
            continue
        if line == "/reset":
            cog.reset(peer_id)
            print("Session reset.")
            continue
        if line.startswith("/voice "):
            cand = line.split(" ", 1)[1].strip()
            if cand in VOICE_PROTOTYPES:
                active_voice = cand
                print(f"Voice set to: {cand}")
            else:
                print(f"Voices: {', '.join(VOICE_PROTOTYPES)}")
            continue
        if line.startswith("/dialect "):
            cand = line.split(" ", 1)[1].strip()
            if cand in _DIALECT_VOICE_FRAMES:
                active_dialect = cand
                print(f"Dialect set to: {cand}")
            else:
                print(f"Dialects: {', '.join(_DIALECT_VOICE_FRAMES)}")
            continue

        out = cog.reason(line, peer_id=peer_id, voice=active_voice, dialect=active_dialect)
        print(f"\nAureon [{out['voice']}|{out['dialect']}]> {out['reply']}")
        print(_format_receipt_line(out))
        nn = out.get("aureon_7b") or {}
        if show_trace and nn.get("text"):
            print(f"  [7B raw tokens] {nn['text'].replace(chr(10), ' ')[:200]}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="100% In-House Sovereign Autonomous Aureon Agent Harness")
    parser.add_argument("--repl", action="store_true", help="Interactive terminal chat")
    parser.add_argument("--say", type=str, default="", help="Send a single message and print reply")
    parser.add_argument("--json", action="store_true", help="Output full JSON receipt for --say")
    parser.add_argument("--serve", action="store_true", help="Serve loopback Web UI & JSON API")
    parser.add_argument("--host", type=str, default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8792)
    parser.add_argument("--peer", type=str, default="operator")
    parser.add_argument("--voice", type=str, default="")
    parser.add_argument("--dialect", type=str, default="")
    args = parser.parse_args(argv)

    cog = SovereignAutonomousCognition()
    if args.serve:
        return serve_http(cog, host=args.host, port=args.port)
    if args.say:
        out = cog.reason(
            args.say,
            peer_id=args.peer,
            voice=args.voice or None,
            dialect=args.dialect or None,
        )
        if args.json:
            print(json.dumps(out, indent=2, default=str))
        else:
            print(out["reply"])
            print(_format_receipt_line(out))
        return 0
    return run_repl(cog, peer_id=args.peer, voice=args.voice or None, dialect=args.dialect or None)


if __name__ == "__main__":
    raise SystemExit(main())
