"""Portable acceptance tests for installation, offline evidence and host protocols."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import gate
import install


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "产品 A"
        self.root.mkdir()
        self.base = self.root / "docs/dev"

    def run_cli(self, script, *args, expect=0):
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", Path(__file__).with_name(script), *args],
                              capture_output=True, text=True, cwd=self.root, timeout=30, encoding="utf-8")
        self.assertEqual(proc.returncode, expect, proc.stdout + proc.stderr)
        return proc.stdout + proc.stderr

    def g(self, *args, **kw):
        return self.run_cli("gate.py", *args, **kw)

    def change(self, **kwargs):
        rev = gate.read(self.base/"STATE.json")["revision"]
        gate.atomic(self.root/"draft.json", gate.encode(kwargs))
        self.g("record", "--rev", str(rev), "--from-file", "draft.json")

    def fixture(self, desktop=True):
        if desktop:
            self.g("init", "--kind", "desktop")
        else:
            self.g("init", "--kind", "cli", "--reason", "纯文本终端批处理")
        notes = {"SPEC.md":"AC-001 用户可以运行试剪", "TOOLS.md":"推荐 FFmpeg 取舍 费用 安装 数据",
                 "RESEARCH.md":"local FFmpeg", "ARCHITECTURE.md":"local", "PLAN.md":"M1-1 AC-001 UI test",
                 "VERIFICATION.md":"manual review", "DESIGN.md":"页面 导航 交互 空状态 错误",
                 "prototypes/index.html":"<button>review</button>", "SAMPLES.md":"demo only",
                 "test.log":"checked", "shot.png":"test fixture"}
        for name, data in notes.items():
            gate.atomic(self.base/name, data.encode())
        if desktop:
            from test_ui import setup_ui
            setup_ui(self)
        self.row = dict(task="M1-1", verify="review", sample_type="demo", result="passed",
                        evidence="test.log", environment="isolated", version="1")
        self.change(acceptance={"AC-001": self.row}, screenshot="shot.png")
        for scope in ("scope", "tools", "implementation", "prototype") if desktop else ("scope", "tools", "implementation"):
            self.approve(scope)

    def approve(self, scope):
        rev = gate.read(self.base/"STATE.json")["revision"]
        self.g("approve", "--scope", scope, "--confirmation", "test approval", "--rev", str(rev))

    def test_prototype_and_demo(self):
        self.fixture()
        self.g("check")
        self.assertIn("样本", self.g("deliver", expect=2))
        self.row["sample_type"] = "real"
        self.change(acceptance={"AC-001": self.row})
        self.g("ui-seal", "--rev", "6")
        self.g("deliver")
        (self.base/"test.log").unlink()
        self.assertIn("证据文件", self.g("deliver", expect=2))
        (self.base/"prototypes/index.html").write_text("new")
        self.assertIn("prototype", self.g("check", expect=2))
        self.approve("sample")
        self.assertIn("prototype", self.g("check", expect=2))

    def test_cli_migration_stale_writer_and_plan(self):
        self.fixture(False)
        (self.base/"DESIGN.md").unlink()
        self.g("check")
        self.g("record", "--rev", "1", "--from-file", "draft.json", expect=2)
        moved = self.root/"new location"
        moved.mkdir()
        self.base.parent.rename(moved/"docs")
        self.g("resume", "--root", moved)
        (moved/"docs/dev/PLAN.md").write_text("AC-002")
        self.assertIn("AC-001", self.g("check", "--root", moved, expect=2))

    def test_invalid_path(self):
        self.root.joinpath(".dev-conductor").write_text("ledger_dir=../out")
        self.g("init", "--kind", "web", expect=2)
        self.assertFalse((self.root.parent/"out").exists())

    def test_rollback_injected_failure(self):
        meta = self.root/"meta"
        a, b = self.root/"a", self.root/"b"
        a.write_bytes(b"original")
        original_write = install.write_change
        def fail(path, data, root):
            if path == b:
                raise OSError("synthetic failure")
            original_write(path, data, root)
        with patch.object(install, "write_change", fail):
            with self.assertRaises(OSError):
                install.commit(self.root, meta, {a:(b"original", b"new"), b:(None, b"new")}, False)
        self.assertEqual(a.read_bytes(), b"original")
        self.assertFalse(b.exists())

    def test_real_installed_commands(self):
        for name in ["codex", "gemini-cli", "claude"]:
            self.run_cli("install.py", "--target", name, "--home", self.root)
            folder, rule, cfg, event = install.HOSTS[name]
            config = gate.read(self.root / folder / cfg)
            cmd = config["hooks"][event][-1]["hooks"][0]["command"]
            argv = cmd if os.name == "nt" else shlex.split(cmd)
            for n, text in enumerate(["总控", "继续", "不要使用总控"]):
                payload = dict(session_id="one", hook_event_name=event,
                               cwd=str(self.root), prompt=text, turn_id=str(n))
                proc = subprocess.run(argv, input=json.dumps(payload), encoding="utf-8", cwd=self.root,
                                      capture_output=True, timeout=10, check=True,
                                      env={k:v for k,v in os.environ.items() if k != "PLUGIN_DATA"})
                context = json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"]
                self.assertIn(["显式开机", "持续生效", "已退出"][n], context)
            self.assertTrue((self.root/folder/rule).exists())
            self.run_cli("install.py", "--target", name, "--home", self.root, "--uninstall")

    def test_rule_contract(self):
        skills = install.ROOT/"skills"
        for skill, required in {
            "project-conductor": ["gate.py check", "gate.py deliver", "STATE.json", "TOOLS.md", "DESIGN.md",
                                  "先体验、后决定", "可操作的小样", "主动在原型中提供可操作的对比",
                                  "未经确认不改变其他已完成页面", "共享组件和全局样式"],
            "writing-plans": ["gate.py check", "原型"],
            "search-first": ["TOOLS.md", "对话"],
            "frontend-design-direction": ["prototypes/index.html", "导航", "先体验、后决定",
                                          "可切换、可操作", "气泡按键", "玻璃质感", "界面背景"]
        }.items():
            text = (skills/skill/"SKILL.md").read_text(encoding="utf-8")
            for phrase in required:
                self.assertIn(phrase, text, skill)
