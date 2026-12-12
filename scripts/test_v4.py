import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Scenarios(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / '项目 空格'
        self.root.mkdir()
        self.ledger = self.root / 'docs/dev'

    def invoke(self, script, *args, code=0, data=None):
        proc = subprocess.run([sys.executable, '-B', '-X', 'utf8', ROOT/'scripts'/script, *args],
                              cwd=self.root, env=dict(os.environ, PLUGIN_DATA=str(self.root/'data')),
                              input=json.dumps(data), capture_output=True, text=True,
                              encoding='utf-8', timeout=25)
        self.assertEqual(proc.returncode, code, proc.stdout + proc.stderr)
        return proc.stdout

    def gate(self, *args, code=0):
        return self.invoke('gate.py', *args, code=code)

    def install(self, *args, code=0):
        return self.invoke('install.py', '--home', self.root, '--target', 'codex', *args, code=code)

    def hook(self, prompt, turn, sid='chat', event='UserPromptSubmit', **kw):
        obj = dict(hook_event_name=event, session_id=sid, turn_id=turn,
                   cwd=str(self.root), prompt=prompt, **kw)
        return self.invoke('conductor_hook.py', data=obj)

    def test_turns(self):
        self.assertNotIn('总控', self.hook('“启动总控”怎么用', 0))
        self.assertIn('总控', self.hook('总控，启动项目', 1))
        self.assertNotIn('持续生效', self.hook('继续', 2, 'other'))
        for i in range(2, 10):
            msg = self.hook('继续', i)
            self.assertIn('持续生效', msg)
        self.assertIn('优先开新会话', msg)
        self.assertNotIn('持续生效', self.hook('继续', 9))
        self.assertIn('放行', self.hook('直接改', 10))
        self.assertIn('总控', self.hook('继续', 11))
        self.assertIn('退出', self.hook('不想用总控', 12))
        self.assertNotIn('持续生效', self.hook('继续', 13))

    def test_projects(self):
        for name in ('A', 'B'):
            d = self.root/name/'docs/dev'
            d.mkdir(parents=True)
            (d/'SPEC.md').write_text('a')
        self.assertIn('多个', self.hook('继续开发项目', 1))

    def test_isolation_rollback(self):
        cfg = self.root/'.codex/hooks.json'
        cfg.parent.mkdir()
        original = '{"hooks":{"UserPromptSubmit":[{"hooks":[{"type":"command","command":"existing"}]}]}}'
        cfg.write_text(original)
        self.install()
        self.install()
        self.assertEqual(len(json.loads(cfg.read_text())['hooks']['UserPromptSubmit']), 2)
        self.assertFalse((self.root/'.gemini').exists())
        self.install('--rollback')
        self.assertEqual(cfg.read_text(), original)

    def test_conflict(self):
        self.install()
        f = self.root/'.codex/skills/project-conductor/SKILL.md'
        f.write_text('user version')
        self.install(code=2)
        self.assertEqual(f.read_text(), 'user version')

    def test_scoped_approval(self):
        self.gate('init', '--kind', 'desktop')
        issues = self.gate('check', code=2)
        for name in ('prototype', 'tools', 'implementation', 'SPEC.md'):
            self.assertIn(name, issues)
        self.assertIn('deny', self.hook('', 1, event='PreToolUse', tool_name='apply_patch',
                                      tool_input={'command':'*** Add File: app.py'}))
        self.assertNotIn('deny', self.hook('', 1, event='PreToolUse', tool_name='apply_patch',
                                         tool_input={'command':'*** Add File: docs/dev/DESIGN.md'}))
        self.gate('record', '--rev', '0', '--from-file', 'draft.json', code=2)
