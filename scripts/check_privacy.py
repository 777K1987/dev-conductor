#!/usr/bin/env python3
"""通用隐私与跨机可移植性静态门禁（不含任何个人业务敏感词）。"""

import io
import re
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent

WIN_USER_PATH_RE = re.compile(r"[A-Za-z]:\\Users\\[^\s\"'`<>|]+", re.I)
UNIX_USER_PATH_RE = re.compile(r"(?:/Users/|/home/)[A-Za-z0-9._-]+")
ADMIN_RE = re.compile(r"\bAdministrator\b", re.I)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SECRET_RE = re.compile(
    r"(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"AIza[0-9A-Za-z_-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)

USER_PATH_ALLOWLIST = {
    "scripts/check_privacy.py",
    "skills/ui-ux-pro-max/data/stacks/avalonia.csv",
    "skills/ui-ux-pro-max/data/stacks/javafx.csv",
}


def main() -> None:
    issues: list[str] = []

    for p in sorted(ROOT.rglob("*")):
        if ".git" in p.parts:
            continue
        rel = p.relative_to(ROOT).as_posix()

        if p.is_dir():
            if p.name in ("__pycache__", ".pytest_cache"):
                issues.append(f"[cache-dir] {rel}")
            continue

        if p.suffix in (".pyc", ".pyo"):
            issues.append(f"[cache-file] {rel}")
            continue

        try:
            text = p.read_text(encoding="utf-8")
        except Exception:
            continue

        for lineno, line in enumerate(text.splitlines(), 1):
            if rel not in USER_PATH_ALLOWLIST:
                if WIN_USER_PATH_RE.search(line) or UNIX_USER_PATH_RE.search(line):
                    issues.append(f"[user-path] {rel}:{lineno}")
            if rel != "scripts/check_privacy.py" and ADMIN_RE.search(line):
                issues.append(f"[admin-user] {rel}:{lineno}")
            if SECRET_RE.search(line):
                issues.append(f"[secret-like] {rel}:{lineno}")
            for m in EMAIL_RE.finditer(line):
                email = m.group(0).lower()
                if not email.endswith(("@example.com", "@users.noreply.github.com")):
                    issues.append(f"[email] {rel}:{lineno} ({email})")

    if issues:
        print(f"PRIVACY CHECK FAILED ({len(issues)} issues):")
        for item in issues:
            print(f"  - {item}")
        sys.exit(1)

    print("PRIVACY CHECK PASSED")


if __name__ == "__main__":
    main()
