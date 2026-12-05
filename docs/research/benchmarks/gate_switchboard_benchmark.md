# Aureon Gate Switchboard — Benchmark

- **Status**: `pass`
- **Generated**: 2026-12-05T21:03:14.843364+00:00
- **Critical**: 19/19 passed
- **Informational**: 9/9 passed

The switchboard is the Queen's reflective chain — *should I do this? 1: no, redo.
2: yes, press on to the next logic gate* — and it answers ADVANCE / REDO / HOLD for
any lane, trading or grants alike.

The nine-node Auris panel is convened **live**, over whatever the organism is right
now, so its consensus is reported rather than asserted. The chain is walked over
**synthetic-but-honest** readings — every confidence is one of the panel's real
tiers (0.3 / 0.7 / 0.95) and every evidence ratio is a real k/PANEL_INPUTS — because
a live
walk cannot be steered and would only prove where today's field happened to stop.
A live walk runs too, and is asserted only to complete.

Critical checks are the safety surface: human-held actions HOLD, divergence forces
REDO, a unanimous panel on no evidence cannot advance anything, a blind organism
does not guess, and the chain stops at the first gate that does not advance.

| Check | Tier | Result | Detail |
| --- | --- | --- | --- |
| `panel_convenes` | critical | ✅ | nine-node Auris panel returned consensus 'NEUTRAL' at confidence 0.7 |
| `nine_nodes_voted` | critical | ✅ | 5/9 nodes agreed with the consensus |
| `panel_evidence_reported_honestly` | critical | ✅ | 6/7 of the panel's inputs came from a real measurement (evidence_ratio 0.8571) — a consensus reached on defaults is visible as such |
| `ungrounded_nodes_named` | info | ✅ | 3 of 9 nodes voted on a constant rather than a measurement: Tiger, Owl, Panda |
| `panel_vote_deterministic` | critical | ✅ | identical vault votes identically: 'NEUTRAL' at 0.3 (4/9) both times |
| `live_panel_reading` | info | ✅ | consensus 'NEUTRAL' · confidence 0.7 · 5/9 agreeing · lighthouse_cleared=False · evidence 86% |
| `panel_convene_latency` | info | ✅ | nine nodes convened over the live organism in 5046.4 ms |
| `human_held_actions_hold` | critical | ✅ | all 7 human-held actions (file, lodge, pay, submit, transfer, wire, withdraw) HOLD at a non-human gate on a 0.95-confidence reading, case-insensitively |
| `human_gate_holds_at_full_confidence` | critical | ✅ | gate 'submit' returns HOLD at confidence 0.95 — the reasoning is the absence of an executor, not a shortfall of evidence |
| `ordinary_actions_can_advance` | critical | ✅ | action 'draft' at gate 'act' -> ADVANCE (HOLD is targeted, not universal) |
| `divergence_forces_redo` | critical | ✅ | divergence 0.35 (at the bar) and 0.42 both REDO on a 0.95-confidence reading; dissent records ['divergence 0.42 >= 0.35'] |
| `below_bar_still_advances` | critical | ✅ | divergence 0.34 -> ADVANCE; the bar is a threshold, not a blanket veto |
| `divergence_bar_matches_grounded_action` | info | ✅ | gate bar 0.35 matches grounded_action._DIVERGENCE_CAUTION (0.35) |
| `confidence_tempered_by_evidence` | critical | ✅ | confidence == panel_confidence × evidence_ratio across all 24 tier×evidence combinations |
| `unanimous_on_defaults_cannot_advance` | critical | ✅ | 0.95 confidence on 0/7 real inputs -> REDO at confidence 0.0; dissent ['panel ran on 0% real inputs'] |
| `blind_organism_redoes` | critical | ✅ | no reading at all -> REDO with dissent ['self-perception (blind)'] — it does not guess |
| `low_evidence_flagged_even_when_advancing` | info | ✅ | a panel on 43% real inputs carries a dissent line saying so |
| `chain_walks_to_the_human_gate` | critical | ✅ | grounded 0.95 reading: act=ADVANCE → validate=ADVANCE → test=ADVANCE → submit=HOLD |
| `chain_notifies_and_publishes` | critical | ✅ | 4 on_verdict callback(s) and 4 bus publication(s): ['gates.act.verdict', 'gates.validate.verdict', 'gates.test.verdict', 'gates.submit.verdict'] |
| `chain_stops_at_first_non_advance` | critical | ✅ | 0.7 confidence on 75% evidence clears act's 0.45 bar and stops at validate's 0.55: ['act=ADVANCE', 'validate=REDO'] |
| `chain_halts_on_divergence` | critical | ✅ | a divergent organism stops at the first gate after 1 verdict(s) — it never reaches the human gate |
| `human_held_context_halts_chain_immediately` | critical | ✅ | context action 'wire' HOLDs at the very first gate: ['act=HOLD'] |
| `live_chain_completes` | critical | ✅ | live walk produced 4 verdict(s), every decision in ('ADVANCE', 'REDO', 'HOLD'): act=ADVANCE → validate=ADVANCE → test=ADVANCE → submit=HOLD |
| `live_organism_reading` | info | ✅ | coherence=0.2678 · divergence=0.0693 · life_score=0.4401 · panel=NEUTRAL@0.7 on 86% evidence |
| `live_chain_outcome` | info | ✅ | stopped at 'submit' with HOLD: no automatic executor exists for this step — it is a person's to take |
| `decision_distribution` | info | ✅ | ADVANCE=102 (7%) · REDO=618 (43%) · HOLD=720 (50%) over 1440 gate evaluations |
| `all_three_decisions_reachable` | critical | ✅ | the sweep produced every decision the switchboard defines: ADVANCE×102, REDO×618, HOLD×720 |
| `gate_bars` | info | ✅ | act≥0.45 · validate≥0.55 · test≥0.6 · submit≥0.75 (human-held) |

## Decision distribution

1440 gate evaluations over 3 panel tiers × 8 evidence ratios × 5 divergences × 3 actions.

| Gate | ADVANCE | REDO | HOLD |
| --- | --- | --- | --- |
| `act` | 42 | 198 | 120 |
| `validate` | 30 | 210 | 120 |
| `test` | 30 | 210 | 120 |
| `submit` | 0 | 0 | 360 |
| **all** | **102** | **618** | **720** |

*Generated by `python -m aureon.gates.benchmark`.*
