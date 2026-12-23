import { useEffect, useRef } from "react";
import { Activity, FileCheck2, ShieldAlert, ShieldCheck } from "lucide-react";
import { fmtNum, shortSha } from "./BridgePrimitives";

/**
 * 60fps L02 // INTERPRET Oscilloscope driven strictly by real backend numerical
 * trace buffers (FocusDirector HNC Γ/Λ trace or live Silicon EEG stream).
 * Flatlines fail-closed with "NO SIGNAL — FAIL-CLOSED" when no real samples exist.
 */
function LiveOscilloscopeCanvas({ values, noSignal, hardHold }) {
  const canvasRef = useRef(null);
  const valuesRef = useRef(values);
  valuesRef.current = values;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let rafId = 0;
    let phase = 0;

    const draw = () => {
      const w = canvas.width;
      const h = canvas.height;
      ctx.clearRect(0, 0, w, h);

      // Background grid
      ctx.fillStyle = "#030b12";
      ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = "rgba(29,57,78,0.45)";
      ctx.lineWidth = 1;
      for (let gx = 0; gx <= w; gx += 44) {
        ctx.beginPath();
        ctx.moveTo(gx, 0);
        ctx.lineTo(gx, h);
        ctx.stroke();
      }
      ctx.beginPath();
      ctx.moveTo(0, h / 2);
      ctx.lineTo(w, h / 2);
      ctx.stroke();

      const pts = Array.isArray(valuesRef.current)
        ? valuesRef.current.filter((v) => typeof v === "number" && Number.isFinite(v))
        : [];

      if (noSignal || pts.length < 2) {
        // Honest fail-closed flatline (zero synthetic wave)
        ctx.strokeStyle = "#f43f5e";
        ctx.lineWidth = 1.5;
        ctx.setLineDash([4, 3]);
        ctx.beginPath();
        ctx.moveTo(0, h / 2);
        ctx.lineTo(w, h / 2);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = "#fda4af";
        ctx.font = "bold 9px monospace";
        ctx.fillText("NO SIGNAL — FAIL-CLOSED", 8, h / 2 - 6);
        return;
      }

      const minV = Math.min(...pts);
      const maxV = Math.max(...pts);
      const span = maxV - minV > 1e-6 ? maxV - minV : 1.0;

      // Real signal trace
      const strokeColor = hardHold ? "#f43f5e" : "#4fd1b5";
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      pts.forEach((v, idx) => {
        const x = (idx / (pts.length - 1)) * (w - 8) + 4;
        const norm = (v - minV) / span;
        const y = h - 8 - norm * (h - 16);
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();

      // Subtle 60fps sweep cursor over the real data window
      phase = (phase + 1.5) % w;
      ctx.strokeStyle = hardHold ? "rgba(244,63,94,0.35)" : "rgba(229,190,103,0.35)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(phase, 0);
      ctx.lineTo(phase, h);
      ctx.stroke();

      // Live head dot
      const lastNorm = (pts[pts.length - 1] - minV) / span;
      const headY = h - 8 - lastNorm * (h - 16);
      ctx.fillStyle = hardHold ? "#fb7185" : "#e5be67";
      ctx.beginPath();
      ctx.arc(w - 4, headY, 2.5, 0, Math.PI * 2);
      ctx.fill();

      rafId = window.requestAnimationFrame(draw);
    };

    rafId = window.requestAnimationFrame(draw);
    return () => window.cancelAnimationFrame(rafId);
  }, [noSignal, hardHold]);

  return (
    <canvas
      ref={canvasRef}
      width={224}
      height={58}
      aria-label="L02 Interpret 60fps Live Oscilloscope"
      className="h-[58px] w-full rounded border border-[#1a3448]"
    />
  );
}

/**
 * Persistent 4-Layer Evidence Reactor Spine:
 *   L01 // INGEST · L02 // INTERPRET (60fps scope) · L03 // DECIDE · L04 // INSPECT & RELEASE
 */
export function EvidenceReactorSpine({
  telemetry,
  posture = "AUTONOMOUS_WATCH",
  inspectedReceipt = null,
  onInspectReceipt = null,
  onOpenAudit,
  inDrawer = false,
}) {
  const { ledger, organism, focusFrame, focusReceipts, focusChainValid, sseEeg } = telemetry;

  const eegVerify = ledger.f_eeg_verify?.data;
  const genomeVerify = ledger.f_genome_verify?.data;
  const councilLedger = ledger.f_council_ledger?.data;
  const releaseLedger = ledger.o_release_ledger?.data;
  const switchFlags = (ledger.o_switchboard?.data?.groups || []).flatMap((g) => g.flags || []);
  const liveFlag = switchFlags.find((f) => f.id === "AUREON_LIVE_TRADING");
  const isLiveArmed = Boolean(
    liveFlag?.enabled ||
      String(organism?.tradingMode || "").startsWith("live/real-orders") ||
      ledger.o_terminal_state?.data?.live_trading === true
  );
  const actionArmed = ledger.o_action_status?.data?.armed === true;

  const isHardHold = posture === "HARD_HOLD" || focusFrame?.posture === "HARD_HOLD";
  const isNoSignal = !focusFrame || focusFrame.mode === "NO_SIGNAL";

  // Build real trace array for L02 oscilloscope (FocusDirector trace -> fallback live EEG alpha/gamma)
  const rawTrace =
    Array.isArray(focusFrame?.trace?.values) && focusFrame.trace.values.length >= 2
      ? focusFrame.trace.values
      : (sseEeg?.frames || [])
          .map((f) => f?.bands?.gamma ?? f?.bands?.alpha ?? f?.coherence)
          .filter((v) => typeof v === "number" && Number.isFinite(v));

  const decision = focusFrame?.decision || null;
  const ingest = focusFrame?.ingest_stats || null;
  const recentReceipts = [...(focusReceipts || [])].reverse().slice(0, 6);

  const verifiedChains = [
    eegVerify?.chainIntact === true,
    genomeVerify?.chainIntact === true,
    councilLedger?.chainIntact === true,
    releaseLedger?.ledger?.chain_valid === true,
    focusChainValid === true,
  ].filter(Boolean).length;

  return (
    <aside
      className={
        inDrawer
          ? "flex w-full flex-col rounded-lg border border-[#1d394e]/85 bg-[#05111b]/92 p-2.5"
          : "hidden w-64 shrink-0 flex-col border-l border-[#1d394e]/85 bg-[#05111b]/92 p-2.5 backdrop-blur-md xl:flex"
      }
    >
      <div className="flex shrink-0 items-center justify-between border-b border-[#1b364a] pb-2">
        <div>
          <div className="font-mono text-[10px] font-bold tracking-wider text-[#e5be67]">
            4-LAYER EVIDENCE SPINE
          </div>
          <div className="font-mono text-[9px] text-[#8ea6b5]">{verifiedChains}/5 SHA-256 chains verified</div>
        </div>
        <button
          type="button"
          onClick={onOpenAudit}
          className="inline-flex items-center gap-1 rounded-md border border-[#e5be67]/40 bg-[#e5be67]/10 px-2 py-1 font-mono text-[9px] font-semibold text-[#e5be67] hover:bg-[#e5be67]/20"
        >
          <FileCheck2 className="h-3 w-3" />
          AUDIT
        </button>
      </div>

      <div className="mt-2 flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto pr-0.5 font-mono">
        {/* L01 // INGEST */}
        <div className="rounded-lg border border-[#1f3b50] bg-[#061522]/80 p-2">
          <div className="flex items-center justify-between text-[9.5px]">
            <span className="font-bold text-[#e5be67]">L01 // INGEST</span>
            <span className={ingest?.fresh_substrates > 0 ? "text-[#4fd1b5]" : "text-amber-300"}>
              {ingest ? `${ingest.fresh_substrates}/${ingest.total_substrates} SUBSTRATES` : "AWAITING :8787"}
            </span>
          </div>
          <div className="mt-1 grid grid-cols-2 gap-1 text-[9px] text-[#8ea6b5]">
            <div>Bus: {ingest?.thoughts_ingested ?? 0} env</div>
            <div className="text-right">Dropped: {ingest?.dropped_malformed ?? 0}</div>
            <div>EEG: {eegVerify?.chainIntact ? "OK" : "—"}</div>
            <div className="text-right">p53: {genomeVerify?.chainIntact ? "OK" : "—"}</div>
          </div>
        </div>

        {/* L02 // INTERPRET (60fps Oscilloscope) */}
        <div
          className={`rounded-lg border p-2 ${
            isHardHold ? "border-rose-500/60 bg-rose-950/20" : "border-[#1f3b50] bg-[#061522]/80"
          }`}
        >
          <div className="mb-1 flex items-center justify-between text-[9.5px]">
            <span className="inline-flex items-center gap-1 font-bold text-[#4fd1b5]">
              <Activity className="h-3 w-3" />
              L02 // INTERPRET
            </span>
            <span className="text-[8.5px] text-[#8ea6b5]">
              {focusFrame?.trace?.channel || (sseEeg?.connected ? "Silicon EEG" : "NO SIGNAL")}
            </span>
          </div>
          <LiveOscilloscopeCanvas values={rawTrace} noSignal={isNoSignal && rawTrace.length < 2} hardHold={isHardHold} />
          <div className="mt-1 flex items-center justify-between text-[8.5px] text-[#8ea6b5]">
            <span>N={rawTrace.length} real pts</span>
            <span>
              σ_noise {focusFrame?.trace?.noise_floor !== null && focusFrame?.trace?.noise_floor !== undefined
                ? fmtNum(focusFrame.trace.noise_floor, 4)
                : "—"}
            </span>
          </div>
        </div>

        {/* L03 // DECIDE (Conscience, Consensus & HARD HOLD Gate) */}
        <div
          data-testid="l03-decide-panel"
          className={`rounded-lg border p-2 ${
            isHardHold
              ? "border-rose-500 bg-rose-950/45 text-rose-100 shadow-[0_0_18px_rgba(244,63,94,0.22)]"
              : decision?.verdict === "CONSENSUS_PASS"
                ? "border-emerald-400/40 bg-emerald-950/15"
                : "border-[#1f3b50] bg-[#061522]/80"
          }`}
        >
          <div className="flex items-center justify-between text-[9.5px]">
            <span className={`font-bold ${isHardHold ? "text-rose-300" : "text-[#e5be67]"}`}>L03 // DECIDE</span>
            <span
              className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[8.5px] font-bold ${
                isHardHold
                  ? "bg-rose-500/25 text-rose-200"
                  : decision?.verdict === "CONSENSUS_PASS"
                    ? "bg-emerald-500/20 text-[#4fd1b5]"
                    : "bg-[#0d2233] text-[#cbd5e1]"
              }`}
            >
              {isHardHold ? <ShieldAlert className="h-2.5 w-2.5" /> : <ShieldCheck className="h-2.5 w-2.5" />}
              {decision?.verdict || (isHardHold ? "HOLD_VETO" : "STANDBY")}
            </span>
          </div>
          <div className="mt-1 text-[9px] leading-snug text-[#cbd5e1]">
            {decision?.rationale || "Awaiting Queen / Council / Dr. Auris 7B evaluation…"}
          </div>
          {decision?.blocked_packet && (
            <div className="mt-1.5 rounded border border-rose-500/50 bg-rose-950/50 p-1.5 text-[8.5px] text-rose-200">
              <div className="font-bold">BLOCKED EVIDENCE PACKET</div>
              <div className="truncate">reason: {decision.blocked_packet.reason}</div>
              <div className="truncate text-rose-300">sha256:{shortSha(decision.blocked_packet.input_hash, 10, 6)}</div>
            </div>
          )}
        </div>

        {/* L04 // INSPECT & RELEASE (Linked SHA-256 Receipts) */}
        <div className="flex min-h-0 flex-1 flex-col rounded-lg border border-[#1f3b50] bg-[#061522]/80 p-2">
          <div className="flex items-center justify-between text-[9.5px]">
            <span className="font-bold text-[#e5be67]">L04 // INSPECT & RELEASE</span>
            <span className="text-[8.5px] text-[#4fd1b5]">{focusReceipts?.length || 0} minted</span>
          </div>
          <div className="mt-1 text-[8.5px] text-[#8ea6b5]">
            Py ledger: {releaseLedger?.ledger?.chain_valid ? `VALID (${releaseLedger.ledger.event_count} evts)` : "AWAITING"}
          </div>
          <div className="mt-1.5 flex-1 space-y-1 overflow-y-auto">
            {recentReceipts.length === 0 ? (
              <div className="rounded border border-[#1a3448] bg-[#04101a] p-1.5 text-[8.5px] text-[#7390a3]">
                Awaiting first FocusDirector SHA-256 receipt…
              </div>
            ) : (
              recentReceipts.map((r) => {
                const selected = inspectedReceipt?.receipt_id === r.receipt_id;
                const isHoldRec = r.decision === "HOLD_VETO";
                return (
                  <button
                    key={r.receipt_id}
                    type="button"
                    onClick={() => (onInspectReceipt ? onInspectReceipt(r) : onOpenAudit())}
                    className={`block w-full rounded border p-1.5 text-left transition ${
                      selected
                        ? "border-[#e5be67] bg-[#e5be67]/15"
                        : isHoldRec
                          ? "border-rose-500/45 bg-rose-950/20 hover:border-rose-400"
                          : "border-[#1a3448] bg-[#04101a]/80 hover:border-[#4fd1b5]/60"
                    }`}
                  >
                    <div className="flex items-center justify-between text-[8.5px]">
                      <span className="font-bold text-[#edf4f7]">
                        #{r.sequence} {r.station} · {r.domain_tag}
                      </span>
                      <span className={isHoldRec ? "text-rose-300" : "text-[#4fd1b5]"}>{r.decision}</span>
                    </div>
                    <div className="truncate text-[8px] text-[#8ea6b5]">{r.trigger}</div>
                    <div className="truncate text-[8px] text-cyan-300/90">sha256:{shortSha(r.current_hash, 10, 8)}</div>
                  </button>
                );
              })
            )}
          </div>
        </div>
      </div>

      <div className="mt-2 shrink-0 border-t border-[#1b364a] pt-1.5 font-mono text-[8.5px] text-[#7390a3]">
        <div className={isHardHold ? "font-bold text-rose-400" : isLiveArmed ? "font-semibold text-[#4fd1b5]" : ""}>
          {isHardHold
            ? "POSTURE: HARD HOLD (HITL LOCKED)"
            : isLiveArmed
              ? "LIVE ORDERS: ARMED (10-9-1 UNITY)"
              : "LIVE ORDERS: LOCKED OFF (HOLD)"}
        </div>
        <div>HANDS: {actionArmed ? "ARMED (GROUNDED)" : "DRY-RUN"} · ZERO MOCKS</div>
      </div>
    </aside>
  );
}
