---
name: desktop-ui-craft
description: >-
  Windows 桌面软件量机选型、防卡顿原生质感、人性化操作体验与交付前真机功能/流畅度自愈。
  Use when 开发或改造 Windows 桌面软件界面（WebView2 / PyWebView / C# WPF / Tauri / Electron / WinForms / PyQt）；
  由 project-conductor 按需调度，未开总控时仅在用户明确要求优化桌面界面或修桌面排版时触发。
---

# Desktop UI Craft（量机选型 · 流畅原生感 · 真机自愈）

## 一、结合本机条件的 Windows 桌面选型（不硬凑，也不超配）

先看 `scripts/project_probe.py --env` 输出的硬件与工具链条件，按场景选最顺手且电脑扛得住的底座：
1. **现代桌面工作台 / 工具应用（首选 WebView2 现代前端界面）**：
   - **本机已有 WebView2 + Node/Python（0 新增编译环境）**：界面用 **Vite + React/Vue + 现代组件库** 跑在系统自带 **WebView2**（如 `PyWebView` 或轻量桌面壳）中，Python 仅做极薄后台接口且重计算放异步线程，**界面渲染交给原生 WebView2**，告别丑陋卡顿的原生手搓表单与 `.vbs` 弹网页。
   - **追求秒开原生 EXE / 高频系统交互 / 极低内存**：若本机已有 Rust + MSVC 可用 **Tauri**；若缺 5GB C++ 编译链或系统盘偏紧，优先推荐轻量 **.NET SDK (~200MB) + C# WebView2/WPF**，不拿 Python + PyInstaller 硬扛 60FPS 透明动画或全盘文件索引。
2. **维护已有 WinForms / Tkinter / Qt 老项目**：复杂新工作台推荐局部嵌入 `WebView2`；维护原生老表单统一用自适应布局（`TableLayoutPanel` / `FlowLayoutPanel` / `Dock` / `AutoSize` + `AutoScaleMode.Dpi`），不用绝对坐标硬排控件。

## 二、流畅原生质感与人性化体感（源自 `agmmnn/desktop-feel`）

1. **主题统一与核显友好**：HTML 根设 `color-scheme: dark`（或跟随主题）配主题细滚动条，窗口标题栏同步深浅色（`setTheme` / `DwmSetWindowAttribute`）；**无独显/核显或远程桌面环境**减少大面积多层 `backdrop-filter: blur()` 模糊与高频软绘重绘，保持跟手不掉帧。
2. **窗口体验与异步不卡死**：设合理 `minWidth`/`minHeight`、记住上次窗口位置与大小、首屏绘完再显示防白闪；所有文件/网络/扫描放后台线程，超 300ms 操作给进度与取消，绝不卡死窗口无响应。
3. **顺手桌面交互**：一步直达主工作区，导航设 `user-select: none`（日志/报错/ID 保持可复制）、图标 `draggable="false"`、加全局拖放守卫防文件顶掉应用，配齐 `Tab`/`Esc`/`Ctrl+V`/`Ctrl+Enter` 快捷键。

## 三、交付前真机功能 + 省 Token 视觉实测自愈（最多 2 轮）

仅在改动涉及可见窗口/布局/透明渲染或图像资产时视觉验收（纯后台逻辑改动跳过看图），只在收尾集中验 1 次：
1. **实测功能与体感**：启动真实窗口（默认尺寸，留意 125%/150% DPI），点击走完改动核心操作，核查**启动不拖慢、点击跟手无假死、流程顺手**；
2. **透明窗体 / 桌宠 / 玩偶防白边双根因体检**：
   - **素材层（0 Token 预检）**：透明 PNG/立绘先跑本插件 `scripts/visual_audit.py inspect <图或目录> --sheet-on-issue <临时目录>`。`PASS` 直接放行免看图；`WARN/FAIL` 用主模型 `read_file(..., MediaResolution="high")` 审生成的 **1 张** 4 宫格对照图（黑/品红/白/诊断热力图），可用 `visual_audit.py defringe <原图> <输出> [--erode-rim 1]` 或 `rembg -dc` 洗掉白底污染；
   - **渲染层（Windows 透明窗红线）**：含柔和/抗锯齿边缘的玩偶或悬浮窗**禁用二值 `TransparencyKey`**（必出锯齿白边），改用 `UpdateLayeredWindow` + `AC_SRC_ALPHA` + **强制 Premultiplied Alpha（`RGB = RGB * A / 255`）**，并按需关 DWM 默认边框阴影；
3. **主模型终审真机图**：用 `computer-use --image` 或实屏窗口截图（透明悬浮窗须压在**深色壁纸/高对比背景**上）落盘临时目录，由**主模型** `read_file` 审 **1 张**关键图（普通排版 `medium`，边缘/白边 `high`），核查无截断、重叠、白框白边；
4. 发现卡顿、错位或白边，**直接修根因并复测复检**（同根因最多自愈 2 轮，仍卡住再停手汇报）。

> 源自 `agmmnn/desktop-feel`；按需查阅 `./references/desktop-feel-cheatsheet.md`、`./references/desktop-native-guide.md`、`./references/desktop-webview-quirks.md`。
