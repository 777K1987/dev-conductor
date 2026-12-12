---
name: security-and-release
description: >-
  上线前 OWASP 安全审计（防密钥泄露/注入/越权）与生产构建/Docker/环境变量/回滚发布检查。
  Use when 涉认证敏感数据或准备打包部署上线时；由 project-conductor 按需调度，未开总控时仅在用户明确要求安全或发版检查时触发。
---

# Security & Release（安全体检 + 发布最后一公里）

> **按 `docs/dev/SPEC.md` 防护级别裁剪**：`L1 本地自用`仅守底线（不泄露密钥、不误删数据、有 DB 时用参数化 SQL），**不硬塞**多用户鉴权、CORS 与 Docker；`L2 团队分发`补齐易用性、防误操作与一键启动/带版本号安装包；`L3 公网/多用户上线`跑满以下全部清单。

## 一、安全底线检查（OWASP & 防泄露）

1. **密钥与配置**：严禁硬编码 API Key/密码或暴露到前端/日志/Git；必须提供 `.env.example` 并在 `.gitignore` 忽略 `.env`。
2. **输入与注入防护**：所有外部输入与 API 参数做严格校验；SQL 必用参数化查询；防 XSS 与路径穿越；文件上传校验类型与大小。
3. **认证与越权防护**：敏感接口必校验身份与资源归属权（防 IDOR 越权）；错误信息不向用户吐出内部堆栈；生产环境 CORS 禁止无脑 `*`。
4. **依赖体检**：发布前检查核心依赖漏洞摘要（如 `npm audit` / `pip-audit`）。

## 二、打包与发布就绪清单

1. **生产构建实测**：必须跑通真实 `build` 与生产模式启动验证，不只看 dev 模式。
2. **环境与文档**：启动命令、必需环境变量、健康检查入口与最小 README 运行说明清晰可用。
3. **容器与回滚**：Docker 优先多阶段构建、非 root 运行、配 `.dockerignore`；变更数据或线上发布前写清**回滚步骤**。
4. **版本同步与成品命名**：核对配置文件、UI 展示与 `CHANGELOG.md` 版本号一致；打包/便携包产物文件名必须带版本号（如 `app-v1.2.0.zip`），一眼分清最新版。

> 源自 `addyosmani/agent-skills` + `affaan-m/everything-claude-code`；按需查阅 `./references/security-guide.md`、`./references/deployment-guide.md`。
