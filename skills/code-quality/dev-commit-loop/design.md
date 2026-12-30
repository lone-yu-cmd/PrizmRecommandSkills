# Dev Commit Loop — Design Philosophy

## 1. 设计初衷与架构分层

`dev-commit-loop` 解决的核心问题是：将「实现/修复 -> 独立多轮复扫 -> 可执行验证 -> 受门禁保护的本地提交」收束成一条零遗漏、无需重复口令的端到端交付链路。

- **编排层（`SKILL.md`）**：负责入口三模式路由（Mode A/B/C）、复杂度分档（`light`/`standard`）、反驳复核流转与阶段推进。
- **按需契约层（`references/review-and-ledger.md`、`references/gate-and-commit-contract.md`）**：承载评审提示词模板、账本结构、门禁优先级与无 Python 降级契约，避免日常上下文膨胀。
- **确定性门禁层（`scripts/gate_commit_loop.py`、`scripts/git_guard.py`）**：纯标准库脚本，以机器逻辑裁决循环收敛、提交放行与只读 Git 安全预检，不依赖模型主观自判。

## 2. 核心理念与判断基准

- **角色隔离优先于单视角自审**：评审层严格只读，主 Agent 负责修改与提交；争议误报必须通过带 `file:line` 反证的反驳复核确认，而非修改者单方面推翻。
- **确定性门禁高于模型直觉**：验证失败压过评审 `PASS`，硬性 Git 安全问题压过软确认，文档/纯注释改动与未验证代码改动区分处理。
- **按风险缩放仪式感**：小改动走 `light` 减少冗余轮次，高风险或大改动走 `standard` 多视角 + 独立核验 + Fresh-Eyes 终检。
- **跨平台零回归**：路径、换行与 UTF-8 机器输入在 Windows/macOS/Linux 上行为一致，不破坏既有 POSIX 路径与契约。

## 3. 不可放宽的边界

- **Git 安全红线**：严禁 `git push`、`git commit --amend`、`git reset --hard`、`git rebase`、`git clean`、`--no-verify`、`git add -A` / `git add .` 与 `git worktree add`。
- **数据边界**：所有循环状态外置 `$LOOP_DIR`，永不污染目标仓库；机器 JSON/状态文件严格 UTF-8 读写。
- **反过拟合原则**：不得将单次项目的目录约定、框架命令或偶发个案补丁硬编码进通用流程或门禁脚本。

## 4. 迭代准入与维护流程

- **准入标准**：仅保留可复用的契约缺陷修复、确定性门禁加固或跨平台/跨宿主兼容改进；每次修改脚本或契约后必须跑通 `scripts/test_dev_commit_loop.py`。
- **同步修订时机**：评审、优化或修改本 Skill 前后先通读本文件；仅当设计初衷、架构分层或硬性红线发生变化时同步修订 `design.md`。
