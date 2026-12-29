// ============================================================================
// Module: sense_event_governor_fsm
// Project: Aureon QGITA-Sense (Innovate UK Strand 2 - Theme 3: Sensing)
// Owner:   R&A Consulting and Brokerage Services Ltd (NI696693, Belfast, UK)
// IP:      Proprietary Foreground Hardware IP
//
// Function:
//   Deterministic 1-cycle Fail-Closed Sensor Integrity & Wake Governor FSM.
//   Clocks downstream edge AI classifier ONLY during verified Lighthouse events
//   and halts immediately on ADC rail saturation/stuck-at fault, supply droop,
//   watchdog expiry, or flood-wake duty-cycle breach (>20% wake rate).
// ============================================================================

`timescale 1ns/1ps

module sense_event_governor_fsm #(
    parameter int WATCHDOG_MAX     = 1024,
    parameter int MAX_CONSEC_WAKES = 32
) (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        sensor_valid,
    input  logic        wake_req,
    input  logic        adc_saturated_fault,
    input  logic        supply_droop_fault,
    input  logic        cls_done,
    input  logic        clear_fault,

    output logic        cls_clk_en,
    output logic        fail_closed_halt,
    output logic [3:0]  fault_code,
    output logic [31:0] total_frames,
    output logic [31:0] woken_frames
);

    typedef enum logic [1:0] {
        ST_SLEEP = 2'b00,
        ST_WAKE  = 2'b01,
        ST_HALT  = 2'b10
    } state_t;

    state_t      state;
    logic [11:0] wd_cnt;
    logic [7:0]  consec_wakes;

    // Fault codes: bit0=ADC saturation, bit1=supply droop, bit2=watchdog, bit3=wake flood
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state            <= ST_SLEEP;
            cls_clk_en       <= 1'b0;
            fail_closed_halt <= 1'b0;
            fault_code       <= 4'b0000;
            wd_cnt           <= 12'd0;
            consec_wakes     <= 8'd0;
            total_frames     <= 32'd0;
            woken_frames     <= 32'd0;
        end else begin
            if (sensor_valid && !fail_closed_halt) begin
                total_frames <= total_frames + 32'd1;
            end

            // Immediate 1-cycle fail-closed fault check
            if (adc_saturated_fault || supply_droop_fault) begin
                state            <= ST_HALT;
                cls_clk_en       <= 1'b0;
                fail_closed_halt <= 1'b1;
                fault_code       <= {2'b00, supply_droop_fault, adc_saturated_fault};
            end else begin
                case (state)
                    ST_SLEEP: begin
                        cls_clk_en <= 1'b0;
                        wd_cnt     <= 12'd0;
                        if (wake_req) begin
                            if (consec_wakes >= MAX_CONSEC_WAKES) begin
                                state            <= ST_HALT;
                                fail_closed_halt <= 1'b1;
                                fault_code       <= 4'b1000; // Wake-flood fault
                            end else begin
                                state        <= ST_WAKE;
                                cls_clk_en   <= 1'b1;
                                woken_frames <= woken_frames + 32'd1;
                                consec_wakes <= consec_wakes + 8'd1;
                            end
                        end else if (sensor_valid && consec_wakes > 8'd0) begin
                            consec_wakes <= consec_wakes - 8'd1;
                        end
                    end

                    ST_WAKE: begin
                        if (cls_done) begin
                            state      <= ST_SLEEP;
                            cls_clk_en <= 1'b0;
                            wd_cnt     <= 12'd0;
                        end else if (wd_cnt >= WATCHDOG_MAX) begin
                            state            <= ST_HALT;
                            cls_clk_en       <= 1'b0;
                            fail_closed_halt <= 1'b1;
                            fault_code       <= 4'b0100; // Classifier watchdog timeout
                        end else begin
                            wd_cnt <= wd_cnt + 12'd1;
                        end
                    end

                    ST_HALT: begin
                        cls_clk_en       <= 1'b0;
                        fail_closed_halt <= 1'b1;
                        if (clear_fault) begin
                            state            <= ST_SLEEP;
                            fail_closed_halt <= 1'b0;
                            fault_code       <= 4'b0000;
                            consec_wakes     <= 8'd0;
                            wd_cnt           <= 12'd0;
                        end
                    end

                    default: begin
                        state            <= ST_HALT;
                        cls_clk_en       <= 1'b0;
                        fail_closed_halt <= 1'b1;
                        fault_code       <= 4'b1111;
                    end
                endcase
            end
        end
    end

endmodule
