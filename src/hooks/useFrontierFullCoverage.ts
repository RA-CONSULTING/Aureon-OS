import { useCallback, useEffect, useState } from 'react';

export interface DataPacketRow {
  packet_id: string;
  domain: string;
  provider: string;
  endpoint_or_artifact: string;
  status: string;
  age_sec?: number | null;
  refresh_cadence_sec?: number;
  instrument_count?: number;
  denominations_and_units?: Record<string, unknown>;
  fee_and_cost_model?: Record<string, unknown>;
  schema_fields?: string[];
  live_sample_telemetry?: Record<string, unknown>;
  phase_state?: {
    normalized_signal: number;
    theta_rad: number;
    theta_deg: number;
    phase_label: string;
  };
  internal_bus_topic?: string;
  external_bus_path?: string;
}

export interface FrontierFullCoveragePayload {
  ok: boolean;
  timestamp_utc?: string;
  public_read_only_mirror?: boolean;
  data_packet_encyclopedia: {
    generated_at?: string;
    truth_status?: string;
    summary?: {
      total_data_packets_cataloged?: number;
      live_data_packets?: number;
      packet_coverage_ratio?: number;
      domains_covered?: number;
      exchange_instruments_ingested?: number;
      ecb_fiat_currencies_tracked?: number;
      yield_curve_10y_3m_spread?: number | null;
      deribit_btc_dvol_iv?: number | null;
      binance_btc_funding_8h_pct?: number | null;
      btc_hashrate_eh_s?: number | null;
      defi_total_tvl_usd?: number | null;
      solar_f107_flux_sfu?: number | null;
      enlil_cme_peak_km_s?: number | null;
      fed_net_liquidity_trillion_usd?: number | null;
      vix_term_structure_regime?: string | null;
      cboe_skew_tail_risk?: number | null;
      btc_put_call_oi_ratio?: number | null;
      stablecoin_net_mint_7d_m?: number | null;
      nasa_donki_cmes_14d?: number | null;
      gdacs_red_alerts?: number | null;
      kuramoto_phase_coherence_R?: number;
      global_phase_regime?: string;
    };
    systems_bus_distribution?: {
      internal_bus?: string;
      internal_topics_published?: string[];
      external_bus_artifacts?: string[];
    };
    by_domain?: Record<string, { total: number; live: number; unavailable_or_stale: number }>;
    exchange_intake_summary?: {
      total_exchange_instruments?: number;
      live_exchanges?: number;
      directional_tradable_pairs?: number;
      stable_peg_pairs_filtered?: number;
      asset_categories?: Record<string, number>;
    };
    cross_phase_correlations?: {
      kuramoto_order_parameter_R?: number;
      global_mean_phase_rad?: number;
      global_mean_phase_deg?: number;
      global_phase_regime?: string;
      domains_coupled?: number;
      domain_phase_table?: Record<
        string,
        { normalized_signal: number; theta_rad: number; theta_deg: number; phase_label: string }
      >;
      strongest_in_phase_locks?: Array<{ pair: string; coupling: number }>;
      strongest_anti_phase_divergences?: Array<{ pair: string; coupling: number }>;
      empirical_7d_harmonic_pearson_correlations?: Record<string, { corr: number | null; n: number }>;
    };
    packets?: DataPacketRow[];
    gaps_and_remediation_roadmap?: {
      open_and_configured_coverage_pct?: number;
      all_open_and_configured_gaps_closed?: boolean;
      closed_telemetry_stacks?: string[];
      unreachable_or_degraded_packets?: string[];
      legal_non_public_market_structure_boundaries?: string[];
    };
  } | null;
  global_data_feed_audit: {
    generated_at?: string;
    summary?: {
      total_feeds_audited?: number;
      live_feeds?: number;
      stale_or_unreachable_feeds?: number;
      coverage_ratio?: number;
      categories_covered?: number;
      regions_covered?: string[];
      unified_instruments?: number;
      unique_bases?: number;
      historical_bars_sqlite?: number;
      historical_trades_sqlite?: number;
      composite_global_stress_index?: number;
    };
    by_category?: Record<string, { total: number; live: number; stale: number; missing: number }>;
    gap_analysis?: {
      unreachable_live_feeds?: string[];
      open_and_configured_telemetry_gaps_remaining?: number;
      recently_closed_open_source_gaps?: string[];
      remaining_legal_non_public_boundaries?: string[];
    };
    feeds?: Array<{
      feed_id: string;
      category: string;
      region: string;
      source: string;
      status: string;
      age_sec?: number | null;
      metric?: Record<string, unknown>;
    }>;
  } | null;
  institutional_gap_closer: {
    generated_at?: string;
    stacks_live?: number;
    stacks_total?: number;
    coverage_ratio?: number;
    nasa_donki_and_sidc_cme?: {
      status?: string;
      nasa_donki_cme_14d_count?: number;
      nasa_donki_earth_directed_count?: number;
      nasa_donki_max_speed_km_s?: number | null;
      sidc_cactus_cme_count?: number;
      sidc_cactus_halo_count?: number;
    };
    fed_treasury_net_liquidity?: {
      status?: string;
      sofr_pct?: number | null;
      effr_pct?: number | null;
      fed_soma_balance_trillion_usd?: number | null;
      fed_soma_wow_delta_billion_usd?: number | null;
      treasury_tga_billion_usd?: number | null;
      nyfed_rrp_billion_usd?: number | null;
      fed_net_liquidity_trillion_usd?: number | null;
      us_public_debt_trillion_usd?: number | null;
      us_debt_daily_delta_billion_usd?: number | null;
    };
    cftc_institutional_cot?: {
      status?: string;
      report_date?: string;
      contracts_tracked?: number;
      contracts?: Record<
        string,
        {
          open_interest: number;
          asset_mgr_net?: number;
          leveraged_funds_net?: number;
          net_positioning_pct_oi?: number;
          non_commercial_spec_net?: number;
          commercial_hedger_net?: number;
          spec_net_pct_oi?: number;
        }
      >;
    };
    options_and_futures_depth?: {
      status?: string;
      deribit_btc_options?: {
        contracts_active?: number;
        call_open_interest?: number;
        put_open_interest?: number;
        put_call_oi_ratio?: number | null;
        volume_24h_contracts?: number;
      };
      deribit_eth_options?: {
        contracts_active?: number;
        put_call_oi_ratio?: number | null;
        total_open_interest?: number;
      };
      binance_futures_btc_oi_contracts?: number | null;
      binance_futures_eth_oi_contracts?: number | null;
      binance_btc_top_trader_long_short_ratio?: number | null;
      binance_btc_top_trader_long_share?: number | null;
      binance_btc_taker_buy_sell_ratio?: number | null;
    };
    onchain_stablecoins_and_eth_gas?: {
      status?: string;
      stablecoins_tracked?: number;
      total_stablecoin_supply_billion_usd?: number | null;
      net_mint_burn_1d_million_usd?: number | null;
      net_mint_burn_7d_million_usd?: number | null;
      liquidity_flow_signal?: string;
      major_stablecoins?: Record<
        string,
        { supply_billion_usd: number; delta_1d_million_usd: number; delta_7d_million_usd: number }
      >;
      eth_mainnet_gas_gwei?: number | null;
      eth_mainnet_last_block?: number | null;
    };
    equity_vol_curve_credit_shipping?: {
      status?: string;
      vix9d?: number | null;
      vix?: number | null;
      vix3m?: number | null;
      vix_to_vix3m_ratio?: number | null;
      vix_term_structure_regime?: string;
      cboe_skew_tail_risk?: number | null;
      hyg_to_lqd_credit_ratio?: number | null;
      bdry_maritime_shipping_price?: number | null;
      bdry_maritime_shipping_change_pct?: number | null;
    };
    gdacs_disasters_and_usgs_volcanoes?: {
      status?: string;
      gdacs_total_alerts?: number;
      gdacs_red_alert_count?: number;
      gdacs_orange_alert_count?: number;
      gdacs_hazard_counts?: Record<string, number>;
      usgs_elevated_volcanoes_count?: number;
      global_disaster_stress_index?: number;
    };
  } | null;
  solar_cme_calibration: {
    generated_at?: string;
    solar_cme_regime?: string;
    geomagnetic_stress_index?: number;
    live_space_weather_telemetry?: {
      feeds_live?: number;
      feeds_total?: number;
      current_kp?: number | null;
      kp_1m_noaa?: number | null;
      kp_3h_noaa?: number | null;
      gfz_kp?: number | null;
      consensus_kp?: number | null;
      kp_divergence?: number | null;
      kp_source_timestamp?: string | null;
      current_dst_nt?: number | null;
      solar_wind_speed_km_s?: number | null;
      imf_bz_nt?: number | null;
      flares_7d_count?: number;
      usgs_geophysical_earthquakes?: { count_24h?: number; max_magnitude?: number };
    };
    harmonic_correlations?: {
      hours_analyzed?: number;
      quiet_hours_n?: number;
      disturbed_solar_cme_hours_n?: number;
      overall_7d_hourly?: Record<string, { corr: number | null; n: number }>;
    };
    horizons?: {
      hours_regime_calibration?: Record<
        string,
        {
          disturbed_vs_quiet_vol_ratio?: number | null;
          corr_with_kp?: number | null;
          corr_with_dst?: number | null;
          quiet_hours?: { n?: number; mean_abs_vol_pct?: number | null };
          disturbed_solar_cme_hours?: { n?: number; mean_abs_vol_pct?: number | null };
          walk_forward_backtest?: { n?: number; hit_rate?: number | null; brier_score?: number | null };
        }
      >;
      days_7d_timeline?: Array<{
        date_utc: string;
        max_kp?: number | null;
        min_dst_nt?: number | null;
        flare_count?: number;
        harmonic_pattern?: string;
        returns_pct?: Record<string, number | null>;
      }>;
    };
    parallel_backtest_validation?: {
      total_asset_hours_graded?: number;
      overall_hit_rate?: number | null;
      overall_brier_score?: number | null;
      status?: string;
    };
    live_probability_field_calibration?: {
      volatility_buffer_multiplier?: number;
      bucket_probability_adjustments?: Record<string, number>;
    };
  } | null;
  deep_reasoning_5w: {
    generated_at?: string;
    five_w_analysis?: {
      who?: {
        public_institutional_entities_in_news?: string[];
        cftc_regulated_positioning_categories?: string[];
        observed_microstructure_flow_archetypes?: string[];
      };
      what?: Record<string, unknown>;
      where?: {
        highest_geopolitical_stress_region?: string;
        highest_region_geo_risk?: number;
        regions_monitored?: string[];
        climate_hubs_live?: number;
      };
      when?: {
        institutional_session_window?: string;
        session_temporal_band?: string;
        milestone_target?: string;
      };
      how?: {
        transmission_chain?: string;
        veracity_filter?: string;
      };
    };
    all_angles_reasoning?: Record<
      string,
      {
        weight: number;
        stance: string;
        thesis: string;
        supporting_signals?: string[];
        invalidation_trigger?: string;
      }
    >;
    synthesized_verdict?: {
      dominant_angle?: string;
      dominant_angle_weight?: number;
      consensus_bias?: string;
      logic_coherence_score?: number;
      probability_guard?: {
        narrative_manipulation_risk?: number;
        elevated_fake_news_trap?: boolean;
        recommended_confidence_delta?: number;
      };
    };
    narrative_veracity_and_manipulation?: {
      headlines_audited?: number;
      mean_veracity_score?: number;
      narrative_manipulation_risk_index?: number;
      narrative_regime?: string;
      classification_counts?: Record<string, number>;
      top_verified_stories?: Array<{
        title: string;
        feed_id: string;
        corroboration_count: number;
        classification: string;
        veracity_score: number;
      }>;
      flagged_fake_or_manipulation_narratives?: Array<{
        title: string;
        feed_id: string;
        classification: string;
        narrative_manipulation_risk: number;
        tape_divergence_score: number;
      }>;
    };
    market_implied_event_precursors?: {
      active_precursor_count?: number;
      precursor_hypotheses?: Array<{
        hypothesis_id: string;
        predicted_news_or_event: string;
        probability: number;
        status: string;
        observed_factors?: string[];
        probable_causes?: string[];
        historical_pattern?: string;
      }>;
    };
    validated_prediction_summary?: {
      logic_accuracy_status?: string;
      total_graded?: number;
      pending_count?: number;
      hit_rate?: number | null;
      brier_score?: number | null;
      recent_graded?: Array<{
        prediction_id?: string;
        asset?: string;
        hypothesis_id?: string;
        predicted_direction?: string;
        predicted_probability?: number;
        hit?: boolean;
        brier?: number;
        graded_at?: string;
        observed_evidence?: { realized_return_pct?: number };
      }>;
    };
  } | null;
  climate_geopolitical_landscape: {
    regional_news_and_geopolitics?: {
      feeds_live?: number;
      feeds_total?: number;
      headline_count?: number;
      geopolitical_risk_index?: number;
      geopolitical_regime?: string;
      sentiment?: number;
      regions?: Record<string, { headlines: number; sentiment: number; geo_risk_index: number }>;
    };
    climate_and_physical_economy?: {
      hubs_live?: number;
      global_climate_stress_index?: number;
      energy_heating_cooling_demand_index?: number;
      climate_economy_regime?: string;
      hubs?: Array<{
        hub: string;
        region: string;
        temperature_c: number;
        temp_anomaly_c: number;
        wind_kmh: number;
        hub_climate_stress: number;
      }>;
    };
  } | null;
  microstructure_bot_radar: {
    generated_at?: string;
    symbols_profiled?: number;
    live_trades_analyzed?: number;
    aggregate_flow_bias?: number;
    aggregate_bot_activity_index?: number;
    aggregate_manipulation_risk?: number;
    manipulation_alert_count?: number;
    profiles_by_symbol?: Record<
      string,
      {
        symbol: string;
        behavioral_archetype: string;
        flow_bias: number;
        manipulation_risk: number;
        forecast_direction: string;
        cross_venue_lead_lag_bps?: number;
      }
    >;
  } | null;
  observer_collapse_matrix: {
    assets_collapsed?: number;
    actionable_collapses?: number;
    mean_field_coherence?: number;
    dominant_symbol?: string;
    dominant_action?: string;
    collapses?: Array<{
      symbol: string;
      venue: string;
      action: string;
      net_collapse_vector: number;
      field_coherence: number;
      microstructure_archetype?: string;
    }>;
  } | null;
  equity_energy_pressure: {
    dynamic_capability_mode?: string;
    energy_pressure_index?: number;
    goal_urgency_multiplier?: number;
    global_equity_pressure?: {
      total_equity_usd?: number;
      total_equity_gbp?: number;
      total_deployable_pressure_usd?: number;
      pressure_utilization_pct?: number;
      armed_venue_count?: number;
    };
    venues?: Record<
      string,
      {
        equity_usd?: number;
        free_usd?: number;
        deployable_pressure_usd?: number;
        armed?: boolean;
      }
    >;
  } | null;
  global_financial_state: {
    vix?: number | null;
    dxy?: number | null;
    us10y_yield?: number | null;
    eurusd_spot?: number | null;
    crypto_fear_greed?: number | null;
    crypto_fear_greed_label?: string | null;
    btc_dominance_pct?: number | null;
    risk_on_off?: string | null;
    market_regime?: string | null;
  } | null;
  emotional_ingestion_summary: {
    generated_at?: string;
    dominant_emotion?: string;
    emotional_coherence?: number;
    boldness_sizing_multiplier?: number;
    data_ingestion_awareness?: Array<{
      layer: string;
      path: string;
      age_sec: number | null;
      fresh: boolean;
      key_metric?: Record<string, unknown>;
    }>;
  } | null;
  unified_probability_backtest: {
    total_graded?: number;
    pending_count?: number;
    hit_rate?: number;
    brier_score?: number;
    truth_status?: string;
  } | null;
  global_energy_flow: {
    total_energy_usd?: number;
    global_pressure?: number;
    flow_regime?: string;
    instrument_count?: number;
  } | null;
  full_cycle_underwriter?: {
    generated_at?: string;
    summary?: {
      exchanges_connected?: number;
      exchanges_total?: number;
      exchange_layers_operational?: number;
      exchange_layers_total?: number;
      exchange_layer_health_pct?: number;
      now_freshness_w?: number;
      temporal_now_coherence?: number;
      candidates_underwritten?: number;
      candidates_approved?: number;
      open_positions_audited?: number;
      executable_leapfrog_swaps?: number;
      enigma_recovery_swap_enabled?: boolean;
      completed_swaps_recorded?: number;
      top_route?: {
        venue: string;
        market_type: string;
        symbol: string;
        side: string;
        p_full_cycle: number;
        underwritten_ev_net_bps: number;
        energy_velocity_usd_per_min: number;
        enigma_grade: string;
      } | null;
    };
    temporal_now_awareness?: {
      utc_now?: string;
      principle?: string;
      median_quote_age_sec?: number | null;
      global_now_freshness_w?: number;
      temporal_now_coherence?: number;
      active_global_session?: string;
      us_equities_session_open?: boolean;
      crypto_24_7_open?: boolean;
      cfd_macro_open?: boolean;
      sunk_cost_detachment_active?: boolean;
    };
    exchange_layer_matrix?: {
      layers_operational?: number;
      layers_total?: number;
      layer_health_ratio?: number;
      venues?: Record<
        string,
        {
          venue: string;
          connected: boolean;
          posture: string;
          layers_ok: number;
          layers_total: number;
          layers?: Record<string, { ok: boolean; [k: string]: unknown }>;
        }
      >;
    };
    underwritten_full_cycle_candidates?: Array<{
      venue: string;
      market_type: string;
      symbol: string;
      side: string;
      notional_usd: number;
      now_freshness_w: number;
      enigma_grade: string;
      p_full_cycle: number;
      full_cycle_friction_bps: number;
      underwritten_ev_net_bps: number;
      underwritten_ev_net_usd: number;
      expected_eta_min: number;
      energy_velocity_usd_per_min: number;
      underwritten_approved: boolean;
      blockers?: string[];
    }>;
    leapfrog_enigma_swap_plan?: {
      enigma_recovery_swap_enabled?: boolean;
      open_positions_evaluated?: number;
      executable_swap_count?: number;
      directives?: Array<{
        position_id: string;
        venue: string;
        market_type: string;
        symbol: string;
        current_value_usd: number;
        true_net_profit_usd: number;
        hold_seconds: number;
        min_notional_usd: number;
        min_notional_executable: boolean;
        action: string;
        executable_now: boolean;
        reason: string;
        target?: {
          symbol: string;
          side: string;
          p_full_cycle: number;
          underwritten_ev_net_usd: number;
          energy_velocity_usd_per_min: number;
        } | null;
      }>;
    };
  } | null;
  leapfrog_swap_history?: {
    swap_count?: number;
    swaps?: Array<Record<string, unknown>>;
  } | null;
  repo_legacy_unification?: {
    generated_at?: string;
    truth_status?: string;
    generated_values?: boolean;
    orders_placed?: number;
    receipt_sha256?: string;
    summary?: {
      aureon_subpackages_unified?: number;
      total_repo_python_files?: number;
      legacy_families_online?: number;
      legacy_families_total?: number;
      legacy_families_calibrated?: number;
      dormant_organs_revived?: number;
      dormant_organs_total?: number;
      scripts_cataloged?: number;
      scripts_syntax_verified?: number;
      scripts_active_or_unified?: number;
      registry_systems_total?: number;
      registry_systems_ready_or_running?: number;
      connectome_coverage_pct?: number;
      connectome_woven_nodes?: number;
      automation_index_pct?: number | null;
      state_artifacts_fresh_1h?: number;
      state_artifacts_stale_remaining?: number;
      shared_substrate_quotes?: number;
      fresh_venues?: string[];
      now_freshness_w?: number;
      unification_coherence?: number;
      hurdle_cleared_target_count?: number;
      top_calibrated_target?: {
        venue: string;
        symbol: string;
        side: string;
        calibrated_confidence: number;
        expected_net_edge_pct: number;
        family_support_count: number;
        w_now: number;
        supporting_families?: string[];
      } | null;
    };
    revived_state_organs?: Record<
      string,
      {
        active?: boolean;
        artifact?: string;
        artifacts?: string[];
        [k: string]: unknown;
      }
    >;
    legacy_families?: Record<
      string,
      {
        active?: boolean;
        calibrated?: boolean;
        error?: string;
        [k: string]: unknown;
      }
    >;
    calibrated_consensus_targets?: Array<{
      venue: string;
      symbol: string;
      side: string;
      calibrated_confidence: number;
      agreement_ratio: number;
      family_support_count: number;
      expected_net_edge_pct: number;
      w_now: number;
      clears_frontier_hurdle: boolean;
      supporting_families?: string[];
    }>;
    repo_inventory?: {
      aureon_subpackage_count?: number;
      aureon_python_modules?: number;
      aureon_fusion_python_modules?: number;
      scripts_python_total?: number;
      scripts_syntax_valid?: number;
      script_use_case_registry?: Record<
        string,
        {
          category: string;
          use_case: string;
          tandem_posture: string;
          script_count: number;
          syntax_valid_count: number;
          sample_scripts?: string[];
        }
      >;
    };
  } | null;
  quantum_quackers_mesh?: {
    schema_version?: string;
    generated_at?: string;
    elapsed_sec?: number;
    truth_status?: string;
    generated_values?: boolean;
    zero_duplicate_api_calls?: boolean;
    orders_placed?: number;
    execution_authority?: string;
    receipt_sha256?: string;
    summary?: {
      layers_online?: number;
      layers_total?: number;
      layers_calibrated?: number;
      quackers_coherence?: number;
      auris_mean_lambda?: number;
      auris_6of9_consensus_count?: number;
      prism_output_hz?: number;
      rainbow_bridge_band?: string;
      fire_starter_stage?: string;
      fire_velocity_factor?: number;
      qgita_mean_Q_flame?: number;
      qgita_mean_G_eff_brake?: number;
      qgita_mean_L_intensity?: number;
      duck_sauce_action?: string;
      duck_sauce_quarter_kelly?: number;
      provincial_commandos_online?: number;
      v14_peak_score?: number;
      lion_aggression?: string;
      honey_pot_equity_gbp?: number;
      temporal_ladder_tiers_active?: number;
      temporal_ladder_tiers_total?: number;
      stargate_12node_coherence?: number;
      shared_substrate_quotes?: number;
      fresh_venues?: string[];
      hurdle_cleared_target_count?: number;
      top_calibrated_target?: {
        venue: string;
        symbol: string;
        side: string;
        calibrated_confidence: number;
        expected_net_edge_pct: number;
        layer_support_count: number;
        w_now: number;
        supporting_layers?: string[];
      } | null;
    };
    layers?: Record<
      string,
      {
        active?: boolean;
        calibrated?: boolean;
        error?: string;
        provincial_squad?: Record<
          string,
          {
            codename: string;
            name: string;
            nickname: string;
            province: string;
            venue: string;
            specialty: string;
            online: boolean;
            quotes_watched: number;
            qualified_ducks: number;
            top_target: string | null;
          }
        >;
        [k: string]: unknown;
      }
    >;
    calibrated_consensus_targets?: Array<{
      venue: string;
      symbol: string;
      side: string;
      calibrated_confidence: number;
      agreement_ratio: number;
      layer_support_count: number;
      expected_net_edge_pct: number;
      w_now: number;
      clears_frontier_hurdle: boolean;
      supporting_layers?: string[];
    }>;
  } | null;
  nexus_earth_codex_mesh?: {
    schema_version?: string;
    generated_at?: string;
    elapsed_sec?: number;
    truth_status?: string;
    generated_values?: boolean;
    zero_duplicate_api_calls?: boolean;
    orders_placed?: number;
    execution_authority?: string;
    prime_seal?: string;
    receipt_sha256?: string;
    summary?: {
      layers_online?: number;
      layers_total?: number;
      layers_calibrated?: number;
      nexus_codex_coherence?: number;
      harmonic_nexus_gamma?: number;
      observatory_coherence?: number;
      aca_gate_status?: string;
      ping_pong_gamma_hat?: number;
      prime_concordance_10_9_1?: number;
      calm_index?: number;
      compiled_codex_hz?: number;
      active_sacred_symbol?: string;
      active_rune?: string;
      chronicle_chain_verified?: boolean;
      chronicle_sequence?: number;
      vv_gates_passed?: number;
      vv_gates_total?: number;
      vv_acceptance_pass_ratio?: number;
      vv_verdict?: string;
      immune_health_score?: number;
      geopolitical_shock_alert?: boolean;
      underwater_bleeding_guard?: boolean;
      shared_substrate_quotes?: number;
      fresh_venues?: string[];
      hurdle_cleared_target_count?: number;
    };
    layers?: Record<
      string,
      {
        active?: boolean;
        calibrated?: boolean;
        error?: string;
        gates?: Array<{
          gate: string;
          doc_ref: string;
          passed: boolean;
          observed: string;
        }>;
        [k: string]: unknown;
      }
    >;
  } | null;
  global_energy_prediction_engine?: {
    schema_version?: string;
    generated_at?: string;
    elapsed_sec?: number;
    truth_status?: string;
    generated_values?: boolean;
    zero_duplicate_api_calls?: boolean;
    orders_placed?: number;
    execution_authority?: string;
    receipt_sha256?: string;
    summary?: {
      active?: boolean;
      calibrated?: boolean;
      prediction_coherence?: number;
      total_graded_predictions_tracked?: number;
      unified_probability_graded?: number;
      validated_5w_graded?: number;
      energy_flow_graded?: number;
      energy_flow_pending?: number;
      energy_flow_hit_rate?: number | null;
      energy_flow_direction_hit_rate?: number | null;
      raw_brier_score?: number;
      recalibrated_brier_score?: number;
      brier_reduction_pct?: number;
      raw_ece?: number;
      recalibrated_ece?: number;
      ece_reduction_pct?: number;
      recalibrated_brier_skill_score?: number;
      logit_temperature?: number;
      logit_bias?: number;
      cumulative_reward_score?: number;
      cycle_reward_delta?: number;
      win_streak?: number;
      best_win_streak?: number;
      total_reward_events?: number;
      total_calibration_corrections?: number;
      buckets_mapped?: number;
      corridors_mapped?: number;
      global_energy_usd?: number;
      global_pressure?: number;
      flow_regime?: string;
      dominant_inflow_bucket?: string;
      dominant_outflow_bucket?: string;
    };
    energy_flow_map?: {
      total_energy_usd?: number;
      global_pressure?: number;
      flow_regime?: string;
      nodes?: Array<{
        bucket: string;
        instruments: number;
        energy_usd: number;
        energy_share_pct: number;
        pressure: number;
        flow_state: string;
        predicted_direction_15m: string;
        calibrated_prob_15m: number;
        empirical_hit_rate: number;
        empirical_direction_hit_rate: number;
        credibility_weight: number;
        cumulative_reward: number;
      }>;
      corridors?: Array<{
        corridor: string;
        from_bucket: string;
        to_bucket: string;
        pressure_gradient: number;
        predicted_persistence_prob: number;
        graded_count: number;
        corridor_hit_rate: number | null;
        corridor_reward: number;
      }>;
    };
    cognitive_self_understanding?: {
      what_i_am_predicting?: string;
      where_global_energy_is_flowing?: string;
      where_i_was_right_and_rewarded?: string;
      where_i_was_wrong_and_recalibrated?: string;
      calibration_improvement?: string;
      top_accurate_buckets?: string[];
      recalibrated_overconfident_buckets?: string[];
      recent_cognitive_lessons?: string[];
      metacognitive_narrative?: string;
    };
  } | null;
  fluid_wave_cycle_forensics?: {
    schema_version?: string;
    generated_at?: string;
    elapsed_sec?: number;
    truth_status?: string;
    generated_values?: boolean;
    zero_duplicate_api_calls?: boolean;
    orders_placed?: number;
    execution_authority?: string;
    receipt_sha256?: string;
    summary?: {
      active?: boolean;
      calibrated?: boolean;
      gary_leckey_fluid_wave_active?: boolean;
      fluid_regime?: string;
      crypto_reynolds?: number;
      navier_stokes_flux_div?: number;
      strouhal_vortex_index?: number;
      thermal_diffusivity_mult?: number;
      cymatic_pattern?: string;
      aluminium_coherence?: number;
      dominant_fft_cycle_hours?: number;
      qgita_ftcp_active?: boolean;
      live_cycle_phase?: string;
      mean_crypto_cycle_position?: number;
      crypto_cycles_mapped?: number;
      live_swing_markers_mapped?: number;
      canonical_historical_markers?: number;
      dominant_energy_shaper?: string;
      dominant_energy_shaper_pct?: number;
      six_factor_energy_shaper_pct?: Record<string, number>;
      nearest_historical_analog?: string;
      nearest_analog_similarity?: number;
      fluid_wave_future_bias?: number;
      fake_narrative_discount?: number;
      space_weather_vol_multiplier?: number;
      institutional_flow_weight?: number;
      geopolitical_risk_haircut?: number;
      thinking_pathways_online?: string;
      thinking_pathway_coherence?: number;
      hurdle_cleared_target_count?: number;
    };
    fluid_dynamics?: {
      global_fluid_regime?: string;
      global_reynolds_index?: number;
      crypto_substrate_reynolds?: number;
      crypto_viscosity_bps?: number;
      crypto_turbulence_pct?: number;
      navier_stokes_flux_divergence?: number;
      crypto_substrate_energy_usd?: number;
      crypto_substrate_net_flow_usd?: number;
      strouhal_vortex_shedding_index?: number;
      synthetic_pump_pressure_pi?: number;
      geopolitical_macro_valve?: number;
      solar_bath_temperature_t?: number;
      thermal_diffusivity_mult?: number;
    };
    wave_dynamics?: {
      hnc_coherence_gamma?: number;
      kuramoto_phase_R?: number;
      liquid_aluminium_cymatic_pattern?: string;
      liquid_aluminium_interference_coherence?: number;
      liquid_aluminium_total_wave_energy?: number;
      liquid_aluminium_exchange_layers?: Array<{
        exchange: string;
        base_hz: number;
        effective_hz: number;
        amplitude: number;
        phase_deg: number;
        wave_energy: number;
        venue_pressure: number;
        instruments: number;
      }>;
      mean_crypto_cycle_position?: number;
      mean_dominant_fft_cycle_hours?: number;
      sacred_cycle_harmonic_alignment?: number;
      qgita_phi_ftcp_turning_score?: number;
      qgita_ftcp_active?: boolean;
    };
    crypto_cycle_highs_lows_and_markers?: {
      source?: string;
      symbols_mapped?: number;
      symbols?: Record<
        string,
        {
          symbol: string;
          cycle_high: number;
          cycle_low: number;
          current_price: number;
          cycle_range_pct: number;
          position_in_cycle_range: number;
          drawdown_from_high_pct: number;
          wave_state: string;
          dominant_fft_cycle_hours: number;
          nearest_sacred_cycle?: string | null;
          swing_marker_count: number;
          change_24h_pct?: number;
        }
      >;
    };
    six_factor_energy_shaper_pct?: Record<string, number>;
    nearest_historical_cycle_analogs?: Array<{
      marker_id: string;
      period: string;
      cycle_type: string;
      similarity_score: number;
      subsequent_forward_regime: string;
      historical_post_marker_bias: number;
      historical_post_marker_vol_mult: number;
      fake_or_swayed_narratives?: string;
      geopolitical_shapers?: string;
      space_weather_contribution?: string;
    }>;
    future_calibration?: {
      fluid_wave_future_bias?: number;
      analog_weighted_bias?: number;
      fake_narrative_discount?: number;
      space_weather_vol_multiplier?: number;
      institutional_flow_weight?: number;
      geopolitical_risk_haircut?: number;
      multi_horizon_calibration?: Record<
        string,
        {
          calibrated_directional_bias: number;
          expected_volatility_band_pct: number;
          probability_confidence_multiplier: number;
          recommended_posture: string;
        }
      >;
    };
    thinking_patterns_audit?: {
      pathways_online?: number;
      pathways_total?: number;
      thinking_pathway_coherence?: number;
      gary_leckey_fluid_wave_active?: boolean;
      pathways?: Record<
        string,
        {
          active: boolean;
          score: number;
          role: string;
        }
      >;
      deep_reasoning_chain?: string[];
    };
    calibrated_consensus_targets?: Array<{
      venue: string;
      symbol: string;
      side: string;
      calibrated_confidence: number;
      expected_move_pct: number;
      expected_net_edge_pct: number;
      hurdle_pct: number;
      clears_frontier_hurdle: boolean;
      wave_state: string;
      position_in_cycle_range: number;
      qgita_phi_ftcp_score: number;
      spoof_trap_detected: boolean;
    }>;
  } | null;
  research_solar_telemetry?: {
    generated_at?: string;
    updated_at?: number;
    truth_status?: string;
    generated_values?: boolean;
    feeds_live?: number;
    feeds_total?: number;
    orders_placed?: number;
    kp_telemetry?: {
      available?: boolean;
      noaa_kp?: number | null;
      noaa_kp_int?: number | null;
      noaa_kp_label?: string | null;
      noaa_time_tag?: string | null;
      gfz_kp?: number | null;
      gfz_status?: string | null;
      gfz_time_tag?: string | null;
      consensus_kp?: number | null;
      kp_divergence?: number | null;
    };
    goes_xrs_telemetry?: {
      available?: boolean;
      satellite?: number;
      flare_class?: string | null;
      xrsb_flux_w_m2?: number | null;
      m1_plus_flare_active?: boolean;
      electron_contaminated?: boolean;
      c_class_1d_prob_pct?: number | null;
      m_class_1d_prob_pct?: number | null;
      x_class_1d_prob_pct?: number | null;
      proton_10mev_1d_prob_pct?: number | null;
      time_tag?: string | null;
    };
    rstn_radio_telemetry?: {
      available?: boolean;
      station?: string | null;
      time_tag?: string | null;
      c_band_4995_sfu?: number | null;
      cx_interp_8450_sfu?: number | null;
      x_band_8800_sfu?: number | null;
      cx_spectral_index?: number | null;
      radio_burst_active?: boolean;
      burst_quality_flagged?: boolean;
      bands_sfu?: Record<string, number>;
    };
    gnss_roti_telemetry?: {
      available?: boolean;
      station_id?: string | null;
      hour_utc?: string | null;
      rinex_cadence?: string | null;
      roti_tecu_min?: number | null;
      max_roti_tecu_min?: number | null;
      tracked_gps_arcs?: number | null;
      scintillation_active?: boolean;
      gnss_cycle_slip_screened?: boolean;
    };
    glotec_hubs_telemetry?: {
      available?: boolean;
      time_tag?: string | null;
      hubs_sampled?: number;
      mean_hub_tec_tecu?: number | null;
      max_hub_tec_tecu?: number | null;
      max_abs_anomaly_tecu?: number | null;
      max_hub_delay_skew_ns?: number | null;
      hubs?: Record<
        string,
        {
          tec_tecu?: number | null;
          anomaly_tecu?: number | null;
          hmF2_km?: number | null;
          NmF2_m3?: number | null;
          gps_l1_group_delay_ns?: number | null;
          gps_l1_range_delay_m?: number | null;
        }
      >;
    };
    cme_donki_telemetry?: {
      available?: boolean;
      donki_cme_7d_count?: number;
      earth_directed_cme_count?: number;
      imminent_earth_cme_6h?: boolean;
      max_cme_speed_km_s?: number | null;
      nearest_arrival_eta_hours?: number | null;
      enlil_peak_wind_km_s?: number | null;
      enlil_peak_density_p_cm3?: number | null;
    };
    hnc_gate_g5?: {
      verdict?: string;
      reason?: string;
      metrics?: {
        kp_index?: number | null;
        roti_tecu_min?: number | null;
        dT_sun_K?: number | null;
        psi_sun_deg?: number | null;
        rinex_cadence?: string | null;
      };
    };
    trading_execution_guard?: {
      hnc_g5_verdict?: string;
      storm_veto_recommended?: boolean;
      ionospheric_scintillation_active?: boolean;
      solar_radio_burst_active?: boolean;
      ionospheric_slippage_buffer_bps?: number;
      recommended_volatility_buffer_mult?: number;
      bucket_probability_deltas?: Record<string, number>;
    };
  } | null;
  outer_solar_system_observatory?: {
    generated_at?: string;
    truth_status?: string;
    feeds_live?: number;
    feeds_total?: number;
    bodies_tracked?: number;
    bodies_total?: number;
    heliospheric_organism_coherence?: number | null;
    barycenter_dynamics?: {
      available?: boolean;
      sun_outside_barycenter?: boolean;
      sun_ssb_offset_solar_radii?: number | null;
      sun_ssb_offset_km?: number | null;
      sun_ssb_offset_au?: number | null;
      sun_ssb_speed_m_s?: number | null;
      outer_planets_angular_momentum_share_pct?: number | null;
      outer_giants_solar_tidal_index_1e18_s2?: number | null;
      angular_momentum_share_pct_by_planet?: Record<string, number>;
    };
    bodies?: Record<
      string,
      {
        naif_id?: string;
        zone?: string;
        r_helio_au?: number;
        r_ssb_au?: number;
        v_helio_km_s?: number;
        helio_ecliptic_lon_deg?: number;
        helio_ecliptic_lat_deg?: number;
        delta_earth_au?: number | null;
        one_way_light_min?: number | null;
        round_trip_light_hours?: number | null;
        solar_elongation_deg?: number | null;
        radial_doppler_km_s?: number | null;
        scaled_solar_wind_pressure_npa?: number | null;
        solar_wind_lag_from_1au_days?: number | null;
        osculating_period_days?: number | null;
        osculating_eccentricity?: number | null;
      }
    >;
    synodic_harmonics?: {
      full_planetary_kuramoto_R?: number | null;
      outer_giants_kuramoto_R?: number | null;
      outer_pair_separations_deg?: Record<string, number>;
      active_outer_aspects?: Array<{
        pair: string;
        aspect: string;
        separation_deg: number;
        orb_deg: number;
      }>;
    };
    jupiter_radio_window?: {
      available?: boolean;
      delta_earth_au?: number | null;
      one_way_light_min?: number | null;
      solar_elongation_deg?: number | null;
      opposition_radio_favorability?: number | null;
      solar_wind_lag_days?: number | null;
    };
    dsn_telemetry?: {
      available?: boolean;
      active_links_count?: number;
      outer_spacecraft_links_count?: number;
      active_links?: Array<{
        complex: string;
        dish: string;
        spacecraft: string;
        is_outer_or_deep_space?: boolean;
        rtlt_s?: number | null;
        downlinks?: Array<{
          band?: string;
          data_rate_bps?: number;
          power_dbm?: number;
          signal_type?: string;
        }>;
      }>;
    };
    small_bodies?: {
      available?: boolean;
      close_approaches_60d_count?: number;
      recent_fireballs_count?: number;
      max_fireball_impact_kt?: number | null;
      closest_approach?: {
        designation?: string;
        close_approach_utc?: string;
        dist_lunar?: number;
        v_rel_km_s?: number;
      } | null;
    };
  } | null;
  solar_system_harmonic_synthesis?: {
    generated_at?: string;
    truth_status?: string;
    feeds_live?: number;
    feeds_total?: number;
    planetary_harmonic_organism_coherence?: number | null;
    pefc_layer1_phi_substrate?: {
      phi_squared_bridge?: {
        nist_h21cm_hz?: number;
        bridge_hz?: number;
        f_seed_hz?: number;
        n_bridge_integer?: number;
        error_hz?: number;
        error_ppb?: number;
        wow_signal_mhz?: number;
        wow_doppler_offset_khz?: number;
        wow_3i_atlas_sep_deg?: number;
        bodies_in_sagittarius_corridor_30deg?: Array<{ body: string; sep_from_wow_deg: number }>;
        body_doppler_h21_map?: Record<
          string,
          {
            doppler_h21_hz?: number;
            doppler_shift_khz?: number;
            radial_doppler_km_s?: number;
            sep_from_wow_deg?: number;
          }
        >;
      };
      planetary_cosmic_octave?: {
        planets_mapped?: number;
        mean_orbital_resonance_precision?: number;
        venus_earth_pentagram_alignment?: number;
        orbital_resonances?: Array<{
          pair: string;
          resonance: string;
          observed_period_ratio: number;
          target_ratio: number;
          error_pct: number;
          precision_score: number;
        }>;
        cosmic_octave_bodies?: Record<
          string,
          {
            cousto_octave_hz?: number;
            period_days?: number;
            octave_shift_k?: number;
            nearest_phi_power?: string;
            ratio_to_432_hz?: number;
            ratio_to_528_422_hz?: number;
          }
        >;
      };
    };
    pefc_layer2_coherence_dynamics?: {
      psi_t?: number;
      psi_prev?: number;
      purity_P_t?: number;
      resonance_r_t?: number;
      structuring_index_kappa_t?: number;
      constraint_lambda_t?: number;
      planetary_harmonic_organism_coherence?: number;
      steps?: number;
    };
    pefc_layer3_astronomical_forcing?: {
      available?: boolean;
      catalog_objects_scored?: number;
      sentry_objects_scanned?: number;
      phi_power_2pct_cluster_count?: number;
      dark_comets_on_sentry_count?: number;
      dark_comets_on_sentry_watch?: Array<{
        designation: string;
        eccentricity?: number;
        impact_probability?: number;
        impact_range?: string;
        palermo_cum?: number;
      }>;
    };
    pefc_layer4_organism_output?: {
      published?: boolean;
      topics_published?: string[];
      lambda_subfield?: {
        coherence_gamma?: number;
        consciousness_level?: string;
        consciousness_psi?: number;
        lambda_t?: number;
        symbolic_life_score?: number;
      };
    };
    research_corpus_provenance?: Array<{
      title: string;
      doi?: string;
      repo_path?: string;
      role?: string;
    }>;
  } | null;
  dr_auris_7b_state?: {
    generated_at?: string;
    available?: boolean;
    truth_status?: string;
    auris_7b_coherence?: number | null;
    inference_status?: string;
    borrowed_model_fallback?: boolean;
    action_gate_passed?: boolean;
    panel_grounded_inputs?: number;
    cited_source_ids?: string[];
    orders_placed?: number;
    aureon_7b_checkpoint?: {
      model_name?: string;
      repo_id?: string;
      revision?: string;
      parameters?: number;
      vocab_size?: number;
      vocab_verified?: boolean;
      merges_count?: number;
      weight_size_gb?: number;
      weight_sha256?: string;
      tokenizer_sha256?: string;
      hf_config_cached?: boolean;
    };
    throne_state?: {
      data_available?: boolean;
      data_status?: string;
      advisory?: string;
      gate_open?: boolean;
      kp_index?: number | null;
      gfz_kp_index?: number | null;
      consensus_kp_index?: number | null;
      kp_divergence?: number | null;
      schumann_hz?: number | null;
      earth_blessing?: number | null;
      coherence_gamma?: number | null;
      consciousness_psi?: number | null;
      consciousness_level?: string | null;
      receipt_id?: string | null;
      sources_live?: string[];
      sources_unavailable?: string[];
      alignment_details?: Record<string, number>;
    };
    solar_kp_calibration?: {
      noaa_kp?: number | null;
      gfz_kp?: number | null;
      consensus_kp?: number | null;
      kp_divergence?: number | null;
      throne_kp?: number | null;
      parity_delta?: number | null;
      noaa_time_tag?: string | null;
    };
    colony?: {
      magnification?: number;
      baton_holder?: string;
      checkpoint?: string;
      assignments?: Array<{
        auris_node: string;
        module: string;
        topic: string;
        generation: number;
      }>;
    };
    organism_gears?: {
      all_engaged?: boolean;
      all_turned?: boolean;
      authority?: string;
      phase?: string;
      gears?: Array<{
        name: string;
        turned?: boolean;
        engaged?: boolean;
        available?: boolean;
        coherence?: number;
        coherence_verdict?: string;
        consensus?: string;
        agreeing?: number;
        total?: number;
        blocker?: string | null;
      }>;
    };
    voice_filter?: {
      accepted?: boolean;
      auris?: {
        agreeing?: number;
        confidence?: number;
        consensus?: string;
        lighthouse_cleared?: boolean;
        votes?: Array<{
          node: string;
          verdict: string;
          confidence: number;
          reasoning: string;
        }>;
      };
    };
    tokenizer_stream?: {
      vocab_size?: number;
      token_count?: number;
      unique_tokens?: number;
      empirical_entropy_nats?: number;
      uniform_entropy_nats?: number;
      entropy_ratio_to_uniform?: number;
      top_token_share?: number;
      token_ids_sha256?: string;
    };
    endpoint_probe?: {
      base_url?: string;
      model?: string;
      reachable?: boolean;
      route_valid?: boolean;
      host_ram_gb?: number;
      weight_size_gb?: number;
      probe_error?: string | null;
    };
  } | null;
  tandem_cognitive_nexus?: {
    generated_at?: string;
    available?: boolean;
    truth_status?: string;
    active_organs_count?: number;
    total_organs_evaluated?: number;
    active_tiers_count?: number;
    kuramoto_r?: number | null;
    tandem_coherence?: number | null;
    mean_organ_coherence?: number | null;
    phase_dispersion_rad?: number | null;
    tier_coherences?: Record<string, number>;
    organ_coherences?: Record<string, number>;
    tiers?: Record<string, Record<string, Record<string, unknown>>>;
    field_producers?: {
      intended_count?: number;
      live_count?: number;
      live_sources?: string[];
      dark_sources?: string[];
    };
    blended_field?: {
      available?: boolean;
      coherence_gamma?: number;
      contributors?: number;
      divergence?: number;
      symbolic_life_score?: number;
    };
    nexus_lambda?: {
      coherence_gamma?: number;
      consciousness_level?: string;
      consciousness_psi?: number;
      lambda_t?: number;
      symbolic_life_score?: number;
    };
    unified_kp_calibration?: {
      available?: boolean;
      noaa_kp?: number | null;
      gfz_kp?: number | null;
      consensus_kp?: number | null;
      kp_divergence?: number | null;
      kp_label?: string | null;
      noaa_time_tag?: string | null;
      solar_wind_speed_km_s?: number | null;
      solar_wind_density_p_cm3?: number | null;
      source?: string | null;
    };
  } | null;
  metacognition_calibration?: {
    generated_at?: string | null;
    updated_at?: number | null;
    unified_solar_planetary_calibration?: {
      available?: boolean;
      kp_index?: number | null;
      estimated_kp?: number | null;
      noaa_kp?: number | null;
      gfz_kp?: number | null;
      consensus_kp?: number | null;
      kp_divergence?: number | null;
      kp_label?: string | null;
      noaa_time_tag?: string | null;
      solar_wind_speed_km_s?: number | null;
      solar_wind_density_p_cm3?: number | null;
      calibration_score?: number | null;
      source?: string | null;
    } | null;
    queen_metacognition_5w?: {
      cycle?: number;
      what_action?: string;
      coherence_gamma?: number;
      consciousness_psi?: number;
      why_dominant_nodes?: string[];
      weakest_nodes?: string[];
      what_worked_strong_signals?: string[];
      what_failed_weak_signals?: string[];
      what_next_guidance?: string[];
      reasoning_summary?: string;
    } | null;
    seer?: {
      grade?: string | null;
      unified_score?: number | null;
      action?: string | null;
      tactical_mode?: string | null;
      dominant_rune?: string | null;
      maeshowe_gamma?: number | null;
    } | null;
    lyra?: {
      grade?: string | null;
      unified_score?: number | null;
      action?: string | null;
      emotional_frequency_hz?: number | null;
      emotional_zone?: string | null;
      cymatics_pattern?: string | null;
    } | null;
    quadrumvirate?: {
      passed?: boolean | null;
      consensus_action?: string | null;
      alignment_score?: number | null;
      active_controller?: string | null;
    } | null;
  } | null;
  unified_kp_parity?: {
    available?: boolean;
    canonical_noaa_kp?: number | null;
    canonical_noaa_label?: string | null;
    canonical_noaa_time_tag?: string | null;
    canonical_gfz_kp?: number | null;
    canonical_gfz_time_tag?: string | null;
    canonical_gfz_status?: string | null;
    consensus_kp?: number | null;
    kp_divergence?: number | null;
    max_subsystem_spread?: number | null;
    subsystems_reporting?: number;
    subsystems_total?: number;
    parity_status?: string;
    solar_wind_speed_km_s?: number | null;
    solar_wind_density_p_cm3?: number | null;
    xray_flux_w_m2?: number | null;
    phi_clock_phase?: number | null;
    lunar_illumination?: number | null;
    planetary_harmonic_index?: number | null;
    subsystems?: Array<{
      subsystem: string;
      kp: number | null;
      kp_label: string | null;
      gfz_kp: number | null;
      time_tag: string | null;
      source: string;
    }>;
  } | null;
}

export function useFrontierFullCoverage(pollMs = 15000) {
  const [data, setData] = useState<FrontierFullCoveragePayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [lastFetchedAt, setLastFetchedAt] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const res = await fetch('/api/frontier/full-coverage', { cache: 'no-store' });
      if (res.ok) {
        const json = (await res.json()) as FrontierFullCoveragePayload;
        setData(json);
        setLastFetchedAt(new Date().toISOString());
      }
    } catch {
      // keep previous snapshot on transient hiccup
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
    const id = window.setInterval(() => void refresh(), pollMs);
    return () => window.clearInterval(id);
  }, [refresh, pollMs]);

  return { data, loading, lastFetchedAt, refresh };
}
