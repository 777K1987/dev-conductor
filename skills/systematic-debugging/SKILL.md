---
name: systematic-debugging
description: >-
  四步根因排错法 + 2 次止损线（禁止盲猜修补）。Use when 排查复杂 Bug、测试失败或异常行为；
  由 project-conductor 按需调度，未开总控时仅在用户明确要求深度排障时触发。
---

# Systematic Debugging（精炼执行版）

**铁律：未定位根因前，禁止盲目改代码试错。**

## 四阶段排错法

1. **Phase 1 — 复现与根因调查**：
   - 读全报错堆栈与触发路径，确认稳定复现步骤；只读相关代码片段，不盲猜。
2. **Phase 2 — 模式对比**：
   - 对比正常路径与异常路径的输入、状态、环境差异，缩小范围。
3. **Phase 3 — 单假设验证**：
   - 提出 1 个明确假设，用最小只读排查或日志确认；一次只验证 1 个变量。
4. **Phase 4 — 红灯复现 + 最小修复**：
   - 先调用 `test-driven-development` 写出**稳定复现该 Bug 的红灯测试**（或最小复现脚本）。
   - 做针对根因的**最小外科手术式修复**（禁顺手重构无关代码）。
   - 在最后一次改完后重跑真实测试命令，确认红灯变绿且现有回归测试全通（证据先于结论）。

## 2 次止损线

- 同一报错连续尝试 **2 轮**修复仍失败，必须立即停手！总结已排除的假设、建议回滚无效改动并更新 `docs/dev/PROGRESS.md`，换思路或新开会话再查。

> 按需进阶参考：`./root-cause-tracing.md`、`./defense-in-depth.md`、`./condition-based-waiting.md`；完整原文见 `./references/full-guide.md`。
