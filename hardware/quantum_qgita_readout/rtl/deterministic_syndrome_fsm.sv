// ============================================================================
// Module: deterministic_syndrome_fsm
// Project: Aureon-NL QGITA-Readout (Comp. 2609 - UK-NL Quantum Technology 2026)
// Owner:   R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK)
// IP:      Proprietary UK Foreground Hardware IP
//
// Function:
//   Deterministic single-cycle fail-closed cryogenic pulse-safety and
//   mid-circuit feed-forward syndrome reset FSM. Issues conditional pi-pulse
//   reset trigger within 1 clock cycle of qubit_state_bit==1, while hard-halting
//   microwave/optical drive on RF overdrive, cryostat thermal alert, or feed-
//   forward latency budget breach (sub-250 ns deterministic feedback envelope).
// ============================================================================

`timescale 1ns/1ps

module deterministic_syndrome_fsm #(
    parameter int MAX_FEEDBACK_CYCLES = 120 // 240 ns @ 500 MHz
) (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        meas_start,
    input  logic        result_valid,
    input  logic        qubit_state_bit,
    input  logic        rf_overdrive_fault,
    input  logic        cryo_thermal_fault,
    input  logic        clear_fault,

    output logic        reset_pulse_trig,
    output logic        rf_drive_enable,
    output logic        fail_closed_halt,
    output logic [2:0]  fault_code,
    output logic [31:0] shots_completed,
    output logic [31:0] conditional_resets
);

    typedef enum logic [1:0] {
        ST_IDLE = 2'b00,
        ST_MEAS = 2'b01,
        ST_HALT = 2'b10
    } state_t;

    state_t     state;
    logic [7:0] lat_cnt;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state              <= ST_IDLE;
            lat_cnt            <= 8'd0;
            reset_pulse_trig   <= 1'b0;
            rf_drive_enable    <= 1'b1;
            fail_closed_halt   <= 1'b0;
            fault_code         <= 3'b000;
            shots_completed    <= 32'd0;
            conditional_resets <= 32'd0;
        end else begin
            reset_pulse_trig <= 1'b0;

            if (rf_overdrive_fault || cryo_thermal_fault) begin
                state            <= ST_HALT;
                rf_drive_enable  <= 1'b0;
                fail_closed_halt <= 1'b1;
                fault_code       <= {1'b0, cryo_thermal_fault, rf_overdrive_fault};
            end else begin
                case (state)
                    ST_IDLE: begin
                        rf_drive_enable <= 1'b1;
                        lat_cnt         <= 8'd0;
                        if (meas_start) begin
                            state <= ST_MEAS;
                        end
                    end

                    ST_MEAS: begin
                        if (result_valid) begin
                            state           <= ST_IDLE;
                            shots_completed <= shots_completed + 32'd1;
                            if (qubit_state_bit) begin
                                reset_pulse_trig   <= 1'b1;
                                conditional_resets <= conditional_resets + 32'd1;
                            end
                        end else if (lat_cnt >= MAX_FEEDBACK_CYCLES) begin
                            state            <= ST_HALT;
                            rf_drive_enable  <= 1'b0;
                            fail_closed_halt <= 1'b1;
                            fault_code       <= 3'b100; // Deterministic feedback deadline breach
                        end else begin
                            lat_cnt <= lat_cnt + 8'd1;
                        end
                    end

                    ST_HALT: begin
                        rf_drive_enable  <= 1'b0;
                        fail_closed_halt <= 1'b1;
                        if (clear_fault) begin
                            state            <= ST_IDLE;
                            rf_drive_enable  <= 1'b1;
                            fail_closed_halt <= 1'b0;
                            fault_code       <= 3'b000;
                        end
                    end

                    default: begin
                        state            <= ST_HALT;
                        rf_drive_enable  <= 1'b0;
                        fail_closed_halt <= 1'b1;
                        fault_code       <= 3'b111;
                    end
                endcase
            end
        end
    end

endmodule
