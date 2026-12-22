import { useMemo, useState } from "react";
import { RefreshCw, Terminal, Wifi } from "lucide-react";
import { GlassPanel, MetricTile } from "../BridgePrimitives";

export function Station05SystemHub({ telemetry }) {
  const { ledger, summary, sseOrganism, sseEeg, wsState, firehose, mcpState, reconnectAll, connectWs, syncMcp } =
    telemetry;
  const [portFilter, setPortFilter] = useState("ALL");
  const [rightTab, setRightTab] = useState("INSPECTOR");
  const [selectedId, setSelectedId] = useState("f_full_coverage");

  const rows = useMemo(() => {
    const all = Object.values(ledger);
    if (portFilter === "ALL") return all;
    return all.filter((e) => e.port === portFilter);
  }, [ledger, portFilter]);

  const selectedEntry = ledger[selectedId] || rows[0] || null;

  return (
    <div className="grid h-full min-h-0 grid-cols-1 gap-2.5 lg:grid-cols-12">
      {/* Left (7 cols): Port-Filtered 66-Endpoint Matrix */}
      <GlassPanel
        title={`09 · System Hub — ${summary.liveCount}/${summary.total} Endpoints Live`}
        subtitle="Port-filtered live telemetry matrix across :3000 Frontier, :8787 HNC, :8790 Operator & :8077 MCP"
        port="3000"
        path="/api/*"
        status={summary.liveCount > 0 ? "live" : "offline"}
        accent="mint"
        className="lg:col-span-7"
        rightSlot={
          <div className="flex flex-wrap items-center gap-1 font-mono text-[9.5px]">
            {["ALL", "3000", "8787", "8790", "8077"].map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPortFilter(p)}
                className={`rounded border px-1.5 py-0.5 transition ${
                  portFilter === p
                    ? "border-[#e5be67] bg-[#e5be67]/15 text-[#e5be67]"
                    : "border-[#234359] bg-[#04101a] text-[#8ea6b5] hover:text-[#edf4f7]"
                }`}
              >
                {p === "ALL" ? `ALL (${summary.total})` : `:${p} (${summary.byPort[p]?.live ?? 0}/${summary.byPort[p]?.total ?? 0})`}
              </button>
            ))}
          </div>
        }
      >
        <div className="overflow-x-auto">
          <table className="w-full text-left font-mono text-[9.5px]">
            <thead>
              <tr className="border-b border-[#1d394e] text-[#7390a3]">
                <th className="py-1">Port</th>
                <th className="py-1">Endpoint</th>
                <th className="py-1">Status</th>
                <th className="py-1 text-right">HTTP</th>
                <th className="py-1 text-right">RTT</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#13293a]/60">
              {rows.map((ep) => {
                const active = selectedEntry?.id === ep.id;
                const stColor =
                  ep.status === "live"
                    ? "text-[#4fd1b5]"
                    : ep.status === "honest_unavailable"
                      ? "text-amber-300"
                      : "text-rose-300";
                return (
                  <tr
                    key={ep.id}
                    onClick={() => {
                      setSelectedId(ep.id);
                      setRightTab("INSPECTOR");
                    }}
                    className={`cursor-pointer transition hover:bg-[#0c2334]/70 ${active ? "bg-[#0e2a3f]/80" : ""}`}
                  >
                    <td className="py-1 pr-2 font-semibold text-[#e5be67]">:{ep.port}</td>
                    <td className="py-1 pr-2 text-[#edf4f7]">
                      <div>{ep.rawPath}</div>
                      <div className="text-[8.5px] text-[#7390a3]">{ep.label}</div>
                    </td>
                    <td className={`py-1 pr-2 font-semibold uppercase ${stColor}`}>{ep.status}</td>
                    <td className="py-1 pr-2 text-right tabular-nums text-[#9cb4c3]">{ep.httpCode ?? "—"}</td>
                    <td className="py-1 text-right tabular-nums text-[#8ea6b5]">{ep.latencyMs != null ? `${ep.latencyMs}ms` : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </GlassPanel>

      {/* Right (5 cols): Transports + Raw JSON Inspector / MCP Tab / Combined ThoughtBus Firehose */}
      <div className="flex min-h-0 flex-col gap-2.5 lg:col-span-5">
        <div className="grid shrink-0 grid-cols-3 gap-1.5">
          <MetricTile
            label="SSE Streams"
            value={`${(sseOrganism.connected ? 1 : 0) + (sseEeg.connected ? 1 : 0)}/2 LIVE`}
            sub={`Org #${sseOrganism.count} · EEG #${sseEeg.count}`}
            accent={sseOrganism.connected && sseEeg.connected ? "mint" : "amber"}
          />
          <MetricTile
            label="MCP :8077/mcp"
            value={mcpState.connected ? `MCP ${mcpState.toolsCount}T` : "OFFLINE"}
            sub={mcpState.serverInfo?.name || mcpState.error || "Streamable HTTP"}
            accent={mcpState.connected ? "cyan" : "amber"}
          />
          <MetricTile
            label="Bridge WS"
            value={wsState.status.toUpperCase()}
            sub={`Msgs ${wsState.messages}`}
            accent={wsState.status === "connected" ? "mint" : "default"}
          />
        </div>

        <GlassPanel
          title={
            rightTab === "MCP"
              ? `MCP :8077 Inspector (${mcpState.toolsCount} Tools)`
              : rightTab === "FIREHOSE"
                ? `Combined ThoughtBus Firehose (${firehose.length})`
                : `Raw JSON · ${selectedEntry?.rawPath || "Select Endpoint"}`
          }
          port={rightTab === "MCP" ? "8077" : selectedEntry?.port || "3000"}
          status={rightTab === "MCP" ? (mcpState.connected ? "live" : "offline") : selectedEntry?.status}
          accent={rightTab === "MCP" ? "cyan" : "gold"}
          className="flex-1"
          rightSlot={
            <div className="flex items-center gap-1 font-mono text-[9.5px]">
              {["INSPECTOR", "MCP", "FIREHOSE"].map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setRightTab(t)}
                  className={`rounded border px-1.5 py-0.5 ${
                    rightTab === t
                      ? "border-cyan-400 bg-cyan-500/20 text-cyan-200"
                      : "border-[#234359] bg-[#04101a] text-[#8ea6b5]"
                  }`}
                >
                  {t}
                </button>
              ))}
              <button
                type="button"
                onClick={reconnectAll}
                title="Reconnect SSE & refresh all"
                className="rounded border border-[#234359] bg-[#061522] p-1 text-[#4fd1b5] hover:border-[#4fd1b5]"
              >
                <RefreshCw className="h-3 w-3" />
              </button>
              <button
                type="button"
                onClick={connectWs}
                title="Probe optional WS /bridge-ws/command-stream"
                className="rounded border border-[#234359] bg-[#061522] p-1 text-[#e5be67] hover:border-[#e5be67]"
              >
                <Wifi className="h-3 w-3" />
              </button>
            </div>
          }
        >
          {rightTab === "MCP" ? (
            <div className="space-y-2 font-mono text-[9.5px]">
              <div className="flex items-center justify-between">
                <span className="text-cyan-300">
                  {mcpState.connected ? `${mcpState.serverInfo?.name} v${mcpState.serverInfo?.version || "—"}` : "MCP :8077 Offline"}
                </span>
                <button
                  type="button"
                  onClick={() => void syncMcp()}
                  className="rounded border border-cyan-400/40 bg-cyan-500/10 px-2 py-0.5 text-[9px] text-cyan-200"
                >
                  Sync MCP
                </button>
              </div>
              {mcpState.tools.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {mcpState.tools.map((t) => (
                    <span key={t.name} className="rounded border border-cyan-400/35 bg-cyan-950/30 px-1.5 py-0.5 text-[9px] text-cyan-200">
                      {t.name}
                    </span>
                  ))}
                </div>
              )}
              <pre className="whitespace-pre-wrap break-all rounded-lg border border-[#1a3448] bg-[#030b12] p-2 text-[9px] text-[#9cb4c3]">
                {JSON.stringify({ auris_nodes: mcpState.aurisNodes, exchanges_gate: mcpState.exchangesGate }, null, 2)}
              </pre>
            </div>
          ) : rightTab === "FIREHOSE" ? (
            <div className="space-y-1.5 font-mono text-[9.5px]">
              {firehose.length === 0 ? (
                <div className="flex items-center gap-1.5 text-[#8ea6b5]">
                  <Terminal className="h-3.5 w-3.5" />
                  <span>Awaiting real ThoughtBus messages from :3000 SSE / :8790 bus…</span>
                </div>
              ) : (
                firehose.map((msg) => (
                  <div key={msg._key} className="rounded border border-[#1a3448]/80 bg-[#04101a]/80 p-1.5">
                    <div className="flex items-center justify-between text-[8.5px] text-[#7390a3]">
                      <span className="font-semibold text-[#4fd1b5]">
                        [{msg.source}] {msg.topic}
                      </span>
                      <span>{String(msg.timestamp || "").slice(11, 19)}</span>
                    </div>
                    <div className="mt-0.5 break-words text-[#dbe9f0]">{msg.message}</div>
                  </div>
                ))
              )}
            </div>
          ) : (
            <pre className="whitespace-pre-wrap break-all rounded-lg border border-[#1a3448] bg-[#030b12] p-2.5 font-mono text-[9.5px] text-[#9cb4c3]">
              {selectedEntry?.data
                ? JSON.stringify(selectedEntry.data, null, 2).slice(0, 14000)
                : JSON.stringify({ status: selectedEntry?.status, httpCode: selectedEntry?.httpCode, error: selectedEntry?.error }, null, 2)}
            </pre>
          )}
        </GlassPanel>
      </div>
    </div>
  );
}
