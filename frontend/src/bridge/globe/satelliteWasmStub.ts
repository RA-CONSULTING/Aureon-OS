/**
 * Build-time stub for satellite.js v7 optional Emscripten WASM runtimes
 * (`#wasm-single-thread` / `#wasm-multi-thread`).
 *
 * The Command Console's SGP4 Web Worker uses only the pure-JS API
 * (`json2satrec`, `propagate`, `gstime`, `eciToGeodetic`). The WASM bulk
 * propagator is never invoked, and its Emscripten glue uses top-level await
 * plus Node-only `node:module` / `node:worker_threads` imports that cannot ship
 * to browsers. Vite aliases both specifiers to this module so the payload is
 * excluded from the bundle. If anything ever calls the WASM runtime, it fails
 * closed loudly instead of silently degrading.
 */
export default async function createWasmModuleUnavailable(): Promise<never> {
  throw new Error(
    "satellite.js WASM runtime is not bundled in the Aureon Command Console; use the pure-JS SGP4 API (json2satrec/propagate)."
  );
}
