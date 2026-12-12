#!/usr/bin/env python3
"""Portable, offline project checks. Never execute project files or ledger commands."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

VERSION = "4.1.0"


def ui_review(base):
    import ui_gate
    return ui_gate.Review(base, sys.modules[__name__])

UI = {"desktop", "web", "mobile", "miniapp"}
KINDS = sorted(UI | {"cli", "service", "library"})
AC = re.compile(r"\bAC-\d+\b")
FILES = {
    "scope": ["SPEC.md"],
    "tools": ["TOOLS.md", "RESEARCH.md"],
    "prototype": ["DESIGN.md", "prototypes/index.html"],
    "implementation": ["PLAN.md", "ARCHITECTURE.md"],
    "sample": ["SAMPLES.md"],
    "network": ["NETWORK.md"],
}
UI_HINT = re.compile("工作台|网页|界面|审片页|拖放|拖拽|点击|小程序|仪表盘|dashboard", re.I)


def digest(path):
    data = path.read_bytes()
    if path.suffix.lower() in (".md", ".html", ".txt", ".json"):
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def local(root, name):
    if not isinstance(name, str) or not name.strip() or "\\" in name or ":" in name:
        raise ValueError("记录须使用相对路径和正斜线")
    item = Path(name)
    if item.is_absolute() or ".." in item.parts:
        raise ValueError("拒绝项目外路径")
    path = (root / item).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("引用超出项目")
    return path


def ledger(root):
    marker = root / ".dev-conductor"
    if marker.is_file() and not marker.is_symlink():
        text = marker.read_text(encoding="utf-8-sig").strip()
        if text.startswith("{"):
            text = json.loads(text).get("ledger_dir", "")
        else:
            text = next((line.split("=", 1)[-1].strip().strip("'\"")
                         for line in text.splitlines() if line.strip() and not line.strip().startswith("#")), "")
        if text:
            return local(root, text)
    return local(root, "docs/dev")


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def read(path):
    obj = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(obj, dict):
        raise ValueError("需要 JSON 对象")
    return obj


def save(base, obj, expected):
    path = local(base, "STATE.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_name(".state.lock")
    lock.touch(exist_ok=False)
    try:
        if expected == -1 and path.exists():
            raise ValueError("已有状态，使用 resume")
        previous = read(path) if path.exists() else {}
        if previous.get("revision", -1) != expected or (
                previous and previous.get("project_id") != obj["project_id"]):
            raise ValueError("修订冲突，请重新读取并合并")
        obj["revision"] = expected + 1
        atomic(path, encode(obj))
    finally:
        lock.unlink()


def present(path):
    return path.is_file() and path.stat().st_size > 0 and (
        path.suffix.lower() not in (".md", ".html", ".txt") or bool(path.read_bytes().strip()))


def inspect(base, deliver=False):
    state = read(local(base, "STATE.json"))
    if (state.get("schema") != 1 or not state.get("project_id") or
            state.get("kind") not in KINDS or not isinstance(state.get("revision"), int)):
        raise ValueError("未知状态格式或交付形态")
    issues = []
    ui = state["kind"] in UI
    spec = local(base, "SPEC.md")
    content = spec.read_text(encoding="utf-8") if spec.is_file() else ""
    if not ui and (not state.get("ui_exemption") or
                   (UI_HINT.search(content) and not state.get("ui_review"))):
        issues.append("确认界面范围或提供明确的无界面理由及复核记录")
    scopes = ["scope", "tools", "implementation"]
    if ui:
        scopes.append("prototype")
    for name in ("sample", "network"):
        if state.get(name):
            scopes.append(name)
    for scope in scopes:
        approval = state["decisions"].get(scope, {})
        if not approval.get("confirmation", "").strip():
            issues.append(scope + " 待确认")
        for file in FILES[scope]:
            p = local(base, file)
            if not present(p):
                issues.append("缺 " + file)
            elif approval.get("hashes", {}).get(file) != digest(p):
                issues.append(scope + " 未确认当前版本 " + file)
    if ui:
        try:
            review = ui_review(base)
            if deliver:
                if state.get("ui_seal") != review.results(state):
                    issues.append("界面落实证据缺失或有变化，需复验并 ui-seal")
            else:
                review.design()
                approved = state["decisions"].get("prototype", {}).get("hashes", {})
                if any(approved.get(k) != v for k, v in review.files.items()):
                    issues.append("界面调研或取舍已变化，需重新确认原型")
        except (ImportError, ValueError, OSError, TypeError, KeyError, AttributeError) as error:
            issues.append("UI 调研与落实待核验 " + str(error))
        design = local(base, "DESIGN.md")
        plan = local(base, "PLAN.md")
        if not plan.exists() or not re.search(r"\bUI\b|界面|页面", plan.read_text(encoding="utf-8")):
            issues.append("计划缺 UI 任务")
        if design.is_file():
            for item in ("页面", "导航", "交互", "空状态", "错误"):
                if item not in design.read_text(encoding="utf-8"):
                    issues.append("设计缺 " + item)
    tools = local(base, "TOOLS.md")
    if tools.is_file():
        for item in ("推荐", "取舍", "费用", "安装", "数据"):
            if item not in tools.read_text(encoding="utf-8"):
                issues.append("选型缺 " + item)
    ids = set(AC.findall(content))
    if not ids or ids != set(state["acceptance"]):
        issues.append("SPEC 与验收编号不一致")
    plan = local(base, "PLAN.md")
    lines = plan.read_text(encoding="utf-8").splitlines() if plan.is_file() else []
    for key in sorted(ids):
        row = state["acceptance"].get(key, {})
        task = row.get("task", "").strip()
        if not isinstance(row.get("requires_real", True), bool):
            issues.append(key + " 样本条件必须为布尔值")
        if not task or not row.get("verify", "").strip() or not any(
                key in AC.findall(line) and re.search(r"(?<![\w-])"+re.escape(task)+r"(?![\w-])", line)
                for line in lines):
            issues.append(key + " 缺关联任务或验证方法")
        if deliver:
            if not all(row.get(k) for k in ("environment", "version", "evidence", "sample_type")) or row.get("result") != "passed":
                issues.append(key + " 缺实测结果")
            if row.get("sample_type") not in {"real", "demo", "synthetic"} or (
                    row.get("requires_real", True) and row.get("sample_type") != "real"):
                issues.append(key + " 样本不符合要求")
            if not row.get("evidence") or not present(local(base, row["evidence"])):
                issues.append(key + " 缺证据文件")
            elif row.get("evidence_hash") != digest(local(base, row["evidence"])):
                issues.append(key + " 证据在记录后已改变")
    if deliver and ui and (not state.get("screenshot") or not present(local(base, state["screenshot"]))):
        issues.append("缺界面截图")
    if deliver and not present(local(base, "VERIFICATION.md")):
        issues.append("缺验证报告")
    return issues


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["init", "record", "approve", "check", "deliver", "resume", "doctor", "updates", "ui-search", "ui-check", "ui-seal"])
    p.add_argument("--query")
    p.add_argument("--domain", default="ux")
    p.add_argument("--root", type=Path, default=Path.cwd())
    p.add_argument("--kind", choices=KINDS)
    p.add_argument("--rev", type=int)
    p.add_argument("--reason", default="")
    p.add_argument("--scope", choices=FILES)
    p.add_argument("--confirmation")
    p.add_argument("--from-file", type=Path)
    args = p.parse_args()
    action = args.action
    if action == "doctor":
        here = Path(__file__).resolve().parent
        manifest = here / "install/manifest.json"
        if manifest.is_file():
            info = read(manifest)
            bad = [name for name, checksum in info["files"].items()
                   if not local(here.parent, name).is_file() or
                   hashlib.sha256(local(here.parent, name).read_bytes()).hexdigest() != checksum]
            print("host", info["target"], "version", info["version"],
                  "files", len(info["files"]), "changed", bad)
            if bad or info["version"] != VERSION:
                return 2
            if info["target"] in ("codex", "claude", "gemini-cli"):
                cfg = here.parent / ("hooks.json" if info["target"] == "codex" else "settings.json")
                events = read(cfg)["hooks"]
                expected = {"codex": ["UserPromptSubmit", "PreToolUse"],
                            "claude": ["UserPromptSubmit"], "gemini-cli": ["BeforeAgent"]}
                for event in expected[info["target"]]:
                    commands = [h.get("command", "") for group in events.get(event, []) for h in group["hooks"]]
                    if sum((here/"conductor_hook.py").as_posix() in cmd for cmd in commands) != 1:
                        print("missing or duplicate hook", event)
                        return 2
                    print(event, "registered; verify trust and live event in host")
        print(VERSION, platform.system(), platform.python_version(),
              {k: bool(shutil.which(k)) for k in ("python3", "python", "node", "git")})
        return 0
    if action == "updates":
        result = subprocess.check_output(["git", "ls-remote", "--tags", "--refs",
            "https://github.com/777K1987/dev-conductor.git", "refs/tags/v*"],
            timeout=20, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"), text=True)
        versions = re.findall(r"refs/tags/v(\d+\.\d+\.\d+)$", result, re.M)
        print("installed", VERSION, "latest tag", max(versions, key=lambda v: tuple(map(int, v.split("."))), default="unknown"))
        return 0
    base = ledger(args.root.resolve())
    path = local(base, "STATE.json")
    if action in ("ui-search", "ui-check", "ui-seal"):
        obj = read(path)
        if obj["kind"] not in UI:
            p.error("仅适用于有界面的项目")
        review = ui_review(base)
        if action == "ui-search":
            results = review.search(args.query, args.domain)
            print(json.dumps(results, ensure_ascii=False, indent=2))
        elif action == "ui-check":
            print("调研与取舍记录齐全", list(review.design(prototype=False)))
        else:
            if args.rev is None or args.rev != obj["revision"]:
                p.error("请核对当前 --rev")
            obj["ui_seal"] = review.results(obj)
            save(base, obj, args.rev)
            print("已记录界面验收证据摘要，revision", obj["revision"])
        return 0
    if action == "init":
        if not args.kind or (args.kind not in UI and not args.reason.strip()):
            p.error("声明交付形态 --kind，无界面项目需 --reason")
        obj = dict(schema=1, project_id=uuid.uuid4().hex, kind=args.kind,
                   ui_exemption=args.reason.strip(), decisions={}, acceptance={},
                   next_task="确认范围和验收编号", network=False, sample=False)
        save(base, obj, -1)
    elif action in ("record", "approve"):
        obj = read(path)
        if args.rev is None or args.rev != obj["revision"]:
            p.error("请核对当前 --rev")
        if action == "record":
            if not args.from_file:
                p.error("需要 --from-file")
            change = read(args.from_file)
            if set(change) - {"acceptance", "next_task", "network", "sample", "screenshot", "ui_review", "kind", "ui_exemption"}:
                p.error("未知字段或试图替换确认记录")
            if "kind" in change and change["kind"] not in KINDS:
                p.error("未知交付形态")
            if any(not isinstance(change[k], bool) for k in ("network", "sample") if k in change):
                p.error("network 和 sample 须为布尔值")
            if any(change[k] != obj.get(k) for k in ("kind", "network", "sample", "ui_exemption") if k in change):
                for k in ("scope", "implementation", "prototype"):
                    obj["decisions"].pop(k, None)
            if "acceptance" in change:
                if not isinstance(change["acceptance"], dict):
                    p.error("acceptance 应为对象")
                for name, row in change["acceptance"].items():
                    if not AC.fullmatch(name) or not isinstance(row, dict):
                        p.error("验收编号或记录格式无效")
                    if row.get("result") == "passed":
                        row["evidence_hash"] = digest(local(base, row["evidence"]))
            obj.update(change)
        else:
            if not args.scope or not (args.confirmation or "").strip():
                p.error("需 --scope 及用户确认来源与摘要 --confirmation")
            hashes = {f: digest(local(base, f)) for f in FILES[args.scope]}
            if args.scope == "prototype" and obj["kind"] in UI:
                review = ui_review(base)
                review.design()
                hashes.update(review.files)
                obj.pop("ui_seal", None)
            obj["decisions"][args.scope] = dict(confirmation=args.confirmation, hashes=hashes)
        save(base, obj, args.rev)
    else:
        if action == "resume":
            print(json.dumps(read(path), ensure_ascii=False, indent=2))
        failures = inspect(base, action == "deliver")
        print("\n".join(failures) or "OK: 结构与引用齐全，仍须核对真实确认和证据内容")
        return 2 if failures else 0
    print(path, "revision", obj["revision"])
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ImportError, OSError, ValueError, TypeError, AttributeError, KeyError, subprocess.SubprocessError) as problem:
        print("无法核验", problem, file=sys.stderr)
        sys.exit(2)
