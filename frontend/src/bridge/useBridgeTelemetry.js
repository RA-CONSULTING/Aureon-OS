import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { BRIDGE_ENDPOINTS, IS_NGINX_GATEWAY } from "./bridgeConfig";

const FETCH_TIMEOUT_MS = 18000;
const MAX_EEG_FRAMES = 90;
const MAX_FIREHOSE = 120;

async function fetchJsonTimed(url, options = {}, timeoutMs = FETCH_TIMEOUT_MS) {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  const started = performance.now();
  try {
    const res = await fetch(url, { cache: "no-store", ...options, signal: controller.signal });
    const latencyMs = Math.round(performance.now() - started);
    const contentType = res.headers.get("content-type") || "";
    const text = await res.text();
    let data = null;
    if (contentType.includes("application/json") || text.trim().startsWith("{") || text.trim().startsWith("[")) {
      try {
        data = JSON.parse(text);
      } catch {
        data = null;
      }
    } else if (text.includes("data:")) {
      // Streamable HTTP SSE single-event envelope fallback
      const lines = text.split(/\r?\n/).filter((l) => l.startsWith("data:"));
      for (let i = lines.length - 1; i >= 0; i -= 1) {
        const raw = lines[i].slice(5).trim();
        if (!raw) continue;
        try {
          data = JSON.parse(raw);
          break;
        } catch {
          // try earlier line
        }
      }
    }
    return { ok: res.ok, httpCode: res.status, latencyMs, data, rawText: text };
  } catch (err) {
    return {
      ok: false,
      httpCode: 0,
      latencyMs: Math.round(performance.now() - started),
      data: null,
      error: err instanceof Error ? err.message : "network_error",
    };
  } finally {
    window.clearTimeout(timer);
  }
}

function parseMcpToolJson(rpcResponse) {
  const content = rpcResponse?.result?.content;
  if (Array.isArray(content)) {
    for (const item of content) {
      if (typeof item?.text === "string") {
        try {
          return JSON.parse(item.text);
        } catch {
          return { text: item.text };
        }
      }
    }
  }
  return rpcResponse?.result ?? null;
}

export function useBridgeTelemetry() {
  const [ledger, setLedger] = useState(() => {
    const init = {};
    for (const ep of BRIDGE_ENDPOINTS) {
      init[ep.id] = {
        ...ep,
        status: "idle",
        httpCode: null,
        latencyMs: null,
        updatedAt: null,
        data: null,
        error: null,
      };
    }
    return init;
  });

  const [sseOrganism, setSseOrganism] = useState({ connected: false, count: 0, lastAt: null, snapshot: null });
  const [sseEeg, setSseEeg] = useState({ connected: false, count: 0, lastAt: null, frames: [] });
  const [wsState, setWsState] = useState({ status: "connecting", messages: 0, lastError: null });
  const [focusFrame, setFocusFrame] = useState(null);
  const [focusReceipts, setFocusReceipts] = useState([]);
  const [focusChainValid, setFocusChainValid] = useState(null);
  const [focusTransport, setFocusTransport] = useState("connecting");
  const [firehose, setFirehose] = useState([]);
  const [mcpState, setMcpState] = useState({
    connected: false,
    serverInfo: null,
    toolsCount: 0,
    tools: [],
    aurisNodes: null,
    exchangesGate: null,
    lastSync: null,
    error: null,
  });
  const [lastMutationReceipt, setLastMutationReceipt] = useState(null);

  const mountedRef = useRef(true);
  const wsRef = useRef(null);
  const wsRetryTimerRef = useRef(null);
  const focusSseRef = useRef(null);
  const rpcIdRef = useRef(1);
  const seenThoughtIdsRef = useRef(new Set());
  const seenReceiptIdsRef = useRef(new Set());
  const pollingCoreRef = useRef(false);
  const pollingSecRef = useRef(false);

  const ingestFocusPayload = useCallback((payload, transportLabel) => {
    if (!mountedRef.current || !payload || typeof payload !== "object") return;
    if (payload.type === "ui.focus_init") {
      if (payload.frame && typeof payload.frame === "object") {
        setFocusFrame(payload.frame);
      }
      if (Array.isArray(payload.receipts)) {
        seenReceiptIdsRef.current = new Set(payload.receipts.map((r) => r.receipt_id).filter(Boolean));
        setFocusReceipts(payload.receipts.slice(-64));
      }
      if (typeof payload.receipt_chain_valid === "boolean") {
        setFocusChainValid(payload.receipt_chain_valid);
      }
      if (transportLabel) setFocusTransport(transportLabel);
      return;
    }
    const frame = payload.type === "ui.focus_frame" ? payload : payload.frame;
    if (frame && typeof frame === "object") {
      setFocusFrame(frame);
      if (transportLabel) setFocusTransport(transportLabel);
      const r = frame.latest_receipt;
      if (r && r.receipt_id && !seenReceiptIdsRef.current.has(r.receipt_id)) {
        seenReceiptIdsRef.current.add(r.receipt_id);
        setFocusReceipts((prev) => [...prev, r].slice(-64));
      }
    }
    if (Array.isArray(payload.receipts) && payload.receipts.length > 0) {
      for (const r of payload.receipts) {
        if (r?.receipt_id) seenReceiptIdsRef.current.add(r.receipt_id);
      }
      setFocusReceipts(payload.receipts.slice(-64));
    }
    if (typeof payload.receipt_chain_valid === "boolean") {
      setFocusChainValid(payload.receipt_chain_valid);
    }
  }, []);

  const updateLedgerBatch = useCallback((updates) => {
    if (!mountedRef.current || updates.length === 0) return;
    setLedger((prev) => {
      const next = { ...prev };
      for (const u of updates) {
        next[u.id] = { ...next[u.id], ...u };
      }
      return next;
    });
  }, []);

  const appendFirehose = useCallback((entries) => {
    if (!mountedRef.current || !Array.isArray(entries) || entries.length === 0) return;
    const fresh = [];
    for (const entry of entries) {
      const key = String(entry.id || `${entry.source}-${entry.timestamp}-${entry.topic}-${entry.message}`);
      if (seenThoughtIdsRef.current.has(key)) continue;
      seenThoughtIdsRef.current.add(key);
      fresh.push({ ...entry, _key: key });
    }
    if (fresh.length === 0) return;
    setFirehose((prev) => [...fresh, ...prev].slice(0, MAX_FIREHOSE));
  }, []);

  const pollEndpoints = useCallback(
    async (endpoints) => {
      const batchSize = 3;
      for (let i = 0; i < endpoints.length; i += batchSize) {
        const slice = endpoints.slice(i, i + batchSize);
        const results = await Promise.all(
          slice.map(async (ep) => {
            const now = new Date().toISOString();
            if (IS_NGINX_GATEWAY && ep.port === "8787") {
              return {
                id: ep.id,
                status: "honest_unavailable",
                httpCode: null,
                latencyMs: 0,
                updatedAt: now,
                data: null,
                error: "public_space_loopback_isolated",
              };
            }
            const timeoutMs =
              ep.id === "s_cognition" ? 35000 : ep.id === "o_terminal_state" ? 25000 : FETCH_TIMEOUT_MS;
            const res = await fetchJsonTimed(ep.proxyPath, {}, timeoutMs);
            let status = "offline";
            let errMsg = res.ok ? null : res.error || (res.httpCode ? `HTTP ${res.httpCode}` : "offline");
            if (res.ok && res.data !== null) {
              status = res.data?.available === false ? "honest_unavailable" : "live";
            } else if (res.httpCode === 503 && res.data) {
              status = "honest_unavailable";
            } else if (IS_NGINX_GATEWAY && (res.httpCode === 401 || res.httpCode === 403)) {
              status = "honest_unavailable";
              errMsg = "public_space_protected";
            }
            return {
              id: ep.id,
              status,
              httpCode: res.httpCode,
              latencyMs: res.latencyMs,
              updatedAt: now,
              data: res.data,
              error: errMsg,
            };
          })
        );
        if (!mountedRef.current) return;
        updateLedgerBatch(results);

        const busEntry = results.find((u) => u.id === "o_cog_bus");
        if (busEntry?.data) {
          const items = busEntry.data.recent || busEntry.data.events || busEntry.data.messages || [];
          if (Array.isArray(items) && items.length > 0) {
            appendFirehose(
              items.slice(-20).map((it, idx) => ({
                id: it.id || `op-bus-${it.ts || it.timestamp || idx}-${it.topic || ""}`,
                source: ":8790",
                topic: it.topic || it.channel || "cognition.bus",
                message: typeof it.summary === "string" ? it.summary : JSON.stringify(it.payload || it).slice(0, 180),
                timestamp: it.timestamp || it.ts || busEntry.updatedAt,
              }))
            );
          }
        }
        const focusEntry = results.find((u) => u.id === "s_focus_state");
        if (focusEntry?.data?.frame) {
          ingestFocusPayload(focusEntry.data, null);
        }
      }
    },
    [appendFirehose, ingestFocusPayload, updateLedgerBatch]
  );

  const syncMcp = useCallback(async () => {
    const now = new Date().toISOString();
    if (IS_NGINX_GATEWAY) {
      updateLedgerBatch(
        ["mcp_initialize", "mcp_tools_list", "mcp_auris_nodes", "mcp_exchanges_gate"].map((id) => ({
          id,
          status: "honest_unavailable",
          httpCode: null,
          latencyMs: 0,
          updatedAt: now,
          data: null,
          error: "public_space_loopback_isolated",
        }))
      );
      if (mountedRef.current) {
        setMcpState((prev) => ({
          ...prev,
          connected: false,
          error: "public_space_loopback_isolated",
          lastSync: now,
        }));
      }
      return;
    }
    const rpcCall = async (method, params) => {
      const id = rpcIdRef.current++;
      return fetchJsonTimed("/mcp-public", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json, text/event-stream",
        },
        body: JSON.stringify({ jsonrpc: "2.0", id, method, params }),
      });
    };

    const initRes = await rpcCall("initialize", {
      protocolVersion: "2025-03-26",
      capabilities: {},
      clientInfo: { name: "aureon-ship-bridge-v2.3", version: "2.3.0" },
    });

    if (!initRes.ok || !initRes.data?.result) {
      const errMsg = initRes.error || (initRes.httpCode ? `HTTP ${initRes.httpCode}` : "mcp_offline");
      updateLedgerBatch(
        ["mcp_initialize", "mcp_tools_list", "mcp_auris_nodes", "mcp_exchanges_gate"].map((id) => ({
          id,
          status: "offline",
          httpCode: initRes.httpCode,
          latencyMs: initRes.latencyMs,
          updatedAt: now,
          data: null,
          error: errMsg,
        }))
      );
      if (mountedRef.current) {
        setMcpState((prev) => ({ ...prev, connected: false, error: errMsg, lastSync: now }));
      }
      return;
    }

    const [listRes, aurisRes, gateRes] = await Promise.all([
      rpcCall("tools/list", {}),
      rpcCall("tools/call", { name: "auris_nodes", arguments: {} }),
      rpcCall("tools/call", { name: "exchanges_gate", arguments: {} }),
    ]);

    const tools = Array.isArray(listRes.data?.result?.tools) ? listRes.data.result.tools : [];
    const aurisIsErr = Boolean(aurisRes.data?.result?.isError);
    const gateIsErr = Boolean(gateRes.data?.result?.isError);
    const aurisParsed = parseMcpToolJson(aurisRes.data);
    const gateParsed = parseMcpToolJson(gateRes.data);

    updateLedgerBatch([
      {
        id: "mcp_initialize",
        status: "live",
        httpCode: initRes.httpCode,
        latencyMs: initRes.latencyMs,
        updatedAt: now,
        data: initRes.data.result,
        error: null,
      },
      {
        id: "mcp_tools_list",
        status: listRes.ok ? "live" : "offline",
        httpCode: listRes.httpCode,
        latencyMs: listRes.latencyMs,
        updatedAt: now,
        data: { count: tools.length, tools: tools.map((t) => ({ name: t.name, description: t.description })) },
        error: listRes.ok ? null : listRes.error || `HTTP ${listRes.httpCode}`,
      },
      {
        id: "mcp_auris_nodes",
        status: aurisRes.ok && aurisParsed ? (aurisIsErr ? "honest_unavailable" : "live") : "offline",
        httpCode: aurisRes.httpCode,
        latencyMs: aurisRes.latencyMs,
        updatedAt: now,
        data: aurisParsed,
        error: aurisIsErr ? aurisParsed?.text || "pin_mismatch" : aurisRes.ok ? null : aurisRes.error || `HTTP ${aurisRes.httpCode}`,
      },
      {
        id: "mcp_exchanges_gate",
        status: gateRes.ok && gateParsed ? (gateIsErr ? "honest_unavailable" : "live") : "offline",
        httpCode: gateRes.httpCode,
        latencyMs: gateRes.latencyMs,
        updatedAt: now,
        data: gateParsed,
        error: gateIsErr ? gateParsed?.text || "mcp_error" : gateRes.ok ? null : gateRes.error || `HTTP ${gateRes.httpCode}`,
      },
    ]);

    if (mountedRef.current) {
      setMcpState({
        connected: true,
        serverInfo: initRes.data.result.serverInfo || null,
        instructions: initRes.data.result.instructions || null,
        toolsCount: tools.length,
        tools,
        aurisNodes: aurisParsed,
        exchangesGate: gateParsed,
        lastSync: now,
        error: null,
      });
    }
  }, [updateLedgerBatch]);

  const coreEndpoints = useMemo(() => {
    const priorityOrder = [
      "f_full_coverage",
      "f_solar_auris",
      "f_fluid_wave",
      "f_fusion_console",
      "o_release_ledger",
      "o_switchboard",
      "o_action_status",
      "o_seat_orca",
      "f_eeg_verify",
      "f_genome_verify",
      "f_council_ledger",
    ];
    const core = BRIDGE_ENDPOINTS.filter((e) => e.tier === "core" && e.id !== "s_cognition");
    return core.sort((a, b) => {
      const ia = priorityOrder.indexOf(a.id);
      const ib = priorityOrder.indexOf(b.id);
      return (ia === -1 ? 999 : ia) - (ib === -1 ? 999 : ib);
    });
  }, []);
  const slowStackEndpoints = useMemo(() => BRIDGE_ENDPOINTS.filter((e) => e.id === "s_cognition"), []);
  const secondaryEndpoints = useMemo(() => BRIDGE_ENDPOINTS.filter((e) => e.tier === "secondary"), []);

  const connectSseStreams = useCallback(() => {
    const orgStreamUrl = IS_NGINX_GATEWAY ? "/api/organism/stream" : "/frontier-api/api/organism/stream";
    const esOrg = new EventSource(orgStreamUrl);
    esOrg.onopen = () => {
      if (mountedRef.current) setSseOrganism((p) => ({ ...p, connected: true }));
    };
    esOrg.onmessage = (evt) => {
      if (!mountedRef.current) return;
      try {
        const parsed = JSON.parse(evt.data);
        const now = new Date().toISOString();
        setSseOrganism((p) => ({ connected: true, count: p.count + 1, lastAt: now, snapshot: parsed }));
        updateLedgerBatch([
          {
            id: "f_organism_state",
            status: "live",
            httpCode: 200,
            latencyMs: 0,
            updatedAt: now,
            data: parsed,
            error: null,
          },
        ]);
        const recent = parsed?.thoughtBus?.recent;
        if (Array.isArray(recent) && recent.length > 0) {
          appendFirehose(
            recent.slice(0, 12).map((t) => ({
              id: t.id,
              source: ":3000 SSE",
              topic: t.topic || "thought.bus",
              message: t.summary || t.message || "",
              timestamp: t.timestamp || now,
            }))
          );
        }
      } catch {
        // ignore malformed SSE chunk
      }
    };
    esOrg.onerror = () => {
      if (mountedRef.current) setSseOrganism((p) => ({ ...p, connected: false }));
    };

    const eegStreamUrl = IS_NGINX_GATEWAY ? "/api/eeg/stream" : "/frontier-api/api/eeg/stream";
    const esEeg = new EventSource(eegStreamUrl);
    esEeg.onopen = () => {
      if (mountedRef.current) setSseEeg((p) => ({ ...p, connected: true }));
    };
    esEeg.onmessage = (evt) => {
      if (!mountedRef.current) return;
      try {
        const parsed = JSON.parse(evt.data);
        const frame = parsed?.frame || parsed;
        if (frame && typeof frame === "object") {
          setSseEeg((p) => ({
            connected: true,
            count: p.count + 1,
            lastAt: new Date().toISOString(),
            frames: [...p.frames, frame].slice(-MAX_EEG_FRAMES),
          }));
        }
      } catch {
        // ignore malformed EEG frame
      }
    };
    esEeg.onerror = () => {
      if (mountedRef.current) setSseEeg((p) => ({ ...p, connected: false }));
    };

    return () => {
      esOrg.close();
      esEeg.close();
    };
  }, [appendFirehose, updateLedgerBatch]);

  const sseCleanupRef = useRef(null);

  const runCorePoll = useCallback(async () => {
    if (pollingCoreRef.current) return;
    pollingCoreRef.current = true;
    try {
      await pollEndpoints(coreEndpoints);
    } finally {
      pollingCoreRef.current = false;
    }
  }, [coreEndpoints, pollEndpoints]);

  const runSecondaryPoll = useCallback(async () => {
    if (pollingSecRef.current) return;
    pollingSecRef.current = true;
    try {
      await pollEndpoints(secondaryEndpoints);
    } finally {
      pollingSecRef.current = false;
    }
  }, [pollEndpoints, secondaryEndpoints]);

  const runBootSequence = useCallback(async () => {
    await runCorePoll();
    if (!mountedRef.current) return;
    await syncMcp();
    if (!mountedRef.current) return;
    await runSecondaryPoll();
    if (!mountedRef.current) return;
    await pollEndpoints(slowStackEndpoints);
  }, [pollEndpoints, runCorePoll, runSecondaryPoll, slowStackEndpoints, syncMcp]);

  const connectFocusSseFallback = useCallback(() => {
    if (focusSseRef.current) {
      try {
        focusSseRef.current.close();
      } catch {
        // ignore
      }
      focusSseRef.current = null;
    }
    const url = IS_NGINX_GATEWAY ? "/api/focus/stream" : "/stack-api/api/focus/stream";
    try {
      const es = new EventSource(url);
      focusSseRef.current = es;
      es.onmessage = (evt) => {
        if (!mountedRef.current) return;
        try {
          const parsed = JSON.parse(evt.data);
          ingestFocusPayload(parsed, "sse");
        } catch {
          // ignore malformed chunk
        }
      };
      es.onerror = () => {
        if (mountedRef.current) {
          setFocusTransport((cur) => (cur === "ws" ? cur : "offline"));
        }
      };
    } catch {
      if (mountedRef.current) setFocusTransport("offline");
    }
  }, [ingestFocusPayload]);

  const connectWs = useCallback(() => {
    if (wsRetryTimerRef.current) {
      window.clearTimeout(wsRetryTimerRef.current);
      wsRetryTimerRef.current = null;
    }
    if (wsRef.current) {
      try {
        wsRef.current.close();
      } catch {
        // ignore
      }
      wsRef.current = null;
    }
    if (IS_NGINX_GATEWAY) {
      setWsState({ status: "standby", messages: 0, lastError: "public_space_sse_mode" });
      connectFocusSseFallback();
      return;
    }
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const url = `${proto}//${window.location.host}/bridge-ws/command-stream`;
    setWsState((p) => ({ ...p, status: "connecting", lastError: null }));
    try {
      const ws = new WebSocket(url);
      wsRef.current = ws;
      ws.onopen = () => {
        if (!mountedRef.current) return;
        setWsState((p) => ({ ...p, status: "connected", lastError: null }));
        setFocusTransport("ws");
        if (focusSseRef.current) {
          try {
            focusSseRef.current.close();
          } catch {
            // ignore
          }
          focusSseRef.current = null;
        }
      };
      ws.onmessage = (evt) => {
        if (!mountedRef.current) return;
        setWsState((p) => ({ ...p, status: "connected", messages: p.messages + 1 }));
        try {
          const parsed = JSON.parse(evt.data);
          ingestFocusPayload(parsed, "ws");
          if (parsed?.type === "ui.focus_frame" && parsed?.latest_receipt?.receipt_id) {
            appendFirehose([
              {
                id: `focus-${parsed.latest_receipt.receipt_id}`,
                source: ":8787 FOCUS",
                topic: `ui.focus_frame.${parsed.station}`,
                message: parsed.rationale_strip || parsed.trigger || "",
                timestamp: parsed.ts_iso || new Date().toISOString(),
              },
            ]);
          }
        } catch {
          // ignore non-JSON WS message
        }
      };
      ws.onerror = () => {
        if (!mountedRef.current) return;
        setWsState((p) => ({ ...p, status: "offline", lastError: "WS endpoint unavailable on :8787" }));
        connectFocusSseFallback();
      };
      ws.onclose = () => {
        if (!mountedRef.current) return;
        setWsState((p) => ({ ...p, status: "offline" }));
        connectFocusSseFallback();
        wsRetryTimerRef.current = window.setTimeout(() => {
          if (mountedRef.current) connectWs();
        }, 6000);
      };
    } catch (err) {
      setWsState({ status: "offline", messages: 0, lastError: err instanceof Error ? err.message : "ws_error" });
      connectFocusSseFallback();
    }
  }, [appendFirehose, connectFocusSseFallback, ingestFocusPayload]);

  const sendGlobalHold = useCallback(
    async (action, reason = "operator_global_hold") => {
      const res = await fetchJsonTimed("/stack-api/api/focus/hold", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action,
          confirm: true,
          reason,
          actor: "ship_bridge_helm",
        }),
      });
      const receipt = {
        at: new Date().toISOString(),
        proxyPath: "/stack-api/api/focus/hold",
        ok: res.ok && res.data?.ok === true,
        httpCode: res.httpCode,
        data: res.data,
        error: res.error || null,
      };
      if (mountedRef.current) {
        setLastMutationReceipt(receipt);
        if (res.ok && res.data?.frame) {
          ingestFocusPayload(res.data, null);
        }
      }
      return receipt;
    },
    [ingestFocusPayload]
  );

  const reconnectAll = useCallback(() => {
    if (sseCleanupRef.current) {
      sseCleanupRef.current();
    }
    sseCleanupRef.current = connectSseStreams();
    connectWs();
    void runBootSequence();
  }, [connectSseStreams, connectWs, runBootSequence]);

  useEffect(() => {
    mountedRef.current = true;
    sseCleanupRef.current = connectSseStreams();
    connectWs();
    void runBootSequence();
    const coreInterval = window.setInterval(() => {
      if (!pollingCoreRef.current) void runCorePoll();
    }, 15000);
    const mcpInterval = window.setInterval(() => {
      if (!pollingCoreRef.current) void syncMcp();
    }, 25000);
    const secInterval = window.setInterval(() => {
      if (!pollingCoreRef.current && !pollingSecRef.current) void runSecondaryPoll();
    }, 30000);
    const slowInterval = window.setInterval(() => {
      if (!pollingCoreRef.current && !pollingSecRef.current) void pollEndpoints(slowStackEndpoints);
    }, 45000);

    return () => {
      mountedRef.current = false;
      window.clearInterval(coreInterval);
      window.clearInterval(secInterval);
      window.clearInterval(slowInterval);
      window.clearInterval(mcpInterval);
      if (wsRetryTimerRef.current) window.clearTimeout(wsRetryTimerRef.current);
      if (sseCleanupRef.current) sseCleanupRef.current();
      if (focusSseRef.current) {
        try {
          focusSseRef.current.close();
        } catch {
          // ignore
        }
      }
      if (wsRef.current) {
        try {
          wsRef.current.close();
        } catch {
          // ignore
        }
      }
    };
  }, [connectSseStreams, connectWs, pollEndpoints, runBootSequence, runCorePoll, runSecondaryPoll, slowStackEndpoints, syncMcp]);

  const executeGuardedAction = useCallback(
    async (mutationDef, body = {}) => {
      const res = await fetchJsonTimed(mutationDef.proxyPath, {
        method: mutationDef.method || "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const receipt = {
        at: new Date().toISOString(),
        proxyPath: mutationDef.proxyPath,
        ok: res.ok,
        httpCode: res.httpCode,
        data: res.data,
        error: res.error || null,
      };
      if (mountedRef.current) setLastMutationReceipt(receipt);
      const terminalEp = BRIDGE_ENDPOINTS.filter((e) => e.id === "o_terminal_state");
      void pollEndpoints([...coreEndpoints, ...terminalEp]);
      return receipt;
    },
    [coreEndpoints, pollEndpoints]
  );

  const summary = useMemo(() => {
    const list = Object.values(ledger);
    const liveCount = list.filter((e) => e.status === "live").length;
    const honestCount = list.filter((e) => e.status === "honest_unavailable").length;
    const byPort = {};
    for (const p of ["3000", "8787", "8790", "8077"]) {
      const sub = list.filter((e) => e.port === p);
      byPort[p] = {
        total: sub.length,
        live: sub.filter((e) => e.status === "live").length,
        online: sub.some((e) => e.status === "live" || e.status === "honest_unavailable"),
      };
    }
    return { total: list.length, liveCount, honestCount, byPort };
  }, [ledger]);

  const organism = sseOrganism.snapshot || ledger.f_organism_state?.data || null;
  const fullCoverage = ledger.f_full_coverage?.data || null;
  const solarAuris = ledger.f_solar_auris?.data || null;

  return {
    ledger,
    summary,
    organism,
    fullCoverage,
    solarAuris,
    sseOrganism,
    sseEeg,
    wsState,
    focusFrame,
    focusReceipts,
    focusChainValid,
    focusTransport,
    firehose,
    mcpState,
    lastMutationReceipt,
    reconnectAll,
    connectWs,
    syncMcp,
    executeGuardedAction,
    sendGlobalHold,
  };
}
