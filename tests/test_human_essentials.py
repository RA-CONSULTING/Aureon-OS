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
    fixed = dt.datetime(2026, 12, 30, 14, 5, tzinfo=dt.UTC)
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


def test_pass12_traceback_idioms_calculators_rewrite_and_ast_file_analysis() -> None:
    from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM
    from aureon.intelligence.unified_metacognitive_reasoner import decompose_conceptual_subqueries
    from aureon_fusion.api_communion import _wikipedia_search_candidates

    # Multi-line Python traceback parsing + JSONDecodeError
    tb = (
        'what caused this error: Traceback (most recent call last):\n'
        '  File "app.py", line 14, in load_cfg\n'
        '    return json.loads(raw)\n'
        'json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)'
    )
    r_tb = try_human_essentials(tb, [])
    assert r_tb and "app.py" in r_tb["reply"] and "14" in r_tb["reply"] and "empty" in r_tb["reply"].lower()

    # Python idioms, pip, Git, SQL JOIN, disk space (Bash + PowerShell), CORS, HTTP GET vs POST
    r_sort = try_human_essentials("how do I sort a list of dicts by a key in Python", [])
    assert r_sort and "sorted(" in r_sort["reply"] and "key=lambda" in r_sort["reply"]
    r_merge = try_human_essentials("how do I merge two dictionaries in Python", [])
    assert r_merge and "a | b" in r_merge["reply"]
    r_json = try_human_essentials("how do I parse a JSON string in Python", [])
    assert r_json and "json.loads" in r_json["reply"]
    r_pip = try_human_essentials("how do I install packages from requirements.txt", [])
    assert r_pip and "pip install -r requirements.txt" in r_pip["reply"]
    r_gb = try_human_essentials("how do I create and switch to a new git branch", [])
    assert r_gb and "git switch -c" in r_gb["reply"]
    r_gl = try_human_essentials("how do I view git commit history cleanly", [])
    assert r_gl and "git log --oneline" in r_gl["reply"]
    r_gd = try_human_essentials("how do I discard all uncommitted git changes", [])
    assert r_gd and "git restore ." in r_gd["reply"]
    r_sql = try_human_essentials("write a SQL query to join orders and customers on customer_id", [])
    assert r_sql and "INNER JOIN customers" in r_sql["reply"] and "o.customer_id = c.customer_id" in r_sql["reply"]
    r_df = try_human_essentials("write a bash command to check disk space", [])
    assert r_df and "df -h" in r_df["reply"]
    r_ps = try_human_essentials("write a PowerShell command to check disk space", [])
    assert r_ps and "Get-PSDrive" in r_ps["reply"]
    r_cors = try_human_essentials("what does CORS mean in web development", [])
    assert r_cors and "Cross-Origin Resource Sharing" in r_cors["reply"] and "Access-Control-Allow-Origin" in r_cors["reply"]
    r_http = try_human_essentials("what is the difference between GET and POST in HTTP", [])
    assert r_http and "query string" in r_http["reply"] and "request body" in r_http["reply"]

    # Verified count_vowels and longest_word Python kernels
    for prompt, fam in (
        ("write a Python function to count vowels in a string", "count_vowels"),
        ("write a Python function to find the longest word in a sentence", "longest_word"),
    ):
        res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
        assert res["ok"] is True and res["problem_family"] == fam and res["test_pilot"]["ok"] is True

    # Age, date-difference, BMI, reverse percentage calculators
    r_age = handle_datetime("how old is someone born on 14 March 1990", now=dt.datetime(2026, 12, 31, 12, 0))
    assert r_age and "36 years old" in r_age
    r_dd = handle_datetime("how many days between 1 January 2026 and 31 December 2026", now=dt.datetime(2026, 12, 31, 12, 0))
    assert r_dd and "364 days" in r_dd and "365 days" in r_dd
    r_bmi = try_human_essentials("what is the BMI for 75 kg and 1.78 m", [])
    assert r_bmi and "23.7" in r_bmi["reply"] and "Healthy weight" in r_bmi["reply"]
    r_rev = try_human_essentials("if a shirt costs £60 after a 25% discount, what was the original price?", [])
    assert r_rev and "£80.00" in r_rev["reply"]

    # Post-interview email & real concise rewriting
    r_int = try_human_essentials("write a polite follow-up email after a job interview", [])
    assert r_int and "interview" in r_int["reply"].lower() and "Dear [Interviewer's Name]" in r_int["reply"]
    r_con = try_human_essentials(
        "rewrite this more concisely: Due to the fact that we are currently experiencing a high volume of incoming requests at this present moment in time, there may be a slight delay in our response.",
        [],
    )
    assert r_con and "due to the fact that" not in r_con["reply"].lower() and "at this present moment in time" not in r_con["reply"].lower()
    assert "slightly delayed" in r_con["reply"].lower()

    # Currency, boiling point of water, and onion tear chemistry candidates
    assert _wikipedia_search_candidates("what is the currency of Japan")[0] == "Japan"
    assert _wikipedia_search_candidates("what is the boiling point of water in Fahrenheit")[0] == "Properties of water"
    assert "Syn-propanethial-S-oxide" in decompose_conceptual_subqueries("why do onions make you cry")

    # Mode B @file.py deterministic AST comprehension
    sample_py = (
        '"""Sample utility module for tests."""\n'
        "import math\n\n"
        "class Calculator:\n"
        '    """Simple math helper."""\n'
        "    def add(self, a: int, b: int) -> int:\n"
        "        return a + b\n\n"
        "def compute_area(radius: float) -> float:\n"
        '    """Compute area of a circle."""\n'
        "    return math.pi * radius * radius\n"
    )
    padded_lines = "\n".join(f"# pad {i}" for i in range(25))
    attached_prompt = (
        f"what are the main functions in this file?\n\n"
        f"### Attached File: `demo/calc.py` (35 lines, 950 chars)\n"
        f"```python\n{sample_py}\n{padded_lines}\n```"
    )
    eng = FlagshipAureonLLM(allow_network=False)
    out = eng.complete([{"role": "user", "content": attached_prompt}], enable_on_the_fly=True)
    assert out["ok"] is True
    assert out["mode"] == "unified_flagship_32k_code_analysis"
    assert "compute_area(radius) -> float" in out["reply"]
    assert "Calculator" in out["reply"]
    assert out["reply"].count("```") % 2 == 0


def test_dynamic_lexicon_cache_pronouns_fractions_cups_and_pass14_guards(tmp_path) -> None:
    from aureon.intelligence.dynamic_lexicon_encyclopedia import DynamicLexiconEncyclopedia
    from aureon.intelligence.human_essentials import resolve_conversational_pronouns
    from aureon_fusion.api_communion import _wikipedia_search_candidates

    # Offline cache verification for DynamicLexiconEncyclopedia (zero network required)
    cache_file = tmp_path / "lex_cache.json"
    lex = DynamicLexiconEncyclopedia(cache_path=cache_file)
    lex._put_cached(
        "words",
        "ubiquitous",
        {
            "word": "ubiquitous",
            "phonetic": "/juːˈbɪk.wɪ.təs/",
            "meanings": [{"pos": "adjective", "definitions": ["Present, appearing, or found everywhere."]}],
            "synonyms": ["omnipresent", "pervasive"],
            "antonyms": ["rare"],
            "examples": ["Smartphones have become ubiquitous."],
            "source": "dictionaryapi_dev",
            "url": "https://en.wiktionary.org/wiki/ubiquitous",
        },
    )
    lex._put_cached(
        "compounds",
        "table salt",
        {
            "substance": "table salt",
            "title": "Sodium Chloride",
            "formula": "NaCl",
            "hill_formula": "ClNa",
            "iupac": "sodium chloride",
            "molecular_weight": "58.44",
            "cid": 5234,
            "url": "https://pubchem.ncbi.nlm.nih.gov/compound/5234",
        },
    )
    lex._put_cached(
        "words",
        "definately",
        {
            "word": "definately",
            "phonetic": "",
            "meanings": [{"pos": "adverb", "definitions": ["Misspelling of definitely."]}],
            "synonyms": [],
            "antonyms": [],
            "examples": [],
            "source": "wiktionary_rest",
            "url": "https://en.wiktionary.org/wiki/definately",
        },
    )
    lex._put_cached(
        "words",
        "definitely",
        {
            "word": "definitely",
            "phonetic": "/ˈdɛf.nɪt.li/",
            "meanings": [{"pos": "adverb", "definitions": ["Without question and beyond doubt."]}],
            "synonyms": [],
            "antonyms": [],
            "examples": [],
            "source": "dictionaryapi_dev",
            "url": "https://en.wiktionary.org/wiki/definitely",
        },
    )
    # Reload fresh instance from disk to verify persistence
    lex2 = DynamicLexiconEncyclopedia(cache_path=cache_file)
    r_def = lex2.handle("define ubiquitous")
    assert r_def and "found everywhere" in r_def["reply"] and "cached" in r_def["reply"]
    r_chem = lex2.handle("what is the chemical formula for table salt")
    assert r_chem and "`NaCl`" in r_chem["reply"] and "58.44" in r_chem["reply"]
    r_sp = lex2.handle("how do you spell definately")
    assert r_sp and "`definitely`" in r_sp["reply"] and "(not `definately`)" in r_sp["reply"]

    # Pronoun coreference resolution across encyclopedia turns
    prior_tesla = [
        {"role": "user", "content": "who was Nikola Tesla"},
        {"role": "assistant", "content": "Nikola Tesla (1856-1943)... [Layer 01 wikipedia_rest_api | Nikola Tesla | https://en.wikipedia.org/wiki/Nikola_Tesla]"},
    ]
    assert resolve_conversational_pronouns("where was he born", prior_tesla) == "where was Nikola Tesla born"
    prior_mars = [
        {"role": "user", "content": "tell me about Mars"},
        {"role": "assistant", "content": "Mars is the fourth planet... [Layer 01 wikipedia_rest_api | Mars | https://en.wikipedia.org/wiki/Mars]"},
    ]
    assert resolve_conversational_pronouns("how many moons does it have", prior_mars) == "how many moons does Mars have"
    assert resolve_conversational_pronouns("how far is it from the Sun", prior_mars) == "how far is Mars from the Sun"

    # Fractions, cooking volume units, HTTP status codes, bash grep -i, python version, git rebase --abort, file I/O, thank-you note
    r_fr = try_human_essentials("what is 3/4 + 5/8 as a fraction", [])
    assert r_fr and "11/8" in r_fr["reply"] and "1 3/8" in r_fr["reply"]
    r_cup = try_human_essentials("convert 250 ml to cups", [])
    assert r_cup and "US cups" in r_cup["reply"] and "1.0567" in r_cup["reply"]
    r_tbsp = try_human_essentials("convert 3 tablespoons to ml", [])
    assert r_tbsp and "45 ml" in r_tbsp["reply"]
    r_404 = try_human_essentials("what does HTTP 404 mean", [])
    assert r_404 and "Not Found" in r_404["reply"]
    r_429 = try_human_essentials("what does HTTP 429 mean", [])
    assert r_429 and "Too Many Requests" in r_429["reply"]
    r_grep = try_human_essentials("how do I grep case-insensitively in bash", [])
    assert r_grep and "grep -rni" in r_grep["reply"]
    r_pyv = try_human_essentials("how do I check my Python version in the terminal", [])
    assert r_pyv and "python --version" in r_pyv["reply"]
    r_reb = try_human_essentials("how do I abort a git rebase", [])
    assert r_reb and "git rebase --abort" in r_reb["reply"]
    r_fio = try_human_essentials("how do I read a file line by line in Python", [])
    assert r_fio and "with open(" in r_fio["reply"]
    r_thx = try_human_essentials("write a short thank-you note to a colleague who helped with a deadline", [])
    assert r_thx and "Colleague" in r_thx["reply"] and "deadline" in r_thx["reply"]

    # Verified flatten_dict + is_power_of_two kernels & boolean/unrelated-name smoke-test guards
    for prompt, fam in (
        ("write a Python function to check if a number is a power of two", "is_power_of_two"),
        ("write a Python function to flatten a nested dictionary", "flatten_dict"),
    ):
        res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
        assert res["ok"] is True and res["problem_family"] == fam and res["test_pilot"]["ok"] is True
    ok_bad, _, reason_bad = _build_general_python_smoke_tests("def is_prime(n: int) -> int:\n    return n\n", "write a python function to check if x is even")
    assert ok_bad is False and "is_prime" in reason_bad

    # BPE stutter garble rejection & superlative/aurora candidates
    assert _paraphrase_is_faithful("Nikola Tesla was an engineer and orororentiator.", "Nikola Tesla was a Serbian-American engineer and inventor.") is False
    assert _wikipedia_search_candidates("what causes the northern lights")[0] == "Aurora"
    assert _wikipedia_search_candidates("where was Nikola Tesla born")[0] == "Nikola Tesla"


def test_pass16_dev_utilities_finance_storage_trig_writing_and_cli_catalog() -> None:
    from aureon.cli.terminal_ui import get_slash_completion_specs

    # Slash command palette exposes /define, /wiki, /lexicon
    slash_cmds = {cmd for cmd, _ in get_slash_completion_specs()}
    assert "/define" in slash_cmds and "/wiki" in slash_cmds and "/lexicon" in slash_cmds

    # Base conversions, Base64, UUID, SHA-256/MD5, Unix epoch, JSON format, Cron build & parse
    r_bin = try_human_essentials("convert 42 to binary and hex", [])
    assert r_bin and "0b101010" in r_bin["reply"] and "0x2A" in r_bin["reply"]
    r_hex = try_human_essentials("convert 0xFF to decimal", [])
    assert r_hex and "`255`" in r_hex["reply"]
    r_enc = try_human_essentials("encode hello world in base64", [])
    assert r_enc and "aGVsbG8gd29ybGQ=" in r_enc["reply"]
    r_dec = try_human_essentials("decode aGVsbG8gd29ybGQ= from base64", [])
    assert r_dec and "`hello world`" in r_dec["reply"]
    r_uuid = try_human_essentials("generate a UUID", [])
    assert r_uuid and len(r_uuid["reply"].split("`")[1]) == 36
    r_sha = try_human_essentials("what is the SHA-256 hash of hello", [])
    assert r_sha and "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824" in r_sha["reply"]
    r_ts = try_human_essentials("convert unix timestamp 1700000000 to UTC date", [])
    assert r_ts and "2023-11-14T22:13:20Z" in r_ts["reply"]
    r_js = try_human_essentials('format this JSON: {"name":"Gary","city":"Belfast","active":true}', [])
    assert r_js and '"city": "Belfast"' in r_js["reply"]
    r_cb = try_human_essentials("write a cron expression to run every weekday at 9am", [])
    assert r_cb and "0 9 * * 1-5" in r_cb["reply"]
    r_cp = try_human_essentials("what does the cron expression */15 * * * * mean?", [])
    assert r_cp and "every **15 minutes**" in r_cp["reply"]
    r_curl = try_human_essentials("write a curl command to send a JSON POST request with a Bearer token", [])
    assert r_curl and "Authorization: Bearer" in r_curl["reply"] and "application/json" in r_curl["reply"]
    r_dock = try_human_essentials("what is the difference between a Docker image and a Docker container", [])
    assert r_dock and "immutable" in r_dock["reply"].lower() and "running instance" in r_dock["reply"].lower()
    r_sq = try_human_essentials("how do I squash my last 3 git commits", [])
    assert r_sq and "git rebase -i HEAD~3" in r_sq["reply"]
    r_sed = try_human_essentials("how do I find and replace text in a file with sed in bash", [])
    assert r_sed and "sed -i" in r_sed["reply"]
    r_env = try_human_essentials("how do I set an environment variable in PowerShell", [])
    assert r_env and "$env:" in r_env["reply"]
    r_pypi = try_human_essentials("give me a checklist for launching a Python package to PyPI", [])
    assert r_pypi and "pyproject.toml" in r_pypi["reply"] and "twine" in r_pypi["reply"]

    # Digital storage multi-target, mortgage amortization, % change, trigonometry & angles
    r_gb = try_human_essentials("what is 500 GB in TB and GiB", [])
    assert r_gb and "0.5 TB" in r_gb["reply"] and "465.6613 GiB" in r_gb["reply"]
    r_mt = try_human_essentials("if I borrow £200000 at 5% interest over 25 years, what is the monthly mortgage payment?", [])
    assert r_mt and "£1,169.18/month" in r_mt["reply"]
    r_pc = try_human_essentials("what is the percentage change from 80 to 100?", [])
    assert r_pc and "+25% increase" in r_pc["reply"]
    r_sin = try_human_essentials("what is sin(30 degrees)", [])
    assert r_sin and "**0.5**" in r_sin["reply"]
    r_rad = try_human_essentials("convert 180 degrees to radians", [])
    assert r_rad and "3.1416 radians" in r_rad["reply"]

    # Out-of-office, meeting decline, grammar proofread, notes-to-bullets, and verified is_valid_json kernel
    r_dec_m = try_human_essentials("write a polite message declining a meeting invitation", [])
    assert r_dec_m and "won't be able to make it" in r_dec_m["reply"]
    r_ooo = try_human_essentials("write an out-of-office auto-reply for next week", [])
    assert r_ooo and "Out of Office" in r_ooo["reply"] and "next week" in r_ooo["reply"]
    r_pr = try_human_essentials("proofread and fix grammar: me and him was going to the shop yesterday but it closed already", [])
    assert r_pr and "He and I were" in r_pr["reply"] and "had already closed" in r_pr["reply"]
    r_bl = try_human_essentials("turn these notes into a clean bullet list: fixed login bug, updated readme, ran 68 pytest tests, pushed to main", [])
    assert r_bl and "- Fixed login bug" in r_bl["reply"] and "- Pushed to main" in r_bl["reply"]
    res_json = run_unified_coding_engine("write a Python function to check if a string is valid JSON", skip_llm_draft=True, allow_otf_network=False)
    assert res_json["ok"] is True and res_json["problem_family"] == "is_valid_json" and res_json["test_pilot"]["ok"] is True


def test_pass18_repo_math_dev_writing_kernels_and_encyclopedia_cache(tmp_path) -> None:
    from aureon.intelligence.dynamic_lexicon_encyclopedia import DynamicLexiconEncyclopedia

    # Local repo awareness (read-only)
    r_log = try_human_essentials("show me the last 3 git commits", [])
    assert r_log and "Last 3 Git commits" in r_log["reply"]
    r_sym = try_human_essentials("find where try_dynamic_lexicon_or_encyclopedia is defined in this repo", [])
    assert r_sym and "dynamic_lexicon_encyclopedia.py" in r_sym["reply"]
    r_cnt = try_human_essentials("how many Python files are in aureon/intelligence?", [])
    assert r_cnt and "aureon/intelligence" in r_cnt["reply"] and "*.py" in r_cnt["reply"]

    # Geometry, statistics, algebra, number theory & MPG
    r_circ = try_human_essentials("what is the area and circumference of a circle with radius 7 cm?", [])
    assert r_circ and "153.938" in r_circ["reply"] and "43.9823" in r_circ["reply"]
    r_stat = try_human_essentials("what is the mean, median, and standard deviation of 10, 15, 20, 25, 30?", [])
    assert r_stat and "**20**" in r_stat["reply"] and "7.0711" in r_stat["reply"]
    r_eq = try_human_essentials("solve 2x + 5 = 17 for x", [])
    assert r_eq and "`x = 6`" in r_eq["reply"]
    r_hyp = try_human_essentials("what is the hypotenuse of a right triangle with sides 3 and 4?", [])
    assert r_hyp and "**5**" in r_hyp["reply"]
    r_fac = try_human_essentials("what is the factorial of 10?", [])
    assert r_fac and "3,628,800" in r_fac["reply"]
    r_pr1 = try_human_essentials("is 97 a prime number?", [])
    assert r_pr1 and "**Yes**" in r_pr1["reply"]
    r_pr2 = try_human_essentials("is 91 a prime number?", [])
    assert r_pr2 and "**No**" in r_pr2["reply"] and "7 × 13" in r_pr2["reply"]
    r_pf = try_human_essentials("what are the prime factors of 360?", [])
    assert r_pf and "2^3 × 3^2 × 5" in r_pf["reply"]
    r_mpg = try_human_essentials("if my car gets 45 mpg, how many miles can I drive on 10 gallons?", [])
    assert r_mpg and "450 miles" in r_mpg["reply"]

    # Colors, URL encode/decode, offline JWT decoder, SQL HAVING, tar.gz, local IP
    r_h2r = try_human_essentials("convert #FF5733 to RGB", [])
    assert r_h2r and "rgb(255, 87, 51)" in r_h2r["reply"]
    r_r2h = try_human_essentials("convert rgb(255, 87, 51) to hex", [])
    assert r_r2h and "#FF5733" in r_r2h["reply"]
    r_ue = try_human_essentials("URL encode https://example.com/search?q=hello world&lang=en", [])
    assert r_ue and "hello%20world" in r_ue["reply"]
    r_ud = try_human_essentials("URL decode hello%20world%21", [])
    assert r_ud and "`hello world!`" in r_ud["reply"]
    r_jwt = try_human_essentials(
        "decode this JWT: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkdhcnkiLCJpYXQiOjE1MTYyMzkwMjJ9.sig",
        [],
    )
    assert r_jwt and '"name": "Gary"' in r_jwt["reply"] and "2018-01-18T01:30:22Z" in r_jwt["reply"]
    r_sql = try_human_essentials("write a SQL query to count orders per customer and show only customers with more than 5 orders", [])
    assert r_sql and "GROUP BY customer_id" in r_sql["reply"] and "HAVING COUNT(*) > 5" in r_sql["reply"]
    r_tar = try_human_essentials("how do I extract a tar.gz file in bash", [])
    assert r_tar and "tar -xzvf" in r_tar["reply"]
    r_ip = try_human_essentials("how do I check my local IP address in PowerShell", [])
    assert r_ip and "Get-NetIPAddress" in r_ip["reply"]

    # Resignation letter, pros/cons, verified is_leap_year & chunk_list kernels, and offline encyclopedia cache
    r_res = try_human_essentials("write a polite resignation letter giving two weeks notice", [])
    assert r_res and "resignation" in r_res["reply"].lower() and "two weeks" in r_res["reply"].lower()
    r_pc = try_human_essentials("give me pros and cons of remote work", [])
    assert r_pc and "**Pros:**" in r_pc["reply"] and "**Cons:**" in r_pc["reply"]
    for prompt, fam in (
        ("write a Python function to check if a year is a leap year", "is_leap_year"),
        ("write a Python function to chunk a list into batches of size n", "chunk_list"),
    ):
        res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
        assert res["ok"] is True and res["problem_family"] == fam and res["test_pilot"]["ok"] is True

    # Offline encyclopedia deep cache roundtrip
    lex = DynamicLexiconEncyclopedia(cache_path=tmp_path / "enc.json")
    lex._put_cached(
        "encyclopedia",
        "alan turing::deep",
        {
            "title": "Alan Turing",
            "snippet": "Alan Mathison Turing was an English mathematician and computer scientist.",
            "sections": [{"heading": "Early life", "digest": "Turing was born in London in 1912."}],
            "pinned_url": "https://en.wikipedia.org/wiki/Alan_Turing",
            "deep": True,
        },
    )
    lex2 = DynamicLexiconEncyclopedia(cache_path=tmp_path / "enc.json")
    e_hit = lex2.lookup_encyclopedia("Alan Turing", deep=True)
    assert e_hit and e_hit["from_cache"] is True and e_hit["sections"][0]["heading"] == "Early life"
    assert "### Early life" in lex2.format_encyclopedia(e_hit)


def test_pass20_pro_workbench_regex_csv_cidr_math_cases_kernels_and_targeted_ast() -> None:
    from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM

    # Regex tester & explainer
    r_rt = try_human_essentials(r"test regex ^\d{4}-\d{2}-\d{2}$ against 2026-12-31, 31-12-2026, 2026-1-5", [])
    assert r_rt and "2026-12-31" in r_rt["reply"] and "MATCH" in r_rt["reply"] and "NO MATCH" in r_rt["reply"]
    r_re = try_human_essentials(r"explain this regex: ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", [])
    assert r_re and "start of string" in r_re["reply"].lower() and "end of string" in r_re["reply"].lower()

    # CSV <-> Markdown / JSON, SQL CREATE TABLE, CIDR subnet, Query-string parser
    r_cm = try_human_essentials("convert this CSV to a markdown table:\nname,role,city\nGary,Founder,Belfast\nAda,Mathematician,London", [])
    assert r_cm and "| name | role | city |" in r_cm["reply"] and "| Gary | Founder | Belfast |" in r_cm["reply"]
    r_jc = try_human_essentials('convert this JSON to CSV: [{"name":"Gary","city":"Belfast"},{"name":"Ada","city":"London"}]', [])
    assert r_jc and "name,city" in r_jc["reply"] and "Gary,Belfast" in r_jc["reply"]
    r_cj = try_human_essentials("convert this CSV to JSON:\nname,age\nGary,40\nAda,36", [])
    assert r_cj and '"name": "Gary"' in r_cj["reply"] and '"age": 40' in r_cj["reply"]
    r_ddl = try_human_essentials("write a SQL CREATE TABLE statement for users with id, email, name, created_at", [])
    assert r_ddl and "CREATE TABLE users" in r_ddl["reply"] and "PRIMARY KEY" in r_ddl["reply"] and "email" in r_ddl["reply"]
    r_sub = try_human_essentials("calculate subnet 192.168.1.0/24", [])
    assert r_sub and "255.255.255.0" in r_sub["reply"] and "254" in r_sub["reply"]
    r_sub2 = try_human_essentials("how many usable IPs are in a /26 subnet?", [])
    assert r_sub2 and "62" in r_sub2["reply"]
    r_qs = try_human_essentials("parse query parameters from https://api.example.com/items?page=2&sort=desc&tag=ai&tag=fpga", [])
    assert r_qs and "`page`" in r_qs["reply"] and "`2`" in r_qs["reply"] and "`fpga`" in r_qs["reply"]

    # List dedup/sort, case converters, README template
    r_dd = try_human_essentials("deduplicate and sort this list: banana, apple, cherry, apple, date, banana", [])
    assert r_dd and "apple, banana, cherry, date" in r_dd["reply"] and "2 duplicates removed" in r_dd["reply"]
    r_sn = try_human_essentials("convert hello world example to snake_case", [])
    assert r_sn and "`hello_world_example`" in r_sn["reply"]
    r_ca = try_human_essentials("convert user_profile_settings to camelCase", [])
    assert r_ca and "`userProfileSettings`" in r_ca["reply"]
    r_tc = try_human_essentials("convert this text to title case: the quick brown fox jumps over the lazy dog", [])
    assert r_tc and "`The Quick Brown Fox Jumps over the Lazy Dog`" in r_tc["reply"]
    r_rm = try_human_essentials("generate a clean README template for a Python CLI project", [])
    assert r_rm and "## Installation" in r_rm["reply"] and "## Usage" in r_rm["reply"]

    # Quadratic solver, logarithms, combinatorics, Ohm's law
    r_q = try_human_essentials("solve x^2 - 5x + 6 = 0", [])
    assert r_q and "`x = 3`" in r_q["reply"] and "`x = 2`" in r_q["reply"]
    r_l2 = try_human_essentials("what is log2(1024)", [])
    assert r_l2 and "**10**" in r_l2["reply"]
    r_l10 = try_human_essentials("what is log10(1000)", [])
    assert r_l10 and "**3**" in r_l10["reply"]
    r_c = try_human_essentials("how many ways can you choose 3 items from 10?", [])
    assert r_c and "**120**" in r_c["reply"]
    r_p = try_human_essentials("what is 10 permute 3?", [])
    assert r_p and "**720**" in r_p["reply"]
    r_ohm = try_human_essentials("calculate current and power for 12V and 4 ohms", [])
    assert r_ohm and "**3 A**" in r_ohm["reply"] and "**36 W**" in r_ohm["reply"]

    # Verified camel_to_snake & deep_merge_dicts kernels (and camel_to_snake must NOT hijack into SnakeGame!)
    r_dm_dev = try_human_essentials("write a Python function to deep merge two nested dictionaries", [])
    assert r_dm_dev is None  # must fall through shallow merge idiom to verified coding kernel
    for prompt, fam in (
        ("write a Python function to convert camelCase to snake_case", "camel_to_snake"),
        ("write a Python function to deep merge two nested dictionaries", "deep_merge_dicts"),
    ):
        res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
        assert res["ok"] is True and res["problem_family"] == fam and res["test_pilot"]["ok"] is True

    # Targeted @file.py AST Q&A ("which function handles JWT?")
    sample_py = (
        '"""Auth utilities."""\n'
        "import base64\n\n"
        "def format_color(h: str) -> str:\n"
        '    """Convert hex color."""\n'
        "    return h.upper()\n\n"
        "def decode_jwt_token(token: str) -> dict:\n"
        '    """Decode a JWT header and payload locally."""\n'
        "    parts = token.split('.')\n"
        "    return {'parts': len(parts)}\n"
    )
    padded = "\n".join(f"# pad {i}" for i in range(25))
    attached_q = (
        "which function handles JWT?\n\n"
        f"### Attached File: `demo/auth.py` (38 lines, 980 chars)\n"
        f"```python\n{sample_py}\n{padded}\n```"
    )
    eng = FlagshipAureonLLM(allow_network=False)
    out = eng.complete([{"role": "user", "content": attached_q}], enable_on_the_fly=True)
    assert out["ok"] is True
    assert out["mode"] == "unified_flagship_32k_code_analysis"
    assert "decode_jwt_token" in out["reply"] and "Decode a JWT header" in out["reply"]


def test_pass22_adversarial_seams_profile_smoke_guards_logic_and_do_planner() -> None:
    from aureon.cli.tool_use_orchestrator import AutonomousToolUseOrchestrator
    from aureon.intelligence.unified_coding_engine import run_isolated_python_verification

    # 1. Multi-field & long-range profile recall
    prior_prof = [
        {"role": "user", "content": "hi, my name is Sarah and I work as a backend engineer in Edinburgh"},
        {"role": "assistant", "content": "Nice to meet you, Sarah!"},
    ]
    r_p1 = try_human_essentials("what is my job and where am I based?", prior_prof)
    assert r_p1 and "Edinburgh" in r_p1["reply"] and "backend engineer" in r_p1["reply"]
    r_p2 = try_human_essentials("what did I tell you my name and city were at the start of our chat?", prior_prof)
    assert r_p2 and "Sarah" in r_p2["reply"] and "Edinburgh" in r_p2["reply"]

    # 2. Conversational follow-up summarization
    prior_jup = [
        {"role": "user", "content": "tell me about Jupiter"},
        {"role": "assistant", "content": "Jupiter: Jupiter is the fifth planet from the Sun, and the largest in the Solar System. It is a gas giant. [Layer 01 wikipedia_rest_api | Jupiter | https://en.wikipedia.org/wiki/Jupiter]"},
    ]
    r_sum = try_human_essentials("summarize what you just told me in one short sentence", prior_jup)
    assert r_sum and "fifth planet from the Sun" in r_sum["reply"]

    # 3. Paraphrase faithfulness rejects BPE non-English corruptions, chat-role leaks, and glued words
    ev_sky = "Blue: The clear daytime sky and the deep sea appear blue because of an optical effect known as Rayleigh scattering."
    assert _paraphrase_is_faithful("The clear daytime sky appears blue because of leleigh scattering. ant: The sky is blue.", ev_sky) is False
    assert _paraphrase_is_faithful("The diameter ofJupiter is 11 times that of Earth.", "Jupiter: The diameter of Jupiter is 11 times that of Earth.") is False

    # 4. Dev utilities must NOT hijack Python coding requests
    assert try_human_essentials("write a Python function to compute the SHA-256 hash of a string", []) is None
    assert try_human_essentials("write a Python function to convert decimal to binary", []) is None
    assert try_human_essentials("write a Python function to encode a string in base64", []) is None

    # 5. Hardened smoke tests reject tautological `return True` and constant `return 0` stubs
    stub_bool = "def encode(text: str, code: str) -> bool:\n    if code == text:\n        return True\n    return True\n"
    ok_b, _, reason_b = _build_general_python_smoke_tests(stub_bool, "write a Python function to encode a string in base64")
    assert ok_b is False and ("tautological" in reason_b or "boolean" in reason_b)

    stub_zero = (
        "def binary_Decimal(nums: list[int], value: int) -> int:\n"
        "    result = 0\n"
        "    for _ in nums:\n"
        "        result = 0\n"
        "    return result\n"
    )
    ok_z, tests_z, _ = _build_general_python_smoke_tests(stub_zero, "write a Python function to convert decimal to binary")
    if ok_z:
        tp_z = run_isolated_python_verification(stub_zero, tests_z)
        assert tp_z["ok"] is False

    # 6. Verified Tier 1 stdlib coding kernels
    for prompt, fam in (
        ("write a Python function to convert decimal to binary", "decimal_to_binary"),
        ("write a Python function to convert a binary string to decimal", "decimal_to_binary"),
        ("write a Python function to encode a string in base64", "base64_codec"),
        ("write a Python function to decode a base64 string", "base64_codec"),
        ("write a Python function to compute the SHA-256 hash of a string", "sha256_hash"),
        ("write a Python function to convert an RGB tuple (r, g, b) to a hex color string", "rgb_hex_color"),
        ("write a Python function to convert a hex color string to an RGB tuple", "rgb_hex_color"),
        ("write a Python function to validate an IPv4 address", "is_valid_ipv4"),
        ("write a Python function to parse CSV rows into a list of dicts", "parse_csv_dicts"),
    ):
        res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
        assert res["ok"] is True and res["problem_family"] == fam and res["test_pilot"]["ok"] is True

    # 7. Degenerate linear equations, syllogisms with modal qualifiers, CRT riddles, and dev comparisons
    r_nosol = try_human_essentials("solve 2x + 3 = 2x + 7", [])
    assert r_nosol and "no solution" in r_nosol["reply"].lower()
    r_inf = try_human_essentials("solve 4x - 8 = 4x - 8", [])
    assert r_inf and "infinitely many solutions" in r_inf["reply"].lower()
    r_syl = try_human_essentials("if all bloops are razzies and all razzies are lazzies, are all bloops definitely lazzies?", [])
    assert r_syl and "**Yes**" in r_syl["reply"]
    r_mach = try_human_essentials("if it takes 5 machines 5 minutes to make 5 widgets, how long would it take 100 machines to make 100 widgets?", [])
    assert r_mach and "**5 minutes**" in r_mach["reply"]
    r_mon = try_human_essentials("how many months have 28 days?", [])
    assert r_mon and "All 12 months" in r_mon["reply"]
    r_lily = try_human_essentials("a patch of lily pads doubles in size every day. If it takes 48 days to cover the entire lake, how many days to cover half the lake?", [])
    assert r_lily and "**47 days**" in r_lily["reply"]
    r_pg = try_human_essentials("compare PostgreSQL vs SQLite for a local web app", [])
    assert r_pg and "SQLite" in r_pg["reply"] and "PostgreSQL" in r_pg["reply"] and "WAL" in r_pg["reply"]
    r_rc = try_human_essentials("explain what a race condition is in simple terms", [])
    assert r_rc and "mutex" in r_rc["reply"].lower()
    r_kelv = try_human_essentials("convert 0 Kelvin to Celsius and Fahrenheit", [])
    assert r_kelv and "-273.15°C" in r_kelv["reply"] and "-459.67°F" in r_kelv["reply"]


def test_pass24_deep_seams_complexity_yaml_chmod_semver_sqli_algebra_idioms_and_json_file() -> None:
    from aureon.cli.flagship_cli import expand_prompt_attachments
    from aureon.cli.tool_use_orchestrator import AutonomousToolUseOrchestrator
    from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM

    # 1. Code follow-ups: complexity (must NOT trigger wall-clock time!) & sandbox-verified pytest generation
    pal_code = (
        "```python\n"
        "def is_palindrome(s: str) -> bool:\n"
        "    left, right = 0, len(s) - 1\n"
        "    while left < right:\n"
        "        if s[left].lower() != s[right].lower():\n"
        "            return False\n"
        "        left += 1\n"
        "        right -= 1\n"
        "    return True\n"
        "```"
    )
    prior_code = [
        {"role": "user", "content": "write a Python function to check if a string is a palindrome"},
        {"role": "assistant", "content": pal_code},
    ]
    r_comp = try_human_essentials("what is the time and space complexity of that function?", prior_code)
    assert r_comp and "`O(n)`" in r_comp["reply"] and "`O(1)`" in r_comp["reply"]
    r_pt = try_human_essentials("write pytest unit tests for that function", prior_code)
    assert r_pt and "def test_is_palindrome" in r_pt["reply"] and "sandbox-verified" in r_pt["reply"]

    # 2. YAML <-> JSON, TOML -> JSON, chmod octal <-> symbolic, SemVer 2.0, SQLi diagnosis, Base64 decode phrasing
    r_y2j = try_human_essentials("convert this YAML to JSON:\nservice: aureon-api\nport: 11435\ntls: true", [])
    assert r_y2j and '"service": "aureon-api"' in r_y2j["reply"] and '"port": 11435' in r_y2j["reply"]
    r_j2y = try_human_essentials('convert this JSON to YAML: {"service": "aureon", "port": 11435}', [])
    assert r_j2y and "service: aureon" in r_j2y["reply"] and "port: 11435" in r_j2y["reply"]
    r_t2j = try_human_essentials('convert this TOML to JSON:\n[server]\nhost = "127.0.0.1"\nport = 11435', [])
    assert r_t2j and '"host": "127.0.0.1"' in r_t2j["reply"]
    r_ch1 = try_human_essentials("what does chmod 755 mean in Linux?", [])
    assert r_ch1 and "rwxr-xr-x" in r_ch1["reply"]
    r_ch2 = try_human_essentials("what octal chmod permission is rwxr-x---?", [])
    assert r_ch2 and "`750`" in r_ch2["reply"]
    r_sv = try_human_essentials("which version is newer in semver: 1.10.0 or 1.9.4?", [])
    assert r_sv and "**`1.10.0`** is newer than **`1.9.4`**" in r_sv["reply"]
    r_sqli = try_human_essentials('what is wrong with this Python SQL code: cursor.execute(f"SELECT * FROM users WHERE email = \'{email}\'")', [])
    assert r_sqli and "SQL Injection" in r_sqli["reply"] and "WHERE email = ?" in r_sqli["reply"]
    r_b64 = try_human_essentials("decode base64 QXVyZW9uLU9T into text", [])
    assert r_b64 and "`Aureon-OS`" in r_b64["reply"]

    # 3. Sequential %, date offsets, gcd/lcm, parenthesized linear equations, budget `take-home pay`, temporal honesty
    r_sp = try_human_essentials("if a stock rises by 50% and then drops by 50%, what is the net percentage change?", [])
    assert r_sp and "-25%" in r_sp["reply"]
    r_df = handle_datetime("what date is 90 days from today?", now=dt.datetime(2026, 12, 31, 12, 0))
    assert r_df and "31 March 2027" in r_df
    r_dp = handle_datetime("what date was 45 days ago?", now=dt.datetime(2026, 12, 31, 12, 0))
    assert r_dp and "16 November 2026" in r_dp
    r_gl = try_human_essentials("what is the gcd of 84 and 126 and the lcm of 12 and 18?", [])
    assert r_gl and "**42**" in r_gl["reply"] and "**36**" in r_gl["reply"]
    r_e1 = try_human_essentials("solve 3(x - 2) = 15", [])
    assert r_e1 and "`x = 7`" in r_e1["reply"]
    r_e2 = try_human_essentials("solve (x + 4) / 2 = 9", [])
    assert r_e2 and "`x = 14`" in r_e2["reply"]
    r_bg = try_human_essentials("my monthly take-home pay is £3200, rent is £950, food is £400, and bills are £250. How much do I have left?", [])
    assert r_bg and "£1,600.00" in r_bg["reply"]
    r_fut = try_human_essentials("who won the 2032 FIFA World Cup?", [])
    assert r_fut and "hasn't happened yet" in r_fut["reply"]

    # 4. Duplicate elif dead-branch detector + verified RLE, LCP, interval-overlap, and balanced-brackets kernels
    dead_brackets = (
        "def is_valid(s: str) -> bool:\n"
        "    pairs = {')': '(', ']': '[', '}': '{'}\n"
        "    stack = []\n"
        "    for ch in s:\n"
        "        if ch in pairs:\n"
        "            stack.append(ch)\n"
        "        elif ch in pairs:\n"
        "            return False\n"
        "    return not stack\n"
    )
    ok_d, _, reason_d = _build_general_python_smoke_tests(dead_brackets, "write a Python function to check if brackets are balanced")
    assert ok_d is False and "duplicate unreachable elif" in reason_d

    for prompt, fam in (
        ("write a Python function for run-length encoding of a string", "run_length_encode"),
        ("write a Python function to decode a run-length encoded string like a3b2c1", "run_length_encode"),
        ("write a Python function to find the longest common prefix of a list of strings", "longest_common_prefix"),
        ("write a Python function to check if two intervals (a, b) and (c, d) overlap", "intervals_overlap"),
        ("write a Python function to check if brackets (), [], {} are balanced", "valid_parentheses"),
    ):
        res = run_unified_coding_engine(prompt, skip_llm_draft=True, allow_otf_network=False)
        assert res["ok"] is True and res["problem_family"] == fam and res["test_pilot"]["ok"] is True and res["test_pilot"]["tests_total"] >= 2

    # 5. Structured @file.json 32K comprehension (deterministic, zero hallucination)
    eng = FlagshipAureonLLM(allow_network=False)
    p_js, _ = expand_prompt_attachments("@data/real_data_sources.json summarize this file")
    out_js = eng.complete([{"role": "user", "content": p_js}], enable_on_the_fly=True)
    assert out_js["ok"] is True and out_js["mode"] == "unified_flagship_32k_document_analysis"
    assert "data/real_data_sources.json" in out_js["reply"] and "JSON object" in out_js["reply"]


    # 8. /do planner preserves dictionary/encyclopedia steps alongside repo steps
    steps = AutonomousToolUseOrchestrator().plan_steps("define perspicacious and check git status")
    assert len(steps) == 2 and steps[0]["tool"] == "world_pull_thread" and steps[1]["tool"] == "repo_git_status"


def test_pass26_senior_dev_debugging_git_http_concurrency_and_database_diagnostics() -> None:
    # 1. Multi-code HTTP status breakdown (401, 403, 404, 429, 500, 502)
    r_http = try_human_essentials("What is the difference between HTTP 401, 403, 404, 429, 500, and 502?", [])
    assert r_http is not None
    assert all(code in r_http["reply"] for code in ("401", "403", "404", "429", "500", "502"))
    assert "Bad Gateway" in r_http["reply"] and "Forbidden" in r_http["reply"]

    # 2. Python late-binding closure inside loop (`[lambda: i for i in range(3)]`)
    r_clos = try_human_essentials(
        "Why does `[lambda: i for i in range(3)]` return `[2, 2, 2]` when all functions are called in Python, and what is the fix?",
        [],
    )
    assert r_clos is not None and "i=i" in r_clos["reply"] and "late" in r_clos["reply"].lower()

    # 3. Git merge vs rebase (including Golden Rule on shared branches) & fetch vs pull
    r_reb = try_human_essentials("What is the difference between `git merge` and `git rebase`, and when should you avoid rebasing?", [])
    assert r_reb is not None and "merge commit" in r_reb["reply"].lower() and "linear" in r_reb["reply"].lower() and "shared" in r_reb["reply"].lower()
    r_fp = try_human_essentials("What is the difference between git fetch and git pull?", [])
    assert r_fp is not None and "working tree" in r_fp["reply"].lower()

    # 4. Python concurrency (`asyncio` vs `threading` vs `multiprocessing` & GIL) vs general `process vs thread`
    r_conc = try_human_essentials("In Python, when should I use `asyncio` vs `threading` vs `multiprocessing`?", [])
    assert r_conc is not None and all(k in r_conc["reply"] for k in ("asyncio", "threading", "multiprocessing", "GIL"))
    r_pt = try_human_essentials("Compare a process vs a thread in an operating system", [])
    assert r_pt is not None and "**Process vs Thread:**" in r_pt["reply"]

    # 5. Database B-tree index & write trade-off, ACID properties, N+1 query problem, SQL vs NoSQL
    r_bt = try_human_essentials("Why does adding a B-tree database index speed up `WHERE` queries, and what is the write-performance trade-off?", [])
    assert r_bt is not None and "O(log N)" in r_bt["reply"] and "INSERT" in r_bt["reply"]
    r_acid = try_human_essentials("What does ACID stand for in database transactions?", [])
    assert r_acid is not None and all(w in r_acid["reply"] for w in ("Atomicity", "Consistency", "Isolation", "Durability"))
    r_n1 = try_human_essentials("What is the N+1 query problem in ORMs and SQL, and how do you fix it?", [])
    assert r_n1 is not None and "JOIN" in r_n1["reply"] and "IN (" in r_n1["reply"]
    r_nosql = try_human_essentials("Compare SQL vs NoSQL databases and when to choose each.", [])
    assert r_nosql is not None and "NoSQL" in r_nosql["reply"] and "ACID" in r_nosql["reply"]


def test_pass28_compound_math_dual_units_lexicon_eli5_and_senior_dev_guidance(tmp_path) -> None:
    from aureon.intelligence.dynamic_lexicon_encyclopedia import DynamicLexiconEncyclopedia

    # 1. Compound arithmetic with thousands separator, inline % of, and sqrt()
    r_math = try_human_essentials("What is 17.5% of 2,480 plus sqrt(144)?", [])
    assert r_math is not None and "446" in r_math["reply"]

    # 2. Multi-clause dual unit conversion
    r_unit = try_human_essentials("Convert 72 degrees Fahrenheit to Celsius and 100 km/h to mph", [])
    assert r_unit is not None and "22.22" in r_unit["reply"] and "62.1371" in r_unit["reply"]

    # 3. Compound dictionary define + etymology (offline cache fixture)
    lex = DynamicLexiconEncyclopedia(cache_path=tmp_path / "lex_compound.json")
    lex._put_cached(
        "words",
        "serendipity",
        {
            "word": "serendipity",
            "phonetic": "/ˌsɛɹənˈdɪpɪti/",
            "meanings": [{"pos": "noun", "definitions": ["A fortunate accidental discovery."]}],
            "examples": [],
            "synonyms": ["chance", "fluke"],
            "source": "wiktionary",
            "url": "https://en.wiktionary.org/wiki/serendipity",
        },
    )
    lex._put_cached(
        "etymologies",
        "serendipity",
        {
            "word": "serendipity",
            "etymology": "Coined by Horace Walpole in 1754 from the Persian fairy tale The Three Princes of Serendip.",
            "url": "https://en.wiktionary.org/wiki/serendipity#Etymology",
        },
    )
    r_comp = lex.handle("Define serendipity and give its etymology")
    assert r_comp is not None and r_comp["handler"] == "dynamic_lexicon_compound"
    assert "fortunate accidental discovery" in r_comp["reply"].lower()
    assert "horace walpole" in r_comp["reply"].lower()

    # 4. ELI5 "to a 10 year old" & everyday analogies
    r_rec = try_human_essentials("Explain recursion to a 10 year old with a simple everyday analogy.", [])
    assert r_rec is not None and "nesting dolls" in r_rec["reply"].lower() and "base case" in r_rec["reply"].lower()

    # 5. Senior-dev guidance playbooks (flaky async tests & safe large refactor)
    r_flaky = try_human_essentials("Give me 3 practical tips for debugging a flaky async Python test.", [])
    assert r_flaky is not None and "asyncio.Event" in r_flaky["reply"] and "event loop" in r_flaky["reply"].lower()
    r_ref = try_human_essentials(
        "I'm feeling overwhelmed with a huge codebase refactor. How should I break it down safely as a senior developer?",
        [],
    )
    assert r_ref is not None and "strangler fig" in r_ref["reply"].lower() and "characterization" in r_ref["reply"].lower()


def test_game_window_launch_followup_auto_upgrade_and_anti_wikipedia_hijack(monkeypatch) -> None:
    from pathlib import Path
    from aureon.intelligence.unified_coding_engine import REPO_ROOT
    from aureon.intelligence.unified_metacognitive_reasoner import is_complex_conceptual_prompt

    monkeypatch.setenv("AUREON_DISABLE_WINDOW_SPAWN", "1")

    # 1. Assistant action requests must never trigger conceptual/Wikipedia lookup ("Microsoft Windows" hijack)
    assert is_complex_conceptual_prompt("can you run the game in a new window") is False
    assert is_complex_conceptual_prompt("open it in a new window") is False
    assert is_complex_conceptual_prompt("launch the rocket game") is False

    # 2. Follow-up "can you run the game in a new window" auto-upgrades an older headless SpaceShooterGame and saves GUI app
    legacy_headless_game = (
        "```python\n"
        "class SpaceShooterGame:\n"
        "    def step(self, action='stay'):\n"
        "        return {'score': 0}\n"
        "```"
    )
    prior_turns = [
        {"role": "user", "content": "can you build me a playable rocket ship game were you have to blow up astriods"},
        {"role": "assistant", "content": legacy_headless_game},
    ]
    saved_path: Path | None = None
    try:
        res = try_human_essentials("can you run the game in a new window", prior_turns)
        assert res is not None
        assert res["handler"] == "code_followup_launch_window"
        assert "Microsoft Windows" not in res["reply"]
        assert "rocket_asteroids_game.py" in res["reply"]
        saved_path = REPO_ROOT / "state" / "apps" / "rocket_asteroids_game.py"
        assert saved_path.is_file()
        disk_src = saved_path.read_text(encoding="utf-8")
        assert "def launch_gui_window" in disk_src and "import tkinter as tk" in disk_src
    finally:
        if saved_path is not None:
            saved_path.unlink(missing_ok=True)












