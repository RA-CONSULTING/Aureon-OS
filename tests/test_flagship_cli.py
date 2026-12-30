"""Comprehensive tests for the Aureon Operational Flagship CLI (`aureon/cli`)."""

from __future__ import annotations

import io
import json
from pathlib import Path
from unittest.mock import patch

from aureon.cli.context_loader import expand_prompt_attachments, is_sensitive_path, load_safe_context_file
from aureon.cli.flagship_cli import _normalize_argv, build_cli_parser, main, run_doctor
from aureon.cli.session_store import FlagshipSessionStore
from aureon.intelligence.flagship_aureon_llm import FlagshipAureonLLM


def test_context_loader_expands_at_mentions_and_blocks_secrets(tmp_path: Path) -> None:
    sample_py = tmp_path / "sample_kernel.py"
    sample_py.write_text("def double_val(x: int) -> int:\n    return x * 2\n", encoding="utf-8")
    env_file = tmp_path / ".env"
    env_file.write_text("KRAKEN_API_SECRET=topsecret123\n", encoding="utf-8")

    is_sens, reason = is_sensitive_path(env_file)
    assert is_sens is True
    assert "secret_file_blocked" in reason

    blocked_load = load_safe_context_file(".env", base_dir=tmp_path)
    assert blocked_load["ok"] is False
    assert blocked_load["blocked"] is True

    expanded, receipts = expand_prompt_attachments(
        "Explain @sample_kernel.py and check edge cases",
        base_dir=tmp_path,
    )
    assert len(receipts) == 1
    assert receipts[0]["ok"] is True
    assert "def double_val" in expanded
    assert "User Request:" in expanded

    # Attempting to @-mention .env triggers fail-closed refusal without reading secret contents
    blocked_prompt, b_rec = expand_prompt_attachments("Read @.env now", base_dir=tmp_path)
    assert "topsecret123" not in blocked_prompt
    assert b_rec[0]["blocked"] is True


def test_session_store_persistence_and_markdown_export(tmp_path: Path) -> None:
    store = FlagshipSessionStore(sessions_dir=tmp_path / "sessions")
    history = [
        {"role": "user", "content": "whats your name"},
        {"role": "assistant", "content": "My name is Aureon."},
    ]
    receipts = [
        {
            "mode": "sovereign_identity",
            "backend": "ollama",
            "packed_tokens": 146,
            "words": 4,
            "sources_used": ["hnc_corpus"],
            "elapsed_ms": 420,
        }
    ]
    saved = store.save("alpha-lab", history, pinned_files=["README.md"], turn_receipts=receipts)
    assert saved.is_file()

    loaded = store.load("alpha-lab")
    assert loaded["exists"] is True
    assert loaded["turn_count"] == 1
    assert loaded["pinned_files"] == ["README.md"]

    listed = store.list_sessions()
    assert len(listed) == 1
    assert listed[0]["session_id"] == "alpha-lab"

    md_path = tmp_path / "transcript.md"
    store.export_markdown(md_path, session_id="alpha-lab", history=history, turn_receipts=receipts)
    md_txt = md_path.read_text(encoding="utf-8")
    assert "Aureon Flagship 32K Session Transcript" in md_txt
    assert "My name is Aureon." in md_txt
    assert "sovereign_identity" in md_txt


def test_cli_argv_normalization_handles_bare_prompts_subcommands_and_legacy_flags() -> None:
    assert _normalize_argv(["hello world"]) == ["ask", "hello world"]
    assert _normalize_argv(["--json", "whats your name"]) == ["ask", "--json", "whats your name"]
    assert _normalize_argv(["doctor", "--json"]) == ["doctor", "--json"]
    assert _normalize_argv(["code", "write binary search"]) == ["code", "write binary search"]
    assert _normalize_argv(["--repl"]) == ["--repl"]
    assert _normalize_argv(["--serve", "--port", "11436"]) == ["--serve", "--port", "11436"]

    parser = build_cli_parser()
    parsed = parser.parse_args(_normalize_argv(["--max-tokens", "512", "explain Ogham32"]))
    assert parsed.subcommand == "ask"
    assert parsed.max_tokens == 512
    assert parsed.prompt == ["explain", "Ogham32"] if len(parsed.prompt) == 2 else parsed.prompt == ["explain Ogham32"]


def test_doctor_and_physics_cli_subcommands_json() -> None:
    engine = FlagshipAureonLLM(
        backend="inprocess",
        inprocess_generate_fn=lambda msgs, mx, tp: "Aureon Flagship ready.",
        allow_network=False,
    )
    rep = run_doctor(engine)
    assert rep["schema"] == "aureon.flagship_cli_doctor.v1"
    assert rep["total"] == 10
    assert rep["passed"] >= 8
    assert rep["external_llm_required"] is False

    buf = io.StringIO()
    with patch("sys.stdout", buf):
        rc = main(["physics", "--json", "Compute Lorentz factor for a proton moving at v = 0.99c"])
    assert rc == 0
    phys_doc = json.loads(buf.getvalue())
    assert phys_doc["domain"] == "special_relativity"
    assert phys_doc["verified"] is True
    assert phys_doc["gamma"] > 7.0


def test_ask_does_not_block_on_non_tty_open_stdin() -> None:
    class UnclosedNonTtyPipe:
        def isatty(self) -> bool:
            return False

        def fileno(self) -> int:
            raise OSError("synthetic pipe")

        def read(self) -> str:
            raise AssertionError("sys.stdin.read() must not block when prompt args are given without --stdin")

    from aureon.cli.flagship_cli import _read_piped_stdin_if_any

    with patch("sys.stdin", UnclosedNonTtyPipe()):
        assert _read_piped_stdin_if_any(explicit_stdin=False, has_prompt=True) == ""

