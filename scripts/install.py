#!/usr/bin/env python3
"""Explicit per-host installation, conflict checks and reversible file-level changes."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import sys
import uuid

sys.dont_write_bytecode = True
from gate import VERSION, atomic, encode, local, read

ROOT = Path(__file__).resolve().parents[1]
HOSTS = {
    "codex": (".codex", "AGENTS.md", "hooks.json", "UserPromptSubmit"),
    "claude": (".claude", "CLAUDE.md", "settings.json", "UserPromptSubmit"),
    "gemini-cli": (".gemini", "GEMINI.md", "settings.json", "BeforeAgent"),
    "agents": (".agents", "dev-conductor-AGENTS.md", None, None),
    "antigravity": (".gemini/config/plugins/dev-conductor", None, None, None),
}
START, END = "<!-- dev-conductor:start -->", "<!-- dev-conductor:end -->"
BLOCK = re.compile(re.escape(START) + ".*?" + re.escape(END), re.S)


def sha(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def existing(path):
    return path.read_bytes() if path.is_file() else None


def safe(root, rel):
    dest = local(root, rel)
    path = root / rel
    if dest != path.absolute() or path.is_symlink():
        raise ValueError(f"拒绝跨目录链接 {path}")
    return path


def sources(target, root):
    for folder in ("skills", "assets", "rules", "scripts"):
        if folder != "skills" and target != "antigravity":
            continue
        for path in (ROOT / folder).rglob("*"):
            if path.is_file() and not set(path.parts).intersection({"__pycache__", "hook-state", ".git"}) and not path.name.startswith(".") and path.suffix not in (".pyc", ".pyo") and path.name != "non-dev-keywords.txt":
                yield path.relative_to(ROOT).as_posix(), path.read_bytes()
    if target == "antigravity":
        yield "plugin.json", (ROOT/"plugin.json").read_bytes()
        hooks = (ROOT/"hooks.json").read_text(encoding="utf-8")
        if not shutil.which("python") and shutil.which("python3"):
            hooks = hooks.replace("python -X", "python3 -X")
        yield "hooks.json", hooks.encode()
    else:
        for name in ("gate.py", "ui_gate.py", "conductor_hook.py"):
            yield "dev-conductor/" + name, (ROOT/"scripts"/name).read_bytes()


def rules(old, remove, baseline, prior):
    text = (old or b"").decode("utf-8")
    if text.count(START) != text.count(END) or text.count(START) > 1:
        raise ValueError("规则标记异常")
    content = (ROOT/"rules/AGENTS.md").read_text(encoding="utf-8").strip()
    block = START + "\n" + content + "\n" + END
    found = BLOCK.search(text)
    if found:
        prev = found.group().replace("\r\n", "\n")
        known = {sha(block.encode()), prior.get("rule")}
        if baseline:
            base = (baseline/"rules/AGENTS.md").read_text(encoding="utf-8").strip()
            known.add(sha((START+"\n"+base+"\n"+END).encode()))
        if sha(prev.encode()) not in known:
            raise ValueError("规则块已修改，请先合并")
        out = text[:found.start()] + ("" if remove else block) + text[found.end():]
    elif START in text:
        raise ValueError("规则标记不完整")
    elif remove:
        return old, None
    else:
        out = text + ("\n" if text and not text.endswith("\n") else "") + block + "\n"
    if remove:
        out = out.rstrip() + "\n" if out.strip() else ""
    return out.encode() or None, sha(block.encode())


def command(root):
    args = [Path(sys.executable).as_posix(), "-E", "-s", "-B", "-X", "utf8",
            (root/"dev-conductor/conductor_hook.py").as_posix()]
    if os.name != "nt":
        return shlex.join(args)
    if any(re.search(r'["%!\r\n$' + chr(96) + r']', a) for a in args):
        raise ValueError("请使用不含 shell 特殊字符的安装路径")
    return " ".join(a if re.fullmatch(r"[\w./:-]+", a) else '"'+a+'"' for a in args)


def hooks(old, target, root, event, remove):
    obj = json.loads((old or b"{}").decode("utf-8-sig"))
    mapping = obj.setdefault("hooks", {})
    events = [event] + (["PreToolUse"] if target == "codex" else [])
    for name in events:
        groups = mapping.setdefault(name, [])
        keep = []
        for group in groups:
            kept = []
            for hook in group["hooks"]:
                cmd = hook.get("command", "").replace("\\", "/")
                own = any(cmd.rstrip("\"'").endswith((root/"dev-conductor"/filename).as_posix())
                          for filename in ("prompt.cjs", "conductor_hook.py"))
                if not own:
                    kept.append(hook)
            if kept:
                keep.append(dict(group, hooks=kept))
        if not remove:
            handler = dict(type="command", command=command(root), timeout=5000 if target == "gemini-cli" else 5)
            group = dict(hooks=[handler])
            if name == "PreToolUse":
                group["matcher"] = "^apply_patch$"
            keep.append(group)
        if keep:
            mapping[name] = keep
        else:
            mapping.pop(name, None)
    if not mapping:
        obj.pop("hooks", None)
    return encode(obj) if obj else None


def write_change(file, data, root):
    if data is not None:
        atomic(file, data)
    else:
        file.unlink(missing_ok=True)
        folder = file.parent
        while (folder == root or root in folder.parents) and folder != root.parent:
            try:
                folder.rmdir()
            except OSError:
                break
            folder = folder.parent


def commit(root, meta, changed, dry):
    print(f"{root}: {len(changed)} files")
    if dry:
        for path in changed:
            print("preview", path.relative_to(root.parent))
        return
    if not changed:
        return
    meta.mkdir(parents=True, exist_ok=True)
    lock = meta/"install.lock"
    lock.touch(exist_ok=False)
    done = []
    try:
        backup = meta/"backups"/uuid.uuid4().hex
        backup.mkdir(parents=True, mode=0o700)
        index = []
        for idx, (file, (before, after)) in enumerate(changed.items()):
            if existing(file) != before:
                raise ValueError(f"并发冲突 {file}")
            name = None if before is None else str(idx)
            if name:
                atomic(backup/name, before)
            index.append(dict(path=file.relative_to(root.parent).as_posix(), backup=name,
                              before=sha(before), after=sha(after)))
        atomic(backup/"index.json", encode(index))
        print("backup", backup)
        for file, (before, after) in changed.items():
            if existing(file) != before:
                raise ValueError(f"并发冲突 {file}")
            write_change(file, after, root)
            done.append((file, before))
            if existing(file) != after:
                raise OSError(f"回读失败 {file}")
        atomic(meta/"latest", backup.name.encode())
    except Exception:
        for file, before in reversed(done):
            write_change(file, before, root)
        raise
    finally:
        lock.unlink(missing_ok=True)


def install(target, args):
    folder, rule, cfg, event = HOSTS[target]
    home = args.home.expanduser().resolve()
    root = safe(home, folder)
    meta = safe(home, folder+"/dev-conductor/install") if rule else safe(home, ".gemini/config/plugins/.dev-conductor-install")
    manifest = safe(meta, "manifest.json")
    changed = {}
    if args.rollback:
        backup = local(meta/"backups", (meta/"latest").read_text().strip())
        for entry in json.loads((backup/"index.json").read_text(encoding="utf-8")):
            file = safe(root.parent, entry["path"])
            if not file.is_relative_to(root) and file != manifest:
                raise ValueError("回滚目标与宿主不匹配")
            before = existing(file)
            after = local(backup, entry["backup"]).read_bytes() if entry["backup"] else None
            if sha(before) != entry["after"] or sha(after) != entry["before"]:
                raise ValueError(f"安装后变更或备份损坏 {file}")
            changed[file] = before, after
        return commit(root, meta, changed, args.dry_run)
    prior = read(manifest) if manifest.exists() else {}
    old_files = prior.get("files", {})
    if args.uninstall and not prior:
        raise ValueError("未找到 v4 安装清单，拒绝删除未知文件")
    desired = {} if args.uninstall else dict(sources(target, root))
    for rel in sorted(set(old_files) | set(desired)):
        file = safe(root, rel)
        before, after = existing(file), desired.get(rel)
        if before == after:
            continue
        if before is not None and sha(before) != old_files.get(rel):
            base = existing(local(args.baseline.resolve(), rel)) if args.baseline else None
            if not base or before.replace(b"\r\n", b"\n") != base.replace(b"\r\n", b"\n"):
                raise ValueError(f"文件冲突，未覆盖 {rel}")
        changed[file] = before, after
    record = dict(version=VERSION, target=target, files={k: sha(v) for k,v in desired.items()})
    if rule:
        dest = safe(root, rule)
        before = existing(dest)
        after, record["rule"] = rules(before, args.uninstall, args.baseline, prior)
        if before != after:
            changed[dest] = before, after
    if cfg:
        dest = safe(root, cfg)
        before = existing(dest)
        after = hooks(before, target, root, event, args.uninstall)
        if before != after:
            changed[dest] = before, after
    before, after = existing(manifest), None if args.uninstall else encode(record)
    if before != after:
        changed[manifest] = before, after
    commit(root, meta, changed, args.dry_run)
    if cfg and not args.uninstall:
        print("Review new hooks in the host. Trust is never granted by installer.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--target", action="append", required=True)
    p.add_argument("--home", type=Path, default=Path.home())
    p.add_argument("--baseline", type=Path, help="pristine previous release for pre-v4 migration")
    p.add_argument("--dry-run", action="store_true")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--uninstall", action="store_true")
    mode.add_argument("--rollback", action="store_true")
    args = p.parse_args()
    targets = list(dict.fromkeys(t.strip() for arg in args.target for t in arg.split(",")))
    if "all" in targets:
        targets = list(HOSTS)
    if not set(targets) <= set(HOSTS):
        p.error("未知安装目标")
    for target in targets:
        install(target, args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
