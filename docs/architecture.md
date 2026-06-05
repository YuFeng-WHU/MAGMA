# MAGMA Architecture

MAGMA is a general-purpose multi-agent orchestration framework. It treats model selection, leadership, and role assignment as empirical routing decisions rather than fixed assumptions.

## Core Flow

```text
User Task
  |
  v
Supervisor Planning
  - infer task type
  - inspect agent capabilities and restrictions
  - select a minimal effective team
  - assign non-overlapping roles
  |
  v
Parallel Agent Execution
  - each worker receives the original task and its role
  - outputs include confidence, basis, and uncertainty flags
  |
  v
Supervisor Audit
  - check role adherence
  - flag unsupported or contradictory claims
  - request revisions when needed
  |
  v
Synthesis
  - use approved contributions only
  - write one final user-facing answer
  - save a structured experiment log
```

## Main Components

```text
MAGMA/
├── magma/
│   ├── agents/
│   │   ├── base.py          # BaseAgent and AgentOutput
│   │   ├── api_agent.py     # Hosted API model adapter
│   │   ├── cli_agent.py     # Local CLI model adapter
│   │   ├── hybrid.py        # API-first, CLI-fallback adapter
│   │   └── registry.py      # Loads config/agents.yaml
│   ├── core/
│   │   └── supervisor.py    # Planning, audit, revision, synthesis
│   ├── experiment/
│   │   ├── ablation.py      # Compare team configurations
│   │   └── logger.py        # JSON run logs
│   ├── main.py              # CLI entry point
│   └── __main__.py
├── config/
│   ├── agents.yaml          # Agent registry and capability priors
│   └── experiment.yaml      # Ablation experiment groups
├── docs/
├── README.md
└── requirements.txt
```

## Agent Access Modes

MAGMA supports three access modes:

- `api`: uses a hosted API and requires an environment variable such as `OPENAI_API_KEY`.
- `cli`: uses a locally authenticated command line tool.
- `hybrid`: uses API when the configured key exists, otherwise falls back to CLI.

This lets different users run the same framework with different model access options.

## Capability Profiles

Each agent has capability priors in `config/agents.yaml`:

```yaml
capabilities:
  code: 0.90
  analysis: 0.80
  writing: 0.75
  math: 0.70
  reasoning: 0.85
  synthesis: 0.80
```

These values guide initial routing. They should be updated from benchmark and experiment results rather than treated as permanent truth.

## Supervisor Selection

The supervisor is configured through:

```yaml
allowed_as_supervisor: true
default_supervisor: true
```

MAGMA does not require one fixed leader. A production or research deployment should compare multiple supervisor candidates and use the best measured choice for each task class.

## Hallucination Guard

The current guardrail stack is:

1. Structured worker outputs with confidence and uncertainty flags.
2. Supervisor audit before synthesis.
3. Revision requests for fixable issues.
4. Rejection of unusable outputs.
5. Final synthesis constrained to approved contributions.

Future versions should add claim-level evidence tracing and retrieval-backed verification for factual or research tasks.

## Experiment Logs

Every run can be logged to `results/` with:

- task text
- selected team
- role assignments
- worker outputs
- audit result
- final answer
- supervisor ID
- elapsed time

These logs are useful for ablation studies and capability updates. They are ignored by git by default because they may contain private prompts or model outputs.
# MAGMA 系统架构文档

**版本**: 0.2.0  
**最后更新**: 2026-06-05  
**项目状态**: 核心框架已实现，Research Pipeline 设计阶段

---

## 1. 项目愿景

MAGMA（Multi-Agent Governance with Meta-Adaptive learning）是一个开源的多智能体协同框架，目标是将多个异构 LLM 组织成一个有纪律的团队，在严格防止幻觉的前提下，最大化各模型的能力互补。

**核心理念**：
- 不是所有任务都需要所有 Agent 上场
- 每个 Agent 的角色由任务内容动态决定，而非预先固定
- 有一个全程负责的 Supervisor（类比项目经理），他懂所有角色，负责审核、纠错、最终统稿
- 系统的能力认知（capability profile）基于实际运行结果持续更新，而非只信 benchmark

**主要应用场景**（按优先级）：
1. 计算机科研 → 论文生成流水线
2. 软件/网页项目开发
3. 人文社科中文写作（待规划）

---

## 2. 系统分层架构

```
┌─────────────────────────────────────────────────────────────────┐
│                          用户接口层                              │
│              CLI（现有）/ Web UI（规划中）                        │
│              输入：研究课题 / 开发需求 / 写作任务                  │
└─────────────────────────────┬───────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│                       Pipeline 层                                │
│                                                                 │
│   Research Pipeline          Development Pipeline               │
│   (论文生成流水线)             (项目开发流水线)                    │
│   Phase 1~5                  需求→设计→实现→测试→交付             │
└──────────────────────────────┬──────────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────────┐
│                        MAGMA 核心层                              │
│                                                                 │
│   Supervisor（任务规划 + 团队组建 + 审核 + 合成）                  │
│   动态团队选择器（按任务类型挑最优子集）                            │
│   角色协商引擎（Agent各司其职，不重叠）                             │
│   幻觉过滤器（交叉验证 + 单源声明标红 + 打回修改）                  │
│   实验日志（结构化记录，支持消融实验）                              │
└──────────────────────────────┬──────────────────────────────────┘
                               │
         ┌─────────────────────┼──────────────────────┐
         │                     │                      │
    Claude CLI            Codex CLI             API Agents
   (Supervisor +         (代码主力)            Qwen 3.7 Max
    策略/写作)                                 DeepSeek V4 Pro
                                              （后续可扩展）
```

---

## 3. MAGMA 核心层

### 3.1 Agent 团队（当前 4 个成员）

| Agent | 模型 | 接入方式 | 核心优势 | 硬性限制 |
|-------|------|---------|---------|---------|
| **claude** | Claude Sonnet 4.6 | CLI | 综合推理、写作、元认知、合成 | 无 |
| **codex** | Codex (OpenAI) | CLI | 代码生成、调试、工程实现 | 无 |
| **qwen** | Qwen 3.7 Max | API | 数学（HMMT 97.1%）、中文学术写作 | 无 |
| **deepseek** | DeepSeek V4 Pro | API | 代码（SWE-bench 80.6%）、极低成本 | **仅限代码任务**（幻觉率94%）|

> **能力档案说明**：`config/agents.yaml` 中的能力分数是基于公开 benchmark 的先验值，系统每次运行后根据 Supervisor 评分自动更新，使认知越来越准确。

### 3.2 四阶段执行流程

```
用户任务输入
      │
      ▼
Phase 1: 任务分析 + 团队组建
  Supervisor 读取任务 + agents.yaml
  → 判断 task_type
  → 选最优子集（Supervisor必选，其余按需）
  → 分配各Agent角色
      │
      ▼
Phase 2: 并行执行
  各 Agent 按分工执行
  输出格式：{content, confidence, basis, uncertainty_flags}
      │
      ▼
Phase 3: Supervisor 审核
  · 一致性检查：仅单一 Agent 提出的结论 → 标红
  · 幻觉检测：跨 Agent 交叉验证
  · 打回修改（最多 2 轮）
  · 标记：APPROVED / NEEDS_REVISION / REJECTED
      │
      ▼
Phase 4: 综合统稿
  · 只用通过审核的内容
  · Supervisor 写最终答案
  · 写入实验日志
```

### 3.3 Supervisor 的角色定位

Supervisor 永远是 Claude，理由：
- 需要理解所有角色的输出（必须每个领域都能判断对错）
- 元认知能力最强（能发现"这个说法听起来合理但实际上没有依据"）
- 综合写作能力最强（最终统稿质量最高）

Supervisor **不等于最强**：在数学推导和代码生成上，Qwen 和 Codex 分别比它强。但 Supervisor 需要的是"能判断每个人的工作是否正确"，而不是"能做每个人的工作"。

---

## 4. Research Pipeline（论文生成流水线）

### 4.1 总体流程

```
研究课题输入
      │
      ▼
Phase 1: 文献发现
      │
      ▼
Phase 2: 思路生成 + 可行性论证（质量门控）
      │
      │  不通过 → 重新生成思路
      ▼  通过 ↓
Phase 3: 实验设计与执行循环
      │
      ▼
Phase 4: 论文写作
      │
      ▼
Phase 5: 多维审稿与修订
      │
      ▼
最终论文输出
```

### 4.2 Phase 1：文献发现

**输入**：研究课题关键词  
**输出**：精读后的结构化知识库

```
关键词
  │
  ├──→ Semantic Scholar API  （语义检索，CS/AI最强）
  ├──→ arXiv API             （预印本，时效性最好）
  ├──→ DBLP API              （计算机会议，精准）
  ├──→ OpenAlex API          （覆盖最广，引用关系图）
  └──→ PubMed API            （交叉学科备用）
         │ 异步并行，合并去重（DOI优先 → 标题模糊匹配兜底）
         ▼
    相关性排序（关键词匹配 + 引用数 + 发表年份加权）
         │
         ▼
    Top-K 精读（默认 K=20）
    Claude 提取：核心方法 / 实验结论 / 局限性 / 关键引用
         │
         ▼
    knowledge_base.json（持久化，后续所有阶段共享）
```

**5 个 API 全部免费，无需申请**。

### 4.3 Phase 2：思路生成 + 可行性论证

这是整个流水线的**核心质量门控**。思路通过才能往下走，避免在不可行的方向上浪费实验算力。

```
knowledge_base.json
      │
      ▼
Gap Analyzer (Claude)
  · 现有方法的核心局限是什么
  · 哪些问题无人解决
  · 哪些结论存在矛盾或争议
      │
      ▼
Hypothesis Generator
  输出：候选研究假设列表（3~5 个）
      │
      ▼
┌─────────────────────────────────────────────────────┐
│               可行性论证委员会                        │
│      （多 Agent 集体头脑风暴，各攻一个维度）           │
│                                                     │
│  Claude  → 学术价值 + 逻辑自洽性                     │
│           · 这个贡献点是否真的新颖？                  │
│           · 论证链条能否自圆其说？                    │
│                                                     │
│  Qwen    → 数学可行性                                │
│           · 公式推导是否成立？                        │
│           · 理论上界/下界分析                        │
│                                                     │
│  Codex   → 工程可行性                                │
│           · 这个想法能被代码实现吗？                  │
│           · 实验能设计出来并验证假设吗？               │
│                                                     │
│  Supervisor 综合打分（每项 0~10）：                   │
│  · 技术可行性   · 创新性                             │
│  · 可验证性     · 资源合理性                         │
└──────────────────────────┬──────────────────────────┘
                           │
                   综合分 ≥ 7 分？
                    │           │
                   否           是
                    ↓           ↓
              记录失败原因   进入 Phase 3
              重新生成思路
              （最多循环 3 次，
                仍不通过则报告
                给用户人工决策）
```

**为什么这一步必须在实验之前**：实验（尤其是深度学习训练）可能耗费数小时甚至数天的 GPU 时间。一个在逻辑上就站不住脚的 Idea，越早发现越好。

### 4.4 Phase 3：实验循环

**输入**：通过可行性论证的研究计划  
**输出**：实验结果档案

```
研究计划
      │
      ▼
┌─────────────────────────────────────────────────────┐
│                  实验迭代循环（最多 N 轮）             │
│                                                     │
│  ① 代码生成                                         │
│     Codex（主力）+ DeepSeek（辅助）                  │
│     输出：完整可执行的实验脚本                         │
│                                                     │
│  ② 代码审查                                          │
│     Claude 检查逻辑错误 + 方法与计划的一致性           │
│     不通过 → 打回重写                                │
│                                                     │
│  ③ 沙箱执行                                          │
│     subprocess 执行 + GPU 资源监控                   │
│     捕获：stdout / stderr / 结果文件                 │
│     超时保护 / 显存溢出保护                           │
│                                                     │
│  ④ 结果解析                                          │
│     数值提取 + 统计显著性计算（p 值）                 │
│     与基线 / SOTA 对比                               │
│                                                     │
│  ⑤ 迭代决策（Supervisor 判断）                        │
│     满足以下全部条件 → 退出循环：                     │
│       · 性能超过基线                                 │
│       · p < 0.05（统计显著）                         │
│       · 结果与假设方向一致                           │
│     否则：分析原因 → 调整超参/方法 → 返回 ①           │
└─────────────────────────────────────────────────────┘
      │
      ▼
实验结果档案（每轮：代码 + 日志 + 结果 + 分析）
```

### 4.5 Phase 4：论文写作

**输入**：知识库 + 实验结果档案  
**输出**：论文草稿（Markdown + LaTeX）

各章节分工：

| 章节 | 主力 Agent | 说明 |
|------|-----------|------|
| Abstract | Claude | 最后写，概括全文 |
| Introduction | Claude | 引出 Gap，陈述贡献 |
| Related Work | Claude + 知识库 | 直接映射知识库内容 |
| Methodology | Claude + Qwen | Qwen 负责公式严谨性 |
| Experiments | Claude + 结果档案 | 数据自动填充，Claude 分析 |
| Conclusion | Claude | 总结 + 局限性 + 未来工作 |
| References | 自动生成 | 从知识库导出 BibTeX |

### 4.6 Phase 5：多维审稿

```
论文草稿
  │
  ├──→ 逻辑审查    (Claude)   论证链条是否自洽
  ├──→ 事实核查    (Claude)   数据与实验结果是否一致
  ├──→ 数学验证    (Qwen)     公式推导是否正确
  ├──→ 代码复现    (Codex)    方法描述能否还原实验
  └──→ 语言润色    (Claude)   学术规范、表达准确性
         │
         ▼
    修订循环（最多 2 轮）
         │
         ▼
    最终版本输出
```

---

## 5. 工作区数据结构

每个研究任务独立一个工作区，支持断点续跑：

```
pipelines/research/workspace/{任务ID}/
├── 01_literature/
│   ├── raw_results.json        ← 5源原始检索结果
│   ├── deduplicated.json       ← 去重排序后
│   └── knowledge_base.json     ← 精读后结构化知识库
├── 02_ideation/
│   ├── candidates.json         ← 候选假设列表
│   ├── feasibility_votes.json  ← 各 Agent 可行性评分
│   └── research_plan.json      ← 通过论证的研究计划
├── 03_experiments/
│   ├── iteration_001/
│   │   ├── code.py
│   │   ├── stdout.log
│   │   ├── stderr.log
│   │   └── results.json
│   ├── iteration_002/
│   └── final_results.json
├── 04_writing/
│   ├── sections/
│   │   ├── abstract.md
│   │   ├── introduction.md
│   │   ├── related_work.md
│   │   ├── methodology.md
│   │   ├── experiments.md
│   │   └── conclusion.md
│   └── paper_draft.md          ← 合并版
└── 05_review/
    ├── review_comments.json
    └── paper_final.md
```

---

## 6. 代码结构规划

```
MAGMA/
├── magma/                         ← 核心框架（已实现）
│   ├── agents/
│   │   ├── base.py
│   │   ├── claude.py
│   │   ├── codex.py
│   │   ├── api_agent.py
│   │   └── registry.py
│   ├── core/
│   │   └── supervisor.py
│   ├── experiment/
│   │   ├── logger.py
│   │   └── ablation.py
│   ├── main.py
│   └── __main__.py
│
├── pipelines/                     ← 应用层（待开发）
│   ├── research/
│   │   ├── pipeline.py            ← 总调度
│   │   ├── literature/
│   │   │   ├── fetcher.py         ← 5源并行检索
│   │   │   ├── reader.py          ← Claude 精读
│   │   │   └── dedup.py           ← 去重
│   │   ├── ideation/
│   │   │   ├── gap_analyzer.py    ← Gap 分析
│   │   │   ├── hypothesis.py      ← 假设生成
│   │   │   └── council.py         ← 可行性论证委员会
│   │   ├── experiment/
│   │   │   ├── coder.py           ← 代码生成
│   │   │   ├── executor.py        ← 沙箱执行
│   │   │   ├── parser.py          ← 结果解析
│   │   │   └── loop.py            ← 迭代控制
│   │   ├── writing/
│   │   │   ├── writer.py          ← 分节写作
│   │   │   └── references.py      ← BibTeX 生成
│   │   └── review/
│   │       └── reviewer.py        ← 多维审稿
│   └── development/               ← 项目开发流水线（规划中）
│
├── config/
│   ├── agents.yaml                ← Agent 能力档案（已实现）
│   └── experiment.yaml            ← 消融实验配置（已实现）
│
├── results/                       ← 实验日志（gitignored）
├── docs/
│   └── architecture.md            ← 本文档
├── README.md
├── requirements.txt
└── .env
```

---

## 7. 开发路线图

### 当前状态（v0.1）
- [x] MAGMA 核心框架
- [x] 4 个 Agent 接入（Claude CLI、Codex CLI、Qwen API、DeepSeek API）
- [x] 动态团队选择 + 角色协商
- [x] Supervisor 三阶段审核（一致性、幻觉检测、打回修改）
- [x] 实验日志 + 消融实验 runner
- [x] CLI 入口（`python -m magma`）

### 下一步（v0.2）Research Pipeline Phase 1
- [ ] `fetcher.py`：5 源并行文献检索
- [ ] `dedup.py`：去重 + 排序
- [ ] `reader.py`：Claude 精读生成知识库

### 后续（v0.3）
- [ ] Phase 2：Gap 分析 + 可行性论证委员会
- [ ] Phase 3：实验执行循环（含 GPU 监控）
- [ ] Phase 4：分节写作
- [ ] Phase 5：多维审稿

### 长期规划
- [ ] 能力档案自动更新（基于历史运行结果的贝叶斯更新）
- [ ] Development Pipeline（软件项目开发流水线）
- [ ] Web UI（实验结果可视化、流水线状态监控）
- [ ] 新 Agent 接入：GLM-5.1（待 API key）

---

## 8. 关键设计原则

1. **幻觉优先于效率**：宁可慢一点，也要保证输出可信。所有 Agent 输出都必须过 Supervisor 审核，单源声明必须标红。

2. **能力档案是先验不是定论**：系统对每个 Agent 的认知会随实际使用而更新。如果发现某个模型在某类任务上表现与预期不符，数据会纠正先验。

3. **按需组队，不浪费算力**：简单任务不动用全团队。Supervisor 基于任务类型和复杂度选择最小有效团队。

4. **断点可续**：每个阶段结束后写入磁盘。任何中途崩溃都可以从上一个检查点恢复，不浪费已有计算结果。

5. **可验证性优先**：在论文生成流水线中，Idea 必须通过可行性论证委员会才能进入实验阶段。失败的论证比失败的实验便宜得多。

6. **实验驱动迭代**：框架本身通过消融实验来优化。每一次多智能体 vs 单智能体的对比都是一次数据点，最终用数据说话。
