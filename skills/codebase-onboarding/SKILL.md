---
name: codebase-onboarding
description: >-
  老项目快速接手摸底：先用 project_probe.py 1 秒扫描骨架与命令，再锁定数据流与风险并落盘精简 ARCHITECTURE.md。
  Use when 首次接手无账本的多文件老项目；由 project-conductor 按需调度，未开总控时仅在用户明确要求摸底/分析老项目时触发。
---

# Codebase Onboarding（老项目 4 步快速摸底）

**只读摸底，看清全局再动手。**

1. **1 秒工具速览**：先运行本插件 `scripts/project_probe.py <项目路径>`，一次拿齐技术栈、真实构建/测试命令、顶层目录骨架与已有账本状态，避免盲翻文件。
2. **锁定主入口与数据流**：沿入口文件追清核心目录职责与输入 → 处理 → 存储/输出的真实调用链路。
3. **识别耦合与风险**：标出共享状态、核心外部依赖、无测试保护区及历史遗留坑。
4. **落盘 `docs/dev/ARCHITECTURE.md`（≤40 行）**：写清模块边界、启动/验证命令与耦合关系，未静态确认项标为 `unverified`。

> 源自 `affaan-m/everything-claude-code`；完整指南见 `./references/full-guide.md`。
