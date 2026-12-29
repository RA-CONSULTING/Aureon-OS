// ============================================================================
// Module: qgita_jump_discriminator
// Project: Aureon-NL QGITA-Readout (Comp. 2609 - UK-NL Quantum Technology 2026)
// Owner:   R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK)
// IP:      Proprietary UK Foreground Hardware IP
//
// Function:
//   Real-time Fibonacci-spaced trajectory curvature discriminator for dispersive
//   superconducting/spin qubit readout. Monitors partial IQ projections at
//   Fibonacci tap intervals (F_k = {2, 3, 5, 8, 13, 21} slices) to detect
//   mid-readout |1> -> |0> T1 relaxation jumps, preserving initial-state |1>
//   assignment and raising single-shot readout fidelity without off-chip latency.
// ============================================================================

`timescale 1ns/1ps

module qgita_jump_discriminator (
    input  logic               clk,
    input  logic               rst_n,
    input  logic               meas_start,
    input  logic               partial_valid,
    input  logic signed [31:0] partial_proj,
    input  logic               demod_done,
    input  logic signed [31:0] final_proj,
    input  logic signed [31:0] state_thresh,
    input  logic signed [31:0] jump_slope_thresh,

    output logic               result_valid,
    output logic               qubit_state_bit,
    output logic               t1_jump_detected
);

    logic signed [31:0] hist [0:31];
    logic [4:0]         slice_idx;
    logic               early_high_seen;
    logic               jump_flagged;
    logic signed [31:0] early_slope;
    logic signed [31:0] late_slope;
    logic signed [31:0] curvature;
    integer i;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            slice_idx        <= 5'd0;
            early_high_seen  <= 1'b0;
            jump_flagged     <= 1'b0;
            result_valid     <= 1'b0;
            qubit_state_bit  <= 1'b0;
            t1_jump_detected <= 1'b0;
            for (i = 0; i < 32; i = i + 1) hist[i] <= 32'sd0;
        end else begin
            result_valid <= 1'b0;
            if (meas_start) begin
                slice_idx        <= 5'd0;
                early_high_seen  <= 1'b0;
                jump_flagged     <= 1'b0;
                t1_jump_detected <= 1'b0;
            end else if (partial_valid) begin
                hist[slice_idx] <= partial_proj;
                // Check Fibonacci-spaced early/mid trajectory inflection at slice 8 (F={3,5,8}) and 13 (F={5,8,13})
                if (slice_idx == 5'd8) begin
                    early_slope = hist[5] - hist[3];
                    late_slope  = partial_proj - hist[5];
                    curvature   = early_slope - late_slope;
                    if ((hist[3] > (state_thresh >>> 2)) && (curvature > jump_slope_thresh)) begin
                        early_high_seen <= 1'b1;
                        jump_flagged    <= 1'b1;
                    end
                end else if (slice_idx == 5'd13) begin
                    early_slope = hist[8] - hist[5];
                    late_slope  = partial_proj - hist[8];
                    curvature   = early_slope - late_slope;
                    if ((hist[5] > (state_thresh >>> 1)) && (curvature > jump_slope_thresh)) begin
                        early_high_seen <= 1'b1;
                        jump_flagged    <= 1'b1;
                    end
                end
                if (slice_idx < 5'd31) slice_idx <= slice_idx + 5'd1;
            end else if (demod_done) begin
                result_valid     <= 1'b1;
                t1_jump_detected <= jump_flagged;
                // Assign |1> if final projection exceeds threshold OR an authenticated |1>->|0> T1 jump occurred
                qubit_state_bit  <= (final_proj >= state_thresh) || (jump_flagged && early_high_seen);
            end
        end
    end

endmodule
