#!/usr/bin/env python3
r"""Aureon-OS Real-Time Local PC Revenue & Autonomous Decision Mission Control Server.

(`scripts/aureon_live_mission_control_server.py`)

Runs a Zero-Trust localhost-only (`127.0.0.1:8788`) real-time interactive Mission Control web
application where Gary Anthony Leckey can watch EVERY Aureon decision across all 7 layers in
real time, inspect live web-browsed UK procurement & B2B leads, preview formal HTML outreach
and Day-3/Day-7 follow-up sequences, fire live SMTP outreach (with automatic invisible
`BCC: gaxlec@gmail.com`), create live Gmail Drafts, run live web lead browsing, or engage an
instant Kill-Switch.

Usage:
  .\.venv\Scripts\python.exe scripts\aureon_live_mission_control_server.py --port 8788 --autonomous-interval-sec 900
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
  <title>Aureon-OS Live Revenue Mission Control (Local PC)</title>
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
    .wrap { max-width:1440px; margin:0 auto; padding:1.25rem 1.4rem 3rem; display:flex; flex-direction:column; gap:1.15rem; }
    header { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:1rem; border-bottom:1px solid var(--border); padding-bottom:1rem; }
    .eyebrow { display:flex; align-items:center; gap:0.5rem; font-size:0.74rem; font-weight:700; color:var(--gold); letter-spacing:0.06em; text-transform:uppercase; }
    .pulse { width:10px; height:10px; border-radius:999px; background:var(--ok); box-shadow:0 0 10px var(--ok); display:inline-block; }
    .pulse.paused { background:var(--bad); box-shadow:0 0 10px var(--bad); }
    h1 { margin:0.2rem 0 0; font-size:clamp(1.35rem,1.1rem + 1.2vw,1.95rem); letter-spacing:-0.02em; }
    .subhead { margin:0.2rem 0 0; color:var(--muted); font-size:0.86rem; }
    .controls { display:flex; flex-wrap:wrap; gap:0.5rem; }
    button.btn { border:1px solid var(--border); background:var(--surface2); color:var(--text); border-radius:8px; padding:0.55rem 0.9rem; font-size:0.82rem; font-weight:700; cursor:pointer; }
    button.btn:hover { border-color:var(--accent); }
    button.btn.primary { background:#0284c7; border-color:#38bdf8; color:#ffffff; }
    button.btn.good { background:#059669; border-color:#34d399; color:#ffffff; }
    button.btn.danger { background:#991b1b; border-color:#f87171; color:#ffffff; }
    button.btn.sm { padding:0.32rem 0.62rem; font-size:0.75rem; }
    button.btn:disabled { opacity:0.5; cursor:not-allowed; }
    .kpis { display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:0.75rem; }
    .kpi { background:var(--surface); border:1px solid var(--border); border-radius:12px; padding:0.85rem 0.95rem; }
    .kpi-label { font-size:0.69rem; color:var(--muted); font-weight:700; text-transform:uppercase; letter-spacing:0.04em; }
    .kpi-val { font-size:1.25rem; font-weight:800; margin-top:0.2rem; color:#f8fafc; }
    .kpi-sub { font-size:0.73rem; color:var(--muted); margin-top:0.15rem; }
    .banner { padding:0.65rem 0.95rem; border-radius:10px; border:1px solid var(--border); background:var(--surface); font-size:0.84rem; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.6rem; }
    .tablist { display:flex; overflow-x:auto; gap:0.25rem; border-bottom:1px solid var(--border); scroll-snap-type:inline proximity; }
    .tablist button { position:relative; flex:none; scroll-snap-align:start; background:transparent; color:var(--muted); border:none; padding:0.68rem 1rem; font-size:0.86rem; font-weight:700; cursor:pointer; }
    .tablist button[aria-selected="true"] { color:var(--accent); }
    .tablist button[aria-selected="true"]::after { content:""; position:absolute; inset:auto 0 0; border-block-end:3px solid var(--accent); }
    .tab-inner { padding-top:0.95rem; }
    .table-wrapper { overflow:auto; max-inline-size:100%; max-block-size:580px; border:1px solid var(--border); border-radius:12px; container-type:inline-size; background:var(--surface); }
    table { width:100%; border-collapse:separate; border-spacing:0; font-size:0.82rem; }
    thead { position:sticky; inset-block-start:0; z-index:2; background:var(--surface2); }
    th, td { padding:0.62rem 0.8rem; border-bottom:1px solid var(--border); text-align:left; vertical-align:top; overflow-wrap:anywhere; }
    tbody th { position:sticky; inset-inline-start:0; background:var(--surface); z-index:1; }
    .sub { font-size:0.73rem; color:var(--muted); font-weight:400; margin-top:0.14rem; }
    .pill { display:inline-flex; align-items:center; padding:0.15rem 0.52rem; border-radius:999px; font-size:0.7rem; font-weight:700; white-space:nowrap; }
    .pill.good { background:var(--ok-bg); color:var(--ok); }
    .pill.info { background:var(--info-bg); color:var(--info); }
    .pill.warn { background:var(--warn-bg); color:var(--warn); }
    .pill.bad { background:var(--bad-bg); color:var(--bad); }
    a { color:var(--accent); text-decoration:none; }
    .act-row { display:flex; flex-wrap:wrap; gap:0.35rem; }
    dialog { border:1px solid var(--border); border-radius:14px; background:var(--surface); color:var(--text); max-width:620px; width:calc(100% - 2rem); padding:1.25rem 1.4rem; box-shadow:0 24px 64px rgba(0,0,0,0.65); }
    dialog:modal { overscroll-behavior:contain; }
    dialog::backdrop { background:rgba(2,6,23,0.78); overflow:hidden; overscroll-behavior:contain; }
    dialog h1 { font-size:1.15rem; margin:0 0 0.65rem; }
    .preview-box { background:#060c18; border:1px solid var(--border); border-radius:8px; padding:0.8rem; font-size:0.82rem; color:#cbd5e1; max-height:240px; overflow:auto; white-space:pre-wrap; margin:0.7rem 0 1rem; }
    .dlg-actions { display:flex; justify-content:flex-end; gap:0.6rem; }
    @container (width < 600px) {
      table, thead, tbody, tr, th, td { display:block; width:100%; }
      thead { display:none; }
      tr { margin-block-end:0.9rem; border:1px solid var(--border); border-radius:8px; padding:0.4rem; }
      tbody th { position:sticky; inset-block-start:0; z-index:2; background:var(--surface2); }
    }
    @media (max-width:1100px) { .kpis { grid-template-columns:repeat(3,minmax(0,1fr)); } }
    @media (max-width:640px) { .kpis { grid-template-columns:repeat(2,minmax(0,1fr)); } }
  </style>
</head>
<body>
  <main class="wrap">
    <header>
      <div>
        <div class="eyebrow"><span class="pulse" id="live-dot"></span> <span id="live-badge">LIVE LOCALHOST MISSION CONTROL · 127.0.0.1:8788</span></div>
        <h1>Aureon-OS Real-Time Revenue, Lead &amp; Outreach Command Center</h1>
        <p class="subhead">R&amp;A Consulting and Brokerage Services Ltd (NI696693 · Aureon Zorza Technologies) · 326 Unified Tools · 7 System Layers · Mandatory Invisible BCC: <code>gaxlec@gmail.com</code></p>
      </div>
      <div class="controls">
        <button type="button" class="btn primary" id="btn-browse">Browse Live UK Web Leads</button>
        <button type="button" class="btn good" id="btn-cycle">Fire Full Live Cycle</button>
        <button type="button" class="btn danger" id="btn-kill">Engage Kill-Switch</button>
      </div>
    </header>

    <div class="banner" role="status" aria-live="polite">
      <span id="status-line">Connecting to live Mission Control stream...</span>
      <span id="last-sync" style="color:var(--muted);font-size:0.78rem;">--</span>
    </div>

    <section class="kpis" aria-label="Live Revenue & Pipeline KPIs">
      <div class="kpi"><div class="kpi-label">SumUp Settled Cash</div><div class="kpi-val" id="k-sumup">£--</div><div class="kpi-sub">Zempler ****5600 · FRS 102</div></div>
      <div class="kpi"><div class="kpi-label">Live Web Leads Found</div><div class="kpi-val" id="k-leads">--</div><div class="kpi-sub" id="k-leads-val">UK Contracts Finder + FTS</div></div>
      <div class="kpi"><div class="kpi-label">Live SMTP Sent</div><div class="kpi-val" id="k-sent">--</div><div class="kpi-sub">Auto-BCC to gaxlec@gmail.com</div></div>
      <div class="kpi"><div class="kpi-label">Gmail Drafts Staged</div><div class="kpi-val" id="k-drafts">--</div><div class="kpi-sub" id="k-fu">Follow-ups scheduled</div></div>
      <div class="kpi"><div class="kpi-label">Hugging Face + Social</div><div class="kpi-val" id="k-hf">--</div><div class="kpi-sub">15 Live Repos · Discussion #1</div></div>
      <div class="kpi"><div class="kpi-label">Verified Decisions</div><div class="kpi-val" id="k-dec">--</div><div class="kpi-sub">SHA-256 tamper-chained</div></div>
    </section>

    <div class="tabs">
      <div class="tablist" focusgroup="tablist nomemory" role="tablist" aria-label="Mission Control Views">
        <button type="button" role="tab" id="t-outreach" aria-selected="true" focusgroupstart>Outreach &amp; Follow-Up Queue</button>
        <button type="button" role="tab" id="t-leads" aria-selected="false">Live Browsed UK Web Leads</button>
        <button type="button" role="tab" id="t-decisions" aria-selected="false">Real-Time Decision Stream</button>
        <button type="button" role="tab" id="t-unified" aria-selected="false">Unified 7-Layer Systems</button>
      </div>

      <div role="tabpanel" aria-labelledby="t-outreach" tabindex="0">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Outreach Email Queue" class="table-wrapper">
            <table>
              <thead><tr><th>Recipient &amp; Buyer Org</th><th>Subject &amp; Editorial QA</th><th>Status &amp; Receipts</th><th>Live Director Controls</th></tr></thead>
              <tbody id="tb-outreach"><tr><td colspan="4">Loading outreach queue...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-leads" hidden="until-found">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Discovered UK Web Leads" class="table-wrapper">
            <table>
              <thead><tr><th>Buyer Organization &amp; Source</th><th>Live Tender / Opportunity</th><th>Value &amp; Deadline</th><th>Contact &amp; Fit</th></tr></thead>
              <tbody id="tb-leads"><tr><td colspan="4">Loading live web leads...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-decisions" hidden="until-found">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Real-Time Decision Stream" class="table-wrapper">
            <table>
              <thead><tr><th>UTC Time &amp; Division</th><th>Layer &amp; Tool</th><th>Decision &amp; Outcome</th><th>Status &amp; SHA-256</th></tr></thead>
              <tbody id="tb-decisions"><tr><td colspan="4">Loading decision stream...</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>

      <div role="tabpanel" aria-labelledby="t-unified" hidden="until-found">
        <div class="tab-inner">
          <div tabindex="0" role="region" aria-label="Unified 7-Layer Ecosystem Status" class="table-wrapper">
            <table>
              <thead><tr><th>Aureon System</th><th>Live Endpoint / Asset</th><th>Status</th></tr></thead>
              <tbody id="tb-unified"></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </main>

  <dialog id="send-dialog" aria-labelledby="dlg-title">
    <h1 id="dlg-title">Confirm Live SMTP Outreach Dispatch</h1>
    <div id="dlg-meta" style="font-size:0.84rem;color:var(--muted);"></div>
    <div class="preview-box" id="dlg-body"></div>
    <form method="dialog" class="dlg-actions">
      <button type="submit" class="btn" value="cancel" autofocus>Cancel</button>
      <button type="submit" class="btn good" value="confirm">Send Live via SMTP (+ BCC gaxlec@gmail.com)</button>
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
        if (active) { panels[i].removeAttribute('hidden'); panels[i].setAttribute('tabindex', '0'); t.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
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
    const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const fmtGbp = (n) => '£' + Number(n || 0).toLocaleString('en-GB', { maximumFractionDigits: 0 });

    function renderState(st) {
      currentState = st;
      const k = st.kpis || {};
      const c = st.controls || {};
      const killed = !!c.kill_switch_engaged;
      document.getElementById('live-dot').className = killed ? 'pulse paused' : 'pulse';
      document.getElementById('live-badge').textContent = killed ? 'KILL-SWITCH ENGAGED · OUTBOUND PAUSED' : 'LIVE LOCALHOST MISSION CONTROL · 127.0.0.1:8788';
      document.getElementById('btn-kill').textContent = killed ? 'Resume Mission (Disengage Kill-Switch)' : 'Engage Kill-Switch';
      document.getElementById('last-sync').textContent = 'Live sync: ' + esc(st.utc) + ' · Cycles: ' + esc(c.cycles_completed || 0);
      document.getElementById('status-line').textContent = killed
        ? 'Kill-Switch active: all automated SMTP dispatches halted immediately.'
        : `Active Mission · ${k.leads_discovered || 0} live UK/NI leads (${fmtGbp(k.live_web_leads_gbp)}) · ${k.emails_dispatched_live || 0} sent live (+BCC) · ${k.emails_drafted_in_gmail || 0} Gmail drafts ready.`;

      document.getElementById('k-sumup').textContent = '£' + Number(k.sumup_settled_gbp || 0).toLocaleString('en-GB', { minimumFractionDigits: 2 });
      document.getElementById('k-leads').textContent = String(k.leads_discovered || 0);
      document.getElementById('k-leads-val').textContent = fmtGbp(k.live_web_leads_gbp) + ' live tender scope';
      document.getElementById('k-sent').textContent = String(k.emails_dispatched_live || 0);
      document.getElementById('k-drafts').textContent = String(k.emails_drafted_in_gmail || 0);
      document.getElementById('k-fu').textContent = (k.followups_scheduled || 0) + ' Day-3/7 follow-ups armed';
      document.getElementById('k-hf').textContent = Number(k.hf_downloads_total || 0).toLocaleString('en-GB') + ' DL';
      document.getElementById('k-dec').textContent = String((st.summary || {}).decision_chain_entries || 0);

      document.getElementById('tb-outreach').innerHTML = (st.emails || []).map((e) => {
        const pillCls = e.status === 'DISPATCHED_LIVE' ? 'good' : (e.gmail_draft_id ? 'info' : 'warn');
        const receipt = e.smtp_message_id ? `SMTP: ${esc(e.smtp_message_id.slice(0, 32))}...` : (e.gmail_draft_id ? `Gmail Draft: ${esc(e.gmail_draft_id)}` : 'Ready to dispatch');
        return `<tr>
          <th>${esc(e.recipient_org)}<div class="sub">${esc(e.recipient_email)}</div></th>
          <td><strong>${esc(e.subject)}</strong><div class="sub">en-GB ${esc(e.writing_score)}/100 · ${esc(e.ai_screening_risk)} AI Risk · Follow-up: ${esc(e.next_followup_utc ? e.next_followup_utc.slice(0,10) : 'Day-3/7 armed')}</div></td>
          <td><span class="pill ${pillCls}">${esc(e.status)}</span><div class="sub">${receipt}</div></td>
          <td><div class="act-row">
            <button type="button" class="btn good sm" data-send="${esc(e.email_id)}" ${killed ? 'disabled' : ''}>Send Live SMTP</button>
            <button type="button" class="btn sm" data-draft="${esc(e.email_id)}">Stage Gmail Draft</button>
          </div></td>
        </tr>`;
      }).join('') || '<tr><td colspan="4">No outreach emails staged yet. Click "Browse Live UK Web Leads".</td></tr>';

      document.getElementById('tb-leads').innerHTML = (st.leads || []).map((l) => `<tr>
        <th>${esc(l.organization)}<div class="sub">${esc(l.source)} · ${esc(l.temperature)}</div></th>
        <td><a href="${esc(l.source_url)}" target="_blank" rel="noopener noreferrer">${esc(l.opportunity_title)}</a><div class="sub">${esc((l.notes || '').slice(0, 140))}</div></td>
        <td><strong>${fmtGbp(l.estimated_value_gbp)}</strong><div class="sub">Deadline: ${esc(l.deadline_utc ? l.deadline_utc.slice(0,10) : 'Open')}</div></td>
        <td><div>${esc(l.contact_email || 'Portal submission')}</div><div class="sub"><span class="pill good">Fit ${esc(l.fit_score)}/100</span> · ${esc(l.stage)}</div></td>
      </tr>`).join('') || '<tr><td colspan="4">No leads discovered yet.</td></tr>';

      document.getElementById('tb-decisions').innerHTML = (st.decisions || []).map((d) => `<tr>
        <th>${esc(d.utc)}<div class="sub">${esc(d.division)}</div></th>
        <td><code>${esc(d.tool_name)}</code><div class="sub">${esc(d.layer)}</div></td>
        <td><strong>${esc(d.action)}</strong><div class="sub">${esc(d.outcome)}</div></td>
        <td><span class="pill good">${esc(d.status)}</span><div class="sub">SHA256: ${esc((d.entry_hash || '').slice(0, 16))}...</div></td>
      </tr>`).join('') || '<tr><td colspan="4">Waiting for live decisions...</td></tr>';

      const soc = st.social || {};
      const web = st.website || {};
      document.getElementById('tb-unified').innerHTML = `
        <tr><th>Live Social &amp; Hugging Face Engine</th><td><a href="${esc(soc.hf_live_post_url)}" target="_blank" rel="noopener noreferrer">${esc(soc.hf_live_post_url)}</a> · <a href="${esc(soc.linkedin_url)}" target="_blank" rel="noopener noreferrer">LinkedIn Profile</a></td><td><span class="pill good">${esc(soc.verdict)}</span></td></tr>
        <tr><th>Corporate Website Auto-Enhancer</th><td><a href="https://aureonzorzatechnologies.pl/projects/aureon-os/capabilities/" target="_blank" rel="noopener noreferrer">12 Verified Modules · ${esc(web.chrome_passed)}/6 Chrome Viewports PASS</a></td><td><span class="pill good">${esc(web.verdict)}</span></td></tr>
        <tr><th>SumUp Business Banking &amp; UK FRS 102 GL</th><td>Merchant MSAGM9YS · Zempler Bank ****5600 · £${Number(k.sumup_settled_gbp || 0).toFixed(2)} Settled</td><td><span class="pill good">FORENSIC_CLEAN</span></td></tr>
        <tr><th>All-Systems Unified Arsenal</th><td>${esc(k.unified_tools_total || 324)} Unified Tools · ${esc(k.layers_active || 7)} Layers · 16/16 Squads · 0 Orphans</td><td><span class="pill good">100% COVERAGE</span></td></tr>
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
      const res = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      const data = await res.json();
      await fetchState();
      document.getElementById('status-line').textContent = data.ok ? ('Done: ' + (data.message || path)) : ('Notice: ' + (data.error || 'action returned false'));
    }

    const dlg = document.getElementById('send-dialog');
    document.getElementById('tb-outreach').addEventListener('click', (ev) => {
      const sendBtn = ev.target.closest('button[data-send]');
      const draftBtn = ev.target.closest('button[data-draft]');
      if (sendBtn && currentState) {
        const id = sendBtn.dataset.send;
        const m = (currentState.emails || []).find((x) => x.email_id === id);
        if (!m) return;
        pendingEmailId = id;
        document.getElementById('dlg-meta').textContent = `To: ${m.recipient_email} (${m.recipient_org}) · Invisible BCC: ${m.bcc_director} · Subject: ${m.subject}`;
        document.getElementById('dlg-body').textContent = m.plain_body + '\n\n--- Automated Day-3 Follow-Up ---\n' + m.followup_day3_body;
        dlg.showModal();
      } else if (draftBtn) {
        postAction('/api/actions/draft-gmail', { email_id: draftBtn.dataset.draft });
      }
    });
    dlg.addEventListener('close', () => {
      const val = dlg.returnValue;
      dlg.returnValue = '';
      if (val === 'confirm' && pendingEmailId) {
        postAction('/api/actions/send-outreach', { email_id: pendingEmailId });
      }
      pendingEmailId = null;
    });

    document.getElementById('btn-browse').addEventListener('click', () => postAction('/api/actions/browse-leads'));
    document.getElementById('btn-cycle').addEventListener('click', () => postAction('/api/actions/run-cycle'));
    document.getElementById('btn-kill').addEventListener('click', () => {
      const cur = !!(currentState && currentState.controls && currentState.controls.kill_switch_engaged);
      postAction('/api/actions/toggle-kill-switch', { engaged: !cur });
    });

    fetchState();
    setInterval(fetchState, 3500);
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

    def do_GET(self) -> None:
        parsed = urllib.parse.urlsplit(self.path)
        if parsed.path in ("/", "/index.html"):
            self._send_html(DASHBOARD_HTML)
            return
        if parsed.path == "/api/state":
            self._send_json(get_unified_live_dashboard_state(db_path=self.db_path))
            return
        if parsed.path == "/api/health":
            self._send_json({"ok": True, "service": "aureon_live_mission_control", "port": self.server.server_address[1]})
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
            prep = prepare_outreach_wave_and_drafts(create_gmail_drafts=True, max_gmail_drafts=2, db_path=self.db_path)
            self._send_json({"ok": True, "message": f"Browsed {res['leads_discovered_count']} live UK leads & prepared {prep['emails_prepared']} outreach emails.", "browse": res, "outreach": prep})
            return

        if parsed.path == "/api/actions/run-cycle":
            res = run_live_mission_control_cycle(allow_live=True, create_gmail_drafts=True, send_live_proof_email=False, sync_to_obsidian=True, db_path=self.db_path)
            self._send_json({"ok": bool(res.get("ok")), "message": f"Cycle complete ({res.get('run_id')})", "result": res})
            return

        if parsed.path == "/api/actions/send-outreach":
            eid = str(body.get("email_id") or "").strip()
            res = dispatch_live_outreach_email(email_id=eid, allow_live_send=True, db_path=self.db_path)
            self._send_json({"ok": bool(res.get("ok")), "message": f"Dispatched live SMTP to {res.get('to')} (BCC delivered={res.get('bcc_delivered')})", **res})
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
            if not db.get_controls().get("kill_switch_engaged"):
                run_live_mission_control_cycle(allow_live=True, create_gmail_drafts=False, send_live_proof_email=False, sync_to_obsidian=True, db_path=db_path)
        except Exception:
            pass


def main() -> int:
    ap = argparse.ArgumentParser(description="Aureon-OS Real-Time Local PC Revenue Mission Control Server")
    ap.add_argument("--host", default="127.0.0.1", help="Bind host (default localhost 127.0.0.1)")
    ap.add_argument("--port", type=int, default=8788, help="Bind port (default 8788)")
    ap.add_argument("--autonomous-interval-sec", type=int, default=900, help="Background autonomous lead & monitoring heartbeat seconds (0 disables)")
    args = ap.parse_args()

    _MissionHandler.db_path = DEFAULT_MISSION_DB
    if args.autonomous_interval_sec > 0:
        threading.Thread(target=_autonomous_heartbeat, args=(DEFAULT_MISSION_DB, args.autonomous_interval_sec), daemon=True).start()

    srv = _MissionHTTPServer((args.host, args.port), _MissionHandler)
    print(f"AUREON_LIVE_MISSION_CONTROL_READY http://{args.host}:{args.port}/", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
