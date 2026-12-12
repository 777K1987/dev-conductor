---
name: test-driven-development
description: >-
  测试驱动开发（先红灯复现/写测，再最小实现变绿 + 省 Token 定向跑测）。Use when 开发功能、修 Bug 复现或重构补安全网；
  由 project-conductor 按需调度，未开总控时不自动触发。
---

# Test-Driven Development（精炼省 Token 版）

**铁律：先写失败测试（红灯）→ 写最小实现（绿灯）→ 验证回归。** 无失败复现测试，不写修复代码。

## 小白项目无测试框架处理

- **Node / TS**：优先用内置 `node --test`（零依赖）或轻量 `vitest`。
- **Python**：使用 `pytest`。
- **独立脚本 / 暂无框架**：必须编写最小可复现验证脚本（如 `verify_bug.py` / `verify_bug.mjs`）跑出“修复前失败 → 修复后通过”。

## 省 Token 高性价比测试原则

1. **不写废话凑数测试**：每个功能至少覆盖 **1 条核心主路径 + 1~2 条易错边界条件**即可。
2. **默认定向快跑，按需全量（防耗时过长）**：
   - 开发与日常 🟢/🟡 改版**只跑受影响的定向测试**（加 `-q` 与 `-x` 遇错即停，如 `pytest tests/test_auth.py -qx` 或 `node --test test/auth.test.js`；修失败项优先 `--lf` 只重跑上次失败），**禁止每次小中改都全量跑几百项单测**。
   - 仅在 **🔴 改共享底层 / 改 Schema / 发版上线** 时跑全量回归（加 `-q`/`--silent`/`-x`，已装 `pytest-xdist` 等并行插件时可 `-n auto`）；未跑全量时在回执中如实写明。
3. **重构前必补安全网**：重构老代码前，先用测试锁住现有外部行为再动代码。
4. **反 Mock 假绿原则**：自动化测试只是证据不是真相；禁止用全量 Mock 掩盖真实集成故障，核心主路径至少保留 1 条贴近真实运行环境的验证。

> 测试反模式与详细指南见 `./writing-good-tests.md`；完整原文见 `./references/full-guide.md`。
