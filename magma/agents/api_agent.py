"""Generic API-backed agent wrappers."""
from __future__ import annotations

import os
from typing import Any

import requests

from .base import AgentOutput, BaseAgent

_SESSION = requests.Session()


class ApiAgent(BaseAgent):
    def __init__(self, agent_id: str, config: dict[str, Any]):
        super().__init__(agent_id, config)
        self.base_url: str = config["base_url"].rstrip("/")
        self.model: str = config["model"]
        key_env: str = config["api_key_env"]
        self.api_key: str = os.environ.get(key_env, "")
        self.provider: str = config.get("provider", "openai_compatible")
        self.temperature: float = float(config.get("temperature", 0.3))

    def call(self, prompt: str, timeout: int = 180) -> AgentOutput:
        if not self.api_key:
            return AgentOutput(self.agent_id, "", "", "low", "reasoning",
                               error=f"API key not set (env: {self.config['api_key_env']})")
        if self.provider == "anthropic":
            return self._call_anthropic(prompt, timeout)
        return self._call_openai_compatible(prompt, timeout)

    def _call_openai_compatible(self, prompt: str, timeout: int) -> AgentOutput:
        url = f"{self.base_url}/chat/completions"
        try:
            r = _SESSION.post(url,
                headers={"Authorization": f"Bearer {self.api_key}",
                         "Content-Type": "application/json"},
                json={"model": self.model,
                      "messages": [{"role": "user", "content": prompt}],
                      "temperature": self.temperature},
                timeout=timeout)
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"].strip()
            return AgentOutput(
                agent_id=self.agent_id,
                role="",
                content=text,
                confidence="medium",
                basis="reasoning",
            )
        except requests.HTTPError as e:
            body = e.response.text[:300] if e.response else ""
            return AgentOutput(self.agent_id, "", "", "low", "reasoning",
                               error=f"HTTP {e.response.status_code}: {body}")
        except Exception as e:
            return AgentOutput(self.agent_id, "", "", "low", "reasoning",
                               error=f"{type(e).__name__}: {e}")

    def _call_anthropic(self, prompt: str, timeout: int) -> AgentOutput:
        url = f"{self.base_url}/messages"
        try:
            r = _SESSION.post(
                url,
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": self.config.get("anthropic_version", "2023-06-01"),
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "max_tokens": int(self.config.get("max_tokens", 4096)),
                    "temperature": self.temperature,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=timeout,
            )
            r.raise_for_status()
            blocks = r.json().get("content", [])
            text = "\n".join(
                block.get("text", "")
                for block in blocks
                if block.get("type") == "text"
            ).strip()
            return AgentOutput(self.agent_id, "", text, "medium", "reasoning")
        except requests.HTTPError as e:
            body = e.response.text[:300] if e.response else ""
            status = e.response.status_code if e.response else "unknown"
            return AgentOutput(self.agent_id, "", "", "low", "reasoning",
                               error=f"HTTP {status}: {body}")
        except Exception as e:
            return AgentOutput(self.agent_id, "", "", "low", "reasoning",
                               error=f"{type(e).__name__}: {e}")
