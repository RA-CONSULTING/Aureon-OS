import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  Eye,
  LayoutGrid,
  Lock,
  Radio,
  RefreshCw,
  Satellite,
  ShieldAlert,
  ShieldCheck,
  Unlock,
} from "lucide-react";
import { STATIONS, WORKSPACES, WORKSPACE_BY_ID } from "./bridge/bridgeConfig";
import { useBridgeTelemetry } from "./bridge/useBridgeTelemetry";
import { TwoStepArmControl, fmtNum, shortSha } from "./bridge/BridgePrimitives";
import { EvidenceReactorSpine } from "./bridge/EvidenceReactorSpine";
import { CryptographicAuditModal } from "./bridge/CryptographicAuditModal";
import { CatalogDrawer } from "./bridge/CatalogDrawer";
import { OrbitalObservatory3D } from "./bridge/OrbitalObservatory3D";
import { Station01Planetary } from "./bridge/workspaces/Station01Planetary";
import { Station02Cognition } from "./bridge/workspaces/Station02Cognition";
import { Station03MeshMarkets } from "./bridge/workspaces/Station03MeshMarkets";
import { Station04Governance } from "./bridge/workspaces/Station04Governance";
import { Station05SystemHub } from "./bridge/workspaces/Station05SystemHub";

/**
 * Aureon OS v2.3 Ship Bridge Console (/) — Mission-Grade HOTL Flight Deck.
 * Backend FocusDirector drives viewport focus via :8787 WebSocket/SSE ui.focus_frame packets.
 * Zero mock data · Zero outer scroll (h-screen w-screen overflow-hidden) · Zero form clutter.
 */
export default function AureonOSConsole() {
  const [workspace, setWorkspace] = useState("01");
  const [auditOpen, setAuditOpen] = useState(false);
  const [catalogOpen, setCatalogOpen] = useState(false);

  // HOTL Observer Posture state:
  //   autoFollow=true  -> AUTONOMOUS_WATCH (backend FocusDirector slews 3D camera + stations)
  //   autoFollow=false -> OBSERVER_INSPECT (decoupled camera; backend continues minting receipts)
  //   backend HARD_HOLD overrides into HARD_HOLD / VETO (HITL lockout)
  const [autoFollow, setAutoFollow] = useState(true);
  const [detachedAtReceiptCount, setDetachedAtReceiptCount] = useState(0);
  const [scrubIndex, setScrubIndex] = useState(null);

  const telemetry = useBridgeTelemetry();
  const {
    ledger,
    organism,
    summary,
    fullCoverage,
    solarAuris,
    sseOrganism,
    sseEeg,
    wsState,
    focusFrame,
    focusReceipts,
    focusTransport,
    mcpState,
    lastMutationReceipt,
    reconnectAll,
    sendGlobalHold,
  } = telemetry;
  const [dismissedReceiptAt, setDismissedReceiptAt] = useState(null);

  const backendHardHold = Boolean(
    focusFrame?.posture === "HARD_HOLD" ||
      focusFrame?.decision?.global_hold_active === true ||
      focusFrame?.decision?.hard_veto_active === true
  );
  const liveReceiptCount = focusFrame?.receipt_count ?? focusReceipts.length;

  const posture = backendHardHold ? "HARD_HOLD" : autoFollow ? "AUTONOMOUS_WATCH" : "OBSERVER_INSPECT";

  const backgroundReceiptDelta = !autoFollow
    ? Math.max(0, liveReceiptCount - detachedAtReceiptCount)
    : 0;

  const enterObserverInspect = useCallback(
    (receiptIdx = null) => {
      if (autoFollow) {
        setDetachedAtReceiptCount(liveReceiptCount);
        setAutoFollow(false);
      }
      if (typeof receiptIdx === "number") {
        setScrubIndex(receiptIdx);
      }
    },
    [autoFollow, liveReceiptCount]
  );

  const resumeAutonomousWatch = useCallback(() => {
    setAutoFollow(true);
    setScrubIndex(null);
    if (focusFrame?.workspace && WORKSPACE_BY_ID[focusFrame.workspace]) {
      setWorkspace(focusFrame.workspace);
    }
  }, [focusFrame?.workspace]);

  // Backend FocusDirector drives active station/workspace automatically in AUTONOMOUS_WATCH or HARD_HOLD
  useEffect(() => {
    if (!focusFrame?.workspace) return;
    if (!WORKSPACE_BY_ID[focusFrame.workspace]) return;
    if (backendHardHold || autoFollow) {
      setWorkspace(focusFrame.workspace);
    }
  }, [focusFrame?.workspace, focusFrame?.seq, autoFollow, backendHardHold]);

  // Global hotkeys: Ctrl/Cmd+K toggles CatalogDrawer; Escape closes overlays; Space decouples/re-locks camera
  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCatalogOpen((open) => !open);
        return;
      }
      if (e.key === "Escape") {
        setCatalogOpen(false);
        setAuditOpen(false);
        return;
      }
      if (e.code === "Space" && !catalogOpen && !auditOpen) {
        const tag = (e.target?.tagName || "").toUpperCase();
        if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || tag === "BUTTON" || tag === "A") {
          return;
        }
        e.preventDefault();
        if (autoFollow) {
          enterObserverInspect();
        } else {
          resumeAutonomousWatch();
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [autoFollow, auditOpen, catalogOpen, enterObserverInspect, resumeAutonomousWatch]);

  const activeWs = WORKSPACE_BY_ID[workspace] || WORKSPACES[0];
  const activeStation = activeWs.station;

  const inspectedReceipt = useMemo(() => {
    if (scrubIndex === null || !focusReceipts.length) return null;
    const clamped = Math.max(0, Math.min(focusReceipts.length - 1, scrubIndex));
    return focusReceipts[clamped] || null;
  }, [focusReceipts, scrubIndex]);

  const outerSolar = solarAuris?.outer_solar_system_observatory || fullCoverage?.outer_solar_system_observatory || null;
  const harmonics = solarAuris?.solar_system_harmonic_synthesis || fullCoverage?.solar_system_harmonic_synthesis || null;
  const kpParity = fullCoverage?.unified_kp_parity ?? null;
  const g5 = fullCoverage?.research_solar_telemetry?.hnc_gate_g5?.verdict ?? null;
  const sseLive = (sseOrganism.connected ? 1 : 0) + (sseEeg.connected ? 1 : 0);
  const switchFlags = (ledger.o_switchboard?.data?.groups || []).flatMap((g) => g.flags || []);
  const liveFlag = switchFlags.find((f) => f.id === "AUREON_LIVE_TRADING");
  const isLiveArmed = Boolean(
    liveFlag?.enabled ||
      String(organism?.tradingMode || "").startsWith("live/real-orders") ||
      ledger.o_terminal_state?.data?.live_trading === true
  );
  const showReceipt = Boolean(lastMutationReceipt && lastMutationReceipt.at !== dismissedReceiptAt);
  const nextQueue = Array.isArray(focusFrame?.next_queue) ? focusFrame.next_queue.slice(0, 3) : [];

  function selectStationManual(stationId) {
    const st = STATIONS.find((s) => s.id === stationId);
    if (st && st.workspaces.length > 0) {
      enterObserverInspect();
      setWorkspace(st.workspaces[0]);
    }
  }

  function selectWorkspaceManual(wsId) {
    enterObserverInspect();
    setWorkspace(wsId);
  }

  function handleInspectReceiptFromSpine(receipt) {
    const idx = focusReceipts.findIndex((r) => r.receipt_id === receipt.receipt_id);
    enterObserverInspect(idx >= 0 ? idx : Math.max(0, focusReceipts.length - 1));
    if (receipt?.workspace && WORKSPACE_BY_ID[receipt.workspace]) {
      setWorkspace(receipt.workspace);
    }
  }

  function stepScrubber(delta) {
    if (!focusReceipts.length) return;
    const current = scrubIndex === null ? focusReceipts.length - 1 : scrubIndex;
    const next = Math.max(0, Math.min(focusReceipts.length - 1, current + delta));
    enterObserverInspect(next);
    const target = focusReceipts[next];
    if (target?.workspace && WORKSPACE_BY_ID[target.workspace]) {
      setWorkspace(target.workspace);
    }
  }

  const rationaleBarText = useMemo(() => {
    if (backendHardHold) {
      return (
        focusFrame?.rationale_strip ||
        "HARD HOLD // STATION 05 [GOVERNANCE_HOLD] · LOCKED FAIL-CLOSED · OPERATOR REVIEW REQUIRED"
      );
    }
    if (!autoFollow) {
      const recNote = inspectedReceipt
        ? `INSPECTING RECEIPT #${inspectedReceipt.sequence} (${shortSha(inspectedReceipt.current_hash, 8, 6)})`
        : `MANUAL STATION ${activeStation} · CAMERA DECOUPLED`;
      return `OBSERVER INSPECT // ${recNote} · BACKEND CONTINUOUS (+${backgroundReceiptDelta} RECEIPTS) · PRESS SPACE OR RE-LOCK`;
    }
    if (!focusFrame) {
      return "NO SIGNAL — FAIL-CLOSED · AWAITING :8787 FOCUS DIRECTOR ui.focus_frame STREAM";
    }
    return focusFrame.rationale_strip;
  }, [activeStation, autoFollow, backendHardHold, backgroundReceiptDelta, focusFrame, inspectedReceipt]);

  const rationaleTone = backendHardHold
    ? "border-rose-500/80 bg-rose-950/60 text-rose-100"
    : !autoFollow
      ? "border-amber-400/60 bg-amber-950/35 text-amber-100"
      : !focusFrame || focusFrame.mode === "NO_SIGNAL"
        ? "border-rose-500/45 bg-rose-950/30 text-rose-200"
        : focusFrame.mode === "NOMINAL_PATROL"
          ? "border-[#4fd1b5]/40 bg-[#071a26]/90 text-[#4fd1b5]"
          : "border-[#e5be67]/55 bg-[#091c2a]/95 text-[#e5be67]";

  return (
    <div
      data-bridge-console="v2.3"
      data-bridge-posture={posture}
      className="flex h-screen w-screen flex-col overflow-hidden bg-[#040c14] text-[#edf4f7]"
      style={{
        backgroundImage: backendHardHold
          ? "radial-gradient(ellipse 75% 45% at 15% -5%, rgba(244,63,94,0.18), transparent 60%), radial-gradient(ellipse 60% 40% at 88% -5%, rgba(229,190,103,0.10), transparent 58%)"
          : "radial-gradient(ellipse 75% 45% at 15% -5%, rgba(79,209,181,0.11), transparent 60%), radial-gradient(ellipse 60% 40% at 88% -5%, rgba(229,190,103,0.10), transparent 58%)",
      }}
    >
      {/* Top Telemetry, Posture & Port Health Bar (h-11 shrink-0) */}
      <header className="flex h-11 shrink-0 items-center justify-between gap-2 border-b border-[#1d394e]/85 bg-[#06131f]/92 px-3 backdrop-blur-xl">
        <div className="flex min-w-0 items-center gap-2">
          <div
            className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border ${
              backendHardHold
                ? "border-rose-500/70 bg-rose-500/15 text-rose-400"
                : "border-[#e5be67]/45 bg-[#e5be67]/12 text-[#e5be67]"
            }`}
          >
            <Satellite className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              <span className="truncate text-xs font-bold tracking-tight text-[#edf4f7]">AUREON OS SHIP BRIDGE</span>
              <span className="rounded-full border border-[#e5be67]/40 bg-[#e5be67]/12 px-1.5 py-0.5 font-mono text-[9px] font-bold text-[#e5be67]">
                HOTL
              </span>
              {posture === "HARD_HOLD" ? (
                <span
                  data-testid="posture-badge"
                  className="inline-flex items-center gap-1 rounded-full border border-rose-400/70 bg-rose-500/20 px-2 py-0.5 font-mono text-[9px] font-bold text-rose-200"
                >
                  <ShieldAlert className="h-2.5 w-2.5" />
                  HARD HOLD · VETO
                </span>
              ) : posture === "OBSERVER_INSPECT" ? (
                <button
                  type="button"
                  data-testid="posture-badge"
                  onClick={resumeAutonomousWatch}
                  className="inline-flex items-center gap-1 rounded-full border border-amber-400/65 bg-amber-500/20 px-2 py-0.5 font-mono text-[9px] font-bold text-amber-200 transition hover:bg-amber-500/30"
                >
                  <Eye className="h-2.5 w-2.5" />
                  INSPECT · +{backgroundReceiptDelta} RECEIPTS — RE-LOCK
                </button>
              ) : (
                <span
                  data-testid="posture-badge"
                  className="inline-flex items-center gap-1 rounded-full border border-emerald-400/50 bg-emerald-500/15 px-2 py-0.5 font-mono text-[9px] font-bold text-[#4fd1b5]"
                >
                  <Radio className="h-2.5 w-2.5" />
                  AUTONOMOUS WATCH
                </span>
              )}
              {isLiveArmed && !backendHardHold && (
                <span
                  data-testid="armed-live-pill"
                  className="hidden rounded-full border border-emerald-400/40 bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[9px] font-semibold text-[#4fd1b5] 2xl:inline-flex"
                >
                  ARMED LIVE
                </span>
              )}
            </div>
          </div>

          <Link
            to="/catalog"
            className="ml-1 hidden items-center gap-1 rounded-md border border-[#234359] bg-[#071826] px-2 py-1 font-mono text-[10px] text-[#9cb4c3] transition hover:border-[#4fd1b5] hover:text-[#edf4f7] xl:inline-flex"
          >
            <ArrowLeft className="h-3 w-3" />
            Catalog
          </Link>
          <button
            type="button"
            onClick={() => setCatalogOpen(true)}
            className="inline-flex items-center gap-1 rounded-md border border-[#234359] bg-[#071826] px-2 py-1 font-mono text-[10px] text-[#cbd5e1] transition hover:border-[#e5be67] hover:text-[#e5be67]"
          >
            <LayoutGrid className="h-3 w-3 text-[#4fd1b5]" />
            <span>Catalog</span>
            <kbd className="rounded border border-[#234359] bg-[#04101a] px-1 text-[9px] text-[#8ea6b5]">⌘K</kbd>
          </button>
        </div>

        {/* Live Service & Transport Pills */}
        <div className="flex shrink-0 items-center gap-1.5 font-mono text-[9.5px]">
          <span
            data-testid="focus-transport-pill"
            className={`rounded-full border px-2 py-0.5 font-semibold ${
              focusTransport === "ws"
                ? "border-emerald-400/55 bg-emerald-500/15 text-[#4fd1b5]"
                : focusTransport === "sse"
                  ? "border-cyan-400/50 bg-cyan-500/15 text-cyan-300"
                  : "border-rose-500/45 bg-rose-950/30 text-rose-300"
            }`}
          >
            {focusTransport === "ws"
              ? `WS :8787 (${wsState.messages})`
              : focusTransport === "sse"
                ? "SSE FOCUS"
                : "FOCUS OFF"}
          </span>
          <span
            className={`hidden rounded-full border px-2 py-0.5 lg:inline-flex ${
              summary.byPort["3000"]?.online
                ? "border-[#e5be67]/40 bg-[#e5be67]/10 text-[#e5be67]"
                : "border-rose-500/40 bg-rose-950/30 text-rose-300"
            }`}
          >
            :3000 {summary.byPort["3000"]?.live ?? 0}/{summary.byPort["3000"]?.total ?? 0}
          </span>
          <span
            className={`hidden rounded-full border px-2 py-0.5 lg:inline-flex ${
              summary.byPort["8790"]?.online
                ? "border-emerald-400/40 bg-emerald-500/12 text-[#4fd1b5]"
                : "border-rose-500/40 bg-rose-950/30 text-rose-300"
            }`}
          >
            :8790 {summary.byPort["8790"]?.live ?? 0}/{summary.byPort["8790"]?.total ?? 0}
          </span>
          <span
            data-testid="mcp-status-pill"
            className={`hidden rounded-full border px-2 py-0.5 font-semibold sm:inline-flex ${
              mcpState.connected
                ? "border-cyan-400/50 bg-cyan-500/15 text-cyan-300"
                : "border-amber-400/40 bg-amber-950/30 text-amber-300"
            }`}
          >
            {mcpState.connected ? `MCP ${mcpState.toolsCount}T` : "MCP OFF"}
          </span>
          <span
            className={`hidden rounded-full border px-2 py-0.5 xl:inline-flex ${
              sseLive === 2
                ? "border-teal-400/45 bg-teal-500/12 text-[#4fd1b5]"
                : "border-amber-400/40 bg-amber-950/30 text-amber-300"
            }`}
          >
            SSE {sseLive}/2
          </span>
          {kpParity?.available && (
            <span className="hidden rounded-full border border-[#e5be67]/35 bg-[#081927] px-2 py-0.5 text-[#e5be67] 2xl:inline-flex">
              Kp {fmtNum(kpParity.canonical_noaa_kp, 2)} · G5 {g5 || "—"}
            </span>
          )}
          {showReceipt && (
            <button
              type="button"
              onClick={() => setDismissedReceiptAt(lastMutationReceipt.at)}
              title="Dismiss last operator receipt"
              className={`hidden max-w-[140px] truncate rounded-full border px-2 py-0.5 text-[9px] xl:inline-flex ${
                lastMutationReceipt.ok
                  ? "border-emerald-400/45 bg-emerald-500/15 text-[#4fd1b5]"
                  : "border-rose-400/45 bg-rose-950/30 text-rose-300"
              }`}
            >
              {lastMutationReceipt.ok ? "OK" : "ERR"} {lastMutationReceipt.proxyPath.split("/").slice(-1)[0]}
            </button>
          )}
          <button
            type="button"
            onClick={() => setAuditOpen(true)}
            className="inline-flex items-center gap-1 rounded-md border border-[#e5be67]/40 bg-[#e5be67]/10 px-2 py-1 text-[10px] font-semibold text-[#e5be67] hover:bg-[#e5be67]/20"
          >
            <ShieldCheck className="h-3 w-3" />
            <span className="hidden sm:inline">Audit</span>
          </button>
          <button
            type="button"
            onClick={reconnectAll}
            title="Refresh all bridge telemetry & reconnect WS/SSE"
            className="rounded-md border border-[#234359] bg-[#071826] p-1 text-[#4fd1b5] hover:border-[#4fd1b5]"
          >
            <RefreshCw className="h-3.5 w-3.5" />
          </button>
        </div>
      </header>

      {/* 5-Station & 11-Workspace Navigation Strip (h-9 shrink-0) */}
      <nav
        aria-label="Ship Bridge Stations and Workspaces"
        className="flex h-9 shrink-0 items-center justify-between gap-2 overflow-x-auto border-b border-[#1a3448]/80 bg-[#05101b]/92 px-3"
      >
        <div className="flex shrink-0 items-center gap-1">
          {STATIONS.map((st) => {
            const active = st.id === activeStation;
            return (
              <button
                key={st.id}
                type="button"
                onClick={() => selectStationManual(st.id)}
                className={`whitespace-nowrap rounded-md border px-2 py-0.5 font-mono text-[10px] font-semibold transition ${
                  active
                    ? backendHardHold && st.id === "S05"
                      ? "border-rose-400 bg-rose-500/20 text-rose-200"
                      : "border-[#e5be67]/60 bg-[#e5be67]/15 text-[#e5be67]"
                    : "border-transparent text-[#8ea6b5] hover:border-[#234359] hover:text-[#edf4f7]"
                }`}
              >
                {st.code} {st.label}
              </button>
            );
          })}
        </div>

        <div className="flex shrink-0 items-center gap-1">
          {WORKSPACES.filter((w) => w.station === activeStation).map((ws) => {
            const active = ws.id === workspace;
            return (
              <button
                key={ws.id}
                type="button"
                data-workspace-id={ws.id}
                onClick={() => selectWorkspaceManual(ws.id)}
                className={`whitespace-nowrap rounded border px-2 py-0.5 font-mono text-[9.5px] transition ${
                  active
                    ? "border-[#4fd1b5]/65 bg-[#4fd1b5]/15 font-bold text-[#4fd1b5]"
                    : "border-[#234359] bg-[#081a29] text-[#cbd5e1] hover:border-[#4fd1b5]/40"
                }`}
              >
                {ws.short}
              </button>
            );
          })}
        </div>
      </nav>

      {/* Main Zero-Outer-Scroll Flight Deck */}
      <div className="flex min-h-0 flex-1 overflow-hidden">
        {/* Persistent 3D Observatory + Live Causal Rationale Strip */}
        <section
          aria-label="Persistent 3D Observatory and Causal Rationale"
          className="hidden min-h-0 w-[35%] min-w-[320px] max-w-[470px] shrink-0 flex-col gap-1.5 border-r border-[#1a3448]/85 bg-[#040e17]/90 p-2 lg:flex"
        >
          {/* Live Causal Rationale Strip ("Why am I seeing this?") */}
          <div
            data-testid="causal-rationale-strip"
            className={`shrink-0 rounded-md border px-2.5 py-1.5 font-mono text-[9.5px] font-semibold leading-snug tracking-tight ${rationaleTone}`}
          >
            <div className="line-clamp-2">{rationaleBarText}</div>
          </div>

          {/* Persistent 3D Observatory Viewport */}
          <div className="min-h-0 flex-1 overflow-hidden rounded-lg border border-[#1a3448]/80 bg-[#05111b]/85 p-2">
            <OrbitalObservatory3D
              outerSolar={outerSolar}
              harmonics={harmonics}
              mcpAurisNodes={mcpState?.aurisNodes}
              auris7b={fullCoverage?.dr_auris_7b_state}
              organism={organism}
              defaultMode="SOLAR"
              focusFrame={focusFrame}
              posture={posture}
              onUserGrab={() => enterObserverInspect()}
              glassCockpit
            />
          </div>

          {/* Read-only Inspected Historical SHA-256 Receipt Strip (only when scrubbed/clicked) */}
          {inspectedReceipt && (
            <div
              data-testid="inspected-receipt-bar"
              className="shrink-0 rounded-md border border-[#e5be67]/50 bg-[#081b2a]/95 px-2.5 py-1.5 font-mono text-[9px]"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-bold text-[#e5be67]">
                  RECEIPT #{inspectedReceipt.sequence} · {inspectedReceipt.station} [{inspectedReceipt.domain_tag}]
                </span>
                <span className="text-[#4fd1b5]">{inspectedReceipt.decision}</span>
              </div>
              <div className="truncate text-[#cbd5e1]">{inspectedReceipt.trigger}</div>
              <div className="truncate text-cyan-300">
                sha256:{shortSha(inspectedReceipt.current_hash, 12, 8)} · in:{shortSha(inspectedReceipt.input_hash, 8, 6)}
              </div>
            </div>
          )}
        </section>

        {/* Active Right-Hand Tactical Station Drawer */}
        <main className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden p-2">
          {/* Compact rationale strip fallback on narrower viewports (<lg) */}
          <div
            className={`mb-1.5 shrink-0 rounded-md border px-2 py-1 font-mono text-[9px] font-semibold lg:hidden ${rationaleTone}`}
          >
            <div className="truncate">{rationaleBarText}</div>
          </div>
          <div className="min-h-0 flex-1 overflow-hidden">
            {activeWs.renderer === "planetary" && (
              <Station01Planetary workspace={workspace} telemetry={telemetry} hideInlineObservatory />
            )}
            {activeWs.renderer === "cognition" && (
              <Station02Cognition
                workspace={workspace}
                telemetry={telemetry}
                onOpenAudit={() => setAuditOpen(true)}
                hideInlineObservatory
              />
            )}
            {activeWs.renderer === "mesh_markets" && <Station03MeshMarkets workspace={workspace} telemetry={telemetry} />}
            {activeWs.renderer === "governance" && (
              <Station04Governance workspace={workspace} telemetry={telemetry} onOpenAudit={() => setAuditOpen(true)} />
            )}
            {activeWs.renderer === "system_hub" && <Station05SystemHub telemetry={telemetry} />}
          </div>
        </main>

        {/* Persistent 4-Layer Evidence Reactor Spine (L01-L04) */}
        <EvidenceReactorSpine
          telemetry={telemetry}
          posture={posture}
          inspectedReceipt={inspectedReceipt}
          onInspectReceipt={handleInspectReceiptFromSpine}
          onOpenAudit={() => setAuditOpen(true)}
        />
      </div>

      {/* Bottom Helm Bar: Subtle Next-Up Pre-emption Queue + 3 Physical-Style Helm Controls (h-11 shrink-0) */}
      <footer
        aria-label="Flight Deck Helm and Pre-emption Queue"
        className="flex h-11 shrink-0 items-center justify-between gap-3 border-t border-[#1d394e]/90 bg-[#05101b]/95 px-3 font-mono text-[10px]"
      >
        {/* Subtle 3-Item Incoming Pre-emption Queue */}
        <div data-testid="preemption-queue" className="flex min-w-0 flex-1 items-center gap-1.5 overflow-hidden">
          <span className="shrink-0 text-[9px] font-bold uppercase tracking-wider text-[#7390a3]">NEXT UP</span>
          {nextQueue.length === 0 ? (
            <span className="truncate rounded border border-[#1a3448] bg-[#04101a] px-2 py-0.5 text-[9.5px] text-[#6f8a9c]">
              QUEUE CLEAR · {focusFrame?.mode === "NO_SIGNAL" ? "NO SIGNAL — FAIL-CLOSED" : "NOMINAL PATROL READY"}
            </span>
          ) : (
            <div className="flex min-w-0 items-center gap-1.5 overflow-hidden">
              {nextQueue.map((q, idx) => (
                <span
                  key={q.event_id || `${q.domain_tag}-${idx}`}
                  className="inline-flex max-w-[230px] shrink-0 items-center gap-1 truncate rounded border border-[#234359] bg-[#071826]/90 px-2 py-0.5 text-[9px] text-[#cbd5e1]"
                >
                  <span className="font-bold text-[#e5be67]">{idx + 1}.</span>
                  <span className="text-[#4fd1b5]">{q.station}</span>
                  <span className="font-semibold text-[#edf4f7]">{q.domain_tag}</span>
                  <span className="truncate text-[#8ea6b5]">{q.trigger}</span>
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Exactly Three Physical-Style Helm Controls (Zero Form Clutter) */}
        <div className="flex shrink-0 items-center gap-2">
          {/* 1. AUTO-FOLLOW [LOCKED / DETACHED] */}
          <button
            type="button"
            data-testid="helm-auto-follow"
            onClick={() => (autoFollow ? enterObserverInspect() : resumeAutonomousWatch())}
            className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-[10px] font-bold transition ${
              autoFollow
                ? "border-emerald-400/60 bg-emerald-500/15 text-[#4fd1b5] hover:bg-emerald-500/25"
                : "border-amber-400/65 bg-amber-500/20 text-amber-200 hover:bg-amber-500/30"
            }`}
          >
            {autoFollow ? <Lock className="h-3 w-3" /> : <Unlock className="h-3 w-3" />}
            <span>AUTO-FOLLOW [{autoFollow ? "LOCKED" : "DETACHED"}]</span>
          </button>

          {/* 2. LEDGER SCRUBBER (Tactile Receipt Stepper — Zero Text Inputs) */}
          <div
            data-testid="helm-ledger-scrubber"
            className="hidden items-center gap-1 rounded-md border border-[#234359] bg-[#071826] px-1.5 py-0.5 sm:inline-flex"
          >
            <button
              type="button"
              onClick={() => stepScrubber(-1)}
              disabled={focusReceipts.length === 0 || scrubIndex === 0}
              aria-label="Inspect previous SHA-256 receipt"
              className="rounded p-0.5 text-[#9cb4c3] hover:bg-[#0d2233] hover:text-[#edf4f7] disabled:opacity-35"
            >
              <ChevronLeft className="h-3.5 w-3.5" />
            </button>
            <span className="px-1 text-[9.5px] tabular-nums text-[#cbd5e1]">
              LEDGER{" "}
              {focusReceipts.length === 0
                ? "0/0"
                : `${(scrubIndex === null ? focusReceipts.length - 1 : scrubIndex) + 1}/${focusReceipts.length}`}
            </span>
            <button
              type="button"
              onClick={() => stepScrubber(1)}
              disabled={focusReceipts.length === 0 || scrubIndex === null || scrubIndex >= focusReceipts.length - 1}
              aria-label="Inspect next SHA-256 receipt"
              className="rounded p-0.5 text-[#9cb4c3] hover:bg-[#0d2233] hover:text-[#edf4f7] disabled:opacity-35"
            >
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>

          {/* 3. Two-Step Guarded GLOBAL HOLD Switch */}
          <div data-testid="helm-global-hold">
            {backendHardHold ? (
              <TwoStepArmControl
                compact
                label="RELEASE HOLD"
                confirmLabel="CONFIRM RESUME"
                onConfirm={() => sendGlobalHold("release", "operator_helm_resume")}
              />
            ) : (
              <TwoStepArmControl
                compact
                danger
                label="GLOBAL HOLD"
                confirmLabel="CONFIRM HOLD"
                onConfirm={() => sendGlobalHold("trip", "operator_helm_break_glass_hold")}
              />
            )}
          </div>
        </div>
      </footer>

      <CryptographicAuditModal open={auditOpen} onClose={() => setAuditOpen(false)} telemetry={telemetry} />
      <CatalogDrawer open={catalogOpen} onClose={() => setCatalogOpen(false)} />
    </div>
  );
}
