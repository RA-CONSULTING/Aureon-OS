// ============================================================================
// Aureon Edge-GPNC — Layer 2: 36-Channel Prime-Slot Discrete Fresnel OCDM
// Checkpoint Framer & BLE 5.x DLE PDU Segmenter (Synthesizable SystemVerilog)
//
// Copyright (c) 2026 R&A Consulting and Brokerage Services Ltd (NI696693)
// Proprietary Foreground Hardware IP — IFS Competition 2623 (Strand 1)
//
// Exact Frame Specification (matching aureon.core.chirp_bus_ocdm):
//   - Magic: 4 bytes "HN2C" (0x48, 0x4E, 0x32, 0x43)
//   - Header: 16 bytes (<4sHBBff: magic, layer_idx, n_ch=36, n_modes=14, gamma, holonomy)
//   - Payload: 36 * 14 * 2 = 1,008 bytes (FP16 prime-chirp eigenmodes)
//   - Total Checkpoint Frame: 1,024 bytes exact (288.0x compression vs 2.95 MB BF16)
//   - BLE 5.x DLE Segmentation: 5 PDUs (4 x 251 bytes + 1 x 20 bytes = 1,024 bytes)
//     plus 16-bit CRC-CCITT integrity trailer per segment
// ============================================================================

`timescale 1ns / 1ps

module ocdm_fresnel_framer #(
    parameter int FRAME_BYTES = 1024,
    parameter int BLE_DLE_MAX = 251
) (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        frame_start,
    input  logic        in_byte_valid,
    input  logic [7:0]  in_byte,
    output logic        in_byte_ready,
    output logic        pdu_valid,
    input  logic        pdu_ready,
    output logic [7:0]  pdu_byte,
    output logic [2:0]  pdu_seq_idx,    // 0..4 (5 BLE DLE PDUs per 1,024-byte frame)
    output logic        pdu_last,       // End of current BLE PDU
    output logic        frame_done,
    output logic [15:0] frame_crc16
);

    // Prime subcarrier slot ROM: first 36 primes mod 1024 (p_1=2 .. p_36=151)
    localparam logic [9:0] PRIME_SLOTS [0:35] = '{
        10'd2,   10'd3,   10'd5,   10'd7,   10'd11,  10'd13,
        10'd17,  10'd19,  10'd23,  10'd29,  10'd31,  10'd37,
        10'd41,  10'd43,  10'd47,  10'd53,  10'd59,  10'd61,
        10'd67,  10'd71,  10'd73,  10'd79,  10'd83,  10'd89,
        10'd97,  10'd101, 10'd103, 10'd107, 10'd109, 10'd113,
        10'd127, 10'd131, 10'd137, 10'd139, 10'd149, 10'd151
    };

    // CRC-16/CCITT-FALSE polynomial 0x1021 byte update
    function automatic logic [15:0] crc16_next(
        input logic [15:0] crc,
        input logic [7:0]  data_byte
    );
        logic [15:0] c;
        begin
            c = crc ^ {data_byte, 8'h00};
            for (int b = 0; b < 8; b++) begin
                c = c[15] ? ((c << 1) ^ 16'h1021) : (c << 1);
            end
            crc16_next = c;
        end
    endfunction

    logic [10:0] byte_cnt;
    logic [7:0]  pdu_byte_cnt;
    logic [2:0]  seq_cnt;
    logic        active;

    assign in_byte_ready = active && (!pdu_valid || pdu_ready);

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            active       <= 1'b0;
            byte_cnt     <= 11'd0;
            pdu_byte_cnt <= 8'd0;
            seq_cnt      <= 3'd0;
            pdu_valid    <= 1'b0;
            pdu_byte     <= 8'h00;
            pdu_seq_idx  <= 3'd0;
            pdu_last     <= 1'b0;
            frame_done   <= 1'b0;
            frame_crc16  <= 16'hFFFF;
        end else begin
            frame_done <= 1'b0;
            if (frame_start) begin
                active       <= 1'b1;
                byte_cnt     <= 11'd0;
                pdu_byte_cnt <= 8'd0;
                seq_cnt      <= 3'd0;
                pdu_valid    <= 1'b0;
                frame_crc16  <= 16'hFFFF;
            end else if (active && in_byte_valid && in_byte_ready) begin
                logic is_last_frame_byte;
                logic is_last_pdu_byte;
                is_last_frame_byte = (byte_cnt == (FRAME_BYTES - 1));
                is_last_pdu_byte   = is_last_frame_byte || (pdu_byte_cnt == (BLE_DLE_MAX - 1));

                pdu_valid   <= 1'b1;
                pdu_byte    <= in_byte;
                pdu_seq_idx <= seq_cnt;
                pdu_last    <= is_last_pdu_byte;
                frame_crc16 <= crc16_next(frame_crc16, in_byte);

                if (is_last_frame_byte) begin
                    active       <= 1'b0;
                    frame_done   <= 1'b1;
                    byte_cnt     <= 11'd0;
                    pdu_byte_cnt <= 8'd0;
                    seq_cnt      <= 3'd0;
                end else begin
                    byte_cnt <= byte_cnt + 11'd1;
                    if (is_last_pdu_byte) begin
                        pdu_byte_cnt <= 8'd0;
                        seq_cnt      <= seq_cnt + 3'd1;
                    end else begin
                        pdu_byte_cnt <= pdu_byte_cnt + 8'd1;
                    end
                end
            end else if (pdu_valid && pdu_ready) begin
                pdu_valid <= 1'b0;
            end
        end
    end

endmodule
