from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from magma.agents.api_agent import ApiAgent
from magma.agents.base import AgentOutput
from magma.agents.hybrid import HybridAgent
from magma.agents.registry import load_registry


class HybridAgentTests(unittest.TestCase):
    def test_cli_fallback_when_api_key_missing(self) -> None:
        os.environ.pop("MAGMA_TEST_MISSING_KEY", None)
        agent = HybridAgent(
            "smoke",
            {
                "type": "hybrid",
                "api": {
                    "provider": "openai_compatible",
                    "base_url": "https://example.invalid/v1",
                    "model": "dummy",
                    "api_key_env": "MAGMA_TEST_MISSING_KEY",
                },
                "cli": {
                    "command": "python",
                    "args": ["-c", "print('CLI_FALLBACK_OK')"],
                },
            },
        )

        out = agent.call("ignored")

        self.assertTrue(out.ok)
        self.assertEqual(out.content, "CLI_FALLBACK_OK")

    def test_api_path_has_priority_when_key_exists(self) -> None:
        os.environ["MAGMA_TEST_API_KEY"] = "dummy"
        agent = HybridAgent(
            "smoke",
            {
                "type": "hybrid",
                "api": {
                    "provider": "openai_compatible",
                    "base_url": "https://example.invalid/v1",
                    "model": "dummy",
                    "api_key_env": "MAGMA_TEST_API_KEY",
                },
                "cli": {
                    "command": "python",
                    "args": ["-c", "print('CLI_SHOULD_NOT_RUN')"],
                },
            },
        )

        try:
            with patch.object(
                ApiAgent,
                "call",
                return_value=AgentOutput("smoke", "", "API_PATH_OK", "medium", "reasoning"),
            ):
                out = agent.call("ignored")
        finally:
            os.environ.pop("MAGMA_TEST_API_KEY", None)

        self.assertTrue(out.ok)
        self.assertEqual(out.content, "API_PATH_OK")


class RegistryTests(unittest.TestCase):
    def test_load_registry_resolves_agent_types(self) -> None:
        config = {
            "agents": {
                "api_agent": {
                    "type": "api",
                    "provider": "openai_compatible",
                    "base_url": "https://example.invalid/v1",
                    "model": "dummy",
                    "api_key_env": "DUMMY_API_KEY",
                },
                "cli_agent": {
                    "type": "cli",
                    "command": "python",
                    "args": ["-c", "print('ok')"],
                },
                "hybrid_agent": {
                    "type": "hybrid",
                    "api": {
                        "provider": "openai_compatible",
                        "base_url": "https://example.invalid/v1",
                        "model": "dummy",
                        "api_key_env": "DUMMY_API_KEY",
                    },
                    "cli": {
                        "command": "python",
                        "args": ["-c", "print('ok')"],
                    },
                },
            }
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "agents.yaml"
            config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
            registry = load_registry(config_path)

        self.assertEqual(registry["api_agent"].__class__.__name__, "ApiAgent")
        self.assertEqual(registry["cli_agent"].__class__.__name__, "CliAgent")
        self.assertEqual(registry["hybrid_agent"].__class__.__name__, "HybridAgent")


if __name__ == "__main__":
    unittest.main()
