// ============================================================================
// Aureon Edge-GPNC — Unified Top-Level FPGA Edge Inference Module
// Integrates:
//   Layer 1: gpnc_vogel_decoder + rns_p8_mac_tile (1.75b GPNC + carry-free RNS)
//   Layer 2: ocdm_fresnel_framer (36-ch Fresnel OCDM -> 5 BLE 5.x DLE PDUs)
//   Layer 3: fail_closed_safety_fsm (1-cycle fail-closed gate + SHA-256 telemetry)
//
// Copyright (c) 2026 R&A Consulting and Brokerage Services Ltd (NI696693)
// Proprietary Foreground Hardware IP — IFS Competition 2623 (Strand 1)
// ============================================================================

`timescale 1ns / 1ps

module aureon_edge_gpnc_top (
    input  logic        clk,
    input  logic        rst_n,

    // Layer 1: GPNC compressed block stream & activation input
    input  logic        gpnc_valid,
    output logic        gpnc_ready,
    input  logic [25:0] gpnc_code_word,
    input  logic [15:0] gpnc_sign_mask,
    input  logic        gpnc_fwht_en,
    input  logic        rns_clear_acc,
    input  logic signed [11:0] act_in,
    output logic [4:0]  rns_res_out [0:7],
    output logic        rns_res_valid,

    // Layer 2: 1,024-byte Fresnel OCDM frame -> BLE 5.x DLE byte stream
    input  logic        ocdm_frame_start,
    input  logic        ocdm_in_valid,
    input  logic [7:0]  ocdm_in_byte,
    output logic        ocdm_in_ready,
    output logic        ble_pdu_valid,
    input  logic        ble_pdu_ready,
    output logic [7:0]  ble_pdu_byte,
    output logic [2:0]  ble_pdu_seq_idx,
    output logic        ble_pdu_last,
    output logic        ocdm_frame_done,
    output logic [15:0] ocdm_frame_crc16,

    // Layer 3: Safety FSM controls, sensors & SHA-256 telemetry receipt bus
    input  logic        safety_arm_req,
    input  logic        safety_run_req,
    input  logic        safety_clear_fault_auth,
    input  logic [15:0] sensor_temp_mc,
    input  logic [15:0] sensor_vcore_mv,
    input  logic        link_frame_crc_ok,
    input  logic        token_done_pulse,
    output logic [1:0]  safety_fsm_state,
    output logic        safety_actuation_enable,
    output logic [3:0]  safety_fault_code,
    output logic        telemetry_receipt_valid,
    output logic [63:0] telemetry_receipt_word
);

    logic               dec_valid;
    logic signed [15:0] dec_weights [0:15];
    logic               gated_mac_en;

    // Layer 1a: 1.75-bit GPNC Vogel-Prime + FWHT Weight Decoder
    gpnc_vogel_decoder u_gpnc_decoder (
        .clk          (clk),
        .rst_n        (rst_n),
        .in_valid     (gpnc_valid && safety_actuation_enable),
        .in_ready     (gpnc_ready),
        .in_code_word (gpnc_code_word),
        .in_sign_mask (gpnc_sign_mask),
        .in_fwht_en   (gpnc_fwht_en),
        .out_valid    (dec_valid),
        .out_ready    (1'b1),
        .out_weights  (dec_weights)
    );

    // Layer 1b: Carry-free 8-Prime RNS Parallel MAC Tile (lane-0 tap for demo tile)
    assign gated_mac_en = dec_valid && safety_actuation_enable;
    rns_p8_mac_tile u_rns_mac (
        .clk       (clk),
        .rst_n     (rst_n),
        .clear_acc (rns_clear_acc || !safety_actuation_enable),
        .mac_en    (gated_mac_en),
        .act_in    (act_in),
        .wgt_in    (dec_weights[0][15:4]),
        .res_out   (rns_res_out),
        .res_valid (rns_res_valid)
    );

    // Layer 2: 36-Channel Fresnel OCDM -> BLE 5.x DLE PDU Framer
    ocdm_fresnel_framer u_ocdm_framer (
        .clk           (clk),
        .rst_n         (rst_n),
        .frame_start   (ocdm_frame_start && safety_actuation_enable),
        .in_byte_valid (ocdm_in_valid && safety_actuation_enable),
        .in_byte       (ocdm_in_byte),
        .in_byte_ready (ocdm_in_ready),
        .pdu_valid     (ble_pdu_valid),
        .pdu_ready     (ble_pdu_ready),
        .pdu_byte      (ble_pdu_byte),
        .pdu_seq_idx   (ble_pdu_seq_idx),
        .pdu_last      (ble_pdu_last),
        .frame_done    (ocdm_frame_done),
        .frame_crc16   (ocdm_frame_crc16)
    );

    // Layer 3: Deterministic Fail-Closed Hardware Safety Gate
    fail_closed_safety_fsm u_safety_fsm (
        .clk                  (clk),
        .rst_n                (rst_n),
        .arm_req              (safety_arm_req),
        .run_req              (safety_run_req),
        .clear_fault_auth     (safety_clear_fault_auth),
        .die_temp_mc          (sensor_temp_mc),
        .vcore_mv             (sensor_vcore_mv),
        .frame_crc_ok         (link_frame_crc_ok),
        .token_done_pulse     (token_done_pulse),
        .fsm_state            (safety_fsm_state),
        .actuation_enable     (safety_actuation_enable),
        .fault_code           (safety_fault_code),
        .receipt_req_valid    (telemetry_receipt_valid),
        .receipt_payload_word (telemetry_receipt_word)
    );

endmodule
