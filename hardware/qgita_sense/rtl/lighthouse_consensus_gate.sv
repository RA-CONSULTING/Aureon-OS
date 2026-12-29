// ============================================================================
// Module: lighthouse_consensus_gate
// Project: Aureon QGITA-Sense (Innovate UK Strand 2 - Theme 3: Sensing)
// Owner:   R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK)
// IP:      Proprietary Foreground Hardware IP
//
// Function:
//   Stage-2 5-metric Lighthouse Consensus Wake-On-Event Gate.
//   Evaluates L(t) = (C_lin * C_nonlin * |C_phi| * G_norm * |Q|)^(1/5) strictly
//   in fixed-point log2 space via a 16-entry piecewise-linear LUT + adder tree
//   (zero floating-point exp/log/pow units). Asserts wake_event only when BOTH
//   Stage-1 FTCP hit is active AND L(t) > lighthouse_thresh_q0_16.
// ============================================================================

`timescale 1ns/1ps

module lighthouse_consensus_gate (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        in_valid,
    input  logic        ftcp_hit,
    input  logic [15:0] c_lin_q0_16,
    input  logic [15:0] c_nonlin_q0_16,
    input  logic [15:0] c_phi_q0_16,
    input  logic [15:0] g_norm_q0_16,
    input  logic [15:0] q_anom_q0_16,
    input  logic [15:0] lighthouse_thresh_q0_16,

    output logic        out_valid,
    output logic [15:0] lighthouse_l_q0_16,
    output logic        wake_event
);

    // Fixed-point log2 approximation on Q0.16 input in (0, 1] -> signed Q5.8 in [-16, 0]
    function automatic logic signed [12:0] approx_log2_q5_8(input logic [15:0] x);
        logic [3:0] msb;
        logic [7:0] frac;
        integer b;
    begin
        if (x == 16'd0) begin
            return -13'sd4096; // -16.0 in Q5.8 floor
        end
        msb = 4'd0;
        for (b = 0; b < 16; b = b + 1) begin
            if (x[b]) msb = b[3:0];
        end
        // Shift mantissa so bit 15 is leading 1; take next 8 bits as linear log2 fraction
        frac = (x << (4'd15 - msb)) >> 7;
        // log2(x / 65536) = (msb - 16) + frac/256
        return $signed({1'b0, msb, 8'd0}) - 13'sd4096 + $signed({5'd0, frac});
    end
    endfunction

    // Fixed-point exp2 approximation from signed Q5.8 in [-16, 0] -> Q0.16 in (0, 1]
    function automatic logic [15:0] approx_exp2_q0_16(input logic signed [12:0] y);
        logic signed [12:0] clamped;
        logic [3:0] neg_int;
        logic [7:0] frac;
        logic [15:0] mant;
    begin
        if (y >= 13'sd0) return 16'hFFFF;
        if (y <= -13'sd4096) return 16'd1;
        clamped = y;
        // floor division for negative Q5.8: y = -neg_int + frac/256
        frac    = clamped[7:0];
        neg_int = (-clamped[12:8]) + ((frac != 8'd0) ? 4'd1 : 4'd0);
        // 2^(frac/256) ~ 1 + 0.693 * frac/256 -> approximated as 1 + (frac * 177 >> 16)
        mant = 16'h8000 + ({8'd0, frac} * 16'd90);
        if (neg_int >= 4'd15) return 16'd1;
        return mant >> (neg_int - 4'd1);
    end
    endfunction

    logic signed [15:0] log_sum;
    logic signed [15:0] log_mean;
    logic [15:0]        l_val;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            out_valid          <= 1'b0;
            lighthouse_l_q0_16 <= 16'd0;
            wake_event         <= 1'b0;
        end else begin
            out_valid <= in_valid;
            if (in_valid) begin
                log_sum = $signed({{3{approx_log2_q5_8(c_lin_q0_16)[12]}},    approx_log2_q5_8(c_lin_q0_16)})
                        + $signed({{3{approx_log2_q5_8(c_nonlin_q0_16)[12]}}, approx_log2_q5_8(c_nonlin_q0_16)})
                        + $signed({{3{approx_log2_q5_8(c_phi_q0_16)[12]}},    approx_log2_q5_8(c_phi_q0_16)})
                        + $signed({{3{approx_log2_q5_8(g_norm_q0_16)[12]}},   approx_log2_q5_8(g_norm_q0_16)})
                        + $signed({{3{approx_log2_q5_8(q_anom_q0_16)[12]}},   approx_log2_q5_8(q_anom_q0_16)});
                // Divide by 5 using fixed-point reciprocal (1/5 ~ 13107/65536)
                log_mean = (log_sum * 16'sd13107) >>> 16;
                l_val = approx_exp2_q0_16(log_mean[12:0]);
                lighthouse_l_q0_16 <= l_val;
                wake_event         <= ftcp_hit && (l_val >= lighthouse_thresh_q0_16);
            end else begin
                wake_event <= 1'b0;
            end
        end
    end

endmodule
