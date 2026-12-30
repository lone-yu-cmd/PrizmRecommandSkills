# Skill Optimizer — Design Philosophy

## 1. 设计初衷与架构分层

`skill-optimizer` 解决的核心问题是：在一个自包含闭环中完成已有 Skill 的诊断、结构重构/扩展、规范修复与实证行为评测（基线对照、盲测 A/B、跨 Agent 触发准确率测量）。

- **编排层（`SKILL.md`）**：负责授权范围锁定、Phase 1 诊断与单次确认、Phase 2 落盘与结构/行为双重验收，以及直达评测模式路由。
- **按需方法论层（`references/`、`agents/`、`assets/`）**：承载改写准则、目录模式、新增清单、评测剧本、JSON Schema 与评审子角色提示词。
- **确定性评测脚本层（`scripts/aggregate_benchmark.py`、`scripts/build_review.py`、`scripts/run_trigger_eval.py`）**：纯标准库实现统计聚合、离线 HTML 评审页生成与跨宿主触发评测。

## 2. 核心理念与判断基准

- **证据优先与基线对照**：结构检查只能证明文本一致，唯有与 `old_skill`/`without_skill` 对照的真实运行才能证明行为变好；触发评测以 held-out 测试集为准，防止过拟合训练集。
- **执行异常绝不伪装成通过**：触发评测中进程启动失败、超时或解析崩溃必须显式记为错误并阻断误判，严禁静默折算为 `False` 导致负例假通过。
- **跨宿主与跨平台中立**：支持通用 `--router-cmd` 适配器与内置 CLI 适配器；在 Windows 下通过 `shutil.which` 解析真实可执行包装器、可靠回收超时进程树并严格使用 UTF-8 读写机器数据。

## 3. 不可放宽的边界

- **授权与确认边界**：严格遵守用户授权范围（如 `add-only`、`refactor-only`、`diagnose-only`）；未经明确确认严禁自动改动 frontmatter `description`。
- **Clean-slate 与反过拟合边界**：修改旧前提时做彻底重写，不在 Skill 正文保留变更历史或单次个案补丁；不把单一宿主/环境假设悄悄固化到通用 Skill。
- **诚实裁决边界**：未运行行为评测时只能给出 `STRUCTURAL PASS, BEHAVIOR UNVERIFIED`，不得冒称 `PASS`。

## 4. 迭代准入与维护流程

- **准入标准**：仅保留可泛化的优化方法、评测准确度加固与跨平台可靠性修复；修改脚本后必须跑通 `tests/test_aggregate_benchmark.py`、`tests/test_build_review.py` 与 `tests/test_run_trigger_eval.py`。
- **同步修订时机**：改前/改后先通读本文件；仅当工作流阶段、核心评判原则或红线变化时同步修订 `design.md`。
