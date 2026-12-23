import { Link } from "react-router-dom";
import { ArrowUpRight, Compass, Download, ShieldCheck } from "lucide-react";
import { GUARDED_MUTATIONS } from "../bridgeConfig";
import {
  FailClosedState,
  GlassPanel,
  HashPill,
  MetricTile,
  TwoStepArmControl,
  shortSha,
} from "../BridgePrimitives";

const CATALOG_LINKS = [
  { to: "/platform/repo-map", label: "Repo Map", desc: "Whole-repo module inventory & capability routes" },
  { to: "/platform/coverage", label: "Systems & Coverage", desc: "Package-level domain health and coverage audit" },
  { to: "/evidence", label: "Evidence & Methodology", desc: "Public verification artifacts & white-paper links" },
  { to: "/catalog", label: "Full Aureon Catalog", desc: "Browse all deep-inspection surfaces in the sidebar shell" },
];

export function Station04Governance({ workspace, telemetry, onOpenAudit }) {
  const { ledger, fullCoverage, executeGuardedAction } = telemetry;

  // Workspace 10: Operations & Telemetry (live freshness + :8790 flight test; static docs live in Catalog)
  if (workspace === "10") {
    const freshness = ledger.f_telemetry_fresh?.data ?? null;
    const opStatus = ledger.o_status?.data ?? null;
    const flightTest = ledger.o_flight_test?.data ?? null;
    const connReady = ledger.o_connections_ready?.data ?? null;

    return (
      <div className="grid h-full min-h-0 grid-cols-1 gap-2.5 lg:grid-cols-12">
        {/* Telemetry Freshness + :8790 Status & Flight Test */}
        <GlassPanel
          title="10 · Operations, Telemetry Freshness & :8790 Flight Test"
          subtitle="Live feed ages, operator readiness & flight diagnostics"
          port="8790"
          path="/api/status"
          status={ledger.o_status?.status}
          accent="mint"
          className="lg:col-span-8"
          rightSlot={
            <TwoStepArmControl
              compact
              label="Refresh All"
              confirmLabel="SYNC"
              onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.telemetryRefreshAll)}
            />
          }
        >
          <div className="space-y-2.5">
            <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
              <MetricTile label="Operator Status" value={opStatus?.status || "OFFLINE"} sub={opStatus?.mode || "guarded"} accent="mint" />
              <MetricTile label="Connections Ready" value={connReady ? `${connReady.ready ?? connReady.ok_count ?? "LIVE"}` : "—"} sub=":8790 /api/connections/readiness" accent="cyan" />
              <MetricTile label="Freshness Feed" value={freshness ? "LIVE" : "OFFLINE"} sub=":3000 /api/telemetry/freshness" accent={freshness ? "gold" : "amber"} />
              <MetricTile label="Flight Test" value={flightTest ? "AVAILABLE" : "OFFLINE"} sub=":8790 /api/flight-test" accent={flightTest ? "mint" : "amber"} />
            </div>
            <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
              {freshness ? (
                <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px]">
                  <div className="mb-1 text-[9px] uppercase text-[#e5be67]">:3000 Telemetry Freshness</div>
                  <pre className="max-h-60 overflow-auto text-[9px] text-[#9cb4c3]">{JSON.stringify(freshness, null, 2).slice(0, 2200)}</pre>
                </div>
              ) : (
                <FailClosedState title="FRESHNESS MATRIX OFFLINE" source=":3000 /api/telemetry/freshness" />
              )}
              {flightTest ? (
                <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px]">
                  <div className="mb-1 text-[9px] uppercase text-[#4fd1b5]">:8790 Flight Test</div>
                  <pre className="max-h-60 overflow-auto text-[9px] text-[#9cb4c3]">{JSON.stringify(flightTest, null, 2).slice(0, 2200)}</pre>
                </div>
              ) : (
                <FailClosedState title="FLIGHT TEST OFFLINE" source=":8790 /api/flight-test" />
              )}
            </div>
          </div>
        </GlassPanel>

        {/* Docs & repo maps live in Catalog, not on the tactical bridge */}
        <GlassPanel
          title="Docs & repo maps → Catalog"
          subtitle="Static repository sitemaps and audits stay out of the live command loop"
          port="8790"
          path="/catalog"
          status="live"
          accent="gold"
          className="lg:col-span-4"
        >
          <div className="space-y-2">
            <div className="flex items-start gap-2 rounded-lg border border-[#1d394e] bg-[#04101a]/80 p-2.5 text-[11px] text-[#9cb4c3]">
              <Compass className="mt-0.5 h-4 w-4 shrink-0 text-[#e5be67]" />
              <span>
                The Ship Bridge renders live telemetry, orbital/field overlays, and verified SHA-256 receipts only. Use
                the Catalog (or press <kbd className="rounded border border-[#234359] px-1 font-mono text-[9.5px] text-[#edf4f7]">⌘K</kbd>) for repo maps and documentation.
              </span>
            </div>
            <div className="space-y-1.5">
              {CATALOG_LINKS.map((item) => (
                <Link
                  key={item.to}
                  to={item.to}
                  className="flex items-center justify-between gap-2 rounded-lg border border-[#1a3448] bg-[#04101a]/75 px-3 py-2 transition hover:border-[#4fd1b5]/60 hover:bg-[#081c2c]"
                >
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-[#edf4f7]">{item.label}</div>
                    <div className="truncate font-mono text-[9.5px] text-[#8ea6b5]">{item.desc}</div>
                  </div>
                  <ArrowUpRight className="h-3.5 w-3.5 shrink-0 text-[#4fd1b5]" />
                </Link>
              ))}
            </div>
          </div>
        </GlassPanel>
      </div>
    );
  }

  // Workspace 11: Company Governance (SHA-256 Chains + Python Release Ledger + :8790 org/company/defense/approvals/switchboard)
  const eegVerify = ledger.f_eeg_verify?.data ?? null;
  const genomeVerify = ledger.f_genome_verify?.data ?? null;
  const councilLedger = ledger.f_council_ledger?.data ?? null;
  const releaseLedger = ledger.o_release_ledger?.data ?? null;
  const auris7b = fullCoverage?.dr_auris_7b_state ?? null;
  const opCompany = ledger.o_company?.data ?? null;
  const opOrg = ledger.o_org?.data ?? null;
  const opDefense = ledger.o_defense?.data ?? null;
  const opApprovals = ledger.o_approvals?.data ?? null;
  const opSwitchboard = ledger.o_switchboard?.data ?? null;
  const opActionStatus = ledger.o_action_status?.data ?? null;
  const liveFlag = (opSwitchboard?.groups || [])
    .flatMap((g) => g.flags || [])
    .find((f) => f.id === "AUREON_LIVE_TRADING");
  const isLiveArmed = Boolean(
    liveFlag?.enabled ||
      String(telemetry.organism?.tradingMode || "").startsWith("live/real-orders")
  );

  return (
    <div className="grid h-full min-h-0 grid-cols-1 gap-2.5 lg:grid-cols-12">
      {/* Col 1 (7 cols): SHA-256 Cryptographic Verification Matrix & Python Operator Release Ledger */}
      <GlassPanel
        title="11 · SHA-256 Cryptographic Chain Matrix & Python Release Ledger"
        subtitle="Verified EEG, Genome p53, Council, Operator Release Ledger (:8790 /api/operator/release-ledger) & Aureon 7B"
        port="8790"
        path="/api/operator/release-ledger"
        status={ledger.o_release_ledger?.status}
        accent="gold"
        className="lg:col-span-7"
        rightSlot={
          <div className="flex items-center gap-1.5">
            <TwoStepArmControl
              compact
              label="Seal Ledger"
              confirmLabel="RECORD"
              onConfirm={() =>
                executeGuardedAction(GUARDED_MUTATIONS.releaseLedgerRecord, {
                  event_type: "release_decision",
                  actor: "ship_bridge_v2.3",
                  note: "Autonomous live armed bridge operational checkpoint",
                })
              }
            />
            <button
              type="button"
              onClick={onOpenAudit}
              className="inline-flex items-center gap-1 rounded-md border border-[#e5be67]/45 bg-[#e5be67]/15 px-2.5 py-1 font-mono text-[10px] font-semibold text-[#e5be67] hover:bg-[#e5be67]/25"
            >
              <Download className="h-3 w-3" />
              Audit .json
            </button>
          </div>
        }
      >
        <div className="space-y-2.5">
          <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-3">
            <MetricTile
              label="L01 Silicon EEG Chain"
              value={eegVerify?.chainIntact ? "VERIFIED" : eegVerify ? "FAULT" : "OFFLINE"}
              sub={`Length ${eegVerify?.chainLength ?? "—"} · ${shortSha(eegVerify?.latestHash || eegVerify?.headHash)}`}
              accent={eegVerify?.chainIntact ? "mint" : "amber"}
            />
            <MetricTile
              label="L02 Genome p53 Merkle"
              value={genomeVerify?.chainIntact ? "VERIFIED" : genomeVerify ? "FAULT" : "OFFLINE"}
              sub={shortSha(genomeVerify?.karyotypeMerkleRoot)}
              accent={genomeVerify?.chainIntact ? "mint" : "amber"}
            />
            <MetricTile
              label="L03 Council Ledger"
              value={councilLedger?.chainIntact ? "VERIFIED" : councilLedger ? "FAULT" : "OFFLINE"}
              sub={`${Array.isArray(councilLedger?.entries) ? councilLedger.entries.length : 0} entries`}
              accent={councilLedger?.chainIntact ? "mint" : "amber"}
            />
            <MetricTile
              label="L04 Py Release Ledger"
              value={releaseLedger?.ledger?.chain_valid ? "CHAIN VALID" : releaseLedger ? "INVALID" : "OFFLINE"}
              sub={
                releaseLedger
                  ? `${releaseLedger.ledger?.storage_state || "empty"} · ${releaseLedger.ledger?.event_count ?? 0} events`
                  : "Awaiting :8790"
              }
              accent={releaseLedger?.ledger?.chain_valid ? "mint" : "amber"}
            />
            <MetricTile
              label="L05 Aureon 7B Weights"
              value={auris7b?.aureon_7b_checkpoint?.vocab_verified ? "65,536 BPE OK" : "AWAITING"}
              sub={shortSha(auris7b?.aureon_7b_checkpoint?.weight_sha256)}
              accent="gold"
            />
            <MetricTile
              label="Execution Posture"
              value={isLiveArmed ? "ARMED LIVE" : "HOLD (LOCKED)"}
              sub={`Hands: ${opActionStatus?.armed ? "ARMED" : "DRY-RUN"} · Ledger evidence-only`}
              accent={isLiveArmed ? "mint" : "cyan"}
            />
          </div>

          {/* Wired Python Release Ledger Detail Card */}
          {!releaseLedger ? (
            <FailClosedState
              title="RELEASE LEDGER ENDPOINT OFFLINE"
              source=":8790 /api/operator/release-ledger"
              detail="Start or reload operator_server.py to verify state/release_ledger.jsonl."
            />
          ) : (
            <div className="rounded-lg border border-emerald-500/35 bg-emerald-950/15 p-2.5 font-mono text-[10px]">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-1.5 font-bold text-[#4fd1b5]">
                  <ShieldCheck className="h-3.5 w-3.5" />
                  <span>WIRED · {releaseLedger.schema}</span>
                </div>
                <span className="text-[9.5px] text-[#9cb4c3]">
                  route: {releaseLedger.read_route} · observed {releaseLedger.observed_at_iso?.slice(0, 19)}Z
                </span>
              </div>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                <HashPill
                  label="Path Digest"
                  hash={releaseLedger.ledger?.path_digest_sha256}
                  valid={releaseLedger.ledger?.chain_valid}
                  onInspect={onOpenAudit}
                />
                {releaseLedger.ledger?.latest_hash ? (
                  <HashPill
                    label="Latest Event"
                    hash={releaseLedger.ledger.latest_hash}
                    valid={releaseLedger.ledger?.chain_valid}
                    onInspect={onOpenAudit}
                  />
                ) : null}
              </div>
              <div className="mt-1.5 text-[9.5px] text-[#8ea6b5]">
                storage_state={releaseLedger.ledger?.storage_state} · event_count={releaseLedger.ledger?.event_count} · failures={releaseLedger.ledger?.failure_count} · release_authority={String(releaseLedger.release_authority)}
              </div>
            </div>
          )}
        </div>
      </GlassPanel>

      {/* Col 2 (5 cols): Corporate Provenance & :8790 Defense / Approvals / Org */}
      <GlassPanel
        title="R&A Consulting (NI696693) & :8790 Governance"
        subtitle="Companies House identity, Innovate NI Silver, Defense gate & Approvals"
        port="8790"
        path="/api/defense"
        status={ledger.o_defense?.status}
        accent="mint"
        className="lg:col-span-5"
      >
        <div className="space-y-2">
          <div className="grid grid-cols-2 gap-1.5">
            <MetricTile label="Entity" value="NI696693" sub="R&A Consulting · Aureon Zorza" accent="gold" />
            <MetricTile label="Recognition" value="Innovate NI Silver" sub="21 July 2025 · Belfast, UK" accent="mint" />
            <MetricTile
              label=":8790 Defense"
              value={opDefense?.truth_status ? String(opDefense.truth_status).toUpperCase() : opDefense ? "ACTIVE" : "OFFLINE"}
              sub={opDefense?.note ? String(opDefense.note).slice(0, 44) : "conscience veto active"}
              accent="cyan"
            />
            <MetricTile
              label=":8790 Action Bridge"
              value={opActionStatus ? (opActionStatus.armed ? "ARMED" : "DRY-RUN") : "OFFLINE"}
              sub={`Approvals pending: ${Array.isArray(opApprovals?.pending) ? opApprovals.pending.length : opApprovals?.total ?? 0}`}
              accent={opActionStatus?.armed ? "mint" : "gold"}
            />
          </div>

          {(opCompany || opOrg || opSwitchboard) && (
            <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px]">
              <div className="mb-1 text-[9px] uppercase text-[#8ea6b5]">Live :8790 Company / Org / Switchboard</div>
              <pre className="max-h-48 overflow-auto text-[9px] text-[#9cb4c3]">
                {JSON.stringify({ company: opCompany, org: opOrg, switchboard_summary: opSwitchboard?.summary }, null, 2).slice(0, 1600)}
              </pre>
            </div>
          )}
        </div>
      </GlassPanel>
    </div>
  );
}
