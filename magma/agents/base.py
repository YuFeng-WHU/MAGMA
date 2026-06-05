"""Base class for all MAGMA agents."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentOutput:
    agent_id: str
    role: str
    content: str
    confidence: str          # "high" | "medium" | "low"
    basis: str               # "reasoning" | "code" | "reference" | "inference"
    uncertainty_flags: list[str] = field(default_factory=list)
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and bool(self.content.strip())


class BaseAgent(ABC):
    def __init__(self, agent_id: str, config: dict[str, Any]):
        self.agent_id = agent_id
        self.config = config
        self.display_name: str = config.get("display_name", agent_id)
        self.priority: float = float(config.get("priority", 1.0))
        self.capabilities: dict[str, float] = config.get("capabilities", {})
        self.hard_restrictions: list[str] = config.get("hard_restrictions", [])
        self.task_type_whitelist: list[str] = config.get("task_type_whitelist", [])
        self.allowed_as_supervisor: bool = config.get("allowed_as_supervisor", False)

    def capability_score(self, task_type: str) -> float:
        return self.capabilities.get(task_type, 0.5)

    def can_handle_task_type(self, task_type: str) -> bool:
        if self.task_type_whitelist:
            return task_type in self.task_type_whitelist
        return True

    @abstractmethod
    def call(self, prompt: str, timeout: int = 180) -> AgentOutput:
        ...

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.agent_id}>"
