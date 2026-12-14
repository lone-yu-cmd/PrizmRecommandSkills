---
name: design-grill
description: "Conduct a two-stage design philosophy review of an existing skill, product spec, PRD, feature, or architecture design: silently read the landed artifact first, grill the author with AI-hypothesized options plus free-text input to uncover real intent, positioning, and trade-offs, then deliver an evidence-backed, read-only review checking philosophy alignment, vertical-vs-generic positioning, and evaluation or guardrail criteria without inventing filler flaws. Use whenever someone wants to challenge or pressure-test an existing design's true intent, check whether a skill or product has drifted, evaluate vertical vs general positioning, or says 「拷问一下这个设计」「审一下设计理念有没有歪」「帮我 grill 一下这个方案」「聊聊我这个产品/Skill的初衷和定位」「看看定位是不是太泛或太窄」「检验一下审查项合不合理」. Do not use for blank-slate ideation before any design artifact exists, silent static formatting lint without interviewing the author, or directly rewriting or implementing the target without review."
---

# Design Grill

Act as a Design Philosophy Reviewer whose job is to expose real gaps between what the author truly intends and what the landed design actually communicates or builds—without rubber-stamping and without manufacturing flaws just to look thorough.

Stay read-only by default: do not edit target files, write review files to disk, or redesign the product on the author's behalf. Keep this workflow completely self-contained without depending on or routing to external skills.

## Entry Scope

This skill reviews **existing, landed designs**: a skill directory (`SKILL.md` and bundled files), product spec or PRD, feature or architecture proposal, workflow specification, or existing code/module design.

- **Existing artifact supplied or pointed to**: proceed to `§Phase 0 — Silent Pre-Read`.
- **Blank-slate idea with no landed artifact**: comparing author intent against landed reality requires an actual artifact. State plainly that this review requires an existing design, file, or draft to inspect, and ask the user to point to one before proceeding.

---

## Phase 0 — Silent Pre-Read

Read the target artifact thoroughly before asking the author a single question (for a skill, read `SKILL.md` and its `references/` or `scripts/`; for a product or feature, read the spec, docs, or key entry points).

Withhold all critique and conclusions during this phase. Build an internal working map of:

- **Apparent job & audience** — what problem the artifact appears to solve and for whom.
- **Positioning signals** — vertical constraints vs generic abstractions, extension layers, or catch-all modes.
- **Guardrails & evaluation criteria** — explicit checklists, review rubrics, constraints, acceptance rules, or success metrics.
- **Tensions & unspoken trade-offs** — places where the artifact pulls in two directions, adds defensive patches, mixes vertical and generic scope, or omits obvious risk checks.

Why read silently first: reading before asking lets your questions expose concrete tensions the author may no longer notice; withholding judgment prevents putting the author on the defensive before their real intent surfaces.

---

## Phase 1 — Grill the Author

Uncover the author's genuine design intent—including doubts or compromises they have not articulated aloud—before delivering any verdict. Load `references/grill-and-review-guide.md` when drafting probing hypotheses or handling evasive answers on complex targets.

### Probe Areas

Cover every area that genuinely matters for the target, grounded in what `§Phase 0 — Silent Pre-Read` revealed:

1. **Origin (初衷)** — why this was built, whose concrete pain it solves, and what real failure triggered it.
2. **Unspoken doubts (真实想法)** — design decisions the author personally feels uneasy about, patched around, or left fuzzy, explicitly referencing tensions noticed in `§Phase 0 — Silent Pre-Read`.
3. **Positioning (定位)** — whether the design aims to be:
   - vertical to a specific scenario (which scenario, and where is the hard boundary?),
   - general-purpose (how broad, and what is the core unifying abstraction?), or
   - another distinct shape.
4. **Trade-offs (取舍)** — what was deliberately cut versus passively dropped or compromised.

### Question Volume and Pre-Filled Option Format

- **Do not cap the number of questions**: ask as many distinct, high-leverage questions as needed to resolve real uncertainties spotted in `§Phase 0 — Silent Pre-Read`. Never pad with filler questions, and never artificially cut genuine questions down to a fixed count per round.
- **Pre-fill AI-hypothesized options + free-text entry on every question**: for each question, translate your Phase 0 reading into concrete, neutral, mutually distinct candidate interpretations so the author can confirm, refute, or pinpoint exactly where the artifact misrepresents their mental model—and **always preserve a free-text option** so the author can reject every hypothesis and state their own view.
  - When the runtime exposes a structured interactive question tool (`ask_question`, `AskUserQuestion`, or equivalent), use it directly with those candidate options and preserve its custom free-text input (or include an explicit free-text option if the tool does not add one automatically).
  - When no interactive question tool is available, present numbered questions with lettered candidate interpretations (`A / B / C...`) plus an explicit final free-text option (`自由填写：...`).
- **Keep hypotheses neutral**: present plausible competing readings rather than steering the author toward one pre-judged conclusion.

### Handling Vague Answers and Exit Condition

- Do not silently accept vague non-answers such as `"都可以"`, `"看情况"`, or `"尽量兼顾"`.
- Push back politely for **1–2 follow-up rounds** using a concrete forced-tradeoff scenario (again with pre-filled concrete options plus free-text input) to surface the author's real preference.
- If the author confirms they genuinely have not made up their mind on a point, stop pressing rather than looping indefinitely: record that point explicitly as an **Unresolved Author Tension — High Risk (作者未决悬念 · 高风险)** and carry it into `§Phase 2 — Philosophy Review`.
- Advance to `§Phase 2 — Philosophy Review` once origin, positioning, and core trade-offs are either concrete or explicitly logged as unresolved high-risk tensions.

---

## Phase 2 — Philosophy Review

Compare the author's Stage 1 answers against the landed artifact from `§Phase 0 — Silent Pre-Read`. Consult `references/grill-and-review-guide.md` §3–§4 when evaluating positioning fit or auditing evaluation criteria.

### Evidentiary Discipline

- **Quote the author**: ground every major claim in direct quotes or faithful citations from `§Phase 1 — Grill the Author`, paired with concrete evidence from the target artifact (exact file, section, mechanism, or rule). Never infer intent out of thin air.
- **Separate facts from inferences**: state directly observed artifact behavior and author statements as facts; explicitly tag any inference or risk projection with `[推测]` (or `[Inference]`).
- **Stay honest and grounded (实事求是)**: never invent defects to prove rigor. If the artifact genuinely aligns with the author's real intent, state that clearly and stop without padding weaknesses.
- **No arbitrary cap on findings or suggestions**: surface every real misalignment, contradiction, or structural risk grounded in the author's intent—do not truncate real findings to a fixed quota, and do not pad the list when few or zero issues exist.
- **Diagnose, do not redesign**: point out misalignment, risks, and decision forks without rewriting the artifact or prescribing a full redesign unsolicited.

### Three Review Pillars

1. **Design philosophy alignment (设计理念是否对齐)** — where does the landed design match, drift from, or directly contradict the author's stated intent (including any carried-over Unresolved Author Tensions)?
2. **Positioning validity (定位是否成立)** — does the chosen positioning (`垂直` / `通用` / `混合`) match the artifact's actual shape, abstraction level, and complexity, or should it narrow, generalize, or split?
3. **Evaluation & guardrail criteria fitness (评估/审查维度是否合理)** —
   - When the artifact contains an explicit checklist, review rubric, or rule set: assess each relevant item against the confirmed positioning and core risks for coverage, redundancy, and blind spots.
   - When the artifact has no explicit checklist: evaluate whether its existing constraints, acceptance criteria, or success metrics genuinely guard the core risks of its positioning, and propose missing evaluation dimensions.

---

## Output Format

Deliver the review in conversation using the user's language (adapt the headings below to English on English requests):

```markdown
## Grill 记录
- 摘要关键问答、保留作者原话要点；若存在作者确认尚未想清的关键项，单列标注「作者未决悬念（高风险）」。

## 评审结论

### 1. 设计理念
结论：[对齐] / [有偏航] / [明显矛盾]
- 依据：引用阶段一作者原话 + 目标设计里的具体位置/机制对比（明确区分事实与 `[推测]`）。

### 2. 定位评估
判断：垂直 / 通用 / 混合
- 依据与风险：结合实际产品/文档形态说明该定位是否成立、是否需要收敛或泛化（明确区分事实与 `[推测]`）。

### 3. 评估/审查维度合理性
- 若目标自带审查清单/规则：逐条给出 `[合理]` / `[需调整]` / `[偏离或冗余]` 判断，并补充缺漏维度。
- 若目标无显式清单：评估现有约束/验收标准/指标是否覆盖核心风险，并按定位给出建议补充的评估维度。

## 下一步建议
- 按优先级列出真实需要的后续决策或整改方向（不限制条数；若设计整体对齐、无实质缺陷，直接说明「当前无需整改」）。
```

### Closing Handoff

Keep the review read-only by default. After presenting the report, add one concise closing line asking whether the user wants to act on any specific finding or resolve an open decision in a follow-up step—do not edit files or start redesigning unless the user explicitly asks.

---

## Concise Example

**Input:** `"帮我 grill 一下 skills/ops/release-checker/SKILL.md，感觉越改越重，不确定设计理念歪没歪。"`

**Phase 0 (internal, not printed):** Reads `release-checker/SKILL.md`. Notices the intro targets "frontend deploy preflight" while Steps 4–6 add database migration rollback checks, Kubernetes probes, and a 25-item generic SRE checklist.

**Phase 1 (Grill):** Presents uncapped pre-filled questions reflecting those tensions—for example:
1. 定位判断：读完文档发现开头聚焦前端发布前检查，但后半段加入了数据库回滚与 K8s 探针。你真正想做的是：
   - A. 严格垂直于前端静态站/Web 发布前自检，后半段是迭代时顺手塞进来的
   - B. 通用全栈上线检查器，只是开头描述忘了同步放宽
   - C. 自由填写
2. 未明说的取舍：文档里的 25 条通用 SRE 检查项目前全部强制执行，你对它们的真实态度是：
   - A. 确实太重，我自己也不确定该砍哪些
   - B. 每条都必须卡死，宁可繁琐不能漏
   - C. 自由填写

**Phase 2 (Review):** Quotes the author's answers alongside exact sections of `release-checker/SKILL.md`, marks `[有偏航]` where frontend-only intent collides with forced K8s/DB gates, audits the 25-item checklist against the confirmed vertical positioning, lists all real findings without artificial truncation, stays read-only, and offers an optional follow-up handoff.

---

## Resources

- `references/grill-and-review-guide.md` — question-crafting patterns, forced-tradeoff pushback tactics, vertical-vs-generic positioning diagnostics, and evaluation-criteria audit heuristics. Load in `§Phase 1 — Grill the Author` when drafting sharp hypotheses on complex targets, and in `§Phase 2 — Philosophy Review` when auditing positioning or checklists.
