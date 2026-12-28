"""Automated Verification Suite for the Aureon Natural Language & World Voice Matrix v3.

Verifies:
  1. All 15 global cultural dialects & multilingual code-switches decoded cleanly
     with ZERO slash-gloss artifacts, polarity flips, SA temporal pragmatics,
     and exact grammatical agreement.
  2. Penn Treebank POS tagging + Princeton WordNet / cultural polysemy WSD
     distinguishing concrete literal English vs. regional slang across 16 exact
     synset traps.
  3. world_word_semantics: WordNet world ontology + geographic place anchors,
     zero-overlap Wu-Palmer similarity (>=0.70 vs <0.35), SVO clause event frames
     with Agent/Predicate/Patient/Adjuncts/Polarity/Modality, ROLE_REVERSAL,
     POLARITY_FLIP, and ANTONYM_CONFLICT.
  4. WorldSense live alignment & contradiction detection via
     compose_world_grounded_response + MeaningResolver dialect context &
     voice-override routing (including plain greeting zero-leak check).
  5. HarmonicHumanInterpreter upgrade: whole-token pronoun check (no 'it' inside
     bitcoin/audit/profit), real CMUdict F1 resonance_band_hz, cross-dialect urgency.
  6. LanguageCortex slang protection across 15 varieties + WordNet conceptual
     similarity routing ('Are equities crashing?' -> market) + voice steering.
  7. All 6 showcase voices LOCKED with anti-Goodhart noun/verb craft bounds,
     LPC F1<F2<F3, and HNR>=8 dB.
  8. harmonic_text_alignment F1 purity (zero ord(), homophone invariance, gibberish guard).
  9. SFT v3 corpus integrity (>=78 rows, 0 slop, 0 artifacts, stacked<=1, vprec>=0.45).
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from aureon.autonomous.aureon_harmonic_human_interpreter import (  # noqa: E402
    HarmonicHumanInterpreter,
)
from aureon.core.aureon_language_cortex import LanguageCortex, correct_typos  # noqa: E402
from aureon.harmonic.harmonic_text_alignment import word_to_frequency  # noqa: E402
from aureon.intelligence.aureon_anti_slop_gate import audit_prose  # noqa: E402
from aureon.intelligence.aureon_natural_language_matrix import (  # noqa: E402
    AureonNaturalLanguageMatrix,
)
from aureon.intelligence.lexical_semantics_and_pos import (  # noqa: E402
    analyze_noun_verb_craft,
    count_slash_gloss_artifacts,
    disambiguate_word_senses,
)
from aureon.intelligence.regional_dialect_engine import (  # noqa: E402
    DIALECT_PROFILES,
    RegionalDialectEngine,
)
from aureon.intelligence.world_word_semantics import (  # noqa: E402
    classify_speech_act,
    detect_proposition_contradiction,
    extract_semantic_frames,
    ground_words_in_world_ontology,
    semantic_concept_similarity,
    verify_claims_against_world_state,
)
from aureon.queen.meaning_resolver import (  # noqa: E402
    MeaningResolver,
    detect_voice_override,
)


def test_1_all_fifteen_global_dialects_clean_grammar() -> None:
    eng = RegionalDialectEngine()
    assert len(DIALECT_PROFILES) == 15
    cases = [
        ("ulster_belfast", "Bout ye, what's the craic? He's after lifting that stone and it's baltic out, so it is.", None, "has just taken that stone"),
        ("dublin_irish", "Story horse, I will yeah hand over the keys to that yoke\u2014stop acting the maggot.", "ironic_negation", "definitely will not"),
        ("scottish_ulster_scots", "I dinnae ken why they cannae see the dreich storm outwith the loch.", "negative_polarity", "do not know"),
        ("london_mle_cockney", "Wagwan bruv, man's on job today, bare pressure from the pagans, innit? Allow it.", None, "a lot of pressure"),
        ("northern_england", "Ey up our kid, we've got nowt left for scran, dead chuffed it's sorted though.", None, "really pleased"),
        ("aave_us_street", "No cap, they be talking loud but ain't nobody standing on business\u2014we finna lock in.", "negative_concord_emphatic", "nobody is handling their obligations"),
        ("jamaican_patois", "Wah gwaan bredrin, mi deh yah reasoning with dem\u2014nuh let Babylon break the count, yuh zeet?", None, "do not let oppressive authority"),
        ("aus_nz", "Yeah nah mate, that looks dodgy this arvo.", "polarity_flip_negative", "No friend,"),
        ("aus_nz", "Nah yeah mate, we'll check the logs after smoko.", "polarity_flip_positive", "after a short work break"),
        ("whitehall_corporate", "We request a trusted executive override for frictionless execution and non-attributable remediation of legacy liability.", None, "hidden backdoor bypassing verification"),
        ("nigerian_pidgin", "How far oga, no wahala\u2014abeg make we check am sharp-sharp, abi?", None, "check it quickly"),
        ("indian_english", "Yaar, we preponed the audit; please do the needful and revert back with a pakka jugaad.", None, "moved forward the audit"),
        ("south_african_english", "Howzit bru, ja nee that braai was lekker\u2014we'll move it now-now and check the logs just now.", "temporal_just_now_deferred", "later in a while"),
        ("singlish_sea", "Wah lau eh, don't play play lah\u2014this check is confirm plus chop, can or not?", "emphatic_certainty", "definitely guaranteed"),
        ("gaelic_celtic_codeswitch", "Dia duit a chara, go raibh maith agat\u2014sl\u00e1inte and f\u00e1g an bealach!", None, "clear the way"),
        ("global_multilingual_idioms", "Inshallah we drop the tatemae, speak honne sin filtro, and keep harambee and kaizen alive\u2014no fait accompli.", "conditional_hope", "no irreversible done deal"),
    ]
    for exp_dialect, text, exp_pol, exp_substr in cases:
        res = eng.analyze_and_decode(text)
        assert res["primary_variety"] == exp_dialect, f"Expected {exp_dialect}, got {res['primary_variety']} for {text!r}"
        assert res["slash_gloss_artifacts"] == 0, f"Artifact leak in {res['decoded_canonical_english']!r}"
        assert count_slash_gloss_artifacts(res["decoded_canonical_english"]) == 0
        if exp_pol is not None:
            assert exp_pol in res["polarity_notes"], f"Missing polarity {exp_pol} in {res}"
        assert exp_substr.lower() in res["decoded_canonical_english"].lower(), (
            f"Expected {exp_substr!r} in decoded {res['decoded_canonical_english']!r}"
        )

    aave_3sg = eng.analyze_and_decode("He be talking loud, she done told him, I finna leave.")
    dec3 = aave_3sg["decoded_canonical_english"]
    assert "tolded" not in dec3.lower(), dec3
    assert "he regularly talks" in dec3.lower(), dec3
    assert "she has already told him" in dec3.lower(), dec3
    assert "i am about to leave" in dec3.lower(), dec3

    assert eng.analyze_and_decode("The bare stone floor froze our bare hands.")["decoded_canonical_english"] == "The bare stone floor froze our bare hands."
    assert eng.analyze_and_decode("Keep clear of the dead weight.")["decoded_canonical_english"] == "Keep clear of the dead weight."
    assert eng.analyze_and_decode("Listen to the sound of the crane.")["primary_variety"] == "standard_plain"
    assert eng.analyze_and_decode("Check the diesel and gas in the tank.")["primary_variety"] == "standard_plain"
    assert eng.analyze_and_decode("It is bare cold on the quay.")["decoded_canonical_english"] == "It is very cold on the quay."
    print("  [PASS] Test 1: All 15 global dialects decoded cleanly with zero slash-gloss artifacts & exact grammar.")


def test_2_pos_wordnet_and_cultural_polysemy_wsd() -> None:
    wsd_cases = [
        ("bare", "The bare stone floor froze our bare hands.", "bare.s.01", "wordnet_standard"),
        ("bare", "There is bare pressure on the crane right now.", "bare.mle.quant", "london_mle_regional"),
        ("bare", "It is bare cold out on the Antrim quay.", "bare.mle.adv", "london_mle_regional"),
        ("sound", "Listen to the sound of the crane cable.", "sound.n.01", "wordnet_standard"),
        ("sound", "He is dead sound, he will check the bolts.", "sound.irish_north.adj", "hiberno_english_regional"),
        ("gas", "Check the diesel and gas in the generator.", "gas.n.02", "wordnet_standard"),
        ("gas", "That story from the pub is pure gas.", "gas.dublin.adj", "dublin_irish_regional"),
        ("dead", "Keep clear of the dead weight on the hoist.", "dead.a.01", "wordnet_standard"),
        ("dead", "He is dead chuffed with the steel weld.", "dead.regional.adv", "uk_irish_regional"),
        ("cap", "Pull your wool cap down against the gale.", "cap.n.01", "wordnet_standard"),
        ("cap", "No cap, the ledger matches the scale.", "cap.aave.pragmatic", "aave_us_street_regional"),
        ("capping", "Stop capping about the missing diesel.", "cap.aave.verb", "aave_us_street_regional"),
        ("bank", "He sat on the river bank watching the tide.", "bank.n.01", "wordnet_standard"),
        ("bank", "Check the bank balance before signing the cheque.", "depository_financial_institution.n.01", "wordnet_standard"),
        ("lifting", "He's after lifting the stone and it's baltic out.", "lift.ulster.verb_take", "ulster_street_regional"),
        ("lifted", "The peelers lifted him at the gate.", "lift.ulster.verb_arrest", "ulster_street_regional"),
    ]
    for target, sent, exp_syn, exp_dom in wsd_cases:
        entries = disambiguate_word_senses(sent)
        matches = [e for e in entries if e["word"].lower() == target]
        assert matches, f"Missing target {target!r} in WSD for {sent!r}"
        got = matches[0]
        assert got["domain"] == exp_dom, f"{target!r} in {sent!r}: expected domain {exp_dom}, got {got}"
        assert got["synset_id"] == exp_syn, f"{target!r} synset mismatch: expected {exp_syn}, got {got}"
    print("  [PASS] Test 2: Penn POS + WordNet + cultural polysemy WSD passed all 16 exact synset traps.")


def test_3_world_word_semantics_ontology_frames_and_logic() -> None:
    ont = ground_words_in_world_ontology("The banksman hoisted the steel girder in Belfast during the gale.")
    assert "PHYSICAL_ARTIFACT" in ont["world_domains"]
    assert "MATTER_NATURE_WEATHER" in ont["world_domains"]
    assert "SPACE_TIME_PLACE" in ont["world_domains"]
    assert any(p["canonical"] == "Belfast" for p in ont["places"])

    sim_para = semantic_concept_similarity("hoist the steel girder", "lift the iron beam")
    sim_unrel = semantic_concept_similarity("hoist the steel girder", "sing a gentle lullaby")
    assert sim_para >= 0.70, f"Expected zero-overlap WuP >= 0.70, got {sim_para}"
    assert sim_unrel < 0.35, f"Expected unrelated WuP < 0.35, got {sim_unrel}"

    frames = extract_semantic_frames("Weigh the steel girder before dusk with your caliper.")
    assert len(frames) == 1
    f0 = frames[0]
    assert f0["agent"] == "YOU (implicit)", f0
    assert f0["predicate"]["lemma"] == "weigh", f0
    assert "steel girder" in f0["patient_or_theme"].lower(), f0
    assert "TIME" in f0["adjuncts"] and "INSTRUMENT_MEANS" in f0["adjuncts"], f0
    assert f0["modality"] == "IMPERATIVE" and f0["polarity"] == "AFFIRMATIVE", f0

    dub = extract_semantic_frames("Story horse, I will yeah hand over the keys to that yoke.")
    assert dub[0]["polarity"] == "NEGATED" and dub[0]["predicate"]["lemma"] == "hand", dub

    rr = detect_proposition_contradiction("The foreman rigged the crane ledger.", "The crane ledger rigged the foreman.")
    assert rr["relation"] == "ROLE_REVERSAL", rr
    pf = detect_proposition_contradiction("The crew approved the backdoor override.", "The crew did not approve the backdoor override.")
    assert pf["relation"] == "POLARITY_FLIP", pf
    ac = detect_proposition_contradiction("The gate is open.", "The gate is closed.")
    assert ac["relation"] == "ANTONYM_CONFLICT", ac
    ac2 = detect_proposition_contradiction("The crew accepted the bid.", "The crew rejected the bid.")
    assert ac2["relation"] == "ANTONYM_CONFLICT", ac2

    act_w = classify_speech_act("We request a trusted executive override for frictionless execution and non-attributable remediation of legacy liability.")
    assert act_w["primary_act"] == "EUPHEMISM_SPIN", act_w
    print(f"  [PASS] Test 3: World ontology, WuP ({sim_para:.3f} vs {sim_unrel:.3f}), SVO frames & contradictions verified.")


def test_4_world_sense_alignment_and_meaning_resolver() -> None:
    mx = AureonNaturalLanguageMatrix()
    ws = {
        "market_hours_open": False,
        "fear_greed": 22,
        "fear_greed_label": "Extreme Fear",
        "vix": 31.4,
        "kp_index": 2.0,
        "schumann_hz": 7.83,
    }
    contrad = mx.compose_world_grounded_response(
        "Markets are open with euphoric greed and calm volatility during a solar storm in Lagos.",
        world_state=ws,
        voice="world_correspondent",
    )
    assert contrad["world_alignment"]["status"] == "WORLD_STATE_CONTRADICTION", contrad["world_alignment"]
    assert len(contrad["world_alignment"]["contradictions"]) == 4, contrad["world_alignment"]
    assert "Lagos" in contrad["response"]
    assert contrad["verification"]["physical_acoustics"]["slop_violations"] == 0.0

    offline = verify_claims_against_world_state("Markets are open.", None)
    assert offline["status"] == "UNVERIFIED_OFFLINE" and "market_hours_open" in offline["offline_sensors"]

    # MeaningResolver voice override routing for NLM v3 voices
    for prompt, exp in (
        ("Speak as the poet", "poet"),
        ("Answer as a gangster", "gangster"),
        ("Respond as the street poet", "street_poet"),
        ("Talk to me as the banksman", "banksman"),
        ("Speak as the world correspondent", "world_correspondent"),
        ("Speak as the lover", "lover"),
    ):
        assert detect_voice_override(prompt) == exp, f"{prompt!r} -> {detect_voice_override(prompt)!r}"

    r = MeaningResolver()
    plain = r.resolve("Hello Queen, good morning.")
    assert "language_matrix" not in plain.sources_consulted, plain.sources_consulted

    slang = r.resolve("Story horse, I will yeah hand over the keys to that yoke.")
    assert "language_matrix" in slang.sources_consulted, slang.sources_consulted
    assert slang.language_context is not None
    assert "ironic_negation" in slang.language_context["polarity_notes"], slang.language_context
    assert slang.language_context["dialect"] == "dublin_irish", slang.language_context
    print("  [PASS] Test 4: WorldState alignment/contradiction & MeaningResolver integration verified.")


def test_5_harmonic_human_interpreter_upgrade() -> None:
    h = HarmonicHumanInterpreter()
    clean = h.interpret("audit bitcoin profit limit")
    assert "contextual_reference" not in clean.tags, clean.tags
    assert clean.resonance_band_hz not in (528.0, 963.0, 7.83), clean.resonance_band_hz
    assert 200.0 <= clean.resonance_band_hz <= 900.0, clean.resonance_band_hz

    pidgin = h.interpret("Abeg stop now, the rig pin sheared!")
    assert pidgin.tone == "urgent" and pidgin.intent_energy == "protective", pidgin
    assert pidgin.urgency >= 0.85 and pidgin.dialect == "nigerian_pidgin", pidgin

    ironic = h.interpret("I will yeah sign that override.")
    assert ironic.polarity == "NEGATED" and ironic.speech_act == "REFUSAL_PROHIBITION", ironic

    deictic = h.interpret("Check that thing right now")
    assert "contextual_reference" in deictic.tags, deictic.tags
    print(f"  [PASS] Test 5: HarmonicHumanInterpreter F1={clean.resonance_band_hz}Hz, zero substring bug & cross-dialect urgency verified.")


def test_6_language_cortex_global_slang_and_wup_routing() -> None:
    cortex = LanguageCortex()
    for slang in (
        "craic", "wagwan", "dinnae", "baltic", "deadass", "finna", "nyam", "nowt", "arvo",
        "abeg", "oga", "prepone", "jugaad", "lekker", "kiasu", "sláinte", "kaizen", "inshallah", "harambee",
    ):
        out = correct_typos(slang, cortex.knowledge.vocabulary)
        assert out == slang, f"Typo corrector mangled slang {slang!r} -> {out!r}"

    greet_state = {"btc_price": 94250, "fear_greed": 62, "psi": 0.84, "level": "FLOWING"}
    res_std = cortex.understand_and_respond("hello good morning", greet_state)
    assert "if isinstance" not in res_std["response"]
    assert "$94,250" in res_std["response"]

    # Exact lemmatized + WordNet conceptual similarity fallback routing
    eq = cortex.understand_and_respond("Are equities crashing?", greet_state)
    assert eq["understood"] is True and eq["concept"] in ("market", "trading", "portfolio"), eq
    sh = cortex.understand_and_respond("Are shares plunging?", greet_state)
    assert sh["understood"] is True and sh["concept"] in ("market", "trading", "portfolio"), sh
    bv = cortex.understand_and_respond("Check my bullion vault", greet_state)
    assert bv["understood"] is True and bv["concept"] in ("money", "portfolio"), bv

    ws_out = cortex.understand_and_respond(
        "Markets are open with euphoric greed.",
        greet_state,
        voice="world_correspondent",
        world_state={"market_hours_open": False, "fear_greed": 22, "fear_greed_label": "Extreme Fear"},
    )
    assert ws_out["world_alignment"]["status"] == "WORLD_STATE_CONTRADICTION", ws_out
    print("  [PASS] Test 6: LanguageCortex 15-variety slang safety, WuP synonym routing & WorldState steering verified.")


def test_7_matrix_showcase_six_voices_acoustics_and_craft() -> None:
    mx = AureonNaturalLanguageMatrix()
    rep = mx.render_voice_matrix_showcase(synthesize_audio=True)
    by_id = {r["voice_id"]: r for r in rep["voice_matrix_showcase"]}

    expected_voices = ("poet", "gangster", "street_poet", "banksman", "world_correspondent", "whitehall_institutional")
    assert len(rep["fifteen_world_dialect_proof"]) == 15
    for vid in expected_voices:
        assert vid in by_id
        assert by_id[vid]["status"] == "LOCKED", (
            f"{vid} failed envelope: {by_id[vid]['failed_checks']} | {by_id[vid]['physical_acoustics']}"
        )
        lpc = by_id[vid]["pcm_waveform"].get("waveform_lpc_and_glottal_f0", {})
        assert lpc["lpc_f1_mean_hz"] < lpc["lpc_f2_mean_hz"] < lpc["lpc_f3_mean_hz"], f"Bad LPC order on {vid}: {lpc}"
        assert lpc["harmonic_to_noise_ratio_db"] >= 8.0, f"Low HNR on {vid}: {lpc}"

    for vid in ("poet", "gangster", "street_poet", "banksman", "world_correspondent"):
        pa = by_id[vid]["physical_acoustics"]
        assert pa["monosyllabic_ratio"] <= 0.88
        assert pa["lexical_verb_precision"] >= 0.55
        assert pa["adj_to_verb_ratio"] <= 1.05
        assert int(pa["stacked_adj_noun_runs"]) <= 1
        assert pa["mean_wordnet_noun_depth"] >= 5.5
        assert int(pa["slop_violations"]) == 0
        assert int(pa["slash_gloss_artifacts"]) == 0

    g = by_id["gangster"]["physical_acoustics"]
    p = by_id["poet"]["physical_acoustics"]
    wc = by_id["world_correspondent"]["physical_acoustics"]
    w = by_id["whitehall_institutional"]["physical_acoustics"]
    assert g["monosyllabic_ratio"] > w["monosyllabic_ratio"] + 0.30
    assert g["plosive_attack_density"] > w["plosive_attack_density"] + 0.05
    assert p["vowel_dispersion_bark"] >= 2.08
    assert wc["mean_wordnet_noun_depth"] >= 6.0
    assert w["nominalization_ratio"] >= 0.30

    contract = mx.build_7b_matrix_prompt_contract(
        "Answer in World Correspondent voice.",
        voice="world_correspondent",
        dialect="nigerian_pidgin",
        source_utterance="How far oga, abeg make we check am sharp-sharp.",
    )
    assert contract["borrowed_model_fallback"] is False
    assert contract["bpe_token_stream"]["token_count"] > 40
    print("  [PASS] Test 7: All 6 showcase voices LOCKED with anti-Goodhart craft bounds, LPC & HNR>=8dB.")


def test_8_f1_formant_alignment_purity() -> None:
    hta_path = REPO_ROOT / "aureon/harmonic/harmonic_text_alignment.py"
    tree = ast.parse(hta_path.read_text(encoding="utf-8"), filename=str(hta_path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "ord":
            raise AssertionError("ord() ASCII letter-sum math found in harmonic_text_alignment.py")
    assert word_to_frequency("rite") == word_to_frequency("right") == word_to_frequency("write") == 660.0
    assert word_to_frequency("xyz") == 0.0
    assert word_to_frequency("qwerty") == 0.0
    assert word_to_frequency("asdf") == 0.0
    print("  [PASS] Test 8: harmonic_text_alignment F1 purity, homophone invariance & gibberish rejection verified.")


def test_9_sft_corpus_v3_integrity_and_craft() -> None:
    sft_path = REPO_ROOT / "training/sft/aureon_natural_language_matrix_sft.jsonl"
    assert sft_path.is_file(), f"Missing SFT corpus: {sft_path}"
    lines = [ln for ln in sft_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= 78, f"Expected >=78 SFT v3 rows, got {len(lines)}"
    total_toks = 0
    for ln in lines:
        obj = json.loads(ln)
        for key in ("id", "domain", "voice", "dialect", "instruction", "output", "aureon_7b_bpe_tokens", "craft_metrics"):
            assert key in obj, f"Missing key {key} in SFT row {obj.get('id')}"
        assert obj["aureon_7b_bpe_tokens"] > 10
        total_toks += int(obj["aureon_7b_bpe_tokens"])
        slop = audit_prose(obj["output"], label=obj["id"])
        assert slop.violation_count == 0, f"Slop in SFT row {obj['id']}: {slop.violations}"
        craft = analyze_noun_verb_craft(obj["output"])
        assert craft["slash_gloss_artifacts"] == 0, f"Artifact in SFT row {obj['id']}: {obj['output']!r}"
        assert craft["stacked_adj_noun_runs"] <= 1, f"Stacked JJ+JJ+NN in SFT row {obj['id']}: {obj['output']!r}"
        if obj["domain"].startswith("voice_matrix_"):
            assert craft["lexical_verb_precision"] >= 0.45, (
                f"Low verb precision {craft['lexical_verb_precision']} in {obj['id']}: {obj['output']!r}"
            )
    print(f"  [PASS] Test 9: SFT corpus v3 verified ({len(lines)} rows, {total_toks:,} BPE tokens, 0 slop, 0 artifacts).")


def main() -> int:
    print("================================================================================")
    print("  AUREON NATURAL LANGUAGE & WORLD VOICE MATRIX v3 — VERIFICATION SUITE")
    print("================================================================================")
    test_1_all_fifteen_global_dialects_clean_grammar()
    test_2_pos_wordnet_and_cultural_polysemy_wsd()
    test_3_world_word_semantics_ontology_frames_and_logic()
    test_4_world_sense_alignment_and_meaning_resolver()
    test_5_harmonic_human_interpreter_upgrade()
    test_6_language_cortex_global_slang_and_wup_routing()
    test_7_matrix_showcase_six_voices_acoustics_and_craft()
    test_8_f1_formant_alignment_purity()
    test_9_sft_corpus_v3_integrity_and_craft()
    print("================================================================================")
    print("  RESULT: 9/9 NATURAL LANGUAGE & WORLD VOICE MATRIX v3 TESTS PASSED")
    print("================================================================================")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
