#!/usr/bin/env python3
"""Aureon Creative Design, OCR, Camera, Video Studio & HNC Mirror-Clone Research Arena (Local Sovereign Web App).

Provides a 5-Tab interactive localhost studio (`100% local`, `orders=0`, `observation_only=True`):
  1. HNC Mirror-Clone War-Game Arena (Alpha Sovereign vs. Opposite Mirror Rival Omega Ping-Pong + SVG Convergence Curve)
  2. Deep Company & Competitor Research Station + Live Borg Reference Vault & Arena Playbooks
  3. Real Neural OCR (RapidOCR ONNX) & OpenCV 5.1 Image Recognition Lab (upload PNG/JPG or audit live artwork)
  4. Full Camera Suite (WebRTC + OpenCV Hardware Probe) & Procedural Brand Artwork Studio (SVG + PNG + Tokens)
  5. Automated Video Studio & Timeline Renderer (Real H.264 MP4 export + OpenCV/OCR QA + Inline `<video>` player)

Follows Modern Web Guidance (`light-dark()`, `<meta name="color-scheme">`, responsive `<div tabindex="0" role="region">`
tables, semantic `<nav aria-current="page">`, and zero-XSS DOM/SVG construction).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import base64
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.request
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

from aureon.cli.borg_replicator import BorgReplicatorEngine
from aureon.intelligence.creative_media_research_station import (
    CameraAndVideoStudioEngine,
    OCRAndVisualRecognizer,
    run_deep_content_and_competitor_research_station,
)
from aureon.intelligence.hnc_mirror_arena import run_hnc_mirror_clone_arena

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_STUDIO_OUT = REPO_ROOT / "state" / "creative_studio_output"

STUDIO_HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="light dark">
  <script>
    try {
      const s = localStorage.getItem("aureon-media-theme");
      document.querySelector('meta[name="color-scheme"]').content = s ? s : "dark";
    } catch (_e) {}
  </script>
  <title>Aureon-OS — Creative Design, OCR, Camera, Video Studio &amp; HNC Mirror Arena</title>
  <style>
    :root {
      color-scheme: light dark;
      --bg: light-dark(#f1f5f9, #060916);
      --surface: light-dark(#ffffff, #0e1528);
      --surface-2: light-dark(#f8fafc, #15203a);
      --border: light-dark(#cbd5e1, #243354);
      --text: light-dark(#0f172a, #f1f5f9);
      --muted: light-dark(#475569, #94a3b8);
      --primary: light-dark(#0284c7, #38bdf8);
      --purple: light-dark(#7c3aed, #a78bfa);
      --success: light-dark(#059669, #34d399);
      --accent: light-dark(#d97706, #f59e0b);
      --danger: light-dark(#e11d48, #fb7185);
    }
    :root:has(> head > meta[name="color-scheme"][content="dark"]) { color-scheme: dark; }
    :root:has(> head > meta[name="color-scheme"][content="light"]) { color-scheme: light; }
    * { box-sizing: border-box; }
    body { margin: 0; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; background: var(--bg); color: var(--text); }
    .shell { display: grid; grid-template-columns: 268px minmax(0, 1fr); min-height: 100vh; }
    @media (max-width: 900px) { .shell { grid-template-columns: 1fr; } }
    .sidebar { background: var(--surface); border-right: 1px solid var(--border); padding: 1rem; display: flex; flex-direction: column; gap: 0.75rem; }
    .brand { display: flex; align-items: center; gap: 0.7rem; padding-bottom: 0.75rem; border-bottom: 1px solid var(--border); }
    .mark { width: 40px; height: 40px; border-radius: 10px; background: linear-gradient(135deg, var(--primary), var(--purple)); color: #fff; font-weight: 800; display: grid; place-items: center; }
    .nav { display: grid; gap: 0.35rem; }
    .nav-btn {
      width: 100%; text-align: left; background: transparent; color: var(--text); border: 1px solid transparent;
      border-radius: 9px; padding: 0.62rem 0.78rem; font-weight: 600; font-size: 0.86rem; cursor: pointer;
      display: flex; justify-content: space-between; align-items: center;
    }
    .nav-btn[aria-current="page"] { background: rgba(56, 189, 248, 0.14); border-color: var(--primary); color: var(--primary); }
    .badge { font-size: 0.7rem; padding: 0.12rem 0.45rem; border-radius: 999px; background: var(--surface-2); border: 1px solid var(--border); font-family: Consolas, monospace; }
    .main { padding: 1.2rem 1.4rem; display: grid; gap: 1rem; align-content: start; }
    .topbar { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; }
    .panel { background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 1.1rem 1.2rem; display: grid; gap: 0.85rem; }
    .hero { border-left: 4px solid var(--purple); }
    .kicker { font-size: 0.72rem; font-weight: 800; letter-spacing: 0.08em; color: var(--primary); font-family: Consolas, monospace; }
    h1, h2, h3 { margin: 0; }
    .muted { color: var(--muted); font-size: 0.88rem; }
    .row { display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center; }
    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 0.75rem; }
    .kpi { background: var(--surface-2); border: 1px solid var(--border); border-radius: 11px; padding: 0.8rem 0.9rem; }
    .kpi span { font-size: 0.75rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; display: block; }
    .kpi strong { font-size: clamp(0.95rem, 1.25vw, 1.25rem); display: block; margin-top: 0.2rem; overflow-wrap: anywhere; line-height: 1.25; }
    input[type="text"], textarea, select {
      background: var(--surface-2); color: var(--text); border: 1px solid var(--border); border-radius: 9px;
      padding: 0.55rem 0.75rem; font-size: 0.9rem; font-family: inherit;
    }
    .grow { flex: 1 1 320px; }
    .btn {
      background: var(--surface-2); color: var(--text); border: 1px solid var(--border); border-radius: 9px;
      padding: 0.52rem 0.95rem; font-weight: 700; font-size: 0.84rem; cursor: pointer;
    }
    .btn.primary { background: var(--primary); border-color: var(--primary); color: #051120; }
    .btn.purple { background: var(--purple); border-color: var(--purple); color: #ffffff; }
    .btn.success { background: var(--success); border-color: var(--success); color: #041610; }
    .table-wrapper { overflow: auto; max-inline-size: 100%; max-block-size: min(560px, 75vh); container-type: inline-size; }
    table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.85rem; }
    caption { text-align: left; font-size: 0.8rem; color: var(--muted); padding-block-end: 0.5rem; font-weight: 600; }
    th, td { text-align: left; padding: 0.55rem 0.65rem; border-bottom: 1px solid var(--border); }
    thead th { color: var(--muted); font-size: 0.75rem; text-transform: uppercase; position: sticky; inset-block-start: 0; z-index: 2; background: var(--surface); }
    tbody th { position: sticky; inset-inline-start: 0; z-index: 1; background: var(--surface); font-weight: 700; }
    @container (width < 640px) {
      .league-table, .league-table thead, .league-table tbody, .league-table tr, .league-table th, .league-table td { display: block; }
      .league-table thead { display: none; }
      .league-table tr { margin-block-end: 0.9rem; border: 1px solid var(--border); border-radius: 10px; padding: 0.45rem; background: var(--surface-2); }
      .league-table tbody th { position: sticky; inset-block-start: 0; background: var(--surface-2); border-bottom: 1px solid var(--border); }
      .league-table td::before { content: attr(data-label) ": "; font-weight: 700; color: var(--muted); }
    }
    .pill { display: inline-block; padding: 0.14rem 0.52rem; border-radius: 999px; font-size: 0.74rem; font-weight: 700; background: rgba(52, 211, 153, 0.16); color: var(--success); }
    .pill.warn { background: rgba(245, 158, 11, 0.18); color: var(--accent); }
    .pill.info { background: rgba(56, 189, 248, 0.16); color: var(--primary); }
    .mono { font-family: Consolas, monospace; font-size: 0.82rem; }
    .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 0.8rem; }
    .card { background: var(--surface-2); border: 1px solid var(--border); border-radius: 11px; padding: 0.85rem 0.95rem; display: grid; gap: 0.4rem; }
    .swatch-row { display: flex; flex-wrap: wrap; gap: 0.5rem; }
    .swatch { display: inline-flex; align-items: center; gap: 0.4rem; padding: 0.25rem 0.55rem; border-radius: 8px; border: 1px solid var(--border); background: var(--surface-2); font-family: Consolas, monospace; font-size: 0.78rem; }
    .swatch-dot { width: 16px; height: 16px; border-radius: 4px; border: 1px solid rgba(255,255,255,0.25); }
    .preview-img { max-width: 100%; border-radius: 10px; border: 1px solid var(--border); display: block; }
    .pre-box { background: #050914; color: #cbd5e1; border: 1px solid var(--border); border-radius: 10px; padding: 0.8rem; max-height: 260px; overflow: auto; font-family: Consolas, monospace; font-size: 0.78rem; white-space: pre-wrap; margin: 0; }
    video { width: 100%; max-height: 360px; border-radius: 10px; border: 1px solid var(--border); background: #000; }
    .view[hidden] { display: none !important; }
  </style>
</head>
<body>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="mark">AZ</div>
        <div>
          <strong>Aureon Media &amp; Arena</strong>
          <div class="muted" style="font-size:0.75rem;">OCR · Camera · Video · Borg · HNC</div>
        </div>
      </div>
      <nav class="nav" aria-label="Research & Media Studio Views">
        <button type="button" class="nav-btn" data-tab="arena" aria-current="page"><span>1. HNC Mirror-Clone Arena</span><span class="badge" id="b-arena">PING</span></button>
        <button type="button" class="nav-btn" data-tab="research"><span>2. Research Station &amp; Borg</span><span class="badge" id="b-borg">0</span></button>
        <button type="button" class="nav-btn" data-tab="ocr"><span>3. OCR &amp; Vision Lab</span><span class="badge">CV5</span></button>
        <button type="button" class="nav-btn" data-tab="camera"><span>4. Camera &amp; Artwork Studio</span><span class="badge">SVG</span></button>
        <button type="button" class="nav-btn" data-tab="video"><span>5. H.264 Video Studio</span><span class="badge">MP4</span></button>
        <button type="button" class="nav-btn" data-tab="v2t"><span>6. Video-to-Text Learner</span><span class="badge" id="b-v2t">STT</span></button>
        <button type="button" class="nav-btn" data-tab="league"><span>7. 9-Clone Spore League</span><span class="badge" id="b-league">9xP2P</span></button>
        <button type="button" class="nav-btn" data-tab="commercial"><span>8. Money, Voice &amp; Pitch</span><span class="badge" id="b-comm">12xPRO</span></button>
        <button type="button" class="nav-btn" data-tab="content"><span>9. Content &amp; Avatar Studio</span><span class="badge" id="b-cnt">0-SLOP</span></button>
      </nav>
      <div class="card" style="margin-top:auto;">
        <div class="kicker">SOVEREIGN STATUS</div>
        <div class="mono" id="cap-summary">Probing local stack...</div>
        <div class="row">
          <button type="button" class="btn" id="btn-theme-dark">Dark</button>
          <button type="button" class="btn" id="btn-theme-light">Light</button>
        </div>
      </div>
    </aside>

    <main class="main">
      <!-- TAB 1: HNC MIRROR-CLONE PING-PONG ARENA -->
      <section class="view" id="tab-arena">
        <div class="panel hero">
          <div class="kicker">HNC ADVERSARIAL MIRROR-CLONE PING-PONG WAR-GAME · WINNER TAKES ALL</div>
          <h1>Alpha (Aureon Sovereign) vs. Omega (Opposite Mirror Rival)</h1>
          <p class="muted">A full mirror clone of Aureon runs the opposite competing business head-to-head across 8 battlegrounds, firing live counter-attacks until Bayesian Win Probability P(Alpha) &ge; 90% and zero half-baked gaps remain — assimilating every winning move into Borg.</p>
          <div class="row">
            <input type="text" id="arena-prompt" class="grow" value="Build a Fortune-500 Corporate Business OS & Creative OCR/Camera/Video Studio for R&A Consulting (Aureon Zorza Technologies)">
            <select id="arena-domain">
              <option value="auto">Domain: Auto-Detect</option>
              <option value="creative_media_studio">Creative / OCR / Video Studio</option>
              <option value="saas_app">Enterprise SaaS / CRM</option>
              <option value="website">Interactive Website</option>
              <option value="game">3D / ECS Game</option>
              <option value="ai_developer_tool">AI Developer Tool</option>
            </select>
            <button type="button" class="btn purple" id="btn-run-arena">Launch Winner-Takes-All Ping-Pong Duel</button>
          </div>
        </div>
        <div class="kpi-grid" id="arena-kpis"></div>
        <div class="panel">
          <h2>Bayesian Win Probability P(Alpha) &amp; HNC Coherence &Gamma; Convergence Curve</h2>
          <div id="arena-svg-host"></div>
        </div>
        <div class="panel">
          <h2>8-Battleground Alpha vs. Opposite Mirror Clone Scoreboard</h2>
          <div tabindex="0" role="region" aria-label="Mirror Clone Arena Scoreboard" class="table-wrapper">
            <table>
              <thead><tr><th>Battleground</th><th>Weight</th><th>Alpha (Aureon)</th><th>Omega (Mirror Rival)</th><th>Margin</th><th>Winner</th></tr></thead>
              <tbody id="arena-matrix-tbody"></tbody>
            </table>
          </div>
        </div>
        <div class="panel">
          <h2>Round-by-Round Ping-Pong Attack &amp; Counter-Evolution Log</h2>
          <div id="arena-rounds-cards" class="cards"></div>
        </div>
      </section>

      <!-- TAB 2: DEEP COMPETITOR RESEARCH STATION & BORG COLLECTIVE VAULT -->
      <section class="view" id="tab-research" hidden>
        <div class="panel hero">
          <div class="kicker">NO STONE UNTURNED · MULTI-DOMAIN COMPETITOR HARVESTER -> BORG COLLECTIVE</div>
          <h1>Automated Market, Design &amp; Content Research Station</h1>
          <div class="row">
            <input type="text" id="res-prompt" class="grow" value="Design artwork, OCR image recognition, camera suite and H.264 video studio">
            <label class="row muted"><input type="checkbox" id="res-network"> Live Web Scan</label>
            <button type="button" class="btn primary" id="btn-run-research">Run Deep Research &amp; Assimilate to Borg</button>
          </div>
        </div>
        <div class="kpi-grid" id="res-kpis"></div>
        <div class="panel">
          <h2>Borg Collective Reference Vault &amp; Mirror Arena Playbooks</h2>
          <div id="borg-vault-cards" class="cards"></div>
        </div>
      </section>

      <!-- TAB 3: REAL NEURAL OCR & OPENCV 5.1 IMAGE RECOGNITION LAB -->
      <section class="view" id="tab-ocr" hidden>
        <div class="panel hero">
          <div class="kicker">RAPIDOCR ONNX NEURAL OCR + OPENCV 5.1 VISUAL RECOGNITION</div>
          <h1>OCR, Brand Palette, WCAG Contrast, Contour &amp; QR Inspector</h1>
          <div class="row">
            <input type="file" id="ocr-file-input" accept="image/png,image/jpeg,image/webp">
            <button type="button" class="btn primary" id="btn-ocr-sample">Generate Brand Artwork &amp; Run Live OCR + CV</button>
          </div>
        </div>
        <div class="kpi-grid" id="ocr-kpis"></div>
        <div class="panel">
          <h2>Dominant HEX Brand Palette &amp; Visual Telemetry</h2>
          <div id="ocr-swatches" class="swatch-row"></div>
          <pre id="ocr-text-out" class="pre-box">Click "Generate Brand Artwork & Run Live OCR + CV" or upload any PNG/JPG to inspect.</pre>
        </div>
      </section>

      <!-- TAB 4: FULL CAMERA SUITE & PROCEDURAL ARTWORK STUDIO -->
      <section class="view" id="tab-camera" hidden>
        <div class="panel hero">
          <div class="kicker">WEBRTC LIVE CAMERA + OPENCV HARDWARE PROBE + PROCEDURAL SVG/PNG ARTWORK</div>
          <h1>Full Camera Suite &amp; Brand Artwork Generator</h1>
          <div class="row">
            <input type="text" id="art-brand" value="Aureon Zorza Technologies" style="min-width:260px;">
            <input type="text" id="art-tagline" class="grow" value="Sovereign Fortune-500 AI & Creative Intelligence · Belfast UK">
            <button type="button" class="btn primary" id="btn-gen-art">Synthesize Brand Pack (SVG + PNG + Tokens)</button>
            <button type="button" class="btn" id="btn-probe-cam">Probe Hardware Cameras</button>
          </div>
        </div>
        <div class="cards">
          <div class="card">
            <h3>Generated Hero Artwork (1280x720 PNG)</h3>
            <img id="art-preview-img" class="preview-img" alt="Generated brand hero artwork" hidden>
            <pre id="art-audit-out" class="pre-box">Click "Synthesize Brand Pack" to generate vector SVG logo, 720p banner PNG & design tokens audited by OCR+CV.</pre>
          </div>
          <div class="card">
            <h3>Hardware &amp; WebRTC Camera Suite</h3>
            <video id="cam-video" autoplay playsinline muted></video>
            <pre id="cam-status-out" class="pre-box">Click "Probe Hardware Cameras" to enumerate OpenCV capture devices.</pre>
          </div>
        </div>
      </section>

      <!-- TAB 6: VIDEO-TO-TEXT ON-THE-FLY SELF-LEARNER -->
      <section class="view" id="tab-v2t" hidden>
        <div class="panel hero">
          <div class="kicker">LOCAL WHISPER SPEECH-TO-TEXT + RAPIDOCR KEYFRAMES -> BORG + MYCELIA + SFT</div>
          <h1>Feed Videos Into Text &amp; Learn On-The-Fly</h1>
          <p class="muted">Feed any local MP4/MKV/WebM video (or an entire folder of videos) so Aureon transcribes spoken audio, extracts on-screen visual OCR, distills self-improvement directives, and assimilates everything into Borg Vault &amp; 64-bit Mycelia.</p>
          <div class="row">
            <input type="text" id="v2t-path" class="grow" placeholder="Path to local video file or folder (e.g. C:\path\to\video.mp4)">
            <input type="text" id="v2t-goal" style="min-width:220px;" value="Upgrade Aureon-OS to best version of itself">
            <button type="button" class="btn purple" id="btn-v2t-learn">Convert Video -> Text &amp; Learn</button>
            <button type="button" class="btn primary" id="btn-v2t-folder">Feed Entire Folder</button>
          </div>
        </div>
        <div class="kpi-grid" id="v2t-kpis"></div>
        <div class="panel">
          <h2>Extracted Speech + Visual OCR Transcript &amp; Self-Improvement Directives</h2>
          <pre id="v2t-out" class="pre-box">Enter a video file or folder path above and click "Convert Video -> Text & Learn".</pre>
        </div>
        <div class="panel">
          <h2>Borg Video-to-Text Learning Vault (Watched &amp; Assimilated Videos)</h2>
          <div id="v2t-vault-cards" class="cards"></div>
        </div>
      </section>

      <!-- TAB 7: 9-CLONE CORPORATE SPORE P2P BUSINESS WAR-GAME LEAGUE -->
      <section class="view" id="tab-league" hidden>
        <div class="panel hero">
          <div class="kicker">9+ REAL ED25519 SPORE P2P BUSINESS CLONES · INTERNAL RIVALRY + P2P KNOWLEDGE SHARING VS. THE WORLD</div>
          <h1>9-Clone Corporate Spore P2P League — Win the Internet</h1>
          <p class="muted">Spawns 9–12 specialized corporate division clones on live Ed25519-signed TCP Spore P2P nodes. Clones compete internally on an Elo leaderboard AND jointly against World Internet incumbents while sharing breakthroughs over real Spore P2P &amp; SporeBook until collective P(Win Internet) &ge; 95%.</p>
          <div class="row">
            <input type="text" id="league-goal" class="grow" value="Aureon Zorza Technologies — Sovereign Fortune-500 AI Business OS">
            <select id="league-count">
              <option value="9" selected>9 Corporate Clones</option>
              <option value="10">10 Corporate Clones</option>
              <option value="11">11 Corporate Clones</option>
              <option value="12">12 Corporate Clones</option>
            </select>
            <select id="league-rounds">
              <option value="6">Up to 6 Rounds</option>
              <option value="8" selected>Up to 8 Rounds</option>
              <option value="10">Up to 10 Rounds</option>
            </select>
            <button type="button" class="btn success" id="btn-run-league">Launch 9-Clone Spore P2P League</button>
          </div>
        </div>
        <div class="kpi-grid" id="league-kpis"></div>
        <div class="panel">
          <h2>Collective Win-the-Internet Probability P(Win Internet) &amp; 9-Node Coherence &Gamma; Curve</h2>
          <div id="league-svg-host"></div>
        </div>
        <div class="panel">
          <h2>9-Clone Internal Elo &amp; World Incumbent Dominance Leaderboard</h2>
          <div tabindex="0" role="region" aria-labelledby="league-table-caption" class="table-wrapper">
            <table class="league-table">
              <caption id="league-table-caption">Live Ed25519 Spore P2P corporate division rankings vs. World Internet incumbents</caption>
              <thead>
                <tr>
                  <th>Rank &amp; Clone</th>
                  <th>Business Division</th>
                  <th>Internal Elo</th>
                  <th>World Incumbent Field</th>
                  <th>Clone vs World</th>
                  <th>P(Beat World)</th>
                  <th>P2P Spores (Tx/Rx)</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody id="league-tbody"></tbody>
            </table>
          </div>
        </div>
        <div class="panel">
          <h2>Live Ed25519-Signed Spore P2P Breakthrough Broadcast Stream</h2>
          <div id="league-spores-cards" class="cards"></div>
        </div>
      </section>

      <!-- TAB 8: FOLLOW-THE-MONEY COMPASS, AUTHENTIC VOICE STUDIO & FULL COMMERCIAL PIPELINE -->
      <section class="view" id="tab-commercial" hidden>
        <div class="panel hero">
          <div class="kicker">FOLLOW THE MONEY (DATA COMPASS ONLY · ORDERS=0) · AUTHENTIC NEURAL VOICE STUDIO · BUILD -> PRODUCE -> MARKET -> PITCH -> SELL</div>
          <h1>Unified Capital Compass, Acoustic Voice Studio &amp; Commercial Engine</h1>
          <p class="muted">Unifies Aureon's read-only Follow-the-Money Capital Compass with 12 Ed25519 Spore P2P clones, 24 kHz Kokoro/Piper broadcast voice mastering (-14 LUFS), narrated 720p H.264 pitch video production, 10-slide Executive Pitch Decks, GTM campaigns, and Sales Closer battlecards.</p>
          <div class="row">
            <input type="text" id="comm-company" value="Aureon Zorza Technologies" style="min-width:230px;">
            <input type="text" id="comm-goal" class="grow" value="Sovereign Fortune-500 Business OS, Follow-the-Money Compass & Authentic Voice/Video Production Studio">
            <label class="row muted"><input type="checkbox" id="comm-network"> Live Public Macro Feeds</label>
            <button type="button" class="btn primary" id="btn-run-compass">1. Follow-the-Money Compass</button>
            <button type="button" class="btn success" id="btn-run-commercial">2. Run Full 12-Clone Commercial Studio</button>
          </div>
        </div>
        <div class="kpi-grid" id="comm-kpis"></div>
        <div class="panel">
          <h2>Follow-the-Money Behind-the-Lines Sector Edge Matrix (Observation-Only)</h2>
          <div tabindex="0" role="region" aria-labelledby="compass-table-caption" class="table-wrapper">
            <table class="league-table">
              <caption id="compass-table-caption">Ranked global capital destinations, annual incumbent spend leaks, and Aureon sovereign wedges</caption>
              <thead>
                <tr>
                  <th>Rank &amp; Sector</th>
                  <th>Where Capital Leaks Today</th>
                  <th>Annual Leak / Team</th>
                  <th>Edge Score</th>
                  <th>Behind-the-Lines Aureon Wedge</th>
                </tr>
              </thead>
              <tbody id="compass-tbody"></tbody>
            </table>
          </div>
        </div>
        <div class="panel">
          <h2>Authentic Voicing &amp; Broadcast Acoustic Mastering Studio (Kokoro-82M 24 kHz + Piper Regional)</h2>
          <div class="row">
            <select id="voice-profile">
              <option value="executive_pitch" selected>Executive Boardroom Pitch (Kokoro Studio)</option>
              <option value="authentic_belfast_founder">Authentic Founder / Street-Poet (Kokoro Blend)</option>
              <option value="commercial_announcer">Commercial Brand Broadcast (Kokoro Natural)</option>
              <option value="regional_irish_studio">Authentic Regional Irish (Piper VITS)</option>
              <option value="regional_ulster_scots">Authentic Scottish / Ulster-Scots (Piper VITS)</option>
            </select>
            <button type="button" class="btn purple" id="btn-master-voice">Synthesize &amp; Master Broadcast Audio (-14 LUFS)</button>
          </div>
          <textarea id="voice-script" rows="3">Welcome to Aureon Zorza Technologies. Our Follow the Money Capital Compass, 12-clone Spore peer-to-peer network, and sovereign acoustic studio build, produce, market, and pitch best-in-sector products with zero cloud rent.</textarea>
          <div class="cards">
            <div class="card">
              <h3>Mastered Broadcast Audio Track (-14 LUFS · 0 Clipping)</h3>
              <audio id="comm-audio-player" controls style="width:100%;" hidden></audio>
              <pre id="voice-telemetry-out" class="pre-box">Click "Synthesize & Master Broadcast Audio" or "Run Full 12-Clone Commercial Studio" to generate mastered 24 kHz studio voice.</pre>
            </div>
            <div class="card">
              <h3>Narrated 720p H.264 Commercial Pitch Video</h3>
              <video id="comm-video-player" controls hidden></video>
              <pre id="comm-video-out" class="pre-box">Run the Full 12-Clone Commercial Studio to mux mastered studio audio onto verified 720p H.264 commercial scenes.</pre>
            </div>
          </div>
        </div>
        <div class="panel">
          <h2>10-Slide Executive Pitch Deck, GTM Campaigns &amp; Sales Closer Battlecards</h2>
          <div id="comm-pitch-cards" class="cards"></div>
        </div>
      </section>

      <!-- TAB 9: 6-STAGE FRONTIER BRAND CINEMA & ANTI-SLOP CONTENT STUDIO -->
      <section class="view" id="tab-content" hidden>
        <div class="panel hero">
          <div class="kicker">6-STAGE COLLABORATIVE PRODUCTION · DREAM ENGINE -> MARKET RESEARCH -> BRAND DNA -> MULTI-VOICE + SCORE + SIDECHAIN DUCKING -> 3D/DATA/CONSTELLATION CINEMA</div>
          <h1>Frontier Brand Motion-Graphics Cinema &amp; Anti-Slop Studio</h1>
          <p class="muted">Aureon's organs collaborate in 6 stages — Dream Engine 5W+H schematic, Market Research &amp; Follow-the-Money inspiration, Brand Visual &amp; Sonic DNA, Dual-Voice Cast + custom cinematic score + SFX + sidechain ducking (-14 LUFS), and 4 distinct 24 fps frontier motion-graphics acts (3D rotating sculpture, animated spend-leak bars, live 12-node Spore P2P packet constellation &amp; keynote closer).</p>
          <div class="row">
            <input type="text" id="cnt-brand" value="Aureon Zorza Technologies" style="min-width:220px;">
            <input type="text" id="cnt-offer" class="grow" value="Outperform bloated cloud AI, SaaS & media incumbents with sovereign 16-app OS, 12-clone P2P league and 24 kHz broadcast studio">
            <select id="cnt-theme">
              <option value="auto" selected>Brand DNA: Auto-Derive from Market</option>
              <option value="sovereign_obsidian_cyan">Sovereign Obsidian &amp; Cyan</option>
              <option value="emerald_capital_gold">Emerald Capital &amp; Gold</option>
              <option value="editorial_cobalt_violet">Editorial Cobalt &amp; Violet</option>
            </select>
            <select id="cnt-format">
              <option value="flagship_8_act" selected>8-Act Flagship Film (~75–95s · Full Detail)</option>
              <option value="spot_4_act">4-Act High-Impact Spot (~35–42s)</option>
            </select>
            <select id="cnt-aspects">
              <option value="16:9,9:16" selected>16:9 Cinema + 9:16 Reels</option>
              <option value="16:9">16:9 Widescreen Only</option>
              <option value="16:9,9:16,1:1">All 3 (16:9 + 9:16 + 1:1)</option>
            </select>
            <button type="button" class="btn success" id="btn-build-agency">Produce Full 8-Stage Agency Film + SEO + Subtitles</button>
            <button type="button" class="btn primary" id="btn-build-frontier">6-Stage Quick Cinema</button>
            <button type="button" class="btn" id="btn-build-content">Quick Avatar Cut</button>
          </div>
        </div>
        <div class="kpi-grid" id="cnt-kpis"></div>
        <div class="panel">
          <h2>6-Stage Collaborative Pipeline &amp; Mastered Multi-Voice + Score Soundtrack</h2>
          <audio id="cnt-master-audio" controls style="width:100%;" hidden></audio>
          <div id="cnt-stages-cards" class="cards"></div>
        </div>
        <div class="cards">
          <div class="card">
            <h3>16:9 Frontier Motion-Graphics Cinema Master (YouTube / LinkedIn / Keynote)</h3>
            <video id="cnt-vid-16x9" controls hidden></video>
          </div>
          <div class="card">
            <h3>9:16 Vertical Reels / Shorts / TikTok Cinema Master</h3>
            <video id="cnt-vid-9x16" controls style="max-height:420px;" hidden></video>
          </div>
        </div>
        <div class="panel">
          <h2>4-Act Frontier Motion-Graphics Filmstrip (3D Monolith · Data Cinema · 12-Node Constellation · Keynote Closer)</h2>
          <div id="cnt-filmstrip" class="cards"></div>
        </div>
        <div class="panel">
          <h2>SEO Engine, High-CTR Thumbnail, Timestamped Chapters &amp; SRT/VTT Subtitles</h2>
          <div class="cards">
            <div class="card">
              <h3>High-CTR Clickable Thumbnail (1280x720 · OpenCV + OCR Audited)</h3>
              <img id="cnt-thumb-img" class="preview-img" alt="High-CTR clickable thumbnail" hidden>
              <div id="cnt-sub-links" class="row"></div>
            </div>
            <div class="card">
              <h3>SEO Keyword Matrix, YouTube Chapters &amp; Schema.org JSON-LD</h3>
              <pre id="cnt-seo-out" class="pre-box">Click "Produce Full 8-Stage Agency Film + SEO + Subtitles" to generate SEO titles, keywords, JSON-LD, chapters, SRT/VTT captions, and all 8 animated acts.</pre>
            </div>
          </div>
        </div>
        <div class="panel">
          <h2>Multi-Voice Screenplay, Animation Designer Spec &amp; Hard Anti-Slop Optical/Motion/OCR Audit</h2>
          <div id="cnt-hooks-cards" class="cards"></div>
        </div>
      </section>

      <!-- TAB 5: AUTOMATED H.264 VIDEO STUDIO -->
      <section class="view" id="tab-video" hidden>
        <div class="panel hero">
          <div class="kicker">LOCAL FFMPEG H.264 VIDEO STUDIO + POST-RENDER OPENCV &amp; OCR FRAME QA</div>
          <h1>Multi-Scene Storyboard Video Renderer</h1>
          <div class="row">
            <input type="text" id="vid-title1" class="grow" value="Aureon-OS Creative & Mirror-Clone Research Station">
            <input type="text" id="vid-sub1" class="grow" value="Real RapidOCR, OpenCV 5.1, Camera Suite & Winner-Takes-All Arena">
            <button type="button" class="btn success" id="btn-render-video">Render Verified H.264 MP4 Video</button>
          </div>
        </div>
        <div class="panel">
          <h2>Rendered Video Preview &amp; OpenCV/OCR Readback Verification</h2>
          <video id="studio-video-player" controls hidden></video>
          <pre id="video-render-out" class="pre-box">Click "Render Verified H.264 MP4 Video" to encode a real playable MP4 locally via ffmpeg and verify frames via OpenCV + OCR.</pre>
        </div>
      </section>
    </main>
  </div>

  <script>
    const $ = (s) => document.querySelector(s);
    const $$ = (s) => Array.from(document.querySelectorAll(s));
    const el = (tag, cls, txt) => { const n = document.createElement(tag); if (cls) n.className = cls; if (txt !== undefined) n.textContent = txt; return n; };

    async function fetchJson(url, opts) {
      const r = await fetch(url, opts);
      return await r.json();
    }

    function switchTab(id) {
      for (const b of $$(".nav-btn")) b.setAttribute("aria-current", b.dataset.tab === id ? "page" : "false");
      for (const v of $$(".view")) v.hidden = v.id !== `tab-${id}`;
    }
    for (const b of $$(".nav-btn")) b.addEventListener("click", () => switchTab(b.dataset.tab));

    $("#btn-theme-dark").addEventListener("click", () => { document.querySelector('meta[name="color-scheme"]').content = "dark"; try { localStorage.setItem("aureon-media-theme", "dark"); } catch (_e) {} });
    $("#btn-theme-light").addEventListener("click", () => { document.querySelector('meta[name="color-scheme"]').content = "light"; try { localStorage.setItem("aureon-media-theme", "light"); } catch (_e) {} });

    function renderArenaCurve(report) {
      const host = $("#arena-svg-host");
      host.replaceChildren();
      const pts = [{ r: 0, p: report.initial_metrics.win_probability, g: report.initial_metrics.hnc_coherence_gamma }];
      for (const rd of (report.ping_pong_rounds || [])) pts.push({ r: rd.round, p: rd.metrics.win_probability, g: rd.metrics.hnc_coherence_gamma });
      const NS = "http://www.w3.org/2000/svg";
      const W = 720, H = 200, padL = 52, padR = 24, padT = 18, padB = 34;
      const svg = document.createElementNS(NS, "svg");
      svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
      svg.style.width = "100%";
      svg.style.maxHeight = "210px";
      const sx = (i) => padL + (i / Math.max(1, pts.length - 1)) * (W - padL - padR);
      const sy = (v) => H - padB - Math.max(0, Math.min(1, v)) * (H - padT - padB);
      const mkPath = (key, col) => {
        const d = pts.map((pt, i) => `${i === 0 ? "M" : "L"}${sx(i).toFixed(1)},${sy(pt[key]).toFixed(1)}`).join(" ");
        const p = document.createElementNS(NS, "path");
        p.setAttribute("d", d);
        p.setAttribute("fill", "none");
        p.setAttribute("stroke", col);
        p.setAttribute("stroke-width", "3.5");
        return p;
      };
      // 90% winner threshold guide line
      const th = document.createElementNS(NS, "line");
      th.setAttribute("x1", String(padL)); th.setAttribute("x2", String(W - padR));
      th.setAttribute("y1", sy(0.9).toFixed(1)); th.setAttribute("y2", sy(0.9).toFixed(1));
      th.setAttribute("stroke", "#34d399"); th.setAttribute("stroke-dasharray", "5 4"); th.setAttribute("opacity", "0.65");
      svg.append(th, mkPath("p", "#38bdf8"), mkPath("g", "#a78bfa"));
      pts.forEach((pt, i) => {
        const c = document.createElementNS(NS, "circle");
        c.setAttribute("cx", sx(i).toFixed(1)); c.setAttribute("cy", sy(pt.p).toFixed(1)); c.setAttribute("r", "5"); c.setAttribute("fill", "#38bdf8");
        const tx = document.createElementNS(NS, "text");
        tx.setAttribute("x", sx(i).toFixed(1)); tx.setAttribute("y", String(H - 10)); tx.setAttribute("text-anchor", "middle");
        tx.setAttribute("fill", "currentColor"); tx.setAttribute("font-size", "11");
        tx.textContent = i === 0 ? "Init" : `R${pt.r} (${Math.round(pt.p * 100)}%)`;
        svg.append(c, tx);
      });
      host.append(svg);
    }

    async function runArenaDuel() {
      const prompt = $("#arena-prompt").value;
      const domain = $("#arena-domain").value;
      const rep = await fetchJson("/api/arena/duel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, domain, allow_network: false, max_rounds: 6 }),
      });
      const fm = rep.final_metrics || {};
      const im = rep.initial_metrics || {};
      $("#b-arena").textContent = `${Math.round((fm.win_probability || 0) * 100)}%`;
      const kg = $("#arena-kpis");
      kg.replaceChildren();
      for (const [k, v] of [
        ["Verdict", String(rep.verdict || "DONE").replaceAll("_", " ")],
        ["P(Alpha Wins)", `${Math.round((im.win_probability || 0) * 100)}% -> ${Math.round((fm.win_probability || 0) * 100)}%`],
        ["HNC Coherence Gamma", `${fm.hnc_coherence_gamma || 0}`],
        ["Ping-Pong Rounds", `${rep.rounds_executed || 0} rounds`],
        ["No-Half-Baked Gate", rep.half_baked_gate_passed ? "PASS (0 Weak)" : "NEEDS WORK"],
      ]) {
        const box = el("div", "kpi");
        box.append(el("span", "", k), el("strong", "", v));
        kg.append(box);
      }
      renderArenaCurve(rep);
      const tb = $("#arena-matrix-tbody");
      tb.replaceChildren();
      for (const row of (rep.dimension_matrix || [])) {
        const tr = document.createElement("tr");
        const tdW = document.createElement("td");
        tdW.append(el("span", row.winner === "ALPHA" ? "pill" : "pill warn", row.winner));
        tr.append(
          el("td", "", row.label),
          el("td", "mono", `${Math.round(row.weight * 100)}%`),
          el("td", "mono", row.alpha_final.toFixed(2)),
          el("td", "mono", row.omega_final.toFixed(2)),
          el("td", "mono", `${row.margin >= 0 ? "+" : ""}${row.margin.toFixed(2)}`),
          tdW,
        );
        tb.append(tr);
      }
      const rc = $("#arena-rounds-cards");
      rc.replaceChildren();
      for (const rd of (rep.ping_pong_rounds || [])) {
        const card = el("article", "card");
        const m = rd.metrics || {};
        card.append(el("strong", "", `Round ${rd.round} · P(Win)=${Math.round((m.win_probability || 0) * 100)}% · Gamma=${m.hnc_coherence_gamma} · ΔH=${rd.shannon_info_gain_bits}b`));
        for (const atk of (rd.omega_pong_attacks || [])) {
          card.append(el("div", "muted", `PONG [Omega]: ${atk.label} — ${atk.attack_thesis}`));
        }
        for (const cnt of (rd.alpha_ping_counters || [])) {
          card.append(el("div", "mono", `PING [Alpha +${cnt.gain.toFixed(2)}]: ${cnt.architectural_upgrade}`));
        }
        rc.append(card);
      }
      loadBorgOverview();
    }

    async function loadBorgOverview() {
      const data = await fetchJson("/api/borg/overview");
      const mTotal = (data.market_vault || {}).total_in_vault || 0;
      const aTotal = (data.arena_playbooks || {}).total_in_vault || 0;
      $("#b-borg").textContent = `${mTotal + aTotal}`;
      const host = $("#borg-vault-cards");
      host.replaceChildren();
      for (const pl of ((data.arena_playbooks || {}).matches || [])) {
        const c = el("article", "card");
        c.append(
          el("span", "pill info", `ARENA PLAYBOOK · ${pl.domain}`),
          el("strong", "", `${pl.duel_id} · P(win)=${Math.round((pl.win_probability || 0) * 100)}% · Gamma=${pl.hnc_coherence_gamma}`),
          el("div", "muted", pl.prompt || ""),
        );
        host.append(c);
      }
      for (const mr of ((data.market_vault || {}).matches || [])) {
        const c = el("article", "card");
        c.append(
          el("span", "pill", `MARKET REF · ${mr.domain}`),
          el("strong", "", `${mr.reference_id} · ${(mr.competitor_names || []).slice(0, 3).join(", ")}`),
          el("div", "muted", `Signals: ${(mr.signals || []).slice(0, 6).join(", ")}`),
        );
        host.append(c);
      }
    }

    async function runResearch() {
      const rep = await fetchJson("/api/research/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt: $("#res-prompt").value, allow_network: $("#res-network").checked }),
      });
      const rm = rep.readiness_metrics || {};
      const kg = $("#res-kpis");
      kg.replaceChildren();
      for (const [k, v] of [
        ["Domain", rep.domain],
        ["Verdict", rm.verdict],
        ["Completeness", `${Math.round((rm.overall_completeness || 0) * 100)}%`],
        ["Research Depth", `${Math.round((rm.research_depth_score || 0) * 100)}%`],
        ["Media Stack", `${Math.round((rm.media_stack_readiness || 0) * 100)}%`],
      ]) {
        const b = el("div", "kpi");
        b.append(el("span", "", k), el("strong", "", String(v)));
        kg.append(b);
      }
      loadBorgOverview();
    }

    function renderOcrResult(res) {
      const kg = $("#ocr-kpis");
      kg.replaceChildren();
      const ocr = res.ocr || {};
      const vm = res.visual_metrics || {};
      for (const [k, v] of [
        ["OCR Engine", ocr.engine || "none"],
        ["OCR Lines", `${ocr.lines_count || 0} (${Math.round((ocr.mean_confidence || 0) * 100)}% conf)`],
        ["Design Craft", `${res.design_craft_score || 0}/100`],
        ["WCAG Contrast", `${res.wcag_max_contrast || 0}:1 (${res.wcag_aa_pass ? "AA PASS" : "LOW"})`],
        ["UI Regions / dHash", `${vm.detected_ui_regions || 0} · ${String(vm.dhash_64 || "").slice(0, 8)}`],
      ]) {
        const b = el("div", "kpi");
        b.append(el("span", "", k), el("strong", "", String(v)));
        kg.append(b);
      }
      const sw = $("#ocr-swatches");
      sw.replaceChildren();
      for (const col of (res.dominant_palette || [])) {
        const item = el("div", "swatch");
        const dot = el("span", "swatch-dot");
        dot.style.background = col.hex;
        item.append(dot, document.createTextNode(`${col.hex} (${col.share_pct}%)`));
        sw.append(item);
      }
      $("#ocr-text-out").textContent = ocr.full_text || JSON.stringify(res, null, 2);
    }

    async function generateArtwork(alsoShowInOcr) {
      const res = await fetchJson("/api/artwork/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ brand_name: $("#art-brand").value, tagline: $("#art-tagline").value }),
      });
      if (res.visual_ocr_audit) renderOcrResult(res.visual_ocr_audit);
      const img = $("#art-preview-img");
      if (img) {
        img.src = `/api/artifact/brand_hero_banner.png?t=${Date.now()}`;
        img.hidden = false;
      }
      $("#art-audit-out").textContent = JSON.stringify({
        ok: res.ok, brand: res.brand, files: res.files,
        design_craft_score: (res.visual_ocr_audit || {}).design_craft_score,
        ocr_lines: ((res.visual_ocr_audit || {}).ocr || {}).lines_count,
      }, null, 2);
      if (alsoShowInOcr) switchTab("ocr");
    }

    $("#ocr-file-input").addEventListener("change", async (e) => {
      const f = e.target.files && e.target.files[0];
      if (!f) return;
      const reader = new FileReader();
      reader.onload = async () => {
        const b64 = String(reader.result || "").split(",")[1] || "";
        const res = await fetchJson("/api/ocr/analyze", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ image_b64: b64 }),
        });
        renderOcrResult(res);
      };
      reader.readAsDataURL(f);
    });

    $("#btn-run-arena").addEventListener("click", runArenaDuel);
    $("#btn-run-research").addEventListener("click", runResearch);
    $("#btn-ocr-sample").addEventListener("click", () => generateArtwork(true));
    $("#btn-gen-art").addEventListener("click", () => generateArtwork(false));
    $("#btn-probe-cam").addEventListener("click", async () => {
      const res = await fetchJson("/api/camera/probe");
      $("#cam-status-out").textContent = JSON.stringify(res, null, 2);
    });
    $("#btn-render-video").addEventListener("click", async () => {
      $("#video-render-out").textContent = "Rendering H.264 MP4 via local ffmpeg & running OpenCV/OCR frame QA...";
      const res = await fetchJson("/api/video/render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scenes: [
            { badge: "SCENE 1", title: $("#vid-title1").value, subtitle: $("#vid-sub1").value, duration_sec: 1.5, accent_rgb: [56, 189, 248] },
            { badge: "SCENE 2", title: "HNC Mirror-Clone Winner Takes All", subtitle: "Alpha vs Omega Ping-Pong -> Borg Assimilated", duration_sec: 1.5, accent_rgb: [167, 139, 250] },
          ],
        }),
      });
      $("#video-render-out").textContent = JSON.stringify(res, null, 2);
      if (res.ok) {
        const vp = $("#studio-video-player");
        vp.src = `/api/artifact/studio_preview.mp4?t=${Date.now()}`;
        vp.hidden = false;
      }
    });

    async function loadVideoLessonsVault() {
      const data = await fetchJson("/api/borg/video-lessons");
      $("#b-v2t").textContent = `${data.total_in_vault || 0}`;
      const host = $("#v2t-vault-cards");
      if (!host) return;
      host.replaceChildren();
      for (const vl of (data.matches || [])) {
        const c = el("article", "card");
        c.append(
          el("span", "pill info", `VIDEO LESSON · ${vl.speech_words || 0} words · ${vl.ocr_keyframes || 0} OCR frames`),
          el("strong", "", vl.video_name || vl.video_id),
          el("div", "muted", `Organs: ${(vl.target_organs || []).join(", ")} | Concepts: ${(vl.top_concepts || []).slice(0, 6).join(", ")}`),
        );
        host.append(c);
      }
    }

    $("#btn-v2t-learn").addEventListener("click", async () => {
      $("#v2t-out").textContent = "Transcribing audio with local Whisper + scanning visual OCR keyframes + feeding Borg & Mycelia...";
      const res = await fetchJson("/api/video/learn", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ video_path: $("#v2t-path").value, focus_goal: $("#v2t-goal").value, max_duration_sec: 45, max_keyframes: 6 }),
      });
      const kg = $("#v2t-kpis");
      kg.replaceChildren();
      for (const [k, v] of [
        ["Status", res.ok ? "LEARNED ON-THE-FLY" : "ERROR"],
        ["Speech Words", String((res.speech || {}).word_count || 0)],
        ["OCR Keyframes", String((res.visual_ocr || {}).keyframes_analyzed || 0)],
        ["Target Organs", String(((res.self_improvement || {}).target_organs || []).length)],
        ["Mycelia Folded", String((res.borg_video_assimilation || {}).mycelia_folded || false)],
      ]) {
        const b = el("div", "kpi");
        b.append(el("span", "", k), el("strong", "", v));
        kg.append(b);
      }
      $("#v2t-out").textContent = res.ok
        ? `${res.transcript_preview || ""}\n\n[SELF-IMPROVEMENT DIRECTIVES]\n- ${((res.self_improvement || {}).self_improvement_directives || []).join("\n- ")}`
        : JSON.stringify(res, null, 2);
      loadVideoLessonsVault();
    });

    $("#btn-v2t-folder").addEventListener("click", async () => {
      $("#v2t-out").textContent = "Batch-feeding folder of videos into Aureon Video-to-Text Self-Learner...";
      const res = await fetchJson("/api/video/feed-folder", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ folder_path: $("#v2t-path").value, focus_goal: $("#v2t-goal").value, limit: 5, max_duration_sec: 30 }),
      });
      $("#v2t-out").textContent = JSON.stringify(res, null, 2);
      loadVideoLessonsVault();
    });

    function renderLeagueCurve(rep) {
      const host = $("#league-svg-host");
      if (!host) return;
      host.replaceChildren();
      const pts = [{ r: 0, p: (rep.initial_metrics || {}).win_internet_probability || 0, g: (rep.initial_metrics || {}).hnc_coherence_gamma || 0 }];
      for (const rd of (rep.round_history || [])) {
        pts.push({ r: rd.round, p: (rd.metrics || {}).win_internet_probability || 0, g: (rd.metrics || {}).hnc_coherence_gamma || 0 });
      }
      const NS = "http://www.w3.org/2000/svg";
      const W = 720, H = 200, padL = 52, padR = 24, padT = 18, padB = 34;
      const svg = document.createElementNS(NS, "svg");
      svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
      svg.style.width = "100%";
      svg.style.maxHeight = "210px";
      const sx = (i) => padL + (i / Math.max(1, pts.length - 1)) * (W - padL - padR);
      const sy = (v) => H - padB - Math.max(0, Math.min(1, v)) * (H - padT - padB);
      const mkPath = (key, col) => {
        const d = pts.map((pt, i) => `${i === 0 ? "M" : "L"}${sx(i).toFixed(1)},${sy(pt[key]).toFixed(1)}`).join(" ");
        const p = document.createElementNS(NS, "path");
        p.setAttribute("d", d);
        p.setAttribute("fill", "none");
        p.setAttribute("stroke", col);
        p.setAttribute("stroke-width", "3.5");
        return p;
      };
      const th = document.createElementNS(NS, "line");
      th.setAttribute("x1", String(padL)); th.setAttribute("x2", String(W - padR));
      th.setAttribute("y1", sy(0.95).toFixed(1)); th.setAttribute("y2", sy(0.95).toFixed(1));
      th.setAttribute("stroke", "#34d399"); th.setAttribute("stroke-dasharray", "5 4"); th.setAttribute("opacity", "0.75");
      svg.append(th, mkPath("p", "#34d399"), mkPath("g", "#38bdf8"));
      pts.forEach((pt, i) => {
        const c = document.createElementNS(NS, "circle");
        c.setAttribute("cx", sx(i).toFixed(1)); c.setAttribute("cy", sy(pt.p).toFixed(1)); c.setAttribute("r", "5"); c.setAttribute("fill", "#34d399");
        const tx = document.createElementNS(NS, "text");
        tx.setAttribute("x", sx(i).toFixed(1)); tx.setAttribute("y", String(H - 10)); tx.setAttribute("text-anchor", "middle");
        tx.setAttribute("fill", "currentColor"); tx.setAttribute("font-size", "11");
        tx.textContent = i === 0 ? "Init" : `R${pt.r} (${Math.round(pt.p * 100)}%)`;
        svg.append(c, tx);
      });
      host.append(svg);
    }

    async function runSporeLeague() {
      const kg = $("#league-kpis");
      const tb = $("#league-tbody");
      const spHost = $("#league-spores-cards");
      if (kg) { kg.replaceChildren(); const b = el("div", "kpi"); b.append(el("span", "", "Status"), el("strong", "", "Booting 9+ Live Ed25519 Spore P2P Nodes...")); kg.append(b); }
      const rep = await fetchJson("/api/league/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          company_goal: $("#league-goal").value,
          num_clones: Number($("#league-count").value || 9),
          max_rounds: Number($("#league-rounds").value || 8),
          allow_network: false,
        }),
      });
      const fm = rep.final_metrics || {};
      const im = rep.initial_metrics || {};
      const p2p = rep.spore_p2p_telemetry || {};
      $("#b-league").textContent = `${Math.round((fm.win_internet_probability || 0) * 100)}%`;
      kg.replaceChildren();
      for (const [k, v] of [
        ["Verdict", String(rep.verdict || "DONE").replaceAll("_", " ")],
        ["P(Win Internet)", `${Math.round((im.win_internet_probability || 0) * 100)}% -> ${Math.round((fm.win_internet_probability || 0) * 100)}%`],
        ["Clones Beating World", `${fm.clones_beating_world || 0}/${rep.clone_count || 9} Divisions`],
        ["HNC Coherence Gamma", String(fm.hnc_coherence_gamma || 0)],
        ["Ed25519 P2P Spores", `${p2p.ed25519_signed_spores_broadcast || 0} Tx / ${p2p.verified_peer_spore_deliveries || 0} Rx`],
        ["SHA-256 Receipt Chains", String(p2p.receipt_chains_valid || "0/9")],
      ]) {
        const box = el("div", "kpi");
        box.append(el("span", "", k), el("strong", "", v));
        kg.append(box);
      }
      renderLeagueCurve(rep);
      tb.replaceChildren();
      for (const row of (rep.clone_leaderboard || [])) {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        th.setAttribute("scope", "row");
        th.textContent = `#${row.internal_rank} ${row.name} (${String(row.node_id || "").slice(0, 14)})`;
        const cells = [
          ["Division", row.division],
          ["Internal Elo", String(row.elo)],
          ["World Incumbents", (row.world_incumbents || []).slice(0, 2).join(", ")],
          ["Clone vs World", `${Math.round((row.score || 0) * 100)}% vs ${Math.round((row.world_score || 0) * 100)}%`],
          ["P(Beat World)", `${Math.round((row.world_win_probability || 0) * 100)}%`],
          ["P2P Spores", `${row.spores_shared || 0} Tx / ${row.spores_received || 0} Rx`],
        ];
        tr.append(th);
        for (const [lbl, val] of cells) {
          const td = document.createElement("td");
          td.setAttribute("data-label", lbl);
          td.textContent = val;
          tr.append(td);
        }
        const tdSt = document.createElement("td");
        tdSt.setAttribute("data-label", "Status");
        tdSt.append(el("span", row.beats_world ? "pill" : "pill warn", row.beats_world ? "BEATS WORLD" : "CONTESTED"));
        tr.append(tdSt);
        tb.append(tr);
      }
      spHost.replaceChildren();
      for (const sp of (rep.spore_broadcast_feed || []).slice(-12).reverse()) {
        const c = el("article", "card");
        c.append(
          el("span", "pill info", `R${sp.round} · Ed25519 ${sp.signature_prefix || ""} · ${sp.tcp_direct_acks || 0} TCP ACKs`),
          el("strong", "", `${sp.division} (${sp.from_clone})`),
          el("div", "muted", sp.breakthrough || ""),
        );
        spHost.append(c);
      }
    }

    $("#btn-run-league").addEventListener("click", runSporeLeague);

    function renderCompassTable(compass) {
      const tb = $("#compass-tbody");
      if (!tb) return;
      tb.replaceChildren();
      for (const s of (compass.sector_capital_map || [])) {
        const tr = document.createElement("tr");
        const th = document.createElement("th");
        th.setAttribute("scope", "row");
        th.textContent = `#${s.priority_rank} ${s.sector}`;
        const cells = [
          ["Where Capital Leaks", s.capital_destination],
          ["Annual Leak", `$${Number(s.incumbent_spend_leak_usd_yr || 0).toLocaleString()}/yr`],
          ["Edge Score", `${Math.round((s.composite_edge_score || 0) * 100)}%`],
          ["Aureon Wedge", s.aureon_edge],
        ];
        tr.append(th);
        for (const [lbl, val] of cells) {
          const td = document.createElement("td");
          td.setAttribute("data-label", lbl);
          td.textContent = val;
          tr.append(td);
        }
        tb.append(tr);
      }
    }

    async function runCapitalCompass() {
      const rep = await fetchJson("/api/compass/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          business_focus: `${$("#comm-company").value}: ${$("#comm-goal").value}`,
          allow_network: $("#comm-network").checked,
        }),
      });
      const kg = $("#comm-kpis");
      kg.replaceChildren();
      for (const [k, v] of [
        ["Mode", "DATA COMPASS (ORDERS=0)"],
        ["Capital Regime", String(rep.capital_regime || "").replaceAll("_", " ")],
        ["Top Opportunity", rep.top_opportunity_sector || "-"],
        ["Displaceable Spend", `$${Number(rep.total_annual_incumbent_leak_usd || 0).toLocaleString()}/yr`],
        ["Fluid Regime", String(rep.fluid_regime || "").replaceAll("_", " ")],
      ]) {
        const b = el("div", "kpi"); b.append(el("span", "", k), el("strong", "", v)); kg.append(b);
      }
      renderCompassTable(rep);
    }

    async function masterStudioVoice() {
      $("#voice-telemetry-out").textContent = "Synthesizing authentic neural voice & mastering to -14.0 LUFS broadcast target...";
      const res = await fetchJson("/api/voice/produce", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          script_text: $("#voice-script").value,
          profile: $("#voice-profile").value,
          track_name: "studio_live_voice",
        }),
      });
      $("#voice-telemetry-out").textContent = JSON.stringify({
        ok: res.ok, engine: res.engine, voice_id: res.voice_id,
        mastering: res.mastering, prosody: res.prosody,
      }, null, 2);
      if (res.ok && res.artifacts && res.artifacts.master_wav) {
        const ap = $("#comm-audio-player");
        ap.src = `/api/commercial-artifact/studio_live_voice_master.wav?t=${Date.now()}`;
        ap.hidden = false;
      }
    }

    async function runFullCommercialEcosystem() {
      const kg = $("#comm-kpis");
      kg.replaceChildren();
      const loading = el("div", "kpi"); loading.append(el("span", "", "Pipeline"), el("strong", "", "Running Capital Compass -> 12-Clone Spore League -> Voice/Video Studio -> Pitch Deck...")); kg.append(loading);
      const rep = await fetchJson("/api/commercial/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          company_name: $("#comm-company").value,
          offer_goal: $("#comm-goal").value,
          num_clones: 12,
          max_rounds: 8,
          allow_network: $("#comm-network").checked,
          produce_media: true,
        }),
      });
      const cp = rep.capital_compass || {};
      const lg = rep.spore_league_summary || {};
      const prod = rep.production_studio || {};
      const vp = prod.executive_pitch_audio || {};
      const vm = vp.mastering || {};
      const vid = prod.narrated_commercial_video || {};
      $("#b-comm").textContent = `${Math.round((lg.win_internet_probability || 0) * 100)}%`;
      kg.replaceChildren();
      for (const [k, v] of [
        ["Capital Regime", String(cp.capital_regime || "").replaceAll("_", " ")],
        ["12-Clone League", `${String(lg.verdict || "").replaceAll("_", " ")} (${Math.round((lg.win_internet_probability || 0) * 100)}%)`],
        ["P2P Ed25519 Deliveries", `${lg.verified_peer_spore_deliveries || 0} Rx · Chains ${lg.receipt_chains_valid || "12/12"}`],
        ["Voice Studio Master", vm.broadcast_master_pass ? `PASS (${vm.estimated_lufs} LUFS, 0 Clips)` : "READY"],
        ["Commercial Video", vid.audio_muxed ? "H.264 + Mastered Audio MUXED" : "RENDERED"],
      ]) {
        const b = el("div", "kpi"); b.append(el("span", "", k), el("strong", "", v)); kg.append(b);
      }
      renderCompassTable(cp);
      if (vp.ok) {
        const ap = $("#comm-audio-player");
        ap.src = `/api/commercial-artifact/executive_pitch_voice_master.wav?t=${Date.now()}`;
        ap.hidden = false;
        $("#voice-telemetry-out").textContent = JSON.stringify({ engine: vp.engine, voice_id: vp.voice_id, mastering: vm, prosody: vp.prosody }, null, 2);
      }
      if (vid.ok) {
        const vv = $("#comm-video-player");
        vv.src = `/api/commercial-artifact/commercial_pitch_master.mp4?t=${Date.now()}`;
        vv.hidden = false;
        $("#comm-video-out").textContent = JSON.stringify({ audio_muxed: vid.audio_muxed, bytes: vid.bytes, video_mp4: vid.video_mp4 }, null, 2);
      }
      const host = $("#comm-pitch-cards");
      host.replaceChildren();
      const gtm = rep.commercial_go_to_market || {};
      for (const sl of (gtm.pitch_deck_slides || []).slice(0, 6)) {
        const c = el("article", "card");
        c.append(el("span", "pill info", `SLIDE ${sl.slide}`), el("strong", "", sl.title), el("div", "muted", sl.headline), el("div", "mono", sl.proof));
        host.append(c);
      }
      for (const ob of (gtm.sales_objection_battlecards || [])) {
        const c = el("article", "card");
        c.append(el("span", "pill", "SALES CLOSER BATTLECARD"), el("strong", "", `Objection: ${ob.objection}`), el("div", "muted", ob.counter));
        host.append(c);
      }
    }

    $("#btn-run-compass").addEventListener("click", runCapitalCompass);
    $("#btn-master-voice").addEventListener("click", masterStudioVoice);
    $("#btn-run-commercial").addEventListener("click", runFullCommercialEcosystem);

    async function buildAntiSlopContentCampaign() {
      const kg = $("#cnt-kpis");
      kg.replaceChildren();
      const ld = el("div", "kpi"); ld.append(el("span", "", "Studio Status"), el("strong", "", "Rendering Audio-Synced AI Avatar & 24 FPS Dynamic Frames...")); kg.append(ld);
      const aspects = ($("#cnt-aspects").value || "16:9,9:16").split(",").map((s) => s.trim()).filter(Boolean);
      const rep = await fetchJson("/api/content/campaign", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          brand_name: $("#cnt-brand").value,
          offer_topic: $("#cnt-offer").value,
          persona_key: ($("#cnt-persona") || {}).value || "executive_director",
          aspects,
        }),
      });
      const pkg = rep.sales_copy_package || {};
      const ca = pkg.copy_anti_slop_audit || {};
      const vm = (rep.voice_studio_master || {}).mastering || {};
      const exp0 = (rep.multi_aspect_exports || [])[0] || {};
      const opt = ((exp0.anti_slop_audit || {}).optical_and_motion) || {};
      $("#b-cnt").textContent = `${Math.round(rep.overall_anti_slop_score || 0)}/100`;
      kg.replaceChildren();
      for (const [k, v] of [
        ["Anti-Slop Gate", String(rep.verdict || "DONE").replaceAll("_", " ")],
        ["Craft & Sales Score", `${rep.overall_anti_slop_score || 0} / 100`],
        ["Slop Clichés Found", `${(ca.slop_cliches_detected || []).length} (Proofs: ${ca.concrete_proof_points || 0})`],
        ["Dynamic Motion QA", opt.dynamic_motion_confirmed ? `CONFIRMED (delta ${opt.mean_frame_motion_delta})` : "CHECK"],
        ["Broadcast Audio", vm.broadcast_master_pass ? `PASS (${vm.estimated_lufs} LUFS · 0 Clips)` : "CHECK"],
      ]) {
        const b = el("div", "kpi"); b.append(el("span", "", k), el("strong", "", v)); kg.append(b);
      }
      for (const ex of (rep.multi_aspect_exports || [])) {
        const tag = String(ex.aspect || "").replace(":", "x");
        const vEl = $(`#cnt-vid-${tag}`);
        const iEl = $(`#cnt-img-${tag}`);
        if (vEl && ex.ok) { vEl.src = `/api/content-artifact/campaign_${tag}_latest.mp4?t=${Date.now()}`; vEl.hidden = false; }
        if (iEl && ex.preview_png) { iEl.src = `/api/content-artifact/campaign_${tag}_keyframe.png?t=${Date.now()}`; iEl.hidden = false; }
      }
      const host = $("#cnt-hooks-cards");
      host.replaceChildren();
      for (const hk of (pkg.ab_hook_variants || [])) {
        const c = el("article", "card");
        c.append(
          el("span", "pill", `${hk.variant} · Pull ${hk.conversion_pull_score}/100 · 0 Slop`),
          el("strong", "", hk.angle),
          el("div", "muted", hk.hook),
        );
        host.append(c);
      }
      for (const ex of (rep.multi_aspect_exports || [])) {
        const au = ex.anti_slop_audit || {};
        const om = au.optical_and_motion || {};
        const c = el("article", "card");
        c.append(
          el("span", au.passed ? "pill info" : "pill warn", `${ex.aspect} · ${ex.width}x${ex.height} @ ${ex.fps}fps · Score ${au.anti_slop_score || 0}`),
          el("strong", "", ex.aspect_label || ex.aspect),
          el("div", "mono", `Motion delta=${om.mean_frame_motion_delta || 0} · Contrast=${om.max_wcag_contrast_ratio || 0}:1 · OCR=${om.ocr_legible_chars || 0} chars · AudioMuxed=${ex.audio_muxed}`),
        );
        host.append(c);
      }
    }
    $("#btn-build-content").addEventListener("click", buildAntiSlopContentCampaign);

    async function buildFrontierBrandCinema() {
      const kg = $("#cnt-kpis");
      kg.replaceChildren();
      const ld = el("div", "kpi"); ld.append(el("span", "", "6-Stage Cinema"), el("strong", "", "Running Dream Engine -> Market Research -> Dual-Voice + Score Mix -> 4-Act 3D/Data/Mesh Cinema...")); kg.append(ld);
      const aspects = ($("#cnt-aspects").value || "16:9,9:16").split(",").map((s) => s.trim()).filter(Boolean);
      const rep = await fetchJson("/api/content/frontier-cinema", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          brand_name: $("#cnt-brand").value,
          campaign_brief: $("#cnt-offer").value,
          brand_theme: $("#cnt-theme").value,
          aspects,
        }),
      });
      const dna = rep.brand_dna || {};
      const ap = rep.audio_post_production || {};
      const vm = ap.mastering || {};
      const exp0 = (rep.multi_aspect_exports || [])[0] || {};
      const opt = ((exp0.anti_slop_audit || {}).optical_and_motion) || {};
      $("#b-cnt").textContent = `${Math.round(rep.overall_anti_slop_score || 0)}/100`;
      kg.replaceChildren();
      for (const [k, v] of [
        ["Cinema Gate", String(rep.verdict || "DONE").replaceAll("_", " ")],
        ["Anti-Slop Score", `${rep.overall_anti_slop_score || 0} / 100`],
        ["Brand DNA & Tempo", `${dna.name || "Sovereign"} (${dna.bpm || 116} BPM)`],
        ["Audio Mix", `${ap.distinct_voices_count || 2} Voices + Score + Ducking (${vm.estimated_lufs || -14} LUFS · 0 Clips)`],
        ["Optical Motion QA", opt.dynamic_motion_confirmed ? `CONFIRMED (delta ${opt.mean_frame_motion_delta} · ${opt.max_wcag_contrast_ratio}:1)` : "CHECK"],
      ]) {
        const b = el("div", "kpi"); b.append(el("span", "", k), el("strong", "", v)); kg.append(b);
      }
      const ma = $("#cnt-master-audio");
      if (ma && ap.ok) { ma.src = `/api/frontier-artifact/frontier_cinema_master.wav?t=${Date.now()}`; ma.hidden = false; }
      const stHost = $("#cnt-stages-cards");
      if (stHost) {
        stHost.replaceChildren();
        for (const st of (rep.staged_pipeline_log || [])) {
          const c = el("article", "card");
          c.append(
            el("span", st.ok ? "pill" : "pill warn", `STAGE ${st.stage} · ${st.elapsed_ms || 0}ms`),
            el("strong", "", st.name || ""),
            el("div", "mono", JSON.stringify(st).slice(0, 175)),
          );
          stHost.append(c);
        }
      }
      const fsHost = $("#cnt-filmstrip");
      if (fsHost) fsHost.replaceChildren();
      for (const ex of (rep.multi_aspect_exports || [])) {
        const tag = String(ex.aspect || "").replace(":", "x");
        const vEl = $(`#cnt-vid-${tag}`);
        if (vEl && ex.ok) { vEl.src = `/api/frontier-artifact/frontier_cinema_${tag}.mp4?t=${Date.now()}`; vEl.hidden = false; }
        if (ex.aspect === "16:9" && fsHost) {
          for (let i = 1; i <= 4; i++) {
            const c = el("article", "card");
            const im = document.createElement("img");
            im.className = "preview-img";
            im.alt = `Frontier Cinema 16:9 Act ${i}`;
            im.src = `/api/frontier-artifact/frontier_16x9_act${i}.png?t=${Date.now()}`;
            c.append(el("span", "pill info", `ACT ${i} · 16:9 FRONTIER KEYFRAME`), im);
            fsHost.append(c);
          }
        }
      }
      const host = $("#cnt-hooks-cards");
      host.replaceChildren();
      for (const act of ((rep.sales_copy_package || {}).acts || [])) {
        const c = el("article", "card");
        c.append(
          el("span", "pill", `ACT ${act.act} · ${act.speaker_role} · ${act.scene_type}`),
          el("strong", "", act.headline || ""),
          el("div", "muted", act.spoken_line || ""),
        );
        host.append(c);
      }
      for (const ex of (rep.multi_aspect_exports || [])) {
        const au = ex.anti_slop_audit || {};
        const om = au.optical_and_motion || {};
        const c = el("article", "card");
        c.append(
          el("span", au.passed ? "pill info" : "pill warn", `${ex.aspect} · ${ex.width}x${ex.height}@${ex.fps}fps · Score ${au.anti_slop_score || 0}`),
          el("strong", "", ex.aspect_label || ex.aspect),
          el("div", "mono", `Motion=${om.mean_frame_motion_delta || 0} · Contrast=${om.max_wcag_contrast_ratio || 0}:1 · OCR=${om.ocr_legible_chars || 0} chars · AudioMuxed=${ex.audio_muxed}`),
        );
        host.append(c);
      }
    }
    $("#btn-build-frontier").addEventListener("click", buildFrontierBrandCinema);

    async function buildUnifiedAgencyFilm() {
      const kg = $("#cnt-kpis");
      kg.replaceChildren();
      const ld = el("div", "kpi"); ld.append(el("span", "", "8-Stage Unified Agency"), el("strong", "", "Running Dream Engine -> Market Research -> 8-Act Script Writer -> Animation Designer -> 3-Voice Mix + SRT/VTT -> SEO + Thumbnail -> 8-Scene Cinema...")); kg.append(ld);
      const aspects = ($("#cnt-aspects").value || "16:9,9:16").split(",").map((s) => s.trim()).filter(Boolean);
      const rep = await fetchJson("/api/content/unified-agency", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          brand_name: $("#cnt-brand").value,
          campaign_brief: $("#cnt-offer").value,
          format_preset: ($("#cnt-format") || {}).value || "flagship_8_act",
          brand_theme: $("#cnt-theme").value,
          aspects,
        }),
      });
      const dna = rep.brand_dna || {};
      const ap = rep.audio_post_production || {};
      const vm = ap.mastering || {};
      const seo = rep.seo_and_distribution || {};
      const scr = rep.screenplay_package || {};
      const exp0 = (rep.multi_aspect_exports || [])[0] || {};
      const opt = ((exp0.anti_slop_audit || {}).optical_and_motion) || {};
      $("#b-cnt").textContent = `${Math.round(rep.overall_anti_slop_score || 0)}/100`;
      kg.replaceChildren();
      const sz = rep.human_sizzle_audit || {};
      const adv = rep.self_advancement_delta || {};
      for (const [k, v] of [
        ["Agency Master Gate", String(rep.verdict || "DONE").replaceAll("_", " ")],
        ["Human Sizzle vs Sausage", `${adv.baseline_sausage_score || 0} -> ${sz.human_sizzle_score || 100}/100 (0 Robotic Jargon)`],
        ["Length & Acts", `${vm.duration_sec || 0}s · ${scr.acts_count || 8} Distinct Acts (${ap.distinct_voices_count || 3} Voices)`],
        ["SEO & CTR Pack", `Score ${seo.seo_readiness_score || 0}/100 · SRT/VTT + JSON-LD + Thumbnail`],
        ["Broadcast Audio", `${vm.estimated_lufs || -14} LUFS · 0 Clips · -11dB Ducking`],
        ["Optical Motion QA", opt.dynamic_motion_confirmed ? `CONFIRMED (delta ${opt.mean_frame_motion_delta} · ${opt.max_wcag_contrast_ratio}:1)` : "CHECK"],
      ]) {
        const b = el("div", "kpi"); b.append(el("span", "", k), el("strong", "", v)); kg.append(b);
      }
      const ma = $("#cnt-master-audio");
      if (ma && ap.ok) { ma.src = `/api/agency-artifact/frontier_cinema_master.wav?t=${Date.now()}`; ma.hidden = false; }
      const thImg = $("#cnt-thumb-img");
      if (thImg && seo.high_ctr_thumbnail && seo.high_ctr_thumbnail.ok) {
        thImg.src = `/api/agency-artifact/agency_high_ctr_thumbnail.png?t=${Date.now()}`;
        thImg.hidden = false;
      }
      const subLinks = $("#cnt-sub-links");
      if (subLinks) {
        subLinks.replaceChildren();
        for (const [lbl, path] of [
          ["Download .SRT Captions", "/api/agency-artifact/agency_flagship_captions.srt"],
          ["Download .VTT Captions", "/api/agency-artifact/agency_flagship_captions.vtt"],
          ["SEO & JSON-LD Pack", "/api/agency-artifact/seo_distribution_pack.json"],
          ["Animation Blueprint", "/api/agency-artifact/animation_design_blueprint.json"],
        ]) {
          const a = document.createElement("a");
          a.className = "btn";
          a.href = path;
          a.target = "_blank";
          a.textContent = lbl;
          subLinks.append(a);
        }
      }
      if ($("#cnt-seo-out")) {
        $("#cnt-seo-out").textContent = JSON.stringify({
          best_title: seo.best_title,
          primary_keywords: (seo.keywords || {}).primary,
          comparison_keywords: (seo.keywords || {}).comparison,
          youtube_chapters: seo.youtube_chapters,
          hashtags: seo.hashtags_and_tags,
        }, null, 2);
      }
      const stHost = $("#cnt-stages-cards");
      if (stHost) {
        stHost.replaceChildren();
        for (const st of (rep.staged_pipeline_log || [])) {
          const c = el("article", "card");
          c.append(el("span", st.ok ? "pill" : "pill warn", `STAGE ${st.stage} · ${st.elapsed_ms || 0}ms`), el("strong", "", st.name || ""), el("div", "mono", JSON.stringify(st).slice(0, 170)));
          stHost.append(c);
        }
      }
      const fsHost = $("#cnt-filmstrip");
      if (fsHost) fsHost.replaceChildren();
      for (const ex of (rep.multi_aspect_exports || [])) {
        const tag = String(ex.aspect || "").replace(":", "x");
        const vEl = $(`#cnt-vid-${tag}`);
        if (vEl && ex.ok) { vEl.src = `/api/agency-artifact/agency_flagship_${tag}.mp4?t=${Date.now()}`; vEl.hidden = false; }
        if (ex.aspect === "16:9" && fsHost) {
          const nActs = (scr.acts || []).length || 8;
          for (let i = 1; i <= nActs; i++) {
            const c = el("article", "card");
            const im = document.createElement("img");
            im.className = "preview-img";
            im.alt = `Unified Agency 16:9 Act ${i}`;
            im.src = `/api/agency-artifact/agency_16x9_act${i}.png?t=${Date.now()}`;
            c.append(el("span", "pill info", `ACT ${i} · ${((scr.acts || [])[i - 1] || {}).scene_type || "SCENE"}`), im);
            fsHost.append(c);
          }
        }
      }
      const host = $("#cnt-hooks-cards");
      host.replaceChildren();
      for (const act of (scr.acts || [])) {
        const c = el("article", "card");
        c.append(
          el("span", "pill", `ACT ${act.act} · ${act.speaker_role} · ${act.scene_type} · ${act.transition || "dissolve"}`),
          el("strong", "", act.headline || ""),
          el("div", "muted", act.spoken_line || ""),
        );
        host.append(c);
      }
    }
    $("#btn-build-agency").addEventListener("click", buildUnifiedAgencyFilm);

    // Startup hydration
    (async function boot() {
      const st = await fetchJson("/api/health");
      const o = st.ocr_capabilities || {};
      const c = st.camera_capabilities || {};
      $("#cap-summary").textContent = `OCR: ${o.neural_ocr_ready ? "RapidOCR READY" : "off"} | CV: ${o.opencv_version || "off"} | FFmpeg: ${c.ffmpeg_video_studio_ready ? "READY" : "off"}`;
      await runArenaDuel();
      await loadVideoLessonsVault();
    })();
  </script>
</body>
</html>
'''


def create_creative_arena_server(
    host: str = "127.0.0.1",
    port: int = 0,
    output_dir: str | Path | None = None,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer for Aureon's Creative Research, OCR, Camera, Video & Mirror Arena Studio."""
    out_root = Path(output_dir) if output_dir is not None else DEFAULT_STUDIO_OUT
    out_root.mkdir(parents=True, exist_ok=True)

    class StudioHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, payload: Dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> Dict[str, Any]:
            n = int(self.headers.get("Content-Length", "0") or "0")
            if n <= 0 or n > 12_000_000:
                return {}
            parsed = json.loads(self.rfile.read(n).decode("utf-8", errors="replace"))
            return parsed if isinstance(parsed, dict) else {}

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path in ("", "/"):
                raw = STUDIO_HTML.encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            if path == "/favicon.ico":
                self.send_response(HTTPStatus.NO_CONTENT)
                self.end_headers()
                return
            if path == "/api/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "app": "aureon_creative_research_and_mirror_arena_studio",
                        "ocr_capabilities": OCRAndVisualRecognizer.capabilities(),
                        "camera_capabilities": CameraAndVideoStudioEngine.probe_camera_suite(max_indices=1),
                        "orders": 0,
                        "observation_only": True,
                    },
                )
                return
            if path == "/api/camera/probe":
                self._send_json(HTTPStatus.OK, CameraAndVideoStudioEngine.probe_camera_suite(max_indices=3))
                return
            if path == "/api/borg/overview":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "ok": True,
                        "market_vault": BorgReplicatorEngine.recall_market_references("", limit=8),
                        "arena_playbooks": BorgReplicatorEngine.recall_arena_playbooks("", limit=8),
                        "video_lessons": BorgReplicatorEngine.recall_video_lessons("", limit=8),
                        "spore_league": BorgReplicatorEngine.recall_spore_league_playbooks("", limit=8),
                    },
                )
                return
            if path == "/api/borg/video-lessons":
                self._send_json(HTTPStatus.OK, BorgReplicatorEngine.recall_video_lessons("", limit=12))
                return
            if path == "/api/borg/spore-league":
                self._send_json(HTTPStatus.OK, BorgReplicatorEngine.recall_spore_league_playbooks("", limit=12))
                return
            if path == "/api/borg/compass":
                self._send_json(HTTPStatus.OK, BorgReplicatorEngine.recall_capital_compass("", limit=12))
                return
            if path == "/api/borg/content-campaigns":
                self._send_json(HTTPStatus.OK, BorgReplicatorEngine.recall_content_campaigns("", limit=12))
                return
            if path.startswith("/api/agency-artifact/"):
                from aureon.intelligence.unified_agency_production_suite import DEFAULT_AGENCY_STUDIO_OUT

                fname = Path(path.split("/api/agency-artifact/", 1)[1]).name
                target = (DEFAULT_AGENCY_STUDIO_OUT / fname).resolve()
                if not str(target).startswith(str(DEFAULT_AGENCY_STUDIO_OUT.resolve())) or not target.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                mime = {
                    ".mp4": "video/mp4",
                    ".png": "image/png",
                    ".wav": "audio/wav",
                    ".mp3": "audio/mpeg",
                    ".srt": "text/plain; charset=utf-8",
                    ".vtt": "text/vtt; charset=utf-8",
                    ".json": "application/json; charset=utf-8",
                }.get(target.suffix.lower(), "application/octet-stream")
                raw = target.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            if path.startswith("/api/frontier-artifact/"):
                from aureon.intelligence.frontier_brand_cinema_studio import DEFAULT_FRONTIER_CINEMA_OUT

                fname = Path(path.split("/api/frontier-artifact/", 1)[1]).name
                target = (DEFAULT_FRONTIER_CINEMA_OUT / fname).resolve()
                if not str(target).startswith(str(DEFAULT_FRONTIER_CINEMA_OUT.resolve())) or not target.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                mime = {
                    ".mp4": "video/mp4",
                    ".png": "image/png",
                    ".wav": "audio/wav",
                    ".mp3": "audio/mpeg",
                    ".json": "application/json; charset=utf-8",
                }.get(target.suffix.lower(), "application/octet-stream")
                raw = target.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            if path.startswith("/api/content-artifact/"):
                from aureon.intelligence.anti_slop_content_studio import DEFAULT_CONTENT_STUDIO_OUT

                fname = Path(path.split("/api/content-artifact/", 1)[1]).name
                target = (DEFAULT_CONTENT_STUDIO_OUT / fname).resolve()
                if not str(target).startswith(str(DEFAULT_CONTENT_STUDIO_OUT.resolve())) or not target.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                mime = {
                    ".mp4": "video/mp4",
                    ".png": "image/png",
                    ".wav": "audio/wav",
                    ".mp3": "audio/mpeg",
                    ".json": "application/json; charset=utf-8",
                }.get(target.suffix.lower(), "application/octet-stream")
                raw = target.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            if path.startswith("/api/commercial-artifact/"):
                from aureon.intelligence.capital_compass_and_voice_studio import DEFAULT_COMMERCIAL_OUT

                fname = Path(path.split("/api/commercial-artifact/", 1)[1]).name
                target = (DEFAULT_COMMERCIAL_OUT / fname).resolve()
                if not str(target).startswith(str(DEFAULT_COMMERCIAL_OUT.resolve())) or not target.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                mime = {
                    ".wav": "audio/wav",
                    ".mp3": "audio/mpeg",
                    ".mp4": "video/mp4",
                    ".png": "image/png",
                    ".svg": "image/svg+xml",
                    ".md": "text/markdown; charset=utf-8",
                    ".json": "application/json; charset=utf-8",
                }.get(target.suffix.lower(), "application/octet-stream")
                raw = target.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            if path.startswith("/api/artifact/"):
                fname = Path(path.split("/api/artifact/", 1)[1]).name
                target = (out_root / fname).resolve()
                if not str(target).startswith(str(out_root.resolve())) or not target.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                mime = {
                    ".png": "image/png",
                    ".svg": "image/svg+xml",
                    ".mp4": "video/mp4",
                    ".wav": "audio/wav",
                    ".mp3": "audio/mpeg",
                    ".json": "application/json; charset=utf-8",
                }.get(target.suffix.lower(), "application/octet-stream")
                raw = target.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "unknown_route"})

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            try:
                body = self._read_json()
                if path == "/api/arena/duel":
                    rep = run_hnc_mirror_clone_arena(
                        str(body.get("prompt") or "Enterprise Creative & SaaS System"),
                        domain=str(body.get("domain") or "auto"),
                        allow_network=bool(body.get("allow_network", False)),
                        max_rounds=int(body.get("max_rounds") or 6),
                        assimilate_to_borg=True,
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/research/run":
                    rep = run_deep_content_and_competitor_research_station(
                        str(body.get("prompt") or "Creative OCR Camera Video Studio"),
                        domain=str(body.get("domain") or "auto"),
                        allow_network=bool(body.get("allow_network", False)),
                        assimilate_to_borg=True,
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/ocr/analyze":
                    b64 = str(body.get("image_b64") or "")
                    if not b64:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "image_b64 is required"})
                        return
                    img_bytes = base64.b64decode(b64)
                    self._send_json(HTTPStatus.OK, OCRAndVisualRecognizer.analyze_image(img_bytes, run_ocr=True))
                    return
                if path == "/api/artwork/generate":
                    res = CameraAndVideoStudioEngine.generate_brand_artwork_pack(
                        str(body.get("brand_name") or "Aureon Zorza Technologies"),
                        out_root,
                        tagline=str(body.get("tagline") or "Sovereign Local AI & Creative Studio"),
                    )
                    self._send_json(HTTPStatus.OK, res)
                    return
                if path == "/api/video/render":
                    scenes = body.get("scenes") if isinstance(body.get("scenes"), list) else []
                    res = CameraAndVideoStudioEngine.render_storyboard_video(
                        scenes,
                        out_root / "studio_preview.mp4",
                        width=1280,
                        height=720,
                        fps=12,
                        verify_with_ocr=True,
                    )
                    self._send_json(HTTPStatus.OK, res)
                    return
                if path == "/api/video/learn":
                    from aureon.intelligence.video_to_text_self_learner import (
                        ingest_video_and_learn_on_the_fly,
                    )

                    rep = ingest_video_and_learn_on_the_fly(
                        str(body.get("video_path") or ""),
                        focus_goal=str(body.get("focus_goal") or ""),
                        max_duration_sec=float(body["max_duration_sec"]) if body.get("max_duration_sec") is not None else 60.0,
                        max_keyframes=int(body.get("max_keyframes") or 6),
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/video/feed-folder":
                    from aureon.intelligence.video_to_text_self_learner import feed_videos_directory_to_learn

                    rep = feed_videos_directory_to_learn(
                        str(body.get("folder_path") or ""),
                        focus_goal=str(body.get("focus_goal") or ""),
                        recursive=bool(body.get("recursive", False)),
                        limit=int(body.get("limit") or 5),
                        max_duration_sec=float(body["max_duration_sec"]) if body.get("max_duration_sec") is not None else 45.0,
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/league/run":
                    from aureon.intelligence.nine_clone_spore_league import (
                        run_nine_clone_spore_p2p_league,
                    )

                    rep = run_nine_clone_spore_p2p_league(
                        str(body.get("company_goal") or "Aureon Zorza Technologies — Sovereign Fortune-500 AI Business OS"),
                        num_clones=int(body.get("num_clones") or 9),
                        max_rounds=int(body.get("max_rounds") or 8),
                        allow_network=bool(body.get("allow_network", False)),
                        assimilate_to_borg=True,
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/compass/run":
                    from aureon.intelligence.capital_compass_and_voice_studio import (
                        run_follow_the_money_capital_compass,
                    )

                    rep = run_follow_the_money_capital_compass(
                        str(body.get("business_focus") or "Aureon Zorza Technologies — Sovereign AI, Business OS & Voice Studio"),
                        allow_network=bool(body.get("allow_network", False)),
                        assimilate_to_borg=True,
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/voice/produce":
                    from aureon.intelligence.capital_compass_and_voice_studio import (
                        DEFAULT_COMMERCIAL_OUT,
                        AureonVoiceAndProductionStudio,
                    )

                    rep = AureonVoiceAndProductionStudio.produce_studio_voice_track(
                        str(body.get("script_text") or "Aureon Zorza Authentic Broadcast Voice Studio ready."),
                        DEFAULT_COMMERCIAL_OUT,
                        track_name=str(body.get("track_name") or "studio_live_voice"),
                        profile=str(body.get("profile") or "executive_pitch"),
                        verify_intelligibility=bool(body.get("verify_intelligibility", False)),
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/commercial/run":
                    from aureon.intelligence.capital_compass_and_voice_studio import (
                        run_unified_commercial_ecosystem,
                    )

                    rep = run_unified_commercial_ecosystem(
                        company_name=str(body.get("company_name") or "Aureon Zorza Technologies"),
                        offer_goal=str(body.get("offer_goal") or "Sovereign Fortune-500 Business OS & Authentic Voice/Video Studio"),
                        num_clones=int(body.get("num_clones") or 12),
                        max_rounds=int(body.get("max_rounds") or 8),
                        allow_network=bool(body.get("allow_network", False)),
                        produce_media=bool(body.get("produce_media", True)),
                        assimilate_to_borg=True,
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/content/unified-agency":
                    from aureon.intelligence.unified_agency_production_suite import run_unified_agency_production_suite

                    rep = run_unified_agency_production_suite(
                        brand_name=str(body.get("brand_name") or "Aureon Zorza Technologies"),
                        campaign_brief=str(body.get("campaign_brief") or "Full sovereign Fortune-500 AI Business OS & broadcast voice/cinema studio"),
                        format_preset=str(body.get("format_preset") or "flagship_8_act"),
                        brand_theme=str(body.get("brand_theme") or "auto"),
                        aspects=tuple(body.get("aspects") or ("16:9", "9:16")),
                        fps=int(body.get("fps") or 24),
                        allow_network=bool(body.get("allow_network", False)),
                        assimilate_to_borg=True,
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/content/frontier-cinema":
                    from aureon.intelligence.frontier_brand_cinema_studio import run_staged_frontier_brand_cinema

                    rep = run_staged_frontier_brand_cinema(
                        brand_name=str(body.get("brand_name") or "Aureon Zorza Technologies"),
                        campaign_brief=str(body.get("campaign_brief") or "Outperform bloated cloud AI, SaaS & media incumbents locally"),
                        brand_theme=str(body.get("brand_theme") or "auto"),
                        aspects=tuple(body.get("aspects") or ("16:9", "9:16")),
                        fps=int(body.get("fps") or 24),
                        allow_network=bool(body.get("allow_network", False)),
                        assimilate_to_borg=True,
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/content/campaign":
                    from aureon.intelligence.anti_slop_content_studio import create_anti_slop_content_campaign

                    rep = create_anti_slop_content_campaign(
                        brand_name=str(body.get("brand_name") or "Aureon Zorza Technologies"),
                        offer_topic=str(body.get("offer_topic") or "Replace $48,000/yr cloud SaaS rent with sovereign Aureon-OS"),
                        persona_key=str(body.get("persona_key") or "executive_director"),
                        aspects=tuple(body.get("aspects") or ("16:9", "9:16")),
                        sales_framework=str(body.get("sales_framework") or "proof_first_b2b"),
                        allow_network=bool(body.get("allow_network", False)),
                        assimilate_to_borg=True,
                    )
                    self._send_json(HTTPStatus.OK, rep)
                    return
                if path == "/api/content/audit-copy":
                    from aureon.intelligence.anti_slop_content_studio import AntiSlopQualityGate

                    self._send_json(
                        HTTPStatus.OK,
                        AntiSlopQualityGate.audit_copy(
                            str(body.get("script_text") or ""),
                            cta_text=str(body.get("cta_text") or ""),
                        ),
                    )
                    return
                self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "unknown_route"})
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})

    srv = ThreadingHTTPServer((host, int(port)), StudioHandler)
    srv.daemon_threads = True
    return srv


def main() -> None:
    srv = create_creative_arena_server("127.0.0.1", 0)
    port = int(srv.server_address[1])
    url = f"http://127.0.0.1:{port}/"
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    for _ in range(25):
        try:
            with urllib.request.urlopen(f"{url}api/health", timeout=1.0) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.1)
    print(f"Aureon Creative Research, OCR/Camera/Video & HNC Mirror Arena Studio live at {url}", flush=True)
    if os.environ.get("AUREON_DISABLE_WINDOW_SPAWN") != "1":
        browser = shutil.which("msedge") or shutil.which("chrome")
        if browser:
            subprocess.Popen([browser, f"--app={url}", "--window-size=1320,820"], close_fds=True)
        else:
            webbrowser.open(url)
    try:
        th.join()
    except KeyboardInterrupt:
        pass
    finally:
        srv.shutdown()
        srv.server_close()


__all__ = ["create_creative_arena_server", "main"]

if __name__ == "__main__":
    main()
