---
name: api-and-architecture
description: >-
  设计简洁深模块、天生不卡顿的异步架构、稳定 API/Schema 无损迁移与去叠甲重构。
  Use when 新建后端/多模块/数据库/桌面与全栈架构或重构臃肿卡顿代码；由 project-conductor 按需调度，
  未开总控时仅在用户明确要求架构/建表/接口设计时触发。
---

# API & Architecture（深模块 · 去叠甲 · 天生流畅）

**核心品味：好结构让 Bug 与卡顿从源头消失，而不是靠层层防御性代码和事后缓存补丁硬撑。**

## 一、写软件反叠甲 4 条正面准则

1. **数据结构消灭分支（Make Illegal States Unrepresentable）**：用清晰的状态枚举、联合类型或约束建模，让非法状态无法表达；出现 3 层以上 `if/else` 补丁或状态标志位时，先重构数据结构。
2. **边界一次解析，内部完全信任（Parse, Don't Validate）**：外部输入只在最外层入口校验并转为干净结构；内部模块直接信任消费，不层层重复判空、不写吞错 `try/catch` 假兜底。
3. **深模块，砍薄壳（Deep Modules）**：接口极简、内部职责完整；按业务域高内聚，不为假想的未来需求建只有 1 个实现的 `Adapter / Factory / BaseManager` 透传壳。
4. **按 `SPEC.md` 级别保持克制**：`L1 本地自用` 轻快直白、零多余胶水；`L2/L3` 按真实需求补齐鉴权、限流与高可用。

## 二、天生不卡顿 3 条前置架构原则（写第一行代码就遵守）

1. **UI 主线程永不阻塞**：文件 IO、网络请求、AI 调用、图像/全盘扫描一律放异步/后台线程/Worker；超过 **300ms** 的操作提供实时进度反馈与可取消入口，杜绝点击后界面假死。
2. **首屏秒开，重资源按需懒载**：程序启动只加载当前画面必需的最小数据，副窗、历史记录与重依赖延后加载，避免把整个启动链路串行卡死。
3. **高频事件与大列表默认保护**：拖拽、输入、滚动默认防抖/节流或走 GPU 合成属性（`transform`/`opacity`），超百条数据默认分页或虚拟滚动；无独显/核显环境主动避开大面积实时模糊与 CPU 软绘高频动画。

## 三、稳定接口与向后兼容契约

1. **先定契约再写实现**：入参/出参、错误码与命名一致，围绕稳定外部契约写测试。
2. **数据库建表与无损迁移**：表配显式主键、`created_at`/`updated_at` 与必要索引；演进优先可空或带默认值字段；破坏性改列走 **扩展 → 回填 → 切换 → 清理** 并备好回滚步骤。
3. **错误清晰暴露（Fail Fast & Loud）**：内部尽早暴露上下文，对外给可读人话提示，外部调用必设超时。关键边界与表结构同步写入 `docs/dev/ARCHITECTURE.md`。

> 源自 `addyosmani/agent-skills` + `mattpocock/skills` + `affaan-m/everything-claude-code`；按需查阅 `./references/api-design-guide.md`、`./references/improve-architecture-guide.md`、`./references/codebase-design-guide.md`、`./references/database-migrations-guide.md`、`./references/error-handling-guide.md`。
