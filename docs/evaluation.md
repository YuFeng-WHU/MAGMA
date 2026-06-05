# MAGMA Evaluation and Governance Plan

## Purpose

MAGMA should not assume in advance that any model is always the best leader or that a multi-agent team is always better than a single model. The system must prove these claims with repeated experiments, update its capability profiles from evidence, and route future tasks based on measured performance.

The target is:

1. Strictly reduce hallucination risk.
2. Improve answer quality over the best available single model for task classes where collaboration helps.
3. Fall back to a single model when multi-agent orchestration adds cost or latency without measurable quality gain.

## Current Team and Extensibility

The current team is configured in `config/agents.yaml`:

- `claude`
- `codex`
- `qwen`
- `deepseek`
- `glm`

Future models can join the team by adding entries to `config/agents.yaml`. OpenAI GPT-family models can join through the OpenAI-compatible API adapter, while locally authenticated tools can join through CLI or hybrid adapters. A ChatGPT Plus subscription is not the same as API access, but a supported CLI can still be used when available.

Example GPT-style API entry:

```yaml
gpt:
  display_name: "GPT"
  type: hybrid
  api:
    provider: openai_compatible
    base_url: "https://api.openai.com/v1"
    model: "gpt-4.1"
    api_key_env: OPENAI_API_KEY
  cli:
    command: codex
    mode: codex_exec
  priority: 0.95
  allowed_as_supervisor: true
  default_supervisor: false
  hard_restrictions: []
  task_type_whitelist: []
  capabilities:
    code:      0.85
    analysis:  0.90
    writing:   0.90
    math:      0.85
    chinese:   0.75
    reasoning: 0.92
    synthesis: 0.90
```

## GPT vs Codex

GPT and Codex should be treated as different team members even when they come from the same provider.

GPT-family models are usually stronger generalists: broad reasoning, writing, synthesis, factual analysis, tool use, and multi-domain conversation. Codex-style models are specialized for software engineering: repository navigation, patch generation, debugging, test-driven iteration, command-line workflows, and code review.

MAGMA should not hard-code either assumption as permanent truth. It should test GPT, Codex, and all other models on the same benchmark tasks, then update their capability profiles from observed results.

## Leader Eligibility

The leader is not permanently Claude. Leader selection must be empirical and task-dependent.

A model can be considered leader-eligible only if it satisfies all of the following:

1. It is allowed as supervisor in `config/agents.yaml`.
2. It performs well on prior MAGMA runs for the relevant task type.
3. It can audit other agents' outputs across the relevant domains.
4. For factual, research, or current-events tasks, it has access to external evidence retrieval.

Models without real-time evidence retrieval should not lead tasks that require factual verification. They may still serve as workers for code, math, writing, or analysis roles if the task fits their measured strengths.

MAGMA should distinguish two leader modes:

- `internal_leader`: plans and synthesizes using only model context and worker outputs.
- `evidence_leader`: can search external sources, retrieve documents, verify citations, and ground final claims.

For high-stakes factual tasks, `evidence_leader` should be mandatory.

## Hallucination Governance

The current audit stage is necessary but not sufficient. A stricter design should add claim-level evidence checks:

1. Extract atomic claims from each agent output.
2. Classify claims as code-local, math/logical, factual, citation-backed, or speculative.
3. Require external evidence for factual and research claims.
4. Mark unsupported claims as blocked from synthesis.
5. Fail closed if audit fails; do not approve all outputs by default.

Recommended audit statuses:

- `APPROVED`: supported and role-compliant.
- `NEEDS_REVISION`: fixable issue with clear instruction.
- `REJECTED`: unsupported, unsafe, off-role, or unverifiable.
- `EVIDENCE_REQUIRED`: factual claim needs retrieval before use.

## Benchmark Sources to Reference

MAGMA should borrow from how frontier AI labs evaluate their own models, but adapt the tasks to multi-agent orchestration.

Common public benchmark families:

- General knowledge and reasoning: `MMLU`, `MMLU-Pro`, `GPQA Diamond`, `Humanity's Last Exam`.
- Math: `AIME`, `MATH`, `MATH-500`, `HMMT`, `IMOAnswerBench`.
- Code generation: `HumanEval`, `MBPP`, `LiveCodeBench`, `BigCodeBench`.
- Real software engineering: `SWE-bench Verified`, `SWE-bench Lite`, `SWE-bench Multilingual`, `Aider Polyglot`, `Terminal-Bench`.
- Factuality and grounding: `SimpleQA`, `FACTS Grounding`, citation precision/recall, answer support rate.
- Tool use and agentic workflows: `TAU-bench`, `BFCL`, `Tool-Decathlon`, `MCP-Universe`, `MCP-Mark`, `BrowseComp`, `BrowseCompZh`.
- Multimodal tasks, if MAGMA later supports images or PDFs natively: `MMMU`, `MathVista`, `DocVQA`, `ChartQA`.

For MAGMA's current text/code/research focus, the first benchmark suite should prioritize:

1. `SWE-bench Lite` or a small internal GitHub-issue task set for code.
2. `LiveCodeBench`-style programming problems for fast code evaluation.
3. `GPQA Diamond`-style expert QA for reasoning.
4. `AIME`/`MATH` tasks for math.
5. `SimpleQA`/`FACTS Grounding`-style tasks for hallucination and evidence grounding.
6. A custom Chinese academic writing and literature-review set.
7. A custom MAGMA task set from real user workflows.

## MAGMA-Specific Evaluation Matrix

Each benchmark task should be run across:

- Every single model alone.
- Every eligible leader alone.
- Leader + one worker combinations.
- Leader + two worker combinations.
- Full team.
- Alternative leader variants.

The result should record:

- answer quality score
- hallucination or unsupported-claim rate
- task success/pass rate
- evidence support rate
- revision count
- latency
- token/API cost
- user or evaluator preference
- failure mode notes

The central comparison is not "full team vs weak single model"; it is "selected MAGMA team vs best single model for that task class".

## Capability Update Loop

After each evaluated run:

1. Score every participating model by role and task type.
2. Penalize unsupported factual claims more heavily than ordinary quality issues.
3. Update `capabilities` using an exponential moving average or Bayesian update.
4. Store per-task evidence in `performance_history`.
5. Recompute leader eligibility and team-selection priors.

Initial simple update rule:

```text
new_score = old_score * 0.9 + observed_score * 0.1
```

Later versions can replace this with a Bayesian model that tracks uncertainty, sample size, and task difficulty.

## Success Criteria

MAGMA should be considered useful only when experiments show at least one of the following for a task class:

- Higher quality than the best single model.
- Lower hallucination rate at similar quality.
- Better code pass rate or fewer regressions.
- Better factual grounding with acceptable latency.
- Better cost-quality tradeoff through routing cheaper specialist models.

If no multi-agent configuration beats the best single model for a task class, the router should use the single model by default.

