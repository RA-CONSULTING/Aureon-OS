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
    tokyo_now = handle_datetime("what is the time in tokyo", now=fixed) or ""
    assert "23:05" in tokyo_now and "Tokyo" in tokyo_now
    assert handle_datetime("what is the time in atlantis", now=fixed) is None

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

    # Tightened paraphrase fidelity catches prefix-truncated BPE garbles, mid-word cutoffs, and negation inversion
    assert _paraphrase_is_faithful("Electr field work: Field B is in the space with strength E gh/2.", "An electric field surrounds charged particles.") is False
    assert _paraphrase_is_faithful("The 1966 FIFA World Cup was the eth FIFA World Cup, the quadrenial football tourn after 90 minu", "The 1966 FIFA World Cup was the eighth FIFA World Cup, the quadrennial football tournament.") is False
    assert _paraphrase_is_faithful("Sound travels in a vacuum as a pressure disturbance of a material medium.", "Sound cannot travel through a vacuum because it requires a material medium.") is False


def test_profile_correction_world_clock_compound_units_and_budget() -> None:
    # Profile location + occupation correction including "I'm an electrician"
    t1 = [{"role": "user", "content": "my name is Mark and I work as a nurse in Cardiff"}]
    t2 = t1 + [{"role": "assistant", "content": "ok"}, {"role": "user", "content": "actually I meant I'm a paramedic in Swansea"}]
    r_job = try_human_essentials("what's my job and where do I live", t2)
    assert r_job and "Swansea" in r_job["reply"] and "paramedic" in r_job["reply"]

    t3 = [{"role": "user", "content": "my name is Sean and I'm an electrician in Derry"}]
    r_an = try_human_essentials("what is my name and job", t3)
    assert r_an and "Sean" in r_an["reply"] and "electrician" in r_an["reply"]

    # Compound imperial units & currency tip/VAT
    r_st = try_human_essentials("convert 5 stone 4 pounds to kilograms", [])
    assert r_st and "33.5658 kg" in r_st["reply"]
    r_ft = try_human_essentials("convert 5 feet 10 inches to cm", [])
    assert r_ft and "177.8 cm" in r_ft["reply"]
    r_tip = try_human_essentials("what is 15% tip on £47.60", [])
    assert r_tip and "£7.14" in r_tip["reply"] and "£54.74" in r_tip["reply"]
    r_vat = try_human_essentials("what is 20% VAT on £150", [])
    assert r_vat and "VAT" in r_vat["reply"] and "£30.00" in r_vat["reply"] and "£180.00" in r_vat["reply"]

    # Live world clock, time difference, countdown, day of week
    r_tok = try_human_essentials("what time is it in Tokyo right now", [])
    assert r_tok and "Tokyo" in r_tok["reply"] and "UTC+9" in r_tok["reply"]
    r_diff = try_human_essentials("what is the time difference between London and New York", [])
    assert r_diff and "ahead" in r_diff["reply"]
    r_dow = try_human_essentials("what day of the week was 20 July 1969", [])
    assert r_dow and "Sunday" in r_dow["reply"]
    r_xmas = try_human_essentials("how many days until Christmas", [])
    assert r_xmas and "Christmas Day" in r_xmas["reply"]

    # Multi-turn budget scenario + % increase (both singular "goes up" and plural "go up") + savings timeline
    b1_q = "I earn £3200, rent is £950, bills are £300, and food is £400. How much do I have left each month?"
    b1 = try_human_essentials(b1_q, [])
    assert b1 and "£1,550.00" in b1["reply"]
    hist_b = [{"role": "user", "content": b1_q}, {"role": "assistant", "content": b1["reply"]}]
    b2 = try_human_essentials("what if rent goes up by 10%?", hist_b)
    assert b2 and "£1,045.00" in b2["reply"] and "£1,455.00" in b2["reply"]
    hist_b += [{"role": "user", "content": "what if rent goes up by 10%?"}, {"role": "assistant", "content": b2["reply"]}]
    b3 = try_human_essentials("how many months to save £10000 at that new rate?", hist_b)
    assert b3 and "6.87 months" in b3["reply"] and "7 full months" in b3["reply"]

    # Parallel machines & snail climb puzzles
    r_m = try_human_essentials("if 5 machines take 5 minutes to make 5 widgets, how long do 100 machines take to make 100 widgets", [])
    assert r_m and "5 minutes" in r_m["reply"]
    r_sn = try_human_essentials("a snail climbs 3 metres up a 10-metre wall each day and slips back 2 metres each night. How many days to reach the top?", [])
    assert r_sn and "8 days" in r_sn["reply"]


def test_dev_assistant_practical_assistant_and_new_python_kernels() -> None:
    # Practical text transforms, email drafts, haiku, ELI5
    s = try_human_essentials(
        "summarize this into 3 bullet points: Aureon-OS runs locally on an 8 GB GPU. "
        "It uses 1.75-bit GPNC compression and 5-bit Ogham32. Independent tests confirm 9.14x weight reduction.",
        [],
    )
    assert s and s["handler"] == "text_summarize" and s["reply"].count("\n- ") == 2

    rw = try_human_essentials("rewrite this sentence more professionally: hey sorry im gonna be late cos my train got cancelled", [])
    assert rw and "was cancelled" in rw["reply"] and "because" in rw["reply"]

    em = try_human_essentials("write a short email to my dentist cancelling my appointment", [])
    assert em and "cancel" in em["reply"].lower() and "Subject:" in em["reply"]

    hk = try_human_essentials("write a haiku about rain in Belfast", [])
    assert hk and len(hk["reply"].splitlines()) == 3 and "Belfast" in hk["reply"]

    # Multi-language dev assistant (never sent into Python-only AST sandbox)
    assert is_unified_coding_prompt("write a JavaScript function to debounce another function") is False
    assert is_unified_coding_prompt("write a SQL query to find duplicate emails in a users table") is False
    assert is_unified_coding_prompt("write a PowerShell command to find all .log files larger than 10MB") is False

    r_sql = try_human_essentials("write a SQL query to find duplicate emails in a users table", [])
    assert r_sql and "GROUP BY email" in r_sql["reply"] and "HAVING COUNT(*) > 1" in r_sql["reply"]
    r_ps = try_human_essentials("write a PowerShell command to find all .log files larger than 10MB", [])
    assert r_ps and "Get-ChildItem" in r_ps["reply"] and "10MB" in r_ps["reply"]
    r_js = try_human_essentials("write a JavaScript function to debounce another function", [])
    assert r_js and "function debounce" in r_js["reply"]
    r_git = try_human_essentials("how do I undo my last git commit without losing my changes", [])
    assert r_git and "git reset --soft HEAD~1" in r_git["reply"]
    r_err = try_human_essentials("what does KeyError: 'name' mean in Python and how do I fix it", [])
    assert r_err and "`KeyError: 'name'`" in r_err["reply"] and ".get('name'" in r_err["reply"]
    r_bug = try_human_essentials("debug this python code: for i in range(len(items)): if items[i] % 2 == 0: items.remove(items[i])", [])
    assert r_bug and "IndexError" in r_bug["reply"]
    r_mdef = try_human_essentials("debug this python code: def append_item(val, items=[]): items.append(val); return items", [])
    assert r_mdef and "`items=[]`" in r_mdef["reply"]
    r_cmp = try_human_essentials("what is the difference between == and is in Python", [])
    assert r_cmp and "value equality" in r_cmp["reply"] and "object identity" in r_cmp["reply"]
    r_pt = try_human_essentials("write a pytest unit test for a function add(a, b)", [])
    assert r_pt and "def test_add_" in r_pt["reply"]

    # New verified Python kernels (including keyword-safe class name extraction for "class for a BankAccount")
    for prompt, fam in (
        ("write a python function to merge two sorted lists", "merge_sorted_lists"),
        ("write a python script to read a CSV file and calculate the average of a column", "csv_column_average"),
        ("write a python class for a BankAccount with deposit, withdraw, and balance", "bank_account_class"),
    ):
        res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
        assert res["ok"] is True and res["problem_family"] == fam and res["test_pilot"]["ok"] is True


def test_wikipedia_candidates_year_guard_and_metacognition_cleanliness() -> None:
    from aureon.intelligence.unified_metacognitive_reasoner import decompose_conceptual_subqueries
    from aureon_fusion.api_communion import _extract_search_topic, _wikipedia_search_candidates

    # Yes/no subjects never eat leading 'A' ("Australia" -> not "ustralia") and generate real candidates
    assert _extract_search_topic("is Australia a continent").startswith("Australia")
    assert "Pluto" in _wikipedia_search_candidates("is Pluto a planet")
    assert _wikipedia_search_candidates("who won the 1966 FIFA World Cup")[0] == "1966 FIFA World Cup"
    assert _is_derivative_wiki_title("Capital punishment in Canada", "what is the capital of Canada") is True
    assert _wikipedia_hit_is_relevant("who won the 2022 FIFA World Cup", "1966 FIFA World Cup", "England won in 1966.") is False

    # Metacognition strips "pros and cons" (no Joy-Con!) and resolves buoyancy
    sub_ev = decompose_conceptual_subqueries("compare electric cars vs hybrids pros and cons")
    assert "Electric car" in sub_ev and "Hybrid vehicle" in sub_ev
    sub_ship = decompose_conceptual_subqueries("why do steel ships float when a steel bolt sinks")
    assert "Buoyancy" in sub_ship

    # Clean encyclopedia text removes (US:, UK:; ...) stubs
    assert _clean_encyclopedia_text("The tomato (US:, UK:; Solanum lycopersicum) is a plant.") == "The tomato (Solanum lycopersicum) is a plant."


def test_typos_string_random_finance_devops_and_class_smoke_guards() -> None:
    from aureon.intelligence.human_essentials import normalize_human_typos
    from aureon_fusion.api_communion import _extract_search_topic, _wikipedia_search_candidates

    # Typo normalization preserves clean routing
    assert "weather like in dublin" in normalize_human_typos("wats teh wether liek in dublin").lower()
    assert "prime minister of the united kingdom" in normalize_human_typos("whos teh prime minster of uk").lower()
    assert "python function" in normalize_human_typos("plz write a pyhton func to check if a strng is a palindrme").lower()

    # Reverse compound imperial, typo arithmetic, string/word count, random, password, finance
    r_rc = try_human_essentials("how many kg is 12 stone 6 pounds", [])
    assert r_rc and "78.9251 kg" in r_rc["reply"]
    r_pct = try_human_essentials("wats 15% of 240", [])
    assert r_pct and "36" in r_pct["reply"]
    r_str = try_human_essentials("how many r's are in strawberry", [])
    assert r_str and "**3**" in r_str["reply"]
    r_wc = try_human_essentials("how many words are in this sentence: the quick brown fox jumps over the lazy dog", [])
    assert r_wc and "9 words" in r_wc["reply"]
    r_coin = try_human_essentials("flip a coin", [])
    assert r_coin and ("Heads" in r_coin["reply"] or "Tails" in r_coin["reply"])
    r_dice = try_human_essentials("roll a 6 sided dice", [])
    assert r_dice and "d6" in r_dice["reply"]
    r_pwd = try_human_essentials("generate a strong 16 character password", [])
    assert r_pwd and "16-character password" in r_pwd["reply"]
    r_ci = try_human_essentials("if I invest £5000 at 5% compound interest for 10 years, how much will I have?", [])
    assert r_ci and "£8,144.47" in r_ci["reply"]
    r_sal = try_human_essentials("how much is £45000 a year per month and per week", [])
    assert r_sal and "£3,750.00" in r_sal["reply"] and "£865.38" in r_sal["reply"]

    # DevOps: Dockerfile, UK postcode regex, Python requests helper, Windows venv & port kill
    r_df = try_human_essentials("write a Dockerfile for a Python FastAPI app", [])
    assert r_df and "uvicorn" in r_df["reply"]
    r_rx = try_human_essentials("write a regex to match UK postcodes", [])
    assert r_rx and "GIR" in r_rx["reply"]
    r_req = try_human_essentials("write a Python function to fetch JSON from a URL with requests", [])
    assert r_req and "requests.get" in r_req["reply"] and "raise_for_status" in r_req["reply"]
    r_vn = try_human_essentials("how do I create and activate a Python virtual environment on Windows", [])
    assert r_vn and "Activate.ps1" in r_vn["reply"]
    r_kp = try_human_essentials("how do I kill a process using port 8080 on Windows", [])
    assert r_kp and "8080" in r_kp["reply"] and "Stop-Process" in r_kp["reply"]

    # Short acks, punctuation-only, shorter follow-up, fun fact
    assert try_human_essentials("ok cool", []) is not None
    assert try_human_essentials("?", []) is not None
    assert try_human_essentials("tell me something interesting", []) is not None
    r_sh = try_human_essentials("give me a shorter version", [{"role": "user", "content": "q"}, {"role": "assistant", "content": "First key point here. Second extra detail here."}])
    assert r_sh and "First key point here." in r_sh["reply"] and "Second extra" not in r_sh["reply"]

    # Static coding smoke test rejects class self.<dict>.append() and class-only draft for function prompt
    bad_cls = (
        "class JSON:\n"
        "    def __init__(self):\n"
        "        self._tokens: dict = {}\n"
        "    def fetch(self, k):\n"
        "        self._tokens.append(k)\n"
    )
    ok_cls, _, reason_cls = _build_general_python_smoke_tests(bad_cls, "write a python function to fetch JSON")
    assert ok_cls is False and "append" in reason_cls

    # Office, symptoms, 1984 novel, and Chernobyl extraction
    assert _extract_search_topic("what are the symptoms of dehydration") == "dehydration"
    assert _wikipedia_search_candidates("who is the prime minister of the United Kingdom")[0] == "Prime Minister of the United Kingdom"
    assert _wikipedia_search_candidates("who wrote 1984")[0] == "1984 novel"



