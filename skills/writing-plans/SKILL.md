---
name: writing-plans
description: >-
  以目标画面倒推最小垂直切片，输出可勾选里程碑计划（docs/dev/PLAN.md）与架构地图。Use when 多文件开发或重构动代码前；
  由 project-conductor 按需调度，未开总控时不自动触发。
---

# Writing Plans（目标倒推 + 薄垂直切片）

紧接 `grill-me`（`docs/dev/SPEC.md`）与 `search-first` 开源选型结论，从**用户要跑通的最终画面**倒推最小实现计划，不写冗长代码抄录。

## 规划 4 步

1. **固化架构与视觉真源**：新项目或跨模块改动先更新 `docs/dev/ARCHITECTURE.md`（开源借鉴与选型、模块职责、耦合关系、启动与验证命令）；含 UI 时同步核对 `docs/dev/DESIGN.md`。
2. **目标倒推拆解切片（写入 `docs/dev/PLAN.md`，≤40 行）**：
   - 先问“为了跑通 `AC-001` 的真实用户操作，最少需要哪几块代码？”，把端到端主链路放进 **`Milestone 1` 薄垂直切片**，绝不先自底向上空建一堆未用到的抽象层。
   - 每个 `- [ ]` Task 写清：**目标**、**涉及文件**、**对应 `AC-xxx`**、**单测与简单直接的真实功能验证方式**（新项目 Milestone 1 顺带初始化轻量测试工具）。
3. **快速自查**：`SPEC.md` 全部 `AC-xxx` 是否已覆盖？`search-first` 开源选型是否落地？前端是否引用 `DESIGN.md`？每个切片完成后能否直接真跑一遍验收？
4. **确认并同步进度**：展示 `docs/dev/PLAN.md` 获确认后开始按片推进，并同步用 `update_steps` 让用户实时看到每步进展。

> 完整规范与详尽模板见 `./references/full-guide.md`（复杂拆解时按需查阅）。
