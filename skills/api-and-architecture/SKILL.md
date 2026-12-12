---
name: api-and-architecture
description: >-
  设计稳定 API/前后端契约、数据库 Schema/无损迁移、深模块架构或重构提延展性。
  Use when 新建后端/多模块/数据库项目或重构臃肿代码；由 project-conductor 按需调度，
  未开总控时仅在用户明确要求架构/建表/接口设计时触发。
---

# API & Architecture（稳定契约 + 深模块 + 数据库迁移）

## 一、接口与数据契约（Addy Osmani 精髓）

1. **正确用法容易、错误用法困难**：接口命名与参数设计清晰一致，不让调用方猜。
2. **先定契约再写实现**：前后端或模块间先明确请求/响应类型、状态码与错误格式。
3. **向后兼容演进**：修改公开 API 或数据库 Schema 时，优先新增可空/带默认值的字段，不直接破坏老字段。

## 二、深模块与可延展架构（Matt Pocock 精髓）

1. **追求“深模块”（Deep Module）**：接口窄、内部职责完整，消灭只会一层套一层透传的浅封装。
2. **接口即测试边界**：优先围绕稳定的模块接口写测试，而不是把测试绑死在内部私有实现上。
3. **按业务域高内聚**：把一起变化的代码放一起；不为假想需求提前建多余抽象（1 个实现不抽 adapter，出现第 2 个真实实现再抽）。
4. **同步落盘**：关键模块边界、核心表结构与扩展点必须同步写入 `docs/dev/ARCHITECTURE.md`。

## 三、数据库建表与无损迁移铁律（SQLite / Postgres / ORM 通用）

1. **建表规范**：必备显式主键、`created_at` / `updated_at` 与必要约束/索引。
2. **向后兼容演进**：新增字段优先可空或带默认值；严禁直接删除/改名已有列导致老数据或在线逻辑崩溃。
3. **破坏性变更流程**：严格走 **扩展 → 回填 → 切换 → 清理**；执行迁移前先备份数据并写清回滚 SQL/步骤。

## 四、防静默吞错边界（Fail Fast & Loud）

1. **严禁空 `catch {}` 吞异常**：错误必须在边界处尽早暴露并保留上下文。
2. **内外报错分离**：区分内部诊断日志与给用户的可读报错提示，绝不向终端用户吐出内部堆栈。
3. **外部调用设保护**：调用外部 API、网络或磁盘时必须设置超时与明确降级/退避重试边界。
4. **只在系统边界防御（禁内部过度兜底）**：仅在外部边界（用户输入、第三方 API、文件/数据库、密钥）做校验保护；内部可信模块出错直接暴露，不层层重复判空或写假 fallback 掩盖真 Bug。严格按 `docs/dev/SPEC.md` 防护级别落代码：`L1 本地自用`保持轻量，不硬塞重型重试框架或企业级兼容层。

> 源自 `addyosmani/agent-skills` + `mattpocock/skills` + `affaan-m/everything-claude-code`；按需查阅 `./references/api-design-guide.md`、`./references/improve-architecture-guide.md`、`./references/codebase-design-guide.md`、`./references/database-migrations-guide.md`、`./references/error-handling-guide.md`。
