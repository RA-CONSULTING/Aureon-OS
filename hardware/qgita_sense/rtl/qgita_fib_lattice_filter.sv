// ============================================================================
// Module: qgita_fib_lattice_filter
// Project: Aureon QGITA-Sense (Innovate UK Strand 2 - Theme 3: Sensing)
// Owner:   R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK)
// IP:      Proprietary Foreground Hardware IP
//
// Function:
//   Multiplier-light fixed-point Stage-1 Fibonacci-Tightened Curvature Point
//   (FTCP) streaming engine over a 96-sample on-chip SRAM ring buffer.
//   Evaluates golden-ratio-eligible Fibonacci knot triples (F_{k-1}, F_k, F_{k+1})
//   for k in {5, 6, 7, 8, 9} where |r_k - phi^-1| <= 0.05:
//     k=5: (3, 5, 8)    w = 2/5  = 0.4000, phi_match = 0.6393
//     k=6: (5, 8, 13)   w = 3/8  = 0.3750, phi_match = 0.6393
//     k=7: (8, 13, 21)  w = 5/13 = 0.3846, phi_match = 0.6393
//     k=8: (13, 21, 34) w = 8/21 = 0.3810, phi_match = 0.9613
//     k=9: (21, 34, 55) w = 13/34= 0.3824, phi_match = 0.9420
//   Zero off-chip DRAM traffic; zero runtime divisions (Q0.16 reciprocal LUT).
// ============================================================================

`timescale 1ns/1ps

module qgita_fib_lattice_filter #(
    parameter int RING_DEPTH = 96,
    parameter int DATA_W     = 16   // Signed Q4.12 sensor sample
) (
    input  logic                    clk,
    input  logic                    rst_n,
    input  logic                    sample_valid,
    input  logic signed [DATA_W-1:0] sample_in,
    input  logic        [15:0]      bend_thresh_q4_12,

    output logic                    out_valid,
    output logic                    ftcp_hit,
    output logic        [2:0]       best_knot_idx,
    output logic        [15:0]      max_g_eff_q8_8,
    output logic signed [15:0]      max_bend_q4_12
);

    // On-chip SRAM ring buffer (96 x 16-bit = 192 bytes)
    logic signed [DATA_W-1:0] ring [0:RING_DEPTH-1];
    logic [6:0] wr_ptr;
    logic [7:0] sample_count;

    // Precomputed Q0.16 linear chord interpolation weights w = (F_k - F_{k-1}) / (F_{k+1} - F_{k-1})
    // and Q0.16 golden-ratio match factors (1 - |r_k - phi^-1|/0.05)
    localparam int unsigned W_K5 = 16'd26214; // 2/5  = 0.40000
    localparam int unsigned W_K6 = 16'd24576; // 3/8  = 0.37500
    localparam int unsigned W_K7 = 16'd25206; // 5/13 = 0.38462
    localparam int unsigned W_K8 = 16'd24966; // 8/21 = 0.38095
    localparam int unsigned W_K9 = 16'd25058; // 13/34= 0.38235

    // Exact Q0.16 phi_match weights matching aureon.wisdom.aureon_qgita_framework
    // r_k = (F_{k-1}-F_{k-2}) / (F_k-F_{k-1})
    // k=5: r=1/2=0.500 -> outside eps=0.05? Note in framework F=[0,1,1,2,3,5,8,13,21,34,55,89]
    // k=6: F=(3,5,8), r=2/3=0.6667, |r-0.6180|=0.0486 <= 0.05 -> phi_match=0.0273 (1788)
    // k=7: F=(5,8,13), r=3/5=0.6000, |r-0.6180|=0.0180 <= 0.05 -> phi_match=0.6393 (41898)
    // k=8: F=(8,13,21), r=5/8=0.6250, |r-0.6180|=0.0070 <= 0.05 -> phi_match=0.8607 (56406)
    // k=9: F=(13,21,34), r=8/13=0.6154, |r-0.6180|=0.0026 <= 0.05 -> phi_match=0.9470 (62064)
    // k=10: F=(21,34,55), r=13/21=0.6190, |r-0.6180|=0.0010 <= 0.05 -> phi_match=0.9797 (64207)
    localparam int unsigned PM_K6  = 16'd1788;
    localparam int unsigned PM_K7  = 16'd41898;
    localparam int unsigned PM_K8  = 16'd56406;
    localparam int unsigned PM_K9  = 16'd62064;
    localparam int unsigned PM_K10 = 16'd64207;

    // 1 / sqrt(1 + (1-w)^2 + w^2) in Q0.16 (~0.818 for golden chord)
    localparam int unsigned INV_GEOM_Q16 = 16'd53612;

    function automatic logic [6:0] ring_back(input logic [6:0] ptr, input int offset);
        int idx;
        idx = int'(ptr) - offset;
        if (idx < 0) idx = idx + RING_DEPTH;
        return logic'(idx[6:0]);
    endfunction

    function automatic logic [15:0] abs16(input logic signed [15:0] v);
        return (v < 0) ? logic'(-v) : logic'(v);
    endfunction

    typedef struct packed {
        logic [15:0]        g_eff_q8_8;
        logic signed [15:0] bend_q4_12;
        logic               hit;
    } knot_eval_t;

    function automatic knot_eval_t eval_knot(
        input logic signed [15:0] x_prev,
        input logic signed [15:0] x_curr,
        input logic signed [15:0] x_next,
        input int unsigned        w_q16,
        input int unsigned        pm_q16,
        input logic [15:0]        thresh
    );
        knot_eval_t res;
        logic signed [31:0] lin_prod;
        logic signed [15:0] x_lin;
        logic signed [15:0] bend_raw;
        logic signed [31:0] bend_scaled;
        logic signed [15:0] bend_z;
        logic [15:0]        abs_bend;
        logic [15:0]        abs_contrast;
        logic [31:0]        contrast_sq_q8_8;
        logic [47:0]        g_tmp;
        logic [47:0]        g_scaled;
    begin
        lin_prod    = (x_next - x_prev) * $signed({1'b0, w_q16[15:0]});
        x_lin       = x_prev + lin_prod[31:16];
        bend_raw    = x_curr - x_lin;
        bend_scaled = bend_raw * $signed({1'b0, INV_GEOM_Q16[15:0]});
        bend_z      = bend_scaled[31:16];
        abs_bend    = abs16(bend_z);
        abs_contrast= abs16(x_curr - x_prev);
        // (Q4.12)^2 -> Q8.24 >> 16 -> Q8.8
        contrast_sq_q8_8 = ({16'd0, abs_contrast} * {16'd0, abs_contrast}) >> 16;
        // g_eff = |bend_z| (Q4.12) * pm (Q0.16) * contrast_sq (Q8.8) >> 28 -> Q8.8
        g_tmp       = ({32'd0, abs_bend} * {32'd0, pm_q16[15:0]}) >> 16;
        g_scaled    = (g_tmp * {16'd0, contrast_sq_q8_8}) >> 12;
        res.g_eff_q8_8 = (g_scaled > 48'hFFFF) ? 16'hFFFF : g_scaled[15:0];
        res.bend_q4_12 = bend_z;
        res.hit        = (abs_bend > thresh);
        return res;
    end
    endfunction

    knot_eval_t k_eval [0:4];
    integer i;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            wr_ptr         <= 7'd0;
            sample_count   <= 8'd0;
            out_valid      <= 1'b0;
            ftcp_hit       <= 1'b0;
            best_knot_idx  <= 3'd0;
            max_g_eff_q8_8 <= 16'd0;
            max_bend_q4_12 <= 16'sd0;
            for (i = 0; i < RING_DEPTH; i = i + 1) begin
                ring[i] <= '0;
            end
        end else begin
            out_valid <= 1'b0;
            if (sample_valid) begin
                ring[wr_ptr] <= sample_in;
                if (sample_count < 8'd96) sample_count <= sample_count + 8'd1;

                // Evaluate 5 golden-ratio eligible Fibonacci reverse-anchored knot triples
                if (sample_count >= 8'd56) begin
                    // Anchor live edge at wr_ptr: (prev, curr, next) -> offsets (F_{k+1}, F_k, F_{k-1})
                    k_eval[0] = eval_knot(ring[ring_back(wr_ptr, 8)],  ring[ring_back(wr_ptr, 5)],  ring[ring_back(wr_ptr, 3)],  W_K5, PM_K6,  bend_thresh_q4_12);
                    k_eval[1] = eval_knot(ring[ring_back(wr_ptr, 13)], ring[ring_back(wr_ptr, 8)],  ring[ring_back(wr_ptr, 5)],  W_K6, PM_K7,  bend_thresh_q4_12);
                    k_eval[2] = eval_knot(ring[ring_back(wr_ptr, 21)], ring[ring_back(wr_ptr, 13)], ring[ring_back(wr_ptr, 8)],  W_K7, PM_K8,  bend_thresh_q4_12);
                    k_eval[3] = eval_knot(ring[ring_back(wr_ptr, 34)], ring[ring_back(wr_ptr, 21)], ring[ring_back(wr_ptr, 13)], W_K8, PM_K9,  bend_thresh_q4_12);
                    k_eval[4] = eval_knot(ring[ring_back(wr_ptr, 55)], ring[ring_back(wr_ptr, 34)], ring[ring_back(wr_ptr, 21)], W_K9, PM_K10, bend_thresh_q4_12);

                    // Select maximum effective gravity across all 5 Fibonacci scales
                    max_g_eff_q8_8 <= k_eval[0].g_eff_q8_8;
                    max_bend_q4_12 <= k_eval[0].bend_q4_12;
                    best_knot_idx  <= 3'd0;
                    ftcp_hit       <= k_eval[0].hit;
                    for (int m = 1; m < 5; m = m + 1) begin
                        if (k_eval[m].g_eff_q8_8 > max_g_eff_q8_8) begin
                            max_g_eff_q8_8 <= k_eval[m].g_eff_q8_8;
                            max_bend_q4_12 <= k_eval[m].bend_q4_12;
                            best_knot_idx  <= m[2:0];
                        end
                        if (k_eval[m].hit) ftcp_hit <= 1'b1;
                    end
                    out_valid <= 1'b1;
                end

                wr_ptr <= (wr_ptr == RING_DEPTH - 1) ? 7'd0 : (wr_ptr + 7'd1);
            end
        end
    end

endmodule
