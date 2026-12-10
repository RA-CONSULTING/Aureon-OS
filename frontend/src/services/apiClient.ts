/**
 * apiClient — the single typed entry point to the Aureon operator REST surface.
 *
 * Every dashboard reaches the backend over relative `/api/...` paths, which Vite
 * proxies to the operator server in dev (see vite.config.ts) and are same-origin
 * in production. This wrapper gives the whole UI ONE honest contract:
 *
 *   - a uniform result: it returns data on success and throws a typed `ApiError`
 *     on any non-2xx or transport failure, so callers can distinguish "backend
 *     offline" from "backend said no" and degrade honestly (never fabricate).
 *   - a short timeout so a dead gateway surfaces as "offline" instead of hanging.
 *   - no embedded credentials, but an optional injected auth token: when an
 *     end-user session exists, its bearer is attached to every `/api/*` call so
 *     the backend can identify the tenant. With no session, no header is sent —
 *     the single-operator/same-origin path is unchanged.
 *
 * Prefer this over bare `fetch("/api/...")` in new code.
 */

/**
 * An optional async provider of the current auth bearer token (e.g. the Supabase
 * session access token). Injected once at app bootstrap via `setAuthTokenProvider`
 * so this module stays decoupled from the auth library (and testable). When it
 * returns null/throws, no `Authorization` header is attached — backward compatible.
 */
let authTokenProvider: (() => Promise<string | null>) | null = null;

export function setAuthTokenProvider(fn: (() => Promise<string | null>) | null): void {
  authTokenProvider = fn;
}

/** Thrown for any failed backend call. `offline` marks transport failures
 *  (gateway down / timeout / network) as opposed to a real HTTP error status. */
export class ApiError extends Error {
  readonly status: number;
  readonly offline: boolean;
  readonly path: string;
  constructor(message: string, opts: { status?: number; offline?: boolean; path: string }) {
    super(message);
    this.name = "ApiError";
    this.status = opts.status ?? 0;
    this.offline = opts.offline ?? false;
    this.path = opts.path;
  }
}

const DEFAULT_TIMEOUT_MS = 8000;

interface RequestOptions {
  /** Abort the request after this many ms (default 8000). */
  timeoutMs?: number;
  /** Extra headers merged over the defaults. */
  headers?: Record<string, string>;
  signal?: AbortSignal;
}

async function request<T>(
  method: "GET" | "POST" | "DELETE",
  path: string,
  body?: unknown,
  opts: RequestOptions = {},
): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), opts.timeoutMs ?? DEFAULT_TIMEOUT_MS);

  // If the caller passed their own signal, abort ours when theirs fires.
  if (opts.signal) {
    if (opts.signal.aborted) controller.abort();
    else opts.signal.addEventListener("abort", () => controller.abort(), { once: true });
  }

  // Attach the end-user session bearer when one exists (tenant identity). A missing
  // provider, a null token, or a throw all mean "no auth header" — unchanged behavior.
  let authHeader: Record<string, string> = {};
  try {
    const token = authTokenProvider ? await authTokenProvider() : null;
    if (token) authHeader = { Authorization: `Bearer ${token}` };
  } catch {
    /* token resolution failed — proceed unauthenticated */
  }

  let res: Response;
  try {
    res = await fetch(path, {
      method,
      cache: "no-store",
      signal: controller.signal,
      headers: {
        Accept: "application/json",
        ...(body !== undefined ? { "Content-Type": "application/json" } : {}),
        ...authHeader,
        ...opts.headers,
      },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    });
  } catch (err) {
    // fetch rejects only on transport failure (network down, CORS, abort) — the
    // gateway is unreachable. This is the honest "offline" signal.
    const aborted = err instanceof DOMException && err.name === "AbortError";
    throw new ApiError(aborted ? `Request to ${path} timed out` : `Cannot reach ${path}`, {
      offline: true,
      path,
    });
  } finally {
    window.clearTimeout(timeout);
  }

  if (!res.ok) {
    let detail = "";
    try {
      const j = await res.json();
      detail = typeof j?.error === "string" ? j.error : "";
    } catch {
      /* body was not JSON — keep the status-only message */
    }
    throw new ApiError(detail || `${method} ${path} -> ${res.status}`, {
      status: res.status,
      path,
    });
  }

  // 204 / empty body -> return undefined as T
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  get: <T>(path: string, opts?: RequestOptions) => request<T>("GET", path, undefined, opts),
  post: <T>(path: string, body?: unknown, opts?: RequestOptions) =>
    request<T>("POST", path, body, opts),
  del: <T>(path: string, opts?: RequestOptions) => request<T>("DELETE", path, undefined, opts),
};

/**
 * `/api/pulse` — the operator's one-call vitals (providers + platform status +
 * organism + switchboard). The richest single read for a top-of-app health band.
 * Shape is intentionally permissive: fields the backend omits stay optional.
 */
export interface OperatorPulse {
  ok?: boolean;
  status?: "healthy" | "degraded" | "critical" | string;
  /** Configured LLM providers — a list; its length is the provider count. */
  providers?: unknown[];
  switchboard?: { total?: number; enabled?: number; armed?: number } & Record<string, unknown>;
  organism?: {
    connectome?: { coverage_pct?: number; nodes?: number; woven?: number } & Record<string, unknown>;
  } & Record<string, unknown>;
  service?: unknown;
  [key: string]: unknown;
}

/** Fetch the operator pulse. Throws `ApiError` (with `.offline`) when the
 *  backend is unreachable, so callers show an honest offline state. */
export async function fetchPulse(opts?: RequestOptions): Promise<OperatorPulse> {
  try {
    return await api.get<OperatorPulse>("/api/pulse", opts);
  } catch (err) {
    if (err instanceof ApiError && (err.status === 401 || err.status === 403)) {
      return await api.get<OperatorPulse>("/api/live/pulse", opts);
    }
    throw err;
  }
}

/**
 * `/api/substrates` — consolidated read-only status of the wave / DWC /
 * HNC-calibration substrate lanes (live status files + measured receipts).
 * Missing files degrade to `available: false`; nothing is fabricated.
 */
export interface SubstratesPayload {
  available: boolean;
  truth_status: string;
  generated_utc?: string;
  wave?: {
    available?: boolean;
    fresh?: boolean;
    freshness_s?: number | null;
    live?: {
      modality?: string;
      closed_loop?: boolean;
      step?: number;
      snr_db?: number;
      transmission_efficiency?: number;
      gate_a_passed?: boolean | null;
      gate_b_passed?: boolean | null;
      null_control_passed?: boolean | null;
      material_note?: string;
    } | null;
    proof?: { status?: string; critical_checks_passed?: number; critical_checks_total?: number };
  };
  dwc?: {
    available?: boolean;
    fresh?: boolean;
    freshness_s?: number | null;
    live?: {
      cell?: string;
      phase?: string;
      success?: number;
      energy_on_answer?: number;
      best_success?: number;
      total_cycles?: number;
    } | null;
    proof?: {
      status?: string;
      critical_checks_passed?: number;
      critical_checks_total?: number;
      headline?: {
        n2_bv?: number | null;
        n2_grover?: number | null;
        n3_grover?: number | null;
        n3_grover_energy_fraction?: number | null;
        chsh_classical_wave?: number | null;
      };
    };
  };
  hnc?: {
    calibration?: {
      status?: string;
      calibration?: { installed?: boolean; holdout_r_squared?: number | null; beta_clamped?: boolean };
    };
    power?: { status?: string; gates_status?: string | null };
  };
  sources?: Array<{ file: string; available: boolean; age_s?: number | null }>;
  claim_boundary?: string;
}

export function fetchSubstrates(opts?: RequestOptions): Promise<SubstratesPayload> {
  return api.get<SubstratesPayload>("/api/substrates", opts);
}

export interface ShortHorizonForecast {
  forecast_id: string;
  status: "pending" | "matured" | "censored" | string;
  symbol: string;
  issued_at: number;
  target_at: number;
  horizon_seconds: number;
  baseline_price: number;
  sources: string[];
  source_count: number;
  raw_probability_up: number | null;
  calibrated_probability_up: number | null;
  probability_up: number | null;
  direction: "UP" | "DOWN" | "FLAT" | string;
  calibration_status: string;
  expected_price: number | null;
  expected_return_bps: number | null;
  outcome_at?: number | null;
  outcome_price?: number | null;
  outcome_return_bps?: number | null;
  outcome_direction?: string | null;
  direction_correct?: boolean | null;
  scored?: boolean;
  censored_reason?: string | null;
}

export interface ShortHorizonItem {
  symbol: string;
  status: string;
  forecast: ShortHorizonForecast | null;
  calibration: {
    status: string;
    calibrated: boolean;
    sample_count: number;
    [key: string]: unknown;
  };
}

export interface ShortHorizonPayload {
  schema: string;
  available?: boolean;
  truth_status: string;
  fresh?: boolean;
  age_s?: number | null;
  blocker?: string;
  horizon_seconds?: number;
  items?: ShortHorizonItem[];
  counts?: Record<string, number>;
  rejections?: Record<string, number>;
  live_trading?: boolean;
  orders_placed?: boolean;
  [key: string]: unknown;
}

export function fetchShortHorizon(opts?: RequestOptions): Promise<ShortHorizonPayload> {
  return api.get<ShortHorizonPayload>("/api/short-horizon", opts);
}