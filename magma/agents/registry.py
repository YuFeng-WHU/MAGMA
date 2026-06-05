"""Load and manage the agent registry from agents.yaml."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .api_agent import ApiAgent
from .base import BaseAgent
from .cli_agent import CliAgent
from .hybrid import HybridAgent


def _resolve_type(agent_id: str, cfg: dict[str, Any]) -> type[BaseAgent]:
    agent_type = cfg.get("type", "api")
    if agent_type == "api":
        return ApiAgent
    if agent_type == "cli":
        return CliAgent
    if agent_type == "hybrid":
        return HybridAgent
    raise ValueError(f"Unsupported agent type for {agent_id}: {agent_type}")


def load_registry(config_path: Path | None = None) -> dict[str, BaseAgent]:
    if config_path is None:
        config_path = Path(__file__).parents[2] / "config" / "agents.yaml"
    with open(config_path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    agents_cfg: dict[str, Any] = raw.get("agents", {})
    registry: dict[str, BaseAgent] = {}
    for agent_id, cfg in agents_cfg.items():
        cls = _resolve_type(agent_id, cfg)
        registry[agent_id] = cls(agent_id, cfg)
    return registry


def get_supervisor(registry: dict[str, BaseAgent]) -> BaseAgent:
    for agent in registry.values():
        if agent.config.get("default_supervisor"):
            return agent
    # fallback: first allowed supervisor
    for agent in registry.values():
        if agent.allowed_as_supervisor:
            return agent
    raise RuntimeError("No supervisor-capable agent found in registry.")
