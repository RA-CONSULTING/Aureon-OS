import { useEffect, useMemo, useRef, useState } from "react";
import { Orbit, RotateCcw, Sparkles } from "lucide-react";
import { FailClosedState, fmtNum, fmtSigned } from "./BridgePrimitives";

const BODY_COLORS = {
  Sun: "#f6c85f",
  Mercury: "#a7b8c6",
  Venus: "#f2c179",
  Earth: "#4fd1b5",
  Moon: "#cbd5e1",
  Mars: "#f87171",
  Jupiter: "#e5be67",
  Juno: "#fde68a",
  Saturn: "#eab308",
  Uranus: "#67e8f9",
  Neptune: "#60a5fa",
  Pluto: "#c084fc",
  New_Horizons: "#f472b6",
  Voyager_1: "#34d399",
  Voyager_2: "#38bdf8",
};

const ORBIT_RING_BODIES = [
  "Mercury",
  "Venus",
  "Earth",
  "Mars",
  "Jupiter",
  "Saturn",
  "Uranus",
  "Neptune",
  "Pluto",
  "New_Horizons",
  "Voyager_2",
  "Voyager_1",
];

const DSN_TO_BODY = {
  VGR1: "Voyager_1",
  VGR2: "Voyager_2",
  NHPC: "New_Horizons",
  JUNO: "Juno",
  SPP: "Sun",
};

function project3D(x, y, z, yawDeg, pitchDeg, cx, cy) {
  const yaw = (yawDeg * Math.PI) / 180;
  const pitch = (pitchDeg * Math.PI) / 180;
  const x1 = x * Math.cos(yaw) - y * Math.sin(yaw);
  const y1 = x * Math.sin(yaw) + y * Math.cos(yaw);
  const y2 = y1 * Math.sin(pitch) - z * Math.cos(pitch);
  const z2 = y1 * Math.cos(pitch) + z * Math.sin(pitch);
  const fov = 560;
  const scale = fov / (fov + z2 + 120);
  return { sx: cx + x1 * scale, sy: cy + y2 * scale, depth: z2, scale };
}

export function OrbitalObservatory3D({
  outerSolar,
  harmonics,
  mcpAurisNodes,
  auris7b,
  organism,
  defaultMode = "SOLAR",
  focusFrame = null,
  posture = "AUTONOMOUS_WATCH",
  onUserGrab = null,
  glassCockpit = false,
}) {
  const [mode, setMode] = useState(defaultMode);
  const [pitch, setPitch] = useState(52);
  const [yaw, setYaw] = useState(22);
  const [selectedBody, setSelectedBody] = useState("Jupiter");
  const [dragOrigin, setDragOrigin] = useState(null);
  const cameraRef = useRef({ yaw: 22, pitch: 52 });
  cameraRef.current = { yaw, pitch };

  // Smoothly slew 3D observatory camera toward backend FocusDirector ui.focus_frame targets
  // whenever the observer has not decoupled into OBSERVER_INSPECT.
  useEffect(() => {
    const cam = focusFrame?.camera;
    if (!cam || posture === "OBSERVER_INSPECT" || dragOrigin) return;
    if (cam.view_mode === "SOLAR" || cam.view_mode === "AURIS") {
      setMode(cam.view_mode);
    }
    if (cam.target_body) {
      setSelectedBody(cam.target_body);
    }
    const targetYaw = typeof cam.yaw_deg === "number" ? cam.yaw_deg : cameraRef.current.yaw;
    const targetPitch = typeof cam.pitch_deg === "number" ? Math.max(18, Math.min(86, cam.pitch_deg)) : cameraRef.current.pitch;

    let rafId = 0;
    const stepCamera = () => {
      const cur = cameraRef.current;
      // Shortest angular delta on [0, 360)
      let dYaw = ((targetYaw - cur.yaw + 540) % 360) - 180;
      const dPitch = targetPitch - cur.pitch;
      if (Math.abs(dYaw) < 0.25 && Math.abs(dPitch) < 0.25) {
        setYaw(((targetYaw % 360) + 360) % 360);
        setPitch(targetPitch);
        return;
      }
      const nextYaw = (((cur.yaw + dYaw * 0.14) % 360) + 360) % 360;
      const nextPitch = cur.pitch + dPitch * 0.14;
      setYaw(nextYaw);
      setPitch(nextPitch);
      rafId = window.requestAnimationFrame(stepCamera);
    };
    rafId = window.requestAnimationFrame(stepCamera);
    return () => window.cancelAnimationFrame(rafId);
  }, [focusFrame?.camera?.yaw_deg, focusFrame?.camera?.pitch_deg, focusFrame?.camera?.view_mode, focusFrame?.camera?.target_body, posture, dragOrigin]);

  const cx = 220;
  const cy = 152;
  const maxR = 148;
  const maxLog = Math.log10(1 + 190 * 2.1);

  const mapAuToRadius = (au) => {
    if (!au || au <= 0) return 0;
    return 18 + (Math.log10(1 + au * 2.1) / maxLog) * (maxR - 18);
  };

  const solarProjection = useMemo(() => {
    const bodies = outerSolar?.bodies;
    if (!bodies || typeof bodies !== "object") return null;

    const corridorSet = new Set(
      (harmonics?.pefc_layer1_phi_substrate?.phi_squared_bridge?.bodies_in_sagittarius_corridor_30deg || []).map(
        (b) => b.body
      )
    );

    const points = Object.entries(bodies).map(([name, info]) => {
      const au = typeof info.r_helio_au === "number" ? info.r_helio_au : 0;
      const lonRad = (((info.helio_ecliptic_lon_deg || 0) - 90) * Math.PI) / 180;
      const latRad = ((info.helio_ecliptic_lat_deg || 0) * Math.PI) / 180;
      const r = name === "Sun" ? 0 : name === "Moon" ? mapAuToRadius(au) + 6 : mapAuToRadius(au);
      const x = r * Math.cos(latRad) * Math.cos(lonRad);
      const y = r * Math.cos(latRad) * Math.sin(lonRad);
      const z = r * Math.sin(latRad) * 1.4;
      const p = project3D(x, y, z, yaw, pitch, cx, cy);
      return {
        name,
        au,
        r,
        ...p,
        color: BODY_COLORS[name] || "#94a3b8",
        inCorridor: corridorSet.has(name),
        info,
      };
    });

    const byName = Object.fromEntries(points.map((p) => [p.name, p]));
    const rings = ORBIT_RING_BODIES.map((name) => {
      const pt = byName[name];
      if (!pt || pt.r <= 0) return null;
      const segs = 48;
      const coords = [];
      for (let i = 0; i <= segs; i += 1) {
        const theta = (i / segs) * Math.PI * 2;
        const p = project3D(pt.r * Math.cos(theta), pt.r * Math.sin(theta), 0, yaw, pitch, cx, cy);
        coords.push(`${p.sx.toFixed(1)},${p.sy.toFixed(1)}`);
      }
      return {
        name,
        pointsAttr: coords.join(" "),
        isProbe: String(pt.info?.zone || "").includes("probe"),
      };
    }).filter(Boolean);

    const dsnBeams = [];
    const earth = byName.Earth;
    const activeLinks = outerSolar?.dsn_telemetry?.active_links || [];
    if (earth && Array.isArray(activeLinks)) {
      for (const link of activeLinks) {
        const targetName = DSN_TO_BODY[String(link.spacecraft || "").toUpperCase()];
        const target = targetName ? byName[targetName] : null;
        if (target && target.name !== "Earth") {
          dsnBeams.push({
            id: `${link.dish}-${link.spacecraft}`,
            dish: link.dish,
            complex: link.complex,
            spacecraft: link.spacecraft,
            x1: earth.sx,
            y1: earth.sy,
            x2: target.sx,
            y2: target.sy,
          });
        }
      }
    }

    const aspectChords = (outerSolar?.synodic_harmonics?.active_outer_aspects || [])
      .map((a) => {
        const [n1, n2] = String(a.pair || "").split("-");
        const p1 = byName[n1];
        const p2 = byName[n2];
        if (!p1 || !p2) return null;
        return { pair: a.pair, aspect: a.aspect, x1: p1.sx, y1: p1.sy, x2: p2.sx, y2: p2.sy };
      })
      .filter(Boolean);

    return { points: [...points].sort((a, b) => b.depth - a.depth), byName, rings, dsnBeams, aspectChords };
  }, [outerSolar, harmonics, yaw, pitch]);

  const aurisProjection = useMemo(() => {
    const mcpMap = mcpAurisNodes?.nodes && typeof mcpAurisNodes.nodes === "object" ? mcpAurisNodes.nodes : null;
    const votes = auris7b?.voice_filter?.auris?.votes || [];
    const brainNodes = organism?.brain?.aurisNodes || [];
    const voteMap = Object.fromEntries(votes.map((v) => [String(v.node).toLowerCase(), v]));
    const brainMap = Object.fromEntries(brainNodes.map((b) => [String(b.name || b.id).toLowerCase(), b]));

    const names = mcpMap
      ? Object.keys(mcpMap)
      : votes.length > 0
        ? votes.map((v) => v.node)
        : brainNodes.map((b) => b.name || b.id);

    if (!names || names.length === 0) return null;

    const ringR = 104;
    const nodes = names.map((name, idx) => {
      const lower = String(name).toLowerCase();
      const mcpRow = mcpMap ? mcpMap[name] : null;
      const voteRow = voteMap[lower] || null;
      const brainRow = brainMap[lower] || null;
      const theta = (idx / names.length) * Math.PI * 2 - Math.PI / 2;
      const score =
        typeof mcpRow?.value === "number"
          ? mcpRow.value
          : typeof voteRow?.confidence === "number"
            ? voteRow.confidence
            : typeof brainRow?.coherence === "number"
              ? brainRow.coherence
              : null;
      const zLift = score !== null ? (score - 0.5) * 48 : 0;
      const p = project3D(ringR * Math.cos(theta), ringR * Math.sin(theta), zLift, yaw, pitch, cx, cy);
      return {
        name,
        score,
        verdict: voteRow?.verdict || (mcpRow?.value !== null && mcpRow?.value !== undefined ? "LIVE" : "NO_DATA"),
        reasoning: voteRow?.reasoning || mcpRow?.status || null,
        ...p,
      };
    });

    const polygon = nodes.map((n) => `${n.sx.toFixed(1)},${n.sy.toFixed(1)}`).join(" ");
    return { nodes, polygon, source: mcpMap ? "MCP :8077 auris_nodes" : votes.length ? "Dr. Auris 7B VoiceFilter" : "Organism Brain" };
  }, [mcpAurisNodes, auris7b, organism, yaw, pitch]);

  const activePoint =
    solarProjection?.byName?.[selectedBody] ||
    solarProjection?.byName?.Jupiter ||
    solarProjection?.points?.[0] ||
    null;

  const activeDoppler =
    activePoint && harmonics?.pefc_layer1_phi_substrate?.phi_squared_bridge?.body_doppler_h21_map?.[activePoint.name]
      ? harmonics.pefc_layer1_phi_substrate.phi_squared_bridge.body_doppler_h21_map[activePoint.name]
      : null;

  function onPointerDown(e) {
    setDragOrigin({ x: e.clientX, y: e.clientY, yaw, pitch });
    if (typeof onUserGrab === "function") onUserGrab("3d_camera_drag");
  }

  function onPointerMove(e) {
    if (!dragOrigin) return;
    const dx = e.clientX - dragOrigin.x;
    const dy = e.clientY - dragOrigin.y;
    setYaw((((dragOrigin.yaw + dx * 0.6) % 360) + 360) % 360);
    setPitch(Math.max(18, Math.min(86, dragOrigin.pitch + dy * 0.45)));
  }

  function onPointerUp() {
    setDragOrigin(null);
  }

  const isHardHold = posture === "HARD_HOLD" || focusFrame?.posture === "HARD_HOLD";
  const isNoSignal = focusFrame?.mode === "NO_SIGNAL";
  const reticleColor = isHardHold ? "#f43f5e" : focusFrame?.mode === "NOMINAL_PATROL" ? "#4fd1b5" : "#e5be67";
  const subsolarLon = focusFrame?.camera?.subsolar_lon_deg;
  const terminatorLine = useMemo(() => {
    if (typeof subsolarLon !== "number") return null;
    const rad = ((subsolarLon - 90) * Math.PI) / 180;
    const p1 = project3D(144 * Math.cos(rad), 144 * Math.sin(rad), 0, yaw, pitch, cx, cy);
    const p2 = project3D(-144 * Math.cos(rad), -144 * Math.sin(rad), 0, yaw, pitch, cx, cy);
    return { x1: p1.sx, y1: p1.sy, x2: p2.sx, y2: p2.sy };
  }, [subsolarLon, yaw, pitch]);

  return (
    <div className={glassCockpit ? "flex h-full min-h-0 flex-col gap-2" : "flex flex-col gap-2"}>
      {/* Toolbar */}
      <div className="flex shrink-0 flex-wrap items-center justify-between gap-1.5 font-mono text-[10px]">
        <div className="inline-flex rounded-lg border border-[#234359] bg-[#04101a] p-0.5">
          <button
            type="button"
            onClick={() => {
              setMode("SOLAR");
              if (typeof onUserGrab === "function") onUserGrab("mode_toggle");
            }}
            className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-semibold transition ${
              mode === "SOLAR" ? "bg-[#e5be67]/20 text-[#e5be67]" : "text-[#8ea6b5] hover:text-[#edf4f7]"
            }`}
          >
            <Orbit className="h-3 w-3" />
            SOLAR
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("AURIS");
              if (typeof onUserGrab === "function") onUserGrab("mode_toggle");
            }}
            className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-semibold transition ${
              mode === "AURIS" ? "bg-cyan-500/20 text-cyan-300" : "text-[#8ea6b5] hover:text-[#edf4f7]"
            }`}
          >
            <Sparkles className="h-3 w-3" />
            AURIS 9-NODE
          </button>
        </div>

        <div className="flex items-center gap-2 text-[9px] text-[#8ea6b5]">
          <span className={isHardHold ? "font-bold text-rose-400" : "text-[#8ea6b5]"}>
            {isHardHold ? "RETICLE: HARD HOLD" : `YAW ${Math.round(yaw)}° · TILT ${Math.round(pitch)}°`}
          </span>
          {!glassCockpit && (
            <input
              type="range"
              min={18}
              max={86}
              value={Math.round(pitch)}
              onChange={(e) => setPitch(Number(e.target.value))}
              aria-label="Orbital pitch tilt"
              className="h-1 w-14 accent-[#4fd1b5]"
            />
          )}
          <button
            type="button"
            onClick={() => {
              setPitch(52);
              setYaw(22);
            }}
            title="Reset 3D camera"
            className="rounded border border-[#234359] bg-[#061522] p-0.5 text-[#8ea6b5] hover:text-[#edf4f7]"
          >
            <RotateCcw className="h-3 w-3" />
          </button>
        </div>
      </div>

      {/* 3D Perspective Viewport */}
      {mode === "SOLAR" ? (
        !solarProjection ? (
          <FailClosedState
            title="3D ORRERY STANDBY"
            source="state/aureon_outer_solar_system_observatory.json"
            detail="No synthetic planet coordinates generated."
          />
        ) : (
          <div className={glassCockpit ? "flex min-h-0 flex-1 flex-col gap-2" : "space-y-2"}>
            <svg
              viewBox="0 0 440 304"
              className={`${glassCockpit ? "min-h-0 flex-1" : "h-[230px]"} w-full cursor-grab rounded-lg border ${
                isHardHold ? "border-rose-500/75 shadow-[0_0_24px_rgba(244,63,94,0.18)]" : "border-[#1a3548]"
              } bg-[#030b12] active:cursor-grabbing`}
              onPointerDown={onPointerDown}
              onPointerMove={onPointerMove}
              onPointerUp={onPointerUp}
              onPointerLeave={onPointerUp}
              role="img"
              aria-label="3D Orbital Observatory JPL DE440/441"
            >
              <defs>
                <radialGradient id="bridgeSunGlow" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor={isHardHold ? "rgba(244,63,94,0.38)" : "rgba(246,200,95,0.45)"} />
                  <stop offset="55%" stopColor="rgba(79,209,181,0.08)" />
                  <stop offset="100%" stopColor="rgba(3,11,18,0)" />
                </radialGradient>
              </defs>
              <circle cx={cx} cy={cy} r={146} fill="url(#bridgeSunGlow)" />

              {/* Real UTC Solar Terminator Reference Vector */}
              {terminatorLine && (
                <line
                  x1={terminatorLine.x1}
                  y1={terminatorLine.y1}
                  x2={terminatorLine.x2}
                  y2={terminatorLine.y2}
                  stroke="rgba(79,209,181,0.28)"
                  strokeWidth="1"
                  strokeDasharray="4 4"
                />
              )}

              {/* Orbital Ellipses in 3D projection */}
              {solarProjection.rings.map((ring) => (
                <polyline
                  key={ring.name}
                  points={ring.pointsAttr}
                  fill="none"
                  stroke={
                    ring.name === selectedBody
                      ? "rgba(229,190,103,0.65)"
                      : ring.isProbe
                        ? "rgba(56,189,248,0.22)"
                        : "rgba(79,209,181,0.2)"
                  }
                  strokeWidth={ring.name === selectedBody ? 1.4 : 0.75}
                  strokeDasharray={ring.isProbe ? "3 3" : undefined}
                />
              ))}

              {/* Active Synodic Aspect Chords */}
              {solarProjection.aspectChords.map((c) => (
                <line
                  key={c.pair}
                  x1={c.x1}
                  y1={c.y1}
                  x2={c.x2}
                  y2={c.y2}
                  stroke="rgba(229,190,103,0.35)"
                  strokeWidth="1"
                  strokeDasharray="3 3"
                />
              ))}

              {/* Active NASA-JPL DSN Beams */}
              {solarProjection.dsnBeams.map((b) => (
                <line
                  key={b.id}
                  x1={b.x1}
                  y1={b.y1}
                  x2={b.x2}
                  y2={b.y2}
                  stroke="rgba(34,211,238,0.6)"
                  strokeWidth="1.2"
                  strokeDasharray="2 2"
                />
              ))}

              {/* Depth-sorted 15 JPL Bodies */}
              {solarProjection.points.map((pt) => {
                const isSel = pt.name === selectedBody;
                const baseR =
                  pt.name === "Sun"
                    ? 8.5
                    : pt.name === "Jupiter" || pt.name === "Saturn"
                      ? 5.6
                      : pt.name === "Moon"
                        ? 2.5
                        : 4.1;
                const rad = Math.max(2.2, baseR * pt.scale);
                return (
                  <g
                    key={pt.name}
                    className="cursor-pointer"
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedBody(pt.name);
                      if (typeof onUserGrab === "function") onUserGrab(`body_${pt.name}`);
                    }}
                  >
                    {isSel && (
                      <g>
                        <circle
                          cx={pt.sx}
                          cy={pt.sy}
                          r={rad + 6}
                          fill="none"
                          stroke={reticleColor}
                          strokeWidth={isHardHold ? "1.8" : "1.3"}
                          strokeDasharray="3 2"
                        />
                        <line x1={pt.sx - rad - 11} y1={pt.sy} x2={pt.sx - rad - 5} y2={pt.sy} stroke={reticleColor} strokeWidth="1.2" />
                        <line x1={pt.sx + rad + 5} y1={pt.sy} x2={pt.sx + rad + 11} y2={pt.sy} stroke={reticleColor} strokeWidth="1.2" />
                        <line x1={pt.sx} y1={pt.sy - rad - 11} x2={pt.sx} y2={pt.sy - rad - 5} stroke={reticleColor} strokeWidth="1.2" />
                        <line x1={pt.sx} y1={pt.sy + rad + 5} x2={pt.sx} y2={pt.sy + rad + 11} stroke={reticleColor} strokeWidth="1.2" />
                      </g>
                    )}
                    {pt.inCorridor && (
                      <circle cx={pt.sx} cy={pt.sy} r={rad + 3} fill="none" stroke="#f472b6" strokeWidth="1" />
                    )}
                    <circle cx={pt.sx} cy={pt.sy} r={rad} fill={pt.color} stroke="#040c14" strokeWidth="1" />
                    {pt.name !== "Moon" && pt.name !== "Juno" && (
                      <text
                        x={pt.sx + rad + 3}
                        y={pt.sy + 3}
                        fill={isSel ? "#e5be67" : "#c5d7e3"}
                        fontSize={isSel ? "9" : "7.8"}
                        fontFamily="JetBrains Mono, monospace"
                        fontWeight={isSel ? "700" : "500"}
                      >
                        {pt.name.replace(/_/g, " ")}
                      </text>
                    )}
                  </g>
                );
              })}

              <text x="10" y="16" fill="#7390a3" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                DE440/441 · {outerSolar?.bodies_tracked ?? 0}/{outerSolar?.bodies_total ?? 15} BODIES · DSN {outerSolar?.dsn_telemetry?.active_links_count ?? 0} LINKS
              </text>
              {focusFrame?.camera?.reticle_label && (
                <text
                  x="430"
                  y="16"
                  textAnchor="end"
                  fill={reticleColor}
                  fontSize="8.5"
                  fontWeight="700"
                  fontFamily="JetBrains Mono, monospace"
                >
                  {isHardHold ? "HOLD LOCK // VETO" : isNoSignal ? "NO SIGNAL" : focusFrame.camera.reticle_label}
                </text>
              )}
              <text x="10" y="294" fill="#e5be67" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
                Sun-SSB {fmtNum(outerSolar?.barycenter_dynamics?.sun_ssb_offset_solar_radii, 3, " R☉")} · Γ {fmtNum(outerSolar?.heliospheric_organism_coherence, 3)}
                {typeof subsolarLon === "number" ? ` · UTC SUBSOLAR ${subsolarLon >= 0 ? "+" : ""}${subsolarLon.toFixed(1)}°` : ""}
              </text>
            </svg>

            {/* Compact Live Ephemeris Footer for Selected Body */}
            {activePoint && (
              <div className="grid grid-cols-4 gap-1.5 rounded-lg border border-[#1d394e] bg-[#05121d]/90 p-2 font-mono text-[9.5px]">
                <div>
                  <div className="text-[#7390a3]">BODY</div>
                  <div className="truncate font-bold text-[#e5be67]">{activePoint.name.replace(/_/g, " ")}</div>
                </div>
                <div>
                  <div className="text-[#7390a3]">HELIO r / LON</div>
                  <div className="tabular-nums text-[#edf4f7]">
                    {fmtNum(activePoint.info?.r_helio_au, 2, " AU")} · {fmtNum(activePoint.info?.helio_ecliptic_lon_deg, 1, "°")}
                  </div>
                </div>
                <div>
                  <div className="text-[#7390a3]">SPEED / LIGHT</div>
                  <div className="tabular-nums text-[#4fd1b5]">
                    {fmtNum(activePoint.info?.v_helio_km_s, 1, "km/s")} · {fmtNum(activePoint.info?.one_way_light_min, 1, "m")}
                  </div>
                </div>
                <div>
                  <div className="text-[#7390a3]">H21 DOPPLER</div>
                  <div className="tabular-nums text-cyan-300">
                    {activeDoppler ? fmtSigned(activeDoppler.doppler_shift_khz, 1, " kHz") : "—"}
                  </div>
                </div>
              </div>
            )}
          </div>
        )
      ) : !aurisProjection ? (
        <FailClosedState
          title="AURIS 9-NODE RING STANDBY"
          source="MCP :8077 auris_nodes / state/aureon_dr_auris_7b_state.json"
          detail="Awaiting live Auris node readings."
        />
      ) : (
        <svg
          viewBox="0 0 440 304"
          className={`${glassCockpit ? "min-h-0 flex-1" : "h-[250px]"} w-full cursor-grab rounded-lg border ${
            isHardHold ? "border-rose-500/75" : "border-[#1a3548]"
          } bg-[#030b12] active:cursor-grabbing`}
          onPointerDown={onPointerDown}
          onPointerMove={onPointerMove}
          onPointerUp={onPointerUp}
          onPointerLeave={onPointerUp}
          role="img"
          aria-label="3D Auris 9-Node Resonance Ring"
        >
          <polygon
            points={aurisProjection.polygon}
            fill={isHardHold ? "rgba(244,63,94,0.14)" : "rgba(34,211,238,0.10)"}
            stroke={isHardHold ? "rgba(244,63,94,0.75)" : "rgba(79,209,181,0.55)"}
            strokeWidth="1.2"
          />
          <circle cx={cx} cy={cy} r={isHardHold ? 15 : 13} fill="none" stroke={reticleColor} strokeWidth="1.2" strokeDasharray="3 2" />
          <circle cx={cx} cy={cy} r={8} fill={reticleColor} opacity="0.85" />
          {aurisProjection.nodes.map((n) => {
            const col =
              n.verdict === "BUY" || n.verdict === "LIVE"
                ? "#4fd1b5"
                : n.verdict === "STABILISE"
                  ? "#38bdf8"
                  : "#e5be67";
            return (
              <g key={n.name}>
                <line x1={cx} y1={cy} x2={n.sx} y2={n.sy} stroke="rgba(148,163,184,0.22)" strokeWidth="0.8" />
                <circle cx={n.sx} cy={n.sy} r={5.2 * n.scale} fill={col} stroke="#040c14" strokeWidth="1" />
                <text
                  x={n.sx + 7}
                  y={n.sy + 3}
                  fill="#edf4f7"
                  fontSize="8.5"
                  fontFamily="JetBrains Mono, monospace"
                >
                  {n.name} {n.score !== null ? n.score.toFixed(2) : "—"}
                </text>
              </g>
            );
          })}
          <text x="10" y="16" fill="#22d3ee" fontSize="8.5" fontFamily="JetBrains Mono, monospace">
            AURIS 9-NODE MANDALA · SOURCE: {aurisProjection.source}
          </text>
        </svg>
      )}
    </div>
  );
}
