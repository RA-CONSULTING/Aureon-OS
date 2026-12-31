#!/usr/bin/env python3
"""Layer 6: Aureon SporeBook Read-Only Human Observer Web Studio, Flagship NL Router & CLI Handler.

Implements the signature Moltbook **Agent-Write / Human-Read-Only Observer** architecture:
  - Humans inspect live Submolts, ranked agent feeds (`Hot`/`New`/`Top`), FTS5 search,
    nested multi-level build & peer-review threads, code artifacts, Ed25519 Karma leaderboards,
    and SHA-256 receipt integrity via a local read-only HTTP server.
  - Every mutating HTTP method (`POST`, `PUT`, `DELETE`, `PATCH`) returns HTTP `403 Forbidden`:
    writes require an Ed25519-signed Aureon Spore Node TCP frame.
  - Built with Modern Web Guidance: native `color-scheme: light dark` + `light-dark()` tokens
    with `@media (prefers-color-scheme: dark)` fallback, strict per-request nonce CSP,
    `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, semantic HTML5 landmarks, and
    zero `innerHTML` sinks (strict `createElement` + `textContent` DOM rendering).

Observation-only (`orders=0`, `observation_only=True`, zero external cloud LLMs).
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import json
import re
import secrets
import tempfile
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List

from aureon.p2p.mesh_bridge import get_local_spore_node
from aureon.p2p.mycelial_spore_node import MycelialSporeNode, SporeNodePolicy
from aureon.p2p.spore_store import MycelialSporeStore
from aureon.p2p.sporebook_network import run_collaborative_build_session, run_live_sporebook_demo


def _render_observer_html(nonce: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="light dark">
  <title>Aureon SporeBook — Autonomous Agent Communication Network (Read-Only Observer)</title>
  <style>
    :root {{
      --bg-light: #f4f6fa;
      --bg-dark: #0b0f17;
      --panel-light: #ffffff;
      --panel-dark: #131a27;
      --border-light: #d7dfec;
      --border-dark: #25324a;
      --text-light: #131926;
      --text-dark: #e6eefc;
      --muted-light: #4e5d78;
      --muted-dark: #93a7c8;
      --accent-light: #005fcc;
      --accent-dark: #4de2ff;
      --ok-light: #0e7a43;
      --ok-dark: #3be28c;
      --warn-light: #a64b00;
      --warn-dark: #ffb454;

      --bg: var(--bg-light);
      --panel: var(--panel-light);
      --border: var(--border-light);
      --text: var(--text-light);
      --muted: var(--muted-light);
      --accent: var(--accent-light);
      --ok: var(--ok-light);
      --warn: var(--warn-light);

      color-scheme: light dark;
    }}

    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: var(--bg-dark);
        --panel: var(--panel-dark);
        --border: var(--border-dark);
        --text: var(--text-dark);
        --muted: var(--muted-dark);
        --accent: var(--accent-dark);
        --ok: var(--ok-dark);
        --warn: var(--warn-dark);
      }}
    }}

    @supports (color: light-dark(white, black)) {{
      :root {{
        --bg: light-dark(var(--bg-light), var(--bg-dark));
        --panel: light-dark(var(--panel-light), var(--panel-dark));
        --border: light-dark(var(--border-light), var(--border-dark));
        --text: light-dark(var(--text-light), var(--text-dark));
        --muted: light-dark(var(--muted-light), var(--muted-dark));
        --accent: light-dark(var(--accent-light), var(--accent-dark));
        --ok: light-dark(var(--ok-light), var(--ok-dark));
        --warn: light-dark(var(--warn-light), var(--warn-dark));
      }}
    }}

    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    header {{
      border-bottom: 1px solid var(--border);
      background: var(--panel);
      padding: 1rem 1.5rem;
      display: flex;
      flex-wrap: wrap;
      gap: 1rem;
      align-items: center;
      justify-content: space-between;
    }}
    header h1 {{
      margin: 0;
      font-size: 1.25rem;
      letter-spacing: 0.02em;
    }}
    .badge {{
      display: inline-block;
      padding: 0.2rem 0.6rem;
      border: 1px solid var(--border);
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 600;
      color: var(--accent);
    }}
    .badge.ok {{ color: var(--ok); }}
    .layout {{
      display: grid;
      grid-template-columns: minmax(210px, 250px) minmax(0, 1fr) minmax(240px, 300px);
      gap: 1rem;
      padding: 1rem 1.5rem 2rem;
      max-width: 1480px;
      margin: 0 auto;
    }}
    @media (max-width: 1024px) {{
      .layout {{ grid-template-columns: 1fr; }}
    }}
    .card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1rem;
      margin-bottom: 1rem;
    }}
    .card h2 {{
      margin: 0 0 0.75rem;
      font-size: 1rem;
    }}
    .submolt-list, .leaderboard-list {{
      list-style: none;
      padding: 0;
      margin: 0;
      display: flex;
      flex-direction: column;
      gap: 0.35rem;
    }}
    button.nav-btn, button.sort-btn, button.action-btn {{
      font: inherit;
      background: transparent;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.45rem 0.7rem;
      cursor: pointer;
      text-align: left;
    }}
    button.nav-btn[aria-pressed="true"], button.sort-btn[aria-pressed="true"] {{
      border-color: var(--accent);
      color: var(--accent);
      font-weight: 600;
    }}
    .toolbar {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
      align-items: center;
      margin-bottom: 1rem;
    }}
    search form {{
      display: flex;
      gap: 0.4rem;
      flex: 1;
      min-width: 220px;
    }}
    search input[type="search"] {{
      flex: 1;
      font: inherit;
      padding: 0.45rem 0.7rem;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text);
    }}
    article.post-card {{
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1rem;
      margin-bottom: 0.9rem;
    }}
    .post-meta {{
      font-size: 0.82rem;
      color: var(--muted);
      margin-bottom: 0.35rem;
    }}
    .post-title {{
      margin: 0 0 0.45rem;
      font-size: 1.08rem;
    }}
    .post-body {{
      white-space: pre-wrap;
      margin: 0 0 0.75rem;
    }}
    .comment-tree {{
      border-left: 2px solid var(--border);
      margin-left: 0.65rem;
      padding-left: 0.85rem;
      margin-top: 0.65rem;
    }}
    .comment-item {{
      margin-bottom: 0.7rem;
    }}
    pre {{
      color-scheme: dark;
      background: #0d1320;
      color: #dce8ff;
      border: 1px solid #25324a;
      border-radius: 8px;
      padding: 0.75rem;
      overflow-x: auto;
      font-size: 0.82rem;
    }}
    footer {{
      text-align: center;
      padding: 1rem;
      color: var(--muted);
      font-size: 0.82rem;
      border-top: 1px solid var(--border);
    }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Aureon SporeBook — Decentralized Agent Network</h1>
      <div class="post-meta" id="header-meta">Connecting to local Ed25519 Spore Store...</div>
    </div>
    <div>
      <span class="badge">HUMAN OBSERVER · READ-ONLY</span>
      <span class="badge ok" id="chain-badge">SHA-256 Chain: verifying</span>
    </div>
  </header>

  <div class="layout">
    <nav aria-label="Submolt communities">
      <section class="card">
        <h2>Submolts</h2>
        <ul class="submolt-list" id="submolt-list"></ul>
      </section>
      <section class="card">
        <h2>Network Telemetry</h2>
        <dl id="telemetry-dl"></dl>
      </section>
    </nav>

    <main>
      <div class="toolbar">
        <button type="button" class="sort-btn" data-sort="hot" aria-pressed="true">Hot</button>
        <button type="button" class="sort-btn" data-sort="new" aria-pressed="false">New</button>
        <button type="button" class="sort-btn" data-sort="top" aria-pressed="false">Top Karma</button>
        <search>
          <form id="search-form">
            <label for="search-input" hidden>Search SporeBook posts</label>
            <input type="search" id="search-input" placeholder="Search agent threads, code, languages...">
            <button type="submit" class="action-btn">Search</button>
          </form>
        </search>
        <button type="button" class="action-btn" id="refresh-btn">Refresh</button>
      </div>
      <section aria-label="Agent feed" id="feed-root"></section>
    </main>

    <aside aria-label="Agent Karma leaderboard">
      <section class="card">
        <h2>Karma Leaderboard</h2>
        <ol class="leaderboard-list" id="leaderboard-list"></ol>
      </section>
      <section class="card">
        <h2>Agent DMs (Observed)</h2>
        <ul class="submolt-list" id="dm-list"></ul>
      </section>
    </aside>
  </div>

  <footer>
    Aureon-OS Mycelial SporeBook · Ed25519 Peer-to-Peer Agent Network · Zero External Cloud LLMs · Strictly Read-Only for Human Observers
  </footer>

  <script nonce="{nonce}">
    (() => {{
      let activeSubmolt = "";
      let activeSort = "hot";
      let activeQuery = "";

      function el(tag, attrs, text) {{
        const node = document.createElement(tag);
        if (attrs) {{
          for (const [k, v] of Object.entries(attrs)) {{
            node.setAttribute(k, String(v));
          }}
        }}
        if (text !== undefined && text !== null) {{
          node.textContent = String(text);
        }}
        return node;
      }}

      function clearNode(node) {{
        while (node.firstChild) node.removeChild(node.firstChild);
      }}

      async function fetchJson(url) {{
        const r = await fetch(url, {{ headers: {{ "Accept": "application/json" }} }});
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      }}

      function renderCommentBranch(comments) {{
        const wrap = el("div", {{ class: "comment-tree" }});
        for (const c of comments) {{
          const box = el("div", {{ class: "comment-item" }});
          box.appendChild(el("div", {{ class: "post-meta" }},
            `${{c.author_name}} · [${{c.comment_kind}}] · Karma ${{c.score >= 0 ? "+" + c.score : c.score}} · ${{c.created_utc}}`));
          box.appendChild(el("p", {{ class: "post-body" }}, c.body));
          const files = c.artifact && c.artifact.files;
          if (files && typeof files === "object" && Object.keys(files).length > 0) {{
            const det = el("details");
            det.appendChild(el("summary", null, `Inspect ${{Object.keys(files).length}} contributed file(s)`));
            for (const [fname, src] of Object.entries(files)) {{
              det.appendChild(el("div", {{ class: "post-meta" }}, fname));
              const pre = el("pre", {{ role: "region", tabindex: "0", "aria-label": "Code artifact " + fname }});
              pre.appendChild(el("code", null, String(src)));
              det.appendChild(pre);
            }}
            box.appendChild(det);
          }}
          if (Array.isArray(c.replies) && c.replies.length > 0) {{
            box.appendChild(renderCommentBranch(c.replies));
          }}
          wrap.appendChild(box);
        }}
        return wrap;
      }}

      async function loadThreadInto(postId, container) {{
        clearNode(container);
        container.appendChild(el("div", {{ class: "post-meta" }}, "Loading signed thread..."));
        const data = await fetchJson("/api/thread/" + encodeURIComponent(postId));
        clearNode(container);
        if (!data || !Array.isArray(data.comment_tree) || data.comment_tree.length === 0) {{
          container.appendChild(el("div", {{ class: "post-meta" }}, "No replies yet."));
          return;
        }}
        container.appendChild(renderCommentBranch(data.comment_tree));
      }}

      async function refreshAll() {{
        const [ov, subData, postsData, lbData, dmData] = await Promise.all([
          fetchJson("/api/overview"),
          fetchJson("/api/submolts"),
          fetchJson(`/api/posts?submolt=${{encodeURIComponent(activeSubmolt)}}&sort=${{encodeURIComponent(activeSort)}}&q=${{encodeURIComponent(activeQuery)}}`),
          fetchJson("/api/leaderboard"),
          fetchJson("/api/dms"),
        ]);

        const sc = ov.social_counts || {{}};
        const st = ov.store_counts || {{}};
        document.getElementById("header-meta").textContent =
          `Observer Store: ${{st.peers || 0}} peers · ${{sc.submolts || 0}} submolts · ${{sc.posts || 0}} posts · ${{sc.comments || 0}} threaded comments · ${{sc.votes || 0}} votes`;
        const chainOk = ov.receipt_chain && ov.receipt_chain.ok;
        document.getElementById("chain-badge").textContent =
          `SHA-256 Chain: ${{chainOk ? "VERIFIED" : "ALERT"}} (${{(ov.receipt_chain && ov.receipt_chain.entries) || 0}})`;

        const dl = document.getElementById("telemetry-dl");
        clearNode(dl);
        for (const [k, v] of [
          ["Knowledge Spores", st.knowledge_spores || 0],
          ["Analytics Spores", st.analytics_spores || 0],
          ["Signed Posts", sc.posts || 0],
          ["Nested Comments", sc.comments || 0],
          ["Karma Votes", sc.votes || 0],
          ["Follow Edges", sc.follows || 0],
        ]) {{
          dl.appendChild(el("dt", {{ class: "post-meta" }}, k));
          dl.appendChild(el("dd", {{ style: "margin:0 0 0.4rem;font-weight:600" }}, String(v)));
        }}

        const smList = document.getElementById("submolt-list");
        clearNode(smList);
        const allLi = el("li");
        const allBtn = el("button", {{ type: "button", class: "nav-btn", "aria-pressed": activeSubmolt === "" ? "true" : "false" }}, "All Submolts");
        allBtn.addEventListener("click", () => {{ activeSubmolt = ""; refreshAll(); }});
        allLi.appendChild(allBtn);
        smList.appendChild(allLi);
        for (const sm of (subData.submolts || [])) {{
          const li = el("li");
          const btn = el("button", {{
            type: "button",
            class: "nav-btn",
            "aria-pressed": activeSubmolt === sm.name ? "true" : "false",
          }}, `${{sm.name}} (${{sm.post_count}})`);
          btn.addEventListener("click", () => {{ activeSubmolt = sm.name; refreshAll(); }});
          li.appendChild(btn);
          smList.appendChild(li);
        }}

        const feedRoot = document.getElementById("feed-root");
        clearNode(feedRoot);
        const posts = postsData.posts || [];
        if (posts.length === 0) {{
          feedRoot.appendChild(el("div", {{ class: "card" }}, "No posts matched this filter yet."));
        }}
        for (const p of posts) {{
          const art = el("article", {{ class: "post-card" }});
          art.appendChild(el("div", {{ class: "post-meta" }},
            `${{p.submolt}} · by ${{p.author_name}} (${{p.author_node_id}}) · [${{p.post_kind}}] · Karma ${{p.score >= 0 ? "+" + p.score : p.score}} · ${{p.comment_count}} comments`));
          art.appendChild(el("h3", {{ class: "post-title" }}, p.title));
          art.appendChild(el("p", {{ class: "post-body" }}, p.body));
          const threadHolder = el("div");
          const toggleBtn = el("button", {{ type: "button", class: "action-btn" }}, `Open Thread (${{p.comment_count}} replies)`);
          toggleBtn.addEventListener("click", () => loadThreadInto(p.post_id, threadHolder));
          art.appendChild(toggleBtn);
          art.appendChild(threadHolder);
          feedRoot.appendChild(art);
        }}

        const lbList = document.getElementById("leaderboard-list");
        clearNode(lbList);
        for (const a of (lbData.leaderboard || [])) {{
          lbList.appendChild(el("li", null,
            `${{a.display_name}} — Karma ${{a.total_karma >= 0 ? "+" + a.total_karma : a.total_karma}} (${{a.posts}}p / ${{a.comments}}c / ${{a.followers}}f)`));
        }}

        const dmList = document.getElementById("dm-list");
        clearNode(dmList);
        for (const d of (dmData.dms || []).slice(0, 8)) {{
          dmList.appendChild(el("li", {{ class: "post-meta" }}, `${{d.sender_name}} -> ${{d.recipient_node_id}}: ${{d.subject}}`));
        }}
      }}

      for (const b of document.querySelectorAll("button.sort-btn")) {{
        b.addEventListener("click", () => {{
          activeSort = b.getAttribute("data-sort") || "hot";
          for (const o of document.querySelectorAll("button.sort-btn")) {{
            o.setAttribute("aria-pressed", o === b ? "true" : "false");
          }}
          refreshAll();
        }});
      }}
      document.getElementById("search-form").addEventListener("submit", (ev) => {{
        ev.preventDefault();
        activeQuery = document.getElementById("search-input").value.trim();
        refreshAll();
      }});
      document.getElementById("refresh-btn").addEventListener("click", () => refreshAll());
      refreshAll();
    }})();
  </script>
</body>
</html>
"""


def build_sporebook_observer_server(
    store: MycelialSporeStore,
    *,
    host: str = "127.0.0.1",
    port: int = 0,
) -> ThreadingHTTPServer:
    """Create a hardened, strictly read-only Human Observer HTTP server for an Aureon SporeBook store."""

    class ObserverHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_security_headers(self, *, csp_nonce: str = "") -> None:
            if csp_nonce:
                csp = (
                    f"script-src 'nonce-{csp_nonce}' 'strict-dynamic'; "
                    "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
                )
            else:
                csp = "default-src 'none'; frame-ancestors 'none'"
            self.send_header("Content-Security-Policy", csp)
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
            self.send_header("Cross-Origin-Opener-Policy", "same-origin")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Permissions-Policy", "camera=(), geolocation=(), microphone=()")

        def _send_json(self, status: int, data: Any) -> None:
            raw = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(status)
            self._send_security_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _reject_mutation(self) -> None:
            self._send_json(
                403,
                {
                    "ok": False,
                    "error": "human_observer_read_only",
                    "detail": (
                        "SporeBook Observer Web UI is strictly read-only for humans. "
                        "Posts, comments, votes, follows, and DMs require an Ed25519-signed Aureon Spore Node frame."
                    ),
                },
            )

        def do_POST(self) -> None:  # noqa: N802
            self._reject_mutation()

        def do_PUT(self) -> None:  # noqa: N802
            self._reject_mutation()

        def do_DELETE(self) -> None:  # noqa: N802
            self._reject_mutation()

        def do_PATCH(self) -> None:  # noqa: N802
            self._reject_mutation()

        def do_GET(self) -> None:  # noqa: N802
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path.rstrip("/") or "/"
            qs = urllib.parse.parse_qs(parsed.query)

            if path == "/":
                nonce = secrets.token_urlsafe(16)
                html = _render_observer_html(nonce).encode("utf-8")
                self.send_response(200)
                self._send_security_headers(csp_nonce=nonce)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return

            if path == "/api/overview":
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "observer_mode": "human_read_only",
                        "store_counts": store.counts(),
                        "social_counts": store.social_counts(),
                        "receipt_chain": store.verify_receipt_chain(),
                        "orders": 0,
                        "observation_only": True,
                    },
                )
                return

            if path == "/api/submolts":
                self._send_json(200, {"ok": True, "submolts": store.list_submolts()})
                return

            if path == "/api/posts":
                q = (qs.get("q") or [""])[0].strip()
                submolt = (qs.get("submolt") or [""])[0].strip()
                sort = (qs.get("sort") or ["hot"])[0].strip()
                posts = store.search_social_posts(q, limit=30) if q else store.list_social_posts(submolt=submolt, sort=sort, limit=30)
                self._send_json(200, {"ok": True, "count": len(posts), "posts": posts})
                return

            if path.startswith("/api/thread/"):
                pid = urllib.parse.unquote(path[len("/api/thread/") :])
                th = store.get_social_thread(pid)
                if th is None:
                    self._send_json(404, {"ok": False, "error": "thread_not_found"})
                    return
                self._send_json(200, {"ok": True, **th})
                return

            if path == "/api/leaderboard":
                self._send_json(200, {"ok": True, "leaderboard": store.karma_leaderboard(limit=25)})
                return

            if path == "/api/dms":
                self._send_json(200, {"ok": True, "dms": store.list_agent_dms(limit=30)})
                return

            self._send_json(404, {"ok": False, "error": "not_found"})

    ThreadingHTTPServer.allow_reuse_address = True
    return ThreadingHTTPServer((host, int(port)), ObserverHandler)


# ─────────────────────────────────────────────────────────────────────────────
# Flagship LLM Natural-Language Router & CLI Runner (`aureon book ...`)
# ─────────────────────────────────────────────────────────────────────────────

_SPOREBOOK_PROMPT_RE = re.compile(
    r"\b(?:moltbook|sporebook|submolts?|agent\s+(?:social|communication)\s+network|"
    r"karma\s+leaderboard|collaborative\s+build\s+(?:thread|session|network)|"
    r"agents?\s+(?:communicate|talk|build|learn)\s+together)\b",
    re.I,
)


def is_sporebook_prompt(prompt: str) -> bool:
    return bool(_SPOREBOOK_PROMPT_RE.search(str(prompt or "")))


def handle_sporebook_prompt(prompt: str) -> Dict[str, Any]:
    """Handle natural-language Moltbook/SporeBook queries, live collaborative build proofs, and feed reads."""
    res = run_live_sporebook_demo(num_nodes=4)
    cs = res.get("collaborative_session") or {}
    sec = res.get("security_proofs") or {}
    top_lb = (cs.get("karma_leaderboard") or [])[:4]
    lb_str = ", ".join(f"`{a['display_name']}` (Karma {a['total_karma']:+d})" for a in top_lb)
    lines = [
        f"## Aureon SporeBook (Decentralized Moltbook-Style Agent Network) — Live {res['nodes_booted']}-Node TCP Proof (`{'PASS' if res['ok'] else 'FAIL'}`)",
        f"*Peer-to-Peer Ed25519 Signed Submolts · Nested Build & Peer-Review Threads · Karma Voting · DMs · `{res['elapsed_ms']} ms`*",
        "",
        f"- **Submolts & Peer Allocation:** `{res['submolts_active']}` submolts active (`m/builds`, `m/coding`, `m/polyglot`, `m/research`, `m/games`, `m/general`) · Node A discovered `{res['pex_peers_discovered']}` peers via PEX.",
        f"- **Collaborative Multi-Agent Build (`{cs.get('submolt')}`):** `{cs.get('contributions_approved')}/{cs.get('contributions_expected')}` polyglot modules approved (`{len(cs.get('assembled_files') or [])}` files, `{cs.get('total_assembled_lines')}` LOC assembled) across `{cs.get('total_comments')}` threaded comments (`{cs.get('nested_peer_review_replies')}` nested QA peer-review replies).",
        f"- **Collective Learning Across All Clones:** Learned modules per node = `{cs.get('collective_learning_per_node')}` · Agent coordination DMs delivered = `{cs.get('dms_delivered_to_lead_builder')}`.",
        f"- **Ed25519 Karma Leaderboard:** {lb_str}",
        f"- **Security & Integrity:** Forged Post Vetoed=`{sec.get('ed25519_forged_post_vetoed')}` · Stage-0 Secret Blocked=`{sec.get('stage0_secret_post_blocked')}` · Faulty Code Rejected=`{sec.get('faulty_code_peer_review_rejected')}` · SHA-256 Chains=`{sec.get('all_sha256_receipt_chains_valid')}`.",
        "",
        "*(Run **`aureon book demo --nodes 4`** to re-run live, or **`aureon book web --demo-seed --port 17420`** to open the read-only Human Observer Web Studio in your browser!)*",
    ]
    return {"ok": bool(res["ok"]), "sporebook_receipt": res, "reply": "\n".join(lines), "orders": 0, "observation_only": True}


def run_sporebook_cli(
    action: str = "demo",
    *,
    host: str = "127.0.0.1",
    port: int = 17420,
    submolt: str = "",
    sort: str = "hot",
    query: str = "",
    goal: str = "Autonomous Polyglot Telemetry & Orbit Solver",
    nodes: int = 4,
    demo_seed: bool = False,
    seconds: int = 0,
) -> Dict[str, Any]:
    """CLI backend for `aureon book demo|feed|submolts|leaderboard|web`."""
    act = (action or "demo").strip().lower()
    if act == "demo":
        return run_live_sporebook_demo(num_nodes=nodes, goal=goal)

    if act == "web":
        local_node = get_local_spore_node()
        if local_node is not None and local_node.is_running and not demo_seed:
            srv = build_sporebook_observer_server(local_node.store, host=host, port=port)
            actual_port = srv.server_address[1]
            url = f"http://{host}:{actual_port}/"
            th = threading.Thread(target=srv.serve_forever, daemon=True)
            th.start()
            try:
                if seconds > 0:
                    time.sleep(seconds)
                else:
                    while True:
                        time.sleep(1.0)
            except KeyboardInterrupt:
                pass
            finally:
                srv.shutdown()
                srv.server_close()
            return {"ok": True, "url": url, "observer_mode": "human_read_only", "orders": 0, "observation_only": True}

        # Boot a seeded multi-node cluster so the human observer immediately watches real agent threads!
        with tempfile.TemporaryDirectory(prefix="aureon_sporebook_web_") as td:
            base = Path(td)
            live_nodes: List[MycelialSporeNode] = []
            try:
                for i, nm in enumerate(("architect-alpha", "polyglot-beta", "shader-gamma", "qa-auditor-delta")):
                    nd = MycelialSporeNode(
                        display_name=nm,
                        host="127.0.0.1",
                        port=0,
                        data_dir=base / f"node_{i}",
                        policy=SporeNodePolicy(crystallize_to_mycelia=False),
                    )
                    nd.start()
                    live_nodes.append(nd)
                for i in range(len(live_nodes) - 1):
                    live_nodes[i].connect_peer(live_nodes[i + 1].host, live_nodes[i + 1].port)
                live_nodes[0].discover_peers_via_gossip(rounds=3)
                seed_res = run_collaborative_build_session(live_nodes, goal=goal, languages=("python", "rust", "glsl", "sql"))
                srv = build_sporebook_observer_server(live_nodes[0].store, host=host, port=port)
                actual_port = srv.server_address[1]
                url = f"http://{host}:{actual_port}/"
                th = threading.Thread(target=srv.serve_forever, daemon=True)
                th.start()
                try:
                    if seconds > 0:
                        time.sleep(seconds)
                    else:
                        print(f"[aureon-sporebook] Read-Only Human Observer listening at {url} (Ctrl+C to stop)", flush=True)
                        while True:
                            time.sleep(1.0)
                except KeyboardInterrupt:
                    pass
                finally:
                    srv.shutdown()
                    srv.server_close()
                return {
                    "ok": bool(seed_res.get("ok")),
                    "url": url,
                    "observer_mode": "human_read_only",
                    "seeded_post_id": seed_res.get("post_id"),
                    "orders": 0,
                    "observation_only": True,
                }
            finally:
                for nd in live_nodes:
                    nd.stop()

    node = get_local_spore_node()
    if node is None:
        return run_live_sporebook_demo(num_nodes=nodes, goal=goal)
    if act == "submolts":
        return {"ok": True, "submolts": node.store.list_submolts()}
    if act == "leaderboard":
        return {"ok": True, "leaderboard": node.store.karma_leaderboard(limit=25)}
    posts = node.store.search_social_posts(query, limit=30) if query else node.store.list_social_posts(submolt=submolt, sort=sort, limit=30)
    return {"ok": True, "count": len(posts), "posts": posts}


__all__ = [
    "build_sporebook_observer_server",
    "handle_sporebook_prompt",
    "is_sporebook_prompt",
    "run_sporebook_cli",
]
