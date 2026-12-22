import { useMemo, useState } from "react";
import { GUARDED_MUTATIONS } from "../bridgeConfig";
import {
  FailClosedState,
  GlassPanel,
  MetricTile,
  TwoStepArmControl,
  fmtCompactUsd,
  fmtNum,
  fmtSigned,
} from "../BridgePrimitives";

export function Station03MeshMarkets({ workspace, telemetry }) {
  const { ledger, organism, fullCoverage, mcpState, executeGuardedAction } = telemetry;
  const [compQuery, setCompQuery] = useState("");
  const components = organism?.components || [];
  const filteredComponents = useMemo(() => {
    const q = compQuery.trim().toLowerCase();
    if (!q) return components;
    return components.filter(
      (c) =>
        String(c.name || "").toLowerCase().includes(q) ||
        String(c.layer || "").toLowerCase().includes(q) ||
        String(c.status || "").toLowerCase().includes(q)
    );
  }, [components, compQuery]);

  // Workspace 03: Unified Mesh (48-adapter Grand Unified + 2-step toggle, Network Integrity, :8790 connectome/seats)
  if (workspace === "03") {
    const gu = ledger.f_grand_unified?.data ?? organism?.grandUnified ?? null;
    const net = ledger.f_network_integrity?.data ?? organism?.networkIntegrity ?? null;
    const gears = ledger.f_hnc_gears?.data ?? organism?.hncGears ?? null;
    const connectome = ledger.o_cog_connectome?.data ?? null;
    const seats = ledger.o_seats?.data ?? null;
    const adapters = gu?.wiringMatrix?.modules || gu?.adapters || [];

    const liveSeatMap = {
      orca: ledger.o_seat_orca?.data?.available === true,
      "market-status": ledger.o_seat_market?.data?.available === true,
      circulation: ledger.o_seat_circ?.data?.available === true,
      gateway: ledger.o_healthz?.status === "live",
      frontend: true,
    };

    return (
      <div className="grid h-full min-h-0 grid-cols-1 gap-2.5 lg:grid-cols-12">
        <GlassPanel
          title="03 · Grand Unified 48-Adapter Wiring Matrix"
          subtitle="2-step guarded adapter toggles & WS/Chirp/Mycelium mesh"
          port="3000"
          path="/api/grand-unified"
          status={ledger.f_grand_unified?.status}
          accent="mint"
          className="lg:col-span-6"
        >
          {!gu ? (
            <FailClosedState title="UNIFIED MESH OFFLINE" source=":3000 /api/grand-unified" />
          ) : (
            <div className="space-y-2">
              <div className="grid grid-cols-3 gap-1.5">
                <MetricTile label="Interconnectivity" value={`${gu.interconnectivityScorePct ?? "—"}%`} sub={`${gu.wiringMatrix?.onlineWiredCount ?? "—"}/${gu.wiringMatrix?.totalModules ?? adapters.length} wired`} accent="mint" />
                <MetricTile label="WS Mesh" value={`${gu.wsMesh?.connectedStreams ?? 0}/${gu.wsMesh?.totalStreams ?? 4}`} sub={`${(gu.wsMesh?.totalFramesIngested ?? 0).toLocaleString()} frames`} accent="gold" />
                <MetricTile label="HNC Gears" value={gears?.allGearsLocked ? "8/8 LOCKED" : `${(gears?.gears || []).filter((g) => g.status === "ENGAGED_LOCKED").length}/8`} sub={`Chirp ${(gu.chirpBus?.totalChirpsEmitted ?? 0).toLocaleString()}`} accent="cyan" />
              </div>

              <div className="space-y-1 font-mono text-[9.5px]">
                {adapters.slice(0, 24).map((ad) => (
                  <div key={ad.id || ad.name} className="flex items-center justify-between gap-2 rounded border border-[#1a3448]/80 bg-[#04101a]/80 px-2 py-1">
                    <div className="min-w-0">
                      <span className="truncate font-semibold text-[#edf4f7]">{ad.name || ad.id}</span>
                      <span className="ml-2 text-[#7390a3]">{ad.category || ad.layer || ""}</span>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <span className={ad.enabled !== false && ad.online !== false ? "text-[#4fd1b5]" : "text-amber-300"}>
                        {ad.enabled !== false && ad.online !== false ? "WIRED" : "BYPASSED"}
                      </span>
                      <TwoStepArmControl
                        compact
                        label="Toggle"
                        confirmLabel="FLIP"
                        onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.adapterToggle, { id: ad.id || ad.name })}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </GlassPanel>

        <GlassPanel
          title="Network Integrity & Live Runtime Seats"
          subtitle=":3000 WS RTT probe & :8790 seats (8888 Orca, 8791 market status, etc.)"
          port="8790"
          path="/api/seats"
          status={ledger.o_seats?.status}
          accent="cyan"
          className="lg:col-span-3"
        >
          <div className="space-y-2">
            <MetricTile
              label="Mean WS RTT"
              value={net?.meanWsLatencyMs != null ? `${net.meanWsLatencyMs} ms` : "—"}
              sub={`SSE clients ${net?.sseSubscribersActive ?? "—"}`}
              accent="mint"
            />
            {!seats ? (
              <FailClosedState title="SEATS OFFLINE" source=":8790 /api/seats" />
            ) : (
              <div className="space-y-1 font-mono text-[9.5px]">
                {(seats.seats || seats.items || []).map((st, idx) => {
                  const seatUp = Boolean(
                    liveSeatMap[st.id] || st.alive || st.online || st.status === "up"
                  );
                  return (
                    <div key={st.id || st.name || idx} className="flex items-center justify-between rounded border border-[#1a3448] bg-[#04101a]/80 px-2 py-1">
                      <span className="truncate text-[#edf4f7]">
                        {st.label || st.name || st.id} {st.was ? `· ${st.was.replace("port ", ":")}` : ""}
                      </span>
                      <span className={seatUp ? "font-semibold text-[#4fd1b5]" : "text-amber-300"}>
                        {seatUp ? "UP" : "STANDBY"}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </GlassPanel>

        <GlassPanel
          title="Operator Connectome Graph"
          subtitle="Live :8790 cognitive topology"
          port="8790"
          path="/api/cognition/connectome"
          status={ledger.o_cog_connectome?.status}
          accent="gold"
          className="lg:col-span-3"
        >
          {!connectome ? (
            <FailClosedState title="CONNECTOME OFFLINE" source=":8790 /api/cognition/connectome" />
          ) : (
            <pre className="whitespace-pre-wrap break-all rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px] text-[#9cb4c3]">
              {JSON.stringify(connectome, null, 2).slice(0, 2200)}
            </pre>
          )}
        </GlassPanel>
      </div>
    );
  }

  // Workspace 06: Master Launcher DAG (86-Component DAG + 2-Step Launch/Stop/Toggle)
  if (workspace === "06") {
    const liveSeatMap = {
      orca: ledger.o_seat_orca?.data?.available === true,
      "market-status": ledger.o_seat_market?.data?.available === true,
      circulation: ledger.o_seat_circ?.data?.available === true,
      gateway: ledger.o_healthz?.status === "live",
      frontend: true,
    };

    return (
      <GlassPanel
        title={`06 · Master Launcher DAG (${components.length} Components)`}
        subtitle="Canonical DAG lifecycle — armed live, paper & guarded controls behind 2-step Arm/Confirm"
        port="3000"
        path="/api/organism/state"
        status={organism ? "live" : "offline"}
        accent="gold"
        className="h-full"
        rightSlot={
          <div className="flex flex-wrap items-center gap-1.5">
            <TwoStepArmControl
              compact
              label="Armed Live"
              confirmLabel="BOOT LIVE"
              onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.launcherLaunch, { mode: "armed-live" })}
            />
            <TwoStepArmControl
              compact
              label="Launch Paper"
              confirmLabel="BOOT PAPER"
              onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.launcherLaunch, { mode: "full-paper" })}
            />
            <TwoStepArmControl
              compact
              label="Guarded"
              confirmLabel="GUARDED"
              onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.launcherLaunch, { mode: "guarded" })}
            />
            <TwoStepArmControl
              compact
              label={organism?.brain?.multiverseEnabled ? "Multiverse ON" : "Multiverse"}
              confirmLabel="FLIP"
              onConfirm={() =>
                executeGuardedAction(GUARDED_MUTATIONS.multiverseToggle, {
                  enabled: !organism?.brain?.multiverseEnabled,
                })
              }
            />
            <TwoStepArmControl
              compact
              danger
              label="Stop"
              confirmLabel="STOP ALL"
              onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.launcherStop)}
            />
          </div>
        }
      >
        {!organism ? (
          <FailClosedState title="LAUNCHER DAG OFFLINE" source=":3000 /api/organism/state" />
        ) : (
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex gap-2 font-mono text-[10px]">
                <span className="text-[#4fd1b5]">Running: {organism.summary?.running ?? 0}</span>
                <span className="text-[#8ea6b5]">Total: {organism.summary?.totalComponents ?? components.length}</span>
                <span className="text-amber-300">Safety-Gated: {organism.summary?.blocked ?? 0}</span>
              </div>
              <input
                type="text"
                value={compQuery}
                onChange={(e) => setCompQuery(e.target.value)}
                placeholder="Filter 86 DAG components..."
                aria-label="Filter DAG components"
                className="w-60 rounded border border-[#24435a] bg-[#04101a] px-2 py-1 font-mono text-[10px] text-[#edf4f7] focus:border-[#4fd1b5] focus:outline-none"
              />
            </div>

            <div className="grid grid-cols-1 gap-1.5 md:grid-cols-2 xl:grid-cols-3">
              {filteredComponents.map((c) => (
                <div key={c.name} className="flex items-center justify-between gap-2 rounded-lg border border-[#1a3448] bg-[#04101a]/85 px-2.5 py-1.5 font-mono text-[9.5px]">
                  <div className="min-w-0">
                    <div className="truncate font-semibold text-[#edf4f7]">{c.name}</div>
                    <div className="truncate text-[8.5px] text-[#7390a3]">{c.layer} · {c.kind}</div>
                  </div>
                  <div className="flex shrink-0 items-center gap-1.5">
                    <span className={c.status === "running" ? "text-[#4fd1b5]" : "text-amber-300"}>{String(c.status).toUpperCase()}</span>
                    <TwoStepArmControl
                      compact
                      label="Flip"
                      confirmLabel="OK"
                      onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.launcherToggle, { name: c.name })}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </GlassPanel>
    );
  }

  // Workspace 07: Trading & Orca (Portfolio/Whales, 20s BTC Hydro, HNC Gate G5 Guard, MCP exchanges_gate, :8790 terminal/Orca/switchboard)
  const fusion = ledger.f_fusion_console?.data ?? null;
  const hydro = ledger.f_hydro_state?.data ?? null;
  const execGuard = fullCoverage?.research_solar_telemetry?.trading_execution_guard ?? null;
  const termState = ledger.o_terminal_state?.data ?? null;
  const switchboard = ledger.o_switchboard?.data ?? null;
  const orcaProbe = ledger.o_seat_orca?.data ?? null;
  const mcpGate = mcpState?.exchangesGate ?? null;
  const allFlags = (switchboard?.groups || []).flatMap((g) => g.flags || []);
  const liveFlag = allFlags.find((f) => f.id === "AUREON_LIVE_TRADING");
  const isLiveArmed = Boolean(
    liveFlag?.enabled ||
      String(organism?.tradingMode || "").startsWith("live/real-orders") ||
      termState?.live_trading === true
  );
  const featuredFlagIds = [
    "AUREON_LIVE_TRADING",
    "AUREON_LOCAL_ACTIONS_ARMED",
    "AUREON_SOUL_ACT",
    "AUREON_SOVEREIGN_MODE",
    "AUREON_ACCEPT_LIVE_RISK",
    "AUREON_GROUND_LOCAL_ACTIONS",
    "AUREON_CONNECTOME_SWEEP",
    "AUREON_AURIS_AUTOSTART",
    "AUREON_LLM_OFFLINE",
  ];
  const featuredFlags = featuredFlagIds
    .map((fid) => allFlags.find((f) => f.id === fid))
    .filter(Boolean);

  return (
    <div className="grid h-full min-h-0 grid-cols-1 gap-2.5 lg:grid-cols-12">
      {/* Col 1 (5 cols): Live Venue Balances, Positions, Unified Trader & Whales */}
      <GlassPanel
        title={isLiveArmed ? "07 · Multi-Venue Portfolio & Live Execution" : "07 · Multi-Venue Portfolio & Whale Flow"}
        subtitle={
          isLiveArmed
            ? `LIVE ARMED · ${organism?.tradingMode || "10-9-1 HNC/Auris + Queen Conscience gated"}`
            : "Live authenticated venue telemetry · order gate standby"
        }
        port="3000"
        path="/api/frontier/fusion-trading-console"
        status={ledger.f_fusion_console?.status}
        accent={isLiveArmed ? "mint" : "gold"}
        className="lg:col-span-5"
        rightSlot={
          <TwoStepArmControl
            compact
            label="Orca Proof"
            confirmLabel="SYNC"
            onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.orcaRefreshProof)}
          />
        }
      >
        {!fusion && !organism && !termState ? (
          <FailClosedState title="PORTFOLIO TELEMETRY OFFLINE" source=":3000 /api/frontier/fusion-trading-console & :8790 /api/terminal-state" />
        ) : (
          <div className="space-y-2">
            <div className="grid grid-cols-3 gap-1.5">
              <MetricTile
                label="Organism Equity"
                value={fmtCompactUsd(organism?.portfolio?.totalEquityUsd ?? fusion?.balances?.totalEquityUsd)}
                sub={organism?.tradingMode || (isLiveArmed ? "live/real-orders" : "paper/read-only")}
                accent="gold"
              />
              <MetricTile
                label="Open P&L"
                value={fmtSigned(organism?.portfolio?.pnlTotalUsd, 2, " USD")}
                sub={`Live ${(fusion?.liveOpenTrades || []).length} · Paper ${(fusion?.paperPositions || []).length}`}
                accent={(organism?.portfolio?.pnlTotalUsd ?? 0) >= 0 ? "mint" : "rose"}
              />
              <MetricTile
                label="Orca Seat :8888"
                value={orcaProbe?.available ? "ONLINE (:8888)" : "STANDBY"}
                sub={orcaProbe?.available ? "Health OK · Live proxy" : "Awaiting orca_seat"}
                accent={orcaProbe?.available ? "mint" : "cyan"}
              />
            </div>

            {fusion?.balances && (
              <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px]">
                <div className="mb-1 text-[9px] uppercase text-[#e5be67]">
                  {isLiveArmed ? "Armed Live Venue Balances" : "Authenticated Venue Balances"}
                </div>
                <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-3">
                  <div className="rounded border border-[#173044] bg-[#061420] px-2 py-1">
                    <div className="text-[8.5px] text-[#7390a3]">Capital.com (GBP)</div>
                    <div className="font-semibold tabular-nums text-[#4fd1b5]">
                      {fusion.balances.capitalEquityGbp != null ? `£${Number(fusion.balances.capitalEquityGbp).toFixed(2)}` : "—"}
                    </div>
                  </div>
                  <div className="rounded border border-[#173044] bg-[#061420] px-2 py-1">
                    <div className="text-[8.5px] text-[#7390a3]">Alpaca (USD)</div>
                    <div className="font-semibold tabular-nums text-[#4fd1b5]">
                      {fmtCompactUsd(fusion.balances.alpacaEquityUsd)}
                    </div>
                  </div>
                  <div className="rounded border border-[#173044] bg-[#061420] px-2 py-1">
                    <div className="text-[8.5px] text-[#7390a3]">Kraken (USD)</div>
                    <div className="font-semibold tabular-nums text-[#4fd1b5]">
                      {fmtCompactUsd(fusion.balances.krakenEquityUsd)}
                    </div>
                  </div>
                  <div className="rounded border border-[#173044] bg-[#061420] px-2 py-1">
                    <div className="text-[8.5px] text-[#7390a3]">24h Realized (GBP)</div>
                    <div className="font-semibold tabular-nums text-[#e5be67]">
                      {fusion.balances.realized24hGbp != null ? `£${Number(fusion.balances.realized24hGbp).toFixed(2)}` : "—"}
                    </div>
                  </div>
                  <div className="rounded border border-[#173044] bg-[#061420] px-2 py-1">
                    <div className="text-[8.5px] text-[#7390a3]">Combined Equity</div>
                    <div className="font-semibold tabular-nums text-[#edf4f7]">
                      {fmtCompactUsd(fusion.balances.combinedEquityUsd ?? fusion.balances.cashAvailableUsd)}
                    </div>
                  </div>
                  <div className="rounded border border-[#173044] bg-[#061420] px-2 py-1">
                    <div className="text-[8.5px] text-[#7390a3]">Harvester Treasury</div>
                    <div className="font-semibold tabular-nums text-cyan-300">
                      {fmtCompactUsd(fusion.balances.harvesterTreasuryUsd)}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {termState && (
              <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px]">
                <div className="mb-1 flex items-center justify-between text-[9px] uppercase text-[#4fd1b5]">
                  <span>:8790 Unified Market Trader Runtime</span>
                  <span className="text-[#e5be67]">
                    {termState.mode || (termState.dry_run === false ? "LIVE" : "STATUS")} ·{" "}
                    {termState.runtime_watchdog?.severity || (termState.stale ? "stale" : "healthy")}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-1 text-[9px] text-[#9cb4c3]">
                  <div>Tick Age: {termState.runtime_watchdog?.last_tick_age_sec != null ? `${termState.runtime_watchdog.last_tick_age_sec}s` : "—"}</div>
                  <div>Open Pos: {String(termState.runtime_watchdog?.open_positions ?? false)}</div>
                  <div>Executor: {String(termState.executor_enabled ?? termState.order_execution?.executor_enabled ?? isLiveArmed)}</div>
                  <div>Status File: {termState.runtime_watchdog?.status_file_fresh ? "FRESH" : "SYNCING"}</div>
                </div>
              </div>
            )}
          </div>
        )}
      </GlassPanel>

      {/* Col 2 (4 cols): HNC Gate G5 Execution Guard + MCP Charlie HOLD Gate */}
      <GlassPanel
        title="HNC Gate G5 Execution Guard & MCP HOLD Gate"
        subtitle="Ionospheric/RF storm protection & Charlie read-only gate"
        port="8077"
        path="exchanges_gate"
        status={ledger.mcp_exchanges_gate?.status}
        accent="cyan"
        className="lg:col-span-4"
      >
        <div className="space-y-2">
          {!execGuard ? (
            <FailClosedState title="GATE G5 GUARD STANDBY" source="state/aureon_research_solar_telemetry.json" />
          ) : (
            <>
              <div className="grid grid-cols-2 gap-1.5">
                <MetricTile
                  label="HNC Gate G5"
                  value={execGuard.hnc_g5_verdict || "—"}
                  sub={`Storm Veto: ${String(execGuard.storm_veto_recommended)}`}
                  accent={execGuard.hnc_g5_verdict === "PASS" ? "mint" : "rose"}
                />
                <MetricTile
                  label="Ionosphere Buffer"
                  value={`${fmtNum(execGuard.ionospheric_slippage_buffer_bps, 2, " bps")}`}
                  sub={`Vol Mult ×${fmtNum(execGuard.recommended_volatility_buffer_mult, 2)}`}
                  accent="gold"
                />
              </div>
              <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px]">
                <div className="mb-1 text-[9px] uppercase text-[#8ea6b5]">Bucket Probability Deltas</div>
                <div className="grid grid-cols-2 gap-1">
                  {Object.entries(execGuard.bucket_probability_deltas || {}).map(([k, v]) => (
                    <div key={k} className="flex justify-between">
                      <span className="text-[#9cb4c3]">{k}</span>
                      <span className="tabular-nums text-[#edf4f7]">{fmtSigned(v, 3)}</span>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}

          {!mcpGate ? (
            <FailClosedState title="MCP CHARLIE GATE OFFLINE" source=":8077/mcp exchanges_gate" />
          ) : (
            <div className="rounded-lg border border-cyan-500/35 bg-cyan-950/20 p-2 font-mono text-[9.5px]">
              <div className="font-bold text-cyan-300">MCP CHARLIE GATE: {mcpGate.decision || "HOLD"}</div>
              <div className="mt-0.5 text-[#dbe9f0]">
                live_orders={String(mcpGate.live_orders)} · execute={String(mcpGate.execute)} · read_gated={String(mcpGate.read_gated)}
              </div>
            </div>
          )}
        </div>
      </GlassPanel>

      {/* Col 3 (3 cols): 20s BTC Hydro Pipeline + Interactive Armed Feature Switchboard */}
      <GlassPanel
        title="20s BTC Hydro & Armed Switchboard"
        subtitle="2-step armed feature flags (encrypted store) & Hydro loop"
        port="8790"
        path="/api/switchboard"
        status={ledger.o_switchboard?.status}
        accent="mint"
        className="lg:col-span-3"
        rightSlot={
          <TwoStepArmControl
            compact
            label="Hydro Tick"
            confirmLabel="RUN"
            onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.hydroExecutePaper)}
          />
        }
      >
        <div className="space-y-2">
          {hydro ? (
            <div className="grid grid-cols-2 gap-1.5">
              <MetricTile label="Hydro" value={hydro.status || hydro.regime || "ACTIVE"} sub={`BTC ${fmtCompactUsd(hydro.btcPriceUsd ?? hydro.spotPrice)}`} accent="mint" />
              <MetricTile
                label="Switchboard"
                value={switchboard?.summary ? `${switchboard.summary.enabled}/${switchboard.summary.total}` : "—"}
                sub={`Armed ${switchboard?.summary?.armed ?? 0}/${switchboard?.summary?.hard_boundary_total ?? 7} hard`}
                accent="gold"
              />
            </div>
          ) : (
            <FailClosedState title="HYDRO PIPELINE OFFLINE" source=":3000 /api/hydro/state" />
          )}

          {featuredFlags.length > 0 && (
            <div className="space-y-1 font-mono text-[9px]">
              {featuredFlags.map((flag) => (
                <div
                  key={flag.id}
                  className="flex items-center justify-between gap-1.5 rounded border border-[#1a3448] bg-[#04101a]/85 px-2 py-1"
                >
                  <div className="min-w-0">
                    <div className="truncate font-semibold text-[#edf4f7]">{flag.label}</div>
                    <div className="truncate text-[8px] text-[#7390a3]">
                      {flag.kind === "hard_boundary" ? "HARD" : "SAFE"} · {flag.enabled ? "ON" : "OFF"}
                    </div>
                  </div>
                  <TwoStepArmControl
                    compact
                    danger={flag.kind === "hard_boundary" && !flag.enabled}
                    label={flag.enabled ? "ON" : "OFF"}
                    confirmLabel={flag.enabled ? "DISARM" : "ARM"}
                    onConfirm={() =>
                      executeGuardedAction(GUARDED_MUTATIONS.switchboardToggle, {
                        flagId: flag.id,
                        enabled: !flag.enabled,
                        confirm: flag.id,
                      })
                    }
                  />
                </div>
              ))}
            </div>
          )}
        </div>
      </GlassPanel>
    </div>
  );
}
