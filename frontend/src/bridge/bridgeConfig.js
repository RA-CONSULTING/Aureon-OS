/**
 * Aureon OS v2.3 Ship Bridge Console — 5-Station, 11-Workspace & 72-Endpoint Registry.
 * Zero mock data: every entry maps to a real loopback service behind Vite's proxy.
 */

export const STATIONS = [
  { id: "S01", code: "S01", label: "Solar · Planetary · Harmonics", workspaces: ["01", "02"] },
  { id: "S02", code: "S02", label: "Dr. Auris 7B · Mind Council", workspaces: ["08", "05", "04"] },
  { id: "S03", code: "S03", label: "Fusion Trading", workspaces: ["07", "06"] },
  { id: "S04", code: "S04", label: "Wave · MCP · Mesh Substrates", workspaces: ["03", "09"] },
  { id: "S05", code: "S05", label: "Switchboard · HOLD Gates", workspaces: ["11", "10"] },
];

export const WORKSPACES = [
  { id: "01", station: "S01", renderer: "planetary", label: "Global Energy Radar", short: "01 Radar & Helio" },
  { id: "02", station: "S01", renderer: "planetary", label: "Thermo-Fluid Observatory", short: "02 Thermo-Fluid" },
  { id: "08", station: "S02", renderer: "cognition", label: "Queen & HNC Mind Council", short: "08 Council & 7B" },
  { id: "05", station: "S02", renderer: "cognition", label: "Organism Pulse", short: "05 Pulse & Nexus" },
  { id: "04", station: "S02", renderer: "cognition", label: "Neural & Brainwaves", short: "04 Neural EEG" },
  { id: "07", station: "S03", renderer: "mesh_markets", label: "Fusion Trading & Orca", short: "07 Fusion & Orca" },
  { id: "06", station: "S03", renderer: "mesh_markets", label: "Master Launcher DAG", short: "06 Launcher DAG" },
  { id: "03", station: "S04", renderer: "mesh_markets", label: "Unified Mesh", short: "03 Unified Mesh" },
  { id: "09", station: "S04", renderer: "system_hub", label: "Substrate Hub · MCP/SSE/WS", short: "09 MCP & Streams" },
  { id: "11", station: "S05", renderer: "governance", label: "Company Governance", short: "11 Governance" },
  { id: "10", station: "S05", renderer: "governance", label: "Operations & Telemetry", short: "10 Ops & Telemetry" },
];

export const WORKSPACE_BY_ID = Object.fromEntries(WORKSPACES.map((w) => [w.id, w]));

export const IS_NGINX_GATEWAY =
  typeof window !== "undefined" &&
  (window.location.hostname.endsWith(".hf.space") ||
    window.location.hostname === "huggingface.co" ||
    window.location.pathname === "/app" ||
    window.location.pathname.startsWith("/app/"));

const f = (id, rawPath, label, station, tier = "secondary") => ({
  id,
  port: "3000",
  method: "GET",
  rawPath,
  proxyPath: IS_NGINX_GATEWAY ? rawPath : `/frontier-api${rawPath}`,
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
  // :3000 Frontier Express v2.3 (26 read-only endpoints)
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

  // :8787 Python Plug-and-Play Stack Cognition & FocusDirector Server (4 endpoints)
  s("s_healthz", "/healthz", "Stack Healthz", "S05", "core"),
  s("s_readyz", "/readyz", "Stack Readyz", "S05", "secondary"),
  s("s_cognition", "/api/cognition", "HNC Brain Proof Cognition", "S01", "core"),
  s("s_focus_state", "/api/focus/state", "FocusDirector Attention Engine", "S04", "core"),

  // :8790 Python Operator Gateway (38 read-only endpoints including release-ledger)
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
  o("o_planetary_globe", "/api/planetary/globe", "Planetary Command Globe (L01-L04)", "S01", "core"),
  o("o_planetary_ovation", "/api/planetary/ovation", "NOAA OVATION 360x181 Aurora Grid", "S01", "core"),
  o("o_planetary_omm", "/api/planetary/omm", "CelesTrak CCSDS OMM JSON Swarm", "S01", "core"),

  // :8077 Public Streamable HTTP MCP Server (4 JSON-RPC 2.0 probes)
  m("mcp_initialize", "JSON-RPC initialize", "MCP Initialize Handshake", "S05"),
  m("mcp_tools_list", "JSON-RPC tools/list", "MCP Tools Discovery", "S05"),
  m("mcp_auris_nodes", "JSON-RPC tools/call auris_nodes", "MCP Auris 9-Node Read", "S02"),
  m("mcp_exchanges_gate", "JSON-RPC tools/call exchanges_gate", "MCP Charlie HOLD Gate", "S03"),
];

const fm = (rawPath) => ({
  port: "3000",
  method: "POST",
  proxyPath: IS_NGINX_GATEWAY ? rawPath : `/frontier-api${rawPath}`,
});

export const GUARDED_MUTATIONS = {
  councilDeliberate: fm("/api/council/deliberate"),
  adapterToggle: fm("/api/grand-unified/adapter/toggle"),
  launcherLaunch: fm("/api/launcher/launch"),
  launcherStop: fm("/api/launcher/stop"),
  launcherToggle: fm("/api/launcher/component/toggle"),
  hydroExecutePaper: fm("/api/hydro/execute-paper"),
  thermoRefresh: fm("/api/thermo-fluid/refresh"),
  radarRefresh: fm("/api/radar/refresh"),
  eegBaitTest: fm("/api/eeg/bait-test"),
  genomeFalsifyTest: fm("/api/genome/falsify-test"),
  neuralDreamCycle: fm("/api/neural/dream-cycle"),
  telemetryRefreshAll: fm("/api/telemetry/refresh-all"),
  metacogSelfTest: fm("/api/metacognition/self-test"),
  switchboardToggle: fm("/api/bridge/switchboard/toggle"),
  releaseLedgerRecord: fm("/api/bridge/release-ledger/record"),
  orcaRefreshProof: fm("/api/orca/refresh-proof"),
  multiverseToggle: fm("/api/brain/multiverse"),
  focusHold: { port: "8787", method: "POST", proxyPath: "/stack-api/api/focus/hold" },
};
