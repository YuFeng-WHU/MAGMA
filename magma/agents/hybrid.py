"""Hybrid API/CLI agent wrapper."""
from __future__ import annotations

import os
from typing import Any

from .api_agent import ApiAgent
from .base import AgentOutput, BaseAgent
from .cli_agent import CliAgent


def _merge_child_config(parent: dict[str, Any], child_key: str) -> dict[str, Any]:
    child = dict(parent.get(child_key, {}))
    for key in (
        "display_name",
        "priority",
        "capabilities",
        "hard_restrictions",
        "task_type_whitelist",
        "allowed_as_supervisor",
        "default_supervisor",
    ):
        if key in parent and key not in child:
            child[key] = parent[key]
    return child


class HybridAgent(BaseAgent):
    """Use API when a configured key exists, otherwise fall back to CLI."""

    def __init__(self, agent_id: str, config: dict[str, Any]):
        super().__init__(agent_id, config)
        self.api_config = _merge_child_config(config, "api")
        self.cli_config = _merge_child_config(config, "cli")
        self.api_key_env = self.api_config.get("api_key_env")

    def call(self, prompt: str, timeout: int = 180) -> AgentOutput:
        if self.api_key_env and os.environ.get(self.api_key_env):
            return ApiAgent(self.agent_id, self.api_config).call(prompt, timeout=timeout)
        if self.cli_config.get("command"):
            return CliAgent(self.agent_id, self.cli_config).call(prompt, timeout=timeout)
        return AgentOutput(
            self.agent_id,
            "",
            "",
            "low",
            "reasoning",
            error=f"API key not set (env: {self.api_key_env}) and CLI command not configured",
        )
