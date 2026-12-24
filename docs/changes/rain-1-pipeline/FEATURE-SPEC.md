# FEATURE-SPEC — rain-1-pipeline

- 状态：done
- 负责人：Rain
- 日期：2026-12-24
- 关联：PR #2（`edce6fb`）；模板来源 `rxs-agent-core/docs/changes/_TEMPLATE/`

## 目标

为结构化 PRD 提供 rain-1 契约：schema/版本/唯一 ID/依赖存在/类型匹配/无环校验（graphlib）与图派生，Markdown 与 JSON 成对输入输出一致的 `contract_sha256`。

## 非目标

- 不执行任务、不生成 TaskContract、不做授权或合规判定、不评分（`executed: false`，无 `score`）。
- 不替代 Harness LOOP v3.1.1 的控制/状态定义。

## 验收标准

| AC | 标准 | 验证方法 | 证据等级 |
|---|---|---|---|
| AC1 | rain-1 契约校验覆盖 pair/非法输入/失败契约/gate 为数据/缺失生命周期/未知版本/modes | `python -B tests/test_rain_contract.py` → 7 tests OK | E2 |
| AC2 | 既有 PRD 评分自测不回归 | `python -B scripts/prd_validate.py --self-test` → SELF-TEST PASS（16 cases） | E1 |
| AC3 | `--rain-1` 仅做结构与依赖校验 | `python -B scripts/prd_validate.py templates/rain-1-pipeline.json --rain-1 --json` → `verdict: PASS`、`executed: false`、无 `score` | E2 |
| AC4 | 图派生按依赖给出拓扑顺序与边 | `python -B scripts/graph_derive.py templates/rain-1-pipeline.json --rain-1` → `order: [read, count]`、`graph: [{from: read, to: count, type: depends_on}]` | E2 |
| AC5 | JSON/Markdown 成对输入结果一致 | `tests/test_rain_contract.py` 中 `test_pairs` 断言 `contract_sha256` 与 `order` 相同 | E2 |

## 约束与风险

- 仅结构校验：不保证业务需求正确，也不构成执行授权。
- 输入限制为单个 JSON 代码块/JSON 文件；未知版本返回错误而非空结果。
- 回滚：`git revert edce6fb`（或回退 PR #2）。
