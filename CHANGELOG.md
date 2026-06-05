# Changelog

All notable changes to MAGMA will be documented in this file.

## 0.1.0 - 2026-06

Initial open-source MVP.

### Added

- Core MAGMA orchestration loop:
  - supervisor planning
  - parallel worker execution
  - audit
  - revision
  - synthesis
- Agent registry loaded from `config/agents.yaml`.
- API-backed agents for OpenAI-compatible and Anthropic-style endpoints.
- CLI-backed agents for locally authenticated model tools.
- Hybrid agents that prefer API keys and fall back to CLI.
- Ablation experiment runner.
- Structured JSON experiment logging.
- Bilingual README.
- Open-source safety files and MIT license.

### Notes

- MAGMA is an early MVP. Retrieval-backed audit, claim-level evidence tracing, and automatic capability updates are planned but not complete.
