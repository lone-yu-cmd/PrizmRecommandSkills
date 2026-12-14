# Grill and Review Guide

Practical heuristics for `design-grill` during `§Phase 1 — Grill the Author` and `§Phase 2 — Philosophy Review`.

## 1. Turning Phase 0 Observations into Pre-Filled Options

Good pre-filled options surface the gap between what the artifact *says* and what the author *meant*.

- **Anchor options in observable tension**: instead of abstract choices (`"你想做垂直还是通用？"`), mirror the exact split seen in the artifact (`"A. 只服务单人本地脚手架（把多团队权限模块砍掉） / B. 面向团队协作平台（当前单人假设已过时，需重写定位）"`).
- **Avoid loaded framing**: make each hypothesis sound like a coherent, respectable design stance so the author chooses honestly rather than picking the "flattering" answer.
- **Keep options mutually distinguishable**: if two options lead to the exact same review conclusion, merge them.
- **Always preserve free text**: never force a closed multiple-choice box without an explicit custom-input escape hatch. The highest-signal insights often appear when the author rejects all hypotheses and writes their own sentence.

## 2. Forced-Tradeoff Pushback (1–2 Rounds Max)

When the author replies `"都可以"`, `"看情况"`, or `"两个场景都想支持"`, test the boundary with a concrete conflict:

- **Cost test**: `"如果保留 X 会让核心用户在主流程里多花两倍时间配置，你愿意牺牲简洁性保 X，还是砍掉 X 保主流程？"`
- **Exclusion test**: `"哪种典型用户来用这个东西时，你会明确告诉他『这不是给你的』？"`
- **Priority test**: `"当规则 A（严格把关）和规则 B（快速交付）撞车时，谁让步？"`

Stop after 1–2 pushbacks on the same topic. If the author says they genuinely have not decided yet, accept that answer respectfully and log it under **作者未决悬念（高风险）**—indecision at the foundation is itself a critical design finding.

## 3. Positioning Diagnostics (Vertical vs Generic vs Hybrid)

Judge positioning by comparing stated intent against landed complexity:

| Signal in Artifact | Vertical Intent | Generic Intent |
|---|---|---|
| Hard-coded domain jargon, narrow assumptions | Aligned | Drift: abstraction leaks specific assumptions |
| Plugin/adapter layers, "works for any X" toggles | Drift: premature generalization / scope bloat | Aligned if the core abstraction truly holds |
| Long list of special-case exceptions | Often signals an unstable boundary trying to cover two jobs | Often signals the chosen abstraction does not actually unify the cases |
| Heavy upfront setup for simple cases | Friction against vertical speed | Acceptable only if generic payoff outweighs setup cost |

Watch for **accidental hybrid positioning**: artifacts that claim to be general-purpose while only working reliably for one vertical case, or claim to be lightweight vertical tools while carrying enterprise-grade configurability.

## 4. Auditing Evaluation & Guardrail Criteria

Adapt Pillar 3 to what exists in the artifact:

- **Explicit checklist / rubric / audit dimensions present**:
  - **Coverage**: does the checklist actually catch the failure modes the author cared about most in Stage 1?
  - **Proportionality**: are minor cosmetic items given the same blocking weight as fatal positioning failures?
  - **Redundancy & drift**: do legacy items remain from an older positioning the author no longer wants?
  - **Observability**: can each check actually be judged from observable evidence rather than guesswork?
- **No explicit checklist present** (typical for product specs, feature designs, or workflow skills):
  - Inspect existing constraints, acceptance criteria, non-goals, or success metrics.
  - Check whether the stated non-goals actually prevent the main drift risk surfaced in Stage 1.
  - Propose concrete evaluation dimensions tailored to the confirmed positioning (e.g., for a narrow high-frequency tool: time-to-value and false-trigger resistance; for a general platform: abstraction leak rate and onboarding clarity).

## 5. Honesty Check Before Writing the Verdict

Before finalizing `§Phase 2 — Philosophy Review`, ask three sanity checks:

1. Can every `[有偏航]` or `[明显矛盾]` point to both a Stage 1 author statement (or logged Unresolved Tension) and a concrete location in the artifact? If not, drop it or mark it clearly as `[推测]`.
2. Did I invent minor nitpicks just because the design looked clean? If the design genuinely aligns with the author's intent, report `[对齐]` cleanly and skip padding `## 下一步建议`.
3. Did I accidentally rewrite the design or hard-couple recommendations to another named skill? Keep the verdict diagnostic, standalone, and ready for the author to decide next steps.
