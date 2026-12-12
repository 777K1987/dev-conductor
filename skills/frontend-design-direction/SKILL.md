---
name: frontend-design-direction
description: "前端与产品 UI 第 1 步（去 AI 味视觉定调 + 直观原型先审 + 人性化表单 + DESIGN.md）：接入程序前先用 generative_ui 输出直观原型确认，按 Operate/Persuade 定调并落盘 docs/dev/DESIGN.md 与 CSS Tokens。由 project-conductor 按需调度；不用于查色板（ui-ux-pro-max）或动效细节（emil-design-eng）。"
---

# Frontend Design Direction（原型先审 + 去 AI 味 + 人性化表单）

以高级感和人性化为根本。先按 project-conductor 的 references/ui-research.md 结合目标用户、核心任务、设备与限制，选取操作路径匹配的真实产品，再看解决相应设计难点的具体案例，最后运行 gate.py ui-search 关联本地 Skill。先看界面再定风格，说明明确舍弃的做法与原创改造。完成 UI-SOURCES.json 和 UI-DESIGN.json，ui-check 通过后再制作原型。每个关键控件用 data-ui 关联决定。主次与对齐、反馈与恢复、键盘与长文本必须实际验证。

先列页面清单、各页面职责、导航和关键交互，包含加载、空状态、错误、撤销与重试。给出首选风格和备选。所有宿主保留可在浏览器打开的 prototypes/index.html，必须能操作关键路径。工具缺失时用独立 HTML。效果图、ASCII 和文字不能代替可点击原型。确认后写 DESIGN.md 并绑定原型版本。

## 一、前闸门：接入程序前先出直观原型确认

1. **先定模式再定调（源自 `pbakaus/impeccable`）**：
   - **工具/工作台/表单/后台（`Operate` 模式）**：以清晰扫读、标准一致控件、稳定桌面密度与零干扰完成任务为第一，绝不搞花里胡哨的假装饰。
   - **展示/落地/营销页（`Persuade` 模式）**：聚焦唯一视觉记忆点与情绪张力，其余保持克制。
2. **凡涉及 UI 风格选择，先体验、后决定。**
   - 以同一组真实业务内容和同一项关键操作，优先提供 **2～3 套可切换、可操作的视觉小样**，配一个首选推荐。用实际布局、控件形态、交互手感和背景层次体现差异，不能只换颜色。用户已指定方向时直接演示该方向，不重复要求选风格。
   - **优先参考**气泡按键、玻璃质感、轻微按压回弹、展开收拢、状态过渡及与之协调的界面背景。适合时至少展示一套有代表性的组合，让用户在完整页面局部体验前景与背景的关系。背景可比较柔和渐变、光影、材质和简洁实底。避免特效堆叠，若不适合当前任务，说明原因并演示更易用的替代方案。
   - 小样要让用户实际触发主操作、看到结果并能返回或撤销。桌面试悬停、按压和键盘焦点，触屏试点按反馈。核对不同背景下的文字与图标对比度，尊重减少动态效果设置。高频操作不等待动画，低性能设备提供轻量反馈。
   - 能内嵌时直接展示，否则提供可在浏览器打开的本地交互小样。先试通各方案，再简述差异、首选理由及代价，只问一次用户偏好。静态图或文字仅可辅助说明。若无法提供交互预览，明确告知限制，不擅自视为已选定。以下方向按场景取舍：
     - **苹果液态玻璃风（Apple Liquid Glass · `glisse`）**：适合 **React 18+ Web**（含 React 驱动的 WebView2/Electron/Tauri）的展示页、AI 工具、媒体/创意或轻量仪表盘；选定后按需加载 `glisse` Skill（真实折射 + `--lg-*` 变量，禁玻璃套玻璃）。若属 `Operate` 密集表单后台仍想采用，明确提示仅用于顶栏/悬浮导航/弹窗点缀，主表单与表格保持高对比实底；非 React 项目仅借鉴光学原则，不强装 React 包。
     - **克制现代效率风 / Editorial 杂志风 / 暗色工业控制台风**：配合 `ui-ux-pro-max` 检索配色、字体与组件规范（`Operate` 后台/工具台默认首选高对比清晰实用风）。
     - **桌面原生精工风**：Windows 桌面软件叠加 `desktop-ui-craft`。
3. **选定风格后完善可点击原型，确认再写业务代码**（🟢 1~2 处文案/小样式微调可跳过）：
   - 将选定的按键、反馈、背景及取舍写入 UI-DESIGN.json，复核 ui-check，落实到 prototypes/index.html。风格选择只确认方向，完整交互需按实际确认范围验收。交付时在 UI-RESULTS.json 记录对应操作及背景下的可读性、反馈和恢复表现。
   - 优先用 Antigravity 内置 **`generative_ui`** 生成可点击的独立 HTML 界面原型 Artifact 在侧边栏直观预览（配色速览可辅以 `ui-ux-pro-max --preview`，强风格视觉稿可辅以 `image-generator`）。
   - 展示真实业务内容、深浅配色、表单布局、空状态与核心按钮；**用户确认方向、风格与排版后**，再落盘 **`docs/dev/DESIGN.md`（≤40 行，写明选定风格与组件体系）** 与全局 CSS Tokens 并接入程序。

## 二、去 AI 味 6 条铁律（视觉 + 文案 + 全站统一）

1. **禁默认 AI 模板套件**：禁止无脑蓝紫渐变、无意义毛玻璃、把所有内容硬切成一模一样圆角阴影的 SaaS 卡片。
2. **禁模板化装饰**：禁止滥用全大写 eyebrow 小标签、非步骤假 `01/02/03` 编号、标题单字变色、到处加 Emoji（🚀✨💡）及按钮硬加 `→`。
3. **动效克制**：禁止每块都加滚动渐入；只在 1 处核心交互或关键状态反馈上用克制动效。
4. **文案去 AI 味**：按钮用具体动词（“保存修改”而非“提交”），术语前后一致，报错直说原因与解法，禁“赋能/一站式/极致体验”空话。
5. **防溢出与极端态（`layout` + `harden`）**：动代码前核查阅读顺序、窄窗自适应与中文长标题/多选项/空数据溢出，数据页必配 Loading / Empty / Error 三态。
6. **全站 Token 同源统一**：所有页面和组件 **100% 消费 `docs/dev/DESIGN.md` 定义的 CSS 变量 / 主题 Token**，严禁组件内散落写死色值、圆角或阴影。

## 三、人性化输入与表单 6 条标准

1. **标签居上左对齐**：标签放在输入框正上方（不挤在左侧窄条里，彻底防中文截断），输入框高度 ≥36px、内边距充裕。
2. **最顺手的输入控件**：3~5 个固定选项优先用**点选胶囊/分段按钮**替代笨重下拉框；图片/文件输入优先支持 **拖拽放入 + `Ctrl+V` 直接粘贴 + 点击选择**三合一。
3. **无脑可填**：每个输入框配具体示例型 `placeholder`，标清必填/可选，可选项提供开箱可用的合理默认值。
4. **键盘与焦点顺手**：`Tab` 顺序合理，清晰区分多行换行（`Enter`）与提交（`Ctrl+Enter`），`Esc` 关闭弹窗，用 `:focus-visible` 避免点击残留丑蓝框。
5. **主题化滚动条与控件**：深色模式必设 `color-scheme: dark` 与主题色细滚动条（仅内容超出时显示），严禁深色背景冒出刺眼纯白原生滚动条或白下拉框。
6. **可操作空状态**：素材区/列表为空时展示虚线拖放区与一句操作引导，不做一块死黑空框。

> 源自 `anthropics/skills` + `everything-claude-code` + `addyosmani/agent-skills` + `pbakaus/impeccable`（123K★）；按需查阅 `./references/full-guide.md`、`./references/anthropic-frontend-design.md`、`./references/design-system-guide.md`、`./references/frontend-ui-engineering.md`、`./references/impeccable-operate.md`、`./references/impeccable-layout.md`、`./references/impeccable-harden.md`、`./references/impeccable-craft-floor.md`；需结构化校验 UI 验收 JSON 时可选用 `./scripts/check-evidence.js`。
