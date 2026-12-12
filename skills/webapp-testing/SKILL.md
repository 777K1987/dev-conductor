---
name: webapp-testing
description: >-
  本地 Web 应用真机 E2E 交互验收、跨页风格统一与去 AI 味走查（内置 browser 首选 + Playwright/with_server.py 进阶），
  核查渲染与 Console/Network 零报错。Use when Web/全栈页面交付前；由 project-conductor 按需调度，未开总控时仅在用户明确要求测网页时触发。
---

# Web Application Testing（Web 端真机 E2E 验收）

## 双通道策略（跨平台 / 跨工具适配）

> **省 Token 时机铁律**：编码中途只跑轻量构建/单测，**严禁每改一行 CSS/文案就拉起浏览器截图**；仅在 Milestone 结束或最终交付前集中跑 **1 次**真机走查，局部修完后用 `send_message` 复用同一 `browser` 子代理只复验受影响页面。

1. **通道 1（默认首选，零配置）**：
   - 先启动本地开发服务（如 `npm run dev`），再直接委派 Antigravity 内置 `browser` 子代理（默认 `Model="flash"`）访问 `localhost:PORT`。若当前软件（如 Codex / Gemini CLI）无内置 `browser` 子代理，可直接使用通道 2（`with_server.py` + Playwright）或已配置的浏览器 MCP。
   - 遵循**“先侦察真实 DOM/页面状态 → 再执行点击/表单操作 → 核查 Console/Network 零报错 + 截图确认”**。
2. **通道 2（固化自动化回归脚本）**：
   - 需要可重复运行的 E2E 脚本时，使用官方服务托管脚本 `./scripts/with_server.py`（执行时解析为本 `SKILL.md` 所在目录下的绝对路径）自动启停本地服务（跑完自动关服不留僵尸进程），配合项目内 `npx playwright` 或 `uv run --with playwright python <test.py>` 执行。

## 必验 5 项（功能 + 全端统一真机截图 5 红线）

- 首屏正常渲染（非白屏、默认非全屏与窄窗/缩放下无错位）
- 浏览器 Console 无未捕获异常
- Network 无关键接口 4xx / 5xx 报错
- 核心用户操作链路（登录/输入/提交/跳转/数据回显）实测闭环
- **真机截图 5 项视觉红线（看截图核对，有问题当场修完复拍）**：① **无文字截断/异常折行** ② **无控件重叠/错位/被压扁** ③ **默认尺寸与常见缩放完整** ④ **深浅主题一致**（100% 消费 `docs/dev/DESIGN.md` Token，无刺眼原生白框/白滚动条/AI 模板味装饰） ⑤ **表单输入顺手与 Loading/Empty/Error 三态完整**

> 源自 `anthropics/skills` + `vercel-labs/agent-skills`；完整指南与 UI 走查清单见 `./references/full-guide.md`、`./references/vercel-web-guidelines.md`。
