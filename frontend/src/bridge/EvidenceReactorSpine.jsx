import { FileCheck2, ShieldAlert, ShieldCheck } from "lucide-react";
import { shortSha } from "./BridgePrimitives";

export function EvidenceReactorSpine({ telemetry, onOpenAudit }) {
  const { ledger, organism, fullCoverage, mcpState } = telemetry;

  const eegVerify = ledger.f_eeg_verify?.data;
  const genomeVerify = ledger.f_genome_verify?.data;
  const councilLedger = ledger.f_council_ledger?.data;
  const releaseLedger = ledger.o_release_ledger?.data;
  const auris7b = fullCoverage?.dr_auris_7b_state;
  const g5 = fullCoverage?.research_solar_telemetry?.hnc_gate_g5;
  const mcpGate = mcpState?.exchangesGate;
  const switchFlags = (ledger.o_switchboard?.data?.groups || []).flatMap((g) => g.flags || []);
  const liveFlag = switchFlags.find((f) => f.id === "AUREON_LIVE_TRADING");
  const isLiveArmed = Boolean(
    liveFlag?.enabled ||
      String(organism?.tradingMode || "").startsWith("live/real-orders") ||
      ledger.o_terminal_state?.data?.live_trading === true
  );
  const actionArmed = ledger.o_action_status?.data?.armed === true;

  const rows = [
    {
      code: "L01",
      label: "Silicon EEG Chain",
      port: ":3000",
      ok: eegVerify?.chainIntact === true,
      ready: Boolean(eegVerify),
      meta: eegVerify ? `len ${eegVerify.chainLength ?? "—"} · ${eegVerify.chainIntact ? "VERIFIED" : "FAULT"}` : "OFFLINE",
      hash: eegVerify?.latestHash || eegVerify?.headHash || null,
    },
    {
      code: "L02",
      label: "Genome p53 Merkle",
      port: ":3000",
      ok: genomeVerify?.chainIntact === true,
      ready: Boolean(genomeVerify),
      meta: genomeVerify ? `${genomeVerify.immuneStatus || "VERIFIED"}` : "OFFLINE",
      hash: genomeVerify?.karyotypeMerkleRoot || genomeVerify?.codonParitySha256 || null,
    },
    {
      code: "L03",
      label: "Council SHA-256",
      port: ":3000",
      ok: councilLedger?.chainIntact === true,
      ready: Boolean(councilLedger),
      meta: councilLedger
        ? `${Array.isArray(councilLedger.entries) ? councilLedger.entries.length : councilLedger.count ?? 0} rows`
        : "OFFLINE",
      hash:
        Array.isArray(councilLedger?.entries) && councilLedger.entries.length > 0
          ? councilLedger.entries[councilLedger.entries.length - 1]?.entryHash ||
            councilLedger.entries[councilLedger.entries.length - 1]?.hash
          : null,
    },
    {
      code: "L04",
      label: "Py Release Ledger",
      port: ":8790",
      ok: releaseLedger?.ledger?.chain_valid === true,
      ready: Boolean(releaseLedger),
      meta: releaseLedger
        ? `${releaseLedger.ledger?.storage_state || "empty"} · ${releaseLedger.ledger?.event_count ?? 0} evts`
        : "OFFLINE",
      hash: releaseLedger?.ledger?.latest_hash || releaseLedger?.ledger?.path_digest_sha256 || null,
    },
    {
      code: "L05",
      label: "Aureon 7B Passport",
      port: "STATE",
      ok: auris7b?.aureon_7b_checkpoint?.vocab_verified === true && auris7b?.borrowed_model_fallback === false,
      ready: Boolean(auris7b),
      meta: auris7b
        ? `${auris7b.aureon_7b_checkpoint?.vocab_size ?? "—"} BPE · ${auris7b.cited_source_ids?.length ?? 0}/5`
        : "AWAITING",
      hash: auris7b?.aureon_7b_checkpoint?.weight_sha256 || null,
    },
    {
      code: "L06",
      label: "Execution & Safety Gates",
      port: "G5/MCP",
      ok: g5?.verdict === "PASS" || mcpGate?.live_orders === "refused",
      ready: Boolean(g5 || mcpGate),
      meta: isLiveArmed
        ? `G5 ${g5?.verdict || "—"} · ARMED LIVE`
        : `G5 ${g5?.verdict || "—"} · MCP ${mcpGate?.decision || "—"}`,
      hash: null,
    },
  ];

  const verifiedCount = rows.filter((r) => r.ok).length;

  return (
    <aside className="hidden w-60 shrink-0 flex-col border-l border-[#1d394e]/80 bg-[#05111b]/90 p-2.5 backdrop-blur-md xl:flex">
      <div className="flex items-center justify-between border-b border-[#1b364a] pb-2">
        <div>
          <div className="font-mono text-[10px] font-bold tracking-wider text-[#e5be67]">EVIDENCE REACTOR</div>
          <div className="font-mono text-[9px] text-[#8ea6b5]">{verifiedCount}/{rows.length} chains verified</div>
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

      <div className="mt-2 flex-1 space-y-1.5 overflow-y-auto pr-0.5">
        {rows.map((r) => {
          const Icon = r.ok ? ShieldCheck : ShieldAlert;
          const border = r.ok
            ? "border-emerald-400/35 bg-emerald-950/15"
            : r.ready
              ? "border-amber-400/35 bg-amber-950/15"
              : "border-[#1f3b50] bg-[#071624]/60";
          return (
            <button
              key={r.code}
              type="button"
              onClick={onOpenAudit}
              className={`block w-full rounded-lg border p-2 text-left font-mono transition hover:border-[#4fd1b5]/60 ${border}`}
            >
              <div className="flex items-center justify-between gap-1 text-[10px]">
                <span className="font-bold text-[#edf4f7]">
                  <span className="text-[#e5be67]">{r.code}</span> {r.label}
                </span>
                <Icon className={`h-3.5 w-3.5 shrink-0 ${r.ok ? "text-[#4fd1b5]" : "text-amber-300"}`} />
              </div>
              <div className="mt-0.5 flex items-center justify-between text-[9px] text-[#8ea6b5]">
                <span>{r.meta}</span>
                <span className="text-[#6f8a9c]">{r.port}</span>
              </div>
              {r.hash ? <div className="mt-0.5 truncate text-[9px] text-cyan-300/90">sha256:{shortSha(r.hash, 10, 8)}</div> : null}
            </button>
          );
        })}
      </div>

      <div className="mt-2 border-t border-[#1b364a] pt-2 font-mono text-[9px] text-[#7390a3]">
        <div className={isLiveArmed ? "font-semibold text-[#4fd1b5]" : ""}>
          {isLiveArmed ? "LIVE ORDERS: ARMED (10-9-1 UNITY)" : "LIVE ORDERS: LOCKED OFF (HOLD)"}
        </div>
        <div>HANDS: {actionArmed ? "ARMED (GROUNDED)" : "DRY-RUN"} · ZERO MOCKS</div>
      </div>
    </aside>
  );
}
