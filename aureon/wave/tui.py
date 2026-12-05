"""Terminal dashboard (rich) for the live obsidian-wave substrate.

Mirrors the browser dashboard from the same WaveLiveRun loop: detector bars,
emitter phase readout, SNR sparkline, transmission efficiency, gate audit chips,
sealed HNC telemetry and provenance. House pattern follows
aureon/core/cognitive_dashboard.py (rich Live at a few Hz with a plain-ANSI
fallback when rich is unavailable).

Usage:
    python -m aureon.wave.tui               # interactive Live view
    python -m aureon.wave.tui --once        # render one frame and exit
    python -m aureon.wave.tui --modality acoustic --open-loop --shuffle-null
"""

from aureon.core.aureon_baton_link import link_system as _baton_link

_baton_link(__name__)

import argparse
import time

from .live_state import WaveLiveRun

try:
    from rich.console import Console
    from rich.live import Live
    from rich.panel import Panel
    from rich.sparkline import Sparkline
    from rich.table import Table
    from rich.text import Text

    _HAS_RICH = True
except Exception:  # pragma: no cover - fallback path
    _HAS_RICH = False

BLOCK_CHARS = " ▁▂▃▄▅▆▇█"


def _fmt(value, digits=4):
    if value is None or value != value:
        return "—"
    if value == 0:
        return "0"
    exponent = 0
    scaled = abs(value)
    while scaled < 1 and scaled > 0:
        scaled *= 10
        exponent += 1
    return f"{value * (10 ** exponent):.{digits}f}e-{exponent}" if exponent else f"{value:.{digits}f}"


def _gates_lines(rep):
    if not rep:
        return ["first gate audit running in background…"]
    cl = rep["gate_a_closed_loop"]
    ol = rep["gate_a_open_loop"]
    qt = rep["gate_b_quartz_closed"]
    nl = rep["null_shuffled_geometry"]
    margin_a = cl["mean_routing_snr_db"] - ol["mean_routing_snr_db"]
    margin_n = cl["mean_routing_snr_db"] - nl["mean_routing_snr_db"]
    margin_b = qt["transmission_efficiency"] - cl["transmission_efficiency"]
    return [
        f"Gate A  {'PASS' if rep['gate_a_passed'] else 'FAIL'}  ({margin_a:+.2f} dB closed vs open)",
        f"Gate B  {'PASS' if rep['gate_b_passed'] else 'FAIL'}  ({margin_b:+.4f} Δeff quartz vs obsidian)",
        f"Null    {'PASS' if rep['null_control_passed'] else 'FAIL'}  ({margin_n:+.2f} dB vs shuffled plates)",
        "",
        f"arms: closed {cl['mean_routing_snr_db']:.2f} dB · open {ol['mean_routing_snr_db']:.2f} dB · "
        f"quartz {qt['mean_routing_snr_db']:.2f} dB · null {nl['mean_routing_snr_db']:.2f} dB",
        f"xor separability (diagnostic): {cl['xor_accuracy']:.2f}",
    ]


def _hnc_lines(telemetry):
    if not telemetry:
        return ["sealed HNC telemetry lane computing…"]
    coherence = telemetry.get("hnc_internal_coherence")
    source = telemetry.get("telemetry_source", "—")
    if telemetry.get("brain_proof") and isinstance(telemetry["brain_proof"], str):
        import re

        match = re.search(r"'coherence':\s*([0-9.]+)", telemetry["brain_proof"])
        if match:
            coherence = float(match.group(1))
    lines = [f"telemetry_source: {source}"]
    if coherence is not None:
        lines.append(f"field coherence: {coherence:.4f}")
    modes = telemetry.get("mode_frequencies_hz") or []
    if modes:
        lines.append("packet modes: " + ", ".join(f"{m:,.0f}" for m in modes) + " Hz")
    lines.append(f"saturating gain: {telemetry.get('saturating_nonlinearity_gain', '—')}")
    if "memory_delay_steps" in telemetry:
        lines.append(f"memory delay steps: {telemetry['memory_delay_steps']}")
    return lines


def _bars(intensities, target):
    cells = []
    peak = max(max(intensities), 1e-30)
    for index, value in enumerate(intensities):
        level = min(len(BLOCK_CHARS) - 1, int(round((value / peak) ** 0.5 * 8)))
        cells.append(("I%d%s%s" % (index, BLOCK_CHARS[level], "<" if index == target else " ")) + f" {_fmt(value)}")
    return cells


def _dwc_line():
    """Live HNC-DWC organ metrics from its status file (simulation only)."""
    import json
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "state" / "dwc_live_status.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return "HNC-DWC organ: not running"
    return (
        f"HNC-DWC organ: {payload.get('cell', '—')} · {payload.get('phase', '—')} · "
        f"J={float(payload.get('success', 0.0)):.4f} (best {float(payload.get('best_success', 0.0)):.4f}) · "
        f"etaE={float(payload.get('energy_on_answer', 0.0)) * 100:.4f}% · "
        f"cycles {payload.get('total_cycles', 0)} · proof {((payload.get('daily_proof') or {}).get('last_status') or 'not yet')}"
    )


def build_rich_render(snapshot):
    cfg = snapshot["config"]
    header = Table.grid(padding=(0, 2))
    header.add_row(
        Text("OBSIDIAN WAVE · LIVE", style="bold cyan"),
        Text(
            f"{cfg['modality']} · {'closed-loop SPSA' if cfg['closed_loop'] else 'open-loop'} · "
            f"{'shuffled-null' if cfg['shuffle_null'] else 'real geometry'} · target I{cfg['target_ch']} · step {snapshot['step']}",
            style="dim",
        ),
    )
    detectors = Table.grid(padding=(0, 3))
    phases_txt = Text("  ".join(f"E{i}:{snapshot['phases'][i]:+.2f}" for i in range(8)), style="magenta")
    spark = Sparkline(snapshot["snr_history"] or [0.0], max_width=56)
    body = Table.grid(padding=(1, 1))
    body.add_row(Text("\n".join(_bars(snapshot["intensities"], cfg["target_ch"])), style="yellow"))
    body.add_row(phases_txt)
    body.add_row(Text(f"routing SNR @ target: {snapshot['snr_db']:.2f} dB · efficiency: {_fmt(snapshot['transmission_efficiency'])}", style="cyan"))
    body.add_row(spark)
    body.add_row(Text("\n".join(_gates_lines(snapshot["gate_report"]))))
    body.add_row(Text("\n".join(_hnc_lines(snapshot["hnc_telemetry"])), style="dim"))
    body.add_row(Text(_dwc_line(), style="cyan"))
    prov = snapshot["provenance"]
    body.add_row(
        Text(
            f"{prov['sample_id']} · {prov['source_kind']} · seed {prov['seed']} · sha256 {prov['digest_sha256'][:16]}… · "
            f"material: {snapshot.get('material_note', '—')} | "
            f"figures measured live; internal comparisons only",
            style="dim italic",
        )
    )
    return Panel(body, title=header, border_style="cyan")


def build_plain_render(snapshot):
    cfg = snapshot["config"]
    lines = [
        f"OBSIDIAN WAVE · LIVE | {cfg['modality']} | {'closed' if cfg['closed_loop'] else 'open'} | "
        f"{'null' if cfg['shuffle_null'] else 'real'} | target I{cfg['target_ch']} | step {snapshot['step']}",
        "-" * 64,
        *_bars(snapshot["intensities"], cfg["target_ch"]),
        "phases: " + "  ".join(f"E{i}:{snapshot['phases'][i]:+.2f}" for i in range(8)),
        f"routing SNR @ target: {snapshot['snr_db']:.2f} dB | efficiency: {_fmt(snapshot['transmission_efficiency'])}",
        *_gates_lines(snapshot["gate_report"]),
        *_hnc_lines(snapshot["hnc_telemetry"]),
        _dwc_line(),
        "-" * 64,
    ]
    return "\n".join(lines)


def render_once(seconds: float = 1.5) -> str:
    """Start a live run, let it step briefly, render one frame, and stop."""
    run = WaveLiveRun()
    run.start()
    try:
        time.sleep(seconds)
        snapshot = run.snapshot()
    finally:
        run.stop()
    console = Console(record=True) if _HAS_RICH else None
    if console is not None:
        console.print(build_rich_render(snapshot))
        return console.export_text()
    return build_plain_render(snapshot)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Aureon obsidian-wave live terminal dashboard")
    parser.add_argument("--modality", default="rf", choices=sorted(("rf", "acoustic")))
    parser.add_argument("--open-loop", action="store_true")
    parser.add_argument("--shuffle-null", action="store_true")
    parser.add_argument("--target-ch", type=int, default=2, choices=(0, 1, 2, 3))
    parser.add_argument("--once", action="store_true", help="render one frame and exit")
    parser.add_argument("--refresh-hz", type=float, default=4.0)
    args = parser.parse_args(argv)

    run = WaveLiveRun(
        modality=args.modality,
        closed_loop=not args.open_loop,
        shuffle_null=args.shuffle_null,
        target_ch=args.target_ch,
    )
    run.start()
    try:
        if args.once:
            time.sleep(1.5)
            snapshot = run.snapshot()
            if _HAS_RICH:
                Console().print(build_rich_render(snapshot))
            else:  # pragma: no cover - fallback path
                print(build_plain_render(snapshot))
            return 0
        if _HAS_RICH:
            console = Console()
            with Live(build_rich_render(run.snapshot()), refresh_per_second=args.refresh_hz, screen=True) as live:
                while True:
                    time.sleep(1.0 / max(args.refresh_hz, 0.1))
                    live.update(build_rich_render(run.snapshot()))
        else:  # pragma: no cover - fallback path
            while True:
                print("\033[2J\033[H" + build_plain_render(run.snapshot()), flush=True)
                time.sleep(0.5)
    except KeyboardInterrupt:
        return 0
    finally:
        run.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
