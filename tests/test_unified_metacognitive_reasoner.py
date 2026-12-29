"""Unit tests for Aureon-OS Unified Deep Reasoning & Metacognitive Layer."""

from __future__ import annotations

from aureon.intelligence.unified_metacognitive_reasoner import (
    decompose_conceptual_subqueries,
    is_complex_conceptual_prompt,
    run_unified_metacognitive_reasoning,
)


def test_concept_decomposer_handles_diverse_novel_prompts() -> None:
    assert is_complex_conceptual_prompt("Hello there") is False
    assert is_complex_conceptual_prompt(
        "If Alice and Bob share maximally entangled Bell-state qubits, why can Alice NOT transmit a faster-than-light bit?"
    ) is True
    assert is_complex_conceptual_prompt(
        "In the special-relativistic twin paradox, what breaks the symmetry so the traveling twin is younger?"
    ) is True

    sq_bell = decompose_conceptual_subqueries(
        "If Alice and Bob share maximally entangled Bell-state qubits, why can Alice NOT transmit a faster-than-light bit even though correlations violate Bell's inequality?"
    )
    assert any("no-communication" in s.lower() or "bell" in s.lower() for s in sq_bell)

    sq_twin = decompose_conceptual_subqueries(
        "In the special-relativistic twin paradox, what breaks the symmetry so the traveling twin is younger?"
    )
    assert any("twin paradox" in s.lower() for s in sq_twin)

    sq_arrow = decompose_conceptual_subqueries(
        "Why does Arrow's impossibility theorem show that no ranked voting system can satisfy all fairness axioms simultaneously?"
    )
    assert any("arrow" in s.lower() and "impossibility" in s.lower() for s in sq_arrow)


def test_five_w_metacognitive_mirror_blocks_hallucination_and_accepts_grounded_7b() -> None:
    fake_rec = {
        "layer": "Layer 01",
        "truth_status": "source_linked",
        "source": "deep_reasoning_wikipedia_full",
        "pinned_url": "https://en.wikipedia.org/wiki/No-communication_theorem",
        "title": "No-communication theorem",
        "snippet": (
            "The no-communication theorem states that during measurement of an entangled quantum state, "
            "it is not possible for one observer to communicate information to another observer faster than light "
            "because the reduced density matrix of Bob's subsystem is independent of Alice's local measurement choice; "
            "a subluminal classical channel is required to compare correlations."
        ),
        "observedAt": "2026-12-29T14:40:00Z",
        "retrievedAt": "2026-12-29T14:40:01Z",
        "stale": False,
        "orders": 0,
        "observation_only": True,
    }

    # Case 1: Hallucinated 7B draft with fake Zenodo DOI -> 5-W Mirror catches & corrects it
    bad_llm = lambda *a, **kw: {"ok": True, "text": "Einstein-Hking Negivent Field DOI: 10.5281/zenodo.9999999."}
    res_bad = run_unified_metacognitive_reasoning(
        "Why can Alice not signal Bob faster than light with Bell-state entanglement?",
        llm_query_fn=bad_llm,
        fetch_fn=lambda sq, q: fake_rec,
        max_subqueries=1,
    )
    assert res_bad["ok"] is True
    assert res_bad["orders"] == 0
    assert res_bad["five_w_reflection"]["verdict"] == "METACOGNITIVE_MIRROR_CORRECTED"
    assert res_bad["five_w_reflection"]["retried"] is True
    assert "reduced density matrix" in res_bad["reply"].lower()
    assert res_bad["ingested"][0]["fold"]["chirp_emitted"] is True

    # Case 2: Grounded 7B draft -> 5-W Mirror accepts it cleanly
    good_llm = lambda *a, **kw: {
        "ok": True,
        "text": (
            "By the no-communication theorem, Alice cannot signal Bob faster than light because Bob's reduced density "
            "matrix remains independent of Alice's measurement angle, and a classical channel is required to compare outcomes."
        ),
    }
    res_good = run_unified_metacognitive_reasoning(
        "Why can Alice not signal Bob faster than light with Bell-state entanglement?",
        llm_query_fn=good_llm,
        fetch_fn=lambda sq, q: fake_rec,
        max_subqueries=1,
    )
    assert res_good["ok"] is True
    assert res_good["five_w_reflection"]["verdict"] == "GROUNDED_7B_SYNTHESIS"
    assert "no-communication theorem" in res_good["reply"].lower()
