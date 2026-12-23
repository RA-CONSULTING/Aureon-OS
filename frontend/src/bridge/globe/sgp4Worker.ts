/**
 * SGP4/SDP4 Orbital Propagation Web Worker (satellite.js v6+ CCSDS OMM JSON).
 *
 * Enforces the 2026 six-digit NORAD catalog rule: ingests CCSDS OMM objects
 * directly via satellite.json2satrec(omm) (preserving NORAD_CAT_ID >= 100000),
 * skips SatRecError.Decayed / non-zero errors, and streams a transferable
 * Float32Array [x, y, z, isStation, noradId, altKm] to PlanetaryGlobe3D for
 * single-draw-call THREE.InstancedMesh rendering.
 */

import * as satellite from "satellite.js";

export interface OmmObject {
  OBJECT_NAME: string;
  OBJECT_ID?: string;
  EPOCH: string;
  MEAN_MOTION: number;
  ECCENTRICITY: number;
  INCLINATION: number;
  RA_OF_ASC_NODE: number;
  ARG_OF_PERICENTER: number;
  MEAN_ANOMALY: number;
  EPHEMERIS_TYPE?: number;
  CLASSIFICATION_TYPE?: string;
  NORAD_CAT_ID: number;
  ELEMENT_SET_NO?: number;
  REV_AT_EPOCH?: number;
  BSTAR?: number;
  MEAN_MOTION_DOT?: number;
  MEAN_MOTION_DDOT?: number;
}

interface CompiledSat {
  satrec: satellite.SatRec;
  noradId: number;
  name: string;
  isStation: number;
}

const EARTH_RADIUS_KM = 6371.0;
let compiled: CompiledSat[] = [];
let timerId: ReturnType<typeof setInterval> | null = null;

function geodeticToSphereXYZ(latRad: number, lonRad: number, altKm: number): [number, number, number] {
  const clampedAlt = Math.min(0.45, Math.max(0.025, altKm / EARTH_RADIUS_KM));
  const r = 1.0 + clampedAlt;
  const cosLat = Math.cos(latRad);
  const x = r * cosLat * Math.cos(lonRad);
  const y = r * Math.sin(latRad);
  const z = -r * cosLat * Math.sin(lonRad);
  return [x, y, z];
}

function propagateTick(): void {
  if (compiled.length === 0) return;
  const now = new Date();
  const gmst = satellite.gstime(now);
  const stride = 6;
  const buf = new Float32Array(compiled.length * stride);
  let validCount = 0;
  let decayedCount = 0;

  for (let i = 0; i < compiled.length; i += 1) {
    const item = compiled[i];
    const pv = satellite.propagate(item.satrec, now);
    if (!pv || item.satrec.error !== 0 || !pv.position || typeof pv.position === "boolean") {
      if (item.satrec.error === satellite.SatRecError.Decayed) {
        decayedCount += 1;
      }
      continue;
    }
    const gd = satellite.eciToGeodetic(pv.position, gmst);
    const altKm = gd.height;
    if (!Number.isFinite(gd.latitude) || !Number.isFinite(gd.longitude) || !Number.isFinite(altKm) || altKm < 80) {
      continue;
    }
    const [x, y, z] = geodeticToSphereXYZ(gd.latitude, gd.longitude, altKm);
    const off = validCount * stride;
    buf[off] = x;
    buf[off + 1] = y;
    buf[off + 2] = z;
    buf[off + 3] = item.isStation;
    buf[off + 4] = item.noradId;
    buf[off + 5] = altKm;
    validCount += 1;
  }

  const trimmed = buf.slice(0, validCount * stride);
  (self as unknown as Worker).postMessage(
    {
      type: "POSITIONS",
      count: validCount,
      decayedCount,
      ts: now.getTime(),
      buffer: trimmed.buffer,
    },
    [trimmed.buffer]
  );
}

self.onmessage = (evt: MessageEvent) => {
  const msg = evt.data;
  if (!msg || typeof msg !== "object") return;

  if (msg.type === "SET_OMM") {
    const stations: OmmObject[] = Array.isArray(msg.stations) ? msg.stations : [];
    const active: OmmObject[] = Array.isArray(msg.active) ? msg.active : [];
    const seen = new Set<number>();
    const next: CompiledSat[] = [];
    const meta: Array<{ noradId: number; name: string; isStation: boolean }> = [];

    const ingest = (list: OmmObject[], isStation: boolean) => {
      for (const omm of list) {
        if (!omm || typeof omm.NORAD_CAT_ID !== "number" || seen.has(omm.NORAD_CAT_ID)) continue;
        try {
          const satrec = satellite.json2satrec(omm as unknown as satellite.OMMJsonObject);
          if (satrec && satrec.error === 0) {
            seen.add(omm.NORAD_CAT_ID);
            next.push({
              satrec,
              noradId: omm.NORAD_CAT_ID,
              name: String(omm.OBJECT_NAME || `NORAD-${omm.NORAD_CAT_ID}`),
              isStation: isStation ? 1 : 0,
            });
            meta.push({
              noradId: omm.NORAD_CAT_ID,
              name: String(omm.OBJECT_NAME || `NORAD-${omm.NORAD_CAT_ID}`),
              isStation,
            });
          }
        } catch {
          // Drop malformed OMM record fail-closed
        }
      }
    };

    ingest(stations, true);
    ingest(active, false);
    compiled = next;

    (self as unknown as Worker).postMessage({
      type: "CATALOG_READY",
      total: compiled.length,
      sixDigitCount: compiled.filter((c) => c.noradId >= 100000).length,
      meta,
    });

    if (timerId !== null) clearInterval(timerId);
    propagateTick();
    timerId = setInterval(propagateTick, 1000);
  } else if (msg.type === "STOP") {
    if (timerId !== null) {
      clearInterval(timerId);
      timerId = null;
    }
  }
};
