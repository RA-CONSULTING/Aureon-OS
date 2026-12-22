/**
 * Aureon OS v2.3 Ship Bridge Console — Station, Workspace & 66-Endpoint Registry.
 * Zero mock data: every entry maps to a real loopback service behind Vite's proxy.
 */

export const STATIONS = [
  { id: "S01", code: "S01", label: "Planetary & Helio", workspaces: ["01", "02"] },
  { id: "S02", code: "S02", label: "Cognition & Auris 7B", workspaces: ["04", "05", "08"] },
  { id: "S03", code: "S03", label: "Mesh & Markets", workspaces: ["03", "06", "07"] },
  { id: "S04", code: "S04", label: "Governance & Ops", workspaces: ["11", "10"] },
  { id: "S05", code: "S05", label: "System Hub", workspaces: ["09"] },
];

export const WORKSPACES = [
  { id: "01", station: "S01", label: "Global Energy Radar", short: "01 Radar & Helio" },
  { id: "02", station: "S01", label: "Thermo-Fluid Observatory", short: "02 Thermo-Fluid" },
  { id: "04", station: "S02", label: "Neural & Brainwaves", short: "04 Neural EEG" },
  { id: "05", station: "S02", label: "Organism Pulse", short: "05 Pulse & Nexus" },
  { id: "08", station: "S02", label: "Queen & HNC Mind Council", short: "08 Council & 7B" },
  { id: "03", station: "S03", label: "Unified Mesh", short: "03 Unified Mesh" },
  { id: "06", station: "S03", label: "Master Launcher DAG", short: "06 Launcher DAG" },
  { id: "07", station: "S03", label: "Trading & Orca", short: "07 Trading & Orca" },
  { id: "11", station: "S04", label: "Company Governance", short: "11 Governance" },
  { id: "10", station: "S04", label: "Operations & Docs", short: "10 Ops & Docs" },
  { id: "09", station: "S05", label: "System Hub", short: "09 System Hub" },
];

export const WORKSPACE_BY_ID = Object.fromEntries(WORKSPACES.map((w) => [w.id, w]));

const f = (id, rawPath, label, station, tier = "secondary") => ({
  id,
  port: "3000",
  method: "GET",
  rawPath,
  proxyPath: `/frontier-api${rawPath}`,
  label,
  station,
  tier,
  mutating: false,
});

const s = (id, rawPath, label, station, tier = "core") => ({
  id,
  port: "8787",
  method: "GET",
  rawPath,
  proxyPath: `/stack-api${rawPath}`,
  label,
  station,
  tier,
  mutating: false,
});

const o = (id, rawPath, label, station, tier = "secondary") => ({
  id,
  port: "8790",
  method: "GET",
  rawPath,
  proxyPath: rawPath,
  label,
  station,
  tier,
  mutating: false,
});

const m = (id, rawPath, label, station) => ({
  id,
  port: "8077",
  method: "POST",
  rawPath,
  proxyPath: "/mcp-public",
  label,
  station,
  tier: "mcp",
  mutating: false,
});

export const BRIDGE_ENDPOINTS = [
  // :3000 Frontier Express v2.3 (28 read-only endpoints)
  f("f_organism_state", "/api/organism/state", "Organism Snapshot", "S02", "core"),
  f("f_full_coverage", "/api/frontier/full-coverage", "Full Coverage v2.3 Bundle", "S01", "core"),
  f("f_solar_auris", "/api/frontier/solar-auris-observatory", "Solar, Harmonics & Auris 7B", "S01", "core"),
  f("f_fluid_wave", "/api/frontier/fluid-wave-forensics", "Fluid-Wave Cycle Forensics", "S01", "core"),
  f("f_world_view", "/api/frontier/world-view", "Frontier World View", "S02", "secondary"),
  f("f_global_energy", "/api/frontier/global-energy-flow", "Global Energy Flow", "S01", "secondary"),
  f("f_fusion_console", "/api/frontier/fusion-trading-console", "Fusion Trading Console", "S03", "core"),
  f("f_energy_preds", "/api/frontier/energy-predictions", "Energy Predictions", "S01", "secondary"),
  f("f_nexus_codex", "/api/frontier/nexus-earth-codex", "Nexus Earth Codex", "S03", "secondary"),
  f("f_quantum_quackers", "/api/frontier/quantum-quackers", "Quantum Quackers Mesh", "S03", "secondary"),
  f("f_repo_unification", "/api/frontier/repo-unification", "Repo Unification", "S04", "secondary"),
  f("f_radar", "/api/radar", "Global Energy Radar", "S01", "core"),
  f("f_radar_geo", "/api/radar/geopolitical-risk", "Geopolitical Risk Index", "S01", "secondary"),
  f("f_thermo_fluid", "/api/thermo-fluid/state", "Thermo-Fluid 5-Basin State", "S01", "core"),
  f("f_hydro_state", "/api/hydro/state", "20s BTC Hydro Pipeline", "S03", "core"),
  f("f_eeg_state", "/api/eeg/state", "Silicon EEG State", "S02", "core"),
  f("f_eeg_verify", "/api/eeg/verify-chain", "Silicon EEG SHA-256 Chain", "S04", "core"),
  f("f_genome_state", "/api/genome/state", "Silicon Genome p53 State", "S02", "secondary"),
  f("f_genome_karyotype", "/api/genome/karyotype", "Silicon Genome Karyotype", "S02", "secondary"),
  f("f_genome_verify", "/api/genome/verify-chain", "Silicon Genome Merkle Chain", "S04", "core"),
  f("f_neural_state", "/api/neural/state", "64-Neuron Cortical Stack", "S02", "core"),
  f("f_council_state", "/api/council/state", "7-Seat Cognitive Council", "S02", "core"),
  f("f_council_ledger", "/api/council/ledger", "Council SHA-256 Ledger", "S04", "core"),
  f("f_grand_unified", "/api/grand-unified", "Grand Unified 48-Adapter Mesh", "S03", "core"),
  f("f_hnc_gears", "/api/hnc/gears", "HNC 8-Gear Lock Matrix", "S03", "secondary"),
  f("f_telemetry_fresh", "/api/telemetry/freshness", "Telemetry Freshness Matrix", "S04", "secondary"),
  f("f_network_integrity", "/api/network/integrity", "Network Integrity & WS RTT", "S03", "secondary"),
  f("f_repo_docs", "/api/repo/docs", "Repository Docs Index", "S04", "secondary"),

  // :8787 Python Plug-and-Play Stack Cognition Server (3 endpoints)
  s("s_healthz", "/healthz", "Stack Healthz", "S05", "core"),
  s("s_readyz", "/readyz", "Stack Readyz", "S05", "secondary"),
  s("s_cognition", "/api/cognition", "HNC Brain Proof Cognition", "S01", "core"),

  // :8790 Python Operator Gateway (31 read-only endpoints including release-ledger)
  o("o_healthz", "/healthz", "Operator Healthz", "S05", "core"),
  o("o_readyz", "/readyz", "Operator Readyz", "S05", "core"),
  o("o_status", "/api/status", "Operator Status", "S04", "core"),
  o("o_pulse", "/api/pulse", "Operator Composed Pulse", "S02", "core"),
  o("o_organism", "/api/organism", "Operator Organism", "S02", "secondary"),
  o("o_cognition", "/api/cognition", "Operator Cognition", "S02", "secondary"),
  o("o_cog_brain", "/api/cognition/brain", "Operator Brain State", "S02", "secondary"),
  o("o_cog_bus", "/api/cognition/bus", "Operator ThoughtBus", "S05", "core"),
  o("o_cog_connectome", "/api/cognition/connectome", "Connectome Graph", "S03", "secondary"),
  o("o_cog_field", "/api/cognition/field", "Canonical HNC Field", "S01", "core"),
  o("o_cog_mycelium", "/api/cognition/mycelium", "Mycelium Network", "S03", "secondary"),
  o("o_cog_substrates", "/api/cognition/substrates", "Cognition Substrates", "S01", "secondary"),
  o("o_substrates", "/api/substrates", "Physical Substrates", "S01", "core"),
  o("o_metacognition", "/api/metacognition", "Metacognition Monitor", "S02", "secondary"),
  o("o_affect", "/api/affect", "Affect Monitor", "S02", "secondary"),
  o("o_soul", "/api/soul", "Soul Deliberation", "S02", "secondary"),
  o("o_inner_work", "/api/inner-work", "Inner Work Monitor", "S02", "secondary"),
  o("o_pursuit", "/api/pursuit", "Pursuit State", "S02", "secondary"),
  o("o_consciousness", "/api/consciousness", "Consciousness Module", "S02", "secondary"),
  o("o_wave_swarm", "/api/wave-swarm", "HNC Wave Swarm", "S02", "secondary"),
  o("o_wave_device", "/api/wave-device", "Wave Device Surface", "S02", "secondary"),
  o("o_wave_relay", "/api/wave-relay", "Wave Relay Telemetry", "S02", "core"),
  o("o_defense", "/api/defense", "Defense & Conscience Gate", "S04", "core"),
  o("o_company", "/api/company", "Company Registry State", "S04", "core"),
  o("o_org", "/api/org", "Organization Structure", "S04", "secondary"),
  o("o_approvals", "/api/approvals", "Human Approvals Queue", "S04", "core"),
  o("o_switchboard", "/api/switchboard", "Feature Switchboard", "S04", "core"),
  o("o_connections_ready", "/api/connections/readiness", "Connections Readiness", "S04", "secondary"),
  o("o_seats", "/api/seats", "Live Runtime Seats (8888/etc.)", "S03", "core"),
  o("o_seat_orca", "/api/seats/orca", "Orca :8888 Live Seat Probe", "S03", "core"),
  o("o_seat_market", "/api/seats/market-status", "Market Status :8791 Probe", "S03", "secondary"),
  o("o_seat_circ", "/api/seats/circulation", "Circulation :8799 Probe", "S03", "secondary"),
  o("o_action_status", "/api/action/status", "Grounded Local Action Bridge", "S04", "core"),
  o("o_terminal_state", "/api/terminal-state", "Operator Terminal & Positions", "S03", "secondary"),
  o("o_flight_test", "/api/flight-test", "Operator Flight Test", "S04", "secondary"),
  o("o_bots", "/api/bots", "Bot Fleet Telemetry", "S03", "secondary"),
  o("o_trades", "/api/trades", "Observed Trades Ledger", "S03", "secondary"),
  o("o_release_ledger", "/api/operator/release-ledger", "Python Release Ledger (SHA-256)", "S04", "core"),

  // :8077 Public Streamable HTTP MCP Server (4 JSON-RPC 2.0 probes)
  m("mcp_initialize", "JSON-RPC initialize", "MCP Initialize Handshake", "S05"),
  m("mcp_tools_list", "JSON-RPC tools/list", "MCP Tools Discovery", "S05"),
  m("mcp_auris_nodes", "JSON-RPC tools/call auris_nodes", "MCP Auris 9-Node Read", "S02"),
  m("mcp_exchanges_gate", "JSON-RPC tools/call exchanges_gate", "MCP Charlie HOLD Gate", "S03"),
];

export const GUARDED_MUTATIONS = {
  councilDeliberate: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/council/deliberate" },
  adapterToggle: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/grand-unified/adapter/toggle" },
  launcherLaunch: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/launcher/launch" },
  launcherStop: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/launcher/stop" },
  launcherToggle: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/launcher/component/toggle" },
  hydroExecutePaper: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/hydro/execute-paper" },
  thermoRefresh: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/thermo-fluid/refresh" },
  radarRefresh: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/radar/refresh" },
  eegBaitTest: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/eeg/bait-test" },
  genomeFalsifyTest: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/genome/falsify-test" },
  neuralDreamCycle: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/neural/dream-cycle" },
  telemetryRefreshAll: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/telemetry/refresh-all" },
  metacogSelfTest: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/metacognition/self-test" },
  switchboardToggle: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/bridge/switchboard/toggle" },
  releaseLedgerRecord: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/bridge/release-ledger/record" },
  orcaRefreshProof: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/orca/refresh-proof" },
  multiverseToggle: { port: "3000", method: "POST", proxyPath: "/frontier-api/api/brain/multiverse" },
};
