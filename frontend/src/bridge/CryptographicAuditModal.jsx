import { Download, ShieldCheck, X } from "lucide-react";
import { shortSha } from "./BridgePrimitives";

export function CryptographicAuditModal({ open, onClose, telemetry }) {
  if (!open) return null;

  const { ledger, fullCoverage, mcpState, summary } = telemetry;
  const auditBundle = {
    schema: "aureon.ship-bridge.cryptographic-audit.v2.3",
    exported_at_utc: new Date().toISOString(),
    generated_values: false,
    live_trading: false,
    endpoints_live: summary.liveCount,
    endpoints_total: summary.total,
    chains: {
      L01_silicon_eeg: ledger.f_eeg_verify?.data ?? null,
      L02_silicon_genome_p53: ledger.f_genome_verify?.data ?? null,
      L03_cognitive_council: ledger.f_council_ledger?.data ?? null,
      L04_python_release_ledger: ledger.o_release_ledger?.data ?? null,
      L05_dr_auris_7b_checkpoint: fullCoverage?.dr_auris_7b_state?.aureon_7b_checkpoint ?? null,
      L05_dr_auris_7b_tokenizer_stream: fullCoverage?.dr_auris_7b_state?.tokenizer_stream ?? null,
      L06_hnc_gate_g5: fullCoverage?.research_solar_telemetry?.hnc_gate_g5 ?? null,
      L06_mcp_exchanges_gate: mcpState?.exchangesGate ?? null,
    },
  };

  function handleExportJson() {
    const blob = new Blob([JSON.stringify(auditBundle, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `aureon-v2.3-cryptographic-audit-${new Date().toISOString().replace(/[:.]/g, "-")}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  const sections = [
    { id: "L01", title: "Silicon EEG SHA-256 Chain (:3000 /api/eeg/verify-chain)", data: auditBundle.chains.L01_silicon_eeg },
    { id: "L02", title: "Silicon Genome p53 Merkle (:3000 /api/genome/verify-chain)", data: auditBundle.chains.L02_silicon_genome_p53 },
    { id: "L03", title: "7-Seat Cognitive Council Ledger (:3000 /api/council/ledger)", data: auditBundle.chains.L03_cognitive_council },
    { id: "L04", title: "Python Operator Release Ledger (:8790 /api/operator/release-ledger)", data: auditBundle.chains.L04_python_release_ledger },
    { id: "L05", title: "Dr. Auris 7B Checkpoint & Tokenizer SHA-256 (state/aureon_dr_auris_7b_state.json)", data: auditBundle.chains.L05_dr_auris_7b_checkpoint },
    { id: "L06", title: "HNC Gate G5 & MCP Charlie HOLD Gate (:3000 / :8077)", data: { g5: auditBundle.chains.L06_hnc_gate_g5, mcp: auditBundle.chains.L06_mcp_exchanges_gate } },
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#02080f]/80 p-4 backdrop-blur-md">
      <div className="flex max-h-[86vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-[#2a4e68] bg-[#071624]/95 shadow-2xl">
        <div className="flex items-center justify-between border-b border-[#1d394e] px-5 py-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-[#4fd1b5]" />
            <div>
              <h2 className="text-sm font-bold text-[#edf4f7]">Aureon OS v2.3 Cryptographic Audit &amp; Chain Proof</h2>
              <p className="font-mono text-[10px] text-[#8ea6b5]">
                Read-only verification across EEG, Genome p53, Council, Operator Release Ledger, Aureon 7B &amp; HOLD gates
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={handleExportJson}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#e5be67]/45 bg-[#e5be67]/15 px-3 py-1.5 font-mono text-[11px] font-semibold text-[#e5be67] hover:bg-[#e5be67]/25"
            >
              <Download className="h-3.5 w-3.5" />
              Export .json
            </button>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close modal"
              className="rounded-lg border border-[#234359] p-1.5 text-[#8ea6b5] hover:text-[#edf4f7]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="flex-1 space-y-3 overflow-y-auto p-4">
          {sections.map((sec) => (
            <div key={sec.id} className="rounded-xl border border-[#1d394e] bg-[#05101a]/90 p-3">
              <div className="flex items-center justify-between font-mono text-[11px]">
                <span className="font-bold text-[#e5be67]">
                  {sec.id} · <span className="text-[#edf4f7]">{sec.title}</span>
                </span>
                <span className={sec.data ? "text-[#4fd1b5]" : "text-amber-300"}>
                  {sec.data ? "LIVE RECEIPT" : "OFFLINE / AWAITING"}
                </span>
              </div>
              {sec.id === "L05" && sec.data?.weight_sha256 ? (
                <div className="mt-1 font-mono text-[10px] text-cyan-300">
                  weight_sha256: {shortSha(sec.data.weight_sha256, 16, 12)} · tokenizer_sha256: {shortSha(sec.data.tokenizer_sha256, 16, 12)}
                </div>
              ) : null}
              <pre className="mt-2 max-h-40 overflow-auto rounded-lg border border-[#142b3c] bg-[#030b12] p-2.5 font-mono text-[10px] text-[#9cb4c3]">
                {sec.data ? JSON.stringify(sec.data, null, 2) : "null (fail-closed)"}
              </pre>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
