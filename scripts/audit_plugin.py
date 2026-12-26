#!/usr/bin/env python3
"""
Mechanical self-audit for dev-conductor plugin (0 Token overhead for the agent).
Checks 9 invariants (including anti-bloat budgets) and exits non-zero if any check fails.
"""

import ast
import io
import json
import re
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
ALLOWED_PLUGIN_KEYS = {
    "name", "displayName", "version", "description", "logo",
    "suggestedPrompts", "author", "homepage", "repository", "license", "keywords", "disabled"
}
STALE_PATTERNS = [
    r"superpowers:", r"docs/superpowers", r"CLAUDE_PLUGIN_ROOT",
    r"\bpy -3\b", r"migrated-settings", r"reverse-engineer-anything"
]


def main():
    failures = []

    # 1. plugin.json check
    pj_path = ROOT / "plugin.json"
    pj = {}
    try:
        pj = json.loads(pj_path.read_text(encoding="utf-8"))
        unknown = set(pj.keys()) - ALLOWED_PLUGIN_KEYS
        if unknown:
            failures.append(f"[1] plugin.json has unknown keys: {unknown}")
        if "logo" in pj and not (ROOT / pj["logo"]).is_file():
            failures.append(f"[1] plugin.json logo missing: {pj['logo']}")
    except Exception as e:
        failures.append(f"[1] plugin.json invalid: {e}")

    # 2. rules/AGENTS.md check & anti-bloat budget
    agents_path = ROOT / "rules" / "AGENTS.md"
    if not agents_path.is_file():
        failures.append("[2] rules/AGENTS.md missing")
    else:
        agents_raw = agents_path.read_text(encoding="utf-8")
        first_line = agents_raw.splitlines()[0].strip()
        if first_line == "---":
            failures.append("[2] rules/AGENTS.md must NOT have YAML frontmatter")
        agents_size = agents_path.stat().st_size
        if agents_size > 2400:
            failures.append(f"[2] rules/AGENTS.md exceeds anti-bloat budget 2.4KB ({agents_size} bytes)")

    # 3. Skills frontmatter & size budget (project-conductor <= 10.5KB, others <= 24KB)
    skills_dir = ROOT / "skills"
    skill_dirs = sorted([d for d in skills_dir.iterdir() if d.is_dir()], key=lambda p: p.name)
    total_skill_bytes = 0
    total_refs = 0

    for d in skill_dirs:
        sm = d / "SKILL.md"
        if not sm.is_file():
            failures.append(f"[3] {d.name}/SKILL.md missing")
            continue
        raw = sm.read_text(encoding="utf-8")
        size = sm.stat().st_size
        total_skill_bytes += size
        if d.name == "project-conductor" and size > 10500:
            failures.append(f"[3] project-conductor/SKILL.md exceeds anti-bloat budget 10.5KB ({size} bytes)")
        elif size > 24000:
            failures.append(f"[3] {d.name}/SKILL.md exceeds 24KB ({size} bytes)")
        fm_match = re.match(r"^---\s*\n(.*?)\n---", raw, re.DOTALL)
        if not fm_match:
            failures.append(f"[3] {d.name}/SKILL.md missing YAML frontmatter")
        else:
            fm = fm_match.group(1)
            if not re.search(rf"(?m)^name:\s*{re.escape(d.name)}\s*$", fm):
                failures.append(f"[3] {d.name}/SKILL.md frontmatter name mismatch")
            if not re.search(r"(?m)^description:\s*\S+", fm):
                failures.append(f"[3] {d.name}/SKILL.md frontmatter missing description")

        # 4. Relative links check
        for m in re.finditer(r"\./([a-zA-Z0-9_\-/\.]+)", raw):
            target = d / m.group(1)
            if not target.exists():
                failures.append(f"[4] {d.name}/SKILL.md broken relative link: ./{m.group(1)}")

        # 5. Orphan reference .md check (top-level or references/*.md)
        ref_files = []
        ref_dir = d / "references"
        if ref_dir.is_dir():
            ref_files.extend(ref_dir.glob("*.md"))
        for f in d.glob("*.md"):
            if f.name != "SKILL.md":
                ref_files.append(f)
        total_refs += len(ref_files)
        for rf in ref_files:
            if rf.name not in raw:
                failures.append(f"[5] Orphan reference not mentioned in {d.name}/SKILL.md: {rf.name}")

        # 6. Stale pattern check
        for pat in STALE_PATTERNS:
            if re.search(pat, raw):
                failures.append(f"[6] {d.name}/SKILL.md contains stale ref '{pat}'")

    # 7. Cross-skill contract check
    contracts = {
        "grill-me": [r"AC-"],
        "writing-plans": [r"AC-", r"DESIGN\.md", r"切片", r"真实功能"],
        "test-driven-development": [r"Mock"],
        "requesting-code-review": [r"AC", r"DESIGN\.md", r"/simplify"],
        "project-conductor": [
            r"templates\.md", r"AC-001", r"DESIGN\.md", r"开源",
            r"project_probe\.py", r"visual_audit\.py", r"--env", r"自愈|自动.*修", r"/simplify", r"find-skills",
        ],
        "search-first": [r"GitHub", r"Gitee", r"License|协议", r"二开|复用", r"find-skills", r"search_marketplace", r"--env"],
        "api-and-architecture": [r"Parse, Don't Validate", r"数据结构", r"主线程"],
        "systematic-debugging": [r"真实.*复测|真实入口", r"根因"],
        "webapp-testing": [r"自愈|自动修", r"真实", r"卡顿", r"read_file", r"visual_audit\.py"],
        "codebase-onboarding": [r"ARCHITECTURE\.md", r"project_probe\.py"],
        "js-ts-react-patterns": [r"Promise\.all|TypeScript"],
        "modern-python": [r"uv", r"Nuitka"],
        "perf-and-observability": [r"先测量|结构化日志", r"根因"],
        "desktop-ui-craft": [r"WebView2", r"color-scheme: dark", r"截图", r"自愈|自动修", r"--env", r"visual_audit\.py", r"Premultiplied Alpha"],
        "frontend-design-direction": [r"generative_ui", r"Operate", r"placeholder", r"核显|无独显"],
    }
    for sname, patterns in contracts.items():
        sraw = (skills_dir / sname / "SKILL.md").read_text(encoding="utf-8")
        for pat in patterns:
            if not re.search(pat, sraw):
                failures.append(f"[7] Contract missing in {sname}/SKILL.md: {pat}")

    # 8. hooks.json & hook script check
    hooks_path = ROOT / "hooks.json"
    hook_script = ROOT / "scripts" / "conductor_hook.py"
    if not hooks_path.is_file():
        failures.append("[8] hooks.json missing")
    else:
        try:
            hj = json.loads(hooks_path.read_text(encoding="utf-8"))
            trig = hj.get("dev-conductor-trigger") if isinstance(hj, dict) else None
            if not isinstance(trig, dict):
                failures.append("[8] hooks.json missing 'dev-conductor-trigger' object")
            else:
                for ev in ("SessionStart", "PreInvocation", "Stop"):
                    arr = trig.get(ev)
                    if not isinstance(arr, list) or not arr or not all(isinstance(x, dict) and x.get("command") for x in arr):
                        failures.append(f"[8] hooks.json invalid '{ev}' handlers")
        except Exception as e:
            failures.append(f"[8] hooks.json invalid JSON: {e}")

    if not hook_script.is_file():
        failures.append("[8] scripts/conductor_hook.py missing")
    else:
        try:
            ast.parse(hook_script.read_text(encoding="utf-8"))
        except Exception as e:
            failures.append(f"[8] scripts/conductor_hook.py syntax error: {e}")

    # 9. Project probe & visual audit helper scripts check
    for sname in ("project_probe.py", "visual_audit.py"):
        helper_script = ROOT / "scripts" / sname
        if not helper_script.is_file():
            failures.append(f"[9] scripts/{sname} missing")
        else:
            try:
                ast.parse(helper_script.read_text(encoding="utf-8"))
            except Exception as e:
                failures.append(f"[9] scripts/{sname} syntax error: {e}")

    print(f"dev-conductor v{pj.get('version', '?')} | skills={len(skill_dirs)} | totalSkillMd={total_skill_bytes} bytes (~{total_skill_bytes/1024:.1f} KB) | refDocs={total_refs}")
    if failures:
        print(f"AUDIT FAILED ({len(failures)} issues):")
        for f in failures:
            print(f"  - {f}")
        sys.exit(1)
    print("AUDIT PASSED: 9/9 checks green.")


if __name__ == "__main__":
    main()
