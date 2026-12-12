---
name: emil-design-eng
description: "前端 UI 第 3 步（微交互与动效抛光）：按压/悬停反馈、弹窗原点、tooltip 时序、弹簧动画与无障碍动效细节。仅在基础 UI 完成后由 project-conductor 按需调度，不用于初始页面搭建。"
---

# Design Engineering（第 3 步：微交互与动效打磨）

仅在基础界面已搭建完成、需要打磨交互手感时使用。

## 核心铁律

1. **高频操作零拖沓**：日常高频点击/切换不加冗长动画；微交互优先 `150ms~250ms` `ease-out`。
2. **只动 GPU 属性**：动画优先使用 `transform` 和 `opacity`，避免触发重排（`width`/`height`/`top`/`left`）。
3. **物理真实感**：按钮按压给轻微 `scale(0.97)` 反馈；弹窗/菜单从触发原点展开（`transform-origin`）。
4. **无障碍兜底**：必须尊重 `prefers-reduced-motion: reduce`。

## 按需局部查阅索引（严禁整份 684 行全读）

遇到具体动效难题时，用 `read_file` 的 `StartLine/EndLine` 只读 `./references/full-guide.md` 对应章节：
- `L62-146`：Animation Decision Framework（何时该用动画）
- `L147-198`：Spring Animations（弹簧动画参数）
- `L199-347`：Component Building Principles（弹窗/Tooltip/按钮细节）
- `L348-440`：CSS Transform & `clip-path` 技巧
- `L441-566`：手势拖拽、性能与无障碍规范
- `L567-683`：Sonner 原则、Stagger 与动效调试清单

## 高质感微交互配方库（按需局部查阅）

需要给展示页、仪表盘或悬浮工作台增加精致交互细节时，按需读取 `./references/micro-interaction-recipes.md`（含触发参数、中文提示词模板、`Operate/Persuade` 边界与 `prefers-reduced-motion` 退化）：
- **5 个核心配方**：液态玻璃选中胶囊（Liquid Pill Tab）、聚光 + 3D 微倾（≤4°）、边缘流光（Border Beam，全屏限 1 处）、点击展开放大（原位收回）、玻璃停靠栏（Glass Dock）。
- **3 个扩展配方**：数据唤醒（Count-Up）、模块自由拖动（悬浮吸附）、信息流加载（骨架屏扫光 + 错峰浮现）。
