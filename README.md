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

# 4. 只安装视频与社媒内容解析类（media-tools）
npx skills add https://github.com/lone-yu-cmd/PrizmRecommandSkills/tree/master/skills/media-tools

# 5. 安装单个指定 skill
npx skills add lone-yu-cmd/PrizmRecommandSkills --skill <skill-name>

# 6. 交互式勾选全仓安装（加 -y -g 可跳过提示并全局安装）
npx skills add lone-yu-cmd/PrizmRecommandSkills
```

### 方式 B：Claude Code `/plugin` 按套装安装

```bash
# 添加本仓库为插件市场
/plugin marketplace add lone-yu-cmd/PrizmRecommandSkills

# 按分类选择安装（可选：prompt-tools / code-quality / skill-tools / media-tools）
/plugin install prompt-tools@prizm-recommand-skills
/plugin install code-quality@prizm-recommand-skills
/plugin install skill-tools@prizm-recommand-skills
/plugin install media-tools@prizm-recommand-skills
```

---

## 分类目录总览

### 1. `skills/prompt-tools/` — Prompt 工程与需求澄清

| Skill | 目录 | 说明 |
|---|---|---|
| Prompt Scope | `skills/prompt-tools/prompt-scope/` | 动手前防误解与范围契约：高风险歧义/矛盾指令先查证并轻量澄清，复杂评审/调研输出可见 Scope Card、带证据结论、覆盖面与未检查项 |
| Prompt Rewrite | `skills/prompt-tools/prompt-rewrite/` | 显式提示词改写工坊：针对 `/prompt-rewrite` 或明确提交的草稿 Prompt 做根本歧义前置澄清、诊断与完整改写，通过结构化提问确认占位项并衔接执行 |

### 2. `skills/code-quality/` — 代码质量与缺陷审计

| Skill | 目录 | 说明 |
|---|---|---|
| Review Loop | `skills/code-quality/review-loop/` | 面向未提交工作区变更的独立多轮 Review-Fix 收敛闭环：基于 Claim Ledger 裁决、严重度预算与确定性 Gate 脚本退出，不触碰 git 提交/worktree |
| Fix and Commit Loop | `skills/code-quality/fix-and-commit-loop/` | 端到端「提问题→分析修复→多轮独立复扫→门禁保护本地 `git commit`」闭环：自动路由问题起步、未提交复扫与已提交/已推送后的干净树复查，仅 `PASS` 且 Git 预检通过时精准暂存提交，永不自动 `push` 或 `--amend` |
| Product Bug Audit | `skills/code-quality/product-bug-audit/` | 严格只读反查产品源码（可选只读运行态走查），按产品形态路由 8 个缺陷透镜并经独立反证去伪，产出支持冷扫与增量去重的结构化缺陷清单 |

### 3. `skills/skill-tools/` — Skill 研发与评测套件

| Skill | 目录 | 说明 |
|---|---|---|
| Skill Reviewer | `skills/skill-tools/skill-reviewer/` | 静态只读 Skill 设计意图与质量审计：内置只读 `static_checks.py`，先还原 Design Model（支持增量 Diff 防漂移），再按 19 维（前提可观测性、设计一致性、文档↔脚本/Eval 契约、兄弟边界与结构安全）输出分级报告 |
| Skill Optimizer | `skills/skill-tools/skill-optimizer/` | 面向已有 Skill 的故障根因修复、扩充章节/引用/脚本/子代理、渐进披露拆分与触发描述调优（统一 5 类原子动作与自包含校验） |
| Skill Auditor | `skills/skill-tools/skill-auditor/` | 行为级 Skill 评测：同回合对照基线跑 Eval、自动聚合 Pass Rate/Token/耗时均值与差值、盲测 A/B、静态 HTML 审阅页与触发率测量 |

### 4. `skills/media-tools/` — 视频与社媒内容解析

| Skill | 目录 | 说明 |
|---|---|---|
| Prizm Video Analyzer | `skills/media-tools/prizm-video-analyzer/` | 提取并总结 B 站、抖音、YouTube、小红书、TikTok 链接或本地视频的片内真实内容：优先字幕、无字幕音频 Whisper 转写，并抽帧校对画面术语 |
| Social Content Parser | `skills/media-tools/social-content-parser/` | 解析与归档 20+ 社媒及短视频平台公开分享链接（小红书、抖音作品/主页、B 站、X/Twitter 等），产出 `report.md`、`normalized.json`、`raw.json`、媒体与可选转写 |

---

## 各 Skill 详情与用法示例

### `prompt-tools`

#### `prompt-scope`
动手前防误解与范围契约门禁：简短清晰的低风险单步任务自动跳过（简短 ≠ 歧义）；遇到高风险歧义、矛盾约束或多候选指代时先只读查证再通过 1–3 个结构化决策题轻量澄清；复杂评审、审计、设计或规划任务输出 `执行说明 → Scope Card → Findings → 覆盖 → 未检查项`，支持「直接做」且不绕过不可逆安全门。

```text
/prompt-scope 检查一下 docs/modules/ 模块概览文档，设计是否合理、逻辑是否闭环、上下层是否呼应。
```

#### `prompt-rewrite`
将显式 `/prompt-rewrite <原稿>` 后的文本或带明确改写/交接意图的草稿 Prompt 改写为单一可直接执行的 Prompt（不依赖引号或完整度，命令后直接跟无引号问句或任务句同样视为原稿）：存在根本歧义、硬约束冲突或多候选指代不清时先交互澄清，清晰结构则输出 `原稿诊断 → 完整优化后 Prompt → 改动说明`，随即通过结构化提问确认 `[verify: ...]` 与补充项并继续执行（改写阶段不读仓库文件、防提示注入）。

```text
/prompt-rewrite 修复登录 bug。
/prompt-rewrite 帮我优化这个 prompt：修复登录 bug。
```

---

### `code-quality`

#### `review-loop`
基于 Claim Ledger 的多轮独立评审修复循环：只读 Reviewer 盲审并给出带证据 Claim，主代理按严重度预算裁决（`accepted` / `rejected` / `waived` / `backlog`）并自行修改，每轮运行项目验证命令并由确定性 Gate 脚本决定退出（`PASS` / `PASS_UNVERIFIED` / `VERIFICATION_FAILED` / `ALL_REJECTED` / `NEEDS_FIXES`），状态全部保存在临时目录中，不污染工作区。

```text
/review-loop
review loop 我这堆未提交的改动，拒绝意见要带证据
```

#### `fix-and-commit-loop`
免附带条件的端到端修复、多轮独立复扫与本地提交闭环：自动识别三种入口——① 带问题启动（先分析并最小修复，再针对原问题多轮独立复扫直到收敛）；② 工作区有未提交改动时直接复扫收敛；③ 上一轮已提交/推送导致工作区干净时自动定位最近提交范围（`HEAD~1..HEAD` 或指定基线）复查，发现漏网问题则修复并新增前向提交。内置只读 `git_guard.py` 隔离无关未提交 WIP 文件、拦截敏感文件与异常 Git 状态，仅当确定性门禁返回 `PASS` 且校验通过时才精准暂存并执行本地 `git commit`（`PASS_UNVERIFIED` 暂停确认，永不自动 `git push` 或 `--amend`）。

```text
/fix-and-commit-loop 订单取消接口在已退款状态还会重复扣减库存
/fix-and-commit-loop
```

#### `product-bug-audit`
严格只读的产品代码与设计缺陷主动反查：支持零前提全量体检与基于已知 Bug 的增量去重扫描，覆盖用户闭环断点、状态流转与并发竞争、数据归属与级联、鉴权与信任边界、外部边界韧性与冷启动等 8 个透镜，并内置独立反证去伪与严重度校准。

```text
/product-bug-audit 帮我全面反查一下当前系统有没有产品功能 bug 或设计缺陷
```

---

### `skill-tools`

#### `skill-reviewer`
针对单个 Skill 目录执行先还原 Design Model、再逐维审查的 19 维纯静态只读审计（前提可观测性、设计一致性与兄弟边界、文档↔脚本/Eval 契约对齐、体积、渐进披露、触发描述、引用与脚本健康、安全等）；内置零写入 `scripts/static_checks.py` 提供精确机械指标，并支持增量变更 Diff 防漂移审查。

```text
/skill-reviewer skills/my-skill
/skill-reviewer skills/my-skill 审一下最近的改动，看看有没有设计漂移
/skill-reviewer skills/my-skill 只看 premise-observability 和 description-triggering
```

#### `skill-optimizer`
基于真实运行故障或结构诉求对已有 Skill 进行增删改拆与触发调优，支持 `add-only`、`refactor-only`、`description-only`、`disclosure-only`、`diagnose-only` 等作用域锁，内置行预算计算、冲突处理与自包含验证。

```text
/skill-optimizer skills/my-skill "这次跑出来跳过了校验还绕了远路，帮我修一下"
/skill-optimizer skills/my-skill 只修 description 和断链，别改正文
```

#### `skill-auditor`
通过真实任务提示词在同回合对照基线运行、脚本化评分、统计 `mean ± stddev` 与增量差值，配合 `scripts/build_review.py` 生成单文件静态 HTML 审阅页，同时支持盲测 A/B 对比与 20 条近义负例触发率评测。

```text
/skill-auditor skills/my-skill
/skill-auditor skills/my-skill 比较一下新旧两版
/skill-auditor skills/my-skill 只测触发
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
