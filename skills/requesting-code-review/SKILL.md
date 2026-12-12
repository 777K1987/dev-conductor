---
name: requesting-code-review
description: >-
  代码审查双闭环（发起 diff 审查 + 严谨核实审查反馈不盲从）。Use when 里程碑完成、合并前或收到 Review 意见时；
  由 project-conductor 按需调度，未开总控时不自动触发。
---

# Requesting & Receiving Code Review（双闭环精炼版）

## 一、发起代码审查（完成任务 / 合并前）

1. **获取变更范围**：优先看 `git diff`（未 commit 或非 git 仓库，直接审本次修改文件清单）。
2. **审查方式（防子代理滥用）**：
   - **默认主会话自审 6 项**（≤8 个文件且非高危，**不派子代理**以省冷启动 Token）：① 是否改到计划外文件 ② 是否破坏上下游契约 ③ 测试是否真实覆盖 ④ 新模块/数据结构是否同步更新 `docs/dev/ARCHITECTURE.md` ⑤ 代码化简检查（测试全绿后顺手消除多余嵌套、死代码、重复逻辑与晦涩命名，绝不改变外部行为） ⑥ `AC` 与视觉契约核对（对照本轮 `AC-xxx` 确认无遗漏或静默降级，受阻项须标 `[revised]`；前端改动须 100% 消费 `docs/dev/DESIGN.md` Token，无散落硬编码色值）。
   - **硬门槛外派审查**（仅当修改 **>8 个文件**，或涉及认证鉴权/支付/删表与破坏性迁移时）：派发 1 次只读 `research` 子代理（优先 `Model="flash"`）按 `./code-reviewer.md` 独立审查；若同轮已派过 `change-impact` 反向挑刺，优先用 `send_message` 复用同一子代理而非重复冷启动。
3. **问题分级处理**：Critical / Important 问题当场修复并重测；Minor 问题记录即可。

## 二、收到审查反馈时（不盲从铁律）

1. **先核实再响应**：逐条对照代码现实与上下文，**禁止**无脑附和（如“你说得太对了”）。
2. **模糊先问清、错误敢反驳**：有不明确的条目先问清再改；若反馈与当前架构或事实不符，用代码与测试结果冷静反驳。
3. **逐项修改并实测**：确认合理的建议，改一条测一条，不批量盲改。

> 详细参考：`./code-reviewer.md`、`./references/full-guide.md`、`./references/receiving-guide.md`、`./references/simplification-guide.md`（按需局部读取）。
