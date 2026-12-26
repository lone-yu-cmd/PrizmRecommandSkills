# PrizmRecommandSkills

精选公开 AI Agent Skills 合集，按功能分类存放于 [`skills/`](skills/) 下，兼容 Claude Code、Cursor、Gemini CLI 及 40+ Agent（通过 [skills.sh](https://skills.sh)），同时支持 **`npx skills add` 按分类子目录安装** 与 **Claude Code Marketplace（`.claude-plugin/marketplace.json`）按套装插件安装**。

---

## 安装方式

### 方式 A：`npx skills add`（支持按分类目录安装）

```bash
# 1. 只安装 Prompt 工程与需求澄清类（prompt-tools）
npx skills add https://github.com/lone-yu-cmd/PrizmRecommandSkills/tree/master/skills/prompt-tools

# 2. 只安装代码质量与缺陷审计类（code-quality）
npx skills add https://github.com/lone-yu-cmd/PrizmRecommandSkills/tree/master/skills/code-quality

# 3. 只安装 Skill 研发与评测套件（skill-tools）
npx skills add https://github.com/lone-yu-cmd/PrizmRecommandSkills/tree/master/skills/skill-tools

# 4. 只安装产品审美、设计理念评审与会话纠错沉淀类（design-tools）
npx skills add https://github.com/lone-yu-cmd/PrizmRecommandSkills/tree/master/skills/design-tools

# 5. 只安装视频与社媒内容解析类（media-tools）
npx skills add https://github.com/lone-yu-cmd/PrizmRecommandSkills/tree/master/skills/media-tools

# 6. 安装单个指定 skill
npx skills add lone-yu-cmd/PrizmRecommandSkills --skill <skill-name>

# 7. 交互式勾选全仓安装（加 -y -g 可跳过提示并全局安装）
npx skills add lone-yu-cmd/PrizmRecommandSkills
```

### 方式 B：Claude Code `/plugin` 按套装安装

```bash
# 添加本仓库为插件市场
/plugin marketplace add lone-yu-cmd/PrizmRecommandSkills

# 按分类选择安装（可选：prompt-tools / code-quality / skill-tools / design-tools / media-tools）
/plugin install prompt-tools@prizm-recommand-skills
/plugin install code-quality@prizm-recommand-skills
/plugin install skill-tools@prizm-recommand-skills
/plugin install design-tools@prizm-recommand-skills
/plugin install media-tools@prizm-recommand-skills
```

---

## 分类目录总览

### 1. `skills/prompt-tools/` — Prompt 工程与需求澄清

| Skill | 目录 | 说明 |
|---|---|---|
| Prompt Scope | `skills/prompt-tools/prompt-scope/` | 动手前意图挖掘与关联范围界定：快速只读查证并用 1–3 个结构化决策题化解高风险歧义，或对多对象任务做 1-hop 关联排查与精简范围契约，不产出独立改写 Prompt |
| Prompt Rewrite | `skills/prompt-tools/prompt-rewrite/` | 显式提示词改写与确认执行工坊：针对 `/prompt-rewrite` 或明确提交的草稿 Prompt 做歧义澄清、诊断与单份改写；当前会话允许最小只读查证但严禁未确认写入或偷跑，外部工具场景保持纯文本隔离 |

### 2. `skills/code-quality/` — 代码质量与缺陷审计

| Skill | 目录 | 说明 |
|---|---|---|
| Review Loop | `skills/code-quality/review-loop/` | 面向未提交工作区变更的独立多轮 Review-Fix 收敛闭环：按改动规模轻重分级（小改轻量单审 / 大改多视角并行 + 独立反证置信度 ≥80 + 终轮新鲜视角复核），支持 `file:line` 反证撤回与确定性 Gate 退出，不触碰 git 提交/worktree |
| Dev Commit Loop | `skills/code-quality/dev-commit-loop/` | 端到端「功能实现或 Bug 修复→弹性多轮独立复扫→门禁保护本地 `git commit`」闭环：自动路由任务/修复起步、未提交复扫与已提交/已推送后的干净树复查，保留核心红线（永不 `push`/`--amend`/提交密钥）并对小改减负、文档类无测可直提、脏文件重叠单次确认 |
| Product Bug Audit | `skills/code-quality/product-bug-audit/` | 严格只读启发式产品代码与结构缺陷反查：先盘点全量入口/模块覆盖分母并推导项目专属不变量，再以 6 个正交三段式启发方向（+ 开放 `domain-specific` 标签）分批扫查并经独立对抗式反证去伪，产出冷扫/增量去重结构化缺陷清单 |

### 3. `skills/skill-tools/` — Skill 研发与评测套件

| Skill | 目录 | 说明 |
|---|---|---|
| Skill Reviewer | `skills/skill-tools/skill-reviewer/` | 静态只读 Skill 规范与通用性审计：内置只读 `static_checks.py`，先还原含定位/适用范围的 Design Model（支持增量 Diff 防漂移），再按 19 维（前提可观测性、通用性/跨宿主防过拟合、文档↔脚本/Eval 契约与结构安全；6 项行文 lint 压在 `info/style`）输出分级报告 |
| Skill Optimizer | `skills/skill-tools/skill-optimizer/` | 面向已有 Skill 的优化与跨宿主行为评测闭环：统一 5 类原子动作（增/拆/改/删/修）与作用域锁，内置对照基线 Eval、聚合基准统计、盲测 A/B 对比、静态 HTML 审阅页与支持 `--router-cmd` 的跨宿主触发率测量 |

### 4. `skills/design-tools/` — 产品审美、设计理念评审与会话纠错沉淀

| Skill | 目录 | 说明 |
|---|---|---|
| Product Aesthetics | `skills/design-tools/product-aesthetics/` | 按产品场景选择审美与交互判断，支持九种模式、同条件对照及偏好校准 |
| Design Grill | `skills/design-tools/design-grill/` | 两阶段广义设计理念评审：先静默读取已有 Skill/产品/方案，通过 AI 预设候选理解 + 自由填写（不限题数）拷问作者真实意图，再基于原话与事实只读评审理念对齐、定位成立与评估/审查维度合理性 |
| Session Retro | `skills/design-tools/session-retro/` | 手动/显式调用的会话纠错沉淀：从当前会话提取用户纠正与有执行实证的返工，跟随软链核对真实路径（工作区外副本显式预警），单次确认后无历史兼容地就地改写原 Skill/文档，绝不新建复盘文件 |

### 5. `skills/media-tools/` — 视频与社媒内容解析

| Skill | 目录 | 说明 |
|---|---|---|
| Prizm Video Analyzer | `skills/media-tools/prizm-video-analyzer/` | 提取并总结 B 站、抖音、YouTube、小红书、TikTok 链接或本地视频的片内真实内容：优先字幕、无字幕音频 Whisper 转写，并抽帧校对画面术语 |
| Social Content Parser | `skills/media-tools/social-content-parser/` | 解析与归档 20+ 社媒及短视频平台公开分享链接（小红书、抖音作品/主页、B 站、X/Twitter 等），产出 `report.md`、`normalized.json`、`raw.json`、媒体与可选转写 |

---

## 各 Skill 详情与用法示例

### `prompt-tools`

#### `prompt-scope`
动手前意图挖掘与关联范围界定：简短清晰的低风险单步任务自动跳过（简短 ≠ 歧义）；遇到高风险歧义、矛盾约束或多候选指代时先只读查证再通过 1–3 个结构化决策题澄清；涉及多文件/跨层连带影响的任务围绕真实意图与隐含前提执行 1-hop 关联排查（含 Ripple-Scope 止损边界），输出 ≤10 行精简范围契约、带证据结论与覆盖/未检查项，支持「直接做」且不绕过不可逆安全门。

```text
/prompt-scope 检查一下 docs/modules/ 模块概览文档，设计是否合理、上下层是否呼应。
```

#### `prompt-rewrite`
将显式 `/prompt-rewrite <原稿>` 后的文本或带明确改写/交接意图的草稿 Prompt 改写为单一可审阅、可执行的 Prompt 契约：存在根本歧义、硬约束冲突或未决指代时先交互澄清，清晰结构则输出 `原稿诊断 → 完整优化后 Prompt → 改动说明`，随即通过结构化提问确认未决 `[verify: ...]` 与补充项并衔接执行。默认当前会话模式允许最小只读查证以消解仓库已知路径/事实，但严格守住「零未确认写入、零偷跑执行」红线；标明给外部工具（如 Cursor）使用时保持纯文本隔离。

```text
/prompt-rewrite 修复登录 bug。
/prompt-rewrite 帮我优化这段给 Cursor 用的 prompt：给后端加上请求日志中间件。
```

---

### `code-quality`

#### `review-loop`
面向未提交工作区变更的独立多轮评审修复闭环：按改动规模自动选择 `light`（单深度审稿人）或 `standard`（并行多视角审稿 + 独立对抗式 `≥80` 置信度验证器 + 多轮修复后单次新鲜视角终审），强制核对项目规范、1-hop 调用方与历史提交意图；支持主代理拿 `file:line` 反证发回 Reviewer/Verifier 复核撤回（`withdrawn_count`）而不误陷 `ALL_REJECTED`，由确定性 Gate 脚本输出最终结论，状态全部外置 `/tmp` 且绝不碰 git 提交或 worktree。

```text
/review-loop
review loop 我这堆未提交的改动，拒绝意见要带证据
```

#### `dev-commit-loop`
免附带条件的端到端实现/修复、弹性多轮独立复查与本地提交闭环：自动路由三种入口——① 带任意功能任务或 Bug 起步（按功能实现或缺陷修复双轨落地，再独立复扫直到收敛）；② 工作区有未提交改动时直接复扫收敛；③ 上一轮已提交/推送导致工作区干净时自动定位最近提交范围（`HEAD~1..HEAD` 或指定基线）复查并仅在发现真实缺陷时新增前向提交。内置只读 `git_guard.py` 死守核心红线（永不 `git push` / `--amend` / `--no-verify` / `git add -A` / 提交密钥 / 异常 Git 状态），同时按规模轻重分级减负：纯文档/注释类无测试命令审过即可提交，代码类无测试仍暂停确认，预存脏文件重叠则单次提示确认而非硬阻断。

```text
/dev-commit-loop 给报表 CLI 加上 --format csv 导出并补齐单测，审完直接本地提交
/dev-commit-loop 订单取消接口在已退款状态还会重复扣减库存
/dev-commit-loop
```

#### `product-bug-audit`
严格只读的启发式产品代码与结构缺陷主动反查（支持冷扫与基于已知 Bug/覆盖清单的增量去重）：先建立目标仓库全量入口与模块覆盖分母，并现场推导 3–5 条仓库专属核心不变量（Repo-Native Invariants）；随后以「核心拷问 + 代码追查手法 + 非穷举跨领域启发」三段式探针分批扫查 6 个正交方向（同时开放 `domain-specific:<slug>` 承接领域特有问题），最后经独立对抗式反证与置信度/严控 `Needs Verification` 门槛校准输出，零外部 Skill 耦合。

```text
/product-bug-audit 帮我全面反查一下当前系统有没有产品功能 bug 或设计缺陷
```

---

### `skill-tools`

#### `skill-reviewer`
针对单个 Skill 目录执行先还原 Design Model（含声明定位与适用边界）、再逐维审查的 19 维纯静态只读规范审计（前提可观测性、设计一致性与通用性/跨宿主防过拟合、文档↔脚本/Eval 契约对齐、体积、渐进披露、触发描述、引用与脚本健康、安全等；后 6 项行文 lint 统一压在 `info/style` 层）；内置零写入 `scripts/static_checks.py` 提供精确机械指标，并支持增量变更 Diff 防漂移审查。

```text
/skill-reviewer skills/my-skill
/skill-reviewer skills/my-skill 审一下最近的改动，看看有没有设计漂移或过拟合
/skill-reviewer skills/my-skill 只看 premise-observability 和 design-coherence
```

#### `skill-optimizer`
已有 Skill 的优化与行为评测一站式闭环：既支持基于运行故障或结构诉求的增/拆/改/删/修与作用域锁（`add-only`、`refactor-only`、`description-only`、`disclosure-only`、`diagnose-only`），也内置对照基线跑 Eval、脚本化评分与 `mean ± stddev` 基准聚合（`scripts/aggregate_benchmark.py`）、静态 HTML 审阅页（`scripts/build_review.py`）、盲测 A/B 对比（`agents/comparator.md` + `analyzer.md`）以及支持 `--router-cmd` 自定义路由器的跨宿主触发率测量（`scripts/run_trigger_eval.py`）。

```text
/skill-optimizer skills/my-skill "这次跑出来跳过了校验还绕了远路，帮我修一下"
/skill-optimizer skills/my-skill 只修 description 和断链，别改正文
/skill-optimizer skills/my-skill 跑个 eval 对照基线测一下，并生成审阅页
/skill-optimizer skills/my-skill 盲测比较一下新旧两版
/skill-optimizer skills/my-skill 只测触发准确率
```

---

### `design-tools`

#### `product-aesthetics`

```text
/product-aesthetics compare 比较同一任务在改版前后的工作台布局和操作成本
```

#### `design-grill`
面向已有 Skill、产品方案、PRD 或功能设计的两阶段设计理念拷问评审：先静默通读目标产物（暂不评判），再用不限题数的「AI 预设候选理解选项 + 自由填写」深度追问初衷、未说出口的疑虑、垂直/通用定位与核心取舍（对模糊回答最多二选一压测 1–2 轮，确未想清则显式记为「作者未决悬念 · 高风险」），随后严格引用原话与实际设计证据、区分事实与 `[推测]`，只读输出理念对齐、定位成立与评估/审查维度合理性评审（不设条数上限、实事求是不凑缺陷、零外部 Skill 耦合）。

```text
/design-grill skills/my-skill
帮我拷问一下 docs/prd-v2.md 的设计理念有没有歪、定位是不是太泛了
```

#### `session-retro`
手动或显式收尾调用的会话纠错沉淀助手（严格禁止任务中途因普通纠偏自动抢跑）：只基于本次会话实际发生的「用户显式纠正」与「有工具执行证据的文档/Skill 误导返工」，定位到本次读过的 Skill、项目文档或已有项目指令文件（`AGENTS.md`/`CLAUDE.md`），先跟随软链核验真实路径并对工作区外全局副本做覆盖风险提示，区分「规则本身过时直接无历史兼容整段重写」与「局部/项目条件防过拟合路由」，单次确认 `Before → After` 后直接就地落盘并做轻量一致性自检，绝不生成额外复盘文档、不改业务代码。

```text
/session-retro
把这次会话纠正的内容写回对应的 skill 和文档
```

---

### `media-tools`

#### `prizm-video-analyzer`
提取视频内真实口播与关键帧画面内容并输出结构化总结，拒绝凭标题猜测（需本机安装 `yt-dlp`、`ffmpeg`，无字幕转写需 `faster-whisper`）。

```text
帮我总结这个视频讲了什么：https://www.bilibili.com/video/BVxxxx
```

#### `social-content-parser`
对小红书、抖音（作品/主页）、B 站、X/Twitter 使用专用解析器，其余 20+ 平台走聚合回退，将公开分享链接归档为结构化本地内容包（`report.md`、`normalized.json`、`raw.json`、`media/` 及可选转写）。

```text
https://www.xiaohongshu.com/explore/xxxx 帮我解析这个链接的内容
```

---

## 添加新 Skill

1. 在对应分类目录下创建 skill 目录：`skills/<分类>/<skill-name>/`，目录内必须包含 `SKILL.md`
2. 将 `./skills/<分类>/<skill-name>` 加入 `.claude-plugin/marketplace.json` 对应插件分组的 `skills` 数组
3. 更新本 `README.md` 对应分类的概览表格与用法示例

## License

MIT
