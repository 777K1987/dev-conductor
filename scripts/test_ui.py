"""UI gate regression scenarios. Only synthetic records and mock screens are used here."""
import json
import struct
import zlib
import tempfile
import unittest
from pathlib import Path

import gate
import test_release


def png(color):
    def chunk(tag, content):
        return struct.pack(">I", len(content)) + tag + content + struct.pack(">I", zlib.crc32(tag+content))
    header = struct.pack(">IIBBBBB", 64, 64, 8, 2, 0, 0, 0)
    pixels = (b"\0" + bytes([color, 90, 150])*64)*64
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")


def sources(base):
    refs = []
    for i, (role, name, screen, action, response) in enumerate([
        ("product", "虚拟工作台甲", "草稿时间线", "点击字幕", "播放头定位到句首"),
        ("product", "虚拟工作台乙", "文稿编辑区", "选中词句", "高亮关联片段"),
        ("design", "模拟案例库", "编辑器侧栏", "展开详情", "次要操作收起"),
    ]):
        proof = f"proof/ref{i}.png"
        gate.atomic(base/proof, png(i))
        refs.append(dict(id=f"r{i}", role=role, name=name, url=f"https://fixture.example.org/screen/{i}",
                         fit=f"{screen}与用户的内容定位任务相符", limitation="设备尺寸有差异，须复核密度",
                         screen=screen, action=action, response=response, method="screenshot",
                         viewed_at="2025-01-01T08:00:00Z", locator=f"图{i}右侧", proof=proof))
    return dict(audience="内容审核员", device="键鼠桌面", task="视频剪辑工作台按字幕定位镜头",
                constraints="单手键盘操作，支持撤销", references=refs)


def setup_ui(case):
    base = case.base
    gate.atomic(base/"UI-SOURCES.json", gate.encode(sources(base)))
    case.g("ui-search", "--query", "keyboard navigation", "--domain", "ux")
    choice = dict(id="jump", page="审片台", ac="AC-001", refs=["r0", "r1", "r2"], skill_index=0,
                  adopt="保留原片锚点和可见焦点", reject="舍弃整屏时间线，避免遮挡人像",
                  original="旁白句旁显示来源与可撤销的替换按钮", why="减少操作时视线切换")
    gate.atomic(base/"UI-DESIGN.json", gate.encode(dict(choices=[choice],
        hierarchy="预览优先，时间码降低对比但仍可读", typography="等宽时间码与正文对齐",
        spacing="紧密列表与分组留白区分", feedback="选中后原片同步高亮",
        recovery="可撤销换镜并保留原稿", accessibility="键盘焦点可见且不依赖颜色")))
    gate.atomic(base/"prototypes/index.html", b'<button data-ui="jump">Review</button>')
    gate.atomic(base/"shot.png", png(80))
    gate.atomic(base/"UI-RESULTS.json", gate.encode(dict(results=[
        dict(id="jump", implementation="审片台/定位按钮", steps="键盘选句并回车",
             observed="选中镜头且焦点保留", screenshot="shot.png", status="passed")],
        visual="已核对时间码基线、主次与留白", usability="键盘可定位、撤销，长标题可读",
        environment="synthetic test harness", version="1")))


class UI(unittest.TestCase):
    run_cli = test_release.Release.run_cli
    g = test_release.Release.g
    fixture = test_release.Release.fixture
    change = test_release.Release.change
    approve = test_release.Release.approve

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.base = self.root/"docs/dev"

    def test_old_ui_cannot_pass_on_keywords(self):
        self.g("init", "--kind", "desktop")
        self.assertIn("UI-SOURCES.json", self.g("check", expect=2))
        self.g("approve", "--rev", "0", "--scope", "prototype", "--confirmation", "sample", expect=2)
        self.assertNotIn("prototype", gate.read(self.base/"STATE.json")["decisions"])

    def test_reject_unseen_and_missing_case(self):
        self.g("init", "--kind", "desktop")
        data = sources(self.base)
        for field, value in [("method", "login_wall"), ("action", "TODO"), ("proof", "../bad.png"),
                             ("viewed_at", "tomorrow"), ("url", "javascript:alert(1)")]:
            bad = json.loads(json.dumps(data))
            bad["references"][0][field] = value
            gate.atomic(self.base/"UI-SOURCES.json", gate.encode(bad))
            self.g("ui-search", "--query", "keyboard", expect=2)
        data["references"][0]["role"] = "design"
        gate.atomic(self.base/"UI-SOURCES.json", gate.encode(data))
        self.g("ui-search", "--query", "keyboard", expect=2)
        self.assertFalse((self.base/"UI-SKILL.json").exists())

    def test_ui_research_approval_and_tamper(self):
        self.fixture()
        self.g("check")
        (self.base/"proof/ref0.png").write_bytes(png(77))
        self.assertIn("ui-search", self.g("check", expect=2))

    def test_changes_reopen_review(self):
        self.fixture()
        source = self.base/"UI-DESIGN.json"
        data = gate.read(source)
        data["choices"][0]["refs"] = ["r0"]
        gate.atomic(source, gate.encode(data))
        self.g("ui-check", expect=2)
        self.g("check", expect=2)

    def test_no_empty_review_or_mismatch(self):
        self.fixture()
        self.row["sample_type"] = "real"
        self.change(acceptance={"AC-001": self.row})
        self.g("deliver", expect=2)
        self.g("ui-seal", "--rev", "6")
        self.g("deliver")
        (self.base/"shot.png").write_bytes(png(120))
        self.g("deliver", expect=2)
        (self.base/"shot.png").write_bytes(b"fake")
        self.g("ui-seal", "--rev", "7", expect=2)
        (self.base/"shot.png").write_bytes(png(120))
        outcome = gate.read(self.base/"UI-RESULTS.json")
        outcome["results"][0]["status"] = "failed"
        gate.atomic(self.base/"UI-RESULTS.json", gate.encode(outcome))
        self.g("ui-seal", "--rev", "7", expect=2)

    def test_prototype_must_link_decision(self):
        self.fixture()
        gate.atomic(self.base/"prototypes/index.html", b'<!-- data-ui="jump" -->')
        self.g("approve", "--rev", "5", "--scope", "prototype", "--confirmation", "test", expect=2)

    def test_source_order_relevance_and_offline(self):
        self.g("init", "--kind", "web")
        file = self.base/"UI-SOURCES.json"
        obj = sources(self.base)
        rows = obj["references"]
        rows[0]["viewed_at"] = "2025-02-01T08:00:00Z"
        gate.atomic(file, gate.encode(obj))
        self.g("ui-search", "--query", "keyboard navigation", expect=2)
        rows[-1]["viewed_at"] = "2025-02-02T08:00:00Z"
        rows[0].pop("fit")
        gate.atomic(file, gate.encode(obj))
        self.assertIn("fit", self.g("ui-search", "--query", "keyboard navigation", expect=2))
        rows[0]["fit"] = "Matches the review task"
        rows[0]["url"] = "local://authorized/screen1"
        gate.atomic(file, gate.encode(obj))
        self.g("ui-search", "--query", "keyboard navigation", expect=2)
        rows[0]["offline_reason"] = "Approved local capture, isolated environment"
        gate.atomic(file, gate.encode(obj))
        self.g("ui-search", "--query", "keyboard navigation")
        self.assertTrue(gate.read(self.base/"UI-SKILL.json")["results"])

    def test_cannot_pass_with_reference_as_final_screen(self):
        self.fixture()
        gate.atomic(self.base/"shot.png", (self.base/"proof/ref0.png").read_bytes())
        self.assertIn("参考图", self.g("ui-seal", "--rev", "5", expect=2))

    def test_mobile_requires_research_and_valid_skill(self):
        for kind in ("mobile", "miniapp"):
            folder = self.root/kind
            self.g("init", "--root", folder, "--kind", kind)
            self.assertIn("UI-SOURCES.json", self.g("check", "--root", folder, expect=2))
        self.fixture()
        source = self.base/"UI-DESIGN.json"
        data = gate.read(source)
        data["choices"][0]["skill_index"] = 999
        gate.atomic(source, gate.encode(data))
        self.g("ui-check", expect=2)
        data["choices"][0]["skill_index"] = 0
        data["recovery"] = "TODO"
        gate.atomic(source, gate.encode(data))
        self.g("ui-check", expect=2)

    def test_host_rejects_removing_approved_evidence(self):
        self.fixture()
        payload = {"hook_event_name": "PreToolUse", "session_id": "ui", "turn_id": "edit",
                   "cwd": str(self.root), "tool_name": "apply_patch",
                   "tool_input": {"command": "*** Add File: app.py"}}
        import os
        import subprocess
        import sys
        def patch_result():
            result = subprocess.run([sys.executable, "-B", "-X", "utf8", Path(__file__).with_name("conductor_hook.py")],
                env=dict(os.environ, PLUGIN_DATA=str(self.root/"data")), input=json.dumps(payload),
                capture_output=True, check=True, encoding="utf-8", timeout=10)
            return json.loads(result.stdout)
        self.assertEqual(patch_result(), {})
        (self.base/"UI-SOURCES.json").unlink()
        self.assertEqual(patch_result()["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_context_selects_references_without_product_allowlist(self):
        self.g("init", "--kind", "mobile")
        data = sources(self.base)
        data.update(audience="巡检员", task="弱网快速录入异常", device="戴手套触屏",
                    constraints="丢失网络不丢数据")
        data["references"].pop(1)
        for row in data["references"]:
            row.update(name="模拟巡检系统" if row["role"] == "product" else "表单交互样例",
                       screen="离线录入页", action="保存", response="本地排队等待同步",
                       fit="相同的离线提交任务", limitation="需加大按钮以适配手套")
        file = self.base/"UI-SOURCES.json"
        gate.atomic(file, gate.encode(data))
        self.g("ui-search", "--query", "offline feedback")
        for field in ("audience", "task", "device", "constraints"):
            gate.atomic(file, gate.encode({k:v for k,v in data.items() if k != field}))
            self.assertIn(field, self.g("ui-search", "--query", "offline feedback", expect=2))
        data["references"][0].pop("limitation")
        gate.atomic(file, gate.encode(data))
        self.assertIn("limitation", self.g("ui-search", "--query", "offline feedback", expect=2))

    def test_non_ui_commands_do_not_load_ui_research(self):
        import shutil
        import subprocess
        import sys
        stand_alone = self.root/"gate.py"
        shutil.copyfile(Path(__file__).with_name("gate.py"), stand_alone)
        for kind in ("cli", "service", "library"):
            folder = self.root/kind
            cmd = [sys.executable, "-B", "-X", "utf8", stand_alone]
            subprocess.run(cmd+["init", "--kind", kind, "--reason", "nonvisual", "--root", folder],
                           cwd=self.root, check=True, capture_output=True)
            check = subprocess.run(cmd+["check", "--root", folder], cwd=self.root,
                                   capture_output=True, encoding="utf-8")
            self.assertEqual(check.returncode, 2)
            self.assertIn("SPEC.md", check.stdout)
            self.assertNotIn("UI-", check.stdout)
            self.assertNotIn("ui_gate", check.stderr)
