"""Generic CLI-backed agent wrapper."""
from __future__ import annotations

import os
import subprocess
import tempfile
from typing import Any

from .base import AgentOutput, BaseAgent


class CliAgent(BaseAgent):
    """Run an agent through a locally authenticated command line tool."""

    def call(self, prompt: str, timeout: int = 180) -> AgentOutput:
        cli_cfg = self.config.get("cli", self.config)
        command = cli_cfg.get("command")
        if not command:
            return AgentOutput(self.agent_id, "", "", "low", "reasoning",
                               error="CLI command not configured")

        mode = cli_cfg.get("mode", "prompt_arg")
        if mode == "codex_exec":
            return self._call_codex_exec(command, prompt, timeout, cli_cfg)
        return self._call_prompt_arg(command, prompt, timeout, cli_cfg)

    def _call_prompt_arg(
        self,
        command: str,
        prompt: str,
        timeout: int,
        cli_cfg: dict[str, Any],
    ) -> AgentOutput:
        args = [command, *cli_cfg.get("args", []), prompt, *cli_cfg.get("extra_args", [])]
        try:
            result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
            text = result.stdout.strip()
            if not text:
                err = result.stderr.strip() or f"exit code {result.returncode}"
                return AgentOutput(self.agent_id, "", "", "low", "reasoning", error=err)
            return AgentOutput(self.agent_id, "", text, "high", "reasoning")
        except subprocess.TimeoutExpired:
            return AgentOutput(self.agent_id, "", "", "low", "reasoning",
                               error=f"timeout after {timeout}s")
        except FileNotFoundError:
            return AgentOutput(self.agent_id, "", "", "low", "reasoning",
                               error=f"'{command}' not found in PATH")

    def _call_codex_exec(
        self,
        command: str,
        prompt: str,
        timeout: int,
        cli_cfg: dict[str, Any],
    ) -> AgentOutput:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as tf:
            out_file = tf.name
        try:
            args = [
                command,
                "exec",
                *cli_cfg.get("args", ["--ephemeral", "--skip-git-repo-check"]),
                "-o",
                out_file,
                prompt,
            ]
            result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
            try:
                with open(out_file, encoding="utf-8") as f:
                    text = f.read().strip()
            except FileNotFoundError:
                text = ""
            if not text:
                text = result.stdout.strip()
            if not text:
                err = result.stderr.strip() or f"exit code {result.returncode}"
                return AgentOutput(self.agent_id, "", "", "low", "code", error=err)
            return AgentOutput(self.agent_id, "", text, "high", "code")
        except subprocess.TimeoutExpired:
            return AgentOutput(self.agent_id, "", "", "low", "code",
                               error=f"timeout after {timeout}s")
        except FileNotFoundError:
            return AgentOutput(self.agent_id, "", "", "low", "code",
                               error=f"'{command}' not found in PATH")
        finally:
            try:
                os.unlink(out_file)
            except OSError:
                pass
