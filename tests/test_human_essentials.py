"""Regression tests for Human Essentials, everyday Python coding kernels, bug repair, and knowledge fidelity."""

from __future__ import annotations

import datetime as dt

import pytest

from aureon.intelligence.coding_algorithm_kernels import parse_coding_spec
from aureon.intelligence.human_essentials import (
    extract_profile_from_text,
    handle_datetime,
    try_human_essentials,
)
from aureon.intelligence.unified_coding_engine import (
    _build_general_python_smoke_tests,
    is_unified_coding_prompt,
    run_unified_coding_engine,
)
from aureon.operator.sovereign_autonomous_cognition import (
    _AFFECT_RE,
    _ENERGY_RE,
    _GREETING_RE,
    _MARKET_QUERY_RE,
    _OBSIDIAN_RE,
    _STATUS_RE,
    _WORLD_RE,
    _paraphrase_is_faithful,
)
from aureon_fusion.api_communion import (
    _clean_encyclopedia_text,
    _is_derivative_wiki_title,
    _is_unrequested_media_extract,
    _wikipedia_hit_is_relevant,
)


def test_profile_memory_across_turns() -> None:
    assert extract_profile_from_text("i'm tired") == {}
    assert extract_profile_from_text("im a bit tired") == {}
    assert extract_profile_from_text("call me Alex, I'm a teacher based in Edinburgh") == {
        "name": "Alex",
        "occupation": "teacher",
        "location": "Edinburgh",
    }

    hist: list[dict[str, str]] = []
    r1 = try_human_essentials("im sarah, i work as a nurse in dublin", hist)
    assert r1 and r1["handler"] == "profile_memory"
    assert "Sarah" in r1["reply"] and "nurse" in r1["reply"] and "Dublin" in r1["reply"]
    hist.extend([{"role": "user", "content": "im sarah, i work as a nurse in dublin"}, {"role": "assistant", "content": r1["reply"]}])

    r2 = try_human_essentials("whats my name", hist)
    assert r2 and "Sarah" in r2["reply"]
    r3 = try_human_essentials("what do i do for a living", hist)
    assert r3 and "nurse" in r3["reply"]
    r4 = try_human_essentials("where do i live", hist)
    assert r4 and "Dublin" in r4["reply"]


def test_datetime_arithmetic_units_and_reasoning() -> None:
    fixed = dt.datetime(2026, 12, 30, 14, 5, tzinfo=dt.timezone.utc)
    assert "Wednesday 30 December 2026" in (handle_datetime("what's today's date", now=fixed) or "")
    assert "14:05" in (handle_datetime("what time is it", now=fixed) or "")
    assert handle_datetime("what is the time in tokyo", now=fixed) is None

    assert "**391**" in (try_human_essentials("what is 17 times 23", []) or {})["reply"]
    assert "**10**" in (try_human_essentials("whats 12.5% of 80", []) or {})["reply"]
    assert "**23**" in (try_human_essentials("whats 345 divided by 15", []) or {})["reply"]
    assert "**37.78°C**" in (try_human_essentials("convert 100 fahrenheit to celsius", []) or {})["reply"]
    assert "**152.4 cm**" in (try_human_essentials("convert 5 feet to cm", []) or {})["reply"]
    assert "**42.1648 km**" in (try_human_essentials("how many km is 26.2 miles", []) or {})["reply"]

    # Deductive logic & everyday word problems
    assert "**Yes**" in (try_human_essentials("if all dogs are mammals and all mammals are animals, are all dogs animals?", []) or {})["reply"]
    assert "**Not necessarily**" in (try_human_essentials("if all dogs are mammals and all mammals are animals, are all animals dogs?", []) or {})["reply"]
    assert "exact same" in (try_human_essentials("which is heavier, a kilogram of feathers or a kilogram of steel?", []) or {})["reply"]
    assert "£0.05" in (try_human_essentials("a bat and a ball cost £1.10 total, the bat costs £1 more than the ball, how much does the ball cost?", []) or {})["reply"]
    assert "**150 miles**" in (try_human_essentials("if a train travels at 60 mph for 2.5 hours how far does it go?", []) or {})["reply"]
    assert "**£68.00**" in (try_human_essentials("what is 20% off £85", []) or {})["reply"]
    assert "**£22.50**" in (try_human_essentials("split £90 between 4 people", []) or {})["reply"]


def test_code_followups_topic_recall_and_non_code_explain() -> None:
    hist = [
        {"role": "user", "content": "what is photosynthesis"},
        {"role": "assistant", "content": "Photosynthesis converts sunlight into chemical energy."},
        {"role": "user", "content": "whats the weather like in london right now"},
        {"role": "assistant", "content": "Live Weather: London: 6.2 C, Overcast."},
        {"role": "user", "content": "write a python function that counts the words in a sentence"},
        {
            "role": "assistant",
            "content": (
                "```python\nimport re\nfrom collections import Counter\nfrom typing import Dict\n\n"
                "def word_frequency(text: str) -> Dict[str, int]:\n"
                '    """Count words."""\n'
                '    return dict(Counter(re.findall(r"[a-z0-9\']+", text.lower())))\n```'
            ),
        },
    ]

    # Empty-input code modification must insert empty guard and pass sandbox verification
    mod = try_human_essentials("now make it handle empty input", hist)
    assert mod and mod["handler"] == "code_followup_modify"
    assert "if not text:" in mod["reply"] and "return {}" in mod["reply"]

    # Plain-English code explanation
    exp = try_human_essentials("explain it", hist)
    assert exp and exp["handler"] == "code_followup_explain"
    assert "word_frequency" in exp["reply"]

    # Topic recall must NOT match "hot" inside "photosynthesis"
    rec = try_human_essentials("what did i ask you about the weather earlier", hist)
    assert rec and rec["handler"] == "topic_recall"
    assert "london" in rec["reply"].lower()
    assert "photosynthesis" not in rec["reply"].lower()

    # Whole-session recap must pass through to Mode A 32K recall
    assert try_human_essentials("what did we talk about so far", hist) is None

    # Non-code "explain that" explains previous turn without looking up Wikipedia "Explanation"
    non_code_hist = [
        {"role": "user", "content": "what is 20% off £85"},
        {"role": "assistant", "content": "20% off £85 saves **£17.00**, leaving **£68.00**."},
    ]
    nc = try_human_essentials("explain that", non_code_hist)
    assert nc and nc["handler"] == "conversational_followup"
    assert "£68.00" in nc["reply"]


@pytest.mark.parametrize(
    "prompt,expected_family",
    [
        ("write a python function that counts the words in a sentence", "word_frequency"),
        ("write a function to reverse a list in python", "reverse_list"),
        ("write me a python function to reverse a string", "reverse_string"),
        ("write a python function to flatten a nested list", "flatten_list"),
        ("write python code to remove duplicates from a list", "deduplicate_list"),
        ("write a function to check if two strings are anagrams", "is_anagram"),
        ("write me a fizzbuzz in python", "fizzbuzz"),
        ("write a python function to check if a number is prime", "is_prime"),
        ("write a python function to transpose a matrix", "matrix_transpose"),
        ("write a python function to validate an email address", "is_valid_email"),
    ],
)
def test_everyday_coding_kernels_and_static_bug_catcher(prompt: str, expected_family: str) -> None:
    assert is_unified_coding_prompt(prompt) is True
    res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
    assert res["ok"] is True
    assert res["problem_family"] == expected_family
    assert res["security_audit"]["ok"] is True
    assert res["test_pilot"]["ok"] is True
    assert res["test_pilot"]["tests_passed"] >= 2


def test_static_bug_catcher_and_inline_bug_repair() -> None:
    broken_dict_append = (
        "def reverse(nums: list[int], target: int) -> int:\n"
        "    tails: dict[int, int] = {}\n"
        "    tails.append(1)\n"
        "    return len(tails)\n"
    )
    ok, _, reason = _build_general_python_smoke_tests(broken_dict_append, "write a function to reverse a list")
    assert ok is False
    assert "append" in reason

    bug_prompt = (
        "fix this buggy python function: def is_even(n): return n % 2 == 1\n"
        "assert is_even(4) is True\nassert is_even(3) is False"
    )
    spec = parse_coding_spec(bug_prompt)
    assert spec.mode == "repair_buggy_code"
    rep = run_unified_coding_engine(bug_prompt, skip_llm_draft=True, allow_otf_network=False)
    assert rep["ok"] is True
    assert rep["test_pilot"]["tests_passed"] == 2


def test_knowledge_hygiene_status_and_greeting_guards() -> None:
    # Status regex must NOT trigger on everyday English verb "live"
    assert _STATUS_RE.search("how many people live in ireland") is None
    assert _STATUS_RE.search("check live status of the organism") is not None

    # Casual greetings
    assert _GREETING_RE.match("hello mate") is not None

    # Derivative/adaptation title filter
    assert _is_derivative_wiki_title("Romeo + Juliet", "who wrote romeo and juliet") is True
    assert _is_derivative_wiki_title("Eiffel Tower replicas and derivatives", "how tall is the eiffel tower") is True
    assert _is_derivative_wiki_title("Romeo and Juliet", "who wrote romeo and juliet") is False
    assert _is_derivative_wiki_title("Eiffel Tower", "how tall is the eiffel tower") is False

    # Paraphrase fidelity catches garbled terms, proper nouns, and malformed prices
    ev = "Photosynthesis is a system of biological processes by which plants convert sunlight into chemical energy."
    assert _paraphrase_is_faithful("Pohotsynthesis converts sunlight into energy.", ev) is False
    assert _paraphrase_is_faithful("Mount Everest is in the Maangangut Himal range.", "Mount Everest lies in the Mahalangur Himal sub-range.") is False
    assert _paraphrase_is_faithful("Bitcoin is at $59,97.97", "spot_prices_usd={'BTC': '$49,572.40'}", min_coverage=0.0) is False

    # Single-word relevance rejects unrelated TV series
    assert _wikipedia_hit_is_relevant("why do we have seasons", "What We Do in the Shadows (TV series)", "American comedy horror TV series.") is False

    # Everyday questions must NEVER be hijacked by Aureon-internal regexes
    internal_rxs = (_STATUS_RE, _ENERGY_RE, _WORLD_RE, _AFFECT_RE, _MARKET_QUERY_RE, _OBSIDIAN_RE)
    for q in (
        "what is renewable energy",
        "how does an electric field work",
        "how do I open a bank account",
        "what is the balance of power in Europe",
        "how does water flow downhill",
        "tell me about volcanic obsidian glass",
        "how do solar panels work",
        "what causes mood swings",
        "explain the stock market",
        "why do earthquakes happen",
        "what is the price of gold",
    ):
        assert not any(rx.search(q) for rx in internal_rxs), f"Everyday prompt hijacked: {q}"

    # Extract-level media gate rejects unrequested books/editorials/films and keeps real encyclopedia hits
    assert _is_unrequested_media_extract("Stick and Rudder is a book written in 1944 describing how airplanes fly.", "how do airplanes fly") is True
    assert _is_unrequested_media_extract('"Flying Machines Which Do Not Fly" is an editorial published in the New York Times.', "how do airplanes fly") is True
    assert _is_unrequested_media_extract("Why We Sleep is a 2017 popular science book about sleep.", "why do we dream") is True
    assert _is_unrequested_media_extract("An airplane is a fixed-wing aircraft propelled forward by thrust.", "how do airplanes fly") is False

    # Clean encyclopedia text removes IPA/empty pronunciation clutter
    assert _clean_encyclopedia_text("Obsidian (əb-SID-ee-ən ob-) is volcanic glass. Buoyancy (), or upthrust.") == "Obsidian is volcanic glass. Buoyancy, or upthrust."

    # Tightened paraphrase fidelity catches prefix-truncated BPE garbles and mid-word cutoffs
    assert _paraphrase_is_faithful("Electr field work: Field B is in the space with strength E gh/2.", "An electric field surrounds charged particles.") is False
    assert _paraphrase_is_faithful("The 1966 FIFA World Cup was the eth FIFA World Cup, the quadrenial football tourn after 90 minu", "The 1966 FIFA World Cup was the eighth FIFA World Cup, the quadrennial football tournament.") is False

