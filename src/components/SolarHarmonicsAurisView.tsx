import { useMemo, useState } from 'react';
import {
  Award,
  Brain,
  CheckCircle2,
  Cpu,
  Orbit,
  Radio,
  RefreshCw,
  Satellite,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Sun,
  Waves,
} from 'lucide-react';
import { COMPANY_METADATA } from '../companyMetadata';
import type { FrontierFullCoveragePayload } from '../hooks/useFrontierFullCoverage';
import type { OrganismSnapshot } from '../types';

interface SolarHarmonicsAurisViewProps {
  snapshot: OrganismSnapshot;
  coverage: FrontierFullCoveragePayload | null;
  onRefreshCoverage: () => Promise<void>;
}

function fmt(v: number | null | undefined, digits = 2, suffix = ''): string {
  if (typeof v !== 'number' || !Number.isFinite(v)) return '—';
  return `${v.toFixed(digits)}${suffix}`;
}

function fmtSigned(v: number | null | undefined, digits = 2, suffix = ''): string {
  if (typeof v !== 'number' || !Number.isFinite(v)) return '—';
  return `${v >= 0 ? '+' : ''}${v.toFixed(digits)}${suffix}`;
}

function shortHash(h: string | null | undefined): string {
  if (!h) return '—';
  return h.length > 14 ? `${h.slice(0, 8)}…${h.slice(-6)}` : h;
}

function prettyName(raw: string): string {
  return raw.replace(/_/g, ' ');
}

const BODY_COLORS: Record<string, string> = {
  Sun: '#f6c85f',
  Mercury: '#a7b8c6',
  Venus: '#f2c179',
  Earth: '#4fd1b5',
  Moon: '#cbd5e1',
  Mars: '#f87171',
  Jupiter: '#e5be67',
  Juno: '#fde68a',
  Saturn: '#eab308',
  Uranus: '#67e8f9',
  Neptune: '#60a5fa',
  Pluto: '#c084fc',
  New_Horizons: '#f472b6',
  Voyager_1: '#34d399',
  Voyager_2: '#38bdf8',
};

const ORBIT_ORDER = [
  'Mercury',
  'Venus',
  'Earth',
  'Mars',
  'Jupiter',
  'Saturn',
  'Uranus',
  'Neptune',
  'Pluto',
  'New_Horizons',
  'Voyager_2',
  'Voyager_1',
];

const TIER_LABELS: Record<string, { title: string; accent: string }> = {
  cosmic_heliospheric: { title: 'Tier 1 · Cosmic & Heliospheric', accent: 'text-[#e5be67]' },
  strategic_world_pillars: { title: 'Tier 2 · Strategic World Pillars', accent: 'text-[#4fd1b5]' },
  queen_neural_stack: { title: 'Tier 3 · Queen Neural Stack', accent: 'text-sky-300' },
  inward_soul_prism: { title: 'Tier 4 · Inward Soul & Metacognition', accent: 'text-violet-300' },
};

export function SolarHarmonicsAurisView({
  snapshot,
  coverage,
  onRefreshCoverage,
}: SolarHarmonicsAurisViewProps) {
  const [selectedBody, setSelectedBody] = useState<string>('Jupiter');
  const [refreshing, setRefreshing] = useState(false);

  const solar = coverage?.research_solar_telemetry ?? null;
  const outer = coverage?.outer_solar_system_observatory ?? null;
  const harmonic = coverage?.solar_system_harmonic_synthesis ?? null;
  const auris = coverage?.dr_auris_7b_state ?? null;
  const tandem = coverage?.tandem_cognitive_nexus ?? null;
  const kpParity = coverage?.unified_kp_parity ?? null;
  const metaCal = coverage?.metacognition_calibration ?? null;

  async function handleRefresh() {
    setRefreshing(true);
    try {
      await onRefreshCoverage();
    } finally {
      setRefreshing(false);
    }
  }

  // Heliocentric Orrery coordinates (log-scaled AU so inner planets + outer giants + Voyagers are all readable)
  const orreryPoints = useMemo(() => {
    const bodies = outer?.bodies ?? {};
    const cx = 230;
    const cy = 230;
    const maxR = 200;
    const maxLog = Math.log10(1 + 190); // Voyager 1 ~172.7 AU
    const corridorSet = new Set(
      (harmonic?.pefc_layer1_phi_substrate?.phi_squared_bridge?.bodies_in_sagittarius_corridor_30deg ?? []).map(
        (b) => b.body
      )
    );

    const mapRadius = (au: number) => {
      if (au <= 0) return 0;
      return 22 + (Math.log10(1 + au * 2.1) / maxLog) * (maxR - 22);
    };

    return Object.entries(bodies).map(([name, b]) => {
      const au = b.r_helio_au ?? 0;
      const lonDeg = b.helio_ecliptic_lon_deg ?? 0;
      const rad = ((lonDeg - 90) * Math.PI) / 180;
      const r = name === 'Sun' ? 0 : name === 'Moon' ? mapRadius(b.r_helio_au ?? 1) + 7 : mapRadius(au);
      const x = cx + r * Math.cos(rad);
      const y = cy + r * Math.sin(rad);
      return {
        name,
        au,
        lonDeg,
        r,
        x,
        y,
        zone: b.zone ?? 'unknown',
        color: BODY_COLORS[name] ?? '#94a3b8',
        inCorridor: corridorSet.has(name),
        data: b,
      };
    });
  }, [outer, harmonic]);

  const activeBodyPoint =
    orreryPoints.find((p) => p.name === selectedBody) ??
    orreryPoints.find((p) => p.name === 'Jupiter') ??
    orreryPoints[0] ??
    null;

  const activeBodyDoppler = activeBodyPoint
    ? harmonic?.pefc_layer1_phi_substrate?.phi_squared_bridge?.body_doppler_h21_map?.[activeBodyPoint.name] ?? null
    : null;

  const throne = auris?.throne_state ?? null;
  const g5Verdict = solar?.hnc_gate_g5?.verdict ?? '—';
  const g5Pass = g5Verdict === 'PASS';
  const throneOpen = Boolean(throne?.gate_open);
  const citedSources = auris?.cited_source_ids ?? [];
  const phiBridge = harmonic?.pefc_layer1_phi_substrate?.phi_squared_bridge ?? null;
  const cosmicOctave = harmonic?.pefc_layer1_phi_substrate?.planetary_cosmic_octave ?? null;
  const pefcDyn = harmonic?.pefc_layer2_coherence_dynamics ?? null;
  const pefcForcing = harmonic?.pefc_layer3_astronomical_forcing ?? null;
  const pefcOut = harmonic?.pefc_layer4_organism_output ?? null;

  return (
    <div className="space-y-6">
      {/* =====================================================================
          1. AUREON ZORZA BRAND GLASS HERO HEADER
         ===================================================================== */}
      <section className="aureon-glass-hero shadow-[0_20px_54px_rgba(0,0,0,0.58)]">
        <img
          src={COMPANY_METADATA.brandAssets.tradingOceanBackdropUrl}
          alt=""
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 h-full w-full object-cover object-center opacity-20 mix-blend-screen"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#040d16]/95 via-[#071826]/82 to-[#05111c]/90"
        />
        <div aria-hidden="true" className="aureon-specular-gold pointer-events-none absolute inset-x-0 top-0 h-px" />

        <div className="relative z-10 p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#24435a]/60 pb-4">
            <div className="flex flex-wrap items-center gap-4">
              <div className="relative flex h-14 w-24 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-[#e5be67]/45 bg-[#050e17]/90 p-1.5 shadow-[0_0_26px_rgba(79,209,181,0.2)] backdrop-blur-md">
                <img
                  src={COMPANY_METADATA.brandAssets.zorzaLogoUrl}
                  alt={COMPANY_METADATA.tradingName}
                  className="h-full w-full object-contain"
                />
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="aureon-glass-pill inline-flex items-center gap-1.5 rounded-full border-[#e5be67]/40 px-2.5 py-0.5 font-mono text-[10px] font-bold tracking-wider text-[#e5be67]">
                    <img src={COMPANY_METADATA.brandAssets.phiSealUrl} alt="" className="h-3.5 w-3.5 rounded-full" />
                    SOLAR OBSERVATORY · HARMONICS · DR. AURIS 7B
                  </span>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
                      throneOpen
                        ? 'border-emerald-400/40 bg-emerald-500/15 text-[#4fd1b5]'
                        : 'border-amber-400/40 bg-amber-500/15 text-amber-300'
                    }`}
                  >
                    THRONE: {throneOpen ? 'GATE OPEN' : 'GATED'} · {throne?.advisory ?? 'SYNCING'}
                  </span>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
                      g5Pass
                        ? 'border-[#4fd1b5]/40 bg-[#4fd1b5]/12 text-[#4fd1b5]'
                        : 'border-rose-400/40 bg-rose-500/15 text-rose-300'
                    }`}
                  >
                    HNC GATE G5: {g5Verdict}
                  </span>
                  <span className="rounded-full border border-sky-400/35 bg-sky-500/12 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-sky-300">
                    {citedSources.length}/5 S1–S5 CITED
                  </span>
                </div>
                <h1 className="mt-1.5 text-xl font-bold tracking-tight text-[#edf4f7] sm:text-2xl">
                  Heliospheric Observatory, PEFCφS Harmonics &amp; Dr. Auris 7B Nexus
                </h1>
                <p className="mt-0.5 text-xs text-[#9cb4c3]">
                  Live dual-authority fractional Kp (NOAA SWPC 1m + GFZ Potsdam), 7-feed RF/ionospheric waveguide, 15 JPL Horizons DE440/441 bodies, PEFCφS φ² H21 synthesis, Dr. Auris Throne ↔ Aureon 7B &amp; 28-organ Tandem Nexus ·{' '}
                  <span className="font-mono text-[#4fd1b5]">orders_placed={solar?.orders_placed ?? 0}</span> ·{' '}
                  <span className="font-mono text-[#e5be67]">generated_values=false</span>
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <div className="aureon-glass-sub flex items-center gap-2 px-3 py-1.5">
                <img
                  src={COMPANY_METADATA.brandAssets.innovateNiBadgeUrl}
                  alt="Innovate NI Silver"
                  className="h-7 w-10 rounded object-cover ring-1 ring-[#4fd1b5]/35"
                />
                <div className="text-[10px]">
                  <div className="flex items-center gap-1 font-semibold text-[#4fd1b5]">
                    <Award className="h-3 w-3 text-[#e5be67]" />
                    Innovate NI Silver
                  </div>
                  <div className="font-mono text-[#8ea6b5]">Cycle #{snapshot.cycle}</div>
                </div>
              </div>
              <button
                type="button"
                disabled={refreshing}
                onClick={() => void handleRefresh()}
                className="aureon-glass-btn inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-medium text-[#edf4f7] disabled:opacity-50"
              >
                <RefreshCw className={`h-3.5 w-3.5 text-[#4fd1b5] ${refreshing ? 'animate-spin' : ''}`} />
                {refreshing ? 'Syncing…' : 'Sync Live Feeds'}
              </button>
            </div>
          </div>

          {/* 6-KPI Glass Ribbon */}
          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            <div className="aureon-glass-sub p-3.5">
              <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-[#8ea6b5]">
                <span>Dual-Authority Kp</span>
                <Sun className="h-3.5 w-3.5 text-[#e5be67]" />
              </div>
              <div className="mt-1.5 flex items-baseline gap-2 font-mono text-xl font-bold tabular-nums text-[#edf4f7]">
                <span>{fmt(kpParity?.canonical_noaa_kp, 2)}</span>
                {kpParity?.canonical_noaa_label && (
                  <span className="rounded bg-[#e5be67]/15 px-1.5 py-0.5 text-[10px] font-semibold text-[#e5be67]">
                    {kpParity.canonical_noaa_label}
                  </span>
                )}
              </div>
              <div className="mt-1 font-mono text-[10px] text-[#93acb9]">
                GFZ {fmt(kpParity?.canonical_gfz_kp, 2)} · Δ {fmt(kpParity?.kp_divergence, 2)} ·{' '}
                {kpParity?.subsystems_reporting ?? 0}/{kpParity?.subsystems_total ?? 8} feeds
              </div>
            </div>

            <div className="aureon-glass-sub p-3.5">
              <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-[#8ea6b5]">
                <span>Ionosphere &amp; RF</span>
                <Radio className="h-3.5 w-3.5 text-[#4fd1b5]" />
              </div>
              <div className="mt-1.5 font-mono text-xl font-bold tabular-nums text-[#4fd1b5]">
                {solar?.feeds_live ?? 0}/{solar?.feeds_total ?? 7}{' '}
                <span className="text-xs font-semibold text-[#edf4f7]">
                  {solar?.goes_xrs_telemetry?.flare_class ?? '—'}
                </span>
              </div>
              <div className="mt-1 font-mono text-[10px] text-[#93acb9]">
                ROTI {fmt(solar?.gnss_roti_telemetry?.roti_tecu_min, 3)} · Skew{' '}
                {fmt(solar?.glotec_hubs_telemetry?.max_hub_delay_skew_ns, 2, 'ns')}
              </div>
            </div>

            <div className="aureon-glass-sub p-3.5">
              <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-[#8ea6b5]">
                <span>Heliosphere DE440</span>
                <Orbit className="h-3.5 w-3.5 text-sky-300" />
              </div>
              <div className="mt-1.5 font-mono text-xl font-bold tabular-nums text-sky-300">
                {outer?.bodies_tracked ?? 0}/{outer?.bodies_total ?? 15}{' '}
                <span className="text-xs font-semibold text-[#edf4f7]">
                  Γ {fmt(outer?.heliospheric_organism_coherence, 3)}
                </span>
              </div>
              <div className="mt-1 font-mono text-[10px] text-[#93acb9]">
                Sun–SSB {fmt(outer?.barycenter_dynamics?.sun_ssb_offset_solar_radii, 3, ' R☉')} · L_out{' '}
                {fmt(outer?.barycenter_dynamics?.outer_planets_angular_momentum_share_pct, 2, '%')}
              </div>
            </div>

            <div className="aureon-glass-sub p-3.5">
              <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-[#8ea6b5]">
                <span>PEFCφS Harmonics</span>
                <Sparkles className="h-3.5 w-3.5 text-[#e5be67]" />
              </div>
              <div className="mt-1.5 font-mono text-xl font-bold tabular-nums text-[#e5be67]">
                ψ {fmt(pefcDyn?.psi_t, 3)}
              </div>
              <div className="mt-1 font-mono text-[10px] text-[#93acb9]">
                P(t) {fmt(pefcDyn?.purity_P_t, 2)} · Γ {fmt(harmonic?.planetary_harmonic_organism_coherence, 3)} ·{' '}
                {pefcForcing?.dark_comets_on_sentry_count ?? 0} Sentry
              </div>
            </div>

            <div className="aureon-glass-sub p-3.5">
              <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-[#8ea6b5]">
                <span>Dr. Auris 7B Throne</span>
                <Brain className="h-3.5 w-3.5 text-[#4fd1b5]" />
              </div>
              <div className="mt-1.5 font-mono text-xl font-bold tabular-nums text-[#4fd1b5]">
                Γ {fmt(throne?.coherence_gamma ?? auris?.auris_7b_coherence, 3)}
              </div>
              <div className="mt-1 font-mono text-[10px] text-[#93acb9]">
                Schumann {fmt(throne?.schumann_hz, 3, 'Hz')} · Blessing {fmt(throne?.earth_blessing, 3)}
              </div>
            </div>

            <div className="aureon-glass-sub p-3.5">
              <div className="flex items-center justify-between text-[10px] font-semibold uppercase tracking-wider text-[#8ea6b5]">
                <span>Tandem Nexus</span>
                <Cpu className="h-3.5 w-3.5 text-violet-300" />
              </div>
              <div className="mt-1.5 font-mono text-xl font-bold tabular-nums text-violet-300">
                {tandem?.active_organs_count ?? 0}/{tandem?.total_organs_evaluated ?? 28}
              </div>
              <div className="mt-1 font-mono text-[10px] text-[#93acb9]">
                Kuramoto R {fmt(tandem?.kuramoto_r, 3)} · {tandem?.field_producers?.live_count ?? 0}/
                {tandem?.field_producers?.intended_count ?? 18} HNC
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* =====================================================================
          2. INTERACTIVE HELIOCENTRIC SOLAR SYSTEM ORRERY & BODY INSPECTOR
         ===================================================================== */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* SVG Heliocentric Orrery */}
        <div className="aureon-glass-card overflow-hidden p-5 xl:col-span-7">
          <div aria-hidden="true" className="aureon-specular-mint pointer-events-none absolute inset-x-0 top-0 h-px" />
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#24435a]/50 pb-3">
            <div>
              <div className="flex items-center gap-2 font-mono text-[11px] text-[#4fd1b5]">
                <Orbit className="h-4 w-4" />
                <span>JPL HORIZONS DE440/441 · LOG-SCALED HELIOCENTRIC ECLIPTIC ORRERY</span>
              </div>
              <h2 className="mt-0.5 text-sm font-semibold text-[#edf4f7]">
                Full Solar System &amp; Interstellar Probes ({outer?.bodies_tracked ?? 0} Live Ephemerides)
              </h2>
            </div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-[10px]">
              <span className="aureon-glass-pill rounded-full px-2.5 py-0.5 text-[#e5be67]">
                Sun–SSB {fmt(outer?.barycenter_dynamics?.sun_ssb_offset_solar_radii, 3, ' R☉')} (
                {outer?.barycenter_dynamics?.sun_outside_barycenter ? 'Outside Sun' : 'Inside Sun'})
              </span>
              <span className="aureon-glass-pill rounded-full px-2.5 py-0.5 text-pink-300">
                Sagittarius Corridor:{' '}
                {(phiBridge?.bodies_in_sagittarius_corridor_30deg ?? []).map((b) => prettyName(b.body)).join(', ') || '—'}
              </span>
            </div>
          </div>

          <div className="mt-4 grid grid-cols-1 items-center gap-4 md:grid-cols-12">
            <div className="flex justify-center md:col-span-8">
              <svg
                viewBox="0 0 460 460"
                className="h-[340px] w-full max-w-[380px] select-none sm:h-[380px]"
                role="img"
                aria-label="Live Heliocentric Solar System Orrery"
              >
                <defs>
                  <radialGradient id="orreryBgGlow" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" stopColor="rgba(229,190,103,0.18)" />
                    <stop offset="45%" stopColor="rgba(79,209,181,0.06)" />
                    <stop offset="100%" stopColor="rgba(4,12,20,0)" />
                  </radialGradient>
                  <radialGradient id="sunCore" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" stopColor="#fff7d6" />
                    <stop offset="55%" stopColor="#f5c353" />
                    <stop offset="100%" stopColor="#d97706" />
                  </radialGradient>
                </defs>

                <circle cx={230} cy={230} r={212} fill="url(#orreryBgGlow)" />

                {/* Ecliptic crosshair axes */}
                <line x1={230} y1={18} x2={230} y2={442} stroke="rgba(148,163,184,0.12)" strokeDasharray="3 4" />
                <line x1={18} y1={230} x2={442} y2={230} stroke="rgba(148,163,184,0.12)" strokeDasharray="3 4" />
                <text x={230} y={14} textAnchor="middle" fill="#6f8a9c" fontSize="9" fontFamily="JetBrains Mono">
                  0° Aries
                </text>
                <text x={446} y={233} textAnchor="end" fill="#6f8a9c" fontSize="9" fontFamily="JetBrains Mono">
                  90°
                </text>
                <text x={230} y={454} textAnchor="middle" fill="#6f8a9c" fontSize="9" fontFamily="JetBrains Mono">
                  180°
                </text>
                <text x={14} y={233} textAnchor="start" fill="#6f8a9c" fontSize="9" fontFamily="JetBrains Mono">
                  270°
                </text>

                {/* Sagittarius / Wow! 30° Corridor Wedge (~270-305° ecliptic) */}
                <path
                  d="M230,230 L34,195 A202,202 0 0,1 135,52 Z"
                  fill="rgba(244,114,182,0.07)"
                  stroke="rgba(244,114,182,0.28)"
                  strokeWidth="1"
                  strokeDasharray="4 4"
                />
                <text x={60} y={96} fill="#f472b6" fontSize="8.5" fontFamily="JetBrains Mono">
                  Sagittarius / Wow! 30°
                </text>

                {/* Log-scaled orbital rings */}
                {ORBIT_ORDER.map((name) => {
                  const pt = orreryPoints.find((p) => p.name === name);
                  if (!pt || pt.r <= 0) return null;
                  const isOuter = pt.zone.includes('outer') || pt.zone.includes('kuiper') || pt.zone.includes('interstellar');
                  return (
                    <circle
                      key={`ring-${name}`}
                      cx={230}
                      cy={230}
                      r={pt.r}
                      fill="none"
                      stroke={pt.name === selectedBody ? 'rgba(229,190,103,0.45)' : isOuter ? 'rgba(79,209,181,0.16)' : 'rgba(148,163,184,0.16)'}
                      strokeWidth={pt.name === selectedBody ? 1.4 : 0.8}
                      strokeDasharray={pt.zone.includes('probe') ? '2 4' : undefined}
                    />
                  );
                })}

                {/* Active Synodic Aspect Chords */}
                {(outer?.synodic_harmonics?.active_outer_aspects ?? []).map((asp) => {
                  const [aName, bName] = asp.pair.split('-');
                  const a = orreryPoints.find((p) => p.name === aName);
                  const b = orreryPoints.find((p) => p.name === bName);
                  if (!a || !b) return null;
                  return (
                    <line
                      key={`asp-${asp.pair}`}
                      x1={a.x}
                      y1={a.y}
                      x2={b.x}
                      y2={b.y}
                      stroke="rgba(229,190,103,0.34)"
                      strokeWidth="1.2"
                      strokeDasharray="3 3"
                    />
                  );
                })}

                {/* Sun Core */}
                <circle
                  cx={230}
                  cy={230}
                  r={10}
                  fill="url(#sunCore)"
                  className="cursor-pointer"
                  onClick={() => setSelectedBody('Sun')}
                />

                {/* Tracked Bodies */}
                {orreryPoints
                  .filter((p) => p.name !== 'Sun')
                  .map((pt) => {
                    const isSel = pt.name === selectedBody;
                    const radius =
                      pt.name === 'Jupiter' || pt.name === 'Saturn'
                        ? 6.2
                        : pt.zone.includes('probe')
                          ? 4.2
                          : pt.name === 'Moon'
                            ? 2.8
                            : 4.8;
                    return (
                      <g
                        key={pt.name}
                        className="cursor-pointer"
                        onClick={() => setSelectedBody(pt.name)}
                      >
                        {isSel && (
                          <circle
                            cx={pt.x}
                            cy={pt.y}
                            r={radius + 6}
                            fill="none"
                            stroke="#e5be67"
                            strokeWidth="1.4"
                            strokeDasharray="3 2"
                          />
                        )}
                        {pt.inCorridor && (
                          <circle
                            cx={pt.x}
                            cy={pt.y}
                            r={radius + 3.5}
                            fill="none"
                            stroke="#f472b6"
                            strokeWidth="1"
                          />
                        )}
                        <circle
                          cx={pt.x}
                          cy={pt.y}
                          r={radius}
                          fill={pt.color}
                          stroke="#040d16"
                          strokeWidth="1.2"
                        />
                        {pt.name !== 'Moon' && pt.name !== 'Juno' && (
                          <text
                            x={pt.x + radius + 4}
                            y={pt.y + 3}
                            fill={isSel ? '#e5be67' : '#cbd5e1'}
                            fontSize={isSel ? '9.5' : '8.5'}
                            fontFamily="JetBrains Mono"
                            fontWeight={isSel ? '700' : '500'}
                          >
                            {prettyName(pt.name)}
                          </text>
                        )}
                      </g>
                    );
                  })}
              </svg>
            </div>

            {/* Quick Body Selector Pills */}
            <div className="space-y-1.5 md:col-span-4">
              <div className="font-mono text-[10px] uppercase tracking-wider text-[#8ea6b5]">
                Select Tracked Body
              </div>
              <div className="grid max-h-[330px] grid-cols-2 gap-1.5 overflow-y-auto pr-1 md:grid-cols-1">
                {orreryPoints
                  .slice()
                  .sort((a, b) => a.au - b.au)
                  .map((pt) => {
                    const active = pt.name === selectedBody;
                    return (
                      <button
                        key={pt.name}
                        type="button"
                        onClick={() => setSelectedBody(pt.name)}
                        className={`flex items-center justify-between rounded-lg border px-2.5 py-1.5 text-left font-mono text-[11px] transition ${
                          active
                            ? 'border-[#e5be67]/60 bg-[#e5be67]/12 text-[#edf4f7]'
                            : 'border-[#223d52]/60 bg-[#061420]/60 text-[#93acb9] hover:border-[#4fd1b5]/40 hover:text-[#edf4f7]'
                        }`}
                      >
                        <span className="flex items-center gap-2 truncate">
                          <span className="h-2 w-2 shrink-0 rounded-full" style={{ backgroundColor: pt.color }} />
                          <span className="truncate">{prettyName(pt.name)}</span>
                        </span>
                        <span className="tabular-nums text-[10px] text-[#6f8a9c]">
                          {pt.au === 0 ? '0 AU' : `${pt.au.toFixed(pt.au >= 10 ? 1 : 2)} AU`}
                        </span>
                      </button>
                    );
                  })}
              </div>
            </div>
          </div>
        </div>

        {/* Selected Body Ephemeris + DSN + Active Outer Aspects */}
        <div className="space-y-4 xl:col-span-5">
          <div className="aureon-glass-card aureon-glass-card-gold p-5">
            <div className="flex items-center justify-between border-b border-[#24435a]/50 pb-3">
              <div>
                <div className="font-mono text-[10px] uppercase tracking-wider text-[#e5be67]">
                  Live Ephemeris Inspector · NAIF {activeBodyPoint?.data.naif_id ?? '—'}
                </div>
                <h3 className="mt-0.5 text-base font-bold text-[#edf4f7]">
                  {activeBodyPoint ? prettyName(activeBodyPoint.name) : '—'}{' '}
                  <span className="font-mono text-xs font-normal text-[#8ea6b5]">
                    ({activeBodyPoint?.zone.replace(/_/g, ' ') ?? '—'})
                  </span>
                </h3>
              </div>
              {activeBodyPoint?.inCorridor && (
                <span className="rounded-full border border-pink-400/40 bg-pink-500/15 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-pink-300">
                  IN WOW! 30° CORRIDOR
                </span>
              )}
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2.5 font-mono text-xs sm:grid-cols-3">
              <div className="aureon-glass-sub p-2.5">
                <div className="text-[10px] text-[#8ea6b5]">Heliocentric r</div>
                <div className="mt-0.5 font-semibold tabular-nums text-[#edf4f7]">
                  {fmt(activeBodyPoint?.data.r_helio_au, 3, ' AU')}
                </div>
              </div>
              <div className="aureon-glass-sub p-2.5">
                <div className="text-[10px] text-[#8ea6b5]">Ecliptic Lon</div>
                <div className="mt-0.5 font-semibold tabular-nums text-[#e5be67]">
                  {fmt(activeBodyPoint?.data.helio_ecliptic_lon_deg, 2, '°')}
                </div>
              </div>
              <div className="aureon-glass-sub p-2.5">
                <div className="text-[10px] text-[#8ea6b5]">Helio Speed</div>
                <div className="mt-0.5 font-semibold tabular-nums text-[#4fd1b5]">
                  {fmt(activeBodyPoint?.data.v_helio_km_s, 2, ' km/s')}
                </div>
              </div>
              <div className="aureon-glass-sub p-2.5">
                <div className="text-[10px] text-[#8ea6b5]">One-Way Light</div>
                <div className="mt-0.5 font-semibold tabular-nums text-[#edf4f7]">
                  {activeBodyPoint?.data.one_way_light_min != null
                    ? `${activeBodyPoint.data.one_way_light_min.toFixed(1)} min`
                    : '—'}
                </div>
              </div>
              <div className="aureon-glass-sub p-2.5">
                <div className="text-[10px] text-[#8ea6b5]">H21 Doppler Δf</div>
                <div className="mt-0.5 font-semibold tabular-nums text-sky-300">
                  {fmtSigned(activeBodyDoppler?.doppler_shift_khz, 2, ' kHz')}
                </div>
              </div>
              <div className="aureon-glass-sub p-2.5">
                <div className="text-[10px] text-[#8ea6b5]">Sep from Wow!</div>
                <div className="mt-0.5 font-semibold tabular-nums text-pink-300">
                  {fmt(activeBodyDoppler?.sep_from_wow_deg, 2, '°')}
                </div>
              </div>
            </div>

            {/* Active Synodic Aspects & Jupiter Radio Window */}
            <div className="mt-4 space-y-2 border-t border-[#24435a]/50 pt-3">
              <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-[#8ea6b5]">
                <span>Active Outer Synodic Aspects</span>
                <span className="text-[#4fd1b5]">
                  R_outer {fmt(outer?.synodic_harmonics?.outer_giants_kuramoto_R, 3)}
                </span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {(outer?.synodic_harmonics?.active_outer_aspects ?? []).map((a) => (
                  <span
                    key={a.pair}
                    className="aureon-glass-pill rounded-full px-2.5 py-1 font-mono text-[10px] text-[#e5be67]"
                  >
                    {a.pair}: {a.aspect} ({a.separation_deg.toFixed(1)}°, orb {a.orb_deg.toFixed(2)}°)
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* NASA DSN Active Links & Small Bodies */}
          <div className="aureon-glass-card p-5">
            <div className="flex items-center justify-between border-b border-[#24435a]/50 pb-2.5">
              <div className="flex items-center gap-2 font-mono text-[11px] text-[#4fd1b5]">
                <Satellite className="h-4 w-4" />
                <span>NASA DSN DEEP SPACE LINKS &amp; NEO / JUPITER RADIO</span>
              </div>
              <span className="font-mono text-[10px] text-[#8ea6b5]">
                {outer?.dsn_telemetry?.active_links_count ?? 0} links ·{' '}
                {outer?.dsn_telemetry?.outer_spacecraft_links_count ?? 0} deep
              </span>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2.5 font-mono text-[11px]">
              <div className="aureon-glass-sub p-2.5">
                <div className="text-[10px] text-[#8ea6b5]">Jupiter Radio Window</div>
                <div className="mt-0.5 font-semibold text-[#e5be67]">
                  Elong {fmt(outer?.jupiter_radio_window?.solar_elongation_deg, 1, '°')} · Fav{' '}
                  {fmt(outer?.jupiter_radio_window?.opposition_radio_favorability, 3)}
                </div>
                <div className="text-[10px] text-[#6f8a9c]">
                  SW lag {fmt(outer?.jupiter_radio_window?.solar_wind_lag_days, 1, 'd')} · Δ{' '}
                  {fmt(outer?.jupiter_radio_window?.delta_earth_au, 2, ' AU')}
                </div>
              </div>
              <div className="aureon-glass-sub p-2.5">
                <div className="text-[10px] text-[#8ea6b5]">Closest NEO (60d CAD)</div>
                <div className="mt-0.5 font-semibold text-[#edf4f7]">
                  {outer?.small_bodies?.closest_approach?.designation ?? '—'} ·{' '}
                  {fmt(outer?.small_bodies?.closest_approach?.dist_lunar, 2, ' LD')}
                </div>
                <div className="text-[10px] text-[#6f8a9c]">
                  {outer?.small_bodies?.close_approaches_60d_count ?? 0} approaches ·{' '}
                  {outer?.small_bodies?.recent_fireballs_count ?? 0} fireballs
                </div>
              </div>
            </div>

            <div className="mt-3 flex flex-wrap gap-1.5">
              {(outer?.dsn_telemetry?.active_links ?? []).slice(0, 8).map((l, idx) => (
                <span
                  key={`${l.dish}-${l.spacecraft}-${idx}`}
                  className={`rounded-md border px-2 py-0.5 font-mono text-[10px] ${
                    l.is_outer_or_deep_space
                      ? 'border-[#e5be67]/40 bg-[#e5be67]/10 text-[#e5be67]'
                      : 'border-[#24435a]/60 bg-[#061420]/70 text-[#93acb9]'
                  }`}
                >
                  {l.complex.slice(0, 3).toUpperCase()} {l.dish} → {l.spacecraft}
                </span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* =====================================================================
          3. UNIFIED FRACTIONAL KP PARITY MATRIX & 7-FEED IONOSPHERIC WAVEGUIDE
         ===================================================================== */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Cross-Organism Fractional Kp Parity Audit */}
        <div className="aureon-glass-card p-5 xl:col-span-6">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#24435a]/50 pb-3">
            <div>
              <div className="font-mono text-[11px] text-[#e5be67]">
                UNIFIED FULL-PRECISION FRACTIONAL KP CALIBRATION
              </div>
              <h2 className="mt-0.5 text-sm font-semibold text-[#edf4f7]">
                8-Subsystem Organism Kp Parity Matrix (NOAA SWPC 1m vs GFZ Potsdam)
              </h2>
            </div>
            <span
              className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
                kpParity?.parity_status === 'UNIFIED_CALIBRATED'
                  ? 'border-emerald-400/40 bg-emerald-500/15 text-[#4fd1b5]'
                  : 'border-amber-400/40 bg-amber-500/15 text-amber-300'
              }`}
            >
              {kpParity?.parity_status ?? 'SYNCING'} · Spread {fmt(kpParity?.max_subsystem_spread, 3)}
            </span>
          </div>

          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left font-mono text-[11px]">
              <thead>
                <tr className="border-b border-[#24435a]/60 text-[10px] uppercase text-[#8ea6b5]">
                  <th className="py-2 pr-2">Subsystem</th>
                  <th className="px-2 py-2 text-right">NOAA 1m Kp</th>
                  <th className="px-2 py-2 text-right">GFZ Kp</th>
                  <th className="px-2 py-2">Label</th>
                  <th className="py-2 pl-2 text-right">Obs UTC</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1a3346]/40">
                {(kpParity?.subsystems ?? []).map((row) => (
                  <tr key={row.subsystem}>
                    <td className="py-2 pr-2 font-medium text-[#edf4f7]">{row.subsystem}</td>
                    <td className="px-2 py-2 text-right font-semibold tabular-nums text-[#4fd1b5]">
                      {fmt(row.kp, 2)}
                    </td>
                    <td className="px-2 py-2 text-right tabular-nums text-[#e5be67]">{fmt(row.gfz_kp, 2)}</td>
                    <td className="px-2 py-2 text-[#93acb9]">{row.kp_label ?? '—'}</td>
                    <td className="py-2 pl-2 text-right text-[10px] text-[#6f8a9c]">
                      {row.time_tag ? row.time_tag.slice(11, 19) : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-[#24435a]/50 pt-3 font-mono text-[10px] text-[#8ea6b5]">
            <span>
              Solar Wind: <strong className="text-[#edf4f7]">{fmt(kpParity?.solar_wind_speed_km_s, 1, ' km/s')}</strong> ·{' '}
              {fmt(kpParity?.solar_wind_density_p_cm3, 2, ' p/cm³')}
            </span>
            <span>
              Φ-Clock: <strong className="text-[#e5be67]">{fmt(kpParity?.phi_clock_phase, 4)}</strong> · Lunar{' '}
              {kpParity?.lunar_illumination != null ? `${(kpParity.lunar_illumination * 100).toFixed(1)}%` : '—'}
            </span>
          </div>
        </div>

        {/* 7-Feed Ionospheric, RF & GloTEC 5-Exchange Hub Table */}
        <div className="aureon-glass-card p-5 xl:col-span-6">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#24435a]/50 pb-3">
            <div>
              <div className="font-mono text-[11px] text-[#4fd1b5]">
                7-FEED RESEARCH SOLAR &amp; C/X-BAND WAVEGUIDE
              </div>
              <h2 className="mt-0.5 text-sm font-semibold text-[#edf4f7]">
                GOES-18 · USAF RSTN · GNSS ROTI · SWPC GloTEC 5 Exchange Hubs
              </h2>
            </div>
            <span
              className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
                g5Pass
                  ? 'border-[#4fd1b5]/40 bg-[#4fd1b5]/12 text-[#4fd1b5]'
                  : 'border-rose-400/40 bg-rose-500/15 text-rose-300'
              }`}
            >
              {g5Pass ? <ShieldCheck className="h-3 w-3" /> : <ShieldAlert className="h-3 w-3" />}
              G5 {g5Verdict} · Vol ×{fmt(solar?.trading_execution_guard?.recommended_volatility_buffer_mult, 2)}
            </span>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-2.5 font-mono text-[11px] sm:grid-cols-4">
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">GOES-{solar?.goes_xrs_telemetry?.satellite ?? 18} XRS</div>
              <div className="mt-0.5 font-semibold text-[#e5be67]">
                {solar?.goes_xrs_telemetry?.flare_class ?? '—'}
              </div>
              <div className="text-[10px] text-[#6f8a9c]">
                C {solar?.goes_xrs_telemetry?.c_class_1d_prob_pct ?? '—'}% · M{' '}
                {solar?.goes_xrs_telemetry?.m_class_1d_prob_pct ?? '—'}% · X{' '}
                {solar?.goes_xrs_telemetry?.x_class_1d_prob_pct ?? '—'}%
              </div>
            </div>
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">RSTN C/X-Band</div>
              <div className="mt-0.5 font-semibold text-[#4fd1b5]">
                {fmt(solar?.rstn_radio_telemetry?.cx_interp_8450_sfu, 1, ' SFU')}
              </div>
              <div className="text-[10px] text-[#6f8a9c]">
                5G {fmt(solar?.rstn_radio_telemetry?.c_band_4995_sfu, 0)} · 8.8G{' '}
                {fmt(solar?.rstn_radio_telemetry?.x_band_8800_sfu, 0)} · α{' '}
                {fmt(solar?.rstn_radio_telemetry?.cx_spectral_index, 2)}
              </div>
            </div>
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">GNSS L1/L2 ROTI</div>
              <div className="mt-0.5 font-semibold text-sky-300">
                {fmt(solar?.gnss_roti_telemetry?.roti_tecu_min, 4)}
              </div>
              <div className="text-[10px] text-[#6f8a9c]">
                {solar?.gnss_roti_telemetry?.station_id?.toUpperCase() ?? '—'} ·{' '}
                {solar?.gnss_roti_telemetry?.tracked_gps_arcs ?? '—'} GPS arcs
              </div>
            </div>
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">DONKI / Enlil CME</div>
              <div className="mt-0.5 font-semibold text-[#edf4f7]">
                {solar?.cme_donki_telemetry?.earth_directed_cme_count ?? 0} Earth /{' '}
                {solar?.cme_donki_telemetry?.donki_cme_7d_count ?? 0}
              </div>
              <div className="text-[10px] text-[#6f8a9c]">
                ETA {fmt(solar?.cme_donki_telemetry?.nearest_arrival_eta_hours, 1, 'h')} ·{' '}
                {fmt(solar?.cme_donki_telemetry?.enlil_peak_wind_km_s, 0, ' km/s')}
              </div>
            </div>
          </div>

          {/* SWPC GloTEC 5 Exchange Hubs */}
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left font-mono text-[11px]">
              <thead>
                <tr className="border-b border-[#24435a]/60 text-[10px] uppercase text-[#8ea6b5]">
                  <th className="py-1.5 pr-2">Exchange Hub (GloTEC)</th>
                  <th className="px-2 py-1.5 text-right">TEC (TECU)</th>
                  <th className="px-2 py-1.5 text-right">Anomaly</th>
                  <th className="px-2 py-1.5 text-right">hmF2 (km)</th>
                  <th className="py-1.5 pl-2 text-right">GPS L1 Delay</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1a3346]/40">
                {Object.entries(solar?.glotec_hubs_telemetry?.hubs ?? {}).map(([hub, val]) => (
                  <tr key={hub}>
                    <td className="py-1.5 pr-2 font-medium text-[#edf4f7]">{prettyName(hub)}</td>
                    <td className="px-2 py-1.5 text-right tabular-nums text-[#4fd1b5]">{fmt(val.tec_tecu, 2)}</td>
                    <td
                      className={`px-2 py-1.5 text-right tabular-nums ${
                        (val.anomaly_tecu ?? 0) < -3
                          ? 'text-amber-300'
                          : (val.anomaly_tecu ?? 0) > 3
                            ? 'text-rose-300'
                            : 'text-[#93acb9]'
                      }`}
                    >
                      {fmtSigned(val.anomaly_tecu, 2)}
                    </td>
                    <td className="px-2 py-1.5 text-right tabular-nums text-[#93acb9]">{fmt(val.hmF2_km, 1)}</td>
                    <td className="py-1.5 pl-2 text-right font-semibold tabular-nums text-[#e5be67]">
                      {fmt(val.gps_l1_group_delay_ns, 2, ' ns')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      {/* =====================================================================
          4. PEFCφS 4-LAYER PLANETARY HARMONICS & ASTRONOMICAL FORCING
         ===================================================================== */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="aureon-glass-card p-5 xl:col-span-6">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#24435a]/50 pb-3">
            <div>
              <div className="font-mono text-[11px] text-[#e5be67]">
                PEFCφS LAYER 1 · φ² H21CM BRIDGE &amp; PLANETARY COSMIC OCTAVE
              </div>
              <h2 className="mt-0.5 text-sm font-semibold text-[#edf4f7]">
                Orbital Resonances &amp; 1420.405 MHz Hydrogen Line Coupling
              </h2>
            </div>
            <span className="aureon-glass-pill rounded-full px-2.5 py-0.5 font-mono text-[10px] text-[#4fd1b5]">
              Bridge Δ {fmt(phiBridge?.error_ppb, 2, ' ppb')}
            </span>
          </div>

          <div className="mt-3 grid grid-cols-3 gap-2.5 font-mono text-[11px]">
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">NIST H21cm</div>
              <div className="mt-0.5 font-semibold text-[#edf4f7]">
                {phiBridge?.nist_h21cm_hz ? `${(phiBridge.nist_h21cm_hz / 1e6).toFixed(4)} MHz` : '—'}
              </div>
              <div className="text-[10px] text-[#6f8a9c]">n={phiBridge?.n_bridge_integer ?? '—'} · f₀={fmt(phiBridge?.f_seed_hz, 3)}Hz</div>
            </div>
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">Venus–Earth 13:8</div>
              <div className="mt-0.5 font-semibold text-[#e5be67]">
                {fmt((cosmicOctave?.venus_earth_pentagram_alignment ?? 0) * 100, 2, '%')}
              </div>
              <div className="text-[10px] text-[#6f8a9c]">
                Mean prec {fmt((cosmicOctave?.mean_orbital_resonance_precision ?? 0) * 100, 1, '%')}
              </div>
            </div>
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">Wow! / 3I-ATLAS</div>
              <div className="mt-0.5 font-semibold text-pink-300">
                {fmt(phiBridge?.wow_3i_atlas_sep_deg, 2, '°')}
              </div>
              <div className="text-[10px] text-[#6f8a9c]">
                Δf {fmtSigned(phiBridge?.wow_doppler_offset_khz, 2, ' kHz')}
              </div>
            </div>
          </div>

          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left font-mono text-[11px]">
              <thead>
                <tr className="border-b border-[#24435a]/60 text-[10px] uppercase text-[#8ea6b5]">
                  <th className="py-1.5 pr-2">Pair</th>
                  <th className="px-2 py-1.5">Resonance</th>
                  <th className="px-2 py-1.5 text-right">Observed / Target</th>
                  <th className="py-1.5 pl-2 text-right">Precision</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1a3346]/40">
                {(cosmicOctave?.orbital_resonances ?? []).map((r) => (
                  <tr key={r.pair}>
                    <td className="py-1.5 pr-2 font-semibold text-[#edf4f7]">{r.pair}</td>
                    <td className="px-2 py-1.5 text-[#93acb9]">{r.resonance}</td>
                    <td className="px-2 py-1.5 text-right tabular-nums text-[#e5be67]">
                      {r.observed_period_ratio.toFixed(3)} / {r.target_ratio.toFixed(3)}
                    </td>
                    <td className="py-1.5 pl-2 text-right font-semibold tabular-nums text-[#4fd1b5]">
                      {(r.precision_score * 100).toFixed(1)}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* PEFC Layers 2-4 + Dark Comets Sentry + Zenodo Provenance */}
        <div className="aureon-glass-card p-5 xl:col-span-6">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#24435a]/50 pb-3">
            <div>
              <div className="font-mono text-[11px] text-[#4fd1b5]">
                PEFCφS LAYERS 2–4 · COHERENCE DYNAMICS &amp; SENTRY DARK COMETS
              </div>
              <h2 className="mt-0.5 text-sm font-semibold text-[#edf4f7]">
                ψ(t) State, λ-Subfield Output &amp; Zenodo Research Provenance
              </h2>
            </div>
            <span className="rounded-full border border-violet-400/40 bg-violet-500/15 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-violet-300">
              {pefcOut?.lambda_subfield?.consciousness_level ?? '—'} · Γ {fmt(pefcOut?.lambda_subfield?.coherence_gamma, 3)}
            </span>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-2.5 font-mono text-[11px] sm:grid-cols-4">
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">ψ(t) Coherence</div>
              <div className="mt-0.5 font-semibold text-[#e5be67]">{fmt(pefcDyn?.psi_t, 4)}</div>
              <div className="text-[10px] text-[#6f8a9c]">r(t) {fmt(pefcDyn?.resonance_r_t, 3)}</div>
            </div>
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">Purity P(t)</div>
              <div className="mt-0.5 font-semibold text-[#4fd1b5]">{fmt(pefcDyn?.purity_P_t, 2)}</div>
              <div className="text-[10px] text-[#6f8a9c]">κ(t) {fmt(pefcDyn?.structuring_index_kappa_t, 3)}</div>
            </div>
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">Sentry Scanned</div>
              <div className="mt-0.5 font-semibold text-[#edf4f7]">
                {pefcForcing?.sentry_objects_scanned?.toLocaleString() ?? '—'}
              </div>
              <div className="text-[10px] text-[#6f8a9c]">
                {pefcForcing?.phi_power_2pct_cluster_count ?? 0} φ-clusters / {pefcForcing?.catalog_objects_scored ?? 0}
              </div>
            </div>
            <div className="aureon-glass-sub p-2.5">
              <div className="text-[10px] text-[#8ea6b5]">Λ(t) Subfield</div>
              <div className="mt-0.5 font-semibold text-violet-300">
                {fmt(pefcOut?.lambda_subfield?.lambda_t, 2)}
              </div>
              <div className="text-[10px] text-[#6f8a9c]">
                ψ_L {fmt(pefcOut?.lambda_subfield?.consciousness_psi, 3)}
              </div>
            </div>
          </div>

          {/* Dark Comets on Sentry Watch */}
          <div className="mt-3">
            <div className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-[#8ea6b5]">
              Dark Comets on JPL Sentry Watch ({pefcForcing?.dark_comets_on_sentry_count ?? 0})
            </div>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
              {(pefcForcing?.dark_comets_on_sentry_watch ?? []).slice(0, 6).map((dc) => (
                <div key={dc.designation} className="aureon-glass-sub p-2 font-mono text-[10px]">
                  <div className="font-semibold text-[#edf4f7]">{dc.designation}</div>
                  <div className="text-[#e5be67]">e={fmt(dc.eccentricity, 4)} · {dc.impact_range ?? '—'}</div>
                  <div className="text-[#6f8a9c]">Palermo {fmt(dc.palermo_cum, 2)}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Zenodo / Research Corpus DOIs */}
          <div className="mt-3 border-t border-[#24435a]/50 pt-3">
            <div className="mb-1.5 font-mono text-[10px] uppercase tracking-wider text-[#8ea6b5]">
              Grounded Research Corpus Provenance
            </div>
            <div className="flex flex-wrap gap-1.5">
              {(harmonic?.research_corpus_provenance ?? []).map((doc) => (
                <span
                  key={doc.title}
                  title={doc.role}
                  className="aureon-glass-pill rounded-full px-2.5 py-0.5 font-mono text-[10px] text-[#93acb9]"
                >
                  {doc.title.replace(/ Leckey$/, '')}
                  {doc.doi ? <span className="ml-1 text-[#4fd1b5]">· {doc.doi}</span> : null}
                </span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* =====================================================================
          5. DR. AURIS THRONE <-> AUREON 7B LIVE GROUNDED BRIDGE
         ===================================================================== */}
      <section className="aureon-glass-card aureon-glass-card-gold overflow-hidden p-5 sm:p-6">
        <div aria-hidden="true" className="aureon-specular-gold pointer-events-none absolute inset-x-0 top-0 h-px" />
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#24435a]/55 pb-4">
          <div>
            <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] text-[#e5be67]">
              <Brain className="h-4 w-4 text-[#4fd1b5]" />
              <span>DR. AURIS THRONE ↔ AUREON 7B OWN-MODEL BRIDGE</span>
              <span className="rounded-full border border-[#4fd1b5]/35 bg-[#4fd1b5]/10 px-2 py-0.5 text-[10px] text-[#4fd1b5]">
                {auris?.aureon_7b_checkpoint?.repo_id ?? 'GaryLeckey/aureon-7b'}
              </span>
              <span className="rounded-full border border-[#e5be67]/35 bg-[#e5be67]/10 px-2 py-0.5 text-[10px] text-[#e5be67]">
                borrowed_model_fallback={String(auris?.borrowed_model_fallback ?? false)}
              </span>
            </div>
            <h2 className="mt-1 text-base font-bold text-[#edf4f7]">
              Verified 6.995B Checkpoint Passport, S1–S5 Grounded Citations &amp; 9-Node Auris Colony
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2 font-mono text-[10px]">
            <span className="aureon-glass-pill rounded-full px-2.5 py-1 text-[#edf4f7]">
              Vocab {auris?.aureon_7b_checkpoint?.vocab_size?.toLocaleString() ?? '65,536'}{' '}
              {auris?.aureon_7b_checkpoint?.vocab_verified ? '✓ BPE' : ''}
            </span>
            <span className="aureon-glass-pill rounded-full px-2.5 py-1 text-[#e5be67]">
              Weights {fmt(auris?.aureon_7b_checkpoint?.weight_size_gb, 2, ' GiB')} · SHA{' '}
              {shortHash(auris?.aureon_7b_checkpoint?.weight_sha256)}
            </span>
            <span
              className={`rounded-full border px-2.5 py-1 font-semibold ${
                auris?.endpoint_probe?.reachable
                  ? 'border-emerald-400/40 bg-emerald-500/15 text-[#4fd1b5]'
                  : 'border-amber-400/40 bg-amber-500/12 text-amber-300'
              }`}
            >
              {auris?.inference_status ?? 'standby'} ({auris?.endpoint_probe?.base_url ?? '127.0.0.1:11435/v1'})
            </span>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Col 1: Throne Alignment & S1-S5 Grounded Citations */}
          <div className="space-y-3 lg:col-span-4">
            <div className="aureon-glass-sub p-3.5">
              <div className="flex items-center justify-between font-mono text-[10px] uppercase text-[#8ea6b5]">
                <span>Throne Cosmic Alignment</span>
                <span className={throneOpen ? 'text-[#4fd1b5]' : 'text-amber-300'}>
                  {throne?.advisory ?? '—'} · {throne?.consciousness_level ?? '—'}
                </span>
              </div>
              <div className="mt-2.5 space-y-2">
                {Object.entries(throne?.alignment_details ?? {}).map(([key, val]) => (
                  <div key={key}>
                    <div className="flex items-center justify-between font-mono text-[10px]">
                      <span className="text-[#93acb9]">{prettyName(key)}</span>
                      <span className="tabular-nums text-[#edf4f7]">{(val * 100).toFixed(1)}%</span>
                    </div>
                    <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-[#0d2233]">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-[#4fd1b5] to-[#e5be67]"
                        style={{ width: `${Math.max(4, Math.min(100, val * 100))}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="aureon-glass-sub p-3.5">
              <div className="font-mono text-[10px] uppercase text-[#8ea6b5]">
                Grounded Evidence Sources ({citedSources.length}/5)
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {citedSources.map((src) => (
                  <span
                    key={src}
                    className="inline-flex items-center gap-1 rounded-full border border-[#4fd1b5]/35 bg-[#4fd1b5]/10 px-2.5 py-0.5 font-mono text-[10px] text-[#4fd1b5]"
                  >
                    <CheckCircle2 className="h-3 w-3" />
                    {src}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Col 2: 9-Node Auris Colony & VoiceFilter Votes */}
          <div className="aureon-glass-sub p-4 lg:col-span-5">
            <div className="flex items-center justify-between border-b border-[#24435a]/45 pb-2">
              <div className="font-mono text-[10px] uppercase tracking-wider text-[#e5be67]">
                9-Node Auris Colony · VoiceFilter Consensus:{' '}
                <span className="text-[#4fd1b5]">{auris?.voice_filter?.auris?.consensus ?? '—'}</span>
              </div>
              <span className="font-mono text-[10px] text-[#8ea6b5]">
                Baton: {auris?.colony?.baton_holder ?? '—'}
              </span>
            </div>

            <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-3">
              {(auris?.voice_filter?.auris?.votes ?? []).map((v) => {
                const badgeTone =
                  v.verdict === 'BUY'
                    ? 'border-emerald-400/40 bg-emerald-500/15 text-[#4fd1b5]'
                    : v.verdict === 'STABILISE'
                      ? 'border-sky-400/40 bg-sky-500/15 text-sky-300'
                      : 'border-[#33546d]/60 bg-[#0d2233]/70 text-[#93acb9]';
                return (
                  <div
                    key={v.node}
                    className="rounded-lg border border-[#233f54]/65 bg-[#061420]/70 p-2.5 font-mono text-[10px]"
                  >
                    <div className="flex items-center justify-between gap-1">
                      <span className="font-semibold text-[#edf4f7]">{v.node}</span>
                      <span className={`rounded border px-1.5 py-0.5 text-[9px] font-bold ${badgeTone}`}>
                        {v.verdict}
                      </span>
                    </div>
                    <div className="mt-1 truncate text-[#8ea6b5]" title={v.reasoning}>
                      {v.reasoning}
                    </div>
                    <div className="mt-1 text-[9px] text-[#6f8a9c]">conf {(v.confidence * 100).toFixed(0)}%</div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Col 3: 3-Gear Organism Pipeline & BPE Tokenizer Telemetry */}
          <div className="space-y-3 lg:col-span-3">
            <div className="aureon-glass-sub p-3.5">
              <div className="font-mono text-[10px] uppercase tracking-wider text-[#8ea6b5]">
                3-Gear Organism Pipeline ({auris?.organism_gears?.phase ?? '—'})
              </div>
              <div className="mt-2.5 space-y-2">
                {(auris?.organism_gears?.gears ?? []).map((g) => (
                  <div
                    key={g.name}
                    className="flex items-center justify-between rounded-lg border border-[#233f54]/60 bg-[#061420]/70 px-2.5 py-2 font-mono text-[10px]"
                  >
                    <div>
                      <div className="font-semibold uppercase text-[#edf4f7]">{g.name}</div>
                      <div className="text-[9px] text-[#6f8a9c]">
                        {g.coherence_verdict ?? g.consensus ?? g.blocker ?? 'turned'}
                      </div>
                    </div>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[9px] font-bold ${
                        g.engaged
                          ? 'bg-emerald-500/15 text-[#4fd1b5]'
                          : 'bg-amber-500/15 text-amber-300'
                      }`}
                    >
                      {g.engaged ? 'ENGAGED' : g.turned ? 'TURNED' : 'IDLE'}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="aureon-glass-sub p-3.5 font-mono text-[10px]">
              <div className="uppercase tracking-wider text-[#8ea6b5]">Aureon 7B BPE Token Stream</div>
              <div className="mt-2 space-y-1.5 text-[#93acb9]">
                <div className="flex justify-between">
                  <span>Tokens / Unique</span>
                  <span className="text-[#edf4f7]">
                    {auris?.tokenizer_stream?.token_count ?? '—'} / {auris?.tokenizer_stream?.unique_tokens ?? '—'}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>Entropy (nats)</span>
                  <span className="text-[#4fd1b5]">
                    {fmt(auris?.tokenizer_stream?.empirical_entropy_nats, 3)} /{' '}
                    {fmt(auris?.tokenizer_stream?.uniform_entropy_nats, 2)}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>Host RAM / Model</span>
                  <span className="text-[#e5be67]">
                    {fmt(auris?.endpoint_probe?.host_ram_gb, 2, ' GB')} /{' '}
                    {fmt(auris?.endpoint_probe?.weight_size_gb, 2, ' GB')}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span>Stream SHA-256</span>
                  <span className="text-[#6f8a9c]">{shortHash(auris?.tokenizer_stream?.token_ids_sha256)}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* =====================================================================
          6. UNIFIED TANDEM COGNITIVE NEXUS — 4-TIER 28-ORGAN MATRIX
         ===================================================================== */}
      <section className="aureon-glass-card aureon-glass-card-mint p-5 sm:p-6">
        <div aria-hidden="true" className="aureon-specular-mint pointer-events-none absolute inset-x-0 top-0 h-px" />
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#24435a]/55 pb-4">
          <div>
            <div className="flex items-center gap-2 font-mono text-[11px] text-[#4fd1b5]">
              <Waves className="h-4 w-4" />
              <span>UNIFIED TANDEM COGNITIVE NEXUS · 4 TIERS · 28 ORGANS · 18 HNC PRODUCERS</span>
            </div>
            <h2 className="mt-0.5 text-base font-bold text-[#edf4f7]">
              Synchronized Cross-Tier Organ Coherence &amp; Queen 5-W Metacognition
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-2 font-mono text-[10px]">
            <span className="aureon-glass-pill rounded-full px-2.5 py-1 text-[#4fd1b5]">
              Active {tandem?.active_organs_count ?? 0}/{tandem?.total_organs_evaluated ?? 28}
            </span>
            <span className="aureon-glass-pill rounded-full px-2.5 py-1 text-[#e5be67]">
              Kuramoto R = {fmt(tandem?.kuramoto_r, 4)} · Tandem Γ = {fmt(tandem?.tandem_coherence, 4)}
            </span>
            <span className="aureon-glass-pill rounded-full px-2.5 py-1 text-violet-300">
              Queen 5W Cycle #{metaCal?.queen_metacognition_5w?.cycle ?? '—'} ·{' '}
              {metaCal?.queen_metacognition_5w?.what_action ?? '—'}
            </span>
          </div>
        </div>

        {/* 4-Tier Grid */}
        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
          {Object.entries(tandem?.tiers ?? {}).map(([tierKey, organs]) => {
            const meta = TIER_LABELS[tierKey] ?? { title: prettyName(tierKey), accent: 'text-[#edf4f7]' };
            const tierCoh = tandem?.tier_coherences?.[tierKey];
            return (
              <div key={tierKey} className="aureon-glass-sub p-4">
                <div className="flex items-center justify-between border-b border-[#24435a]/45 pb-2">
                  <span className={`font-mono text-[11px] font-semibold ${meta.accent}`}>{meta.title}</span>
                  <span className="font-mono text-xs font-bold tabular-nums text-[#edf4f7]">
                    {fmt(tierCoh, 3)}
                  </span>
                </div>
                <div className="mt-2.5 space-y-2">
                  {Object.entries(organs).map(([organKey, organVal]) => {
                    const avail = Boolean(organVal?.available);
                    const coh = tandem?.organ_coherences?.[organKey];
                    return (
                      <div key={organKey}>
                        <div className="flex items-center justify-between font-mono text-[10px]">
                          <span className={`truncate ${avail ? 'text-[#dbe9f0]' : 'text-[#5c7688]'}`}>
                            {prettyName(organKey)}
                          </span>
                          <span className={avail ? 'tabular-nums text-[#4fd1b5]' : 'text-amber-400/80'}>
                            {coh != null ? coh.toFixed(3) : avail ? 'LIVE' : 'STANDBY'}
                          </span>
                        </div>
                        <div className="mt-1 h-1 overflow-hidden rounded-full bg-[#0b1f2f]">
                          <div
                            className={`h-full rounded-full ${
                              avail ? 'bg-gradient-to-r from-[#4fd1b5] to-[#e5be67]' : 'bg-amber-500/30'
                            }`}
                            style={{ width: `${coh != null ? Math.max(6, Math.min(100, coh * 100)) : avail ? 50 : 8}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>

        {/* 17/18 Live HNC Producers Footer */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[#24435a]/50 pt-3.5">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="mr-1 font-mono text-[10px] uppercase tracking-wider text-[#8ea6b5]">
              HNC Field Producers ({tandem?.field_producers?.live_count ?? 0}/
              {tandem?.field_producers?.intended_count ?? 18}):
            </span>
            {(tandem?.field_producers?.live_sources ?? []).map((src) => (
              <span
                key={src}
                className="rounded-full border border-[#4fd1b5]/30 bg-[#4fd1b5]/10 px-2 py-0.5 font-mono text-[10px] text-[#4fd1b5]"
              >
                {src}
              </span>
            ))}
            {(tandem?.field_producers?.dark_sources ?? []).map((src) => (
              <span
                key={src}
                className="rounded-full border border-amber-400/35 bg-amber-500/12 px-2 py-0.5 font-mono text-[10px] text-amber-300"
              >
                {src} (interactive)
              </span>
            ))}
          </div>
          {metaCal?.quadrumvirate && (
            <div className="font-mono text-[10px] text-[#93acb9]">
              Quadrumvirate:{' '}
              <strong className="text-[#e5be67]">{metaCal.quadrumvirate.active_controller ?? '—'}</strong> · Align{' '}
              {fmt(metaCal.quadrumvirate.alignment_score, 3)} · Seer {metaCal.seer?.dominant_rune ?? '—'} · Lyra{' '}
              {metaCal.lyra?.cymatics_pattern ?? '—'}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
