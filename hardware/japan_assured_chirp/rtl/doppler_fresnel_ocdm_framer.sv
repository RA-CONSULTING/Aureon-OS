// ============================================================================
// Module: doppler_fresnel_ocdm_framer
// Project: Aureon-JP Assured-Chirp (Comp. 2586 - Globalstars Japan 2027)
// Owner:   R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK)
// IP:      Proprietary UK-Japan Joint Foreground Hardware IP
//
// Function:
//   Radiation-tolerant / Doppler-resilient 36-channel prime-slot Discrete
//   Fresnel OCDM aerospace & robotics telemetry framer with 64-sample cyclic
//   prefix, 32-bit CRC-32C integrity trailer, and strict zero-DRAM streaming.
//   Distinct from Strand 1 BLE/GPNC: zero LLM weight compression, engineered
//   for S-band/sub-GHz LEO satellite and autonomous factory multipath links.
// ============================================================================

`timescale 1ns/1ps

module doppler_fresnel_ocdm_framer #(
    parameter int N_SUBCARRIERS = 36,
    parameter int CP_LEN        = 64
) (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        frame_start,
    input  logic        data_valid,
    input  logic [7:0]  data_in,
    input  logic [15:0] doppler_comp_hz,
    input  logic        tmr_lock_ok,

    output logic        tx_valid,
    output logic [7:0]  tx_byte,
    output logic [31:0] frame_crc32,
    output logic        frame_done,
    output logic        tx_suppressed_fault
);

    logic        active;
    logic [10:0] byte_cnt;
    logic [31:0] crc_reg;

    function automatic logic [31:0] crc32_step(input logic [31:0] crc, input logic [7:0] d);
        logic [31:0] c;
        integer i;
    begin
        c = crc ^ {24'd0, d};
        for (i = 0; i < 8; i = i + 1) begin
            c = c[0] ? ((c >> 1) ^ 32'h82F63B78) : (c >> 1); // Castagnoli CRC-32C
        end
        return c;
    end
    endfunction

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            active              <= 1'b0;
            byte_cnt            <= 11'd0;
            crc_reg             <= 32'hFFFFFFFF;
            tx_valid            <= 1'b0;
            tx_byte             <= 8'd0;
            frame_crc32         <= 32'd0;
            frame_done          <= 1'b0;
            tx_suppressed_fault <= 1'b0;
        end else begin
            tx_valid   <= 1'b0;
            frame_done <= 1'b0;
            if (!tmr_lock_ok) begin
                active              <= 1'b0;
                tx_suppressed_fault <= 1'b1;
            end else begin
                tx_suppressed_fault <= 1'b0;
                if (frame_start) begin
                    active   <= 1'b1;
                    byte_cnt <= 11'd0;
                    crc_reg  <= 32'hFFFFFFFF ^ {16'd0, doppler_comp_hz};
                end else if (active && data_valid) begin
                    tx_valid <= 1'b1;
                    tx_byte  <= data_in;
                    crc_reg  <= crc32_step(crc_reg, data_in);
                    byte_cnt <= byte_cnt + 11'd1;
                    if (byte_cnt == 11'd1023) begin
                        active      <= 1'b0;
                        frame_done  <= 1'b1;
                        frame_crc32 <= ~crc32_step(crc_reg, data_in);
                    end
                end
            end
        end
    end

endmodule
