# 4.1 项目操作手册

安装器将 gate.py 放在宿主配置目录的 dev-conductor 下，Antigravity 使用插件 scripts 目录。使用宿主已安装的 Python 3.10+ 运行脚本的绝对路径，工作目录设为目标项目根或传 --root。只运行受信安装目录下的程序。下文的 gate.py 为该路径的简写。

1. 总控自检运行 gate.py doctor，再核对宿主的钩子注册、信任、真实唤醒和续接。总控检查更新运行 gate.py updates，只查询版本标签。总控恢复项目运行 gate.py resume，核对项目标识、next_task、revision 和实际文件，待核验返回 2。
2. 新项目或首次接入中重开发，用 gate.py init --kind desktop。按最终交付物选 desktop、web、mobile、miniapp、cli、service 或 library。无界面须给 --reason。已有 STATE.json 不能重建。仅做咨询、规划或普通小改不强建索引。旧账本先对照原项目书和实际授权。相对路径默认从 docs/dev 算起，.dev-conductor 可设置 ledger_dir=custom/ledgers。
3. SPEC.md 每项承诺一个 AC-001 格式编号。RESEARCH.md 记录来源、复用和许可结论。TOOLS.md 记录用户看过的建议，包括“推荐、取舍、费用、安装、数据”。涉及界面在 DESIGN.md 包含“页面、导航、交互、空状态、错误”，生成可点击 prototypes/index.html。ARCHITECTURE.md 记放弃方案及数据流。PLAN.md 中每条任务与对应编号同一行，例如 M1-1 AC-001 UI 选镜。详细进度放 PROGRESS.md，避免勾选导致已确认的计划内容变化。
4. 写临时 JSON 对象，再用 gate.py record --rev 0 --from-file draft.json。每次先读取最新 revision，只提交需要更新的字段。acceptance 整体替换，须保留其他条目。同一旧版本写入会失败，合并后再提交。示例内容需据实际填写：

```json
{
  "sample": true, "network": false, "next_task": "确认镜头来源及页面",
  "acceptance": {
    "AC-001": {"task":"M1-1","verify":"点选旁白，核对原片时间码","requires_real":true}
  }
}
```

5. 有样本选择时 sample 设 true 并写 SAMPLES.md。联网外发时 network 设 true 并写 NETWORK.md，列明批准的字段和服务。若纯后台需求文字有 UI 关键词，须补 ui_review 说明已复核原因。新项目须评估清楚适用项，禁止用虚假豁免消除缺项。
6. 只在已有明确授权后用 gate.py approve --rev 1 --scope scope --confirmation "用户确认所在轮次与实际摘要"。依次按需记录 scope、tools、prototype、sample、network、implementation，分别绑定相应文档摘要。每次采用最新修订号。不把样本确认扩大成界面或实施确认。用户已一次明示确认多项，可按范围分别记录，无须重复询问。修改相应文件后重新核验。
7. 正式业务改动前执行 gate.py check，返回 2 时先补缺失项。仅限试验的验证材料与正式实现分开存放。对明确小改不扩大原授权。发生写冲突先比对，禁止直接覆盖 STATE.json。跨机使用同一份项目记录或正常版本合并，锁只协调共享同一文件系统的写入者。
8. 实测后为每个条目补 environment、version、sample_type（real/demo/synthetic）、result（passed/failed）、evidence（相对文件路径）。缺省要求 real，只有用户明确接受合成样本的验收项才将 requires_real 设为 false。有 UI 时顶层 screenshot 记录截图相对路径。VERIFICATION.md 写命令、结果和未测项。交付前执行 gate.py deliver，人工复查证据内容和确认来源。通过只能证明结构、版本及文件引用符合条件。
9. 移动项目要连同允许迁移的证据、状态、规则版本和依赖锁一起移动。保持文件名大小写与相对路径。禁止同步本机凭据、宿主信任、会话、原始私有数据和绝对路径。新机重测依赖与运行方式。

仅界面专项见 ui-research.md。v4.0 已确认的非界面记录保持不变。
