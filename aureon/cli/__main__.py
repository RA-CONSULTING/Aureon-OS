#!/usr/bin/env python3
"""Entrypoint for `python -m aureon.cli`."""

from __future__ import annotations

from aureon.cli.flagship_cli import main

if __name__ == "__main__":
    raise SystemExit(main())
