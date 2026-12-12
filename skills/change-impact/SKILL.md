---
name: change-impact
description: >-
  改前爆炸半径分析与改后 diff 对账（防改 A 错 B）。Use when 跨模块改动、修改公共函数/数据结构/Schema/API/认证逻辑前；
  由 project-conductor 按需调度，未开总控时仅在用户明确要求评估影响面时触发。
---

# Change Impact Analysis（改前爆炸半径 + 改后对账）

**默认只读**。动代码前先用真实依赖证明影响面，严禁凭记忆猜。

## 一、改前 4 步证据盘点

1. **调用方与订阅者**：搜索并列出所有直接/间接调用方、事件监听器、前端消费端。
2. **契约与数据结构**：检查是否影响数据库 Schema、API 入参/出参、类型定义、环境变量。
3. **测试与文档覆盖**：找出受影响的老测试（哪些会跟着挂？哪些缺测试保护？）以及需同步更新的 `docs/dev/ARCHITECTURE.md`。
4. **标明未知与回滚**：无法静态确认的项明确标为 `unverified`；说明改坏后的最小回滚方式。

## 二、高危改动反向挑刺（Doubt Check）

**仅限不可逆高危变更**（认证鉴权、支付、删表/数据库破坏性迁移、核心架构大改且涉及 **>8 个文件**，或首次生产发布）：动手前派发只读 `research` 子代理（优先 `Model="flash"`），以**“专找方案漏洞与边界失效”**视角做 1 轮反向挑刺排雷；常规小中改动直接主会话完成 4 步盘点，不派子代理。

## 三、改后 Diff 对账

改动完成后，将实际 `git diff` 对照改前影响面清单：
- 凡超出预期范围的修改，必须解释原因或立即回退。
- 所有受影响的老测试与新增测试必须全部实测通过。

> 源自 `affaan-m/everything-claude-code` + `addyosmani/agent-skills`；完整规范见 `./references/full-guide.md`、`./references/doubt-driven-guide.md`。
