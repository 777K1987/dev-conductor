---
name: webapp-testing
description: >-
  本地 Web 应用真机功能与流畅度实测、自动自愈与视觉走查（内置 browser 首选 + Playwright/with_server.py 进阶），
  核查交互闭环、响应顺手度与 Console/Network 零报错。Use when Web/全栈页面交付前；由 project-conductor 按需调度，未开总控时仅在用户明确要求测网页时触发。
---

# Web Application Testing（Web 真机功能 + 体验实测自愈）

## 双通道实测策略

> **时机控制**：编码中途跑轻量构建/单测即可；在功能/Milestone 完成后集中跑 **1 次**真机实测，发现问题修完用 `send_message` 复用同一 `browser` 子代理只复验受影响页面。

1. **通道 1（默认首选，零配置）**：启动本地开发服务（如 `npm run dev`），委派内置 `browser` 子代理（`Model="flash"`）打开真实页面。非 Antigravity 环境（如 Codex / Gemini CLI）直接使用通道 2 或浏览器 MCP。
2. **通道 2（可复用自动化脚本）**：需固化回归时，用 `./scripts/with_server.py`（解析为本目录绝对路径）自动托管启停本地服务，配合项目内 Playwright 脚本执行。

## 直接实测 + 体感核查 + 自动修复（最多自愈 2 轮）

1. **像真实用户一样走通功能**：实际点击、输入、提交、跳转与刷新回显，确认结果正确、流程顺手不绕路、无突兀原生弹窗。
2. **同步核查流畅度与 4 项事实**：首屏加载与核心交互响应不卡顿假死（重操作有加载/进度反馈）；Console 无未捕获异常；Network 无关键 4xx/5xx；默认与窄窗无截断/重叠/白框且消费 `docs/dev/DESIGN.md` Token（Loading/Empty/Error 三态完整）。
3. **有问题直接自动修到通**：发现报错、卡顿阻塞或视觉错位，立即定位根因修复并复测受影响流程（同一根因最多自愈 2 轮，仍卡住再停手汇报）。

> 源自 `anthropics/skills` + `vercel-labs/agent-skills`；完整指南与 UI 走查清单见 `./references/full-guide.md`、`./references/vercel-web-guidelines.md`。
