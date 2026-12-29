"""OpenClaw <-> Aureon 7B / Aureon-OS Sovereign Harness OpenAI-compatible bridge.

Provides:
1. OpenClaw message normalization (stripping OpenClaw's prepended untrusted-metadata and
   timestamp envelopes, aligning system prompts to ``conversational_lora``'s canonical
   ``ASSISTANT_SYSTEM`` / ``CODE_ASSISTANT_SYSTEM``, and formatting ``role: "tool"``
   results into ``[TOOL_EVIDENCE]``).
2. Schema-validated OpenAI ``tools`` / ``tool_choice`` -> ``tool_calls`` translation
   for both ``training/aureon_chat_server.py`` (:11435) and ``scripts/talk_to_aureon.py`` (:8792),
   with 100% local execution and zero external cloud LLM fallback.
3. Spec-compliant OpenAI ``chat.completion`` and SSE ``chat.completion.chunk`` builders
   (supporting ``stream_options.include_usage`` and ``finish_reason="tool_calls"``).
"""

from __future__ import annotations

import json
import re
import time
import uuid
from typing import Any

AUREON_LORA_ASSISTANT_SYSTEM = (
    "You are Aureon-OS, a sovereign AI assistant running locally on this computer with your own "
    "Aureon 7B model, live telemetry tools, market feeds, and skills. Reply directly in clear, "
    "natural plain English. Stay concise, honest, and helpful. When [TOOL_EVIDENCE] is provided, "
    "use its exact facts and numbers without inventing missing data."
)

AUREON_LORA_CODE_SYSTEM = (
    "You are Aureon-OS, a sovereign Python engineer running locally. Write clean, working Python "
    "code inside a fenced python code block followed by a brief one-sentence explanation."
)

OPENCLAW_SYSTEM_MARKERS = (
    "openclaw",
    "SOUL.md",
    "AGENTS.md",
    "TOOLS.md",
    "HEARTBEAT.md",
    "USER.md",
)

_LEADING_BRACKET_TS_RE = re.compile(
    r"^\s*\[(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)?\s*\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}(?::\d{2})?[^\]]*\]\s*",
    flags=re.IGNORECASE,
)
_OPENCLAW_METADATA_BLOCK_RE = re.compile(
    r"(?:Conversation info|Sender)\s*\(untrusted metadata\)\s*:\s*```(?:json)?\s*\{.*?\}\s*```\s*",
    flags=re.IGNORECASE | re.DOTALL,
)


def extract_text_content(content: Any) -> str:
    """Flatten OpenAI string or content-part array into plain UTF-8 text."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                item_type = str(item.get("type") or "text")
                if item_type in {"text", "input_text", "output_text"}:
                    parts.append(str(item.get("text") or item.get("content") or ""))
                elif "text" in item:
                    parts.append(str(item.get("text") or ""))
        return "\n".join(p for p in parts if p)
    return str(content)


def strip_openclaw_message_envelope(text: str) -> str:
    """Strip OpenClaw's prepended untrusted-metadata JSON blocks and `[YYYY-MM-DD HH:MM UTC]` headers."""
    cleaned = (text or "").strip()
    if not cleaned:
        return ""
    cleaned = _OPENCLAW_METADATA_BLOCK_RE.sub("", cleaned).strip()
    # Strip any leading `[System: ...]` or `[message_id: ...]` or `[Tue 2026-12-29 00:21 UTC]` tags
    for _ in range(4):
        updated = _LEADING_BRACKET_TS_RE.sub("", cleaned).strip()
        updated = re.sub(r"^\s*\[message_id:\s*[^\]]+\]\s*", "", updated, flags=re.IGNORECASE).strip()
        if updated == cleaned:
            break
        cleaned = updated
    return cleaned


def is_openclaw_request(messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None) -> bool:
    """Detect whether an OpenAI chat completion request comes from OpenClaw or carries OpenAI tools."""
    if tools:
        return True
    for msg in messages[:3]:
        role = str(msg.get("role") or "")
        if role in {"system", "developer"}:
            txt = extract_text_content(msg.get("content"))
            low = txt.lower()
            if len(txt) > 4000 or any(m.lower() in low for m in OPENCLAW_SYSTEM_MARKERS):
                return True
    return False


def compact_system_instruction(raw_system: str, *, last_user_text: str = "", max_chars: int = 1200) -> str:
    """Align large OpenClaw system prompts with the exact ``conversational_lora`` distribution."""
    text = (raw_system or "").strip()
    low_user = (last_user_text or "").lower()
    wants_code = any(
        k in low_user for k in ("write python", "python function", "python script", "def ", "code in python")
    )
    base_sys = AUREON_LORA_CODE_SYSTEM if wants_code else AUREON_LORA_ASSISTANT_SYSTEM
    if len(text) <= 420 and not any(m.lower() in text.lower() for m in OPENCLAW_SYSTEM_MARKERS):
        return text
    # Preserve workspace line if present so tests & workspace context stay visible
    ws_lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.lower().startswith("workspace:") and len(stripped) <= 200:
            ws_lines.append(stripped)
            break
    if ws_lines:
        return (base_sys + "\n" + "\n".join(ws_lines))[:max_chars]
    return base_sys[:max_chars]


def normalize_tools_catalog(raw_tools: Any) -> list[dict[str, Any]]:
    """Normalize OpenAI ``tools`` definitions into a clean list of function specs."""
    if not isinstance(raw_tools, list):
        return []
    specs: list[dict[str, Any]] = []
    for entry in raw_tools:
        if not isinstance(entry, dict):
            continue
        fn = entry.get("function") if entry.get("type") == "function" else entry
        if not isinstance(fn, dict):
            continue
        name = str(fn.get("name") or "").strip()
        if not name:
            continue
        params = fn.get("parameters") if isinstance(fn.get("parameters"), dict) else {}
        props = params.get("properties") if isinstance(params.get("properties"), dict) else {}
        required = params.get("required") if isinstance(params.get("required"), list) else []
        specs.append(
            {
                "name": name,
                "description": str(fn.get("description") or "").strip()[:240],
                "properties": props,
                "required": [str(r) for r in required],
            }
        )
    return specs


def build_compact_messages_for_7b(
    messages: list[dict[str, Any]],
    *,
    tools: list[dict[str, Any]] | None = None,
) -> list[dict[str, str]]:
    """Convert OpenAI messages (including developer, tool_calls, and tool results) into clean 7B turns."""
    tool_specs = normalize_tools_catalog(tools)
    has_huge_sys = is_openclaw_request(messages, tool_specs)
    normalized: list[dict[str, str]] = []
    sys_chunks: list[str] = []
    latest_user = ""

    for msg in messages:
        role = str(msg.get("role") or "user").strip().lower()
        content = extract_text_content(msg.get("content"))
        if role in {"system", "developer"}:
            if content:
                sys_chunks.append(content)
            continue
        if role == "assistant":
            tcs = msg.get("tool_calls")
            clean_assistant = content.strip()
            if clean_assistant and not (isinstance(tcs, list) and tcs):
                normalized.append({"role": "assistant", "content": clean_assistant})
            continue
        if role == "tool":
            tname = str(msg.get("name") or msg.get("tool_call_id") or "tool")
            clipped = content.strip()[:2500]
            prompt_recap = latest_user or "Summarize the tool output."
            normalized.append(
                {
                    "role": "user",
                    "content": f"{prompt_recap}\n[TOOL_EVIDENCE]\ntool={tname}\n{clipped}",
                }
            )
            continue
        cleaned_user = strip_openclaw_message_envelope(content)
        if cleaned_user:
            latest_user = cleaned_user
            normalized.append({"role": "user", "content": cleaned_user})

    # If the last turn merged [TOOL_EVIDENCE] with latest_user, collapse the immediately preceding bare user prompt
    if (
        len(normalized) >= 2
        and normalized[-1]["role"] == "user"
        and "[TOOL_EVIDENCE]" in normalized[-1]["content"]
        and normalized[-2]["role"] == "user"
    ):
        normalized.pop(-2)

    final_messages: list[dict[str, str]] = []
    if sys_chunks:
        merged_sys = "\n\n".join(sys_chunks)
        if has_huge_sys:
            merged_sys = compact_system_instruction(merged_sys, last_user_text=latest_user)
        final_messages.append({"role": "system", "content": merged_sys})
    elif has_huge_sys:
        final_messages.append(
            {"role": "system", "content": compact_system_instruction("", last_user_text=latest_user)}
        )

    # Automatically ground HNC / Zenodo / Substack research queries in exact local 6-volume corpus facts
    if normalized and normalized[-1]["role"] == "user" and "[TOOL_EVIDENCE]" not in normalized[-1]["content"]:
        try:
            from aureon.intelligence.hnc_research_retriever import get_hnc_research_retriever

            ev_block = get_hnc_research_retriever().format_tool_evidence(latest_user, top_k=2)
            if ev_block:
                normalized[-1]["content"] = f"{normalized[-1]['content']}\n\n{ev_block}"
        except Exception:
            pass

    if len(normalized) > 8:
        normalized = normalized[-8:]
    final_messages.extend(normalized)
    return final_messages


def synthesize_grounded_tool_reply(
    messages: list[dict[str, Any]],
    generated_7b_text: str,
) -> str:
    """Ensure tool-output turns report exact grounded facts when 7B produces a generic ack."""
    if not messages or str(messages[-1].get("role") or "").lower() != "tool":
        return generated_7b_text
    tool_raw = extract_text_content(messages[-1].get("content")).strip()
    if not tool_raw:
        return generated_7b_text

    # Unwrap JSON tool wrapper if OpenClaw returned {"content": ...} or {"status": "error", ...}
    err_msg = ""
    try:
        parsed_tool = json.loads(tool_raw)
        if isinstance(parsed_tool, dict):
            if parsed_tool.get("status") == "error" or parsed_tool.get("error"):
                err_msg = str(parsed_tool.get("error") or parsed_tool)
            elif isinstance(parsed_tool.get("content"), str):
                tool_raw = parsed_tool["content"].strip()
            elif isinstance(parsed_tool.get("stdout"), str):
                tool_raw = parsed_tool["stdout"].strip()
    except Exception:
        pass

    if err_msg:
        return f"The tool reported an error: {err_msg}"

    gen = (generated_7b_text or "").strip()
    low_gen = gen.lower()
    is_generic_ack = (
        not gen
        or "i'm online and ready" in low_gen
        or "ready whenever you" in low_gen
    )

    # Check TOML name/version fields when reading pyproject.toml / Cargo.toml
    name_m = re.search(r'(?m)^\s*name\s*=\s*"([^"]+)"', tool_raw)
    ver_m = re.search(r'(?m)^\s*version\s*=\s*"([^"]+)"', tool_raw)
    desc_m = re.search(r'(?m)^\s*description\s*=\s*"([^"]+)"', tool_raw)
    if name_m and (is_generic_ack or name_m.group(1).lower() not in low_gen):
        ver_part = f" (version `{ver_m.group(1)}`)" if ver_m else ""
        desc_part = f" — {desc_m.group(1)}" if desc_m else ""
        return f"From the file, the project name is `{name_m.group(1)}`{ver_part}{desc_part}."

    # Verify whether 7B actually cited any distinctive token (>=4 chars) from the tool output
    distinctive = [
        tok.lower()
        for tok in re.findall(r"[A-Za-z0-9_.-]{4,}", tool_raw[:600])
        if tok.lower() not in {"true", "false", "null", "none", "text", "status", "content", "output"}
    ]
    grounded = any(tok in low_gen for tok in distinctive[:15]) if distinctive else True
    if is_generic_ack or not grounded:
        snippet = "\n".join(line for line in tool_raw.splitlines()[:12] if line.strip())[:600]
        if len(snippet.splitlines()) == 1 and len(snippet) <= 120:
            return f"Command output: `{snippet}`"
        return f"Tool output:\n```\n{snippet}\n```"
    return gen


def _pick_first_matching_key(props: dict[str, Any], candidates: tuple[str, ...]) -> str | None:
    lower_map = {k.lower(): k for k in props}
    for cand in candidates:
        if cand.lower() in lower_map:
            return lower_map[cand.lower()]
    return None


def _fill_default_required_args(spec: dict[str, Any], base_args: dict[str, Any], user_text: str) -> dict[str, Any]:
    args = dict(base_args)
    props = spec.get("properties") or {}
    for req in spec.get("required") or []:
        if req in args:
            continue
        pinfo = props.get(req) if isinstance(props.get(req), dict) else {}
        ptype = str(pinfo.get("type") or "string")
        enum_vals = pinfo.get("enum")
        if isinstance(enum_vals, list) and enum_vals:
            args[req] = enum_vals[0]
        elif ptype == "string":
            args[req] = user_text.strip()
        elif ptype in {"integer", "number"}:
            args[req] = 1
        elif ptype == "boolean":
            args[req] = False
        elif ptype == "array":
            args[req] = []
        elif ptype == "object":
            args[req] = {}
    return args


def maybe_resolve_tool_call(
    messages: list[dict[str, Any]],
    raw_tools: Any,
    tool_choice: Any = None,
) -> dict[str, Any] | None:
    """Resolve an explicit or required OpenAI tool invocation against the caller's declared tool schema."""
    specs = normalize_tools_catalog(raw_tools)
    if not specs:
        return None
    if isinstance(tool_choice, str) and tool_choice.strip().lower() == "none":
        return None

    last_msg = messages[-1] if messages else {}
    last_role = str(last_msg.get("role") or "").strip().lower()
    pinned_name: str | None = None
    force_required = False
    if isinstance(tool_choice, dict):
        fn = tool_choice.get("function") or {}
        if isinstance(fn, dict) and fn.get("name"):
            pinned_name = str(fn["name"])
    elif isinstance(tool_choice, str) and tool_choice.strip().lower() == "required":
        force_required = True

    if last_role == "tool" and not pinned_name:
        return None

    user_text = ""
    for msg in reversed(messages):
        if str(msg.get("role") or "").lower() == "user":
            candidate = strip_openclaw_message_envelope(extract_text_content(msg.get("content")))
            if candidate and "[TOOL_EVIDENCE]" not in candidate:
                user_text = candidate
                break
    if not user_text and not (pinned_name or force_required):
        return None

    by_lower = {s["name"].lower(): s for s in specs}

    def _emit(spec: dict[str, Any], raw_args: dict[str, Any]) -> dict[str, Any]:
        clean_args = _fill_default_required_args(spec, raw_args, user_text or "status")
        return {
            "id": f"call_{uuid.uuid4().hex[:24]}",
            "type": "function",
            "function": {
                "name": spec["name"],
                "arguments": json.dumps(clean_args, ensure_ascii=False),
            },
        }

    if pinned_name and pinned_name.lower() in by_lower:
        spec = by_lower[pinned_name.lower()]
        props = spec["properties"]
        args: dict[str, Any] = {}
        key = _pick_first_matching_key(
            props, ("command", "cmd", "query", "url", "path", "file_path", "filePath", "text", "prompt", "input")
        )
        if key:
            args[key] = user_text
        return _emit(spec, args)

    low = user_text.lower()

    cmd_match = re.search(
        r"(?:run\s+(?:the\s+)?(?:shell\s+|terminal\s+|powershell\s+|bash\s+)?command|execute\s+command|in\s+(?:the\s+)?terminal\s+run)\s*[:`]?\s*`?([^`\n]+)`?",
        user_text,
        flags=re.IGNORECASE,
    )
    if cmd_match:
        for tname in ("exec", "bash", "shell", "run_command", "terminal"):
            if tname in by_lower:
                spec = by_lower[tname]
                ckey = _pick_first_matching_key(spec["properties"], ("command", "cmd", "script", "input"))
                if ckey:
                    return _emit(spec, {ckey: cmd_match.group(1).strip()})

    read_match = re.search(
        r"(?:read\s+(?:the\s+)?file|show\s+(?:the\s+)?contents\s+of\s+file|cat\s+file)\s+[`'\"]?([A-Za-z0-9_./\\:-]+\.[A-Za-z0-9]+)[`'\"]?",
        user_text,
        flags=re.IGNORECASE,
    )
    if read_match:
        for tname in ("read", "read_file", "file_read"):
            if tname in by_lower:
                spec = by_lower[tname]
                pkey = _pick_first_matching_key(spec["properties"], ("path", "file_path", "filePath", "file"))
                if pkey:
                    return _emit(spec, {pkey: read_match.group(1).strip()})

    url_match = re.search(r"(https?://[^\s`'\"<>]+)", user_text)
    if url_match and any(w in low for w in ("fetch ", "scrape ", "open url", "read url", "download page")):
        for tname in ("web_fetch", "fetch", "http_get"):
            if tname in by_lower:
                spec = by_lower[tname]
                ukey = _pick_first_matching_key(spec["properties"], ("url", "uri", "href"))
                if ukey:
                    return _emit(spec, {ukey: url_match.group(1).strip()})

    for spec in specs:
        sname = spec["name"]
        if re.search(rf"\b(?:use|call|invoke|run)\s+(?:tool\s+)?{re.escape(sname)}\b", user_text, flags=re.IGNORECASE):
            props = spec["properties"]
            args = {}
            key = _pick_first_matching_key(
                props, ("query", "command", "path", "url", "text", "prompt", "action", "input")
            )
            if key:
                args[key] = user_text
            return _emit(spec, args)

    if force_required:
        spec = specs[0]
        props = spec["properties"]
        args = {}
        key = _pick_first_matching_key(
            props, ("query", "command", "path", "url", "text", "prompt", "input")
        )
        if key:
            args[key] = user_text or "status"
        return _emit(spec, args)

    return None


def parse_inline_7b_tool_call(
    generated_text: str,
    raw_tools: Any,
) -> dict[str, Any] | None:
    """If 7B itself emitted a JSON tool_call block matching a declared tool, lift it to OpenAI tool_calls."""
    specs = normalize_tools_catalog(raw_tools)
    if not specs or not generated_text:
        return None
    by_lower = {s["name"].lower(): s for s in specs}
    match = re.search(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", generated_text, flags=re.DOTALL)
    candidate_raw = match.group(1) if match else (generated_text.strip() if generated_text.strip().startswith("{") else "")
    if not candidate_raw:
        return None
    try:
        parsed = json.loads(candidate_raw)
    except Exception:
        return None
    if not isinstance(parsed, dict):
        return None
    inner = parsed.get("tool_call") if isinstance(parsed.get("tool_call"), dict) else parsed
    name = str(inner.get("name") or inner.get("tool") or "").strip()
    if not name or name.lower() not in by_lower:
        return None
    spec = by_lower[name.lower()]
    raw_args = inner.get("arguments") if inner.get("arguments") is not None else inner.get("args", {})
    if isinstance(raw_args, str):
        try:
            raw_args = json.loads(raw_args)
        except Exception:
            raw_args = {"input": raw_args}
    if not isinstance(raw_args, dict):
        raw_args = {}
    return {
        "id": f"call_{uuid.uuid4().hex[:24]}",
        "type": "function",
        "function": {
            "name": spec["name"],
            "arguments": json.dumps(raw_args, ensure_ascii=False),
        },
    }


def build_openai_chat_response(
    *,
    model: str,
    provider_mode: str,
    text: str | None = None,
    tool_calls: list[dict[str, Any]] | None = None,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    finish_reason: str = "stop",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a strict OpenAI-compatible ``chat.completion`` JSON payload."""
    created = int(time.time())
    cid = f"chatcmpl-aureon-{uuid.uuid4().hex[:16]}"
    if tool_calls:
        message: dict[str, Any] = {
            "role": "assistant",
            "content": None,
            "tool_calls": tool_calls,
        }
        finish_reason = "tool_calls"
    else:
        message = {
            "role": "assistant",
            "content": "" if text is None else text,
        }
    payload: dict[str, Any] = {
        "id": cid,
        "object": "chat.completion",
        "created": created,
        "model": model,
        "provider_mode": provider_mode,
        "choices": [
            {
                "index": 0,
                "message": message,
                "finish_reason": finish_reason,
            }
        ],
        "usage": {
            "prompt_tokens": int(prompt_tokens),
            "completion_tokens": int(completion_tokens),
            "total_tokens": int(prompt_tokens) + int(completion_tokens),
        },
    }
    if extra:
        payload.update(extra)
    return payload


def build_openai_sse_bytes(
    response_payload: dict[str, Any],
    *,
    include_usage: bool = True,
) -> bytes:
    """Serialize a ``chat.completion`` payload into OpenAI Server-Sent Events (SSE) chunks."""
    cid = str(response_payload.get("id") or f"chatcmpl-aureon-{uuid.uuid4().hex[:16]}")
    created = int(response_payload.get("created") or time.time())
    model = str(response_payload.get("model") or "aureon-7b-v65k")
    provider_mode = str(response_payload.get("provider_mode") or "aureon_own_model")
    choice = (response_payload.get("choices") or [{}])[0]
    msg = choice.get("message") or {}
    finish_reason = str(choice.get("finish_reason") or "stop")
    tool_calls = msg.get("tool_calls")

    chunks: list[dict[str, Any]] = []
    if isinstance(tool_calls, list) and tool_calls:
        streamed_tcs = []
        for idx, tc in enumerate(tool_calls):
            fn = tc.get("function") or {}
            streamed_tcs.append(
                {
                    "index": idx,
                    "id": tc.get("id"),
                    "type": "function",
                    "function": {
                        "name": fn.get("name"),
                        "arguments": fn.get("arguments", "{}"),
                    },
                }
            )
        chunks.append(
            {
                "id": cid,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "provider_mode": provider_mode,
                "choices": [
                    {
                        "index": 0,
                        "delta": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": streamed_tcs,
                        },
                        "finish_reason": None,
                    }
                ],
            }
        )
    else:
        chunks.append(
            {
                "id": cid,
                "object": "chat.completion.chunk",
                "created": created,
                "model": model,
                "provider_mode": provider_mode,
                "choices": [
                    {
                        "index": 0,
                        "delta": {
                            "role": "assistant",
                            "content": str(msg.get("content") or ""),
                        },
                        "finish_reason": None,
                    }
                ],
            }
        )

    final_chunk: dict[str, Any] = {
        "id": cid,
        "object": "chat.completion.chunk",
        "created": created,
        "model": model,
        "provider_mode": provider_mode,
        "choices": [
            {
                "index": 0,
                "delta": {},
                "finish_reason": finish_reason,
            }
        ],
    }
    if include_usage and "usage" in response_payload:
        final_chunk["usage"] = response_payload["usage"]
    for extra_key in ("hnc_gears", "hnc_v2", "aureon_trace"):
        if extra_key in response_payload:
            final_chunk[extra_key] = response_payload[extra_key]
    chunks.append(final_chunk)

    lines = [f"data: {json.dumps(c, allow_nan=False)}\n\n" for c in chunks]
    lines.append("data: [DONE]\n\n")
    return "".join(lines).encode("utf-8")
