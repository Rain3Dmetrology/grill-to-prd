# TODO — rain-1-pipeline

- 状态：done
- 更新日期：2026-12-24

## 已完成

- [x] `scripts/rain_contract.py`（graphlib 环检测、唯一 ID、缺失节点、类型匹配、版本校验）
- [x] `templates/rain-1.schema.json` + `rain-1-small` / `rain-1-pipeline` JSON/MD 样例
- [x] `prd_validate.py --rain-1` 与 `graph_derive.py --rain-1`
- [x] `tests/test_rain_contract.py`（7 tests OK）
- [x] PR #2 合并（`edce6fb`）

## 进行中

- 无

## 阻塞

- 无

## 下一步

1. 后续新增样例时保持 JSON/MD 成对并补测试。
2. 与 `rxs-agent-core/docs/changes/_TEMPLATE/` 保持字段口径一致。

## 证据

- `python -B tests/test_rain_contract.py` → Ran 7 tests ... OK
- `python -B scripts/prd_validate.py --self-test` → SELF-TEST PASS
- PR: https://github.com/Rain3Dmetrology/grill-to-prd/pull/2
