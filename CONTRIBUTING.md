# Contributing to MAGMA

Thanks for your interest in contributing to MAGMA.

MAGMA is an early-stage multi-agent orchestration framework. The most valuable contributions are small, well-tested improvements that make model routing, agent adapters, evaluation, and hallucination governance more reliable.

## Development Setup

```bash
git clone https://github.com/your-name/MAGMA.git
cd MAGMA
pip install -r requirements.txt
pip install -e .
```

Optional test tools:

```bash
pip install pytest
```

## Before Opening a Pull Request

Please run:

```bash
python -m compileall magma
python -m unittest discover -s tests
```

Also check that you did not commit private files:

```bash
git status --short
```

Never commit `.env`, API keys, private prompts, or run logs from `results/`.

## Good First Contributions

- Add provider presets for more OpenAI-compatible APIs.
- Improve CLI templates for local model tools.
- Add unit tests for agent adapters and registry loading.
- Improve ablation metrics and reports.
- Add retrieval-backed audit examples.
- Improve documentation and examples.

## Design Principles

- Prefer explicit configuration over hidden assumptions.
- Keep API and CLI access paths both usable.
- Treat capability scores as empirical priors, not permanent truth.
- Fail visibly when evidence is insufficient.
- Keep human judgment in the loop for high-stakes factual claims.
