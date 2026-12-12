---
name: modern-python
description: >-
  现代 Python 3.13（uv / pyproject.toml / ruff / pytest）工程规范与 Windows Nuitka/Inno Setup 便携瘦身打包。
  Use when 新建/重构 Python 项目或需要将 Python 程序打包为 Windows 安装包；
  由 project-conductor 按需调度，未开总控时仅在用户明确要求 Python 规范或打包时触发。
---

# Modern Python & Windows 打包规范

## 一、现代工具链（适配本机 Python 3.13 + `uv`）

1. **依赖与环境管理**：统一使用 `uv` + `pyproject.toml` 与锁文件，告别 `pip` 全局环境污染。
2. **代码质量与测试**：`ruff` 负责 Lint 与格式化，`pytest` 负责测试，关键函数补充显式类型注解。
3. **跨平台路径与 UTF-8**：文件操作优先用 `pathlib.Path`，统一使用 `python` / `python3`，禁止硬编码 `/`；所有文件读写显式 `encoding="utf-8"`，Windows CLI 脚本输出配置 UTF-8 防中文乱码。

## 二、Windows 分发与商业级打包

1. **轻量工具**：普通脚本或便携工具优先提供清晰 `.bat` 启动脚本与 `uv` 依赖清单。
2. **独立安装包**：需要最小体积、最快启动的 Windows 安装包时，采用 **`Nuitka folder mode (dist) + Inno Setup`**（避免慢启动单文件与多余黑窗）。

> 源自 `trailofbits/skills` + `affaan-m/everything-claude-code`；按需查阅 `./references/modern-python-guide.md`、`./references/python-installer-guide.md`。
