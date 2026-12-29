// ============================================================================
// Aureon Edge-GPNC — Layer 1: Carry-Free 8-Prime RNS Parallel MAC Tile
// Moduli P8 = {2, 3, 5, 7, 11, 13, 17, 19} -> M8 = 9,699,690 (exact integer)
//
// Copyright (c) 2026 R&A Consulting and Brokerage Services Ltd (NI696693)
// Proprietary Foreground Hardware IP — IFS Competition 2623 (Strand 1)
//
// Eliminates wide 32-bit/64-bit carry-propagation chains by decomposing
// inner-product MACs into 8 completely independent <=5-bit modulo-p lanes.
// ============================================================================

`timescale 1ns / 1ps

module rns_p8_mac_tile #(
    parameter int IN_W = 12
) (
    input  logic                    clk,
    input  logic                    rst_n,
    input  logic                    clear_acc,
    input  logic                    mac_en,
    input  logic signed [IN_W-1:0]  act_in,
    input  logic signed [IN_W-1:0]  wgt_in,
    output logic [4:0]              res_out [0:7],   // 8 independent residues mod P8
    output logic                    res_valid
);

    localparam int P8 [0:7] = '{2, 3, 5, 7, 11, 13, 17, 19};

    // Helper function: mathematically positive Euclidean remainder (x mod p) in [0, p-1]
    function automatic logic [4:0] mod_p(
        input logic signed [23:0] val,
        input int                 p
    );
        int rem;
        begin
            rem = val % p;
            if (rem < 0) rem = rem + p;
            mod_p = rem[4:0];
        end
    endfunction

    logic [4:0] acc_lane [0:7];

    genvar k;
    generate
        for (k = 0; k < 8; k++) begin : gen_rns_lane
            localparam int MODP = P8[k];

            logic [4:0] a_mod;
            logic [4:0] w_mod;
            logic [9:0] prod_raw;
            logic [9:0] sum_raw;
            logic [4:0] next_res;

            always_comb begin
                a_mod    = mod_p({{(24-IN_W){act_in[IN_W-1]}}, act_in}, MODP);
                w_mod    = mod_p({{(24-IN_W){wgt_in[IN_W-1]}}, wgt_in}, MODP);
                prod_raw = a_mod * w_mod;
                sum_raw  = acc_lane[k] + (prod_raw % MODP);
                next_res = (sum_raw >= MODP) ? (sum_raw - MODP) : sum_raw[4:0];
            end

            always_ff @(posedge clk or negedge rst_n) begin
                if (!rst_n) begin
                    acc_lane[k] <= 5'd0;
                end else if (clear_acc) begin
                    acc_lane[k] <= 5'd0;
                end else if (mac_en) begin
                    acc_lane[k] <= next_res;
                end
            end

            assign res_out[k] = acc_lane[k];
        end
    endgenerate

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            res_valid <= 1'b0;
        end else if (clear_acc) begin
            res_valid <= 1'b0;
        end else begin
            res_valid <= mac_en;
        end
    end

endmodule
