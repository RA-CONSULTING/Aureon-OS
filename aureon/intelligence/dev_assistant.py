"""Multi-Language Developer & Debugging Assistant for Aureon Flagship CLI.

Handles everyday developer questions that do NOT belong in the Python-only AST sandbox
(SQL, PowerShell, Bash, JavaScript/TypeScript, Git, pytest test scaffolding, Python
exception diagnostics, static bug detection on bare Python snippets, and Python language
concept comparisons) with clean, accurate, deterministic output and zero hallucinated flags.
"""
from __future__ import annotations

import base64
import colorsys
import csv
import datetime as _dt
import hashlib
import io
import ipaddress
import json
import re
import subprocess
import uuid
from pathlib import Path
from typing import Dict, List, Tuple
from urllib.parse import parse_qs, quote, unquote, urlsplit, urlunsplit

REPO_ROOT = Path(__file__).resolve().parents[2]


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


def _handle_sql(text: str) -> str | None:
    low = text.lower()
    if not re.search(r"\bsql\b|\bselect\b.*\bfrom\b|\bquery\b.*\btable\b", low):
        return None
    if re.search(r"\b(difference\s+between|compare|versus|\bvs\.?\b|what\s+is\s+sql)\b", low):
        return None

    m_tbl = re.search(r"\b(?:in|from|on)\s+(?:a|an|the)?\s*`?([a-z_][a-z0-9_]*)`?\s+table\b", low) or re.search(
        r"\btable\s+`?([a-z_][a-z0-9_]*)`?\b", low
    )
    table = m_tbl.group(1) if m_tbl else "users"

    # CREATE TABLE DDL ("write a SQL CREATE TABLE statement for users with id, email, name, created_at")
    if re.search(r"\bcreate\s+table\b", low):
        m_ct = re.search(
            r"\bcreate\s+table\b(?:\s+statement)?\s+(?:for\s+)?(?:a\s+|the\s+)?`?([a-z_][a-z0-9_]*)`?(?:\s+with\s+(.+))?$",
            low,
        )
        tname = m_ct.group(1) if m_ct else table
        raw_cols = (m_ct.group(2) if (m_ct and m_ct.group(2)) else "id, name, email, created_at").strip(" ?.")
        cols = [
            re.sub(r"[^a-z0-9_]", "", c.strip())
            for c in re.split(r"\s*,\s*|\s+and\s+", raw_cols)
            if re.sub(r"[^a-z0-9_]", "", c.strip())
        ] or ["id", "name", "email", "created_at"]

        def _col_ddl(col: str) -> str:
            if col == "id":
                return "    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY"
            if col.endswith("_id"):
                return f"    {col} BIGINT NOT NULL"
            if "email" in col:
                return f"    {col} VARCHAR(255) NOT NULL UNIQUE"
            if col.endswith(("_at", "_time", "_timestamp")) or col in {"created", "updated", "timestamp"}:
                return f"    {col} TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP"
            if col.endswith("_date") or col in {"date", "dob", "birthdate"}:
                return f"    {col} DATE"
            if col.startswith(("is_", "has_")) or col in {"active", "enabled", "verified"}:
                return f"    {col} BOOLEAN NOT NULL DEFAULT TRUE"
            if any(k in col for k in ("price", "amount", "total", "balance", "salary", "cost")):
                return f"    {col} NUMERIC(12, 2) NOT NULL DEFAULT 0.00"
            if any(k in col for k in ("count", "qty", "quantity", "age", "year", "port")):
                return f"    {col} INTEGER"
            if col in {"name", "title", "username", "slug", "status", "role"}:
                return f"    {col} VARCHAR(255) NOT NULL"
            return f"    {col} TEXT"

        body_ddl = ",\n".join(_col_ddl(c) for c in cols)
        return (
            f"Here is a clean SQL `CREATE TABLE` definition for `{tname}`:\n\n"
            f"```sql\n"
            f"CREATE TABLE {tname} (\n"
            f"{body_ddl}\n"
            f");\n"
            f"```\n\n"
            f"*(Uses standard SQL `GENERATED ALWAYS AS IDENTITY` — in SQLite use `INTEGER PRIMARY KEY AUTOINCREMENT`, or `BIGSERIAL PRIMARY KEY` in PostgreSQL.)*"
        )

    # JOIN query between two tables ("write a SQL query to join orders and customers tables on customer_id")
    if re.search(r"\bjoin\b", low):
        m_join = re.search(
            r"\bjoin\s+(?:tables?\s+)?`?([a-z_][a-z0-9_]*)`?\s+(?:and|with|to)\s+`?([a-z_][a-z0-9_]*)`?"
            r"(?:\s+tables?)?"
            r"(?:\s+on\s+`?([a-z_][a-z0-9_]*)`?)?",
            low,
        )
        t1 = m_join.group(1) if m_join else "orders"
        t2 = m_join.group(2) if m_join else "customers"
        join_col = (m_join.group(3) if (m_join and m_join.group(3)) else "id")
        a1 = t1[0]
        a2 = t2[0] if t2[0] != a1 else f"{t2[:2]}"
        jtype = "LEFT JOIN" if "left" in low else ("RIGHT JOIN" if "right" in low else ("FULL OUTER JOIN" if "full" in low else "INNER JOIN"))
        art = "an" if jtype.startswith("I") else "a"
        tip = (
            f"Replace `{a1}.*, {a2}.*` with explicit column names in production"
            + (f", and switch to `LEFT JOIN` if you want unmatched rows from `{t1}` kept." if jtype == "INNER JOIN" else ".")
        )
        return (
            f"Use {art} `{jtype}` to combine `{t1}` and `{t2}` on `{join_col}`:\n\n"
            f"```sql\n"
            f"SELECT {a1}.*, {a2}.*\n"
            f"FROM {t1} AS {a1}\n"
            f"{jtype} {t2} AS {a2}\n"
            f"    ON {a1}.{join_col} = {a2}.{join_col};\n"
            f"```\n\n"
            f"{tip}"
        )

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

    # Aggregate GROUP BY + HAVING query ("count orders per customer and show only customers with more than 5 orders")
    m_grp = re.search(
        r"\bcount\s+(?:the\s+)?`?([a-z_][a-z0-9_]*)`?\s+(?:per|by|for\s+each)\s+`?([a-z_][a-z0-9_]*)`?",
        low,
    )
    if m_grp:
        tbl_items = m_grp.group(1)
        grp_ent = m_grp.group(2)
        grp_col = grp_ent if grp_ent.endswith("_id") else f"{grp_ent.rstrip('s')}_id"
        alias_cnt = f"{tbl_items.rstrip('s')}_count"
        m_gt = re.search(r"\b(?:more\s+than|greater\s+than|over|above|>)\s*(\d+)\b", low)
        m_ge = re.search(r"\b(?:at\s+least|>=)\s*(\d+)\b", low)
        having_line = ""
        if m_gt:
            having_line = f"\nHAVING COUNT(*) > {m_gt.group(1)}"
        elif m_ge:
            having_line = f"\nHAVING COUNT(*) >= {m_ge.group(1)}"
        return (
            "Use `GROUP BY` with `COUNT(*)`" + (" and `HAVING`" if having_line else "") + f" on `{tbl_items}`:\n\n"
            f"```sql\n"
            f"SELECT {grp_col}, COUNT(*) AS {alias_cnt}\n"
            f"FROM {tbl_items}\n"
            f"GROUP BY {grp_col}{having_line}\n"
            f"ORDER BY {alias_cnt} DESC;\n"
            f"```"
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


def _handle_shell_commands(text: str) -> str | None:
    low = text.lower()
    is_ps = bool(re.search(r"\b(?:powershell|pwsh)\b", low))
    is_bash = bool(re.search(r"\b(?:bash|linux|ubuntu|macos|zsh|unix|shell\s+(?:script|command)|terminal\s+command)\b", low))
    if not (is_ps or is_bash):
        return None
    if re.search(r"\b(difference\s+between|compare|versus|\bvs\.?\b|what\s+is)\b", low):
        return None

    # Disk space / storage usage
    if re.search(r"\b(disk\s+space|disk\s+usage|free\s+space|storage\s+space|drive\s+space)\b", low):
        if is_ps:
            return (
                "Check free and used disk space across all drives in **PowerShell**:\n\n"
                "```powershell\n"
                "# Human-readable drive sizes in GB:\n"
                "Get-PSDrive -PSProvider FileSystem | Select-Object Name, "
                "@{Name='UsedGB';Expression={[math]::Round($_.Used/1GB,2)}}, "
                "@{Name='FreeGB';Expression={[math]::Round($_.Free/1GB,2)}}\n\n"
                "# Or quick volume summary (Windows 8+/Server 2012+):\n"
                "Get-Volume | Format-Table DriveLetter, FileSystemLabel, SizeRemaining, Size -AutoSize\n"
                "```"
            )
        return (
            "Check disk space in **Bash / Linux**:\n\n"
            "```bash\n"
            "# Free & used space per mounted filesystem (human-readable):\n"
            "df -h\n\n"
            "# Largest folders in the current directory:\n"
            "du -sh * | sort -hr | head -n 10\n"
            "```"
        )

    # tar.gz / tarball create or extract in Bash
    if re.search(r"\btar(?:\.gz|\.bz2|\.xz)?\b|\btgz\b", low):
        if re.search(r"\b(create|compress|make|pack|zip|archive)\b", low) and not re.search(r"\b(extract|untar|unpack|unzip|decompress|open)\b", low):
            return (
                "Create a compressed `.tar.gz` archive in **Bash**:\n\n"
                "```bash\n"
                "tar -czvf archive.tar.gz path/to/folder/\n"
                "```\n\n"
                "Flags: `-c` create, `-z` gzip compress, `-v` verbose, `-f` output filename."
            )
        return (
            "Extract a `.tar.gz` archive in **Bash**:\n\n"
            "```bash\n"
            "# Extract into the current directory:\n"
            "tar -xzvf archive.tar.gz\n\n"
            "# Extract into a specific folder:\n"
            "tar -xzvf archive.tar.gz -C /path/to/destination\n\n"
            "# Preview contents without extracting:\n"
            "tar -tzvf archive.tar.gz\n"
            "```\n\n"
            "Flags: `-x` extract, `-z` gzip, `-v` verbose, `-f` archive file."
        )

    # Check local IP address in PowerShell / Bash
    if re.search(r"\b(?:local\s+)?ip\s+address\b|\bmy\s+ip\b", low) and (is_ps or is_bash):
        if is_ps:
            return (
                "Check your local IPv4 address(es) in **PowerShell**:\n\n"
                "```powershell\n"
                "Get-NetIPAddress -AddressFamily IPv4 |\n"
                "    Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' } |\n"
                "    Select-Object InterfaceAlias, IPAddress, PrefixLength\n"
                "```\n\n"
                "*(Or quick classic command: `ipconfig`.)*"
            )
        return (
            "Check your local IP address in **Bash / Linux**:\n\n"
            "```bash\n"
            "hostname -I          # quick list of local IPs\n"
            "ip -4 addr show      # full interface details\n"
            "```"
        )

    # Find and replace text in a file with sed (check BEFORE generic `find` file search!)
    if re.search(r"\bsed\b", low) or (
        re.search(r"\bfind\s+and\s+replace\b|\breplace\s+text\b", low) and is_bash
    ):
        return (
            "Use `sed` in **Bash** to find and replace text in a file:\n\n"
            "```bash\n"
            "# Preview replacements without modifying the file:\n"
            "sed 's/old_text/new_text/g' file.txt\n\n"
            "# Edit the file in place (Linux / GNU sed):\n"
            "sed -i 's/old_text/new_text/g' file.txt\n\n"
            "# macOS (BSD sed requires an empty backup suffix):\n"
            "sed -i '' 's/old_text/new_text/g' file.txt\n"
            "```\n\n"
            "Add `i` after `g` (`s/old/new/gi`) for case-insensitive matching, or use `|` as the delimiter (`s|old/path|new/path|g`) when replacing paths."
        )

    # Set environment variable in PowerShell / Bash
    if re.search(r"\benvironment\s+variable\b|\benv\s+var\b", low) and re.search(r"\b(set|create|add|export|define)\b", low):
        if is_ps:
            return (
                "Set an environment variable in **PowerShell**:\n\n"
                "```powershell\n"
                '# Current PowerShell session only:\n'
                '$env:MY_API_KEY = "my_value"\n\n'
                '# Verify it:\n'
                'echo $env:MY_API_KEY\n\n'
                '# Persist permanently for your Windows user account (new terminals):\n'
                '[Environment]::SetEnvironmentVariable("MY_API_KEY", "my_value", "User")\n'
                "```"
            )
        return (
            "Set an environment variable in **Bash**:\n\n"
            "```bash\n"
            '# Current shell & child processes:\n'
            'export MY_API_KEY="my_value"\n\n'
            '# Persist across sessions (add to ~/.bashrc or ~/.zshrc):\n'
            'echo \'export MY_API_KEY="my_value"\' >> ~/.bashrc\n'
            "```"
        )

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
        wants_icase = bool(re.search(r"\b(case[- ]?insensitive\w*|ignore\s+case|ignoring\s+case)\b", low))
        if is_ps:
            note = " (`Select-String` is case-insensitive by default; add `-CaseSensitive` for exact case.)" if wants_icase else ""
            return (
                f"Use `Select-String` recursively in PowerShell:{note}\n\n"
                "```powershell\n"
                'Get-ChildItem -Recurse -File | Select-String -Pattern "your_search_term"\n'
                "```"
            )
        if wants_icase:
            return (
                "Add the `-i` flag to `grep` for **case-insensitive** search in Bash:\n\n"
                "```bash\n"
                '# Recursive, line numbers, case-insensitive:\n'
                'grep -rni "your_search_term" .\n\n'
                '# Single file:\n'
                'grep -in "your_search_term" file.txt\n'
                "```"
            )
        return (
            "Use `grep -rn` in Bash (add `-i` for case-insensitive matching):\n\n"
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


def _handle_javascript(text: str) -> str | None:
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


def _handle_git_howto(text: str) -> str | None:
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

    if re.search(r"\b(?:create|make|new|start)\b", low) and re.search(r"\bbranch\b", low):
        return (
            "Create and switch to a new Git branch in one command:\n\n"
            "```bash\n"
            "# Modern Git (2.23+, recommended):\n"
            "git switch -c feature/my-branch\n\n"
            "# Classic equivalent (works on every Git version):\n"
            "git checkout -b feature/my-branch\n"
            "```"
        )

    if re.search(r"\b(?:history|log|past\s+commits|commit\s+history|previous\s+commits)\b", low):
        return (
            "View Git commit history cleanly in a compact graph:\n\n"
            "```bash\n"
            "git log --oneline --graph --decorate -n 15\n"
            "```\n\n"
            "Drop `-n 15` to see the full history, or add `--stat` to inspect which files changed in each commit."
        )

    if re.search(r"\bsquash\b", low) and re.search(r"\bcommits?\b", low):
        m_n = re.search(r"\blast\s+(\d+)\b", low)
        n = int(m_n.group(1)) if m_n else 3
        return (
            f"Squash your last **{n}** local Git commits into one using interactive rebase:\n\n"
            f"```bash\n"
            f"git rebase -i HEAD~{n}\n"
            f"```\n\n"
            f"1. In the editor that opens, keep **`pick`** on the first (oldest) commit and change the remaining **{n - 1}** lines from `pick` to **`squash`** (or `s`).\n"
            f"2. Save and close, then edit the combined commit message and save.\n"
            f"3. *(Alternative without rebase: `git reset --soft HEAD~{n} && git commit -m \"Combined commit\"`.)*\n"
            f"- If those commits were already pushed to a personal feature branch, push with `git push --force-with-lease` (never rewrite shared `main`)."
        )

    if re.search(r"\bmerge\b", low) and re.search(r"\brebase\b", low) and re.search(
        r"\b(difference|compare|versus|\bvs\.?\b|when|avoid|should)\b", low
    ):
        return (
            "**`git merge` vs `git rebase`:**\n"
            "- **`git merge`:** Joins two branches by creating a **new merge commit** with two parents, preserving the exact chronological branch history and commit SHAs without rewriting existing commits.\n"
            "- **`git rebase`:** Replays your feature branch's commits one by one **on top of** the target branch tip (creating brand-new commit SHAs) to produce a clean, **linear commit history** without extra merge commits.\n\n"
            "**Golden Rule — when to avoid rebasing:**\n"
            "- **Never rebase commits that have already been pushed to a shared/public branch** (such as `main` or a branch teammates are basing work on), because rewriting published commit hashes forces divergent history and painful conflict resolution for everyone else. Use `git rebase` to clean up your **own local/private feature branch** before merging, and `git merge` to integrate shared branches."
        )

    if re.search(r"\bfetch\b", low) and re.search(r"\bpull\b", low) and re.search(
        r"\b(difference|compare|versus|\bvs\.?\b)\b", low
    ):
        return (
            "**`git fetch` vs `git pull`:**\n"
            "- **`git fetch`:** Downloads new commits, branches, and tags from the remote into your local remote-tracking refs (e.g. `origin/main`) **without modifying your current working tree or local branch** — 100% safe to inspect first (`git log HEAD..origin/main`).\n"
            "- **`git pull`:** Runs **`git fetch` followed immediately by `git merge`** (or `git rebase` if `git pull --rebase` is set) into your currently checked-out branch."
        )

    if re.search(r"\brebase\b", low) and re.search(r"\b(abort|cancel|stop|undo|stuck|quit|exit)\b", low):
        return (
            "Abort an in-progress Git rebase and restore your branch to its pre-rebase state:\n\n"
            "```bash\n"
            "git rebase --abort\n"
            "```\n\n"
            "- If you want to finish resolving conflicts instead, fix the files, run `git add <files>`, then `git rebase --continue` (or `git rebase --skip` to drop the conflicting commit)."
        )

    if re.search(r"\b(?:discard|revert|throw\s+away|wipe|clear|reset|undo)\b", low) and re.search(
        r"\b(?:uncommitted|working\s+(?:tree|directory)|local\s+changes|all\s+changes)\b", low
    ):
        return (
            "Discard uncommitted local changes in Git (**careful — this cannot be undone**):\n\n"
            "```bash\n"
            "# Discard edits to all tracked files:\n"
            "git restore .\n"
            "# (Or for a single file: git restore path/to/file.py)\n\n"
            "# Also remove untracked files/folders (preview first with -n!):\n"
            "git clean -fdn   # dry-run preview\n"
            "git clean -fd    # permanently delete untracked files\n"
            "```\n\n"
            "If you might want those edits later, use `git stash` instead of discarding them."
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
    "JSONDecodeError": (
        "`json.loads()` or `response.json()` received an empty string, HTML error page, or invalid JSON instead of valid JSON",
        "Inspect the raw text (`repr(raw[:200])`), check `response.status_code` / `if not raw.strip():` before parsing, and wrap parsing in `try ... except json.JSONDecodeError:`.",
    ),
    "UnicodeDecodeError": (
        "Python tried to decode bytes using an encoding (usually UTF-8 or the OS default) that doesn't match the file's actual byte encoding",
        "Open the file with the matching encoding (`encoding='utf-8-sig'`, `'cp1252'`, or `'latin-1'`), or pass `errors='replace'` when reading messy text.",
    ),
    "PermissionError": (
        "the operating system blocked reading or writing that file/folder (insufficient privileges, read-only attribute, or another process has the file locked on Windows)",
        "Close any app holding the file open, check folder permissions, or write to a user-writable directory.",
    ),
    "SyntaxError": (
        "Python could not parse the code before running it (missing `:`, unclosed bracket/quote, or invalid syntax)",
        "Look at the caret (`^`) and also check the **line right above** the reported line number for a missing closing `)`, `]`, `}`, or quote.",
    ),
    "RuntimeError": (
        "a runtime invariant failed (for example modifying a dict/set while iterating over it, or calling `asyncio.run()` inside an already running event loop)",
        "Iterate over `list(d.items())` when mutating a container, or read the exact message after `RuntimeError:` to see which invariant tripped.",
    ),
    "ConnectionError": (
        "the network client could not reach the target host or port (DNS failure, connection refused, or offline)",
        "Verify the hostname/port, confirm the target service is running, and wrap the call with a timeout and retry/error handling.",
    ),
    "TimeoutError": (
        "an operation or network request took longer than its allowed timeout",
        "Check whether the remote service is slow or hanging, increase the timeout if appropriate, and handle retries with backoff.",
    ),
    "AssertionError": (
        "an `assert` statement evaluated to `False`",
        "Print or inspect the actual vs expected values right before the failing `assert` to see where your data diverged from the assumption.",
    ),
}

_PY_ERR_RE = re.compile(
    r"\b(" + "|".join(_PY_ERRORS.keys()) + r")\b(?:\s*:\s*([^\n]{1,120}))?",
    re.I,
)


def _handle_python_error_explain(text: str) -> str | None:
    low = text.lower()
    has_traceback = "traceback (most recent call last)" in low or bool(re.search(r'File\s+"[^"]+",\s+line\s+\d+', text))
    if not has_traceback and not re.search(
        r"\b(what\s+(?:does|caused|causes)|mean|why\s+(?:am\s+i|do\s+i|did\s+i)\s+get|how\s+(?:do\s+i|to)\s+fix|explain|debug)\b",
        low,
    ):
        return None
    matches = list(_PY_ERR_RE.finditer(text))
    if not matches:
        return None
    m = matches[-1]
    raw_name = m.group(1)
    canon = next((k for k in _PY_ERRORS if k.lower() == raw_name.lower()), None)
    if not canon:
        return None
    detail_raw = (m.group(2) or "").strip()
    if detail_raw and detail_raw[0] in ("'", '"'):
        m_q = re.match(r"(['\"][^'\"]+['\"])", detail_raw)
        sym = m_q.group(1) if m_q else "'key'"
    else:
        sym = "'key'"
    meaning, fix_tip = _PY_ERRORS[canon]
    fix_tip = fix_tip.format(sym=sym)

    # Extract failing file, line, and function from multi-line tracebacks
    loc_line = ""
    frames = re.findall(r'File\s+"([^"]+)",\s+line\s+(\d+)(?:,\s+in\s+(\S+))?', text)
    if frames:
        fpath, lineno, func = frames[-1]
        fn_bit = f" in `{func}`" if func else ""
        loc_line = f"**Where it failed:** `{fpath}` line **{lineno}**{fn_bit}.\n\n"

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
    elif canon == "JSONDecodeError":
        empty_note = (
            ". Specifically, `line 1 column 1 (char 0)` almost always means the input string was **completely empty (`\"\"`)** "
            "or started with non-JSON text (such as an HTML error page like `<html>...`)"
            if re.search(r"line\s+1\s+column\s+1|char\s+0", text, re.I)
            else ""
        )
        meaning = meaning + empty_note
        extra = (
            "\n\n```python\n"
            "import json\n\n"
            "def safe_parse_json(raw: str, default=None):\n"
            "    if not raw or not raw.strip():\n"
            "        return default\n"
            "    try:\n"
            "        return json.loads(raw)\n"
            "    except json.JSONDecodeError as exc:\n"
            "        print(f'Invalid JSON at line {exc.lineno}, col {exc.colno}: {raw[:80]!r}')\n"
            "        return default\n"
            "```"
        )
    header = (
        f"`{canon}: {detail_raw}`"
        if (has_traceback and detail_raw)
        else (f"`{canon}: {sym}`" if detail_raw and detail_raw[0] in ("'", '"') else f"`{canon}`")
    )
    return f"{loc_line}{header} means {meaning}.\n\n**How to fix it:** {fix_tip}{extra}"


# ─────────────────────────────────────────────────────────────────────────────
# 7. Static Python Bug Diagnoser for bare/inline snippets
# ─────────────────────────────────────────────────────────────────────────────


def _handle_bare_python_bug(text: str) -> str | None:
    low = text.lower()
    if not re.search(
        r"\b(debug|fix|bug|wrong\s+with|why\s+(?:does|is|do)\b|late[- ]?binding|repair)\b",
        low,
    ):
        return None

    # Pattern 0: Late-binding closure inside a loop (`[lambda: i for i in range(3)]`)
    m_clos = re.search(
        r"lambda\s*:\s*([a-z_]\w*)\s+for\s+\1\s+in\s+range\(|\blate[- ]?binding\b.*\bclosure\b",
        text,
        re.I | re.S,
    )
    if m_clos:
        var_c = m_clos.group(1) if (m_clos.lastindex and m_clos.group(1)) else "i"
        return (
            f"**Bug (Late-Binding Closure):** In Python, closures (`lambda` / nested `def`) capture loop variables **by reference (late binding)**, not by value at the moment the function is created. "
            f"By the time the functions are called after the loop finishes, `{var_c}` holds its final iteration value (e.g. `2` for `range(3)`), so every function returns `2`.\n\n"
            f"**Fix — bind the current loop value eagerly as a default argument (`{var_c}={var_c}`):**\n\n"
            f"```python\n"
            f"funcs = [lambda {var_c}={var_c}: {var_c} for {var_c} in range(3)]\n"
            f"assert [f() for f in funcs] == [0, 1, 2]\n"
            f"```\n\n"
            f"*(Default arguments are evaluated once when each `lambda` is defined; `functools.partial` works similarly.)*"
        )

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

    # Pattern D: SQL Injection via f-string / `.format` / `+` concatenation inside `.execute(...)`
    if re.search(r"\.execute\s*\(\s*(?:f['\"]|['\"].*?(?:SELECT|INSERT|UPDATE|DELETE).*?(?:\+|\.format\s*\(|%\s*\())", text, re.I | re.S):
        return (
            "**Security Bug (SQL Injection):** Interpolating user variables directly into a SQL string "
            "(via an `f\"...\"` string, `+`, or `.format()`) allows attacker-controlled input like `' OR '1'='1` to alter the SQL query structure.\n\n"
            "**Fix — always pass values via parameterized query placeholders** so the database driver binds them safely as data:\n\n"
            "```python\n"
            "# sqlite3 (`?` placeholder):\n"
            'cursor.execute("SELECT * FROM users WHERE email = ?", (email,))\n\n'
            "# PostgreSQL psycopg / MySQL (`%s` placeholder):\n"
            'cursor.execute("SELECT * FROM users WHERE email = %s", (email,))\n'
            "```"
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# 8. Dynamic pytest unit-test generator ("write a pytest unit test for add(a, b)")
# ─────────────────────────────────────────────────────────────────────────────


def _handle_pytest_generation(text: str) -> str | None:
    low = text.lower()
    # Only trigger on direct requests to write/generate a pytest/unit test for a function,
    # never on multi-step architecture/build prompts that say 'run ruff and pytest on your changes'.
    if len(text) > 220 or re.search(r"\b(?:run|execute)\s+(?:ruff\s+and\s+)?pytest\b", low):
        return None
    if not re.search(
        r"\b(?:write|create|generate|give\s+me|show\s+me|make)\s+(?:me\s+)?"
        r"(?:a\s+|an\s+|some\s+|clean\s+)?(?:pytest(?:\s+(?:unit\s+)?tests?)?|unit\s+tests?|test\s+cases?)\b",
        low,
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


def _handle_python_concept_comparison(text: str) -> str | None:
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


def _handle_dockerfile(text: str) -> str | None:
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


def _handle_regex_request(text: str) -> str | None:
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


def _handle_python_http_io(text: str) -> str | None:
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


def _handle_os_dev_howto(text: str) -> str | None:
    low = text.lower()
    # Check Python version in terminal
    if re.search(r"\bpython\s+version\b", low) and re.search(r"\b(check|find|see|show|terminal|command|what)\b", low):
        return (
            "Check your installed Python version in the terminal:\n\n"
            "```bash\n"
            "python --version          # Windows / active venv\n"
            "python3 --version         # macOS / Linux\n"
            "py --list                 # Windows: list all installed Python versions\n"
            "```\n\n"
            "Inside Python code, you can also check `import sys; print(sys.version)`."
        )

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


def _handle_python_idioms(text: str) -> str | None:
    """Everyday Python how-to idioms & pip commands (concise, idiomatic, exact)."""
    low = text.lower()
    # requirements.txt install
    if "requirements.txt" in low and re.search(r"\b(install|pip|packages?|dependencies)\b", low):
        return (
            "Install all packages listed in `requirements.txt` with `pip`:\n\n"
            "```bash\n"
            "python -m pip install -r requirements.txt\n"
            "```\n\n"
            "Using `python -m pip` ensures packages install into the **exact** Python virtual environment you are currently running. "
            "To save your current environment's packages into a file, run `python -m pip freeze > requirements.txt`."
        )

    if not re.search(r"\bpython\b", low):
        return None

    # Sort a list of dicts by a key
    if re.search(r"\bsort\b", low) and re.search(r"\blist\s+of\s+dict(?:s|ionaries)\b", low):
        return (
            "Use `sorted()` (returns a new list) or `.sort()` (in-place) with a `key=` function:\n\n"
            "```python\n"
            "users = [\n"
            '    {"name": "Cara", "age": 31},\n'
            '    {"name": "Ben", "age": 24},\n'
            '    {"name": "Alex", "age": 29},\n'
            "]\n\n"
            '# Return a new sorted list:\n'
            'by_age = sorted(users, key=lambda d: d["age"])\n\n'
            '# Descending order (or use d.get("age", 0) if the key might be missing):\n'
            'by_age_desc = sorted(users, key=lambda d: d.get("age", 0), reverse=True)\n\n'
            "# Sort in place:\n"
            'users.sort(key=lambda d: d["age"])\n'
            "```"
        )

    # Merge two dictionaries (shallow idioms only — deep/nested merge goes to verified recursive Python kernel)
    if (
        re.search(r"\b(merge|combine|join)\b", low)
        and re.search(r"\b(?:two\s+)?dict(?:s|ionaries)\b", low)
        and not re.search(r"\b(deep|nested|recursiv\w*)\b", low)
    ):
        return (
            "In **Python 3.9+**, use the dictionary union operator `|` (right-hand keys overwrite matching keys):\n\n"
            "```python\n"
            'a = {"x": 1, "y": 2}\n'
            'b = {"y": 20, "z": 3}\n\n'
            "# New merged dict (Python 3.9+):\n"
            "merged = a | b           # {'x': 1, 'y': 20, 'z': 3}\n\n"
            "# Compatible with older Python 3.5+:\n"
            "merged = {**a, **b}\n\n"
            "# Mutate `a` in place:\n"
            "a |= b                   # or: a.update(b)\n"
            "```"
        )

    # Read a file line by line in Python
    if re.search(r"\bread\b", low) and re.search(r"\bfile\b", low) and re.search(r"\bline\s+by\s+line\b|\blines?\b", low):
        return (
            "Use a `with open(...)` context manager and iterate directly over the file object (streams one line at a time in `O(1)` memory):\n\n"
            "```python\n"
            'with open("example.txt", "r", encoding="utf-8") as f:\n'
            "    for line in f:\n"
            '        clean_line = line.rstrip("\\n")\n'
            "        print(clean_line)\n"
            "```\n\n"
            "If you need all lines in a list for a small file, you can also use `Path('example.txt').read_text(encoding='utf-8').splitlines()`."
        )

    # Parse a JSON string in Python
    if re.search(r"\bjson\b", low) and re.search(r"\b(parse|load|decode|convert|read)\b", low) and not re.search(r"\b(requests|httpx|url|fetch)\b", low):
        return (
            "Use Python's built-in `json` module — `json.loads()` for strings (`s` = string) and `json.load()` for files:\n\n"
            "```python\n"
            "import json\n\n"
            'raw = \'{"name": "Belfast", "temp_c": 12}\'\n'
            "data = json.loads(raw)        # -> dict: {'name': 'Belfast', 'temp_c': 12}\n"
            'print(data["name"])\n\n'
            "# Reading from a JSON file:\n"
            'with open("data.json", encoding="utf-8") as f:\n'
            "    file_data = json.load(f)\n\n"
            "# Converting a dict back to a JSON string:\n"
            "text_out = json.dumps(data, indent=2)\n"
            "```"
        )
    return None


def _handle_web_dev_concepts(text: str) -> str | None:
    """Concise, accurate explanations for core web/HTTP, concurrency, and database developer concepts."""
    low = text.lower()
    # HTTP status codes (supports both single `HTTP 404` and multi-code `difference between HTTP 401, 403, 404, 429, 500, and 502`)
    if re.search(r"\b(?:http|status\s+codes?|error\s+codes?)\b", low):
        http_codes: Dict[int, Tuple[str, str]] = {
            200: ("OK", "The request succeeded and the response contains the requested payload."),
            201: ("Created", "The request succeeded and a new resource was created on the server (typical for `POST`)."),
            202: ("Accepted", "The request has been accepted for asynchronous background processing, not yet completed."),
            204: ("No Content", "The request succeeded, with no response body to return (common for `DELETE` or updates)."),
            301: ("Moved Permanently", "The resource has permanently moved to the new URL in the `Location` header."),
            302: ("Found (Temporary Redirect)", "The resource is temporarily located at a different URL."),
            304: ("Not Modified", "The client's cached copy is still fresh — no body needs to be re-sent."),
            307: ("Temporary Redirect", "Temporary redirect that preserves the original HTTP method (e.g. `POST` stays `POST`)."),
            308: ("Permanent Redirect", "Permanent redirect that preserves the original HTTP method."),
            400: ("Bad Request", "The server could not understand or validate the request (malformed JSON, missing/invalid parameters)."),
            401: ("Unauthorized", "Authentication is required or failed (missing, expired, or invalid API key / token / login — *who are you?*)."),
            403: ("Forbidden", "Authenticated identity is known, but lacks permission/authorization to access this resource (*you're not allowed here*)."),
            404: ("Not Found", "The server is reachable, but no page or resource exists at the requested URL path."),
            405: ("Method Not Allowed", "The URL exists, but does not support the HTTP method you used (e.g. `POST` on a `GET`-only route)."),
            408: ("Request Timeout", "The server timed out waiting for the client to finish sending the request."),
            409: ("Conflict", "The request conflicts with current server state (e.g. duplicate unique key or optimistic-lock collision)."),
            410: ("Gone", "The resource existed previously and has been intentionally, permanently removed."),
            413: ("Payload Too Large", "The request body exceeds the server's maximum upload size limit."),
            415: ("Unsupported Media Type", "The request `Content-Type` (e.g. XML instead of `application/json`) is not supported."),
            418: ("I'm a teapot", "An April Fools' RFC 2324 Easter-egg status code indicating the server refuses to brew coffee in a teapot."),
            422: ("Unprocessable Entity", "The syntax (e.g. JSON) is valid, but semantic field validation failed (common in FastAPI / REST APIs)."),
            429: ("Too Many Requests", "Rate limit exceeded — back off and respect the `Retry-After` header before retrying."),
            500: ("Internal Server Error", "An unhandled exception occurred inside the server's own code — inspect server logs/tracebacks."),
            502: ("Bad Gateway", "A reverse proxy or gateway (e.g. Nginx/Cloudflare) received an invalid/dropped response from an upstream backend."),
            503: ("Service Unavailable", "The server is temporarily overloaded or down for maintenance — safe to retry with exponential backoff."),
            504: ("Gateway Timeout", "A reverse proxy/gateway timed out waiting for an upstream service to respond."),
        }
        matched_codes = [
            int(c)
            for c in dict.fromkeys(re.findall(r"\b([1-5]\d{2})\b", low))
            if int(c) in http_codes
        ]
        if len(matched_codes) == 1:
            code = matched_codes[0]
            name, desc = http_codes[code]
            cat = {1: "1xx Informational", 2: "2xx Success", 3: "3xx Redirection", 4: "4xx Client Error", 5: "5xx Server Error"}[code // 100]
            return f"**HTTP {code} {name}** (*{cat}*): {desc}"
        if len(matched_codes) >= 2:
            cat_map = {1: "1xx Informational", 2: "2xx Success", 3: "3xx Redirection", 4: "4xx Client Error", 5: "5xx Server Error"}
            bullets = [
                f"- **HTTP {c} {http_codes[c][0]}** (*{cat_map[c // 100]}*): {http_codes[c][1]}"
                for c in matched_codes
            ]
            return "**HTTP Status Code Breakdown:**\n" + "\n".join(bullets)

    # Python Concurrency: asyncio vs threading vs multiprocessing (& GIL)
    if sum(1 for k in ("asyncio", "threading", "multiprocessing", "gil") if re.search(rf"\b{k}\b", low)) >= 2:
        return (
            "In **Python** (under CPython's **Global Interpreter Lock / GIL**), choose concurrency by bottleneck:\n"
            "- **`asyncio` (`async` / `await`):** Single-threaded cooperative event loop. Best for **high-concurrency network/socket/HTTP I/O** (hundreds or thousands of concurrent connections with minimal memory overhead and no thread-lock races, provided you use non-blocking async libraries like `httpx`/`aiohttp`).\n"
            "- **`threading` (`ThreadPoolExecutor`):** Preemptive OS threads sharing memory inside one process. Because of the **GIL**, threads cannot run pure-Python bytecode on multiple cores simultaneously — use `threading` for **blocking I/O** (file I/O, `requests`, legacy DB drivers) or C/CUDA libraries (`numpy`, `torch`) that release the GIL.\n"
            "- **`multiprocessing` (`ProcessPoolExecutor`):** Spawns separate OS processes, each with its **own Python interpreter and GIL**. Best for **CPU-bound pure-Python compute** (parsing, number crunching, image/AST processing) across all CPU cores, trading off higher memory and IPC serialization overhead."
        )

    # Database B-tree indexing & read/write trade-off
    if re.search(r"\bb-?tree\b|\bdatabase\s+index(?:es|ing)?\b|\bsql\s+index\b", low) and re.search(
        r"\b(index|where|query|queries|speed|fast|write|trade[- ]?off|why|how)\b", low
    ):
        return (
            "**Why a B-tree Database Index Speeds Up `WHERE` / `ORDER BY` Queries:**\n"
            "- Without an index, the database performs a **full table scan (`O(N)`)**, reading every row on disk to check the `WHERE` predicate.\n"
            "- A **B-tree (or B+ tree) index** stores column keys in a self-balancing, high-fanout sorted tree so exact lookups, prefix matches, `JOIN`s, `ORDER BY`, and range queries (`BETWEEN`, `>`, `<`) jump directly to matching leaf pages in **`O(log N)`** disk/page reads (typically 3–4 tree levels even for tens of millions of rows).\n\n"
            "**The Write & Storage Trade-Off:**\n"
            "- **Slower writes (`INSERT` / `UPDATE` / `DELETE`):** Every write that touches indexed columns must also update all associated B-trees (and occasionally split/rebalance pages), increasing write amplification and lock contention.\n"
            "- **Extra disk & buffer-pool RAM:** Each index consumes additional storage and cache memory — index columns selectively based on real query `EXPLAIN` plans rather than indexing every column."
        )

    # ACID database transaction properties
    if re.search(r"\bacid\b", low) and re.search(r"\b(database|sql|transaction|properties|mean|what|explain)\b", low):
        return (
            "**ACID** defines the four guarantees of reliable database transactions:\n"
            "- **Atomicity (*all-or-nothing*):** Every statement in the transaction succeeds together, or the entire transaction rolls back on failure leaving zero partial writes.\n"
            "- **Consistency:** Each committed transaction moves the database from one valid state to another, preserving all constraints, foreign keys, and invariants.\n"
            "- **Isolation:** Concurrent transactions execute without corrupting or leaking intermediate uncommitted state to one another (controlled via isolation levels like `READ COMMITTED`, `REPEATABLE READ`, `SERIALIZABLE`).\n"
            "- **Durability:** Once a transaction commits, its changes survive power loss or crashes (typically persisted via a **Write-Ahead Log / WAL** before acknowledging commit)."
        )

    # N+1 query problem
    if re.search(r"\bn\s*\+\s*1\b", low) and re.search(r"\b(query|queries|orm|sql|database|problem)\b", low):
        return (
            "The **N+1 query problem** occurs when application/ORM code runs **1 query** to fetch `N` parent records (e.g. `SELECT * FROM authors LIMIT 50`) and then accidentally executes **`N` separate follow-up queries** inside a loop to fetch each parent's related child rows (`SELECT * FROM books WHERE author_id = ?` × 50 = **51 round-trips** instead of 1–2).\n\n"
            "**How to fix it:** Eager-load related data in a single `JOIN` query or a batched `WHERE author_id IN (...)` second query (e.g. SQLAlchemy `selectinload()` / `joinedload()`, Django `select_related()` / `prefetch_related()`)."
        )

    # Docker image vs container
    if "docker" in low and "image" in low and "container" in low and re.search(r"\b(difference|compare|versus|\bvs\.?\b)\b", low):
        return (
            "In **Docker**, an **image** is the blueprint and a **container** is the running instance:\n"
            "- **Docker Image:** An **immutable, read-only template** built from a `Dockerfile` (layered filesystem + app code + dependencies + default command). You store and share images in registries like Docker Hub, and one image can spawn many containers.\n"
            "- **Docker Container:** A **live, runnable instance** of an image with its own isolated processes, network interface, and thin writable layer on top of the image's read-only layers. You can start, stop, inspect, or delete a container (`docker run`, `docker stop`, `docker rm`) without altering the underlying image."
        )

    # CORS
    if re.search(r"\bcors\b", low) and re.search(r"\b(what\s+(?:is|does)|mean|explain|define)\b", low):
        return (
            "**CORS (Cross-Origin Resource Sharing)** is a browser security mechanism that controls whether a web page loaded from one **origin** "
            "(`scheme + host + port`, e.g. `https://app.example.com`) is allowed to make JavaScript requests (`fetch` / `XHR`) to a **different origin** "
            "(e.g. `https://api.other.com`).\n\n"
            "- By default, browsers enforce the **Same-Origin Policy** and block cross-origin responses unless the target server opts in via HTTP headers such as `Access-Control-Allow-Origin` and `Access-Control-Allow-Methods`.\n"
            "- For non-simple requests (e.g. JSON `POST`/`PUT` or custom `Authorization` headers), the browser automatically sends an `OPTIONS` **preflight** request first to ask the server for permission.\n"
            "- **Key point:** CORS is enforced by the **browser**, not by `curl` or server-to-server scripts — fixing a CORS error means configuring the response headers on the API server."
        )

    # HTTP GET vs POST
    if re.search(r"\bget\b", low) and re.search(r"\bpost\b", low) and re.search(r"\b(difference|compare|versus|\bvs\.?\b)\b", low) and (
        "http" in low or "api" in low or "web" in low or "rest" in low or "request" in low or "method" in low
    ):
        return (
            "In **HTTP**, `GET` and `POST` differ in purpose, payload location, safety, and caching:\n"
            "- **Purpose:** `GET` **retrieves** a resource without changing server state; `POST` **submits data** to create a resource or trigger a server-side action.\n"
            "- **Where data goes:** `GET` sends parameters in the **URL query string** (`?q=belfast&page=2`, length-limited and visible in logs/history); `POST` sends data in the **request body** (supports large JSON, forms, and file uploads).\n"
            "- **Safety & idempotency:** `GET` is **safe** and **idempotent** (repeating it has no side effects and responses can be cached/bookmarked); `POST` is **neither** (repeating a `POST` can create duplicate orders/records and is not cached by default)."
        )

    # Race condition (plain-English engineering explanation)
    if "race condition" in low and re.search(r"\b(what\s+is|explain|mean|define|simple)\b", low):
        return (
            "A **race condition** happens when two threads or processes read and update **shared data at the same time**, "
            "and the final outcome depends on whichever one happens to finish first.\n\n"
            "- **Concrete example:** Suppose a bank account has **£100**, and two concurrent requests both read `balance = 100` before either writes back: Request A subtracts £40 (`writes £60`) and Request B subtracts £30 (`writes £70`) — leaving **£70 instead of £30** because one update overwrote the other.\n"
            "- **How to prevent it:** Protect critical sections with a **mutex / lock** (`threading.Lock()` in Python), **atomic operations**, or **database transactions / row locks** (`SELECT ... FOR UPDATE`)."
        )

    # Engineering stack comparisons (PostgreSQL vs SQLite, REST vs GraphQL, TCP vs UDP, SQL vs NoSQL, process vs thread)
    if re.search(r"\b(compare|difference|versus|\bvs\.?\b)\b", low):
        if ("postgres" in low or "postgresql" in low) and "sqlite" in low:
            return (
                "**PostgreSQL vs SQLite** — choosing for a web app:\n\n"
                "| Dimension | **SQLite** | **PostgreSQL** |\n"
                "| --- | --- | --- |\n"
                "| **Architecture** | Embedded in-process library storing one `.db` file (zero server setup) | Client–server RDBMS running as a dedicated service |\n"
                "| **Concurrency** | Very fast concurrent reads (`WAL` mode), **single writer at a time** | Full **MVCC multi-writer concurrency** with row-level locking |\n"
                "| **Deployment & Ops** | Zero config, trivial file backups, ideal for single-node/local apps | Needs daemon/container, connection pooling, roles & backups |\n"
                "| **Advanced Features** | JSON, FTS5 full-text search, strict tables | `JSONB` indexing, `pgvector`, PostGIS, replication, fine-grained RBAC |\n\n"
                "**Rule of thumb:** For a **local, desktop, single-user, or single-VPS read-heavy web app**, start with **SQLite** (`WAL` mode). Move to **PostgreSQL** when you need high multi-user write concurrency, multiple app servers, or network replication."
            )
        if "rest" in low and "graphql" in low:
            return (
                "**REST vs GraphQL:**\n"
                "- **REST** exposes resource URLs (`/users/42`, `/users/42/orders`) using standard HTTP verbs and HTTP caching — simple, predictable, and easy to cache at CDNs.\n"
                "- **GraphQL** exposes a single typed endpoint where the client specifies the exact fields it needs in one query — eliminating over-fetching/under-fetching across complex UI views, at the cost of custom caching and query-complexity guards."
            )
        if re.search(r"\btcp\b", low) and re.search(r"\budp\b", low):
            return (
                "**TCP vs UDP:**\n"
                "- **TCP (Transmission Control Protocol):** Connection-oriented (`3-way handshake`), guarantees **ordered, lossless delivery** via acknowledgements, retransmissions, and congestion control (used for HTTP/HTTPS, SSH, SQL).\n"
                "- **UDP (User Datagram Protocol):** Connectionless fire-and-forget packets with **minimal latency and overhead**, no automatic retransmission or ordering (used for live voice/video/WebRTC, gaming, DNS, QUIC)."
            )
        if re.search(r"\bsql\b", low) and re.search(r"\bnosql\b", low):
            return (
                "**SQL (Relational) vs NoSQL Databases:**\n"
                "- **SQL (`PostgreSQL`, `SQLite`, `MySQL`):** Enforces structured schemas, relational `JOIN`s, expressive ad-hoc SQL queries, and strict multi-row **ACID transactions** — ideal when data relationships, financial/ledger integrity, and flexible querying matter.\n"
                "- **NoSQL (`MongoDB` document, `Redis` key-value, `Cassandra`/`DynamoDB` wide-column):** Optimizes for flexible/nested schemas, ultra-low-latency key/document access patterns, and horizontal sharding across nodes — trading away ad-hoc relational `JOIN`s."
            )
        if re.search(r"\bprocess(?:es)?\b", low) and re.search(r"\bthreads?\b", low):
            return (
                "**Process vs Thread:**\n"
                "- **Process:** Independent OS execution unit with its **own isolated memory space** (crash isolation, heavier context switch, communicates via IPC/pipes/sockets; bypasses Python's GIL via `multiprocessing`).\n"
                "- **Thread:** Lightweight execution unit running **inside a process and sharing its memory** (fast communication and low overhead, but requires locks/mutexes to avoid race conditions)."
            )
    return None


def _handle_local_repo_awareness(text: str) -> str | None:
    """Read-only natural-language inspection of the active local Git repo and codebase (`orders=0`)."""
    raw = text.strip()
    low = raw.lower()
    if not (REPO_ROOT / ".git").exists():
        return None

    # 1. Recent git commit log ("show me the last 5 git commits")
    m_log = re.search(r"\b(?:show|list|view|get|what\s+are)\b[^.?!]{0,30}\blast\s+(\d{1,2})\s+(?:git\s+)?commits?\b", low)
    if m_log and "squash" not in low and "undo" not in low and "how do i" not in low:
        n = max(1, min(int(m_log.group(1)), 25))
        try:
            proc = subprocess.run(
                ["git", "log", f"-n{n}", "--date=short", "--format=%h | %ad | %s"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=6.0,
                check=False,
            )
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
            if lines:
                bullets = "\n".join(f"- `{ln}`" for ln in lines)
                return f"**Last {len(lines)} Git commits in `{REPO_ROOT.name}`:**\n\n{bullets}"
        except Exception:
            pass

    # 2. Modified / changed files in git ("which files have I modified in git?")
    if re.search(
        r"\b(?:which|what)\s+files?\s+(?:have\s+i|are|were)\s+(?:modified|changed|edited|touched|untracked)\b.*\bgit\b"
        r"|\bgit\s+modified\s+files?\b",
        low,
    ):
        try:
            proc = subprocess.run(
                ["git", "status", "--short"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=6.0,
                check=False,
            )
            rows = [ln.rstrip() for ln in proc.stdout.splitlines() if ln.strip()]
            if not rows:
                return f"Working tree in `{REPO_ROOT.name}` is clean — no modified or untracked files."
            bullets = "\n".join(f"- `{r}`" for r in rows[:30])
            extra = f"\n- *(and {len(rows) - 30} more)*" if len(rows) > 30 else ""
            return f"**Git working-tree changes in `{REPO_ROOT.name}` ({len(rows)} file{'s' if len(rows) != 1 else ''}):**\n\n{bullets}{extra}"
        except Exception:
            pass

    # 3. Symbol definition lookup ("find where try_dynamic_lexicon_or_encyclopedia is defined in this repo")
    m_sym = re.search(
        r"\b(?:find|locate|show)\s+where\s+`?([A-Za-z_][A-Za-z0-9_]{2,60})`?\s+is\s+(?:defined|implemented|declared)\b"
        r"|\bwhere\s+is\s+`?([A-Za-z_][A-Za-z0-9_]{2,60})`?\s+defined\b",
        raw,
        re.I,
    )
    if m_sym:
        sym = m_sym.group(1) or m_sym.group(2)
        def_pat = re.compile(rf"^\s*(?:async\s+def|def|class)\s+{re.escape(sym)}\b")
        hits: List[str] = []
        skip_dirs = {".git", ".venv", "__pycache__", "node_modules", ".pytest_cache", ".ruff_cache", "dist", "build"}
        for pyf in REPO_ROOT.rglob("*.py"):
            if any(part in skip_dirs for part in pyf.parts):
                continue
            try:
                content = pyf.read_text(encoding="utf-8", errors="ignore")
                if sym not in content:
                    continue
                for lineno, ln in enumerate(content.splitlines(), 1):
                    if def_pat.match(ln):
                        rel = pyf.relative_to(REPO_ROOT).as_posix()
                        hits.append(f"- **`{rel}`** line **{lineno}**: `{ln.strip()[:120]}`")
                        if len(hits) >= 12:
                            break
            except Exception:
                continue
            if len(hits) >= 12:
                break
        if hits:
            return f"Found definition(s) of **`{sym}`** in `{REPO_ROOT.name}`:\n\n" + "\n".join(hits)
        return f"No `def` or `class` named `{sym}` was found in `{REPO_ROOT.name}`."

    # 4. File count in repo or subdirectory ("how many Python files are in aureon/intelligence?")
    m_cnt = re.search(
        r"\bhow\s+many\s+(python|\.py|markdown|\.md|json|test)\s+files?\s+(?:are\s+)?(?:in|under)\s+(?:this\s+repo|the\s+repo|`?([A-Za-z0-9_./\\\-]+)`?)\s*\??$",
        raw,
        re.I,
    )
    if m_cnt:
        kind = m_cnt.group(1).lower()
        sub_raw = (m_cnt.group(2) or "").strip(" `'\"")
        ext_map = {"python": "*.py", ".py": "*.py", "markdown": "*.md", ".md": "*.md", "json": "*.json", "test": "test_*.py"}
        glob_pat = ext_map.get(kind, "*.py")
        base_dir = (REPO_ROOT / sub_raw).resolve() if sub_raw else REPO_ROOT.resolve()
        # Keep strictly inside workspace root
        try:
            base_dir.relative_to(REPO_ROOT.resolve())
        except ValueError:
            return None
        if not base_dir.is_dir():
            return f"Directory `{sub_raw}` does not exist inside `{REPO_ROOT.name}`."
        skip_dirs = {".git", ".venv", "__pycache__", "node_modules", ".pytest_cache", ".ruff_cache", "dist", "build"}
        matched = [p for p in base_dir.rglob(glob_pat) if not any(part in skip_dirs for part in p.parts)]
        rel_lbl = base_dir.relative_to(REPO_ROOT.resolve()).as_posix() or REPO_ROOT.name
        sample_names = ", ".join(f"`{p.name}`" for p in sorted(matched)[:6])
        more = f", ... (+{len(matched) - 6} more)" if len(matched) > 6 else ""
        return (
            f"There are **{len(matched):,}** matching `{glob_pat}` files in **`{rel_lbl}`**"
            + (f" (e.g. {sample_names}{more})." if matched else ".")
        )
    return None


def _handle_dev_utilities(text: str) -> str | None:
    """Deterministic everyday developer Swiss-army utilities (regex, CSV/JSON/MD, CIDR, query params, colors, URL, JWT, bases, base64, UUID, hashes, epoch, JSON, cron, curl, PyPI)."""
    raw = text.strip()
    low = raw.lower()
    # Never hijack requests asking to write/implement Python (or JS/TS) code, functions, or classes!
    if re.search(
        r"\b(?:write|implement|create|build|code|define|author)\b[^.?!]{0,45}\b(?:python\s+)?(?:function|class|method|script|decorator)\b"
        r"|\bpython\s+(?:function|class|script|method)\b|\bdef\s+[a-z_]\w*\s*\(",
        low,
    ):
        return None

    # 0. Interactive Regex Tester & Token-by-Token Explainer
    m_rtest = re.match(
        r"^\s*(?:please\s+)?test\s+(?:this\s+)?regex\s+`?([^\s`]+)`?\s+(?:against|on|with)\s+(.+?)\s*$",
        raw,
        re.I,
    )
    if m_rtest:
        pat_s = m_rtest.group(1).strip("'\"")
        samples = [s.strip().strip("'\"") for s in re.split(r"\s*,\s*|\n+", m_rtest.group(2)) if s.strip()]
        try:
            rx = re.compile(pat_s)
        except re.error as exc:
            return f"**Invalid regex** `{pat_s}`: `{exc}`."
        rows_md = ["| Input | Result | Match / Groups |", "| --- | --- | --- |"]
        for s in samples[:20]:
            m_hit = rx.search(s)
            if m_hit:
                grp = f"`{m_hit.group(0)}`" + (f" · groups={m_hit.groups()}" if m_hit.groups() else "")
                rows_md.append(f"| `{s}` | **MATCH** | {grp} |")
            else:
                rows_md.append(f"| `{s}` | NO MATCH | — |")
        return f"Regex test results for `{pat_s}`:\n\n" + "\n".join(rows_md)

    m_rexp = re.match(
        r"^\s*(?:please\s+)?explain\s+(?:this\s+)?regex\s*[:\-–—]?\s*`?(\S+)`?\s*$",
        raw,
        re.I,
    )
    if m_rexp:
        pat_s = m_rexp.group(1).strip("'\"")
        try:
            re.compile(pat_s)
            valid_note = "Valid Python/PCRE regular expression."
        except re.error as exc:
            return f"**Invalid regex** `{pat_s}`: `{exc}`."
        tokens_exp: List[str] = []
        i = 0
        n_p = len(pat_s)
        while i < n_p:
            ch = pat_s[i]
            if ch == "^":
                tokens_exp.append("- `^` — start of string (or line)")
                i += 1
            elif ch == "$":
                tokens_exp.append("- `$` — end of string (or line)")
                i += 1
            elif ch == "\\" and i + 1 < n_p:
                esc = pat_s[i : i + 2]
                esc_map = {
                    r"\d": "any digit (`0–9`)",
                    r"\D": "any non-digit",
                    r"\w": "any word character (`a–z`, `A–Z`, `0–9`, `_`)",
                    r"\W": "any non-word character",
                    r"\s": "any whitespace character",
                    r"\S": "any non-whitespace character",
                    r"\b": "word boundary",
                    r"\.": "literal dot `.`",
                }
                tokens_exp.append(f"- `{esc}` — {esc_map.get(esc, f'literal `{pat_s[i + 1]}`')}")
                i += 2
            elif ch == "[":
                end_b = pat_s.find("]", i + 1)
                if end_b != -1:
                    cls = pat_s[i : end_b + 1]
                    neg = "any character **not** in" if cls.startswith("[^") else "any character in"
                    tokens_exp.append(f"- `{cls}` — {neg} `{cls[2:-1] if cls.startswith('[^') else cls[1:-1]}`")
                    i = end_b + 1
                else:
                    i += 1
            elif ch == "{":
                end_c = pat_s.find("}", i + 1)
                if end_c != -1:
                    q = pat_s[i : end_c + 1]
                    inner = q[1:-1]
                    if "," in inner:
                        lo_q, hi_q = inner.split(",", 1)
                        q_desc = f"at least {lo_q} times" if not hi_q else f"between {lo_q} and {hi_q} times"
                    else:
                        q_desc = f"exactly {inner} times"
                    tokens_exp.append(f"- `{q}` — repeat previous token {q_desc}")
                    i = end_c + 1
                else:
                    i += 1
            elif ch in "+*?":
                q_map = {"+": "one or more times", "*": "zero or more times", "?": "optional (zero or one time)"}
                tokens_exp.append(f"- `{ch}` — repeat previous token {q_map[ch]}")
                i += 1
            elif ch == ".":
                tokens_exp.append("- `.` — any character (except newline)")
                i += 1
            elif ch == "|":
                tokens_exp.append("- `|` — logical OR (alternation)")
                i += 1
            elif ch in "()":
                tokens_exp.append(f"- `{ch}` — {'start' if ch == '(' else 'end'} capturing group")
                i += 1
            else:
                # Group consecutive literal characters
                j = i + 1
                while j < n_p and pat_s[j] not in r"^$\[]{}+*?.|()":
                    j += 1
                lit = pat_s[i:j]
                tokens_exp.append(f"- `{lit}` — literal `{lit}`")
                i = j
        return f"**Regex breakdown for `{pat_s}`** ({valid_note}):\n\n" + "\n".join(tokens_exp[:24])

    # 0b. CSV <-> Markdown Table, CSV -> JSON, JSON -> CSV
    m_c2m = re.match(
        r"^\s*(?:please\s+)?convert\s+(?:this\s+)?csv\s+to\s+(?:a\s+)?markdown\s+table\s*[:\-–—\n]\s*(.+)$",
        raw,
        re.I | re.S,
    )
    if m_c2m:
        rows = [r for r in csv.reader(io.StringIO(m_c2m.group(1).strip())) if any(c.strip() for c in r)]
        if len(rows) >= 2:
            hdr = [c.strip() for c in rows[0]]
            sep = ["---"] * len(hdr)
            lines_t = ["| " + " | ".join(hdr) + " |", "| " + " | ".join(sep) + " |"]
            for r in rows[1:]:
                padded = [c.strip() for c in r] + [""] * max(0, len(hdr) - len(r))
                lines_t.append("| " + " | ".join(padded[: len(hdr)]) + " |")
            return "Here is your Markdown table:\n\n" + "\n".join(lines_t)

    m_c2j = re.match(
        r"^\s*(?:please\s+)?convert\s+(?:this\s+)?csv\s+to\s+json\s*[:\-–—\n]\s*(.+)$",
        raw,
        re.I | re.S,
    )
    if m_c2j:
        reader = csv.DictReader(io.StringIO(m_c2j.group(1).strip()))
        records = []
        for row in reader:
            clean_r = {}
            for k, v in row.items():
                if k is None:
                    continue
                vs = (v or "").strip()
                if re.fullmatch(r"-?\d+", vs):
                    clean_r[k.strip()] = int(vs)
                elif re.fullmatch(r"-?\d+\.\d+", vs):
                    clean_r[k.strip()] = float(vs)
                elif vs.lower() in {"true", "false"}:
                    clean_r[k.strip()] = vs.lower() == "true"
                else:
                    clean_r[k.strip()] = vs
            records.append(clean_r)
        if records:
            return "Converted CSV to JSON:\n\n```json\n" + json.dumps(records, indent=2, ensure_ascii=False) + "\n```"

    m_j2c = re.match(
        r"^\s*(?:please\s+)?convert\s+(?:this\s+)?json\s+to\s+csv\s*[:\-–—\n]\s*(.+)$",
        raw,
        re.I | re.S,
    )
    if m_j2c:
        try:
            data = json.loads(m_j2c.group(1).strip())
            if isinstance(data, dict):
                data = [data]
            if isinstance(data, list) and data and isinstance(data[0], dict):
                fieldnames = list(dict.fromkeys(k for item in data if isinstance(item, dict) for k in item))
                buf = io.StringIO()
                writer = csv.DictWriter(buf, fieldnames=fieldnames, lineterminator="\n")
                writer.writeheader()
                for item in data:
                    if isinstance(item, dict):
                        writer.writerow(item)
                return "Converted JSON to CSV:\n\n```csv\n" + buf.getvalue().rstrip() + "\n```"
        except json.JSONDecodeError as exc:
            return f"**Invalid JSON** at line {exc.lineno}, column {exc.colno}: `{exc.msg}`."

    # 0b2. YAML <-> JSON & TOML -> JSON converters + Linux chmod + SemVer comparator
    m_y2j = re.match(r"^\s*(?:please\s+)?convert\s+(?:this\s+)?yaml\s+to\s+json\s*[:\-–—\n]\s*(.+)$", raw, re.I | re.S)
    if m_y2j:
        try:
            import yaml as _yaml

            parsed_y = _yaml.safe_load(m_y2j.group(1).strip().strip("`"))
            return "Converted YAML to JSON:\n\n```json\n" + json.dumps(parsed_y, indent=2, ensure_ascii=False) + "\n```"
        except Exception as exc:
            return f"**Invalid YAML:** `{exc}`."

    m_j2y = re.match(r"^\s*(?:please\s+)?convert\s+(?:this\s+)?json\s+to\s+yaml\s*[:\-–—\n]\s*(.+)$", raw, re.I | re.S)
    if m_j2y:
        try:
            import yaml as _yaml

            parsed_j = json.loads(m_j2y.group(1).strip().strip("`"))
            dumped_y = _yaml.safe_dump(parsed_j, sort_keys=False, allow_unicode=True).rstrip()
            return "Converted JSON to YAML:\n\n```yaml\n" + dumped_y + "\n```"
        except Exception as exc:
            return f"**Invalid JSON:** `{exc}`."

    m_t2j = re.match(r"^\s*(?:please\s+)?convert\s+(?:this\s+)?toml\s+to\s+json\s*[:\-–—\n]\s*(.+)$", raw, re.I | re.S)
    if m_t2j:
        try:
            import tomllib as _tomllib

            parsed_t = _tomllib.loads(m_t2j.group(1).strip().strip("`"))
            return "Converted TOML to JSON:\n\n```json\n" + json.dumps(parsed_t, indent=2, ensure_ascii=False) + "\n```"
        except Exception as exc:
            return f"**Invalid TOML:** `{exc}`."

    # Linux POSIX chmod octal <-> symbolic (`chmod 755`, `rwxr-x---`)
    m_chmod_oct = re.search(r"\bchmod\s+([0-7]{3,4})\b", low)
    if m_chmod_oct and re.search(r"\b(what|mean|explain|permission|linux|unix|symbolic)\b", low):
        oct_s = m_chmod_oct.group(1)
        digits = oct_s[-3:]
        roles = ("Owner (user)", "Group", "Others")
        sym_all = ""
        role_lines: List[str] = []
        for role_nm, ch_d in zip(roles, digits, strict=True):
            dv = int(ch_d)
            s_trip = ("r" if dv & 4 else "-") + ("w" if dv & 2 else "-") + ("x" if dv & 1 else "-")
            sym_all += s_trip
            acts = [lbl for bit, lbl in ((4, "read"), (2, "write"), (1, "execute")) if dv & bit] or ["none"]
            role_lines.append(f"- **{role_nm} (`{dv}` → `{s_trip}`):** {' + '.join(acts)}")
        return (
            f"**`chmod {oct_s}`** sets symbolic permissions **`{sym_all}`** (`-{sym_all}` for files, `d{sym_all}` for directories):\n"
            + "\n".join(role_lines)
        )

    m_chmod_sym = re.search(r"(?<![a-z0-9])([r\-][w\-][x\-][r\-][w\-][x\-][r\-][w\-][x\-])(?![a-z0-9\-])", low)
    if m_chmod_sym and any(c in m_chmod_sym.group(1) for c in "rwx"):
        sym_p = m_chmod_sym.group(1)
        oct_digits: List[str] = []
        role_lines_s: List[str] = []
        for role_nm, grp3 in zip(("Owner (user)", "Group", "Others"), (sym_p[0:3], sym_p[3:6], sym_p[6:9]), strict=True):
            dv = (4 if grp3[0] == "r" else 0) + (2 if grp3[1] == "w" else 0) + (1 if grp3[2] == "x" else 0)
            oct_digits.append(str(dv))
            role_lines_s.append(f"- **{role_nm} (`{grp3}` → `{dv}`)**")
        oct_full = "".join(oct_digits)
        return (
            f"Symbolic permission **`{sym_p}`** corresponds to octal **`{oct_full}`** (`0{oct_full}`, e.g. `chmod {oct_full} <path>`):\n"
            + "\n".join(role_lines_s)
        )

    # SemVer 2.0 version comparison ("which version is newer in semver: 1.10.0 or 1.9.4?")
    if re.search(r"\b(semver|semantic\s+version\w*|newer|higher|greater|later|older)\b", low):
        vers = re.findall(r"\bv?(\d+\.\d+\.\d+(?:-[0-9A-Za-z.\-]+)?)\b", raw)
        if len(vers) == 2:
            def _semver_key(v_str: str):
                core, _, pre = v_str.partition("-")
                maj, mi, pat = (int(x) for x in core.split("."))
                if not pre:
                    pre_key = (1, ())  # release > pre-release
                else:
                    pts = tuple((0, int(p)) if p.isdigit() else (1, p) for p in pre.split("."))
                    pre_key = (0, pts)
                return (maj, mi, pat, pre_key)

            v1, v2 = vers[0], vers[1]
            k1, k2 = _semver_key(v1), _semver_key(v2)
            if k1 == k2:
                return f"In **SemVer 2.0**, **`{v1}`** and **`{v2}`** have **identical precedence**."
            newer, older = (v1, v2) if k1 > k2 else (v2, v1)
            kn, ko = (k1, k2) if k1 > k2 else (k2, k1)
            reason_sv = (
                f"major `{kn[0]} > {ko[0]}`"
                if kn[0] != ko[0]
                else (
                    f"minor `{kn[1]} > {ko[1]}` (SemVer compares integer segments numerically, not alphabetically)"
                    if kn[1] != ko[1]
                    else (f"patch `{kn[2]} > {ko[2]}`" if kn[2] != ko[2] else "release outranks pre-release tag")
                )
            )
            return f"In **SemVer 2.0**, **`{newer}`** is newer than **`{older}`** ({reason_sv})."

    # 0c. CIDR / IPv4 Subnet Calculator ("calculate subnet 192.168.1.0/24", "how many usable IPs are in a /26 subnet?")
    m_cidr = re.search(r"\b(\d{1,3}(?:\.\d{1,3}){3}/\d{1,2})\b", raw)
    if m_cidr:
        try:
            net = ipaddress.IPv4Network(m_cidr.group(1), strict=False)
            total = net.num_addresses
            usable = max(0, total - 2) if net.prefixlen <= 30 else (2 if net.prefixlen == 31 else 1)
            hosts = list(net.hosts()) if total <= 4096 else []
            first_h = str(hosts[0]) if hosts else (str(net.network_address + 1) if net.prefixlen <= 30 else str(net.network_address))
            last_h = str(hosts[-1]) if hosts else (str(net.broadcast_address - 1) if net.prefixlen <= 30 else str(net.broadcast_address))
            return (
                f"**IPv4 Subnet `{net.with_prefixlen}`:**\n"
                f"- **Network address:** `{net.network_address}`\n"
                f"- **Broadcast address:** `{net.broadcast_address}`\n"
                f"- **Subnet mask:** `{net.netmask}` (wildcard `{net.hostmask}`)\n"
                f"- **Usable host range:** `{first_h}` – `{last_h}`\n"
                f"- **Addresses:** **{usable:,} usable host IPs** ({total:,} total)"
            )
        except ValueError as exc:
            return f"Invalid CIDR `{m_cidr.group(1)}`: {exc}."

    m_pfx = re.search(r"\bsubnet\b[^/]{0,20}/(\d{1,2})\b|(?<![0-9a-zA-Z])/(\d{1,2})\s+subnet\b", low)
    if m_pfx:
        pfx = int(m_pfx.group(1) or m_pfx.group(2))
        if 0 <= pfx <= 32:
            net = ipaddress.IPv4Network(f"10.0.0.0/{pfx}", strict=False)
            total = net.num_addresses
            usable = max(0, total - 2) if pfx <= 30 else (2 if pfx == 31 else 1)
            return (
                f"A **`/{pfx}`** IPv4 subnet (netmask `{net.netmask}`) has **{total:,} total addresses** "
                f"and **{usable:,} usable host IPs** (excluding network & broadcast addresses)."
            )

    # 0d. HTTP Query-String Parser ("parse query parameters from https://...")
    if re.search(r"\bquery\s+(?:param(?:eter)?s?|string)\b", low) and re.search(r"https?://\S+|\?\w+=", raw, re.I):
        m_url = re.search(r"(https?://\S+|\?\S+)", raw, re.I)
        if m_url:
            sp = urlsplit(m_url.group(1).rstrip(").,;"))
            qs = parse_qs(sp.query, keep_blank_values=True)
            if qs:
                rows_q = ["| Parameter | Value(s) |", "| --- | --- |"]
                for k, vals in qs.items():
                    v_disp = f"`{vals[0]}`" if len(vals) == 1 else ", ".join(f"`{v}`" for v in vals)
                    rows_q.append(f"| `{k}` | {v_disp} |")
                base = f"{sp.scheme}://{sp.netloc}{sp.path}" if sp.scheme else "(relative URL)"
                return f"**Parsed query parameters** from `{base}`:\n\n" + "\n".join(rows_q)

    # 0a. CSS Hex <-> RGB (+ HSL) color conversion (check BEFORE integer base conversion!)
    m_hex_col = re.search(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b", raw)
    if m_hex_col and re.search(r"\b(rgb|hsl|color|colour|convert)\b", low):
        hx = m_hex_col.group(1)
        if len(hx) == 3:
            hx = "".join(c * 2 for c in hx)
        r, g, b = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
        h_f, l_f, s_f = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
        return (
            f"Color conversion for **`#{hx.upper()}`**:\n"
            f"- **RGB:** **`rgb({r}, {g}, {b})`**\n"
            f"- **HSL:** **`hsl({round(h_f * 360)}, {round(s_f * 100)}%, {round(l_f * 100)}%)`**"
        )
    m_rgb_col = re.search(r"\brgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", low)
    if m_rgb_col:
        r, g, b = int(m_rgb_col.group(1)), int(m_rgb_col.group(2)), int(m_rgb_col.group(3))
        if all(0 <= c <= 255 for c in (r, g, b)):
            hx = f"#{r:02X}{g:02X}{b:02X}"
            h_f, l_f, s_f = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
            return (
                f"Color conversion for **`rgb({r}, {g}, {b})`**:\n"
                f"- **Hex:** **`{hx}`** (`{hx.lower()}`)\n"
                f"- **HSL:** **`hsl({round(h_f * 360)}, {round(s_f * 100)}%, {round(l_f * 100)}%)`**"
            )

    # 0b. URL encode & URL decode
    m_uenc = re.match(r"^\s*(?:please\s+)?url[- ]?encode\s+(.+?)\s*$", raw, re.I)
    if m_uenc:
        target = m_uenc.group(1).strip().strip("\"'")
        if re.match(r"^https?://", target, re.I):
            sp = urlsplit(target)
            enc_path = quote(sp.path, safe="/:@!$'()*+,;=-._~")
            enc_query = "&".join(
                f"{quote(k, safe='')}={quote(v, safe='')}" if "=" in kv else quote(kv, safe="")
                for kv in sp.query.split("&")
                for k, _, v in [kv.partition("=")]
            ) if sp.query else ""
            encoded = urlunsplit((sp.scheme, sp.netloc, enc_path, enc_query, quote(sp.fragment, safe="")))
        else:
            encoded = quote(target, safe="")
        return f"URL-encoded:\n\n`{encoded}`"

    m_udec = re.match(r"^\s*(?:please\s+)?url[- ]?decode\s+(.+?)\s*$", raw, re.I)
    if m_udec:
        target = m_udec.group(1).strip().strip("\"'")
        return f"URL-decoded:\n\n`{unquote(target)}`"

    # 0c. Offline JWT header + payload inspector (base64url decode, no signature verification)
    m_jwt = re.search(r"\b([A-Za-z0-9_\-]{6,}\.[A-Za-z0-9_\-]{6,}\.[A-Za-z0-9_\-]*)\b", raw)
    if m_jwt and ("jwt" in low or "token" in low or low.startswith(("decode ", "parse ", "inspect "))):
        parts_j = m_jwt.group(1).split(".")
        try:
            def _b64u_json(seg: str) -> Dict:
                pad = "=" * (-len(seg) % 4)
                return json.loads(base64.urlsafe_b64decode(seg + pad).decode("utf-8"))

            hdr = _b64u_json(parts_j[0])
            pay = _b64u_json(parts_j[1])
            ts_notes: List[str] = []
            for claim in ("iat", "exp", "nbf"):
                if isinstance(pay.get(claim), (int, float)):
                    dt_c = _dt.datetime.fromtimestamp(float(pay[claim]), tz=_dt.UTC)
                    ts_notes.append(f"`{claim}` = `{dt_c.strftime('%Y-%m-%dT%H:%M:%SZ')}`")
            ts_line = ("\n**Timestamps:** " + " · ".join(ts_notes)) if ts_notes else ""
            return (
                "**Decoded JWT** *(header & payload only — signature not verified offline)*:\n\n"
                "**Header:**\n```json\n" + json.dumps(hdr, indent=2) + "\n```\n\n"
                "**Payload:**\n```json\n" + json.dumps(pay, indent=2) + "\n```" + ts_line
            )
        except Exception as exc:
            return f"Could not decode JWT header/payload ({exc})."

    # 1. Number base conversion ("convert 42 to binary and hex", "convert 0xFF to decimal")
    if re.search(r"\b(binary|hex(?:adecimal)?|octal|decimal)\b", low) and re.search(
        r"\b(convert|to|in|what\s+is)\b", low
    ):
        m_hex = re.search(r"\b0x([0-9a-f]+)\b", low)
        m_bin = re.search(r"\b0b([01]+)\b", low)
        m_oct = re.search(r"\b0o([0-7]+)\b", low)
        m_dec = re.search(r"\b(-?\d+)\b", low)
        val: int | None = None
        src_lbl = ""
        if m_hex:
            val = int(m_hex.group(1), 16)
            src_lbl = f"`0x{m_hex.group(1).upper()}`"
        elif m_bin:
            val = int(m_bin.group(1), 2)
            src_lbl = f"`0b{m_bin.group(1)}`"
        elif m_oct:
            val = int(m_oct.group(1), 8)
            src_lbl = f"`0o{m_oct.group(1)}`"
        elif m_dec and any(k in low for k in ("binary", "hex", "octal")):
            val = int(m_dec.group(1))
            src_lbl = f"`{val}`"
        if val is not None:
            sign = "-" if val < 0 else ""
            av = abs(val)
            return (
                f"Base conversion for {src_lbl}:\n"
                f"- **Decimal:** **`{val}`**\n"
                f"- **Binary:** **`{sign}0b{av:b}`** (`{sign}{av:b}`)\n"
                f"- **Hexadecimal:** **`{sign}0x{av:X}`** (`{sign}{av:x}`)\n"
                f"- **Octal:** **`{sign}0o{av:o}`**"
            )

    # 2. Base64 encode & decode
    m_b64_enc = re.search(
        r"^\s*(?:please\s+|can\s+you\s+)?(?:base64\s+encode|encode)\s+['\"]?(.+?)['\"]?\s+(?:in|to|as|using)\s+base64\s*\??$",
        raw,
        re.I,
    )
    if m_b64_enc:
        payload = m_b64_enc.group(1).strip().strip("\"'")
        enc = base64.b64encode(payload.encode("utf-8")).decode("ascii")
        return f"Base64 encoding of `{payload}`:\n\n`{enc}`"

    m_b64_dec = re.search(
        r"^\s*(?:please\s+|can\s+you\s+)?(?:base64\s+decode|decode)\s+(?:base64\s+)?['\"]?([A-Za-z0-9+/=_\-]{4,})['\"]?"
        r"(?:\s+(?:from\s+base64|(?:into|to|as)\s+(?:plain\s+)?(?:text|utf-?8|ascii|string)))?\s*\??$",
        raw,
        re.I,
    )
    if m_b64_dec and "base64" in low:
        token = m_b64_dec.group(1).strip()
        if len(token.rstrip("=")) % 4 == 1:
            return f"`{token}` is not valid Base64 (invalid character length `{len(token)}` — Base64 blocks cannot have remainder 1 mod 4)."
        try:
            pad = "=" * (-len(token) % 4)
            decoded_bytes = base64.b64decode(token + pad, validate=False)
            try:
                decoded_str = decoded_bytes.decode("utf-8")
                return f"Base64 decoded (`{len(decoded_bytes)}` bytes):\n\n`{decoded_str}`"
            except UnicodeDecodeError:
                return (
                    f"Base64 decoded `{len(decoded_bytes)}` raw bytes, which are **not valid UTF-8 text** "
                    f"(hex: `{decoded_bytes.hex()}`) — check whether a character is missing from `{token}`."
                )
        except Exception as exc:
            return f"Could not decode `{token}` as valid Base64 ({exc})."

    # 3. Cryptographic UUIDv4 generator
    if re.search(r"\b(?:generate|create|make|give\s+me|new)\b[^.?!]{0,25}\buuid(?:v4)?\b", low):
        u = str(uuid.uuid4())
        return f"Random UUIDv4:\n\n`{u}`"

    # 4. Exact cryptographic hashing (SHA-256, SHA-512, SHA-1, MD5)
    m_hash = re.search(
        r"\b(sha-?256|sha-?512|sha-?1|md5)\s+(?:hash|digest)?\s*(?:of|for)\s+['\"]?(.+?)['\"]?\s*\??$",
        raw,
        re.I,
    )
    if m_hash:
        algo_raw = m_hash.group(1).lower().replace("-", "")
        target_s = m_hash.group(2).strip().strip("\"'")
        h = hashlib.new(algo_raw, target_s.encode("utf-8")).hexdigest()
        return f"**{m_hash.group(1).upper()}** of `{target_s}` (UTF-8):\n\n`{h}`"

    # 5. Unix epoch timestamp <-> UTC date/time
    m_ts = re.search(r"\b(?:unix|epoch)\s*(?:timestamp|time)?\s*(?:of\s+)?(\d{9,13})\b", low) or (
        re.search(r"\btimestamp\s+(\d{9,13})\b", low)
    )
    if m_ts:
        ts_num = int(m_ts.group(1))
        is_ms = ts_num > 10**11
        sec = ts_num / 1000.0 if is_ms else float(ts_num)
        dt_utc = _dt.datetime.fromtimestamp(sec, tz=_dt.UTC)
        unit_note = " (milliseconds)" if is_ms else " (seconds)"
        return (
            f"Unix timestamp `{ts_num}`{unit_note} in **UTC**:\n"
            f"- **ISO-8601:** **`{dt_utc.strftime('%Y-%m-%dT%H:%M:%SZ')}`**\n"
            f"- **Readable:** **{dt_utc.strftime('%A, %d %B %Y at %H:%M:%S UTC')}**"
        )
    if re.search(r"\b(?:current|now)\s+(?:unix|epoch)\s*(?:timestamp|time)\b", low):
        now_s = int(_dt.datetime.now(tz=_dt.UTC).timestamp())
        return f"Current Unix timestamp: **`{now_s}`** seconds (`{now_s * 1000}` ms)."

    # 6. JSON pretty-printer & validator ("format this JSON: {...}")
    if re.search(r"\b(?:format|prettify|pretty[- ]?print|beautify|validate)\b", low) and "json" in low:
        m_j = re.search(r"([{\[].*[}\]])", raw, re.S)
        if m_j:
            snippet = m_j.group(1).strip()
            try:
                parsed = json.loads(snippet)
                pretty = json.dumps(parsed, indent=2, ensure_ascii=False)
                return f"Valid JSON — formatted:\n\n```json\n{pretty}\n```"
            except json.JSONDecodeError as exc:
                return f"**Invalid JSON** at line {exc.lineno}, column {exc.colno}: `{exc.msg}`."

    # 7. Cron expression builder & 5-field human-readable parser
    if "cron" in low:
        # 7a. Parse an explicit 5-field cron expression ("what does the cron expression */15 * * * * mean?")
        m_cron = re.search(
            r"([*/0-9,\-]+)\s+([*/0-9,\-]+)\s+([*/0-9,\-]+)\s+([*/0-9,\-A-Za-z]+)\s+([*/0-9,\-A-Za-z]+)",
            raw,
        )
        if m_cron and any(ch in m_cron.group(0) for ch in ("*", "/", ",")):
            mi, hr, dom, mon, dow = m_cron.groups()
            expr = f"{mi} {hr} {dom} {mon} {dow}"
            desc_parts: List[str] = []
            if mi.startswith("*/") and hr == "*":
                desc_parts.append(f"every **{mi[2:]} minutes**")
            elif mi == "*" and hr == "*":
                desc_parts.append("every **minute**")
            elif mi.isdigit() and hr.startswith("*/"):
                desc_parts.append(f"at minute `:{int(mi):02d}` past every **{hr[2:]} hours**")
            elif mi.isdigit() and hr.isdigit():
                desc_parts.append(f"at **{int(hr):02d}:{int(mi):02d}**")
            elif mi.isdigit() and hr == "*":
                desc_parts.append(f"every hour at minute `:{int(mi):02d}`")
            else:
                desc_parts.append(f"minute=`{mi}`, hour=`{hr}`")

            dow_map = {"0": "Sunday", "1": "Monday", "2": "Tuesday", "3": "Wednesday", "4": "Thursday", "5": "Friday", "6": "Saturday", "7": "Sunday"}
            if dow in {"1-5", "MON-FRI", "mon-fri"}:
                desc_parts.append("on **weekdays (Monday–Friday)**")
            elif dow in {"0,6", "6,0", "SAT,SUN"}:
                desc_parts.append("on **weekends (Saturday & Sunday)**")
            elif dow in dow_map:
                desc_parts.append(f"every **{dow_map[dow]}**")
            elif dow != "*":
                desc_parts.append(f"on day-of-week `{dow}`")

            if dom != "*":
                desc_parts.append(f"on day **{dom}** of the month")
            if mon != "*":
                desc_parts.append(f"in month `{mon}`")

            summary = "Runs " + " ".join(desc_parts) + "."
            return (
                f"**Cron `{expr}`:** {summary}\n"
                f"- Fields (`min hour dom month dow`): minute=`{mi}`, hour=`{hr}`, day-of-month=`{dom}`, month=`{mon}`, day-of-week=`{dow}`."
            )

        # 7b. Build a cron expression from natural English ("every weekday at 9am", "every 5 minutes")
        m_every_m = re.search(r"\bevery\s+(\d+)\s+minutes?\b", low)
        if m_every_m:
            n = int(m_every_m.group(1))
            return f"Cron expression for every **{n} minutes**:\n\n```cron\n*/{n} * * * *\n```"
        m_time = re.search(r"\bat\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", low)
        if m_time:
            hh = int(m_time.group(1))
            mm = int(m_time.group(2) or 0)
            ap = (m_time.group(3) or "").lower()
            if ap == "pm" and hh < 12:
                hh += 12
            elif ap == "am" and hh == 12:
                hh = 0
            dow_val = "*"
            lbl = "every day"
            if re.search(r"\bweekday|mon(?:day)?\s*(?:to|through|\-)\s*fri(?:day)?\b", low):
                dow_val = "1-5"
                lbl = "every weekday (Monday–Friday)"
            elif "weekend" in low:
                dow_val = "0,6"
                lbl = "every weekend (Saturday & Sunday)"
            else:
                for dname, dnum in (("sunday", "0"), ("monday", "1"), ("tuesday", "2"), ("wednesday", "3"), ("thursday", "4"), ("friday", "5"), ("saturday", "6")):
                    if dname in low:
                        dow_val = dnum
                        lbl = f"every {dname.capitalize()}"
                        break
            return (
                f"Cron expression for **{lbl} at {hh:02d}:{mm:02d}**:\n\n"
                f"```cron\n{mm} {hh} * * {dow_val}\n```\n\n"
                f"*(Format: `minute hour day-of-month month day-of-week`; `1-5` = Monday through Friday.)*"
            )

    # 8. curl JSON POST / GET with optional Bearer token
    if re.search(r"\bcurl\b", low) and re.search(r"\b(post|get|put|delete|json|bearer|header|request|send|command)\b", low):
        method = "POST" if "post" in low else ("PUT" if "put" in low else ("DELETE" if "delete" in low else "GET"))
        has_bearer = "bearer" in low or "token" in low or "auth" in low
        auth_line = '  -H "Authorization: Bearer $API_TOKEN" \\\n' if has_bearer else ""
        if method in {"POST", "PUT"}:
            return (
                f"Here is a clean `curl` command to send a JSON `{method}` request"
                + (" with a Bearer token" if has_bearer else "")
                + ":\n\n"
                f"```bash\n"
                f"curl -X {method} https://api.example.com/v1/resource \\\n"
                f"{auth_line}"
                f'  -H "Content-Type: application/json" \\\n'
                f'  -H "Accept: application/json" \\\n'
                f"  -d '{{\"key\": \"value\"}}'\n"
                f"```\n\n"
                f"Add `-i` to include response headers or `-f` (`--fail`) to exit non-zero on HTTP 4xx/5xx errors."
            )
        return (
            f"```bash\n"
            f"curl -X {method} https://api.example.com/v1/resource \\\n"
            f"{auth_line}"
            f'  -H "Accept: application/json"\n'
            f"```"
        )

    # 9. PyPI package launch checklist
    if "pypi" in low and re.search(r"\b(checklist|launch\w*|publish\w*|release|upload|steps?)\b", low):
        return (
            "Here is a complete **Python Package → PyPI Launch Checklist**:\n"
            "1. **Configure `pyproject.toml`** — set `name`, `version`, `description`, `readme`, `requires-python`, `license`, `dependencies`, and build backend (`hatchling` or `setuptools`).\n"
            "2. **Add `LICENSE`, `README.md`, and clean package layout** (`src/<pkg>/__init__.py` or `<pkg>/__init__.py`) plus passing unit tests (`pytest`).\n"
            "3. **Build wheel & sdist:** `python -m pip install --upgrade build twine` then `python -m build` (creates `dist/*.whl` and `dist/*.tar.gz`).\n"
            "4. **Validate distributions:** `python -m twine check dist/*` (catches malformed README/metadata before upload).\n"
            "5. **Dry-run on TestPyPI:** `python -m twine upload --repository testpypi dist/*`, then install into a fresh venv to confirm imports and CLI entrypoints.\n"
            "6. **Publish to PyPI:** Configure a **Trusted Publisher (OIDC)** in GitHub Actions or upload via `python -m twine upload dist/*` using a scoped PyPI API token (`__token__`).\n"
            "7. **Tag the release:** `git tag vX.Y.Z && git push origin vX.Y.Z`."
        )
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Router
# ─────────────────────────────────────────────────────────────────────────────


def _handle_senior_dev_guidance(text: str) -> str | None:
    low = text.lower()
    # 1. Debugging flaky / intermittent async Python tests
    if (
        ("flaky" in low and re.search(r"\b(test|tests|pytest|async|asyncio|ci)\b", low))
        or ("async" in low and "test" in low and re.search(r"\b(debug|debugging|tips?|fix|intermittent|race|hang)\b", low))
    ):
        return (
            "Here are **4 practical senior-dev steps for debugging a flaky async Python test**:\n"
            "1. **Eliminate wall-clock `asyncio.sleep()` races:** Replace fixed sleeps with deterministic synchronization primitives (`asyncio.Event`, `asyncio.Queue`, or explicit conditions wrapped in `asyncio.wait_for(..., timeout=...)`) and inject fake/monotonic clocks for timeout logic.\n"
            "2. **Isolate the event loop & cancel leaked background tasks:** Ensure every test uses a fresh function-scoped event loop (`pytest-asyncio`) and awaits/cancels every `asyncio.create_task(...)` in teardown — unawaited tasks bleed across tests and cause random `Event loop is closed` failures.\n"
            "3. **Turn on async diagnostics & stress-reproduce locally:** Run with `PYTHONASYNCIODEBUG=1` (surfaces slow callbacks and unawaited coroutines) and stress-loop the suspect test (`pytest path/to/test.py -k test_name --count=30` or `for i in range(30)`) alongside `--randomly` to catch hidden test-order or shared-global coupling.\n"
            "4. **Mock external I/O & pin nondeterminism:** Stub real sockets/HTTP calls, bind ephemeral local ports (`port=0`), and seed `random` so timing jitter cannot alter execution order."
        )

    # 2. Safe large-codebase / legacy refactoring strategy
    if (
        "refactor" in low
        and re.search(r"\b(overwhelm\w*|huge|large|massive|legacy|safe\w*|break\s+it\s+down|strategy|plan|senior|approach|steps?)\b", low)
    ):
        return (
            "Here is a battle-tested **senior-developer playbook for breaking down a huge refactor safely**:\n"
            "1. **Lock in characterization tests first:** Before moving a single line, write high-level integration/golden tests around the current observable behavior so you get an instant red/green safety net.\n"
            "2. **Carve thin vertical slices (Strangler Fig pattern):** Never run a multi-week big-bang rewrite branch. Identify one clean module boundary (a seam), route one slice through the new implementation behind an adapter or feature flag, and keep `main` green and releasable after every small PR.\n"
            "3. **Separate structural edits from behavior changes:** Keep pure renames/file splits in dedicated mechanical commits (zero logic edits) and behavior changes in tiny follow-up commits so `git bisect` and code review stay effortless.\n"
            "4. **Automate ratchets at every step:** Run static analysis (`ruff`/`mypy`) and targeted `pytest` suites after each slice, track remaining legacy call sites in a short checklist, and delete dead paths as soon as the last caller migrates."
        )

    # 3. Code review / production readiness checklist
    if re.search(r"\b(code\s+review|production\s+readiness|prod\s+readiness)\b", low) and re.search(
        r"\b(checklist|tips?|best\s+practices?|guide|steps?)\b", low
    ):
        return (
            "**Production-Grade Code Review & Readiness Checklist:**\n"
            "1. **Correctness & edge cases:** Empty/null inputs, boundary conditions, idempotency, retries, and resource cleanup (`with`/context managers).\n"
            "2. **Security & secrets:** No hardcoded credentials, validated inputs/paths, safe subprocess/SQL parameterization, least-privilege permissions.\n"
            "3. **Reliability & observability:** Explicit timeouts on network/I/O, structured error handling (never silent bare `except`), actionable logs/metrics.\n"
            "4. **Verification & rollback:** Deterministic unit + integration tests covering the exact regression, clean static lint (`ruff`), and a low-risk rollback path."
        )

    # 4. Python performance / memory profiling
    if re.search(r"\b(profil\w*|bottleneck|memory\s+leak)\b", low) and "python" in low and re.search(
        r"\b(how|tips?|slow|cpu|memory|performance|debug)\b", low
    ):
        return (
            "**Practical Python Performance & Memory Profiling Workflow:**\n"
            "1. **Measure before optimizing:** Use `time.perf_counter()` on a reproducible benchmark so every change is backed by numbers.\n"
            "2. **CPU hotspots:** Run `python -m cProfile -s cumtime script.py` (or `py-spy top --pid <PID>` for live sampling flamegraphs with near-zero overhead).\n"
            "3. **Memory growth & leaks:** Enable stdlib `tracemalloc.start()` and diff `snapshot2.compare_to(snapshot1, 'lineno')` to pinpoint exact allocating lines.\n"
            "4. **Fix algorithmic complexity first:** Replace O(n^2) list scans with `set`/`dict` lookups, batch I/O, and vectorize tight numeric loops before micro-optimizing syntax."
        )
    return None


def try_dev_assistant(last_user: str) -> Dict[str, str] | None:
    """Return {"reply", "handler"} for confidently handled dev/debugging prompts, else None."""
    text = (last_user or "").strip()
    if not text or len(text) > 2500:
        return None
    for name, fn in (
        ("local_repo_inspector", _handle_local_repo_awareness),
        ("senior_dev_guidance", _handle_senior_dev_guidance),
        ("dev_utility", _handle_dev_utilities),
        ("web_dev_concept", _handle_web_dev_concepts),
        ("dockerfile_generator", _handle_dockerfile),
        ("regex_generator", _handle_regex_request),
        ("python_http_io", _handle_python_http_io),
        ("python_idioms", _handle_python_idioms),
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
