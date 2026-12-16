# Grill and Review Guide

Practical heuristics for `design-grill` during `§Phase 1 — Grill the Author` and `§Phase 2 — Philosophy Review`.

## 1. Turning Phase 0 Observations into Pre-Filled Options

Good pre-filled options surface the gap between what the artifact *says* and what the author *meant*.

- **Anchor options in observable tension**: instead of abstract choices (`"你想做垂直还是通用？"`), mirror the exact split seen in the artifact (`"A. 只服务单人本地脚手架（把多团队权限模块砍掉） / B. 面向团队协作平台（当前单人假设已过时，需重写定位）"`).
- **Avoid loaded framing**: make each hypothesis sound like a coherent, respectable design stance so the author chooses honestly rather than picking the "flattering" answer. When invoking a structured user-questioning tool, omit `(Recommended)` or similar preference tags.
- **Keep options mutually distinguishable**: if two options lead to the exact same review conclusion, merge them.
- **Always preserve free text**: never force a closed multiple-choice box without an explicit custom-input escape hatch. The highest-signal insights often appear when the author rejects all hypotheses and writes their own sentence.

## 2. Forced-Tradeoff & Premise Pushback (1–2 Rounds Max)

When the author replies `"都可以"`, `"看情况"`, or `"两个场景都想支持"`, test the boundary with a concrete conflict:

- **Cost test**: `"如果保留 X 会让核心用户在主流程里多花两倍时间配置，你愿意牺牲简洁性保 X，还是砍掉 X 保主流程？"`
- **Exclusion test**: `"哪种典型用户来用这个东西时，你会明确告诉他『这不是给你的』？"`
- **Priority test**: `"当规则 A（严格把关）和规则 B（快速交付）撞车时，谁让步？"`

Stop after 1–2 pushbacks on the same topic. If the author says they genuinely have not decided yet, accept that answer respectfully and log it under **作者未决悬念（高风险）**—indecision at the foundation is itself a critical design finding.

When the author gives a **decisive answer whose underlying premise looks fragile**, run **1 round** of **Premise counterexample test**:

- Present one concrete failure scenario, conflicting system/user constraint, or prohibitive hidden cost where the premise breaks (e.g., `"如果线上 P0 故障时审批人 15 分钟未回邮件，一线值班只能绕开工具手工操作——你接受这种旁路风险，还是认为该前提需要分级？"`).
- **Counterexample validity bar**: only challenge a premise when you can name a specific failure path, logical contradiction, or unsustainable cost. Never push back on vague personal preference (`"我觉得用户可能不喜欢"`).
- If the author still stands by the premise after seeing the counterexample, stop pressing and carry the unresolved counterexample into `§Phase 2 — Philosophy Review` tagged `[推测]`.

## 3. Positioning Diagnostics

Judge positioning by comparing stated intent against landed complexity and trade-offs.

### Default Scope-Breadth Axis (Vertical vs Generic vs Hybrid)

Use this diagnostic when scope breadth is the central tension:

| Signal in Artifact | Vertical Intent | Generic Intent |
|---|---|---|
| Hard-coded domain jargon, narrow assumptions | Aligned | Drift: abstraction leaks specific assumptions |
| Plugin/adapter layers, "works for any X" toggles | Drift: premature generalization / scope bloat | Aligned if the core abstraction truly holds |
| Long list of special-case exceptions | Often signals an unstable boundary trying to cover two jobs | Often signals the chosen abstraction does not actually unify the cases |
| Heavy upfront setup for simple cases | Friction against vertical speed | Acceptable only if generic payoff outweighs setup cost |

Watch for **accidental hybrid positioning**: artifacts that claim to be general-purpose while only working reliably for one vertical case, or claim to be lightweight vertical tools while carrying enterprise-grade configurability.

### Domain-Native Trade-Off Axes (Non-Breadth Designs)

When reviewing business rules, system architectures, or code modules where breadth is not the real conflict, name the object's true trade-off axis (e.g., `体验转化 vs 风控防薅`, `写入吞吐 vs 强一致性`, `防误操作 vs 故障止损时效`) and check three signals:

- **Priority inversion**: the author states side A wins, yet landed defaults, blocking gates, or error paths silently optimize for side B.
- **Unpriced cost shift**: the design achieves side A only by pushing severe operational, latency, or user-friction cost onto an unacknowledged boundary.
- **Accidental middle ground**: trying to satisfy both extremes without clear tiering produces the worst penalties of both sides.

## 4. Auditing Guardrails, Constraints & Evaluation Criteria

Evaluate Pillar 3 against the confirmed positioning and primary failure modes:

- **Universal guardrail baseline (all designs)**:
  - Inspect stated constraints, non-goals, invariants, failure-mode defenses, and acceptance or success criteria.
  - Check whether non-goals and constraints actually prevent the main drift or failure risks surfaced in Stage 1.
  - Propose concrete missing guardrail or evaluation dimensions tailored to the confirmed positioning (e.g., for a narrow high-frequency tool: time-to-value and false-trigger resistance; for a checkout rule: abuse cap vs conversion drop threshold; for an architecture: degradation bounds and rollback safety).
- **Explicit checklist / rubric / audit dimensions (when present)**:
  - **Coverage**: does the checklist catch the failure modes the author cared about most in Stage 1?
  - **Proportionality**: are minor cosmetic items given the same blocking weight as fatal positioning or premise failures?
  - **Redundancy & drift**: do legacy items remain from an older positioning the author no longer wants?
  - **Observability**: can each check actually be judged from observable evidence rather than guesswork?

## 5. Honesty Check Before Writing the Verdict

Before finalizing `§Phase 2 — Philosophy Review`, ask three sanity checks:

1. Can every `[有偏航]` or `[明显矛盾]` cite both a Stage 1 author statement (or logged Unresolved Tension) and a concrete location in the artifact? And can every `[表里一致但前提存疑]` (or first-class premise challenge) cite both the author's confirmed premise and a concrete failure scenario or logical counterexample tagged `[推测]`? If not, drop it—never keep vague taste objections.
2. Did I invent minor nitpicks just because the design looked clean? If the design genuinely aligns with the author's intent and its core premises hold up, report `[对齐]` cleanly and skip padding `## 下一步建议`.
3. Did I accidentally rewrite the design or hard-couple recommendations to another named skill? Keep the verdict diagnostic, standalone, and ready for the author to decide next steps.
