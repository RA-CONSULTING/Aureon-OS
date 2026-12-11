import { useEffect, useMemo, useState } from 'react';

type BucketFlow = {
  count: number;
  energy_usd: number;
  energy_share: number;
  share_delta: number;
  net_flow_usd: number;
  pressure: number;
  breadth_up_ratio: number;
  avg_change_24h_pct: number;
  turbulence_pct: number;
  viscosity_bps: number;
  kinetic_move_pct: number;
  flow_state: 'INFLOW' | 'OUTFLOW' | 'BALANCED' | string;
};

type VenueFlow = {
  count: number;
  energy_usd: number;
  energy_share: number;
  net_flow_usd: number;
  pressure: number;
  max_abs_move_liquid_pct: number;
};

type EnergyCarrier = {
  venue: string;
  pair: string;
  bucket: string;
  price: number;
  change_24h_pct: number;
  energy_usd: number;
};

type GlobalEnergyFlow = {
  generated_at?: string;
  truth_status?: string;
  instrument_count?: number;
  directional_instrument_count?: number;
  volume_observed_instrument_count?: number;
  volume_unavailable_instruments?: number;
  total_energy_usd?: number;
  net_directional_flow_usd?: number;
  global_pressure?: number;
  breadth_up_ratio?: number;
  spiky_ratio?: number;
  flow_regime?: string;
  fluid?: { viscosity_bps?: number; turbulence_pct?: number; reynolds_index?: number; regime?: string };
  kinetic?: { interval_sec?: number; volume_weighted_move_pct?: number; instruments_compared?: number };
  stablecoin_reservoir?: { energy_usd?: number; pair_count?: number; share_of_total?: number };
  rotation?: {
    dominant_inflow_bucket?: string | null;
    dominant_outflow_bucket?: string | null;
    rotation_intensity?: number;
  };
  buckets?: Record<string, BucketFlow>;
  venues?: Record<string, VenueFlow>;
  quote_liquidity?: Record<string, { energy_usd: number; share: number }>;
  top_energy_carriers?: EnergyCarrier[];
};

type BacktestGroup = {
  n: number;
  hits: number;
  hit_rate: number;
  direction_hit_rate: number;
  brier: number;
  smoothed_score: number;
};

type UnifiedBacktest = {
  truth_status?: string;
  horizon_sec?: number;
  total_graded?: number;
  pending_count?: number;
  hit_rate?: number;
  direction_hit_rate?: number;
  brier_score?: number;
  mean_move_pct?: number;
  per_bucket?: Record<string, BacktestGroup>;
};

type HistoryRow = {
  t: number;
  total_energy_usd: number;
  net_flow_usd: number;
  pressure: number;
  regime: string;
};

type EnergyFlowResponse = {
  ok: boolean;
  timestamp_utc?: string;
  global_energy_flow: GlobalEnergyFlow | null;
  unified_probability_backtest: UnifiedBacktest | null;
  category_correlation_matrix: { correlation_regime?: string; macro_regime?: string } | null;
  history: HistoryRow[];
};

const BUCKET_LABELS: Record<string, string> = {
  crypto_major: 'Crypto Majors',
  crypto_l1_l2: 'L1 / L2',
  crypto_defi_rwa: 'DeFi / RWA',
  crypto_ai_depin: 'AI / DePIN',
  crypto_gaming_nft: 'Gaming / NFT',
  crypto_altcoin: 'Altcoins',
  memecoin: 'Memecoins',
  stablecoin: 'Stablecoins',
  fiat_currency: 'Fiat / FX',
  commodity: 'Commodities',
  equity: 'Equities',
  global_index: 'Global Indices',
};

function labelBucket(bucket: string | null | undefined): string {
  if (!bucket) return '—';
  return BUCKET_LABELS[bucket] ?? bucket;
}

function formatUsdCompact(value: number | null | undefined): string {
  const v = typeof value === 'number' && Number.isFinite(value) ? value : 0;
  const sign = v < 0 ? '-' : '';
  const a = Math.abs(v);
  if (a >= 1e12) return `${sign}$${(a / 1e12).toFixed(2)}T`;
  if (a >= 1e9) return `${sign}$${(a / 1e9).toFixed(2)}B`;
  if (a >= 1e6) return `${sign}$${(a / 1e6).toFixed(2)}M`;
  if (a >= 1e3) return `${sign}$${(a / 1e3).toFixed(1)}K`;
  return `${sign}$${a.toFixed(2)}`;
}

function pct(value: number | null | undefined, digits = 1): string {
  const v = typeof value === 'number' && Number.isFinite(value) ? value : 0;
  return `${(v * 100).toFixed(digits)}%`;
}

function signedPct(value: number | null | undefined, digits = 2): string {
  const v = typeof value === 'number' && Number.isFinite(value) ? value : 0;
  return `${v >= 0 ? '+' : ''}${v.toFixed(digits)}%`;
}

function pressureColor(p: number): string {
  if (p >= 0.08) return '#4fd1b5';
  if (p <= -0.08) return '#f87171';
  return '#8ea6b5';
}

function Sparkline({ values, color }: { values: number[]; color: string }) {
  if (values.length < 2) {
    return <div className="h-10 text-[11px] text-[#6f8a9c]">Recording history…</div>;
  }
  const w = 220;
  const h = 40;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const points = values
    .map((v, i) => `${((i / (values.length - 1)) * w).toFixed(1)},${(h - ((v - min) / span) * h).toFixed(1)}`)
    .join(' ');
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="h-10 w-full" preserveAspectRatio="none">
      <polyline fill="none" stroke={color} strokeWidth="1.5" points={points} />
    </svg>
  );
}

export function UnifiedGlobalEnergyFlowPanel() {
  const [data, setData] = useState<EnergyFlowResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      try {
        const resp = await fetch('/api/frontier/global-energy-flow');
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const json = (await resp.json()) as EnergyFlowResponse;
        if (!cancelled) {
          setData(json);
          setError(null);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : String(err));
      }
    };
    void load();
    const timer = window.setInterval(() => void load(), 30_000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  const flow = data?.global_energy_flow ?? null;
  const backtest = data?.unified_probability_backtest ?? null;
  const corr = data?.category_correlation_matrix ?? null;

  const bucketRows = useMemo(
    () =>
      Object.entries(flow?.buckets ?? {}).sort(
        (a, b) => (b[1]?.energy_usd ?? 0) - (a[1]?.energy_usd ?? 0) || (b[1]?.count ?? 0) - (a[1]?.count ?? 0),
      ),
    [flow],
  );
  const venueRows = useMemo(
    () => Object.entries(flow?.venues ?? {}).sort((a, b) => (b[1]?.count ?? 0) - (a[1]?.count ?? 0)),
    [flow],
  );
  const quoteRows = useMemo(() => Object.entries(flow?.quote_liquidity ?? {}).slice(0, 8), [flow]);
  const history = data?.history ?? [];
  const pressureSeries = history.map((h) => Number(h.pressure) || 0);
  const energySeries = history.map((h) => Number(h.total_energy_usd) || 0);

  if (!flow) {
    return (
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
        <h3 className="text-sm font-semibold text-[#edf4f7]">Unified Global Energy Flow</h3>
        <p className="mt-2 text-xs text-[#8ea6b5]">
          {error ? `Energy flow ledger unavailable (${error}).` : 'Waiting for the planetary substrate hub to publish the unified energy ledger…'}
        </p>
      </section>
    );
  }

  const gp = Number(flow.global_pressure ?? 0);
  const net = Number(flow.net_directional_flow_usd ?? 0);
  const graded = Number(backtest?.total_graded ?? 0);

  return (
    <section className="space-y-4 rounded-lg border border-[#1a2f40] bg-[#0b1823] p-5">
      <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[#1a2f40] pb-3">
        <div>
          <h3 className="text-sm font-semibold text-[#edf4f7]">Unified Global Energy Flow</h3>
          <p className="mt-0.5 text-xs text-[#8ea6b5]">
            {flow.instrument_count ?? 0} instruments across {venueRows.length} venues, grouped by asset category. Energy means 24h
            USD volume, counted only where the exchange reports real volume (Kraken, Binance). Capital.com and Alpaca contribute
            price movement only ({flow.volume_unavailable_instruments ?? 0} instruments).
          </p>
        </div>
        <span className="font-mono text-[11px] text-[#8ea6b5]">
          {flow.truth_status ?? 'unknown'} · {flow.generated_at ? new Date(flow.generated_at).toLocaleTimeString() : '—'}
        </span>
      </div>

      {/* KPI strip */}
      <div className="grid grid-cols-1 gap-px overflow-hidden rounded-md border border-[#1a2f40] bg-[#1a2f40] sm:grid-cols-2 xl:grid-cols-5">
        <div className="bg-[#0b1823] p-4">
          <div className="text-xs text-[#8ea6b5]">Observed energy (24h)</div>
          <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-[#edf4f7]">
            {formatUsdCompact(flow.total_energy_usd)}
          </div>
          <Sparkline values={energySeries} color="#e5be67" />
        </div>
        <div className="bg-[#0b1823] p-4">
          <div className="text-xs text-[#8ea6b5]">Net directional flow</div>
          <div className="mt-1 font-mono text-xl font-semibold tabular-nums" style={{ color: net >= 0 ? '#4fd1b5' : '#f87171' }}>
            {net >= 0 ? '+' : ''}
            {formatUsdCompact(net)}
          </div>
          <div className="mt-1 text-[11px] text-[#8ea6b5]">
            Breadth up {pct(flow.breadth_up_ratio)} · spiky {pct(flow.spiky_ratio)}
          </div>
        </div>
        <div className="bg-[#0b1823] p-4">
          <div className="text-xs text-[#8ea6b5]">Global pressure</div>
          <div className="mt-1 font-mono text-xl font-semibold tabular-nums" style={{ color: pressureColor(gp) }}>
            {gp >= 0 ? '+' : ''}
            {gp.toFixed(3)}
          </div>
          <Sparkline values={pressureSeries} color={pressureColor(gp)} />
        </div>
        <div className="bg-[#0b1823] p-4">
          <div className="text-xs text-[#8ea6b5]">Fluid regime</div>
          <div className="mt-1 font-mono text-xl font-semibold text-[#e5be67]">{flow.flow_regime ?? '—'}</div>
          <div className="mt-1 font-mono text-[11px] text-[#8ea6b5]">
            Re {Number(flow.fluid?.reynolds_index ?? 0).toFixed(1)} · visc {Number(flow.fluid?.viscosity_bps ?? 0).toFixed(1)}bps · turb{' '}
            {Number(flow.fluid?.turbulence_pct ?? 0).toFixed(2)}%
          </div>
          <div className="mt-0.5 font-mono text-[11px] text-[#8ea6b5]">
            Kinetic {signedPct(flow.kinetic?.volume_weighted_move_pct, 3)} over {Math.round(Number(flow.kinetic?.interval_sec ?? 0))}s
          </div>
        </div>
        <div className="bg-[#0b1823] p-4">
          <div className="text-xs text-[#8ea6b5]">Stablecoin reservoir</div>
          <div className="mt-1 font-mono text-xl font-semibold tabular-nums text-[#edf4f7]">
            {formatUsdCompact(flow.stablecoin_reservoir?.energy_usd)}
          </div>
          <div className="mt-1 text-[11px] text-[#8ea6b5]">
            {flow.stablecoin_reservoir?.pair_count ?? 0} peg pairs · {pct(flow.stablecoin_reservoir?.share_of_total)} of energy (excluded from direction)
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Category energy table */}
        <div className="overflow-x-auto xl:col-span-8">
          <table className="w-full min-w-[720px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#1a2f40] text-[#8ea6b5]">
                <th className="py-2 pr-3 font-medium">Category</th>
                <th className="py-2 pr-3 text-right font-medium">Pairs</th>
                <th className="py-2 pr-3 text-right font-medium">Energy</th>
                <th className="py-2 pr-3 text-right font-medium">Share</th>
                <th className="py-2 pr-3 text-right font-medium">Δ share</th>
                <th className="py-2 pr-3 font-medium">Pressure</th>
                <th className="py-2 pr-3 text-right font-medium">Avg 24h</th>
                <th className="py-2 text-right font-medium">Kinetic</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#132433]">
              {bucketRows.map(([bucket, b]) => {
                const p = Number(b.pressure ?? 0);
                const width = Math.min(50, Math.abs(p) * 50);
                return (
                  <tr key={bucket}>
                    <td className="py-2 pr-3">
                      <div className="font-semibold text-[#edf4f7]">{labelBucket(bucket)}</div>
                      <div className="font-mono text-[10px]" style={{ color: pressureColor(p) }}>
                        {b.flow_state}
                      </div>
                    </td>
                    <td className="py-2 pr-3 text-right font-mono tabular-nums text-[#cfe0ea]">{b.count}</td>
                    <td className="py-2 pr-3 text-right font-mono tabular-nums text-[#cfe0ea]">{formatUsdCompact(b.energy_usd)}</td>
                    <td className="py-2 pr-3 text-right font-mono tabular-nums text-[#cfe0ea]">{pct(b.energy_share)}</td>
                    <td
                      className="py-2 pr-3 text-right font-mono tabular-nums"
                      style={{ color: b.share_delta >= 0 ? '#4fd1b5' : '#f87171' }}
                    >
                      {b.share_delta >= 0 ? '+' : ''}
                      {(Number(b.share_delta ?? 0) * 100).toFixed(2)}pp
                    </td>
                    <td className="py-2 pr-3">
                      <div className="relative h-2 w-28 rounded bg-[#132433]">
                        <div className="absolute left-1/2 top-0 h-2 w-px bg-[#2a4458]" />
                        <div
                          className="absolute top-0 h-2 rounded"
                          style={{
                            width: `${width}%`,
                            left: p >= 0 ? '50%' : `${50 - width}%`,
                            backgroundColor: pressureColor(p),
                          }}
                        />
                      </div>
                      <div className="mt-0.5 font-mono text-[10px] text-[#8ea6b5]">{p.toFixed(3)}</div>
                    </td>
                    <td
                      className="py-2 pr-3 text-right font-mono tabular-nums"
                      style={{ color: b.avg_change_24h_pct >= 0 ? '#4fd1b5' : '#f87171' }}
                    >
                      {signedPct(b.avg_change_24h_pct)}
                    </td>
                    <td className="py-2 text-right font-mono tabular-nums text-[#cfe0ea]">{signedPct(b.kinetic_move_pct, 3)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Rotation, correlation, venues, quotes */}
        <div className="space-y-4 xl:col-span-4">
          <div className="rounded-md border border-[#1a2f40] p-3">
            <div className="text-xs font-semibold text-[#edf4f7]">Rotation &amp; correlation</div>
            <div className="mt-2 grid grid-cols-2 gap-2 text-[11px]">
              <div>
                <div className="text-[#8ea6b5]">Dominant inflow</div>
                <div className="font-semibold text-[#4fd1b5]">{labelBucket(flow.rotation?.dominant_inflow_bucket)}</div>
              </div>
              <div>
                <div className="text-[#8ea6b5]">Dominant outflow</div>
                <div className="font-semibold text-rose-400">{labelBucket(flow.rotation?.dominant_outflow_bucket)}</div>
              </div>
              <div>
                <div className="text-[#8ea6b5]">Rotation intensity</div>
                <div className="font-mono text-[#cfe0ea]">{(Number(flow.rotation?.rotation_intensity ?? 0) * 100).toFixed(3)}pp</div>
              </div>
              <div>
                <div className="text-[#8ea6b5]">Correlation regime</div>
                <div className="font-mono text-[#e5be67]">{corr?.correlation_regime ?? '—'}</div>
              </div>
            </div>
          </div>

          <div className="rounded-md border border-[#1a2f40] p-3">
            <div className="text-xs font-semibold text-[#edf4f7]">Venue energy</div>
            <div className="mt-2 space-y-1.5">
              {venueRows.map(([venue, v]) => (
                <div key={venue} className="text-[11px]">
                  <div className="flex justify-between font-mono text-[#cfe0ea]">
                    <span className="capitalize">{venue}</span>
                    <span>
                      {v.count} · {v.energy_usd > 0 ? formatUsdCompact(v.energy_usd) : 'price-only'} ·{' '}
                      <span style={{ color: pressureColor(v.pressure) }}>{Number(v.pressure).toFixed(2)}</span>
                    </span>
                  </div>
                  <div className="mt-0.5 h-1.5 rounded bg-[#132433]">
                    <div className="h-1.5 rounded bg-[#4fd1b5]" style={{ width: `${Math.min(100, v.energy_share * 100)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-md border border-[#1a2f40] p-3">
            <div className="text-xs font-semibold text-[#edf4f7]">Quote liquidity</div>
            <div className="mt-2 space-y-1">
              {quoteRows.map(([quote, q]) => (
                <div key={quote} className="flex items-center gap-2 text-[11px]">
                  <span className="w-12 font-mono text-[#cfe0ea]">{quote}</span>
                  <div className="h-1.5 flex-1 rounded bg-[#132433]">
                    <div className="h-1.5 rounded bg-[#e5be67]" style={{ width: `${Math.min(100, q.share * 100)}%` }} />
                  </div>
                  <span className="w-12 text-right font-mono text-[#8ea6b5]">{pct(q.share)}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Top energy carriers */}
        <div className="rounded-md border border-[#1a2f40] p-3 xl:col-span-6">
          <div className="text-xs font-semibold text-[#edf4f7]">Top energy carriers (instrument totals)</div>
          <div className="mt-2 divide-y divide-[#132433]">
            {(flow.top_energy_carriers ?? []).map((c) => (
              <div key={`${c.venue}:${c.pair}`} className="flex items-center justify-between py-1.5 text-[11px]">
                <div>
                  <span className="font-semibold text-[#edf4f7]">{c.pair}</span>{' '}
                  <span className="font-mono text-[#8ea6b5]">
                    {c.venue} · {labelBucket(c.bucket)}
                  </span>
                </div>
                <div className="font-mono tabular-nums">
                  <span className="text-[#cfe0ea]">{formatUsdCompact(c.energy_usd)}</span>{' '}
                  <span style={{ color: c.change_24h_pct >= 0 ? '#4fd1b5' : '#f87171' }}>{signedPct(c.change_24h_pct)}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Unified probability backtest */}
        <div className="rounded-md border border-[#1a2f40] p-3 xl:col-span-6">
          <div className="flex items-center justify-between">
            <div className="text-xs font-semibold text-[#edf4f7]">Unified probability backtest</div>
            <span className="font-mono text-[10px] text-[#8ea6b5]">
              {backtest?.truth_status ?? 'not started'} · {Math.round(Number(backtest?.horizon_sec ?? 900) / 60)}m horizon
            </span>
          </div>
          {graded === 0 ? (
            <p className="mt-2 text-[11px] text-[#8ea6b5]">
              Warming up: {backtest?.pending_count ?? 0} forecasts are waiting to mature. Each one is scored against the real price
              once its horizon passes.
            </p>
          ) : (
            <>
              <div className="mt-2 grid grid-cols-4 gap-2 text-[11px]">
                <div>
                  <div className="text-[#8ea6b5]">Graded</div>
                  <div className="font-mono text-[#edf4f7]">{graded}</div>
                </div>
                <div>
                  <div className="text-[#8ea6b5]">Net-of-cost hit</div>
                  <div className="font-mono text-[#4fd1b5]">{pct(backtest?.hit_rate)}</div>
                </div>
                <div>
                  <div className="text-[#8ea6b5]">Direction hit</div>
                  <div className="font-mono text-[#cfe0ea]">{pct(backtest?.direction_hit_rate)}</div>
                </div>
                <div>
                  <div className="text-[#8ea6b5]">Brier</div>
                  <div className="font-mono text-[#e5be67]">{Number(backtest?.brier_score ?? 0).toFixed(3)}</div>
                </div>
              </div>
              <div className="mt-2 space-y-1">
                {Object.entries(backtest?.per_bucket ?? {}).map(([bucket, g]) => (
                  <div key={bucket} className="flex items-center gap-2 text-[11px]">
                    <span className="w-28 truncate text-[#cfe0ea]">{labelBucket(bucket)}</span>
                    <div className="h-1.5 flex-1 rounded bg-[#132433]">
                      <div className="h-1.5 rounded bg-[#4fd1b5]" style={{ width: `${Math.min(100, g.smoothed_score * 100)}%` }} />
                    </div>
                    <span className="w-20 text-right font-mono text-[#8ea6b5]">
                      {g.smoothed_score.toFixed(2)} · n={g.n}
                    </span>
                  </div>
                ))}
              </div>
            </>
          )}
          <p className="mt-2 text-[10px] text-[#6f8a9c]">
            {backtest?.pending_count ?? 0} pending. Smoothed bucket scores feed back into probability calibration and order sizing.
          </p>
        </div>
      </div>
    </section>
  );
}
