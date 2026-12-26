#!/usr/bin/env python3
"""Dev Conductor 原生确定性触发钩子（SessionStart / PreInvocation）。

模式 1（精准续接 + 持续超短锚定）：
- 新项目需显式口令开机（/project-conductor / 用总控），排除纯问句与非研发业务误触发。
- 一旦工作区存在 docs/dev/（含 1 层子目录）、.dev-conductor 标记或同会话已激活，
  首轮/压缩恢复注入完整唤醒指令，后续每轮新输入注入 1 行 ~40 字超短持续锚点；
  同一上下文连续 >=8 轮、累计 >=25 步调用或活跃日志 >=250KB 时自动提醒落盘 PROGRESS.md 后开新会话。
- 任何异常均静默输出 {} 并以 0 退出，绝不阻塞主对话。
"""

import hashlib
import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILL_PATH = str(PLUGIN_ROOT / "skills" / "project-conductor" / "SKILL.md")
VISUAL_AUDIT_PATH = str(PLUGIN_ROOT / "scripts" / "visual_audit.py")
LEDGER_FILES = ("SPEC.md", "ARCHITECTURE.md", "PLAN.md", "PROGRESS.md", "DESIGN.md")
MARKER_FILE = ".dev-conductor"
LONG_CONTEXT_TURN_THRESHOLD = 8
LONG_CONTEXT_STEP_THRESHOLD = 25
LONG_CONTEXT_TRANSCRIPT_BYTES = 250 * 1024
SKIP_SUBDIRS = {
    "node_modules", "dist", "build", ".next", ".cache",
    "__pycache__", ".venv", "venv", "coverage", ".git",
}
MAX_TRANSCRIPT_BYTES = 20 * 1024 * 1024
IMAGE_ASSET_EXTS = {".png", ".webp", ".svg", ".ico"}
IMAGE_VIEW_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".svg"}
STYLE_VIEW_EXTS = {".css", ".scss", ".less", ".sass", ".html", ".htm", ".vue", ".svelte", ".xaml", ".qml", ".ui"}
COMPONENT_EXTS = {".jsx", ".tsx"}
CODE_EXTS = {".py", ".cs", ".rs", ".ts", ".js", ".cpp", ".c", ".swift", ".kt", ".dart"}
NON_VISUAL_PATH_RE = re.compile(
    r"(?:^|/)(?:tests?|__tests__|specs?|utils?|hooks?|services?|api|store|stores|lib|verify|scratch|screenshots)/|"
    r"(?:\.test\.|\.spec\.|_contrast_sheet\.png$|^test_)",
    re.IGNORECASE,
)
VISUAL_USER_RE = re.compile(
    r"(白边|抠图|透明窗|桌宠|玩偶|立绘|外形|外观|视觉验收|截.?图|UI.?界面|排版|错位|锯齿|渲染效果)",
    re.IGNORECASE,
)
VISUAL_CMD_RE = re.compile(
    r"(visual_audit\.py|renderlint|proofshot|take_screenshot|playwright|cu\.mjs|screenshot)",
    re.IGNORECASE,
)
VISUAL_EXEMPT_RE = re.compile(
    r"(视觉效果未验证|未做视觉验证|无需视觉验收|仅改非视觉逻辑|跳过视觉验收)",
    re.IGNORECASE,
)

EXIT_RE = re.compile(
    r"(退出|关闭|停用|禁用|取消|不用|不要用|不想用|别用|不再用|不要使用|不想使用|别使用|停止使用|不再使用)\s*(项目研发)?(总控|project-conductor|dev-conductor)|"
    r"(?:项目研发)?总控\s*(不用了|退出|关闭|停用)",
    re.IGNORECASE,
)
BYPASS_RE = re.compile(r"(直接改|跳过总控|跳过流程|不走流程|不用走流程)")
SLASH_ON_RE = re.compile(r"(?:^|\s)/project-conductor(?:\s|$)", re.IGNORECASE)
EXPLICIT_ON_RE = re.compile(
    r"(\bproject-conductor\b|"
    r"(?<![没未不别勿非问])(?<!没有)(?<!不要)(?<!不想)(?<!不再)(?<!停止)"
    r"(?:(?:使用|(?<!使)用|启动|开启|打开|走|进入|切换)\s*(?:项目研发)?总控|总控模式)|"
    r"^\s*(?:项目研发)?总控(?:[\s,，:：!！、]|帮|请|给|来|看|查|改|做|写|升|修|调|测|自检|开发|设计|重构|排查))",
    re.IGNORECASE,
)
META_QUESTION_RE = re.compile(
    r"(调用|有没有|是否|怎么|为啥|为什么|能不能|算不算|刚刚|最近).{0,16}(总控|project-conductor)|"
    r"(总控|project-conductor).{0,12}(吗|呢|？|\?|怎么用|是什么|在哪|生效了|触发了)",
    re.IGNORECASE,
)
def load_non_dev_regex() -> re.Pattern | None:
    """从环境变量或本机私有配置文件加载可选的非研发静默排除规则（不入库）。"""
    parts: list[str] = []

    env_pat = os.environ.get("DEV_CONDUCTOR_NON_DEV_REGEX", "").strip()
    if env_pat:
        try:
            re.compile(env_pat, re.IGNORECASE)
            parts.append(f"(?:{env_pat})")
        except re.error:
            pass

    candidates: list[Path] = []
    plugin_data = os.environ.get("PLUGIN_DATA", "").strip()
    if plugin_data:
        candidates.append(Path(plugin_data) / "non-dev-keywords.txt")
    candidates.append(Path.home() / ".config" / "dev-conductor" / "non-dev-keywords.txt")

    for cfg_path in candidates:
        if not cfg_path.is_file() or cfg_path.is_symlink():
            continue
        try:
            raw = cfg_path.read_bytes()[:16384].decode("utf-8", errors="replace")
            for line in raw.splitlines():
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                if s.startswith("re:"):
                    pat = s[3:].strip()
                    if pat:
                        try:
                            re.compile(pat, re.IGNORECASE)
                            parts.append(f"(?:{pat})")
                        except re.error:
                            pass
                else:
                    parts.append(re.escape(s))
        except Exception:
            pass

    if not parts:
        return None
    try:
        return re.compile("|".join(parts), re.IGNORECASE)
    except re.error:
        return None


def is_explicit_on(user_input: str) -> bool:
    if SLASH_ON_RE.search(user_input):
        return True
    if EXIT_RE.search(user_input) or META_QUESTION_RE.search(user_input):
        return False
    return bool(EXPLICIT_ON_RE.search(user_input))


def emit_json(obj: dict) -> None:
    data = (json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8")
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()


def inject_msg(text: str) -> dict:
    return {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}


def build_budget_warning(turns: int, steps_since_cp: int = 0, bytes_since_cp: int = 0) -> str:
    reasons: list[str] = []
    if turns >= LONG_CONTEXT_TURN_THRESHOLD:
        reasons.append(f"已连续 {turns} 轮")
    if steps_since_cp >= LONG_CONTEXT_STEP_THRESHOLD:
        reasons.append(f"累计 {steps_since_cp} 步调用")
    if bytes_since_cp >= LONG_CONTEXT_TRANSCRIPT_BYTES:
        reasons.append(f"活跃日志约 {bytes_since_cp // 1024}KB")
    if not reasons:
        return ""
    return f"（当前会话{' / '.join(reasons)}，上下文已重，本任务落盘 PROGRESS.md 后请优先开新会话防失忆省额度）"


def build_micro_anchor(turns: int, steps_since_cp: int = 0, bytes_since_cp: int = 0) -> str:
    base = (
        "[dev-conductor 持续生效] 守三档分流、3行开场与4段交付，先定目标与开源调研，"
        "写简洁代码，改完实测（涉UI/图按需验图）并做 AC 对账（纯问答/直接改放行）。"
    )
    return base + build_budget_warning(turns, steps_since_cp, bytes_since_cp)


def get_state_path(payload: dict) -> Path:
    base = os.environ.get("PLUGIN_DATA")
    if base:
        state_dir = Path(base) / "hook-state"
    else:
        state_dir = Path(tempfile.gettempdir()) / "dev-conductor-hook-state"
    state_dir.mkdir(parents=True, exist_ok=True)
    raw_cid = str(payload.get("conversationId") or payload.get("cascadeId") or "").strip()
    safe_cid = re.sub(r"[^A-Za-z0-9_-]", "", raw_cid) or "default"
    return state_dir / f"{safe_cid}.json"


def load_state(state_path: Path) -> dict:
    default_state = {
        "active": False,
        "explicitDisabled": False,
        "reason": "",
        "lastInjectedHash": "",
        "lastCompactionCount": 0,
        "lastTranscriptSize": -1,
        "lastTranscriptMtimeNs": -1,
        "promptedInCurrentContext": False,
        "bypassedLastTurn": False,
        "turnsInCurrentContext": 0,
        "updatedAt": 0,
    }
    if state_path.is_file() and not state_path.is_symlink():
        try:
            data = json.loads(state_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                for k, v in default_state.items():
                    data.setdefault(k, v)
                return data
        except Exception:
            pass
    return default_state


def save_state(state_path: Path, state: dict) -> None:
    state["updatedAt"] = int(time.time())
    tmp = state_path.with_name(f"{state_path.name}.tmp-{os.getpid()}")
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, state_path)


def _parse_marker_ledger_dir(marker_path: Path) -> str | None:
    try:
        raw = marker_path.read_bytes()[:4096].decode("utf-8", errors="replace").strip()
        if not raw:
            return None
        if raw.startswith("{"):
            obj = json.loads(raw)
            if isinstance(obj, dict) and obj.get("ledger_dir"):
                return str(obj["ledger_dir"]).strip().strip('"').strip("'")
            return None
        for line in raw.splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if "=" in s:
                k, v = s.split("=", 1)
                if k.strip().lower() in ("ledger_dir", "ledger", "dir", "path"):
                    val = v.strip().strip('"').strip("'")
                    if val:
                        return val
            else:
                return s.strip('"').strip("'")
    except Exception:
        return None
    return None


def find_dev_ledgers(payload: dict) -> tuple[str | None, list[str], str]:
    candidates: list[str] = []
    ws = payload.get("workspacePaths")
    if isinstance(ws, list):
        candidates.extend(str(p) for p in ws if p)
    if not candidates:
        cwd = payload.get("cwd")
        if cwd:
            candidates.append(str(cwd))

    for root_str in candidates:
        root_path = Path(root_str)
        # 1. 标准 <ws>/docs/dev/
        dev_dir = root_path / "docs" / "dev"
        if dev_dir.is_dir():
            found = [name for name in LEDGER_FILES if (dev_dir / name).is_file()]
            if found:
                return root_str, found, "docs/dev"

        # 2. 项目根 <ws>/.dev-conductor 标记文件
        marker_path = root_path / MARKER_FILE
        if marker_path.is_file() and not marker_path.is_symlink():
            custom_dir = _parse_marker_ledger_dir(marker_path)
            if custom_dir:
                p = Path(custom_dir)
                resolved = p if p.is_absolute() else (root_path / p)
                found = [name for name in LEDGER_FILES if (resolved / name).is_file()] if resolved.is_dir() else []
                return root_str, found, f"{MARKER_FILE} -> {custom_dir}"
            found = [name for name in LEDGER_FILES if (dev_dir / name).is_file()] if dev_dir.is_dir() else []
            return root_str, found, MARKER_FILE

        # 3. 1 层子目录 <ws>/<child>/docs/dev/
        if root_path.is_dir():
            try:
                children = sorted(
                    (c for c in root_path.iterdir() if c.is_dir() and not c.name.startswith(".") and c.name not in SKIP_SUBDIRS),
                    key=lambda p: p.name,
                )[:50]
                for child in children:
                    sub_dev = child / "docs" / "dev"
                    if sub_dev.is_dir():
                        found = [name for name in LEDGER_FILES if (sub_dev / name).is_file()]
                        if found:
                            return str(child), found, f"{child.name}/docs/dev"
            except Exception:
                pass
    return None, [], ""


def inspect_transcript(payload: dict) -> tuple[int, int, int]:
    tp = str(payload.get("transcriptPath") or "").strip()
    if not tp:
        return 0, 0, 0
    path = Path(tp)
    if not path.is_file() or path.is_symlink():
        return 0, 0, 0
    try:
        if path.stat().st_size > MAX_TRANSCRIPT_BYTES:
            return 0, 0, 0
        compactions = 0
        steps_since_cp = 0
        bytes_since_cp = 0
        with path.open("rb") as f:
            for raw_line in f:
                if b'"CHECKPOINT"' in raw_line or b'"CONTEXT_COMPACTION"' in raw_line:
                    try:
                        obj = json.loads(raw_line.decode("utf-8", errors="replace"))
                        if obj.get("type") in ("CHECKPOINT", "CONTEXT_COMPACTION"):
                            compactions += 1
                            steps_since_cp = 0
                            bytes_since_cp = 0
                            continue
                    except Exception:
                        pass
                bytes_since_cp += len(raw_line)
                if b'"PLANNER_RESPONSE"' in raw_line:
                    try:
                        obj = json.loads(raw_line.decode("utf-8", errors="replace"))
                        if obj.get("type") == "PLANNER_RESPONSE":
                            steps_since_cp += 1
                    except Exception:
                        pass
        return compactions, steps_since_cp, bytes_since_cp
    except Exception:
        return 0, 0, 0


def count_compactions(payload: dict) -> int:
    return inspect_transcript(payload)[0]


def handle_session_start(payload: dict, state_path: Path, state: dict) -> dict:
    if state.get("explicitDisabled"):
        return {}
    ledger_root, ledger_files, ledger_label = find_dev_ledgers(payload)
    if not ledger_root:
        return {}
    state["active"] = True
    state["reason"] = "workspace_ledger"
    state["promptedInCurrentContext"] = True
    state["bypassedLastTurn"] = False
    state["turnsInCurrentContext"] = 0
    state["lastCompactionCount"] = count_compactions(payload)
    save_state(state_path, state)
    loc_desc = f"{ledger_label}：{', '.join(ledger_files)}" if ledger_files else f"{ledger_label} 项目绑定标记"
    return inject_msg(
        f"[dev-conductor 自动续接就绪] 检测到工作区存在总控绑定（{ledger_root} · {loc_desc}）。"
        f"若本轮属于该项目开发/加功能/修 Bug/UI 改造/重构/上线任务，开工前必须先 read_file 读取 {SKILL_PATH} "
        f"与必要账本并执行总控流程；纯问答/非研发业务或用户说“直接改/退出总控”时直接放行。"
    )


def get_transcript_stat(payload: dict) -> tuple[int, int]:
    tp = str(payload.get("transcriptPath") or "").strip()
    if not tp:
        return -1, -1
    path = Path(tp)
    if not path.is_file() or path.is_symlink():
        return -1, -1
    try:
        st = path.stat()
        return st.st_size, st.st_mtime_ns
    except Exception:
        return -1, -1


def handle_pre_invocation(payload: dict, state_path: Path, state: dict) -> dict:
    user_input = str(payload.get("lastUserInput") or "").strip()
    input_hash = hashlib.blake2s(user_input.encode("utf-8"), digest_size=8).hexdigest()
    is_new_turn = input_hash != state.get("lastInjectedHash", "")
    tr_size, tr_mtime = get_transcript_stat(payload)

    # 同轮次且 transcript 文件未变化（不可能发生压缩），直接 O(1) 短路返回
    if (
        not is_new_turn
        and state.get("lastInjectedHash")
        and tr_size == state.get("lastTranscriptSize", -1)
        and tr_mtime == state.get("lastTranscriptMtimeNs", -1)
    ):
        return {}

    cp_count, steps_since_cp, bytes_since_cp = inspect_transcript(payload)
    state["lastTranscriptSize"] = tr_size
    state["lastTranscriptMtimeNs"] = tr_mtime
    compacted = cp_count > int(state.get("lastCompactionCount", 0))

    # 分支 A：退出总控（最高优先级）
    if user_input and EXIT_RE.search(user_input):
        state["active"] = False
        state["explicitDisabled"] = True
        state["reason"] = ""
        state["promptedInCurrentContext"] = False
        state["bypassedLastTurn"] = False
        state["turnsInCurrentContext"] = 0
        if is_new_turn:
            state["lastInjectedHash"] = input_hash
            state["lastCompactionCount"] = cp_count
            save_state(state_path, state)
            return inject_msg(
                "[dev-conductor 已退出] 用户已主动退出总控流程，本会话后续直接按常规方式处理，直到用户再次显式启用。"
            )
        save_state(state_path, state)
        return {}

    # 分支 B：显式开机
    if user_input and is_explicit_on(user_input):
        was_active = bool(state.get("active"))
        was_prompted = bool(state.get("promptedInCurrentContext"))
        was_bypassed = bool(state.get("bypassedLastTurn"))
        state["active"] = True
        state["explicitDisabled"] = False
        state["reason"] = "explicit"
        state["bypassedLastTurn"] = False
        if is_new_turn or compacted:
            state["lastInjectedHash"] = input_hash
            state["lastCompactionCount"] = cp_count
            if (not was_active) or compacted:
                turns = 0
            else:
                turns = int(state.get("turnsInCurrentContext", 0)) + 1
            state["turnsInCurrentContext"] = turns

            if was_active and was_prompted and (not was_bypassed) and (not compacted) and (not SLASH_ON_RE.search(user_input)):
                save_state(state_path, state)
                return inject_msg(build_micro_anchor(turns, steps_since_cp, bytes_since_cp))

            state["promptedInCurrentContext"] = True
            save_state(state_path, state)
            _, ledger_files, ledger_label = find_dev_ledgers(payload)
            ledger_note = (
                f" 当前账本（{ledger_label}）：{', '.join(ledger_files)}。"
                if ledger_files
                else (f" 已绑定：{ledger_label}。" if ledger_label else "")
            )
            cp_note = "（已从上下文压缩恢复）" if compacted else ""
            warn = "" if compacted else build_budget_warning(turns, steps_since_cp, bytes_since_cp)
            return inject_msg(
                f"[dev-conductor 已激活 · 显式开机{cp_note}] 本轮执行 project-conductor 总控流程："
                f"先 read_file 读取 {SKILL_PATH}（若本轮尚未读取），按三档分流亮出路线图，"
                f"先定目标与极简无叠甲方案，改完做真实功能实测自动修通并核对 AC。{ledger_note}{warn}"
            )
        save_state(state_path, state)
        return {}

    # 分支 C：单轮放行
    if user_input and BYPASS_RE.search(user_input):
        if state.get("active") and is_new_turn:
            state["lastInjectedHash"] = input_hash
            state["lastCompactionCount"] = cp_count
            state["bypassedLastTurn"] = True
            state["promptedInCurrentContext"] = False
            save_state(state_path, state)
            return inject_msg("[dev-conductor 本轮放行] 用户要求直接修改，本轮跳过总控流程直接处理。")
        return {}

    # 分支 D：自动续接（workspace_ledger 或同会话已激活）
    if state.get("explicitDisabled"):
        return {}

    ledger_root, ledger_files, ledger_label = find_dev_ledgers(payload)
    should_active = bool(state.get("active")) or bool(ledger_root)
    if not should_active:
        return {}

    non_dev_re = load_non_dev_regex()
    if user_input and non_dev_re and non_dev_re.search(user_input):
        if not state.get("active"):
            return {}
        if is_new_turn:
            state["lastInjectedHash"] = input_hash
            state["lastCompactionCount"] = cp_count
            save_state(state_path, state)
        return {}

    state["active"] = True
    if not state.get("reason"):
        state["reason"] = "workspace_ledger"

    need_full = (
        (not bool(state.get("promptedInCurrentContext")))
        or bool(state.get("bypassedLastTurn"))
        or compacted
    )

    if need_full and (is_new_turn or compacted):
        state["lastInjectedHash"] = input_hash
        state["lastCompactionCount"] = cp_count
        state["promptedInCurrentContext"] = True
        state["bypassedLastTurn"] = False
        if compacted:
            state["turnsInCurrentContext"] = 0
        turns = int(state.get("turnsInCurrentContext", 0))
        save_state(state_path, state)
        cp_note = "（已从上下文压缩恢复）" if compacted else ""
        warn = "" if compacted else build_budget_warning(turns, steps_since_cp, bytes_since_cp)
        if ledger_root:
            loc_desc = f"{ledger_label}：{', '.join(ledger_files)}" if ledger_files else f"{ledger_label} 项目绑定标记"
            return inject_msg(
                f"[dev-conductor 自动续接激活{cp_note}] 工作区已存在总控绑定（{loc_desc}）。"
                f"若本轮属于开发/加功能/修 Bug/UI 改造/重构/上线，必须先 read_file 读取 {SKILL_PATH} "
                f"与相关账本，按总控路线执行并更新进度（纯概念问答/非研发业务可直接放行）。{warn}"
            )
        return inject_msg(
            f"[dev-conductor 同会话持续生效{cp_note}] 当前会话仍处于 project-conductor 总控模式，"
            f"请继续按总控流程推进（必要时重读 {SKILL_PATH}），遵守门禁与交付回执。{warn}"
        )

    if is_new_turn:
        turns = int(state.get("turnsInCurrentContext", 0)) + 1
        state["turnsInCurrentContext"] = turns
        state["lastInjectedHash"] = input_hash
        state["lastCompactionCount"] = cp_count
        save_state(state_path, state)
        return inject_msg(build_micro_anchor(turns, steps_since_cp, bytes_since_cp))

    return {}


def _extract_path_arg(args: dict) -> str:
    for key in ("Path", "path", "TargetFile", "file_path", "FilePath"):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip().replace("\\", "/")
    return ""


def inspect_turn_visual_activity(payload: dict) -> dict:
    """只扫描本轮（最后一条 USER_INPUT 之后）的工具调用，判断是否存在未验收的视觉改动。"""
    tp = str(payload.get("transcriptPath") or "").strip()
    empty = {
        "last_visual_edit_idx": -1,
        "last_visual_check_idx": -1,
        "edited_images": [],
        "edited_ui": [],
        "explicit_exempt": False,
    }
    if not tp:
        return empty
    path = Path(tp)
    if not path.is_file() or path.is_symlink():
        return empty
    try:
        if path.stat().st_size > MAX_TRANSCRIPT_BYTES:
            return empty
        events: list[dict] = []
        with path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    obj = json.loads(line)
                    if isinstance(obj, dict):
                        events.append(obj)
                except Exception:
                    pass
    except Exception:
        return empty

    # 定位最后一轮 USER_INPUT 边界
    start_idx = 0
    last_user_text = str(payload.get("lastUserInput") or "")
    for i in range(len(events) - 1, -1, -1):
        if events[i].get("type") == "USER_INPUT":
            start_idx = i + 1
            if not last_user_text and isinstance(events[i].get("content"), str):
                last_user_text = events[i]["content"]
            break

    user_asks_visual = bool(VISUAL_USER_RE.search(last_user_text))
    last_visual_edit_idx = -1
    last_visual_check_idx = -1
    edited_images: list[str] = []
    edited_ui: list[str] = []
    last_planner_text = ""

    call_seq = 0
    for ev in events[start_idx:]:
        if ev.get("type") != "PLANNER_RESPONSE":
            continue
        for text_key in ("response", "content", "text"):
            if isinstance(ev.get(text_key), str) and ev[text_key]:
                last_planner_text = ev[text_key]
        tool_calls = ev.get("tool_calls")
        if not isinstance(tool_calls, list):
            continue
        for tc in tool_calls:
            if not isinstance(tc, dict):
                continue
            call_seq += 1
            name = str(tc.get("name") or "").lower()
            args = tc.get("args") if isinstance(tc.get("args"), dict) else {}

            if name in ("write_file", "edit_file", "replace_file_content", "multi_replace_file_content"):
                p = _extract_path_arg(args)
                if not p:
                    continue
                ext = Path(p).suffix.lower()
                is_non_visual_path = bool(NON_VISUAL_PATH_RE.search(p))
                if ext in IMAGE_ASSET_EXTS and not is_non_visual_path:
                    last_visual_edit_idx = call_seq
                    if p not in edited_images:
                        edited_images.append(p)
                elif ext in STYLE_VIEW_EXTS and not is_non_visual_path:
                    last_visual_edit_idx = call_seq
                    if p not in edited_ui:
                        edited_ui.append(p)
                elif ext in COMPONENT_EXTS and not is_non_visual_path:
                    last_visual_edit_idx = call_seq
                    if p not in edited_ui:
                        edited_ui.append(p)
                elif user_asks_visual and ext in CODE_EXTS and not is_non_visual_path:
                    last_visual_edit_idx = call_seq
                    if p not in edited_ui:
                        edited_ui.append(p)
            elif name in ("read_file", "view_file"):
                p = _extract_path_arg(args)
                if p and Path(p).suffix.lower() in IMAGE_VIEW_EXTS:
                    last_visual_check_idx = call_seq
            elif name == "run_command":
                cmd = str(args.get("CommandLine") or args.get("command") or "")
                if VISUAL_CMD_RE.search(cmd):
                    last_visual_check_idx = call_seq
            elif name == "invoke_subagent":
                tname = str(args.get("TypeName") or "").lower()
                if tname == "browser":
                    last_visual_check_idx = call_seq
            elif name == "call_mcp_tool":
                tname = str(args.get("ToolName") or "").lower()
                if "screenshot" in tname:
                    last_visual_check_idx = call_seq

    return {
        "last_visual_edit_idx": last_visual_edit_idx,
        "last_visual_check_idx": last_visual_check_idx,
        "edited_images": edited_images,
        "edited_ui": edited_ui,
        "explicit_exempt": bool(VISUAL_EXEMPT_RE.search(last_planner_text)),
    }


def handle_stop(payload: dict, state: dict) -> dict:
    """克制型 Stop 视觉门禁：仅在总控激活、正常收工且修改了强视觉资产/界面却未验图时拦截最多 1 次。"""
    if not state.get("active") or state.get("explicitDisabled") or state.get("bypassedLastTurn"):
        return {}
    if payload.get("terminationReason") != "NO_TOOL_CALL":
        return {}
    if payload.get("continuationActive"):
        return {}

    user_input = str(payload.get("lastUserInput") or "").strip()
    if user_input and (EXIT_RE.search(user_input) or BYPASS_RE.search(user_input) or META_QUESTION_RE.search(user_input)):
        return {}

    act = inspect_turn_visual_activity(payload)
    if act["last_visual_edit_idx"] < 0:
        return {}
    if act["last_visual_check_idx"] > act["last_visual_edit_idx"]:
        return {}
    if act["explicit_exempt"]:
        return {}

    if act["edited_images"]:
        sample = Path(act["edited_images"][0]).name
        py_cmd = f'"{sys.executable}"' if " " in sys.executable else sys.executable
        reason = (
            f"[dev-conductor 省Token视觉门禁] 本轮修改了透明/图像资产（如 {sample}）但尚未校验。"
            f"请先跑 0-Token 体检：`{py_cmd} -B -X utf8 \"{VISUAL_AUDIT_PATH}\" inspect <图路径> --sheet-on-issue <临时目录>`，"
            f"PASS 直接交付；WARN/FAIL 再用 read_file(high) 审 1 张 4 宫格拼图修白边/杂点。"
            f"若本轮无需视觉验收请明确说明原因。"
        )
    else:
        sample = Path(act["edited_ui"][0]).name if act["edited_ui"] else "UI 文件"
        reason = (
            f"[dev-conductor 省Token视觉门禁] 本轮修改了界面/外观文件（如 {sample}）但收尾尚未核查实际渲染效果。"
            f"若涉及可见 UI/透明窗口/外观呈现，请在收尾截 1 张真实运行图并用 read_file 亲自审图（普通排版用 medium，边缘/白边用 high）；"
            f"若仅改非视觉逻辑或受限无法截图，请明确标注“仅改非视觉逻辑”或“视觉效果未验证”后交付。"
        )
    return {"decision": "continue", "reason": reason}


def main() -> None:
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
        if raw.startswith("\ufeff"):
            raw = raw[1:]
        payload = json.loads(raw) if raw.strip() else {}
        if not isinstance(payload, dict):
            emit_json({})
            return

        event = str(payload.get("hookEventName") or "").strip()
        state_path = get_state_path(payload)
        state = load_state(state_path)

        if event == "SessionStart":
            emit_json(handle_session_start(payload, state_path, state))
        elif event == "PreInvocation":
            emit_json(handle_pre_invocation(payload, state_path, state))
        elif event == "Stop":
            emit_json(handle_stop(payload, state))
        else:
            emit_json({})
    except Exception:
        emit_json({})


if __name__ == "__main__":
    main()
