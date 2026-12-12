#!/usr/bin/env python3
"""scripts/install.py 跨软件安装与卸载端到端测试。"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INSTALL_PY = REPO_ROOT / "scripts" / "install.py"


def run_install(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(INSTALL_PY), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )


class TestInstall(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_dry_run_writes_nothing(self):
        run_install("--target", "all", "--home", str(self.home), "--dry-run")
        self.assertEqual(list(self.home.iterdir()), [])

    def test_antigravity_install_and_uninstall(self):
        run_install("--target", "antigravity", "--home", str(self.home))
        dst = self.home / ".gemini" / "config" / "plugins" / "dev-conductor"
        self.assertTrue((dst / "plugin.json").is_file())
        self.assertTrue((dst / "hooks.json").is_file())
        self.assertTrue((dst / "rules" / "AGENTS.md").is_file())
        self.assertTrue((dst / "skills" / "project-conductor" / "SKILL.md").is_file())
        self.assertEqual(list(dst.rglob("*.pyc")), [])

        run_install("--target", "antigravity", "--home", str(self.home), "--uninstall")
        self.assertFalse(dst.exists())

    def test_codex_and_gemini_idempotent_and_safe_uninstall(self):
        codex_agents = self.home / ".codex" / "AGENTS.md"
        codex_agents.parent.mkdir(parents=True, exist_ok=True)
        codex_agents.write_text("# My Custom Codex Rules\nKeep this.\n", encoding="utf-8")

        gemini_md = self.home / ".gemini" / "GEMINI.md"
        gemini_md.parent.mkdir(parents=True, exist_ok=True)
        gemini_md.write_text("# My Gemini Rules\nKeep this too.\n", encoding="utf-8")

        run_install("--target", "codex,gemini-cli,agents", "--home", str(self.home))
        run_install("--target", "codex,gemini-cli,agents", "--home", str(self.home))

        self.assertTrue((self.home / ".codex" / "skills" / "project-conductor" / "SKILL.md").is_file())
        self.assertTrue((self.home / ".gemini" / "skills" / "project-conductor" / "SKILL.md").is_file())
        self.assertTrue((self.home / ".agents" / "skills" / "project-conductor" / "SKILL.md").is_file())
        self.assertTrue((self.home / ".agents" / "dev-conductor-AGENTS.md").is_file())

        codex_text = codex_agents.read_text(encoding="utf-8")
        self.assertIn("# My Custom Codex Rules", codex_text)
        self.assertEqual(codex_text.count("<!-- dev-conductor:start -->"), 1)

        gemini_text = gemini_md.read_text(encoding="utf-8")
        self.assertIn("# My Gemini Rules", gemini_text)
        self.assertEqual(gemini_text.count("<!-- dev-conductor:start -->"), 1)

        run_install("--target", "codex,gemini-cli,agents", "--home", str(self.home), "--uninstall")
        self.assertEqual(codex_agents.read_text(encoding="utf-8"), "# My Custom Codex Rules\nKeep this.\n")
        self.assertEqual(gemini_md.read_text(encoding="utf-8"), "# My Gemini Rules\nKeep this too.\n")
        self.assertFalse((self.home / ".codex" / "skills" / "project-conductor").exists())
        self.assertFalse((self.home / ".gemini" / "skills" / "project-conductor").exists())
        self.assertFalse((self.home / ".agents" / "dev-conductor-AGENTS.md").exists())


if __name__ == "__main__":
    unittest.main()
