# Aureon QGITA-Sense — Deterministic Event-Driven Edge AI Sensor Module

**Owner:** R&A Consulting and Brokerage Services Ltd (`NI696693`, Belfast, Northern Ireland)  
**Programme:** Innovate UK / UKRI *Increasing Energy Efficiency of AI Systems Strand 2* (Competition `2624`, IFS Application `#10223185`, Theme 3: Sensing)  
**IP Classification:** Proprietary Foreground Hardware IP (strictly zero overlap with Strand 1 `#10223183` Theme 1 Compute GPNC)

## Architecture Overview (3 Physical Sensor Hardware Layers)

1. `rtl/qgita_fib_lattice_filter.sv` — Fixed-point Q4.12 streaming Stage-1 Fibonacci-Time-Lattice curvature filter over a 192-byte on-chip SRAM ring buffer (zero DRAM traffic, zero runtime divisions).
2. `rtl/lighthouse_consensus_gate.sv` — Stage-2 5-metric log-domain Lighthouse Consensus wake-on-event gate (zero floating-point `exp`/`log`/`pow` units).
3. `rtl/sense_event_governor_fsm.sv` — Deterministic 1-cycle fail-closed sensor integrity & clock-gating FSM halting on ADC saturation, supply droop, watchdog timeout, or wake-flood breaches.
4. `rtl/aureon_qgita_sense_top.sv` — Unified top-level sensor hardware module.

## Reproduce Verification Locally

```powershell
cd C:\Users\Alfie\.gemini\antigravity\scratch\Aureon-OS
.\.venv\Scripts\python.exe -m pytest hardware\qgita_sense\tests\test_qgita_sense_system.py -v
.\.venv\Scripts\python.exe hardware\qgita_sense\sim\qgita_sense_system.py
```
