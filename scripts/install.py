#!/usr/bin/env python3
"""Dev Conductor 跨平台 / 跨软件安装与卸载工具（仅使用 Python 标准库）。"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

REPO_ROOT = Path(__file__).resolve().parent.parent
VALID_TARGETS = ("antigravity", "codex", "gemini-cli", "agents")
IGNORE_PATTERNS = shutil.ignore_patterns(
    ".git", "__pycache__", "*.pyc", "*.pyo", ".pytest_cache", ".DS_Store", "Thumbs.db"
)
BLOCK_START = "<!-- dev-conductor:start -->"
BLOCK_END = "<!-- dev-conductor:end -->"
BLOCK_RE = re.compile(
    rf"\n?{re.escape(BLOCK_START)}.*?{re.escape(BLOCK_END)}\n?",
    re.DOTALL,
)


def parse_targets(raw_targets: list[str]) -> list[str]:
    selected: list[str] = []
    for item in raw_targets:
        for part in item.split(","):
            name = part.strip().lower()
            if not name:
                continue
            if name == "all":
                for t in VALID_TARGETS:
                    if t not in selected:
                        selected.append(t)
            elif name in VALID_TARGETS:
                if name not in selected:
                    selected.append(name)
            else:
                raise ValueError(f"不支持的目标: {name}（可选: {', '.join(VALID_TARGETS)}, all）")
    return selected or ["antigravity"]


def copy_tree_clean(src: Path, dst: Path, dry_run: bool) -> None:
    if dry_run:
        print(f"[dry-run] sync {src} -> {dst}")
        return
    if dst.exists():
        shutil.rmtree(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(src, dst, ignore=IGNORE_PATTERNS)


def sync_skills(dst_skills_root: Path, dry_run: bool) -> list[str]:
    src_skills = REPO_ROOT / "skills"
    names = sorted(d.name for d in src_skills.iterdir() if d.is_dir())
    for name in names:
        copy_tree_clean(src_skills / name, dst_skills_root / name, dry_run)
    for script_name in ("project_probe.py", "visual_audit.py"):
        script_src = REPO_ROOT / "scripts" / script_name
        if script_src.is_file() and "project-conductor" in names:
            script_dst = dst_skills_root / "project-conductor" / "scripts" / script_name
            if dry_run:
                print(f"[dry-run] copy {script_src} -> {script_dst}")
            else:
                script_dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(script_src, script_dst)
    return names


def remove_skills(dst_skills_root: Path, skill_names: list[str], dry_run: bool) -> None:
    for name in skill_names:
        target = dst_skills_root / name
        if target.exists():
            if dry_run:
                print(f"[dry-run] remove {target}")
            else:
                shutil.rmtree(target)


def build_rule_block() -> str:
    rules_text = (REPO_ROOT / "rules" / "AGENTS.md").read_text(encoding="utf-8").strip()
    return f"{BLOCK_START}\n{rules_text}\n{BLOCK_END}\n"


def upsert_rule_file(target_file: Path, dry_run: bool) -> None:
    block = build_rule_block()
    existing = target_file.read_text(encoding="utf-8") if target_file.is_file() else ""
    if BLOCK_RE.search(existing):
        updated = BLOCK_RE.sub("\n" + block, existing, count=1).lstrip("\n")
    else:
        sep = "\n\n" if existing.strip() else ""
        updated = existing.rstrip() + sep + block

    if dry_run:
        print(f"[dry-run] update rules in {target_file}")
        return
    target_file.parent.mkdir(parents=True, exist_ok=True)
    target_file.write_text(updated, encoding="utf-8")


def remove_rule_block(target_file: Path, dry_run: bool) -> None:
    if not target_file.is_file():
        return
    existing = target_file.read_text(encoding="utf-8")
    if not BLOCK_RE.search(existing):
        return
    cleaned = BLOCK_RE.sub("\n", existing).strip()
    if dry_run:
        print(f"[dry-run] remove rule block from {target_file}")
        return
    if cleaned:
        target_file.write_text(cleaned + "\n", encoding="utf-8")
    else:
        target_file.unlink()


def _resolve_hook_python_prefix() -> str:
    """为目标机器选择最不易因 PATH 缺失而静默失效的 Python 启动前缀。"""
    if sys.platform == "win32":
        py_in_path = shutil.which("python")
        # 不做 .resolve()，保留如 ~/.local/bin/python.exe 这类跨小版本升级稳定的入口路径
        exe = Path(os.path.abspath(sys.executable))
        if not py_in_path or ".local" in exe.parts or "uv" in exe.parts:
            quoted = f'"{exe}"' if " " in str(exe) else str(exe)
            return f"{quoted} -X utf8 "
        return "python -X utf8 "

    if shutil.which("python") is None and shutil.which("python3") is not None:
        return "python3 -X utf8 "
    return "python -X utf8 "


def adapt_hooks_python_cmd(dst_plugin: Path, dry_run: bool) -> None:
    hooks_file = dst_plugin / "hooks.json"
    if not hooks_file.is_file():
        return
    prefix = _resolve_hook_python_prefix()
    if prefix == "python -X utf8 ":
        return
    try:
        data = json.loads(hooks_file.read_text(encoding="utf-8"))
    except Exception:
        return

    changed = False
    for hook_cfg in data.values():
        if not isinstance(hook_cfg, dict):
            continue
        for handlers in hook_cfg.values():
            if not isinstance(handlers, list):
                continue
            for item in handlers:
                if isinstance(item, dict) and isinstance(item.get("command"), str):
                    cmd = item["command"]
                    if cmd.startswith("python -X utf8 "):
                        item["command"] = prefix + cmd[len("python -X utf8 "):]
                        changed = True

    if changed:
        if dry_run:
            print(f"[dry-run] adapt hooks.json interpreter -> {prefix.strip()} in {hooks_file}")
        else:
            hooks_file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def install_target(target: str, home: Path, dry_run: bool) -> None:
    if target == "antigravity":
        dst = home / ".gemini" / "config" / "plugins" / "dev-conductor"
        copy_tree_clean(REPO_ROOT, dst, dry_run)
        adapt_hooks_python_cmd(dst, dry_run)
        print(f"[OK] antigravity -> {dst}")
    elif target == "codex":
        skills_dir = home / ".codex" / "skills"
        names = sync_skills(skills_dir, dry_run)
        upsert_rule_file(home / ".codex" / "AGENTS.md", dry_run)
        print(f"[OK] codex -> {skills_dir} ({len(names)} skills) + {home / '.codex' / 'AGENTS.md'}")
    elif target == "gemini-cli":
        skills_dir = home / ".gemini" / "skills"
        names = sync_skills(skills_dir, dry_run)
        upsert_rule_file(home / ".gemini" / "GEMINI.md", dry_run)
        print(f"[OK] gemini-cli -> {skills_dir} ({len(names)} skills) + {home / '.gemini' / 'GEMINI.md'}")
    elif target == "agents":
        skills_dir = home / ".agents" / "skills"
        names = sync_skills(skills_dir, dry_run)
        ref_rules = home / ".agents" / "dev-conductor-AGENTS.md"
        if dry_run:
            print(f"[dry-run] write {ref_rules}")
        else:
            ref_rules.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO_ROOT / "rules" / "AGENTS.md", ref_rules)
        print(f"[OK] agents -> {skills_dir} ({len(names)} skills) + {ref_rules}")


def uninstall_target(target: str, home: Path, dry_run: bool) -> None:
    skill_names = sorted(d.name for d in (REPO_ROOT / "skills").iterdir() if d.is_dir())
    if target == "antigravity":
        dst = home / ".gemini" / "config" / "plugins" / "dev-conductor"
        if dst.exists():
            if dry_run:
                print(f"[dry-run] remove {dst}")
            else:
                shutil.rmtree(dst)
        print(f"[UNINSTALLED] antigravity ({dst})")
    elif target == "codex":
        remove_skills(home / ".codex" / "skills", skill_names, dry_run)
        remove_rule_block(home / ".codex" / "AGENTS.md", dry_run)
        print("[UNINSTALLED] codex")
    elif target == "gemini-cli":
        remove_skills(home / ".gemini" / "skills", skill_names, dry_run)
        remove_rule_block(home / ".gemini" / "GEMINI.md", dry_run)
        print("[UNINSTALLED] gemini-cli")
    elif target == "agents":
        remove_skills(home / ".agents" / "skills", skill_names, dry_run)
        ref_rules = home / ".agents" / "dev-conductor-AGENTS.md"
        if ref_rules.exists():
            if dry_run:
                print(f"[dry-run] remove {ref_rules}")
            else:
                ref_rules.unlink()
        print("[UNINSTALLED] agents")


def main() -> None:
    parser = argparse.ArgumentParser(description="安装或卸载 Dev Conductor 插件")
    parser.add_argument(
        "--target",
        action="append",
        default=[],
        help="安装目标: antigravity, codex, gemini-cli, agents, all（可重复或逗号分隔，默认 antigravity）",
    )
    parser.add_argument("--home", type=Path, default=Path.home(), help="覆盖用户主目录")
    parser.add_argument("--dry-run", action="store_true", help="仅预览操作，不写入磁盘")
    parser.add_argument("--uninstall", action="store_true", help="卸载已安装的对应目标")
    args = parser.parse_args()

    targets = parse_targets(args.target)
    home = args.home.expanduser().resolve()
    for t in targets:
        if args.uninstall:
            uninstall_target(t, home, args.dry_run)
        else:
            install_target(t, home, args.dry_run)


if __name__ == "__main__":
    main()
