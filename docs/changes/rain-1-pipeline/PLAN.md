# PLAN — rain-1-pipeline

| 步骤 | 动作 | 依赖 | 验证命令 / 证据 | 回滚点 |
|---|---|---|---|---|
| 1 | 新增 `scripts/rain_contract.py`（schema/版本/唯一 ID/缺失节点/类型/环检测） | 无 | `python -B -c "import sys; sys.path.insert(0,'scripts'); import rain_contract"` | 删除文件 |
| 2 | 新增 `templates/rain-1.schema.json` 与 small/pipeline JSON+MD 样例 | 步骤 1 | 样例 `--rain-1` PASS | 删除模板 |
| 3 | 扩展 `prd_validate.py --rain-1` 与 `graph_derive.py --rain-1` | 步骤 1-2 | `prd_validate.py --self-test`、`graph_derive.py --rain-1` | 还原脚本 |
| 4 | 新增 `tests/test_rain_contract.py`（7 测试） | 步骤 1-3 | `python -B tests/test_rain_contract.py` | 删除测试 |
| 5 | 更新 README/SKILL 并提交 PR #2 | 步骤 1-4 | PR #2 合并 `edce6fb` | revert PR |

## 范围与授权

- 允许修改：`scripts/`、`templates/`、`tests/`、`README.md`、`SKILL.md`。
- 需要授权的动作：push 分支/开 PR/合并（已由用户授权并完成 PR #2 合并）。

## 风险与止损

- 触发停止：任何既有 `prd_validate.py` 自测失败或 `--rain-1` 对正常样例误报。
- 回退：revert 合并提交 `edce6fb`。
