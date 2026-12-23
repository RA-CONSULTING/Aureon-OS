/**
 * Native React Three Fiber (R3F v8 / Three.js 0.160) GPU Planetary, Harmonic & Market 3D Globe.
 *
 * Strictly budgeted well below 300 MB VRAM (co-resident with Aureon 7B Q4_K_M ~5.8 GB):
 *   - dpr={[1, 2]}, ZERO React setState inside useFrame (direct ref/uniform/matrix mutation).
 *   - Physically plausible Rayleigh/Mie atmospheric limb + real UTC day/night solar terminator GLSL shader.
 *   - Offline-safe Natural Earth world-atlas@2.0.2 TopoJSON coastlines stroked via three-geojson-geometry.
 *   - Direct 360x181 GPU THREE.DataTexture NOAA OVATION Prime aurora shader overlay (HDR toneMapped={false}).
 *   - Single THREE.InstancedMesh SGP4 satellite swarm driven by Web Worker Float32Array (6-digit NORAD ready).
 *   - USGS seismic epicenters (mag->radius, depth->color), NASA EONET hazards, OpenSky dead-reckoned aviation,
 *     read-only crypto geodesic market arcs (orders=0), and 9-Node Auris Lattice orbital ring.
 *   - Selective HDR Bloom (<EffectComposer disableNormalPass><Bloom mipmapBlur luminanceThreshold={1.0} intensity={1.1} />).
 *   - <CameraControls> 'controlstart' immediately yields control to human MANUAL_OVERRIDE; honors prefers-reduced-motion.
 */

import { Component, type ErrorInfo, type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { CameraControls, Line } from "@react-three/drei";
import { Bloom, EffectComposer } from "@react-three/postprocessing";
import * as THREE from "three";
import { feature } from "topojson-client";
import type { Topology, GeometryCollection } from "topojson-specification";
import GeoJsonGeometry from "three-geojson-geometry";
import type { GeoJson } from "three-geojson-geometry";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import type {
  AircraftState,
  AurisNodeStatus,
  EonetEvent,
  LiveCryptoTick,
  PlanetaryFeedsState,
  QuakeEvent,
} from "./usePlanetaryFeeds";

export type GlobeLayerKey = "aurora" | "satellites" | "seismic" | "eonet" | "aviation" | "markets" | "auris";

export interface SelectedGlobeEntity {
  id: string;
  kind: "satellite" | "quake" | "eonet" | "aircraft" | "auris" | "market";
  label: string;
  detail: string;
  lon: number;
  lat: number;
  evidenceLayer: string;
  committed: boolean;
}

interface PlanetaryGlobe3DProps {
  feeds: PlanetaryFeedsState;
  activeStation: string;
  posture: "AUTONOMOUS_WATCH" | "OBSERVER_INSPECT" | "HARD_HOLD";
  focusFrame: Record<string, unknown> | null;
  enabledLayers: Record<GlobeLayerKey, boolean>;
  selectedEntity: SelectedGlobeEntity | null;
  onSelectEntity: (entity: SelectedGlobeEntity | null) => void;
  onHumanControlStart: (reason: string) => void;
  fallbackNode?: ReactNode;
}

const EARTH_RADIUS_M = 6_371_000.0;
// HDR (RGB > 1.0) arc colours so ONLY live market arcs cross the Bloom luminanceThreshold of 1.0
const HDR_ARC_BUY = new THREE.Color(0.35, 1.65, 1.25);
const HDR_ARC_SELL = new THREE.Color(1.85, 0.35, 0.55);
const MAX_SATS = 3000;
const MAX_AIRCRAFT = 400;
const MAX_QUAKES = 250;

// 5 Canonical Camera Stations (Section 5C)
const STATION_CAMERA_TARGETS: Record<string, { lon: number; lat: number; dist: number; label: string }> = {
  S01: { lon: 0, lat: 48, dist: 2.75, label: "Global Helioterminator & OVATION Aurora" },
  S02: { lon: -5.93, lat: 54.6, dist: 2.45, label: "Dr. Auris Throne & HNC Connectome Pulse" },
  S03: { lon: -20, lat: 25, dist: 2.55, label: "Seismic / EONET & Multi-Venue Markets" },
  S04: { lon: -6.2, lat: 53.8, dist: 1.95, label: "Regional RF / GloTEC & Belfast Aviation Corridor" },
  S05: { lon: -5.93, lat: 54.6, dist: 2.35, label: "Governance / Switchboard HOLD Inspector" },
};

const VENUE_HUBS: Record<string, { lon: number; lat: number }> = {
  belfast: { lon: -5.93, lat: 54.6 },
  frankfurt: { lon: 8.68, lat: 50.11 },
  newyork: { lon: -74.0, lat: 40.71 },
  tokyo: { lon: 139.69, lat: 35.69 },
};

function latLonToVec3(latDeg: number, lonDeg: number, radius = 1.0): THREE.Vector3 {
  const lat = THREE.MathUtils.degToRad(latDeg);
  const lon = THREE.MathUtils.degToRad(lonDeg);
  const cosLat = Math.cos(lat);
  return new THREE.Vector3(radius * cosLat * Math.cos(lon), radius * Math.sin(lat), -radius * cosLat * Math.sin(lon));
}

function computeUtcSubsolarVector(): THREE.Vector3 {
  const now = new Date();
  const utcHours = now.getUTCHours() + now.getUTCMinutes() / 60 + now.getUTCSeconds() / 3600;
  const subsolarLon = (((12.0 - utcHours) * 15.0 + 180.0) % 360.0) - 180.0;
  const startOfYear = Date.UTC(now.getUTCFullYear(), 0, 0);
  const dayOfYear = (now.getTime() - startOfYear) / 86_400_000;
  const subsolarLat = 23.439 * Math.sin((2 * Math.PI * (dayOfYear - 81)) / 365.2422);
  return latLonToVec3(subsolarLat, subsolarLon, 1.0).normalize();
}

// ── Physically Plausible Day/Night Terminator + Rayleigh/Mie Limb Shaders ───

const EARTH_VERT = /* glsl */ `
  varying vec3 vNormalWorld;
  varying vec3 vWorldPos;
  varying vec2 vUv;
  void main() {
    vUv = uv;
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vWorldPos = wp.xyz;
    vNormalWorld = normalize(mat3(modelMatrix) * normal);
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const EARTH_FRAG = /* glsl */ `
  uniform vec3 uSunDir;
  uniform float uHardHold;
  uniform float uCloudDrift;
  uniform float uTexReady;
  uniform sampler2D uDayTex;
  uniform sampler2D uNightTex;
  uniform sampler2D uCloudTex;
  uniform sampler2D uTopoTex;
  varying vec3 vNormalWorld;
  varying vec3 vWorldPos;
  varying vec2 vUv;

  void main() {
    vec3 N = normalize(vNormalWorld);
    vec3 V = normalize(cameraPosition - vWorldPos);
    vec3 L = normalize(uSunDir);

    // Equirectangular UV aligned so lon=0 (Greenwich) matches Three.js SphereGeometry seam
    vec2 eqUv = vec2(fract(vUv.x + 0.5), vUv.y);
    float topo = texture2D(uTopoTex, eqUv).r;
    // Subtle shaded relief micro-gradient along longitude/latitude
    float topoDx = texture2D(uTopoTex, vec2(fract(eqUv.x + 0.0012), eqUv.y)).r - topo;
    float topoDy = texture2D(uTopoTex, vec2(eqUv.x, clamp(eqUv.y + 0.0018, 0.0, 1.0))).r - topo;
    vec3 reliefNormal = normalize(N + vec3(-topoDx, -topoDy, topoDx) * (0.45 * uTexReady));

    float ndotl = dot(reliefNormal, L);
    float dayMix = smoothstep(-0.14, 0.18, ndotl);
    float twilight = exp(-pow(ndotl * 6.5, 2.0));

    // Fallback procedural ocean/ice blended into NASA Blue Marble Day Albedo once decoded
    float lat = abs(N.y);
    vec3 procDay = mix(vec3(0.035, 0.13, 0.22), vec3(0.055, 0.18, 0.27), 1.0 - lat * 0.65)
                 + vec3(0.32, 0.42, 0.48) * smoothstep(0.84, 0.96, lat) * 0.45;
    vec3 nasaDay = texture2D(uDayTex, eqUv).rgb * (0.92 + 0.18 * topo);
    vec3 dayAlbedo = mix(procDay, nasaDay, uTexReady);

    // VIIRS Black Marble 2016 Night City Lights blended smoothly across UTC terminator
    vec3 nightBase = vec3(0.010, 0.024, 0.045);
    vec3 nasaNight = texture2D(uNightTex, eqUv).rgb;
    vec3 cityLights = nasaNight * vec3(1.15, 0.88, 0.52) * (1.0 - smoothstep(-0.08, 0.12, ndotl)) * uTexReady;

    // NASA Blue Marble Clouds (drifting gently along longitude)
    float cloudSample = texture2D(uCloudTex, vec2(fract(eqUv.x + uCloudDrift), eqUv.y)).r * uTexReady;
    float cloudMask = smoothstep(0.22, 0.82, cloudSample) * 0.58;

    // Subtle terminator sunset band + Fresnel Rayleigh/Mie limb scatter
    vec3 twilightGlow = vec3(0.88, 0.46, 0.18) * twilight * 0.20;
    float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.4);
    vec3 scatterTint = mix(vec3(0.18, 0.68, 0.88), vec3(0.96, 0.22, 0.34), uHardHold);
    vec3 limbScatter = scatterTint * fresnel * (0.42 + 0.45 * dayMix);

    vec3 litDay = dayAlbedo * (0.28 + 0.92 * max(ndotl, 0.0));
    litDay = mix(litDay, vec3(0.94, 0.97, 1.0) * (0.35 + 0.80 * max(ndotl, 0.0)), cloudMask);
    vec3 litNight = nightBase + cityLights * (1.0 - cloudMask * 0.65) + vec3(0.04, 0.06, 0.09) * cloudMask * 0.35;

    vec3 color = mix(litNight, litDay, dayMix) + twilightGlow + limbScatter;
    gl_FragColor = vec4(color, 1.0);
  }
`;

const ATMOS_VERT = /* glsl */ `
  varying vec3 vNormalWorld;
  varying vec3 vWorldPos;
  void main() {
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vWorldPos = wp.xyz;
    vNormalWorld = normalize(mat3(modelMatrix) * normal);
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const ATMOS_FRAG = /* glsl */ `
  uniform vec3 uSunDir;
  uniform float uHardHold;
  varying vec3 vNormalWorld;
  varying vec3 vWorldPos;
  void main() {
    vec3 N = normalize(vNormalWorld);
    vec3 V = normalize(cameraPosition - vWorldPos);
    float rim = pow(clamp(0.72 - dot(N, V), 0.0, 1.0), 3.2);
    float sunFactor = smoothstep(-0.35, 0.65, dot(N, normalize(uSunDir)));
    vec3 rayleigh = mix(vec3(0.18, 0.62, 0.92), vec3(0.96, 0.22, 0.36), uHardHold);
    vec3 mie = vec3(0.95, 0.78, 0.45) * 0.28 * sunFactor;
    vec3 col = (rayleigh + mie) * rim * (0.55 + 0.55 * sunFactor);
    gl_FragColor = vec4(col, rim * 0.68);
  }
`;

const AURORA_FRAG = /* glsl */ `
  uniform sampler2D uAuroraTex;
  varying vec2 vUv;
  void main() {
    // OVATION grid: lon 0..359 -> u in [0,1], lat -90..90 -> v in [0,1]
    float pct = texture2D(uAuroraTex, vec2(fract(vUv.x + 0.5), vUv.y)).r * 255.0;
    float alpha = smoothstep(8.0, 65.0, pct);
    if (alpha < 0.02) discard;
    // HDR colors (> 1.0) trigger selective Bloom only on active auroral peaks!
    vec3 lowCol = vec3(0.12, 1.35, 0.78);
    vec3 peakCol = vec3(1.45, 0.38, 1.32);
    vec3 col = mix(lowCol, peakCol, smoothstep(35.0, 90.0, pct));
    gl_FragColor = vec4(col * (0.65 + 0.95 * alpha), alpha * 0.78);
  }
`;

// ── Scene Sub-Components (Zero setState inside useFrame!) ───────────────────

function make1x1Texture(r: number, g: number, b: number): THREE.DataTexture {
  const tex = new THREE.DataTexture(new Uint8Array([r, g, b, 255]), 1, 1, THREE.RGBAFormat);
  tex.needsUpdate = true;
  return tex;
}

function EarthAndAtmosphere({ hardHold }: { hardHold: boolean }) {
  const earthUniforms = useMemo(
    () => ({
      uSunDir: { value: computeUtcSubsolarVector() },
      uHardHold: { value: hardHold ? 1.0 : 0.0 },
      uCloudDrift: { value: 0.0 },
      uTexReady: { value: 0.0 },
      uDayTex: { value: make1x1Texture(14, 42, 68) as THREE.Texture },
      uNightTex: { value: make1x1Texture(0, 0, 0) as THREE.Texture },
      uCloudTex: { value: make1x1Texture(0, 0, 0) as THREE.Texture },
      uTopoTex: { value: make1x1Texture(128, 128, 128) as THREE.Texture },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    []
  );
  const atmosUniforms = useMemo(
    () => ({
      uSunDir: { value: computeUtcSubsolarVector() },
      uHardHold: { value: hardHold ? 1.0 : 0.0 },
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    []
  );

  // Offline-safe bundled NASA Visible Earth fallback maps + optional progressive high-res upgrade
  useEffect(() => {
    let cancelled = false;
    const loader = new THREE.TextureLoader();
    const loaded: THREE.Texture[] = [];
    const applyTex = (
      key: "uDayTex" | "uNightTex" | "uCloudTex" | "uTopoTex",
      url: string,
      onDone?: () => void
    ) => {
      loader.load(
        url,
        (tex) => {
          if (cancelled) {
            tex.dispose();
            return;
          }
          tex.wrapS = THREE.RepeatWrapping;
          tex.wrapT = THREE.ClampToEdgeWrapping;
          tex.needsUpdate = true;
          loaded.push(tex);
          earthUniforms[key].value = tex;
          onDone?.();
        },
        undefined,
        () => undefined
      );
    };

    let readyCount = 0;
    const markReady = () => {
      readyCount += 1;
      if (readyCount >= 2 && !cancelled) {
        earthUniforms.uTexReady.value = 1.0;
      }
    };

    applyTex("uDayTex", "/assets/planet/blue_marble_day.jpg", markReady);
    applyTex("uNightTex", "/assets/planet/black_marble_night.jpg", markReady);
    applyTex("uCloudTex", "/assets/planet/clouds.jpg");
    applyTex("uTopoTex", "/assets/planet/topography.jpg");

    // Optional progressive high-res base URL when configured via VITE_PLANET_HIRES_BASE_URL
    const hiresBase = (import.meta as unknown as { env?: Record<string, string> }).env?.VITE_PLANET_HIRES_BASE_URL;
    if (hiresBase) {
      const clean = hiresBase.replace(/\/+$/, "");
      applyTex("uDayTex", `${clean}/blue_marble_day_4k.jpg`);
      applyTex("uNightTex", `${clean}/black_marble_night_4k.jpg`);
    }

    return () => {
      cancelled = true;
      for (const t of loaded) t.dispose();
    };
  }, [earthUniforms]);

  useFrame(({ clock }) => {
    const sun = computeUtcSubsolarVector();
    earthUniforms.uSunDir.value.copy(sun);
    atmosUniforms.uSunDir.value.copy(sun);
    earthUniforms.uCloudDrift.value = (clock.getElapsedTime() * 0.00045) % 1.0;
    const holdVal = hardHold ? 1.0 : 0.0;
    earthUniforms.uHardHold.value = holdVal;
    atmosUniforms.uHardHold.value = holdVal;
  });

  return (
    <group>
      <mesh>
        <sphereGeometry args={[1.0, 64, 48]} />
        <shaderMaterial vertexShader={EARTH_VERT} fragmentShader={EARTH_FRAG} uniforms={earthUniforms} />
      </mesh>
      <mesh scale={[1.055, 1.055, 1.055]}>
        <sphereGeometry args={[1.0, 48, 36]} />
        <shaderMaterial
          vertexShader={ATMOS_VERT}
          fragmentShader={ATMOS_FRAG}
          uniforms={atmosUniforms}
          transparent
          depthWrite={false}
          side={THREE.BackSide}
          blending={THREE.AdditiveBlending}
        />
      </mesh>
    </group>
  );
}

function VectorCoastlines({ hardHold }: { hardHold: boolean }) {
  const [geo, setGeo] = useState<THREE.BufferGeometry | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function loadAtlas(url: string) {
      const res = await fetch(url);
      if (!res.ok) return false;
      const topo = (await res.json()) as Topology<{ countries: GeometryCollection }>;
      if (cancelled || !topo.objects?.countries) return false;
      const fc = feature(topo, topo.objects.countries) as unknown as {
        features?: Array<{ geometry: GeoJson | null }>;
      };
      // three-geojson-geometry accepts GeoJSON *geometries* (not FeatureCollections):
      // stroke each Natural Earth country onto sphere R=1.003, then merge into ONE draw call.
      const parts: THREE.BufferGeometry[] = [];
      for (const f of fc.features || []) {
        const g = f?.geometry;
        if (g && (g.type === "Polygon" || g.type === "MultiPolygon")) {
          parts.push(new GeoJsonGeometry(g, 1.003, 2));
        }
      }
      const merged = parts.length > 0 ? mergeGeometries(parts, false) : null;
      for (const p of parts) p.dispose();
      if (!merged) return false;
      if (!cancelled) {
        setGeo((prev) => {
          prev?.dispose();
          return merged;
        });
      }
      return true;
    }
    void loadAtlas("/assets/planet/countries-110m.json").then(() => {
      if (!cancelled) void loadAtlas("/assets/planet/countries-50m.json").catch(() => undefined);
    });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    return () => {
      geo?.dispose();
    };
  }, [geo]);

  if (!geo) return null;
  return (
    <lineSegments geometry={geo}>
      <lineBasicMaterial
        color={hardHold ? "#fb7185" : "#4fd1b5"}
        transparent
        opacity={0.42}
        depthWrite={false}
      />
    </lineSegments>
  );
}

function OvationAuroraShell({ grid, visible }: { grid: Uint8Array | null; visible: boolean }) {
  const texRef = useRef<THREE.DataTexture | null>(null);
  const uniforms = useMemo(() => {
    const empty = new Uint8Array(360 * 181);
    const tex = new THREE.DataTexture(empty, 360, 181, THREE.RedFormat, THREE.UnsignedByteType);
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.wrapS = THREE.RepeatWrapping;
    tex.needsUpdate = true;
    texRef.current = tex;
    return { uAuroraTex: { value: tex } };
  }, []);

  useEffect(() => {
    if (!grid || !texRef.current || grid.length !== 360 * 181) return;
    texRef.current.image.data.set(grid);
    texRef.current.needsUpdate = true;
  }, [grid]);

  useEffect(() => {
    return () => {
      texRef.current?.dispose();
    };
  }, []);

  if (!visible || !grid) return null;
  return (
    <mesh scale={[1.018, 1.018, 1.018]}>
      <sphereGeometry args={[1.0, 64, 48]} />
      <shaderMaterial
        vertexShader={EARTH_VERT}
        fragmentShader={AURORA_FRAG}
        uniforms={uniforms}
        transparent
        depthWrite={false}
        toneMapped={false}
        blending={THREE.AdditiveBlending}
      />
    </mesh>
  );
}

function SatelliteSwarmInstanced({
  stations,
  active,
  visible,
  onSelectEntity,
}: {
  stations: PlanetaryFeedsState["ommStations"];
  active: PlanetaryFeedsState["ommActive"];
  visible: boolean;
  onSelectEntity: (e: SelectedGlobeEntity) => void;
}) {
  const meshRef = useRef<THREE.InstancedMesh>(null);
  const workerRef = useRef<Worker | null>(null);
  const positionsRef = useRef<Float32Array | null>(null);
  const countRef = useRef(0);
  const metaMapRef = useRef<Map<number, { name: string; isStation: boolean }>>(new Map());
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const stationCol = useMemo(() => new THREE.Color(1.85, 1.45, 0.55), []); // HDR gold
  const activeCol = useMemo(() => new THREE.Color(0.35, 1.25, 1.45), []); // HDR cyan
  const lastTapIdRef = useRef<string | null>(null);

  useEffect(() => {
    const worker = new Worker(new URL("./sgp4Worker.ts", import.meta.url), { type: "module" });
    workerRef.current = worker;
    worker.onmessage = (evt: MessageEvent) => {
      const m = evt.data;
      if (m?.type === "CATALOG_READY" && Array.isArray(m.meta)) {
        const next = new Map<number, { name: string; isStation: boolean }>();
        for (const row of m.meta) next.set(row.noradId, { name: row.name, isStation: row.isStation });
        metaMapRef.current = next;
      } else if (m?.type === "POSITIONS" && m.buffer instanceof ArrayBuffer) {
        positionsRef.current = new Float32Array(m.buffer);
        countRef.current = Math.min(MAX_SATS, Number(m.count || 0));
      }
    };
    return () => {
      worker.postMessage({ type: "STOP" });
      worker.terminate();
      workerRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!workerRef.current) return;
    if (stations.length === 0 && active.length === 0) return;
    workerRef.current.postMessage({ type: "SET_OMM", stations, active });
  }, [stations, active]);

  useFrame(() => {
    const mesh = meshRef.current;
    const buf = positionsRef.current;
    if (!mesh || !visible || !buf || countRef.current === 0) {
      if (mesh) mesh.count = 0;
      return;
    }
    const n = countRef.current;
    mesh.count = n;
    for (let i = 0; i < n; i += 1) {
      const off = i * 6;
      const isSt = buf[off + 3] > 0.5;
      dummy.position.set(buf[off], buf[off + 1], buf[off + 2]);
      const sc = isSt ? 0.015 : 0.0085;
      dummy.scale.set(sc, sc, sc);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      mesh.setColorAt(i, isSt ? stationCol : activeCol);
    }
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  });

  return (
    <instancedMesh
      ref={meshRef}
      args={[undefined, undefined, MAX_SATS]}
      visible={visible}
      onClick={(e) => {
        e.stopPropagation();
        const idx = e.instanceId;
        const buf = positionsRef.current;
        if (idx === undefined || !buf || idx * 6 + 5 >= buf.length) return;
        const off = idx * 6;
        const noradId = Math.round(buf[off + 4]);
        const altKm = Math.round(buf[off + 5]);
        const info = metaMapRef.current.get(noradId);
        const id = `sat-${noradId}`;
        const committed = lastTapIdRef.current === id;
        lastTapIdRef.current = id;
        const vec = new THREE.Vector3(buf[off], buf[off + 1], buf[off + 2]).normalize();
        const lat = THREE.MathUtils.radToDeg(Math.asin(vec.y));
        const lon = THREE.MathUtils.radToDeg(Math.atan2(-vec.z, vec.x));
        onSelectEntity({
          id,
          kind: "satellite",
          label: info?.name || `NORAD ${noradId}`,
          detail: `NORAD #${noradId}${noradId >= 100000 ? " (6-digit OMM)" : ""} · Alt ${altKm} km`,
          lon,
          lat,
          evidenceLayer: "Layer 01: Source-linked (CelesTrak CCSDS OMM JSON)",
          committed,
        });
      }}
    >
      <octahedronGeometry args={[1, 0]} />
      <meshBasicMaterial toneMapped={false} />
    </instancedMesh>
  );
}

function SeismicAndHazardMarkers({
  quakes,
  eonet,
  showSeismic,
  showEonet,
  onSelectEntity,
}: {
  quakes: QuakeEvent[];
  eonet: EonetEvent[];
  showSeismic: boolean;
  showEonet: boolean;
  onSelectEntity: (e: SelectedGlobeEntity) => void;
}) {
  const quakeMeshRef = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const upVec = useMemo(() => new THREE.Vector3(0, 0, 1), []);
  const lastTapRef = useRef<string | null>(null);
  const shallowHdr = useMemo(() => new THREE.Color(1.9, 0.45, 0.35), []);
  const midCol = useMemo(() => new THREE.Color(1.5, 0.95, 0.32), []);
  const deepCol = useMemo(() => new THREE.Color(0.55, 0.72, 1.35), []);

  useFrame(({ clock }) => {
    const mesh = quakeMeshRef.current;
    if (!mesh) return;
    if (!showSeismic || quakes.length === 0) {
      mesh.count = 0;
      return;
    }
    const t = clock.getElapsedTime();
    const n = Math.min(MAX_QUAKES, quakes.length);
    mesh.count = n;
    for (let i = 0; i < n; i += 1) {
      const q = quakes[i];
      const pos = latLonToVec3(q.lat, q.lon, 1.008);
      dummy.position.copy(pos);
      dummy.quaternion.setFromUnitVectors(upVec, pos.clone().normalize());
      const pulse = 1.0 + 0.25 * Math.sin(t * 2.8 + i);
      const r = Math.max(0.012, q.pulse_radius) * pulse;
      dummy.scale.set(r, r, r);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      mesh.setColorAt(i, q.depth_tier === "deep" ? deepCol : q.depth_tier === "intermediate" ? midCol : shallowHdr);
    }
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  });

  return (
    <group>
      <instancedMesh
        ref={quakeMeshRef}
        args={[undefined, undefined, MAX_QUAKES]}
        visible={showSeismic}
        onClick={(e) => {
          e.stopPropagation();
          const idx = e.instanceId;
          if (idx === undefined || idx >= quakes.length) return;
          const q = quakes[idx];
          const committed = lastTapRef.current === q.id;
          lastTapRef.current = q.id;
          onSelectEntity({
            id: q.id,
            kind: "quake",
            label: `M${q.mag.toFixed(1)} Earthquake`,
            detail: `${q.place} · Depth ${q.depth_km} km (${q.depth_tier})`,
            lon: q.lon,
            lat: q.lat,
            evidenceLayer: "Layer 01: Source-linked (USGS GeoJSON)",
            committed,
          });
        }}
      >
        <ringGeometry args={[0.55, 1.0, 18]} />
        <meshBasicMaterial side={THREE.DoubleSide} toneMapped={false} transparent opacity={0.85} />
      </instancedMesh>

      {showEonet &&
        eonet.slice(0, 60).map((ev) => {
          const pos = latLonToVec3(ev.lat, ev.lon, 1.016);
          const isVolcano = ev.categories.some((c) => c.toLowerCase().includes("volcano"));
          return (
            <mesh
              key={ev.id}
              position={pos}
              onClick={(e) => {
                e.stopPropagation();
                const committed = lastTapRef.current === ev.id;
                lastTapRef.current = ev.id;
                onSelectEntity({
                  id: ev.id,
                  kind: "eonet",
                  label: ev.title,
                  detail: `${ev.categories.join(", ")} · ${ev.date_utc || "open"}`,
                  lon: ev.lon,
                  lat: ev.lat,
                  evidenceLayer: "Layer 01: Source-linked (NASA EONET v3)",
                  committed,
                });
              }}
            >
              <coneGeometry args={[0.014, 0.032, 4]} />
              <meshBasicMaterial color={isVolcano ? [1.95, 0.55, 0.2] : [1.6, 1.1, 0.25]} toneMapped={false} />
            </mesh>
          );
        })}
    </group>
  );
}

function AviationDeadReckoned({
  aircraft,
  retrievedAtMs,
  visible,
  onSelectEntity,
}: {
  aircraft: AircraftState[];
  retrievedAtMs: number;
  visible: boolean;
  onSelectEntity: (e: SelectedGlobeEntity) => void;
}) {
  const meshRef = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const col = useMemo(() => new THREE.Color(1.4, 1.45, 0.55), []);
  const lastTapRef = useRef<string | null>(null);

  useFrame(() => {
    const mesh = meshRef.current;
    if (!mesh) return;
    if (!visible || aircraft.length === 0) {
      mesh.count = 0;
      return;
    }
    const dtS = Math.min(300, Math.max(0, (Date.now() - retrievedAtMs) / 1000));
    const n = Math.min(MAX_AIRCRAFT, aircraft.length);
    mesh.count = n;
    for (let i = 0; i < n; i += 1) {
      const ac = aircraft[i];
      let lon = ac.lon;
      let lat = ac.lat;
      if (!ac.on_ground && ac.velocity_m_s && ac.velocity_m_s > 0 && ac.true_track_deg !== null) {
        const dist = ac.velocity_m_s * dtS;
        const brg = THREE.MathUtils.degToRad(ac.true_track_deg);
        const latRad = THREE.MathUtils.degToRad(lat);
        lat = Math.max(-89.5, Math.min(89.5, lat + THREE.MathUtils.radToDeg((dist * Math.cos(brg)) / EARTH_RADIUS_M)));
        lon = (((lon + THREE.MathUtils.radToDeg((dist * Math.sin(brg)) / (EARTH_RADIUS_M * Math.max(0.08, Math.cos(latRad)))) + 180) % 360) - 180);
      }
      const altR = 1.012 + Math.min(0.03, Math.max(0, (ac.baro_altitude_m || 0) / 500_000));
      dummy.position.copy(latLonToVec3(lat, lon, altR));
      dummy.scale.set(0.009, 0.009, 0.009);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
      mesh.setColorAt(i, col);
    }
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  });

  return (
    <instancedMesh
      ref={meshRef}
      args={[undefined, undefined, MAX_AIRCRAFT]}
      visible={visible}
      onClick={(e) => {
        e.stopPropagation();
        const idx = e.instanceId;
        if (idx === undefined || idx >= aircraft.length) return;
        const ac = aircraft[idx];
        const committed = lastTapRef.current === ac.icao24;
        lastTapRef.current = ac.icao24;
        onSelectEntity({
          id: ac.icao24,
          kind: "aircraft",
          label: ac.callsign || ac.icao24.toUpperCase(),
          detail: `${ac.origin_country} · Alt ${Math.round(ac.baro_altitude_m || 0)}m · ${Math.round(ac.velocity_m_s || 0)} m/s`,
          lon: ac.lon,
          lat: ac.lat,
          evidenceLayer: "Layer 01: Source-linked (OpenSky REST, dead-reckoned)",
          committed,
        });
      }}
    >
      <tetrahedronGeometry args={[1, 0]} />
      <meshBasicMaterial toneMapped={false} />
    </instancedMesh>
  );
}

function CryptoGeodesicArcs({ ticks, visible }: { ticks: LiveCryptoTick[]; visible: boolean }) {
  const arcs = useMemo(() => {
    if (!visible || ticks.length === 0) return [];
    const pairs: Array<[keyof typeof VENUE_HUBS, keyof typeof VENUE_HUBS]> = [
      ["belfast", "frankfurt"],
      ["frankfurt", "tokyo"],
      ["belfast", "newyork"],
      ["newyork", "frankfurt"],
    ];
    return ticks.slice(0, 8).map((tick, idx) => {
      const [aKey, bKey] = pairs[idx % pairs.length];
      const start = latLonToVec3(VENUE_HUBS[aKey].lat, VENUE_HUBS[aKey].lon, 1.008);
      const end = latLonToVec3(VENUE_HUBS[bKey].lat, VENUE_HUBS[bKey].lon, 1.008);
      const mid = start.clone().add(end).multiplyScalar(0.5).normalize().multiplyScalar(1.26 + (idx % 3) * 0.04);
      const curve = new THREE.QuadraticBezierCurve3(start, mid, end);
      return {
        id: tick.id,
        points: curve.getPoints(28).map((p) => [p.x, p.y, p.z] as [number, number, number]),
        isBuy: tick.side === "BUY",
      };
    });
  }, [ticks, visible]);

  if (!visible || arcs.length === 0) return null;
  return (
    <group>
      {arcs.map((a) => (
        <Line
          key={a.id}
          points={a.points}
          color={a.isBuy ? HDR_ARC_BUY : HDR_ARC_SELL}
          lineWidth={1.3}
          toneMapped={false}
          transparent
          opacity={0.78}
        />
      ))}
    </group>
  );
}

function AurisLatticeRing({
  nodes,
  visible,
  onSelectEntity,
}: {
  nodes: AurisNodeStatus[];
  visible: boolean;
  onSelectEntity: (e: SelectedGlobeEntity) => void;
}) {
  const groupRef = useRef<THREE.Group>(null);
  const lastTapRef = useRef<string | null>(null);

  useFrame((_, delta) => {
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.04;
    }
  });

  if (!visible || nodes.length === 0) return null;
  const ringR = 1.42;
  return (
    <group ref={groupRef} rotation={[0.28, 0, 0.12]}>
      {nodes.map((node, idx) => {
        const theta = (idx / nodes.length) * Math.PI * 2;
        const x = ringR * Math.cos(theta);
        const z = ringR * Math.sin(theta);
        const y = node.confidence !== null ? (node.confidence - 0.5) * 0.22 : 0;
        const isHold = node.status === "no_data" || node.verdict.toUpperCase() === "HOLD";
        return (
          <mesh
            key={node.name}
            position={[x, y, z]}
            onClick={(e) => {
              e.stopPropagation();
              const id = `auris-${node.name}`;
              const committed = lastTapRef.current === id;
              lastTapRef.current = id;
              onSelectEntity({
                id,
                kind: "auris",
                label: `Auris Node: ${node.name}`,
                detail:
                  node.status === "no_data"
                    ? "HOLD / no_data (awaiting live series)"
                    : `Verdict ${node.verdict} · Conf ${node.confidence?.toFixed(3) ?? "—"}`,
                lon: THREE.MathUtils.radToDeg(theta) - 180,
                lat: 15,
                evidenceLayer: "Layer 02: Company-recorded (9-Node Auris Lattice)",
                committed,
              });
            }}
          >
            <sphereGeometry args={[0.026, 12, 12]} />
            <meshBasicMaterial
              color={isHold ? [1.65, 1.1, 0.25] : [0.35, 1.55, 1.75]}
              toneMapped={false}
            />
          </mesh>
        );
      })}
    </group>
  );
}

function FocusCameraRig({
  activeStation,
  posture,
  selectedEntity,
  onHumanControlStart,
}: {
  activeStation: string;
  posture: "AUTONOMOUS_WATCH" | "OBSERVER_INSPECT" | "HARD_HOLD";
  selectedEntity: SelectedGlobeEntity | null;
  onHumanControlStart: (reason: string) => void;
}) {
  const controlsRef = useRef<CameraControls>(null);

  // Human Control Supremacy (Section 5C): subscribe directly to CameraControls 'controlstart'
  useEffect(() => {
    const ctrl = controlsRef.current;
    if (!ctrl) return undefined;
    const onStart = () => {
      onHumanControlStart("camera_controls_controlstart");
    };
    ctrl.addEventListener("controlstart", onStart);
    return () => {
      ctrl.removeEventListener("controlstart", onStart);
    };
  }, [onHumanControlStart]);

  // Automated camera flight on station / committed entity change (honors prefers-reduced-motion)
  useEffect(() => {
    const ctrl = controlsRef.current;
    if (!ctrl) return;
    if (posture === "OBSERVER_INSPECT" && !selectedEntity?.committed) return;

    const reducedMotion =
      typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const smooth = !reducedMotion;

    if (selectedEntity?.committed) {
      const targetPos = latLonToVec3(selectedEntity.lat, selectedEntity.lon, 1.0);
      const camPos = latLonToVec3(selectedEntity.lat, selectedEntity.lon, 2.05);
      void ctrl.setLookAt(camPos.x, camPos.y, camPos.z, targetPos.x * 0.25, targetPos.y * 0.25, targetPos.z * 0.25, smooth);
      return;
    }

    const st = STATION_CAMERA_TARGETS[activeStation] || STATION_CAMERA_TARGETS.S01;
    const camPos = latLonToVec3(st.lat, st.lon, st.dist);
    void ctrl.setLookAt(camPos.x, camPos.y, camPos.z, 0, 0, 0, smooth);
  }, [activeStation, posture, selectedEntity]);

  return <CameraControls ref={controlsRef} makeDefault minDistance={1.45} maxDistance={5.0} smoothTime={0.65} />;
}

// ── Graceful WebGL Error Boundary (headless/software fallback) ──────────────

class WebGLBoundary extends Component<{ fallback: ReactNode; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError(): { failed: boolean } {
    return { failed: true };
  }
  componentDidCatch(_err: Error, _info: ErrorInfo): void {
    // Graceful fallback to 2D SVG OrbitalObservatory3D
  }
  render() {
    return this.state.failed ? this.props.fallback : this.props.children;
  }
}

export function PlanetaryGlobe3D({
  feeds,
  activeStation,
  posture,
  enabledLayers,
  selectedEntity,
  onSelectEntity,
  onHumanControlStart,
  fallbackNode = null,
}: PlanetaryGlobe3DProps) {
  const hardHold = posture === "HARD_HOLD";
  const quakes = feeds.snapshot?.layer_01_source_linked?.hazards?.usgs_earthquakes?.events || [];
  const eonet = feeds.snapshot?.layer_01_source_linked?.hazards?.nasa_eonet?.events || [];
  const aircraft = feeds.snapshot?.layer_01_source_linked?.aviation?.aircraft || [];
  const aurisNodes = feeds.snapshot?.layer_02_company_recorded?.auris_lattice?.nodes || [];
  const retrievedAtMs = feeds.lastFetchedAt || Date.now();

  return (
    <WebGLBoundary fallback={fallbackNode}>
      <div
        data-testid="r3f-planetary-globe"
        className={`relative h-full w-full overflow-hidden rounded-lg border ${
          hardHold ? "border-rose-500/80 shadow-[0_0_24px_rgba(244,63,94,0.22)]" : "border-[#1a3548]"
        } bg-[#020810]`}
      >
        <Canvas
          dpr={[1, 2]}
          camera={{ position: [0, 0.85, 2.75], fov: 42, near: 0.05, far: 100 }}
          gl={{ antialias: true, powerPreference: "high-performance", alpha: false }}
        >
          <color attach="background" args={["#020810"]} />
          <ambientLight intensity={0.35} />
          <EarthAndAtmosphere hardHold={hardHold} />
          <VectorCoastlines hardHold={hardHold} />
          <OvationAuroraShell grid={feeds.ovationGrid} visible={enabledLayers.aurora} />
          <SatelliteSwarmInstanced
            stations={feeds.ommStations}
            active={feeds.ommActive}
            visible={enabledLayers.satellites}
            onSelectEntity={onSelectEntity}
          />
          <SeismicAndHazardMarkers
            quakes={quakes}
            eonet={eonet}
            showSeismic={enabledLayers.seismic}
            showEonet={enabledLayers.eonet}
            onSelectEntity={onSelectEntity}
          />
          <AviationDeadReckoned
            aircraft={aircraft}
            retrievedAtMs={retrievedAtMs}
            visible={enabledLayers.aviation}
            onSelectEntity={onSelectEntity}
          />
          <CryptoGeodesicArcs ticks={feeds.cryptoTicks} visible={enabledLayers.markets} />
          <AurisLatticeRing nodes={aurisNodes} visible={enabledLayers.auris} onSelectEntity={onSelectEntity} />
          <FocusCameraRig
            activeStation={activeStation}
            posture={posture}
            selectedEntity={selectedEntity}
            onHumanControlStart={onHumanControlStart}
          />
          {/* @react-three/postprocessing v2.19: normal pass is disabled by default (opt-in via enableNormalPass) */}
          <EffectComposer>
            <Bloom mipmapBlur luminanceThreshold={1.0} intensity={1.1} />
          </EffectComposer>
        </Canvas>

        {/* Compact Top-Left HUD Overlay (Zero Form Clutter) */}
        <div className="pointer-events-none absolute left-2 top-2 flex flex-wrap items-center gap-1 font-mono text-[8.5px]">
          <span className="rounded border border-[#1d394e] bg-[#04101a]/85 px-1.5 py-0.5 text-[#4fd1b5]">
            R3F WebGL2 · ≤300MB VRAM
          </span>
          <span className="rounded border border-[#1d394e] bg-[#04101a]/85 px-1.5 py-0.5 text-[#e5be67]">
            SATS {feeds.ommStations.length + feeds.ommActive.length}
            {feeds.ommSixDigitCount > 0 ? ` (${feeds.ommSixDigitCount} 6-dig)` : ""}
          </span>
          <span className="rounded border border-[#1d394e] bg-[#04101a]/85 px-1.5 py-0.5 text-[#cbd5e1]">
            EQ {quakes.length} · EONET {eonet.length} · AIR {aircraft.length}
          </span>
        </div>

        {/* Tap-to-Preview / Second-Tap-to-Commit Entity Inspector Badge */}
        {selectedEntity && (
          <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between gap-2 rounded-md border border-[#e5be67]/60 bg-[#05121d]/92 px-2.5 py-1.5 font-mono text-[9px] backdrop-blur-md">
            <div className="min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="font-bold text-[#e5be67]">{selectedEntity.label}</span>
                <span className="rounded border border-[#4fd1b5]/40 bg-[#4fd1b5]/10 px-1 text-[8px] text-[#4fd1b5]">
                  {selectedEntity.committed ? "LOCKED" : "TAP AGAIN TO FLY"}
                </span>
              </div>
              <div className="truncate text-[#cbd5e1]">{selectedEntity.detail}</div>
              <div className="truncate text-[8px] text-[#8ea6b5]">{selectedEntity.evidenceLayer}</div>
            </div>
            <button
              type="button"
              onClick={() => onSelectEntity(null)}
              className="shrink-0 rounded border border-[#234359] bg-[#071826] px-2 py-0.5 text-[9px] text-[#cbd5e1] hover:border-[#4fd1b5]"
            >
              CLEAR
            </button>
          </div>
        )}
      </div>
    </WebGLBoundary>
  );
}
