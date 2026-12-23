import { GUARDED_MUTATIONS } from "../bridgeConfig";
import {
  FailClosedState,
  GlassPanel,
  MetricTile,
  TwoStepArmControl,
  fmtCompactUsd,
  fmtNum,
  fmtSigned,
} from "../BridgePrimitives";
import { OrbitalObservatory3D } from "../OrbitalObservatory3D";

export function Station01Planetary({ workspace, telemetry, hideInlineObservatory = false }) {
  const { ledger, fullCoverage, organism, mcpState, executeGuardedAction } = telemetry;

  const researchSolar = fullCoverage?.research_solar_telemetry ?? null;
  const outerSolar = fullCoverage?.outer_solar_system_observatory ?? null;
  const harmonics = fullCoverage?.solar_system_harmonic_synthesis ?? null;
  const kpParity = fullCoverage?.unified_kp_parity ?? null;
  const fluidWave = ledger.f_fluid_wave?.data?.fluid_wave_cycle_forensics ?? fullCoverage?.fluid_wave_cycle_forensics ?? null;
  const radarData = ledger.f_radar?.data ?? organism?.radar ?? null;
  const geoRisk = ledger.f_radar_geo?.data ?? null;
  const thermoData = ledger.f_thermo_fluid?.data ?? organism?.thermoFluid ?? null;
  const stackCog = ledger.s_cognition?.data ?? null;
  const opField = ledger.o_cog_field?.data ?? null;
  const opSubstrates = ledger.o_substrates?.data ?? ledger.o_cog_substrates?.data ?? null;

  if (workspace === "02") {
    const tf = thermoData?.thermoFluid || thermoData;
    const fwSum = fluidWave?.summary || null;
    const fd = fluidWave?.fluid_dynamics || null;
    const wd = fluidWave?.wave_dynamics || null;
    const shapers = fluidWave?.six_factor_energy_shaper_pct || fwSum?.six_factor_energy_shaper_pct || null;
    const analogs = fluidWave?.nearest_historical_cycle_analogs || [];
    const symbols = fluidWave?.crypto_cycle_highs_lows_and_markers?.symbols || null;

    return (
      <div className="grid h-full min-h-0 grid-cols-1 gap-2.5 lg:grid-cols-12">
        {/* Col 1: 5-Basin / 3-Channel Thermo-Fluid State */}
        <GlassPanel
          title="02 · Thermo-Fluid Observatory & SPGD Ablation"
          subtitle="Cross-asset energy flow, synthetic hollow-pump valve & helio thermal bath"
          port="3000"
          path="/api/thermo-fluid/state"
          status={ledger.f_thermo_fluid?.status}
          accent="gold"
          className="lg:col-span-5"
          rightSlot={
            <TwoStepArmControl
              compact
              label="Sync Feeds"
              confirmLabel="SYNC"
              onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.thermoRefresh)}
            />
          }
        >
          {!tf ? (
            <FailClosedState title="THERMO-FLUID OFFLINE" source=":3000 /api/thermo-fluid/state" />
          ) : (
            <div className="space-y-2.5">
              <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-3">
                <MetricTile label="US 10Y / DXY" value={`${fmtNum(tf.us10yYieldPct, 2, "%")} · ${fmtNum(tf.dxyIndex, 2)}`} sub={`Valve ${fmtSigned(tf.closedValvePressure, 3)}`} accent="mint" />
                <MetricTile label="VIX / Term" value={`${fmtNum(tf.vixSpot, 2)} · ${fmtNum(tf.vixTermRatio, 3, "x")}`} sub={`Geo Z ${fmtSigned(tf.geopoliticalShockZ, 2, "σ")}`} accent="gold" />
                <MetricTile
                  label="NOAA 1m / GFZ Kp"
                  value={`${fmtNum(kpParity?.canonical_noaa_kp ?? tf.helioBath?.kp, 2)} / ${fmtNum(kpParity?.canonical_gfz_kp, 2)}`}
                  sub={`Dst ${fmtNum(tf.helioBath?.dstNt, 0, " nT")} · ${researchSolar?.goes_xrs_telemetry?.flare_class || tf.helioBath?.xrayClass || "—"}`}
                  accent="cyan"
                />
              </div>

              <div className="grid grid-cols-2 gap-1.5">
                <MetricTile
                  label="SPGD Ablation Winner"
                  value={tf.ablationSummary?.winningModel || "—"}
                  sub={`Matured ${tf.ablationSummary?.totalMaturedSamples ?? "—"} · Vetoes ${tf.ablationSummary?.antiManipulationVetoes ?? 0}`}
                  accent="mint"
                />
                <MetricTile
                  label="Solar Thermal Bath"
                  value={tf.helioBath?.bathDiagnosis?.replace(/_/g, " ") || "—"}
                  sub={`T_solar ${fmtNum(tf.helioBath?.tSolar, 3)} · D_eff ${fmtNum(tf.helioBath?.diffusivityMult, 3, "x")}`}
                  accent="gold"
                />
              </div>

              {Array.isArray(tf.basins || tf.assets) && (tf.basins || tf.assets).length > 0 ? (
                <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[10px]">
                  <div className="mb-1 text-[9px] uppercase text-[#8ea6b5]">Tracked Basins</div>
                  <div className="space-y-1">
                    {(tf.basins || tf.assets).slice(0, 6).map((b, i) => (
                      <div key={b.symbol || b.name || i} className="flex items-center justify-between border-b border-[#142b3c]/60 pb-1 last:border-0 last:pb-0">
                        <span className="font-semibold text-[#edf4f7]">{b.symbol || b.name}</span>
                        <span className="text-[#4fd1b5]">{b.regime || b.state || "—"}</span>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
            </div>
          )}
        </GlassPanel>

        {/* Col 2: Fluid-Wave Cycle Forensics */}
        <GlassPanel
          title="Fluid-Wave Cycle Forensics (Navier-Stokes & Cymatics)"
          subtitle="Live Reynolds regime, Liquid Aluminium exchange layers, 6-factor shapers & cycle analogs"
          port="3000"
          path="/api/frontier/fluid-wave-forensics"
          status={ledger.f_fluid_wave?.status}
          accent="mint"
          className="lg:col-span-4"
        >
          {!fluidWave ? (
            <FailClosedState title="FLUID-WAVE STANDBY" source="state/aureon_fluid_wave_cycle_forensics.json" />
          ) : (
            <div className="space-y-2.5">
              <div className="grid grid-cols-2 gap-1.5">
                <MetricTile label="Crypto Reynolds" value={`Re ${fmtNum(fd?.crypto_substrate_reynolds ?? fwSum?.crypto_reynolds, 1)}`} sub={fd?.global_fluid_regime || fwSum?.fluid_regime || "—"} accent="mint" />
                <MetricTile label="Cymatic Pattern" value={wd?.liquid_aluminium_cymatic_pattern || fwSum?.cymatic_pattern || "—"} sub={`Coh ${fmtNum(wd?.liquid_aluminium_interference_coherence ?? fwSum?.aluminium_coherence, 3)} · FFT ${fmtNum(fwSum?.dominant_fft_cycle_hours, 1, "h")}`} accent="gold" />
                <MetricTile label="Flux Divergence" value={fmtSigned(fd?.navier_stokes_flux_divergence ?? fwSum?.navier_stokes_flux_div, 3)} sub={`Strouhal ${fmtNum(fd?.strouhal_vortex_shedding_index ?? fwSum?.strouhal_vortex_index, 3)}`} accent="cyan" />
                <MetricTile label="Future Bias" value={fmtSigned(fwSum?.fluid_wave_future_bias, 3)} sub={`Vol ${fmtNum(fwSum?.space_weather_vol_multiplier, 2, "x")} · Fake ${fmtNum(fwSum?.fake_narrative_discount, 2, "x")}`} />
              </div>

              {shapers && (
                <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[10px]">
                  <div className="mb-1 text-[9px] uppercase text-[#e5be67]">6-Factor Energy Shapers</div>
                  <div className="space-y-1">
                    {Object.entries(shapers).map(([k, v]) => (
                      <div key={k}>
                        <div className="flex justify-between text-[9.5px]">
                          <span className="truncate text-[#9cb4c3]">{k.replace(/_/g, " ")}</span>
                          <span className="tabular-nums text-[#edf4f7]">{fmtNum(v, 1, "%")}</span>
                        </div>
                        <div className="mt-0.5 h-1 overflow-hidden rounded-full bg-[#0d2233]">
                          <div className="h-full bg-gradient-to-r from-[#4fd1b5] to-[#e5be67]" style={{ width: `${Math.max(2, Math.min(100, Number(v) || 0))}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {symbols && (
                <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px]">
                  <div className="mb-1 text-[9px] uppercase text-[#8ea6b5]">Mapped Crypto Cycles ({Object.keys(symbols).length})</div>
                  <div className="space-y-1">
                    {Object.values(symbols).slice(0, 5).map((sym) => (
                      <div key={sym.symbol} className="flex items-center justify-between">
                        <span className="font-semibold text-[#edf4f7]">{sym.symbol}</span>
                        <span className="text-[#4fd1b5]">{sym.wave_state}</span>
                        <span className="tabular-nums text-[#e5be67]">pos {(Number(sym.position_in_cycle_range || 0) * 100).toFixed(0)}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {analogs.length > 0 && (
                <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 font-mono text-[9.5px]">
                  <div className="mb-1 text-[9px] uppercase text-[#8ea6b5]">Nearest Cycle Analog</div>
                  <div className="font-semibold text-[#e5be67]">{analogs[0].marker_id} · {analogs[0].period}</div>
                  <div className="text-[#9cb4c3]">Sim {fmtNum((analogs[0].similarity_score || 0) * 100, 1, "%")} · {analogs[0].subsequent_forward_regime}</div>
                </div>
              )}
            </div>
          )}
        </GlassPanel>

        {/* Col 3: Operator :8790 Substrates */}
        <GlassPanel
          title="Operator Physical & Cognition Substrates"
          subtitle="Live substrate status from :8790 gateway"
          port="8790"
          path="/api/substrates"
          status={ledger.o_substrates?.status}
          accent="cyan"
          className="lg:col-span-3"
        >
          {!opSubstrates ? (
            <FailClosedState title="SUBSTRATES OFFLINE" source=":8790 /api/substrates" />
          ) : (
            <div className="space-y-2 font-mono text-[10px]">
              {Array.isArray(opSubstrates.substrates || opSubstrates.items) ? (
                (opSubstrates.substrates || opSubstrates.items).slice(0, 14).map((sub, idx) => (
                  <div key={sub.name || sub.id || idx} className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2">
                    <div className="flex items-center justify-between gap-1">
                      <span className="truncate font-semibold text-[#edf4f7]">{sub.name || sub.id}</span>
                      <span className={sub.status === "ok" || sub.available || sub.live ? "text-[#4fd1b5]" : "text-amber-300"}>
                        {String(sub.status || (sub.available ? "LIVE" : "STANDBY")).toUpperCase()}
                      </span>
                    </div>
                    {sub.detail || sub.summary ? (
                      <div className="mt-0.5 truncate text-[9px] text-[#8ea6b5]">{sub.detail || sub.summary}</div>
                    ) : null}
                  </div>
                ))
              ) : (
                <pre className="whitespace-pre-wrap break-all rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-2 text-[9.5px] text-[#9cb4c3]">
                  {JSON.stringify(opSubstrates, null, 2).slice(0, 2200)}
                </pre>
              )}
            </div>
          )}
        </GlassPanel>
      </div>
    );
  }

  // Workspace 01: Global Energy Radar, Kp Parity, 7-Feed Solar/G5, 15-Body DE440/441 + DSN, PEFC Harmonics, :8787 HNC & :8790 Field
  const phiBridge = harmonics?.pefc_layer1_phi_substrate?.phi_squared_bridge ?? null;
  const cosmicOct = harmonics?.pefc_layer1_phi_substrate?.planetary_cosmic_octave ?? null;
  const pefcDyn = harmonics?.pefc_layer2_coherence_dynamics ?? null;
  const pefcForc = harmonics?.pefc_layer3_astronomical_forcing ?? null;
  const glotecHubs = researchSolar?.glotec_hubs_telemetry?.hubs ?? null;
  const dsnLinks = outerSolar?.dsn_telemetry?.active_links ?? [];

  return (
    <div className="grid h-full min-h-0 grid-cols-1 gap-2.5 lg:grid-cols-12">
      {/* Col 1 (5 cols): 3D Orbital Observatory (or DSN Telemetry when hosted beside persistent 3D deck) + Global Energy Radar */}
      <div className="flex min-h-0 flex-col gap-2.5 lg:col-span-5">
        <GlassPanel
          title={
            hideInlineObservatory
              ? "01 · NASA-JPL DSN Links & Heliospheric Barycenter"
              : "01 · 3D Orbital Observatory (JPL DE440/441 & NASA DSN)"
          }
          subtitle={
            hideInlineObservatory
              ? "15 JPL DE440/441 bodies · active Deep Space Network dishes & Sun-SSB offset"
              : "Interactive drag-tilt projection · 15 tracked bodies, Sagittarius corridor & active DSN beams"
          }
          port="3000"
          path="/api/frontier/solar-auris-observatory"
          status={ledger.f_solar_auris?.status}
          accent="gold"
          className={hideInlineObservatory ? "flex-1" : "flex-[1.35]"}
        >
          {!hideInlineObservatory ? (
            <OrbitalObservatory3D
              outerSolar={outerSolar}
              harmonics={harmonics}
              mcpAurisNodes={mcpState?.aurisNodes}
              auris7b={fullCoverage?.dr_auris_7b_state}
              organism={organism}
              defaultMode="SOLAR"
            />
          ) : (
            <div className="grid grid-cols-2 gap-1.5">
              <MetricTile
                label="JPL Bodies Tracked"
                value={outerSolar ? `${outerSolar.bodies_tracked ?? 0}/${outerSolar.bodies_total ?? 15}` : "—"}
                sub="DE440/441 live ephemeris"
                accent="gold"
              />
              <MetricTile
                label="Sun-SSB Offset"
                value={fmtNum(outerSolar?.barycenter_dynamics?.sun_ssb_offset_solar_radii, 3, " R☉")}
                sub={`Helio Γ ${fmtNum(outerSolar?.heliospheric_organism_coherence, 3)}`}
                accent="mint"
              />
            </div>
          )}
          {dsnLinks.length > 0 ? (
            <div className="mt-2 flex flex-wrap gap-1 font-mono text-[9px]">
              {dsnLinks.slice(0, 8).map((l, idx) => (
                <span
                  key={`${l.dish}-${l.spacecraft}-${idx}`}
                  className={`rounded border px-1.5 py-0.5 ${
                    l.is_outer_or_deep_space
                      ? "border-[#e5be67]/45 bg-[#e5be67]/10 text-[#e5be67]"
                      : "border-[#234359] bg-[#04101a] text-[#8ea6b5]"
                  }`}
                >
                  {String(l.complex || "").slice(0, 3).toUpperCase()} {l.dish}→{l.spacecraft}
                </span>
              ))}
            </div>
          ) : hideInlineObservatory ? (
            <div className="mt-2 font-mono text-[9.5px] text-[#8ea6b5]">
              DSN active links: {outerSolar?.dsn_telemetry?.active_links_count ?? 0}
            </div>
          ) : null}
        </GlassPanel>

        <GlassPanel
          title="Global Energy Radar & Geopolitical Tension"
          subtitle="Live sampled venue flow & geo-finance correlation"
          port="3000"
          path="/api/radar"
          status={ledger.f_radar?.status}
          accent="mint"
          className="flex-1"
          rightSlot={
            <TwoStepArmControl
              compact
              label="Refresh Radar"
              confirmLabel="SYNC"
              onConfirm={() => executeGuardedAction(GUARDED_MUTATIONS.radarRefresh)}
            />
          }
        >
          {!radarData ? (
            <FailClosedState title="RADAR OFFLINE" source=":3000 /api/radar" />
          ) : (
            <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
              <MetricTile label="Tracked Flow" value={fmtCompactUsd(radarData.totalTrackedFlowUsd)} sub={`Net ${fmtCompactUsd(radarData.globalNetEnergyUsd)}`} accent="mint" />
              <MetricTile label="Verified Prints" value={String(radarData.totalVerifiedTradeIds ?? "—")} sub={radarData.dominantVector || "—"} accent="gold" />
              <MetricTile label="Geo Tension" value={`${radarData.geopoliticalTensionIndex ?? geoRisk?.index ?? "—"}/100`} sub={`r=${fmtSigned(radarData.geoFinanceCorrelationR, 2)}`} accent="amber" />
              <MetricTile label="Planetary Idx" value={`${radarData.planetaryEnergyIndex ?? "—"}/100`} sub={`Schumann ${fmtNum(radarData.geophysics?.schumannHz, 2, "Hz")}`} accent="cyan" />
            </div>
          )}
        </GlassPanel>
      </div>

      {/* Col 2 (4 cols): Unified NOAA/GFZ Kp Parity + 7-Feed Research Solar & GloTEC */}
      <div className="flex min-h-0 flex-col gap-2.5 lg:col-span-4">
        <GlassPanel
          title="Unified Fractional Kp Parity (8 Subsystems)"
          subtitle="Dual-authority NOAA SWPC 1m vs GFZ Potsdam calibration"
          port="3000"
          path="state/sero_space_weather.json"
          status={kpParity?.available ? "live" : "offline"}
          accent="gold"
          className="flex-1"
        >
          {!kpParity?.available ? (
            <FailClosedState title="KP PARITY STANDBY" source="state/aureon_research_solar_telemetry.json" />
          ) : (
            <div className="space-y-2">
              <div className="grid grid-cols-3 gap-1.5">
                <MetricTile label="NOAA 1m Kp" value={`${fmtNum(kpParity.canonical_noaa_kp, 2)} ${kpParity.canonical_noaa_label || ""}`} sub={`Spread ${fmtNum(kpParity.max_subsystem_spread, 3)}`} accent="mint" />
                <MetricTile label="GFZ Potsdam" value={fmtNum(kpParity.canonical_gfz_kp, 2)} sub={`Δ ${fmtNum(kpParity.kp_divergence, 2)} · ${kpParity.canonical_gfz_status || "—"}`} accent="gold" />
                <MetricTile label="Parity Status" value={`${kpParity.subsystems_reporting ?? 0}/${kpParity.subsystems_total ?? 8}`} sub={kpParity.parity_status || "—"} accent="cyan" />
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left font-mono text-[9.5px]">
                  <thead>
                    <tr className="border-b border-[#1d394e] text-[#7390a3]">
                      <th className="py-1">Subsystem</th>
                      <th className="py-1 text-right">NOAA</th>
                      <th className="py-1 text-right">GFZ</th>
                      <th className="py-1 text-right">UTC</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#142b3c]/50">
                    {(kpParity.subsystems || []).map((row) => (
                      <tr key={row.subsystem}>
                        <td className="py-1 text-[#dbe9f0]">{row.subsystem}</td>
                        <td className="py-1 text-right font-semibold tabular-nums text-[#4fd1b5]">{fmtNum(row.kp, 2)}</td>
                        <td className="py-1 text-right tabular-nums text-[#e5be67]">{fmtNum(row.gfz_kp, 2)}</td>
                        <td className="py-1 text-right text-[#7390a3]">{row.time_tag ? row.time_tag.slice(11, 19) : "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </GlassPanel>

        <GlassPanel
          title="7-Feed Solar RF Waveguide, GloTEC & Gate G5"
          subtitle="GOES-18 · USAF RSTN C/X · GNSS ROTI · SWPC GloTEC 5 Exchange Hubs · DONKI CME"
          port="3000"
          path="state/aureon_research_solar_telemetry.json"
          status={researchSolar ? "live" : "offline"}
          accent="mint"
          className="flex-1"
        >
          {!researchSolar ? (
            <FailClosedState title="SOLAR TELEMETRY STANDBY" source="state/aureon_research_solar_telemetry.json" />
          ) : (
            <div className="space-y-2">
              <div className="grid grid-cols-2 gap-1.5">
                <MetricTile
                  label="HNC Gate G5"
                  value={researchSolar.hnc_gate_g5?.verdict || "—"}
                  sub={`${researchSolar.feeds_live ?? 0}/${researchSolar.feeds_total ?? 7} feeds · orders=${researchSolar.orders_placed ?? 0}`}
                  accent={researchSolar.hnc_gate_g5?.verdict === "PASS" ? "mint" : "rose"}
                />
                <MetricTile
                  label="GOES-18 / RSTN"
                  value={`${researchSolar.goes_xrs_telemetry?.flare_class || "—"} · ${fmtNum(researchSolar.rstn_radio_telemetry?.cx_interp_8450_sfu, 0, " SFU")}`}
                  sub={`ROTI ${fmtNum(researchSolar.gnss_roti_telemetry?.roti_tecu_min, 4)} · CME ${researchSolar.cme_donki_telemetry?.earth_directed_cme_count ?? 0}/${researchSolar.cme_donki_telemetry?.donki_cme_7d_count ?? 0}`}
                  accent="gold"
                />
              </div>

              {glotecHubs ? (
                <div className="rounded-lg border border-[#1a3448] bg-[#04101a]/80 p-1.5 font-mono text-[9.5px]">
                  <div className="mb-1 flex justify-between text-[9px] text-[#8ea6b5]">
                    <span>SWPC GloTEC 5 EXCHANGE HUBS</span>
                    <span className="text-[#e5be67]">Skew {fmtNum(researchSolar.glotec_hubs_telemetry?.max_hub_delay_skew_ns, 2, " ns")}</span>
                  </div>
                  {Object.entries(glotecHubs).map(([hub, info]) => (
                    <div key={hub} className="flex items-center justify-between py-0.5">
                      <span className="text-[#edf4f7]">{hub.replace(/_/g, " ")}</span>
                      <span className="tabular-nums text-[#4fd1b5]">{fmtNum(info.tec_tecu, 1, " TECU")}</span>
                      <span className="tabular-nums text-[#e5be67]">{fmtNum(info.gps_l1_group_delay_ns, 2, " ns")}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="font-mono text-[9.5px] text-[#8ea6b5]">GloTEC hub grid refreshing — no synthetic values.</div>
              )}
            </div>
          )}
        </GlassPanel>
      </div>

      {/* Col 3 (3 cols): PEFCφS Planetary Harmonics + :8787 HNC Brain Proof + :8790 Field */}
      <div className="flex min-h-0 flex-col gap-2.5 lg:col-span-3">
        <GlassPanel
          title="PEFCφS Planetary Harmonics"
          subtitle="φ² H21cm bridge, orbital resonances & Sentry dark comets"
          port="3000"
          path="state/aureon_solar_system_harmonic_synthesis.json"
          status={harmonics ? "live" : "offline"}
          accent="gold"
          className="flex-[1.2]"
        >
          {!harmonics ? (
            <FailClosedState title="HARMONICS STANDBY" source="state/aureon_solar_system_harmonic_synthesis.json" />
          ) : (
            <div className="space-y-2">
              <div className="grid grid-cols-2 gap-1.5">
                <MetricTile label="ψ(t) / Purity" value={fmtNum(pefcDyn?.psi_t, 4)} sub={`P(t) ${fmtNum(pefcDyn?.purity_P_t, 2)} · Γ ${fmtNum(harmonics.planetary_harmonic_organism_coherence, 3)}`} accent="gold" />
                <MetricTile label="H21 φ² Bridge" value={fmtNum(phiBridge?.error_ppb, 2, " ppb")} sub={`Sentry ${pefcForc?.dark_comets_on_sentry_count ?? 0} dark comets`} accent="mint" />
              </div>
              <div className="space-y-1 font-mono text-[9.5px]">
                {(cosmicOct?.orbital_resonances || []).slice(0, 5).map((r) => (
                  <div key={r.pair} className="flex items-center justify-between rounded border border-[#1a3448]/70 bg-[#04101a]/75 px-2 py-1">
                    <span className="font-semibold text-[#edf4f7]">{r.pair}</span>
                    <span className="tabular-nums text-[#4fd1b5]">{fmtNum((r.precision_score || 0) * 100, 1, "%")}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </GlassPanel>

        <GlassPanel
          title="HNC Proof (:8787) & Field (:8790)"
          subtitle="Independent Python cognition verification"
          port="8787"
          path="/api/cognition"
          status={ledger.s_cognition?.status}
          accent="violet"
          className="flex-1"
        >
          {!stackCog && !opField ? (
            <FailClosedState title="PYTHON COGNITION STANDBY" source=":8787 /api/cognition & :8790 /api/cognition/field" />
          ) : (
            <div className="space-y-1.5">
              <MetricTile
                label=":8787 HNC Brain Proof"
                value={stackCog?.hnc ? `Γ ${fmtNum(stackCog.hnc.coherence, 4)} · ${stackCog.hnc.state || "—"}` : "OFFLINE"}
                sub={stackCog ? `Λ ${fmtNum(stackCog.hnc?.lambda_last, 4)} · orders=${String(stackCog.orders_placed)}` : "Awaiting :8787"}
                accent="mint"
              />
              <MetricTile
                label=":8790 Canonical Field"
                value={opField ? `Γ ${fmtNum(opField.coherence_gamma ?? opField.coherence ?? opField.field?.coherence_gamma, 4)}` : "OFFLINE"}
                sub={opField ? `State ${opField.consciousness_level || opField.status || "LIVE"}` : "Awaiting :8790"}
                accent="cyan"
              />
            </div>
          )}
        </GlassPanel>
      </div>
    </div>
  );
}
