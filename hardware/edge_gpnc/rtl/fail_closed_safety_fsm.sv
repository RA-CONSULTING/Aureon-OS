// ============================================================================
// Aureon Edge-GPNC — Layer 3: Deterministic Fail-Closed Hardware Safety FSM
// & Non-Blocking SHA-256 Telemetry Receipt Interface (Synthesizable SV-2012)
//
// Copyright (c) 2026 R&A Consulting and Brokerage Services Ltd (NI696693)
// Proprietary Foreground Hardware IP — IFS Competition 2623 (Strand 1)
//
// Enforces 4 hard physical/operational bounds every clock cycle:
//   Fault bit 0: Over-temperature (die_temp_mc > max_temp_mc)
//   Fault bit 1: Under-voltage / droop (vcore_mv < min_vcore_mv)
//   Fault bit 2: Watchdog inference timeout (active_cycles > max_cycles)
//   Fault bit 3: Inter-node OCDM/BLE frame integrity breach (!frame_crc_ok)
//
// Fail-closed guarantee: ANY fault drives actuation_enable = 1'b0 on the next
// clock edge (6.67 ns at 150 MHz; target <500 us) and queues an immutable
// telemetry record for the hardware SHA-256 receipt generator.
// ============================================================================

`timescale 1ns / 1ps

module fail_closed_safety_fsm #(
    parameter logic [15:0] DEFAULT_MAX_TEMP_MC  = 16'd8500, // 85.00 C
    parameter logic [15:0] DEFAULT_MIN_VCORE_MV = 16'd720,  // 0.720 V
    parameter logic [31:0] DEFAULT_MAX_CYCLES   = 32'd75000 // 500 us @ 150 MHz
) (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        arm_req,
    input  logic        run_req,
    input  logic        clear_fault_auth,
    input  logic [15:0] die_temp_mc,
    input  logic [15:0] vcore_mv,
    input  logic        frame_crc_ok,
    input  logic        token_done_pulse,
    output logic [1:0]  fsm_state,          // 0=IDLE, 1=ARMED, 2=ACTIVE, 3=HALT_FAULT
    output logic        actuation_enable,   // Strictly 1 only in ACTIVE with zero faults
    output logic [3:0]  fault_code,
    output logic        receipt_req_valid,
    output logic [63:0] receipt_payload_word
);

    typedef enum logic [1:0] {
        ST_IDLE       = 2'b00,
        ST_ARMED      = 2'b01,
        ST_ACTIVE     = 2'b10,
        ST_HALT_FAULT = 2'b11
    } state_t;

    state_t      state;
    logic [31:0] active_cycles;
    logic [3:0]  live_faults;

    always_comb begin
        live_faults[0] = (die_temp_mc > DEFAULT_MAX_TEMP_MC);
        live_faults[1] = (vcore_mv < DEFAULT_MIN_VCORE_MV);
        live_faults[2] = (state == ST_ACTIVE) && (active_cycles >= DEFAULT_MAX_CYCLES);
        live_faults[3] = !frame_crc_ok;
    end

    assign fsm_state        = state;
    assign actuation_enable = (state == ST_ACTIVE) && (live_faults == 4'b0000);

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state                <= ST_IDLE;
            active_cycles        <= 32'd0;
            fault_code           <= 4'b0000;
            receipt_req_valid    <= 1'b0;
            receipt_payload_word <= 64'h0;
        end else begin
            receipt_req_valid <= 1'b0;

            // Highest-priority fail-closed hardware interlock
            if (live_faults != 4'b0000) begin
                state                <= ST_HALT_FAULT;
                fault_code           <= fault_code | live_faults;
                active_cycles        <= 32'd0;
                receipt_req_valid    <= 1'b1;
                receipt_payload_word <= {ST_HALT_FAULT, 2'b00, (fault_code | live_faults), 8'hFF, die_temp_mc, vcore_mv, active_cycles[15:0]};
            end else begin
                case (state)
                    ST_IDLE: begin
                        active_cycles <= 32'd0;
                        if (arm_req) begin
                            state <= ST_ARMED;
                        end
                    end

                    ST_ARMED: begin
                        active_cycles <= 32'd0;
                        if (run_req) begin
                            state <= ST_ACTIVE;
                        end else if (!arm_req) begin
                            state <= ST_IDLE;
                        end
                    end

                    ST_ACTIVE: begin
                        if (token_done_pulse) begin
                            active_cycles        <= 32'd0;
                            receipt_req_valid    <= 1'b1;
                            receipt_payload_word <= {ST_ACTIVE, 2'b00, 4'b0000, 8'h01, die_temp_mc, vcore_mv, active_cycles[15:0]};
                            if (!run_req) begin
                                state <= ST_ARMED;
                            end
                        end else begin
                            active_cycles <= active_cycles + 32'd1;
                        end
                    end

                    ST_HALT_FAULT: begin
                        active_cycles <= 32'd0;
                        if (clear_fault_auth && !run_req) begin
                            fault_code <= 4'b0000;
                            state      <= ST_IDLE;
                        end
                    end
                endcase
            end
        end
    end

endmodule
