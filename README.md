# Dev Conductor（项目研发总控）

面向开发者的极简、去叠甲、工具赋能型全生命周期研发总控插件：以极薄 `project-conductor` 地图为唯一入口，串联 `project_probe.py` 1 秒摸底、单问定目标、开源方案与 `Find Skill` 三级能力发现、深模块去叠甲编码、交付前真实功能实测与自动自愈、`/simplify` 减法审查与安全发布全闭环。

---

## 一、 触发规则速览（0 误触发）

- **平时完全静默**：日常问答、非研发类日常/业务/表格处理、临时小脚本不主动拉起总控。
- **手动开机 + 项目内自动续接（原生 `hooks.json` 确定性唤醒）**：
  1. 首次使用：输入 `/project-conductor`、说 **“用总控 / 启动总控”**，或句首直接呼唤 **“总控，…”**。
  2. 项目内自动续接与省 Token 视觉门禁：内置原生 `hooks.json`（`SessionStart / PreInvocation / Stop`）+ `scripts/conductor_hook.py` 确定性钩子（安装器自动适配本机稳定 Python 路径，同轮 O(1) 短路提速）；一旦项目存在 `docs/dev/`（含 1 层子目录）、`.dev-conductor` 绑定标记或同会话已开机，首轮与 `/compact` 压缩后注入完整指令，后续每轮注入超短持续锚点（≥8 轮 / ≥25 步 / ≥250KB 提醒开新会话）；仅在改动强视觉 UI/图像资产却未验图时，`Stop` 门禁最多轻推 1 次，纯后端/逻辑改动零干扰。
  3. **🟢轻 / 🟡中 / 🔴重三档分流 + 统一前后汇报 + 实测自愈**：开场固定 3 行路线图，收尾统一 4 段回执；改完用真实入口直接跑一遍改动功能，涉 UI/透明图像按需分级视觉验收（先跑 `visual_audit.py` 0-Token 预检，必要时收尾审 1 张真机图），发现报错/卡顿/白边自动定位根因自愈（最多 2 轮），通过后 `/simplify` 减法提纯并核对 `AC`。
  4. 随时放行：说 **“直接改 / 退出总控 / 总控不用了”** 立即跳过流程。

---

## 二、 7 条标准研发路线

| 路线 | 适用场景 | 核心执行链路 |
| :--- | :--- | :--- |
| **路线 A** | 从 0 到 1 新项目 | `grill-me`（单问+V1 MVP）→ `search-first`（开源成熟项目借鉴拍板）→ `api-and-architecture` → `writing-plans` → 编码+单测 → 真机验收 → `requesting-code-review` |
| **路线 B** | 老项目加功能 | `change-impact`（防改A错B）→ `grill-me` → `search-first`（🟡/🔴 必查开源方案）→ `writing-plans` → 编码+新旧同测 → diff 对账 → `requesting-code-review` |
| **路线 C** | 修 Bug / 排报错 | `systematic-debugging`（只读查根因）→ `test-driven-development`（先红灯复现）→ 最小修复 → 证据实测 |
| **路线 D** | 全端 UI 设计与改造 | `grill-me` → `frontend-design-direction`（风格推荐 + `generative_ui` 原型确认 + `DESIGN.md`）+ *(桌面叠加 `desktop-ui-craft`)* → `ui-ux-pro-max` + *(液态玻璃 React 叠加 `glisse`)* → 精准改 UI → **全端真机截图 5 红线核查** → *(按需)* `emil-design-eng` |
| **路线 E** | 重构 / 提延展性 | `grill-me` → `api-and-architecture` + `change-impact` → 安全网测试 → `writing-plans` → 小步重构 |
| **路线 F** | 安全与打包上线 | `grill-me` → `security-and-release`（OWASP 体检 + 生产构建 + 回滚方案）→ 证据实测 |
| **路线 G** | 微信小程序/小游戏 | `grill-me` → `search-first`（查开源模板与组件）→ `writing-plans` → 编码+单测 → `wechatide-skill`（编译/预览/取证）→ 证据实测 |

---

## 三、 项目内 `docs/dev/` 账本（防失忆、防改坏）

- `SPEC.md`：真实目的、人群/场景、`L1/L2/L3` 防护级别、V1/V2 边界、`AC` 验收标准与 ≥95% 理解信心确认。
- `ARCHITECTURE.md`：目录职责、开源借鉴与选型、耦合红线与一键验证命令（防改 A 错 B）。
- `PLAN.md`：带 `- [ ]` 复选框的里程碑任务列表。
- `PROGRESS.md`：当前进度、踩坑记录与新会话接续点。
- `DESIGN.md`（前端项目启用）：视觉宪法与 CSS Tokens，确保全站去 AI 味且多页风格统一。
- `.dev-conductor`（项目根目录，可选）：空文件即可永久绑定项目，或写 `ledger_dir=...` 指定自定义账本目录。
- `CHANGELOG.md`（项目根目录）：滚动人话变更日志；每次交付自动按 SemVer 叠加版本号并输出 **4 段式小白交付回执**（程序在哪 / 改了哪里 / 怎么使用 / 版本与实测状态）。

---

## 四、 拿来即用的 4 句启动口令

1. **新项目**：“用总控帮我从零规划并开发一个【xxx】，先用 `grill-me` 一次一问理清需求。”
2. **加功能**：“用总控给当前项目加上【xxx】，先做 `change-impact` 影响面盘点再动手。”
3. **修 Bug**：“用总控帮我排查修复【报错/现象】，先复现定位根因再修。”
4. **续跑进度**：“用总控读取 `docs/dev/` 进度，继续推进当前项目。”

---

## 五、 业务插件边界与专项专家库

- **业务插件与外部能力外延**：非研发类业务工作流交由对应独立插件处理；总控内核保持轻盈，遇陌生垂直领域按 **本机已有 → `search_marketplace` → 全局 `find-skills` (`skills.sh`)** 借力现成高质量 Skill。
- **0-Token 赋能工具**：
  - `scripts/project_probe.py`：1 秒输出项目技术栈、真实命令、目录骨架与 `docs/dev/` 状态；加 `--env` 同步探测本机 CPU/内存/磁盘/核显或独显与已装工具链，结合电脑真实配置给出不硬凑、不超配的最佳技术选型。
  - `scripts/visual_audit.py`：纯 Python 3 标准库 0 依赖透明图/玩偶白边体检与去污染工具（`inspect` 定量扫描软白边/硬白壳/飞点，PASS 直接免看图，报警生成 1 张 4 宫格高对比拼图；`defringe` 一键无损洗白边）。
- **专项技术栈专家库（6 个，按需加载）**：`codebase-onboarding`（探针摸底）、`js-ts-react-patterns`（JS/TS/React 规范）、`glisse`（苹果液态玻璃 React 18+ 组件规范）、`modern-python`（Python 3.13 + `uv` + Windows 打包）、`desktop-ui-craft`（Windows 桌面防错位 + 真机实测自愈）、`perf-and-observability`（性能诊断与结构化日志）。

---

## 六、 跨电脑与跨软件安装指南

### 给 AI 工具的一句话自动安装指引
在新电脑打开 Codex / Gemini CLI / Antigravity，直接发送以下指令即可自动完成下载与安装：
> 请帮我把 `https://github.com/777K1987/dev-conductor.git` 克隆到 `~/.dev-conductor-repo`（若目录已存在则执行 `git pull` 更新），然后阅读仓库里的 `README.md`，运行 `install.ps1`（Windows）或 `install.sh`（macOS/Linux）安装到 `all`（或 `codex` / `gemini-cli` / `antigravity`），完成后验证技能与规则已生效。

### 手动安装命令
支持一键安装到多台电脑及多种 AI 编程工具（零第三方依赖，仅需 Python 3.10+）：

```powershell
# Windows PowerShell（默认安装到 Antigravity）
.\install.ps1

# 同时安装到 Antigravity、Codex、Gemini CLI 与通用 .agents
.\install.ps1 -Target all
```

```bash
# macOS / Linux
./install.sh --target all
```

| 目标参数 `--target` | 安装位置 | 生效方式 |
| :--- | :--- | :--- |
| `antigravity`（默认） | `~/.gemini/config/plugins/dev-conductor/` | 原生 `hooks.json` + `rules/AGENTS.md` + 20 Skills 全生效 |
| `codex` | `~/.codex/skills/` + `~/.codex/AGENTS.md` | 幂等注入规则标记块，保留已有个人配置 |
| `gemini-cli` | `~/.gemini/skills/` + `~/.gemini/GEMINI.md` | 幂等注入规则标记块，保留已有个人配置 |
| `agents` | `~/.agents/skills/` + `~/.agents/dev-conductor-AGENTS.md` | 供其他兼容 `AGENTS.md` / `SKILL.md` 的工具引用 |

*(支持 `--dry-run` 预览与 `--uninstall` 无损卸载。)*

### 跨软件能力对照

| 能力 | Antigravity | Codex CLI / Gemini CLI / 其他 |
| :--- | :--- | :--- |
| 自动续接钩子 | `hooks.json` 确定性注入 | 依靠注入的 `AGENTS.md` / `GEMINI.md` 规则 + 项目 `docs/dev/` |
| UI 原型先审 | 内置 `generative_ui` | 输出可打开的本地单文件 HTML 原型或 ASCII 线框 |
| 浏览器真机验收 | 内置 `browser` 子代理 | `skills/webapp-testing/scripts/with_server.py` + Playwright |
| 单问澄清 | 内置 `ask_question` | 对话中直接单问并附推荐项 |

---

## 七、 隐私与本机自定义排除词配置

本仓库不包含任何个人路径、密钥或业务词。如需在特定电脑上让钩子对某些非研发关键词静默放行，可在**本机私有位置**配置（不会进入 Git 仓库）：

- 环境变量：`DEV_CONDUCTOR_NON_DEV_REGEX`（正则表达式）
- 或私有文件：`~/.config/dev-conductor/non-dev-keywords.txt`（每行一个关键词，`#` 开头为注释，可用 `re:` 前缀写正则）
