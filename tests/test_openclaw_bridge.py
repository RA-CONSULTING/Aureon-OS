"""Unit tests for the OpenClaw <-> Aureon 7B / Sovereign Harness bridge."""

from __future__ import annotations

import io
import json
from unittest import mock

from aureon.integrations.openclaw_bridge import (
    build_compact_messages_for_7b,
    build_openai_chat_response,
    build_openai_sse_bytes,
    is_openclaw_request,
    maybe_resolve_tool_call,
    parse_inline_7b_tool_call,
)
from tests.test_aureon_chat_server import _handler_without_socket, _run_strict_server, fake_runtime  # noqa: F401
from training import aureon_chat_server as server_module


SAMPLE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "exec",
            "description": "Execute a shell command on the local machine.",
            "parameters": {
                "type": "object",
                "properties": {
                    "command": {"type": "string"},
                },
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read",
            "description": "Read a file from disk.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                },
                "required": ["path"],
            },
        },
    },
]


def test_openclaw_detection_and_system_prompt_compaction() -> None:
    giant_sys = "# SOUL.md\nOpenClaw Agent\nWorkspace: C:/Users/Alfie/project\n" + (" boilerplate " * 900)
    messages = [
        {"role": "developer", "content": giant_sys},
        {"role": "user", "content": [{"type": "text", "text": "Hello Aureon!"}]},
    ]
    assert is_openclaw_request(messages) is True
    compacted = build_compact_messages_for_7b(messages, tools=SAMPLE_TOOLS)
    assert compacted[0]["role"] == "system"
    assert len(compacted[0]["content"]) <= 1800
    assert "Workspace: C:/Users/Alfie/project" in compacted[0]["content"]
    assert compacted[-1] == {"role": "user", "content": "Hello Aureon!"}


def test_explicit_command_and_read_resolve_to_openai_tool_calls() -> None:
    tc_exec = maybe_resolve_tool_call(
        [{"role": "user", "content": "Please run command: `python --version`"}],
        SAMPLE_TOOLS,
        "auto",
    )
    assert tc_exec is not None
    assert tc_exec["function"]["name"] == "exec"
    assert json.loads(tc_exec["function"]["arguments"]) == {"command": "python --version"}

    tc_read = maybe_resolve_tool_call(
        [{"role": "user", "content": "Read file README.md and summarize it"}],
        SAMPLE_TOOLS,
        "auto",
    )
    assert tc_read is not None
    assert tc_read["function"]["name"] == "read"
    assert json.loads(tc_read["function"]["arguments"]) == {"path": "README.md"}

    # Once tool result arrives, do not emit another loop call automatically
    after_tool = maybe_resolve_tool_call(
        [
            {"role": "user", "content": "Please run command: `python --version`"},
            {"role": "assistant", "content": None, "tool_calls": [tc_exec]},
            {"role": "tool", "tool_call_id": tc_exec["id"], "name": "exec", "content": "Python 3.13.9"},
        ],
        SAMPLE_TOOLS,
        "auto",
    )
    assert after_tool is None


def test_inline_7b_tool_call_promotion_and_sse_serialization() -> None:
    tc = parse_inline_7b_tool_call(
        '<tool_call>{"name": "read", "arguments": {"path": "pyproject.toml"}}</tool_call>',
        SAMPLE_TOOLS,
    )
    assert tc is not None
    assert tc["function"]["name"] == "read"
    resp = build_openai_chat_response(
        model="aureon-7b-v65k",
        provider_mode="aureon_own_model",
        tool_calls=[tc],
        prompt_tokens=15,
        completion_tokens=10,
    )
    assert resp["choices"][0]["finish_reason"] == "tool_calls"
    assert resp["choices"][0]["message"]["content"] is None
    sse_text = build_openai_sse_bytes(resp, include_usage=True).decode("utf-8")
    assert '"tool_calls"' in sse_text
    assert '"finish_reason": "tool_calls"' in sse_text
    assert "data: [DONE]" in sse_text


def test_chat_server_handles_openclaw_tool_call_request(fake_runtime, monkeypatch) -> None:  # noqa: F811
    holder = _run_strict_server(fake_runtime, monkeypatch)
    monkeypatch.setattr(server_module, "_capture_organism", lambda: {"all_turned": True})
    monkeypatch.setattr(server_module, "_with_gears", lambda body, text, organism=None: body)
    handler = _handler_without_socket(holder["handler"], "/v1/chat/completions")
    payload = json.dumps(
        {
            "model": "aureon-7b-v65k",
            "messages": [
                {"role": "system", "content": "OpenClaw SOUL.md agent"},
                {"role": "user", "content": "Run command: `echo hello-aureon`"},
            ],
            "tools": SAMPLE_TOOLS,
            "tool_choice": "auto",
            "max_completion_tokens": 512,
        }
    ).encode("utf-8")
    handler.headers = {"Content-Length": str(len(payload))}
    handler.rfile = io.BytesIO(payload)

    handler.do_POST()

    status, response = handler.responses[0]
    assert status == 200
    choice = response["choices"][0]
    assert choice["finish_reason"] == "tool_calls"
    assert choice["message"]["tool_calls"][0]["function"]["name"] == "exec"
    assert json.loads(choice["message"]["tool_calls"][0]["function"]["arguments"]) == {
        "command": "echo hello-aureon"
    }
