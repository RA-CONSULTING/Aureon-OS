// ============================================================================
// Aureon Edge-GPNC — Layer 1: Pipelined 1.75-bit Vogel-Prime Weight Decoder
// & Radix-2 Walsh-Hadamard Butterfly Engine (Synthesizable SystemVerilog-2012)
//
// Copyright (c) 2026 R&A Consulting and Brokerage Services Ltd (NI696693)
// Proprietary Foreground Hardware IP — IFS Competition 2623 (Strand 1)
//
// Block format (26 bits per 16 real weights / 8 complex Vogel-Prime pairs):
//   bits [25:24] : 2-bit global block gain code -> {0.55, 0.85, 1.15, 1.55} Q2.14
//   bits [23:0]  : 8 x 3-bit Vogel-Prime spiral codebook indices (sym[7:0])
//   Physical footprint: 26 bits + 2-bit sign/alignment header = 28 bits / 16 weights
//                       = 1.750 bits/parameter (9.1429x compression vs BF16)
// ============================================================================

`timescale 1ns / 1ps

module gpnc_vogel_decoder #(
    parameter int DATA_W = 16,      // Q3.12 signed fixed-point output weight width
    parameter int BLOCK_W = 26      // 2-bit gain + 8x3-bit Vogel-Prime symbols
) (
    input  logic                           clk,
    input  logic                           rst_n,
    input  logic                           in_valid,
    output logic                           in_ready,
    input  logic [BLOCK_W-1:0]             in_code_word,
    input  logic [15:0]                    in_sign_mask,   // Seeded FWHT sign vector
    input  logic                           in_fwht_en,     // Enable butterfly unrotate
    output logic                           out_valid,
    input  logic                           out_ready,
    output logic signed [DATA_W-1:0]       out_weights [0:15]
);

    // ------------------------------------------------------------------------
    // Analytic 8-point Vogel-Prime Spiral Complex Codebook (RMS-normalized, Q3.12)
    // Generated deterministically from first 8 primes {2,3,5,7,11,13,17,19}
    // at golden angle 2*pi / phi^2, matching aureon.core.gpnc_prime_compression
    // ------------------------------------------------------------------------
    localparam logic signed [DATA_W-1:0] VOGEL_RE [0:7] = '{
        -16'sd1947,  // idx 0 (p=2)
         16'sd283,   // idx 1 (p=3)
         16'sd2540,  // idx 2 (p=5)
        -16'sd4864,  // idx 3 (p=7)
         16'sd5225,  // idx 4 (p=11)
        -16'sd1748,  // idx 5 (p=13)
        -16'sd3548,  // idx 6 (p=17)
         16'sd7645   // idx 7 (p=19)
    };

    localparam logic signed [DATA_W-1:0] VOGEL_IM [0:7] = '{
         16'sd1784,  // idx 0 (p=2)
        -16'sd3222,  // idx 1 (p=3)
         16'sd3313,  // idx 2 (p=5)
        -16'sd860,   // idx 3 (p=7)
        -16'sd3324,  // idx 4 (p=11)
         16'sd6501,  // idx 5 (p=13)
        -16'sd6832,  // idx 6 (p=17)
         16'sd2792   // idx 7 (p=19)
    };

    // 2-bit global block gain levels in Q2.14: {0.55, 0.85, 1.15, 1.55}
    localparam logic signed [DATA_W-1:0] GAIN_LUT [0:3] = '{
        16'sd9011,   // 0.55 * 16384
        16'sd13926,  // 0.85 * 16384
        16'sd18842,  // 1.15 * 16384
        16'sd25395   // 1.55 * 16384
    };

    // Backpressure handling (2-stage pipeline: Stage 1 LUT+Gain, Stage 2 FWHT+Sign)
    logic stall;
    assign stall    = out_valid && !out_ready;
    assign in_ready = !stall;

    // Stage 1 registers: unpacked complex pairs scaled by block gain
    logic                           s1_valid;
    logic [15:0]                    s1_sign_mask;
    logic                           s1_fwht_en;
    logic signed [DATA_W-1:0]       s1_w [0:15];

    logic [1:0]                     gain_sel;
    logic signed [DATA_W-1:0]       gain_val;
    assign gain_sel = in_code_word[25:24];
    assign gain_val = GAIN_LUT[gain_sel];

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            s1_valid     <= 1'b0;
            s1_sign_mask <= 16'h0000;
            s1_fwht_en   <= 1'b0;
            for (int i = 0; i < 16; i++) begin
                s1_w[i] <= '0;
            end
        end else if (!stall) begin
            s1_valid     <= in_valid;
            s1_sign_mask <= in_sign_mask;
            s1_fwht_en   <= in_fwht_en;
            if (in_valid) begin
                for (int pair = 0; pair < 8; pair++) begin
                    logic [2:0] sym_idx;
                    logic signed [31:0] prod_re;
                    logic signed [31:0] prod_im;
                    sym_idx = in_code_word[pair*3 +: 3];
                    prod_re = VOGEL_RE[sym_idx] * gain_val;
                    prod_im = VOGEL_IM[sym_idx] * gain_val;
                    s1_w[2*pair]     <= prod_re[29:14]; // >> 14 (Q2.14 gain)
                    s1_w[2*pair + 1] <= prod_im[29:14];
                end
            end
        end
    end

    // Stage 2: Multiplier-free 16-point normalized FWHT (4 radix-2 butterfly stages,
    // divide by sqrt(16)=4 via >>> 2) + seeded sign unrotation
    logic signed [DATA_W+3:0] b0 [0:15];
    logic signed [DATA_W+3:0] b1 [0:15];
    logic signed [DATA_W+3:0] b2 [0:15];
    logic signed [DATA_W+3:0] b3 [0:15];

    always_comb begin
        // Stage A (stride 1)
        for (int i = 0; i < 16; i += 2) begin
            b0[i]     = s1_w[i] + s1_w[i+1];
            b0[i + 1] = s1_w[i] - s1_w[i+1];
        end
        // Stage B (stride 2)
        for (int i = 0; i < 16; i += 4) begin
            for (int j = 0; j < 2; j++) begin
                b1[i + j]     = b0[i + j] + b0[i + j + 2];
                b1[i + j + 2] = b0[i + j] - b0[i + j + 2];
            end
        end
        // Stage C (stride 4)
        for (int i = 0; i < 16; i += 8) begin
            for (int j = 0; j < 4; j++) begin
                b2[i + j]     = b1[i + j] + b1[i + j + 4];
                b2[i + j + 4] = b1[i + j] - b1[i + j + 4];
            end
        end
        // Stage D (stride 8) + divide by 4 (sqrt(16))
        for (int j = 0; j < 8; j++) begin
            b3[j]     = (b2[j] + b2[j + 8]) >>> 2;
            b3[j + 8] = (b2[j] - b2[j + 8]) >>> 2;
        end
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            out_valid <= 1'b0;
            for (int i = 0; i < 16; i++) begin
                out_weights[i] <= '0;
            end
        end else if (!stall) begin
            out_valid <= s1_valid;
            if (s1_valid) begin
                for (int i = 0; i < 16; i++) begin
                    logic signed [DATA_W-1:0] raw_val;
                    raw_val = s1_fwht_en ? b3[i][DATA_W-1:0] : s1_w[i];
                    out_weights[i] <= s1_sign_mask[i] ? -raw_val : raw_val;
                end
            end
        end
    end

endmodule
