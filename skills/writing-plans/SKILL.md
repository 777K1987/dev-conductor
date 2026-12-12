---
name: writing-plans
description: >-
  将已确认需求拆解为可勾选里程碑计划（docs/dev/PLAN.md）与架构地图。Use when 多文件开发或重构动代码前；
  由 project-conductor 按需调度，未开总控时不自动触发。
---

# Writing Plans（精炼执行版）

紧接 `grill-me` 产出的 `docs/dev/SPEC.md` 与 `search-first` 拍板的开源选型结论，在当前工作区直接拆解可落地的实施计划，**不写冗长完整代码抄录以节省 Token**。

所有路线先复核最终形态。界面项目须先完成页面规划、可点击原型和对应确认，再锁定 UI 任务。每个任务编号与 AC 编号同行。核对 TOOLS.md 并执行 gate.py check。演示素材批准不能代替设计或实施授权。

## 规划步骤

1. **输出架构与视觉地图**：若为新项目或新增模块/改数据结构，先创建或更新 `docs/dev/ARCHITECTURE.md`（写清开源借鉴与选型、模块职责、耦合红线、一键验证命令）；前端/全栈项目同步核对或落盘 `docs/dev/DESIGN.md`（视觉宪法与 CSS Tokens）。
2. **拆解里程碑（薄垂直切片优先）**：写入 `docs/dev/PLAN.md`（控制在 40 行内）：
   - `Milestone 1` 必须优先打通第 1 条从入口到结果可真实跑通的最小主链路，再扩展外围功能。
   - 每个 Task 必须包含：**目标**、**涉及文件**、**对应 `AC-xxx` 编号**、**必含测试任务与验收命令**，使用 `- [ ]` 复选框。
   - **新项目 Milestone 1 必须包含测试工具初始化**（如 `node --test` / `vitest` / `pytest`）。
3. **自查 5 项**：是否覆盖 `SPEC.md` 全部 V1 需求与全部 `AC-xxx`？是否落实 `search-first` 开源选型结论并记入 `ARCHITECTURE.md`？接口命名是否前后一致？前端是否引用 `DESIGN.md`？每个 Task 是否都有对应的测试/验证命令？
4. **确认交接**：将 `docs/dev/PLAN.md` 展示给用户确认；确认后按里程碑逐步执行，完成一项勾选一项。

> 完整规范与详尽模板见 `./references/full-guide.md`（仅在复杂拆解卡壳时按需查阅）。
