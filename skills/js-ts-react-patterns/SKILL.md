---
name: js-ts-react-patterns
description: >-
  JS / TypeScript / React / Next.js 工程最佳实践（Vercel 96万安装级 React 规则 + 严格 TS 模式）。
  Use when 开发或审查 JS/TS/React/Node 前端或全栈代码；由 project-conductor 按需调度，
  未开总控时仅在用户明确要求 React/TS 规范或优化时触发。
---

# JS / TS / React 工程最佳实践

## 一、React / Next.js 关键规则（Vercel 精髓）

1. **消除请求瀑布流**：互不依赖的异步请求用 `Promise.all` 并行，不在组件内串行阻塞。
2. **控制打包与按需加载**：大体积组件/第三方库按需动态导入，避免首屏打包臃肿。
3. **减少无效重渲染**：派生状态直接计算不滥用 `useEffect`；避免在渲染中创建不稳定对象/函数引用。
4. **区分服务端与客户端状态**：敏感逻辑与重计算放服务端，客户端只留交互所需最小状态。

## 二、TypeScript / Node.js 关键模式

1. **严格类型与收窄**：拒绝滥用 `any`，优先 `unknown` + 类型守卫与可辨识联合类型（Discriminated Unions）。
2. **异步与错误边界**：外部请求必带超时/`AbortController`，统一结构化错误处理不吞异常。
3. **模块边界清晰**：按业务域组织导出接口，定期清理未使用的死依赖。

> 源自 `vercel-labs/agent-skills` + `affaan-m/everything-claude-code`；按需查阅 `./references/react-best-practices.md`、`./references/typescript-patterns.md`。
