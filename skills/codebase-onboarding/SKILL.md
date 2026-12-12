---
name: codebase-onboarding
description: >-
  老项目深度接手摸底：系统扫描目录结构、入口文件、请求/数据链路、隐式依赖与构建测试命令，
  生成精简 docs/dev/ARCHITECTURE.md 与风险清单。Use when 首次接手无账本的多文件老项目；
  由 project-conductor 按需调度，未开总控时仅在用户明确要求摸底/分析老项目时触发。
---

# Codebase Onboarding（老项目 4 步摸底）

**只读摸底，不盲目改代码。**

1. **查清技术栈与命令**：读 `package.json` / `pyproject.toml` / 配置文件，锁定真实启动、构建与测试命令。
2. **锁定主入口与数据流**：定位程序入口、核心目录职责与从输入到存储/输出的真实调用链路。
3. **揪出隐式耦合与风险**：标出共享状态、全局配置、无测试保护区及历史遗留坑。
4. **落盘 `docs/dev/ARCHITECTURE.md`（≤40 行）**：写清模块边界与防改坏红线，未静态确认项明确标为 `unverified`。

> 源自 `affaan-m/everything-claude-code`；完整指南见 `./references/full-guide.md`。
