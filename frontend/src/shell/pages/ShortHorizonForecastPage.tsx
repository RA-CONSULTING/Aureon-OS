import { useCallback, useEffect, useState } from "react";
import { Activity, Clock3, ShieldAlert } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  ApiError,
  fetchShortHorizon,
  type ShortHorizonPayload,
} from "@/services/apiClient";
import { LiveDataNotice, PageSkeleton } from "@/shell/Page";
import { truthStatusStyle } from "@/shell/truthStatus";

const percent = (value: number | null | undefined): string =>
  value === null || value === undefined ? "n/a" : `${(value * 100).toFixed(1)}%`;

const clock = (value: number | null | undefined): string =>
  value === null || value === undefined ? "n/a" : new Date(value * 1000).toLocaleTimeString();

const statusTone = (status: string): string => {
  if (status === "matured") return "bg-emerald-500/15 text-emerald-600 border-emerald-500/30";
  if (status === "pending") return "bg-sky-500/15 text-sky-600 border-sky-500/30";
  if (status === "censored") return "bg-amber-500/15 text-amber-600 border-amber-500/30";
  return "bg-muted text-muted-foreground border-border";
};

export default function ShortHorizonForecastPage() {
  const [payload, setPayload] = useState<ShortHorizonPayload | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const next = await fetchShortHorizon();
      setPayload(next);
      setError(null);
    } catch (caught) {
      setPayload((current) => current ?? null);
      setError(
        caught instanceof ApiError
          ? caught.offline
            ? "Gateway offline — no live 20-second snapshot is available."
            : caught.message
          : "Could not read the 20-second snapshot.",
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
    const interval = window.setInterval(() => void load(), 5000);
    return () => window.clearInterval(interval);
  }, [load]);

  if (loading && !payload) return <PageSkeleton />;

  const items = payload?.items ?? [];
  const unavailable = !payload || payload.truth_status === "no_data" || payload.available === false;

  return (
    <div className="space-y-6 p-6">
      <header className="space-y-2">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight">
            <Activity className="h-6 w-6 text-primary" />
            20-Second HNC Forecast
          </h1>
          <Badge variant="outline" className={truthStatusStyle(payload?.truth_status ?? "no_data")}>
            {payload?.truth_status ?? "no_data"}
          </Badge>
          {payload?.fresh ? (
            <Badge variant="outline" className="border-emerald-500/30 bg-emerald-500/15 text-emerald-600">
              fresh
            </Badge>
          ) : null}
        </div>
        <p className="max-w-3xl text-sm text-muted-foreground">
          Multi-venue WebSocket prices drive a causal 20-second direction forecast. Raw HNC probability
          and the chronologically calibrated probability are shown separately. Calibration remains HOLD
          until enough matured, non-overlapping forecasts exist. No order is placed by this surface.
        </p>
      </header>

      <LiveDataNotice />

      {error ? (
        <Card className="border-destructive/40">
          <CardContent className="flex items-center gap-2 p-4 text-sm text-destructive">
            <ShieldAlert className="h-4 w-4" />
            {error}
          </CardContent>
        </Card>
      ) : null}

      {unavailable ? (
        <Card>
          <CardContent className="space-y-2 p-6 text-sm text-muted-foreground">
            <p className="font-medium text-foreground">No live 20-second ledger yet.</p>
            <p>
              Start the monitor with the existing multi-exchange WebSocket feed and point the gateway at
              its snapshot:
            </p>
            <pre className="overflow-x-auto rounded-md border border-border bg-muted/40 p-3 font-mono text-xs">
              python -m aureon.monitors.short_horizon_probability --symbols BTC/USD ETH/USD
            </pre>
            <p>
              Snapshot path: state/short_horizon/latest.json
              {payload?.blocker ? ` (${String(payload.blocker)})` : ""}
            </p>
          </CardContent>
        </Card>
      ) : null}

      {items.length > 0 ? (
        <div className="space-y-4">
          {items.map((item) => {
            const forecast = item.forecast;
            return (
              <Card key={item.symbol}>
                <CardHeader className="pb-3">
                  <CardTitle className="flex flex-wrap items-center justify-between gap-2 text-lg">
                    <span>{item.symbol}</span>
                    <div className="flex items-center gap-2">
                      <Badge variant="outline" className={statusTone(forecast?.status ?? item.status)}>
                        {forecast?.status ?? item.status}
                      </Badge>
                      <Badge variant="outline" className={truthStatusStyle("real_derived")}>
                        real derived
                      </Badge>
                    </div>
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  {forecast ? (
                    <>
                      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                        <div>
                          <div className="text-xs text-muted-foreground">Direction</div>
                          <div className="font-mono text-lg font-semibold">{forecast.direction}</div>
                        </div>
                        <div>
                          <div className="text-xs text-muted-foreground">Calibrated P(up)</div>
                          <div className="font-mono text-lg font-semibold">
                            {percent(forecast.calibrated_probability_up)}
                          </div>
                        </div>
                        <div>
                          <div className="text-xs text-muted-foreground">Raw HNC P(up)</div>
                          <div className="font-mono text-lg font-semibold">
                            {percent(forecast.raw_probability_up)}
                          </div>
                        </div>
                        <div>
                          <div className="text-xs text-muted-foreground">Sources</div>
                          <div className="font-mono text-lg font-semibold">
                            {forecast.source_count} · {(forecast.sources ?? []).join(", ") || "n/a"}
                          </div>
                        </div>
                      </div>

                      <div className="grid gap-3 text-xs text-muted-foreground sm:grid-cols-2 lg:grid-cols-4">
                        <span className="flex items-center gap-1">
                          <Clock3 className="h-3 w-3" />
                          Issued {clock(forecast.issued_at)}
                        </span>
                        <span>Target {clock(forecast.target_at)}</span>
                        <span>Expected {forecast.expected_price?.toFixed(2) ?? "n/a"}</span>
                        <span>Baseline {forecast.baseline_price.toFixed(2)}</span>
                      </div>

                      <div className="rounded-md border border-border/60 bg-muted/20 p-3 text-xs">
                        <div className="flex flex-wrap gap-x-5 gap-y-1">
                          <span>
                            Calibration: <strong>{forecast.calibration_status}</strong>
                          </span>
                          <span>
                            Matured samples: <strong>{item.calibration.sample_count}</strong>
                          </span>
                          <span>
                            Calibrator status: <strong>{item.calibration.status}</strong>
                          </span>
                        </div>
                        {forecast.status === "matured" ? (
                          <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1">
                            <span>
                              Outcome: <strong>{forecast.outcome_direction}</strong> at {clock(forecast.outcome_at)}
                            </span>
                            <span>
                              Return: <strong>{forecast.outcome_return_bps?.toFixed(2) ?? "n/a"} bps</strong>
                            </span>
                            <span>
                              Direction correct: <strong>{String(forecast.direction_correct)}</strong>
                            </span>
                          </div>
                        ) : null}
                        {forecast.status === "censored" ? (
                          <div className="mt-2 text-amber-600">
                            Censored: {forecast.censored_reason ?? "maturity window missed"}
                          </div>
                        ) : null}
                      </div>
                    </>
                  ) : (
                    <p className="text-sm text-muted-foreground">
                      No forecast has been issued for this symbol yet. The monitor needs fresh provider
                      timestamps from at least the configured number of venues.
                    </p>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      ) : null}

      {payload?.counts ? (
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Ledger counters</CardTitle>
          </CardHeader>
          <CardContent className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-3 lg:grid-cols-6">
            {Object.entries(payload.counts).map(([key, value]) => (
              <div key={key} className="rounded-md border border-border/60 p-2">
                <div className="text-muted-foreground">{key}</div>
                <div className="font-mono font-semibold">{value}</div>
              </div>
            ))}
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
