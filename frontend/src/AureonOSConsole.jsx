import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  ChevronLeft,
  ChevronRight,
  Compass,
  Eye,
  Globe,
  Layers,
  LayoutGrid,
  Lock,
  Radio,
  RefreshCw,
  Satellite,
  ShieldAlert,
  ShieldCheck,
  SlidersHorizontal,
  Unlock,
  X,
} from "lucide-react";
import { STATIONS, WORKSPACES, WORKSPACE_BY_ID } from "./bridge/bridgeConfig";
import { useBridgeTelemetry } from "./bridge/useBridgeTelemetry";
import { TwoStepArmControl, fmtNum, shortSha } from "./bridge/BridgePrimitives";
import { EvidenceReactorSpine } from "./bridge/EvidenceReactorSpine";
import { CryptographicAuditModal } from "./bridge/CryptographicAuditModal";
import { CatalogDrawer } from "./bridge/CatalogDrawer";
import { OrbitalObservatory3D } from "./bridge/OrbitalObservatory3D";
import { PlanetaryGlobe3D } from "./bridge/globe/PlanetaryGlobe3D";
import { GpuWaterfallSpectrogram } from "./bridge/globe/GpuWaterfallSpectrogram";
import { usePlanetaryFeeds } from "./bridge/globe/usePlanetaryFeeds";
import { Station01Planetary } from "./bridge/workspaces/Station01Planetary";
import { Station02Cognition } from "./bridge/workspaces/Station02Cognition";
import { Station03MeshMarkets } from "./bridge/workspaces/Station03MeshMarkets";
import { Station04Governance } from "./bridge/workspaces/Station04Governance";
import { Station05SystemHub } from "./bridge/workspaces/Station05SystemHub";

const LAYER_KEYS = ["aurora", "satellites", "seismic", "eonet", "aviation", "markets", "auris"];
const LAYER_LABELS = {
  aurora: "AURORA",
  satellites: "SATS",
  seismic: "SEISMIC",
  eonet: "EONET",
  aviation: "AIR",
  markets: "MARKETS",
  auris: "AURIS",
};

const DEFAULT_LAYERS = {
  aurora: true,
  satellites: true,
  seismic: true,
  eonet: true,
  aviation: true,
  markets: true,
  auris: true,
};

function parseLayersParam(raw) {
  if (!raw) return { ...DEFAULT_LAYERS };
  const set = new Set(
    String(raw)
      .split(",")
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean)
  );
  const next = {};
  for (const key of LAYER_KEYS) {
    next[key] = set.has(key);
  }
  return next;
}

function serializeLayersParam(layersObj) {
  return LAYER_KEYS.filter((k) => Boolean(layersObj[k])).join(",");
}

function resolveInitialWorkspace(searchParams) {
  const wsParam = searchParams.get("ws");
  if (wsParam && WORKSPACE_BY_ID[wsParam]) return wsParam;
  const stParam = (searchParams.get("station") || "").toUpperCase();
  const normalizedSt = /^[1-5]$/.test(stParam) ? `S0${stParam}` : stParam;
  const station = STATIONS.find((s) => s.id === normalizedSt);
  if (station && station.workspaces.length > 0) return station.workspaces[0];
  return "01";
}

function freshnessTone(status) {
  if (status === "LIVE") return "border-emerald-400/50 bg-emerald-500/15 text-[#4fd1b5]";
  if (status === "DELAYED") return "border-amber-400/50 bg-amber-500/15 text-amber-200";
  if (status === "PARTIAL") return "border-cyan-400/50 bg-cyan-500/15 text-cyan-200";
  if (status === "STALE") return "border-orange-400/55 bg-orange-500/15 text-orange-200";
  return "border-rose-500/50 bg-rose-950/35 text-rose-200";
}

function shortUtcTime(iso) {
  if (!iso || typeof iso !== "string") return "—";
  const idx = iso.indexOf("T");
  return idx >= 0 ? iso.slice(idx + 1, idx + 9) + "Z" : iso;
}

/**
 * Aureon OS v2.3 Planetary, Harmonic & Market Command Console (/) — Mission-Grade HOTL Flight Deck.
 * - Native R3F v8 3D Planetary Globe (<=300MB VRAM) + GPU Ring-Buffer Waterfall + webgl-plot Oscilloscope.
 * - Backend FocusDirector drives viewport focus via :8787 WebSocket/SSE ui.focus_frame packets (Section 5C).
 * - Four-Layer Public Evidence (L01-L04), terminal HOLD, orders=0 on all sensory/visualization layers.
 * - Desktop: zero outer scroll (lg:h-screen lg:w-screen lg:overflow-hidden).
 * - Mobile Portrait & Landscape: above-the-fold status strip + 3D globe + accessible bottom-sheet drawers.
 */
export default function AureonOSConsole() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [workspace, setWorkspace] = useState(() => resolveInitialWorkspace(searchParams));
  const [enabledLayers, setEnabledLayers] = useState(() => parseLayersParam(searchParams.get("layers")));
  const [selectedEntity, setSelectedEntity] = useState(null);
  const [viewMode, setViewMode] = useState("GLOBE"); // "GLOBE" | "ORRERY"
  const [auditOpen, setAuditOpen] = useState(false);
  const [catalogOpen, setCatalogOpen] = useState(false);
  const [mobileSheet, setMobileSheet] = useState(null); // null | "station" | "layers" | "spine"
  const mobileSheetTriggerRef = useRef(null);
  const mobileSheetCloseBtnRef = useRef(null);

  // HOTL Observer Posture state:
  //   autoFollow=true  -> AUTONOMOUS_WATCH (backend FocusDirector slews 3D camera + stations)
  //   autoFollow=false -> OBSERVER_INSPECT / MANUAL_OVERRIDE (decoupled camera; backend keeps minting receipts)
  //   backend HARD_HOLD overrides into HARD_HOLD / VETO (HITL lockout)
  const [autoFollow, setAutoFollow] = useState(true);
  const [detachedAtReceiptCount, setDetachedAtReceiptCount] = useState(0);
  const [scrubIndex, setScrubIndex] = useState(null);

  const telemetry = useBridgeTelemetry();
  const planetaryFeeds = usePlanetaryFeeds(true);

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

  const activeWs = WORKSPACE_BY_ID[workspace] || WORKSPACES[0];
  const activeStation = activeWs.station;

  // Build step-through catalog of real live selectable entities across enabled layers (zero synthetic items)
  const selectableEntities = useMemo(() => {
    const items = [];
    const snap = planetaryFeeds.snapshot;
    const hazards = snap?.layer_01_source_linked?.hazards;
    const aviation = snap?.layer_01_source_linked?.aviation;
    const aurisNodes = snap?.layer_02_company_recorded?.auris_lattice?.nodes || [];

    if (enabledLayers.seismic && Array.isArray(hazards?.usgs_earthquakes?.events)) {
      for (const q of hazards.usgs_earthquakes.events.slice(0, 20)) {
        items.push({
          id: `eq:${q.id}`,
          kind: "quake",
          label: `M${q.mag.toFixed(1)} Earthquake`,
          detail: `${q.place || "Seismic"} · depth ${q.depth_km.toFixed(1)} km (${q.depth_tier})`,
          lon: q.lon,
          lat: q.lat,
          evidenceLayer: "Layer 01: Source-linked (USGS GeoJSON)",
          committed: true,
        });
      }
    }
    if (enabledLayers.eonet && Array.isArray(hazards?.nasa_eonet?.events)) {
      for (const ev of hazards.nasa_eonet.events.slice(0, 15)) {
        items.push({
          id: `eonet:${ev.id}`,
          kind: "eonet",
          label: ev.title,
          detail: `${(ev.categories || []).join(", ") || "Hazard"} · ${ev.geometry_type}`,
          lon: ev.lon,
          lat: ev.lat,
          evidenceLayer: "Layer 01: Source-linked (NASA EONET v3)",
          committed: true,
        });
      }
    }
    if (enabledLayers.aviation && Array.isArray(aviation?.aircraft)) {
      for (const ac of aviation.aircraft.slice(0, 15)) {
        items.push({
          id: `air:${ac.icao24}`,
          kind: "aircraft",
          label: ac.callsign || ac.icao24.toUpperCase(),
          detail: `${ac.origin_country} · ${ac.baro_altitude_m != null ? `${Math.round(ac.baro_altitude_m)}m` : "GND"} · ${ac.velocity_m_s != null ? `${Math.round(ac.velocity_m_s)}m/s` : "—"}`,
          lon: ac.lon,
          lat: ac.lat,
          evidenceLayer: "Layer 01: Source-linked (OpenSky Dead-Reckoned)",
          committed: true,
        });
      }
    }
    if (enabledLayers.auris && aurisNodes.length > 0) {
      aurisNodes.forEach((node, idx) => {
        const lon = -180 + (idx / Math.max(1, aurisNodes.length)) * 360;
        const lat = 28 * Math.sin((idx / Math.max(1, aurisNodes.length)) * Math.PI * 2);
        items.push({
          id: `auris:${node.name}`,
          kind: "auris",
          label: `Auris Node · ${node.name}`,
          detail: `${node.status.toUpperCase()} · ${node.verdict}${node.confidence != null ? ` (${(node.confidence * 100).toFixed(0)}%)` : ""}`,
          lon,
          lat,
          evidenceLayer: "Layer 02: Company-recorded (9-Node Auris Lattice)",
          committed: true,
        });
      });
    }
    return items;
  }, [enabledLayers, planetaryFeeds.snapshot]);

  // Restore ?entity=... from URL once selectable entities hydrate
  const initialEntityParamRef = useRef(searchParams.get("entity"));
  useEffect(() => {
    const targetId = initialEntityParamRef.current;
    if (!targetId || selectedEntity) return;
    const match = selectableEntities.find((item) => item.id === targetId);
    if (match) {
      setSelectedEntity(match);
      initialEntityParamRef.current = null;
    }
  }, [selectableEntities, selectedEntity]);

  // Synchronize ?station=&ws=&layers=&entity= URL Search Params (Section 5C / 5D)
  useEffect(() => {
    const next = new URLSearchParams(searchParams);
    next.set("station", activeStation);
    next.set("ws", workspace);
    const layersStr = serializeLayersParam(enabledLayers);
    if (layersStr) {
      next.set("layers", layersStr);
    } else {
      next.delete("layers");
    }
    if (selectedEntity?.id) {
      next.set("entity", selectedEntity.id);
    } else {
      next.delete("entity");
    }
    if (next.toString() !== searchParams.toString()) {
      setSearchParams(next, { replace: true });
    }
  }, [activeStation, workspace, enabledLayers, selectedEntity, searchParams, setSearchParams]);

  const backendHardHold = Boolean(
    focusFrame?.posture === "HARD_HOLD" ||
      focusFrame?.decision?.global_hold_active === true ||
      focusFrame?.decision?.hard_veto_active === true ||
      planetaryFeeds.snapshot?.layer_03_authority_required?.conscience_veto?.hard_veto_active === true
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

  // Accessible mobile bottom-sheet focus management (return focus cleanly on close)
  const openMobileSheet = useCallback((sheetId, triggerEl) => {
    if (triggerEl) mobileSheetTriggerRef.current = triggerEl;
    setMobileSheet(sheetId);
  }, []);

  const closeMobileSheet = useCallback(() => {
    setMobileSheet(null);
    window.setTimeout(() => {
      mobileSheetTriggerRef.current?.focus?.();
    }, 0);
  }, []);

  useEffect(() => {
    if (mobileSheet) {
      window.setTimeout(() => {
        mobileSheetCloseBtnRef.current?.focus?.();
      }, 0);
    }
  }, [mobileSheet]);

  // Global hotkeys: Ctrl/Cmd+K CatalogDrawer; Escape closes overlays/sheets;
  // R resumes Auto-Director (Section 5C); Space toggles OBSERVER_INSPECT / AUTONOMOUS_WATCH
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
        if (mobileSheet) closeMobileSheet();
        return;
      }
      const tag = (e.target?.tagName || "").toUpperCase();
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || tag === "BUTTON" || tag === "A") {
        return;
      }
      if (!catalogOpen && !auditOpen && !e.metaKey && !e.ctrlKey && !e.altKey) {
        if (e.key.toLowerCase() === "r") {
          e.preventDefault();
          resumeAutonomousWatch();
          return;
        }
        if (e.code === "Space") {
          e.preventDefault();
          if (autoFollow) {
            enterObserverInspect();
          } else {
            resumeAutonomousWatch();
          }
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [autoFollow, auditOpen, catalogOpen, mobileSheet, closeMobileSheet, enterObserverInspect, resumeAutonomousWatch]);

  const inspectedReceipt = useMemo(() => {
    if (scrubIndex === null || !focusReceipts.length) return null;
    const clamped = Math.max(0, Math.min(focusReceipts.length - 1, scrubIndex));
    return focusReceipts[clamped] || null;
  }, [focusReceipts, scrubIndex]);

  const outerSolar = solarAuris?.outer_solar_system_observatory || fullCoverage?.outer_solar_system_observatory || null;
  const harmonics = solarAuris?.solar_system_harmonic_synthesis || fullCoverage?.solar_system_harmonic_synthesis || null;
  const kpParity = fullCoverage?.unified_kp_parity ?? null;
  const g5 = fullCoverage?.research_solar_telemetry?.hnc_gate_g5?.verdict ?? null;
  const swpcSnap = planetaryFeeds.snapshot?.layer_01_source_linked?.swpc;
  const hncSnap = planetaryFeeds.snapshot?.layer_02_company_recorded?.hnc_field;
  const liveKp = swpcSnap?.kp_and_scales?.canonical_kp ?? kpParity?.canonical_noaa_kp ?? null;
  const liveGScale = swpcSnap?.kp_and_scales?.derived_g_scale || g5 || "G0";
  const liveGamma =
    hncSnap?.coherence_gamma ??
    ledger.o_cog_field?.data?.field?.coherence_gamma ??
    ledger.s_cognition?.data?.field?.coherence_gamma ??
    null;
  const observedUtc = swpcSnap?.solar_wind_plasma?.observedAt || swpcSnap?.kp_and_scales?.observedAt || null;
  const retrievedUtc = swpcSnap?.solar_wind_plasma?.retrievedAt || planetaryFeeds.snapshot?.generated_at || null;
  const cadenceSec = swpcSnap?.solar_wind_plasma?.poll_cadence_s ?? 60;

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

  function toggleLayer(key) {
    setEnabledLayers((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  function stepEntity(delta) {
    if (!selectableEntities.length) return;
    const currentIdx = selectedEntity
      ? selectableEntities.findIndex((it) => it.id === selectedEntity.id)
      : -1;
    const nextIdx =
      currentIdx < 0
        ? delta > 0
          ? 0
          : selectableEntities.length - 1
        : (currentIdx + delta + selectableEntities.length) % selectableEntities.length;
    const chosen = selectableEntities[nextIdx];
    enterObserverInspect();
    setSelectedEntity(chosen);
  }

  function handleSelectEntity(entity) {
    setSelectedEntity(entity);
    if (entity?.committed) {
      enterObserverInspect();
    }
  }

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

  function handleRefreshAll() {
    reconnectAll();
    void planetaryFeeds.refreshNow(true);
  }

  const rationaleBarText = useMemo(() => {
    if (backendHardHold) {
      return (
        focusFrame?.rationale_strip ||
        "HARD HOLD // STATION 05 [GOVERNANCE_HOLD] · S=2.0 TIER-0 LOCK · OPERATOR REVIEW REQUIRED"
      );
    }
    if (!autoFollow) {
      const recNote = inspectedReceipt
        ? `INSPECTING RECEIPT #${inspectedReceipt.sequence} (${shortSha(inspectedReceipt.current_hash, 8, 6)})`
        : selectedEntity
          ? `INSPECTING ${selectedEntity.label}`
          : `MANUAL OVERRIDE · STATION ${activeStation}`;
      return `MANUAL OVERRIDE // ${recNote} · BACKEND LIVE (+${backgroundReceiptDelta} RECEIPTS) · PRESS R OR RESUME AUTO-DIRECTOR`;
    }
    if (!focusFrame) {
      return "NO SIGNAL — FAIL-CLOSED · AWAITING :8787 FOCUS DIRECTOR ui.focus_frame STREAM";
    }
    const sDecayed =
      typeof focusFrame.salience_decayed === "number"
        ? ` · S(t)=${focusFrame.salience_decayed.toFixed(2)}`
        : "";
    return `${focusFrame.rationale_strip}${sDecayed}`;
  }, [activeStation, autoFollow, backendHardHold, backgroundReceiptDelta, focusFrame, inspectedReceipt, selectedEntity]);

  const rationaleTone = backendHardHold
    ? "border-rose-500/80 bg-rose-950/60 text-rose-100"
    : !autoFollow
      ? "border-amber-400/60 bg-amber-950/35 text-amber-100"
      : !focusFrame || focusFrame.mode === "NO_SIGNAL"
        ? "border-rose-500/45 bg-rose-950/30 text-rose-200"
        : focusFrame.mode === "NOMINAL_PATROL"
          ? "border-[#4fd1b5]/40 bg-[#071a26]/90 text-[#4fd1b5]"
          : "border-[#e5be67]/55 bg-[#091c2a]/95 text-[#e5be67]";

  const orreryFallback = (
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
  );

  const renderStationPanel = () => (
    <div className="h-full min-h-0 overflow-hidden">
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
  );

  const renderLayerAndStepBar = (compact = true) => (
    <div className="flex shrink-0 flex-wrap items-center justify-between gap-1 rounded-md border border-[#1a3448]/85 bg-[#05121d]/92 px-1.5 py-1 font-mono text-[8.5px]">
      <div className="flex flex-wrap items-center gap-1">
        <button
          type="button"
          onClick={() => setViewMode((m) => (m === "GLOBE" ? "ORRERY" : "GLOBE"))}
          title="Toggle Native 3D Planetary Globe vs Solar System Orrery"
          className="inline-flex items-center gap-1 rounded border border-[#e5be67]/50 bg-[#e5be67]/12 px-1.5 py-0.5 font-bold text-[#e5be67] hover:bg-[#e5be67]/20"
        >
          {viewMode === "GLOBE" ? <Globe className="h-2.5 w-2.5" /> : <Compass className="h-2.5 w-2.5" />}
          {viewMode}
        </button>
        {LAYER_KEYS.map((key) => {
          const on = Boolean(enabledLayers[key]);
          return (
            <button
              key={key}
              type="button"
              aria-pressed={on}
              onClick={() => toggleLayer(key)}
              className={`rounded border px-1.5 py-0.5 transition ${
                on
                  ? "border-[#4fd1b5]/55 bg-[#4fd1b5]/12 text-[#4fd1b5]"
                  : "border-[#1d394e] bg-[#04101a] text-[#6d8799] hover:text-[#cbd5e1]"
              }`}
            >
              {LAYER_LABELS[key]}
            </button>
          );
        })}
      </div>
      {/* Nearest-Item Step-Through Controls (Touch & Mouse Accessibility) */}
      <div className="flex items-center gap-1">
        <button
          type="button"
          onClick={() => stepEntity(-1)}
          disabled={selectableEntities.length === 0}
          aria-label="Previous planetary entity"
          className="rounded border border-[#234359] bg-[#071826] px-1 py-0.5 text-[#9cb4c3] hover:border-[#4fd1b5] hover:text-[#edf4f7] disabled:opacity-35"
        >
          {compact ? "‹" : "PREV"}
        </button>
        <span className="tabular-nums text-[#8ea6b5]" title="Selectable live entities">
          {selectableEntities.length}
        </span>
        <button
          type="button"
          onClick={() => stepEntity(1)}
          disabled={selectableEntities.length === 0}
          aria-label="Next planetary entity"
          className="rounded border border-[#234359] bg-[#071826] px-1 py-0.5 text-[#9cb4c3] hover:border-[#4fd1b5] hover:text-[#edf4f7] disabled:opacity-35"
        >
          {compact ? "›" : "NEXT"}
        </button>
      </div>
    </div>
  );

  const renderProvenanceStrip = () => (
    <div
      data-testid="four-layer-provenance-strip"
      className="flex shrink-0 flex-wrap items-center justify-between gap-1 rounded-md border border-[#1a3448]/85 bg-[#05111b]/95 px-2 py-1 font-mono text-[8.5px]"
    >
      <div className="flex flex-wrap items-center gap-1">
        <span className={`rounded border px-1.5 py-0.5 font-bold ${freshnessTone(planetaryFeeds.connectionState)}`}>
          {planetaryFeeds.connectionState}
        </span>
        <span className="rounded border border-cyan-400/35 bg-cyan-500/10 px-1.5 py-0.5 text-cyan-200">
          L01: Source-linked
        </span>
        <span className="rounded border border-[#4fd1b5]/35 bg-[#4fd1b5]/10 px-1.5 py-0.5 text-[#4fd1b5]">
          L02: Company-recorded
        </span>
        <span className="rounded border border-amber-400/40 bg-amber-500/10 px-1.5 py-0.5 text-amber-200">
          L03/L04: HOLD · orders=0
        </span>
      </div>
      <span className="truncate text-[#8ea6b5]" title="Source observedAt / Gateway retrievedAt / Poll cadence">
        obs {shortUtcTime(observedUtc)} · ret {shortUtcTime(retrievedUtc)} · {cadenceSec}s
      </span>
    </div>
  );

  return (
    <div
      data-bridge-console="v2.3"
      data-bridge-posture={posture}
      className="flex min-h-screen w-full flex-col bg-[#040c14] text-[#edf4f7] lg:h-screen lg:w-screen lg:overflow-hidden"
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
              <span className="truncate text-xs font-bold tracking-tight text-[#edf4f7]">AUREON OS COMMAND CONSOLE</span>
              <span className="hidden rounded-full border border-[#e5be67]/40 bg-[#e5be67]/12 px-1.5 py-0.5 font-mono text-[9px] font-bold text-[#e5be67] sm:inline-flex">
                HOLD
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
                  MANUAL · +{backgroundReceiptDelta} — RESUME [R]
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
            className="hidden items-center gap-1 rounded-md border border-[#234359] bg-[#071826] px-2 py-1 font-mono text-[10px] text-[#cbd5e1] transition hover:border-[#e5be67] hover:text-[#e5be67] sm:inline-flex"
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
          {liveKp != null && (
            <span className="hidden rounded-full border border-[#e5be67]/35 bg-[#081927] px-2 py-0.5 text-[#e5be67] 2xl:inline-flex">
              Kp {fmtNum(liveKp, 2)} · {liveGScale}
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
            onClick={handleRefreshAll}
            title="Refresh all bridge & planetary telemetry and reconnect WS/SSE"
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

      {/* Mobile Portrait & Landscape Sibling Layout (<lg): Above-the-fold status strip + 3D Globe + Waterfall + Sheet Launchers */}
      <div className="flex flex-1 flex-col gap-2 p-2 lg:hidden">
        {/* Primary Above-the-Fold Status Strip */}
        <div
          data-testid="mobile-status-strip"
          className="flex flex-wrap items-center justify-between gap-1.5 rounded-md border border-[#1d394e] bg-[#061421]/95 px-2.5 py-1.5 font-mono text-[9.5px]"
        >
          <span className="font-bold text-[#e5be67]">POSTURE: {posture}</span>
          <span className="text-[#4fd1b5]">Γ {liveGamma != null ? fmtNum(liveGamma, 3) : "—"}</span>
          <span className="text-cyan-300">
            Kp {liveKp != null ? fmtNum(liveKp, 2) : "—"} ({liveGScale})
          </span>
          <span className={backendHardHold ? "font-bold text-rose-300" : "text-emerald-300"}>
            CONSCIENCE: {backendHardHold ? "HOLD/VETO" : "NOMINAL"}
          </span>
        </div>

        <div className={`rounded-md border px-2 py-1 font-mono text-[9px] font-semibold ${rationaleTone}`}>
          <div className="truncate">{rationaleBarText}</div>
        </div>

        {/* Interactive 3D Planetary Globe + Synchronized GPU Waterfall (side-by-side in landscape, stacked in portrait) */}
        <div className="grid grid-cols-1 gap-2 landscape:grid-cols-12">
          <div className="flex h-[44vh] min-h-[250px] flex-col gap-1.5 rounded-lg border border-[#1a3448]/85 bg-[#05111b]/90 p-1.5 landscape:col-span-7 landscape:h-[58vh]">
            {renderLayerAndStepBar(true)}
            <div className="min-h-0 flex-1 overflow-hidden rounded">
              {viewMode === "GLOBE" ? (
                <PlanetaryGlobe3D
                  feeds={planetaryFeeds}
                  activeStation={activeStation}
                  posture={posture}
                  focusFrame={focusFrame}
                  enabledLayers={enabledLayers}
                  selectedEntity={selectedEntity}
                  onSelectEntity={handleSelectEntity}
                  onHumanControlStart={() => enterObserverInspect()}
                  fallbackNode={orreryFallback}
                />
              ) : (
                orreryFallback
              )}
            </div>
          </div>

          <div className="flex flex-col gap-1.5 landscape:col-span-5">
            {renderProvenanceStrip()}
            <GpuWaterfallSpectrogram feeds={planetaryFeeds} focusFrame={focusFrame} compact={false} />
          </div>
        </div>

        {/* Accessible Bottom-Sheet Drawer Trigger Controls */}
        <div className="grid grid-cols-3 gap-1.5 font-mono text-[10px]">
          <button
            type="button"
            onClick={(e) => openMobileSheet("station", e.currentTarget)}
            className="inline-flex items-center justify-center gap-1 rounded-md border border-[#e5be67]/45 bg-[#081a29] px-2 py-2 font-semibold text-[#e5be67]"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            <span>{activeStation} Panel</span>
          </button>
          <button
            type="button"
            onClick={(e) => openMobileSheet("layers", e.currentTarget)}
            className="inline-flex items-center justify-center gap-1 rounded-md border border-[#4fd1b5]/45 bg-[#081a29] px-2 py-2 font-semibold text-[#4fd1b5]"
          >
            <Layers className="h-3.5 w-3.5" />
            <span>Layers & Feed</span>
          </button>
          <button
            type="button"
            onClick={(e) => openMobileSheet("spine", e.currentTarget)}
            className="inline-flex items-center justify-center gap-1 rounded-md border border-cyan-400/45 bg-[#081a29] px-2 py-2 font-semibold text-cyan-200"
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>Evidence L01-04</span>
          </button>
        </div>
      </div>

      {/* Desktop Zero-Outer-Scroll Flight Deck (lg:flex) */}
      <div className="hidden min-h-0 flex-1 overflow-hidden lg:flex">
        {/* Persistent 3D Planetary Globe + Live Causal Rationale Strip + GPU Ring-Buffer Waterfall */}
        <section
          aria-label="Persistent 3D Planetary Globe, Causal Rationale and GPU Waterfall"
          className="flex min-h-0 w-[39%] min-w-[360px] max-w-[540px] shrink-0 flex-col gap-1.5 border-r border-[#1a3448]/85 bg-[#040e17]/90 p-2"
        >
          {/* Live Causal Rationale Strip ("Why am I seeing this?") */}
          <div
            data-testid="causal-rationale-strip"
            className={`shrink-0 rounded-md border px-2.5 py-1.5 font-mono text-[9.5px] font-semibold leading-snug tracking-tight ${rationaleTone}`}
          >
            <div className="line-clamp-2">{rationaleBarText}</div>
          </div>

          {/* Four-Layer Public Evidence & Freshness Provenance Ribbon */}
          {renderProvenanceStrip()}

          {/* Compact Layer Toggle & Nearest-Item Step-Through Bar */}
          {renderLayerAndStepBar(true)}

          {/* Persistent 3D Observatory Viewport (Native R3F v8 Globe with Orrery toggle + WebGL fallback) */}
          <div className="min-h-0 flex-1 overflow-hidden rounded-lg border border-[#1a3448]/80 bg-[#05111b]/85 p-1">
            {viewMode === "GLOBE" ? (
              <PlanetaryGlobe3D
                feeds={planetaryFeeds}
                activeStation={activeStation}
                posture={posture}
                focusFrame={focusFrame}
                enabledLayers={enabledLayers}
                selectedEntity={selectedEntity}
                onSelectEntity={handleSelectEntity}
                onHumanControlStart={() => enterObserverInspect()}
                fallbackNode={orreryFallback}
              />
            ) : (
              orreryFallback
            )}
          </div>

          {/* Synchronized GPU Ring-Buffer Waterfall (1024x512 DataTexture) + webgl-plot Oscilloscope */}
          <div className="shrink-0">
            <GpuWaterfallSpectrogram feeds={planetaryFeeds} focusFrame={focusFrame} compact />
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
        <main className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden p-2">{renderStationPanel()}</main>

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
          {/* 1. AUTO-FOLLOW [LOCKED] / RESUME AUTO-DIRECTOR [R] */}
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
            <span>{autoFollow ? "AUTO-FOLLOW [LOCKED]" : "RESUME AUTO-DIRECTOR [R]"}</span>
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

      {/* Accessible Mobile Bottom Sheet Drawer (returns focus cleanly on close) */}
      {mobileSheet && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={`Command Console ${mobileSheet} drawer`}
          className="fixed inset-0 z-50 flex flex-col justify-end bg-black/65 backdrop-blur-sm lg:hidden"
          onClick={(e) => {
            if (e.target === e.currentTarget) closeMobileSheet();
          }}
        >
          <div className="flex max-h-[82vh] flex-col rounded-t-xl border-t border-[#234359] bg-[#06131f] shadow-2xl">
            <div className="flex items-center justify-between border-b border-[#1d394e] px-3 py-2 font-mono text-xs">
              <span className="font-bold uppercase text-[#e5be67]">
                {mobileSheet === "station"
                  ? `${activeStation} · ${activeWs.label}`
                  : mobileSheet === "layers"
                    ? "Planetary Layers & Provenance"
                    : "4-Layer Evidence Reactor Spine"}
              </span>
              <button
                ref={mobileSheetCloseBtnRef}
                type="button"
                onClick={closeMobileSheet}
                aria-label="Close drawer"
                className="rounded-md border border-[#234359] bg-[#081b2a] p-1 text-[#cbd5e1] hover:border-[#4fd1b5]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="min-h-0 flex-1 overflow-y-auto p-2.5">
              {mobileSheet === "station" && <div className="h-[68vh]">{renderStationPanel()}</div>}
              {mobileSheet === "layers" && (
                <div className="space-y-2.5">
                  {renderProvenanceStrip()}
                  {renderLayerAndStepBar(false)}
                  <div className="rounded-md border border-[#1d394e] bg-[#04101a] p-2.5 font-mono text-[10px] text-[#cbd5e1]">
                    <div className="font-bold text-[#4fd1b5]">Active Public Agency Telemetry (orders=0)</div>
                    <div className="mt-1 grid grid-cols-2 gap-1.5 text-[9.5px]">
                      <span>Solar Wind: {swpcSnap?.solar_wind_plasma?.proton_speed_km_s ?? "—"} km/s</span>
                      <span>IMF Bz GSM: {swpcSnap?.solar_wind_imf?.bz_gsm_nt ?? "—"} nT</span>
                      <span>OVATION Peak: {planetaryFeeds.ovationMeta?.max_aurora_pct ?? "—"}%</span>
                      <span>
                        OMM Sats: {planetaryFeeds.ommStations.length + planetaryFeeds.ommActive.length} (
                        {planetaryFeeds.ommSixDigitCount} 6-dig)
                      </span>
                      <span>USGS Quakes: {planetaryFeeds.snapshot?.layer_01_source_linked?.hazards?.usgs_earthquakes?.count ?? 0}</span>
                      <span>NASA EONET: {planetaryFeeds.snapshot?.layer_01_source_linked?.hazards?.nasa_eonet?.count ?? 0}</span>
                      <span>OpenSky Belfast: {planetaryFeeds.snapshot?.layer_01_source_linked?.aviation?.count ?? 0}</span>
                      <span>Crypto Tape: {planetaryFeeds.cryptoStatus} (orders=0)</span>
                    </div>
                  </div>
                </div>
              )}
              {mobileSheet === "spine" && (
                <EvidenceReactorSpine
                  telemetry={telemetry}
                  posture={posture}
                  inspectedReceipt={inspectedReceipt}
                  onInspectReceipt={(r) => {
                    handleInspectReceiptFromSpine(r);
                    closeMobileSheet();
                  }}
                  onOpenAudit={() => {
                    closeMobileSheet();
                    setAuditOpen(true);
                  }}
                  inDrawer
                />
              )}
            </div>
          </div>
        </div>
      )}

      <CryptographicAuditModal open={auditOpen} onClose={() => setAuditOpen(false)} telemetry={telemetry} />
      <CatalogDrawer open={catalogOpen} onClose={() => setCatalogOpen(false)} />
    </div>
  );
}
