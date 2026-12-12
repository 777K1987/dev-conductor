---
name: perf-and-observability
description: >-
  性能诊断优化（先测量再优化，防卡顿/慢查询/内存暴涨）与可观测性结构化日志工程。
  Use when 应用卡顿、接口慢、打包过大、或需要补充生产可排查日志与健康指标时；
  由 project-conductor 按需调度，未开总控时仅在用户明确要求性能优化或加日志时触发。
---

# Performance & Observability（先测后优 + 可观测性）

## 一、性能优化铁律（Measure Before Optimizing）

1. **先测量再动手**：严禁凭感觉盲目优化；先用真实计时、Profiler、Bundle 分析或 SQL 查询计划锁定前 1~2 个瓶颈。
2. **常见高频瓶颈**：N+1 查询、同步阻塞主线程、无分页全量加载、未压缩/未按需加载的超大资源包。
3. **前后数据对比**：每次优化必须给出改前与改后的真实耗时/体积对比，确认有收益且不破坏功能。

## 二、可观测性与结构化日志

1. **关键链路留痕**：关键业务动作与外部调用输出带上下文的结构化日志（时间戳、操作名、耗时、错误原因），**严禁打印明文密钥或敏感隐私**。
2. **健康检查入口**：长期运行服务提供最小 `/health` 检查，让报错可直接查日志定位而非靠猜。

> 源自 `addyosmani/agent-skills`；按需查阅 `./references/performance-guide.md`、`./references/observability-guide.md`。
