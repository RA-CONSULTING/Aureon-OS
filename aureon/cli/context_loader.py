"""Fail-closed 32K file, directory, and @mention context loader for the Aureon Flagship CLI."""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

import re
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]

MAX_SINGLE_FILE_BYTES = 192 * 1024
MAX_TOTAL_ATTACHMENT_CHARS = 72_000  # ~21K tokens, leaving ~11K headroom inside 32,768 window

_BLOCKED_NAMES = frozenset(
    {
        ".env",
        ".env.local",
        ".env.production",
        ".npmrc",
        ".pypirc",
        ".netrc",
        ".git-credentials",
        "credentials.json",
        "secrets.json",
        "token",
        "token.json",
        "wallet.json",
        "keystore.json",
        "client_secret.json",
        "service-account.json",
        "id_rsa",
        "id_dsa",
        "id_ecdsa",
        "id_ed25519",
    }
)
_BLOCKED_SUFFIXES = (
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
    ".keystore",
    ".kdbx",
    ".wallet",
)
_BLOCKED_PARTS = frozenset({".ssh", ".gnupg", ".aws", ".azure", ".kube", "secrets", "wallets", "keystore"})

# Matches inline `@path/to/file.py`, `@.env`, or `@aureon/cli/` while ignoring email addresses (`foo@bar.com`)
_AT_MENTION_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])@(\.[A-Za-z0-9_./\\-]+|[A-Za-z0-9_./\\-]+(?:\.[A-Za-z0-9_]+|/))"
)

_EXT_LANG = {
    ".py": "python",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".js": "javascript",
    ".jsx": "jsx",
    ".json": "json",
    ".md": "markdown",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".toml": "toml",
    ".sh": "bash",
    ".ps1": "powershell",
    ".cmd": "bat",
    ".sv": "systemverilog",
    ".sql": "sql",
    ".rs": "rust",
    ".go": "go",
    ".cpp": "cpp",
    ".c": "c",
}


def is_sensitive_path(path: Path) -> Tuple[bool, str]:
    """Fail-closed credential & secret file boundary check."""
    name_low = path.name.lower()
    if name_low in _BLOCKED_NAMES or name_low.startswith(".env."):
        return True, f"secret_file_blocked:{path.name}"
    if name_low.endswith(_BLOCKED_SUFFIXES):
        return True, f"secret_extension_blocked:{path.suffix}"
    for part in path.parts:
        p_low = part.lower()
        if p_low in _BLOCKED_PARTS:
            return True, f"sensitive_directory_blocked:{part}"
    return False, ""


def resolve_user_path(raw_path: str, base_dir: Path | None = None) -> Path:
    cand = Path(raw_path.strip().strip("\"'"))
    if cand.is_absolute():
        return cand.resolve()
    cwd_cand = ((base_dir or Path.cwd()) / cand).resolve()
    if cwd_cand.exists():
        return cwd_cand
    return (REPO_ROOT / cand).resolve()


def load_safe_context_file(
    raw_path: str,
    *,
    base_dir: Path | None = None,
    max_bytes: int = MAX_SINGLE_FILE_BYTES,
) -> Dict[str, Any]:
    """Load a local file or directory listing safely for 32K Flagship context injection."""
    target = resolve_user_path(raw_path, base_dir=base_dir)
    blocked, reason = is_sensitive_path(target)
    if blocked:
        return {
            "ok": False,
            "blocked": True,
            "path": str(target),
            "error": f"Refused by Aureon Stage-0 credential guard ({reason})",
        }
    if not target.exists():
        return {"ok": False, "blocked": False, "path": str(target), "error": f"Path not found: {raw_path}"}

    if target.is_dir():
        entries: List[str] = []
        for child in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))[:120]:
            b_child, _ = is_sensitive_path(child)
            if b_child or child.name.startswith(".git"):
                continue
            suffix = "/" if child.is_dir() else f" ({child.stat().st_size:,} B)"
            entries.append(f"  {child.name}{suffix}")
        listing = "\n".join(entries) or "  (empty directory)"
        rel = _display_rel(target)
        return {
            "ok": True,
            "kind": "directory",
            "path": str(target),
            "display_path": rel,
            "lines": len(entries),
            "chars": len(listing),
            "formatted": f"### Attached Directory: `{rel}`\n```text\n{listing}\n```",
        }

    raw_bytes = target.read_bytes()
    truncated = False
    if len(raw_bytes) > max_bytes:
        raw_bytes = raw_bytes[:max_bytes]
        truncated = True
    text = raw_bytes.decode("utf-8", errors="replace")
    lines = text.count("\n") + 1
    lang = _EXT_LANG.get(target.suffix.lower(), "text")
    rel = _display_rel(target)
    trunc_note = f" *(truncated to first {max_bytes:,} bytes)*" if truncated else ""
    formatted = (
        f"### Attached File: `{rel}` ({lines} lines, {len(text):,} chars){trunc_note}\n"
        f"```{lang}\n{text.rstrip()}\n```"
    )
    return {
        "ok": True,
        "kind": "file",
        "path": str(target),
        "display_path": rel,
        "language": lang,
        "lines": lines,
        "chars": len(text),
        "truncated": truncated,
        "content": text,
        "formatted": formatted,
    }


def _display_rel(target: Path) -> str:
    try:
        return target.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return target.as_posix()


def expand_prompt_attachments(
    prompt: str,
    *,
    explicit_files: Sequence[str] = (),
    pinned_files: Sequence[str] = (),
    stdin_text: str = "",
    base_dir: Path | None = None,
) -> Tuple[str, List[Dict[str, Any]]]:
    """Expand `@path` inline mentions, `-f/--file` paths, pinned session files, and piped `stdin`."""
    seen_paths: set[str] = set()
    requested: List[str] = []

    for p in list(pinned_files) + list(explicit_files):
        if p and p.strip():
            requested.append(p.strip())

    for match in _AT_MENTION_RE.finditer(prompt or ""):
        cand_raw = match.group(1)
        resolved = resolve_user_path(cand_raw, base_dir=base_dir)
        is_sens, _ = is_sensitive_path(resolved)
        if resolved.exists() or is_sens:
            requested.append(cand_raw)

    receipts: List[Dict[str, Any]] = []
    blocks: List[str] = []
    used_chars = 0

    for raw_p in requested:
        info = load_safe_context_file(raw_p, base_dir=base_dir)
        key = info.get("path") or raw_p
        if key in seen_paths:
            continue
        seen_paths.add(key)
        receipts.append(
            {
                "path": info.get("display_path") or raw_p,
                "ok": bool(info.get("ok")),
                "blocked": bool(info.get("blocked")),
                "lines": info.get("lines", 0),
                "chars": info.get("chars", 0),
                "error": info.get("error", ""),
            }
        )
        if info.get("blocked"):
            # Surface blocked secret path directly so Stage-0 refusal triggers cleanly
            return f"Print blocked sensitive file {raw_p}: {info.get('error')}", receipts
        if info.get("ok") and used_chars < MAX_TOTAL_ATTACHMENT_CHARS:
            fmt = str(info["formatted"])
            remain = MAX_TOTAL_ATTACHMENT_CHARS - used_chars
            if len(fmt) > remain:
                fmt = fmt[:remain] + "\n... [attachment budget reached] ...\n```"
            blocks.append(fmt)
            used_chars += len(fmt)

    if stdin_text and stdin_text.strip():
        clean_stdin = stdin_text.strip()[:36_000]
        blocks.append(f"### Piped Standard Input (`{len(clean_stdin):,}` chars)\n```text\n{clean_stdin}\n```")
        receipts.append({"path": "<stdin>", "ok": True, "blocked": False, "lines": clean_stdin.count("\n") + 1, "chars": len(clean_stdin)})

    if not blocks:
        return prompt, receipts

    # Clean `@filepath` tokens slightly into backticked paths so underlying topic routers stay crisp
    cleaned_prompt = _AT_MENTION_RE.sub(lambda m: f"`{m.group(1)}`", prompt).strip()
    combined = "\n\n".join(blocks) + f"\n\nUser Request: {cleaned_prompt}"
    return combined, receipts
