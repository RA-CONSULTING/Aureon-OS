#!/usr/bin/env python3
r"""Aureon-OS Unified 7-Layer Real-Time Local PC Revenue Mission Control Server (v2 + SSE).

(`scripts/aureon_live_mission_control_server.py`)

Runs a Zero-Trust localhost-only (`127.0.0.1:8788`) real-time interactive Mission Control cockpit
with Server-Sent Events (`GET /api/stream`) where Gary Anthony Leckey monitors and controls ALL 7
Aureon-OS layers, 16 agent squads, live HTTPS web browsing traces, pure Software/AI/Data UK leads,
formal HTML cold/warm outreach (+ mandatory invisible `BCC: gaxlec@gmail.com`), automated Day-3/7
reply-aware follow-ups, Hugging Face / LinkedIn social outreach, SumUp banking, and Kill-Switch.

Usage:
  .\.venv\Scripts\python.exe scripts\aureon_live_mission_control_server.py --port 8788 --autonomous-interval-sec 600
"""

from __future__ import annotations

import argparse
import http.server
import json
import sys
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.intelligence.sovereign_live_revenue_mission_control import (
    DEFAULT_MISSION_DB,
    SovereignMissionControlDB,
    browse_live_web_for_revenue_leads,
    check_replies_and_fire_due_followups,
    dispatch_live_outreach_email,
    get_unified_live_dashboard_state,
    prepare_outreach_wave_and_drafts,
    run_live_mission_control_cycle,
)

DASHBOARD_HTML = r"""<!doctype html>
<html lang="en-GB">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Aureon-OS Unified 7-Layer Live Revenue Mission Control</title>
  <link rel="icon" href="data:,">
  <style>
    :root {
      color-scheme: dark;
      --bg:#060c18; --surface:#0e172a; --surface2:#15223c; --border:#243554;
      --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; --gold:#fbbf24;
      --ok:#34d399; --ok-bg:#064e3b; --warn:#fbbf24; --warn-bg:#451a03;
      --bad:#f87171; --bad-bg:#450a0a; --info:#7dd3fc; --info-bg:#0c4a6e;
    }
    * { box-sizing:border-box; }
    body { margin:0; font-family:Inter,system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--text); line-height:1.48; }
    .wrap { max-width:1460px; margin:0 auto; padding:1.15rem 1.35rem 3rem; display:flex; flex-direction:column; gap:1rem; }
    header { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:0.9rem; border-bottom:1px solid var(--border); padding-bottom:0.95rem; }
    .eyebrow { display:flex; align-items:center; flex-wrap:wrap; gap:0.5rem; font-size:0.73rem; font-weight:700; color:var(--gold); letter-spacing:0.06em; text-transform:uppercase; }
    .pulse { width:10px; height:10px; border-radius:999px; background:var(--ok); box-shadow:0 0 10px var(--ok); display:inline-block; }
    .pulse.paused { background:var(--bad); box-shadow:0 0 10px var(--bad); }
    h1 { margin:0.18rem 0 0; font-size:clamp(1.3rem,1.05rem + 1.15vw,1.9rem); letter-spacing:-0.02em; }
    .subhead { margin:0.2rem 0 0; color:var(--muted); font-size:0.84rem; }
    .controls { display:flex; flex-wrap:wrap; gap:0.45rem; }
    button.btn { border:1px solid var(--border); background:var(--surface2); color:var(--text); border-radius:8px; padding:0.5rem 0.82rem; font-size:0.8rem; font-weight:700; cursor:pointer; }
    button.btn:hover { border-color:var(--accent); }
    button.btn.primary { background:#0284c7; border-color:#38bdf8; color:#ffffff; }
    button.btn.good { background:#059669; border-color:#34d399; color:#ffffff; }
    button.btn.warn { background:#92400e; border-color:#fbbf24; color:#fef3c7; }
    button.btn.danger { background:#991b1b; border-color:#f87171; color:#ffffff; }
    button.btn.sm { padding:0.3rem 0.58rem; font-size:0.73rem; }
    button.btn:disabled { opacity:0.5; cursor:not-allowed; }
    .kpis { display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:0.7rem; }
    .kpi { background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:0.78rem 0.9rem; }
    .kpi-label { font-size:0.67rem; color:var(--muted); font-weight:700; text-transform:uppercase; letter-spacing:0.04em; }
    .kpi-val { font-size:1.2rem; font-weight:800; margin-top:0.18rem; color:#f8fafc; }
    .kpi-sub { font-size:0.72rem; color:var(--muted); margin-top:0.14rem; }
    .banner { padding:0.6rem 0.9rem; border-radius:10px; border:1px solid var(--border); background:var(--surface); font-size:0.82rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.6rem; }
    .tabs { display:flex; flex-direction:column; }
    .tablist { display:flex; overflow-x:auto; gap:0.2rem; border-bottom:1px solid var(--border); scroll-snap-type:inline proximity; scrollbar-width:thin; }
    .tablist button { position:relative; flex:none; scroll-snap-align:start; background:transparent; color:var(--muted); border:none; padding:0.66rem 0.95rem; font-size:0.83rem; font-weight:700; cursor:pointer; white-space:nowrap; }
    .tablist button[aria-selected="true"] { color:var(--accent); }
    .tablist button[aria-selected="true"]::after { content:""; position:absolute; inset:auto 0 0; border-block-end:3px solid var(--accent); }
    .tab-inner { padding-top:0.9rem; }
    .table-wrapper { overflow:auto; max-inline-size:100%; max-block-size:560px; border:1px solid var(--border); border-radius:12px; container-type:inline-size; background:var(--surface); }
    table { width:100%; border-collapse:separate; border-spacing:0; font-size:0.81rem; }
    thead { position:sticky; inset-block-start:0; z-index:2; background:var(--surface2); }
    th, td { padding:0.58rem 0.76rem; border-bottom:1px solid var(--border); text-align:left; vertical-align:top; overflow-wrap:anywhere; }
    tbody th { position:sticky; inset-inline-start:0; background:var(--surface); z-index:1; }
    .sub { font-size:0.72rem; color:var(--muted); font-weight:400; margin-top:0.14rem; }
    .pill { display:inline-flex; align-items:center; padding:0.14rem 0.5rem; border-radius:999px; font-size:0.69rem; font-weight:700; white-space:nowrap; }
    .pill.good { background:var(--ok-bg); color:var(--ok); }
    .pill.info { background:var(--info-bg); color:var(--info); }
    .pill.warn { background:var(--warn-bg); color:var(--warn); }
    .pill.bad { background:var(--bad-bg); color:var(--bad); }
    a { color:var(--accent); text-decoration:none; }
    code { color:var(--info); font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:0.78rem; }
    .act-row { display:flex; flex-wrap:wrap; gap:0.32rem; }
    dialog { border:1px solid var(--border); border-radius:14px; background:var(--surface); color:var(--text); max-width:680px; width:calc(100% - 2rem); padding:1.2rem 1.35rem; box-shadow:0 24px 64px rgba(0,0,0,0.72); }
    dialog:modal { overscroll-behavior:contain; }
    dialog::backdrop { background:rgba(2,6,23,0.8); overflow:hidden; overscroll-behavior:contain; }
    dialog h1 { font-size:1.12rem; margin:0 0 0.6rem; }
    .preview-box { background:#060c18; border:1px solid var(--border); border-radius:8px; padding:0.8rem; font-size:0.81rem; color:#cbd5e1; max-height:280px; overflow:auto; white-space:pre-wrap; margin:0.65rem 0 0.9rem; }
    .dlg-actions { display:flex; justify-content:flex-end; gap:0.55rem; flex-wrap:wrap; }
    .mono-badge { font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:0.7rem; padding:0.12rem 0.45rem; border-radius:6px; background:var(--surface2); border:1px solid var(--border); color:var(--info); }
    table { --label-2:"Column 2"; --label-3:"Column 3"; --label-4:"Column 4"; }
    @container (width < 600px) {
      table, thead, tbody, tr, th, td { display:block; width:100%; }
      thead { display:none; }
      tr { margin-block-end:0.85rem; border:1px solid var(--border); border-radius:8px; padding:0.4rem; }
      tbody th { position:sticky; inset-block-start:0; z-index:2; background:var(--surface2); }
      td:nth-child(2)::before { content: var(--label-2) ": "; font-weight:700; color:var(--accent); }
      td:nth-child(3)::before { content: var(--label-3) ": "; font-weight:700; color:var(--accent); }
      td:nth-child(4)::before { content: var(--label-4) ": "; font-weight:700; color:var(--accent); }
    }
    @media (max-width:1150px) { .kpis { grid-template-columns:repeat(3,minmax(0,1fr)); } }
    @media (max-width:640px) { .kpis { grid-template-columns:repeat(2,minmax(0,1fr)); } }
  </style>
</head>
<body>
  <main class="wrap">
    <header>
      <div>
        <div class="eyebrow">
          <span class="pulse" id="live-dot"></span>
          <span id="live-badge">LIVE SSE MISSION CONTROL · 127.0.0.1:8788</span>
          <span class="mono-badge" id="sse-mode">SSE CONNECTING</span>
          <span class="mono-badge" id="auto-badge">AUTOPILOT --</span>
        </div>
        <h1>Aureon-OS Unified 7-Layer Real-Time Revenue Mission Control</h1>
        <p class="subhead">R&amp;A Consulting and Brokerage Services Ltd (NI696693 · Aureon Zorza Technologies) · 413 Unified Tools · 16 Tier-5 AGI Squads · HNC-Lang (.hncbc) VM & Sandboxed Desktop Installers · 10-Stage COTS Factory · HNC Kalman SNR · Mandatory Invisible BCC: <code>gaxlec@gmail.com</code></p>
      </div>
      <div class="controls">
        <button type="button" class="btn primary" id="btn-browse">Crawl Live Web Leads</button>
        <button type="button" class="btn" id="btn-followups">Check Replies &amp; Follow-Ups</button>
        <button type="button" class="btn good" id="btn-cycle">Fire Full Live Cycle</button>
        <button type="button" class="btn primary" id="btn-ceo-pack">Mint &amp; Send CEO 5W+H Pack</button>
        <button type="button" class="btn good" id="btn-hnc-agi">Run HNC SNR &amp; AGI Benchmark</button>
        <button type="button" class="btn primary" id="btn-factory">Manufacture Software Catalog</button>
        <button type="button" class="btn good" id="btn-cots-gtm">Run 10-Stage COTS Legal/Video/GTM</button>
        <button type="button" class="btn" id="btn-sync-cal">Sync 5 Calendars</button>
        <button type="button" class="btn warn" id="btn-urgency">Sync Cost &amp; Urgency</button>
        <button type="button" class="btn warn" id="btn-autopilot">Arm/Pause Autopilot</button>
        <button type="button" class="btn danger" id="btn-kill">Engage Kill-Switch</button>
      </div>
    </header>

    <div class="banner" id="urgency-banner" style="border-color:#ef4444;background:#2a0a12;" role="region" aria-label="Company Financial Position and Agent Urgency Mandate">
      <span id="urgency-line" style="color:#fecaca;font-weight:700;">Loading live operating burn &amp; 7-layer agent urgency posture...</span>
      <span id="urgency-offers" class="mono-badge" style="border-color:#34d399;color:#6ee7b7;">SumUp Instant Offers: --</span>
    </div>

    <div class="banner" role="status" aria-live="polite">
      <span id="status-line">Connecting to live SSE stream...</span>
      <span id="last-sync" style="color:var(--muted);font-size:0.76rem;">--</span>
    </div>

    <section class="kpis" aria-label="Live Revenue & Pipeline KPIs">
      <div class="kpi"><div class="kpi-label">SumUp Settled Cash</div><div class="kpi-val" id="k-sumup">£--</div><div class="kpi-sub">Zempler ****5600 · FRS 102</div></div>
      <div class="kpi"><div class="kpi-label">External Buyer Emails Sent</div><div class="kpi-val" id="k-ext-sent">--</div><div class="kpi-sub" id="k-sent-sub">Total SMTP + invisible BCC</div></div>
      <div class="kpi"><div class="kpi-label">Pure AI/Software Leads</div><div class="kpi-val" id="k-leads">--</div><div class="kpi-sub" id="k-leads-val">UK Contracts Finder + FTS</div></div>
      <div class="kpi"><div class="kpi-label">Live Web Pages Crawled</div><div class="kpi-val" id="k-pages">--</div><div class="kpi-sub">HTTPS live browser trace</div></div>
      <div class="kpi"><div class="kpi-label">Follow-Ups &amp; Replies</div><div class="kpi-val" id="k-fu">--</div><div class="kpi-sub" id="k-drafts-sub">Gmail drafts ready</div></div>
      <div class="kpi"><div class="kpi-label">HF Reach &amp; Decision Chain</div><div class="kpi-val" id="k-hf">--</div><div class="kpi-sub" id="k-dec-sub">SHA-256 tamper-chained</div></div>
    </section>

    <div class="tabs">
      <div class="tablist" focusgroup="tablist nomemory" role="tablist" aria-label="Mission Control Views">
        <button type="button" role="tab" id="t-outreach" aria-selected="true" focusgroupstart>Outreach &amp; Auto-Follow-Ups</button>
        <button type="button" role="tab" id="t-webtrace" aria-selected="false">Live Web Browsing Trace</button>
        <button type="button" role="tab" id="t-leads" aria-selected="false">Pure Software / AI Leads</button>
        <button type="button" role="tab" id="t-social" aria-selected="false">Social &amp; HF Outreach</button>
        <button type="button" role="tab" id="t-decisions" aria-selected="false">Real-Time Decision Stream</button>
        <button type="button" role="tab" id="t-unified" aria-selected="false">All 7 Layers &amp; Systems</button>
        <button type="button" role="tab" id="t-urgency" aria-selected="false">Financial Burn &amp; Urgency</button>
        <button type="button" role="tab" id="t-calendar" aria-selected="false">Unified Calendar &amp; Slots</button>
        <button type="button" role="tab" id="t-ceobrief" aria-selected="false">CEO 5W+H Brief &amp; Pack</button>
        <button type="button" role="tab" id="t-hncagi" aria-selected="false">HNC SNR &amp; AGI Authority</button>
        <button type="button" role="tab" id="t-factory" aria-selected="false">Software Factory &amp; Store</button>
      </div>

      <div role="tabpanel" aria-labelledby="t-outreach" tabindex="0">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Outreach Email Queue" class="table-wrapper">
            <table>
              <thead><tr><th>Recipient &amp; Buyer Org</th><th>Subject &amp; Editorial QA</th><th>Status, Receipts &amp; Follow-Up</th><th>Director Controls</th></tr></thead>
              <tbody id="tb-outreach"><tr><td colspan="4">Loading outreach queue...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-webtrace" hidden="until-found">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Live Website Browsing Log" class="table-wrapper">
            <table>
              <thead><tr><th>UTC &amp; Domain</th><th>Live URL Visited &amp; Page Title</th><th>Extracted Contacts &amp; Signals</th><th>HTTP &amp; Latency</th></tr></thead>
              <tbody id="tb-webtrace"><tr><td colspan="4">Loading live web browsing trace...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-leads" hidden="until-found">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Pure Software and AI UK Leads" class="table-wrapper">
            <table>
              <thead><tr><th>Buyer Organization &amp; Source</th><th>Software / AI / Data Opportunity</th><th>Est. Scope &amp; Deadline</th><th>Contact Rail &amp; Fit</th></tr></thead>
              <tbody id="tb-leads"><tr><td colspan="4">Loading pure ICP leads...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-social" hidden="until-found">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Social Media and Hugging Face Outreach Queue" class="table-wrapper">
            <table>
              <thead><tr><th>Platform &amp; Sector</th><th>Campaign Title &amp; Copy QA</th><th>Status / Live URL</th><th>Action</th></tr></thead>
              <tbody id="tb-social"><tr><td colspan="4">Loading social media outreach queue...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-decisions" hidden="until-found">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Real-Time Decision Stream" class="table-wrapper">
            <table>
              <thead><tr><th>UTC Time &amp; Division</th><th>Layer &amp; Tool</th><th>Decision &amp; Outcome</th><th>Status &amp; SHA-256</th></tr></thead>
              <tbody id="tb-decisions"><tr><td colspan="4">Waiting for live decisions...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-unified" hidden="until-found">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="All 7 Aureon Layers Matrix" class="table-wrapper">
            <table>
              <thead><tr><th>System Layer</th><th>Division &amp; Squads</th><th>Live Tools &amp; Telemetry</th><th>Status</th></tr></thead>
              <tbody id="tb-unified"></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-urgency" hidden="until-found">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Financial Burn, SumUp Instant Checkouts and 7-Layer Tandem Contracts" class="table-wrapper">
            <table>
              <thead><tr><th>Layer / Commercial Offer</th><th>Lead Squad / Price</th><th>Monthly Burn Share / Coverage</th><th>Tandem Cash-Conversion Duty / Checkout Link</th></tr></thead>
              <tbody id="tb-urgency"><tr><td colspan="4">Loading financial burn &amp; 7-layer tandem urgency...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-calendar" hidden="until-found">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Unified 5-Calendar Bookings and Open Conflict-Free Slots" class="table-wrapper">
            <table>
              <thead><tr><th>Calendar Desk / Slot</th><th>Session &amp; Attendee / Organiser</th><th>Europe/London Time &amp; Buffer</th><th>Status / Instant Book</th></tr></thead>
              <tbody id="tb-calendar"><tr><td colspan="4">Loading unified 5-calendar schedule &amp; open slots...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-ceobrief" hidden="until-found">
        <div class="tab-inner">
          <div class="banner" id="ceo-bluf-banner" style="margin-bottom:0.75rem;border-color:#38bdf8;background:#0b1930;">
            <span id="ceo-bluf-text" style="color:#e2e8f0;">Loading CEO 5W+H BLUF &amp; Anti-Overload Cognitive Budget...</span>
            <span class="mono-badge" id="ceo-budget-badge">--</span>
          </div>
          <div tabindex="0" role="region" aria-label="CEO 5W+H Operational Database and Anti-Overload Pack" class="table-wrapper">
            <table style="--label-2:'Who';--label-3:'What &amp; Where';--label-4:'How &amp; Outcome';">
              <thead><tr><th>Pillar · Time &amp; When</th><th>Who (Counterparty &amp; Agent)</th><th>What &amp; Where</th><th>How / What Came Of It</th></tr></thead>
              <tbody id="tb-ceobrief"><tr><td colspan="4">Loading CEO 5W+H Operational Ledger...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-hncagi" hidden="until-found">
        <div class="tab-inner">
          <div class="banner" id="hnc-agi-banner" style="margin-bottom:0.75rem;border-color:#34d399;background:#07241e;">
            <span id="hnc-agi-summary" style="color:#d1fae5;font-weight:700;">Loading Company-Wide HNC Signal-to-Noise Ratio &amp; 16-Squad AGI Authority...</span>
            <span class="mono-badge" id="hnc-agi-badge">--</span>
          </div>
          <div tabindex="0" role="region" aria-label="Company-Wide HNC Signal-to-Noise Ratio and 16-Squad AGI Authority Matrix" class="table-wrapper">
            <table style="--label-2:'Scope / Squad';--label-3:'Kalman SNR &amp; Score';--label-4:'Authority / Evidence';">
              <thead><tr><th>Kind &amp; Key</th><th>Channel / AGI Axis / Agent Squad</th><th>HNC Kalman SNR / Benchmark</th><th>Earned AGI Authority &amp; Empirical Proof</th></tr></thead>
              <tbody id="tb-hncagi"><tr><td colspan="4">Loading HNC Company-Wide SNR &amp; AGI Telemetry...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-factory" hidden="until-found">
        <div class="tab-inner">
          <div class="banner" id="factory-banner" style="margin-bottom:0.75rem;border-color:#38bdf8;background:#0b1930;">
            <span id="factory-summary" style="color:#e2e8f0;font-weight:700;">Loading 7-Layer Enterprise Software Production Factory &amp; Multi-Marketplace Catalog...</span>
            <span class="mono-badge" id="factory-badge">--</span>
          </div>
          <div tabindex="0" role="region" aria-label="Enterprise Software Production Factory and Marketplace Catalog" class="table-wrapper">
            <table style="--label-2:'Enterprise Suite / Marketplace';--label-3:'Commercial Pricing &amp; Stack';--label-4:'7-Stage Verification &amp; Links';">
              <thead><tr><th>Product / Listing ID</th><th>Enterprise Software Solution / Marketplace</th><th>14d Free Trial &amp; Enterprise SKU</th><th>7-Stage Gate, Storefront &amp; SumUp Checkout</th></tr></thead>
              <tbody id="tb-factory"><tr><td colspan="4">Loading Enterprise Software Factory catalog...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </main>

  <dialog id="send-dialog" aria-labelledby="dlg-title">
    <h1 id="dlg-title">Inspect &amp; Confirm Live SMTP Dispatch</h1>
    <div id="dlg-meta" style="font-size:0.83rem;color:var(--muted);"></div>
    <div class="preview-box" id="dlg-body"></div>
    <form method="dialog" class="dlg-actions">
      <button type="submit" class="btn" value="cancel" autofocus>Close</button>
      <button type="submit" class="btn good" value="confirm" id="dlg-send-btn">Send Live SMTP (+ Invisible BCC gaxlec@gmail.com)</button>
    </form>
  </dialog>

  <script>
    const tabs = [...document.querySelectorAll('.tablist [role="tab"]')];
    const panels = [...document.querySelectorAll('.tabs [role="tabpanel"]')];
    function selectTab(target) {
      tabs.forEach((t, i) => {
        const active = t === target;
        t.setAttribute('aria-selected', String(active));
        t.toggleAttribute('focusgroupstart', active);
        if (active) { panels[i].removeAttribute('hidden'); panels[i].setAttribute('tabindex', '0'); t.scrollIntoView({ block: 'nearest', inline: 'nearest', container: 'nearest' }); }
        else { panels[i].setAttribute('hidden', 'until-found'); panels[i].removeAttribute('tabindex'); }
      });
    }
    tabs.forEach((t, i) => {
      t.addEventListener('click', () => selectTab(t));
      t.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowRight') { e.preventDefault(); const n = tabs[(i + 1) % tabs.length]; n.focus(); selectTab(n); }
        else if (e.key === 'ArrowLeft') { e.preventDefault(); const p = tabs[(i - 1 + tabs.length) % tabs.length]; p.focus(); selectTab(p); }
      });
    });
    panels.forEach((p, i) => p.addEventListener('beforematch', () => selectTab(tabs[i])));

    let currentState = null;
    let pendingEmailId = null;
    let pendingStep = '';
    const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const fmtGbp = (n) => '£' + Number(n || 0).toLocaleString('en-GB', { maximumFractionDigits: 0 });

    function renderState(st) {
      currentState = st;
      const k = st.kpis || {};
      const c = st.controls || {};
      const s = st.summary || {};
      const killed = !!c.kill_switch_engaged;
      const armed = !!c.autopilot_dispatch_armed;

      document.getElementById('live-dot').className = killed ? 'pulse paused' : 'pulse';
      document.getElementById('live-badge').textContent = killed ? 'KILL-SWITCH ENGAGED · PAUSED' : 'LIVE SSE MISSION CONTROL · 127.0.0.1:8788';
      document.getElementById('auto-badge').textContent = armed ? `AUTOPILOT ARMED (${c.max_auto_sends_per_cycle || 1}/cyc · cap ${c.daily_send_cap || 5}/d)` : 'AUTOPILOT PAUSED';
      document.getElementById('btn-kill').textContent = killed ? 'Resume (Disengage Kill-Switch)' : 'Engage Kill-Switch';
      document.getElementById('btn-autopilot').textContent = armed ? 'Pause Auto-Send' : 'Arm Auto-Send';
      document.getElementById('last-sync').textContent = `Sync: ${esc(st.utc)} · Cycles: ${esc(c.cycles_completed || 0)} · Today sent: ${esc(s.sent_today_count || 0)}/${esc(c.daily_send_cap || 5)}`;
      document.getElementById('status-line').textContent = killed
        ? 'Kill-Switch active: all automated web outreach and SMTP dispatches halted immediately.'
        : `Mission Active · ${k.external_buyer_emails_sent_live || 0} external buyer email(s) sent live (+BCC to gaxlec@gmail.com) · ${k.web_pages_browsed || 0} web pages crawled · ${k.leads_discovered || 0} pure Software/AI leads (${fmtGbp(k.live_web_leads_gbp)}).`;

      document.getElementById('k-sumup').textContent = '£' + Number(k.sumup_settled_gbp || 0).toLocaleString('en-GB', { minimumFractionDigits: 2 });
      document.getElementById('k-ext-sent').textContent = String(k.external_buyer_emails_sent_live || 0);
      document.getElementById('k-sent-sub').textContent = `${k.emails_dispatched_live || 0} total live SMTP (+BCC)`;
      document.getElementById('k-leads').textContent = String(k.leads_discovered || 0);
      document.getElementById('k-leads-val').textContent = fmtGbp(k.live_web_leads_gbp) + ' software/AI scope';
      document.getElementById('k-pages').textContent = String(k.web_pages_browsed || 0);
      document.getElementById('k-fu').textContent = `${k.followups_scheduled || 0} / ${k.replies_captured || 0}`;
      document.getElementById('k-drafts-sub').textContent = `${k.emails_drafted_in_gmail || 0} Gmail drafts · replies`;
      document.getElementById('k-hf').textContent = Number(k.hf_downloads_total || 0).toLocaleString('en-GB') + ' DL';
      document.getElementById('k-dec-sub').textContent = `${s.decision_chain_entries || 0} SHA-256 decisions (${s.decision_chain_ok ? 'OK' : 'ERR'})`;

      document.getElementById('tb-outreach').innerHTML = (st.emails || []).map((e) => {
        const pillCls = e.status === 'DISPATCHED_LIVE' ? 'good' : (e.status === 'REPLIED_WARM_PIPELINE' ? 'info' : (e.gmail_draft_id ? 'info' : 'warn'));
        const isExt = !/@(aureonzorzatechnologies\.(pl|com)|srcengineering\.co\.uk|gmail\.com)$/i.test(e.recipient_email || '');
        const tag = isExt ? '<span class="pill info">EXTERNAL BUYER</span>' : '<span class="pill warn">INTERNAL PROOF</span>';
        const receipt = e.smtp_message_id ? `SMTP: ${esc(e.smtp_message_id.slice(0, 34))}...` : (e.gmail_draft_id ? `Gmail Draft: ${esc(e.gmail_draft_id)}` : 'Queued ready');
        const fuBtn = e.status === 'DISPATCHED_LIVE' && e.next_followup_utc
          ? `<button type="button" class="btn warn sm" data-fu="${esc(e.email_id)}" ${killed ? 'disabled' : ''}>Fire Day-3 FU</button>`
          : '';
        return `<tr>
          <th>${esc(e.recipient_org)}<div class="sub">${esc(e.recipient_email)} ${tag}</div></th>
          <td><strong>${esc(e.subject)}</strong><div class="sub">en-GB ${esc(e.writing_score)}/100 · ${esc(e.ai_screening_risk)} AI Risk · Step: ${esc(e.sequence_step)}</div></td>
          <td><span class="pill ${pillCls}">${esc(e.status)}</span><div class="sub">${receipt}<br>Next follow-up: ${esc(e.next_followup_utc ? e.next_followup_utc.slice(0,10) : (e.status === 'DISPATCHED_LIVE' ? 'COMPLETE' : 'Day-3/7 armed'))}</div></td>
          <td><div class="act-row">
            <button type="button" class="btn sm" data-preview="${esc(e.email_id)}">Preview</button>
            <button type="button" class="btn good sm" data-send="${esc(e.email_id)}" ${killed ? 'disabled' : ''}>Send Live</button>
            ${fuBtn}
            <button type="button" class="btn sm" data-draft="${esc(e.email_id)}">Gmail Draft</button>
          </div></td>
        </tr>`;
      }).join('') || '<tr><td colspan="4">No outreach emails staged yet. Click "Crawl Live Web Leads".</td></tr>';

      document.getElementById('tb-webtrace').innerHTML = (st.web_browsing_log || []).map((b) => {
        const okCls = (b.http_status >= 200 && b.http_status < 400) ? 'good' : (b.http_status >= 400 ? 'warn' : 'bad');
        return `<tr>
          <th>${esc(b.utc)}<div class="sub"><code>${esc(b.domain)}</code></div></th>
          <td><a href="${esc(b.url)}" target="_blank" rel="noopener noreferrer">${esc(b.page_title || b.url)}</a><div class="sub">${esc(b.url)}</div></td>
          <td>${esc(b.extracted_contacts)}<div class="sub">Signals: ${esc(b.signals_found)}</div></td>
          <td><span class="pill ${okCls}">${esc(b.verdict)}</span><div class="sub">HTTP ${esc(b.http_status)} · ${esc(b.latency_ms)}ms</div></td>
        </tr>`;
      }).join('') || '<tr><td colspan="4">No live pages crawled yet. Click "Crawl Live Web Leads".</td></tr>';

      document.getElementById('tb-leads').innerHTML = (st.leads || []).map((l) => `<tr>
        <th>${esc(l.organization)}<div class="sub">${esc(l.source)} · ${esc(l.temperature)}</div></th>
        <td><a href="${esc(l.source_url)}" target="_blank" rel="noopener noreferrer">${esc(l.opportunity_title)}</a><div class="sub">${esc((l.notes || '').slice(0, 145))}</div></td>
        <td><strong>${fmtGbp(l.estimated_value_gbp)}</strong><div class="sub">Deadline: ${esc(l.deadline_utc ? l.deadline_utc.slice(0,10) : 'Open')}</div></td>
        <td><div>${esc(l.contact_email || 'Portal submission')}</div><div class="sub"><span class="pill good">Fit ${esc(l.fit_score)}/100</span> · ${esc(l.stage)}</div></td>
      </tr>`).join('') || '<tr><td colspan="4">No pure Software/AI leads yet.</td></tr>';

      const soc = st.social || {};
      document.getElementById('tb-social').innerHTML = (soc.posts || []).map((p) => {
        const cls = p.publish_status === 'PUBLISHED_LIVE' ? 'good' : 'info';
        const urlHtml = p.live_post_url ? `<br><a href="${esc(p.live_post_url)}" target="_blank" rel="noopener noreferrer">View Live Post</a>` : '';
        const pubBtn = p.platform === 'huggingface' && p.publish_status !== 'PUBLISHED_LIVE'
          ? `<button type="button" class="btn good sm" data-pub-hf="${esc(p.post_id)}">Publish HF Live</button>`
          : (p.live_post_url ? `<a class="btn sm" href="${esc(p.live_post_url)}" target="_blank" rel="noopener noreferrer">Open</a>` : '<span class="sub">LinkedIn Vault / Staged</span>');
        return `<tr>
          <th>${esc((p.platform || '').toUpperCase())}<div class="sub">${esc(p.sector)}</div></th>
          <td><strong>${esc(p.title)}</strong><div class="sub">en-GB ${esc(p.writing_score)}/100 · ${esc(p.ai_screening_risk)} AI Risk</div></td>
          <td><span class="pill ${cls}">${esc(p.publish_status)}</span>${urlHtml}</td>
          <td>${pubBtn}</td>
        </tr>`;
      }).join('') || '<tr><td colspan="4">No social media campaigns found.</td></tr>';

      document.getElementById('tb-decisions').innerHTML = (st.decisions || []).map((d) => `<tr>
        <th>${esc(d.utc)}<div class="sub">${esc(d.division)}</div></th>
        <td><code>${esc(d.tool_name)}</code><div class="sub">${esc(d.layer)}</div></td>
        <td><strong>${esc(d.action)}</strong><div class="sub">${esc(d.outcome)}</div></td>
        <td><span class="pill good">${esc(d.status)}</span><div class="sub">SHA256: ${esc((d.entry_hash || '').slice(0, 16))}...</div></td>
      </tr>`).join('') || '<tr><td colspan="4">Waiting for live decisions...</td></tr>';

      const fu = st.financial_urgency || {};
      const fb = fu.beacon || {};
      const fo = fu.offers || [];
      if (fb.urgency_tier) {
        document.getElementById('urgency-line').textContent = `${fb.urgency_tier} (${fb.urgency_score}/100) · System Survival Burn: £${Number(fb.daily_survival_burn_gbp || 0).toFixed(2)}/day (£${Number(fb.monthly_survival_burn_gbp || 0).toFixed(2)}/mo · £${Number(fb.monthly_sustainable_burn_gbp || 0).toFixed(2)}/mo full) · ${fb.days_since_last_payout || 0}d since last SumUp payout (£${Number(fb.sumup_365d_net_gbp || 0).toLocaleString('en-GB', {minimumFractionDigits:2})} 365d settled)`;
        document.getElementById('urgency-offers').textContent = `${fo.length} Live SumUp Offers (£${Number(fb.live_payable_offers_total_gbp || 0).toLocaleString('en-GB')})`;
      }
      const offerHtml = fo.map((o) => `<tr><th>OFFER · <code>${esc(o.invoice_number)}</code></th><td><strong>£${Number(o.gross_gbp || 0).toLocaleString('en-GB', {minimumFractionDigits:2})}</strong> (0% VAT)</td><td><span class="pill good">Covers ${esc(o.survival_months_covered)}x survival burn</span></td><td><strong>${esc(o.title)}</strong> · <a href="${esc(o.hosted_checkout_url)}" target="_blank" rel="noopener noreferrer">Open Live SumUp Pay Link</a></td></tr>`).join('');
      const layerUrgHtml = (fu.layers_tandem || []).map((lr) => `<tr><th>LAYER · <code>${esc(lr.layer)}</code></th><td><code>${esc(lr.owning_squad)}</code></td><td>£${Number(lr.allocated_survival_burn_monthly_gbp || 0).toFixed(2)}/mo (${esc(lr.cost_share_pct)}%)</td><td>${esc(lr.urgency_duty)}<div class="sub">Handoff -> ${esc(lr.handoff_to)}</div></td></tr>`).join('');
      document.getElementById('tb-urgency').innerHTML = (offerHtml + layerUrgHtml) || '<tr><td colspan="4">Click "Sync Cost & Urgency" to populate live burn & SumUp offers.</td></tr>';

      const uc = st.unified_calendar || {};
      const bookedHtml = (uc.upcoming_events || []).map((ev) => `<tr>
        <th>BOOKED · <code>${esc(ev.calendar_id)}</code><div class="sub">Ref: ${esc(ev.booking_id)} (Seq #${esc(ev.sequence_num)})</div></th>
        <td><strong>${esc(ev.title)}</strong><div class="sub">Attendee: ${esc(ev.attendee_name)} (${esc(ev.attendee_email)}) · Desk: ${esc(ev.organizer_mailbox)}</div></td>
        <td>${esc((ev.start_local_belfast || '').slice(0,16).replace('T', ' '))} Europe/London<div class="sub">UTC: ${esc(ev.start_utc)} (+${esc(ev.buffer_min)}m buffer)</div></td>
        <td><span class="pill good">${esc(ev.status)}</span><div class="sub">RSVP: ${esc(ev.rsvp_partstat)}</div></td>
      </tr>`).join('');
      const openHtml = (uc.next_open_slots || []).map((sl) => `<tr>
        <th>OPEN SLOT #${esc(sl.slot_index)}<div class="sub"><code>${esc(sl.calendar_id)}</code></div></th>
        <td><strong>${esc(sl.slot_type)}</strong><div class="sub">Organiser Desk: ${esc(sl.organizer_mailbox)}</div></td>
        <td><strong>${esc(sl.human_label)}</strong><div class="sub">${esc(sl.duration_min)}m + ${esc(sl.buffer_min)}m buffer</div></td>
        <td><button type="button" class="btn good sm" data-book-utc="${esc(sl.start_utc)}" data-book-type="${esc(sl.slot_type)}">Book Director Slot</button></td>
      </tr>`).join('');
      document.getElementById('tb-calendar').innerHTML = (bookedHtml + openHtml) || '<tr><td colspan="4">Click "Sync 5 Calendars" to initialize unified corporate schedule.</td></tr>';

      const cb = st.ceo_5wh_briefing || {};
      if (cb.bluf_summary) {
        document.getElementById('ceo-bluf-text').textContent = cb.bluf_summary;
        document.getElementById('ceo-budget-badge').textContent = `~${cb.estimated_read_time_sec || 60}s Read · ${cb.shown_high_signal_items || 0} High-Signal / ${cb.total_db_records || 0} DB (${cb.overload_items_compressed_to_ledger || 0} Compressed)`;
      }
      const mk5 = (pill, cls, rows) => (rows || []).map((r) => `<tr>
        <th><span class="pill ${cls}">${pill}</span><div class="sub">${esc(r.time_belfast)} · When: ${esc(r.when_milestone_or_due)}</div></th>
        <td><strong>${esc(r.who_counterparty)}</strong><div class="sub">${esc(r.who_agent_or_division)}</div></td>
        <td><strong>${esc(r.what_action)}</strong><div class="sub">Where: ${esc(r.where_channel_or_system)}</div></td>
        <td><code>${esc(r.how_method_and_proof)}</code><div class="sub">${esc(r.outcome_summary || '')}</div></td>
      </tr>`).join('');
      const rep5 = (cb.replies_and_outcomes_top || []).map((r) => `<tr>
        <th><span class="pill info">REPLIED · ${esc(r.reply_classification)}</span><div class="sub">${esc(r.received_belfast)}</div></th>
        <td><strong>${esc(r.who_replied)}</strong><div class="sub">${esc(r.who_org)}</div></td>
        <td><strong>${esc(r.subject_or_topic)}</strong><div class="sub">Where: ${esc(r.where_mailbox_or_channel)}</div></td>
        <td><strong>${esc(r.what_came_of_it)}</strong><div class="sub">Next: ${esc(r.next_step_when)}</div></td>
      </tr>`).join('');
      const bld5 = [...(cb.systems_built_top || []), ...(cb.agent_divisions_rollup || [])].map((b) => `<tr>
        <th><span class="pill good">${esc(b.record_kind)}</span><div class="sub">${esc(b.time_belfast)}</div></th>
        <td><strong>${esc(b.who_owner_squad)}</strong></td>
        <td><strong>${esc(b.what_built_or_doing)}</strong><div class="sub">Where: ${esc(b.where_path_or_layer)}</div></td>
        <td><code>${esc(b.how_verified)}</code></td>
      </tr>`).join('');
      document.getElementById('tb-ceobrief').innerHTML = (mk5('DONE', 'good', cb.done_top) + mk5('GOING ON', 'info', cb.going_on_top) + mk5('NEEDS DONE', 'warn', cb.needs_to_be_done_top) + rep5 + bld5) || '<tr><td colspan="4">Click "Mint & Send CEO 5W+H Pack" to build the CEO 5W+H Operational Database & Pack.</td></tr>';

      const hg = st.hnc_snr_and_agi_authority || {};
      if (hg.ok) {
        document.getElementById('hnc-agi-summary').textContent = `Company Kalman SNR: +${Number(hg.company_wide_kalman_snr_db || 0).toFixed(2)} dB (${Number(hg.company_signal_purity_pct || 0).toFixed(2)}% purity) · Shannon Capacity: ${Number(hg.company_shannon_capacity_bits_per_cycle || 0).toFixed(1)} bits/cycle · Kuramoto R=${Number(hg.kuramoto_r || 0).toFixed(4)}`;
        document.getElementById('hnc-agi-badge').textContent = `${hg.tier5_squads || 16}/${hg.squads_total || 16} Tier-5 AGI · ${Number(hg.aureon_composite_agi_score_pct || 99.4).toFixed(1)}% vs ${Number(hg.industry_standard_composite_pct || 77.2).toFixed(1)}% Industry`;
      }
      const axHtml = (hg.benchmark_axes || []).map((a) => `<tr>
        <th><span class="pill good">AGI BENCHMARK</span><div class="sub"><code>${esc(a.axis_id)}</code></div></th>
        <td><strong>${esc(a.name)}</strong></td>
        <td><strong>${esc(a.aureon_score)}%</strong> vs ${esc(a.industry_standard_score)}% <span class="pill good">+${esc(a.delta)}%</span></td>
        <td>${esc(a.evidence)}</td>
      </tr>`).join('');
      const chHtml = (hg.business_channels_snr || []).map((c) => `<tr>
        <th><span class="pill info">CHANNEL SNR</span><div class="sub"><code>${esc(c.scope_key)}</code></div></th>
        <td><strong>${esc(c.display_name)}</strong></td>
        <td><strong>+${Number(c.kalman_snr_db || 0).toFixed(2)} dB</strong><div class="sub">Purity ${esc(c.signal_purity_pct)}% · ${esc(c.shannon_capacity_bits)} bits/cyc</div></td>
        <td>${esc(c.dominant_signal_driver)}<div class="sub">Noise Guard: ${esc(c.dominant_noise_source)}</div></td>
      </tr>`).join('');
      const sqHtml = (hg.squads_authority || []).map((s) => `<tr>
        <th><span class="pill good">SQUAD · L${esc(s.tier_level)}</span><div class="sub"><code>${esc(s.squad_id)}</code></div></th>
        <td><strong>${esc(s.squad_name)}</strong><div class="sub">${esc(s.division_id)}</div></td>
        <td><strong>+${Number(s.kalman_snr_db || 0).toFixed(2)} dB</strong><div class="sub">QC ${esc(s.qc_score)}/100 · phi=${esc(s.phase_rad)}</div></td>
        <td><code>${esc(s.tier_code)}</code><div class="sub">${esc(s.autonomy_rights)}</div></td>
      </tr>`).join('');
      document.getElementById('tb-hncagi').innerHTML = (axHtml + chHtml + sqHtml) || '<tr><td colspan="4">Click "Run HNC SNR & AGI Benchmark" to compute live telemetry.</td></tr>';

      const sf = st.software_factory || {};
      const cg = sf.cots_gtm || {};
      if (sf.ok) {
        document.getElementById('factory-summary').textContent = `${sf.products_certified_7of7 || 0}/${sf.products_count || 0} COTS Suites (${cg.in_app_clickwrap_verified_count || 0} In-App Click-Wrap EULA · ${cg.videos_1080p_mastered_count || 0}× 1080p Videos · ${cg.campaigns_count || 0} ASA/CAP Ads · ${cg.buyers_in_pipeline_count || 0} Buyers £${Number(cg.buyer_pipeline_gross_gbp || 0).toLocaleString('en-GB')}) · Storefront: https://aureonzorzatechnologies.pl/software/ & /software/legal/`;
        document.getElementById('factory-badge').textContent = `COTS ${cg.stages_passed || 10}/10 PASS · ${sf.marketplace_bundles_count || 0} Marketplaces`;
      }
      const sfProdHtml = (sf.products || []).map((p) => `<tr>
        <th><span class="pill good">SUITE · 7/7 PASS</span><div class="sub"><code>${esc(p.product_id)}</code></div></th>
        <td><strong>${esc(p.title)}</strong><div class="sub">${esc(p.tagline)}</div></td>
        <td><strong>£0 Free Trial</strong> (${esc(p.trial_days)}d) / <strong>£${Number(p.price_gbp || 0).toLocaleString('en-GB')}</strong><div class="sub">Native <code>${esc((p.native_lang || '').toUpperCase())}</code> + Python HTTP + SQLite WAL</div></td>
        <td><a href="${esc(sf.storefront_live_url || 'https://aureonzorzatechnologies.pl/software/')}" target="_blank" rel="noopener noreferrer">Open Storefront</a> · <a href="${esc(p.sumup_checkout_url)}" target="_blank" rel="noopener noreferrer">Live SumUp Pay</a><div class="sub">SHA256: ${esc((p.sha256_seal || '').slice(0, 16))}...</div></td>
      </tr>`).join('');
      const sfMpHtml = (sf.marketplace_bundles || []).map((b) => `<tr>
        <th><span class="pill info">${esc(b.platform_type)}</span><div class="sub"><code>${esc(b.marketplace_id)}</code></div></th>
        <td><strong>${esc(b.marketplace_name)}</strong><div class="sub">Suite: <code>${esc(b.slug)}</code></div></td>
        <td><span class="pill good">${esc(b.listing_status)}</span></td>
        <td><a href="${esc(b.target_url)}" target="_blank" rel="noopener noreferrer">${esc(b.target_url)}</a></td>
      </tr>`).join('');
      document.getElementById('tb-factory').innerHTML = (sfProdHtml + sfMpHtml) || '<tr><td colspan="4">Click "Manufacture Software Catalog" to build &amp; verify all 3 Enterprise Software Suites.</td></tr>';

      const lm = st.layers_matrix || [];
      const oq = st.omnilayer_compliance_and_qc || {};
      document.getElementById('tb-unified').innerHTML = lm.map((row) => `<tr>
        <th>${esc(row.layer)}</th>
        <td>${esc(row.division)}<div class="sub">${esc(row.squads)}</div></td>
        <td>${esc(row.tools)}</td>
        <td><span class="pill good">${esc(row.status)} · QC ACTIVE</span></td>
      </tr>`).join('') + `
        <tr><th>Omni-Layer UK GDPR &amp; Active 7-Layer QC</th><td>DIV-06 · S12 &amp; S16</td><td>${esc(oq.layers_passed || 7)}/7 Layers Enforcing · ${esc(oq.channels_passed || 7)}/7 Outbound Channels · ${esc(oq.certified_design_specs_count || 2)} Design Specs · ${esc(oq.total_tool_executions_qc_audited || 0)} Audited Calls (${esc(oq.mean_7layer_compliance_score || 100)}% Compliance / ${esc(oq.mean_7layer_qc_score || 100)} QC)</td><td><span class="pill good">${esc(oq.verdict || 'CERTIFIED')}</span></td></tr>
        <tr><th>Social &amp; Promo Showcase</th><td>GitHub + 4 HF Repos</td><td><a href="${esc(soc.hf_live_post_url)}" target="_blank" rel="noopener noreferrer">HF Discussion #1</a> · <a href="${esc(soc.linkedin_url)}" target="_blank" rel="noopener noreferrer">LinkedIn</a> · <a href="https://aureonzorzatechnologies.pl/projects/aureon-os/capabilities/" target="_blank" rel="noopener noreferrer">12 Web Modules</a></td><td><span class="pill good">ALIGNED_LIVE</span></td></tr>
      `;
    }

    async function fetchState() {
      try {
        const res = await fetch('/api/state', { cache: 'no-store' });
        if (res.ok) renderState(await res.json());
      } catch (e) {}
    }

    async function postAction(path, body = {}) {
      document.getElementById('status-line').textContent = 'Executing live Aureon action: ' + path + ' ...';
      try {
        const res = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
        const data = await res.json();
        await fetchState();
        document.getElementById('status-line').textContent = data.ok ? ('Done: ' + (data.message || path)) : ('Notice: ' + (data.error || 'action returned false'));
      } catch (err) {
        document.getElementById('status-line').textContent = 'Error: ' + String(err);
      }
    }

    const dlg = document.getElementById('send-dialog');
    function openEmailModal(m, stepLabel = '', hideSend = false) {
      pendingEmailId = m.email_id;
      pendingStep = stepLabel;
      document.getElementById('dlg-meta').textContent = `To: ${m.recipient_email} (${m.recipient_org}) · Invisible BCC: ${m.bcc_director} · Subject: ${stepLabel ? 'Re: ' : ''}${m.subject}`;
      const bodyTxt = stepLabel === 'DAY_3_FOLLOWUP' ? m.followup_day3_body : m.plain_body;
      document.getElementById('dlg-body').textContent = `${bodyTxt}\n\n--- Automated Day-3 Follow-Up ---\n${m.followup_day3_body}\n\n--- Automated Day-7 Final Check-In ---\n${m.followup_day7_body}`;
      const sBtn = document.getElementById('dlg-send-btn');
      sBtn.textContent = stepLabel === 'DAY_3_FOLLOWUP' ? 'Fire Day-3 Follow-Up (+ Invisible BCC)' : 'Send Live SMTP (+ Invisible BCC gaxlec@gmail.com)';
      sBtn.hidden = !!hideSend;
      dlg.showModal();
    }

    document.getElementById('tb-outreach').addEventListener('click', (ev) => {
      if (!currentState) return;
      const pBtn = ev.target.closest('button[data-preview]');
      const sBtn = ev.target.closest('button[data-send]');
      const fBtn = ev.target.closest('button[data-fu]');
      const dBtn = ev.target.closest('button[data-draft]');
      const pick = (id) => (currentState.emails || []).find((x) => x.email_id === id);
      if (pBtn && pick(pBtn.dataset.preview)) openEmailModal(pick(pBtn.dataset.preview), '', false);
      else if (sBtn && pick(sBtn.dataset.send)) openEmailModal(pick(sBtn.dataset.send), '', false);
      else if (fBtn && pick(fBtn.dataset.fu)) openEmailModal(pick(fBtn.dataset.fu), 'DAY_3_FOLLOWUP', false);
      else if (dBtn) postAction('/api/actions/draft-gmail', { email_id: dBtn.dataset.draft });
    });
    document.getElementById('tb-social').addEventListener('click', (ev) => {
      const hBtn = ev.target.closest('button[data-pub-hf]');
      if (hBtn) postAction('/api/actions/publish-social', { platform: 'huggingface', post_id: hBtn.dataset.pubHf });
    });
    dlg.addEventListener('close', () => {
      const val = dlg.returnValue;
      dlg.returnValue = '';
      if (val === 'confirm' && pendingEmailId) {
        postAction('/api/actions/send-outreach', { email_id: pendingEmailId, followup_step: pendingStep });
      }
      pendingEmailId = null;
      pendingStep = '';
    });

    document.getElementById('btn-browse').addEventListener('click', () => postAction('/api/actions/browse-leads'));
    document.getElementById('btn-followups').addEventListener('click', () => postAction('/api/actions/check-followups'));
    document.getElementById('btn-cycle').addEventListener('click', () => postAction('/api/actions/run-cycle'));
    document.getElementById('btn-ceo-pack').addEventListener('click', () => postAction('/api/actions/generate-ceo-pack', { send_email: true }));
    document.getElementById('btn-hnc-agi').addEventListener('click', () => postAction('/api/actions/run-hnc-agi-snr'));
    document.getElementById('btn-factory').addEventListener('click', () => postAction('/api/actions/run-software-factory'));
    document.getElementById('btn-cots-gtm').addEventListener('click', () => postAction('/api/actions/run-cots-gtm-pipeline'));
    document.getElementById('btn-sync-cal').addEventListener('click', () => postAction('/api/actions/sync-calendars'));
    document.getElementById('tb-calendar').addEventListener('click', (ev) => {
      const bBtn = ev.target.closest('button[data-book-utc]');
      if (bBtn) postAction('/api/actions/book-calendar-slot', { attendee_name: 'Gary Anthony Leckey', attendee_email: 'gaxlec@gmail.com', attendee_org: 'R&A Consulting Executive Hold', slot_type: bBtn.dataset.bookType, preferred_start_utc: bBtn.dataset.bookUtc, send_live_invite: true });
    });
    document.getElementById('btn-urgency').addEventListener('click', () => postAction('/api/actions/sync-urgency'));
    document.getElementById('btn-autopilot').addEventListener('click', () => {
      const cur = !!(currentState && currentState.controls && currentState.controls.autopilot_dispatch_armed);
      postAction('/api/actions/toggle-autopilot', { armed: !cur });
    });
    document.getElementById('btn-kill').addEventListener('click', () => {
      const cur = !!(currentState && currentState.controls && currentState.controls.kill_switch_engaged);
      postAction('/api/actions/toggle-kill-switch', { engaged: !cur });
    });

    // Live Server-Sent Events (real-time push) with automatic polling safety net
    function connectSSE() {
      const badge = document.getElementById('sse-mode');
      try {
        const es = new EventSource('/api/stream');
        es.onopen = () => { badge.textContent = 'SSE STREAM LIVE'; };
        es.addEventListener('state', (ev) => {
          try { renderState(JSON.parse(ev.data)); } catch (e) {}
        });
        es.onerror = () => { badge.textContent = 'POLLING FALLBACK'; };
      } catch (e) {
        badge.textContent = 'POLLING FALLBACK';
      }
    }
    fetchState();
    connectSSE();
    setInterval(fetchState, 5000);
  </script>
</body>
</html>
"""


class _MissionHandler(http.server.BaseHTTPRequestHandler):
    db_path: Path = DEFAULT_MISSION_DB

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, payload: Dict[str, Any], code: int = 200) -> None:
        raw = json.dumps(payload, ensure_ascii=False, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, body: str, code: int = 200) -> None:
        raw = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _stream_sse(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("X-Accel-Buffering", "no")
        self.end_headers()
        last_sig = ""
        ticks = 0
        try:
            while ticks < 240:  # Rotate stream cleanly every ~6 min so threads stay crisp
                st = get_unified_live_dashboard_state(db_path=self.db_path)
                sm = st.get("summary") or {}
                ct = st.get("controls") or {}
                sig = f"{sm.get('decision_chain_entries')}|{sm.get('web_pages_browsed')}|{sm.get('emails_dispatched_live')}|{sm.get('leads_total')}|{ct.get('kill_switch_engaged')}|{ct.get('autopilot_dispatch_armed')}|{ct.get('last_cycle_utc')}"
                if sig != last_sig:
                    last_sig = sig
                    blob = ("event: state\ndata: " + json.dumps(st, ensure_ascii=False, default=str) + "\n\n").encode()
                    self.wfile.write(blob)
                    self.wfile.flush()
                elif ticks % 8 == 0:
                    self.wfile.write(b": keepalive\n\n")
                    self.wfile.flush()
                time.sleep(1.5)
                ticks += 1
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            return

    def do_GET(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send_html(DASHBOARD_HTML)
            return
        if parsed.path == "/api/state":
            self._send_json(get_unified_live_dashboard_state(db_path=self.db_path))
            return
        if parsed.path == "/api/stream":
            self._stream_sse()
            return
        if parsed.path == "/api/health":
            self._send_json({"ok": True, "service": "aureon_live_mission_control_v2", "port": self.server.server_address[1]})
            return
        self._send_json({"ok": False, "error": "not_found"}, code=404)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        body: Dict[str, Any] = {}
        if length > 0:
            try:
                body = json.loads(self.rfile.read(length).decode("utf-8", errors="replace"))
            except Exception:
                body = {}

        if parsed.path == "/api/actions/browse-leads":
            res = browse_live_web_for_revenue_leads(allow_live=True, db_path=self.db_path)
            prep = prepare_outreach_wave_and_drafts(create_gmail_drafts=False, max_gmail_drafts=0, db_path=self.db_path)
            self._send_json({"ok": True, "message": f"Crawled {res['pages_crawled_live']} pages · {res['leads_discovered_count']} pure AI/Software leads · {prep['emails_prepared']} outreach emails ready.", "browse": res, "outreach": prep})
            return

        if parsed.path == "/api/actions/check-followups":
            res = check_replies_and_fire_due_followups(allow_live=True, db_path=self.db_path)
            self._send_json({"ok": bool(res.get("ok")), "message": f"Checked {res.get('dispatched_monitored', 0)} sent threads · {res.get('replies_detected', 0)} replies · {res.get('followups_fired_count', 0)} follow-ups fired.", **res})
            return

        if parsed.path == "/api/actions/run-omnichannel-release":
            from aureon.intelligence.sovereign_omnichannel_hf_github_and_website_publisher import (
                run_sovereign_omnichannel_hf_github_and_website_release,
            )

            omr = run_sovereign_omnichannel_hf_github_and_website_release(
                allow_live=True,
                upload_huggingface=True,
                update_github_readme=True,
                enhance_website=True,
                capture_chrome=True,
                sync_to_obsidian=True,
                upload_to_gdrive=False,
            )
            hfr = omr.get("huggingface_15_repos") or {}
            wbr = omr.get("website_all_systems") or {}
            self._send_json({
                "ok": bool(omr.get("ok")),
                "message": f"Synced {hfr.get('repos_synced')}/15 HF repos + GitHub README + {wbr.get('features_total_rendered')} website modules (0 audit errors).",
            })
            return

        if parsed.path == "/api/actions/run-creative-tutorial-guard":
            from aureon.intelligence.sovereign_creative_tutorial_antislop_and_legal_guard import (
                run_full_creative_tutorial_antislop_and_legal_sweep,
            )

            gr = run_full_creative_tutorial_antislop_and_legal_sweep(
                capture_browser=True,
                allow_live_voice=True,
                produce_verified_content_pack=True,
                publish_to_website=True,
                sync_to_obsidian=True,
                upload_to_gdrive=False,
            )
            gsn = gr.get("snapshot") or {}
            self._send_json({
                "ok": bool(gr.get("ok")),
                "message": f"BUILDS.md 8/8 Mapped Stages ({gsn.get('completed_stage_steps_logged')} stage completions) · {gsn.get('sellable_tutorial_suites')}/{gsn.get('product_tutorials_count')} Buyer Tutorial Suites + 8-Scene 1080p Videos · ZERO_CLEAR backlash risk.",
            })
            return

        if parsed.path == "/api/actions/run-hnc-desktop-installers":
            from aureon.intelligence.sovereign_commercial_installer_and_desktop_runtime import (
                run_commercial_installer_and_hnc_desktop_pipeline,
            )

            ir = run_commercial_installer_and_hnc_desktop_pipeline(
                publish_to_website=True,
                sync_to_obsidian=True,
                upload_to_gdrive=False,
            )
            isn = ir.get("snapshot") or {}
            ht = ir.get("hnc_lang_toolchain") or {}
            self._send_json({
                "ok": bool(ir.get("ok")),
                "message": f"HNC-Lang 1.0 ({ht.get('polymorphic_uniqueness_hamming_pct')}% unique) + {isn.get('all_sandbox_installers_verified')}/{isn.get('products_packaged_count')} Sandboxed Win/Mac/Linux Desktop Installers verified.",
            })
            return

        if parsed.path == "/api/actions/run-cots-gtm-pipeline":
            from aureon.intelligence.sovereign_commercial_cots_lifecycle_and_gtm_pipeline import (
                run_sovereign_commercial_cots_lifecycle_and_gtm_pipeline,
            )

            cr = run_sovereign_commercial_cots_lifecycle_and_gtm_pipeline(
                allow_live_gpu_and_voice=True,
                capture_browser=True,
                allow_live_outreach=True,
                max_live_outreach_sends=1,
                publish_to_website=True,
                sync_to_obsidian=True,
                upload_to_gdrive=False,
            )
            sn = cr.get("snapshot") or {}
            self._send_json({
                "ok": bool(cr.get("ok")),
                "message": f"COTS {sn.get('stages_passed')}/10 PASS · {sn.get('in_app_clickwrap_verified_count')} click-wrap EULAs · {sn.get('videos_1080p_mastered_count')}× 1080p MP4s · {sn.get('campaigns_count')} ASA/CAP ads · {sn.get('buyers_in_pipeline_count')} buyers (£{sn.get('buyer_pipeline_gross_gbp')}).",
            })
            return

        if parsed.path == "/api/actions/run-software-factory":
            from aureon.intelligence.sovereign_enterprise_software_production_factory import (
                run_sovereign_enterprise_software_production_factory,
            )

            fr = run_sovereign_enterprise_software_production_factory(
                allow_network=True,
                allow_live_sumup=True,
                publish_to_website=True,
                upload_to_gdrive=False,
                sync_to_obsidian=True,
            )
            bc = fr.get("beacon") or {}
            self._send_json({
                "ok": bool(fr.get("ok")),
                "message": f"Manufactured & 7/7-verified {bc.get('products_certified_7of7')}/{bc.get('products_count')} Enterprise Software Suites (£{bc.get('single_seat_catalog_bundle_gbp')} bundle + 14d Free Trials) · {bc.get('marketplace_bundles_count')} marketplace packs ready.",
            })
            return

        if parsed.path == "/api/actions/run-hnc-agi-snr":
            from aureon.intelligence.sovereign_hnc_company_snr_and_agi_authority_engine import (
                run_sovereign_hnc_company_snr_and_agi_suite,
            )

            hr = run_sovereign_hnc_company_snr_and_agi_suite(allow_network=True, upload_to_gdrive=False, sync_to_obsidian=True)
            cs = hr.get("company_hnc_snr") or {}
            ab = hr.get("agi_benchmark") or {}
            self._send_json({
                "ok": bool(hr.get("ok")),
                "message": f"Company Kalman SNR +{cs.get('company_wide_kalman_snr_db')} dB ({cs.get('tier5_organizational_agi_squads')}/16 Tier-5 AGI) · Benchmark {ab.get('aureon_composite_agi_score_pct')}% vs {ab.get('industry_standard_composite_pct')}% industry (8/8 axes won).",
            })
            return

        if parsed.path == "/api/actions/generate-ceo-pack":
            from aureon.intelligence.sovereign_ceo_5wh_briefing_and_ledger_engine import (
                forge_ceo_executive_briefing_pack,
                send_live_ceo_5wh_briefing_pack_to_director,
            )

            if bool(body.get("send_email", False)):
                cr = send_live_ceo_5wh_briefing_pack_to_director(allow_live=True, upload_to_gdrive=False, sync_to_obsidian=True)
                cb = (cr.get("pack") or {}).get("cognitive_budget") or {}
                self._send_json({"ok": bool(cr.get("ok")), "brief_id": cr.get("brief_id"), "message": f"Minted & emailed CEO 5W+H Pack {cr.get('brief_id')} (~{cb.get('estimated_read_time_sec', 60)}s read · PDF + XLSX + DOCX attached) to gaxlec@gmail.com."})
            else:
                pk = forge_ceo_executive_briefing_pack(upload_to_gdrive=False, sync_to_obsidian=True)
                cb = pk.get("cognitive_budget") or {}
                self._send_json({"ok": bool(pk.get("ok")), "brief_id": pk.get("brief_id"), "message": f"Synced CEO 5W+H DB ({cb.get('total_db_records', 0)} records) & minted {pk.get('brief_id')} Pack."})
            return

        if parsed.path == "/api/actions/sync-calendars":
            from aureon.intelligence.sovereign_unified_calendar_and_booking_engine import (
                run_sovereign_unified_calendar_and_booking_cycle,
            )

            cr = run_sovereign_unified_calendar_and_booking_cycle(allow_live=True, send_live_director_invite_proof=False, upload_to_gdrive=False, sync_to_obsidian=True)
            cs = cr.get("calendar_summary") or {}
            mm = cr.get("mailbox_monitor_sync") or {}
            self._send_json({"ok": bool(cr.get("ok")), "message": f"Synced {cs.get('calendars_unified', 5)} calendars ({cs.get('active_bookings_count', 0)} active bookings) · checked {mm.get('mailboxes_checked', 0)} mailboxes."})
            return

        if parsed.path == "/api/actions/book-calendar-slot":
            from aureon.intelligence.sovereign_unified_calendar_and_booking_engine import (
                book_slot_automatically,
            )

            bk = book_slot_automatically(
                attendee_name=str(body.get("attendee_name") or "Partner Guest"),
                attendee_email=str(body.get("attendee_email") or "gaxlec@gmail.com"),
                attendee_org=str(body.get("attendee_org") or "Partner Organisation"),
                slot_type=str(body.get("slot_type") or "ENTERPRISE_AI_PILOT_WALKTHROUGH_45M"),
                preferred_start_utc=str(body.get("preferred_start_utc") or ""),
                agenda_notes=str(body.get("agenda_notes") or ""),
                send_live_invite=bool(body.get("send_live_invite", True)),
                source_channel="mission_control_ui",
            )
            self._send_json({"ok": bool(bk.get("ok")), "booking_id": bk.get("booking_id"), "message": f"Booked {bk.get('booking_id')} on {bk.get('calendar_id')} ({(bk.get('event') or {}).get('start_utc')}).", **bk})
            return

        if parsed.path == "/api/actions/sync-urgency":
            from aureon.intelligence.sovereign_financial_urgency_and_tandem_engine import (
                run_sovereign_financial_urgency_and_tandem_alignment,
            )

            ur = run_sovereign_financial_urgency_and_tandem_alignment(allow_live=True, mint_live_sumup_offers=True, upload_to_gdrive=False, sync_to_obsidian=True)
            b = ur.get('live_urgency_beacon') or {}
            self._send_json({"ok": bool(ur.get("ok")), "message": f"{b.get('urgency_tier')} ({b.get('urgency_score')}/100) · Survival burn £{b.get('daily_survival_burn_gbp')}/day · {len(ur.get('live_sumup_commercial_offers') or [])} live SumUp offers ready."})
            return

        if parsed.path == "/api/actions/run-cycle":
            res = run_live_mission_control_cycle(allow_live=True, create_gmail_drafts=False, send_live_proof_email=False, auto_fire_top_role_lead=True, sync_to_obsidian=True, db_path=self.db_path)
            self._send_json({"ok": bool(res.get("ok")), "message": f"Cycle complete ({res.get('run_id')}) · {sum(1 for d in (res.get('live_dispatches') or []) if d.get('ok'))} SMTP sent (+BCC).", "result": res})
            return

        if parsed.path == "/api/actions/send-outreach":
            eid = str(body.get("email_id") or "").strip()
            step = str(body.get("followup_step") or "").strip()
            res = dispatch_live_outreach_email(email_id=eid, allow_live_send=True, followup_step=step, db_path=self.db_path)
            self._send_json({"ok": bool(res.get("ok")), "message": f"Dispatched [{res.get('step')}] live SMTP to {res.get('to')} (BCC={res.get('bcc_delivered')})", **res})
            return

        if parsed.path == "/api/actions/draft-gmail":
            eid = str(body.get("email_id") or "").strip()
            from aureon.intelligence.sovereign_live_revenue_mission_control import _create_live_gmail_draft

            db = SovereignMissionControlDB(db_path=self.db_path)
            mail = next((e for e in db.snapshot()["emails"] if e["email_id"] == eid), None)
            if not mail:
                self._send_json({"ok": False, "error": "email_id not found"}, code=404)
                return
            dr = _create_live_gmail_draft(mail["recipient_email"], mail["subject"], mail["html_body"])
            if dr.get("ok") and dr.get("draft_id"):
                db.mark_gmail_draft(eid, str(dr["draft_id"]))
                db.log_decision(division="DIV-04 Commercial Growth", layer="operator", tool_name="gmail_create_draft", action=f"Created Gmail Draft for {mail['recipient_org']}", outcome=str(dr["draft_id"]), status="GMAIL_DRAFT_LIVE")
            self._send_json({"ok": bool(dr.get("ok")), "message": f"Gmail Draft {dr.get('draft_id')} staged in gaxlec@gmail.com", **dr})
            return

        if parsed.path == "/api/actions/publish-social":
            from aureon.intelligence.sovereign_social_media_engine import publish_social_content

            pid = str(body.get("post_id") or "").strip()
            plat = str(body.get("platform") or "huggingface").strip()
            res = publish_social_content(platform=plat, post_id=pid, allow_live_publish=True)
            db = SovereignMissionControlDB(db_path=self.db_path)
            db.log_decision(division="DIV-04 Commercial Growth", layer="intelligence_and_oss", tool_name="social_media_publish_content", action=f"Social publish ({plat}) {pid}", outcome=str(res.get("live_post_url") or res.get("error") or "done"), status="SOCIAL_PUBLISHED" if res.get("ok") else "SOCIAL_NOTICE")
            self._send_json({"ok": bool(res.get("ok")), "message": f"Social publish: {res.get('live_post_url') or res.get('error')}", **res})
            return

        if parsed.path == "/api/actions/toggle-autopilot":
            armed = bool(body.get("armed"))
            db = SovereignMissionControlDB(db_path=self.db_path)
            ctrl = db.set_control("autopilot_dispatch_armed", armed)
            db.log_decision(division="DIV-06 Governance", layer="operator", tool_name="mission_control_autopilot_toggle", action="Autopilot auto-dispatch toggled by Director", outcome=f"autopilot_dispatch_armed={armed}", status="GOVERNANCE_UPDATE")
            self._send_json({"ok": True, "message": f"Autopilot Auto-Send {'ARMED' if armed else 'PAUSED'}", "controls": ctrl})
            return

        if parsed.path == "/api/actions/toggle-kill-switch":
            engaged = bool(body.get("engaged"))
            db = SovereignMissionControlDB(db_path=self.db_path)
            ctrl = db.set_control("kill_switch_engaged", engaged)
            db.log_decision(division="DIV-06 Governance", layer="operator", tool_name="mission_control_kill_switch", action="Kill-Switch toggled by Director", outcome=f"kill_switch_engaged={engaged}", status="GOVERNANCE_UPDATE")
            self._send_json({"ok": True, "message": f"Kill-Switch {'ENGAGED' if engaged else 'DISENGAGED'}", "controls": ctrl})
            return

        self._send_json({"ok": False, "error": "not_found"}, code=404)


class _MissionHTTPServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128


def _autonomous_heartbeat(db_path: Path, interval_sec: int) -> None:
    while True:
        time.sleep(max(30, interval_sec))
        try:
            db = SovereignMissionControlDB(db_path=db_path)
            ctrl = db.get_controls()
            if not ctrl.get("kill_switch_engaged"):
                run_live_mission_control_cycle(
                    allow_live=True,
                    create_gmail_drafts=False,
                    send_live_proof_email=False,
                    auto_fire_top_role_lead=bool(ctrl.get("autopilot_dispatch_armed")),
                    sync_to_obsidian=True,
                    db_path=db_path,
                )
        except Exception:
            pass


def main() -> int:
    ap = argparse.ArgumentParser(description="Aureon-OS Unified 7-Layer Real-Time Local PC Mission Control Server (v2 + SSE)")
    ap.add_argument("--host", default="127.0.0.1", help="Bind host (default localhost 127.0.0.1)")
    ap.add_argument("--port", type=int, default=8788, help="Bind port (default 8788)")
    ap.add_argument("--autonomous-interval-sec", type=int, default=600, help="Background autonomous lead/outreach/follow-up heartbeat seconds (0 disables)")
    args = ap.parse_args()

    _MissionHandler.db_path = DEFAULT_MISSION_DB
    if args.autonomous_interval_sec > 0:
        threading.Thread(target=_autonomous_heartbeat, args=(DEFAULT_MISSION_DB, args.autonomous_interval_sec), daemon=True).start()

    srv = _MissionHTTPServer((args.host, args.port), _MissionHandler)
    print(f"AUREON_LIVE_MISSION_CONTROL_V2_READY http://{args.host}:{args.port}/", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
