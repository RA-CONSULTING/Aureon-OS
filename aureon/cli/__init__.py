"""Aureon Operational Flagship CLI (`python -m aureon.cli` / `aureon`).

Unifies the 32,768-token Merged Flagship Aureon-7B model, On-The-Fly 24-Domain World Hub,
5-bit Ogham32 -> 36-ch OCDM -> 64-bit Godel-Prime Mycelia memory, First-Principles Physics
Compute, 5-Tier Self-Verifying Coding Organism (`Test Pilot`), 18 Guarded Operator Tools,
CodeArchitect Skill Forge, Obsidian Connectome Vault, Offline Neural Voice, and OpenAI SSE
Server into one sovereign operational command-line interface.
"""

from __future__ import annotations

try:
    from aureon.core.aureon_baton_link import link_system as _baton_link

    _baton_link(__name__)
except Exception:
    pass

from aureon.cli.context_loader import expand_prompt_attachments, load_safe_context_file
from aureon.cli.flagship_cli import build_flagship_http_server, main, run_doctor
from aureon.cli.session_store import FlagshipSessionStore

__all__ = [
    "FlagshipSessionStore",
    "build_flagship_http_server",
    "expand_prompt_attachments",
    "load_safe_context_file",
    "main",
    "run_doctor",
]
