import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, RefreshCw, Satellite, ShieldCheck } from "lucide-react";
import { STATIONS, WORKSPACES, WORKSPACE_BY_ID } from "./bridge/bridgeConfig";
import { useBridgeTelemetry } from "./bridge/useBridgeTelemetry";
import { fmtNum } from "./bridge/BridgePrimitives";
import { EvidenceReactorSpine } from "./bridge/EvidenceReactorSpine";
import { CryptographicAuditModal } from "./bridge/CryptographicAuditModal";
import { Station01Planetary } from "./bridge/workspaces/Station01Planetary";
import { Station02Cognition } from "./bridge/workspaces/Station02Cognition";
import { Station03MeshMarkets } from "./bridge/workspaces/Station03MeshMarkets";
import { Station04Governance } from "./bridge/workspaces/Station04Governance";
import { Station05SystemHub } from "./bridge/workspaces/Station05SystemHub";

/**
 * Aureon OS v2.3 Ship Bridge Console (/bridge).
 * Zero mock data · Zero outer scroll (h-screen w-screen overflow-hidden) · 2-step Arm/Confirm guards.
 */
export default function AureonOSConsole() {
  const [workspace, setWorkspace] = useState("01");
  const [auditOpen, setAuditOpen] = useState(false);

  const telemetry = useBridgeTelemetry();
  const { ledger, organism, summary, fullCoverage, sseOrganism, sseEeg, mcpState, lastMutationReceipt, reconnectAll } =
    telemetry;
  const [dismissedReceiptAt, setDismissedReceiptAt] = useState(null);

  const activeWs = WORKSPACE_BY_ID[workspace] || WORKSPACES[0];
  const activeStation = activeWs.station;

  const kpParity = fullCoverage?.unified_kp_parity ?? null;
  const g5 = fullCoverage?.research_solar_telemetry?.hnc_gate_g5?.verdict ?? null;
  const throne = fullCoverage?.dr_auris_7b_state?.throne_state ?? null;
  const sseLive = (sseOrganism.connected ? 1 : 0) + (sseEeg.connected ? 1 : 0);
  const switchFlags = (ledger.o_switchboard?.data?.groups || []).flatMap((g) => g.flags || []);
  const liveFlag = switchFlags.find((f) => f.id === "AUREON_LIVE_TRADING");
  const isLiveArmed = Boolean(
    liveFlag?.enabled ||
      String(organism?.tradingMode || "").startsWith("live/real-orders") ||
      ledger.o_terminal_state?.data?.live_trading === true
  );
  const showReceipt = Boolean(lastMutationReceipt && lastMutationReceipt.at !== dismissedReceiptAt);

  function selectStation(stationId) {
    const st = STATIONS.find((s) => s.id === stationId);
    if (st && st.workspaces.length > 0) {
      setWorkspace(st.workspaces[0]);
    }
  }

  return (
    <div
      data-bridge-console="v2.3"
      className="flex h-screen w-screen flex-col overflow-hidden bg-[#040c14] text-[#edf4f7]"
      style={{
        backgroundImage:
          "radial-gradient(ellipse 75% 45% at 15% -5%, rgba(79,209,181,0.11), transparent 60%), radial-gradient(ellipse 60% 40% at 88% -5%, rgba(229,190,103,0.10), transparent 58%)",
      }}
    >
      {/* Top Telemetry & Port Health Bar (h-12 shrink-0) */}
      <header className="flex h-12 shrink-0 items-center justify-between gap-3 border-b border-[#1d394e]/85 bg-[#06131f]/90 px-3 backdrop-blur-xl">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-[#e5be67]/45 bg-[#e5be67]/12 text-[#e5be67]">
            <Satellite className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              <span className="truncate text-xs font-bold tracking-tight text-[#edf4f7]">AUREON OS SHIP BRIDGE</span>
              <span className="rounded-full border border-[#e5be67]/40 bg-[#e5be67]/12 px-1.5 py-0.5 font-mono text-[9px] font-bold text-[#e5be67]">
                v2.3
              </span>
              {isLiveArmed && (
                <span
                  data-testid="armed-live-pill"
                  className="hidden rounded-full border border-emerald-400/50 bg-emerald-500/15 px-1.5 py-0.5 font-mono text-[9px] font-bold text-[#4fd1b5] sm:inline-flex"
                >
                  LIVE ARMED
                </span>
              )}
            </div>
            <div className="hidden font-mono text-[9px] text-[#8ea6b5] sm:block">
              {summary.liveCount}/{summary.total} endpoints · ZERO MOCKS ·{" "}
              <span className={isLiveArmed ? "font-semibold text-[#4fd1b5]" : "text-amber-300"}>
                {isLiveArmed ? "AUTONOMOUS LIVE ARMED" : "PAPER/HOLD LOCKED"}
              </span>
            </div>
          </div>
          <Link
            to="/console"
            className="ml-1 hidden items-center gap-1 rounded-md border border-[#234359] bg-[#071826] px-2 py-1 font-mono text-[10px] text-[#9cb4c3] transition hover:border-[#4fd1b5] hover:text-[#edf4f7] md:inline-flex"
          >
            <ArrowLeft className="h-3 w-3" />
            Shell
          </Link>
        </div>

        {/* Live Service & Telemetry Pills */}
        <div className="flex shrink-0 items-center gap-1.5 font-mono text-[10px]">
          <span
            className={`hidden rounded-full border px-2 py-0.5 sm:inline-flex ${
              summary.byPort["3000"]?.online
                ? "border-[#e5be67]/40 bg-[#e5be67]/10 text-[#e5be67]"
                : "border-rose-500/40 bg-rose-950/30 text-rose-300"
            }`}
          >
            :3000 {summary.byPort["3000"]?.live ?? 0}/{summary.byPort["3000"]?.total ?? 0}
          </span>
          <span
            className={`hidden rounded-full border px-2 py-0.5 md:inline-flex ${
              summary.byPort["8787"]?.online
                ? "border-violet-400/40 bg-violet-500/12 text-violet-300"
                : "border-rose-500/40 bg-rose-950/30 text-rose-300"
            }`}
          >
            :8787 {summary.byPort["8787"]?.online ? "UP" : "OFF"}
          </span>
          <span
            className={`hidden rounded-full border px-2 py-0.5 md:inline-flex ${
              summary.byPort["8790"]?.online
                ? "border-emerald-400/40 bg-emerald-500/12 text-[#4fd1b5]"
                : "border-rose-500/40 bg-rose-950/30 text-rose-300"
            }`}
          >
            :8790 {summary.byPort["8790"]?.live ?? 0}/{summary.byPort["8790"]?.total ?? 0}
          </span>
          <span
            data-testid="mcp-status-pill"
            className={`rounded-full border px-2 py-0.5 font-semibold ${
              mcpState.connected
                ? "border-cyan-400/50 bg-cyan-500/15 text-cyan-300"
                : "border-amber-400/40 bg-amber-950/30 text-amber-300"
            }`}
          >
            {mcpState.connected ? `MCP ${mcpState.toolsCount}T` : "MCP OFF"}
          </span>
          <span
            className={`hidden rounded-full border px-2 py-0.5 lg:inline-flex ${
              sseLive === 2
                ? "border-teal-400/45 bg-teal-500/12 text-[#4fd1b5]"
                : "border-amber-400/40 bg-amber-950/30 text-amber-300"
            }`}
          >
            SSE {sseLive}/2
          </span>
          {kpParity?.available && (
            <span className="hidden rounded-full border border-[#e5be67]/35 bg-[#081927] px-2 py-0.5 text-[#e5be67] xl:inline-flex">
              Kp {fmtNum(kpParity.canonical_noaa_kp, 2)} · G5 {g5 || "—"}
            </span>
          )}
          {throne && (
            <span className="hidden rounded-full border border-[#4fd1b5]/35 bg-[#081927] px-2 py-0.5 text-[#4fd1b5] 2xl:inline-flex">
              Auris {throne.advisory || "—"}
            </span>
          )}
          {showReceipt && (
            <button
              type="button"
              onClick={() => setDismissedReceiptAt(lastMutationReceipt.at)}
              title="Dismiss last operator receipt"
              className={`hidden max-w-[160px] truncate rounded-full border px-2 py-0.5 text-[9px] xl:inline-flex ${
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
            title="Refresh all bridge telemetry & reconnect SSE"
            className="rounded-md border border-[#234359] bg-[#071826] p-1.5 text-[#4fd1b5] hover:border-[#4fd1b5]"
          >
            <RefreshCw className="h-3.5 w-3.5" />
          </button>
        </div>
      </header>

      {/* Station & 11-Workspace Navigation Strip (h-10 shrink-0) */}
      <nav
        aria-label="Ship Bridge Stations and Workspaces"
        className="flex h-10 shrink-0 items-center justify-between gap-2 overflow-x-auto border-b border-[#1a3448]/80 bg-[#05101b]/90 px-3"
      >
        <div className="flex shrink-0 items-center gap-1">
          {STATIONS.map((st) => {
            const active = st.id === activeStation;
            return (
              <button
                key={st.id}
                type="button"
                onClick={() => selectStation(st.id)}
                className={`whitespace-nowrap rounded-md border px-2 py-1 font-mono text-[10px] font-semibold transition ${
                  active
                    ? "border-[#e5be67]/60 bg-[#e5be67]/15 text-[#e5be67]"
                    : "border-transparent text-[#8ea6b5] hover:border-[#234359] hover:text-[#edf4f7]"
                }`}
              >
                {st.code} {st.label}
              </button>
            );
          })}
        </div>

        <div className="flex shrink-0 items-center gap-1">
          {WORKSPACES.map((ws) => {
            const active = ws.id === workspace;
            return (
              <button
                key={ws.id}
                type="button"
                data-workspace-id={ws.id}
                onClick={() => setWorkspace(ws.id)}
                className={`whitespace-nowrap rounded border px-2 py-0.5 font-mono text-[9.5px] transition ${
                  active
                    ? "border-[#4fd1b5]/65 bg-[#4fd1b5]/15 font-bold text-[#4fd1b5]"
                    : ws.station === activeStation
                      ? "border-[#234359] bg-[#081a29] text-[#cbd5e1] hover:border-[#4fd1b5]/40"
                      : "border-transparent text-[#6f8a9c] hover:text-[#cbd5e1]"
                }`}
              >
                {ws.short}
              </button>
            );
          })}
        </div>
      </nav>

      {/* Main Zero-Outer-Scroll Bridge Deck */}
      <div className="flex min-h-0 flex-1 overflow-hidden">
        <main className="min-h-0 min-w-0 flex-1 overflow-hidden p-2.5">
          {activeStation === "S01" && <Station01Planetary workspace={workspace} telemetry={telemetry} />}
          {activeStation === "S02" && (
            <Station02Cognition workspace={workspace} telemetry={telemetry} onOpenAudit={() => setAuditOpen(true)} />
          )}
          {activeStation === "S03" && <Station03MeshMarkets workspace={workspace} telemetry={telemetry} />}
          {activeStation === "S04" && (
            <Station04Governance workspace={workspace} telemetry={telemetry} onOpenAudit={() => setAuditOpen(true)} />
          )}
          {activeStation === "S05" && <Station05SystemHub telemetry={telemetry} />}
        </main>

        <EvidenceReactorSpine telemetry={telemetry} onOpenAudit={() => setAuditOpen(true)} />
      </div>

      <CryptographicAuditModal open={auditOpen} onClose={() => setAuditOpen(false)} telemetry={telemetry} />
    </div>
  );
}
