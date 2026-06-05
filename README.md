# MAGMA

<p align="center">
  <img src="assets/magma_brainstorm_icon.png" alt="MAGMA multi-agent brainstorming icon" width="520">
</p>

**Multi-Agent Governance with Meta-Adaptive Learning**

[English](#english) | [中文](#中文)

MAGMA is an open-source framework for coordinating multiple LLM agents as a task-specific team. It plans the team, assigns roles, runs agents in parallel, audits uncertain or unsupported claims, asks for revisions, and synthesizes a final answer from approved contributions.

MAGMA is built for mixed access environments: some users have API keys, some users only have authenticated CLI tools, and many teams have both. The same agent can run in `api`, `cli`, or `hybrid` mode.

---

## English

## Recent Updates

**2026-06 — Open-source split and hybrid provider support**

- Split the private working copy into `MAGMA_Closed` and a clean open-source `MAGMA`.
- Removed private `.env`, run logs, generated packaging metadata, and internal development notes from the public version.
- Added `hybrid` agents: use API keys when available, otherwise fall back to local CLI tools.
- Added generic `CliAgent`, `HybridAgent`, and provider-aware `ApiAgent`.
- Rewrote public documentation for GitHub users.

## Start In 3 Steps

```bash
git clone https://github.com/your-name/MAGMA.git
cd MAGMA
pip install -r requirements.txt
```

Choose one authentication path:

```bash
# Option A: API users
cp .env.example .env
# Fill in ANTHROPIC_API_KEY, OPENAI_API_KEY, QWEN_API_KEY, etc.

# Option B: CLI users
claude --version
codex --version
# Make sure the CLIs are installed and logged in.
```

Run a task:

```bash
python -m magma -v "Write a Python function to compute rolling volatility"
```

## What This Project Is For

MAGMA is for people who want more than a single model response, but do not want a rigid pipeline.

It is useful when you want to:

- combine models with different strengths, such as reasoning, coding, math, writing, or Chinese academic work
- test whether multi-agent collaboration is actually better than a single model
- route tasks to the smallest effective team instead of always calling every model
- keep hallucination risk visible through audit, uncertainty flags, and revision loops
- compare supervisors and team combinations through ablation experiments

MAGMA is not a magic truth machine. It is an orchestration framework. Strong factual or research workflows should still add retrieval, citation checking, and task-specific evaluation.

## Why MAGMA Feels Different From A Simple Wrapper

- It does not just call one model. It builds a task-specific team.
- It does not assume one permanent leader. Supervisor choice is configurable and should be empirically tested.
- It does not assume the full team is always better. Ablation experiments compare single agents, pairs, and full teams.
- It does not hide uncertainty. Agents must report confidence, basis, and uncertainty flags.
- It supports both API-key users and CLI-only users through the same configuration file.

## Core Idea

```text
User task
  |
  v
Supervisor plans the team
  |
  v
Selected agents work in parallel
  |
  v
Supervisor audits outputs
  |
  v
Agents revise when needed
  |
  v
Supervisor synthesizes the final answer
```

The goal is not to maximize the number of agents. The goal is to select the smallest team that improves quality, reduces hallucination risk, or lowers cost for the task at hand.

## Architecture

```text
MAGMA/
├── magma/
│   ├── agents/
│   │   ├── base.py          # BaseAgent and AgentOutput
│   │   ├── api_agent.py     # Anthropic and OpenAI-compatible API adapter
│   │   ├── cli_agent.py     # Local CLI adapter
│   │   ├── hybrid.py        # API-first, CLI-fallback adapter
│   │   └── registry.py      # Loads config/agents.yaml
│   ├── core/
│   │   └── supervisor.py    # Planning, execution, audit, revision, synthesis
│   ├── experiment/
│   │   ├── ablation.py      # Team/supervisor comparison runner
│   │   └── logger.py        # JSON run logs
│   ├── main.py              # CLI entry point
│   └── __main__.py
├── config/
│   ├── agents.yaml          # Agent registry and capability priors
│   └── experiment.yaml      # Ablation experiment groups
├── docs/
│   ├── architecture.md
│   └── evaluation.md
├── README.md
├── LICENSE
└── requirements.txt
```

## Supported Access Modes

| Mode | What It Does | Best For |
| --- | --- | --- |
| `api` | Calls a hosted API using an environment variable key | Users with provider API access |
| `cli` | Calls a locally authenticated command line tool | Users with Claude Code, Codex, or similar CLI subscriptions |
| `hybrid` | Uses API when the key exists, otherwise falls back to CLI | Shared configs across different users |

### Example: Claude Hybrid Agent

```yaml
agents:
  claude:
    display_name: "Claude"
    type: hybrid
    api:
      provider: anthropic
      base_url: "https://api.anthropic.com/v1"
      model: "claude-sonnet-4-5"
      api_key_env: ANTHROPIC_API_KEY
    cli:
      command: claude
      args: ["-p"]
    allowed_as_supervisor: true
    default_supervisor: true
```

If `ANTHROPIC_API_KEY` is set, MAGMA calls the Anthropic API. If not, it runs:

```bash
claude -p "<prompt>"
```

### Example: Codex Hybrid Agent

```yaml
codex:
  display_name: "Codex / OpenAI"
  type: hybrid
  api:
    provider: openai_compatible
    base_url: "https://api.openai.com/v1"
    model: "gpt-4.1"
    api_key_env: OPENAI_API_KEY
  cli:
    command: codex
    mode: codex_exec
    args: ["--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only"]
```

## Configuration

Copy the example environment file:

```bash
cp .env.example .env
```

Fill in only the keys you actually use:

```bash
ANTHROPIC_API_KEY=
OPENAI_API_KEY=
QWEN_API_KEY=
DEEPSEEK_API_KEY=
GLM_API_KEY=
```

CLI-only users can leave these empty as long as their configured CLI commands are installed and authenticated.

## Usage

Single task:

```bash
python -m magma "Explain the information cascade effect in social networks"
```

Verbose mode:

```bash
python -m magma -v "Review this algorithm design and identify edge cases"
```

Interactive mode:

```bash
python -m magma
```

Ablation experiments:

```bash
python -m magma.experiment.ablation \
  --config config/experiment.yaml \
  --tasks tasks.txt
```

## How To Add A New Agent

Add an entry to `config/agents.yaml`:

```yaml
my_agent:
  display_name: "My Model"
  type: api
  provider: openai_compatible
  base_url: "https://api.example.com/v1"
  model: "my-model"
  api_key_env: MY_MODEL_API_KEY
  priority: 0.8
  allowed_as_supervisor: false
  default_supervisor: false
  hard_restrictions: []
  task_type_whitelist: []
  capabilities:
    code: 0.70
    analysis: 0.80
    writing: 0.75
    math: 0.65
    chinese: 0.60
    reasoning: 0.80
    synthesis: 0.75
```

Capability scores are priors. They should be updated from real evaluations, not treated as permanent facts.

## Human-In-The-Loop Governance

MAGMA is designed to help humans coordinate models, not to replace human judgment.

```text
Human decides:
- task objective
- acceptable evidence standard
- model access and cost constraints
- when to trust, revise, or reject an answer

MAGMA handles:
- team selection
- role assignment
- parallel execution
- audit and revision
- structured logging
```

For high-stakes factual, legal, medical, financial, or academic claims, use retrieval and external verification before trusting the final answer.

## Evaluation Philosophy

MAGMA should prove its value through experiments.

Recommended comparisons:

- best single model vs selected MAGMA team
- each supervisor candidate vs other supervisor candidates
- leader-only vs leader + one worker
- pairs vs full team
- API mode vs CLI mode when both are available

Recommended metrics:

- task success rate
- answer quality
- unsupported-claim rate
- revision count
- latency
- cost
- user preference

See `docs/evaluation.md` for a fuller benchmark and governance plan.

## FAQ

**Do I need API keys?**

No. If an agent is configured as `cli` or `hybrid`, MAGMA can use a local authenticated CLI when the API key is absent.

**Can ChatGPT Plus be used as an API key?**

No. A ChatGPT Plus subscription is different from OpenAI API access. However, if a supported CLI is installed and authenticated, MAGMA can use that CLI path.

**Is Claude always the supervisor?**

No. The supervisor is configured in `config/agents.yaml`. MAGMA is designed to evaluate different supervisor choices empirically.

**Does MAGMA eliminate hallucinations?**

No framework can guarantee that by orchestration alone. MAGMA reduces risk through structured outputs, audit, revision, and rejection. Factual workflows should add retrieval and evidence checks.

**Is this production-ready?**

MAGMA is an early MVP. The core loop works, but stronger evaluation, retrieval-backed auditing, and capability updating are still roadmap items.

## Roadmap

- Add retrieval-backed supervisor mode for factual tasks.
- Add claim-level evidence tracing.
- Auto-update capability profiles from run history.
- Build a benchmark suite for single-agent vs multi-agent comparison.
- Improve ablation reporting and visualization.
- Add more provider presets and CLI templates.

## Security

- Never commit `.env`.
- Keep API keys in environment variables.
- Review CLI commands before enabling them on shared machines.
- Treat `results/` as private by default because it may contain prompts and model outputs.

## License

MIT License. See `LICENSE`.

---

## 中文

## 项目简介

MAGMA（Multi-Agent Governance with Meta-Adaptive Learning）是一个开源的多智能体协同框架。它不是简单地把问题丢给一个模型，而是根据任务类型动态选择团队、分配角色、并行调用多个模型，再由 Supervisor 进行审查、打回修改和最终综合。

MAGMA 特别适合混合接入环境：

- 有 API key 的用户，可以直接调用模型 API。
- 没有 API key 的用户，可以使用本地已登录的 CLI，例如 Claude Code 或 Codex。
- 同一个 Agent 可以配置为 `hybrid`，有 key 时走 API，没有 key 时自动回退到 CLI。

## 三步快速开始

```bash
git clone https://github.com/your-name/MAGMA.git
cd MAGMA
pip install -r requirements.txt
```

选择认证方式：

```bash
# 方式 A：API 用户
cp .env.example .env
# 填入 ANTHROPIC_API_KEY、OPENAI_API_KEY、QWEN_API_KEY 等

# 方式 B：CLI 用户
claude --version
codex --version
# 确保 CLI 已安装并登录
```

运行一个任务：

```bash
python -m magma -v "写一个 Python 函数计算滚动波动率"
```

## 这个项目适合做什么

MAGMA 适合你希望多个模型协作，而不是只依赖单一模型的场景。

它可以帮助你：

- 组合不同模型的能力，例如推理、代码、数学、写作、中文学术表达
- 实证检验多智能体是否真的优于单模型
- 根据任务选择最小有效团队，而不是每次都调用所有模型
- 通过审查、置信度和不确定性标记降低幻觉风险
- 用消融实验比较不同 Supervisor 和团队组合

MAGMA 不是一个自动保证真实的系统。它是一个编排和治理框架。对于高风险事实任务、科研任务和实时信息任务，仍然需要检索、引用核查和外部证据验证。

## 核心流程

```text
用户任务
  |
  v
Supervisor 规划团队
  |
  v
被选中的 Agent 并行执行
  |
  v
Supervisor 审查输出
  |
  v
必要时打回修改
  |
  v
Supervisor 综合最终答案
```

MAGMA 的目标不是让 Agent 越多越好，而是在质量、成本、速度和可靠性之间选择最合适的团队。

## 支持的接入方式

| 模式 | 含义 | 适合用户 |
| --- | --- | --- |
| `api` | 只调用托管 API | 有 API key 的用户 |
| `cli` | 只调用本地 CLI | 有 Claude/Codex 等订阅和 CLI 的用户 |
| `hybrid` | 有 key 走 API，无 key 走 CLI | 希望同一配置适配多人环境 |

## 配置示例

Claude 混合模式：

```yaml
agents:
  claude:
    display_name: "Claude"
    type: hybrid
    api:
      provider: anthropic
      base_url: "https://api.anthropic.com/v1"
      model: "claude-sonnet-4-5"
      api_key_env: ANTHROPIC_API_KEY
    cli:
      command: claude
      args: ["-p"]
    allowed_as_supervisor: true
    default_supervisor: true
```

如果环境变量中存在 `ANTHROPIC_API_KEY`，MAGMA 会调用 API；如果不存在，就调用：

```bash
claude -p "<prompt>"
```

## 常用命令

单次任务：

```bash
python -m magma "解释社交网络中的信息级联效应"
```

详细模式：

```bash
python -m magma -v "审查这个算法设计并指出边界情况"
```

交互模式：

```bash
python -m magma
```

消融实验：

```bash
python -m magma.experiment.ablation \
  --config config/experiment.yaml \
  --tasks tasks.txt
```

## 如何新增一个模型

在 `config/agents.yaml` 中新增一个条目：

```yaml
my_agent:
  display_name: "My Model"
  type: api
  provider: openai_compatible
  base_url: "https://api.example.com/v1"
  model: "my-model"
  api_key_env: MY_MODEL_API_KEY
  priority: 0.8
  allowed_as_supervisor: false
  default_supervisor: false
  hard_restrictions: []
  task_type_whitelist: []
  capabilities:
    code: 0.70
    analysis: 0.80
    writing: 0.75
    math: 0.65
    chinese: 0.60
    reasoning: 0.80
    synthesis: 0.75
```

这里的能力分数只是先验，不是永久结论。后续应该通过 benchmark 和真实任务表现进行更新。

## 人类仍然在环

MAGMA 的定位是帮助人类管理模型团队，而不是替代人的判断。

```text
人类负责：
- 任务目标
- 证据标准
- 成本和模型选择约束
- 是否接受、修改或拒绝最终答案

MAGMA 负责：
- 团队选择
- 角色分配
- 并行执行
- 审查与打回
- 结构化记录
```

对于医学、法律、金融、科研等高风险场景，不应直接信任模型输出，必须加入外部证据检索和人工判断。

## 评测理念

MAGMA 的价值必须通过实验来证明。

推荐比较：

- 最强单模型 vs MAGMA 选择的团队
- 不同 Supervisor 之间的表现
- 只用 leader vs leader + worker
- 双 Agent 组合 vs 全团队
- API 模式 vs CLI 模式

推荐指标：

- 任务成功率
- 答案质量
- 无证据声明比例
- 修改轮数
- 延迟
- 成本
- 用户偏好

更多评测设计见 `docs/evaluation.md`。

## FAQ

**我必须有 API key 吗？**

不必须。如果 Agent 配置为 `cli` 或 `hybrid`，没有 API key 时可以走本地 CLI。

**ChatGPT Plus 能直接当 OpenAI API key 用吗？**

不能。ChatGPT Plus 和 OpenAI API 是两套体系。但如果你有可用的 CLI，并且已经登录，MAGMA 可以通过 CLI 路径调用。

**Supervisor 永远是 Claude 吗？**

不是。Supervisor 由 `config/agents.yaml` 配置。MAGMA 的设计目标之一就是实证比较不同模型担任 leader 的效果。

**MAGMA 能完全杜绝幻觉吗？**

不能保证。MAGMA 通过结构化输出、审查、打回和拒绝来降低风险。事实型任务仍然需要外部检索和证据核查。

## 路线图

- 增加带外部检索能力的 evidence supervisor。
- 增加 claim-level evidence tracing。
- 根据运行历史自动更新能力画像。
- 建立单模型 vs 多智能体 benchmark。
- 改进消融实验报告。
- 增加更多 API provider 和 CLI 模板。

## 安全说明

- 不要提交 `.env`。
- API key 只应放在环境变量中。
- 在共享机器上启用 CLI 前，请先检查命令权限。
- `results/` 可能包含任务提示词和模型输出，默认不应公开。

## 许可证

MIT License。见 `LICENSE`。
