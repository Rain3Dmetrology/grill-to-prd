# grill-to-PRD — 通用需求引导翻译官 / Universal Requirement Elicitation Translator

[English](#english) | [中文](#中文)

---

## English

Translate vague intent into structured PRDs. The core is not "writing docs" — it is **nailing down assumptions, acceptance gates, boundaries and priorities before any work starts**. Follows the Human-Machine Collaboration Loop Governance Spec v2.3.

**Domain-agnostic**: software development, product planning, market/business, tech/model selection, daily life — also serves as the requirement entry for expert teams.

### Quick Start (trigger examples)

| Scenario | One-liner |
|---|---|
| Tech selection | "Use grill-to-PRD to sort out my requirements & acceptance criteria for choosing [X]" |
| Market research | "Use grill-to-PRD to clarify the scope and acceptance gates of [research topic]" |
| Life decision | "Use grill-to-PRD to plan [task]: goal, boundary, what counts as success" |

Routing: complex → **Deep mode** (multi-round grilling → frontier-empty proof → PRD); simple → **Fast mode** (3-5 lettered options → slim PRD); oversized task → **wayfinder planning** first. Output is always dual-form: `prd-*.md` + `prd-*.json`.

### Three-Stage Architecture (aligned with mattpocock/skills)

```
wayfinder (planner)   oversized fuzzy task → decision-ticket map → solve ticket by ticket
grilling (interviewer) multi-round frontier design tree: full frontier + recommended answers; stops only when frontier is empty
to-spec (synthesizer) one-shot synthesis (no interviewing) → PRD with LONG stories + execution/verification decisions + acceptance mount points
grill-to-PRD = unified entry + governance glue (B1-B7 ledger / G1-G3 gates / E0-E3 evidence grading / dual-form output)
```

### Modes + Domain Adapters

| Mode | For | Kernel |
|---|---|---|
| **Deep mode** | high-stakes/multi-decision/irreversible choices | grilling design tree + round gate (frontier-empty proof) + user-consensus gate + ADR/glossary trail |
| **Fast mode** | quick scope+acceptance freeze, minimal interaction | Lettered Options ("1A,2C,3B" batch) + MoSCoW light priority |
| **wayfinder** | task exceeds one session | destination → frontier mapping → decision-ticket map → per-ticket solving |
| **Domain adapters** | fact-dense domains | `references/domain-adapters.md` injects adapters (**6 built-in**: codebase / HF models / market / patent / business-model / daily-life) |

> Deep/Fast grade the **interview intensity**, not the domain; domain differences go through adapters.

### Key Capabilities (v0.3.2)

- **Programmatic PRD validation gate (v0.3.2)**: `scripts/prd_validate.py` (zero-dependency) — 4-dimension checks (measurable goals / boundary clarity / test seams / tech compliance) + 0-100 scoring + fix instructions; only scores ≥80 flow downstream; tech compliance defaults to WARN, `--compliance-strict` upgrades to HARD-FAIL blocking gate
- **Agent-facing triple modules (v0.3.2)**: `prd-schema.json` adds `data_objects` (entity dictionary + state machine) / `pipeline_constraints` (pipeline topology) / `error_personality` (exception fallback personality) — lets downstream research/architecture agents unambiguously consume requirement structure, priority and pipeline constraints (opt-in)
- **Layered embedded governance (v0.3.1)**: stable core verbatim / frequently-evolving clauses summarized / stage-specific rules delegated downstream
- **Three Hard Rules on question quality**: No Vague Metrics / Problem Before Solution / INVEST Stories
- **Priority frameworks**: MoSCoW / RICE / ICE / Kano + Hybrid combo; per-US priority + trade-off adjudication table
- **PRD structure**: 11 sections (prd-master aligned) + BDD Given-When-Then / Checklist dual acceptance format
- **Decision trail**: ADR requires ≥2 alternatives (Alternatives Required) + requirements traceability matrix REQ→Design→Impl→Tests
- **Acceptance mount points** (seams generalized): code=test seam / market=cross-validated data sources / life=key checkpoints
- **Guards & linting**: vibeguard three-layer guards + learn loop + `truncation_lint.py` truncation lint

### Output

- Dual form: `prd-[name].md` (narrative) + `prd-[name].json` (structured, schema in `templates/prd-schema.json`)
- Layered: flat list (facts) / graph (relations via zero-dependency `scripts/graph_derive.py`)
- Ledger: `ledger.md` + `ledger.json`
- Downstream: dev scenarios can continue with to-tickets; research scenarios feed expert-team parameter cards

### Install

```powershell
# One-click install into WorkBuddy skill dir (~/.workbuddy/skills/grill-to-prd)
powershell -ExecutionPolicy Bypass -File .\install.ps1
# Custom target:
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target "<your-skills-dir>"
```

Atomic replace (temp dir + atomic rename + rollback). Version-drift printout on every install; re-run install.ps1 after upgrades. Or copy the folder manually — scripts use relative paths (platform-neutral).

### Maintenance Contract

Two external living documents require manual sync after their bumps: ① Governance Spec v2.3 (re-check §0 embedded anchors), ② mattpocock/skills upstream (re-evaluate porting). Version bump without L-review or user confirmation is forbidden.

### License

MIT. Third-party attribution in `NOTICE.md`. Zero runtime dependencies (Python stdlib only).

---

## 中文

把模糊意图翻译成结构化 PRD。核心不是写文档，而是**动手前把话说透、把假设暴露、把验收门钉死、把边界收敛、把优先级排清**。遵守《人机协作 Loop 治理规范》v2.3。

**通用定位**：**域无关**的需求引导引擎——软件开发、产品规划、市场商业、技术/模型选型、日常生活任意场景，也可作为专家/专家团的需求入口。

### 30 秒上手（触发示例）

| 场景 | 一句话触发 |
|---|---|
| 技术选型 | "用 grill-to-PRD 梳理一下我选 [X] 方案的需求与验收标准" |
| 市场调研 | "帮我用 grill-to-PRD 把 [调研主题] 的需求边界和验收门理清楚" |
| 生活决策 | "用 grill-to-PRD 帮我规划 [事项]，要目标、边界、怎么算成功" |

触发后自动路由：复杂任务走**深度模式**（多轮追问 → frontier 空证明 → PRD），简单任务走**快速模式**（3-5 问字母选项 → 精简 PRD），超长任务先走 **wayfinder 规划**。产出均为 `prd-*.md` + `prd-*.json` 双形态。

### 三段式架构（对齐 mattpocock/skills）

```
wayfinder（规划器 · 域无关）  大型模糊任务 → 决策票据地图 → 逐票据解决（超长任务入口）
grilling（追问器 · 域无关）   多轮 frontier 设计树：整前沿+推荐答案+重算，frontier 空才停
to-spec（合成器 · 域无关）    单次合成（不追问）→ PRD：LONG stories + 执行/验证决策 + 验收挂载点
grill-to-PRD = 统一入口 + 治理胶水（B1-B7 台账 / G1-G3 验收门 / E0-E3 证据分级 / 双形态输出）
```

### 双模式 + 领域适配层

| 模式 | 场景 | 内核 |
|---|---|---|
| **深度模式** | 深度/高风险/多决策/需沉淀不可逆抉择 | grilling 多轮设计树 + **轮次门禁（frontier 空证明）+ 用户共识确认门** + 决策留痕（ADR + 术语表） |
| **快速模式** | 快速固化需求边界+验收标准、最小交互 | Lettered Options（1A,2C,3B 批量）+ MoSCoW 轻量优先级 |
| **wayfinder 规划** | 任务超一个会话 | 目的地→测绘前沿→决策票据地图→逐票据解决（本地 markdown tracker 轻量落地） |
| **领域适配层** | 特定领域事实密集 | `references/domain-adapters.md` 注入适配器（**6 个内置**：代码库/HF 模型/市场/专利/商业模式/日常生活） |

> 深度/快速是**追问强度分级**，与领域无关；领域差异一律走适配层。

### 核心能力（v0.3.2）

- **程序化 PRD 校验门禁（v0.3.2）**：`scripts/prd_validate.py`（零依赖）——四维检查（目标可量化性/边界清晰度/测试缝隙/技术合规性）+ 0-100 评分 + 修复指令；评分 ≥80 才流转下游；技术合规性默认 WARN，`--compliance-strict` 升级 HARD-FAIL 硬门禁
- **面向 Agent 三模块（v0.3.2）**：`prd-schema.json` 增 `data_objects`（实体数据字典+状态机）/ `pipeline_constraints`（Pipeline 拓扑约束）/ `error_personality`（异常降级人格）——供下游调研/架构 Agent 无歧义消费需求结构关系、优先级与 pipeline 约束（按需追加）
- **分层内嵌治理（v0.3.1）**：稳定内核逐字内嵌 / 高频演进条款摘要 / 阶段专属机制由下游承担（防范围蔓延）
- **追问质量三 Hard Rules**：No Vague Metrics（可量化）/ Problem Before Solution（先问题后方案）/ INVEST Stories
- **优先级框架**：MoSCoW / RICE / ICE / Kano + Hybrid 组合法；per-US 优先级 + 取舍裁决表
- **PRD 结构**：11 节（对齐 prd-master）+ BDD Given-When-Then/Checklist 验收双格式
- **决策留痕**：ADR 强制 ≥2 备选方案 + 需求追踪矩阵 REQ→Design→Impl→Tests
- **验收挂载点**（seams 推广）：代码=测试缝隙 / 市场=数据源交叉验证点 / 生活=关键检查点
- **守卫与机检**：vibeguard 三层守卫 + learn 闭环 + `truncation_lint.py` 截断机检

### 输出

- 双形态：`prd-[name].md`（叙事）+ `prd-[name].json`（结构，schema 见 `templates/prd-schema.json`）
- 分层：flat list（事实）/ graph（关系，`scripts/graph_derive.py` 零依赖派生）
- 台账：`ledger.md` + `ledger.json`
- 下游：开发场景可续 to-tickets；调研场景作为专家团任务卡/参数卡输入

### 安装

```powershell
# 一键安装到 WorkBuddy 技能目录（~/.workbuddy/skills/grill-to-prd）
powershell -ExecutionPolicy Bypass -File .\install.ps1
# 自定义目标：
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Target "<你的技能目录>"
```

原子替换（临时目录 + 原子改名 + 失败回滚）。每次安装打印版本漂移提示；升级后重跑 install.ps1 即同步。也可手动复制目录——脚本相对路径调用，平台无关。

### 维护契约

两个外部活文档 bump 后须手动同步：① 《治理规范》v2.3（复核 §0 内嵌锚点）；② mattpocock/skills 上游（评估是否重新移植）。未经 L 复盘或用户确认不 bump 版本。

### 许可证

MIT，第三方 attribution 见 `NOTICE.md`。零运行时依赖（脚本仅 Python 标准库）。

## rain-1

可选的结构检查（Python 3.9+）。从仓库根运行以下命令。

~~~sh
python -B scripts/prd_validate.py --rain-1 templates/rain-1-small.json templates/rain-1-pipeline.md --json
python -B scripts/graph_derive.py --rain-1 templates/rain-1-pipeline.json
python -B tests/test_rain_contract.py
~~~

- 小任务使用 [JSON](templates/rain-1-small.json) 或 [Markdown](templates/rain-1-small.md)。至少一个验收项，非目标可为空，不强制补问题。
- 有依赖或状态变化时使用 [流水线 JSON](templates/rain-1-pipeline.json) 或 [Markdown](templates/rain-1-pipeline.md)。声明对象、转移、来源、权限、预算、停止与回滚。各节点引用前置节点，前置输出须与当前输入一致。
- [结构定义](templates/rain-1.schema.json) 使用 Draft 2020-12。Markdown 只认一个独立的波浪线 JSON 块。两端均拒绝重名字段、无效标识、悬空或重复依赖、环和接口类型不匹配。结构之外的依赖规则由本地解析器检查。更新结构文件须复核解析器和摘要。
- 输出提供同一份规范化内容摘要与拓扑顺序。图工具仅输出 JSON，flat 为验收项，graph 为从前置节点到依赖方的边。退出码 0 为结构通过，1 为输入未通过，2 为选项错误。验收命令只作为文本保留，不检查其业务可行性或自动执行。
- 无此选项时继续使用旧版评分与合规流程。不能组合 --rain-1 与 --threshold、--compliance-strict 或 --self-test。需要正式评分或合规审核时使用完整旧格式，结构通过不构成上线许可。

## PRD 1.0 只读检查 / Read-only PRD 1.0 views

```sh
python scripts/prd_validate.py --prd-1 templates/sample-visual-backbone.json
python scripts/graph_derive.py --prd-1 templates/market-sample-memory-tools.json --mode both
python -m unittest discover -s tests -v
```

显式写全 `--prd-1`，每次传入一个 UTF-8 JSON 文件。两条命令共用仓库锁定的
`templates/prd-schema.json`，校验标识唯一性、追踪引用、关系端点与
`depends_on` 环。声明 `ready_for_plan` 时阻断问题须已回答，且 `user_confirmation.consensus_confirmed` 必须为 true。
每个阻断问题还须通过唯一的 `locked_by` 指向同题唯一的 `accepted` 决定。负责人必须一致，
`user_confirmed` 为 true，选择和理由非空。提供非空选项列表时，选择须在列表中。
问题或决定涉及 `contradicts` 时先解决冲突。1.0 无法表达 external 决定负责人，
有此类阻断问题时保留草案，不能代签。已有就绪文档若只标 answered，须补齐上述依据。
这些检查只核对文档内部一致性，不核实外部证据，也不授予执行权限。
人工验收属于 closure，已接受的 ADR 至少列出两个不同的非空备选。
`flat` 保留原验收项，平面视图另提供按 ID 查找原始条目的 `entities`，`graph` 仅返回显式关系。`entity_paths` 记录实体在原稿中的路径，便于区分功能与非功能需求。
状态迁移只能引用同一数据对象内声明的状态，状态名不得为空或重复。扩展对象不参与标识解析。
如修改 schema，请同步复核适配器支持的关键字、测试与摘要。

`status` 来自原稿，不授予批准或执行权限。退出 0 仅表示结构通过，
1 表示输入或结构错误，2 表示参数错误。旧版质量评分、严格检查及
`--rain-1` 保持独立。视觉草案的结构通过，旧评分仍为 65/80，质量检查失败。

Use the full flag for one JSON document. Both readers return the same contract digest
and acceptance IDs. The graph reader adds authored views only. Structure checks do
not score, approve or execute a PRD. Run the default validator separately for scoring.

### Opt-in schema 1.0 review

Run `python scripts/prd_validate.py spec.json --review-1 --compliance-strict`.
Use this profile for a three-stage review. For small tasks use the existing
`--rain-1` contract. The default scoring and structure-only `--prd-1` commands
remain unchanged. Add the following object under `extensions.review` and
replace the example references and commands with project-specific ones.

```json
{
  "gates": [
    {"id":"G1","mount_point":"ACC-1","acceptance_command":"python check.py unit"},
    {"id":"G2","mount_point":"ACC-2","acceptance_command":"python check.py integration"},
    {"id":"G3","mount_point":"ACC-3","acceptance_command":"python check.py device"}
  ],
  "trusted_domains": ["example.org"]
}
```

The three ordered gates must reference distinct acceptance IDs. The optional
domain list declares review scope only. Listing a parent domain includes its
subdomains; listing a subdomain does not include its parent. A single-label
internal host is allowed only by an exact entry and is never treated as a
suffix. Built-in default domains remain allowed. The validator checks the
original contract before scoring an in-memory view. Compliance scanning is a
conservative static heuristic over JSON string values and explicit structured
network fields such as `host`, `hostname`, `endpoint`, `server`, `url`,
`api_url` and `base_url`. Structured network fields apply only to their direct
string or string-list values and do not recursively mark nested objects as
network destinations. Separators inside a direct value are scanned as multiple
targets. Bracketed IPv6 literals in those fields retain their brackets while
an optional port is removed, so `[2001:db8::1]:8080` is checked as a host.
Status words such as `none`, `disabled`, `unknown` and `true` are not hosts.
The top-level PRD `domain` field remains the business domain. A root or nested
`domain` value is treated as a network target only when its value looks like a
domain, IP address or URL, so ordinary labels such as `computer-vision` are not
reported. Loopback and unspecified addresses remain local.

General wording such as "use" or "调用" recognizes common service TLDs, valid
IP literals and punycode hosts. It suppresses common file or format context and
an uppercase `.app` bundle name immediately followed by a launch phrase, so
ordinary technical names, version numbers and local files are not services.
Because this is a heuristic, an ambiguous real TLD under a weak verb can still
be reported; use an explicit network field, a URL, or a trusted-domain entry
when the reference is intentional. `trusted_domains` accepts domain names,
exact IP literals and canonical CIDR ranges, so a private device network can be
allowed explicitly. The heuristic is not exhaustive network authorization or
proof that an unlisted destination cannot be reached. A score below 80 or any
FAIL or HARD-FAIL finding returns 1. Exit 0 does not execute commands, authorize
services, change draft status, or verify the underlying evidence. The JSON
result carries the original contract digest after structural validation.
Invalid flag combinations return 2.
