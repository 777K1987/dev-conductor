---
name: desktop-ui-craft
description: >-
  Windows 桌面软件 UI 架构选型、原生桌面质感与防错位规范（防白滚动条/白下拉框/绝对坐标压扁 + 交付前强制真机截图核查）。
  Use when 开发或改造 Windows 桌面软件界面（WebView2 / Electron / Tauri / PyWebView / WPF / WinUI / WinForms / PyQt）；
  由 project-conductor 按需调度，未开总控时仅在用户明确要求优化桌面界面或修桌面排版时触发。
---

# Desktop UI Craft（桌面端防错位 + 原生质感 + 真机看图）

先核对真实桌面操作路径，落实主次、字阶、留白、焦点、撤销与错误恢复。对照 data-ui 编号逐项实测，写入 UI-RESULTS.json。

## 一、Windows 桌面 UI 选型铁律（从源头消灭白框与压扁）

1. **新桌面项目（深色 / 多图 / 工作台）**：首选 **桌面壳 + WebView2（HTML/CSS Flexbox & Grid）**（如 C# + WebView2 / Python + PyWebView / Tauri / Electron，Windows 10/11 系统自带 WebView2 Runtime 零大依赖），次选 WPF / WinUI 自适应 `Grid`/`StackPanel`；**严禁用 WinForms 硬画现代深色自定义皮肤**。
2. **维护已有 WinForms / Tkinter / Qt 老项目**：
   - 复杂新页面（如多图工坊、富表单面板）优先推荐在工作区**局部嵌入 `WebView2` 控件**，老代码无需重写即可获得现代主题与拖图能力。
   - 维护原生老表单时：**严禁硬写绝对坐标 `Location(x, y)` / `Size(w, h)` 排多控件**；强制使用 `TableLayoutPanel` / `FlowLayoutPanel` / `Dock` / `AutoSize` + `AutoScaleMode.Dpi`，中文标签禁用窄定宽，长状态文字独立占行或启用 `AutoEllipsis`。

## 二、消灭“白色拖动框 / 白标题栏 / 假网页感”（源自 `agmmnn/desktop-feel`）

1. **深浅主题 100% 统一**：HTML 根元素设 `color-scheme: dark`（或跟随主题）+ 自定义主题细滚动条（Win11 启用 `fluentOverlay`）；窗口原生标题栏同步深/浅色（`setTheme` / Win32 `DwmSetWindowAttribute`），严禁深色界面冒出刺眼纯白滚动条、白下拉框或白标题栏。
2. **窗口底线与启动体验**：必设合理 `minWidth` / `minHeight` 防止缩窗崩布局；窗口启动先隐藏、首屏绘完再显示并配主题底色，消灭白屏闪烁。
3. **原生桌面手感与防误触**：导航/侧边栏设 `user-select: none`（报错文本、ID、日志保持可选复制）；图标禁拖拽残影（`draggable="false"`）；屏蔽生产态浏览器右键菜单（输入框保留）；**加全局文件拖放守卫**防止拖入素材顶掉整个应用；按桌面信息密度收敛字号与内边距，补齐 `Tab` / `Esc` / `Ctrl+V` / `Ctrl+Enter` 快捷键。

## 三、桌面界面后闸门（交付前强制睁眼看真机截图）

凡新增或改动桌面 UI，**严禁只凭编译/命令行测试通过就交差**。交付前必须启动真实窗口（非全屏默认尺寸，核查 125%/150% DPI），用 `computer-use` 或窗口截图工具拍 1 张真机图并用 `read_file` 亲自肉眼核查 5 项红线：
1. **无文字截断或异常折行**（按钮、标签、状态栏全部完整）；
2. **无控件重叠、错位或被压扁**；
3. **默认非全屏窗口与常见 DPI 缩放下布局完整**；
4. **主题一致**（无刺眼原生白框、白滚动条、白下拉框、白标题栏）；
5. **输入与空状态顺手清晰**（拖放/粘贴引导与示例完整）。
发现任意缺陷当场修完并**复拍 1 张确认无误**才准交付。

> 源自 `agmmnn/desktop-feel`；按需查阅 `./references/desktop-feel-cheatsheet.md`、`./references/desktop-native-guide.md`、`./references/desktop-webview-quirks.md`。