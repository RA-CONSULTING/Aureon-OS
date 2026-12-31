"""Multi-Language Developer & Debugging Assistant for Aureon Flagship CLI.

Handles everyday developer questions that do NOT belong in the Python-only AST sandbox
(SQL, PowerShell, Bash, JavaScript/TypeScript, Git, pytest test scaffolding, Python
exception diagnostics, static bug detection on bare Python snippets, and Python language
concept comparisons) with clean, accurate, deterministic output and zero hallucinated flags.
"""
from __future__ import annotations

import ast
import re
from typing import Dict, List, Optional, Tuple


# ─────────────────────────────────────────────────────────────────────────────
# 1. Non-Python language detection (used both here and to guard Python AST sandbox)
# ─────────────────────────────────────────────────────────────────────────────

_NON_PYTHON_LANG_RE = re.compile(
    r"\b(?:sql|mysql|postgres(?:ql)?|sqlite|t-?sql|powershell|pwsh|bash|zsh|shell\s+(?:script|command)|"
    r"javascript|node\.?js|typescript|html|css|dockerfile|docker\s+compose|kubernetes|k8s|"
    r"rust|golang|c\+\+|csharp|c#|java\b(?!script)|swift|kotlin|ruby|php|perl)\b",
    re.I,
)


def is_non_python_dev_request(text: str) -> bool:
    """Return True when the prompt explicitly asks for a non-Python language/CLI tool."""
    low = (text or "").lower()
    if re.search(r"\bpython\b", low) and not re.search(
        r"\b(?:sql\s+query|powershell\s+command|bash\s+command|javascript\s+function|typescript\s+function|git\s+(?:commit|reset|rebase|stash|branch))\b",
        low,
    ):
        return False
    return bool(_NON_PYTHON_LANG_RE.search(low))


# ─────────────────────────────────────────────────────────────────────────────
# 2. SQL query builder
# ─────────────────────────────────────────────────────────────────────────────


def _handle_sql(text: str) -> Optional[str]:
    low = text.lower()
    if not re.search(r"\bsql\b|\bselect\b.*\bfrom\b|\bquery\b.*\btable\b", low):
        return None
    if re.search(r"\b(difference\s+between|compare|versus|\bvs\.?\b|what\s+is\s+sql)\b", low):
        return None

    m_tbl = re.search(r"\b(?:in|from|on)\s+(?:a|an|the)?\s*`?([a-z_][a-z0-9_]*)`?\s+table\b", low) or re.search(
        r"\btable\s+`?([a-z_][a-z0-9_]*)`?\b", low
    )
    table = m_tbl.group(1) if m_tbl else "users"

    # Duplicate rows/values query
    if re.search(r"\bduplicates?\b", low):
        m_col = re.search(r"\bduplicate\s+`?([a-z_][a-z0-9_]*)`?", low)
        col_raw = m_col.group(1) if m_col else "email"
        col = col_raw[:-1] if col_raw.endswith("s") and col_raw not in {"status", "address", "class"} else col_raw
        return (
            f"Use `GROUP BY` with `HAVING COUNT(*) > 1` to find duplicate `{col}` values in `{table}`:\n\n"
            f"```sql\n"
            f"SELECT {col}, COUNT(*) AS duplicate_count\n"
            f"FROM {table}\n"
            f"GROUP BY {col}\n"
            f"HAVING COUNT(*) > 1\n"
            f"ORDER BY duplicate_count DESC;\n"
            f"```\n\n"
            f"If you need the full duplicate rows (including `id`), join back or use a window function:\n\n"
            f"```sql\n"
            f"SELECT *\n"
            f"FROM (\n"
            f"    SELECT *, COUNT(*) OVER (PARTITION BY {col}) AS cnt\n"
            f"    FROM {table}\n"
            f") t\n"
            f"WHERE t.cnt > 1;\n"
            f"```"
        )

    # Second highest / top N
    m_top = re.search(r"\btop\s+(\d+)\b", low)
    if m_top:
        n = int(m_top.group(1))
        return (
            f"```sql\n"
            f"SELECT *\n"
            f"FROM {table}\n"
            f"ORDER BY id DESC\n"
            f"LIMIT {n};\n"
            f"```\n"
            f"Replace `id` with the column you want to rank by (in SQL Server use `SELECT TOP {n} *`)."
        )

    # Count / group by
    if re.search(r"\bcount\b", low):
        return (
            f"```sql\n"
            f"SELECT COUNT(*) AS total_rows\n"
            f"FROM {table};\n"
            f"```"
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 3. PowerShell & Bash command builder
# ─────────────────────────────────────────────────────────────────────────────


def _handle_shell_commands(text: str) -> Optional[str]:
    low = text.lower()
    is_ps = bool(re.search(r"\b(?:powershell|pwsh)\b", low))
    is_bash = bool(re.search(r"\b(?:bash|linux\s+command|unix\s+command|shell\s+command|terminal\s+command)\b", low))
    if not (is_ps or is_bash):
        return None
    if re.search(r"\b(difference\s+between|compare|versus|\bvs\.?\b|what\s+is)\b", low):
        return None

    # Find files by extension and/or size
    if re.search(r"\b(find|list|search|get)\b", low) and re.search(r"\bfiles?\b|\.[a-z0-9]{1,6}\b", low):
        m_ext = re.search(r"(\*\.[a-z0-9]{1,8}|\.[a-z0-9]{1,8})\b", text, re.I)
        pattern = m_ext.group(1) if m_ext else "*.*"
        if pattern.startswith("."):
            pattern = "*" + pattern
        m_size = re.search(
            r"\b(?:larger|bigger|greater|more|over)\s+(?:than\s+)?(\d+(?:\.\d+)?)\s*(kb|mb|gb|bytes?|b)\b",
            low,
        )
        size_ps = ""
        size_bash = ""
        if m_size:
            num, unit = m_size.group(1), m_size.group(2).upper()
            unit_ps = {"B": "", "BYTE": "", "BYTES": "", "KB": "KB", "MB": "MB", "GB": "GB"}.get(unit, "MB")
            unit_bash = {"B": "c", "BYTE": "c", "BYTES": "c", "KB": "k", "MB": "M", "GB": "G"}.get(unit, "M")
            size_ps = f" | Where-Object {{ $_.Length -gt {num}{unit_ps} }}"
            size_bash = f" -size +{num}{unit_bash}"

        if is_ps:
            cmd = (
                f'Get-ChildItem -Path . -Recurse -File -Filter "{pattern}" -ErrorAction SilentlyContinue'
                f"{size_ps} |\n"
                f"    Select-Object FullName, @{{Name='SizeMB';Expression={{[math]::Round($_.Length / 1MB, 2)}}}}, LastWriteTime"
            )
            return (
                f"Run this PowerShell pipeline to find matching `{pattern}` files:\n\n"
                f"```powershell\n{cmd}\n```\n\n"
                f"Replace `.` with a specific folder path if you don't want to scan the current directory."
            )
        cmd = f'find . -type f -name "{pattern}"{size_bash} -exec ls -lh {{}} +'
        return (
            f"Run this Bash command to find matching `{pattern}` files:\n\n"
            f"```bash\n{cmd}\n```"
        )

    # Search text inside files
    if re.search(r"\b(grep|search\s+(?:text|inside|for\s+a\s+string|content)|find\s+text)\b", low):
        if is_ps:
            return (
                "Use `Select-String` recursively in PowerShell:\n\n"
                "```powershell\n"
                'Get-ChildItem -Recurse -File | Select-String -Pattern "your_search_term"\n'
                "```"
            )
        return (
            "Use `grep -rn` in Bash:\n\n"
            "```bash\n"
            'grep -rn "your_search_term" .\n'
            "```"
        )

    # Check open port / listening process
    if re.search(r"\bport\b", low):
        m_port = re.search(r"\bport\s+(\d{2,5})\b", low)
        port = m_port.group(1) if m_port else "8080"
        if is_ps:
            return (
                f"Check which process is listening on port `{port}` in PowerShell:\n\n"
                f"```powershell\n"
                f"Get-NetTCPConnection -LocalPort {port} | Select-Object LocalAddress, LocalPort, State, OwningProcess\n"
                f"```"
            )
        return (
            f"Check which process is listening on port `{port}` in Bash:\n\n"
            f"```bash\n"
            f"lsof -i :{port}  # or: ss -tulpn | grep :{port}\n"
            f"```"
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 4. JavaScript / TypeScript utilities
# ─────────────────────────────────────────────────────────────────────────────


def _handle_javascript(text: str) -> Optional[str]:
    low = text.lower()
    if not re.search(r"\b(?:javascript|typescript|\bjs\b|\bts\b)\b", low):
        return None
    if re.search(r"\b(difference\s+between|compare|versus|\bvs\.?\b|what\s+is)\b", low):
        return None

    if "debounce" in low:
        return (
            "Here is a clean JavaScript `debounce` function that delays invoking `fn` until `delayMs` "
            "milliseconds have passed since the last call:\n\n"
            "```javascript\n"
            "function debounce(fn, delayMs = 300) {\n"
            "  let timerId = null;\n"
            "  return function debounced(...args) {\n"
            "    clearTimeout(timerId);\n"
            "    timerId = setTimeout(() => {\n"
            "      fn.apply(this, args);\n"
            "    }, delayMs);\n"
            "  };\n"
            "}\n\n"
            "// Example:\n"
            "const onSearch = debounce((query) => console.log('Searching:', query), 250);\n"
            "```\n\n"
            "Each new call cancels the pending timer with `clearTimeout` and schedules a fresh one, preserving `this` and all arguments."
        )

    if "throttle" in low:
        return (
            "Here is a JavaScript `throttle` function that runs `fn` at most once every `intervalMs` milliseconds:\n\n"
            "```javascript\n"
            "function throttle(fn, intervalMs = 200) {\n"
            "  let lastRun = 0;\n"
            "  return function throttled(...args) {\n"
            "    const now = Date.now();\n"
            "    if (now - lastRun >= intervalMs) {\n"
            "      lastRun = now;\n"
            "      return fn.apply(this, args);\n"
            "    }\n"
            "  };\n"
            "}\n"
            "```"
        )

    if "fetch" in low or ("async" in low and ("api" in low or "json" in low)):
        return (
            "```javascript\n"
            "async function fetchJson(url) {\n"
            "  const response = await fetch(url);\n"
            "  if (!response.ok) {\n"
            "    throw new Error(`HTTP ${response.status}: ${response.statusText}`);\n"
            "  }\n"
            "  return response.json();\n"
            "}\n"
            "```"
        )

    if "deep" in low and "clone" in low:
        return (
            "In modern JavaScript (Node 17+ and all modern browsers), use the built-in `structuredClone`:\n\n"
            "```javascript\n"
            "const copy = structuredClone(original);\n"
            "```"
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 5. Git workflows (safe, exact flags — never hallucinates fake commands)
# ─────────────────────────────────────────────────────────────────────────────


def _handle_git_howto(text: str) -> Optional[str]:
    low = text.lower()
    if not re.search(r"\bgit\b", low):
        return None
    # Do not intercept repo execution commands like "run git status" or "show git diff"
    if re.match(r"^\s*(?:run|show|check|execute)\s+git\s+(?:status|diff|log)\b", low):
        return None

    if re.search(r"\b(?:undo|revert|uncommit|roll\s*back|cancel)\b", low) and re.search(
        r"\b(?:last|previous|latest|recent)\s+(?:git\s+)?commit\b", low
    ):
        return (
            "To undo your last local commit **without losing your file changes**, use `git reset --soft HEAD~1`:\n\n"
            "```bash\n"
            "# Keep changes staged (ready to re-commit):\n"
            "git reset --soft HEAD~1\n\n"
            "# Or keep changes in your working tree, unstaged:\n"
            "git reset --mixed HEAD~1\n"
            "```\n\n"
            "- If you have **already pushed** the commit to a shared branch, avoid `reset` and use `git revert HEAD` instead so history stays safe.\n"
            "- Avoid `git reset --hard HEAD~1` unless you intentionally want to permanently discard the changes."
        )

    if re.search(r"\b(?:amend|change|edit|fix)\b", low) and re.search(r"\bcommit\s+message\b", low):
        return (
            "To edit the last commit message locally:\n\n"
            "```bash\n"
            'git commit --amend -m "New commit message"\n'
            "```\n\n"
            "If you already pushed that commit, you'd need `git push --force-with-lease` (avoid on shared branches)."
        )

    if re.search(r"\bstash\b", low):
        return (
            "Save uncommitted work temporarily with `git stash`:\n\n"
            "```bash\n"
            "git stash push -m \"work in progress\"   # save tracked changes\n"
            "git stash list                          # view saved stashes\n"
            "git stash pop                           # restore and remove latest stash\n"
            "```"
        )

    if re.search(r"\brename\b", low) and re.search(r"\bbranch\b", low):
        return (
            "Rename your current local Git branch with:\n\n"
            "```bash\n"
            "git branch -m new-branch-name\n"
            "```"
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 6. Python exception diagnostics ("what does KeyError: 'name' mean...")
# ─────────────────────────────────────────────────────────────────────────────

_PY_ERRORS: Dict[str, Tuple[str, str]] = {
    "KeyError": (
        "you tried to look up a key in a Python `dict` that does not exist in that dictionary",
        "Use `d.get({sym}, default)` to return a fallback instead of crashing, check `if {sym} in d:` first, or wrap the lookup in `try ... except KeyError:`.",
    ),
    "IndexError": (
        "you tried to access a list/tuple/string index that is out of range (e.g. index `len(items)` or indexing an empty list)",
        "Check `if idx < len(items):` or `if items:` before indexing, and never mutate a list's length inside a `for i in range(len(items))` loop.",
    ),
    "TypeError": (
        "an operation or function received a value of the wrong type (for example adding a `str` to an `int`, calling a non-callable object, or passing the wrong number of arguments)",
        "Check the types of your variables (`type(x)`) and convert explicitly (`int(x)`, `str(x)`) or verify the function's expected arguments.",
    ),
    "ValueError": (
        "a function received the right type of object, but an invalid value (e.g. `int('abc')` or unpacking the wrong number of items)",
        "Validate or sanitize the input before converting, or handle bad input with `try ... except ValueError:`.",
    ),
    "AttributeError": (
        "you tried to access a method or attribute that doesn't exist on that object — very commonly because a variable is `None`",
        "Check what type the object actually is (`print(type(obj))`) and guard against `None` (`if obj is not None:`).",
    ),
    "NameError": (
        "Python tried to read a variable or function name that has not been defined in the current scope (often a typo or missing import)",
        "Check the spelling/casing of the identifier, confirm it's defined before use, and make sure any needed module is imported.",
    ),
    "ZeroDivisionError": (
        "code attempted to divide or take modulo by `0`",
        "Guard the denominator first (`if denom == 0: ...`) before dividing.",
    ),
    "ModuleNotFoundError": (
        "Python cannot find the package you tried to `import` in the active virtual environment",
        "Install it into the same interpreter you're running (`python -m pip install <package>`) and verify your venv is activated.",
    ),
    "ImportError": (
        "a module was found, but the specific symbol couldn't be imported (often a typo, version mismatch, or circular import)",
        "Verify the symbol name in that module version and check for circular imports between files.",
    ),
    "IndentationError": (
        "Python's block indentation is inconsistent (missing indent after `:`, unexpected extra spaces, or mixed tabs and spaces)",
        "Use consistent 4-space indentation throughout the file and replace any stray tabs with spaces.",
    ),
    "RecursionError": (
        "a recursive function called itself too deeply without hitting a base case (exceeding Python's recursion limit, ~1000 frames)",
        "Check your base case condition and make sure each recursive call shrinks the problem toward it, or rewrite iteratively with a loop.",
    ),
    "FileNotFoundError": (
        "Python tried to open a file path that does not exist relative to the current working directory",
        "Verify the path with `Path(p).resolve()` / `Path(p).exists()`, or create parent directories first with `Path(p).parent.mkdir(parents=True, exist_ok=True)`.",
    ),
    "UnboundLocalError": (
        "a function tried to read a variable before assigning to it locally, even though a global variable with the same name exists",
        "Pass the value in as a parameter and return the updated value (or declare `nonlocal` / `global` if you explicitly intend to mutate outer state).",
    ),
}

_PY_ERR_RE = re.compile(
    r"\b(" + "|".join(_PY_ERRORS.keys()) + r")\b(?:\s*:\s*(['\"]?[A-Za-z0-9_.\- ]{1,40}['\"]?))?",
    re.I,
)


def _handle_python_error_explain(text: str) -> Optional[str]:
    low = text.lower()
    if not re.search(r"\b(what\s+does|mean|why\s+(?:am\s+i|do\s+i)\s+get|how\s+(?:do\s+i|to)\s+fix|explain)\b", low):
        return None
    m = _PY_ERR_RE.search(text)
    if not m:
        return None
    raw_name = m.group(1)
    canon = next((k for k in _PY_ERRORS if k.lower() == raw_name.lower()), None)
    if not canon:
        return None
    detail_raw = (m.group(2) or "").strip()
    detail_clean = detail_raw.strip("'\"")
    # Trim trailing English words accidentally captured after `:` ("KeyError: 'name' mean in Python")
    if detail_raw and detail_raw[0] in ("'", '"'):
        m_q = re.match(r"(['\"][^'\"]+['\"])", detail_raw)
        sym = m_q.group(1) if m_q else "'key'"
    else:
        sym = "'key'"
    meaning, fix_tip = _PY_ERRORS[canon]
    fix_tip = fix_tip.format(sym=sym)

    extra = ""
    if canon == "KeyError":
        key_lit = sym
        extra = (
            f"\n\n```python\n"
            f"# Safe ways to read {key_lit} from a dict `user`:\n"
            f"val = user.get({key_lit}, 'Unknown')   # returns default if missing\n\n"
            f"if {key_lit} in user:\n"
            f"    val = user[{key_lit}]\n"
            f"```"
        )
    header = f"`{canon}: {sym}`" if detail_raw and detail_raw[0] in ("'", '"') else f"`{canon}`"
    return f"{header} means {meaning}.\n\n**How to fix it:** {fix_tip}{extra}"


# ─────────────────────────────────────────────────────────────────────────────
# 7. Static Python Bug Diagnoser for bare/inline snippets
# ─────────────────────────────────────────────────────────────────────────────


def _handle_bare_python_bug(text: str) -> Optional[str]:
    low = text.lower()
    if not re.search(r"\b(debug|fix|bug|wrong\s+with|why\s+does\s+this\s+(?:fail|crash|error)|repair)\b", low):
        return None

    # Pattern A: Mutating a list while iterating by index (`for i in range(len(items)): ... items.remove(...)`)
    m_mut = re.search(
        r"for\s+([a-z_]\w*)\s+in\s+range\(\s*len\(\s*([a-z_]\w*)\s*\)\s*\)\s*:\s*(.*)",
        text,
        re.I | re.S,
    )
    if m_mut and re.search(r"\.\s*(?:remove|pop)\s*\(|del\s+", m_mut.group(3)):
        idx_v, lst_v, body = m_mut.group(1), m_mut.group(2), m_mut.group(3).strip()
        # Try to extract the removal condition (e.g., `if items[i] % 2 == 0:`)
        m_cond = re.search(
            rf"if\s+{re.escape(lst_v)}\s*\[\s*{re.escape(idx_v)}\s*\]\s*([^:]+):",
            body,
        )
        if m_cond:
            cond_expr = m_cond.group(1).strip()
            inv = cond_expr.replace("==", "!=") if "==" in cond_expr else f"not (x {cond_expr})"
            fixed_line = f"{lst_v} = [x for x in {lst_v} if x {inv}]" if "==" in cond_expr else f"{lst_v} = [x for x in {lst_v} if {inv}]"
        else:
            fixed_line = f"{lst_v} = [x for x in {lst_v} if not should_remove(x)]"
        return (
            f"**Bug:** You are mutating `{lst_v}` (`remove`/`pop`) while iterating over `range(len({lst_v}))`. "
            f"Two things break immediately:\n"
            f"1. **`IndexError: list index out of range`** — `range(len({lst_v}))` fixes the upper bound up front, so as soon as you remove an item, `{lst_v}` shrinks and the later indices go past the end.\n"
            f"2. **Skipped elements** — removing index `{idx_v}` shifts the next item left into `{idx_v}`, and the loop moves on to `{idx_v} + 1`, skipping it.\n\n"
            f"**Fix (clean list comprehension — or slice assignment `{lst_v}[:] = ...` to mutate in place):**\n\n"
            f"```python\n"
            f"{fixed_line}\n"
            f"```"
        )

    # Pattern B: `for x in items: ... items.remove(x)` (skips adjacent matching elements)
    m_for_mut = re.search(r"for\s+([a-z_]\w*)\s+in\s+([a-z_]\w*)\s*:\s*.*?\2\.\s*remove\s*\(\s*\1\s*\)", text, re.I | re.S)
    if m_for_mut:
        item_v, lst_v = m_for_mut.group(1), m_for_mut.group(2)
        return (
            f"**Bug:** Calling `{lst_v}.remove({item_v})` while iterating directly over `{lst_v}` shifts remaining elements left, "
            f"causing adjacent matching items to be silently skipped.\n\n"
            f"**Fix:** Build a filtered list with a comprehension (`{lst_v} = [{item_v} for {item_v} in {lst_v} if ...]`)"
            f" or iterate over a shallow copy (`for {item_v} in list({lst_v}):`)."
        )

    # Pattern C: Mutable default argument (`def f(x, items=[]):`)
    m_mdef = re.search(r"def\s+([a-z_]\w*)\s*\((?:[^)]*,\s*)?([a-z_]\w*)\s*=\s*(\[\]|\{\})", text)
    if m_mdef:
        fn, arg, empty_lit = m_mdef.group(1), m_mdef.group(2), m_mdef.group(3)
        return (
            f"**Bug:** Using a mutable default argument (`{arg}={empty_lit}`) in `{fn}` means the **same** object is shared across every call.\n\n"
            f"**Fix:** Default to `None` and initialize inside the function:\n\n"
            f"```python\n"
            f"def {fn}(..., {arg}=None):\n"
            f"    if {arg} is None:\n"
            f"        {arg} = {empty_lit}\n"
            f"```"
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 8. Dynamic pytest unit-test generator ("write a pytest unit test for add(a, b)")
# ─────────────────────────────────────────────────────────────────────────────


def _handle_pytest_generation(text: str) -> Optional[str]:
    low = text.lower()
    if not (
        re.search(r"\b(?:write|create|generate|give\s+me|show\s+me|make)\b", low)
        and re.search(r"\b(?:pytest|unit\s+tests?|test\s+cases?)\b", low)
    ):
        return None
    m_sig = re.search(r"\b([a-z_][a-z0-9_]*)\s*\(([^)]*)\)", text)
    fn_name = m_sig.group(1) if m_sig else "add"
    raw_args = [a.strip() for a in (m_sig.group(2).split(",") if m_sig else ["a", "b"]) if a.strip()]
    if fn_name in {"pytest", "test", "function"}:
        fn_name = "add"
        raw_args = ["a", "b"]

    if fn_name == "add" or (len(raw_args) == 2 and "add" in low):
        code = (
            "import pytest\n\n\n"
            f"def {fn_name}(a, b):\n"
            "    return a + b\n\n\n"
            f"@pytest.mark.parametrize(\n"
            '    "a, b, expected",\n'
            "    [\n"
            "        (2, 3, 5),\n"
            "        (0, 0, 0),\n"
            "        (-4, 7, 3),\n"
            "        (-5, -6, -11),\n"
            "    ],\n"
            ")\n"
            f"def test_{fn_name}_integers(a, b, expected):\n"
            f"    assert {fn_name}(a, b) == expected\n\n\n"
            f"def test_{fn_name}_floats():\n"
            f"    assert {fn_name}(0.1, 0.2) == pytest.approx(0.3)\n"
        )
    else:
        call_sample = ", ".join("1" for _ in raw_args) if raw_args else ""
        code = (
            "import pytest\n\n"
            f"# Replace with your real import, e.g. `from my_module import {fn_name}`\n\n\n"
            f"def test_{fn_name}_basic():\n"
            f"    result = {fn_name}({call_sample})\n"
            "    assert result is not None\n\n\n"
            f"def test_{fn_name}_invalid_input():\n"
            "    with pytest.raises((TypeError, ValueError)):\n"
            f"        {fn_name}(" + ", ".join("None" for _ in (raw_args or ["x"])) + ")\n"
        )
    return (
        f"Here is a clean `pytest` test file for `{fn_name}({', '.join(raw_args)})`:\n\n"
        f"```python\n{code.rstrip()}\n```\n\n"
        f"Save it as `test_{fn_name}.py` and run it with `pytest -v test_{fn_name}.py`."
    )


# ─────────────────────────────────────────────────────────────────────────────
# 9. Core Python concept comparisons ("difference between a list and a tuple in Python")
# ─────────────────────────────────────────────────────────────────────────────


def _handle_python_concept_comparison(text: str) -> Optional[str]:
    low = text.lower()
    if not re.search(r"\b(difference|compare|versus|\bvs\.?\b)\b", low):
        return None
    if "list" in low and "tuple" in low and ("python" in low or "mutable" in low or "immutable" in low):
        return (
            "In Python, the core difference between a **list** and a **tuple** is **mutability**:\n"
            "- **List (`[1, 2, 3]`)** is **mutable** — you can add, remove, or change items in place (`append`, `pop`, `sort`). Best for homogeneous collections whose contents change.\n"
            "- **Tuple (`(1, 2, 3)`)** is **immutable** — once created, its elements cannot be reassigned or resized. Because it is immutable, a tuple is slightly faster/smaller in memory and can be used as a **dictionary key** or **set element** (if its contents are hashable). Best for fixed records like `(lat, lon)` or returning multiple values."
        )
    if "dict" in low and "set" in low and "python" in low:
        return (
            "In Python, both **dicts** and **sets** are hash-table collections with `O(1)` average lookup:\n"
            "- **`dict` (`{'a': 1}`)** maps unique hashable **keys to values** (preserves insertion order).\n"
            "- **`set` (`{'a', 'b'}`)** stores unique hashable **elements only** (no values), and supports set math (`|`, `&`, `-`)."
        )
    if re.search(r"(?:==|\bequals\b)", low) and re.search(r"\b`?is`?\b", low) and "python" in low:
        return (
            "In Python:\n"
            "- **`==`** checks **value equality** (do two objects have equal contents, via `__eq__`).\n"
            "- **`is`** checks **object identity** (are both names pointing to the exact same object in memory, `id(a) == id(b)`). Use `is` for `None` (`x is None`), and `==` for comparing values."
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 10. Real-World DevOps, Dockerfile, Regex, Python HTTP/IO & OS Troubleshooting
# ─────────────────────────────────────────────────────────────────────────────


def _handle_dockerfile(text: str) -> Optional[str]:
    low = text.lower()
    if "dockerfile" not in low:
        return None
    if "fastapi" in low or "uvicorn" in low:
        return (
            "Here is a clean, production-ready `Dockerfile` for a Python **FastAPI** app:\n\n"
            "```dockerfile\n"
            "FROM python:3.12-slim\n\n"
            "ENV PYTHONDONTWRITEBYTECODE=1 \\\n"
            "    PYTHONUNBUFFERED=1\n\n"
            "WORKDIR /app\n\n"
            "COPY requirements.txt .\n"
            "RUN pip install --no-cache-dir -r requirements.txt\n\n"
            "COPY . .\n\n"
            "EXPOSE 8000\n"
            'CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]\n'
            "```\n\n"
            "Build and run with `docker build -t my-fastapi .` and `docker run -p 8000:8000 my-fastapi`."
        )
    if "flask" in low:
        return (
            "```dockerfile\n"
            "FROM python:3.12-slim\n"
            "WORKDIR /app\n"
            "COPY requirements.txt .\n"
            "RUN pip install --no-cache-dir -r requirements.txt\n"
            "COPY . .\n"
            "EXPOSE 5000\n"
            'CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]\n'
            "```"
        )
    if "python" in low:
        return (
            "```dockerfile\n"
            "FROM python:3.12-slim\n"
            "WORKDIR /app\n"
            "COPY requirements.txt .\n"
            "RUN pip install --no-cache-dir -r requirements.txt\n"
            "COPY . .\n"
            'CMD ["python", "main.py"]\n'
            "```"
        )
    return None


def _handle_regex_request(text: str) -> Optional[str]:
    low = text.lower()
    if not re.search(r"\b(?:regex|regular\s+expression)\b", low):
        return None
    if "postcode" in low or ("uk" in low and "post" in low):
        return (
            "Here is the standard regex for **UK postcodes** (case-insensitive, handles optional space and `GIR 0AA`):\n\n"
            "```regex\n"
            r"^(GIR\s?0AA|[A-PR-UWYZ][A-HK-Y]?\d[A-Z\d]?\s?\d[ABD-HJLNP-UW-Z]{2})$"
            "\n```\n\n"
            "In Python:\n\n"
            "```python\n"
            "import re\n\n"
            'UK_POSTCODE_RE = re.compile(r"^(?:GIR\\s?0AA|[A-PR-UWYZ][A-HK-Y]?\\d[A-Z\\d]?\\s?\\d[ABD-HJLNP-UW-Z]{2})$", re.IGNORECASE)\n\n'
            'assert UK_POSTCODE_RE.match("BT1 5GS") is not None\n'
            'assert UK_POSTCODE_RE.match("SW1A 1AA") is not None\n'
            "```"
        )
    if "ipv4" in low or "ip address" in low:
        return (
            "```regex\n"
            r"^(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$"
            "\n```"
        )
    if "iso" in low and "date" in low:
        return (
            "```regex\n"
            r"^\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])$"
            "\n```"
        )
    if "uuid" in low:
        return (
            "```regex\n"
            r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
            "\n```"
        )
    return None


def _handle_python_http_io(text: str) -> Optional[str]:
    low = text.lower()
    if (
        re.search(r"\bpython\b", low)
        and re.search(r"\b(requests|httpx|urllib)\b", low)
        and re.search(r"\b(fetch|get|download|call|request|url|json|api)\b", low)
    ):
        return (
            "Here is a clean, safe Python function using `requests` with a timeout, status check, and JSON parsing:\n\n"
            "```python\n"
            "from typing import Any\n"
            "import requests\n\n\n"
            "def fetch_json(url: str, timeout: float = 10.0) -> Any:\n"
            '    """Fetch and parse a JSON payload from `url` using requests."""\n'
            '    response = requests.get(url, timeout=timeout, headers={"Accept": "application/json"})\n'
            "    response.raise_for_status()\n"
            "    return response.json()\n"
            "```\n\n"
            "Always pass `timeout=` so a stalled server can't hang your script, and `response.raise_for_status()` to fail cleanly on 4xx/5xx errors."
        )
    return None


def _handle_os_dev_howto(text: str) -> Optional[str]:
    low = text.lower()
    # Python virtual environment creation & activation
    if re.search(r"\b(venv|virtual\s+environment)\b", low) and re.search(r"\b(create|make|set\s*up|activate|python)\b", low):
        if "windows" in low or "powershell" in low:
            return (
                "Create and activate a Python virtual environment on **Windows**:\n\n"
                "```powershell\n"
                "# 1. Create the virtual environment\n"
                "python -m venv .venv\n\n"
                "# 2. Activate in PowerShell:\n"
                ".\\.venv\\Scripts\\Activate.ps1\n\n"
                "# (Or in Command Prompt / cmd.exe:)\n"
                ".\\.venv\\Scripts\\activate.bat\n"
                "```\n\n"
                "If PowerShell blocks `Activate.ps1` with an execution-policy error, run "
                "`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or invoke `.\\.venv\\Scripts\\python.exe` directly."
            )
        return (
            "Create and activate a Python virtual environment:\n\n"
            "```bash\n"
            "python3 -m venv .venv\n"
            "source .venv/bin/activate        # macOS / Linux\n"
            "# Windows PowerShell: .\\.venv\\Scripts\\Activate.ps1\n"
            "```"
        )

    # Kill a process listening on a port
    m_port = re.search(r"\b(?:kill|stop|end|terminate|free)\b[^.?!]{0,45}\bport\s+(\d{2,5})\b", low)
    if m_port:
        port = m_port.group(1)
        if "windows" in low or "powershell" in low:
            return (
                f"To find and kill the process using **port {port}** on **Windows**:\n\n"
                f"**PowerShell (recommended):**\n"
                f"```powershell\n"
                f"$procId = (Get-NetTCPConnection -LocalPort {port} -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).OwningProcess\n"
                f"if ($procId) {{ Stop-Process -Id $procId -Force }}\n"
                f"```\n\n"
                f"**Command Prompt (`cmd`):**\n"
                f"```cmd\n"
                f"netstat -ano | findstr :{port}\n"
                f"taskkill /PID <PID_FROM_LAST_COLUMN> /F\n"
                f"```"
            )
        return (
            f"To kill the process using **port {port}** on Linux / macOS:\n\n"
            f"```bash\n"
            f"lsof -ti :{port} | xargs kill -9\n"
            f"```"
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Router
# ─────────────────────────────────────────────────────────────────────────────


def try_dev_assistant(last_user: str) -> Optional[Dict[str, str]]:
    """Return {"reply", "handler"} for confidently handled dev/debugging prompts, else None."""
    text = (last_user or "").strip()
    if not text or len(text) > 2000:
        return None
    for name, fn in (
        ("dockerfile_generator", _handle_dockerfile),
        ("regex_generator", _handle_regex_request),
        ("python_http_io", _handle_python_http_io),
        ("os_dev_howto", _handle_os_dev_howto),
        ("pytest_generator", _handle_pytest_generation),
        ("python_bug_diagnoser", _handle_bare_python_bug),
        ("python_error_explainer", _handle_python_error_explain),
        ("python_concept_compare", _handle_python_concept_comparison),
        ("git_workflow", _handle_git_howto),
        ("sql_query", _handle_sql),
        ("shell_command", _handle_shell_commands),
        ("javascript_utility", _handle_javascript),
    ):
        reply = fn(text)
        if reply:
            return {"reply": reply, "handler": name}
    return None
