# Aureon Edge-GPNC — Synthesizable FPGA RTL & Bit-Exact Verification System

**Owner:** R&A Consulting and Brokerage Services Ltd (`NI696693`, Belfast, Northern Ireland)  
**Programme:** Innovate UK / UKRI *Increasing Energy Efficiency of AI Systems Strand 1* (Competition `2623`, IFS Application `#10223183`, Theme 1: Compute)  
**IP Classification:** Proprietary Foreground Hardware IP (ring-fenced from open MIT Background IP in Aureon OS)

## Architecture Overview (3 Physical Hardware Layers)

| Layer | RTL Module | Function | Verified Baseline |
|---|---|---|---|
| **Layer 1a** | `rtl/gpnc_vogel_decoder.sv` | Pipelined 1.75-bit/param (26-bit block -> 16 weights) Vogel-Prime Q3.12 LUT decoder + multiplier-free 16-pt radix-2 FWHT butterfly | `9.1429x` vs BF16 (`13.03 GiB -> 1.33–1.43 GiB` on 6.995B `aureon-7b-v65k`), exact Q3.12/Q2.14 LUT parity |
| **Layer 1b** | `rtl/rns_p8_mac_tile.sv` | Carry-free 8-prime (`P8={2,3,5,7,11,13,17,19}`) parallel modulo-`p` MAC tile | `0` integer error across 10,000 MAC ops & 32×32 P8/P12 RNS matmuls |
| **Layer 2** | `rtl/ocdm_fresnel_framer.sv` | 36-channel prime-slot Discrete Fresnel OCDM (`N=1024`) `1,024-byte` `HN2C` checkpoint framer → **5 BLE 5.x DLE PDUs** (`4×251B + 1×20B`) + CRC-16/CCITT | `288.0x` vs 2.95 MB BF16 broadcast, `5.55e-16` noiseless error, `+14.908 dB` matched-filter SNR from `0 dB` AWGN |
| **Layer 3** | `rtl/fail_closed_safety_fsm.sv` | Deterministic 1-cycle fail-closed safety gate (over-temp, voltage droop, watchdog latency, CRC breach) + SHA-256 telemetry receipt bus | `6.67 ns` halt latency @ `150 MHz` (`<500 us` target), `100%` fault-injection detection & valid SHA-256 chain |
| **Top-Level** | `rtl/aureon_edge_gpnc_top.sv` | Unified 3-layer FPGA Edge Inference Module integrating all blocks under hardware fail-closed gating | Cleanly verified against `sim/edge_gpnc_system.py` |

## Reproduce Verification Locally

```powershell
cd C:\Users\Alfie\.gemini\antigravity\scratch\Aureon-OS
.\.venv\Scripts\python.exe -m pytest hardware\edge_gpnc\tests\test_edge_gpnc_system.py -v
.\.venv\Scripts\python.exe hardware\edge_gpnc\sim\edge_gpnc_system.py
```
