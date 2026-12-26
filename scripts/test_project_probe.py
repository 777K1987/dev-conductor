#!/usr/bin/env python3
"""scripts/project_probe.py 端到端单测。"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PROBE_PY = REPO_ROOT / "scripts" / "project_probe.py"


def run_probe(target: Path, *extra_args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(PROBE_PY), str(target), *extra_args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )


class TestProjectProbe(unittest.TestCase):
    def test_probe_detects_stack_commands_and_ac_gap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                '{"name":"demo","scripts":{"dev":"vite","test":"vitest run"},"devDependencies":{"vite":"5","vitest":"2","typescript":"5"}}',
                encoding="utf-8",
            )
            (root / "src").mkdir()
            (root / "src" / "main.ts").write_text("console.log('hi')\n", encoding="utf-8")
            (root / "node_modules").mkdir()
            (root / "node_modules" / "pkg").mkdir()

            dev_dir = root / "docs" / "dev"
            dev_dir.mkdir(parents=True)
            (dev_dir / "SPEC.md").write_text("- [ ] `AC-001` 首屏可用\n- [ ] `AC-002` 导出成功\n", encoding="utf-8")
            (dev_dir / "PLAN.md").write_text("- [x] Task 1 | AC-001\n- [ ] Task 2\n", encoding="utf-8")

            res = run_probe(root)
            out = res.stdout
            self.assertIn("Node.js + TypeScript + Vite + Vitest", out)
            self.assertIn("npm run test", out)
            self.assertNotIn("node_modules/", out)
            self.assertIn("已完成=1 待办=1", out)
            self.assertIn("AC-002", out)

    def test_probe_runs_on_self_repo(self):
        res = run_probe(REPO_ROOT)
        self.assertIn("Antigravity Plugin", res.stdout)
        self.assertIn("scripts/audit_plugin.py", res.stdout)

    def test_probe_env_reports_hardware_and_toolchains(self):
        res = run_probe(REPO_ROOT, "--env")
        out = res.stdout
        self.assertIn("Environment Probe", out)
        self.assertIn("系统/CPU:", out)
        self.assertIn("内存/磁盘:", out)
        self.assertIn("已就绪工具链:", out)
        self.assertIn("量机选型提示:", out)


if __name__ == "__main__":
    unittest.main()
