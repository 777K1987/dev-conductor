#!/usr/bin/env python3
"""0-Token 项目与本机环境速览探针（Project & Environment Probe）。

1 秒输出目标项目的客观结构快照（技术栈、命令、骨架、docs/dev 账本），
传 --env 时同步探测本机硬件（CPU/内存/磁盘/核显或独显）与已装工具链，
让总控结合电脑真实条件给出不卡顿、不硬凑的最佳技术选型。
仅使用 Python 标准库，只读无副作用。
"""

from __future__ import annotations

import argparse
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "dist", "build", ".next", ".nuxt",
    ".cache", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    ".venv", "venv", "env", "coverage", "target", "bin", "obj", ".idea", ".vscode",
}
LEDGER_FILES = ("SPEC.md", "ARCHITECTURE.md", "PLAN.md", "PROGRESS.md", "DESIGN.md")
AC_RE = re.compile(r"\bAC-\d{3}\b")
TASK_OPEN_RE = re.compile(r"(?m)^\s*-\s*\[\s\]\s+")
TASK_DONE_RE = re.compile(r"(?m)^\s*-\s*\[[xX]\]\s+")
DISCRETE_GPU_RE = re.compile(r"(nvidia|geforce|rtx|gtx|quadro|radeon\s+rx|arc\s+a\d)", re.I)
VIRTUAL_GPU_RE = re.compile(r"(oray|parsec|rdp|citrix|vmware|virtualbox|basic display|idd)", re.I)


def detect_stack_and_commands(root: Path) -> tuple[list[str], list[str]]:
    stacks: list[str] = []
    commands: list[str] = []

    pkg_json = root / "package.json"
    if pkg_json.is_file():
        try:
            pkg = json.loads(pkg_json.read_text(encoding="utf-8"))
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            tags = ["Node.js"]
            for key, label in (
                ("typescript", "TypeScript"), ("react", "React"), ("next", "Next.js"),
                ("vue", "Vue"), ("vite", "Vite"), ("tailwindcss", "Tailwind"),
                ("electron", "Electron"), ("@tauri-apps/api", "Tauri"),
                ("vitest", "Vitest"), ("playwright", "Playwright"),
            ):
                if key in deps:
                    tags.append(label)
            stacks.append(" + ".join(tags))
            pm = "pnpm" if (root / "pnpm-lock.yaml").is_file() else (
                "yarn" if (root / "yarn.lock").is_file() else "npm"
            )
            scripts = pkg.get("scripts") or {}
            for k in ("dev", "start", "build", "typecheck", "lint", "test"):
                if k in scripts:
                    commands.append(f"{pm} run {k}  # {scripts[k]}")
        except Exception:
            stacks.append("Node.js (package.json 解析失败)")

    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        raw = pyproject.read_text(encoding="utf-8", errors="replace")
        tags = ["Python"]
        if (root / "uv.lock").is_file() or "uv" in raw:
            tags.append("uv")
        if "pytest" in raw:
            tags.append("pytest")
            commands.append("pytest -qx")
        if "ruff" in raw:
            tags.append("ruff")
            commands.append("ruff check .")
        if "fastapi" in raw.lower():
            tags.append("FastAPI")
        if "pywebview" in raw.lower():
            tags.append("PyWebView")
        stacks.append(" + ".join(tags))
    elif (root / "requirements.txt").is_file():
        stacks.append("Python (requirements.txt)")

    if (root / "Cargo.toml").is_file():
        stacks.append("Rust (Cargo)")
        commands.extend(["cargo check", "cargo test"])
    if (root / "go.mod").is_file():
        stacks.append("Go")
        commands.append("go test ./...")
    if list(root.glob("*.csproj")) or list(root.glob("*.sln")):
        stacks.append(".NET / C#")
        commands.extend(["dotnet build", "dotnet test"])
    if (root / "project.config.json").is_file() and (root / "app.json").is_file():
        stacks.append("微信小程序")
    if (root / "plugin.json").is_file() and (root / "skills").is_dir():
        stacks.append("Antigravity Plugin")
        if (root / "scripts" / "audit_plugin.py").is_file():
            commands.append("python -X utf8 scripts/audit_plugin.py")

    return stacks or ["未识别（请检查顶层文件）"], commands


def build_tree_summary(root: Path, max_entries: int = 24) -> list[str]:
    entries = sorted(
        (p for p in root.iterdir() if p.name not in SKIP_DIRS),
        key=lambda p: (not p.is_dir(), p.name.lower()),
    )
    lines: list[str] = []
    for item in entries[:max_entries]:
        if item.is_dir():
            sub = sorted(
                (c.name + ("/" if c.is_dir() else "") for c in item.iterdir() if c.name not in SKIP_DIRS),
                key=str.lower,
            )
            preview = ", ".join(sub[:6]) + (" ..." if len(sub) > 6 else "")
            lines.append(f"  {item.name}/  ({len(sub)} 项: {preview})" if sub else f"  {item.name}/ (空)")
        else:
            lines.append(f"  {item.name}")
    if len(entries) > max_entries:
        lines.append(f"  ...（其余 {len(entries) - max_entries} 项略）")
    return lines


def inspect_ledgers(root: Path) -> list[str]:
    dev_dir = root / "docs" / "dev"
    marker = root / ".dev-conductor"
    if not dev_dir.is_dir() and marker.is_file():
        for line in marker.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line and line.split("=", 1)[0].strip().lower() in ("ledger_dir", "ledger", "dir", "path"):
                candidate = Path(line.split("=", 1)[1].strip().strip("\"'"))
                dev_dir = candidate if candidate.is_absolute() else (root / candidate)
                break

    if not dev_dir.is_dir():
        return ["  无 docs/dev/ 账本（首次接入或轻量任务）"]

    notes: list[str] = []
    spec_acs: set[str] = set()
    plan_acs: set[str] = set()

    for name in LEDGER_FILES:
        fp = dev_dir / name
        if not fp.is_file():
            continue
        text = fp.read_text(encoding="utf-8", errors="replace")
        line_count = len(text.splitlines())
        size_kb = fp.stat().st_size / 1024
        flag = " [偏大>40行]" if line_count > 40 else ""
        extra = ""
        if name == "SPEC.md":
            spec_acs = set(AC_RE.findall(text))
            extra = f" | AC={len(spec_acs)}"
        elif name == "PLAN.md":
            plan_acs = set(AC_RE.findall(text))
            done = len(TASK_DONE_RE.findall(text))
            todo = len(TASK_OPEN_RE.findall(text))
            extra = f" | 已完成={done} 待办={todo}"
        notes.append(f"  {name}: {line_count} 行 / {size_kb:.1f}KB{extra}{flag}")

    missing_acs = sorted(spec_acs - plan_acs)
    if spec_acs and (dev_dir / "PLAN.md").is_file() and missing_acs:
        notes.append(f"  [提示] SPEC 中以下 AC 尚未在 PLAN 中映射: {', '.join(missing_acs)}")
    return notes or ["  docs/dev/ 目录存在但无标准账本文件"]


def _get_memory_gb() -> tuple[float | None, float | None]:
    if sys.platform == "win32":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            ms = MEMORYSTATUSEX()
            ms.dwLength = ctypes.sizeof(ms)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                return round(ms.ullTotalPhys / (1024**3), 1), round(ms.ullAvailPhys / (1024**3), 1)
        except Exception:
            return None, None
    else:
        meminfo = Path("/proc/meminfo")
        if meminfo.is_file():
            try:
                vals: dict[str, int] = {}
                for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
                    parts = line.split()
                    if len(parts) >= 2 and parts[0].rstrip(":") in ("MemTotal", "MemAvailable"):
                        vals[parts[0].rstrip(":")] = int(parts[1])
                total = round(vals["MemTotal"] / (1024**2), 1) if "MemTotal" in vals else None
                avail = round(vals["MemAvailable"] / (1024**2), 1) if "MemAvailable" in vals else None
                return total, avail
            except Exception:
                pass
    return None, None


def _detect_windows_gpus_and_wv2() -> tuple[list[str], str | None]:
    gpus: list[str] = []
    wv2_ver: str | None = None
    if sys.platform != "win32":
        return gpus, wv2_ver
    try:
        import winreg

        for root_hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            for sub in (
                r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
                r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
            ):
                try:
                    with winreg.OpenKey(root_hive, sub) as k:
                        val, _ = winreg.QueryValueEx(k, "pv")
                        if val:
                            wv2_ver = str(val)
                            break
                except OSError:
                    continue
            if wv2_ver:
                break
    except Exception:
        pass

    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_VideoController).Name"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=4,
        )
        if proc.returncode == 0:
            gpus = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    except Exception:
        pass
    return gpus, wv2_ver


def probe_environment(target: Path) -> str:
    os_desc = f"{platform.system()} {platform.release()} ({platform.machine()})"
    cpus = os.cpu_count() or 0
    total_ram, avail_ram = _get_memory_gb()
    ram_str = f"总计 {total_ram}GB / 可用 {avail_ram}GB" if total_ram else "未探测"

    disk_notes: list[str] = []
    try:
        du = shutil.disk_usage(target)
        disk_notes.append(f"当前盘剩余 {du.free / (1024**3):.1f}GB")
    except Exception:
        pass
    if sys.platform == "win32":
        sys_drive = os.environ.get("SystemDrive", "C:") + "\\"
        if not str(target).upper().startswith(sys_drive[:2].upper()):
            try:
                sdu = shutil.disk_usage(sys_drive)
                disk_notes.append(f"系统盘({sys_drive[:2]})剩余 {sdu.free / (1024**3):.1f}GB")
            except Exception:
                pass

    gpus, wv2_ver = _detect_windows_gpus_and_wv2()
    has_discrete_gpu = any(DISCRETE_GPU_RE.search(g) for g in gpus)
    has_virtual_gpu = any(VIRTUAL_GPU_RE.search(g) for g in gpus)
    if gpus:
        gpu_tag = "独显" if has_discrete_gpu else ("核显/虚拟显示" if has_virtual_gpu else "核显/无独显")
        gpu_str = f"{gpu_tag} ({', '.join(gpus)})"
    else:
        gpu_str = "未探测"

    extra_dirs = [
        Path.home() / ".local" / "bin",
        Path.home() / ".cargo" / "bin",
        Path("C:/Program Files/dotnet"),
    ]
    search_path = os.pathsep.join([os.environ.get("PATH", ""), *(str(d) for d in extra_dirs if d.is_dir())])

    tools_to_check = ("node", "npm", "pnpm", "bun", "python", "python3", "uv", "dotnet", "rustc", "cargo", "go", "git", "ffmpeg", "cl", "gcc")
    ready = [t for t in tools_to_check if shutil.which(t, path=search_path)]
    if wv2_ver:
        ready.append(f"WebView2({wv2_ver})")
    missing = [t for t in ("node", "python", "uv", "dotnet", "rustc", "ffmpeg", "cl") if t not in ready and not (t == "python" and "python3" in ready)]

    hints: list[str] = []
    if total_ram and total_ram <= 8.5:
        hints.append("内存偏紧(≤8GB)：避开高内存 Electron 与重型常驻服务")
    if gpus and not has_discrete_gpu:
        hints.append("无独显/含虚拟显示：克制大面积实时毛玻璃模糊、3D 重粒子与高频软绘动画，优先清爽实底 + GPU 合成过渡")
    if "node" in ready:
        hints.append("Node 已就绪：富交互界面优先 Vite + React/Vue + Tailwind 等现代组件栈，拒绝裸手搓粗糙 HTML/JS")
    if sys.platform == "win32" and wv2_ver and "rustc" not in ready and "cl" not in ready:
        hints.append("WebView2 已就绪但缺 Rust/MSVC：轻量桌面壳优先 PyWebView/WebView2；需原生编译 EXE 优先 .NET SDK(~200MB) 而非重 5GB C++ 工具链")
    elif "dotnet" in ready:
        hints.append(".NET SDK 已就绪：Windows 原生高性能桌面优先 C# + WebView2/WPF")
    elif "rustc" in ready and ("cl" in ready or sys.platform != "win32"):
        hints.append("Rust 编译链已就绪：高性能轻量桌面可直接用 Tauri")

    lines = [
        "# Environment Probe（本机硬件与工具链）",
        f"- 系统/CPU: {os_desc} | {cpus} 逻辑核",
        f"- 内存/磁盘: {ram_str} | {' ; '.join(disk_notes) or '未探测'}",
        f"- 显卡: {gpu_str}",
        f"- 已就绪工具链: {', '.join(ready) or '无'}",
        f"- 未安装关键链: {', '.join(missing) or '无'}",
        "- 量机选型提示:",
        *(f"  - {h}" for h in (hints or ["按项目场景匹配最顺手且性能充裕的成熟栈"])),
    ]
    return "\n".join(lines)


def probe(root: Path, include_env: bool = False) -> str:
    stacks, commands = detect_stack_and_commands(root)
    tree = build_tree_summary(root)
    ledgers = inspect_ledgers(root)
    ignore_status = "已存在" if (root / ".antigravityignore").is_file() else "缺失"

    out = [
        f"# Project Probe: {root.name}",
        f"- 技术栈: {' | '.join(stacks)}",
        f"- .antigravityignore: {ignore_status}",
        "- 探测命令:",
        *(f"  - {c}" for c in (commands or ["（未自动识别，请检查入口脚本）"])),
        "- 顶层骨架:",
        *tree,
        "- docs/dev 账本状态:",
        *ledgers,
    ]
    if include_env:
        out.append("")
        out.append(probe_environment(root))
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="1 秒速览项目骨架、账本状态及本机硬件/工具链条件")
    parser.add_argument("path", nargs="?", default=".", help="目标项目根目录（默认当前目录）")
    parser.add_argument("--env", action="store_true", help="同步探测本机硬件（CPU/内存/磁盘/显卡）与已装开发工具链")
    args = parser.parse_args()
    target = Path(args.path).expanduser().resolve()
    if not target.is_dir():
        print(f"目标目录不存在: {target}", file=sys.stderr)
        sys.exit(1)
    print(probe(target, include_env=args.env))


if __name__ == "__main__":
    main()
