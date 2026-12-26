---
name: requesting-code-review
description: >-
  两阶段代码审查（目标合规 + /simplify 减法提纯）与收审事实核实。Use when 里程碑完成、合并前或收到 Review 意见时；
  由 project-conductor 按需调度，未开总控时不自动触发。
---

# Requesting & Receiving Code Review（目标合规 + `/simplify` 减法提纯）

## 一、发起审查（两阶段分离，不混为一谈）

基于 `git diff`（或本次改动文件清单），按顺序做两件事：
1. **Stage 1 — 目标合规（做对了没？）**：
   - 逐条对照 `AC`：需求是否完整落实、有无悄悄降级（受阻须标 `[revised]`）、有无改到无关文件或越界加戏；
   - 架构与视觉对齐：上下游契约是否完好、前端是否统一消费 `docs/dev/DESIGN.md` Token、新模块是否同步记入 `docs/dev/ARCHITECTURE.md`。
2. **Stage 2 — `/simplify` 减法提纯（够不够简洁？）**：
   - 在真实功能与单测全绿后，主动反审 diff 做减法：**删掉多余防御性判空/空兜底、砍掉只做透传的浅封装、合并重复分支与死代码**，让代码更短、更直白，改完复跑测试确保行为不变。
- **审查方式**：≤8 文件且非高危在主会话直接完成（省冷启动 Token）；修改 **>8 文件**或涉及鉴权/支付/破坏性删表时，派 1 次只读 `research`（`Model="flash"`）按 `./code-reviewer.md` 独立视角审视（可 `send_message` 复用同轮 `change-impact` 子代理）。Critical/Important 问题当场修完复测。

## 二、收到审查反馈（基于事实，不盲从）

1. 对照代码现实与运行证据逐条核实，有疑问先问清；与事实不符时用代码和测试结果直接说明。
2. 确认合理的改动逐项修改并实测验证。

> 详细参考：`./code-reviewer.md`、`./references/full-guide.md`、`./references/receiving-guide.md`、`./references/simplification-guide.md`（按需局部读取）。
