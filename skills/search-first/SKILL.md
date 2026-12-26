---
name: search-first
description: >-
  开源方案借鉴、量机最优工具选型、现成 Skill 能力发现与官方 API 核实（体验优先、结合电脑真实配置，不硬凑卡顿方案也不盲推重链）。
  Use when 新项目从 0 到 1 起步、老项目中/重功能规划、技术选型、遇到陌生垂直领域、
  或核实框架最新官方 API 时；由 project-conductor 在路线 A/B/D/G 按需调度，
  未开总控时仅在用户明确要求开源调研/查文档/选型时触发。
---

# Search First（量机选型 · 开源借鉴 · Skill 外延 · API 核实）

**原则：用户体验与运行流畅高于“零依赖”；选型必须结合电脑真实硬件与已装工具链——既不为了省事拿本机土工具硬凑卡顿方案，也不脱离机器配置盲推装不起、跑不动的重链。**

## 一、按档位控制调研深度（防空转）

- **🟢 轻任务**：跳过外部调研，直接复用项目内已有代码。
- **🟡 中任务**：`grill-me` 定界后做 **1 轮快速检索**（2~3 个成熟开源方案或组件）给结论。
- **🔴 重任务**：先跑 `scripts/project_probe.py <目录> --env` 看清本机硬件与已装工具链，再横向对比 **2~4 个成熟开源方案**，用户拍板后出 `PLAN.md`。
- **节奏控制**：主会话优先 `search_web`（如 `site:github.com`）+ 按需 `agent-reach` 读摘要，控在 **1~3 回合**内，不整库盲 clone；确需并发深挖派 `research`（`Model="flash"`）。

## 二、对口开源阵地（按场景选 1~2 个）

- **综合项目与模板**：`GitHub`（主阵地）、`Gitee`（中文/微信/本土生态）、`GitLab` / `Codeberg`
- **语言包生态**：`npm`、`PyPI`、`Crates.io`、`pkg.go.dev`
- **AI / Agent / 工作流**：`Hugging Face`、`ModelScope 魔搭`、`Smithery / MCP`、`skills.sh / ClawHub`
- **插件 / UI / 小程序**：`GreasyFork`、`Chrome Web Store`、`shadcn`、`DCloud 插件市场`

## 三、5 步查源与量机选型流程

1. **先查项目已有实现 + 核实本机实测条件（`--env`）**：
   - 先搜仓库已有代码防重造；新项目或架构改造必看 `project_probe.py --env` 输出的 **内存/磁盘/独显或核显/已装运行时**。
   - **量机选型梯度（拒绝硬凑，也拒绝超配）**：
     - **富交互工作台 / Web 界面**：本机有 Node 时，直接用 **Vite + React/Vue + Tailwind + 成熟组件库**，不再为了“零 npm 依赖”拿裸 HTML/JS 或 `.vbs` 套娃硬凑粗糙界面。
     - **Windows 桌面应用**：本机有 WebView2 时优先现代 Web 前端驱动的桌面壳；需原生高速/小体积 EXE 时，已有 Rust+MSVC 可选 Tauri，缺 C++ 编译链或系统盘偏紧时优先轻量 **.NET SDK (~200MB) + C# WebView2/WPF**（不拿 Python 软绘 60FPS 动画或手搓全盘索引硬扛）；**无独显/核显或远程桌面环境**主动避开大面积多层毛玻璃与重 3D 渲染。
     - **专业能力（音视频/图像/自动化/检索）**：直接用成熟专业库或 CLI（如 `ffmpeg`、`Playwright`、`OpenCV/Sharp`、`DuckDB`），不为了免装依赖手搓脆弱替代品。
2. **检索成熟开源项目（🟡/🔴）**：对比 2~4 个同类高星活跃项目，评估 **Star 与近 1 年活跃度、License 合规（MIT/Apache/BSD 优先；商业/闭源或 `L3` 项目遇 GPL/AGPL 明确预警）、功能覆盖、技术栈与硬件匹配度、亮点避坑点**，输出“**本机已装底座最优解**”与（必要时的）“**补装升级最优解（写清安装体积、依赖与流畅度收益）**”，由用户 3 选 1 拍板：
   - **直接复用 / 二次开发** | **核心开源库 + 薄壳自研** | **借鉴思路后自研**。
   - 拍板后的来源、协议、选型决策及用户拒装项记 1~2 行入 `docs/dev/ARCHITECTURE.md`（一次拍板不再追问）。
3. **三级外部 Skill 能力发现（总控轻核 + 外挂借力）**：遇陌生垂直领域或专项框架，按 **① 本机已装 Skill → ② Antigravity `search_marketplace` → ③ 全局 `find-skills` (`skills.sh`)** 顺查 1 次，核验安装量与来源，经用户批准优先装到项目级 `.agents/skills/`。
4. **克制装工具**：新项目开局集中定 1 套最对口工具链；老项目仅提 1 次“换的好处 vs 迁移风险”建议；低配/系统盘紧张机器优先免编译或便携方案。
5. **核实真实版本 API**：写关键框架或 SDK 代码前，读取本地类型定义、`search_web` 或 `agent-reach` 核实当前安装版本的真实签名与用法。

> 源自 `affaan-m/everything-claude-code` + `addyosmani/agent-skills`；完整指南见 `./references/search-first-guide.md` 与 `./references/source-driven-guide.md`。
