---
name: frontend-design-direction
description: "前端与产品 UI 第 1 步（风格推荐 + generative_ui 直观原型先审 + 人性化操作与表单 + 核显性能自适应 + DESIGN.md）：按 Operate/Persuade 定调并落盘 docs/dev/DESIGN.md 与 CSS Tokens。由 project-conductor 按需调度；不用于查色板（ui-ux-pro-max）或动效细节（emil-design-eng）。"
---

# Frontend Design Direction（原型先审 · 人性化交互 · 丝滑去 AI 味）

## 一、结合本机条件定调出原型，确认再写业务代码

1. **模式定调（源自 `pbakaus/impeccable`）**：
   - **工具/工作台/后台（`Operate` 模式）**：扫读清晰、高对比实用、操作路径最短、零干扰完成任务。
   - **展示/落地/营销页（`Persuade` 模式）**：聚焦唯一视觉记忆点与情绪张力，其余克制留白。
2. **给出 2~3 套具体视觉风格 + 1 个首选推荐（结合显卡条件单问拍板）**：
   - **克制现代效率风 / Editorial 杂志风 / 暗色工业控制台风**：配合 `ui-ux-pro-max` 检索配色与字体；**`Operate` 工作台与核显/远程桌面环境默认首选高对比清爽实底风**（零模糊开销、最跟手）。
   - **苹果液态玻璃风（Apple Liquid Glass · `glisse`）**：适合 **React 18+ Web** 且显卡性能充裕时的展示页或轻量仪表盘（按需加载 `glisse`，避免玻璃套玻璃）；**若 `project_probe --env` 显示无独显/核显或远程虚拟显示，必须提前提示大面积实时模糊易卡顿**，仅作顶栏/浮层轻点缀或改选清爽实底风。
   - **桌面原生精工风**：Windows 桌面软件叠加 `desktop-ui-craft`。
3. **直观原型确认再写业务代码**（🟢 小微调可跳过）：优先用 `generative_ui` 输出可点击 HTML 界面原型 Artifact 预览；用户确认风格、布局与核心操作流后，落盘 `docs/dev/DESIGN.md`（≤40 行）与 CSS Tokens，并优先基于成熟现代组件栈（如 Vite + React/Vue + Tailwind + 成熟组件库）实现，不再手搓简陋原生控件。

## 二、操作真顺手：人性化 UX 4 标准（好看更要好用）

1. **开箱一步直达**：打开即见核心主操作区，告别黑窗跳转、多级套娃弹窗与“先填一堆配置才能用”。
2. **记住用户习惯**：自动持久化上次路径、常用筛选、窗口/面板状态与合理默认值，减少重复劳动。
3. **每次操作即时回音**：点击立刻有非阻塞响应（乐观更新/Loading 态/实时进度条/可取消/清晰成功与人话报错/支持撤销或防误触），绝不让用户盯着静止界面猜是否卡死。
4. **顺手表单与键盘流**：标签居上左对齐、输入框高度 ≥36px、3~5 选项用点选胶囊替代下拉框、文件/图支持拖拽 + `Ctrl+V` + 点击三合一、具体示例型 `placeholder`、`Tab`/`Enter`/`Ctrl+Enter`/`Esc` 顺手、深色模式配 `color-scheme: dark` 与主题细滚动条、空态带明确操作引导。

## 三、清爽克制的视觉与流畅渲染

1. **视觉克制且统一**：避开默认蓝紫渐变、无意义毛玻璃、千篇一律均分圆角卡片与冗余装饰（假编号/满屏 Emoji）；全站统一消费 `docs/dev/DESIGN.md` CSS 变量，按钮写具体动词。
2. **渲染轻量跟手**：动效仅服务关键状态反馈并只动 `transform`/`opacity`；提前兼顾窄窗自适应、中文长文本换行与 Loading/Empty/Error 三态，告别原生 `alert`/`confirm` 与卡顿长表。

> 源自 `anthropics/skills` + `everything-claude-code` + `addyosmani/agent-skills` + `pbakaus/impeccable`（123K★）；按需查阅 `./references/full-guide.md`、`./references/anthropic-frontend-design.md`、`./references/design-system-guide.md`、`./references/frontend-ui-engineering.md`、`./references/impeccable-operate.md`、`./references/impeccable-layout.md`、`./references/impeccable-harden.md`、`./references/impeccable-craft-floor.md`；需结构化校验 UI 验收 JSON 时可选用 `./scripts/check-evidence.js`。
