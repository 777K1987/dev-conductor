---
name: ui-ux-pro-max
description: "前端 UI 第 2 步（检索设计规范）：通过本地 search.py 检索 80 风格/194 色板/74 字体/130 UX 规则与 22 技术栈规范。视觉定调后由 project-conductor 按需调度，不用于未开总控的普通问答。"
---

# UI/UX Pro Max（第 2 步：检索设计规范）

本地设计知识库检索工具（跨平台相对路径）。**省 Token 铁律：只针对当前页面做 1~2 次精准查询，绝不把整份词库输出全塞上下文。**

在 4.1 正式 UI 项目中，先核对同类产品与设计案例查看记录，再由 gate.py ui-search 调用本技能保存查询和命中项，不能用通用风格建议替代实际案例。工作台优先按 ux、typography、color 精准检索。用设备、用户任务和操作频率筛选，舍弃营销 Hero 或不适用的移动端反馈。

## 常用检索命令

> 以下 `<skill-dir>` 请解析为本 `SKILL.md` 所在目录（脚本位于 `./scripts/search.py`）；macOS/Linux 如无 `python` 命令可改用 `python3`。

```bash
# 1. 生成项目级设计系统（配色 + 字体 + 风格）
python "<skill-dir>/scripts/search.py" "<product_type> <keywords>" --design-system -p "Project Name"

# 2. 按领域检索（domain 可选: ux, style, color, typography, chart, landing, product）
python "<skill-dir>/scripts/search.py" "<keyword>" --domain ux -n 5

# 3. 按技术栈检索（stack 可选: react, nextjs, vue, tailwind, html-tailwind 等）
python "<skill-dir>/scripts/search.py" "<keyword>" --stack react -n 5

# 4. 导出标准 CSS Tokens 并持久化项目级设计系统（强推荐，防多页风格割裂）
python "<skill-dir>/scripts/search.py" "<product_type> <keywords>" --design-system --tokens css --persist -p "Project Name" --output-dir "<project-root>"
```
*(本机 `python` / `python3` 可用；导出的 CSS 变量请落地进项目全局样式并同步精简记录到 `docs/dev/DESIGN.md`，确保所有页面 100% 同源统一)*

> 完整参数与持久化选项见 `./references/full-guide.md`；速查与规则见 `./references/quick-reference.md` 与 `./references/pro-rules.md`（按需局部读取）。
