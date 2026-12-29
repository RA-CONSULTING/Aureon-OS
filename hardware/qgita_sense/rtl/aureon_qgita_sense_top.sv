// ============================================================================
// Module: aureon_qgita_sense_top
// Project: Aureon QGITA-Sense (Innovate UK Strand 2 - Theme 3: Sensing)
// Owner:   R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK)
// IP:      Proprietary Foreground Hardware IP
//
// Function:
//   Top-level 3-layer deterministic wake-on-event edge AI sensor module:
//     1. qgita_fib_lattice_filter  (Stage-1 Fibonacci-Time-Lattice FTCP)
//     2. lighthouse_consensus_gate (Stage-2 5-Metric Log-Domain Consensus)
//     3. sense_event_governor_fsm  (Fail-Closed Clock-Gating & Integrity FSM)
// ============================================================================

`timescale 1ns/1ps

module aureon_qgita_sense_top (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        sample_valid,
    input  logic signed [15:0] sample_in_q4_12,
    input  logic [15:0] bend_thresh_q4_12,
    input  logic [15:0] c_lin_q0_16,
    input  logic [15:0] c_nonlin_q0_16,
    input  logic [15:0] c_phi_q0_16,
    input  logic [15:0] q_anom_q0_16,
    input  logic [15:0] lighthouse_thresh_q0_16,
    input  logic        adc_saturated_fault,
    input  logic        supply_droop_fault,
    input  logic        cls_done,
    input  logic        clear_fault,

    output logic        cls_clk_en,
    output logic        fail_closed_halt,
    output logic [3:0]  fault_code,
    output logic [15:0] lighthouse_l_q0_16,
    output logic [15:0] max_g_eff_q8_8,
    output logic [31:0] total_frames,
    output logic [31:0] woken_frames
);

    logic        s1_valid;
    logic        s1_ftcp_hit;
    logic [2:0]  s1_knot_idx;
    logic signed [15:0] s1_bend;
    logic        s2_valid;
    logic        s2_wake_event;
    logic [15:0] g_norm_q0_16;

    // Saturating map from g_eff Q8.8 to Q0.16 (tanh(g/3) piecewise clamp)
    assign g_norm_q0_16 = (max_g_eff_q8_8 >= 16'd768) ? 16'hFFFF : (max_g_eff_q8_8 * 16'd85);

    qgita_fib_lattice_filter u_stage1 (
        .clk               (clk),
        .rst_n             (rst_n),
        .sample_valid      (sample_valid),
        .sample_in         (sample_in_q4_12),
        .bend_thresh_q4_12 (bend_thresh_q4_12),
        .out_valid         (s1_valid),
        .ftcp_hit          (s1_ftcp_hit),
        .best_knot_idx     (s1_knot_idx),
        .max_g_eff_q8_8    (max_g_eff_q8_8),
        .max_bend_q4_12    (s1_bend)
    );

    lighthouse_consensus_gate u_stage2 (
        .clk                     (clk),
        .rst_n                   (rst_n),
        .in_valid                (s1_valid),
        .ftcp_hit                (s1_ftcp_hit),
        .c_lin_q0_16             (c_lin_q0_16),
        .c_nonlin_q0_16          (c_nonlin_q0_16),
        .c_phi_q0_16             (c_phi_q0_16),
        .g_norm_q0_16            (g_norm_q0_16),
        .q_anom_q0_16            (q_anom_q0_16),
        .lighthouse_thresh_q0_16 (lighthouse_thresh_q0_16),
        .out_valid               (s2_valid),
        .lighthouse_l_q0_16      (lighthouse_l_q0_16),
        .wake_event              (s2_wake_event)
    );

    sense_event_governor_fsm u_stage3 (
        .clk                 (clk),
        .rst_n               (rst_n),
        .sensor_valid        (sample_valid),
        .wake_req            (s2_valid && s2_wake_event),
        .adc_saturated_fault (adc_saturated_fault),
        .supply_droop_fault  (supply_droop_fault),
        .cls_done            (cls_done),
        .clear_fault         (clear_fault),
        .cls_clk_en          (cls_clk_en),
        .fail_closed_halt    (fail_closed_halt),
        .fault_code          (fault_code),
        .total_frames        (total_frames),
        .woken_frames        (woken_frames)
    );

endmodule
