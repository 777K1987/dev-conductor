# Project Conductor 精简账本模板（每份严格 ≤40 行，省 Token）

统一存放在项目 `docs/dev/` 下，只写硬核结论，不写废话。

## 1. `docs/dev/SPEC.md`
```markdown
# 需求与 MVP 边界
- **真实目的 / 痛点**：<1 句话说明为什么做、解决什么核心问题>
- **人群 / 场景 / 防护级别**：<给谁用> | <本机/局域网/公网> | `<L1 本地自用 / L2 团队分发 / L3 公网商业>`
- **V1 必做**：1. <核心1>  2. <核心2>
- **V2 延后（明确不做）**：<非核心功能>
- **验收标准（可观测）**：
  - [ ] `AC-001`：<核心场景真实可观测结果>
  - [ ] `AC-002`：<关键边界/自动化验证结果>
- **默认假设 & 理解信心**：<暂定的次要细节假设>（方向信心：≥95%）
- **变更记录（受阻时标 `[revised]`）**：无
```

## 2. `docs/dev/ARCHITECTURE.md`
```markdown
# 架构与防改坏红线
- **技术栈**：<框架/语言/测试工具>
- **开源借鉴与选型**：<参考的 GitHub/开源项目与协议、决策：复用二开/引入核心库/借鉴自研；不装或暂不换的工具亦记此行>
- **启动/验证命令**：`<启动命令>` | `<构建+测试命令>`
- **模块职责**：`<目录/文件>`：<1 句话职责>
- **耦合红线**：<改 A 必须同步检查/测试 B>
- **扩展预留**：<以后加新功能接在哪里>
```

## 3. `docs/dev/PLAN.md`
```markdown
# 实施计划
## Milestone 1：<薄垂直切片 — 先打通端到端主链路>
- [ ] **Task 1.1**：<目标> | 文件：`<path>` | 对应 AC：`AC-001` | 测试：`<测试命令>`
- [ ] **Task 1.2**：<目标> | 文件：`<path>` | 对应 AC：`AC-002` | 测试：`<测试命令>`
```

## 4. `docs/dev/PROGRESS.md`
```markdown
# 实时进度
- **当前阶段**：<Milestone X>
- **已完成**：<摘要>
- **下一步唯一任务**：<新会话第 1 件事>
- **踩坑记录**：<1 句话防复踩>
- **最近验证**：`<命令>` -> <通过/失败>
```

## 5. `docs/dev/DESIGN.md`（仅含 UI/前端项目启用，全站风格唯一事实源）
```markdown
# 视觉宪法与设计系统
- **选定风格 & 组件体系**：<Operate/Persuade；如 Apple Liquid Glass (glisse) / 克制现代效率风>
- **审美主张 & 唯一记忆点**：<受众/气质；全站只突出 1 处核心视觉记忆点>
- **色板 Tokens（CSS 变量）**：`--bg: #...` | `--surface: #...` | `--text: #...` | `--muted: #...` | `--accent: #...` | `--border: #...`
- **字体与字阶**：标题 `<Font>`（h1/h2/h3 比例）| 正文 `<Font>`（行宽 <80 字）
- **标尺与组件**：圆角 `<sm/md>` | 间距基数 `4px/8px` | 阴影 `<克制定义>`
- **去 AI 味禁令**：禁组件写死随机色值；禁蓝紫默认渐变/无意义毛玻璃/假编号/Emoji/假大空文案；必配 Loading/Empty/Error 三态
```

- 页面与导航、关键交互、空状态、错误恢复、原型路径 prototypes/index.html 与确认版本。

## 6. `CHANGELOG.md`（放项目根目录，最新记录放最上方）
```markdown
# 变更日志
*(SemVer 规则：大改/不兼容升 `X.0.0` | 新功能/改版升 `x.Y.0` | 修 Bug/微调升 `x.y.Z`)*

## [v1.1.0] - YYYY-MM-DD
- **改了哪里**：<用大白话写清新增/修复了什么>
- **怎么启动/使用**：<启动命令、访问地址或 1~2 步操作>
```

## 7. `.antigravityignore`（放项目根目录，硬拦截无关大文件与密钥，省 Token + 防泄露）
```gitignore
# 依赖、构建产物与缓存
node_modules/
dist/
build/
.next/
.cache/
__pycache__/
*.egg-info/
.venv/
venv/
coverage/

# 锁文件与大二进制/音视频/数据库（保留项目小图标与 UI 验收截图可读，禁全局拉黑 *.png/*.jpg）
package-lock.json
pnpm-lock.yaml
yarn.lock
uv.lock
*.mp4
*.mov
*.avi
*.mp3
*.wav
*.zip
*.7z
*.tar.gz
*.sqlite
*.db
*.pdf

# 敏感凭证
.env
.env.*
!.env.example
*.pem
*.key

# 若项目有大型原始媒体素材目录，按需追加：
# raw_media/
# videos/
```

## 8. `.dev-conductor`（可选，放项目根目录实现永久自动续接或自定义账本目录）
- **空文件**：放项目根目录即可永久绑定本项目（后续所有新会话自动续接总控）。
- **自定义账本目录**（适合账本不在根目录 `docs/dev/` 的项目）：
```ini
ledger_dir=custom/ledgers
```

## 9. v4 记录
按 portable.md 操作。TOOLS.md 包含推荐、取舍、费用、安装、数据。STATE.json 用 gate.py 更新。PLAN.md 每条任务和 AC 同行，保留 UI 任务。PROGRESS.md 记录进度，VERIFICATION.md 关联实测证据。
