// ============================================================================
// Module: iq_matched_demodulator
// Project: Aureon-NL QGITA-Readout (Comp. 2609 - UK-NL Quantum Technology 2026)
// Owner:   R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK)
// IP:      Proprietary UK Foreground Hardware IP
//
// Function:
//   Fixed-point Q1.15 streaming dispersive qubit readout IQ matched-filter
//   demodulator. Integrates complex I/Q ADC samples weighted by optimal
//   envelope weights w_I[n], w_Q[n] over N_SAMPLES (up to 512 cycles @ 500 MHz
//   = 1.024 us window) while exposing running partial integrals every 32 ns
//   for real-time T1 quantum-jump trajectory discrimination.
// ============================================================================

`timescale 1ns/1ps

module iq_matched_demodulator #(
    parameter int DATA_W = 16
) (
    input  logic                    clk,
    input  logic                    rst_n,
    input  logic                    meas_start,
    input  logic                    sample_valid,
    input  logic signed [DATA_W-1:0] adc_i_q1_15,
    input  logic signed [DATA_W-1:0] adc_q_q1_15,
    input  logic signed [DATA_W-1:0] weight_i_q1_15,
    input  logic signed [DATA_W-1:0] weight_q_q1_15,
    input  logic        [9:0]       window_len,

    output logic                    partial_valid,
    output logic signed [31:0]      partial_proj_q8_24,
    output logic                    done,
    output logic signed [31:0]      final_proj_q8_24
);

    logic        active;
    logic [9:0]  cnt;
    logic signed [47:0] acc_i;
    logic signed [47:0] acc_q;
    logic signed [31:0] prod_i;
    logic signed [31:0] prod_q;

    always_comb begin
        prod_i = adc_i_q1_15 * weight_i_q1_15;
        prod_q = adc_q_q1_15 * weight_q_q1_15;
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            active           <= 1'b0;
            cnt              <= 10'd0;
            acc_i            <= 48'sd0;
            acc_q            <= 48'sd0;
            partial_valid    <= 1'b0;
            partial_proj_q8_24 <= 32'sd0;
            done             <= 1'b0;
            final_proj_q8_24 <= 32'sd0;
        end else begin
            partial_valid <= 1'b0;
            done          <= 1'b0;

            if (meas_start) begin
                active <= 1'b1;
                cnt    <= 10'd0;
                acc_i  <= 48'sd0;
                acc_q  <= 48'sd0;
            end else if (active && sample_valid) begin
                acc_i <= acc_i + {{16{prod_i[31]}}, prod_i};
                acc_q <= acc_q + {{16{prod_q[31]}}, prod_q};
                cnt   <= cnt + 10'd1;

                // Emit running trajectory projection every 16 samples (32 ns @ 500 MHz)
                if (cnt[3:0] == 4'hF) begin
                    partial_valid      <= 1'b1;
                    partial_proj_q8_24 <= (acc_i[37:6] + acc_q[37:6]);
                end

                if (cnt + 10'd1 >= window_len) begin
                    active           <= 1'b0;
                    done             <= 1'b1;
                    final_proj_q8_24 <= (acc_i[37:6] + acc_q[37:6]);
                end
            end
        end
    end

endmodule
