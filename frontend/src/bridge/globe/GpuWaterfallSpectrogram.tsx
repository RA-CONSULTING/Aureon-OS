/**
 * GPU Ring-Buffer Waterfall (1024 x 512 THREE.DataTexture, ~2 MB VRAM) +
 * webgl-plot MIT 2D Multi-Trace Oscilloscope.
 *
 * Zero-allocation ring buffer updated row-by-row via circular shader offset
 * uniform uHeadRow — NEVER calls React setState inside animation frames.
 *
 * Synchronized multi-domain spectral columns:
 *   [0..340]   HNC Field (Λ(t), coherence Γ, ψ, symbolic_life_score)
 *   [341..680] 9 Auris Nodes (Owl..Panda, honestly blank on hold_nodes/no_data)
 *   [681..1023] Solar/RF & Wave Substrates (NOAA Bz_gsm, solar wind, hnc_rf_benchmark, obsidian_wave DWC)
 */

import { useEffect, useRef } from "react";
import * as THREE from "three";
import { WebglPlot } from "webgl-plot";
import type { PlanetaryFeedsState } from "./usePlanetaryFeeds";

interface GpuWaterfallSpectrogramProps {
  feeds: PlanetaryFeedsState;
  focusFrame: Record<string, unknown> | null;
  compact?: boolean;
}

const TEX_W = 1024;
const TEX_H = 512;
const SCOPE_POINTS = 256;

const WF_VERT = /* glsl */ `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`;

const WF_FRAG = /* glsl */ `
  uniform sampler2D uDataTex;
  uniform float uHeadRow;
  varying vec2 vUv;
  void main() {
    // Circular ring-buffer row offset so newest telemetry scrolls smoothly downward
    float v = fract(vUv.y + uHeadRow);
    vec4 s = texture2D(uDataTex, vec2(vUv.x, v));
    gl_FragColor = vec4(s.rgb, 1.0);
  }
`;

function heatColor(norm: number, domain: 0 | 1 | 2): [number, number, number] {
  const v = Math.max(0, Math.min(1, norm));
  if (domain === 0) {
    // HNC Field: deep teal -> mint -> gold
    return [Math.round(v * 230), Math.round(60 + v * 175), Math.round(90 + (1 - v) * 90)];
  }
  if (domain === 1) {
    // 9 Auris Nodes: cyan -> violet
    return [Math.round(30 + v * 165), Math.round(90 + v * 140), Math.round(130 + v * 120)];
  }
  // Solar/RF & DWC: amber -> crimson on anomalies
  return [Math.round(80 + v * 175), Math.round(45 + (1 - v * 0.4) * 165 * v), Math.round(25 + v * 60)];
}

export function GpuWaterfallSpectrogram({ feeds, focusFrame, compact = false }: GpuWaterfallSpectrogramProps) {
  const wfCanvasRef = useRef<HTMLCanvasElement>(null);
  const scopeCanvasRef = useRef<HTMLCanvasElement>(null);
  const latestDataRef = useRef<{ feeds: PlanetaryFeedsState; focusFrame: Record<string, unknown> | null }>({
    feeds,
    focusFrame,
  });
  latestDataRef.current = { feeds, focusFrame };

  // 1. 1024 x 512 Zero-Allocation THREE.DataTexture Circular Ring-Buffer Waterfall
  useEffect(() => {
    const canvas = wfCanvasRef.current;
    if (!canvas) return undefined;

    let renderer: THREE.WebGLRenderer | null = null;
    try {
      renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: "low-power" });
    } catch {
      return undefined;
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.setSize(canvas.clientWidth || 320, canvas.clientHeight || 88, false);

    const scene = new THREE.Scene();
    const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

    // ~2 MB RGBA8 ring-buffer texture (1024 x 512 x 4 bytes)
    const buffer = new Uint8Array(TEX_W * TEX_H * 4);
    const dataTex = new THREE.DataTexture(buffer, TEX_W, TEX_H, THREE.RGBAFormat, THREE.UnsignedByteType);
    dataTex.minFilter = THREE.LinearFilter;
    dataTex.magFilter = THREE.LinearFilter;
    dataTex.wrapT = THREE.RepeatWrapping;
    dataTex.needsUpdate = true;

    const uniforms = {
      uDataTex: { value: dataTex },
      uHeadRow: { value: 0.0 },
    };

    const quad = new THREE.Mesh(
      new THREE.PlaneGeometry(2, 2),
      new THREE.ShaderMaterial({ vertexShader: WF_VERT, fragmentShader: WF_FRAG, uniforms })
    );
    scene.add(quad);

    let headRow = 0;
    let rafId = 0;
    let lastWrite = 0;

    const tick = (nowMs: number) => {
      if (nowMs - lastWrite >= 250) {
        lastWrite = nowMs;
        const { feeds: curFeeds, focusFrame: curFocus } = latestDataRef.current;
        const snap = curFeeds.snapshot;
        const hnc = snap?.layer_02_company_recorded?.hnc_field;
        const aurisNodes = snap?.layer_02_company_recorded?.auris_lattice?.nodes || [];
        const swpc = snap?.layer_01_source_linked?.swpc;
        const rf = snap?.layer_02_company_recorded?.rf_benchmark?.latest;
        const dwc = snap?.layer_02_company_recorded?.wave_dwc_substrates?.dwc?.live;

        const gamma = Number(hnc?.coherence_gamma ?? (curFocus?.heart_charter as { gamma?: number } | undefined)?.gamma ?? 0);
        const lam = Number(hnc?.lambda_t ?? (curFocus?.heart_charter as { lambda_t?: number } | undefined)?.lambda_t ?? 0);
        const psi = Number(hnc?.consciousness_psi ?? 0);
        const life = Number(hnc?.symbolic_life_score ?? 0);
        const bz = Number(swpc?.solar_wind_imf?.bz_gsm_nt ?? 0);
        const windSpeed = Number(swpc?.solar_wind_plasma?.proton_speed_km_s ?? 0);
        const zLag = Number(rf?.gate_trail?.[0]?.metrics?.z_lag_max ?? 0);
        const dwcRes = Number(dwc?.residual ?? 0);

        const rowBase = headRow * TEX_W * 4;
        for (let x = 0; x < TEX_W; x += 1) {
          let r = 4;
          let g = 12;
          let b = 20;
          if (x < 341) {
            // Domain 0: HNC Field (4 bands across 0..340)
            const band = Math.floor((x / 341) * 4);
            const val =
              band === 0
                ? Math.min(1, Math.abs(lam) / 25)
                : band === 1
                  ? Math.min(1, Math.max(0, gamma))
                  : band === 2
                    ? Math.min(1, Math.max(0, psi))
                    : Math.min(1, Math.max(0, life));
            if (val > 0.001) [r, g, b] = heatColor(val, 0);
          } else if (x < 682) {
            // Domain 1: 9 Auris Nodes (9 stripes across 341..681; honest dark band if no_data/hold)
            const idx = Math.min(8, Math.floor(((x - 341) / 341) * 9));
            const node = aurisNodes[idx];
            if (node && node.status === "live" && typeof node.confidence === "number") {
              [r, g, b] = heatColor(node.confidence, 1);
            }
          } else {
            // Domain 2: Solar/RF & obsidian_wave DWC (4 stripes across 682..1023)
            const band = Math.floor(((x - 682) / 342) * 4);
            const val =
              band === 0
                ? Math.min(1, Math.abs(bz) / 15)
                : band === 1
                  ? Math.min(1, Math.max(0, (windSpeed - 250) / 500))
                  : band === 2
                    ? Math.min(1, Math.abs(zLag) / 60)
                    : Math.min(1, Math.abs(dwcRes));
            if (val > 0.001) [r, g, b] = heatColor(val, 2);
          }
          const o = rowBase + x * 4;
          buffer[o] = r;
          buffer[o + 1] = g;
          buffer[o + 2] = b;
          buffer[o + 3] = 255;
        }
        headRow = (headRow + 1) % TEX_H;
        uniforms.uHeadRow.value = headRow / TEX_H;
        dataTex.needsUpdate = true;
      }

      renderer?.render(scene, camera);
      rafId = window.requestAnimationFrame(tick);
    };

    rafId = window.requestAnimationFrame(tick);
    return () => {
      window.cancelAnimationFrame(rafId);
      dataTex.dispose();
      quad.geometry.dispose();
      (quad.material as THREE.Material).dispose();
      renderer?.dispose();
    };
  }, []);

  // 2. webgl-plot MIT 2D Multi-Trace Oscilloscope (Γ, Λ normalized, IMF Bz)
  useEffect(() => {
    const canvas = scopeCanvasRef.current;
    if (!canvas) return undefined;
    canvas.width = (canvas.clientWidth || 300) * Math.min(window.devicePixelRatio || 1, 2);
    canvas.height = (canvas.clientHeight || 64) * Math.min(window.devicePixelRatio || 1, 2);

    let wglp: WebglPlot | null = null;
    try {
      wglp = new WebglPlot(canvas);
    } catch {
      return undefined;
    }

    // webgl-plot v1.1 UnifiedLinePlot: interleaved [x, y] points, Y-only ring updates (zero allocation per tick)
    const plotter = wglp.newUnifiedLinePlotter(3);
    const makeInterleaved = (): Float32Array => {
      const pts = new Float32Array(SCOPE_POINTS * 2);
      for (let i = 0; i < SCOPE_POINTS; i += 1) {
        pts[i * 2] = (i / (SCOPE_POINTS - 1)) * 2 - 1;
        pts[i * 2 + 1] = 0;
      }
      return pts;
    };
    plotter.initLines([
      { points: makeInterleaved(), color: [0.31, 0.82, 0.71, 1] },
      { points: makeInterleaved(), color: [0.9, 0.75, 0.4, 1] },
      { points: makeInterleaved(), color: [0.95, 0.35, 0.5, 1] },
    ]);
    const yGamma = new Float32Array(SCOPE_POINTS);
    const yLambda = new Float32Array(SCOPE_POINTS);
    const yBz = new Float32Array(SCOPE_POINTS);
    const pushSample = (buf: Float32Array, v: number) => {
      buf.copyWithin(0, 1);
      buf[SCOPE_POINTS - 1] = v;
    };

    let rafId = 0;
    let lastSample = 0;
    const renderScope = (nowMs: number) => {
      if (nowMs - lastSample >= 250) {
        lastSample = nowMs;
        const { feeds: curFeeds, focusFrame: curFocus } = latestDataRef.current;
        const hnc = curFeeds.snapshot?.layer_02_company_recorded?.hnc_field;
        const imf = curFeeds.snapshot?.layer_01_source_linked?.swpc?.solar_wind_imf;
        const gRaw = hnc?.coherence_gamma ?? (curFocus?.heart_charter as { gamma?: number } | undefined)?.gamma;
        const lRaw = hnc?.lambda_t ?? (curFocus?.heart_charter as { lambda_t?: number } | undefined)?.lambda_t;
        const bRaw = imf?.bz_gsm_nt;

        const gY = typeof gRaw === "number" ? Math.max(-0.95, Math.min(0.95, gRaw * 1.6 - 0.8)) : 0;
        const lY = typeof lRaw === "number" ? Math.max(-0.95, Math.min(0.95, Math.tanh(lRaw / 15) * 0.85)) : 0;
        const bY = typeof bRaw === "number" ? Math.max(-0.95, Math.min(0.95, (bRaw / 15) * 0.85)) : 0;
        pushSample(yGamma, gY);
        pushSample(yLambda, lY);
        pushSample(yBz, bY);
        plotter.updateLineY(0, yGamma);
        plotter.updateLineY(1, yLambda);
        plotter.updateLineY(2, yBz);
      }
      wglp?.clear();
      plotter.draw();
      rafId = window.requestAnimationFrame(renderScope);
    };

    rafId = window.requestAnimationFrame(renderScope);
    return () => {
      window.cancelAnimationFrame(rafId);
      plotter.cleanup();
    };
  }, []);

  const holdNodes = feeds.snapshot?.layer_02_company_recorded?.auris_lattice?.hold_nodes || [];

  return (
    <div
      data-testid="gpu-waterfall-panel"
      className="flex flex-col gap-1.5 rounded-lg border border-[#1a3448] bg-[#040e17]/92 p-2 font-mono text-[9px]"
    >
      <div className="flex items-center justify-between gap-2">
        <span className="font-bold text-[#e5be67]">GPU RING-BUFFER WATERFALL (1024×512 · 2MB VRAM)</span>
        <span className="text-[#8ea6b5]">
          HNC · AURIS 9-NODE ({holdNodes.length} HOLD) · SOLAR/RF/DWC
        </span>
      </div>
      <div className={`grid gap-1.5 ${compact ? "grid-cols-1" : "grid-cols-1 md:grid-cols-2"}`}>
        <canvas
          ref={wfCanvasRef}
          aria-label="1024x512 GPU Ring-Buffer Spectrogram"
          className={`${compact ? "h-[62px]" : "h-[76px]"} w-full rounded border border-[#1a3448] bg-[#020810]`}
        />
        <div className="relative">
          <canvas
            ref={scopeCanvasRef}
            aria-label="webgl-plot 2D Oscilloscope"
            className={`${compact ? "h-[62px]" : "h-[76px]"} w-full rounded border border-[#1a3448] bg-[#020810]`}
          />
          <div className="pointer-events-none absolute right-1.5 top-1 flex gap-1.5 text-[8px]">
            <span className="text-[#4fd1b5]">Γ</span>
            <span className="text-[#e5be67]">Λ</span>
            <span className="text-rose-400">Bz_gsm</span>
          </div>
        </div>
      </div>
    </div>
  );
}
