#!/usr/bin/env python3
"""Dev Conductor 确定性触发钩子端到端测试（真实 stdin/stdout 协议）。"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent


def run_hook(payload: dict | str, plugin_data: Path, extra_env: dict | None = None) -> dict:
    env = os.environ.copy()
    env["PLUGIN_DATA"] = str(plugin_data)
    env.pop("DEV_CONDUCTOR_NON_DEV_REGEX", None)
    fake_home = plugin_data.parent / "fake_home"
    fake_home.mkdir(parents=True, exist_ok=True)
    env["HOME"] = str(fake_home)
    env["USERPROFILE"] = str(fake_home)
    if extra_env:
        env.update(extra_env)
    raw_in = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    proc = subprocess.run(
        [sys.executable, "-X", "utf8", "scripts/conductor_hook.py"],
        input=raw_in.encode("utf-8"),
        cwd=str(PLUGIN_ROOT),
        env=env,
        capture_output=True,
        check=True,
    )
    out = proc.stdout.decode("utf-8").strip()
    return json.loads(out)


def extract_msg(res: dict) -> str:
    return res["injectSteps"][0]["systemMessage"]["systemMessage"]


class TestConductorHook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp.name)
        self.plugin_data = self.tmp_path / "plugin_data"
        self.ws_empty = self.tmp_path / "ws_empty"
        self.ws_empty.mkdir()
        self.ws_ledger = self.tmp_path / "ws_ledger"
        (self.ws_ledger / "docs" / "dev").mkdir(parents=True)
        (self.ws_ledger / "docs" / "dev" / "SPEC.md").write_text("# SPEC\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_01_normal_question_no_ledger_silent(self):
        res = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c1",
                "workspacePaths": [str(self.ws_empty)],
                "lastUserInput": "今天东京天气怎么样",
            },
            self.plugin_data,
        )
        self.assertEqual(res, {})

    def test_02_explicit_command_activates(self):
        res = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c2",
                "workspacePaths": [str(self.ws_empty)],
                "lastUserInput": "/project-conductor 帮我写个小工具",
            },
            self.plugin_data,
        )
        msg = extract_msg(res)
        self.assertIn("显式开机", msg)
        self.assertIn("SKILL.md", msg)

    def test_03_same_turn_dedup(self):
        payload = {
            "hookEventName": "PreInvocation",
            "conversationId": "c3",
            "workspacePaths": [str(self.ws_empty)],
            "lastUserInput": "用总控新建项目",
        }
        res1 = run_hook(payload, self.plugin_data)
        self.assertIn("injectSteps", res1)
        res2 = run_hook(payload, self.plugin_data)
        self.assertEqual(res2, {})

    def test_04_same_session_follow_up_micro_anchor_and_compaction(self):
        tr_path = self.tmp_path / "c4_transcript.jsonl"
        tr_path.write_text('{"type": "USER_INPUT", "content": "启动总控"}\n', encoding="utf-8")

        res1 = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c4",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "启动总控",
            },
            self.plugin_data,
        )
        self.assertIn("显式开机", extract_msg(res1))

        p2 = {
            "hookEventName": "PreInvocation",
            "conversationId": "c4",
            "workspacePaths": [str(self.ws_empty)],
            "transcriptPath": str(tr_path),
            "lastUserInput": "1",
        }
        res2 = run_hook(p2, self.plugin_data)
        msg2 = extract_msg(res2)
        self.assertIn("持续生效", msg2)
        self.assertIn("AC 对账", msg2)
        self.assertIn("开源调研", msg2)
        self.assertNotIn("SKILL.md", msg2)
        self.assertLess(len(msg2), 120)

        # 同轮重复调用保持去重静默
        self.assertEqual(run_hook(p2, self.plugin_data), {})

        with tr_path.open("a", encoding="utf-8") as f:
            f.write('{"type": "CONTEXT_COMPACTION"}\n')
        res3 = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c4",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "继续",
            },
            self.plugin_data,
        )
        msg3 = extract_msg(res3)
        self.assertIn("同会话持续生效", msg3)
        self.assertIn("已从上下文压缩恢复", msg3)
        self.assertIn("SKILL.md", msg3)

    def test_05_session_start_with_ledger(self):
        res = run_hook(
            {
                "hookEventName": "SessionStart",
                "conversationId": "c5",
                "workspacePaths": [str(self.ws_ledger)],
            },
            self.plugin_data,
        )
        msg = extract_msg(res)
        self.assertIn("自动续接就绪", msg)
        self.assertIn("SPEC.md", msg)

    def test_06_pre_invocation_with_ledger(self):
        res = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c6",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "继续开发下一个功能",
            },
            self.plugin_data,
        )
        msg = extract_msg(res)
        self.assertIn("自动续接激活", msg)
        self.assertIn("SPEC.md", msg)

    def test_07_single_turn_bypass_keeps_session_active(self):
        run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c7",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "继续开发",
            },
            self.plugin_data,
        )
        res_bypass = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c7",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "直接改这个 typo",
            },
            self.plugin_data,
        )
        self.assertIn("本轮放行", extract_msg(res_bypass))

        res_next = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c7",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "现在加个导出按钮",
            },
            self.plugin_data,
        )
        self.assertIn("自动续接激活", extract_msg(res_next))

        res_anchor = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c7",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "再改下图标颜色",
            },
            self.plugin_data,
        )
        msg_anchor = extract_msg(res_anchor)
        self.assertIn("持续生效", msg_anchor)
        self.assertNotIn("SKILL.md", msg_anchor)

    def test_08_exit_and_re_enable(self):
        res_exit = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c8",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "退出总控",
            },
            self.plugin_data,
        )
        self.assertIn("已退出", extract_msg(res_exit))

        res_silent = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c8",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "帮我改下首页样式",
            },
            self.plugin_data,
        )
        self.assertEqual(res_silent, {})

        res_reopen = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c8",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "启动总控",
            },
            self.plugin_data,
        )
        self.assertIn("显式开机", extract_msg(res_reopen))

    def test_09_compaction_rehydrates_even_with_same_input(self):
        tr_path = self.tmp_path / "transcript.jsonl"
        tr_path.write_text('{"type": "USER_INPUT", "content": "hi"}\n', encoding="utf-8")

        payload = {
            "hookEventName": "PreInvocation",
            "conversationId": "c9",
            "workspacePaths": [str(self.ws_ledger)],
            "transcriptPath": str(tr_path),
            "lastUserInput": "继续",
        }
        res1 = run_hook(payload, self.plugin_data)
        self.assertIn("自动续接激活", extract_msg(res1))

        # 同输入不重复
        self.assertEqual(run_hook(payload, self.plugin_data), {})

        # 未压缩时新输入收到超短持续锚点
        payload_other = dict(payload, lastUserInput="换句话继续")
        res_other = run_hook(payload_other, self.plugin_data)
        self.assertIn("持续生效", extract_msg(res_other))

        # 发生压缩后，同输入也能重新完整注入
        with tr_path.open("a", encoding="utf-8") as f:
            f.write('{"type": "CONTEXT_COMPACTION"}\n')
        res2 = run_hook(payload_other, self.plugin_data)
        msg2 = extract_msg(res2)
        self.assertIn("已从上下文压缩恢复", msg2)
        self.assertIn("SKILL.md", msg2)

    def test_10_non_dev_excluded_and_bad_json_safe(self):
        # 1. 未配置自定义排除词时，含账本工作区正常激活
        res_default = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c10a",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "帮我整理 daily-report 财务对账",
            },
            self.plugin_data,
        )
        self.assertIn("自动续接激活", extract_msg(res_default))

        # 2. 通过环境变量配置排除规则后静默放行
        res_env = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c10b",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "帮我整理 daily-report 财务对账",
            },
            self.plugin_data,
            extra_env={"DEV_CONDUCTOR_NON_DEV_REGEX": r"(daily-report|财务对账)"},
        )
        self.assertEqual(res_env, {})

        # 3. 通过本地私有文件 non-dev-keywords.txt 配置关键词与正则（含非法正则容错）
        self.plugin_data.mkdir(parents=True, exist_ok=True)
        (self.plugin_data / "non-dev-keywords.txt").write_text(
            "# 注释行\nops-ticket\nre:weekly\\s*summary\nre:[unclosed\n",
            encoding="utf-8",
        )
        res_file_kw = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c10c",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "处理一下 ops-ticket 工单",
            },
            self.plugin_data,
        )
        self.assertEqual(res_file_kw, {})

        res_file_re = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c10d",
                "workspacePaths": [str(self.ws_ledger)],
                "lastUserInput": "生成 weekly   summary 报告",
            },
            self.plugin_data,
        )
        self.assertEqual(res_file_re, {})

        # 4. 损坏 JSON 静默安全退出
        res_bad = run_hook("{bad json 中文", self.plugin_data)
        self.assertEqual(res_bad, {})

    def test_11_session_start_then_first_turn_micro_anchor(self):
        tr_path = self.tmp_path / "c11_transcript.jsonl"
        tr_path.write_text('{"type": "USER_INPUT", "content": "hi"}\n', encoding="utf-8")

        res_start = run_hook(
            {
                "hookEventName": "SessionStart",
                "conversationId": "c11",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
            },
            self.plugin_data,
        )
        self.assertIn("自动续接就绪", extract_msg(res_start))

        res_first = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c11",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "继续开发",
            },
            self.plugin_data,
        )
        msg_first = extract_msg(res_first)
        self.assertIn("持续生效", msg_first)
        self.assertNotIn("SKILL.md", msg_first)

        with tr_path.open("a", encoding="utf-8") as f:
            f.write('{"type": "CONTEXT_COMPACTION"}\n')
        res_after = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c11",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "继续开发",
            },
            self.plugin_data,
        )
        self.assertIn("已从上下文压缩恢复", extract_msg(res_after))

    def test_12_long_context_turn_threshold_reminds_new_session(self):
        tr_path = self.tmp_path / "c12_transcript.jsonl"
        tr_path.write_text('{"type": "USER_INPUT", "content": "start"}\n', encoding="utf-8")

        run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c12",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "/project-conductor 开始",
            },
            self.plugin_data,
        )

        for i in range(1, 8):
            res = run_hook(
                {
                    "hookEventName": "PreInvocation",
                    "conversationId": "c12",
                    "workspacePaths": [str(self.ws_empty)],
                    "transcriptPath": str(tr_path),
                    "lastUserInput": f"步骤 {i}",
                },
                self.plugin_data,
            )
            self.assertNotIn("优先开新会话", extract_msg(res))

        res_8 = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c12",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "步骤 8",
            },
            self.plugin_data,
        )
        msg_8 = extract_msg(res_8)
        self.assertIn("已连续 8 轮", msg_8)
        self.assertIn("优先开新会话", msg_8)

        with tr_path.open("a", encoding="utf-8") as f:
            f.write('{"type": "CONTEXT_COMPACTION"}\n')
        res_reset = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c12",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "压缩后继续",
            },
            self.plugin_data,
        )
        self.assertIn("已从上下文压缩恢复", extract_msg(res_reset))

        res_after_reset = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c12",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "压缩后下一轮",
            },
            self.plugin_data,
        )
        self.assertNotIn("优先开新会话", extract_msg(res_after_reset))

    def test_13_marker_file_custom_ledger_and_subproject_discovery(self):
        # A: 空 .dev-conductor 标记文件
        ws_marker = self.tmp_path / "ws_marker"
        ws_marker.mkdir()
        (ws_marker / ".dev-conductor").write_text("", encoding="utf-8")
        res_a = run_hook(
            {
                "hookEventName": "SessionStart",
                "conversationId": "c13a",
                "workspacePaths": [str(ws_marker)],
            },
            self.plugin_data,
        )
        msg_a = extract_msg(res_a)
        self.assertIn("自动续接就绪", msg_a)
        self.assertIn(".dev-conductor", msg_a)

        # B: 自定义 ledger_dir
        ws_custom = self.tmp_path / "ws_custom"
        (ws_custom / "custom" / "ledgers").mkdir(parents=True)
        (ws_custom / "custom" / "ledgers" / "PROGRESS.md").write_text("# P\n", encoding="utf-8")
        (ws_custom / ".dev-conductor").write_text("ledger_dir=custom/ledgers\n", encoding="utf-8")
        res_b = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c13b",
                "workspacePaths": [str(ws_custom)],
                "lastUserInput": "继续修 Bug",
            },
            self.plugin_data,
        )
        msg_b = extract_msg(res_b)
        self.assertIn("PROGRESS.md", msg_b)
        self.assertIn("custom", msg_b)

        # C: 1 层子目录 subapp/docs/dev/
        ws_sub = self.tmp_path / "ws_sub"
        (ws_sub / "subapp" / "docs" / "dev").mkdir(parents=True)
        (ws_sub / "subapp" / "docs" / "dev" / "SPEC.md").write_text("# S\n", encoding="utf-8")
        res_c = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c13c",
                "workspacePaths": [str(ws_sub)],
                "lastUserInput": "加个按钮",
            },
            self.plugin_data,
        )
        msg_c = extract_msg(res_c)
        self.assertIn("subapp/docs/dev", msg_c)
        self.assertIn("SPEC.md", msg_c)

    def test_14_meta_question_does_not_false_trigger_explicit_on(self):
        for q in (
            "abc12345 这个对话最近几次都调用总控了吗",
            "现在总控生效了吗？",
            "总控模式是什么原理",
        ):
            res = run_hook(
                {
                    "hookEventName": "PreInvocation",
                    "conversationId": "c14",
                    "workspacePaths": [str(self.ws_empty)],
                    "lastUserInput": q,
                },
                self.plugin_data,
            )
            self.assertEqual(res, {}, msg=f"Unexpected trigger for meta question: {q}")

        res_on = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c14",
                "workspacePaths": [str(self.ws_empty)],
                "lastUserInput": "/project-conductor 保证总控在开发中不掉链子",
            },
            self.plugin_data,
        )
        self.assertIn("显式开机", extract_msg(res_on))

    def test_15_explicit_remention_does_not_reset_turn_counter(self):
        tr_path = self.tmp_path / "c15_transcript.jsonl"
        tr_path.write_text('{"type": "USER_INPUT", "content": "start"}\n', encoding="utf-8")

        res_start = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c15",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "/project-conductor 开始",
            },
            self.plugin_data,
        )
        self.assertIn("显式开机", extract_msg(res_start))

        for i in range(1, 7):
            res = run_hook(
                {
                    "hookEventName": "PreInvocation",
                    "conversationId": "c15",
                    "workspacePaths": [str(self.ws_empty)],
                    "transcriptPath": str(tr_path),
                    "lastUserInput": f"普通步骤 {i}",
                },
                self.plugin_data,
            )
            self.assertNotIn("优先开新会话", extract_msg(res))

        res_7 = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c15",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "用总控 自检当前问题",
            },
            self.plugin_data,
        )
        msg_7 = extract_msg(res_7)
        self.assertIn("持续生效", msg_7)
        self.assertNotIn("SKILL.md", msg_7)
        self.assertNotIn("优先开新会话", msg_7)

        res_8 = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c15",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "继续处理",
            },
            self.plugin_data,
        )
        msg_8 = extract_msg(res_8)
        self.assertIn("已连续 8 轮", msg_8)
        self.assertIn("优先开新会话", msg_8)

    def test_16_step_count_threshold_triggers_new_session_warning(self):
        tr_path = self.tmp_path / "c16_transcript.jsonl"
        lines = ['{"type": "USER_INPUT", "content": "start"}\n']
        lines.extend('{"type": "PLANNER_RESPONSE", "model": "test"}\n' for _ in range(25))
        tr_path.write_text("".join(lines), encoding="utf-8")

        run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c16",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "/project-conductor 开始",
            },
            self.plugin_data,
        )

        res_1 = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c16",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "下一步",
            },
            self.plugin_data,
        )
        msg_1 = extract_msg(res_1)
        self.assertIn("累计 25 步调用", msg_1)
        self.assertIn("优先开新会话", msg_1)

        with tr_path.open("a", encoding="utf-8") as f:
            f.write('{"type": "CONTEXT_COMPACTION"}\n')
        res_cp = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c16",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "压缩后继续",
            },
            self.plugin_data,
        )
        self.assertIn("已从上下文压缩恢复", extract_msg(res_cp))

        res_after = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c16",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "压缩后下一轮",
            },
            self.plugin_data,
        )
        self.assertNotIn("优先开新会话", extract_msg(res_after))

    def test_17_transcript_size_threshold_triggers_and_resets_after_compaction(self):
        tr_path = self.tmp_path / "c17_transcript.jsonl"
        chunk = json.dumps({"type": "GENERIC", "content": "x" * 4000}) + "\n"
        tr_path.write_text(chunk * 66, encoding="utf-8")

        run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c17",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "/project-conductor 开始",
            },
            self.plugin_data,
        )

        res_1 = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c17",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "继续检查",
            },
            self.plugin_data,
        )
        msg_1 = extract_msg(res_1)
        self.assertIn("KB", msg_1)
        self.assertIn("优先开新会话", msg_1)

        with tr_path.open("a", encoding="utf-8") as f:
            f.write('{"type": "CONTEXT_COMPACTION"}\n')
        res_cp = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c17",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "压缩后继续",
            },
            self.plugin_data,
        )
        self.assertIn("已从上下文压缩恢复", extract_msg(res_cp))

        res_after = run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c17",
                "workspacePaths": [str(self.ws_empty)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "压缩后下一轮",
            },
            self.plugin_data,
        )
        self.assertNotIn("优先开新会话", extract_msg(res_after))

    def test_18_negated_exit_and_use_phrase_regex(self):
        # 1. 合法“使用总控 / 想用总控”口令必须正常显式开机
        for idx, phrase in enumerate(("请使用总控帮我开发", "我想用总控从零写项目")):
            res_on = run_hook(
                {
                    "hookEventName": "PreInvocation",
                    "conversationId": f"c18_on_{idx}",
                    "workspacePaths": [str(self.ws_empty)],
                    "lastUserInput": phrase,
                },
                self.plugin_data,
            )
            self.assertIn("显式开机", extract_msg(res_on), msg=f"Should activate for: {phrase}")

        # 2. 否定陈述（非退出）严禁误触发开机
        for idx, phrase in enumerate(("没有使用总控", "没有用总控", "不想开启总控", "别打开总控")):
            res_silent = run_hook(
                {
                    "hookEventName": "PreInvocation",
                    "conversationId": f"c18_no_{idx}",
                    "workspacePaths": [str(self.ws_empty)],
                    "lastUserInput": phrase,
                },
                self.plugin_data,
            )
            self.assertEqual(res_silent, {}, msg=f"Should stay silent for: {phrase}")

        # 3. “不想用/别用/不要使用总控”与“总控不用了”必须触发退出而非反向开机
        for idx, phrase in enumerate(("我不想用总控了", "别用总控", "不要使用总控", "总控不用了")):
            res_exit = run_hook(
                {
                    "hookEventName": "PreInvocation",
                    "conversationId": f"c18_exit_{idx}",
                    "workspacePaths": [str(self.ws_ledger)],
                    "lastUserInput": phrase,
                },
                self.plugin_data,
            )
            msg = extract_msg(res_exit)
            self.assertIn("已退出", msg, msg=f"Should exit for: {phrase}")
            self.assertNotIn("显式开机", msg, msg=f"Must not activate for: {phrase}")

    def test_19_leading_vocative_activates_and_meta_stays_silent(self):
        # 句首自然呼唤总控应精准激活
        for idx, phrase in enumerate(("总控，我需要对你进行升级", "总控帮我修个 Bug", "总控：排查一下登录接口")):
            res = run_hook(
                {
                    "hookEventName": "PreInvocation",
                    "conversationId": f"c19_on_{idx}",
                    "workspacePaths": [str(self.ws_empty)],
                    "lastUserInput": phrase,
                },
                self.plugin_data,
            )
            self.assertIn("显式开机", extract_msg(res), msg=f"Should activate for: {phrase}")

        # 句首问句仍须静默
        for idx, phrase in enumerate(("总控生效了吗？", "总控是什么", "总控怎么用")):
            res = run_hook(
                {
                    "hookEventName": "PreInvocation",
                    "conversationId": f"c19_no_{idx}",
                    "workspacePaths": [str(self.ws_empty)],
                    "lastUserInput": phrase,
                },
                self.plugin_data,
            )
            self.assertEqual(res, {}, msg=f"Should stay silent for meta question: {phrase}")

    def test_20_stop_gate_skips_backend_and_non_visual_edits(self):
        tr_path = self.tmp_path / "c20_transcript.jsonl"
        lines = [
            json.dumps({"type": "USER_INPUT", "content": "优化后端计算逻辑"}),
            json.dumps({
                "type": "PLANNER_RESPONSE",
                "tool_calls": [
                    {"name": "edit_file", "args": {"Path": "src/server/order_service.py"}},
                    {"name": "edit_file", "args": {"Path": "src/utils/format.tsx"}},
                    {"name": "edit_file", "args": {"Path": "tests/ui.test.tsx"}},
                ],
            }),
        ]
        tr_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

        run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c20",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "优化后端计算逻辑",
            },
            self.plugin_data,
        )
        res = run_hook(
            {
                "hookEventName": "Stop",
                "conversationId": "c20",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "优化后端计算逻辑",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
            },
            self.plugin_data,
        )
        self.assertEqual(res, {})

    def test_21_stop_gate_catches_unverified_ui_and_image_and_releases_after_check(self):
        tr_path = self.tmp_path / "c21_transcript.jsonl"
        run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c21",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "改一下首页按钮布局",
            },
            self.plugin_data,
        )

        # 1. 改了 CSS 但未看图 -> Stop 拦截 1 次
        tr_path.write_text(
            "\n".join([
                json.dumps({"type": "USER_INPUT", "content": "改一下首页按钮布局"}),
                json.dumps({
                    "type": "PLANNER_RESPONSE",
                    "tool_calls": [{"name": "edit_file", "args": {"Path": "src/App.css"}}],
                }),
            ]) + "\n",
            encoding="utf-8",
        )
        res_block = run_hook(
            {
                "hookEventName": "Stop",
                "conversationId": "c21",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "改一下首页按钮布局",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
            },
            self.plugin_data,
        )
        self.assertEqual(res_block.get("decision"), "continue")
        self.assertIn("App.css", res_block.get("reason", ""))

        # 2. continuationActive=True 必须放行防死循环
        res_no_loop = run_hook(
            {
                "hookEventName": "Stop",
                "conversationId": "c21",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "改一下首页按钮布局",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": True,
            },
            self.plugin_data,
        )
        self.assertEqual(res_no_loop, {})

        # 3. 用 read_file 审了截图后 -> 放行
        with tr_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "read_file", "args": {"Path": "verify/home.png"}}],
            }) + "\n")
        res_pass = run_hook(
            {
                "hookEventName": "Stop",
                "conversationId": "c21",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "改一下首页按钮布局",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
            },
            self.plugin_data,
        )
        self.assertEqual(res_pass, {})

        # 4. 新一轮修改透明玩偶 PNG 但未跑 visual_audit -> 精准提示 0-Token 体检
        with tr_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "USER_INPUT", "content": "换一张新玩偶图"}) + "\n")
            f.write(json.dumps({
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "write_file", "args": {"Path": "assets/doll_idle.png"}}],
            }) + "\n")
        res_img_block = run_hook(
            {
                "hookEventName": "Stop",
                "conversationId": "c21",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "换一张新玩偶图",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
            },
            self.plugin_data,
        )
        self.assertEqual(res_img_block.get("decision"), "continue")
        self.assertIn("visual_audit.py", res_img_block.get("reason", ""))

        # 5. 跑了 visual_audit.py（0 Token 预检 PASS 无需看图）-> 直接放行
        with tr_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps({
                "type": "PLANNER_RESPONSE",
                "tool_calls": [{"name": "run_command", "args": {"CommandLine": "python scripts/visual_audit.py inspect assets/doll_idle.png"}}],
            }) + "\n")
        res_img_pass = run_hook(
            {
                "hookEventName": "Stop",
                "conversationId": "c21",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "换一张新玩偶图",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
            },
            self.plugin_data,
        )
        self.assertEqual(res_img_pass, {})

    def test_22_stop_gate_catches_python_desktop_pet_when_user_mentions_white_halo(self):
        tr_path = self.tmp_path / "c22_transcript.jsonl"
        tr_path.write_text(
            "\n".join([
                json.dumps({"type": "USER_INPUT", "content": "修一下玩偶形象外形白边问题"}),
                json.dumps({
                    "type": "PLANNER_RESPONSE",
                    "tool_calls": [{"name": "edit_file", "args": {"Path": "pet_window.py"}}],
                }),
            ]) + "\n",
            encoding="utf-8",
        )
        run_hook(
            {
                "hookEventName": "PreInvocation",
                "conversationId": "c22",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "修一下玩偶形象外形白边问题",
            },
            self.plugin_data,
        )
        res = run_hook(
            {
                "hookEventName": "Stop",
                "conversationId": "c22",
                "workspacePaths": [str(self.ws_ledger)],
                "transcriptPath": str(tr_path),
                "lastUserInput": "修一下玩偶形象外形白边问题",
                "terminationReason": "NO_TOOL_CALL",
                "continuationActive": False,
            },
            self.plugin_data,
        )
        self.assertEqual(res.get("decision"), "continue")
        self.assertIn("pet_window.py", res.get("reason", ""))


if __name__ == "__main__":
    unittest.main()
