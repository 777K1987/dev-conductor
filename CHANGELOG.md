# Dev Conductor 变更日志

## [v5.2.0] - 2026-12-26
- **按需融合高杠杆实证与突破机制（主入口 `project-conductor/SKILL.md` 与 `hooks` 零改动，日常小改 0 副作用）**：
  - **`grill-me`（防理解跑偏 + `/reframe` 术语重写）**：面对长段口述、复杂需求或杂乱报错时，动代码前强制用自己的话独立复述目标、边界与问题本质；用户表达卡壳或索要专业表述时，先列 6~8 个领域专业术语及 1 句话解释再重写需求。
  - **`perf-and-observability`（10~100 倍上限反推 + Hillclimb 单变量迭代 + 防假提速）**：优化前先反推物理瓶颈与数量级重构上限（给出“局部快修 vs 架构提速”供拍板）；调优严守每次只改 1 个变量，没变快或破功能立刻回滚；每条性能结论必附多轮真实基准输出，排除热缓存/Debug 态/错误短路假提速，严禁口头保证。
  - **`api-and-architecture`（按需深度重构审视）**：仅在路线 E 重构或用户显式要求瘦身时启用——审视能否砍掉 30%~50% 冗余实现、迁移内部接口时同一波迁完调用方并删旧 API、动手前用测试锁行为且改完跑通全部核心真实流程并附实测输出。
  - **`systematic-debugging`（`Attack the Premise` 破前提 + 重复踩坑下沉约束）**：同一根因连修 2 轮仍挂时禁止写第 3 个补丁，先用 1 条只读探针证伪前 2 轮共同隐含前提再决定换路或停手；同类 Bug 在本项目第 2 次出现时，修通后提议补类型/Lint/断言永久拦截（征得同意再加）。
  - **`test-driven-development`（防空真 `vacuously true` + 只认实测输出）**：明确“被测核心函数返回空值或未执行时测试仍绿则立即重写”，解析器/状态机优先轻量不变量断言，所有通过/无回归结论必须附真实命令输出。

## [v5.1.0] - 2026-12-26
- **省 Token 三级按需视觉验收闭环（不搞一刀切，纯后端/逻辑改动 0 开销）**：
  - 确立 T0（纯后端/逻辑/文案微调完全跳过看图）→ T1（透明素材先跑 0 Token 机械预检，PASS 直接免看图）→ T2（可见 UI/桌面窗体/新角色形象仅在收尾由主模型审 1 张关键真机图，普通排版 `medium`、边缘/白边 `high`）分级分流。
- **新增纯标准库 0 依赖透明白边体检与去污染工具 `scripts/visual_audit.py`（及 5 项单测 `scripts/test_visual_audit.py`）**：
  - 无需安装 Pillow/NumPy/SciPy，纯 Python 3 标准库实现 RGBA PNG 编解码、软白边亮度跳变定量检测（自动豁免本身为白色的主体）、1~2px 硬白壳与孤立飞点识别、`--sheet-on-issue` 仅报警生成 1 张 4 宫格对照图（黑/品红/白/诊断热力图），以及多源 BFS 无损去白边 `defringe`（同时清零透明区 RGB 防缩放渗白）。
- **接入 Antigravity 原生克制型 `Stop` 视觉门禁（`hooks.json` + `scripts/conductor_hook.py`）**：
  - 仅在总控激活、正常收工（`NO_TOOL_CALL`）、`continuationActive=False`（最多提醒 1 次防循环）且本轮修改了强视觉文件/图像资产（或用户明确提出白边/UI 外观排查）却未在改动后执行任何视觉体检或看图时轻推提醒；纯后端/测试/工具层改动完全零干扰（端到端钩子单测扩展至 22 项）。
- **固定前后汇报骨架（告别不同会话输出飘忽）**：
  - 将“开场固定 3 行路线图（含巡检/审计）”与“收尾固定 4 段回执标题（`① 入口与成品 ② 改了哪里 ③ 怎么使用 ④ 版本、AC 对账与实测/视觉状态`）”直接写回主入口 `project-conductor/SKILL.md`（不依赖预读 `execution-details.md`，且严守 10.5KB 预算），同步在每轮持续锚点中点明 `3行开场与4段交付`。
- **补齐桌面透明窗/玩偶白边双根因与 Web 终审规范**：
  - 升级 `desktop-ui-craft`（区分素材层去污染与 Windows 渲染层禁用二值 `TransparencyKey`、改用 `UpdateLayeredWindow` + Premultiplied Alpha）、`webapp-testing`（轻量 DOM 几何自检 + `browser(flash)` 落盘与主模型终审 1 张图，按需推荐 `@yitec/renderlint` / `proofshot`）、`execution-details.md`（交付回执附截图路径或显式标未验证，防验收图入 Git）及 `install.py`（同步分发 `visual_audit.py`）。

## [v5.0.0] - 2026-12-26
- **主线重构为极简去叠甲架构（基于 `v4.1.2` 演进，移除重型 `gate.py / ui_gate.py` 拦截器，全面提纯）**：
  - 将 `project-conductor/SKILL.md` 瘦身至极薄路由地图（`≤10.5 KB`），同步压缩 `rules/AGENTS.md`（`≤2.4 KB`），在 `scripts/audit_plugin.py`（9/9 项）内置防膨胀体积上限守卫，负面禁令词大幅转为高信噪比正面原则。
- **本机硬件与工具链实时体检（`project_probe.py --env`）与量机最优工具选型**：
  - 新增纯标准库 0-Token 探针 `scripts/project_probe.py`（1 秒输出技术栈、真实命令、目录骨架、账本状态与 `AC` 缺口），支持 `--env` 同步探测 OS/CPU/内存/磁盘剩余/独显或核显虚拟显示及已装工具链（含 Windows WebView2），输出客观量机选型提示。
  - 升级 `search-first` 与 `desktop-ui-craft`：确立“体验与流畅高于零依赖”，结合本机实测条件选对口现代栈，无独显/核显与虚拟显示自动克制大面积实时毛玻璃与 60FPS 软绘动画；打通「本机已装 → `search_marketplace` → `find-skills`」三级能力外延。
- **去叠甲设计内核 + 天生不卡顿前置架构 + 4 条人性化操作标准 + `/simplify` 减法提纯**：
  - 升级 `api-and-architecture`、`perf-and-observability`、`systematic-debugging`、`writing-plans` 与 `requesting-code-review`：固化数据结构消灭分支、`Parse, Don't Validate`、UI 主线程永不阻塞（>300ms 配进度与取消）、首屏秒开与大列表分页、目标倒推薄垂直切片与 `/simplify` 减法审查。
  - 升级 `frontend-design-direction`、`desktop-ui-craft` 与 `webapp-testing`：补齐“一步直达、记住用户习惯、点击即时回音、现代组件控件”4 条操作人性化标准。
- **交付前“真实功能 + 体感实测 + 自动自愈”全档位闭环**：
  - 全档位默认用真实入口直接跑一遍改动功能，核查启动耗时、点击不假死、流程顺手与界面无错位；发现问题先自动定位根因修复并复测（同一根因最多自愈 2 轮）。
- **钩子根因修复与跨宿主安装器升级**：
  - `scripts/conductor_hook.py` 新增句首自然呼唤（“总控，…”）、退出表达（“总控不用了”）与基于 transcript `stat` 的同轮 O(1) 短路。
  - `scripts/install.py` 与 `install.ps1` 根治 Windows 子进程 PATH 缺失 `python` 导致的钩子 fail-open（源码仓保持纯净可移植，安装至 Antigravity 时自动锁定稳定解释器路径），并在安装至 `codex` / `gemini-cli` / `agents` 时同步 `project_probe.py`（全套单测 25 项通过）。

## [v4.1.2] - 2026-12-12
- 将交互改进建议并入现有原型，方便用户直接对比。局部改动须检查共享组件和全局样式的影响，未经确认保持其他已完成页面不变。
- 精简总控 UI 规则，沿用现有确认流程。

## [v4.1.1] - 2026-12-12
- 选择 UI 风格前，先让用户在同一场景中切换并操作 2～3 套小样。已有明确方向时，直接预览该方向。
- 优先评估气泡按键、玻璃质感、交互反馈和背景的搭配，按项目取舍。选定风格后，仍需单独确认完整原型。

## [v4.1.0] - 2026-12-12
- 增加同类产品实操、设计网站和本地 Skill 检索的分阶段检查。按项目上下文动态选取参考，说明适用性与局限，并核对可用性。
- 将参考证据、设计取舍、原型控件及验收编号关联。UI 落实结果与成品截图单独绑定，变更后重验。
- 非界面项目延续原有流程。旧版界面项目保留账本并补齐调研记录。

## [v4.0.0] - 2026-12-12
- 统一工具推荐、界面原型、授权范围和交付检查。新增项目索引、证据与修订冲突检测。
- 复用多宿主会话逻辑，支持明确退出、多项目歧义、独立安装、备份、冲突保护和回滚。Codex 增加 apply_patch 检查。
- 安装命令必须显式选择目标。升级旧版要提供干净基线，按宿主要求复核新钩子。完整操作见 README。

## [v3.9.0] - 2026-12-12
- **新增“开源成熟项目与功能借鉴”硬门禁（`search-first` 升级）**：
  - **三档分流触发**：新项目（🔴）与老项目中/重功能（🟡/🔴）在 `grill-me` 定向后、`writing-plans` 落盘前必过开源调研，🟢 轻任务跳过外部调研；严控主会话 1~3 回合快查，防空转烧额度。
  - **按场景匹配开源站点清单**：覆盖 `GitHub`、`Gitee`、`GitLab/Codeberg`、`npm/PyPI/Crates.io/pkg.go.dev`、`Hugging Face`、`ModelScope 魔搭`、`Smithery/MCP`、`skills.sh/ClawHub`、`GreasyFork`、`Chrome Web Store`、`shadcn` 与 `DCloud 插件市场`。
  - **5 项评估 + 3 选 1 拍板 + 全链路账本固化**：统一评估 Star/近 1 年活跃度、License 合规（商业/闭源警示 GPL/AGPL）、覆盖度、技术栈匹配度与亮点避坑点，输出“直接复用二开 / 核心库+薄壳 / 借鉴自研”决策并记入 `docs/dev/ARCHITECTURE.md`；同步打通 `writing-plans/SKILL.md` 承接自查、总控门禁、持续钩子锚点与 `audit_plugin.py` 跨 Skill 契约校验。
- **触发钩子正则与规范自检修复**：
  - 修复 `scripts/conductor_hook.py` 触发边界 Bug：扩展 `EXIT_RE` 覆盖“不想用/别用/不要使用总控”，防止反向激活并解除对“请使用总控”的误拦（端到端测试扩展至 18 项）。
  - 统一 `rules/AGENTS.md` 回显口径为“6 行回显确认”，并将 `modern-python/references/python-installer-guide.md` 32 位编译示例更新为 `uv` 虚拟环境用法。

## [v3.8.0] - 2026-12-12
- **全面隐私脱敏与跨机可移植性升级**：
  - 移除所有硬编码本机路径与个人业务排除词，钩子非研发静默规则改为从本机环境变量 `DEV_CONDUCTOR_NON_DEV_REGEX` 或私有文件 `non-dev-keywords.txt`（不入库）可选加载。
  - 新增跨平台一键安装脚本 `install.ps1` / `install.sh` / `scripts/install.py`（支持 `antigravity`、`codex`、`gemini-cli`、`agents` 同步安装与无损卸载）。
  - 新增隐私与可移植性静态门禁 `scripts/check_privacy.py` 与安装器端到端测试 `scripts/test_install.py`。

## [v3.7.1] - 2026-12-12
- **防烧额度 3 项核心修复**：
  - **子代理模型分级与并发上限**：`project-conductor/SKILL.md` 与 `rules/AGENTS.md` 规定 `research` / `browser` 子代理强制 `Model="flash"` 且单轮最多并发 `1~2` 个，禁止 `research` 继承顶配规划模型批量扫仓库。
  - **钩子体量监测与防清零修复**：`scripts/conductor_hook.py` 新增 `25 步调用` 与 `250KB 活跃日志` 换新会话强提醒，修复用户再次提到“总控”时误清零轮次计数器的 Bug（端到端测试扩展至 17 项）。
  - **双模型规划节流与账本瘦身**：明确超 400 行源码禁整篇反复读、规划阶段严控 ≤10 步、账本严守 ≤40 行且 ≤4KB。

## [v3.7.0] - 2026-12-12
- **接入官方 `0kzh/glisse` 液态玻璃 Skill（Skill 数 `19 → 20`）**：新增 `skills/glisse/`（含官方组件、主题与规则文档），在路线 D 与专项专家库中按需调度，仅在 React 18+ 选定苹果液态玻璃风格时加载，平时零 Token 占用。
- **前闸门新增 UI 风格推荐机制**：升级 `frontend-design-direction/SKILL.md` 与 `DESIGN.md` 模板，出原型前结合 `Operate/Persuade` 与技术栈主动给出 2~3 套风格推荐供拍板。
- **沉淀 5+3 微交互动效配方**：在 `emil-design-eng` 新增 `references/micro-interaction-recipes.md`，归档液态玻璃选中胶囊、聚光微倾（≤4°）、边缘流光（单点聚焦）、点击原位展开收回、玻璃停靠栏及数据唤醒/自由拖动/骨架屏扫光配方与无障碍退化规范。

## [v3.6.0] - 2026-12-11
- **双层持续锚定 + 8 轮长会话防失忆**：升级 `scripts/conductor_hook.py`（端到端测试扩展至 14 项），同会话首轮/压缩恢复注入完整指令，后续每轮新输入注入 1 行 ~40 字超短持续锚点（~30 Token 锁死三档分流、路线图、门禁与 `AC` 对账）；同一上下文连续 ≥8 轮未换新时自动提醒落盘 `PROGRESS.md` 后开新会话。
- **项目级永久绑定与非标准路径发现**：支持项目根目录 `.dev-conductor` 空标记或 `ledger_dir=...` 自定义账本目录，并自动探测 1 层子目录 `*/docs/dev/`。
- **问句防误触发**：排除“调用总控了吗 / 总控生效了吗”等纯元问句误命中显式开机正则，保留 `/project-conductor` 精确唤醒。

## [v3.5.0] - 2026-12-10
- **钩子同上下文去重注入**：优化 `scripts/conductor_hook.py`（并同步升级 `scripts/test_conductor_hook.py` 至 11 项端到端测试），同一会话首次激活或 `/compact` 压缩恢复后才注入唤醒提醒，避免长对话每轮重复刷屏。
- **总控入口瘦身与细则下沉**：将 `project-conductor/SKILL.md` 从 `15.7 KB` 精简至 `12.0 KB`（降幅 ~22%），本机工具链、防挂死 4 铁律、SemVer/4 段回执与规则大扫除详单下沉至按需参考 `references/execution-details.md`。
- **`.antigravityignore` 硬拦截与新会话优先**：在 `references/templates.md` 与总控 Step 0 新增 `.antigravityignore` 模板（屏蔽依赖/缓存/lockfile/大音视频与 `.env*`，保留 UI 图标与真机截图可读），并在 Step 2 明确里程碑完成后“开新会话优于 `/compact`”。
- **批量合并与 Code Over Prose**：Step 2 强化同轮并行只读搜/读与 `edit_file(Edits)` 批量改；Step 3 纳入“Code Over Prose”规则大扫除，能用 Lint/类型/单测锁死的规范不再靠长文叮嘱。

## [v3.4.0] - 2026-12-08
- **接入原生 `hooks.json` 确定性触发钩子（彻底解决新会话不续接与压缩失忆）**：新增根目录 `hooks.json`（`SessionStart` + `PreInvocation`）与 `scripts/conductor_hook.py`，实现模式 1 精准续接（日常问答/非研发业务 0 误触发，显式口令或工作区存在 `docs/dev/` 时 100% 强制注入唤醒指令、轮内去重、支持“直接改”单轮放行与“退出总控”持久化关闭，并监听 `transcript.jsonl` 压缩计数抗 `/compact` 失忆）。
- **机械体检与端到端测试**：新增 `scripts/test_conductor_hook.py`（10 项真实 stdin/stdout 测试），`scripts/audit_plugin.py` 升级为 `8/8` 项全检，并更新 `rules/AGENTS.md` 协同指令。

## [v3.3.0] - 2026-12-07
- **全端 UI 前后双视觉闸门**：写进业务代码前，先用 Antigravity 内置 `generative_ui` 出直观可点击 HTML 原型给用户确认（辅以 `ui-ux-pro-max --preview` / `image-generator`）；交付前，**Web / Windows 桌面 / 小程序全端一律强制真机截图核查 5 项红线**（无截断折行、无重叠压扁、默认尺寸/DPI 正常、无刺眼白框白条、输入与空状态顺手），有问题当场修完复拍。
- **新增按需专家 Skill `desktop-ui-craft`（Skill 数 `18 → 19`）**：吸收 `agmmnn/desktop-feel` 精华（归档 3 份参考），确立 Windows 桌面 UI 选型首选 WebView2 / 禁 WinForms 手算坐标，彻底治理深色冒白滚动条、白下拉框、白标题栏与缩窗崩布局。
- **融合 `pbakaus/impeccable`（123K★）精华进 `frontend-design-direction`**：归档 `operate`/`layout`/`harden`/`craft-floor` 4 份参考，新增工具台 `Operate` 模式与人性化输入表单 6 条标准（标签居上、点选胶囊、拖图+`Ctrl+V` 粘贴、示例 placeholder、主题滚动条、可操作空状态）。

## [v3.2.0] - 2026-12-07
- **强化 `grill-me` 前置澄清闭环**：新增 **≥95% 方向信心门禁**（方向/边界必明、细节不纠结）、**6 维澄清清单**（真实目的与防 XY 问题、目标人群、运行场景、成功画面、V1 边界、隐性约束）、**大白话复述检验 + 默认假设显式报出**，老项目自动复用 `SPEC.md` 不重复问背景。
- **全链路 `L1/L2/L3` 防护分级与防过度防御**：在 `grill-me`、`SPEC.md` 模板、`api-and-architecture`、`security-and-release` 与 `project-conductor` 打通 `L1 本地自用` / `L2 团队分发` / `L3 公网商业` 分级；明确“只在系统边界防御，内部禁多余兜底”，避免给本地小工具硬塞企业级重防护。

## [v3.1.3] - 2026-12-07
- **验收提速与防后台挂死**：收紧 `project-conductor` 与 `test-driven-development`，日常 🟢/🟡 默认只跑受影响定向测试（`-qx`/`--lf`，目标 ≤1~2 分钟，禁堆砌无关重检查），仅 🔴 改共享底层/发版跑全量；补充 4 条防挂死铁律（快先慢后遇错即停、失败只补跑失败段、Worker/服务探针单独跑 + 15~30s 硬超时 + `taskkill /F /T /PID`、超 10s 命令必设 `NotificationTimeoutSeconds` 45~60s / 打包 120s）。

## [v3.1.2] - 2026-12-07
- **工具推荐频次收紧（防乱装）**：更新 `search-first`，明确新项目仅在开局集中推荐 1 套最优框架与核心工具、老项目首次接入仅给 1 次“换的好处与坏处”建议，用户拍板“不装/暂不换”后记入 `docs/dev/ARCHITECTURE.md` 不再重复追问。

## [v3.1.1] - 2026-12-07
- **禁静默凑合（免费专业工具优先）**：在 `search-first` 与 `project-conductor` 明确：当免费开源软件/CLI/引擎明显优于系统自带方案时，禁止静默降级硬搓，必须单问报备二选一（优先 `uvx`/`npx`/便携版/`winget` 零污染方案，获批再装）。
- **Windows 默认 UTF-8 防乱码**：在 `project-conductor` 与 `modern-python` 锁死源码无 BOM `UTF-8`、PowerShell 5.1 `-Encoding UTF8`、Python 显式 `encoding="utf-8"` / stdout UTF-8 与 `.bat` `chcp 65001 >nul` 规范（不修改系统注册表）。

## [v3.1.0] - 2026-12-07
- **验收链路省 Token 优化**：六阶段验证改为单条复合命令打包执行并按档位/改动类型裁剪（🟢 核心测试 / 🟡 构建+核心测试+`git diff --stat` / 🔴 满配）；收尾多账本并行编辑；为 `requesting-code-review` 与 `change-impact` 外派 `research` 子代理增加硬门槛（`>8` 文件或高危变更，优先 `flash` 并复用）；`webapp-testing` 约束为 Milestone 收尾集中跑 1 次。
- **自检收尾修复**：同步 `plugin.json` v3 描述文案、补回 `README.md` 第五节标题、在 `frontend-design-direction` 挂载 `./scripts/check-evidence.js` 并将 `emil-design-eng` 参考总行数修正为 `684`。

## [v3.0.0] - 2026-12-07
- **跨代升级为“流程总控 + 专项技术栈专家库”**（Skill 数 `14 → 18`）：新增 `codebase-onboarding`、`js-ts-react-patterns`、`modern-python`、`perf-and-observability` 4 个高星专项 Skill 并归档 7 份 GitHub 参考原文。

## [v2.6.0] - 2026-12-07
- **契约打通**：在 `grill-me`、`writing-plans`、`test-driven-development`、`requesting-code-review` 与 `templates.md` 中全链路打通 `AC-xxx` 编号验收标准、薄垂直切片、`DESIGN.md` 消费与反 Mock 假绿原则。
- **救回模板 & 去重瘦身**：在 `project-conductor/SKILL.md` 重新挂载 `./references/templates.md`，消除重复描述并保留全部核心规则。
- **0-Token 工程资产**：新增 `scripts/audit_plugin.py` 一键机械体检脚本、`assets/logo.svg` 与本 `CHANGELOG.md`。

## [v2.5.0] - 2026-12-07
- 融合 `intent-driven-development`、`incremental-implementation`、`spec-to-code-compliance`，加入“目的第一”铁律、🟢轻/🟡中/🔴重三档快慢车道与 `AC` 逐条对账锁。

## [v2.4.0] - 2026-12-07
- 新增 4 段式小白交付回执、SemVer 自动版本叠加与项目根目录 `CHANGELOG.md` 同步机制。

## [v2.3.0] - 2026-12-07
- 融合 `frontend-design`、`design-system`、`web-design-guidelines`，加入 `docs/dev/DESIGN.md` 视觉宪法、CSS Tokens 导出与真机去 AI 味走查。

## [v2.0.0 - v2.2.0] - 2026-12-07
- 补齐 `search-first`、数据库无损迁移、防吞错、代码化简、高危反向挑刺、六阶段验证与 1 分钟防复踩复盘；改为“手动开机 + 项目内自动续接”模式。

## [v1.0.0 - v1.3.2] - 2026-12-07
- 初始化 `dev-conductor` 插件，集成 `change-impact`、`api-and-architecture`、`webapp-testing`、`security-and-release` 及跨平台 `with_server.py`。
