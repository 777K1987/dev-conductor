# Dev Conductor 4.1.2

面向研发项目的总控技能。说“总控，帮我规划一个项目”启动。在同一会话中可以继续说“下一步”。“直接改”跳过一轮，“退出总控”关闭本会话。引用指令、普通问答、未接入的日常任务无需开发流程。

## 4.1 · 从操作场景到原创界面

先看同类产品真实操作，再看设计网站案例，最后用本地 UI/UX Pro Max 校准。高级感要体现为清晰的层次、文字和留白，人性化要体现为可预期的操作、明确反馈和出错后能恢复。根据实际用户、核心任务、设备和使用限制动态选取参考，说明适配点和不适用之处。用户举例只用于当前项目，除非用户明确指定为通用偏好。

**选择 UI 风格时，先体验、后决定。** 在同一场景下提供 2～3 套可切换的小样，让用户亲自操作、查看反馈并撤销，再选择方向。已指定风格时直接演示该方向。优先评估气泡按键、玻璃质感、细腻的交互反馈与背景的搭配，按项目需要取舍。选定风格后再完善可点击原型，单独确认完整交互。

局部改动沿用现有规范。发现能明显减少步骤或误触、改善反馈的方案时，直接在原型里提供可操作的对比。检查共享组件和全局样式的影响，未经确认保持其他已完成页面的外观和交互不变。

[UI 调研与设计借鉴操作手册](skills/project-conductor/references/ui-research.md) 提供选站、字段和命令。界面项目依次执行 ui-search、ui-check、确认原型、check、真实验证、ui-seal、deliver。保留可复核的查看证据、设计取舍、原创落点及验收截图。新要求适用于已有 4.0 界面项目，保留原记录，补足后再确认。CLI、服务和纯库无需填写界面材料。程序能检查记录和证据关联，不能独立判断审美和来源真实性。

## 安装到指定软件

需要 Python 3.10+。在下载的仓库根运行下面命令。macOS 和 Linux 可以把 python 换为 python3。先用 dry-run 检查范围。安装只改选定用户目录，使用执行安装的 Python 解释器。请用稳定环境，别使用很快就会删除的虚拟环境。

~~~sh
python -B -X utf8 scripts/install.py --target codex --dry-run
python -B -X utf8 scripts/install.py --target codex
~~~

可选入口为 Windows 的 `./install.ps1 -Target codex` 或 Unix 的 `sh install.sh --target codex`。安装器不自动授信。在客户端审核新增的命令。更新 Python、机器、账号或路径后重新安装并复核。备份与旧软件设置可能包含敏感信息，只保存在本机。

| 目标参数 | 配置范围 | 自动化能力 |
| --- | --- | --- |
| codex | 默认用户目录 .codex | UserPromptSubmit 唤醒和续接，PreToolUse 检查已接入项目的 apply_patch |
| claude | .claude | UserPromptSubmit 提示，按规则运行检查器 |
| gemini-cli | .gemini | BeforeAgent 提示，按规则运行检查器 |
| antigravity | .gemini/config/plugins/dev-conductor | 原生 SessionStart 和 PreInvocation，按规则运行检查器 |
| agents | .agents | 纯技能与参考规则，需明确加载规则及手动检查 |

没有选定目标时不会安装。`all` 表示明确选择所有目标，不能用于单软件安装。非默认用户目录可用 --home 指定其父目录。各宿主有各自的信任、事件和插件加载设置。若宿主未加载脚本，使用显式入口和手动检查。切勿把一个宿主的信任记录复制给另一个。

## 升级、回滚与卸载

从 3.x 升级请保留一份与原安装一致的干净旧版源码。用新版脚本执行以下命令。安装器只接管与已知基线相符的文件，用户自行增加的其他文件保留。先比较差异，发生冲突时手工合并，不能把本地改过的目录当作可信原版。

~~~sh
python -B -X utf8 scripts/install.py --target codex --baseline ../dev-conductor-old --dry-run
python -B -X utf8 scripts/install.py --target codex --baseline ../dev-conductor-old
~~~

4.x 后续更新使用普通安装命令。按文件备份、读回校验与自动恢复。回滚恢复上一次实际变更，若本机文件又有变化则停止并提示。卸载只移除已托管文件和规则块。用户目录中的备份及会话状态保留。若系统异常断电，先保留安装目录、检查 install/backups 中的清单及锁文件，核对进程后再恢复。

~~~sh
python -B -X utf8 scripts/install.py --target codex --rollback
python -B -X utf8 scripts/install.py --target codex --uninstall
~~~

## 工作流与检查范围

1. 按实际影响区分小改、正式研发和独立试验。先确认最终交付形态、数据边界、权限和验收方法。修复问题先复现。小改以真实测试为主。
2. 做同类产品与开源方案调研，再向用户集中给出技术框架和核心工具建议。入选理由、成本、许可、安装和数据影响分别说明。用户确认某个样本不能自动批准开发或上传。
3. 桌面、网页、小程序和移动应用先确认页面、导航、操作路径、错误状态及可点击原型，再定实现计划。即使准备先做命令行验证，也要保留界面交付任务。
4. 开发前执行 check，交付前执行 deliver。缺条件时返回 2。项目记录只使用相对路径，按修订号更新。见[项目记录与命令实例](skills/project-conductor/references/portable.md)。
5. 在已建立 STATE.json 的项目内，Codex 的补丁钩子会检查业务文件变更。按规则允许记录、原型和明确放行的工作。Shell、MCP、外部编辑器等不由此钩子拦截，必须执行同一检查。其他宿主按本机能力提供提示。检查程序不能证明用户真的同意、图片是否正确或软件是否好用，需保留真实确认与实测证据。

## 自检与迁移

- **总控，自检**。在实际安装目录运行 gate.py doctor 核查文件摘要和注册。Codex 可执行 `python -B -X utf8 ~/.codex/dev-conductor/gate.py doctor`，Windows 使用展开后的用户目录。继续在客户端检查信任及实际消息响应。
- **总控，检查更新**。运行 `python -B -X utf8 scripts/gate.py updates`，仅检查 GitHub 版本标签，不自动安装。
- **总控，恢复项目**。运行 `python -B -X utf8 scripts/gate.py resume --root 项目路径`。迁移项目和授权证据，不复制宿主凭据、信任、运行目录或会话记录。多个候选项目先确认目标。不同机器并发编辑通过版本控制合并，单机修订锁只对共享相同文件系统的写入生效。

会话状态使用会话标识的摘要隔离。宿主提供轮次标识时按事件去重。缺少标识的提交事件每次处理，旧 PreInvocation 优先结合用户日志事件计数，完全相同且没有额外标识的事件无法可靠区分。支持 8 轮、可识别的 25 步或 250 KB 日志提醒，未知指标不会伪造。可选本机非研发过滤设置见 scripts/conductor_hook.py 的 load_non_dev_regex。

## 发布前验证

~~~sh
python -B -X utf8 scripts/verify.py
~~~

运行结构、隐私、真实子进程钩子、隔离安装、恢复、并发冲突、跨目录迁移、工具与设计规则及样本验收测试。使用干净副本运行，临时目录只保存虚拟测试数据。宿主协议测试不能替代各软件的真实安装验收。换机和升级后，在目标客户端复测“唤醒 → 继续 → 直接改 → 继续 → 退出”、另一会话独立、工作台未确认时阻止开发、命令行项目免设计、证据缺失禁止报通过。记录软件版本和结果。

[变更日志](CHANGELOG.md) · [总控主技能](skills/project-conductor/SKILL.md) · [安装脚本](scripts/install.py)
