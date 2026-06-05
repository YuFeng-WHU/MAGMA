"""Backward-compatible Codex CLI agent wrapper."""
from __future__ import annotations

from .cli_agent import CliAgent


class CodexAgent(CliAgent):
    """Use `CliAgent` for legacy imports."""
