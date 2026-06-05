"""Backward-compatible Claude CLI agent wrapper."""
from __future__ import annotations

from .cli_agent import CliAgent


class ClaudeAgent(CliAgent):
    """Use `CliAgent` for legacy imports."""
