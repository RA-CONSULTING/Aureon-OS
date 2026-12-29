// ============================================================================
// Module: aureon_nl_quantum_readout_top
// Project: Aureon-NL QGITA-Readout (Comp. 2609 - UK-NL Quantum Technology 2026)
// Owner:   R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK)
// IP:      Proprietary UK Foreground Hardware IP
// ============================================================================

`timescale 1ns/1ps

module aureon_nl_quantum_readout_top (
    input  logic               clk,
    input  logic               rst_n,
    input  logic               meas_start,
    input  logic               sample_valid,
    input  logic signed [15:0] adc_i_q1_15,
    input  logic signed [15:0] adc_q_q1_15,
    input  logic signed [15:0] weight_i_q1_15,
    input  logic signed [15:0] weight_q_q1_15,
    input  logic [9:0]         window_len,
    input  logic signed [31:0] state_thresh,
    input  logic signed [31:0] jump_slope_thresh,
    input  logic               rf_overdrive_fault,
    input  logic               cryo_thermal_fault,
    input  logic               clear_fault,

    output logic               result_valid,
    output logic               qubit_state_bit,
    output logic               t1_jump_detected,
    output logic               reset_pulse_trig,
    output logic               rf_drive_enable,
    output logic               fail_closed_halt,
    output logic [2:0]         fault_code,
    output logic [31:0]        shots_completed,
    output logic [31:0]        conditional_resets
);

    logic               partial_valid;
    logic signed [31:0] partial_proj;
    logic               demod_done;
    logic signed [31:0] final_proj;

    iq_matched_demodulator u_demod (
        .clk               (clk),
        .rst_n             (rst_n),
        .meas_start        (meas_start),
        .sample_valid      (sample_valid),
        .adc_i_q1_15       (adc_i_q1_15),
        .adc_q_q1_15       (adc_q_q1_15),
        .weight_i_q1_15    (weight_i_q1_15),
        .weight_q_q1_15    (weight_q_q1_15),
        .window_len        (window_len),
        .partial_valid     (partial_valid),
        .partial_proj_q8_24(partial_proj),
        .done              (demod_done),
        .final_proj_q8_24  (final_proj)
    );

    qgita_jump_discriminator u_disc (
        .clk               (clk),
        .rst_n             (rst_n),
        .meas_start        (meas_start),
        .partial_valid     (partial_valid),
        .partial_proj      (partial_proj),
        .demod_done        (demod_done),
        .final_proj        (final_proj),
        .state_thresh      (state_thresh),
        .jump_slope_thresh (jump_slope_thresh),
        .result_valid      (result_valid),
        .qubit_state_bit   (qubit_state_bit),
        .t1_jump_detected  (t1_jump_detected)
    );

    deterministic_syndrome_fsm u_fsm (
        .clk                (clk),
        .rst_n              (rst_n),
        .meas_start         (meas_start),
        .result_valid       (result_valid),
        .qubit_state_bit    (qubit_state_bit),
        .rf_overdrive_fault (rf_overdrive_fault),
        .cryo_thermal_fault (cryo_thermal_fault),
        .clear_fault        (clear_fault),
        .reset_pulse_trig   (reset_pulse_trig),
        .rf_drive_enable    (rf_drive_enable),
        .fail_closed_halt   (fail_closed_halt),
        .fault_code         (fault_code),
        .shots_completed    (shots_completed),
        .conditional_resets (conditional_resets)
    );

endmodule
